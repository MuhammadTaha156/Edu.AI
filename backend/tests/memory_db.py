"""In-memory stand-in for the subset of PyMongo's async collection API the repositories use.

Unique indexes (including partial filters and case-insensitive collations) are read from the production index
definitions in app/db/indexes.py, so duplicate handling matches MongoDB. The contract tests in
tests/test_academic_contract.py run the same assertions against this and against a real MongoDB throwaway database.

Supported: insert_one, find_one, find().sort().skip().limit().to_list(), count_documents, update_one (upsert,
$set, $unset, $setOnInsert), update_many. Query operators: equality (with array-contains), $in, $nin, $ne, $gt, $gte,
$lt, $lte, $exists, $regex/$options, $type, $or, $and.
"""
from __future__ import annotations

import copy
import functools
import re
from types import SimpleNamespace
from typing import Any

import bson
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.db.indexes import ALL_INDEXES

_MISSING = object()


def _encodable(doc: dict) -> None:
    """MongoDB stores BSON only: refuse what the real driver would refuse (for example a bare datetime.date)."""
    bson.encode(doc)


def _get(doc: Any, path: str) -> Any:
    cur = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list):
            values = [item.get(part, _MISSING) for item in cur if isinstance(item, dict)]
            values = [v for v in values if v is not _MISSING]
            if not values:
                return _MISSING
            cur = values
        else:
            return _MISSING
    return cur


def _set(doc: dict, path: str, value: Any) -> None:
    parts = path.split(".")
    cur = doc
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = copy.deepcopy(value)


def _unset(doc: dict, path: str) -> None:
    parts = path.split(".")
    cur: Any = doc
    for part in parts[:-1]:
        cur = cur.get(part) if isinstance(cur, dict) else None
        if cur is None:
            return
    if isinstance(cur, dict):
        cur.pop(parts[-1], None)


_TYPES = {
    "string": lambda v: isinstance(v, str),
    "objectId": lambda v: isinstance(v, ObjectId),
    "bool": lambda v: isinstance(v, bool),
    "date": lambda v: hasattr(v, "isoformat") and hasattr(v, "hour"),
    "array": lambda v: isinstance(v, list),
}


def _compare(a: Any, b: Any) -> int | None:
    try:
        return (a > b) - (a < b)
    except TypeError:
        return None


def _match_value(value: Any, cond: Any) -> bool:
    if isinstance(cond, dict) and any(k.startswith("$") for k in cond):
        return all(_match_operator(value, op, arg, cond) for op, arg in cond.items() if op != "$options")
    if value is _MISSING:
        return cond is None
    if isinstance(value, list) and not isinstance(cond, list):
        return cond in value
    return value == cond


def _match_operator(value: Any, op: str, arg: Any, cond: dict) -> bool:
    candidates = value if isinstance(value, list) else [value]
    if op == "$in":
        if value is _MISSING:
            return None in arg
        return any(c in arg for c in candidates)
    if op == "$nin":
        return value is _MISSING or not any(c in arg for c in candidates)
    if op == "$ne":
        if value is _MISSING:
            return arg is not None
        return arg not in candidates if isinstance(value, list) else value != arg
    if op == "$exists":
        return (value is not _MISSING) == bool(arg)
    if op == "$type":
        return value is not _MISSING and _TYPES[arg](value)
    if op == "$regex":
        flags = re.IGNORECASE if "i" in cond.get("$options", "") else 0
        return any(isinstance(c, str) and re.search(arg, c, flags) for c in candidates)
    if op in ("$gt", "$gte", "$lt", "$lte"):
        if value is _MISSING or value is None:
            return False
        for c in candidates:
            r = _compare(c, arg)
            if r is not None and {"$gt": r > 0, "$gte": r >= 0, "$lt": r < 0, "$lte": r <= 0}[op]:
                return True
        return False
    raise NotImplementedError(op)


def matches(doc: dict, query: dict | None) -> bool:
    for key, cond in (query or {}).items():
        if key == "$or":
            if not any(matches(doc, q) for q in cond):
                return False
        elif key == "$and":
            if not all(matches(doc, q) for q in cond):
                return False
        elif not _match_value(_get(doc, key), cond):
            return False
    return True


