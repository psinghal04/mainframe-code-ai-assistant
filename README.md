# Mainframe Code AI Assistant – GenAI Assistant

## Overview

**Mainframe Code AI Assistant** is a GenAI-powered assistant designed to help developers working with COBOL and mainframe systems. It leverages modern LLMs (Large Language Models) and Retrieval-Augmented Generation (RAG) to provide contextual code assistance, documentation lookup, and memory of past interactions. The system is modular, extensible, and can be run locally using Docker Compose.

---

## Features

- **Conversational Code Assistant:** Interact with an LLM (OpenAI, Ollama, etc.) for COBOL and mainframe programming help.
- **Retrieval-Augmented Generation (RAG):** Fetches relevant documentation and knowledge base snippets to enhance responses.
- **Long-Term Memory:** Stores and retrieves past user queries and answers for context-aware assistance.
- **User Authentication:** Simple login system for multiple users.
- **Web UI:** Streamlit-based chat interface.
- **API:** FastAPI backend for handling queries and orchestrating workflow.

---

## Project Structure

```
mainframe-code-ai-assistant/
│
├── agents/                # Agents for memory and LLM interaction
│   ├── mainframe_agent.py
│   └── memory_agent.py
│
├── app/                   # FastAPI app and workflow orchestrator
│   ├── main.py
│   ├── langgraph_orchestrator.py
│   └── state.py
│
├── model/                 # LLM and inference logic
│   └── inference.py
│
├── ragretriever/                # Retrieval-Augmented Generation (RAG) logic
│   └── retriever.py
│
├── ragloader/                   # RAG loader: data ingestion, chunking, embedding
│   ├── ingesting_chunking.py
│   └── embedding.py
│
├── ui/                    # Streamlit web UI
│   └── app.py
│
├── docker/                      # Dockerfiles for API and loader
│   ├── Dockerfile.api
│   └── Dockerfile.ragloader
│
├── data/                        # Data directory (mounted in containers)
│
├── .gitignore
├── docker-compose.yml           # Main application stack
├── docker-compose-rag-loader.yml# Compose file for running the RAG loader
├── requirements.txt
└── README.md
```

---

## Module Descriptions

- **agents/mainframe_agent.py:**  
  Handles the selection and invocation of the LLM (Ollama, OpenAI, etc.) based on environment configuration.

- **agents/memory_agent.py:**  
  Manages persistent memory using a vector database (ChromaDB) and sentence embeddings. Supports storing and retrieving relevant past interactions.

- **app/main.py:**  
  FastAPI entry point. Exposes the `/query` endpoint for the UI and orchestrates the workflow.

- **app/langgraph_orchestrator.py:**  
  Defines the workflow graph for processing queries, including memory retrieval, RAG, LLM response generation, and memory storage.

- **app/state.py:**  
  Defines the structure of the application state passed between workflow steps.

- **model/inference.py:**  
  Contains logic for invoking LLMs (OpenAI, Ollama, etc.) and prompt generation.

- **ragretriever/retriever.py:**  
  Implements retrieval of relevant documentation or knowledge base snippets for RAG.

- **ragloader/ingesting_chunking.py:**  
  Ingests and chunks documents and code for RAG.

- **ragloader/embedding.py:**  
  Embeds chunks using the configured embedding model and stores them in ChromaDB.

- **ui/app.py:**  
  Streamlit-based web UI for user authentication and chat with the assistant.

---

## Prerequisites

Before running the project, ensure you have the following installed:

