[English](README.md) | [한국어](README.ko.md)

# ToneKeeper Studio

**Keep your characters sounding like themselves.**  
*Open-source AI Voice Consistency Tool · by DIVANO INSTITUTE*

![Version](https://img.shields.io/badge/version-v0.1.0--alpha-6366f1)
![License](https://img.shields.io/badge/license-GPL--3.0-10b981)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)

**ToneKeeper Studio**는 100% 로컬 환경에서 동작하는 오픈소스 **AI 비디오 캐릭터 목소리 톤 일관화(Voice Tone Consistency) 파이프라인 & 웹 스튜디오**입니다.  
AI 영상이나 AI 드라마를 여러 컷으로 제작할 때 컷마다 캐릭터의 목소리 톤이 달라지는 문제를 해결하기 위해, 영상의 배경음(BGM, 효과음, 환경음)은 그대로 보존하면서 사람의 목소리 톤만 목표 레퍼런스 화자(기본 엔진 **Seed-VC**)로 자연스럽게 통일하고, LUFS 음량 정규화 후 원본 영상 스트림과 무손실(`-c:v copy`)로 병합합니다.

---

## 주요 기능 (v0.1.0 Alpha)

- **고품질 기본 변환 엔진 (`Seed-VC`, 25 steps):** DiT + Whisper + CAM++ + BigVGAN 기반 Zero-shot 음성 톤 변환을 기본 엔진으로 사용하며, 빠른 경량 대안으로 **Chatterbox VC**도 지원합니다.
- **배경음 보존 및 유연한 분리 옵션:**
  - 기본적으로 Demucs(`htdemucs`)로 보컬과 배경음을 분리해 BGM과 효과음을 손상 없이 유지합니다.
  - **`--clean-ref` (웹 UI: Clean Ref):** 레퍼런스 오디오(`--ref`)에 배경음악이나 잡음이 섞여 있을 때 Demucs로 순수 보컬만 자동 분리한 뒤 변환 엔진에 전달합니다.
  - **`--no-separate` (웹 UI: Skip Demucs):** 입력 영상의 Demucs 보컬 분리를 건너뛰고 추출된 오디오 전체를 바로 변환합니다. 대사만 있는 클립이거나, **상업적 이용 시 Demucs 사전학습 가중치 의존을 피하고자 할 때** 유용합니다.
- **로컬 웹 UI — ToneKeeper Studio (Node.js 불필요):**
  - **음성 변환 (Voice Conversion) 탭:** 드래그 앤 드롭 업로드, 엔진·Diffusion Steps(`10~30`)·디바이스 선택, `Clean Ref` / `Skip Demucs` 체크박스, 실시간 단계·로그 모니터링, **Before / After 비교 플레이어**(나란히 동기화 재생 · 오디오 포커스 전환 · A/B 탭 비교) 및 결과 다운로드.
  - **음성 추출 (Audio / Vocal Extractor) 탭:** 영상·오디오 파일에서 **전체 오디오 (44.1kHz 무손실 WAV, FFmpeg)** 또는 **순수 목소리만 (레퍼런스용, Demucs)**을 추출해 브라우저 오디오 플레이어로 즉시 미리듣기, `.wav` 다운로드, 원클릭 **레퍼런스 음성으로 적용**을 지원합니다.
  - **실시간 한/영 다국어 전환 (`KO | EN`):** 헤더에서 새로고침 없이 전환하며 브라우저(`localStorage`)에 저장됩니다.
- **무손실 비디오 병합 & LUFS 정규화:** 원본 화질 손실 없이(`-c:v copy`) 변환된 목소리의 음량을 원본 대사 LUFS 레벨에 맞춰 자연스럽게 믹싱합니다.

---

## Demo (Before / After)

ToneKeeper Studio는 **실제 AI 드라마 제작 워크플로우**에서 여러 장면 간 캐릭터의 목소리 일관성을 보정하기 위해 개발되고 검증된 도구입니다.

> **데모 샘플 추가 예정:** `docs/demos/` 폴더 또는 외부 링크에 Before / After 비교 영상 및 오디오 샘플을 연결해 바로 확인할 수 있도록 구성할 예정입니다.

| 장면 / 시나리오 | Before (원본 AI 생성 클립) | After (ToneKeeper · Seed-VC 25 steps) | 비고 |
| --- | --- | --- | --- |
| **Scene 01 — 대사 + BGM 보존** | *Placeholder: `docs/demos/scene01_before.mp4`* | *Placeholder: `docs/demos/scene01_after.mp4`* | 캐릭터 톤 통일 · BGM 및 효과음 유지 |
| **Scene 02 — 배경음 포함 레퍼런스 (`--clean-ref`)** | *Placeholder: `docs/demos/scene02_before.mp4`* | *Placeholder: `docs/demos/scene02_after.mp4`* | 레퍼런스 배경음 자동 제거 후 변환 |
| **Extractor — 레퍼런스용 순수 보컬 추출** | *Placeholder: `docs/demos/clip_source.mp4`* | *Placeholder: `docs/demos/clip_vocals.wav`* | 스튜디오에서 44.1kHz 순수 보컬 WAV 추출 |

---

## 파이프라인 동작 흐름

```text
[입력 비디오 (.mp4 / .mov / .mkv / .webm)]
        │
        ▼  1. media.py (FFmpeg -> 44.1kHz WAV)
  오디오 트랙 추출
        │
        ▼  2. separator.py (Demucs htdemucs — --no-separate로 생략 가능)
  ┌─────┴──────────────────────────┐
  ▼                                ▼
vocals.wav (또는 전체 오디오)  no_vocals.wav (배경음 유지)
  │                                │
  ▼  3. converter.py               │
Seed-VC (기본, 25 steps)           │
또는 Chatterbox VC                 │
  (+ 레퍼런스 음성,                │
     선택 옵션 --clean-ref)        │
  │                                │
  ▼                                │
converted_vocals.wav               │
  │                                │
  └─────┬──────────────────────────┘
        ▼  4. mixer.py (soundfile + pyloudnorm)
  LUFS 음량 정규화 + 배경음 믹싱
        │
        ▼  4. media.py (FFmpeg `-c:v copy`)
[최종 출력 비디오 (.mp4 / .mkv / .mov)]
```

---

## 시스템 요구 사항 및 사전 준비

| 항목 | 권장 사양 |
| --- | --- |
| **Python** | **3.10 이상** (3.10 또는 3.11 권장) |
| **FFmpeg** | 시스템 `PATH`에 설치되어 있어야 함 (번들링하지 않고 외부 프로세스로 호출) |
| **연산 장치 (GPU / CPU)** | **NVIDIA GPU (CUDA, VRAM 8GB+)** 권장 (25 steps 고속 실행). **Apple Silicon (MPS)** 및 **CPU**에서도 실행 가능 (CPU 빠른 테스트는 `--diffusion-steps 10~15` 권장) |
| **저장 공간** | 최초 실행 시 Hugging Face / PyTorch 모델 캐시용 약 4~6GB 여유 공간 |

### FFmpeg 설치
- **Windows:** `winget install Gyan.FFmpeg` *(설치 후 터미널 재시작)*
- **macOS:** `brew install ffmpeg`
- **Ubuntu / Debian:** `sudo apt update && sudo apt install -y ffmpeg`
- 설치 확인: `ffmpeg -version`

---

## 설치 방법

모든 명령어는 프로젝트 루트(`tonekeeper/`)에서 실행합니다.

### 1. 가상환경 생성 및 활성화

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

### 2. PyTorch 설치 (GPU / CPU 환경에 맞게 선택)

- **NVIDIA GPU (CUDA 12.4 예시):**
  ```bash
  pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124
  ```
- **Apple Silicon (macOS MPS) 또는 CPU 전용:**
  ```bash
  pip install torch torchaudio
  ```

### 3. ToneKeeper 의존성 설치

```bash
pip install -r backend/requirements.txt
```

> **참고:**
> - 최초 실행 시 Seed-VC(`Plachta/Seed-VC`, `openai/whisper-small`, `funasr/campplus`, `nvidia/bigvgan_v2_22khz_80band_256x`), Demucs(`htdemucs`), Chatterbox VC 등의 사전학습 가중치가 각 공식 저장소에서 로컬 캐시로 자동 다운로드됩니다. 모델 가중치 라이선스는 [MODEL_LICENSES.md](MODEL_LICENSES.md)를 확인하세요.
> - `backend/pipeline.py`와 `backend/server.py`는 시작 시 `NUMBA_CACHE_DIR`을 임시 폴더(`<temp>/numba_cache`)로 자동 설정하므로 Windows PowerShell에서 별도 환경변수 설정 없이 바로 실행할 수 있습니다.

---

## 실행 방법 — 웹 UI (ToneKeeper Studio)

Node.js 없이 Python만으로 로컬 웹 스튜디오를 실행합니다.

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe backend/server.py
```

**macOS / Linux:**
```bash
python backend/server.py
```

브라우저에서 **[http://127.0.0.1:8000](http://127.0.0.1:8000)** 으로 접속하세요:

1. **음성 변환 (Voice Conversion) 탭:**
   - 원본 비디오와 레퍼런스 음성을 드래그 앤 드롭으로 업로드합니다.
   - **Seed-VC**(기본, 25 steps) 또는 **Chatterbox VC**를 선택하고, **Diffusion Steps(`10~30`)**, **레퍼런스 배경음 자동 제거 (`Clean Ref`)**, **보컬 분리 건너뛰기 (`Skip Demucs`)** 옵션을 조절합니다.
   - 실시간 단계 및 로그를 확인한 뒤 **Before / After 비교 플레이어**로 원본과 결과를 비교하고 다운로드합니다.
2. **음성 추출 (Audio / Vocal Extractor) 탭:**
   - 영상(또는 오디오)을 올리고 **전체 오디오 (WAV)** 또는 **순수 목소리만 (레퍼런스용, Demucs)**을 선택해 추출합니다.
   - 완료 즉시 브라우저 오디오 플레이어로 미리듣고 `.wav`로 다운로드하거나, **레퍼런스 음성으로 적용** 버튼으로 음성 변환 탭에 바로 불러올 수 있습니다.
3. **다국어 전환 (`KO | EN`):** 우측 상단 버튼으로 한국어/영어를 즉시 전환할 수 있습니다.

---

## 실행 방법 — CLI (`backend/pipeline.py`)

### 기본 실행 (Seed-VC, 25 Diffusion Steps)

```bash
python backend/pipeline.py \
  --video workspace/input/scene01.mp4 \
  --ref workspace/reference/character_ref.wav \
  --output workspace/output/scene01_converted.mp4
```

### 배경음이 있는 레퍼런스 자동 정제 (`--clean-ref`)

```bash
python backend/pipeline.py \
  --video workspace/input/scene01.mp4 \
  --ref workspace/reference/noisy_clip_ref.wav \
  --output workspace/output/scene01_cleanref.mp4 \
  --clean-ref
```

### Demucs 보컬 분리 건너뛰기 (`--no-separate`)

배경음이 없는 대사 영상이거나, 상업적 이용 시 Demucs 사전학습 모델 가중치 의존을 피하고자 할 때 사용합니다:

```bash
python backend/pipeline.py \
  --video workspace/input/dialogue_only.mp4 \
  --ref workspace/reference/character_ref.wav \
  --output workspace/output/dialogue_converted.mp4 \
  --no-separate
```

### CPU 빠른 테스트 (12 steps) 및 Chatterbox VC 사용

```bash
# CPU 빠른 테스트 (10~15 steps 권장)
python backend/pipeline.py \
  --video workspace/input/scene01.mp4 \
  --ref workspace/reference/character_ref.wav \
  --output workspace/output/scene01_cpu.mp4 \
  --device cpu --diffusion-steps 12

# 경량 Chatterbox VC 엔진 사용
python backend/pipeline.py \
  --video workspace/input/scene01.mp4 \
  --ref workspace/reference/character_ref.wav \
  --output workspace/output/scene01_chatterbox.mp4 \
  --converter chatterbox
```

### CLI 옵션 요약

| 옵션 | 기본값 | 설명 |
| --- | --- | --- |
| `--video` | *(필수)* | 입력 비디오 파일 경로 (`.mp4`, `.mov`, `.mkv`, `.webm`, `.avi` 등) |
| `--ref` | *(필수)* | 타겟 화자 레퍼런스 오디오 파일 경로 (`.wav`, `.mp3`, `.flac`, `.m4a`, `.ogg` 등) |
| `--output` | *(필수)* | 최종 병합된 출력 비디오 파일 경로 |
| `--converter` | `seedvc` | Voice Conversion 엔진 (`seedvc` 또는 `chatterbox`) |
| `--diffusion-steps` | `25` | `seedvc` Diffusion 스텝 수 (CPU 빠른 테스트 `10~15`, 고품질 `25~30`) |
| `--device` | `auto` | 연산 디바이스 (`auto`, `cuda`, `mps`, `cpu`). `auto`는 `cuda -> mps -> cpu` 자동 선택 |
| `--clean-ref` | `False` | Demucs(`htdemucs`)로 레퍼런스 오디오의 배경음을 자동 제거 후 변환 엔진에 전달 |
| `--no-separate` | `False` | 입력 영상의 Demucs 보컬 분리를 건너뛰고 전체 오디오를 바로 변환 |
| `--demucs-model` | `htdemucs` | 보컬 분리 시 사용할 Demucs 모델 이름 |
| `--vocal-gain-db` | `0.0` | LUFS 정규화 이후 보컬 음량 미세 조정(dB) |
| `--work-dir` | 임시 폴더 | 중간 산출물 WAV 파일을 보존할 작업 폴더 경로 |
| `--keep-temp` | `False` | 디버깅용으로 자동 생성된 임시 중간 파일을 삭제하지 않고 유지 |
| `--verbose` | `False` | 디버그 레벨 상세 로그 출력 |

---

## 프로젝트 구조

```text
tonekeeper/
├── backend/
│   ├── core/
│   │   ├── device.py          # PyTorch 연산 디바이스 자동 감지 (cuda -> mps -> cpu)
│   │   ├── media.py           # FFmpeg 44.1kHz 오디오 추출 및 무손실 비디오 병합
│   │   ├── separator.py       # Demucs (htdemucs) 보컬 / 배경음 분리
│   │   ├── converter.py       # BaseVoiceConverter + Seed-VC / Chatterbox VC 구현체
│   │   └── mixer.py           # soundfile + pyloudnorm LUFS 음량 정규화 및 믹싱
│   ├── third_party/
│   │   └── seed_vc/           # Plachtaa/seed-vc 최소 추론 모듈 벤더링 (GPL-3.0)
│   ├── pipeline.py            # CLI 진입점 및 오디오/보컬 추출 유틸리티
│   ├── server.py              # ToneKeeper Studio 로컬 FastAPI 서버 (/api/convert, /api/extract)
│   └── requirements.txt       # Python 의존성 목록
├── frontend/
│   ├── index.html             # ToneKeeper Studio 웹 UI (음성 변환 · 음성 추출 탭)
│   ├── style.css              # 다크 스튜디오 테마 스타일
│   └── app.js                 # 업로드 · 실시간 폴링 · KO/EN i18n · 비교/미리듣기 플레이어
├── workspace/                 # 로컬 미디어 작업 폴더 (미디어 파일은 .gitignore 제외)
├── LICENSE                    # GNU General Public License v3.0 (Jihui Lee / Divano Institute)
├── THIRD_PARTY_NOTICES.md     # 서드파티 오픈소스 의존성 · 벤더링 코드 · FFmpeg 라이선스 고지
├── MODEL_LICENSES.md          # AI 사전학습 모델 가중치 라이선스 및 상업적 이용 안내
├── README.md                  # 영문 설명서
└── README.ko.md               # 한국어 설명서
```
---

### 기본 샘플로 바로 테스트하기 (`examples/`)

설치 직후 바로 테스트해 볼 수 있도록 **모찌(Mochi)** 샘플 파일이 `examples/`에 포함되어 있습니다:

- `examples/mochi_reference_audio.wav` — 기준 목소리(레퍼런스 음성)
- `examples/mochi_before.mp4` — 목소리 톤이 튄 원본 AI 클립 (할머니 톤)
- `examples/mochi_after_seedvc30steps.mp4` — Seed-VC (30 steps)로 보정한 비교용 결과물

**CLI로 실행하기:**
```bash
python backend/pipeline.py \
  --video examples/mochi_before.mp4 \
  --ref examples/mochi_reference_audio.wav \
  --output workspace/output/mochi_test.mp4 \
  --diffusion-steps 30

  또는 ToneKeeper Studio (python backend/server.py)를 실행한 뒤, 웹 UI에 mochi_before.mp4와 mochi_reference_audio.wav를 그대로 드래그 앤 드롭해서 테스트할 수 있습니다.
---

## 음성 권한 및 윤리적 사용 안내 (Responsible Use & Voice Rights)

AI 음성 변환 기술은 법적·윤리적 책임이 따릅니다. ToneKeeper Studio를 사용할 때는 다음 원칙을 반드시 준수해 주세요.

- **명시적 동의 및 적법한 권한:** 타인의 목소리를 레퍼런스 음성(`--ref`)으로 사용할 경우, 반드시 **당사자의 명시적인 사전 동의와 적법한 사용 권한**을 확보해야 합니다.
- **악의적 딥페이크 사용 금지:** 타인 사칭, 사기, 허위정보 생성, 명예훼손, 괴롭힘, 동의 없는 합성 콘텐츠 제작 등 모든 악의적·불법적 용도의 사용을 엄격히 금지합니다.
- **투명한 고지:** 관련 법령이나 플랫폼 정책에 따라 AI 음성 합성·변환 사실의 고지가 필요한 경우 이를 명확히 표시해 주세요.

사용자는 입력 미디어, 레퍼런스 음성, 생성 결과물이 관련 법령(저작권, 퍼블리시티권·초상/음성권 등)과 각 AI 모델 라이선스를 준수하는지 스스로 확인할 책임이 있습니다.

---

## 라이선스 (License)

- **소스코드 라이선스:** **GNU General Public License v3.0 (GPL-3.0)** — [`LICENSE`](LICENSE) (`Copyright (C) 2026 Jihui Lee (Divano Institute)`)
- **서드파티 오픈소스 및 FFmpeg 안내:** [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)
- **AI 모델 가중치 라이선스:** 소스코드 라이선스와 AI 모델 가중치 라이선스는 별개입니다. 모델 가중치는 실행 시 공식 출처에서 사용자 로컬로 다운로드되며 각 모델의 자체 라이선스가 적용됩니다. 상업적 이용 시 Demucs(`htdemucs`) 주의사항과 `--no-separate` 옵션 안내를 포함한 [`MODEL_LICENSES.md`](MODEL_LICENSES.md)를 반드시 확인해 주세요.

---

## 작성자 (Author)

Developed by **Jihui Lee**  
**Divano Institute**의 독립 오픈소스 프로젝트입니다.

- [LinkedIn](https://www.linkedin.com/in/jihui-lee-158811194/)
- [GitHub](https://github.com/maya8014)
- [Instagram — Divano Institute](https://www.instagram.com/divano.institute)

## AI 협업 개발 (AI-Assisted Development)

이 프로젝트는 Google Gemini Neon + Antigravity 및 OpenAI ChatGPT의 도움을 받아 개발되었습니다.
