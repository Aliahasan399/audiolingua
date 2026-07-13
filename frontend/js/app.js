/* ===== AudioLingua - Application Logic v2 ===== */
'use strict';

// ─── State ──────────────────────────────────────────────────────────────────
let selectedFile = null;
let currentTaskId = null;
let currentMode = 'translate';
let clonedVoices = [];
let isVideoFile = false;

const VIDEO_EXTS = /\.(mp4|mkv|avi|mov|webm|m4v|mpg|mpeg|3gp)$/i;

const API_BASE = '';

const SESSION_ID = localStorage.getItem('als') || (() => { const id = crypto.randomUUID(); localStorage.setItem('als', id); return id; })();
function apiFetch(url, opts = {}) {
  opts.headers = opts.headers || {};
  opts.headers['X-Session-Id'] = SESSION_ID;
  return fetch(url, opts);
}

// ─── DOM References — Translate Mode ─────────────────────────────────────────
const uploadZone          = document.getElementById('uploadZone');
const fileInput           = document.getElementById('fileInput');
const fileInfo            = document.getElementById('fileInfo');
const sourceLang          = document.getElementById('sourceLang');
const targetLangTranslate = document.getElementById('targetLangTranslate');
const voiceSelectTranslate = document.getElementById('voiceSelectTranslate');
const emotionSelectTranslate = document.getElementById('emotionSelectTranslate');
const translateBtn        = document.getElementById('translateBtn');

// ─── DOM References — TTS Mode ──────────────────────────────────────────────
const ttsTextarea   = document.getElementById('ttsTextarea');
const charCount     = document.getElementById('charCount');
const targetLangTTS = document.getElementById('targetLangTTS');
const voiceSelectTTS = document.getElementById('voiceSelectTTS');
const emotionSelectTTS = document.getElementById('emotionSelectTTS');
const ttsBtn        = document.getElementById('ttsBtn');
const ttsErrorMsg   = document.getElementById('ttsErrorMsg');

// ─── DOM References — Voice Clone Mode ──────────────────────────────────────
const cloneUploadZone     = document.getElementById('cloneUploadZone');
const cloneFileInput      = document.getElementById('cloneFileInput');
const cloneFileInfo       = document.getElementById('cloneFileInfo');
const cloneName           = document.getElementById('cloneName');
const cloneLang           = document.getElementById('cloneLang');
const cloneRegisterBtn    = document.getElementById('cloneRegisterBtn');
const cloneErrorMsg       = document.getElementById('cloneErrorMsg');
const cloneProgress       = document.getElementById('cloneProgress');
const cloneProgressText   = document.getElementById('cloneProgressText');
const cloneSuccess        = document.getElementById('cloneSuccess');
const cloneSuccessTitle   = document.getElementById('cloneSuccessTitle');
const cloneSuccessSub     = document.getElementById('cloneSuccessSub');
const cloneVoicesSection  = document.getElementById('cloneVoicesSection');
const cloneVoiceList      = document.getElementById('cloneVoiceList');

// ─── DOM References — Emotion Curve Mode ────────────────────────────────────
const emotionCurveTextarea   = document.getElementById('emotionCurveTextarea');
const emotionCurveCharCount  = document.getElementById('emotionCurveCharCount');
const voiceSelectEmotionCurve = document.getElementById('voiceSelectEmotionCurve');
const emotionCurveLang        = document.getElementById('emotionCurveLang');
const emotionCurveBtn        = document.getElementById('emotionCurveBtn');
const emotionCurveErrorMsg   = document.getElementById('emotionCurveErrorMsg');
const emotionSegmentsContainer = document.getElementById('emotionSegmentsContainer');

// ─── DOM References — Podcast Studio Mode ───────────────────────────────────
const podcastTopic       = document.getElementById('podcastTopic');
const podcastHostVoice   = document.getElementById('podcastHostVoice');
const podcastGuestVoice  = document.getElementById('podcastGuestVoice');
const podcastFormat      = document.getElementById('podcastFormat');
const podcastTurns       = document.getElementById('podcastTurns');
const podcastTurnsValue  = document.getElementById('podcastTurnsValue');
const podcastBtn         = document.getElementById('podcastBtn');
const podcastErrorMsg    = document.getElementById('podcastErrorMsg');
const podcastLang        = document.getElementById('podcastLang');

// ─── DOM References — Voice Dialogue Mode ───────────────────────────────────
const dialogueMessages    = document.getElementById('dialogueMessages');
const voiceSelectDialogue = document.getElementById('voiceSelectDialogue');
const dialogueInput       = document.getElementById('dialogueInput');
const dialogueSendBtn     = document.getElementById('dialogueSendBtn');
const dialogueErrorMsg    = document.getElementById('dialogueErrorMsg');
const dialogueLang        = document.getElementById('dialogueLang');
const dialoguePersonality = document.getElementById('dialoguePersonality');

// ─── DOM References — Video Dubbing Mode ────────────────────────────────────
const dubbingUploadZone    = document.getElementById('dubbingUploadZone');
const dubbingFileInput     = document.getElementById('dubbingFileInput');
const dubbingFileInfo      = document.getElementById('dubbingFileInfo');
const dubbingSourceLang    = document.getElementById('dubbingSourceLang');
const dubbingTargetLang    = document.getElementById('dubbingTargetLang');
const voiceSelectDubbing   = document.getElementById('voiceSelectDubbing');
const dubbingBtn           = document.getElementById('dubbingBtn');
const dubbingErrorMsg      = document.getElementById('dubbingErrorMsg');

// ─── DOM References — Emotion STT Mode ──────────────────────────────────────
const emotionSttUploadZone  = document.getElementById('emotionSttUploadZone');
const emotionSttFileInput   = document.getElementById('emotionSttFileInput');
const emotionSttFileInfo    = document.getElementById('emotionSttFileInfo');
const emotionSttBtn         = document.getElementById('emotionSttBtn');
const emotionSttErrorMsg    = document.getElementById('emotionSttErrorMsg');
const emotionSttResult      = document.getElementById('emotionSttResult');
const emotionSttText        = document.getElementById('emotionSttText');
const emotionBreakdown      = document.getElementById('emotionBreakdown');

// ─── DOM References — Audio Face Swap Mode ──────────────────────────────────
const faceSwapRefZone     = document.getElementById('faceSwapRefZone');
const faceSwapRefInput    = document.getElementById('faceSwapRefInput');
const faceSwapRefInfo     = document.getElementById('faceSwapRefInfo');
const faceSwapContentZone  = document.getElementById('faceSwapContentZone');
const faceSwapContentInput = document.getElementById('faceSwapContentInput');
const faceSwapContentInfo  = document.getElementById('faceSwapContentInfo');
const faceSwapBtn          = document.getElementById('faceSwapBtn');
const faceSwapErrorMsg     = document.getElementById('faceSwapErrorMsg');

