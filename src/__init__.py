"""
Transcription Agent - CLI tool for transcribing Teams meetings and audio/video files.

Uses OpenAI Whisper for local, private transcription with multiple output formats.
"""

__version__ = "1.0.0"
__author__ = "Your Name"

from .transcriber import Transcriber
from .formatters import TextFormatter, SRTFormatter, VTTFormatter, JSONFormatter

__all__ = [
    "Transcriber",
    "TextFormatter",
    "SRTFormatter",
    "VTTFormatter",
    "JSONFormatter",
]
