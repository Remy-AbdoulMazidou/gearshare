from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.api_client import api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()


@router.get("/tableau-de-bord", response_class=HTMLResponse)
def dashboard_page(request: Request, token: Token) -> HTMLResponse:
    stats = api_client.get_stats(token)
    return templates.TemplateResponse(
        request,
        "stats/tableau.html",
        {"stats": stats},
    )
