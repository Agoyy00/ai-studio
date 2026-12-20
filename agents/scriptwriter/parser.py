import re
from config import CHANNEL_DESCRIPTION_PROMISE
from agents.history_manager import (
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
) -> list:
    """Validator cerita + anti-klise berbasis klaster motif, sidik jari VO, premise/title coverage, dan setup Part 1."""
    errs = []
    if not isinstance(data, dict):
        return ["output JSON tidak valid"]
    scenes_raw = data.get("scenes") or []
    eff_min_scenes = max(8, min_scenes - 1)
    if len(scenes_raw) < eff_min_scenes:
        return [f"jumlah adegan kurang dari {eff_min_scenes}"]

    vo_list = [
        strip_speech_markers(str(sc.get("vo_cues") or sc.get("voiceover") or sc.get("vo") or "")).strip()
        for sc in scenes_raw
        if isinstance(sc, dict)
    ]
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

        # 6. Validasi rotasi tokoh & karakter terlarang (§5 & §7 perluasan-character-video)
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


