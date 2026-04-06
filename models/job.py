from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum


class JobType(str, Enum):
    contract = "contract"
    freelance = "freelance"
    part_time = "part_time"
    full_time = "full_time"
    project_based = "project_based"


class ExperienceLevel(str, Enum):
    entry = "entry"
    mid = "mid"
    senior = "senior"
    any = "any"


class JobStatus(str, Enum):
    new = "new"
    reviewed = "reviewed"
    applied = "applied"
    interviewing = "interviewing"
    won = "won"
    passed = "passed"


class FreelanceJob(BaseModel):
    job_id: str
    mode: str = "B"
    source_platform: str
    discovered_at: datetime
    raw_text: str
    post_url: Optional[str] = None

    job_title: str
    company_name: Optional[str] = None
    job_type: JobType = JobType.freelance
    experience_level: ExperienceLevel = ExperienceLevel.any

    skills_required: List[str] = []
    skills_preferred: List[str] = []
    tech_stack: List[str] = []

    rate_min: Optional[float] = None
    rate_max: Optional[float] = None
    rate_currency: Optional[str] = None
    rate_type: Optional[str] = None
    rate_raw_text: Optional[str] = None

    is_remote: bool = True
    location: Optional[str] = None
    timezone_requirement: Optional[str] = None
    contract_duration: Optional[str] = None
    start_date: Optional[str] = None

    apply_url: Optional[str] = None
    apply_email: Optional[str] = None
    contact_name: Optional[str] = None

    relevance_score: int = 0
    rate_score: int = 0
    urgency_score: int = 0
    composite_score: int = 0

    signal_flags: List[str] = []
    status: JobStatus = JobStatus.new
    notes: Optional[str] = None
