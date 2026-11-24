import sys
import argparse
from agents.ideator import IdeatorAgent
from agents.scriptwriter import ScriptwriterAgent
from agents.art_director import ArtDirectorAgent
from agents.voiceover import VoiceoverAgent
from agents.animator import AnimatorAgent
from agents.video_editor import VideoEditorAgent
from agents.telegram_sender import TelegramSenderAgent

def main():
    parser = argparse.ArgumentParser(description="AI Animation Studio - Automated Production Pipeline")
    parser.add_argument("--topic", type=str, default=None, help="Topik atau tema cerita animasi")
    parser.add_argument("--style", type=str, default="pixar-3d", help="Gaya visual (pixar-3d, anime-cinematic, cyberpunk-comic, claymation-dark)")
    parser.add_argument("--voice", type=str, default="male_narrator", help="Preset dubbing (male_narrator, female_expressive)")
    args = parser.parse_args()

    print("=" * 60)
    print("🚀 MEMULAI PRODUKSI DI AI ANIMATION STUDIO")
    print("=" * 60)

    # 1. Karyawan AI: Ideation
    ideator = IdeatorAgent()
    idea = ideator.brainstorm(args.topic)
    style = args.style if args.style else idea.get("style", "pixar-3d")

    # 2. Karyawan AI: Scriptwriter
    scriptwriter = ScriptwriterAgent()
    scenes = scriptwriter.write_script(idea)

    # 3. Karyawan AI: Art Director
    art_director = ArtDirectorAgent()
    scenes_with_prompts = art_director.compose_prompts(scenes, style_key=style)

    # 4. Karyawan AI: Voiceover & Dubbing
    voice_agent = VoiceoverAgent()
    scenes_with_audio = voice_agent.generate_dubbing(scenes_with_prompts, voice_preset=args.voice)

    # 5. Karyawan AI: Lead Animator
    animator = AnimatorAgent()
    scenes_with_visuals = animator.generate_frames(scenes_with_audio)

    # 6. Karyawan AI: Video Editor (Post-Production)
    editor = VideoEditorAgent()
    final_video = editor.render_final_movie(scenes_with_visuals)

    print("=" * 60)
    if final_video:
        print(f"🎉 PRODUKSI SELESAI! Video siap ditonton: {final_video}")
        # Kirim ke Telegram untuk review pribadi
        caption = (
            f"🎬 *{idea.get('title', 'Short Movie')}*\n"
            f"🏷️ *Niche:* {idea.get('niche', 'Animasi')}\n"
            f"🎨 *Style:* {style}\n\n"
            f"📝 *Konsep:*\n{idea.get('logline', '')}\n\n"
            f"🤖 _Dihasilkan otomatis oleh AI Studio - Mode Review Pribadi_"
        )
        telegram_agent = TelegramSenderAgent()
        telegram_agent.send_video(final_video, caption=caption)
    else:
        print("⚠️ Pipeline selesai, gambar dan audio sudah di-generate.")
        print("   (Pastikan FFmpeg terinstall di mesin jika ingin auto-render video final)")
    print("=" * 60)

if __name__ == "__main__":
    main()
