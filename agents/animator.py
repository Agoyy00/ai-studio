import os
import json
import subprocess
import random
from config import SCENES_DIR, VIDEO_WIDTH, VIDEO_HEIGHT, FPS, CHAR_DIR, ANIMATION_PRESETS, ENVIRONMENT_MAP


class AnimatorAgent:
    """Karyawan AI: Lead 3D Animator (Blender Headless Renderer)
    
    Menggantikan pipeline download gambar statis dengan render 3D Blender
    menggunakan karakter GLB kotak-kotak gaya Dikotaku.
    """

    def __init__(self):
        self.role = "Lead 3D Animator"
        self.render_script = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts", "render_scene.py")

    def _detect_animation(self, visual_prompt: str) -> str:
        """Deteksi aksi animasi dari visual_prompt menggunakan keyword matching."""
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
        """Deteksi environment dari visual_prompt."""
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
        """Deteksi karakter dari visual_prompt. Return (main_char, extra_chars_list)."""
        prompt_lower = visual_prompt.lower()
        available = ["Kotak_Bimo", "Kotak_Boti", "Kotak_Oyen", "Kotak_PakJoko", "Kotak_Sari"]

        # Detect extra characters based on keywords
        extras = []
        if any(w in prompt_lower for w in ["students", "classmates", "crowd", "everyone", "people", "friends", "bullies"]):
            # Add 1-2 random extra characters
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

    def generate_frames(self, scenes: list) -> list:
        """Render seluruh adegan sebagai video 3D menggunakan Blender headless."""
        print(f"🎬 [{self.role}]: Me-render {len(scenes)} adegan 3D Blender (karakter kotak-kotak)...")
        updated_scenes = []

        for idx, sc in enumerate(scenes):
            scene_id = sc["scene_id"]
            visual_prompt = sc.get("composed_prompt", sc.get("visual_prompt", ""))
            duration = float(sc.get("duration_seconds", 5.5))
            camera_motion = sc.get("camera_motion", "zoom_in")

            # Auto-detect animation, environment, and characters from visual prompt
            animation_action = self._detect_animation(visual_prompt)
            environment = self._detect_environment(visual_prompt)
            main_char, extra_chars = self._detect_characters(visual_prompt)

            # Output path for this scene's rendered video
            clip_filename = f"scene_{scene_id}_3d.mp4"
            clip_path = os.path.join(SCENES_DIR, clip_filename)

            print(f"   🎥 Rendering Adegan {scene_id}/{len(scenes)}: {animation_action} @ {environment}")

            # Build scene data JSON for Blender script
            scene_json = json.dumps({
                "duration_seconds": duration,
                "camera_motion": camera_motion,
                "animation_action": animation_action,
                "character_model": main_char,
                "environment": environment,
                "num_characters": 1 + len(extra_chars),
                "extra_characters": extra_chars,
            })

            # Run Blender headless with software OpenGL fallback for GitHub Actions CPU
            env = os.environ.copy()
            env["LIBGL_ALWAYS_SOFTWARE"] = "1"
            cmd = [
                "xvfb-run", "-a", "-s", "-screen 0 1280x1280x24",
                "blender", "--background", "--python", self.render_script,
                "--",
                scene_json,
                clip_path,
                CHAR_DIR,
                str(VIDEO_WIDTH),
                str(VIDEO_HEIGHT),
                str(FPS),
            ]

            try:
                result = subprocess.run(
                    cmd,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    timeout=240  # Max 4 menit per scene
                )

                sc_copy = dict(sc)
                if result.returncode == 0 and os.path.exists(clip_path) and os.path.getsize(clip_path) > 5000:
                    print(f"   ✅ Adegan {scene_id} selesai ({os.path.getsize(clip_path)} bytes)")
                    sc_copy["video_clip_path"] = clip_path
                    sc_copy["image_path"] = None  # No static image anymore
                else:
                    stderr_tail = result.stderr.decode("utf-8", errors="ignore")[-500:]
                    print(f"   ❌ Gagal render Adegan {scene_id}: {stderr_tail}")
                    sc_copy["video_clip_path"] = None
                    sc_copy["image_path"] = None

                updated_scenes.append(sc_copy)

            except subprocess.TimeoutExpired:
                print(f"   ⏰ Timeout render Adegan {scene_id} (>3 menit)")
                sc_copy = dict(sc)
                sc_copy["video_clip_path"] = None
                sc_copy["image_path"] = None
                updated_scenes.append(sc_copy)
            except Exception as e:
                print(f"   ⚠️ Exception Blender Adegan {scene_id}: {e}")
                sc_copy = dict(sc)
                sc_copy["video_clip_path"] = None
                sc_copy["image_path"] = None
                updated_scenes.append(sc_copy)

        print("✅ Seluruh adegan 3D selesai di-render.")
        return updated_scenes
