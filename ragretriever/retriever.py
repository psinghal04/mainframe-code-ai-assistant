from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from chromadb import PersistentClient
from sentence_transformers import SentenceTransformer
from langchain_core.messages import HumanMessage
import re
import pandas as pd
from app.state import State

DB_DIR = "/app/data/chroma_db"
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

CHROMA_PERSIST_DIR = "/app/data/chroma_db"
CHROMA_COLLECTION_NAME = "mainframe_chunks"
EMBEDDING_MODEL_NAME = "BAAI/bge-base-en-v1.5"
CHUNKS_CSV = "/app/data/semantic_chunks_combined.csv"
MAX_CONTEXT_TOKENS = 15000

# --- LOAD CHUNKS FOR METADATA LOOKUP ---
# Use pandas to read the CSV, but immediately convert to a list of dicts for serialization safety
chunks_df = pd.read_csv(CHUNKS_CSV)
chunks_list = [dict(row) for _, row in chunks_df.iterrows()]
chunks_by_content = {row["content"].strip(): row for row in chunks_list}

# --- INITIALIZE CHROMA CLIENT & COLLECTION ---
embedding_func = SentenceTransformerEmbeddingFunction(
    model_name=EMBEDDING_MODEL_NAME)
client = PersistentClient(path=CHROMA_PERSIST_DIR)
collection = client.get_collection(
    name=CHROMA_COLLECTION_NAME, embedding_function=embedding_func)


def extract_program_name_from_question(question: str) -> str:
    """
    Extract potential COBOL program names from the user question (e.g., CBACT04C).
    """
    match = re.search(r'\b([A-Z]{3,}[0-9]{2,})\b', question)
    return match.group(1) if match else ""


def retrieve_docs(user_question: str, top_k: int = 10) -> list:
    try:
        result = collection.query(query_texts=[user_question], n_results=top_k)
    except Exception as e:
        print(f"Error querying ChromaDB: {e}")
        return []

    if len(result["documents"]) == 0 or len(result["documents"][0]) == 0:
        return []

    # Program name for re-ranking
    target_program = extract_program_name_from_question(user_question)
    print(
        f"📌 Looking for program: {target_program}" if target_program else "📌 No specific program identified.")

    # Build full chunk metadata with fallback
    full_chunks = []
    for doc_text, metadata in zip(result["documents"][0], result["metadatas"][0]):
        content = doc_text.strip()
        chunk_meta = chunks_by_content.get(content)

        # Fallback if not found in original CSV
        if chunk_meta is None:
            chunk_meta = {
                "content": content,
                "file_path": metadata.get("file_path", ""),
                "file_type": metadata.get("file_type", ""),
                "header": metadata.get("header", ""),
                "program_name": metadata.get("program_name", "")
            }
        for k, v in chunk_meta.items():
            if isinstance(v, pd.Series):
                chunk_meta[k] = v.tolist() if v.ndim == 1 else str(v)

        full_chunks.append(chunk_meta)

    # Rerank: prioritize exact program name matches
    if target_program:
        full_chunks.sort(key=lambda x: 1 if x.get("program_name")
                         == target_program else 0, reverse=True)

    return full_chunks


def build_rag_query(state: State) -> str:
    """
    Build a RAG query string from the current state.
    This includes the user question and any relevant context.
    """
    question_parts = []
    for msg in state["messages"]:
        if isinstance(msg, HumanMessage):
            question_parts.append(msg.content)

    rag_query = " ".join(question_parts)

    print(f"🔍 RAG Query: {rag_query}")

    return rag_query