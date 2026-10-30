"""Shared FastAPI dependencies: a DB connection per request, the app clock, and id path params."""

import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Path, Request

from src.clock import Clock
from src.db import connect
from src.models import MAX_ID


def get_conn(request: Request) -> Iterator[sqlite3.Connection]:
    conn = connect(request.app.state.db_path)
    try:
        yield conn
    finally:
        conn.close()


def get_clock(request: Request) -> Clock:
    return request.app.state.clock


Conn = Annotated[sqlite3.Connection, Depends(get_conn)]
AppClock = Annotated[Clock, Depends(get_clock)]
IdPath = Annotated[int, Path(ge=1, le=MAX_ID)]
