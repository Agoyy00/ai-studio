import asyncio
import os
import re
import shutil
import subprocess
import time
import wave

try:
    import edge_tts
    from edge_tts import exceptions as _edge_tts_exc
    _EDGE_TTS_ERRORS = (OSError, RuntimeError, TimeoutError, ValueError, _edge_tts_exc.EdgeTTSException)
except ImportError:
    edge_tts = None
    _EDGE_TTS_ERRORS = (OSError, RuntimeError, TimeoutError, ValueError)

from config import (
    AUDIO_DIR,
    EXPRESSION_DICTIONARY,
    PAUSE_ACTION_BEAT,
    PAUSE_BEFORE_TWIST,
    PAUSE_CLAUSE_BREATH,
    PAUSE_COLON_REVEAL,
    PAUSE_CONTRAST_CLAUSE,
    PAUSE_CONTEXT_SHIFT,
    PAUSE_DIALOGUE_CUE,
    PAUSE_ELLIPSIS_HOLD,
    PAUSE_FAST_ACTION,
    PAUSE_HOOK_TO_STORY,
    PAUSE_QUESTION_END,
    PAUSE_SENTENCE_END,
    SCENE_PAUSE_SECONDS,
    STANDALONE_FORMAT_POV,
    TONE_PROFILES,
    VOICE_PRESETS,
)

_SEQUENTIAL_ACTION_VERBS = (
    "bangun", "berdiri", "duduk", "jongkok", "terbangun", "terjatuh", "tersentak",
    "merapikan", "melambaikan", "melesat", "berlari", "melangkah", "mengambil",
    "membuka", "menutup", "menoleh", "melirik", "menekan", "mencengkeram",
    "mendorong", "membanting", "menyerahkan", "memegang", "menyodorkan",
    "menunjuk", "mengangkat", "mundur", "maju", "memeluk", "mengintip",
    "menarik", "melempar", "menggeser", "membungkuk", "menggeleng", "mengangguk",
    "menyambar", "mengunci", "menyalakan", "memutar", "mengamati", "memeriksa",
)

_INTRO_FRAMING_CUES = (
    "selama ", "di ", "pas ", "saat ", "ketika ", "waktu ", "sejak ",
    "setelah ", "sebelum ", "walaupun ", "meski ", "tanpa ", "dengan ",
    "karena ", "sebab ", "akibat ", "demi ", "menganggap ", "alih-alih ",
    "menurut ", "padahal ", "sementara ", "sejujurnya ", "jujur ",
    "awalnya ", "masalahnya ", "lebih ", "tepat ", "sesuai ", "memikirkan ",
    "begitu ", "saking ", "menjelang ",
)


_CONTEXT_OPENERS = (
    "keesokan", "besok", "hari berikutnya", "malam ini", "pagi itu", "pagi ini",
    "sore itu", "sore ini", "siang itu", "siang tadi", "tengah malam", "beberapa",
    "sepuluh tahun", "tujuh tahun", "lima tahun", "empat puluh tahun", "dua puluh tahun",
    "sejak", "namun", "tapi", "tetapi", "masalahnya", "puncaknya", "anehnya",
    "ternyata", "sementara", "di balik", "pada akhirnya", "detik berikutnya",
    "menit berikutnya", "sekarang", "akibatnya", "lebih gilanya", "tak lama",
    "lebih seremnya", "tetapi tepat", "namun baru",
)

_CONTRAST_CONJUNCTIONS = (
    "tapi", "namun", "tetapi", "padahal", "sedangkan", "sementara",
    "ternyata", "tiba-tiba", "mendadak", "hingga", "sampai", "sehingga",
)


def strip_speech_markers(text: str) -> str:
    """Hilangkan seluruh tag aksi/jeda/ekspresi [CUE ...], [EXPR: ...], [jeda] agar Edge-TTS & subtitle 100% bersih."""
    cleaned = re.sub(r"\[.*?\]", " ", str(text or ""))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = re.sub(r"\s+([.,!?;:])", r"\1", cleaned)
    return cleaned


_TTS_ACRONYM_MAP = {
    "CEO": "si i o",
    "HRD": "ha er de",
    "GPS": "ji pi es",
    "SOS": "es o es",
    "CCTV": "si si ti vi",
    "KTP": "ka te pe",
    "AI": "e ai",
    "HP": "ha pe",
    "RT": "er te",
    "AC": "a se",
}

_TTS_LOANWORD_PHONETICS = {
    "red flag": "red fleg",
    "blind spot": "blain spot",
    "overthinking": "ofertingking",
    "screenshot": "skrinshot",
    "smartphone": "smartfon",
    "uninstall": "aninstol",
    "flashback": "flesbek",
    "subscribe": "sabskraib",
    "pembully": "pembuli",
    "timeline": "taimlain",
    "cashback": "kesbek",
    "username": "yusernem",
    "password": "paswerd",
    "download": "daunlod",
    "ghosting": "gosting",
    "scanner": "skener",
    "di-scan": "di sken",
    "nge-lag": "ngeleg",
    "upgrade": "apgred",
    "earphone": "irfon",
    "charger": "carjer",
    "healing": "hiling",
    "weekend": "wiken",
    "slider": "slaider",
    "season": "sisen",
    "server": "serfer",
    "update": "apdet",
    "upload": "aplod",
    "unlock": "anlok",
    "freeze": "fris",
    "backup": "bekap",
    "screen": "skrin",
    "switch": "swic",
    "glitch": "glic",
    "replay": "riplei",
    "player": "pleyer",
    "cringe": "krinj",
    "follow": "folou",
    "bully": "buli",
    "prank": "preng",
    "reset": "riset",
    "error": "erer",
    "timer": "taimer",
    "chill": "cil",
    "shock": "syok",
    "twist": "twis",
    "cheat": "cit",
    "scan": "sken",
    "undo": "ando",
    "clue": "klu",
    "loop": "lup",
    "mute": "myut",
    "lock": "lok",
    "deal": "dil",
    "fake": "fek",
    "real": "ril",
    "file": "fail",
    "game": "gem",
    "rank": "rengk",
    "score": "skor",
    "cash": "kes",
    "chat": "cet",
    "wifi": "waifai",
}

_TTS_ACRONYM_RE = re.compile(r"\b(" + "|".join(re.escape(k) for k in _TTS_ACRONYM_MAP) + r")\b")

_TTS_DIFFICULT_WORDS = {
    "geraham": "gigi belakang",
    "skizofrenia": "gangguan realitas",
    "klaustrofobia": "ketakutan ruang sempit",
    "ekstrakurikuler": "kegiatan sekolah",
    "mengimplementasikan": "menerapkan",
    "sinkronisasi": "penyelarasan",
}

