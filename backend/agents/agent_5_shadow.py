import time
from typing import Dict, Any
from sqlalchemy.orm import Session

from backend.agents.base_agent import BaseAgent
from backend.agents.agent_context import AgentContext
from backend.orchestrator.response_models import ShadowOutput


class PreFlightShadowSimulationAgent(BaseAgent):
    """Agent 5: Pre-Flight Shadow Simulation Agent for predictive financial, fraud, retention, and operational modeling."""

    def __init__(self):
        super().__init__(name="PreFlightShadowSimulationAgent", step_number=5)

    def _generate_fallback(self, user_prompt: str) -> Dict[str, Any]:
        amount = float(getattr(self, "_current_amount", 4999.0) or 4999.0)
        p = user_prompt.lower()
        if "prompt_injection_detected': true" in p or "flag_fraud" in p:
            fraud_score = 0.84
            retention = "NEUTRAL"
        elif "critical" in p or amount > 75000:
            fraud_score = 0.32
            retention = "POSITIVE"
        elif amount > 25000:
            fraud_score = 0.14
            retention = "POSITIVE"
        else:
            fraud_score = 0.06
            retention = "POSITIVE"

        return {
            "predicted_financial_impact": round(amount, 2),
            "fraud_risk_score": fraud_score,
            "customer_retention_impact": retention,
            "operational_cost": 150.0,
            "predictive_impact_summary": (
                f"Shadow simulation predicts net financial exposure of INR {amount:,.2f} with {fraud_score:.2f} fraud risk score. "
                f"Retention outlook: {retention}; estimated ops cost INR 150.00."
            )
        }

    def execute(self, context: AgentContext, db: Session) -> AgentContext:
        start_time = time.time()
        self.logger.info(f"[{self.name}] Running pre-flight shadow simulation for Investigation ID: {context.investigation_id}")

        self._current_amount = context.dispute_amount

        user_prompt = (
            f"Proposed Decision: {context.decision_recommendation}\n"
            f"Dispute Amount: {context.dispute_amount} {context.currency}\n"
            f"Evidence Package: {context.evidence_package}\n"
            f"Zero Trust Result: {context.zero_trust_result}\n\n"
            "Simulate and predict: 1) predicted_financial_impact (float), 2) fraud_risk_score (0.0 to 1.0), "
            "3) customer_retention_impact (POSITIVE, NEUTRAL, NEGATIVE), 4) operational_cost (float), "
            "and 5) predictive_impact_summary."
        )

        output_dict = self.call_llm(user_prompt, ShadowOutput)

        try:
            validated = ShadowOutput(**output_dict)
            shadow_data = validated.model_dump()
        except Exception:
            shadow_data = output_dict

        context.shadow_simulation = shadow_data

        execution_time_ms = (time.time() - start_time) * 1000
        self.persist_step(
            context=context,
            db=db,
            action_taken="PRE_FLIGHT_SIMULATION_COMPLETED",
            output_payload=shadow_data,
            execution_time_ms=execution_time_ms
        )

        return context
