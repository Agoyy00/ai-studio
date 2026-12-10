import json
import os
import re
from config import HISTORY_FILE, SERIES_STATE_FILE, VOICE_PRESETS


MAX_HISTORY_RECORDS = 2000

_TITLE_STOP_WORDS = {
    "yang", "di", "ke", "dari", "dan", "atau", "untuk", "ini", "itu", "pada",
    "dengan", "saat", "pas", "gue", "aku", "kamu", "lu", "nya", "lagi",
    "tapi", "namun", "ternyata", "tiba", "sudah", "udah", "karena", "semua",
    "orang", "setiap", "selalu", "dalam", "bisa", "cara", "part", "series",
    "full", "story", "versi", "kisah", "cerita", "malah", "cuma", "jadi",
    "hanya", "tidak", "nggak", "bakal", "satu", "dua", "tiga", "kota", "malam",
    "dunia", "hidup", "sendiri", "diri", "rahasia", "misteri", "aneh",
}

# Rumpun konsep cerita: mencegah judul berbeda berputar di tema/objek/gimmick yang sama
CONCEPT_CLUSTERS = {
    "olahraga_skor_stadion": {
        "skor", "papan", "stadion", "klasemen", "pemain", "peluit", "wasit",
        "penonton", "liga", "bola", "pertandingan", "tribun", "gol", "turnamen",
    },
    "angka_kepala_aura": {
        "angka", "aura", "kejujuran", "poin", "kepala", "minus", "mahkota", "status",
    },
    "waktu_jam_ulang": {
        "waktu", "jam", "detik", "menit", "mundur", "berhenti", "ulang", "besok",
        "kemarin", "arloji", "kalender",
    },
    "kereta_stasiun": {
        "kereta", "masinis", "stasiun", "gerbong", "rel", "peron",
    },
    "cermin_bayangan": {
        "cermin", "pantulan", "bayangan", "bercermin",
    },
    "lukisan_arsip_museum": {
        "lukisan", "sketsa", "museum", "arsip", "brankas", "restorasi", "kanvas",
    },
    "aplikasi_ponsel_notif": {
        "aplikasi", "ponsel", "notif", "notifikasi", "chat", "slider", "edit",
    },
    "hewan_kucing_anjing": {
        "kucing", "anjing", "hewan", "peliharaan", "oren",
    },
    "lift_asrama_koridor": {
        "lift", "lantai", "koridor", "asrama", "hotel",
    },
    "laut_mercusuar_kapal": {
        "kapal", "mercusuar", "pelabuhan", "dermaga", "laut", "tenggelam",
        "penyelam", "bendungan", "waduk", "ombak",
    },
    "kurir_paket_usia": {
        "kurir", "paket", "penukar", "usia", "pengirim",
    },
}


def normalize_topic_tokens(text: str) -> set:
    words = re.findall(r"[a-z0-9]+", str(text or "").lower())
    return {w for w in words if len(w) > 2 and w not in _TITLE_STOP_WORDS}


def extract_concept_motifs(text: str) -> set:
    words = set(re.findall(r"[a-z0-9]+", str(text or "").lower()))
    matched = set()
    for cluster_name, keywords in CONCEPT_CLUSTERS.items():
        hits = words & keywords
        # Cocok jika mengenai kata kunci spesifik kuat (>=2 kata atau kata inti unik)
        if len(hits) >= 2 or (len(hits) == 1 and next(iter(hits)) not in {"kota", "malam", "kepala", "jam", "waktu"}):
            matched.add(cluster_name)
    return matched


