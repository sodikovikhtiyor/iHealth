#!/usr/bin/env python3
"""
Personal Health Agent — CLI tool for Mac terminal.
Stores data in JSON/Markdown files compatible with Obsidian.
Uses Claude API for intelligent health conversations.
"""

import os
import sys
import json
import hashlib
from datetime import datetime, date
from pathlib import Path
from typing import Optional

import anthropic

# ─── Configuration ───────────────────────────────────────────────────────────

DATA_DIR = Path.home() / "HealthAgent"
PROFILE_FILE = DATA_DIR / "profile.json"
SYMPTOMS_FILE = DATA_DIR / "symptoms.json"
CONVERSATIONS_FILE = DATA_DIR / "conversations.json"
DOCS_DIR = DATA_DIR / "documents"
NOTES_DIR = DATA_DIR / "notes"
MODEL = "claude-sonnet-4-20250514"
MAX_TOKENS = 4096

# ─── Colors & formatting ────────────────────────────────────────────────────

class C:
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    RESET = "\033[0m"

def header(text: str):
    print(f"\n{C.BOLD}{C.CYAN}{'─' * 60}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}  {text}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}{'─' * 60}{C.RESET}\n")

def success(text: str):
    print(f"  {C.GREEN}✓{C.RESET} {text}")

def warn(text: str):
    print(f"  {C.YELLOW}⚠{C.RESET} {text}")

def error(text: str):
    print(f"  {C.RED}✗{C.RESET} {text}")

def info(text: str):
    print(f"  {C.BLUE}ℹ{C.RESET} {text}")

def agent_says(text: str):
    print(f"\n{C.BOLD}{C.GREEN}  🩺 Health Agent:{C.RESET}")
    for line in text.split("\n"):
        print(f"  {C.WHITE}{line}{C.RESET}")
    print()

def you_prompt() -> str:
    return input(f"{C.BOLD}{C.BLUE}  You → {C.RESET}")


# ─── Data layer ──────────────────────────────────────────────────────────────

def ensure_dirs():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    NOTES_DIR.mkdir(parents=True, exist_ok=True)

def load_json(path: Path) -> dict | list:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {} if "profile" in path.name else []

