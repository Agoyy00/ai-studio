from datetime import datetime, timezone, timedelta
import json
import os
import re
import time
import requests
from config import (
    LLM_COOLDOWN_SECONDS,
    LLM_HTTP_TIMEOUT_SEC,
    LLM_TEMP_CREATIVE,
    LLM_TEMP_QA,
    LLM_TOP_P_CREATIVE,
    LLM_TOP_P_QA,
    MAX_LLM_SANITIZER_RETRIES,
    MAX_PROVIDER_RETRIES,
    MAX_LLM_REQUESTS_PER_CALL,
    VALIDATOR_LOG_FILE,
)


def log_validator_rejection(task: str, title: str, reasons: list, attempt: int = 1, temperature: float = 0.0):
    """Catat setiap penolakan validator ke log permanen agar audit bisa diverifikasi."""
    try:
        os.makedirs(os.path.dirname(VALIDATOR_LOG_FILE), exist_ok=True)
        rec = {
            "timestamp_wib": datetime.now(timezone(timedelta(hours=7))).isoformat(timespec="seconds"),
            "task": task,
            "attempt": attempt,
            "temperature": temperature,
            "title": str(title or "")[:120],
            "reasons": [str(r) for r in (reasons or [])[:6]],
        }
        with open(VALIDATOR_LOG_FILE, "a", encoding="utf-8") as lf:
            lf.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except (OSError, TypeError, ValueError):
        pass


# Daftar model prioritas tetap (tanpa pemilihan acak)
# Google AI Studio free tier (RPM/RPD terpisah per model + Gemma open-weights)
GEMINI_PRIORITY_MODELS = (
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-3-flash",
    "gemma-3-27b-it",
    "gemma-3-12b-it",
)

# Provider utama: Groq model terbukti hidup pada run terakhir (hapus model 404 mati permanen)
GROQ_PRIORITY_MODELS = (
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-120b",
)

# Provider opsional gratis: Cerebras Inference free tier (1M token/hari via CEREBRAS_API_KEY)
CEREBRAS_PRIORITY_MODELS = (
    "qwen-3.8-27b",
    "gpt-oss-120b",
    "inkling-2-small",
)

# Provider opsional gratis: Mistral Free mode (via MISTRAL_API_KEY)
MISTRAL_PRIORITY_MODELS = (
    "mistral-small-latest",
)

# Cadangan OpenRouter: router otomatis + seluruh model :free aktif terverifikasi
OPENROUTER_PRIORITY_MODELS = (
    "openrouter/free",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "z-ai/glm-5.3:free",
    "nvidia/nemotron-3.5-super-vl:free",
    "prime-intellect/intellect-4:free",
    "recursive/flint-v1.1:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3.5-lightning:free",
    "liquid/lfm-3-1.7b:free",
)

_NO_RESPONSE_FORMAT_MODELS = {
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "nvidia/nemotron-3.5-lightning:free",
}

# Model Pollinations gratis (anonim / via POLLINATIONS_API_KEY opsional)
POLLINATIONS_PRIORITY_MODELS = (
    "openai-fast",
    "openai",
)

# Token bahasa asing yang kerap bocor saat model kecil menghasilkan bahasa Indonesia
FOREIGN_LEAK_WORDS_IN_VO = {
    "fertig", "kaputt", "schaden", "nicht", "und", "duong", "nguoi", "thuat",
    "avec", "pour", "pero", "suddenly", "because", "however", "actually",
    "meanwhile", "something", "everything", "everyone", "whispered", "remember",
    "yesterday", "tomorrow", "nightmare", "darkness", "himself", "herself",
    "standing", "running", "smiling", "shadow", "shadows", "through", "between",
    "that", "the", "with", "from", "this", "these", "those", "they", "their",
    "were", "was", "your", "our", "have", "has", "had", "been", "into", "about",
    "before", "after", "under", "when", "while", "where", "which", "whose",
    "could", "would", "should", "mysterious", "mystery", "secret", "midnight",
    "auction", "dream", "tower", "breath", "silence", "silent", "broken",
    "cursed", "strange", "hidden", "forgot", "forgotten", "sudden", "finally",
    "without", "until", "every", "voice", "door", "room", "window", "truth",
}

_ENGLISH_STOP_LEAKS = {
    "the", "of", "and", "with", "from", "that", "this", "these", "those",
    "their", "were", "was", "into", "about", "without", "until", "last",
    "midnight", "auction", "breath", "tower", "dream", "mysterious", "mystery",
}

_COMMON_ID_ANCHOR_WORDS = {
    "yang", "di", "ke", "dari", "untuk", "ini", "itu", "dan", "atau", "saat",
    "gue", "aku", "dia", "ia", "lu", "kami", "kita", "tak", "tidak", "nggak",
    "bisa", "harus", "tapi", "kalau", "bukan", "ada", "jadi", "jam", "malam",
    "hari", "orang", "suara", "pintu", "kamar", "rumah", "ruang", "rahasia",
    "bayangan", "waktu", "cahaya", "merah", "hitam", "mata", "tangan",
}

