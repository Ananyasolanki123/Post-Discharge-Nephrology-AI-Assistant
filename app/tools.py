import os
import json
import logging
import sqlite3
from typing import Dict, Any, List
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain.tools import tool
from .logger_config import logger

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.join(BASE_DIR, "..")

PATIENT_DB_PATH = os.path.join(PROJECT_ROOT, "data", "patients.db")
REFRAG_INDEX_DIR = os.path.join(PROJECT_ROOT, "runs", "nephro_index")
FACTS_JSONL_PATH = os.path.join(PROJECT_ROOT, "data", "nephrology_facts.jsonl")
PDF_SOURCE_NAME = 'Comprehensive Clinical Nephrology PDF'
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
TOPK = 8

logger.info("Initializing tools...")

def preload_models() -> bool:
    """Preload embedding model and FAISS index to avoid first-call latency."""
    logger.info("PRE-LOADING embedding model & FAISS index...")
    try:
        embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
        preload_models.vector_store = FAISS.load_local(
            REFRAG_INDEX_DIR,
            embeddings,
            allow_dangerous_deserialization=True
        )
        logger.info("✅ Preloaded FAISS index successfully.")
        return True
    except Exception as e:
        logger.error(f"Preload failed: {e}")
        preload_models.vector_store = None
        return False
preload_models.vector_store = None

class PatientLookupTool:
    def __init__(self, db_path=PATIENT_DB_PATH):
        self.db_path = db_path
        if not os.path.exists(db_path):
            logger.warning(f"Database file {db_path} not found.")

    def run(self, patient_name: str) -> str:
        """Return patient report as JSON string or error message."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute(
                "SELECT patient_name, discharge_date, primary_diagnosis, medications, dietary_restrictions, "
                "follow_up, warning_signs, discharge_instructions "
                "FROM patient_reports WHERE LOWER(patient_name)=?",
                (patient_name.lower(),)
            )
            row = cursor.fetchone()
            conn.close()
            
            if not row:
                return f"ERROR: Patient report for '{patient_name}' not found."
            
            # Convert row to dictionary
            report = {
                "patient_name": row[0],
                "discharge_date": row[1],
                "primary_diagnosis": row[2],
                "medications": json.loads(row[3]),  # Convert JSON string back to list
                "dietary_restrictions": row[4],
                "follow_up": row[5],
                "warning_signs": row[6],
                "discharge_instructions": row[7]
            }
            
            return json.dumps(report, indent=2)
        except Exception as e:
            logger.error(f"Failed to query patient DB: {e}")
            return f"ERROR: Failed to query patient report for '{patient_name}'." 

class StructuredNephrologyFactTool:
    def __init__(self):
        self.facts = self._load_facts()

    def _load_facts(self) -> List[Dict[str, Any]]:
        """Load nephrology facts from a JSON Lines file."""
        facts_list = []
        try:
            if os.path.exists(FACTS_JSONL_PATH):
                with open(FACTS_JSONL_PATH) as f:
                    for line in f: facts_list.append(json.loads(line))
        except Exception as e:
            logger.error(f"Failed loading facts: {e}")
        return facts_list

    @tool
    def search_citable_facts(self, topic_query: str) -> str:
        """
        Search for structured nephrology facts matching the topic query.

        Returns a string containing citable facts with source attribution.
        """
        matches = [f for f in self.facts if topic_query.lower() in f.get('topic','').lower()]
        if matches:
            results = [{"topic": m['topic'], "summary": m['guideline_summary'], 
                        "value": m['citable_value'], "page": m['source_page']} for m in matches[:2]]
            source = f"Source: {PDF_SOURCE_NAME} (Pages: {', '.join(set(m['source_page'] for m in matches))})"
            return f"CONTEXT_SOURCE: {source}\nSTRUCTURED_FACTS:\n{json.dumps(results, indent=2)}"
        return "CONTEXT_SOURCE: None\nSTRUCTURED_FACTS: No facts found."

@tool
def generate_refrag_answer(query: str) -> str:
    """
    Query the FAISS index for the most relevant nephrology answers to the input query.

    Returns top-k similar results as string, with context source attribution.
    """
    vector_store = preload_models.vector_store
    if not vector_store:
        return "CONTEXT_SOURCE: None\nREFRAG_ANSWER: ERROR: Index not loaded."
    results = vector_store.similarity_search(query, k=TOPK)
    retrieved = "\n".join([f"Result {i}: {d.page_content.strip()}" for i,d in enumerate(results,1)])
    return f"CONTEXT_SOURCE: {PDF_SOURCE_NAME}\nREFRAG_ANSWER:\n{retrieved}"

@tool
def perform_web_search(query: str) -> str:
    """
    Simulated web search for recent medical literature or guideline information.

    Returns demo web search context for nephrology queries.
    """
    if "SGLT2" in query:
        result = "Recent studies show SGLT2 inhibitors reduce CKD progression."
    else:
        result = f"Web search found general results for '{query}'."
    return f"CONTEXT_SOURCE: Web Search\nWEB_SEARCH_CONTEXT: {result}"