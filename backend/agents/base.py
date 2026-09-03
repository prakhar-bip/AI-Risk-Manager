import json
import time
import hashlib
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.config import settings
from backend.logging import logger
from backend.schemas.agent import AgentContext, AgentExecutionResult
from backend.prompts.agent_prompts import AGENT_SYSTEM_PROMPTS
from backend.orchestrator.llm_client import llm_client


class BaseAgent(ABC):
    """Abstract base class for all Autonomous AI Risk Manager agents."""

    def __init__(self, name: str, step_number: int):
        self.name = name
        self.step_number = step_number
        self.system_prompt = AGENT_SYSTEM_PROMPTS.get(name, "")
        self.model = settings.NVIDIA_MODEL or settings.GROQ_MODEL
        self._llm = llm_client

    def call_llm(self, user_prompt: str, temperature: float = 0.1) -> str:
        """Calls Multi-LLM Gateway with graceful fallback to deterministic generation."""
        res = self._llm.generate_json(
            system_prompt=self.system_prompt,
            user_prompt=user_prompt,
            model=self.model,
            temperature=temperature
        )
        if res:
            return json.dumps(res)

        return self._generate_fallback_response(user_prompt)

    @abstractmethod
    def _generate_fallback_response(self, user_prompt: str) -> str:
        """Rule-based JSON output when LLM API is unavailable."""
        pass

    @abstractmethod
    def execute(self, context: AgentContext, db: Session) -> AgentExecutionResult:
        """Executes agent task and returns AgentExecutionResult."""
        pass

    def compute_hash(self, input_data: str, output_data: str) -> str:
        """Generates SHA-256 hash signature for audit logging."""
        timestamp = str(time.time())
        raw = f"{self.name}:{self.step_number}:{input_data}:{output_data}:{timestamp}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()
