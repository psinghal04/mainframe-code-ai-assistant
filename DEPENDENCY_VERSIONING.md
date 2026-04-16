# Python Dependencies Version Locking - Implementation Summary

## Overview
This document describes the implementation of version-locked Python dependencies across the Mainframe Code AI Assistant project.

## Changes Made

### 1. Requirements Files Created

Three new requirements files have been created in the project root:

#### **requirements-api.txt**
Contains dependencies for the API/Backend service:
- FastAPI 0.121.2 (web framework)
- Uvicorn 0.38.0 (ASGI server)
- LangChain ecosystem (1.0.x versions)
- LangGraph 1.0.3 (orchestration)
- ChromaDB 1.3.4 (vector database)
- Sentence-transformers 5.1.2 (embeddings)
- AI provider SDKs (Ollama, OpenAI, Anthropic)
- Supporting libraries (pandas, tiktoken, pydantic, etc.)

#### **requirements-ui.txt**
Contains dependencies for the Streamlit UI:
- Streamlit 1.51.0 (UI framework)
- Requests 2.32.5 (HTTP client)
- Python-dotenv 1.2.1 (configuration)
- Pandas 2.3.3 (data processing)
- Altair 5.5.0 (visualization)

#### **requirements-rag-loader.txt**
Contains dependencies for the RAG data loader:
- Sentence-transformers 5.1.2 (embeddings)
- ChromaDB 1.3.4 (vector database)
- BeautifulSoup4 4.14.2 (HTML parsing)
- Torch 2.9.1 (ML backend)
- Pandas 2.3.3 (data processing)
- Tiktoken 0.12.0 (tokenization)

### 2. Dockerfile Updates

All three Dockerfiles have been updated to use the requirements files:

#### **docker/Dockerfile.api**
- Added COPY command to copy `requirements-api.txt` to `/tmp/`
- Replaced inline `pip install` commands with `pip install -r /tmp/requirements-api.txt`

#### **docker/Dockerfile.ui**
- Added COPY command to copy `requirements-ui.txt` to `/tmp/`
- Replaced inline `pip install` commands with `pip install -r /tmp/requirements-ui.txt`
- Removed the separate `pip install --upgrade streamlit` command (now in requirements)

#### **docker/Dockerfile.rag-loader**
- Added COPY command to copy `requirements-rag-loader.txt` to `/tmp/`
- Replaced inline `pip install` commands with `pip install -r /tmp/requirements-rag-loader.txt`

## Benefits

1. **Version Control**: All dependencies are now version-locked, ensuring consistent builds
2. **Reproducibility**: Anyone can rebuild with the exact same library versions
3. **Maintainability**: Requirements are easier to review and update in dedicated files
4. **Traceability**: Changes to dependencies are tracked in version control
5. **Documentation**: Clear visibility into what libraries each component depends on

## Usage

### Building Docker Images

The build process remains the same. The Dockerfiles will automatically use the requirements files:

```bash
# Build API image
docker build -f docker/Dockerfile.api -t mainframe-code-ai-assistant-api:latest .

# Build UI image
docker build -f docker/Dockerfile.ui -t mainframe-code-ai-assistant-ui:latest .

# Build RAG loader image
docker build -f docker/Dockerfile.rag-loader -t mainframe-code-ai-assistant-rag-loader:latest .
```

### Updating Dependencies

To update a dependency:

1. Edit the appropriate requirements file
2. Update the version number
3. Rebuild the Docker image
4. Test thoroughly before committing

### Adding New Dependencies

To add a new dependency:

1. Add it to the appropriate requirements file with a pinned version
2. Rebuild the Docker image
3. Commit both the requirements file and any code changes

## Version Information

All versions were captured from the running containers built on November 14, 2025:
- API container: `mainframe-code-ai-assistant-api-1`
- UI container: `mainframe-code-ai-assistant-ui-1`
- RAG loader image: `psinghal04/mainframe-code-ai-assistant-rag-loader:v0.1`

## Notes

- Only direct dependencies are listed in the requirements files (not transitive dependencies)
- Pip will automatically resolve and install transitive dependencies
- The Python base image remains `python:3.10-slim`
- All pip installations use `--no-cache-dir` flag to minimize image size
