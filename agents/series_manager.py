import json
import os
import re

SERIES_DIR = os.path.join(os.getcwd(), "series")
os.makedirs(SERIES_DIR, exist_ok=True)


class SeriesManager:
    """Karyawan AI: Pengelola Memori Serial Ber-Part (Story Bible & Draft State)"""
    def __init__(self):
        self.role = "Series Showrunner & Continuity Manager"

    def _get_series_path(self, series_id: str) -> str:
        safe_id = re.sub(r'[^a-zA-Z0-9_-]', '_', series_id.strip().lower()) or "default_series"
        return os.path.join(SERIES_DIR, f"{safe_id}.json")

    def load_or_create(self, series_id: str, topic: str = None, style: str = "sabian-3d") -> dict:
        path = self._get_series_path(series_id)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            print(f"📚 [{self.role}]: Memuat serial '{data.get('title')}' (Saat ini: Part {data.get('current_part', 1)})")
            return data

        # Buat file memori serial baru jika series_id belum pernah ada
        title = topic.strip() if (topic and topic.strip()) else f"Serial Misteri: {series_id.replace('_', ' ').title()}"
        new_series = {
            "series_id": series_id,
            "title": title,
            "niche": "Storytelling Serial 1 Menit",
            "style": style or "sabian-3d",
            "character_bible": "Raka (Indonesian teenage boy, messy black hair, big expressive eyes, white oversized hoodie, dark pants); Mysterious Ally (teenage girl in dark blue jacket)",
            "main_character": "Raka, an Indonesian teenage boy with messy black hair, big expressive eyes, wearing a white oversized hoodie and dark pants",
            "current_part": 1,
            "story_summary": "",
            "last_cliffhanger": "",
            "pending_drafts": [],
            "last_telegram_update_id": 0
        }
        self.save(new_series)
        print(f"🆕 [{self.role}]: Serial baru '{title}' berhasil dibuat (Mulai dari Part 1).")
        return new_series

    def save(self, series_data: dict):
        path = self._get_series_path(series_data["series_id"])
        with open(path, "w", encoding="utf-8") as f:
            json.dump(series_data, f, ensure_ascii=False, indent=2)

    def advance_part(self, series_data: dict, chosen_draft: dict):
        """Catat hasil part yang baru diproduksi ke memori jangka panjang & naikkan nomor Part."""
        part_num = series_data.get("current_part", 1)
        part_summary = chosen_draft.get("part_summary") or chosen_draft.get("premise", "")
        cliffhanger = chosen_draft.get("cliffhanger", "")

        entry = f"[Part {part_num} - {chosen_draft.get('episode_title', '')}]: {part_summary}"
        prev_summary = series_data.get("story_summary", "").strip()
        series_data["story_summary"] = f"{prev_summary}\n{entry}".strip() if prev_summary else entry
        series_data["last_cliffhanger"] = cliffhanger
        series_data["current_part"] = part_num + 1
        series_data["pending_drafts"] = []
        self.save(series_data)
        print(f"💾 [{self.role}]: Memori Part {part_num} tersimpan! Episode selanjutnya: Part {series_data['current_part']}.")
