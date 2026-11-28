"""ToneKeeper Studio - Local FastAPI Web Server (v0.1.0 Alpha).

Keep your characters sounding like themselves.
Open-source AI Voice Consistency Tool by DIVANO INSTITUTE.

Provides a lightweight local web UI and REST API around the ToneKeeper CLI pipeline
(`backend/pipeline.py`) with zero Node.js dependencies.

Run:
    python backend/server.py
    # -> http://127.0.0.1:8000
"""

from __future__ import annotations

import logging
import mimetypes
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import uuid
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

# Permanently configure NUMBA_CACHE_DIR before importing any audio/ML modules
_NUMBA_CACHE_DIR = Path(
    os.environ.setdefault(
        "NUMBA_CACHE_DIR",
        str(Path(tempfile.gettempdir()) / "numba_cache"),
    )
)
_NUMBA_CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Support both `python backend/server.py` and `python -m backend.server`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.pipeline import (
    SUPPORTED_AUDIO_EXTENSIONS,
    SUPPORTED_CONVERTERS,
    SUPPORTED_EXTRACT_MEDIA_EXTENSIONS,
    SUPPORTED_EXTRACT_MODES,
    SUPPORTED_VIDEO_EXTENSIONS,
    ensure_ffmpeg_available,
    validate_media_extension,
)

FRONTEND_DIR = PROJECT_ROOT / "frontend"
WEB_JOBS_DIR = PROJECT_ROOT / "workspace" / "web_jobs"

APP_VERSION = "0.1.0-alpha"
ALLOWED_CONVERTERS = SUPPORTED_CONVERTERS
ALLOWED_DEVICES = ("auto", "cuda", "mps", "cpu")
ALLOWED_EXTRACT_MODES = SUPPORTED_EXTRACT_MODES
VALID_JOB_ID_RE = re.compile(r"^[a-f0-9]{12,32}$")
STAGE_PREFIX_RE = re.compile(r"\[(\d)/(\d)\]\s*(.+)")
MAX_LOG_LINES = 250

logger = logging.getLogger("tonekeeper.server")


def _configure_server_logging() -> None:
    """Configure console logging if not already configured."""
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%H:%M:%S",
        )


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _extract_extension(filename: str | None) -> str:
    if not filename:
        return ""
    return Path(filename).suffix.lower()


def _sanitize_extension(filename: str | None, default_ext: str) -> str:
    if not filename:
        return default_ext
    ext = Path(filename).suffix.lower()
    if re.fullmatch(r"\.[a-z0-9]{1,8}", ext):
        return ext
    return default_ext


def _stage_to_progress(
    stage: int,
    total_stages: int = 4,
    completed_stage: bool = False,
) -> int:
    if stage <= 0:
        return 5
    if total_stages == 1:
        return 96 if completed_stage else 35
    if total_stages == 2:
        base_map = {1: 18, 2: 56}
        done_map = {1: 42, 2: 96}
        return done_map.get(stage, 95) if completed_stage else base_map.get(stage, 15)
    base_map = {1: 12, 2: 32, 3: 62, 4: 88}
    done_map = {1: 22, 2: 48, 3: 84, 4: 98}
    return done_map.get(stage, 95) if completed_stage else base_map.get(stage, 10)


class _ProgressTrackedJob(Protocol):
    stage: int
    stage_done: bool
    total_stages: int
    progress: int
    stage_message: str

    def append_log(self, line: str) -> None: ...


