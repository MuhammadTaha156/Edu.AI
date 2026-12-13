"""Validate backend configuration without printing any secret.

Usage (from the backend folder, venv active):
    python scripts/check_config.py          # validate settings only
    python scripts/check_config.py --ping   # also run one MongoDB 'ping' (no data read or written)

Exit codes: 0 ok, 1 configuration problem, 2 database unreachable (with --ping).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import ConfigurationError, load_settings  # noqa: E402
from app.db.client import Database  # noqa: E402


async def _ping(settings) -> dict:
    db = Database()
    await db.connect(settings)
    try:
        return await db.ping()
    finally:
        await db.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ping", action="store_true", help="also ping MongoDB (read-only)")
    args = parser.parse_args()

    try:
        settings = load_settings()
    except ConfigurationError as exc:
        print(f"CONFIGURATION PROBLEM:\n{exc}")
        return 1

    print("Configuration loaded. Safe summary (no secrets):")
    print(json.dumps(settings.safe_summary(), indent=2))
    if not settings.jwt_secret_is_strong:
        print("\nNOTE: the JWT secret is shorter than 32 characters. Replace it before Phase 3 and before any production use.")
        print('      Generate one: python -c "import secrets; print(secrets.token_urlsafe(48))"')

    if args.ping:
        result = asyncio.run(_ping(settings))
        print(f"\nMongoDB ping: {json.dumps(result)}")
        if result["status"] != "ok":
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
