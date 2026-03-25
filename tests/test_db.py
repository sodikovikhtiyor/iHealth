"""Tests for DB repository layer."""
import pytest
import pytest_asyncio

from ihealth.db.models import Condition, Medication, Allergy, LabResult, Symptom, UserProfile
from ihealth.db import repository as repo


@pytest.mark.asyncio
async def test_profile_upsert(db):
    profile = UserProfile(name="Alice", sex="female", weight_kg=60.0)
    await repo.upsert_profile(db, profile)
    fetched = await repo.get_profile(db)
    assert fetched is not None
    assert fetched.name == "Alice"
    assert fetched.weight_kg == 60.0

    # Update
    profile.weight_kg = 61.5
    await repo.upsert_profile(db, profile)
    fetched2 = await repo.get_profile(db)
    assert fetched2.weight_kg == 61.5


@pytest.mark.asyncio
async def test_conditions_crud(db):
    c = await repo.add_condition(db, Condition(name="Hypertension"))
    assert c.id is not None
    conditions = await repo.get_conditions(db)
    assert len(conditions) == 1
    assert conditions[0].name == "Hypertension"

    await repo.update_condition_status(db, c.id, "resolved")
    resolved = await repo.get_conditions(db, status="resolved")
    assert len(resolved) == 1

    await repo.delete_condition(db, c.id)
    assert len(await repo.get_conditions(db)) == 0


@pytest.mark.asyncio
async def test_medications_crud(db):
    m = await repo.add_medication(db, Medication(name="Aspirin", dosage="100mg", frequency="daily"))
    assert m.id is not None
    meds = await repo.get_medications(db, status="active")
    assert len(meds) == 1

    await repo.update_medication_status(db, m.id, "stopped")
    stopped = await repo.get_medications(db, status="stopped")
    assert len(stopped) == 1


@pytest.mark.asyncio
async def test_allergies_crud(db):
    a = await repo.add_allergy(db, Allergy(allergen="Penicillin", reaction="rash", severity="moderate"))
    assert a.id is not None
    allergies = await repo.get_allergies(db)
    assert allergies[0].allergen == "Penicillin"

    await repo.delete_allergy(db, a.id)
    assert len(await repo.get_allergies(db)) == 0


@pytest.mark.asyncio
async def test_lab_results(db):
    lab = LabResult(
        test_name="Glucose",
        value=95.0,
        unit="mg/dL",
        ref_range_low=70.0,
        ref_range_high=100.0,
        flag="normal",
        test_date="2024-01-15",
    )
    saved = await repo.add_lab_result(db, lab)
    assert saved.id is not None

    labs = await repo.get_lab_results(db)
    assert len(labs) == 1
    assert labs[0].test_name == "Glucose"


@pytest.mark.asyncio
async def test_symptoms(db):
    s = Symptom(symptom="headache", severity=7, body_area="head")
    saved = await repo.add_symptom(db, s)
    assert saved.id is not None

    symptoms = await repo.get_symptoms(db)
    assert len(symptoms) == 1
    assert symptoms[0].symptom == "headache"


@pytest.mark.asyncio
async def test_conversation(db):
    from ihealth.db.models import ConversationMessage
    msg = ConversationMessage(role="user", content="Hello", interface="cli")
    saved = await repo.save_message(db, msg)
    assert saved.id is not None

    history = await repo.get_recent_conversation(db, limit=10)
    assert len(history) == 1
    assert history[0].role == "user"

    count = await repo.clear_conversation(db)
    assert count == 1
