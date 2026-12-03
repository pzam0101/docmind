# DocMind

A local-first FastAPI web application for PDF ingestion and question answering.

**Stack:** FastAPI · ChromaDB · Ollama · BGE-M3 · Qwen3.5:0.8b · PyMuPDF

## 1. Install

```bash
cd docmind
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Make sure Ollama models are available

```bash
ollama pull bge-m3
ollama pull qwen3.5:0.8b
ollama list
```

Ollama must be running and reachable at `http://localhost:11434`.

## 3. Reuse your existing ChromaDB database

The app defaults to `CHROMA_PATH=./chroma_db` and collection `pdf_knowledge`.
**Important:** run the app from the same working directory as your existing CLI app/database, or set `CHROMA_PATH` to the exact existing ChromaDB directory. Do not create a second empty database by accident.

Example if your existing database is `/data/AI_LLM/new_rag/docmind/chroma_db`:

```bash
export CHROMA_PATH=/data/AI_LLM/new_rag/docmind/chroma_db
```

If you want to keep a `.env` file, install `python-dotenv` and load it, or export the variables in your shell. This project intentionally avoids silently changing your database path.

## 4. Run

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Open:

- Web UI: http://localhost:8000
- API docs: http://localhost:8000/docs

For access from another machine on your LAN, use `http://YOUR_SERVER_IP:8000` and allow TCP/8000 in your firewall.

## Features

- Drag-and-drop PDF upload
- Background ingestion with live progress
- SHA-256 document identity
- Resumable indexing: re-upload the same PDF after interruption; already stored chunk indexes are skipped
- BGE-M3 embeddings stored in ChromaDB
- Semantic retrieval + answer generation with the selected Ollama model
- Conversational follow-ups with fresh document retrieval each turn
- Browser-local chat history with conversation titles and deletion
- Safe Markdown rendering for chat responses
- Dynamic selection of locally installed Ollama chat models
- Persistent light/dark theme and English/Persian UI preferences
- Source filename and page metadata
- List and delete indexed documents
- Health endpoint for Ollama/model configuration

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Ollama and collection health |
| GET | `/api/models` | List locally installed Ollama models |
| POST | `/api/upload` | Upload and index a PDF |
| GET | `/api/jobs/{job_id}` | Ingestion progress |
| GET | `/api/documents` | List indexed PDFs |
| POST | `/api/ask` | Ask a question |
| POST | `/api/ask/stream` | Ask a question and stream answer events (SSE) |
| DELETE | `/api/documents/{file_hash}` | Delete one document and its chunks |

Example question:

```bash
curl -X POST http://localhost:8000/api/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Summarize the main topics in this document.","top_k":5}'
```

Both ask endpoints accept optional `history` containing prior `user` and `assistant` messages. Chat history is stored in the browser's LocalStorage, not in ChromaDB or on the server.

For Server-Sent Events with incremental answer tokens:

```bash
curl -N -X POST http://localhost:8000/api/ask/stream \
  -H 'Content-Type: application/json' \
  -d '{"question":"Summarize the main topics in this document.","top_k":5}'
```

The stream emits a `sources` event, incremental `token` events, then `done` (or `error` if generation fails).

## Notes

- This version extracts selectable PDF text. Scanned/image-only PDFs need OCR; OCR is not included yet.
- Job progress is held in memory. ChromaDB data is persistent. If the server restarts during ingestion, upload the same PDF again to resume from saved chunks.
- Keep this app behind a trusted network or add authentication before exposing it to the public internet.
- Ollama thinking is enabled for answers. If a model returns thinking without answer text, DocMind retries final-answer generation without thinking. The UI streams only the final answer; private step-by-step reasoning is not sent to the browser.
- Answer generation uses a lower temperature (`0.2`) and `top_p` (`0.8`) to reduce randomness.
- The selected Ollama model is saved in browser LocalStorage and affects answer generation only; embeddings continue using `EMBED_MODEL`.
