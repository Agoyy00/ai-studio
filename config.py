import os

# Jadwal Pengiriman Otomatis: Jam 06:00 WIB setiap 2 hari sekali mulai 2026-11-26
SCHEDULE_ANCHOR_WIB = "2026-11-26"
SCHEDULE_INTERVAL_DAYS = 2
# Paket default: 3 naskah (2 Standalone beda arah + 1 Series)
DEFAULT_BATCH_COUNT = 3

# Format Standalone (Opsi 1: Dual-Scope Storytelling)
STANDALONE_FORMAT_POV = "pov_first"
STANDALONE_FORMAT_NARRATOR = "narrator_third"
STANDALONE_FORMAT_META = {
    STANDALONE_FORMAT_POV: {
        "badge": "🎬 STANDALONE · POV \"Gue\"",
        "short_label": "POV Orang Pertama (\"Gue\")",
        "description": "Cerita imajinatif/komedi/sci-fi sudut pandang 'gue' yang cepat, personal, dan relatable.",
    },
    STANDALONE_FORMAT_NARRATOR: {
        "badge": "🎥 STANDALONE · Narator Kisah",
        "short_label": "Narator Orang Ketiga (\"Nyeritain Seseorang\")",
        "description": "Cerita sinematik tokoh lain/latar luas (thriller, survival, drama karma, misteri profesi) dengan gaya narator.",
    },
}

# Target Kualitas & Durasi Naskah (1:20 - 1:50an)
TARGET_MIN_DURATION_SEC = 80.0
TARGET_MAX_DURATION_SEC = 115.0
TARGET_MIN_WORDS = 165
TARGET_MIN_SCENES = 11
MIN_QA_PASS_SCORE = 85
MAX_QA_REWRITES = 2
MAX_LLM_SANITIZER_RETRIES = 2

# Pengaturan Sampling LLM per Tugas (mencegah gibberish & menjaga objektivitas QA)
LLM_TEMP_CREATIVE = 0.65
LLM_TOP_P_CREATIVE = 0.9
LLM_TEMP_QA = 0.2
LLM_TOP_P_QA = 0.9

# Ambang karakter pesan Telegram sebelum beralih ke pengiriman file .md lengkap
TELEGRAM_MAX_INLINE_CHARS = 3600

# Jeda hening kontekstual (detik) agar voiceover tidak datar / asal berhenti
SCENE_PAUSE_SECONDS = 0.36
PAUSE_HOOK_TO_STORY = 0.60      # Jeda mantap setelah hook 3 detik pertama
PAUSE_CONTEXT_SHIFT = 0.58      # Jeda jelas saat berpindah waktu / tempat / sudut konteks
PAUSE_BEFORE_TWIST = 0.48       # Jeda tegang sebelum pengungkapan twist / pengkhianatan
PAUSE_FAST_ACTION = 0.22        # Jeda rapat saat kejar-kejaran / aksi beruntun
PAUSE_ELLIPSIS_HOLD = 0.44      # Jeda suspens saat '...' atau '—' di tengah kalimat
PAUSE_SENTENCE_END = 0.30       # Jeda antar kalimat di dalam satu adegan
PAUSE_QUESTION_END = 0.44       # Jeda setelah tanda tanya '?' agar pendengar berpikir
PAUSE_DIALOGUE_CUE = 0.22       # Jeda napas sebelum/sesudah dialog petik karakter
PAUSE_CONTRAST_CLAUSE = 0.24    # Jeda napas sebelum kata kontras (tapi/namun/ternyata)
PAUSE_CLAUSE_BREATH = 0.22      # Jeda napas setelah klausa pembuka konteks (Selama..., Di..., Pas...)
PAUSE_COLON_REVEAL = 0.28       # Jeda penekanan sebelum pengungkapan setelah titik dua ':'

# Jeda antar request gratis Pollinations Text API (rate limit 1 request / 45 detik per IP)
LLM_COOLDOWN_SECONDS = 46

# Preset Suara Bahasa Indonesia (Microsoft Edge TTS - 100% Gratis)
# Rate diturunkan ke rentang alami (+0%..+4%) agar pelafalan jelas dan tanda baca terasa hidup
VOICE_PRESETS = {
    "male_energetic": {"voice": "id-ID-ArdiNeural", "rate": "+4%", "pitch": "+1Hz", "label": "Cowok Storyteller (Ardi)"},
    "female_energetic": {"voice": "id-ID-GadisNeural", "rate": "+4%", "pitch": "+2Hz", "label": "Cewek Storyteller (Gadis)"},
    "male_narrator": {"voice": "id-ID-ArdiNeural", "rate": "-1%", "pitch": "-2Hz", "label": "Narator Sinematik (Ardi)"},
    "female_expressive": {"voice": "id-ID-GadisNeural", "rate": "+0%", "pitch": "+0Hz", "label": "Narator Ekspresif (Gadis)"},
}