INDONESIAN_LEAK_WORDS_IN_PROMPT = {
    "yang", "dengan", "untuk", "dari", "adalah", "gue", "aku", "kamu", "mereka",
    "sedang", "tiba-tiba", "ketika", "saat", "pintu", "lantai", "kepala", "malam",
    "wajah", "orang", "tangan", "kaki", "melihat", "berlari", "berdiri", "terkejut",
    "gelap", "sekolah", "rumah", "kamar", "suara", "bayangan", "cahaya", "merah",
}

_ALLOWED_TYPOGRAPHY_CHARS = set(" \t\r\n\u00b0\u2013\u2014\u2018\u2019\u201c\u201d\u2026")

# Karakter tipografi Unicode yang sering dikeluarkan LLM dan harus dinormalisasi sebelum divisualisasi/divalidasi.
_UNICODE_DASH_TO_HYPHEN = ("\u2010", "\u2011", "\u2012", "\u2212")  # hyphen / non-breaking hyphen / figure dash / minus
_UNICODE_SPACE_TO_SPACE = ("\u202f", "\u2009", "\u200a")            # narrow no-break / thin / hair space
_UNICODE_ZERO_WIDTH_REMOVE = ("\u200b", "\u200c", "\u200d", "\ufeff")  # zero-width chars -> dihapus

# Kata ganti/benda yang deteksi pengulangannya (w1 w1) adalah typo jelas, bukan kata ulang wajar bahasa Indonesia.
def _is_fatal_sanitizer_issue(issue: str) -> bool:
    """Pisahkan isu fatal (gibberish, duplikat, struktur rusak, judul/VO Inggris, aturan cerita) dari peringatan minor."""
    low = str(issue or "").lower()
    if any(k in low for k in (
        "output json tidak valid", "jumlah adegan kurang", "gibberish", "token rusak",
        "non-ascii", "sidik jari kerangka", "klaster motif lama", "part 1 serial tidak boleh",
        "judul tidak ditepati", "premis tidak ditepati", "narator orang ketiga",
        "total kata vo terlalu pendek", "subscribe' dilarang", "simulated validator fail",
        "berbahasa inggris", "standalone tidak boleh ditutup",
        "hook adegan 1 dilarang", "mekanisme cerita putus", "nama tempat/instansi spesifik",
        "taruhan tempelan", "taruhan acak", "taruhan tidak terhubung", "payoff standalone", "penutup standalone wajib 2 lapis",
        "tokoh utama vo", "tokoh vo (", "tokoh pendukung '",
        "cooldown 14 hari", "mau tokoh (", "twist seed (", "pilihan sulit", "skala emosi",
        "terlalu panjang", "bertumpuk koma", "suara tokoh campur", "wajib ubah emosi",
        "tiga adegan tegang", "background/lokasi", "kafe/hologram",
    )):
        return True
    if "kata asing bocor" in low:
        # Judul/premis bocor kata Inggris atau VO bocor >=2 kata asing wajib ditolak agar tidak jatuh ke QA 0/30
        if low.startswith(("title:", "episode_title:", "premise:", "judul")):
            return True
        tail = low.rsplit(":", 1)[-1]
        if len([w for w in tail.split(",") if w.strip()]) >= 2:
            return True
    if "pengulangan kata glitch" in low:
        return True
    return False


def is_english_heavy_text(text: str) -> bool:
    """Deteksi judul atau kalimat yang ternyata berbahasa Inggris atau campur Inggris dominan."""
    tokens = re.findall(r"[a-zA-Z]+", str(text or "").lower())
    if len(tokens) < 2:
        return False
    stop_hits = sum(1 for w in tokens if w in _ENGLISH_STOP_LEAKS)
    id_hits = sum(1 for w in tokens if w in _COMMON_ID_ANCHOR_WORDS)
    foreign_hits = sum(1 for w in tokens if w in FOREIGN_LEAK_WORDS_IN_VO)
    if stop_hits >= 2 and id_hits <= 1:
        return True
    if foreign_hits >= 2 and id_hits == 0:
        return True
    return False


_TYPO_DUP_WORDS = ("gue", "layar", "luna", "dia", "ia", "ini", "itu", "saya", "kamu")


def _auto_dedup_typo(text: str) -> str:
    """Hapus pengulangan berurunan kata typo jelas (contoh: 'gue gue', 'layar layar', 'luna luna')."""
    if not text:
        return text
    return re.sub(
        r"\b(" + "|".join(re.escape(w) for w in _TYPO_DUP_WORDS) + r")\s+\1\b",
        r"\1",
        text,
        flags=re.IGNORECASE,
    )


def normalize_clean_text(text: str) -> str:
    """Normalisasi kutipan/dash tipografi, karakter spasi & hubung Unicode, bersihkan zero-width & duplikasi typo."""
    if not text:
        return ""
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "—",
        "\u2026": "...",
        "\u00a0": " ",
    }
    for ch in _UNICODE_DASH_TO_HYPHEN:
        replacements[ch] = "-"
    for ch in _UNICODE_SPACE_TO_SPACE:
        replacements[ch] = " "
    for ch in _UNICODE_ZERO_WIDTH_REMOVE:
        replacements[ch] = ""
    out = str(text)
    for k, v in replacements.items():
        out = out.replace(k, v)
    out = _auto_dedup_typo(out)
    return re.sub(r"[ \t]+", " ", out).strip()


