[English](README.md) | [한국어](README.ko.md)

# ToneKeeper

100% 무료 로컬 오픈소스 기반 **AI 비디오 목소리 톤 일관화(Voice Tone Consistency) 파이프라인 & 스튜디오**입니다.  
AI로 생성한 비디오 클립에서 배경음(BGM, 효과음)은 그대로 보존하면서, 사람의 목소리 톤만 레퍼런스 오디오(`.wav`)의 톤으로 일관되게 변환한 뒤 원본 비디오와 무손실로 다시 병합합니다.

---

## 파이프라인 동작 흐름

```text
[입력 비디오 (.mp4)]
        │
        ▼  1. media.py (FFmpeg)
  44.1kHz WAV 오디오 추출
        │
        ▼  2. separator.py (Demucs htdemucs)
  ┌─────┴──────────────────┐
  ▼                        ▼
vocals.wav           no_vocals.wav (배경음 유지)
  │                        │
  ▼  3. converter.py       │
Seed-VC / Chatterbox VC    │
  (+ ref.wav)              │
  │                        │
  ▼                        │
converted_vocals.wav       │
  │                        │
  └─────┬──────────────────┘
        ▼  4. mixer.py (soundfile + pyloudnorm)
  원본 vocals.wav LUFS 기준 정규화 + 배경음 믹싱
        │
        ▼  4. media.py (FFmpeg `-c:v copy`)
[최종 출력 비디오 (.mp4 / .mkv)]
```

---

## 프로젝트 구조

```text
tonekeeper/
├── backend/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── device.py       # PyTorch 디바이스 자동 감지 (cuda -> mps -> cpu)
│   │   ├── media.py        # FFmpeg 오디오 추출(44.1kHz WAV) 및 비디오 무손실 병합
│   │   ├── separator.py    # Demucs (htdemucs) 보컬 / 배경음 분리
│   │   ├── converter.py    # BaseVoiceConverter + Seed-VC / Chatterbox VC 구현체
│   │   └── mixer.py        # soundfile + pyloudnorm 기반 LUFS 정규화 및 믹싱
│   ├── third_party/
│   │   └── seed_vc/        # Plachtaa/seed-vc 최소 추론 모듈 (DiT, CAM++, BigVGAN)
│   ├── pipeline.py         # CLI 진입점 (--video, --ref, --output, --converter 등)
│   ├── server.py           # ToneKeeper Studio 로컬 웹 서버 (FastAPI + Uvicorn)
│   └── requirements.txt    # 파이썬 의존성 목록
├── frontend/
│   ├── index.html          # ToneKeeper Studio 다크 모드 웹 UI (KO / EN)
│   ├── style.css           # 스튜디오 스타일
│   └── app.js              # 업로드 · 실시간 폴링 · 다국어(i18n) · Before/After 비교 플레이어
├── workspace/
│   ├── input/              # 원본 AI 비디오 클립 저장 폴더
│   ├── reference/          # 타겟 목소리 레퍼런스 오디오(.wav) 저장 폴더
│   ├── output/             # 변환 완료된 최종 비디오 출력 폴더
│   └── web_jobs/           # 웹 UI 변환 작업 저장 폴더 (.gitignore)
├── .gitignore
├── README.md               # 영문 설명서
└── README.ko.md            # 한국어 설명서
```

---

## 사전 준비 사항

1. **Python 3.10 이상** (3.10 또는 3.11 권장)
2. **FFmpeg 설치** (시스템 PATH에 등록되어 있어야 함)
   - **Windows**: `winget install Gyan.FFmpeg` (설치 후 터미널 재시작)
   - **macOS**: `brew install ffmpeg`
   - **Ubuntu / Debian**: `sudo apt update && sudo apt install -y ffmpeg`
   - 설치 확인: `ffmpeg -version`

---

## 가상환경 세팅 및 설치

프로젝트 루트(`tonekeeper/`)에서 진행합니다.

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

### 2. PyTorch 설치 (환경에 맞게 선택)

- **NVIDIA GPU (CUDA 12.4 예시):**
  ```bash
  pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu124
  ```
- **Apple Silicon (macOS MPS) 또는 CPU 전용:**
  ```bash
  pip install torch torchaudio
  ```

### 3. ToneKeeper 패키지 설치

```bash
pip install -r backend/requirements.txt
```

> **참고:**
> - 최초 실행 시 Demucs(`htdemucs`), Chatterbox VC 또는 Seed-VC(`Plachta/Seed-VC`, `openai/whisper-small`, `funasr/campplus`, `nvidia/bigvgan_v2_22khz_80band_256x`)의 사전학습 가중치가 Hugging Face / PyTorch Hub에서 표준 로컬 캐시에 자동으로 다운로드됩니다.
> - `backend/pipeline.py`와 `backend/server.py` 실행 시 `NUMBA_CACHE_DIR`이 임시 폴더(`<temp>/numba_cache`)로 자동 고정되므로, Windows PowerShell에서 별도 환경변수 설정 없이 바로 실행할 수 있습니다.