def is_concept_duplicate(
    candidate_text: str,
    existing_texts: list,
    recent_window: int = 10,
    extra_batch_texts: list = None,
) -> tuple:
    """Cek kesamaan rumpun konsep/gimmick cerita agar judul beda tidak berujung ide yang sama."""
    cand_norm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", str(candidate_text or "").lower())).strip()
    if not cand_norm:
        return True, "teks konsep kosong"

    cand_tokens = normalize_topic_tokens(cand_norm)
    cand_clusters = extract_concept_motifs(cand_norm)

    # 1. Dalam 1 batch/paket yang sama: dilarang total berbagi rumpun konsep atau >=2 token inti
    for peer in extra_batch_texts or []:
        peer_tokens = normalize_topic_tokens(peer)
        peer_clusters = extract_concept_motifs(peer)
        shared_clusters = cand_clusters & peer_clusters
        if shared_clusters:
            return True, f"bentrok rumpun konsep batch ({', '.join(sorted(shared_clusters))})"
        shared_toks = cand_tokens & peer_tokens
        if len(shared_toks) >= 2:
            return True, f"terlalu mirip konsep di slot lain ({', '.join(sorted(shared_toks))})"

    recent = list(existing_texts or [])[-recent_window:]
    for prev in recent:
        prev_tokens = normalize_topic_tokens(prev)
        prev_clusters = extract_concept_motifs(prev)
        shared_clusters = cand_clusters & prev_clusters
        if shared_clusters:
            return True, f"satu rumpun konsep ({', '.join(sorted(shared_clusters))}) dengan '{prev[:48]}'"
        shared_toks = cand_tokens & prev_tokens
        if len(shared_toks) >= 2:
            return True, f"terlalu banyak irisan konsep ({', '.join(sorted(shared_toks))}) dengan '{prev[:48]}'"

    return False, ""


def describe_recent_concept_blocks(
    existing_texts: list,
    recent_window: int = 12,
    extra_batch_texts: list = None,
) -> str:
    """Rangkum rumpun konsep & kata kunci yang baru saja terpakai untuk diblokir di prompt AI."""
    pool = list(existing_texts or [])[-recent_window:] + list(extra_batch_texts or [])
    if not pool:
        return ""
    clusters = []
    seen_c = set()
    tokens = []
    seen_t = set()
    for item in pool:
        for cl in sorted(extract_concept_motifs(item)):
            if cl not in seen_c:
                seen_c.add(cl)
                clusters.append(cl.replace("_", "/"))
        for tk in sorted(normalize_topic_tokens(item)):
            if tk not in seen_t and len(tk) >= 4:
                seen_t.add(tk)
                tokens.append(tk)
    parts = []
    if clusters:
        parts.append("rumpun tema [" + ", ".join(clusters[:8]) + "]")
    if tokens:
        parts.append("elemen/benda [" + ", ".join(tokens[:16]) + "]")
    return "; ".join(parts)


def is_title_duplicate(candidate_title: str, existing_titles: list, threshold: float = 0.55) -> bool:
    """Cek apakah judul calon cerita identik atau terlalu mirip (>=55% irisan kata bermakna) dengan yang pernah dibuat."""
    cand_norm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", str(candidate_title or "").lower())).strip()
    if not cand_norm:
        return True
    cand_tokens = normalize_topic_tokens(cand_norm)

    for prev in existing_titles or []:
        prev_norm = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", str(prev or "").lower())).strip()
        if not prev_norm:
            continue
        if cand_norm == prev_norm:
            return True
        prev_tokens = normalize_topic_tokens(prev_norm)
        if len(cand_tokens) >= 2 and len(prev_tokens) >= 2:
            overlap = len(cand_tokens & prev_tokens)
            ratio = overlap / float(min(len(cand_tokens), len(prev_tokens)))
            if ratio >= threshold:
                return True
    return False


