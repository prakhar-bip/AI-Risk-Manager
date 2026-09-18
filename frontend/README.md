# Autonomous AI Risk Manager — Enterprise Frontend Console

A high-fidelity, responsive single-page enterprise operations dashboard built with pure HTML5, modern CSS3 design system, JavaScript (ES6+), and Chart.js.

## 🚀 Key Modules & Capabilities

### 1. Operations Control Dashboard (`/`)
- **Key Performance Indicators**: Real-time tracking of pending tokens, resolved cases, human approval queues, fraud alerts, average AI decision confidence, resolution SLA velocity, and active vector documents.
- **Interactive Visualizations**:
  - Daily Case Ingestion vs Resolution velocity (Bar Chart)
  - Fraud Categories & Risk Exposure Breakdown (Donut Chart)
  - Autonomous vs Human Decision Ownership Distribution (Stacked Bar Chart)
  - Dispute & Reversal Value Flow in ₹ Lakhs (Area Chart)
- **Live Activity Feed**: Stream of incoming disputes with instant drill-down and investigation triggers.

### 2. Incoming Investigation Queue (`/tokens`)
- Live SLA tracking, priority badges (Critical, High, Medium, Low), and one-click agent mesh activation triggers.

### 3. Multi-Agent AI Investigation Workspace (`/investigation`)
- **8-Agent Live Pipeline Visualizer**:
  1. Intelligent Case Intake & Entity Extraction
  2. Enterprise Context Retrieval (Hybrid RAG + pgvector/Chroma)
  3. Decision Intelligence (NVIDIA NIM Nemotron-3 550B & Groq failover)
  4. Zero-Trust Adversarial Decision Validation & Revision Loop
  5. Pre-Flight Shadow Simulation (Balance & Fraud exposure forecasting)
  6. Zero-Knowledge Privacy Vault (PII tokenization before inference)
  7. Policy Guardrails & Regulatory Ceiling Enforcement
  8. Execution & Cryptographic Audit Logging
- Interactive customer summary drawer, evidence attachment browser, and step-by-step agent execution timeline.

### 4. Human-In-The-Loop Governance (`/approvals`)
- Exception queue for cases exceeding automated risk thresholds (e.g., >₹25,000 or low AI confidence).
- Dual-action manager signoff modal with complete evidence audit packet.

### 5. Signed Investigation Records & Reports (`/reports`)
- Cryptographically stamped case records with SHA-256 integrity signatures, printable PDF format, and Zero-Knowledge PII redaction tables.

### 6. Vector Knowledge Base RAG (`/knowledge`)
- Upload and inspect enterprise policies, circulars, and SOPs with real-time chunking and embedding metrics.

### 7. Executive Analytics & Governance (`/analytics`)
- Strategic telemetry on AI accuracy, human override rates, model latency across NVIDIA NIM and Groq, and compliance alignment.

### 8. System Controls & Model Management (`/settings`)
- Provider routing toggle (NVIDIA NIM Primary vs Groq Fallback), risk thresholds, and temperature controls.

---

## 🛠️ How to Run Frontend

The frontend is served automatically by the FastAPI backend at `http://localhost:8000`.

Alternatively, serve statically:
```bash
# Using Python
python -m http.server 3000

# Using Node / npx
npx serve -l 3000 .
```
