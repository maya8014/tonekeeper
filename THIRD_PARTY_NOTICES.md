# Third-Party Notices

**ToneKeeper Studio** (`Copyright (C) 2026 Jihui Lee (Divano Institute)`) is licensed under the **GNU General Public License v3.0 (GPL-3.0)**.  
This project includes vendored open-source inference code and depends on third-party open-source libraries. Each component remains subject to its respective license and copyright notice.

> **Important:** This document covers **software source code and library licenses** only.  
> For licenses and commercial-use considerations governing **pretrained AI model weights**, see [MODEL_LICENSES.md](MODEL_LICENSES.md).

---

## 1. Summary of Direct Dependencies & Vendored Components

| Component | Source / Project URL | Integration | License | Copyright Notice |
| --- | --- | --- | --- | --- |
| **Seed-VC** (`Plachtaa/seed-vc`) | https://github.com/Plachtaa/seed-vc | Vendored (`backend/third_party/seed_vc/`) | **GPL-3.0** | Copyright (C) Plachtaa / Seed-VC Contributors |
| ↳ **BigVGAN** (`NVIDIA/BigVGAN`) | https://github.com/NVIDIA/BigVGAN | Vendored inside `seed_vc/modules/bigvgan/` | **MIT** | Copyright (c) 2024 NVIDIA CORPORATION (adapted from `jik876/hifi-gan`, MIT) |
| ↳ **CAM++** (`3D-Speaker`) | https://github.com/alibaba-damo-academy/3D-Speaker | Vendored inside `seed_vc/modules/campplus/` | **Apache-2.0** | Copyright 3D-Speaker (Alibaba DAMO Academy) |
| ↳ **DiT / EnCodec modules** | https://github.com/facebookresearch/audiocraft | Vendored inside `seed_vc/modules/` | **MIT** | Copyright (c) Meta Platforms, Inc. and affiliates |
| **Demucs** (`demucs`) | https://github.com/adefossez/demucs | Python package (`requirements.txt`) | **MIT** *(code only)* | Copyright (c) Meta Platforms, Inc. and affiliates |
| **Chatterbox VC** (`chatterbox-tts`) | https://github.com/resemble-ai/chatterbox | Python package (`requirements.txt`) | **MIT** | Copyright (c) 2025 Resemble AI |
| **FastAPI** (`fastapi`) | https://github.com/fastapi/fastapi | Python package (`requirements.txt`) | **MIT** | Copyright (c) 2018 Sebastián Ramírez |
| **Uvicorn** (`uvicorn`) | https://github.com/encode/uvicorn | Python package (`requirements.txt`) | **BSD-3-Clause** | Copyright (c) 2017-present Encode OSS Ltd. |
| **python-multipart** | https://github.com/Kludex/python-multipart | Python package (`requirements.txt`) | **Apache-2.0** | Copyright (c) Andrew Dunham / Kludex contributors |
| **PyTorch** (`torch`) | https://github.com/pytorch/pytorch | Python package (`requirements.txt`) | **BSD-3-Clause** | Copyright (c) Meta Platforms, Inc. and affiliates / PyTorch Contributors |
| **torchaudio** | https://github.com/pytorch/audio | Python package (`requirements.txt`) | **BSD-2-Clause** | Copyright (c) 2017 Facebook Inc. (Soumith Chintala) |
| **SoundFile** (`soundfile`) | https://github.com/bastibe/python-soundfile | Python package (`requirements.txt`) | **BSD-3-Clause** (`libsndfile`: **LGPL-2.1**) | Copyright (c) 2013 Bastian Bechtold; libsndfile © Erik de Castro Lopo |
| **pyloudnorm** | https://github.com/csteinmetz1/pyloudnorm | Python package (`requirements.txt`) | **MIT** | Copyright (c) 2018 Christian Steinmetz |
| **NumPy** (`numpy`) | https://github.com/numpy/numpy | Python package (`requirements.txt`) | **BSD-3-Clause** | Copyright (c) 2005-2023 NumPy Developers |
| **SciPy** (`scipy`) | https://github.com/scipy/scipy | Python package (`requirements.txt`) | **BSD-3-Clause** | Copyright (c) 2001-2002 Enthought, Inc.; 2003-2024 SciPy Developers |
| **huggingface-hub** | https://github.com/huggingface/huggingface_hub | Python package (`requirements.txt`) | **Apache-2.0** | Copyright Hugging Face, Inc. |
| **Transformers** (`transformers`) | https://github.com/huggingface/transformers | Python package (`requirements.txt`) | **Apache-2.0** | Copyright 2018- The Hugging Face team |
| **librosa** | https://github.com/librosa/librosa | Python package (`requirements.txt`) | **ISC** | Copyright (c) 2013-2023 librosa development team |
| **einops** | https://github.com/arogozhnikov/einops | Python package (`requirements.txt`) | **MIT** | Copyright (c) 2018 Alex Rogozhnikov |
| **munch** | https://github.com/Infinidat/munch | Python package (`requirements.txt`) | **MIT** | Copyright (c) 2010 David Schoonover |
| **PyYAML** | https://github.com/yaml/pyyaml | Python package (`requirements.txt`) | **MIT** | Copyright (c) 2017-2021 Ingy döt Net; Copyright (c) 2006-2016 Kirill Simonov |

