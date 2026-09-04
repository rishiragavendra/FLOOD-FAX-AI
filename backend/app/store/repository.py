"""Persistence for generated reports.

Two implementations behind one protocol. The file store makes the product
runnable with zero infrastructure — clone, run, analyse. The Postgres store is
what production uses; the schema in `infra/schema.sql` adds a PostGIS geography
column so that neighbourhood queries ("what else have we scored within 2 km?")
are index-backed rather than table scans.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Protocol

from app.core.config import get_settings
from app.core.errors import AnalysisNotFound
from app.core.schemas import AnalysisReport, AnalysisSummary, Coordinates

logger = logging.getLogger(__name__)


class AnalysisStore(Protocol):
    async def save(self, report: AnalysisReport) -> None: ...
    async def get(self, report_id: str) -> AnalysisReport: ...
    async def recent(self, limit: int = 20) -> list[AnalysisSummary]: ...
    async def find_recent_for(self, coords: Coordinates, tolerance: float = 0.0002) -> AnalysisReport | None: ...
    async def close(self) -> None: ...


def _summarise(report: AnalysisReport) -> AnalysisSummary:
    return AnalysisSummary(
        id=report.id,
        created_at=report.created_at,
        label=report.location.label,
        coordinates=report.location.coordinates,
        flood_score=report.flood_risk.score,
        flood_band=report.flood_risk.band,
        investment_score=report.investment_score.score,
        confidence=report.confidence,
    )


class FileAnalysisStore:
    """JSON documents on disk, one file per report, plus an in-memory index."""

    def __init__(self, directory: str) -> None:
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()
        self._index: dict[str, AnalysisSummary] = {}
        self._load_index()

    def _path(self, report_id: str) -> Path:
        return self.directory / f"{report_id}.json"

    def _load_index(self) -> None:
        for path in sorted(self.directory.glob("*.json")):
            try:
                report = AnalysisReport.model_validate_json(path.read_text("utf-8"))
                self._index[report.id] = _summarise(report)
            except Exception:  # noqa: BLE001 - a corrupt file must not block boot
                logger.warning("Skipping unreadable report at %s", path)

    async def save(self, report: AnalysisReport) -> None:
        async with self._lock:
            await asyncio.to_thread(
                self._path(report.id).write_text,
                report.model_dump_json(indent=2),
                "utf-8",
            )
            self._index[report.id] = _summarise(report)

    async def get(self, report_id: str) -> AnalysisReport:
        path = self._path(report_id)
        if not path.exists():
            raise AnalysisNotFound(f"No report stored with id {report_id}.")
        raw = await asyncio.to_thread(path.read_text, "utf-8")
        return AnalysisReport.model_validate_json(raw)

    async def recent(self, limit: int = 20) -> list[AnalysisSummary]:
        return sorted(self._index.values(), key=lambda s: s.created_at, reverse=True)[:limit]

    async def find_recent_for(
        self, coords: Coordinates, tolerance: float = 0.0002
    ) -> AnalysisReport | None:
        for summary in sorted(self._index.values(), key=lambda s: s.created_at, reverse=True):
            if (
                abs(summary.coordinates.lat - coords.lat) <= tolerance
                and abs(summary.coordinates.lng - coords.lng) <= tolerance
            ):
                return await self.get(summary.id)
        return None

    async def close(self) -> None:
        return None


class PostgresAnalysisStore:
    """asyncpg-backed store. Reports are stored as JSONB with a geography point."""

    def __init__(self, dsn: str) -> None:
        self.dsn = dsn
        self._pool = None

    async def _ensure_pool(self):
        if self._pool is None:
            import asyncpg

            self._pool = await asyncpg.create_pool(self.dsn, min_size=1, max_size=8)
            async with self._pool.acquire() as connection:
                await connection.execute(SCHEMA_SQL)
        return self._pool

    async def save(self, report: AnalysisReport) -> None:
        pool = await self._ensure_pool()
        async with pool.acquire() as connection:
            await connection.execute(
                """
                INSERT INTO analyses (id, created_at, label, lat, lng, flood_score,
                                      flood_band, investment_score, confidence, document)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::jsonb)
                ON CONFLICT (id) DO UPDATE SET document = EXCLUDED.document
                """,
                report.id,
                report.created_at,
                report.location.label,
                report.location.coordinates.lat,
                report.location.coordinates.lng,
                report.flood_risk.score,
                report.flood_risk.band.value,
                report.investment_score.score,
                report.confidence,
                report.model_dump_json(),
            )

    async def get(self, report_id: str) -> AnalysisReport:
        pool = await self._ensure_pool()
        async with pool.acquire() as connection:
            row = await connection.fetchrow(
                "SELECT document FROM analyses WHERE id = $1", report_id
            )
        if row is None:
            raise AnalysisNotFound(f"No report stored with id {report_id}.")
        return AnalysisReport.model_validate_json(row["document"])

    async def recent(self, limit: int = 20) -> list[AnalysisSummary]:
        pool = await self._ensure_pool()
        async with pool.acquire() as connection:
            rows = await connection.fetch(
                """
                SELECT id, created_at, label, lat, lng, flood_score, flood_band,
                       investment_score, confidence
                FROM analyses ORDER BY created_at DESC LIMIT $1
                """,
                limit,
            )
        return [
            AnalysisSummary(
                id=r["id"],
                created_at=r["created_at"],
                label=r["label"],
                coordinates=Coordinates(lat=r["lat"], lng=r["lng"]),
                flood_score=r["flood_score"],
                flood_band=r["flood_band"],
                investment_score=r["investment_score"],
                confidence=r["confidence"],
            )
            for r in rows
        ]

    async def find_recent_for(
        self, coords: Coordinates, tolerance: float = 0.0002
    ) -> AnalysisReport | None:
        pool = await self._ensure_pool()
        async with pool.acquire() as connection:
            row = await connection.fetchrow(
                """
                SELECT document FROM analyses
                WHERE abs(lat - $1) <= $3 AND abs(lng - $2) <= $3
                ORDER BY created_at DESC LIMIT 1
                """,
                coords.lat,
                coords.lng,
                tolerance,
            )
        return AnalysisReport.model_validate_json(row["document"]) if row else None

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS analyses (
    id               TEXT PRIMARY KEY,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    label            TEXT NOT NULL,
    lat              DOUBLE PRECISION NOT NULL,
    lng              DOUBLE PRECISION NOT NULL,
    flood_score      DOUBLE PRECISION NOT NULL,
    flood_band       TEXT NOT NULL,
    investment_score DOUBLE PRECISION NOT NULL,
    confidence       DOUBLE PRECISION NOT NULL,
    document         JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS analyses_created_at_idx ON analyses (created_at DESC);
CREATE INDEX IF NOT EXISTS analyses_position_idx ON analyses (lat, lng);
"""

_store: AnalysisStore | None = None


def get_store() -> AnalysisStore:
    global _store
    if _store is None:
        settings = get_settings()
        if settings.database_url:
            logger.info("Using Postgres analysis store")
            _store = PostgresAnalysisStore(settings.database_url)
        else:
            path = os.path.abspath(settings.data_dir)
            logger.info("Using file analysis store at %s", path)
            _store = FileAnalysisStore(path)
    return _store


async def close_store() -> None:
    global _store
    if _store is not None:
        await _store.close()
    _store = None