// ─── DOM References — Shared ─────────────────────────────────────────────────
const modeTabs       = document.getElementById('modeTabs');
const translateMode  = document.getElementById('translateMode');
const ttsMode        = document.getElementById('ttsMode');
const cloneMode      = document.getElementById('cloneMode');
const emotionCurveMode = document.getElementById('emotionCurveMode');
const podcastMode    = document.getElementById('podcastMode');
const dialogueMode   = document.getElementById('dialogueMode');
const dubbingMode    = document.getElementById('dubbingMode');
const emotionSttMode = document.getElementById('emotionSttMode');
const faceSwapMode   = document.getElementById('faceSwapMode');
const progressSection = document.getElementById('progressSection');
const progressTitle   = document.getElementById('progressTitle');
const progressBar     = document.getElementById('progressBar');
const progressText    = document.getElementById('progressText');
const resultSection   = document.getElementById('resultSection');
const resultTitle     = document.getElementById('resultTitle');
const audioPlayer     = document.getElementById('audioPlayer');
const videoPlayer     = document.getElementById('videoPlayer');
const downloadBtn     = document.getElementById('downloadBtn');
const downloadLabel   = document.getElementById('downloadLabel');
const errorMsg        = document.getElementById('errorMsg');

// ─── Mode panel map ─────────────────────────────────────────────────────────
const modePanels = {
  'translate': translateMode,
  'tts': ttsMode,
  'clone': cloneMode,
  'emotion-curve': emotionCurveMode,
  'podcast': podcastMode,
  'dialogue': dialogueMode,
  'dubbing': dubbingMode,
  'emotion-stt': emotionSttMode,
  'face-swap': faceSwapMode,
};

// ─── Error message map ──────────────────────────────────────────────────────
const errorElements = {
  'translate': errorMsg,
  'tts': ttsErrorMsg,
  'clone': cloneErrorMsg,
  'emotion-curve': emotionCurveErrorMsg,
  'podcast': podcastErrorMsg,
  'dialogue': dialogueErrorMsg,
  'dubbing': dubbingErrorMsg,
  'emotion-stt': emotionSttErrorMsg,
  'face-swap': faceSwapErrorMsg,
};

// ─── Toast Notification System ──────────────────────────────────────────────
const toastContainer = document.getElementById('toastContainer');

function showToast(message, type = 'error', duration = 6000) {
  if (!toastContainer) return;
  const icons = { error: '❌', success: '✅', info: 'ℹ️', warning: '⚠️' };
  const icon = icons[type] || 'ℹ️';
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.innerHTML = `
    <span class="toast-icon">${icon}</span>
    <span class="toast-content">${message}</span>
    <button class="toast-close" aria-label="Close">✕</button>
  `;
  toast.querySelector('.toast-close').addEventListener('click', () => {
    toast.style.animation = 'toastOut 0.3s ease-in forwards';
    setTimeout(() => toast.remove(), 300);
  });
  toastContainer.appendChild(toast);
  setTimeout(() => {
    if (toast.parentNode) {
      toast.style.animation = 'toastOut 0.3s ease-in forwards';
      setTimeout(() => toast.remove(), 300);
    }
  }, duration);
}

// ─── Button Ripple Effect ───────────────────────────────────────────────────
document.addEventListener('click', function(e) {
  const btn = e.target.closest('.btn');
  if (!btn) return;
  const ripple = document.createElement('span');
  ripple.className = 'ripple';
  const rect = btn.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  ripple.style.width = ripple.style.height = size + 'px';
  ripple.style.left = (e.clientX - rect.left - size / 2) + 'px';
  ripple.style.top = (e.clientY - rect.top - size / 2) + 'px';
  btn.appendChild(ripple);
  ripple.addEventListener('animationend', () => ripple.remove());
});

// ─── Language Data ──────────────────────────────────────────────────────────
const LANGUAGES = {
  auto: { name: 'Auto-detect', flag: '🌐' },
  en:   { name: 'English',     flag: '🇬🇧' },
  es:   { name: 'Spanish',     flag: '🇪🇸' },
  fr:   { name: 'French',      flag: '🇫🇷' },
  de:   { name: 'German',      flag: '🇩🇪' },
  it:   { name: 'Italian',     flag: '🇮🇹' },
  pt:   { name: 'Portuguese',  flag: '🇵🇹' },
  ru:   { name: 'Russian',     flag: '🇷🇺' },
  ja:   { name: 'Japanese',    flag: '🇯🇵' },
  ko:   { name: 'Korean',      flag: '🇰🇷' },
  zh:   { name: 'Chinese',     flag: '🇨🇳' },
  ar:   { name: 'Arabic',      flag: '🇸🇦' },
  hi:   { name: 'Hindi',       flag: '🇮🇳' },
  bn:   { name: 'Bengali',     flag: '🇧🇩' },
  tr:   { name: 'Turkish',     flag: '🇹🇷' },
  nl:   { name: 'Dutch',       flag: '🇳🇱' },
  pl:   { name: 'Polish',      flag: '🇵🇱' },
  sv:   { name: 'Swedish',     flag: '🇸🇪' },
  th:   { name: 'Thai',        flag: '🇹🇭' },
  vi:   { name: 'Vietnamese',  flag: '🇻🇳' },
  id:   { name: 'Indonesian',  flag: '🇮🇩' },
  ms:   { name: 'Malay',       flag: '🇲🇾' },
  ro:   { name: 'Romanian',    flag: '🇷🇴' },
  cs:   { name: 'Czech',       flag: '🇨🇿' },
  hu:   { name: 'Hungarian',   flag: '🇭🇺' },
  uk:   { name: 'Ukrainian',   flag: '🇺🇦' },
  el:   { name: 'Greek',       flag: '🇬🇷' },
  he:   { name: 'Hebrew',      flag: '🇮🇱' },
  da:   { name: 'Danish',      flag: '🇩🇰' },
  fi:   { name: 'Finnish',     flag: '🇫🇮' },
};

function populateSelect(sel, options, selected) {
  sel.innerHTML = '';
  for (const [val, info] of Object.entries(options)) {
    const opt = document.createElement('option');
    opt.value = val;
    opt.textContent = `${info.flag} ${info.name}`;
    if (val === selected) opt.selected = true;
    sel.appendChild(opt);
  }
}

populateSelect(sourceLang, LANGUAGES, 'auto');

const targetOptions = { ...LANGUAGES };
delete targetOptions.auto;
populateSelect(targetLangTranslate, targetOptions, 'es');
populateSelect(targetLangTTS, targetOptions, 'en');

// Clone language select — only 6 languages supported by OpenVoice V2
const CLONE_LANGUAGES = {
  en: {name:'English', flag:'🇬🇧'},
  es: {name:'Spanish', flag:'🇪🇸'},
  fr: {name:'French',  flag:'🇫🇷'},
  zh: {name:'Chinese', flag:'🇨🇳'},
  ja: {name:'Japanese',flag:'🇯🇵'},
  ko: {name:'Korean',  flag:'🇰🇷'},
};
populateSelect(cloneLang, CLONE_LANGUAGES, 'en');

// Dubbing language selects
populateSelect(dubbingSourceLang, LANGUAGES, 'auto');
populateSelect(dubbingTargetLang, targetOptions, 'es');

// Podcast language select
populateSelect(podcastLang, targetOptions, 'en');

// Dialogue language select
populateSelect(dialogueLang, targetOptions, 'en');

// Emotion Curve language select
populateSelect(emotionCurveLang, targetOptions, 'en');

// ─── Voice Data ─────────────────────────────────────────────────────────────
let VOICES = [];

async function loadVoices() {
  try {
    const r = await apiFetch(API_BASE + '/api/voices');
    if (r.ok) {
      const data = await r.json();
      VOICES = (data.voices || []).map(v => ({
        key: v.key,
        name: v.name,
        group: v.category === 'effect' ? 'effect' : 'natural'
      }));
    }
  } catch (_) {}
  // Fallback: if fetch failed, VOICES stays empty but populateVoiceSelect
  // will render nothing — better than stale data.
}

