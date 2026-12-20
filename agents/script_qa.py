import re
import time
from config import (
    DURATION_VARIANTS,
    EXPRESSION_DICTIONARY,
    MAX_QA_REWRITES,
    MINI_ARC_DURATION,
    MIN_QA_PASS_SCORE,
    MOOD_PRESETS,
    QA_REWRITE_MIN_REMAINING_SEC,
    STANDALONE_FORMAT_NARRATOR,
    STANDALONE_FORMAT_POV,
    TARGET_MAX_DURATION_SEC,
    TARGET_MIN_DURATION_SEC,
    TARGET_MIN_SCENES,
    TARGET_MIN_WORDS,
)
from agents.llm_client import (
    LLMClient,
    find_text_glitches,
    normalize_clean_text,
    FOREIGN_LEAK_WORDS_IN_VO,
)
from agents.history_manager import (
    HistoryManager,
    extract_content_keywords,
    extract_story_fingerprint,
    extract_visual_fingerprint,
    fingerprint_similarity,
    get_active_cooldown_details,
    keyword_in_text,
    validate_character_rotation,
)
from agents.voiceover import (
    VO_EMOTION_RECIPES,
    VO_INTONATION_ALIASES,
    VO_MAX_DELTA_PITCH,
    VO_MAX_DELTA_RATE,
    VO_PITCH_MAX,
    VO_PITCH_MIN,
    VO_RATE_MAX,
    VO_RATE_MIN,
    _parse_signed_int,
    apply_planned_sync_timeline,
    normalize_vo_intonation,
    plan_script_speech,
    strip_speech_markers,
)

_ACTING_ANATOMY_KEYWORDS = (
    "mata", "alis", "bibir", "rahang", "dagu", "kepala", "bahu", "tangan", "jari",
    "napas", "menunduk", "mendongak", "menoleh", "melirik", "mengerjap", "hold 0.3",
    "menyeringai", "gemetar", "pupil", "kelopak", "kening", "eye", "eyes",
    "brow", "brows", "eyebrow", "lip", "lips", "mouth", "jaw", "chin", "head",
    "shoulder", "hand", "hands", "finger", "fingers", "breath", "glance",
    "tilt", "blink", "smirk", "clench", "gaze", "stare", "squint", "3/4", "derajat",
)


_ABBREVIATION_MAP = {
    "yg": "yang",
    "dgn": "dengan",
    "tdk": "tidak",
    "bgt": "banget",
    "krn": "karena",
    "utk": "untuk",
    "sdh": "sudah",
    "blm": "belum",
    "sm": "sama",
    "dlm": "dalam",
    "dr": "dari",
    "org": "orang",
    "skrg": "sekarang",
    "tp": "tapi",
    "jg": "juga",
    "kmrn": "kemarin",
    "bsk": "besok",
    "lg": "lagi",
    "msh": "masih",
    "klo": "kalau",
    "kl": "kalau",
    "spt": "seperti",
    "tsb": "tersebut",
}

_SHOT_FAMILIES = (
    ("ultra_close_up", ("ultra close-up", "extreme close-up", "extreme macro", "macro close-up")),
    ("over_shoulder", ("over-the-shoulder", "over the shoulder")),
    ("low_angle", ("low-angle", "low angle")),
    ("high_angle", ("high-angle", "high angle", "bird's-eye", "top-down")),
    ("dutch_angle", ("dutch-angle", "dutch tilt", "oblique")),
    ("tracking", ("side-tracking", "tracking angle", "tracking shot", "dolly")),
    ("two_shot", ("two-shot", "two shot")),
    ("close_up", ("tight angled close-up", "close-up", "tight close")),
    ("wide", ("wide three-quarter", "wide dynamic", "wide shot", "wide angle", "establishing", "panorama")),
    ("medium", ("medium", "three-quarter")),
)

_POSE_KEYWORDS = (
    "three-quarter", "leaning", "gripping", "clutching", "looking", "staring",
    "peeking", "crouching", "sprinting", "lunging", "turning", "kneeling",
    "holding", "pointing", "ducking", "glancing", "halting", "bracing",
    "stepping", "widening", "widened", "expression", "posture", "stance", "brow",
    "jaw", "shoulder", "recoiling", "shielding", "hunched", "hunching", "twisting",
    "freezing", "tilting", "slumping", "reaching", "climbing", "sliding",
    "wiping", "pushing", "pulling", "vaulting", "diving", "jerking",
    "trembling", "sweating", "gasping", "smiling", "laughing", "waving",
    "sitting", "standing", "gliding", "descending", "riding", "squinting",
    "narrowing", "pinching", "propped", "rubbing", "spotting", "listening",
    "blinking", "clasping", "adjusting", "tip-toeing", "hugging", "pouring",
    "switching", "stretching", "yanking", "latching", "flinching",
    "clenching", "edging", "slowing", "loosening", "pacing", "spreading",
    "15-25", "3/4", "deg",
)

_LIGHTING_KEYWORDS = (
    "key light", "rim light", "shadow", "shadows", "glow", "volumetric",
    "backlight", "chiaroscuro", "flare", "spotlight", "glare", "strobe",
    "sunlight", "moonlight", "neon", "lit by", "lighting", "beam",
    "ambient", "bloom", "falloff", "4:1", "2:1", "45-60",
)

_TEXTURE_DEPTH_KEYWORDS = (
    "texture", "textured", "matte", "damp", "wet", "reflective", "concrete",
    "brick", "wood", "wooden", "fabric", "cotton", "denim", "wool", "nylon",
    "metal", "steel", "glass", "fog", "mist", "haze", "depth of field",
    "dust", "rain", "spray", "steam", "patina", "silt", "cobblestone",
    "asphalt", "bokeh", "porous", "linen", "brass", "soot", "splintered",
    "roughness", "semi-reflective", "vignette", "dof",
)


def classify_camera_shot(prompt_text: str) -> str:
    low = prompt_text.lower()
    for family, triggers in _SHOT_FAMILIES:
        if any(t in low for t in triggers):
            return family
    return "unspecified"


