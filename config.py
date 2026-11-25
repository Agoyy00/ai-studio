import os

# Konfigurasi Dimensi Video (Shorts / Reels / TikTok 9:16)
VIDEO_WIDTH = 720
VIDEO_HEIGHT = 1280
FPS = 30

# === KARAKTER 3D (GLB Models) ===
CHAR_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "characters")

# Daftar karakter tersedia (nama file tanpa .glb)
CHARACTERS = {
    "Kotak_Bimo": "Karakter utama laki-laki (blocky boy)",
    "Kotak_Boti": "Karakter robot kecil / sidekick",
    "Kotak_Oyen": "Kucing oren (comic relief / pet)",
    "Kotak_PakJoko": "Guru / orang dewasa",
    "Kotak_Sari": "Karakter perempuan (blocky girl)",
}

# === ANIMASI PRESET ===
ANIMATION_PRESETS = {
    "idle": "Diam dengan gerakan nafas halus",
    "talking": "Berbicara dengan gerakan kepala",
    "walk": "Berjalan maju",
    "run": "Berlari dengan bouncing",
    "shocked": "Reaksi kaget mundur",
    "angry": "Marah dengan gestur agresif",
    "heroic_pose": "Pose heroik naik dramatis",
    "look_around": "Menoleh kanan-kiri gelisah",
    "sitting": "Duduk dengan gerakan halus",
    "celebrate": "Lompat merayakan",
}

# === ENVIRONMENT MAP ===
ENVIRONMENT_MAP = {
    "school_hallway": "Koridor sekolah dengan loker",
    "classroom": "Ruang kelas dengan meja",
    "outdoor_courtyard": "Halaman luar hijau dengan langit biru",
    "dark_room": "Ruangan gelap misterius",
    "sky_dramatic": "Langit dramatis (sunset/storm)",
    "night_city": "Kota malam dengan neon",
}

# Preset Style Visual (tetap ada untuk fallback dan metadata)
VISUAL_STYLES = {
    "blender-3d": "3D Blender rendered animation with simple blocky characters, dikotaku style, clean cel-shading, vibrant colors",
    "sabian-3d": "stylized 3D animated movie frame, modern Blender and Pixar style, clean smooth shading, expressive face, dramatic cinematic lighting, vibrant colors, crisp 3D render, no text, no watermark",
    "pixar-3d": "3D Pixar Disney modern animation render, cute expressive character, subsurface scattering, vibrant cinematic lighting, ultra detailed, no text, no watermark",
    "anime-cinematic": "modern high-budget Japanese anime film still, Makoto Shinkai aesthetic, dynamic lighting, expressive character, sharp lineart, no text, no watermark",
    "cyberpunk-comic": "Spider-Verse stylized 3D comic animation, bold rim lighting, vibrant neon palette, dynamic cinematic angle, no text, no watermark",
    "claymation-dark": "Tim Burton style 3D stop-motion claymation, handcrafted miniature look, dramatic atmospheric lighting, no text, no watermark",
}

# Preset Suara Bahasa Indonesia (Microsoft Edge TTS - 100% Gratis & Tempo Shorts Cepat)
VOICE_PRESETS = {
    "male_energetic": {"voice": "id-ID-ArdiNeural", "rate": "+15%", "pitch": "+2Hz"},
    "female_energetic": {"voice": "id-ID-GadisNeural", "rate": "+14%", "pitch": "+2Hz"},
    "male_narrator": {"voice": "id-ID-ArdiNeural", "rate": "+13%", "pitch": "+1Hz"},
    "female_expressive": {"voice": "id-ID-GadisNeural", "rate": "+13%", "pitch": "+2Hz"},
}

# Direktori Output
OUTPUT_DIR = os.path.join(os.getcwd(), "output")
SCENES_DIR = os.path.join(OUTPUT_DIR, "scenes")
os.makedirs(SCENES_DIR, exist_ok=True)
