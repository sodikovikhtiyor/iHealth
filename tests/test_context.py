"""Tests for agent context building."""
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_empty_context(db):
    from ihealth.agent.context import build_health_context
    context = await build_health_context(db)
    assert context == ""


@pytest.mark.asyncio
async def test_context_with_data(db):
    from ihealth.agent.context import build_health_context
    from ihealth.services.profile import add_condition, add_medication, add_allergy, update_profile

    await update_profile(db, name="Alice", blood_type="O+")
    await add_condition(db, "Hypertension")
    await add_medication(db, "Lisinopril", dosage="10mg", frequency="daily")
    await add_allergy(db, "Penicillin", reaction="rash", severity="severe")

    context = await build_health_context(db)
    assert "Alice" in context
    assert "Hypertension" in context
    assert "Lisinopril" in context
    assert "Penicillin" in context


@pytest.mark.asyncio
async def test_system_prompt_build(db):
    from ihealth.agent.prompts import build_system_prompt
    prompt = build_system_prompt("Test context")
    assert "iHealth" in prompt
    assert "Test context" in prompt
    assert "emergency" in prompt.lower()
