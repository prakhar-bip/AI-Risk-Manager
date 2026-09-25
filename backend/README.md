# Autonomous AI Risk Manager — Enterprise Backend Architecture

A production-grade, asynchronous multi-agent backend built for automated financial dispute intake, multi-tier LLM reasoning, adversarial Zero-Trust validation, pre-flight financial shadow simulation, policy guardrail enforcement, and immutable cryptographic audit logging.

Developed by **Prakhar Batwal** ([prakhar-bip](https://github.com/prakhar-bip)).

---

## 🏗️ Technical Stack

- **Framework**: FastAPI (Python 3.12+, Async)
- **Multi-LLM Gateway**:
  - **Tier 1 (Primary)**: NVIDIA NIM API (`nvidia/nemotron-3-ultra-550b-a55b`)
  - **Tier 2 (Fallback)**: Groq High-Throughput Cloud (`openai/gpt-oss-120b` / `llama-3.3-70b-versatile`)
  - **Tier 3 (Offline)**: Deterministic Financial Decision Rules Engine
- **Database & ORM**: SQLAlchemy 2.0 (SQLite / MySQL), aiosqlite
- **Data Validation & Typing**: Pydantic v2 (ConfigDict, strict typing)
- **Authentication & Security**: JWT (HS256) with Role-Based Access Control (RBAC)
- **RAG & Vector Search**: ChromaDB, SentenceTransformers (`all-MiniLM-L6-v2`)
- **Document Ingestion**: `pypdf`, `python-docx`, Markdown and plain text chunking
- **Audit & Compliance**: Cryptographic SHA-256 hash chains per execution step

---

## 🤖 9-Agent Autonomous Investigation Pipeline

```
[Raw Customer Dispute]
         │
         ▼
1. Intelligent Case Intake Agent (Intent, Entity Extraction, Priority)
         │
         ▼
2. Enterprise Context Retrieval Agent (Hybrid RAG + Historical Ledger)
         │
         ▼
3. Decision Intelligence Agent (NVIDIA NIM 550B Reasoning)
         │
         ▼
4. Zero Trust Validation Agent (Adversarial Check: PASS / REVISE)
    ├─► If REVISE: Feed structured critique back to Agent 3 (Single Revision Limit)
    └─► If PASS: Continue
         │
         ▼
5. Pre-Flight Shadow Simulation Agent (Balance Impact, Fraud Delta)
         │
         ▼
6. Zero Knowledge Privacy Engine (Deterministic PII Tokenization Vault)
         │
         ▼
7. Policy Guardrail Agent (RBI Compliance, ₹25k Ceiling Check)
         │
         ▼
8. Execution Agent (AUTO_EXECUTED vs REQUIRES_HUMAN_APPROVAL)
         │
         ▼
9. Cryptographic Audit Agent (SHA-256 Trail, Immutable Ledger Record)
```

---

## ⚙️ Environment Configuration

Copy `.env.example` to `.env` and configure your credentials:

```bash
cp .env.example .env
```

```ini
# Multi-LLM Engine
NVIDIA_API_KEY="nvapi-your-key"
NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1"
NVIDIA_MODEL="nvidia/nemotron-3-ultra-550b-a55b"

GROQ_API_KEY="gsk_your-key"
GROQ_BASE_URL="https://api.groq.com/openai/v1"
GROQ_MODEL="openai/gpt-oss-120b"

PRIMARY_LLM_PROVIDER="nvidia"
LLM_TIMEOUT_SECONDS=15
```

---

## 🧪 Testing & Verification

Run the automated test suite:
```bash
python -m pytest -p no:logfire backend/tests/
```

Run the system health check:
```bash
python health_check.py
```
