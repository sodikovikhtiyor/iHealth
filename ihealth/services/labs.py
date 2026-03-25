"""Lab result input, flag computation, and trend analysis."""
from __future__ import annotations

from typing import Optional

import aiosqlite

from ihealth.db import repository as repo
from ihealth.db.models import LabResult


def compute_flag(
    value: float,
    ref_range_low: Optional[float],
    ref_range_high: Optional[float],
) -> str:
    """Compute normal/low/high flag from value and reference range."""
    if ref_range_low is not None and value < ref_range_low:
        return "low"
    if ref_range_high is not None and value > ref_range_high:
        return "high"
    return "normal"


async def add_lab_result(
    db: aiosqlite.Connection,
    test_name: str,
    value: float,
    test_date: str,
    unit: Optional[str] = None,
    ref_range_low: Optional[float] = None,
    ref_range_high: Optional[float] = None,
    ref_range_text: Optional[str] = None,
    notes: Optional[str] = None,
) -> LabResult:
    flag = compute_flag(value, ref_range_low, ref_range_high)
    lab = LabResult(
        test_name=test_name,
        value=value,
        unit=unit,
        ref_range_low=ref_range_low,
        ref_range_high=ref_range_high,
        ref_range_text=ref_range_text,
        flag=flag,
        test_date=test_date,
        notes=notes,
    )
    return await repo.add_lab_result(db, lab)


async def list_lab_results(
    db: aiosqlite.Connection,
    test_name: Optional[str] = None,
    limit: int = 50,
) -> list[LabResult]:
    return await repo.get_lab_results(db, test_name=test_name, limit=limit)


async def get_trend(db: aiosqlite.Connection, test_name: str) -> list[LabResult]:
    """Return all results for a test in chronological order for trend analysis."""
    return await repo.get_lab_trend(db, test_name)


def format_trend_table(results: list[LabResult]) -> str:
    """Format lab trend as a text table."""
    if not results:
        return "No results found."

    lines = [f"Trend for: {results[0].test_name}", "-" * 50]
    for r in results:
        flag_str = ""
        if r.flag == "high":
            flag_str = " ↑"
        elif r.flag == "low":
            flag_str = " ↓"
        unit_str = f" {r.unit}" if r.unit else ""
        lines.append(f"  {r.test_date}: {r.value}{unit_str}{flag_str}")
    return "\n".join(lines)
