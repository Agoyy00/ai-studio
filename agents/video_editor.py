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
                continue
                
            scene_clip = os.path.join(SCENES_DIR, f"clip_{scene_id}.mp4")
            
            # Filter efek zoom dinamis ala animasi pendek
            # zoompan halus 30 fps
            total_frames = duration * FPS
            vf_filter = (
                f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:force_original_aspect_ratio=increase,"
                f"crop={VIDEO_WIDTH}:{VIDEO_HEIGHT},"
                f"zoompan=z='min(zoom+0.0015,1.25)':d={total_frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={FPS}"
            )
            
            # Jika ada audio rekaman
            if audio_path and os.path.exists(audio_path):
                cmd = [
                    "ffmpeg", "-y",
                    "-loop", "1", "-i", img_path,
                    "-i", audio_path,
                    "-c:v", "libx264", "-tune", "stillimage",
                    "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p",
                    "-vf", vf_filter,
                    "-shortest",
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
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                scene_video_files.append(scene_clip)
                print(f"   🎬 Klip Scene {scene_id} selesai dirakit.")
            except Exception as e:
                print(f"   ⚠️ Gagal render klip {scene_id} via FFmpeg: {e}")

        # 2. Gabungkan (Concatenate) semua klip menjadi 1 video utuh
        if scene_video_files:
            concat_list_file = os.path.join(SCENES_DIR, "concat_list.txt")
            with open(concat_list_file, "w", encoding="utf-8") as f:
                for clip in scene_video_files:
                    # Format FFmpeg concat
                    normalized_path = clip.replace("\\", "/")
                    f.write(f"file '{normalized_path}'\n")
                    
            concat_cmd = [
                "ffmpeg", "-y",
                "-f", "concat", "-safe", "0",
                "-i", concat_list_file,
                "-c", "copy",
                final_output_path
            ]
            try:
                subprocess.run(concat_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                print(f"🎉 SUKSES! Short Movie Animasi selesai: {final_output_path}")
                return final_output_path
            except Exception as e:
                print(f"⚠️ Gagal menggabungkan video: {e}")
                
        return ""
