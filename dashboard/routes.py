import os
from fastapi import APIRouter, Request, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from storage.database import AsyncSessionLocal, get_leads, get_freelance_jobs, get_permanent_jobs, get_stats

router = APIRouter()
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

PAGE_SIZE = 50


@router.get("/", response_class=HTMLResponse)
async def index(
    request: Request,
    mode: str = Query("A"),
    min_score: int = Query(0),
    offset: int = Query(0),
):
    async with AsyncSessionLocal() as session:
        stats = await get_stats(session)

        def orm_to_dict(obj):
            return {c.name: getattr(obj, c.name) for c in obj.__table__.columns}

        if mode == "A":
            rows = await get_leads(session, limit=PAGE_SIZE, offset=offset, min_score=min_score)
            items = [orm_to_dict(r) | {"mode": "A"} for r in rows]
        elif mode == "B":
            rows = await get_freelance_jobs(session, limit=PAGE_SIZE, offset=offset, min_score=min_score)
            items = [orm_to_dict(r) | {"mode": "B"} for r in rows]
        else:
            rows = await get_permanent_jobs(session, limit=PAGE_SIZE, offset=offset, min_score=min_score)
            items = [orm_to_dict(r) | {"mode": "C"} for r in rows]

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "mode": mode,
            "items": items,
            "stats": stats,
            "min_score": min_score,
            "offset": offset,
            "limit": PAGE_SIZE,
        },
    )


@router.get("/detail/{mode}/{item_id}", response_class=HTMLResponse)
async def detail(request: Request, mode: str, item_id: str):
    from sqlalchemy import select, text
    async with AsyncSessionLocal() as session:
        mode = mode.upper()
        if mode == "A":
            from models.db_models import LeadDB
            result = await session.execute(select(LeadDB).where(LeadDB.lead_id == item_id))
            row = result.scalar_one_or_none()
        elif mode == "B":
            from models.db_models import FreelanceJobDB
            result = await session.execute(select(FreelanceJobDB).where(FreelanceJobDB.job_id == item_id))
            row = result.scalar_one_or_none()
        else:
            from models.db_models import PermanentJobDB
            result = await session.execute(select(PermanentJobDB).where(PermanentJobDB.job_id == item_id))
            row = result.scalar_one_or_none()

    if not row:
        return HTMLResponse("<h1>Not found</h1>", status_code=404)

    item = {c.name: getattr(row, c.name) for c in row.__table__.columns}
    item["mode"] = mode

    return templates.TemplateResponse("detail.html", {"request": request, "item": item})


@router.get("/api/stats")
async def api_stats():
    async with AsyncSessionLocal() as session:
        stats = await get_stats(session)
    return JSONResponse(stats)


def _orm_list(rows) -> list:
    return [{c.name: getattr(r, c.name) for c in r.__table__.columns} for r in rows]


@router.get("/api/leads")
async def api_leads(min_score: int = 0, limit: int = 50, offset: int = 0):
    async with AsyncSessionLocal() as session:
        rows = await get_leads(session, limit=limit, offset=offset, min_score=min_score)
        return _orm_list(rows)


@router.get("/api/freelance")
async def api_freelance(min_score: int = 0, limit: int = 50, offset: int = 0):
    async with AsyncSessionLocal() as session:
        rows = await get_freelance_jobs(session, limit=limit, offset=offset, min_score=min_score)
        return _orm_list(rows)


@router.get("/api/permanent")
async def api_permanent(min_score: int = 0, limit: int = 50, offset: int = 0):
    async with AsyncSessionLocal() as session:
        rows = await get_permanent_jobs(session, limit=limit, offset=offset, min_score=min_score)
        return _orm_list(rows)
