"""FastAPI HTTP endpoints for iHealth."""
from __future__ import annotations

from typing import Optional
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import aiosqlite

from ihealth.db.engine import get_db, init_db
from ihealth.db import repository as repo
from ihealth.db.models import Condition, Medication, Allergy, LabResult, Symptom

app = FastAPI(
    title="iHealth API",
    description="Personal Health Care AI Agent API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    await init_db()


# ---------------------------------------------------------------------------
# Request/Response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    message: str
    interface: str = "api"


class ChatResponse(BaseModel):
    response: str


class ConditionCreate(BaseModel):
    name: str
    status: str = "active"
    diagnosed_date: Optional[str] = None
    notes: Optional[str] = None


class MedicationCreate(BaseModel):
    name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    notes: Optional[str] = None


class AllergyCreate(BaseModel):
    allergen: str
    reaction: Optional[str] = None
    severity: Optional[str] = None
    notes: Optional[str] = None


class LabResultCreate(BaseModel):
    test_name: str
    value: float
    unit: Optional[str] = None
    ref_range_low: Optional[float] = None
    ref_range_high: Optional[float] = None
    ref_range_text: Optional[str] = None
    test_date: Optional[str] = None
    notes: Optional[str] = None


class SymptomCreate(BaseModel):
    symptom: str
    severity: int = 5
    body_area: Optional[str] = None
    duration: Optional[str] = None
    context: Optional[str] = None


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest, db: aiosqlite.Connection = Depends(get_db)):
    from ihealth.services.conversation import chat as svc_chat
    response = await svc_chat(request.message, db, interface=request.interface)
    return ChatResponse(response=response)


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------

@app.get("/profile")
async def get_profile(db: aiosqlite.Connection = Depends(get_db)):
    from ihealth.services.profile import get_or_create_profile
    profile = await get_or_create_profile(db)
    return profile.model_dump()


# ---------------------------------------------------------------------------
# Conditions
# ---------------------------------------------------------------------------

@app.get("/conditions")
async def list_conditions(db: aiosqlite.Connection = Depends(get_db)):
    conditions = await repo.get_conditions(db)
    return [c.model_dump() for c in conditions]


@app.post("/conditions", status_code=201)
async def create_condition(body: ConditionCreate, db: aiosqlite.Connection = Depends(get_db)):
    from ihealth.services.profile import add_condition
    c = await add_condition(db, body.name, status=body.status, diagnosed_date=body.diagnosed_date, notes=body.notes)
    return c.model_dump()


@app.delete("/conditions/{condition_id}")
async def delete_condition(condition_id: int, db: aiosqlite.Connection = Depends(get_db)):
    await repo.delete_condition(db, condition_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Medications
# ---------------------------------------------------------------------------

@app.get("/medications")
async def list_medications(db: aiosqlite.Connection = Depends(get_db)):
    meds = await repo.get_medications(db)
    return [m.model_dump() for m in meds]


@app.post("/medications", status_code=201)
async def create_medication(body: MedicationCreate, db: aiosqlite.Connection = Depends(get_db)):
    from ihealth.services.profile import add_medication
    m = await add_medication(db, body.name, dosage=body.dosage, frequency=body.frequency, notes=body.notes)
    return m.model_dump()


@app.delete("/medications/{med_id}")
async def delete_medication(med_id: int, db: aiosqlite.Connection = Depends(get_db)):
    await repo.delete_medication(db, med_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Allergies
# ---------------------------------------------------------------------------

@app.get("/allergies")
async def list_allergies(db: aiosqlite.Connection = Depends(get_db)):
    allergies = await repo.get_allergies(db)
    return [a.model_dump() for a in allergies]


@app.post("/allergies", status_code=201)
async def create_allergy(body: AllergyCreate, db: aiosqlite.Connection = Depends(get_db)):
    from ihealth.services.profile import add_allergy
    a = await add_allergy(db, body.allergen, reaction=body.reaction, severity=body.severity, notes=body.notes)
    return a.model_dump()


@app.delete("/allergies/{allergy_id}")
async def delete_allergy(allergy_id: int, db: aiosqlite.Connection = Depends(get_db)):
    await repo.delete_allergy(db, allergy_id)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Lab Results
# ---------------------------------------------------------------------------

@app.get("/labs")
async def list_labs(test_name: Optional[str] = None, db: aiosqlite.Connection = Depends(get_db)):
    labs = await repo.get_lab_results(db, test_name=test_name)
    return [l.model_dump() for l in labs]


@app.post("/labs", status_code=201)
async def create_lab(body: LabResultCreate, db: aiosqlite.Connection = Depends(get_db)):
    from ihealth.services.labs import add_lab_result
    test_date = body.test_date or datetime.now().strftime("%Y-%m-%d")
    lab = await add_lab_result(
        db, body.test_name, body.value, test_date,
        unit=body.unit,
        ref_range_low=body.ref_range_low,
        ref_range_high=body.ref_range_high,
        ref_range_text=body.ref_range_text,
        notes=body.notes,
    )
    return lab.model_dump()


# ---------------------------------------------------------------------------
# Symptoms
# ---------------------------------------------------------------------------

@app.get("/symptoms")
async def list_symptoms(limit: int = 50, db: aiosqlite.Connection = Depends(get_db)):
    symptoms = await repo.get_symptoms(db, limit=limit)
    return [s.model_dump() for s in symptoms]


@app.post("/symptoms", status_code=201)
async def log_symptom(body: SymptomCreate, db: aiosqlite.Connection = Depends(get_db)):
    from ihealth.services.symptoms import log_symptom as svc_log
    s = await svc_log(
        db, body.symptom, body.severity,
        body_area=body.body_area, duration=body.duration, context=body.context,
    )
    return s.model_dump()


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "ok", "service": "iHealth"}
