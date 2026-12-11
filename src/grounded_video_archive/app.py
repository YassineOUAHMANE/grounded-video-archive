from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse

from .archive import ArchiveStore, read_segments


PACKAGE_ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = next(
    (root for root in (PACKAGE_ROOT, Path.cwd()) if (root / "data" / "archive.json").is_file()),
    PACKAGE_ROOT,
)
DEFAULT_DATA = PROJECT_ROOT / "data" / "archive.json"
STATIC_DIR = PROJECT_ROOT / "static"


def create_app(database: str | Path = ":memory:", archive_path: str | Path = DEFAULT_DATA) -> FastAPI:
    store = ArchiveStore(database)
    loaded_count = store.load_segments(read_segments(archive_path))

    app = FastAPI(
        title="Grounded Video Archive",
        version="0.1.0",
        description="Timestamped lexical search with inspectable evidence and abstention.",
    )
    app.state.archive_store = store
    app.state.segment_count = loaded_count

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/healthz")
    def health():
        return {"status": "ok", "indexed_segments": app.state.segment_count}

    @app.get("/search")
    def search(
        query: str = Query(min_length=1, max_length=300),
        limit: int = Query(default=5, ge=1, le=50),
        abstain_below: float = Query(default=0.25, ge=0, le=1),
    ):
        try:
            results = store.search(query, limit=limit, abstain_below=abstain_below)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        grounded = bool(results)
        return {
            "query": query,
            "status": "grounded" if grounded else "abstain",
            "abstained": not grounded,
            "reason": None if grounded else "No segment met the lexical evidence threshold.",
            "results": [result.to_dict() for result in results],
        }

    return app


app = create_app(
    database=os.environ.get("ARCHIVE_DB", ":memory:"),
    archive_path=os.environ.get("ARCHIVE_DATA", str(DEFAULT_DATA)),
)
