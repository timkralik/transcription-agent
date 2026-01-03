"""
Output formatters for transcription results.

Supports:
- Plain text (.txt)
- SubRip subtitles (.srt)
- WebVTT subtitles (.vtt)
- JSON with timestamps (.json)
"""

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional
from datetime import timedelta

from .transcriber import TranscriptionResult


class BaseFormatter(ABC):
    """Base class for output formatters."""

    extension: str = ""

    @abstractmethod
    def format(self, result: TranscriptionResult) -> str:
        """Format the transcription result as a string."""
        pass

    def save(self, result: TranscriptionResult, output_path: str) -> str:
        """
        Save the formatted transcription to a file.

        Args:
            result: Transcription result to format
            output_path: Output file path (extension will be added if missing)

        Returns:
            Path to the saved file
        """
        path = Path(output_path)

        # Add extension if missing
        if not path.suffix:
            path = path.with_suffix(self.extension)

        # Ensure parent directory exists
        path.parent.mkdir(parents=True, exist_ok=True)

        # Write formatted content
        content = self.format(result)
        path.write_text(content, encoding="utf-8")

        return str(path)


class TextFormatter(BaseFormatter):
    """Plain text formatter."""

    extension = ".txt"

    def __init__(self, include_timestamps: bool = False, paragraph_gap: float = 2.0):
        """
        Args:
            include_timestamps: Include timestamps in output
            paragraph_gap: Seconds of silence to start a new paragraph
        """
        self.include_timestamps = include_timestamps
        self.paragraph_gap = paragraph_gap

    def format(self, result: TranscriptionResult) -> str:
        lines = []

        # Add header with metadata
        lines.append(f"Transcription: {Path(result.source_file).name}")
        lines.append(f"Duration: {self._format_duration(result.duration)}")
        lines.append(f"Language: {result.language}")
        lines.append(f"Model: {result.model_name}")
        lines.append("")
        lines.append("-" * 60)
        lines.append("")

        if self.include_timestamps:
            # Include timestamps for each segment
            for seg in result.segments:
                timestamp = f"[{self._format_timestamp(seg.start)}]"
                lines.append(f"{timestamp} {seg.text}")
        else:
            # Group into paragraphs based on gaps
            current_paragraph = []
            last_end = 0.0

            for seg in result.segments:
                # Start new paragraph if there's a long gap
                if seg.start - last_end > self.paragraph_gap and current_paragraph:
                    lines.append(" ".join(current_paragraph))
                    lines.append("")
                    current_paragraph = []

                current_paragraph.append(seg.text)
                last_end = seg.end

            # Add final paragraph
            if current_paragraph:
                lines.append(" ".join(current_paragraph))

        return "\n".join(lines)

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as MM:SS or HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"

    def _format_duration(self, seconds: float) -> str:
        """Format duration as human-readable string."""
        td = timedelta(seconds=int(seconds))
        return str(td)


