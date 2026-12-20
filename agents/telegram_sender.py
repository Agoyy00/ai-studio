import html
import os
import re
import time
import requests
from config import (
    CINEMATOGRAPHY_STANDARDS,
    EXPRESSION_DICTIONARY,
    MOOD_PRESETS,
    SCRIPTS_DIR,
    STANDALONE_FORMAT_META,
    STANDALONE_FORMAT_POV,
    TELEGRAM_MAX_INLINE_CHARS,
)


class TelegramSenderAgent:
    """Karyawan AI: Pengirim Paket 3 Naskah (2 Standalone Dual-Arah + 1 Series), File .MD Lengkap & Voiceover MP3 ke Telegram"""

    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.role = "Telegram Dispatcher"
        self.bot_token = str(bot_token if bot_token is not None else os.getenv("TELEGRAM_BOT_TOKEN", "")).strip()
        self.chat_id = str(chat_id if chat_id is not None else os.getenv("TELEGRAM_CHAT_ID", "")).strip()

    def _require_credentials(self) -> None:
        if not self.bot_token or not self.chat_id:
            raise EnvironmentError("TELEGRAM_BOT_TOKEN atau TELEGRAM_CHAT_ID belum diset!")

    def send_html(self, html_text: str) -> bool:
        self._require_credentials()

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        chunks = self._split_text(html_text, limit=3800)
        all_ok = True

        for chunk in chunks:
            payload = {
                "chat_id": self.chat_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
            try:
                res = requests.post(url, json=payload, timeout=20).json()
                if not res.get("ok"):
                    plain = re_strip_tags(chunk)
                    res2 = requests.post(url, json={"chat_id": self.chat_id, "text": plain}, timeout=20).json()
                    if not res2.get("ok"):
                        print(f"⚠️ Gagal kirim pesan Telegram: {res2}", flush=True)
                        all_ok = False
            except (requests.RequestException, ValueError) as e:
                print(f"⚠️ Error kirim pesan Telegram: {e}", flush=True)
                all_ok = False
            time.sleep(0.4)

        return all_ok

    def _split_text(self, text: str, limit: int = 3800) -> list:
        if len(text) <= limit:
            return [text]
        chunks = []
        current = []
        curr_len = 0
        for line in text.split("\n"):
            if curr_len + len(line) + 1 > limit and current:
                chunks.append("\n".join(current))
                current = [line]
                curr_len = len(line) + 1
            else:
                current.append(line)
                curr_len += len(line) + 1
        if current:
            chunks.append("\n".join(current))
        return chunks

    def _fmt_mmss(self, sec: float) -> str:
        total = max(0, int(round(sec)))
        return f"{total // 60:02d}:{total % 60:02d}"

    def _slugify(self, text: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", str(text).lower()).strip("_")
        return slug[:40] or "naskah"

    def _get_badge(self, script_data: dict) -> str:
        if script_data.get("is_series"):
            fmt_s = script_data.get("series_format", "per_part")
            if fmt_s == "full_arc":
                return "📺 SERIAL FULL STORY"
            if fmt_s == "mini_arc_3":
                return "🎬 MINI-ARC 3 PART"
            return "📺 SERIAL BER-PART"
        fmt = script_data.get("story_format", STANDALONE_FORMAT_POV)
        return STANDALONE_FORMAT_META.get(fmt, {}).get("badge", "🎬 STANDALONE")

    def build_markdown_document(self, script_data: dict, idx: int, total: int) -> str:
        """Menghasilkan Director-Level Blueprint 5 Lapisan (.md lengkap) beserta VO Subtitle bersih & Prompt 4-Elemen."""
        title = script_data.get("title", f"Naskah {idx}")
        badge = self._get_badge(script_data)
        niche = script_data.get("niche", "Storytelling")
        premise = script_data.get("premise", "")
        hook_3s = script_data.get("hook_3s", "")
        visual_concept = script_data.get("visual_concept", "")
        char_sheet = script_data.get("character_sheet", "")
        voice_label = script_data.get("voice_label", "AI Voice")
        total_dur = script_data.get("total_duration", 0)
        scenes = script_data.get("scenes", [])
        qa = script_data.get("qa_report") or {}
        raw_qa_score = qa.get("score")
        qa_score_label = f"{raw_qa_score}/100" if raw_qa_score is not None else "belum dinilai"
        bd = qa.get("breakdown") or {}
        word_count = qa.get("word_count", sum(len(sc.get("voiceover", "").split()) for sc in scenes))
        full_vo = " ".join(sc.get("voiceover", "").strip() for sc in scenes)
        is_series = bool(script_data.get("is_series"))
        is_fallback = script_data.get("source") == "Fallback"
        needs_polish = bool(qa.get("needs_polish")) or ((not is_fallback) and raw_qa_score is not None and 60 <= int(raw_qa_score) < 75)
        sc_score = (qa.get("storycraft") or {}).get("score")
        vo_failed = (script_data.get("vo_status") == "failed_after_retry") or not (
            script_data.get("audio_path") and os.path.exists(str(script_data.get("audio_path")))
        )

        mood_key = script_data.get("mood_preset") or "misteri_malam"
        mood_meta = MOOD_PRESETS.get(mood_key, MOOD_PRESETS["misteri_malam"])
        sub_safe = script_data.get("subtitle_safe_zone", CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"])
        pacing_std = script_data.get("pacing_standard", CINEMATOGRAPHY_STANDARDS["transition_pacing"])

        md_lines = []
        if is_fallback:
            md_lines.extend([
                "> ⚠️ **NASKAH FALLBACK (template darurat — AI gagal, perlu regenerasi)**",
                "",
            ])
        elif needs_polish:
            md_lines.extend([
                f"> 📝 **PERLU POLISH (Kandidat AI Skor {qa_score_label}" + (f" | Storycraft {sc_score}/100" if sc_score is not None else "") + ")**",
                "",
            ])
        if vo_failed:
            md_lines.extend([
                "> 🚨 **[PERINGATAN VO GAGAL] Edge-TTS gagal setelah antre ulang 1x — dikirim tanpa file audio.**",
                "",
            ])

        if is_series:
            if script_data.get("series_format") == "mini_arc_3":
                p_num = int(script_data.get("part_number", 1) or 1)
                md_lines.extend([
                    f"# {badge} — {title}",
                    f"> Paket kiriman #{idx} dari {total} — Mini-Arc Part {p_num}/3 (tayang 3 hari berurutan jam 22.00 WIB).",
                ])
            else:
                md_lines.extend([
                    f"# {badge} — {title}",
                    f"> Paket kiriman #{idx} dari {total} hari ini — bukan Part {idx}.",
                ])
        else:
            md_lines.extend([
                f"# {badge} — Naskah {idx}/{total}",
                f"## {title}",
            ])

        exp_meta = script_data.get("experiment_metadata") if isinstance(script_data.get("experiment_metadata"), dict) else {}
        eng_pkt = script_data.get("engagement_packet") if isinstance(script_data.get("engagement_packet"), dict) else {}

        md_lines.extend([
            "",
            f"- **Genre:** {niche}",
            f"- **Suara:** {voice_label}",
            f"- **Durasi Audio:** `{self._fmt_mmss(total_dur)}` ({int(round(total_dur))} detik / {word_count} kata / {len(scenes)} adegan)",
            (
                f"- **Skor Script QA:** **{qa_score_label}** "
                f"(Bahasa `{bd.get('language_pts', '-')}/30`, Alur `{bd.get('story_pts', '-')}/30`, "
                f"Visual `{bd.get('visual_pts', '-')}/25`, Director Acting `{bd.get('director_pts', '-')}/15`)"
            ),
        ])

        qa_issues = (qa or {}).get("issues") or []
        if qa_issues:
            md_lines.extend([
                "",
                "### Catatan Audit QA",
            ])
            for _qa_issue in qa_issues[:5]:
                md_lines.append(f"- {_qa_issue}")

        if exp_meta:
            md_lines.extend([
                "",
                "### Metadata Eksperimen (Analytics Tracking §10C/10D)",
                "```yaml",
                f"durasi_target_detik: {exp_meta.get('durasi_target_detik', 85)}",
                f"varian_durasi: {exp_meta.get('varian_durasi', 'A')}",
                f"jumlah_kata_vo: {exp_meta.get('jumlah_kata_vo', word_count)}",
                f"hook_kategori: {exp_meta.get('hook_kategori', 'misteri-identitas')}",
                f"rehook_detik: {exp_meta.get('rehook_detik', [5, 12, 20, 35, 50])}",
                f"ending_type: {exp_meta.get('ending_type', 'pertanyaan-biner + janji-besok')}",
                f"motif_berulang: {exp_meta.get('motif_berulang', 'amplop segel merah')}",
                f"tokoh_berulang: {exp_meta.get('tokoh_berulang', 'tidak')}",
            ])
            if exp_meta.get("arc_id"):
                md_lines.append(f"arc_id: {exp_meta['arc_id']}")
                md_lines.append(f"part: {exp_meta.get('part', 1)}")
            md_lines.append("```")

        md_lines.extend([
            "",
            "### Hook 3 Detik Pertama",
            f"> {hook_3s}",
            "",
            "### Konsep Visual, Mood 60-30-10 & Character Sheet",
            f"- **Preset Mood:** `{mood_meta['label']}` (`{mood_meta['key']}`)",
            f"- **Aturan Warna 60-30-10:** {mood_meta['bg_60']} {mood_meta['char_30']} {mood_meta['accent_10']}",
            f"- **Standar Pencahayaan (HP 50%):** Ambient `{mood_meta['ambient_range']}` | Key Light `{CINEMATOGRAPHY_STANDARDS['key_light']}` | Rim Light `{CINEMATOGRAPHY_STANDARDS['rim_light']}` | Bloom `{CINEMATOGRAPHY_STANDARDS['bloom']}`",
            f"- **Material & Kedalaman:** {CINEMATOGRAPHY_STANDARDS['roughness']} | Depth Fog `{CINEMATOGRAPHY_STANDARDS['depth_fog']}`",
            f"- **Zona Aman Subtitle & Pacing:** Subtitle `{sub_safe}` | Transisi `{pacing_std}`",
            f"- **Konsep Visual:** {visual_concept}",
            f"- **Premis:** {premise}",
        ])

        char_prof = script_data.get("character_profile") if isinstance(script_data.get("character_profile"), dict) else {}
        vis_fp = script_data.get("visual_fingerprint") if isinstance(script_data.get("visual_fingerprint"), dict) else {}
        vcast_for_cs = script_data.get("voice_cast") if isinstance(script_data.get("voice_cast"), dict) else {}
        md_lines.extend([
            "",
            "### Character Sheet (Blok Deskripsi Terkunci & Casting Suara)",
            f"- **Blok Prompt Terkunci (salin persis tiap adegan):** `{char_sheet}`",
        ])
        if char_prof.get("character_sheet_id"):
            md_lines.append(f"- **Ringkasan Visual (ID):** {char_prof['character_sheet_id']}")
        if char_prof.get("outfit_variant"):
            md_lines.append(f"- **Varian Outfit Opsional (adegan khusus):** {char_prof['outfit_variant']}")
        if char_prof.get("personality"):
            md_lines.append(f"- **Kepribadian & Pembawaan:** {char_prof['personality']}")
        if vis_fp:
            md_lines.append(
                "- **Sidik Jari Visual (7 Sumbu):** "
                f"nama=`{vis_fp.get('name', '-')}`, umur=`{vis_fp.get('age_group', '-')}`, "
                f"rambut=`{vis_fp.get('hair', '-')}`, outfit=`{vis_fp.get('outfit', '-')}`, "
                f"aksesoris=`{vis_fp.get('accessory', '-')}`, fisik=`{vis_fp.get('physique', '-')}`"
            )
        if vcast_for_cs:
            cast_summary = ", ".join(
                f"{k} (`{v.get('preset', v) if isinstance(v, dict) else v}`)"
                for k, v in vcast_for_cs.items()
            )
            md_lines.append(f"- **Casting Suara Terkunci:** {cast_summary}")

        if script_data.get("is_series"):
            psych = script_data.get("psychology_note", "")
            cliff = script_data.get("cliffhanger", "")
            md_lines.extend([
                f"- **Psikologi Penonton:** {psych}",
                f"- **Cliffhanger Penutup:** *{cliff}*",
            ])

        blueprint = script_data.get("story_blueprint") or {}
        if blueprint:
            md_lines.extend([
                "",
                "### Peta Cerita, Objektif & Alur Plot (Story Roadmap)",
                f"- **🎯 Objektif Utama:** {blueprint.get('main_objective', premise)}",
                f"- **🔎 Misteri / Konflik Inti:** {blueprint.get('central_mystery', hook_3s)}",
            ])
            prof = blueprint.get("protagonist_profile") or {}
            if prof:
                md_lines.append(
                    f"- **👤 Profil Tokoh (Mau / Takut / Taruhan):** "
                    f"Mau: {prof.get('want', '-')} | Takut: {prof.get('fear', '-')} | Taruhan: {prof.get('stakes', '-')}"
                )
            sec = blueprint.get("ending_secret") or {}
            if sec.get("secret"):
                clues_joined = "; ".join(sec.get("planted_clues") or [])
                md_lines.append(f"- **🗝️ Rahasia Akhir:** {sec.get('secret')} (Petunjuk: {clues_joined})")
            anomaly_txt = blueprint.get("lingering_anomaly") or script_data.get("lingering_anomaly")
            if anomaly_txt:
                md_lines.append(f"- **👁️ Kejanggalan Pembekas Kesan:** {anomaly_txt}")
            for step in blueprint.get("plot_progression", []):
                md_lines.append(f"- {step}")

        pacing_map = script_data.get("pacing_map") or []
        highlight_map = script_data.get("highlight_map") or {}
        if pacing_map or highlight_map:
            md_lines.extend([
                "",
                "### Peta Tempo, Highlight & Kurva Emosi",
            ])
            sh = highlight_map.get("story_highlight") if isinstance(highlight_map, dict) else None
            if isinstance(sh, dict) and sh.get("scene"):
                md_lines.append(
                    f"- **🔥 Story Highlight (Klimaks):** Adegan {sh.get('scene')} — {sh.get('reason', '-')}"
                )
            elif isinstance(sh, str) and sh.strip():
                md_lines.append(f"- **🔥 Story Highlight (Klimaks):** {sh.strip()}")
            if isinstance(highlight_map, dict) and highlight_map.get("emotion_curve"):
                md_lines.append(f"- **📈 Kurva Emosi:** {highlight_map['emotion_curve']}")
            for sp in (highlight_map.get("spotlights") or []) if isinstance(highlight_map, dict) else []:
                if isinstance(sp, dict):
                    md_lines.append(
                        f"- **✨ Spotlight (Adegan {sp.get('scene', '?')}):** {sp.get('hook_or_clue', '-')} *(Payoff: {sp.get('payoff', '-')})*"
                    )
                elif isinstance(sp, str) and sp.strip():
                    md_lines.append(f"- **✨ Spotlight:** {sp.strip()}")
            if isinstance(pacing_map, list) and pacing_map:
                md_lines.extend([
                    "",
                    "| Adegan | Tempo | Emosi | Durasi (s) | Fokus Adegan |",
                    "| :---: | :--- | :--- | :---: | :--- |",
                ])
                for pm in pacing_map:
                    if isinstance(pm, dict):
                        pm_sid = pm.get("scene_id") or pm.get("scene") or "-"
                        pm_focus = pm.get("focus") or pm.get("role") or "-"
                        md_lines.append(
                            f"| {pm_sid} | `{pm.get('tempo', '-')}` | {pm.get('emotion', '-')} | {pm.get('est_sec', '-')} | {pm_focus} |"
                        )

        voice_cast = script_data.get("voice_cast") or {}
        vo_segments = script_data.get("vo_segments") or []
        if voice_cast or vo_segments:
            md_lines.extend([
                "",
                "### Peta Suara (Casting & Segmen Pembicara)",
            ])
            if isinstance(voice_cast, dict):
                for spk_name, spec in voice_cast.items():
                    if isinstance(spec, dict):
                        md_lines.append(
                            f"- **{spk_name}:** preset `{spec.get('preset', '-')}` "
                            f"(rate `{spec.get('rate_offset', '0%')}`, pitch `{spec.get('pitch_offset', '0Hz')}`)"
                        )
                    else:
                        md_lines.append(f"- **{spk_name}:** `{spec}`")
            if isinstance(vo_segments, list) and vo_segments:
                md_lines.extend([
                    "",
                    "### Peta Ekspresi VO (Emosi, Intonasi & Penekanan)",
                    "| Adegan | Pembicara | Emosi | Intensity | Intonasi | Kata Ditekan | Jeda & Prosodi | Segmen Teks |",
                    "| :---: | :--- | :--- | :---: | :--- | :--- | :--- | :--- |",
                ])
                for seg in vo_segments:
                    if isinstance(seg, dict):
                        seg_txt = str(seg.get("text", "")).replace("|", "/")
                        seg_sid = seg.get("scene_id") or seg.get("scene") or "-"
                        seg_emo = seg.get("emotion", "-")
                        seg_int = seg.get("intensity", "-")
                        seg_inton = seg.get("intonation", "-")
                        emp_list = seg.get("emphasis") or []
                        emp_str = ", ".join(str(x) for x in emp_list) if isinstance(emp_list, list) else str(emp_list)
                        pb_ms = seg.get("pause_before_ms", 0)
                        pa_ms = seg.get("pause_after_ms", 0)
                        pros_str = f"`{seg.get('rate', '+0%')}` / `{seg.get('pitch', '+0Hz')}` (jeda `{pb_ms}->{pa_ms}ms`)"
                        md_lines.append(
                            f"| {seg_sid} | `{seg.get('speaker', 'narator')}` | `{seg_emo}` | `{seg_int}` | {seg_inton} | {emp_str or '-'} | {pros_str} | {seg_txt} |"
                        )

        sync_full_lines = []
        for sc in scenes:
            sid_s = sc.get("scene_id", 1)
            v_sync = sc.get("vo_sync_cues") or ""
            if v_sync:
                sync_full_lines.append(f"Adegan {sid_s}: {v_sync}")

        md_lines.extend([
            "",
            "### Full Voiceover Bersih (Siap Paste Edge-TTS / Subtitle)",
            "```text",
            full_vo,
            "```",
        ])
        if sync_full_lines:
            md_lines.extend([
                "",
                "### Full Voiceover Bertanda Jeda & Timing Sync (Panduan Video / Animator)",
                "```text",
                "\n".join(sync_full_lines),
                "```",
            ])
        md_lines.extend([
            "",
            "### Kamus Ekspresi Mikro 3D (Referensi Cepat Animator)",
            "| Cue | Mata & Alis | Mulut | Postur Kepala, Bahu (3/4) & Tangan |",
            "| :--- | :--- | :--- | :--- |",
        ])
        for expr_item in EXPRESSION_DICTIONARY.values():
            md_lines.append(
                f"| `{expr_item['tag']}` | {expr_item['eyes_brows']} | {expr_item['mouth']} | {expr_item['head_hands']} |"
            )

        if eng_pkt:
            desc_l = eng_pkt.get("description_lines") or []
            md_lines.extend([
                "",
                "### Paket Engagement & Upload (Siap Paste YouTube Studio)",
                f"- **📌 Komentar Pin:** {eng_pkt.get('pinned_comment', '-')}",
                f"- **💬 Draft Balasan Komentar Pertama:** {eng_pkt.get('first_reply_draft', '-')}",
                f"- **📝 Deskripsi Baris 1:** {desc_l[0] if len(desc_l) > 0 else '-'}",
                f"- **🕘 Deskripsi Baris 2:** {desc_l[1] if len(desc_l) > 1 else '-'}",
                f"- **📺 Teks Layar Ending (TV & Mobile):** `{eng_pkt.get('ending_screen_text', '-')}`",
                f"- **🪝 Pertanyaan Tengah Cerita (~25–35s):** {eng_pkt.get('mid_story_question', '-')}",
                f"- **🔁 Momen Shareable Utama:** {eng_pkt.get('shareable_moment', '-')}",
            ])

        md_lines.extend([
            "",
            "---",
            "",
            "### Blueprint Adegan 5 Lapisan & Prompt Render AI Video (Director-Level)",
            "",
        ])

        for sc in scenes:
            sid = sc.get("scene_id", 1)
            t_start = self._fmt_mmss(sc.get("start_time", 0))
            t_end = self._fmt_mmss(sc.get("end_time", 0))
            dur = sc.get("duration_seconds", 0)
            tone = sc.get("tone", "narration")
            vo_cues = sc.get("vo_cues") or sc.get("voiceover", "")
            acting_beats = sc.get("acting_beats") or []
            cam_shot = sc.get("camera_shot", "Medium 3/4 Shot")
            cam_angle = sc.get("camera_angle", "Eye-Level 3/4")
            cam_lens = sc.get("camera_lens", "35mm/50mm")
            cam_motion = sc.get("camera_motion", "Subtle dynamic tracking (Ease-in/out).")
            light_env = sc.get("lighting_props_env", visual_concept)
            env_specs = sc.get("env_specs") or light_env
            lighting_specs = sc.get("lighting_specs") or (
                f"Ambient {mood_meta['ambient_range']} | Key {CINEMATOGRAPHY_STANDARDS['key_light']} | Rim {CINEMATOGRAPHY_STANDARDS['rim_light']}"
            )
            shadow_specs = sc.get("shadow_specs") or (
                f"Rasio wajah {mood_meta['default_shadow_ratio']} | Shadow Density 80% S-Curve | AO 72% | Vignette 18%"
            )
            transition_cut = sc.get("transition_cut", "Hard Cut (tepat di jeda napas/titik kalimat)")
            sfx_beats = sc.get("sfx_beats") or []
            vp = sc.get("visual_prompt", "")
            sync_timeline = sc.get("sync_timeline") or []
            inter_pause = float(sc.get("inter_pause_after", 0.0) or 0.0)

            md_lines.extend([
                f"#### Adegan {sid} `[{t_start}–{t_end}]` ({dur:.1f}s | tone: `{tone}`)",
                "- **🎙️ VO & Inline Cues:**",
                f'  "{vo_cues}"',
            ])
            if sync_timeline:
                md_lines.append("- **⏱️ Sinkronisasi Gerakan <-> VO & Delay Lock (Per Ketukan):**")
                for st_item in sync_timeline:
                    b_idx = st_item.get("beat_index", 1)
                    sp_s = st_item.get("speak_start", 0.0)
                    sp_e = st_item.get("speak_end", 0.0)
                    sp_d = st_item.get("speak_dur", 0.0)
                    dl_a = float(st_item.get("delay_after", 0.0))
                    dl_e = st_item.get("delay_end", sp_e)
                    st_vo = st_item.get("vo_text", "")
                    st_act = st_item.get("visual_action", "")
                    dl_dir = st_item.get("delay_direction", "")
                    sp_lbl = f"{int(sp_s // 60):02d}:{sp_s % 60:04.1f}–{int(sp_e // 60):02d}:{sp_e % 60:04.1f}"
                    md_lines.append(f'  - **Gerak {b_idx} `[{sp_lbl}]` ({sp_d:.2f}s VO):** `"{st_vo}"`')
                    md_lines.append(f"    - *Aksi Visual:* {st_act}")
                    if dl_a >= 0.05:
                        dl_lbl = f"{int(sp_e // 60):02d}:{sp_e % 60:04.1f}–{int(dl_e // 60):02d}:{dl_e % 60:04.1f}"
                        if b_idx == len(sync_timeline):
                            md_lines.append(f"    - ⏭️ **Delay Antar-Adegan ({dl_a:.2f}s) `[{dl_lbl}]`:** {dl_dir}")
                        else:
                            md_lines.append(f"    - ⏸️ **Delay VO & Hold Video ({dl_a:.2f}s) `[{dl_lbl}]`:** {dl_dir}")
                if inter_pause >= 0.05 and sync_timeline and float(sync_timeline[-1].get("delay_after", 0.0)) < 0.05:
                    t_end_num = float(sc.get("end_time", 0.0) or 0.0)
                    nxt_num = t_end_num + inter_pause
                    md_lines.append(
                        f"  - ⏭️ **Delay Antar-Adegan ({inter_pause:.2f}s) "
                        f"`[{int(t_end_num // 60):02d}:{t_end_num % 60:04.1f}–{int(nxt_num // 60):02d}:{nxt_num % 60:04.1f}]`:** "
                        f"Video tahan hold/cut tepat {inter_pause:.2f}s sebelum Adegan {sid + 1} mulai."
                    )
            md_lines.append("- **🎭 Micro-Expression & Body Acting:**")
            for beat in acting_beats:
                md_lines.append(f"  - {beat}")
            if not acting_beats:
                md_lines.append("  - Pose sudut 3/4 (15-25 derajat) selaras transisi intonasi VO.")

            md_lines.extend([
                "- **🎥 Camera & Framing:**",
                f"  - *Shot:* {cam_shot} | *Angle:* {cam_angle} | *Lens:* {cam_lens}",
                f"  - *Motion:* {cam_motion}",
                "- **💡 Latar, Cahaya & Bayangan (Lighting, Props & Environment):**",
                f"  - *Latar & Warna (60-30-10):* {env_specs}",
                f"  - *Cahaya & Kecerahan (HP 50%):* {lighting_specs}",
                f"  - *Bayangan & DoF:* {shadow_specs}",
                "- **🔊 SFX & Audio Beat (Cue Sync):**",
            ])
            for sfx in sfx_beats:
                md_lines.append(f"  - {sfx}")
            if not sfx_beats:
                md_lines.append("  - Ambience ruangan tipis selaras gerak kamera.")
            md_lines.append(f"  - *Transisi Cut:* {transition_cut}")

            md_lines.extend([
                "- **🎨 Prompt Render / AI Video (100% English):**",
                "```text",
                vp,
                "```",
                "",
            ])

        return "\n".join(md_lines)

    def send_document(self, file_path: str, caption: str = "") -> bool:
        self._require_credentials()
        if not os.path.exists(file_path):
            return False

        print(f"📄 [{self.role}]: Mengirim file lengkap '{os.path.basename(file_path)}' ke Telegram...", flush=True)
        url = f"https://api.telegram.org/bot{self.bot_token}/sendDocument"
        try:
            with open(file_path, "rb") as doc_file:
                files = {"document": (os.path.basename(file_path), doc_file, "text/markdown")}
                data = {"chat_id": self.chat_id, "caption": caption[:1024]}
                res = requests.post(url, data=data, files=files, timeout=60).json()
                if res.get("ok"):
                    print(f"   ✅ Dokumen '{os.path.basename(file_path)}' terkirim!", flush=True)
                    return True
                print(f"⚠️ Gagal kirim dokumen ke Telegram: {res}", flush=True)
        except (requests.RequestException, ValueError, OSError) as e:
            print(f"⚠️ Error kirim dokumen ke Telegram: {e}", flush=True)
        return False

    def send_batch_summary(self, scripts_preview: list, wib_date_label: str) -> bool:
        lines = [
            f"☀️ <b>AI STUDIO — PAKET {len(scripts_preview)} NASKAH (1:20–1:50) &amp; VOICEOVER DINAMIS</b>",
            f"📅 <i>{html.escape(wib_date_label)}</i>\n",
            "Format kiriman: <b>POV Orang Pertama (\"Gue\")</b> + <b>Narator Orang Ketiga</b> + <b>Serial Bersambung</b>. Lolos <b>Script QA (≥85 + 4 Hard Gate + Sinematografi Terukur)</b> &amp; jeda konteks alami:\n",
        ]
        for idx, item in enumerate(scripts_preview, start=1):
            if item.get("is_series"):
                tag = "🎬 MINI-ARC 3 PART" if item.get("series_format") == "mini_arc_3" else "📺 SERIES"
            else:
                fmt = item.get("story_format", STANDALONE_FORMAT_POV)
                tag = STANDALONE_FORMAT_META.get(fmt, {}).get("badge", "🎬 STANDALONE")
            lines.append(f"<b>{idx}. [{tag}] {html.escape(item['title'])}</b> — <i>{html.escape(item['niche'])}</i>")
        return self.send_html("\n".join(lines))

    def send_script_package(self, script_data: dict, idx: int, total: int) -> bool:
        """Mengirim 1 paket lengkap; bila teks panjang (> TELEGRAM_MAX_INLINE_CHARS), kirim ringkasan singkat + file .md lengkap."""
        title = script_data.get("title", f"Naskah {idx}")
        niche = script_data.get("niche", "Storytelling")
        premise = script_data.get("premise", "")
        hook_3s = script_data.get("hook_3s", "")
        visual_concept = script_data.get("visual_concept", "")
        voice_label = script_data.get("voice_label", "AI Voice")
        total_dur = script_data.get("total_duration", 0)
        scenes = script_data.get("scenes", [])
        qa = script_data.get("qa_report") or {}
        qa_score = qa.get("score")
        if not qa or qa_score is None:
            print(
                f"   ⛔ [{self.role}]: Naskah '{title}' belum memiliki skor QA (belum dinilai) — pengiriman ke Telegram dibatalkan.",
                flush=True,
            )
            return False
        word_count = qa.get("word_count", sum(len(sc.get("voiceover", "").split()) for sc in scenes))

        is_series = bool(script_data.get("is_series"))
        is_fallback = script_data.get("source") == "Fallback"
        needs_polish = bool(qa.get("needs_polish")) or ((not is_fallback) and 60 <= int(qa_score) < 75)
        sc_score = (qa.get("storycraft") or {}).get("score")
        vo_failed = (script_data.get("vo_status") == "failed_after_retry") or not (
            script_data.get("audio_path") and os.path.exists(str(script_data.get("audio_path")))
        )
        badge = self._get_badge(script_data)
        full_vo = " ".join(sc.get("voiceover", "").strip() for sc in scenes)

        # Selalu simpan dokumen .md lengkap untuk arsip & pengiriman langsung bila pesan panjang
        os.makedirs(SCRIPTS_DIR, exist_ok=True)
        slug = self._slugify(title)
        md_path = os.path.join(SCRIPTS_DIR, f"naskah_{idx}_{slug}.md")
        md_content = self.build_markdown_document(script_data, idx, total)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        script_data["markdown_path"] = md_path

        top_title_line = f"{badge} — Paket #{idx}/{total}" if is_series else f"{badge} — <b>NASKAH {idx}/{total}</b>"
        header = []
        if is_fallback:
            header.append("⚠️ <b>NASKAH FALLBACK (template darurat — AI gagal, perlu regenerasi)</b>")
        elif needs_polish:
            sc_txt = f" | Storycraft {sc_score}/100" if sc_score is not None else ""
            header.append(f"📝 <b>PERLU POLISH</b> (Kandidat AI {qa_score}/100{sc_txt})")
        if vo_failed:
            header.append("🚨 <b>[PERINGATAN VO GAGAL]</b> Edge-TTS gagal setelah antre ulang 1x — dikirim tanpa audio!")
        header.extend([
            top_title_line,
            f"<b>{html.escape(title)}</b>",
            f"🏷️ <b>Genre:</b> {html.escape(niche)} | 🎙️ <b>Suara:</b> {html.escape(voice_label)}",
            f"⏱️ <b>Durasi:</b> {self._fmt_mmss(total_dur)} ({int(round(total_dur))}s / {word_count} kata / {len(scenes)} Adegan) | ✅ <b>QA Naskah:</b> {qa_score}/100\n",
            f"🪝 <b>HOOK 3 DETIK PERTAMA:</b>\n<i>\"{html.escape(hook_3s)}\"</i>\n",
            f"🎨 <b>KONSEP VISUAL VIDEO:</b>\n{html.escape(visual_concept)}\n",
            f"💡 <b>Premis:</b> {html.escape(premise)}",
        ])

        blueprint = script_data.get("story_blueprint") or {}
        if blueprint.get("main_objective"):
            header.append(f"🎯 <b>Objektif Cerita:</b> {html.escape(str(blueprint['main_objective']))}")
        if blueprint.get("central_mystery"):
            header.append(f"🔎 <b>Misteri / Konflik Inti:</b> {html.escape(str(blueprint['central_mystery']))}")

        if is_series:
            psych = script_data.get("psychology_note", "")
            cliff = script_data.get("cliffhanger", "")
            anom = blueprint.get("lingering_anomaly") or script_data.get("lingering_anomaly", "")
            header.append(f"🧠 <b>Psikologi Penonton:</b> {html.escape(psych)}")
            if anom:
                header.append(f"👁️ <b>Kejanggalan Pembekas:</b> <i>{html.escape(anom)}</i>")
            if cliff:
                header.append(f"⚡ <b>Cliffhanger Penutup:</b> <i>{html.escape(cliff)}</i>")

        full_vo_section = [
            "",
            "📜 <b>FULL VOICEOVER (Siap Paste Subtitle):</b>",
            f"<i>{html.escape(full_vo)}</i>\n",
            "🎞️ <b>TIMELINE ADEGAN &amp; PROMPT AI VIDEO</b> <i>(Ketuk kotak biru untuk auto-copy):</i>",
        ]

        scene_blocks = []
        for sc in scenes:
            sid = sc.get("scene_id", 1)
            t_start = self._fmt_mmss(sc.get("start_time", 0))
            t_end = self._fmt_mmss(sc.get("end_time", 0))
            dur = sc.get("duration_seconds", 0)
            vo = sc.get("voiceover", "")
            vp = sc.get("visual_prompt", "")
            scene_blocks.append(
                f"\n<b>Adegan {sid}</b> [{t_start}–{t_end}] ({dur:.1f}s)\n"
                f"🗣️ {html.escape(vo)}\n"
                f"🎨 <code>{html.escape(vp)}</code>"
            )

        full_html = "\n".join(header + full_vo_section) + "\n".join(scene_blocks)

        if len(full_html) > TELEGRAM_MAX_INLINE_CHARS:
            compact_msg = "\n".join(header) + (
                f"\n\n📄 <b>Detail Naskah, Subtitle &amp; {len(scenes)} Prompt AI Video Sinematik lengkap terlampir dalam file <code>.md</code> di bawah</b> "
                "<i>(supaya chat Telegram tetap rapi &amp; nggak terpotong)</i>."
            )
            msg_ok = self.send_html(compact_msg)
            doc_ok = self.send_document(
                md_path,
                caption=f"📄 Naskah Lengkap {idx}/{total}: {title} (QA {qa_score}/100 | {len(scenes)} Adegan)",
            )
            msg_ok = msg_ok and doc_ok
        else:
            msg_ok = self.send_html(full_html)

        audio_ok = True
        audio_path = script_data.get("audio_path")
        if audio_path and os.path.exists(audio_path):
            audio_ok = self.send_audio(
                audio_path=audio_path,
                title=f"Naskah {idx} - {title[:48]}",
                duration=int(round(total_dur)),
                caption=f"🎙️ Voiceover Naskah {idx}/{total}: {title} ({self._fmt_mmss(total_dur)} / QA {qa_score}/100)",
            )
        else:
            self.send_html(f"🚨 <b>[PERINGATAN VO GAGAL]</b> <i>Audio MP3 untuk Naskah {idx} gagal dibuat setelah antre ulang 1x.</i>")
            audio_ok = False

        return msg_ok and audio_ok

    def build_mini_arc_compilation_document(self, compilation: dict, idx: int, total: int) -> str:
        """Bangun dokumen .md Paket Kompilasi Long-Form dari Mini-Arc 3 Part (§10D)."""
        comp = compilation or {}
        l_title = comp.get("longform_title", "Mini-Arc — Cerita Lengkap")
        est_tot = float(comp.get("estimated_total_sec", 0.0) or 0.0)
        bridges = comp.get("bridges") or []
        chapters = comp.get("chapters") or []
        th = comp.get("thumbnail_16_9") or {}
        part_titles = comp.get("part_titles") or []

        lines = [
            f"# 🎞️ PAKET KOMPILASI LONG-FORM MINI-ARC — Paket #{idx}/{total}",
            f"## {l_title}",
            "",
            f"- **Arc ID:** `{comp.get('arc_id', '-')}`",
            f"- **Genre:** {comp.get('niche', 'Misteri')}",
            f"- **Estimasi Total Durasi Kompilasi:** `{self._fmt_mmss(est_tot)}` ({est_tot:.0f} detik)",
            "",
            "### 1. Daftar Part Tersambung",
        ]
        for p_i, pt in enumerate(part_titles, start=1):
            lines.append(f"- **Part {p_i}:** {pt}")
        lines.extend([
            "",
            "### 2. Bridge VO Antarpart (5–8 Detik per Sambungan)",
            "> *Catatan: Pada versi Kompilasi, hapus CTA subscribe/komentar pin Part 1 & Part 2, sisakan CTA subscribe sekali saja di akhir Part 3.*",
            "",
        ])
        for br in bridges:
            if isinstance(br, dict):
                lines.append(
                    f"- **Bridge Part {br.get('from_part')} → Part {br.get('to_part')} (~{br.get('est_sec', 6):.0f}s):** \"{br.get('vo', '')}\""
                )
        lines.extend([
            "",
            "### 3. Chapter Timestamp (Placeholder — Sesuaikan Detik Final Render)",
            "```text",
        ])
        for ch in chapters:
            if isinstance(ch, dict):
                lines.append(f"{ch.get('time', '00:00')} {ch.get('label', '')}")
        lines.extend([
            "```",
            "",
            "### 4. Deskripsi YouTube Long-Form (Tanpa Spoiler Akhir)",
            "```text",
            comp.get("description", ""),
            "```",
            "",
            "### 5. Brief Thumbnail Horizontal 16:9",
            f"- **Teks Thumbnail (<=4 kata, tidak mengulang judul):** `{th.get('overlay_text', '-')}`",
            f"- **Konsep Visual 16:9:** {th.get('visual_concept', '-')}",
            f"- **Catatan Anti-Duplikat:** {th.get('anti_repeat_note', '-')}",
            "",
            "### 6. Catatan Strategi Render (§10D.6)",
            f"> {comp.get('render_note', '')}",
            "",
        ])
        return "\n".join(lines)

    def send_mini_arc_compilation_package(self, compilation: dict, idx: int, total: int) -> bool:
        """Simpan file .md Kompilasi Long-Form Mini-Arc dan kirim ke Telegram."""
        if not isinstance(compilation, dict) or not compilation:
            return False
        os.makedirs(SCRIPTS_DIR, exist_ok=True)
        l_title = compilation.get("longform_title", "Mini-Arc — Cerita Lengkap")
        slug = self._slugify(l_title)
        md_path = os.path.join(SCRIPTS_DIR, f"kompilasi_mini_arc_{slug}.md")
        md_content = self.build_mini_arc_compilation_document(compilation, idx, total)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        compilation["markdown_path"] = md_path

        th = compilation.get("thumbnail_16_9") or {}
        msg = (
            f"🎞️ <b>PAKET KOMPILASI LONG-FORM MINI-ARC ({idx}/{total})</b>\n"
            f"<b>{html.escape(l_title)}</b>\n"
            f"⏱️ Estimasi gabungan: <b>{self._fmt_mmss(compilation.get('estimated_total_sec', 0))}</b>\n"
            f"🖼️ Teks Thumbnail 16:9: <code>{html.escape(str(th.get('overlay_text', '-')))}</code>\n\n"
            "📄 Bridge VO, Chapter Timestamp, Deskripsi Long-Form & Brief Thumbnail lengkap terlampir dalam file <code>.md</code> di bawah."
        )
        m_ok = self.send_html(msg)
        d_ok = self.send_document(md_path, caption=f"🎞️ Paket Kompilasi Long-Form: {l_title}")
        return m_ok and d_ok

    def send_audio(self, audio_path: str, title: str, duration: int = 0, caption: str = "") -> bool:
        self._require_credentials()

        print(f"✈️ [{self.role}]: Mengirim audio '{title}' ke Telegram ({self.chat_id})...", flush=True)
        url = f"https://api.telegram.org/bot{self.bot_token}/sendAudio"

        try:
            with open(audio_path, "rb") as audio_file:
                files = {"audio": (os.path.basename(audio_path), audio_file, "audio/mpeg")}
                data = {
                    "chat_id": self.chat_id,
                    "title": title[:64],
                    "performer": "AI Studio Voice",
                    "caption": caption[:1024],
                }
                if duration > 0:
                    data["duration"] = duration
                res = requests.post(url, data=data, files=files, timeout=90).json()
                if res.get("ok"):
                    print(f"   ✅ Audio '{title}' terkirim!", flush=True)
                    return True
                print(f"⚠️ Gagal kirim audio ke Telegram: {res}", flush=True)
        except (requests.RequestException, ValueError, OSError) as e:
            print(f"⚠️ Error kirim audio ke Telegram: {e}", flush=True)
        return False


def re_strip_tags(text: str) -> str:
    return html.unescape(
        text.replace("<b>", "")
        .replace("</b>", "")
        .replace("<i>", "")
        .replace("</i>", "")
        .replace("<code>", "")
        .replace("</code>", "")
    )
