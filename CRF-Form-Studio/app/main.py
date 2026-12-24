from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .database import ensure_indexes
from .routers import ai, records, stats, templates

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(title=config.APP_TITLE, version=config.APP_VERSION)


@app.on_event("startup")
def on_startup() -> None:
    ensure_indexes()


app.include_router(templates.router)
app.include_router(records.router)
app.include_router(stats.router)
app.include_router(ai.router)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health", tags=["系统"])
def health():
    return {"status": "ok", "app": config.APP_TITLE, "version": config.APP_VERSION}