class SRTFormatter(BaseFormatter):
    """SubRip subtitle format (.srt)."""

    extension = ".srt"

    def __init__(self, max_chars_per_line: int = 42, max_lines: int = 2):
        """
        Args:
            max_chars_per_line: Maximum characters per subtitle line
            max_lines: Maximum lines per subtitle
        """
        self.max_chars_per_line = max_chars_per_line
        self.max_lines = max_lines

    def format(self, result: TranscriptionResult) -> str:
        lines = []

        for seg in result.segments:
            # Subtitle number
            lines.append(str(seg.id))

            # Timestamp line: 00:00:00,000 --> 00:00:00,000
            start = self._format_srt_time(seg.start)
            end = self._format_srt_time(seg.end)
            lines.append(f"{start} --> {end}")

            # Subtitle text (with line wrapping)
            wrapped = self._wrap_text(seg.text)
            lines.append(wrapped)

            # Empty line between subtitles
            lines.append("")

        return "\n".join(lines)

    def _format_srt_time(self, seconds: float) -> str:
        """Format seconds as SRT timestamp: HH:MM:SS,mmm"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def _wrap_text(self, text: str) -> str:
        """Wrap text to fit subtitle constraints."""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0

        for word in words:
            word_len = len(word)

            if current_length + word_len + 1 > self.max_chars_per_line:
                if current_line:
                    lines.append(" ".join(current_line))
                    if len(lines) >= self.max_lines:
                        break
                current_line = [word]
                current_length = word_len
            else:
                current_line.append(word)
                current_length += word_len + 1

        if current_line and len(lines) < self.max_lines:
            lines.append(" ".join(current_line))

        return "\n".join(lines)


class VTTFormatter(BaseFormatter):
    """WebVTT subtitle format (.vtt)."""

    extension = ".vtt"

    def __init__(self, max_chars_per_line: int = 42, max_lines: int = 2):
        """
        Args:
            max_chars_per_line: Maximum characters per subtitle line
            max_lines: Maximum lines per subtitle
        """
        self.max_chars_per_line = max_chars_per_line
        self.max_lines = max_lines

    def format(self, result: TranscriptionResult) -> str:
        lines = []

        # VTT header
        lines.append("WEBVTT")
        lines.append("")

        # Optional metadata
        lines.append(f"NOTE Transcribed from {Path(result.source_file).name}")
        lines.append(f"NOTE Language: {result.language}, Model: {result.model_name}")
        lines.append("")

        for seg in result.segments:
            # Optional cue identifier
            lines.append(f"cue-{seg.id}")

            # Timestamp line: 00:00:00.000 --> 00:00:00.000
            start = self._format_vtt_time(seg.start)
            end = self._format_vtt_time(seg.end)
            lines.append(f"{start} --> {end}")

            # Subtitle text
            wrapped = self._wrap_text(seg.text)
            lines.append(wrapped)

            # Empty line between cues
            lines.append("")

        return "\n".join(lines)

    def _format_vtt_time(self, seconds: float) -> str:
        """Format seconds as VTT timestamp: HH:MM:SS.mmm"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"

    def _wrap_text(self, text: str) -> str:
        """Wrap text to fit subtitle constraints."""
        words = text.split()
        lines = []
        current_line = []
        current_length = 0

        for word in words:
            word_len = len(word)

            if current_length + word_len + 1 > self.max_chars_per_line:
                if current_line:
                    lines.append(" ".join(current_line))
                    if len(lines) >= self.max_lines:
                        break
                current_line = [word]
                current_length = word_len
            else:
                current_line.append(word)
                current_length += word_len + 1

        if current_line and len(lines) < self.max_lines:
            lines.append(" ".join(current_line))

        return "\n".join(lines)


class JSONFormatter(BaseFormatter):
    """JSON format with full metadata and timestamps."""

    extension = ".json"

    def __init__(self, include_words: bool = True, indent: int = 2):
        """
        Args:
            include_words: Include word-level timestamps
            indent: JSON indentation level
        """
        self.include_words = include_words
        self.indent = indent

    def format(self, result: TranscriptionResult) -> str:
        data = {
            "metadata": {
                "source_file": result.source_file,
                "duration_seconds": result.duration,
                "duration_formatted": self._format_duration(result.duration),
                "language": result.language,
                "model": result.model_name,
                "word_count": result.word_count,
                "segment_count": result.segment_count,
            },
            "text": result.text,
            "segments": [],
        }

        for seg in result.segments:
            segment_data = {
                "id": seg.id,
                "start": seg.start,
                "end": seg.end,
                "duration": seg.duration,
                "text": seg.text,
            }

            if self.include_words and seg.words:
                segment_data["words"] = seg.words

            data["segments"].append(segment_data)

        return json.dumps(data, indent=self.indent, ensure_ascii=False)

    def _format_duration(self, seconds: float) -> str:
        """Format duration as HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        return f"{hours:02d}:{minutes:02d}:{secs:02d}"


# Format registry for easy lookup
FORMATTERS = {
    "txt": TextFormatter,
    "text": TextFormatter,
    "srt": SRTFormatter,
    "vtt": VTTFormatter,
    "json": JSONFormatter,
}


def get_formatter(format_name: str, **kwargs) -> BaseFormatter:
    """
    Get a formatter by name.

    Args:
        format_name: Format name (txt, srt, vtt, json)
        **kwargs: Additional arguments for the formatter

    Returns:
        Configured formatter instance
    """
    format_name = format_name.lower().strip(".")

    if format_name not in FORMATTERS:
        raise ValueError(f"Unknown format: {format_name}. Available: {list(FORMATTERS.keys())}")

    return FORMATTERS[format_name](**kwargs)
