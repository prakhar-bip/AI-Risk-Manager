from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict
from backend.models.enums import InvestigationIssueType, InvestigationPriority, InvestigationStatus


class InvestigationCreate(BaseModel):
    customer_id: str
    title: str
    description: str
    dispute_amount: float = 0.0
    currency: str = "INR"
    issue_type: InvestigationIssueType = InvestigationIssueType.DOUBLE_CHARGE
    priority: InvestigationPriority = InvestigationPriority.MEDIUM
    auto_start: bool = False


class InvestigationResponse(BaseModel):
    investigation_id: str
    token_id: str
    customer_id: str
    title: str
    description: str
    dispute_amount: float = 0.0
    currency: str = "INR"
    issue_type: InvestigationIssueType
    priority: InvestigationPriority
    status: InvestigationStatus
    current_agent: Optional[str] = None
    decision_type: Optional[str] = None
    final_decision: Optional[str] = None
    confidence: Optional[float] = None
    created_by: str
    completed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
