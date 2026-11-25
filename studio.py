import sys
import argparse
import time
from agents.ideator import IdeatorAgent
from agents.series_manager import SeriesManager
from agents.scriptwriter import ScriptwriterAgent
from agents.art_director import ArtDirectorAgent
from agents.voiceover import VoiceoverAgent
from agents.animator import AnimatorAgent
from agents.sound_designer import SoundDesignerAgent
from agents.video_editor import VideoEditorAgent
from agents.telegram_sender import TelegramSenderAgent


def produce_video(scenes: list, title: str, niche: str, logline: str, style: str, voice: str, char_sheet: str, part_label: str = None) -> str:
    """Menjalankan pipeline produksi lengkap (Art -> Dubbing -> BGM -> Visual -> FFmpeg -> Telegram)."""
    art_director = ArtDirectorAgent()
    scenes_with_prompts = art_director.compose_prompts(scenes, style_key=style, character_sheet=char_sheet)

    voice_agent = VoiceoverAgent()
    scenes_with_audio = voice_agent.generate_dubbing(scenes_with_prompts, voice_preset=voice)

    total_duration = sum(s.get("duration_seconds", 5.5) for s in scenes_with_audio)
    sound_designer = SoundDesignerAgent()
    bgm_path = sound_designer.generate_bgm(duration_seconds=total_duration + 1.0)

    animator = AnimatorAgent()
    scenes_with_visuals = animator.generate_frames(scenes_with_audio)

    editor = VideoEditorAgent()
    final_video = editor.render_final_movie(scenes_with_visuals, bgm_path=bgm_path)

    if not final_video:
        print("❌ GAGAL: Video MP4 tidak berhasil diproduksi!")
        return ""

    part_tag = f" ({part_label})" if part_label else ""
    caption = (
        f"🎬 *{title}{part_tag}*\n"
        f"⏱️ *Durasi:* ~{int(total_duration)} detik ({len(scenes)} Adegan)\n"
        f"🏷️ *Niche:* {niche}\n"
        f"🎨 *Style:* {style}\n\n"
        f"📝 *Ringkasan:*\n{logline}\n\n"
        f"🤖 _AI Animation Studio - Siap Review di Telegram_"
    )
    telegram = TelegramSenderAgent()
    telegram.send_video(final_video, caption=caption)
    return final_video