def find_text_glitches(text: str, expected_lang: str = "id") -> list:
    """Deteksi karakter non-ASCII asing/diakritik non-Indonesia & kebocoran kata lintas bahasa."""
    issues = []
    if not text:
        return issues

    # 1. Karakter non-ASCII/diakritik asing (Vietnamese đ/ư/ờ, Cyrillic, CJK, Jerman/Prancis beraksen, dll.)
    bad_chars = []
    for ch in text:
        code = ord(ch)
        if not (0x20 <= code <= 0x7E or ch in _ALLOWED_TYPOGRAPHY_CHARS):
            if ch not in bad_chars:
                bad_chars.append(ch)
    if bad_chars:
        issues.append(f"karakter non-ASCII/diakritik asing: {' '.join(bad_chars[:6])}")

    # 2. Kebocoran kata asing pada VO Indonesia atau kata Indonesia pada prompt Inggris
    text_no_hex = re.sub(r"#[0-9A-Fa-f]{3,8}\b", " ", text)
    words = re.findall(r"[a-zA-Z]+(?:-[a-zA-Z]+)?", text_no_hex.lower())
    if expected_lang == "id":
        if is_english_heavy_text(text_no_hex):
            issues.append(f"judul/kalimat berbahasa Inggris (wajib 100% Bahasa Indonesia): '{text_no_hex[:60]}'")
        leaked = sorted({w for w in words if w in FOREIGN_LEAK_WORDS_IN_VO})
        if leaked:
            issues.append(f"kata asing bocor di VO Indonesia: {', '.join(leaked[:5])}")
        # Cek duplikasi kata beruntun yang tidak wajar (mis. 'dia dia dia' atau dua kata persis sama selain kata ulang)
        _ID_REDUPE_OK = {
            "kira", "tiba", "pelan", "masing", "diam", "rata", "bisa", "kali",
            "itu", "baik", "mana", "kejar", "benar", "hati", "buru", "lama", "sama", "sendiri",
            "apa", "siapa", "kapan", "cepat", "lambat", "perlahan", "terus", "malam", "pagi",
        }
        for i in range(len(words) - 1):
            w1, w2 = words[i], words[i + 1]
            if w1 == w2 and w1 not in _ID_REDUPE_OK:
                issues.append(f"pengulangan kata glitch '{w1} {w2}'")
                break
    elif expected_lang == "en":
        leaked_id = sorted({w for w in words if w in INDONESIAN_LEAK_WORDS_IN_PROMPT})
        if leaked_id:
            issues.append(f"kata bahasa Indonesia bocor di prompt visual Inggris: {', '.join(leaked_id[:5])}")

    # 3. Token huruf+angka menyatu aneh atau gugus konsonan mustahil (abaikan kode warna hex #RRGGBB)
    _ENGLISH_LOAN_EXEMPT = {
        "shadow", "shadows", "suddenly", "tightly", "because", "however", "actually",
        "meanwhile", "something", "everything", "everyone", "whispered", "remember",
        "yesterday", "tomorrow", "nightmare", "darkness", "himself", "herself",
        "standing", "running", "smiling", "through", "between",
    }
    for raw_tok in re.findall(r"[A-Za-z0-9\-]+", text_no_hex):
        if re.search(r"[a-zA-Z]+\d+[a-zA-Z]+", raw_tok):
            issues.append(f"token rusak campur angka: '{raw_tok}'")
            break
        if raw_tok.lower() in _ENGLISH_LOAN_EXEMPT:
            continue
        letters = re.sub(r"[^a-zA-Z]", "", raw_tok.lower())
        if len(letters) >= 6 and expected_lang == "id":
            simplified = re.sub(r"(ng|ny|sy|kh|str|skr|spr|ktr|ntr|ndr|mpl|mbr|prt|dr|tr|kr|pr|br|gr|fr|bl|pl|kl|fl|sl|st|sp|sk|sw|dw)", "K", letters)
            if re.search(r"[bcdfghjklmnpqrstvwxyz]{5,}", simplified):
                issues.append(f"kata typo/gibberish tak terbaca: '{raw_tok}'")
                break

    return issues


