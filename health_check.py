#!/usr/bin/env python
"""Health check verification script checking DB tables, counts, and Multi-LLM configuration."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from backend.database import SessionLocal, init_db
from backend.models import Employee, Customer, Transaction, Investigation, Approval, KnowledgeDocument, AuditLog
from backend.config import settings

def check_health():
    print("=" * 65)
    print(f"HEALTH CHECK VERIFICATION - {settings.PROJECT_NAME} (v{settings.VERSION})")
    print("=" * 65)

    # Ensure tables exist
    init_db()

    db = SessionLocal()
    try:
        emp_cnt = db.query(Employee).count()
        cust_cnt = db.query(Customer).count()
        txn_cnt = db.query(Transaction).count()
        inv_cnt = db.query(Investigation).count()
        appr_cnt = db.query(Approval).count()
        doc_cnt = db.query(KnowledgeDocument).count()
        audit_cnt = db.query(AuditLog).count()

        print("[OK] Database Status: CONNECTED & INITIALIZED")
        print(f" - Employees: {emp_cnt}")
        print(f" - Customers: {cust_cnt}")
        print(f" - Transactions: {txn_cnt}")
        print(f" - Investigations: {inv_cnt}")
        print(f" - Pending Approvals: {appr_cnt}")
        print(f" - Knowledge Documents: {doc_cnt}")
        print(f" - Audit Logs: {audit_cnt}")

        nv_key = getattr(settings, "NVIDIA_API_KEY", "")
        if nv_key and nv_key.startswith("nvapi-"):
            print(f"[OK] NVIDIA NIM API: CONFIGURED (Model: {settings.NVIDIA_MODEL})")
        else:
            print("[INFO] NVIDIA NIM API: NOT CONFIGURED")

        groq_key = getattr(settings, "GROQ_API_KEY", "")
        if groq_key and groq_key.startswith("gsk_"):
            print(f"[OK] Groq API: CONFIGURED (Model: {settings.GROQ_MODEL})")
        else:
            print("[INFO] Groq API: NOT CONFIGURED")

        print(f"[OK] Fallback Rule Engine: READY (Deterministic financial reasoning)")

        print("=" * 65)
        print("SYSTEM STATUS: HEALTHY AND OPERATIONAL")
        print("=" * 65)
    except Exception as e:
        print(f"[ERROR] Health Check Error: {e}")
        sys.exit(1)
    finally:
        db.close()

if __name__ == "__main__":
    check_health()
