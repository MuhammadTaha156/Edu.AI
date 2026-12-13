"""Apply the database schema: the 16 approved collections, their indexes, and the Phase 4 validators. Idempotent.

Usage (from the backend folder, venv active):
    python scripts/create_indexes.py            # apply
    python scripts/create_indexes.py --check    # report only, change nothing

Additive only: it creates missing collections, indexes and validators. It never deletes or modifies documents and never
drops anything. Validators apply to departments, subjects, academic_terms, classes and system_settings only, so existing
authentication documents (users, students, revoked_tokens) are never rejected. Uses the settings in backend/.env;
set DB_NAME in the environment to target another database.
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import AsyncMongoClient  # noqa: E402

from app.core.config import ConfigurationError, load_settings  # noqa: E402
from app.db.indexes import ALL_INDEXES, COLLECTIONS, VALIDATORS, ensure_schema  # noqa: E402


async def report(db) -> int:
    existing = set(await db.list_collection_names())
    infos = {c["name"]: c async for c in await db.list_collections()}
    missing_total = 0
    for name in COLLECTIONS:
        if name not in existing:
            print(f"  {name}: MISSING collection")
            missing_total += 1
            continue
        present = set((await db[name].index_information()).keys())
        wanted = {m.document["name"] for m in ALL_INDEXES[name]}
        missing = sorted(wanted - present)
        has_validator = bool(infos[name].get("options", {}).get("validator"))
        count = await db[name].estimated_document_count()
        flag = "" if not missing and (has_validator or name not in VALIDATORS) else "  <- needs update"
        print(f"  {name}: {count} documents, {len(wanted) - len(missing)}/{len(wanted)} indexes, "
              f"validator={'yes' if has_validator else ('no' if name in VALIDATORS else 'n/a')}{flag}")
        missing_total += len(missing) + (1 if name in VALIDATORS and not has_validator else 0)
    return missing_total


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="report the current state without changing anything")
    args = parser.parse_args()
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(f"CONFIGURATION PROBLEM:\n{exc}")
        return 1
    client = AsyncMongoClient(settings.mongodb_uri.get_secret_value(),
                              serverSelectionTimeoutMS=settings.mongo_server_selection_timeout_ms, tz_aware=True)
    db = client[settings.db_name]
    try:
        if args.check:
            print(f"Schema state of database '{settings.db_name}' (read-only):")
            outstanding = await report(db)
            print("Up to date." if not outstanding else f"{outstanding} item(s) would be created.")
            return 0
        print(f"Applying schema to database '{settings.db_name}' (additive; no documents are changed) ...")
        result = await ensure_schema(db)
        print(f"  collections created: {', '.join(result['collections_created']) or 'none (all existed)'}")
        print(f"  validators applied: {', '.join(result['validators'])}")
        print("Current state:")
        await report(db)
    except Exception as exc:  # noqa: BLE001
        print(f"FAILED: {type(exc).__name__}")  # no details: they can contain connection information
        return 2
    finally:
        await client.close()
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
