"""Assignments and assignment scores (PRD FR-06; implementation_plan.md 9.1 `assignments`, 10.6; D-18 condition 1).

Rules
- A teacher assigned to the class creates assignments for one of the class's subjects. Only the teacher who created
  an assignment edits it (and only while still assigned to the class). Administrators read everything.
- Scores are embedded in the assignment (`scores[]`, at most 300). Each entry: student_id, marks_obtained,
  submitted_at (optional), graded_by, graded_at. 0 <= marks_obtained <= maximum_marks; no duplicate students; a new
  score needs an ACTIVE student enrolled in the class. Sending `marks_obtained: null` removes a score.
- Saving scores uses compare-and-set on `updated_at`: if someone else saved in between, the request gets 409 and
  nothing is overwritten.
- Status is derived, never stored: `active` while the deadline is in the future; afterwards `completed` when every
  active student of the class has a score, otherwise `grading`.
- On time / late is decided by `submitted_at` against the deadline. A score without `submitted_at` is graded but
  its timeliness is unknown.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from bson import ObjectId

from app.core.clock import Clock
from app.core.errors import AppError
from app.repositories.container import Repositories
from app.services.audit import AuditService, changed_fields
from app.services.common import date_to_datetime, invalid, jsonable, not_found, oid_or_404, ref_subject, ref_user
from app.services.metrics import category, round1
from app.services.scope import Scope, forbidden
from app.services.settings_service import SettingsService
from app.services.students_service import ref_class, ref_student, ref_term

MAX_SCORES = 300


class AssignmentsService:
    def __init__(self, *, repos: Repositories, audit: AuditService, settings: SettingsService, clock: Clock) -> None:
        self.repos = repos
        self.audit = audit
        self.settings = settings
        self.clock = clock
        self.scope = Scope(repos)

    # ================================================================== helpers
    async def _active_roster_ids(self, class_ids: list[ObjectId]) -> dict[ObjectId, set[ObjectId]]:
        docs = await self.repos.student_records.find({"class_id": {"$in": class_ids}, "status": "active"})
        out: dict[ObjectId, set[ObjectId]] = {cid: set() for cid in class_ids}
        for d in docs:
            out.setdefault(d["class_id"], set()).add(d["_id"])
        return out

    def status(self, doc: dict, roster: set[ObjectId]) -> str:
        if doc["deadline"] > self.clock():
            return "active"
        scored = {s["student_id"] for s in doc["scores"]}
        return "completed" if roster <= scored else "grading"

    async def views(self, docs: list[dict]) -> list[dict]:
        classes = await self.repos.classes.get_many([d["class_id"] for d in docs])
        subjects = await self.repos.subjects.get_many([d["subject_id"] for d in docs])
        terms = await self.repos.terms.get_many([d["term_id"] for d in docs])
        creators = await self.repos.users.get_many([d["created_by"] for d in docs])
        rosters = await self._active_roster_ids(list({d["class_id"] for d in docs}))
        out = []
        for d in docs:
            roster = rosters.get(d["class_id"], set())
            pcts = [s["marks_obtained"] / d["maximum_marks"] * 100 for s in d["scores"]]
            out.append({
                "id": str(d["_id"]), "title": d["title"], "description": d.get("description"),
                "class": ref_class(classes.get(d["class_id"])), "subject": ref_subject(subjects.get(d["subject_id"])),
                "term": ref_term(terms.get(d["term_id"])), "maximum_marks": d["maximum_marks"], "deadline": d["deadline"],
                "status": self.status(d, roster), "scored": len(d["scores"]),
                "scored_active": len({s["student_id"] for s in d["scores"]} & roster), "roster_size": len(roster),
                "avg_pct": round1(sum(pcts) / len(pcts)) if pcts else None,
                "late": sum(1 for s in d["scores"] if s.get("submitted_at") and s["submitted_at"] > d["deadline"]),
                "created_by": ref_user(creators.get(d["created_by"])), "created_at": d["created_at"], "updated_at": d["updated_at"],
            })
        return out

    async def _get(self, assignment_id: str) -> dict:
        doc = await self.repos.assignments.get(oid_or_404(assignment_id, "Assignment"))
        if doc is None:
            raise not_found("Assignment")
        return doc

    async def _readable(self, actor: dict, assignment_id: str) -> dict:
        doc = await self._get(assignment_id)
        if actor["role"] == "teacher":
            await self.scope.get_class(actor, doc["class_id"])  # 404 if not their class
        elif actor["role"] != "admin":
            raise forbidden()
        return doc

    async def _term_for(self, cls: dict, term_id: str | None, deadline: datetime) -> dict:
        if term_id:
            term = await self.repos.terms.get(oid_or_404(term_id, "Academic term"))
            if term is None:
                raise invalid("term_id", "Academic term not found.")
        else:
            term = await self.repos.terms.covering(date_to_datetime(deadline.astimezone(timezone.utc).date()))
            if term is None:
                raise invalid("deadline", "No academic term covers the deadline. Choose the term explicitly.")
        if term["academic_year"] != cls["academic_year"]:
            raise invalid("term_id", f"{term['label']} is not in the class's academic year {cls['academic_year']}.")
        return term

    # ================================================================== create / edit
    async def create(self, *, actor: dict, data: dict, ip: str) -> dict:
        cls = await self.scope.teaching_class(actor, data["class_id"])
        if cls["status"] != "active":
            raise invalid("class_id", "That class is inactive.")
        subject_oid = oid_or_404(data["subject_id"], "Subject")
        subject = await self.repos.subjects.get(subject_oid)
        if subject is None or subject_oid not in cls["subject_ids"]:
            raise invalid("subject_id", "That subject is not taught in this class.")
        if subject["status"] != "active":
            raise invalid("subject_id", "That subject is inactive.")
        term = await self._term_for(cls, data.get("term_id"), data["deadline"])
        now = self.clock()
        doc = {"title": data["title"], "description": data.get("description") or None, "class_id": cls["_id"],
               "subject_id": subject_oid, "term_id": term["_id"], "maximum_marks": data["maximum_marks"],
               "deadline": data["deadline"], "scores": [], "created_by": actor["_id"], "created_at": now, "updated_at": now}
        stored = await self.repos.assignments.insert(doc)
        await self.audit.record("assignment.create", actor=actor, entity="assignment", entity_id=stored["_id"], ip=ip,
                                meta={"title": doc["title"], "class_id": cls["_id"], "subject_id": subject_oid,
                                      "maximum_marks": doc["maximum_marks"], "deadline": doc["deadline"]})
        return (await self.views([stored]))[0]

    async def update(self, *, actor: dict, assignment_id: str, data: dict, ip: str) -> dict:
        doc = await self._get(assignment_id)
        if actor["role"] != "teacher":
            raise forbidden()
        await self.scope.teaching_class(actor, doc["class_id"])
        if doc["created_by"] != actor["_id"]:
            raise AppError(403, "FORBIDDEN", "Only the teacher who created this assignment can edit it.")
        changes: dict[str, Any] = {}
        for field in ("title", "maximum_marks", "deadline"):
            if data.get(field) is not None and data[field] != doc[field]:
                changes[field] = data[field]
        if "description" in data and (data["description"] or None) != doc.get("description"):
            changes["description"] = data["description"] or None
        if "maximum_marks" in changes:
            highest = max((s["marks_obtained"] for s in doc["scores"]), default=0)
            if changes["maximum_marks"] < highest:
                raise invalid("maximum_marks", f"A student already has {highest:g} marks; the maximum cannot be lower.")
        if changes:
            changes["updated_at"] = self.clock()
            await self.repos.assignments.update(doc["_id"], set_fields=changes)
            await self.audit.record("assignment.update", actor=actor, entity="assignment", entity_id=doc["_id"], ip=ip,
                                    meta=changed_fields(doc, changes, ("title", "description", "maximum_marks", "deadline")))
        return (await self.views([await self.repos.assignments.get(doc["_id"])]))[0]

    # ================================================================== scores
    async def save_scores(self, *, actor: dict, assignment_id: str, entries: list[dict], ip: str) -> dict:
        doc = await self._get(assignment_id)
        cls = await self.scope.teaching_class(actor, doc["class_id"])
        ids = [ObjectId(e["student_id"]) for e in entries]
        if len(set(ids)) != len(ids):
            raise invalid("scores", "Each student can appear only once.")
        existing = {s["student_id"]: s for s in doc["scores"]}
        students = await self.repos.student_records.get_many(ids)
        now = self.clock()
        new_scores = dict(existing)
        added, changed, removed = [], [], []
        for i, (sid, e) in enumerate(zip(ids, entries)):
            marks, submitted = e.get("marks_obtained"), e.get("submitted_at")
            if marks is None:
                if sid in new_scores:
                    removed.append({"student_id": sid, "from": new_scores.pop(sid)["marks_obtained"]})
                continue
            if marks > doc["maximum_marks"]:
                raise invalid(f"scores.{i}.marks_obtained", f"Marks cannot be more than {doc['maximum_marks']:g}.")
            if submitted is not None and submitted > now:
                raise invalid(f"scores.{i}.submitted_at", "The submission time cannot be in the future.")
            student = students.get(sid)
            if sid not in existing:
                if student is None or student["class_id"] != cls["_id"]:
                    raise invalid(f"scores.{i}.student_id", "This student is not enrolled in the class.")
                if student["status"] != "active":
                    raise invalid(f"scores.{i}.student_id", f"{student['full_name']} is inactive.")
            old = existing.get(sid)
            if old is not None and old["marks_obtained"] == marks and old.get("submitted_at") == submitted:
                continue
            new_scores[sid] = {"student_id": sid, "marks_obtained": marks, "submitted_at": submitted,
                               "graded_by": actor["_id"], "graded_at": now}
            if old is None:
                added.append({"student_id": sid, "to": marks})
            else:
                changed.append({"student_id": sid, "from": old["marks_obtained"], "to": marks})
        if len(new_scores) > MAX_SCORES:
            raise invalid("scores", f"An assignment can hold at most {MAX_SCORES} scores.")
        if added or changed or removed:
            matched = await self.repos.assignments.update_where(
                {"_id": doc["_id"], "updated_at": doc["updated_at"]},
                {"$set": {"scores": list(new_scores.values()), "updated_at": now}})
            if matched == 0:
                raise AppError(409, "CONFLICT", "Someone else saved scores for this assignment just now. Reload and try again.")
            await self.audit.record("assignment.scores", actor=actor, entity="assignment", entity_id=doc["_id"], ip=ip,
                                    meta=jsonable({"added": added, "changed": changed, "removed": removed}))
        return {**(await self.detail(actor=actor, assignment_id=str(doc["_id"]))),
                "saved": {"added": len(added), "changed": len(changed), "removed": len(removed)}}

    # ================================================================== reading
    async def list(self, *, actor: dict, class_id: str | None, subject_id: str | None, term_id: str | None,
                   status: str | None, skip: int, limit: int) -> tuple[list[dict], int]:
        query: dict[str, Any] = dict(await self.scope.class_filter(actor))
        if class_id:
            query["class_id"] = (await self.scope.get_class(actor, class_id))["_id"]
        if subject_id:
            query["subject_id"] = oid_or_404(subject_id, "Subject")
        if term_id:
            query["term_id"] = oid_or_404(term_id, "Academic term")
        sort = [("deadline", -1)]
        if status == "active":
            query["deadline"] = {"$gt": self.clock()}
        elif status in ("grading", "completed"):
            query["deadline"] = {"$lte": self.clock()}
            views = [v for v in await self.views(await self.repos.assignments.find(query, sort)) if v["status"] == status]
            return views[skip: skip + limit], len(views)
        docs, total = await self.repos.assignments.list(query, sort, skip, limit)
        return await self.views(docs), total

    async def detail(self, *, actor: dict, assignment_id: str) -> dict:
        doc = await self._readable(actor, assignment_id)
        view = (await self.views([doc]))[0]
        effective, _ = await self.settings.effective()
        thresholds = effective["category_thresholds"]
        roster = await self.repos.student_records.roster(doc["class_id"])
        scores = {s["student_id"]: s for s in doc["scores"]}
        others = await self.repos.student_records.get_many([sid for sid in scores if sid not in {r["_id"] for r in roster}])
        graders = await self.repos.users.get_many([s["graded_by"] for s in doc["scores"]])
        rows = []
        for s in roster + list(others.values()):
            score = scores.get(s["_id"])
            pct = round1(score["marks_obtained"] / doc["maximum_marks"] * 100) if score else None
            rows.append({"student": {**ref_student(s), "email": s["email"]}, "enrolled": s["class_id"] == doc["class_id"] and s["status"] == "active",
                         "marks_obtained": score["marks_obtained"] if score else None, "pct": pct, "category": category(pct, thresholds),
                         "submitted_at": score.get("submitted_at") if score else None,
                         "late": bool(score and score.get("submitted_at") and score["submitted_at"] > doc["deadline"]),
                         "graded_at": score["graded_at"] if score else None,
                         "graded_by": ref_user(graders.get(score["graded_by"])) if score else None})
        return {**view, "scores": rows}

    async def for_student(self, *, actor: dict, student_id: str, term_id: str | None) -> dict:
        student = await self.scope.student_for_path(actor, student_id)
        sid = student["_id"]
        query: dict[str, Any] = {"$or": [{"class_id": student["class_id"]}, {"scores.student_id": sid}]}
        if term_id:
            query["term_id"] = oid_or_404(term_id, "Academic term")
        docs = await self.repos.assignments.find(query, [("deadline", -1)])
        effective, _ = await self.settings.effective()
        now = self.clock()
        items = []
        for d, view in zip(docs, await self.views(docs)):
            score = next((s for s in d["scores"] if s["student_id"] == sid), None)
            if score is not None:
                late = bool(score.get("submitted_at") and score["submitted_at"] > d["deadline"])
                state = "late" if late else "graded"
            elif d["deadline"] > now:
                state = "open"
            elif d["deadline"] < student["enrollment_date"]:
                continue  # due before the student enrolled
            else:
                state = "missing"
            pct = round1(score["marks_obtained"] / d["maximum_marks"] * 100) if score else None
            items.append({**{k: view[k] for k in ("id", "title", "class", "subject", "term", "maximum_marks", "deadline", "status", "avg_pct")},
                          "marks_obtained": score["marks_obtained"] if score else None, "pct": pct,
                          "category": category(pct, effective["category_thresholds"]),
                          "submitted_at": score.get("submitted_at") if score else None, "state": state})
        graded = [i["pct"] for i in items if i["pct"] is not None]
        return {"student": ref_student(student), "items": items, "total": len(items),
                "average_pct": round1(sum(graded) / len(graded)) if graded else None}
