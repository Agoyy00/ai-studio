import re
from config import EXPRESSION_DICTIONARY, MOOD_PRESETS
from agents.voiceover import _segment_scene_text, strip_speech_markers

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
    "street_warung": ("misteri_malam", "Bohlam Hangat (#FFD000) & Hujan Biru (#00E5FF)", "85% warm hanging tungsten bulb rim light"),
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
    "street_warung": (
        "overhead bare amber street stall bulb key light against wet blue night asphalt, crisp warm rim light",
        "scratched steel food cart counter, handwritten wooden price board, stacked bowls, blue plastic water bucket, rising broth steam",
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


_ACTION_POSE_RULES = (
    (("pintu", "gerbang", "kunci", "gagang"), "grasping cold door latch peering cautiously into gap"),
    (("bayangan", "cermin", "pantulan", "siluet"), "leaning sideways peering startled at shifting reflection"),
    (("harga", "uang", "rupiah", "tarif", "nota", "tagihan", "warung", "menu"), "holding printed bill squinting sharply at shifting numbers"),
    (("ponsel", "hp", "layar", "pesan", "chat", "sinyal", "frekuensi", "radio"), "raising glowing phone screen illuminating tense eyebrows"),
    (("lari", "kabur", "kejar", "langkah"), "sprinting sideways clutching satchel down dim walkway"),
    (("catatan", "buku", "surat", "kertas", "arsip", "peta"), "lifting torn note inspecting ink closely under side lamp"),
    (("lampu", "gelap", "padam", "senter", "cahaya"), "sweeping narrow flashlight beam across shadowed corner"),
    (("jam", "waktu", "detik", "menit"), "glancing abruptly at ticking dial clutching wrist"),
    (("teriak", "suara", "bisik", "ketuk", "bel"), "turning head sharply listening toward vibrating wall"),
    (("rusak", "pecah", "retak", "hilang", "korban", "bayar"), "clenching trembling hand stepping back in sharp realization"),
)

_DISTINCT_FALLBACK_POSES = (
    "stepping alertly sideways shielding eyes toward bright panel",
    "leaning tightly forward gripping cold table edge in tension",
    "whipping chin abruptly toward sudden sound behind shoulder",
    "crouching quickly inspecting faint scratch marks near floor",
    "raising trembling palm shielding face from harsh flicker",
    "pulling pocket notebook swiftly tearing flagged corner page",
    "bracing boots against doorway peering down misty corridor",
    "clenching jaw glaring squarely at flickering wooden counter",
    "exhaling sharp breath slumping shoulders beside dim lamp",
    "turning deliberately toward camera with resolute questioning gaze",
)


def _derive_scene_action_pose(vo_text: str, idx: int = 1, used_poses: set = None) -> str:
    """Turunkan 1 aksi fisik konkret dari VO adegan tanpa mengulang pose generik 3/4."""
    low = str(vo_text or "").lower()
    used = used_poses if isinstance(used_poses, set) else set()
    for kws, pose in _ACTION_POSE_RULES:
        if any(k in low for k in kws) and pose not in used:
            return pose
    for offset in range(len(_DISTINCT_FALLBACK_POSES)):
        cand = _DISTINCT_FALLBACK_POSES[(max(0, idx - 1) + offset) % len(_DISTINCT_FALLBACK_POSES)]
        if cand not in used:
            return cand
    return _DISTINCT_FALLBACK_POSES[max(0, idx - 1) % len(_DISTINCT_FALLBACK_POSES)]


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
        f"{char_sheet}, {pose_expr}, {cam_block}, "
        f"{lighting}, {texture_env}{extra_specs}, {style_desc}, 3D stylized cinematic animation, vertical 9:16 portrait video"
    )


def _pad_short_scenes(scenes: list, min_count: int = 12) -> list:
    out = [dict(s) for s in (scenes or []) if isinstance(s, dict)]
    if not out or len(out) >= min_count:
        return out
    used_poses = set()
    while len(out) < min_count:
        insert_at = max(1, len(out) - 1)
        ref = dict(out[insert_at - 1])
        ref["scene_id"] = insert_at + 1
        vo_pad = "Detik berikutnya, perubahan aneh di depanku makin mendesak untuk dibayar."
        ref["voiceover"] = vo_pad
        pose_pad = _derive_scene_action_pose(vo_pad, insert_at + 1, used_poses=used_poses)
        used_poses.add(pose_pad)
        vp_old = str(ref.get("visual_prompt") or "")
        if vp_old:
            parts = vp_old.split(",", 2)
            ref["visual_prompt"] = f"{parts[0]}, {pose_pad}, {parts[-1].strip()}" if len(parts) >= 2 else f"{pose_pad}, {vp_old}"
        ref.pop("vo_cues", None)
        out.insert(insert_at, ref)
    for i, s in enumerate(out, start=1):
        s["scene_id"] = i
    return out


# Bank 23 Naskah Terkurasi Lengkap (15 POV "Gue" + 8 Narator Orang Ketiga)
# Semua: 12 adegan (~13-18 kata/adegan), ramah Edge-TTS (nol singkatan/diakritik), prompt 4 elemen sinematik
