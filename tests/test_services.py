"""Tests for service layer."""
import pytest
import pytest_asyncio


@pytest.mark.asyncio
async def test_add_condition_service(db):
    from ihealth.services.profile import add_condition, list_conditions
    c = await add_condition(db, "Diabetes", status="active", diagnosed_date="2020-01-01")
    assert c.name == "Diabetes"
    conditions = await list_conditions(db)
    assert len(conditions) == 1


@pytest.mark.asyncio
async def test_add_medication_service(db):
    from ihealth.services.profile import add_medication, list_medications
    m = await add_medication(db, "Metformin", dosage="500mg", frequency="twice daily")
    assert m.name == "Metformin"
    meds = await list_medications(db, status="active")
    assert len(meds) == 1


@pytest.mark.asyncio
async def test_add_allergy_service(db):
    from ihealth.services.profile import add_allergy, list_allergies
    a = await add_allergy(db, "Pollen", reaction="sneezing", severity="mild")
    assert a.allergen == "Pollen"
    allergies = await list_allergies(db)
    assert len(allergies) == 1


@pytest.mark.asyncio
async def test_lab_flag_computation(db):
    from ihealth.services.labs import add_lab_result, compute_flag
    assert compute_flag(95.0, 70.0, 100.0) == "normal"
    assert compute_flag(60.0, 70.0, 100.0) == "low"
    assert compute_flag(150.0, 70.0, 100.0) == "high"
    assert compute_flag(95.0, None, None) == "normal"

    lab = await add_lab_result(db, "Glucose", 150.0, "2024-01-15",
                                unit="mg/dL", ref_range_low=70.0, ref_range_high=100.0)
    assert lab.flag == "high"


@pytest.mark.asyncio
async def test_symptom_pattern_detection(db):
    from ihealth.services.symptoms import log_symptom, detect_patterns, list_symptoms
    for _ in range(4):
        await log_symptom(db, "headache", severity=7)
    await log_symptom(db, "nausea", severity=9)
    await log_symptom(db, "nausea", severity=9)

    symptoms = await list_symptoms(db)
    patterns = detect_patterns(symptoms)
    assert any("headache" in p for p in patterns)


@pytest.mark.asyncio
async def test_profile_service(db):
    from ihealth.services.profile import update_profile, get_or_create_profile
    # Creates if not exists
    profile = await get_or_create_profile(db)
    assert profile is not None

    # Update
    updated = await update_profile(db, name="Bob", weight_kg=75.0)
    assert updated.name == "Bob"
    assert updated.weight_kg == 75.0
