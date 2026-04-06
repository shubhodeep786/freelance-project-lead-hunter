from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ProjectType(str, Enum):
    mobile_app = "mobile_app"
    web_app = "web_app"
    saas = "saas"
    ecommerce = "ecommerce"
    ai_tool = "ai_tool"
    chatbot = "chatbot"
    dashboard = "dashboard"
    other = "other"


class BudgetType(str, Enum):
    fixed = "fixed"
    hourly = "hourly"
    equity = "equity"
    negotiable = "negotiable"
    unstated = "unstated"


class LeadStatus(str, Enum):
    new = "new"
    reviewed = "reviewed"
    contacted = "contacted"
    proposal_sent = "proposal_sent"
    won = "won"
    lost = "lost"
    irrelevant = "irrelevant"


class ClientLead(BaseModel):
    lead_id: str
    mode: str = "A"
    source_platform: str
    discovered_at: datetime
    raw_text: str
    post_url: Optional[str] = None

    poster_name: Optional[str] = None
    poster_title: Optional[str] = None
    poster_company: Optional[str] = None
    poster_email: Optional[str] = None
    poster_phone: Optional[str] = None
    poster_linkedin: Optional[str] = None

    project_headline: str
    project_type: ProjectType = ProjectType.other
    project_description: Optional[str] = None
    features_requested: List[str] = []
    tech_stack_mentioned: List[str] = []
    platforms_required: List[str] = []
    timeline_mentioned: Optional[str] = None
    goal: Optional[str] = None

    budget_amount: Optional[float] = None
    budget_currency: Optional[str] = None
    budget_type: BudgetType = BudgetType.unstated
    budget_raw_text: Optional[str] = None

    client_location: Optional[str] = None
    client_region: Optional[str] = None
    client_industry: Optional[str] = None

    intent_score: int = 0
    budget_score: int = 0
    fit_score: int = 0
    urgency_score: int = 0
    composite_score: int = 0

    hashtags: List[str] = []
    signal_flags: List[str] = []
    status: LeadStatus = LeadStatus.new
    notes: Optional[str] = None
