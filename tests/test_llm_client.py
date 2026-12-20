import os
import unittest
from unittest.mock import MagicMock, patch

from agents.llm_client import (
    CEREBRAS_PRIORITY_MODELS,
    GEMINI_PRIORITY_MODELS,
    GROQ_PRIORITY_MODELS,
    MISTRAL_PRIORITY_MODELS,
    OPENROUTER_PRIORITY_MODELS,
    LLMClient,
)


class TestLLMClient(unittest.TestCase):
    def test_extract_json_strips_think_block_with_braces(self):
        client = LLMClient()
        raw = '<think>pertimbangan {contoh kurung}</think>\n```json\n{"title": "Misteri Jam", "scenes": [{"id": 1}]}\n```'
        parsed = client.extract_json(raw)
        self.assertIsInstance(parsed, dict)
        self.assertEqual(parsed["title"], "Misteri Jam")

    def test_free_model_pools_populated(self):
        self.assertNotIn("llama-3.3-70b-versatile", GROQ_PRIORITY_MODELS)
        self.assertNotIn("llama-3.1-8b-instant", GROQ_PRIORITY_MODELS)
        self.assertEqual(GROQ_PRIORITY_MODELS[0], "openai/gpt-oss-20b")
        self.assertIn("qwen/qwen3.8-27b", GROQ_PRIORITY_MODELS)
        self.assertIn("gemma-3-27b-it", GEMINI_PRIORITY_MODELS)
        self.assertIn("google/gemma-4-31b-it:free", OPENROUTER_PRIORITY_MODELS)
        self.assertTrue(CEREBRAS_PRIORITY_MODELS)
        self.assertTrue(MISTRAL_PRIORITY_MODELS)

    @patch("agents.llm_client.requests.post")
    def test_cross_provider_failover_and_gemma_payload(self, mock_post):
        def _fake_post(url, json=None, headers=None, timeout=60):
            resp = MagicMock()
            if "groq.com" in url:
                resp.status_code = 429
                resp.headers = {}
                resp.text = "rate limited"
                return resp
            if "generativelanguage.googleapis.com" in url:
                if "gemma-3-27b-it" in url:
                    # Gemma via Gemini API must NOT send systemInstruction or responseMimeType
                    assert "systemInstruction" not in json
                    assert "responseMimeType" not in json.get("generationConfig", {})
                    resp.status_code = 200
                    resp.json.return_value = {
                        "candidates": [{"content": {"parts": [{"text": '{"title": "Dari Gemma Gratis", "ok": true}'}]}}]
                    }
                    return resp
                resp.status_code = 429
                resp.headers = {}
                resp.text = "quota exhausted"
                return resp
            resp.status_code = 500
            resp.text = "err"
            return resp

        mock_post.side_effect = _fake_post
        with patch.dict(os.environ, {"GROQ_API_KEY": "g-key", "GEMINI_API_KEY": "gem-key"}, clear=False):
            with patch("agents.llm_client.time.sleep", return_value=None):
                client = LLMClient()
                out = client.call_json("Tes", sanitize=False)
                self.assertEqual(out["title"], "Dari Gemma Gratis")
                self.assertEqual(client._last_model_used, ("gemini", "gemma-3-27b-it"))

    @patch("agents.llm_client.log_validator_rejection")
    @patch("agents.llm_client.requests.post")
    def test_validator_reject_rotates_provider_and_skips_failed_model(self, mock_post, _mock_log_rej):
        called_models = []

        def _fake_post(url, json=None, headers=None, timeout=60):
            resp = MagicMock()
            if "groq.com" in url:
                called_models.append(("groq", json["model"]))
                resp.status_code = 200
                resp.json.return_value = {"choices": [{"message": {"content": '{"title": "Pendek"}'}}]}
                return resp
            if "generativelanguage.googleapis.com" in url:
                m_name = url.split("/models/")[1].split(":")[0]
                called_models.append(("gemini", m_name))
                resp.status_code = 200
                resp.json.return_value = {
                    "candidates": [{"content": {"parts": [{"text": '{"title": "Valid Lengkap", "ok": true}'}]}}]
                }
                return resp
            resp.status_code = 404
            resp.text = "not found"
            return resp

        mock_post.side_effect = _fake_post
        with patch.dict(os.environ, {"GROQ_API_KEY": "g-key", "GEMINI_API_KEY": "gem-key"}, clear=False):
            client = LLMClient()
            out = client.call_json(
                "Tes rotasi",
                validate_fn=lambda d: ["jumlah adegan kurang dari 10"] if d.get("title") == "Pendek" else [],
                sanitize=False,
            )
            self.assertEqual(out["title"], "Valid Lengkap")
            self.assertEqual(called_models[0], ("groq", "openai/gpt-oss-20b"))
            self.assertEqual(called_models[1][0], "gemini")

    @patch("agents.llm_client.time.sleep")
    @patch("agents.llm_client.requests.post")
    def test_dead_model_404_never_retried_again_and_429_no_sleep(self, mock_post, mock_sleep):
        called = []

        def _fake_post(url, json=None, headers=None, timeout=45):
            resp = MagicMock()
            if "groq.com" in url:
                m = json["model"]
                called.append(("groq", m))
                if m == "openai/gpt-oss-20b":
                    resp.status_code = 404
                    resp.text = '{"error":{"code":"model_not_found"}}'
                    return resp
                if m == "qwen/qwen3.8-27b":
                    resp.status_code = 429
                    resp.headers = {}
                    resp.text = "rate limit"
                    return resp
                resp.status_code = 200
                resp.json.return_value = {"choices": [{"message": {"content": '{"title": "Dari 120B"}'}}]}
                return resp
            resp.status_code = 404
            resp.text = "not found"
            return resp

        mock_post.side_effect = _fake_post
        with patch.dict(os.environ, {"GROQ_API_KEY": "g-key"}, clear=False):
            client = LLMClient()
            r1 = client.call_json("Call 1", sanitize=False)
            self.assertEqual(r1["title"], "Dari 120B")
            self.assertIn(("groq", "openai/gpt-oss-20b"), client._dead_models)
            # 429 did NOT sleep in place
            mock_sleep.assert_not_called()

            called.clear()
            r2 = client.call_json("Call 2", sanitize=False)
            self.assertEqual(r2["title"], "Dari 120B")
            # Dead model openai/gpt-oss-20b MUST NOT be called again in Call 2
            self.assertNotIn(("groq", "openai/gpt-oss-20b"), called)

    @patch("agents.llm_client.log_validator_rejection")
    @patch("agents.llm_client.requests.post")
    def test_script_budget_exhausted_returns_best_ai_candidate(self, mock_post, _mock_rej):
        # Simulate Attempt 1 yielding soft-failed candidate, then deadline expires before Attempt 2
        clock = [1000.0]

        def _fake_time():
            clock[0] += 5.0
            return clock[0]

        def _fake_post(url, json=None, headers=None, timeout=45):
            resp = MagicMock()
            resp.status_code = 200
            resp.json.return_value = {"choices": [{"message": {"content": '{"title": "Kandidat AI 65"}'}}]}
            return resp

        mock_post.side_effect = _fake_post
        with patch("agents.llm_client.time.time", side_effect=_fake_time):
            with patch.dict(os.environ, {"GROQ_API_KEY": "g-key"}, clear=False):
                client = LLMClient()
                # Attempt 1 runs Groq (~1015 < 1025), rejects, then Attempt 2 sees time >= 1025 and stops returning best_parsed!
                out = client.call_json(
                    "Tes budget",
                    validate_fn=lambda d: ["jumlah adegan kurang dari 8"],
                    sanitize=False,
                    deadline_ts=1025.0,
                )
                self.assertEqual(out, {"title": "Kandidat AI 65"})
                self.assertEqual(mock_post.call_count, 1)

    def test_english_title_and_mixed_vo_flagged_fatal(self):
        from agents.llm_client import _is_fatal_sanitizer_issue, sanitize_script_payload

        bad_payload = {
            "title": "The Last Breath of the Tower",
            "scenes": [
                {"id": 1, "vo": "Malam itu ada barang mysterious that datang bersama eye auktioner gila."}
            ],
        }
        issues = sanitize_script_payload(bad_payload)
        fatal = [i for i in issues if _is_fatal_sanitizer_issue(i)]
        self.assertTrue(fatal, f"Expected fatal English/mixed leak detection, got: {issues}")

    def test_studio_checkpoint_send_and_budget_stop_message(self):
        import sys
        import studio

        mock_tg = MagicMock()
        mock_tg.send_script_package.return_value = True
        mock_hm = MagicMock()
        mock_hm.load.return_value = {"sent_ids": [], "sent_titles": [], "fingerprints": [], "visual_fingerprints": []}
        mock_hm.next_experiment_context.return_value = {"duration_variant": "B", "motif_berulang": "stempel tinta biru", "promise_index": 0, "tokoh_berulang": "tidak"}

        fake_script = {
            "title": "Naskah Checkpoint 1", "source": "AI", "character_sheet": "Arga, 20yo",
            "scenes": [{"scene_id": i, "voiceover": f"Tes {i}."} for i in range(1, 9)],
            "qa_report": {"score": 82, "passed": True, "est_duration_sec": 58.0, "word_count": 135, "scene_count": 8},
        }
        mock_sw = MagicMock()
        mock_sw.write_standalone_script.return_value = dict(fake_script)
        mock_qa = MagicMock()
        mock_qa.review_and_polish.return_value = dict(fake_script)
        mock_vo = MagicMock()
        mock_vo.generate_script_voiceover.return_value = {**fake_script, "total_duration": 58.0, "audio_path": None}
        mock_ideator = MagicMock()
        mock_ideator.pick_standalone_ideas.return_value = [
            {"id": "i1", "title": "Ide 1", "niche": "Misteri", "format": "pov_first"},
            {"id": "i2", "title": "Ide 2", "niche": "Misteri", "format": "narrator_third"},
        ]

        # Start at t=1000 -> deadline=1720 -> after 1st script finishes, jump time >1720 so 2nd script triggers budget stop!
        t_seq = [1000.0]

        def _fake_time():
            return t_seq[0]

        def _advance_on_send(*_a, **_kw):
            t_seq[0] = 2000.0
            return True

        mock_tg.send_script_package.side_effect = _advance_on_send

        with patch.object(sys, "argv", ["studio.py", "--count", "2", "--no-series", "--no-ai", "--force-rerun"]), \
             patch("studio.time.time", side_effect=_fake_time), \
             patch("studio.HistoryManager", return_value=mock_hm), \
             patch("studio.IdeatorAgent", return_value=mock_ideator), \
             patch("studio.ScriptwriterAgent", return_value=mock_sw), \
             patch("studio.ScriptQAAgent", return_value=mock_qa), \
             patch("studio.VoiceoverAgent", return_value=mock_vo), \
             patch("studio.TelegramSenderAgent", return_value=mock_tg):
            studio.main()

        # Checkpoint 1 sent & history recorded before budget cutoff stopped script 2
        mock_tg.send_script_package.assert_called_once()
        mock_hm.record_batch.assert_called_once()
        sent_html_calls = [c.args[0] for c in mock_tg.send_html.call_args_list]
        self.assertTrue(any("budget waktu" in msg and "1 dari 2" in msg for msg in sent_html_calls), sent_html_calls)


if __name__ == "__main__":
    unittest.main()
