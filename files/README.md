# 🩺 Personal Health Agent

A CLI-based personal health AI assistant that runs in your Mac terminal. It remembers your complete health profile, tracks symptoms, analyzes medical documents, and lets you have intelligent conversations about your health — all powered by Claude API.

> ⚠️ **Disclaimer:** This is an AI assistant, not a medical professional. Always consult a real doctor for serious health concerns.

## Features

- **Health Profile** — stores your conditions, medications, allergies, lifestyle
- **Symptom Tracker** — log symptoms with severity, body area, and notes
- **Document Ingestion** — paste or import lab results, prescriptions, imaging reports
- **AI Chat** — conversational health assistant that knows your full history
- **Obsidian Integration** — all data exported as Markdown notes for visual browsing
- **Multilingual** — responds in the language you write in (English, Russian, Uzbek, etc.)

## Quick Start

```bash
# Clone or copy the project
cd health-agent

# Run setup
chmod +x setup.sh
./setup.sh

# Set API key
export ANTHROPIC_API_KEY='your-key-here'

# Launch
./health
```

## Commands

| Command | Shortcut | Description |
|---------|----------|-------------|
| `chat` | `c` | Start a conversation with your health agent |
| `ask` | `a` | Quick one-off health question |
| `profile` | `p` | Set up or update your health profile |
| `symptom` | `s` | Log a new symptom |
| `symptoms` | `ss` | View symptom history |
| `ingest` | `i` | Add a medical document (lab results, etc.) |
| `summary` | `sum` | View your health overview |
| `help` | `h` | Show available commands |
| `exit` | `x` | Quit |

## Data Storage

Everything is stored in `~/HealthAgent/`:

```
~/HealthAgent/
├── profile.json          # Your health profile
├── symptoms.json         # Symptom log
├── documents_index.json  # Ingested medical documents
├── conversations.json    # Chat history (last 200 turns)
├── documents/            # Raw document files
└── notes/                # Obsidian-compatible Markdown
    ├── Health Profile.md
    ├── Symptom Log.md
    └── 2026-03-22 Blood Test Results.md
```

### Obsidian Setup

1. Open Obsidian
2. "Open folder as vault" → select `~/HealthAgent/notes`
3. All your health data appears as linked, tagged Markdown notes
4. Use tags like `#health`, `#symptoms`, `#lab_results` to filter

## Examples

### Analyzing Lab Results

```
health-agent ❯ ingest
  Document type: 1 (Lab results)
  [P]aste text or [F]ile path? p
  (paste your lab values)
  Analyze with AI? y
```

The agent will explain each value, flag abnormals, and relate findings to your profile.

### Tracking Symptoms

```
health-agent ❯ symptom
  Symptom: headache
  Severity (1-10): 6
  Body area: temples
  Notes: started after long screen time, no aura
```

### Health Chat

```
health-agent ❯ chat
  You → I've been having eye irritation for a week, could it be related to my allergy medication?
  🩺 Health Agent: Based on your profile, you're currently taking...
```

## Privacy

- **All data stays on your machine** — nothing is stored remotely
- Conversations are sent to Claude API for processing but not stored by Anthropic
- JSON files are plain text — you can inspect, edit, or delete them anytime
- No telemetry, no tracking

## Requirements

- macOS with Python 3.10+
- Anthropic API key ([get one here](https://console.anthropic.com/))
- Optional: PyPDF2 for PDF ingestion (`pip install PyPDF2`)
- Optional: Obsidian for visual data browsing