# Modulasi Nada & Tempo per Momen Cerita (delta relatif terhadap VOICE_PRESETS)
TONE_PROFILES = {
    "hook": {"rate_delta": 2, "pitch_delta": 2},        # Tegas & memancing perhatian di 3 detik awal
    "narration": {"rate_delta": 0, "pitch_delta": 0},   # Jelas, stabil, enak diikuti
    "suspense": {"rate_delta": -6, "pitch_delta": -3},  # Lebih lambat & dalam saat misteri/tegang
    "action": {"rate_delta": 6, "pitch_delta": 3},      # Lebih cepat & naik saat panik/aksi
    "twist": {"rate_delta": -4, "pitch_delta": 1},      # Menekan pengungkapan/plot twist
    "emotional": {"rate_delta": -5, "pitch_delta": -1}, # Lembut & menyentuh
    "dialogue": {"rate_delta": 3, "pitch_delta": -2},   # Kontras suara kutipan tokoh lain
    "closing": {"rate_delta": -3, "pitch_delta": 1},    # Kalimat tanya penutup yang mengajak mikir
}

# Kamus Ekspresi & Gestur Mikro Standar Animasi 3D (Script-as-Director Blueprint)
EXPRESSION_DICTIONARY = {
    "SHOCK": {
        "tag": "[EXPR: SHOCK]",
        "label": "Terkejut / Kaget",
        "eyes_brows": "Kelopak mata terbuka lebar (120%), pupil sedikit mengecil, kedua alis terangkat tinggi.",
        "mouth": "Mulut terbuka membentuk huruf 'O' kecil atau sedikit menganga.",
        "head_hands": "Kepala tersentak mundur 5-10 derajat, bahu sedikit terangkat, tangan refleks menahan di depan dada.",
        "tone_hint": "twist",
    },
    "SMIRK": {
        "tag": "[EXPR: SMIRK]",
        "label": "Senyum Miring / Percaya Diri",
        "eyes_brows": "Mata menyipit santai (80%), satu alis terangkat tinggi, satu alis normal.",
        "mouth": "Sudut bibir kanan naik membentuk seringai tipis dengan mulut tertutup.",
        "head_hands": "Kepala miring 10 derajat ke samping, satu tangan masuk santai ke dalam saku jaket/celana.",
        "tone_hint": "narration",
    },
    "SUSPICIOUS": {
        "tag": "[EXPR: SUSPICIOUS]",
        "label": "Curiga / Menyelidiki",
        "eyes_brows": "Mata menyipit tajam (65%), bola mata melirik ke samping tanpa memutar kepala penuh, alis mengerut ke tengah.",
        "mouth": "Bibir mengatup rapat atau sedikit ditarik ke satu sisi.",
        "head_hands": "Dagu sedikit turun, badan condong 15 derajat ke depan mendekati objek.",
        "tone_hint": "suspense",
    },
    "PANIC": {
        "tag": "[EXPR: PANIC]",
        "label": "Panik / Terdesak",
        "eyes_brows": "Mata melebar, lirikan bergerak cepat kiri-kanan (darting eyes), alis bagian dalam naik cemas.",
        "mouth": "Mulut terbuka tegang, napas terlihat memburu.",
        "head_hands": "Kepala menoleh cepat ke belakang mengecek celah bahaya, kedua bahu tegang terangkat.",
        "tone_hint": "action",
    },
    "FOCUS": {
        "tag": "[EXPR: FOCUS]",
        "label": "Tegang / Waspada",
        "eyes_brows": "Mata menatap lurus terkunci pada satu titik target, alis turun menekan ke bawah.",
        "mouth": "Mulut datar serius, rahang mengeras.",
        "head_hands": "Postur tubuh miring 3/4, satu tangan siap bergerak atau menekan objek.",
        "tone_hint": "suspense",
    },
    "REALIZATION": {
        "tag": "[EXPR: REALIZATION]",
        "label": "Tersadar / Paham",
        "eyes_brows": "Mata tiba-tiba melebar dari posisi menyipit, alis terangkat cepat dalam 0.2 detik.",
        "mouth": "Mulut sedikit terbuka seperti hendak bersuara pelan ('ha!').",
        "head_hands": "Kepala sedikit terangguk atau terangkat cepat menanggapi petunjuk.",
        "tone_hint": "twist",
    },
}

# Direktori Output & Histori
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
AUDIO_DIR = os.path.join(OUTPUT_DIR, "audio")
SCRIPTS_DIR = os.path.join(OUTPUT_DIR, "scripts")
HISTORY_DIR = os.path.join(BASE_DIR, "history")
HISTORY_FILE = os.path.join(HISTORY_DIR, "sent_topics.json")
SERIES_STATE_FILE = os.path.join(HISTORY_DIR, "series_state.json")

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(SCRIPTS_DIR, exist_ok=True)
os.makedirs(HISTORY_DIR, exist_ok=True)