# Daftar serial terkurasi awal (3 Season x 5 Part = 15 Part; setelah tamat otomatis generate Season baru selamanya)
SERIES_CATALOG = [
    {
        "series_id": "aura_nol_kronik",
        "title": "Pemilik Aura Nol: Rahasia di Bawah Sekolah",
        "niche": "Serial Fantasi Misteri / Aksi",
        "default_voice": "male_energetic",
        "visual_style": "3D Pixar-meets-anime cinematic lighting, glowing holographic aura effects, expressive faces",
        "character_bible": "Raka (17yo Indonesian boy, messy black hair, oversized white hoodie, dark cargo pants); Vina (sharp-eyed girl in purple bomber jacket, glowing cyan dagger); Principal Wardana (ominous tall man in dark suit with golden monocle)",
        "total_planned_parts": 5,
    },
    {
        "series_id": "kontrak_jam_tiga",
        "title": "Aturan Terlarang Asrama Jam 03.00 Pagi",
        "niche": "Serial Thriller Misteri / Psikologis",
        "default_voice": "male_narrator",
        "visual_style": "atmospheric dark anime film aesthetic, cold moonlight shadows, glowing red digital clock accents",
        "character_bible": "Arga (college freshman, dark gray jacket, carrying a flashlight); Tari (smart female neighbor in yellow cardigan); Penjaga Koridor (tall faceless figure in tattered raincoat)",
        "total_planned_parts": 5,
    },
    {
        "series_id": "aplikasi_pengubah_nasib",
        "title": "Aplikasi Merah yang Bisa Ngedit Kenyataan",
        "niche": "Serial Sci-Fi Twist / Komedi Gelap",
        "default_voice": "female_energetic",
        "visual_style": "vibrant modern 3D stylized animation, neon smartphone UI holograms, dynamic city lighting",
        "character_bible": "Nadia (expressive young woman in denim jacket holding glowing red smartphone); Bimo (loyal goofy best friend in orange varsity jacket); Mr. Zero (mysterious voice behind app notifications)",
        "total_planned_parts": 7,
    },
]

_DYNAMIC_SERIES_ARCS = (
    ("Stasiun Kereta Bawah Tanah yang Terhapus dari Peta", "Serial Thriller Misteri", "male_narrator", "atmospheric moody subway thriller, flickering fluorescent shadows, wet tile reflections", "Satria (23yo night subway technician in dark navy overalls); Maya (curious investigative journalist in cream trench coat); Masinis Bayangan (tall shadowy conductor holding brass lantern)"),
    ("Pewaris Jam Pasir Penghenti Ingatan Kota", "Serial Fantasi Sci-Fi", "male_energetic", "stylized 3D fantasy adventure cinema, glowing golden sand particles, dramatic dusk rim light", "Galih (19yo courier boy wearing olive utility vest and glowing brass hourglass); Rina (clever watchmaker apprentice in denim jacket); Sang Kolektor (cold tall aristocrat in silver suit)"),
    ("Aturan Aneh Kapal Pesiar Dek Nomor Tujuh", "Serial Horor Survival / Misteri", "female_expressive", "cinematic ocean night thriller, misty deck streetlights, deep emerald wave reflections", "Salsa (24yo ship crew member in crisp white marine jacket); Rio (resourceful engine mechanic in stained gray vest); Penumpang Kabin Nol (mysterious hooded figure carrying antique key)"),
    ("Museum Patung Lilin yang Bergerak Tiap Tengah Malam", "Serial Misteri Psikologis / Fantasi", "male_narrator", "dark moody museum cinema style, warm amber spotlight against deep indigo shadows", "Dito (22yo night security guard in dark blue uniform holding heavy flashlight); Clara (quiet art curator wearing burgundy sweater); Pemahat Tua (eerie pale sculptor in dust-coated apron)"),
    ("Sinyal Radio dari Tahun Sembilan Puluh Delapan", "Serial Sci-Fi Time Loop / Thriller", "female_energetic", "retro-modern 3D anime mystery, warm tungsten radio vacuum tubes, stormy midnight city", "Kira (21yo radio broadcaster wearing headphones and mustard jacket); Beni (brilliant hacker neighbor in black hoodie); Suara Frekuensi Nol (enigmatic voice guiding past choices)"),
    ("Pasar Malam Tersembunyi Penjual Bakat Manusia", "Serial Fantasi Gelap / Moral Twist", "male_energetic", "vibrant surreal neon night market 3D film, glowing paper lanterns, dramatic shadows", "Fikri (20yo street photographer wearing red windbreaker); Nisa (sharp-tongued lantern seller in emerald scarf); Tuan Lelang (masked smiling merchant holding glowing velvet boxes)"),
)


