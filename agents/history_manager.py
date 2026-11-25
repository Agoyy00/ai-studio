import json
import os
from config import HISTORY_FILE, SERIES_STATE_FILE


# Daftar serial jangka panjang (tiap Season berisi beberapa Part yang bersambung penuh psikologi penasaran)
SERIES_CATALOG = [
    {
        "series_id": "aura_nol_kronik",
        "title": "Pemilik Aura Nol: Rahasia di Bawah Sekolah",
        "niche": "Serial Fantasi Misteri / Aksi",
        "default_voice": "male_energetic",
        "visual_style": "3D Pixar-meets-anime cinematic lighting, glowing holographic aura effects, expressive faces",
        "character_bible": "Raka (17yo Indonesian boy, messy black hair, oversized white hoodie, dark cargo pants); Vina (sharp-eyed girl in purple bomber jacket, glowing cyan dagger); Principal Wardana (ominous tall man in dark suit with golden monocle)",
        "total_planned_parts": 5,
    },
    {
        "series_id": "kontrak_jam_tiga",
        "title": "Aturan Terlarang Asrama Jam 03.00 Pagi",
        "niche": "Serial Thriller Misteri / Psikologis",
        "default_voice": "male_narrator",
        "visual_style": "atmospheric dark anime film aesthetic, cold moonlight shadows, glowing red digital clock accents",
        "character_bible": "Arga (college freshman, dark gray jacket, carrying a flashlight); Tari (smart female neighbor in yellow cardigan); Penjaga Koridor (tall faceless figure in tattered raincoat)",
        "total_planned_parts": 5,
    },
    {
        "series_id": "aplikasi_pengubah_nasib",
        "title": "Aplikasi Merah yang Bisa Ngedit Kenyataan",
        "niche": "Serial Sci-Fi Twist / Komedi Gelap",
        "default_voice": "female_energetic",
        "visual_style": "vibrant modern 3D stylized animation, neon smartphone UI holograms, dynamic city lighting",
        "character_bible": "Nadia (expressive young woman in denim jacket holding glowing red smartphone); Bimo (loyal goofy best friend in orange varsity jacket); Mr. Zero (mysterious voice behind app notifications)",
        "total_planned_parts": 5,
    },
]


class HistoryManager:
    """Mengelola histori naskah standalone yang sudah terkirim & memori berkelanjutan untuk Serial."""

    def __init__(self, history_path: str = HISTORY_FILE, series_path: str = SERIES_STATE_FILE):
        self.history_path = history_path
        self.series_path = series_path

    def load(self) -> dict:
        if os.path.exists(self.history_path):
            try:
                with open(self.history_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return {
                        "sent_ids": list(data.get("sent_ids", [])),
                        "sent_titles": list(data.get("sent_titles", [])),
                        "last_sent_wib": data.get("last_sent_wib", ""),
                    }
            except Exception:
                pass
        return {"sent_ids": [], "sent_titles": [], "last_sent_wib": ""}

    def save(self, data: dict):
        os.makedirs(os.path.dirname(self.history_path), exist_ok=True)
        clean = {
            "sent_ids": data.get("sent_ids", [])[-120:],
            "sent_titles": data.get("sent_titles", [])[-120:],
            "last_sent_wib": data.get("last_sent_wib", ""),
        }
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)

    def record_batch(self, data: dict, scripts: list, wib_date_str: str) -> dict:
        sent_ids = list(data.get("sent_ids", []))
        sent_titles = list(data.get("sent_titles", []))
        for sc in scripts:
            if sc.get("is_series"):
                continue
            sid = sc.get("idea_id")
            title = sc.get("title")
            if sid and sid not in sent_ids:
                sent_ids.append(sid)
            if title and title not in sent_titles:
                sent_titles.append(title)
        data["sent_ids"] = sent_ids[-120:]
        data["sent_titles"] = sent_titles[-120:]
        data["last_sent_wib"] = wib_date_str
        self.save(data)
        return data

    # --- Manajemen Memori Serial Berkelanjutan ---
    def _build_series_state(self, catalog_idx: int) -> dict:
        cat = SERIES_CATALOG[catalog_idx % len(SERIES_CATALOG)]
        return {
            "catalog_index": catalog_idx % len(SERIES_CATALOG),
            "series_id": cat["series_id"],
            "title": cat["title"],
            "niche": cat["niche"],
            "default_voice": cat["default_voice"],
            "visual_style": cat["visual_style"],
            "character_bible": cat["character_bible"],
            "total_planned_parts": cat["total_planned_parts"],
            "current_part": 1,
            "story_summary": "",
            "open_loops": [],
            "last_cliffhanger": "",
        }

    def load_series_state(self) -> dict:
        if os.path.exists(self.series_path):
            try:
                with open(self.series_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and data.get("series_id"):
                    return data
            except Exception:
                pass
        state = self._build_series_state(0)
        self.save_series_state(state)
        return state

    def save_series_state(self, state: dict):
        os.makedirs(os.path.dirname(self.series_path), exist_ok=True)
        with open(self.series_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)

    def advance_series_state(self, state: dict, series_script: dict) -> dict:
        """Simpan progres Part terbaru ke memori cerita dan lanjut ke Part berikut (atau Season baru bila tamat)."""
        part_num = int(state.get("current_part", 1))
        total_parts = int(state.get("total_planned_parts", 5))

        if series_script.get("series_format") == "full_arc":
            # Jika baru mengirim versi penuh sekaligus, langsung ganti ke seri baru untuk batch berikutnya
            next_idx = int(state.get("catalog_index", 0)) + 1
            new_state = self._build_series_state(next_idx)
            self.save_series_state(new_state)
            return new_state

        part_summary = series_script.get("part_summary") or series_script.get("premise", "")
        cliff = series_script.get("cliffhanger", "")
        new_loop = series_script.get("open_loop", "")

        entry = f"[Part {part_num} - {series_script.get('episode_title', '')}]: {part_summary}"
        prev = state.get("story_summary", "").strip()
        state["story_summary"] = f"{prev}\n{entry}".strip() if prev else entry
        state["last_cliffhanger"] = cliff

        loops = list(state.get("open_loops", []))
        if new_loop and new_loop not in loops:
            loops.append(new_loop)
        state["open_loops"] = loops[-5:]

        if part_num >= total_parts:
            print(f"🏁 Serial '{state['title']}' tamat di Part {part_num}! Menyiapkan Serial baru untuk jadwal berikutnya...", flush=True)
            next_idx = int(state.get("catalog_index", 0)) + 1
            state = self._build_series_state(next_idx)
        else:
            state["current_part"] = part_num + 1

        self.save_series_state(state)
        return state
