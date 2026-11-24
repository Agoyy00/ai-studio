import os
import random
import re
import time
import urllib.parse
import requests
from config import SCENES_DIR, VIDEO_WIDTH, VIDEO_HEIGHT

class AnimatorAgent:
    """Karyawan AI: Lead Visual Animator (Smart Rate-Limit Cooldown + Backup Generator)"""
    def __init__(self):
        self.role = "Lead Visual Animator"

    def _download_pollinations(self, prompt: str, image_path: str, seed: int) -> bool:
        encoded_prompt = urllib.parse.quote(prompt)
        image_url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width={VIDEO_WIDTH}&height={VIDEO_HEIGHT}&nologo=true&seed={seed}"
        )

        for attempt in range(1, 5):
            try:
                response = requests.get(image_url, timeout=45)
                content_type = response.headers.get("content-type", "")
                if response.status_code == 200 and content_type.startswith("image/") and len(response.content) > 5000:
                    with open(image_path, "wb") as f:
                        f.write(response.content)
                    return True

                # Tangani rate limit Pollinations (1 gambar per 45 detik per IP)
                if response.status_code in (402, 429):
                    wait_sec = 46
                    match = re.search(r'Retry after (\d+)s', response.text)
                    if match:
                        wait_sec = int(match.group(1)) + 3
                    print(f"   ⏳ Batas kuota gratis tercapai, menunggu jeda {wait_sec} detik (Percobaan {attempt}/4)...")
                    time.sleep(wait_sec)
                else:
                    print(f"   ⚠️ Status {response.status_code}, coba ulang dalam 5 detik...")
                    time.sleep(5)
            except Exception as e:
                print(f"   ⚠️ Error koneksi: {e}, coba ulang dalam 5 detik...")
                time.sleep(5)

        return False

    def _download_stable_horde_backup(self, prompt: str, image_path: str) -> bool:
        """Backup generator 100% gratis via Stable Horde (anonymous key)."""
        print("   🔄 Mengalihkan ke generator cadangan (Stable Horde)...")
        headers = {"apikey": "0000000000", "Content-Type": "application/json"}
        payload = {
            "prompt": prompt,
            "params": {
                "width": 576,
                "height": 1024,
                "steps": 22,
                "n": 1,
                "cfg_scale": 7.0
            },
            "models": ["AlbedoBase XL 3.1", "Dreamshaper", "Deliberate", "Rev Animated"],
            "nsfw": False,
            "censor_nsfw": True
        }
        try:
            res = requests.post("https://stablehorde.net/api/v2/generate/async", json=payload, headers=headers, timeout=20)
            if res.status_code not in (200, 202):
                return False
            job_id = res.json().get("id")
            if not job_id:
                return False

            for _ in range(24):  # Tunggu maksimal ~120 detik
                time.sleep(5)
                status = requests.get(f"https://stablehorde.net/api/v2/generate/status/{job_id}", timeout=15).json()
                if status.get("done") and status.get("generations"):
                    img_url = status["generations"][0].get("img")
                    if img_url:
                        img_data = requests.get(img_url, timeout=20).content
                        if len(img_data) > 5000:
                            with open(image_path, "wb") as f:
                                f.write(img_data)
                            return True
        except Exception as e:
            print(f"   ⚠️ Backup Stable Horde error: {e}")
        return False

    def generate_frames(self, scenes: list) -> list:
        print(f"🖌️ [{self.role}]: Me-render {len(scenes)} adegan visual 9:16 berkualitas tinggi...")
        updated_scenes = []
        base_seed = random.randint(10000, 99999)

        for idx, sc in enumerate(scenes):
            scene_id = sc["scene_id"]
            prompt = sc.get("composed_prompt", sc["visual_prompt"])
            image_filename = f"scene_{scene_id}_visual.jpg"
            image_path = os.path.join(SCENES_DIR, image_filename)

            print(f"   🖼️ Merender Adegan {scene_id}/{len(scenes)}...")
            # Jeda otomatis antar request Pollinations agar tidak kena 402 di percobaan pertama
            if idx > 0:
                print("   ⏳ Jeda antar adegan 46 detik (menjaga kuota gratis 100%)...")
                time.sleep(46)

            success = self._download_pollinations(prompt, image_path, seed=base_seed + idx)
            if not success:
                success = self._download_stable_horde_backup(prompt, image_path)

            sc_copy = dict(sc)
            if success and os.path.exists(image_path) and os.path.getsize(image_path) > 5000:
                print(f"   ✅ Adegan {scene_id} selesai ({os.path.getsize(image_path)} bytes)")
                sc_copy["image_path"] = image_path
            else:
                sc_copy["image_path"] = None
                print(f"   ❌ Gagal render visual Adegan {scene_id}")

            updated_scenes.append(sc_copy)

        print("✅ Seluruh aset visual adegan selesai dibuat.")
        return updated_scenes
