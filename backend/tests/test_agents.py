import pytest
from unittest.mock import patch
from backend.database import SessionLocal, init_db
from backend.agents.agent_context import AgentContext
from backend.agents.agent_1_intake import IntelligentCaseIntakeAgent
from backend.agents.agent_3_decision import DecisionIntelligenceAgent
from backend.agents.agent_4_zero_trust import ZeroTrustDecisionValidationAgent
from backend.agents.agent_6_privacy import ZeroKnowledgePrivacyEngine
from backend.agents.agent_7_guardrail import PolicyGuardrailAgent
from backend.models import Customer, Employee, Investigation


@pytest.fixture(scope="module")
def db_session():
    init_db()
    session = SessionLocal()
    try:
        if not session.query(Employee).filter(Employee.employee_id == "TEST").first():
            session.add(
                Employee(
                    employee_id="TEST",
                    name="Test Operator",
                    email="test-op@test.riskmanager.ai",
                    password_hash="not-for-login",
                )
            )
            session.commit()
        if not session.query(Customer).filter(Customer.customer_id == "CUS-001").first():
            session.add(
                Customer(
                    customer_id="CUS-001",
                    name="Test Customer",
                    email="cus-001@test.riskmanager.ai",
                    phone="+91-9000000001",
                    account_number="TEST-ACC-001",
                )
            )
            session.commit()
        # Create test investigation records
        for inv_id in ["TEST-UNDER", "TEST-OVER"]:
            existing = session.query(Investigation).filter(Investigation.investigation_id == inv_id).first()
            if not existing:
                inv = Investigation(
                    investigation_id=inv_id,
                    token_id=f"TKN-{inv_id}",
                    customer_id="CUS-001",
                    title="Test Dispute",
                    description="Duplicate charge dispute",
                    created_by="TEST"
                )
                session.add(inv)
        session.commit()
        yield session
    finally:
        session.close()


def test_intelligent_intake_fallback():
    agent = IntelligentCaseIntakeAgent()
    fallback = agent._generate_fallback("Customer claims duplicate debit twice")
    assert "intent" in fallback
    assert "priority" in fallback
    assert "classification" in fallback
    assert fallback["intent"] == "DISPUTE_DOUBLE_CHARGE"
    assert fallback["classification"] == "DOUBLE_CHARGE"


def test_privacy_engine_redaction():
    agent = ZeroKnowledgePrivacyEngine()
    test_text = "Customer John Doe with PAN ABCDE1234F and phone 9876543210 complained."
    fallback = agent._generate_fallback(test_text)
    assert "sanitized_complaint" in fallback
    assert "detected_pii" in fallback
    assert "token_mappings" in fallback


def test_decision_intelligence_recommendation():
    agent = DecisionIntelligenceAgent()
    fallback = agent._generate_fallback("Evaluate duplicate debit")
    assert fallback["recommendation"] == "FULL_REFUND"
    assert fallback["confidence"] >= 0.90
    assert "suggested_action" in fallback


def test_zero_trust_validation_pass():
    agent = ZeroTrustDecisionValidationAgent()
    fallback = agent._generate_fallback("Verify claim")
    assert fallback["status"] == "PASS"
    assert fallback["contradiction_detected"] is False
    assert fallback["prompt_injection_detected"] is False


def test_policy_guardrail_ceiling_enforcement(db_session):
    agent = PolicyGuardrailAgent()
    
    # Mock call_llm so test executes instantly with deterministic guardrail rules
    def mock_call_llm(user_prompt, response_model=None):
        return agent._generate_fallback(user_prompt)

    with patch.object(agent, "call_llm", side_effect=mock_call_llm):
        # Case under limit (<= 25000)
        context_under = AgentContext(
            investigation_id="TEST-UNDER",
            token_id="TKN-TEST-UNDER",
            customer_id="CUS-001",
            customer_complaint="Small dispute",
            dispute_amount=5000.0,
            currency="INR"
        )
        context_under.decision_recommendation = {"confidence": 0.95, "recommendation": "FULL_REFUND"}
        context_under.zero_trust_result = {"status": "PASS"}
        
        res_under = agent.execute(context_under, db_session)
        assert res_under.policy_evaluation["status"] == "AUTO"

        # Case exceeding limit (> 25000) mandates human approval
        context_over = AgentContext(
            investigation_id="TEST-OVER",
            token_id="TKN-TEST-OVER",
            customer_id="CUS-001",
            customer_complaint="Large dispute",
            dispute_amount=48000.0,
            currency="INR"
        )
        context_over.decision_recommendation = {"confidence": 0.95, "recommendation": "FULL_REFUND"}
        context_over.zero_trust_result = {"status": "PASS"}

        res_over = agent.execute(context_over, db_session)
        assert res_over.policy_evaluation["status"] == "HUMAN"