// Kick off voice load immediately
loadVoices();

// ─── Emotion Data ──────────────────────────────────────────────────────────
const EMOTIONS = [
  { key: 'neutral',      name: '😐 Neutral',        icon: '😐' },
  { key: 'excited',      name: '🎉 Excited',        icon: '🎉' },
  { key: 'professional', name: '💼 Professional',   icon: '💼' },
  { key: 'empathetic',   name: '💛 Empathetic',     icon: '💛' },
  { key: 'whispering',   name: '🤫 Whispering',     icon: '🤫' },
];

function populateEmotionSelect(sel) {
  sel.innerHTML = '';
  for (const e of EMOTIONS) {
    const opt = document.createElement('option');
    opt.value = e.key;
    opt.textContent = e.name;
    if (e.key === 'neutral') opt.selected = true;
    sel.appendChild(opt);
  }
}

function populateVoiceSelect(sel, includeCloned) {
  sel.innerHTML = '';

  // Natural voices group
  const natGroup = document.createElement('optgroup');
  natGroup.label = '🎙️ Natural Voices';
  for (const v of VOICES) {
    if (v.group !== 'natural') continue;
    const opt = document.createElement('option');
    opt.value = v.key;
    opt.textContent = v.name;
    if (v.key === 'default') opt.selected = true;
    natGroup.appendChild(opt);
  }
  sel.appendChild(natGroup);

  // Effect voices group
  const effGroup = document.createElement('optgroup');
  effGroup.label = '⚡ Effect Voices';
  for (const v of VOICES) {
    if (v.group !== 'effect') continue;
    const opt = document.createElement('option');
    opt.value = v.key;
    opt.textContent = v.name;
    effGroup.appendChild(opt);
  }
  sel.appendChild(effGroup);

  // Cloned voices group (if requested)
  if (includeCloned && clonedVoices.length > 0) {
    const cloneGroup = document.createElement('optgroup');
    cloneGroup.label = '🧬 Cloned Voices';
    for (const v of clonedVoices) {
      const opt = document.createElement('option');
      opt.value = 'clone_' + v.id;
      opt.textContent = '🧬 ' + v.name;
      cloneGroup.appendChild(opt);
    }
    sel.appendChild(cloneGroup);
  }
}

// ─── Tab Switching ──────────────────────────────────────────────────────────
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    const mode = tab.dataset.mode;
    if (mode === currentMode) return;

    resultSection.style.display = 'none';
    progressSection.style.display = 'none';

    // Hide all error messages
    Object.values(errorElements).forEach(el => { if (el) el.style.display = 'none'; });

    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');

    // Hide all mode panels with slide-out, show the active one
    Object.values(modePanels).forEach(p => { if (p) {
      p.style.opacity = '0';
      p.style.transform = 'translateY(12px)';
      p.classList.remove('active');
    }});
    const panel = modePanels[mode];
    if (panel) {
      panel.classList.add('active');
      // Trigger reflow, then animate in
      requestAnimationFrame(() => {
        panel.style.opacity = '1';
        panel.style.transform = 'translateY(0)';
      });
    }

    currentMode = mode;

    // Refresh cloned voices list on tab switch
    fetchClonedVoices();
  });
});

// ─── Upload Handling (Translate) ────────────────────────────────────────────
uploadZone.addEventListener('click', () => fileInput.click());
uploadZone.addEventListener('dragover', (e) => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
uploadZone.addEventListener('dragleave', () => { uploadZone.classList.remove('drag-over'); });
uploadZone.addEventListener('drop', (e) => { e.preventDefault(); uploadZone.classList.remove('drag-over'); if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]); });
fileInput.addEventListener('change', () => { if (fileInput.files.length) handleFile(fileInput.files[0]); });

function handleFile(file) {
  const isVideo = VIDEO_EXTS.test(file.name);
  const audioTypes = ['audio/mpeg', 'audio/wav', 'audio/mp4', 'audio/x-m4a', 'audio/ogg', 'audio/flac', 'audio/x-wav', 'audio/aac', 'audio/webm'];
  const videoTypes = ['video/mp4', 'video/x-matroska', 'video/avi', 'video/quicktime', 'video/webm', 'video/x-msvideo', 'video/3gpp', 'video/mpeg'];
  const valid = isVideo || audioTypes.includes(file.type) || file.name.match(/\.(mp3|wav|m4a|ogg|flac|aac|webm)$/i);
  if (!valid) {
    showToast('Unsupported format. Supported: MP3, WAV, M4A, OGG, FLAC + video (MP4, MKV, AVI, MOV).', 'error');
    return;
  }
  if (file.size > 50 * 1024 * 1024) { showToast('File too large (max 50 MB).', 'error'); return; }
  selectedFile = file;
  isVideoFile = isVideo;
  const icon = isVideo ? '🎬' : '📄';
  fileInfo.textContent = `${icon} ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
  fileInfo.style.display = 'block';
  uploadZone.querySelector('.upload-icon').textContent = '✅';
  validateTranslateForm();
  // AI suggestion: suggest language based on filename
  suggestTargetLanguage(file.name);
}

// ─── AI Smart Suggestion for Target Language ───────────────────────────────
function suggestTargetLanguage(filename) {
  const ext = filename.split('.').pop().toLowerCase();
  const langMap = {
    es: ['espanol', 'spanish', 'esp'],
    fr: ['french', 'francais', 'français'],
    de: ['german', 'deutsch'],
    it: ['italian', 'italiano'],
    pt: ['portuguese', 'portugues', 'português'],
    ja: ['japanese', 'japonais'],
    ko: ['korean', 'coréen'],
    zh: ['chinese', 'mandarin'],
    ar: ['arabic', 'arabe'],
    hi: ['hindi'],
  };
  const lower = filename.toLowerCase();
  for (const [lang, keywords] of Object.entries(langMap)) {
    if (keywords.some(k => lower.includes(k))) {
      if ([...targetLangTranslate.options].some(o => o.value === lang)) {
        targetLangTranslate.value = lang;
        showToast(`✨ AI suggested target language: ${LANGUAGES[lang]?.name || lang}`, 'info', 3000);
        validateTranslateForm();
      }
      break;
    }
  }
}

// ─── Form Validation ────────────────────────────────────────────────────────
function validateTranslateForm() { translateBtn.disabled = !(selectedFile && targetLangTranslate.value); }
sourceLang.addEventListener('change', validateTranslateForm);
targetLangTranslate.addEventListener('change', validateTranslateForm);

function validateTTSForm() { ttsBtn.disabled = !(ttsTextarea.value.trim().length > 0 && targetLangTTS.value); }
ttsTextarea.addEventListener('input', () => { validateTTSForm(); updateCharCount(); });
targetLangTTS.addEventListener('change', validateTTSForm);

function updateCharCount() {
  const len = ttsTextarea.value.length;
  charCount.textContent = `${len} / 5000`;
  charCount.classList.toggle('near-limit', len > 4000);
  charCount.classList.toggle('at-limit', len >= 5000);
}

function validateCloneForm() {
  cloneRegisterBtn.disabled = !(cloneFileInput.files.length > 0 && cloneName.value.trim().length > 0);
}
cloneName.addEventListener('input', validateCloneForm);
cloneLang.addEventListener('change', validateCloneForm);

// ─── Translate ──────────────────────────────────────────────────────────────
translateBtn.addEventListener('click', startTranslation);
async function startTranslation() {
  if (!selectedFile) return;
  resetUI('translate');
  const formData = new FormData();
  formData.append('file', selectedFile);
  formData.append('source_lang', sourceLang.value);
  formData.append('target_lang', targetLangTranslate.value);
  formData.append('voice', voiceSelectTranslate.value);
  formData.append('emotion', emotionSelectTranslate.value);
  try {
    const resp = await apiFetch(API_BASE + '/api/translate', { method: 'POST', body: formData });
    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `Upload failed (${resp.status})`); }
    const data = await resp.json();
    currentTaskId = data.task_id;
    pollStatus(currentTaskId);
  } catch (err) { showToast(err.message, 'error'); translateBtn.disabled = false; }
}

// ─── TTS ────────────────────────────────────────────────────────────────────
ttsBtn.addEventListener('click', startTTS);
async function startTTS() {
  const text = ttsTextarea.value.trim();
  if (!text) return;
  resetUI('tts');
  try {
    const resp = await apiFetch(API_BASE + '/api/tts', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: text,
        target_lang: targetLangTTS.value,
        voice: voiceSelectTTS.value,
        emotion: emotionSelectTTS.value,
      }),
    });
    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `TTS failed (${resp.status})`); }
    const data = await resp.json();
    currentTaskId = data.task_id;
    pollStatus(currentTaskId);
  } catch (err) { showToast(err.message, 'error'); ttsBtn.disabled = false; }
}

// ─── Voice Clone — Upload Handler ───────────────────────────────────────────
let selectedCloneFile = null;

cloneUploadZone.addEventListener('click', () => cloneFileInput.click());
cloneUploadZone.addEventListener('dragover', (e) => { e.preventDefault(); cloneUploadZone.classList.add('drag-over'); });
cloneUploadZone.addEventListener('dragleave', () => { cloneUploadZone.classList.remove('drag-over'); });
cloneUploadZone.addEventListener('drop', (e) => { e.preventDefault(); cloneUploadZone.classList.remove('drag-over'); if (e.dataTransfer.files.length) handleCloneFile(e.dataTransfer.files[0]); });
cloneFileInput.addEventListener('change', () => { if (cloneFileInput.files.length) handleCloneFile(cloneFileInput.files[0]); });

function handleCloneFile(file) {
  const validTypes = ['audio/mpeg', 'audio/wav', 'audio/mp4', 'audio/x-m4a', 'audio/ogg', 'audio/flac'];
  if (!validTypes.includes(file.type) && !file.name.match(/\.(mp3|wav|m4a|ogg|flac)$/i)) {
    showToast('Unsupported audio format. Supported: MP3, WAV, M4A, OGG, FLAC.', 'error'); return;
  }
  if (file.size > 50 * 1024 * 1024) { showToast('File too large (max 50 MB).', 'error'); return; }
  selectedCloneFile = file;
  cloneFileInfo.textContent = `📄 ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
  cloneFileInfo.style.display = 'block';
  cloneUploadZone.querySelector('.upload-icon').textContent = '✅';
  validateCloneForm();
}

