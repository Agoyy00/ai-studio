import re
from agents.history_manager import extract_character_names_from_bible
from agents.voiceover import (
    VO_EMOTION_RECIPES,
    _segment_scene_text,
    compute_segment_prosody,
    normalize_vo_intonation,
    strip_speech_markers,
)

_EMOTION_SYNONYM_MAP = {
    "curiga": "waspada",
    "hati-hati": "waspada",
    "cemas": "waspada",
    "khawatir": "waspada",
    "fokus": "tegang",
    "serius": "tegang",
    "panik": "tegang",
    "genting": "tegang",
    "terkejut": "kaget",
    "realisasi": "kaget",
    "tersadar": "kaget",
    "kejut": "kaget",
    "shock": "kaget",
    "bingung": "penasaran",
    "reflektif": "lega",
    "puas": "lega",
    "narration": "netral",
    "dialogue": "netral",
    "tenang": "netral",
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


