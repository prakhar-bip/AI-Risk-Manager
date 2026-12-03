import re
import time
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.logging import logger
from backend.agents.agent_context import AgentContext
from backend.agents.agent_1_intake import IntelligentCaseIntakeAgent
from backend.agents.agent_2_context import EnterpriseContextRetrievalAgent
from backend.agents.agent_3_decision import DecisionIntelligenceAgent
from backend.agents.agent_4_zero_trust import ZeroTrustDecisionValidationAgent
from backend.agents.agent_5_shadow import PreFlightShadowSimulationAgent
from backend.agents.agent_6_privacy import ZeroKnowledgePrivacyEngine
from backend.agents.agent_7_guardrail import PolicyGuardrailAgent
from backend.agents.agent_8_execution import ExecutionAgent
from backend.agents.agent_9_audit import AuditAgent
from backend.models import Investigation, AgentExecutionLog, AgentArtifact
from backend.models.enums import InvestigationStatus


class WorkflowOrchestrator:
    """Enterprise 9-Agent AI Pipeline Controller with live database streaming for 1s polling and Zero-Trust single revision loop."""

    def __init__(self):
        self.agent_1_intake = IntelligentCaseIntakeAgent()
        self.agent_2_context = EnterpriseContextRetrievalAgent()
        self.agent_3_decision = DecisionIntelligenceAgent()
        self.agent_4_zero_trust = ZeroTrustDecisionValidationAgent()
        self.agent_5_shadow = PreFlightShadowSimulationAgent()
        self.agent_6_privacy = ZeroKnowledgePrivacyEngine()
        self.agent_7_guardrail = PolicyGuardrailAgent()
        self.agent_8_execution = ExecutionAgent()
        self.agent_9_audit = AuditAgent()

    @staticmethod
    def _extract_amount_from_text(text: str) -> float:
        if not text:
            return 0.0
        match = re.search(r'(?:₹|rs\.?|inr|\$)\s*([\d,]+(?:\.\d+)?)', text, re.IGNORECASE)
        if match:
            try:
                return float(match.group(1).replace(",", ""))
            except ValueError:
                pass
        return 0.0

    @staticmethod
    def _mark_agent_running(inv: Investigation, agent_name: str, db: Session) -> None:
        inv.current_agent = agent_name
        db.commit()

    def run_investigation_pipeline(self, investigation_id_or_token: str, db: Session) -> AgentContext:
        """Executes full 9-agent investigation workflow, updating DB before and after every agent."""
        logger.info(f"[WorkflowOrchestrator] Starting 9-agent AI pipeline for investigation: {investigation_id_or_token}")

        # Fetch investigation by investigation_id OR token_id
        inv = db.query(Investigation).filter(
            (Investigation.investigation_id == investigation_id_or_token) |
            (Investigation.token_id == investigation_id_or_token)
        ).first()

        if not inv:
            raise ValueError(f"Investigation record {investigation_id_or_token} not found in database.")

        # Clear prior step logs/artifacts so re-runs stream clean step-by-step state
        db.query(AgentExecutionLog).filter(AgentExecutionLog.investigation_id == inv.investigation_id).delete()
        db.query(AgentArtifact).filter(AgentArtifact.investigation_id == inv.investigation_id).delete()

        resolved_amount = float(getattr(inv, "dispute_amount", 0.0) or 0.0)
        if resolved_amount <= 0.0:
            resolved_amount = self._extract_amount_from_text(inv.description)
            if resolved_amount > 0.0:
                inv.dispute_amount = resolved_amount

        inv.status = InvestigationStatus.IN_PROGRESS
        inv.current_agent = "IntelligentCaseIntakeAgent"
        inv.final_decision = None
        inv.decision_type = None
        inv.confidence = None
        inv.completed_at = None
        db.commit()

        # Initialize unified Agent Context
        context = AgentContext(
            investigation_id=inv.investigation_id,
            token_id=inv.token_id,
            customer_id=inv.customer_id,
            customer_complaint=inv.description,
            dispute_amount=resolved_amount,
            currency=getattr(inv, "currency", "INR") or "INR"
        )

        try:
            # Step 1: Intelligent Case Intake Agent
            self._mark_agent_running(inv, "IntelligentCaseIntakeAgent", db)
            context = self.agent_1_intake.execute(context, db)

            # Step 2: Enterprise Context Retrieval Agent
            self._mark_agent_running(inv, "EnterpriseContextRetrievalAgent", db)
            context = self.agent_2_context.execute(context, db)

            # Step 3: Decision Intelligence Agent
            self._mark_agent_running(inv, "DecisionIntelligenceAgent", db)
            context = self.agent_3_decision.execute(context, db)

            # Step 4: Zero Trust Decision Validation Agent
            self._mark_agent_running(inv, "ZeroTrustDecisionValidationAgent", db)
            context = self.agent_4_zero_trust.execute(context, db)

            # Check if Zero Trust requested REVISION and no revision has been performed yet
            zero_trust_status = context.zero_trust_result.get("status")
            if zero_trust_status == "REVISE" and context.revision_count < 1:
                logger.info(f"[WorkflowOrchestrator] Zero Trust requested REVISION. Returning ONLY ONCE to Agent 3 with feedback.")
                context.revision_count += 1

                # Re-run Agent 3 with Zero Trust feedback
                self._mark_agent_running(inv, "DecisionIntelligenceAgent", db)
                context = self.agent_3_decision.execute(context, db)

                # Skip second Zero Trust validation and enforce protocol
                context.skip_zero_trust = True
                logger.info(f"[WorkflowOrchestrator] Post-revision: skipping second Zero Trust validation as per single revision limit.")

            # Step 5: Pre Flight Shadow Simulation Agent
            self._mark_agent_running(inv, "PreFlightShadowSimulationAgent", db)
            context = self.agent_5_shadow.execute(context, db)

            # Step 6: Privacy Engine (PII Tokenizer)
            self._mark_agent_running(inv, "ZeroKnowledgePrivacyEngine", db)
            context = self.agent_6_privacy.execute(context, db)

            # Step 7: Policy Guardrail Agent
            self._mark_agent_running(inv, "PolicyGuardrailAgent", db)
            context = self.agent_7_guardrail.execute(context, db)

            # Step 8: Execution Agent
            self._mark_agent_running(inv, "ExecutionAgent", db)
            context = self.agent_8_execution.execute(context, db)

            # Step 9: Cryptographic Audit Agent
            self._mark_agent_running(inv, "AuditAgent", db)
            context = self.agent_9_audit.execute(context, db)

            logger.info(f"[WorkflowOrchestrator] Successfully completed all 9 agents for investigation {inv.investigation_id}. Final status: {context.status}")

        except Exception as e:
            logger.error(f"[WorkflowOrchestrator] Pipeline execution failure: {e}", exc_info=True)
            inv.status = InvestigationStatus.REQUIRES_HUMAN_APPROVAL
            inv.current_agent = "ERROR_HALTED"
            db.commit()
            raise e

        return context
