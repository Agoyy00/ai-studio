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

# Target Kualitas & Durasi Naskah (1:20 - 1:50an + Eksperimen Varian A/B & Mini-Arc §10C/10D/10E)
TARGET_MIN_DURATION_SEC = 80.0
TARGET_MAX_DURATION_SEC = 115.0
TARGET_MIN_WORDS = 165
TARGET_MIN_SCENES = 11
MIN_QA_PASS_SCORE = 75
MAX_QA_REWRITES = 1
MAX_LLM_SANITIZER_RETRIES = 2  # retry setelah generasi pertama; batasi kuota agar cegah 429
MAX_PROVIDER_RETRIES = 1  # retry transport per model untuk 5xx/timeout
MAX_LLM_REQUESTS_PER_CALL = 60  # budget request cukup luas untuk rotasi lintas provider gratis
LLM_HTTP_TIMEOUT_SEC = 45  # timeout keras per panggilan HTTP LLM (detik)
SCRIPT_BUDGET_SEC = 240  # budget waktu keras per naskah (4 menit)
BATCH_BUDGET_SEC = 720  # budget waktu keras per batch (12 menit)
QA_REWRITE_MIN_REMAINING_SEC = 90  # auto-rewrite hanya jika sisa budget naskah > 90s
INTER_SCRIPT_DELAY_SEC = 2  # jeda antar naskah dalam satu batch (anti rate limit)

SERIES_FORMAT_CHOICES = ("per_part", "full_arc", "mini_arc_3")

DURATION_VARIANTS = {
    "A": {
        "target_sec": 85,
        "min_sec": 75.0,
        "max_sec": 115.0,
        "target_words": "180-210",
        "min_words": 165,
        "min_scenes": 11,
        "scene_count": 12,
        "rehook_detik": [5, 12, 20, 35, 50, 65],
        "label": "Varian A (Kontrol Vault 75-90s)",
    },
    "B": {
        "target_sec": 60,
        "min_sec": 48.0,
        "max_sec": 72.0,
        "target_words": "130-155",
        "min_words": 115,
        "min_scenes": 8,
        "scene_count": 9,
        "rehook_detik": [5, 12, 20, 35, 48],
        "label": "Varian B (Standar Padat 55-65s)",
    },
}

MINI_ARC_DURATION = {
    "target_sec": 60,
    "min_sec": 48.0,
    "max_sec": 72.0,
    "target_words": "130-155",
    "min_words": 115,
    "min_scenes": 8,
    "scene_count": 9,
    "rehook_detik": [5, 12, 20, 35, 48],
}

RECURRING_MOTIFS = (
    "amplop segel merah",
    "lubang kunci kuningan",
    "jarum jam pukul sepuluh",
    "stempel tinta biru",
)

IN_WORLD_TOMORROW_PROMISES = (
    "Besok jam sepuluh malam, ada pintu lain yang kebuka.",
    "Cerita berikutnya tayang besok pukul sepuluh. Jangan sampai telat.",
    "Jam sepuluh besok malam, kita buka amplop berikutnya.",
    "Pukul sepuluh besok malam, rahasia lain menunggu giliran dibuka.",
)

CHANNEL_DESCRIPTION_PROMISE = "Cerita mustahil baru tiap hari pukul 22.00 WIB."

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
PAUSE_CONTEXT_SHIFT = 0.60      # Jeda jelas saat berpindah waktu / tempat / sudut konteks
PAUSE_BEFORE_TWIST = 0.55       # Jeda tegang sebelum pengungkapan twist / pengkhianatan
PAUSE_FAST_ACTION = 0.22        # Jeda rapat saat kejar-kejaran / aksi beruntun
PAUSE_ACTION_BEAT = 0.25        # Jeda ketukan per gerakan fisik berurutan dalam satu adegan
PAUSE_ELLIPSIS_HOLD = 0.48      # Jeda suspens saat '...' atau '—' di tengah kalimat
PAUSE_SENTENCE_END = 0.32       # Jeda antar kalimat di dalam satu adegan
PAUSE_QUESTION_END = 0.48       # Jeda setelah tanda tanya '?' agar pendengar berpikir
PAUSE_DIALOGUE_CUE = 0.24       # Jeda napas sebelum/sesudah dialog petik karakter
PAUSE_CONTRAST_CLAUSE = 0.26    # Jeda napas sebelum kata kontras (tapi/namun/ternyata)
PAUSE_CLAUSE_BREATH = 0.23      # Jeda napas setelah klausa pembuka konteks (Selama..., Di..., Pas...)
PAUSE_COLON_REVEAL = 0.30       # Jeda penekanan sebelum pengungkapan setelah titik dua ':'

# Jeda antar request gratis Pollinations Text API (rate limit 1 request / 45 detik per IP)
LLM_COOLDOWN_SECONDS = 46

