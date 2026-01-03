"""
Command-line interface for the transcription agent.
"""

import sys
from pathlib import Path
from typing import List, Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from .transcriber import Transcriber
from .formatters import get_formatter, FORMATTERS

console = Console()


@click.group()
@click.version_option(version="1.0.0", prog_name="transcribe")
def main():
    """
    Transcription Agent - Transcribe audio and video files using Whisper.

    Supports Teams meetings, audio files (MP3, WAV, FLAC), and video files (MP4, MKV).
    Outputs to multiple formats: TXT, SRT, VTT, JSON.

    \b
    Examples:
        transcribe file meeting.mp4
        transcribe file meeting.mp4 -f srt -f vtt
        transcribe file meeting.mp4 -m medium -o ./transcripts/
        transcribe batch ./meetings/ -f all
    """
    pass


@main.command("file")
@click.argument("input_file", type=click.Path(exists=True))
@click.option(
    "-o", "--output",
    type=click.Path(),
    help="Output file or directory. Defaults to input file location.",
)
@click.option(
    "-f", "--format",
    "formats",
    multiple=True,
    type=click.Choice(["txt", "srt", "vtt", "json", "all"]),
    default=["txt"],
    help="Output format(s). Use 'all' for all formats. Can specify multiple.",
)
@click.option(
    "-m", "--model",
    type=click.Choice(["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"]),
    default="base",
    help="Whisper model size. Larger = more accurate but slower.",
)
@click.option(
    "-l", "--language",
    type=str,
    default=None,
    help="Language code (e.g., 'en'). Auto-detected if not specified.",
)
@click.option(
    "--translate/--no-translate",
    default=False,
    help="Translate to English instead of transcribing.",
)
@click.option(
    "--timestamps/--no-timestamps",
    default=False,
    help="Include timestamps in text output.",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    help="Show detailed progress information.",
)
def transcribe_file(
    input_file: str,
    output: Optional[str],
    formats: tuple,
    model: str,
    language: Optional[str],
    translate: bool,
    timestamps: bool,
    verbose: bool,
):
    """
    Transcribe a single audio or video file.

    \b
    Examples:
        transcribe file meeting.mp4
        transcribe file meeting.mp4 -f srt -o subtitles/
        transcribe file audio.mp3 -m medium --translate
    """
    input_path = Path(input_file)

    # Check if file is supported
    if not Transcriber.is_supported(input_file):
        console.print(f"[red]Error: Unsupported file format: {input_path.suffix}")
        console.print(f"[dim]Supported formats: {', '.join(Transcriber.SUPPORTED_AUDIO | Transcriber.SUPPORTED_VIDEO)}")
        sys.exit(1)

    # Expand 'all' to all formats
    if "all" in formats:
        formats = tuple(FORMATTERS.keys())

    # Determine output path
    if output:
        output_path = Path(output)
        if output_path.is_dir():
            output_base = output_path / input_path.stem
        else:
            output_base = output_path.with_suffix("")
    else:
        output_base = input_path.with_suffix("")

    try:
        # Initialize transcriber
        transcriber = Transcriber(
            model_name=model,
            language=language,
        )

        # Transcribe
        task = "translate" if translate else "transcribe"
        result = transcriber.transcribe(
            input_file,
            task=task,
            word_timestamps=True,
            verbose=verbose,
        )

        # Display summary
        console.print()
        console.print(Panel(
            f"[bold green]Transcription Complete![/]\n\n"
            f"Duration: {_format_duration(result.duration)}\n"
            f"Words: {result.word_count}\n"
            f"Segments: {result.segment_count}\n"
            f"Language: {result.language}",
            title="Summary",
            border_style="green",
        ))

        # Save to all requested formats
        console.print()
        saved_files = []

        for fmt in set(formats):
            formatter = get_formatter(fmt, include_timestamps=timestamps)
            output_file = formatter.save(result, str(output_base))
            saved_files.append(output_file)
            console.print(f"[green]Saved:[/] {output_file}")

        console.print()
        console.print(f"[bold]Done! {len(saved_files)} file(s) created.")

    except Exception as e:
        console.print(f"[red]Error: {e}")
        if verbose:
            console.print_exception()
        sys.exit(1)


