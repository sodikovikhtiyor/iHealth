"""Typer CLI interface for iHealth."""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich import box

from ihealth.db.engine import db_context, init_db

app = typer.Typer(
    name="ihealth",
    help="iHealth - Personal Health Care AI Agent",
    no_args_is_help=True,
)
console = Console()


def run_async(coro):
    """Run an async coroutine from a sync Typer command."""
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Helper: ensure DB is initialized
# ---------------------------------------------------------------------------

async def _ensure_db():
    await init_db()


# ---------------------------------------------------------------------------
# Chat command (interactive loop)
# ---------------------------------------------------------------------------

SLASH_COMMANDS_HELP = """\
Available slash commands:
  /profile     Show your health profile
  /conditions  List conditions
  /meds        List medications
  /allergies   List allergies
  /labs        List recent lab results
  /symptoms    List recent symptoms
  /docs        List medical documents
  /log         Log a new symptom interactively
  /ingest      Add a medical document (paste text or file path)
  /clear       Clear conversation history
  /help        Show this help
  /quit        Exit chat
"""


async def _chat_loop(interface: str = "cli"):
    await init_db()
    from ihealth.services import conversation as conv_svc
    from ihealth.services import profile as prof_svc
    from ihealth.services import labs as labs_svc
    from ihealth.services import symptoms as sym_svc

    console.print(Panel(
        "[bold green]iHealth[/bold green] - Personal Health AI\n"
        "Type your message or use /help for commands. /quit to exit.",
        box=box.ROUNDED,
    ))

    async with db_context() as db:
        while True:
            try:
                user_input = console.input("[bold cyan]You:[/bold cyan] ").strip()
            except (KeyboardInterrupt, EOFError):
                console.print("\n[dim]Goodbye![/dim]")
                break

            if not user_input:
                continue

            # --- Slash commands ---
            if user_input.startswith("/"):
                cmd = user_input.lower().split()[0]

                if cmd in ("/quit", "/exit", "/q"):
                    console.print("[dim]Goodbye![/dim]")
                    break

                elif cmd == "/help":
                    console.print(SLASH_COMMANDS_HELP)

                elif cmd == "/clear":
                    count = await conv_svc.clear_history(db, interface=interface)
                    console.print(f"[dim]Cleared {count} messages.[/dim]")

                elif cmd == "/profile":
                    profile = await prof_svc.get_or_create_profile(db)
                    _print_profile(profile)

                elif cmd == "/conditions":
                    conditions = await prof_svc.list_conditions(db)
                    _print_conditions(conditions)

                elif cmd == "/meds":
                    meds = await prof_svc.list_medications(db)
                    _print_medications(meds)

                elif cmd == "/allergies":
                    allergies = await prof_svc.list_allergies(db)
                    _print_allergies(allergies)

                elif cmd == "/labs":
                    labs = await labs_svc.list_lab_results(db, limit=20)
                    _print_labs(labs)

                elif cmd == "/symptoms":
                    symptoms = await sym_svc.list_symptoms(db, limit=20)
                    _print_symptoms(symptoms)

                elif cmd == "/log":
                    await _interactive_log_symptom(db)

                elif cmd == "/docs":
                    from ihealth.services import documents as docs_svc
                    docs = await docs_svc.list_documents(db, limit=20)
                    _print_documents(docs)

                elif cmd == "/ingest":
                    await _interactive_ingest_document(db)

                else:
                    console.print(f"[red]Unknown command: {cmd}[/red]. Type /help for help.")

                continue

            # --- AI response (streaming) ---
            console.print()
            with console.status("[dim]iHealth is thinking...[/dim]"):
                response = await conv_svc.chat(user_input, db, interface=interface, stream=False)

            console.print(Panel(
                Markdown(response),
                title="[bold green]iHealth[/bold green]",
                border_style="green",
                box=box.ROUNDED,
            ))
            console.print()


async def _interactive_log_symptom(db):
    from ihealth.services import symptoms as sym_svc
    console.print("[bold]Log a symptom[/bold]")
    symptom = console.input("Symptom name: ").strip()
    if not symptom:
        console.print("[red]Cancelled.[/red]")
        return

    sev_str = console.input("Severity (1-10, default 5): ").strip() or "5"
    try:
        severity = int(sev_str)
    except ValueError:
        severity = 5

    body_area = console.input("Body area (optional): ").strip() or None
    duration = console.input("Duration (optional, e.g. '2 hours'): ").strip() or None
    context = console.input("Context/notes (optional): ").strip() or None

    s = await sym_svc.log_symptom(
        db, symptom, severity, body_area=body_area, duration=duration, context=context
    )
    console.print(f"[green]Logged:[/green] {s.symptom} (severity {s.severity}/10)")


