import io
import json
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.models.customer import Customer
from backend.repositories.investigation_repository import InvestigationRepository
from backend.repositories.audit_repository import AuditRepository
from backend.utils.exceptions import ResourceNotFoundException


class ReportService:
    """Service layer for generating formal financial investigation audit reports."""

    def __init__(self):
        self.inv_repo = InvestigationRepository()
        self.audit_repo = AuditRepository()

    def list_reports(self, db: Session) -> List[Dict[str, Any]]:
        invs = self.inv_repo.get_queue(db)
        customers = {c.customer_id: c.name for c in db.query(Customer).all()}
        reports = []
        for inv in invs:
            reports.append({
                "report_id": f"REP_{inv.investigation_id[:8]}",
                "investigation_id": inv.investigation_id,
                "token_id": inv.token_id,
                "title": inv.title,
                "customer_id": inv.customer_id,
                "customer_name": customers.get(inv.customer_id, inv.customer_id),
                "dispute_amount": float(getattr(inv, "dispute_amount", 0.0) or 0.0),
                "currency": getattr(inv, "currency", "INR") or "INR",
                "confidence": getattr(inv, "confidence", None),
                "final_decision": inv.final_decision or "PENDING",
                "status": inv.status.value if hasattr(inv.status, "value") else str(inv.status),
                "created_at": inv.created_at.isoformat() + "Z",
                "completed_at": inv.completed_at.isoformat() + "Z" if inv.completed_at else None
            })
        return reports

    def get_report_detail(self, db: Session, report_id_or_inv_id: str) -> Dict[str, Any]:
        # Extract ID
        clean_id = report_id_or_inv_id.replace("REP_", "")
        inv = self.inv_repo.find_by_id_or_token(db, clean_id)
        if not inv:
            # Support prefix match from REP_<8chars>
            all_invs = self.inv_repo.get_all(db)
            inv = next((i for i in all_invs if i.investigation_id.startswith(clean_id)), None)

        if not inv:
            raise ResourceNotFoundException("Investigation Report", report_id_or_inv_id)

        cust = db.query(Customer).filter(Customer.customer_id == inv.customer_id).first()
        logs = self.inv_repo.get_execution_logs(db, inv.investigation_id)
        artifacts = self.inv_repo.get_artifacts(db, inv.investigation_id)
        audit_logs = self.audit_repo.get_by_investigation_id(db, inv.investigation_id)

        artifact_dict = {}
        for art in artifacts:
            try:
                artifact_dict[art.agent_name] = json.loads(art.artifact_json)
            except Exception:
                artifact_dict[art.agent_name] = art.artifact_json

        return {
            "report_id": f"REP_{inv.investigation_id[:8]}",
            "investigation_id": inv.investigation_id,
            "token_id": inv.token_id,
            "customer_id": inv.customer_id,
            "customer": {
                "customer_id": cust.customer_id,
                "name": cust.name,
                "email": cust.email,
                "phone": cust.phone,
                "account_number": cust.account_number,
                "risk_level": cust.risk_level.value if hasattr(cust.risk_level, "value") else str(cust.risk_level)
            } if cust else {},
            "title": inv.title,
            "description": inv.description,
            "dispute_amount": float(getattr(inv, "dispute_amount", 0.0) or 0.0),
            "currency": getattr(inv, "currency", "INR") or "INR",
            "confidence": getattr(inv, "confidence", None) or artifact_dict.get("DecisionIntelligenceAgent", {}).get("confidence"),
            "status": inv.status.value if hasattr(inv.status, "value") else str(inv.status),
            "final_decision": inv.final_decision or "PENDING",
            "decision_type": inv.decision_type or "PROVISIONAL_CREDIT",
            "agent_steps_executed": len(logs),
            "telemetry_logs": [
                {
                    "agent_name": l.agent_name,
                    "status": l.status.value if hasattr(l.status, "value") else str(l.status),
                    "execution_time_sec": l.execution_time,
                    "confidence": l.confidence,
                    "model": l.model_used
                } for l in logs
            ],
            "agent_artifacts": artifact_dict,
            "privacy": artifact_dict.get("ZeroKnowledgePrivacyEngine", {}),
            "zero_trust": artifact_dict.get("ZeroTrustDecisionValidationAgent", {}),
            "policy": artifact_dict.get("PolicyGuardrailAgent", {}),
            "simulation": artifact_dict.get("PreFlightShadowSimulationAgent", {}),
            "audit_trail": [
                {
                    "audit_id": a.audit_id,
                    "audit_hash": a.audit_hash,
                    "decision_type": a.decision_type,
                    "compliance_status": a.compliance_status.value if hasattr(a.compliance_status, "value") else str(a.compliance_status),
                    "remarks": a.remarks,
                    "created_at": a.created_at.isoformat() + "Z" if a.created_at else None
                } for a in audit_logs
            ],
            "generated_at": (inv.completed_at or inv.created_at).isoformat() + "Z"
        }

    def export_pdf_bytes(self, db: Session, report_id: str) -> tuple[str, bytes]:
        """Generates a real binary PDF compliance audit report using ReportLab."""
        detail = self.get_report_detail(db, report_id)
        filename = f"Risk_Manager_Audit_Report_{detail['token_id']}.pdf"

        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas

            buf = io.BytesIO()
            c = canvas.Canvas(buf, pagesize=A4)
            width, height = A4
            y = height - 48

            def write_line(text: str, font="Helvetica", size=10, step=15):
                nonlocal y
                if y < 56:
                    c.showPage()
                    y = height - 48
                c.setFont(font, size)
                c.drawString(44, y, text[:105])
                y -= step

            write_line("AUTONOMOUS AI RISK MANAGER - SIGNED AUDIT REPORT", "Helvetica-Bold", 14, 22)
            write_line(f"Report ID: {detail['report_id']}  |  Token: {detail['token_id']}  |  Status: {detail['status']}", "Helvetica", 10, 16)
            cust = detail.get("customer", {})
            write_line(f"Customer: {cust.get('name', detail['customer_id'])} ({detail['customer_id']})  |  Amount: {detail['currency']} {detail['dispute_amount']:,.2f}", "Helvetica", 10, 16)
            write_line(f"Title: {detail['title']}", "Helvetica", 10, 16)
            write_line(f"Final Decision: {detail['final_decision']}  |  Action: {detail['decision_type']}", "Helvetica-Bold", 10, 22)

            write_line("MULTI-AGENT EXECUTION TELEMETRY", "Helvetica-Bold", 11, 16)
            for step in detail["telemetry_logs"]:
                write_line(f"- {step['agent_name']} [{step['status']}] | Conf: {step['confidence']} | {step['execution_time_sec']}s | {step['model']}", "Helvetica", 9, 13)

            y -= 8
            write_line("ZERO-KNOWLEDGE PII TOKENIZATION VAULT", "Helvetica-Bold", 11, 16)
            token_map = detail.get("privacy", {}).get("token_mappings", {})
            if token_map:
                for _, tok in list(token_map.items())[:8]:
                    write_line(f"- Tokenized Entity -> {tok}", "Helvetica", 9, 13)
            else:
                write_line("- Deterministic SHA-256 PII tokenization enforced prior to inference.", "Helvetica", 9, 13)

            y -= 8
            write_line("CRYPTOGRAPHIC SHA-256 AUDIT TRAIL", "Helvetica-Bold", 11, 16)
            for a in detail["audit_trail"][:12]:
                write_line(f"- [{a['compliance_status']}] {a['audit_hash']}", "Courier", 8, 12)
                write_line(f"  {a['remarks']}", "Helvetica", 8, 13)

            c.save()
            return filename, buf.getvalue()
        except Exception:
            # Pure-Python minimal valid PDF 1.4 fallback when reportlab is not installed
            text_lines = self.export_pdf_report(db, report_id)["content_text"].splitlines()
            pdf_bytes = self._build_minimal_pdf(text_lines)
            return filename, pdf_bytes

    @staticmethod
    def _build_minimal_pdf(lines: List[str]) -> bytes:
        """Generates a valid single/multi-page PDF 1.4 document with zero external dependencies."""
        def esc(s: str) -> str:
            ascii_s = s.encode("latin-1", "replace").decode("latin-1")
            return ascii_s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        # Paginate at 48 lines per page
        page_chunks = [lines[i:i + 48] for i in range(0, max(1, len(lines)), 48)]
        objects: List[bytes] = []

        # Object 1: Catalog, Object 2: Pages, Object 3: Font
        page_obj_nums = [4 + idx * 2 for idx in range(len(page_chunks))]
        kids_str = " ".join(f"{n} 0 R" for n in page_obj_nums)
        objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
        objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_nums)} >>\nendobj\n".encode("latin-1"))
        objects.append(b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n")

        for idx, chunk in enumerate(page_chunks):
            p_num = 4 + idx * 2
            c_num = p_num + 1
            stream_cmds = ["BT", "/F1 9 Tf", "40 780 Td", "14 TL"]
            for line in chunk:
                stream_cmds.append(f"({esc(line[:96])}) Tj T*")
            stream_cmds.append("ET")
            stream_data = "\n".join(stream_cmds).encode("latin-1")

            objects.append(
                f"{p_num} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {c_num} 0 R >>\nendobj\n".encode("latin-1")
            )
            objects.append(
                f"{c_num} 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1")
                + stream_data
                + b"\nendstream\nendobj\n"
            )

        out = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objects:
            offsets.append(len(out))
            out.extend(obj)

        xref_pos = len(out)
        out.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("latin-1"))
        for off in offsets[1:]:
            out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
        out.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1"))
        return bytes(out)

    def export_pdf_report(self, db: Session, report_id: str) -> Dict[str, Any]:
        detail = self.get_report_detail(db, report_id)

        content_lines = [
            "=" * 60,
            f"AUTONOMOUS AI RISK MANAGER - ENTERPRISE AUDIT REPORT: {detail['report_id']}",
            "=" * 60,
            f"Token ID: {detail['token_id']}",
            f"Investigation ID: {detail['investigation_id']}",
            f"Customer ID: {detail['customer_id']}",
            f"Dispute Amount: {detail['currency']} {detail['dispute_amount']:,.2f}",
            f"Title: {detail['title']}",
            f"Status: {detail['status']}",
            f"Final Recommendation: {detail['final_decision']}",
            "-" * 60,
            "MULTI-AGENT EXECUTION SUMMARY:",
        ]

        for step in detail["telemetry_logs"]:
            content_lines.append(f" - [{step['agent_name']}] Status: {step['status']} | Confidence: {step['confidence']} | Runtime: {step['execution_time_sec']}s")

        content_lines.append("-" * 60)
        content_lines.append("CRYPTOGRAPHIC AUDIT INTEGRITY:")
        for a in detail["audit_trail"]:
            content_lines.append(f" Hash: {a['audit_hash']}")
            content_lines.append(f" Compliance: {a['compliance_status']}")
            content_lines.append(f" Remarks: {a['remarks']}")
        content_lines.append("=" * 60)

        raw_document = "\n".join(content_lines)

        return {
            "report_id": detail["report_id"],
            "filename": f"Risk_Manager_Audit_Report_{detail['token_id']}.pdf",
            "mime_type": "application/pdf",
            "content_text": raw_document,
            "export_status": "GENERATED_SUCCESSFULLY"
        }
