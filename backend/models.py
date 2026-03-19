from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, EmailStr, Field, field_validator


def _strip_html(v: str) -> str:
    """Poistaa HTML-tagit syötteestä stored XSS:n ehkäisemiseksi."""
    if not v:
        return v
    return re.sub(r"<[^>]+>", "", v)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    must_change_password: bool = False


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_\-\.]+$")
    email: str = Field(default="", max_length=254)
    password: str = Field(..., min_length=8, max_length=256)
    role: str = "user"

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in ("admin", "user"):
            raise ValueError("role must be 'admin' or 'user'")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Salasana on liian lyhyt (vähintään 8 merkkiä)")
        return v

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        if v and "@" not in v:
            raise ValueError("Virheellinen sähköpostiosoite")
        return v


class UserOut(BaseModel):
    id: str
    org_id: str
    username: str
    email: str
    role: str
    active: bool
    created_at: str
    must_change_password: bool = False


# ---------------------------------------------------------------------------
# Organization
# ---------------------------------------------------------------------------


class OrganizationOut(BaseModel):
    id: str
    name: str
    municipality: str
    contact_email: str
    created_at: str


# ---------------------------------------------------------------------------
# AI Systems
# ---------------------------------------------------------------------------


class SystemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=5000)
    purpose: str = Field(..., min_length=1, max_length=2000)
    department: str = Field(..., min_length=1, max_length=200)
    risk_level: str = "minimal"
    status: str = "planned"
    data_sources: list[str] = []
    transparency_info: str = Field(default="", max_length=5000)
    responsible_person: str = Field(default="", max_length=200)
    vendor: str = Field(default="", max_length=200)
    human_oversight: str = Field(default="", max_length=2000)
    deployment_date: str = ""
    last_reviewed: str = ""
    legal_basis: str = Field(default="", max_length=1000)
    impact_assessment: str = Field(default="", max_length=5000)
    annex_iii_category: str = Field(default="", max_length=200)
    plain_summary: str = Field(default="", max_length=2000)
    contact_email: str = Field(default="", max_length=254)
    usage_frequency: str = Field(default="", max_length=200)
    usage_volume: str = Field(default="", max_length=200)
    affected_groups: list[str] = []
    geographic_scope: str = Field(default="", max_length=200)

    @field_validator("risk_level")
    @classmethod
    def validate_risk(cls, v: str) -> str:
        if v not in ("prohibited", "high", "limited", "minimal"):
            raise ValueError("Invalid risk_level")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in ("active", "planned", "retired"):
            raise ValueError("Invalid status")
        return v

    @field_validator("deployment_date", "last_reviewed")
    @classmethod
    def validate_date_format(cls, v: str) -> str:
        if v and not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("Päivämäärä muodossa YYYY-MM-DD")
        return v

    @field_validator("contact_email")
    @classmethod
    def validate_contact_email(cls, v: str) -> str:
        if v and "@" not in v:
            raise ValueError("Virheellinen sähköpostiosoite")
        return v

    @field_validator(
        "name", "description", "purpose", "department",
        "transparency_info", "responsible_person", "vendor",
        "human_oversight", "legal_basis", "impact_assessment",
        mode="before",
    )
    @classmethod
    def sanitize_html(cls, v: str | None) -> str | None:
        if v is None:
            return v
        return _strip_html(v) if isinstance(v, str) else v


class SystemUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    purpose: str | None = None
    department: str | None = None
    risk_level: str | None = None
    status: str | None = None
    data_sources: list[str] | None = None
    transparency_info: str | None = None
    responsible_person: str | None = None
    vendor: str | None = None
    human_oversight: str | None = None
    deployment_date: str | None = None
    last_reviewed: str | None = None
    legal_basis: str | None = None
    impact_assessment: str | None = None
    annex_iii_category: str | None = None
    plain_summary: str | None = None
    contact_email: str | None = None
    usage_frequency: str | None = None
    usage_volume: str | None = None
    affected_groups: list[str] | None = None
    geographic_scope: str | None = None

    @field_validator("risk_level")
    @classmethod
    def validate_risk(cls, v: str | None) -> str | None:
        if v is not None and v not in ("prohibited", "high", "limited", "minimal"):
            raise ValueError("Virheellinen riskitaso")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str | None) -> str | None:
        if v is not None and v not in ("active", "planned", "retired"):
            raise ValueError("Virheellinen tila")
        return v

    @field_validator(
        "name", "description", "purpose", "department",
        "transparency_info", "responsible_person", "vendor",
        "human_oversight", "legal_basis", "impact_assessment",
        mode="before",
    )
    @classmethod
    def sanitize_html(cls, v: str | None) -> str | None:
        if v is None:
            return v
        return _strip_html(v) if isinstance(v, str) else v


