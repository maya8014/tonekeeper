[English](README.md) | [한국어](README.ko.md)

# ToneKeeper

A 100% free, local open-source **AI Video Voice Tone Consistency Pipeline & Studio**.  
ToneKeeper preserves your video's original background audio (BGM, sound effects, ambience) while converting the human voice tone to match a target reference speaker (`.wav`), then losslessly muxes the new audio back into the original video stream.

---

## Pipeline Overview

```text
[Source Video (.mp4)]
        │
        ▼  1. media.py (FFmpeg)
  Extract 44.1kHz WAV Audio
        │
        ▼  2. separator.py (Demucs htdemucs)
  ┌─────┴──────────────────┐
  ▼                        ▼
vocals.wav           no_vocals.wav (background preserved)
  │                        │
  ▼  3. converter.py       │
Seed-VC / Chatterbox VC    │
  (+ reference.wav)        │
  │                        │
  ▼                        │
converted_vocals.wav       │
  │                        │
  └─────┬──────────────────┘
        ▼  4. mixer.py (soundfile + pyloudnorm)
  Match original vocals.wav LUFS + mix with background
        │
        ▼  4. media.py (FFmpeg `-c:v copy`)
[Final Output Video (.mp4 / .mkv)]
```

---

## Project Structure

```text
tonekeeper/
├── backend/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── device.py       # Automatic PyTorch device detection (cuda -> mps -> cpu)
│   │   ├── media.py        # FFmpeg 44.1kHz audio extraction & lossless video muxing
│   │   ├── separator.py    # Demucs (htdemucs) vocal / background stem separation
│   │   ├── converter.py    # BaseVoiceConverter + Seed-VC & Chatterbox VC adapters
│   │   └── mixer.py        # soundfile + pyloudnorm LUFS loudness normalization & mixing
│   ├── third_party/
│   │   └── seed_vc/        # Minimal vendored Plachtaa/seed-vc inference modules (DiT, CAM++, BigVGAN)
│   ├── pipeline.py         # CLI entrypoint (--video, --ref, --output, --converter, etc.)
│   ├── server.py           # ToneKeeper Studio local web server (FastAPI + Uvicorn)
│   └── requirements.txt    # Python dependencies
├── frontend/
│   ├── index.html          # ToneKeeper Studio dark-mode web UI (KO / EN)
│   ├── style.css           # Studio styles
│   └── app.js              # Drag-and-drop upload, live polling, i18n, Before/After player
├── workspace/
│   ├── input/              # Input AI video clips
│   ├── reference/          # Target speaker reference audio (.wav)
│   ├── output/             # Converted output videos
│   └── web_jobs/           # Web UI job storage (.gitignore)
├── .gitignore
├── README.md               # English documentation
└── README.ko.md            # Korean documentation
```

---

## Prerequisites

1. **Python 3.10+** (Python 3.10 or 3.11 recommended)
2. **FFmpeg** installed and available on your system `PATH`
   - **Windows**: `winget install Gyan.FFmpeg` (restart your terminal afterward)
   - **macOS**: `brew install ffmpeg`
   - **Ubuntu / Debian**: `sudo apt update && sudo apt install -y ffmpeg`
   - Verify installation: `ffmpeg -version`

---

## Installation

Run all commands from the project root (`tonekeeper/`).

### 1. Create & Activate a Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

### 2. Install PyTorch

- **NVIDIA GPU (CUDA 12.4 example):**
  ```bash
  pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124
  ```
- **Apple Silicon (macOS MPS) or CPU-only:**
  ```bash
  pip install torch torchaudio
  ```

### 3. Install ToneKeeper Dependencies

```bash
pip install -r backend/requirements.txt
```

> **Notes:**
> - On first run, pretrained weights for Demucs (`htdemucs`), Chatterbox VC, or Seed-VC (`Plachta/Seed-VC`, `openai/whisper-small`, `funasr/campplus`, `nvidia/bigvgan_v2_22khz_80band_256x`) are downloaded automatically to your standard local Hugging Face / PyTorch cache.
> - Both `backend/pipeline.py` and `backend/server.py` automatically configure `NUMBA_CACHE_DIR` to `<temp>/numba_cache`, so Windows PowerShell users can run them directly without setting extra environment variables.

