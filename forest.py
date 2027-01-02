"""Single-user loopback server. Original captures are append-only."""

import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ai_desk import router as ai_router
from dashboard import router as dashboard_router
from entities import router as entity_router
from execution_state import router as execution_router
from handoff_delivery import router as delivery_router
from handoff_preview import router as handoff_router
from handoff_returns import router as returns_router
from interpretations import router as interpretation_router
from interruptions import router as interruption_router
from knowledge import router
from linked_knowledge import router as linked_router
from projects import router as project_router
from readiness import router as readiness_router
from scope import router as scope_router
from sessions import router as session_router
from sources import router as source_router
from tasks import router as task_router


class Submission(BaseModel):
    id: UUID
    text: str = Field(min_length=1, max_length=50000)


class Capture(Submission):
    created_at: datetime
    origin: str


def connect(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=1)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            db.executescript("""
                BEGIN IMMEDIATE;
                CREATE TABLE IF NOT EXISTS captures (
                    id TEXT PRIMARY KEY, text TEXT NOT NULL,
                    created_at TEXT NOT NULL, origin TEXT NOT NULL
                );
                PRAGMA user_version=1;
                COMMIT;
            """)
        elif version != 1:
            raise sqlite3.DatabaseError("Unsupported database version")
        return db
    except Exception:
        db.close()
        raise


def create_app(path: Path):
    api = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    api.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @api.middleware("http")
    async def local_only(request: Request, call_next):
        origin = request.headers.get("origin")
        if (origin and origin != str(request.base_url).rstrip("/")) or (
            request.url.path.startswith("/api/")
            and request.headers.get("x-forest") != "1"
        ):
            return JSONResponse({"detail": "forbidden"}, status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        return response

    @api.exception_handler(sqlite3.Error)
    @api.exception_handler(OSError)
    async def storage_error(request, exc):
        return JSONResponse({"detail": "storage_unavailable"}, status_code=503)

    @api.get("/api/captures")
    def inbox() -> list[Capture]:
        with closing(connect(path)) as db:
            return [
                Capture(**row)
                for row in db.execute("SELECT * FROM captures ORDER BY rowid DESC")
            ]

    @api.post("/api/captures")
    def save(item: Submission) -> Capture:
        if not item.text.strip():
            raise HTTPException(422, "blank")
        with closing(connect(path)) as db, db:
            db.execute(
                "INSERT INTO captures(id,text,created_at,origin) VALUES(?,?,?,?) ON CONFLICT(id) DO NOTHING",
                (
                    str(item.id),
                    item.text,
                    datetime.now(UTC).isoformat(),
                    "quick_capture",
                ),
            )
            row = db.execute(
                "SELECT * FROM captures WHERE id=?", (str(item.id),)
            ).fetchone()
            if row["text"] != item.text:
                raise HTTPException(409, "id_conflict")
            return Capture(**row)

    api.include_router(ai_router(lambda: connect(path)))
    api.include_router(interpretation_router(lambda: connect(path)))
    api.include_router(entity_router(lambda: connect(path)))
    api.include_router(interruption_router(lambda: connect(path)))
    api.include_router(router(lambda: connect(path)))
    api.include_router(linked_router(lambda: connect(path)))
    api.include_router(execution_router(lambda: connect(path)))
    api.include_router(dashboard_router(lambda: connect(path)))
    api.include_router(returns_router(lambda: connect(path)))
    api.include_router(delivery_router(lambda: connect(path)))
    api.include_router(handoff_router(lambda: connect(path)))
    api.include_router(readiness_router(lambda: connect(path)))
    api.include_router(session_router(lambda: connect(path)))
    api.include_router(source_router(lambda: connect(path)))
    api.include_router(scope_router(lambda: connect(path)))
    api.include_router(project_router(lambda: connect(path)))
    api.include_router(task_router(lambda: connect(path)))
    api.mount(
        "/",
        StaticFiles(
            directory=Path(__file__).parent / "dist", html=True, check_dir=False
        ),
    )
    return api


app = create_app(
    Path(os.getenv("FOREST_DATA_DIR", Path.home() / ".forest")) / "inbox.sqlite3"
)
