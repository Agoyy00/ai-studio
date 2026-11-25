import os
import json
import glob
import shutil
import subprocess
import time
from config import SCENES_DIR, VIDEO_WIDTH, VIDEO_HEIGHT, FPS, CHAR_DIR


# Profile resolusi & FPS agar render CPU mulus tanpa noise dan selesai dalam ~10-20 menit
ENGINE_PROFILES = {
    "workbench": {"width": 540, "height": 960, "fps": 20, "max_probe_5f_sec": 10.0},
    "eevee": {"width": 450, "height": 800, "fps": 18, "max_probe_5f_sec": 5.5},
    "cycles": {"width": 432, "height": 768, "fps": 16, "max_probe_5f_sec": 35.0},
}


class AnimatorAgent:
    """Karyawan AI: Lead 3D Animator (Blender Headless Renderer + Story Choreography)

    Menggunakan `stage` terstruktur dari ArtDirector/Scriptwriter untuk membangun
    set 3D, karakter utama + cast tambahan, makhluk cerita, properti, aksi ekspresif,
    dan sudut kamera sinematik. Otomatis menguji denoising OpenImageDenoise (OIDN)
    serta fallback FFmpeg hqdn3d agar hasil bersih tanpa noise bintik-bintik.
    """

    def __init__(self):
        self.role = "Lead 3D Animator"
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.render_script = os.path.join(base_dir, "scripts", "render_scene.py")
        self._engine_mode = None
        self._use_oidn = True

    def _run_blender(
        self,
        scene_payload: dict,
        frames_dir: str,
        width: int,
        height: int,
        fps: int,
        engine: str,
        use_oidn: bool = True,
        timeout: int = 240,
    ) -> tuple:
        payload = dict(scene_payload)
        payload["render_engine"] = engine
        payload["use_denoising"] = use_oidn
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
            cmd = blender_args

        result = subprocess.run(
            cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        return (
            result.returncode,
            result.stdout.decode("utf-8", errors="ignore"),
            result.stderr.decode("utf-8", errors="ignore"),
        )

    def _select_render_engine(self) -> str:
        """Benchmark 5 frame untuk memilih engine tercepat & paling bersih."""
        if self._engine_mode:
            return self._engine_mode

        probe_dir = os.path.join(SCENES_DIR, "_probe_frames")
        probe_payload = {
            "duration_seconds": 0.3,
            "animation_action": "talking_gesture",
            "camera_shot": "medium_front",
            "character_model": "Kotak_Bimo",
            "environment": "school_courtyard",
            "extra_characters": [],
            "props": [],
            "creature": "",
            "head_badge": "",
            "probe_frames": 5,
        }

        working_fallback = None

        # Urutan prioritas: EEVEE (fast) -> WORKBENCH (cartoon no-noise!) -> CYCLES CPU (OIDN)
        for engine in ("eevee", "workbench", "cycles"):
            prof = ENGINE_PROFILES[engine]
            oidn_options = [True, False] if engine == "cycles" else [False]

            for try_oidn in oidn_options:
                shutil.rmtree(probe_dir, ignore_errors=True)
                os.makedirs(probe_dir, exist_ok=True)
                label = f"{engine.upper()}{'+OIDN' if try_oidn else ''}"
                print(
                    f"   🧪 Benchmark '{label}' (5 frames @ {prof['width']}x{prof['height']} {prof['fps']}fps)...",
                    flush=True,
                )
                t0 = time.time()
                try:
                    rc, out, err = self._run_blender(
                        probe_payload,
                        probe_dir,
                        width=prof["width"],
                        height=prof["height"],
                        fps=prof["fps"],
                        engine=engine,
                        use_oidn=try_oidn,
                        timeout=75,
                    )
                    elapsed = time.time() - t0
                    rendered_pngs = glob.glob(os.path.join(probe_dir, "*.png"))
                    if rc == 0 and len(rendered_pngs) >= 5 and os.path.getsize(rendered_pngs[0]) > 1000:
                        print(f"   ⏱️ '{label}' 5 frames selesai dalam {elapsed:.1f}s!", flush=True)
                        if elapsed <= prof["max_probe_5f_sec"] or engine == "cycles":
                            self._engine_mode = engine
                            self._use_oidn = try_oidn
                            shutil.rmtree(probe_dir, ignore_errors=True)
                            print(f"   ✅ Engine terpilih: {label}!", flush=True)
                            return engine
                        if not working_fallback:
                            working_fallback = (engine, try_oidn)
                        break
                    else:
                        print(f"   ⚠️ Probe '{label}' gagal (rc={rc}, frames={len(rendered_pngs)}):", flush=True)
                        print(f"      STDERR: {err[-400:]}", flush=True)
                except Exception as e:
                    print(f"   ⚠️ Probe '{label}' exception: {e}", flush=True)

        shutil.rmtree(probe_dir, ignore_errors=True)
        if working_fallback:
            self._engine_mode, self._use_oidn = working_fallback
            print(f"   ℹ️ Memakai fallback: {self._engine_mode.upper()}", flush=True)
            return self._engine_mode

        print("   ❌ Semua engine Blender gagal pada tahap probe.", flush=True)
        return ""

    def _encode_frames_to_mp4(self, frames_dir: str, clip_path: str, fps: int, apply_denoise_filter: bool = False) -> bool:
        """Gabungkan PNG Blender menjadi MP4 dengan Lanczos upscale + opsional FFmpeg denoiser."""
        pattern = os.path.join(frames_dir, "frame_%04d.png")
        vf = f"scale={VIDEO_WIDTH}:{VIDEO_HEIGHT}:flags=lanczos"
        if apply_denoise_filter:
            vf = f"hqdn3d=4:3:6:4.5,{vf}"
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
        """Render seluruh adegan 3D sesuai arahan panggung (`stage`)."""
        print(f"🎬 [{self.role}]: Memulai produksi {len(scenes)} adegan 3D Short Movie...", flush=True)
        engine = self._select_render_engine()
        if not engine:
            return [dict(sc, video_clip_path=None, image_path=None) for sc in scenes]

        prof = ENGINE_PROFILES[engine]
        render_w, render_h, render_fps = prof["width"], prof["height"], prof["fps"]
        need_ffmpeg_denoise = (engine == "cycles" and not self._use_oidn)

        updated_scenes = []
        for sc in scenes:
            scene_id = sc["scene_id"]
            duration = float(sc.get("duration_seconds", 5.5))
            stage = sc.get("stage") or {}

            environment = stage.get("environment", "school_courtyard")
            animation_action = stage.get("action", "talking_gesture")
            camera_shot = stage.get("camera_shot", "medium_front")
            main_char = stage.get("character_model", "Kotak_Bimo")
            extra_chars = stage.get("extra_actors", [])
            extra_action = stage.get("extra_action", "idle")
            props = stage.get("props", [])
            creature = stage.get("creature", "")
            creature_action = stage.get("creature_action", "")
            head_badge = stage.get("head_badge", "")
            vfx = stage.get("vfx", "")
            face_target = stage.get("face_target", "")

            frames_dir = os.path.join(SCENES_DIR, f"scene_{scene_id}_frames")
            shutil.rmtree(frames_dir, ignore_errors=True)
            os.makedirs(frames_dir, exist_ok=True)
            clip_path = os.path.join(SCENES_DIR, f"scene_{scene_id}_3d.mp4")

            print(
                f"   🎥 Render Adegan {scene_id}/{len(scenes)} [{engine.upper()}]: "
                f"act={animation_action} | env={environment} | shot={camera_shot}"
                + (f" | vfx={vfx}" if vfx else "")
                + (f" | {creature}" if creature else ""),
                flush=True,
            )

            scene_payload = {
                "duration_seconds": duration,
                "animation_action": animation_action,
                "camera_shot": camera_shot,
                "character_model": main_char,
                "environment": environment,
                "extra_characters": extra_chars,
                "extra_action": extra_action,
                "props": props,
                "creature": creature,
                "creature_action": creature_action,
                "head_badge": head_badge,
                "vfx": vfx,
                "face_target": face_target,
            }

            sc_copy = dict(sc)
            sc_copy["video_clip_path"] = None
            sc_copy["image_path"] = None

            t_scene = time.time()
            try:
                rc, out, err = self._run_blender(
                    scene_payload,
                    frames_dir,
                    width=render_w,
                    height=render_h,
                    fps=render_fps,
                    engine=engine,
                    use_oidn=self._use_oidn,
                    timeout=300,
                )
                pngs = glob.glob(os.path.join(frames_dir, "frame_*.png"))

                if rc == 0 and pngs and self._encode_frames_to_mp4(frames_dir, clip_path, render_fps, apply_denoise_filter=need_ffmpeg_denoise):
                    elapsed_s = time.time() - t_scene
                    print(f"   ✅ Adegan {scene_id} selesai dalam {elapsed_s:.1f}s ({len(pngs)} frames)", flush=True)
                    sc_copy["video_clip_path"] = clip_path
                else:
                    print(f"   ❌ Gagal render Adegan {scene_id} (rc={rc}, frames={len(pngs)})", flush=True)
                    print(f"      STDOUT: {out[-500:]}\n      STDERR: {err[-500:]}", flush=True)
            except subprocess.TimeoutExpired:
                print(f"   ⏰ Timeout render Adegan {scene_id} (>5 menit)", flush=True)
            except Exception as e:
                print(f"   ⚠️ Exception Blender Adegan {scene_id}: {e}", flush=True)
            finally:
                shutil.rmtree(frames_dir, ignore_errors=True)

            updated_scenes.append(sc_copy)

        print("✅ Seluruh adegan 3D selesai di-render.", flush=True)
        return updated_scenes