// ─── Voice Clone — Register ────────────────────────────────────────────────
cloneRegisterBtn.addEventListener('click', registerCloneVoice);
async function registerCloneVoice() {
  if (!selectedCloneFile || !cloneName.value.trim()) return;

  cloneErrorMsg.style.display = 'none';
  cloneSuccess.style.display = 'none';
  cloneProgress.style.display = 'block';
  cloneProgressText.textContent = 'Registering voice…';
  cloneRegisterBtn.disabled = true;

  const formData = new FormData();
  formData.append('file', selectedCloneFile);
  formData.append('name', cloneName.value.trim());
  formData.append('language', cloneLang.value);

  try {
    const resp = await apiFetch(API_BASE + '/api/vc/register', { method: 'POST', body: formData });
    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `Registration failed (${resp.status})`); }
    const data = await resp.json();
    cloneProgress.style.display = 'none';
    cloneSuccess.style.display = 'flex';
    cloneSuccessTitle.textContent = `✅ "${data.name}" Registered!`;
    cloneSuccessSub.textContent = 'You can now use this voice in Text-to-Speech mode.';

    // Reset upload
    selectedCloneFile = null;
    cloneFileInput.value = '';
    cloneFileInfo.style.display = 'none';
    cloneUploadZone.querySelector('.upload-icon').textContent = '✅';
    cloneName.value = '';
    cloneRegisterBtn.disabled = true;

    // Refresh voice list
    await fetchClonedVoices();
    showToast(`Voice "${data.name}" registered successfully!`, 'success');
  } catch (err) {
    cloneProgress.style.display = 'none';
    showToast(err.message, 'error');
    cloneRegisterBtn.disabled = false;
  }
}

// ─── Voice Clone — Fetch List ──────────────────────────────────────────────
async function fetchClonedVoices() {
  try {
    const resp = await apiFetch(API_BASE + '/api/vc/voices');
    if (!resp.ok) return;
    const data = await resp.json();
    clonedVoices = data.voices || [];

    // Update TTS voice select with cloned voices
    const currentTTS = voiceSelectTTS.value;
    populateVoiceSelect(voiceSelectTTS, true);
    if ([...voiceSelectTTS.options].some(o => o.value === currentTTS)) {
      voiceSelectTTS.value = currentTTS;
    }

    // Update Translate voice select with cloned voices
    const currentTrans = voiceSelectTranslate.value;
    populateVoiceSelect(voiceSelectTranslate, true);
    if ([...voiceSelectTranslate.options].some(o => o.value === currentTrans)) {
      voiceSelectTranslate.value = currentTrans;
    }

    // Update Emotion Curve voice select with cloned voices
    const currentEC = voiceSelectEmotionCurve.value;
    populateVoiceSelect(voiceSelectEmotionCurve, true);
    if ([...voiceSelectEmotionCurve.options].some(o => o.value === currentEC)) {
      voiceSelectEmotionCurve.value = currentEC;
    }

    // Update Podcast voice selects with cloned voices
    const currentHost = podcastHostVoice.value;
    populateVoiceSelect(podcastHostVoice, true);
    if ([...podcastHostVoice.options].some(o => o.value === currentHost)) {
      podcastHostVoice.value = currentHost;
    }
    const currentGuest = podcastGuestVoice.value;
    populateVoiceSelect(podcastGuestVoice, true);
    if ([...podcastGuestVoice.options].some(o => o.value === currentGuest)) {
      podcastGuestVoice.value = currentGuest;
    }

    // Update Dialogue voice select with cloned voices
    const currentDlg = voiceSelectDialogue.value;
    populateVoiceSelect(voiceSelectDialogue, true);
    if ([...voiceSelectDialogue.options].some(o => o.value === currentDlg)) {
      voiceSelectDialogue.value = currentDlg;
    }

    // Update Dubbing voice select with cloned voices
    const currentDub = voiceSelectDubbing.value;
    populateVoiceSelect(voiceSelectDubbing, true);
    if ([...voiceSelectDubbing.options].some(o => o.value === currentDub)) {
      voiceSelectDubbing.value = currentDub;
    }

    // Update clone voice list UI
    renderCloneVoiceList();
  } catch (_) {}
}