# Preset Suara Bahasa Indonesia (Microsoft Edge TTS - 100% Gratis)
# Pitch diturunkan dan tempo dibuat mantap agar vokal lebih dalam, hangat, dan sinematik
VOICE_PRESETS = {
    "male_energetic": {"voice": "id-ID-ArdiNeural", "rate": "+1%", "pitch": "-3Hz", "label": "Cowok Storyteller (Ardi)"},
    "female_energetic": {"voice": "id-ID-GadisNeural", "rate": "+1%", "pitch": "-1Hz", "label": "Cewek Storyteller (Gadis)"},
    "male_narrator": {"voice": "id-ID-ArdiNeural", "rate": "-4%", "pitch": "-6Hz", "label": "Narator Sinematik (Ardi)"},
    "female_expressive": {"voice": "id-ID-GadisNeural", "rate": "-2%", "pitch": "-3Hz", "label": "Narator Ekspresif (Gadis)"},
}

# Modulasi Nada & Tempo per Momen Cerita (delta relatif terhadap VOICE_PRESETS)
TONE_PROFILES = {
    "hook": {"rate_delta": 0, "pitch_delta": -1},        # Tegas, dalam & memikat di 3 detik awal
    "narration": {"rate_delta": -1, "pitch_delta": -1},  # Mantap, berwibawa, nyaman didengar
    "suspense": {"rate_delta": -7, "pitch_delta": -5},   # Lebih lambat, rendah & merinding saat misteri/tegang
    "action": {"rate_delta": 5, "pitch_delta": 1},       # Cepat & intens tanpa cempreng saat aksi/panik
    "twist": {"rate_delta": -6, "pitch_delta": -4},      # Berat & menohok saat pengungkapan/plot twist
    "emotional": {"rate_delta": -7, "pitch_delta": -3},  # Pelan, hangat, dan menyentuh secara emosional
    "dialogue": {"rate_delta": 1, "pitch_delta": -4},    # Kontras berkarakter pada kutipan tokoh
    "closing": {"rate_delta": -5, "pitch_delta": -3},    # Tenang, menggema & mengundang tanya di akhir
}

# Kamus Ekspresi & Gestur Mikro Standar Animasi 3D (Script-as-Director Blueprint)
EXPRESSION_DICTIONARY = {
    "SHOCK": {
        "tag": "[EXPR: SHOCK]",
        "label": "Terkejut / Kaget",
        "eyes_brows": "Alis terangkat cepat, kelopak mata melebar (120%), pupil mengecil dengan pantulan cahaya tajam di bola mata.",
        "mouth": "Mulut sedikit terbuka menahan napas membentuk huruf 'O' kecil.",
        "head_hands": "Bahu berputar 15-25 derajat (pose 3/4), kepala tersentak mundur (hold 0.3s), tangan refleks menahan di depan dada.",
        "tone_hint": "twist",
    },
    "SMIRK": {
        "tag": "[EXPR: SMIRK]",
        "label": "Senyum Miring / Percaya Diri",
        "eyes_brows": "Mata menyipit percaya diri (80%), satu alis terangkat tinggi, satu alis stabil.",
        "mouth": "Sudut bibir kanan terangkat asimetris membentuk seringai tipis tanpa membuka gigi.",
        "head_hands": "Bahu bersudut 15-25 derajat (pose 3/4), dagu sedikit naik 8-10 derajat, satu tangan masuk aktif ke saku hoodie.",
        "tone_hint": "narration",
    },
    "SUSPICIOUS": {
        "tag": "[EXPR: SUSPICIOUS]",
        "label": "Curiga / Menyelidiki",
        "eyes_brows": "Alis mengerut rapat ke tengah, mata menyipit (65%) melirik ke samping tanpa menolehkan kepala penuh.",
        "mouth": "Bibir mengatup datar tegang atau ditarik tipis ke satu sisi.",
        "head_hands": "Bahu bersudut 15-25 derajat condong ke depan, jari menyentuh dagu atau menahan tepi objek.",
        "tone_hint": "suspense",
    },
    "PANIC": {
        "tag": "[EXPR: PANIC]",
        "label": "Panik / Terdesak",
        "eyes_brows": "Mata melebar gelisah (darting eyes kiri-kanan), alis bagian dalam terangkat tegang.",
        "mouth": "Mulut terbuka tegang sambil menarik napas pendek.",
        "head_hands": "Bahu naik-turun cepat mengikuti napas (pose 3/4 15-25 derajat), tangan menepis udara atau menahan dinding.",
        "tone_hint": "action",
    },
    "FOCUS": {
        "tag": "[EXPR: FOCUS]",
        "label": "Tegang / Waspada",
        "eyes_brows": "Mata terkunci tajam pada satu titik target, alis turun menekan rata.",
        "mouth": "Bibir terkatup mantap, garis rahang mengeras.",
        "head_hands": "Bahu miring 15-25 derajat (kuda-kuda 3/4), satu tangan bersiap meraih objek atau menggenggam saku.",
        "tone_hint": "suspense",
    },
    "REALIZATION": {
        "tag": "[EXPR: REALIZATION]",
        "label": "Tersadar / Paham",
        "eyes_brows": "Pupil mengecil fokus seketika saat kelopak melebar cepat dari posisi menyipit (0.2s hold 0.3s).",
        "mouth": "Bibir sedikit terbuka menahan napas terkejut sebelum berucap ('ha!').",
        "head_hands": "Bahu berputar 15-25 derajat terangkat tipis, dagu terangkat cepat menanggapi petunjuk.",
        "tone_hint": "twist",
    },
}

