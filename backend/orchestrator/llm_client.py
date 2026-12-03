import json
import time
import re
import urllib.request
import urllib.error
from typing import Dict, Any, Optional, Tuple, List
from backend.config import settings
from backend.logging import logger


class MultiLLMClient:
    """Enterprise-grade Multi-Provider LLM Gateway with automatic failover.
    
    Failover Hierarchy:
      Tier 1: NVIDIA NIM API (Primary - nvidia/nemotron-3-ultra-550b-a55b)
      Tier 2: Groq High-Throughput Fallback (openai/gpt-oss-120b)
      Tier 3: Intelligent Deterministic Rule Engine
    """

    def __init__(self):
        self.nvidia_key = getattr(settings, "NVIDIA_API_KEY", "")
        self.nvidia_base_url = getattr(settings, "NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1").rstrip("/")
        self.nvidia_model = getattr(settings, "NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")

        self.groq_key = getattr(settings, "GROQ_API_KEY", "")
        self.groq_base_url = getattr(settings, "GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
        self.groq_model = getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b")

        self.primary_provider = getattr(settings, "PRIMARY_LLM_PROVIDER", "nvidia").lower()
        self.timeout = getattr(settings, "LLM_TIMEOUT_SECONDS", 15)
        self.temperature = getattr(settings, "LLM_TEMPERATURE", 0.1)
        self.max_tokens = getattr(settings, "LLM_MAX_TOKENS", 2048)

        logger.info(
            f"[MultiLLMClient] Initialized Multi-LLM Gateway. "
            f"Primary={self.primary_provider.upper()}, "
            f"NVIDIA Model={self.nvidia_model}, Groq Model={self.groq_model}"
        )

    def _call_openai_compatible(
        self,
        base_url: str,
        api_key: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        require_json: bool = True
    ) -> Tuple[Optional[str], float]:
        """Direct HTTP invocation for OpenAI-compatible LLM endpoints."""
        endpoint = f"{base_url}/chat/completions"
        payload: Dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        if require_json:
            payload["response_format"] = {"type": "json_object"}

        body_bytes = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "AutonomousRiskManager/1.0"
        }

        req = urllib.request.Request(endpoint, data=body_bytes, headers=headers, method="POST")
        start_t = time.time()
        
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                elapsed = time.time() - start_t
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw)
                content = parsed["choices"][0]["message"]["content"]
                return content, elapsed
        except urllib.error.HTTPError as he:
            elapsed = time.time() - start_t
            error_body = ""
            try:
                error_body = he.read().decode("utf-8")[:300]
            except Exception:
                pass
            logger.warning(f"[MultiLLMClient] HTTP Error {he.code} from {endpoint}: {error_body}")
            raise
        except Exception as e:
            elapsed = time.time() - start_t
            logger.warning(f"[MultiLLMClient] Network/timeout error from {endpoint} after {elapsed:.2f}s: {e}")
            raise

    def _clean_and_parse_json(self, raw_text: str) -> Optional[Dict[str, Any]]:
        """Extracts and parses valid JSON from LLM response, stripping markdown backticks if present."""
        if not raw_text:
            return None
        text = raw_text.strip()

        # Try direct parse
        try:
            return json.loads(text)
        except Exception:
            pass

        # Try extracting code block ```json ... ```
        match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
        if match:
            try:
                return json.loads(match.group(1).strip())
            except Exception:
                pass

        # Try finding outermost { ... }
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
            try:
                return json.loads(text[first_brace : last_brace + 1])
            except Exception:
                pass

        logger.error(f"[MultiLLMClient] Failed to extract valid JSON from raw response:\n{raw_text[:200]}")
        return None

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        preferred_provider: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """Executes LLM request with automatic multi-provider failover."""
        temp = temperature if temperature is not None else self.temperature
        tokens = max_tokens if max_tokens is not None else self.max_tokens
        provider_pref = (preferred_provider or self.primary_provider).lower()

        # Build prioritized provider sequence
        if provider_pref == "nvidia":
            providers = [
                ("nvidia", self.nvidia_base_url, self.nvidia_key, model or self.nvidia_model),
                ("groq", self.groq_base_url, self.groq_key, self.groq_model)
            ]
        else:
            providers = [
                ("groq", self.groq_base_url, self.groq_key, model or self.groq_model),
                ("nvidia", self.nvidia_base_url, self.nvidia_key, self.nvidia_model)
            ]

        # Execute through failover chain
        placeholders = {"", "your-nvidia-nim-api-key", "your-groq-api-key", "nvapi-your-key-here", "gsk_your-key-here"}
        for name, base_url, key, target_model in providers:
            if not key or key.strip() in placeholders or not base_url:
                logger.debug(f"[MultiLLMClient] Skipping {name}: missing credentials")
                continue

            try:
                logger.info(f"[MultiLLMClient] Routing prompt to provider: {name.upper()} ({target_model})...")
                raw_content, latency = self._call_openai_compatible(
                    base_url=base_url,
                    api_key=key,
                    model=target_model,
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    temperature=temp,
                    max_tokens=tokens,
                    require_json=True
                )
                logger.info(f"[MultiLLMClient] {name.upper()} responded in {latency:.2f}s")
                parsed = self._clean_and_parse_json(raw_content)
                if parsed is not None:
                    # Attach metadata
                    parsed["_meta_provider"] = name
                    parsed["_meta_model"] = target_model
                    parsed["_meta_latency_sec"] = round(latency, 3)
                    return parsed
            except Exception as err:
                logger.warning(f"[MultiLLMClient] Provider {name.upper()} failed: {err}. Proceeding to failover...")

        logger.info("[MultiLLMClient] All online LLM providers exhausted. Falling back to deterministic agent rules.")
        return None

    def get_providers_status(self) -> Dict[str, Any]:
        """Returns runtime availability and health status of all configured LLM engines."""
        return {
            "primary_provider": self.primary_provider,
            "nvidia_nim": {
                "configured": bool(self.nvidia_key and self.nvidia_key.startswith("nvapi-")),
                "model": self.nvidia_model,
                "base_url": self.nvidia_base_url
            },
            "groq": {
                "configured": bool(self.groq_key and self.groq_key.startswith("gsk_")),
                "model": self.groq_model,
                "base_url": self.groq_base_url
            },
            "fallback_engine": "DeterministicFinancialRulesEngine"
        }


# Global singleton instance
llm_client = MultiLLMClient()
