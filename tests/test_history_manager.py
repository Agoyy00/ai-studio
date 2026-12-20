import json
import os
import tempfile
import unittest

from agents.history_manager import (
    HistoryManager,
    clean_fallback_history,
    filter_active_fingerprints,
)


class TestHistoryManager(unittest.TestCase):
    def test_fallback_scripts_are_not_recorded_into_fingerprints_or_blacklist(self):
        with tempfile.TemporaryDirectory() as tmp:
            hm = HistoryManager(
                history_path=os.path.join(tmp, "sent_topics.json"),
                series_path=os.path.join(tmp, "series_state.json"),
                characters_path=os.path.join(tmp, "characters.json"),
            )
            data = hm.load()
            scripts = [
                {
                    "idea_id": "proc_pov_first_99",
                    "title": "Naskah Darurat Template",
                    "source": "Fallback",
                    "is_series": False,
                    "scenes": [{"scene_id": 1, "voiceover": "Cerita darurat tentang kantor pengawas malam."}],
                },
                {
                    "idea_id": "ai_pov_fresh_1",
                    "title": "Lift Rahasia Menuju Lantai Hujan",
                    "source": "AI",
                    "is_series": False,
                    "scenes": [{"scene_id": 1, "voiceover": "Lift kantor tiba-tiba turun ke lantai basement penuh hujan deras."}],
                },
            ]
            updated = hm.record_batch(data, scripts, "2026-12-20")
            self.assertIn("Lift Rahasia Menuju Lantai Hujan", updated["sent_titles"])
            self.assertNotIn("Naskah Darurat Template", updated["sent_titles"])
            self.assertEqual(len(updated["fingerprints"]), 1)
            self.assertEqual(updated["fingerprints"][0]["source"], "ai")
            self.assertEqual(updated["fingerprints"][0]["idea_id"], "ai_pov_fresh_1")

    def test_filter_and_clean_fallback_history_dec_16_18(self):
        sample = {
            "sent_ids": ["proc_pov_first_1", "season_5_peta_part_1", "ai_real_1"],
            "sent_titles": ["Peta: Awal Aturan Mustahil & Harga Pertama", "Jam Dinding Ruang Rapat"],
            "fingerprints": [
                {"title": "Peta: Awal Aturan Mustahil & Harga Pertama", "idea_id": "season_5_peta_part_1", "date": "2026-12-16", "fingerprint": {"setting": "kantor"}},
                {"title": "Template Lama", "idea_id": "proc_narrator_third_5", "date": "2026-12-18", "fingerprint": {"setting": "hutan"}},
                {"title": "Jam Dinding Ruang Rapat", "idea_id": "ai_real_1", "date": "2026-12-18", "fingerprint": {"setting": "kantor"}},
            ],
            "visual_fingerprints": [
                {"title": "Peta: Awal Aturan Mustahil & Harga Pertama", "date": "2026-12-16"},
                {"title": "Jam Dinding Ruang Rapat", "date": "2026-12-18"},
            ],
        }
        active = filter_active_fingerprints(sample["fingerprints"])
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["idea_id"], "ai_real_1")

        cleaned, removed = clean_fallback_history(sample)
        self.assertEqual(removed, 2)
        self.assertEqual(cleaned["sent_titles"], ["Jam Dinding Ruang Rapat"])
        self.assertEqual(len(cleaned["fingerprints"]), 1)

    def test_live_sent_topics_json_is_valid_and_has_no_dec16_18_fallbacks(self):
        with open(os.path.join("history", "sent_topics.json"), "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertIsInstance(data.get("fingerprints"), list)
        active = filter_active_fingerprints(data["fingerprints"])
        dec_16_18_left = [
            fp for fp in data["fingerprints"]
            if fp.get("date") in ("2026-12-16", "2026-12-17", "2026-12-18") and fp not in active
        ]
        self.assertEqual(dec_16_18_left, [])


if __name__ == "__main__":
    unittest.main()
