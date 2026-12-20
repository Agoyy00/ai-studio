import os
import re
import unittest
from unittest.mock import patch

from agents.telegram_sender import TelegramSenderAgent


class TestTelegramSender(unittest.TestCase):
    def test_empty_env_does_not_fallback_to_hardcoded_credentials(self):
        with patch.dict(os.environ, {}, clear=True):
            tg = TelegramSenderAgent()
            self.assertEqual(tg.bot_token, "")
            self.assertEqual(tg.chat_id, "")
            with self.assertRaises(EnvironmentError):
                tg.send_html("Halo test")

    def test_explicit_or_env_credentials_loaded(self):
        with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "123:abc_env", "TELEGRAM_CHAT_ID": "99999"}, clear=True):
            tg = TelegramSenderAgent()
            self.assertEqual(tg.bot_token, "123:abc_env")
            self.assertEqual(tg.chat_id, "99999")

    def test_refuses_unrated_script_package(self):
        tg = TelegramSenderAgent(bot_token="123:test", chat_id="999")
        self.assertFalse(tg.send_script_package({"title": "Tanpa QA", "scenes": []}, idx=1, total=3))

    def test_no_hardcoded_bot_token_literal_in_source_or_workflow(self):
        token_pattern = re.compile(r"\b\d{8,11}:[A-Za-z0-9_-]{25,}\b")
        targets = [
            os.path.join("agents", "telegram_sender.py"),
            os.path.join(".github", "workflows", "ai_studio.yml"),
        ]
        for path in targets:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.assertIsNone(token_pattern.search(content), f"Found literal bot token in {path}")


if __name__ == "__main__":
    unittest.main()
