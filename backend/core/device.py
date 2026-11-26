"""PyTorch compute device auto-detection utilities."""

from __future__ import annotations

import logging

import torch

logger = logging.getLogger(__name__)

VALID_DEVICES = ("cuda", "mps", "cpu")


def get_best_device(preferred: str | None = None) -> str:
    """Select the best available PyTorch device in priority order: cuda -> mps -> cpu.

    Args:
        preferred: Optional explicit device override ("cuda", "mps", "cpu", or "auto").

    Returns:
        Selected device identifier string ("cuda", "mps", or "cpu").
    """
    if preferred and preferred.lower() != "auto":
        requested = preferred.lower()
        if requested not in VALID_DEVICES:
            raise ValueError(
                f"Unsupported device '{preferred}'. Choose from {VALID_DEVICES} or 'auto'."
            )
        if requested == "cuda" and not torch.cuda.is_available():
            logger.warning("CUDA was requested but is unavailable; falling back to auto-detection.")
        elif requested == "mps" and not _is_mps_available():
            logger.warning("MPS was requested but is unavailable; falling back to auto-detection.")
        else:
            logger.info("Using explicitly requested device: %s", requested)
            return requested

    if torch.cuda.is_available():
        device_name = torch.cuda.get_device_name(0)
        logger.info("Auto-detected compute device: cuda (%s)", device_name)
        return "cuda"

    if _is_mps_available():
        logger.info("Auto-detected compute device: mps (Apple Silicon)")
        return "mps"

    logger.info("Auto-detected compute device: cpu")
    return "cpu"


def _is_mps_available() -> bool:
    """Return True if PyTorch Apple Metal Performance Shaders (MPS) is available."""
    mps_backend = getattr(torch.backends, "mps", None)
    return bool(mps_backend is not None and mps_backend.is_available())
