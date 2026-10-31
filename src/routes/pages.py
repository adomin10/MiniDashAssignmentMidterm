"""HTTP route for the front-end page: GET / serves src/static/index.html (ADR-002)."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

# Built from this file's location, so the page is found whatever folder uvicorn starts in.
PAGE_PATH = Path(__file__).resolve().parent.parent / "static" / "index.html"

router = APIRouter(tags=["pages"])


@router.get("/", include_in_schema=False)  # kept out of /docs, which stays the API only (TRK-26)
def index() -> FileResponse:
    return FileResponse(PAGE_PATH)