---

## Usage — Web UI (ToneKeeper Studio)

Run the lightweight local web studio using Python only (no Node.js required):

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe backend/server.py
```

**macOS / Linux:**
```bash
python backend/server.py
```

Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser:
- Switch between **Korean (`KO`)** and **English (`EN`)** anytime in the top header (persisted in `localStorage`).
- Drag & drop your source video and reference voice audio with instant preview/playback.
- Select **Seed-VC** (default, high-quality DiT diffusion) or **Chatterbox VC**, adjust **Diffusion Steps (`10–30`)**, and choose compute device (`auto` / `cuda` / `mps` / `cpu`).
- Monitor real-time stage progress and live logs, then compare **Before / After** videos side-by-side (with synchronized playback & audio focus toggle) or via A/B tabs, and download the result.

---

## Usage — CLI

1. Place your source video in `workspace/input/` (e.g., `workspace/input/scene01.mp4`).
2. Place a clean 5–15 second reference voice clip in `workspace/reference/` (e.g., `workspace/reference/target_voice.wav`).
3. Run the CLI pipeline:

### Seed-VC (High Quality, `--converter seedvc`)

- **High Quality (default 25 steps, 25–30 recommended):**
  ```powershell
  .\.venv\Scripts\python.exe backend/pipeline.py --video workspace/input/scene01.mp4 --ref workspace/reference/target_voice.wav --output workspace/output/scene01_seedvc.mp4 --converter seedvc --diffusion-steps 25
  ```
- **Fast CPU Test (10–15 steps recommended):**
  ```powershell
  .\.venv\Scripts\python.exe backend/pipeline.py --video workspace/input/scene01.mp4 --ref workspace/reference/target_voice.wav --output workspace/output/scene01_seedvc_fast.mp4 --converter seedvc --device cpu --diffusion-steps 12
  ```

### Chatterbox VC (Default CLI Engine)

```bash
python backend/pipeline.py \
  --video workspace/input/scene01.mp4 \
  --ref workspace/reference/target_voice.wav \
  --output workspace/output/scene01_chatterbox.mp4
```

### CLI Options

| Option | Default | Description |
| --- | --- | --- |
| `--video` | (required) | Path to the input video file |
| `--ref` | (required) | Path to the target speaker reference `.wav` file |
| `--output` | (required) | Output path for the final muxed video (`.mp4`, `.mkv`, `.mov`, etc.) |
| `--device` | `auto` | Compute device (`auto`, `cuda`, `mps`, `cpu`). `auto` selects `cuda -> mps -> cpu` |
| `--converter` | `chatterbox` | Voice conversion engine (`chatterbox` or `seedvc`) |
| `--diffusion-steps` | `25` | Diffusion steps for `seedvc` (`10–15` for fast CPU testing, `25–30` for high quality) |
| `--demucs-model` | `htdemucs` | Demucs pretrained model for vocal separation |
| `--vocal-gain-db` | `0.0` | Optional vocal gain trim (dB) applied after LUFS normalization |
| `--work-dir` | temp dir | Optional directory to keep intermediate WAV stems |
| `--keep-temp` | `False` | Preserve auto-generated temporary intermediate files for debugging |
| `--verbose` | `False` | Enable debug-level logging |

---

## Extending with Custom VC Engines

Subclass `BaseVoiceConverter` in `backend/core/converter.py`, implement `load_model()` and `convert()`, and register your adapter in `CONVERTER_REGISTRY` to use it immediately via `--converter <name>`:

```python
from backend.core.converter import BaseVoiceConverter, CONVERTER_REGISTRY

class CustomVoiceConverter(BaseVoiceConverter):
    def load_model(self) -> None:
        ...

    def convert(self, source_audio_path, reference_audio_path, output_audio_path):
        ...

CONVERTER_REGISTRY["custom"] = CustomVoiceConverter
```
