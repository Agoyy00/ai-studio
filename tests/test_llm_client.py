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
        self.assertEqual(GROQ_PRIORITY_MODELS[0], "llama-3.3-70b-versatile")
        self.assertIn("llama-3.1-8b-instant", GROQ_PRIORITY_MODELS)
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
            self.assertEqual(called_models[0], ("groq", "llama-3.3-70b-versatile"))
            self.assertEqual(called_models[1][0], "gemini")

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


if __name__ == "__main__":
    unittest.main()