class SystemOut(BaseModel):
    id: str
    org_id: str
    name: str
    description: str
    purpose: str
    department: str
    risk_level: str
    status: str
    data_sources: list[str]
    transparency_info: str
    responsible_person: str
    vendor: str
    human_oversight: str
    deployment_date: str
    last_reviewed: str
    legal_basis: str
    impact_assessment: str
    annex_iii_category: str
    transparency_score: int
    plain_summary: str = ""
    contact_email: str = ""
    usage_frequency: str = ""
    usage_volume: str = ""
    affected_groups: list[str] = []
    geographic_scope: str = ""
    created_at: str
    updated_at: str


class PublicSystemOut(BaseModel):
    """Julkinen näkymä — ei sisäisiä kenttiä."""

    id: str
    name: str
    description: str
    purpose: str
    department: str
    risk_level: str
    status: str
    data_sources: list[str] = []
    transparency_info: str
    responsible_person: str
    vendor: str
    human_oversight: str
    deployment_date: str
    last_reviewed: str
    legal_basis: str
    annex_iii_category: str
    transparency_score: int
    plain_summary: str = ""
    contact_email: str = ""


# ---------------------------------------------------------------------------
# FRIA Assessments
# ---------------------------------------------------------------------------


class FRIACreate(BaseModel):
    system_id: str | None = None
    system_name: str = Field(..., min_length=1, max_length=200)
    system_description: str = Field(..., min_length=1, max_length=5000)
    assessor: str = Field(default="", max_length=200)
    assessment_type: str = "manual"
    answers: dict[str, Any] = {}
    # Uudet DPIA- ja lieventämiskentät
    dpia_reference: str = Field(default="", max_length=200)
    dpia_date: str = ""
    dpia_covers: list[str] = []
    mitigations: list[dict[str, Any]] = []

    @field_validator("dpia_date")
    @classmethod
    def validate_dpia_date(cls, v: str) -> str:
        if v and not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("dpia_date muodossa YYYY-MM-DD")
        return v

    @field_validator("system_name", "system_description", "assessor", mode="before")
    @classmethod
    def sanitize_html(cls, v: str | None) -> str | None:
        if v is None:
            return v
        return _strip_html(v) if isinstance(v, str) else v


class FRIAUpdate(BaseModel):
    system_name: str | None = None
    system_description: str | None = None
    assessor: str | None = None
    answers: dict[str, Any] | None = None
    status: str | None = None
    dpia_reference: str | None = None
    dpia_date: str | None = None
    dpia_covers: list[str] | None = None
    mitigations: list[dict[str, Any]] | None = None


class FRIAOut(BaseModel):
    id: str
    system_id: str | None
    system_name: str
    system_description: str
    assessor: str
    assessment_date: str
    assessment_type: str
    overall_score: float
    overall_risk_level: str
    categories: dict[str, Any]
    answers: dict[str, Any]
    recommendations: list[str]
    status: str
    pdf_path: str
    dpia_reference: str
    dpia_date: str
    dpia_covers: list[str]
    mitigations: list[dict[str, Any]]
    version: int
    created_at: str
    updated_at: str


class HeuristicRequest(BaseModel):
    description: str
    system_name: str = ""


# ---------------------------------------------------------------------------
# Pre-screening (Esitarkistus)
# ---------------------------------------------------------------------------


class PrescreenRequest(BaseModel):
    """Esitarkistus: onko tekoäly, mikä riskitaso, tarvitaanko FRIA?"""

    # 1. Onko järjestelmä AI Actin mukainen tekoälyjärjestelmä? (Art. 3(1))
    is_ai_system: str = "unsure"  # "yes" / "no" / "unsure"

    # 2. Onko deployer julkisoikeudellinen toimija?
    is_public_authority: bool = False

    # 3. Onko järjestelmä Annex III -toimialueella?
    annex_iii_domains: list[str] = []  # lista valituista domain-avaimista

    # 4. Kuvaus luokittelua varten
    system_name: str = ""
    system_description: str = ""
    system_department: str = ""


