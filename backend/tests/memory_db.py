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

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.db.indexes import ALL_INDEXES

_MISSING = object()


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

    def _apply(self, doc: dict, update: dict, inserting: bool) -> dict:
        new = copy.deepcopy(doc)
        for path, value in update.get("$set", {}).items():
            _set(new, path, value)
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
                self._check_unique(new, ignore_id=doc_id)
                modified = new != doc
                self.docs[doc_id] = new
                return SimpleNamespace(matched_count=1, modified_count=int(modified), upserted_id=None)
        if upsert:
            base = {k: v for k, v in query.items() if not k.startswith("$") and not isinstance(v, dict)}
            new = self._apply(base, update, inserting=True)
            new.setdefault("_id", ObjectId())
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
