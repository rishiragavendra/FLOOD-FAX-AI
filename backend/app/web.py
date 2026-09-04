"""Serve the built frontend (Next.js static export) from the backend.

When the export directory exists, the FastAPI app serves the entire web product
from a single origin on a single port: /api/* hits the JSON API, everything else
is resolved against the exported HTML/JS/CSS. This keeps the whole thing to one
process — `uvicorn app.main:app` is the app.

Routing rules, in order:
  1. /api/*, /docs, /openapi.json          -> handled by FastAPI routes (never here)
  2. an exact file in the export           -> that file (hashed JS/CSS, images, ...)
  3. a route directory with index.html     -> that index.html (/about/ -> about/index.html)
  4. /property/<id>/                        -> the report shell (property/view/index.html)
  5. anything else                          -> 404.html
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger(__name__)

# Long-cache the immutable, content-hashed Next asset bundle; keep HTML fresh.
_IMMUTABLE_PREFIX = "/_next/static/"
_SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "X-Frame-Options": "SAMEORIGIN",
}


def _resolve(root: Path, path: str) -> Path | None:
    """Map a URL path to a file inside the export, or None if it escapes root."""
    rel = path.lstrip("/")
    candidate = (root / rel).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        return None  # path traversal attempt

    if candidate.is_file():
        return candidate
    index = candidate / "index.html"
    if index.is_file():
        return index
    return None


def mount_frontend(app: FastAPI, frontend_dir: str) -> bool:
    """Attach static-file serving to the app. Returns True if the export exists."""
    root = Path(frontend_dir).resolve()
    index_html = root / "index.html"
    if not index_html.is_file():
        logger.info("No frontend export at %s — running API-only.", root)
        return False

    logger.info("Serving frontend from %s", root)

    # Hashed asset bundle: mounted directly so byte-range and caching work.
    next_static = root / "_next"
    if next_static.is_dir():
        app.mount("/_next", StaticFiles(directory=next_static), name="next-assets")

    report_shell = root / "property" / "view" / "index.html"
    not_found = root / "404.html"

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(request: Request, full_path: str) -> Response:
        path = "/" + full_path

        # Report pages: every /property/<id>/ resolves to the one exported shell,
        # which reads the id from the URL and fetches the report client-side.
        if path.startswith("/property/") and report_shell.is_file():
            return _html(report_shell)

        resolved = _resolve(root, path)
        if resolved is not None:
            headers = dict(_SECURITY_HEADERS)
            if request.url.path.startswith(_IMMUTABLE_PREFIX):
                headers["Cache-Control"] = "public, max-age=31536000, immutable"
            return FileResponse(resolved, headers=headers)

        if not_found.is_file():
            return _html(not_found, status_code=404)
        return Response("Not found", status_code=404)

    return True


def _html(file: Path, status_code: int = 200) -> FileResponse:
    return FileResponse(
        file,
        status_code=status_code,
        media_type="text/html",
        headers={**_SECURITY_HEADERS, "Cache-Control": "no-cache"},
    )
