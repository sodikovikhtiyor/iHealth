"""Pydantic data models for iHealth database entities."""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class UserProfile(BaseModel):
    id: int = 1
    name: Optional[str] = None
    date_of_birth: Optional[str] = None
    sex: Optional[str] = None
    height_cm: Optional[float] = None
    weight_kg: Optional[float] = None
    blood_type: Optional[str] = None
    notes: Optional[str] = None
    # Lifestyle
    lifestyle_smoking: Optional[str] = None
    lifestyle_alcohol: Optional[str] = None
    lifestyle_exercise: Optional[str] = None
    lifestyle_sleep: Optional[str] = None
    # Extended history (stored as JSON arrays in DB)
    past_surgeries: Optional[str] = None    # JSON: ["Surgery1", ...]
    family_history: Optional[str] = None    # JSON: ["Condition1", ...]
    emergency_contact: Optional[str] = None
    updated_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class Condition(BaseModel):
    id: Optional[int] = None
    name: str
    status: str = "active"  # active | resolved
    diagnosed_date: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class Medication(BaseModel):
    id: Optional[int] = None
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    status: str = "active"  # active | stopped
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    notes: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class Allergy(BaseModel):
    id: Optional[int] = None
    allergen: str
    reaction: Optional[str] = None
    severity: Optional[str] = None  # mild | moderate | severe
    notes: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class LabResult(BaseModel):
    id: Optional[int] = None
    test_name: str
    value: float
    unit: Optional[str] = None
    ref_range_low: Optional[float] = None
    ref_range_high: Optional[float] = None
    ref_range_text: Optional[str] = None
    flag: str = "normal"  # normal | low | high
    test_date: str
    notes: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class Symptom(BaseModel):
    id: Optional[int] = None
    symptom: str
    severity: int = 5  # 1-10
    body_area: Optional[str] = None
    duration: Optional[str] = None
    context: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class ConversationMessage(BaseModel):
    id: Optional[int] = None
    role: str  # user | assistant
    content: str
    interface: str = "cli"  # cli | telegram | api
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class Document(BaseModel):
    id: Optional[int] = None
    title: str
    doc_type: str = "other"  # lab_results | doctor_notes | prescription | imaging | other
    doc_date: str
    content: str
    source_file: Optional[str] = None
    ingested_at: str = Field(default_factory=lambda: datetime.now().isoformat())
