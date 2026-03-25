"""CRUD service for user profile, conditions, medications, allergies."""
from __future__ import annotations

from typing import Optional

import aiosqlite

from ihealth.db import repository as repo
from ihealth.db.models import Allergy, Condition, Medication, UserProfile


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------

async def get_or_create_profile(db: aiosqlite.Connection) -> UserProfile:
    profile = await repo.get_profile(db)
    if profile is None:
        profile = UserProfile()
        await repo.upsert_profile(db, profile)
    return profile


async def update_profile(db: aiosqlite.Connection, **kwargs) -> UserProfile:
    profile = await get_or_create_profile(db)
    for key, value in kwargs.items():
        if hasattr(profile, key) and value is not None:
            setattr(profile, key, value)
    return await repo.upsert_profile(db, profile)


# ---------------------------------------------------------------------------
# Conditions
# ---------------------------------------------------------------------------

async def add_condition(
    db: aiosqlite.Connection,
    name: str,
    status: str = "active",
    diagnosed_date: Optional[str] = None,
    notes: Optional[str] = None,
) -> Condition:
    condition = Condition(
        name=name,
        status=status,
        diagnosed_date=diagnosed_date,
        notes=notes,
    )
    return await repo.add_condition(db, condition)


async def list_conditions(db: aiosqlite.Connection, status: Optional[str] = None) -> list[Condition]:
    return await repo.get_conditions(db, status=status)


async def resolve_condition(db: aiosqlite.Connection, condition_id: int) -> bool:
    return await repo.update_condition_status(db, condition_id, "resolved")


async def remove_condition(db: aiosqlite.Connection, condition_id: int) -> bool:
    return await repo.delete_condition(db, condition_id)


# ---------------------------------------------------------------------------
# Medications
# ---------------------------------------------------------------------------

async def add_medication(
    db: aiosqlite.Connection,
    name: str,
    dosage: Optional[str] = None,
    frequency: Optional[str] = None,
    start_date: Optional[str] = None,
    notes: Optional[str] = None,
) -> Medication:
    medication = Medication(
        name=name,
        dosage=dosage,
        frequency=frequency,
        start_date=start_date,
        notes=notes,
    )
    return await repo.add_medication(db, medication)


async def list_medications(db: aiosqlite.Connection, status: Optional[str] = None) -> list[Medication]:
    return await repo.get_medications(db, status=status)


async def stop_medication(db: aiosqlite.Connection, med_id: int) -> bool:
    return await repo.update_medication_status(db, med_id, "stopped")


async def remove_medication(db: aiosqlite.Connection, med_id: int) -> bool:
    return await repo.delete_medication(db, med_id)


# ---------------------------------------------------------------------------
# Allergies
# ---------------------------------------------------------------------------

async def add_allergy(
    db: aiosqlite.Connection,
    allergen: str,
    reaction: Optional[str] = None,
    severity: Optional[str] = None,
    notes: Optional[str] = None,
) -> Allergy:
    allergy = Allergy(
        allergen=allergen,
        reaction=reaction,
        severity=severity,
        notes=notes,
    )
    return await repo.add_allergy(db, allergy)


async def list_allergies(db: aiosqlite.Connection) -> list[Allergy]:
    return await repo.get_allergies(db)


async def remove_allergy(db: aiosqlite.Connection, allergy_id: int) -> bool:
    return await repo.delete_allergy(db, allergy_id)
