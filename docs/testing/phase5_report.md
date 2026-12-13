# Phase 5: Core academic management, verification report

Date: December 13, 2026. Every number below comes from runs on the development machine (Windows, Python 3.14.10, Node 26.13.1).
Scope: implementation_plan.md Revision 3, Phase 5 (FR-03 to FR-06, D-03), with the Phase 4 deviations you accepted.

## 1. Results

| Suite | Result |
|---|---|
| Backend unit and integration tests (in-memory database) | 439 passed, 37 skipped (the skipped tests are real-MongoDB variants); 53 new |
| Real-MongoDB contract tests (Phase 3, 4 and 5 repositories; throwaway database, dropped afterwards) | 64 passed, 5 skipped (in-memory variants of MongoDB-only checks) |
| Frontend tests (Vitest and Testing Library) | 194 passed in 18 files; 34 new |
| Frontend lint (`oxlint --deny-warnings`) | 0 errors, 0 warnings |
| Production build, then `npm run verify:bundle` | builds; no development-only markers; no chunk over Vite's 500 kB warning |
| Phase 5 API end to end (real uvicorn, real Atlas throwaway database) | 65 / 65 checks |
| Phase 5 browser end to end (headless Edge, real React app, real backend) | 35 / 35 checks; 17 screenshots in `docs/testing/phase5-screenshots/` |
| Regression: Phase 3 API end to end | 47 / 47 (one check added for the schema) |
| Regression: Phase 4 API end to end | 49 / 49 |

Every record used in these runs was created by the tests through the API, in throwaway databases that were dropped afterwards.
Nothing was seeded, and no record was fabricated in the real database.

## 2. What was built

### Backend (`/api/v1`)

| Area | Endpoints | Rules |
|---|---|---|
| Students (10.4) | `GET/POST /students`, `GET/PATCH/DELETE /students/{id}`, `GET /students/{id}/history`; `me` for the signed-in student | The Student ID is generated as `STU-<enrollment year>-NNNN` (D-09) and never comes from the client. One class per student; the department follows the class. The email can change only until an account is linked. Only administrators deactivate or reactivate; nothing is deleted. Creating a record never creates a login (D-01). |
| Rosters (deferred from Phase 4) | `GET /classes/{id}/students` | Active students with attendance % (overall or per subject) and average marks for the current term. |
| Attendance (10.5) | `POST /attendance` (whole sheet, one bulk upsert), `GET /attendance`, `GET /attendance/student/{id}`, `GET /attendance/summary/{id}`, `GET /attendance/class-summary` | One record per student, subject and day; saving again replaces. Only a teacher assigned to the class records attendance. No future dates. The date must fall inside a term of the class's academic year. Students on a sheet must be active and enrolled in the class. |
| Assignments (10.6) | `GET/POST /assignments`, `GET/PATCH /assignments/{id}`, `PUT /assignments/{id}/scores`, `GET /assignments/student/{id}` | Scores are embedded in `scores[]`, at most 300 (D-18 condition 1). Marks must be between 0 and the maximum, no student may appear twice, and a new score needs a student enrolled in the class. Saving uses compare-and-set, so concurrent saves return 409 instead of overwriting. Only the creator edits an assignment. Status is derived, not stored: active, grading or completed. |
| Examinations (10.6) | `POST /academic-records`, `GET /academic-records/exams`, `GET /academic-records/exams/{group}`, `PUT /academic-records/exams/{group}/records`, `GET /academic-records`, `GET /academic-records/student/{id}`, `PATCH /academic-records/{id}` | No examinations collection (D-18 condition 7). A session is the set of records sharing one server-made `exam_group_id`. Types are quiz, midterm, final and previous. The date may not be in the future, and must fall inside the term unless the type is `previous`. Results are never deleted; corrections are audited with the old and new value. |
| Engagement (D-03) | `PUT /engagement/study-hours`, `GET /engagement/study-hours/{id or me}`, `PUT/GET /engagement/participation`, `PATCH /engagement/{id}` | Every rule in 4.4.3 applies: ranges and steps (taken from settings), Monday and month-start alignment, current or previous period only, ownership, source, one record per period, and `revision` incremented on each edit with the old value in the audit log. Administrator corrections need a reason. `get_engagement_features()` is ready for Phase 10. |