def _sort_key_cmp(spec: list[tuple[str, int]]):
    def cmp(a: dict, b: dict) -> int:
        for field, direction in spec:
            va, vb = _get(a, field), _get(b, field)
            va = None if va is _MISSING else va
            vb = None if vb is _MISSING else vb
            if va == vb:
                continue
            if va is None:
                r = -1
            elif vb is None:
                r = 1
            else:
                r = _compare(va, vb)
                if r is None:
                    r = _compare(str(va), str(vb)) or 0
            if r:
                return r * direction
        return 0

    return functools.cmp_to_key(cmp)


# ------------------------------------------------------------------------------------------- aggregation
# The subset of the aggregation framework the repositories use. Real-MongoDB contract tests run the same
# pipelines against Atlas, so this cannot silently drift.
#   stages:       $match, $group, $sort, $skip, $limit, $unwind (string form), $project (inclusion and expressions), $count
#   expressions:  "$field.path", literals, $divide, $multiply, $add, $subtract, $cond [if, then, else], $eq, $in, $ifNull
#   accumulators: $sum, $avg, $min, $max, $first, $last, $push, $addToSet


class _AsyncRows:
    def __init__(self, rows: list[dict]):
        self._rows = rows

    def __aiter__(self):
        self._it = iter(self._rows)
        return self

    async def __anext__(self):
        try:
            return next(self._it)
        except StopIteration:
            raise StopAsyncIteration from None

    async def to_list(self, length: int | None = None):
        return list(self._rows)


def _expr(doc: dict, e: Any) -> Any:
    if isinstance(e, str) and e.startswith("$"):
        v = _get(doc, e[1:])
        return None if v is _MISSING else v
    if isinstance(e, dict) and len(e) == 1:
        (op, args), = e.items()
        if op == "$divide":
            a, b = (_expr(doc, x) for x in args)
            return None if a is None or not b else a / b
        if op == "$multiply":
            vals = [_expr(doc, x) for x in args]
            if any(v is None for v in vals):
                return None
            out = 1
            for v in vals:
                out *= v
            return out
        if op == "$add":
            vals = [_expr(doc, x) for x in args]
            return None if any(v is None for v in vals) else sum(vals)
        if op == "$subtract":
            a, b = (_expr(doc, x) for x in args)
            return None if a is None or b is None else a - b
        if op == "$cond":
            cond, then, other = args if isinstance(args, list) else (args["if"], args["then"], args["else"])
            return _expr(doc, then) if _expr(doc, cond) else _expr(doc, other)
        if op == "$eq":
            a, b = (_expr(doc, x) for x in args)
            return a == b
        if op == "$in":
            a, b = _expr(doc, args[0]), _expr(doc, args[1])
            return a in (b or [])
        if op == "$ifNull":
            a = _expr(doc, args[0])
            return _expr(doc, args[1]) if a is None else a
        if not op.startswith("$"):
            return {op: _expr(doc, args)}
        raise NotImplementedError(op)
    if isinstance(e, dict):
        return {k: _expr(doc, v) for k, v in e.items()}
    return e


def _accumulate(op: str, values: list[Any]) -> Any:
    present = [v for v in values if v is not None]
    if op == "$sum":
        return sum(v for v in present if isinstance(v, (int, float)) and not isinstance(v, bool))
    if op == "$avg":
        nums = [v for v in present if isinstance(v, (int, float)) and not isinstance(v, bool)]
        return sum(nums) / len(nums) if nums else None
    if op == "$min":
        return min(present) if present else None
    if op == "$max":
        return max(present) if present else None
    if op == "$first":
        return values[0] if values else None
    if op == "$last":
        return values[-1] if values else None
    if op == "$push":
        return list(values)
    if op == "$addToSet":
        out: list = []
        for v in values:
            if v not in out:
                out.append(v)
        return out
    raise NotImplementedError(op)


