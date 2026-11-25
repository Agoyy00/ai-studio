from config import VISUAL_STYLES


class ArtDirectorAgent:
    """Karyawan AI: Art Director & Visual Consistency Lock
    
    Versi 3D: Compose prompt tetap dipakai untuk deskripsi adegan (digunakan
    animator untuk auto-detect environment, animasi, dan karakter).
    """

    def __init__(self):
        self.role = "Art Director"

    def compose_prompts(self, scenes: list, style_key: str = "blender-3d", character_sheet: str = None) -> list:
        print(f"🎨 [{self.role}]: Mengunci konsistensi karakter & environment untuk {len(scenes)} adegan...")
        style_suffix = VISUAL_STYLES.get(style_key, VISUAL_STYLES.get("blender-3d", ""))
        char_desc = character_sheet or "blocky cubic character Kotak_Bimo, simple geometric style"

        enhanced_scenes = []
        for sc in scenes:
            raw_action = sc["visual_prompt"]
            # Compose full prompt (digunakan oleh animator untuk auto-detect)
            full_prompt = (
                f"{char_desc}, {raw_action}, {style_suffix}, "
                f"vertical 9:16 portrait composition, vibrant cinematic lighting"
            )

            sc_copy = dict(sc)
            sc_copy["composed_prompt"] = full_prompt
            enhanced_scenes.append(sc_copy)

        print("✅ Seluruh prompt visual telah terkunci konsistensinya.")
        return enhanced_scenes
