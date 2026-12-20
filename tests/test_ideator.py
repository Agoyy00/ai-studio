import unittest
from unittest.mock import MagicMock, patch

import requests
from agents.ideator import IdeatorAgent


class TestIdeator(unittest.TestCase):
    def test_fetch_live_trend_signals_retries_with_relaxed_timeout_and_fallback_feed(self):
        agent = IdeatorAgent()
        calls = []

        rss_xml = (
            "<rss><channel>"
            "<item><title>Fenomena Jam Aneh di Stasiun Tua - Media ID</title></item>"
            "<item><title>Misteri Suara Bawah Tanah Gedung Kosong - Media ID</title></item>"
            "</channel></rss>"
        )

        def fake_get(url, timeout=0, headers=None):
            calls.append((url, timeout))
            if "trends.google.com" in url:
                raise requests.Timeout("simulated timeout")
            resp = MagicMock()
            resp.status_code = 200
            resp.text = rss_xml
            return resp

        with patch("agents.ideator.requests.get", side_effect=fake_get), patch("agents.ideator.time.sleep"):
            signals = agent.fetch_live_trend_signals(max_items=5)

        self.assertTrue(all(t >= 10.0 for _, t in calls), calls)
        # Trends failed twice (retry 2x), then secondary News RSS succeeded
        self.assertGreaterEqual(len(calls), 3)
        self.assertEqual(len(signals), 2)
        self.assertIn("Fenomena Jam Aneh di Stasiun Tua", signals[0])


if __name__ == "__main__":
    unittest.main()
