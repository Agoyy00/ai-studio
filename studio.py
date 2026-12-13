import argparse
import sys
from datetime import datetime, date, timezone, timedelta

from config import (
    DEFAULT_BATCH_COUNT,
    SCHEDULE_ANCHOR_WIB,
    SCHEDULE_INTERVAL_DAYS,
)
from agents.llm_client import LLMClient
from agents.history_manager import HistoryManager
from agents.ideator import IdeatorAgent
from agents.scriptwriter import ScriptwriterAgent
from agents.script_qa import ScriptQAAgent
from agents.voiceover import VoiceoverAgent
from agents.telegram_sender import TelegramSenderAgent


WIB_TZ = timezone(timedelta(hours=7))


def is_scheduled_delivery_day(now_wib: datetime) -> tuple:
    """Cek apakah hari ini (WIB) jatuh pada jadwal 2 hari sekali mulai SCHEDULE_ANCHOR_WIB."""
    anchor = date.fromisoformat(SCHEDULE_ANCHOR_WIB)
    today = now_wib.date()
    days_diff = (today - anchor).days
    is_due = days_diff >= 0 and (days_diff % SCHEDULE_INTERVAL_DAYS == 0)
    return is_due, days_diff, today


def main():
    parser = argparse.ArgumentParser(description="AI Studio - 3 Scripts (2 Dual-Scope Standalone + 1 Series + QA) & Voiceover Studio")
    parser.add_argument("--count", type=int, default=DEFAULT_BATCH_COUNT, help="Total naskah per kiriman (default: 3 = 2 standalone beda arah + 1 series)")
    parser.add_argument("--topic", type=str, default="", help="Topik khusus opsional untuk standalone")
    parser.add_argument("--voice", type=str, default="auto", help="Preset voiceover (auto / male_energetic / ...)")
    parser.add_argument("--series-format", type=str, default="per_part", choices=["per_part", "full_arc"], help="Format naskah series: per_part (bersambung tiap kiriman) atau full_arc (panjang utuh sekaligus)")
    parser.add_argument("--no-series", action="store_true", help="Nonaktifkan slot series (semua standalone)")
    parser.add_argument("--scheduled", action="store_true", help="Tandai run dari jadwal cron otomatis")
    parser.add_argument("--no-ai", action="store_true", help="Lewati panggilan LLM (uji cepat pakai vault terkurasi)")
    args = parser.parse_args()

    now_wib = datetime.now(WIB_TZ)
    wib_label = now_wib.strftime("%d %b %Y, %H:%M WIB")

    print("=" * 68, flush=True)
    print(f"🎙️ AI SCRIPT, QA & VOICE STUDIO (3 NASKAH: 2 ARAH + SERIES) | {wib_label}", flush=True)
    print("=" * 68, flush=True)

    history_mgr = HistoryManager()
    history_data = history_mgr.load()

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

    llm_client = LLMClient()
    allow_ai = not args.no_ai
    ideator = IdeatorAgent(llm_client=llm_client)
    scriptwriter = ScriptwriterAgent(llm_client=llm_client)
    qa_agent = ScriptQAAgent(llm_client=llm_client)
    voice_agent = VoiceoverAgent()
    telegram = TelegramSenderAgent()

    total_count = max(1, min(10, args.count))
    include_series = (not args.no_series) and (total_count >= 2)
    standalone_count = total_count - 1 if include_series else total_count
    recent_fps = history_data.get("fingerprints", [])
    recent_vis_fps = history_data.get("visual_fingerprints", [])

    standalone_ideas = ideator.pick_standalone_ideas(
        count=standalone_count,
        sent_ids=history_data.get("sent_ids", []),
        custom_topic=args.topic,
        sent_titles=history_data.get("sent_titles", []),
        allow_ai=allow_ai,
        recent_fingerprints=recent_fps,
    )

    series_state = history_mgr.load_series_state() if include_series else None
    summary_items = [
        {
            "title": idea["title"],
            "niche": idea["niche"],
            "is_series": False,
            "story_format": idea.get("format", "pov_first"),
        }
        for idea in standalone_ideas
    ]
    if include_series and series_state:
        p_num = series_state.get("current_part", 1)
        p_tot = series_state.get("total_planned_parts", 5)
        s_tag = "Full Story" if args.series_format == "full_arc" else f"Part {p_num}/{p_tot}"
        summary_items.append({
            "title": f"{series_state['title']} ({s_tag})",
            "niche": series_state["niche"],
            "is_series": True,
        })

    telegram.send_batch_summary(summary_items, wib_label)

    produced_standalone = []
    produced_series = None
    sent_ok_count = 0

    # 1. Produksi Naskah Standalone (1..standalone_count)
    for idx, idea in enumerate(standalone_ideas, start=1):
        print(f"\n--- 📦 Memproduksi Standalone {idx}/{total_count}: {idea['title']} ---", flush=True)
        raw_script = scriptwriter.write_standalone_script(
            idea,
            sent_titles=history_data.get("sent_titles", []),
            allow_ai=allow_ai,
            recent_fingerprints=recent_fps,
            recent_visual_fingerprints=recent_vis_fps,
        )
        raw_script["recent_fingerprints"] = recent_fps
        raw_script["recent_visual_fingerprints"] = recent_vis_fps
        raw_script["check_character_registry"] = True
        raw_script["_history_manager"] = history_mgr
        qa_script = qa_agent.review_and_polish(raw_script, allow_ai=allow_ai)
        if not qa_script["qa_report"]["passed"] and raw_script.get("source") == "AI":
            print(
                f"   ⚠️ Naskah AI gagal lolos Hard Gate QA ({qa_script['qa_report']['score']}/100) setelah 2x rewrite; "
                "beralih ke naskah terkurasi yang terverifikasi...",
                flush=True,
            )
            fallback_raw = scriptwriter.write_standalone_script(
                idea,
                sent_titles=history_data.get("sent_titles", []),
                allow_ai=False,
                recent_fingerprints=recent_fps,
                recent_visual_fingerprints=recent_vis_fps,
            )
            fallback_raw["recent_fingerprints"] = recent_fps
            fallback_raw["recent_visual_fingerprints"] = recent_vis_fps
            fallback_raw["check_character_registry"] = True
            fallback_raw["_history_manager"] = history_mgr
            qa_script = qa_agent.review_and_polish(fallback_raw, allow_ai=False)

        qa_script.pop("_history_manager", None)
        voiced_script = voice_agent.generate_script_voiceover(
            qa_script,
            script_index=idx,
            voice_override=args.voice,
        )
        if telegram.send_script_package(voiced_script, idx=idx, total=total_count):
            sent_ok_count += 1
            produced_standalone.append(voiced_script)
            if voiced_script.get("character_sheet"):
                recent_vis_fps = list(recent_vis_fps) + [{
                    "title": voiced_script.get("title", ""),
                    "is_series": False,
                    "character_sheet": voiced_script["character_sheet"],
                    "visual_fingerprint": voiced_script.get("visual_fingerprint"),
                }]

    # 2. Produksi Slot Spesial: 1 Naskah SERIES (psikologi Open Loop + Cliffhanger / Full Arc)
    if include_series and series_state:
        s_idx = total_count
        print(f"\n--- 📺 Memproduksi SERIES {s_idx}/{total_count}: {series_state['title']} (Part {series_state.get('current_part', 1)}) ---", flush=True)
        raw_series = scriptwriter.write_series_script(
            series_state,
            series_format=args.series_format,
            allow_ai=allow_ai,
            recent_fingerprints=recent_fps,
            sent_titles=history_data.get("sent_titles", []),
            recent_visual_fingerprints=recent_vis_fps,
        )
        raw_series["recent_fingerprints"] = recent_fps
        raw_series["recent_visual_fingerprints"] = recent_vis_fps
        raw_series["check_character_registry"] = True
        raw_series["_history_manager"] = history_mgr
        locked_cast = history_mgr.get_series_voice_cast(series_state.get("series_id", ""))
        if locked_cast and isinstance(raw_series.get("voice_cast"), dict):
            for spk, prof in locked_cast.items():
                if spk in raw_series["voice_cast"]:
                    raw_series["voice_cast"][spk] = prof
        qa_series = qa_agent.review_and_polish(raw_series, allow_ai=allow_ai)
        if not qa_series["qa_report"]["passed"] and raw_series.get("source") == "AI":
            print(
                f"   ⚠️ Series AI gagal lolos Hard Gate QA ({qa_series['qa_report']['score']}/100) setelah 2x rewrite; "
                "beralih ke Series terkurasi yang terverifikasi...",
                flush=True,
            )
            fallback_series = scriptwriter.write_series_script(
                series_state,
                series_format=args.series_format,
                allow_ai=False,
                recent_fingerprints=recent_fps,
                sent_titles=history_data.get("sent_titles", []),
                recent_visual_fingerprints=recent_vis_fps,
            )
            fallback_series["recent_fingerprints"] = recent_fps
            fallback_series["recent_visual_fingerprints"] = recent_vis_fps
            fallback_series["check_character_registry"] = True
            fallback_series["_history_manager"] = history_mgr
            if locked_cast and isinstance(fallback_series.get("voice_cast"), dict):
                for spk, prof in locked_cast.items():
                    if spk in fallback_series["voice_cast"]:
                        fallback_series["voice_cast"][spk] = prof
            qa_series = qa_agent.review_and_polish(fallback_series, allow_ai=False)

        qa_series.pop("_history_manager", None)
        voiced_series = voice_agent.generate_script_voiceover(
            qa_series,
            script_index=s_idx,
            voice_override=args.voice,
        )
        if telegram.send_script_package(voiced_series, idx=s_idx, total=total_count):
            sent_ok_count += 1
            produced_series = voiced_series

    if sent_ok_count == 0:
        print("❌ Tidak ada paket naskah + voice yang berhasil dikirim.", flush=True)
        sys.exit(1)

    # Simpan histori standalone + series (fingerprints & karakter) & majukan episode series bila sukses terkirim
    all_produced = list(produced_standalone) + ([produced_series] if produced_series else [])
    history_mgr.record_batch(history_data, all_produced, now_wib.date().isoformat())
    if produced_series and series_state:
        history_mgr.advance_series_state(
            series_state,
            produced_series,
            sent_titles=history_data.get("sent_titles", []),
            llm_client=llm_client,
            allow_ai=allow_ai,
        )

    print(f"\n🎉 SELESAI! {sent_ok_count}/{total_count} naskah lolos QA & audio MP3 terkirim ke Telegram!", flush=True)


if __name__ == "__main__":
    main()
