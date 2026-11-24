from config import VISUAL_STYLES

class ArtDirectorAgent:
    """Karyawan AI: Art Director & Visual Prompter"""
    def __init__(self):
        self.role = "Art Director"

    def compose_prompts(self, scenes: list, style_key: str = "pixar-3d") -> list:
        print(f"🎨 [{self.role}]: Menyusun prompt visual konsisten gaya '{style_key}'...")
        style_suffix = VISUAL_STYLES.get(style_key, VISUAL_STYLES["pixar-3d"])
        
        enhanced_scenes = []
        for sc in scenes:
            raw_prompt = sc["visual_prompt"]
            # Prompt lengkap dengan spesifikasi vertikal 9:16 dan kualitas sinematik
            full_prompt = f"{raw_prompt}, {style_suffix}, vertical composition, 9:16 aspect ratio, master quality, award-winning cinematography, ultra sharp focus"
            
            sc_copy = dict(sc)
            sc_copy["composed_prompt"] = full_prompt
            enhanced_scenes.append(sc_copy)
            
        print("✅ Semua visual prompt per adegan telah diselaraskan.")
        return enhanced_scenes
