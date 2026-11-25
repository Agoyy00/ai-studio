import json
import os
import re
import time
import requests
from config import LLM_COOLDOWN_SECONDS


class LLMClient:
    """Client LLM gratis terpusat (Gemini Flash / Pollinations POST JSON) dengan manajemen cooldown otomatis."""

    def __init__(self):
        self._last_pollinations_ts = 0.0

    def extract_json(self, raw_text: str):
        try:
            cleaned = re.sub(r"^```json\s*|\s*```$", "", raw_text.strip(), flags=re.MULTILINE)
            return json.loads(cleaned)
        except Exception:
            match = re.search(r"(\{.*\}|\[.*\])", raw_text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except Exception:
                    pass
        return None

    def call_json(self, prompt: str, system_role: str = "You are a viral YouTube Shorts storytelling screenwriter. Reply strictly with valid JSON only.") -> dict:
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"},
                }
                res = requests.post(url, json=payload, timeout=50)
                if res.status_code == 200:
                    text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = self.extract_json(text)
                    if parsed:
                        return parsed
            except Exception as e:
                print(f"   ⚠️ Gemini API dilewati: {e}", flush=True)

        # Rate-limit aware call ke Pollinations POST JSON
        for attempt in range(1, 3):
            if self._last_pollinations_ts > 0:
                elapsed = time.time() - self._last_pollinations_ts
                wait_needed = LLM_COOLDOWN_SECONDS - elapsed
                if wait_needed > 1:
                    print(f"   ⏳ Menjaga jeda kuota gratis LLM ({int(wait_needed)}s)...", flush=True)
                    time.sleep(wait_needed)

            self._last_pollinations_ts = time.time()
            try:
                payload = {
                    "messages": [
                        {"role": "system", "content": system_role},
                        {"role": "user", "content": prompt},
                    ],
                    "model": "openai",
                    "jsonMode": True,
                }
                res = requests.post("https://text.pollinations.ai/", json=payload, timeout=70)
                if res.status_code == 200 and len(res.text) > 50:
                    parsed = self.extract_json(res.text)
                    if parsed:
                        return parsed
                elif res.status_code in (402, 429):
                    wait_sec = LLM_COOLDOWN_SECONDS
                    match = re.search(r"Retry after (\d+)s", res.text)
                    if match:
                        wait_sec = int(match.group(1)) + 3
                    print(f"   ⏳ Cooldown LLM {wait_sec}s (percobaan {attempt}/2)...", flush=True)
                    time.sleep(wait_sec)
            except Exception as e:
                print(f"   ⚠️ Pollinations LLM error: {e}", flush=True)
                time.sleep(3)

        return None
