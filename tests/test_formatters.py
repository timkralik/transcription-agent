"""
Tests for output formatters.
"""

import json
import pytest
from src.formatters import (
    TextFormatter,
    SRTFormatter,
    VTTFormatter,
    JSONFormatter,
    get_formatter,
)
from src.transcriber import TranscriptionResult, TranscriptionSegment


@pytest.fixture
def sample_result():
    """Create a sample transcription result for testing."""
    segments = [
        TranscriptionSegment(
            id=1,
            start=0.0,
            end=3.5,
            text="Hello everyone, welcome to the meeting.",
        ),
        TranscriptionSegment(
            id=2,
            start=4.0,
            end=8.2,
            text="Today we'll discuss the project updates.",
        ),
        TranscriptionSegment(
            id=3,
            start=10.5,
            end=15.0,
            text="Let's start with the first item on the agenda.",
        ),
    ]

    return TranscriptionResult(
        text="Hello everyone, welcome to the meeting. Today we'll discuss the project updates. Let's start with the first item on the agenda.",
        segments=segments,
        language="en",
        duration=60.0,
        source_file="test_meeting.mp4",
        model_name="base",
    )


class TestTextFormatter:
    def test_basic_format(self, sample_result):
        formatter = TextFormatter()
        output = formatter.format(sample_result)

        assert "test_meeting.mp4" in output
        assert "en" in output
        assert "Hello everyone" in output

    def test_with_timestamps(self, sample_result):
        formatter = TextFormatter(include_timestamps=True)
        output = formatter.format(sample_result)

        assert "[00:00]" in output
        assert "[00:04]" in output


class TestSRTFormatter:
    def test_basic_format(self, sample_result):
        formatter = SRTFormatter()
        output = formatter.format(sample_result)

        # Check structure
        assert "1" in output
        assert "00:00:00,000 --> 00:00:03,500" in output
        assert "Hello everyone" in output

    def test_timestamp_format(self, sample_result):
        formatter = SRTFormatter()
        output = formatter.format(sample_result)

        # SRT uses comma for milliseconds
        assert ",000" in output
        assert "-->" in output


class TestVTTFormatter:
    def test_basic_format(self, sample_result):
        formatter = VTTFormatter()
        output = formatter.format(sample_result)

        # VTT header
        assert output.startswith("WEBVTT")

        # VTT uses period for milliseconds
        assert "00:00:00.000 --> 00:00:03.500" in output

    def test_cue_identifiers(self, sample_result):
        formatter = VTTFormatter()
        output = formatter.format(sample_result)

        assert "cue-1" in output
        assert "cue-2" in output


class TestJSONFormatter:
    def test_basic_format(self, sample_result):
        formatter = JSONFormatter()
        output = formatter.format(sample_result)

        # Should be valid JSON
        data = json.loads(output)

        assert "metadata" in data
        assert "text" in data
        assert "segments" in data

    def test_metadata(self, sample_result):
        formatter = JSONFormatter()
        output = formatter.format(sample_result)
        data = json.loads(output)

        assert data["metadata"]["language"] == "en"
        assert data["metadata"]["model"] == "base"
        assert data["metadata"]["duration_seconds"] == 60.0

    def test_segments(self, sample_result):
        formatter = JSONFormatter()
        output = formatter.format(sample_result)
        data = json.loads(output)

        assert len(data["segments"]) == 3
        assert data["segments"][0]["start"] == 0.0
        assert data["segments"][0]["text"] == "Hello everyone, welcome to the meeting."


class TestGetFormatter:
    def test_get_txt(self):
        formatter = get_formatter("txt")
        assert isinstance(formatter, TextFormatter)

    def test_get_srt(self):
        formatter = get_formatter("srt")
        assert isinstance(formatter, SRTFormatter)

    def test_get_vtt(self):
        formatter = get_formatter("vtt")
        assert isinstance(formatter, VTTFormatter)

    def test_get_json(self):
        formatter = get_formatter("json")
        assert isinstance(formatter, JSONFormatter)

    def test_unknown_format(self):
        with pytest.raises(ValueError):
            get_formatter("unknown")

    def test_case_insensitive(self):
        formatter = get_formatter("TXT")
        assert isinstance(formatter, TextFormatter)

    def test_with_dot(self):
        formatter = get_formatter(".srt")
        assert isinstance(formatter, SRTFormatter)
