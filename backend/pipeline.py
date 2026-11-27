"""ToneKeeper Phase 1 CLI Pipeline.

End-to-end local voice tone conversion pipeline for AI-generated videos:
1. Extract 44.1kHz WAV audio from source video (FFmpeg)
2. Separate vocals and background stems (Demucs htdemucs)
3. Convert vocal tone to match reference audio (Chatterbox VC or Seed-VC via BaseVoiceConverter)
4. LUFS-normalize converted vocals, mix with background, and losslessly mux back into video
"""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

# Permanently configure NUMBA_CACHE_DIR before importing any audio/ML modules (librosa/numba)
_NUMBA_CACHE_DIR = Path(
    os.environ.setdefault(
        "NUMBA_CACHE_DIR",
        str(Path(tempfile.gettempdir()) / "numba_cache"),
    )
)
_NUMBA_CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Support both `python backend/pipeline.py` and `python -m backend.pipeline`
if __package__ in (None, ""):
    _PROJECT_ROOT = Path(__file__).resolve().parent.parent
    if str(_PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(_PROJECT_ROOT))

logger = logging.getLogger("tonekeeper.pipeline")


def configure_logging(verbose: bool = False) -> None:
    """Configure timestamped console logging for pipeline stages."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def run_pipeline(
    video_path: str | Path,
    reference_audio_path: str | Path,
    output_video_path: str | Path,
    *,
    device: str = "auto",
    converter_engine: str = "chatterbox",
    diffusion_steps: int = 25,
    demucs_model: str = "htdemucs",
    vocal_gain_db: float = 0.0,
    work_dir: str | Path | None = None,
    keep_temp: bool = False,
) -> Path:
    """Execute the 4-stage ToneKeeper audio/video conversion pipeline.

    Args:
        video_path: Input AI-generated video clip path.
        reference_audio_path: Reference `.wav` voice sample for target speaker tone.
        output_video_path: Destination path for the final muxed video.
        device: Compute device ("auto", "cuda", "mps", or "cpu").
        converter_engine: Registered voice converter key ("chatterbox" or "seedvc").
        diffusion_steps: Number of diffusion steps for diffusion-based engines like Seed-VC.
        demucs_model: Demucs model name for vocal separation (default: "htdemucs").
        vocal_gain_db: Optional extra vocal gain offset in dB after LUFS matching.
        work_dir: Optional directory for intermediate artifacts.
        keep_temp: Preserve intermediate audio files when using a temporary workspace.

    Returns:
        Resolved Path to the final output video file.
    """
    from backend.core.converter import create_converter
    from backend.core.device import get_best_device
    from backend.core.media import extract_audio, mux_video_audio
    from backend.core.mixer import mix_vocals_with_background
    from backend.core.separator import separate_vocals

    src_video = Path(video_path).resolve()
    ref_audio = Path(reference_audio_path).resolve()
    dst_video = Path(output_video_path).resolve()

    if not src_video.is_file():
        raise FileNotFoundError(f"Input video not found: {src_video}")
    if not ref_audio.is_file():
        raise FileNotFoundError(f"Reference audio not found: {ref_audio}")

    engine_key = converter_engine.lower()
    if diffusion_steps < 1:
        raise ValueError(f"--diffusion-steps must be >= 1, got {diffusion_steps}")

    pipeline_start = time.perf_counter()
    resolved_device = get_best_device(device)

    logger.info("=" * 68)
    logger.info("ToneKeeper Pipeline Started")
    logger.info("  Input Video     : %s", src_video)
    logger.info("  Reference Voice : %s", ref_audio)
    logger.info("  Output Video    : %s", dst_video)
    logger.info("  Compute Device  : %s", resolved_device)
    logger.info("  VC Engine       : %s", engine_key)
    if engine_key == "seedvc":
        logger.info("  Diffusion Steps : %d", diffusion_steps)
    logger.info("=" * 68)

    created_temp_dir = work_dir is None
    if work_dir is not None:
        stage_dir = Path(work_dir).resolve()
        stage_dir.mkdir(parents=True, exist_ok=True)
    else:
        stage_dir = Path(tempfile.mkdtemp(prefix="tonekeeper_"))

    logger.info("Intermediate workspace: %s", stage_dir)

    try:
        # ------------------------------------------------------------------
        # Stage 1: Extract 44.1kHz WAV audio from video
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[1/4] 오디오 추출 시작 (FFmpeg -> 44.1kHz WAV)...")
        extracted_audio = extract_audio(
            video_path=src_video,
            output_audio_path=stage_dir / "01_extracted.wav",
            sample_rate=44100,
            channels=2,
        )
        logger.info("[1/4] 오디오 추출 완료 (%.2fs)", time.perf_counter() - t0)

        # ------------------------------------------------------------------
        # Stage 2: Separate vocals and background audio via Demucs (htdemucs)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[2/4] 보컬 / 배경음 분리 시작 (Demucs: %s)...", demucs_model)
        stems = separate_vocals(
            audio_path=extracted_audio,
            output_dir=stage_dir / "02_demucs",
            model_name=demucs_model,
            device=resolved_device,
        )
        logger.info("[2/4] 보컬 / 배경음 분리 완료 (%.2fs)", time.perf_counter() - t0)

        # ------------------------------------------------------------------
        # Stage 3: Zero-shot Voice Conversion (Chatterbox VC / Seed-VC)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[3/4] 목소리 톤 변환 시작 (Engine: %s)...", engine_key)
        converter_kwargs: dict[str, Any] = {}
        if engine_key == "seedvc":
            converter_kwargs["diffusion_steps"] = diffusion_steps
        converter = create_converter(
            engine=engine_key,
            device=resolved_device,
            **converter_kwargs,
        )
        converted_vocals = converter.convert(
            source_audio_path=stems.vocals_path,
            reference_audio_path=ref_audio,
            output_audio_path=stage_dir / "03_converted_vocals.wav",
        )
        logger.info("[3/4] 목소리 톤 변환 완료 (%.2fs)", time.perf_counter() - t0)

        # ------------------------------------------------------------------
        # Stage 4: LUFS-matched mixing + lossless video muxing
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[4/4] LUFS 음량 정규화 믹싱 및 비디오 병합 시작...")
        mixed_audio = mix_vocals_with_background(
            original_vocals_path=stems.vocals_path,
            converted_vocals_path=converted_vocals,
            no_vocals_path=stems.no_vocals_path,
            output_audio_path=stage_dir / "04_mixed_audio.wav",
            vocal_gain_db=vocal_gain_db,
        )
        final_video = mux_video_audio(
            video_path=src_video,
            audio_path=mixed_audio,
            output_video_path=dst_video,
        )
        logger.info("[4/4] 믹싱 및 비디오 병합 완료 (%.2fs)", time.perf_counter() - t0)

        total_elapsed = time.perf_counter() - pipeline_start
        logger.info("=" * 68)
        logger.info("ToneKeeper Pipeline Finished Successfully in %.2fs", total_elapsed)
        logger.info("Final Output: %s", final_video)
        logger.info("=" * 68)
        return final_video

    finally:
        if created_temp_dir and not keep_temp:
            shutil.rmtree(stage_dir, ignore_errors=True)
            logger.debug("Cleaned up temporary workspace: %s", stage_dir)
        elif keep_temp or not created_temp_dir:
            logger.info("Kept intermediate workspace at: %s", stage_dir)


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for ToneKeeper Phase 1."""
    parser = argparse.ArgumentParser(
        prog="tonekeeper",
        description=(
            "ToneKeeper CLI: Preserve background audio while converting human voice tone "
            "in AI-generated video clips to match a reference .wav speaker."
        ),
    )
    parser.add_argument(
        "--video",
        required=True,
        type=Path,
        help="Path to the input video file (e.g., workspace/input/clip.mp4).",
    )
    parser.add_argument(
        "--ref",
        required=True,
        type=Path,
        help="Path to the reference speaker voice .wav file (e.g., workspace/reference/speaker.wav).",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Destination path for the converted output video (e.g., workspace/output/result.mp4).",
    )
    parser.add_argument(
        "--device",
        default="auto",
        choices=("auto", "cuda", "mps", "cpu"),
        help="PyTorch compute device (default: auto -> cuda > mps > cpu).",
    )
    parser.add_argument(
        "--converter",
        default="chatterbox",
        help="Voice conversion engine to use (default: chatterbox; available: chatterbox, seedvc).",
    )
    parser.add_argument(
        "--diffusion-steps",
        default=25,
        type=int,
        help=(
            "Diffusion steps for Seed-VC (default: 25; "
            "recommended 10-15 for fast CPU testing, 25-30 for higher quality)."
        ),
    )
    parser.add_argument(
        "--demucs-model",
        default="htdemucs",
        help="Demucs pretrained model name for stem separation (default: htdemucs).",
    )
    parser.add_argument(
        "--vocal-gain-db",
        default=0.0,
        type=float,
        help="Optional gain adjustment in dB applied to converted vocals after LUFS matching.",
    )
    parser.add_argument(
        "--work-dir",
        default=None,
        type=Path,
        help="Optional directory to store intermediate WAV stems (persisted automatically).",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Keep auto-generated temporary intermediate audio files for debugging.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose debug logging.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    configure_logging(verbose=args.verbose)

    try:
        run_pipeline(
            video_path=args.video,
            reference_audio_path=args.ref,
            output_video_path=args.output,
            device=args.device,
            converter_engine=args.converter,
            diffusion_steps=args.diffusion_steps,
            demucs_model=args.demucs_model,
            vocal_gain_db=args.vocal_gain_db,
            work_dir=args.work_dir,
            keep_temp=args.keep_temp,
        )
    except Exception as exc:
        logger.error("Pipeline failed: %s", exc, exc_info=args.verbose)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
