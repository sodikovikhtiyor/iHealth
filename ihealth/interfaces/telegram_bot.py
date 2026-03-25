"""Telegram bot interface for iHealth."""
from __future__ import annotations

import logging

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from ihealth.config import settings
from ihealth.db.engine import db_context

logger = logging.getLogger(__name__)

INTERFACE = "telegram"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _split_message(text: str, max_len: int = 4096) -> list[str]:
    """Split long messages to fit Telegram's 4096 char limit."""
    if len(text) <= max_len:
        return [text]
    chunks = []
    while text:
        chunks.append(text[:max_len])
        text = text[max_len:]
    return chunks


async def _send(update: Update, text: str) -> None:
    for chunk in _split_message(text):
        await update.message.reply_text(chunk, parse_mode="Markdown")


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "<b>iHealth</b> — Your Personal Health AI\n\n"
        "I know your health history and can help you understand it.\n"
        "Just send me a message, or use these commands:\n\n"
        "<b>View data:</b>\n"
        "/profile  /meds  /conditions  /allergies\n"
        "/labs  /symptoms  /docs\n\n"
        "<b>Add data:</b>\n"
        "/add_condition name [status] [date]\n"
        "/add_med name [dosage] [frequency]\n"
        "/add_allergy allergen [reaction] [severity]\n"
        "/add_lab name value [unit] [low] [high]\n"
        "/log symptom [severity 1-10] [area]\n"
        "/ingest title | content\n\n"
        "<b>Analyse:</b>\n"
        "/trend test_name\n\n"
        "<b>Other:</b>\n"
        "/clear  /help",
        parse_mode="HTML",
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await cmd_start(update, context)


