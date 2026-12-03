from typing import Dict, Any
from backend.config import settings
from backend.orchestrator.llm_client import llm_client


# In-memory settings store initialized from app settings
SYSTEM_SETTINGS: Dict[str, Any] = {
    "models": {
        "primary_provider": getattr(settings, "PRIMARY_LLM_PROVIDER", "nvidia"),
        "primary_model": getattr(settings, "NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b"),
        "fallback_model": getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b"),
        "embedding_model": getattr(settings, "EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2"),
        "nvidia_base_url": getattr(settings, "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1"),
        "groq_base_url": getattr(settings, "GROQ_BASE_URL", "https://api.groq.com/openai/v1"),
    },
    "temperature": {
        "default_temperature": 0.1,
        "decision_temperature": 0.2,
        "zero_trust_temperature": 0.0
    },
    "privacy": {
        "pii_shield_enabled": True,
        "deterministic_tokenization": True,
        "mask_customer_names": True,
        "mask_pan_and_accounts": True
    },
    "rag": {
        "top_k_chunks": 5,
        "similarity_threshold": 0.70,
        "chunk_size": 512,
        "chunk_overlap": 50
    },
    "thresholds": {
        "auto_approval_limit_inr": 25000.0,
        "high_risk_fraud_score_threshold": 0.70,
        "min_decision_confidence": 0.85,
        "max_zero_trust_revisions": 1
    }
}


class SettingsService:
    """Service layer managing system settings configuration and LLM status."""

    @staticmethod
    def get_settings() -> Dict[str, Any]:
        result = dict(SYSTEM_SETTINGS)
        result["llm_health"] = llm_client.get_providers_status()
        return result

    @staticmethod
    def update_settings(payload: Dict[str, Any]) -> Dict[str, Any]:
        global SYSTEM_SETTINGS
        allowed_categories = {"models", "temperature", "privacy", "rag", "thresholds"}
        for category, vals in payload.items():
            if category not in allowed_categories:
                continue
            if isinstance(vals, dict):
                # Never allow overwriting external base URLs via API payload (prevent SSRF)
                safe_vals = {
                    k: v for k, v in vals.items()
                    if k not in {"nvidia_base_url", "groq_base_url"}
                }
                SYSTEM_SETTINGS[category].update(safe_vals)

        # Propagate runtime model/provider/threshold changes to active services
        models_cfg = SYSTEM_SETTINGS.get("models", {})
        if "primary_provider" in models_cfg:
            prov = str(models_cfg["primary_provider"]).lower()
            if prov in {"nvidia", "groq"}:
                llm_client.primary_provider = prov
        if "primary_model" in models_cfg and models_cfg["primary_model"]:
            llm_client.nvidia_model = str(models_cfg["primary_model"])
        if "fallback_model" in models_cfg and models_cfg["fallback_model"]:
            llm_client.groq_model = str(models_cfg["fallback_model"])

        temp_cfg = SYSTEM_SETTINGS.get("temperature", {})
        if "default_temperature" in temp_cfg:
            try:
                llm_client.temperature = float(temp_cfg["default_temperature"])
            except (TypeError, ValueError):
                pass

        return SettingsService.get_settings()
