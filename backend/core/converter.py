"""Extensible voice conversion abstractions with Chatterbox VC and Seed-VC backends."""

from __future__ import annotations

import contextlib
import logging
import os
import tempfile
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import torch

from .device import get_best_device

logger = logging.getLogger(__name__)


def _ensure_numba_cache_dir() -> None:
    """Ensure NUMBA_CACHE_DIR points to a writable directory before importing librosa/numba."""
    cache_dir = Path(
        os.environ.setdefault(
            "NUMBA_CACHE_DIR",
            str(Path(tempfile.gettempdir()) / "numba_cache"),
        )
    )
    cache_dir.mkdir(parents=True, exist_ok=True)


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

        _ensure_numba_cache_dir()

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


class SeedVCVoiceConverter(BaseVoiceConverter):
    """Zero-shot Voice Conversion powered by Plachtaa/seed-vc (DiT + Whisper + BigVGAN).

    Uses the minimal vendored Seed-VC inference modules under `backend/third_party/seed_vc`
    and automatically downloads pretrained weights into the standard Hugging Face cache.
    """

    DEFAULT_HF_REPO = "Plachta/Seed-VC"
    DEFAULT_DIT_CHECKPOINT = "DiT_seed_v2_uvit_whisper_small_wavenet_bigvgan_pruned.pth"
    DEFAULT_DIT_CONFIG = "config_dit_mel_seed_uvit_whisper_small_wavenet.yml"
    DEFAULT_CAMPPLUS_REPO = "funasr/campplus"
    DEFAULT_CAMPPLUS_FILE = "campplus_cn_common.bin"
    OVERLAP_FRAME_LEN = 16
    MAX_REF_DURATION_SEC = 25

    def __init__(
        self,
        device: str | None = None,
        diffusion_steps: int = 25,
        length_adjust: float = 1.0,
        inference_cfg_rate: float = 0.7,
        fp16: bool | None = None,
    ) -> None:
        super().__init__(device=device)
        if diffusion_steps < 1:
            raise ValueError(f"diffusion_steps must be >= 1, got {diffusion_steps}")
        self.diffusion_steps = int(diffusion_steps)
        self.length_adjust = float(length_adjust)
        self.inference_cfg_rate = float(inference_cfg_rate)
        # Default to fp16 only on CUDA; CPU and MPS run more reliably in fp32
        self.fp16 = (self.device == "cuda") if fp16 is None else bool(fp16)

        self._sr: int = 22050
        self._hop_length: int = 256
        self._semantic_fn: Any = None
        self._vocoder: Any = None
        self._campplus: Any = None
        self._to_mel: Any = None

    def load_model(self) -> None:
        """Load Seed-VC DiT, Whisper encoder, CAM++ speaker encoder, and BigVGAN vocoder."""
        if self._model is not None:
            return

        _ensure_numba_cache_dir()

        try:
            import yaml
            from huggingface_hub import hf_hub_download
            from transformers import AutoFeatureExtractor, WhisperModel

            from backend.third_party.seed_vc.modules.audio import mel_spectrogram
            from backend.third_party.seed_vc.modules.bigvgan import bigvgan
            from backend.third_party.seed_vc.modules.campplus.DTDNN import CAMPPlus
            from backend.third_party.seed_vc.modules.commons import (
                build_model,
                load_checkpoint,
                recursive_munch,
            )
        except ImportError as exc:
            raise ImportError(
                "Missing dependency required for Seed-VC inference. "
                "Install minimal Seed-VC dependencies with: `pip install munch PyYAML`"
            ) from exc

        torch_device = torch.device(self.device)
        logger.info(
            "Loading Seed-VC pretrained models on device '%s' (fp16=%s, diffusion_steps=%d)...",
            self.device,
            self.fp16,
            self.diffusion_steps,
        )

        # Prefer bundled preset config; fall back to Hugging Face if missing
        bundled_config = (
            Path(__file__).resolve().parent.parent
            / "third_party"
            / "seed_vc"
            / "configs"
            / "presets"
            / self.DEFAULT_DIT_CONFIG
        )
        if bundled_config.is_file():
            dit_config_path = str(bundled_config)
        else:
            dit_config_path = hf_hub_download(
                repo_id=self.DEFAULT_HF_REPO,
                filename=self.DEFAULT_DIT_CONFIG,
            )

        dit_checkpoint_path = hf_hub_download(
            repo_id=self.DEFAULT_HF_REPO,
            filename=self.DEFAULT_DIT_CHECKPOINT,
        )

        with open(dit_config_path, "r", encoding="utf-8") as cfg_file:
            config = yaml.safe_load(cfg_file)

        model_params = recursive_munch(config["model_params"])
        model_params.dit_type = "DiT"
        self._hop_length = int(config["preprocess_params"]["spect_params"]["hop_length"])
        self._sr = int(config["preprocess_params"]["sr"])

        # 1. DiT + Length Regulator
        model = build_model(model_params, stage="DiT")
        model, _, _, _ = load_checkpoint(
            model,
            None,
            dit_checkpoint_path,
            load_only_params=True,
            ignore_modules=[],
            is_distributed=False,
        )
        for key in model:
            model[key].eval()
            model[key].to(torch_device)
        model.cfm.estimator.setup_caches(max_batch_size=1, max_seq_length=8192)

        # 2. CAM++ Speaker Style Encoder
        campplus_ckpt_path = hf_hub_download(
            repo_id=self.DEFAULT_CAMPPLUS_REPO,
            filename=self.DEFAULT_CAMPPLUS_FILE,
        )
        campplus_model = CAMPPlus(feat_dim=80, embedding_size=192)
        campplus_model.load_state_dict(torch.load(campplus_ckpt_path, map_location="cpu"))
        campplus_model.eval()
        campplus_model.to(torch_device)

        # 3. BigVGAN Vocoder
        bigvgan_name = model_params.vocoder.name
        bigvgan_model = bigvgan.BigVGAN.from_pretrained(bigvgan_name, use_cuda_kernel=False)
        bigvgan_model.remove_weight_norm()
        bigvgan_model = bigvgan_model.eval().to(torch_device)

        # 4. Whisper Semantic Encoder
        whisper_name = model_params.speech_tokenizer.name
        whisper_dtype = torch.float16 if self.fp16 else torch.float32
        whisper_model = WhisperModel.from_pretrained(whisper_name)
        del whisper_model.decoder
        whisper_model = whisper_model.to(device=torch_device, dtype=whisper_dtype).eval()
        whisper_feature_extractor = AutoFeatureExtractor.from_pretrained(whisper_name)

        def _semantic_fn(waves_16k: torch.Tensor) -> torch.Tensor:
            ori_inputs = whisper_feature_extractor(
                [waves_16k.squeeze(0).cpu().numpy()],
                return_tensors="pt",
                return_attention_mask=True,
                sampling_rate=16000,
            )
            ori_input_features = whisper_model._mask_input_features(
                ori_inputs.input_features,
                attention_mask=ori_inputs.attention_mask,
            ).to(device=torch_device, dtype=whisper_model.encoder.dtype)
            with torch.inference_mode():
                ori_outputs = whisper_model.encoder(
                    ori_input_features,
                    head_mask=None,
                    output_attentions=False,
                    output_hidden_states=False,
                    return_dict=True,
                )
            s_feat = ori_outputs.last_hidden_state.to(torch.float32)
            return s_feat[:, : waves_16k.size(-1) // 320 + 1]

        # 5. Mel spectrogram transform
        spect_params = config["preprocess_params"]["spect_params"]
        raw_fmax = spect_params.get("fmax", "None")
        mel_fn_args = {
            "n_fft": int(spect_params["n_fft"]),
            "win_size": int(spect_params["win_length"]),
            "hop_size": self._hop_length,
            "num_mels": int(spect_params["n_mels"]),
            "sampling_rate": self._sr,
            "fmin": spect_params.get("fmin", 0),
            "fmax": None if raw_fmax in (None, "None") else 8000,
            "center": False,
        }

        self._model = model
        self._campplus = campplus_model
        self._vocoder = bigvgan_model
        self._semantic_fn = _semantic_fn
        self._to_mel = lambda x: mel_spectrogram(x, **mel_fn_args)

        logger.info("Seed-VC models loaded successfully (sample rate: %d Hz).", self._sr)

    def _extract_semantic_features(self, waves_16k: torch.Tensor) -> torch.Tensor:
        """Extract Whisper semantic features, chunking with 5s overlap when audio exceeds 30s."""
        max_chunk_samples = 16000 * 30
        if waves_16k.size(-1) <= max_chunk_samples:
            return self._semantic_fn(waves_16k)

        overlapping_time = 5
        overlap_samples = 16000 * overlapping_time
        features_list: list[torch.Tensor] = []
        buffer: torch.Tensor | None = None
        traversed = 0

        while traversed < waves_16k.size(-1):
            if buffer is None:
                chunk = waves_16k[:, traversed : traversed + max_chunk_samples]
            else:
                step_samples = 16000 * (30 - overlapping_time)
                chunk = torch.cat(
                    [buffer, waves_16k[:, traversed : traversed + step_samples]],
                    dim=-1,
                )
            s_chunk = self._semantic_fn(chunk)
            if traversed == 0:
                features_list.append(s_chunk)
                traversed += max_chunk_samples
            else:
                features_list.append(s_chunk[:, 50 * overlapping_time :])
                traversed += chunk.size(-1) - overlap_samples
            buffer = chunk[:, -overlap_samples:]

        return torch.cat(features_list, dim=1)

    @staticmethod
    def _crossfade(chunk1: np.ndarray, chunk2: np.ndarray, overlap: int) -> np.ndarray:
        """Cosine-squared crossfade between adjacent waveform chunks."""
        actual_overlap = min(overlap, len(chunk1), len(chunk2))
        if actual_overlap <= 0:
            return chunk2
        fade_out = np.cos(np.linspace(0, np.pi / 2, actual_overlap)) ** 2
        fade_in = np.cos(np.linspace(np.pi / 2, 0, actual_overlap)) ** 2
        out = chunk2.copy()
        out[:actual_overlap] = (
            out[:actual_overlap] * fade_in + chunk1[-actual_overlap:] * fade_out
        )
        return out

    def convert(
        self,
        source_audio_path: str | Path,
        reference_audio_path: str | Path,
        output_audio_path: str | Path,
    ) -> Path:
        """Run zero-shot voice conversion using Seed-VC."""
        src = Path(source_audio_path).resolve()
        ref = Path(reference_audio_path).resolve()
        dst = Path(output_audio_path).resolve()

        if not src.is_file():
            raise FileNotFoundError(f"Source vocal file not found: {src}")
        if not ref.is_file():
            raise FileNotFoundError(f"Reference voice file not found: {ref}")

        if not self.is_loaded:
            self.load_model()

        import librosa
        import torchaudio

        dst.parent.mkdir(parents=True, exist_ok=True)
        torch_device = torch.device(self.device)

        logger.info(
            "Converting voice '%s' with Seed-VC (ref='%s', diffusion_steps=%d)...",
            src.name,
            ref.name,
            self.diffusion_steps,
        )

        source_np = np.clip(librosa.load(str(src), sr=self._sr)[0], -1.0, 1.0)
        ref_np = np.clip(librosa.load(str(ref), sr=self._sr)[0], -1.0, 1.0)
        ref_np = ref_np[: self._sr * self.MAX_REF_DURATION_SEC]

        source_audio = torch.from_numpy(source_np).unsqueeze(0).float().to(torch_device)
        ref_audio = torch.from_numpy(ref_np).unsqueeze(0).float().to(torch_device)

        max_context_window = self._sr // self._hop_length * 30
        overlap_wave_len = self.OVERLAP_FRAME_LEN * self._hop_length

        autocast_ctx = (
            torch.autocast(device_type=torch_device.type, dtype=torch.float16)
            if self.fp16
            else contextlib.nullcontext()
        )

        with torch.inference_mode():
            source_waves_16k = torchaudio.functional.resample(source_audio, self._sr, 16000)
            ref_waves_16k = torchaudio.functional.resample(ref_audio, self._sr, 16000)

            s_alt = self._extract_semantic_features(source_waves_16k)
            s_ori = self._semantic_fn(ref_waves_16k)

            mel = self._to_mel(source_audio)
            mel2 = self._to_mel(ref_audio)

            target_lengths = torch.LongTensor([int(mel.size(2) * self.length_adjust)]).to(
                torch_device
            )
            target2_lengths = torch.LongTensor([mel2.size(2)]).to(torch_device)

            feat2 = torchaudio.compliance.kaldi.fbank(
                ref_waves_16k,
                num_mel_bins=80,
                dither=0,
                sample_frequency=16000,
            )
            feat2 = feat2 - feat2.mean(dim=0, keepdim=True)
            style2 = self._campplus(feat2.unsqueeze(0))

            cond, _, _, _, _ = self._model.length_regulator(
                s_alt, ylens=target_lengths, n_quantizers=3, f0=None
            )
            prompt_condition, _, _, _, _ = self._model.length_regulator(
                s_ori, ylens=target2_lengths, n_quantizers=3, f0=None
            )

            max_source_window = max(1, max_context_window - mel2.size(2))
            processed_frames = 0
            generated_wave_chunks: list[np.ndarray] = []
            previous_chunk: torch.Tensor | None = None

            while processed_frames < cond.size(1):
                chunk_cond = cond[:, processed_frames : processed_frames + max_source_window]
                is_last_chunk = processed_frames + max_source_window >= cond.size(1)
                cat_condition = torch.cat([prompt_condition, chunk_cond], dim=1)

                with autocast_ctx:
                    vc_target = self._model.cfm.inference(
                        cat_condition,
                        torch.LongTensor([cat_condition.size(1)]).to(torch_device),
                        mel2,
                        style2,
                        None,
                        self.diffusion_steps,
                        inference_cfg_rate=self.inference_cfg_rate,
                    )
                    vc_target = vc_target[:, :, mel2.size(-1) :]

                vc_wave = self._vocoder(vc_target.float()).reshape(1, -1)

                if processed_frames == 0:
                    if is_last_chunk:
                        generated_wave_chunks.append(vc_wave[0].cpu().numpy())
                        break
                    generated_wave_chunks.append(vc_wave[0, :-overlap_wave_len].cpu().numpy())
                    previous_chunk = vc_wave[0, -overlap_wave_len:]
                    processed_frames += max(1, vc_target.size(2) - self.OVERLAP_FRAME_LEN)
                elif is_last_chunk:
                    assert previous_chunk is not None
                    output_wave = self._crossfade(
                        previous_chunk.cpu().numpy(),
                        vc_wave[0].cpu().numpy(),
                        overlap_wave_len,
                    )
                    generated_wave_chunks.append(output_wave)
                    break
                else:
                    assert previous_chunk is not None
                    output_wave = self._crossfade(
                        previous_chunk.cpu().numpy(),
                        vc_wave[0, :-overlap_wave_len].cpu().numpy(),
                        overlap_wave_len,
                    )
                    generated_wave_chunks.append(output_wave)
                    previous_chunk = vc_wave[0, -overlap_wave_len:]
                    processed_frames += max(1, vc_target.size(2) - self.OVERLAP_FRAME_LEN)

        full_wave = np.concatenate(generated_wave_chunks, axis=0)
        audio_np = _tensor_to_soundfile_array(full_wave)
        sf.write(str(dst), audio_np, samplerate=self._sr, subtype="PCM_16")

        logger.info(
            "Seed-VC conversion complete: saved '%s' (sr=%dHz, samples=%d)",
            dst,
            self._sr,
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
    "seedvc": SeedVCVoiceConverter,
}


def create_converter(
    engine: str = "chatterbox",
    device: str | None = None,
    **kwargs: Any,
) -> BaseVoiceConverter:
    """Instantiate a voice converter backend by name.

    Args:
        engine: Registered converter key ("chatterbox" or "seedvc").
        device: Optional compute device override ("cuda", "mps", "cpu", or "auto").
        **kwargs: Additional engine-specific keyword arguments (e.g., `diffusion_steps` for Seed-VC).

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
    return converter_cls(device=device, **kwargs)
