import asyncio
import os
import re
import shutil
import subprocess
import edge_tts
from config import AUDIO_DIR, SCENE_PAUSE_SECONDS, VOICE_PRESETS


class VoiceoverAgent:
    """Karyawan AI: Sound & Dubbing Engineer (Edge-TTS + Penggabungan MP3 Utuh per Naskah)"""

    def __init__(self):
        self.role = "Lead Voice Actor & Sound Engineer"

    async def _generate_voice_async(self, text: str, output_path: str, voice: str, rate: str, pitch: str):
        clean_text = re.sub(r"[\r\n\t]+", " ", text).strip()
        communicate = edge_tts.Communicate(clean_text, voice, rate=rate, pitch=pitch)
        await communicate.save(output_path)

    def _get_audio_duration(self, audio_path: str, fallback_text: str = "") -> float:
        """Mengukur durasi pasti MP3 memakai ffprobe; fallback ke estimasi kata bila ffprobe tidak ada."""
        try:
            cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                audio_path,
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            if res.returncode == 0 and res.stdout.strip():
                return float(res.stdout.strip())
        except Exception:
            pass
        words = max(1, len(fallback_text.split()))
        return round(words * 0.36, 2)

    def _slugify(self, text: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
        return slug[:36] or "naskah"

    def _concat_mp3_with_pauses(self, clip_paths: list, final_mp3_path: str) -> bool:
        """Gabungkan seluruh klip adegan menjadi 1 file MP3 utuh dengan jeda napas halus."""
        if not clip_paths:
            return False

        temp_dir = os.path.dirname(clip_paths[0])
        silence_mp3 = os.path.join(temp_dir, "_pause.mp3")
        has_ffmpeg = False

        try:
            res = subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                    "-t", f"{SCENE_PAUSE_SECONDS:.2f}",
                    "-c:a", "libmp3lame", "-b:a", "192k",
                    silence_mp3,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=20,
            )
            has_ffmpeg = res.returncode == 0 and os.path.exists(silence_mp3)
        except Exception:
            has_ffmpeg = False

        if has_ffmpeg:
            concat_txt = os.path.join(temp_dir, "concat_audio.txt")
            with open(concat_txt, "w", encoding="utf-8") as f:
                for idx, cp in enumerate(clip_paths):
                    abs_cp = os.path.abspath(cp).replace("\\", "/")
                    f.write(f"file '{abs_cp}'\n")
                    if idx < len(clip_paths) - 1:
                        abs_sil = os.path.abspath(silence_mp3).replace("\\", "/")
                        f.write(f"file '{abs_sil}'\n")

            res_merge = subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "concat", "-safe", "0",
                    "-i", concat_txt,
                    "-ar", "44100", "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "192k",
                    final_mp3_path,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=45,
            )
            if res_merge.returncode == 0 and os.path.exists(final_mp3_path) and os.path.getsize(final_mp3_path) > 2000:
                return True

        # Fallback bila FFmpeg tidak tersedia: gabung frame MP3 secara langsung
        with open(final_mp3_path, "wb") as out_f:
            for cp in clip_paths:
                with open(cp, "rb") as in_f:
                    out_f.write(in_f.read())
        return os.path.exists(final_mp3_path) and os.path.getsize(final_mp3_path) > 2000

    def generate_script_voiceover(self, script_data: dict, script_index: int, voice_override: str = "auto") -> dict:
        """Rekam seluruh adegan suatu naskah menjadi 1 file MP3 utuh + hitung timeline timestamp."""
        title = script_data.get("title", f"Naskah {script_index}")
        preset_key = script_data.get("voice_preset", "male_energetic")
        if voice_override and voice_override != "auto" and voice_override in VOICE_PRESETS:
            preset_key = voice_override
        preset = VOICE_PRESETS.get(preset_key, VOICE_PRESETS["male_energetic"])

        print(
            f"🎙️ [{self.role}]: Merekam Naskah {script_index} ('{title}') memakai suara {preset['label']}...",
            flush=True,
        )

        temp_dir = os.path.join(AUDIO_DIR, f"tmp_script_{script_index}")
        shutil.rmtree(temp_dir, ignore_errors=True)
        os.makedirs(temp_dir, exist_ok=True)

        clip_paths = []
        updated_scenes = []
        cursor = 0.0

        for sc in script_data.get("scenes", []):
            sid = sc["scene_id"]
            text = sc.get("voiceover", "").strip()
            clip_path = os.path.join(temp_dir, f"scene_{sid}.mp3")

            for attempt in range(1, 4):
                try:
                    asyncio.run(
                        self._generate_voice_async(
                            text, clip_path, preset["voice"], preset["rate"], preset["pitch"]
                        )
                    )
                    if os.path.exists(clip_path) and os.path.getsize(clip_path) > 800:
                        break
                except Exception as e:
                    print(f"   ⚠️ TTS warning adegan {sid} (percobaan {attempt}): {e}", flush=True)

            sc_copy = dict(sc)
            if os.path.exists(clip_path) and os.path.getsize(clip_path) > 800:
                dur = self._get_audio_duration(clip_path, fallback_text=text)
                clip_paths.append(clip_path)
            else:
                dur = self._get_audio_duration("", fallback_text=text)

            sc_copy["duration_seconds"] = round(dur, 2)
            sc_copy["start_time"] = round(cursor, 2)
            sc_copy["end_time"] = round(cursor + dur, 2)
            cursor += dur + SCENE_PAUSE_SECONDS
            updated_scenes.append(sc_copy)

        slug = self._slugify(title)
        final_mp3 = os.path.join(AUDIO_DIR, f"naskah_{script_index}_{slug}.mp3")
        success = self._concat_mp3_with_pauses(clip_paths, final_mp3)
        total_duration = self._get_audio_duration(final_mp3, fallback_text="") if success else round(cursor, 2)

        shutil.rmtree(temp_dir, ignore_errors=True)

        result = dict(script_data)
        result["scenes"] = updated_scenes
        result["voice_preset"] = preset_key
        result["voice_label"] = preset["label"]
        result["audio_path"] = final_mp3 if success else None
        result["total_duration"] = round(total_duration, 1)

        if success:
            print(f"   ✅ Audio utuh selesai: {os.path.basename(final_mp3)} ({total_duration:.1f}s)", flush=True)
        else:
            print(f"   ❌ Gagal membuat audio untuk Naskah {script_index}", flush=True)
        return result