def sanitize_script_payload(payload: dict) -> list:
    """Audit menyeluruh seluruh field JSON naskah/ide sebelum diterima dari LLM."""
    if not isinstance(payload, dict):
        return ["Payload bukan JSON object."]

    issues = []
    for key in ("title", "premise", "hook_3s", "visual_concept", "episode_title", "part_summary", "open_loop", "cliffhanger"):
        if key in payload and payload[key]:
            val = normalize_clean_text(str(payload[key]))
            payload[key] = val
            # Jangan cek kata Inggris ketat pada visual_concept yang memang boleh menyebut style Inggris sesekali
            if key in ("title", "premise", "hook_3s", "episode_title", "part_summary", "open_loop", "cliffhanger"):
                g = find_text_glitches(val, expected_lang="id")
            else:
                # Tetap tolak non-ASCII asing pada visual_concept
                g = [x for x in find_text_glitches(val, expected_lang="none") if "non-ASCII" in x]
            issues.extend(f"{key}: {x}" for x in g)

    if "character_sheet" in payload and payload["character_sheet"]:
        cs = normalize_clean_text(str(payload["character_sheet"]))
        payload["character_sheet"] = cs
        issues.extend(f"character_sheet: {x}" for x in find_text_glitches(cs, expected_lang="en"))

    if isinstance(payload.get("story_blueprint"), dict):
        bp = payload["story_blueprint"]
        for bp_k in ("main_objective", "central_mystery"):
            if bp.get(bp_k):
                val = normalize_clean_text(str(bp[bp_k]))
                bp[bp_k] = val
                issues.extend(f"story_blueprint.{bp_k}: {x}" for x in find_text_glitches(val, expected_lang="id"))
        if isinstance(bp.get("plot_progression"), list):
            clean_steps = []
            for st_i, step in enumerate(bp["plot_progression"], start=1):
                s_val = normalize_clean_text(str(step))
                clean_steps.append(s_val)
                issues.extend(f"story_blueprint.plot_{st_i}: {x}" for x in find_text_glitches(s_val, expected_lang="id"))
            bp["plot_progression"] = clean_steps

    if isinstance(payload, dict) and payload.get("episode_title"):
        ep_val = normalize_clean_text(str(payload["episode_title"]))
        payload["episode_title"] = ep_val
        issues.extend(f"episode_title: {x}" for x in find_text_glitches(ep_val, expected_lang="id"))

    if isinstance(payload.get("scenes"), list):
        for idx, sc in enumerate(payload["scenes"], start=1):
            if not isinstance(sc, dict):
                issues.append(f"scene {idx} bukan dict")
                continue
            raw_vo = normalize_clean_text(str(sc.get("vo_cues") or sc.get("voiceover") or sc.get("vo") or ""))
            vp = normalize_clean_text(str(sc.get("visual_prompt", "")))
            clean_vo = normalize_clean_text(re.sub(r"\s+([.,!?;:])", r"\1", re.sub(r"\[.*?\]", " ", raw_vo)))
            if clean_vo:
                sc["voiceover"] = clean_vo
            if sc.get("vo_cues") or "[" in raw_vo:
                sc["vo_cues"] = raw_vo
            if vp:
                sc["visual_prompt"] = vp

            # Cek non-ASCII di raw_vo beserta tagnya, namun cek kebocoran kata asing hanya pada dialog bersih
            raw_ascii_errs = [x for x in find_text_glitches(raw_vo, expected_lang="none") if "non-ASCII" in x]
            issues.extend(f"scene {idx} VO cue: {x}" for x in raw_ascii_errs)
            issues.extend(f"scene {idx} VO: {x}" for x in find_text_glitches(clean_vo, expected_lang="id"))
            if vp:
                issues.extend(f"scene {idx} prompt: {x}" for x in find_text_glitches(vp, expected_lang="en"))
            for compact_en_k in ("pose", "pose_en", "loc", "loc_en"):
                if sc.get(compact_en_k):
                    c_val = normalize_clean_text(str(sc[compact_en_k]))
                    sc[compact_en_k] = c_val
                    issues.extend(f"scene {idx} {compact_en_k}: {x}" for x in find_text_glitches(c_val, expected_lang="en"))

            for extra_k in (
                "camera_shot",
                "camera_angle",
                "camera_lens",
                "camera_motion",
                "lighting_props_env",
                "env_specs",
                "lighting_specs",
                "shadow_specs",
                "transition_cut",
            ):
                if sc.get(extra_k):
                    ex_val = normalize_clean_text(str(sc[extra_k]))
                    sc[extra_k] = ex_val
                    ex_err = [x for x in find_text_glitches(ex_val, expected_lang="none") if "non-ASCII" in x]
                    issues.extend(f"scene {idx} {extra_k}: {x}" for x in ex_err)

    return issues


