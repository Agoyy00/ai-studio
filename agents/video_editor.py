import os
import subprocess
from config import SCENES_DIR, OUTPUT_DIR, FPS, VIDEO_WIDTH, VIDEO_HEIGHT


class VideoEditorAgent:
    """Karyawan AI: Video Editor & Post-Production (3D Clip Assembly + Subtitle + BGM)
    
    Versi baru: Menerima video clip 3D dari Blender (bukan gambar statis).
    Burn subtitle pop dinamis, mix BGM, concat semua scene.
    """

    def __init__(self):
        self.role = "Post-Production Video Editor"

    def _format_ass_time(self, seconds: float) -> str:
        h = int(seconds // 3600)
        m = int((seconds % 3600) // 60)
        s = int(seconds % 60)
        cs = int(round((seconds - int(seconds)) * 100))
        if cs >= 100:
            cs = 99
        return f"{h}:{m:02d}:{s:02d}.{cs:02d}"

    def _create_scene_subtitle_ass(self, text: str, duration: float, ass_path: str):
        """Membuat file subtitle gaya TikTok/Sabian Clips (potongan 3-4 kata pop dinamis)."""
        words = text.strip().split()
        chunks = []
        chunk_size = 3
        for i in range(0, len(words), chunk_size):
            chunks.append(" ".join(words[i:i + chunk_size]))

        if not chunks:
            chunks = [text]

        speech_dur = max(1.0, duration - 0.3)
        per_chunk = speech_dur / len(chunks)

        header = (
            "[Script Info]\n"
            "ScriptType: v4.00+\n"
            f"PlayResX: {VIDEO_WIDTH}\n"
            f"PlayResY: {VIDEO_HEIGHT}\n\n"
            "[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
            "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: ShortsStyle,DejaVu Sans,54,&H0000EAFF,&H00FFFFFF,&H00000000,&H80000000,"
            "-1,0,0,0,100,100,0,0,1,5,2,2,40,40,260,1\n\n"
            "[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
        )

        events = []
        for idx, chunk in enumerate(chunks):
            start_t = idx * per_chunk
            end_t = (idx + 1) * per_chunk
            styled_text = r"{\fscx112\fscy112\t(0,110,\fscx100\fscy100)}" + chunk.upper()
            events.append(
                f"Dialogue: 0,{self._format_ass_time(start_t)},{self._format_ass_time(end_t)},ShortsStyle,,0,0,0,,{styled_text}"
            )

        with open(ass_path, "w", encoding="utf-8") as f:
            f.write(header + "\n".join(events) + "\n")

    def render_final_movie(self, scenes: list, bgm_path: str = None, output_filename: str = "short_movie.mp4") -> str:
        print(f"✂️ [{self.role}]: Merakit {len(scenes)} adegan 3D, subtitle pop + BGM...")
        final_output_path = os.path.join(OUTPUT_DIR, output_filename)
        raw_concat_path = os.path.join(SCENES_DIR, "raw_concat.mp4")
        scene_video_files = []

        for sc in scenes:
            scene_id = sc["scene_id"]
            video_clip = sc.get("video_clip_path")  # 3D rendered clip dari Blender
            image_path = sc.get("image_path")        # Fallback: gambar statis (legacy)
            audio_path = sc.get("audio_path")
            duration = float(sc.get("duration_seconds", 5.5))
            voiceover_text = sc.get("voiceover", "")

            # Determine source: prefer 3D video clip, fallback to static image
            use_3d_clip = video_clip and os.path.exists(video_clip) and os.path.getsize(video_clip) > 5000
            use_static = not use_3d_clip and image_path and os.path.exists(image_path)

            if not use_3d_clip and not use_static:
                print(f"   ⚠️ Adegan {scene_id} dilewati: tidak ada video clip maupun gambar.")
                continue

            scene_clip = os.path.join(SCENES_DIR, f"clip_{scene_id}.mp4")
            ass_path = os.path.join(SCENES_DIR, f"sub_{scene_id}.ass")
            self._create_scene_subtitle_ass(voiceover_text, duration, ass_path)
            rel_ass_path = os.path.relpath(ass_path).replace("\\", "/")

            has_valid_audio = audio_path and os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000

            if use_3d_clip:
                # === 3D CLIP MODE ===
                # Blender rendered clip sudah punya video track, tinggal burn subtitle + add audio
                if has_valid_audio:
                    cmd = [
                        "ffmpeg", "-y",
                        "-i", video_clip,
                        "-i", audio_path,
                        "-vf", f"ass={rel_ass_path}",
                        "-map", "0:v",
                        "-map", "1:a",
                        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                        "-af", "apad",
                        "-t", f"{duration:.2f}",
                        scene_clip
                    ]
                else:
                    cmd = [
                        "ffmpeg", "-y",
                        "-i", video_clip,
                        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                        "-vf", f"ass={rel_ass_path}",
                        "-map", "0:v",
                        "-map", "1:a",
                        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                        "-t", f"{duration:.2f}",
                        scene_clip
                    ]
                print(f"   🎬 Processing 3D Clip Adegan {scene_id} ({duration:.1f}s)")

            else:
                # === LEGACY STATIC IMAGE MODE (fallback) ===
                motion = sc.get("camera_motion", "zoom_in")
                total_frames = max(30, int(duration * FPS))
                cam_filter = self._build_camera_filter(motion, total_frames)
                full_vf = f"{cam_filter},ass={rel_ass_path}"

                if has_valid_audio:
                    cmd = [
                        "ffmpeg", "-y",
                        "-i", image_path,
                        "-i", audio_path,
                        "-vf", full_vf,
                        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                        "-af", "apad",
                        "-t", f"{duration:.2f}",
                        scene_clip
                    ]
                else:
                    cmd = [
                        "ffmpeg", "-y",
                        "-i", image_path,
                        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                        "-vf", full_vf,
                        "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
                        "-t", f"{duration:.2f}",
                        scene_clip
                    ]
                print(f"   🎬 Processing Static Clip Adegan {scene_id} ({duration:.1f}s, fallback)")

            try:
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if res.returncode == 0 and os.path.exists(scene_clip) and os.path.getsize(scene_clip) > 5000:
                    scene_video_files.append(scene_clip)
                    print(f"   ✅ Klip Adegan {scene_id} selesai")
                else:
                    err_msg = res.stderr.decode("utf-8", errors="ignore")[-300:]
                    print(f"   ⚠️ Gagal render klip {scene_id}: {err_msg}")
            except Exception as e:
                print(f"   ⚠️ Exception FFmpeg klip {scene_id}: {e}")

        if not scene_video_files:
            print("❌ Tidak ada klip adegan yang berhasil dirakit.")
            return ""

        # 2. Gabungkan seluruh klip menjadi 1 video panjang
        concat_list_file = os.path.join(SCENES_DIR, "concat_list.txt")
        with open(concat_list_file, "w", encoding="utf-8") as f:
            for clip in scene_video_files:
                f.write(f"file '{os.path.abspath(clip).replace(chr(92), '/')}'\n")

        concat_cmd = [
            "ffmpeg", "-y",
            "-f", "concat", "-safe", "0",
            "-i", concat_list_file,
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
            raw_concat_path
        ]
        res = subprocess.run(concat_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if res.returncode != 0 or not os.path.exists(raw_concat_path):
            print(f"⚠️ Gagal menggabungkan klip: {res.stderr.decode('utf-8', errors='ignore')[-300:]}")
            return ""

        # 3. Mix dengan Backsound Musik (BGM) jika tersedia
        if bgm_path and os.path.exists(bgm_path):
            print("   🎚️ Mencampur BGM dengan suara narator...")
            mix_cmd = [
                "ffmpeg", "-y",
                "-i", raw_concat_path,
                "-i", bgm_path,
                "-filter_complex",
                "[0:a]volume=1.0[voice];[1:a]volume=0.14[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k",
                final_output_path
            ]
            mix_res = subprocess.run(mix_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if mix_res.returncode == 0 and os.path.exists(final_output_path):
                size_mb = os.path.getsize(final_output_path) / (1024 * 1024)
                print(f"🎉 SUKSES! Video Animasi 3D ~1 Menit selesai: {final_output_path} ({size_mb:.1f} MB)")
                return final_output_path

        # Fallback tanpa BGM
        os.replace(raw_concat_path, final_output_path)
        print(f"🎉 SUKSES! Video selesai: {final_output_path}")
        return final_output_path

    def _build_camera_filter(self, motion: str, total_frames: int) -> str:
        """Legacy: filter gerakan kamera untuk gambar statis (fallback mode)."""
        up_w, up_h = VIDEO_WIDTH * 2, VIDEO_HEIGHT * 2
        if motion == "zoom_out":
            zp = f"zoompan=z='max(1.22-0.0012*on,1.0)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={FPS}"
        elif motion == "pan_right":
            zp = f"zoompan=z='1.15':d={total_frames}:x='min((iw-iw/zoom)*on/{max(1,total_frames)},iw-iw/zoom)':y='ih/2-(ih/zoom/2)':s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={FPS}"
        elif motion == "pan_left":
            zp = f"zoompan=z='1.15':d={total_frames}:x='max((iw-iw/zoom)*(1-on/{max(1,total_frames)}),0)':y='ih/2-(ih/zoom/2)':s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={FPS}"
        else:
            zp = f"zoompan=z='min(1.0+0.0012*on,1.22)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={FPS}"

        return (
            f"scale={up_w}:{up_h}:force_original_aspect_ratio=increase,"
            f"crop={up_w}:{up_h},{zp}"
        )