- **[Docker](https://www.docker.com/)**
- **[Docker Compose](https://docs.docker.com/compose/)**

These tools are required to run the application and its dependencies in isolated containers.

---

## Required Files (Not in Codebase)

According to `.gitignore`, you must supply the following files:

1. **`.env`**  
   Environment variables for configuring the application (see below for details).

2. **`ZscalerRootCA.crt`**  
   (If required by your organization) The root CA certificate for Zscaler or your proxy, used for secure outbound connections.

3. **`user_data.json`**  
   (Not in .gitignore, but required by the UI)  
   A JSON file containing user credentials for authentication.  
   Example:
   ```json
   [
     {
       "user_id": "alice",
       "password": "password123",
       "first_name": "Alice",
       "last_name": "Smith"
     }
   ]
   ```

---

## The `.env` File

The `.env` file configures the application's runtime behavior.  
**Example:**
```
# LLM and API configuration
MODEL_SERVICE=ollama           # or 'openai'
MODEL_NAME=gpt-4               # OpenAI model name (if using OpenAI)
OPENAI_API_KEY=sk-...          # Your OpenAI API key (if using OpenAI)
AHTHROPIC_API_KEY=sk-...          # Your Anthropic API key (if using Anthropic)
OLLAMA_MODEL=codellama         # Ollama model name (if using Ollama)
OLLAMA_BASE_URL=http://ollama:11434

# Other configuration as needed
```

**Explanation of keys:**
- `MODEL_SERVICE`: Which LLM backend to use (`ollama` for local, `openai` for OpenAI API).
- `MODEL_NAME`: Name of the LLM model (e.g., `gpt-4`, `gpt-3.5-turbo`).
- `OPENAI_API_KEY`: Your OpenAI API key (required if using OpenAI).
- `ANTHROPIC_API_KEY`: Your Anthropic API key (required if using Anthropic).
- `OLLAMA_MODEL`: Name of the Ollama model to use (e.g., `codellama`).
- `OLLAMA_BASE_URL`: URL for the local Ollama service.

---

## Running the Project with Docker Compose

1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd mainframe-code-ai-assistant
   ```

2. **Create and configure your `.env` file** (see above).

3. **Add your `user_data.json` file** to the project root.

4. **(If needed) Add `ZscalerRootCA.crt`** to the project root.

5. **Build and start the services:**

   **Standard setup (no custom CA):**
   ```bash
   docker compose up --build
   ```

   **With a custom corporate CA certificate (e.g., Zscaler):**
   ```bash
   docker compose build --build-arg USE_CUSTOM_CA=true
   docker compose up
   ```

   Or in one command:
   ```bash
   USE_CUSTOM_CA=true docker compose up --build
   ```

6. **Access the UI:**
   - Open your browser and go to [http://localhost:8501](http://localhost:8501) for the Streamlit UI.
   - The FastAPI backend will be available at [http://localhost:8000](http://localhost:8000).

---

## Running the RAG Loader (Data Ingestion & Embedding)

To ingest, chunk, and embed your documentation and code into ChromaDB, use the dedicated RAG loader compose file:

1. **Ensure your `.env` and required data files are present.**

2. **Run the RAG loader pipeline:**

   **Standard setup (no custom CA):**
   ```bash
   docker compose -f docker-compose-rag-loader.yml up --build
   ```

   **With a custom corporate CA certificate (e.g., Zscaler):**
   ```bash
   docker compose -f docker-compose-rag-loader.yml build --build-arg USE_CUSTOM_CA=true
   docker compose -f docker-compose-rag-loader.yml up
   ```

   This will:
   - Ingest and chunk your code, documentation, and SME notes.
   - Embed the semantic chunks using the configured embedding model.
   - Store the embeddings and metadata in the ChromaDB vector database.

3. **Check the logs for successful completion.**  
   The output will indicate how many chunks were processed and indexed.

---

## USE_CUSTOM_CA Build Argument

The project supports a special build argument `USE_CUSTOM_CA` for environments that require custom SSL certificate handling (e.g., corporate networks with Zscaler or similar proxies).

### When to Use USE_CUSTOM_CA=true

Use `USE_CUSTOM_CA=true` if:
- Your organization uses a corporate proxy with custom SSL certificates (e.g., Zscaler)
- You encounter SSL certificate verification errors when building Docker images
- You need to install a custom root CA certificate (`ZscalerRootCA.crt`) in your containers

### How It Works

When `USE_CUSTOM_CA=true` is set:
1. The Dockerfiles copy the `ZscalerRootCA.crt` file into the container's certificate store
2. The system CA certificates are updated to include the custom certificate
3. Environment variables are set to use the custom certificate bundle for Python requests

### Usage Examples

**Building individual services:**
```bash
# API service
docker build -f docker/Dockerfile.api --build-arg USE_CUSTOM_CA=true -t mainframe-code-ai-assistant-api .

# UI service
docker build -f docker/Dockerfile.ui --build-arg USE_CUSTOM_CA=true -t mainframe-code-ai-assistant-ui .

# RAG loader
docker build -f docker/Dockerfile.rag-loader --build-arg USE_CUSTOM_CA=true -t mainframe-code-ai-assistant-rag-loader .
```

**Using with docker-compose:**
```bash
docker compose build --build-arg USE_CUSTOM_CA=true
docker compose up
```

### Default Behavior

If `USE_CUSTOM_CA` is not specified or set to `false`, the containers use standard Python slim images without custom certificate configuration.

---

## Notes

- The application uses persistent vector storage (ChromaDB) for memory. Data will be retained across restarts unless you remove the volume.
- For production, secure your `user_data.json` and `.env` files, and never store plaintext passwords.
- You can extend the system to support additional LLM providers or custom RAG logic by modifying the relevant modules.
- The RAG loader can be re-run whenever you update your documentation or codebase to refresh the semantic index.

---

## Troubleshooting

- **Missing `.env` or `user_data.json`:**  
  The app will not start or will fail authentication if these files are missing.
- **Model or API errors:**  
  Check your `.env` configuration and ensure the required models/services are running and accessible.
- **Certificate issues:**  
  If your organization uses Zscaler or a proxy, ensure `ZscalerRootCA.crt` is present and referenced as needed.

---

## License

This project is for educational and demonstration purposes.  
Please review and comply with the licenses of any third-party models or APIs you use.

---