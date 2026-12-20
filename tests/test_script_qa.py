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


if __name__ == "__main__":
    unittest.main()

