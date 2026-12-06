# Autonomous AI Risk Manager

[![Python 3.12](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111.0-009688.svg)](https://fastapi.tiangolo.com)
[![NVIDIA NIM](https://img.shields.io/badge/NVIDIA%20NIM-Nemotron--3--550B-76B900.svg)](https://build.nvidia.com)
[![Groq](https://img.shields.io/badge/Groq-GPT--OSS--120B-f55036.svg)](https://groq.com)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-orange.svg)](https://www.trychroma.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Enterprise-Grade Multi-Agent AI Platform for Autonomous Financial Risk Assessment, Dispute Investigations, and Regulatory Compliance**

**Author:** [Prakhar Batwal](https://github.com/prakhar-bip) · [prakharbatwal418@gmail.com](mailto:prakharbatwal418@gmail.com)  
**Repository:** [https://github.com/prakhar-bip/AI-Risk-Manager](https://github.com/prakhar-bip/AI-Risk-Manager)  
**Interactive API Docs:** `http://localhost:8000/docs`

---

## 📌 Executive Summary

Modern financial institutions process hundreds of thousands of customer dispute and fraud claims every week—ranging from duplicate debits and merchant discrepancies to complex unauthorized account takeovers. Traditional automated systems typically rely on single-prompt LLM wrappers that are susceptible to hallucinations, prompt injections, and catastrophic regulatory non-compliance.

**Autonomous AI Risk Manager** solves this fundamental reliability challenge by replacing naive single-model architectures with an **adversarial, multi-agent pipeline** paired with an enterprise **Multi-LLM Gateway (NVIDIA NIM primary + Groq fallback)**. Every financial decision is validated by an independent Zero-Trust Agent, simulated in a pre-flight shadow ledger, and filtered through a Zero-Knowledge PII vault before any ledger action is authorized.

---

## 🏛️ System Architecture

```
                                  ┌───────────────────────────────┐
                                  │      Customer Dispute /       │
                                  │       Complaint Inflow        │
                                  └───────────────┬───────────────┘
                                                  │
                                                  ▼
                                 ┌─────────────────────────────────┐
                                 │   Agent 1: Intelligent Intake   │
                                 │  (Intent, Entity Extractor, SLA)│
                                 └────────────────┬────────────────┘
                                                  │
                                                  ▼
                                 ┌─────────────────────────────────┐
                                 │ Agent 2: Enterprise Context RAG │
                                 │ (ChromaDB + Customer History)   │
                                 └────────────────┬────────────────┘
                                                  │
                                                  ▼
        ┌───────────────────────────────────────────────────────────────────────────────┐
        │  Multi-LLM Gateway: NVIDIA NIM (550B) ──► Failover ──► Groq Cloud (120B)     │
        └─────────────────────────────────────────┬─────────────────────────────────────┘
                                                  │
                                                  ▼
                                 ┌─────────────────────────────────┐
                                 │  Agent 3: Decision Intelligence │
                                 │ (Financial Reasoning & Actions) │
                                 └────────────────┬────────────────┘
                                                  │
                                                  ▼
                      ┌────────────────────────────────────────────────────────┐
                      │      Agent 4: Zero-Trust Decision Validation           │
                      │       (Adversarial Inconsistency & Injection Check)   │
                      └───────────────────────────┬────────────────────────────┘
                                                  │
                                 ┌────────────────┴────────────────┐
                           PASS  │                                 │ REVISE (Max 1 Revision)
                                 ▼                                 ▼
                     ┌───────────────────────┐         ┌──────────────────────────────┐
                     │ Agent 5: Shadow Sim   │         │ Feedback dispatched back to  │
                     │ (Balance/Fraud Delta) │         │ Agent 3 with critique context│
                     └───────────┬───────────┘         └──────────────────────────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │ Agent 6: Privacy Vault│
                     │ (Deterministic Token) │
                     └───────────┬───────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │ Agent 7: Policy Guard │
                     │ (RBI Ceiling & Rules) │
                     └───────────┬───────────┘
                                 │
                      ┌──────────┴──────────┐
                 AUTO │                     │ HUMAN
                      ▼                     ▼
          ┌──────────────────────┐  ┌───────────────────────┐
          │ Agent 8: Execution   │  │ Human Approval Queue  │
          │ (Automated Ledger)   │  │ (Officer Sign-Off)    │
          └──────────┬───────────┘  └──────────┬────────────┘
                     │                         │
                     └───────────┬─────────────┘
                                 │
                                 ▼
                     ┌───────────────────────┐
                     │ Agent 9: Audit Agent  │
                     │ (SHA-256 Master Trail)│
                     └───────────────────────┘
```

---

## 💎 Key Engineering Innovations

### 1. Resilient Multi-LLM Orchestration Layer
Financial infrastructure requires five-nines (99.999%) operational reliability. This platform features a high-throughput, multi-tier LLM gateway with automatic failover and latency tracking:
- **Tier 1 (Primary)**: **NVIDIA NIM API** powering `nvidia/nemotron-3-ultra-550b-a55b` for state-of-the-art complex reasoning.
- **Tier 2 (Secondary Fallback)**: **Groq High-Speed API** running `openai/gpt-oss-120b` for ultra-low latency failover (<1 second response time).
- **Tier 3 (Offline Resilience)**: Deterministic Financial Decision Rules Engine guaranteeing uninterrupted operational continuity even during global upstream outages.

### 2. Zero-Trust Adversarial Decision Validation
Unlike standard workflows that unquestioningly trust LLM outputs, our Zero-Trust Agent acts as an internal adversary:
- Validates that every claim matches ledger evidence.
- Flags prompt injections, hallucinations, and unverified assumptions.
- If inconsistencies are detected, the system triggers a **single-iteration revision circuit** sending targeted critiques back to the Decision Agent before proceeding.

### 3. Pre-Flight Shadow Simulation
Simulates the downstream financial and operational consequences of an approval before committing funds:
- Calculates projected merchant clawbacks and ledger balance deltas.
- Evaluates customer retention impact vs. net fraud exposure.

### 4. Zero-Knowledge Privacy Vault
Customer Personally Identifiable Information (PII) and Payment Card Industry (PCI) data (Card numbers, CVV, PAN, Account numbers, contact details) are tokenized into deterministic one-way tokens (`[PAN_TOK_XXXX]`) before reasoning context reaches any external inference nodes.

### 5. Cryptographic SHA-256 Audit Trail
Every agent execution step generates a verifiable SHA-256 digest linked to prior states, producing an immutable, non-repudiable audit log ready for regulatory inspection (RBI, OCC, Basel III).

---

## 🛠️ Technology Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend Framework** | FastAPI (Async REST API + Static SPA Host), Python 3.12+, Uvicorn |
| **Multi-LLM Engine** | NVIDIA NIM API (`nemotron-3-ultra-550b`), Groq Cloud (`gpt-oss-120b`), Deterministic Rule Engine |
| **Data & ORM** | SQLAlchemy 2.0, SQLite (WAL mode) / PostgreSQL (`psycopg2-binary`), Pydantic v2 |
| **RAG & Vector Search** | Hybrid Vector Store (ChromaDB / Persistent Cosine Index), 384d Embeddings (SentenceTransformers / SemanticHash), `pypdf`, `python-docx` |
| **Security & Compliance** | JWT (HS256), `bcrypt`, Zero-Knowledge PII Tokenization, SHA-256 Audit Chain, ReportLab PDF Export |
| **Frontend Platform** | Single-Page Application (HTML5, CSS3 Dark Design System, Vanilla ES6+ JS, Chart.js) |
| **DevOps & Free-Tier Cloud** | Docker, Docker Compose, Render (`render.yaml`), Hugging Face Spaces, GitHub Actions CI |

---

## 🚀 Quickstart Guide

### 1. Clone the Repository
```bash
git clone https://github.com/prakhar-bip/AI-Risk-Manager.git
cd AI-Risk-Manager
```

### 2. Setup Virtual Environment
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
Create a `.env` file from `.env.example`:
```bash
cp .env.example .env
```
Update your NVIDIA NIM and Groq API keys:
```ini
NVIDIA_API_KEY="nvapi-your-key-here"
GROQ_API_KEY="gsk_your-key-here"
PRIMARY_LLM_PROVIDER="nvidia"
```

### 5. Initialize & Seed Database
```bash
python create_db.py
python seed_demo.py
```

### 6. Verify System Health
```bash
python health_check.py
```

### 7. Launch the Application
```bash
python startup.py
# Or directly via uvicorn:
uvicorn backend.app:app --host 0.0.0.0 --port 8000 --reload
```
- **Operations Console (UI):** [http://localhost:8000](http://localhost:8000)
- **Interactive API Swagger:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Default Demo Credentials:** `prakhar@riskmanager.ai` / `Password123!`

---

## ☁️ Free-Tier Live Deployment

Deploy this application live at zero cost on **Render**, **Hugging Face Spaces (16 GB RAM)**, or **Koyeb** — see the complete step-by-step guide in [DEPLOYMENT.md](DEPLOYMENT.md).

- **1-Click Render Blueprint**: Uses [`render.yaml`](render.yaml) with lean [`requirements.txt`](requirements.txt) (~75 MB footprint, <120 MB RAM) and auto-seeded startup.
- **Native Vercel Serverless ASGI**: Includes [`api/index.py`](api/index.py) and [`vercel.json`](vercel.json) with automatic `/tmp` storage & synchronous pipeline execution when deployed on Vercel.
- **Persistent Cloud DB (Optional)**: Plug in a free PostgreSQL URI from **Neon** or **Supabase** via `DATABASE_URL`.
- **Zero-Key Demo Mode**: Runs 100% end-to-end immediately via the Tier-3 Deterministic Engine even before adding free **Groq** (`GROQ_API_KEY`) or **NVIDIA NIM** (`NVIDIA_API_KEY`) credentials.

---

## 🐳 Docker Deployment

Run the complete platform inside containers:
```bash
# Build and run with Docker Compose
docker-compose up --build -d

# Check service logs
docker-compose logs -f
```

---

## 🧪 Automated Testing

The project includes unit and integration tests covering the Multi-LLM gateway, 9-agent workflows, and REST endpoints:

```bash
# Run test suite
python -m pytest -p no:logfire backend/tests/ -v
```

---

## 📋 API Capabilities

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/login` | Authenticate employee and issue JWT bearer token |
| `GET` | `/api/v1/investigations` | Retrieve queue of financial dispute tokens |
| `POST` | `/api/v1/investigations` | Raise a new dispute investigation token (with optional auto-run) |
| `POST` | `/api/v1/investigations/start` | Trigger autonomous 9-agent mesh pipeline execution |
| `GET` | `/api/v1/investigations/{id}` | Inspect live investigation state, agent logs, and artifacts |
| `GET` | `/api/v1/dashboard` | Real-time operational metrics and workload statistics |
| `GET` | `/api/v1/approvals` | Fetch cases awaiting human compliance officer review |
| `POST` | `/api/v1/approvals/{id}/approve` | Approve dispute disbursement with manager sign-off |
| `POST` | `/api/v1/approvals/{id}/reject` | Reject dispute claim and record compliance reason |
| `POST` | `/api/v1/knowledge/upload` | Ingest enterprise policy PDF/DOCX/TXT into vector store |
| `GET` | `/api/v1/knowledge/search` | Semantic cosine similarity search over policy corpus |
| `GET` | `/api/v1/reports/{id}/export` | Export compliance audit report (JSON or binary PDF download) |
| `GET/PUT` | `/api/v1/settings` | Inspect and update multi-LLM provider routing & thresholds |
| `GET` | `/health` | Live system readiness and health status |

---

## 💼 Resume Highlights (For Software / AI Engineering Roles)

- **Multi-Agent Orchestration**: Engineered a 9-agent distributed financial dispute resolution platform processing customer claims with intent classification, RAG-augmented policy retrieval, and automated ledger actions.
- **Multi-LLM Failover Gateway**: Architected high-availability LLM orchestration integrating NVIDIA NIM (`nemotron-3-ultra-550b`) as primary reasoning tier with automated sub-second failover to Groq (`openai/gpt-oss-120b`) and deterministic offline fallbacks.
- **Zero-Trust AI Guardrails**: Implemented an adversarial validation loop that detects prompt injection and logical contradictions, enforcing an autonomous critique and revision cycle before ledger execution.
- **Data Privacy & Compliance**: Built a Zero-Knowledge PII Tokenization Vault ensuring customer identity, card, and bank account numbers are redacted prior to model inference, maintaining strict compliance with banking standards.
- **Production Full-Stack Architecture**: Built with FastAPI, SQLAlchemy 2.0 (SQLite WAL / PostgreSQL), Pydantic v2, hybrid RAG vector indexing, ReportLab PDF export, Vanilla ES6+ SPA + Chart.js, Docker containerization, Render Blueprint deployment, and automated pytest + GitHub Actions CI.

---

## 📜 License

This project is licensed under the [MIT License](LICENSE).