class LLMClient:
    """Client LLM terpusat dengan pemisahan temperature tugas, model prioritas tetap, dan sanitizer anti-gibberish."""

    def __init__(self):
        self._last_pollinations_ts = 0.0
        self._cooldown_until = {}
        self._disabled_providers = set()
        self._batch_cooldown_providers = set()
        self._dead_models = set()
        self._request_count = 0
        self._trace_id = "-"
        self._last_model_used = None
        self._last_regen_count = 0

    def _mark_dead_model(self, provider_label: str, model_name: str, status_code: int = 404, detail: str = ""):
        pkey = str(provider_label or "").lower()
        if (pkey, model_name) not in self._dead_models:
            self._dead_models.add((pkey, model_name))
            self._log(f"provider={provider_label} model={model_name} action=DEAD_BLACKLIST status={status_code} ({detail[:80]})")

    def probe_model_pool_health(self) -> dict:
        """Cek kesehatan pool model ringan di awal run dan pangkas model mati (404/absent)."""
        report = {"groq_alive": list(GROQ_PRIORITY_MODELS), "gemini_key": bool(os.getenv("GEMINI_API_KEY", "").strip()), "openrouter_key": bool(os.getenv("OPENROUTER_API_KEY", "").strip())}
        groq_key = os.getenv("GROQ_API_KEY", "").strip()
        if groq_key:
            try:
                res = requests.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {groq_key}"},
                    timeout=15,
                )
                if res.status_code == 200:
                    live_ids = {str(m.get("id") or "") for m in (res.json().get("data") or []) if isinstance(m, dict)}
                    alive_groq = []
                    for m in GROQ_PRIORITY_MODELS:
                        if live_ids and m not in live_ids:
                            self._mark_dead_model("Groq", m, status_code=404, detail="absent in /models")
                        else:
                            alive_groq.append(m)
                    report["groq_alive"] = alive_groq
                elif res.status_code in (401, 403):
                    self._disabled_providers.add("Groq")
                    report["groq_alive"] = []
            except (requests.RequestException, ValueError, KeyError, TypeError) as e:
                report["groq_probe_err"] = type(e).__name__
        print(
            f"   🏥 [Pool Health]: Groq hidup={report['groq_alive'] or 'fallback/check'} | "
            f"Gemini={'aktif' if report['gemini_key'] else 'skip'} | "
            f"OpenRouter={'aktif' if report['openrouter_key'] else 'skip'} | Pollinations=cadangan",
            flush=True,
        )
        return report

    def _log(self, msg):
        print(f"   [LLM][trace={self._trace_id}] {msg}", flush=True)

    def _normalize(self, obj):
        if isinstance(obj, str):
            return (obj.replace("\u2011", "-").replace("\u2013", "-").replace("\u2014", "-")
                    .replace("\u201c", '"').replace("\u201d", '"').replace("\u2019", "'"))
        if isinstance(obj, dict):
            return {k: self._normalize(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [self._normalize(v) for v in obj]
        return obj

    def uses_compact_json(self) -> bool:
        """Saat memakai Pollinations gratis (tanpa API key utama), lewati audit LLM QA."""
        return not any(os.getenv(k, "").strip() for k in ("GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"))

    def uses_concise_script_schema(self) -> bool:
        """Gunakan skema JSON padat (<1300 output token) untuk generator agar semua 10-12 adegan tidak terpotong di Groq/free models."""
        return os.getenv("FULL_RAW_CINEMA_JSON", "").strip() != "1"

    def get_sampling_params(self, task: str = "scriptwriter", temperature: float = None, top_p: float = None) -> tuple:
        if task == "script_qa":
            default_t, default_p = LLM_TEMP_QA, LLM_TOP_P_QA
        else:
            default_t, default_p = LLM_TEMP_CREATIVE, LLM_TOP_P_CREATIVE

        eff_t = default_t if temperature is None else float(temperature)
        if task != "script_qa":
            eff_t = min(0.75, max(0.1, eff_t))
        else:
            eff_t = min(0.35, max(0.0, eff_t))
        eff_p = default_p if top_p is None else float(top_p)
        return round(eff_t, 2), round(eff_p, 2)

    def extract_json(self, raw_text: str):
        text = str(raw_text or "")
        # Buang blok <think>...</think> dari model reasoning agar tidak mengganggu ekstraksi JSON
        text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE)
        text = re.sub(r"<think>[\s\S]*?(?=\{|\[|$)", "", text, flags=re.IGNORECASE).strip()
        try:
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE | re.IGNORECASE)
            return json.loads(cleaned)
        except (json.JSONDecodeError, ValueError, TypeError):
            match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except (json.JSONDecodeError, ValueError, TypeError):
                    pass
        return None

    def _provider_ready(self, label):
        if label in self._disabled_providers or label.lower() in self._disabled_providers:
            self._log(f"provider={label} action=SKIP reason=AUTH_FAILED")
            return False
        if label.lower() in self._batch_cooldown_providers:
            self._log(f"provider={label} action=SKIP reason=BATCH_COOLDOWN_429")
            return False
        until = self._cooldown_until.get(label, 0)
        if time.time() < until:
            self._log(f"provider={label} action=SKIP reason=COOLDOWN sisa={int(until-time.time())}s")
            return False
        return True

    def _call_gemini_once(self, prompt, system_role, temperature, top_p, gemini_key, skip_models=None, deadline_ts=None):
        if not gemini_key or not self._provider_ready("gemini"):
            return None
        skip_set = skip_models or set()
        candidates = [
            m for m in GEMINI_PRIORITY_MODELS
            if ("gemini", m) not in skip_set and ("gemini", m) not in self._dead_models
        ]
        if not candidates:
            return None
        rate_limited = 0
        for idx, model_name in enumerate(candidates):
            for transport_try in range(1 + max(0, int(MAX_PROVIDER_RETRIES))):
                if deadline_ts and time.time() >= deadline_ts:
                    self._log("action=SCRIPT_BUDGET_HABIS")
                    return None
                if self._request_count >= MAX_LLM_REQUESTS_PER_CALL:
                    self._log("action=BUDGET_HABIS")
                    return None
                self._request_count += 1
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
                    is_gemma = model_name.startswith("gemma-")
                    gen_cfg = {"temperature": temperature, "topP": top_p}
                    if not is_gemma:
                        gen_cfg["responseMimeType"] = "application/json"
                    payload = {
                        "contents": [{"parts": [{"text": f"{system_role}\n\n{prompt}" if is_gemma else prompt}]}],
                        "generationConfig": gen_cfg,
                    }
                    if not is_gemma:
                        payload["systemInstruction"] = {"parts": [{"text": system_role}]}
                    res = requests.post(url, json=payload, headers={"x-goog-api-key": gemini_key}, timeout=LLM_HTTP_TIMEOUT_SEC)
                    self._log(f"provider=gemini model={model_name} status={res.status_code}")
                    if res.status_code == 200:
                        parsed = self.extract_json(res.json()["candidates"][0]["content"]["parts"][0]["text"])
                        if isinstance(parsed, dict):
                            self._last_model_used = ("gemini", model_name)
                            return self._normalize(parsed)
                        break
                    if res.status_code in (401, 403):
                        self._disabled_providers.add("gemini"); return None
                    if res.status_code == 404 or (res.status_code >= 400 and any(k in res.text.lower() for k in ("not found", "model_not_found", "does not exist", "deprecated"))):
                        self._mark_dead_model("gemini", model_name, res.status_code, res.text)
                        break
                    if res.status_code == 429:
                        rate_limited += 1
                        break  # jangan tidur di tempat; langsung lanjut model/provider berikutnya
                    if res.status_code in (500, 502, 503, 504) and transport_try == 0:
                        continue
                    if res.status_code >= 400:
                        self._log(f"provider=gemini model={model_name} err={res.text[:200]}")
                    break
                except (requests.RequestException, ValueError, KeyError, IndexError) as e:
                    self._log(f"provider=gemini model={model_name} category=TIMEOUT/NETWORK {type(e).__name__}")
                    if transport_try == 0:
                        continue
                    break
        if rate_limited >= len(candidates):
            self._batch_cooldown_providers.add("gemini")
            self._log("provider=gemini action=BATCH_COOLDOWN reason=RATE_LIMITED_429")
        return None

    def _call_openai_compat_once(self, base_url, api_key, models, label, prompt, system_role, temperature, top_p, skip_models=None, deadline_ts=None):
        if not api_key:
            self._log(f"provider={label} action=SKIP reason=KEY_MISSING")
            return None
        if not self._provider_ready(label):
            return None
        label_low = label.lower()
        skip_set = skip_models or set()
        candidates = [
            m for m in models
            if (label_low, m) not in skip_set and (label_low, m) not in self._dead_models
        ]
        if not candidates:
            return None
        rate_limited = 0
        for idx, model_name in enumerate(candidates):
            allow_rf = model_name not in _NO_RESPONSE_FORMAT_MODELS
            for transport_try in range(1 + max(0, int(MAX_PROVIDER_RETRIES))):
                if deadline_ts and time.time() >= deadline_ts:
                    self._log("action=SCRIPT_BUDGET_HABIS")
                    return None
                if self._request_count >= MAX_LLM_REQUESTS_PER_CALL:
                    self._log("action=BUDGET_HABIS")
                    return None
                self._request_count += 1
                try:
                    payload = {
                        "model": model_name,
                        "messages": [
                            {"role": "system", "content": system_role},
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": temperature,
                        "top_p": top_p,
                    }
                    if allow_rf:
                        payload["response_format"] = {"type": "json_object"}
                    res = requests.post(
                        base_url, json=payload,
                        headers={"Authorization": f"Bearer {api_key}"}, timeout=LLM_HTTP_TIMEOUT_SEC,
                    )
                    self._log(f"provider={label} model={model_name} status={res.status_code}")
                    if res.status_code == 200:
                        parsed = self.extract_json(res.json()["choices"][0]["message"]["content"])
                        if isinstance(parsed, dict):
                            self._last_model_used = (label_low, model_name)
                            self._log(f"provider={label} model={model_name} final=ACCEPT")
                            return self._normalize(parsed)
                        break
                    if res.status_code in (401, 403):
                        self._disabled_providers.add(label); return None
                    if res.status_code == 404 or (res.status_code >= 400 and any(k in res.text.lower() for k in ("model_not_found", "does not exist", "decommissioned", "not found"))):
                        self._mark_dead_model(label, model_name, res.status_code, res.text)
                        break
                    if res.status_code == 429:
                        rate_limited += 1
                        break  # jangan tunggu 429 di tempat; langsung pindah model/provider lain
                    if res.status_code == 400 and allow_rf and any(k in res.text.lower() for k in ("response_format", "json_object", "structured")):
                        allow_rf = False
                        continue
                    if res.status_code in (500, 502, 503, 504) and transport_try == 0:
                        continue
                    if res.status_code >= 400:
                        self._log(f"provider={label} model={model_name} err={res.text[:220]}")
                    break  # 400/413: jangan retry identik
                except (requests.RequestException, ValueError, KeyError, IndexError) as e:
                    self._log(f"provider={label} model={model_name} category=TIMEOUT/NETWORK {type(e).__name__}")
                    if transport_try == 0:
                        continue
                    break
        if rate_limited >= len(candidates):
            self._batch_cooldown_providers.add(label_low)
            self._log(f"provider={label} action=BATCH_COOLDOWN reason=RATE_LIMITED_429")
        return None

    def _call_pollinations_once(self, prompt: str, system_role: str, temperature: float, top_p: float, skip_models=None, deadline_ts=None):
        if not self._provider_ready("pollinations"):
            return None
        active_prompt = prompt
        pol_key = os.getenv("POLLINATIONS_API_KEY", "").strip()
        endpoint = "https://gen.pollinations.ai/" if pol_key else "https://text.pollinations.ai/"
        headers = {"Authorization": f"Bearer {pol_key}"} if pol_key else {}
        skip_set = skip_models or set()
        candidates = [
            m for m in POLLINATIONS_PRIORITY_MODELS
            if ("pollinations", m) not in skip_set and ("pollinations", m) not in self._dead_models
        ]
        if not candidates:
            return None
        for idx, model_name in enumerate(candidates):
            for rate_try in range(2):
                if deadline_ts and time.time() >= deadline_ts:
                    self._log("action=SCRIPT_BUDGET_HABIS")
                    return None
                if self._request_count >= MAX_LLM_REQUESTS_PER_CALL:
                    self._log("action=BUDGET_HABIS")
                    return None
                if self._last_pollinations_ts > 0 and not pol_key:
                    elapsed = time.time() - self._last_pollinations_ts
                    wait_needed = min(LLM_COOLDOWN_SECONDS, LLM_COOLDOWN_SECONDS - elapsed)
                    if deadline_ts:
                        wait_needed = min(wait_needed, max(0.0, deadline_ts - time.time() - 5.0))
                    if wait_needed > 1:
                        print(f"   ⏳ Menjaga jeda kuota gratis LLM ({int(wait_needed)}s)...", flush=True)
                        time.sleep(wait_needed + 1.0)

                self._request_count += 1
                self._last_pollinations_ts = time.time()
                try:
                    payload = {
                        "messages": [
                            {"role": "system", "content": system_role},
                            {"role": "user", "content": active_prompt},
                        ],
                        "model": model_name,
                        "temperature": temperature,
                        "top_p": top_p,
                        "jsonMode": True,
                    }
                    res = requests.post(endpoint, json=payload, headers=headers, timeout=LLM_HTTP_TIMEOUT_SEC)
                    if res.status_code == 200 and len(res.text) > 50:
                        parsed = self.extract_json(res.text)
                        if parsed:
                            self._last_model_used = ("pollinations", model_name)
                            self._log(f"provider=pollinations model={model_name} final=ACCEPT")
                            return parsed
                        print(
                            f"   ⚠️ Pollinations '{model_name}' JSON tidak valid/terpotong (len={len(res.text)}): {res.text[:140]}",
                            flush=True,
                        )
                        if rate_try == 0:
                            active_prompt += "\nPADATKAN: Tulis VO/field sepadat mungkin agar JSON utuh!"
                            continue
                        break
                    elif res.status_code in (402, 429):
                        self._batch_cooldown_providers.add("pollinations")
                        break
                    elif res.status_code == 404:
                        self._mark_dead_model("pollinations", model_name, res.status_code, res.text)
                        break
                    elif res.status_code == 422 and "OUTPUT_TOO_LONG" in res.text:
                        print(
                            f"   ⚠️ Pollinations '{model_name}' HTTP 422 OUTPUT_TOO_LONG — retry mode super-ringkas...",
                            flush=True,
                        )
                        if rate_try == 0:
                            active_prompt += "\nULTRA-RINGKAS: Output <900 token JSON total!"
                            continue
                        break
                    else:
                        print(
                            f"   ⚠️ Pollinations '{model_name}' HTTP {res.status_code}: {res.text[:180]}",
                            flush=True,
                        )
                        break
                except (requests.RequestException, ValueError, KeyError, IndexError) as e:
                    print(f"   ⚠️ Pollinations '{model_name}' error: {e}", flush=True)
                    break
        return None

    def _call_provider_slot(self, pname: str, prompt: str, system_role: str, eff_temp: float, eff_top_p: float, skip_models: set, deadline_ts: float = None):
        if pname == "groq":
            return self._call_openai_compat_once(
                "https://api.groq.com/openai/v1/chat/completions",
                os.getenv("GROQ_API_KEY", "").strip(),
                GROQ_PRIORITY_MODELS, "Groq",
                prompt, system_role, eff_temp, eff_top_p, skip_models=skip_models, deadline_ts=deadline_ts,
            )
        if pname == "gemini":
            return self._call_gemini_once(
                prompt, system_role, eff_temp, eff_top_p,
                os.getenv("GEMINI_API_KEY", "").strip(), skip_models=skip_models, deadline_ts=deadline_ts,
            )
        if pname == "cerebras":
            return self._call_openai_compat_once(
                "https://api.cerebras.ai/v1/chat/completions",
                os.getenv("CEREBRAS_API_KEY", "").strip(),
                CEREBRAS_PRIORITY_MODELS, "Cerebras",
                prompt, system_role, eff_temp, eff_top_p, skip_models=skip_models, deadline_ts=deadline_ts,
            )
        if pname == "mistral":
            return self._call_openai_compat_once(
                "https://api.mistral.ai/v1/chat/completions",
                os.getenv("MISTRAL_API_KEY", "").strip(),
                MISTRAL_PRIORITY_MODELS, "Mistral",
                prompt, system_role, eff_temp, eff_top_p, skip_models=skip_models, deadline_ts=deadline_ts,
            )
        if pname == "openrouter":
            return self._call_openai_compat_once(
                "https://openrouter.ai/api/v1/chat/completions",
                os.getenv("OPENROUTER_API_KEY", "").strip(),
                OPENROUTER_PRIORITY_MODELS, "OpenRouter",
                prompt, system_role, eff_temp, eff_top_p, skip_models=skip_models, deadline_ts=deadline_ts,
            )
        if pname == "pollinations":
            return self._call_pollinations_once(
                prompt, system_role, eff_temp, eff_top_p, skip_models=skip_models, deadline_ts=deadline_ts,
            )
        return None

    def call_json(
        self,
        prompt: str,
        system_role: str = "You are a viral YouTube Shorts storytelling screenwriter. Reply strictly with valid JSON only.",
        task: str = "scriptwriter",
        temperature: float = None,
        top_p: float = None,
        validate_fn=None,
        sanitize: bool = True,
        deadline_ts: float = None,
    ) -> dict:
        """Panggil LLM terprioritas dengan rotasi lintas provider, batas model <=2x/naskah & deadline budget waktu."""
        import uuid as _uuid
        self._trace_id = _uuid.uuid4().hex[:8]
        self._request_count = 0
        self._last_model_used = None
        self._last_regen_count = 0
        eff_temp, eff_top_p = self.get_sampling_params(task=task, temperature=temperature, top_p=top_p)
        active_prompt = prompt

        provider_orders = (
            ("groq", "gemini", "cerebras", "openrouter", "mistral", "pollinations"),
            ("gemini", "openrouter", "cerebras", "mistral", "groq", "pollinations"),
            ("openrouter", "cerebras", "gemini", "groq", "mistral", "pollinations"),
        )
        rejected_models = set()
        model_fail_counts = {}

        max_attempts = 1 + MAX_LLM_SANITIZER_RETRIES
        best_parsed, best_issues = None, []
        for attempt in range(1, max_attempts + 1):
            if deadline_ts and time.time() >= deadline_ts:
                self._log("action=SCRIPT_BUDGET_REACHED_STOP_RETRY")
                break
            if attempt > 1:
                self._last_regen_count = attempt - 1
            parsed = None
            order = provider_orders[(attempt - 1) % len(provider_orders)]
            for pname in order:
                if deadline_ts and time.time() >= deadline_ts:
                    break
                self._last_model_used = None
                parsed = self._call_provider_slot(
                    pname, active_prompt, system_role, eff_temp, eff_top_p, rejected_models, deadline_ts=deadline_ts,
                )
                if parsed:
                    break

            if not parsed:
                if best_parsed is not None:
                    print(f"   ⚠️ [LLM Sanitizer] Lanjutkan hasil AI terbaik sebelumnya (sisa isu: {'; '.join(best_issues[:3])}).", flush=True)
                    return best_parsed
                return None

            glitch_issues = sanitize_script_payload(parsed) if sanitize else []
            if validate_fn:
                extra_issues = validate_fn(parsed) or []
                glitch_issues.extend(extra_issues)

            fatal = [i for i in glitch_issues if _is_fatal_sanitizer_issue(i)]
            soft = [i for i in glitch_issues if i not in fatal]

            if not fatal:
                if soft:
                    summary = "; ".join(soft[:3])
                    print(
                        f"   ⚠️ [LLM Sanitizer] Peringatan ringan (non-blokir) ({summary}) — terima naskah dengan auto-fix...",
                        flush=True,
                    )
                return parsed
            if self._last_model_used:
                m_key = self._last_model_used
                model_fail_counts[m_key] = model_fail_counts.get(m_key, 0) + 1
                # JSON gagal/ditolak -> segera skip & pindah provider (maks 2x di model sama per naskah)
                rejected_models.add(m_key)
                if model_fail_counts[m_key] >= 2:
                    self._log(f"provider={m_key[0]} model={m_key[1]} action=SKIP_2X_FAIL_MOVE_PROVIDER")
            if isinstance(parsed, dict) and ((not best_issues) or len(glitch_issues) < len(best_issues)):
                best_parsed, best_issues = parsed, list(glitch_issues)

            summary = "; ".join(fatal[:3])
            print(f"   ⚠️ [LLM Sanitizer] Deteksi noise/glitch FATAL ({summary}) — retry {attempt}/{MAX_LLM_SANITIZER_RETRIES}...", flush=True)
            log_validator_rejection(
                task=task,
                title=parsed.get("title") or parsed.get("episode_title") or "",
                reasons=glitch_issues,
                attempt=attempt,
                temperature=eff_temp,
            )
            if task == "script_qa":
                eff_temp = max(0.15, round(eff_temp - 0.05, 2))
            else:
                eff_temp = min(0.85, round(eff_temp + 0.10, 2))
            active_prompt = (
                f"{prompt}\n\n"
                f"FIX WAJIB ({attempt}/{MAX_LLM_SANITIZER_RETRIES}): Hindari kesalahan ini -> {summary}. "
                "Patuhi jumlah adegan, panjang kata VO, 100% Bahasa Indonesia alami (tanpa klise/typo/asing), & `pose`/`loc` Inggris bersih."
            )

        if best_parsed is not None:
            print(f"   ⚠️ [LLM Sanitizer] Pakai hasil AI terbaik dari regenerasi (sisa isu: {'; '.join(best_issues[:3])}), bukan template darurat.", flush=True)
            return best_parsed
        print("   ❌ [LLM Sanitizer] Tidak ada hasil AI sama sekali; beralih ke fallback terkurasi.", flush=True)
        return None
