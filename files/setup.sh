#!/bin/bash
# ─── Personal Health Agent — Setup Script ─────────────────────
# Run: chmod +x setup.sh && ./setup.sh

set -e

echo ""
echo "  🩺 Personal Health Agent — Setup"
echo "  ─────────────────────────────────"
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "  ✗ Python 3 not found. Install it first:"
    echo "    brew install python3"
    exit 1
fi

echo "  ✓ Python 3 found: $(python3 --version)"

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "  → Creating virtual environment..."
    python3 -m venv .venv
    echo "  ✓ Virtual environment created"
fi

# Activate and install
echo "  → Installing dependencies..."
source .venv/bin/activate
pip install -q -r requirements.txt

# Optional PDF support
echo ""
read -p "  Install PDF reading support? (y/n): " install_pdf
if [ "$install_pdf" = "y" ]; then
    pip install -q PyPDF2
    echo "  ✓ PyPDF2 installed"
fi

# Create data directory
mkdir -p ~/HealthAgent/documents
mkdir -p ~/HealthAgent/notes

# Create launcher script
cat > health <<'EOF'
#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/.venv/bin/activate"
python3 "$DIR/health_agent.py" "$@"
EOF
chmod +x health

echo ""
echo "  ✓ Setup complete!"
echo ""
echo "  ─────────────────────────────────"
echo "  Next steps:"
echo ""
echo "  1. Set your API key:"
echo "     export ANTHROPIC_API_KEY='your-key-here'"
echo ""
echo "  2. (Optional) Add to ~/.zshrc for persistence:"
echo "     echo 'export ANTHROPIC_API_KEY=\"your-key\"' >> ~/.zshrc"
echo ""
echo "  3. Run the agent:"
echo "     ./health"
echo ""
echo "  4. Open ~/HealthAgent/notes as an Obsidian vault"
echo "     to see your health data in a visual format."
echo ""
echo "  ─────────────────────────────────"
echo ""