function renderCloneVoiceList() {
  if (clonedVoices.length === 0) {
    cloneVoicesSection.style.display = 'none';
    return;
  }
  cloneVoicesSection.style.display = 'block';
  cloneVoiceList.innerHTML = '';
  for (const v of clonedVoices) {
    const item = document.createElement('div');
    item.className = 'clone-voice-item';
    item.innerHTML = `
      <span class="clone-voice-icon">🧬</span>
      <div class="clone-voice-info">
        <span class="clone-voice-name">${escapeHtml(v.name)}</span>
        <span class="clone-voice-meta">${LANGUAGES[v.language]?.flag || '🌐'} ${v.language.toUpperCase()} · ${new Date(v.created_at).toLocaleDateString()}</span>
      </div>
      <button class="clone-voice-delete" data-id="${v.id}" title="Delete voice">✕</button>
    `;
    item.querySelector('.clone-voice-delete').addEventListener('click', async (e) => {
      e.stopPropagation();
      if (!confirm(`Delete voice "${v.name}"?`)) return;
      try {
        const resp = await apiFetch(API_BASE + '/api/vc/voices/' + v.id, { method: 'DELETE' });
        if (resp.ok) {
          await fetchClonedVoices();
          showToast(`Voice "${v.name}" deleted.`, 'info');
        }
      } catch (_) {}
    });
    cloneVoiceList.appendChild(item);
  }
}

// ─── POLLING ────────────────────────────────────────────────────────────────
async function pollStatus(taskId) {
  try {
    const resp = await fetch(API_BASE + '/api/status/' + encodeURIComponent(taskId));
    if (!resp.ok) throw new Error(`Status check failed (${resp.status})`);
    const data = await resp.json();
    if (typeof data.progress === 'number') progressBar.style.width = Math.min(data.progress * 100, 100) + '%';
    progressText.textContent = data.stage || data.status || 'Processing…';
    if (data.warning) { showToast('⚠️ ' + data.warning, 'warning', 8000); }
    if (data.status === 'completed') { showResult(taskId); return; }
    if (data.status === 'failed') {
      const msg = data.error || data.detail || 'Task failed.';
      showToast(msg, 'error');
      if (currentMode === 'tts') { ttsBtn.disabled = false; }
      else if (currentMode === 'emotion-curve') { emotionCurveBtn.disabled = false; }
      else if (currentMode === 'podcast') { podcastBtn.disabled = false; }
      else if (currentMode === 'dubbing') { dubbingBtn.disabled = false; }
      else if (currentMode === 'face-swap') { faceSwapBtn.disabled = false; }
      else { translateBtn.disabled = false; }
      return;
    }
    setTimeout(() => pollStatus(taskId), 1500);
  } catch (err) {
    showToast(err.message, 'error');
    if (currentMode === 'tts') { ttsBtn.disabled = false; }
    else if (currentMode === 'emotion-curve') { emotionCurveBtn.disabled = false; }
    else if (currentMode === 'podcast') { podcastBtn.disabled = false; }
    else if (currentMode === 'dubbing') { dubbingBtn.disabled = false; }
    else if (currentMode === 'face-swap') { faceSwapBtn.disabled = false; }
    else { translateBtn.disabled = false; }
  }
}

// ─── Reset / Show Result ────────────────────────────────────────────────────
function resetUI(mode) {
  // Hide all error messages
  Object.values(errorElements).forEach(el => { if (el) el.style.display = 'none'; });
  resultSection.style.display = 'none';
  progressSection.style.display = 'block';
  progressBar.style.width = '0%';
  progressText.textContent = 'Starting…';

  const titles = {
    'translate': 'Translating Audio…',
    'tts': 'Generating Speech…',
    'emotion-curve': 'Generating Emotion Speech…',
    'podcast': 'Generating Podcast…',
    'dubbing': 'Dubbing Video…',
    'face-swap': 'Processing Voice Swap…',
  };
  progressTitle.textContent = titles[mode] || 'Processing…';

  // Disable respective buttons
  if (mode === 'translate') translateBtn.disabled = true;
  else if (mode === 'tts') ttsBtn.disabled = true;
  else if (mode === 'emotion-curve') emotionCurveBtn.disabled = true;
  else if (mode === 'podcast') podcastBtn.disabled = true;
  else if (mode === 'dubbing') dubbingBtn.disabled = true;
  else if (mode === 'face-swap') faceSwapBtn.disabled = true;
}

function showResult(taskId) {
  progressSection.style.display = 'none';
  resultSection.style.display = 'block';
  resultSection.scrollIntoView({ behavior: 'smooth', block: 'center' });
  const url = API_BASE + '/api/download/' + encodeURIComponent(taskId);
  // Try video first (.mp4), fall back to audio (.mp3)
  const videoUrl = url + '?format=mp4';
  audioPlayer.hidden = true;
  videoPlayer.hidden = true;
  if (isVideoFile) {
    videoPlayer.src = videoUrl;
    videoPlayer.load();
    videoPlayer.play().catch(() => {});
    videoPlayer.hidden = false;
  } else {
    audioPlayer.src = url;
    audioPlayer.load();
    audioPlayer.play().catch(() => {});
    audioPlayer.hidden = false;
  }
  if (currentMode === 'tts') { resultTitle.textContent = 'Speech Generated 🎧'; downloadLabel.textContent = 'Download Speech Audio'; ttsBtn.disabled = false; }
  else if (currentMode === 'emotion-curve') { resultTitle.textContent = 'Emotion Speech Generated 🎧'; downloadLabel.textContent = 'Download Audio'; emotionCurveBtn.disabled = false; }
  else if (currentMode === 'podcast') { resultTitle.textContent = 'Podcast Generated 🎙️'; downloadLabel.textContent = 'Download Podcast Audio'; podcastBtn.disabled = false; }
  else if (currentMode === 'dubbing') { resultTitle.textContent = 'Video Dubbed 🎬'; downloadLabel.textContent = 'Download Dubbed Video'; dubbingBtn.disabled = false; }
  else if (currentMode === 'face-swap') { resultTitle.textContent = 'Voice Swap Complete 🔄'; downloadLabel.textContent = 'Download Result Audio'; faceSwapBtn.disabled = false; }
  else { resultTitle.textContent = isVideoFile ? 'Video Translation Complete 🎬' : 'Translation Complete 🎉'; downloadLabel.textContent = isVideoFile ? 'Download Translated Video' : 'Download Translated Audio'; translateBtn.disabled = false; }
  const ext = isVideoFile ? '.mp4' : '.mp3';
  downloadBtn.onclick = () => {
    const a = document.createElement('a');
    a.href = isVideoFile ? videoUrl : url; a.download = 'audiolingua_' + taskId + ext;
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
  };
  // Reset translate file state (but not for other modes)
  if (currentMode === 'translate') { selectedFile = null; isVideoFile = false; fileInfo.style.display = 'none'; uploadZone.querySelector('.upload-icon').textContent = '✅'; }
  showToast('Processing complete!', 'success');
}

// ─── Error Display (backward compat) ────────────────────────────────────────
function showError(msg) { progressSection.style.display = 'none'; showToast(msg, 'error'); translateBtn.disabled = false; }
function showTTSError(msg) { progressSection.style.display = 'none'; showToast(msg, 'error'); ttsBtn.disabled = false; }
function showCloneError(msg) { showToast(msg, 'error'); }

function showFeatureError(feature, msg) {
  progressSection.style.display = 'none';
  showToast(msg, 'error');
  const btnMap = {
    'emotion-curve': emotionCurveBtn,
    'podcast': podcastBtn,
    'dialogue': null,
    'dubbing': dubbingBtn,
    'face-swap': faceSwapBtn,
  };
  if (btnMap[feature]) btnMap[feature].disabled = false;
}