def _strip_foreign_leak(text: str) -> str:
    """Hapus sisa kata asing bocok (shadow, tightly, suddenly, dst.) dari VO hasil revisi LLM."""
    if not text:
        return text
    out = text
    for w in sorted({w for w in re.findall(r"[a-zA-Z]+(?:-[a-zA-Z]+)?", text)
                     if w.lower() in FOREIGN_LEAK_WORDS_IN_VO}, key=len, reverse=True):
        out = re.sub(r"\b" + re.escape(w) + r"\b", "", out, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", out).strip()


def clean_text_for_tts(text: str, story_format: str = STANDALONE_FORMAT_POV, is_series: bool = False) -> tuple:
    """Hard Gate #2: Bersihkan singkatan chat dan simbol aneh agar Edge-TTS Ardi membaca mulus."""
    cleaned = normalize_clean_text(text)
    fixes = []

    # Ganti 'gak' menjadi 'nggak' (POV santai) atau 'tidak' (Narator formal)
    def _replace_word(match):
        orig = match.group(0)
        low = orig.lower()
        if low == "gak":
            rep = "tidak" if (story_format == STANDALONE_FORMAT_NARRATOR and not is_series) else "nggak"
        elif low in _ABBREVIATION_MAP:
            rep = _ABBREVIATION_MAP[low]
        else:
            return orig
        fixes.append(f"{orig}->{rep}")
        if orig[0].isupper():
            rep = rep[0].upper() + rep[1:]
        return rep

    abbrevs = list(_ABBREVIATION_MAP.keys()) + ["gak"]
    pat = r"\b(" + "|".join(re.escape(w) for w in abbrevs) + r")\b"
    cleaned = re.sub(pat, _replace_word, cleaned, flags=re.IGNORECASE)

    # Bersihkan simbol pengganggu TTS kecuali tanda baca narasi standar
    before_sym = cleaned
    cleaned = re.sub(r"[*#_~@^`|<>]+", "", cleaned)
    cleaned = re.sub(r"!{2,}", "!", cleaned)
    cleaned = re.sub(r"\?{2,}", "?", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if cleaned != before_sym:
        fixes.append("simbol_berlebih")

    return cleaned, fixes


class ScriptQAAgent:
    """Karyawan AI: Head of Script QA (4 Hard Gates Bahasa, TTS, Sinematografi Visual, Sutradara/Akting & Skor Minimal 85/100)"""

    def __init__(self, llm_client: LLMClient = None):
        self.role = "Script QA Director"
        self.llm = llm_client or LLMClient()

    def _estimate_duration_seconds(self, script_data: dict) -> tuple:
        plan = plan_script_speech(script_data)
        return plan["word_count"], plan["est_total_duration_sec"]

    def _audit_language_with_llm(self, script_data: dict) -> list:
        """Audit kata-per-kata bahasa Indonesia & 5 aturan cerita/produksi QA pada temperature 0.2."""
        scenes_vo = [
            f"A{sc.get('scene_id', i + 1)} ({sc.get('camera_shot', '-')}): {strip_speech_markers(sc.get('voiceover', ''))}"
            for i, sc in enumerate(script_data.get("scenes", []))
        ]
        if not scenes_vo:
            return ["Adegan 1: Naskah kosong (\"\")."]

        bp = script_data.get("story_blueprint") or {}
        bp_brief = {
            "obj": bp.get("main_objective", ""),
            "mys": bp.get("central_mystery", ""),
            "sec": (bp.get("ending_secret") or {}).get("secret", ""),
        }
        audit_prompt = (
            "AUDIT KETAT naskah ID (gaul wajar boleh).\n"
            f"Judul: {script_data.get('title', '')} | Premis: {script_data.get('premise', '')}\n"
            f"BP: {bp_brief}\n"
            "Adegan:\n" + "\n".join(scenes_vo) + "\n\n"
            "Cek: (0) typo/asing/kalimat rancu; (1) info tanpa sumber; (2) twist tanpa <2 clue sebelumnya; "
            "(3) tokoh tak berfungsi; (4) teks terpotong/template; (5) two-shot pada subjek tunggal / kontradiksi; "
            "(6) judul & premis wajib ditepati VO.\n"
            "Setiap temuan WAJIB sebut 'Adegan X' & kutipan '\"...\"'. JSON:\n"
            "{\"language_ok\": true, \"qa_rules_ok\": true, \"glitches_found\": [], \"rule_violations\": []}"
        )
        res = self.llm.call_json(
            audit_prompt,
            system_role="Strict Indonesian QA auditor. Cite 'Adegan X' and quoted evidence. Valid JSON only.",
            task="script_qa",
            sanitize=False,
        )
        findings = []
        if isinstance(res, dict):
            if res.get("language_ok") is False:
                found = res.get("glitches_found") or ["kalimat rancu/tidak wajar terdeteksi oleh QA linguistik"]
                findings.extend(f"Audit QA Bahasa: {x}" for x in found[:4])
            if res.get("qa_rules_ok") is False:
                viols = res.get("rule_violations") or ["pelanggaran kontinuitas cerita/produksi tanpa kutipan"]
                findings.extend(f"Audit QA Cerita/Produksi: {x}" for x in viols[:5])
        return findings

    def compute_storycraft_report(self, script_data: dict) -> dict:
        """Hitung skor internal 8 dimensi Storycraft (hook, mau, taruhan_personal, pilihan, twist_seed, payoff_harga, komentar_ab, vo_lisan) -> /100."""
        scenes = script_data.get("scenes") or []
        vo_list = [strip_speech_markers(str(sc.get("voiceover") or "")).strip() for sc in scenes if isinstance(sc, dict)]
        full_vo = " ".join(vo_list).lower()
        bp = script_data.get("story_blueprint") or {}
        bp_prof = bp.get("protagonist_profile") or {}

        # 1. Hook (12 pts): langsung akibat aneh, bukan pembuka datar
        hook_pts = 0
        if vo_list:
            h0 = vo_list[0].lower()
            bad_h = re.match(r"^(?:(?:di|pada)\s+)?(?:malam|suatu\s+hari|pagi|sore|hari)\s+(?:itu|ini|pertama|senja)\b|^awalnya\s+|^(?:namaku|halo)", h0)
            if (not bad_h) and len(h0.split()) >= 8:
                hook_pts = 12
            elif not bad_h:
                hook_pts = 7

        # 2. Mau tokoh dibayar di ending (12 pts)
        want_txt = str(bp_prof.get("want") or bp.get("want") or "").strip()
        mau_pts = 12
        if want_txt and len(vo_list) >= 3:
            w_kws = extract_content_keywords(want_txt, max_keywords=5)
            end_win = " ".join(vo_list[-3:]).lower()
            mau_pts = 12 if (not w_kws or any(keyword_in_text(k, end_win) for k in w_kws)) else 3

        # 3. Taruhan personal (13 pts)
        taruhan_pts = 13
        if re.search(r"\b(?:ujian\s+kepolisian|tes\s+cpns|ujian\s+dinas|pasal\s+(?:\d+|fiktif)|hukuman\s+(?:cambuk|fisik))\b", full_vo):
            taruhan_pts = 2
        elif len(vo_list) >= 5:
            early_kws = extract_content_keywords(" ".join(vo_list[:3]), max_keywords=8)
            if early_kws and not any(keyword_in_text(k, " ".join(vo_list[3:]).lower()) for k in early_kws):
                taruhan_pts = 5

        # 4. Pilihan sulit (13 pts)
        mid_vo = " ".join(vo_list[3:-1]).lower() if len(vo_list) >= 5 else full_vo
        pilihan_pts = 13 if any(w in mid_vo for w in ("pilih", "memilih", "antara", "atau", "korban", "tukar", "demi")) else 4

        # 5. Twist seed ditanam Adegan 2-4 (12 pts)
        seed_txt = str(
            bp.get("twist_seed")
            or (((bp.get("ending_secret") or {}).get("planted_clues") or [""])[0] if isinstance((bp.get("ending_secret") or {}).get("planted_clues"), list) else "")
        ).strip()
        twist_seed_pts = 12
        if seed_txt and len(vo_list) >= 5:
            s_clean = re.sub(r"^(?:adegan\s*\d+|a\d+)\s*:\s*", "", seed_txt, flags=re.IGNORECASE).strip()
            s_kws = extract_content_keywords(s_clean, max_keywords=5)
            seed_win = " ".join(vo_list[1:4]).lower()
            twist_seed_pts = 12 if (not s_kws or any(keyword_in_text(k, seed_win) for k in s_kws)) else 4

        # 6. Payoff berbayar / harga nyata (13 pts)
        end_win3 = " ".join(vo_list[-3:]).lower() if vo_list else ""
        payoff_cost = ("kehilangan", "hilang", "korban", "mengorbankan", "bayar", "membayar", "harga", "terhapus", "retak", "rusak", "pergi", "ditukar", "meninggalkan", "luka", "hancur", "tak lagi", "lenyap", "melepas", "tukar", "hangus", "pecah", "selamanya", "sepi", "kosong", "padam", "berakhir")
        payoff_pts = 13 if any(w in end_win3 for w in payoff_cost) else 5

        # 7. Komentar debat A/B + janji jam sepuluh (12 pts)
        last_vo = vo_list[-1] if vo_list else ""
        last_low = last_vo.lower()
        has_ab = ("?" in last_vo) and any(w in last_low for w in ("atau", "pilih", "antara")) and not bool(re.search(r"\b(?:mau\s+(?:gue|aku)\s+bocor|setuju\s+(?:nggak|tidak)|gimana\s+menurut\s+kalian)\b", last_low))
        has_10 = any(t in last_low for t in ("jam sepuluh", "pukul sepuluh", "22.00"))
        komentar_pts = 12 if (has_ab and has_10) else (7 if ("?" in last_vo or has_10) else 2)

        # 8. VO lisan alami: kalimat <=14 kata & <=2 koma (13 pts)
        long_sents, heavy_commas = 0, 0
        for vt in vo_list:
            for sent in re.split(r"[.!?]+", vt):
                st = sent.strip()
                if not st:
                    continue
                if len(st.split()) > 14:
                    long_sents += 1
                if st.count(",") > 2:
                    heavy_commas += 1
        vo_lisan_pts = max(2, 13 - long_sents * 3 - heavy_commas * 3)

        subs = {
            "hook": hook_pts,
            "mau": mau_pts,
            "taruhan_personal": taruhan_pts,
            "pilihan": pilihan_pts,
            "twist_seed": twist_seed_pts,
            "payoff_harga": payoff_pts,
            "komentar_ab": komentar_pts,
            "vo_lisan": vo_lisan_pts,
        }
        return {"score": sum(subs.values()), "breakdown": subs}

    def evaluate(self, script_data: dict, run_llm_audit: bool = False) -> dict:
        """Menjalankan 4 Hard Gate & penilaian 100 poin (30 Bahasa + 30 Alur/Hook/Durasi + 25 Visual + 15 Sutradara/Akting)."""
        scenes = script_data.get("scenes", [])
        is_series = bool(script_data.get("is_series"))
        series_format = script_data.get("series_format", "per_part")
        story_format = script_data.get("story_format", STANDALONE_FORMAT_POV)
        dur_var = str(
            script_data.get("duration_variant")
            or (script_data.get("experiment_metadata") or {}).get("varian_durasi")
            or "A"
        ).upper()
        if series_format == "mini_arc_3":
            target_min_dur = MINI_ARC_DURATION["min_sec"]
            target_max_dur = MINI_ARC_DURATION["max_sec"]
            target_min_words = MINI_ARC_DURATION["min_words"]
            target_min_scenes = MINI_ARC_DURATION["min_scenes"]
            dur_label = "55-75s Mini-Arc"
        elif dur_var == "B":
            target_min_dur = DURATION_VARIANTS["B"]["min_sec"]
            target_max_dur = DURATION_VARIANTS["B"]["max_sec"]
            target_min_words = DURATION_VARIANTS["B"]["min_words"]
            target_min_scenes = DURATION_VARIANTS["B"]["min_scenes"]
            dur_label = "50-65s Varian B"
        else:
            target_min_dur = TARGET_MIN_DURATION_SEC
            target_max_dur = TARGET_MAX_DURATION_SEC
            target_min_words = TARGET_MIN_WORDS
            target_min_scenes = TARGET_MIN_SCENES
            dur_label = "1:20-1:50 (80-115s)"
        words, est_sec = self._estimate_duration_seconds(script_data)

        issues = []

        # === BOBOT 1 (30 POIN) & HARD GATE #1 + #2: BAHASA INDONESIA BERGRADASI & TTS CLEANLINESS ===
        lang_score = 30
        hg1_issues = []
        tts_abbrev_hits = 0
        penalty_log = []

        if not scenes:
            hg1_issues.append("Struktur rusak: daftar adegan kosong (0 adegan).")

        title_glitches = find_text_glitches(script_data.get("title", ""), expected_lang="id")
        if title_glitches:
            hg1_issues.extend(f"Judul: {g}" for g in title_glitches)

        for idx, sc in enumerate(scenes, start=1):
            raw_vo = strip_speech_markers(sc.get("voiceover", ""))
            g_list = find_text_glitches(raw_vo, expected_lang="id")
            if g_list:
                hg1_issues.extend(f"Adegan {idx}: {g}" for g in g_list)
            _, fixes = clean_text_for_tts(raw_vo, story_format=story_format, is_series=is_series)
            tts_abbrev_hits += len(fixes)

        full_vo = " ".join(strip_speech_markers(sc.get("voiceover", "")) for sc in scenes).lower()
        if (not is_series) and story_format == STANDALONE_FORMAT_NARRATOR:
            if re.search(r"\b(gue|aku|lu)\b", full_vo):
                hg1_issues.append("Naskah Narator Orang Ketiga masih memakai kata ganti 'gue'/'aku'/'lu'.")

        if run_llm_audit and not hg1_issues:
            hg1_issues.extend(self._audit_language_with_llm(script_data))

        major_lang_count = 0
        if hg1_issues:
            issues.extend(hg1_issues)
            lang_deduction = 0
            for issue in hg1_issues:
                low = issue.lower()
                if any(k in low for k in ("gibberish", "non-ascii", "token rusak", "struktur rusak", "kata ganti", "audit qa bahasa")):
                    sev, pts = "mayor", 10
                    major_lang_count += 1
                elif "pengulangan kata glitch" in low:
                    sev, pts = "sedang", 5
                elif "kata asing bocor" in low:
                    leaked_part = issue.rsplit(":", 1)[-1]
                    leaked_cnt = len([w for w in leaked_part.split(",") if w.strip()])
                    if leaked_cnt >= 3:
                        sev, pts = "sedang", 5
                    else:
                        sev, pts = "minor", 3
                else:
                    sev, pts = "minor", 2
                lang_deduction += pts
                penalty_log.append({"gate": "Bahasa", "severity": sev, "deduction": pts, "reason": issue})
            lang_score = max(0, 30 - lang_deduction)
            if major_lang_count > 0:
                lang_score = min(10, lang_score)

        hard_gate_language = (major_lang_count == 0) and (lang_score >= 16)

        hard_gate_tts = True
        if tts_abbrev_hits > 0:
            penalty = min(8, tts_abbrev_hits * 2)
            lang_score = max(0, lang_score - penalty)
            tts_msg = f"Ditemukan {tts_abbrev_hits} singkatan/simbol kurang ramah TTS (dinormalisasi otomatis)."
            issues.append(tts_msg)
            penalty_log.append({"gate": "TTS", "severity": "minor", "deduction": penalty, "reason": tts_msg})
            if tts_abbrev_hits > 5:
                hard_gate_tts = False

        # === BOBOT 2 (30 POIN): HOOK 3s (6) + DURASI & PACING 1:20-1:50 (10) + OBJEKTIF & ALUR KAUSAL (8) + RESOLUSI/CLIFFHANGER (6) ===
        story_score = 0

        # Hook 3 detik (6 poin)
        hook_text = strip_speech_markers(scenes[0].get("voiceover", "")) if scenes else ""
        weak_openers = (
            "halo guys", "halo semuanya", "pada suatu hari", "hari ini aku mau", "cerita ini tentang",
            "malam itu", "di malam itu", "pada malam itu", "awalnya ", "suatu hari", "namaku ",
        )
        hook_words = len(hook_text.split())
        hook_signals = (
            "!", "?", "kecuali", "tiba-tiba", "minus", "mati", "terlarang",
            "rahasia", "aneh", "gila", "bohong", "hilang", "jam", "jangan",
            "tak pernah", "mustahil", "tenggelam", "terbakar", "tersembunyi",
            "sendirian", "terkunci", "darurat", "berhenti", "bukan", "seram", "kutukan",
        )
        if hook_words >= 9 and not hook_text.lower().startswith(weak_openers):
            if any(w in hook_text.lower() for w in hook_signals):
                story_score += 6
            else:
                story_score += 3
                issues.append("Hook Adegan 1 bisa lebih ekstrem agar menahan penonton di 3 detik pertama.")
        else:
            story_score += 1
            issues.append("Hook Adegan 1 terlalu lemah/klise.")

        # Durasi target sesuai varian (Varian A 80-115s / Varian B 48-74s / Mini-Arc 52-80s) (10 poin)
        if len(scenes) >= target_min_scenes and target_min_dur <= est_sec <= target_max_dur and words >= target_min_words:
            story_score += 10
        elif len(scenes) >= max(8, target_min_scenes - 2) and (target_min_dur - 8.0) <= est_sec <= (target_max_dur + 10.0) and words >= max(95, target_min_words - 20):
            story_score += 6
            issues.append(f"Durasi estimasi {est_sec}s ({words} kata, {len(scenes)} adegan) perlu dioptimalkan ke {dur_label}.")
        else:
            story_score += 2
            issues.append(f"Durasi di luar target {dur_label} ({est_sec}s, {words} kata, {len(scenes)} adegan).")

        # Eskalasi Ketegangan, Kejelasan Objektif & Alur Kausal (8 poin)
        tension_kws = (
            "tapi", "namun", "tiba-tiba", "mendadak", "panik", "rahasia", "gila",
            "ternyata", "kaget", "bahaya", "aneh", "kutukan", "meledak", "hancur",
            "mengancam", "berubah", "nekat", "terkejut", "terungkap", "terjebak",
            "gelap", "mengerikan", "membeku", "nyawa", "hilang", "menangis",
            "kelam", "menyerah", "bertahan", "menyelamatkan", "terima kasih", "berdarah",
            "badai", "jurang", "gemetar", "hantu", "bencana", "ledakan",
            "menjerit", "darurat", "terancam",
        )
        causal_kws = (
            "karena", "sebab", "demi", "agar", "supaya", "jika", "kalau",
            "caranya", "satu-satunya", "misi", "tujuan", "tugas", "sumpah", "janji",
            "padahal", "akibat", "buktinya", "catatan", "petunjuk", "ternyata", "akhirnya",
        )
        tension_hits = sum(1 for kw in tension_kws if kw in full_vo)
        causal_hits = sum(1 for kw in causal_kws if kw in full_vo)
        bp = script_data.get("story_blueprint") or {}
        bp_steps = bp.get("plot_progression") or bp.get("plot_steps") or []
        bp_prof = bp.get("protagonist_profile") or {}
        bp_secret = bp.get("ending_secret") or {}
        bp_clues = bp_secret.get("planted_clues") or []
        has_blueprint = bool(bp.get("main_objective")) and isinstance(bp_steps, list) and len(bp_steps) >= 3
        has_prewrite = (
            bool(bp_prof.get("want"))
            and bool(bp_prof.get("fear"))
            and bool(bp_prof.get("stakes"))
            and bool(bp_secret.get("secret"))
            and isinstance(bp_clues, list)
            and len(bp_clues) >= 2
        )

        if tension_hits >= 3 and causal_hits >= 3 and has_blueprint:
            story_score += 8
            if not has_prewrite:
                issues.append("story_blueprint belum lengkap (butuh profil tokoh want/fear/stakes & minimal 2 petunjuk twist).")
        elif tension_hits >= 2 and causal_hits >= 2:
            story_score += 6
            if not has_blueprint:
                issues.append("Roadmap objektif/alur cerita (story_blueprint) belum eksplisit.")
        elif tension_hits >= 1 or causal_hits >= 1:
            story_score += 3
            issues.append("Alur sebab-akibat atau kejelasan objektif menuju klimaks masih terasa datar.")
        else:
            issues.append("Cerita belum memiliki objektif utama, konflik bereskalasi, maupun jembatan alur yang jelas.")

        # Resolusi Objektif / Misteri & Kejanggalan Series / Cliffhanger / CTA (6 poin)
        last_vo = strip_speech_markers(scenes[-1].get("voiceover", "")) if scenes else ""
        part_num = int(script_data.get("part_number", 1) or 1)
        total_parts = int(script_data.get("total_parts", 5) or 5)
        is_series_climax = (not is_series) or (series_format == "full_arc") or (part_num >= total_parts)

        if is_series and series_format in ("per_part", "mini_arc_3"):
            anom_txt = str(bp.get("lingering_anomaly") or script_data.get("lingering_anomaly") or "").strip()
            if is_series_climax:
                resolution_window = " ".join(strip_speech_markers(sc.get("voiceover", "")) for sc in scenes[-3:]).lower()
                has_res = any(
                    rw in resolution_window
                    for rw in ("ternyata", "terjawab", "terbukti", "tuntas", "selamat", "berhasil", "pulih", "selesai", "akhirnya", "tamat")
                )
                if has_res:
                    story_score += 6
                else:
                    story_score += 3
                    issues.append("Part klimaks akhir wajib melunasi misteri & kejanggalan sebelumnya hingga tuntas.")
            else:
                last_vo_low = last_vo.lower()
                curiosity_markers = (
                    "padahal", "kenapa", "kok", "siapa", "mengapa", "bagaimana",
                    "mampukah", "sanggupkah", "jangan-jangan", "sejak", "anehnya",
                    "ternyata", "mustahil", "apa yang", "bagaimana kalau",
                )
                has_next_part_cta = bool(
                    re.search(r"\b(?:lanjut\s+(?:ke\s+)?part|part\s+(?:dua|tiga|empat|lima|enam|tujuh|\d+))\b", last_vo_low)
                )
                core_ending_vo = re.sub(
                    r"\b(?:lanjut\s+(?:ke\s+)?part(?:\s+[\w-]+)?|part\s+(?:dua|tiga|\d+)\s+besok[^.!?]*)[?.!]*",
                    "",
                    last_vo_low,
                ).strip()
                has_curiosity_question = ("?" in core_ending_vo or "—" in core_ending_vo or "..." in core_ending_vo) and any(
                    m in core_ending_vo for m in curiosity_markers
                )
                if has_curiosity_question and has_next_part_cta and (len(anom_txt.split()) >= 5 or series_format == "mini_arc_3"):
                    story_score += 6
                elif has_curiosity_question and (len(anom_txt.split()) >= 5 or series_format == "mini_arc_3"):
                    story_score += 5
                    issues.append("Tambahkan ajakan jadwal penutup Part berikutnya setelah pertanyaan kejanggalan di segmen akhir VO.")
                else:
                    issues.append("Segmen akhir Series non-klimaks wajib meninggalkan kejanggalan ('lingering_anomaly') & pertanyaan penasaran sebelum ajakan Part berikutnya.")
        else:
            cta_markers = ("komentar", "komen", "menurut", "pilih", "berani", "kalian", "posisi", "pilihan", "percaya", "nggak")
            resolution_window = " ".join(strip_speech_markers(sc.get("voiceover", "")) for sc in scenes[-3:]).lower()
            has_resolution = any(
                rw in resolution_window
                for rw in ("ternyata", "terjawab", "terbukti", "berhasil", "selamat", "menemukan", "pesan", "membuktikan", "akhirnya", "mengerti", "sebenarnya")
            )
            if ("?" in last_vo or any(w in last_vo.lower() for w in cta_markers)) and has_resolution:
                story_score += 6
            elif "?" in last_vo or any(w in last_vo.lower() for w in cta_markers):
                story_score += 3
                issues.append("Bagian akhir butuh penyelesaian misteri/objektif yang lebih tuntas sebelum CTA.")
            else:
                issues.append("Ending belum memberi jawaban tuntas & memancing komentar penonton.")

        # === BOBOT 3 (25 POIN) & HARD GATE #3: SINEMATOGRAFI PROMPT VISUAL (100% INGGRIS) ===
        hg3_issues = []
        lead_token = str(script_data.get("character_sheet", "")).split(",")[0].strip().lower()
        char_consistent_count = 0
        pose_ok = 0
        light_ok = 0
        tex_ok = 0
        en_clean_ok = 0
        shot_repeat_runs = []
        prev_shot = None
        prev_prev_shot = None
        _TWO_SUBJECT_RE = re.compile(
            r"\b(friend|friends|peer|peers|bullies|classmates|crowd|architect|"
            r"guardian|antagonist|villain|neighbor|victim|victims|hostage|suspect|"
            r"passersby|pharmacist|pedestrian|toddler|father|mother|stranger|ally|partner|"
            r"companion|opponent|cat|cats|dog|bulldog|silhouette|monster|dinosaur|"
            r"couple|pair|people|students|boyfriend|two\s+people|two\s+subjects|"
            r"with\s+(?:his|her|their|the|smiling|panicked|injured|shocked|frail)\s+\w+)\b",
            re.IGNORECASE,
        )
        _PROPER_SECOND_SUBJECT_RE = re.compile(
            r"\b(?:with|beside|behind|alongside|opposite|facing|toward|towards|by)\s+"
            r"(?:[a-z]+\s+){0,2}(?!Indonesian|Pixar|English|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)[A-Z][a-z]{2,}\b"
        )
        _TEMPLATE_RE = re.compile(r"(\{\{|\}\}|\bTODO\b|\bTBD\b|\bPLACEHOLDER\b|\[ISI\b|<ISI\b|\bLOREM IPSUM\b)", re.IGNORECASE)

        for idx, sc in enumerate(scenes, start=1):
            raw_vo_clean = strip_speech_markers(sc.get("voiceover", "")).strip()
            if _TEMPLATE_RE.search(raw_vo_clean) or _TEMPLATE_RE.search(str(sc.get("visual_prompt", ""))):
                hg3_issues.append(f"Adegan {idx} masih mengandung teks isian/sisa template (\"{raw_vo_clean[:60]}\").")
            if raw_vo_clean and (
                not re.search(r"[.!?\"'—:]$", raw_vo_clean)
                or re.search(r"\b(dan|yang|karena|tapi|di|ke|dari|untuk|agar)[.!?]?$", raw_vo_clean.lower())
            ):
                hg3_issues.append(f"Adegan {idx} kalimat VO tampak terpotong (\"{raw_vo_clean[-50:]}\").")

            vp = normalize_clean_text(sc.get("visual_prompt", ""))
            vp_low = vp.lower()
            if not vp or len(vp.split()) < 10:
                hg3_issues.append(f"Adegan {idx} prompt visual terlalu pendek (\"{vp[:40]}\").")
                continue

            en_glitches = find_text_glitches(vp, expected_lang="en")
            if en_glitches:
                hg3_issues.append(f"Adegan {idx} prompt visual tidak bersih bahasa Inggris ({'; '.join(en_glitches)})")
            else:
                en_clean_ok += 1

            if not lead_token or lead_token in vp_low:
                char_consistent_count += 1

            if any(pk in vp_low for pk in _POSE_KEYWORDS):
                pose_ok += 1
            else:
                hg3_issues.append(f"Adegan {idx} kurang deskripsi pose dinamis/ekspresi wajah (\"{vp[:50]}\").")

            if any(lk in vp_low for lk in _LIGHTING_KEYWORDS):
                light_ok += 1
            else:
                hg3_issues.append(f"Adegan {idx} kurang arahan pencahayaan/rim light/kontras (\"{vp[:50]}\").")

            if any(tk in vp_low for tk in _TEXTURE_DEPTH_KEYWORDS):
                tex_ok += 1
            else:
                hg3_issues.append(f"Adegan {idx} kurang detail tekstur material atau kedalaman atmosfer (\"{vp[:50]}\").")

            cam_shot_raw = str(sc.get("camera_shot", "")).strip()
            if ("two-shot" in vp_low or "two shot" in vp_low or "two-shot" in cam_shot_raw.lower()):
                beats_blob = " ".join(str(b) for b in (sc.get("acting_beats") or []))
                subj_blob = f"{vp_low} {beats_blob.lower()}"
                subj_blob_orig = f"{vp} {beats_blob}"
                if not (_TWO_SUBJECT_RE.search(subj_blob) or _PROPER_SECOND_SUBJECT_RE.search(subj_blob_orig)):
                    hg3_issues.append(f"Adegan {idx} memakai two-shot padahal subjek tunggal (\"{cam_shot_raw or vp[:60]}\").")

            if ("pouring rain" in vp_low or "rainstorm" in vp_low) and ("clear sunny" in vp_low or "bright sunlit" in vp_low):
                hg3_issues.append(f"Adegan {idx} cuaca bertentangan dalam satu prompt (\"{vp[:70]}\").")

            shot_fam = classify_camera_shot(vp)
            if shot_fam == "unspecified":
                hg3_issues.append(f"Adegan {idx} belum menyebut jenis shot/sudut kamera (\"{cam_shot_raw or vp[:50]}\").")
            elif prev_prev_shot is not None and prev_shot == shot_fam and prev_prev_shot == shot_fam:
                shot_repeat_runs.append(f"{idx - 2}-{idx} ({shot_fam})")
            prev_prev_shot = prev_shot
            prev_shot = shot_fam

        if shot_repeat_runs:
            hg3_issues.append(f"Sudut kamera monoton 3+ adegan berturut-turut di adegan: {', '.join(shot_repeat_runs[:3])}")

        n_sc = max(1, len(scenes))
        visual_score = 0
        visual_score += int(round(7 * (en_clean_ok / n_sc)))
        visual_score += int(round(3 * (char_consistent_count / n_sc)))
        visual_score += int(round(5 * (pose_ok / n_sc)))
        visual_score += int(round(5 * ((light_ok + tex_ok) / (2 * n_sc))))
        visual_score += 5 if (not shot_repeat_runs and en_clean_ok >= len(scenes) - 1) else 2

        hard_gate_visual = len(hg3_issues) == 0
        if hg3_issues:
            # Ringkas agar tidak membanjiri log namun tetap akurat
            issues.extend(hg3_issues[:5])

        # === BOBOT 4 (15 POIN) & HARD GATE #4: SUTRADARA MIKRO-EKSPRESI, AKTING TUBUH & DUAL-CUE ===
        hg4_issues = []
        cue_ok = 0
        acting_ok = 0
        tech_ok = 0
        expr_keys = tuple(EXPRESSION_DICTIONARY.keys())

        mood_preset = script_data.get("mood_preset")
        if mood_preset and mood_preset not in MOOD_PRESETS:
            hg4_issues.append(f"Preset mood '{mood_preset}' tidak dikenal di standar MOOD_PRESETS.")

        # Rule 8: Director gate anti-pose generik 3/4 berulang
        pose_action_sigs = {}
        for idx, sc in enumerate(scenes, start=1):
            vp_raw = str(sc.get("visual_prompt") or "")
            if "holding tense three-quarter expressive stance" in vp_raw.lower():
                hg4_issues.append(f"Adegan {idx} memakai pose generik 3/4; wajib satu aksi fisik spesifik sesuai VO.")
            segs = [seg.strip().lower() for seg in vp_raw.split(",") if seg.strip()]
            if len(segs) >= 2:
                # Ambil frasa aksi pertama setelah character_sheet jika tidak diawali '3/4 body posture' boilerplate
                cand_pose = next((sg for sg in segs[1:4] if any(pk in sg for pk in _POSE_KEYWORDS)), "")
                if cand_pose:
                    norm_pose = re.sub(r"\b(?:3/4\s+body\s+posture\s+rotated\s+\d+-\d+\s+deg\s+with)\s+", "", cand_pose).strip()
                    pose_action_sigs[norm_pose] = pose_action_sigs.get(norm_pose, 0) + 1
        repeated_poses = [p for p, cnt in pose_action_sigs.items() if cnt >= 3]
        if repeated_poses:
            hg4_issues.append(f"Director Gate: gestur/pose sama berulang >=3 adegan ('{repeated_poses[0][:40]}'); tiap adegan wajib satu aksi fisik terbaca.")

        for idx, sc in enumerate(scenes, start=1):
            vo_cued_src = str(sc.get("vo_cues") or sc.get("voiceover") or "")
            cue_matches = re.findall(r"\[CUE[^\]]*\]", vo_cued_src, flags=re.IGNORECASE)
            expr_matches = re.findall(r"\[EXPR:\s*([A-Z_]+)[^\]]*\]", vo_cued_src, flags=re.IGNORECASE)
            valid_expr = any(m.upper() in expr_keys for m in expr_matches)

            if len(cue_matches) >= 1 and (len(cue_matches) + len(expr_matches)) >= 2:
                incomplete_cues = [
                    cm for cm in cue_matches
                    if len(re.sub(r"^\[CUE\s*\d*\s*:\s*", "", cm, flags=re.IGNORECASE).rstrip("]").split()) < 3
                ]
                if incomplete_cues:
                    hg4_issues.append(
                        f"Adegan {idx} memiliki cue belum berupa aksi spesifik/kalimat utuh (\"{incomplete_cues[0]}\")."
                    )
                elif not expr_matches or valid_expr or len(cue_matches) >= 2:
                    cue_ok += 1
                else:
                    hg4_issues.append(f"Adegan {idx} memakai tag [EXPR] di luar kamus resmi.")
            else:
                hg4_issues.append(
                    f"Adegan {idx} wajib minimal 2 cue visual/ekspresi inline ([EXPR: ...], [CUE ...]) agar tidak pasif."
                )

            acting_beats = sc.get("acting_beats") or []
            beats_list = (
                [str(b).strip() for b in acting_beats if str(b).strip()]
                if isinstance(acting_beats, list)
                else [b.strip() for b in str(acting_beats).split(";") if b.strip()]
            )
            acting_text = " ".join(beats_list).lower()
            sync_tl = sc.get("sync_timeline") or []
            if len(sync_tl) >= 2 and len(beats_list) < len(sync_tl):
                hg4_issues.append(
                    f"Adegan {idx} punya {len(sync_tl)} ketukan gerak/delay VO, namun acting_beats baru {len(beats_list)} beat (harus sinkron per gerakan)."
                )
            elif len(beats_list) >= 2 and any(ak in acting_text for ak in _ACTING_ANATOMY_KEYWORDS):
                acting_ok += 1
            else:
                hg4_issues.append(
                    f"Adegan {idx} kurang minimal 2 beat mikro-ekspresi/bahasa tubuh spesifik (mata/alis/bibir/tangan)."
                )

            cam_motion = str(sc.get("camera_motion", "")).strip()
            sfx_beats = sc.get("sfx_beats") or []
            sfx_count = (
                len([s for s in sfx_beats if str(s).strip()])
                if isinstance(sfx_beats, list)
                else (1 if str(sfx_beats).strip() else 0)
            )
            spec_blob = " ".join(
                str(sc.get(k, ""))
                for k in ("lighting_props_env", "env_specs", "lighting_specs", "shadow_specs", "visual_prompt")
            ).lower()
            has_measured_specs = bool(
                re.search(r"\b\d{1,3}%", spec_blob)
                and (re.search(r"\b[24]:1\b", spec_blob) or "roughness" in spec_blob or "shadow" in spec_blob)
            )
            if len(cam_motion.split()) >= 2 and sfx_count >= 1 and has_measured_specs:
                tech_ok += 1
            elif not has_measured_specs:
                hg4_issues.append(
                    f"Adegan {idx} wajib menyertakan spesifikasi pencahayaan/bayangan terukur (% kecerahan, rasio 2:1/4:1, atau roughness material)."
                )
            else:
                hg4_issues.append(
                    f"Adegan {idx} kurang arahan camera_motion atau sfx_beats sinkron."
                )

        director_score = (
            int(round(6 * (cue_ok / n_sc)))
            + int(round(6 * (acting_ok / n_sc)))
            + int(round(3 * (tech_ok / n_sc)))
        )
        hard_gate_director = len(hg4_issues) == 0
        if hg4_issues:
            issues.extend(hg4_issues[:5])

        # === HARD GATE #5: CERITA, KESESUAIAN JUDUL/PREMIS, NOVELTY SIDIK JARI, PACING & CASTING SUARA ===
        story_gate_issues = []
        raw_premise = str(script_data.get("premise") or "").strip()
        raw_title = str(script_data.get("title") or "").strip()

        # 5a. Premise vs VO coverage
        premise_keys = extract_content_keywords(raw_premise, max_keywords=8)
        lead_first = ""
        if lead_token:
            lt_parts = [p for p in re.findall(r"[a-z]+", lead_token) if p not in {"pak", "bu", "mbah", "tuan"}]
            lead_first = lt_parts[0] if lt_parts else ""
        if len(premise_keys) >= 2:
            missing_p = [
                k for k in premise_keys
                if not keyword_in_text(k, full_vo)
                and not (k == lead_first and re.search(r"\b(gue|aku)\b", full_vo))
            ]
            matched_p = len(premise_keys) - len(missing_p)
            if len(missing_p) >= 2 and (matched_p < 2 or len(missing_p) >= len(premise_keys) // 2 + 1):
                story_gate_issues.append(
                    f"Gate 5a Premis tidak terwujud di VO: kata kunci {missing_p[:4]} hilang dari isi cerita."
                )

        # 5b. Title vs VO coverage (untuk serial, prioritaskan judul episode setelah ':' bila cukup informatif)
        title_for_keys = re.sub(r"\[SERIES[^\]]*\]", " ", raw_title, flags=re.IGNORECASE)
        title_for_keys = re.sub(r"\s+—\s+(?:POV|Narator|Sudut\s+Pandang).*$", "", title_for_keys, flags=re.IGNORECASE)
        if is_series and ":" in title_for_keys:
            ep_title_part = title_for_keys.rsplit(":", 1)[-1].strip()
            ep_keys = extract_content_keywords(ep_title_part, max_keywords=8)
            title_keys = ep_keys if len(ep_keys) >= 2 else extract_content_keywords(title_for_keys, max_keywords=8)
        else:
            title_keys = extract_content_keywords(title_for_keys, max_keywords=8)
        if len(title_keys) >= 2:
            missing_t = [k for k in title_keys if not keyword_in_text(k, full_vo)]
            matched_t = len(title_keys) - len(missing_t)
            if len(missing_t) >= 2 and (matched_t < 2 or len(missing_t) > matched_t):
                story_gate_issues.append(
                    f"Gate 5b Judul tidak sesuai VO: kata kunci judul {missing_t[:4]} tidak ditemukan di VO."
                )

        # 5c. Skeleton novelty check against recent_fingerprints
        pacing_map = script_data.get("pacing_map") or []
        highlight_map = script_data.get("highlight_map") or {}
        cur_fp = extract_story_fingerprint(full_vo, pacing_map=pacing_map if isinstance(pacing_map, list) else None)
        recent_fps = script_data.get("recent_fingerprints") or []
        cur_title_norm = re.sub(r"\s+", " ", raw_title.lower()).strip()
        cur_sid = str(script_data.get("series_id") or "").strip()
        for prev in recent_fps:
            prev_fp = prev.get("fingerprint") if isinstance(prev, dict) else prev
            if not isinstance(prev_fp, dict):
                continue
            if isinstance(prev, dict):
                prev_title_norm = re.sub(r"\s+", " ", str(prev.get("title") or "").lower()).strip()
                if prev_title_norm and prev_title_norm == cur_title_norm:
                    continue
                prev_sid = str(prev.get("series_id") or "").strip()
                if cur_sid and prev_sid and cur_sid == prev_sid:
                    continue
            sim = fingerprint_similarity(cur_fp, prev_fp)
            if sim >= 0.6:
                prev_label = prev.get("title", "naskah sebelumnya") if isinstance(prev, dict) else "naskah sebelumnya"
                story_gate_issues.append(
                    f"Gate 5c Kerangka cerita mengulang pola lama (similarity {sim:.2f} >= 0.60 dengan '{prev_label}')."
                )
                break

        # 5d. Series Part 1 setup rule
        part_num = int(script_data.get("part_number") or 1)
        if is_series and part_num == 1 and scenes:
            first_vo_clean = strip_speech_markers(scenes[0].get("voiceover", "")).strip().lower()
            if first_vo_clean.startswith("melanjutkan") or "detik tadi" in first_vo_clean:
                story_gate_issues.append(
                    "Gate 5d Adegan 1 Series Part 1 dilarang dibuka dengan 'Melanjutkan detik tadi...'; wajib setup dunia & insiden pemicu."
                )

        # 5e. Pacing & Highlight Map checks
        valid_tempos = {"fast", "moderate", "slow", "pause"}
        if not isinstance(pacing_map, list) or len(pacing_map) < len(scenes):
            story_gate_issues.append("Gate 5e 'pacing_map' kosong atau tidak lengkap untuk semua adegan.")
        else:
            tempos = [str(item.get("tempo", "")).strip().lower() for item in pacing_map if isinstance(item, dict)]
            if len(tempos) < len(scenes) or any(t not in valid_tempos for t in tempos):
                story_gate_issues.append("Gate 5e 'pacing_map' memiliki entry tempo tidak valid atau hilang.")
            else:
                if len(set(tempos)) < 2:
                    story_gate_issues.append(
                        "Gate 5e Tempo datar/monoton: seluruh adegan memakai tempo yang sama (minimal 2 level berbeda)."
                    )
                for run_idx in range(len(tempos) - 2):
                    if tempos[run_idx] == tempos[run_idx + 1] == tempos[run_idx + 2]:
                        story_gate_issues.append(
                            f"Gate 5e Ada 3 adegan berturut-turut dengan tempo identik '{tempos[run_idx]}' (Adegan {run_idx + 1}-{run_idx + 3})."
                        )
                        break

                sh = highlight_map.get("story_highlight") if isinstance(highlight_map, dict) else None
                peak_sid = 0
                if isinstance(sh, dict) and sh.get("scene"):
                    peak_sid = int(sh.get("scene") or 0)
                elif isinstance(sh, str) and sh.strip():
                    m_pk = re.search(r"adegan\s+(\d+)", sh.strip(), flags=re.IGNORECASE)
                    if m_pk:
                        peak_sid = int(m_pk.group(1))
                    else:
                        peak_sid = len(scenes) - 1
                if peak_sid <= 0:
                    story_gate_issues.append("Gate 5e 'highlight_map.story_highlight' wajib diisi tepat 1 klimaks utama.")
                else:
                    for item in pacing_map:
                        item_sid = int(item.get("scene_id") or item.get("scene") or 0)
                        if item_sid == peak_sid and str(item.get("tempo", "")).lower() == "fast":
                            story_gate_issues.append(
                                f"Gate 5e Adegan klimaks (Adegan {peak_sid}) tidak boleh bertempo 'fast'; gunakan 'slow' atau 'pause'."
                            )
                            break

                spotlights = highlight_map.get("spotlights") if isinstance(highlight_map, dict) else None
                if not isinstance(spotlights, list) or not spotlights:
                    story_gate_issues.append("Gate 5e 'highlight_map.spotlights' wajib mencantumkan minimal 1 setup/twist.")
                else:
                    missing_payoff = False
                    for sp in spotlights:
                        if isinstance(sp, dict):
                            if not str(sp.get("payoff", "")).strip():
                                missing_payoff = True
                                break
                        elif isinstance(sp, str):
                            if "payoff" not in sp.lower():
                                missing_payoff = True
                                break
                    if missing_payoff:
                        story_gate_issues.append("Gate 5e Setiap spotlight di 'highlight_map' wajib mencantumkan referensi 'payoff: Adegan X'.")

                pm_sum = sum(float(item.get("est_sec", 0.0) or 0.0) for item in pacing_map if isinstance(item, dict))
                if pm_sum < target_min_dur or pm_sum > target_max_dur:
                    story_gate_issues.append(
                        f"Gate 5e Total estimasi 'pacing_map' ({pm_sum:.1f}s) di luar rentang {target_min_dur:.0f}-{target_max_dur:.0f} detik ({dur_label})."
                    )
                elif abs(pm_sum - est_sec) > 10.0:
                    story_gate_issues.append(
                        f"Gate 5e Estimasi 'pacing_map' ({pm_sum:.1f}s) melenceng > 10s dari durasi speech plan ({est_sec:.1f}s)."
                    )

                # Cek warning jeda vs tempo pause
                has_jeda_cue = any(
                    "[jeda" in str(sc.get("vo_sync_cues", "")).lower() or "[jeda" in str(sc.get("vo_cues", "")).lower()
                    for sc in scenes
                )
                if has_jeda_cue and "pause" not in tempos:
                    issues.append("Peringatan Pacing: VO memiliki tanda [jeda] namun belum ada entry tempo 'pause' di pacing_map.")

        # 5f. Two-way VO speaker & voice_cast consistency
        vo_segments = script_data.get("vo_segments") or []
        voice_cast = script_data.get("voice_cast") or {}
        if isinstance(vo_segments, list) and vo_segments:
            valid_cast_keys = {str(k).strip().lower() for k in voice_cast.keys()} | {"narator"}
            used_speakers = set()
            total_seg_words = 0
            dial_seg_words = 0
            for seg in vo_segments:
                if not isinstance(seg, dict):
                    continue
                spk = str(seg.get("speaker") or "narator").strip().lower()
                used_speakers.add(spk)
                w_cnt = len(strip_speech_markers(str(seg.get("text") or "")).split())
                total_seg_words += w_cnt
                if spk != "narator":
                    dial_seg_words += w_cnt
                if spk not in valid_cast_keys:
                    story_gate_issues.append(
                        f"Gate 5f Pembicara '{spk}' pada vo_segments tidak terdaftar di voice_cast."
                    )
                    break
            non_nar_speakers = [s for s in used_speakers if s != "narator"]
            if len(used_speakers) > 3:
                story_gate_issues.append(
                    f"Gate 5f Terlalu banyak suara berbeda ({len(used_speakers)} > maks 3 pembicara)."
                )
            if total_seg_words > 0 and non_nar_speakers and (dial_seg_words / total_seg_words) > 0.40:
                story_gate_issues.append(
                    f"Gate 5f Porsi dialog tokoh ({dial_seg_words}/{total_seg_words} kata = {dial_seg_words / total_seg_words:.0%}) melebihi batas 40%."
                )

        # === HARD GATE #5g: CHARACTER SHEET LENGKAP, KONSISTEN IDENTIK ANTAR-ADEGAN, BEDA >=4 SUMBU & TANPA TABRAKAN ===
        char_gate_issues = []
        cs_raw = str(script_data.get("character_sheet") or "").strip()
        is_bible_paren = "(" in cs_raw and len(cs_raw.split()) >= 6
        if not cs_raw or (len(cs_raw.split(",")) < 3 and not is_bible_paren):
            char_gate_issues.append(
                "Gate 5g Character Sheet kosong atau kurang lengkap (wajib [Nama], [umur], [rambut], [outfit+warna], [aksesoris/ciri])."
            )
        else:
            cs_low = cs_raw.lower()
            for idx_sc, sc_item in enumerate(scenes, start=1):
                vp_low = str(sc_item.get("visual_prompt") or "").lower()
                if cs_low not in vp_low:
                    char_gate_issues.append(
                        f"Gate 5g Adegan {idx_sc}: blok Character Sheet tidak disalin identik pada visual_prompt."
                    )
                    break

        hm_ref = script_data.get("_history_manager")
        if not isinstance(hm_ref, HistoryManager):
            hm_ref = None
        is_allow_retired = (
            script_data.get("source") == "Vault"
            or (is_series and cur_sid in {"aura_nol_kronik", "aplikasi_pengubah_nasib"})
        )
        rot_issues = validate_character_rotation(
            character_sheet=cs_raw,
            character_profile=script_data.get("character_profile"),
            recent_visual_fps=script_data.get("recent_visual_fingerprints") or [],
            is_series=is_series,
            series_id=cur_sid,
            allow_retired_for_own_series=is_allow_retired,
            history_manager=hm_ref if (script_data.get("check_character_registry") or script_data.get("source") != "Vault") else None,
            character_bible=str(script_data.get("character_bible") or ""),
        )
        for ri in rot_issues:
            char_gate_issues.append(f"Gate 5g {ri}")

        hard_gate_character = len(char_gate_issues) == 0
        if char_gate_issues:
            story_gate_issues.extend(char_gate_issues[:4])

        # === HARD GATE #5h: EKSPRESI, INTONASI, KONOTASI & BATAS AMAN PROSODI VO (§3-§8) ===
        vo_expr_issues = []
        if not isinstance(vo_segments, list) or not vo_segments:
            vo_expr_issues.append("Gate 5h 'vo_segments' kosong — wajib memuat emosi, intensity, intonasi & emphasis.")
        else:
            emos_seq = []
            intens_seq = []
            break_count = 0
            last_spk_rp = {}
            seg_by_sid_i = {}

            for s_idx, seg in enumerate(vo_segments, start=1):
                if not isinstance(seg, dict):
                    vo_expr_issues.append(f"Gate 5h Segmen {s_idx} tidak valid.")
                    break
                sid_seg = int(seg.get("scene_id") or seg.get("scene") or 1)
                spk_seg = str(seg.get("speaker") or "narator").strip().lower()
                emo_seg = str(seg.get("emotion") or "").strip().lower()
                if emo_seg not in VO_EMOTION_RECIPES:
                    vo_expr_issues.append(
                        f"Gate 5h Segmen {s_idx} (Adegan {sid_seg}): emosi '{emo_seg}' bukan dari 12 emosi baku (§3)."
                    )
                    break
                raw_int = seg.get("intensity")
                if raw_int is None:
                    vo_expr_issues.append(f"Gate 5h Segmen {s_idx} (Adegan {sid_seg}): wajib memiliki 'intensity' 0.0-1.0.")
                    break
                try:
                    inten_val = float(raw_int)
                except (ValueError, TypeError):
                    vo_expr_issues.append(f"Gate 5h Segmen {s_idx}: nilai intensity tidak valid.")
                    break
                if not (0.0 <= inten_val <= 1.0):
                    vo_expr_issues.append(f"Gate 5h Segmen {s_idx}: intensity {inten_val} di luar rentang 0.0-1.0.")
                    break

                inton_raw = str(seg.get("intonation") or "").strip().lower()
                if inton_raw not in VO_INTONATION_ALIASES:
                    vo_expr_issues.append(
                        f"Gate 5h Segmen {s_idx} (Adegan {sid_seg}): intonasi '{inton_raw}' belum diisi/baku (§4)."
                    )
                    break
                if normalize_vo_intonation(inton_raw) == "patah di tengah":
                    break_count += 1

                emp = seg.get("emphasis")
                if not isinstance(emp, list) or not [x for x in emp if str(x).strip()]:
                    vo_expr_issues.append(
                        f"Gate 5h Segmen {s_idx} (Adegan {sid_seg}): 'emphasis' 1-3 kata penting wajib diisi."
                    )
                    break

                if seg.get("rate") is not None and str(seg.get("rate")).strip():
                    r_val = _parse_signed_int(str(seg.get("rate")))
                    if not (VO_RATE_MIN <= r_val <= VO_RATE_MAX):
                        vo_expr_issues.append(
                            f"Gate 5h Segmen {s_idx}: rate {r_val:+d}% melewati batas aman {VO_RATE_MIN}%..+{VO_RATE_MAX}% (§5)."
                        )
                        break
                else:
                    r_val = VO_EMOTION_RECIPES[emo_seg]["rate"]

                if seg.get("pitch") is not None and str(seg.get("pitch")).strip():
                    p_val = _parse_signed_int(str(seg.get("pitch")))
                    if not (VO_PITCH_MIN <= p_val <= VO_PITCH_MAX):
                        vo_expr_issues.append(
                            f"Gate 5h Segmen {s_idx}: pitch {p_val:+d}Hz melewati batas aman {VO_PITCH_MIN}Hz..+{VO_PITCH_MAX}Hz (§5)."
                        )
                        break
                else:
                    p_val = VO_EMOTION_RECIPES[emo_seg]["pitch"]

                if spk_seg in last_spk_rp:
                    pr, pp = last_spk_rp[spk_seg]
                    if abs(r_val - pr) > VO_MAX_DELTA_RATE or abs(p_val - pp) > VO_MAX_DELTA_PITCH:
                        vo_expr_issues.append(
                            f"Gate 5h Segmen {s_idx}: lonjakan prosodi berurutan ({abs(r_val - pr)}% / {abs(p_val - pp)}Hz) melebihi batas ±{VO_MAX_DELTA_RATE}% / ±{VO_MAX_DELTA_PITCH}Hz (§5)."
                        )
                        break
                last_spk_rp[spk_seg] = (r_val, p_val)

                emos_seq.append(emo_seg)
                intens_seq.append(inten_val)
                seg_by_sid_i.setdefault(sid_seg, []).append(inten_val)

            if not vo_expr_issues and len(emos_seq) >= 4:
                if break_count > 2:
                    vo_expr_issues.append(f"Gate 5h Intonasi 'patah di tengah' dipakai {break_count}x (maks 2x per video).")
                for w_i in range(len(emos_seq) - 3):
                    win_e = emos_seq[w_i : w_i + 4]
                    win_in = intens_seq[w_i : w_i + 4]
                    if len(set(win_e)) == 1 and (max(win_in) - min(win_in)) < 0.199:
                        vo_expr_issues.append(
                            f"Gate 5h Kesan datar: emosi '{win_e[0]}' dipakai >3 segmen berturut-turut tanpa variasi intensity >= 0.2."
                        )
                        break
                if intens_seq[0] < 0.7:
                    vo_expr_issues.append(f"Gate 5h Hook Adegan 1 wajib intensity >= 0.7 (saat ini {intens_seq[0]}).")

                # Cek klimaks sebagai intensity tertinggi
                hl_peak_sid = len(scenes) - 1
                sh_obj = highlight_map.get("story_highlight") if isinstance(highlight_map, dict) else None
                if isinstance(sh_obj, dict) and sh_obj.get("scene"):
                    hl_peak_sid = int(sh_obj["scene"])
                elif isinstance(sh_obj, str):
                    m_pk = re.search(r"adegan\s+(\d+)", sh_obj, flags=re.IGNORECASE)
                    if m_pk:
                        hl_peak_sid = int(m_pk.group(1))
                peak_vals = seg_by_sid_i.get(hl_peak_sid) or [max(intens_seq)]
                other_vals = [v for k_sid, vals in seg_by_sid_i.items() if k_sid != hl_peak_sid for v in vals]
                if other_vals and max(peak_vals) < max(other_vals):
                    vo_expr_issues.append(
                        f"Gate 5h Adegan klimaks (Adegan {hl_peak_sid}) harus ber-intensity tertinggi (klimaks={max(peak_vals)}, non-klimaks={max(other_vals)})."
                    )

            # Cek variasi ritme panjang kalimat (§6.4) — gaya ringan/non-blokir agar tidak memicu rewrite sendirian
            if not vo_expr_issues and (script_data.get("source") == "AI" or script_data.get("check_vo_rhythm")):
                sent_lens = [
                    len(st.strip().split())
                    for sc_v in scenes
                    for st in re.split(r"[.!?]+", strip_speech_markers(sc_v.get("voiceover", "")))
                    if st.strip()
                ]
                if len(sent_lens) >= 5:
                    flat_3 = sum(
                        1 for r_i in range(len(sent_lens) - 2)
                        if max(sent_lens[r_i : r_i + 3]) - min(sent_lens[r_i : r_i + 3]) <= 1
                    )
                    if flat_3 >= 3:
                        issues.append(
                            "Peringatan gaya: ritme kalimat agak monoton (variasikan panjang-pendek)."
                        )
                        penalty_log.append({"gate": "VO-Ritme", "severity": "minor", "deduction": 2, "reason": "ritme kalimat mirip berturut-turut"})

        hard_gate_vo_expression = len(vo_expr_issues) == 0
        if vo_expr_issues:
            story_gate_issues.extend(vo_expr_issues[:4])

        # === HARD GATE #5i: SUBSCRIBE & RETENSI (§10C & §10E) ===
        retention_issues = []
        early_vo = " ".join(strip_speech_markers(sc.get("voiceover", "")) for sc in scenes[:2]).lower()
        if "subscribe" in early_vo:
            retention_issues.append("Gate 5i CTA 'subscribe' dilarang muncul di 10 detik pertama (Adegan 1-2).")
        sub_count = len(re.findall(r"\bsubscribe\b", full_vo))
        if sub_count > 1:
            retention_issues.append(f"Gate 5i Kata 'subscribe' muncul {sub_count}x (maksimal 1x per video).")

        is_mid_serial = is_series and (series_format in ("per_part", "mini_arc_3")) and (part_num < total_parts)
        if not is_mid_serial:
            end_win_vo = " ".join(strip_speech_markers(sc.get("voiceover", "")) for sc in scenes[-2:]).lower() if scenes else ""
            if "?" not in end_win_vo:
                retention_issues.append("Gate 5i Penutup tidak memuat pertanyaan komentar spesifik ('?').")
            if "gimana menurut kalian" in end_win_vo:
                retention_issues.append("Gate 5i Pertanyaan penutup terlalu generik ('gimana menurut kalian').")
            if not any(tok in end_win_vo for tok in ("jam sepuluh", "pukul sepuluh", "besok")):
                retention_issues.append("Gate 5i Penutup wajib memuat janji besok / pukul sepuluh malam (§10C).")

        eng_pkt = script_data.get("engagement_packet")
        if not isinstance(eng_pkt, dict) or not str(eng_pkt.get("pinned_comment") or "").strip():
            retention_issues.append("Gate 5i Paket engagement (pinned_comment) belum lengkap.")
        else:
            rep = str(eng_pkt.get("first_reply_draft") or "").strip().lower()
            if (not rep) or rep in ("makasih", "terima kasih", "makasih banyak") or (len(rep.split()) < 4):
                retention_issues.append("Gate 5i Draft balasan komentar pertama tidak boleh generik/kosong.")
            descs = eng_pkt.get("description_lines") or []
            if not isinstance(descs, list) or len([d for d in descs if str(d).strip()]) < 2:
                retention_issues.append("Gate 5i Deskripsi wajib 2 baris (janji cerita + janji channel/slot).")
            if not str(eng_pkt.get("ending_screen_text") or "").strip():
                retention_issues.append("Gate 5i Teks layar ending belum diisi.")

        exp_meta = script_data.get("experiment_metadata")
        req_meta_keys = (
            "durasi_target_detik", "jumlah_kata_vo", "hook_kategori",
            "rehook_detik", "ending_type", "motif_berulang", "tokoh_berulang",
        )
        if not isinstance(exp_meta, dict) or any(exp_meta.get(k) in (None, "") for k in req_meta_keys):
            retention_issues.append("Gate 5i Metadata eksperimen (§10C.6) belum lengkap.")

        # === HARD GATE #5j: MINI-ARC 3 PART (§10D) ===
        if is_series and series_format == "mini_arc_3":
            if not isinstance(exp_meta, dict) or not exp_meta.get("arc_id") or exp_meta.get("part") not in (1, 2, 3):
                retention_issues.append("Gate 5j Metadata Mini-Arc wajib mengisi 'arc_id' dan 'part' (1|2|3).")
            raw_t_low = str(script_data.get("title") or "").lower()
            if part_num == 1 and re.search(r"\bpart\s*1\b", raw_t_low):
                retention_issues.append("Gate 5j Judul Part 1 Mini-Arc dilarang memakai label 'Part 1'.")
            if part_num > 1 and scenes:
                s1_low = strip_speech_markers(scenes[0].get("voiceover", "")).lower()
                if "di episode sebelumnya" in s1_low or s1_low.startswith("melanjutkan detik tadi"):
                    retention_issues.append("Gate 5j Recap Part 2/3 harus menyatu dengan hook ('Kemarin...'), bukan 'di episode sebelumnya'.")
            if part_num < 3 and scenes:
                end_low_ma = strip_speech_markers(scenes[-1].get("voiceover", "")).lower()
                if "?" not in end_low_ma or "bersambung" in end_low_ma:
                    retention_issues.append("Gate 5j Cliffhanger Part 1/2 Mini-Arc harus berupa pertanyaan spesifik, bukan 'bersambung'.")
            comp_pkg = script_data.get("mini_arc_compilation")
            if isinstance(comp_pkg, dict):
                retention_issues.extend(self.evaluate_mini_arc_compilation(comp_pkg))

        hard_gate_retention = len(retention_issues) == 0
        if retention_issues:
            story_gate_issues.extend(retention_issues[:4])

        hard_gate_story = len(story_gate_issues) == 0
        if story_gate_issues:
            issues.extend(story_gate_issues[:6])
            for sg_issue in story_gate_issues[:6]:
                penalty_log.append({"gate": "HardGate-Cerita", "severity": "hard", "deduction": 0, "reason": sg_issue})

        raw_total = lang_score + story_score + visual_score + director_score
        # Hard Gate #1: Hanya gagal bahasa MAYOR/KRITIS yang memicu cap <= 68; temuan minor hanya memotong poin Bahasa.
        if not hard_gate_language:
            final_score = min(68, raw_total)
        elif not hard_gate_story:
            final_score = min(69, raw_total)
        elif not hard_gate_visual or not hard_gate_director:
            final_score = min(84, raw_total)
        elif issues:
            # QA rule: jika ada temuan ringan, skor tidak diberi 100 penuh tapi tidak kena cap 68
            final_score = min(94, raw_total)
        else:
            final_score = min(100, max(0, raw_total))

        if script_data.get("source") == "Fallback":
            final_score = min(70, final_score)

        storycraft_rep = self.compute_storycraft_report(script_data)
        for cd_phrase in get_active_cooldown_details():
            if cd_phrase in full_vo and cd_phrase not in f"{raw_title} {raw_premise}".lower():
                issues.append(f"Detail cooldown 14 hari terulang di VO ('{cd_phrase}').")
                break

        passed = (
            final_score >= MIN_QA_PASS_SCORE
            and hard_gate_language
            and hard_gate_tts
            and hard_gate_visual
            and hard_gate_director
            and hard_gate_story
            and hard_gate_character
            and hard_gate_vo_expression
            and hard_gate_retention
        )
        needs_polish = (script_data.get("source") != "Fallback") and (not passed) and (60 <= final_score < MIN_QA_PASS_SCORE)

        return {
            "score": final_score,
            "passed": passed,
            "needs_polish": needs_polish,
            "storycraft": storycraft_rep,
            "hard_gates": {
                "language_ok": hard_gate_language,
                "tts_clean_ok": hard_gate_tts,
                "visual_cinematic_ok": hard_gate_visual,
                "director_acting_ok": hard_gate_director,
                "story_concept_ok": hard_gate_story,
                "character_ok": hard_gate_character,
                "vo_expression_ok": hard_gate_vo_expression,
                "retention_ok": hard_gate_retention,
            },
            "breakdown": {
                "language_pts": lang_score,
                "story_pts": story_score,
                "visual_pts": visual_score,
                "director_pts": director_score,
            },
            "penalty_log": penalty_log,
            "est_duration_sec": est_sec,
            "word_count": words,
            "scene_count": len(scenes),
            "issues": issues,
        }

    def _apply_tts_cleaning(self, script_data: dict) -> dict:
        cleaned_script = dict(script_data)
        story_format = cleaned_script.get("story_format", STANDALONE_FORMAT_POV)
        is_series = bool(cleaned_script.get("is_series"))
        new_scenes = []
        for sc in cleaned_script.get("scenes", []):
            sc_c = dict(sc)
            raw_cued = str(sc_c.get("vo_cues") or sc_c.get("voiceover") or "").strip()
            spoken_base = str(sc_c.get("voiceover") or "").strip() or raw_cued
            vo, _ = clean_text_for_tts(
                strip_speech_markers(spoken_base),
                story_format=story_format,
                is_series=is_series,
            )
            vo = _strip_foreign_leak(vo)
            sc_c["voiceover"] = vo
            if sc_c.get("vo_cues") or ("[" in raw_cued and "]" in raw_cued):
                sc_c["vo_cues"] = raw_cued
            new_scenes.append(sc_c)
        cleaned_script["scenes"] = new_scenes
        if cleaned_script.get("hook_3s"):
            hook_clean, _ = clean_text_for_tts(
                strip_speech_markers(cleaned_script["hook_3s"]),
                story_format=story_format,
                is_series=is_series,
            )
            cleaned_script["hook_3s"] = _strip_foreign_leak(hook_clean)
        return cleaned_script

    def review_and_polish(self, script_data: dict, allow_ai: bool = True, deadline_ts: float = None) -> dict:
        """Audit 4 Hard Gate + auto-rewrite maks 1x (hanya jika skor <60 & sisa budget >90s); 60-74 dikirim label PERLU POLISH."""
        working = self._apply_tts_cleaning(script_data)
        is_compact = self.llm.uses_compact_json()
        run_llm = allow_ai and (working.get("source") == "AI") and (not is_compact)
        report = self.evaluate(working, run_llm_audit=run_llm)

        title = working.get("title", "Naskah")
        story_format = working.get("story_format", STANDALONE_FORMAT_POV)
        print(
            f"   🔍 [Script QA]: '{title}' -> Skor {report['score']}/100 "
            f"(~{report['est_duration_sec']}s, {report['word_count']} kata, {report['scene_count']} adegan | "
            f"Gates B:{'OK' if report['hard_gates']['language_ok'] else 'FAIL'} "
            f"V:{'OK' if report['hard_gates']['visual_cinematic_ok'] else 'FAIL'} "
            f"D:{'OK' if report['hard_gates']['director_acting_ok'] else 'FAIL'} "
            f"S:{'OK' if report['hard_gates'].get('story_concept_ok', True) else 'FAIL'})",
            flush=True,
        )

        if report.get("penalty_log"):
            pen_summary = "; ".join(
                f"[{p['gate']}/{p['severity']}:-{p['deduction']}pt] {p['reason']}"
                for p in report["penalty_log"][:5]
            )
            print(f"   📊 [Penalty Log]: {pen_summary}", flush=True)

        is_series = bool(working.get("is_series"))
        is_narrator = (not is_series) and (story_format == STANDALONE_FORMAT_NARRATOR)

        # Rule #8 timeout: skor 60-74 langsung kirim berlabel PERLU POLISH tanpa rewrite berulang;
        # rewrite maks 1x hanya jika skor < 60 DAN sisa budget naskah > 90 detik
        remaining_budget = (deadline_ts - time.time()) if deadline_ts else 9999.0
        needs_ai_polish = (not report["passed"]) and (report["score"] < 60) and (remaining_budget > QA_REWRITE_MIN_REMAINING_SEC)
        if report.get("needs_polish"):
            print(f"   📝 [Script QA]: Skor {report['score']}/100 (60-74) — lewati rewrite, kirim dengan label PERLU POLISH.", flush=True)
        if needs_ai_polish and allow_ai and working.get("source") != "Fallback" and (not is_compact):
            for rewrite_idx in range(1, min(1, MAX_QA_REWRITES) + 1):
                if deadline_ts and (deadline_ts - time.time()) <= QA_REWRITE_MIN_REMAINING_SEC:
                    print("   ⏱️ [Script QA]: Lewati rewrite QA karena sisa budget naskah <= 90s.", flush=True)
                    break
                issues_str = "; ".join(report["issues"][:6])
                print(
                    f"   🛠️ [Script QA]: Gagal syarat lolos ({report['score']}/100 < {MIN_QA_PASS_SCORE}), "
                    f"auto-rewrite {rewrite_idx}/{MAX_QA_REWRITES} ({issues_str})...",
                    flush=True,
                )
                pov_style_rule = (
                    "Sudut pandang NARATOR ORANG KETIGA ('ia'/'dia'/nama tokoh, DILARANG pakai 'gue'/'aku'/'lu'!)."
                    if is_narrator
                    else "Sudut pandang POV orang pertama santai ('gue', 'lu'), nol singkatan chat ('yang', 'nggak'/'tidak', 'banget')."
                )
                series_rule = (
                    "Ini NASKAH SERIES: pakai Zeigarnik Open Loop & akhiri adegan terakhir dengan visual ultra close-up cliffhanger berdampak tinggi!"
                    if (is_series and working.get("series_format", "per_part") == "per_part")
                    else "Pastikan ending punya plot twist & pertanyaan pancing komentar."
                )
                use_concise_rewrite = self.llm.uses_concise_script_schema()
                if use_concise_rewrite:
                    compact_draft = [
                        {"id": idx_s, "vo": strip_speech_markers(s.get("voiceover", ""))}
                        for idx_s, s in enumerate(working.get("scenes", []), start=1)
                    ]
                    polish_prompt = (
                        f"Perbaiki naskah ini agar LOLOS QA (skor >=90): {issues_str}\n"
                        f"Judul: {title} | Premis: {working.get('premise', '')}\n"
                        f"Draf VO: {compact_draft}\n"
                        f"Syarat: {pov_style_rule} {series_rule} Jumlah adegan minimal {max(9, len(compact_draft))}, 12-17 kata/adegan ID alami (nol typo/asing), `[jeda 0.45s]` sebelum kejutan, "
                        "penuhi kata kunci judul & premis.\n"
                        "JSON saja:\n"
                        "{\"mood_preset\":\"misteri_malam\",\"hook_3s\":\"...\",\"scenes\":[{\"id\":1,\"voiceover\":\"...\"}]}"
                    )
                    polished = self.llm.call_json(
                        polish_prompt,
                        system_role="Indonesian script doctor fixing QA issues in valid JSON only.",
                        task="scriptwriter",
                        deadline_ts=deadline_ts,
                    )
                else:
                    expr_list = ", ".join(EXPRESSION_DICTIONARY.keys())
                    polish_prompt = (
                        f"Tulis ulang dan perbaiki naskah video pendek berikut agar LOLOS semua 4 Hard Gate QA (target skor >= 92/100):\n"
                        f"Temuan Masalah QA: {issues_str}\n"
                        f"Judul: {title}\n"
                        f"Preset Mood: {working.get('mood_preset', 'misteri_malam')}\n"
                        f"Character Sheet: {working.get('character_sheet', '')}\n"
                        f"Konsep Visual: {working.get('visual_concept', '')}\n"
                        f"Roadmap Saat Ini: {working.get('story_blueprint', {})}\n"
                        f"Draf saat ini (JSON): {working.get('scenes', [])}\n\n"
                        "ATURAN MUTLAK KEJELASAN CERITA, BLUEPRINT SUTRADARA 5-LAPIS & SINEMATOGRAFI TERUKUR:\n"
                        f"1. Total 11-13 adegan, masing-masing VO bersih 12-18 kata Bahasa Indonesia 100% alami (NO typo, NO kata asing/gibberish, NO singkatan chat) dengan kedalaman sensorik, subteks emosional, dan `[jeda 0.45s]` sebelum fakta kejutan. {pov_style_rule} Durasi total target 1:20-1:50.\n"
                        "2. KEJELASAN OBJEKTIF, PETUNJUK TWIST & ANTI PLOT-HOLE: Buat 'story_blueprint' berisi 'protagonist_profile' ('want', 'fear', 'stakes'), 'ending_secret' ('secret', minimal 2 'planted_clues'), 'scene_causal_chain', 'main_objective', 'central_mystery', & 4 'plot_progression'. Setiap info wajib jelas sumbernya; tokoh bernama harus berfungsi; hubungan penting dikenalkan maksimal Adegan 4; emosi lewat pilihan/tindakan.\n"
                        f"3. Field 'vo_cues' wajib menyisipkan 1 tag kamus ekspresi ([EXPR: {expr_list}]) + MINIMAL 2 inline [CUE] berisi aksi spesifik & kalimat utuh, serta `[jeda 0.35s]`/`...` pada setiap pergantian gerakan fisik dalam 1 adegan. Field 'voiceover' HARUS 100% bersih TANPA tanda kurung siku [...] dan TANPA kalimat terpotong/sisa template.\n"
                        "4. Field 'acting_beats' WAJIB disusun 1-to-1 MENGIKUTI JUMLAH GERAKAN DI VO (2, 3, atau 4 gerak spesifik: bahu putar 15-25 derajat pose 3/4 + detail mata/pupil/alis/bibir/tangan + durasi bicara + `+HOLD/DELAY VO 0.XXs` menyamai jeda VO).\n"
                        "5. Pilih shot, ekspresi, & SFX SESUAI KEJADIAN (tidak wajib bervariasi), two-shot HANYA jika dua subjek. Wajib isi 'camera_shot', 'camera_angle', 'camera_lens', 'camera_motion', 'env_specs', 'lighting_specs', 'shadow_specs', 'lighting_props_env', 'sfx_beats', dan 'transition_cut'.\n"
                        "6. Setiap 'visual_prompt' disusun HANYA dari lokasi, waktu, cuaca, tokoh, & properti adegan itu (jangan bawa detail adegan lain), 100% BAHASA INGGRIS (NO hex #RRGGBB!) + '3D stylized cinematic animation, vertical 9:16 portrait video'.\n"
                        f"7. {series_rule}\n"
                        "Kembalikan HANYA JSON object dengan key 'mood_preset', 'hook_3s', 'visual_concept', 'story_blueprint', 'scenes'."
                    )
                    polished = self.llm.call_json(
                        polish_prompt,
                        system_role="You are a strict director-level script doctor fixing Indonesian VO glitches, tightening narrative objective and causal plot clarity, enforcing measurable 60-30-10 cinematography + 5-layer animation acting/cue blueprints, and upgrading visual prompts to 100% English 3D cinema prompts. Valid JSON only.",
                        task="scriptwriter",
                    )
                if not polished or not isinstance(polished.get("scenes"), list) or len(polished["scenes"]) < 8:
                    continue

                char_sheet = working.get("character_sheet", "an expressive young Indonesian protagonist")
                lead_name = char_sheet.split(",")[0].strip().lower()
                orig_scenes = working.get("scenes", [])
                updated_scenes = []
                for idx, sc in enumerate(polished["scenes"][:15], start=1):
                    orig_sc = orig_scenes[idx - 1] if idx - 1 < len(orig_scenes) else (orig_scenes[-1] if orig_scenes else {})
                    vo_cues_val = str(sc.get("vo_cues") or "").strip()
                    vo_raw = str(sc.get("voiceover") or sc.get("vo") or "").strip()
                    if not vo_cues_val and "[" in vo_raw and "]" in vo_raw:
                        vo_cues_val = vo_raw
                    vo_clean = strip_speech_markers(vo_raw or vo_cues_val) or strip_speech_markers(orig_sc.get("voiceover", ""))

                    vp = str(sc.get("visual_prompt", "")).strip() or str(orig_sc.get("visual_prompt", "")).strip()
                    if lead_name and vp and lead_name not in vp.lower():
                        vp = f"{char_sheet}, {vp}"
                    sc_obj = {"scene_id": idx, "voiceover": vo_clean, "visual_prompt": vp}
                    if vo_cues_val:
                        sc_obj["vo_cues"] = vo_cues_val
                    for key in (
                        "acting_beats",
                        "sync_timeline",
                        "vo_sync_cues",
                        "inter_pause_after",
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
                        val = sc.get(key) if sc.get(key) else orig_sc.get(key)
                        if val:
                            sc_obj[key] = val
                    if sc.get("tone"):
                        sc_obj["tone"] = str(sc["tone"]).strip().lower()
                    elif orig_sc.get("tone"):
                        sc_obj["tone"] = orig_sc["tone"]
                    if sc.get("context_shift") is not None:
                        sc_obj["context_shift"] = bool(sc["context_shift"])
                    elif "context_shift" in orig_sc:
                        sc_obj["context_shift"] = bool(orig_sc["context_shift"])
                    updated_scenes.append(sc_obj)

                candidate = dict(working)
                candidate["scenes"] = updated_scenes
                if isinstance(polished.get("story_blueprint"), dict):
                    bp_new = polished["story_blueprint"]
                    bp_old = working.get("story_blueprint") or {}
                    merged_bp = {
                        "main_objective": bp_new.get("main_objective") or bp_old.get("main_objective", ""),
                        "central_mystery": bp_new.get("central_mystery") or bp_old.get("central_mystery", ""),
                        "plot_progression": bp_new.get("plot_progression") or bp_old.get("plot_progression", []),
                    }
                    for opt_bp in ("protagonist_profile", "ending_secret", "scene_causal_chain", "lingering_anomaly"):
                        if bp_new.get(opt_bp) or bp_old.get(opt_bp):
                            merged_bp[opt_bp] = bp_new.get(opt_bp) or bp_old.get(opt_bp)
                    candidate["story_blueprint"] = merged_bp
                if polished.get("mood_preset") in MOOD_PRESETS:
                    candidate["mood_preset"] = polished["mood_preset"]
                if polished.get("hook_3s"):
                    candidate["hook_3s"] = polished["hook_3s"]
                if polished.get("visual_concept"):
                    candidate["visual_concept"] = polished["visual_concept"]

                candidate = self._apply_tts_cleaning(candidate)
                new_report = self.evaluate(candidate, run_llm_audit=run_llm)
                if new_report["score"] >= report["score"] or new_report["passed"]:
                    working = candidate
                    report = new_report
                    print(
                        f"   ✅ [Script QA]: Auto-rewrite {rewrite_idx} -> Skor {report['score']}/100 "
                        f"(Passed={report['passed']})",
                        flush=True,
                    )
                if report["passed"] and (working.get("source") != "AI" or report["score"] >= 92):
                    break

        working = self._apply_tts_cleaning(working)
        working = apply_planned_sync_timeline(
            working,
            voice_override=working.get("voice_preset", "auto"),
        )
        if not working.get("hook_3s") and working.get("scenes"):
            working["hook_3s"] = working["scenes"][0].get("voiceover", "")
        if not working.get("visual_concept"):
            working["visual_concept"] = (
                f"Karakter utama konsisten ({working.get('character_sheet', 'anak muda Indonesia')}), "
                "rasio 9:16 vertikal dengan pencahayaan sinematik dinamis."
            )

        if isinstance(working.get("experiment_metadata"), dict):
            working["experiment_metadata"]["jumlah_kata_vo"] = sum(
                len(strip_speech_markers(sc.get("voiceover", "")).split())
                for sc in working.get("scenes", [])
            )

        final_report = self.evaluate(
            working,
            run_llm_audit=(allow_ai and working.get("source") == "AI" and (not is_compact)),
        )
        working["qa_report"] = final_report
        return working

    def evaluate_mini_arc_compilation(self, comp: dict) -> list:
        """Audit kelengkapan paket kompilasi long-form Mini-Arc (§10D Gate 5j)."""
        comp_issues = []
        if not isinstance(comp, dict) or not comp:
            return ["Gate 5j Paket kompilasi Mini-Arc kosong."]
        lt = str(comp.get("longform_title") or "").strip()
        if not lt or "gabungan" in lt.lower():
            comp_issues.append("Gate 5j Judul long-form kompilasi tidak boleh kosong atau memakai kata 'Gabungan'.")
        bridges = comp.get("bridges") or []
        if not isinstance(bridges, list) or len(bridges) < 2 or any(not str(b.get("vo") or "").strip() for b in bridges[:2] if isinstance(b, dict)):
            comp_issues.append("Gate 5j Paket kompilasi wajib memiliki 2 Bridge VO antarpart (5-8 detik).")
        chapters = comp.get("chapters") or []
        if not isinstance(chapters, list) or len(chapters) < 3:
            comp_issues.append("Gate 5j Paket kompilasi wajib memiliki 3 chapter timestamp (Part 1/2/3).")
        if not str(comp.get("description") or "").strip():
            comp_issues.append("Gate 5j Deskripsi long-form kompilasi wajib diisi.")
        th = comp.get("thumbnail_16_9") or {}
        ov_txt = str(th.get("overlay_text") or "").strip() if isinstance(th, dict) else ""
        if not ov_txt or len(ov_txt.split()) > 4:
            comp_issues.append("Gate 5j Brief thumbnail horizontal 16:9 wajib punya teks <= 4 kata.")
        return comp_issues
