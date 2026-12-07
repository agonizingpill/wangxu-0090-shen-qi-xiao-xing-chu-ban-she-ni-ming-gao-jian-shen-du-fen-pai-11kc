"""Lead reviewer picks backed by signed dockets and reply records."""
from fastapi import APIRouter, Depends, Response

from core.access import allow
from core.db import transaction
from domain import recommend

router = APIRouter(tags=["Lead reviewer recommendation"])


@router.post("/manuscripts/{code}/recommendations")
def rank(code: str, body: recommend.Request, response: Response, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        row, created = recommend.generate(conn, code, body, actor["username"])
        response.status_code = 201 if created else 200
        return row


@router.get("/manuscripts/{code}/recommendation")
def detail(code: str, _actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return recommend.get(conn, code)
