from config import VISUAL_STYLES

class ArtDirectorAgent:
    """Karyawan AI: Art Director & Visual Consistency Lock"""
    def __init__(self):
        self.role = "Art Director"

    def compose_prompts(self, scenes: list, style_key: str = "sabian-3d", character_sheet: str = None) -> list:
        print(f"🎨 [{self.role}]: Mengunci konsistensi karakter & gaya '{style_key}' untuk {len(scenes)} adegan...")
        style_suffix = VISUAL_STYLES.get(style_key, VISUAL_STYLES["sabian-3d"])
        char_desc = character_sheet or "an expressive Indonesian teenage boy in a white oversized hoodie"

        enhanced_scenes = []
        for sc in scenes:
            raw_action = sc["visual_prompt"]
            # Pastikan prompt 100% Bahasa Inggris dengan karakter terkunci di setiap adegan
            full_prompt = (
                f"{char_desc}, {raw_action}, {style_suffix}, "
                f"vertical 9:16 portrait composition, vibrant cinematic lighting, master quality"
            )

            sc_copy = dict(sc)
            sc_copy["composed_prompt"] = full_prompt
            enhanced_scenes.append(sc_copy)

        print("✅ Seluruh prompt visual telah terkunci konsistensinya.")
        return enhanced_scenes
