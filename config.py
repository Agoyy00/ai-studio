import os

# Konfigurasi Dimensi Video (Shorts / Reels / TikTok 9:16)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
FPS = 30

# Preset Style Visual Animasi
VISUAL_STYLES = {
    "pixar-3d": "3D Pixar animation style, Disney modern render, vibrant colors, expressive character, subsurface scattering, cinematic lighting, cute and detailed, octane render 8k",
    "anime-cinematic": "Makoto Shinkai anime style, vibrant sky, gorgeous aesthetic, detailed 2D animation, high quality Japanese anime key visual, 4k",
    "cyberpunk-comic": "Stylized comic book animation, Spider-Verse style, bold outlines, neon color palette, halftone textures, dynamic action pose",
    "claymation-dark": "Tim Burton style stop-motion claymation, detailed miniature handmade look, moody atmospheric lighting, whimsical and mysterious",
    "retro-cartoon": "1990s retro anime aesthetic, nostalgic warm tones, cel-shaded, hand-drawn film grain look"
}

# Preset Suara Bahasa Indonesia (Microsoft Edge TTS - 100% Gratis)
VOICE_PRESETS = {
    "female_expressive": "id-ID-GadisNeural",
    "male_narrator": "id-ID-ArdiNeural"
}

# Direktori Output
OUTPUT_DIR = os.path.join(os.getcwd(), "output")
SCENES_DIR = os.path.join(OUTPUT_DIR, "scenes")
os.makedirs(SCENES_DIR, exist_ok=True)