---

## 실행 방법 (웹 UI: ToneKeeper Studio)

Node.js 없이 Python만으로 로컬 웹 스튜디오를 실행할 수 있습니다.

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python.exe backend/server.py
```

**macOS / Linux:**
```bash
python backend/server.py
```

서버가 실행되면 브라우저에서 **[http://127.0.0.1:8000](http://127.0.0.1:8000)** 으로 접속하세요.
- 상단 헤더의 `KO | EN` 버튼으로 새로고침 없이 한국어/영어를 즉시 전환할 수 있으며, 선택한 언어는 브라우저(`localStorage`)에 저장됩니다.
- 드래그 앤 드롭으로 입력 비디오와 레퍼런스 음성을 올리고 미리보기/미리듣기를 확인할 수 있습니다.
- 엔진(`Seed-VC` 기본 / `Chatterbox VC`), Diffusion Steps(`10~30`), 디바이스(`auto` / `cuda` / `mps` / `cpu`)를 선택해 변환을 실행합니다.
- 단계별 진행 상태와 실시간 로그를 확인하고, 완료 후 **Before / After 비교 플레이어**(나란히 비교 · 탭 전환 · 동기화 재생 · 오디오 포커스 전환) 및 결과 영상 다운로드를 바로 사용할 수 있습니다.

---

## 실행 방법 (CLI)

1. 변환할 원본 비디오를 `workspace/input/`에 넣습니다. (예: `workspace/input/scene01.mp4`)
2. 타겟 화자의 깨끗한 레퍼런스 음성(5~15초 내외 권장)을 `workspace/reference/`에 넣습니다. (예: `workspace/reference/target_voice.wav`)
3. 파이프라인을 실행합니다.

### 고품질 변환 (`Seed-VC`, `--converter seedvc`)

- **기본/고품질 (25~30 스텝 권장):**
  ```powershell
  .\.venv\Scripts\python.exe backend/pipeline.py --video workspace/input/scene01.mp4 --ref workspace/reference/target_voice.wav --output workspace/output/scene01_seedvc.mp4 --converter seedvc --diffusion-steps 25
  ```
- **CPU 빠른 테스트 (10~15 스텝 권장):**
  ```powershell
  .\.venv\Scripts\python.exe backend/pipeline.py --video workspace/input/scene01.mp4 --ref workspace/reference/target_voice.wav --output workspace/output/scene01_seedvc_fast.mp4 --converter seedvc --device cpu --diffusion-steps 12
  ```

### 기본 실행 (`Chatterbox VC`)

```bash
python backend/pipeline.py \
  --video workspace/input/scene01.mp4 \
  --ref workspace/reference/target_voice.wav \
  --output workspace/output/scene01_converted.mp4
```

### 주요 선택 옵션

| 옵션 | 기본값 | 설명 |
| --- | --- | --- |
| `--video` | (필수) | 입력 비디오 파일 경로 |
| `--ref` | (필수) | 타겟 목소리 레퍼런스 `.wav` 파일 경로 |
| `--output` | (필수) | 최종 출력 비디오 파일 경로 (`.mp4`, `.mkv`, `.mov` 등) |
| `--device` | `auto` | 연산 디바이스 지정 (`auto`, `cuda`, `mps`, `cpu`). `auto`는 `cuda -> mps -> cpu` 순으로 자동 선택 |
| `--converter` | `chatterbox` | 사용할 Voice Conversion 엔진 (`chatterbox`, `seedvc`) |
| `--diffusion-steps` | `25` | `seedvc` 전용 Diffusion 스텝 수 (CPU 빠른 테스트: `10~15`, 고품질: `25~30`) |
| `--demucs-model` | `htdemucs` | 보컬 분리에 사용할 Demucs 모델 |
| `--vocal-gain-db` | `0.0` | LUFS 정규화 이후 보컬 음량 미세 조정(dB) |
| `--work-dir` | 임시 폴더 | 중간 산출물(`vocals.wav`, `no_vocals.wav`, 변환 보컬 등)을 저장할 경로 |
| `--keep-temp` | `False` | 자동 생성된 임시 중간 파일을 삭제하지 않고 보존 |
| `--verbose` | `False` | 디버그 레벨 상세 로그 출력 |

---

## 확장 가이드 (RVC, OpenVoice 등 다른 VC 모델 추가)

`backend/core/converter.py`의 `BaseVoiceConverter` 추상 클래스를 상속해 `load_model()`과 `convert()`를 구현한 뒤 `CONVERTER_REGISTRY`에 등록하면 파이프라인 코드 수정 없이 `--converter <이름>`으로 바로 전환할 수 있습니다.

```python
from backend.core.converter import BaseVoiceConverter, CONVERTER_REGISTRY

class CustomVoiceConverter(BaseVoiceConverter):
    def load_model(self) -> None:
        ...

    def convert(self, source_audio_path, reference_audio_path, output_audio_path):
        ...

CONVERTER_REGISTRY["custom"] = CustomVoiceConverter
```
