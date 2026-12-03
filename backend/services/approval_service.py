import json
import hashlib
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.orm import Session
from backend.repositories.approval_repository import ApprovalRepository
from backend.repositories.investigation_repository import InvestigationRepository
from backend.models.customer import Customer
from backend.models.audit import AuditLog
from backend.models.enums import ApprovalStatus, InvestigationStatus, ComplianceStatus
from backend.utils.exceptions import ResourceNotFoundException
from backend.logging import logger


class ApprovalService:
    """Service layer managing human approval queue operations."""

    def __init__(self):
        self.approval_repo = ApprovalRepository()
        self.inv_repo = InvestigationRepository()

    def get_approval_queue(self, db: Session) -> List[Dict[str, Any]]:
        approvals = self.approval_repo.list_approvals(db, status=ApprovalStatus.PENDING)
        customers = {c.customer_id: c for c in db.query(Customer).all()}
        result = []
        for app in approvals:
            inv = self.inv_repo.get_by_investigation_id(db, app.investigation_id)
            cust = customers.get(inv.customer_id) if inv else None
            result.append({
                "approval_id": app.approval_id,
                "investigation_id": app.investigation_id,
                "token_id": inv.token_id if inv else "TOK_UNKNOWN",
                "customer_id": inv.customer_id if inv else "",
                "customer_name": cust.name if cust else "Customer",
                "title": inv.title if inv else "Pending Dispute Approval",
                "dispute_amount": float(getattr(inv, "dispute_amount", 0.0) or 0.0) if inv else 0.0,
                "currency": getattr(inv, "currency", "INR") if inv else "INR",
                "issue_type": inv.issue_type.value if inv and hasattr(inv.issue_type, "value") else "DISPUTE",
                "priority": inv.priority.value if inv and hasattr(inv.priority, "value") else "HIGH",
                "recommended_decision": (inv.final_decision if inv else None) or "FULL_REFUND",
                "confidence": getattr(inv, "confidence", None),
                "status": app.status.value,
                "reason": app.reason,
                "created_at": app.created_at.isoformat() + "Z"
            })
        return result

    def get_approval_detail(self, db: Session, approval_id: str) -> Dict[str, Any]:
        app = self.approval_repo.get_by_approval_id(db, approval_id)
        if not app:
            raise ResourceNotFoundException("Approval Record", approval_id)

        inv = self.inv_repo.get_by_investigation_id(db, app.investigation_id)
        cust = db.query(Customer).filter(Customer.customer_id == inv.customer_id).first() if inv else None
        logs = self.inv_repo.get_execution_logs(db, app.investigation_id) if inv else []
        artifacts = self.inv_repo.get_artifacts(db, app.investigation_id) if inv else []

        art_map = {}
        for a in artifacts:
            try:
                art_map[a.agent_name] = json.loads(a.artifact_json)
            except Exception:
                art_map[a.agent_name] = {}

        return {
            "approval_id": app.approval_id,
            "investigation_id": app.investigation_id,
            "token_id": inv.token_id if inv else "",
            "customer_id": inv.customer_id if inv else "",
            "customer": {
                "customer_id": cust.customer_id,
                "name": cust.name,
                "email": cust.email,
                "phone": cust.phone,
                "account_number": cust.account_number,
                "risk_level": cust.risk_level.value if hasattr(cust.risk_level, "value") else str(cust.risk_level),
            } if cust else {},
            "title": inv.title if inv else "",
            "description": inv.description if inv else "",
            "dispute_amount": float(getattr(inv, "dispute_amount", 0.0) or 0.0) if inv else 0.0,
            "currency": getattr(inv, "currency", "INR") if inv else "INR",
            "confidence": getattr(inv, "confidence", None) if inv else None,
            "recommended_decision": (inv.final_decision if inv else None) or "FULL_REFUND",
            "decision_type": (inv.decision_type if inv else None) or "PROVISIONAL_CREDIT",
            "decision": art_map.get("DecisionIntelligenceAgent", {}),
            "zero_trust": art_map.get("ZeroTrustDecisionValidationAgent", {}),
            "policy": art_map.get("PolicyGuardrailAgent", {}),
            "privacy": art_map.get("ZeroKnowledgePrivacyEngine", {}),
            "status": app.status.value,
            "reason": app.reason,
            "agent_logs": [
                {
                    "agent_name": log.agent_name,
                    "status": log.status.value,
                    "execution_time": log.execution_time,
                    "confidence": log.confidence,
                    "model_used": log.model_used,
                    "completed_at": log.completed_at.isoformat() + "Z" if log.completed_at else None
                } for log in logs
            ],
            "reviewed_at": app.reviewed_at.isoformat() + "Z"
        }

    def _record_human_audit(self, db: Session, investigation_id: str, action: str, reviewer_id: str, notes: Optional[str]) -> None:
        raw = f"{investigation_id}:{action}:{reviewer_id}:{datetime.utcnow().isoformat()}:{notes or ''}"
        audit_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        entry = AuditLog(
            investigation_id=investigation_id,
            audit_hash=audit_hash,
            decision_type=action,
            compliance_status=ComplianceStatus.PASSED if action == "HUMAN_APPROVED" else ComplianceStatus.FAILED,
            remarks=f"Operations officer {reviewer_id} recorded {action}: {notes or 'Standard compliance sign-off.'}"
        )
        db.add(entry)

    def approve_investigation(self, db: Session, approval_id: str, reviewer_id: str, notes: Optional[str] = None) -> Dict[str, Any]:
        app = self.approval_repo.get_by_approval_id(db, approval_id)
        if not app:
            raise ResourceNotFoundException("Approval Record", approval_id)

        app.status = ApprovalStatus.APPROVED
        app.reviewed_by = reviewer_id
        app.reviewed_at = datetime.utcnow()
        if notes:
            app.reason = f"Approved by officer: {notes}"

        inv = self.inv_repo.get_by_investigation_id(db, app.investigation_id)
        if inv:
            inv.status = InvestigationStatus.APPROVED
            if not inv.final_decision:
                inv.final_decision = "FULL_REFUND"
            inv.completed_at = datetime.utcnow()

        self._record_human_audit(db, app.investigation_id, "HUMAN_APPROVED", reviewer_id, notes)
        db.commit()
        logger.info(f"[ApprovalService] Approval {approval_id} APPROVED by employee {reviewer_id}")
        return self.get_approval_detail(db, approval_id)

    def reject_investigation(self, db: Session, approval_id: str, reviewer_id: str, notes: Optional[str] = None) -> Dict[str, Any]:
        app = self.approval_repo.get_by_approval_id(db, approval_id)
        if not app:
            raise ResourceNotFoundException("Approval Record", approval_id)

        app.status = ApprovalStatus.REJECTED
        app.reviewed_by = reviewer_id
        app.reviewed_at = datetime.utcnow()
        if notes:
            app.reason = f"Rejected by officer: {notes}"

        inv = self.inv_repo.get_by_investigation_id(db, app.investigation_id)
        if inv:
            inv.status = InvestigationStatus.REJECTED
            inv.final_decision = "REJECT_CLAIM"
            inv.completed_at = datetime.utcnow()

        self._record_human_audit(db, app.investigation_id, "HUMAN_REJECTED", reviewer_id, notes)
        db.commit()
        logger.info(f"[ApprovalService] Approval {approval_id} REJECTED by employee {reviewer_id}")
        return self.get_approval_detail(db, approval_id)
