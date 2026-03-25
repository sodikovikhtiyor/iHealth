"""
QA test script for iHealth Telegram bot.
Starts the bot as a single subprocess, runs 5 handler test cycles,
then reports overall health.
"""
import asyncio
import subprocess
import sys
import time
import os
from unittest.mock import AsyncMock, MagicMock

# ── 1. Kill any stray instances ──────────────────────────────────────────────
print("=" * 60)
print("STEP 1: Killing any existing bot instances...")
result = subprocess.run(
    ["wmic", "process", "where", "name='python.exe'", "get", "processid,commandline"],
    capture_output=True, text=True
)
pids_to_kill = []
for line in result.stdout.splitlines():
    if "telegram" in line.lower() or ("ihealth" in line.lower() and "qa_bot" not in line.lower()):
        parts = line.strip().split()
        if parts:
            pid = parts[-1]
            if pid.isdigit():
                pids_to_kill.append(pid)

if pids_to_kill:
    for pid in pids_to_kill:
        r = subprocess.run(["taskkill", "/PID", pid, "/F"], capture_output=True, text=True)
        print(f"  Killed PID {pid}: {r.stdout.strip() or r.stderr.strip()}")
    time.sleep(2)
else:
    print("  No stray instances found.")

# ── 2. Start bot as a single subprocess ──────────────────────────────────────
print("\nSTEP 2: Starting bot (single process via Popen)...")
log_path = os.path.join(os.path.dirname(__file__), "bot_qa.log")
log_file = open(log_path, "w")

python_exe = os.path.join(os.path.dirname(__file__), ".venv", "Scripts", "python.exe")
bot_proc = subprocess.Popen(
    [python_exe, "-c",
     "import logging; logging.basicConfig(level=logging.WARNING); "
     "from ihealth.interfaces.telegram_bot import start_bot; start_bot()"],
    stdout=log_file,
    stderr=log_file,
    cwd=os.path.dirname(__file__),
)
print(f"  Bot PID: {bot_proc.pid}")
print("  Waiting 5s for bot to connect to Telegram...")
time.sleep(5)

# Check process is still alive
if bot_proc.poll() is not None:
    log_file.flush()
    with open(log_path) as f:
        content = f.read()
    print(f"  ERROR: Bot exited early (code {bot_proc.returncode})")
    print(f"  Log:\n{content}")
    sys.exit(1)

# Check for conflict errors in log
log_file.flush()
with open(log_path) as f:
    log_content = f.read()
if "Conflict" in log_content or "conflict" in log_content:
    print(f"  ERROR: Conflict detected in log!\n{log_content}")
    bot_proc.kill()
    sys.exit(1)

print(f"  Bot is running (PID {bot_proc.pid}). No conflict errors.")

# ── 3. Handler test cycles ────────────────────────────────────────────────────
print("\nSTEP 3: Running 5 handler test cycles...\n")

os.chdir(os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(__file__))

from ihealth.db.engine import init_db, db_context

async def make_update(args=None):
    """Create a mock Telegram Update with optional args."""
    update = MagicMock()
    update.message = MagicMock()
    update.message.reply_text = AsyncMock(return_value=None)
    update.message.chat = MagicMock()
    update.message.chat.send_action = AsyncMock(return_value=None)
    context = MagicMock()
    context.args = args or []
    return update, context

