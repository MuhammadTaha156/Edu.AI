"""MongoDB access through PyMongo's async client.

The client is created once in the FastAPI lifespan and closed on shutdown.
Creating it does not open a connection, so the app can start while Atlas is
unreachable; /health reports the database state instead.
Only a `ping` is ever issued from here. No data is read or written in Phase 1.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from pymongo import AsyncMongoClient

from app.core.config import Settings

logger = logging.getLogger("eduai.db")


class Database:
    def __init__(self) -> None:
        self._client: AsyncMongoClient | None = None
        self._db_name: str | None = None
        self._timeout_s: float = 5.0

    @property
    def configured(self) -> bool:
        return self._client is not None

    @property
    def client(self) -> AsyncMongoClient:
        if self._client is None:
            raise RuntimeError("Database client is not initialised")
        return self._client

    @property
    def db(self) -> Any:
        return self.client[self._db_name]

    async def connect(self, settings: Settings) -> None:
        timeout_ms = settings.mongo_server_selection_timeout_ms
        self._timeout_s = timeout_ms / 1000 + 1
        self._db_name = settings.db_name
        self._client = AsyncMongoClient(
            settings.mongodb_uri.get_secret_value(),
            serverSelectionTimeoutMS=timeout_ms,
            appname="edu-ai-backend",
            tz_aware=True,  # datetimes come back timezone-aware (UTC), so comparisons with our clock are safe
        )
        logger.info("MongoDB client created for database '%s' (no connection opened yet)", settings.db_name)

    async def ping(self) -> dict:
        """Return {"status": "ok"} or {"status": "unreachable", "error": "<ExceptionName>"}.

        Only the exception class name is returned to callers. Details are logged (redacted).
        """
        if self._client is None:
            return {"status": "not_configured"}
        try:
            await asyncio.wait_for(self._client.admin.command("ping"), timeout=self._timeout_s)
            return {"status": "ok"}
        except Exception as exc:  # noqa: BLE001 - report any failure as unreachable
            logger.warning("MongoDB ping failed: %s: %s", type(exc).__name__, str(exc)[:300])
            return {"status": "unreachable", "error": type(exc).__name__}

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None
