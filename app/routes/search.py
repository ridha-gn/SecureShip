"""Search page.

INSECURE ON PURPOSE - pipeline demonstration only.
This file exists only on a demo branch that is never merged or deployed.
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

router = APIRouter(prefix="/api/v1/search", tags=["search"])

PAGE = "<html><body><h1>Results</h1><p>No findings match {term}</p></body></html>"


def render(term: str) -> str:
    return PAGE.format(term=term)


@router.get("", response_class=HTMLResponse)
def search(term: str = "sql") -> HTMLResponse:
    # The caller's text is returned as HTML without escaping.
    return HTMLResponse(render(term))
