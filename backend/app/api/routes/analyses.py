"""Analysis creation, retrieval and PDF export."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Query, Response

from app.core.schemas import AnalysisReport, AnalysisRequest, AnalysisSummary
from app.services.geocoding import resolve_location
from app.services.pipeline import analyse
from app.services.report_pdf import render_report_pdf, report_filename
from app.store.repository import get_store

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analyses", tags=["analyses"])


@router.post(
    "",
    response_model=AnalysisReport,
    status_code=201,
    summary="Analyse a property and store the report",
)
async def create_analysis(payload: AnalysisRequest) -> AnalysisReport:
    store = get_store()

    if not payload.refresh:
        try:
            location = await resolve_location(payload.query, payload.label)
            existing = await store.find_recent_for(location.coordinates)
            if existing is not None:
                logger.info("Returning cached report %s", existing.id)
                return existing
        except Exception:  # noqa: BLE001 - cache lookup is best effort
            logger.debug("Cache lookup failed; running a fresh analysis")

    report = await analyse(payload.query, payload.label)
    await store.save(report)
    return report


@router.get("", response_model=list[AnalysisSummary], summary="List recent reports")
async def list_analyses(limit: int = Query(default=20, ge=1, le=100)) -> list[AnalysisSummary]:
    return await get_store().recent(limit)


@router.get("/{analysis_id}", response_model=AnalysisReport, summary="Fetch one report")
async def get_analysis(analysis_id: str) -> AnalysisReport:
    return await get_store().get(analysis_id)


@router.get(
    "/{analysis_id}/report.pdf",
    summary="Download the report as a PDF",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}}},
)
async def download_report(analysis_id: str) -> Response:
    report = await get_store().get(analysis_id)
    pdf = await _render(report)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{report_filename(report)}"'},
    )


async def _render(report):
    import asyncio

    return await asyncio.to_thread(render_report_pdf, report)
