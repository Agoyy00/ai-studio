import os

# Konfigurasi Dimensi Video (Shorts / Reels / TikTok 9:16)
VIDEO_WIDTH = 720
VIDEO_HEIGHT = 1280
FPS = 30

# Preset Style Visual Animasi
VISUAL_STYLES = {
    "sabian-3d": "stylized 3D animated movie frame, modern Blender and Pixar style, clean smooth shading, expressive face, dramatic cinematic lighting, vibrant colors, crisp 3D render, no text, no watermark",
    "pixar-3d": "3D Pixar Disney modern animation render, cute expressive character, subsurface scattering, vibrant cinematic lighting, ultra detailed, no text, no watermark",
    "anime-cinematic": "modern high-budget Japanese anime film still, Makoto Shinkai aesthetic, dynamic lighting, expressive character, sharp lineart, no text, no watermark",
    "cyberpunk-comic": "Spider-Verse stylized 3D comic animation, bold rim lighting, vibrant neon palette, dynamic cinematic angle, no text, no watermark",
    "claymation-dark": "Tim Burton style 3D stop-motion claymation, handcrafted miniature look, dramatic atmospheric lighting, no text, no watermark"
}

# Preset Suara Bahasa Indonesia (Microsoft Edge TTS - 100% Gratis & Tempo Shorts Cepat)
VOICE_PRESETS = {
    "male_energetic": {"voice": "id-ID-ArdiNeural", "rate": "+15%", "pitch": "+2Hz"},
    "female_energetic": {"voice": "id-ID-GadisNeural", "rate": "+14%", "pitch": "+2Hz"},
    "male_narrator": {"voice": "id-ID-ArdiNeural", "rate": "+13%", "pitch": "+1Hz"},
    "female_expressive": {"voice": "id-ID-GadisNeural", "rate": "+13%", "pitch": "+2Hz"}
}

# Direktori Output
OUTPUT_DIR = os.path.join(os.getcwd(), "output")
SCENES_DIR = os.path.join(OUTPUT_DIR, "scenes")
os.makedirs(SCENES_DIR, exist_ok=True)