def run_series_mode(args):
    series_manager = SeriesManager()
    scriptwriter = ScriptwriterAgent()
    telegram = TelegramSenderAgent()

    series_data = series_manager.load_or_create(args.series_id, args.topic, args.style)
    part_num = series_data.get("current_part", 1)
    style = args.style if args.style else series_data.get("style", "sabian-3d")
    char_sheet = series_data.get("main_character") or series_data.get("character_bible")

    chosen_draft = None
    drafts = series_data.get("pending_drafts", [])
    last_uid = series_data.get("last_telegram_update_id", 0)

    # 1. Jika user memilih manual lewat input GitHub Actions (--draft-choice 1/2/3)
    if drafts and args.draft_choice in ("1", "2", "3"):
        idx = int(args.draft_choice) - 1
        if 0 <= idx < len(drafts):
            chosen_draft = drafts[idx]
            print(f"✅ Draft {args.draft_choice} dipilih langsung lewat workflow input.")

    # 2. Jika sudah ada pending drafts, cek apakah user sudah membalas di Telegram sebelumnya
    if not chosen_draft and drafts:
        print("🔍 Memeriksa balasan Telegram untuk draft yang tertunda...")
        reply = telegram.check_pending_reply(last_uid)
        if reply:
            last_uid = reply["update_id"]
            series_data["last_telegram_update_id"] = last_uid
            if reply["action"] == "select":
                choice_idx = min(max(1, reply["choice"]), len(drafts)) - 1
                chosen_draft = drafts[choice_idx]
            elif reply["action"] == "regen":
                telegram.send_text("🔄 Catatan revisi diterima! Tim Scriptwriter sedang meracik 3 alternatif draft baru...")
                drafts = scriptwriter.generate_series_drafts(series_data, feedback=reply.get("feedback"))
                series_data["pending_drafts"] = drafts
                last_uid = telegram.send_draft_options(series_data, drafts)
                series_data["last_telegram_update_id"] = last_uid
                series_manager.save(series_data)
        else:
            telegram.send_text(
                f"⏳ Masih menunggu keputusanmu untuk *Part {part_num}*.\n"
                f"Silakan pencet tombol pilihan draft di atas atau kirim `revisi: ...`!"
            )

    # 3. Jika belum ada pending drafts sama sekali -> buat 3 alternatif draft & kirim ke Telegram
    if not drafts:
        spontaneous_reply = telegram.check_pending_reply(last_uid)
        initial_feedback = None
        if spontaneous_reply:
            last_uid = spontaneous_reply["update_id"]
            series_data["last_telegram_update_id"] = last_uid
            if spontaneous_reply.get("feedback"):
                initial_feedback = spontaneous_reply["feedback"]

        drafts = scriptwriter.generate_series_drafts(series_data, feedback=initial_feedback)
        series_data["pending_drafts"] = drafts
        last_uid = telegram.send_draft_options(series_data, drafts)
        series_data["last_telegram_update_id"] = last_uid
        series_manager.save(series_data)

    # 4. Standby menunggu persetujuan / revisi dari Telegram jika belum ada draft terpilih
    deadline = time.time() + max(0, args.wait_approval)
    while not chosen_draft and time.time() < deadline:
        remaining = int(deadline - time.time())
        if remaining <= 0:
            break
        reply = telegram.wait_for_approval(last_uid, timeout_seconds=remaining)
        if not reply:
            break

        last_uid = reply["update_id"]
        series_data["last_telegram_update_id"] = last_uid

        if reply["action"] == "select":
            choice_idx = min(max(1, reply["choice"]), len(drafts)) - 1
            chosen_draft = drafts[choice_idx]
            break
        elif reply["action"] == "regen":
            telegram.send_text("🔄 Siap Bos! Tim Scriptwriter sedang membuat 3 alternatif draft baru...")
            drafts = scriptwriter.generate_series_drafts(series_data, feedback=reply.get("feedback"))
            series_data["pending_drafts"] = drafts
            last_uid = telegram.send_draft_options(series_data, drafts)
            series_data["last_telegram_update_id"] = last_uid
            series_manager.save(series_data)
            # Beri perpanjangan waktu 3 menit setelah revisi dikirim
            deadline = max(deadline, time.time() + 180)

    # Jika waktu tunggu habis dan user belum memilih -> simpan state ke GitHub & keluar dengan rapi
    if not chosen_draft:
        series_manager.save(series_data)
        telegram.send_text(
            f"💾 *Draft Part {part_num} sudah disimpan aman di GitHub.*\n"
            f"Kapanpun kamu sempat memilih tombol draft atau kirim pesan `revisi: ...` di chat ini, "
            f"tinggal jalankan *Run workflow* lagi dan studio langsung eksekusi videonya!"
        )
        print("⏸️ Menunggu persetujuan user di Telegram. Draft tersimpan untuk eksekusi berikutnya.")
        return

    # 5. Draft Disetujui -> Eksekusi Produksi Video!
    ep_title = chosen_draft.get("episode_title", f"Part {part_num}")
    telegram.send_text(
        f"🚀 *Draft {chosen_draft['option_id']} Disetujui!*\n"
        f"🎬 *Episode:* {ep_title} (Part {part_num})\n"
        f"⏳ Tim AI Studio mulai memproduksi dubbing, 10 visual, musik & video (~8 menit)..."
    )

    final_video = produce_video(
        scenes=chosen_draft["scenes"],
        title=series_data.get("title", "Serial AI Studio"),
        niche=series_data.get("niche", "Storytelling Serial"),
        logline=chosen_draft.get("premise", ""),
        style=style,
        voice=args.voice,
        char_sheet=char_sheet,
        part_label=f"Part {part_num} - {ep_title}"
    )

    if not final_video:
        series_manager.save(series_data)
        telegram.send_text("⚠️ Produksi video gagal di tahap render. Coba jalankan workflow ulang.")
        sys.exit(1)

    # 6. Catat progres Part ke memori serial
    series_manager.advance_part(series_data, chosen_draft)
    telegram.send_text(
        f"✅ *Part {part_num} selesai & memori cerita sudah di-update!*\n"
        f"👉 Jalankan *Run workflow* lagi kapan pun kamu siap menyiapkan Draft untuk *Part {part_num + 1}*."
    )


def run_standalone_mode(args):
    ideator = IdeatorAgent()
    idea = ideator.brainstorm(args.topic)
    style = args.style if args.style else idea.get("style", "sabian-3d")
    char_sheet = idea.get("character_sheet")

    scriptwriter = ScriptwriterAgent()
    scenes = scriptwriter.write_script(idea)

    final_video = produce_video(
        scenes=scenes,
        title=idea.get("title", "Short Movie"),
        niche=idea.get("niche", "Storytelling"),
        logline=idea.get("logline", ""),
        style=style,
        voice=args.voice,
        char_sheet=char_sheet
    )
    if not final_video:
        TelegramSenderAgent().send_text("⚠️ Produksi video 3D gagal di tahap render. Cek log GitHub Actions untuk detail error.")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description="AI Animation Studio - Automated 1-Minute & Multi-Part Pipeline")
    parser.add_argument("--mode", type=str, default="series", choices=["series", "standalone"], help="Mode produksi: series (ber-part + draft Telegram) atau standalone")
    parser.add_argument("--series-id", type=str, default="aura_kosong", help="ID serial untuk mode series (contoh: aura_kosong)")
    parser.add_argument("--topic", type=str, default=None, help="Topik cerita (untuk serial baru atau video standalone)")
    parser.add_argument("--style", type=str, default="blender-3d", help="Gaya visual")
    parser.add_argument("--voice", type=str, default="male_energetic", help="Preset dubbing")
    parser.add_argument("--draft-choice", type=str, default="auto_telegram", help="Pilihan draft manual (auto_telegram, 1, 2, 3)")
    parser.add_argument("--wait-approval", type=int, default=300, help="Detik standby menunggu pilihan draft di Telegram")
    args = parser.parse_args()

    print("=" * 60)
    print(f"🚀 AI ANIMATION STUDIO | MODE: {args.mode.upper()}")
    print("=" * 60)

    if args.mode == "series":
        run_series_mode(args)
    else:
        run_standalone_mode(args)


if __name__ == "__main__":
    main()
