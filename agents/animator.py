import os
import json
import glob
import shutil
import subprocess
import random
import time
from config import SCENES_DIR, VIDEO_WIDTH, VIDEO_HEIGHT, FPS, CHAR_DIR


# Profile resolusi & FPS agar render CPU tanpa GPU selesai dalam <10 menit untuk 10 adegan
ENGINE_PROFILES = {
    "eevee": {"width": 450, "height": 800, "fps": 18, "max_probe_5f_sec": 5.5},
    "workbench": {"width": 540, "height": 960, "fps": 24, "max_probe_5f_sec": 10.0},
    "cycles": {"width": 360, "height": 640, "fps": 15, "max_probe_5f_sec": 30.0},
}


class AnimatorAgent:
    """Karyawan AI: Lead 3D Animator (Blender Headless Renderer + Speed Benchmark Fallback)

    Mengrender setiap adegan sebagai animasi 3D dengan karakter GLB kotak-kotak gaya Dikotaku.
    Mengukur kecepatan nyata (5 frames) untuk memilih engine tercepat:
    EEVEE (fast) -> WORKBENCH (kartun/dikotaku) -> CYCLES CPU (direct-light fallback).
    """

    def __init__(self):
        self.role = "Lead 3D Animator"
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.render_script = os.path.join(base_dir, "scripts", "render_scene.py")
        self._engine_mode = None

    def _detect_animation(self, visual_prompt: str) -> str:
        prompt_lower = visual_prompt.lower()
        keyword_map = {
            "run": ["running", "sprinting", "fleeing", "chasing", "ran", "run away", "kabur"],
            "walk": ["walking", "walk", "stepping", "pacing"],
            "shocked": ["shocked", "surprised", "stunned", "terrified", "scared", "horror", "recoil", "jump back", "kaget"],
            "angry": ["angry", "furious", "aggressive", "clenching", "confronting", "marah"],
            "heroic_pose": ["heroic", "brave", "standing bravely", "floating", "epic", "dramatic pose", "power"],
            "talking": ["talking", "speaking", "shouting", "yelling", "cupping hands", "whispering"],
            "look_around": ["looking around", "nervously", "cautiously", "peeking", "scanning"],
            "sitting": ["sitting", "seated", "sat"],
            "celebrate": ["celebrating", "cheering", "victory", "smiling coolly", "confidence"],
        }
        for action, keywords in keyword_map.items():
            for kw in keywords:
                if kw in prompt_lower:
                    return action
        return "idle"

    def _detect_environment(self, visual_prompt: str) -> str:
        prompt_lower = visual_prompt.lower()
        env_map = {
            "classroom": ["classroom", "class ", "desk", "school desk", "teacher"],
            "school_hallway": ["hallway", "corridor", "locker", "school gate", "gerbang"],
            "dark_room": ["dark", "underground", "basement", "dungeon", "horror", "shadow", "night room", "lab"],
            "sky_dramatic": ["sky", "clouds", "storm", "lightning", "floating", "flying", "explosion"],
            "night_city": ["city", "street", "neon", "urban", "night"],
            "outdoor_courtyard": ["courtyard", "field", "park", "outdoor", "garden", "playground", "sunny", "sunlight"],
        }
        for env, keywords in env_map.items():
            for kw in keywords:
                if kw in prompt_lower:
                    return env
        return "outdoor_courtyard"

    def _detect_characters(self, visual_prompt: str, default_char: str = "Kotak_Bimo") -> tuple:
        prompt_lower = visual_prompt.lower()
        available = ["Kotak_Bimo", "Kotak_Boti", "Kotak_Oyen", "Kotak_PakJoko", "Kotak_Sari"]
        extras = []
        if any(w in prompt_lower for w in ["students", "classmates", "crowd", "everyone", "people", "friends", "bullies"]):
            pool = [c for c in available if c != default_char]
            random.shuffle(pool)
            extras = pool[:min(2, len(pool))]
        elif any(w in prompt_lower for w in ["vina", "girl", "cewek", "gadis"]):
            extras = ["Kotak_Sari"]
        elif any(w in prompt_lower for w in ["cat", "kucing", "oyen"]):
            extras = ["Kotak_Oyen"]
        elif any(w in prompt_lower for w in ["teacher", "guru", "principal", "pak"]):
            extras = ["Kotak_PakJoko"]
        return default_char, extras

    def _run_blender(self, scene_payload: dict, frames_dir: str, width: int, height: int, fps: int, engine: str, timeout: int = 240) -> tuple:
        """Jalankan Blender headless untuk merender PNG frames."""
        payload = dict(scene_payload)
        payload["render_engine"] = engine
        scene_json = json.dumps(payload)

        env = os.environ.copy()
        blender_args = [
            "blender",
            "--background",
            "--python-exit-code", "1",
            "--python", self.render_script,
            "--",
            scene_json,
            frames_dir,
            CHAR_DIR,
            str(width),
            str(height),
            str(fps),
        ]

        if engine in ("eevee", "workbench"):
            env["LIBGL_ALWAYS_SOFTWARE"] = "1"
            env["GALLIUM_DRIVER"] = "llvmpipe"
            env["MESA_GL_VERSION_OVERRIDE"] = "4.5"
            env["MESA_GLSL_VERSION_OVERRIDE"] = "450"
            cmd = ["xvfb-run", "-a", "-s", "-screen 0 1280x1280x24"] + blender_args
        else:
            # CYCLES CPU berjalan 100% headless tanpa X11/Xvfb/OpenGL
            cmd = blender_args

        result = subprocess.run(
            cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        stdout_text = result.stdout.decode("utf-8", errors="ignore")
        stderr_text = result.stderr.decode("utf-8", errors="ignore")
        return result.returncode, stdout_text, stderr_text

    def _select_render_engine(self) -> str:
        """Benchmark 5 frame untuk memilih engine tercepat agar 10 scene selesai <15 menit."""
        if self._engine_mode:
            return self._engine_mode

        probe_dir = os.path.join(SCENES_DIR, "_probe_frames")
        probe_payload = {
            "duration_seconds": 0.25,
            "camera_motion": "zoom_in",
            "animation_action": "walk",
            "character_model": "Kotak_Bimo",
            "environment": "outdoor_courtyard",
            "extra_characters": [],
            "probe_frames": 5,
        }

        working_fallback = None

        for engine in ("eevee", "workbench", "cycles"):
            prof = ENGINE_PROFILES[engine]
            shutil.rmtree(probe_dir, ignore_errors=True)
            os.makedirs(probe_dir, exist_ok=True)
            print(f"   🧪 Benchmark '{engine.upper()}' (5 frames @ {prof['width']}x{prof['height']} {prof['fps']}fps)...", flush=True)
            t0 = time.time()
            try:
                rc, out, err = self._run_blender(
                    probe_payload,
                    probe_dir,
                    width=prof["width"],
                    height=prof["height"],
                    fps=prof["fps"],
                    engine=engine,
                    timeout=60,
                )
                elapsed = time.time() - t0
                rendered_pngs = glob.glob(os.path.join(probe_dir, "*.png"))
                if rc == 0 and len(rendered_pngs) >= 5 and os.path.getsize(rendered_pngs[0]) > 1000:
                    print(f"   ⏱️ '{engine.upper()}' 5 frames selesai dalam {elapsed:.1f}s!", flush=True)
                    if elapsed <= prof["max_probe_5f_sec"] or engine == "cycles":
                        self._engine_mode = engine
                        shutil.rmtree(probe_dir, ignore_errors=True)
                        print(f"   ✅ Engine terpilih: {engine.upper()}!", flush=True)
                        return engine
                    else:
                        print(f"   ⚠️ '{engine.upper()}' terlalu lambat ({elapsed:.1f}s > {prof['max_probe_5f_sec']}s), coba engine lebih cepat...", flush=True)
                        if not working_fallback:
                            working_fallback = engine
                else:
                    print(f"   ⚠️ Probe '{engine}' gagal (rc={rc}, frames={len(rendered_pngs)}):", flush=True)
                    print(f"      STDOUT: {out[-500:]}\n      STDERR: {err[-500:]}", flush=True)
            except Exception as e:
                print(f"   ⚠️ Probe '{engine}' timeout/exception: {e}", flush=True)

        shutil.rmtree(probe_dir, ignore_errors=True)
        if working_fallback:
            self._engine_mode = working_fallback
            print(f"   ℹ️ Memakai fallback teruji: {working_fallback.upper()}", flush=True)
            return working_fallback

        print("   ❌ Semua engine Blender (EEVEE, WORKBENCH, CYCLES) gagal pada tahap probe.", flush=True)
        return ""

    def _encode_frames_to_mp4(self, frames_dir: str, clip_path: str, fps: int) -> bool:
        """Gabungkan frame PNG Blender menjadi video MP4 memakai FFmpeg (upscale Lanczos + FPS seragam)."""
        pattern = os.path.join(frames_dir, "frame_%04d.png")
        vf = f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:flags=lanczos"
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-start_number", "1",
            "-i", pattern,
            "-vf", vf,
            "-r", str(FPS),
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            clip_path,
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if res.returncode == 0 and os.path.exists(clip_path) and os.path.getsize(clip_path) > 5000:
            return True
        print(f"   ⚠️ FFmpeg encode error: {res.stderr.decode('utf-8', errors='ignore')[-400:]}", flush=True)
        return False

    def generate_frames(self, scenes: list) -> list:
        """Render seluruh adegan sebagai video 3D menggunakan Blender headless."""
        print(f"🎬 [{self.role}]: Memulai produksi {len(scenes)} adegan 3D Blender (karakter kotak-kotak)...", flush=True)
        engine = self._select_render_engine()
        if not engine:
            return [dict(sc, video_clip_path=None, image_path=None) for sc in scenes]

        prof = ENGINE_PROFILES[engine]
        render_w, render_h, render_fps = prof["width"], prof["height"], prof["fps"]

        updated_scenes = []
        for sc in scenes:
            scene_id = sc["scene_id"]
            visual_prompt = sc.get("composed_prompt", sc.get("visual_prompt", ""))
            duration = float(sc.get("duration_seconds", 5.5))
            camera_motion = sc.get("camera_motion", "zoom_in")

            animation_action = self._detect_animation(visual_prompt)
            environment = self._detect_environment(visual_prompt)
            main_char, extra_chars = self._detect_characters(visual_prompt)

            frames_dir = os.path.join(SCENES_DIR, f"scene_{scene_id}_frames")
            shutil.rmtree(frames_dir, ignore_errors=True)
            os.makedirs(frames_dir, exist_ok=True)
            clip_path = os.path.join(SCENES_DIR, f"scene_{scene_id}_3d.mp4")

            print(
                f"   🎥 Render Adegan {scene_id}/{len(scenes)} [{engine.upper()} {render_w}x{render_h}@{render_fps}fps]: "
                f"{animation_action} @ {environment} ({duration:.1f}s)",
                flush=True,
            )

            scene_payload = {
                "duration_seconds": duration,
                "camera_motion": camera_motion,
                "animation_action": animation_action,
                "character_model": main_char,
                "environment": environment,
                "extra_characters": extra_chars,
            }

            sc_copy = dict(sc)
            sc_copy["video_clip_path"] = None
            sc_copy["image_path"] = None

            t_scene = time.time()
            try:
                rc, out, err = self._run_blender(
                    scene_payload, frames_dir, width=render_w, height=render_h, fps=render_fps, engine=engine, timeout=240
                )
                pngs = glob.glob(os.path.join(frames_dir, "frame_*.png"))

                if rc == 0 and pngs and self._encode_frames_to_mp4(frames_dir, clip_path, render_fps):
                    elapsed_s = time.time() - t_scene
                    print(f"   ✅ Adegan {scene_id} selesai dalam {elapsed_s:.1f}s ({len(pngs)} frames, {os.path.getsize(clip_path)} bytes)", flush=True)
                    sc_copy["video_clip_path"] = clip_path
                else:
                    print(f"   ❌ Gagal render Adegan {scene_id} (rc={rc}, frames={len(pngs)})", flush=True)
                    print(f"      STDOUT: {out[-600:]}\n      STDERR: {err[-600:]}", flush=True)
            except subprocess.TimeoutExpired:
                print(f"   ⏰ Timeout render Adegan {scene_id} (>4 menit)", flush=True)
            except Exception as e:
                print(f"   ⚠️ Exception Blender Adegan {scene_id}: {e}", flush=True)
            finally:
                shutil.rmtree(frames_dir, ignore_errors=True)

            updated_scenes.append(sc_copy)

        print("✅ Seluruh adegan 3D selesai di-render.", flush=True)
        return updated_scenes