// =============================================================================
// Emotion Curve
// =============================================================================

emotionCurveTextarea.addEventListener('input', () => {
  const len = emotionCurveTextarea.value.length;
  emotionCurveCharCount.textContent = `${len} / 5000`;
  emotionCurveCharCount.classList.toggle('near-limit', len > 4000);
  emotionCurveCharCount.classList.toggle('at-limit', len >= 5000);
  validateEmotionCurveForm();
  buildEmotionSegments();
});

function validateEmotionCurveForm() {
  emotionCurveBtn.disabled = !(emotionCurveTextarea.value.trim().length > 0);
}

// Build emotion segment selectors based on text
function buildEmotionSegments() {
  const text = emotionCurveTextarea.value.trim();
  if (!text) {
    emotionSegmentsContainer.innerHTML = '<p class="emotion-segments-hint">Enter text above, then emotions will appear per segment below.</p>';
    return;
  }

  // Split text into segments by sentence boundaries, then group into chunks
  const sentences = text.match(/[^.!?\n]+[.!?]*\s*/g) || [text];
  const segmentSize = Math.max(1, Math.ceil(sentences.length / 4));
  const segments = [];
  for (let i = 0; i < sentences.length; i += segmentSize) {
    const chunk = sentences.slice(i, i + segmentSize).join(' ').trim();
    if (chunk) segments.push(chunk);
  }

  // Limit to 8 segments
  while (segments.length > 8) {
    const last = segments.pop();
    segments[segments.length - 1] += ' ' + last;
  }

  let html = '<p class="clone-section-title" style="margin-bottom:12px;">🎭 Emotion Timeline per Segment</p>';
  for (let i = 0; i < segments.length; i++) {
    const label = segments[i].substring(0, 40) + (segments[i].length > 40 ? '…' : '');
    html += `
      <div class="emotion-segment-row">
        <span class="emotion-segment-label" title="${segments[i].replace(/"/g, '&quot;')}">Segment ${i + 1}: "${label}"</span>
        <div class="emotion-segment-select">
          <select class="emotion-seg-select" data-seg="${i}">
            <option value="neutral">😐 Neutral</option>
            <option value="excited">🎉 Excited</option>
            <option value="professional">💼 Professional</option>
            <option value="empathetic">💛 Empathetic</option>
            <option value="whispering">🤫 Whispering</option>
            <option value="sad">😢 Sad</option>
            <option value="angry">😠 Angry</option>
          </select>
        </div>
      </div>
    `;
  }
  emotionSegmentsContainer.innerHTML = html;
}

// Emotion Curve generate
emotionCurveBtn.addEventListener('click', startEmotionCurve);
async function startEmotionCurve() {
  const text = emotionCurveTextarea.value.trim();
  if (!text) return;

  // Collect segment emotions
  const segSelects = document.querySelectorAll('.emotion-seg-select');
  const segmentEmotions = {};
  segSelects.forEach(sel => {
    segmentEmotions[parseInt(sel.dataset.seg)] = sel.value;
  });

  resetUI('emotion-curve');
  try {
    const resp = await apiFetch(API_BASE + '/api/emotion-curve', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: text,
        voice: voiceSelectEmotionCurve.value,
        target_lang: emotionCurveLang.value,
        segments: Object.values(segmentEmotions),
      }),
    });
    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `Emotion curve failed (${resp.status})`); }
    const data = await resp.json();
    currentTaskId = data.task_id;
    isVideoFile = false;
    pollStatus(currentTaskId);
  } catch (err) {
    showToast(err.message, 'error');
    emotionCurveBtn.disabled = false;
  }
}

// =============================================================================
// Podcast Studio
// =============================================================================

podcastTurns.addEventListener('input', () => {
  podcastTurnsValue.textContent = podcastTurns.value;
  validatePodcastForm();
});

function validatePodcastForm() {
  podcastBtn.disabled = !(podcastTopic.value.trim().length > 0);
}
podcastTopic.addEventListener('input', validatePodcastForm);
podcastHostVoice.addEventListener('change', validatePodcastForm);
podcastGuestVoice.addEventListener('change', validatePodcastForm);

podcastBtn.addEventListener('click', startPodcast);
async function startPodcast() {
  const topic = podcastTopic.value.trim();
  if (!topic) return;

  resetUI('podcast');
  try {
    const resp = await apiFetch(API_BASE + '/api/podcast', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        topic: topic,
        host_voice: podcastHostVoice.value,
        guest_voice: podcastGuestVoice.value,
        format: podcastFormat.value,
        turns: parseInt(podcastTurns.value),
        target_lang: podcastLang.value,
      }),
    });
    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `Podcast generation failed (${resp.status})`); }
    const data = await resp.json();
    currentTaskId = data.task_id;
    isVideoFile = false;
    pollStatus(currentTaskId);
  } catch (err) {
    showToast(err.message, 'error');
    podcastBtn.disabled = false;
  }
}

// =============================================================================
// Voice Dialogue
// =============================================================================

function pollDialogueAudio(taskId) {
  let attempts = 0;
  const maxAttempts = 40;
  function check() {
    attempts++;
    fetch(API_BASE + '/api/status/' + encodeURIComponent(taskId))
      .then(r => r.json())
      .then(data => {
        if (data.status === 'completed') {
          const url = API_BASE + '/api/download/' + encodeURIComponent(taskId);
          const audio = new Audio(url);
          audio.play().catch(() => {});
          const msgs = document.querySelectorAll('.dialogue-message');
          const last = msgs[msgs.length - 1];
          if (last) {
            const bubble = last.querySelector('.dialogue-bubble');
            if (bubble) bubble.innerHTML += ' <audio controls src="' + url + '" style="height:32px;vertical-align:middle;"></audio>';
          }
        } else if (data.status === 'failed') {
          console.warn('TTS failed:', data.error);
        } else if (attempts < maxAttempts) {
          setTimeout(check, 1500);
        }
      })
      .catch(() => { if (attempts < maxAttempts) setTimeout(check, 1500); });
  }
  check();
}

dialogueInput.addEventListener('input', () => {
  dialogueSendBtn.disabled = !(dialogueInput.value.trim().length > 0);
});

dialogueInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    if (!dialogueSendBtn.disabled) sendDialogueMessage();
  }
});

dialogueSendBtn.addEventListener('click', sendDialogueMessage);

async function sendDialogueMessage() {
  const text = dialogueInput.value.trim();
  if (!text) return;

  addDialogueMessage('user', text);
  dialogueInput.value = '';
  dialogueSendBtn.disabled = true;

  const loadingDiv = document.createElement('div');
  loadingDiv.className = 'dialogue-message dialogue-ai';
  loadingDiv.id = 'dialogueLoading';
  loadingDiv.innerHTML = `
    <div class="dialogue-avatar">🤖</div>
    <div class="dialogue-bubble"><span class="spinner" style="width:16px;height:16px;border-width:2px;display:inline-block;vertical-align:middle;"></span> Thinking…</div>
  `;
  dialogueMessages.appendChild(loadingDiv);
  dialogueMessages.scrollTop = dialogueMessages.scrollHeight;

  try {
    const resp = await apiFetch(API_BASE + '/api/dialogue', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text,
        voice: voiceSelectDialogue.value,
        target_lang: dialogueLang.value,
        personality: dialoguePersonality.value,
      }),
    });

    const loading = document.getElementById('dialogueLoading');
    if (loading) loading.remove();

    if (!resp.ok) {
      const e = await resp.json().catch(() => ({}));
      throw new Error(e.detail || `Dialogue failed (${resp.status})`);
    }

    const data = await resp.json();
    const aiMsg = data.text || data.message || 'I received your message!';
    addDialogueMessage('ai', aiMsg);
    dialogueMessages.scrollTop = dialogueMessages.scrollHeight;

    if (data.task_id) {
      pollDialogueAudio(data.task_id);
    }

    dialogueMessages.scrollTop = dialogueMessages.scrollHeight;
  } catch (err) {
    const loading = document.getElementById('dialogueLoading');
    if (loading) loading.remove();
    showToast(err.message, 'error');
  }
  dialogueSendBtn.disabled = false;
}

