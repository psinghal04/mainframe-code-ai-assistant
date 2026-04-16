from ingesting_chunking import main as ingesting_chuking
from embedding import main as embedding

# main.py

# Import the main logic from ingesting_chuking.py and embedding.py

def main():
    print("Starting RAG Loader...")
    print("Step 1: Ingesting and chunking files...")
    ingesting_chuking()
    
    print("Step 2: Embedding chunks into ChromaDB...")
    embedding()
    
    print("RAG Loader completed successfully!")

if __name__ == "__main__":
    main()