async def cmd_profile(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.profile import get_or_create_profile
    async with db_context() as db:
        profile = await get_or_create_profile(db)
    fields = [
        ("Name", profile.name),
        ("Date of Birth", profile.date_of_birth),
        ("Sex", profile.sex),
        ("Height", f"{profile.height_cm} cm" if profile.height_cm else None),
        ("Weight", f"{profile.weight_kg} kg" if profile.weight_kg else None),
        ("Blood Type", profile.blood_type),
        ("Notes", profile.notes),
    ]
    lines = ["*Health Profile*\n"]
    for field, val in fields:
        if val:
            lines.append(f"• *{field}:* {val}")
    if len(lines) == 1:
        lines.append("_No profile data recorded yet._")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_meds(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.profile import list_medications
    async with db_context() as db:
        meds = await list_medications(db)
    if not meds:
        await update.message.reply_text("No medications recorded.")
        return
    active = [m for m in meds if m.status == "active"]
    stopped = [m for m in meds if m.status == "stopped"]
    lines = ["*Medications*\n"]
    if active:
        lines.append("*Current:*")
        for m in active:
            line = f"• {m.name}"
            if m.dosage:
                line += f" {m.dosage}"
            if m.frequency:
                line += f" ({m.frequency})"
            lines.append(line)
    if stopped:
        lines.append("\n*Past:*")
        for m in stopped:
            lines.append(f"• ~~{m.name}~~")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_conditions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.profile import list_conditions
    async with db_context() as db:
        conditions = await list_conditions(db)
    if not conditions:
        await update.message.reply_text("No conditions recorded.")
        return
    active = [c for c in conditions if c.status == "active"]
    resolved = [c for c in conditions if c.status == "resolved"]
    lines = ["*Medical Conditions*\n"]
    if active:
        lines.append("*Active:*")
        for c in active:
            line = f"• {c.name}"
            if c.diagnosed_date:
                line += f" (since {c.diagnosed_date})"
            lines.append(line)
    if resolved:
        lines.append("\n*Resolved:*")
        for c in resolved:
            lines.append(f"• ~~{c.name}~~")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_allergies(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.profile import list_allergies
    async with db_context() as db:
        allergies = await list_allergies(db)
    if not allergies:
        await update.message.reply_text("No allergies recorded.")
        return
    lines = ["*Allergies*\n"]
    for a in allergies:
        line = f"• *{a.allergen}*"
        if a.reaction:
            line += f" → {a.reaction}"
        if a.severity:
            line += f" [{a.severity}]"
        lines.append(line)
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_labs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.labs import list_lab_results
    async with db_context() as db:
        labs = await list_lab_results(db, limit=10)
    if not labs:
        await update.message.reply_text("No lab results recorded.")
        return
    lines = ["*Recent Lab Results*\n"]
    for lab in labs:
        flag = ""
        if lab.flag == "high":
            flag = " ↑"
        elif lab.flag == "low":
            flag = " ↓"
        unit = f" {lab.unit}" if lab.unit else ""
        lines.append(f"• {lab.test_date} | *{lab.test_name}*: {lab.value}{unit}{flag}")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_symptoms(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.symptoms import list_symptoms
    async with db_context() as db:
        symptoms = await list_symptoms(db, limit=10)
    if not symptoms:
        await update.message.reply_text("No symptoms recorded.")
        return
    lines = ["*Recent Symptoms*\n"]
    for s in symptoms:
        ts = s.timestamp[:10] if s.timestamp else ""
        lines.append(f"• {ts} | *{s.symptom}* (severity: {s.severity}/10)")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_log(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Log a symptom from command args: /log headache 7 head"""
    from ihealth.services.symptoms import log_symptom
    args = context.args or []

    if not args:
        await update.message.reply_text(
            "Usage: `/log <symptom> [severity 1-10] [body area]`\n"
            "Example: `/log headache 7 head`",
            parse_mode="Markdown",
        )
        return

    symptom = args[0]
    severity = 5
    body_area = None

    if len(args) >= 2:
        try:
            severity = int(args[1])
        except ValueError:
            pass

    if len(args) >= 3:
        body_area = args[2]

    async with db_context() as db:
        s = await log_symptom(db, symptom, severity, body_area=body_area)

    await update.message.reply_text(
        f"Logged: *{s.symptom}* (severity {s.severity}/10)",
        parse_mode="Markdown",
    )


async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.conversation import clear_history
    async with db_context() as db:
        count = await clear_history(db, interface=INTERFACE)
    await update.message.reply_text(f"Cleared {count} conversation messages.")


async def cmd_docs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    from ihealth.services.documents import list_documents
    async with db_context() as db:
        docs = await list_documents(db, limit=10)
    if not docs:
        await update.message.reply_text("No medical documents recorded.")
        return
    lines = ["*Medical Documents*\n"]
    for d in docs:
        type_label = d.doc_type.replace("_", " ").title()
        lines.append(f"• `#{d.id}` {d.doc_date} | *{d.title}* [{type_label}]")
    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


async def cmd_add_condition(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Add a medical condition: /add_condition <name> [status] [diagnosed_date]"""
    from ihealth.services.profile import add_condition
    args = context.args or []
    if not args:
        await update.message.reply_text(
            "Usage: <code>/add_condition &lt;name&gt; [status] [diagnosed_date]</code>\n"
            "Example: <code>/add_condition Hypertension active 2024-01-15</code>",
            parse_mode="HTML",
        )
        return
    name = args[0]
    status = args[1] if len(args) >= 2 else "active"
    diagnosed = args[2] if len(args) >= 3 else None
    async with db_context() as db:
        c = await add_condition(db, name, status=status, diagnosed_date=diagnosed)
    await update.message.reply_text(
        f"Added condition: <b>{c.name}</b> [{c.status}]", parse_mode="HTML"
    )


async def cmd_add_med(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Add a medication: /add_med <name> [dosage] [frequency]"""
    from ihealth.services.profile import add_medication
    args = context.args or []
    if not args:
        await update.message.reply_text(
            "Usage: <code>/add_med &lt;name&gt; [dosage] [frequency]</code>\n"
            "Example: <code>/add_med Aspirin 100mg daily</code>",
            parse_mode="HTML",
        )
        return
    name = args[0]
    dosage = args[1] if len(args) >= 2 else None
    frequency = args[2] if len(args) >= 3 else None
    async with db_context() as db:
        m = await add_medication(db, name, dosage=dosage, frequency=frequency)
    parts = [m.name]
    if m.dosage:
        parts.append(m.dosage)
    freq_str = f" ({m.frequency})" if m.frequency else ""
    await update.message.reply_text(
        f"Added medication: <b>{' '.join(parts)}</b>{freq_str}", parse_mode="HTML"
    )


async def cmd_add_allergy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Add an allergy: /add_allergy <allergen> [reaction] [severity]"""
    from ihealth.services.profile import add_allergy
    args = context.args or []
    if not args:
        await update.message.reply_text(
            "Usage: <code>/add_allergy &lt;allergen&gt; [reaction] [severity]</code>\n"
            "Example: <code>/add_allergy Pollen sneezing moderate</code>",
            parse_mode="HTML",
        )
        return
    allergen = args[0]
    reaction = args[1] if len(args) >= 2 else None
    severity = args[2] if len(args) >= 3 else None
    async with db_context() as db:
        a = await add_allergy(db, allergen, reaction=reaction, severity=severity)
    await update.message.reply_text(
        f"Added allergy: <b>{a.allergen}</b>", parse_mode="HTML"
    )


async def cmd_add_lab(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Add a lab result: /add_lab <test_name> <value> [unit] [ref_low] [ref_high]"""
    from datetime import date
    from ihealth.services.labs import add_lab_result
    args = context.args or []
    if len(args) < 2:
        await update.message.reply_text(
            "Usage: <code>/add_lab &lt;test_name&gt; &lt;value&gt; [unit] [ref_low] [ref_high]</code>\n"
            "Example: <code>/add_lab Glucose 95 mg/dL 70 100</code>",
            parse_mode="HTML",
        )
        return
    test_name = args[0]
    try:
        value = float(args[1])
    except ValueError:
        await update.message.reply_text("Error: value must be a number.")
        return
    unit = args[2] if len(args) >= 3 else None
    ref_low = ref_high = None
    if len(args) >= 4:
        try:
            ref_low = float(args[3])
        except ValueError:
            pass
    if len(args) >= 5:
        try:
            ref_high = float(args[4])
        except ValueError:
            pass
    async with db_context() as db:
        lab = await add_lab_result(
            db, test_name, value, date.today().isoformat(),
            unit=unit, ref_range_low=ref_low, ref_range_high=ref_high,
        )
    unit_str = f" {lab.unit}" if lab.unit else ""
    await update.message.reply_text(
        f"Added lab result: <b>{lab.test_name}</b> = {lab.value}{unit_str} [{lab.flag}]",
        parse_mode="HTML",
    )


async def cmd_trend(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Show lab result trend: /trend <test_name>"""
    from ihealth.services.labs import get_trend, format_trend_table
    args = context.args or []
    if not args:
        await update.message.reply_text(
            "Usage: <code>/trend &lt;test_name&gt;</code>\nExample: <code>/trend Glucose</code>",
            parse_mode="HTML",
        )
        return
    test_name = args[0]
    async with db_context() as db:
        results = await get_trend(db, test_name)
    table = format_trend_table(results)
    await update.message.reply_text(f"<pre>{table}</pre>", parse_mode="HTML")


async def cmd_ingest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Ingest document text sent directly in the message.
    Usage: /ingest <title> | <content>
    Or send just /ingest for instructions.
    """
    args_text = " ".join(context.args or []).strip()

    if not args_text:
        await update.message.reply_text(
            "*Ingest a Medical Document*\n\n"
            "Send the document text as a message and I will analyze it.\n"
            "Or use this format:\n"
            "`/ingest <title> | <content>`\n\n"
            "Example:\n"
            "`/ingest Blood Test Jan 2026 | Glucose: 95 mg/dL, HbA1c: 5.4%`",
            parse_mode="Markdown",
        )
        return

    # Parse title | content format
    if "|" in args_text:
        title, content = args_text.split("|", 1)
        title = title.strip()
        content = content.strip()
    else:
        title = "Telegram document"
        content = args_text

    from datetime import date
    from ihealth.services.documents import ingest_document, analyze_document

    async with db_context() as db:
        doc = await ingest_document(
            db, title, content, doc_type="other", doc_date=date.today().isoformat()
        )
        await update.message.reply_text(f"Document ingested: *{doc.title}*\nAnalyzing...", parse_mode="Markdown")
        await update.message.chat.send_action("typing")
        analysis = await analyze_document(db, doc)

    await _send(update, analysis)


# ---------------------------------------------------------------------------
# Message handler (free text → AI)
# ---------------------------------------------------------------------------

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_text = update.message.text
    if not user_text:
        return

    await update.message.chat.send_action("typing")

    from ihealth.services.conversation import chat
    async with db_context() as db:
        response = await chat(user_text, db, interface=INTERFACE)

    await _send(update, response)


# ---------------------------------------------------------------------------
# Error handler
# ---------------------------------------------------------------------------

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.error("Telegram error: %s", context.error, exc_info=context.error)
    if isinstance(update, Update) and update.message:
        await update.message.reply_text(
            "An error occurred while processing your request. Please try again."
        )


# ---------------------------------------------------------------------------
# Start bot
# ---------------------------------------------------------------------------

async def _post_init(application: Application) -> None:
    """Initialize the DB inside PTB's own event loop."""
    from ihealth.db.engine import init_db
    await init_db()


_bot_lock_socket = None  # keep socket alive to hold the port


def _enforce_single_instance() -> None:
    """Bind a local TCP port as an exclusive lock.

    The OS releases the port automatically when the process exits (crash-safe).
    A second instance that tries to bind the same port gets OSError and exits.
    """
    import socket
    global _bot_lock_socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
    try:
        sock.bind(("127.0.0.1", 47179))
        _bot_lock_socket = sock        # keep alive until process exits
    except OSError:
        sock.close()
        print("Another bot instance is already running. Exiting.")
        raise SystemExit(0)


def start_bot() -> None:
    """Start the Telegram bot (synchronous - manages its own event loop)."""
    token = settings.telegram_bot_token
    if not token:
        raise ValueError(
            "IHEALTH_TELEGRAM_BOT_TOKEN is not set. "
            "Add it to your .env file and try again."
        )

    _enforce_single_instance()
    print("Starting Telegram bot @ai_ihealth_bot ...")

    application = (
        Application.builder()
        .token(token)
        .post_init(_post_init)
        .build()
    )

    # Register handlers
    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("help", cmd_help))
    application.add_handler(CommandHandler("profile", cmd_profile))
    application.add_handler(CommandHandler("meds", cmd_meds))
    application.add_handler(CommandHandler("conditions", cmd_conditions))
    application.add_handler(CommandHandler("allergies", cmd_allergies))
    application.add_handler(CommandHandler("labs", cmd_labs))
    application.add_handler(CommandHandler("symptoms", cmd_symptoms))
    application.add_handler(CommandHandler("log", cmd_log))
    application.add_handler(CommandHandler("add_condition", cmd_add_condition))
    application.add_handler(CommandHandler("add_med", cmd_add_med))
    application.add_handler(CommandHandler("add_allergy", cmd_add_allergy))
    application.add_handler(CommandHandler("add_lab", cmd_add_lab))
    application.add_handler(CommandHandler("trend", cmd_trend))
    application.add_handler(CommandHandler("clear", cmd_clear))
    application.add_handler(CommandHandler("docs", cmd_docs))
    application.add_handler(CommandHandler("ingest", cmd_ingest))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_error_handler(error_handler)

    print("Bot is running. Press Ctrl+C to stop.")
    application.run_polling(allowed_updates=Update.ALL_TYPES)
