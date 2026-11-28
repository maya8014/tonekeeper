"""ToneKeeper Studio CLI Pipeline (v0.1.0 Alpha).

End-to-end local voice tone conversion pipeline for AI-generated videos:
1. Extract 44.1kHz WAV audio from source video (FFmpeg)
2. Separate vocals and background stems (Demucs htdemucs; optional via --no-separate,
   with optional reference background removal via --clean-ref)
3. Convert vocal tone to match reference audio (Seed-VC or Chatterbox VC via BaseVoiceConverter)
4. LUFS-normalize converted vocals, mix with background (when separated), and losslessly mux back into video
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

SUPPORTED_VIDEO_EXTENSIONS: frozenset[str] = frozenset(
    {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".flv", ".wmv", ".ts", ".mpeg", ".mpg"}
)
SUPPORTED_AUDIO_EXTENSIONS: frozenset[str] = frozenset(
    {".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aac", ".opus", ".wma", ".aiff", ".aif"}
)
SUPPORTED_EXTRACT_MEDIA_EXTENSIONS: frozenset[str] = (
    SUPPORTED_VIDEO_EXTENSIONS | SUPPORTED_AUDIO_EXTENSIONS
)
SUPPORTED_CONVERTERS: tuple[str, ...] = ("seedvc", "chatterbox")
SUPPORTED_EXTRACT_MODES: tuple[str, ...] = ("audio", "vocals")

_SILENCE_PEAK_THRESHOLD = 1e-5
_MIN_AUDIO_DURATION_SEC = 0.05


def configure_logging(verbose: bool = False) -> None:
    """Configure timestamped console logging for pipeline stages."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def ensure_ffmpeg_available() -> str:
    """Verify FFmpeg is installed and available on PATH."""
    ffmpeg_path = shutil.which("ffmpeg")
    if ffmpeg_path is None:
        raise FileNotFoundError(
            "FFmpeg가 설치되어 있지 않거나 PATH에서 찾을 수 없습니다. "
            "FFmpeg를 설치한 뒤 다시 시도해 주세요. "
            "(Windows: `winget install Gyan.FFmpeg` | macOS: `brew install ffmpeg` | "
            "Ubuntu/Debian: `sudo apt install ffmpeg`)"
        )
    return ffmpeg_path


def validate_media_extension(
    file_path: Path,
    allowed_extensions: frozenset[str],
    label: str,
) -> None:
    """Validate that `file_path` has a supported file extension."""
    ext = file_path.suffix.lower()
    if not ext or ext not in allowed_extensions:
        supported_list = ", ".join(sorted(allowed_extensions))
        shown_ext = ext if ext else "(확장자 없음)"
        raise ValueError(
            f"지원하지 않는 {label} 확장자입니다: '{shown_ext}' ({file_path.name}). "
            f"지원 형식: {supported_list}"
        )


def validate_input_file(
    file_path: Path,
    allowed_extensions: frozenset[str],
    label: str,
) -> None:
    """Validate file existence, non-zero byte size, and supported extension."""
    if not file_path.is_file():
        raise FileNotFoundError(f"{label} 파일을 찾을 수 없습니다: {file_path}")
    validate_media_extension(file_path, allowed_extensions, label)
    if file_path.stat().st_size == 0:
        raise ValueError(f"{label} 파일이 비어 있습니다 (0 bytes): {file_path.name}")


def validate_audio_wav(
    audio_path: Path,
    label: str,
    *,
    min_duration_sec: float = _MIN_AUDIO_DURATION_SEC,
    empty_hint: str | None = None,
) -> float:
    """Validate that a WAV file is readable, non-empty, and contains non-silent audio.

    Returns:
        Duration of the audio file in seconds.
    """
    import numpy as np
    import soundfile as sf

    if not audio_path.is_file():
        raise FileNotFoundError(f"{label} 파일을 찾을 수 없습니다: {audio_path}")
    if audio_path.stat().st_size == 0:
        raise ValueError(f"{label} 파일이 비어 있습니다 (0 bytes).")

    try:
        audio_data, sample_rate = sf.read(str(audio_path), always_2d=True, dtype="float32")
    except Exception as exc:
        raise ValueError(
            f"{label} 파일을 디코딩할 수 없습니다. 손상되었거나 지원하지 않는 오디오 형식입니다: {exc}"
        ) from exc

    if sample_rate <= 0 or audio_data.shape[0] == 0:
        raise ValueError(f"{label}에 오디오 샘플이 없습니다 (빈 오디오).")

    duration_sec = audio_data.shape[0] / float(sample_rate)
    if duration_sec < min_duration_sec:
        raise ValueError(
            f"{label}의 길이가 너무 짧습니다 ({duration_sec:.2f}초). "
            f"최소 {min_duration_sec:.2f}초 이상의 오디오가 필요합니다."
        )

    peak = float(np.max(np.abs(audio_data)))
    if not np.isfinite(peak) or peak < _SILENCE_PEAK_THRESHOLD:
        hint = f" {empty_hint}" if empty_hint else ""
        raise ValueError(
            f"{label}에 감지 가능한 음성/소리 신호가 없습니다 (완전 무음 또는 빈 오디오).{hint}"
        )

    return duration_sec


