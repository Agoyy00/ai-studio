import re
from config import (
    CHANNEL_DESCRIPTION_PROMISE,
    DURATION_VARIANTS,
    IN_WORLD_TOMORROW_PROMISES,
    MINI_ARC_DURATION,
    RECURRING_MOTIFS,
)
from agents.voiceover import strip_speech_markers

def _infer_hook_category(title: str, premise: str = "", niche: str = "", archetype: str = "") -> str:
    """Klasifikasikan kategori hook untuk metadata eksperimen (§10C.6)."""
    blob = f"{title} {premise} {niche} {archetype}".lower()
    if any(k in blob for k in ("angka", "skor", "poin", "minus", "nilai", "rupiah", "saldo")):
        return "angka-skor"
    if any(k in blob for k in ("aturan", "dilarang", "syarat", "sewa", "kontrak", "peraturan", "boleh")):
        return "aturan-mustahil"
    if any(k in blob for k in ("kamar", "kos", "jendela", "pintu", "lorong", "lift", "stasiun", "arsitektur", "lantai")):
        return "arsitektur-mustahil"
    if any(k in blob for k in ("shift", "malam", "penjaga", "penyetem", "profesi", "satpam", "tukang")):
        return "profesi-sunyi"
    if any(k in blob for k in ("komedi", "konyol", "gagal", "lucu", "chaos")):
        return "komedi-kacau"
    if any(k in blob for k in ("jam", "waktu", "detik", "tahun", "kemarin", "besok")):
        return "anomali-waktu"
    return "benda-mustahil"


def _strip_early_subscribe_cta(text: str) -> str:
    if "subscribe" not in (text or "").lower():
        return text
    cleaned = re.sub(r"[^.!?]*\bsubscribe\b[^.!?]*[.!?]?", "", text, flags=re.IGNORECASE).strip()
    return cleaned or text


def _ensure_retention_vo_guards(
    payload: dict,
    exp_ctx: dict,
    is_series: bool,
    series_format: str,
    part_num: int,
    total_parts: int,
) -> None:
    """Terapkan pengaman retensi §10C/10D/10E pada VO final sebelum sinkronisasi timeline."""
    scenes = payload.get("scenes") or []
    if not scenes:
        return
    # 1. Larang CTA 'subscribe' di 10 detik pertama (Adegan 1-2) dan batasi maks 1x total
    seen_sub = False
    for i, sc in enumerate(scenes):
        if not isinstance(sc, dict):
            continue
        vo = str(sc.get("voiceover") or "").strip()
        if i < 2 and "subscribe" in vo.lower():
            vo = _strip_early_subscribe_cta(vo)
            sc["voiceover"] = vo
            if sc.get("vo_cues"):
                sc["vo_cues"] = _strip_early_subscribe_cta(str(sc["vo_cues"]))
        if "subscribe" in vo.lower():
            if seen_sub:
                sc["voiceover"] = _strip_early_subscribe_cta(vo)
            else:
                seen_sub = True

    is_mini_arc_mid = (series_format == "mini_arc_3") and (part_num < total_parts)
    is_per_part_mid = is_series and (series_format == "per_part") and (part_num < total_parts)
    requires_3layer_ending = (not is_series) or (series_format == "full_arc") or (not is_mini_arc_mid and not is_per_part_mid)

    last_sc = scenes[-1]
    last_vo = str(last_sc.get("voiceover") or "").strip()
    last_low = last_vo.lower()
    total_words = sum(len(strip_speech_markers(str(s.get("voiceover") or "")).split()) for s in scenes if isinstance(s, dict))

    if requires_3layer_ending:
        has_question = "?" in last_vo
        has_yes_no_filler = bool(re.search(
            r"\b(?:mau\s+(?:gue|aku|kami)\s+bocor|setuju\s+(?:nggak|tidak)|benarkah|bener\s+nggak|gimana\s+menurut\s+kalian|bagaimana\s+menurut\s+kalian)\b",
            last_low,
        ))
        has_ab_choice = ("atau" in last_low or "pilih" in last_low) and has_question
        if has_yes_no_filler or not has_ab_choice:
            if has_yes_no_filler:
                last_vo = re.sub(
                    r"(?:mau\s+(?:gue|aku|kami)\s+bocor[^?.!]*\??|(?:gimana|bagaimana)\s+menurut\s+kalian[^.!?]*[.!?]?|setuju\s+(?:nggak|tidak)\??)",
                    "Lu pilih bongkar rahasia itu atau tutup rapat demi orang terdekat?",
                    last_vo,
                    flags=re.IGNORECASE,
                ).strip()
            elif not has_question:
                last_vo = last_vo.rstrip(".!") + " Lu pilih selamatkan warisan atau bongkar kebenaran?"
            else:
                last_vo = re.sub(r"\?\s*$", " atau diam menunggu hancur?", last_vo).strip()
        has_tomorrow_promise = any(tok in last_vo.lower() for tok in ("jam sepuluh", "pukul sepuluh", "22.00"))
        if not has_tomorrow_promise:
            p_idx = int((exp_ctx or {}).get("promise_index", 0) or 0) % len(IN_WORLD_TOMORROW_PROMISES)
            promise_line = (
                "Besok jam sepuluh, pintu lain terbuka."
                if total_words >= 195
                else IN_WORLD_TOMORROW_PROMISES[p_idx]
            )
            last_vo = f"{last_vo.rstrip()} {promise_line}".strip()
        last_sc["voiceover"] = last_vo
        if last_sc.get("vo_cues") and ("jam sepuluh" not in str(last_sc["vo_cues"]).lower() and "pukul sepuluh" not in str(last_sc["vo_cues"]).lower()):
            last_sc["vo_cues"] = f"{str(last_sc['vo_cues']).strip()} Besok jam sepuluh."
    elif series_format == "mini_arc_3" and part_num < total_parts:
        # Part 1/2 Mini-Arc: pastikan diakhiri pertanyaan spesifik + jadwal besok jam sepuluh, hindari 'bersambung' kosong
        if "?" not in last_vo:
            last_vo = last_vo.rstrip(".!") + " Siapa sebenarnya yang menggerakkan aturan ini sejak awal?"
        if not any(tok in last_vo.lower() for tok in ("besok", "jam sepuluh", "part")):
            nxt_w = {2: "dua", 3: "tiga"}.get(part_num + 1, str(part_num + 1))
            last_vo = f"{last_vo.rstrip()} Part {nxt_w} besok jam sepuluh."
        last_sc["voiceover"] = last_vo


