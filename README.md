<h1 align="center">
  🎙️ Transcription Agent
</h1>

<p align="center">
  <strong>Local AI-powered transcription for Teams meetings and audio/video files</strong>
</p>

<p align="center">
  <a href="#features">Features</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#usage">Usage</a> •
  <a href="#api">API</a> •
  <a href="#contributing">Contributing</a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9+-blue.svg" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/whisper-local-orange.svg" alt="Local Whisper">
  <img src="https://img.shields.io/badge/Teams-optimized-purple.svg" alt="Teams Optimized">
</p>

---

A CLI tool for transcribing audio and video files using **OpenAI Whisper** running locally. Optimized for Microsoft Teams meetings with support for multiple output formats. No cloud API needed - your data stays private.

## Features

| Feature | Description |
|---------|-------------|
| 🔒 **Private & Local** | Whisper runs entirely on your machine - no data sent to cloud |
| 📹 **Teams Optimized** | Auto-extracts meeting metadata, parses existing VTT transcripts |
| 📄 **Multi-Format** | Export to TXT, SRT, VTT, or JSON with timestamps |
| 📁 **Batch Processing** | Transcribe entire folders of recordings in one command |
| 🎯 **Model Selection** | Choose speed vs accuracy: tiny → base → small → medium → large |
| ⏱️ **Word Timestamps** | Precise timing for every word (great for subtitles) |
| 🌍 **Multi-Language** | Auto-detect or specify 99+ languages |
| 🔄 **Translation** | Translate any language to English |

## Quick Start

### Prerequisites

- Python 3.9+
- FFmpeg (for audio extraction)
- ~1-10GB disk space (depending on model)

### Installation

```bash
# Clone the repository
git clone https://github.com/timkralik/transcription-agent.git
cd transcription-agent

# Quick setup (creates venv and installs deps)
./setup.sh

# Or manual setup:
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

<details>
<summary>📦 System Dependencies</summary>

```bash
# Ubuntu/Debian
sudo apt install ffmpeg python3-venv

# macOS
brew install ffmpeg

# Windows
# Download FFmpeg from https://ffmpeg.org/download.html
# Add to PATH
```

</details>

### First Transcription

```bash
# Activate environment
source venv/bin/activate

# Transcribe a file
python transcribe.py file meeting.mp4

# Output: meeting.txt with full transcript
```

## Usage

### Single File

```bash
# Basic transcription (outputs .txt)
python transcribe.py file meeting.mp4

# Multiple output formats
python transcribe.py file meeting.mp4 -f txt -f srt -f vtt

# All formats at once
python transcribe.py file meeting.mp4 -f all

# Higher accuracy (slower)
python transcribe.py file meeting.mp4 -m medium

# Translate to English
python transcribe.py file german-meeting.mp4 --translate

# Custom output location
python transcribe.py file meeting.mp4 -o ./transcripts/
```

### Batch Processing

```bash
# Transcribe all files in a folder
python transcribe.py batch ./meetings/

# Recursive with all formats
python transcribe.py batch ./meetings/ --recursive -f all

# High quality batch
python transcribe.py batch ./meetings/ -m medium -f txt -f vtt
```

### Commands Reference

| Command | Description |
|---------|-------------|
| `transcribe file <path>` | Transcribe single audio/video file |
| `transcribe batch <dir>` | Batch transcribe directory |
| `transcribe models` | List available Whisper models |
| `transcribe formats` | List output formats |

### Options

| Option | Short | Description |
|--------|-------|-------------|
| `--output` | `-o` | Output file or directory |
| `--format` | `-f` | Output format: txt, srt, vtt, json, all |
| `--model` | `-m` | Whisper model size |
| `--language` | `-l` | Language code (e.g., 'en', 'de', 'ja') |
| `--translate` | | Translate to English |
| `--timestamps` | | Include timestamps in text output |
| `--recursive` | | Process subdirectories (batch mode) |
| `--verbose` | `-v` | Show detailed progress |

## Models

| Model | Parameters | VRAM | Speed | Accuracy | Best For |
|-------|------------|------|-------|----------|----------|
| `tiny` | 39M | ~1GB | ⚡⚡⚡⚡ | ★☆☆☆ | Quick drafts, testing |
| `base` | 74M | ~1GB | ⚡⚡⚡ | ★★☆☆ | Daily use, clear audio |
| `small` | 244M | ~2GB | ⚡⚡ | ★★★☆ | Good balance |
| `medium` | 769M | ~5GB | ⚡ | ★★★★ | Important meetings |
| `large` | 1.5B | ~10GB | 🐢 | ★★★★★ | Maximum accuracy |

**Recommendation**: Start with `base`. Use `medium` for important content.

## Supported Formats

### Input

| Type | Extensions |
|------|------------|
| 🎵 Audio | `.mp3` `.wav` `.flac` `.m4a` `.ogg` `.wma` `.aac` |
| 🎬 Video | `.mp4` `.mkv` `.webm` `.avi` `.mov` `.wmv` |

### Output

| Format | Extension | Use Case |
|--------|-----------|----------|
| **Text** | `.txt` | Reading, searching, documentation |
| **SRT** | `.srt` | Video subtitles (VLC, most players) |
| **VTT** | `.vtt` | Web video, Teams, HTML5 |
| **JSON** | `.json` | Processing, analysis, integrations |

## Teams Integration

### Automatic Metadata Extraction

The tool recognizes Teams recording filenames:

```bash
python transcribe.py file "Weekly Sync-20240115_120000-Meeting Recording.mp4"
```

Output includes:
```
Title: Weekly Sync
Date: 2024-01-15 12:00:00
Duration: 45m 30s
```

### Merge with Teams Transcript

Combine Whisper accuracy with Teams speaker identification:

```python
from src.teams import TeamsHandler
from src.transcriber import Transcriber