async def _interactive_ingest_document(db):
    from ihealth.services import documents as docs_svc
    console.print("[bold]Ingest Medical Document[/bold]")
    console.print("Types: 1=Lab results  2=Doctor notes  3=Prescription  4=Imaging  5=Other")
    type_choice = console.input("Type (1-5, default 5): ").strip() or "5"
    doc_type = docs_svc.DOC_TYPES.get(type_choice, "other")

    method = console.input("[P]aste text or [F]ile path? ").strip().lower()
    content = ""
    source_file = None

    if method == "f":
        file_path = console.input("File path: ").strip().strip("'\"")
        try:
            content, source_file = docs_svc.read_file_content(file_path)
            console.print(f"[green]Read {len(content)} characters from file.[/green]")
        except Exception as e:
            console.print(f"[red]Error reading file: {e}[/red]")
            return
    else:
        console.print("Paste content below. Enter a blank line when done:")
        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)
        content = "\n".join(lines)

    if not content.strip():
        console.print("[red]No content provided. Cancelled.[/red]")
        return

    title = console.input("Document title/description: ").strip()
    if not title:
        console.print("[red]Title required. Cancelled.[/red]")
        return

    from datetime import date as _date
    default_date = _date.today().isoformat()
    doc_date = console.input(f"Document date (YYYY-MM-DD) [{default_date}]: ").strip() or default_date

    doc = await docs_svc.ingest_document(db, title, content, doc_type=doc_type, doc_date=doc_date, source_file=source_file)
    console.print(f"[green]Document ingested:[/green] {doc.title} [{doc.doc_type}]")

    analyze = console.input("Analyze with AI now? (y/n): ").strip().lower()
    if analyze == "y":
        with console.status("[dim]Analyzing document...[/dim]"):
            analysis = await docs_svc.analyze_document(db, doc)
        console.print(Panel(
            Markdown(analysis),
            title="[bold green]Document Analysis[/bold green]",
            border_style="green",
            box=box.ROUNDED,
        ))


# ---------------------------------------------------------------------------
# Rich print helpers
# ---------------------------------------------------------------------------

def _print_profile(profile):
    import json as _json
    table = Table(title="Health Profile", box=box.SIMPLE)
    table.add_column("Field", style="bold")
    table.add_column("Value")

    def _parse_list(raw):
        if not raw:
            return None
        try:
            items = _json.loads(raw)
            return ", ".join(items) if items else None
        except Exception:
            return raw

    fields = [
        ("Name", profile.name),
        ("Date of Birth", profile.date_of_birth),
        ("Sex", profile.sex),
        ("Height", f"{profile.height_cm} cm" if profile.height_cm else None),
        ("Weight", f"{profile.weight_kg} kg" if profile.weight_kg else None),
        ("Blood Type", profile.blood_type),
        ("Emergency Contact", profile.emergency_contact),
        ("Smoking", profile.lifestyle_smoking),
        ("Alcohol", profile.lifestyle_alcohol),
        ("Exercise", profile.lifestyle_exercise),
        ("Sleep", f"{profile.lifestyle_sleep} hrs" if profile.lifestyle_sleep else None),
        ("Past Surgeries", _parse_list(profile.past_surgeries)),
        ("Family History", _parse_list(profile.family_history)),
        ("Notes", profile.notes),
    ]
    for field, val in fields:
        if val:
            table.add_row(field, str(val))
    if not any(v for _, v in fields):
        console.print("[dim]No profile data. Use `ihealth set-profile` to add.[/dim]")
    else:
        console.print(table)


def _print_conditions(conditions):
    if not conditions:
        console.print("[dim]No conditions recorded.[/dim]")
        return
    table = Table(title="Conditions", box=box.SIMPLE)
    table.add_column("ID", style="dim")
    table.add_column("Name", style="bold")
    table.add_column("Status")
    table.add_column("Diagnosed")
    table.add_column("Notes")
    for c in conditions:
        status_style = "green" if c.status == "active" else "dim"
        table.add_row(
            str(c.id), c.name,
            f"[{status_style}]{c.status}[/{status_style}]",
            c.diagnosed_date or "",
            c.notes or "",
        )
    console.print(table)


