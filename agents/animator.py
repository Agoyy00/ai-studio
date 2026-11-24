import os
import random
import time
import urllib.parse
import requests
from config import SCENES_DIR, VIDEO_WIDTH, VIDEO_HEIGHT

class AnimatorAgent:
    """Karyawan AI: Lead Animator & Visual Generator (Pollinations AI - 100% Gratis)"""
    def __init__(self):
        self.role = "Lead Visual Animator"

    def generate_frames(self, scenes: list) -> list:
        print(f"🖌️ [{self.role}]: Me-render visual gambar adegan vertikal 9:16...")
        updated_scenes = []
        
        for sc in scenes:
            scene_id = sc["scene_id"]
            prompt = sc.get("composed_prompt", sc["visual_prompt"])
            encoded_prompt = urllib.parse.quote(prompt)
            
            image_filename = f"scene_{scene_id}_visual.jpg"
            image_path = os.path.join(SCENES_DIR, image_filename)
            
            # Coba download hingga 3 kali jika terjadi timeout/error
            download_success = False
            for attempt in range(1, 4):
                seed = random.randint(1000, 999999)
                image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={VIDEO_WIDTH}&height={VIDEO_HEIGHT}&nologo=true&seed={seed}"
                
                print(f"   🖼️ Merender Scene {scene_id} (Percobaan {attempt}/3)...")
                try:
                    response = requests.get(image_url, timeout=30)
                    if response.status_code == 200 and len(response.content) > 5000:
                        with open(image_path, "wb") as f:
                            f.write(response.content)
                        print(f"   ✅ Gambar Scene {scene_id} tersimpan: {image_filename} ({len(response.content)} bytes)")
                        download_success = True
                        break
                    else:
                        print(f"   ⚠️ Status {response.status_code}, mencoba lagi...")
                except Exception as e:
                    print(f"   ⚠️ Error koneksi render: {e}")
                time.sleep(2)
                
            sc_copy = dict(sc)
            if download_success and os.path.exists(image_path) and os.path.getsize(image_path) > 5000:
                sc_copy["image_path"] = image_path
            else:
                sc_copy["image_path"] = None
                print(f"   ❌ Gagal render visual Scene {scene_id}")
                
            updated_scenes.append(sc_copy)
            
        print("✅ Proses render visual adegan selesai.")
        return updated_scenes