# Standar Preset Mood & Aturan Warna 60-30-10 (Sinematografi Terukur YouTube Shorts - Aman di HP 50%)
MOOD_PRESETS = {
    "misteri_malam": {
        "key": "misteri_malam",
        "label": "Misteri / Sci-Fi / Malam",
        "bg_60": "60% Latar Desaturated (sat 15%-30%): Biru malam gelap (#0B101B), abu-abu beton (#1C222D), hijau lumut gelap (#121D1A).",
        "char_30": "30% Karakter (sat 40%-60%): Kontras nilai terang/gelap berlawanan latar (mis. hoodie putih #E8ECF2 atau jaket gelap #1E242B ber-rim light).",
        "accent_10": "10% Aksen Fokus (sat 80%-100%): Neon merah (#FF2A4B), hologram cyan (#00E5FF), emas (#FFD000).",
        "ambient_range": "18%-25% (siluet dinding/loker terbaca, dilarang 0% pitch black)",
        "ambient_en": "22% ambient background lift so dark room walls remain readable without pitch black",
        "default_shadow_ratio": "4:1",
        "bg_tone_en": "desaturated 15-30% deep midnight blue and dark concrete slate tones",
    },
    "siang_komedi": {
        "key": "siang_komedi",
        "label": "Siang / Kantor / Komedi",
        "bg_60": "60% Latar Desaturated (sat 15%-30%): Abu-abu hangat (#D6D9DF), krem redup (#E4DFD5), biru pastel pucat (#C8D3E0).",
        "char_30": "30% Karakter (sat 40%-60%): Pakaian kontras tegas terhadap latar terang (mis. jaket gelap #1E242B atau aksen warna karakter terukur).",
        "accent_10": "10% Aksen Fokus (sat 80%-100%): Emas/kuning (#FFD000), hologram cyan (#00E5FF), peringatan merah (#FF2A4B).",
        "ambient_range": "65%-75% (indoor/siang terang nyaman di HP 50%)",
        "ambient_en": "68% clean indoor daylight ambient lift tuned for 50% mobile screen brightness",
        "default_shadow_ratio": "2:1",
        "bg_tone_en": "desaturated 15-30% warm light gray and muted pastel beige tones",
    },
}

CINEMATOGRAPHY_STANDARDS = {
    "key_light": "65%-75% dari sudut samping 45-60 derajat (bukan frontal)",
    "rim_light": "80%-90% ketajaman tipis di rambut, bahu & lengan (0% tumpah ke tengah wajah)",
    "bloom": "Maksimal 20%-25% (inti neon tajam, tanpa kabut putih menyilaukan)",
    "shadow_density": "75%-85% gelap pekat di sudut ruangan memakai kurva kontras S-Curve",
    "ao_contact": "65%-80% aktif di bawah sepatu, dagu/leher, lipatan saku hoodie & sela jari",
    "vignette": "15%-20% penggelapan halus di keempat sudut",
    "roughness": "Kain/hoodie 0.85-0.95 (matte), kulit 0.65-0.75, dinding beton/kayu 0.70-0.85 (noise/bump halus), lantai 0.30-0.45 (semi-reflektif)",
    "depth_fog": "10%-18% di ujung latar + partikel debu mikro (floating dust)",
    "dof_close": "25%-40% blur latar belakang (Close-Up / Ultra Close-Up)",
    "dof_wide": "10%-18% separasi depth ringan (Wide / Medium)",
    "subtitle_safe_zone": "68%-72% dari atas layar (aman di atas UI deskripsi Shorts)",
    "transition_pacing": "~80% Hard Cut tepat di jeda napas | ~20% Whip Pan / Zoom Punch saat perubahan emosi mendadak",
}

# Direktori Output & Histori
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
AUDIO_DIR = os.path.join(OUTPUT_DIR, "audio")
SCRIPTS_DIR = os.path.join(OUTPUT_DIR, "scripts")
HISTORY_DIR = os.path.join(BASE_DIR, "history")
HISTORY_FILE = os.path.join(HISTORY_DIR, "sent_topics.json")
SERIES_STATE_FILE = os.path.join(HISTORY_DIR, "series_state.json")
CHARACTERS_FILE = os.path.join(HISTORY_DIR, "characters.json")
VALIDATOR_LOG_FILE = os.path.join(HISTORY_DIR, "validator_rejections.jsonl")

os.makedirs(AUDIO_DIR, exist_ok=True)
os.makedirs(SCRIPTS_DIR, exist_ok=True)
os.makedirs(HISTORY_DIR, exist_ok=True)
