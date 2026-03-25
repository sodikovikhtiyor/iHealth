"""pytest configuration and shared fixtures."""
import pytest
import pytest_asyncio

from ihealth.db.markdown_store import MarkdownStore


@pytest_asyncio.fixture
async def db(tmp_path):
    """Create a MarkdownStore in a temp directory."""
    return MarkdownStore(tmp_path)
