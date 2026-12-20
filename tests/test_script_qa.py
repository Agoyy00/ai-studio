import copy
import unittest

from agents.ideator import CONCEPT_POOL
from agents.script_qa import ScriptQAAgent
from agents.scriptwriter import ScriptwriterAgent
from config import MIN_QA_PASS_SCORE


class TestScriptQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sw = ScriptwriterAgent()
        cls.qa = ScriptQAAgent()
        idea = dict(CONCEPT_POOL[0])
        cls.base_script = {**cls.sw.write_standalone_script(idea, allow_ai=False), "source": "AI"}

    def test_valid_script_scores_full_language_and_passes(self):
        rep = self.qa.evaluate(self.base_script, run_llm_audit=False)
        self.assertTrue(rep["passed"], rep)
        self.assertEqual(rep["breakdown"]["language_pts"], 30)
        self.assertTrue(rep["hard_gates"]["language_ok"])

    def test_minor_foreign_leak_uses_graded_penalty_not_binary_68(self):
        mild = copy.deepcopy(self.base_script)
        orig_vo = mild["scenes"][2]["voiceover"].rstrip()
        if orig_vo.endswith((".", "!", "?")):
            mild["scenes"][2]["voiceover"] = f"{orig_vo[:-1]}, pero{orig_vo[-1]}"
        else:
            mild["scenes"][2]["voiceover"] = f"{orig_vo} pero."
        rep = self.qa.evaluate(mild, run_llm_audit=False)
        lang_pts = rep["breakdown"]["language_pts"]
        self.assertGreaterEqual(lang_pts, 24)
        self.assertLessEqual(lang_pts, 28)
        self.assertTrue(rep["hard_gates"]["language_ok"])
        self.assertGreaterEqual(rep["score"], MIN_QA_PASS_SCORE)
        self.assertTrue(rep["passed"], rep)
        self.assertTrue(any(p["gate"] == "Bahasa" and p["severity"] == "minor" for p in rep["penalty_log"]))

    def test_severe_gibberish_fails_language_hard_gate_with_cap_68(self):
        gib = copy.deepcopy(self.base_script)
        gib["scenes"][1]["voiceover"] = "Tiba-tiba qzxcvbnm muncul aneh di kamar itu malam hari."
        rep = self.qa.evaluate(gib, run_llm_audit=False)
        self.assertFalse(rep["hard_gates"]["language_ok"])
        self.assertFalse(rep["passed"])
        self.assertLessEqual(rep["score"], 68)

    def test_fallback_source_is_capped_at_70_and_below_pass_threshold(self):
        fb = {**copy.deepcopy(self.base_script), "source": "Fallback"}
        rep = self.qa.evaluate(fb, run_llm_audit=False)
        self.assertLessEqual(rep["score"], 70)
        self.assertFalse(rep["passed"])

    def test_monoton_rhythm_does_not_fail_gate_and_score_60_74_skips_rewrite(self):
        from unittest.mock import patch

        mono = copy.deepcopy(self.base_script)
        # Buat ritme kalimat seragam panjang mirip namun gate lain tetap sehat
        for idx, sc in enumerate(mono["scenes"]):
            if idx < len(mono["scenes"]) - 1:
                sc["voiceover"] = "Lampu aula sekolah berkedip pelan saat angka merah muncul terang sekali."
        rep_mono = self.qa.evaluate(mono, run_llm_audit=False)
        self.assertTrue(rep_mono["hard_gates"]["vo_expression_ok"], rep_mono["issues"])

        # Skor 60-74 harus dikirim berlabel needs_polish tanpa memicu auto-rewrite
        mid_ai = copy.deepcopy(self.base_script)
        mid_ai["scenes"] = mid_ai["scenes"][:8]
        with patch.object(self.qa.llm, "call_json") as mock_call:
            out = self.qa.review_and_polish(mid_ai, allow_ai=True, deadline_ts=9999999999.0)
            if 60 <= out["qa_report"]["score"] < 75:
                self.assertTrue(out["qa_report"]["needs_polish"])
                mock_call.assert_not_called()


if __name__ == "__main__":
    unittest.main()

