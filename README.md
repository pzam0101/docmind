<p align="center">
  <img src="app/static/favicon.svg" alt="DocMind logo" width="72" height="72">
</p>

<h1 align="center">DocMind</h1>

<p align="center">
  Simple / Private / Local
</p>
<p align="center">
  <img src="https://img.shields.io/badge/AI- Powered-7c3aed" alt="AI Powered">
  <img src="https://img.shields.io/badge/Processing-Local-168b70" alt="Local document processing">
  <img src="https://img.shields.io/badge/Hardware-CPU--Friendly-4267a5" alt="CPU Friendly">
  <img src="https://img.shields.io/badge/Format-Multi--Format-bb7a24" alt="Multi-format documents">
  <img src="https://img.shields.io/badge/RAG-Enabled-0e7490" alt="RAG Enabled">
</p>

DocMind is a self-hostable document assistant that converts supported local files into searchable text. It chunks the extracted content, generates embeddings using Ollama, and stores them in ChromaDB for persistent semantic search. When users ask questions, DocMind retrieves relevant passages and sends them as context to the configured Ollama chat model.

## Contents

- [Quick start with Docker](#quick-start-with-docker-recommended)
- [Docker deployment guide](DOCKER.md)

- [Project overview](#project-overview)
- [Key features](#key-features)
- [Screenshots](#screenshots)
- [Demo](#demo)
- [Installation and usage](#installation-and-usage)
- [Windows installation](#windows-installation)
- [Troubleshooting Python installations](#troubleshooting-python-installations)
- [Use cases](#use-cases)
- [Architecture](#architecture)
- [Performance and resource requirements](#performance-and-resource-requirements)
- [API](#api)
- [Testing](#testing)
- [Limitations and privacy](#limitations-and-privacy)
- [License](#license)



## Quick start with Docker (recommended)

Docker Compose runs DocMind, Ollama, and the embedded ChromaDB storage. You do not need to install Python, Ollama, ChromaDB, or the project dependencies on your host; only Docker Engine and Docker Compose v2 are required.

```bash
git clone https://github.com/pzam0101/docmind.git
cd docmind
docker compose up -d --build
```

Open [http://localhost:8000](http://localhost:8000). On first startup, Ollama downloads the default `bge-m3` embedding model and `qwen3.5:0.8b` chat model. This may take several minutes and requires internet access. Models, uploaded documents, and the ChromaDB index are stored in persistent Docker volumes.

Useful commands:

```bash
docker compose logs -f docmind ollama-init
docker compose ps
docker compose down
```

For configuration, optional NVIDIA GPU support, persistent-data details, and troubleshooting, see **[DOCKER.md](DOCKER.md)**. The default setup uses CPU inference; NVIDIA Container Toolkit is required on the host only if you enable the GPU override.

## Project overview

DocMind provides a browser interface and FastAPI backend for building a searchable knowledge base from documents. The backend is a modular monolith: `app/api/` handles HTTP routes, `app/services/` contains conversion, chunking, embedding, retrieval, and LLM operations, `app/schemas/` defines request and response models, `app/core/` holds configuration, and `app/static/` contains the HTML, CSS, and JavaScript frontend. The root `main.py` exposes the ASGI application.

The main components are FastAPI, Microsoft MarkItDown, PyMuPDF, Ollama, and ChromaDB. MarkItDown converts supported local files to Markdown; PDFs are converted a page at a time to preserve page citations. Ollama provides both document/query embeddings and chat completions; ChromaDB persists indexed chunks and their source metadata.

## Key features

- Upload supported documents by selecting a file or dragging it into the upload area. Indexing runs as a background task and reports progress.
- Convert PDFs, Word documents, presentations, spreadsheets, CSV, HTML, JSON, XML, ZIP files, and supported image metadata to Markdown/text.
- Split extracted text into overlapping chunks and retain the original filename and document type, along with page, sheet, or slide location when available.
- Retrieve relevant chunks from ChromaDB and cite the original filename and available source location.
- Stream answers as they are generated, or use the JSON answer endpoint.
- Discover installed Ollama chat models and select a model in the interface. The embedding model is configured separately.
- Keep multiple conversations in browser LocalStorage, including recent context for follow-up questions.
- Copy responses; view available token and response-time metrics; stop generation; and regenerate the latest answer.
- Cancel uploads or indexing jobs. Cancellation removes chunks created by the cancelled job without removing records that were already indexed.
- Switch between English and Persian, with right-to-left layout for Persian, and between light and dark themes.
- List and remove indexed documents. Removing a document deletes its ChromaDB records; it does not delete the original file from `uploads/`.

### Supported formats

- PDF: selectable text, with page references preserved. Scanned PDFs are not OCR'd.
- Word `.docx`, PowerPoint `.pptx`, Excel `.xlsx`, and `.csv`.
- HTML `.html` / `.htm`, JSON `.json`, XML `.xml`, and ZIP `.zip` archives.
- JPEG `.jpg` / `.jpeg` and PNG `.png` metadata when local ExifTool is installed and configured. Image text recognition and captioning are not enabled.

MarkItDown's optional PDF, DOCX, PPTX, and XLSX dependencies are installed through the requirements file. The remaining listed text/archive formats use MarkItDown's base converters. Other MarkItDown-supported formats are not enabled by DocMind's upload allowlist.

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

- Install [Python](https://www.python.org/downloads/). Python **3.12 is recommended**, not mandatory. Python 3.11–3.13 may work, but the project does not declare or test a complete Python-version support matrix; compatibility depends on resolved dependency versions and available platform wheels.
- [Ollama](https://ollama.com/download/) installed and reachable by the application.
- A modern browser with JavaScript and LocalStorage enabled.
- Optional: local [ExifTool](https://exiftool.org/) for extracting image metadata. Images are not OCR'd or captioned.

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

Create a virtual environment using Python 3.12, then install the dependencies. Replace `python3.12` with the interpreter you have installed if using Python 3.11 or 3.13:

```bash
python3 --version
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
3. Upload a supported document.
4. Wait for extraction and indexing to finish; progress appears in the upload panel.
5. Ask a question about the indexed documents, or ask a follow-up.
6. Review the answer and its source filename and available page, sheet, or slide references. Available usage metrics appear in the response information control; unavailable token counts are shown as `N/A`.
7. Use the document list to review or remove indexed documents.

## Windows installation

The Python application uses cross-platform Python packages and project-relative paths. Windows startup checks the installed Visual C++ runtime before ChromaDB begins work and reports an actionable error if it is too old. Python 3.12 is recommended but not required; Python 3.11–3.13 may work depending on dependency wheel availability. Use 64-bit Python and an Ollama version supported on your Windows system.

1. Install [Git](https://git-scm.com/downloads), 64-bit [Python](https://www.python.org/downloads/windows/) (3.12 recommended), [Ollama](https://ollama.com/download/) for Windows, and the latest Microsoft Visual C++ 2015-2022 Redistributable (x64). ChromaDB's native vector index depends on this runtime; versions older than 14.44.35211 can terminate Python during vector writes. Install or update it from <https://aka.ms/vs/17/release/vc_redist.x64.exe>, restart Windows if the installer requests it, then restart any open terminals. Open PowerShell and clone the repository:

   ```powershell
   git clone https://github.com/pzam0101/docmind.git
   Set-Location docmind
   ```

2. Confirm Python is available and 64-bit:

   ```powershell
   py -3.12 --version
   py -3.12 -c "import struct; print(struct.calcsize('P') * 8)"
   ```

3. From the project root, create a virtual environment and install the dependencies:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\python.exe --version
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

   To use another installed version such as Python 3.11 or 3.13, replace `-3.12` with that version. Confirm the environment's version and that the architecture check prints `64`.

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

   Visit <http://127.0.0.1:8000>.

## Troubleshooting Python installations

If installing dependencies fails around NumPy or ChromaDB, the selected Python version or platform may not have a compatible prebuilt wheel for the package version pip resolved. Pip may then try to compile NumPy from source, which requires native build tools. ChromaDB depends on NumPy, so a NumPy installation failure also prevents ChromaDB from installing.

Python 3.12 is a practical fallback, not a requirement. To recreate only the local virtual environment, first deactivate it and close programs using it:

Linux/macOS (from the repository root):

```bash
deactivate 2>/dev/null || true
rm -r .venv
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Windows PowerShell (from the repository root):

```powershell
Remove-Item -LiteralPath .\.venv -Recurse -Force
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

These commands remove only `.venv`; they do not delete uploaded documents or ChromaDB data. `requirements.txt` uses minimum dependency versions with no upper bounds or Python-version markers. No dependency pins were added for this integration; if the same failure continues, check the full pip error and the dependency's wheel availability for your interpreter and operating system.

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
    Convert["Local MarkItDown conversion<br/>plugins disabled"]
    PDF["PDF page handling<br/>PyMuPDF"]
    Chunks["Text chunks<br/>page/sheet/slide metadata"]
    Embed["Ollama embedding model"]
    DB[("Persistent ChromaDB")]
    LLM["Selected Ollama chat model"]

    Browser -->|"Document upload"| API
    API -->|"Validate extension and content"| Convert
    Convert -->|"PDF pages"| PDF
    Convert -->|"Other supported files"| Chunks
    PDF --> Chunks --> Embed --> DB
    Browser -->|"Question and recent history"| API
    API -->|"Query embedding"| Embed
    Embed --> API
    API -->|"Similarity search"| DB
    DB -->|"Relevant chunks and source metadata"| API
    API -->|"Question, history, and retrieved context"| LLM
    LLM -->|"Answer stream or JSON response"| API
    API -->|"Answer and source references"| Browser
```

Uploaded source files are stored in the project's `uploads/` directory. MarkItDown is called only with local file paths, with plugins disabled and no remote LLM or document-service client configured. ChromaDB stores extracted chunk text, embeddings, original filename/type, and available source-location metadata under `CHROMA_PATH`, which defaults to the project-root `chroma_db/` directory. The frontend is served by FastAPI from `app/static/`; its CSS and JavaScript are served under `/static/`.

## Performance and resource requirements

DocMind is a small FastAPI application with a plain HTML/CSS/JavaScript frontend; it does not require a separate frontend build system. A dedicated GPU is not required when Ollama and the selected models support CPU inference. GPU acceleration is optional. Generation and embedding speed, as well as usable model size, depend on the chosen Ollama models and available hardware and memory. No performance benchmarks are provided.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Report Ollama connectivity, configured model availability, and ChromaDB collection status |
| `GET` | `/api/models` | List models available from Ollama |
| `POST` | `/api/upload` | Upload a supported document and start background indexing |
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
| `MAX_UPLOAD_MB` | `500` | Maximum accepted document upload size in megabytes. |
| `GENERATION_MAX_TOKENS` | `10000` | Maximum Ollama output tokens per answer. This is a cap, not a guarantee that every prompt/model context can use the full amount. |
| `OLLAMA_STREAM_TIMEOUT_SECONDS` | `0` (disabled) | Optional HTTPX timeout for streamed Ollama requests. Set a positive number of seconds to enable it; the timeout applies to network inactivity, not total generation duration. |
| `OLLAMA_HOST` | Ollama client default | Optional host setting read by the Ollama Python client. Keep it on a local Ollama instance for local-only inference. |
| `EXIFTOOL_PATH` | Detected from `PATH` when available | Optional path to local ExifTool; required to extract metadata from JPEG and PNG uploads. |

The application does not load `.env` automatically. `.env.example` is a reference file; if you use it, export its values yourself. It sets `TOP_K=7`, which overrides the application default of `5` when that sample is loaded.

The chat model can also be chosen from the models reported by Ollama in the frontend. The embedding model remains controlled by `EMBED_MODEL`.

DocMind disables Qwen thinking mode for answer generation and keeps Ollama's model-defined context window unchanged; it does not force a larger `num_ctx` value. Prompts can include up to 12 history messages and 20 retrieved chunks, so very long conversations or small-context models may still reach their context limit. Ollama's `done_reason` is checked and a response that reaches its output limit is reported as incomplete rather than successful. Reduce request `top_k` or conversation history, or use a model with a suitable context window if this occurs. Longer generation is allowed by default because the stream timeout is disabled; set `OLLAMA_STREAM_TIMEOUT_SECONDS` only when a finite network-inactivity timeout is desired.

## Testing

The pytest suite uses FastAPI's `TestClient`, mocks Ollama requests, converts small documents locally, and uses temporary ChromaDB storage. It does not need a running Ollama service and does not use the project's persistent database or uploaded documents.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -v
```

On Windows, run the same commands through the virtual-environment interpreter:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -v
```

The browser stream parser also has dependency-free tests using Node.js 18 or newer:

```bash
node --test tests/test_sse_parser.js
```

## Limitations and privacy

- DocMind accepts only the extensions listed above. Conversion quality depends on the source file and the format-specific MarkItDown converter. Unsupported, malformed, encrypted, or text-free files may fail conversion.
- Scanned PDFs and image OCR are not supported. Images can contribute ExifTool metadata only; without metadata they may yield no searchable text. ZIP processing is subject to MarkItDown archive size, entry-count, and nesting limits.
- Indexing job state is held in memory and is lost when the server restarts. Completed vectors persist in ChromaDB; uploading the same PDF again can resume indexing from chunks already present.
- Chat history and appearance/model preferences are stored in browser LocalStorage, not in a server-side conversation database.
- The application has no built-in authentication or authorization. Binding to `127.0.0.1` limits the web server to the local machine; do not expose it directly to an untrusted network.

By default, uploaded files are stored under `uploads/`, and indexed text, vectors, and metadata are stored in the project-root `chroma_db/` directory. Document conversion itself runs locally through MarkItDown and local ExifTool when configured; DocMind does not configure MarkItDown plugins, Azure converters, remote image captioning, or OCR. Embedding and answer-generation requests go to the Ollama host configured for the Python client. Keep Ollama on the local machine to keep document text and retrieved context on that machine; setting `OLLAMA_HOST` to a remote host can transmit that content outside it. The web application has no built-in authentication.

## Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) before submitting a Pull Request.

## License

DocMind is open-source software licensed under the [MIT License](LICENSE). You may use, modify, and redistribute DocMind, including for commercial purposes, subject to the license terms. The project license does not automatically apply to third-party dependencies, AI models, or external datasets; check their individual terms.

## Conclusion

DocMind is a practical multi-format document assistant built around local MarkItDown conversion, ChromaDB retrieval, and Ollama. It can run without a dedicated GPU when the selected models support CPU inference; actual speed and resource use depend on the model and machine.
