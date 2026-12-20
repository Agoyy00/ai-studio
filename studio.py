import argparse
import os
import shutil
import sys
import time
from datetime import datetime, date, timezone, timedelta

from config import (
    BATCH_BUDGET_SEC,
    DEFAULT_BATCH_COUNT,
    INTER_SCRIPT_DELAY_SEC,
    SCHEDULE_ANCHOR_WIB,
    SCHEDULE_INTERVAL_DAYS,
    SCRIPT_BUDGET_SEC,
    SERIES_FORMAT_CHOICES,
)
from agents.llm_client import LLMClient
from agents.history_manager import HistoryManager, filter_active_fingerprints
from agents.ideator import IdeatorAgent
from agents.scriptwriter import ScriptwriterAgent, build_mini_arc_compilation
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
    parser.add_argument("--series-format", type=str, default="mini_arc_3", choices=list(SERIES_FORMAT_CHOICES), help="Format naskah series: mini_arc_3 (default: arc tuntas 3 part + kompilasi long-form), per_part (bersambung tiap kiriman), atau full_arc (panjang utuh sekaligus)")
    parser.add_argument("--no-series", action="store_true", help="Nonaktifkan slot series (semua standalone)")
    parser.add_argument("--scheduled", action="store_true", help="Tandai run dari jadwal cron otomatis")
    parser.add_argument("--no-ai", action="store_true", help="Lewati panggilan LLM (uji cepat pakai vault terkurasi)")
    parser.add_argument("--force-rerun", action="store_true", help="Lewati cek duplikat hari ini (FORCE_RERUN)")
    args = parser.parse_args()

    force_rerun = args.force_rerun or os.getenv("FORCE_RERUN", "").strip().lower() in ("1", "true", "yes", "on")

    now_wib = datetime.now(WIB_TZ)
    wib_label = now_wib.strftime("%d %b %Y, %H:%M WIB")

    print("=" * 68, flush=True)
    print(f"🎙️ AI SCRIPT, QA & VOICE STUDIO (3 NASKAH: 2 ARAH + SERIES) | {wib_label}", flush=True)
    print("=" * 68, flush=True)

    history_mgr = HistoryManager()
    history_data = history_mgr.load()

    if args.scheduled or not force_rerun:
        is_due, days_diff, today_wib = is_scheduled_delivery_day(now_wib)
        if args.scheduled and not is_due:
            print(
                f"⏭️ Hari ini ({today_wib}) belum jadwal kirim (h+{days_diff} dari anchor {SCHEDULE_ANCHOR_WIB}, interval {SCHEDULE_INTERVAL_DAYS} hari).",
                flush=True,
            )
            return
        if history_data.get("last_sent_wib") == today_wib.isoformat():
            if force_rerun:
                print(f"🔓 FORCE_RERUN aktif: lewati cek duplikat hari ini ({today_wib}).", flush=True)
            else:
                print(f"⏭️ Jadwal hari ini ({today_wib}) sudah terkirim sebelumnya. Skip duplikat.", flush=True)
                return
        if args.scheduled:
            print(f"⏰ Jadwal pengiriman 2-harian aktif hari ini ({today_wib}, h+{days_diff})!", flush=True)

    llm_client = LLMClient()
    allow_ai = not args.no_ai
    batch_start_ts = time.time()
    batch_deadline_ts = batch_start_ts + BATCH_BUDGET_SEC
    if allow_ai:
        llm_client.probe_model_pool_health()

    ideator = IdeatorAgent(llm_client=llm_client)
    scriptwriter = ScriptwriterAgent(llm_client=llm_client)
    qa_agent = ScriptQAAgent(llm_client=llm_client)
    voice_agent = VoiceoverAgent()
    telegram = TelegramSenderAgent()

    total_count = max(1, min(10, args.count))
    include_series = (not args.no_series) and (total_count >= 2)
    standalone_count = total_count - 1 if include_series else total_count
    is_mini_arc = include_series and (args.series_format == "mini_arc_3")
    total_delivery = standalone_count + (3 if is_mini_arc else (1 if include_series else 0))
    recent_fps = filter_active_fingerprints(history_data.get("fingerprints", []))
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
        if args.series_format == "mini_arc_3":
            s_tag = "Mini-Arc 3 Part + Kompilasi"
        elif args.series_format == "full_arc":
            s_tag = "Full Story"
        else:
            s_tag = f"Part {p_num}/{p_tot}"
        summary_items.append({
            "title": f"{series_state['title']} ({s_tag})",
            "niche": series_state["niche"],
            "is_series": True,
            "series_format": args.series_format,
        })

    telegram.send_batch_summary(summary_items, wib_label)

    produced_standalone = []
    produced_series = None
    produced_mini_arc_parts = []
    compilation_final = None
    sent_ok_count = 0
    stopped_by_budget = False
    batch_obs_rows = []
    run_date_str = now_wib.date().isoformat()

    def _record_obs(slot_lbl: str, script_pkg: dict, start_ts: float):
        end_ts = time.time()
        elapsed_s = round(end_ts - start_ts, 1)
        qa_r = script_pkg.get("qa_report") or {}
        l_meta = script_pkg.get("llm_meta") or {}
        w_mod = l_meta.get("winner_model")
        mod_str = f"{w_mod[0]}/{w_mod[1]}" if isinstance(w_mod, (tuple, list)) and len(w_mod) == 2 else str(w_mod or script_pkg.get("source", "-"))
        regen_n = int(l_meta.get("regen_count", 0) or 0)
        sc_score = qa_r.get("score", "-")
        vo_dur = script_pkg.get("total_duration", qa_r.get("est_duration_sec", 0))
        row = (
            f"[{slot_lbl}] '{script_pkg.get('title', '-')[:42]}' | src={script_pkg.get('source', '-')} | "
            f"model={mod_str} | regen={regen_n} | QA={sc_score}/100 | VO={vo_dur}s | waktu={elapsed_s}s"
        )
        batch_obs_rows.append(row)
        print(f"   📈 [Observabilitas] {row}", flush=True)

    # 1. Produksi Naskah Standalone DULU (checkpoint langsung kirim + catat history per naskah)
    for idx, idea in enumerate(standalone_ideas, start=1):
        if time.time() >= batch_deadline_ts:
            stopped_by_budget = True
            print(f"⏱️ Budget batch ({BATCH_BUDGET_SEC}s) tercapai sebelum Standalone {idx}; hentikan batch dengan aman.", flush=True)
            break
        slot_start_ts = time.time()
        script_deadline = min(batch_deadline_ts, slot_start_ts + SCRIPT_BUDGET_SEC)
        exp_ctx = history_mgr.next_experiment_context(history_data, offset=idx - 1, is_series=False)
        print(f"\n--- 📦 Memproduksi Standalone {idx}/{total_delivery} [Varian {exp_ctx['duration_variant']}] mulai={datetime.now(WIB_TZ).strftime('%H:%M:%S')} ---", flush=True)
        raw_script = scriptwriter.write_standalone_script(
            idea,
            sent_titles=history_data.get("sent_titles", []),
            allow_ai=allow_ai,
            recent_fingerprints=recent_fps,
            recent_visual_fingerprints=recent_vis_fps,
            experiment_ctx=exp_ctx,
            deadline_ts=script_deadline,
        )
        raw_script["recent_fingerprints"] = recent_fps
        raw_script["recent_visual_fingerprints"] = recent_vis_fps
        raw_script["check_character_registry"] = True
        raw_script["_history_manager"] = history_mgr
        qa_script = qa_agent.review_and_polish(raw_script, allow_ai=allow_ai, deadline_ts=script_deadline)
        if not qa_script["qa_report"]["passed"] and qa_script["qa_report"]["score"] < 60 and raw_script.get("source") == "AI":
            print(
                f"   ⚠️ Naskah AI gagal lolos Hard Gate QA ({qa_script['qa_report']['score']}/100) — "
                "beralih ke naskah terkurasi yang terverifikasi...",
                flush=True,
            )
            fallback_raw = scriptwriter.write_standalone_script(
                idea,
                sent_titles=history_data.get("sent_titles", []),
                allow_ai=False,
                recent_fingerprints=recent_fps,
                recent_visual_fingerprints=recent_vis_fps,
                experiment_ctx=exp_ctx,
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
        _record_obs(f"Standalone {idx}/{total_delivery}", voiced_script, slot_start_ts)
        if telegram.send_script_package(voiced_script, idx=idx, total=total_delivery):
            sent_ok_count += 1
            produced_standalone.append(voiced_script)
            history_mgr.record_batch(history_data, [voiced_script], run_date_str)
            if voiced_script.get("character_sheet"):
                recent_vis_fps = list(recent_vis_fps) + [{
                    "title": voiced_script.get("title", ""),
                    "is_series": False,
                    "character_sheet": voiced_script["character_sheet"],
                    "visual_fingerprint": voiced_script.get("visual_fingerprint"),
                }]
        if allow_ai and INTER_SCRIPT_DELAY_SEC > 0 and (idx < standalone_count or include_series):
            if (batch_deadline_ts - time.time()) > INTER_SCRIPT_DELAY_SEC:
                print(f"   ⏳ Jeda pacing API {INTER_SCRIPT_DELAY_SEC}s antar naskah (anti 429)...", flush=True)
                time.sleep(INTER_SCRIPT_DELAY_SEC)

    # 2. Produksi Slot Spesial TERAKHIR (Mini-Arc 3 Part checkpoint kirim PER PART, atau Series)
    if (not stopped_by_budget) and include_series and series_state and is_mini_arc:
        ser_exp_ctx = history_mgr.next_experiment_context(history_data, offset=standalone_count, is_series=True)
        locked_cast = history_mgr.get_series_voice_cast(series_state.get("series_id", ""))
        print(f"\n--- 🎬 Memproduksi MINI-ARC 3 PART (Checkpoint Per Part): {series_state['title']} ---", flush=True)
        sim_state = dict(series_state)
        sim_state["total_planned_parts"] = 3
        running_fps = list(recent_fps)
        running_vis_fps = list(recent_vis_fps)

        for p_offset in (1, 2, 3):
            if time.time() >= batch_deadline_ts:
                stopped_by_budget = True
                print(f"⏱️ Budget batch ({BATCH_BUDGET_SEC}s) tercapai sebelum Mini-Arc Part {p_offset}; part selesai sudah terkirim.", flush=True)
                break
            part_start_ts = time.time()
            part_deadline = min(batch_deadline_ts, part_start_ts + SCRIPT_BUDGET_SEC)
            pkg_idx = standalone_count + p_offset
            sim_state["current_part"] = p_offset
            p_ctx = dict(ser_exp_ctx)
            p_ctx["promise_index"] = int(ser_exp_ctx.get("promise_index", 0) or 0) + (p_offset - 1)

            raw_part = scriptwriter.write_series_script(
                sim_state,
                series_format="mini_arc_3",
                allow_ai=allow_ai,
                recent_fingerprints=running_fps,
                sent_titles=history_data.get("sent_titles", []),
                recent_visual_fingerprints=running_vis_fps,
                experiment_ctx=p_ctx,
                deadline_ts=part_deadline,
            )
            raw_part["recent_fingerprints"] = running_fps
            raw_part["recent_visual_fingerprints"] = running_vis_fps
            raw_part["check_character_registry"] = True
            raw_part["_history_manager"] = history_mgr
            if locked_cast and isinstance(raw_part.get("voice_cast"), dict):
                for spk, prof in locked_cast.items():
                    if spk in raw_part["voice_cast"]:
                        raw_part["voice_cast"][spk] = prof
            qa_part = qa_agent.review_and_polish(raw_part, allow_ai=allow_ai, deadline_ts=part_deadline)
            if not qa_part["qa_report"]["passed"] and qa_part["qa_report"]["score"] < 60 and raw_part.get("source") == "AI":
                print(
                    f"   ⚠️ Mini-Arc Part {p_offset}/3 gagal lolos QA ({qa_part['qa_report']['score']}/100); beralih ke fallback terverifikasi...",
                    flush=True,
                )
                fb_part = scriptwriter.write_series_script(
                    sim_state,
                    series_format="mini_arc_3",
                    allow_ai=False,
                    recent_fingerprints=running_fps,
                    sent_titles=history_data.get("sent_titles", []),
                    recent_visual_fingerprints=running_vis_fps,
                    experiment_ctx=p_ctx,
                )
                fb_part["recent_fingerprints"] = running_fps
                fb_part["recent_visual_fingerprints"] = running_vis_fps
                fb_part["check_character_registry"] = True
                fb_part["_history_manager"] = history_mgr
                qa_part = qa_agent.review_and_polish(fb_part, allow_ai=False)

            qa_part.pop("_history_manager", None)
            voiced_part = voice_agent.generate_script_voiceover(
                qa_part,
                script_index=pkg_idx,
                voice_override=args.voice,
            )
            _record_obs(f"Mini-Arc P{p_offset}/3", voiced_part, part_start_ts)
            if telegram.send_script_package(voiced_part, idx=pkg_idx, total=total_delivery):
                sent_ok_count += 1
                produced_mini_arc_parts.append(voiced_part)
                history_mgr.record_batch(history_data, [voiced_part], run_date_str)

            # Update state kontinuitas ke Part berikutnya
            part_sum = voiced_part.get("part_summary") or voiced_part.get("premise", "")
            prev_sum = sim_state.get("story_summary", "").strip()
            entry = f"[Part {p_offset} - {voiced_part.get('episode_title', '')}]: {part_sum}"
            sim_state["story_summary"] = f"{prev_sum}\n{entry}".strip() if prev_sum else entry
            sim_state["last_cliffhanger"] = voiced_part.get("cliffhanger", "")
            if voiced_part.get("open_loop"):
                loops = list(sim_state.get("open_loops", []))
                if voiced_part["open_loop"] not in loops:
                    loops.append(voiced_part["open_loop"])
                sim_state["open_loops"] = loops[-5:]
            if allow_ai and INTER_SCRIPT_DELAY_SEC > 0 and p_offset < 3 and (batch_deadline_ts - time.time()) > INTER_SCRIPT_DELAY_SEC:
                time.sleep(INTER_SCRIPT_DELAY_SEC)

        if produced_mini_arc_parts:
            compilation_final = build_mini_arc_compilation(produced_mini_arc_parts, series_state)
            if len(produced_mini_arc_parts) >= 3:
                telegram.send_mini_arc_compilation_package(compilation_final, idx=total_delivery, total=total_delivery)
            produced_series = produced_mini_arc_parts[-1]

    elif (not stopped_by_budget) and include_series and series_state:
        if time.time() >= batch_deadline_ts:
            stopped_by_budget = True
        else:
            s_idx = total_delivery
            ser_start_ts = time.time()
            ser_deadline = min(batch_deadline_ts, ser_start_ts + SCRIPT_BUDGET_SEC)
            ser_exp_ctx = history_mgr.next_experiment_context(history_data, offset=standalone_count, is_series=True)
            print(f"\n--- 📺 Memproduksi SERIES {s_idx}/{total_delivery}: {series_state['title']} (Part {series_state.get('current_part', 1)}) ---", flush=True)
            raw_series = scriptwriter.write_series_script(
                series_state,
                series_format=args.series_format,
                allow_ai=allow_ai,
                recent_fingerprints=recent_fps,
                sent_titles=history_data.get("sent_titles", []),
                recent_visual_fingerprints=recent_vis_fps,
                experiment_ctx=ser_exp_ctx,
                deadline_ts=ser_deadline,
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
            qa_series = qa_agent.review_and_polish(raw_series, allow_ai=allow_ai, deadline_ts=ser_deadline)
            if not qa_series["qa_report"]["passed"] and qa_series["qa_report"]["score"] < 60 and raw_series.get("source") == "AI":
                print(
                    f"   ⚠️ Series AI gagal lolos Hard Gate QA ({qa_series['qa_report']['score']}/100) — "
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
                    experiment_ctx=ser_exp_ctx,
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
            _record_obs(f"Series {s_idx}/{total_delivery}", voiced_series, ser_start_ts)
            if telegram.send_script_package(voiced_series, idx=s_idx, total=total_delivery):
                sent_ok_count += 1
                produced_series = voiced_series
                history_mgr.record_batch(history_data, [voiced_series], run_date_str)

    if stopped_by_budget:
        budget_msg = f"⏱️ Batch berhenti karena budget waktu ({BATCH_BUDGET_SEC // 60} menit), {sent_ok_count} dari {total_delivery} naskah terkirim."
        print(budget_msg, flush=True)
        try:
            telegram.send_html(budget_msg)
        except Exception:
            pass

    if sent_ok_count == 0:
        print("❌ Tidak ada paket naskah + voice yang berhasil dikirim.", flush=True)
        sys.exit(1)

    # Kumpulkan output + simpan final seri bila perlu (standalone & mini-arc sudah checkpoint per naskah)
    series_entries = produced_mini_arc_parts if produced_mini_arc_parts else ([produced_series] if produced_series else [])
    all_produced = list(produced_standalone) + series_entries

    dated_dir = os.path.join("output", run_date_str)
    os.makedirs(dated_dir, exist_ok=True)
    for sc_item in all_produced:
        for k_path in ("markdown_path", "audio_path"):
            src_p = sc_item.get(k_path)
            if src_p and os.path.exists(src_p):
                shutil.copy2(src_p, os.path.join(dated_dir, os.path.basename(src_p)))
    if isinstance(compilation_final, dict):
        comp_md = compilation_final.get("markdown_path")
        if comp_md and os.path.exists(comp_md):
            shutil.copy2(comp_md, os.path.join(dated_dir, os.path.basename(comp_md)))

    if produced_series and series_state and (not is_mini_arc or len(produced_mini_arc_parts) >= 3):
        history_mgr.advance_series_state(
            series_state,
            produced_series,
            sent_titles=history_data.get("sent_titles", []),
            llm_client=llm_client,
            allow_ai=allow_ai,
        )

    print("\n" + "=" * 68, flush=True)
    print(f"📊 RINGKASAN BATCH ({sent_ok_count}/{total_delivery} terkirim | total={round(time.time() - batch_start_ts, 1)}s):", flush=True)
    for r_line in batch_obs_rows:
        print(f"  - {r_line}", flush=True)
    print("=" * 68, flush=True)

    print(f"\n🎉 SELESAI! {sent_ok_count}/{total_delivery} naskah lolos QA & audio MP3 terkirim ke Telegram!", flush=True)


if __name__ == "__main__":
    main()
