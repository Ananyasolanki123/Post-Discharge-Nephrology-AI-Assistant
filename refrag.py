#refrag.py
import os
import argparse
import logging
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.docstore.in_memory import InMemoryDocstore
from langchain_core.documents import Document
import faiss
from app.logger_config import logger

try:
    from app.logger_config import logger
    logger = logger.info("SystemLog", os.getenv("LOG_LEVEL", "INFO"))
except Exception:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    logger = logging.getLogger("SystemLog")

# ---------------------------------------------------------------------
# Function: Build FAISS index from corpus file
# ---------------------------------------------------------------------
def build_index(corpus_path, index_dir, embed_model):
    
    logger.info(f"[REFRAG CLI] Building FAISS index...")
    logger.info(f"Corpus path: {corpus_path}")
    logger.info(f"Index directory: {index_dir}")
    logger.info(f"Embedding model: {embed_model}")

    if not os.path.exists(corpus_path):
        logger.error(f"Corpus file not found at: {corpus_path}")
        return

    os.makedirs(index_dir, exist_ok=True)

    with open(corpus_path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip()]

    documents = [Document(page_content=line) for line in lines]

    embeddings = HuggingFaceEmbeddings(model_name=embed_model)

    vector_store = FAISS.from_documents(documents, embeddings)
    vector_store.save_local(index_dir)

    logger.info(f"[REFRAG CLI] Successfully built and saved FAISS index at: {index_dir}")

# ---------------------------------------------------------------------
# Function: Query FAISS index
# ---------------------------------------------------------------------
def query_index(index_dir, query, embed_model, top_k=5):
    logger.info(f"[REFRAG CLI] Loading FAISS index from: {index_dir}")
    embeddings = HuggingFaceEmbeddings(model_name=embed_model)

    if not os.path.exists(index_dir):
        logger.error(f"Index directory not found: {index_dir}")
        return

    vector_store = FAISS.load_local(index_dir, embeddings, allow_dangerous_deserialization=True)
    results = vector_store.similarity_search(query, k=top_k)

    logger.info(f"[REFRAG CLI] Retrieved top {len(results)} matches for query: {query}")
    for i, r in enumerate(results, start=1):
        logger.info(f"Result {i}: {r.page_content[:120]}...")
    return results

# ---------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="REFRAG CLI Utility")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # index command
    index_parser = subparsers.add_parser("index", help="Build FAISS index from corpus")
    index_parser.add_argument("--corpus", required=True, help="Path to corpus file")
    index_parser.add_argument("--index_dir", required=True, help="Directory to store index")
    index_parser.add_argument("--embed_model", required=True, help="Embedding model to use")

    # query command
    query_parser = subparsers.add_parser("query", help="Query the FAISS index")
    query_parser.add_argument("--index_dir", required=True, help="Path to index directory")
    query_parser.add_argument("--embed_model", required=True, help="Embedding model to use")
    query_parser.add_argument("--query", required=True, help="Search query")
    query_parser.add_argument("--top_k", type=int, default=5, help="Number of results to return")

    args = parser.parse_args()

    if args.command == "index":
        build_index(args.corpus, args.index_dir, args.embed_model)
    elif args.command == "query":
        query_index(args.index_dir, args.query, args.embed_model, args.top_k)
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
