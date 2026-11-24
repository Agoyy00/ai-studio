import random
import urllib.parse
import requests
import json

# Koleksi cerita high-concept 1 menit bergaya Sabian Clips (POV Orang Pertama, Twist Epik)
VIRAL_PRESET_STORIES = [
    {
        "id": "aura_kosong",
        "title": "Semua Orang Punya Aura Kecuali Aku",
        "niche": "Fantasi Sekolah / Plot Twist",
        "logline": "Di dunia ini semua orang lahir dengan warna aura bersinar di kepalanya, tapi pas gue ngaca, kepala gue kosong melompong... sampai monster bayangan muncul!",
        "style": "sabian-3d",
        "character_sheet": "Raka, an Indonesian teenage boy with messy black hair, big expressive eyes, wearing a white oversized hoodie and dark pants"
    },
    {
        "id": "angka_umur",
        "title": "Semua Orang Punya Angka Keberuntungan Kecuali Aku",
        "niche": "Misteri Sci-Fi / Sekolah",
        "logline": "Setiap orang punya angka keberuntungan dari 1 sampai 99 di atas kepala mereka. Angka gue minus 999, bikin satu sekolah menjauh... tapi ternyata angka itu bukan kesialan!",
        "style": "sabian-3d",
        "character_sheet": "Bima, an Indonesian teenage boy with short spiky black hair, expressive eyebrows, wearing a dark blue jacket over a white t-shirt"
    },
    {
        "id": "dunia_bohong",
        "title": "Setiap Gue Bohong, Dunia Berubah Nyata",
        "niche": "Komedi Absurd / Plot Twist",
        "logline": "Awalnya gue kira cuma halusinasi, tapi setiap kali gue ngasal bohong ke temen, kebohongan itu beneran kejadian detik itu juga!",
        "style": "sabian-3d",
        "character_sheet": "Doni, a cheerful Indonesian high school boy with neat black hair, round glasses, wearing a red varsity jacket and jeans"
    }
]


class IdeatorAgent:
    """Karyawan AI: Creative Director & Viral Story Researcher (Gaya Sabian Clips)"""
    def __init__(self):
        self.role = "Creative Director & Trend Researcher"

    def brainstorm(self, topic: str = None) -> dict:
        print(f"🎬 [{self.role}]: Meracik konsep cerita animasi 1 menit bergaya viral Shorts...")
        if topic and topic.strip():
            clean_topic = topic.strip()
            print(f"✨ Topik kustom diterima: '{clean_topic}'")
            return {
                "id": "custom_topic",
                "title": clean_topic,
                "niche": "Storytelling Animasi 1 Menit",
                "logline": f"Kisah POV orang pertama yang seru dan penuh plot twist tentang: {clean_topic}.",
                "style": "sabian-3d",
                "character_sheet": "an Indonesian teenage boy with messy black hair, big expressive eyes, wearing a casual white hoodie and dark pants",
                "is_custom": True
            }

        chosen = random.choice(VIRAL_PRESET_STORIES)
        print(f"✨ Ide viral terpilih: '{chosen['title']}' ({chosen['niche']})")
        return chosen