---

## 2. Vendored Code Details (`backend/third_party/seed_vc/`)

ToneKeeper Studio vendors a minimal inference-only subset of **Seed-VC** under `backend/third_party/seed_vc/` so that Seed-VC inference can run directly inside the ToneKeeper pipeline without requiring a separate repository clone.

- **Original Project:** Seed-VC (`Plachtaa/seed-vc`) — https://github.com/Plachtaa/seed-vc
- **Original License:** GNU General Public License v3.0 (GPL-3.0)
- **Bundled License Copy:** [`backend/third_party/seed_vc/LICENSE`](backend/third_party/seed_vc/LICENSE)
- **Included Upstream Submodules inside `backend/third_party/seed_vc/modules/`:**
  - `modules/bigvgan/`: `Copyright (c) 2024 NVIDIA CORPORATION.` — MIT License (adapted from `jik876/hifi-gan`, MIT License).
  - `modules/campplus/`: `Copyright 3D-Speaker (https://github.com/alibaba-damo-academy/3D-Speaker).` — Apache License 2.0.
  - `modules/diffusion_transformer.py`, `modules/encodec.py`: `Copyright (c) Meta Platforms, Inc. and affiliates.` — MIT License.

Because ToneKeeper Studio incorporates GPL-3.0 code from `Plachtaa/seed-vc`, ToneKeeper Studio itself is distributed under **GPL-3.0** (`LICENSE`).

---

## 3. Notable Transitive Copyleft / Weak-Copyleft Runtime Dependencies

During environment auditing of `backend/requirements.txt`, the following transitive runtime packages carry copyleft or weak-copyleft licenses (all compatible with GPL-3.0):

| Package | Pulled In By | License | Project URL |
| --- | --- | --- | --- |
| **pykakasi** | `chatterbox-tts` | **GPL-3.0-or-later** | https://codeberg.org/miurahr/pykakasi |
| **lameenc** | `demucs` | **LGPL-3.0-or-later** | https://github.com/chrisstaite/lameenc |
| **soxr** | `librosa` | **LGPL-2.1-or-later** | https://github.com/dofuuz/python-soxr |
| **libsndfile** (bundled in `soundfile` wheels) | `soundfile` | **LGPL-2.1** | https://github.com/libsndfile/libsndfile |
| **certifi / orjson / tqdm** | `requests` / `fastapi` / `transformers` | **MPL-2.0** (or dual MIT/Apache-2.0) | https://pypi.org/ |

Other transitive packages in the Python environment use permissive licenses (MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, ISC, PSF-2.0).

---

## 4. FFmpeg License Notice (External Subprocess)

**ToneKeeper Studio does NOT bundle, statically link, dynamically link, or redistribute FFmpeg binaries or libraries.**

- ToneKeeper Studio invokes the user's pre-installed system `ffmpeg` executable strictly as an **external OS process** via Python's `subprocess.run()` (see `backend/core/media.py`).
- Users install FFmpeg independently on their own system (e.g., via `winget`, Homebrew, `apt`, or official FFmpeg builds).
- **License notice for users:** FFmpeg is licensed under **LGPL-2.1+** by default, **GPL-2.0+ / GPL-3.0** when compiled with `--enable-gpl` (e.g., `libx264`, `libx265`), or **non-redistributable** when compiled with `--enable-nonfree` (e.g., `libfdk_aac`). The license terms applicable to your FFmpeg binary depend on the specific build you install and how you use or distribute media workflows.
- Please review the official FFmpeg Legal & License documentation: https://ffmpeg.org/legal.html

---

## 5. Notice Preservation

All license notices and copyright headers in vendored files are preserved intact. If you distribute or create derivative works of ToneKeeper Studio, you must comply with the **GPL-3.0** license (`LICENSE`) and retain all applicable third-party notices listed above.
