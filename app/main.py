from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import STATIC_DIR
from app.core.windows_runtime import check_windows_vc_runtime


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    check_windows_vc_runtime()
    yield

app = FastAPI(
    title="DocMind",
    description=(
        "Upload PDFs, index them with BGE-M3 + ChromaDB, "
        "and ask questions with Ollama."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/")
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


app.include_router(api_router)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