def extract_audio_from_media(
    media_path: str | Path,
    output_wav_path: str | Path,
    *,
    mode: str = "audio",
    device: str = "auto",
    demucs_model: str = "htdemucs",
    work_dir: str | Path | None = None,
) -> Path:
    """Extract full 44.1kHz WAV audio or pure Demucs vocals from a video/audio file.

    Args:
        media_path: Input video (or audio) file path.
        output_wav_path: Destination `.wav` file path.
        mode: `"audio"` (FFmpeg 44.1kHz stereo WAV) or `"vocals"` (Demucs vocals only).
        device: PyTorch compute device for Demucs (`"auto"`, `"cuda"`, `"mps"`, `"cpu"`).
        demucs_model: Demucs model name when `mode == "vocals"` (default: `"htdemucs"`).
        work_dir: Optional working directory for intermediate files.

    Returns:
        Resolved Path to the extracted `.wav` file.
    """
    from backend.core.device import get_best_device
    from backend.core.media import extract_audio
    from backend.core.separator import separate_vocals

    ensure_ffmpeg_available()

    src_media = Path(media_path).resolve()
    dst_wav = Path(output_wav_path).resolve()
    selected_mode = mode.strip().lower()

    if selected_mode not in SUPPORTED_EXTRACT_MODES:
        raise ValueError(
            f"지원하지 않는 추출 모드입니다: '{mode}'. "
            f"사용 가능한 모드: {', '.join(SUPPORTED_EXTRACT_MODES)}"
        )

    validate_input_file(src_media, SUPPORTED_EXTRACT_MEDIA_EXTENSIONS, "입력 미디어")

    if dst_wav.suffix.lower() != ".wav":
        raise ValueError(
            f"음성 추출 출력 파일은 '.wav' 확장자여야 합니다: '{dst_wav.name}'"
        )

    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    start_time = time.perf_counter()

    if selected_mode == "audio":
        t0 = time.perf_counter()
        logger.info("[1/1] 오디오 추출 시작 (FFmpeg -> 44.1kHz WAV)...")
        extract_audio(
            video_path=src_media,
            output_audio_path=dst_wav,
            sample_rate=44100,
            channels=2,
        )
        duration = validate_audio_wav(dst_wav, "추출된 오디오")
        logger.info(
            "[1/1] 오디오 추출 완료 (%.2fs, 길이 %.2fs)",
            time.perf_counter() - t0,
            duration,
        )
        logger.info(
            "Audio extraction finished in %.2fs -> %s",
            time.perf_counter() - start_time,
            dst_wav,
        )
        return dst_wav

    # mode == "vocals"
    resolved_device = get_best_device(device)
    created_temp_dir = work_dir is None
    if work_dir is not None:
        stage_dir = Path(work_dir).resolve()
        stage_dir.mkdir(parents=True, exist_ok=True)
    else:
        stage_dir = Path(tempfile.mkdtemp(prefix="tonekeeper_extract_"))

    try:
        t0 = time.perf_counter()
        logger.info("[1/2] 오디오 추출 시작 (FFmpeg -> 44.1kHz WAV)...")
        extracted_full = extract_audio(
            video_path=src_media,
            output_audio_path=stage_dir / "01_extracted.wav",
            sample_rate=44100,
            channels=2,
        )
        validate_audio_wav(extracted_full, "입력 파일에서 추출된 오디오")
        logger.info("[1/2] 오디오 추출 완료 (%.2fs)", time.perf_counter() - t0)

        t0 = time.perf_counter()
        logger.info("[2/2] 순수 보컬 분리 시작 (Demucs: %s, device: %s)...", demucs_model, resolved_device)
        stems = separate_vocals(
            audio_path=extracted_full,
            output_dir=stage_dir / "02_demucs",
            model_name=demucs_model,
            device=resolved_device,
        )
        duration = validate_audio_wav(
            stems.vocals_path,
            "분리된 보컬 오디오",
            empty_hint="입력 영상에 사람 목소리가 포함되어 있는지 확인하거나 '전체 오디오 (WAV)' 모드를 사용해 보세요.",
        )
        shutil.copy2(stems.vocals_path, dst_wav)
        logger.info(
            "[2/2] 순수 보컬 분리 완료 (%.2fs, 길이 %.2fs)",
            time.perf_counter() - t0,
            duration,
        )
        logger.info(
            "Vocal extraction finished in %.2fs -> %s",
            time.perf_counter() - start_time,
            dst_wav,
        )
        return dst_wav
    finally:
        if created_temp_dir:
            shutil.rmtree(stage_dir, ignore_errors=True)


