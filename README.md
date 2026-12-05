<p align="center">
  <img src="app/static/favicon.svg" alt="DocMind logo" width="72" height="72">
</p>

<h1 align="center">DocMind</h1>

<p align="center">
  Simple / Private / Local
</p>
<p align="center">
  <img src="https://img.shields.io/badge/AI- Powered-7c3aed" alt="AI Powered">
  <img src="https://img.shields.io/badge/Privacy-Local-168b70" alt="Privacy Local">
  <img src="https://img.shields.io/badge/Hardware-CPU--Friendly-4267a5" alt="CPU Friendly">
  <img src="https://img.shields.io/badge/Format-PDF--Only-bb7a24" alt="PDF Only">
  <img src="https://img.shields.io/badge/RAG-Enabled-0e7490" alt="RAG Enabled">
</p>

DocMind is a self-hostable, AI-powered document assistant that transforms text-based PDF documents into searchable knowledge. It extracts and chunks document content, generates embeddings using BGE-M3, and stores them in ChromaDB for persistent semantic search. When users ask questions, DocMind retrieves relevant passages from the knowledge base and uses them as context to generate accurate, document-grounded answers through an integrated chat model.

## Contents

- [Project overview](#project-overview)
- [Key features](#key-features)
- [Screenshots](#screenshots)
- [Demo](#demo)
- [Installation and usage](#installation-and-usage)
- [Windows installation](#windows-installation)
- [Use cases](#use-cases)
- [Architecture](#architecture)
- [Performance and resource requirements](#performance-and-resource-requirements)
- [API](#api)
- [Testing](#testing)
- [Limitations and privacy](#limitations-and-privacy)
- [License](#license)

## Project overview

DocMind provides a browser interface and FastAPI backend for building a searchable knowledge base from PDFs. The backend is a modular monolith: `app/api/` handles HTTP routes, `app/services/` contains document, embedding, retrieval, and LLM operations, `app/schemas/` defines request and response models, `app/core/` holds configuration, and `app/static/` contains the HTML, CSS, and JavaScript frontend. The root `main.py` exposes the ASGI application.

The main components are FastAPI, PyMuPDF, Ollama, and ChromaDB. Ollama provides both the document/query embeddings and chat completions; ChromaDB persists the indexed chunks and their source metadata.

## Key features

- Upload PDFs by selecting a file or dragging it into the upload area. Indexing runs as a background task and reports progress.
- Extract selectable text page by page, split it into overlapping chunks, and retain page information for source references.
- Retrieve relevant chunks from ChromaDB and include their filenames and pages with answers.
- Stream answers as they are generated, or use the JSON answer endpoint.
- Discover installed Ollama chat models and select a model in the interface. The embedding model is configured separately.
- Keep multiple conversations in browser LocalStorage, including recent context for follow-up questions.
- Copy responses; view available token and response-time metrics; stop generation; and regenerate the latest answer.
- Cancel PDF uploads or indexing jobs. Cancellation removes chunks created by the cancelled job without removing records that were already indexed.
- Switch between English and Persian, with right-to-left layout for Persian, and between light and dark themes.
- List and remove indexed documents. Removing a document deletes its ChromaDB records; it does not delete the original PDF from `uploads/`.

## Screenshots

These screenshots are captures of the running DocMind interface.

![DocMind answering a question about SSH password authentication](assets/screenshots/CIS_SSH_screenshot.jpg)

_SSH example: an answer about SSH password authentication with source references._

![DocMind answering a question about OWASP AI security risks](assets/screenshots/OWASP_AI_screenshot.jpg)

_OWASP example: PDF indexing progress and a document-based answer about AI security considerations._

![DocMind answering a question about Alice in Wonderland](assets/screenshots/Wonderland_screenshot.jpg)

_Book example: an answer about Alice in Wonderland with citations to the indexed document._

## Demo

[Open or download the DocMind demo video](assets/videos/DEMO_USAGE_X2.mkv). The supplied recording is played at **2× speed**.

![Animated preview of the DocMind demo, played at 2× speed](assets/videos/DEMO_USAGE_X2.gif)

## Installation and usage

### Prerequisites

- Python **3.11 or newer** is the recommended installation target. The repository does not declare a formal `requires-python` minimum; dependency versions in `requirements.txt` are unpinned.
- [Ollama](https://ollama.com/download/) installed and reachable by the application.
- A modern browser with JavaScript and LocalStorage enabled.

The default embedding model is `bge-m3`; the default chat model is `qwen3.5:0.8b`. Pull both into the Ollama service that DocMind will use:

```bash
ollama pull bge-m3
ollama pull qwen3.5:0.8b
ollama list
```

If Ollama is not already running as a service, start it in a separate terminal with `ollama serve`.

### Linux and macOS

Clone the repository, then change into its directory:

```bash
git clone https://github.com/pzam0101/docmind.git
cd docmind
```

Run the remaining commands from the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Optional: DocMind works out of the box with its default configuration. If you want to customize settings, copy .env.example to .env, update the desired values, and load them before starting DocMind.

```bash
cp .env.example .env
set -a
source .env
set +a
```

The application reads environment variables at startup; it does **not** load `.env` files itself. See [Configuration](#configuration) for the available settings and the sample-file `TOP_K` value.

Start the application from the project root:

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>. FastAPI's interactive API documentation is at <http://127.0.0.1:8000/docs>.

### Basic usage

1. Start Ollama and DocMind.
2. Select an installed chat model in the interface.
3. Upload a text-based PDF.
4. Wait for extraction and indexing to finish; progress appears in the upload panel.
5. Ask a question about the indexed documents, or ask a follow-up.
6. Review the answer and its source filename/page references. Available usage metrics appear in the response information control; unavailable token counts are shown as `N/A`.
7. Use the document list to review or remove indexed documents.

## Windows installation

The Python application uses cross-platform Python packages and project-relative paths. Windows startup checks the installed Visual C++ runtime before ChromaDB begins work and reports an actionable error if it is too old. Use 64-bit Python 3.11 or newer and an Ollama version supported on your Windows system.

1. Install Git, 64-bit Python 3.11 or newer, Ollama for Windows, and the latest Microsoft Visual C++ 2015-2022 Redistributable (x64). ChromaDB's native vector index depends on this runtime; versions older than 14.44.35211 can terminate Python during vector writes. Install or update it from <https://aka.ms/vs/17/release/vc_redist.x64.exe>, restart Windows if the installer requests it, then restart any open terminals. Open PowerShell and clone the repository:

   ```powershell
   git clone https://github.com/pzam0101/docmind.git
   Set-Location docmind
   ```

2. Confirm Python is available and 64-bit:

   ```powershell
   py -3 --version
   py -3 -c "import struct; print(struct.calcsize('P') * 8)"
   ```

3. From the project root, create a virtual environment and install the dependencies:

   ```powershell
   py -3 -m venv .venv
   .\.venv\Scripts\python.exe --version
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   Confirm the created environment reports Python 3.11 or newer and the architecture check prints `64`.

4. Start or verify Ollama, then download the default models:

   ```powershell
   ollama pull bge-m3
   ollama pull qwen3.5:0.8b
   ollama list
   ```

   If Ollama is not already running, start `ollama serve` in another PowerShell window.

5. Optional – Custom Configuration: DocMind works out of the box using its default settings. If you want to override them, you can set environment variables in PowerShell before launching DocMind. These settings apply only to the current PowerShell session.

   ```powershell
   $env:CHROMA_PATH = (Join-Path $PWD "chroma_db")
   $env:COLLECTION_NAME = "pdf_knowledge"
   $env:EMBED_MODEL = "bge-m3"
   $env:LLM_MODEL = "qwen3.5:0.8b"
   # Set this only if Ollama is not at its default address.
   $env:OLLAMA_HOST = "http://localhost:11434"
   ```

6. Start the server from the project root:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
   ```

   Visit <http://127.0.0.1:8000>. If a dependency has no compatible wheel for the selected Python version, use a Python version supported by that dependency or run DocMind in a compatible Linux environment such as WSL.

## Use cases

- Upload internal policies or private manuals and ask questions against their contents.
- Search technical guides, configuration manuals, and operational documentation.
- Study books, course materials, and research papers by asking for summaries or explanations.
- Compare information across indexed documents and request conclusions grounded in the retrieved passages.
- Find information in lengthy PDFs without manually searching page by page.

Answers are generated from retrieved document context, but they can still be incomplete or incorrect. Check the displayed source references and original documents, especially for consequential decisions.

## Architecture

```mermaid
flowchart LR
    Browser["Browser UI<br/>Chat history and preferences in LocalStorage"]
    API["FastAPI application"]
    PDF["PDF text extraction<br/>PyMuPDF"]
    Chunks["Page-aware text chunks"]
    Embed["Ollama embedding model"]
    DB[("Persistent ChromaDB")]
    LLM["Selected Ollama chat model"]

    Browser -->|"PDF upload"| API
    API --> PDF --> Chunks --> Embed --> DB
    Browser -->|"Question and recent history"| API
    API -->|"Query embedding"| Embed
    Embed --> API
    API -->|"Similarity search"| DB
    DB -->|"Relevant chunks and source metadata"| API
    API -->|"Question, history, and retrieved context"| LLM
    LLM -->|"Answer stream or JSON response"| API
    API -->|"Answer and source references"| Browser
```

Uploaded PDFs are stored in the project's `uploads/` directory. ChromaDB stores chunk text, embeddings, and source metadata under `CHROMA_PATH`, which defaults to the project-root `chroma_db/` directory. The frontend is served by FastAPI from `app/static/`; its CSS and JavaScript are served under `/static/`.

## Performance and resource requirements

DocMind is a small FastAPI application with a plain HTML/CSS/JavaScript frontend; it does not require a separate frontend build system. A dedicated GPU is not required when Ollama and the selected models support CPU inference. GPU acceleration is optional. Generation and embedding speed, as well as usable model size, depend on the chosen Ollama models and available hardware and memory. No performance benchmarks are provided.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Report Ollama connectivity, configured model availability, and ChromaDB collection status |
| `GET` | `/api/models` | List models available from Ollama |
| `POST` | `/api/upload` | Upload a PDF and start background indexing |
| `GET` | `/api/jobs/{job_id}` | Read indexing progress |
| `DELETE` | `/api/jobs/{job_id}` | Request cancellation of an upload or indexing job |
| `GET` | `/api/documents` | List indexed documents |
| `DELETE` | `/api/documents/{file_hash}` | Remove an indexed document and its chunks |
| `POST` | `/api/ask` | Return an answer and sources as JSON |
| `POST` | `/api/ask/stream` | Stream sources and answer events using Server-Sent Events |

## Configuration

Settings are read from process environment variables when the application starts. Relative `CHROMA_PATH` values are resolved from the project root. `UPLOAD_DIR` is fixed to the project's `uploads/` directory and is not an environment-variable setting.

| Variable | Application default | Description |
|---|---:|---|
| `CHROMA_PATH` | `./chroma_db` | Persistent ChromaDB directory. |
| `COLLECTION_NAME` | `pdf_knowledge` | ChromaDB collection name. |
| `EMBED_MODEL` | `bge-m3` | Ollama model used for document and question embeddings. |
| `LLM_MODEL` | `qwen3.5:0.8b` | Default Ollama chat model for API requests without a model selection. |
| `CHUNK_SIZE` | `1000` | Maximum text length per chunk. |
| `CHUNK_OVERLAP` | `150` | Overlap between adjacent chunks; must be smaller than `CHUNK_SIZE`. |
| `EMBED_BATCH_SIZE` | `16` | Chunks embedded in one ingestion batch. |
| `TOP_K` | `5` | Default number of chunks retrieved. API requests can specify 1–20. |
| `MAX_UPLOAD_MB` | `500` | Maximum accepted PDF upload size in megabytes. |
| `OLLAMA_HOST` | Ollama client default | Optional host setting read by the Ollama Python client; the sample `.env.example` notes the default local address. |

The application does not load `.env` automatically. `.env.example` is a reference file; if you use it, export its values yourself. It sets `TOP_K=7`, which overrides the application default of `5` when that sample is loaded.

The chat model can also be chosen from the models reported by Ollama in the frontend. The embedding model remains controlled by `EMBED_MODEL`.

## Testing

The pytest suite uses FastAPI's `TestClient`, mocks Ollama requests, and uses temporary ChromaDB storage. It does not need a running Ollama service and does not use the project's persistent database or uploaded documents.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

On Windows, run the same commands through the virtual-environment interpreter:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -v
```

## Limitations and privacy

- DocMind accepts PDF files only. It extracts selectable text; OCR for scanned or image-only PDFs is not implemented.
- Indexing job state is held in memory and is lost when the server restarts. Completed vectors persist in ChromaDB; uploading the same PDF again can resume indexing from chunks already present.
- Chat history and appearance/model preferences are stored in browser LocalStorage, not in a server-side conversation database.
- The application has no built-in authentication or authorization. Binding to `127.0.0.1` limits the web server to the local machine; do not expose it directly to an untrusted network.

By default, uploaded files are stored under `uploads/`, and indexed text, vectors, and metadata are stored in the project-root `chroma_db/` directory. Embedding and answer-generation requests go to the Ollama host configured for the Python client. With Ollama and models configured for local inference, these requests stay on that host. A remote Ollama host or cloud-backed model can transmit document text or retrieved context outside the machine. Privacy therefore depends on the Ollama endpoint and model configuration; DocMind does not guarantee that data never leaves your machine.

## License

DocMind is open-source software licensed under the [MIT License](LICENSE). You may use, modify, and redistribute DocMind, including for commercial purposes, subject to the license terms. The project license does not automatically apply to third-party dependencies, AI models, or external datasets; check their individual terms.

## Conclusion

DocMind is a practical document-based assistant built around PDF text extraction, ChromaDB retrieval, and Ollama. It can run without a dedicated GPU when the selected models support CPU inference; actual speed and resource use depend on the model and machine.
