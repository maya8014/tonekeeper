"""FFmpeg-based media extraction and lossless video muxing utilities."""

from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

# Containers that natively support uncompressed PCM audio alongside a copied video stream
LOSSLESS_AUDIO_CONTAINERS = {".mkv", ".mov", ".avi"}


def _ensure_ffmpeg() -> str:
    """Ensure FFmpeg is installed and accessible on PATH."""
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path is None:
        raise FileNotFoundError(
            "FFmpeg가 설치되어 있지 않거나 PATH에서 찾을 수 없습니다. "
            "FFmpeg를 설치한 뒤 다시 시도해 주세요. "
            "(Windows: `winget install Gyan.FFmpeg` | macOS: `brew install ffmpeg` | "
            "Ubuntu/Debian: `sudo apt install ffmpeg`)"
        )
    return ffmpeg_path


def _run_ffmpeg(cmd: list[str], task_description: str) -> None:
    """Execute an FFmpeg command and raise a detailed, user-friendly error on failure."""
    logger.debug("Running FFmpeg command (%s): %s", task_description, " ".join(cmd))
    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        stderr_text = result.stderr.strip()
        stderr_lower = stderr_text.lower()
        if (
            "does not contain any stream" in stderr_lower
            or "matches no streams" in stderr_lower
            or "output file #0 does not contain any stream" in stderr_lower
        ):
            raise ValueError(
                "입력 파일에 오디오 트랙이 포함되어 있지 않습니다. "
                "오디오 스트림이 있는 영상 또는 음성 파일을 사용해 주세요."
            )
        if "invalid data found when processing input" in stderr_lower:
            raise ValueError(
                "미디어 파일을 읽을 수 없습니다. 파일이 손상되었거나 지원하지 않는 코덱/형식입니다."
            )
        raise RuntimeError(
            f"FFmpeg {task_description} 중 오류가 발생했습니다 (exit code {result.returncode}):\n"
            f"{stderr_text}"
        )


def extract_audio(
    video_path: str | Path,
    output_audio_path: str | Path,
    sample_rate: int = 44100,
    channels: int = 2,
) -> Path:
    """Extract uncompressed WAV audio from a video file using FFmpeg.

    Args:
        video_path: Path to the source video clip.
        output_audio_path: Destination path for the extracted `.wav` file.
        sample_rate: Target audio sample rate in Hz (default: 44100).
        channels: Number of audio channels (default: 2 for stereo).

    Returns:
        Resolved Path to the extracted WAV file.
    """
    ffmpeg = _ensure_ffmpeg()
    src = Path(video_path).resolve()
    dst = Path(output_audio_path).resolve()

    if not src.is_file():
        raise FileNotFoundError(f"Source video file not found: {src}")

    dst.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(src),
        "-vn",
        "-acodec",
        "pcm_s16le",
        "-ar",
        str(sample_rate),
        "-ac",
        str(channels),
        str(dst),
    ]

    logger.info("Extracting %dHz WAV audio from '%s' -> '%s'", sample_rate, src.name, dst)
    _run_ffmpeg(cmd, task_description="audio extraction")

    if not dst.is_file() or dst.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg completed, but extracted audio file is missing or empty: {dst}")

    return dst


def mux_video_audio(
    video_path: str | Path,
    audio_path: str | Path,
    output_video_path: str | Path,
    audio_codec: str | None = None,
    audio_bitrate: str = "320k",
) -> Path:
    """Losslessly mux the original video stream with the newly processed audio track.

    The video stream is copied without re-encoding (`-c:v copy`). For containers that
    support uncompressed PCM (`.mkv`, `.mov`, `.avi`), PCM audio is used by default;
    for `.mp4` and other containers, high-bitrate AAC (`320k`) is used for universal playback.

    Args:
        video_path: Path to the original video clip (source of video stream).
        audio_path: Path to the final mixed `.wav` audio file.
        output_video_path: Destination path for the muxed video file.
        audio_codec: Optional FFmpeg audio codec override (e.g., "aac", "pcm_s16le", "flac").
        audio_bitrate: Audio bitrate when encoding with a lossy codec (default: "320k").

    Returns:
        Resolved Path to the output video file.
    """
    ffmpeg = _ensure_ffmpeg()
    video_src = Path(video_path).resolve()
    audio_src = Path(audio_path).resolve()
    dst = Path(output_video_path).resolve()

    if not video_src.is_file():
        raise FileNotFoundError(f"Source video file not found: {video_src}")
    if not audio_src.is_file():
        raise FileNotFoundError(f"Processed audio file not found: {audio_src}")

    dst.parent.mkdir(parents=True, exist_ok=True)

    ext = dst.suffix.lower()
    selected_audio_codec = audio_codec or (
        "pcm_s16le" if ext in LOSSLESS_AUDIO_CONTAINERS else "aac"
    )

    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(video_src),
        "-i",
        str(audio_src),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        selected_audio_codec,
    ]

    if selected_audio_codec == "aac":
        cmd.extend(["-b:a", audio_bitrate])

    if ext in {".mp4", ".m4v", ".mov"}:
        cmd.extend(["-movflags", "+faststart"])

    cmd.extend(["-shortest", str(dst)])

    logger.info(
        "Muxing video '%s' (stream copy) + audio '%s' (%s) -> '%s'",
        video_src.name,
        audio_src.name,
        selected_audio_codec,
        dst,
    )
    _run_ffmpeg(cmd, task_description="video/audio muxing")

    if not dst.is_file() or dst.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg completed, but output video file is missing or empty: {dst}")

    return dst
