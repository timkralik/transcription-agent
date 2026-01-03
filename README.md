# Transcription Agent

A CLI tool for transcribing audio and video files using OpenAI Whisper. Optimized for Microsoft Teams meetings with support for multiple output formats.

## Features

- **Local Transcription** - Uses OpenAI Whisper locally, no cloud API needed
- **Teams Optimized** - Handles Teams meeting recordings and VTT files
- **Multiple Formats** - Output to TXT, SRT, VTT, or JSON
- **Batch Processing** - Transcribe entire folders of recordings
- **Multiple Models** - Choose speed vs accuracy with model selection
- **Word Timestamps** - Precise timing for every word

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/transcription-agent.git
cd transcription-agent

# Quick setup (creates venv and installs deps)
./setup.sh

# Or manual setup:
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Install ffmpeg (required for audio processing)
# Ubuntu/Debian:
sudo apt install ffmpeg python3-venv
# macOS:
brew install ffmpeg
# Windows:
# Download from https://ffmpeg.org/download.html
```

### Basic Usage

```bash
# Transcribe a single file
python transcribe.py file meeting.mp4

# Specify output format
python transcribe.py file meeting.mp4 -f srt

# Multiple formats
python transcribe.py file meeting.mp4 -f txt -f srt -f vtt

# All formats at once
python transcribe.py file meeting.mp4 -f all

# Use a larger model for better accuracy
python transcribe.py file meeting.mp4 -m medium

# Batch transcribe a folder
python transcribe.py batch ./meetings/

# Translate to English
python transcribe.py file meeting.mp4 --translate
```

## Commands

### `transcribe file`

Transcribe a single audio or video file.

```bash
python transcribe.py file <input_file> [options]
```

| Option | Description |
|--------|-------------|
| `-o, --output` | Output file or directory |
| `-f, --format` | Output format: txt, srt, vtt, json, all |
| `-m, --model` | Whisper model: tiny, base, small, medium, large |
| `-l, --language` | Language code (e.g., 'en') |
| `--translate` | Translate to English |
| `--timestamps` | Include timestamps in text output |
| `-v, --verbose` | Show detailed progress |

### `transcribe batch`

Transcribe all files in a directory.

```bash
python transcribe.py batch <input_dir> [options]
```

| Option | Description |
|--------|-------------|
| `-o, --output` | Output directory |
| `-f, --format` | Output format(s) |
| `-m, --model` | Whisper model |
| `--recursive` | Process subdirectories |

### `transcribe models`

List available Whisper models.

```bash
python transcribe.py models
```

### `transcribe formats`

List available output formats.

```bash
python transcribe.py formats
```

## Supported Formats

### Input

| Type | Extensions |
|------|------------|
| Audio | `.mp3`, `.wav`, `.flac`, `.m4a`, `.ogg`, `.wma`, `.aac` |
| Video | `.mp4`, `.mkv`, `.webm`, `.avi`, `.mov`, `.wmv` |

### Output

| Format | Extension | Description |
|--------|-----------|-------------|
| Text | `.txt` | Plain text transcript |
| SRT | `.srt` | SubRip subtitles (most video players) |
| VTT | `.vtt` | WebVTT subtitles (web, Teams) |
| JSON | `.json` | Structured data with timestamps |

## Whisper Models

| Model | Size | Speed | Accuracy | VRAM |
|-------|------|-------|----------|------|
| tiny | 39M | Fastest | Low | ~1GB |
| base | 74M | Fast | Good | ~1GB |
| small | 244M | Medium | Better | ~2GB |
| medium | 769M | Slow | High | ~5GB |
| large | 1.5B | Slowest | Highest | ~10GB |

**Recommendation**: Start with `base` for quick transcriptions, use `medium` or `large` for important meetings.

## Teams Integration

The tool recognizes Teams meeting recordings and extracts metadata:

```bash
# Standard Teams recording
python transcribe.py file "Weekly Sync-20240115_120000-Meeting Recording.mp4"

# Output includes meeting metadata
# Title: Weekly Sync
# Date: 2024-01-15 12:00:00
```

### Using Existing Teams Transcripts

If you have a Teams VTT transcript with speaker names, merge it with Whisper's transcription:

```python
from src.teams import TeamsHandler
from src.transcriber import Transcriber

# Transcribe with Whisper
transcriber = Transcriber(model_name="medium")
result = transcriber.transcribe("meeting.mp4")

# Merge with Teams VTT for speaker identification
result = TeamsHandler.merge_with_teams_transcript(result, "meeting.vtt")

# Format as meeting transcript
transcript = TeamsHandler.format_meeting_transcript(result)
print(transcript)
```

## Examples

### Transcribe a Teams Meeting

```bash
# Basic transcription
python transcribe.py file "Project Review-20240115_140000-Meeting Recording.mp4"

# High-quality with all formats
python transcribe.py file "meeting.mp4" -m medium -f all -o ./transcripts/

# With timestamps in text
python transcribe.py file "meeting.mp4" -f txt --timestamps
```

### Batch Process Weekly Meetings

```bash
# Transcribe all recordings in a folder
python transcribe.py batch ./weekly-meetings/ -f txt -f vtt -m base

# Recursive with medium quality
python transcribe.py batch ./meetings/ --recursive -m medium -f all
```

### Generate Subtitles for Video

```bash
# SRT for most video players
python transcribe.py file video.mp4 -f srt

# VTT for web/Teams
python transcribe.py file video.mp4 -f vtt

# Both formats
python transcribe.py file video.mp4 -f srt -f vtt
```

## Python API

Use the transcriber programmatically:

```python
from src.transcriber import Transcriber
from src.formatters import SRTFormatter, JSONFormatter

# Initialize transcriber
transcriber = Transcriber(
    model_name="base",
    language="en",  # Optional: auto-detect if not specified
)

# Transcribe
result = transcriber.transcribe("meeting.mp4")

# Access results
print(f"Duration: {result.duration} seconds")
print(f"Words: {result.word_count}")
print(f"Full text: {result.text}")

# Iterate segments
for segment in result.segments:
    print(f"[{segment.start:.2f}s] {segment.text}")

# Save to different formats
srt = SRTFormatter()
srt.save(result, "meeting.srt")

json_fmt = JSONFormatter()
json_fmt.save(result, "meeting.json")
```

## Performance Tips

1. **Use GPU**: Whisper is much faster on GPU. Install CUDA-enabled PyTorch.
2. **Choose Right Model**: Start with `base`, upgrade if quality is insufficient.
3. **Batch Process**: Use `batch` command to load model once for multiple files.
4. **Pre-convert Audio**: Convert to WAV if having format issues.

## Troubleshooting

### FFmpeg Not Found

```bash
# Install ffmpeg
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows - download from ffmpeg.org and add to PATH
```

### CUDA Out of Memory

Use a smaller model or add `--device cpu`:

```bash
# Force CPU
python transcribe.py file meeting.mp4 --device cpu
```

### Slow Transcription

1. Use a smaller model (`tiny` or `base`)
2. Enable GPU acceleration
3. Consider `faster-whisper` for 4x speedup

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/
```

## License

MIT License - See LICENSE file for details.