@main.command("batch")
@click.argument("input_dir", type=click.Path(exists=True, file_okay=False))
@click.option(
    "-o", "--output",
    type=click.Path(),
    help="Output directory. Defaults to input directory.",
)
@click.option(
    "-f", "--format",
    "formats",
    multiple=True,
    type=click.Choice(["txt", "srt", "vtt", "json", "all"]),
    default=["txt"],
    help="Output format(s).",
)
@click.option(
    "-m", "--model",
    type=click.Choice(["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"]),
    default="base",
    help="Whisper model size.",
)
@click.option(
    "-l", "--language",
    type=str,
    default=None,
    help="Language code. Auto-detected if not specified.",
)
@click.option(
    "--recursive/--no-recursive",
    default=False,
    help="Process subdirectories recursively.",
)
@click.option(
    "-v", "--verbose",
    is_flag=True,
    help="Show detailed progress.",
)
def batch_transcribe(
    input_dir: str,
    output: Optional[str],
    formats: tuple,
    model: str,
    language: Optional[str],
    recursive: bool,
    verbose: bool,
):
    """
    Transcribe all audio/video files in a directory.

    \b
    Examples:
        transcribe batch ./meetings/
        transcribe batch ./meetings/ -f all -o ./transcripts/
        transcribe batch ./videos/ --recursive -m medium
    """
    input_path = Path(input_dir)
    output_path = Path(output) if output else input_path

    # Expand 'all' to all formats
    if "all" in formats:
        formats = tuple(FORMATTERS.keys())

    # Find all supported files
    pattern = "**/*" if recursive else "*"
    all_extensions = Transcriber.SUPPORTED_AUDIO | Transcriber.SUPPORTED_VIDEO

    files = []
    for ext in all_extensions:
        files.extend(input_path.glob(f"{pattern}{ext}"))
        files.extend(input_path.glob(f"{pattern}{ext.upper()}"))

    files = sorted(set(files))

    if not files:
        console.print(f"[yellow]No supported files found in {input_dir}")
        sys.exit(0)

    console.print(f"[bold]Found {len(files)} file(s) to transcribe")
    console.print()

    # Initialize transcriber once (model loading is expensive)
    transcriber = Transcriber(model_name=model, language=language)

    success_count = 0
    error_count = 0

    for i, file_path in enumerate(files, 1):
        console.print(f"[bold cyan][{i}/{len(files)}][/] {file_path.name}")

        try:
            result = transcriber.transcribe(str(file_path), verbose=verbose)

            # Determine output base path
            rel_path = file_path.relative_to(input_path)
            output_base = output_path / rel_path.with_suffix("")

            # Save to all formats
            for fmt in set(formats):
                formatter = get_formatter(fmt)
                output_file = formatter.save(result, str(output_base))
                if verbose:
                    console.print(f"  [dim]Saved: {output_file}")

            success_count += 1
            console.print(f"  [green]Done ({result.word_count} words)")

        except Exception as e:
            error_count += 1
            console.print(f"  [red]Error: {e}")

        console.print()

    # Summary
    console.print(Panel(
        f"[bold]Batch Transcription Complete[/]\n\n"
        f"Successful: [green]{success_count}[/]\n"
        f"Failed: [red]{error_count}[/]\n"
        f"Total: {len(files)}",
        border_style="blue",
    ))


@main.command("models")
def list_models():
    """List available Whisper models and their characteristics."""
    table = Table(title="Available Whisper Models")

    table.add_column("Model", style="cyan")
    table.add_column("Parameters", style="green")
    table.add_column("VRAM", style="yellow")
    table.add_column("Speed", style="magenta")
    table.add_column("Accuracy", style="blue")

    models = [
        ("tiny", "39M", "~1GB", "Fastest", "Low"),
        ("base", "74M", "~1GB", "Fast", "Good"),
        ("small", "244M", "~2GB", "Medium", "Better"),
        ("medium", "769M", "~5GB", "Slow", "High"),
        ("large", "1550M", "~10GB", "Slowest", "Highest"),
        ("large-v2", "1550M", "~10GB", "Slowest", "Highest"),
        ("large-v3", "1550M", "~10GB", "Slowest", "Best"),
    ]

    for model in models:
        table.add_row(*model)

    console.print(table)
    console.print()
    console.print("[dim]Tip: Start with 'base' model. Use 'medium' or 'large' for better accuracy.[/]")


@main.command("formats")
def list_formats():
    """List available output formats."""
    table = Table(title="Available Output Formats")

    table.add_column("Format", style="cyan")
    table.add_column("Extension", style="green")
    table.add_column("Description", style="white")
    table.add_column("Use Case", style="yellow")

    formats_info = [
        ("txt", ".txt", "Plain text transcript", "Reading, searching, documentation"),
        ("srt", ".srt", "SubRip subtitle format", "Video subtitles, most players"),
        ("vtt", ".vtt", "WebVTT subtitle format", "Web video, HTML5, Teams"),
        ("json", ".json", "JSON with timestamps", "Processing, analysis, integrations"),
    ]

    for fmt in formats_info:
        table.add_row(*fmt)

    console.print(table)


def _format_duration(seconds: float) -> str:
    """Format duration as human-readable string."""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)

    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    elif minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


if __name__ == "__main__":
    main()
