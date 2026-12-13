"""Create the MongoDB indexes authentication needs (users, revoked_tokens, students). Idempotent.

Usage (from the backend folder, venv active):
    python scripts/create_indexes.py

It connects with the settings in backend/.env and creates indexes only. It does not read or change documents.
Set DB_NAME in the environment to target a different database (for example a throwaway one for testing).
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import AsyncMongoClient  # noqa: E402

from app.core.config import ConfigurationError, load_settings  # noqa: E402
from app.db.indexes import ensure_auth_indexes  # noqa: E402


async def main() -> int:
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(f"CONFIGURATION PROBLEM:\n{exc}")
        return 1
    client = AsyncMongoClient(
        settings.mongodb_uri.get_secret_value(),
        serverSelectionTimeoutMS=settings.mongo_server_selection_timeout_ms,
        tz_aware=True,
    )
    try:
        print(f"Creating authentication indexes in database '{settings.db_name}' ...")
        created = await ensure_auth_indexes(client[settings.db_name])
    except Exception as exc:  # noqa: BLE001
        print(f"FAILED: {type(exc).__name__}")  # no details: they can contain connection information
        return 2
    finally:
        await client.close()
    for collection, names in created.items():
        print(f"  {collection}: {', '.join(names)}")
    print("Done.")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
