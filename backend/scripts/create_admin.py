"""Create the first administrator (there is no public admin registration).

Usage (from the backend folder, venv active):
    python scripts/create_admin.py --email you@institution.edu --name "Your Name"

The password is read from a hidden prompt, or from the EDUAI_ADMIN_PASSWORD environment variable for automation.
It is never printed and never accepted as a command-line argument (arguments are visible to other programs).
Refuses to run if the email already exists. Run scripts/create_indexes.py first.
"""
from __future__ import annotations

import argparse
import asyncio
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pymongo import AsyncMongoClient  # noqa: E402

from app.core.clock import utcnow  # noqa: E402
from app.core.config import ConfigurationError, load_settings  # noqa: E402
from app.core.security import PasswordPolicyError, hash_password, validate_password_policy  # noqa: E402
from app.repositories.base import DuplicateKeyError  # noqa: E402
from app.repositories.mongo import MongoAuditRepository, MongoUsersRepository  # noqa: E402
from app.schemas.common import normalize_email  # noqa: E402


def read_password() -> str:
    from_env = os.environ.get("EDUAI_ADMIN_PASSWORD")
    if from_env:
        return from_env
    first = getpass.getpass("Password: ")
    if first != getpass.getpass("Repeat password: "):
        raise SystemExit("The passwords do not match.")
    return first


async def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True, help="full name, 2 to 100 characters")
    args = parser.parse_args()

    try:
        email = normalize_email(args.email)
    except ValueError as exc:
        print(f"Invalid email: {exc}")
        return 1
    name = args.name.strip()
    if not 2 <= len(name) <= 100:
        print("The name must be 2 to 100 characters.")
        return 1
    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(f"CONFIGURATION PROBLEM:\n{exc}")
        return 1
    try:
        password = validate_password_policy(read_password())
    except PasswordPolicyError as exc:
        print(f"Password rejected: {exc}")
        return 1

    client = AsyncMongoClient(
        settings.mongodb_uri.get_secret_value(),
        serverSelectionTimeoutMS=settings.mongo_server_selection_timeout_ms,
        tz_aware=True,
    )
    try:
        db = client[settings.db_name]
        users = MongoUsersRepository(db)
        if await users.get_by_email(email):
            print("A user with that email already exists. Nothing was changed.")
            return 1
        now = utcnow()
        stored = await users.create(
            {
                "full_name": name,
                "email": email,
                "password_hash": hash_password(password, settings.bcrypt_rounds),
                "role": "admin",
                "account_status": "active",
                "must_change_password": False,
                "tokens_valid_after": None,
                "failed_login_count": 0,
                "created_at": now,
                "updated_at": now,
            }
        )
        await MongoAuditRepository(db).add(
            {"actor_id": None, "action": "user.create", "entity": "user", "entity_id": stored["_id"],
             "meta": {"role": "admin", "via": "scripts/create_admin.py"}, "ip": None, "created_at": now}
        )
    except DuplicateKeyError:
        print("A user with that email already exists. Nothing was changed.")
        return 1
    except Exception as exc:  # noqa: BLE001
        print(f"FAILED: {type(exc).__name__}")
        return 2
    finally:
        await client.close()
    print(f"Administrator created in database '{settings.db_name}': {email}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
