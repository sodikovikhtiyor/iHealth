"""Claude API wrapper - the core health agent."""
from __future__ import annotations

import aiosqlite
from anthropic import AsyncAnthropic

from ihealth.config import settings
from ihealth.agent.context import build_health_context
from ihealth.agent.prompts import build_system_prompt
from ihealth.db import repository as repo
from ihealth.db.models import ConversationMessage


class HealthAgent:
    """iHealth AI brain powered by Claude."""

    def __init__(self) -> None:
        self._client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def respond(
        self,
        message: str,
        db: aiosqlite.Connection,
        interface: str = "cli",
        history_limit: int = 20,
    ) -> str:
        """
        Main entry point: given a user message and DB connection,
        builds context, calls Claude, persists messages, returns response.
        """
        # 1. Build health context from DB
        health_context = await build_health_context(db)
        system_prompt = build_system_prompt(health_context)

        # 2. Load recent conversation history
        history = await repo.get_recent_conversation(db, limit=history_limit, interface=interface)
        messages = [{"role": m.role, "content": m.content} for m in history]

        # 3. Append current user message
        messages.append({"role": "user", "content": message})

        # 4. Call Claude API
        response = await self._client.messages.create(
            model=settings.model,
            max_tokens=2048,
            system=system_prompt,
            messages=messages,
        )
        assistant_text = response.content[0].text

        # 5. Persist both messages to DB
        await repo.save_message(
            db,
            ConversationMessage(role="user", content=message, interface=interface),
        )
        await repo.save_message(
            db,
            ConversationMessage(role="assistant", content=assistant_text, interface=interface),
        )

        return assistant_text

    async def respond_stream(
        self,
        message: str,
        db: aiosqlite.Connection,
        interface: str = "cli",
        history_limit: int = 20,
    ):
        """Streaming version - yields text chunks, persists full response at end."""
        health_context = await build_health_context(db)
        system_prompt = build_system_prompt(health_context)

        history = await repo.get_recent_conversation(db, limit=history_limit, interface=interface)
        messages = [{"role": m.role, "content": m.content} for m in history]
        messages.append({"role": "user", "content": message})

        full_response = []
        async with self._client.messages.stream(
            model=settings.model,
            max_tokens=2048,
            system=system_prompt,
            messages=messages,
        ) as stream:
            async for text in stream.text_stream:
                full_response.append(text)
                yield text

        assistant_text = "".join(full_response)

        await repo.save_message(
            db,
            ConversationMessage(role="user", content=message, interface=interface),
        )
        await repo.save_message(
            db,
            ConversationMessage(role="assistant", content=assistant_text, interface=interface),
        )


# Module-level singleton
agent = HealthAgent()
