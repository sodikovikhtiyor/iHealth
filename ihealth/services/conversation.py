"""Chat orchestration and history management."""
from __future__ import annotations

from typing import Optional

import aiosqlite

from ihealth.agent.brain import agent
from ihealth.db import repository as repo


async def chat(
    message: str,
    db: aiosqlite.Connection,
    interface: str = "cli",
    stream: bool = False,
):
    """
    Send a message to the health agent.
    If stream=True, returns an async generator of text chunks.
    Otherwise returns the complete response string.
    """
    if stream:
        return agent.respond_stream(message, db, interface=interface)
    return await agent.respond(message, db, interface=interface)


async def get_history(
    db: aiosqlite.Connection,
    limit: int = 20,
    interface: Optional[str] = None,
):
    return await repo.get_recent_conversation(db, limit=limit, interface=interface)


async def clear_history(db: aiosqlite.Connection, interface: Optional[str] = None) -> int:
    return await repo.clear_conversation(db, interface=interface)