# Transcribe with Whisper
transcriber = Transcriber(model_name="medium")
result = transcriber.transcribe("meeting.mp4")

# Merge with Teams VTT for speaker names
result = TeamsHandler.merge_with_teams_transcript(result, "meeting.vtt")

# Format as professional transcript
print(TeamsHandler.format_meeting_transcript(result))
```

## Python API

```python
from src.transcriber import Transcriber
from src.formatters import SRTFormatter, JSONFormatter, VTTFormatter

# Initialize
transcriber = Transcriber(
    model_name="base",    # Model size
    language="en",        # Optional: auto-detect if None
)

# Transcribe
result = transcriber.transcribe("meeting.mp4")

# Access results
print(f"Duration: {result.duration:.1f}s")
print(f"Words: {result.word_count}")
print(f"Language: {result.language}")
print(f"Text: {result.text[:200]}...")

# Iterate segments with timestamps
for seg in result.segments:
    print(f"[{seg.start:6.2f}s - {seg.end:6.2f}s] {seg.text}")

# Export to any format
SRTFormatter().save(result, "output.srt")
VTTFormatter().save(result, "output.vtt")
JSONFormatter().save(result, "output.json")
```

## Architecture

```
transcription-agent/
├── transcribe.py          # CLI entry point
├── setup.sh               # Environment setup
├── requirements.txt       # Dependencies
├── src/
│   ├── cli.py             # Click-based CLI
│   ├── transcriber.py     # Whisper engine wrapper
│   ├── formatters.py      # Output formatters (TXT, SRT, VTT, JSON)
│   └── teams.py           # Teams-specific handling
└── tests/
    └── test_formatters.py # Unit tests
```

## Performance Tips

### Use GPU Acceleration

Whisper is **10-20x faster** on GPU:

```bash
# Install CUDA-enabled PyTorch
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

### Optimize for Your Hardware

| Hardware | Recommended Model |
|----------|-------------------|
| CPU only | `tiny` or `base` |
| GPU 4GB | `small` |
| GPU 8GB+ | `medium` or `large` |

### Batch for Efficiency

Model loading is slow. Use batch mode to load once:

```bash
# Slow: loads model 10 times
for f in *.mp4; do python transcribe.py file "$f"; done

# Fast: loads model once
python transcribe.py batch ./ -f all
```

## Troubleshooting

<details>
<summary>❌ FFmpeg not found</summary>

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Verify
ffmpeg -version
```

</details>

<details>
<summary>❌ CUDA out of memory</summary>

Use a smaller model:

```bash
python transcribe.py file meeting.mp4 -m base  # Instead of medium/large
```

</details>

<details>
<summary>❌ Slow transcription</summary>

1. Use GPU if available
2. Use smaller model (`tiny` or `base`)
3. Consider `faster-whisper` (4x speedup):
   ```bash
   pip install faster-whisper
   ```

</details>

<details>
<summary>❌ Poor accuracy</summary>

1. Use larger model (`medium` or `large`)
2. Specify language: `-l en`
3. Ensure clear audio quality

</details>

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black src/

# Type checking
mypy src/
```

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

## License

MIT License - see [LICENSE](LICENSE) file for details.

---

<p align="center">
  Made with ❤️ for better meeting documentation
</p>
