from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum


class SeniorityLevel(str, Enum):
    junior = "junior"
    mid = "mid"
    senior = "senior"
    lead = "lead"
    principal = "principal"
    manager = "manager"
    director = "director"
    vp = "vp"
    any = "any"


class WorkModel(str, Enum):
    remote = "remote"
    hybrid = "hybrid"
    onsite = "onsite"
    unknown = "unknown"


class PermanentJobStatus(str, Enum):
    new = "new"
    reviewed = "reviewed"
    saved = "saved"
    applied = "applied"
    interviewing = "interviewing"
    offer = "offer"
    accepted = "accepted"
    rejected = "rejected"
    passed = "passed"


class PermanentJob(BaseModel):
    job_id: str
    mode: str = "C"
    source_platform: str
    discovered_at: datetime
    raw_text: str
    post_url: Optional[str] = None

    job_title: str
    company_name: Optional[str] = None
    company_size: Optional[str] = None
    company_industry: Optional[str] = None
    seniority_level: SeniorityLevel = SeniorityLevel.any
    department: Optional[str] = None

    skills_required: List[str] = []
    skills_preferred: List[str] = []
    tech_stack: List[str] = []
    years_experience_required: Optional[int] = None

    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    salary_currency: Optional[str] = None
    salary_period: Optional[str] = None
    salary_raw_text: Optional[str] = None
    equity_offered: bool = False
    equity_raw_text: Optional[str] = None
    benefits_mentioned: List[str] = []

    work_model: WorkModel = WorkModel.unknown
    location: Optional[str] = None
    country: Optional[str] = None
    region: Optional[str] = None
    timezone_requirement: Optional[str] = None
    visa_sponsorship: bool = False
    relocation_support: bool = False

    apply_url: Optional[str] = None
    apply_email: Optional[str] = None
    contact_name: Optional[str] = None
    posted_date: Optional[str] = None
    application_deadline: Optional[str] = None

    relevance_score: int = 0
    compensation_score: int = 0
    company_score: int = 0
    growth_score: int = 0
    composite_score: int = 0

    signal_flags: List[str] = []
    status: PermanentJobStatus = PermanentJobStatus.new
    notes: Optional[str] = None
