import unittest

from agents.scriptwriter import (
    CURATED_STORY_VAULT,
    SERIES_VAULT,
    ScriptwriterAgent,
    _normalize_std_emotion,
    _validate_ai_script_payload,
    build_mini_arc_compilation,
    derive_premise_from_vo,
)
from agents.scriptwriter.director import _pad_short_scenes
from agents.scriptwriter.prompts import build_mini_arc_prompt, build_standalone_prompt
from agents.scriptwriter.retention import _truncate_at_word


class TestScriptwriterParser(unittest.TestCase):
    def test_emotion_synonyms_map_realisasi_and_fokus(self):
        self.assertEqual(_normalize_std_emotion("realisasi"), "kaget")
        self.assertEqual(_normalize_std_emotion("fokus"), "tegang")
        self.assertEqual(_normalize_std_emotion("unknown_emotion"), "netral")

    def test_truncate_at_word_avoids_mid_word_cut(self):
        text = "kenapa mata bayangan itu memantulkan wajahku sendiri di kaca"
        cut = _truncate_at_word(text, max_chars=38)
        self.assertLessEqual(len(cut), 38)
        self.assertTrue(text.startswith(cut))
        self.assertFalse(cut.endswith("w"))  # tidak terpotong di tengah 'wajahku'

    def test_validator_normalizes_emotion_synonyms_and_allows_tolerance(self):
        payload = {
            "title": "Jam Dinding Ruang Rapat Terbalik",
            "vo_segments": [{"scene_id": 1, "speaker": "narator", "text": "Tes", "emotion": "realisasi"}],
            "scenes": [
                {"scene_id": i, "vo": f"Jam dinding ruang rapat berputar terbalik tepat saat pukul sepuluh adegan {i} mulai berjalan cepat."}
                for i in range(1, 10)  # 9 scenes (>= 10 - 1 tolerance!)
            ],
        }
        errs = _validate_ai_script_payload(
            payload,
            source_title="Jam Dinding Ruang Rapat Terbalik",
            source_premise="Jam dinding di ruang rapat kantor terus berputar terbalik",
            min_words=130,
            min_scenes=10,
        )
        self.assertEqual(errs, [])
        self.assertEqual(payload["vo_segments"][0]["emotion"], "kaget")
        padded = _pad_short_scenes(payload["scenes"], min_count=10)
        self.assertEqual(len(padded), 10)

    def test_modular_imports_and_prompt_builders_work(self):
        self.assertIn("aura_kosong", CURATED_STORY_VAULT)
        self.assertTrue(SERIES_VAULT)
        sw = ScriptwriterAgent()
        prem = derive_premise_from_vo([{"voiceover": "Jam ruang rapat berputar mundur."}, {"voiceover": "Semua angka berubah nyata."}])
        self.assertIn("Jam ruang rapat", prem)

        p_standalone = build_standalone_prompt(
            title="Tes", niche="Misteri", premise="Premis tes", dur_cfg={"label": "A", "scene_count": 12, "target_words": "180-210"},
            is_compact=True, is_narrator=False, rot_char={"name": "Arga", "character_sheet": "Arga", "character_sheet_id": "Arga", "personality": "kalem", "voice_profile": {"desc": "tegas"}},
            recent_char_names="", taken_series_names=set(), blocked_motifs="", avoid_ctx="", archetype_pick="object_anomaly", motif_hint="amplop", idea={},
        )
        self.assertIn("WAJIB TEPAT 12 objek", p_standalone)
        self.assertLess(len(p_standalone), 1300)
        p_mini = build_mini_arc_prompt(title="Arc Tes", niche="Misteri", char_bible="Bima (20yo)", part_num=2, summary="P1", last_cliff="Ada surat?", open_loops=[])
        self.assertIn("MINI-ARC PART 2/3", p_mini)
        comp = build_mini_arc_compilation([], {"series_id": "s1", "title": "Arc Tes", "niche": "Misteri"})
        self.assertIn("Cerita Lengkap", comp["longform_title"])

    def test_variant_b_narrator_fallback_fits_duration_gate(self):
        from agents.llm_client import LLMClient
        from agents.script_qa import ScriptQAAgent

        self.assertTrue(LLMClient().uses_concise_script_schema())
        sw = ScriptwriterAgent()
        qa = ScriptQAAgent()
        idea_nar = {
            "id": "nar_fb_var_b_test",
            "format": "narrator_third",
            "title": "Arsitek Bayangan: Pilihan Terakhir di Balik Cetak Biru Hujan",
            "niche": "thriller moral dilemma",
            "premise": "Seorang arsitek menemukan cetak biru bangunan yang memprediksi kejadian hujan mematikan.",
            "default_voice": "male_narrator",
        }
        sc = sw.write_standalone_script(idea_nar, allow_ai=False, duration_variant="B")
        rep = qa.evaluate(sc, run_llm_audit=False)
        self.assertTrue(rep["hard_gates"]["story_concept_ok"], rep)
        self.assertLessEqual(rep["est_duration_sec"], 74.0, rep)

    def test_standalone_rejects_series_cliffhanger_and_mini_arc_fallback_is_diverse(self):
        from agents.scriptwriter.templates.fallback import _build_mini_arc_fallback_beats

        bad_standalone = {
            "title": "Kotak Kunci Bengkel Malam",
            "scenes": [
                {"scene_id": i, "vo": f"Kotak kunci bengkel malam dibuka pelan saat pintu mulai bergetar hebat adegan {i}."}
                for i in range(1, 10)
            ]
            + [{"scene_id": 10, "vo": "Kotak kunci bengkel malam ternyata kosong melompong di atas meja kayu! Lanjut Part dua?"}],
        }
        errs = _validate_ai_script_payload(
            bad_standalone,
            source_title="Kotak Kunci Bengkel Malam",
            source_premise="Kotak kunci bengkel malam menyimpan catatan rahasia pemilik sebelumnya",
            is_series=False,
            min_words=100,
            min_scenes=10,
        )
        self.assertTrue(any("payoff tuntas" in e.lower() for e in errs), errs)

        _, _, _, _, b1 = _build_mini_arc_fallback_beats("Jam Kota Tua", 1, "Bima (20yo); Rini (21yo)", {})
        _, _, _, _, b2 = _build_mini_arc_fallback_beats("Jam Kota Tua", 2, "Bima (20yo); Rini (21yo)", {})
        _, _, _, _, b3 = _build_mini_arc_fallback_beats("Jam Kota Tua", 3, "Bima (20yo); Rini (21yo)", {})
        self.assertNotIn("baru lima menit pegang sistem", b1[0][0].lower())
        self.assertNotIn("naik dua kali lipat lebih kejam", b2[0][0].lower())
        self.assertNotIn("mengancam menghapus segalanya", b3[0][0].lower())


if __name__ == "__main__":
    unittest.main()
