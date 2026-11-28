"""Vocal and background stem separation using Meta's Demucs (htdemucs)."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from .device import get_best_device

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SeparationResult:
    """Paths to the separated vocal and background stems."""

    vocals_path: Path
    no_vocals_path: Path


def separate_vocals(
    audio_path: str | Path,
    output_dir: str | Path,
    model_name: str = "htdemucs",
    device: str | None = None,
) -> SeparationResult:
    """Separate an audio track into `vocals.wav` and `no_vocals.wav` via Demucs.

    Args:
        audio_path: Path to the input `.wav` file.
        output_dir: Base directory where Demucs writes separated stems.
        model_name: Pretrained Demucs model name (default: "htdemucs").
        device: Optional compute device override ("cuda", "mps", "cpu", or "auto").

    Returns:
        SeparationResult containing resolved paths to `vocals.wav` and `no_vocals.wav`.
    """
    src = Path(audio_path).resolve()
    out_base = Path(output_dir).resolve()

    if not src.is_file():
        raise FileNotFoundError(f"Input audio file for separation not found: {src}")

    out_base.mkdir(parents=True, exist_ok=True)
    resolved_device = get_best_device(device)

    cmd = [
        sys.executable,
        "-m",
        "demucs",
        "--two-stems=vocals",
        "-n",
        model_name,
        "-d",
        resolved_device,
        "-o",
        str(out_base),
        str(src),
    ]

    env = os.environ.copy()
    if resolved_device == "mps":
        # Allow unsupported ops on Apple Silicon MPS to transparently fall back to CPU
        env.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

    logger.info(
        "Running Demucs (%s) on device '%s' to separate '%s'...",
        model_name,
        resolved_device,
        src.name,
    )
    logger.debug("Demucs command: %s", " ".join(cmd))

    result = subprocess.run(
        cmd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )

    if result.returncode != 0:
        combined_err = f"{result.stdout}\n{result.stderr}"
        if "No module named demucs" in combined_err:
            raise RuntimeError(
                "Demucs 패키지가 설치되어 있지 않습니다. "
                "`pip install demucs`로 설치하거나, 보컬 분리 없이 실행하려면 "
                "`--no-separate` 옵션을 사용해 주세요."
            )
        raise RuntimeError(
            f"Demucs 보컬 분리에 실패했습니다 (exit code {result.returncode}):\n"
            f"STDOUT:\n{result.stdout.strip()}\n"
            f"STDERR:\n{result.stderr.strip()}"
        )

    stem_dir = out_base / model_name / src.stem
    vocals_path = stem_dir / "vocals.wav"
    no_vocals_path = stem_dir / "no_vocals.wav"

    if not vocals_path.is_file() or not no_vocals_path.is_file():
        raise FileNotFoundError(
            f"Demucs finished, but expected stems were not found in '{stem_dir}'. "
            f"Expected: vocals.wav and no_vocals.wav."
        )

    logger.info(
        "Separation complete: vocals='%s', background='%s'",
        vocals_path,
        no_vocals_path,
    )
    return SeparationResult(vocals_path=vocals_path, no_vocals_path=no_vocals_path)
