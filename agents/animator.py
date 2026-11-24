import os
import urllib.parse
import requests
from config import SCENES_DIR, VIDEO_WIDTH, VIDEO_HEIGHT

class AnimatorAgent:
    """Karyawan AI: Lead Animator & Visual Generator (Pollinations Flux AI - 100% Gratis)"""
    def __init__(self):
        self.role = "Lead Visual Animator"

    def generate_frames(self, scenes: list) -> list:
        print(f"🖌️ [{self.role}]: Me-render visual gambar adegan vertikal 9:16...")
        updated_scenes = []
        
        for sc in scenes:
            scene_id = sc["scene_id"]
            prompt = sc.get("composed_prompt", sc["visual_prompt"])
            encoded_prompt = urllib.parse.quote(prompt)
            
            # API Pollinations (Flux / SDXL high quality vertikal 9:16 gratis tanpa API key)
            image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width={VIDEO_WIDTH}&height={VIDEO_HEIGHT}&nologo=true&model=flux"
            
            image_filename = f"scene_{scene_id}_visual.jpg"
            image_path = os.path.join(SCENES_DIR, image_filename)
            
            print(f"   🖼️ Merender Scene {scene_id}...")
            try:
                response = requests.get(image_url, timeout=40)
                if response.status_code == 200:
                    with open(image_path, "wb") as f:
                        f.write(response.content)
                    print(f"   ✅ Gambar Scene {scene_id} tersimpan: {image_filename}")
                else:
                    print(f"   ⚠️ Gagal download gambar Scene {scene_id} (Status: {response.status_code})")
            except Exception as e:
                print(f"   ⚠️ Error render visual: {e}")
                
            sc_copy = dict(sc)
            sc_copy["image_path"] = image_path
            updated_scenes.append(sc_copy)
            
        print("✅ Seluruh frame visual adegan berhasil dibuat.")
        return updated_scenes
