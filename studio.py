import sys
import argparse
from agents.ideator import IdeatorAgent
from agents.scriptwriter import ScriptwriterAgent
from agents.art_director import ArtDirectorAgent
from agents.voiceover import VoiceoverAgent
from agents.animator import AnimatorAgent
from agents.sound_designer import SoundDesignerAgent
from agents.video_editor import VideoEditorAgent
from agents.telegram_sender import TelegramSenderAgent

def main():
    parser = argparse.ArgumentParser(description="AI Animation Studio - Automated 1-Minute Short Movie Pipeline")
    parser.add_argument("--topic", type=str, default=None, help="Topik atau tema cerita animasi")
    parser.add_argument("--style", type=str, default="sabian-3d", help="Gaya visual (sabian-3d, pixar-3d, anime-cinematic, cyberpunk-comic, claymation-dark)")
    parser.add_argument("--voice", type=str, default="male_energetic", help="Preset dubbing (male_energetic, female_energetic, male_narrator, female_expressive)")
    args = parser.parse_args()

    print("=" * 60)
    print("🚀 MEMULAI PRODUKSI FILM PENDEK 1 MENIT - AI STUDIO")
    print("=" * 60)

    # 1. Karyawan AI: Ideation
    ideator = IdeatorAgent()
    idea = ideator.brainstorm(args.topic)
    style = args.style if args.style else idea.get("style", "sabian-3d")
    char_sheet = idea.get("character_sheet")

    # 2. Karyawan AI: Scriptwriter (10 Adegan POV 1 Menit)
    scriptwriter = ScriptwriterAgent()
    scenes = scriptwriter.write_script(idea)

    # 3. Karyawan AI: Art Director (Character Consistency Lock)
    art_director = ArtDirectorAgent()
    scenes_with_prompts = art_director.compose_prompts(scenes, style_key=style, character_sheet=char_sheet)

    # 4. Karyawan AI: Voiceover & Pengukur Durasi Akurat
    voice_agent = VoiceoverAgent()
    scenes_with_audio = voice_agent.generate_dubbing(scenes_with_prompts, voice_preset=args.voice)

    # 5. Karyawan AI: Sound Designer (Generate Backsound Musik)
    total_duration = sum(s.get("duration_seconds", 5.5) for s in scenes_with_audio)
    sound_designer = SoundDesignerAgent()
    bgm_path = sound_designer.generate_bgm(duration_seconds=total_duration + 1.0)

    # 6. Karyawan AI: Lead Animator (Render Visual 10 Adegan)
    animator = AnimatorAgent()
    scenes_with_visuals = animator.generate_frames(scenes_with_audio)

    # 7. Karyawan AI: Video Editor (Subtitle Pop + Kamera Dinamis + Mixing BGM)
    editor = VideoEditorAgent()
    final_video = editor.render_final_movie(scenes_with_visuals, bgm_path=bgm_path)

    print("=" * 60)
    if final_video:
        print(f"🎉 PRODUKSI SELESAI! Total Durasi: ~{total_duration:.0f} detik | File: {final_video}")
        caption = (
            f"🎬 *{idea.get('title', 'Short Movie')}*\n"
            f"⏱️ *Durasi:* ~{int(total_duration)} detik ({len(scenes)} Adegan)\n"
            f"🏷️ *Niche:* {idea.get('niche', 'Storytelling')}\n"
            f"🎨 *Style:* {style}\n\n"
            f"📝 *Sinopsis:*\n{idea.get('logline', '')}\n\n"
            f"🤖 _AI Animation Studio - Siap Review di Telegram_"
        )
        telegram_agent = TelegramSenderAgent()
        telegram_agent.send_video(final_video, caption=caption)
    else:
        print("❌ GAGAL: Video MP4 tidak berhasil diproduksi!")
        sys.exit(1)
    print("=" * 60)

if __name__ == "__main__":
    main()
