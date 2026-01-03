"""
Microsoft Teams meeting-specific utilities.

Handles:
- Teams meeting recordings (MP4)
- Teams VTT transcript files (if available)
- Meeting metadata extraction
"""

import re
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime

from .transcriber import TranscriptionResult, TranscriptionSegment


@dataclass
class TeamsMeetingInfo:
    """Metadata extracted from Teams meeting filename or content."""

    title: str
    date: Optional[datetime] = None
    duration: Optional[float] = None
    participants: List[str] = None
    organizer: Optional[str] = None

    def __post_init__(self):
        if self.participants is None:
            self.participants = []


class TeamsHandler:
    """
    Handler for Microsoft Teams meeting files.

    Teams recordings typically follow naming patterns like:
    - "Meeting Name-20240115_120000-Meeting Recording.mp4"
    - "Project Sync_2024-01-15.mp4"
    """

    # Common Teams file patterns
    TEAMS_PATTERNS = [
        # Standard Teams recording: "Title-YYYYMMDD_HHMMSS-Meeting Recording.mp4"
        r"^(.+?)-(\d{8}_\d{6})-Meeting Recording\.mp4$",
        # Alternative: "Title_YYYY-MM-DD.mp4"
        r"^(.+?)_(\d{4}-\d{2}-\d{2})\.mp4$",
        # Channel meeting: "Channel - Title - Date.mp4"
        r"^(.+?)\s*-\s*(.+?)\s*-\s*(\d{4}-\d{2}-\d{2})\.mp4$",
    ]

    @classmethod
    def is_teams_recording(cls, file_path: str) -> bool:
        """Check if a file appears to be a Teams recording."""
        filename = Path(file_path).name

        # Check naming patterns
        for pattern in cls.TEAMS_PATTERNS:
            if re.match(pattern, filename, re.IGNORECASE):
                return True

        # Check for common Teams indicators
        lower_name = filename.lower()
        teams_indicators = [
            "meeting recording",
            "teams meeting",
            "-meeting-",
            "_meeting_",
        ]

        return any(indicator in lower_name for indicator in teams_indicators)

    @classmethod
    def extract_meeting_info(cls, file_path: str) -> TeamsMeetingInfo:
        """Extract meeting metadata from filename."""
        filename = Path(file_path).stem  # Without extension
        original_name = filename

        # Try each pattern
        for pattern in cls.TEAMS_PATTERNS:
            match = re.match(pattern, Path(file_path).name, re.IGNORECASE)
            if match:
                groups = match.groups()

                if len(groups) >= 2:
                    title = groups[0].strip()
                    date_str = groups[1]

                    # Parse date
                    date = cls._parse_date(date_str)

                    return TeamsMeetingInfo(
                        title=title,
                        date=date,
                    )

        # Fallback: use filename as title
        # Remove common suffixes
        for suffix in ["-Meeting Recording", "_Meeting Recording", " Recording"]:
            if filename.endswith(suffix):
                filename = filename[:-len(suffix)]

        return TeamsMeetingInfo(title=filename)

    @classmethod
    def _parse_date(cls, date_str: str) -> Optional[datetime]:
        """Parse date from various formats."""
        formats = [
            "%Y%m%d_%H%M%S",  # 20240115_120000
            "%Y-%m-%d",       # 2024-01-15
            "%Y%m%d",         # 20240115
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue

        return None

    @classmethod
    def parse_teams_vtt(cls, vtt_path: str) -> List[TranscriptionSegment]:
        """
        Parse an existing Teams VTT transcript file.

        Teams VTT files have a specific format with speaker identification:
        ```
        WEBVTT

        00:00:00.000 --> 00:00:05.000
        <v Speaker Name>Hello everyone, welcome to the meeting.</v>
        ```
        """
        segments = []
        vtt_content = Path(vtt_path).read_text(encoding="utf-8")

        # Remove BOM if present
        vtt_content = vtt_content.lstrip("\ufeff")

        # Split into cues
        lines = vtt_content.split("\n")
        current_cue = {"start": None, "end": None, "text": "", "speaker": None}
        segment_id = 0

        for line in lines:
            line = line.strip()

            # Skip header and empty lines
            if line == "WEBVTT" or not line:
                if current_cue["text"]:
                    segment_id += 1
                    segments.append(TranscriptionSegment(
                        id=segment_id,
                        start=current_cue["start"],
                        end=current_cue["end"],
                        text=current_cue["text"].strip(),
                    ))
                    current_cue = {"start": None, "end": None, "text": "", "speaker": None}
                continue

            # Skip NOTE lines
            if line.startswith("NOTE"):
                continue

            # Parse timestamp line
            timestamp_match = re.match(
                r"(\d{2}:\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3})",
                line
            )
            if timestamp_match:
                current_cue["start"] = cls._parse_vtt_time(timestamp_match.group(1))
                current_cue["end"] = cls._parse_vtt_time(timestamp_match.group(2))
                continue

            # Parse text line (possibly with speaker tag)
            speaker_match = re.match(r"<v\s+(.+?)>(.+?)</v>", line)
            if speaker_match:
                speaker = speaker_match.group(1)
                text = speaker_match.group(2)
                current_cue["speaker"] = speaker
                current_cue["text"] += f"[{speaker}] {text} "
            else:
                current_cue["text"] += line + " "

        # Add final cue
        if current_cue["text"]:
            segment_id += 1
            segments.append(TranscriptionSegment(
                id=segment_id,
                start=current_cue["start"],
                end=current_cue["end"],
                text=current_cue["text"].strip(),
            ))

        return segments

    @classmethod
    def _parse_vtt_time(cls, time_str: str) -> float:
        """Parse VTT timestamp to seconds."""
        parts = time_str.split(":")
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])

        return hours * 3600 + minutes * 60 + seconds

    @classmethod
    def merge_with_teams_transcript(
        cls,
        whisper_result: TranscriptionResult,
        teams_vtt_path: str,
    ) -> TranscriptionResult:
        """
        Merge Whisper transcription with Teams VTT for speaker identification.

        Uses Teams VTT for speaker names while keeping Whisper's more accurate
        transcription text.
        """
        teams_segments = cls.parse_teams_vtt(teams_vtt_path)

        # Build a mapping of time ranges to speakers
        speaker_map = {}
        for seg in teams_segments:
            # Extract speaker from segment text
            speaker_match = re.match(r"\[(.+?)\]", seg.text)
            if speaker_match:
                speaker = speaker_match.group(1)
                speaker_map[(seg.start, seg.end)] = speaker

        # Add speaker info to Whisper segments
        for seg in whisper_result.segments:
            # Find overlapping Teams segment
            best_match = None
            best_overlap = 0

            for (start, end), speaker in speaker_map.items():
                # Calculate overlap
                overlap_start = max(seg.start, start)
                overlap_end = min(seg.end, end)
                overlap = max(0, overlap_end - overlap_start)

                if overlap > best_overlap:
                    best_overlap = overlap
                    best_match = speaker

            if best_match:
                seg.text = f"[{best_match}] {seg.text}"

        return whisper_result

    @classmethod
    def format_meeting_transcript(
        cls,
        result: TranscriptionResult,
        meeting_info: Optional[TeamsMeetingInfo] = None,
    ) -> str:
        """
        Format transcription as a professional meeting transcript.
        """
        lines = []

        # Header
        lines.append("=" * 70)
        lines.append("MEETING TRANSCRIPT")
        lines.append("=" * 70)
        lines.append("")

        if meeting_info:
            lines.append(f"Title: {meeting_info.title}")
            if meeting_info.date:
                lines.append(f"Date: {meeting_info.date.strftime('%Y-%m-%d %H:%M')}")
            if meeting_info.participants:
                lines.append(f"Participants: {', '.join(meeting_info.participants)}")
        else:
            lines.append(f"Source: {Path(result.source_file).name}")

        lines.append(f"Duration: {cls._format_duration(result.duration)}")
        lines.append(f"Language: {result.language}")
        lines.append("")
        lines.append("-" * 70)
        lines.append("")

        # Transcript body
        current_speaker = None

        for seg in result.segments:
            # Check for speaker tag
            speaker_match = re.match(r"\[(.+?)\]\s*(.+)", seg.text)

            if speaker_match:
                speaker = speaker_match.group(1)
                text = speaker_match.group(2)

                if speaker != current_speaker:
                    if current_speaker:
                        lines.append("")
                    lines.append(f"{speaker}:")
                    current_speaker = speaker

                timestamp = cls._format_timestamp(seg.start)
                lines.append(f"  [{timestamp}] {text}")
            else:
                timestamp = cls._format_timestamp(seg.start)
                lines.append(f"[{timestamp}] {seg.text}")

        lines.append("")
        lines.append("-" * 70)
        lines.append(f"Word count: {result.word_count}")
        lines.append(f"Transcribed with: Whisper {result.model_name}")
        lines.append("=" * 70)

        return "\n".join(lines)

    @classmethod
    def _format_duration(cls, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        return f"{minutes}m {secs}s"

    @classmethod
    def _format_timestamp(cls, seconds: float) -> str:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"
