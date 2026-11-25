import os
import json
import glob
import shutil
import subprocess
import random
from config import SCENES_DIR, VIDEO_WIDTH, VIDEO_HEIGHT, FPS, CHAR_DIR


class AnimatorAgent:
    """Karyawan AI: Lead 3D Animator (Blender Headless Renderer + Auto Fallback Engine)

    Mengrender setiap adegan sebagai animasi 3D dengan karakter GLB kotak-kotak gaya Dikotaku.
    Mendukung EEVEE via Xvfb (cepat) dan otomatis fallback ke CYCLES CPU jika Xvfb/OpenGL bermasalah.
    """

    def __init__(self):
        self.role = "Lead 3D Animator"
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.render_script = os.path.join(base_dir, "scripts", "render_scene.py")
        self._engine_mode = None  # Cache hasil probe: "eevee" atau "cycles"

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

    def _run_blender(self, scene_payload: dict, frames_dir: str, width: int, height: int, fps: int, engine: str, timeout: int = 300) -> tuple:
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

        if engine == "eevee":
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
        """Probe 1 frame untuk menentukan apakah EEVEE bisa jalan di runner atau harus fallback ke CYCLES CPU."""
        if self._engine_mode:
            return self._engine_mode

        probe_dir = os.path.join(SCENES_DIR, "_probe_frames")
        probe_payload = {
            "duration_seconds": 0.1,
            "camera_motion": "zoom_in",
            "animation_action": "idle",
            "character_model": "Kotak_Bimo",
            "environment": "outdoor_courtyard",
            "extra_characters": [],
            "probe_frames": 1,
        }

        for engine in ("eevee", "cycles"):
            shutil.rmtree(probe_dir, ignore_errors=True)
            os.makedirs(probe_dir, exist_ok=True)
            print(f"   🧪 Menguji Blender engine '{engine.upper()}' (1 frame)...")
            try:
                rc, out, err = self._run_blender(
                    probe_payload, probe_dir, width=360, height=640, fps=FPS, engine=engine, timeout=90
                )
                rendered_pngs = glob.glob(os.path.join(probe_dir, "*.png"))
                if rc == 0 and rendered_pngs and os.path.getsize(rendered_pngs[0]) > 1000:
                    print(f"   ✅ Engine '{engine.upper()}' siap digunakan!")
                    self._engine_mode = engine
                    shutil.rmtree(probe_dir, ignore_errors=True)
                    return engine
                print(f"   ⚠️ Probe '{engine}' gagal (rc={rc}):")
                print(f"      STDOUT: {out[-600:]}")
                print(f"      STDERR: {err[-600:]}")
            except Exception as e:
                print(f"   ⚠️ Probe '{engine}' exception: {e}")

        shutil.rmtree(probe_dir, ignore_errors=True)
        print("   ❌ Kedua engine Blender (EEVEE & CYCLES) gagal pada tahap probe.")
        return ""

    def _encode_frames_to_mp4(self, frames_dir: str, clip_path: str, fps: int) -> bool:
        """Gabungkan frame PNG Blender menjadi video MP4 memakai FFmpeg."""
        pattern = os.path.join(frames_dir, "frame_%04d.png")
        vf = f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:flags=lanczos"
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-start_number", "1",
            "-i", pattern,
            "-vf", vf,
            "-c:v", "libx264",
            "-preset", "fast",
            "-pix_fmt", "yuv420p",
            clip_path,
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        if res.returncode == 0 and os.path.exists(clip_path) and os.path.getsize(clip_path) > 5000:
            return True
        print(f"   ⚠️ FFmpeg encode error: {res.stderr.decode('utf-8', errors='ignore')[-400:]}")
        return False

    def generate_frames(self, scenes: list) -> list:
        """Render seluruh adegan sebagai video 3D menggunakan Blender headless."""
        print(f"🎬 [{self.role}]: Memulai produksi {len(scenes)} adegan 3D Blender (karakter kotak-kotak)...")
        engine = self._select_render_engine()
        if not engine:
            return [dict(sc, video_clip_path=None, image_path=None) for sc in scenes]

        # CYCLES CPU render di 540x960 lalu di-upscale halus ke 720x1280 oleh FFmpeg agar 2x lebih cepat
        render_w = 540 if engine == "cycles" else VIDEO_WIDTH
        render_h = 960 if engine == "cycles" else VIDEO_HEIGHT
        render_fps = 24 if engine == "cycles" else FPS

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
                f"   🎥 Render Adegan {scene_id}/{len(scenes)} [{engine.upper()}]: "
                f"{animation_action} @ {environment} ({duration:.1f}s)"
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

            try:
                rc, out, err = self._run_blender(
                    scene_payload, frames_dir, width=render_w, height=render_h, fps=render_fps, engine=engine, timeout=360
                )
                pngs = glob.glob(os.path.join(frames_dir, "frame_*.png"))

                # Jika EEVEE gagal di tengah jalan, otomatis retry adegan ini dengan CYCLES CPU
                if (rc != 0 or not pngs) and engine == "eevee":
                    print(f"   🔄 EEVEE gagal pada Adegan {scene_id} (rc={rc}), beralih ke CYCLES CPU...")
                    print(f"      STDOUT: {out[-500:]}\n      STDERR: {err[-500:]}")
                    engine = "cycles"
                    self._engine_mode = "cycles"
                    render_w, render_h, render_fps = 540, 960, 24
                    shutil.rmtree(frames_dir, ignore_errors=True)
                    os.makedirs(frames_dir, exist_ok=True)
                    rc, out, err = self._run_blender(
                        scene_payload, frames_dir, width=render_w, height=render_h, fps=render_fps, engine="cycles", timeout=360
                    )
                    pngs = glob.glob(os.path.join(frames_dir, "frame_*.png"))

                if rc == 0 and pngs and self._encode_frames_to_mp4(frames_dir, clip_path, render_fps):
                    print(f"   ✅ Adegan {scene_id} selesai ({len(pngs)} frames, {os.path.getsize(clip_path)} bytes)")
                    sc_copy["video_clip_path"] = clip_path
                else:
                    print(f"   ❌ Gagal render Adegan {scene_id} (rc={rc}, frames={len(pngs)})")
                    print(f"      STDOUT: {out[-800:]}")
                    print(f"      STDERR: {err[-800:]}")
            except subprocess.TimeoutExpired:
                print(f"   ⏰ Timeout render Adegan {scene_id} (>6 menit)")
            except Exception as e:
                print(f"   ⚠️ Exception Blender Adegan {scene_id}: {e}")
            finally:
                shutil.rmtree(frames_dir, ignore_errors=True)

            updated_scenes.append(sc_copy)

        print("✅ Seluruh adegan 3D selesai di-render.")
        return updated_scenes
