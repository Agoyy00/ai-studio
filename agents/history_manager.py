import json
import os
from config import HISTORY_FILE


class HistoryManager:
    """Menyimpan daftar ide & judul naskah yang sudah pernah dikirim agar tidak berulang."""

    def __init__(self, path: str = HISTORY_FILE):
        self.path = path

    def load(self) -> dict:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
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
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        # Simpan maksimal 100 histori terakhir agar file tetap ringan
        clean = {
            "sent_ids": data.get("sent_ids", [])[-100:],
            "sent_titles": data.get("sent_titles", [])[-100:],
            "last_sent_wib": data.get("last_sent_wib", ""),
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)

    def record_batch(self, data: dict, scripts: list, wib_date_str: str) -> dict:
        sent_ids = list(data.get("sent_ids", []))
        sent_titles = list(data.get("sent_titles", []))
        for sc in scripts:
            sid = sc.get("idea_id")
            title = sc.get("title")
            if sid and sid not in sent_ids:
                sent_ids.append(sid)
            if title and title not in sent_titles:
                sent_titles.append(title)
        data["sent_ids"] = sent_ids[-100:]
        data["sent_titles"] = sent_titles[-100:]
        data["last_sent_wib"] = wib_date_str
        self.save(data)
        return data