function addDialogueMessage(role, text) {
  const div = document.createElement('div');
  div.className = `dialogue-message dialogue-${role}`;
  const avatar = role === 'user' ? '👤' : '🤖';
  div.innerHTML = `
    <div class="dialogue-avatar">${avatar}</div>
    <div class="dialogue-bubble">${escapeHtml(text)}</div>
  `;
  dialogueMessages.appendChild(div);
  dialogueMessages.scrollTop = dialogueMessages.scrollHeight;
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

// =============================================================================
// Video Dubbing
// =============================================================================

let selectedDubbingFile = null;

dubbingUploadZone.addEventListener('click', () => dubbingFileInput.click());
dubbingUploadZone.addEventListener('dragover', (e) => { e.preventDefault(); dubbingUploadZone.classList.add('drag-over'); });
dubbingUploadZone.addEventListener('dragleave', () => { dubbingUploadZone.classList.remove('drag-over'); });
dubbingUploadZone.addEventListener('drop', (e) => { e.preventDefault(); dubbingUploadZone.classList.remove('drag-over'); if (e.dataTransfer.files.length) handleDubbingFile(e.dataTransfer.files[0]); });
dubbingFileInput.addEventListener('change', () => { if (dubbingFileInput.files.length) handleDubbingFile(dubbingFileInput.files[0]); });

function handleDubbingFile(file) {
  const isVideo = VIDEO_EXTS.test(file.name);
  const videoTypes = ['video/mp4', 'video/x-matroska', 'video/avi', 'video/quicktime', 'video/webm', 'video/x-msvideo', 'video/3gpp', 'video/mpeg'];
  if (!isVideo && !videoTypes.includes(file.type)) {
    showToast('Please upload a video file (MP4, MKV, AVI, MOV, WebM).', 'error'); return;
  }
  if (file.size > 200 * 1024 * 1024) { showToast('File too large (max 200 MB).', 'error'); return; }
  selectedDubbingFile = file;
  isVideoFile = true;
  dubbingFileInfo.textContent = `🎬 ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
  dubbingFileInfo.style.display = 'block';
  dubbingUploadZone.querySelector('.upload-icon').textContent = '✅';
  validateDubbingForm();
}

function validateDubbingForm() {
  dubbingBtn.disabled = !(selectedDubbingFile && dubbingTargetLang.value);
}
dubbingSourceLang.addEventListener('change', validateDubbingForm);
dubbingTargetLang.addEventListener('change', validateDubbingForm);

dubbingBtn.addEventListener('click', startDubbing);
async function startDubbing() {
  if (!selectedDubbingFile) return;

  resetUI('dubbing');
  const formData = new FormData();
  formData.append('file', selectedDubbingFile);
  formData.append('source_lang', dubbingSourceLang.value);
  formData.append('target_lang', dubbingTargetLang.value);
  formData.append('voice', voiceSelectDubbing.value);
  try {
    const resp = await apiFetch(API_BASE + '/api/dub', { method: 'POST', body: formData });
    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `Dubbing failed (${resp.status})`); }
    const data = await resp.json();
    currentTaskId = data.task_id;
    pollStatus(currentTaskId);
  } catch (err) {
    showToast(err.message, 'error');
    dubbingBtn.disabled = false;
  }
}

// =============================================================================
// Emotion STT
// =============================================================================

let selectedEmotionSttFile = null;

emotionSttUploadZone.addEventListener('click', () => emotionSttFileInput.click());
emotionSttUploadZone.addEventListener('dragover', (e) => { e.preventDefault(); emotionSttUploadZone.classList.add('drag-over'); });
emotionSttUploadZone.addEventListener('dragleave', () => { emotionSttUploadZone.classList.remove('drag-over'); });
emotionSttUploadZone.addEventListener('drop', (e) => { e.preventDefault(); emotionSttUploadZone.classList.remove('drag-over'); if (e.dataTransfer.files.length) handleEmotionSttFile(e.dataTransfer.files[0]); });
emotionSttFileInput.addEventListener('change', () => { if (emotionSttFileInput.files.length) handleEmotionSttFile(emotionSttFileInput.files[0]); });

function handleEmotionSttFile(file) {
  const validTypes = ['audio/mpeg', 'audio/wav', 'audio/mp4', 'audio/x-m4a', 'audio/ogg', 'audio/flac'];
  if (!validTypes.includes(file.type) && !file.name.match(/\.(mp3|wav|m4a|ogg|flac)$/i)) {
    showToast('Unsupported audio format. Supported: MP3, WAV, M4A, OGG, FLAC.', 'error'); return;
  }
  if (file.size > 50 * 1024 * 1024) { showToast('File too large (max 50 MB).', 'error'); return; }
  selectedEmotionSttFile = file;
  emotionSttFileInfo.textContent = `📄 ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
  emotionSttFileInfo.style.display = 'block';
  emotionSttUploadZone.querySelector('.upload-icon').textContent = '✅';
  emotionSttBtn.disabled = false;
}

emotionSttBtn.addEventListener('click', startEmotionStt);
async function startEmotionStt() {
  if (!selectedEmotionSttFile) return;

  emotionSttErrorMsg.style.display = 'none';
  emotionSttResult.style.display = 'none';
  emotionSttBtn.disabled = true;

  const loadingDiv = document.createElement('div');
  loadingDiv.className = 'spinner-overlay';
  loadingDiv.id = 'emotionSttLoading';
  loadingDiv.innerHTML = '<span class="spinner" style="width:20px;height:20px;border-width:2px;"></span> Transcribing with emotion detection…';
  emotionSttBtn.parentNode.insertBefore(loadingDiv, emotionSttBtn.nextSibling);

  const formData = new FormData();
  formData.append('file', selectedEmotionSttFile);

  try {
    const resp = await apiFetch(API_BASE + '/api/emotion-stt', { method: 'POST', body: formData });
    const loading = document.getElementById('emotionSttLoading');
    if (loading) loading.remove();

    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `Transcription failed (${resp.status})`); }
    const data = await resp.json();

    emotionSttResult.style.display = 'block';
    renderEmotionSttResult(data);
    emotionSttBtn.disabled = false;
    showToast('Transcription complete!', 'success');
  } catch (err) {
    const loading = document.getElementById('emotionSttLoading');
    if (loading) loading.remove();
    showToast(err.message, 'error');
    emotionSttBtn.disabled = false;
  }
}

