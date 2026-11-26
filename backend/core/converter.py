"""Extensible voice conversion abstractions and Chatterbox VC implementation."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import torch

from .device import get_best_device

logger = logging.getLogger(__name__)


class BaseVoiceConverter(ABC):
    """Abstract base class for pluggable voice conversion engines.

    Subclass this interface to integrate additional zero-shot or trained VC models
    such as Seed-VC, RVC, or OpenVoice without modifying the main pipeline.
    """

    def __init__(self, device: str | None = None) -> None:
        self.device: str = get_best_device(device)
        self._model: Any = None

    @property
    def is_loaded(self) -> bool:
        """Return True if the underlying conversion model has been loaded."""
        return self._model is not None

    @abstractmethod
    def load_model(self) -> None:
        """Load model weights onto `self.device`."""

    @abstractmethod
    def convert(
        self,
        source_audio_path: str | Path,
        reference_audio_path: str | Path,
        output_audio_path: str | Path,
    ) -> Path:
        """Convert the speaker timbre of `source_audio_path` to match `reference_audio_path`.

        Args:
            source_audio_path: Path to the extracted source vocal `.wav`.
            reference_audio_path: Path to the target speaker reference `.wav`.
            output_audio_path: Destination path for the converted vocal `.wav`.

        Returns:
            Resolved Path to the saved converted vocal audio file.
        """


class ChatterboxVoiceConverter(BaseVoiceConverter):
    """Zero-shot Voice Conversion powered by Resemble AI's Chatterbox VC (`chatterbox-tts`)."""

    def load_model(self) -> None:
        """Load pretrained `ChatterboxVC` weights onto the detected compute device."""
        if self._model is not None:
            return

        try:
            import perth
            from chatterbox.vc import ChatterboxVC
        except ImportError as exc:
            raise ImportError(
                "The `chatterbox-tts` package is not installed. "
                "Install it with: `pip install chatterbox-tts`"
            ) from exc

        # `resemble-perth` imports `pkg_resources` (removed in setuptools>=82) and silently
        # sets `PerthImplicitWatermarker = None`, causing ChatterboxVC.__init__ to fail.
        if getattr(perth, "PerthImplicitWatermarker", None) is None:
            logger.warning(
                "perth.PerthImplicitWatermarker is unavailable (likely due to missing "
                "`pkg_resources` in newer setuptools); falling back to DummyWatermarker."
            )
            perth.PerthImplicitWatermarker = perth.DummyWatermarker

        logger.info("Loading ChatterboxVC pretrained model on device '%s'...", self.device)

        # On CPU / MPS, checkpoints saved on CUDA may need an explicit map_location fallback
        if self.device != "cuda":
            original_torch_load = torch.load

            def _patched_torch_load(*args: Any, **kwargs: Any) -> Any:
                kwargs.setdefault("map_location", torch.device(self.device))
                return original_torch_load(*args, **kwargs)

            torch.load = _patched_torch_load  # type: ignore[assignment]
            try:
                self._model = ChatterboxVC.from_pretrained(device=self.device)
            finally:
                torch.load = original_torch_load  # type: ignore[assignment]
        else:
            self._model = ChatterboxVC.from_pretrained(device=self.device)

        logger.info("ChatterboxVC model loaded successfully (sample rate: %d Hz).", self._model.sr)

    def convert(
        self,
        source_audio_path: str | Path,
        reference_audio_path: str | Path,
        output_audio_path: str | Path,
    ) -> Path:
        """Run zero-shot voice conversion using ChatterboxVC."""
        src = Path(source_audio_path).resolve()
        ref = Path(reference_audio_path).resolve()
        dst = Path(output_audio_path).resolve()

        if not src.is_file():
            raise FileNotFoundError(f"Source vocal file not found: {src}")
        if not ref.is_file():
            raise FileNotFoundError(f"Reference voice file not found: {ref}")

        if not self.is_loaded:
            self.load_model()

        dst.parent.mkdir(parents=True, exist_ok=True)

        logger.info(
            "Converting voice '%s' using reference tone '%s'...",
            src.name,
            ref.name,
        )

        with torch.inference_mode():
            wav_tensor = self._model.generate(
                audio=str(src),
                target_voice_path=str(ref),
            )

        audio_np = _tensor_to_soundfile_array(wav_tensor)
        sf.write(str(dst), audio_np, samplerate=int(self._model.sr), subtype="PCM_16")

        logger.info(
            "Voice conversion complete: saved '%s' (sr=%dHz, samples=%d)",
            dst,
            int(self._model.sr),
            audio_np.shape[0],
        )
        return dst


def _tensor_to_soundfile_array(wav: torch.Tensor | np.ndarray) -> np.ndarray:
    """Convert a PyTorch tensor `(channels, samples)` or `(samples,)` into a soundfile array."""
    if isinstance(wav, torch.Tensor):
        array = wav.detach().cpu().float().numpy()
    else:
        array = np.asarray(wav, dtype=np.float32)

    array = np.squeeze(array)
    if array.ndim == 2:
        # Chatterbox / torchaudio outputs (channels, samples); soundfile expects (samples, channels)
        if array.shape[0] < array.shape[1]:
            array = array.T
    elif array.ndim != 1:
        raise ValueError(f"Unexpected audio tensor shape from converter: {array.shape}")

    return np.clip(array, -1.0, 1.0)


CONVERTER_REGISTRY: dict[str, type[BaseVoiceConverter]] = {
    "chatterbox": ChatterboxVoiceConverter,
}


def create_converter(engine: str = "chatterbox", device: str | None = None) -> BaseVoiceConverter:
    """Instantiate a voice converter backend by name.

    Args:
        engine: Registered converter key (default: "chatterbox").
        device: Optional compute device override ("cuda", "mps", "cpu", or "auto").

    Returns:
        An initialized `BaseVoiceConverter` instance.
    """
    key = engine.lower()
    converter_cls = CONVERTER_REGISTRY.get(key)
    if converter_cls is None:
        supported = ", ".join(sorted(CONVERTER_REGISTRY))
        raise ValueError(
            f"Unknown voice converter engine '{engine}'. Supported engines: {supported}"
        )
    return converter_cls(device=device)
