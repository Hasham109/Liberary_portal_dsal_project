"""FastAPI application entry point for the UET Library Management System."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import (
    is_initial_seeded,
    load_library_from_db,
    mark_initial_seeded,
    seed_sample_data_db,
)
from app.routes import DEFAULT_CSV_PATH, router


DEFAULT_DB_PATH = (
    Path("/tmp/library.db")
    if os.getenv("VERCEL")
    else Path(__file__).resolve().parent.parent / "data" / "library.db"
)


def create_app(db_path: str | Path | None = None) -> FastAPI:
    """Create the FastAPI app and rebuild in-memory DSA indexes from SQLite."""
    resolved_db = str(
        db_path or os.getenv("DATABASE_PATH") or DEFAULT_DB_PATH
    )

    application = FastAPI(
        title="UET Library Management System API",
        version="1.0.0",
        description="Backend API powered by custom Python AVL Tree, Hash Tables, and SQLite.",
    )

    allowed_origins_raw = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )
    allowed_origins = [
        origin.strip() for origin in allowed_origins_raw.split(",") if origin.strip()
    ]

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    library = load_library_from_db(resolved_db)
    if os.getenv("VERCEL") and not is_initial_seeded(resolved_db):
        seed_sample_data_db(resolved_db, library, DEFAULT_CSV_PATH)
        mark_initial_seeded(resolved_db)

    application.state.db_path = resolved_db
    application.state.library = library
    application.include_router(router)
    return application


app = create_app()