def _hashable(v: Any) -> Any:
    if isinstance(v, dict):
        return tuple(sorted((k, _hashable(x)) for k, x in v.items()))
    if isinstance(v, list):
        return tuple(_hashable(x) for x in v)
    return v


def run_pipeline(docs: list[dict], pipeline: list[dict]) -> list[dict]:
    for stage in pipeline:
        (name, spec), = stage.items()
        if name == "$match":
            docs = [d for d in docs if matches(d, spec)]
        elif name == "$group":
            groups: dict[Any, dict] = {}
            members: dict[Any, list[dict]] = {}
            for d in docs:
                key = _expr(d, spec["_id"])
                h = _hashable(key)
                if h not in groups:
                    groups[h] = {"_id": key}
                    members[h] = []
                members[h].append(d)
            out = []
            for h, row in groups.items():
                for field, acc in spec.items():
                    if field == "_id":
                        continue
                    (op, arg), = acc.items()
                    row[field] = _accumulate(op, [_expr(m, arg) for m in members[h]])
                out.append(row)
            docs = out
        elif name == "$sort":
            docs = sorted(docs, key=_sort_key_cmp(list(spec.items())))
        elif name == "$skip":
            docs = docs[spec:]
        elif name == "$limit":
            docs = docs[:spec]
        elif name == "$unwind":
            path = spec[1:] if isinstance(spec, str) else spec["path"][1:]
            out = []
            for d in docs:
                values = _get(d, path)
                if isinstance(values, list):
                    for v in values:
                        nd = copy.deepcopy(d)
                        _set(nd, path, v)
                        out.append(nd)
            docs = out
        elif name == "$project":
            out = []
            for d in docs:
                row = {} if spec.get("_id", 1) == 0 else {"_id": d.get("_id")}
                for field, val in spec.items():
                    if field == "_id":
                        continue
                    if val in (1, True):
                        v = _get(d, field)
                        if v is not _MISSING:
                            _set(row, field, v)
                    elif val not in (0, False):
                        _set(row, field, _expr(d, val))
                out.append(row)
            docs = out
        elif name == "$count":
            docs = [{spec: len(docs)}] if docs else []
        else:
            raise NotImplementedError(name)
    return docs


class MemoryCursor:
    def __init__(self, docs: list[dict]):
        self._docs = docs
        self._sort: list[tuple[str, int]] = []
        self._skip = 0
        self._limit = 0

    def sort(self, spec):
        self._sort = list(spec)
        return self

    def skip(self, n: int):
        self._skip = n
        return self

    def limit(self, n: int):
        self._limit = n
        return self

    async def to_list(self, length: int | None = None):
        docs = sorted(self._docs, key=_sort_key_cmp(self._sort)) if self._sort else list(self._docs)
        docs = docs[self._skip :]
        cap = self._limit or length
        if cap:
            docs = docs[:cap]
        return [copy.deepcopy(d) for d in docs]


