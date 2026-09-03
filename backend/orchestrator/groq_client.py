from typing import Dict, Any, Optional
from backend.config import settings
from backend.logging import logger
from backend.orchestrator.llm_client import llm_client, MultiLLMClient


class GroqClientWrapper:
    """Compatibility bridge directing legacy calls to the Multi-LLM Gateway (NVIDIA NIM + Groq)."""

    def __init__(self):
        self._llm = llm_client

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 1024
    ) -> Optional[Dict[str, Any]]:
        """Delegates generation to Multi-LLM gateway with automatic failover."""
        return self._llm.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens
        )


# Global singleton instance maintaining backward compatibility
groq_client = GroqClientWrapper()
