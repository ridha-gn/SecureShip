"""Search endpoint (pipeline demonstration).

The first version returned the caller's text inside an HTML page without
escaping it, and the pipeline blocked it. This version returns JSON, so a
browser never treats the text as markup.
"""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/search", tags=["search"])


@router.get("")
def search(term: str = "sql") -> dict[str, str | int]:
    return {"term": term, "matches": 0}