def run_pipeline(
    video_path: str | Path,
    reference_audio_path: str | Path,
    output_video_path: str | Path,
    *,
    device: str = "auto",
    converter_engine: str = "seedvc",
    diffusion_steps: int = 25,
    demucs_model: str = "htdemucs",
    clean_ref: bool = False,
    no_separate: bool = False,
    vocal_gain_db: float = 0.0,
    work_dir: str | Path | None = None,
    keep_temp: bool = False,
) -> Path:
    """Execute the 4-stage ToneKeeper audio/video conversion pipeline.

    Args:
        video_path: Input AI-generated video clip path.
        reference_audio_path: Reference voice audio sample for target speaker tone.
        output_video_path: Destination path for the final muxed video.
        device: Compute device ("auto", "cuda", "mps", or "cpu").
        converter_engine: Registered voice converter key ("seedvc" or "chatterbox").
        diffusion_steps: Number of diffusion steps for diffusion-based engines like Seed-VC.
        demucs_model: Demucs model name for vocal separation (default: "htdemucs").
        clean_ref: When True, separate vocals from the reference audio with Demucs to remove background noise.
        no_separate: When True, skip Demucs vocal separation on the input video and pass full audio to VC.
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

    ensure_ffmpeg_available()

    src_video = Path(video_path).resolve()
    ref_audio = Path(reference_audio_path).resolve()
    dst_video = Path(output_video_path).resolve()

    validate_input_file(src_video, SUPPORTED_VIDEO_EXTENSIONS, "입력 비디오")
    validate_input_file(ref_audio, SUPPORTED_AUDIO_EXTENSIONS, "레퍼런스 오디오")
    validate_media_extension(dst_video, SUPPORTED_VIDEO_EXTENSIONS, "출력 비디오")

    engine_key = converter_engine.strip().lower()
    if engine_key not in SUPPORTED_CONVERTERS:
        raise ValueError(
            f"지원하지 않는 변환 엔진입니다: '{converter_engine}'. "
            f"사용 가능한 엔진: {', '.join(SUPPORTED_CONVERTERS)}"
        )
    if diffusion_steps < 1:
        raise ValueError(f"--diffusion-steps는 1 이상이어야 합니다 (입력값: {diffusion_steps}).")

    pipeline_start = time.perf_counter()
    resolved_device = get_best_device(device)

    logger.info("=" * 68)
    logger.info("ToneKeeper Studio Pipeline Started")
    logger.info("  Input Video     : %s", src_video)
    logger.info("  Reference Voice : %s", ref_audio)
    logger.info("  Output Video    : %s", dst_video)
    logger.info("  Compute Device  : %s", resolved_device)
    logger.info("  VC Engine       : %s", engine_key)
    if engine_key == "seedvc":
        logger.info("  Diffusion Steps : %d", diffusion_steps)
    logger.info("  Clean Ref       : %s", "ON (Demucs)" if clean_ref else "OFF")
    logger.info("  Skip Separation : %s", "ON (--no-separate)" if no_separate else "OFF (Demucs)")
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
        # Stage 1: Extract 44.1kHz WAV audio from video (+ normalize non-WAV ref)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        logger.info("[1/4] 오디오 추출 시작 (FFmpeg -> 44.1kHz WAV)...")
        extracted_audio = extract_audio(
            video_path=src_video,
            output_audio_path=stage_dir / "01_extracted.wav",
            sample_rate=44100,
            channels=2,
        )
        validate_audio_wav(
            extracted_audio,
            "입력 영상의 오디오",
            empty_hint="소리가 포함된 영상 파일인지 확인해 주세요.",
        )

        # Normalize reference audio to standard WAV when non-WAV (e.g. mp3/m4a/ogg)
        if ref_audio.suffix.lower() != ".wav":
            logger.info("레퍼런스 오디오를 44.1kHz WAV로 표준화 중 (%s)...", ref_audio.suffix.lower())
            prepared_ref_audio = extract_audio(
                video_path=ref_audio,
                output_audio_path=stage_dir / "01_reference_normalized.wav",
                sample_rate=44100,
                channels=2,
            )
        else:
            prepared_ref_audio = ref_audio

        validate_audio_wav(
            prepared_ref_audio,
            "레퍼런스 오디오",
            empty_hint="깨끗한 목소리가 녹음된 5~15초 분량의 오디오를 사용해 주세요.",
        )
        logger.info("[1/4] 오디오 추출 완료 (%.2fs)", time.perf_counter() - t0)

        # ------------------------------------------------------------------
        # Stage 2: Separate vocals & background via Demucs (optional)
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        if no_separate:
            logger.info("[2/4] 보컬 분리 건너뜀 (--no-separate 활성화: 전체 오디오 직접 변환)")
            source_for_vc = extracted_audio
            original_vocals_for_mix = extracted_audio
            background_for_mix: Path | None = None
        else:
            logger.info("[2/4] 보컬 / 배경음 분리 시작 (Demucs: %s)...", demucs_model)
            stems = separate_vocals(
                audio_path=extracted_audio,
                output_dir=stage_dir / "02_demucs",
                model_name=demucs_model,
                device=resolved_device,
            )
            validate_audio_wav(
                stems.vocals_path,
                "분리된 입력 보컬",
                empty_hint="영상에서 사람 목소리가 감지되지 않았습니다. 보컬 분리를 건너뛰려면 --no-separate 옵션을 사용해 보세요.",
            )
            source_for_vc = stems.vocals_path
            original_vocals_for_mix = stems.vocals_path
            background_for_mix = stems.no_vocals_path

        effective_ref_audio = prepared_ref_audio
        if clean_ref:
            logger.info(
                "레퍼런스 오디오 배경음 자동 제거 시작 (--clean-ref, Demucs: %s)...",
                demucs_model,
            )
            ref_stems = separate_vocals(
                audio_path=prepared_ref_audio,
                output_dir=stage_dir / "02_demucs_ref",
                model_name=demucs_model,
                device=resolved_device,
            )
            validate_audio_wav(
                ref_stems.vocals_path,
                "배경음 제거된 레퍼런스 보컬",
                empty_hint="레퍼런스 파일에서 보컬을 분리하지 못했습니다. --clean-ref 옵션을 끄거나 목소리가 뚜렷한 파일을 사용해 주세요.",
            )
            effective_ref_audio = ref_stems.vocals_path
            logger.info("레퍼런스 오디오 배경음 제거 완료: %s", effective_ref_audio.name)

        if no_separate:
            logger.info("[2/4] 보컬 분리 단계 완료 (건너뜀, %.2fs)", time.perf_counter() - t0)
        else:
            logger.info("[2/4] 보컬 / 배경음 분리 완료 (%.2fs)", time.perf_counter() - t0)

        # ------------------------------------------------------------------
        # Stage 3: Zero-shot Voice Conversion (Seed-VC / Chatterbox VC)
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
            source_audio_path=source_for_vc,
            reference_audio_path=effective_ref_audio,
            output_audio_path=stage_dir / "03_converted_vocals.wav",
        )
        validate_audio_wav(
            converted_vocals,
            "변환된 보컬 오디오",
            empty_hint="음성 변환 엔진이 빈 오디오를 생성했습니다. 레퍼런스 파일이나 엔진 설정을 확인해 주세요.",
        )
        logger.info("[3/4] 목소리 톤 변환 완료 (%.2fs)", time.perf_counter() - t0)

        # ------------------------------------------------------------------
        # Stage 4: LUFS-matched mixing/normalization + lossless video muxing
        # ------------------------------------------------------------------
        t0 = time.perf_counter()
        if no_separate:
            logger.info("[4/4] LUFS 음량 정규화 및 비디오 병합 시작...")
        else:
            logger.info("[4/4] LUFS 음량 정규화 믹싱 및 비디오 병합 시작...")
        mixed_audio = mix_vocals_with_background(
            original_vocals_path=original_vocals_for_mix,
            converted_vocals_path=converted_vocals,
            no_vocals_path=background_for_mix,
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
        logger.info("ToneKeeper Studio Pipeline Finished Successfully in %.2fs", total_elapsed)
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
    """Create the CLI argument parser for ToneKeeper Studio."""
    parser = argparse.ArgumentParser(
        prog="tonekeeper",
        description=(
            "ToneKeeper Studio CLI: Keep your characters sounding like themselves. "
            "Preserve background audio while converting human voice tone in AI-generated "
            "video clips to match a reference speaker."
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
        help="Path to the reference speaker voice audio file (e.g., workspace/reference/speaker.wav).",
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
        default="seedvc",
        choices=SUPPORTED_CONVERTERS,
        help="Voice conversion engine to use (default: seedvc; available: seedvc, chatterbox).",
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
        "--clean-ref",
        action="store_true",
        help=(
            "Automatically isolate pure vocals from the reference audio (--ref) using Demucs "
            "(htdemucs) to remove background music/noise before voice conversion."
        ),
    )
    parser.add_argument(
        "--no-separate",
        action="store_true",
        help=(
            "Skip Demucs vocal separation on the input video and pass the full extracted audio "
            "directly to the voice converter (optional mode to avoid Demucs dependency for commercial use)."
        ),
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
            clean_ref=args.clean_ref,
            no_separate=args.no_separate,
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
