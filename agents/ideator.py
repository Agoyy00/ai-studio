import random

VIRAL_PRESET_STORIES = [
    {
        "title": "Kucing Detektif & Misteri Ikan Hologram",
        "niche": "Sci-Fi Komedi Animasi",
        "logline": "Di kota futuristik Jakarta tahun 2099, seekor kucing cyborg menyelidiki hilangnya ikan asin paling langka di dunia.",
        "style": "pixar-3d"
    },
    {
        "title": "Robot Tua yang Belajar Menanam Bunga",
        "niche": "Emosional / Heartwarming",
        "logline": "Sebuah robot pembersih sampah di planet terlantar menemukan satu-satunya bibit bunga mawar dan melindunginya dari badai pasir.",
        "style": "pixar-3d"
    },
    {
        "title": "Bayangan yang Menolak Mengikuti Tuannya",
        "niche": "Misteri Fantasi Unik",
        "logline": "Suatu pagi, bayangan seorang anak laki-laki memutuskan untuk berhenti menirunya dan justru mengajaknya berpetualang ke dunia cermin.",
        "style": "anime-cinematic"
    },
    {
        "title": "Koki Cilik di Dunia Monster",
        "niche": "Fantasi Komedi",
        "logline": "Seorang anak manusia tersesat di restoran monster dan harus memasak hidangan terenak agar tidak dijadikan menu utama.",
        "style": "pixar-3d"
    }
]

class IdeatorAgent:
    """Karyawan AI: Riset Ide & Konsep Viral"""
    def __init__(self):
        self.role = "Creative Director & Trend Researcher"

    def brainstorm(self, topic: str = None) -> dict:
        print(f"🎬 [{self.role}]: Sedang meracik konsep cerita menarik...")
        if topic:
            return {
                "title": f"Misteri: {topic}",
                "niche": "Petualangan Animasi",
                "logline": f"Kisah animasi pendek seru seputar {topic} dengan plot twist tak terduga.",
                "style": "pixar-3d"
            }
        
        # Pilihan acak dari preset cerita viral
        chosen = random.choice(VIRAL_PRESET_STORIES)
        print(f"✨ Ide terpilih: '{chosen['title']}' ({chosen['niche']})")
        return chosen
