import os
import random
import uuid
import json
import hashlib
from datetime import datetime, timedelta, timezone
from backend.database import SessionLocal, init_db
from backend.models import (
    Employee,
    Customer,
    Transaction,
    Investigation,
    Approval,
    AuditLog,
    KnowledgeDocument,
    AgentExecutionLog,
    AgentArtifact
)
from backend.models.document import DocumentChunk
from backend.models.enums import (
    EmployeeRole,
    CustomerRiskLevel,
    TransactionType,
    TransactionStatus,
    InvestigationIssueType,
    InvestigationPriority,
    InvestigationStatus,
    ApprovalStatus,
    ComplianceStatus,
    EmbeddingStatus,
    AgentExecutionStatus
)
from backend.utils.jwt import get_password_hash
from backend.utils.uuid_utils import generate_uuid
from backend.rag.vector_store import VectorStoreService
from backend.logging import logger


def seed_database():
    """Idempotently seeds enterprise demo data:
    Employees, Customers, Transactions, Investigations, Approvals,
    Knowledge Documents (+ vector store chunks), Agent Executions, and Audit Logs.
    """
    logger.info("Starting complete enterprise database seed process...")
    init_db()
    db = SessionLocal()
    now_utc = datetime.now(timezone.utc).replace(tzinfo=None)

    try:
        employee_configs = [
            ("EMP-1000", "Prakhar Batwal", "prakhar@riskmanager.ai", EmployeeRole.OPERATIONS_EXEC, "AI Risk Engineering & Architecture"),
            ("EMP-1001", "Alex Mercer", "employee@riskmanager.ai", EmployeeRole.OPERATIONS_EXEC, "Financial Operations"),
            ("EMP-1002", "Sarah Jenkins", "sarah.j@riskmanager.ai", EmployeeRole.CUSTOMER_SUPPORT, "Customer Support"),
            ("EMP-1003", "David Chen", "david.c@riskmanager.ai", EmployeeRole.FRAUD_ANALYST, "Fraud Risk Ops"),
            ("EMP-1004", "Maria Rodriguez", "maria.r@riskmanager.ai", EmployeeRole.COMPLIANCE_OFFICER, "Regulatory Compliance"),
            ("EMP-1005", "Michael Vance", "michael.v@riskmanager.ai", EmployeeRole.OPERATIONS_EXEC, "Operations Management"),
        ]

        employees = []
        for emp_id, name, email, role, dept in employee_configs:
            emp = db.query(Employee).filter((Employee.email == email) | (Employee.employee_id == emp_id)).first()
            if not emp:
                emp = Employee(
                    employee_id=emp_id,
                    name=name,
                    email=email,
                    password_hash=get_password_hash("Password123!"),
                    role=role,
                    department=dept
                )
                db.add(emp)
                db.flush()
            else:
                emp.name = name
                emp.email = email
                emp.role = role
                emp.department = dept
            employees.append(emp)

        db.commit()

        # 2. Seed 20 Customers
        customers = []
        customer_names = [
            "Rohan Sharma", "Priya Patel", "Amitabh Verma", "Sneha Gupta", "Vikram Singh",
            "Ananya Iyer", "Rajesh Kumar", "Meera Nair", "Sanjay Reddy", "Pooja Banerjee",
            "Karan Malhotra", "Divya Joshi", "Arjun Kapoor", "Kavita Rao", "Nikhil Saxena",
            "Shweta Mishra", "Tarun Choudhury", "Ritu Deshmukh", "Gaurav Bhatt", "Neha Kulkarni"
        ]

        for idx, c_name in enumerate(customer_names, 1):
            c_email = f"customer{idx}@example.com"
            c_acct = f"ACC_88{1000 + idx}"
            cust = db.query(Customer).filter(Customer.email == c_email).first()
            if not cust:
                risk = CustomerRiskLevel.CRITICAL if idx in [3, 7] else (CustomerRiskLevel.HIGH if idx in [5, 12] else CustomerRiskLevel.LOW)
                cust = Customer(
                    customer_id=f"CUST-{9900 + idx}",
                    name=c_name,
                    email=c_email,
                    phone=f"+9198765{10000 + idx}",
                    account_number=c_acct,
                    risk_level=risk,
                    customer_since=now_utc - timedelta(days=idx * 30)
                )
                db.add(cust)
                db.flush()
            customers.append(cust)

        db.commit()

        # 3. Seed 100 Transactions
        merchants = ["Amazon IN", "Reliance Digital", "Swiggy", "Zomato", "Flipkart", "MakeMyTrip", "Uber", "BookMyShow", "Tata CLiQ", "Croma"]
        rng = random.Random(42)
        for cust in customers:
            for t_idx in range(5):
                t_id = f"TXN-{cust.customer_id[-4:]}-{t_idx + 101}"
                txn = db.query(Transaction).filter(Transaction.transaction_id == t_id).first()
                if not txn:
                    amt = rng.choice([4999.0, 12000.0, 2500.0, 50000.0, 850.0, 15000.0, 3200.0])
                    t_status = TransactionStatus.DISPUTED if t_idx == 0 and cust.risk_level in [CustomerRiskLevel.HIGH, CustomerRiskLevel.CRITICAL] else TransactionStatus.SUCCESS
                    txn = Transaction(
                        transaction_id=t_id,
                        customer_id=cust.customer_id,
                        amount=amt,
                        transaction_type=TransactionType.DEBIT,
                        status=t_status,
                        merchant=rng.choice(merchants),
                        payment_method="CREDIT_CARD",
                        timestamp=now_utc - timedelta(days=t_idx * 2, hours=t_idx * 3)
                    )
                    db.add(txn)
                    db.flush()

        db.commit()

        # 4. Seed 30 Investigations
        investigation_samples = [
            ("FIN-2026-88412", "Double Debit Charge Dispute", "I was charged twice for transaction TXN-9901-101 at Amazon IN. Please refund ₹50,000.", InvestigationIssueType.DOUBLE_CHARGE, InvestigationPriority.HIGH, InvestigationStatus.PENDING, 50000.0),
            ("FIN-2026-11045", "Failed Swiggy Food Order Reversal", "Swiggy food order failed on UPI but amount ₹12,000 was debited.", InvestigationIssueType.FAILED_TRANSFER, InvestigationPriority.MEDIUM, InvestigationStatus.PENDING, 12000.0),
            ("FIN-2026-99102", "Unauthorized Card Transaction", "Stolen Visa card used at electronics store for ₹49,999 without 3DS challenge.", InvestigationIssueType.UNAUTHORIZED_TRANSACTION, InvestigationPriority.CRITICAL, InvestigationStatus.REQUIRES_HUMAN_APPROVAL, 49999.0),
            ("FIN-2026-33419", "Annual Service Fee Dispute", "Disputing annual maintenance fee debit of ₹1,500 under Priority tier waiver.", InvestigationIssueType.FEE_DISPUTE, InvestigationPriority.LOW, InvestigationStatus.AUTO_EXECUTED, 1500.0),
            ("FIN-2026-55210", "Cross-Border Account Takeover Alert", "Suspicious foreign merchant debit of ₹95,000 from unrecognized device.", InvestigationIssueType.ACCOUNT_TAKEOVER, InvestigationPriority.CRITICAL, InvestigationStatus.REQUIRES_HUMAN_APPROVAL, 95000.0),
            ("FIN-2026-44108", "Duplicate Flight Booking Charge", "MakeMyTrip charged twice for booking reference; ₹18,400 reversal requested.", InvestigationIssueType.DOUBLE_CHARGE, InvestigationPriority.HIGH, InvestigationStatus.AUTO_EXECUTED, 18400.0),
        ]

        investigations = []
        for i in range(1, 31):
            if i <= len(investigation_samples):
                tok_id, title, desc_text, issue_type, priority, status, amt = investigation_samples[i - 1]
            else:
                tok_id = f"FIN-2026-{70000 + i}"
                issue_type = rng.choice(list(InvestigationIssueType))
                priority = rng.choice(list(InvestigationPriority))
                status = rng.choice([InvestigationStatus.PENDING, InvestigationStatus.AUTO_EXECUTED, InvestigationStatus.REQUIRES_HUMAN_APPROVAL, InvestigationStatus.APPROVED])
                amt = float(rng.choice([2400.0, 4800.0, 8500.0, 14500.0, 22100.0, 34000.0, 48250.0, 62000.0]))
                title = f"{issue_type.value.replace('_', ' ').title()} Claim #{i}"
                desc_text = f"Customer dispute regarding {issue_type.value.lower().replace('_', ' ')} transaction of ₹{amt:,.0f}."

            inv = db.query(Investigation).filter(Investigation.token_id == tok_id).first()
            if not inv:
                cust_choice = customers[(i - 1) % len(customers)]
                conf = round(rng.uniform(0.89, 0.98), 2) if status != InvestigationStatus.PENDING else None
                inv = Investigation(
                    investigation_id=generate_uuid(),
                    token_id=tok_id,
                    customer_id=cust_choice.customer_id,
                    title=title,
                    description=desc_text,
                    dispute_amount=amt,
                    currency="INR",
                    issue_type=issue_type,
                    priority=priority,
                    status=status,
                    current_agent="AuditAgent" if status != InvestigationStatus.PENDING else "PENDING",
                    final_decision="FULL_REFUND" if status in [InvestigationStatus.AUTO_EXECUTED, InvestigationStatus.APPROVED, InvestigationStatus.REQUIRES_HUMAN_APPROVAL] else None,
                    decision_type="PROVISIONAL_CREDIT" if status != InvestigationStatus.PENDING else None,
                    confidence=conf,
                    created_by=employees[0].employee_id,
                    completed_at=now_utc if status != InvestigationStatus.PENDING else None
                )
                db.add(inv)
                db.flush()
            else:
                if not getattr(inv, "dispute_amount", 0.0):
                    inv.dispute_amount = amt
                if getattr(inv, "confidence", None) is None and inv.status != InvestigationStatus.PENDING:
                    inv.confidence = 0.93
            investigations.append(inv)

        db.commit()

        # 5. Seed Pending Approvals for REQUIRES_HUMAN_APPROVAL investigations
        requires_approval_invs = [inv for inv in investigations if inv.status == InvestigationStatus.REQUIRES_HUMAN_APPROVAL]
        for inv in requires_approval_invs[:10]:
            appr = db.query(Approval).filter(Approval.investigation_id == inv.investigation_id).first()
            if not appr:
                appr = Approval(
                    approval_id=generate_uuid(),
                    investigation_id=inv.investigation_id,
                    reviewed_by=employees[0].employee_id,
                    status=ApprovalStatus.PENDING,
                    reason=f"Amount ₹{float(inv.dispute_amount or 0):,.0f} exceeds ₹25,000 autonomous guardrail ceiling — Officer sign-off required.",
                    reviewed_at=now_utc
                )
                db.add(appr)
                db.flush()

        db.commit()

        # 6. Seed 5 Knowledge Documents + Real Policy Chunks + Vector Store
        sample_policy_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_policy.txt")
        base_policy_text = ""
        if os.path.exists(sample_policy_path):
            with open(sample_policy_path, "r", encoding="utf-8", errors="ignore") as f:
                base_policy_text = f.read().strip()

        kd_specs = [
            (
                "RBI Customer Protection Circular 2024",
                "rbi_dispute_sop.pdf",
                "REGULATORY",
                "RBI Master Direction Clause 9(c): Zero liability of a customer on unauthorized electronic banking transactions due to third-party breach when reported within 3 working days. Provisional credit reversal must be initiated within 10 working days without customer negligence."
            ),
            (
                "Enterprise Refund & Credit SOP",
                "refund_policy_sop.docx",
                "POLICY",
                base_policy_text or "Double Charge / Duplicate Debit SOP: Claims <= INR 25,000 with Zero-Trust PASS and >= 0.85 confidence qualify for autonomous execution. Claims > INR 25,000 require four-eyes Human Compliance Officer authorization."
            ),
            (
                "Fraud Risk Operations Handbook",
                "fraud_risk_handbook.pdf",
                "FRAUD_SOP",
                "Account Takeover and Card Skimming Protocol: Any transaction with fraud risk score >= 0.70 or prompt injection indicators must be blocked from automated disbursement, card locked, and escalated immediately to Fraud Operations."
            ),
            (
                "Core Banking Dispute Resolution Framework",
                "banking_dispute_framework.txt",
                "OPERATIONS",
                "UPI and Failed Digital Transfers SOP: Failed debit settlements where merchant acknowledgement is absent must undergo T+1 automated reversal verification against gateway logs and double-entry ledger reconciliation."
            ),
            (
                "Merchant Chargeback SOP",
                "chargeback_rules.pdf",
                "POLICY",
                "Card Network Chargeback Rules §3.1: Cross-border transactions lacking 3DS authentication challenge favor cardholder protection when prior fraud events are zero and device trust telemetry confirms roaming anomalies."
            ),
        ]

        vector_store = VectorStoreService()
        chunks_to_index = []
        metadatas_to_index = []

        for title, filename, cat, policy_body in kd_specs:
            doc = db.query(KnowledgeDocument).filter(KnowledgeDocument.filename == filename).first()
            if not doc:
                doc = KnowledgeDocument(
                    document_id=generate_uuid(),
                    title=title,
                    filename=filename,
                    category=cat,
                    file_path=os.path.join(os.getcwd(), "uploads", filename),
                    chunk_count=1,
                    embedding_status=EmbeddingStatus.COMPLETED,
                    uploaded_by=employees[0].employee_id
                )
                db.add(doc)
                db.flush()

            existing_chunk = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.document_id).first()
            if not existing_chunk:
                chunk_obj = DocumentChunk(
                    document_id=doc.document_id,
                    chunk_text=policy_body,
                    page_number=1
                )
                db.add(chunk_obj)
                db.flush()
                chunk_obj.embedding_id = f"emb-{chunk_obj.chunk_id}"
                doc.chunk_count = 1
                existing_chunk = chunk_obj

            chunks_to_index.append({"chunk_id": existing_chunk.chunk_id, "chunk_text": existing_chunk.chunk_text})
            metadatas_to_index.append({
                "document_id": doc.document_id,
                "chunk_id": existing_chunk.chunk_id,
                "title": doc.title,
                "filename": doc.filename,
                "category": doc.category,
                "page_number": existing_chunk.page_number or 1
            })

        db.commit()

        if vector_store.count_vectors() == 0 and chunks_to_index:
            vector_store.upsert_chunks(chunks=chunks_to_index, metadatas=metadatas_to_index)

        # 7. Seed Agent Execution Logs & Rich Artifacts idempotently for completed investigations
        agent_names = [
            "IntelligentCaseIntakeAgent", "EnterpriseContextRetrievalAgent", "DecisionIntelligenceAgent",
            "ZeroTrustDecisionValidationAgent", "PreFlightShadowSimulationAgent", "ZeroKnowledgePrivacyEngine",
            "PolicyGuardrailAgent", "ExecutionAgent", "AuditAgent"
        ]

        cust_by_id = {c.customer_id: c for c in customers}

        for inv in investigations:
            if inv.status == InvestigationStatus.PENDING:
                continue

            has_logs = db.query(AgentExecutionLog).filter(AgentExecutionLog.investigation_id == inv.investigation_id).first()
            if has_logs:
                continue

            cust = cust_by_id.get(inv.customer_id)
            cust_name = cust.name if cust else "Customer"
            acct = cust.account_number if cust else "ACC_881001"
            name_tok = f"[NAME_TOK_{hashlib.sha256(cust_name.lower().encode()).hexdigest()[:8]}]"
            acct_tok = f"[ACCOUNT_TOK_{hashlib.sha256(acct.lower().encode()).hexdigest()[:8]}]"
            amt = float(getattr(inv, "dispute_amount", 15000.0) or 15000.0)
            guard_status = "AUTO" if inv.status == InvestigationStatus.AUTO_EXECUTED else "HUMAN"

            artifact_templates = {
                "IntelligentCaseIntakeAgent": {
                    "intent": f"DISPUTE_{inv.issue_type.value}",
                    "priority": inv.priority.value,
                    "classification": inv.issue_type.value,
                    "summary": f"Classified {inv.token_id} as {inv.issue_type.value} ({inv.priority.value} priority)."
                },
                "EnterpriseContextRetrievalAgent": {
                    "customer_summary": {"customer_id": inv.customer_id, "name": cust_name, "account_number": acct, "risk_level": cust.risk_level.value if cust else "LOW"},
                    "rag_chunks": [
                        {"title": "RBI Customer Protection Circular 2024", "filename": "rbi_dispute_sop.pdf", "page": 1, "score": 0.92, "text": "Zero liability provisional reversal under Clause 9(c)."},
                        {"title": "Enterprise Refund & Credit SOP", "filename": "refund_policy_sop.docx", "page": 1, "score": 0.89, "text": "Auto-execution ceiling INR 25,000; manager sign-off required above threshold."}
                    ],
                    "evidence_completeness": 0.95
                },
                "DecisionIntelligenceAgent": {
                    "recommendation": inv.final_decision or "FULL_REFUND",
                    "confidence": float(getattr(inv, "confidence", 0.93) or 0.93),
                    "financial_reasoning": f"Evaluated {inv.title} (INR {amt:,.2f}) against RBI & internal refund SOPs.",
                    "suggested_action": inv.decision_type or "PROVISIONAL_CREDIT"
                },
                "ZeroTrustDecisionValidationAgent": {
                    "status": "PASS",
                    "evidence_validation_passed": True,
                    "prompt_injection_detected": False,
                    "contradiction_detected": False,
                    "security_findings": ["Zero trust validation passed with zero prompt injection markers."]
                },
                "PreFlightShadowSimulationAgent": {
                    "predicted_financial_impact": amt,
                    "fraud_risk_score": 0.08 if amt <= 25000 else 0.16,
                    "customer_retention_impact": "POSITIVE",
                    "operational_cost": 150.0,
                    "predictive_impact_summary": f"Simulated exposure INR {amt:,.2f} with positive retention impact."
                },
                "ZeroKnowledgePrivacyEngine": {
                    "token_mappings": {cust_name: name_tok, acct: acct_tok},
                    "sanitized_customer_name": name_tok,
                    "sanitized_account": acct_tok,
                    "sanitized_pan": "[PAN_TOK_9d4e3f21]",
                    "sanitized_phone": "[PHONE_TOK_7c11a084]",
                    "sanitized_email": "[EMAIL_TOK_3f92b109]",
                    "sanitized_complaint": inv.description.replace(cust_name, name_tok)
                },
                "PolicyGuardrailAgent": {
                    "status": guard_status,
                    "refund_policy_check": True,
                    "rbi_compliance_check": True,
                    "fraud_sop_check": True,
                    "internal_rules_check": True,
                    "violations": [] if guard_status == "AUTO" else [f"Dispute amount INR {amt:,.0f} exceeds INR 25,000 auto-approval limit."],
                    "reason": "Approved for autonomous execution." if guard_status == "AUTO" else "Flagged for human compliance officer sign-off."
                },
                "ExecutionAgent": {
                    "execution_type": "AUTO_EXECUTED" if guard_status == "AUTO" else "HUMAN_APPROVAL_REQUESTED",
                    "status": inv.status.value,
                    "execution_summary": f"Execution status: {inv.status.value} for {inv.token_id}."
                },
                "AuditAgent": {
                    "verified": True,
                    "audit_hash": hashlib.sha256(f"{inv.investigation_id}:{inv.token_id}:{amt}".encode("utf-8")).hexdigest(),
                    "compliance_summary": "9-agent pipeline verified against RBI & ISO-27001 controls."
                }
            }

            for step_idx, a_name in enumerate(agent_names, 1):
                exec_log = AgentExecutionLog(
                    execution_id=generate_uuid(),
                    investigation_id=inv.investigation_id,
                    agent_name=a_name,
                    status=AgentExecutionStatus.SUCCESS,
                    execution_time=round(rng.uniform(0.12, 0.45), 3),
                    confidence=float(getattr(inv, "confidence", 0.93) or 0.93),
                    model_used="DeterministicFinancialRulesEngine" if a_name in {"ZeroKnowledgePrivacyEngine", "PolicyGuardrailAgent"} else "nvidia/nemotron-3-ultra-550b-a55b",
                    started_at=inv.created_at + timedelta(seconds=step_idx),
                    completed_at=inv.created_at + timedelta(seconds=step_idx + 1)
                )
                db.add(exec_log)

                artifact = AgentArtifact(
                    artifact_id=generate_uuid(),
                    investigation_id=inv.investigation_id,
                    agent_name=a_name,
                    artifact_type=f"{a_name}_output",
                    artifact_json=json.dumps(artifact_templates[a_name])
                )
                db.add(artifact)

        db.commit()

        # 8. Seed Audit Logs idempotently
        for inv in investigations:
            audit = db.query(AuditLog).filter(AuditLog.investigation_id == inv.investigation_id).first()
            if not audit:
                raw_hash = f"{inv.investigation_id}:{inv.token_id}:{float(getattr(inv, 'dispute_amount', 0) or 0)}"
                audit_hash = hashlib.sha256(raw_hash.encode("utf-8")).hexdigest()
                audit = AuditLog(
                    audit_id=generate_uuid(),
                    investigation_id=inv.investigation_id,
                    audit_hash=audit_hash,
                    decision_type=inv.final_decision or "FULL_REFUND",
                    compliance_status=ComplianceStatus.PASSED if inv.status != InvestigationStatus.REQUIRES_HUMAN_APPROVAL else ComplianceStatus.FLAGGED_HUMAN_REVIEW,
                    remarks=f"Immutable audit trail verified for token {inv.token_id}."
                )
                db.add(audit)

        db.commit()
        logger.info("Successfully seeded complete enterprise demo database (Employees, Customers, Txns, Investigations, Approvals, Knowledge, Audits).")

    except Exception as e:
        logger.error(f"Error seeding database: {e}", exc_info=True)
        db.rollback()
        raise e
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
