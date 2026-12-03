import json
import time
import hashlib
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from backend.logging import logger
from backend.agents.agent_context import AgentContext
from backend.orchestrator.llm_client import llm_client
from backend.models import AgentExecutionLog, AgentArtifact, Investigation, AuditLog
from backend.models.enums import AgentExecutionStatus, InvestigationStatus, ComplianceStatus


class BaseAgent(ABC):
    """Abstract Base Class for all Autonomous AI Risk Manager Backend Agents."""

    def __init__(self, name: str, step_number: int):
        from backend.orchestrator.prompt_manager import PromptManager
        self.name = name
        self.step_number = step_number
        self.logger = logger
        
        config = PromptManager.get_agent_config(name)
        self.system_prompt = config["system_prompt"]
        self.model = config["model"]
        self.temperature = config["temperature"]
        self.max_tokens = config["max_tokens"]
        self.last_model_used = self.model
        self.last_provider_used = "primary"

    def call_llm(self, user_prompt: str, response_model=None) -> Dict[str, Any]:
        """Calls Multi-LLM Gateway (NVIDIA NIM -> Groq -> Deterministic engine)."""
        from backend.services.settings_service import SYSTEM_SETTINGS
        models_cfg = SYSTEM_SETTINGS.get("models", {})
        preferred_provider = models_cfg.get("primary_provider", llm_client.primary_provider)
        selected_model = (
            models_cfg.get("primary_model")
            if preferred_provider == "nvidia"
            else models_cfg.get("fallback_model")
        ) or self.model

        res = llm_client.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            model=selected_model,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            preferred_provider=preferred_provider
        )
        if res:
            self.last_model_used = res.get("_meta_model", selected_model)
            self.last_provider_used = res.get("_meta_provider", preferred_provider)
            return res

        self.last_model_used = "DeterministicFinancialRulesEngine"
        self.last_provider_used = "deterministic"
        return self._generate_fallback(user_prompt)

    @abstractmethod
    def _generate_fallback(self, user_prompt: str) -> Dict[str, Any]:
        """Rule-based fallback response if all LLM APIs are offline or unconfigured."""
        pass

    @abstractmethod
    def execute(self, context: AgentContext, db: Session) -> AgentContext:
        """Executes agent logic, updates context, and returns modified AgentContext."""
        pass

    def compute_hash(self, input_data: str, output_data: str) -> str:
        """Generates SHA-256 cryptographic hash signature for audit tracking."""
        timestamp = str(time.time())
        raw = f"{self.name}:{self.step_number}:{input_data}:{output_data}:{timestamp}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def persist_step(
        self,
        context: AgentContext,
        db: Session,
        action_taken: str,
        output_payload: Dict[str, Any],
        execution_time_ms: float,
        status: AgentExecutionStatus = AgentExecutionStatus.SUCCESS
    ):
        """Immediately persists step execution log and artifact to database to support real-time UI streaming."""
        try:
            used_model = getattr(self, "last_model_used", self.model)
            # 1. Update Agent Execution Logs
            now_utc = datetime.now(timezone.utc).replace(tzinfo=None)
            exec_log = AgentExecutionLog(
                investigation_id=context.investigation_id,
                agent_name=self.name,
                status=status,
                execution_time=round(execution_time_ms / 1000.0, 3),
                confidence=float(context.decision_recommendation.get("confidence", 1.0)),
                model_used=used_model,
                started_at=now_utc,
                completed_at=now_utc
            )
            db.add(exec_log)

            # 2. Update Agent Artifacts
            artifact = AgentArtifact(
                investigation_id=context.investigation_id,
                agent_name=self.name,
                artifact_type=f"{self.name}_output",
                artifact_json=json.dumps(output_payload)
            )
            db.add(artifact)

            # 3. Update Investigation state
            inv = db.query(Investigation).filter(Investigation.investigation_id == context.investigation_id).first()
            if inv:
                inv.current_agent = self.name
                if self.name == "DecisionIntelligenceAgent":
                    inv.final_decision = context.decision_recommendation.get("recommendation")
                    inv.decision_type = context.decision_recommendation.get("suggested_action")
                    inv.confidence = float(context.decision_recommendation.get("confidence", 0.9))
                if self.name == "AuditAgent":
                    inv.status = context.status
                    inv.updated_at = now_utc

            # 4. Record Cryptographic Audit Trail
            input_summary = f"Investigation:{context.investigation_id}|Step:{self.step_number}"
            output_summary = json.dumps(output_payload)[:500]
            step_hash = self.compute_hash(input_summary, output_summary)

            audit_log = AuditLog(
                investigation_id=context.investigation_id,
                audit_hash=step_hash,
                decision_type=f"STEP_{self.step_number}_{self.name}",
                compliance_status=ComplianceStatus.PASSED,
                remarks=f"Agent {self.name} completed step {self.step_number}: {action_taken} (Model: {used_model})"
            )
            db.add(audit_log)
            db.commit()

            self.logger.info(
                f"[{self.name}] Step {self.step_number} persisted to DB. Duration: {execution_time_ms:.1f}ms. Hash: {step_hash[:8]}"
            )
        except Exception as e:
            db.rollback()
            self.logger.error(f"[{self.name}] Failed to persist step state to DB: {e}")
            raise e
