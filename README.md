<div align="center">
  <h1>🛡️ Pharma-Guard (Medical RAG Platform)</h1>
  <p>An enterprise-grade, governance-first Retrieval-Augmented Generation (RAG) system engineered for the healthcare industry.</p>
</div>

## 📖 Overview
Pharma-Guard is a highly sophisticated Medical RAG application designed to provide strictly governed, accurate, and fully cited medical answers. It leverages a custom **Governance Gateway** that wraps memory and retrieval APIs with strict policy checks, Corrective RAG (CRAG), and Self-RAG pipelines using a hybrid local/cloud LLM architecture.

## ✨ Key Features
- **Governance Gateway:** The core entry point that ensures all LLM operations adhere to medical safety policies.
- **Corrective RAG (CRAG) & Self-RAG:** Implements multi-pass retrieval, grading retrieved chunks on relevance, and dynamically refining queries.
- **Strict Citation Validation:** All generated answers are rigorously checked to ensure they overlap with retrieved supporting evidence. Hallucinations are actively suppressed.
- **Hybrid LLM Architecture:** 
  - **Ollama (Local):** Handles privacy-sensitive embeddings (`qwen3-embedding:8b`) and routing (`llama3.1:8b`).
  - **Groq (Cloud):** Powers high-speed answer synthesis (`llama-3.3-70b-versatile`) with local Ollama fallback.
- **Adversarial Blocking & Policy Pre-checks:** Built-in safeguards against prompt injection or out-of-domain medical requests.
- **Comprehensive Audit Trail:** All queries, retrieved contexts, generation parameters, and citation scores are logged for medical compliance and risk metrics.
- **Semantic Caching:** Reduces latency and LLM costs by identifying semantically identical historical queries.

## 🏗️ Architecture

```mermaid
graph TD
    User([User / Patient]) --> Frontend[React Dashboard]
    Frontend --> GG[Governance Gateway]
    
    subgraph Policy & Routing
        GG --> PreCheck{Policy Pre-check}
        PreCheck -- Blocked --> AuditDB[(Audit Logs)]
        PreCheck -- Allowed --> Cache{Semantic Cache}
    end
    
    Cache -- Miss --> SelfRAG[Self-RAG Query Refinement]
    
    subgraph Retrieval Pipeline
        SelfRAG --> MemAPI[Memory / Retrieval API]
        MemAPI --> Embed[Local Ollama Embeddings]
        Embed --> VDB[(Vector Database)]
        VDB --> CRAG[CRAG Grading]
    end
    
    CRAG -- Low Confidence --> SelfRAG
    CRAG -- High Confidence --> Synthesis[Answer Synthesis]
    
    subgraph Generation & Validation
        Synthesis --> Groq[Groq Llama 3.3]
        Groq --> Citations[Citation Validator]
        Citations --> AuditDB
    end
    
    Citations --> User
```

## 🚀 Quick Start (Local Setup)

### Prerequisites
- Python 3.10+
- Node.js 18+
- [Ollama](https://ollama.ai/) installed locally
- Groq API Key (for synthesis)

### 1. Configure the Environment
Copy the example environment file and update the variables:
```bash
cp .env.example .env
```
Ensure you have the following set in `.env`:
```env
GROQ_API_KEY=your_groq_api_key
GW_GROQ_ENABLED=true
GW_OLLAMA_BASE_URL=http://127.0.0.1:11434
```

### 2. Pull Required Local Models
Ollama is used for embeddings and intelligent routing:
```bash
ollama pull qwen3-embedding:8b
ollama pull llama3.1:8b
ollama pull qwen3.5:9b
```

### 3. Start the Governance Gateway
Install the shared Ollama client and the gateway:
```bash
pip install -e shared/ollama_client
pip install -e services/governance-gateway

# Run the gateway (includes automatic preflight checks)
./scripts/run_gateway.sh
```

### 4. Start the Frontend
In a new terminal:
```bash
cd frontend
npm install
npm run dev
```

## 🧪 Evaluation & Testing
The system includes comprehensive automated testing and adversarial evaluation pipelines to ensure the RAG continues to meet medical safety standards:
```bash
# Run End-to-End tests
python scripts/run_e2e_tests.py

# Run adversarial intent evaluation
python services/governance-gateway/scripts/eval_adversarial.py
```

## 🛡️ License
This project is currently Private and Proprietary.
