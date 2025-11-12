import os
import json
import logging
import subprocess
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from pydantic import BaseModel, Field
from typing import List

# --- Initialize Logger ---
from .logger_config import logger
logger.info("This will go to the same system_log.log and console.")
# --- Directory Setup ---
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Project root
DATA_DIR = os.path.join(BASE_DIR, "data")
RUNS_DIR = os.path.join(BASE_DIR, "runs")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(RUNS_DIR, exist_ok=True)

# --- File Paths ---
PDF_PATH = os.path.join(DATA_DIR, "nephrology.pdf")
CORPUS_PATH = os.path.join(DATA_DIR, "nephrology_corpus.txt")
FACTS_JSONL_PATH = os.path.join(DATA_DIR, "nephrology_facts.jsonl")
REFRAG_INDEX_DIR = os.path.join(RUNS_DIR, "nephro_index")
REFRAG_POLICY_DIR = os.path.join(RUNS_DIR, "refrag_policy")

# --- Models ---
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
ENC_MODEL = "roberta-base"
DEC_MODEL = "meta-llama/Llama-3.2-3B"
TOPK = 8
K = 64
P = 0.25



# --- 1. Structured Data Schema (for LangExtract) ---
# This defines WHAT the Clinical Agent needs for citable answers.
class NephrologyFact(BaseModel):
    topic: str = Field(description="The primary topic (e.g., CKD Stage, Drug Name).")
    guideline_summary: str = Field(description="A concise summary of the clinical guideline.")
    citable_value: str = Field(description="The numeric or specific value (e.g., '1.5L/day', '130/80 mmHg').")
    source_page: str = Field(description="The exact page number from the PDF.")


def create_refrag_corpus_file():
    """PHASE 2.1: Loads PDF, chunks and saves to a line-separated corpus file."""
    logger.info("PHASE 2.1: Starting REFRAG corpus preparation...")
    
    if not os.path.exists(PDF_PATH):
        logger.error(f"FATAL ERROR: PDF not found. Using placeholder text.")
        # Create a mock corpus file for testing the indexer
        with open(CORPUS_PATH, 'w', encoding='utf-8') as f:
            f.write("Chronic kidney disease (CKD) is a progressive loss in kidney function over a period of months or years.\n")
            f.write("A low sodium diet is recommended for all hypertensive CKD patients.\n")
            f.write("The latest research on SGLT2 inhibitors is not covered in this 2020 edition.\n")
        logger.info(f"Created a mock REFRAG corpus file at {CORPUS_PATH}.")
        return True
    
    # --- Actual PDF Processing Logic ---
    loader = PyPDFLoader(PDF_PATH)
    data = loader.load()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
    chunks = text_splitter.split_documents(data)

    with open(CORPUS_PATH, 'w', encoding='utf-8') as f:
        for chunk in chunks:
            cleaned_text = chunk.page_content.replace('\n', ' ').strip()
            if cleaned_text:
                f.write(cleaned_text + '\n')
    logger.info(f"Successfully created REFRAG corpus file at {CORPUS_PATH}.")
    return True

def run_langextract_fact_extraction():
    """
    PHASE 2.2: Mocks the LangExtract process to pull high-value, structured facts.
    """
    logger.info("PHASE 2.2: MOCKING Structured Fact Extraction (LangExtract style)...")
    
   
    
    extracted_facts = [
        NephrologyFact(topic="CKD Stage 3", guideline_summary="First line medication for proteinuria is ACE-inhibitor.", citable_value="Lisinopril 10mg daily", source_page="24").model_dump(),
        NephrologyFact(topic="Fluid Restriction", guideline_summary="For fluid overloaded ESRD patients, severe restriction is needed.", citable_value="1.0 L/day", source_page="189").model_dump(),
        NephrologyFact(topic="Warning Sign", guideline_summary="Weight gain of > 4 lbs in 24 hours is a critical sign of fluid overload.", citable_value="> 4 lbs/24h", source_page="310").model_dump(),
    ]

    with open(FACTS_JSONL_PATH, 'w') as f:
        for fact in extracted_facts:
            f.write(json.dumps(fact) + '\n')
            
    logger.info(f"Successfully created MOCK structured facts file at {FACTS_JSONL_PATH}.")
    return True

def run_refrag_cli_commands():
    """PHASE 2.3 & 2.4: Executes REFRAG CLI commands to build the FAISS index."""
    logger.info("PHASE 2.3 & 2.4: Executing REFRAG CLI: Index Building...")
    
    index_command = [
        "python", "refrag.py", "index", 
        "--corpus", CORPUS_PATH, 
        "--index_dir", REFRAG_INDEX_DIR, 
        "--embed_model", EMBED_MODEL
    ]
    
    try:
        subprocess.run(index_command, check=True, capture_output=False, text=True) 
        logger.info("FAISS Index build complete. Policy Training skipped (Requires training data).")
        
        return True

    except subprocess.CalledProcessError as e:
        logger.error(f"REFRAG CLI (Index) failed. Command: {e.cmd}")
        return False
    except FileNotFoundError:
        logger.error("FATAL ERROR: Ensure 'refrag.py' is in the root directory and Python is in your PATH.")
        return False


if __name__ == "__main__":
    logger.info("--- Starting REFRAG Knowledge Base Setup Script ---")
    
    if create_refrag_corpus_file() and run_langextract_fact_extraction():
        
        if run_refrag_cli_commands():
            logger.info("--- REFRAG Knowledge Base is fully prepared for use by agents! ---")
        else:
            logger.error("REFRAG setup failed at the CLI stage.")
    else:
        logger.error("Data file creation failed.") 