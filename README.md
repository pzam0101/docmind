<p align="center">
  <img src="app/static/favicon.svg" alt="DocMind logo" width="88" height="88">
</p>

<h1 align="center">DocMind</h1>

<p align="center">
  A lightweight, locally hosted AI document assistant.
  Ask questions about your PDFs and get answers grounded in retrieved passages.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Privacy-local--first-168b70" alt="Local-first">
  <img src="https://img.shields.io/badge/Hardware-CPU--capable-4267a5" alt="CPU capable">
  <img src="https://img.shields.io/badge/Documents-PDF--only-bb7a24" alt="PDF only">
</p>

> **Private by design. Lightweight to run. Simple to use.**
>
> Run the application and its Ollama models on infrastructure you control, including CPU-only machines. Upload a PDF, ask a question, and explore cited answers.

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Privacy and Security](#privacy-and-security)
- [Lightweight Architecture](#lightweight-architecture)
- [Supported Documents and Limitations](#supported-documents-and-limitations)
- [Screenshots](#screenshots)
- [Requirements and Prerequisites](#requirements-and-prerequisites)
- [Installation and Setup](#installation-and-setup)
- [Usage Guide](#usage-guide)
- [Configuration](#configuration)
- [Technology Stack](#technology-stack)
- [Testing](#testing)
- [Current Limitations](#current-limitations)
- [Roadmap](#roadmap)
- [License](#license)

## Overview

DocMind is a self-hostable Retrieval-Augmented Generation (RAG) application for asking questions about your PDF documents. It extracts selectable text, creates embeddings with an Ollama embedding model, stores document chunks in a persistent ChromaDB collection, and retrieves relevant passages for answer generation with an Ollama chat model.

The web application is built with FastAPI and a lightweight browser interface. Chat conversations and display preferences are saved in the browser's LocalStorage; document files and their indexed chunks are stored by the application on the configured host.

The backend is organized as a lightweight modular monolith: `app/api/` handles HTTP routes, `app/services/` contains PDF, vector-store, retrieval, and LLM operations, `app/schemas/` defines API data models, `app/core/` centralizes configuration, and `app/static/` contains the browser application. The root `main.py` remains the Uvicorn entry point.

## Key Features

| Capability | Available today |
|---|---|
| PDF ingestion | Upload by file picker or drag and drop; view indexing progress |
| RAG question answering | Retrieve relevant document passages for each question |
| Source references | Include document filenames and page numbers with answers |
| Conversational chat | Ask follow-up questions with bounded message history |
| Streaming | Stream answer text to the browser using Server-Sent Events |
| Local model selection | Discover installed Ollama models and select the chat model in the UI |
| Persistent chat history | Create, select, and delete browser-stored conversations |
| English and Persian | Switch interface language; Persian uses a right-to-left layout |
| Light and dark themes | Switch themes independently; preferences persist in LocalStorage |
| Markdown responses | Render headings, emphasis, lists, tables, and code in assistant replies |
| Document management | List and remove indexed documents |
| Resumable indexing | Re-upload a document to continue indexing chunks not already stored |

## Privacy and Security

### Local-first operation

- DocMind can run on your own computer or private infrastructure. A third-party AI cloud provider is not required by the application.
- Uploaded PDFs are kept in the application's `uploads/` directory, and indexed text, vectors, and metadata are stored in the configured ChromaDB database.
- The browser keeps chat history and appearance/model preferences in LocalStorage rather than in a server-side chat database.
- Embeddings and chat requests are sent to the Ollama service configured for the application. By default, Ollama is commonly run locally, but it can be configured to use another host.

**Privacy depends on your deployment.** If Ollama is remote, prompts and document text used for embedding or answering are sent to that configured host. Network, operating-system, backup, browser, and host security are also your responsibility. Local operation is not an absolute security guarantee and does not ensure data never leaves your machine.

### Deployment notes

- The application does not currently implement user authentication or authorization.
- For local use, bind the web server to `127.0.0.1`. Do not expose it directly to an untrusted network.
- Before enabling LAN or internet access, place it behind suitable authentication and transport security, and configure network access controls.
- Treat the files in `uploads/`, the ChromaDB directory, browser LocalStorage, and Ollama host as sensitive data.

## Lightweight Architecture

DocMind separates document ingestion, retrieval, and answer generation. It can run without a dedicated GPU: Ollama supports CPU inference, though response speed depends on the selected model, available memory, and CPU.

```mermaid
flowchart LR
    Browser["Browser UI<br/>Chat history and preferences in LocalStorage"]
    API["FastAPI application"]
    PDF["PDF text extraction<br/>PyMuPDF"]
    Embed["Ollama embedding model"]
    DB[("Persistent ChromaDB")]
    LLM["Selected Ollama chat model"]

    Browser -->|"PDF upload / question"| API
    API --> PDF
    PDF --> Embed
    Embed --> DB
    API -->|"Question embedding"| Embed
    DB -->|"Relevant chunks"| API
    API -->|"Context + bounded history"| LLM
    LLM -->|"Answer stream + sources"| Browser
```

The browser sends requests to FastAPI. The backend extracts PDF text, stores embeddings and document chunks in ChromaDB, retrieves relevant passages for each question, and asks the selected Ollama model to produce a grounded answer. The configured Ollama host may be on the same machine or elsewhere.

## Supported Documents and Limitations

| Document type | Status | Notes |
|---|---|---|
| Text-based PDF | Supported | Text is extracted page by page and split into overlapping chunks. |
| Scanned or image-only PDF | Not supported | OCR has not been implemented; the PDF must contain selectable text. |
| Other file types | Not supported | The upload interface and API currently accept PDF files only. |

**PDF-only is an important current limitation.** Scanned PDFs and image-only PDFs cannot be indexed until OCR support is implemented.

## Screenshots

No application screenshots are included yet. Add genuine captures of the running interface to [`assets/screenshots/`](assets/screenshots/), then uncomment the corresponding Markdown images below.

<!--
![DocMind dashboard](assets/screenshots/dashboard.png)
![DocMind document chat](assets/screenshots/chat.png)
-->

## Requirements and Prerequisites

| Requirement | Details |
|---|---|
| Python | Python 3.10 or newer |
| Ollama | Installed and reachable from the FastAPI application |
| Embedding model | An installed Ollama embedding model; default: `bge-m3` |
| Chat model | At least one installed Ollama chat model; default: `qwen3.5:0.8b` |
| Browser | A modern browser with JavaScript and LocalStorage enabled |
| GPU | Not required; CPU-only inference is supported, with speed dependent on model and hardware |
| Documents | Text-based PDF files only |

The model names above are defaults, not a fixed model catalogue. The chat interface discovers installed models from Ollama and allows you to choose one.

## Installation and Setup

### 1. Create a Python environment

From the project directory:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

On Windows, activate the environment with `.venv\Scripts\activate` and use `python -m pip` in place of `.venv/bin/python -m pip`.

### 2. Install and start Ollama

Install Ollama using the instructions for your operating system and make sure its service is running. Pull the default embedding and chat models:

```bash
ollama pull bge-m3
ollama pull qwen3.5:0.8b
ollama list
```

You can use a different locally installed chat model from the model selector in DocMind. Keep the embedding model available for indexing and retrieval.

### 3. Configure the application

The repository includes [`.env.example`](.env.example). Copy it to `.env` and adjust values if needed:

```bash
cp .env.example .env
```

The application does **not** automatically load `.env`. In a Bash-compatible shell, export its values before starting the server:

```bash
set -a
source .env
set +a
```

Alternatively, export the environment variables directly in your shell. Make sure `CHROMA_PATH` points to the database you intend to use. Relative `CHROMA_PATH` values are resolved from the project root, so the default `./chroma_db` continues using the database shipped in the project directory regardless of the server's working directory.

To reuse an existing ChromaDB database, set `CHROMA_PATH` to its exact directory and keep the intended `COLLECTION_NAME`. Starting with a different path creates or uses a different database.

### 4. Start DocMind

```bash
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
```

Open the application at <http://127.0.0.1:8000>. FastAPI's interactive API documentation is available at <http://127.0.0.1:8000/docs>.

For development, Uvicorn's `--reload` option can be added. Do not bind to `0.0.0.0` or expose this unauthenticated application to an untrusted network.

## Usage Guide

1. Start Ollama and the DocMind server.
2. Open the web application and select an installed chat model.
3. Upload a text-based PDF by dropping it into the upload area or browsing for it.
4. Wait for background indexing to finish. Progress is displayed in the interface.
5. Ask a question about the indexed documents. Follow-up questions use recent conversation context and trigger document retrieval again.
6. Review the answer and its source filename/page references. Chat history is stored in this browser.
7. Use the header controls to independently change the theme or switch between English and Persian.
8. Use the knowledge base list to refresh or remove an indexed document.

The REST API also supports JSON answers and streaming responses:

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Check Ollama and ChromaDB status |
| `GET` | `/api/models` | List locally installed Ollama models |
| `POST` | `/api/upload` | Upload a PDF for indexing |
| `GET` | `/api/jobs/{job_id}` | Read background indexing progress |
| `GET` | `/api/documents` | List indexed documents |
| `POST` | `/api/ask` | Retrieve context and return a JSON answer |
| `POST` | `/api/ask/stream` | Stream sources and answer tokens using SSE |
| `DELETE` | `/api/documents/{file_hash}` | Remove an indexed document and its chunks |

Example request:

```bash
curl -X POST http://127.0.0.1:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Summarize the main topics in this document.","top_k":5}'
```

Ask endpoints accept optional `history` (up to 12 user/assistant messages) and `model` fields. The requested model must be installed in the Ollama service. Retrieval uses the configured embedding model regardless of the selected chat model.

## Configuration

Environment variables are read by the application at startup. Values shown are the defaults from the current source and [`.env.example`](.env.example).

| Variable | Default | Description |
|---|---:|---|
| `CHROMA_PATH` | `./chroma_db` | Persistent ChromaDB directory; relative paths are resolved from the project root. |
| `COLLECTION_NAME` | `pdf_knowledge` | ChromaDB collection used for indexed PDF chunks. |
| `EMBED_MODEL` | `bge-m3` | Ollama model used to embed documents and retrieval queries. |
| `LLM_MODEL` | `qwen3.5:0.8b` | Default generation model for API requests without a `model`; the UI can select an installed model per request. |
| `CHUNK_SIZE` | `1000` | Maximum text chunk size used during ingestion. |
| `CHUNK_OVERLAP` | `150` | Overlap between adjacent text chunks. Must be less than `CHUNK_SIZE`. |
| `EMBED_BATCH_SIZE` | `16` | Number of chunks embedded per ingestion batch. |
| `TOP_K` | `5` | Default number of retrieved chunks; API requests may select 1–20. |
| `MAX_UPLOAD_MB` | `500` | Maximum PDF upload size in megabytes. |
| `OLLAMA_HOST` | Ollama SDK default | Optional Ollama service address supported by the Ollama Python client. |

Chat history, selected chat model, theme, and language preferences use browser LocalStorage; they are not environment variables.

## Technology Stack

| Component | Role |
|---|---|
| Python and FastAPI | Application API and web server |
| Uvicorn | ASGI server |
| PyMuPDF | Page-by-page text extraction from PDFs |
| Ollama Python client | Model discovery, embeddings, and answer generation |
| ChromaDB | Persistent vector storage and similarity retrieval |
| HTML, CSS, and JavaScript | Browser interface, streaming chat, and local preferences |

Python dependency ranges are maintained in [`requirements.txt`](requirements.txt).

## Testing

The lightweight pytest suite uses FastAPI's `TestClient`, mocks Ollama requests, and uses temporary ChromaDB storage without changing the project's `chroma_db/` or `uploads/`.

Install the development test dependency and run the suite:

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/pytest -v
```

## Current Limitations

- Only PDF files are accepted.
- OCR is not implemented; scanned and image-only PDFs cannot be indexed.
- Indexing job progress is held in memory and is lost when the server restarts. ChromaDB data persists; re-uploading a PDF allows indexing to resume from stored chunks.
- Chat history is stored in the browser's LocalStorage. It is not synchronized between browsers or devices and may be cleared by browser settings.
- The application has no built-in authentication or authorization.
- CPU-only inference works with Ollama, but latency and usable model size depend on the machine.

## Roadmap

The following are potential future improvements, not features currently provided:

- OCR support for scanned and image-only PDFs.
- Authentication and role-based access controls for shared deployments.
- More document formats and richer document preview.
- More robust job persistence and operational monitoring.
- Deployment guidance for secured multi-user environments.

## License

DocMind is open-source software licensed under the [MIT License](LICENSE). You are free to use, modify, and redistribute DocMind, including for commercial purposes, subject to the terms and conditions of the MIT License.

The project license applies to DocMind itself; it does not automatically apply to third-party dependencies, AI models, or external datasets. Those may be subject to separate license terms.
