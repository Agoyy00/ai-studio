import re
from config import CHANNEL_DESCRIPTION_PROMISE
from agents.history_manager import (
    DEFAULT_COOLDOWN_DETAIL_PHRASES,
    extract_concept_motifs,
    extract_content_keywords,
    extract_story_fingerprint,
    fingerprint_similarity,
    keyword_in_text,
    validate_character_rotation,
)
from agents.scriptwriter.expression import _normalize_std_emotion
from agents.voiceover import VO_EMOTION_RECIPES, strip_speech_markers

def derive_premise_from_vo(scenes: list, title: str = "", fallback: str = "") -> str:
    """Turunkan 1-2 kalimat premis langsung dari VO final agar header selalu sesuai isi video."""
    if not scenes:
        return fallback or title
    cleaned = [strip_speech_markers(sc.get("voiceover", "")).strip() for sc in scenes if sc.get("voiceover")]
    cleaned = [c for c in cleaned if c]
    if not cleaned:
        return fallback or title
    opening = re.split(r"(?<=[.!?])\s+", cleaned[0])[0].strip()
    mid_idx = max(1, min(len(cleaned) - 2, len(cleaned) // 2))
    pivot = re.split(r"(?<=[.!?])\s+", cleaned[mid_idx])[0].strip()
    near_end = re.split(r"(?<=[.!?])\s+", cleaned[max(0, len(cleaned) - 2)])[0].strip()
    cand = f"{opening} {pivot}"
    if len(cand) < 90 and near_end not in cand:
        cand = f"{cand} {near_end}"
    if len(cand) > 220:
        cand = cand[:217].rsplit(" ", 1)[0].rstrip(",;:") + "."
    return cand


def _validate_ai_script_payload(
    data: dict,
    source_title: str,
    source_premise: str = "",
    recent_fingerprints: list = None,
    recent_titles: list = None,
    is_series: bool = False,
    part_number: int = 1,
    series_id: str = "",
    enforce_structural_fields: bool = True,
    recent_visual_fps: list = None,
    min_words: int = 170,
    min_scenes: int = 10,
    max_words: int = 260,
    series_format: str = "per_part",
    expected_protagonist: str = "",
    supporting_names: list = None,
    story_format: str = "pov_first",
    cooldown_details: list = None,
) -> list:
    """Validator cerita + anti-klise + aturan up-level (taruhan personal, mau, pilihan, debat A/B, twist seed, VO <=14w, emosi, cooldown 14 hari)."""
    errs = []
    if not isinstance(data, dict):
        return ["output JSON tidak valid"]
    scenes_raw = data.get("scenes") or []
    eff_min_scenes = max(8, min_scenes - 1)
    if len(scenes_raw) < eff_min_scenes:
        return [f"jumlah adegan kurang dari {eff_min_scenes}"]

    vo_raw_list = [
        strip_speech_markers(str(sc.get("vo_cues") or sc.get("voiceover") or sc.get("vo") or "")).strip()
        for sc in scenes_raw
        if isinstance(sc, dict)
    ]
    vo_list = vo_raw_list
    vo_all = " ".join(vo_list).lower()
    wc_total = len(vo_all.split())
    eff_min_words = max(85, int(min_words * 0.85))
    if wc_total < eff_min_words:
        errs.append(f"total kata VO terlalu pendek ({wc_total} kata < {eff_min_words} kata untuk target durasi)")
    if wc_total > max_words:
        errs.append(f"total kata VO terlalu panjang ({wc_total} kata > {max_words} kata untuk target durasi)")

    first_10s_vo = " ".join(vo_list[:2]).lower()
    if "subscribe" in first_10s_vo:
        errs.append("CTA 'subscribe' dilarang muncul di 10 detik pertama (Adegan 1-2)")
    if len(re.findall(r"\bsubscribe\b", vo_all)) > 1:
        errs.append("Kata 'subscribe' maksimal muncul 1x di seluruh naskah")
    if series_format == "mini_arc_3" and part_number > 1 and vo_list:
        if "di episode sebelumnya" in vo_list[0].lower() or vo_list[0].lower().startswith("melanjutkan detik tadi"):
            errs.append("Recap Part 2/3 mini-arc harus menyatu maksimal 1 kalimat dengan hook, jangan pakai 'di episode sebelumnya'")
    if (not is_series) and vo_list:
        last_low = vo_list[-1].lower()
        if re.search(r"\blanjut\s+(?:ke\s+)?part\b", last_low) or "bersambung" in last_low:
            errs.append("Standalone tidak boleh ditutup 'Lanjut Part'/'bersambung' — wajib ada payoff tuntas")

    # Rule 1: Hook Adegan 1 wajib akibat aneh dulu (larang pembuka datar 'Malam itu...' / 'Awalnya...')
    if (not (is_series and part_number > 1)) and vo_list:
        first_low = vo_list[0].strip().lower()
        if re.match(
            r"^(?:(?:di|pada)\s+)?(?:malam|suatu\s+hari|pagi|sore|hari)\s+(?:itu|ini|pertama|senja)\b|"
            r"^awalnya\s+|^(?:namaku|perkenalkan|kenalin)\b",
            first_low,
        ):
            errs.append("Hook Adegan 1 dilarang pembuka datar ('Malam itu...'/'Awalnya...'); langsung akibat paling aneh")

    # Rule 2: Satu mekanisme konsisten dari akibat A1-2 hingga penjelasan tengah
    if len(vo_list) >= 6:
        early_anom_kws = extract_content_keywords(" ".join(vo_list[:2]), max_keywords=8)
        mid_explain_vo = " ".join(vo_list[2:-2]).lower()
        if len(early_anom_kws) >= 2 and not any(keyword_in_text(k, mid_explain_vo) for k in early_anom_kws):
            errs.append("Mekanisme cerita putus: kata kunci akibat di Adegan 1-2 tidak berlanjut ke penjelasan tengah")

    # Rule 3: Nama tempat/kota/instansi spesifik harus berulang/beralasan (jangan 1x pakai acak)
    title_low = str(source_title or "").lower()
    _PLACE_INST_RE = re.compile(
        r"\b(?:Mal|Mall|Plaza|Kota|Kabupaten|Kecamatan|Kelurahan|Desa|Polres|Polda|Polsek|"
        r"Kementerian|Universitas|Kampus|Gedung|Menara|Bandara|Stasiun)\s+[A-Z][a-zA-Z]{2,}(?:\s+[A-Z][a-zA-Z]{2,})?"
    )
    place_scene_hits = {}
    for sc_vo in vo_list:
        for ent in set(_PLACE_INST_RE.findall(sc_vo)):
            place_scene_hits[ent] = place_scene_hits.get(ent, 0) + 1
    for ent, cnt in place_scene_hits.items():
        if cnt == 1 and ent.lower() not in title_low:
            errs.append(f"Nama tempat/instansi spesifik '{ent}' cuma muncul 1x tanpa alasan; pakai sebutan umum")
            break

    # Rule 4: Taruhan personal terhubung A1-3 & larang taruhan tempelan (pasal fiktif / hukuman fisik acak / ujian polisi)
    prem_title_low = f"{source_title} {source_premise}".lower()
    absurd_stakes = re.search(
        r"\b(?:ujian\s+kepolisian|tes\s+cpns|ujian\s+dinas|tilang\s+sim|"
        r"pasal\s+(?:\d+|fiktif)|hukuman\s+(?:cambuk|fisik)|denda\s+pidana)\b",
        vo_all,
    )
    if absurd_stakes and absurd_stakes.group(0) not in prem_title_low:
        errs.append(f"Taruhan tempelan/acak tidak masuk akal ('{absurd_stakes.group(0)}'); harus kehilangan hal di Adegan 1-3")
    if len(vo_list) >= 6:
        early_anchor_kws = extract_content_keywords(" ".join(vo_list[:3]), max_keywords=8)
        later_vo = " ".join(vo_list[3:]).lower()
        if len(early_anchor_kws) >= 3 and not any(keyword_in_text(k, later_vo) for k in early_anchor_kws):
            errs.append("Taruhan tidak terhubung dengan tempat/orang/benda yang dikenalkan di Adegan 1-3")

    # Rule #17 (Cooldown 14 hari): blokir frasa berulang lintas batch (mis. 'polisi bangka belitung', 'cahaya emas tipis', 'frekuensi radio')
    active_cd = [str(p).strip().lower() for p in (cooldown_details if cooldown_details is not None else DEFAULT_COOLDOWN_DETAIL_PHRASES) if str(p).strip()]
    vp_blob = " ".join(str(sc.get("visual_prompt") or "") for sc in scenes_raw if isinstance(sc, dict)).lower()
    full_check_blob = f"{source_title.lower()} {vo_all} {vp_blob}"
    for cd_phrase in active_cd:
        if cd_phrase in full_check_blob and cd_phrase not in prem_title_low:
            errs.append(f"Detail dalam cooldown 14 hari terulang ('{cd_phrase}'); ganti detail segar baru")
            break

    # Up-level #2 (Mau dibayar di ending) & #5 (Twist seed ditanam Adegan 2-4) & #3 (Pilihan sulit) & #6 (Skala emosi bertahap)
    bp_dict = data.get("story_blueprint") if isinstance(data.get("story_blueprint"), dict) else {}
    bp_compact = data.get("bp") or data.get("blueprint") or {}
    if not isinstance(bp_compact, dict):
        bp_compact = {}
    want_str = str(
        (bp_dict.get("protagonist_profile") or {}).get("want")
        or bp_compact.get("want")
        or ""
    ).strip()
    if want_str and len(vo_list) >= 4:
        want_kws = extract_content_keywords(want_str, max_keywords=5)
        end_window_want = " ".join(vo_list[-3:]).lower()
        if want_kws and not any(keyword_in_text(k, end_window_want) for k in want_kws):
            errs.append(f"Mau tokoh ('{want_str}') belum dijawab/dibayar di 2-3 adegan terakhir")

    twist_str = str(
        bp_dict.get("twist_seed")
        or bp_compact.get("twist_seed")
        or (((bp_dict.get("ending_secret") or {}).get("planted_clues") or [""])[0] if isinstance((bp_dict.get("ending_secret") or {}).get("planted_clues"), list) else "")
        or ((bp_compact.get("clues") or [""])[0] if isinstance(bp_compact.get("clues"), list) else "")
    ).strip()
    if twist_str and len(vo_list) >= 6:
        # Abaikan awalan label 'A2:' / 'Adegan 2:'
        twist_clean = re.sub(r"^(?:adegan\s*\d+|a\d+)\s*:\s*", "", twist_str, flags=re.IGNORECASE).strip()
        twist_kws = extract_content_keywords(twist_clean, max_keywords=5)
        early_seed_win = " ".join(vo_list[1:4]).lower()
        if twist_kws and not any(keyword_in_text(k, early_seed_win) for k in twist_kws):
            errs.append(f"Twist seed ('{twist_clean}') belum ditanam di Adegan 2-4")

    if len(vo_list) >= 6:
        mid_choice_vo = " ".join(vo_list[3:-1]).lower()
        if not any(cw in mid_choice_vo for cw in ("pilih", "memilih", "antara", "atau", "korban", "tukar", "demi")):
            errs.append("Pilihan sulit belum terlihat; tokoh harus memilih antara 2 hal berharga sebelum klimaks")

    if len(vo_list) >= 4:
        early_scale = " ".join(vo_list[:3]).lower()
        if re.search(
            r"\b(?:(?:\d+(?:\.\d+)?|(?:se)?(?:satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan|sepuluh|seribu|sejuta|puluhan|ratusan|ribuan|jutaan))\s*(?:ribu|juta)?)\s+(?:orang|warga|korban|manusia|penduduk)\b",
            early_scale,
        ) and re.search(r"\b(?:ribu|juta|ribuan|jutaan)\b", early_scale):
            errs.append("Skala emosi langsung meloncat ke ribuan publik di Adegan 1-3; naikkan bertahap dari pribadi/orang dekat")

    # Up-level #7 (Kalimat VO <=14 kata & <=2 koma) & #11 (Suara tokoh konsisten)
    for sc_i, sc_txt in enumerate(vo_list, start=1):
        sents = [s.strip() for s in re.split(r"[.!?]+", sc_txt) if s.strip()]
        hit_len, hit_comma = False, False
        for sent in sents:
            w_cnt = len(sent.split())
            if (not hit_len) and w_cnt > 14:
                errs.append(f"Kalimat VO Adegan {sc_i} terlalu panjang ({w_cnt} > 14 kata): \"{sent[:48]}...\"")
                hit_len = True
            if (not hit_comma) and sent.count(",") > 2:
                errs.append(f"Kalimat VO Adegan {sc_i} bertumpuk koma (>2 koma): \"{sent[:48]}...\"")
                hit_comma = True

    if (not is_series) and story_format == "narrator_third":
        outer_nar = re.sub(r"'[^']*'|\"[^\"]*\"", " ", vo_all)
        if re.search(r"\b(gue|aku|lu)\b", outer_nar):
            errs.append("Naskah Narator orang ketiga mencampur kata ganti 'gue'/'aku'/'lu'")
    else:
        outer_pov = re.sub(r"'[^']*'|\"[^\"]*\"", " ", vo_all)
        has_gue = bool(re.search(r"\b(?:gue|lu)\b", outer_pov))
        has_aku_saya = bool(re.search(r"\b(?:aku|saya)\b", outer_pov))
        if has_gue and has_aku_saya:
            errs.append("Suara tokoh campur antara 'gue/lu' dan 'aku/saya' dalam satu naskah; pilih satu POV konsisten")

    # Up-level #12 (Emosi berbeda antar adegan & larang 3 adegan tegang beruntun)
    emos = [
        str(sc.get("emo") or sc.get("emotion") or "").strip().lower()
        for sc in scenes_raw if isinstance(sc, dict) and (sc.get("emo") or sc.get("emotion"))
    ]
    if len(emos) >= 4:
        for ei in range(1, len(emos)):
            if emos[ei] == emos[ei - 1]:
                errs.append(f"Emosi adegan {ei} dan {ei + 1} sama berturut ('{emos[ei]}'); wajib ubah emosi tiap adegan")
                break
        _TENSE_EMOS = {"tegang", "takut", "kaget", "marah", "waspada"}
        for ei in range(2, len(emos)):
            if emos[ei] in _TENSE_EMOS and emos[ei - 1] in _TENSE_EMOS and emos[ei - 2] in _TENSE_EMOS:
                errs.append("Tiga adegan tegang beruntun tanpa jeda emosi lega/haru/penasaran")
                break

    # Up-level #14 (Background spesifik cerita, larang kafe/hologram generik di cerita non-sci-fi/non-kafe & larang loc sama >=3x)
    locs = [str(sc.get("loc") or sc.get("loc_en") or "").strip().lower() for sc in scenes_raw if isinstance(sc, dict) and (sc.get("loc") or sc.get("loc_en"))]
    if locs:
        loc_counts = {}
        for lval in locs:
            loc_counts[lval] = loc_counts.get(lval, 0) + 1
        if any(cnt >= 3 for cnt in loc_counts.values()):
            errs.append("Background/lokasi (`loc`) berulang sama >=3 adegan; beri latar spesifik per adegan")
        is_tech_or_cafe = bool(re.search(r"\b(?:kafe|cafe|hologram|futuristik|aplikasi|cyber|digital|ai)\b", prem_title_low))
        if not is_tech_or_cafe and any(("hologram" in lv or "cyber cafe" in lv or "futuristic cafe" in lv) for lv in locs):
            errs.append("Background memakai latar generik kafe/hologram yang tidak cocok dengan cerita")

    # Rule 5 & Rule 6: Payoff berbayar & Penutup standalone wajib 2 lapis (debat A/B spesifik + janji jam sepuluh)
    if (not is_series) and len(vo_list) >= 4:
        ending_win = " ".join(vo_list[-3:]).lower()
        _PAYOFF_COST = (
            "kehilangan", "hilang", "korban", "mengorbankan", "bayar", "membayar", "harga",
            "terhapus", "retak", "rusak", "pergi", "ditukar", "meninggalkan", "luka", "hancur",
            "tak lagi", "lenyap", "melepas", "tukar", "hangus", "pecah", "selamanya",
            "sepi", "kosong", "merelakan", "terputus", "memudar", "menyerahkan", "mengunci",
            "tutup", "padam", "berakhir", "denda", "utang", "rugi",
        )
        has_free_offswitch = bool(re.search(r"\btinggal\s+(?:mematikan|matikan|mencabut|cabut|hapus|pencet)\b", ending_win))
        has_cost = any(cw in ending_win for cw in _PAYOFF_COST)
        if has_free_offswitch and not has_cost:
            errs.append("Payoff standalone terlalu mudah/gratis ('tinggal mematikan'); tokoh harus membayar harga nyata")
        elif enforce_structural_fields and not has_cost:
            errs.append("Payoff standalone belum menunjukkan harga/kehilangan nyata yang dibayar tokoh")

        last_clean = vo_list[-1]
        last_low = last_clean.lower()
        has_yes_no_filler = bool(re.search(
            r"\b(?:mau\s+(?:gue|aku|kami)\s+bocor|setuju\s+(?:nggak|tidak)|benarkah|bener\s+nggak|gimana\s+menurut\s+kalian|bagaimana\s+menurut\s+kalian)\b",
            last_low,
        ))
        has_ab_q = ("?" in last_clean) and (not has_yes_no_filler) and any(k in last_low for k in ("atau", "pilih", "antara"))
        has_10pm = any(tok in last_low for tok in ("jam sepuluh", "pukul sepuluh", "22.00"))
        if not (has_ab_q and has_10pm):
            errs.append("Penutup standalone wajib 2 lapis: pertanyaan komentar A/B ('Lu pilih X atau Y?') + janji besok jam sepuluh")

    # 1. Blokir pengulangan >=2 klaster motif dari 8 kiriman terakhir (ganti daftar 3 frasa literal lama)
    cand_motifs = extract_concept_motifs(vo_all)
    if cand_motifs and (recent_titles or recent_fingerprints):
        hist_motifs = set()
        for t in (recent_titles or [])[-8:]:
            hist_motifs.update(extract_concept_motifs(str(t)))
        for fp_item in (recent_fingerprints or [])[-8:]:
            if isinstance(fp_item, dict):
                if is_series and part_number > 1 and fp_item.get("idea_id", "").startswith(series_id):
                    continue
                hist_motifs.update(extract_concept_motifs(str(fp_item.get("title", ""))))
        shared = cand_motifs & hist_motifs
        if len(shared) >= 2:
            errs.append(f"terdeteksi pengulangan >=2 klaster motif lama: {', '.join(sorted(shared))}")

    # 2. Blokir sidik jari kerangka VO yang sama (similarity >= 0.6 terhadap 12 terakhir)
    fp = extract_story_fingerprint(vo_all, pacing_map=data.get("pacing_map"))
    for prev in (recent_fingerprints or [])[-12:]:
        if not isinstance(prev, dict) or not isinstance(prev.get("fingerprint"), dict):
            continue
        if is_series and part_number > 1 and str(prev.get("idea_id", "")).startswith(series_id):
            continue
        sim = fingerprint_similarity(fp, prev["fingerprint"])
        if sim >= 0.6:
            errs.append(f"sidik jari kerangka cerita terlalu mirip '{prev.get('title', 'cerita lama')}' (similarity={sim:.2f})")
            break

    # 3. Title & Premise coverage in VO
    title_kws = extract_content_keywords(source_title, max_keywords=6)
    if len(title_kws) >= 2:
        missing_t = [k for k in title_kws if not keyword_in_text(k, vo_all)]
        if len(missing_t) >= 2 and len(title_kws) - len(missing_t) < 2:
            errs.append(f"judul tidak ditepati VO (hilang kata kunci: {missing_t})")
    prem_kws = extract_content_keywords(source_premise, max_keywords=8)
    if len(prem_kws) >= 3:
        missing_p = [k for k in prem_kws if not keyword_in_text(k, vo_all)]
        if len(missing_p) >= 2 and (len(prem_kws) - len(missing_p)) < 2:
            errs.append(f"premis tidak ditepati VO (hilang kata kunci: {missing_p[:4]})")

    # 4. Part 1 serial setup rule (Storycraft §4)
    if is_series and part_number == 1 and vo_list:
        first_low = vo_list[0].lower()
        if first_low.startswith("melanjutkan") or "detik tadi" in first_low:
            errs.append("Part 1 serial tidak boleh dibuka dengan 'Melanjutkan detik tadi' — wajib setup dunia & premis")

    # 5. Validasi struktur keras voice_cast / karakter (pacing_map, spotlight, & emosi sinonim dinormalisasi otomatis)
    if enforce_structural_fields:
        vcast = data.get("voice_cast")
        vsegs = data.get("vo_segments")
        if isinstance(vsegs, list) and vsegs:
            speakers = {str(s.get("speaker", "narator")).strip().lower() for s in vsegs if isinstance(s, dict)}
            if len(speakers) > 3:
                errs.append(f"terlalu banyak suara ({len(speakers)} > maks 3 per video)")
            if isinstance(vcast, dict) and vcast:
                cast_keys = {k.lower() for k in vcast.keys()} | {"narator"}
                unknown = [sp for sp in speakers if sp not in cast_keys]
                if unknown:
                    errs.append(f"speaker di luar voice_cast: {unknown}")
            for seg in vsegs:
                if not isinstance(seg, dict):
                    continue
                em = str(seg.get("emotion", "")).strip().lower()
                if em and em not in VO_EMOTION_RECIPES:
                    seg["emotion"] = _normalize_std_emotion(em, fallback="netral")

        # 6. Validasi rotasi tokoh, karakter terlarang, & sinkronisasi tokoh VO=visual (§5, §7 & Rule #7)
        cs_val = str(data.get("character_sheet") or "").strip()
        if cs_val:
            rot_issues = validate_character_rotation(
                cs_val,
                recent_visual_fps=recent_visual_fps,
                is_series=is_series,
                series_id=series_id,
            )
            if rot_issues:
                errs.extend(rot_issues[:2])

        lead_check = (str(expected_protagonist or "").split("(")[0].strip() or (cs_val.split(",")[0].strip() if cs_val else "")).strip()
        if lead_check:
            lead_first = re.sub(r"[^a-zA-Z]", "", lead_check.split()[0]).lower()
            if lead_first and len(lead_first) >= 3:
                if cs_val and lead_first not in cs_val.lower():
                    errs.append(f"Tokoh utama VO ('{lead_check}') berbeda dengan character_sheet ('{cs_val[:40]}')")
                m_intro = re.search(r"\bnamaku\s+([A-Z][a-z]{2,})\b", " ".join(vo_list[:3]))
                if m_intro and m_intro.group(1).lower() != lead_first:
                    errs.append(f"Tokoh VO ('{m_intro.group(1)}') berbeda dengan tokoh visual ('{lead_check}')")
                vp_scenes = [str(sc.get("visual_prompt") or "") for sc in scenes_raw if isinstance(sc, dict) and sc.get("visual_prompt")]
                if len(vp_scenes) >= 4:
                    lead_vp_hits = sum(1 for vp in vp_scenes if lead_first in vp.lower())
                    if lead_vp_hits <= len(vp_scenes) // 2:
                        errs.append(f"Tokoh VO ('{lead_check}') tidak konsisten muncul di mayoritas visual_prompt ({lead_vp_hits}/{len(vp_scenes)})")

        if supporting_names:
            for s_idx, sc in enumerate(scenes_raw, start=1):
                if not isinstance(sc, dict):
                    continue
                vp_s = str(sc.get("visual_prompt") or "").lower()
                vo_s = strip_speech_markers(str(sc.get("vo_cues") or sc.get("voiceover") or sc.get("vo") or "")).lower()
                if not vp_s:
                    continue
                for sup in supporting_names:
                    sup_tok = re.sub(r"[^a-z]", "", sup.lower().split()[0])
                    if len(sup_tok) >= 3 and re.search(rf"\b{re.escape(sup_tok)}\b", vp_s) and not re.search(rf"\b{re.escape(sup_tok)}\b", vo_s):
                        errs.append(f"Tokoh pendukung '{sup}' muncul di visual Adegan {s_idx} padahal tidak disebut di VO adegan itu")
                        break

    return errs




def build_mini_arc_compilation(parts: list, series_state: dict) -> dict:
    """Bangun paket Kompilasi Long-Form dari 3 Part Mini-Arc (§10D)."""
    raw_title = str((series_state or {}).get("title") or "Mini-Arc Misteri").split(":", 1)[0].strip()
    niche = str((series_state or {}).get("niche") or "Misteri Fantasi").strip()
    premise_hook = str((series_state or {}).get("premise_hook") or "").strip()

    longform_title = f"{raw_title} — Cerita Lengkap"
    p1 = parts[0] if len(parts) > 0 else {}
    p2 = parts[1] if len(parts) > 1 else {}
    p3 = parts[2] if len(parts) > 2 else {}

    def _lead_from(p: dict) -> str:
        cs = str(p.get("character_sheet") or "Tokoh utama").split(",")[0].strip()
        return cs.split("(")[0].strip() or "tokoh utama"

    lead = _lead_from(p1)
    bridge_1_2 = (
        f"Setelah nama {lead} tercatat sejak tiga tahun silam, bahaya baru {raw_title} langsung memburu tepat di depan pintu."
    )
    bridge_2_3 = (
        "Begitu suara asing di balik interkom membuka identitas aslinya, malam itu hanya tersisa satu konfrontasi terakhir."
    )

    def _fmt_ts(sec: float) -> str:
        t = max(0, int(round(sec)))
        return f"{t // 60:02d}:{t % 60:02d}"

    d1 = float(p1.get("total_duration") or sum(float(x.get("est_sec", 0) or 0) for x in (p1.get("pacing_map") or [])) or 65.0)
    d2 = float(p2.get("total_duration") or sum(float(x.get("est_sec", 0) or 0) for x in (p2.get("pacing_map") or [])) or 65.0)
    d3 = float(p3.get("total_duration") or sum(float(x.get("est_sec", 0) or 0) for x in (p3.get("pacing_map") or [])) or 65.0)
    bridge_sec = 6.0

    ch1_ts = "00:00"
    ch2_ts = _fmt_ts(d1 + bridge_sec)
    ch3_ts = _fmt_ts(d1 + bridge_sec + d2 + bridge_sec)
    est_total = round(d1 + d2 + d3 + (2 * bridge_sec), 1)

    chapters = [
        {"time": ch1_ts, "label": f"Part 1 — {p1.get('episode_title') or 'Awal Kejanggalan'}"},
        {"time": ch2_ts, "label": f"Part 2 — {p2.get('episode_title') or 'Eskalasi & Harga Naik'}"},
        {"time": ch3_ts, "label": f"Part 3 — {p3.get('episode_title') or 'Konfrontasi & Jawaban Akhir'}"},
    ]

    p1_prem = str(p1.get("premise") or premise_hook or raw_title).strip().rstrip(".")
    description = (
        f"{p1_prem}. Saksikan kisah lengkap 3 babak '{raw_title}' dari insiden pertama hingga konfrontasi penentu tanpa potongan.\n"
        f"{CHANNEL_DESCRIPTION_PROMISE}\n"
        f"Playlist Mini-Arc ({niche}): [ISI LINK PLAYLIST MINI-ARC]"
    )

    # Thumbnail 16:9: konflik utama, teks <=4 kata, tidak mengulang judul
    thumb_words = [w for w in extract_content_keywords(raw_title, max_keywords=2)]
    overlay_text = "HARGA SATU KEBOHONGAN" if any(k in raw_title.lower() for k in ("bohong", "jujur")) else "ATURAN JAM SEPULUH"
    if len(overlay_text.split()) > 4:
        overlay_text = " ".join(overlay_text.split()[:4])

    thumbnail_16_9 = {
        "visual_concept": (
            f"Horizontal 16:9 dramatic key art of {lead} split between glowing crimson anomaly of {raw_title} "
            f"and shadowy ticking corridor, bold face emotion illuminated by stark 4:1 side key light."
        ),
        "overlay_text": overlay_text,
        "anti_repeat_note": f"Teks thumbnail '{overlay_text}' ({len(overlay_text.split())} kata <= 4 kata) tidak mengulang kata judul '{raw_title}'.",
    }

    render_note = (
        "Adegan dirender vertikal 9:16 seperti biasa untuk Shorts Part 1-3; kompilasi panjang (±3-4 menit) diuji apa adanya dulu "
        "(mayoritas penonton mobile). Hanya render ulang 16:9 horizontal jika analitik kompilasi membuktikan retensi long-form tinggi."
    )

    return {
        "arc_id": str((series_state or {}).get("series_id") or p1.get("series_id") or "mini_arc"),
        "series_title": raw_title,
        "niche": niche,
        "longform_title": longform_title,
        "bridges": [
            {"from_part": 1, "to_part": 2, "est_sec": bridge_sec, "vo": bridge_1_2},
            {"from_part": 2, "to_part": 3, "est_sec": bridge_sec, "vo": bridge_2_3},
        ],
        "chapters": chapters,
        "description": description,
        "thumbnail_16_9": thumbnail_16_9,
        "render_note": render_note,
        "estimated_total_sec": est_total,
        "part_titles": [p.get("title", "") for p in parts],
    }


