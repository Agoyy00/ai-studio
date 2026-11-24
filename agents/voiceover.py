import asyncio
import os
import re
import subprocess
import edge_tts
from config import VOICE_PRESETS, SCENES_DIR

class VoiceoverAgent:
    """Karyawan AI: Sound & Dubbing Engineer (Tempo Shorts Energik via Edge-TTS)"""
    def __init__(self):
        self.role = "Lead Voice Actor & Sound Engineer"

    async def _generate_voice_async(self, text: str, output_path: str, voice: str, rate: str, pitch: str):
        clean_text = re.sub(r'[\r\n\t]+', ' ', text).strip()
        communicate = edge_tts.Communicate(clean_text, voice, rate=rate, pitch=pitch)
        await communicate.save(output_path)

    def _get_audio_duration(self, audio_path: str) -> float:
        """Mengukur durasi pasti file MP3 menggunakan ffprobe."""
        try:
            cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                audio_path
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            if res.returncode == 0 and res.stdout.strip():
                return float(res.stdout.strip())
        except Exception:
            pass
        return 5.5

    def generate_dubbing(self, scenes: list, voice_preset: str = "male_energetic") -> list:
        print(f"🎙️ [{self.role}]: Merekam dubbing energik gaya Shorts ({voice_preset})...")
        preset = VOICE_PRESETS.get(voice_preset, VOICE_PRESETS["male_energetic"])
        voice_id = preset["voice"]
        rate = preset["rate"]
        pitch = preset["pitch"]

        updated_scenes = []
        for sc in scenes:
            scene_id = sc["scene_id"]
            text = sc["voiceover"]
            audio_filename = f"scene_{scene_id}_audio.mp3"
            audio_path = os.path.join(SCENES_DIR, audio_filename)

            print(f"   🔊 Rekam adegan {scene_id}: \"{text[:48]}...\"")
            for attempt in range(1, 4):
                try:
                    asyncio.run(self._generate_voice_async(text, audio_path, voice_id, rate, pitch))
                    if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
                        break
                except Exception as e:
                    print(f"   ⚠️ Warning TTS (percobaan {attempt}): {e}")

            sc_copy = dict(sc)
            if os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000:
                exact_dur = self._get_audio_duration(audio_path)
                sc_copy["audio_path"] = audio_path
                sc_copy["audio_duration"] = exact_dur
                # Beri napas 0.35 detik agar transisi mulus dan suara tidak terpotong
                sc_copy["duration_seconds"] = max(3.5, round(exact_dur + 0.35, 2))
            else:
                sc_copy["audio_path"] = None
                sc_copy["audio_duration"] = 5.5
                sc_copy["duration_seconds"] = 5.5
            updated_scenes.append(sc_copy)

        total_dur = sum(s["duration_seconds"] for s in updated_scenes)
        print(f"✅ Seluruh dubbing selesai! Total durasi cerita: {total_dur:.1f} detik.")
        return updated_scenes
