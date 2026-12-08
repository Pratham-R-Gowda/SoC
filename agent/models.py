from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone


class NormalizedEvent(BaseModel):
    event_id: str
    timestamp_utc: datetime
    event_type: str
    user: Optional[str] = None
    src_ip: Optional[str] = None
    geo: Optional[Dict[str, Any]] = None
    device: Optional[str] = None
    app: Optional[str] = None
    outcome: Optional[str] = None
    source_system: str
    raw_ref: str = Field(default="", description="Reference to raw vendor payload for audit")

    @validator("timestamp_utc", pre=True)
    def ensure_utc(cls, v):
        if isinstance(v, str):
            return datetime.fromisoformat(v).replace(tzinfo=timezone.utc)
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v


class UserRisk(BaseModel):
    user: str
    score: int = Field(ge=0, le=100, description="Risk score 0-100")
    level: str = Field(
        default="low",
        description="low|medium|high",
    )
    factors: List[str] = Field(default_factory=list)
    source_system: str
    as_of: datetime

    @validator("score")
    def score_range(cls, v):
        if not 0 <= v <= 100:
            raise ValueError("score must be between 0 and 100")
        return v


class EndpointStatus(BaseModel):
    host: str
    online: bool
    isolated: bool = False
    last_seen: datetime
    os: Optional[str] = None
    risk: str = "low"
    source_system: str

    @validator("last_seen", pre=True)
    def ensure_utc(cls, v):
        if isinstance(v, str):
            return datetime.fromisoformat(v).replace(tzinfo=timezone.utc)
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v


class IntelVerdict(BaseModel):
    indicator: str
    type: str  # "ip", "domain", "hash"
    verdict: str  # "benign", "suspicious", "malicious"
    confidence: float = Field(ge=0, le=1, description="Confidence 0.0-1.0")
    tags: List[str] = Field(default_factory=list)
    source_system: str
    as_of: datetime

    @validator("confidence")
    def confidence_range(cls, v):
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence must be between 0.0 and 1.0")
        return v


class Ticket(BaseModel):
    id: str
    url: str
    status: str = "open"

    @validator("status")
    def status_allowed(cls, v):
        if v not in {"open", "closed", "resolved"}:
            raise ValueError("status must be one of: open, closed, resolved")
        return v