"""
Core transcription engine using OpenAI Whisper.
"""

import os
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field

import whisper
from pydub import AudioSegment
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn

console = Console()


@dataclass
class TranscriptionSegment:
    """A segment of transcribed text with timing information."""

    id: int
    start: float  # Start time in seconds
    end: float    # End time in seconds
    text: str
    words: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class TranscriptionResult:
    """Complete transcription result with metadata."""

    text: str
    segments: List[TranscriptionSegment]
    language: str
    duration: float  # Total audio duration in seconds
    source_file: str
    model_name: str

    @property
    def word_count(self) -> int:
        return len(self.text.split())

    @property
    def segment_count(self) -> int:
        return len(self.segments)


class Transcriber:
    """
    Whisper-based transcription engine.

    Supports multiple Whisper model sizes:
    - tiny: Fastest, lowest accuracy (~1GB VRAM)
    - base: Fast, good for clear audio (~1GB VRAM)
    - small: Balanced speed/accuracy (~2GB VRAM)
    - medium: High accuracy (~5GB VRAM)
    - large: Highest accuracy (~10GB VRAM)
    """

    SUPPORTED_AUDIO = {'.mp3', '.wav', '.flac', '.m4a', '.ogg', '.wma', '.aac'}
    SUPPORTED_VIDEO = {'.mp4', '.mkv', '.webm', '.avi', '.mov', '.wmv'}

    def __init__(
        self,
        model_name: str = "base",
        device: Optional[str] = None,
        language: Optional[str] = None,
    ):
        """
        Initialize the transcriber.

        Args:
            model_name: Whisper model size (tiny, base, small, medium, large)
            device: Device to run on (cuda, cpu, or None for auto-detect)
            language: Language code (e.g., 'en') or None for auto-detect
        """
        self.model_name = model_name
        self.device = device
        self.language = language
        self._model = None

    @property
    def model(self):
        """Lazy-load the Whisper model."""
        if self._model is None:
            with console.status(f"[bold blue]Loading Whisper {self.model_name} model..."):
                self._model = whisper.load_model(self.model_name, device=self.device)
            console.print(f"[green]Model loaded: {self.model_name}")
        return self._model

    def transcribe(
        self,
        file_path: str,
        task: str = "transcribe",
        word_timestamps: bool = True,
        verbose: bool = False,
    ) -> TranscriptionResult:
        """
        Transcribe an audio or video file.

        Args:
            file_path: Path to the audio/video file
            task: 'transcribe' or 'translate' (translate to English)
            word_timestamps: Include word-level timestamps
            verbose: Print progress information

        Returns:
            TranscriptionResult with full transcription data
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Extract audio if video file
        audio_path = self._prepare_audio(file_path)

        try:
            # Get audio duration
            audio = AudioSegment.from_file(str(audio_path))
            duration = len(audio) / 1000.0  # Convert to seconds

            # Transcribe with Whisper
            console.print(f"[bold]Transcribing: {file_path.name}")
            console.print(f"[dim]Duration: {self._format_duration(duration)}")

            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                TimeElapsedColumn(),
                console=console,
            ) as progress:
                task_id = progress.add_task("Processing...", total=None)

                result = self.model.transcribe(
                    str(audio_path),
                    task=task,
                    language=self.language,
                    word_timestamps=word_timestamps,
                    verbose=verbose,
                )

                progress.update(task_id, description="[green]Complete!")

            # Convert to our result format
            segments = []
            for i, seg in enumerate(result.get("segments", [])):
                words = []
                if "words" in seg:
                    words = [
                        {"word": w["word"], "start": w["start"], "end": w["end"]}
                        for w in seg["words"]
                    ]

                segments.append(TranscriptionSegment(
                    id=i + 1,
                    start=seg["start"],
                    end=seg["end"],
                    text=seg["text"].strip(),
                    words=words,
                ))

            return TranscriptionResult(
                text=result["text"].strip(),
                segments=segments,
                language=result.get("language", self.language or "unknown"),
                duration=duration,
                source_file=str(file_path),
                model_name=self.model_name,
            )

        finally:
            # Clean up temp file if we created one
            if audio_path != file_path and audio_path.exists():
                audio_path.unlink()

    def _prepare_audio(self, file_path: Path) -> Path:
        """
        Prepare audio for transcription.
        Extracts audio from video files if necessary.
        """
        suffix = file_path.suffix.lower()

        # If it's already a supported audio format, use directly
        if suffix in self.SUPPORTED_AUDIO:
            return file_path

        # If it's a video file, extract audio
        if suffix in self.SUPPORTED_VIDEO:
            console.print(f"[dim]Extracting audio from video...")

            # Create temp file for extracted audio
            temp_audio = Path(tempfile.mktemp(suffix=".wav"))

            # Use pydub to extract audio (requires ffmpeg)
            video = AudioSegment.from_file(str(file_path))
            video.export(str(temp_audio), format="wav")

            return temp_audio

        raise ValueError(f"Unsupported file format: {suffix}")

    def _format_duration(self, seconds: float) -> str:
        """Format duration as HH:MM:SS."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)

        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        return f"{minutes:02d}:{secs:02d}"

    @classmethod
    def is_supported(cls, file_path: str) -> bool:
        """Check if a file format is supported."""
        suffix = Path(file_path).suffix.lower()
        return suffix in cls.SUPPORTED_AUDIO | cls.SUPPORTED_VIDEO

    @classmethod
    def list_models(cls) -> List[str]:
        """List available Whisper models."""
        return ["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"]