@dataclass
class JobState:
    """In-memory state for a ToneKeeper Studio voice conversion job."""

    job_id: str
    status: str = "queued"  # queued | running | completed | failed
    stage: int = 0
    stage_done: bool = False
    total_stages: int = 4
    progress: int = 0
    stage_message: str = "작업 대기 중..."
    converter: str = "seedvc"
    diffusion_steps: int = 25
    device: str = "auto"
    clean_ref: bool = False
    no_separate: bool = False
    video_filename: str = ""
    ref_filename: str = ""
    job_dir: Path = field(default_factory=Path)
    original_path: Path = field(default_factory=Path)
    ref_path: Path = field(default_factory=Path)
    result_path: Path = field(default_factory=Path)
    created_at: str = field(default_factory=_utc_now_iso)
    started_at: str | None = None
    finished_at: str | None = None
    _started_mono: float | None = None
    _finished_mono: float | None = None
    error: str | None = None
    logs: deque[str] = field(default_factory=lambda: deque(maxlen=MAX_LOG_LINES))

    def append_log(self, line: str) -> None:
        self.logs.append(line)

    def to_dict(self) -> dict[str, Any]:
        elapsed: float | None = None
        if self._started_mono is not None:
            end = self._finished_mono if self._finished_mono is not None else time.perf_counter()
            elapsed = round(max(0.0, end - self._started_mono), 2)

        return {
            "job_id": self.job_id,
            "status": self.status,
            "stage": self.stage,
            "stage_done": self.stage_done,
            "total_stages": self.total_stages,
            "progress": self.progress,
            "stage_message": self.stage_message,
            "converter": self.converter,
            "diffusion_steps": self.diffusion_steps,
            "device": self.device,
            "clean_ref": self.clean_ref,
            "no_separate": self.no_separate,
            "video_filename": self.video_filename,
            "ref_filename": self.ref_filename,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "elapsed_seconds": elapsed,
            "logs": list(self.logs),
            "error": self.error,
            "original_url": f"/api/jobs/{self.job_id}/original",
            "result_url": f"/api/jobs/{self.job_id}/result" if self.status == "completed" else None,
        }


@dataclass
class ExtractJobState:
    """In-memory state for a ToneKeeper Studio audio/vocal extraction job."""

    job_id: str
    status: str = "queued"  # queued | running | completed | failed
    mode: str = "audio"  # audio | vocals
    device: str = "auto"
    stage: int = 0
    stage_done: bool = False
    total_stages: int = 1
    progress: int = 0
    stage_message: str = "추출 대기 중..."
    video_filename: str = ""
    job_dir: Path = field(default_factory=Path)
    input_path: Path = field(default_factory=Path)
    result_path: Path = field(default_factory=Path)
    created_at: str = field(default_factory=_utc_now_iso)
    started_at: str | None = None
    finished_at: str | None = None
    _started_mono: float | None = None
    _finished_mono: float | None = None
    error: str | None = None
    logs: deque[str] = field(default_factory=lambda: deque(maxlen=MAX_LOG_LINES))

    def append_log(self, line: str) -> None:
        self.logs.append(line)

    def to_dict(self) -> dict[str, Any]:
        elapsed: float | None = None
        if self._started_mono is not None:
            end = self._finished_mono if self._finished_mono is not None else time.perf_counter()
            elapsed = round(max(0.0, end - self._started_mono), 2)

        result_url = f"/api/extract/{self.job_id}/result" if self.status == "completed" else None
        download_url = (
            f"/api/extract/{self.job_id}/result?download=1" if self.status == "completed" else None
        )

        return {
            "job_id": self.job_id,
            "status": self.status,
            "mode": self.mode,
            "device": self.device,
            "stage": self.stage,
            "stage_done": self.stage_done,
            "total_stages": self.total_stages,
            "progress": self.progress,
            "stage_message": self.stage_message,
            "video_filename": self.video_filename,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "elapsed_seconds": elapsed,
            "logs": list(self.logs),
            "error": self.error,
            "result_url": result_url,
            "download_url": download_url,
        }


class _JobLogHandler(logging.Handler):
    """Capture pipeline logs emitted on the active worker thread into a job state."""

    def __init__(
        self,
        job: _ProgressTrackedJob,
        lock: threading.Lock,
        thread_id: int,
    ) -> None:
        super().__init__(level=logging.INFO)
        self._job = job
        self._lock = lock
        self._thread_id = thread_id
        self.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
                datefmt="%H:%M:%S",
            )
        )

    def emit(self, record: logging.LogRecord) -> None:
        if record.thread != self._thread_id:
            return
        try:
            formatted = self.format(record)
            raw_message = record.getMessage()
        except Exception:
            return

        with self._lock:
            self._job.append_log(formatted)
            match = STAGE_PREFIX_RE.search(raw_message)
            if match:
                stage_num = int(match.group(1))
                total_num = int(match.group(2))
                detail = match.group(3).strip()
                self._job.stage = stage_num
                self._job.total_stages = total_num
                is_done = ("완료" in detail) or ("건너뜀" in detail)
                self._job.stage_done = is_done
                self._job.progress = max(
                    self._job.progress,
                    _stage_to_progress(
                        stage_num,
                        total_stages=total_num,
                        completed_stage=is_done,
                    ),
                )
                if not is_done:
                    friendly = detail.replace("시작", "중").rstrip(".") + "..."
                    self._job.stage_message = f"[{stage_num}/{total_num}] {friendly}"
                else:
                    self._job.stage_message = f"[{stage_num}/{total_num}] {detail}"


