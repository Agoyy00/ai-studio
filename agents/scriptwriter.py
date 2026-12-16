import re
from config import (
    CHANNEL_DESCRIPTION_PROMISE,
    CINEMATOGRAPHY_STANDARDS,
    DURATION_VARIANTS,
    EXPRESSION_DICTIONARY,
    IN_WORLD_TOMORROW_PROMISES,
    MINI_ARC_DURATION,
    MOOD_PRESETS,
    RECURRING_MOTIFS,
    STANDALONE_FORMAT_NARRATOR,
    STANDALONE_FORMAT_POV,
)
from agents.history_manager import (
    HistoryManager,
    describe_recent_concept_blocks,
    extract_character_names_from_bible,
    extract_concept_motifs,
    extract_content_keywords,
    extract_story_fingerprint,
    extract_visual_fingerprint,
    find_roster_character,
    fingerprint_similarity,
    is_concept_duplicate,
    keyword_in_text,
    pick_rotated_protagonist,
    validate_character_rotation,
)
from agents.llm_client import LLMClient
from agents.voiceover import (
    VO_EMOTION_RECIPES,
    _segment_scene_text,
    apply_planned_sync_timeline,
    compute_segment_prosody,
    normalize_vo_intonation,
    strip_speech_markers,
)


_ENV_MEASURED_PROFILES = {
    "school_aura": ("misteri_malam", "Hologram Cyan (#00E5FF) & Merah Darurat (#FF2A4B)", "85% crisp cyan-gold neon rim light"),
    "school_plaza": ("siang_komedi", "Hologram Merah (-999 #FF2A4B) & Hijau Master (#00E5FF)", "85% bright cyan-emerald rim light"),
    "comedy_chaos": ("siang_komedi", "Kuning/Emas Komedi (#FFD000) & Merah Peringatan (#FF2A4B)", "85% crisp golden rim light"),
    "bedroom_thriller": ("misteri_malam", "Layar Ponsel Cyan (#00E5FF) & Merah Bahaya (#FF2A4B)", "85% cold silver-cyan rim light"),
    "cyber_city": ("misteri_malam", "Hologram Cyan (#00E5FF) & Neon Merah (#FF2A4B)", "85% sharp magenta-cyan neon rim light"),
    "time_freeze": ("siang_komedi", "Emas Waktu (#FFD000) & Es Cyan (#00E5FF)", "85% golden-ice cyan rim light"),
    "twilight_mirror": ("misteri_malam", "Perak Cermin (#00E5FF) & Merah Senja (#FF2A4B)", "85% silver-cyan mirror rim light"),
    "office_warm": ("siang_komedi", "Emas Hangat (#FFD000)", "85% crisp amber gold rim light"),
    "rain_action": ("misteri_malam", "Neon Merah Jam (#FF2A4B) & Cyan Hujan (#00E5FF)", "85% crimson-cyan rain rim light"),
    "suburb_comedy": ("siang_komedi", "Kuning Cerah (#FFD000)", "85% warm sunlit gold rim light"),
    "elevator_horror": ("misteri_malam", "Merah Darurat Lift (#FF2A4B) & Senter Cyan (#00E5FF)", "85% crimson-blue split rim light"),
    "living_room_warm": ("siang_komedi", "Emas Koin (#FFD000) & Riak Cyan (#00E5FF)", "85% golden time-ripple rim light"),
    "cafe_drama": ("siang_komedi", "Hologram Cyan (#00E5FF) & Emas Kafe (#FFD000)", "85% holographic cyan-amber rim light"),
    "dark_box": ("misteri_malam", "Angka Merah Kotak (#FF2A4B) & Bulan Perak (#00E5FF)", "85% crimson-silver moonlit rim light"),
    "storm_lighthouse": ("misteri_malam", "Suar Emas (#FFD000) & Kilat Cyan (#00E5FF)", "85% crisp white-cyan lightning rim light"),
    "vintage_station": ("siang_komedi", "Kuningan Emas Jam (#FFD000)", "85% warm brass gold rim light"),
    "burned_suburb": ("misteri_malam", "Merah Bara (#FF2A4B) & Kabut Cyan (#00E5FF)", "85% pale headlight-cyan rim light"),
    "harbor_sketch": ("misteri_malam", "Perak Dermaga (#00E5FF) & Lentera (#FFD000)", "85% silver-cyan harbor rim light"),
    "tunnel_train": ("misteri_malam", "Indikator Merah Kabin (#FF2A4B) & Cyan (#00E5FF)", "85% crimson-steel cool rim light"),
    "midnight_bakery": ("misteri_malam", "Oven Emas (#FFD000) & Hujan Biru (#00E5FF)", "85% warm amber gold rim light"),
    "museum_lab": ("misteri_malam", "Sinar-X Cyan (#00E5FF) & Emas Arsip (#FFD000)", "85% cold X-ray cyan rim light"),
    "deep_dam": ("misteri_malam", "Oksigen Kritis (#FF2A4B) & Senter Emas (#FFD000)", "85% crisp underwater amber-cyan rim light"),
}

_CAMERA_TECH_SPECS = {
    "wide": ("Eye-Level / Sedikit Low 10 derajat", "24mm Wide", "DoF Blur Latar 15%", "24mm wide lens, subtle 10 deg low-eye angle", "15% gentle background depth blur"),
    "tracking": ("Eye-Level Dinamis 3/4", "35mm Medium", "DoF Blur Latar 18%", "35mm cinematic lens, dynamic three-quarter tracking angle", "18% subtle motion depth blur"),
    "over_shoulder": ("Over-Shoulder 3/4", "50mm Standard", "DoF Blur Latar 22%", "50mm lens, over-the-shoulder three-quarter angle", "22% shallow background depth blur"),
    "close_up": ("Eye-Level Angled 3/4", "85mm Portrait", "DoF Blur Latar 32%", "85mm portrait lens, tight angled three-quarter close-up", "32% shallow depth of field background blur"),
    "low_angle": ("Low Angle 20 derajat", "28mm Dramatic", "DoF Blur Latar 16%", "28mm dramatic low-angle tilted upward 20 deg", "16% atmospheric background depth blur"),
    "high_angle": ("High Angle 25 derajat", "28mm Oblique", "DoF Blur Latar 16%", "28mm high-angle oblique tilted downward 25 deg", "16% downward corner falloff blur"),
    "two_shot": ("Eye-Level Counter 3/4", "50mm Dialogue", "DoF Blur Latar 22%", "50mm lens, counter three-quarter dialogue framing", "22% shallow background separation"),
    "dutch_angle": ("Dutch Tilt 14 derajat", "35mm Tension", "DoF Blur Latar 28%", "35mm lens, 14 deg dutch-tilt tension angle", "28% background bokeh blur"),
    "ultra_close_up": ("Ultra Close-Up Eye/Iris Lock", "85mm Macro", "DoF Blur Latar 38%", "85mm macro portrait lens, eye-level iris lock", "38% deep bokeh background blur"),
    "medium": ("Eye-Level 3/4", "50mm Natural", "DoF Blur Latar 18%", "50mm lens, balanced three-quarter medium angle", "18% soft background separation"),
}

_CAMERA_MOTION_MAP = {
    "wide": "Diam stabil 0.8s membangun skala ruang, lalu slow lateral pan halus (Ease-in/out).",
    "tracking": "Tracking menyamping/mundur mulus mengikuti langkah 3/4 tokoh (Ease-in/out).",
    "over_shoulder": "Rack focus 0.7s dari bahu foreground menuju titik fokus objek utama (Ease-in/out).",
    "close_up": "Slow push-in 12% mendekati garis mata lalu berhenti mendadak hold 0.3s (Ease-in/out).",
    "low_angle": "Statik mendongak stabil lalu micro tilt-up tipis menonjolkan dominasi/ketegangan (Ease-in/out).",
    "high_angle": "Slow crane-down pelan menekan ruang sekitar sehingga karakter tampak terpojok (Ease-in/out).",
    "two_shot": "Counter-dolly halus membingkai dua karakter berganti fokus antar tatapan (Ease-in/out).",
    "dutch_angle": "Subtle handheld micro-shake ringan diikuti snap push-in 8% di ketukan emosi (Ease-in/out).",
    "ultra_close_up": "Fast crash-push 18% mengunci pupil mata lalu freeze hold 0.3s sebelum cut (Ease-out).",
    "medium": "Floating subtle drift ringan lalu settle stabil saat gestur tangan berayun (Ease-in/out).",
}

_SCI_FI_DIEGETIC_ENVS = {
    "school_aura", "school_plaza", "cyber_city", "time_freeze", "cafe_drama", "dark_box",
}

_DIEGETIC_UI_RULES = (
    (("angka", "skor", "minus", "persen", "seratus", "sembilan", "miliar", "kode"), "Holografik angka/skor digital melayang langsung di atas kepala atau objek saat angka disebut."),
    (("hologram", "peta", "radar", "scanner", "layar", "pesan", "chat", "notif"), "Antarmuka UI holografik glowing menyala di udara memantulkan cahaya ke wajah tokoh."),
    (("aura", "energi", "cahaya", "pusaran", "kristal", "simbol"), "Partikel cahaya & lingkaran energi diegetic menyala dinamis merespons gerakan tangan."),
    (("sinyal", "telepati", "pikiran", "frekuensi"), "Gelombang riak sinyal visual tipis berdenyut keluar dari sumber suara di ruang 3D."),
    (("jam", "detik", "waktu", "menit", "membeku", "koin"), "Distorsi riak waktu & jejak partikel jam transparan melayang sebentar di sekitar tokoh."),
)

_CLASSIC_ATMOSPHERE_RULES = (
    (("ombak", "badai", "hujan", "laut", "karang", "air", "waduk"), "Bias cahaya lampu & cipratan air kabut dingin menyapu permukaan basah secara realistis."),
    (("petir", "kilat", "senter", "lampu", "lentera", "obor", "sorot", "api"), "Pendar sinar volumetrik membelah kabut tipis dan memantulkan siluet benda di latar."),
    (("catatan", "buku", "peta", "sketsa", "lukisan", "foto", "surat", "kertas", "berkas"), "Sorot fokus hangat pada tekstur kertas/cat tua dengan partikel debu berterbangan."),
    (("kereta", "terowongan", "rel", "motor", "stasiun", "mesin", "tuas", "rantai"), "Getaran mekanis logam, kilau indikator kabin, dan jejak asap/uap tipis realistis."),
    (("cermin", "kaca", "bayangan", "pintu", "ventilasi", "kotak", "roti", "kopi"), "Refleksi cahaya tajam di kaca atau kepulan uap dengan kontak bayangan pekat."),
)

_SFX_KEYWORD_RULES = (
    (("pintu", "gerbang", "brankas"), "Suara engsel pintu/besi berderit pelan disusul bunyi tutup berat (creak & thud)."),
    (("kunci", "tombol", "sensor", "scanner", "klik"), "Klik mekanis tombol/kunci tajam diikuti dengung aktivasi sistem."),
    (("lari", "langkah", "kejar", "berjalan", "sprinting"), "Ketukan langkah kaki ritmis cepat di lantai lembap (footsteps)."),
    (("ponsel", "chat", "notif", "alarm", "sirene", "telepon", "bel", "telegram"), "Dengung getar notifikasi dingin atau nada alarm bahaya meninggi."),
    (("meledak", "petir", "laser", "energi", "pusaran", "api", "kilatan", "ledakan"), "Low-frequency energy burst, sub-bass punch, dan whoosh energi kuat."),
    (("jam", "detik", "waktu", "cegukan", "roda"), "Detak jarum jam mekanis tajam memelan saat ketegangan memuncak."),
    (("hujan", "badai", "ombak", "angin", "air", "waduk", "karang", "laut"), "Gemuruh hujan deras, ombak/angin atmosferik, dan percikan air nyata."),
    (("kaca", "retak", "pecah", "cermin", "kanvas", "lonceng"), "Suara retakan kaca/benturan gema tajam menggema di ruang sekitar."),
)


def _has_any_word(text: str, words: tuple) -> bool:
    if not words:
        return False
    pat = r"\b(?:" + "|".join(re.escape(w) for w in words) + r")\b"
    return bool(re.search(pat, text))


def _detect_expr_pair(vo_clean: str, idx: int, total_scenes: int) -> tuple:
    """Pilih sepasang ekspresi standar yang kontras antar awal vs akhir adegan agar akting tidak statis."""
    low = vo_clean.lower()

    def _pick_expr(text_slice: str, fallback: str) -> str:
        if any(k in text_slice for k in ("nyengir", "senyum", "tersenyum", "ketawa", "tertawa", "sombong", "santainya", "cheering", "pamer")):
            return "SMIRK"
        if any(k in text_slice for k in ("panik", "lari", "kabur", "gemetar", "terdesak", "napas", "menjerit", "takut")):
            return "PANIC"
        if any(k in text_slice for k in ("ternyata", "sadar", "fakta", "terungkap", "menyadari", "barusan", "pahami")):
            return "REALIZATION"
        if any(k in text_slice for k in ("kaget", "melotot", "copot", "beku", "meledak", "pecah", "gila", "mustahil", "shock", "hancur")):
            return "SHOCK"
        if any(k in text_slice for k in ("curiga", "mengintip", "pelan", "meraba", "bisikan", "aneh", "diam-diam", "menoleh")):
            return "SUSPICIOUS"
        return fallback

    mid = len(low) // 2
    first_expr = _pick_expr(low[:mid], "SUSPICIOUS" if idx > 0 else "SHOCK")
    second_default = "REALIZATION" if idx >= total_scenes - 2 else ("SHOCK" if first_expr == "SUSPICIOUS" else "FOCUS")
    second_expr = _pick_expr(low[mid:], second_default)

    if second_expr == first_expr:
        contrast_map = {
            "SHOCK": "PANIC",
            "SMIRK": "FOCUS",
            "SUSPICIOUS": "SHOCK",
            "PANIC": "FOCUS",
            "FOCUS": "REALIZATION" if idx >= total_scenes - 3 else "SHOCK",
            "REALIZATION": "FOCUS",
        }
        second_expr = contrast_map.get(first_expr, "SHOCK")
    return first_expr, second_expr


def _inject_inline_cues(
    vo_clean: str,
    expr1: str,
    expr2: str,
    pose_expr: str,
    clauses: list = None,
) -> str:
    """Sisipkan [CUE] aksi, ekspresi, dan pengunci jeda pada tiap ketukan gerakan VO."""
    if "[CUE" in vo_clean:
        return vo_clean

    d1 = EXPRESSION_DICTIONARY[expr1]
    d2 = EXPRESSION_DICTIONARY[expr2]
    pose_sentence = pose_expr.strip().rstrip(".!?")

    # Jika terdeteksi >= 2 ketukan gerakan nyata, sisipkan [CUE] langsung ke vo_clean tanpa menghilangkan '...' atau '—'
    if clauses and len(clauses) >= 2:
        out_chunks = []
        scan_pos = 0
        n_cl = len(clauses)
        for c_i, cl in enumerate(clauses):
            c_txt = str(cl.get("text", "")).strip()
            p_after = float(cl.get("pause_after", 0.0))
            is_last_c = c_i == n_cl - 1
            if not c_txt:
                continue

            if c_i == 0:
                delay_note = f" Jeda gerak {p_after:.2f}s menyamai VO." if p_after >= 0.05 and not is_last_c else ""
                cue_body = (
                    f"[CUE 1: EXPR: {expr1}, karakter bergerak {pose_sentence} sambil menampilkan "
                    f"{d1['eyes_brows'].rstrip('.').lower()}.{delay_note}]"
                )
            elif is_last_c:
                cue_body = (
                    f"[CUE {c_i + 1}: EXPR: {expr2}, {d2['eyes_brows'].rstrip('.')} "
                    f"dan {d2['head_hands'].rstrip('.').lower()}.]"
                )
            else:
                delay_note = f" Tahan pose dan ekspresi {p_after:.2f}s tepat menyamai jeda VO." if p_after >= 0.05 else ""
                cue_body = (
                    f"[CUE {c_i + 1}: EXPR: FOCUS, transisi gerakan selaras ketukan ke-{c_i + 1} "
                    f"dengan fokus pandangan mengunci objek.{delay_note}]"
                )

            anchor = c_txt.rstrip(".!?,;: ")
            found = vo_clean.find(anchor, scan_pos) if anchor else -1
            if found != -1 and not is_last_c:
                end_pos = found + len(anchor)
                # Ikutsertakan tanda baca asli setelah klausa ('...', '—', ',') agar jeda VO asli utuh
                m_punct = re.match(r"^(?:\s*(?:\.{3}|—)|[,;:])", vo_clean[end_pos:])
                if m_punct:
                    end_pos += m_punct.end()
                out_chunks.append(vo_clean[scan_pos:end_pos].rstrip())
                out_chunks.append(cue_body)
                scan_pos = end_pos
                while scan_pos < len(vo_clean) and vo_clean[scan_pos] == " ":
                    scan_pos += 1
            elif is_last_c:
                rest = vo_clean[scan_pos:].strip() or c_txt
                tail_m = re.search(r"([.!?]+['\"]?)$", rest)
                if tail_m:
                    body_no_p = rest[: tail_m.start()].rstrip()
                    punct = tail_m.group(1)
                    out_chunks.append(f"{body_no_p} {cue_body}{punct}")
                else:
                    out_chunks.append(f"{rest} {cue_body}.")
                scan_pos = len(vo_clean)
        if out_chunks and scan_pos >= len(vo_clean):
            return " ".join(part for part in out_chunks if part)

    cue1_body = f"EXPR: {expr1}, karakter bergerak {pose_sentence} sambil menampilkan {d1['eyes_brows'].rstrip('.').lower()}."
    cue2_body = f"EXPR: {expr2}, {d2['eyes_brows'].rstrip('.')} dan {d2['head_hands'].rstrip('.').lower()}."

    # Cari titik belah kalimat paling natural untuk CUE 1: '.', '...', '—', ': ', atau koma tengah
    split_match = re.search(r"(\.{3}|—|[.!?](?=\s+[A-Za-z0-9'])|:\s+(?=\S)|,\s+(?=(?:tapi|namun|tetapi|lalu|terus|kemudian|saat|sampai|sedangkan|sebelum|malah|padahal)\b))", vo_clean, flags=re.IGNORECASE)
    if split_match:
        pos = split_match.start()
        if split_match.group(1).startswith(","):
            part1 = vo_clean[:pos].rstrip()
            part2 = vo_clean[pos:].lstrip()
        else:
            end_pos = split_match.end()
            part1 = vo_clean[:pos + len(split_match.group(1))].rstrip()
            part2 = vo_clean[end_pos:].lstrip()
    else:
        words = vo_clean.split()
        cut = max(3, len(words) // 2)
        part1 = " ".join(words[:cut])
        part2 = " ".join(words[cut:])

    tail_m = re.search(r"([.!?]+['\"]?)$", part2)
    if tail_m:
        p2_body = part2[: tail_m.start()].rstrip()
        p2_punct = tail_m.group(1)
        return f"{part1} [CUE 1: {cue1_body}] {p2_body} [CUE 2: {cue2_body}]{p2_punct}"
    return f"{part1} [CUE 1: {cue1_body}] {part2} [CUE 2: {cue2_body}]."


def _shot_family_key(shot_text: str) -> str:
    low = shot_text.lower()
    for fam in ("ultra close-up", "over-the-shoulder", "low-angle", "high-angle", "dutch-angle", "tracking", "two-shot", "close-up", "wide"):
        if fam in low:
            if fam == "ultra close-up":
                return "ultra_close_up"
            if fam == "over-the-shoulder":
                return "over_shoulder"
            if fam == "low-angle":
                return "low_angle"
            if fam == "high-angle":
                return "high_angle"
            if fam == "dutch-angle":
                return "dutch_angle"
            if fam == "two-shot":
                return "two_shot"
            if fam == "close-up":
                return "close_up"
            return fam
    return "medium"


def _resolve_measured_scene_specs(
    env_key: str,
    shot: str,
    vo_clean: str,
    lighting: str,
    texture_env: str,
    idx: int,
    total_scenes: int,
) -> dict:
    """Turunkan standar terukur 60-30-10, kecerahan HP 50%, bayangan, roughness & DoF ke setiap adegan."""
    mood_key, accent_label, accent_en = _ENV_MEASURED_PROFILES.get(
        env_key,
        ("misteri_malam", "Cyan (#00E5FF) & Merah (#FF2A4B)", "85% crisp accent rim light"),
    )
    mood = MOOD_PRESETS[mood_key]
    fam = _shot_family_key(shot)
    angle_id, lens_id, dof_id, lens_angle_en, dof_en = _CAMERA_TECH_SPECS.get(
        fam, _CAMERA_TECH_SPECS["medium"]
    )

    low_vo = vo_clean.lower()
    is_tense = (
        mood_key == "misteri_malam"
        or idx >= total_scenes - 2
        or any(k in low_vo for k in ("panik", "kaget", "tiba-tiba", "mendadak", "ternyata", "rahasia", "meledak", "ancaman", "darurat", "bahaya"))
    )
    face_ratio = "4:1" if is_tense else mood["default_shadow_ratio"]
    ratio_desc_id = "35%-45% soft falloff sisi wajah" if face_ratio == "4:1" else "bayangan lembut satu sisi pipi/leher"

    diegetic_pool = _DIEGETIC_UI_RULES if env_key in _SCI_FI_DIEGETIC_ENVS else _CLASSIC_ATMOSPHERE_RULES
    diegetic_notes = [desc for kws, desc in diegetic_pool if _has_any_word(low_vo, kws)]
    diegetic_id = (
        diegetic_notes[0]
        if diegetic_notes
        else (
            "Kontak bayangan benda tajam dan partikel debu mikro aktif."
            if env_key in _SCI_FI_DIEGETIC_ENVS
            else "Pencahayaan atmosferik realistis dengan kabut tipis dan kontak bayangan tajam."
        )
    )

    env_specs = (
        f"{mood['bg_60']} | {mood['char_30']} | Aksen 10%: {accent_label} | "
        f"Roughness: kain 0.85-0.95 (matte), kulit 0.65-0.75, dinding 0.70-0.85 (noise/bump halus), lantai 0.30-0.45 (semi-reflektif) | "
        f"Depth Fog 14% + floating dust | Diegetic: {diegetic_id}"
    )
    lighting_specs = (
        f"Ambient latar {mood['ambient_range']} | Key light 70% dari samping 45-60 derajat | "
        f"Rim light 85% [{accent_label}] (0% tumpah ke tengah wajah) | Bloom maks 22%"
    )
    shadow_specs = (
        f"Rasio wajah {face_ratio} ({ratio_desc_id}) | Shadow density sudut 80% S-Curve | "
        f"AO contact shadow 72% (sepatu, dagu, saku, sela jari) | Vignette 18% | {dof_id}"
    )
    lighting_props_env = f"{lighting}; Material & Tekstur: {texture_env} | {lighting_specs} | {shadow_specs}"

    peak_cut_indices = {max(2, total_scenes // 2), total_scenes}
    if total_scenes >= 12:
        peak_cut_indices.add(max(3, total_scenes - 3))
    is_punch = (idx in peak_cut_indices) and (
        idx == total_scenes
        or fam in ("dutch_angle", "ultra_close_up", "low_angle", "dynamic")
        or any(k in low_vo for k in ("tiba-tiba", "mendadak", "boom", "meledak", "ternyata", "kaget", "pecah"))
    )
    transition_cut = (
        "Zoom Punch / Whip Pan (perubahan emosi mendadak — 20% aksen)"
        if is_punch
        else "Hard Cut (tepat di jeda napas/titik kalimat — 80% alur)"
    )

    measured_en = (
        f"{mood['bg_tone_en']}, {mood['ambient_en']}, key light 70% at 45-60 deg angle, "
        f"{accent_en} zero spill on center face, {face_ratio} facial soft shadow falloff, "
        f"80% S-curve corner shadow density, 72% AO contact shadows under shoes chin and pocket folds, "
        f"0.85 matte fabric roughness, 0.75 fine textured walls, 0.35 semi-reflective floor, "
        f"14% atmospheric depth fog with floating dust particles, {dof_en}, 22% subtle sharp bloom, 18% corner vignette"
    )

    return {
        "mood_key": mood_key,
        "camera_angle": angle_id,
        "camera_lens": lens_id,
        "lens_angle_en": lens_angle_en,
        "env_specs": env_specs,
        "lighting_specs": lighting_specs,
        "shadow_specs": shadow_specs,
        "lighting_props_env": lighting_props_env,
        "transition_cut": transition_cut,
        "measured_en": measured_en,
    }


def _build_story_blueprint(
    scenes: list,
    title: str,
    premise: str,
    main_objective: str = "",
    central_mystery: str = "",
    plot_progression: list = None,
    protagonist_profile: dict = None,
    ending_secret: dict = None,
    scene_causal_chain: list = None,
    lingering_anomaly: str = "",
    is_series: bool = False,
) -> dict:
    """Susun peta cerita eksplisit: Profil Tokoh, Rahasia & Petunjuk, Objektif, serta Rantai Sebab-Akibat."""
    def _clean_vo(idx: int) -> str:
        if 0 <= idx < len(scenes):
            return strip_speech_markers(scenes[idx].get("voiceover", ""))
        return ""

    obj = (main_objective or premise or title).strip()
    mys = (central_mystery or _clean_vo(0) or premise).strip()

    n = max(1, len(scenes))
    prof = protagonist_profile if isinstance(protagonist_profile, dict) else {}
    want_txt = str(prof.get("want") or obj).strip()
    fear_txt = str(prof.get("fear") or f"Gagal mencapai tujuan utama dan menghadapi akibat terburuk dari: {mys}").strip()
    stakes_txt = str(prof.get("stakes") or _clean_vo(min(2, n - 1)) or premise).strip()

    sec = ending_secret if isinstance(ending_secret, dict) else {}
    secret_txt = str(sec.get("secret") or _clean_vo(max(0, n - 2)) or mys).strip()
    raw_clues = sec.get("planted_clues") if isinstance(sec.get("planted_clues"), list) else []
    clues_list = [str(c).strip() for c in raw_clues if str(c).strip()]
    if len(clues_list) < 2:
        c1 = _clean_vo(min(1, n - 1)) or _clean_vo(0)
        c2 = _clean_vo(min(4, n - 1)) or _clean_vo(min(2, n - 1))
        if c1 and c1 not in clues_list:
            clues_list.append(f"Adegan 2: {c1}")
        if c2 and len(clues_list) < 2:
            clues_list.append(f"Adegan 5: {c2}")

    if isinstance(scene_causal_chain, list) and len(scene_causal_chain) >= min(3, n):
        causal_chain = [str(c).strip() for c in scene_causal_chain if str(c).strip()]
    else:
        causal_chain = [
            f"Adegan {i}: {_clean_vo(i - 1)}"
            for i in range(1, n + 1)
            if _clean_vo(i - 1)
        ]

    if isinstance(plot_progression, list) and len(plot_progression) >= 4:
        steps = [str(s).strip() for s in plot_progression[:4] if str(s).strip()]
    else:
        b1 = _clean_vo(min(1, n - 1)) or _clean_vo(0)
        b2 = _clean_vo(min(4, n - 1))
        b3 = _clean_vo(min(7, n - 1))
        b4 = _clean_vo(n - 1) if is_series else _clean_vo(max(0, n - 2))
        steps = [
            f"**1. Setup & Objektif (Adegan 1–3):** {b1}",
            f"**2. Clue & Hambatan (Adegan 4–6):** {b2}",
            f"**3. Eskalasi & Aksi Menuju Objektif (Adegan 7–9):** {b3}",
            f"**4. {'Klimaks & Cliffhanger' if is_series else 'Klimaks & Jawaban Misteri'} (Adegan 10–{n}):** {b4}",
        ]
    bp_out = {
        "protagonist_profile": {
            "want": want_txt,
            "fear": fear_txt,
            "stakes": stakes_txt,
        },
        "ending_secret": {
            "secret": secret_txt,
            "planted_clues": clues_list,
        },
        "scene_causal_chain": causal_chain,
        "main_objective": obj,
        "central_mystery": mys,
        "plot_progression": steps,
    }
    if lingering_anomaly and str(lingering_anomaly).strip():
        bp_out["lingering_anomaly"] = str(lingering_anomaly).strip()
    return bp_out


def _build_director_layers(
    vo_clean: str,
    pose_expr: str,
    shot: str,
    lighting: str,
    texture_env: str,
    char_sheet: str,
    idx: int,
    total_scenes: int,
    env_key: str = "school_aura",
) -> dict:
    """Bangun Blueprint 5 Lapisan lengkap dengan angka sinematografi terukur."""
    lead_name = char_sheet.split(",")[0].strip() or "Tokoh"
    expr1, expr2 = _detect_expr_pair(vo_clean, idx - 1, total_scenes)
    d1 = EXPRESSION_DICTIONARY[expr1]
    d2 = EXPRESSION_DICTIONARY[expr2]

    clauses = _segment_scene_text(vo_clean, idx - 1, total_scenes, "narration")
    vo_cues = _inject_inline_cues(vo_clean, expr1, expr2, pose_expr, clauses=clauses)

    if len(clauses) >= 2:
        acting_beats = []
        cursor_rel = 0.0
        n_cl = len(clauses)
        for c_i, cl in enumerate(clauses):
            cl_txt = str(cl.get("text", "")).strip()
            est_dur = max(0.4, round(len(cl_txt.split()) / 2.36 + 0.06, 1))
            p_after = float(cl.get("pause_after", 0.0))
            is_last_c = c_i == n_cl - 1
            b_end = round(cursor_rel + est_dur, 1)
            delay_end = round(b_end + p_after, 1)
            delay_tag = (
                f" [+HOLD/DELAY VO {p_after:.2f}s tahan pose hingga {delay_end:.1f}s]"
                if (p_after >= 0.05 and not is_last_c)
                else ""
            )
            if c_i == 0:
                acting_beats.append(
                    f"Gerak {c_i + 1} ({cursor_rel:.1f}s–{b_end:.1f}s): Selaras VO \"{cl_txt}\" -> {lead_name} dalam pose sudut 3/4 bahu berputar 15-25 derajat (*{pose_expr}*). `[EXPR: {expr1}]` — {d1['eyes_brows']} {d1['head_hands']}{delay_tag}"
                )
            elif is_last_c:
                acting_beats.append(
                    f"Gerak {c_i + 1} ({cursor_rel:.1f}s–{b_end:.1f}s): Selaras VO \"{cl_txt}\" -> Transisi gestur aktif ke `[EXPR: {expr2}]` (hold 0.3s) — {d2['eyes_brows']} {d2['mouth']} {d2['head_hands']}"
                )
            else:
                df = EXPRESSION_DICTIONARY["FOCUS"]
                acting_beats.append(
                    f"Gerak {c_i + 1} ({cursor_rel:.1f}s–{b_end:.1f}s): Selaras VO \"{cl_txt}\" -> Eksekusi gerakan lanjutan tubuh 3/4 dengan ekspresi `[EXPR: FOCUS]` — {df['eyes_brows']} {df['head_hands']}{delay_tag}"
                )
            cursor_rel = round(b_end + (p_after if not is_last_c else 0.0), 2)
    else:
        acting_beats = [
            f"Beat 1 (0.0s–2.5s): {lead_name} dalam pose sudut 3/4 bahu berputar 15-25 derajat (*{pose_expr}*). `[EXPR: {expr1}]` — {d1['eyes_brows']} {d1['mouth']} {d1['head_hands']}",
            f"Beat 2 (2.5s–5.5s): Transisi gestur aktif selaras ketukan kata ke `[EXPR: {expr2}]` (hold 0.3s) — {d2['eyes_brows']} {d2['mouth']} {d2['head_hands']}",
        ]

    fam = _shot_family_key(shot)
    cam_motion = _CAMERA_MOTION_MAP.get(fam, _CAMERA_MOTION_MAP["medium"])
    specs = _resolve_measured_scene_specs(env_key, shot, vo_clean, lighting, texture_env, idx, total_scenes)

    low_vo = vo_clean.lower()
    sfx_beats = ["[rel:0.10] Subtle cloth rustle (roughness 0.90) & ambience ruang tipis saat perubahan pose 3/4 awal."]
    matched_sfx = [desc for kws, desc in _SFX_KEYWORD_RULES if _has_any_word(low_vo, kws)]
    if matched_sfx:
        sfx_beats.append(f"[rel:0.48] {matched_sfx[0]}")
    else:
        sfx_beats.append("[rel:0.48] Soft airy whoosh (0.4s) menandai lirikan mata & kemiringan dagu.")
    if idx == 1:
        sfx_beats.append("[rel:0.82] Sub-bass sting rendah mengunci hook 3 detik pertama.")
    elif idx == total_scenes:
        sfx_beats.append("[rel:0.85] Resonant tension riser berhenti mendadak tepat sebelum Hard Cut / Black Cut.")

    return {
        "vo_cues": vo_cues,
        "acting_beats": acting_beats,
        "camera_shot": shot,
        "camera_angle": specs["camera_angle"],
        "camera_lens": specs["camera_lens"],
        "camera_motion": cam_motion,
        "env_specs": specs["env_specs"],
        "lighting_specs": specs["lighting_specs"],
        "shadow_specs": specs["shadow_specs"],
        "lighting_props_env": specs["lighting_props_env"],
        "sfx_beats": sfx_beats,
        "transition_cut": specs["transition_cut"],
        "_measured_en": specs["measured_en"],
        "_lens_angle_en": specs["lens_angle_en"],
    }


# Palet pencahayaan 3-titik & material atmosferik untuk memastikan prompt Vault terstruktur 4 elemen sinematik
_CINEMATIC_ENVIRONMENTS = {
    "school_aura": (
        "strong side key light splitting half of face in deep shadow, sharp cyan-gold neon rim light along shoulders and hair",
        "matte oversized cotton hoodie, glossy scuffed classroom floor tiles, floating volumetric dust motes, shallow depth of field",
    ),
    "school_plaza": (
        "crisp angled directional sunlight casting dramatic long shadows, glowing crimson-emerald holographic rim light on jawline",
        "textured wool jacket fabric, damp stone pavement reflecting neon digits, subtle urban depth haze, shallow depth of field",
    ),
    "comedy_chaos": (
        "warm directional morning key light, crisp bright specular rim light outlining silhouette against sky",
        "woven varsity jacket sleeves, rough sunlit asphalt courtyard, floating dust particles, crisp shallow depth of field",
    ),
    "bedroom_thriller": (
        "cold blue smartphone key light on half of face, deep chiaroscuro shadows, sharp silver rim light along shoulders",
        "crumpled dark cotton fabric, cracked plaster wall texture, dim humid bedroom haze, shallow depth of field",
    ),
    "cyber_city": (
        "vibrant neon billboard side key light, sharp magenta-blue rim light cutting through night mist",
        "sleek metallic plaza tiles, damp reflective glass storefronts, misty futuristic depth, shallow depth of field",
    ),
    "time_freeze": (
        "high-contrast crisp golden key light against cool icy rim light on hair and collar",
        "crinkle nylon windbreaker texture, wet street puddle droplets frozen mid-air, atmospheric haze, shallow depth of field",
    ),
    "twilight_mirror": (
        "warm orange sodium streetlight side key light, eerie silver mirror rim light outlining hair",
        "coarse dark denim texture, wet cobblestone asphalt reflections, drifting evening fog, shallow depth of field",
    ),
    "office_warm": (
        "warm directional sunset window key light, crisp amber rim light along tailored collar and glasses",
        "fine wool blazer texture, polished mahogany wood grain, sunlit air particles, shallow depth of field",
    ),
    "rain_action": (
        "dramatic crimson watch glare mixed with cool rain-washed streetlamp key light, crisp white rim light",
        "heavy cotton hoodie soaking drizzle, slick reflective wet asphalt, swirling mist spray, shallow depth of field",
    ),
    "suburb_comedy": (
        "warm bright afternoon side key light, soft sunlit rim light outlining hair and soft cat fur",
        "knit pastel cardigan texture, weathered wooden porch planks, airy neighborhood bokeh depth",
    ),
    "elevator_horror": (
        "flickering crimson elevator key light casting split shadow across half of face, cold blue torch rim light",
        "brushed steel elevator doors, damp mossy colonial brick walls, drifting underground mist, shallow depth of field",
    ),
    "living_room_warm": (
        "warm interior tungsten key light plus golden time-ripple rim light shimmering on shoulders",
        "soft maroon fleece hoodie texture, polished oak coffee table wood grain, floating dust motes, shallow depth of field",
    ),
    "cafe_drama": (
        "intimate warm amber cafe side key light, glowing holographic rim light grazing cheekbones",
        "structured cream blazer fabric, rain-streaked glass window surface, warm bokeh background depth",
    ),
    "dark_box": (
        "stark crimson counter glow acting as bottom key light, deep shadows across half of face, cold moonlit rim light",
        "dark wool jacket texture, brushed matte black metal box surface, tight apartment haze, shallow depth of field",
    ),
    "storm_lighthouse": (
        "warm oil-lantern side key light battling cold lightning flashes, sharp white rim light through sea spray",
        "weathered waterproof yellow rain slicker, wet rusted iron railing texture, dense swirling ocean mist, shallow depth of field",
    ),
    "vintage_station": (
        "golden late-afternoon directional sunbeam key light, intricate brass reflection rim light along glasses",
        "textured wool vest fabric, oiled bronze clockwork gear teeth, dusty volumetric sunbeams, shallow depth of field",
    ),
    "burned_suburb": (
        "single harsh motorcycle headlight key light, deep shadows masking half face, eerie pale fog rim light",
        "damp nylon courier jacket, charred flaking soot timber ruins, thick swirling midnight fog, shallow depth of field",
    ),
    "harbor_sketch": (
        "soft diffused dawn harbor side key light, pale silver water reflection rim light on coat",
        "coarse mustard knit sweater texture, damp splintered wooden pier planks, misty sea depth, shallow depth of field",
    ),
    "tunnel_train": (
        "harsh crimson dashboard glow on half of face, strobing cool tunnel overhead rim light on shoulders",
        "pressed dark railway uniform fabric, vibrating steel cab console, flying cavern dust haze, shallow depth of field",
    ),
    "midnight_bakery": (
        "rich golden bakery oven key light contrasting cold blue rainy mist, warm amber rim light on apron",
        "flour-dusted linen apron texture, glistening wet cobblestones outside glass pane, rising steam depth",
    ),
    "museum_lab": (
        "focused halogen desk key light casting stark shadows across half of face, subtle cool rim light on lab visor",
        "crisp cotton sleeve texture, cracked centuries-old oil canvas patina, still dusty archive air, shallow depth of field",
    ),
    "deep_dam": (
        "narrow bright helmet spotlight cutting murky water, emerald underwater bounce light, crisp bubble rim light",
        "heavy textured neoprene wetsuit and scratched yellow brass helmet, mossy submerged concrete, dense swirling silt depth",
    ),
}

# Urutan sudut kamera anti-kembar berurutan untuk Vault (12 adegan -> tidak pernah sama berturut-turut)
_CAMERA_SHOT_CYCLE = [
    "wide three-quarter establishing shot",
    "medium three-quarter tracking angle",
    "over-the-shoulder perspective shot",
    "tight angled close-up",
    "low-angle dramatic tilt shot",
    "high-angle oblique shot",
    "medium three-quarter reaction shot",
    "dynamic dutch-angle close-up",
    "low-angle heroic medium shot",
    "wide dynamic action panorama",
    "over-the-shoulder intense standoff shot",
    "ultra close-up on widening eyes",
]


def _compose_4part_prompt(
    char_sheet: str,
    pose_expr: str,
    camera_shot: str,
    lighting: str,
    texture_env: str,
    style_desc: str,
    measured_en: str = "",
    lens_angle_en: str = "",
) -> str:
    """Bangun 1 prompt visual 4 elemen + parameter sinematografi terukur berbahasa Inggris bersih."""
    cam_block = f"{camera_shot}, {lens_angle_en}" if lens_angle_en else camera_shot
    extra_specs = f", {measured_en}" if measured_en else ""
    return (
        f"{char_sheet}, 3/4 body posture rotated 15-25 deg with {pose_expr}, {cam_block}, "
        f"{lighting}, {texture_env}{extra_specs}, {style_desc}, 3D stylized cinematic animation, vertical 9:16 portrait video"
    )


def _pad_short_scenes(scenes: list, min_count: int = 12) -> list:
    return scenes


# Bank 23 Naskah Terkurasi Lengkap (15 POV "Gue" + 8 Narator Orang Ketiga)
# Semua: 12 adegan (~13-18 kata/adegan), ramah Edge-TTS (nol singkatan/diakritik), prompt 4 elemen sinematik
CURATED_STORY_VAULT = {
    "aura_kosong": {
        "env_key": "school_aura",
        "character_sheet": "Raka, 17yo Indonesian boy, messy black hair, oversized white hoodie, dark cargo pants",
        "objective": "Membuktikan jati diri di balik kepala tanpa aura sekaligus melindungi seisi sekolah dari monster penyedot cahaya.",
        "mystery": "Mengapa kepala Raka kosong tanpa warna aura saat seluruh manusia lahir memiliki cahaya penentu nasib?",
        "hook_3s": "Semua manusia lahir dengan aura bercahaya di atas kepala... kecuali kepala gue yang kosong melompong!",
        "visual_concept": "Sekolah modern penuh halo neon biru dan emas yang kontras dengan kepala kosong Raka, memuncak pada badai gelap dan ledakan cahaya hitam-emas.",
        "scenes": [
            ("Semua manusia lahir dengan aura bercahaya di atas kepala... kecuali kepala gue yang kosong melompong!", "twisting torso nervously in three-quarter stance beside cracked mirror with wide shocked eyes", "tight angled close-up"),
            ("Teman sebangku dapat aura biru jenius, sedangkan si ketua kelas sombong pamer aura emas langka.", "slouching sideways over wooden desk glancing enviously toward proud peers", "wide three-quarter establishing shot"),
            ("Pas ngaca di toilet sekolah, nggak ada cahaya sedikit pun di atas kepala... nyamuk saja malas mendekat.", "leaning forward gripping porcelain sink edge while squinting grimly into mirror reflection", "over-the-shoulder perspective shot"),
            ("Tiap hari gue diketawain pembully satu angkatan, karena dicap anak gagal tanpa masa depan cerah.", "clenching jaw in three-quarter posture walking past pointing laughing bullies", "medium two-shot three-quarter frame"),
            ("Waktu pembagian kelompok praktek, nggak ada satu murid pun mau satu tim sama si nol aura.", "sitting hunched sideways on isolated wooden bench with hands tucked deep inside pockets", "high-angle oblique shot"),
            ("Tapi pas hari Selasa siang, langit di luar kelas mendadak berubah hitam pekat disambar petir ungu!", "jerking head sharply over shoulder toward classroom window with parted lips", "low-angle dramatic tilt shot"),
            ("Tiba-tiba seekor monster bayangan raksasa menjebol gerbang sekolah... lalu menyedot paksa aura seluruh murid!", "crouching low behind overturned chairs gripping backpack strap tightly in sheer alarm", "wide dynamic action panorama"),
            ("Si ketua kelas beraura emas sombong itu langsung tumbang lemas hanya dalam satu kedipan mata!", "shielding eyes with raised forearm while stumbling backward across hallway floor", "dynamic dutch-angle close-up"),
            ("Demi melindungi teman sekelas yang sekarat, gue berdiri menghadang monster... dan anehnya dia malah mundur!", "planted firmly in three-quarter combat stance glaring bravely upward as beast recoils", "over-the-shoulder intense standoff shot"),
            ("Ternyata kepala gue bukan kosong karena lemah... aura gue itu anti-materi gelap penghancur monster!", "floating off ground with outstretched fists bursting black-gold power rings", "low-angle heroic medium shot"),
            ("Satu gelombang cahaya hitam-emas akhirnya meledak kencang menghancurkan monster bayangan itu jadi jutaan percikan terang!", "exhaling intensely with glowing fierce gaze as blinding energy blast clears courtyard", "medium three-quarter tracking angle"),
            ("Sekarang satu sekolah terdiam melihat mahkota emas terbukti di kepala gue! Aura apa paling keren?", "turning head back over shoulder with cool confident smirk beneath blazing crown", "ultra close-up on widening eyes"),
        ],
    },
    "angka_umur": {
        "env_key": "school_plaza",
        "character_sheet": "Bima, 17yo Indonesian boy, spiky black hair, dark blue bomber jacket, black jeans",
        "objective": "Membuka gerbang baja darurat sekolah yang terkunci sebelum oksigen ruang ujian habis.",
        "mystery": "Mengapa angka keberuntungan Bima bernilai minus sembilan ratus sembilan puluh sembilan dan dijauhi semua orang?",
        "hook_3s": "Setiap orang punya angka keberuntungan di kepala... tapi angka gue minus sembilan ratus sembilan puluh sembilan!",
        "visual_concept": "Angka holografik merah '-999' milik Bima beradu angka hijau cerah murid lain, berpuncak pada pintu baja darurat berkilau hijau.",
        "scenes": [
            ("Setiap orang punya angka keberuntungan di kepala... tapi angka gue minus sembilan ratus sembilan puluh sembilan!", "leaning back slightly looking anxiously upward with furrowed brows beneath glowing red '-999'", "tight angled close-up"),
            ("Orang berangka di atas delapan puluh selalu menang undian gratis, dapat beasiswa, dan disayang semua orang.", "walking sideways past cheering lucky classmates under bright green floating numbers", "wide three-quarter establishing shot"),
            ("Sedangkan gue? Baru jalan tiga langkah keluar rumah, langsung kepleset air terus dikejar anjing galak!", "sprinting crouched forward dodging splash puddles with panicked wide-eyed glance backward", "medium three-quarter tracking angle"),
            ("Sampai di kelas, semua teman menggeser meja menjauh karena takut ketularan nasib sial angka merah.", "standing angled at aisle clutching notebook tightly to chest with tense downcast eyes", "high-angle oblique shot"),
            ("Gue cuma bisa menahan kesal sendirian tiap nilai kuis hancur gara-gara pensil patah tiga kali.", "hunched sharply over desk gripping snapped yellow pencil with tightly gritted teeth", "over-the-shoulder perspective shot"),
            ("Sampai pas hari ujian nasional, sistem komputer kota mendadak rusak parah... mengunci seluruh gedung sekolah!", "whipping head around toward slamming steel corridor blast door in sudden alarm", "low-angle dramatic tilt shot"),
            ("Layar darurat memberi satu syarat keluar: pintu hanya terbuka jika di-scan angka paling langka.", "pushing urgently through panicked classmates leaning forward toward glowing wall scanner", "medium two-shot three-quarter frame"),
            ("Semua anak hoki berangka sembilan puluh sudah mencoba bergantian, tapi pintu tetap terkunci sementara udara menipis!", "coughing while bracing one palm against locked cold metal wall with strained eyes", "dynamic dutch-angle close-up"),
            ("Dengan nekat gue menerobos maju... walau seisi lorong berteriak panik menyuruh gue segera mundur!", "lunging boldly sideways through fearful crowd stretching forehead toward scanner pad", "wide dynamic action panorama"),
            ("Pas dahi gue menempel ke sensor, tiba-tiba seluruh lorong sekolah disinari cahaya hijau terang benderang!", "pressing forehead tightly against pulsing glass pad with squeezed shut tense eyelids", "ultra close-up on widening eyes"),
            ("Ternyata minus sembilan ratus sembilan puluh sembilan adalah kode master administrator tertinggi penyelamat gedung!", "standing upright in three-quarter silhouette as colossal steel doors slide wide open", "low-angle heroic medium shot"),
            ("Sejak hari itu angka minus gue diburu satu kota! Kalian pilih angka sembilan puluh atau minus?", "glancing playfully over shoulder walking out toward sunlit courtyard", "over-the-shoulder intense standoff shot"),
        ],
    },
    "dunia_bohong": {
        "env_key": "comedy_chaos",
        "character_sheet": "Doni, 17yo Indonesian boy, round black glasses, red varsity jacket, white sneakers",
        "objective": "Menghentikan T-Rex hasil kebohongan pagi di gerbang sekolah memakai kebohongan balasan yang terkendali.",
        "mystery": "Bagaimana Doni membalikkan kutukan kebohongan menjadi nyata tanpa menciptakan kekacauan lebih besar?",
        "hook_3s": "Gue baru sadar kena kutukan teraneh sedunia: setiap gue bohong, semuanya langsung jadi kenyataan!",
        "visual_concept": "Komedi 3D penuh ekspresi ekstrem; gajah biru terbang di kamar, T-Rex bingung di gerbang, sampai kucing oren raksasa setinggi gedung.",
        "scenes": [
            ("Gue baru sadar kena kutukan teraneh sedunia: setiap gue bohong, semuanya langsung jadi kenyataan!", "leaning back off messy bed adjusting crooked glasses with jaw dropped wide at flying blue elephant", "medium three-quarter tracking angle"),
            ("Awalnya gue kira cuma halusinasi tidur, sampai gue ngasal bilang hujan koin dan atap langsung menjatuhkan recehan!", "tilting face upward shielding glasses with raised hand as silver coins bounce everywhere", "tight angled close-up"),
            ("Masalahnya pagi tadi, gue panik bohong ke mama kalau sekolah lagi libur karena diserang dinosaurus!", "hurrying sideways through kitchen doorway clutching burnt toast and glowing smartphone to ear", "over-the-shoulder perspective shot"),
            ("Begitu gue membuka tirai jendela kamar... beneran ada T-Rex hijau raksasa bingung mencari parkir di gerbang!", "pulling window curtain aside with trembling fingers peeking cautiously outward", "wide three-quarter establishing shot"),
            ("Jantung gue serasa copot! Gue lari sekuat tenaga ke sekolah supaya seluruh guru nggak pingsan ketakutan.", "leaning sharply forward mid-sprint pumping arms fast down sunny suburban sidewalk", "low-angle dramatic tilt shot"),
            ("Di tengah lapangan, teman-teman sudah kabur panik... sementara si T-Rex mengincar mobil merah kepala sekolah!", "crouching low behind brick school pillar glancing horrified toward massive snapping jaws", "high-angle oblique shot"),
            ("Otak gue langsung berputar cepat: karena kebohongan jadi nyata, gue tinggal bohong balik buat melawannya!", "tapping temple excitedly in three-quarter profile as bright golden idea glow sparks", "dynamic dutch-angle close-up"),
            ("Gue langsung naik ke bangku dan berteriak keras: 'Lihat tuh! T-Rex takut kucing oren raksasa!'", "standing boldly crouched on wooden bench pointing skyward while shouting at top of lungs", "low-angle heroic medium shot"),
            ("BOOM! Seketika muncul kucing oren gendut setinggi tiga lantai mengeong menggelegar bikin T-Rex ngibrit!", "flinching back dramatically laughing as colossal fluffy orange cat chases fleeing dinosaur", "wide dynamic action panorama"),
            ("Semua murid akhirnya bersorak selamat... sebelum kucing raksasa itu menoleh tepat ke arah gue!", "freezing mid-cheer with stiff awkward grin as enormous shadow falls over courtyard", "medium two-shot three-quarter frame"),
            ("Sekarang giliran gue pusing tujuh keliling mengurus kucing segede gedung supaya nggak menghancurkan lapangan!", "sweating nervously gripping backpack straps while colossal purring cat nudges basketball hoop", "over-the-shoulder intense standoff shot"),
            ("Bantu mikir dong, kebohongan aman apa lagi biar beres? Tulis ide paling gokil di kolom komentar!", "shrugging awkwardly in three-quarter stance glancing straight aside at huge napping cat", "ultra close-up on widening eyes"),
        ],
    },
    "pesan_dari_besok": {
        "env_key": "bedroom_thriller",
        "character_sheet": "Aldi, 22yo Indonesian man, short dark hair, fitted charcoal t-shirt, tired dark eyes",
        "objective": "Mematuhi instruksi misterius dari nomor ponselnya sendiri untuk lolos keluar kosan sebelum pukul tujuh lewat lima.",
        "mystery": "Siapa yang mengirim peringatan dini dari nomor Aldi sendiri dan apa yang bersembunyi di balik kamar mandi?",
        "hook_3s": "Jam tiga pagi ponsel gue bergetar sendiri... dan pengirim pesan itu ternyata nomor gue sendiri!",
        "visual_concept": "Thriller kamar kos biru gelap berbayangan tajam dengan cahaya layar ponsel menyinari wajah Aldi, memuncak di celah pintu kamar mandi.",
        "scenes": [
            ("Jam tiga pagi ponsel gue bergetar sendiri... dan pengirim pesan itu ternyata nomor gue sendiri!", "propped sideways on pillow gripping glowing smartphone tightly with wide panicked eyes", "tight angled close-up"),
            ("Gue sampai kucek mata tiga kali, tapi layar tetap menampilkan foto profil gue lagi tersenyum.", "leaning forehead close over bright cracked phone screen hovering fingers trembling", "over-the-shoulder perspective shot"),
            ("Isinya cuma satu kalimat seram: 'Apapun yang terjadi, jangan buka kamar mandi jam tujuh lima!'", "sitting twisted toward dark room doorway staring stiffly across shadows with parted lips", "wide three-quarter establishing shot"),
            ("Awalnya gue mikir logis karena mungkin error operator... sampai pesan itu menyebut letak kunci cadangan gue!", "rubbing tired temples while sitting hunched on edge of bed under dim dawn window", "medium three-quarter tracking angle"),
            ("Dan tepat pukul tujuh lewat empat, terdengar tiga ketukan pelan... dari dalam kamar mandi!", "freezing mid-step with arched shoulders listening closely toward faintly vibrating door", "low-angle dramatic tilt shot"),
            ("Darah gue langsung terasa beku! Padahal gue tinggal sendirian dan pintu depan masih terkunci rantai.", "clutching brass front door chain with shaking hand glancing wildly back into hallway", "dynamic dutch-angle close-up"),
            ("Detik jam menyentuh tujuh lewat lima... gagang pintu kamar mandi pelan-pelan berputar sendiri ke bawah!", "crouching stiffly behind wooden chair holding breath while fixing horrified stare forward", "ultra close-up on widening eyes"),
            ("Ponsel gue menyala lagi memberi jalan keluar: 'Bagus nggak dibuka! Sekarang lari lewat tangga darurat, CEPAT!'", "snatching keys off table in three-quarter lunge as harsh red alert bathes sweating jawline", "medium three-quarter reaction shot"),
            ("Supaya makhluk di dalam nggak sadar, gue mundur pelan menuju pintu keluar tanpa bersuara sedikit pun.", "creeping steadily backward in tight three-quarter angle gripping brass exit knob nervously", "high-angle oblique shot"),
            ("Tepat sebelum pintu tertutup, celah kamar mandi terbuka lebar... menampakkan sepasang mata merah menyala!", "flinging wooden door wide in sudden recoil as towering shadow leans out from bathroom", "over-the-shoulder intense standoff shot"),
            ("Gue membanting pintu kos agar bayangan itu terkurung, lalu akhirnya selamat melesat turun ke jalan ramai!", "bursting through sunlit street exit panting heavily glancing desperately back toward building", "wide dynamic action panorama"),
            ("Terbukti pesan nomor gue sendiri sengaja menyelamatkan nyawa. Itu datang dari masa depan atau dunia lain?", "leaning against rough concrete pole catching breath with haunting suspicious gaze", "low-angle heroic medium shot"),
        ],
    },
    "harga_nama": {
        "env_key": "cyber_city",
        "character_sheet": "Eko, 20yo Indonesian student, neat dark hair, crisp light blue shirt, silver watch",
        "objective": "Bertahan di kota pajak huruf bermodal KTP satu huruf E hingga kebijakan tarif ekstrem mengguncang kaum kaya.",
        "mystery": "Mengapa satu huruf E yang dulu ditertawakan sekampus berubah menjadi keunggulan finansial paling dicari?",
        "hook_3s": "Di kota ini setiap huruf di KTP kena pajak sejuta per bulan... makanya nama gue cuma: E!",
        "visual_concept": "Kota futuristik penuh billboard pajak huruf raksasa; komedi kontras gulungan KTP sultan melawan kartu kecil bertuliskan satu huruf E.",
        "scenes": [
            ("Di kota ini setiap huruf di KTP kena pajak sejuta per bulan... makanya nama gue cuma: E!", "holding tiny blue ID card beside chest in confident three-quarter stance against glowing skyline", "wide three-quarter establishing shot"),
            ("Orang tua yang nggak sanggup bayar harus rela memotong panjang nama anaknya di catatan sipil.", "leaning tensely beside holographic civil desk watching stressed parents cross glowing letters", "over-the-shoulder perspective shot"),
            ("Anak-anak sultan di kampus bangga pamer nama dua belas kata sampai dosen manggil lima menit penuh!", "folding arms smugly in three-quarter turn beside rich peer unrolling long golden scroll", "medium two-shot three-quarter frame"),
            ("Sedangkan keluarga gue hidup pas-pasan di pinggir kota... jadi nama resmi gue cuma satu huruf.", "leaning casually on tiled railing smiling softly while flicking crisp mini ID card", "tight angled close-up"),
            ("Setiap kali gue pesan kopi susu, satu kafe langsung tertawa ngakak mengira nama itu salah ketik!", "tilting head playfully across wooden cafe counter as smiling barista squints at cup", "high-angle oblique shot"),
            ("Bahkan saat papan ranking kampus ditempel, huruf E gue selalu dikira tulisan error sama panitia.", "adjusting collar casually in three-quarter posture ignoring giggling classmates by board", "medium three-quarter tracking angle"),
            ("Tapi keadaan berbalik seratus delapan puluh derajat saat pemerintah menaikkan tarif pajak sepuluh kali lipat!", "stepping back stunned under plaza screen flashing urgent breaking tax surge headline", "low-angle dramatic tilt shot"),
            ("Satu kota mendadak panik luar biasa karena anak sultan harus menjual mobil demi memotong nama tengah mereka!", "weaving smoothly through frantic panicked crowd waving thick cash envelopes outside bank", "wide dynamic action panorama"),
            ("Sementara saat tagihan pajak masuk ke ponsel gue... total bulan ini ternyata cuma recehan seribu perak!", "raising chilled iced-tea glass with cool sly wink looking sideways at phone screen", "dynamic dutch-angle close-up"),
            ("Sekarang anak-anak kaya itu mengantre panjang di kantor catatan sipil berjam-jam supaya bisa memotong huruf!", "leaning effortlessly against sunlit glass railing grinning as exhausted wealthy peers rush past", "over-the-shoulder intense standoff shot"),
            ("Satu huruf E ini akhirnya terbukti jadi simbol kebebasan finansial yang bikin iri seluruh kampus.", "walking confidently in three-quarter stride down bright boulevard spinning mini card cleanly", "low-angle heroic medium shot"),
            ("Kalau tinggal di kota pajak huruf begini, kalian rela bayar nama berapa huruf? Tulis komentar!", "turning jawline coolly toward side light smiling mischievously before bright horizon", "ultra close-up on widening eyes"),
        ],
    },
    "waktu_berhenti": {
        "env_key": "time_freeze",
        "character_sheet": "Reno, 19yo Indonesian college boy, tousled brown-black hair, bright yellow windbreaker",
        "objective": "Menemukan obat flu di kota yang membeku sebelum Reno bersin lagi dan mengunci waktu satu bulan penuh.",
        "mystery": "Bagaimana Reno membatalkan efek beku total akibat bersin beruntun saat seluruh dunia diam mematung?",
        "hook_3s": "Sejak tersambar petir, tiap kali gue bersin... seluruh waktu di dunia langsung membeku sepuluh menit!",
        "visual_concept": "Dunia beku berpalet biru dingin dengan tetesan hujan dan kuah bakso mengapung diam di udara, berubah hangat saat waktu berjalan lagi.",
        "scenes": [
            ("Sejak tersambar petir, tiap kali gue bersin... seluruh waktu di dunia langsung membeku sepuluh menit!", "recoiling head mid-sneeze in angled three-quarter pose surrounded by hovering glass raindrops", "medium three-quarter tracking angle"),
            ("Awalnya gue nggak percaya melihat mobil berhenti melayang di perempatan dan burung membeku di langit!", "turning body slowly scanning completely frozen intersection with amazed parted lips", "wide three-quarter establishing shot"),
            ("Buat membuktikan, gue santai menukar sambal teman gue di kantin jadi kecap tanpa ketahuan sedikit pun.", "tip-toeing forward grinning mischievously while swapping red bottle over frozen friend", "over-the-shoulder perspective shot"),
            ("Minggu pertama kekuatan ini terasa surga... telat masuk kelas? Tinggal bersin di depan gerbang sekolah!", "vaulting briskly past frozen security guard in lean three-quarter sprint toward building", "low-angle dramatic tilt shot"),
            ("Tapi hidup gue berubah jadi mimpi buruk karena tadi malam kehujanan deras dan mendadak flu berat!", "hunched miserably over bedroom bed gripping flying tissues while blue time shockwaves pulse", "tight angled close-up"),
            ("Gue bersin lima kali berturut-turut! Pas pintu rumah dibuka... seluruh kota di luar membeku total!", "leaning cautiously past wooden doorway staring horrified at frozen statue-like pedestrians", "high-angle oblique shot"),
            ("Sudah dua jam gue menunggu di trotoar, tapi detik jam tangan tetap mati menumpuk puluhan jam!", "gripping frozen wristwatch tightly in trembling hand slumping sideways against concrete bench", "dynamic dutch-angle close-up"),
            ("Lebih seramnya lagi, hidung gue masih gatal parah! Sekali bersin lagi, bumi bisa beku sebulan penuh!", "pinching nose bridge desperately while leaning forward with watering wide terrified eyes", "ultra close-up on widening eyes"),
            ("Demi menghentikan rantai bersin ini, gue mengebut lari membelah kota mati mencari apotek terdekat.", "leaning aggressively into sprinting three-quarter turn weaving neatly past frozen scooters", "wide dynamic action panorama"),
            ("Di dalam apotek, gue melangkahi kasir yang membatu supaya bisa menyambar botol obat flu paling manjur!", "stretching arm rapidly past still white-coated pharmacist grabbing bright capsule box", "medium two-shot three-quarter frame"),
            ("Begitu obat tertelan dan rasa gatal hilang... waktu akhirnya selamat berjalan normal lagi di matahari sore!", "tilting chin upward exhaling giant sigh of relief as vivid traffic blurs past", "low-angle heroic medium shot"),
            ("Terbukti jangan sepelekan sakit pas punya kekuatan super! Kekuatan apa paling bahaya waktu flu?", "glancing knowingly over shoulder into golden sunlit avenue adjusting collar", "over-the-shoulder intense standoff shot"),
        ],
    },
    "bayangan_kabur": {
        "env_key": "twilight_mirror",
        "character_sheet": "Nadia, 22yo Indonesian young woman, sleek dark ponytail, dark denim jacket, white sneakers",
        "objective": "Mengejar bayangannya sendiri masuk ke gang gelap guna menyingkap kenapa ia hilang dan di mana versi aslinya berada.",
        "mystery": "Mengapa bayangan Nadia melepaskan diri dari tubuhnya dan memintanya masuk ke portal cermin air perak?",
        "hook_3s": "Gue pikir bayangan cuma pantulan cahaya... sampai bayangan gue sendiri kabur lari masuk gang gelap!",
        "visual_concept": "Senja berkabut di jalan kota berpenerangan lampu jalan oranye vs gerbang cermin perak menyala di ujung gang buntu.",
        "scenes": [
            ("Gue pikir bayangan cuma pantulan cahaya... sampai bayangan gue sendiri kabur lari masuk gang gelap!", "jerking torso abruptly down toward wet asphalt as black silhouette peels upward alone", "low-angle dramatic tilt shot"),
            ("Pas jalan pulang di bawah lampu taman remang, bayangan gue berhenti gerak saat kaki masih melangkah.", "pausing mid-stride looking tensely over shoulder behind motionless dark pavement figure", "over-the-shoulder perspective shot"),
            ("Sosok hitam pipih itu bangun dari aspal, merapikan jaket, melambaikan tangan dadah... lalu melesat lari masuk gang sempit!", "lunging sideways in stunned alarm watching flat dark shape dart around wet brick corner", "wide three-quarter establishing shot"),
            ("Jantung gue berdegup kencang waktu berdiri tepat di bawah lampu neon minimarket paling terang benderang.", "stepping nervously beneath harsh storefront glow staring anxiously straight downward", "medium three-quarter tracking angle"),
            ("Lantai keramik di bawah sepatu putih gue kosong bersih karena bayangan gue lenyap tanpa sisa!", "bending slightly toward illuminated pavement checking bare shadowless floor with trembling fingers", "tight angled close-up"),
            ("Dua pejalan kaki yang berpapasan langsung menjatuhkan belanjaan lalu lari menjerit dikira ketemu hantu!", "raising startled palms defensively in three-quarter stance as passersby scatter dropping groceries", "medium two-shot three-quarter frame"),
            ("Supaya nggak dianggap hantu selamanya, gue nekat menyusul masuk ujung gang sempit tempatnya menghilang.", "edging sideways along damp mossy brick wall peering bravely toward distant silver glow", "high-angle oblique shot"),
            ("Di balik tembok buntu, bayangan gue berdiri manis... menjaga cermin kayu berkilau air perak!", "slowing step in breathless awe facing antique mirror while black silhouette waits calmly", "wide dynamic action panorama"),
            ("Pas gue menyentuh bahunya, bayangan gue menunjuk ke cermin lalu berbisik pelan ke telinga gue:", "leaning cautiously forward reaching hesitant fingers toward shivering dark shoulder", "dynamic dutch-angle close-up"),
            ("'Dunia nyata kita terancam runtuh malam ini... kamu harus masuk cermin demi menyelamatkan versi asli kamu!'", "gripping cold rippling glass surface seeing inverted glowing sky towers inside mirror", "over-the-shoulder intense standoff shot"),
            ("Akhirnya terungkap alasan bayangan itu kabur! Sebelah kaki gue melangkah melewati kaca dingin menuju dunia lain!", "stepping carefully forward halfway through liquid mirror portal with wind sweeping ponytail", "low-angle heroic medium shot"),
            ("Menurut kalian, gue harus terus masuk ke dunia cermin ini atau cepat-cepat kabur keluar?", "glancing intensely sideways halfway across bright glowing threshold with dilated pupils", "ultra close-up on widening eyes"),
        ],
    },
    "kucing_bos": {
        "env_key": "office_warm",
        "character_sheet": "Sinta, 24yo Indonesian office woman, neat shoulder-length dark hair, beige blazer, round glasses",
        "objective": "Menyelinap mengantar berkas tanda tangan darurat ke ruang CEO sekaligus membongkar identitas misterius sang atasan.",
        "mystery": "Mengapa CEO baru tak pernah keluar ruangan saat siang dan selalu meninggalkan bau tuna serta suara cakaran?",
        "hook_3s": "CEO baru kantor gue super misterius... ternyata di balik jas mahalnya ada tiga kucing oren!",
        "visual_concept": "Komedi kantor modern bernuansa hangat; jas bos kebesaran goyang aneh hingga kancing terlepas menyingkap tiga kucing oren berdasi.",
        "scenes": [
            ("CEO baru kantor gue super misterius... ternyata di balik jas mahalnya ada tiga kucing oren!", "peeking sideways around ajar oak door pressing hand over mouth in total comedic disbelief", "over-the-shoulder perspective shot"),
            ("Sebulan ini beliau nggak pernah rapat tatap muka kecuali lewat balik kaca ruangannya yang gelap.", "leaning sideways with coworkers whispering nervously outside frosted glass executive door", "wide three-quarter establishing shot"),
            ("Semua karyawan dilarang keras masuk jam dua belas siang... katanya beliau lagi meditasi bisnis rahasia!", "hugging manila folder tightly in three-quarter walk checking wristwatch beside corridor", "medium three-quarter reaction shot"),
            ("Tapi karena meja kerja gue persis sebelah pintu bos... tiap siang selalu tercium bau tuna bakar!", "tilting head suspiciously toward closed door sniffing air sharply beside lunchbox", "tight angled close-up"),
            ("Ditambah suara cakaran kardus aneh setiap kali klien besar baru selesai menelepon kantor!", "pressing ear cautiously forward near dark wooden door panels with widened curious eyes", "dynamic dutch-angle close-up"),
            ("Sore ini klien penting butuh tanda tangan darurat, sehingga gue nekat menerobos masuk tanpa mengetuk pintu!", "pushing heavy door quickly inward holding urgent clipboard in determined forward lean", "medium three-quarter tracking angle"),
            ("Pemandangan di kursi pimpinan bikin otak gue nge-lag: jas mahal ukuran besar berdiri goyang sendiri!", "freezing stiffly mid-step staring baffled at wobbling tailored navy suit on leather chair", "high-angle oblique shot"),
            ("Detik berikutnya kancing jas itu mental satu per satu... terjatuh membuka rahasia paling gila sedunia!", "ducking back slightly in shock as crisp formal suit collapses flat onto plush office carpet", "low-angle dramatic tilt shot"),
            ("Yang nongol bukan manusia, melainkan tiga ekor kucing oren gembul saling gendong memakai dasi merah!", "dropping clipboard awkwardly while staring wide-eyed at stacked chubby orange tabby cats", "wide dynamic action panorama"),
            ("Kucing paling atas berkacamata baca langsung melotot tajam... sambil kakinya mengetik cepat di laptop!", "stepping quietly sideways watching smug bespectacled cat glare coldly across mahogany desk", "over-the-shoulder intense standoff shot"),
            ("Sekejap ponsel bergetar notif transfer bonus tiga kali lipat agar gue merahasiakan identitas 'Direktur Meong'!", "raising trembling phone close to face grinning stunned at bright green banking balance", "ultra close-up on widening eyes"),
            ("Rahasia kantor akhirnya terbongkar tuntas dan gue rajin selundupin salmon! Mau lapor HRD atau ikut suap?", "winking playfully over shoulder walking cheerfully into office holding luxury cat treats", "low-angle heroic medium shot"),
        ],
    },
    "alarm_bahaya": {
        "env_key": "rain_action",
        "character_sheet": "Dika, 23yo Indonesian young man, messy dark hair, olive green hoodie, silver wristwatch",
        "objective": "Menemukan sumber bahaya sebelum hitungan lima menit habis dan menyelamatkan nenek penyeberang jalan dari truk rem blong.",
        "mystery": "Mengapa jam tangan loak tanpa fitur alarm terus berputar balik sebelum kecelakaan terjadi?",
        "hook_3s": "Jam tangan antik pasar loak ini selalu berbunyi nyaring lima menit sebelum seseorang celaka!",
        "visual_concept": "Thriller aksi jalanan basah pasca hujan; kilau crimson jarum jam antik beradu adegan penyelamatan slow-motion dramatis.",
        "scenes": [
            ("Jam tangan antik pasar loak ini selalu berbunyi nyaring lima menit sebelum seseorang celaka!", "tilting soaked forearm close beneath streetlight glare staring wide-eyed at vibrating dial", "tight angled close-up"),
            ("Anehnya jam perak tua ini nggak punya fitur alarm... tapi jarumnya berputar balik tiap bahaya mendekat.", "twisting wrist gently in dim bedroom shadow watching red second hand spin backward", "over-the-shoulder perspective shot"),
            ("Kemarin sore alarmnya berbunyi kencang karena tiang tua di dekat gue ternyata hampir roboh!", "leaping sharply backward off curb shielding glasses as sparks shower wet sidewalk", "wide three-quarter establishing shot"),
            ("Pagi ini pas lagi beli sarapan pinggir jalan, tiba-tiba jam tangan gue menjerit paling memekakkan telinga!", "clutching ringing wrist tightly in sudden panic twisting torso toward empty wet intersection", "dynamic dutch-angle close-up"),
            ("Gue langsung menoleh mencari sumber bahaya... makin mendekat seorang nenek, suara jamnya makin kencang!", "striding rapidly sideways scanning misty zebra crossing with tense narrowed eyes", "medium three-quarter tracking angle"),
            ("Nenek berbaju cokelat itu berjalan pelan menyeberangi aspal basah membawa kantong belanja berat.", "stepping closer onto curb noticing frail woman gently mid-crosswalk in misty rain", "high-angle oblique shot"),
            ("Detik itu juga klakson panjang menggema dari tikungan menurun... truk besar rem blong meluncur ke sana!", "jerking head sharply toward glaring truck headlights sweeping around slippery bend", "low-angle dramatic tilt shot"),
            ("Semua orang di trotoar membeku menjerit panik karena jarak truk tinggal hitungan meter di belakang nenek!", "sprinting headlong into wet lane dodging freezing panicked bystanders along sidewalk", "wide dynamic action panorama"),
            ("Supaya nyawa si nenek selamat, gue melompat sekuat tenaga mendorong tubuhnya ke trotoar sepersekian detik!", "diving outstretched sideways in dramatic mid-air lunge shielding frail pedestrian toward curb", "medium two-shot three-quarter frame"),
            ("Angin truk raksasa menyapu jaket kami tepat di belakang bahu sebelum menghantam pembatas jalan, dan kami selamat!", "rolling protectively across damp concrete beside relieved unharmed elderly woman", "over-the-shoulder intense standoff shot"),
            ("Saat debu reda, bunyi jam di tangan gue akhirnya berhenti tuntas... kacanya retak terbelah dua.", "cradling cracked silent wristwatch in mud-streaked fingers breathing heavily under clearing sky", "ultra close-up on widening eyes"),
            ("Terbukti jam ini memberi satu kesempatan mengubah takdir! Berani memakai jam seperti ini nggak?", "standing tall in three-quarter posture walking calmly down brightening morning street", "low-angle heroic medium shot"),
        ],
    },
    "baca_pikiran_hewan": {
        "env_key": "suburb_comedy",
        "character_sheet": "Tari, 18yo Indonesian teenage girl, wavy shoulder hair, pastel yellow cardigan, tote bag",
        "objective": "Menggunakan kemampuan mendengar pikiran hewan demi menggagalkan rencana pencurian sosis tengah malam oleh pasukan kucing komplek.",
        "mystery": "Apa isi pikiran sebenarnya di balik wajah lugu hewan komplek yang selama ini tampak polos?",
        "hook_3s": "Gara-gara kesetrum kabel charger bocor, sekarang gue bisa dengar semua isi pikiran hewan di komplek!",
        "visual_concept": "Komedi 3D komplek perumahan cerah; kontras wajah imut kucing dan anjing galak dengan isi pikiran mereka yang kocak bak gangster.",
        "scenes": [
            ("Gara-gara kesetrum kabel charger bocor, sekarang gue bisa dengar semua isi pikiran hewan di komplek!", "yanking frayed smoking charger cord away shaking dizzy hair with stunned comic eyes", "tight angled close-up"),
            ("Awalnya gue senang banget! Gue kira hewan lucu cuma memikirkan kata manis kayak sayang majikan.", "kneeling cheerfully beside sunlit porch grass smiling fondly at lounging neighborhood strays", "wide three-quarter establishing shot"),
            ("Tapi khayalan manis gue langsung hancur... pas melewati pagar anjing bulldog paling galak se-RT!", "halting cautiously sideways behind iron fence gripping tote bag as bulldog barks loudly", "medium two-shot three-quarter frame"),
            ("Pas dia menggonggong seram bikin anak kecil kabur, isi otaknya malah: 'Capek akting galak, pengen rebahan.'", "leaning forward chuckling incredulously watching intimidating bulldog secretly yawn lazily", "over-the-shoulder perspective shot"),
            ("Nggak berhenti di situ, pas masuk dapur rumah, kucing oren gue duduk manis menatap kulkas.", "pausing smoothly at tiled kitchen threshold spotting chubby orange cat sitting erect", "high-angle oblique shot"),
            ("Begitu gue fokus mendengar... suara berat bos mafia menggema dari kepala si oren gendut:", "leaning ear silently closer behind doorframe with widening amused eyebrows", "dynamic dutch-angle close-up"),
            ("'Jam dua pagi nanti, pasukan kucing blok C kita kerahkan buat membobol semua bungkus sosis!'", "tilting phone down quietly glaring sideways at sly scheming chubby orange cat", "low-angle dramatic tilt shot"),
            ("Gue langsung melangkah cepat membuka kulkas... terus memindahkan semua sosis ke rak paling tinggi!", "latching upper refrigerator lock briskly glaring sternly downward toward startled cat", "medium three-quarter tracking angle"),
            ("Si oren langsung membeku kaku di lantai dapur dengan pupil mata melebar sempurna ketahuan!", "crouching slightly with folded arms smirking victoriously at frozen guilty tabby", "over-the-shoulder intense standoff shot"),
            ("Isi kepalanya mendadak panik luar biasa: 'Gawat! Babu gue ternyata intel rahasia! Pasukan bubar!'", "laughing uncontrollably leaning against counter as fat cat bolts knocking broom down", "wide dynamic action panorama"),
            ("Semenjak kejadian itu, tiap sore seluruh kucing komplek berkumpul mengintip jendela kamar gue penuh curiga.", "peeking playfully around bedroom curtain spotting five solemn cats staring inside", "ultra close-up on widening eyes"),
            ("Ternyata drama dunia hewan lebih heboh daripada gosip tetangga! Peliharaan kalian lagi merencanakan apa?", "leaning warmly on sill winking brightly in sunlit afternoon framing", "low-angle heroic medium shot"),
        ],
    },
    "lantai_minus_satu": {
        "env_key": "elevator_horror",
        "character_sheet": "Fajar, 17yo Indonesian school boy, tidy short hair, crisp white shirt, black backpack",
        "objective": "Menyelamatkan diri keluar dari lorong batu tahun 1950 dan naik kembali ke lobi sekolah sebelum sosok hitam menangkapnya.",
        "mystery": "Mengapa lift sekolah empat lantai memiliki tombol tersembunyi minus satu berisi ratusan foto murid dari masa lalu?",
        "hook_3s": "Sekolah gue cuma punya empat lantai... tapi tengah malam muncul tombol merah minus satu di lift!",
        "visual_concept": "Lift metalik berkedip merah berubah menjadi lorong batu kuno 1950 berobor api biru penuh foto siswa jadul.",
        "scenes": [
            ("Sekolah gue cuma punya empat lantai... tapi tengah malam muncul tombol merah minus satu di lift!", "leaning closer toward glowing crimson '-1' button with trembling hand hovering sideways", "tight angled close-up"),
            ("Gue yang lembur proyek sendirian langsung merinding hebat... buru-buru menekan tombol lantai satu.", "clutching backpack straps tightly pressing floor button urgently in shadowed cabin", "medium three-quarter tracking angle"),
            ("Sialnya karena tali tas tersangkut, sikut gue nggak sengaja menekan keras tombol merah menyala itu!", "jerking shoulder backward in alarm as crimson light bathes entire metal cabin", "dynamic dutch-angle close-up"),
            ("Lampu lift berkedip mati nyala... sementara mesin terus turun melewati dasar hampir satu menit penuh!", "bracing both palms nervously against trembling elevator rail watching floor digits glitch", "low-angle dramatic tilt shot"),
            ("Begitu pintu besi terbuka pelan... di depan bukan parkiran motor, melainkan lorong batu obor biru!", "peering cautiously around sliding metal edge into damp foggy stone tunnel", "wide three-quarter establishing shot"),
            ("Di sepanjang dinding bata berjejer ratusan foto siswa berseragam tahun lima puluhan penuh debu tebal.", "stepping slowly forward shining smartphone torch along endless dusty sepia frames", "over-the-shoulder perspective shot"),
            ("Bulu kuduk gue berdiri kaku saat memeriksa lebih dekat... wajah di foto jadul itu mirip teman sekelas!", "holding shaking light close to yellowed glass frame with horrified parted lips", "ultra close-up on widening eyes"),
            ("Semua murid di foto kelam itu punya ekspresi ketakutan persis sama supaya nggak ada yang berani pulang!", "stepping softly backward bumping dusty frame off hook with ragged nervous breaths", "high-angle oblique shot"),
            ("Mendadak lonceng sekolah kuno berdering nyaring dari ujung terowongan... diikuti langkah sepatu lari mengejar!", "whipping flashlight beam down misty colonnade spotting tall dark rushing silhouette", "wide dynamic action panorama"),
            ("Demi menyelamatkan nyawa, gue melompat ke lift lalu menekan tombol tutup sekuatnya sampai jari memutih!", "jabbing control panel fiercely in desperate crouched lean while watching doorway gap", "medium three-quarter reaction shot"),
            ("Pintu baja akhirnya terbanting menutup rapat tepat satu detik sebelum lengan hitam pucat meraih celah lift!", "collapsing breathless against cool steel rear wall eyes fixed on shut seam", "over-the-shoulder intense standoff shot"),
            ("Gue selamat sampai lobi, namun besok paginya tombol minus satu hilang bersih! Berani naik lift malam?", "glancing nervously backward inside normal sunny lobby adjusting heavy school backpack", "low-angle heroic medium shot"),
        ],
    },
    "koin_30_detik": {
        "env_key": "living_room_warm",
        "character_sheet": "Bagas, 21yo Indonesian man, tousled short dark hair, casual maroon hoodie, denim jeans",
        "objective": "Menghentikan cegukan adik balita sebelum lima menit habis agar keluarganya terbebas dari pengulangan waktu tiga puluh detik.",
        "mystery": "Bagaimana cara menghentikan lingkaran waktu berulang akibat koin antik tertelan tanpa melukai sang adik?",
        "hook_3s": "Koin seribu tua ini bisa memutar waktu tiga puluh detik... sampai ketelan adik balita gue!",
        "visual_concept": "Ruang keluarga hangat dengan riak cahaya emas saat waktu mundur 30 detik berulang setiap kali adik cegukan.",
        "scenes": [
            ("Koin seribu tua ini bisa memutar waktu tiga puluh detik... sampai ketelan adik balita gue!", "kneeling frantically beside playmat staring wide-eyed at grinning toddler holding empty bowl", "tight angled close-up"),
            ("Padahal kemarin koin warisan kakek ini sukses mengembalikan gelas kopi mama yang sempat pecah berantakan!", "flipping shimmering golden coin smoothly upward catching intact ceramic mug mid-air", "medium three-quarter tracking angle"),
            ("Awalnya hidup gue berasa pakai cheat... salah jawab pertanyaan dosen? Tinggal putar balik tiga puluh detik!", "lounging slyly sideways against doorway tossing antique coin lightly with triumphant grin", "wide three-quarter establishing shot"),
            ("Tapi bencana paling kacau kejadian sore ini karena gue teledor meninggalkan koin di atas meja.", "halting abruptly in hallway glancing stunned at empty wooden coffee table corner", "high-angle oblique shot"),
            ("Pas gue menoleh panik ke karpet mainan, adik kecil gue barusan menelan koinnya bulat-bulat!", "lunging sideways onto rug holding cheek in pure comedic horror facing innocent toddler", "medium two-shot three-quarter frame"),
            ("Detik itu juga setiap kali adik cegukan: HIK! Waktu seisi rumah langsung mundur tiga puluh detik!", "ducking clumsily in mid-stride as colorful toy blocks leap backward into tidy stacks", "low-angle dramatic tilt shot"),
            ("Sudah lima kali berturut-turut mama masuk pintu membawa belanjaan... lalu kaget balik lagi ke teras!", "watching bewildered mother enter doorway identically again holding heavy grocery bags", "over-the-shoulder perspective shot"),
            ("Kalau cegukannya nggak berhenti lima menit lagi, keluarga kami terjebak di jam lima sampai kiamat!", "sprinting urgently around sofa dodging flying plastic toys as wall clock spins backward", "wide dynamic action panorama"),
            ("Supaya cegukannya reda, gue mengebut ke dapur menuang air hangat sambil mengelus punggungnya pelan!", "pouring steaming mug hurriedly in angled lean biting lower lip in rising panic", "dynamic dutch-angle close-up"),
            ("Setiap detik terasa kayak ujian hidup... gue menghitung mundur sebelum dorongan cegukan berikutnya datang!", "kneeling gently holding tiny glass to toddler lips with wide concentrated anxious eyes", "ultra close-up on widening eyes"),
            ("Hufft... tepat detik kedua puluh sembilan cegukannya akhirnya berhenti sehingga jam berjalan normal lagi!", "slumping exhausted against plush sofa laughing relieved while playful toddler giggles happily", "over-the-shoulder intense standoff shot"),
            ("Kalau punya kekuatan mengulang tiga puluh detik begini, momen apa yang paling pengen kalian ulang?", "tilting chin playfully forward smiling brightly inside cozy sunlit living room", "low-angle heroic medium shot"),
        ],
    },
    "pantulan_cermin": {
        "env_key": "bedroom_thriller",
        "character_sheet": "Kevin, 21yo Indonesian university student, dark side-parted hair, black cotton t-shirt",
        "objective": "Memastikan apakah bayangan di cermin memang bergerak sendiri dan kabur keluar apartemen sebelum kaca pecah menembus ruang.",
        "mystery": "Mengapa pantulan cermin Kevin berhenti mengikuti gerakannya dan berusaha menembus keluar ke dunia nyata?",
        "hook_3s": "Awalnya pantulan cermin gue cuma telat sepersekian detik... sampai malam ini dia berhenti mengikuti gue!",
        "visual_concept": "Horor psikologis kamar mandi dingin biru-abu fokus pada gerakan mata pantulan cermin dan retakan kaca menonjol keluar.",
        "scenes": [
            ("Awalnya pantulan cermin gue cuma telat sepersekian detik... sampai malam ini dia berhenti mengikuti gue!", "frozen mid-turn over left shoulder staring horrified at grinning reflection inside bathroom glass", "over-the-shoulder perspective shot"),
            ("Dua malam lalu gue kira mata lelah karena melihat tangan pantulan telat turun setelah gue bergerak.", "leaning close to wet sink waving right fingers slowly watching sluggish mirror double", "medium three-quarter tracking angle"),
            ("Kemarin jeda keterlambatannya makin parah... sikat gigi sudah ditaruh, pantulan malah masih berkumur!", "gripping cold porcelain counter tilting furrowed head toward brightly lit bathroom mirror", "tight angled close-up"),
            ("Bulu kuduk langsung berdiri saat gue berkedip cepat... tapi mata di cermin melek lebar diam!", "narrowing sleepless bloodshot eyes inches from gleaming mirror spotting unblinking stare back", "ultra close-up on widening eyes"),
            ("Supaya yakin bukan halusinasi, gue angkat tangan kanan pelan... pantulan malah menurunkan bahunya sambil menyeringai!", "backing slowly halfway into dim room raising trembling arm in terrifying asymmetric stance", "dynamic dutch-angle close-up"),
            ("Otak gue langsung memerintahkan kaki berlari cepat keluar kamar mandi menuju pintu apartemen!", "spinning abruptly away from bright sink doorway leaning forward into dark corridor", "wide three-quarter establishing shot"),
            ("Tapi tepat sebelum jari menekan saklar lampu... entah kenapa gue melirik lewat sudut mata!", "halting stiffly gripping plastic wall switch glancing fearfully backward toward mirror edge", "high-angle oblique shot"),
            ("Darah gue mendadak berhenti mengalir karena di balik cermin dia tetap berdiri menghadap depan menatap gue!", "recoiling backward trembling violently watching sinister double refuse to turn around inside frame", "low-angle dramatic tilt shot"),
            ("Lebih gilanya lagi, dia melangkah mendekat... sampai kedua telapak tangannya menempel kuat di dalam kaca!", "stumbling low against hallway shoe rack as sinister silhouette presses palms against interior glass", "medium two-shot three-quarter frame"),
            ("Suara kaca berderit nyaring memecah sunyi saat retakan tajam mulai melengkung keluar menembus ruang!", "shielding face quickly in crouched recoil as spiderweb cracks bulge menacingly from mirror", "wide dynamic action panorama"),
            ("Demi menyelamatkan diri sebelum kaca jebol, gue membanting pintu lalu akhirnya selamat lari ke jalan ramai!", "bursting breathless past glass lobby exit looking desperately back toward upper dark floor", "over-the-shoulder intense standoff shot"),
            ("Sekarang coba kalian lirik cermin di sebelah... yakin pantulan itu benar-benar mengikuti gerakan kalian?", "leaning nervously under bright streetlamp eyeing viewer intently with chilled sidelong glance", "low-angle heroic medium shot"),
        ],
    },
    "skor_kejujuran": {
        "env_key": "cafe_drama",
        "character_sheet": "Lina, 20yo Indonesian young woman, sleek brown ponytail, tailored cream jacket",
        "objective": "Membongkar kebohongan di balik angka kejujuran pacarnya sebelum menerima janji palsu di malam ulang tahun.",
        "mystery": "Mengapa skor kejujuran seratus milik Dimas tiba-tiba retak menjadi angka dua saat mengucap janji setia?",
        "hook_3s": "Setelah operasi mata, muncul angka kejujuran nol sampai seratus... dan pacar gue mendadak jadi dua!",
        "visual_concept": "Drama modern estetik kafe malam; angka holografik emas '100' retak di udara menjadi merah terang '2' di atas senyum pacar.",
        "scenes": [
            ("Setelah operasi mata, muncul angka kejujuran nol sampai seratus... dan pacar gue mendadak jadi dua!", "sitting frozen sideways at candlelit cafe table staring wide-eyed above boyfriend head", "tight angled close-up"),
            ("Awalnya gue senang bisa melihat skor tulus di atas kepala setiap orang secara langsung.", "blinking curiously walking campus walkway seeing crisp floating numbers above passing students", "wide three-quarter establishing shot"),
            ("Penjual bakso langganan punya skor sembilan puluh sembilan yang selalu bikin hati gue terasa adem.", "leaning warmly forward paying smiling friendly vendor glowing bright emerald ninety-nine", "over-the-shoulder perspective shot"),
            ("Sahabat dekat di kampus rata-rata di atas delapan puluh lima... bikin gue bersyukur dikelilingi orang baik.", "laughing casually in three-quarter profile strolling past honest friends holding books", "medium two-shot three-quarter frame"),
            ("Yang paling membanggakan, pacar gue — Dimas — selalu menampilkan angka emas seratus sempurna tiap bertemu!", "clasping hands happily leaning forward across coffee table beneath golden glowing hundred", "medium three-quarter tracking angle"),
            ("Malam ulang tahun gue, Dimas membawa kotak kado merah sambil berjanji lembut tetap setia selamanya.", "smiling gently in soft candlelight as boyfriend slides velvet gift box over wood", "high-angle oblique shot"),
            ("Namun persis di kata 'setia' keluar dari mulutnya... angka emas seratus itu mendadak retak berantakan!", "jerking posture stiffly upright with widened hurt pupils watching holographic gold shatter", "dynamic dutch-angle close-up"),
            ("Kepingan cahaya berubah merah menyala tajam... menampilkan ANGKA DUA persis di atas senyum manisnya!", "trembling silently keeping motionless expression beneath blazing crimson two hovering mid-air", "ultra close-up on widening eyes"),
            ("Tangannya langsung bergetar panik saat sadar gue diam menatap kosong ke atas kepalanya yang memucat.", "leaning calmly back crossing arms gracefully observing nervous guilty sweat on opponent face", "over-the-shoulder intense standoff shot"),
            ("Saat ponselnya menyala di meja, satu pesan terbuka mengungkap dua tahun ini cuma demi proyek keluarga!", "glancing calmly down at exposed smartphone alert beside untouched velvet box without tears", "low-angle dramatic tilt shot"),
            ("Gue tersenyum lega karena kepalsuannya akhirnya terungkap tuntas, lalu pergi meninggalkan kado mahal itu.", "standing proudly sliding chair back smoothly leaving bewildered ex behind in warm room", "wide dynamic action panorama"),
            ("Kalau kalian dikasih kemampuan melihat skor kejujuran, siap menghadapi kenyataan sepahit apa pun nggak?", "walking confidently into brisk night boulevard turning jawline proudly under soft glow", "low-angle heroic medium shot"),
        ],
    },
    "paket_jam_usia": {
        "env_key": "dark_box",
        "character_sheet": "Rama, 25yo Indonesian young adult, tousled short dark hair, fitted dark navy jacket",
        "objective": "Melunasi utang keluarga lewat tombol penukar usia tanpa kehabisan sisa hidup sebelum semuanya terlambat.",
        "mystery": "Berapa harga asli di balik tombol merah satu miliar per tahun usia dan berapa sisa waktu Rama sebenarnya?",
        "hook_3s": "Kotak hitam salah alamat ini memberi penawaran gila: jual satu tahun umur seharga satu miliar!",
        "visual_concept": "Fantasi gelap apartemen temaram; sorot layar merah mesin penukar usia menyinari wajah lelah Rama di tengah godaan keserakahan.",
        "scenes": [
            ("Kotak hitam salah alamat ini memberi penawaran gila: jual satu tahun umur seharga satu miliar!", "crouching cautiously beside apartment door staring intently at sealed matte black device", "high-angle oblique shot"),
            ("Siang tadi pas lagi pusing dikejar utang keluarga, paket misterius ini tergeletak di depan pintu.", "glancing sideways down empty hallway lifting heavy strange metal parcel thoughtfully", "wide three-quarter establishing shot"),
            ("Di dalamnya cuma ada timbangan digital bertombol merah menyala bersama selembar surat perjanjian singkat:", "leaning elbows over wooden table carefully opening black hinged lid beneath desk lamp", "over-the-shoulder perspective shot"),
            ("'Satu tahun sisa usia kamu bernilai satu miliar tunai. Tekan tombol merah untuk transaksi pertama.'", "squinting sharply forward examining crimson glowing digital text etched inside metal cover", "tight angled close-up"),
            ("Gue ketawa sinis mengira cuma jebakan konten iseng... lalu menekan tombol merahnya tanpa pikir panjang!", "smirking dryly tilting head aside casually jabbing protruding red glass button once", "medium three-quarter tracking angle"),
            ("Tiga detik kemudian mesin berbunyi TING... dan ponsel bergetar saldo masuk SATU MILIAR RUPIAH!", "staggering back clutching shaking phone in both palms with bulging wide unbelieving eyes", "dynamic dutch-angle close-up"),
            ("Namun pas melirik cermin wastafel, sehelai rambut di pelipis mendadak memutih perak sempurna!", "leaning abruptly over porcelain sink pinching sudden pale white strand with terrified fingers", "ultra close-up on widening eyes"),
            ("Awalnya satu tahun terasa murah karena semua utang lunas dan ibu akhirnya berobat tanpa pusing biaya.", "gazing softly sideways toward framed smiling mother portrait beside crisp paid medical receipts", "medium three-quarter reaction shot"),
            ("Masalahnya kotak hitam ini nggak mau pergi... tiap malam suaranya menggoda tangan gue terus menekan!", "sitting hunched alone in midnight shadows staring helplessly at tempting red glow", "low-angle dramatic tilt shot"),
            ("Dalam sebulan gue menekan terlalu sering demi gaya hidup mewah tanpa pernah mengecek sisa waktu.", "loosening collar nervously pacing small dark room drenched in pale neon blue reflections", "wide dynamic action panorama"),
            ("Malam ini pas gue memberanikan diri memeriksa layar belakang... akhirnya terungkap: 'SISA WAKTU: TIGA TAHUN.'", "slumping stiffly backward against wooden chair grasping trembling edge over glowing red counter", "over-the-shoulder intense standoff shot"),
            ("Sekarang kotak ini gue taruh di depan kalian! Berani menjual berapa tahun umur demi uang?", "sliding sleek ominous black box slowly forward across dark wood in dramatic three-quarter lean", "low-angle heroic medium shot"),
        ],
    },

    # === ARAH 2: NARATOR ORANG KETIGA ("Nyeritain Seseorang" — Latar Luas & Dewasa) ===
    "mercusuar_terakhir": {
        "env_key": "storm_lighthouse",
        "character_sheet": "Pak Darma, 58yo weathered Indonesian lighthouse keeper, yellow rain slicker, dark knit cap",
        "objective": "Membelokkan secara manual tuas lensa mercusuar yang macet demi memandu kapal KM Nusantara melewati selat aman sebelum menghantam karang.",
        "mystery": "Mengapa kapal yang tenggelam bersama kakak Pak Darma pada 1994 mengirim sinyal SOS lagi saat badai, dan bagaimana janjinya terjawab?",
        "hook_3s": "Tiga dekade setelah kakaknya hilang tenggelam, malam ini Pak Darma melihat lagi sinyal kapal tahun sembilan empat!",
        "visual_concept": "Badai lautan ganas menabrak mercusuar batu; cahaya lentera emas beradu kabut dingin dan siluet kapal berkarat raksasa.",
        "scenes": [
            ("Tiga dekade setelah kakaknya hilang tenggelam, malam ini Pak Darma melihat lagi sinyal kapal tahun sembilan empat!", "leaning tensely forward gripping brass storm telescope beside fogged tower glass", "tight angled close-up"),
            ("Sejak tragedi lampu menara mati dulu, ia menjaga mercusuar dengan sumpah jangan biarkan kapal mana pun tersesat lagi.", "bracing booted feet wide in three-quarter posture overlooking churning dark midnight ocean", "wide three-quarter establishing shot"),
            ("Di balik badai dua mil jauhnya, berkedip lampu putih... tiga pendek, tiga panjang, tiga pendek berulang!", "pressing weathered knuckles against rain-streaked glass spotting pulsing distant white dots", "over-the-shoulder perspective shot"),
            ("Saat kilat menyambar langit, lensa teropongnya menangkap jelas tulisan lambung tua: KM Nusantara yang sudah tenggelam!", "hunching intensely over dark glass lens spotting faded painted Nusantara hull name", "high-angle oblique shot"),
            ("Padahal bangkai kapal penumpang itu sudah berkarat di dasar laut, tapi bayangannya melaju lurus menuju karang tajam!", "gripping frayed brass rail firmly with pale startled eyes glowing warmly beneath oil lamp", "dynamic dutch-angle close-up"),
            ("Radio pantai putus tersambar petir... sementara motor pemutar lampu menara ikut mati membekukan sorot ke arah karang!", "spinning swiftly toward stalled lantern gear sparking wildly in shadowy upper chamber", "medium three-quarter tracking angle"),
            ("Jika cahaya tak segera ia belokkan ke selat dalam, kapal berhantu itu mengulang tabrakan maut seperti dulu!", "stepping briskly beneath locked colossal glass prism eyeing jammed gears in dread", "low-angle dramatic tilt shot"),
            ("Demi menuntaskan sumpahnya, Pak Darma mematikan listrik lalu memanjat gear menara menarik tuas besi dua ratus kilogram!", "straining hunched shoulders violently gripping rusted iron lever amidst showering sparks", "wide dynamic action panorama"),
            ("Otot tangannya gemetar menahan badai demi memutar arah sorot lampu tunggal beberapa derajat ke alur aman!", "gritting teeth fiercely leaning entire bodyweight backward against groaning brass gear", "medium three-quarter reaction shot"),
            ("Lima meter sebelum menyentuh karang, cahaya emas menembus selat... kapal berbelok selamat lalu lenyap ke kabut!", "shielding squinting eyes beside dazzling golden beam as spectral ship passes safely", "over-the-shoulder intense standoff shot"),
            ("Esok paginya di tangga batu tergeletak pelampung basah KM Nusantara bertuliskan pesan garam: 'Jalur aman, janjimu lunas.'", "kneeling gently along damp mossy stone steps touching weathered lifebuoy with quiet awe", "low-angle heroic medium shot"),
            ("Ternyata sinyal semalam memandu pelayaran terakhir kakaknya sampai tenang. Berani menjaga mercusuar sendirian tengah badai?", "gazing thoughtfully sideways over calm sunlit horizon beneath drifting morning sea mist", "ultra close-up on widening eyes"),
        ],
    },
    "tukang_jam_stasiun": {
        "env_key": "vintage_station",
        "character_sheet": "Pak Hendra, 65yo gentle Indonesian watchmaker, brass round spectacles, brown tweed vest",
        "objective": "Menahan paksa rantai roda gigi menara jam guna menghentikan waktu sebelum kereta penumpang jatuh ke jembatan yang runtuh.",
        "mystery": "Mengapa menara jam stasiun sanggup membekukan gerak kereta ekspres, dan pengorbanan apa yang menghentikannya selamanya?",
        "hook_3s": "Setiap Pak Hendra menahan jarum menara jam stasiun itu, seluruh kereta ekspres ikut berhenti di udara!",
        "visual_concept": "Stasiun kereta klasik bernuansa senja keemasan; makro roda gigi kuningan raksasa berpadu ketegangan di peron kereta api.",
        "scenes": [
            ("Setiap Pak Hendra menahan jarum menara jam stasiun itu, seluruh kereta ekspres ikut berhenti di udara!", "bracing wrinkled palms gently against towering bronze clock gear glancing nervously below", "tight angled close-up"),
            ("Empat puluh tahun merawat jam stasiun kota kecil, pria sepuh ini menyadari jam menara itu mengendalikan waktu setempat.", "adjusting tiny brass cog carefully on dusty wooden workbench bathed in sunset glow", "wide three-quarter establishing shot"),
            ("Rahasia itu terungkap saat ia tak sengaja menahan roda jam demi menyelamatkan seorang ibu yang mengejar gerbong terakhir.", "leaning happily past arched glass tower frame seeing frozen passengers smile below", "over-the-shoulder perspective shot"),
            ("Sejak sore itu ia berjanji hanya menggunakan kekuatan menara tersebut jika nyawa penumpang benar-benar terancam bahaya maut.", "wiping antique silver pocket watch thoughtfully with calm solemn expression in shadows", "high-angle oblique shot"),
            ("Namun petang ini pukul lima kurang dua, telegram darurat stasiun berbunyi nyaring: jembatan baja di depan baru runtuh!", "snatching crimson telegraph slip off desk leaning forward in startled urgency", "dynamic dutch-angle close-up"),
            ("Celakanya kereta ekspres penuh keluarga sudah melaju keluar bukit... mustahil sempat berhenti hanya lewat sinyal biasa!", "peering frantically through misty window seeing dark steam train barrel across valley", "wide dynamic action panorama"),
            ("Demi menghentikan waktu lagi sebelum kereta mencapai jurang, Pak Hendra memanjat balok menara menuju rantai pemberat utama!", "climbing steep dusty timber rafters briskly despite trembling knees in urgent lean", "low-angle dramatic tilt shot"),
            ("Dengan seluruh sisa tenaga, ia mencengkeram erat rantai besi berat meski telapak tangannya tergores keras!", "wrapping weathered bleeding arms around massive clanking iron chain straining backward fiercely", "medium three-quarter tracking angle"),
            ("Roda kuningan menjerit memercikkan api biru... hingga jarum menit raksasa berhasil berhenti tepat di angka lima!", "clenching teeth fiercely holding locked bronze spokes amidst showering golden sparks", "medium three-quarter reaction shot"),
            ("Sekejap asap dan roda kereta ikut membatu diam di rel, memberi waktu petugas menyalakan suar merah darurat!", "watching relieved worker race rapidly along frozen tracks lighting blazing red flares", "over-the-shoulder intense standoff shot"),
            ("Saat rantai dilepas dan waktu berjalan lagi, kereta akhirnya selamat berhenti tepat tiga meter sebelum bibir jurang!", "sagging peacefully onto wooden platform exhaling deep tearful relief watching train halt", "low-angle heroic medium shot"),
            ("Roda utama menara jam pun retak berhenti selamanya menebus satu penyelamatan terakhir. Layakkah pengorbanan Pak Hendra dikenang?", "gazing gently downward at grateful passengers smiling toward silent sunlit clock tower", "ultra close-up on widening eyes"),
        ],
    },
    "kurir_malam_alamat_kosong": {
        "env_key": "burned_suburb",
        "character_sheet": "Rian, 24yo tired Indonesian courier, dark green damp jacket, open-face black helmet",
        "objective": "Menuntaskan pengantaran paket kotak kenangan ke rumah terbakar No. 13 demi bayaran tunai obat adiknya.",
        "mystery": "Mengapa ada orderan menuju rumah hangus kosong 10 tahun lalu, dan apa isi kotak yang membuat pengirim membayarnya lunas?",
        "hook_3s": "Demi biaya operasi adiknya, Rian wajib mengantar satu paket ke rumah terbakar yang kosong sepuluh tahun!",
        "visual_concept": "Horor urban jalanan berkabut malam hari; sorot tunggal lampu motor kurir menembus reruntuhan komplek tua yang hangus.",
        "scenes": [
            ("Demi biaya operasi adiknya, Rian wajib mengantar satu paket ke rumah terbakar yang kosong sepuluh tahun!", "hunched tightly over vibrating handlebars cutting lonely motorcycle headlight through fog", "wide three-quarter establishing shot"),
            ("Pada resi tertulis jelas isinya: kotak abu kenangan dan jam saku mendiang ayah pemilik rumah nomor tiga belas.", "glancing anxiously over shoulder toward soggy insulated delivery bag strapped firmly behind", "over-the-shoulder perspective shot"),
            ("Ongkos tunai lima kali lipat membuat Rian nekad berangkat malam ini agar besok pagi resep adiknya terbeli.", "tilting helmet visor slightly down studying flickering bright blue GPS arrow in fog", "tight angled close-up"),
            ("Penjaga warung pertigaan berteriak melarangnya masuk karena keluarga pemilik rumah sudah tiada sejak kebakaran besar silam!", "pausing cautiously beside darkened empty intersection clutching cold brake lever tightly", "high-angle oblique shot"),
            ("Namun mengingat adiknya terbaring lemah di rumah sakit, Rian tetap memacu motor melewati pagar besi berkarat.", "gripping throttle firmly in tight three-quarter lean rolling slowly past rusted gate", "medium three-quarter tracking angle"),
            ("Di halaman gelap berdiri rumah hangus menghitam jelaga tanpa satu pun lampu menyala dari lantai bawah maupun atas.", "craning neck nervously upward stepping off scooter holding heavy taped parcel firmly", "low-angle dramatic tilt shot"),
            ("Baru saja Rian melangkah ke teras berdebu, terdengar ketukan tiga kali dari balik kaca jendela yang pecah!", "freezing dead upright shifting trembling helmet slowly toward shattered glass frame", "dynamic dutch-angle close-up"),
            ("Darah Rian serasa membeku saat pintu kayu lapuk berderit terbuka beberapa sentimeter menyisakan celah gelap!", "stepping half-pace backward clutching package near chest spotting pale still fingers", "ultra close-up on widening eyes"),
            ("Meski gemetar ketakutan, ia tetap menuntaskan misinya meletakkan kotak kenangan itu rapi di depan pintu lalu mundur pelan.", "setting neat cardboard parcel down carefully in tense crouched retreat down mossy steps", "medium three-quarter reaction shot"),
            ("Tiba-tiba suara lirih menjawab tenang dari balik pintu: 'Akhirnya barang ayahku pulang... terima kasih sudah jujur mengantar.'", "spinning frantically backward climbing motorcycle seat with cold sweat streaking jawline", "over-the-shoulder intense standoff shot"),
            ("Saat menoleh terakhir, pintu rumah kembali tertutup rapat... namun amplop uang operasi terselip utuh di keranjang motor!", "staring amazed downward at neatly tied stack of banknotes inside wire basket", "wide dynamic action panorama"),
            ("Ternyata arwah pemilik rumah cuma menunggu barang terakhirnya kembali sebelum pergi tenang. Berani ambil orderan ini?", "speeding toward brightening dawn highway glancing uneasily inside curved side mirror", "low-angle heroic medium shot"),
        ],
    },
    "pelukis_wajah_asing": {
        "env_key": "harbor_sketch",
        "character_sheet": "Maya, 29yo Indonesian artist, wavy dark hair, warm mustard sweater, smudged charcoal sketchbook",
        "objective": "Melacak petunjuk tersembunyi di dalam sketsa arang demi menyelamatkan suaminya sebelum kapal pagi celaka.",
        "mystery": "Mengapa sketsa wajah yang Maya gambar di dermaga meramalkan hilangnya korban besok pagi, termasuk suaminya?",
        "hook_3s": "Setiap orang asing yang dilukis Maya di dermaga selalu menghilang besoknya... sampai pagi ini ia menggambar suaminya!",
        "visual_concept": "Drama psikologis bergaya lukisan arang & cat minyak pelabuhan berkabut; transisi goresan pensil sketsa menjadi realita mencekam.",
        "scenes": [
            ("Setiap orang asing yang dilukis Maya di dermaga selalu menghilang besoknya... sampai pagi ini ia menggambar suaminya!", "leaning sharply over dining table staring wide-eyed at crisp charcoal sketch of smiling husband", "tight angled close-up"),
            ("Di bangku kayu pelabuhan berkabut, Maya terbiasa menggambar wajah orang asing sambil merenung mencari inspirasi.", "sitting twisted slightly on damp wooden pier bench shading pad lightly with black pencil", "wide three-quarter establishing shot"),
            ("Awalnya ia mengira kebetulan... sampai berita malam menampilkan wajah nelayan hilang persis di tempat sketsanya digambar!", "freezing with porcelain teacup tilted near chin staring stunned at bright television frame", "over-the-shoulder perspective shot"),
            ("Ketika dua korban kapal berikutnya berasal dari buku gambar yang sama, Maya sadar sketsanya membawa firasat bahaya.", "spreading creased newspaper clippings anxiously across wooden desk flipping shadowed pages", "high-angle oblique shot"),
            ("Tak ingin melihat korban lagi, Maya membuang seluruh pensil arang ke tong sampah dan bersumpah berhenti melukis.", "hurling black pencils forcefully into galvanized bin gripping trembling fingers tightly", "low-angle dramatic tilt shot"),
            ("Namun subuh tadi ia terbangun kaget duduk tegak di kursi makan dengan jari penuh debu arang hitam!", "bolting awake abruptly in cold sweat gazing horrified at soot-stained trembling palms", "dynamic dutch-angle close-up"),
            ("Di atas meja tergeletak satu sketsa baru bergambar wajah suaminya sendiri, Bram, berdiri di dermaga berkabut!", "clutching table rim desperately with quivering parted lips tracing husband portrait", "ultra close-up on widening eyes"),
            ("Di sudut gambar tergores petunjuk penyelamatan: jam menara feri menunjuk tepat pukul tujuh lewat lima belas!", "leaning nose inches toward shaded background corner highlighting crisp painted clock hands", "medium three-quarter tracking angle"),
            ("Saat mengecek kamar tidur kosong, pesan Bram masuk mengabarkan ia baru saja menaiki kapal feri pagi!", "bursting through sunlit hallway grabbing car keys frantically checking glowing phone alert", "medium three-quarter reaction shot"),
            ("Demi menyelamatkan suaminya sebelum jam tujuh lima belas, Maya mengebut membelah kabut menuju dermaga utama!", "sprinting breathlessly along wet timber dock waving both arms wildly toward departing ferry", "wide dynamic action panorama"),
            ("Ia menarik paksa Bram turun dari dek... tepat lima menit sebelum mesin kapal mengalami kebocoran dan terbakar!", "clinging desperately onto shocked husband arm beside railing while ferry smoke erupts", "over-the-shoulder intense standoff shot"),
            ("Sketsa itu terbukti bukan kutukan pembawa maut, melainkan peringatan waktu untuk bertindak. Percaya firasat mimpi?", "holding husband hand calmly on clearing sunny boardwalk smiling tearfully at sea", "low-angle heroic medium shot"),
        ],
    },
    "masinis_kereta_terakhir": {
        "env_key": "tunnel_train",
        "character_sheet": "Bagus, 36yo sharp Indonesian train driver, crisp dark blue uniform, silver radio headset",
        "objective": "Mengungkap arti sinyal sosok misterius di gerbong terkunci dan mengerem kereta sebelum menabrak longsor batu terowongan.",
        "mystery": "Siapa pria berjaket teknisi putih di dalam gerbong delapan yang terkunci mati tanpa penumpang?",
        "hook_3s": "Gerbong delapan kereta malam selalu dikunci kosong... tapi kamera pengawas merekam pria berbaju putih mengetuk kaca!",
        "visual_concept": "Ketegangan lorong kereta cepat menembus terowongan gelap pegunungan; dominan lampu indikator merah kabin dan pantulan kaca sempit.",
        "scenes": [
            ("Gerbong delapan kereta malam selalu dikunci kosong... tapi kamera pengawas merekam pria berbaju putih mengetuk kaca!", "leaning tightly toward flickering green monitor gripping radio mic beside sweating jawline", "tight angled close-up"),
            ("Menurut cerita masinis senior, seragam teknisi putih itu milik Pak Budi yang gugur menjaga jalur terowongan silam.", "twisting heavy iron key cleanly in rear carriage door beside cold misty platform lamps", "wide three-quarter establishing shot"),
            ("Malam ini Bagus bertugas mengemudikan kereta terakhir melintasi tebing rawan longsor agar ratusan penumpang tiba selamat.", "seated slightly sideways inside steel cab tracking dark rails through sweeping headlights", "over-the-shoulder perspective shot"),
            ("Sesuai aturan, Bagus sendiri yang menggembok pintu gerbong kedelapan kosong sebelum kereta diberangkatkan pukul sebelas.", "turning visor sharply downward inspecting locked steel latch along darkened carriage platform", "high-angle oblique shot"),
            ("Tengah malam saat masuk terowongan tiga kilometer, sensor gerbong delapan berkedip merah dan sosok putih muncul di layar!", "narrowing focused eyes inches over static-filled screen showing pale uniformed figure", "ultra close-up on widening eyes"),
            ("Bagus langsung menelepon kondektur lewat radio agar segera memeriksa ke belakang, namun sinyal putus oleh statis!", "pressing headset receiver urgently to ear shouting firmly across roaring diesel engine sound", "dynamic dutch-angle close-up"),
            ("Tiba-tiba pria di layar menempelkan wajahnya ke kaca pengawas... menunjuk depan sambil menyilangkan kedua tangan!", "leaning sharply forward grasping steel throttle grip watching figure warn wildly on camera", "medium three-quarter tracking angle"),
            ("Bagus tersentak paham: tanda silang tangan itu sinyal darurat teknisi supaya kereta langsung berhenti sekarang juga!", "gripping cab windshield frame tensely hitting high-beam spotlight toward black tunnel curves", "low-angle dramatic tilt shot"),
            ("Saat lampu sorot utama menembus tikungan gelap... tampak longsoran batu raksasa menutup penuh seluruh jalur rel!", "flinching back horrified as glaring halogen beams hit colossal collapsed boulder pile", "wide dynamic action panorama"),
            ("Tanpa menunda sedetik pun, Bagus membanting tuas rem darurat sekuat tenaga hingga percikan api menerangi terowongan!", "throwing entire bodyweight backward across heavy brass brake lever amid fierce screeching sparks", "medium three-quarter reaction shot"),
            ("Kereta berdecit hebat lalu berhenti aman tepat lima meter di depan dinding batu yang nyaris menghancurkan semua gerbong!", "exhaling sharply slumped over console watching dust settle along safe steel headlights", "over-the-shoulder intense standoff shot"),
            ("Saat polisi memeriksa gerbong delapan ruangannya tetap kosong... namun foto pos jaga terbukti wajah Pak Budi! Percaya arwah penjaga?", "standing quietly beside empty dark carriage along clearing dawn tracks glancing thoughtfully", "low-angle heroic medium shot"),
        ],
    },
    "pembuat_roti_tengah_malam": {
        "env_key": "midnight_bakery",
        "character_sheet": "Bu Sari, 52yo gentle Indonesian baker, warm tied bun, flour-dusted cream apron, kind eyes",
        "objective": "Menjaga nyala lampu toko roti pukul satu pagi demi menampung dan menguatkan orang yang hampir menyerah di jembatan.",
        "mystery": "Mengapa Bu Sari rela buka di jam sepi tanpa mencari untung, dan siapa sosok di balik foto dinding tokonya?",
        "hook_3s": "Toko roti tua ujung jembatan ini baru buka jam satu pagi... khusus menyambut siapa pun yang hampir menyerah!",
        "visual_concept": "Estetik malam hangat di tepi jembatan sungai hujan; kontras jendela toko roti keemasan dengan dingin kelamnya jembatan besi.",
        "scenes": [
            ("Toko roti tua ujung jembatan ini baru buka jam satu pagi... khusus menyambut siapa pun yang hampir menyerah!", "sliding gleaming wooden tray forward beneath warm amber window facing cold rainy bridge", "wide three-quarter establishing shot"),
            ("Tujuh tahun warga heran melihat lampu etalase Bu Sari menyala di jam sunyi saat toko lain tutup rapat.", "switching warm brass lamp peacefully beside fogged storefront glass dripping night drizzle", "medium three-quarter tracking angle"),
            ("Alasannya bukan mencari untung, melainkan karena sepuluh tahun lalu putranya pergi sendirian di jembatan dingin seberang sana.", "pulling steaming golden bread pan gently from stone oven beside faded family portrait", "tight angled close-up"),
            ("Andai malam itu ada satu pintu hangat yang masih menyala, mungkin nasib putranya bisa berubah diselamatkan.", "gazing thoughtfully past misty bakery door toward lonely iron bridge shrouded in shadows", "over-the-shoulder perspective shot"),
            ("Karena janji penyesalan itulah, misi Bu Sari setiap dini hari sederhana: menjaga satu lampu harapan tetap menyala.", "bowing forehead quietly beside window setting crisp extra cups along wooden counter", "high-angle oblique shot"),
            ("Pukul dua lewat sepuluh malam ini, lonceng pintu berdenting saat pemuda basah kuyup melangkah masuk tertunduk.", "turning kindly sideways behind wooden counter welcoming shivering drenched young stranger", "medium two-shot three-quarter frame"),
            ("Tanpa menanyakan uang sama sekali, Bu Sari tersenyum hangat lalu mengangsurkan roti mentega dan cokelat panas.", "sliding steaming porcelain cocoa mug across oak table with comforting gentle posture", "low-angle dramatic tilt shot"),
            ("Di gigitan pertama roti lembut itu, tangis pemuda tersebut langsung pecah setelah berjam-jam berdiri di jembatan!", "listening sympathetically seated angled beside trembling crying young man hugging mug tightly", "dynamic dutch-angle close-up"),
            ("Ia bercerita baru diusir dari kosan karena utang usaha bangkrut dan merasa tak punya tujuan hidup lagi.", "resting reassuring comforting hand gently near crumpled soggy paper on warm tabletop", "ultra close-up on widening eyes"),
            ("Bu Sari sabar mendengar sampai subuh... lalu menyerahkan amplop berisi kunci kamar gudang dan lowongan kerja bengkel.", "sliding neat cream paper envelope quietly forward as soft dawn sky turns pale blue", "over-the-shoulder intense standoff shot"),
            ("Saat pemuda itu tersenyum keluar ke arah matahari pagi, foto dirinya ikut tertempel rapi di dinding ratusan penyintas lain!", "waving warmly beside memory wall filled with grateful smiling customer portraits", "wide dynamic action panorama"),
            ("Terjawab sudah mengapa toko roti ini tak pernah tutup sebelum fajar. Siapa pahlawan sunyi terbaik menurut kalian?", "wiping flour lightly from apron smiling brightly inside sunlit morning doorway", "low-angle heroic medium shot"),
        ],
    },
    "restorator_lukisan_tua": {
        "env_key": "museum_lab",
        "character_sheet": "Laras, 27yo meticulous Indonesian art restorer, dark glasses, magnification visor, white lab coat",
        "objective": "Membongkar pesan tersembunyi di balik cat lukisan tahun 1890 guna mengungkap nasib pelukis istana yang hilang.",
        "mystery": "Mengapa lukisan bangsawan berusia seabad mengeluarkan suara ketukan malam hari dan menyembunyikan jari pucat?",
        "hook_3s": "Saat mengupas cat lukisan bangsawan seratus tahun, Laras justru menemukan mata melotot mengintip di baliknya!",
        "visual_concept": "Ruang konservasi museum sunyi berbayangan tajam; lampu sorot fokus ke detail retak cat minyak tua menyingkap rahasia mengerikan.",
        "scenes": [
            ("Saat mengupas cat lukisan bangsawan seratus tahun, Laras justru menemukan mata melotot mengintip di baliknya!", "freezing stiffly mid-stroke beneath harsh lamp glare raising visor with widened horrified pupils", "tight angled close-up"),
            ("Malam itu ia bertugas membongkar misteri pelukis istana tahun delapan belas sembilan puluh yang hilang usai melukis potret ini.", "leaning patiently over wooden easel inside shadowy archive studio lit by one bulb", "wide three-quarter establishing shot"),
            ("Bingkai emas besar tersebut tak pernah laku dilelang karena pemilik lama sering mendengar suara goresan pelan dari arah kanvas.", "tilting skeptical eyebrow tracing carved ornate frame corner cautiously with gloved fingertips", "over-the-shoulder perspective shot"),
            ("Demi melihat lukisan aslinya, Laras menyapu lapisan pernis cokelat tua di permukaan kanvas menggunakan pelarut khusus.", "guiding slender cotton swab delicately sideways over cracked amber paint under magnifying glass", "medium three-quarter tracking angle"),
            ("Begitu debu pernis di sudut kanan terangkat bersih, tangannya membeku melihat jari pucat mencengkeram bingkai dari dalam!", "halting motionless above canvas spotlight spotting pale gray layer beneath peeling varnish", "dynamic dutch-angle close-up"),
            ("Yakin sang pelukis sengaja melukis pesan darurat di bawah cat bangsawan, ia langsung menyalakan pemindai sinar X!", "leaning visor dangerously close gliding sleek X-ray scanner over cracked oil canvas", "ultra close-up on widening eyes"),
            ("Layar laptop memutih menampilkan lapisan dasar mengejutkan: bukan potret indah, melainkan peta lorong rahasia gedung museum ini!", "leaning sharply sideways squinting intently at stark monochrome X-ray blueprint on screen", "medium three-quarter reaction shot"),
            ("Di tengah sketsa ruang bawah tanah tertulis nama pelukis 1890 itu beserta tanda panah menuju ruang arsip barat!", "pointing quivering gloved finger directly at hidden stone corridor plan beneath painted portrait", "low-angle dramatic tilt shot"),
            ("Belum sempat menelepon kepala kurator, suara ketukan berirama terdengar persis dari balik dinding bata ruang kerjanya!", "whipping round rapidly gripping flashlight beam toward damp cracked stone museum wall", "high-angle oblique shot"),
            ("Mengikuti peta sinar X tadi, Laras menemukan bekas pintu batu kecil di balik rak yang sengaja disemen rapat!", "pulling rolling archival shelf aside exposing freshly cracked mortar behind dusty stone wall", "over-the-shoulder intense standoff shot"),
            ("Esoknya tim arkeolog membongkar tembok bata tersebut dan menemukan studio rahasia sang pelukis beserta bukti pengkhianatan bangsawan dulu!", "stepping cautiously backward beside crumbled historic brickwork as bright camera flashes pop", "wide dynamic action panorama"),
            ("Misteri seabad akhirnya tuntas lewat petunjuk yang ia lukis sendiri sebelum lenyap. Berani lembur di museum malam ini?", "turning head slightly over lab shoulder squinting suspiciously along dim corridor", "low-angle heroic medium shot"),
        ],
    },
    "penyelam_palung_gelap": {
        "env_key": "deep_dam",
        "character_sheet": "Arman, 34yo seasoned Indonesian diver, heavy brass yellow diving helmet, black neoprene suit",
        "objective": "Memutus belitan kawat pada selang oksigen yang terjepit dan naik membawa bukti lokasi retakan bendungan sebelum napas habis.",
        "mystery": "Mengapa lonceng desa tenggelam ikut berbunyi di kedalaman empat puluh meter dan menyelamatkan penyelam yang terjebak?",
        "hook_3s": "Empat puluh meter di dasar waduk desa tenggelam, selang oksigen Arman terjepit tepat saat lonceng gereja berbunyi!",
        "visual_concept": "Survival bawah air pekat bernuansa hijau-biru penuh lumpur; sorot tunggal senter helm membelah reruntuhan desa tenggelam.",
        "scenes": [
            ("Empat puluh meter di dasar waduk desa tenggelam, selang oksigen Arman terjepit tepat saat lonceng gereja berbunyi!", "bracing heavy gloved hand against mossy concrete gripping tangled hose behind illuminated visor", "tight angled close-up"),
            ("Pagi itu Arman menyelam membawa misi memotret kebocoran pipa turbin bendungan sebelum tekanan air memicu banjir ke hilir.", "descending steadily along towering concrete dam wall sweeping narrow bright helmet flashlight beam", "wide three-quarter establishing shot"),
            ("Di balik kaca helm tebal, ia harus melintasi reruntuhan desa tenggelam yang dipenuhi kawat besi berkarat dan arus pusaran.", "gliding cautiously sideways past eerie submerged stone roof tiles drifting through murky silt", "high-angle oblique shot"),
            ("Baru saja senternya memotret celah katup bocor, arus air tiba-tiba berputar liar menyeret kakinya ke alun-alun tua!", "tilting wildly off-balance inside violent swirling vortex grabbing futilely at floating gravel", "low-angle dramatic tilt shot"),
            ("Kabel komunikasi bahunya langsung putus tergesek besi sementara getaran arus menggoyang bandul lonceng menara tua sampai berdentang!", "turning brass diving helmet abruptly toward towering mossy bell steeple vibrating underwater", "over-the-shoulder perspective shot"),
            ("Situasi makin kritis ketika lampu merah visor menyala tajam: selang udaranya terjepit balok, oksigen tinggal enam menit!", "widening frantic terrified eyes behind misting glass gauge flashing urgent red needle", "ultra close-up on widening eyes"),
            ("Karena radio mati total tanpa bantuan tim atas, satu-satunya cara bertahan hidup adalah memutus kawat pengikat itu sendiri.", "jerking hand desperately toward snapped dangling cord beside thigh sheath in dark water", "dynamic dutch-angle close-up"),
            ("Mengandalkan ketenangan dingin, ia mencabut pisau baja lalu menggesek sekuat tenaga belitan kawat di tengah lumpur pekat!", "crouching stubbornly across seabed sawing rusted wire fiercely amidst cloudy silt bursts", "medium three-quarter tracking angle"),
            ("Di menit kedua terakhir, kawat paling tebal akhirnya putus tepat sebelum isi tabung udaranya habis tersedot!", "wrenching trapped backpack free in desperate upward kick leaving twisted iron cage", "medium three-quarter reaction shot"),
            ("Getaran dentang lonceng kedua ternyata melepaskan kantong udara besar dari kubah menara menjadi pusaran gelembung naik ke atas!", "riding billowing silver bubble plume swiftly upward escaping dark looming ruins below", "wide dynamic action panorama"),
            ("Saat ditarik naik ke perahu dengan sisa oksigen satu persen, Arman segera menyerahkan foto lokasi kebocoran ke mandor!", "gasping greedily into crisp air leaning exhausted over inflatable rescue boat passing waterproof cam", "over-the-shoulder intense standoff shot"),
            ("Berkat fokus mencari jalan keluar dan kantong udara menara, nyawa dan bendungan terselamatkan! Masih tenang kalau sisa enam menit?", "sitting wrapped in foil emergency blanket staring quietly over calm glassy lake horizon", "low-angle heroic medium shot"),
        ],
    },
    "menu_warteg_tengah_malam": {
        "env_key": "midnight_bakery",
        "character_sheet": "Rani, 20yo sharp-eyed Indonesian college student, green canvas apron over hoodie, warm kitchen glow",
        "objective": "Membongkar siapa pemilik asli warteg hujan tengah malam dan mengapa setiap pengunjung membayar makanan dengan penyesalan nyata.",
        "mystery": "Mengapa warung makan sederhana itu hanya muncul saat hujan deras dan bisa membuat pelanggan berdamai dengan penyesalan?",
        "hook_3s": "Selama seminggu kerja jaga kasir warteg hujan ini, gue nggak pernah menerima selembar uang rupiah pun dari pembeli!",
        "visual_concept": "Suasana hangat warteg kayu tradisional di tengah hujan malam deras dengan kepulan uap lauk keemasan dan lampu jalan basah.",
        "scenes": [
            ("Selama seminggu kerja jaga kasir warteg hujan ini, gue nggak pernah menerima selembar uang rupiah pun dari pembeli!", "squinting suspiciously beside steamy wooden food showcase holding empty brass coin tray", "tight angled close-up"),
            ("Demi melunasi tunggakan kosan bulan ini, gue tetap menerima lowongan jaga malam dari Mbah Karto meski aturannya aneh.", "wiping wet zinc table patiently beneath hanging warm yellow bulb while rain lashes street", "wide three-quarter establishing shot"),
            ("Di papan menu kayu hanya tertulis tiga syarat: masuk saat hujan deras, makan hangat, lalu tulis satu penyesalan terdalam.", "tilting sideways tracing carved wooden menu board beside bubbling earthenware soup pot", "over-the-shoulder perspective shot"),
            ("Awalnya gue mengira Mbah Karto cuma orang tua nyentrik... sampai bapak berjas basah masuk dengan tangan gemetar.", "glancing sympathetically beside drenched exhausted visitor slumping quietly on long bench", "medium three-quarter reaction shot"),
            ("Setelah menyantap sop hangat, bapak itu menuliskan pengakuan singkat di kertas nota lalu langsung keluar sambil menangis lega.", "reaching curiously across stained wood counter lifting damp crumpled handwritten note slip", "medium three-quarter tracking angle"),
            ("Ajaibnya detik kertas nota itu masuk ke laci kasir, tinta penyesalannya berpendar emas lalu muncul amplop gaji pas di sakuku!", "freezing astonished staring wide-eyed at glowing warm ink fading inside open wooden drawer", "dynamic dutch-angle close-up"),
            ("Merasa penasaran ke mana semua catatan jujur itu pergi, malam keempat gue mengintip saat Mbah Karto menutup pintu dapur.", "leaning carefully around steaming curtain corner tracking frail elder steps silently", "high-angle oblique shot"),
            ("Di meja dapur belakang ternyata bertumpuk ratusan foto keluarga yang dulu tercerai-berai akibat kesombongan masa lalu!", "widening surprised pupils scanning dozens of smiling reunited portraits pinned beside stove", "over-the-shoulder intense standoff shot"),
            ("Bapak berjas semalam ternyata ayah kandung yang dua belas tahun gengsi meminta maaf kepada anaknya di perantauan.", "holding damp receipt closer recognizing family address matched with framed happy photo", "low-angle dramatic tilt shot"),
            ("Mbah Karto tersenyum tenang menjelaskan bahwa warung ini hanya menjadi jembatan bagi orang yang takut mengakui kesalahan.", "standing peacefully alongside gentle elder nodding respectfully inside warm humid kitchen", "medium three-quarter reaction shot"),
            ("Esok subuh hujan reda, warung kayu ikut menghilang meninggalkan amplop upah lengkap beserta pesan terima kasih hangat.", "stepping into cool golden dawn alley holding crisp white envelope beside empty wet lot", "wide dynamic action panorama"),
            ("Ternyata hidangan paling mengenyangkan bukan lauk mahal, melainkan keberanian berdamai dengan diri sendiri. Penyesalan apa yang mau kalian lepaskan?", "smiling softly toward clear morning sky tucking warm wooden keepsake spoon safely inside apron", "low-angle heroic medium shot"),
        ],
    },
    "tukang_kunci_panggilan": {
        "env_key": "dark_box",
        "character_sheet": "Dani, 23yo alert Indonesian locksmith, navy utility vest, brass pick set pouch, focused eyes",
        "objective": "Membuka peti baja misterius tanpa lubang kunci sesuai pesanan klien malam sekaligus menyelamatkan diri dari jebakan rumah kosong.",
        "mystery": "Mengapa klien misterius membayar mahal untuk membuka peti baja tanpa lubang kunci yang justru berukir nama Dani sendiri?",
        "hook_3s": "Panggilan darurat jam dua pagi membawaku ke rumah kosong untuk membuka peti baja yang sama sekali nggak punya lubang kunci!",
        "visual_concept": "Ruang tamu rumah tua dingin bercahaya senter kepala dan pantulan kuningan alat kunci di atas peti baja berukir.",
        "scenes": [
            ("Panggilan darurat jam dua pagi membawaku ke rumah kosong untuk membuka peti baja yang sama sekali nggak punya lubang kunci!", "crouching tensely beside sealed brushed steel chest sweeping bright headlamp across smooth lid", "tight angled close-up"),
            ("Bayaran tiga juta tunai membuat gue nekat berangkat sendirian menembus gerimis meski alamat pengirimnya terasa asing.", "gripping heavy canvas tool roll stepping cautiously past creaking iron porch gate", "wide three-quarter establishing shot"),
            ("Anehnya pintu utama rumah sudah tidak dikunci, sedangkan di ruang tengah tergeletak peti besi dingin dengan lima dial putar.", "kneeling sideways adjusting brass stethoscope carefully against metallic dial notches", "over-the-shoulder perspective shot"),
            ("Supaya tahu pola klik mekanis di dalamnya, gue menempelkan stetoskop kuningan sambil memutar pelan roda pertama.", "squinting sharp focused gaze listening intently for tiny inner spring tumbler clicks", "medium three-quarter tracking angle"),
            ("Tiba-tiba suara derit pintu belakang membeku di telinga... ada seseorang baru saja memutus aliran listrik dari kotak luar!", "whipping head abruptly toward pitch black hallway clicking headlamp onto high beam", "dynamic dutch-angle close-up"),
            ("Saat lampu senter menyorot sisi peti, darah gue mendadak dingin melihat goresan halus di pelat bawahnya!", "tilting lantern beam downward illuminating faint engraved childhood birth name etched cleanly", "low-angle dramatic tilt shot"),
            ("Angka kombinasi peti ini bukan kode acak, melainkan tanggal ulang tahun mendiang paman gue yang dulu berprofesi pembuat brankas!", "backing half-step astonished staring at familiar workshop hallmark stamped beside steel hinge", "medium three-quarter reaction shot"),
            ("Langkah kaki cepat mendekat dari lorong samping untuk merebut peti itu sebelum gue sempat membuka kunci keempat!", "bracing shoulder defensively beside oak desk snatching heavy steel tension wrench rapidly", "high-angle oblique shot"),
            ("Mengingat trik putaran terbalik warisan paman, jari gue memutar tiga dial sekaligus berlawanan arah jarum jam!", "twisting remaining brass knobs swiftly under rushing shadow breath behind hallway doorframe", "wide dynamic action panorama"),
            ("Krak! Tutup baja terbuka menampakkan akta tanah rumah keluarga kami yang dulu dicuri oleh mitra usaha licik!", "lifting glowing brass latch pulling folded original deed envelope smoothly from velvet tray", "over-the-shoulder intense standoff shot"),
            ("Begitu sirene satpam komplek berbunyi karena sensor jendela gue picu sengaja, pencuri bayangan itu langsung lari terbirit ke kebun!", "watching fleeing hooded shadow vault rusted fence beneath flashing patrol beacon outside", "wide three-quarter establishing shot"),
            ("Terbukti keahlian kecil yang diremehkan orang justru mengembalikan hak keluarga malam ini. Rahasia apa yang tersimpan di rumah kalian?", "standing tall gripping recovered brass wrench under pale dawn porch light with calm pride", "low-angle heroic medium shot"),
        ],
    },
    "penyetem_piano_gedung_tua": {
        "env_key": "museum_lab",
        "character_sheet": "Pak Baskoro, 58yo dignified blind Indonesian piano tuner, dark tinted glasses, neatly pressed charcoal vest",
        "objective": "Menyelesaikan penyeteman piano konser tua sekaligus membongkar pesan suara tersembunyi dari balik tuts yang mati sebelum gedung dirobohkan.",
        "mystery": "Mengapa satu tuts rendah di piano tua selalu membisu dan memicu gema tersembunyi di balik dinding panggung gedung konser?",
        "hook_3s": "Saat menyetem piano tua gedung konser yang mau diruntuhkan besok, satu tuts mati justru menjawab dengan ketukan balik dari dalam tembok!",
        "visual_concept": "Aula konser kayu tua berdebu disorot berkas cahaya jendela tinggi; fokus visual makro senar piano tembaga dan kepekaan indra suara.",
        "scenes": [
            ("Saat menyetem piano tua gedung konser yang mau diruntuhkan besok, satu tuts mati justru menjawab dengan ketukan balik dari dalam tembok!", "freezing upright above gleaming ivory keys tilting alert ear closely toward hollow wooden wall", "tight angled close-up"),
            ("Sejak kehilangan penglihatan dua dekade lalu, pendengaran tajam Pak Baskoro menjadi satu-satunya senjata untuk merawat suara instrumen langka.", "sliding sensitive fingers gracefully along dust-flecked walnut piano frame under tall sunlit dustbeam", "wide three-quarter establishing shot"),
            ("Mandor proyek memberinya waktu dua jam memeriksa piano panggung sebelum alat berat datang meratakan bangunan bersejarah itu.", "adjusting brass tuning fork calmly beside heavy velvet stage curtains lit by amber shaft", "over-the-shoulder perspective shot"),
            ("Setiap nada di oktaf tengah berbunyi jernih... kecuali tuts rendah yang senarnya tersangkut benda logam kecil tak lazim.", "leaning ear curiously beside lifted black lid feeling taut copper wire vibration softly", "medium three-quarter tracking angle"),
            ("Demi membebaskan suara tuts tersebut, beliau meraba celah palu kayu lalu menarik sebuah garpu nada perak berukir tahun delapan enam.", "lifting tarnished antique tuning pin thoughtfully from cramped felt hammer slot with steady grip", "dynamic dutch-angle close-up"),
            ("Begitu tuts rendah kembali ditekan penuh, getaran frekuensi dalamnya menggetarkan panel kayu dinding panggung hingga bergeser dua sentimeter!", "turning head swiftly toward shifting oak stage paneling rattling quietly amid falling plaster dust", "low-angle dramatic tilt shot"),
            ("Karena penasaran sumber gema berongga di baliknya, Pak Baskoro mengetuk papan lantai sesuai irama nada dasar barusan.", "tapping rhythmic beats purposefully with wooden tuning wrench probing secret hollow stage cavity", "high-angle oblique shot"),
            ("Kait pengunci tua di balik panel akhirnya lepas terbuka, menyingkap ruang sempit bekas tempat persembunyian rekaman musik hilang!", "pulling swinging wooden panel wider breathing cool stale air floating past vintage reel canisters", "over-the-shoulder intense standoff shot"),
            ("Di rak ruang rahasia itu tersimpan ratusan piringan pita asli milik komponis pendiri gedung yang dituduh kabur puluhan tahun lalu!", "tracing raised embossed label letters gently across preserved archival audio tins with awe", "medium three-quarter reaction shot"),
            ("Mandor dan petugas museum yang dipanggil segera membuktikan kebenaran: sang komponis dulu menyelamatkan karyanya dari kebakaran panggung!", "standing calmly aside while amazed curator inspects glowing golden archival reels near stage", "wide dynamic action panorama"),
            ("Berkat temuan berharga itu, pemerintah membatalkan pembongkaran gedung konser dan menjadikannya monumen musik bersejarah kota.", "resting peaceful palm warmly atop polished grand piano corner beside sunny brass plaque", "wide three-quarter establishing shot"),
            ("Ketika mata tak mampu melihat, ketelitian hati membuktikan kebenaran yang terkubur puluhan tahun. Suara apa yang paling kalian rindukan?", "smiling serenely beneath warm golden spotlight resting fingers gracefully over resonant chord", "low-angle heroic medium shot"),
        ],
    },
    "penambal_ban_hutan_kabut": {
        "env_key": "rain_action",
        "character_sheet": "Darman, 41yo rugged Indonesian roadside tire mechanic, oil-stained olive flannel, bright orange safety vest",
        "objective": "Menuntaskan tambalan ban bus malam di tengah hutan berkabut sekaligus memastikan sumber suara ketukan dari dalam bagasi.",
        "mystery": "Mengapa bus antar kota berhenti minta ditambal pukul dua pagi tanpa satu pun penumpang, namun bagasinya berdetak hangat?",
        "hook_3s": "Pukul dua pagi di hutan pinus berkabut, bus malam berhenti minta tambal ban padahal seluruh kursinya kosong melompong!",
        "visual_concept": "Jalan menanjak hutan pinus berkabut dingin dengan sorot lampu merah belakang bus tua beradu percikan lampu senter montir.",
        "scenes": [
            ("Pukul dua pagi di hutan pinus berkabut, bus malam berhenti minta tambal ban padahal seluruh kursinya kosong melompong!", "squinting warily through drifting mist beside tall empty bus framing glowing red rear lights", "wide three-quarter establishing shot"),
            ("Karena bengkel pinggir jalannya satu-satunya yang buka dua puluh empat jam, Darman tetap membawa dongkrak besi ke pinggir aspal.", "hauling heavy hydraulic jack over shoulder along slick rain-darkened pine forest shoulder", "medium three-quarter tracking angle"),
            ("Sopir bertopi rendah hanya menunjuk roda kiri belakang tanpa berkata sepatah kata pun sebelum naik kembali menutup pintu kabin.", "tilting brow skeptically watching silent driver step back inside dimly shadowed front cabin", "over-the-shoulder perspective shot"),
            ("Saat memutar kunci baut roda yang kempis, punggung Darman merinding mendengar ketukan pelan berasal tepat dari pintu bagasi samping!", "freezing half-kneeling with heavy lug wrench hovering poised beside cold riveted luggage hatch", "tight angled close-up"),
            ("Awalnya ia mengira itu cuma suara dahan pinus terbawa angin... namun ketukan berikutnya berirama tiga kali memanggil minta tolong!", "pressing cautious ear tightly beside dusty aluminum side latch under eerie amber hazard blink", "dynamic dutch-angle close-up"),
            ("Sadar nyawa seseorang mungkin terancam di jalur hutan terpencil ini, Darman pura-pura mengetuk pelek ban sementara matanya mencari tuas bagasi.", "glancing alertly sideways gripping steel tire iron checking shadowed cab mirror reflection", "low-angle dramatic tilt shot"),
            ("Dengan alasan mengambil tekanan angin cadangan dari bengkel, ia menarik diam-diam pin pengunci luar pintu bagasi saat roda hampir selesai.", "sliding gloved thumb smoothly across rusted exterior latch pin hiding movement behind wheel arch", "high-angle oblique shot"),
            ("Begitu pintu bagasi terpentang terbuka, sorot senter menampakkan seekor anak beruang madu langka terikat di dalam peti penyelundup!", "staggering back shocked beaming flashlight onto trembling startled cub caged inside wooden crate", "over-the-shoulder intense standoff shot"),
            ("Ternyata kendaraan gelap tanpa penumpang ini sengaja dipakai komplotan pemburu liar menembus pos pengawas hutan di jam sepi!", "narrowing furious determined gaze locking wrench firmly while dark cabin door creaks open", "medium three-quarter reaction shot"),
            ("Sebelum sopir licik itu turun melarikan diri, Darman segera melepaskan udara sisa ban depan lalu menekan tombol darurat pos kehutanan!", "pulling air valve swiftly letting front tire collapse while shouting into rugged patrol radio", "wide dynamic action panorama"),
            ("Sepuluh menit berselang mobil polisi hutan tiba mengepung tanjakan, mengamankan penyelundup beserta anak beruang yang langsung dirawat petugas.", "standing relieved beside glowing emergency flares as ranger van secures rescued forest crate", "wide three-quarter establishing shot"),
            ("Keberanian memeriksa satu kejanggalan kecil berhasil menyelamatkan satwa langka dari tangan pemburu. Berani berhenti saat melihat hal ganjil?", "wiping grease calmly across flannel forearm beneath clearing starlit pine mist with firm resolve", "low-angle heroic medium shot"),
        ],
    },
    "arsitektur_lorong_lipat": {
        "env_key": "twilight_mirror",
        "character_sheet": "Mira, 24yo quiet Indonesian illustrator, cream knit sweater, carrying leather sketchbook",
        "objective": "Memastikan identitas anak pelambai di luar jendela tahun delapan puluhan dan mengantarkan surat tertundanya sebelum kamar dikosongkan.",
        "mystery": "Mengapa jendela kamar kos baru Mira memantulkan taman tahun delapan puluhan alih-alih gang sempit sebelah?",
        "hook_3s": "Jendela kamar kos baruku tidak menghadap tembok tetangga, melainkan taman sore tahun delapan puluhan lengkap dengan anak kecil melambai!",
        "visual_concept": "Kontras magis kamar kos abu-abu modern dengan cahaya jingga senja klasik tahun delapan puluhan di luar kusen kayu.",
        "scenes": [
            ("Jendela kamar kos baruku tidak menghadap tembok tetangga, melainkan taman sore tahun delapan puluhan lengkap dengan anak kecil melambai!", "squinting astonished beside cracked timber window framing golden sunset garden path outside", "tight angled close-up"),
            ("Padahal dari luar gang sempit tadi pagi, jendela kamar dua belas jelas menghadap rapat ke dinding bata gudang kayu.", "glancing confusedly backward across cramped modern studio floor holding copper room keys", "wide three-quarter establishing shot"),
            ("Supaya nggak gila sendirian mengira berhalusinasi, tujuan gue malam ini mengetuk kusen kaca itu buat menguji batasnya.", "leaning cautiously toward warm amber window glass holding trembling fingertips near latch", "over-the-shoulder perspective shot"),
            ("Begitu gerendel tembaga berbunyi klik, anak berseragam lawas di luar cepat menyelipkan sepucuk amplop lusuh lewat celah angin!", "catching crisp yellowed paper envelope gingerly through drifting warm dusty window breeze", "medium three-quarter tracking angle"),
            ("Di amplop tertulis alamat toko buku tua kota ini dengan pesan singkat: tolong antarkan sebelum ibu pindah rumah.", "turning worn ink handwriting curiously under modern desk lamp squinting sharply at postal stamp", "dynamic dutch-angle close-up"),
            ("Anehnya saat gue cek tanggal cap surat itu, tertulis tahun seribu sembilan ratus delapan puluh tiga—empat dekade silam!", "staggering back astonished clutching faded envelope against knit sleeve beneath cool moonlight", "low-angle dramatic tilt shot"),
            ("Esok paginya bermodal tekad penasaran, gue mencari alamat toko buku tua tersebut di ujung jalan pasar lama.", "walking briskly along sunlit bustling street holding vintage envelope toward old wooden sign", "high-angle oblique shot"),
            ("Di balik etalase berdebu, pemilik sepuh toko menangis gemetar saat mengenali tulisan tangan adiknya yang hilang waktu kecil.", "watching tearful elderly shopkeeper clutch faded letter softly over dusty counter", "over-the-shoulder intense standoff shot"),
            ("Ternyata dulu ibunya pindah mendadak sebelum surat permintaan maaf sempat dikirim, menyisakan rindu puluhan tahun yang tak terjawab.", "listening quietly with softened empathetic eyes leaning near sunlit oak counter", "medium three-quarter reaction shot"),
            ("Malam harinya saat tirai jendela kembali dibuka, anak di taman delapan puluhan itu tersenyum lega lalu melambaikan tangan pamit!", "leaning smoothly over sill watching smiling childhood figure turn peacefully down golden path", "wide dynamic action panorama"),
            ("Sejam berikutnya kaca jendela bergetar pelan kembali menampakkan tembok bata biasa karena urusan lama telah tuntas!", "blinking softly inside quiet normal dusk apartment touching cool solid windowpane calmly", "wide three-quarter establishing shot"),
            ("Akhirnya surat tertunda empat puluh tahun sampai tepat waktu lewat arsitektur aneh kamar kosan itu. Pesan apa yang belum sempat kalian sampaikan?", "turning calmly into soft evening room light holding neat clean sketchbook against chest", "low-angle heroic medium shot"),
        ],
    },
}


# Naskah Series Terkurasi Lengkap (12 adegan/part + Cliffhanger ultra close-up berdampak tinggi)
SERIES_VAULT = {
    "aura_nol_kronik": {
        1: {
            "episode_title": "Kepala Kosong di Hari Pengukuran Aura",
            "objective": "Melewati hari pengukuran aura sekolah sekaligus lolos hidup-hidup saat pasukan pembunuh memburu rahasia Proyek Nol.",
            "mystery": "Mengapa mesin pengukur aura meledak membaca kepala Raka yang kosong, dan siapa gadis berjaket ungu penolongnya?",
            "premise": "Raka diremehkan saat hari pengukuran aura nasional, tapi mesin pengukur mendadak meledak tepat membaca kepalanya!",
            "part_summary": "Saat pengukuran aura, kepala Raka nol sehingga ditertawakan, namun mesin scanner meledak mengeluarkan peringatan Proyek Nol.",
            "open_loop": "Siapa cewek berjaket ungu pemegang belati cahaya biru yang menyelamatkan Raka?",
            "lingering_anomaly": "Jarum scanner aula berputar ke angka minus justru memicu tulisan 'PROYEK NOL AKTIF', seakan alat itu memang menunggu Raka.",
            "cliffhanger": "Cewek berjaket ungu berbisik tajam: 'Lari sekarang! Mereka datang buat menghabisi kamu!'",
            "env_key": "school_aura",
            "scenes": [
                ("Di hari pengukuran aura se-kota ini, masa depan angkatan ditentukan oleh warna cahaya di atas kepala!", "standing tense in three-quarter posture overlooking bright auditorium filled with neon beams", "wide three-quarter establishing shot"),
                ("Sahabat gue Bimo dapat petir biru langka... sementara ketua kelas pamer aura emas ke wartawan!", "leaning casually beside glowing blue peer watching proud rival pose under spotlights", "medium two-shot three-quarter frame"),
                ("Pas giliran nama gue — Raka — dipanggil naik, satu aula langsung tertawa melihat kepala kosong!", "lowering shoulders stiffly ascending bright wooden stage beneath empty mocking overhead glare", "high-angle oblique shot"),
                ("Guru pengawas langsung mengecap gue sebagai manusia nol aura pertama karena tak ada cahaya muncul.", "clenching trembling jaw in three-quarter profile ignoring stern teacher stamping clipboard", "tight angled close-up"),
                ("Gue sudah bersiap turun menahan malu... tapi operator memaksa memakai helm scanner supaya hasilnya terbukti!", "tilting reluctant head downward as cold metallic sci-fi helmet clamps over ears", "over-the-shoulder perspective shot"),
                ("Begitu tombol ditekan, lampu aula padam total... dan jarum scanner tiba-tiba berputar gila ke angka minus!", "flinching back sharply beneath roaring exploding sparks flashing bright crimson across monitors", "low-angle dramatic tilt shot"),
                ("Sirene darurat meraung nyaring bersamaan tulisan merah raksasa menyala di layar: 'PERINGATAN PROYEK NOL!'", "shielding squinting face as rotating red alarm beams flood fleeing panicked crowd", "wide dynamic action panorama"),
                ("Kaca atap aula mendadak pecah berhamburan karena tiga sosok berjubah hitam melompat turun mengincar gue!", "dropping low into crouched dodge watching dark cloaked assassins descend through glass", "dynamic dutch-angle close-up"),
                ("Belum sempat gue bergerak kabur, tangan dingin seseorang menarik kerah jaket dari balik tirai asap!", "spinning surprised in three-quarter wrench pulled backward behind billowing dark smoke curtain", "medium three-quarter tracking angle"),
                ("Cewek berjaket ungu membawa belati biru menyala mengadang tepat di depan jalur serangan mereka!", "bracing beside agile purple-jacketed protector gripping gleaming cyan dagger bravely", "over-the-shoulder intense standoff shot"),
                ("Ia berbisik tegang sambil menatap layar merah: 'Lari Raka! Mereka datang bukan menangkap, tapi menghabisi kamu!'", "gripping hoodie sleeve frozen in alarm facing fierce urgent gaze amid drifting sparks", "low-angle heroic medium shot"),
                ("Tapi kok layar scanner aula bertuliskan 'PROYEK NOL AKTIF' sejak tadi, seolah alat ini memang nungguin gue?! Lanjut Part dua?", "widening pupils intensely bathed solely in blazing crimson monitor alert before blackness", "ultra close-up on widening eyes"),
            ],
        },
        2: {
            "episode_title": "Terowongan Rahasia di Bawah Gudang Sekolah",
            "objective": "Meloloskan diri ke bungker bawah tanah bersama Vina dan mencari tahu jati diri asli Proyek Aura Nol.",
            "mystery": "Mengapa ayah Raka tertulis sebagai buronan laboratorium rahasia sekolah dan apa hubungan Kepala Sekolah?",
            "premise": "Vina membawa Raka kabur ke ruang bawah tanah dan mengungkap arsip buronan ayah Raka.",
            "part_summary": "Vina membawa Raka ke bunker dan mengungkap pemilik Aura Nol dulunya penghancur monster serta ayah Raka masuk buronan.",
            "open_loop": "Mengapa ayah Raka tertulis sebagai buronan laboratorium rahasia sekolah?",
            "lingering_anomaly": "Di file buronan bawah tanah, foto ayah Raka dicap 'TIDAK MENUA SEJAK 2006' dengan stempel resmi Kepala Sekolah.",
            "cliffhanger": "Pintu baja terbuka... yang berdiri menodongkan pistol cahaya emas ternyata Kepala Sekolah sendiri!",
            "env_key": "school_aura",
            "scenes": [
                ("Belum sempat gue menanyakan siapa cewek ini, tembakan laser hitam langsung meledakkan tiang di belakang!", "ducking desperately behind shattered stage edge shielding hair from purple laser splinters", "low-angle dramatic tilt shot"),
                ("Vina menarik tangan gue cepat melesat menembus lorong loker menuju pintu gudang tua belakang sekolah.", "leaning sharply forward sprinting flat out down dim hallway clutched by purple sleeve", "medium three-quarter tracking angle"),
                ("Anehnya lantai kayu berdebu di tengah gudang tiba-tiba membuka turun membentuk tangga besi menuju bungker canggih!", "peering cautiously over rusted wooden edge down gleaming cyan underground cyber staircase", "high-angle oblique shot"),
                ("Begitu pintu jebakan dikunci rapat, mata gue melotot melihat puluhan monitor hologram menyala biru terang!", "turning slowly inside dark chamber breathing hard bathed in hovering blue projections", "wide three-quarter establishing shot"),
                ("Di dinding layar raksasa terpampang rekaman dua dekade silam: pemilik aura nol memusnahkan pasukan monster sendirian!", "leaning forward scanning glowing historic footage showing golden-black shockwaves exploding", "over-the-shoulder perspective shot"),
                ("Vina menjelaskan energi aura nol bukan lemah... kekuatan kita justru menyerap seluruh cahaya milik musuh!", "listening stunned in three-quarter stance under cyan screen glare beside earnest Vina", "medium two-shot three-quarter frame"),
                ("Jantung gue makin berdetak nggak karuan saat ia membuka folder arsip buronan tingkat tinggi yang hilang.", "stepping nervously forward squinting closely as locked glass file unlocks brightly", "tight angled close-up"),
                ("Lutut gue mendadak lemas bergetar! Pria di foto buronan itu ternyata AYAH GUE SENDIRI!", "staggering back clutching glass desk edge staring shattered at father holographic photo", "dynamic dutch-angle close-up"),
                ("Katanya dulu ayah meninggal karena kecelakaan... kenapa beliau malah diburu di ruang rahasia bawah sekolah?", "gripping forehead hard shaking head in disbelief amidst pulsing cold holographic glow", "medium three-quarter tracking angle"),
                ("Tiba-tiba seluruh lampu bungker berkedip merah darah karena sensor mendeteksi penyusup membobol pintu masuk utama!", "whipping round rapidly into tense defensive crouch beneath blaring red strobe siren", "wide dynamic action panorama"),
                ("Pintu baja ruang arsip membuka menampakkan Kepala Sekolah gue... tapi bukan sosoknya yang bikin bulu kuduk berdiri!", "stepping protectively in front of Vina glaring toward blinding golden muzzle flash", "over-the-shoulder intense standoff shot"),
                ("Kenapa foto ayah gue di berkas rahasianya dicap 'TIDAK MENUA SEJAK DUA RIBU ENAM' oleh beliau sendiri?! Lanjut Part tiga?", "widening trembling eyes reflecting sharp golden monocle beside glowing stamped dossier in sudden darkness", "ultra close-up on widening eyes"),
            ],
        },
        3: {
            "episode_title": "Pengkhianatan di Balik Meja Kepala Sekolah",
            "objective": "Membangkitkan kekuatan Aura Anti-Materi di dalam bungker demi melindungi Vina dan lolos ke atap sekolah.",
            "mystery": "Mengapa Pak Wardana menyerahkan ayah Raka ke Dewan Bayangan dan sengaja memancing amarah Raka?",
            "premise": "Terpojok di bungker, Raka membangkitkan Aura Anti-Materi pertamanya dan lolos ke atap sekolah.",
            "part_summary": "Pak Wardana mengaku menjebak ayah Raka, memaksa Raka meledakkan Aura Anti-Materi pertama ke atap sementara gerbang langit terbuka.",
            "open_loop": "Apa maksud Kepala Sekolah gerbang Dewan Bayangan terbuka di atas atap?",
            "lingering_anomaly": "Pak Wardana tersenyum lega saat bungker hancur, membuktikan serangan Raka memang sengaja dipancing sebagai kunci pembuka langit.",
            "cliffhanger": "Langit malam terbelah membentuk pusaran hitam raksasa memanggil: 'SERAHKAN AURA NOL!'",
            "env_key": "elevator_horror",
            "scenes": [
                ("Kepala sekolah gue — Pak Wardana — berdiri tenang di ambang pintu memutar monokel emas dinginnya!", "bracing low inside red strobe glare fixing intense defiant stare on tall intruder", "over-the-shoulder perspective shot"),
                ("Vina langsung melompat menyerang membawa belati biru... tapi satu jentikan jari mementalkannya keras ke dinding!", "lunging sideways too late as shockwave hurls purple-jacketed ally hard against concrete", "wide dynamic action panorama"),
                ("Dengan nada santai, beliau mengaku dirinyalah yang menyerahkan ayah gue ke Dewan Bayangan dua belas tahun lalu.", "clenching both fists tightly until knuckles turn white shaking furiously in dim shadow", "tight angled close-up"),
                ("Emosi gue langsung meledak karena dendam itu! Biarpun dianggap nol aura, gue maju menerjang kosong tangan!", "charging forward wildly in desperate angled sprint driving clenched fist toward villain", "medium three-quarter tracking angle"),
                ("Pak Wardana cuma tersenyum dingin lalu melepaskan gelombang cahaya emas raksasa untuk melumpuhkan gue seketika!", "shielding squinting face against blinding golden beam surging across cramped chamber", "low-angle dramatic tilt shot"),
                ("Namun tepat sebelum menyentuh dada, seluruh cahaya ruangan tersedot gelap masuk ke telapak tangan gue!", "staring amazed down at swirling black sphere devouring radiant golden sparks cleanly", "dynamic dutch-angle close-up"),
                ("Kedua mata gue menyala terang hitam-emas sehingga meledakkan gelombang anti-materi pertama menembus atap bungker!", "thrusting both palms upward releasing violent black-gold blast shattering concrete ceiling", "wide three-quarter establishing shot"),
                ("Supaya Vina selamat dari runtuhan, gue menggendongnya lalu memanjat tangga darurat menuju atap gedung!", "hoisting injured partner carefully onto shoulder ascending rapidly toward chilly night air", "high-angle oblique shot"),
                ("Di atas dinginnya angin atap malam, Pak Wardana muncul tertawa keras... justru menanti kebangkitan kekuatan gue!", "spinning quickly along gravelly rooftop rim confronting laughing suit silhouette beneath moon", "medium two-shot three-quarter frame"),
                ("'Bagus sekali Raka! Ledakan anti-materimu barusan menjadi kunci terakhir buat membuka gerbang langit!'", "staggering back horrified spotting dark gathering storm swirling violently overhead", "over-the-shoulder intense standoff shot"),
                ("Langit di atas atap terbelah memuntahkan kabut ungu raksasa memanggil keras: 'SERAHKAN AURA NOL!' ke arah kami.", "dropping slightly on one knee gripping rooftop parapet beneath howling vortex wind", "low-angle heroic medium shot"),
                ("Anehnya Pak Wardana justru tersenyum lega menatap kehancuran bungker—jangan-jangan serangan gue sengaja dipancing buat membuka langit?! Lanjut Part empat?", "widening terrified eyes reflecting villain eerie relieved smirk beneath blazing purple-red rift glow before black cut", "ultra close-up on widening eyes"),
            ],
        },
        4: {
            "episode_title": "Duel di Gerbang Langit & Pilihan Mustahil",
            "objective": "Menyatukan Aura Anti-Materi dengan energi biru Vina untuk menutup paksa gerbang dimensi langit.",
            "mystery": "Siapa ksatria berarmor obsidian yang menembus celah gerbang langit bermata merah persis ayah Raka?",
            "premise": "Raka dan Vina menyatukan kekuatan menutup celah langit, namun ksatria bertopeng muncul.",
            "part_summary": "Raka menggabungkan aura biru Vina dan anti-materi untuk menutup gerbang langit, tetapi ksatria berarmor ayah Raka muncul.",
            "open_loop": "Benarkah ayah Raka sudah berubah menjadi ksatria musuh bermata merah?",
            "lingering_anomaly": "Pedang gelap ksatria itu memantulkan detak jantung Raka sendiri sebelum topeng besinya terbuka menjadi wajah ayahnya.",
            "cliffhanger": "Helm ksatria terbuka... wajah di baliknya persis wajah ayah Raka bermata merah menyala!",
            "env_key": "school_aura",
            "scenes": [
                ("Celah hitam di langit malam terus melebar cepat menyedot listrik serta warna aura warga satu kota!", "bracing sideways against storming parapet watching glowing light streams rise from skyline", "wide three-quarter establishing shot"),
                ("Vina yang baru saja siuman bangkit menahan bahu terluka: 'Lepaskan batasan anti-materimu sekarang, Raka!'", "turning quickly holding injured ally shoulder beneath whipping stormy rooftop gale", "medium two-shot three-quarter frame"),
                ("Setiap kali gue mengerahkan tenaga penuh, jantung berasa terbakar panas karena tubuh belum terbiasa menahannya!", "dropping down on one knee clenching chest tightly amidst crackling black-gold arcs", "tight angled close-up"),
                ("Pak Wardana terus menembakkan tebasan pedang cahaya supaya gue gagal mengarahkan energi ke langit!", "twisting smoothly sideways dodging blistering golden slash slicing gravel concrete roof", "low-angle dramatic tilt shot"),
                ("Vina nekat menaruh kedua tangannya di punggung gue agar seluruh sisa aura birunya mengalir membantu!", "gritting determined jaw leaning forward as glowing cyan-gold spirals fuse round arms", "over-the-shoulder perspective shot"),
                ("Kekuatan kami berdua meledak hebat membentuk pilar cahaya raksasa yang menembus langsung tengah pusaran hitam!", "thrusting clasped fists boldly skyward blasting towering golden pillar through dark clouds", "wide dynamic action panorama"),
                ("Pak Wardana menjerit kaget terlempar jauh ke belakang ketika pintu dimensi di langit mulai menyempit rapat!", "tracking triumphant beam upward smiling relieved beside exhausted panting partner", "high-angle oblique shot"),
                ("Tepat di detik terakhir sebelum menutup, pedang hitam raksasa menghunjam keras menahan pintu dimensi dari dalam!", "jerking startled posture stiffly upright spotting huge black blade wedged inside sky", "dynamic dutch-angle close-up"),
                ("Langkah kaki berat membuat seluruh lantai atap beton bergetar saat ksatria berarmor gelap melangkah keluar!", "pulling protective arm before Vina bracing firmly against sinister approaching footsteps", "medium three-quarter tracking angle"),
                ("Ia mencabut pedangnya perlahan... memancarkan hawa dingin yang jauh melampaui seluruh kekuatan Pak Wardana!", "planting cargo boots tightly along cracked ledge eyeing towering obsidian armor silhouette", "over-the-shoulder intense standoff shot"),
                ("Dengan gerakan lambat menakutkan, ksatria itu membuka topeng besinya—wajah di baliknya persis AYAH GUE bermata merah!", "freezing breathless with quivering parted lips waiting helplessly beneath storm light", "low-angle heroic medium shot"),
                ("Tapi kok pedang gelapnya berdetak seirama jantung gue sendiri, padahal kata semua orang ayah udah tiada selamanya?! Lanjut Part lima?", "widening devastated eyes bathed strictly in piercing crimson armor reflection pulsing beside dark blade before dark", "ultra close-up on widening eyes"),
            ],
        },
        5: {
            "episode_title": "Pertarungan Terakhir & Fajar Keseimbangan",
            "objective": "Menghancurkan kristal kutukan merah di dada sang ayah tanpa melukainya demi membebaskan beliau dan kota secara tuntas.",
            "mystery": "Bagaimana mematahkan kendali kutukan merah atas ayah Raka sehingga kota kembali aman selamanya?",
            "premise": "Klimaks penutup! Raka mematahkan kendali kutukan pada ayahnya dan memulihkan keseimbangan aura seluruh kota.",
            "part_summary": "Raka menyedot kristal kutukan di dada ayahnya hingga hancur, menyembuhkan beliau dan menuntaskan ancaman energi gelap kota.",
            "open_loop": "",
            "lingering_anomaly": "",
            "cliffhanger": "Mahkota emas-hitam di atas kepala Raka bersinar tenang saat fajar perdana menyinari seluruh kota yang akhirnya damai.",
            "env_key": "school_aura",
            "scenes": [
                ("Gue mematung beku melihat wajah ayah gue sendiri berdiri tenang mengenakan armor hitam bermata merah!", "leaning back slightly on trembling heels facing corrupted armored father across roof", "wide three-quarter establishing shot"),
                ("Vina berteriak panik menunjuk tengah dada beliau karena kesadaran ayah dikendalikan kristal merah terkutuk!", "squinting sharply past father swinging blade locking focus on pulsing chest crystal", "over-the-shoulder perspective shot"),
                ("Setiap tebasan pedang gelapnya membelah beton atap, tapi gue sadar nggak mungkin melawan ayah memakai kebencian!", "sliding rapidly aside ducking whistling dark blade smashing gravel concrete edge", "low-angle dramatic tilt shot"),
                ("Saat beliau mengangkat tinggi pedang untuk tebasan terakhir... gue membuang pertahanan supaya bisa maju meluknya!", "lunging courageously straight forward spreading open arms right past deadly descending edge", "wide dynamic action panorama"),
                ("Gue memeluk dadanya kuat-kuat membiarkan seluruh aura anti-materi menyentuh langsung kristal merah beracun itu!", "burying shoulder fiercely into armored father cold dark plate clinging firmly despite burning impact", "medium two-shot three-quarter frame"),
                ("Energi hitam-emas di tubuh gue langsung menyedot paksa seluruh kutukan gelap keluar dari dalam dada beliau!", "clenching tight determined eyelids as blinding gold-black threads drain glowing crimson core", "tight angled close-up"),
                ("Suara jeritan kutukan menggema membelah malam sebelum kristal merah itu hancur menjadi jutaan debu cahaya!", "flinching calmly back watching shattered crystal sparks dissolve into starry clear sky", "dynamic dutch-angle close-up"),
                ("Seluruh armor hitam itu pelan-pelan luntur ke udara sehingga mata ayah kembali jernih sambil tersenyum lemah.", "supporting weak smiling father gently in relieved three-quarter embrace beneath soft moonlight", "high-angle oblique shot"),
                ("Warga satu kota di bawah akhirnya bersorak haru menyaksikan langit malam kembali tenang bertabur bintang terang.", "gazing smoothly past ruined school ledge over glittering peaceful city lights cheering below", "medium three-quarter tracking angle"),
                ("Ayah menggenggam erat bahu gue sambil berbisik lega: 'Terima kasih sudah tidak menyerah menyelamatkan ayah, Nak.'", "receiving gleaming ancient golden compass respectfully into both weathered palms", "over-the-shoulder intense standoff shot"),
                ("Di atas kepala gue kini bersinar mahkota emas-hitam sejati yang akhirnya menyegel kutukan gelap sampai tuntas selamanya!", "standing tall beside proud smiling Vina facing glowing sunrise mist over horizon", "low-angle heroic medium shot"),
                ("Seluruh angka penanda di langit kota berubah putih bersih menandai keseimbangan pulih sempurna dan kisah kita tamat.", "widening relieved eyes illuminated softly by peaceful golden sunrise mist settling gently over city", "ultra close-up on widening eyes"),
            ],
        },
    },
    "kontrak_jam_tiga": {
        1: {
            "episode_title": "Aturan Kertas Merah di Pintu Kamar 307",
            "objective": "Mematuhi seluruh aturan malam asrama hingga subuh demi menghindari sosok Penjaga Koridor pukul 03.00.",
            "mystery": "Mengapa asrama kampus menempelkan aturan larangan membuka pintu jam tiga pagi dengan ancaman nyata?",
            "premise": "Malam pertama pindahan asrama, Arga menemukan kertas aturan merah dan melihat jam dinding membeku tepat 03.00.",
            "part_summary": "Arga menemukan aturan terlarang jam 03.00, melihat Penjaga Koridor tanpa wajah mengetuk pintu, dan Tari memperingatkannya.",
            "open_loop": "Siapa sebenarnya Penjaga Koridor yang mengetuk tiap kamar tepat jam tiga pagi?",
            "lingering_anomaly": "Di bawah pintu kamar 307 tergores kapur merah segar bernomor tanggal lahir Arga sendiri meski baru pindah sore ini.",
            "cliffhanger": "Tetangga kamar — Tari — menarik Arga sambil berbisik: 'Dia menandai nomor kamarmu!'",
            "env_key": "elevator_horror",
            "scenes": [
                ("Jam digital asrama gue berhenti di nol tiga pagi... bersamaan suara ketukan pelan tepat di pintu kayu!", "freezing upright beside flickering lamp gripping brass door knob with wide startled eyes", "tight angled close-up"),
                ("Tadi sore saat pindahan kamar tiga nol tujuh, gue kira kertas aturan merah ini cuma ospek konyol.", "leaning sideways over cramped desk holding crimson printed rules card beneath pale lamp", "wide three-quarter establishing shot"),
                ("Isinya memaksa penghuni mengunci jendela karena ada penjaga koridor yang lewat setiap jam tiga tepat.", "squinting suspiciously forward reading bold printed rule lines beside shadowed window seam", "over-the-shoulder perspective shot"),
                ("Supaya nggak melanggar aturan pertama malam ini, gue menahan napas lalu mematikan lampu kamar secepatnya.", "ducking hastily sideways flipping plastic wall switch down into cold indigo room shadows", "medium three-quarter tracking angle"),
                ("Dari celah lubang intip pintu, lorong asrama berubah dingin berkabut padahal udara kota lagi gerah banget!", "pressing cautious eye tight near brass peephole clutching trembling door frame quietly", "dynamic dutch-angle close-up"),
                ("Lampu neon koridor berkedip merah... menyorot sosok jangkung berjas hujan basah berjalan menyeret senter tua!", "recoiling backward half-step choking silent gasp behind dim wooden bedroom door", "low-angle dramatic tilt shot"),
                ("Sosok berjas hujan itu berhenti tepat depan kamar gue... tapi di balik tudungnya nggak ada wajah sama sekali!", "crouching low behind metal bed frame gripping flashlight tightly against chest in dread", "high-angle oblique shot"),
                ("Tiga ketukan berat menghantam papan kayu sampai debu berjatuhan, sementara gagang pintu bergetar berputar!", "bracing sneakers firmly backward staring terrified toward violently shaking brass doorknob", "medium three-quarter reaction shot"),
                ("Mendadak ketukan berhenti karena suara pintu sebelah terbuka... tangan Tari langsung menarik lengan jaket gue!", "spinning abruptly toward connecting balcony doorway clutched firmly by urgent Tari", "medium two-shot three-quarter frame"),
                ("Tetangga kamar sebelah — Tari — menunjuk goresan kapur merah segar yang tertinggal di bawah pintu kamar gue!", "leaning sharply beside Tari beaming dim torch onto crimson chalk cross along corridor edge", "over-the-shoulder intense standoff shot"),
                ("Dari ujung koridor gelap, senter tua Penjaga Koridor kembali menyala menatap kami tepat sebelum kabut menelan kakinya!", "gripping backpack strap beside tense whispering Tari beneath swaying hallway bulb", "low-angle heroic medium shot"),
                ("Tapi kenapa goresan kapur merah di bawah pintu bertuliskan persis tanggal lahir gue sendiri, padahal baru pindah?! Lanjut Part dua?", "widening terrified eyes looking down at fresh crimson chalk marks below doorframe in crimson glare before cut", "ultra close-up on widening eyes"),
            ],
        },
        2: {
            "episode_title": "Buku Catatan Penghuni Hilang Tahun 1998",
            "objective": "Menelusuri arsip penghuni tahun 1998 bersama Tari untuk mengetahui asal-usul tanda kapur merah di kamar 307.",
            "mystery": "Mengapa penghuni kamar 307 selalu menghilang setiap pergantian semester ganjil sejak tahun 1998?",
            "premise": "Arga dan Tari membuka ruang logistik bawah tanah dan menemukan bukti foto penjaga senior tahun 1998.",
            "part_summary": "Tari dan Arga menemukan catatan penghuni hilang tahun 1998 serta foto asli Penjaga Koridor di ruang bawah tanah.",
            "open_loop": "Apa hubungan foto penjaga tahun 1998 dengan benda milik Arga di kamar 307?",
            "lingering_anomaly": "Saat lampu gudang mati mendadak, jam digital Tari justru berubah mundur ke pukul tiga siang waktu tragedi 1998.",
            "cliffhanger": "Di balik foto buram koridor 1998, berdiri sosok penjaga memegang jam saku yang persis punya Arga!",
            "env_key": "museum_lab",
            "scenes": [
                ("Lari masuk kamar Tari, kami segera menutup ventilasi udara supaya kabut dingin koridor nggak merembes masuk!", "bolting wooden louver shut beside breathless Tari checking jammed metal latch urgently", "medium two-shot three-quarter frame"),
                ("Karena nggak mau bernasib kayak tanda kapur tadi, pagi ini gue memaksa menelusuri ruang logistik asrama.", "descending dim concrete stairwell briskly scanning dusty basement storage doors with flashlight", "wide three-quarter establishing shot"),
                ("Tari membongkar laci berkarat berisi buku absen lama agar kami tahu siapa penghuni tiga nol tujuh sebelumnya.", "kneeling alongside Tari sorting yellowed ledger sheets under swinging halogen work bulb", "over-the-shoulder perspective shot"),
                ("Bulu kuduk gue langsung berdiri melihat delapan nama berbeda di kamar gue dicoret tinta merah sejak tahun sembilan delapan!", "pointing quivering finger down stained red roster page with sharply narrowed suspicious gaze", "tight angled close-up"),
                ("Setiap nama yang dicoret ternyata tercatat keluar malam tepat setelah pintu darurat lantai tiga berbunyi keras.", "tilting brow grimly reading handwritten margin dates beside damp cracked archive shelves", "high-angle oblique shot"),
                ("Tari mengambil gulungan foto lawas supaya kami bisa mencocokkan wajah pengawas asrama saat kejadian itu.", "leaning closely beside anxious Tari unrolling curled monochrome strip across steel cart", "medium three-quarter tracking angle"),
                ("Begitu debu film disapu bersih, foto memperlihatkan seorang penjaga tua berdiri tegap memakai jas hujan yang sama!", "holding bright pocket beam close beneath faded photograph showing hooded trench silhouette", "dynamic dutch-angle close-up"),
                ("Tapi yang bikin darah gue membeku adalah benda tembaga berkilau di tangan kanan sang penjaga dalam foto tersebut!", "squinting intently inches over vintage print framing brass pocket watch detail", "low-angle dramatic tilt shot"),
                ("Gue langsung merogoh saku jaket abu-abu gue... bentuk ukiran jam saku warisan ayah ini persis seratus persen sama!", "pulling antique engraved brass watch trembling from dark jacket pocket comparing closely", "medium three-quarter reaction shot"),
                ("Tari menatap gue kaget karena sadar kedatangan gue ke kamar tiga nol tujuh bukan kebetulan belaka!", "turning sharply toward stunned Tari gripping engraved watch between pale trembling fingers", "over-the-shoulder intense standoff shot"),
                ("Lampu ruang logistik padam total tepat saat langkah sepatu karet basah Penjaga turun menuruni tangga menuju kami berdua!", "whipping round rapidly back-to-back with Tari illuminating pitching staircase shadows", "wide dynamic action panorama"),
                ("Tunggu... kenapa jam digital di tangan Tari mendadak mati lalu memutar mundur tepat ke pukul tiga siang sembilan delapan?! Lanjut Part tiga?", "widening shocked pupils reflecting glowing digital wristwatch rewinding backward beside wet dark stairs before blackness", "ultra close-up on widening eyes"),
            ],
        },
        3: {
            "episode_title": "Cermin Koridor & Pelanggaran Aturan Ketiga",
            "objective": "Lolos dari penyergapan ruang logistik dan memancing bayangan koridor menjauh dari kamar mahasiswa lain.",
            "mystery": "Mengapa jam saku warisan ayah Arga bergetar menyala setiap kali Penjaga Koridor mendekat?",
            "premise": "Saat mencoba kembali ke lantai atas, salah satu mahasiswa membuka pintu tepat pukul 03.00 dan jam saku Arga membuka rahasia lorong.",
            "part_summary": "Jam saku Arga menangkis kabut dingin dan memperlihatkan celah cermin dimensi yang mengurung koridor asrama.",
            "open_loop": "Mengapa Penjaga Koridor justru melangkah melindungi penghuni dari celah cermin lorong?",
            "lingering_anomaly": "Sambil terhuyung melindungi mahasiswa, Penjaga Koridor tanpa wajah memanggil nama Arga padahal mereka tak pernah berkenalan.",
            "cliffhanger": "Celah cermin koridor retak melebar... dan tangan bayangan hitam menarik tudung jas hujan sang penjaga!",
            "env_key": "elevator_horror",
            "scenes": [
                ("Langkah sepatu basah itu berhenti tepat di depan tangga logistik, memaksa kami bersembunyi di balik rak besi!", "crouching stiffly behind dusty steel racks with Tari clamping hand near mouth silently", "high-angle oblique shot"),
                ("Anehnya saat sosok berjas hujan itu melintas dekat, jam saku di saku jaket gue mendadak bergetar panas!", "glancing down startled at glowing amber watch chain trembling inside dark jacket pocket", "tight angled close-up"),
                ("Demi mengalihkan perhatian sebelum kami ketahuan, Tari melempar kaleng cat tua ke ujung lorong berlawanan!", "signaling boldly while Tari hurls empty tin rattling sharply across dark tile floor", "medium two-shot three-quarter frame"),
                ("Begitu sosok itu berbalik menyisir lorong kiri, kami mengebut lari menaiki tangga darurat kembali ke lantai tiga.", "sprinting aggressively upward leaning forward behind Tari holding echoing stairwell rail", "medium three-quarter tracking angle"),
                ("Celakanya tepat di lantai tiga, mahasiswa kamar ujung lupa mengunci pintu dan mengintip keluar sambil berteriak panik!", "halting stiffly along doorway observing reckless peer lean into freezing midnight fog", "wide dynamic action panorama"),
                ("Cermin besar di ujung lorong mendadak beriak kayak air hitam, lalu menarik lengan mahasiswa itu ke dalam kaca!", "lunging desperately forward reaching outstretched fingers amidst swirling dark glass ripples", "low-angle dramatic tilt shot"),
                ("Supaya mahasiswa itu nggak ikut lenyap selamanya, gue nekat mengeluarkan jam saku yang kini menyala emas terang!", "thrusting blazing antique brass watch forward bracing feet firmly along wet hallway", "low-angle heroic medium shot"),
                ("Sinar keemasan itu membekukan riak cermin sepersekian detik... cukup memberi waktu Tari menarik mahasiswa tadi selamat!", "shielding squinting face as golden watch flare lets Tari haul trembling peer backward", "over-the-shoulder intense standoff shot"),
                ("Tapi sebelum gue sempat mundur, tudung jas hujan Penjaga Koridor terlepas di depan pantulan cermin yang retak!", "freezing astonished mid-step watching hooded raincoat collar drop beneath flashing bulbs", "dynamic dutch-angle close-up"),
                ("Ternyata selama ini sang penjaga bukan memburu penghuni, melainkan menyegel makhluk bayangan agar nggak jebol dari cermin!", "squinting realized toward weathered figure blocking widening mirror crack fiercely", "over-the-shoulder perspective shot"),
                ("Retakan cermin koridor meledak terbuka menyingkap tudung Penjaga—saat terhuyung beliau menoleh menatap langsung mata gue!", "clenching watch chain tightly listening breathless to urgent hoarse guardian warning", "medium three-quarter reaction shot"),
                ("Kenapa Penjaga tanpa wajah itu memanggil nama lengkap gue dengan suara bergetar, padahal kami belum pernah kenalan?! Lanjut Part empat?", "widening terrified eyes bathed purely in blazing crimson mirror crack flash beside lowered hood before blackout", "ultra close-up on widening eyes"),
            ],
        },
        4: {
            "episode_title": "Wajah di Balik Jas Hujan Sang Penjaga",
            "objective": "Menyelamatkan Tari dan mengungkap siapa sosok di balik jas hujan Penjaga Koridor yang selama ini melindungi asrama.",
            "mystery": "Mengapa Penjaga Koridor rela mengorbankan wajahnya menyegel cermin asrama dan apa hubungannya dengan ayah Arga?",
            "premise": "Saat tudung Penjaga tersingkap di depan cermin yang retak, Arga mengetahui pengorbanan sahabat ayahnya tahun 1998.",
            "part_summary": "Arga dan Tari membongkar pos kendali lantai atas dan menemukan rekaman pengorbanan penjaga tahun 1998 agar penghuni selamat.",
            "open_loop": "Mengapa di rekaman CCTV tahun 1998 terlihat sosok Tari berjaket kuning berdiri di ujung lorong?",
            "lingering_anomaly": "Di pojok rekaman CCTV tahun 1998 yang sama, gadis berjaket kuning persis Tari berdiri diam menatap kamera tanpa berkedip!",
            "cliffhanger": "Rekaman 1998 berkedip menampakkan Tari berdiri di lorong... padahal Tari baru lahir tahun dua ribuan!",
            "env_key": "elevator_horror",
            "scenes": [
                ("Tudung jas hujan itu akhirnya tersingkap penuh... menampakkan wajah penuh bekas luka sinar yang membela kami!", "recoiling stunned in three-quarter stance beside Tari watching scarred guardian hold door", "over-the-shoulder perspective shot"),
                ("Sambil menahan dorongan tangan bayangan dari dalam kaca, beliau melempar kunci kuningan pos kontrol ke tangan gue!", "catching gleaming brass master key smoothly mid-air bracing beside shaking Tari", "medium two-shot three-quarter frame"),
                ("Tari langsung menarik bahu gue berlari ke ruang panel atas supaya kami bisa menyalakan pemutus arus darurat!", "sprinting rapidly beside Tari down trembling dimly lit upper corridor toward steel box", "medium three-quarter tracking angle"),
                ("Begitu pintu pos terbuka, puluhan monitor tahun sembilan delapan menyala menayangkan detik-detik malam tragedi dulu!", "halting amazed beneath flickering emerald surveillance grid studying grainy 1998 tape", "wide three-quarter establishing shot"),
                ("Di layar terlihat dua petugas: ayah gue dan penjaga senior tadi mati-matian menggembok cermin lorong yang bocor!", "leaning closely beside horrified Tari pointing at weathered young father onscreen", "tight angled close-up"),
                ("Demi memberi waktu ayah gue membawa kabur kunci jam saku ke luar, sahabatnya rela terkunci menjaga koridor selamanya!", "clenching trembling jaw with glistening tearful eyes realizing bitter past sacrifice", "dynamic dutch-angle close-up"),
                ("Sekarang terungkap sudah alasan aturan jam tiga pagi: itu jadwal satu jam saat segel cermin melemah tiap malam!", "gripping worn brass watch firmly straightening shoulders in fierce resolute realization", "low-angle heroic medium shot"),
                ("Namun alarm pos mendadak meraung merah karena kaca koridor bawah pecah diterobos makhluk bayangan!", "whipping head abruptly toward flashing red breaker light illuminating crowded console", "high-angle oblique shot"),
                ("Suara derit besi bergema menaiki tangga sementara Tari cepat membongkar kotak lonceng tembaga darurat di dinding!", "bracing table against trembling wooden door while Tari wrenches heavy bronze alarm bell", "wide dynamic action panorama"),
                ("Supaya pengorbanan sang penjaga nggak sia-sia, gue memutar kunci jam saku ke titik tengah panel listrik utama!", "inserting antique brass pocket watch briskly into glowing copper socket slot", "medium three-quarter reaction shot"),
                ("Gegaran listrik biru menyebar ke seluruh monitor... menampakkan sosok berjaket kuning persis Tari di rekaman sembilan delapan!", "freezing horrified beside shocked Tari staring at eerie double onscreen from 1998", "over-the-shoulder intense standoff shot"),
                ("Tunggu... kenapa di pojok rekaman sembilan delapan ada gadis berjaket kuning persis Tari berdiri tanpa berkedip?! Lanjut Part lima?", "widening terrified eyes reflecting glowing yellow jacket onscreen beside red alert before dark", "ultra close-up on widening eyes"),
            ],
        },
        5: {
            "episode_title": "Detik Tiga Nol Satu & Fajar Pertama Asrama",
            "objective": "Menyalakan lonceng resonansi dan mengunci inti cermin memakai jam saku tepat sebelum pukul 03.01.",
            "mystery": "Bagaimana Arga dan Tari menutup celah cermin asrama selamanya sekaligus membebaskan jiwa sang penjaga?",
            "premise": "Klimaks Season 2! Di menit terakhir 03.00, Arga dan Tari menyegel gerbang cermin selamanya hingga fajar menyingsing.",
            "part_summary": "Arga mengorbankan jam saku menyegel gerbang cermin sementara Tari membunyikan lonceng tembaga, membebaskan seluruh asrama.",
            "open_loop": "Aplikasi pengedit kenyataan misterius di kota sebelah menanti kisah baru pada Season tiga.",
            "cliffhanger": "Jam dinding koridor berdetak pindah ke 03:01 sementara notifikasi aplikasi merah masuk ke ponsel Arga!",
            "env_key": "school_aura",
            "scenes": [
                ("Makhluk bayangan bermata merah menjebol kaca pos jaga, menuntut gue menyerahkan jam saku warisan ayah seketika!", "bracing firmly backward shielding Tari beneath blinding flashing red strobe lights", "wide three-quarter establishing shot"),
                ("Tapi setelah melihat rekaman pengorbanan tahun sembilan delapan, gue sadar satu cara menutup pintu itu cuma lewat resonansi!", "glancing calmly toward Tari grasping heavy copper bell mallet in trembling fist", "medium two-shot three-quarter frame"),
                ("Tari langsung mengayunkan palu tembaga sekuat tenaga menghantam lonceng kuno yang bergantung di tengah pos kontrol!", "ducking slightly as powerful resonant brass bell rings releasing visible golden ripples", "low-angle dramatic tilt shot"),
                ("Gelombang suara emas membekukan gerak bayangan itu, sehingga memberi celah sempit supaya gue menerobos turun ke cermin lorong!", "lunging aggressively through whistling mist down iron steps clutching glowing watch", "medium three-quarter tracking angle"),
                ("Di ujung lorong, Penjaga Koridor mengangkat tangan menunjuk tepat ke retakan pusat cermin yang menyedot kabut!", "meeting brave nod from exhausted scarred guardian blocking swaying hallway shadows", "over-the-shoulder perspective shot"),
                ("Meskipun angin dingin merobek jaket dan napas hampir habis, gue nekat berlari demi menancapkan jam saku ke inti retakan!", "driving glowing antique brass timepiece forcefully straight into jagged black mirror core", "wide dynamic action panorama"),
                ("Seluruh cahaya emas jam saku meledak menyatu dengan gelombang lonceng Tari hingga menghancurkan entitas gelap jadi abu!", "shielding squeezed eyes while blinding golden wave shatters swirling shadow vortex", "dynamic dutch-angle close-up"),
                ("Sesaat kemudian kaca koridor kembali utuh jernih, membebaskan pantulan ibu Tari di tahun sembilan delapan bersama fajar pagi!", "watching relieved yellow-clad memory spirit smile faintly dissolving into warm morning mist", "high-angle oblique shot"),
                ("Seluruh jam dinding asrama yang mati dua dekade akhirnya berdetak serentak pindah tepat menuju angka tiga lewat satu!", "turning gaze calmly beside tearful relieved Tari listening to crisp ticking corridor clocks", "tight angled close-up"),
                ("Anak-anak penghuni asrama membuka pintu kamar bersorak lega sementara Tari sadar ibunya pernah menjaga lorong ini!", "stepping out peacefully onto sunlit terrace breathing crisp dawn air beside relieved Tari", "low-angle heroic medium shot"),
                ("Misteri aturan kamar tiga nol tujuh pun akhirnya tuntas di jam fajar pertama. Berani menginap sendirian?", "leaning lightly on sunlit balcony rail smiling quietly beside grateful Tari", "over-the-shoulder intense standoff shot"),
                ("Seluruh cermin koridor kini bersih menampakkan langit cerah tanpa bayangan aneh lagi — tamat di fajar pertama!", "exhaling calm peaceful sigh bathed in warm golden morning sunbeams filling bright corridor", "ultra close-up on widening eyes"),
            ],
        },
    },
    "aplikasi_pengubah_nasib": {
        1: {
            "episode_title": "Tombol Edit Realitas Tanpa Menu Hapus",
            "objective": "Menguji apakah aplikasi merah misterius benar-benar bisa mengubah nilai dan kejadian nyata tanpa bayaran berbahaya.",
            "mystery": "Mengapa aplikasi merah bertuliskan 'Mr. Zero' muncul sendiri di ponsel Nadia dan tak bisa dihapus?",
            "premise": "Nadia mengira aplikasi edit realitas merah di HP barunya cuma filter lucu, sampai nilai Bimo berubah nyata seketika.",
            "part_summary": "Nadia menggeser slider nilai di aplikasi merah hingga Bimo lolos beasiswa, lalu muncul notif tagihan nyawa Mr. Zero.",
            "open_loop": "Apa bayaran sebenarnya tiap kali Nadia menekan tombol simpan di aplikasi merah?",
            "lingering_anomaly": "Meskipun ponsel Nadia baru dibeli kemarin, log aplikasi merah tercatat aktif memakai nomornya sejak tahun 2016.",
            "cliffhanger": "Ponsel bergetar tagihan pertama: 'Satu fitur terpakai... satu kenangan orang terdekatmu dihapus permanen!'",
            "env_key": "cyber_city",
            "scenes": [
                ("HP baru gue barusan nginstal sendiri satu aplikasi merah aneh tanpa tombol hapus di pengaturannya!", "leaning brow down squinting suspiciously over glowing crimson app screen on bus", "tight angled close-up"),
                ("Pagi tadi pas duduk di kantin kampus, sahabat gue — Bimo — murung karena nilai skripsinya kurang dua poin.", "glancing sideways beside slumped discouraged Bimo clutching wrinkled transcript paper quietly", "medium two-shot three-quarter frame"),
                ("Nadia mengira aplikasi bertuliskan 'Edit Nyata' ini cuma game iseng, jadi gue coba menggeser slider nilai Bimo!", "tapping glowing red slider sideways casually with amused skeptical crooked half-smirk", "over-the-shoulder perspective shot"),
                ("Begitu tombol simpan ditekan, lampu kafe berkedip sepersekian detik... lalu HP Bimo bergetar notif beasiswa lulus!", "freezing upright stunned as cheerful shocked Bimo waves bright green phone celebration", "wide three-quarter establishing shot"),
                ("Jantung gue langsung berdegup kencang karena angka transkrip Bimo di papan portal kampus benar-benar ikut berubah!", "squinting widely over shoulder checking campus tablet showing upgraded golden pass score", "medium three-quarter tracking angle"),
                ("Karena penasaran membuktikan batas kekuatannya, sore ini gue coba mengedit antrean kasir supermarket jadi kosong!", "tilting wrist swiftly sideways whispering test command beside crowded market lane", "low-angle dramatic tilt shot"),
                ("Dalam satu kedipan mata, seluruh antrean panjang langsung menghilang dan kasir tersenyum menyuruh gue maju duluan!", "stepping awkwardly past suddenly empty checkout counter staring baffled around aisles", "high-angle oblique shot"),
                ("Merasa hidup serba gampang kayak pakai cheat, gue berjalan pulang senyum puas sambil menimang ponsel merah itu.", "strolling smugly down twilight sidewalk spinning glowing smartphone casually beside pocket", "medium three-quarter reaction shot"),
                ("Namun tepat saat sampai kosan, layar ponsel terkunci gelap dan menampilkan pesan dari akun bernama Mr. Zero!", "halting stiffly inside dim doorway bathed solely in harsh pulsing red alert light", "dynamic dutch-angle close-up"),
                ("Tulisan menyala merah terang menjelaskan aturan mainnya: setiap editan sukses wajib memotong satu ingatan terdekat!", "gripping cold door handle tightly reading chilling glowing terms across cracking glass", "over-the-shoulder intense standoff shot"),
                ("Gue mencoba menelepon Bimo buat mengecek, tapi suaranya dingin menjawab: 'Maaf ya mbak, kita saling kenal di mana?'", "clenching trembling phone tight beside pale ear blinking back stunned panicked tears", "low-angle heroic medium shot"),
                ("Parahnya di log aplikasi merah justru tercatat nomor gue aktif sejak dua ribu enam belas—padahal HP ini baru beli kemarin?! Lanjut Part dua?", "widening devastated pupils bathed exclusively in crimson 2016 activation log reflection on glass before blackout", "ultra close-up on widening eyes"),
            ],
        },
        2: {
            "episode_title": "Harga Slider Ketika Waktu Berhenti",
            "objective": "Membuktikan efek samping aplikasi merah tanpa menghapus seluruh ingatan Bimo agar masih punya petunjuk awal.",
            "mystery": "Di mana Mr. Zero menyimpan potongan ingatan yang dipotong dari para pengguna aplikasi merah?",
            "premise": "Saat Bimo mulai asing terhadap Nadia, Nadia terpaksa memakai satu fitur darurat lagi demi menyelamatkan nyawa.",
            "part_summary": "Nadia memakai edit darurat untuk menghentikan kecelakaan Bimo, lalu melacak koordinat server tersembunyi Mr. Zero.",
            "open_loop": "Apa yang terjadi pada pengguna aplikasi lain ketika saldo ingatannya habis nol persen?",
            "lingering_anomaly": "Di kamera keamanan menara, semua korban nol persen duduk menghadap tepat ke satu arah: jendela kamar kos Nadia sendiri.",
            "cliffhanger": "Layar peta rahasia menyala: seluruh pengguna yang saldonya nol berubah jadi patung diam di menara kota!",
            "env_key": "dark_box",
            "scenes": [
                ("Dari semalam Bimo memperlakukan gue kayak orang asing gara-gara dua kali editan aplikasi merah kemarin!", "leaning shoulder gloomily against glass cafe window watching unfamiliar Bimo walk past", "wide three-quarter establishing shot"),
                ("Supaya nggak makin banyak ingatan terhapus, gue bersumpah mengunci ponsel merah ini di dasar laci terkunci!", "slamming wooden drawer shut firmly locking heavy brass padlock beside trembling knuckles", "tight angled close-up"),
                ("Sayangnya sepuluh menit kemudian di jalan raya kampus, rem motor pengantar meleset meluncur tepat ke arah Bimo!", "whipping head abruptly toward screeching tires racing downhill behind unaware peer", "low-angle dramatic tilt shot"),
                ("Jarak motor itu tinggal tiga meter! Tanpa cara lain, gue membongkar laci lalu menyambar ponsel aplikasi merah!", "yanking drawer violently open snatching glowing crimson phone amid splintered wood", "medium three-quarter tracking angle"),
                ("Dengan napas memburu, gue menggeser slider kecepatan lalu lintas menjadi nol tepat sebelum tabrakan terjadi!", "jamming thumb desperately across blazing red time-freeze button beneath blinding headlights", "wide dynamic action panorama"),
                ("Dunia membeku sunyi... memberi gue waktu menarik lengan Bimo menepi aman ke trotoar sepersekian detik sebelumnya!", "hauling stunned frozen friend swiftly onto curb away from hovering speeding motorcycle", "medium two-shot three-quarter frame"),
                ("Begitu efek lepas dan motor melintas lewat, Bimo selamat utuh namun menatap gue dengan tatapan kosong total!", "backing half-step hurt as saved Bimo shakes puzzled head glancing calmly away", "over-the-shoulder perspective shot"),
                ("Lebih parahnya lagi, foto berdua kami di dompet ikut memudar dan saldo memori di layar tersisa dua puluh persen!", "staring grimly downward at fading blurred polaroid resting beside warning percentage meter", "dynamic dutch-angle close-up"),
                ("Karena nggak mau terus kehilangan Bimo, gue menekan menu info pengembang hingga muncul koordinat tersembunyi!", "tapping rapidly along hidden debug footer spotting pulsing neon map pin inside alley", "high-angle oblique shot"),
                ("Di layar terbaca nama gedung menara tua yang sudah lama ditutup di pusat kota, markas Mr. Zero!", "zooming nervously along glowing red wireframe building outline on cracked night street", "medium three-quarter reaction shot"),
                ("Tapi di kolom riwayat pengguna nol persen terpampang video puluhan orang duduk membatu bagaikan baterai server Mr. Zero!", "holding shaking breath scrolling eerie security feed filled with motionless empty-eyed victims", "over-the-shoulder intense standoff shot"),
                ("Yang bikin merinding... kenapa di rekaman menara, semua korban nol persen itu menatap persis ke jendela kamar kos gue?! Lanjut Part tiga?", "widening terrified pupils flooded by crimson security grid showing silent victims facing Nadia window before black cut", "ultra close-up on widening eyes"),
            ],
        },
        3: {
            "episode_title": "Pembajakan Saldo di Tengah Kota",
            "objective": "Menyusup menuju menara server pusat sebelum saldo ingatan Nadia turun ke nol persen akibat jebakan paksa.",
            "mystery": "Mengapa Mr. Zero memaksa Nadia menekan tombol edit terakhir dengan menyandera keselamatan Bimo?",
            "premise": "Mr. Zero membajak akun Nadia dan menjebak Bimo di lift rusak agar Nadia terpaksa menghabiskan saldo terakhirnya.",
            "part_summary": "Nadia menyusup ke menara server setelah menyelamatkan Bimo dari lift jatuh dan menemukan ruang kendali Mr. Zero.",
            "open_loop": "Benarkah sosok di balik Mr. Zero ternyata mantan pembuat aplikasi yang dulu juga kehilangan sahabatnya?",
            "lingering_anomaly": "Ponsel di tangan Mr. Zero ternyata cuma bernomor seri 'CADANGAN-02', artinya masih ada pemilik asli nomor satu.",
            "cliffhanger": "Pintu server membuka... pria berjaket hitam di kursi utama menoleh tersenyum: 'Selamat datang, Nadia!'",
            "env_key": "cyber_city",
            "scenes": [
                ("Saldo ingatan gue tinggal dua puluh persen, tapi gue tetap berangkat malam ini menuju menara tua Mr. Zero!", "striding rapidly past flickering streetlamps clutching fading polaroid beside dark denim sleeve", "wide three-quarter establishing shot"),
                ("Tiba-tiba ponsel gue berbunyi otomatis menampilkan kamera lift kampus yang kabelnya baru saja putus — di dalamnya ada Bimo!", "freezing shocked mid-stride staring wide-eyed at trapped bewildered Bimo on live video", "tight angled close-up"),
                ("Pesan merah Mr. Zero muncul mengejek: 'Pakai dua puluh persen terakhirmu sekarang, atau sahabatmu jatuh ke dasar!'", "gritting teeth furiously shaking pale hand beneath taunting glowing red ultimatum prompt", "dynamic dutch-angle close-up"),
                ("Sadar ini jebakan supaya gue nol persen dan lupakan segalanya, otak gue langsung mencari celah aturan aplikasinya!", "leaning against damp concrete wall squinting fiercely analyzing editable object menu lines", "medium three-quarter reaction shot"),
                ("Gue nggak mengedit nyawa manusia, melainkan mengetik izin perbaikan satu baut rem cadangan di atap lift kampus!", "swiping sharp calculated edit cleanly saving memory load beside pulsing warning alert", "over-the-shoulder perspective shot"),
                ("Kling! Saldo gue terpotong sisa lima persen... bersamaan kabar darurat lift kampus berhenti aman mendadak!", "exhaling breathless relieved gasp seeing green elevator halt notification light up frame", "low-angle dramatic tilt shot"),
                ("Ingatan gue tentang masa kecil ikut lenyap samar, namun dorongan amarah menuntun kaki menembus gerbang menara tua!", "pushing rusted glass lobby door inward striding determined through swirling indoor dust", "medium three-quarter tracking angle"),
                ("Di lobi gedung berdiri puluhan pengguna aplikasi dulu yang duduk diam kosong memegangi layar merah menyala.", "weaving cautiously past motionless staring victims bathed inside eerie crimson monitor glare", "high-angle oblique shot"),
                ("Menghindari pantauan kamera gerak, gue menaiki tangga servis hingga pintu kaca ruang server pusat terbuka di depan mata!", "peering bravely round doorframe lining bright cobalt datacenter racks along central aisle", "wide dynamic action panorama"),
                ("Di tengah lautan kabel bercahaya biru, berdiri kursi kendali tunggal menghadap layar raksasa berlogo angka nol!", "stepping slowly forward facing towering glowing server wall with raised trembling hand", "over-the-shoulder intense standoff shot"),
                ("Kursi itu berputar memperlihatkan pria berkacamata tersenyum dingin: 'Akhirnya penguji terbaikku tiba tepat waktu!'", "plant boots solidly eyeing calm bespectacled architect swirling glowing red phone card", "medium two-shot three-quarter frame"),
                ("Tunggu... kok ponsel di tangannya bernomor seri cadangan dua—lalu siapa pemilik asli perangkat nomor satu sebenarnya?! Lanjut Part empat?", "widening shocked eyes lit strictly by crimson terminal flicker showing backup number two label cutting sharply to dark", "ultra close-up on widening eyes"),
            ],
        },
        4: {
            "episode_title": "Pengakuan Pencipta Aplikasi Mr. Zero",
            "objective": "Menemukan tombol Undo inti di ruang server Mr. Zero sebelum seluruh memori kota terkuras ke sistem pusat.",
            "mystery": "Mengapa Mr. Zero menciptakan aplikasi penukar kenyataan dengan mengorbankan memori para penggunanya?",
            "premise": "Di ruang server pusat, Mr. Zero mengungkap aplikasi itu dibangun untuk menghidupkan kembali putrinya memakai energi ingatan ribuan orang.",
            "part_summary": "Mr. Zero mengungkap alasan gelap di balik server memori sementara Bimo diam-diam datang menolong membobol ruang kendali.",
            "open_loop": "Kenapa hologram putri Mr. Zero memanggil nama panggilan masa kecil Nadia sendiri?",
            "lingering_anomaly": "Tepat sebelum jari Nadia menyentuh tombol UNDO, hologram anak kecil di tabung kaca memanggil nama panggilan masa kecil Nadia!",
            "cliffhanger": "Bimo berteriak menahan Mr. Zero sementara hologram misterius itu berbisik jelas: 'Jangan lupa aku, Kak Nad!'",
            "env_key": "cyber_city",
            "scenes": [
                ("Di ruang server dingin ini, Mr. Zero mengaku dialah mantan ilmuwan yang merancang aplikasi edit realitas tersebut!", "standing defiant three-quarter beside tall villain pointing toward humming server cores", "medium two-shot three-quarter frame"),
                ("Bukan demi uang, ternyata setiap potongan ingatan korban ia kumpulkan untuk menyusun ulang kesadaran putrinya yang tiada!", "turning quietly toward glowing cylinder display housing faint smiling holographic girl face", "over-the-shoulder perspective shot"),
                ("Pantas aplikasi gue punya slider aneh — sistemnya mencari energi emosi terkuat agar proyek rekonstruksinya sempurna!", "clenching pale jaw realizing ruthless truth behind flashing crimson server cables", "tight angled close-up"),
                ("Namun karena terlalu memaksa realitas, sistem tersebut menyedot jiwa pengguna lain hingga mereka kehilangan jati diri!", "gesturing angrily back toward hall filled with motionless hollow-eyed young victims", "wide three-quarter establishing shot"),
                ("Mr. Zero menawarkan satu perjanjian egois: semua ingatan Bimo dikembalikan utuh asalkan gue tutup mulut keluar gedung!", "squinting coldly sideways rejecting tempting golden memory drive held out by antagonist", "over-the-shoulder intense standoff shot"),
                ("Gue langsung menolak keras karena nggak mungkin menukar nasib puluhan korban di lobi demi kepentingan pribadi!", "planting heels stubbornly knocking extended tablet away amidst flashing server sparks", "low-angle dramatic tilt shot"),
                ("Kesal rencananya ditolak, Mr. Zero mengunci akses terminal lalu mengaktifkan penguras paksa lima persen sisa memori gue!", "staggering back clutching throbbing temple as crimson ceiling strobes lock down corridor", "dynamic dutch-angle close-up"),
                ("Saat pandangan mulai kabur dan suara Bimo nyaris lenyap dari kepala, gue melihat pantulan cahaya lampu di pintu kaca!", "kneeling weakly beside pulsing glass rack spotting distant flickering corridor shadow", "high-angle oblique shot"),
                ("Rupanya Bimo yang nggak sengaja membaca peta dari dompet gue barusan menyusul mendobrak pintu lobi di belakang!", "watching determined bewildered Bimo shatter fire hose glass beside smoked steel gate", "wide dynamic action panorama"),
                ("Walau belum ingat seratus persen siapa gue, kata hati Bimo membuatnya tetap lari menyelamatkan teman yang menolongnya!", "nodding gratefully forward catching Bimo tossing heavy steel crowbar over console", "medium three-quarter tracking angle"),
                ("Bimo berteriak keras menahan lengan Mr. Zero: 'Nadia! Tekan UNDO sekarang!' namun tabung hologram di samping mendadak bersinar!", "raising cracked crimson smartphone steadily above glowing blue central processor cube", "low-angle heroic medium shot"),
                ("Gadis hologram itu menatap gue lalu berbisik 'Jangan lupa aku, Kak Nad!'—padahal Mr. Zero bilang dia putrinya?! Lanjut Part lima?", "widening shocked pupils illuminated strictly by glowing hologram face whispering before blackout", "ultra close-up on widening eyes"),
            ],
        },
        5: {
            "episode_title": "Protokol Tersembunyi User Inti Nol",
            "objective": "Mengeksekusi perintah UNDO sementara di konsol utama dan mencari tahu siapa gadis kecil di balik hologram server.",
            "mystery": "Mengapa gadis hologram di tabung server memanggil Nadia 'Kak Nad', padahal Mr. Zero mengaku itu putrinya?",
            "premise": "Saat Nadia menekan tombol UNDO, log sistem membongkar arsip sipil bahwa putri Mr. Zero tidak pernah ada.",
            "part_summary": "Nadia menekan UNDO palsu lalu memindai arsip kota dan menemukan Mr. Zero hanya User kedua, bukan pencipta aslinya.",
            "open_loop": "Siapa User Inti Nol yang menuliskan kode aplikasi penyesalan di ruang bawah tanah gedung menara?",
            "lingering_anomaly": "Arsip kependudukan membuktikan Mr. Zero tak pernah punya anak, dan tulisan label di inti kotak server persis tulisan tangan Nadia!",
            "cliffhanger": "Layar merah berkedip memunculkan file terakhir bertuliskan pencipta asli: Nadia User Inti Nol tahun 2016!",
            "env_key": "cyber_city",
            "scenes": [
                ("Mendengar hologram itu memanggil nama kecil gue, jari gue membeku tepat di atas layar perintah UNDO!", "freezing stiffly beside frantic Bimo staring stunned toward glowing hologram tube", "medium two-shot three-quarter frame"),
                ("Supaya Mr. Zero nggak menipu lagi, Bimo mengunci pintu server sementara gue membuka riwayat catatan sipil lewat jaringan!", "clacking rapidly across glowing server keyboard beside Bimo guarding steel doorway", "over-the-shoulder perspective shot"),
                ("Tapi begitu data identitas Mr. Zero tampil di monitor, dada gue langsung sesak oleh keanehan luar biasa!", "narrowing eyes intensely leaning nose closer to starkly lit blue registry display", "tight angled close-up"),
                ("Di seluruh arsip resmi kota, pria ini ternyata tak pernah menikah ataupun memiliki seorang anak perempuan sama sekali!", "turning abruptly baffled toward pale silent Mr. Zero slumped by side console", "over-the-shoulder intense standoff shot"),
                ("Bukan cuma itu! Saat tombol UNDO tetap gue tekan paksa, seluruh server malah menolak dengan pesan ERROR MERAH!", "staggering backward shielding glasses as crimson warning alarms flash across server racks", "dynamic dutch-angle close-up"),
                ("Layar utama justru menampilkan peringatan dingin: 'Kode cadangan dua ditolak! Hanya User Inti Nol yang berhak menghapus!'", "craning neck upward squinting tensely at towering red master code projection overhead", "low-angle dramatic tilt shot"),
                ("Mr. Zero tertawa getir mengakui dirinya juga cuma korban aplikasi yang memorinya dicuci agar menjaga menara ini!", "backing half-step watching exhausted weary scientist slide worn backup drive across desk", "high-angle oblique shot"),
                ("Demi menemukan siapa User Inti Nol sebenarnya, gue memeriksa lantai bawah server sesuai kabel serat tua berdebu!", "prying steel floor hatch wide tracing thick ancient orange fiber cable downward", "wide three-quarter establishing shot"),
                ("Di ruang gelap bawah tanah tergeletak sebuah kotak hitam bersegel tahun dua ribu enam belas bertuliskan catatan tulisan tangan!", "descending damp narrow ladder beaming phone light onto dusty vintage 2016 prototype box", "medium three-quarter tracking angle"),
                ("Darah gue serasa membeku saat membaca tulisan di stiker kotak tua itu... lekuk hurufnya PERSIS tulisan tangan gue sendiri!", "lifting trembling dust-covered case closer recognizing unmistakable childhood handwriting loop", "medium three-quarter reaction shot"),
                ("Bimo berteriak kaget dari atas tangga karena layar monitor baru saja memuat foto arsip kasus tahun dua ribu enam belas!", "spinning rapidly upward meeting alarmed urgent shout echoing down dark server shaft", "wide dynamic action panorama"),
                ("Di foto arsip dua ribu enam belas tertulis 'Nadia, User Inti Nol' dengan tulisan tangan gue sendiri—apa yang gue lupakan?! Lanjut Part enam?", "widening terrified pupils bathed purely in blinding red archival timestamp flare before dark", "ultra close-up on widening eyes"),
            ],
        },
        6: {
            "episode_title": "Kotak Hitam Penyesalan Tahun 2016",
            "objective": "Mengakses memori terkunci di kotak hitam 2016 agar mengetahui kenapa Nadia menjadi User Inti Nol dan bagaimana mematikan kutukan aplikasi.",
            "mystery": "Mengapa ingatan Nadia tentang kecelakaan 2016 dan adiknya terkubur menjadi inti penggerak aplikasi merah?",
            "premise": "Kotak hitam 2016 memutar memori terhapus Nadia tentang adiknya yang hilang saat kecelakaan dan rasa bersalah yang melahirkan aplikasi itu.",
            "part_summary": "Nadia mengingat adiknya dan kecelakaan 2016 yang memicu lahirnya kotak prototipe penukar penyesalan sebelum server inti meledak.",
            "open_loop": "Mampukah Nadia memutus inti penyesalan di kotak hitam 2016 sebelum kota kehilangan seluruh memorinya?",
            "lingering_anomaly": "Begitu Nadia memutar kunci kotak 2016, lampu satu kota mendadak mati menyisakan jam digital Bimo berdetak mundur menuju pukul kejadian dulu!",
            "cliffhanger": "Seluruh lampu kota padam total, menyisakan satu pilihan mematikan inti kotak 2016 di tangan Nadia!",
            "env_key": "dark_box",
            "scenes": [
                ("Melihat foto rumah sakit tahun dua ribu enam belas di layar, kepingan ingatan terhapus akhirnya membanjiri kepala gue!", "gripping aching forehead kneeling tightly beside vintage open steel black box", "tight angled close-up"),
                ("Bimo buru-buru turun membantu menopang bahu gue supaya gue kuat menghadapi rekaman di dalam kotak hitam tua itu!", "bracing shoulder firmly beside loyal worried Bimo examining glowing blue memory chip", "medium two-shot three-quarter frame"),
                ("Begitu chip diputar ke layar portabel, suara tawa gadis kecil yang tadi di hologram langsung menggema jernih!", "leaning closely beside stunned Bimo watching vivid sunlit 2016 childhood home clip", "over-the-shoulder perspective shot"),
                ("Dia bukan putri Mr. Zero... gadis kecil berjaket pita kuning itu ternyata adik kandung gue sendiri, Lala!", "choking tearful gasp spotting familiar smiling little sister waving inside bright screen", "dynamic dutch-angle close-up"),
                ("Dulu sepuluh tahun lalu saat hujan deras di persimpangan, gue menyesal telat menahan tangan Lala menyeberang jalan.", "lowering damp eyelashes painfully watching blurred rainy intersection flashback lights glow", "high-angle oblique shot"),
                ("Rasa bersalah mendalam itu membangkitkan eksperimen proyek prototipe ayah gue yang diam-diam mencatat harapan: ingin mengedit kenyataan!", "clenching trembling dusty notebook detailing prototype regret engine formulas cleanly", "low-angle dramatic tilt shot"),
                ("Namun karena eksperimen itu dilarang dan disegel ayah pada dua ribu enam belas, kesedihan gue diam-diam mengikat sistem kotak!", "tracing cracked faded polaroid edges finding hidden silver activation date inside frame", "medium three-quarter tracking angle"),
                ("Selama ini Mr. Zero — mantan asisten ayah — memanfaatkan energi penyesalan gue demi terus mengoperasikan menara server!", "looking grimly upward through open hatch toward quiet guilty scientist watching overhead", "over-the-shoulder intense standoff shot"),
                ("Tahu alasan kotak merah ini tak bisa dihapus siapa pun: karena kuncinya cuma satu, penerimaan ikhlas dari User Inti Nol sendiri!", "rising courageously onto booted feet cradling cold black box securely beside chest", "low-angle heroic medium shot"),
                ("Tiba-tiba seluruh menara bergetar hebat dan lampu kota di luar jendela padam serentak menumpuk ribuan bayangan!", "staggering slightly beside alert Bimo staring across darkened city blocks lighting red", "wide dynamic action panorama"),
                ("Karena baterai server mencapai batas kritis, Bimo berteriak mengingatkan sisa waktu cuma tiga puluh detik sebelum semua korban lenyap!", "sprinting upstairs behind urgent Bimo gripping glowing black core box tightly", "medium three-quarter reaction shot"),
                ("Jam digital Bimo mendadak mundur ke menit kecelakaan dua ribu enam belas—mampukah gue menebus penyesalan dalam tiga puluh detik?! Lanjut Part tujuh?", "widening resolute pupils illuminated purely by blazing white countdown clock before black cut", "ultra close-up on widening eyes"),
            ],
        },
        7: {
            "episode_title": "Reset Nol Persen & Ingatan yang Pulang",
            "objective": "Melepas rasa bersalah masa lalu dan menekan tombol Reset Nol Persen pada kotak inti 2016 agar seluruh korban pulih.",
            "mystery": "Apakah setelah realitas di-reset ke titik nol tanpa editan, seluruh korban selamat dan persahabatan Nadia serta Bimo pulih utuh?",
            "premise": "Klimaks Season 3! Nadia menonaktifkan kotak inti 2016, memulihkan seluruh korban aplikasi merah serta kembali ke pelukan kenyataan.",
            "part_summary": "Nadia mematikan kotak inti 2016 secara permanen, mengembalikan ingatan seluruh korban, Bimo, dan menerima kepergian adiknya dengan damai.",
            "open_loop": "Kisah misteri baru siap dibuka tanpa terikat penyesalan aplikasi merah.",
            "cliffhanger": "Semua korban siuman dan foto polaroid Nadia serta Bimo kembali tajam utuh di bawah matahari pagi!",
            "env_key": "cyber_city",
            "scenes": [
                ("Di ruang server yang bergetar hebat, gue menancapkan kotak hitam dua ribu enam belas tepat ke inti sistem!", "slamming dusty vintage black core squarely onto blazing crimson master socket", "tight angled close-up"),
                ("Mr. Zero mencoba mencegah karena takut proyeknya berakhir, tapi Bimo menahan lengannya rapat agar gue menyelesaikan reset!", "holding stance behind heroic Bimo restraining desperate scientist away from blue console", "medium two-shot three-quarter frame"),
                ("Dengan napas tenang dan air mata hangat, gue berbisik merelakan kepergian Lala lalu menekan perintah 'RESET NOL PERSEN'!", "pressing steady calm thumb against glowing white confirmation pad amidst clearing sparks", "low-angle dramatic tilt shot"),
                ("Gelombang cahaya putih bersih memancar ke seluruh kota menyapu habis ratusan rekaman memori yang sempat dirampas!", "shielding squinting eyes beside relieved Bimo as bright purification wave expands calmly", "wide dynamic action panorama"),
                ("Layar hologram Lala di tabung kaca tersenyum hangat untuk terakhir kalinya sebelum luruh damai menjadi debu bintang!", "watching serene smiling sister hologram bow softly dissolving safely into bright air", "over-the-shoulder perspective shot"),
                ("Di lobi lantai bawah, puluhan korban aplikasi merah akhirnya siuman sambil memeluk keluarga mereka dengan lega!", "peeking down glass mezzanine seeing crying joyful families reunite below dim lights", "high-angle oblique shot"),
                ("Ponsel di genggaman gue padam bersih meninggalkan ikon aplikasi merah yang musnah selamanya tanpa jejak!", "lowering cleared cool smartphone gently gazing peacefully at normal home screen", "medium three-quarter reaction shot"),
                ("Mr. Zero terduduk diam menyadari bahwa cinta sejati tidak pernah bisa dibeli dengan mencuri hidup orang lain.", "glancing solemnly sideways past quiet scientist beside powered-down quiet racks", "over-the-shoulder intense standoff shot"),
                ("Saat melangkah keluar ke pelataran pagi, gue membuka dompet untuk mengecek foto polaroid buram kami kemarin.", "walking calmly outside glass lobby beneath soft golden morning sunrise horizon", "medium three-quarter tracking angle"),
                ("Tiba-tiba foto itu kembali tajam sempurna menampakkan senyum konyol Bimo... membuktikan semua telah pulih kembali utuh!", "lifting crisp vivid photograph carefully closer with shimmering tearful relieved grin", "dynamic dutch-angle close-up"),
                ("Dari kejauhan Bimo berlari sambil melambai santai: 'Woy Nadia! Nilai skripsi gue aman kan?' penuh tawa!", "spinning cheerfully around meeting breathless grinning Bimo jogging across sunlit plaza", "wide three-quarter establishing shot"),
                ("Terbukti menerima kenyataan jauh lebih kuat daripada tombol curang mana pun. Berani hadapi hidup tanpa jalan pintas?", "laughing brightly beside friendly Bimo bathed in warm glowing golden morning daylight", "low-angle heroic medium shot"),
            ],
        },
    },
}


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
    if len(scenes_raw) < min_scenes:
        return [f"jumlah adegan kurang dari {min_scenes}"]

    vo_list = [
        strip_speech_markers(str(sc.get("vo_cues") or sc.get("voiceover") or sc.get("vo") or "")).strip()
        for sc in scenes_raw
        if isinstance(sc, dict)
    ]
    vo_all = " ".join(vo_list).lower()
    wc_total = len(vo_all.split())
    if wc_total < min_words:
        errs.append(f"total kata VO terlalu pendek ({wc_total} kata < {min_words} kata untuk target durasi)")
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

    # 5. Validasi struktur pacing_map & highlight_map (10A) dan vo_segments (10B) bila diminta
    if enforce_structural_fields:
        pm = data.get("pacing_map")
        if isinstance(pm, list) and pm:
            tempos = [str(p.get("tempo", "")).lower() for p in pm if isinstance(p, dict)]
            if len(set(tempos)) < 2:
                errs.append("pacing_map monoton (butuh minimal 2 level tempo berbeda)")
            if any(tempos[i] == tempos[i + 1] == tempos[i + 2] for i in range(len(tempos) - 2)):
                errs.append("pacing_map punya 3 adegan berturut-turut dengan tempo sama")
        hl = data.get("highlight_map")
        if isinstance(hl, dict) and hl:
            for sp in hl.get("spotlights") or []:
                if "payoff" not in str(sp).lower():
                    errs.append(f"spotlight tanpa keterangan payoff: {sp}")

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
            # Cek emosi & emphasis segmen VO (§8 ekspresi-intonasi-vo)
            for seg in vsegs:
                if not isinstance(seg, dict):
                    continue
                em = str(seg.get("emotion", "")).strip().lower()
                if em and em not in VO_EMOTION_RECIPES and em not in {"narration", "dialogue", "curiga", "panik", "terkejut", "reflektif"}:
                    errs.append(f"emosi VO '{em}' tidak ada di 12 emosi baku (§3)")
                    break
                emp = seg.get("emphasis")
                if emp is not None and (not isinstance(emp, list) or len(emp) == 0):
                    errs.append("segmen VO wajib menyertakan 'emphasis' 1-3 kata penting")
                    break

        # Cek ritme panjang kalimat (§6.4): larang 3+ kalimat berurutan dengan panjang kata nyaris identik di AI
        sent_lens = [
            len(s.strip().split())
            for s in re.split(r"[.!?]+", " ".join(vo_list))
            if s.strip()
        ]
        if len(sent_lens) >= 6:
            flat_runs = sum(
                1 for idx_l in range(len(sent_lens) - 2)
                if max(sent_lens[idx_l:idx_l + 3]) - min(sent_lens[idx_l:idx_l + 3]) <= 1
            )
            if flat_runs >= 3:
                errs.append("ritme panjang kalimat terlalu seragam (buat kontras kalimat panjang dan pendek sesuai §6.4)")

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


_EMOTION_SYNONYM_MAP = {
    "curiga": "waspada",
    "hati-hati": "waspada",
    "panik": "tegang",
    "genting": "tegang",
    "terkejut": "kaget",
    "kejut": "kaget",
    "shock": "kaget",
    "reflektif": "lega",
    "narration": "netral",
    "dialogue": "netral",
    "hangat": "haru",
    "lucu": "ceria",
    "kocak": "ceria",
}

_EMPHASIS_STOPWORDS = {
    "yang", "dan", "di", "ke", "dari", "pada", "untuk", "dengan", "atau", "juga",
    "ini", "itu", "nya", "gue", "aku", "kamu", "lu", "dia", "ia", "mereka", "kita",
    "kami", "saat", "ketika", "pas", "waktu", "karena", "sebab", "lalu", "terus",
    "tapi", "namun", "padahal", "agar", "biar", "supaya", "kalau", "bila", "sudah",
    "udah", "telah", "masih", "lagi", "bisa", "harus", "wajib", "adalah", "saja",
    "cuma", "hanya", "jadi", "akan", "bakal", "tak", "tidak", "nggak",
}


def _normalize_std_emotion(raw_emo: str, fallback: str = "netral") -> str:
    low = str(raw_emo or "").strip().lower()
    if low in VO_EMOTION_RECIPES:
        return low
    if low in _EMOTION_SYNONYM_MAP:
        return _EMOTION_SYNONYM_MAP[low]
    return fallback if fallback in VO_EMOTION_RECIPES else "netral"


def _classify_vo_emotion(
    vo_text: str,
    scene_idx: int,
    total_scenes: int,
    tone: str = "",
    mood_key: str = "misteri_malam",
    is_peak: bool = False,
) -> str:
    """Pilih 1 emosi baku (§3) sesuai kurva emosi & proporsi 60% netral-hangat / 40% beremosi tajam."""
    low = str(vo_text or "").lower()
    is_last = scene_idx >= total_scenes - 1

    if scene_idx == 0:
        if any(k in low for k in ("tiba-tiba", "mendadak", "minus", "mati", "terkejut", "melotot", "bom", "meledak")):
            return "kaget"
        return "penasaran"

    if is_peak:
        if any(k in low for k in ("menangis", "peluk", "ayah", "ibu", "adik", "rindu", "maaf", "terima kasih", "pulang", "haru", "senyum")):
            return "haru"
        if any(k in low for k in ("sirna", "selamat", "tuntas", "tenang", "lega", "terkabul", "berhasil")):
            return "lega"
        return "kaget"

    if is_last:
        if "?" in low:
            return "penasaran"
        if any(k in low for k in ("menangis", "haru", "kenangan", "rindu", "maaf", "ayah", "ibu")):
            return "haru"
        return "lega"

    if tone in _EMOTION_SYNONYM_MAP and tone != "narration":
        mapped = _EMOTION_SYNONYM_MAP[tone]
        if mapped != "netral":
            return mapped

    if any(k in low for k in ("ejek", "tertawa sinis", "remeh", "bodoh", "picik", "sombong")):
        return "sinis"
    if any(k in low for k in ("ternyata", "gila", "terungkap", "tak percaya", "anehnya", "barusan", "mustahil")) and ("!" in low or scene_idx >= 3):
        return "kaget"
    if any(k in low for k in ("menangis", "rindu", "air mata", "gemetar haru", "tersenyum lega", "hati")):
        return "haru"
    if any(k in low for k in ("meninggal", "hilang", "tiada", "duka", "kesepian", "sedih")):
        return "sedih"
    if any(k in low for k in ("lari", "pacu", "kunci", "darurat", "berpacu", "detik", "menit terakhir", "serang", "hajar", "panik")):
        return "tegang"
    if any(k in low for k in ("membeku", "merinding", "mengancam", "mencekam", "gelap", "mengintip", "wajah pucat", "darah")):
        return "takut" if scene_idx >= 4 else "waspada"
    if any(k in low for k in ("marah", "bentak", "geram", "menggertak", "balas")):
        return "marah"
    if mood_key == "siang_komedi" and any(k in low for k in ("kocak", "kocheng", "lucu", "ketawa", "senyum", "sosis", "hore", "ajaib")):
        return "ceria"
    if tone == "suspense" and scene_idx in (2, 4, 6):
        return "waspada"
    if any(k in low for k in ("curiga", "menguji", "aneh", "ganjil", "berbunyi klik")):
        return "waspada" if scene_idx % 2 == 0 else "penasaran"
    # Mayoritas segmen jembatan tetap netral-hangat agar kontras klimaks menonjol (§1.5)
    return "netral"


def _extract_vo_emphasis(text: str, max_items: int = 3) -> list:
    """Pilih 1-3 kata/frasa informasi hidup (bukan kata sambung) untuk ditekan."""
    clean = strip_speech_markers(text)
    words = re.findall(r"[A-Za-z0-9'-]+", clean)
    candidates = []
    for i, w in enumerate(words):
        wl = w.lower().strip("'-")
        if len(wl) <= 3 or wl in _EMPHASIS_STOPWORDS:
            continue
        score = len(wl)
        if w[0].isupper() and i > 0:
            score += 4
        if any(k in wl for k in ("nol", "minus", "delapan", "sepuluh", "kaget", "kilat", "amplop", "jendela", "darurat", "rahasia", "nyawa", "waktu", "surat", "kunci")):
            score += 5
        if i == len(words) - 1:
            score += 3
        candidates.append((score, i, w.strip("'-")))
    candidates.sort(key=lambda x: (-x[0], x[1]))
    chosen = []
    seen_l = set()
    for _, _, tok in candidates:
        if tok.lower() not in seen_l:
            seen_l.add(tok.lower())
            chosen.append(tok)
        if len(chosen) >= max_items:
            break
    if not chosen:
        fallback_toks = [w for w in words if len(w) > 2][:2]
        chosen = fallback_toks or ["momen ini"]
    return chosen[:max_items]


def _pick_segment_intonation(text: str, emotion: str, is_hook: bool, is_closing: bool, break_count: list) -> str:
    txt = str(text or "").strip()
    if ("—" in txt or "--" in txt) and emotion in ("kaget", "takut") and break_count[0] < 2:
        break_count[0] += 1
        return "patah di tengah"
    if "?" in txt or is_hook or (is_closing and "?" in txt):
        return "naik di akhir"
    if emotion in ("sinis", "marah", "waspada"):
        return "datar menekan"
    if emotion in ("sedih", "haru", "lega"):
        return "jatuh di akhir"
    if emotion == "tegang":
        return "naik di akhir"
    if emotion == "kaget":
        return "naik di akhir" if txt.endswith("!") else "jatuh di akhir"
    return "naik-turun gelombang"


def _build_pacing_and_highlights(
    scenes: list,
    blueprint: dict = None,
    mood_key: str = "misteri_malam",
    archetype: str = "",
    ai_pacing: list = None,
    ai_hl: dict = None,
) -> tuple:
    """Bangun/normalisasi pacing_map & highlight_map (Storycraft 10A) selaras durasi aktual tiap adegan."""
    n = len(scenes)
    if n == 0:
        return [], {}

    bp = blueprint or {}
    # Tentukan adegan story_highlight tunggal (biasanya puncak klimaks di adegan 8..n-1)
    best_hl_idx = max(0, min(n - 2, n - 3))
    max_dur = -1.0
    for i in range(max(5, n - 5), max(6, n - 1)):
        if i < n:
            d = float(scenes[i].get("duration_seconds", 0.0) or 0.0)
            if d > max_dur:
                max_dur = d
                best_hl_idx = i

    if mood_key == "siang_komedi" or archetype == "comedy_chaos":
        pattern = ["fast", "moderate", "fast", "slow", "fast", "moderate", "pause", "fast", "slow", "moderate", "fast", "moderate"]
        curve = "Ringan -> konyol -> panik lucu -> terkejut -> lega tertawa"
    elif archetype in ("confined_survival", "rain_action"):
        pattern = ["fast", "moderate", "slow", "fast", "pause", "slow", "moderate", "fast", "slow", "fast", "moderate", "pause"]
        curve = "Mencekam -> terdesak -> genting -> berpacu -> lega"
    else:
        pattern = ["fast", "slow", "moderate", "fast", "slow", "pause", "moderate", "fast", "slow", "pause", "slow", "moderate"]
        curve = "Penasaran -> curiga -> tegang -> terkejut -> terjawab"

    scene_secs = []
    for i, sc in enumerate(scenes):
        dur = float(sc.get("duration_seconds", 0.0) or 0.0)
        inter_p = float(sc.get("inter_pause_after", 0.0) or 0.0)
        if dur <= 0.2:
            wc = len(strip_speech_markers(sc.get("voiceover", "")).split())
            dur = round(max(4.5, wc / 2.25 + 0.5), 1)
        scene_secs.append(round(dur + (inter_p if i < n - 1 else 0.0), 1))

    # Cek apakah ai_pacing sudah valid tanpa 3 berurutan sama & total cocok +/- 10s
    use_ai_p = False
    if isinstance(ai_pacing, list) and len(ai_pacing) >= n - 1:
        ai_tempos = [str(p.get("tempo", "")).strip().lower() for p in ai_pacing[:n] if isinstance(p, dict)]
        valid_set = all(t in ("fast", "moderate", "slow", "pause") for t in ai_tempos)
        if (
            len(ai_tempos) == n
            and valid_set
            and len(set(ai_tempos)) >= 2
            and not any(ai_tempos[i] == ai_tempos[i + 1] == ai_tempos[i + 2] for i in range(n - 2))
        ):
            use_ai_p = True

    pacing_map = []
    for i, sc in enumerate(scenes):
        sid = int(sc.get("scene_id", i + 1))
        vo_sync = str(sc.get("vo_sync_cues") or "")
        vo_clean = strip_speech_markers(sc.get("voiceover", ""))
        tone = str(sc.get("tone") or "narration").lower()

        if use_ai_p:
            ai_item = ai_pacing[i]
            tempo = str(ai_item.get("tempo", pattern[i % len(pattern)])).lower()
            emotion = str(ai_item.get("emotion") or "").strip()
            focus = str(ai_item.get("focus") or "").strip()
        else:
            tempo = pattern[i % len(pattern)]
            if "[jeda" in vo_sync.lower() and i >= 2 and not (i >= 2 and pacing_map[i - 1]["tempo"] == "pause" and pacing_map[i - 2]["tempo"] == "pause"):
                tempo = "pause"
            emotion = ""
            focus = ""

        if i == best_hl_idx and tempo == "fast":
            tempo = "slow"
        # Jaga agar jangan pernah 3 adegan berurutan ber-tempo sama
        if i >= 2 and pacing_map[i - 1]["tempo"] == tempo and pacing_map[i - 2]["tempo"] == tempo:
            for alt in ("moderate", "slow", "fast"):
                if alt != tempo:
                    tempo = alt
                    break

        if use_ai_p and str(emotion or "").strip():
            emotion = _normalize_std_emotion(emotion, fallback="netral")
        else:
            emotion = _classify_vo_emotion(
                vo_clean,
                scene_idx=i,
                total_scenes=n,
                tone=tone,
                mood_key=mood_key,
                is_peak=(i == best_hl_idx),
            )
        # Jaga agar tidak ada >3 adegan berurutan ber-emosi identik (kecuali dengan perubahan intensity di vo_segments)
        if i >= 2 and pacing_map[i - 1]["emotion"] == emotion and pacing_map[i - 2]["emotion"] == emotion and i != best_hl_idx:
            emotion = "netral" if emotion != "netral" else "penasaran"
        if not focus:
            words_f = [w for w in vo_clean.split() if len(w) > 3]
            focus = " ".join(words_f[:4]) or f"adegan {sid}"

        pacing_map.append({
            "scene_id": sid,
            "tempo": tempo,
            "est_sec": scene_secs[i],
            "emotion": emotion[:28],
            "focus": focus[:48],
        })

    # Highlight map (1 story_highlight, scene_highlights, spotlights dengan payoff eksplisit)
    hl_txt = strip_speech_markers(scenes[best_hl_idx].get("voiceover", ""))
    default_sh = f"Adegan {best_hl_idx + 1} — {' '.join(hl_txt.split()[:9])}"
    default_clues = (bp.get("ending_secret") or {}).get("planted_clues") or []
    spotlights = []
    for cl_i, cl in enumerate(default_clues[:2]):
        cl_s = str(cl).strip()
        if "payoff" not in cl_s.lower():
            cl_s = f"{cl_s} (payoff: Adegan {best_hl_idx + 1})"
        spotlights.append(cl_s)
    if not spotlights:
        spotlights = [
            f"Adegan 2 — Petunjuk pemicu awal cerita (payoff: Adegan {best_hl_idx + 1})",
            f"Adegan {max(3, min(5, n - 2))} — Hambatan penentu keputusan tokoh (payoff: Adegan {n - 1})",
        ]

    if isinstance(ai_hl, dict) and str(ai_hl.get("story_highlight", "")).strip():
        sh_val = str(ai_hl["story_highlight"]).strip()
        raw_sps = [str(sp).strip() for sp in (ai_hl.get("spotlights") or []) if str(sp).strip()]
        norm_sps = [
            sp if "payoff" in sp.lower() else f"{sp} (payoff: Adegan {best_hl_idx + 1})"
            for sp in raw_sps[:3]
        ] or spotlights
        highlight_map = {
            "emotion_curve": str(ai_hl.get("emotion_curve") or curve).strip(),
            "story_highlight": sh_val,
            "scene_highlights": list(ai_hl.get("scene_highlights") or [f"Adegan 1 — Hook pembuka", sh_val])[:4],
            "spotlights": norm_sps,
        }
    else:
        highlight_map = {
            "emotion_curve": curve,
            "story_highlight": default_sh,
            "scene_highlights": [
                f"Adegan 1 — Hook anomali pembuka",
                default_sh,
                f"Adegan {n} — Penutup & pertanyaan penonton",
            ],
            "spotlights": spotlights,
        }
    return pacing_map, highlight_map


def _guess_speaker_profile(name: str, role_desc: str = "", default_voice: str = "male_energetic") -> dict:
    blob = f"{name} {role_desc}".lower()
    is_female = any(k in blob for k in ("girl", "woman", "female", "cewek", "gadis", "ibu", "bu ", "mbah", "nadia", "vina", "tari", "salsa", "lara", "laras", "rina", "maya", "mira", "dewi", "rani", "ratna", "sari", "cita", "citra", "nisa", "clara", "kira", "lala", "putri"))
    is_older = any(k in blob for k in ("old", "elder", "50", "52", "58", "60", "pak ", "bu ", "mbah", "ayah", "head", "principal", "warden", "middle-aged", "tua", "paruh baya", "zero", "wardana"))
    return {
        "gender": "female" if is_female else "male",
        "age": "adult" if is_older else "young",
        "tone": "dingin berwibawa" if is_older else ("tegas emosional" if is_female else "hangat ekspresif"),
    }


def _enrich_vo_segments(
    raw_segs: list,
    total_scenes: int,
    pacing_map: list = None,
    highlight_map: dict = None,
    is_fallback: bool = False,
) -> list:
    """Lengkapi setiap segmen VO dengan 12 emosi baku (§3), intensity, intonasi (§4), emphasis, pause & prosodi aman (§5)."""
    pm_by_sid = {int(p.get("scene_id", 0)): p for p in (pacing_map or []) if isinstance(p, dict)}
    peak_sid = max(1, total_scenes - 2)
    sh_val = (highlight_map or {}).get("story_highlight", "")
    if isinstance(sh_val, dict) and sh_val.get("scene"):
        peak_sid = int(sh_val["scene"])
    elif isinstance(sh_val, str):
        m_pk = re.search(r"adegan\s+(\d+)", sh_val, flags=re.IGNORECASE)
        if m_pk:
            peak_sid = int(m_pk.group(1))

    # Pecah adegan non-fallback bila dalam 1 adegan ada emosi kontras (kalimat 1 tenang + kalimat 2 twist/kaget)
    split_segs = []
    if not is_fallback:
        for seg in raw_segs:
            txt = str(seg.get("text", "")).strip()
            parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", txt) if p.strip()]
            if len(parts) >= 2 and seg.get("emotion") is None:
                second_low = parts[-1].lower()
                if any(k in second_low for k in ("tiba-tiba", "ternyata", "mendadak", "gila")) or "?" in parts[-1]:
                    first_txt = " ".join(parts[:-1])
                    s1 = dict(seg, text=first_txt)
                    s2 = dict(seg, text=parts[-1], _split_second=True)
                    split_segs.extend([s1, s2])
                    continue
            split_segs.append(dict(seg))
    else:
        split_segs = [dict(s) for s in raw_segs]

    n_segs = len(split_segs)
    break_count = [0]
    last_spk_prosody = {}
    enriched = []
    # Terakhir kali emosi berulang (untuk jaga perubahan intensity >= 0.2 per §3)
    same_emo_streak = 0
    prev_emo = None
    peak_seen = False

    for idx_s, seg in enumerate(split_segs):
        sid = int(seg.get("scene_id") or seg.get("scene") or 1)
        spk = str(seg.get("speaker") or "narator").strip() or "narator"
        txt = strip_speech_markers(str(seg.get("text") or "").strip())
        is_hook = sid == 1 and idx_s == 0
        is_peak = sid == peak_sid
        is_closing = sid >= total_scenes and idx_s == n_segs - 1

        if is_fallback:
            emo = "netral"
            if is_hook:
                base_inten = 0.72
            elif is_peak:
                base_inten = 0.90
            elif is_closing:
                base_inten = 0.62
            else:
                base_inten = 0.55 if idx_s % 2 == 1 else 0.30
        else:
            pm_emo = str((pm_by_sid.get(sid) or {}).get("emotion") or "")
            raw_emo = seg.get("emotion")
            if seg.get("_split_second"):
                emo = _classify_vo_emotion(txt, sid - 1, total_scenes, is_peak=is_peak)
            elif raw_emo and str(raw_emo).strip().lower() in VO_EMOTION_RECIPES:
                emo = str(raw_emo).strip().lower()
            elif raw_emo and str(raw_emo).strip().lower() not in ("narration", "dialogue"):
                emo = _normalize_std_emotion(str(raw_emo), fallback=pm_emo or "netral")
            else:
                emo = _normalize_std_emotion(pm_emo, fallback=_classify_vo_emotion(txt, sid - 1, total_scenes, is_peak=is_peak))

            # Jangan >3 segmen berturut-turut dengan emosi identik tanpa perbedaan intensity
            if emo == prev_emo:
                same_emo_streak += 1
            else:
                same_emo_streak = 1
            if same_emo_streak >= 4 and not is_peak:
                emo = "netral" if emo != "netral" else "penasaran"
                same_emo_streak = 1

            raw_inten = seg.get("intensity")
            if raw_inten is not None:
                base_inten = max(0.1, min(1.0, float(raw_inten)))
            elif is_peak:
                base_inten = 0.95
            elif is_hook:
                base_inten = 0.80
            elif is_closing:
                base_inten = 0.62
            elif emo == "netral":
                base_inten = 0.48 if (idx_s % 2 == 1 and same_emo_streak >= 2) else 0.28
            elif emo in ("kaget", "tegang", "takut", "marah"):
                base_inten = 0.76
            elif emo in ("haru", "sedih"):
                base_inten = 0.70
            else:
                base_inten = 0.58

        # Jaga agar intensity klimaks selalu tertinggi di video (kecuali dipastikan >=0.95 & non-peak <=0.85)
        if is_peak:
            base_inten = max(0.92, base_inten)
            peak_seen = True
        else:
            base_inten = min(0.86, base_inten)

        # Pastikan jika emosi sama >= 3 berturut-turut tetap beda intensity >= 0.22
        if enriched and emo == prev_emo and abs(base_inten - float(enriched[-1]["intensity"])) < 0.2 and same_emo_streak >= 3:
            alt_i = round(base_inten - 0.25, 2) if base_inten >= 0.55 else round(base_inten + 0.25, 2)
            base_inten = max(0.2, min(0.86 if not is_peak else 0.96, alt_i))

        prev_emo = emo
        inton = seg.get("intonation")
        if inton:
            inton = normalize_vo_intonation(str(inton))
            if inton == "patah di tengah":
                if break_count[0] >= 2:
                    inton = "jatuh di akhir"
                else:
                    break_count[0] += 1
        else:
            inton = _pick_segment_intonation(txt, emo, is_hook, is_closing, break_count)

        emp_raw = seg.get("emphasis")
        if isinstance(emp_raw, list) and emp_raw:
            emphasis = [str(w).strip() for w in emp_raw if str(w).strip()][:3]
        else:
            emphasis = _extract_vo_emphasis(txt, max_items=3)

        p_before = int(seg.get("pause_before_ms") or 0)
        p_after = int(seg.get("pause_after_ms") or 0)
        if p_before <= 0:
            if is_peak and not peak_seen:
                p_before = 650
            elif is_peak:
                p_before = 650
            elif is_closing and "?" in txt:
                p_before = 420
            elif idx_s > 0 and inton == "patah di tengah":
                p_before = 350
        if p_after <= 0:
            if inton == "patah di tengah":
                p_after = 600
            elif is_hook:
                p_after = 600
            elif is_closing:
                p_after = 450
            else:
                p_after = 380

        # Pada klimaks, rate sedikit melambat -5..-8% bila emosi kaget/haru sesuai §7
        exp_rate = seg.get("rate")
        if exp_rate is None and is_peak and emo == "kaget":
            exp_rate = "-6%"

        spk_l = spk.lower()
        prev_r, prev_p = last_spk_prosody.get(spk_l, (None, None))
        rel_r, rel_p, _ = compute_segment_prosody(
            emotion=emo,
            intensity=base_inten,
            intonation=inton,
            explicit_rate=exp_rate,
            explicit_pitch=seg.get("pitch"),
            prev_rate=prev_r,
            prev_pitch=prev_p,
        )
        last_spk_prosody[spk_l] = (rel_r, rel_p)

        enriched.append({
            "scene": sid,
            "scene_id": sid,
            "speaker": spk,
            "text": txt,
            "emotion": emo,
            "intensity": round(float(base_inten), 2),
            "intonation": inton,
            "emphasis": emphasis,
            "pause_before_ms": p_before,
            "pause_after_ms": p_after,
            "rate": f"{rel_r:+d}%",
            "pitch": f"{rel_p:+d}Hz",
        })
    return enriched


def _extract_voice_cast_and_segments(
    scenes: list,
    char_bible: str = "",
    lead_char: str = "",
    voice_preset: str = "male_energetic",
    ai_cast: dict = None,
    ai_segments: list = None,
    is_fallback: bool = False,
    locked_cast: dict = None,
    pacing_map: list = None,
    highlight_map: dict = None,
) -> tuple:
    """Bangun Peta Suara + Peta Ekspresi VO (voice_cast <= 3 suara, <= 40% dialog, 12 emosi §3)."""
    nar_gender = "female" if "female" in str(voice_preset).lower() else "male"
    base_cast = {"narator": {"gender": nar_gender, "age": "young", "tone": "narator utama sinematik"}}
    if isinstance(locked_cast, dict):
        for k, v in locked_cast.items():
            if k not in base_cast and len(base_cast) < 3:
                base_cast[k] = v

    if is_fallback:
        segs = [
            {
                "scene_id": int(sc.get("scene_id", i + 1)),
                "speaker": "narator",
                "text": strip_speech_markers(sc.get("voiceover", "")),
                "emotion": "netral",
            }
            for i, sc in enumerate(scenes)
        ]
        return base_cast, _enrich_vo_segments(
            segs, len(scenes), pacing_map=pacing_map, highlight_map=highlight_map, is_fallback=True
        )

    bible_entries = extract_character_names_from_bible(char_bible or lead_char)
    bible_map = {}
    for full_n, first_tok, role in bible_entries:
        bible_map[full_n.lower()] = (full_n, role)
        bible_map[first_tok.lower()] = (full_n, role)

    # Gunakan ai_segments bila valid (<= 3 speaker, <= 40% kata dialog)
    if isinstance(ai_segments, list) and ai_segments:
        cast_out = dict(base_cast)
        if isinstance(ai_cast, dict):
            for spk, prof in ai_cast.items():
                spk_s = str(spk).strip()
                if not spk_s or spk_s.lower() == "narator":
                    continue
                if spk_s not in cast_out and len(cast_out) < 3:
                    cast_out[spk_s] = prof if isinstance(prof, dict) else _guess_speaker_profile(spk_s)
        valid_segs = []
        tot_w = 0
        dlg_w = 0
        cast_low = {k.lower(): k for k in cast_out}
        for s in ai_segments:
            if not isinstance(s, dict) or not str(s.get("text", "")).strip():
                continue
            sp_raw = str(s.get("speaker") or "narator").strip()
            sp_key = cast_low.get(sp_raw.lower())
            if not sp_key and len(cast_out) < 3 and sp_raw.lower() in bible_map:
                canon_name, role_desc = bible_map[sp_raw.lower()]
                cast_out[canon_name] = _guess_speaker_profile(canon_name, role_desc)
                cast_low[canon_name.lower()] = canon_name
                sp_key = canon_name
            if not sp_key:
                sp_key = "narator"
            txt = strip_speech_markers(str(s.get("text")).strip())
            wc = len(txt.split())
            tot_w += wc
            if sp_key != "narator":
                dlg_w += wc
            valid_segs.append({
                "scene_id": int(s.get("scene_id") or s.get("scene") or 1),
                "speaker": sp_key,
                "text": txt,
                "emotion": str(s.get("emotion") or "netral"),
                "intensity": s.get("intensity"),
                "intonation": s.get("intonation"),
                "emphasis": s.get("emphasis"),
                "pause_before_ms": s.get("pause_before_ms"),
                "pause_after_ms": s.get("pause_after_ms"),
                "rate": s.get("rate"),
                "pitch": s.get("pitch"),
            })
        if valid_segs and len(cast_out) <= 3 and (tot_w == 0 or dlg_w / float(tot_w) <= 0.42):
            return cast_out, _enrich_vo_segments(
                valid_segs, len(scenes), pacing_map=pacing_map, highlight_map=highlight_map, is_fallback=False
            )

    # Ekstraksi dialog petik kunci untuk Vault (khusus bila ada tokoh pendukung/antagonis di Character Bible)
    cast_out = dict(base_cast)
    segs_out = []
    tot_words = sum(len(strip_speech_markers(sc.get("voiceover", "")).split()) for sc in scenes)
    dlg_budget = int(tot_words * 0.35)
    dlg_used = 0
    non_lead_chars = bible_entries[1:] if len(bible_entries) >= 2 else []

    for i, sc in enumerate(scenes):
        sid = int(sc.get("scene_id", i + 1))
        vo = strip_speech_markers(sc.get("voiceover", ""))
        # Deteksi kutipan ucapan karakter: ...: '...' atau '...'
        m = re.match(r"^(.*?)(?::\s*|\s+)'([^']{6,})'(.*)$", vo)
        assigned_speaker = None
        if m and non_lead_chars:
            pre_txt = m.group(1).strip()
            quote_txt = m.group(2).strip()
            post_txt = m.group(3).strip()
            pre_low = pre_txt.lower()
            # Cocokkan pembicara dari frasa pengantar sebelum titik dua
            for full_n, first_tok, role in bible_entries:
                if first_tok.lower() in pre_low or full_n.lower() in pre_low:
                    assigned_speaker = full_n
                    role_for_sp = role
                    break
            if not assigned_speaker and len(bible_entries) >= 2 and any(k in pre_low for k in ("ia ", "beliau ", "bos", "kepala sekolah", "penjaga", "pria", "suara", "gadis", "cewek")):
                assigned_speaker = non_lead_chars[0][0]
                role_for_sp = non_lead_chars[0][2]
            if assigned_speaker and (assigned_speaker in cast_out or len(cast_out) < 3) and (dlg_used + len(quote_txt.split()) <= dlg_budget):
                if assigned_speaker not in cast_out:
                    cast_out[assigned_speaker] = _guess_speaker_profile(assigned_speaker, role_for_sp)
                if pre_txt:
                    segs_out.append({"scene_id": sid, "speaker": "narator", "text": pre_txt.rstrip(":") + ".", "emotion": None})
                dlg_emo = "sinis" if any(k in pre_low for k in ("ejek", "tertawa", "ancam", "dingin")) else ("haru" if "terima kasih" in quote_txt.lower() else "tegang")
                segs_out.append({"scene_id": sid, "speaker": assigned_speaker, "text": quote_txt, "emotion": dlg_emo})
                dlg_used += len(quote_txt.split())
                if post_txt:
                    segs_out.append({"scene_id": sid, "speaker": "narator", "text": post_txt.lstrip("!?. "), "emotion": None})
                continue
        segs_out.append({"scene_id": sid, "speaker": "narator", "text": vo, "emotion": None})
    return cast_out, _enrich_vo_segments(
        segs_out, len(scenes), pacing_map=pacing_map, highlight_map=highlight_map, is_fallback=False
    )


def _build_series_part1_setup_beats(
    title: str,
    char_bible: str,
    niche: str,
    series_state: dict,
    next_part_word: str = "dua",
) -> tuple:
    """Bangun 12 adegan SETUP Part 1 khusus serial dinamis: kenalkan dunia, tokoh & premis judul SEBELUM bahaya."""
    entries = extract_character_names_from_bible(char_bible)
    lead_name = entries[0][0] if entries else "Nara"
    ally_name = entries[1][0] if len(entries) >= 2 else "Damar"
    premise_hook = str(series_state.get("premise_hook") or "").strip()
    kws = extract_content_keywords(f"{title} {premise_hook}", max_keywords=5)
    kw_line = ", ".join(kws[:3]) if kws else title.lower()
    t_short = title.split(":", 1)[0].strip()

    obj = f"Menyelidiki kejanggalan nyata {t_short} agar {lead_name} memahami aturan tersembunyi tempat tersebut sebelum terlambat."
    mys = f"Mengapa anomali {t_short} ({kw_line}) muncul tepat ketika {lead_name} bertugas sendirian?"
    anom = f"Pada catatan pengawasan lokasi {t_short}, nama {lead_name} justru sudah tercatat masuk tiga tahun sebelum hari pertamanya bekerja."

    beats = [
        (f"Hari pertama gue bertugas malam ini terasa biasa saja... sampai gue berhadapan langsung dengan misteri {t_short}!", "halting startled in three-quarter stance gazing upward with crisp curious focus", _CAMERA_SHOT_CYCLE[0]),
        (f"Namaku {lead_name}, dan malam ini jadwal rutin membawa langkah gue memeriksa bagian yang berkaitan erat dengan {kw_line}.", "leaning slightly forward adjusting lanyard card beside dim concrete doorway", _CAMERA_SHOT_CYCLE[1]),
        (f"Menurut {ally_name}, senior yang berjaga sebelumnya, {premise_hook or ('jangan pernah mencoba membuka jalur ' + t_short + ' setelah tengah malam.')}", "glancing sideways listening carefully to urgent warning beside dim desk", _CAMERA_SHOT_CYCLE[2]),
        (f"Awalnya gue mengira itu cuma lelucon anak lama buat menakut-nakuti pegawai baru biar nggak melanggar aturan.", "smirking skeptically half-turned sliding pocket notebook neatly into jacket", _CAMERA_SHOT_CYCLE[3]),
        (f"Namun pukul dua belas tepat, indikator utama menyala aneh memicu suara mekanis tepat dari arah {t_short}!", "freezing mid-step widening startled eyes toward glowing pulsing panel ahead", _CAMERA_SHOT_CYCLE[4]),
        (f"Demi memastikan bukan sekadar korsleting listrik, gue mendekat pelan untuk memeriksa sumber sinyal ganjil tersebut.", "creeping forward holding steady flashlight beam across quiet shadowed hall", _CAMERA_SHOT_CYCLE[5]),
        (f"Seketika pintu akses di belakang gue mengunci rapat otomatis—meninggalkan udara dingin menusuk sampai ke tulang!", "whipping sharply backward gripping cold unyielding handle in rising tension", _CAMERA_SHOT_CYCLE[6]),
        (f"Di dalam ruang sunyi itu tergeletak buku catatan harian dengan aturan tertulis tentang bahaya {kw_line}!", "lifting dusty weathered logbook carefully under harsh side pocket lantern beam", _CAMERA_SHOT_CYCLE[7]),
        (f"Saat {ally_name} mencoba menghubungi lewat interkom, suaranya mendadak terputus disusul langkah kaki berat mendekat dari balik kaca.", "spinning briskly toward shadowed glass partition gripping intercom tightly", _CAMERA_SHOT_CYCLE[8]),
        (f"Supaya nggak tertangkap tangan sebelum mencari jalan keluar, gue memadamkan senter lalu bersembunyi di balik meja utama!", "ducking swiftly sideways behind metal desk shielding face in tight shadow", _CAMERA_SHOT_CYCLE[9]),
        (f"Ketika sorot cahaya penelusuran lewat, layar pengawas di dinding menyala menampilkan arsip pengawasan tahun lalu!", "peeking cautiously upward squinting intensely at glowing blue security ledger", _CAMERA_SHOT_CYCLE[10]),
        (f"Gila... di daftar penghuni {t_short} tertulis jelas nama lengkap gue sejak tiga tahun silam—padahal ini hari pertamaku?! Lanjut Part {next_part_word}?", "widening terrified pupils illuminated purely by crisp crimson record glow before blackout", _CAMERA_SHOT_CYCLE[11]),
    ]
    return obj, mys, anom, beats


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
        has_generic_q = "gimana menurut kalian" in last_low or "bagaimana menurut kalian" in last_low
        if has_generic_q or not has_question:
            if has_generic_q:
                last_vo = re.sub(
                    r"(?:gimana|bagaimana)\s+menurut\s+kalian[^.!?]*[.!?]?",
                    "Kalau kejadian ini menimpa lu malam ini, lu pilih hadapi atau kabur?",
                    last_vo,
                    flags=re.IGNORECASE,
                ).strip()
            else:
                last_vo = last_vo.rstrip(".!") + " Kalau itu terjadi di depan lu, berani ambil atau mundur?"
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


def _trim_beats_for_variant_b(raw_scenes_or_beats: list, target_n: int = 10) -> list:
    """Padatkan 12 beat/scene menjadi 9-10 scene untuk eksperimen Varian B (50-65s, target <=145 kata §10C.2)."""
    if len(raw_scenes_or_beats) <= 9:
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
    if sum(_beat_words(x) for x in trimmed) > 142 and len(raw_scenes_or_beats) >= 11:
        # Turunkan ke 9 adegan padat agar durasi speech plan (termasuk jeda konteks) masuk 55-68s
        drop_9 = {3, 5, 8} if len(raw_scenes_or_beats) >= 12 else {3, 6}
        trimmed = [item for idx, item in enumerate(raw_scenes_or_beats) if idx not in drop_9][:9]
    return trimmed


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
        anom = f"Tiga menit setelah uji coba pertama di {t_short}, jam dinding di ruangan mundur persis satu jam."
        beats = [
            (f"Baru lima menit pegang sistem {t_short}, layar aneh langsung nyala tanpa colokan listrik!", "halting startled in three-quarter stance gazing intently at glowing impossible panel", _CAMERA_SHOT_CYCLE[0]),
            (f"Namaku {lead_name}, dan aturan tempat ini terkait erat dengan {kw_line}.", "leaning slightly forward adjusting lanyard card beside dim doorway", _CAMERA_SHOT_CYCLE[1]),
            (f"Menurut {ally_name}, siapapun dilarang melanggar batas {t_short} agar nggak celaka malam ini.", "glancing sideways listening carefully to urgent warning beside dim desk", _CAMERA_SHOT_CYCLE[2]),
            (f"Malam ini gue nekat menguji sekali demi memastikan {premise_hook[:42] or kw_line} itu nyata.", "reaching cautiously forward pressing glowing switch under cool blue lamp", _CAMERA_SHOT_CYCLE[3]),
            (f"Berhasil! Tapi suasananya mendadak tegang karena suara mekanis mengunci pintu di belakang!", "widening amazed eyes glancing sharply backward toward quiet shadowed hall", _CAMERA_SHOT_CYCLE[4]),
            (f"Saat pintu layanan dibuka paksa, ternyata buku tarif mencatat harga bahaya amat kejam.", "lifting weathered rulebook carefully inspecting fine printed crimson clause", _CAMERA_SHOT_CYCLE[5]),
            (f"Setiap keberhasilan di {t_short} memotong satu kenangan penting secara permanen!", "recoiling half-step clutching notebook tightly against tense chest", _CAMERA_SHOT_CYCLE[6]),
            (f"Parahnya, {ally_name} mendadak hilang ingatan tepat saat lampu ruangan berkedip aneh.", "turning sharply stunned toward puzzled ally standing beneath flickering light", _CAMERA_SHOT_CYCLE[7]),
            (f"Supaya {ally_name} pulih, tujuanku sekarang membalikkan transaksi {t_short} sebelum batas waktunya.", "clenching jaw weighing glowing switch against fading keycard reflection", _CAMERA_SHOT_CYCLE[8]),
            (f"Namun pas cek log utama {t_short}, muncul transaksi lama bertanggal tiga tahun lalu!", "peeking anxiously downward illuminating dark glass screen in tight close-up", _CAMERA_SHOT_CYCLE[9]),
            (f"Siapa yang menekan tombol pertama pakai namaku tiga tahun silam? Part dua besok jam sepuluh!", "widening terrified pupils illuminated purely by crisp crimson record glow", _CAMERA_SHOT_CYCLE[10]),
        ]
    elif part_num == 2:
        ep_title = "Harga Naik & Pembalikan Fakta"
        recap_bit = re.sub(r"[^a-zA-Z0-9\s]", "", (last_cliff or f"gue temukan namaku di {t_short}"))[:38].strip().lower()
        obj = f"Memburu sumber catatan tiga tahun lalu di {t_short} sebelum harga berikutnya menghapus ingatan keluarga."
        mys = f"Mengapa {ally_name} ternyata sudah menandatangani pengecualian aturan {t_short} sejak awal?"
        anom = f"Pintu cadangan {t_short} hanya bisa dibuka oleh dua sidik jari: milik {lead_name} dan orang yang menghilang tahun lalu."
        beats = [
            (f"Kemarin {recap_bit}, sekarang harga {t_short} naik dua kali lipat lebih kejam!", "jerking alertly sideways reading urgent flashing warning on handheld screen", _CAMERA_SHOT_CYCLE[0]),
            (f"Belum sempat hapus jejak, pengelola datang mengancam dan mengunci seluruh jalur keluar!", "pressing back tensely against cold steel partition watching corridor lights dim", _CAMERA_SHOT_CYCLE[1]),
            (f"Celakanya aturan {kw_line} ternyata punya pengecualian rahasia di luar buku panduan.", "scanning torn laminated protocol sheet intensely under narrow pocket torch", _CAMERA_SHOT_CYCLE[2]),
            (f"Karena curiga, gue memutar rekaman cadangan dan melihat {ally_name} masuk sebelum terkunci.", "narrowing stunned gaze closely at grainy security playback frame", _CAMERA_SHOT_CYCLE[3]),
            (f"Kenapa dia bohong soal hari pertamanya di {t_short}? Supaya melindungiku atau menjebakku?", "confronting empty doorway gripping security tablet in tense knuckles", _CAMERA_SHOT_CYCLE[4]),
            (f"Demi membongkar fakta {kw_line}, gue memindai kunci kendali hingga brankas terbuka!", "sliding metallic latch open carefully revealing twin sealed dossier folders", _CAMERA_SHOT_CYCLE[5]),
            (f"Isinya bikin kaget: transaksi tiga tahun lalu dibuat untuk menyelamatkan nyawaku sendiri!", "lowering shoulders abruptly in pale shocked disbelief holding aged receipt", _CAMERA_SHOT_CYCLE[6]),
            (f"Pengorbanan {ally_name} ternyata agar tagihan bahaya {t_short} nggak jatuh ke tanganku.", "tracing inked signature gently while warm realization flashes across face", _CAMERA_SHOT_CYCLE[7]),
            (f"Namun sistem mendeteksi pelanggaran dan menghitung mundur penghapusan total yang mengerikan!", "whipping chin abruptly toward shrill crimson countdown timer overhead", _CAMERA_SHOT_CYCLE[8]),
            (f"Dengan sisa dua menit, cara satu-satunya adalah membongkar kunci inti sebelum lenyap.", "bracing boots steadily gripping glowing brass token before control panel", _CAMERA_SHOT_CYCLE[9]),
            (f"Jika suara interkom itu bukan {ally_name}, siapa bos asli di balik {t_short}? Part tiga besok jam sepuluh!", "widening shocked eyes reflecting intense cyan monitor beam before blackout", _CAMERA_SHOT_CYCLE[10]),
        ]
    else:
        ep_title = "Konfrontasi Terakhir & Harga Sebenarnya"
        obj = f"Menutup sistem {t_short} secara permanen sekaligus mengembalikan semua ingatan yang sempat disita."
        mys = f"Siapa suara di balik interkom {t_short} dan sanggupkah {lead_name} membayar kunci terakhirnya?"
        anom = ""
        beats = [
            (f"Kemarin suara asing mengancam menghapus segalanya, malam ini konfrontasi {t_short} memuncak!", "striding fiercely through swirling mist facing towering illuminated control gate", _CAMERA_SHOT_CYCLE[0]),
            (f"Ternyata sosok di balik layar adalah mantan penjaga {kw_line} yang terjebak bahaya sistem!", "squinting intently at silhouetted figure standing behind shimmering glass monitor", _CAMERA_SHOT_CYCLE[1]),
            (f"Ia menawari jalan bebas asal {ally_name} jadi tumbal pengganti nyawaku malam ini.", "clenching angry fists tightly rejecting sleek golden release key offered ahead", _CAMERA_SHOT_CYCLE[2]),
            (f"Karena ingat catatan Part satu, sistem berhenti jika dua saksi menekan tuas bersamaan!", "spinning swiftly sideways grabbing secondary emergency handle beside steel console", _CAMERA_SHOT_CYCLE[3]),
            (f"Melawan alarm darurat, {ally_name} nekat menerobos masuk menuju panel seberang.", "nodding fiercely across glowing table locking eyes with arriving loyal ally", _CAMERA_SHOT_CYCLE[4]),
            (f"Demi menyelamatkan semuanya, mampukah kami membayar harga sebenarnya menutup {t_short} selamanya?", "exchanging tense steady breath poised hands hovering over twin switches", _CAMERA_SHOT_CYCLE[5]),
            (f"Supaya kunci hancur total, kami menarik kedua tuas hingga aliran {kw_line} meledak terang!", "yanking both heavy levers downward squinting hard against crisp golden flare", _CAMERA_SHOT_CYCLE[6]),
            (f"Kaca penanda retak dan seluruh catatan transaksi tiga tahun lalu akhirnya lenyap bersih!", "shielding eyes calmly watching glowing crimson ledger numbers dissolve like ash", _CAMERA_SHOT_CYCLE[7]),
            (f"Saat fajar menyapa, {ally_name} selamat dan kembali mengingat namaku penuh haru.", "exhaling warm emotional relief hugging loyal friend gently under golden dawn light", _CAMERA_SHOT_CYCLE[8]),
            (f"Semua teka-teki {t_short} kini tuntas terjawab agar tak ada lagi korban berikutnya.", "walking calmly out glass lobby tossing extinguished key tag smoothly into bin", _CAMERA_SHOT_CYCLE[9]),
            (f"Kalau lu ditawari kekuatan seperti ini dengan risiko lupa orang terdekat, berani coba atau langsung buang? Besok jam sepuluh, pintu terbuka!", "turning smoothly toward sunlit horizon with knowing resolute half-smile", _CAMERA_SHOT_CYCLE[10]),
        ]
    return ep_title, obj, mys, anom, beats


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


class ScriptwriterAgent:
    """Karyawan AI: Head Screenwriter (VO Natural Ramah TTS + Sinematografi Terukur 60-30-10 + Dual-Scope + Series)"""

    def __init__(self, llm_client: LLMClient = None):
        self.role = "Head Screenwriter"
        self.llm = llm_client or LLMClient()

    def _resolve_mood_preset(self, env_key: str = "", niche: str = "", raw_mood: str = "") -> str:
        if raw_mood in MOOD_PRESETS:
            return raw_mood
        if env_key in _ENV_MEASURED_PROFILES:
            return _ENV_MEASURED_PROFILES[env_key][0]
        low_niche = niche.lower()
        if any(k in low_niche for k in ("komedi", "comedy", "kantor", "office", "sekolah", "slice")):
            return "siang_komedi"
        return "misteri_malam"

    def _hydrate_ai_payload(
        self,
        ai_res: dict,
        char_sheet: str,
        env_key: str,
        style_desc: str,
        mood_key: str,
    ) -> tuple:
        """Lengkapi payload AI (ringkas <1500 tok atau penuh Gemini) jadi 5-lapis sinematografi + blueprint + pacing."""
        raw_scenes = (ai_res.get("scenes") or [])[:15]
        # Normalisasi story_blueprint dari key 'story_blueprint' atau 'blueprint' ringkas
        raw_bp = ai_res.get("story_blueprint") if isinstance(ai_res.get("story_blueprint"), dict) else {}
        mini_bp = ai_res.get("blueprint") or ai_res.get("bp")
        mini_bp = mini_bp if isinstance(mini_bp, dict) else {}
        if not raw_bp and mini_bp:
            raw_bp = {
                "main_objective": mini_bp.get("objective") or mini_bp.get("obj") or "",
                "central_mystery": mini_bp.get("mystery") or mini_bp.get("mys") or "",
                "protagonist_profile": {
                    "want": mini_bp.get("want", ""),
                    "fear": mini_bp.get("fear", ""),
                    "stakes": mini_bp.get("stakes", ""),
                },
                "ending_secret": {
                    "secret": mini_bp.get("secret") or mini_bp.get("sec") or "",
                    "planted_clues": mini_bp.get("clues") or [],
                },
                "lingering_anomaly": mini_bp.get("anomaly") or mini_bp.get("anom") or "",
                "plot_progression": mini_bp.get("plot_progression") or [],
                "scene_causal_chain": mini_bp.get("causal_chain") or [],
            }

        is_already_full = all(
            isinstance(sc, dict) and sc.get("acting_beats") and sc.get("env_specs") and sc.get("lighting_specs") and sc.get("visual_prompt")
            for sc in raw_scenes
        )
        if is_already_full:
            formatted = self._format_ai_scenes(raw_scenes, char_sheet, style_desc, mood_key=mood_key)
            return formatted, raw_bp, ai_res

        base_lighting, base_tex = _CINEMATIC_ENVIRONMENTS.get(
            env_key,
            (
                "strong side key light splitting half of face in shadow, crisp rim light outlining shoulders",
                "textured clothing fabric, damp reflective ground floor, subtle atmospheric depth fog, shallow depth of field",
            ),
        )
        hydrated_scenes = []
        synth_pacing = []
        synth_segments = []
        total_n = len(raw_scenes)

        for idx, item in enumerate(raw_scenes, start=1):
            if not isinstance(item, dict):
                continue
            sid = int(item.get("scene_id") or item.get("id") or idx)
            vo_raw = str(item.get("vo_cues") or item.get("voiceover") or item.get("vo") or "").strip()
            pose_en = str(item.get("pose_en") or item.get("pose") or "holding tense three-quarter expressive stance responding to cue").strip()
            # Bersihkan karakter non-ASCII / kata Indonesia agar visual_prompt tetap 100% English
            pose_en = re.sub(r"[^\x20-\x7E]", " ", pose_en).strip()
            shot = str(item.get("shot") or item.get("camera_shot") or _CAMERA_SHOT_CYCLE[(idx - 1) % len(_CAMERA_SHOT_CYCLE)]).strip()
            if len(hydrated_scenes) >= 2:
                prev1_fam = _shot_family_key(hydrated_scenes[-1].get("camera_shot", ""))
                prev2_fam = _shot_family_key(hydrated_scenes[-2].get("camera_shot", ""))
                if _shot_family_key(shot) == prev1_fam == prev2_fam:
                    for alt_shot in _CAMERA_SHOT_CYCLE:
                        if _shot_family_key(alt_shot) != prev1_fam:
                            shot = alt_shot
                            break
            loc_en = re.sub(r"[^\x20-\x7E]", " ", str(item.get("loc_en") or item.get("loc") or "")).strip()
            scene_tex = f"{loc_en}, {base_tex}" if loc_en else base_tex

            director = _build_director_layers(
                vo_raw, pose_en, shot, base_lighting, scene_tex, char_sheet, idx, total_n, env_key=env_key
            )
            measured_en = director.pop("_measured_en", "")
            lens_angle_en = director.pop("_lens_angle_en", "")
            vp = _compose_4part_prompt(
                char_sheet,
                pose_en,
                shot,
                base_lighting,
                scene_tex,
                style_desc,
                measured_en=measured_en,
                lens_angle_en=lens_angle_en,
            )
            vo_clean = strip_speech_markers(vo_raw)
            sc_obj = {
                "scene_id": sid,
                "voiceover": vo_clean,
                "visual_prompt": vp,
            }
            sc_obj.update(director)
            emo_raw = str(item.get("emo") or item.get("emotion") or "").strip().lower()
            tempo_raw = str(item.get("tempo") or "").strip().lower()
            spk_raw = str(item.get("spk") or item.get("speaker") or "narator").strip() or "narator"
            emp_raw = item.get("emp") or item.get("emphasis")

            if emo_raw:
                emo_std = _normalize_std_emotion(emo_raw, fallback="netral")
                sc_obj["tone"] = VO_EMOTION_RECIPES.get(emo_std, {}).get("tone", sc_obj.get("tone", "narration"))
                if tempo_raw in ("fast", "moderate", "slow", "pause"):
                    synth_pacing.append({
                        "scene_id": sid,
                        "tempo": tempo_raw,
                        "emotion": emo_std,
                        "focus": " ".join(vo_clean.split()[:4]),
                    })
                synth_segments.append({
                    "scene_id": sid,
                    "speaker": spk_raw,
                    "text": vo_clean,
                    "emotion": emo_std,
                    "emphasis": emp_raw if isinstance(emp_raw, list) and emp_raw else None,
                })
            hydrated_scenes.append(sc_obj)

        patched_ai = dict(ai_res)
        if not patched_ai.get("pacing_map") and len(synth_pacing) == len(hydrated_scenes):
            patched_ai["pacing_map"] = synth_pacing
        if not patched_ai.get("vo_segments") and synth_segments:
            patched_ai["vo_segments"] = synth_segments
        return hydrated_scenes, raw_bp, patched_ai

    def _format_ai_scenes(self, raw_scenes: list, char_sheet: str, style_desc: str, mood_key: str = "misteri_malam") -> list:
        """Memformat output scenes dari LLM dan mengunci blok Character Sheet identik di semua adegan."""
        formatted = []
        sheet_clean = str(char_sheet or "").strip()
        sheet_low = sheet_clean.lower()
        for idx, item in enumerate(raw_scenes, start=1):
            sid = int(item.get("scene_id", idx))
            raw_vo = str(item.get("vo_cues") or item.get("voiceover") or "").strip()
            clean_vo = strip_speech_markers(raw_vo)
            vp = str(item.get("visual_prompt", "")).strip()
            # Kunci blok deskripsi tokoh persis di awal prompt agar wajah/rambut/outfit tidak berubah antar-adegan
            if sheet_clean and sheet_low not in vp.lower():
                vp = f"{sheet_clean}, {vp}" if vp else sheet_clean
            variant_note = str(item.get("outfit_variant") or "").strip()
            if variant_note and variant_note.lower() not in vp.lower():
                vp = f"{vp}, outfit variant: {variant_note}"
            if "3d stylized cinematic animation" not in vp.lower():
                vp = f"{vp}, {style_desc}, 3D stylized cinematic animation"
            if "9:16" not in vp.lower():
                vp = f"{vp}, vertical 9:16 portrait video"

            sc_obj = {
                "scene_id": sid,
                "voiceover": clean_vo,
                "vo_cues": raw_vo,
                "visual_prompt": vp,
            }
            if variant_note:
                sc_obj["outfit_variant"] = variant_note
            for opt_key in (
                "acting_beats",
                "camera_shot",
                "camera_angle",
                "camera_lens",
                "camera_motion",
                "env_specs",
                "lighting_specs",
                "shadow_specs",
                "lighting_props_env",
                "sfx_beats",
                "transition_cut",
            ):
                if item.get(opt_key):
                    sc_obj[opt_key] = item[opt_key]
            if item.get("tone"):
                sc_obj["tone"] = str(item["tone"]).strip().lower()
            if item.get("context_shift") is not None:
                sc_obj["context_shift"] = bool(item["context_shift"])
            formatted.append(sc_obj)
        return formatted

    def _format_vault_scenes(self, raw_scenes: list, char_sheet: str, env_key: str, style_desc: str) -> list:
        """Menyusun prompt 4-elemen sinematik terukur + 5 Lapisan Blueprint Sutradara untuk naskah Vault & Fallback."""
        lighting, texture_env = _CINEMATIC_ENVIRONMENTS.get(
            env_key,
            (
                "strong side key light splitting half of face in shadow, crisp rim light outlining shoulders",
                "textured clothing fabric, damp reflective ground floor, subtle atmospheric depth fog, shallow depth of field",
            ),
        )
        formatted = []
        total_scenes = len(raw_scenes)
        for idx, item in enumerate(raw_scenes, start=1):
            vo, pose_expr, shot = item
            director = _build_director_layers(
                vo, pose_expr, shot, lighting, texture_env, char_sheet, idx, total_scenes, env_key=env_key
            )
            measured_en = director.pop("_measured_en", "")
            lens_angle_en = director.pop("_lens_angle_en", "")
            vp = _compose_4part_prompt(
                char_sheet,
                pose_expr,
                shot,
                lighting,
                texture_env,
                style_desc,
                measured_en=measured_en,
                lens_angle_en=lens_angle_en,
            )
            sc_obj = {
                "scene_id": idx,
                "voiceover": strip_speech_markers(vo),
                "visual_prompt": vp,
            }
            sc_obj.update(director)
            formatted.append(sc_obj)
        return formatted

    def _select_fallback_archetype(self, title: str, niche: str, premise: str) -> tuple:
        """Pilih arketipe cerita & latar sinematik paling cocok agar naskah cadangan tidak memakai pola klise yang sama."""
        blob = f"{title} {niche} {premise}".lower()
        rules = (
            ("comedy_chaos", "comedy_chaos", ("komedi", "lucu", "absurd", "kocak", "bohong", "kopi", "kucing", "hewan", "kantor")),
            ("confined_survival", "rain_action", ("survival", "hutan", "badai", "gunung", "pesawat", "udara", "bendungan", "pintu air", "pemancar", "rel", "mobil")),
            ("social_irony", "cafe_drama", ("saldo", "uang", "pajak", "lelang", "koper", "harga", "rekening", "jujur", "moral", "satire")),
            ("night_shift_mystery", "midnight_bakery", ("stadion", "perpustakaan", "pustakawan", "kebun binatang", "penjahit", "warteg", "bakso", "bengkel", "bioskop", "loket")),
            ("temporal_identity", "twilight_mirror", ("lupa", "besok", "terbit", "pipa", "peta", "kebun", "halte")),
            ("object_anomaly", "dark_box", ("kulkas", "kipas", "resep", "kaset", "kamera", "benang", "topeng", "buku", "kursi")),
        )
        for arch, env_k, kws in rules:
            if any(k in blob for k in kws):
                return arch, env_k
        rotation = (
            ("night_shift_mystery", "midnight_bakery"),
            ("object_anomaly", "dark_box"),
            ("social_irony", "cafe_drama"),
            ("confined_survival", "rain_action"),
            ("temporal_identity", "twilight_mirror"),
            ("comedy_chaos", "comedy_chaos"),
        )
        return rotation[sum(ord(ch) for ch in title) % len(rotation)]

    def _build_diverse_fallback_beats(
        self,
        archetype: str,
        topic_core: str,
        lead_name: str,
        is_narrator: bool,
        premise: str,
    ) -> tuple:
        """Racik 12 adegan orisinal sesuai arketipe (zero 'gedung arsip/catatan kakek/pusaran ungu')."""
        who = "gue" if not is_narrator else lead_name
        pron = "gue" if not is_narrator else "ia"
        my = " gue" if not is_narrator else "nya"
        premise_short = re.sub(r"\s+", " ", str(premise or topic_core)).strip().rstrip(".!?")
        if premise_short.lower().startswith("cerita short movie"):
            premise_short = f"keanehan nyata seputar {topic_core} mendadak terjadi tepat di depan mata"
        if len(premise_short) > 95:
            premise_short = premise_short[:92].rsplit(" ", 1)[0]

        if archetype == "comedy_chaos":
            obj = f"Mengendalikan dampak konyol dari {topic_core} sebelum acara penting hari ini berantakan total."
            mys = f"Mengapa kejadian {topic_core} justru meledak makin absurd setiap kali {lead_name} mencoba memperbaikinya?"
            beats = [
                (f"Niat awal {who} cuma ingin hari ini berjalan tenang... malah kejadian {topic_core} bikin suasana meledak kacau!", "halting stiffly widening eyes at absurd chaotic mess right beside desk", _CAMERA_SHOT_CYCLE[0]),
                (f"Semua berawal dari situasi sederhana: {premise_short}, yang ternyata memicu reaksi berantai luar biasa kocak.", "tilting brow sheepishly checking spilled supplies while backing carefully sideways", _CAMERA_SHOT_CYCLE[1]),
                (f"Karena takut dimarahi atasan atau tetangga, misi {who} sekarang cuma satu: membereskan kekacauan sebelum jam makan siang!", "glancing urgently toward ticking wall clock clutching messy emergency notes tightly", _CAMERA_SHOT_CYCLE[2]),
                (f"Celakanya setiap kali {pron} berusaha menutupi jejak, efek {topic_core} malah bertambah dua kali lipat lebih heboh!", "flinching comically sideways dodging flying lightweight papers inside sunlit room", _CAMERA_SHOT_CYCLE[3]),
                (f"Beberapa orang di sekitar sampai melotot heran karena situasi makin nggak masuk akal dan sulit dijelaskan pakai logika!", "shrugging awkwardly in tight corner offering tense forced grin toward corridor", _CAMERA_SHOT_CYCLE[4]),
                (f"Sadar cara panik nggak bakal mempan, {who} berhenti sejenak lalu membaca pola aneh di balik sumber kejadian tadi.", "squinting thoughtfully with fingertips tapping chin studying odd clues nearby", _CAMERA_SHOT_CYCLE[5]),
                (f"Ternyata akar masalah bukan pada rusaknya barang di tangan{my}, melainkan aturan konyol terbalik yang baru disadari sekarang!", "blinking brightly in sudden amused epiphany straightening posture cleanly", _CAMERA_SHOT_CYCLE[6]),
                (f"Dengan modal nekat dan trik receh seadanya, {who} langsung membalik arah efek tersebut tepat di depan mata semua orang!", "stepping boldly forward flicking wrist swiftly in exaggerated theatrical motion", _CAMERA_SHOT_CYCLE[7]),
                (f"Detik itu juga seluruh kekacauan mendadak berhenti rapi seperti sulap... bikin ruangan sunyi senyap seketika!", "freezing playfully with raised eyebrow watching wild commotion settle cleanly", _CAMERA_SHOT_CYCLE[8]),
                (f"Orang-orang yang tadi panik malah bertepuk tangan kagum karena mengira seluruh drama barusan cuma pertunjukan terencana!", "glancing sideways smoothly adjusting crumpled collar pretending total cool confidence", _CAMERA_SHOT_CYCLE[9]),
                (f"Akhirnya situasi selamat sempurna meski jantung{my} masih berdebar kencang menertawakan kejadian paling gila minggu ini.", "exhaling big relieved laugh wiping warm forehead calmly near bright window", _CAMERA_SHOT_CYCLE[10]),
                (f"Terbukti cara paling absurd sering menyelamatkan hari dari bencana kocak {topic_core}. Kalau kalian kena begini, pilih kabur atau hadapi?", "grinning mischievously straight into crisp morning key light with raised chin", _CAMERA_SHOT_CYCLE[11]),
            ]
        elif archetype == "confined_survival":
            obj = f"Menjaga keselamatan dan mengungkap fakta di balik {topic_core} sebelum kondisi lokasi terpencil memburuk."
            mys = f"Mengapa sinyal anomali {topic_core} muncul tepat di wilayah terisolasi saat jalur keluar terputus?"
            beats = [
                (f"Di tengah sunyinya jalur terpencil tanpa sinyal telepon, {who} justru dihadapkan langsung oleh misteri {topic_core}!", "bracing shoulder solidly against wet cold rail peering urgently into dense night mist", _CAMERA_SHOT_CYCLE[0]),
                (f"Kondisinya jauh lebih genting daripada dugaan: {premise_short}, sementara cuaca buruk terus menutup jarak pandang sekitar.", "tilting alert chin against howling wind sweeping focused flashlight beam sideways", _CAMERA_SHOT_CYCLE[1]),
                (f"Supaya nggak ikut celaka bersama tempat ini, tujuan {who} jelas: memastikan sumber kejanggalan lalu memberi peringatan secepatnya!", "gripping rugged utility strap tightly scanning shadowed perimeter markers cleanly", _CAMERA_SHOT_CYCLE[2]),
                (f"Namun baru melangkah puluhan meter, suara benturan keras membuat jalur kembali tertutup oleh kabut tebal serta puing berat!", "flinching sharply backward shielding squinting eyes from flying cold spray", _CAMERA_SHOT_CYCLE[3]),
                (f"Lebih parahnya lagi, lampu penanda darurat berkedip merah menandakan batas aman tinggal kurang dari sepuluh menit!", "checking pulsing emergency gauge closely beside shivering gloved palm", _CAMERA_SHOT_CYCLE[4]),
                (f"Di antara getaran struktur sekitar, {who} menemukan tanda penomoran tua yang sengaja ditinggalkan saksi terdahulu.", "kneeling cautiously sweeping beam over weathered stamped metal tag near floor", _CAMERA_SHOT_CYCLE[5]),
                (f"Dari jejak arah goresan itulah {pron} langsung paham: kejadian ini bukan gangguan alam biasa, melainkan jebakan penyelundupan lama!", "narrowing eyes in fierce sudden realization clenching weathered flashlight tightly", _CAMERA_SHOT_CYCLE[6]),
                (f"Tepat saat {pron} hendak menarik tuas pengaman manual, bayangan pelaku berusaha memutus kabel penghubung dari sisi luar!", "lunging sideways grasping loose steel cable with determined strained jaw", _CAMERA_SHOT_CYCLE[7]),
                (f"Mengandalkan kecepatan dan pengetahuan medan, {who} segera membalik aliran katup darurat memicu suar sinyal merah ke langit!", "yanking heavy iron lever hard downward illuminating storm haze with bright flare", _CAMERA_SHOT_CYCLE[8]),
                (f"Cahaya suar itu langsung menembus kabut tebal memandu tim patroli wilayah datang menyergap jalur keluar utama!", "shielding tired eyes slightly watching red-blue patrol lights sweep distant ridge", _CAMERA_SHOT_CYCLE[9]),
                (f"Semua saksi serta bukti berharga berhasil diamankan utuh sehingga rahasia gelap lokasi terpencil itu akhirnya terbongkar terang!", "standing tall wrapping cold shoulders inside dry jacket breathing crisp dawn air", _CAMERA_SHOT_CYCLE[10]),
                (f"Ternyata keberanian menghadapi {topic_core} menyelamatkan banyak nyawa malam itu. Masih sanggup tetap tenang jika sendirian di sana?", "gazing steadily toward clearing sky above misty horizon with resolute expression", _CAMERA_SHOT_CYCLE[11]),
            ]
        elif archetype == "social_irony":
            obj = f"Menguji batas aturan unik {topic_core} tanpa mengorbankan integritas dan orang-orang terdekat."
            mys = f"Apa harga moral tersembunyi di balik keuntungan mudah yang ditawarkan sistem {topic_core}?"
            beats = [
                (f"Awalnya {who} mengira aturan {topic_core} cuma keberuntungan langka yang diam-diam mengubah nasib dalam semalam!", "raising eyebrows intrigued staring at sleek glowing receipt sitting across wooden table", _CAMERA_SHOT_CYCLE[0]),
                (f"Masalahnya dimulai saat kenyataan aneh muncul di depan mata: {premise_short}, bikin siapa pun pasti tergoda memakainya.", "leaning chin lazily on knuckles observing bustling street plaza through glass cafe", _CAMERA_SHOT_CYCLE[1]),
                (f"Demi membuktikan apakah ada celah aman tanpa risiko, {who} mencoba pengujian kecil pertamanya dengan hati-hati.", "tapping fingertips thoughtfully across tabletop calculating quiet silent strategy", _CAMERA_SHOT_CYCLE[2]),
                (f"Hasilnya langsung bekerja sempurna! Seluruh kebutuhan mendesak mendadak beres tanpa perlu memohon bantuan siapa pun.", "smiling briefly with subtle confident smirk tucking receipt cleanly into pocket", _CAMERA_SHOT_CYCLE[3]),
                (f"Namun keesokan sorenya, {who} justru melihat dampak aneh menimpa orang asing tepat di depan pintu keluar!", "halting suddenly mid-stride widening shocked eyes at pale trembling bystander nearby", _CAMERA_SHOT_CYCLE[4]),
                (f"Setiap keuntungan instan yang diambil tadi ternyata memindahkan beban kesialan diam-diam ke kehidupan warga lain yang jujur!", "clenching fist tightly beside wooden rail staring coldly down at fading golden coin", _CAMERA_SHOT_CYCLE[5]),
                (f"Lebih mengejutkannya lagi, daftar nama di catatan sistem menunjukkan giliran berikutnya mengarah ke keluarga terdekat sendiri!", "recoiling stunned half-step reading unmistakable familiar street address carefully", _CAMERA_SHOT_CYCLE[6]),
                (f"Kini pilihannya berat: terus menikmati hidup nyaman berlimpah harta atau membatalkan semuanya demi menyelamatkan orang tercinta?", "lowering gaze intensely weighing glowing token against dark shadow across floor", _CAMERA_SHOT_CYCLE[7]),
                (f"Tanpa menunda satu detik pun, {who} memilih jalan paling sulit dengan membalik transaksi terakhir untuk memutus kontrak sistem!", "extending determined palm briskly forward dropping golden badge smoothly inside return slot", _CAMERA_SHOT_CYCLE[8]),
                (f"Begitu tanda batal menyala putih bersih, seluruh keuntungan instan menghilang... namun wajah orang terdekat kembali tersenyum aman!", "exhaling heavy honest sigh watching warm bustling evening crowd walk calmly past", _CAMERA_SHOT_CYCLE[9]),
                (f"Akhirnya rahasia {topic_core} terpecahkan tuntas: tidak ada jalan pintas kehidupan tanpa bayaran hati nurani.", "walking calmly down glowing amber sidewalk clutching modest warm coffee cup", _CAMERA_SHOT_CYCLE[10]),
                (f"Kalau tawaran menggiurkan seperti {topic_core} muncul di meja kalian hari ini, berani menolaknya atau tetap tergoda mencoba?", "turning head softly toward warm sunset light with steady knowing expression", _CAMERA_SHOT_CYCLE[11]),
            ]
        elif archetype == "night_shift_mystery":
            obj = f"Menyelesaikan tugas shift malam dengan selamat sekaligus menyingkap kisah tersembunyi di balik {topic_core}."
            mys = f"Siapa sosok atau pihak yang sengaja meninggalkan petunjuk {topic_core} tepat di tempat kerja larut malam?"
            beats = [
                (f"Menjalani shift malam sendirian memang sepi, tapi baru pukul satu dini hari {who} langsung disambut kejanggalan {topic_core}!", "freezing beside warm counter lamp tilting alert ear toward quiet deserted lobby", _CAMERA_SHOT_CYCLE[0]),
                (f"Semua bermula dari rutinitas biasa malam ini: {premise_short}, padahal jam operasional bangunan seharusnya sudah tutup.", "glancing puzzled toward glowing wall clock beside neatly arranged workplace tools", _CAMERA_SHOT_CYCLE[1]),
                (f"Supaya pekerjaannya tetap aman dan tidak disalahkan pengelola besok pagi, {who} memutuskan memeriksa langsung titik sumber suara.", "picking up sturdy silver flashlight striding steadily past quiet darkened aisle", _CAMERA_SHOT_CYCLE[2]),
                (f"Di meja layanan paling ujung, terdapat jejak kecil rapi yang mustahil dibuat orang luar tanpa mengetahui kode pekerja.", "leaning closely squinting down at crisp handwritten slip beneath dim tungsten lamp", _CAMERA_SHOT_CYCLE[3]),
                (f"Saat menyentuh benda peninggalan di dekatnya, lampu ruangan berkedip pelan bersamaan munculnya suara ketukan berirama tiga kali!", "jerking startled eyes abruptly upward scanning flickering ceiling fixtures alertly", _CAMERA_SHOT_CYCLE[4]),
                (f"Berbekal petunjuk jam dan nomor loker di catatan tadi, {who} melacak bagian ruang kerja yang jarang dibuka selama puluhan tahun.", "crouching gracefully inspecting tarnished brass latch hidden neatly below wooden counter", _CAMERA_SHOT_CYCLE[5]),
                (f"Ketika kompartemen rahasia itu bergeser terbuka, ternyata tersimpan kenang-kenangan asli milik petugas teladan yang hilang dulu!", "widening amazed eyes lifting faded framed staff badge beside preserved notebook", _CAMERA_SHOT_CYCLE[6]),
                (f"Di halaman terakhir tertulis pesan jujur mengungkap kesalahpahaman besar yang dulu memaksanya pergi diam-diam menjaga tempat ini.", "tracing quiet weathered ink gently beneath warm amber reflection shaking head softly", _CAMERA_SHOT_CYCLE[7]),
                (f"Esok paginya, {who} menyerahkan bukti otentik tersebut kepada pengelola utama serta keluarga ahli waris yang sudah lama mencari.", "standing calmly beside sunny front desk presenting sealed keepsake folder respectfully", _CAMERA_SHOT_CYCLE[8]),
                (f"Nama petugas lama itu akhirnya dipulihkan penuh kehormatan, sedangkan keanehan larut malam di ruangan tersebut langsung berhenti tenang!", "glancing gratefully toward peaceful sunlit hallway hanging freshly polished brass plaque", _CAMERA_SHOT_CYCLE[9]),
                (f"Berkat keberanian mengikuti rasa peduli di tengah shift malam, misteri {topic_core} berakhir damai tanpa korban sama sekali.", "wiping neat counter wooden surface calmly beneath clear early morning sunbeams", _CAMERA_SHOT_CYCLE[10]),
                (f"Ternyata hal paling menyeramkan sering kali cuma kisah yang minta didengar. Masih berani ambil lembur malam di tempat kalian?", "smiling warmly over shoulder checking quiet bright doorway before heading home", _CAMERA_SHOT_CYCLE[11]),
            ]
        elif archetype == "temporal_identity":
            obj = f"Memutus keanehan berulang dari {topic_core} sebelum batas fajar menghapus seluruh jejak kebenarannya."
            mys = f"Mengapa hanya {lead_name} yang mengingat kejanggalan {topic_core} saat sekeliling tampak berjalan normal?"
            beats = [
                (f"Malam ini segalanya terasa aneh karena {who} sadar kejadian {topic_core} bukan sekadar kebetulan yang berlalu begitu saja!", "halting sharply beneath flickering orange streetlamp glancing down at trembling hands", _CAMERA_SHOT_CYCLE[0]),
                (f"Semuanya berawal saat hal mustahil mulai mengusik keseharian: {premise_short}, padahal orang lain sama sekali tidak menyadarinya.", "turning slowly round crowded crosswalk spotting identical indifferent faces passing quietly", _CAMERA_SHOT_CYCLE[1]),
                (f"Supaya hidup nggak terus terjebak di lingkaran tanda tanya ini, misi {who} malam ini mencari satu bukti nyata sebelum subuh!", "gripping worn canvas strap striding briskly down misty cobblestone side alley", _CAMERA_SHOT_CYCLE[2]),
                (f"Mengikuti arah petunjuk kecil yang tertinggal di sekitar lokasi awal, langkah{my} berhenti di depan sudut bangunan tua.", "narrowing focused gaze upward scanning faded painted street number above locked gate", _CAMERA_SHOT_CYCLE[3]),
                (f"Tiba-tiba suara sinyal dari masa lalu terdengar jelas menyebut nama{my} seolah meminta satu janji lama segera ditepati!", "whipping head sideways pressing fingers urgently near temple listening intently", _CAMERA_SHOT_CYCLE[4]),
                (f"Dari pantulan basah permukaan jalan, {who} terkejut melihat jejak waktu menunjuk sebuah tanggal penting milik keluarga sendiri!", "crouching smoothly beside shimmering puddle tracing faint silver reflection clearly", _CAMERA_SHOT_CYCLE[5]),
                (f"Sekarang segalanya masuk akal: keanehan itu muncul karena ada pesan terakhir orang tersayang yang belum pernah tersampaikan.", "clenching trembling lips quietly clutching warm small keepsake charm tightly inside palm", _CAMERA_SHOT_CYCLE[6]),
                (f"Berpacu melawan menit terakhir menjelang matahari terbit, {who} berlari mengantarkan jawaban itu tepat ke alamat tujuan!", "leaning sharply forward hurrying rapidly along emptying pre-dawn city avenue", _CAMERA_SHOT_CYCLE[7]),
                (f"Begitu pintu diketuk dan bukti diserahkan langsung ke pemiliknya, beban berat yang mengunci tempat itu langsung sirna seketika!", "exhaling breathless relieved smile watching surprised recipient read folded note", _CAMERA_SHOT_CYCLE[8]),
                (f"Saat langit timur berubah keemasan, seluruh kejanggalan lenyap dan dunia sekitar kembali mengingat hangatnya cerita tersebut.", "looking gracefully toward glowing golden dawn clouds rising peacefully above rooftops", _CAMERA_SHOT_CYCLE[9]),
                (f"Akhirnya teka-teki {topic_core} terjawab tuntas lewat ketulusan menyelesaikan urusan yang sempat tertunda lama.", "tucking neat keepsake pen calmly inside pocket stepping briskly into sunlit street", _CAMERA_SHOT_CYCLE[10]),
                (f"Andai semesta memberi satu pertanda aneh untuk menuntaskan janji lama, siapa orang pertama yang bakal kalian temui?", "smiling softly into crisp morning breeze along bright tranquil walkway", _CAMERA_SHOT_CYCLE[11]),
            ]
        else:  # object_anomaly (default fresh archetype)
            obj = f"Menyingkap rahasia di balik benda pemicu {topic_core} sebelum kekuatannya memicu akibat tak terkendali."
            mys = f"Siapa pembuat benda misterius {topic_core} dan pesan apa yang tersembunyi di balik cara kerjanya?"
            beats = [
                (f"Gara-gara keanehan pemicu {topic_core}, suasana sunyi di rumah mendadak berubah jadi teka-teki menegangkan!", "leaning cautiously sideways squinting at strange glowing object sitting over wooden table", _CAMERA_SHOT_CYCLE[0]),
                (f"Keanehan itu muncul sejak {who} memakainya: {premise_short}, jauh berbeda dari barang normal.", "tilting brow curiously turning weathered object gently under warm study lamp", _CAMERA_SHOT_CYCLE[1]),
                (f"Karena khawatir benda ini berbahaya, tujuan {who} malam ini menguji aturan tersembunyinya sampai tuntas!", "adjusting chair briskly opening blank notebook beside mysterious glowing item", _CAMERA_SHOT_CYCLE[2]),
                (f"Pada percobaan kedua, benda itu bereaksi mengejutkan—menampilkan petunjuk alamat spesifik di ujung kampung sebelah!", "recoiling half-step shocked spotting clear handwritten coordinate mark appearing freshly", _CAMERA_SHOT_CYCLE[3]),
                (f"Namun baru saja {who} bersiap berangkat mengecek alamat itu, suara peringatan pelan menuntut pilihan jujur.", "freezing alert gripping table corner listening carefully to soft rhythmic hum", _CAMERA_SHOT_CYCLE[4]),
                (f"Tanpa gentar menghadapi risiko itu, {who} menyusuri gang sunyi hingga menemukan bengkel tua pembuatnya.", "striding determinedly down quiet misty lane holding cloth-wrapped item tightly", _CAMERA_SHOT_CYCLE[5]),
                (f"Di balik etalase berdebu, pemilik lama akhirnya menjelaskan fungsi asli benda itu demi menolong orang putus asa!", "listening attentively beneath warm lantern glow nodding thoughtfully at silver craftsman", _CAMERA_SHOT_CYCLE[6]),
                (f"Ternyata keajaiban kecil tadi bukan kutukan jahat, melainkan alat bantu bagi siapa pun yang mau berbagi kebaikan.", "lowering shoulders in gentle surprised relief turning gleaming item respectfully in palms", _CAMERA_SHOT_CYCLE[7]),
                (f"Memahami cara kerja sebenarnya, {who} memakai peluang terakhir itu untuk membantu masalah berat tetangga sebelah!", "pressing subtle wooden switch calmly watching warm golden ripple drift smoothly outward", _CAMERA_SHOT_CYCLE[8]),
                (f"Ajaibnya esok pagi masalah tetangga selesai sempurna sementara benda unik itu kembali tenang seperti biasa.", "smiling amazed over wooden fence watching cheerful relieved neighbor wave gratefully", _CAMERA_SHOT_CYCLE[9]),
                (f"Kini terbukti rahasia di balik {topic_core} menyimpan nilai kebaikan yang tak ternilai oleh uang mana pun.", "setting quiet keepsake safely atop sunlit shelf inside warm cozy living room", _CAMERA_SHOT_CYCLE[10]),
                (f"Kalau kalian menemukan benda seperti ini di rumah, bakal dipakai buat kepentingan sendiri atau menolong orang lain?", "glancing warmly into bright daylight with subtle confident half-smile", _CAMERA_SHOT_CYCLE[11]),
            ]
        return obj, mys, beats

    def _finalize_script_package(
        self,
        payload: dict,
        blueprint: dict,
        mood_key: str,
        archetype: str = "",
        char_bible: str = "",
        lead_char: str = "",
        voice_preset: str = "male_energetic",
        ai_res: dict = None,
        is_fallback: bool = False,
        locked_cast: dict = None,
        char_profile: dict = None,
        exp_ctx: dict = None,
    ) -> dict:
        exp_c = dict(exp_ctx) if isinstance(exp_ctx, dict) else {"duration_variant": str(payload.get("duration_variant") or "A").upper()}
        is_ser = bool(payload.get("is_series"))
        s_fmt = str(payload.get("series_format") or "per_part")
        p_num = int(payload.get("part_number", 1) or 1)
        p_tot = int(payload.get("total_parts", 5) or 5)

        _ensure_retention_vo_guards(
            payload,
            exp_ctx=exp_c,
            is_series=is_ser,
            series_format=s_fmt,
            part_num=p_num,
            total_parts=p_tot,
        )

        synced = apply_planned_sync_timeline(payload, voice_override=voice_preset)
        ai_d = ai_res if isinstance(ai_res, dict) else {}
        resolved_prof = dict(char_profile) if isinstance(char_profile, dict) and char_profile else find_roster_character(lead_char or synced.get("character_sheet", ""))
        vfp = extract_visual_fingerprint(synced.get("character_sheet") or lead_char, resolved_prof or None)
        if resolved_prof:
            synced["character_profile"] = resolved_prof
        synced["visual_fingerprint"] = vfp

        pacing_map, highlight_map = _build_pacing_and_highlights(
            synced["scenes"],
            blueprint=blueprint,
            mood_key=mood_key,
            archetype=archetype,
            ai_pacing=ai_d.get("pacing_map"),
            ai_hl=ai_d.get("highlight_map"),
        )
        voice_cast, vo_segments = _extract_voice_cast_and_segments(
            synced["scenes"],
            char_bible=char_bible,
            lead_char=lead_char,
            voice_preset=voice_preset,
            ai_cast=ai_d.get("voice_cast"),
            ai_segments=ai_d.get("vo_segments"),
            is_fallback=is_fallback,
            locked_cast=locked_cast,
            pacing_map=pacing_map,
            highlight_map=highlight_map,
        )
        synced["pacing_map"] = pacing_map
        synced["highlight_map"] = highlight_map
        synced["voice_cast"] = voice_cast
        synced["vo_segments"] = vo_segments
        synced["recent_fingerprints"] = synced.get("recent_fingerprints") or []
        synced["recent_visual_fingerprints"] = synced.get("recent_visual_fingerprints") or []
        # Resinkronisasi timeline & estimasi pacing_map setelah vo_segments lengkap agar 100% presisi
        synced = apply_planned_sync_timeline(synced, voice_override=voice_preset)
        n_sync_sc = len(synced.get("scenes") or [])
        for pm_idx, pm_item in enumerate(synced.get("pacing_map") or []):
            if pm_idx < n_sync_sc and isinstance(pm_item, dict):
                sc_sync = synced["scenes"][pm_idx]
                ip_val = float(sc_sync.get("inter_pause_after", 0.0) or 0.0) if pm_idx < n_sync_sc - 1 else 0.0
                pm_item["est_sec"] = round(float(sc_sync.get("duration_seconds", 0.0) or 0.0) + ip_val, 1)

        eng_pkt, exp_meta = _build_engagement_and_metadata(synced, blueprint=blueprint, exp_ctx=exp_c, ai_res=ai_d)
        synced["engagement_packet"] = eng_pkt
        synced["experiment_metadata"] = exp_meta
        synced["duration_variant"] = exp_meta["varian_durasi"]
        return synced

    def write_standalone_script(
        self,
        idea: dict,
        sent_titles: list = None,
        allow_ai: bool = True,
        recent_fingerprints: list = None,
        recent_visual_fingerprints: list = None,
        duration_variant: str = "",
        experiment_ctx: dict = None,
    ) -> dict:
        """Membuat 1 naskah standalone lengkap (Varian A 75-90s atau Varian B 50-65s; Dual-Scope POV/Narator)."""
        exp_c = dict(experiment_ctx) if isinstance(experiment_ctx, dict) else {}
        dur_var = str(duration_variant or exp_c.get("duration_variant") or "A").upper()
        if dur_var not in ("A", "B"):
            dur_var = "A"
        exp_c["duration_variant"] = dur_var
        dur_cfg = DURATION_VARIANTS[dur_var]
        motif_hint = str(exp_c.get("motif_berulang") or RECURRING_MOTIFS[0])

        idea_id = idea["id"]
        title = idea["title"]
        niche = idea["niche"]
        premise = idea["premise"]
        story_format = idea.get("format", STANDALONE_FORMAT_POV)
        style_desc = idea.get("visual_style", "3D Pixar-style animated short film, dramatic lighting")
        visual_concept = idea.get("visual_concept", "")
        avoid_ctx = ", ".join((sent_titles or [])[-15:])
        blocked_motifs = describe_recent_concept_blocks(sent_titles, recent_window=12)
        taken_series_names = set()
        if recent_fingerprints is None or recent_visual_fingerprints is None:
            try:
                hm_ref = HistoryManager()
                if allow_ai:
                    hm_loaded = hm_ref.load()
                    if recent_fingerprints is None:
                        recent_fingerprints = hm_loaded.get("fingerprints", [])
                    if recent_visual_fingerprints is None:
                        recent_visual_fingerprints = hm_loaded.get("visual_fingerprints", [])
                taken_series_names = hm_ref.get_taken_series_first_names()
            except Exception:
                recent_fingerprints = recent_fingerprints or []
                recent_visual_fingerprints = recent_visual_fingerprints or []
        recent_fingerprints = recent_fingerprints or []
        recent_visual_fingerprints = recent_visual_fingerprints or []

        rot_char = pick_rotated_protagonist(
            niche=niche,
            story_format=story_format,
            recent_visual_fps=recent_visual_fingerprints,
            exclude_names=taken_series_names,
        )
        default_v_fallback = rot_char.get("voice_preset") or ("male_narrator" if story_format == STANDALONE_FORMAT_NARRATOR else "male_energetic")
        voice_preset = idea.get("default_voice", default_v_fallback)
        is_narrator = story_format == STANDALONE_FORMAT_NARRATOR
        archetype_pick, fb_env_pick = self._select_fallback_archetype(title, niche, premise)

        if allow_ai:
            is_compact = self.llm.uses_compact_json()
            pov_rule = (
                "Sudut pandang NARATOR ORANG KETIGA (nama tokoh + 'ia'/'dia', DILARANG pakai 'gue'/'lu'/'aku')."
                if is_narrator
                else "Sudut pandang POV ORANG PERTAMA ('gue', 'lu'), santai namun tajam."
            )
            recent_char_names = ", ".join(
                str((it.get("visual_fingerprint") or {}).get("name") or "").title()
                for it in recent_visual_fingerprints[-4:]
                if isinstance(it, dict)
            )
            if is_compact:
                prompt = (
                    f"Buat 1 naskah short movie {dur_cfg['label']} (tepat {dur_cfg['scene_count']} adegan, total WAJIB {dur_cfg['target_words']} kata VO bersih).\n"
                    f"Judul & Premis: {title} ({niche}) — {premise}\n"
                    f"Tokoh: {rot_char['name']} (DILARANG Nadia/Raka/Bimo/{recent_char_names or '-'}).\n"
                    + (f"BLOKIR tema lama: {blocked_motifs}\n" if blocked_motifs else "")
                    + f"Aturan:\n"
                    f"1. {pov_rule} 100% Bahasa Indonesia alami (nol singkatan/typo/kata asing/klise gedung arsip/pusaran ungu).\n"
                    f"2. Retensi & Re-Hook (§10C/10E): hook mustahil di adegan 1 (NO kata 'subscribe' di adegan 1-2), re-hook baru di sekitar adegan 2, 4, 6, 8, tanam 1 pertanyaan singkat di adegan tengah, sisipkan motif visual '{motif_hint}' sekilas.\n"
                    "3. Ending 3 lapis: payoff tuntas + pertanyaan komen biner spesifik (bukan 'gimana menurut kalian') + janji besok jam sepuluh malam (loop ke awal).\n"
                    "4. Konotasi & Ekspresi VO: kata kerja spesifik + detail indra, variasi kalimat panjang-pendek, ~60% netral / ~40% emosi (`penasaran`,`waspada`,`tegang`,`kaget`,`takut`,`sedih`,`haru`,`lega`,`marah`,`sinis`,`ceria`,`netral`).\n"
                    "5. `pose` (4-7 kata) & `loc` (3-5 kata) WAJIB BAHASA INGGRIS murni khusus adegan itu.\n"
                    "Kembalikan JSON super-padat (<1000 output tokens):\n"
                    "{\"mood_preset\":\"misteri_malam\",\"title\":\"...\",\"bp\":{\"want\":\"<=6 kata\",\"fear\":\"<=6 kata\",\"stakes\":\"<=6 kata\",\"obj\":\"<=8 kata\",\"mys\":\"<=8 kata\",\"sec\":\"<=8 kata\",\"clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"]},"
                    "\"scenes\":[{\"id\":1,\"vo\":\"13-17 kata\",\"pose\":\"4-7 English words\",\"loc\":\"3-5 English words\",\"emo\":\"penasaran\"}]}"
                )
            else:
                char_directive = (
                    f"ATURAN ROTASI & IDENTITAS TOKOH WAJIB (§5 & §6):\n"
                    f"- Gunakan tokoh baru berbeda minimal 4 dari 7 sumbu dibanding video sebelumnya! "
                    f"Rekomendasi roster terotasi siap pakai: `{rot_char['character_sheet']}` "
                    f"(Ringkasan ID: {rot_char['character_sheet_id']}; Kepribadian: {rot_char['personality']}; Suara: {rot_char['voice_profile']['desc']}).\n"
                    f"- DILARANG KERAS memakai nama Nadia, Raka, Bimo, atau tokoh terbaru ({recent_char_names or 'tidak ada'}) serta nama serial aktif ({', '.join(sorted(taken_series_names)) or 'kosong'}).\n"
                    "- KUNCI satu blok `character_sheet` berbahasa Inggris persis format `[Nama], [umur], [rambut], [outfit+warna], [aksesoris], [ciri fisik]` dan tempelkan IDENTIK tanpa parafrase di setiap `visual_prompt` adegan.\n"
                )
                prompt = (
                    f"Buat 1 NASKAH SHORT MOVIE {dur_cfg['label']} (tepat {dur_cfg['scene_count']} adegan, total {dur_cfg['target_words']} kata) untuk YouTube Shorts / TikTok.\n"
                    f"Tema: {title} ({niche}) — {premise}\n"
                    f"{char_directive}"
                    f"Arketipe & Latar Spesifik: {archetype_pick} (pastikan konflik, bukti, rintangan, dan twist 100% lahir langsung dari mekanik '{premise}', JANGAN dibelokkan ke formula cerita lama!).\n"
                    + (f"Arah kreativitas segar: {idea.get('creative_angle')}\n" if idea.get("creative_angle") else "")
                    + (f"Konteks tren/topik terkini (jadikan nyawa cerita fiksi sinematik): {idea.get('trend_inspiration')}\n" if idea.get('trend_inspiration') else "")
                    + (f"BLOKIR KONSEP SERUMPUN TERBARU (DILARANG mengulang gimmick/tema ini dalam bentuk apa pun): {blocked_motifs}\n" if blocked_motifs else "")
                    + (f"Hindari meniru judul/cerita lama ini: {avoid_ctx}\n" if avoid_ctx else "")
                    + "ANTI-FORMULA CERITA PASARAN: DILARANG menggunakan klise 'gedung arsip tua', 'brankas kakek', 'pusaran ungu di lapangan', 'rekan kerja pengkhianat membakar berkas', 'papan skor stadion/klasemen', atau 'angka melayang di atas kepala'. Jika judul menyebut salah satu elemen itu, tulis adegan dengan mekanik, lokasi, dan resolusi yang benar-benar baru — jangan menyalin urutan cerita lama!\n"
                    + (f"Topik custom user: {idea.get('custom_topic')}\n" if idea.get("is_custom") else "")
                    + "SEBELUM MENULIS VO, BUAT DULU DI 'story_blueprint':\n"
                    + "- 'protagonist_profile': 'want' (apa yang dia mau), 'fear' (apa yang dia takutkan), 'stakes' (apa yang dia pertaruhkan).\n"
                    + "- 'ending_secret': 'secret' (rahasia akhir), 'planted_clues' (minimal 2 petunjuk yang ditanam sebelumnya di adegan awal/tengah).\n"
                    + "- 'scene_causal_chain': rantai sebab-akibat tiap adegan (Adegan 1 -> 2 -> ...).\n"
                    + "- 'main_objective', 'central_mystery', & 4 langkah 'plot_progression' (Setup -> Clue/Hambatan -> Aksi Menuju Objektif -> Klimaks & Jawaban).\n"
                    + "ATURAN CERITA (WAJIB DIPATUHI):\n"
                    + "- Kata kunci judul dan premis WAJIB muncul dan ditepati di dalam VO cerita.\n"
                    + "- Peta Tempo ('pacing_map') & Highlight ('highlight_map') + Peta Suara ('voice_cast' & 'vo_segments' maks 3 suara, dialog <= 40% durasi) WAJIB diisi lengkap.\n"
                    + "- Setiap informasi WAJIB jelas dari mana tokoh mengetahuinya (sumber info terlihat/terdengar, jangan tahu tiba-tiba).\n"
                    + "- Tokoh bernama harus punya fungsi nyata; kalau tidak berfungsi, hapus.\n"
                    + "- Hubungan penting dikenalkan paling lambat Adegan 4 — DILARANG memunculkan fakta/relasi kunci dadakan di akhir!\n"
                    + "- Hook (Adegan 1) pendek, memancing tanya, TANPA membocorkan rahasia akhir, TANPA CTA subscribe di 10 detik pertama.\n"
                    + f"- ARSITEKTUR RETENSI (§10C/10E): Re-hook info/pertanyaan baru di ±5/±12/±20s lalu tiap ±15s (nol zona mati >10s); tanam 1 pertanyaan komentar di tengah cerita (±25-35s); sisipkan motif visual '{motif_hint}' di pembuka/penutup; ending loopable ke awal + payoff tuntas + pertanyaan biner spesifik + janji 'Besok jam sepuluh malam...'.\n"
                    + "- VO tidak mengulang detail yang sudah cukup ditunjukkan visual.\n"
                    + "- Emosi ditunjukkan lewat pilihan atau tindakan spesifik (bukan sekadar menyebut kata emosi).\n"
                    + "- Akhiri dengan bukti nyata, gambar bermakna, atau pertanyaan CTA yang lahir dari cerita.\n"
                    + "ATURAN PRODUKSI & VOICEOVER:\n"
                    + (
                        "1. Sudut Pandang NARATOR ORANG KETIGA ('nyeritain seseorang'): sebut nama tokoh + kata ganti 'ia'/'dia'/'mereka' (DILARANG pakai 'gue'/'lu'/'aku').\n"
                        if is_narrator
                        else "1. Sudut Pandang POV ORANG PERTAMA ('gue', 'lu'): santai-cepat ala cerita pendek lisan.\n"
                    )
                    + "2. KEDALAMAN VO, KONOTASI & INTONASI (§3-§7): Tulis kalimat lisan berjiwa dengan KATA KERJA SPESIFIK, minimal 1 detail indra/adegan (suara, suhu, bau, tekstur), ritme panjang-pendek bervariasi (JANGAN 3 kalimat berturut-turut sama panjang!), label emosi hanya di dialog (bukan narasi), dan sisipkan `[jeda 0.45s]`/`...` sebelum kejutan. Gunakan 12 EMOSI BAKU (`penasaran`, `waspada`, `tegang`, `kaget`, `takut`, `sedih`, `haru`, `lega`, `marah`, `sinis`, `ceria`, `netral`): target ~60% `netral`, ~40% beremosi tajam; Hook intensity >= 0.7, Klimaks intensity tertinggi + `pause_before_ms` 650, Penutup `pause_before_ms` 420. Pecah ke 2 segmen jika emosi berubah dalam satu adegan.\n"
                    + "3. DILARANG singkatan chat ('yang' bukan 'yg', 'nggak'/'tidak' bukan 'gak'/'tdk', 'banget' bukan 'bgt'). Wajib tanda baca jelas (., ,, —, ?, !). Total 180-220 kata.\n"
                    "4. Pilih shot, ekspresi, dan SFX SESUAI KEJADIAN — TIDAK wajib bervariasi atau memakai semua jenis.\n"
                    "5. Two-shot HANYA boleh dipakai jika ada DUA subjek dalam adegan itu.\n"
                    "6. SINKRONISASI GERAK <-> VO PER KETUKAN & DELAY: Setiap `[CUE ...]` wajib berisi aksi spesifik dan kalimat utuh (minimal 2 cue per adegan memakai Kamus: SHOCK, SMIRK, SUSPICIOUS, PANIC, FOCUS, REALIZATION). Jika ada rangkaian gerakan berurutan dalam satu adegan (misal: bangun -> merapikan jaket -> melambaikan tangan -> berlari), sisipkan penanda jeda eksplisit `[jeda 0.35s]` / `[jeda 0.45s]` atau elipsis `...` di VO tiap pergantian gerakan!\n"
                    "7. Lengkapi 'acting_beats' 1-to-1 MENGIKUTI JUMLAH GERAKAN DI VO (bukan dipukul rata 2 beat; boleh 2, 3, atau 4 gerak!), wajib mencantumkan rentang detik bicara + durasi HOLD/DELAY visual yang sama persis dengan jeda VO (contoh: 'Gerak 1 (0.0s–1.8s): Merapikan jaket [+HOLD/DELAY VO 0.35s]'). Lengkapi juga 'camera_shot', 'camera_angle', 'camera_lens', 'camera_motion', 'env_specs', 'lighting_specs', 'shadow_specs', 'lighting_props_env', 'sfx_beats', 'transition_cut', 'mood_preset', dan lock 'character_sheet'.\n"
                    "8. Prompt tiap adegan ('visual_prompt', 100% BAHASA INGGRIS, NO hex #RRGGBB) disusun HANYA dari lokasi, waktu, cuaca, tokoh, dan properti adegan itu — JANGAN bawa detail cerita atau adegan lain! Sertakan character sheet + pose 15-25 deg 3/4 + shot/lens/angle + roughness (0.85/0.75/0.35) + key/rim light % + 2:1/4:1 shadows + depth fog + '3D stylized cinematic animation, vertical 9:16 portrait video'.\n"
                    "Kembalikan HANYA JSON valid (strict ASCII):\n"
                    "{\"mood_preset\":\"misteri_malam\",\"title\":\"...\",\"premise\":\"...\",\"hook_3s\":\"...\",\"visual_concept\":\"...\",\"character_sheet\":\"...\","
                    "\"story_blueprint\":{\"protagonist_profile\":{\"want\":\"...\",\"fear\":\"...\",\"stakes\":\"...\"},\"ending_secret\":{\"secret\":\"...\",\"planted_clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"]},\"scene_causal_chain\":[\"Adegan 1: ...\",\"Adegan 2: ...\"],\"main_objective\":\"...\",\"central_mystery\":\"...\",\"plot_progression\":[\"1. Setup & Objektif: ...\",\"2. Clue & Hambatan: ...\",\"3. Aksi Menuju Objektif: ...\",\"4. Klimaks & Jawaban: ...\"]},"
                    "\"pacing_map\":[{\"scene_id\":1,\"tempo\":\"fast\",\"est_sec\":7.5,\"emotion\":\"penasaran\",\"focus\":\"anomali pembuka\"}],"
                    "\"highlight_map\":{\"emotion_curve\":\"Penasaran -> curiga -> tegang -> kejut -> lega\",\"story_highlight\":\"Adegan 9 — ...\",\"scene_highlights\":[\"Adegan 1 — ...\",\"Adegan 9 — ...\"],\"spotlights\":[\"Adegan 2 — ... (payoff: Adegan 9)\"]},"
                    "\"voice_cast\":{\"narator\":{\"gender\":\"male\",\"age\":\"young\",\"tone\":\"ekspresif\"}},"
                    "\"vo_segments\":[{\"scene_id\":1,\"scene\":1,\"speaker\":\"narator\",\"text\":\"...\",\"emotion\":\"penasaran\",\"intensity\":0.8,\"intonation\":\"naik di akhir\",\"emphasis\":[\"kata_aneh\"],\"pause_before_ms\":0,\"pause_after_ms\":600,\"rate\":\"+5%\",\"pitch\":\"+3Hz\"}],"
                    "\"scenes\":[{\"scene_id\":1,\"tone\":\"hook\",\"context_shift\":false,"
                    "\"voiceover\":\"Kalimat [CUE 1: EXPR: SUSPICIOUS, lirik ke pintu] lanjutan [CUE 2: EXPR: SHOCK, tersentak].\","
                    "\"acting_beats\":[\"Beat 1 (0.0s-2.5s): Bahu 3/4 20 derajat...\",\"Beat 2 (2.5s-5.5s): Hold 0.3s...\"],"
                    "\"camera_shot\":\"...\",\"camera_angle\":\"...\",\"camera_lens\":\"...\",\"camera_motion\":\"...\",\"env_specs\":\"...\",\"lighting_specs\":\"...\",\"shadow_specs\":\"...\",\"lighting_props_env\":\"...\","
                    "\"sfx_beats\":[\"[rel:0.15] ...\",\"[rel:0.60] ...\"],\"transition_cut\":\"Hard Cut\",\"visual_prompt\":\"...\"}]}"
                )

            def _validate_fresh_script(data: dict) -> list:
                return _validate_ai_script_payload(
                    data,
                    source_title=title,
                    source_premise=premise,
                    recent_fingerprints=recent_fingerprints,
                    recent_titles=sent_titles,
                    is_series=False,
                    enforce_structural_fields=True,
                    recent_visual_fps=recent_visual_fingerprints,
                    min_words=dur_cfg["min_words"],
                    min_scenes=dur_cfg["min_scenes"],
                    max_words=240 if dur_var == "A" else 175,
                )

            ai_res = self.llm.call_json(
                prompt,
                system_role=(
                    "You are an expert Indonesian YouTube Shorts screenwriter and technical 3D lighting director. "
                    "Write completely original, fresh causal plot progressions strictly tailored to the prompt's unique world and premise, "
                    "zero plot holes, natural Indonesian voiceover strictly without typos or foreign leaks, "
                    "measurable 60-30-10 cinematography, and 100% English render prompts. Output valid JSON only."
                ),
                task="scriptwriter",
                validate_fn=_validate_fresh_script,
            )
            if ai_res and isinstance(ai_res.get("scenes"), list) and len(ai_res["scenes"]) >= dur_cfg["min_scenes"]:
                mood_key = self._resolve_mood_preset(fb_env_pick, niche, str(ai_res.get("mood_preset", "")).strip())
                char_sheet = str(ai_res.get("character_sheet") or rot_char["character_sheet"]).strip()
                if len(char_sheet.split(",")) < 3:
                    char_sheet = rot_char["character_sheet"]
                scenes, ai_bp, ai_res = self._hydrate_ai_payload(ai_res, char_sheet, fb_env_pick, style_desc, mood_key=mood_key)
                final_title = str(ai_res.get("title") or title).strip()
                # Turunkan Premis dari VO final (Temuan 5), bukan sekadar salin input LLM
                derived_premise = derive_premise_from_vo(scenes, title=final_title, fallback=premise)
                blueprint = _build_story_blueprint(
                    scenes,
                    final_title,
                    derived_premise,
                    main_objective=ai_bp.get("main_objective", ""),
                    central_mystery=ai_bp.get("central_mystery", ""),
                    plot_progression=ai_bp.get("plot_progression"),
                    protagonist_profile=ai_bp.get("protagonist_profile"),
                    ending_secret=ai_bp.get("ending_secret"),
                    scene_causal_chain=ai_bp.get("scene_causal_chain"),
                    is_series=False,
                )
                print(f"   ✅ Naskah Standalone AI selesai: '{final_title}' ({len(scenes)} adegan, {story_format}, mood={mood_key})", flush=True)
                return self._finalize_script_package(
                    {
                        "idea_id": idea_id,
                        "story_format": story_format,
                        "mood_preset": mood_key,
                        "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                        "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                        "title": final_title,
                        "niche": niche,
                        "premise": derived_premise,
                        "hook_3s": str(ai_res.get("hook_3s") or scenes[0]["voiceover"]).strip(),
                        "visual_concept": str(ai_res.get("visual_concept") or visual_concept).strip(),
                        "story_blueprint": blueprint,
                        "voice_preset": voice_preset,
                        "character_sheet": char_sheet,
                        "scenes": scenes,
                        "is_series": False,
                        "source": "AI",
                        "duration_variant": dur_var,
                        "recent_fingerprints": recent_fingerprints,
                        "recent_visual_fingerprints": recent_visual_fingerprints,
                    },
                    blueprint=blueprint,
                    mood_key=mood_key,
                    archetype=archetype_pick,
                    lead_char=char_sheet,
                    voice_preset=voice_preset,
                    ai_res=ai_res,
                    is_fallback=False,
                    char_profile=find_roster_character(char_sheet) or (rot_char if rot_char["name"].lower() in char_sheet.lower() else None),
                    exp_ctx=exp_c,
                )

        vault_entry = CURATED_STORY_VAULT.get(idea_id)
        if vault_entry:
            env_key = vault_entry.get("env_key", "school_aura")
            mood_key = self._resolve_mood_preset(env_key, niche)
            char_sheet = vault_entry["character_sheet"]
            vault_raw_scenes = _trim_beats_for_variant_b(vault_entry["scenes"], target_n=10) if dur_var == "B" else vault_entry["scenes"]
            scenes = self._format_vault_scenes(
                vault_raw_scenes,
                char_sheet,
                env_key,
                style_desc,
            )
            blueprint = _build_story_blueprint(
                scenes,
                title,
                premise,
                main_objective=vault_entry.get("objective", ""),
                central_mystery=vault_entry.get("mystery", ""),
                plot_progression=vault_entry.get("plot_progression"),
                is_series=False,
            )
            print(f"   ℹ️ Memakai naskah terkurasi ({dur_cfg['label']}, {story_format}): '{title}' ({len(scenes)} adegan)", flush=True)
            return self._finalize_script_package(
                {
                    "idea_id": idea_id,
                    "story_format": story_format,
                    "mood_preset": mood_key,
                    "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                    "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                    "title": title,
                    "niche": niche,
                    "premise": premise,
                    "hook_3s": vault_entry["hook_3s"],
                    "visual_concept": vault_entry["visual_concept"],
                    "story_blueprint": blueprint,
                    "voice_preset": voice_preset,
                    "character_sheet": char_sheet,
                    "scenes": scenes,
                    "is_series": False,
                    "source": "Vault",
                    "duration_variant": dur_var,
                    "recent_fingerprints": recent_fingerprints,
                    "recent_visual_fingerprints": recent_visual_fingerprints,
                },
                blueprint=blueprint,
                mood_key=mood_key,
                archetype=archetype_pick,
                lead_char=char_sheet,
                voice_preset=voice_preset,
                is_fallback=False,
                exp_ctx=exp_c,
            )

        # Fallback dinamis multi-arketipe 12 adegan menggunakan tokoh terotasi dari Roster (§3)
        topic_clean = re.sub(r"\s+", " ", str(idea.get("custom_topic") or title)).strip()
        topic_core = re.sub(
            r"^(?:misteri|kasus|rahasia|fenomena|kutukan|kisah|peristiwa)\s+",
            "",
            topic_clean,
            flags=re.IGNORECASE,
        ).strip() or topic_clean
        raw_lead = str(idea.get("protagonist") or "").split(",")[0].strip()
        lead_safe = re.sub(r"[^a-zA-Z ]", "", raw_lead).strip()
        if lead_safe and lead_safe.lower() not in {"nadia", "raka", "bimo"}:
            lead_name = lead_safe
            fb_prof = find_roster_character(lead_name) or dict(rot_char, name=lead_name)
            char_sheet = idea.get("protagonist") if len(str(idea.get("protagonist", "")).split(",")) >= 3 else rot_char["character_sheet"]
        else:
            lead_name = rot_char["name"]
            fb_prof = rot_char
            char_sheet = rot_char["character_sheet"]
        env_key = fb_env_pick
        custom_obj, custom_mys, beats = self._build_diverse_fallback_beats(
            archetype_pick,
            topic_core,
            lead_name,
            is_narrator,
            premise,
        )
        if dur_var == "B":
            beats = _trim_beats_for_variant_b(beats, target_n=10)
        scenes = self._format_vault_scenes(beats, char_sheet, env_key, style_desc)
        mood_key = self._resolve_mood_preset(env_key, niche)
        fb_premise = derive_premise_from_vo(scenes, title=title, fallback=premise)
        blueprint = _build_story_blueprint(
            scenes,
            title,
            fb_premise,
            main_objective=custom_obj,
            central_mystery=custom_mys,
            is_series=False,
        )
        return self._finalize_script_package(
            {
                "idea_id": idea_id,
                "story_format": story_format,
                "mood_preset": mood_key,
                "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                "title": title,
                "niche": niche,
                "premise": fb_premise,
                "hook_3s": scenes[0]["voiceover"],
                "visual_concept": visual_concept or f"Konsep short movie 9:16 tentang {topic_clean} bersama {lead_name} ({fb_prof.get('character_sheet_id', char_sheet)}).",
                "story_blueprint": blueprint,
                "voice_preset": voice_preset,
                "character_sheet": char_sheet,
                "scenes": scenes,
                "is_series": False,
                "source": "Fallback",
                "duration_variant": dur_var,
                "recent_fingerprints": recent_fingerprints,
                "recent_visual_fingerprints": recent_visual_fingerprints,
            },
            blueprint=blueprint,
            mood_key=mood_key,
            archetype=archetype_pick,
            lead_char=char_sheet,
            voice_preset=voice_preset,
            is_fallback=True,
            char_profile=fb_prof,
            exp_ctx=exp_c,
        )

    def write_series_script(
        self,
        series_state: dict,
        series_format: str = "per_part",
        allow_ai: bool = True,
        recent_fingerprints: list = None,
        sent_titles: list = None,
        recent_visual_fingerprints: list = None,
        experiment_ctx: dict = None,
    ) -> dict:
        """Membuat 1 Naskah SERIAL (per_part / full_arc / mini_arc_3) lengkap dengan Open Loop, Cliffhanger, Tempo & VO 2 Arah."""
        exp_c = dict(experiment_ctx) if isinstance(experiment_ctx, dict) else {}
        series_id = series_state.get("series_id", "aura_nol_kronik")
        title = series_state.get("title", "Serial AI Studio")
        niche = series_state.get("niche", "Serial Fantasi Misteri")
        part_num = int(series_state.get("current_part", 1))
        is_mini_arc = series_format == "mini_arc_3"
        total_parts = 3 if is_mini_arc else int(series_state.get("total_planned_parts", 5))
        char_bible = series_state.get("character_bible", "")
        style_desc = series_state.get("visual_style", "3D Pixar-meets-anime cinematic lighting")
        summary = series_state.get("story_summary", "")
        last_cliff = series_state.get("last_cliffhanger", "")
        open_loops = series_state.get("open_loops", [])
        premise_hook = str(series_state.get("premise_hook") or "").strip()

        if recent_fingerprints is None or recent_visual_fingerprints is None:
            try:
                hm_data = HistoryManager().load()
                if recent_fingerprints is None and allow_ai:
                    recent_fingerprints = hm_data.get("fingerprints", [])
                if recent_visual_fingerprints is None and allow_ai:
                    recent_visual_fingerprints = hm_data.get("visual_fingerprints", [])
                if sent_titles is None:
                    sent_titles = hm_data.get("sent_titles", [])
            except Exception:
                recent_fingerprints = recent_fingerprints or []
                recent_visual_fingerprints = recent_visual_fingerprints or []
        recent_fingerprints = recent_fingerprints or []
        recent_visual_fingerprints = recent_visual_fingerprints or []

        locked_cast = {}
        try:
            locked_cast = HistoryManager().get_series_voice_cast(series_id)
        except Exception:
            locked_cast = {}

        is_full_arc = series_format == "full_arc"
        is_climax_part = is_full_arc or (part_num >= total_parts)

        _next_part_word = {2: "dua", 3: "tiga", 4: "empat", 5: "lima", 6: "enam", 7: "tujuh", 8: "delapan"}.get(part_num + 1, str(part_num + 1))

        ser_min_words = MINI_ARC_DURATION["min_words"] if is_mini_arc else 170
        ser_max_words = 195 if is_mini_arc else 260
        ser_min_scenes = MINI_ARC_DURATION["min_scenes"] if is_mini_arc else 10

        if allow_ai:
            is_compact = self.llm.uses_compact_json()
            if is_full_arc:
                arc_instruction = (
                    f"Buat naskah SERIAL PANJANG UTUH berdurasi 1:30 - 1:50 (tepat 12-13 adegan, masing-masing 14-18 kata) untuk '{title}' dengan tujuan & klimaks akhir tuntas!"
                )
            elif is_mini_arc:
                if part_num == 1:
                    arc_instruction = (
                        f"Buat MINI-ARC PART 1/3 durasi 55-75 detik (tepat 11 adegan, total WAJIB 140-170 kata VO bersih). "
                        "WAJIB ramah penonton baru (hook mustahil + aturan main + taruhan personal, NO kata 'subscribe' di awal), "
                        "payoff mini di tengah, lalu akhiri CLIFFHANGER PERTANYAAN SPESIFIK (bukan potong tengah adegan/bukan 'bersambung') + 'Part dua besok jam sepuluh'."
                    )
                elif part_num == 2:
                    arc_instruction = (
                        f"Buat MINI-ARC PART 2/3 durasi 55-75 detik (tepat 11 adegan, total WAJIB 140-170 kata VO bersih).\n"
                        f"Ringkasan Part 1: {summary}\nCliffhanger Part 1: {last_cliff}\n"
                        "Adegan 1 WAJIB recap maks 1 kalimat menyatu dengan hook ('Kemarin gue ..., sekarang ...'; DILARANG pakai 'di episode sebelumnya' / 'Melanjutkan detik tadi'), "
                        "eskalasi harga naik + pihak lain ikut campur + aturan punya pengecualian, dan akhiri titik terendah/pembalikan fakta + CLIFFHANGER PERTANYAAN SPESIFIK + 'Part tiga besok jam sepuluh'."
                    )
                else:
                    arc_instruction = (
                        f"Buat MINI-ARC PART 3/3 (TAMAT) durasi 55-75 detik (tepat 11 adegan, total WAJIB 140-170 kata VO bersih).\n"
                        f"Ringkasan Part 1-2: {summary}\nCliffhanger Part 2: {last_cliff}\nOpen loops yang WAJIB dijawab tuntas: {open_loops}\n"
                        "Adegan 1 recap maks 1 kalimat menyatu hook ('Kemarin ..., malam ini ...'), konfrontasi klimaks + jawab tuntas SEMUA pertanyaan Part 1-2, "
                        "tutup ending 3 lapis: payoff -> pertanyaan komentar spesifik -> janji besok jam sepuluh malam."
                    )
            else:
                continuity = (
                    f"Ini PART {part_num}/{total_parts}.\nRingkasan Part lalu:\n{summary}\n"
                    f"Cliffhanger terakhir: {last_cliff}\nOpen Loops & Kejanggalan sebelumnya: {open_loops}\n"
                    "Adegan 1 WAJIB langsung menyambung detik terakhir Part lalu tanpa basa-basi dan tetapkan OBJEKTIF spesifik episode ini!"
                    if part_num > 1 and summary
                    else f"Ini PART 1/{total_parts}. Bangun dunia unik, tetapkan OBJEKTIF awal tokoh dengan jelas, lempar bahaya mendadak, dan tanam kejanggalan membekas di akhir!"
                )
                ending_rule = (
                    "PART KLIMAKS TERAKHIR: Fokus menuntaskan seluruh misteri, objektif utama, dan semua kejanggalan dari Part 1 sampai sekarang secara memuaskan — TIDAK perlu melempar kejanggalan menggantung baru."
                    if is_climax_part
                    else (
                        "WAJIB KEJANGGALAN PEMBEKAS KESAN DI SEGMEN TERAKHIR VIDEO: Setiap Part non-klimaks WAJIB menutup adegan terakhir dengan 1 KEJANGGALAN SPESIFIK YANG MEMBEKAS DAN PERTANYAAN MEMANCING RASA PENASARAN, lalu ditutup ajakan 'Lanjut Part "
                        + _next_part_word + "?'."
                    )
                )
                arc_instruction = (
                    f"Buat NASKAH SERIAL PART {part_num}/{total_parts} berdurasi 1:20-1:50 (tepat 12 adegan, total WAJIB 185-215 kata VO bersih).\n"
                    f"{continuity}\n"
                    f"{ending_rule}"
                )

            if is_compact:
                prompt = (
                    f"{arc_instruction}\n"
                    f"Judul Serial: {title} ({niche}) | Tokoh: {char_bible[:140]}\n"
                    "Aturan:\n"
                    "1. POV 'gue', 100% Bahasa Indonesia alami (nol singkatan/typo/kata asing). Kata kunci judul Serial wajib muncul di VO & tiap info jelas sumbernya.\n"
                    "2. Variasi kalimat panjang-pendek & 12 emosi baku (`penasaran`,`waspada`,`tegang`,`kaget`,`takut`,`sedih`,`haru`,`lega`,`marah`,`sinis`,`ceria`,`netral`), `[jeda 0.45s]` sebelum kejutan.\n"
                    + ("3. Adegan terakhir menuntaskan konflik dengan bukti nyata." if is_climax_part else f"3. Adegan terakhir WAJIB kejanggalan pembekas + pertanyaan + ditutup 'Lanjut Part {_next_part_word}?'.\n")
                    + "4. `pose` (4-7 kata) & `loc` (3-5 kata) WAJIB BAHASA INGGRIS murni.\n"
                    "Kembalikan JSON super-padat (<1000 output tokens):\n"
                    "{\"mood_preset\":\"misteri_malam\",\"episode_title\":\"...\",\"bp\":{\"want\":\"<=6 kata\",\"fear\":\"<=6 kata\",\"stakes\":\"<=6 kata\",\"obj\":\"<=8 kata\",\"mys\":\"<=8 kata\",\"sec\":\"<=8 kata\",\"clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"],\"anomaly\":\"<=10 kata\"},"
                    "\"scenes\":[{\"id\":1,\"vo\":\"15-17 kata\",\"pose\":\"4-7 English words\",\"loc\":\"3-5 English words\",\"emo\":\"penasaran\"}]}"
                )
            else:
                prompt = (
                    f"{arc_instruction}\n"
                    f"Judul Serial: {title} ({niche})\n"
                    f"Story Bible Karakter Tetap (KUNCI PERSIS di setiap prompt adegan; varian outfit boleh hanya jika adegan menuntut & rambut+aksesoris tetap): {char_bible}\n\n"
                    "SEBELUM MENULIS VO, BUAT DULU DI 'story_blueprint':\n"
                    "- 'protagonist_profile': 'want' (apa yang dia mau), 'fear' (apa yang dia takutkan), 'stakes' (apa yang dia pertaruhkan).\n"
                    "- 'ending_secret': 'secret' (rahasia akhir), 'planted_clues' (minimal 2 petunjuk yang ditanam sebelumnya).\n"
                    + ("" if is_climax_part else "- 'lingering_anomaly': 1 kejanggalan membekas yang menghantui penonton menuju Part berikutnya.\n")
                    + "- 'scene_causal_chain': rantai sebab-akibat tiap adegan (Adegan 1 -> 2 -> ...).\n"
                    "- 'main_objective', 'central_mystery', & 4 langkah 'plot_progression'.\n"
                    "ATURAN CERITA & PRODUKSI:\n"
                    "- Setiap informasi wajib jelas dari mana tokoh mengetahuinya; tokoh bernama harus punya fungsi; hubungan penting dikenalkan paling lambat Adegan 4.\n"
                    "- Hook pendek memancing tanya tanpa membocorkan rahasia akhir; VO tidak mengulang detail visual; emosi ditunjukkan lewat pilihan/tindakan spesifik.\n"
                    "1. Bahasa Indonesia lisan natural POV ('gue', 'lu'), nol singkatan chat ('yang', 'nggak'/'tidak', 'banget'), nol kata asing/glitch, tanda baca jelas (., ,, —, ?, !). Terapkan aturan KONOTASI & EKSPRESI VO (§3-§7): kata kerja spesifik + minimal 1 detail indra/adegan, ritme panjang-pendek bervariasi, ~60% `netral` / ~40% beremosi dari 12 emosi baku (`penasaran`, `waspada`, `tegang`, `kaget`, `takut`, `sedih`, `haru`, `lega`, `marah`, `sinis`, `ceria`, `netral`), Hook intensity >=0.7, Klimaks intensity tertinggi + `pause_before_ms` 650, dan lengkapi `vo_segments` lengkap (`emotion`, `intensity`, `intonation`, `emphasis`, `pause_before_ms`, `pause_after_ms`, `rate`, `pitch`).\n"
                    "2. Pilih shot, ekspresi, dan SFX SESUAI KEJADIAN (tidak wajib bervariasi); two-shot HANYA jika ada dua subjek; setiap `[CUE ...]` berisi aksi spesifik dan kalimat utuh (min 2 cue per adegan memakai Kamus: SHOCK, SMIRK, SUSPICIOUS, PANIC, FOCUS, REALIZATION). Untuk adegan berisi rangkaian gerakan berurutan, sisipkan `[jeda 0.35s]` / elipsis di antara gerak VO dan buat `acting_beats` 1-to-1 per gerakan beserta `+ HOLD/DELAY` menyamai jeda VO.\n"
                    "3. Prompt tiap adegan ('visual_prompt', 100% BAHASA INGGRIS, NO hex #RRGGBB) disusun HANYA dari lokasi, waktu, cuaca, tokoh, dan properti adegan itu (jangan bawa detail cerita/adegan lain), lengkap dengan 5 Lapisan TERUKUR: 'acting_beats', 'camera_shot', 'camera_angle', 'camera_lens', 'camera_motion', 'env_specs', 'lighting_specs', 'shadow_specs', 'lighting_props_env', 'sfx_beats', 'transition_cut', + '3D stylized cinematic animation, vertical 9:16 portrait video'.\n"
                    + ("4. Adegan TERAKHIR menutup konflik utama dengan bukti nyata & resolusi klimaks yang memuaskan.\n" if is_climax_part else f"4. Adegan TERAKHIR (VO & visual) WAJIB mengungkap kejanggalan pembekas disertai pertanyaan memancing penasaran kelanjutannya lalu ditutup 'Lanjut Part {_next_part_word}?', dengan ultra close-up on widening eyes, dark shadowed face illuminated only by intense glowing reflection in the iris, sudden flash before cut to black.\n")
                    + "Kembalikan HANYA JSON object valid:\n"
                    "{\"mood_preset\":\"misteri_malam\",\"episode_title\":\"...\",\"premise\":\"...\",\"hook_3s\":\"...\",\"visual_concept\":\"...\","
                    "\"story_blueprint\":{\"protagonist_profile\":{\"want\":\"...\",\"fear\":\"...\",\"stakes\":\"...\"},\"ending_secret\":{\"secret\":\"...\",\"planted_clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"]}," + ("" if is_climax_part else "\"lingering_anomaly\":\"...\",") + "\"scene_causal_chain\":[\"Adegan 1: ...\",\"Adegan 2: ...\"],\"main_objective\":\"...\",\"central_mystery\":\"...\",\"plot_progression\":[\"1. Setup & Objektif: ...\",\"2. Clue & Hambatan: ...\",\"3. Aksi Menuju Objektif: ...\",\"4. " + ("Klimaks & Resolusi Tuntas" if is_climax_part else "Klimaks, Kejanggalan & Cliffhanger") + ": ...\"]},"
                    "\"psychology_note\":\"...\",\"part_summary\":\"...\",\"open_loop\":\"...\",\"cliffhanger\":\"...\","
                    "\"pacing_map\":[{\"scene_id\":1,\"tempo\":\"fast\",\"est_sec\":7.5,\"emotion\":\"penasaran\",\"focus\":\"hook pembuka\"}],"
                    "\"highlight_map\":{\"emotion_curve\":\"Penasaran -> netral -> tegang -> kaget -> penasaran\",\"story_highlight\":\"Adegan 10 — ...\",\"scene_highlights\":[\"Adegan 1 — ...\",\"Adegan 10 — ...\"],\"spotlights\":[\"Adegan 2 — ... (payoff: Adegan 10)\"]},"
                    "\"voice_cast\":{\"narator\":{\"gender\":\"male\",\"age\":\"young\",\"tone\":\"ekspresif\"}},"
                    "\"vo_segments\":[{\"scene_id\":1,\"scene\":1,\"speaker\":\"narator\",\"text\":\"...\",\"emotion\":\"penasaran\",\"intensity\":0.8,\"intonation\":\"naik di akhir\",\"emphasis\":[\"kata_kunci\"],\"pause_before_ms\":0,\"pause_after_ms\":600,\"rate\":\"+5%\",\"pitch\":\"+3Hz\"}],"
                    "\"scenes\":[{\"scene_id\":1,\"tone\":\"hook\",\"context_shift\":false,"
                    "\"voiceover\":\"... [CUE 1: EXPR: SHOCK, ...] ... [CUE 2: EXPR: PANIC, ...].\","
                    "\"acting_beats\":[\"Beat 1 (0.0s-2.5s): Bahu 3/4 20 derajat...\",\"Beat 2 (2.5s-5.5s): Hold 0.3s...\"],"
                    "\"camera_shot\":\"...\",\"camera_angle\":\"...\",\"camera_lens\":\"...\",\"camera_motion\":\"...\",\"env_specs\":\"...\",\"lighting_specs\":\"...\",\"shadow_specs\":\"...\",\"lighting_props_env\":\"...\","
                    "\"sfx_beats\":[\"[rel:0.15] ...\",\"[rel:0.65] ...\"],\"transition_cut\":\"Hard Cut\",\"visual_prompt\":\"...\"}]}"
                )
            def _validate_series_ai(data: dict) -> list:
                return _validate_ai_script_payload(
                    data,
                    source_title=title,
                    source_premise=premise_hook or title,
                    recent_fingerprints=recent_fingerprints,
                    recent_titles=sent_titles,
                    is_series=True,
                    part_number=part_num,
                    series_id=series_id,
                    enforce_structural_fields=True,
                    recent_visual_fps=recent_visual_fingerprints,
                    min_words=ser_min_words,
                    min_scenes=ser_min_scenes,
                    max_words=ser_max_words,
                    series_format=series_format,
                )

            ai_res = self.llm.call_json(
                prompt,
                system_role=(
                    "You are a viral Indonesian animated series screenwriter and technical 3D lighting director. "
                    "Write natural Indonesian VO with crystal-clear episode objective and causal transitions, without gibberish or abbreviations, "
                    "enforce measurable 60-30-10 color, brightness %, 2:1/4:1 shadows, roughness, dynamic pacing, multi-speaker casts, and 100% English render prompts. Output valid JSON only."
                ),
                task="scriptwriter",
                validate_fn=_validate_series_ai,
            )
            if ai_res and isinstance(ai_res.get("scenes"), list) and len(ai_res["scenes"]) >= ser_min_scenes:
                mood_key = self._resolve_mood_preset("school_aura", niche, str(ai_res.get("mood_preset", "")).strip())
                ep_title = str(ai_res.get("episode_title") or ("Awal Kejanggalan" if is_mini_arc and part_num == 1 else f"Part {part_num}")).strip()
                if ep_title.lower().startswith(title.lower() + ":"):
                    ep_title = ep_title[len(title) + 1 :].strip() or "Awal Kejanggalan"
                if is_mini_arc and part_num == 1:
                    ep_title = re.sub(r"\bpart\s*1\b", "", ep_title, flags=re.IGNORECASE).strip(" :-") or "Awal Kejanggalan"
                raw_lead_ai = char_bible.split(";")[0].strip() or "protagonist"
                lead_char = re.sub(r"^(?:hero|protagonist)\s*:\s*", "", raw_lead_ai, flags=re.IGNORECASE).strip()
                scenes, ai_bp, ai_res = self._hydrate_ai_payload(ai_res, lead_char, "school_aura", style_desc, mood_key=mood_key)
                if (not is_climax_part) and (not is_mini_arc) and scenes and not re.search(r"\blanjut\s+(?:ke\s+)?part\b", scenes[-1].get("voiceover", "").lower()):
                    scenes[-1]["voiceover"] = scenes[-1]["voiceover"].rstrip() + f" Lanjut Part {_next_part_word}?"
                if is_full_arc:
                    full_title = f"{title} — {ep_title}"
                elif is_mini_arc and part_num == 1:
                    full_title = f"{title}: {ep_title}"
                elif is_mini_arc:
                    full_title = f"[MINI-ARC Part {part_num}/3] {title}: {ep_title}"
                else:
                    full_title = f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"
                final_premise = derive_premise_from_vo(scenes, title=title, fallback=str(ai_res.get("premise") or ep_title))
                ai_anomaly = "" if is_climax_part else str(ai_bp.get("lingering_anomaly") or ai_res.get("lingering_anomaly") or ai_res.get("open_loop") or "").strip()
                blueprint = _build_story_blueprint(
                    scenes,
                    full_title,
                    final_premise,
                    main_objective=ai_bp.get("main_objective", ""),
                    central_mystery=ai_bp.get("central_mystery", "") or str(ai_res.get("open_loop") or "").strip(),
                    plot_progression=ai_bp.get("plot_progression"),
                    protagonist_profile=ai_bp.get("protagonist_profile"),
                    ending_secret=ai_bp.get("ending_secret"),
                    scene_causal_chain=ai_bp.get("scene_causal_chain"),
                    lingering_anomaly=ai_anomaly,
                    is_series=(not is_climax_part),
                )
                print(f"   ✅ Naskah Series AI selesai: '{full_title}' ({len(scenes)} adegan, mood={mood_key})", flush=True)
                s_voice = series_state.get("default_voice", "male_energetic")
                return self._finalize_script_package(
                    {
                        "idea_id": f"{series_id}_part_{part_num}",
                        "series_id": series_id,
                        "mood_preset": mood_key,
                        "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                        "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                        "title": full_title,
                        "episode_title": ep_title,
                        "part_number": part_num,
                        "total_parts": total_parts,
                        "series_format": series_format,
                        "niche": niche,
                        "premise": final_premise,
                        "hook_3s": str(ai_res.get("hook_3s") or scenes[0]["voiceover"]).strip(),
                        "visual_concept": str(ai_res.get("visual_concept") or f"Konsisten karakter ({char_bible}); palet serial sinematik 9:16.").strip(),
                        "character_bible": char_bible,
                        "story_blueprint": blueprint,
                        "lingering_anomaly": ai_anomaly,
                        "psychology_note": str(ai_res.get("psychology_note") or "Memakai Zeigarnik Open Loop & cliffhanger ekstrem di detik akhir.").strip(),
                        "part_summary": str(ai_res.get("part_summary") or final_premise).strip(),
                        "open_loop": str(ai_res.get("open_loop") or "").strip(),
                        "cliffhanger": str(ai_res.get("cliffhanger") or scenes[-1]["voiceover"]).strip(),
                        "voice_preset": s_voice,
                        "character_sheet": lead_char,
                        "scenes": scenes,
                        "is_series": True,
                        "source": "AI",
                        "recent_fingerprints": recent_fingerprints,
                        "recent_visual_fingerprints": recent_visual_fingerprints,
                    },
                    blueprint=blueprint,
                    mood_key=mood_key,
                    char_bible=char_bible,
                    lead_char=lead_char,
                    voice_preset=s_voice,
                    ai_res=ai_res,
                    is_fallback=False,
                    locked_cast=locked_cast,
                    exp_ctx=exp_c,
                )

        raw_lead_seg = char_bible.split(";")[0].strip() if char_bible else "protagonist"
        lead_char = re.sub(r"^(?:hero|protagonist)\s*:\s*", "", raw_lead_seg, flags=re.IGNORECASE).strip()
        arc_data = SERIES_VAULT.get(series_id, {}).get(part_num)
        if arc_data and not is_full_arc and not is_mini_arc:
            env_key = arc_data.get("env_key", "school_aura")
            mood_key = self._resolve_mood_preset(env_key, niche)
            ep_title = arc_data["episode_title"]
            scenes = self._format_vault_scenes(
                arc_data["scenes"],
                lead_char,
                env_key,
                style_desc,
            )
            full_title = f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"
            v_anomaly = "" if is_climax_part else str(arc_data.get("lingering_anomaly") or "").strip()
            blueprint = _build_story_blueprint(
                scenes,
                full_title,
                arc_data["premise"],
                main_objective=arc_data.get("objective", "") or arc_data["premise"],
                central_mystery=arc_data.get("mystery", "") or arc_data["open_loop"],
                lingering_anomaly=v_anomaly,
                is_series=(not is_climax_part),
            )
            s_voice = series_state.get("default_voice", "male_energetic")
            return self._finalize_script_package(
                {
                    "idea_id": f"{series_id}_part_{part_num}",
                    "series_id": series_id,
                    "mood_preset": mood_key,
                    "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                    "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                    "title": full_title,
                    "episode_title": ep_title,
                    "part_number": part_num,
                    "total_parts": total_parts,
                    "series_format": "per_part",
                    "niche": niche,
                    "premise": arc_data["premise"],
                    "hook_3s": scenes[0]["voiceover"],
                    "visual_concept": f"Konsistensi visual Serial '{title}' ({char_bible}); ketegangan naik tiap part dengan simbol aura/petunjuk misteri.",
                    "character_bible": char_bible,
                    "story_blueprint": blueprint,
                    "lingering_anomaly": v_anomaly,
                    "psychology_note": f"Open Loop: {arc_data['open_loop']} | Dipotong tepat di cliffhanger ekstrem." if not is_climax_part else "Klimaks penutup yang melunasi seluruh misteri & ketegangan serial.",
                    "part_summary": arc_data["part_summary"],
                    "open_loop": arc_data["open_loop"],
                    "cliffhanger": arc_data["cliffhanger"],
                    "voice_preset": s_voice,
                    "character_sheet": lead_char,
                    "scenes": scenes,
                    "is_series": True,
                    "source": "Vault",
                    "recent_fingerprints": recent_fingerprints,
                    "recent_visual_fingerprints": recent_visual_fingerprints,
                },
                blueprint=blueprint,
                mood_key=mood_key,
                char_bible=char_bible,
                lead_char=lead_char,
                voice_preset=s_voice,
                is_fallback=False,
                locked_cast=locked_cast,
            )

        # Fallback serial darurat (terpisah jelas antara Part 1 setup vs Part >1 lanjutan + wajib memuat premis judul)
        part_focus_titles = {
            1: "Awal Kejanggalan & Rahasia Dunia Baru",
            2: "Jejak Terhapus di Balik Lokasi Terlarang",
            3: "Jebakan Ruang Gelap & Pilihan Berbahaya",
            4: "Pengkhianatan di Balik Wajah Terdekat",
            5: "Kode Terkutuk & Retakan Kunci Utama",
            6: "Rahasia Kelahiran Eksperimen Terlarang",
            7: "Klimaks Terakhir & Pembebasan Tuntas",
        }
        ep_title = f"{title} (Edisi Lengkap)" if is_full_arc else ("Klimaks Terakhir & Pembebasan Tuntas" if is_climax_part else part_focus_titles.get(part_num, f"Babak {part_num}: Misi Penentu Nasib"))
        t_base = title.split(":", 1)[0].strip()
        kws_fb = extract_content_keywords(f"{title} {premise_hook}", max_keywords=4)
        kw_phrase = " dan ".join(kws_fb[:2]) if kws_fb else t_base.lower()

        if is_mini_arc:
            ep_title, fb_obj, fb_mys, fb_anomaly, beats = _build_mini_arc_fallback_beats(
                title=title,
                part_num=part_num,
                char_bible=char_bible,
                series_state=series_state,
                last_cliff=last_cliff,
            )
            full_title = (
                f"{title}: {ep_title}"
                if part_num == 1
                else f"[MINI-ARC Part {part_num}/3] {title}: {ep_title}"
            )
        else:
            if part_num == 1 or is_full_arc:
                fb_obj, fb_mys, fb_anomaly, beats = _build_series_part1_setup_beats(
                    title=title,
                    char_bible=char_bible,
                    niche=niche,
                    series_state=series_state,
                    next_part_word=_next_part_word,
                )
                if is_full_arc:
                    fb_anomaly = ""
                    beats[-1] = (
                        f"Semua bukti di balik {t_base} akhirnya terbongkar tuntas sehingga seluruh korban selamat di fajar pagi! Menurut kalian pengorbanan ini sepadan?",
                        "gazing peacefully over sunlit city horizon with firm relieved smile",
                        _CAMERA_SHOT_CYCLE[11],
                    )
            else:
                cliff_hook = (last_cliff or f"anomali mendadak muncul di {t_base}")[:55].rstrip(".!?")
                fb_obj = f"Menelusuri petunjuk nyata di balik {t_base} sebelum ancaman baru mengunci jalur keluar."
                fb_mys = f"Apa hubungan langsung tokoh utama dengan misteri {kw_phrase} di balik {t_base}?"
                if is_climax_part:
                    closing_beat = (f"Semua bukti di balik {t_base} akhirnya terbongkar tuntas sehingga seluruh korban selamat di fajar pagi! Menurut kalian pengorbanan ini sepadan?", "gazing peacefully over sunlit city horizon with firm relieved smile", _CAMERA_SHOT_CYCLE[11])
                    fb_anomaly = ""
                else:
                    closing_beat = (f"Di pojok layar catatan {t_base} itu justru tertulis namaku bertanggal sepuluh tahun lalu—siapa sebenarnya yang merancang semua ini?! Lanjut Part {_next_part_word}?", "widening terrified eyes bathed only by intense crimson log reflection before blackout", _CAMERA_SHOT_CYCLE[11])
                    fb_anomaly = f"Pada catatan pengirim misteri {t_base}, tercantum nama tokoh utama bertanggal sepuluh tahun sebelum hari ini."
                beats = [
                    (f"Melanjutkan detik tadi saat {cliff_hook}... misi kami malam ini menyelidiki pusat keanehan {t_base} sebelum segalanya ditutup!", "stumbling backward in tense three-quarter stance eyes darting wide amid swirling mist", _CAMERA_SHOT_CYCLE[0]),
                    (f"Napas gue memburu karena sadar kejadian {kw_phrase} terus memburu jejak langkah kami sepanjang lorong gelap!", "gripping sleeve nervously while peeking slowly past scarred steel wall corner", _CAMERA_SHOT_CYCLE[1]),
                    ("Di sebelah gue, rekan seperjuangan menunjuk pintu servis bawah supaya kami bisa memotong arah menuju ruang kendali.", "leaning head sideways absorbing urgent secret whisper beneath flickering neon tube light", _CAMERA_SHOT_CYCLE[2]),
                    (f"Tapi saat menyelinap menuju jalur inti {t_base}, sensor merah mendadak menyala mengunci seluruh akses keluar!", "ducking swiftly below glowing crimson security display clutching torn cloth bag tightly", _CAMERA_SHOT_CYCLE[3]),
                    ("Supaya nggak terkepung tanpa arah, kami berlari menembus hujan deras menuju pos kontrol sebelum sirene membangunkan penjaga!", "leaning aggressively forward sprinting hard through glistening rain puddles across courtyard", _CAMERA_SHOT_CYCLE[4]),
                    ("Di belokan tangga besi, bayangan pengejar memotong jalur sehingga kami terpaksa melompati pagar pembatas yang licin!", "glancing urgently down steep stairwell checking slippery iron steps below", _CAMERA_SHOT_CYCLE[5]),
                    (f"Begitu masuk pos pantau gelap, gue memindai rekaman kasus {kw_phrase} dan melihat sendiri siapa penggeraknya!", "pulling flickering terminal chair closer peering intensely under dim blue screen glow", _CAMERA_SHOT_CYCLE[6]),
                    ("Ternyata orang terdekat yang paling gue percaya diam-diam menandatangani izin eksperimen terlarang bersama pemimpin proyek!", "dropping secret dossier clumsily over concrete table frozen in absolute disbelief", _CAMERA_SHOT_CYCLE[7]),
                    ("Belum sempat memproses pengkhianatan itu, suara sepatu berat berhenti tepat mengurung satu-satunya pintu keluar!", "planting boots steadily crouched behind heavy desk raising glowing cyan defensive shard", _CAMERA_SHOT_CYCLE[8]),
                    ("Gagang pintu besi berderit diputar paksa dari luar sementara tenaga kami nyaris habis menahan panel pengunci darurat.", "sweeping alert gaze across dark doorway clutching weapon in tightly clenched knuckles", _CAMERA_SHOT_CYCLE[9]),
                    ("Begitu pintu terbuka paksa, komandan bertopeng melangkah masuk saat bukti layar utama menyala menyapu wajah kami!", "flinching back half-step squinting bravely against intense blinding crimson doorway flare", _CAMERA_SHOT_CYCLE[10]),
                    closing_beat,
                ]
            full_title = f"{title} — Full Story" if is_full_arc else f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"

        scenes = self._format_vault_scenes(beats, lead_char, "bedroom_thriller", style_desc)
        series_prem = derive_premise_from_vo(scenes, title=title, fallback=f"Kisah {t_base} seputar {kw_phrase}.")
        blueprint = _build_story_blueprint(
            scenes,
            full_title,
            series_prem,
            main_objective=fb_obj,
            central_mystery=fb_mys,
            lingering_anomaly=fb_anomaly,
            is_series=(not is_climax_part),
        )
        s_voice = series_state.get("default_voice", "male_energetic")
        mood_fb = self._resolve_mood_preset("bedroom_thriller", niche)
        return self._finalize_script_package(
            {
                "idea_id": f"{series_id}_part_{part_num}",
                "series_id": series_id,
                "mood_preset": mood_fb,
                "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                "title": full_title,
                "episode_title": ep_title,
                "part_number": part_num,
                "total_parts": total_parts,
                "series_format": series_format,
                "niche": niche,
                "premise": series_prem,
                "hook_3s": scenes[0]["voiceover"],
                "visual_concept": f"Konsistensi karakter ({char_bible}); suasana misteri tegang dengan transisi sinematik.",
                "character_bible": char_bible,
                "story_blueprint": blueprint,
                "lingering_anomaly": fb_anomaly,
                "psychology_note": "Menanam kejanggalan spesifik yang menghantui penonton menuju Part berikutnya." if not is_climax_part else "Klimaks penutup tuntas seluruh konspirasi.",
                "part_summary": series_prem,
                "open_loop": fb_mys if not is_climax_part else "",
                "cliffhanger": scenes[-1]["voiceover"],
                "voice_preset": s_voice,
                "character_sheet": lead_char,
                "scenes": scenes,
                "is_series": True,
                "source": "Fallback",
                "recent_fingerprints": recent_fingerprints,
                "recent_visual_fingerprints": recent_visual_fingerprints,
            },
            blueprint=blueprint,
            mood_key=mood_fb,
            char_bible=char_bible,
            lead_char=lead_char,
            voice_preset=s_voice,
            is_fallback=True,
            locked_cast=locked_cast,
            exp_ctx=exp_c,
        )

    def write_mini_arc_package(
        self,
        series_state: dict,
        allow_ai: bool = True,
        recent_fingerprints: list = None,
        sent_titles: list = None,
        recent_visual_fingerprints: list = None,
        experiment_ctx: dict = None,
    ) -> tuple:
        """Bangun paket Mini-Arc 3 Part tuntas + Kompilasi Long-Form (§10D)."""
        sim_state = dict(series_state or {})
        sim_state["total_planned_parts"] = 3
        parts = []
        running_fps = list(recent_fingerprints or [])
        running_vis_fps = list(recent_visual_fingerprints or [])
        base_ctx = dict(experiment_ctx or {})

        for p_idx in (1, 2, 3):
            sim_state["current_part"] = p_idx
            p_ctx = dict(base_ctx)
            p_ctx["promise_index"] = int(base_ctx.get("promise_index", 0) or 0) + (p_idx - 1)
            part_script = self.write_series_script(
                sim_state,
                series_format="mini_arc_3",
                allow_ai=allow_ai,
                recent_fingerprints=running_fps,
                sent_titles=sent_titles,
                recent_visual_fingerprints=running_vis_fps,
                experiment_ctx=p_ctx,
            )
            parts.append(part_script)

            # Update continuity state & locked voice cast untuk Part berikutnya
            part_sum = part_script.get("part_summary") or part_script.get("premise", "")
            cliff = part_script.get("cliffhanger", "")
            open_loop = part_script.get("open_loop", "")
            prev_sum = sim_state.get("story_summary", "").strip()
            entry = f"[Part {p_idx} - {part_script.get('episode_title', '')}]: {part_sum}"
            sim_state["story_summary"] = f"{prev_sum}\n{entry}".strip() if prev_sum else entry
            sim_state["last_cliffhanger"] = cliff
            if open_loop:
                loops = list(sim_state.get("open_loops", []))
                if open_loop not in loops:
                    loops.append(open_loop)
                sim_state["open_loops"] = loops[-5:]

            vo_txt = " ".join(str(s.get("voiceover", "")) for s in (part_script.get("scenes") or []))
            if vo_txt.strip():
                running_fps.append({
                    "title": part_script.get("title", ""),
                    "idea_id": part_script.get("idea_id", ""),
                    "series_id": part_script.get("series_id", ""),
                    "is_series": True,
                    "fingerprint": extract_story_fingerprint(vo_txt, pacing_map=part_script.get("pacing_map")),
                })

        compilation = build_mini_arc_compilation(parts, series_state)
        for pt in parts:
            pt["mini_arc_compilation"] = compilation
        return parts, compilation
