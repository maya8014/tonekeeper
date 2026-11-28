"""LUFS loudness-matched audio mixing using soundfile and pyloudnorm."""

from __future__ import annotations

import logging
from math import gcd
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import resample_poly

logger = logging.getLogger(__name__)


def _to_2d(audio: np.ndarray) -> np.ndarray:
    """Ensure audio array has shape `(samples, channels)` as float64."""
    arr = np.asarray(audio, dtype=np.float64)
    if arr.ndim == 1:
        return arr[:, np.newaxis]
    return arr


def _resample_audio(audio: np.ndarray, src_sr: int, dst_sr: int) -> np.ndarray:
    """High-quality polyphase resampling when sample rates differ."""
    if src_sr == dst_sr:
        return audio
    divisor = gcd(src_sr, dst_sr)
    up = dst_sr // divisor
    down = src_sr // divisor
    logger.info("Resampling converted vocals: %d Hz -> %d Hz", src_sr, dst_sr)
    return resample_poly(audio, up=up, down=down, axis=0)


def _match_channels(audio: np.ndarray, target_channels: int) -> np.ndarray:
    """Match channel count (e.g., upmix mono converted vocals to stereo)."""
    current_channels = audio.shape[1]
    if current_channels == target_channels:
        return audio
    if current_channels == 1 and target_channels > 1:
        return np.repeat(audio, target_channels, axis=1)
    if current_channels > target_channels and target_channels == 1:
        return np.mean(audio, axis=1, keepdims=True)
    return audio[:, :target_channels]


def _match_length(audio: np.ndarray, target_samples: int) -> np.ndarray:
    """Pad with silence or trim slightly so vocals align with the background track."""
    current_samples = audio.shape[0]
    if current_samples == target_samples:
        return audio
    if current_samples < target_samples:
        pad_len = target_samples - current_samples
        logger.debug("Padding converted vocals with %d trailing zero samples.", pad_len)
        return np.pad(audio, ((0, pad_len), (0, 0)), mode="constant")
    logger.debug(
        "Trimming converted vocals from %d to %d samples to match background.",
        current_samples,
        target_samples,
    )
    return audio[:target_samples, :]


def _measure_lufs(audio: np.ndarray, sample_rate: int) -> float | None:
    """Measure integrated LUFS loudness, gracefully handling very short or silent clips."""
    duration_sec = audio.shape[0] / float(sample_rate)
    if duration_sec <= 0.0:
        return None

    # ITU-R BS.1770 uses a 0.4s gating block by default; shrink for ultra-short clips
    block_size = 0.4 if duration_sec >= 0.4 else max(0.05, duration_sec * 0.5)
    meter = pyln.Meter(sample_rate, block_size=block_size)

    try:
        loudness = float(meter.integrated_loudness(audio))
    except ValueError as exc:
        logger.warning("Could not measure LUFS (%s); skipping loudness measurement.", exc)
        return None

    if not np.isfinite(loudness):
        return None
    return loudness


def _normalize_to_reference_lufs(
    converted_vocals: np.ndarray,
    original_vocals: np.ndarray,
    sample_rate: int,
) -> np.ndarray:
    """Normalize `converted_vocals` to match the integrated LUFS of `original_vocals`."""
    target_lufs = _measure_lufs(original_vocals, sample_rate)
    current_lufs = _measure_lufs(converted_vocals, sample_rate)

    if target_lufs is None or current_lufs is None:
        logger.warning(
            "LUFS normalization skipped (original_lufs=%s, converted_lufs=%s). "
            "Falling back to RMS energy matching.",
            target_lufs,
            current_lufs,
        )
        orig_rms = float(np.sqrt(np.mean(np.square(original_vocals))))
        conv_rms = float(np.sqrt(np.mean(np.square(converted_vocals))))
        if orig_rms > 1e-8 and conv_rms > 1e-8:
            gain = orig_rms / conv_rms
            return converted_vocals * gain
        return converted_vocals

    logger.info(
        "Normalizing vocal loudness: converted=%.2f LUFS -> target=%.2f LUFS (delta=%+.2f dB)",
        current_lufs,
        target_lufs,
        target_lufs - current_lufs,
    )
    return pyln.normalize.loudness(converted_vocals, current_lufs, target_lufs)