function renderEmotionSttResult(data) {
  const transcription = data.transcription || data.text || '';
  const words = data.words || [];
  const emotions = data.emotions || {};

  if (words.length > 0) {
    let html = '';
    for (const w of words) {
      const emotionClass = w.emotion || 'neutral';
      html += `<span class="emotion-stt-word emotion-${emotionClass}">${escapeHtml(w.word || w.text || '')} </span>`;
    }
    emotionSttText.innerHTML = html;
  } else {
    emotionSttText.textContent = transcription;
  }

  const emotionCounts = {};
  for (const w of words) {
    const em = w.emotion || 'neutral';
    emotionCounts[em] = (emotionCounts[em] || 0) + 1;
  }

  const displayEmotions = Object.keys(emotions).length > 0 ? emotions : emotionCounts;

  const emotionLabels = {
    neutral: '😐 Neutral',
    positive: '😊 Positive',
    negative: '😞 Negative',
    excited: '🎉 Excited',
    sad: '😢 Sad',
    angry: '😠 Angry',
    professional: '💼 Professional',
    empathetic: '💛 Empathetic',
    whispering: '🤫 Whispering',
  };

  let breakdownHtml = '';
  for (const [emotion, count] of Object.entries(displayEmotions)) {
    const label = emotionLabels[emotion] || `❓ ${emotion}`;
    breakdownHtml += `<span class="emotion-tag ${emotion}">${label} ${typeof count === 'number' ? count : ''}</span>`;
  }
  if (!breakdownHtml) {
    breakdownHtml = '<p style="color:var(--text-dim);font-size:0.85rem;">No emotion data available.</p>';
  }
  emotionBreakdown.innerHTML = breakdownHtml;
}

// =============================================================================
// Audio Face Swap
// =============================================================================

let selectedFaceSwapRefFile = null;
let selectedFaceSwapContentFile = null;

faceSwapRefZone.addEventListener('click', () => faceSwapRefInput.click());
faceSwapRefZone.addEventListener('dragover', (e) => { e.preventDefault(); faceSwapRefZone.classList.add('drag-over'); });
faceSwapRefZone.addEventListener('dragleave', () => { faceSwapRefZone.classList.remove('drag-over'); });
faceSwapRefZone.addEventListener('drop', (e) => { e.preventDefault(); faceSwapRefZone.classList.remove('drag-over'); if (e.dataTransfer.files.length) handleFaceSwapRefFile(e.dataTransfer.files[0]); });
faceSwapRefInput.addEventListener('change', () => { if (faceSwapRefInput.files.length) handleFaceSwapRefFile(faceSwapRefInput.files[0]); });

function handleFaceSwapRefFile(file) {
  const validTypes = ['audio/mpeg', 'audio/wav', 'audio/mp4', 'audio/x-m4a', 'audio/ogg', 'audio/flac'];
  if (!validTypes.includes(file.type) && !file.name.match(/\.(mp3|wav|m4a|ogg|flac)$/i)) {
    showToast('Unsupported audio format for reference. Supported: MP3, WAV, M4A, OGG, FLAC.', 'error'); return;
  }
  if (file.size > 50 * 1024 * 1024) { showToast('Reference file too large (max 50 MB).', 'error'); return; }
  selectedFaceSwapRefFile = file;
  faceSwapRefInfo.textContent = `🎤 ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
  faceSwapRefInfo.style.display = 'block';
  faceSwapRefZone.querySelector('.upload-icon').textContent = '✅';
  validateFaceSwapForm();
}

faceSwapContentZone.addEventListener('click', () => faceSwapContentInput.click());
faceSwapContentZone.addEventListener('dragover', (e) => { e.preventDefault(); faceSwapContentZone.classList.add('drag-over'); });
faceSwapContentZone.addEventListener('dragleave', () => { faceSwapContentZone.classList.remove('drag-over'); });
faceSwapContentZone.addEventListener('drop', (e) => { e.preventDefault(); faceSwapContentZone.classList.remove('drag-over'); if (e.dataTransfer.files.length) handleFaceSwapContentFile(e.dataTransfer.files[0]); });
faceSwapContentInput.addEventListener('change', () => { if (faceSwapContentInput.files.length) handleFaceSwapContentFile(faceSwapContentInput.files[0]); });

function handleFaceSwapContentFile(file) {
  const validTypes = ['audio/mpeg', 'audio/wav', 'audio/mp4', 'audio/x-m4a', 'audio/ogg', 'audio/flac'];
  if (!validTypes.includes(file.type) && !file.name.match(/\.(mp3|wav|m4a|ogg|flac)$/i)) {
    showToast('Unsupported audio format for content. Supported: MP3, WAV, M4A, OGG, FLAC.', 'error'); return;
  }
  if (file.size > 50 * 1024 * 1024) { showToast('Content file too large (max 50 MB).', 'error'); return; }
  selectedFaceSwapContentFile = file;
  faceSwapContentInfo.textContent = `🎧 ${file.name} (${(file.size / 1024 / 1024).toFixed(1)} MB)`;
  faceSwapContentInfo.style.display = 'block';
  faceSwapContentZone.querySelector('.upload-icon').textContent = '✅';
  validateFaceSwapForm();
}

function validateFaceSwapForm() {
  faceSwapBtn.disabled = !(selectedFaceSwapRefFile && selectedFaceSwapContentFile);
}

faceSwapBtn.addEventListener('click', startFaceSwap);
async function startFaceSwap() {
  if (!selectedFaceSwapRefFile || !selectedFaceSwapContentFile) return;

  resetUI('face-swap');
  const formData = new FormData();
  formData.append('reference_file', selectedFaceSwapRefFile);
  formData.append('content_file', selectedFaceSwapContentFile);

  try {
    const resp = await apiFetch(API_BASE + '/api/face-swap', { method: 'POST', body: formData });
    if (!resp.ok) { const e = await resp.json().catch(() => ({})); throw new Error(e.detail || `Face swap failed (${resp.status})`); }
    const data = await resp.json();
    currentTaskId = data.task_id;
    isVideoFile = false;
    pollStatus(currentTaskId);
  } catch (err) {
    showToast(err.message, 'error');
    faceSwapBtn.disabled = false;
  }
}

// =============================================================================
// ─── Init ──────────────────────────────────────────────────────────────────
async function initApp() {
  await loadVoices();
  populateVoiceSelect(voiceSelectTranslate, false);
  populateVoiceSelect(voiceSelectTTS, false);
  populateVoiceSelect(voiceSelectEmotionCurve, false);
  populateVoiceSelect(podcastHostVoice, false);
  populateVoiceSelect(podcastGuestVoice, false);
  populateVoiceSelect(voiceSelectDialogue, false);
  populateVoiceSelect(voiceSelectDubbing, false);

  populateEmotionSelect(emotionSelectTranslate);
  populateEmotionSelect(emotionSelectTTS);

  // Set translate as default active tab
  document.querySelector('.tab[data-mode="translate"]').classList.add('active');
  translateMode.classList.add('active');
  translateMode.style.opacity = '1';
  translateMode.style.transform = 'translateY(0)';

  fetchClonedVoices();
}
initApp();

document.getElementById('clearSessionVoicesBtn')?.addEventListener('click', async function() {
  if (!confirm('Delete ALL your cloned voices? This cannot be undone.')) return;
  try {
    const r = await apiFetch(API_BASE + '/api/vc/session', { method: 'DELETE' });
    if (r.ok || r.status === 204) {
      await fetchClonedVoices();
      showToast('All your voices cleared.', 'info');
    }
  } catch(_) {}
});
