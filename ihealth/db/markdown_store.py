"""Markdown-file-based storage engine replacing aiosqlite."""
from __future__ import annotations

import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional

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
# Helpers
# ---------------------------------------------------------------------------

_PROFILE_FIELDS = set(UserProfile.model_fields)
_CONDITION_FIELDS = set(Condition.model_fields)
_MEDICATION_FIELDS = set(Medication.model_fields)
_ALLERGY_FIELDS = set(Allergy.model_fields)
_LAB_FIELDS = set(LabResult.model_fields)
_SYMPTOM_FIELDS = set(Symptom.model_fields)
_CONV_FIELDS = set(ConversationMessage.model_fields)
_DOC_FIELDS = set(Document.model_fields)


def _to_model_kwargs(record: dict, allowed: set[str]) -> dict:
    """Return only keys present in the model, converting '' -> None."""
    result = {}
    for k, v in record.items():
        if k.startswith("_") or k not in allowed:
            continue
        result[k] = None if v == "" else v
    return result


# ---------------------------------------------------------------------------
# MarkdownStore
# ---------------------------------------------------------------------------

class MarkdownStore:
    """Stores all iHealth data as human-readable Markdown files."""

    _FILE_TITLES = {
        "conditions.md": "Conditions",
        "medications.md": "Medications",
        "allergies.md": "Allergies",
        "labs.md": "Lab Results",
        "symptoms.md": "Symptoms",
        "conversations.md": "Conversations",
    }

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.docs_dir = self.data_dir / "documents"
        self.docs_dir.mkdir(exist_ok=True)
        self._locks: dict[str, threading.Lock] = {}
        self._lock_mutex = threading.Lock()
        self._ensure_files()

    # ------------------------------------------------------------------
    # Lock management
    # ------------------------------------------------------------------

    def _get_lock(self, name: str) -> threading.Lock:
        with self._lock_mutex:
            if name not in self._locks:
                self._locks[name] = threading.Lock()
            return self._locks[name]

    # ------------------------------------------------------------------
    # File bootstrap
    # ------------------------------------------------------------------

    def _ensure_files(self) -> None:
        for filename, title in self._FILE_TITLES.items():
            p = self.data_dir / filename
            if not p.exists():
                p.write_text(f"# {title}\n", encoding="utf-8")
        profile_p = self.data_dir / "profile.md"
        if not profile_p.exists():
            profile_p.write_text("# Health Profile\n", encoding="utf-8")

    # ------------------------------------------------------------------
    # String escaping (so newlines don't break line-by-line parsing)
    # ------------------------------------------------------------------

    @staticmethod
    def _escape(value) -> str:
        if value is None:
            return ""
        return str(value).replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "")

    @staticmethod
    def _unescape(value: str) -> str:
        return value.replace("\\n", "\n").replace("\\\\", "\\")

    # ------------------------------------------------------------------
    # Generic record parsing/serializing
    # ------------------------------------------------------------------

    def _parse_records(self, text: str) -> list[dict]:
        """Parse `---`-separated records from a markdown file."""
        records: list[dict] = []
        sections = re.split(r"^---\s*$", text, flags=re.MULTILINE)
        # sections[0] is the file header; skip it
        for section in sections[1:]:
            section = section.strip()
            if not section:
                continue
            lines = section.split("\n")
            record: dict = {}
            body_lines: list[str] = []
            in_body = False
            for line in lines:
                if in_body:
                    body_lines.append(line)
                elif line.strip() == "":
                    in_body = True
                elif ": " in line:
                    k, v = line.split(": ", 1)
                    record[k.strip()] = self._unescape(v.strip())
                elif line.endswith(":"):
                    record[line.rstrip(":").strip()] = ""
                else:
                    # unexpected line — treat as body content
                    in_body = True
                    body_lines.append(line)
            if body_lines:
                record["_body"] = "\n".join(body_lines).strip()
            if record:
                records.append(record)
        return records

    def _serialize_records(self, title: str, records: list[dict]) -> str:
        """Serialize records to markdown format."""
        lines = [f"# {title}", ""]
        for rec in records:
            lines.append("---")
            body = rec.get("_body", "")
            for k, v in rec.items():
                if k == "_body":
                    continue
                lines.append(f"{k}: {self._escape(v)}")
            if body:
                lines.append("")
                lines.append(body)
            lines.append("")
        return "\n".join(lines)

    def _read_records(self, filename: str) -> list[dict]:
        path = self.data_dir / filename
        with self._get_lock(filename):
            text = path.read_text(encoding="utf-8")
        return self._parse_records(text)

    def _write_records(self, filename: str, records: list[dict]) -> None:
        title = self._FILE_TITLES[filename]
        path = self.data_dir / filename
        content = self._serialize_records(title, records)
        with self._get_lock(filename):
            path.write_text(content, encoding="utf-8")

    def _next_id(self, records: list[dict]) -> int:
        ids = [int(r["id"]) for r in records if "id" in r]
        return max(ids) + 1 if ids else 1

    # ------------------------------------------------------------------
    # Profile (singleton flat key-value)
    # ------------------------------------------------------------------

    def _read_profile_dict(self) -> dict:
        path = self.data_dir / "profile.md"
        with self._get_lock("profile.md"):
            text = path.read_text(encoding="utf-8")
        result: dict = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if ": " in line:
                k, v = line.split(": ", 1)
                result[k.strip()] = self._unescape(v.strip())
            elif line.endswith(":"):
                result[line.rstrip(":").strip()] = ""
        return result

    def _write_profile_dict(self, data: dict) -> None:
        lines = ["# Health Profile", ""]
        for k, v in data.items():
            lines.append(f"{k}: {self._escape(v)}")
        lines.append("")
        content = "\n".join(lines)
        path = self.data_dir / "profile.md"
        with self._get_lock("profile.md"):
            path.write_text(content, encoding="utf-8")

    def get_profile(self) -> Optional[UserProfile]:
        data = self._read_profile_dict()
        if not data:
            return None
        kwargs = _to_model_kwargs(data, _PROFILE_FIELDS)
        if not kwargs:
            return None
        return UserProfile(**kwargs)

    def upsert_profile(self, profile: UserProfile) -> UserProfile:
        data = {}
        for k, v in profile.model_dump().items():
            if k == "id":
                continue
            data[k] = v
        data["updated_at"] = datetime.now().isoformat()
        self._write_profile_dict(data)
        return profile

    # ------------------------------------------------------------------
    # Conditions
    # ------------------------------------------------------------------

    def get_conditions(self, status: Optional[str] = None) -> list[Condition]:
        records = self._read_records("conditions.md")
        if status:
            records = [r for r in records if r.get("status") == status]
        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        return [Condition(**_to_model_kwargs(r, _CONDITION_FIELDS)) for r in records]

    def add_condition(self, condition: Condition) -> Condition:
        records = self._read_records("conditions.md")
        new_id = self._next_id(records)
        rec = {
            "id": str(new_id),
            "name": condition.name,
            "status": condition.status,
            "diagnosed_date": condition.diagnosed_date or "",
            "notes": condition.notes or "",
            "created_at": condition.created_at,
        }
        records.insert(0, rec)
        self._write_records("conditions.md", records)
        condition.id = new_id
        return condition

    def update_condition_status(self, condition_id: int, status: str) -> bool:
        records = self._read_records("conditions.md")
        for rec in records:
            if rec.get("id") == str(condition_id):
                rec["status"] = status
                break
        self._write_records("conditions.md", records)
        return True

    def delete_condition(self, condition_id: int) -> bool:
        records = self._read_records("conditions.md")
        records = [r for r in records if r.get("id") != str(condition_id)]
        self._write_records("conditions.md", records)
        return True

    # ------------------------------------------------------------------
    # Medications
    # ------------------------------------------------------------------

    def get_medications(self, status: Optional[str] = None) -> list[Medication]:
        records = self._read_records("medications.md")
        if status:
            records = [r for r in records if r.get("status") == status]
        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        return [Medication(**_to_model_kwargs(r, _MEDICATION_FIELDS)) for r in records]

    def add_medication(self, medication: Medication) -> Medication:
        records = self._read_records("medications.md")
        new_id = self._next_id(records)
        rec = {
            "id": str(new_id),
            "name": medication.name,
            "dosage": medication.dosage or "",
            "frequency": medication.frequency or "",
            "status": medication.status,
            "start_date": medication.start_date or "",
            "end_date": medication.end_date or "",
            "notes": medication.notes or "",
            "created_at": medication.created_at,
        }
        records.insert(0, rec)
        self._write_records("medications.md", records)
        medication.id = new_id
        return medication

    def update_medication_status(self, med_id: int, status: str) -> bool:
        records = self._read_records("medications.md")
        for rec in records:
            if rec.get("id") == str(med_id):
                rec["status"] = status
                break
        self._write_records("medications.md", records)
        return True

    def delete_medication(self, med_id: int) -> bool:
        records = self._read_records("medications.md")
        records = [r for r in records if r.get("id") != str(med_id)]
        self._write_records("medications.md", records)
        return True

    # ------------------------------------------------------------------
    # Allergies
    # ------------------------------------------------------------------

    def get_allergies(self) -> list[Allergy]:
        records = self._read_records("allergies.md")
        records.sort(key=lambda r: r.get("created_at", ""), reverse=True)
        return [Allergy(**_to_model_kwargs(r, _ALLERGY_FIELDS)) for r in records]

    def add_allergy(self, allergy: Allergy) -> Allergy:
        records = self._read_records("allergies.md")
        new_id = self._next_id(records)
        rec = {
            "id": str(new_id),
            "allergen": allergy.allergen,
            "reaction": allergy.reaction or "",
            "severity": allergy.severity or "",
            "notes": allergy.notes or "",
            "created_at": allergy.created_at,
        }
        records.insert(0, rec)
        self._write_records("allergies.md", records)
        allergy.id = new_id
        return allergy

    def delete_allergy(self, allergy_id: int) -> bool:
        records = self._read_records("allergies.md")
        records = [r for r in records if r.get("id") != str(allergy_id)]
        self._write_records("allergies.md", records)
        return True

    # ------------------------------------------------------------------
    # Lab Results
    # ------------------------------------------------------------------

    def get_lab_results(
        self,
        test_name: Optional[str] = None,
        limit: int = 50,
    ) -> list[LabResult]:
        records = self._read_records("labs.md")
        if test_name:
            records = [r for r in records if test_name.lower() in r.get("test_name", "").lower()]
        records.sort(key=lambda r: r.get("test_date", ""), reverse=True)
        records = records[:limit]
        return [LabResult(**_to_model_kwargs(r, _LAB_FIELDS)) for r in records]

    def get_recent_lab_results(self, limit: int = 20) -> list[LabResult]:
        records = self._read_records("labs.md")
        records.sort(key=lambda r: r.get("test_date", ""), reverse=True)
        records = records[:limit]
        return [LabResult(**_to_model_kwargs(r, _LAB_FIELDS)) for r in records]

    def add_lab_result(self, lab: LabResult) -> LabResult:
        records = self._read_records("labs.md")
        new_id = self._next_id(records)
        rec = {
            "id": str(new_id),
            "test_name": lab.test_name,
            "value": str(lab.value),
            "unit": lab.unit or "",
            "ref_range_low": str(lab.ref_range_low) if lab.ref_range_low is not None else "",
            "ref_range_high": str(lab.ref_range_high) if lab.ref_range_high is not None else "",
            "ref_range_text": lab.ref_range_text or "",
            "flag": lab.flag,
            "test_date": lab.test_date,
            "notes": lab.notes or "",
            "created_at": lab.created_at,
        }
        records.insert(0, rec)
        self._write_records("labs.md", records)
        lab.id = new_id
        return lab

    def get_lab_trend(self, test_name: str) -> list[LabResult]:
        records = self._read_records("labs.md")
        records = [r for r in records if test_name.lower() in r.get("test_name", "").lower()]
        records.sort(key=lambda r: r.get("test_date", ""))  # ascending for trend
        return [LabResult(**_to_model_kwargs(r, _LAB_FIELDS)) for r in records]

    # ------------------------------------------------------------------
    # Symptoms
    # ------------------------------------------------------------------

    def get_symptoms(self, limit: int = 50) -> list[Symptom]:
        records = self._read_records("symptoms.md")
        records.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
        records = records[:limit]
        return [Symptom(**_to_model_kwargs(r, _SYMPTOM_FIELDS)) for r in records]

    def get_recent_symptoms(self, limit: int = 10) -> list[Symptom]:
        return self.get_symptoms(limit=limit)

    def add_symptom(self, symptom: Symptom) -> Symptom:
        records = self._read_records("symptoms.md")
        new_id = self._next_id(records)
        rec = {
            "id": str(new_id),
            "symptom": symptom.symptom,
            "severity": str(symptom.severity),
            "body_area": symptom.body_area or "",
            "duration": symptom.duration or "",
            "context": symptom.context or "",
            "timestamp": symptom.timestamp,
        }
        records.insert(0, rec)
        self._write_records("symptoms.md", records)
        symptom.id = new_id
        return symptom

    # ------------------------------------------------------------------
    # Conversations
    # ------------------------------------------------------------------

    def save_message(self, message: ConversationMessage) -> ConversationMessage:
        records = self._read_records("conversations.md")
        new_id = self._next_id(records)
        rec = {
            "id": str(new_id),
            "role": message.role,
            "interface": message.interface,
            "timestamp": message.timestamp,
            "_body": message.content,
        }
        records.append(rec)  # append (oldest first in file)
        self._write_records("conversations.md", records)
        message.id = new_id
        return message

    def get_recent_conversation(
        self,
        limit: int = 20,
        interface: Optional[str] = None,
    ) -> list[ConversationMessage]:
        records = self._read_records("conversations.md")
        if interface:
            records = [r for r in records if r.get("interface") == interface]
        # Sort newest-first, then take limit, then reverse to chronological
        records.sort(key=lambda r: r.get("timestamp", ""), reverse=True)
        records = records[:limit]
        records.reverse()
        result = []
        for rec in records:
            kwargs = _to_model_kwargs(rec, _CONV_FIELDS)
            kwargs["content"] = rec.get("_body", "")
            result.append(ConversationMessage(**kwargs))
        return result

    def clear_conversation(self, interface: Optional[str] = None) -> int:
        records = self._read_records("conversations.md")
        if interface:
            kept = [r for r in records if r.get("interface") != interface]
            deleted = len(records) - len(kept)
        else:
            kept = []
            deleted = len(records)
        self._write_records("conversations.md", kept)
        return deleted

    # ------------------------------------------------------------------
    # Documents
    # ------------------------------------------------------------------

    def _doc_filename(self, doc_id: int, title: str) -> str:
        safe = re.sub(r"[^\w\-]", "-", title.lower())[:40].strip("-")
        return f"{doc_id:03d}_{safe}.md"

    def _find_doc_file(self, doc_id: int) -> Optional[Path]:
        prefix = f"{doc_id:03d}_"
        for p in self.docs_dir.iterdir():
            if p.name.startswith(prefix) and p.suffix == ".md":
                return p
        return None

    def _parse_doc_file(self, path: Path) -> Optional[Document]:
        text = path.read_text(encoding="utf-8")
        # Format: frontmatter between --- delimiters, then content
        parts = re.split(r"^---\s*$", text, maxsplit=2, flags=re.MULTILINE)
        if len(parts) < 3:
            # Fallback: parse as single record
            records = self._parse_records("# Documents\n" + text)
            if not records:
                return None
            rec = records[0]
            kwargs = _to_model_kwargs(rec, _DOC_FIELDS)
            kwargs["content"] = rec.get("_body", "")
            return Document(**kwargs)
        # parts[0] is empty/pre-matter, parts[1] is frontmatter, parts[2] is content
        frontmatter = parts[1].strip()
        content = parts[2].strip()
        record: dict = {}
        for line in frontmatter.splitlines():
            if ": " in line:
                k, v = line.split(": ", 1)
                record[k.strip()] = self._unescape(v.strip())
            elif line.endswith(":"):
                record[line.rstrip(":").strip()] = ""
        kwargs = _to_model_kwargs(record, _DOC_FIELDS)
        kwargs["content"] = content
        return Document(**kwargs)

    def add_document(self, doc: Document) -> Document:
        # Find next ID by scanning existing docs
        existing_ids = []
        for p in self.docs_dir.iterdir():
            if p.suffix == ".md":
                m = re.match(r"^(\d+)_", p.name)
                if m:
                    existing_ids.append(int(m.group(1)))
        new_id = max(existing_ids) + 1 if existing_ids else 1
        filename = self._doc_filename(new_id, doc.title)
        path = self.docs_dir / filename

        # Write in frontmatter + content format
        lines = ["---"]
        fields = {
            "id": str(new_id),
            "title": doc.title,
            "doc_type": doc.doc_type,
            "doc_date": doc.doc_date,
            "source_file": doc.source_file or "",
            "ingested_at": doc.ingested_at,
        }
        for k, v in fields.items():
            lines.append(f"{k}: {self._escape(v)}")
        lines.append("---")
        lines.append("")
        lines.append(doc.content)
        lines.append("")
        path.write_text("\n".join(lines), encoding="utf-8")

        doc.id = new_id
        return doc

    def get_documents(self, limit: int = 20) -> list[Document]:
        docs = []
        for p in sorted(self.docs_dir.iterdir()):
            if p.suffix == ".md":
                try:
                    d = self._parse_doc_file(p)
                    if d:
                        docs.append(d)
                except Exception:
                    pass
        docs.sort(key=lambda d: d.doc_date, reverse=True)
        return docs[:limit]

    def get_recent_documents(self, limit: int = 5) -> list[Document]:
        docs = []
        for p in self.docs_dir.iterdir():
            if p.suffix == ".md":
                try:
                    d = self._parse_doc_file(p)
                    if d:
                        docs.append(d)
                except Exception:
                    pass
        docs.sort(key=lambda d: d.ingested_at, reverse=True)
        return docs[:limit]

    def get_document(self, doc_id: int) -> Optional[Document]:
        path = self._find_doc_file(doc_id)
        if path is None:
            return None
        return self._parse_doc_file(path)

    def delete_document(self, doc_id: int) -> bool:
        path = self._find_doc_file(doc_id)
        if path is None:
            return False
        path.unlink()
        return True