def save_json(path: Path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


# ─── Health Profile ──────────────────────────────────────────────────────────

DEFAULT_PROFILE = {
    "name": "",
    "date_of_birth": "",
    "sex": "",
    "blood_type": "",
    "height_cm": "",
    "weight_kg": "",
    "allergies": [],
    "chronic_conditions": [],
    "current_medications": [],
    "past_surgeries": [],
    "family_history": [],
    "lifestyle": {
        "smoking": "",
        "alcohol": "",
        "exercise": "",
        "sleep_hours": ""
    },
    "emergency_contact": "",
    "last_updated": ""
}

def setup_profile():
    """Interactive profile setup / update."""
    header("Health Profile Setup")
    profile = load_json(PROFILE_FILE)
    if not profile:
        profile = DEFAULT_PROFILE.copy()
        info("Let's set up your health profile. Press Enter to skip any field.\n")
    else:
        info("Updating profile. Press Enter to keep existing values.\n")

    def ask(label: str, key: str, current=""):
        val = current if current else profile.get(key, "")
        prompt_text = f"  {label}"
        if val:
            prompt_text += f" {C.DIM}[{val}]{C.RESET}"
        prompt_text += ": "
        new_val = input(prompt_text).strip()
        return new_val if new_val else val

    def ask_list(label: str, key: str):
        current = profile.get(key, [])
        if current:
            print(f"  Current {label}: {C.DIM}{', '.join(current)}{C.RESET}")
        new_val = input(f"  {label} (comma-separated, Enter to keep): ").strip()
        if new_val:
            return [x.strip() for x in new_val.split(",") if x.strip()]
        return current

    profile["name"] = ask("Name", "name")
    profile["date_of_birth"] = ask("Date of birth (YYYY-MM-DD)", "date_of_birth")
    profile["sex"] = ask("Sex (M/F/Other)", "sex")
    profile["blood_type"] = ask("Blood type", "blood_type")
    profile["height_cm"] = ask("Height (cm)", "height_cm")
    profile["weight_kg"] = ask("Weight (kg)", "weight_kg")

    print()
    profile["allergies"] = ask_list("Allergies", "allergies")
    profile["chronic_conditions"] = ask_list("Chronic conditions", "chronic_conditions")
    profile["current_medications"] = ask_list("Current medications", "current_medications")
    profile["past_surgeries"] = ask_list("Past surgeries", "past_surgeries")
    profile["family_history"] = ask_list("Family history", "family_history")

    print(f"\n  {C.BOLD}Lifestyle:{C.RESET}")
    ls = profile.get("lifestyle", {})
    ls["smoking"] = ask("Smoking", "smoking", ls.get("smoking", ""))
    ls["alcohol"] = ask("Alcohol", "alcohol", ls.get("alcohol", ""))
    ls["exercise"] = ask("Exercise frequency", "exercise", ls.get("exercise", ""))
    ls["sleep_hours"] = ask("Avg sleep hours", "sleep_hours", ls.get("sleep_hours", ""))
    profile["lifestyle"] = ls

    profile["emergency_contact"] = ask("Emergency contact", "emergency_contact")
    profile["last_updated"] = datetime.now().isoformat()

    save_json(PROFILE_FILE, profile)
    _export_profile_md(profile)
    success("Profile saved!")


def _export_profile_md(profile: dict):
    """Export profile as Obsidian-friendly Markdown."""
    md = f"""---
tags: [health, profile]
updated: {profile.get('last_updated', '')}
---

# 🏥 Health Profile — {profile.get('name', 'Unknown')}

| Field | Value |
|-------|-------|
| Date of birth | {profile.get('date_of_birth', '-')} |
| Sex | {profile.get('sex', '-')} |
| Blood type | {profile.get('blood_type', '-')} |
| Height | {profile.get('height_cm', '-')} cm |
| Weight | {profile.get('weight_kg', '-')} kg |

## Allergies
{_md_list(profile.get('allergies', []))}

## Chronic Conditions
{_md_list(profile.get('chronic_conditions', []))}

## Current Medications
{_md_list(profile.get('current_medications', []))}

## Past Surgeries
{_md_list(profile.get('past_surgeries', []))}

## Family History
{_md_list(profile.get('family_history', []))}

## Lifestyle
- Smoking: {profile.get('lifestyle', {}).get('smoking', '-')}
- Alcohol: {profile.get('lifestyle', {}).get('alcohol', '-')}
- Exercise: {profile.get('lifestyle', {}).get('exercise', '-')}
- Sleep: {profile.get('lifestyle', {}).get('sleep_hours', '-')} hrs

## Emergency Contact
{profile.get('emergency_contact', '-')}
"""
    (NOTES_DIR / "Health Profile.md").write_text(md, encoding="utf-8")


def _md_list(items: list) -> str:
    if not items:
        return "- None recorded"
    return "\n".join(f"- {item}" for item in items)


# ─── Symptom Tracker ─────────────────────────────────────────────────────────

def log_symptom():
    """Log a symptom with severity and notes."""
    header("Log Symptom")
    symptoms = load_json(SYMPTOMS_FILE)

    symptom = input("  Symptom: ").strip()
    if not symptom:
        return

    severity = input("  Severity (1-10): ").strip()
    body_area = input("  Body area: ").strip()
    notes = input("  Notes (triggers, context): ").strip()

    entry = {
        "id": hashlib.md5(f"{datetime.now().isoformat()}{symptom}".encode()).hexdigest()[:8],
        "timestamp": datetime.now().isoformat(),
        "date": date.today().isoformat(),
        "symptom": symptom,
        "severity": int(severity) if severity.isdigit() else None,
        "body_area": body_area,
        "notes": notes
    }

    symptoms.append(entry)
    save_json(SYMPTOMS_FILE, symptoms)
    _export_symptoms_md(symptoms)
    success(f"Logged: {symptom} (severity {severity})")


def view_symptoms():
    """View recent symptoms."""
    symptoms = load_json(SYMPTOMS_FILE)
    if not symptoms:
        info("No symptoms logged yet.")
        return

    header("Recent Symptoms")
    for s in symptoms[-15:]:
        sev = s.get("severity", "?")
        sev_color = C.RED if isinstance(sev, int) and sev >= 7 else C.YELLOW if isinstance(sev, int) and sev >= 4 else C.GREEN
        print(f"  {C.DIM}{s['date']}{C.RESET}  {sev_color}[{sev}/10]{C.RESET}  {C.BOLD}{s['symptom']}{C.RESET}  {C.DIM}{s.get('body_area', '')}{C.RESET}")
        if s.get("notes"):
            print(f"           {C.DIM}↳ {s['notes']}{C.RESET}")


def _export_symptoms_md(symptoms: list):
    """Export symptoms as Obsidian-friendly Markdown."""
    md = f"""---
tags: [health, symptoms, tracker]
updated: {datetime.now().isoformat()}
---

# 📋 Symptom Log

| Date | Symptom | Severity | Area | Notes |
|------|---------|----------|------|-------|
"""
    for s in symptoms[-50:]:
        md += f"| {s['date']} | {s['symptom']} | {s.get('severity', '-')}/10 | {s.get('body_area', '-')} | {s.get('notes', '-')} |\n"

    (NOTES_DIR / "Symptom Log.md").write_text(md, encoding="utf-8")


# ─── Document Ingestion ──────────────────────────────────────────────────────

def ingest_document():
    """Ingest a medical document (PDF text, lab results, notes)."""
    header("Ingest Medical Document")

    print("  Document types:")
    print(f"    {C.CYAN}1{C.RESET} Lab results")
    print(f"    {C.CYAN}2{C.RESET} Doctor's notes / discharge summary")
    print(f"    {C.CYAN}3{C.RESET} Prescription")
    print(f"    {C.CYAN}4{C.RESET} Imaging report")
    print(f"    {C.CYAN}5{C.RESET} Other")
    print()

    doc_type_map = {"1": "lab_results", "2": "doctor_notes", "3": "prescription", "4": "imaging", "5": "other"}
    choice = input("  Type (1-5): ").strip()
    doc_type = doc_type_map.get(choice, "other")

    print()
    info("You can either paste text content or provide a file path.")
    method = input("  [P]aste text or [F]ile path? ").strip().lower()

    content = ""
    source_file = ""

    if method == "f":
        file_path = input("  File path: ").strip().strip("'\"")
        p = Path(file_path).expanduser()
        if not p.exists():
            error(f"File not found: {p}")
            return
        if p.suffix.lower() == ".pdf":
            try:
                import subprocess
                # Try using Python to extract text; fallback to reading raw
                result = subprocess.run(
                    ["python3", "-c", f"""
import sys
try:
    import PyPDF2
    reader = PyPDF2.PdfReader("{p}")
    for page in reader.pages:
        print(page.extract_text() or "")
except ImportError:
    try:
        import fitz
        doc = fitz.open("{p}")
        for page in doc:
            print(page.get_text())
    except ImportError:
        print("PDF_EXTRACT_FAILED")
"""],
                    capture_output=True, text=True, timeout=30
                )
                content = result.stdout.strip()
                if content == "PDF_EXTRACT_FAILED" or not content:
                    warn("Could not extract PDF text. Install PyPDF2 or PyMuPDF:")
                    warn("  pip install PyPDF2  or  pip install PyMuPDF")
                    info("You can paste the text content manually instead.")
                    content = _multiline_input("  Paste content (empty line to finish):\n")
            except Exception as e:
                error(f"PDF extraction failed: {e}")
                content = _multiline_input("  Paste content (empty line to finish):\n")
        else:
            content = p.read_text(encoding="utf-8", errors="replace")
        source_file = str(p)
    else:
        content = _multiline_input("  Paste content (empty line to finish):\n")

    if not content.strip():
        error("No content provided.")
        return

    doc_title = input("  Document title/description: ").strip()
    doc_date = input(f"  Document date (YYYY-MM-DD) [{date.today().isoformat()}]: ").strip()
    if not doc_date:
        doc_date = date.today().isoformat()

    # Save document
    doc_id = hashlib.md5(f"{datetime.now().isoformat()}{doc_title}".encode()).hexdigest()[:8]
    doc_entry = {
        "id": doc_id,
        "type": doc_type,
        "title": doc_title,
        "date": doc_date,
        "ingested_at": datetime.now().isoformat(),
        "source_file": source_file,
        "content": content
    }

    # Save to docs index
    docs_index_path = DATA_DIR / "documents_index.json"
    docs = load_json(docs_index_path) if docs_index_path.exists() else []
    docs.append(doc_entry)
    save_json(docs_index_path, docs)

    # Export as Obsidian note
    _export_document_md(doc_entry)

    success(f"Document ingested: {doc_title} [{doc_type}]")

    # Offer to analyze with Claude
    analyze = input(f"\n  {C.CYAN}Analyze this document with AI? (y/n): {C.RESET}").strip().lower()
    if analyze == "y":
        _analyze_document(doc_entry)


def _multiline_input(prompt: str) -> str:
    print(prompt)
    lines = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    return "\n".join(lines)


def _export_document_md(doc: dict):
    type_emoji = {"lab_results": "🧪", "doctor_notes": "📝", "prescription": "💊", "imaging": "🔬", "other": "📄"}
    emoji = type_emoji.get(doc["type"], "📄")

    md = f"""---
tags: [health, document, {doc['type']}]
date: {doc['date']}
ingested: {doc['ingested_at']}
type: {doc['type']}
---

# {emoji} {doc['title']}

**Date:** {doc['date']}
**Type:** {doc['type'].replace('_', ' ').title()}
**Source:** {doc.get('source_file', 'manual input')}

## Content

{doc['content']}
"""
    safe_title = "".join(c if c.isalnum() or c in " -_" else "_" for c in doc["title"])
    (NOTES_DIR / f"{doc['date']} {safe_title}.md").write_text(md, encoding="utf-8")


def _analyze_document(doc: dict):
    """Use Claude to analyze a medical document."""
    profile = load_json(PROFILE_FILE)
    profile_context = json.dumps(profile, ensure_ascii=False) if profile else "No profile set up yet."

    system_prompt = _build_system_prompt(profile_context)

    msg = f"""Please analyze this medical document for me. Explain what each result means, 
highlight anything abnormal or concerning, and relate it to my health profile if relevant.

Document type: {doc['type'].replace('_', ' ').title()}
Document date: {doc['date']}
Document title: {doc['title']}

Content:
{doc['content']}"""

    _call_claude_and_print(system_prompt, msg)


# ─── AI Conversation ─────────────────────────────────────────────────────────

def _build_system_prompt(profile_context: str) -> str:
    return f"""You are a personal health assistant for one specific person. You know their complete health profile and history. You provide thoughtful, medically-informed responses while always noting you are an AI, not a licensed physician.

CRITICAL RULES:
1. Always add a brief disclaimer when giving medical advice: remind that you're an AI assistant and serious concerns should be discussed with a real doctor.
2. Be specific and personalized — reference the user's conditions, medications, and history when relevant.
3. When analyzing lab results, explain what each value means, whether it's normal, and what abnormal values could indicate.
4. Track patterns across symptoms and flag when something might need attention.
5. Use clear, accessible language but don't oversimplify — the user wants to understand their health deeply.
6. If you notice potential drug interactions or contraindications with their current medications, always flag them.
7. Be empathetic and supportive, not alarmist.

USER'S HEALTH PROFILE:
{profile_context}

The current date is {date.today().isoformat()}.

Respond in the same language the user writes in (Russian, English, Uzbek, etc.)."""


def _get_health_context() -> str:
    """Gather all health context for the AI."""
    profile = load_json(PROFILE_FILE)
    symptoms = load_json(SYMPTOMS_FILE)
    
    docs_index_path = DATA_DIR / "documents_index.json"
    docs = load_json(docs_index_path) if docs_index_path.exists() else []

    context_parts = []

    if profile:
        context_parts.append(f"HEALTH PROFILE:\n{json.dumps(profile, ensure_ascii=False, indent=2)}")

    if symptoms:
        recent = symptoms[-20:]
        context_parts.append(f"RECENT SYMPTOMS ({len(recent)} of {len(symptoms)} total):\n{json.dumps(recent, ensure_ascii=False, indent=2)}")

    if docs:
        # Include last 5 documents (summaries for context window management)
        recent_docs = docs[-5:]
        for d in recent_docs:
            # Truncate very long documents
            content = d.get("content", "")
            if len(content) > 3000:
                content = content[:3000] + "\n... [truncated]"
            context_parts.append(
                f"MEDICAL DOCUMENT — {d['title']} ({d['date']}, {d['type']}):\n{content}"
            )

    return "\n\n---\n\n".join(context_parts) if context_parts else "No health data recorded yet."


def chat():
    """Main conversational loop with Claude."""
    header("Health Agent Chat")
    info("Talk to your health agent. Type 'exit' to return to menu.\n")

    profile = load_json(PROFILE_FILE)
    profile_context = json.dumps(profile, ensure_ascii=False) if profile else "No profile set up yet."
    system_prompt = _build_system_prompt(profile_context)

    health_context = _get_health_context()
    
    conversation_history = []

    # Inject health context as first user message context
    initial_context = f"""[HEALTH CONTEXT — This is my complete health data for reference. Don't repeat it back to me, just use it to inform your responses.]

{health_context}

---

Hello! I'd like to discuss my health."""

    conversation_history.append({"role": "user", "content": initial_context})

    # Get initial greeting
    _call_claude_stream(system_prompt, conversation_history)

    while True:
        try:
            user_input = you_prompt()
        except (KeyboardInterrupt, EOFError):
            print()
            break

        if not user_input.strip():
            continue
        if user_input.strip().lower() in ("exit", "quit", "bye", "/exit"):
            info("Ending chat session.")
            break

        conversation_history.append({"role": "user", "content": user_input})

        _call_claude_stream(system_prompt, conversation_history)


def _call_claude_stream(system_prompt: str, conversation_history: list):
    """Call Claude API with streaming and append response to history."""
    try:
        client = anthropic.Anthropic()
        print(f"\n{C.BOLD}{C.GREEN}  🩺 Health Agent:{C.RESET}")

        full_response = ""
        with client.messages.stream(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=system_prompt,
            messages=conversation_history
        ) as stream:
            first_chunk = True
            for text in stream.text_stream:
                if first_chunk:
                    sys.stdout.write("  ")
                    first_chunk = False
                # Indent new lines for visual consistency
                formatted = text.replace("\n", "\n  ")
                sys.stdout.write(formatted)
                sys.stdout.flush()
                full_response += text

        print("\n")
        conversation_history.append({"role": "assistant", "content": full_response})

        # Save conversation
        _save_conversation_turn(conversation_history[-2:])

    except anthropic.AuthenticationError:
        error("Invalid API key. Set ANTHROPIC_API_KEY environment variable.")
        error("  export ANTHROPIC_API_KEY='your-key-here'")
    except anthropic.APIError as e:
        error(f"API error: {e}")
    except Exception as e:
        error(f"Unexpected error: {e}")


def _call_claude_and_print(system_prompt: str, user_msg: str):
    """One-shot Claude call with streaming output."""
    messages = [{"role": "user", "content": user_msg}]
    _call_claude_stream(system_prompt, messages)


def _save_conversation_turn(turns: list):
    """Append conversation turns to history."""
    convos = load_json(CONVERSATIONS_FILE) if CONVERSATIONS_FILE.exists() else []
    convos.append({
        "timestamp": datetime.now().isoformat(),
        "turns": [{"role": t["role"], "content": t["content"][:500]} for t in turns]
    })
    # Keep last 200 conversation turns
    if len(convos) > 200:
        convos = convos[-200:]
    save_json(CONVERSATIONS_FILE, convos)


# ─── Quick Actions ────────────────────────────────────────────────────────────

def quick_question():
    """Ask a quick one-off health question."""
    header("Quick Health Question")
    question = input("  Your question: ").strip()
    if not question:
        return

    profile = load_json(PROFILE_FILE)
    profile_context = json.dumps(profile, ensure_ascii=False) if profile else "No profile."
    system_prompt = _build_system_prompt(profile_context)

    health_context = _get_health_context()
    full_msg = f"[My health context: {health_context}]\n\nQuestion: {question}"

    _call_claude_and_print(system_prompt, full_msg)


def show_summary():
    """Show a health summary overview."""
    header("Health Summary")

    profile = load_json(PROFILE_FILE)
    if profile and profile.get("name"):
        print(f"  {C.BOLD}Patient:{C.RESET} {profile['name']}")
        if profile.get("date_of_birth"):
            print(f"  {C.BOLD}DOB:{C.RESET} {profile['date_of_birth']}")
        if profile.get("blood_type"):
            print(f"  {C.BOLD}Blood type:{C.RESET} {profile['blood_type']}")

        if profile.get("allergies"):
            print(f"\n  {C.RED}Allergies:{C.RESET} {', '.join(profile['allergies'])}")
        if profile.get("chronic_conditions"):
            print(f"  {C.YELLOW}Conditions:{C.RESET} {', '.join(profile['chronic_conditions'])}")
        if profile.get("current_medications"):
            print(f"  {C.BLUE}Medications:{C.RESET} {', '.join(profile['current_medications'])}")
    else:
        warn("No profile set up yet. Run 'profile' to create one.")

    symptoms = load_json(SYMPTOMS_FILE)
    if symptoms:
        print(f"\n  {C.BOLD}Symptom entries:{C.RESET} {len(symptoms)}")
        recent = symptoms[-3:]
        for s in recent:
            print(f"    {C.DIM}{s['date']}{C.RESET} — {s['symptom']} ({s.get('severity', '?')}/10)")

    docs_path = DATA_DIR / "documents_index.json"
    if docs_path.exists():
        docs = load_json(docs_path)
        print(f"  {C.BOLD}Documents:{C.RESET} {len(docs)}")

    print()


# ─── Main Menu ────────────────────────────────────────────────────────────────

BANNER = f"""
{C.BOLD}{C.GREEN}
  ╔══════════════════════════════════════════╗
  ║     🩺  Personal Health Agent  🩺        ║
  ║     Your AI-powered health companion     ║
  ╚══════════════════════════════════════════╝
{C.RESET}
{C.DIM}  ⚠ AI assistant — not a substitute for professional medical advice.{C.RESET}
{C.DIM}  📂 Data stored in: ~/HealthAgent{C.RESET}
{C.DIM}  📓 Open ~/HealthAgent/notes in Obsidian for visual display{C.RESET}
"""

MENU = f"""
  {C.BOLD}Commands:{C.RESET}
    {C.CYAN}chat{C.RESET}       — Talk to your health agent
    {C.CYAN}ask{C.RESET}        — Quick one-off health question
    {C.CYAN}profile{C.RESET}    — Set up / update health profile
    {C.CYAN}symptom{C.RESET}    — Log a symptom
    {C.CYAN}symptoms{C.RESET}   — View symptom history
    {C.CYAN}ingest{C.RESET}     — Add a medical document
    {C.CYAN}summary{C.RESET}    — View health overview
    {C.CYAN}help{C.RESET}       — Show this menu
    {C.CYAN}exit{C.RESET}       — Quit
"""

def main():
    ensure_dirs()

    # Check API key
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(BANNER)
        error("ANTHROPIC_API_KEY not set!")
        info("Run: export ANTHROPIC_API_KEY='your-key-here'")
        info("Get your key at: https://console.anthropic.com/")
        sys.exit(1)

    print(BANNER)

    # First run check
    if not PROFILE_FILE.exists():
        info("Welcome! Let's start by setting up your health profile.\n")
        setup = input(f"  Set up profile now? (y/n): ").strip().lower()
        if setup == "y":
            setup_profile()

    print(MENU)

    while True:
        try:
            cmd = input(f"{C.BOLD}{C.MAGENTA}  health-agent ❯ {C.RESET}").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print(f"\n\n  {C.DIM}Goodbye! Take care of your health 💚{C.RESET}\n")
            break

        if not cmd:
            continue

        match cmd:
            case "chat" | "c":
                chat()
                print(MENU)
            case "ask" | "a" | "q":
                quick_question()
            case "profile" | "p":
                setup_profile()
            case "symptom" | "s" | "log":
                log_symptom()
            case "symptoms" | "ss" | "history":
                view_symptoms()
            case "ingest" | "i" | "doc" | "upload":
                ingest_document()
            case "summary" | "sum":
                show_summary()
            case "help" | "h" | "?":
                print(MENU)
            case "exit" | "quit" | "x":
                print(f"\n  {C.DIM}Goodbye! Take care of your health 💚{C.RESET}\n")
                break
            case _:
                warn(f"Unknown command: {cmd}. Type 'help' for options.")


if __name__ == "__main__":
    main()