def _build_engagement_and_metadata(
    script_data: dict,
    blueprint: dict,
    exp_ctx: dict,
    ai_res: dict = None,
) -> tuple:
    """Bangun engagement_packet (§10C.5) & experiment_metadata (§10C.6/10D/10E) dari naskah terfinalisasi."""
    scenes = script_data.get("scenes") or []
    is_series = bool(script_data.get("is_series"))
    series_format = script_data.get("series_format", "per_part")
    part_num = int(script_data.get("part_number", 1) or 1)
    total_parts = int(script_data.get("total_parts", 5) or 5)
    title = str(script_data.get("title") or "").strip()
    premise = str(script_data.get("premise") or "").strip()
    niche = str(script_data.get("niche") or "").strip()
    dur_var = str(script_data.get("duration_variant") or (exp_ctx or {}).get("duration_variant") or "A").upper()
    if series_format == "mini_arc_3":
        dur_var = "MINI_ARC"

    ai_d = ai_res if isinstance(ai_res, dict) else {}
    ai_eng = ai_d.get("engagement") if isinstance(ai_d.get("engagement"), dict) else {}
    ai_eng2 = ai_d.get("engagement_packet") if isinstance(ai_d.get("engagement_packet"), dict) else {}
    eng_src = ai_eng2 or ai_eng

    # Ambil pertanyaan spesifik dari penutup VO atau AI
    last_clean = strip_speech_markers(str(scenes[-1].get("voiceover") or "")) if scenes else ""
    q_matches = [s.strip() for s in re.findall(r"[^.!?]*\?", last_clean) if len(s.strip().split()) >= 4]
    extracted_q = ""
    for qm in q_matches:
        if not re.search(r"^(?:lanjut|bersambung)\b", qm.strip(), flags=re.IGNORECASE):
            extracted_q = qm.strip()
            break
    if not extracted_q:
        extracted_q = f"Kalau lu berada di posisi tokoh '{title.split(':', 1)[0].strip()}', lu tetap lanjut atau berhenti di tengah jalan?"

    raw_pin = str(eng_src.get("pinned_comment") or eng_src.get("pin") or "").strip()
    if raw_pin and "?" in raw_pin and "gimana menurut kalian" not in raw_pin.lower():
        pinned_comment = raw_pin
    else:
        pinned_comment = extracted_q

    if series_format == "mini_arc_3" and part_num < total_parts:
        nxt = part_num + 1
        if f"part {nxt}" not in pinned_comment.lower():
            pinned_comment = f"Part {nxt} besok jam 22.00 WIB. Menurut lu, {pinned_comment[0].lower() + pinned_comment[1:]}" if len(pinned_comment) > 2 else f"Part {nxt} besok jam 22.00 WIB. Apa tebakan lu?"

    raw_reply = str(eng_src.get("first_reply_draft") or eng_src.get("reply") or "").strip()
    if len(raw_reply) >= 15 and "makasih" not in raw_reply.lower():
        first_reply = raw_reply
    else:
        obj_short = str((blueprint or {}).get("main_objective") or premise or title).strip().rstrip(".")
        if len(obj_short) > 85:
            obj_short = obj_short[:82].rsplit(" ", 1)[0]
        first_reply = f"Yang paling bikin penasaran: petunjuk awalnya sebenernya kelihatan di Adegan 2. Lu nyadar bagian mana yang paling janggal soal {obj_short}?"

    desc_l1 = str(eng_src.get("description_line_1") or premise or title).strip()
    if not desc_l1.endswith((".", "!", "?")):
        desc_l1 += "."
    description_lines = [desc_l1, CHANNEL_DESCRIPTION_PROMISE]
    if isinstance(eng_src.get("description_lines"), list) and len(eng_src["description_lines"]) >= 2:
        description_lines = [str(x).strip() for x in eng_src["description_lines"][:2] if str(x).strip()]

    raw_screen = str(eng_src.get("ending_screen_text") or eng_src.get("screen") or "").strip()
    if raw_screen:
        ending_screen = raw_screen
    elif series_format == "mini_arc_3" and part_num < total_parts:
        ending_screen = f"PART {part_num + 1} BESOK 22.00 WIB"
    else:
        ending_screen = "PILIH JAWABAN LU | BESOK 22.00 WIB"

    # Pertanyaan tengah cerita (~detik 25-35, adegan tengah) & momen shareable (§10E)
    mid_idx = max(1, min(len(scenes) - 2, len(scenes) // 3))
    mid_q = ""
    for sc_m in scenes[mid_idx : mid_idx + 3]:
        mc = strip_speech_markers(str(sc_m.get("voiceover") or ""))
        mqs = re.findall(r"[^.!?]*\?", mc)
        if mqs:
            mid_q = mqs[0].strip()
            break
    if not mid_q:
        mid_q = str((blueprint or {}).get("central_mystery") or extracted_q).strip()

    hl = script_data.get("highlight_map") or {}
    shareable = str(hl.get("story_highlight") or f"Adegan {max(1, len(scenes) - 2)} — momen balik paling mengejutkan").strip()

    engagement_packet = {
        "pinned_comment": pinned_comment,
        "first_reply_draft": first_reply,
        "description_lines": description_lines,
        "ending_screen_text": ending_screen,
        "mid_story_question": mid_q,
        "shareable_moment": shareable,
    }

    # Metadata eksperimen (§10C.6 + §10D + §10E)
    word_count = sum(len(strip_speech_markers(str(s.get("voiceover") or "")).split()) for s in scenes if isinstance(s, dict))
    if dur_var == "B":
        target_sec = DURATION_VARIANTS["B"]["target_sec"]
        rehook_pts = list(DURATION_VARIANTS["B"]["rehook_detik"])
    elif dur_var == "MINI_ARC":
        target_sec = MINI_ARC_DURATION["target_sec"]
        rehook_pts = list(MINI_ARC_DURATION["rehook_detik"])
    else:
        target_sec = DURATION_VARIANTS["A"]["target_sec"]
        rehook_pts = list(DURATION_VARIANTS["A"]["rehook_detik"])

    ending_type = (
        "cliffhanger-spesifik + jadwal-besok"
        if (is_series and part_num < total_parts and series_format != "full_arc")
        else "pertanyaan-biner + janji-besok + loop"
    )
    meta = {
        "durasi_target_detik": target_sec,
        "varian_durasi": dur_var,
        "jumlah_kata_vo": word_count,
        "hook_kategori": _infer_hook_category(title, premise, niche),
        "rehook_detik": rehook_pts,
        "ending_type": ending_type,
        "motif_berulang": str((exp_ctx or {}).get("motif_berulang") or RECURRING_MOTIFS[0]),
        "tokoh_berulang": str((exp_ctx or {}).get("tokoh_berulang") or "tidak"),
    }
    if series_format == "mini_arc_3":
        meta["arc_id"] = str(script_data.get("series_id") or "mini_arc")
        meta["part"] = part_num
    return engagement_packet, meta


def _trim_beats_for_variant_b(raw_scenes_or_beats: list, target_n: int = 9) -> list:
    """Padatkan 12 beat/scene menjadi 8-9 scene <=138 kata untuk Varian B (48-74s §10C.2)."""
    if len(raw_scenes_or_beats) <= 8:
        return list(raw_scenes_or_beats)

    def _beat_words(item) -> int:
        if isinstance(item, tuple):
            txt = str(item[0])
        elif isinstance(item, dict):
            txt = str(item.get("vo_cues") or item.get("voiceover") or "")
        else:
            txt = str(item)
        return len(strip_speech_markers(txt).split())

    drop_10 = {3, 8} if len(raw_scenes_or_beats) >= 12 else {3}
    trimmed = [item for idx, item in enumerate(raw_scenes_or_beats) if idx not in drop_10][:target_n]
    if sum(_beat_words(x) for x in trimmed) > 138 and len(raw_scenes_or_beats) >= 11:
        drop_9 = {3, 5, 8} if len(raw_scenes_or_beats) >= 12 else {3, 6}
        trimmed = [item for idx, item in enumerate(raw_scenes_or_beats) if idx not in drop_9][:9]
    if sum(_beat_words(x) for x in trimmed) > 142 and len(trimmed) >= 9:
        trimmed = trimmed[:3] + trimmed[4:]

    # Jika kalimat per adegan panjang (~20 kata/beat seperti fallback Narator), ringkas klausa tengah agar total <= 136 kata (~62-68s)
    if sum(_beat_words(x) for x in trimmed) > 136:
        def _compact_vo(txt: str) -> str:
            t = re.sub(r"\s+", " ", txt).strip()
            end_p = t[-1] if t and t[-1] in ".!?" else "."
            # Pangkas anak kalimat panjang setelah tanda hubung/kata sambung agar tetap kalimat utuh
            short = re.split(r"\s+(?:yang\s+sengaja|sementara|sehingga|padahal|karena\s+sadar)\s+", t, maxsplit=1, flags=re.IGNORECASE)[0].strip()
            words = short.split()
            if len(words) > 15:
                short = " ".join(words[:14]).rstrip(",;:")
            elif short and short[-1] in ",;:":
                short = short[:-1].strip()
            if short and short[-1] not in ".!?":
                short += end_p
            return short

        compacted = []
        for idx, item in enumerate(trimmed):
            if 0 < idx < len(trimmed) - 1 and sum(_beat_words(x) for x in compacted + trimmed[idx:]) > 136:
                if isinstance(item, tuple):
                    compacted.append((_compact_vo(str(item[0])),) + tuple(item[1:]))
                    continue
                if isinstance(item, dict):
                    c_d = dict(item)
                    c_d["voiceover"] = _compact_vo(str(c_d.get("voiceover") or ""))
                    compacted.append(c_d)
                    continue
            compacted.append(item)
        trimmed = compacted
    return trimmed


def _truncate_at_word(text: str, max_chars: int = 38) -> str:
    """Truncate text at word boundary not exceeding max_chars (avoid mid-word cuts)."""
    if not text:
        return ""
    text = text.strip()
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    last_space = truncated.rfind(' ')
    if last_space > 0:
        return truncated[:last_space].strip()
    return truncated.strip()


def _build_mini_arc_fallback_beats(
    title: str,
    part_num: int,
    char_bible: str,
    series_state: dict,
    last_cliff: str = "",
) -> tuple:
    """Bangun 11 adegan terkurasi khusus Mini-Arc 3 Part (§10D): Part 1 Setup -> Part 2 Eskalasi -> Part 3 Payoff."""
    entries = extract_character_names_from_bible(char_bible)
    lead_name = entries[0][0] if entries else "Nara"
    ally_name = entries[1][0] if len(entries) >= 2 else "Damar"
    premise_hook = str(series_state.get("premise_hook") or "").strip()
    kws = extract_content_keywords(f"{title} {premise_hook}", max_keywords=4)
    kw_line = ", ".join(kws[:3]) if kws else title.lower()
    t_short = title.split(":", 1)[0].strip()

    if part_num == 1:
        ep_title = "Awal Aturan Mustahil & Harga Pertama"
        obj = f"Menguji aturan nyata di balik {t_short} agar {lead_name} bisa menyelamatkan orang terdekat tanpa terjebak."
        mys = f"Kenapa {t_short} ({kw_line}) sudah mencatat nama {lead_name} jauh sebelum ia datang ke sini?"
