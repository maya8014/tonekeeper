(() => {
  "use strict";

  const POLL_INTERVAL_MS = 1500;
  const LANG_STORAGE_KEY = "tonekeeper_lang";

  // Lightweight KO / EN i18n dictionary
  const TRANSLATIONS = {
    ko: {
      pageTitle: "ToneKeeper Studio — AI 비디오 목소리 톤 일관화",
      brandSubtitle: "로컬 AI 비디오 목소리 톤 일관화 스튜디오",
      serverChecking: "서버 연결 확인 중...",
      serverOnline: "서버 연결됨",
      serverOffline: "서버 연결 불가",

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
      statusRunning: "변환 중",
      statusCompleted: "완료",
      statusFailed: "실패",

      stagePreparing: "작업을 준비하는 중...",
      stageQueued: "변환 대기열에 등록되었습니다...",
      stageInit: "파이프라인 초기화 중...",
      stage1Running: "[1/4] 오디오 추출 중 (FFmpeg -> 44.1kHz WAV)...",
      stage1Done: "[1/4] 오디오 추출 완료",
      stage2Running: "[2/4] 보컬 / 배경음 분리 중 (Demucs)...",
      stage2Done: "[2/4] 보컬 / 배경음 분리 완료",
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
    },
    en: {
      pageTitle: "ToneKeeper Studio — Local AI Video Voice Tone Consistency",
      brandSubtitle: "Local AI Video Voice Tone Consistency Studio",
      serverChecking: "Checking server...",
      serverOnline: "Server Connected",
      serverOffline: "Server Offline",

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
    serverStatus: "checking", // "checking" | "online" | "offline"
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
    progressTrack: document.querySelector(".progress-track"),
    progressFill: document.getElementById("progress-fill"),
    stageSteps: document.querySelectorAll(".stage-step"),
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
  };

  function formatBytes(bytes) {
    if (!Number.isFinite(bytes) || bytes <= 0) return "0 B";
    const units = ["B", "KB", "MB", "GB"];
    const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
    const val = bytes / Math.pow(1024, idx);
    return `${val.toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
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

  function getSelectedConverter() {
    const checked = document.querySelector('input[name="converter"]:checked');
    return checked ? checked.value : "seedvc";
  }

  function updateSubmitAvailability() {
    const ready = Boolean(state.videoFile && state.refFile) && !state.isSubmitting;
    el.submitBtn.disabled = !ready;
  }

  function setSubmitting(submitting, labelKey = "btnStart") {
    state.isSubmitting = submitting;
    state.submitLabelKey = labelKey;
    el.btnSpinner.classList.toggle("hidden", !submitting);
    el.submitBtnText.textContent = t(labelKey);
    updateSubmitAvailability();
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
    if (stage >= 1 && stage <= 4) {
      return t(`stage${stage}${done ? "Done" : "Running"}`);
    }
    return t("stageInit");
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
    const engineLabel =
      job.converter === "seedvc"
        ? `Seed-VC · ${job.diffusion_steps} steps`
        : "Chatterbox VC";
    el.afterMeta.textContent = `${engineLabel} · ${job.elapsed_seconds ?? "-"}s`;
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
    el.submitBtnText.textContent = t(state.submitLabelKey);

    if (state.formErrorKey) {
      el.formError.textContent = t(state.formErrorKey);
    }

    if (state.lastJob) {
      renderJobProgress(state.lastJob);
      if (state.lastJob.status === "completed") {
        renderResultMeta(state.lastJob);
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

  // File selection & preview handlers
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

  // Progress rendering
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

  // Submit form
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

  // Event Wiring
  el.langKoBtn.addEventListener("click", () => applyLanguage("ko"));
  el.langEnBtn.addEventListener("click", () => applyLanguage("en"));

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

  el.copyLogsBtn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(el.logOutput.textContent || "");
      el.copyLogsBtn.textContent = t("btnCopied");
      setTimeout(() => {
        el.copyLogsBtn.textContent = t("btnCopyLogs");
      }, 1400);
    } catch {
      el.copyLogsBtn.textContent = t("btnCopyFailed");
    }
  });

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

  // Init
  applyLanguage(state.lang);
  updateSubmitAvailability();
  checkServerHealth();
})();
