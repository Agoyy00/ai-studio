import asyncio
import os
import re
import edge_tts
from config import VOICE_PRESETS, SCENES_DIR

class VoiceoverAgent:
    """Karyawan AI: Sound & Dubbing Engineer (100% Gratis via Edge-TTS)"""
    def __init__(self):
        self.role = "Lead Voice Actor & Sound Engineer"

    async def _generate_voice_async(self, text: str, output_path: str, voice_name: str):
        # Bersihkan teks dari karakter yang berpotensi corrupt
        clean_text = re.sub(r'[\r\n\t]+', ' ', text).strip()
        communicate = edge_tts.Communicate(clean_text, voice_name)
        await communicate.save(output_path)

    def generate_dubbing(self, scenes: list, voice_preset: str = "male_narrator") -> list:
        print(f"🎙️ [{self.role}]: Merekam dubbing bahasa Indonesia alami...")
        voice_id = VOICE_PRESETS.get(voice_preset, VOICE_PRESETS["male_narrator"])
        
        updated_scenes = []
        for sc in scenes:
            scene_id = sc["scene_id"]
            text = sc["voiceover"]
            audio_filename = f"scene_{scene_id}_audio.mp3"
            audio_path = os.path.join(SCENES_DIR, audio_filename)
            
            print(f"   🔊 Rekam adegan {scene_id}: \"{text[:45]}...\"")
            for attempt in range(1, 3):
                try:
                    asyncio.run(self._generate_voice_async(text, audio_path, voice_id))
                    if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
                        break
                except Exception as e:
                    print(f"   ⚠️ Warning TTS (percobaan {attempt}): {e}")
                
            sc_copy = dict(sc)
            if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
                sc_copy["audio_path"] = audio_path
            else:
                sc_copy["audio_path"] = None
            updated_scenes.append(sc_copy)
            
        print("✅ Seluruh rekaman dubbing adegan selesai.")
        return updated_scenes
