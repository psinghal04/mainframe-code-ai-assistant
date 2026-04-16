import uuid
import hashlib
import logging
from datetime import datetime

import chromadb
import numpy as np
from sentence_transformers import SentenceTransformer

# --- CONFIGURATION ---
CHROMA_PATH = "/chroma/memory"
COLLECTION_NAME = "shared_memory"
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"

# --- LOGGING SETUP ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- CHROMA & EMBEDDING SETUP ---
chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
memory_collection = chroma_client.get_or_create_collection(name=COLLECTION_NAME)
embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)

def cosine_similarity(vec1: list, vec2: list) -> float:
    vec1, vec2 = np.array(vec1), np.array(vec2)
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

def get_memory(
    query: str, 
    top_k: int = 5, 
    similarity_threshold: float = 0.5
) -> list:
    """
    Retrieve the most semantically similar memory entries across all sessions,
    if similarity exceeds the defined threshold.

    Args:
        query (str): The query string to search for similar memories.
        top_k (int): The maximum number of top similar memories to consider.
        similarity_threshold (float): The minimum cosine similarity to consider a memory relevant.

    Returns:
        list: List of formatted strings of the most relevant memories found, or a message if none found.
    """
    try:
        query_embedding = embedding_model.encode([query])[0].tolist()
        results = memory_collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "embeddings", "metadatas"]
        )
        documents = results.get("documents", [[]])[0]
        embeddings = results.get("embeddings", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]

        relevant_memories = []
        for doc, emb, meta in zip(documents, embeddings, metadatas):
            sim = cosine_similarity(query_embedding, emb)
            if sim >= similarity_threshold:
                relevant_memories.append(
                    f"[{meta.get('timestamp', 'unknown')}] "
                    f"(Session: {meta.get('session_id', 'unknown')}, User: {meta.get('user', 'unknown')}):\n{doc}"
                )

        if relevant_memories:
            return relevant_memories
        else:
            return ["No relevant memory found."]
    except Exception as e:
        logger.error(f"Error in get_memory: {e}", exc_info=True)
        return ["Error retrieving memory."]

def store_memory(
    user: str, 
    query: str, 
    response: str, 
    session_id: str = None
) -> bool:
    """
    Store a query-response pair with timestamp and attribution metadata.
    Returns True if successful, False otherwise.
    """
    if session_id is None:
        session_id = str(uuid.uuid4())

    try:
        embedding = embedding_model.encode([query])[0].tolist()
        metadata = {
            "user": user,
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat(),
            "query": query
        }
        memory_to_store = f"User {user} asked: {query} on date {metadata['timestamp']}"
        unique_id = hashlib.sha256(f"{session_id}-{user}-{query}".encode()).hexdigest()
        memory_collection.add(
            documents=[memory_to_store],
            embeddings=[embedding],
            metadatas=[metadata],
            ids=[unique_id]
        )
        logger.info(f"Memory stored successfully for user {user} in session {session_id}.")
        return True
    except Exception as e:
        logger.error(f"Error storing memory: {e}", exc_info=True)
        return False
