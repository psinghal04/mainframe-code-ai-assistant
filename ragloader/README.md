# RAGLoader: Data Ingestion, Chunking, and Embedding Pipeline

## Overview

**RAGLoader** is a utility for preparing and ingesting mainframe and COBOL-related code, documentation, and notes into a vector database (ChromaDB) for use in Retrieval-Augmented Generation (RAG) systems. It automates the process of collecting source code and documentation, chunking them into semantically meaningful pieces, and embedding them for efficient semantic search and retrieval.

---

## Pipeline Steps

### 1. **Data Ingestion**

RAGLoader collects data from multiple sources:
- **GitHub Repositories:** Clones code repositories (e.g., AWS CardDemo) using `clone_repo`.
- **Blogs:** Downloads blog posts as plain text using `download_blog`.
- **README Files:** Copies README files from repositories using `download_readme`.
- **SME Notes:** Processes subject matter expert notes from a specified directory.
- **Other Documentation:** Processes any `.txt` files in the documentation directory.

This ensures a rich and diverse set of knowledge sources for downstream retrieval.

---

### 2. **Chunking Logic**

The chunking process is designed to create semantically meaningful and retrievable units from various file types. The logic is as follows:

- **COBOL Programs (`.cbl`):**  
  Each COBOL program is treated as a single chunk, with metadata extracted (e.g., `PROGRAM-ID`) using `extract_program_name` and `chunk_entire_cobol_program`.

- **Copybooks, BMS, PROC, CSD (`.cpy`, `.bms`, `.prc`, `.csd`):**  
  These files are split into chunks based on domain-specific patterns (e.g., lines starting with `COPY`, `DFHMDI`, `PROC`, or `DEFINE`).  
  This is handled by the `semantic_chunk` function, which uses regular expressions to identify logical boundaries.

- **Text, Markdown, HTML:**  
  - `.txt` files are split on double newlines (paragraphs).
  - `.md` files are split on Markdown headers.
  - `.html` files are split on block-level tags (e.g., `<h1>`, `<div>`, `<p>`).

- **SME Notes:**  
  Each note is chunked into paragraphs or sections, and labeled accordingly.

- **Metadata:**  
  Each chunk is annotated with metadata such as file path, file type, header, program name, content, start/end lines, and source.

**Why this approach?**  
Chunking by semantic boundaries (rather than fixed size) preserves the logical structure of code and documentation, making retrieval more relevant and interpretable for downstream LLMs.

---

### 3. **Embedding and Storage in ChromaDB**

- **Embedding:**  
  Each chunk's content is embedded using a SentenceTransformer model (e.g., `BAAI/bge-base-en-v1.5`), producing a dense vector representation.

- **ChromaDB Storage:**  
  The embeddings, along with their metadata, are stored in a persistent ChromaDB collection (`mainframe_chunks`).  
  This enables fast and accurate semantic search for RAG workflows.

---

## Main Script Workflow

The main entry point (`main()`) in `ingesting_chunking.py` orchestrates the entire process:

1. **Clone the repository** and download external resources.
2. **Process code and README files** into semantic chunks.
3. **Copy SME notes** into the documentation directory and process them.
4. **Combine all chunks** into a single DataFrame and save as a CSV (`semantic_chunks_combined.csv`).
5. **(In the retrieval phase, not shown here)**: The CSV and ChromaDB collection are used for fast semantic retrieval.

---

## Example Usage

```bash
python ragloader/ingesting_chunking.py
```

This will:
- Clone the configured repo
- Download the blog and README
- Process all code, documentation, and notes
- Chunk and embed the data
- Store the results in ChromaDB and as a CSV

---

## Why This Approach?

- **Semantic chunking** ensures that retrieval units are meaningful for both code and documentation, improving LLM answer quality.
- **Rich metadata** enables filtering and context-aware retrieval.
- **ChromaDB** provides scalable, persistent, and efficient vector search, making it suitable for production RAG systems.
- **Extensible:** New file types and chunking strategies can be added easily.

---

## File Structure

```
ragloader/
├── embedding.py
├── ingesting_chunking.py
└── main.py
```

- **ingesting_chunking.py:** Main logic for ingestion, chunking, and orchestration.
- **embedding.py:** (If present) Handles embedding logic.
- **main.py:** (If present) Entry point or additional orchestration.

---

## Customization

- **Add new file types:** Update the `FILE_TYPES` dictionary and chunking logic.
- **Change embedding model:** Update `EMBEDDING_MODEL_NAME`.
- **Change ChromaDB location:** Update `CHROMA_PERSIST_DIR` and related paths.

---

## Conclusion

RAGLoader provides a robust, extensible pipeline for preparing mainframe and COBOL-related data for semantic search and retrieval. Its semantic chunking and embedding approach ensures high-quality, context-aware retrieval for GenAI and RAG applications.