class JobManager:
    """Thread-safe queue and execution manager for ToneKeeper conversion jobs."""

    def __init__(self) -> None:
        self._jobs: dict[str, JobState] = {}
        self._lock = threading.Lock()
        # Run one heavy ML pipeline job at a time to protect CPU/GPU memory
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tonekeeper-job")

    def create_job(
        self,
        *,
        job_id: str,
        converter: str,
        diffusion_steps: int,
        device: str,
        clean_ref: bool,
        no_separate: bool,
        video_filename: str,
        ref_filename: str,
        job_dir: Path,
        original_path: Path,
        ref_path: Path,
        result_path: Path,
    ) -> JobState:
        job = JobState(
            job_id=job_id,
            status="queued",
            stage=0,
            progress=0,
            stage_message="변환 대기열에 등록되었습니다...",
            converter=converter,
            diffusion_steps=diffusion_steps,
            device=device,
            clean_ref=clean_ref,
            no_separate=no_separate,
            video_filename=video_filename,
            ref_filename=ref_filename,
            job_dir=job_dir,
            original_path=original_path,
            ref_path=ref_path,
            result_path=result_path,
        )
        job.append_log(
            f"Job {job_id} queued | engine={converter}, steps={diffusion_steps}, "
            f"device={device}, clean_ref={clean_ref}, no_separate={no_separate}"
        )
        with self._lock:
            self._jobs[job_id] = job
        self._executor.submit(self._run_job, job)
        return job

    def get_job(self, job_id: str) -> JobState | None:
        with self._lock:
            return self._jobs.get(job_id)

    def get_job_snapshot(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.to_dict() if job is not None else None

    def _run_job(self, job: JobState) -> None:
        from backend.pipeline import run_pipeline

        worker_tid = threading.get_ident()
        handler = _JobLogHandler(job=job, lock=self._lock, thread_id=worker_tid)

        target_loggers = [
            logging.getLogger("tonekeeper.pipeline"),
            logging.getLogger("backend"),
        ]
        for target_logger in target_loggers:
            target_logger.setLevel(logging.INFO)
            target_logger.addHandler(handler)

        with self._lock:
            job.status = "running"
            job.started_at = _utc_now_iso()
            job._started_mono = time.perf_counter()
            job.progress = 5
            job.stage_message = "파이프라인 초기화 중..."

        try:
            run_pipeline(
                video_path=job.original_path,
                reference_audio_path=job.ref_path,
                output_video_path=job.result_path,
                device=job.device,
                converter_engine=job.converter,
                diffusion_steps=job.diffusion_steps,
                clean_ref=job.clean_ref,
                no_separate=job.no_separate,
            )
            with self._lock:
                job.status = "completed"
                job.stage = job.total_stages
                job.stage_done = True
                job.progress = 100
                job.stage_message = "변환 완료! 원본과 결과를 비교해 보세요."
                job.finished_at = _utc_now_iso()
                job._finished_mono = time.perf_counter()
        except Exception as exc:
            logger.exception("Conversion job %s failed", job.job_id)
            with self._lock:
                job.status = "failed"
                job.error = str(exc)
                job.stage_message = f"변환 실패: {exc}"
                job.finished_at = _utc_now_iso()
                job._finished_mono = time.perf_counter()
                job.append_log(f"ERROR | {exc}")
        finally:
            for target_logger in target_loggers:
                target_logger.removeHandler(handler)


class ExtractJobManager:
    """Thread-safe queue and execution manager for audio/vocal extraction jobs."""

    def __init__(self) -> None:
        self._jobs: dict[str, ExtractJobState] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tonekeeper-extract")

    def create_job(
        self,
        *,
        job_id: str,
        mode: str,
        device: str,
        video_filename: str,
        job_dir: Path,
        input_path: Path,
        result_path: Path,
    ) -> ExtractJobState:
        total_stages = 2 if mode == "vocals" else 1
        job = ExtractJobState(
            job_id=job_id,
            status="queued",
            mode=mode,
            device=device,
            stage=0,
            total_stages=total_stages,
            progress=0,
            stage_message="추출 대기열에 등록되었습니다...",
            video_filename=video_filename,
            job_dir=job_dir,
            input_path=input_path,
            result_path=result_path,
        )
        job.append_log(
            f"Extract job {job_id} queued | mode={mode}, device={device}, file={video_filename}"
        )
        with self._lock:
            self._jobs[job_id] = job
        self._executor.submit(self._run_job, job)
        return job

    def get_job(self, job_id: str) -> ExtractJobState | None:
        with self._lock:
            return self._jobs.get(job_id)

    def get_job_snapshot(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.to_dict() if job is not None else None

    def _run_job(self, job: ExtractJobState) -> None:
        from backend.pipeline import extract_audio_from_media

        worker_tid = threading.get_ident()
        handler = _JobLogHandler(job=job, lock=self._lock, thread_id=worker_tid)

        target_loggers = [
            logging.getLogger("tonekeeper.pipeline"),
            logging.getLogger("backend"),
        ]
        for target_logger in target_loggers:
            target_logger.setLevel(logging.INFO)
            target_logger.addHandler(handler)

        with self._lock:
            job.status = "running"
            job.started_at = _utc_now_iso()
            job._started_mono = time.perf_counter()
            job.progress = 8
            job.stage_message = "음성 추출 초기화 중..."

        work_dir = job.job_dir / "work"
        try:
            extract_audio_from_media(
                media_path=job.input_path,
                output_wav_path=job.result_path,
                mode=job.mode,
                device=job.device,
                work_dir=work_dir if job.mode == "vocals" else None,
            )
            with self._lock:
                job.status = "completed"
                job.stage = job.total_stages
                job.stage_done = True
                job.progress = 100
                job.stage_message = "추출 완료! 바로 미리듣거나 WAV 파일로 다운로드하세요."
                job.finished_at = _utc_now_iso()
                job._finished_mono = time.perf_counter()
        except Exception as exc:
            logger.exception("Extract job %s failed", job.job_id)
            with self._lock:
                job.status = "failed"
                job.error = str(exc)
                job.stage_message = f"추출 실패: {exc}"
                job.finished_at = _utc_now_iso()
                job._finished_mono = time.perf_counter()
                job.append_log(f"ERROR | {exc}")
        finally:
            shutil.rmtree(work_dir, ignore_errors=True)
            for target_logger in target_loggers:
                target_logger.removeHandler(handler)


job_manager = JobManager()
extract_manager = ExtractJobManager()

app = FastAPI(
    title="ToneKeeper Studio",
    description=(
        "Keep your characters sounding like themselves. "
        "Open-source AI Voice Consistency Tool by DIVANO INSTITUTE."
    ),
    version=APP_VERSION,
)

if FRONTEND_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


def _validate_job_id(job_id: str) -> str:
    if not VALID_JOB_ID_RE.fullmatch(job_id):
        raise HTTPException(status_code=400, detail="Invalid job_id format.")
    return job_id


def _save_upload_file(upload: UploadFile, destination: Path) -> int:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as out_file:
        shutil.copyfileobj(upload.file, out_file, length=1024 * 1024)
    return destination.stat().st_size


def _build_media_response(
    file_path: Path,
    *,
    download_name: str,
    as_attachment: bool,
    default_media_type: str = "video/mp4",
) -> FileResponse:
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Media file not found.")
    if file_path.suffix.lower() == ".wav":
        resolved_media_type = "audio/wav"
    else:
        media_type, _ = mimetypes.guess_type(str(file_path))
        resolved_media_type = media_type or default_media_type

    if as_attachment:
        return FileResponse(
            path=str(file_path),
            media_type=resolved_media_type,
            filename=download_name,
        )
    return FileResponse(
        path=str(file_path),
        media_type=resolved_media_type,
    )


@app.get("/")
def serve_index() -> FileResponse:
    """Serve the ToneKeeper Studio single-page frontend."""
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=500, detail="Frontend index.html not found.")
    return FileResponse(str(index_path), media_type="text/html; charset=utf-8")


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Return server readiness and supported options."""
    return {
        "status": "ok",
        "app": "ToneKeeper Studio",
        "version": APP_VERSION,
        "engines": list(ALLOWED_CONVERTERS),
        "devices": list(ALLOWED_DEVICES),
        "extract_modes": list(ALLOWED_EXTRACT_MODES),
        "ffmpeg_available": shutil.which("ffmpeg") is not None,
        "numba_cache_dir": os.environ.get("NUMBA_CACHE_DIR", ""),
    }


@app.post("/api/convert")
def start_conversion(
    video: UploadFile = File(...),
    ref: UploadFile = File(...),
    converter: str = Form("seedvc"),
    diffusion_steps: int = Form(25),
    device: str = Form("auto"),
    clean_ref: bool = Form(False),
    no_separate: bool = Form(False),
) -> JSONResponse:
    """Upload input video & reference voice and enqueue a background conversion job."""
    try:
        ensure_ffmpeg_available()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    engine = converter.strip().lower()
    if engine not in ALLOWED_CONVERTERS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported converter '{converter}'. Choose from {ALLOWED_CONVERTERS}.",
        )

    selected_device = device.strip().lower()
    if selected_device not in ALLOWED_DEVICES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported device '{device}'. Choose from {ALLOWED_DEVICES}.",
        )

    if not (10 <= diffusion_steps <= 30):
        raise HTTPException(
            status_code=400,
            detail="diffusion_steps must be between 10 and 30.",
        )

    raw_video_ext = _extract_extension(video.filename)
    raw_ref_ext = _extract_extension(ref.filename)
    try:
        if raw_video_ext:
            validate_media_extension(
                Path(video.filename or "original.mp4"),
                SUPPORTED_VIDEO_EXTENSIONS,
                "입력 비디오",
            )
        if raw_ref_ext:
            validate_media_extension(
                Path(ref.filename or "reference.wav"),
                SUPPORTED_AUDIO_EXTENSIONS,
                "레퍼런스 오디오",
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job_id = uuid.uuid4().hex[:16]
    job_dir = (WEB_JOBS_DIR / job_id).resolve()
    job_dir.mkdir(parents=True, exist_ok=True)

    video_ext = _sanitize_extension(video.filename, ".mp4")
    ref_ext = _sanitize_extension(ref.filename, ".wav")
    # Prefer .mp4 output for browser <video> playback compatibility unless webm/mkv
    result_ext = video_ext if video_ext in {".mp4", ".webm", ".mkv"} else ".mp4"

    original_path = job_dir / f"original{video_ext}"
    ref_path = job_dir / f"reference{ref_ext}"
    result_path = job_dir / f"result{result_ext}"

    try:
        video_size = _save_upload_file(video, original_path)
        ref_size = _save_upload_file(ref, ref_path)
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded files: {exc}") from exc
    finally:
        video.file.close()
        ref.file.close()

    if video_size == 0 or ref_size == 0:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail="업로드된 비디오 또는 레퍼런스 오디오 파일이 비어 있습니다 (0 bytes).",
        )

    job = job_manager.create_job(
        job_id=job_id,
        converter=engine,
        diffusion_steps=diffusion_steps,
        device=selected_device,
        clean_ref=clean_ref,
        no_separate=no_separate,
        video_filename=video.filename or f"original{video_ext}",
        ref_filename=ref.filename or f"reference{ref_ext}",
        job_dir=job_dir,
        original_path=original_path,
        ref_path=ref_path,
        result_path=result_path,
    )
    return JSONResponse(status_code=202, content=job.to_dict())


@app.get("/api/jobs/{job_id}")
def get_job_status(job_id: str) -> dict[str, Any]:
    """Return current status, stage message, recent logs, and media URLs for a job."""
    _validate_job_id(job_id)
    snapshot = job_manager.get_job_snapshot(job_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return snapshot


@app.get("/api/jobs/{job_id}/original")
def stream_original_video(
    job_id: str,
    download: bool = Query(False),
) -> FileResponse:
    """Stream or download the uploaded original video for a job."""
    _validate_job_id(job_id)
    job = job_manager.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    return _build_media_response(
        job.original_path,
        download_name=job.video_filename or job.original_path.name,
        as_attachment=download,
    )


@app.get("/api/jobs/{job_id}/result")
def stream_result_video(
    job_id: str,
    download: bool = Query(False),
) -> FileResponse:
    """Stream or download the converted result video for a completed job."""
    _validate_job_id(job_id)
    job = job_manager.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")
    if job.status != "completed" or not job.result_path.is_file():
        raise HTTPException(status_code=409, detail="Converted result video is not ready yet.")

    stem = Path(job.video_filename or "output").stem
    download_name = f"{stem}_{job.converter}{job.result_path.suffix}"
    return _build_media_response(
        job.result_path,
        download_name=download_name,
        as_attachment=download,
    )


@app.post("/api/extract")
def start_extraction(
    video: UploadFile = File(...),
    mode: str = Form("audio"),
    device: str = Form("auto"),
) -> JSONResponse:
    """Upload a video/media file and extract full 44.1kHz WAV audio or Demucs vocals."""
    try:
        ensure_ffmpeg_available()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    selected_mode = mode.strip().lower()
    if selected_mode not in ALLOWED_EXTRACT_MODES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported extract mode '{mode}'. Choose from {ALLOWED_EXTRACT_MODES}.",
        )

    selected_device = device.strip().lower()
    if selected_device not in ALLOWED_DEVICES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported device '{device}'. Choose from {ALLOWED_DEVICES}.",
        )

    raw_ext = _extract_extension(video.filename)
    try:
        if raw_ext:
            validate_media_extension(
                Path(video.filename or "input.mp4"),
                SUPPORTED_EXTRACT_MEDIA_EXTENSIONS,
                "입력 미디어",
            )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    job_id = uuid.uuid4().hex[:16]
    job_dir = (WEB_JOBS_DIR / f"extract_{job_id}").resolve()
    job_dir.mkdir(parents=True, exist_ok=True)

    input_ext = _sanitize_extension(video.filename, ".mp4")
    input_path = job_dir / f"input{input_ext}"
    result_path = job_dir / f"extracted_{selected_mode}.wav"

    try:
        file_size = _save_upload_file(video, input_path)
    except Exception as exc:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Failed to save uploaded file: {exc}") from exc
    finally:
        video.file.close()

    if file_size == 0:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(
            status_code=400,
            detail="업로드된 미디어 파일이 비어 있습니다 (0 bytes).",
        )

    job = extract_manager.create_job(
        job_id=job_id,
        mode=selected_mode,
        device=selected_device,
        video_filename=video.filename or f"input{input_ext}",
        job_dir=job_dir,
        input_path=input_path,
        result_path=result_path,
    )
    return JSONResponse(status_code=202, content=job.to_dict())


@app.get("/api/extract/{job_id}")
def get_extract_status(job_id: str) -> dict[str, Any]:
    """Return status, stage message, logs, and download/preview URLs for an extraction job."""
    _validate_job_id(job_id)
    snapshot = extract_manager.get_job_snapshot(job_id)
    if snapshot is None:
        raise HTTPException(status_code=404, detail=f"Extract job '{job_id}' not found.")
    return snapshot


@app.get("/api/extract/{job_id}/result")
def stream_extract_result(
    job_id: str,
    download: bool = Query(False),
) -> FileResponse:
    """Stream extracted WAV audio for browser preview or download as attachment."""
    _validate_job_id(job_id)
    job = extract_manager.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Extract job '{job_id}' not found.")
    if job.status != "completed" or not job.result_path.is_file():
        raise HTTPException(status_code=409, detail="Extracted audio file is not ready yet.")

    stem = Path(job.video_filename or "extracted").stem
    suffix_label = "vocals" if job.mode == "vocals" else "audio"
    download_name = f"{stem}_{suffix_label}.wav"
    return _build_media_response(
        job.result_path,
        download_name=download_name,
        as_attachment=download,
        default_media_type="audio/wav",
    )


def main() -> None:
    """Launch ToneKeeper Studio on http://127.0.0.1:8000."""
    import uvicorn

    _configure_server_logging()
    WEB_JOBS_DIR.mkdir(parents=True, exist_ok=True)
    logger.info("Starting ToneKeeper Studio (v%s) at http://127.0.0.1:8000", APP_VERSION)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")


if __name__ == "__main__":
    main()
