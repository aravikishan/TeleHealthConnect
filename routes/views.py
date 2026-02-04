"""View routes -- serves the React SPA frontend.

All non-API routes fall back to index.html so the SPA router
can handle client-side navigation.
"""

import os

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, FileResponse

router = APIRouter(tags=["views"])

FRONTEND_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the React SPA shell."""
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    return FileResponse(index_path)


@router.get("/health")
async def health():
    """Root-level health check."""
    return {"status": "ok", "app": "TeleHealthConnect"}


@router.get("/{full_path:path}")
async def spa_fallback(request: Request, full_path: str):
    """Catch-all route: serve static files or fall back to index.html."""
    # Try to serve a static file first
    static_path = os.path.join(FRONTEND_DIR, full_path)
    if os.path.isfile(static_path):
        return FileResponse(static_path)

    # Fall back to index.html for SPA routing
    index_path = os.path.join(FRONTEND_DIR, "index.html")
    if os.path.isfile(index_path):
        return FileResponse(index_path)

    return HTMLResponse("<h1>TeleHealthConnect</h1><p>Frontend not found.</p>", status_code=200)
