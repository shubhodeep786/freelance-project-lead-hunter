from sqlalchemy import Boolean, DateTime, Float, Integer, JSON, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from datetime import datetime


class Base(DeclarativeBase):
    pass


class LeadDB(Base):
    __tablename__ = "leads"

    lead_id: Mapped[str] = mapped_column(String, primary_key=True)
    mode: Mapped[str] = mapped_column(String, default="A")
    source_platform: Mapped[str] = mapped_column(String)
    discovered_at: Mapped[datetime] = mapped_column(DateTime)
    raw_text: Mapped[str] = mapped_column(String)
    post_url: Mapped[str | None] = mapped_column(String, nullable=True)

    poster_name: Mapped[str | None] = mapped_column(String, nullable=True)
    poster_title: Mapped[str | None] = mapped_column(String, nullable=True)
    poster_company: Mapped[str | None] = mapped_column(String, nullable=True)
    poster_email: Mapped[str | None] = mapped_column(String, nullable=True)
    poster_phone: Mapped[str | None] = mapped_column(String, nullable=True)
    poster_linkedin: Mapped[str | None] = mapped_column(String, nullable=True)

    project_headline: Mapped[str | None] = mapped_column(String, nullable=True, default="Untitled Lead")
    project_type: Mapped[str] = mapped_column(String, default="other")
    project_description: Mapped[str | None] = mapped_column(String, nullable=True)
    features_requested: Mapped[list] = mapped_column(JSON, default=list)
    tech_stack_mentioned: Mapped[list] = mapped_column(JSON, default=list)
    platforms_required: Mapped[list] = mapped_column(JSON, default=list)
    timeline_mentioned: Mapped[str | None] = mapped_column(String, nullable=True)
    goal: Mapped[str | None] = mapped_column(String, nullable=True)

    budget_amount: Mapped[float | None] = mapped_column(Float, nullable=True)
    budget_currency: Mapped[str | None] = mapped_column(String, nullable=True)
    budget_type: Mapped[str] = mapped_column(String, default="unstated")
    budget_raw_text: Mapped[str | None] = mapped_column(String, nullable=True)

    client_location: Mapped[str | None] = mapped_column(String, nullable=True)
    client_region: Mapped[str | None] = mapped_column(String, nullable=True)
    client_industry: Mapped[str | None] = mapped_column(String, nullable=True)

    intent_score: Mapped[int] = mapped_column(Integer, default=0)
    budget_score: Mapped[int] = mapped_column(Integer, default=0)
    fit_score: Mapped[int] = mapped_column(Integer, default=0)
    urgency_score: Mapped[int] = mapped_column(Integer, default=0)
    composite_score: Mapped[int] = mapped_column(Integer, default=0)

    hashtags: Mapped[list] = mapped_column(JSON, default=list)
    signal_flags: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String, default="new")
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class FreelanceJobDB(Base):
    __tablename__ = "freelance_jobs"

    job_id: Mapped[str] = mapped_column(String, primary_key=True)
    mode: Mapped[str] = mapped_column(String, default="B")
    source_platform: Mapped[str] = mapped_column(String)
    discovered_at: Mapped[datetime] = mapped_column(DateTime)
    raw_text: Mapped[str] = mapped_column(String)
    post_url: Mapped[str | None] = mapped_column(String, nullable=True)

    job_title: Mapped[str] = mapped_column(String)
    company_name: Mapped[str | None] = mapped_column(String, nullable=True)
    job_type: Mapped[str] = mapped_column(String, default="freelance")
    experience_level: Mapped[str] = mapped_column(String, default="any")

    skills_required: Mapped[list] = mapped_column(JSON, default=list)
    skills_preferred: Mapped[list] = mapped_column(JSON, default=list)
    tech_stack: Mapped[list] = mapped_column(JSON, default=list)

    rate_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    rate_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    rate_currency: Mapped[str | None] = mapped_column(String, nullable=True)
    rate_type: Mapped[str | None] = mapped_column(String, nullable=True)
    rate_raw_text: Mapped[str | None] = mapped_column(String, nullable=True)

    is_remote: Mapped[bool] = mapped_column(Boolean, default=True)
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    timezone_requirement: Mapped[str | None] = mapped_column(String, nullable=True)
    contract_duration: Mapped[str | None] = mapped_column(String, nullable=True)
    start_date: Mapped[str | None] = mapped_column(String, nullable=True)

    apply_url: Mapped[str | None] = mapped_column(String, nullable=True)
    apply_email: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_name: Mapped[str | None] = mapped_column(String, nullable=True)

    relevance_score: Mapped[int] = mapped_column(Integer, default=0)
    rate_score: Mapped[int] = mapped_column(Integer, default=0)
    urgency_score: Mapped[int] = mapped_column(Integer, default=0)
    composite_score: Mapped[int] = mapped_column(Integer, default=0)

    signal_flags: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String, default="new")
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class PermanentJobDB(Base):
    __tablename__ = "permanent_jobs"

    job_id: Mapped[str] = mapped_column(String, primary_key=True)
    mode: Mapped[str] = mapped_column(String, default="C")
    source_platform: Mapped[str] = mapped_column(String)
    discovered_at: Mapped[datetime] = mapped_column(DateTime)
    raw_text: Mapped[str] = mapped_column(String)
    post_url: Mapped[str | None] = mapped_column(String, nullable=True)

    job_title: Mapped[str] = mapped_column(String)
    company_name: Mapped[str | None] = mapped_column(String, nullable=True)
    company_size: Mapped[str | None] = mapped_column(String, nullable=True)
    company_industry: Mapped[str | None] = mapped_column(String, nullable=True)
    seniority_level: Mapped[str] = mapped_column(String, default="any")
    department: Mapped[str | None] = mapped_column(String, nullable=True)

    skills_required: Mapped[list] = mapped_column(JSON, default=list)
    skills_preferred: Mapped[list] = mapped_column(JSON, default=list)
    tech_stack: Mapped[list] = mapped_column(JSON, default=list)
    years_experience_required: Mapped[int | None] = mapped_column(Integer, nullable=True)

    salary_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    salary_currency: Mapped[str | None] = mapped_column(String, nullable=True)
    salary_period: Mapped[str | None] = mapped_column(String, nullable=True)
    salary_raw_text: Mapped[str | None] = mapped_column(String, nullable=True)
    equity_offered: Mapped[bool] = mapped_column(Boolean, default=False)
    equity_raw_text: Mapped[str | None] = mapped_column(String, nullable=True)
    benefits_mentioned: Mapped[list] = mapped_column(JSON, default=list)

    work_model: Mapped[str] = mapped_column(String, default="unknown")
    location: Mapped[str | None] = mapped_column(String, nullable=True)
    country: Mapped[str | None] = mapped_column(String, nullable=True)
    region: Mapped[str | None] = mapped_column(String, nullable=True)
    timezone_requirement: Mapped[str | None] = mapped_column(String, nullable=True)
    visa_sponsorship: Mapped[bool] = mapped_column(Boolean, default=False)
    relocation_support: Mapped[bool] = mapped_column(Boolean, default=False)

    apply_url: Mapped[str | None] = mapped_column(String, nullable=True)
    apply_email: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_name: Mapped[str | None] = mapped_column(String, nullable=True)
    posted_date: Mapped[str | None] = mapped_column(String, nullable=True)
    application_deadline: Mapped[str | None] = mapped_column(String, nullable=True)

    relevance_score: Mapped[int] = mapped_column(Integer, default=0)
    compensation_score: Mapped[int] = mapped_column(Integer, default=0)
    company_score: Mapped[int] = mapped_column(Integer, default=0)
    growth_score: Mapped[int] = mapped_column(Integer, default=0)
    composite_score: Mapped[int] = mapped_column(Integer, default=0)

    signal_flags: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String, default="new")
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


class ScrapeLog(Base):
    __tablename__ = "scrape_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(String)
    run_at: Mapped[datetime] = mapped_column(DateTime)
    posts_fetched: Mapped[int] = mapped_column(Integer)
    posts_processed: Mapped[int] = mapped_column(Integer)
    errors: Mapped[int] = mapped_column(Integer)
