"""Orchestrator package with PEP 562 lazy imports to prevent circular dependency cycles."""

__all__ = [
    "WorkflowOrchestrator",
    "OrchestratorService",
    "orchestrator_service",
    "PromptManager",
    "groq_client",
    "llm_client",
    "MultiLLMClient",
]


def __getattr__(name: str):
    if name == "WorkflowOrchestrator":
        from backend.orchestrator.workflow import WorkflowOrchestrator
        return WorkflowOrchestrator
    if name in ("OrchestratorService", "orchestrator_service"):
        from backend.orchestrator.orchestrator_service import OrchestratorService, orchestrator_service
        return OrchestratorService if name == "OrchestratorService" else orchestrator_service
    if name == "PromptManager":
        from backend.orchestrator.prompt_manager import PromptManager
        return PromptManager
    if name == "groq_client":
        from backend.orchestrator.groq_client import groq_client
        return groq_client
    if name in ("llm_client", "MultiLLMClient"):
        from backend.orchestrator.llm_client import llm_client, MultiLLMClient
        return llm_client if name == "llm_client" else MultiLLMClient
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
