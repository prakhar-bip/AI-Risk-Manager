import pytest
from unittest.mock import patch, MagicMock
from backend.orchestrator.llm_client import MultiLLMClient


def test_multi_llm_status_reporting():
    client = MultiLLMClient()
    status = client.get_providers_status()
    assert "primary_provider" in status
    assert "nvidia_nim" in status
    assert "groq" in status
    assert "fallback_engine" in status


def test_clean_and_parse_json_variants():
    client = MultiLLMClient()

    # Plain JSON
    plain = '{"recommendation": "FULL_REFUND", "confidence": 0.95}'
    parsed_plain = client._clean_and_parse_json(plain)
    assert parsed_plain["recommendation"] == "FULL_REFUND"
    assert parsed_plain["confidence"] == 0.95

    # Markdown codeblock with json tag
    md_json = '```json\n{"recommendation": "PARTIAL_REFUND", "confidence": 0.88}\n```'
    parsed_md = client._clean_and_parse_json(md_json)
    assert parsed_md["recommendation"] == "PARTIAL_REFUND"

    # Conversational text surrounding JSON
    surrounded = 'Here is the analysis:\n{"recommendation": "REJECT_CLAIM"}\nHope this helps.'
    parsed_surrounded = client._clean_and_parse_json(surrounded)
    assert parsed_surrounded["recommendation"] == "REJECT_CLAIM"


def test_multi_llm_fallback_chain_on_failure():
    client = MultiLLMClient()

    # Mock _call_openai_compatible to raise exception on both providers
    with patch.object(client, "_call_openai_compatible", side_effect=RuntimeError("Connection refused")):
        res = client.generate_json(
            system_prompt="Test system",
            user_prompt="Test user"
        )
        # Should gracefully return None so agent invokes deterministic engine
        assert res is None


def test_multi_llm_groq_failover_when_nvidia_times_out():
    client = MultiLLMClient()
    client.nvidia_key = "nvapi-test-key"
    client.groq_key = "gsk_test_key"

    def mock_call(base_url, api_key, model, *args, **kwargs):
        if "nvidia" in base_url:
            raise TimeoutError("NVIDIA read timeout")
        # Groq succeeds
        return '{"source": "groq_success"}', 0.45

    with patch.object(client, "_call_openai_compatible", side_effect=mock_call):
        res = client.generate_json(
            system_prompt="Test system",
            user_prompt="Test user",
            preferred_provider="nvidia"
        )
        assert res is not None
        assert res["source"] == "groq_success"
        assert res["_meta_provider"] == "groq"