def _print_medications(meds):
    if not meds:
        console.print("[dim]No medications recorded.[/dim]")
        return
    table = Table(title="Medications", box=box.SIMPLE)
    table.add_column("ID", style="dim")
    table.add_column("Name", style="bold")
    table.add_column("Dosage")
    table.add_column("Frequency")
    table.add_column("Status")
    table.add_column("Notes")
    for m in meds:
        status_style = "green" if m.status == "active" else "dim"
        table.add_row(
            str(m.id), m.name,
            m.dosage or "",
            m.frequency or "",
            f"[{status_style}]{m.status}[/{status_style}]",
            m.notes or "",
        )
    console.print(table)


def _print_allergies(allergies):
    if not allergies:
        console.print("[dim]No allergies recorded.[/dim]")
        return
    table = Table(title="Allergies", box=box.SIMPLE)
    table.add_column("ID", style="dim")
    table.add_column("Allergen", style="bold")
    table.add_column("Reaction")
    table.add_column("Severity")
    for a in allergies:
        sev_style = "red" if a.severity == "severe" else ("yellow" if a.severity == "moderate" else "green")
        table.add_row(
            str(a.id), a.allergen,
            a.reaction or "",
            f"[{sev_style}]{a.severity or ''}[/{sev_style}]",
        )
    console.print(table)


def _print_labs(labs):
    if not labs:
        console.print("[dim]No lab results recorded.[/dim]")
        return
    table = Table(title="Lab Results", box=box.SIMPLE)
    table.add_column("Date")
    table.add_column("Test", style="bold")
    table.add_column("Value")
    table.add_column("Unit")
    table.add_column("Reference")
    table.add_column("Flag")
    for lab in labs:
        flag_style = "red" if lab.flag == "high" else ("blue" if lab.flag == "low" else "green")
        ref = lab.ref_range_text or (
            f"{lab.ref_range_low}–{lab.ref_range_high}"
            if lab.ref_range_low is not None and lab.ref_range_high is not None
            else ""
        )
        table.add_row(
            lab.test_date, lab.test_name,
            str(lab.value), lab.unit or "", ref,
            f"[{flag_style}]{lab.flag}[/{flag_style}]",
        )
    console.print(table)


def _print_symptoms(symptoms):
    if not symptoms:
        console.print("[dim]No symptoms recorded.[/dim]")
        return
    table = Table(title="Recent Symptoms", box=box.SIMPLE)
    table.add_column("When")
    table.add_column("Symptom", style="bold")
    table.add_column("Severity")
    table.add_column("Area")
    table.add_column("Duration")
    for s in symptoms:
        sev_style = "red" if s.severity >= 8 else ("yellow" if s.severity >= 5 else "green")
        ts = s.timestamp[:16] if s.timestamp else ""
        table.add_row(
            ts, s.symptom,
            f"[{sev_style}]{s.severity}/10[/{sev_style}]",
            s.body_area or "",
            s.duration or "",
        )
    console.print(table)


def _print_documents(docs):
    if not docs:
        console.print("[dim]No documents recorded.[/dim]")
        return
    table = Table(title="Medical Documents", box=box.SIMPLE)
    table.add_column("ID", style="dim")
    table.add_column("Date")
    table.add_column("Title", style="bold")
    table.add_column("Type")
    table.add_column("Length")
    for d in docs:
        type_label = d.doc_type.replace("_", " ").title()
        table.add_row(
            str(d.id), d.doc_date, d.title, type_label,
            f"{len(d.content)} chars",
        )
    console.print(table)


# ---------------------------------------------------------------------------
# CLI commands
# ---------------------------------------------------------------------------

@app.command()
def chat(
    interface: str = typer.Option("cli", "--interface", "-i", help="Interface name for conversation history"),
):
    """Start interactive chat with your health AI."""
    run_async(_chat_loop(interface=interface))