Every Phase 5 write is audited, and the real-stack run checked each action: `student.create`, `student.update`, `student.deactivate`,
`student.reactivate`, `attendance.save`, `assignment.create`, `assignment.update`, `assignment.scores`, `exam.create`,
`exam.results_added`, `academic_record.correct`, `engagement.study_hours`, `engagement.participation` and `engagement.correct`.

### Frontend

| Screen | Route | Design |
|---|---|---|
| Student Directory, Add/Edit Student, Deactivate | `/students` | `edu.ai_student_directory`, plus a status and performance filter; filters and page are kept in the URL |
| Student Profile with Overview, Attendance, Assignments, Examinations, Academic History, ML Prediction and Interventions tabs | `/students/:id` | `edu.ai_student_profile` (deviations in section 4) |
| My Academic Record (the student's own profile, read-only) | `/my-record`, from the user menu | `edu.ai_student_profile` |
| Attendance Management (teachers record, administrators view, students see their own) | `/attendance` | `edu.ai_attendance_management` |
| Assignments & Examinations, two tabs, each a sidebar page | `/assignments`, `/examinations` | `edu.ai_assignments_examinations` |
| Class Participation grid | `/participation` (linked from Attendance) | design addition (D-03) |
| Log study hours card | Student Dashboard | design addition (D-03) |
| Class roster in the class detail; teacher filter on the class list | `/classes` | Phase 4 design addition, extended |

### Bundle (lazy-loaded routes)

Each built page is now its own chunk, loaded on first visit. The sign-in screens and the app shell stay in the main bundle.

| | Before (Phase 4) | After |
|---|---|---|
| Main bundle | 508 kB (one file, all pages) | 449 kB / 144 kB gzip: React DOM, React Router and Axios make up nearly all of it |
| Charts (Recharts) | not used by any production page | 397 kB / 113 kB gzip, loaded only by pages that draw charts |
| Pages | in the main bundle | 2 to 52 kB each |

The design did not change. The only visible difference is a short skeleton the first time a page is opened.

## 3. Database

- **Phase 5 validators:** `$jsonSchema` validators are now on `students`, `attendance`, `assignments`, `academic_records` and
  `student_engagement`. All five were empty in the real database when the validators were added. `users`, `revoked_tokens`
  and `audit_logs` still have none.
- **Indexes:** no new indexes. Phase 5 uses the ones created in Phase 4 from section 9.1.
- **Real `edu_ai` migration:**
  - Before: `--check` reported 5 missing validators.
  - Apply: additive only; no collections created and no documents changed.
  - After: `--check` reports "Up to date."
- **Data preserved:** `users` still has 2 active administrators and `audit_logs` still has 2 entries. Every other collection is
  empty. No test databases are left over.
- **Statistics:** computed with MongoDB aggregation pipelines that start with `$match`. The in-memory test database runs the same
  pipelines, and `tests/test_records_contract.py` checks them against Atlas.

## 4. Decisions and deviations (for approval)

| # | Item | What was done |
|---|---|---|
| 1 | D-05 Leave in attendance % (proposed default) | Leave counts as a held class that was not attended: `present / (present + absent + leave)`. |
| 2 | D-06 CGPA and rank (proposed default) | Dropped. The profile's CGPA card shows the average assignment score instead. The design's letter-grade badges (A, B, D) show the D-04 performance category instead, because the PRD defines no grading scale. |
| 3 | D-09 Student ID format (proposed default) | `STU-<enrollment year>-NNNN`, generated by the server, at most 9999 per year. |
| 4 | "Future date" without an institution time zone | The server has no institution time zone. A date counts as future only if it is after today everywhere (up to UTC+14). Entry windows accept any date that is today somewhere. So on a Sunday afternoon in UTC, next week's study hours are accepted, because Monday has already started in UTC+14. Adding an institution time zone setting would remove this tolerance. |
| 5 | Enrollment | One class at a time; the department is taken from the class. Moving a student keeps every record, and each record stores its own class. A class change appears in the audit log, not in a separate enrollment history. |
| 6 | Teacher scope | A teacher assigned to a class may record any of its subjects, because classes have no per-subject teacher mapping. Teachers see a student while the student is in one of their classes. Anything else returns 404 (no probing). |
| 7 | Who records | Per the plan, teachers record attendance, assignments, marks and participation. Administrators view all of it, correct examination marks and engagement values with a reason, and deactivate students. |
| 8 | Directory figures | Average marks (examination results only, per 4.2.3), attendance % and performance status cover the current term, or all records when no term is current. The plan's `risk` filter waits for ML (Phase 12). A performance filter is provided now. |
| 9 | Student Profile | Export Report (Phase 13) and Log Intervention (Phase 12) are left out. ML Prediction and Interventions are marked pending, and LMS engagement is removed (K-02). With fewer than two terms, the performance trend plots each examination in date order; there is no class-average line yet. The design's "Academic Risk Indicators" are labelled "Academic Indicators": observed facts, not a risk prediction. |
| 10 | Log study hours card | Placed above the Phase 6 dashboard placeholder for students, as D-03 specifies. The rest of the dashboard is still Phase 6. |
| 11 | Deactivating a student | Deactivating the record does not deactivate a linked sign-in account; that is managed under Users & Teachers. |

## 5. Defects found and fixed during verification

| Defect | How it was found | Fix |
|---|---|---|
| `attendance.save` and `exam.create` audit entries were not stored: BSON has no date-only type, and audit writes are best-effort, so the error was swallowed | Real-stack API run (audit check) | The audit service writes calendar dates as ISO text. The in-memory test database now refuses anything BSON cannot encode, so this class of bug fails unit tests. A regression test was added. |
| After a teacher signed out, the next user to sign in was sent to the teacher's last page (a student saw a 403) | Browser run | An explicit sign-out no longer remembers the page. Expired or revoked sessions still return to the page. A test was added. |
| Add Examination Results showed "Choose the academic term" if Next was pressed before the terms loaded | Browser run | Next is disabled until the terms have loaded. |
| Invalid `exclusiveMinimum` syntax in two validators | Real-MongoDB contract tests | Uses `minimum` with `exclusiveMinimum: true`. |
| Older test files rendered new pages without mocking the records API, which would have reached a real server | A new global guard in the test setup that fails any unmocked HTTP request | Mocks added; the guard stays in place for all future tests. |

## 6. Known limits

- The performance filter, and the grading or completed status filters for assignments, are applied after computing the derived
  values. They are bounded by the actor's scope but not paged in the database.
- Participation saves one database round trip per student. Attendance and marks use one bulk write per sheet.
- Frontend tests allow up to 5 s for each wait, because lazy page chunks compile slowly when 18 files run in parallel.
- ML remains pending (Smart App Control). Email remains log-only (D-02).

## 7. Files

**Backend, new:**
- `app/repositories/records.py`
- `app/schemas/students.py`, `app/schemas/records.py`
- `app/routers/students.py`, `app/routers/records.py`
- `app/services/` modules: `scope.py`, `metrics.py`, `students_service.py`, `attendance_service.py`, `assignments_service.py`,
  `academic_records_service.py`, `engagement_service.py`
- `tests/records_helpers.py`, `tests/test_records_contract.py`
- Integration tests: `tests/integration/test_students.py`, `test_attendance.py`, `test_assessments.py`, `test_engagement.py`

**Backend, changed:**
- `app/db/indexes.py` (Phase 5 validators)
- `app/repositories/collection.py` (find, aggregate, bulk upsert, compare-and-set update)
- `app/repositories/academic.py` (term covering a date)
- `app/repositories/container.py`, `app/main.py`
- `app/services/audit.py` (BSON-safe dates)
- `tests/memory_db.py` (aggregation, bulk write, `$inc`, BSON check)
- `tests/fakes.py` (shared students collection)
- `tests/test_academic_contract.py`

**Frontend, new:**
- `src/api/records.js`, `src/hooks/useUrlPagedList.js`
- Feature folders: `src/features/students/*`, `attendance/*`, `assessments/*`, `engagement/*`, `records/*`
- `src/features/shared/DashboardPage.jsx`

**Frontend, changed:**
- `src/app/router.jsx` (lazy routes), `src/app/navigation.js` (three extra pages, breadcrumb parent)
- `src/app/guards.jsx`, `src/features/auth/AuthProvider.jsx` (sign-out)
- `src/components/layout/Topbar.jsx`, `src/components/layout/UserMenu.jsx`
- `src/features/structure/ClassesTab.jsx` (roster, teacher filter)
- `src/tests/setup.js` (network guard, wait timeout)
- Tests: `guards.test.jsx`, `structure.test.jsx`
