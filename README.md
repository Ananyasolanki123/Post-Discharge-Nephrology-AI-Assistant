Here’s a detailed **README** tailored for your Post-Discharge Nephrology AI Assistant project, including setup instructions, architecture, usage, and testing guidance:

---

# 🩺 Post-Discharge Nephrology AI Assistant

This is a **clinical AI assistant** designed to support patients after hospital discharge, specifically for **nephrology patients** (e.g., Diabetic Nephropathy). The assistant provides **educational guidance**, monitors discharge instructions, interprets structured nephrology data, and cites sources automatically.

> ⚠️ **Disclaimer:** This AI is for **educational purposes only**. Always consult licensed healthcare professionals for medical advice.

---

## Table of Contents

1. [Features](#features)
2. [Architecture](#architecture)
3. [Setup & Installation](#setup--installation)
4. [Usage](#usage)
5. [Testing](#testing)
6. [Project Structure](#project-structure)
7. [Tools & Dependencies](#tools--dependencies)
8. [Citation Support](#citation-support)

---

## Features

* Parses **post-discharge reports** from a patient database.
* Handles **medical queries** and routes them intelligently to:

  * Structured nephrology facts (`facts_tool`)
  * Document retrieval (`refrag_tool` via FAISS vector store)
  * Web search (`web_tool`)
* **Automatically synthesizes answers** with source citations.
* Supports **dynamic prompts** for the AI model (GPT-5 Clinical AI).
* Logs interactions for traceability (`chat_logger`).
* **Emergency alerts** for red-flag symptoms (e.g., leg swelling, shortness of breath).

---

## Architecture

```
User Query (via frontend)
         │
         ▼
Receptionist Agent
  ├─ Checks patient identity
  ├─ Routes query to:
  │    ├─ End (non-medical)
  │    └─ Clinical (medical)
         │
         ▼
Clinical Tool Router
  ├─ Determines tool to use (refrag / facts / web)
         │
         ▼
Clinical Tool Executor
  ├─ Queries selected tool
  ├─ Returns content + source
         │
         ▼
Clinical Agent Synthesis
  ├─ Sends prompt + context to LLM
  ├─ Generates AI response
  ├─ Appends citations automatically
         │
         ▼
Response to User
```

---

## Setup & Installation

1. **Clone the repository**

```bash
git clone https://github.com/your-org/nephro-ai-assistant.git
cd nephro-ai-assistant
```

2. **Create and activate a virtual environment**

```bash
python -m venv venv
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
```

3. **Install dependencies**

```bash
pip install -r requirements.txt
```

4. **Set environment variables**

Create a `.env` file in the project root:

```
GEMINI_API_KEY=<your_google_gemini_api_key>
```

5. **Prepare data**

* `patients.db` → SQLite database containing patient discharge reports.
* `nephrology_facts.jsonl` → structured nephrology facts with source pages.
* `runs/nephro_index` → FAISS vector store index (generated offline using embeddings).

---

## Usage

**Example: Starting the API (FastAPI)**

```python
uvicorn app.main:app --reload
```

**Example: Querying the AI**

```python
# Simulate Nicole asking about SGLT2 inhibitors
query = "What's the latest trial data on SGLT2 inhibitors?"

state = {
    "user_message": query,
    "patient_name": "Nicole Jones",
    "chat_history": [],
}

# Run receptionist -> clinical routing -> executor -> synthesis
state = receptionist_agent_logic(state, patient_lookup_tool_injected=PatientLookupTool())
state = clinical_tool_router_logic(state)
state = clinical_tool_executor(
    state,
    refrag_tool=generate_refrag_answer,
    facts_tool=StructuredNephrologyFactTool(),
    web_tool=perform_web_search
)
state = clinical_agent_synthesis_logic(state)

print(state["agent_response"])
```

---

## Testing

* ✅ Ensure **patient exists** in `patients.db`.
* ✅ Ensure **FAISS index** is loaded (`preload_models()` called at startup).
* ✅ Use queries containing keywords like `"swelling"`, `"SGLT2"`, `"trial"`, `"medication"`.
* The system automatically appends **citations** from PDF sources or web search.

---

## Project Structure

```
CLINICAL_AI/
│
├─ app/                       # Core backend logic
│  ├─ __init__.py
│  ├─ agent.py                # Receptionist & Clinical agent logic
│  ├─ chat_logger.py          # Logging user and agent interactions
│  ├─ data_setup.py           # Database initialization / preprocessing
│  ├─ graph.py                # Workflow / routing graph logic
│  ├─ logger_config.py        # Logging configuration
│  ├─ main.py                 # FastAPI or app entrypoint
│  ├─ REFRAG_setup.py         # FAISS index setup for vector search
│  └─ tools.py                # Patient lookup, nephrology facts, FAISS retrieval, web search
│
├─ data/                      # Project data files
│  ├─ nephrology_corpus.txt
│  ├─ nephrology_facts.json
│  ├─ patient_reports_dbcreation.py
│  ├─ patient_reports.json
│  └─ patients.db
│
├─ Frontend/                  # Frontend / UI
│  └─ Streamlit_app.py
│
├─ logs/                      # System logs
│  └─ system_log.log
│
├─ runs/                      # FAISS index storage
│  └─ nephro_index/
│      ├─ index.faiss
│      └─ index.pkl
│
├─ venv/                      # Python virtual environment
├─ .env                       # Environment variables (API keys, configs)
├─ .gitignore
├─ refrag.py                  # Script to run FAISS retrieval queries
└─ requirements.txt           # Python dependencies

```

---

## Tools & Dependencies

* **LangChain** → Conversational LLM orchestration
* **HuggingFaceEmbeddings** → Vector embeddings for FAISS
* **FAISS** → Vector search
* **SQLite3** → Patient report database
* **FastAPI / Uvicorn** → API hosting
* **ChatGoogleGenerativeAI** → Gemini LLM calls
* **Python 3.10+**
* **REFRAG** -> Data extraction

---

## Citation Support

* All tools (`facts_tool`, `refrag_tool`, `web_tool`) return:

```json
{
  "content": "<retrieved text>",
  "source": "<PDF name, page, or Web Search>"
}
```

* `clinical_tool_executor` extracts both `content` and `source` automatically.
* `clinical_agent_synthesis_logic` appends the citations to the AI response:

```
**Sources / References:**
- Comprehensive Clinical Nephrology PDF (Pages: 12, 45)
- Web Search
```

This ensures **all AI responses are traceable and citable**.

---

This README should allow any developer or clinician to **set up, test, and use** the Post-Discharge Nephrology AI Assistant with citation support enabled.

---

Do you want me to create that next?
