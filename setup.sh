#!/usr/bin/env bash
#
# Setup script for Transcription Agent
# Creates virtual environment and installs dependencies

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==================================="
echo "Transcription Agent Setup"
echo "==================================="
echo ""

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2 | cut -d'.' -f1,2)
echo "Python version: $PYTHON_VERSION"

# Check for venv module
if ! python3 -c "import venv" 2>/dev/null; then
    echo ""
    echo "ERROR: python3-venv is not installed."
    echo ""
    echo "Install it with:"
    echo "  sudo apt install python3-venv"
    echo "  # or for specific version:"
    echo "  sudo apt install python3.12-venv"
    exit 1
fi

# Create virtual environment
if [ ! -d "venv" ]; then
    echo ""
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "Virtual environment created: ./venv/"
else
    echo ""
    echo "Virtual environment already exists: ./venv/"
fi

# Activate and install dependencies
echo ""
echo "Installing dependencies..."
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt

# Check for ffmpeg
echo ""
if command -v ffmpeg &> /dev/null; then
    echo "ffmpeg: $(ffmpeg -version 2>&1 | head -1)"
else
    echo "WARNING: ffmpeg not found!"
    echo "Install it with: sudo apt install ffmpeg"
fi

echo ""
echo "==================================="
echo "Setup Complete!"
echo "==================================="
echo ""
echo "Activate the environment:"
echo "  source venv/bin/activate"
echo ""
echo "Usage:"
echo "  python transcribe.py file meeting.mp4"
echo "  python transcribe.py file meeting.mp4 -f all"
echo "  python transcribe.py batch ./meetings/"
echo ""
