"""MarkdownStore connection context and initialization."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from ihealth.config import settings
from ihealth.db.markdown_store import MarkdownStore


async def get_db() -> AsyncGenerator[MarkdownStore, None]:
    """FastAPI dependency that yields a MarkdownStore."""
    yield MarkdownStore(settings.data_dir)


@asynccontextmanager
async def db_context() -> AsyncGenerator[MarkdownStore, None]:
    """Async context manager for use outside FastAPI dependency injection."""
    yield MarkdownStore(settings.data_dir)


async def init_db() -> None:
    """Initialize storage: create data directory and starter files."""
    MarkdownStore(settings.data_dir)