class MemoryCollection:
    def __init__(self, name: str):
        self.name = name
        self.docs: dict[Any, dict] = {}
        self._unique = []
        for model in ALL_INDEXES.get(name, []):
            spec = model.document
            if spec.get("unique"):
                self._unique.append(
                    (spec["name"], list(spec["key"].keys()), spec.get("partialFilterExpression"),
                     bool(spec.get("collation", {}).get("strength", 3) <= 2))
                )

    # ---------------------------------------------------------------- uniqueness
    def _key(self, doc: dict, fields: list[str], case_insensitive: bool):
        values = []
        for f in fields:
            v = _get(doc, f)
            v = None if v is _MISSING else v
            if case_insensitive and isinstance(v, str):
                v = v.casefold()
            values.append(repr(v) if isinstance(v, (list, dict)) else v)
        return tuple(values)

    def _check_unique(self, candidate: dict, ignore_id: Any = None) -> None:
        for name, fields, partial, ci in self._unique:
            if partial is not None and not matches(candidate, partial):
                continue
            key = self._key(candidate, fields, ci)
            for other in self.docs.values():
                if other["_id"] == ignore_id or (partial is not None and not matches(other, partial)):
                    continue
                if self._key(other, fields, ci) == key:
                    raise DuplicateKeyError(f"E11000 duplicate key error collection: test.{self.name} index: {name} dup key", 11000)

    # ---------------------------------------------------------------- API
    async def insert_one(self, doc: dict):
        stored = copy.deepcopy(doc)
        stored.setdefault("_id", ObjectId())
        _encodable(stored)
        if stored["_id"] in self.docs:
            raise DuplicateKeyError(f"E11000 duplicate key error collection: test.{self.name} index: _id_ dup key", 11000)
        self._check_unique(stored)
        self.docs[stored["_id"]] = stored
        return SimpleNamespace(inserted_id=stored["_id"])

    async def find_one(self, query: dict | None = None, projection: Any = None):
        for doc in self.docs.values():
            if matches(doc, query):
                return copy.deepcopy(doc)
        return None

    def find(self, query: dict | None = None, projection: Any = None) -> MemoryCursor:
        return MemoryCursor([d for d in self.docs.values() if matches(d, query)])

    async def count_documents(self, query: dict | None = None) -> int:
        return sum(1 for d in self.docs.values() if matches(d, query))

    async def aggregate(self, pipeline: list[dict]):
        """Like PyMongo's async aggregate: awaiting it returns an async-iterable cursor."""
        return _AsyncRows(run_pipeline([copy.deepcopy(d) for d in self.docs.values()], pipeline))

    async def bulk_write(self, requests: list, ordered: bool = True):
        """UpdateOne requests only (what the repositories send). Reads the request's filter, update and upsert flag."""
        matched = modified = upserted = 0
        for req in requests:
            result = await self.update_one(req._filter, req._doc, upsert=req._upsert)
            matched += result.matched_count
            modified += result.modified_count
            upserted += int(result.upserted_id is not None)
        return SimpleNamespace(matched_count=matched, modified_count=modified, upserted_count=upserted)

    def _apply(self, doc: dict, update: dict, inserting: bool) -> dict:
        new = copy.deepcopy(doc)
        for path, value in update.get("$set", {}).items():
            _set(new, path, value)
        for path, value in update.get("$inc", {}).items():
            current = _get(new, path)
            _set(new, path, (0 if current is _MISSING or current is None else current) + value)
        for path in update.get("$unset", {}):
            _unset(new, path)
        if inserting:
            for path, value in update.get("$setOnInsert", {}).items():
                _set(new, path, value)
        return new

    async def update_one(self, query: dict, update: dict, upsert: bool = False):
        for doc_id, doc in self.docs.items():
            if matches(doc, query):
                new = self._apply(doc, update, inserting=False)
                _encodable(new)
                self._check_unique(new, ignore_id=doc_id)
                modified = new != doc
                self.docs[doc_id] = new
                return SimpleNamespace(matched_count=1, modified_count=int(modified), upserted_id=None)
        if upsert:
            base = {k: v for k, v in query.items() if not k.startswith("$") and not isinstance(v, dict)}
            new = self._apply(base, update, inserting=True)
            new.setdefault("_id", ObjectId())
            _encodable(new)
            self._check_unique(new)
            self.docs[new["_id"]] = new
            return SimpleNamespace(matched_count=0, modified_count=0, upserted_id=new["_id"])
        return SimpleNamespace(matched_count=0, modified_count=0, upserted_id=None)

    async def update_many(self, query: dict, update: dict):
        matched = modified = 0
        for doc_id, doc in list(self.docs.items()):
            if matches(doc, query):
                new = self._apply(doc, update, inserting=False)
                self._check_unique(new, ignore_id=doc_id)
                matched += 1
                modified += int(new != doc)
                self.docs[doc_id] = new
        return SimpleNamespace(matched_count=matched, modified_count=modified)


class MemoryDatabase:
    def __init__(self) -> None:
        self._collections: dict[str, MemoryCollection] = {}

    def __getitem__(self, name: str) -> MemoryCollection:
        if name not in self._collections:
            self._collections[name] = MemoryCollection(name)
        return self._collections[name]