async def run_tests():
    await init_db()

    results = []

    # ── Cycle 1: /add_condition ──────────────────────────────────────────────
    print("Cycle 1: /add_condition TestCondition active 2024-01-01")
    from ihealth.interfaces.telegram_bot import cmd_add_condition
    u, c = await make_update(["TestCondition", "active", "2024-01-01"])
    try:
        await cmd_add_condition(u, c)
        reply = u.message.reply_text.call_args[0][0]
        ok = "TestCondition" in reply and "active" in reply
        print(f"  Reply: {reply}")
        print(f"  PASS [OK]" if ok else f"  FAIL [!!] — unexpected reply")
        results.append(("add_condition", ok))
    except Exception as e:
        print(f"  FAIL [!!] — Exception: {e}")
        results.append(("add_condition", False))

    # ── Cycle 2: /add_med ────────────────────────────────────────────────────
    print("\nCycle 2: /add_med TestMed 50mg daily")
    from ihealth.interfaces.telegram_bot import cmd_add_med
    u, c = await make_update(["TestMed", "50mg", "daily"])
    try:
        await cmd_add_med(u, c)
        reply = u.message.reply_text.call_args[0][0]
        ok = "TestMed" in reply
        print(f"  Reply: {reply}")
        print(f"  PASS [OK]" if ok else f"  FAIL [!!]")
        results.append(("add_med", ok))
    except Exception as e:
        print(f"  FAIL [!!] — Exception: {e}")
        results.append(("add_med", False))

    # ── Cycle 3: /add_allergy ────────────────────────────────────────────────
    print("\nCycle 3: /add_allergy Dust sneezing mild")
    from ihealth.interfaces.telegram_bot import cmd_add_allergy
    u, c = await make_update(["Dust", "sneezing", "mild"])
    try:
        await cmd_add_allergy(u, c)
        reply = u.message.reply_text.call_args[0][0]
        ok = "Dust" in reply
        print(f"  Reply: {reply}")
        print(f"  PASS [OK]" if ok else f"  FAIL [!!]")
        results.append(("add_allergy", ok))
    except Exception as e:
        print(f"  FAIL [!!] — Exception: {e}")
        results.append(("add_allergy", False))

    # ── Cycle 4: /add_lab ────────────────────────────────────────────────────
    print("\nCycle 4: /add_lab Glucose 95 mg/dL 70 100")
    from ihealth.interfaces.telegram_bot import cmd_add_lab
    u, c = await make_update(["Glucose", "95", "mg/dL", "70", "100"])
    try:
        await cmd_add_lab(u, c)
        reply = u.message.reply_text.call_args[0][0]
        ok = "Glucose" in reply and "95" in reply
        print(f"  Reply: {reply}")
        print(f"  PASS [OK]" if ok else f"  FAIL [!!]")
        results.append(("add_lab", ok))
    except Exception as e:
        print(f"  FAIL [!!] — Exception: {e}")
        results.append(("add_lab", False))

    # ── Cycle 5: /trend ──────────────────────────────────────────────────────
    print("\nCycle 5: /trend Glucose")
    from ihealth.interfaces.telegram_bot import cmd_trend
    u, c = await make_update(["Glucose"])
    try:
        await cmd_trend(u, c)
        reply = u.message.reply_text.call_args[0][0]
        ok = "Glucose" in reply or "Trend" in reply or "trend" in reply.lower()
        print(f"  Reply: {reply[:120]}")
        print(f"  PASS [OK]" if ok else f"  FAIL [!!]")
        results.append(("trend", ok))
    except Exception as e:
        print(f"  FAIL [!!] — Exception: {e}")
        results.append(("trend", False))

    return results

results = asyncio.run(run_tests())

# ── 4. Final bot process health check ────────────────────────────────────────
print("\nSTEP 4: Final bot health check...")
time.sleep(1)
if bot_proc.poll() is None:
    print(f"  Bot still running (PID {bot_proc.pid}) [OK]")
    bot_status = "RUNNING"
else:
    log_file.flush()
    with open(log_path) as f:
        print(f"  Bot EXITED (code {bot_proc.returncode})\n  Log: {f.read()}")
    bot_status = "EXITED"

# ── 5. Summary ────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("QA SUMMARY")
print("=" * 60)
passed = sum(1 for _, ok in results if ok)
for name, ok in results:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
print(f"\nHandlers: {passed}/{len(results)} passed")
print(f"Bot process: {bot_status}")
if bot_status == "RUNNING" and passed == len(results):
    print("\nRESULT: BOT IS HEALTHY — ready for use")
else:
    print("\nRESULT: ISSUES FOUND — see details above")

log_file.close()
print(f"\nBot log saved to: {log_path}")
print("Stopping QA bot process...")
bot_proc.terminate()
bot_proc.wait(timeout=5)
print("Bot process stopped. Run 'ihealth telegram' to start it for real use.")