@app.command("set-profile")
def set_profile(
    name: Optional[str] = typer.Option(None, "--name", help="Your name"),
    dob: Optional[str] = typer.Option(None, "--dob", help="Date of birth (YYYY-MM-DD)"),
    sex: Optional[str] = typer.Option(None, "--sex", help="Sex (male/female/other)"),
    height: Optional[float] = typer.Option(None, "--height", help="Height in cm"),
    weight: Optional[float] = typer.Option(None, "--weight", help="Weight in kg"),
    blood_type: Optional[str] = typer.Option(None, "--blood-type", help="Blood type (A+, O-, etc.)"),
    smoking: Optional[str] = typer.Option(None, "--smoking", help="Smoking status"),
    alcohol: Optional[str] = typer.Option(None, "--alcohol", help="Alcohol use"),
    exercise: Optional[str] = typer.Option(None, "--exercise", help="Exercise frequency"),
    sleep: Optional[str] = typer.Option(None, "--sleep", help="Avg sleep hours"),
    emergency_contact: Optional[str] = typer.Option(None, "--emergency-contact", help="Emergency contact"),
):
    """Set or update your health profile."""
    async def _run():
        await init_db()
        from ihealth.services.profile import update_profile
        async with db_context() as db:
            profile = await update_profile(
                db,
                name=name,
                date_of_birth=dob,
                sex=sex,
                height_cm=height,
                weight_kg=weight,
                blood_type=blood_type,
                lifestyle_smoking=smoking,
                lifestyle_alcohol=alcohol,
                lifestyle_exercise=exercise,
                lifestyle_sleep=sleep,
                emergency_contact=emergency_contact,
            )
            console.print("[green]Profile updated.[/green]")
            _print_profile(profile)
    run_async(_run())


@app.command("add-condition")
def add_condition(
    name: str = typer.Argument(help="Condition name"),
    status: str = typer.Option("active", "--status", help="active or resolved"),
    diagnosed: Optional[str] = typer.Option(None, "--diagnosed", help="Diagnosed date (YYYY-MM-DD)"),
    notes: Optional[str] = typer.Option(None, "--notes", help="Additional notes"),
):
    """Add a medical condition."""
    async def _run():
        await init_db()
        from ihealth.services.profile import add_condition as svc_add
        async with db_context() as db:
            c = await svc_add(db, name, status=status, diagnosed_date=diagnosed, notes=notes)
            console.print(f"[green]Added condition:[/green] {c.name} [{c.status}]")
    run_async(_run())


@app.command("add-med")
def add_medication(
    name: str = typer.Argument(help="Medication name"),
    dosage: Optional[str] = typer.Option(None, "--dosage", help="Dosage (e.g. 10mg)"),
    frequency: Optional[str] = typer.Option(None, "--frequency", help="Frequency (e.g. once daily)"),
    notes: Optional[str] = typer.Option(None, "--notes", help="Additional notes"),
):
    """Add a medication."""
    async def _run():
        await init_db()
        from ihealth.services.profile import add_medication as svc_add
        async with db_context() as db:
            m = await svc_add(db, name, dosage=dosage, frequency=frequency, notes=notes)
            console.print(f"[green]Added medication:[/green] {m.name}")
    run_async(_run())


@app.command("add-allergy")
def add_allergy(
    allergen: str = typer.Argument(help="Allergen name"),
    reaction: Optional[str] = typer.Option(None, "--reaction", help="Reaction description"),
    severity: Optional[str] = typer.Option(None, "--severity", help="mild/moderate/severe"),
):
    """Add an allergy."""
    async def _run():
        await init_db()
        from ihealth.services.profile import add_allergy as svc_add
        async with db_context() as db:
            a = await svc_add(db, allergen, reaction=reaction, severity=severity)
            console.print(f"[green]Added allergy:[/green] {a.allergen}")
    run_async(_run())


@app.command("log-symptom")
def log_symptom(
    symptom: str = typer.Argument(help="Symptom description"),
    severity: int = typer.Option(5, "--severity", "-s", help="Severity 1-10"),
    body_area: Optional[str] = typer.Option(None, "--area", help="Body area"),
    duration: Optional[str] = typer.Option(None, "--duration", help="Duration (e.g. '2 hours')"),
    context: Optional[str] = typer.Option(None, "--context", help="Context or notes"),
):
    """Log a symptom."""
    async def _run():
        await init_db()
        from ihealth.services.symptoms import log_symptom as svc_log
        async with db_context() as db:
            s = await svc_log(db, symptom, severity, body_area=body_area, duration=duration, context=context)
            console.print(f"[green]Logged symptom:[/green] {s.symptom} (severity {s.severity}/10)")
    run_async(_run())


