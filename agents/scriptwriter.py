class ScriptwriterAgent:
    """Karyawan AI: Penulis Naskah & Storyboarder"""
    def __init__(self):
        self.role = "Head Screenwriter"

    def write_script(self, idea: dict) -> list:
        print(f"✍️ [{self.role}]: Menulis naskah scene-by-scene & storyboard...")
        title = idea.get("title", "Kisah Pendek")
        logline = idea.get("logline", "")

        # Template 4 adegan terstruktur (Hook -> Konflik -> Klimaks -> Resolusi/Ending Loop)
        scenes = [
            {
                "scene_id": 1,
                "duration_seconds": 5,
                "voiceover": f"Pernahkah kamu membayangkan... {logline[:60]}?",
                "visual_prompt": f"Dramatic opening shot of {title}, wide angle, introducing the main cute character in a cinematic setting",
                "camera_motion": "zoom_in"
            },
            {
                "scene_id": 2,
                "duration_seconds": 6,
                "voiceover": "Semuanya tampak normal, sampai kejanggalan aneh ini mulai terjadi di depan mata.",
                "visual_prompt": f"Close-up intense reaction of the character, surprising discovery, glowing mysterious artifact or clue, detailed expression",
                "camera_motion": "pan_right"
            },
            {
                "scene_id": 3,
                "duration_seconds": 6,
                "voiceover": "Waktu terus berdetak, dan satu keputusan nekat harus segera diambil sebelum terlambat!",
                "visual_prompt": f"Fast-paced dynamic action scene, running or jumping, epic particle effects, suspenseful cinematic atmosphere",
                "camera_motion": "zoom_out"
            },
            {
                "scene_id": 4,
                "duration_seconds": 5,
                "voiceover": "Dan rahasia terbesar pun akhirnya terungkap. Menurutmu, apa yang terjadi selanjutnya?",
                "visual_prompt": f"Breathtaking climax scene, magical reveal, emotional heartwarming lighting, cinematic resolution",
                "camera_motion": "zoom_in"
            }
        ]

        print(f"✅ Naskah selesai: {len(scenes)} adegan siap diproduksi.")
        return scenes
