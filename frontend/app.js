(() => {
  "use strict";

  const POLL_INTERVAL_MS = 1500;
  const LANG_STORAGE_KEY = "tonekeeper_lang";

  // Lightweight KO / EN i18n dictionary
  const TRANSLATIONS = {
    ko: {
      pageTitle: "ToneKeeper Studio — Keep your characters sounding like themselves.",
      brandSubtitle: "Keep your characters sounding like themselves.",
      footerTagline: "Open-source AI Voice Consistency Tool · by DIVANO INSTITUTE",
      serverChecking: "서버 연결 확인 중...",
      serverOnline: "서버 연결됨",
      serverOffline: "서버 연결 불가",

      ariaMainTabs: "ToneKeeper Studio 기능 탭",
      tabConvert: "음성 변환 (Voice Conversion)",
      tabExtract: "음성 추출 (Audio / Vocal Extractor)",

      // Tab 1: Voice Conversion
      sectionInputTitle: "1. 미디어 입력",
      sectionInputDesc: "원본 비디오와 목표 화자의 레퍼런스 음성을 올려주세요.",
      labelSourceVideo: "입력 비디오",
      labelRefAudio: "레퍼런스 음성",
      btnRemove: "제거",
      ariaVideoDropzone: "입력 비디오 파일 선택 또는 드래그 앤 드롭",
      ariaRefDropzone: "레퍼런스 음성 파일 선택 또는 드래그 앤 드롭",
      dropVideoTitle: "비디오를 드래그하거나 클릭",
      dropVideoHint: "MP4, MOV, MKV, WEBM",
      dropRefTitle: "레퍼런스 음성을 드래그하거나 클릭",
      dropRefHint: "WAV 권장 (5~15초 깨끗한 음성)",

      sectionSettingsTitle: "2. 변환 설정",
      sectionSettingsDesc: "음성 변환 엔진과 품질 파라미터를 조절하세요.",
      labelEngine: "Voice Conversion 엔진",
      tagRecommended: "권장",
      tagFast: "경량",
      tagRefReady: "레퍼런스 권장",
      engineSeedvcDesc: "DiT Diffusion 기반 고품질 화자 톤 변환",
      engineChatterboxDesc: "빠른 Zero-shot 음성 변환",

      labelDiffusionSteps: "Diffusion Steps",
      stepsChip: "{n} steps",
      presetFast: "CPU 빠른 테스트 (12)",
      presetBalanced: "균형 (20)",
      presetHigh: "고품질 (25)",
      presetMax: "최고 (30)",
      stepsNoteSeedvc: "CPU 빠른 테스트는 10~15, 고품질 결과는 25~30 스텝을 권장합니다.",
      stepsNoteChatterbox: "Diffusion Steps는 Seed-VC 전용 옵션입니다. (Chatterbox에서는 적용되지 않음)",

      labelPreprocessOptions: "오디오 전처리 · 분리 옵션",
      optCleanRefTitle: "레퍼런스 배경음 자동 제거 (Clean Ref)",
      optCleanRefDesc: "Demucs(htdemucs)로 레퍼런스 오디오의 배경음·잡음을 제거하고 순수 목소리만 사용합니다.",
      optNoSeparateTitle: "보컬 분리 건너뛰기 (Skip Demucs)",
      optNoSeparateDesc: "입력 영상의 Demucs 보컬 분리를 생략하고 전체 오디오를 변환합니다 (상업적 이용 시 Demucs 미사용).",

      labelDevice: "연산 디바이스",
      deviceAuto: "Auto (CUDA → MPS → CPU 자동 선택)",
      deviceCuda: "CUDA (NVIDIA GPU)",
      deviceMps: "MPS (Apple Silicon)",
      deviceCpu: "CPU",

      btnStart: "음성 톤 변환 시작",
      btnUploading: "파일 업로드 및 변환 시작 중...",
      btnRunning: "변환 진행 중...",
      btnRetry: "다시 시도",

      errMissingFiles: "입력 비디오와 레퍼런스 음성 파일을 모두 선택해 주세요.",
      errRequestFailed: "요청 실패 (HTTP {status})",
      errPollFailed: "상태 조회 실패 (HTTP {status})",

      statusQueued: "대기 중",
      statusRunning: "진행 중",
      statusCompleted: "완료",
      statusFailed: "실패",

      stagePreparing: "작업을 준비하는 중...",
      stageQueued: "변환 대기열에 등록되었습니다...",
      stageInit: "파이프라인 초기화 중...",
      stage1Running: "[1/4] 오디오 추출 중 (FFmpeg -> 44.1kHz WAV)...",
      stage1Done: "[1/4] 오디오 추출 완료",
      stage2Running: "[2/4] 보컬 / 배경음 분리 중 (Demucs)...",
      stage2Done: "[2/4] 보컬 / 배경음 분리 완료",
      stage2Skipped: "[2/4] 보컬 분리 건너뜀 (Skip Demucs)",
      stage3Running: "[3/4] 목소리 톤 변환 중...",
      stage3Done: "[3/4] 목소리 톤 변환 완료",
      stage4Running: "[4/4] LUFS 음량 정규화 믹싱 및 비디오 병합 중...",
      stage4Done: "[4/4] 믹싱 및 비디오 병합 완료",
      stageCompleted: "변환 완료! 원본과 결과를 비교해 보세요.",
      stageFailed: "변환 실패: {error}",

      step1: "오디오 추출",
      step2: "보컬 분리",
      step3: "목소리 톤 변환",
      step4: "LUFS 믹싱 · 병합",

      logTitle: "실시간 파이프라인 로그",
      logAutoScroll: "자동 스크롤",
      btnCopyLogs: "로그 복사",
      btnCopied: "복사됨!",
      btnCopyFailed: "복사 실패",
      logWaiting: "로그 대기 중...",

      sectionResultTitle: "3. Before / After 비교 및 다운로드",
      sectionResultDesc: "원본 영상과 톤 변환 결과를 바로 재생해 비교해 보세요.",
      ariaCompareMode: "비교 보기 방식",
      viewSideBySide: "나란히 비교",
      viewTabSwitch: "탭 전환",
      btnDownload: "결과 영상 다운로드",

      btnSyncPlay: "동기화 재생",
      btnPause: "일시정지",
      btnRestart: "처음으로",
      labelAudioFocus: "오디오 포커스:",
      focusOriginal: "원본 소리",
      focusConverted: "변환 소리",

      tabBefore: "Before (원본)",
      tabAfter: "After (변환 결과)",
      badgeBefore: "BEFORE · 원본",
      badgeAfter: "AFTER · 변환 완료",
      fallbackOriginalName: "원본 비디오",
      metaCleanRef: "Clean Ref",
      metaNoSeparate: "Skip Demucs",

      // Tab 2: Audio / Vocal Extractor
      extractInputTitle: "1. 영상 업로드",
      extractInputDesc: "음성 또는 순수 보컬을 추출할 영상(또는 오디오) 파일을 올려주세요.",
      extractLabelMedia: "입력 영상 / 오디오",
      ariaExtractDropzone: "음성 추출할 영상 파일 선택 또는 드래그 앤 드롭",
      extractDropTitle: "영상 또는 오디오 파일을 드래그하거나 클릭",
      extractDropHint: "MP4, MOV, MKV, WEBM, WAV, MP3, M4A 등 지원",

      extractSettingsTitle: "2. 추출 모드 설정",
      extractSettingsDesc: "전체 오디오(WAV) 또는 레퍼런스용 순수 보컬 추출을 선택하세요.",
      extractLabelMode: "추출 모드",
      extractModeAudioTitle: "전체 오디오 (WAV)",
      extractModeAudioDesc: "FFmpeg로 영상의 전체 사운드를 44.1kHz 무손실 WAV로 즉시 추출합니다.",
      extractModeVocalsTitle: "순수 목소리만 (레퍼런스용, Demucs)",
      extractModeVocalsDesc: "Demucs(htdemucs)로 배경음악·효과음을 제거하고 순수 보컬만 추출합니다.",
      extractDeviceNoteAudio: "전체 오디오(WAV) 추출은 FFmpeg로 빠르게 처리되며 별도 GPU 디바이스를 사용하지 않습니다.",
      extractDeviceNoteVocals: "Demucs(htdemucs) 순수 보컬 분리에 사용할 연산 디바이스를 선택합니다.",

      btnExtractStart: "음성 추출 시작",
      btnExtractUploading: "파일 업로드 및 추출 시작 중...",
      btnExtractRunning: "음성 추출 진행 중...",
      errExtractMissingFile: "음성을 추출할 영상 또는 오디오 파일을 먼저 선택해 주세요.",

      extractStagePreparing: "추출 작업을 준비하는 중...",
      extractStageQueued: "추출 대기열에 등록되었습니다...",
      extractStageInit: "음성 추출 초기화 중...",
      extractAudioStage1Running: "[1/1] 오디오 추출 중 (FFmpeg -> 44.1kHz WAV)...",
      extractAudioStage1Done: "[1/1] 오디오 추출 완료",
      extractVocalsStage1Running: "[1/2] 오디오 추출 중 (FFmpeg -> 44.1kHz WAV)...",
      extractVocalsStage1Done: "[1/2] 오디오 추출 완료",
      extractVocalsStage2Running: "[2/2] 순수 보컬 분리 중 (Demucs: htdemucs)...",
      extractVocalsStage2Done: "[2/2] 순수 보컬 분리 완료",
      extractStageCompleted: "추출 완료! 바로 미리듣거나 WAV 파일로 다운로드하세요.",
      extractStageFailed: "추출 실패: {error}",

      extractStep1: "44.1kHz WAV 추출",
      extractStep2: "Demucs 순수 보컬 분리",
      extractLogTitle: "실시간 추출 로그",

      extractResultTitle: "3. 추출된 오디오 미리듣기 및 다운로드",
      extractResultDesc: "브라우저 플레이어로 추출 결과를 바로 확인하고 WAV로 저장하세요.",
      btnDownloadWav: "WAV 파일 다운로드",
      btnUseAsRef: "레퍼런스 음성으로 적용",
      btnUseAsRefLoading: "레퍼런스 불러오는 중...",
      btnUseAsRefApplied: "레퍼런스 적용 완료!",
      extractBadgeAudio: "전체 오디오 · 44.1kHz WAV",
      extractBadgeVocals: "순수 보컬 · Demucs WAV",
      extractModeLabelAudio: "전체 오디오 (FFmpeg)",
      extractModeLabelVocals: "순수 보컬 (Demucs)",
    },
    en: {
      pageTitle: "ToneKeeper Studio — Keep your characters sounding like themselves.",
      brandSubtitle: "Keep your characters sounding like themselves.",
      footerTagline: "Open-source AI Voice Consistency Tool · by DIVANO INSTITUTE",
      serverChecking: "Checking server...",
      serverOnline: "Server Connected",
      serverOffline: "Server Offline",

      ariaMainTabs: "ToneKeeper Studio Workspace Tabs",
      tabConvert: "Voice Conversion",
      tabExtract: "Audio / Vocal Extractor",

      // Tab 1: Voice Conversion
      sectionInputTitle: "1. Media Input",
      sectionInputDesc: "Upload a source video clip and a clean reference voice sample.",
      labelSourceVideo: "Source Video",
      labelRefAudio: "Reference Voice",
      btnRemove: "Remove",
      ariaVideoDropzone: "Click or drag and drop source video file",
      ariaRefDropzone: "Click or drag and drop reference voice file",
      dropVideoTitle: "Drag & drop video or click to browse",
      dropVideoHint: "MP4, MOV, MKV, WEBM",
      dropRefTitle: "Drag & drop reference audio or click",
      dropRefHint: "WAV recommended (5–15s clean speech)",

      sectionSettingsTitle: "2. Conversion Settings",
      sectionSettingsDesc: "Choose a voice conversion engine and tune quality parameters.",
      labelEngine: "Voice Conversion Engine",
      tagRecommended: "Recommended",
      tagFast: "Fast",
      tagRefReady: "Best for Ref",
      engineSeedvcDesc: "High-quality DiT diffusion voice tone conversion",
      engineChatterboxDesc: "Fast lightweight zero-shot voice conversion",

      labelDiffusionSteps: "Diffusion Steps",
      stepsChip: "{n} steps",
      presetFast: "Fast CPU (12)",
      presetBalanced: "Balanced (20)",
      presetHigh: "High Quality (25)",
      presetMax: "Max (30)",
      stepsNoteSeedvc: "Use 10–15 steps for fast CPU tests, or 25–30 steps for highest quality.",
      stepsNoteChatterbox: "Diffusion Steps apply to Seed-VC only (ignored by Chatterbox VC).",

      labelPreprocessOptions: "Preprocessing & Separation",
      optCleanRefTitle: "Auto-clean Reference Audio (Clean Ref)",
      optCleanRefDesc: "Isolate pure vocals from the reference audio via Demucs (htdemucs) to remove background noise.",
      optNoSeparateTitle: "Skip Vocal Separation (Skip Demucs)",
      optNoSeparateDesc: "Skip Demucs on the source video and convert the full audio track directly (avoids Demucs for commercial use).",

      labelDevice: "Compute Device",
      deviceAuto: "Auto (CUDA → MPS → CPU)",
      deviceCuda: "CUDA (NVIDIA GPU)",
      deviceMps: "MPS (Apple Silicon)",
      deviceCpu: "CPU",

      btnStart: "Start Voice Conversion",
      btnUploading: "Uploading & starting job...",
      btnRunning: "Converting...",
      btnRetry: "Try Again",

      errMissingFiles: "Please select both a source video and a reference voice file.",
      errRequestFailed: "Request failed (HTTP {status})",
      errPollFailed: "Failed to fetch job status (HTTP {status})",

      statusQueued: "Queued",
      statusRunning: "Running",
      statusCompleted: "Completed",
      statusFailed: "Failed",

      stagePreparing: "Preparing job...",
      stageQueued: "Queued for voice conversion...",
      stageInit: "Initializing pipeline...",
      stage1Running: "[1/4] Extracting audio (FFmpeg -> 44.1kHz WAV)...",
      stage1Done: "[1/4] Audio extraction complete",
      stage2Running: "[2/4] Separating vocals & background (Demucs)...",
      stage2Done: "[2/4] Vocal separation complete",
      stage2Skipped: "[2/4] Vocal separation skipped (Skip Demucs)",
      stage3Running: "[3/4] Converting voice tone...",
      stage3Done: "[3/4] Voice conversion complete",
      stage4Running: "[4/4] LUFS loudness mixing & lossless video muxing...",
      stage4Done: "[4/4] Mixing & video muxing complete",
      stageCompleted: "Conversion complete! Compare Before & After below.",
      stageFailed: "Conversion failed: {error}",

      step1: "Extract Audio",
      step2: "Separate Vocals",
      step3: "Convert Voice",
      step4: "LUFS Mix & Mux",

      logTitle: "Live Pipeline Logs",
      logAutoScroll: "Auto-scroll",
      btnCopyLogs: "Copy Logs",
      btnCopied: "Copied!",
      btnCopyFailed: "Copy Failed",
      logWaiting: "Waiting for logs...",

      sectionResultTitle: "3. Before / After Comparison & Download",
      sectionResultDesc: "Play the original and converted videos side-by-side or via A/B tabs.",
      ariaCompareMode: "Comparison view mode",
      viewSideBySide: "Side by Side",
      viewTabSwitch: "Tab Switch",
      btnDownload: "Download Result Video",

      btnSyncPlay: "Sync Play",
      btnPause: "Pause",
      btnRestart: "Restart",
      labelAudioFocus: "Audio Focus:",
      focusOriginal: "Original Audio",
      focusConverted: "Converted Audio",

      tabBefore: "Before (Original)",
      tabAfter: "After (Converted)",
      badgeBefore: "BEFORE · Original",
      badgeAfter: "AFTER · Converted",
      fallbackOriginalName: "Original Video",
      metaCleanRef: "Clean Ref",
      metaNoSeparate: "Skip Demucs",

      // Tab 2: Audio / Vocal Extractor
      extractInputTitle: "1. Media Upload",
      extractInputDesc: "Upload a video (or audio) clip to extract full WAV audio or clean vocals.",
      extractLabelMedia: "Source Video / Audio",
      ariaExtractDropzone: "Click or drag and drop media file for audio extraction",
      extractDropTitle: "Drag & drop video or audio, or click to browse",
      extractDropHint: "Supports MP4, MOV, MKV, WEBM, WAV, MP3, M4A, and more",

      extractSettingsTitle: "2. Extraction Mode",
      extractSettingsDesc: "Extract full 44.1kHz WAV audio or isolate pure vocals for voice references.",
      extractLabelMode: "Extraction Mode",
      extractModeAudioTitle: "Full Audio (WAV)",
      extractModeAudioDesc: "Quickly extract the complete 44.1kHz lossless WAV soundtrack using FFmpeg.",
      extractModeVocalsTitle: "Pure Vocals Only (Reference Ready, Demucs)",
      extractModeVocalsDesc: "Strip background music and SFX via Demucs (htdemucs) to isolate pure speech.",
      extractDeviceNoteAudio: "Full WAV extraction uses FFmpeg directly and does not require a GPU device.",
      extractDeviceNoteVocals: "Select the compute device for Demucs (htdemucs) vocal separation.",

      btnExtractStart: "Start Audio Extraction",
      btnExtractUploading: "Uploading & starting extraction...",
      btnExtractRunning: "Extracting audio...",
      errExtractMissingFile: "Please select a video or audio file to extract from.",

      extractStagePreparing: "Preparing extraction job...",
      extractStageQueued: "Queued for audio extraction...",
      extractStageInit: "Initializing extractor...",
      extractAudioStage1Running: "[1/1] Extracting full audio (FFmpeg -> 44.1kHz WAV)...",
      extractAudioStage1Done: "[1/1] Audio extraction complete",
      extractVocalsStage1Running: "[1/2] Extracting full audio (FFmpeg -> 44.1kHz WAV)...",
      extractVocalsStage1Done: "[1/2] Audio extraction complete",
      extractVocalsStage2Running: "[2/2] Isolating pure vocals (Demucs: htdemucs)...",
      extractVocalsStage2Done: "[2/2] Pure vocal isolation complete",
      extractStageCompleted: "Extraction complete! Preview below or download as .WAV.",
      extractStageFailed: "Extraction failed: {error}",

      extractStep1: "Extract 44.1kHz WAV",
      extractStep2: "Demucs Vocal Isolation",
      extractLogTitle: "Live Extraction Logs",

      extractResultTitle: "3. Extracted Audio Preview & Download",
      extractResultDesc: "Listen directly in the browser player or save the lossless .WAV file.",
      btnDownloadWav: "Download .WAV",
      btnUseAsRef: "Use as Reference Voice",
      btnUseAsRefLoading: "Loading reference...",
      btnUseAsRefApplied: "Applied to Reference!",
      extractBadgeAudio: "Full Audio · 44.1kHz WAV",
      extractBadgeVocals: "Pure Vocals · Demucs WAV",
      extractModeLabelAudio: "Full Audio (FFmpeg)",
      extractModeLabelVocals: "Pure Vocals (Demucs)",
    },
  };

  function loadInitialLang() {
    try {
      const saved = window.localStorage.getItem(LANG_STORAGE_KEY);
      if (saved === "ko" || saved === "en") return saved;
    } catch {
      // Ignore storage access restrictions
    }
    return "ko";
  }

  function saveLang(lang) {
    try {
      window.localStorage.setItem(LANG_STORAGE_KEY, lang);
    } catch {
      // Ignore storage access restrictions
    }
  }

  // State
  const state = {
    lang: loadInitialLang(),
    activeTab: "convert", // "convert" | "extract"
    serverStatus: "checking", // "checking" | "online" | "offline"

    // Tab 1: Conversion state
    submitLabelKey: "btnStart",
    formErrorKey: null,
    formErrorCustom: null,
    lastJob: null,
    videoFile: null,
    refFile: null,
    videoObjectUrl: null,
    refObjectUrl: null,
    activeJobId: null,
    pollTimer: null,
    isSubmitting: false,
    viewMode: "side", // "side" | "tab"
    activeAbTab: "after", // "before" | "after"
    audioFocus: "after", // "before" | "after"

    // Tab 2: Extraction state
    extractFile: null,
    extractObjectUrl: null,
    extractSubmitLabelKey: "btnExtractStart",
    extractFormErrorKey: null,
    extractFormErrorCustom: null,
    lastExtractJob: null,
    activeExtractJobId: null,
    extractPollTimer: null,
    isExtracting: false,
  };

  function t(key, vars) {
    const dict = TRANSLATIONS[state.lang] || TRANSLATIONS.ko;
    let text = dict[key] ?? TRANSLATIONS.ko[key] ?? key;
    if (vars) {
      Object.entries(vars).forEach(([k, v]) => {
        text = text.replace(`{${k}}`, String(v));
      });
    }
    return text;
  }

  // DOM References
  const el = {
    langKoBtn: document.getElementById("lang-ko-btn"),
    langEnBtn: document.getElementById("lang-en-btn"),
    serverBadge: document.getElementById("server-badge"),
    serverBadgeText: document.getElementById("server-badge-text"),

    // Main feature tabs
    tabBtnConvert: document.getElementById("tab-btn-convert"),
    tabBtnExtract: document.getElementById("tab-btn-extract"),
    tabPanelConvert: document.getElementById("tab-panel-convert"),
    tabPanelExtract: document.getElementById("tab-panel-extract"),

    // Tab 1: Convert
    videoDropzone: document.getElementById("video-dropzone"),
    videoInput: document.getElementById("video-input"),
    videoPlaceholder: document.getElementById("video-placeholder"),
    videoPreviewWrap: document.getElementById("video-preview-wrap"),
    videoPreview: document.getElementById("video-preview"),
    videoFilename: document.getElementById("video-filename"),
    videoFilesize: document.getElementById("video-filesize"),
    clearVideoBtn: document.getElementById("clear-video-btn"),

    refDropzone: document.getElementById("ref-dropzone"),
    refInput: document.getElementById("ref-input"),
    refPlaceholder: document.getElementById("ref-placeholder"),
    refPreviewWrap: document.getElementById("ref-preview-wrap"),
    refPreview: document.getElementById("ref-preview"),
    refFilename: document.getElementById("ref-filename"),
    refFilesize: document.getElementById("ref-filesize"),
    clearRefBtn: document.getElementById("clear-ref-btn"),

    convertForm: document.getElementById("convert-form"),
    engineRadios: document.querySelectorAll('input[name="converter"]'),
    stepsGroup: document.getElementById("steps-group"),
    stepsInput: document.getElementById("diffusion-steps"),
    stepsValue: document.getElementById("steps-value"),
    stepsNote: document.getElementById("steps-note"),
    presetChips: document.querySelectorAll(".preset-chip"),
    cleanRefCheckbox: document.getElementById("clean-ref-checkbox"),
    noSeparateCheckbox: document.getElementById("no-separate-checkbox"),
    deviceSelect: document.getElementById("device-select"),
    formError: document.getElementById("form-error"),
    submitBtn: document.getElementById("submit-btn"),
    submitBtnText: document.getElementById("submit-btn-text"),
    btnSpinner: document.querySelector("#submit-btn .btn-spinner"),

    progressSection: document.getElementById("progress-section"),
    jobStatusBadge: document.getElementById("job-status-badge"),
    stageMessage: document.getElementById("stage-message"),
    jobIdLabel: document.getElementById("job-id-label"),
    elapsedLabel: document.getElementById("elapsed-label"),
    progressTrack: document.querySelector("#progress-section .progress-track"),
    progressFill: document.getElementById("progress-fill"),
    stageSteps: document.querySelectorAll("#progress-section .stage-step"),
    jobErrorBanner: document.getElementById("job-error-banner"),
    autoscrollToggle: document.getElementById("autoscroll-toggle"),
    copyLogsBtn: document.getElementById("copy-logs-btn"),
    logOutput: document.getElementById("log-output"),

    resultSection: document.getElementById("result-section"),
    viewSideBtn: document.getElementById("view-side-btn"),
    viewTabBtn: document.getElementById("view-tab-btn"),
    downloadBtn: document.getElementById("download-btn"),
    syncToolbar: document.getElementById("sync-toolbar"),
    syncPlayBtn: document.getElementById("sync-play-btn"),
    syncPauseBtn: document.getElementById("sync-pause-btn"),
    syncRestartBtn: document.getElementById("sync-restart-btn"),
    focusBeforeBtn: document.getElementById("focus-before-btn"),
    focusAfterBtn: document.getElementById("focus-after-btn"),
    abTabBar: document.getElementById("ab-tab-bar"),
    abShowBefore: document.getElementById("ab-show-before"),
    abShowAfter: document.getElementById("ab-show-after"),
    compareGrid: document.getElementById("compare-grid"),
    beforeCard: document.getElementById("before-card"),
    afterCard: document.getElementById("after-card"),
    beforeVideo: document.getElementById("before-video"),
    afterVideo: document.getElementById("after-video"),
    beforeMeta: document.getElementById("before-meta"),
    afterMeta: document.getElementById("after-meta"),

    // Tab 2: Extract
    extractDropzone: document.getElementById("extract-dropzone"),
    extractInput: document.getElementById("extract-input"),
    extractPlaceholder: document.getElementById("extract-placeholder"),
    extractPreviewWrap: document.getElementById("extract-preview-wrap"),
    extractVideoPreview: document.getElementById("extract-video-preview"),
    extractAudioPreview: document.getElementById("extract-audio-preview"),
    extractFilename: document.getElementById("extract-filename"),
    extractFilesize: document.getElementById("extract-filesize"),
    clearExtractBtn: document.getElementById("clear-extract-btn"),

    extractForm: document.getElementById("extract-form"),
    extractModeRadios: document.querySelectorAll('input[name="extract_mode"]'),
    extractDeviceGroup: document.getElementById("extract-device-group"),
    extractDeviceSelect: document.getElementById("extract-device-select"),
    extractDeviceNote: document.getElementById("extract-device-note"),
    extractFormError: document.getElementById("extract-form-error"),
    extractSubmitBtn: document.getElementById("extract-submit-btn"),
    extractSubmitBtnText: document.getElementById("extract-submit-btn-text"),
    extractBtnSpinner: document.querySelector("#extract-submit-btn .btn-spinner"),

    extractProgressSection: document.getElementById("extract-progress-section"),
    extractStatusBadge: document.getElementById("extract-status-badge"),
    extractStageMessage: document.getElementById("extract-stage-message"),
    extractJobIdLabel: document.getElementById("extract-job-id-label"),
    extractElapsedLabel: document.getElementById("extract-elapsed-label"),
    extractProgressTrack: document.getElementById("extract-progress-track"),
    extractProgressFill: document.getElementById("extract-progress-fill"),
    extractStageStepper: document.getElementById("extract-stage-stepper"),
    extractStageSteps: document.querySelectorAll(".extract-stage-step"),
    extractStep2: document.getElementById("extract-step-2"),
    extractErrorBanner: document.getElementById("extract-error-banner"),
    extractAutoscrollToggle: document.getElementById("extract-autoscroll-toggle"),
    extractCopyLogsBtn: document.getElementById("extract-copy-logs-btn"),
    extractLogOutput: document.getElementById("extract-log-output"),

    extractResultSection: document.getElementById("extract-result-section"),
    extractResultBadge: document.getElementById("extract-result-badge"),
    extractResultFilename: document.getElementById("extract-result-filename"),
    extractResultMeta: document.getElementById("extract-result-meta"),
    extractResultAudio: document.getElementById("extract-result-audio"),
    extractDownloadBtn: document.getElementById("extract-download-btn"),
    extractUseRefBtn: document.getElementById("extract-use-ref-btn"),
  };

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "0 B";
    const units = ["B", "KB", "MB", "GB"];
    const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
    const val = bytes / Math.pow(1024, idx);
    return `${val.toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
  }

  function switchMainTab(tab) {
    state.activeTab = tab === "extract" ? "extract" : "convert";
    const isConvert = state.activeTab === "convert";

    el.tabBtnConvert.classList.toggle("is-active", isConvert);
    el.tabBtnConvert.setAttribute("aria-selected", String(isConvert));
    el.tabBtnExtract.classList.toggle("is-active", !isConvert);
    el.tabBtnExtract.setAttribute("aria-selected", String(!isConvert));

    el.tabPanelConvert.classList.toggle("hidden", !isConvert);
    el.tabPanelExtract.classList.toggle("hidden", isConvert);
  }

  function renderServerStatus() {
    const map = {
      checking: ["status-pill--checking", "serverChecking"],
      online: ["status-pill--online", "serverOnline"],
      offline: ["status-pill--offline", "serverOffline"],
    };
    const [cls, key] = map[state.serverStatus] || map.checking;
    el.serverBadge.className = `status-pill ${cls}`;
    el.serverBadgeText.textContent = t(key);
  }

  function showFormError(msg, key = null) {
    state.formErrorKey = key;
    state.formErrorCustom = key ? null : msg || null;
    const text = key ? t(key) : msg;
    if (!text) {
      el.formError.classList.add("hidden");
      el.formError.textContent = "";
      return;
    }
    el.formError.textContent = text;
    el.formError.classList.remove("hidden");
  }

  function showExtractFormError(msg, key = null) {
    state.extractFormErrorKey = key;
    state.extractFormErrorCustom = key ? null : msg || null;
    const text = key ? t(key) : msg;
    if (!text) {
      el.extractFormError.classList.add("hidden");
      el.extractFormError.textContent = "";
      return;
    }
    el.extractFormError.textContent = text;
    el.extractFormError.classList.remove("hidden");
  }

  function getSelectedConverter() {
    const checked = document.querySelector('input[name="converter"]:checked');
    return checked ? checked.value : "seedvc";
  }

  function getSelectedExtractMode() {
    const checked = document.querySelector('input[name="extract_mode"]:checked');
    return checked ? checked.value : "audio";
  }

  function updateSubmitAvailability() {
    const ready = Boolean(state.videoFile && state.refFile) && !state.isSubmitting;
    el.submitBtn.disabled = !ready;
  }

  function updateExtractSubmitAvailability() {
    const ready = Boolean(state.extractFile) && !state.isExtracting;
    el.extractSubmitBtn.disabled = !ready;
  }

  function setSubmitting(submitting, labelKey = "btnStart") {
    state.isSubmitting = submitting;
    state.submitLabelKey = labelKey;
    el.btnSpinner.classList.toggle("hidden", !submitting);
    el.submitBtnText.textContent = t(labelKey);
    updateSubmitAvailability();
  }

  function setExtracting(extracting, labelKey = "btnExtractStart") {
    state.isExtracting = extracting;
    state.extractSubmitLabelKey = labelKey;
    el.extractBtnSpinner.classList.toggle("hidden", !extracting);
    el.extractSubmitBtnText.textContent = t(labelKey);
    updateExtractSubmitAvailability();
  }

  function localizeStageMessage(job) {
    const status = job.status || "queued";
    if (status === "queued") return t("stageQueued");
    if (status === "completed") return t("stageCompleted");
    if (status === "failed") {
      return t("stageFailed", { error: job.error || "" });
    }

    const stage = Number(job.stage) || 0;
    const done = Boolean(job.stage_done);
    if (stage === 2 && job.no_separate) {
      return t("stage2Skipped");
    }
    if (stage >= 1 && stage <= 4) {
      return t(`stage${stage}${done ? "Done" : "Running"}`);
    }
    return t("stageInit");
  }

  function localizeExtractStageMessage(job) {
    const status = job.status || "queued";
    if (status === "queued") return t("extractStageQueued");
    if (status === "completed") return t("extractStageCompleted");
    if (status === "failed") {
      return t("extractStageFailed", { error: job.error || "" });
    }

    const mode = job.mode === "vocals" ? "vocals" : "audio";
    const stage = Number(job.stage) || 0;
    const done = Boolean(job.stage_done);

    if (mode === "audio") {
      if (stage >= 1) {
        return t(done ? "extractAudioStage1Done" : "extractAudioStage1Running");
      }
      return t("extractStageInit");
    }

    if (stage === 1) {
      return t(done ? "extractVocalsStage1Done" : "extractVocalsStage1Running");
    }
    if (stage === 2) {
      return t(done ? "extractVocalsStage2Done" : "extractVocalsStage2Running");
    }
    return t("extractStageInit");
  }

  function localizeStatusBadge(status) {
    const keyMap = {
      queued: "statusQueued",
      running: "statusRunning",
      completed: "statusCompleted",
      failed: "statusFailed",
    };
    return t(keyMap[status] || "statusQueued");
  }

  function renderResultMeta(job) {
    if (!job) return;
    el.beforeMeta.textContent = job.video_filename || t("fallbackOriginalName");
    const parts = [
      job.converter === "seedvc"
        ? `Seed-VC · ${job.diffusion_steps} steps`
        : "Chatterbox VC",
    ];
    if (job.clean_ref) parts.push(t("metaCleanRef"));
    if (job.no_separate) parts.push(t("metaNoSeparate"));
    parts.push(`${job.elapsed_seconds ?? "-"}s`);
    el.afterMeta.textContent = parts.join(" · ");
  }

  function renderExtractResultMeta(job) {
    if (!job) return;
    const isVocals = job.mode === "vocals";
    el.extractResultBadge.textContent = t(isVocals ? "extractBadgeVocals" : "extractBadgeAudio");
    const stem = (job.video_filename || "extracted").replace(/\.[^.]+$/, "");
    el.extractResultFilename.textContent = `${stem}_${isVocals ? "vocals" : "audio"}.wav`;
    const modeLabel = t(isVocals ? "extractModeLabelVocals" : "extractModeLabelAudio");
    el.extractResultMeta.textContent = `${modeLabel} · ${job.elapsed_seconds ?? "-"}s`;
  }

  function applyLanguage(lang) {
    state.lang = lang === "en" ? "en" : "ko";
    saveLang(state.lang);

    document.documentElement.lang = state.lang;
    document.title = t("pageTitle");

    const isKo = state.lang === "ko";
    el.langKoBtn.classList.toggle("is-active", isKo);
    el.langKoBtn.setAttribute("aria-pressed", String(isKo));
    el.langEnBtn.classList.toggle("is-active", !isKo);
    el.langEnBtn.setAttribute("aria-pressed", String(!isKo));

    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.getAttribute("data-i18n");
      if (key) node.textContent = t(key);
    });

    document.querySelectorAll("[data-i18n-aria]").forEach((node) => {
      const key = node.getAttribute("data-i18n-aria");
      if (key) node.setAttribute("aria-label", t(key));
    });

    // Refresh dynamic controls & state-bound labels
    renderServerStatus();
    syncStepsUI(el.stepsInput.value);
    syncEngineUI();
    syncExtractModeUI();
    el.submitBtnText.textContent = t(state.submitLabelKey);
    el.extractSubmitBtnText.textContent = t(state.extractSubmitLabelKey);

    if (state.formErrorKey) {
      el.formError.textContent = t(state.formErrorKey);
    }
    if (state.extractFormErrorKey) {
      el.extractFormError.textContent = t(state.extractFormErrorKey);
    }

    if (state.lastJob) {
      renderJobProgress(state.lastJob);
      if (state.lastJob.status === "completed") {
        renderResultMeta(state.lastJob);
      }
    }

    if (state.lastExtractJob) {
      renderExtractProgress(state.lastExtractJob);
      if (state.lastExtractJob.status === "completed") {
        renderExtractResultMeta(state.lastExtractJob);
      }
    }
  }

  // Server health check
  async function checkServerHealth() {
    state.serverStatus = "checking";
    renderServerStatus();
    try {
      const res = await fetch("/api/health", { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      state.serverStatus = "online";
    } catch {
      state.serverStatus = "offline";
    }
    renderServerStatus();
  }

  // File selection & preview handlers (Tab 1)
  function setVideoFile(file) {
    if (!file) return;
    showFormError("");
    if (state.videoObjectUrl) URL.revokeObjectURL(state.videoObjectUrl);
    state.videoFile = file;
    state.videoObjectUrl = URL.createObjectURL(file);

    el.videoPreview.src = state.videoObjectUrl;
    el.videoFilename.textContent = file.name;
    el.videoFilesize.textContent = formatBytes(file.size);
    el.videoPlaceholder.classList.add("hidden");
    el.videoPreviewWrap.classList.remove("hidden");
    el.clearVideoBtn.classList.remove("hidden");
    el.videoDropzone.classList.add("has-file");
    updateSubmitAvailability();
  }

  function clearVideoFile() {
    if (state.videoObjectUrl) URL.revokeObjectURL(state.videoObjectUrl);
    state.videoFile = null;
    state.videoObjectUrl = null;
    el.videoInput.value = "";
    el.videoPreview.removeAttribute("src");
    el.videoPreview.load();
    el.videoPlaceholder.classList.remove("hidden");
    el.videoPreviewWrap.classList.add("hidden");
    el.clearVideoBtn.classList.add("hidden");
    el.videoDropzone.classList.remove("has-file");
    updateSubmitAvailability();
  }

  function setRefFile(file) {
    if (!file) return;
    showFormError("");
    if (state.refObjectUrl) URL.revokeObjectURL(state.refObjectUrl);
    state.refFile = file;
    state.refObjectUrl = URL.createObjectURL(file);

    el.refPreview.src = state.refObjectUrl;
    el.refFilename.textContent = file.name;
    el.refFilesize.textContent = formatBytes(file.size);
    el.refPlaceholder.classList.add("hidden");
    el.refPreviewWrap.classList.remove("hidden");
    el.clearRefBtn.classList.remove("hidden");
    el.refDropzone.classList.add("has-file");
    updateSubmitAvailability();
  }

  function clearRefFile() {
    if (state.refObjectUrl) URL.revokeObjectURL(state.refObjectUrl);
    state.refFile = null;
    state.refObjectUrl = null;
    el.refInput.value = "";
    el.refPreview.removeAttribute("src");
    el.refPreview.load();
    el.refPlaceholder.classList.remove("hidden");
    el.refPreviewWrap.classList.add("hidden");
    el.clearRefBtn.classList.add("hidden");
    el.refDropzone.classList.remove("has-file");
    updateSubmitAvailability();
  }

  // File selection & preview handlers (Tab 2: Extract)
  function isAudioFile(file) {
    if (file.type && file.type.startsWith("audio/")) return true;
    return /\.(wav|mp3|flac|m4a|ogg|aac|opus|wma|aiff?)$/i.test(file.name || "");
  }

  function setExtractFile(file) {
    if (!file) return;
    showExtractFormError("");
    if (state.extractObjectUrl) URL.revokeObjectURL(state.extractObjectUrl);
    state.extractFile = file;
    state.extractObjectUrl = URL.createObjectURL(file);

    const audioOnly = isAudioFile(file);
    if (audioOnly) {
      el.extractVideoPreview.classList.add("hidden");
      el.extractVideoPreview.removeAttribute("src");
      el.extractAudioPreview.src = state.extractObjectUrl;
      el.extractAudioPreview.classList.remove("hidden");
    } else {
      el.extractAudioPreview.classList.add("hidden");
      el.extractAudioPreview.removeAttribute("src");
      el.extractVideoPreview.src = state.extractObjectUrl;
      el.extractVideoPreview.classList.remove("hidden");
    }

    el.extractFilename.textContent = file.name;
    el.extractFilesize.textContent = formatBytes(file.size);
    el.extractPlaceholder.classList.add("hidden");
    el.extractPreviewWrap.classList.remove("hidden");
    el.clearExtractBtn.classList.remove("hidden");
    el.extractDropzone.classList.add("has-file");
    updateExtractSubmitAvailability();
  }

  function clearExtractFile() {
    if (state.extractObjectUrl) URL.revokeObjectURL(state.extractObjectUrl);
    state.extractFile = null;
    state.extractObjectUrl = null;
    el.extractInput.value = "";
    el.extractVideoPreview.removeAttribute("src");
    el.extractVideoPreview.load();
    el.extractVideoPreview.classList.add("hidden");
    el.extractAudioPreview.removeAttribute("src");
    el.extractAudioPreview.load();
    el.extractAudioPreview.classList.add("hidden");
    el.extractPlaceholder.classList.remove("hidden");
    el.extractPreviewWrap.classList.add("hidden");
    el.clearExtractBtn.classList.add("hidden");
    el.extractDropzone.classList.remove("has-file");
    updateExtractSubmitAvailability();
  }

  function bindDropzone(dropzone, input, onFile) {
    dropzone.addEventListener("click", (evt) => {
      if (evt.target.closest("video, audio")) return;
      input.click();
    });

    dropzone.addEventListener("keydown", (evt) => {
      if (evt.key === "Enter" || evt.key === " ") {
        evt.preventDefault();
        input.click();
      }
    });

    input.addEventListener("change", () => {
      if (input.files && input.files[0]) {
        onFile(input.files[0]);
      }
    });

    ["dragenter", "dragover"].forEach((eventName) => {
      dropzone.addEventListener(eventName, (evt) => {
        evt.preventDefault();
        evt.stopPropagation();
        dropzone.classList.add("is-dragover");
      });
    });

    ["dragleave", "dragend", "drop"].forEach((eventName) => {
      dropzone.addEventListener(eventName, (evt) => {
        evt.preventDefault();
        evt.stopPropagation();
        dropzone.classList.remove("is-dragover");
      });
    });

    dropzone.addEventListener("drop", (evt) => {
      const files = evt.dataTransfer && evt.dataTransfer.files;
      if (files && files[0]) {
        onFile(files[0]);
      }
    });
  }

  // Settings UI handlers
  function syncStepsUI(val) {
    const steps = Math.max(10, Math.min(30, Number(val) || 25));
    el.stepsInput.value = String(steps);
    el.stepsValue.textContent = t("stepsChip", { n: steps });
    el.presetChips.forEach((chip) => {
      chip.classList.toggle("is-active", Number(chip.dataset.steps) === steps);
    });
  }

  function syncEngineUI() {
    const engine = getSelectedConverter();
    const isSeedVC = engine === "seedvc";
    el.stepsGroup.classList.toggle("is-disabled", !isSeedVC);
    el.stepsNote.textContent = t(isSeedVC ? "stepsNoteSeedvc" : "stepsNoteChatterbox");
  }

  function syncExtractModeUI() {
    const mode = getSelectedExtractMode();
    const isVocals = mode === "vocals";
    el.extractDeviceGroup.classList.toggle("is-disabled", !isVocals);
    el.extractDeviceNote.textContent = t(
      isVocals ? "extractDeviceNoteVocals" : "extractDeviceNoteAudio"
    );
  }

  // Tab 1: Progress rendering
  function renderJobProgress(job) {
    state.lastJob = job;
    el.progressSection.classList.remove("hidden");

    const status = job.status || "queued";
    el.jobStatusBadge.className = `status-badge status-badge--${status}`;
    el.jobStatusBadge.textContent = localizeStatusBadge(status);
    el.stageMessage.textContent = localizeStageMessage(job);
    el.jobIdLabel.textContent = `JOB #${job.job_id}`;
    el.elapsedLabel.textContent =
      job.elapsed_seconds != null ? `${Number(job.elapsed_seconds).toFixed(1)}s` : "0.0s";

    const pct = Math.max(0, Math.min(100, Number(job.progress) || 0));
    el.progressFill.style.width = `${pct}%`;
    el.progressTrack.setAttribute("aria-valuenow", String(pct));

    const currentStage = Number(job.stage) || 0;
    const stageDone = Boolean(job.stage_done);
    el.stageSteps.forEach((stepEl) => {
      const idx = Number(stepEl.dataset.stage);
      stepEl.classList.remove("is-active", "is-done");
      if (status === "completed" || idx < currentStage || (idx === currentStage && stageDone)) {
        stepEl.classList.add("is-done");
      } else if (idx === currentStage && status === "running") {
        stepEl.classList.add("is-active");
      }
    });

    if (job.error) {
      el.jobErrorBanner.textContent = job.error;
      el.jobErrorBanner.classList.remove("hidden");
    } else {
      el.jobErrorBanner.classList.add("hidden");
    }

    const logText =
      Array.isArray(job.logs) && job.logs.length > 0 ? job.logs.join("\n") : t("logWaiting");
    el.logOutput.textContent = logText;
    if (el.autoscrollToggle.checked) {
      el.logOutput.scrollTop = el.logOutput.scrollHeight;
    }
  }

  function showComparisonResult(job) {
    el.resultSection.classList.remove("hidden");
    const bust = `?t=${Date.now()}`;
    el.beforeVideo.src = `${job.original_url}${bust}`;
    el.afterVideo.src = `${job.result_url}${bust}`;
    el.downloadBtn.href = `${job.result_url}?download=1`;

    renderResultMeta(job);
    applyAudioFocus(state.audioFocus);
    applyCompareViewMode(state.viewMode);
    el.resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function stopPolling() {
    if (state.pollTimer) {
      clearTimeout(state.pollTimer);
      state.pollTimer = null;
    }
  }

  async function pollJob(jobId) {
    stopPolling();
    try {
      const res = await fetch(`/api/jobs/${encodeURIComponent(jobId)}`, { cache: "no-store" });
      if (!res.ok) throw new Error(t("errPollFailed", { status: res.status }));
      const job = await res.json();
      renderJobProgress(job);

      if (job.status === "completed") {
        setSubmitting(false, "btnStart");
        showComparisonResult(job);
        return;
      }
      if (job.status === "failed") {
        setSubmitting(false, "btnRetry");
        return;
      }

      state.pollTimer = setTimeout(() => pollJob(jobId), POLL_INTERVAL_MS);
    } catch (err) {
      el.jobErrorBanner.textContent = err instanceof Error ? err.message : String(err);
      el.jobErrorBanner.classList.remove("hidden");
      setSubmitting(false, "btnStart");
    }
  }

  // Tab 1: Submit conversion form
  async function handleFormSubmit(evt) {
    evt.preventDefault();
    showFormError("");

    if (!state.videoFile || !state.refFile) {
      showFormError("", "errMissingFiles");
      return;
    }

    stopPolling();
    el.resultSection.classList.add("hidden");
    el.beforeVideo.pause();
    el.afterVideo.pause();

    const formData = new FormData();
    formData.append("video", state.videoFile);
    formData.append("ref", state.refFile);
    formData.append("converter", getSelectedConverter());
    formData.append("diffusion_steps", el.stepsInput.value);
    formData.append("device", el.deviceSelect.value);
    formData.append("clean_ref", String(el.cleanRefCheckbox.checked));
    formData.append("no_separate", String(el.noSeparateCheckbox.checked));

    setSubmitting(true, "btnUploading");

    try {
      const res = await fetch("/api/convert", {
        method: "POST",
        body: formData,
      });

      const payload = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(payload.detail || t("errRequestFailed", { status: res.status }));
      }

      state.activeJobId = payload.job_id;
      setSubmitting(true, "btnRunning");
      renderJobProgress(payload);
      el.progressSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
      pollJob(payload.job_id);
    } catch (err) {
      showFormError(err instanceof Error ? err.message : String(err));
      setSubmitting(false, "btnStart");
    }
  }

  // Tab 2: Extract Progress & Polling
  function renderExtractProgress(job) {
    state.lastExtractJob = job;
    el.extractProgressSection.classList.remove("hidden");

    const status = job.status || "queued";
    const isVocals = job.mode === "vocals";
    el.extractStep2.classList.toggle("hidden", !isVocals);
    el.extractStageStepper.classList.toggle("is-single-step", !isVocals);

    el.extractStatusBadge.className = `status-badge status-badge--${status}`;
    el.extractStatusBadge.textContent = localizeStatusBadge(status);
    el.extractStageMessage.textContent = localizeExtractStageMessage(job);
    el.extractJobIdLabel.textContent = `EXT #${job.job_id}`;
    el.extractElapsedLabel.textContent =
      job.elapsed_seconds != null ? `${Number(job.elapsed_seconds).toFixed(1)}s` : "0.0s";

    const pct = Math.max(0, Math.min(100, Number(job.progress) || 0));
    el.extractProgressFill.style.width = `${pct}%`;
    el.extractProgressTrack.setAttribute("aria-valuenow", String(pct));

    const currentStage = Number(job.stage) || 0;
    const stageDone = Boolean(job.stage_done);
    el.extractStageSteps.forEach((stepEl) => {
      const idx = Number(stepEl.dataset.extractStage);
      stepEl.classList.remove("is-active", "is-done");
      if (status === "completed" || idx < currentStage || (idx === currentStage && stageDone)) {
        stepEl.classList.add("is-done");
      } else if (idx === currentStage && status === "running") {
        stepEl.classList.add("is-active");
      }
    });

    if (job.error) {
      el.extractErrorBanner.textContent = job.error;
      el.extractErrorBanner.classList.remove("hidden");
    } else {
      el.extractErrorBanner.classList.add("hidden");
    }

    const logText =
      Array.isArray(job.logs) && job.logs.length > 0 ? job.logs.join("\n") : t("logWaiting");
    el.extractLogOutput.textContent = logText;
    if (el.extractAutoscrollToggle.checked) {
      el.extractLogOutput.scrollTop = el.extractLogOutput.scrollHeight;
    }
  }

  function showExtractResult(job) {
    el.extractResultSection.classList.remove("hidden");
    const bust = `?t=${Date.now()}`;
    el.extractResultAudio.src = `${job.result_url}${bust}`;
    el.extractDownloadBtn.href = job.download_url || `${job.result_url}?download=1`;
    renderExtractResultMeta(job);
    el.extractResultSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function stopExtractPolling() {
    if (state.extractPollTimer) {
      clearTimeout(state.extractPollTimer);
      state.extractPollTimer = null;
    }
  }

  async function pollExtractJob(jobId) {
    stopExtractPolling();
    try {
      const res = await fetch(`/api/extract/${encodeURIComponent(jobId)}`, { cache: "no-store" });
      if (!res.ok) throw new Error(t("errPollFailed", { status: res.status }));
      const job = await res.json();
      renderExtractProgress(job);

      if (job.status === "completed") {
        setExtracting(false, "btnExtractStart");
        showExtractResult(job);
        return;
      }
      if (job.status === "failed") {
        setExtracting(false, "btnRetry");
        return;
      }

      state.extractPollTimer = setTimeout(() => pollExtractJob(jobId), POLL_INTERVAL_MS);
    } catch (err) {
      el.extractErrorBanner.textContent = err instanceof Error ? err.message : String(err);
      el.extractErrorBanner.classList.remove("hidden");
      setExtracting(false, "btnExtractStart");
    }
  }

  async function handleExtractSubmit(evt) {
    evt.preventDefault();
    showExtractFormError("");

    if (!state.extractFile) {
      showExtractFormError("", "errExtractMissingFile");
      return;
    }

    stopExtractPolling();
    el.extractResultSection.classList.add("hidden");
    el.extractResultAudio.pause();

    const formData = new FormData();
    formData.append("video", state.extractFile);
    formData.append("mode", getSelectedExtractMode());
    formData.append("device", el.extractDeviceSelect.value);

    setExtracting(true, "btnExtractUploading");

    try {
      const res = await fetch("/api/extract", {
        method: "POST",
        body: formData,
      });

      const payload = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(payload.detail || t("errRequestFailed", { status: res.status }));
      }

      state.activeExtractJobId = payload.job_id;
      setExtracting(true, "btnExtractRunning");
      renderExtractProgress(payload);
      el.extractProgressSection.scrollIntoView({ behavior: "smooth", block: "nearest" });
      pollExtractJob(payload.job_id);
    } catch (err) {
      showExtractFormError(err instanceof Error ? err.message : String(err));
      setExtracting(false, "btnExtractStart");
    }
  }

  async function handleUseExtractedAsRef() {
    const job = state.lastExtractJob;
    if (!job || !job.result_url) return;

    const btn = el.extractUseRefBtn;
    btn.disabled = true;
    btn.textContent = t("btnUseAsRefLoading");
    try {
      const res = await fetch(job.result_url, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const blob = await res.blob();
      const stem = (job.video_filename || "extracted").replace(/\.[^.]+$/, "");
      const suffix = job.mode === "vocals" ? "vocals" : "audio";
      const file = new File([blob], `${stem}_${suffix}.wav`, { type: "audio/wav" });
      setRefFile(file);
      btn.textContent = t("btnUseAsRefApplied");
      setTimeout(() => {
        btn.textContent = t("btnUseAsRef");
        btn.disabled = false;
      }, 1200);
      switchMainTab("convert");
    } catch (err) {
      showExtractFormError(err instanceof Error ? err.message : String(err));
      btn.textContent = t("btnUseAsRef");
      btn.disabled = false;
    }
  }

  // Before / After Comparison Controls
  function applyAudioFocus(target) {
    state.audioFocus = target;
    el.focusBeforeBtn.classList.toggle("is-active", target === "before");
    el.focusAfterBtn.classList.toggle("is-active", target === "after");
    if (state.viewMode === "side") {
      el.beforeVideo.muted = target !== "before";
      el.afterVideo.muted = target !== "after";
    }
  }

  function applyCompareViewMode(mode) {
    state.viewMode = mode;
    const isSide = mode === "side";

    el.viewSideBtn.classList.toggle("is-active", isSide);
    el.viewSideBtn.setAttribute("aria-selected", String(isSide));
    el.viewTabBtn.classList.toggle("is-active", !isSide);
    el.viewTabBtn.setAttribute("aria-selected", String(!isSide));

    el.syncToolbar.classList.toggle("hidden", !isSide);
    el.abTabBar.classList.toggle("hidden", isSide);
    el.compareGrid.classList.toggle("is-single", !isSide);

    if (isSide) {
      el.beforeCard.classList.remove("hidden");
      el.afterCard.classList.remove("hidden");
      applyAudioFocus(state.audioFocus);
    } else {
      el.beforeVideo.muted = false;
      el.afterVideo.muted = false;
      applyAbTab(state.activeAbTab);
    }
  }

  function applyAbTab(tab) {
    const prevVideo = tab === "after" ? el.beforeVideo : el.afterVideo;
    const nextVideo = tab === "after" ? el.afterVideo : el.beforeVideo;
    const wasPlaying = !prevVideo.paused;
    const currentTime = prevVideo.currentTime || 0;

    prevVideo.pause();
    state.activeAbTab = tab;

    el.abShowBefore.classList.toggle("is-active", tab === "before");
    el.abShowAfter.classList.toggle("is-active", tab === "after");
    el.beforeCard.classList.toggle("hidden", tab !== "before");
    el.afterCard.classList.toggle("hidden", tab !== "after");

    if (Number.isFinite(currentTime) && nextVideo.readyState >= 1) {
      nextVideo.currentTime = Math.min(currentTime, nextVideo.duration || currentTime);
    }
    if (wasPlaying) {
      nextVideo.play().catch(() => {});
    }
  }

  function bindCopyLogs(button, outputEl) {
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(outputEl.textContent || "");
        button.textContent = t("btnCopied");
        setTimeout(() => {
          button.textContent = t("btnCopyLogs");
        }, 1400);
      } catch {
        button.textContent = t("btnCopyFailed");
      }
    });
  }

  // Event Wiring
  el.langKoBtn.addEventListener("click", () => applyLanguage("ko"));
  el.langEnBtn.addEventListener("click", () => applyLanguage("en"));

  el.tabBtnConvert.addEventListener("click", () => switchMainTab("convert"));
  el.tabBtnExtract.addEventListener("click", () => switchMainTab("extract"));

  // Tab 1 events
  bindDropzone(el.videoDropzone, el.videoInput, setVideoFile);
  bindDropzone(el.refDropzone, el.refInput, setRefFile);
  el.clearVideoBtn.addEventListener("click", clearVideoFile);
  el.clearRefBtn.addEventListener("click", clearRefFile);

  el.engineRadios.forEach((radio) => radio.addEventListener("change", syncEngineUI));
  el.stepsInput.addEventListener("input", () => syncStepsUI(el.stepsInput.value));
  el.presetChips.forEach((chip) => {
    chip.addEventListener("click", () => syncStepsUI(chip.dataset.steps));
  });

  el.convertForm.addEventListener("submit", handleFormSubmit);
  bindCopyLogs(el.copyLogsBtn, el.logOutput);

  el.viewSideBtn.addEventListener("click", () => applyCompareViewMode("side"));
  el.viewTabBtn.addEventListener("click", () => applyCompareViewMode("tab"));
  el.abShowBefore.addEventListener("click", () => applyAbTab("before"));
  el.abShowAfter.addEventListener("click", () => applyAbTab("after"));
  el.focusBeforeBtn.addEventListener("click", () => applyAudioFocus("before"));
  el.focusAfterBtn.addEventListener("click", () => applyAudioFocus("after"));

  el.syncPlayBtn.addEventListener("click", () => {
    const tNow = el.afterVideo.currentTime || 0;
    if (el.beforeVideo.readyState >= 1) {
      el.beforeVideo.currentTime = Math.min(tNow, el.beforeVideo.duration || tNow);
    }
    applyAudioFocus(state.audioFocus);
    el.beforeVideo.play().catch(() => {});
    el.afterVideo.play().catch(() => {});
  });

  el.syncPauseBtn.addEventListener("click", () => {
    el.beforeVideo.pause();
    el.afterVideo.pause();
  });

  el.syncRestartBtn.addEventListener("click", () => {
    el.beforeVideo.currentTime = 0;
    el.afterVideo.currentTime = 0;
    applyAudioFocus(state.audioFocus);
    el.beforeVideo.play().catch(() => {});
    el.afterVideo.play().catch(() => {});
  });

  // Tab 2 events
  bindDropzone(el.extractDropzone, el.extractInput, setExtractFile);
  el.clearExtractBtn.addEventListener("click", clearExtractFile);
  el.extractModeRadios.forEach((radio) => radio.addEventListener("change", syncExtractModeUI));
  el.extractForm.addEventListener("submit", handleExtractSubmit);
  bindCopyLogs(el.extractCopyLogsBtn, el.extractLogOutput);
  el.extractUseRefBtn.addEventListener("click", handleUseExtractedAsRef);

  // Init
  switchMainTab("convert");
  applyLanguage(state.lang);
  updateSubmitAvailability();
  updateExtractSubmitAvailability();
  checkServerHealth();
})();
