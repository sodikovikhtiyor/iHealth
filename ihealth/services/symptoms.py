"""Symptom logging and pattern detection."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

import aiosqlite

from ihealth.db import repository as repo
from ihealth.db.models import Symptom


async def log_symptom(
    db: aiosqlite.Connection,
    symptom: str,
    severity: int = 5,
    body_area: Optional[str] = None,
    duration: Optional[str] = None,
    context: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> Symptom:
    s = Symptom(
        symptom=symptom,
        severity=max(1, min(10, severity)),  # clamp 1-10
        body_area=body_area,
        duration=duration,
        context=context,
        timestamp=timestamp or datetime.now().isoformat(),
    )
    return await repo.add_symptom(db, s)


async def list_symptoms(db: aiosqlite.Connection, limit: int = 50) -> list[Symptom]:
    return await repo.get_symptoms(db, limit=limit)


def detect_patterns(symptoms: list[Symptom]) -> list[str]:
    """Simple pattern detection: find recurring symptoms."""
    if len(symptoms) < 2:
        return []

    from collections import Counter
    name_counts = Counter(s.symptom.lower() for s in symptoms)
    patterns = []
    for name, count in name_counts.items():
        if count >= 3:
            patterns.append(f"'{name}' has been logged {count} times")

    # Check for high severity clusters
    high_severity = [s for s in symptoms if s.severity >= 8]
    if len(high_severity) >= 2:
        patterns.append(f"{len(high_severity)} high-severity symptoms (≥8/10) logged recently")

    return patterns
