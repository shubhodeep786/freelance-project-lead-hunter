import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from models.db_models import Base, FreelanceJobDB, LeadDB, PermanentJobDB, ScrapeLog

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./leads.db")

engine = create_async_engine(DATABASE_URL, echo=False)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def _filter_columns(model_cls, data: dict) -> dict:
    """Return only keys that are valid column names on the ORM model.
    Also coerces discovered_at/fetched_at to datetime if it's a string or number."""
    valid = {c.name for c in model_cls.__table__.columns}
    result = {k: v for k, v in data.items() if k in valid}
    # Ensure discovered_at is a real datetime object
    da = result.get("discovered_at")
    if da is None:
        result["discovered_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    elif isinstance(da, (int, float)):
        result["discovered_at"] = datetime.utcfromtimestamp(da)
    elif isinstance(da, str):
        try:
            from dateutil.parser import parse as _parse
            result["discovered_at"] = _parse(da)
        except Exception:
            result["discovered_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    elif hasattr(da, "tzinfo") and da.tzinfo is not None:
        result["discovered_at"] = da.replace(tzinfo=None)
    return result


async def save_lead(session: AsyncSession, lead_dict: dict) -> LeadDB:
    obj = LeadDB(**_filter_columns(LeadDB, lead_dict))
    obj = await session.merge(obj)
    await session.flush()
    return obj


async def save_freelance_job(session: AsyncSession, job_dict: dict) -> FreelanceJobDB:
    obj = FreelanceJobDB(**_filter_columns(FreelanceJobDB, job_dict))
    obj = await session.merge(obj)
    await session.flush()
    return obj


async def save_permanent_job(session: AsyncSession, job_dict: dict) -> PermanentJobDB:
    obj = PermanentJobDB(**_filter_columns(PermanentJobDB, job_dict))
    obj = await session.merge(obj)
    await session.flush()
    return obj


async def get_leads(
    session: AsyncSession,
    limit: int = 50,
    offset: int = 0,
    min_score: int = 0,
) -> list[LeadDB]:
    result = await session.execute(
        select(LeadDB)
        .where(LeadDB.composite_score >= min_score)
        .order_by(LeadDB.composite_score.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def get_freelance_jobs(
    session: AsyncSession,
    limit: int = 50,
    offset: int = 0,
    min_score: int = 0,
) -> list[FreelanceJobDB]:
    result = await session.execute(
        select(FreelanceJobDB)
        .where(FreelanceJobDB.composite_score >= min_score)
        .order_by(FreelanceJobDB.composite_score.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def get_permanent_jobs(
    session: AsyncSession,
    limit: int = 50,
    offset: int = 0,
    min_score: int = 0,
) -> list[PermanentJobDB]:
    result = await session.execute(
        select(PermanentJobDB)
        .where(PermanentJobDB.composite_score >= min_score)
        .order_by(PermanentJobDB.composite_score.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def log_scrape_run(
    session: AsyncSession,
    platform: str,
    posts_fetched: int,
    posts_processed: int,
    errors: int,
) -> ScrapeLog:
    entry = ScrapeLog(
        platform=platform,
        run_at=datetime.now(timezone.utc),
        posts_fetched=posts_fetched,
        posts_processed=posts_processed,
        errors=errors,
    )
    session.add(entry)
    await session.flush()
    return entry


async def get_stats(session: AsyncSession) -> dict:
    today_start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    total_leads = (await session.execute(select(func.count()).select_from(LeadDB))).scalar_one()
    total_freelance = (await session.execute(select(func.count()).select_from(FreelanceJobDB))).scalar_one()
    total_permanent = (await session.execute(select(func.count()).select_from(PermanentJobDB))).scalar_one()

    today_leads = (
        await session.execute(
            select(func.count()).select_from(LeadDB).where(LeadDB.discovered_at >= today_start)
        )
    ).scalar_one()

    today_freelance = (
        await session.execute(
            select(func.count()).select_from(FreelanceJobDB).where(FreelanceJobDB.discovered_at >= today_start)
        )
    ).scalar_one()

    today_permanent = (
        await session.execute(
            select(func.count()).select_from(PermanentJobDB).where(PermanentJobDB.discovered_at >= today_start)
        )
    ).scalar_one()

    return {
        "total_leads": total_leads,
        "total_freelance": total_freelance,
        "total_permanent": total_permanent,
        "today_leads": today_leads,
        "today_freelance": today_freelance,
        "today_permanent": today_permanent,
    }
