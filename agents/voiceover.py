import asyncio
import os
import edge_tts
from config import VOICE_PRESETS, SCENES_DIR

class VoiceoverAgent:
    """Karyawan AI: Sound & Dubbing Engineer (100% Gratis via Edge-TTS)"""
    def __init__(self):
        self.role = "Lead Voice Actor & Sound Engineer"

    async def _generate_voice_async(self, text: str, output_path: str, voice_name: str):
        communicate = edge_tts.Communicate(text, voice_name)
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
            try:
                asyncio.run(self._generate_voice_async(text, audio_path, voice_id))
            except Exception as e:
                print(f"   ⚠️ Warning TTS: {e}")
                
            sc_copy = dict(sc)
            sc_copy["audio_path"] = audio_path
            updated_scenes.append(sc_copy)
            
        print("✅ Seluruh rekaman dubbing adegan selesai.")
        return updated_scenes
