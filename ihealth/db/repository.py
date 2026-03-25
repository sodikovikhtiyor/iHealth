"""All async DB read/write functions for iHealth — backed by MarkdownStore."""
from __future__ import annotations

from typing import Optional

from ihealth.db.markdown_store import MarkdownStore
from ihealth.db.models import (
    Allergy,
    Condition,
    ConversationMessage,
    Document,
    LabResult,
    Medication,
    Symptom,
    UserProfile,
)


# ---------------------------------------------------------------------------
# User Profile
# ---------------------------------------------------------------------------

async def get_profile(store: MarkdownStore) -> Optional[UserProfile]:
    return store.get_profile()


async def upsert_profile(store: MarkdownStore, profile: UserProfile) -> UserProfile:
    return store.upsert_profile(profile)


# ---------------------------------------------------------------------------
# Conditions
# ---------------------------------------------------------------------------

async def get_conditions(store: MarkdownStore, status: Optional[str] = None) -> list[Condition]:
    return store.get_conditions(status=status)


async def add_condition(store: MarkdownStore, condition: Condition) -> Condition:
    return store.add_condition(condition)


async def update_condition_status(store: MarkdownStore, condition_id: int, status: str) -> bool:
    return store.update_condition_status(condition_id, status)


async def delete_condition(store: MarkdownStore, condition_id: int) -> bool:
    return store.delete_condition(condition_id)


# ---------------------------------------------------------------------------
# Medications
# ---------------------------------------------------------------------------

async def get_medications(store: MarkdownStore, status: Optional[str] = None) -> list[Medication]:
    return store.get_medications(status=status)


async def add_medication(store: MarkdownStore, medication: Medication) -> Medication:
    return store.add_medication(medication)


async def update_medication_status(store: MarkdownStore, med_id: int, status: str) -> bool:
    return store.update_medication_status(med_id, status)


async def delete_medication(store: MarkdownStore, med_id: int) -> bool:
    return store.delete_medication(med_id)


# ---------------------------------------------------------------------------
# Allergies
# ---------------------------------------------------------------------------

async def get_allergies(store: MarkdownStore) -> list[Allergy]:
    return store.get_allergies()


async def add_allergy(store: MarkdownStore, allergy: Allergy) -> Allergy:
    return store.add_allergy(allergy)


async def delete_allergy(store: MarkdownStore, allergy_id: int) -> bool:
    return store.delete_allergy(allergy_id)


# ---------------------------------------------------------------------------
# Lab Results
# ---------------------------------------------------------------------------

async def get_lab_results(
    store: MarkdownStore,
    test_name: Optional[str] = None,
    limit: int = 50,
) -> list[LabResult]:
    return store.get_lab_results(test_name=test_name, limit=limit)


async def get_recent_lab_results(store: MarkdownStore, limit: int = 20) -> list[LabResult]:
    return store.get_recent_lab_results(limit=limit)


async def add_lab_result(store: MarkdownStore, lab: LabResult) -> LabResult:
    return store.add_lab_result(lab)


async def get_lab_trend(store: MarkdownStore, test_name: str) -> list[LabResult]:
    return store.get_lab_trend(test_name)


# ---------------------------------------------------------------------------
# Symptoms
# ---------------------------------------------------------------------------

async def get_symptoms(store: MarkdownStore, limit: int = 50) -> list[Symptom]:
    return store.get_symptoms(limit=limit)


async def get_recent_symptoms(store: MarkdownStore, limit: int = 10) -> list[Symptom]:
    return store.get_recent_symptoms(limit=limit)


async def add_symptom(store: MarkdownStore, symptom: Symptom) -> Symptom:
    return store.add_symptom(symptom)


# ---------------------------------------------------------------------------
# Conversations
# ---------------------------------------------------------------------------

async def save_message(store: MarkdownStore, message: ConversationMessage) -> ConversationMessage:
    return store.save_message(message)


async def get_recent_conversation(
    store: MarkdownStore,
    limit: int = 20,
    interface: Optional[str] = None,
) -> list[ConversationMessage]:
    return store.get_recent_conversation(limit=limit, interface=interface)


async def clear_conversation(store: MarkdownStore, interface: Optional[str] = None) -> int:
    return store.clear_conversation(interface=interface)


# ---------------------------------------------------------------------------
# Documents
# ---------------------------------------------------------------------------

async def add_document(store: MarkdownStore, doc: Document) -> Document:
    return store.add_document(doc)


async def get_documents(store: MarkdownStore, limit: int = 20) -> list[Document]:
    return store.get_documents(limit=limit)


async def get_recent_documents(store: MarkdownStore, limit: int = 5) -> list[Document]:
    return store.get_recent_documents(limit=limit)


async def get_document(store: MarkdownStore, doc_id: int) -> Optional[Document]:
    return store.get_document(doc_id)


async def delete_document(store: MarkdownStore, doc_id: int) -> bool:
    return store.delete_document(doc_id)