def mix_vocals_with_background(
    original_vocals_path: str | Path,
    converted_vocals_path: str | Path,
    no_vocals_path: str | Path | None,
    output_audio_path: str | Path,
    vocal_gain_db: float = 0.0,
    peak_ceiling: float = 0.99,
) -> Path:
    """Normalize converted vocals to original vocal LUFS and optionally mix with background audio.

    Args:
        original_vocals_path: Path to the original vocal/audio `.wav` (loudness reference).
        converted_vocals_path: Path to the voice-converted vocal `.wav`.
        no_vocals_path: Optional path to the Demucs `no_vocals.wav` background track.
            When `None` (e.g., `--no-separate` mode), returns LUFS-normalized converted audio only.
        output_audio_path: Destination path for the final mixed `.wav` file.
        vocal_gain_db: Optional extra gain trim in dB applied to vocals after LUFS matching.
        peak_ceiling: Maximum linear peak amplitude allowed before soft headroom scaling.

    Returns:
        Resolved Path to the mixed `.wav` audio file.
    """
    orig_path = Path(original_vocals_path).resolve()
    conv_path = Path(converted_vocals_path).resolve()
    bg_path = Path(no_vocals_path).resolve() if no_vocals_path is not None else None
    dst = Path(output_audio_path).resolve()

    required_files: list[tuple[str, Path]] = [
        ("Original vocals", orig_path),
        ("Converted vocals", conv_path),
    ]
    if bg_path is not None:
        required_files.append(("Background audio", bg_path))

    for label, path in required_files:
        if not path.is_file():
            raise FileNotFoundError(f"{label} file not found: {path}")

    orig_audio_raw, orig_sr = sf.read(str(orig_path), always_2d=True, dtype="float64")
    conv_audio_raw, conv_sr = sf.read(str(conv_path), always_2d=True, dtype="float64")

    if bg_path is not None:
        bg_audio_raw, target_sr = sf.read(str(bg_path), always_2d=True, dtype="float64")
        bg_audio = _to_2d(bg_audio_raw)
        orig_audio = _resample_audio(_to_2d(orig_audio_raw), orig_sr, target_sr)
        conv_audio = _resample_audio(_to_2d(conv_audio_raw), conv_sr, target_sr)
        target_channels = bg_audio.shape[1]
        target_samples = bg_audio.shape[0]
    else:
        bg_audio = None
        target_sr = orig_sr
        orig_audio = _to_2d(orig_audio_raw)
        conv_audio = _resample_audio(_to_2d(conv_audio_raw), conv_sr, target_sr)
        target_channels = orig_audio.shape[1]
        target_samples = orig_audio.shape[0]

    orig_audio = _match_length(_match_channels(orig_audio, target_channels), target_samples)
    conv_audio = _match_length(_match_channels(conv_audio, target_channels), target_samples)

    normalized_vocals = _normalize_to_reference_lufs(
        converted_vocals=conv_audio,
        original_vocals=orig_audio,
        sample_rate=target_sr,
    )

    if vocal_gain_db != 0.0:
        gain_linear = 10.0 ** (vocal_gain_db / 20.0)
        normalized_vocals = normalized_vocals * gain_linear
        logger.info("Applied additional vocal gain trim: %+.2f dB", vocal_gain_db)

    mixed = normalized_vocals + bg_audio if bg_audio is not None else normalized_vocals

    peak = float(np.max(np.abs(mixed))) if mixed.size > 0 else 0.0
    if peak > peak_ceiling:
        scale = peak_ceiling / peak
        logger.warning(
            "Mixed audio peak (%.3f) exceeded ceiling (%.2f); scaling by %.4f to prevent clipping.",
            peak,
            peak_ceiling,
            scale,
        )
        mixed = mixed * scale

    dst.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(dst), mixed.astype(np.float32), samplerate=target_sr, subtype="PCM_16")

    logger.info(
        "Audio %s complete: saved '%s' (sr=%dHz, channels=%d, duration=%.2fs)",
        "mixing" if bg_audio is not None else "normalization",
        dst,
        target_sr,
        target_channels,
        target_samples / float(target_sr),
    )
    return dst