class PrescreenResult(BaseModel):
    """Esitarkistuksen tulos ja ohjeet."""

    is_ai: bool
    is_ai_note: str
    risk_level: str
    risk_level_fi: str
    fria_required: bool
    fria_required_reason: str
    reporting_required: bool  # Ilmoitus markkinavalvontaviranomaiselle
    reporting_note: str
    next_steps: list[str]
    applicable_articles: list[str]
    matched_domains: list[str]
    confidence: float


# ---------------------------------------------------------------------------
# Risk Classification
# ---------------------------------------------------------------------------


class RiskClassifyRequest(BaseModel):
    description: str
    name: str = ""
    department: str = ""


class RiskClassifyResponse(BaseModel):
    risk_level: str
    confidence: float
    annex_iii_category: str
    reasoning: str
    matched_keywords: list[str]


# ---------------------------------------------------------------------------
# Calendar
# ---------------------------------------------------------------------------


class ReminderCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    due_date: str
    articles: list[str] = []

    @field_validator("due_date")
    @classmethod
    def validate_date(cls, v: str) -> str:
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            raise ValueError("Päivämäärä muodossa YYYY-MM-DD")
        return v


class ReminderUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    due_date: str | None = None
    articles: list[str] | None = None
    completed: bool | None = None


class ReminderOut(BaseModel):
    id: str
    org_id: str
    title: str
    description: str
    due_date: str
    articles: list[str]
    completed: bool
    created_at: str


class MilestoneOut(BaseModel):
    date: str
    title: str
    description: str
    articles: list[str]
    category: str
    is_past: bool


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------


class DashboardStats(BaseModel):
    total_systems: int
    by_risk_level: dict[str, int]
    by_status: dict[str, int]
    fria_total: int
    fria_completed: int
    fria_pending_approval: int
    upcoming_milestones: list[MilestoneOut]
    transparency_avg: float
    high_risk_without_fria: int
    getting_started: list[dict[str, str]] | None = None


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------


class EURegistrationExport(BaseModel):
    export_date: str
    organization: str
    municipality: str
    systems: list[dict[str, Any]]
    fria_assessments: list[dict[str, Any]]
    schema_version: str = "EU-AI-Act-Art49-v1"


# ---------------------------------------------------------------------------
# API Keys
# ---------------------------------------------------------------------------


class ApiKeyCreate(BaseModel):
    name: str
    scopes: list[str] = ["read:systems", "read:fria"]


class ApiKeyOut(BaseModel):
    id: str
    name: str
    key_prefix: str
    scopes: list[str]
    created_by: str
    created_at: str
    last_used_at: str
    active: bool


class ApiKeyCreated(ApiKeyOut):
    """Palautetaan vain luontihetkellä — sisältää koko avaimen."""

    key: str


# ---------------------------------------------------------------------------
# Webhooks
# ---------------------------------------------------------------------------


class WebhookCreate(BaseModel):
    url: str
    events: list[str]


class WebhookOut(BaseModel):
    id: str
    url: str
    events: list[str]
    active: bool
    created_at: str
    last_triggered_at: str
    failure_count: int


# ---------------------------------------------------------------------------
# Citizen Feedback
# ---------------------------------------------------------------------------


class FeedbackCreate(BaseModel):
    feedback_type: str
    message: str = Field(..., min_length=10, max_length=2000)
    # contact_email on vapaaehtoinen — ei kirjata audit-logiin (GDPR)
    contact_email: str = Field(default="", max_length=254)

    @field_validator("feedback_type")
    @classmethod
    def validate_feedback_type(cls, v: str) -> str:
        if v not in ("question", "concern", "suggestion", "complaint"):
            raise ValueError("feedback_type must be one of: question, concern, suggestion, complaint")
        return v

    @field_validator("contact_email")
    @classmethod
    def validate_contact_email(cls, v: str) -> str:
        if v and "@" not in v:
            raise ValueError("Virheellinen sähköpostiosoite")
        return v

    @field_validator("message", mode="before")
    @classmethod
    def sanitize_message(cls, v: str | None) -> str | None:
        if v is None:
            return v
        return _strip_html(v) if isinstance(v, str) else v


class FeedbackOut(BaseModel):
    id: str
    system_id: str
    feedback_type: str
    message: str
    contact_email: str
    status: str
    admin_response: str = ""
    created_at: str
    updated_at: str
