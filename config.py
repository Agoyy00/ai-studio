import os

# Jadwal Pengiriman Otomatis: Jam 06:00 WIB setiap 2 hari sekali mulai 2026-11-26
SCHEDULE_ANCHOR_WIB = "2026-11-26"
SCHEDULE_INTERVAL_DAYS = 2
DEFAULT_BATCH_COUNT = 5

# Jeda hening antar adegan saat menggabungkan file MP3 utuh (detik)
SCENE_PAUSE_SECONDS = 0.25

# Jeda antar request gratis Pollinations Text API (rate limit 1 request / 45 detik per IP)
LLM_COOLDOWN_SECONDS = 46

# Preset Suara Bahasa Indonesia (Microsoft Edge TTS - 100% Gratis)
VOICE_PRESETS = {
    "male_energetic": {"voice": "id-ID-ArdiNeural", "rate": "+14%", "pitch": "+2Hz", "label": "Cowok Energik (Ardi)"},
    "female_energetic": {"voice": "id-ID-GadisNeural", "rate": "+13%", "pitch": "+2Hz", "label": "Cewek Energik (Gadis)"},
    "male_narrator": {"voice": "id-ID-ArdiNeural", "rate": "+10%", "pitch": "+0Hz", "label": "Narator Misteri (Ardi)"},
    "female_expressive": {"voice": "id-ID-GadisNeural", "rate": "+11%", "pitch": "+1Hz", "label": "Storyteller Cewek (Gadis)"},
}

# Direktori Output & Histori
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
AUDIO_DIR = os.path.join(OUTPUT_DIR, "audio")
HISTORY_DIR = os.path.join(BASE_DIR, "history")
HISTORY_FILE = os.path.join(HISTORY_DIR, "sent_topics.json")

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(HISTORY_DIR, exist_ok=True)
