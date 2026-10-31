"""Builds the FastAPI app. Tests call create_app() with a temporary DB and a fixed clock."""

import os

from fastapi import FastAPI

from src.clock import Clock, utc_now
from src.db import init_db
from src.routes import orders, pages, restaurants, tracking
from src.routes.error_handlers import register_error_handlers

DEFAULT_DB_PATH = "minidash.db"


def create_app(db_path: str | None = None, clock: Clock = utc_now) -> FastAPI:
    db_path = db_path or os.environ.get("MINIDASH_DB", DEFAULT_DB_PATH)
    init_db(db_path)

    app = FastAPI(title="MiniDash")
    app.state.db_path = db_path
    app.state.clock = clock
    register_error_handlers(app)
    app.include_router(restaurants.router)
    app.include_router(orders.router)
    app.include_router(tracking.router)
    app.include_router(pages.router)
    return app