class HistoryManager:
    """Mengelola histori anti-duplikat permanen Standalone & rotasi Serial tanpa batas tanpa mengulang Season lama."""

    def __init__(self, history_path: str = HISTORY_FILE, series_path: str = SERIES_STATE_FILE):
        self.history_path = history_path
        self.series_path = series_path

    def load(self) -> dict:
        if os.path.exists(self.history_path):
            try:
                with open(self.history_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return {
                        "sent_ids": list(data.get("sent_ids", [])),
                        "sent_titles": list(data.get("sent_titles", [])),
                        "last_sent_wib": data.get("last_sent_wib", ""),
                    }
            except Exception:
                pass
        return {"sent_ids": [], "sent_titles": [], "last_sent_wib": ""}

    def save(self, data: dict):
        os.makedirs(os.path.dirname(self.history_path), exist_ok=True)
        clean = {
            "sent_ids": data.get("sent_ids", [])[-MAX_HISTORY_RECORDS:],
            "sent_titles": data.get("sent_titles", [])[-MAX_HISTORY_RECORDS:],
            "last_sent_wib": data.get("last_sent_wib", ""),
        }
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)

    def record_batch(self, data: dict, scripts: list, wib_date_str: str) -> dict:
        sent_ids = list(data.get("sent_ids", []))
        sent_titles = list(data.get("sent_titles", []))
        for sc in scripts:
            if sc.get("is_series"):
                continue
            sid = sc.get("idea_id")
            title = sc.get("title")
            if sid and sid not in sent_ids:
                sent_ids.append(sid)
            if title and title not in sent_titles:
                sent_titles.append(title)
        data["sent_ids"] = sent_ids[-MAX_HISTORY_RECORDS:]
        data["sent_titles"] = sent_titles[-MAX_HISTORY_RECORDS:]
        data["last_sent_wib"] = wib_date_str
        self.save(data)
        return data

    # --- Manajemen Memori Serial Tanpa Batas (Tidak Pernah Mengulang Season Lama) ---
    def _build_dynamic_series_spec(
        self,
        catalog_idx: int,
        completed_titles: list,
        sent_titles: list = None,
        llm_client=None,
        allow_ai: bool = True,
    ) -> dict:
        avoid_list = list(dict.fromkeys((completed_titles or []) + (sent_titles or [])))[-40:]
        season_num = catalog_idx + 1

        if allow_ai and llm_client is not None:
            avoid_ctx = ", ".join(avoid_list[-25:])
            prompt = (
                f"Rancang 1 KONSEP SERIAL ANIMASI PENDEK BARU (Season {season_num}, fleksibel 5 sampai 7 Part bersambung — pilih jumlah terbaik 5/6/7 agar klimaks tak terburu-buru) untuk YouTube Shorts / TikTok!\n"
                + (f"WAJIB 100% BERBEDA dan dilarang meniru serial/judul lama ini: {avoid_ctx}\n" if avoid_ctx else "")
                + "Kembalikan HANYA JSON valid (Bahasa Indonesia lisan natural untuk title/niche; Bahasa Inggris bersih untuk character_bible & visual_style):\n"
                "{\"title\":\"...\",\"niche\":\"Serial ...\",\"total_planned_parts\":6,\"default_voice\":\"male_energetic|female_energetic|male_narrator|female_expressive\","
                "\"visual_style\":\"...\",\"character_bible\":\"Hero (age, look, outfit); Ally (...); Villain (...)\"}"
            )
            res = llm_client.call_json(
                prompt,
                system_role="You are a creative series showrunner inventing fresh unrepeated animated mystery/sci-fi/thriller series concepts. Valid JSON only.",
                task="ideator",
                validate_fn=lambda d: ["judul serial mirip dengan yang pernah dibuat"] if is_title_duplicate(d.get("title", ""), avoid_list) else [],
            )
            if isinstance(res, dict) and res.get("title") and res.get("character_bible"):
                slug = re.sub(r"[^a-z0-9]+", "_", res["title"].lower()).strip("_")[:28] or f"season_{season_num}"
                voice = res.get("default_voice", "male_energetic")
                if voice not in VOICE_PRESETS:
                    voice = "male_energetic"
                try:
                    planned_p = max(5, min(7, int(res.get("total_planned_parts", 6))))
                except Exception:
                    planned_p = 6
                print(f"✨ [HistoryManager]: Season baru otomatis dirancang AI: '{res['title']}' ({planned_p} Part)!", flush=True)
                return {
                    "series_id": f"season_{season_num}_{slug}",
                    "title": str(res["title"]).strip(),
                    "niche": str(res.get("niche") or "Serial Misteri Twist").strip(),
                    "default_voice": voice,
                    "visual_style": str(res.get("visual_style") or "cinematic 3D animation, dramatic rim lighting").strip(),
                    "character_bible": str(res["character_bible"]).strip(),
                    "total_planned_parts": planned_p,
                }

        # Fallback prosedural unik tanpa modulo ulang ke catalog awal
        dyn_offset = max(0, catalog_idx - len(SERIES_CATALOG))
        if dyn_offset < len(_DYNAMIC_SERIES_ARCS):
            title, niche, voice, vstyle, bible = _DYNAMIC_SERIES_ARCS[dyn_offset]
        else:
            places = ("Menara Siaran Tua", "Pulau Kabut Selatan", "Hotel Lantai Empat Belas", "Gedung Teater Terbengkalai", "Tambang Bawah Gunung", "Perpustakaan Larut Malam")
            anomalies = ("Jam Saku Pemutar Takdir", "Pintu Dimensi Bayangan", "Kode Suara Rahasia", "Cermin Penukar Jiwa", "Kunci Brankas Waktu", "Catatan Masa Depan")
            p_pick = places[dyn_offset % len(places)]
            a_pick = anomalies[(dyn_offset // len(places)) % len(anomalies)]
            title = f"Kronik {a_pick} di {p_pick} (Season {season_num})"
            niche = "Serial Misteri Thriller / Twist"
            voice = "male_narrator" if dyn_offset % 2 == 0 else "female_expressive"
            vstyle = "cinematic moody dark mystery 3D film, dramatic rim lights, swirling depth mist"
            bible = f"Arya (21yo Indonesian explorer wearing olive utility jacket); Siska (sharp investigative ally in dark sweater); Sosok Misterius (ominous hooded shadow antagonist)"

        slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:28]
        planned_parts = (6, 7, 5, 7, 6)[dyn_offset % 5]
        return {
            "series_id": f"season_{season_num}_{slug}",
            "title": title,
            "niche": niche,
            "default_voice": voice,
            "visual_style": vstyle,
            "character_bible": bible,
            "total_planned_parts": planned_parts,
        }

    def _build_series_state(
        self,
        catalog_idx: int,
        completed_ids: list = None,
        completed_titles: list = None,
        sent_titles: list = None,
        llm_client=None,
        allow_ai: bool = True,
    ) -> dict:
        if catalog_idx < len(SERIES_CATALOG):
            cat = SERIES_CATALOG[catalog_idx]
        else:
            cat = self._build_dynamic_series_spec(
                catalog_idx,
                completed_titles=completed_titles or [],
                sent_titles=sent_titles or [],
                llm_client=llm_client,
                allow_ai=allow_ai,
            )

        return {
            "catalog_index": catalog_idx,
            "series_id": cat["series_id"],
            "title": cat["title"],
            "niche": cat["niche"],
            "default_voice": cat["default_voice"],
            "visual_style": cat["visual_style"],
            "character_bible": cat["character_bible"],
            "total_planned_parts": cat["total_planned_parts"],
            "current_part": 1,
            "story_summary": "",
            "open_loops": [],
            "last_cliffhanger": "",
            "completed_series_ids": list(completed_ids or [])[-MAX_HISTORY_RECORDS:],
            "completed_series_titles": list(completed_titles or [])[-MAX_HISTORY_RECORDS:],
        }

    def load_series_state(self) -> dict:
        if os.path.exists(self.series_path):
            try:
                with open(self.series_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict) and data.get("series_id"):
                    data.setdefault("completed_series_ids", [])
                    data.setdefault("completed_series_titles", [])
                    for cat in SERIES_CATALOG:
                        if cat["series_id"] == data["series_id"]:
                            data["total_planned_parts"] = int(cat["total_planned_parts"])
                            break
                    return data
            except Exception:
                pass
        state = self._build_series_state(0)
        self.save_series_state(state)
        return state

    def save_series_state(self, state: dict):
        os.makedirs(os.path.dirname(self.series_path), exist_ok=True)
        with open(self.series_path, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)

    def advance_series_state(
        self,
        state: dict,
        series_script: dict,
        sent_titles: list = None,
        llm_client=None,
        allow_ai: bool = True,
    ) -> dict:
        """Simpan progres Part terbaru ke memori cerita dan lanjut ke Part berikut atau Season baru unik tanpa batas."""
        part_num = int(state.get("current_part", 1))
        total_parts = int(state.get("total_planned_parts", 5))
        completed_ids = list(state.get("completed_series_ids", []))
        completed_titles = list(state.get("completed_series_titles", []))

        if series_script.get("series_format") == "full_arc" or part_num >= total_parts:
            cur_id = state.get("series_id")
            cur_title = state.get("title")
            if cur_id and cur_id not in completed_ids:
                completed_ids.append(cur_id)
            if cur_title and cur_title not in completed_titles:
                completed_titles.append(cur_title)

            label = "dikirim Full Story" if series_script.get("series_format") == "full_arc" else f"tamat di Part {part_num}"
            print(f"🏁 Serial '{cur_title}' {label}! Menyiapkan Season baru unik untuk jadwal berikutnya...", flush=True)
            next_idx = int(state.get("catalog_index", 0)) + 1
            new_state = self._build_series_state(
                next_idx,
                completed_ids=completed_ids,
                completed_titles=completed_titles,
                sent_titles=sent_titles,
                llm_client=llm_client,
                allow_ai=allow_ai,
            )
            self.save_series_state(new_state)
            return new_state

        part_summary = series_script.get("part_summary") or series_script.get("premise", "")
        cliff = series_script.get("cliffhanger", "")
        new_loop = series_script.get("open_loop", "")
        anomaly = series_script.get("lingering_anomaly") or (series_script.get("story_blueprint") or {}).get("lingering_anomaly", "")

        anom_note = f" | Kejanggalan berkesan: {anomaly}" if anomaly else ""
        entry = f"[Part {part_num} - {series_script.get('episode_title', '')}]: {part_summary}{anom_note}"
        prev = state.get("story_summary", "").strip()
        state["story_summary"] = f"{prev}\n{entry}".strip() if prev else entry
        state["last_cliffhanger"] = cliff

        loops = list(state.get("open_loops", []))
        if anomaly and anomaly not in loops:
            loops.append(anomaly)
        if new_loop and new_loop not in loops:
            loops.append(new_loop)
        state["open_loops"] = loops[-5:]
        state["current_part"] = part_num + 1
        state["completed_series_ids"] = completed_ids
        state["completed_series_titles"] = completed_titles

        self.save_series_state(state)
        return state
