# AI Model Weights & Licenses Notice

> **CORE PRINCIPLE: Source Code License ≠ AI Model Weights License**  
> **핵심 원칙: 소스코드 라이선스 ≠ AI 모델 가중치 라이선스**

ToneKeeper Studio's source code is released under the **GNU General Public License v3.0 (GPL-3.0)** ([`LICENSE`](LICENSE)). However, **AI model weights downloaded at runtime are governed by their own independent licenses, model cards, and training-data terms**, which may differ from the code license of either ToneKeeper Studio or the upstream model repository.

### No Model Weights Redistributed

- **ToneKeeper Studio does NOT host, bundle, or redistribute any pretrained AI model weights** in this GitHub repository.
- When you run ToneKeeper Studio locally, required model checkpoints are downloaded directly to your local cache (e.g., Hugging Face Hub cache or PyTorch Hub cache) from their official upstream repositories.
- You are solely responsible for reviewing and complying with each model's official license terms before using it — especially for **commercial production, SaaS deployment, or redistribution**.

---

## Pretrained Model Weights Overview

| Model / Checkpoint | Role in ToneKeeper | Official Source | Code License | Weights License | Commercial Use & Precautions |
| --- | --- | --- | --- | --- | --- |
| **Seed-VC** (`Plachta/Seed-VC`) | Default zero-shot voice conversion (`--converter seedvc`) | [Hugging Face](https://huggingface.co/Plachta/Seed-VC) · [GitHub](https://github.com/Plachtaa/seed-vc) | **GPL-3.0** | **GPL-3.0** *(per HF repo metadata)* | Code is GPL-3.0 copyleft. Seed-VC also relies on the sub-models listed below; verify upstream weight & dataset terms before commercial deployment (**사용 전 공식 라이선스 확인 필요**). |
| **Whisper Small** (`openai/whisper-small`) | Seed-VC semantic speech encoder | [Hugging Face](https://huggingface.co/openai/whisper-small) · [GitHub](https://github.com/openai/whisper) | **MIT** | **Apache-2.0** *(per HF model card)* | Permissive license; review the official Hugging Face model card before commercial use. |
| **BigVGAN v2** (`nvidia/bigvgan_v2_22khz_80band_256x`) | Seed-VC neural vocoder (22kHz) | [Hugging Face](https://huggingface.co/nvidia/bigvgan_v2_22khz_80band_256x) · [GitHub](https://github.com/NVIDIA/BigVGAN) | **MIT** | **MIT** *(per HF model card)* | Permissive license; review NVIDIA's official model card and attribution requirements before commercial use. |
| **CAM++** (`funasr/campplus`) | Seed-VC speaker style encoder | [Hugging Face](https://huggingface.co/funasr/campplus) · [GitHub (3D-Speaker)](https://github.com/alibaba-damo-academy/3D-Speaker) | **Apache-2.0** | **Apache-2.0** *(listed on HF repo)* | Verify the latest official `funasr/campplus` and `3D-Speaker` repository & training dataset terms before commercial use (**사용 전 공식 라이선스 확인 필요**). |
| **Demucs** (`htdemucs`) | Vocal / background separation & `--clean-ref` / Vocal Extractor | [GitHub (`adefossez/demucs`)](https://github.com/adefossez/demucs) · [GitHub (`facebookresearch/demucs`)](https://github.com/facebookresearch/demucs) | **MIT** | **Research context — Verify official license before commercial use (사용 전 공식 라이선스 확인 필요)** | **Important:** Although Demucs source code is MIT-licensed, the author has noted that pretrained weights were trained on research datasets (including MUSDB18-HQ / CC-NC tracks) and provided for research purposes. **Separate legal verification is required before commercial use.** See the `--no-separate` option below to bypass Demucs completely. |
| **Chatterbox VC** (`chatterbox-tts`) | Optional lightweight VC engine (`--converter chatterbox`) | [Hugging Face (`ResembleAI/chatterbox`)](https://huggingface.co/ResembleAI/chatterbox) · [GitHub](https://github.com/resemble-ai/chatterbox) | **MIT** | **MIT** *(per HF repo metadata)* | Permissive MIT license per official repository. Note that Chatterbox integrates Resemble Perth implicit watermarking; review the official model card before commercial deployment (**사용 전 공식 라이선스 확인 필요**). |

---

## Important Note on Demucs (`htdemucs`) for Commercial Workflows

Demucs's **source code** is licensed under the MIT License, but its **official pretrained weights (`htdemucs`)** were trained on audio datasets that include research / non-commercial tracks (such as MUSDB18-HQ), and the original authors have referenced research-purpose availability for pretrained checkpoints.

If your project requires avoiding Demucs pretrained model weights (for example, in commercial productions where you have not separately cleared Demucs weights):

1. **CLI:** Pass the `--no-separate` flag (and do **not** pass `--clean-ref`):
   ```bash
   python backend/pipeline.py \
     --video workspace/input/clip.mp4 \
     --ref workspace/reference/clean_speaker.wav \
     --output workspace/output/result.mp4 \
     --no-separate
   ```
2. **Web UI (ToneKeeper Studio):**
   - In the **Voice Conversion** tab, check **Skip Vocal Separation (`Skip Demucs`)** and leave **Auto-clean Reference Audio (`Clean Ref`)** unchecked.
   - In the **Audio / Vocal Extractor** tab, use **Full Audio (WAV)** (FFmpeg-only) instead of **Pure Vocals Only (Demucs)**.

When `--no-separate` is enabled, ToneKeeper Studio skips Demucs entirely and passes the FFmpeg-extracted audio straight to the voice conversion engine, then applies LUFS loudness normalization and lossless video muxing.

---

## Disclaimer

This document is provided for informational transparency to help users identify upstream AI models and locate their official license pages. It does **not** constitute legal advice. Upstream model owners may update their model cards or terms at any time — always verify the current official license at the linked source before commercial deployment.
