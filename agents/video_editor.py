import os
import subprocess
from config import SCENES_DIR, OUTPUT_DIR, FPS, VIDEO_WIDTH, VIDEO_HEIGHT

class VideoEditorAgent:
    """Karyawan AI: Video Editor & Post-Production (FFmpeg - 100% Gratis)"""
    def __init__(self):
        self.role = "Post-Production Video Editor"

    def render_final_movie(self, scenes: list, output_filename: str = "short_movie.mp4") -> str:
        print(f"✂️ [{self.role}]: Merakit adegan, animasi zoom dinamis & mixing audio...")
        final_output_path = os.path.join(OUTPUT_DIR, output_filename)
        scene_video_files = []

        # 1. Buat klip video per-scene dengan efek animasi kamera (Ken Burns Pan/Zoom)
        for sc in scenes:
            scene_id = sc["scene_id"]
            img_path = sc.get("image_path")
            audio_path = sc.get("audio_path")
            duration = sc.get("duration_seconds", 5)
            
            if not img_path or not os.path.exists(img_path):
                print(f"   ⚠️ Scene {scene_id} dilewati: gambar tidak ditemukan.")
                continue
                
            scene_clip = os.path.join(SCENES_DIR, f"clip_{scene_id}.mp4")
            total_frames = duration * FPS
            
            vf_filter = (
                f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:force_original_aspect_ratio=increase,"
                f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},"
                f"zoompan=z='min(zoom+0.0015,1.25)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={FPS}"
            )
            
            has_valid_audio = audio_path and os.path.exists(audio_path) and os.path.getsize(audio_path) > 1000
            
            if has_valid_audio:
                cmd = [
                    "ffmpeg", "-y",
                    "-loop", "1", "-i", img_path,
                    "-i", audio_path,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k",
                    "-vf", vf_filter,
                    "-t", str(duration),
                    scene_clip
                ]
            else:
                cmd = [
                    "ffmpeg", "-y",
                    "-loop", "1", "-i", img_path,
                    "-c:v", "libx264", "-t", str(duration),
                    "-pix_fmt", "yuv420p",
                    "-vf", vf_filter,
                    scene_clip
                ]
                
            try:
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if res.returncode == 0 and os.path.exists(scene_clip) and os.path.getsize(scene_clip) > 5000:
                    scene_video_files.append(scene_clip)
                    print(f"   🎬 Klip Scene {scene_id} selesai dirakit ({os.path.getsize(scene_clip)} bytes).")
                else:
                    print(f"   ⚠️ Gagal render klip {scene_id}: returncode {res.returncode}")
            except Exception as e:
                print(f"   ⚠️ Exception FFmpeg klip {scene_id}: {e}")

        # 2. Gabungkan (Concatenate) semua klip menjadi 1 video MP4 utuh
        if scene_video_files:
            concat_list_file = os.path.join(SCENES_DIR, "concat_list.txt")
            with open(concat_list_file, "w", encoding="utf-8") as f:
                for clip in scene_video_files:
                    normalized_path = clip.replace("\\", "/")
                    f.write(f"file '{normalized_path}'\n")
                    
            concat_cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", concat_list_file,
                "-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p",
                final_output_path
            ]
            try:
                res = subprocess.run(concat_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                if res.returncode == 0 and os.path.exists(final_output_path) and os.path.getsize(final_output_path) > 10000:
                    print(f"🎉 SUKSES! Short Movie Animasi MP4 selesai: {final_output_path} ({os.path.getsize(final_output_path)} bytes)")
                    return final_output_path
                else:
                    print(f"⚠️ Gagal menggabungkan video MP4: {res.stderr.decode('utf-8', errors='ignore')[:300]}")
            except Exception as e:
                print(f"⚠️ Exception menggabungkan video: {e}")
                
        print("❌ Tidak ada klip video yang berhasil dirakit.")
        return ""
