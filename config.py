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

# Target Kualitas & Durasi Naskah (1 - 2 menit)
TARGET_MIN_DURATION_SEC = 60.0
TARGET_MAX_DURATION_SEC = 125.0
TARGET_MIN_WORDS = 160
TARGET_MIN_SCENES = 10
MIN_QA_PASS_SCORE = 80

# Jeda hening antar adegan saat menggabungkan file MP3 utuh (detik)
SCENE_PAUSE_SECONDS = 0.30

# Jeda antar request gratis Pollinations Text API (rate limit 1 request / 45 detik per IP)
LLM_COOLDOWN_SECONDS = 46

# Preset Suara Bahasa Indonesia (Microsoft Edge TTS - 100% Gratis)
# Tempo +12% (~2.7 kata/detik) menghasilkan 1-2 menit yang enak didengar untuk storytelling
VOICE_PRESETS = {
    "male_energetic": {"voice": "id-ID-ArdiNeural", "rate": "+12%", "pitch": "+2Hz", "label": "Cowok Energik (Ardi)"},
    "female_energetic": {"voice": "id-ID-GadisNeural", "rate": "+12%", "pitch": "+2Hz", "label": "Cewek Energik (Gadis)"},
    "male_narrator": {"voice": "id-ID-ArdiNeural", "rate": "+9%", "pitch": "+0Hz", "label": "Narator Misteri (Ardi)"},
    "female_expressive": {"voice": "id-ID-GadisNeural", "rate": "+10%", "pitch": "+1Hz", "label": "Storyteller Cewek (Gadis)"},
}

# Direktori Output & Histori
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
AUDIO_DIR = os.path.join(OUTPUT_DIR, "audio")
HISTORY_DIR = os.path.join(BASE_DIR, "history")
HISTORY_FILE = os.path.join(HISTORY_DIR, "sent_topics.json")
SERIES_STATE_FILE = os.path.join(HISTORY_DIR, "series_state.json")

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(HISTORY_DIR, exist_ok=True)
