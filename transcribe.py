#!/usr/bin/env python3
"""
Transcription Agent CLI

A command-line tool for transcribing audio and video files using OpenAI Whisper.
Optimized for Microsoft Teams meetings.

Usage:
    python transcribe.py file meeting.mp4
    python transcribe.py file meeting.mp4 -f srt -f vtt
    python transcribe.py batch ./meetings/ -f all
    python transcribe.py models
"""

import sys
from pathlib import Path

# Add src to path for direct execution
sys.path.insert(0, str(Path(__file__).parent))

from src.cli import main

if __name__ == "__main__":
    main()
