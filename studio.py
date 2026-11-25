import argparse
import os
import sys
import time
from datetime import datetime, date, timezone, timedelta

from config import (
    DEFAULT_BATCH_COUNT,
    LLM_COOLDOWN_SECONDS,
    SCHEDULE_ANCHOR_WIB,
    SCHEDULE_INTERVAL_DAYS,
)
from agents.history_manager import HistoryManager
from agents.ideator import IdeatorAgent
from agents.scriptwriter import ScriptwriterAgent
from agents.voiceover import VoiceoverAgent
from agents.telegram_sender import TelegramSenderAgent


WIB_TZ = timezone(timedelta(hours=7))


def is_scheduled_delivery_day(now_wib: datetime) -> tuple:
    """Cek apakah hari ini (WIB) tepat jatuh pada jadwal 2 hari sekali mulai SCHEDULE_ANCHOR_WIB."""
    anchor = date.fromisoformat(SCHEDULE_ANCHOR_WIB)
    today = now_wib.date()
    days_diff = (today - anchor).days
    is_due = days_diff >= 0 and (days_diff % SCHEDULE_INTERVAL_DAYS == 0)
    return is_due, days_diff, today


def main():
    parser = argparse.ArgumentParser(description="AI Studio - 5 Viral Scripts & Voiceover Studio")
    parser.add_argument("--count", type=int, default=DEFAULT_BATCH_COUNT, help="Jumlah paket naskah + voice yang dibuat")
    parser.add_argument("--topic", type=str, default="", help="Topik khusus opsional (kosongkan untuk 5 topik segar otomatis)")
    parser.add_argument("--voice", type=str, default="auto", help="Preset voiceover (auto / male_energetic / female_energetic / ...)")
    parser.add_argument("--scheduled", action="store_true", help="Tandai run dari jadwal cron otomatis")
    parser.add_argument("--no-ai", action="store_true", help="Lewati panggilan LLM (pakai vault naskah terkurasi untuk uji cepat)")
    args = parser.parse_args()

    now_wib = datetime.now(WIB_TZ)
    wib_label = now_wib.strftime("%d %b %Y, %H:%M WIB")

    print("=" * 64, flush=True)
    print(f"🎙️ AI SCRIPT & VOICE STUDIO | {wib_label}", flush=True)
    print("=" * 64, flush=True)

    history_mgr = HistoryManager()
    history_data = history_mgr.load()

    # Gate 2 hari sekali jika dipicu jadwal cron otomatis
    if args.scheduled:
        is_due, days_diff, today_wib = is_scheduled_delivery_day(now_wib)
        if not is_due:
            print(
                f"⏭️ Hari ini ({today_wib}) belum jadwal kirim (h+{days_diff} dari anchor {SCHEDULE_ANCHOR_WIB}, interval {SCHEDULE_INTERVAL_DAYS} hari).",
                flush=True,
            )
            return
        if history_data.get("last_sent_wib") == today_wib.isoformat():
            print(f"⏭️ Jadwal hari ini ({today_wib}) sudah terkirim sebelumnya. Skip duplikat.", flush=True)
            return
        print(f"⏰ Jadwal pengiriman 2-harian aktif hari ini ({today_wib}, h+{days_diff})!", flush=True)

    ideator = IdeatorAgent()
    scriptwriter = ScriptwriterAgent()
    voice_agent = VoiceoverAgent()
    telegram = TelegramSenderAgent()

    count = max(1, min(10, args.count))
    ideas = ideator.pick_batch_ideas(
        count=count,
        sent_ids=history_data.get("sent_ids", []),
        custom_topic=args.topic,
    )

    # Kirim ringkasan pagi terlebih dahulu ke Telegram
    telegram.send_batch_summary(ideas, wib_label)

    has_gemini = bool(os.getenv("GEMINI_API_KEY"))
    allow_ai = not args.no_ai
    produced_scripts = []
    last_llm_call_ts = 0.0

    for idx, idea in enumerate(ideas, start=1):
        print(f"\n--- 📦 Memproduksi Paket {idx}/{len(ideas)}: {idea['title']} ---", flush=True)

        # Jaga jeda 46 detik antar request Pollinations gratis (kecuali jika pakai Gemini key atau no-ai)
        if allow_ai and not has_gemini and last_llm_call_ts > 0:
            elapsed_since = time.time() - last_llm_call_ts
            wait_needed = LLM_COOLDOWN_SECONDS - elapsed_since
            if wait_needed > 1:
                print(f"⏳ Menunggu sisa cooldown LLM gratis {int(wait_needed)}s sambil siapin naskah berikutnya...", flush=True)
                time.sleep(wait_needed)

        last_llm_call_ts = time.time()
        script_data = scriptwriter.write_one_script(
            idea,
            sent_titles=history_data.get("sent_titles", []),
            allow_ai=allow_ai,
        )

        # Generate voiceover MP3 utuh untuk naskah ini
        voiced_script = voice_agent.generate_script_voiceover(
            script_data,
            script_index=idx,
            voice_override=args.voice,
        )

        # Kirim teks naskah + prompt copy-paste + file MP3 ke Telegram berurutan
        sent_ok = telegram.send_script_package(voiced_script, idx=idx, total=len(ideas))
        if sent_ok:
            produced_scripts.append(voiced_script)

    if not produced_scripts:
        print("❌ Tidak ada paket naskah + voice yang berhasil dikirim.", flush=True)
        sys.exit(1)

    history_mgr.record_batch(history_data, produced_scripts, now_wib.date().isoformat())
    print(f"\n🎉 SELESAI! {len(produced_scripts)}/{len(ideas)} naskah & audio MP3 berhasil dikirim ke Telegram!", flush=True)


if __name__ == "__main__":
    main()