_TTS_ONES = ("nol", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan")


def _indonesian_number_to_words(n: int) -> str:
    """Konversi bilangan bulat 0..999.999.999 ke pelafalan kata Bahasa Indonesia untuk TTS."""
    if n < 0:
        return f"minus {_indonesian_number_to_words(-n)}"
    if n < 10:
        return _TTS_ONES[n]
    if n == 10:
        return "sepuluh"
    if n == 11:
        return "sebelas"
    if n < 20:
        return f"{_TTS_ONES[n - 10]} belas"
    if n < 100:
        tens, rem = divmod(n, 10)
        return f"{_TTS_ONES[tens]} puluh" + (f" {_indonesian_number_to_words(rem)}" if rem else "")
    if n < 200:
        rem = n - 100
        return "seratus" + (f" {_indonesian_number_to_words(rem)}" if rem else "")
    if n < 1000:
        hundreds, rem = divmod(n, 100)
        return f"{_TTS_ONES[hundreds]} ratus" + (f" {_indonesian_number_to_words(rem)}" if rem else "")
    if n < 2000:
        rem = n - 1000
        return "seribu" + (f" {_indonesian_number_to_words(rem)}" if rem else "")
    if n < 1_000_000:
        thousands, rem = divmod(n, 1000)
        return f"{_indonesian_number_to_words(thousands)} ribu" + (f" {_indonesian_number_to_words(rem)}" if rem else "")
    if n < 1_000_000_000:
        millions, rem = divmod(n, 1_000_000)
        return f"{_indonesian_number_to_words(millions)} juta" + (f" {_indonesian_number_to_words(rem)}" if rem else "")
    return str(n)


def _convert_numbers_for_tts(text: str) -> str:
    """Ubah jam & angka numerik ('22.00', '5.000', '7') ke pelafalan kata penuh untuk Edge-TTS."""
    out = re.sub(
        r"\b(?:jam|pukul)\s*22[:.]00(?:\s*WIB)?\b",
        "jam sepuluh malam",
        text,
        flags=re.IGNORECASE,
    )
    out = re.sub(r"\b22[:.]00(?:\s*WIB)?\b", "jam sepuluh malam", out, flags=re.IGNORECASE)

    def _rep_clock(m):
        hh, mm = int(m.group(1)), int(m.group(2))
        if mm == 0:
            return f"pukul {_indonesian_number_to_words(hh)}"
        return f"pukul {_indonesian_number_to_words(hh)} lewat {_indonesian_number_to_words(mm)}"

    out = re.sub(r"\b(?:jam|pukul)\s*(\d{1,2})[:.](\d{2})(?:\s*WIB)?\b", _rep_clock, out, flags=re.IGNORECASE)

    def _rep_thousands(m):
        raw_num = m.group(0).replace(".", "")
        try:
            val = int(raw_num)
            return _indonesian_number_to_words(val)
        except ValueError:
            return m.group(0)

    out = re.sub(r"\b\d{1,3}(?:\.\d{3})+\b", _rep_thousands, out)

    def _rep_plain_int(m):
        try:
            val = int(m.group(0))
            if val <= 999999:
                return _indonesian_number_to_words(val)
        except ValueError:
            pass
        return m.group(0)

    out = re.sub(r"\b\d+\b", _rep_plain_int, out)
    return out


_TTS_LOANWORD_RE = re.compile(
    r"\b("
    + "|".join(sorted((re.escape(k) for k in _TTS_LOANWORD_PHONETICS), key=len, reverse=True))
    + r")(nya|ku|mu)?\b",
    flags=re.IGNORECASE,
)


def format_tts_speech_pronunciation(text: str) -> str:
    """Sesuaikan kata sulit, angka ke kata, & ejaan fonetik asing agar Edge-TTS Indonesia melafalkan natural."""
    out = strip_speech_markers(re.sub(r"[\r\n\t]+", " ", str(text or "")))
    if not out:
        return ""
    for hard_w, easy_w in _TTS_DIFFICULT_WORDS.items():
        out = re.sub(rf"\b{re.escape(hard_w)}\b", easy_w, out, flags=re.IGNORECASE)
    out = _convert_numbers_for_tts(out)
    out = _TTS_ACRONYM_RE.sub(lambda m: _TTS_ACRONYM_MAP.get(m.group(1), m.group(0)), out)

    def _rep_loan(match):
        word = match.group(1).lower()
        suffix = match.group(2) or ""
        phon = _TTS_LOANWORD_PHONETICS.get(word, word)
        return phon + suffix.lower()

    out = _TTS_LOANWORD_RE.sub(_rep_loan, out)
    return re.sub(r"\s+", " ", out).strip()


def _extract_expr_tone_hint(text: str) -> str:
    """Ambil petunjuk intonasi dari tag [EXPR: ...] pertama bila tersedia."""
    m = re.search(r"EXPR:\s*([A-Z_]+)", str(text or ""), flags=re.IGNORECASE)
    if m:
        key = m.group(1).upper()
        if key in EXPRESSION_DICTIONARY:
            return EXPRESSION_DICTIONARY[key]["tone_hint"]
    return ""


def _fmt_timestamp_dec(sec: float) -> str:
    sec = max(0.0, float(sec))
    mins = int(sec // 60)
    rem = sec - mins * 60
    return f"{mins:02d}:{rem:04.1f}"


def _clean_beat_text(beat_str: str) -> str:
    txt = str(beat_str or "").strip()
    txt = re.sub(r"\s*\[\+?(?:HOLD/)?DELAY[^\]]*\]", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"^Beat\s*\d+\s*(?:\([^)]+\))?\s*:\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r"^Gerak\s*\d+\s*(?:\([^)]+\))?\s*(?:\[[^\]]+\]\s*)?:\s*", "", txt, flags=re.IGNORECASE)
    txt = re.sub(r'^(?:Selaras\s+VO\s+"[^"]*"\s*->\s*)+', "", txt, flags=re.IGNORECASE)
    return txt.strip()


def _format_vo_sync_line(timeline: list, inter_pause_after: float = 0.0) -> str:
    """Bangun string VO bertanda waktu bicara + jeda/delay tepat menyamai timeline audio."""
    parts = []
    for item in timeline:
        s_t = _fmt_timestamp_dec(item["speak_start"])
        e_t = _fmt_timestamp_dec(item["speak_end"])
        parts.append(f"[{s_t}–{e_t}] {item['vo_text']}")
        d_after = float(item.get("delay_after", 0.0))
        if d_after >= 0.05 and item["beat_index"] < len(timeline):
            parts.append(f"[HOLD/DELAY {d_after:.2f}s]")
    if inter_pause_after >= 0.05 and timeline:
        parts.append(f"[DELAY ANTAR-ADEGAN {inter_pause_after:.2f}s]")
    return " ".join(parts).strip()


def build_scene_sync_timeline(
    seg_timings: list,
    acting_beats: list = None,
    inter_pause_after: float = 0.0,
) -> tuple:
    """Bangun timeline sinkronisasi gerak <-> VO per ketukan beserta durasi hold/delay video."""
    if not seg_timings:
        return [], ""

    scene_start = float(seg_timings[0].get("speak_start", 0.0))
    raw_beats = list(acting_beats or [])
    n_segs = len(seg_timings)
    timeline = []

    for idx, seg in enumerate(seg_timings):
        is_last = idx == n_segs - 1
        speak_s = float(seg.get("speak_start", scene_start))
        speak_dur = max(0.2, float(seg.get("speak_dur", 0.8)))
        speak_e = float(seg.get("speak_end", speak_s + speak_dur))
        d_after = float(inter_pause_after if is_last else seg.get("pause_after", 0.0))
        d_after = max(0.0, d_after)
        delay_e = speak_e + d_after

        visual_desc = ""
        if raw_beats:
            if len(raw_beats) >= n_segs:
                visual_desc = _clean_beat_text(raw_beats[idx])
            else:
                mapped_i = min(len(raw_beats) - 1, int(idx * len(raw_beats) / max(1, n_segs)))
                visual_desc = _clean_beat_text(raw_beats[mapped_i])
        if not visual_desc:
            visual_desc = f"Gerakan & ekspresi selaras ketukan kalimat: \"{seg.get('text', '')}\""

        if is_last and d_after >= 0.05:
            delay_dir = (
                f"HOLD/TRANSISI akhir {d_after:.2f}s ({_fmt_timestamp_dec(speak_e)}–{_fmt_timestamp_dec(delay_e)}) "
                "tepat menyamai jeda hening VO menuju adegan berikutnya."
            )
        elif d_after >= 0.05:
            delay_dir = (
                f"HOLD pose & ekspresi {d_after:.2f}s ({_fmt_timestamp_dec(speak_e)}–{_fmt_timestamp_dec(delay_e)}) "
                "tepat menyamai jeda VO sebelum gerakan berikutnya mulai."
            )
        else:
            delay_dir = "Lanjut mulus ke ketukan gerakan berikutnya tanpa jeda berhenti."

        timeline.append({
            "beat_index": idx + 1,
            "vo_text": str(seg.get("text", "")).strip(),
            "tone": str(seg.get("tone", "narration")),
            "speak_start": round(speak_s, 2),
            "speak_end": round(speak_e, 2),
            "speak_dur": round(speak_dur, 2),
            "delay_after": round(d_after, 2),
            "delay_end": round(delay_e, 2),
            "rel_start": round(max(0.0, speak_s - scene_start), 2),
            "rel_end": round(max(0.0, delay_e - scene_start), 2),
            "visual_action": visual_desc,
            "delay_direction": delay_dir,
        })

    vo_sync_line = _format_vo_sync_line(timeline, inter_pause_after=inter_pause_after)
    return timeline, vo_sync_line


def resync_director_timestamps(
    scene_dict: dict,
    scene_start: float,
    scene_dur: float,
    seg_timings: list = None,
    inter_pause_after: float = 0.0,
) -> dict:
    """Sinkronkan penanda waktu acting_beats, sync_timeline, dan sfx_beats ke timestamp real MP3."""
    dur = max(1.0, float(scene_dur))
    raw_acting = scene_dict.get("acting_beats") or []

    timeline = None
    vo_sync_line = ""
    if isinstance(seg_timings, list) and seg_timings:
        timeline, vo_sync_line = build_scene_sync_timeline(
            seg_timings,
            acting_beats=raw_acting,
            inter_pause_after=inter_pause_after,
        )
        scene_dict["sync_timeline"] = timeline
        scene_dict["vo_sync_cues"] = vo_sync_line
        scene_dict["inter_pause_after"] = round(float(inter_pause_after), 2)

    if timeline:
        synced_acting = []
        n_segs = len(timeline)
        if isinstance(raw_acting, list) and len(raw_acting) >= 2 and n_segs == 1:
            # 1 segmen ucapan tetap dibagi >= 2 visual beat mikro + info jeda transisi akhir
            n_b = len(raw_acting)
            for idx, item in enumerate(raw_acting):
                rel_s = round((idx / float(n_b)) * dur, 1)
                rel_e = round(((idx + 1) / float(n_b)) * dur, 1)
                txt = re.sub(r"\s*\[\+?(?:HOLD/)?DELAY[^\]]*\]", "", str(item)).strip()
                txt = re.sub(
                    r"\(\s*\d+(?:\.\d+)?s\s*[-–]\s*(?:\d+(?:\.\d+)?s|end)\s*\)",
                    f"({rel_s:.1f}s–{rel_e:.1f}s)",
                    txt,
                    count=1,
                )
                d_end = float(inter_pause_after or 0.0)
                if idx == n_b - 1 and d_end >= 0.05:
                    txt = f"{txt} [+DELAY transisi VO {d_end:.2f}s]"
                synced_acting.append(txt)
        elif isinstance(raw_acting, list) and len(raw_acting) >= n_segs and n_segs >= 2:
            for idx, item in enumerate(raw_acting):
                t_item = timeline[min(idx, n_segs - 1)]
                rel_s = t_item["rel_start"]
                rel_speak_e = round(rel_s + t_item["speak_dur"], 1)
                txt = re.sub(r"\s*\[\+?(?:HOLD/)?DELAY[^\]]*\]", "", str(item)).strip()
                txt = re.sub(
                    r"\(\s*\d+(?:\.\d+)?s\s*[-–]\s*(?:\d+(?:\.\d+)?s|end)\s*\)",
                    f"({rel_s:.1f}s–{rel_speak_e:.1f}s)",
                    txt,
                    count=1,
                )
                d_sec = float(t_item["delay_after"])
                if d_sec >= 0.05 and idx < n_segs - 1:
                    txt = f"{txt} [+HOLD/DELAY VO {d_sec:.2f}s -> {t_item['rel_end']:.1f}s]"
                elif idx == n_segs - 1 and d_sec >= 0.05:
                    txt = f"{txt} [+DELAY transisi VO {d_sec:.2f}s]"
                synced_acting.append(txt)
        else:
            # Bangun 1 beat per segmen/gerakan VO + pertahankan detail anatomi dari raw_acting
            base_anatomy = _clean_beat_text(raw_acting[0]) if raw_acting else "Bahu berputar 15-25 derajat (pose 3/4), mata fokus mengikuti aksi."
            end_anatomy = _clean_beat_text(raw_acting[-1]) if len(raw_acting) > 1 else base_anatomy
            for idx, t_item in enumerate(timeline):
                rel_s = t_item["rel_start"]
                rel_speak_e = round(rel_s + t_item["speak_dur"], 1)
                d_sec = float(t_item["delay_after"])
                is_last = idx == n_segs - 1
                anat = end_anatomy if (is_last and idx > 0) else base_anatomy
                delay_note = (
                    f" [+HOLD/DELAY VO {d_sec:.2f}s tahan pose hingga {t_item['rel_end']:.1f}s]"
                    if d_sec >= 0.05 and not is_last
                    else (f" [+DELAY transisi VO {d_sec:.2f}s]" if d_sec >= 0.05 else "")
                )
                synced_acting.append(
                    f"Gerak {idx + 1} ({rel_s:.1f}s–{rel_speak_e:.1f}s): Selaras VO \"{t_item['vo_text']}\" -> {anat}{delay_note}"
                )
        scene_dict["acting_beats"] = synced_acting
    elif isinstance(raw_acting, list) and raw_acting:
        synced_acting = []
        n = len(raw_acting)
        for i, item in enumerate(raw_acting):
            rel_s = round((i / float(n)) * dur, 1)
            rel_e = round(((i + 1) / float(n)) * dur, 1)
            txt = str(item)
            txt = re.sub(
                r"\(\s*\d+(?:\.\d+)?s\s*[-–]\s*(?:\d+(?:\.\d+)?s|end)\s*\)",
                f"({rel_s:.1f}s–{rel_e:.1f}s)",
                txt,
                count=1,
            )
            synced_acting.append(txt)
        scene_dict["acting_beats"] = synced_acting

    raw_sfx = scene_dict.get("_sfx_template") or scene_dict.get("sfx_beats")
    if isinstance(raw_sfx, list) and raw_sfx:
        if any(isinstance(x, dict) or str(x).startswith("[rel:") for x in raw_sfx):
            scene_dict["_sfx_template"] = list(raw_sfx)
        synced_sfx = []
        n = len(raw_sfx)
        for i, item in enumerate(raw_sfx):
            if isinstance(item, dict):
                offset = float(item.get("rel_sec", (i + 0.15) / max(1.2, n) * dur))
                offset = max(0.0, min(dur - 0.1, offset))
                desc = str(item.get("desc", "")).strip()
                synced_sfx.append(f"`{_fmt_timestamp_dec(scene_start + offset)}` — {desc}")
            else:
                txt = str(item)
                m = re.match(r"^\[rel:(\d+(?:\.\d+)?)\]\s*(.+)$", txt)
                if m:
                    rel_ratio = float(m.group(1))
                    offset = max(0.0, min(dur - 0.1, rel_ratio * dur))
                    if timeline and len(timeline) >= 2 and i == 1:
                        # Sinkronkan SFX aksi utama ke tengah ketukan gerakan aktif
                        mid_t = timeline[min(1, len(timeline) - 1)]
                        offset = max(0.0, min(dur - 0.1, float(mid_t["rel_start"])))
                    synced_sfx.append(f"`{_fmt_timestamp_dec(scene_start + offset)}` — {m.group(2).strip()}")
                else:
                    synced_sfx.append(txt)
        scene_dict["sfx_beats"] = synced_sfx

    return scene_dict


VO_EMOTION_RECIPES = {
    "penasaran": {"rate": 5, "pitch": 3, "volume_db": 0.0, "tone": "hook", "intonation": "naik di akhir"},
    "waspada": {"rate": 0, "pitch": 0, "volume_db": -1.5, "tone": "suspense", "intonation": "datar menekan"},
    "tegang": {"rate": 12, "pitch": 5, "volume_db": 1.5, "tone": "action", "intonation": "naik di akhir"},
    "kaget": {"rate": 10, "pitch": 8, "volume_db": 2.0, "tone": "twist", "intonation": "patah di tengah"},
    "takut": {"rate": 5, "pitch": 6, "volume_db": -2.0, "tone": "suspense", "intonation": "patah di tengah"},
    "sedih": {"rate": -12, "pitch": -4, "volume_db": -2.5, "tone": "emotional", "intonation": "jatuh di akhir"},
    "haru": {"rate": -8, "pitch": -2, "volume_db": -1.0, "tone": "emotional", "intonation": "jatuh di akhir"},
    "lega": {"rate": -5, "pitch": 0, "volume_db": 0.0, "tone": "closing", "intonation": "jatuh di akhir"},
    "marah": {"rate": 8, "pitch": -3, "volume_db": 1.5, "tone": "action", "intonation": "datar menekan"},
    "sinis": {"rate": -5, "pitch": -2, "volume_db": 0.0, "tone": "dialogue", "intonation": "datar menekan"},
    "ceria": {"rate": 10, "pitch": 6, "volume_db": 1.2, "tone": "narration", "intonation": "naik-turun gelombang"},
    "netral": {"rate": 0, "pitch": 0, "volume_db": 0.0, "tone": "narration", "intonation": "naik-turun gelombang"},
}

VO_INTONATION_ALIASES = {
    "rising": "naik di akhir",
    "naik": "naik di akhir",
    "naik di akhir": "naik di akhir",
    "falling": "jatuh di akhir",
    "jatuh": "jatuh di akhir",
    "jatuh di akhir": "jatuh di akhir",
    "level": "datar menekan",
    "datar": "datar menekan",
    "datar menekan": "datar menekan",
    "wave": "naik-turun gelombang",
    "gelombang": "naik-turun gelombang",
    "naik-turun gelombang": "naik-turun gelombang",
    "break": "patah di tengah",
    "patah": "patah di tengah",
    "patah di tengah": "patah di tengah",
}

VO_RATE_MIN, VO_RATE_MAX = -20, 25
VO_PITCH_MIN, VO_PITCH_MAX = -10, 12
VO_MAX_DELTA_RATE, VO_MAX_DELTA_PITCH = 15, 8


def normalize_vo_intonation(raw: str, default: str = "naik-turun gelombang") -> str:
    low = str(raw or "").strip().lower()
    return VO_INTONATION_ALIASES.get(low, default)


def compute_segment_prosody(
    emotion: str,
    intensity: float = 0.5,
    intonation: str = "",
    explicit_rate: str = None,
    explicit_pitch: str = None,
    prev_rate: int = None,
    prev_pitch: int = None,
) -> tuple:
    """Hitung delta rate/pitch relatif preset dalam batas aman §5 (-20..+25% rate, -10..+12Hz pitch, smooth jump)."""
    emo_key = str(emotion or "netral").strip().lower()
    recipe = VO_EMOTION_RECIPES.get(emo_key, VO_EMOTION_RECIPES["netral"])
    inten = max(0.0, min(1.0, float(intensity if intensity is not None else 0.5)))

    if explicit_rate is not None and str(explicit_rate).strip():
        r_val = _parse_signed_int(str(explicit_rate))
    else:
        scale = 0.6 + 0.6 * inten
        r_val = int(round(recipe["rate"] * scale))

    if explicit_pitch is not None and str(explicit_pitch).strip():
        p_val = _parse_signed_int(str(explicit_pitch))
    else:
        scale = 0.6 + 0.6 * inten
        p_val = int(round(recipe["pitch"] * scale))
        norm_int = normalize_vo_intonation(intonation, recipe["intonation"])
        if norm_int == "naik di akhir" and emo_key != "sedih":
            p_val += 1
        elif norm_int == "jatuh di akhir":
            p_val -= 1

    r_val = max(VO_RATE_MIN, min(VO_RATE_MAX, r_val))
    p_val = max(VO_PITCH_MIN, min(VO_PITCH_MAX, p_val))

    if prev_rate is not None:
        if r_val - prev_rate > VO_MAX_DELTA_RATE:
            r_val = prev_rate + VO_MAX_DELTA_RATE
        elif prev_rate - r_val > VO_MAX_DELTA_RATE:
            r_val = prev_rate - VO_MAX_DELTA_RATE
        r_val = max(VO_RATE_MIN, min(VO_RATE_MAX, r_val))

    if prev_pitch is not None:
        if p_val - prev_pitch > VO_MAX_DELTA_PITCH:
            p_val = prev_pitch + VO_MAX_DELTA_PITCH
        elif prev_pitch - p_val > VO_MAX_DELTA_PITCH:
            p_val = prev_pitch - VO_MAX_DELTA_PITCH
        p_val = max(VO_PITCH_MIN, min(VO_PITCH_MAX, p_val))

    vol_db = round(recipe["volume_db"] * max(0.5, min(1.1, inten + 0.2)), 1)
    return r_val, p_val, vol_db


def _parse_signed_int(val: str) -> int:
    m = re.search(r"([+-]?\d+)", str(val or "0"))
    return int(m.group(1)) if m else 0


def _format_rate(base_rate: str, delta_pct: int) -> str:
    total = max(-25, min(25, _parse_signed_int(base_rate) + delta_pct))
    return f"{total:+d}%"


def _format_pitch(base_pitch: str, delta_hz: int) -> str:
    total = max(-15, min(15, _parse_signed_int(base_pitch) + delta_hz))
    return f"{total:+d}Hz"


def _infer_scene_tone(scene_idx: int, total_scenes: int, text: str, explicit_tone: str = None) -> str:
    if explicit_tone and explicit_tone in TONE_PROFILES:
        return explicit_tone
    if scene_idx == 0:
        return "hook"

    low = text.lower()
    if any(k in low for k in ("ternyata", "sebenarnya", "fakta", "terungkap", "rahasia")):
        return "twist"
    if any(k in low for k in ("lari", "meledak", "melompat", "banting", "ngebut", "kabur", "menghantam", "melesat", "boom", "teriak")):
        return "action"
    if any(k in low for k in ("merinding", "pelan-pelan", "gemetar", "berbisik", "membeku", "gelap", "kosong", "darah", "sunyi", "retak", "nyawa", "pucat", "mengintip")):
        return "suspense"
    if any(k in low for k in ("menangis", "haru", "ayah", "ibu", "hangat", "air mata", "kenangan", "pengorbanan", "pelukan", "tersenyum lemah")):
        return "emotional"
    if scene_idx >= total_scenes - 1 and "?" in text:
        return "closing"
    return "narration"


def _classify_clause_tone(clause: str, base_tone: str, is_last_scene: bool, is_last_clause: bool) -> str:
    stripped = clause.strip()
    low = stripped.lower()
    if (stripped.startswith("'") and stripped.endswith("'")) or (stripped.startswith('"') and stripped.endswith('"')):
        return "dialogue"
    if is_last_scene and is_last_clause and "?" in stripped:
        return "closing"
    # Penekanan huruf kapital penuh (mis. "ANGKA DUA", "AYAH GUE SENDIRI!") atau pengungkapan twist
    alpha_words = [w for w in re.findall(r"[A-Za-z]+", stripped) if len(w) >= 3]
    has_caps_emphasis = sum(1 for w in alpha_words if w.isupper()) >= 2
    if has_caps_emphasis or any(low.startswith(p) for p in ("ternyata", "sebenarnya", "fakta", "di balik itu", "di balik semua", "yang nongol", "yang berdiri", "melainkan", "terbukti")):
        return "twist"
    if any(k in low for k in ("air mata", "menangis", "pelukan", "penyesalan", "ayahku", "ibunya", "ibuku", "sendirian", "terima kasih", "tersenyum lemah", "pengorbanan", "mendiang", "selamat")):
        return "emotional"
    if len(stripped.split()) <= 4 and stripped.endswith("!"):
        return "action"
    if any(k in low for k in ("pelan-pelan", "tiba-tiba", "mendadak", "diam-diam", "anehnya", "berbisik", "membeku", "merinding", "sunyi", "mengintip", "gemetar")):
        return "suspense"
    return base_tone


def _split_sequential_actions(clause: str, pause_sec: float) -> list:
    """Pecah rangkaian gerakan berurutan ('bangun, merapikan jaket, lalu berlari') agar tiap gerak punya delay sinkron."""
    cleaned = clause.strip()
    if not cleaned:
        return []

    # 1. Sambungan aksi eksplisit berurutan: ", lalu ", ", terus ", ", kemudian ", ", sambil ", " lalu "
    seq_conn_pat = r"(?:,\s*(?=(?:lalu|terus|kemudian|sambil|sebelum)\b)|\s+(?=(?:lalu|kemudian)\s+[a-zA-Z]))"
    parts = re.split(seq_conn_pat, cleaned, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) == 2:
        left, right = parts[0].strip(), parts[1].strip()
        if len(left.split()) >= 2 and len(right.split()) >= 2:
            left_out = left + ("," if not left.endswith((",", ".", "!", "?", ":", ";")) and "," in cleaned[: len(left) + 2] else "")
            return _split_sequential_actions(left_out, PAUSE_ACTION_BEAT) + _split_sequential_actions(right, pause_sec)

    # 2. Koma yang diikuti kata kerja aksi fisik nyata (merapikan jaket, melambaikan tangan, ...)
    verb_pat = r",\s+(?=(?:" + "|".join(_SEQUENTIAL_ACTION_VERBS) + r")\b)"
    v_parts = re.split(verb_pat, cleaned, maxsplit=1, flags=re.IGNORECASE)
    if len(v_parts) == 2:
        left, right = v_parts[0].strip(), v_parts[1].strip()
        if len(left.split()) >= 2 and len(right.split()) >= 2:
            return _split_sequential_actions(left + ",", PAUSE_ACTION_BEAT) + _split_sequential_actions(right, pause_sec)

    return [(cleaned, pause_sec)]


def _split_long_contrast_clause(clause: str, pause_sec: float) -> list:
    """Pecah klausa panjang/aksi berurutan pada titik dua, konjungsi kontras, pembuka konteks, atau rangkaian aksi."""
    # 1. Penekanan titik dua ':' sebelum pengungkapan pesan / fakta (bukan jam 07:05)
    colon_m = re.match(r"^([^:]{10,}?):\s+(?!\d)(.{10,})$", clause)
    if colon_m:
        left, right = colon_m.group(1).strip(), colon_m.group(2).strip()
        if len(left.split()) >= 3 and len(right.split()) >= 3:
            right_parts = _split_long_contrast_clause(right, pause_sec)
            return [(left + ":", PAUSE_COLON_REVEAL)] + right_parts

    words = clause.split()
    if len(words) < 12:
        return _split_sequential_actions(clause, pause_sec)

    # 2. Koma sebelum konjungsi kontras ('tapi', 'namun', 'ternyata', dll.)
    conj_pat = r",\s+(?=(?:" + "|".join(_CONTRAST_CONJUNCTIONS) + r")\b)"
    parts = re.split(conj_pat, clause, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) == 2:
        left, right = parts[0].strip(), parts[1].strip()
        if len(left.split()) >= 4 and len(right.split()) >= 4:
            return _split_sequential_actions(left + ",", PAUSE_CONTRAST_CLAUSE) + _split_sequential_actions(right, pause_sec)

    # 3. Koma penutup frasa pengantar waktu/tempat/kondisi di awal kalimat panjang
    if "," in clause and clause.lower().startswith(_INTRO_FRAMING_CUES):
        comma_idx = clause.find(",")
        left = clause[:comma_idx].strip()
        right = clause[comma_idx + 1 :].strip()
        if 3 <= len(left.split()) <= 10 and len(right.split()) >= 6:
            return [(left + ",", PAUSE_CLAUSE_BREATH)] + _split_sequential_actions(right, pause_sec)

    return _split_sequential_actions(clause, pause_sec)


def _parse_pause_tag_duration(tag_text: str) -> float:
    low = (tag_text or "").lower()
    m_num = re.search(r"(\d+(?:\.\d+)?)", low)
    if m_num:
        return round(min(3.0, max(0.10, float(m_num.group(1)))), 3)
    if "konteks" in low:
        return PAUSE_CONTEXT_SHIFT
    if low:
        return PAUSE_ELLIPSIS_HOLD
    return 0.0


def _segment_scene_text(text: str, scene_idx: int, total_scenes: int, base_tone: str) -> list:
    """Memecah teks adegan menjadi segmen ujaran bernuansa + durasi jeda kontekstual yang tepat."""
    raw = re.sub(r"[\r\n\t]+", " ", str(text or "")).strip()
    if not raw:
        return []

    # 1. Hormati tag eksplisit [jeda_konteks] / [jeda 0.5s] / [delay 0.4s] / [hold 0.3s]
    tag_tokens = re.split(
        r"(\[(?:jeda_konteks|ganti_konteks|jeda|pause|delay|hold)(?:\s*[:=]?\s*\d+(?:\.\d+)?\s*s?)?\])",
        raw,
        flags=re.IGNORECASE,
    )
    macro_blocks = []
    idx = 0
    while idx < len(tag_tokens):
        raw_chunk = tag_tokens[idx]
        chunk = strip_speech_markers(raw_chunk)
        tag = tag_tokens[idx + 1] if idx + 1 < len(tag_tokens) else ""
        idx += 2
        if not chunk:
            continue
        macro_pause = _parse_pause_tag_duration(tag)
        macro_blocks.append((chunk, macro_pause))

    # 2. Pecah setiap blok menjadi kalimat (. ! ?) tanpa memecah angka desimal (07.05) atau elipsis (...)
    raw_clauses = []
    for block_text, end_override in macro_blocks:
        sentences = re.split(r"(?<!\.)(?<!\d)(?<=[.!?])(?:\s+(?=['\"A-Za-z0-9])|$)", block_text)
        sentences = [s.strip() for s in sentences if s and s.strip()]
        if not sentences:
            sentences = [block_text]

        for s_i, sent in enumerate(sentences):
            is_last_s = s_i == len(sentences) - 1
            sent_pause = end_override if (is_last_s and end_override > 0) else (
                PAUSE_QUESTION_END if sent.endswith("?") else (0.34 if sent.endswith("!") else PAUSE_SENTENCE_END)
            )
            if is_last_s and end_override == 0:
                sent_pause = 0.0  # Jeda akhir adegan diatur oleh compute_inter_scene_pause

            # 3. Isolasi dialog petik ('...') yang cukup panjang agar intonasinya kontras dari narator
            quote_parts = re.split(r"('[^']+\s+[^']+')", sent)
            q_clean = [(qp.strip(), i) for i, qp in enumerate(quote_parts) if qp and qp.strip()]
            for q_pos, (qp_text, _) in enumerate(q_clean):
                is_last_q = q_pos == len(q_clean) - 1
                is_quote = qp_text.startswith("'") and qp_text.endswith("'")
                next_p = sent_pause if is_last_q else PAUSE_DIALOGUE_CUE

                if is_quote:
                    # Pastikan ada jeda pendek sebelum kutipan dimulai
                    if raw_clauses and raw_clauses[-1][1] < PAUSE_DIALOGUE_CUE:
                        prev_t, _ = raw_clauses[-1]
                        raw_clauses[-1] = (prev_t, PAUSE_DIALOGUE_CUE)
                    raw_clauses.append((qp_text, next_p))
                    continue

                # 4. Pecah suspens di '...' atau em-dash ' — ' apabila kiri & kanan sama-sama bermakna
                suspense_parts = re.split(r"\s*(?:\.{3}|—)\s*", qp_text)
                if len(suspense_parts) > 1:
                    valid_splits = True
                    for sp_i, sp in enumerate(suspense_parts):
                        wc = len(sp.split())
                        if wc == 0 or (wc == 1 and not sp.endswith(("!", "?"))):
                            valid_splits = False
                            break
                    if valid_splits:
                        for sp_i, sp in enumerate(suspense_parts):
                            sp_last = sp_i == len(suspense_parts) - 1
                            sp_pause = next_p if sp_last else PAUSE_ELLIPSIS_HOLD
                            for sub_t, sub_p in _split_long_contrast_clause(sp, sp_pause):
                                raw_clauses.append((sub_t, sub_p))
                        continue

                # 5. Pecah klausa panjang di koma kontras
                for sub_t, sub_p in _split_long_contrast_clause(qp_text, next_p):
                    raw_clauses.append((sub_t, sub_p))

    # 6. Gabungkan fragmen 1-kata non-seruan jika sempat terpotong
    merged = []
    for c_text, c_pause in raw_clauses:
        wc = len(c_text.split())
        if merged and wc == 1 and not c_text.endswith(("!", "?")):
            prev_t, _ = merged[-1]
            merged[-1] = (f"{prev_t} {c_text}", c_pause)
        else:
            merged.append((c_text, c_pause))

    # Pastikan elemen terakhir menyimpan info jeda akhir eksplisit bila ada (mis. [jeda 0.6s] di akhir adegan)
    is_last_scene = scene_idx >= total_scenes - 1
    is_hook_scene = scene_idx == 0
    trailing_pause_override = macro_blocks[-1][1] if macro_blocks else 0.0
    structured = []
    for idx_m, (c_text, c_pause) in enumerate(merged):
        is_last_c = idx_m == len(merged) - 1
        c_tone = _classify_clause_tone(c_text, base_tone, is_last_scene, is_last_c)
        # Rule #10: Hook 3 detik pertama (Adegan 1) mengalir tanpa jeda intra-klause kecuali ada tag [jeda ...]
        eff_pause = 0.0 if (is_hook_scene and not is_last_c) else round(c_pause, 3)
        if (not is_hook_scene) and (not is_last_c) and (idx_m % 2 == 1) and eff_pause < PAUSE_CLAUSE_BREATH:
            # Jeda napas terukur tiap 2 ketukan kalimat
            eff_pause = PAUSE_CLAUSE_BREATH
        structured.append({
            "text": c_text,
            "tone": c_tone,
            "pause_after": round(trailing_pause_override, 3) if (is_last_c and trailing_pause_override > 0) else (eff_pause if not is_last_c else 0.0),
            "explicit_end_pause": bool(is_last_c and trailing_pause_override > 0),
        })
    return structured


def _compute_inter_scene_pause(
    curr_text: str,
    next_text: str,
    curr_tone: str,
    next_tone: str,
    scene_idx: int,
    next_context_shift: bool = False,
) -> float:
    """Menentukan durasi jeda tepat antar adegan berdasarkan transisi konteks cerita."""
    if scene_idx == 0:
        return PAUSE_HOOK_TO_STORY

    next_low = next_text.strip().lower()
    if next_context_shift or any(next_low.startswith(marker) for marker in _CONTEXT_OPENERS):
        return PAUSE_CONTEXT_SHIFT
    if next_tone == "twist":
        return PAUSE_BEFORE_TWIST
    if curr_tone == "action" and next_tone == "action":
        return PAUSE_FAST_ACTION
    if curr_text.strip().endswith("?"):
        return PAUSE_QUESTION_END
    return SCENE_PAUSE_SECONDS


_TEMPO_PROFILE_DELTAS = {
    "fast": {"rate_delta": 5, "pitch_delta": 1, "tone": "action"},
    "moderate": {"rate_delta": 0, "pitch_delta": 0, "tone": "narration"},
    "slow": {"rate_delta": -6, "pitch_delta": -3, "tone": "suspense"},
    "pause": {"rate_delta": -7, "pitch_delta": -4, "tone": "twist"},
}


def _resolve_speaker_voice(speaker: str, voice_cast: dict, narrator_preset: dict, char_slot_idx: int = 0) -> dict:
    """Resolve Edge-TTS voice, rate & pitch unik untuk narator atau maksimal 2 tokoh dialog (Storycraft 10B)."""
    sp_clean = str(speaker or "narator").strip() or "narator"
    if sp_clean.lower() == "narator":
        return {
            "speaker": "narator",
            "voice": narrator_preset["voice"],
            "rate": narrator_preset["rate"],
            "pitch": narrator_preset["pitch"],
        }

    prof = {}
    if isinstance(voice_cast, dict):
        for k, v in voice_cast.items():
            if k.lower() == sp_clean.lower() and isinstance(v, dict):
                prof = v
                break

    blob = f"{sp_clean} {prof.get('gender', '')} {prof.get('age', '')} {prof.get('tone', '')}".lower()
    is_female = ("female" in blob) or any(w in blob for w in ("cewek", "gadis", "wanita", "ibu", "vina", "tari", "nadia", "rina", "maya", "sari", "mira", "dewi", "rani", "ratna", "salsa", "clara"))
    voice_id = "id-ID-GadisNeural" if is_female else "id-ID-ArdiNeural"

    is_adult = any(w in blob for w in ("adult", "dewasa", "tua", "elder", "dingin", "cold", "zero", "wardana", "pak ", "bu ", "mbah"))
    # Kontras jelas bila sama neural voice dengan narator
    if voice_id == narrator_preset["voice"]:
        pitch = "-10Hz" if (not is_female and is_adult) else ("-6Hz" if not is_female else ("-5Hz" if is_adult else "+3Hz"))
        rate = "-5%" if is_adult else ("+4%" if char_slot_idx % 2 == 1 else "-2%")
    else:
        pitch = "-8Hz" if (not is_female and is_adult) else ("-3Hz" if not is_female else ("-4Hz" if is_adult else "-1Hz"))
        rate = "-3%" if is_adult else "+1%"

    return {
        "speaker": sp_clean,
        "voice": voice_id,
        "rate": rate,
        "pitch": pitch,
    }


def plan_script_speech(script_data: dict, voice_override: str = "auto") -> dict:
    """Merencanakan seluruh segmen nada, tempo pacing_map, pembicara (VO 2 arah) & jeda kontekstual per naskah."""
    preset_key = script_data.get("voice_preset", "male_energetic")
    if voice_override and voice_override != "auto" and voice_override in VOICE_PRESETS:
        preset_key = voice_override
    preset = VOICE_PRESETS.get(preset_key, VOICE_PRESETS["male_energetic"])

    scenes = script_data.get("scenes", [])
    total_scenes = len(scenes)
    story_format = script_data.get("story_format", STANDALONE_FORMAT_POV)
    pacing_by_sid = {
        int(p["scene_id"]): p
        for p in (script_data.get("pacing_map") or [])
        if isinstance(p, dict) and p.get("scene_id") is not None
    }
    voice_cast = script_data.get("voice_cast") or {}
    vo_segments_raw = script_data.get("vo_segments") or []
    segs_by_sid = {}
    speaker_slot_map = {}
    for seg_item in vo_segments_raw:
        if not isinstance(seg_item, dict):
            continue
        sid_k = int(seg_item.get("scene_id", 1))
        spk = str(seg_item.get("speaker") or "narator").strip() or "narator"
        if spk.lower() != "narator" and spk not in speaker_slot_map:
            speaker_slot_map[spk] = len(speaker_slot_map)
        segs_by_sid.setdefault(sid_k, []).append(seg_item)

    scene_tones = []
    clean_texts = []
    for i, sc in enumerate(scenes):
        sid = int(sc.get("scene_id", i + 1))
        raw_src = sc.get("vo_cues") or sc.get("voiceover", "")
        clean_vo = strip_speech_markers(raw_src)
        clean_texts.append(clean_vo)
        p_info = pacing_by_sid.get(sid) or {}
        p_tempo = str(p_info.get("tempo", "")).lower()
        p_emo = str(p_info.get("emotion", "")).lower()
        hinted_tone = sc.get("tone") or _extract_expr_tone_hint(raw_src)
        if not hinted_tone and p_tempo in _TEMPO_PROFILE_DELTAS:
            hinted_tone = _TEMPO_PROFILE_DELTAS[p_tempo]["tone"]
        if any(w in p_emo for w in ("kejut", "shock", "twist")):
            hinted_tone = "twist"
        elif any(w in p_emo for w in ("panik", "genting", "pacu", "marah")):
            hinted_tone = "action"
        elif any(w in p_emo for w in ("haru", "sedih", "hangat", "lega")):
            hinted_tone = "emotional"
        elif any(w in p_emo for w in ("curiga", "seram", "mencekam")):
            hinted_tone = "suspense"
        scene_tones.append(_infer_scene_tone(i, total_scenes, clean_vo, hinted_tone))

    planned_scenes = []
    total_est_sec = 0.0
    total_words = 0
    total_segments = 0
    resolved_cast_profiles = {"narator": _resolve_speaker_voice("narator", voice_cast, preset)}
    last_spk_prosody = {}

    for i, sc in enumerate(scenes):
        sid = int(sc.get("scene_id", i + 1))
        raw_vo = sc.get("vo_cues") or sc.get("voiceover", "")
        base_tone = scene_tones[i]
        p_info = pacing_by_sid.get(sid) or {}
        tempo_key = str(p_info.get("tempo", "")).lower()
        tempo_mod = _TEMPO_PROFILE_DELTAS.get(tempo_key, {"rate_delta": 0, "pitch_delta": 0})

        multi_turns = segs_by_sid.get(sid) or []
        has_rich_segments = any(
            isinstance(t, dict)
            and (
                str(t.get("speaker", "narator")).lower() != "narator"
                or str(t.get("emotion", "")).lower() in VO_EMOTION_RECIPES
                or t.get("intensity") is not None
            )
            for t in multi_turns
        )

        if has_rich_segments and len(multi_turns) >= 1:
            clauses = []
            for t_idx, turn in enumerate(multi_turns):
                t_text = strip_speech_markers(str(turn.get("text", "")).strip())
                if not t_text:
                    continue
                t_spk = str(turn.get("speaker") or "narator").strip() or "narator"
                t_emo_raw = str(turn.get("emotion") or "netral").strip().lower()
                t_emo_std = t_emo_raw if t_emo_raw in VO_EMOTION_RECIPES else ""
                if t_emo_std:
                    tone_mapped = VO_EMOTION_RECIPES[t_emo_std]["tone"]
                    if t_spk.lower() != "narator" and tone_mapped == "narration":
                        tone_mapped = "dialogue"
                else:
                    tone_mapped = t_emo_raw if t_emo_raw in TONE_PROFILES else ("dialogue" if t_spk.lower() != "narator" else base_tone)
                next_spk = str(multi_turns[t_idx + 1].get("speaker") or "narator").strip() if t_idx + 1 < len(multi_turns) else t_spk
                default_p = PAUSE_DIALOGUE_CUE if (t_idx < len(multi_turns) - 1 and next_spk.lower() != t_spk.lower()) else (PAUSE_SENTENCE_END if t_idx < len(multi_turns) - 1 else 0.0)
                p_before_ms = int(turn.get("pause_before_ms") or 0)
                p_after_ms = int(turn.get("pause_after_ms") or 0)
                if p_after_ms > 0 and t_idx < len(multi_turns) - 1:
                    default_p = max(default_p, p_after_ms / 1000.0)
                if p_before_ms > 0 and clauses:
                    clauses[-1]["pause_after"] = round(max(clauses[-1]["pause_after"], p_before_ms / 1000.0), 3)

                # Pecah sub-jeda tanda baca internal (elipsis, koma, pisah) agar Edge-TTS bernapas alami
                sub_parts = _segment_scene_text(t_text, i, total_scenes, tone_mapped)
                if not sub_parts:
                    sub_parts = [{"text": t_text, "tone": tone_mapped, "pause_after": 0.0, "explicit_end_pause": False}]
                for sp_idx, sub in enumerate(sub_parts):
                    is_last_sub = sp_idx == len(sub_parts) - 1
                    clauses.append({
                        "text": sub["text"],
                        "tone": tone_mapped,
                        "vo_emotion": t_emo_std or "netral",
                        "intensity": turn.get("intensity"),
                        "intonation": turn.get("intonation", ""),
                        "emphasis": turn.get("emphasis") or [],
                        "rel_rate": turn.get("rate"),
                        "rel_pitch": turn.get("pitch"),
                        "pause_before_ms": p_before_ms if sp_idx == 0 else 0,
                        "pause_after_ms": p_after_ms if is_last_sub else 0,
                        "speaker": t_spk,
                        "pause_after": round(default_p, 3) if is_last_sub else float(sub.get("pause_after", PAUSE_CLAUSE_BREATH)),
                        "explicit_end_pause": bool(is_last_sub and p_after_ms > 0 and t_idx == len(multi_turns) - 1),
                    })
            if not clauses:
                clauses = _segment_scene_text(raw_vo, i, total_scenes, base_tone)
        else:
            clauses = _segment_scene_text(raw_vo, i, total_scenes, base_tone)
            if tempo_key == "pause" and len(clauses) >= 2:
                clauses[0]["pause_after"] = max(float(clauses[0].get("pause_after", 0.0)), PAUSE_BEFORE_TWIST)

        # Terapkan pause_before_ms segmen awal adegan ke jeda antar-adegan sebelumnya
        if i > 0 and planned_scenes and clauses and int(clauses[0].get("pause_before_ms") or 0) > 0:
            pb_sec = round(int(clauses[0]["pause_before_ms"]) / 1000.0, 3)
            prev_scene = planned_scenes[-1]
            if prev_scene["segments"] and pb_sec > prev_scene["segments"][-1]["pause_after"]:
                delta_p = pb_sec - prev_scene["segments"][-1]["pause_after"]
                prev_scene["segments"][-1]["pause_after"] = pb_sec
                prev_scene["inter_pause_after"] = max(prev_scene["inter_pause_after"], pb_sec)
                total_est_sec += delta_p

        inter_pause = 0.0
        if i < total_scenes - 1:
            last_explicit_end = clauses[-1]["pause_after"] if (clauses and clauses[-1].get("explicit_end_pause")) else 0.0
            p_after_last_ms = int(clauses[-1].get("pause_after_ms") or 0) / 1000.0 if clauses else 0.0
            next_sc = scenes[i + 1]
            ctx_pause = _compute_inter_scene_pause(
                clean_texts[i],
                clean_texts[i + 1],
                base_tone,
                scene_tones[i + 1],
                i,
                bool(next_sc.get("context_shift")),
            )
            if tempo_key == "pause":
                ctx_pause = max(ctx_pause, PAUSE_BEFORE_TWIST)
            inter_pause = max(ctx_pause, last_explicit_end, p_after_last_ms)

        seg_items = []
        est_seg_timings = []
        scene_start_est = total_est_sec
        scene_est_dur = 0.0
        for c_idx, clause in enumerate(clauses):
            is_last_seg = c_idx == len(clauses) - 1
            spk_name = clause.get("speaker", "narator")
            spk_prof = _resolve_speaker_voice(spk_name, voice_cast, preset, speaker_slot_map.get(spk_name, 0))
            resolved_cast_profiles[spk_prof["speaker"]] = spk_prof

            spk_key_l = spk_prof["speaker"].lower()
            prev_r, prev_p = last_spk_prosody.get(spk_key_l, (None, None))
            if clause.get("vo_emotion") in VO_EMOTION_RECIPES and (clause.get("intensity") is not None or clause.get("rel_rate") is not None):
                rel_r, rel_p, vol_db = compute_segment_prosody(
                    emotion=clause.get("vo_emotion", "netral"),
                    intensity=clause.get("intensity", 0.5),
                    intonation=clause.get("intonation", ""),
                    explicit_rate=clause.get("rel_rate"),
                    explicit_pitch=clause.get("rel_pitch"),
                    prev_rate=prev_r,
                    prev_pitch=prev_p,
                )
            else:
                prof = TONE_PROFILES.get(clause["tone"], TONE_PROFILES["narration"])
                t_rate_bonus = tempo_mod["rate_delta"] if spk_key_l == "narator" else 0
                t_pitch_bonus = tempo_mod["pitch_delta"] if spk_key_l == "narator" else 0
                rel_r = max(VO_RATE_MIN, min(VO_RATE_MAX, prof["rate_delta"] + (t_rate_bonus // 2)))
                rel_p = max(VO_PITCH_MIN, min(VO_PITCH_MAX, prof["pitch_delta"] + (t_pitch_bonus // 2)))
                vol_db = 0.0

            last_spk_prosody[spk_key_l] = (rel_r, rel_p)
            eff_rate = _format_rate(spk_prof["rate"], rel_r)
            eff_pitch = _format_pitch(spk_prof["pitch"], rel_p)

            rate_mult = 1.0 + (_parse_signed_int(eff_rate) / 100.0)
            wps = 2.36 * max(0.70, rate_mult)
            wc = len(clause["text"].split())
            total_words += wc
            speech_sec = max(0.32, wc / wps + 0.06)

            pause_after = clause["pause_after"]
            if is_last_seg:
                pause_after = inter_pause

            seg_speak_start = total_est_sec
            seg_speak_end = seg_speak_start + speech_sec
            est_seg_timings.append({
                "text": clause["text"],
                "speaker": spk_prof["speaker"],
                "tone": clause["tone"],
                "speak_start": round(seg_speak_start, 2),
                "speak_end": round(seg_speak_end, 2),
                "speak_dur": round(speech_sec, 2),
                "pause_after": round(0.0 if is_last_seg else pause_after, 3),
                "is_last_seg": is_last_seg,
            })

            seg_items.append({
                "text": clause["text"],
                "speaker": spk_prof["speaker"],
                "voice": spk_prof["voice"],
                "base_rate": spk_prof["rate"],
                "tone": clause["tone"],
                "emotion": clause.get("vo_emotion") or clause["tone"],
                "intensity": clause.get("intensity"),
                "intonation": clause.get("intonation") or "",
                "emphasis": clause.get("emphasis") or [],
                "rel_rate": f"{rel_r:+d}%",
                "rel_pitch": f"{rel_p:+d}Hz",
                "volume_db": vol_db,
                "eff_rate": eff_rate,
                "eff_pitch": eff_pitch,
                "pause_after": round(pause_after, 3),
                "est_speech_sec": round(speech_sec, 2),
            })
            scene_est_dur += speech_sec + (clause["pause_after"] if not is_last_seg else 0.0)
            total_est_sec += speech_sec + pause_after
            total_segments += 1

        planned_scenes.append({
            "scene_id": sid,
            "clean_voiceover": clean_texts[i],
            "base_tone": base_tone,
            "tempo": tempo_key or "moderate",
            "segments": seg_items,
            "est_seg_timings": est_seg_timings,
            "est_start_time": round(scene_start_est, 2),
            "inter_pause_after": round(inter_pause, 3),
            "est_scene_sec": round(scene_est_dur, 2),
        })

    return {
        "preset_key": preset_key,
        "preset": preset,
        "resolved_cast": resolved_cast_profiles,
        "story_format": story_format,
        "scenes": planned_scenes,
        "word_count": total_words,
        "segment_count": total_segments,
        "est_total_duration_sec": round(total_est_sec, 1),
    }


def apply_planned_sync_timeline(script_data: dict, voice_override: str = "auto") -> dict:
    """Hitung estimasi timeline sinkron gerak <-> VO per adegan bahkan sebelum MP3 dirender."""
    plan = plan_script_speech(script_data, voice_override=voice_override)
    synced_scenes = []
    for idx, orig_sc in enumerate(script_data.get("scenes", [])):
        sc_copy = dict(orig_sc)
        if idx < len(plan["scenes"]):
            p_sc = plan["scenes"][idx]
            sc_start = float(p_sc["est_start_time"])
            sc_dur = float(p_sc["est_scene_sec"])
            inter_p = float(p_sc["inter_pause_after"])
            sc_copy["start_time"] = round(sc_start, 2)
            sc_copy["end_time"] = round(sc_start + sc_dur, 2)
            sc_copy["duration_seconds"] = round(sc_dur, 2)
            resync_director_timestamps(
                sc_copy,
                sc_start,
                sc_dur,
                seg_timings=p_sc["est_seg_timings"],
                inter_pause_after=inter_p,
            )
        synced_scenes.append(sc_copy)
    out = dict(script_data)
    out["scenes"] = synced_scenes
    out["total_duration"] = plan["est_total_duration_sec"]
    return out


class VoiceoverAgent:
    """Karyawan AI: Sound & Dubbing Engineer (Prosody Dinamis + Jeda Kontekstual + Mastering FFmpeg)"""

    def __init__(self):
        self.role = "Lead Voice Actor & Sound Engineer"

    async def _generate_voice_async(self, text: str, output_path: str, voice: str, rate: str, pitch: str):
        if edge_tts is None:
            raise RuntimeError("Paket edge-tts tidak terpasang di environment Python ini.")
        spoken_text = format_tts_speech_pronunciation(text)
        communicate = edge_tts.Communicate(spoken_text, voice, rate=rate, pitch=pitch)
        await communicate.save(output_path)

    def _get_wav_duration(self, wav_path: str) -> float:
        with wave.open(wav_path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate() or 24000
            return frames / float(rate)

    def _write_silence_wav(self, wav_path: str, duration_sec: float, sample_rate: int = 24000):
        n_frames = max(1, int(round(duration_sec * sample_rate)))
        with wave.open(wav_path, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(b"\x00\x00" * n_frames)

    def _trim_mp3_to_wav(self, mp3_path: str, wav_path: str, volume_db: float = 0.0) -> bool:
        """Trim hening padding Edge-TTS & normalkan loudness tiap segmen agar kontras emosi tetap jernih."""
        vol_filter = f",volume={float(volume_db):+.1f}dB" if abs(float(volume_db or 0.0)) >= 0.4 else ""
        try:
            res = subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-i", mp3_path,
                    "-ar", "24000", "-ac", "1",
                    "-af", (
                        "silenceremove=start_periods=1:start_silence=0.020:start_threshold=-52dB,"
                        "afade=t=in:d=0.012,"
                        "areverse,"
                        "silenceremove=start_periods=1:start_silence=0.045:start_threshold=-55dB,"
                        "afade=t=in:d=0.018,"
                        "areverse,"
                        f"loudnorm=I=-16:TP=-1.5:LRA=7{vol_filter}"
                    ),
                    wav_path,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=20,
            )
            return res.returncode == 0 and os.path.exists(wav_path) and os.path.getsize(wav_path) > 100
        except (OSError, subprocess.SubprocessError):
            return False

    def _get_audio_duration(self, audio_path: str, fallback_text: str = "") -> float:
        try:
            if audio_path.lower().endswith(".wav") and os.path.exists(audio_path):
                return round(self._get_wav_duration(audio_path), 2)
            cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                audio_path,
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=10)
            if res.returncode == 0 and res.stdout.strip():
                return float(res.stdout.strip())
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
        words = max(1, len(fallback_text.split()))
        return round(words * 0.41, 2)

    def _slugify(self, text: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
        return slug[:36] or "naskah"

    def _master_concat_wav_to_mp3(self, ordered_parts: list, final_mp3_path: str, temp_dir: str) -> bool:
        """Gabungkan segmen WAV + mastering suara dalam/sinematik (chest warmth EQ, de-nasal, compressor & loudnorm) -> MP3 192kbps."""
        if not ordered_parts:
            return False

        concat_txt = os.path.join(temp_dir, "concat_audio.txt")
        with open(concat_txt, "w", encoding="utf-8") as f:
            for wp in ordered_parts:
                abs_wp = os.path.abspath(wp).replace("\\", "/")
                f.write(f"file '{abs_wp}'\n")

        master_chain = (
            "highpass=f=70,"
            "equalizer=f=145:width_type=o:width=1.2:g=3.5,"
            "equalizer=f=1100:width_type=o:width=1.0:g=-1.8,"
            "equalizer=f=3600:width_type=o:width=1.1:g=2.0,"
            "dynaudnorm=f=150:g=13:p=0.9,"
            "acompressor=threshold=-20dB:ratio=3.0:attack=12:release=160,"
            "loudnorm=I=-16:TP=-1.5:LRA=9,"
            "alimiter=limit=0.94"
        )
        try:
            res = subprocess.run(
                [
                    "ffmpeg", "-y",
                    "-f", "concat", "-safe", "0",
                    "-i", concat_txt,
                    "-ar", "44100", "-ac", "1",
                    "-af", master_chain,
                    "-c:a", "libmp3lame", "-b:a", "192k",
                    final_mp3_path,
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=60,
            )
            return res.returncode == 0 and os.path.exists(final_mp3_path) and os.path.getsize(final_mp3_path) > 2000
        except (OSError, subprocess.SubprocessError):
            return False

    def generate_script_voiceover(self, script_data: dict, script_index: int, voice_override: str = "auto") -> dict:
        """Rekam seluruh adegan dengan nada dinamis & jeda kontekstual menjadi 1 file MP3 utuh + timeline akurat."""
        title = script_data.get("title", f"Naskah {script_index}")
        plan = plan_script_speech(script_data, voice_override=voice_override)
        preset = plan["preset"]

        print(
            f"🎙️ [{self.role}]: Merekam Naskah {script_index} ('{title}') "
            f"[{preset['label']} | {plan['segment_count']} segmen nada + jeda konteks]...",
            flush=True,
        )

        temp_dir = os.path.join(AUDIO_DIR, f"tmp_script_{script_index}")
        shutil.rmtree(temp_dir, ignore_errors=True)
        os.makedirs(temp_dir, exist_ok=True)

        has_ffmpeg = shutil.which("ffmpeg") is not None
        ordered_wavs = []
        raw_mp3_fallback = []
        updated_scenes = []
        cursor = 0.0
        pause_cache = {}
        seg_global_idx = 0

        for s_idx, p_scene in enumerate(plan["scenes"]):
            orig_sc = script_data["scenes"][s_idx]
            sc_copy = dict(orig_sc)
            raw_vo_with_cues = orig_sc.get("vo_cues") or (orig_sc.get("voiceover", "") if "[" in orig_sc.get("voiceover", "") else "")
            if raw_vo_with_cues:
                sc_copy["vo_cues"] = raw_vo_with_cues
            sc_copy["voiceover"] = p_scene["clean_voiceover"]
            sc_copy["tone"] = p_scene["base_tone"]

            scene_start = cursor
            scene_spoken_dur = 0.0
            actual_seg_timings = []

            for seg_i, seg in enumerate(p_scene["segments"]):
                is_last_seg = seg_i == len(p_scene["segments"]) - 1
                seg_global_idx += 1
                raw_mp3 = os.path.join(temp_dir, f"seg_{seg_global_idx:03d}.mp3")
                trimmed_wav = os.path.join(temp_dir, f"seg_{seg_global_idx:03d}.wav")

                seg_text = seg["text"]
                seg_rate = seg["eff_rate"]
                seg_pitch = seg["eff_pitch"]
                got_audio = False

                for attempt in range(1, 6):
                    cur_text = seg_text
                    cur_voice = seg.get("voice") or preset["voice"]
                    cur_rate = seg_rate
                    cur_pitch = seg_pitch
                    if attempt >= 4:
                        cur_text = re.sub(r"[\s,;:]+$", ".", cur_text.strip())
                        cur_rate = seg.get("base_rate") or preset["rate"]
                        cur_pitch = "+0Hz"
                    try:
                        asyncio.run(
                            self._generate_voice_async(
                                cur_text,
                                raw_mp3,
                                cur_voice,
                                cur_rate,
                                cur_pitch,
                            )
                        )
                        if os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 400:
                            got_audio = True
                            break
                    except _EDGE_TTS_ERRORS as e:
                        print(f"   ⚠️ TTS warning segmen {seg_global_idx} (percobaan {attempt}/5): {e}", flush=True)
                    time.sleep(min(4.0, 0.8 * attempt))

                seg_dur = seg["est_speech_sec"]
                if got_audio and os.path.exists(raw_mp3) and os.path.getsize(raw_mp3) > 400:
                    if has_ffmpeg and self._trim_mp3_to_wav(raw_mp3, trimmed_wav, volume_db=seg.get("volume_db", 0.0)):
                        seg_dur = self._get_wav_duration(trimmed_wav)
                        ordered_wavs.append(trimmed_wav)
                    else:
                        seg_dur = self._get_audio_duration(raw_mp3, fallback_text=seg_text)
                        raw_mp3_fallback.append(raw_mp3)
                else:
                    print(f"   ❌ Segmen {seg_global_idx} gagal total setelah 5 percobaan TTS: {seg_text!r}", flush=True)
                time.sleep(0.15)

                seg_speak_start = scene_start + scene_spoken_dur
                seg_speak_end = seg_speak_start + seg_dur
                scene_spoken_dur += seg_dur
                pause_after = seg["pause_after"]

                # Sisipkan file WAV jeda kontekstual yang presisi sesuai kebutuhan (intra-kalimat vs antar-adegan)
                if pause_after >= 0.05:
                    if has_ffmpeg and ordered_wavs:
                        p_key = round(pause_after, 3)
                        if p_key not in pause_cache:
                            pw_path = os.path.join(temp_dir, f"pause_{int(p_key * 1000)}ms.wav")
                            self._write_silence_wav(pw_path, p_key)
                            pause_cache[p_key] = pw_path
                        ordered_wavs.append(pause_cache[p_key])

                    # Jeda di tengah adegan ikut dihitung ke durasi adegan; jeda antar-adegan memajukan kursor ke adegan berikutnya
                    if is_last_seg:
                        scene_end = scene_start + scene_spoken_dur
                        cursor = scene_end + pause_after
                    else:
                        scene_spoken_dur += pause_after
                elif is_last_seg:
                    scene_end = scene_start + scene_spoken_dur
                    cursor = scene_end

                actual_seg_timings.append({
                    "text": seg_text,
                    "tone": seg["tone"],
                    "speak_start": round(seg_speak_start, 2),
                    "speak_end": round(seg_speak_end, 2),
                    "speak_dur": round(seg_dur, 2),
                    "pause_after": 0.0 if is_last_seg else round(pause_after, 3),
                    "is_last_seg": is_last_seg,
                })

            sc_copy["duration_seconds"] = round(scene_spoken_dur, 2)
            sc_copy["start_time"] = round(scene_start, 2)
            sc_copy["end_time"] = round(scene_start + scene_spoken_dur, 2)
            resync_director_timestamps(
                sc_copy,
                scene_start,
                scene_spoken_dur,
                seg_timings=actual_seg_timings,
                inter_pause_after=float(p_scene.get("inter_pause_after", 0.0)),
            )
            updated_scenes.append(sc_copy)

        slug = self._slugify(title)
        final_mp3 = os.path.join(AUDIO_DIR, f"naskah_{script_index}_{slug}.mp3")
        success = False

        if has_ffmpeg and ordered_wavs:
            success = self._master_concat_wav_to_mp3(ordered_wavs, final_mp3, temp_dir)
        elif raw_mp3_fallback:
            with open(final_mp3, "wb") as out_f:
                for cp in raw_mp3_fallback:
                    with open(cp, "rb") as in_f:
                        out_f.write(in_f.read())
            success = os.path.exists(final_mp3) and os.path.getsize(final_mp3) > 2000

        # Rule #19: Edge-TTS gagal -> antre ulang 1x dengan jeda 5 detik (jangan kirim tanpa suara diam-diam)
        if not success and plan["scenes"]:
            print(f"   🔄 [{self.role}]: Edge-TTS Naskah {script_index} gagal, antre ulang 1x setelah jeda 5s...", flush=True)
            time.sleep(5)
            retry_mp3s = []
            for r_idx, p_scene in enumerate(plan["scenes"], start=1):
                r_mp3 = os.path.join(temp_dir, f"retry_scene_{r_idx:02d}.mp3")
                r_wav = os.path.join(temp_dir, f"retry_scene_{r_idx:02d}.wav")
                r_text = format_tts_speech_pronunciation(p_scene["clean_voiceover"])
                try:
                    asyncio.run(self._generate_voice_async(r_text, r_mp3, preset["voice"], preset["rate"], "+0Hz"))
                    if os.path.exists(r_mp3) and os.path.getsize(r_mp3) > 400:
                        if has_ffmpeg and self._trim_mp3_to_wav(r_mp3, r_wav):
                            retry_mp3s.append(r_wav)
                        else:
                            retry_mp3s.append(r_mp3)
                except _EDGE_TTS_ERRORS as e:
                    print(f"   ⚠️ Antre ulang adegan {r_idx} gagal: {e}", flush=True)
            if retry_mp3s:
                if has_ffmpeg and all(p.endswith(".wav") for p in retry_mp3s):
                    success = self._master_concat_wav_to_mp3(retry_mp3s, final_mp3, temp_dir)
                else:
                    with open(final_mp3, "wb") as out_f:
                        for cp in retry_mp3s:
                            with open(cp, "rb") as in_f:
                                out_f.write(in_f.read())
                    success = os.path.exists(final_mp3) and os.path.getsize(final_mp3) > 2000

        total_duration = self._get_audio_duration(final_mp3, fallback_text="") if success else round(cursor, 2)
        shutil.rmtree(temp_dir, ignore_errors=True)

        result = dict(script_data)
        result["scenes"] = updated_scenes
        result["voice_preset"] = plan["preset_key"]
        result["voice_label"] = preset["label"]
        result["resolved_voice_cast"] = plan.get("resolved_cast") or {}
        result["audio_path"] = final_mp3 if success else None
        result["vo_status"] = "ok" if success else "failed_after_retry"
        result["total_duration"] = round(total_duration, 1)
        result["prosody_segments"] = seg_global_idx

        if success:
            print(f"   ✅ Audio dinamis selesai: {os.path.basename(final_mp3)} ({total_duration:.1f}s / {seg_global_idx} segmen)", flush=True)
        else:
            print(f"   ❌ Gagal membuat audio untuk Naskah {script_index} setelah antre ulang 1x", flush=True)
        return result
