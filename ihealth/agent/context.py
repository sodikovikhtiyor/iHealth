"""Builds health context from DB for injection into system prompt."""
from __future__ import annotations

import json

import aiosqlite

from ihealth.db import repository as repo


async def build_health_context(db: aiosqlite.Connection) -> str:
    """Query all health data and format as readable text blocks."""
    sections: list[str] = []

    # --- Profile ---
    profile = await repo.get_profile(db)
    if profile:
        parts = []
        if profile.name:
            parts.append(f"Name: {profile.name}")
        if profile.date_of_birth:
            parts.append(f"Date of Birth: {profile.date_of_birth}")
        if profile.sex:
            parts.append(f"Sex: {profile.sex}")
        if profile.height_cm:
            parts.append(f"Height: {profile.height_cm} cm")
        if profile.weight_kg:
            parts.append(f"Weight: {profile.weight_kg} kg")
        if profile.blood_type:
            parts.append(f"Blood Type: {profile.blood_type}")
        if profile.emergency_contact:
            parts.append(f"Emergency Contact: {profile.emergency_contact}")
        if profile.notes:
            parts.append(f"Notes: {profile.notes}")

        # Lifestyle
        lifestyle = []
        if profile.lifestyle_smoking:
            lifestyle.append(f"Smoking: {profile.lifestyle_smoking}")
        if profile.lifestyle_alcohol:
            lifestyle.append(f"Alcohol: {profile.lifestyle_alcohol}")
        if profile.lifestyle_exercise:
            lifestyle.append(f"Exercise: {profile.lifestyle_exercise}")
        if profile.lifestyle_sleep:
            lifestyle.append(f"Sleep: {profile.lifestyle_sleep} hrs/night")
        if lifestyle:
            parts.append("Lifestyle: " + ", ".join(lifestyle))

        # Past surgeries
        if profile.past_surgeries:
            try:
                surgeries = json.loads(profile.past_surgeries)
                if surgeries:
                    parts.append("Past Surgeries: " + ", ".join(surgeries))
            except (json.JSONDecodeError, TypeError):
                parts.append(f"Past Surgeries: {profile.past_surgeries}")

        # Family history
        if profile.family_history:
            try:
                history = json.loads(profile.family_history)
                if history:
                    parts.append("Family History: " + ", ".join(history))
            except (json.JSONDecodeError, TypeError):
                parts.append(f"Family History: {profile.family_history}")

        if parts:
            sections.append("## Patient Profile\n" + "\n".join(parts))

    # --- Conditions ---
    conditions = await repo.get_conditions(db)
    if conditions:
        active = [c for c in conditions if c.status == "active"]
        resolved = [c for c in conditions if c.status == "resolved"]
        lines = []
        if active:
            lines.append("Active:")
            for c in active:
                line = f"  - {c.name}"
                if c.diagnosed_date:
                    line += f" (diagnosed: {c.diagnosed_date})"
                if c.notes:
                    line += f" — {c.notes}"
                lines.append(line)
        if resolved:
            lines.append("Resolved:")
            for c in resolved:
                lines.append(f"  - {c.name}")
        sections.append("## Medical Conditions\n" + "\n".join(lines))

    # --- Medications ---
    medications = await repo.get_medications(db)
    if medications:
        active = [m for m in medications if m.status == "active"]
        stopped = [m for m in medications if m.status == "stopped"]
        lines = []
        if active:
            lines.append("Current Medications:")
            for m in active:
                line = f"  - {m.name}"
                if m.dosage:
                    line += f" {m.dosage}"
                if m.frequency:
                    line += f" ({m.frequency})"
                if m.notes:
                    line += f" — {m.notes}"
                lines.append(line)
        if stopped:
            lines.append("Past Medications:")
            for m in stopped:
                line = f"  - {m.name}"
                if m.dosage:
                    line += f" {m.dosage}"
                lines.append(line)
        sections.append("## Medications\n" + "\n".join(lines))

    # --- Allergies ---
    allergies = await repo.get_allergies(db)
    if allergies:
        lines = []
        for a in allergies:
            line = f"  - {a.allergen}"
            if a.reaction:
                line += f" → {a.reaction}"
            if a.severity:
                line += f" [{a.severity}]"
            lines.append(line)
        sections.append("## Allergies\n" + "\n".join(lines))

    # --- Recent Lab Results ---
    labs = await repo.get_recent_lab_results(db, limit=20)
    if labs:
        lines = []
        for lab in labs:
            flag_str = ""
            if lab.flag == "high":
                flag_str = " ↑ HIGH"
            elif lab.flag == "low":
                flag_str = " ↓ LOW"
            line = f"  - {lab.test_date} | {lab.test_name}: {lab.value}"
            if lab.unit:
                line += f" {lab.unit}"
            if lab.ref_range_text:
                line += f" (ref: {lab.ref_range_text})"
            elif lab.ref_range_low is not None and lab.ref_range_high is not None:
                line += f" (ref: {lab.ref_range_low}–{lab.ref_range_high})"
            line += flag_str
            if lab.notes:
                line += f" — {lab.notes}"
            lines.append(line)
        sections.append("## Recent Lab Results\n" + "\n".join(lines))

    # --- Recent Symptoms ---
    symptoms = await repo.get_recent_symptoms(db, limit=10)
    if symptoms:
        lines = []
        for s in symptoms:
            ts = s.timestamp[:10] if s.timestamp else "unknown"
            line = f"  - {ts} | {s.symptom} (severity: {s.severity}/10)"
            if s.body_area:
                line += f", area: {s.body_area}"
            if s.duration:
                line += f", duration: {s.duration}"
            if s.context:
                line += f" — {s.context}"
            lines.append(line)
        sections.append("## Recent Symptoms\n" + "\n".join(lines))

    # --- Recent Medical Documents ---
    documents = await repo.get_recent_documents(db, limit=5)
    if documents:
        lines = []
        for doc in documents:
            # Truncate very long documents for context window
            content = doc.content
            if len(content) > 3000:
                content = content[:3000] + "\n... [truncated]"
            lines.append(
                f"  [{doc.doc_date}] {doc.title} ({doc.doc_type.replace('_', ' ')}):\n"
                + "\n".join(f"    {l}" for l in content.splitlines())
            )
        sections.append("## Medical Documents\n" + "\n\n".join(lines))

    return "\n\n".join(sections) if sections else ""