@app.command("add-lab")
def add_lab(
    test_name: str = typer.Argument(help="Test name (e.g. 'Glucose')"),
    value: float = typer.Argument(help="Numeric value"),
    unit: Optional[str] = typer.Option(None, "--unit", help="Unit (e.g. mg/dL)"),
    ref_low: Optional[float] = typer.Option(None, "--ref-low", help="Reference range low"),
    ref_high: Optional[float] = typer.Option(None, "--ref-high", help="Reference range high"),
    ref_text: Optional[str] = typer.Option(None, "--ref-text", help="Reference range as text"),
    date: Optional[str] = typer.Option(None, "--date", help="Test date (YYYY-MM-DD), default today"),
    notes: Optional[str] = typer.Option(None, "--notes", help="Additional notes"),
):
    """Add a lab result."""
    async def _run():
        await init_db()
        from ihealth.services.labs import add_lab_result
        async with db_context() as db:
            test_date = date or datetime.now().strftime("%Y-%m-%d")
            lab = await add_lab_result(
                db, test_name, value, test_date,
                unit=unit,
                ref_range_low=ref_low,
                ref_range_high=ref_high,
                ref_range_text=ref_text,
                notes=notes,
            )
            flag_style = "red" if lab.flag == "high" else ("blue" if lab.flag == "low" else "green")
            console.print(
                f"[green]Added lab result:[/green] {lab.test_name} = {lab.value}"
                f"{' ' + lab.unit if lab.unit else ''} "
                f"[[{flag_style}]{lab.flag}[/{flag_style}]]"
            )
    run_async(_run())


@app.command("trend")
def trend(
    test_name: str = typer.Argument(help="Test name to show trend for"),
):
    """Show trend for a lab test."""
    async def _run():
        await init_db()
        from ihealth.services.labs import get_trend, format_trend_table
        async with db_context() as db:
            results = await get_trend(db, test_name)
            console.print(format_trend_table(results))
    run_async(_run())


@app.command("ingest-doc")
def ingest_doc(
    file_path: Optional[str] = typer.Option(None, "--file", "-f", help="Path to file (txt, md, csv, pdf)"),
    title: Optional[str] = typer.Option(None, "--title", "-t", help="Document title"),
    doc_type: str = typer.Option("other", "--type", help="lab_results/doctor_notes/prescription/imaging/other"),
    doc_date: Optional[str] = typer.Option(None, "--date", help="Document date (YYYY-MM-DD)"),
    analyze: bool = typer.Option(False, "--analyze", "-a", help="Analyze with AI after ingesting"),
):
    """Ingest a medical document (lab results, prescriptions, imaging reports, etc.)."""
    async def _run():
        await init_db()
        from ihealth.services import documents as docs_svc
        async with db_context() as db:
            content = ""
            source = None

            if file_path:
                try:
                    content, source = docs_svc.read_file_content(file_path)
                    console.print(f"[dim]Read {len(content)} characters.[/dim]")
                except Exception as e:
                    console.print(f"[red]Error: {e}[/red]")
                    raise typer.Exit(1)
            else:
                console.print("Paste content below. Enter a blank line when done:")
                lines = []
                while True:
                    line = input()
                    if line == "":
                        break
                    lines.append(line)
                content = "\n".join(lines)

            if not content.strip():
                console.print("[red]No content provided.[/red]")
                raise typer.Exit(1)

            doc_title = title or (
                typer.prompt("Document title")
            )
            from datetime import date as _date
            resolved_date = doc_date or _date.today().isoformat()

            doc = await docs_svc.ingest_document(
                db, doc_title, content, doc_type=doc_type, doc_date=resolved_date, source_file=source
            )
            console.print(f"[green]Ingested:[/green] {doc.title} [{doc.doc_type}]")

            if analyze:
                with console.status("[dim]Analyzing...[/dim]"):
                    analysis = await docs_svc.analyze_document(db, doc)
                console.print(Panel(
                    Markdown(analysis),
                    title="[bold green]Document Analysis[/bold green]",
                    border_style="green",
                    box=box.ROUNDED,
                ))
    run_async(_run())


@app.command("telegram")
def telegram():
    """Start the Telegram bot."""
    from ihealth.interfaces.telegram_bot import start_bot
    start_bot()


@app.command("serve")
def serve(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port"),
    reload: bool = typer.Option(False, "--reload"),
):
    """Start the FastAPI HTTP server."""
    import uvicorn
    uvicorn.run(
        "ihealth.api.app:app",
        host=host,
        port=port,
        reload=reload,
    )


if __name__ == "__main__":
    app()
