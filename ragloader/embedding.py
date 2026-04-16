import pandas as pd
import uuid
from chromadb import PersistentClient
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

# --- CONFIGURATION ---
CHUNKS_FILE = "/app/data/semantic_chunks_combined.csv"
CHROMA_COLLECTION_NAME = "mainframe_chunks"
CHROMA_PERSIST_DIR = "/app/data/chroma_db"
EMBEDDING_MODEL_NAME = "BAAI/bge-base-en-v1.5"  # This model provides strong general-purpose English embeddings, excelling at semantic search and retrieval tasks, making it well-suited for RAG pipelines and code/documentation chunk similarity.

def main():
    """
    Loads semantic chunks from a CSV, embeds them, and indexes them into a ChromaDB collection.
    """
    try:
        df = pd.read_csv(CHUNKS_FILE)
    except Exception as e:
        print(f"Error reading chunks file: {e}")
        return

    if "content" not in df.columns or df["content"].dropna().empty:
        print("No content found to index.")
        return

    df = df[df["content"].str.strip().astype(bool)].reset_index(drop=True)

    embedding_func = SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL_NAME)
    client = PersistentClient(path=CHROMA_PERSIST_DIR)
    collection = client.get_or_create_collection(
        name=CHROMA_COLLECTION_NAME,
        embedding_function=embedding_func
    )

    documents = df["content"].tolist()
    metadatas = df.drop(columns=["content"]).to_dict(orient="records")
    ids = [str(uuid.uuid4()) for _ in documents]

    BATCH_SIZE = 100
    for start in range(0, len(documents), BATCH_SIZE):
        end = start + BATCH_SIZE
        collection.add(
            ids=ids[start:end],
            documents=documents[start:end],
            metadatas=metadatas[start:end]
        )

    print(f"✅ Indexed {len(documents)} chunks into ChromaDB collection '{CHROMA_COLLECTION_NAME}' using '{EMBEDDING_MODEL_NAME}'.")

if __name__ == "__main__":
    main()