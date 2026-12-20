from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
import re
from config import CHARACTERS_FILE, HISTORY_FILE, RECURRING_MOTIFS, SERIES_STATE_FILE, VOICE_PRESETS


MAX_HISTORY_RECORDS = 2000

_TITLE_STOP_WORDS = {
    "yang", "di", "ke", "dari", "dan", "atau", "untuk", "ini", "itu", "pada",
    "dengan", "saat", "pas", "gue", "aku", "kamu", "lu", "nya", "lagi",
    "tapi", "namun", "ternyata", "tiba", "sudah", "udah", "karena", "semua",
    "orang", "setiap", "selalu", "dalam", "bisa", "cara", "part", "series",
    "full", "story", "versi", "kisah", "cerita", "malah", "cuma", "jadi",
    "hanya", "tidak", "nggak", "bakal", "satu", "dua", "tiga", "kota", "malam",
    "dunia", "hidup", "sendiri", "diri", "rahasia", "misteri", "aneh",
    "lalu", "kali", "hari", "kata", "suara", "pintu", "kamar", "rumah",
    "baru", "lama", "pagi", "siang", "sore", "tengah", "awal", "akhir",
    "balik", "tanpa", "hampir", "sempat", "ketika", "sebelum", "sesudah",
    "pernah", "ingin", "mau", "butuh", "harus", "seluruh", "banyak", "sedikit",
    "akan", "gagal", "membuat", "pertama", "sebagai", "tak", "terakhir",
    "ada", "berubah", "keluar", "menjadi", "ruang", "mulai", "bunyi",
    "kecil", "besar", "tempat", "bagian", "benda", "tahu", "melihat",
    "mendengar", "menemukan", "memberi", "mengambil",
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


_WEAK_CLUSTER_WORDS = {
    "kota", "malam", "kepala", "jam", "waktu", "ulang", "berhenti", "mundur",
    "besok", "kemarin", "detik", "menit", "edit", "chat", "hewan", "lantai",
    "hotel", "orang", "angka", "minus", "status", "bayangan",
}


DETAIL_COOLDOWN_DAYS = 14
DEFAULT_COOLDOWN_DETAIL_PHRASES = (
    "polisi bangka belitung",
    "bangka belitung",
    "cahaya emas tipis",
    "frekuensi radio",
)
_KNOWN_RECURRING_PHRASES = DEFAULT_COOLDOWN_DETAIL_PHRASES + (
    "ujian kepolisian",
    "pasal fiktif",
    "kafe futuristik",
    "hologram melayang",
)


def extract_recurring_detail_phrases(text: str) -> set:
    """Ekstrak frasa/detail lokasi/visual spesifik berulang untuk cooldown lintas batch 14 hari."""
    raw = str(text or "")
    low = re.sub(r"\s+", " ", raw).strip().lower()
    hits = {p for p in _KNOWN_RECURRING_PHRASES if p in low}
    # Tangkap entitas 2+ kata berkapital seperti 'Polisi Bangka Belitung' atau 'Mal Anggrek'
    for m in re.findall(r"\b(?:polisi|polres|polda|kota|provinsi|mal|mall|kafe|gedung|jalan)\s+[a-z]{3,}(?:\s+[a-z]{3,})?", low):
        if len(m.split()) >= 2:
            hits.add(m.strip())
    return hits


def get_active_cooldown_details(history_data: dict = None, as_of_date: str = "") -> list:
    """Kembalikan daftar frasa/detail dalam masa cooldown 14 hari agar tidak diulang lintas batch."""
    active = list(DEFAULT_COOLDOWN_DETAIL_PHRASES)
    if not isinstance(history_data, dict):
        return active
    ref_str = as_of_date or date.today().isoformat()
    try:
        ref_d = date.fromisoformat(ref_str)
    except (ValueError, TypeError):
        ref_d = date.today()
    cooldowns = history_data.get("detail_cooldowns") or {}
    if isinstance(cooldowns, dict):
        for phrase, meta in cooldowns.items():
            until_str = str(meta.get("cooldown_until", "") if isinstance(meta, dict) else meta or "").strip()
            try:
                until_d = date.fromisoformat(until_str)
                if ref_d <= until_d and phrase not in active:
                    active.append(phrase)
            except (ValueError, TypeError):
                pass
    return active


def update_detail_cooldowns(history_data: dict, scripts: list, wib_date_str: str) -> dict:
    """Jika detail/frasa muncul di 2 batch beruntun, masukkan cooldown history 14 hari."""
    if not isinstance(history_data, dict):
        return {}
    try:
        cur_d = date.fromisoformat(wib_date_str or date.today().isoformat())
    except (ValueError, TypeError):
        cur_d = date.today()
    until_str = (cur_d + timedelta(days=DETAIL_COOLDOWN_DAYS)).isoformat()

    recent_batch_phrases = set(history_data.get("last_batch_phrases") or [])
    cur_phrases = set()
    for sc in scripts or []:
        if not isinstance(sc, dict):
            continue
        blob = " ".join([
            str(sc.get("title") or ""),
            str(sc.get("premise") or ""),
            " ".join(str(s.get("voiceover") or "") for s in (sc.get("scenes") or [])),
        ])
        cur_phrases.update(extract_recurring_detail_phrases(blob))

    cooldowns = dict(history_data.get("detail_cooldowns") or {})
    # Bersihkan cooldown kadaluarsa (>14 hari)
    for k in list(cooldowns.keys()):
        try:
            if cur_d > date.fromisoformat(str((cooldowns[k] or {}).get("cooldown_until", ""))):
                cooldowns.pop(k, None)
        except (ValueError, TypeError):
            pass

    repeated = cur_phrases & recent_batch_phrases
    for phrase in repeated:
        cooldowns[phrase] = {"cooldown_until": until_str, "triggered_on": wib_date_str}
    history_data["detail_cooldowns"] = cooldowns
    history_data["last_batch_phrases"] = sorted(cur_phrases)
    return cooldowns


def extract_concept_motifs(text: str) -> set:
    words = set(re.findall(r"[a-z0-9]+", str(text or "").lower()))
    matched = set()
    for cluster_name, keywords in CONCEPT_CLUSTERS.items():
        hits = words & keywords
        # Cocok hanya bila >=2 kata kunci rumpun atau >=1 kata kunci spesifik (bukan kata umum)
        if len(hits) >= 2 or (len(hits) == 1 and next(iter(hits)) not in _WEAK_CLUSTER_WORDS):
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


_FP_SETTING_RULES = (
    ("arsip", ("gedung arsip", "meja arsip", "ruang arsip", "berkas arsip", "brankas")),
    ("sekolah", ("sekolah", "kelas", "aula", "ujian", "ekskul", "gerbang sekolah", "ketua geng", "murid")),
    ("warteg", ("warteg", "warung makan", "warung", "lauk", "nota", "kasir", "toko roti", "oven")),
    ("konser", ("gedung konser", "piano", "tuts", "panggung", "senar", "komponis")),
    ("stasiun", ("stasiun", "kereta", "gerbong", "masinis", "peron", "terowongan")),
    ("laut", ("mercusuar", "kapal", "ombak", "waduk", "bendungan", "penyelam", "pelabuhan", "dermaga")),
    ("asrama", ("asrama", "koridor", "kamar 307", "kamar tiga nol tujuh", "penjaga koridor")),
    ("lift", ("lift", "lantai minus", "belum dibangun", "tombol lantai")),
    ("kantor", ("kantor", "ceo", "hrd", "meeting", "ruang rapat", "menara server")),
    ("hutan", ("hutan", "gunung", "beruang", "ban bus", "bengkel", "tanjakan")),
    ("rumah", ("kosan", "kamar", "rumah", "dapur", "kulkas", "cermin", "kamar mandi")),
)

_FP_TRIGGER_RULES = (
    ("aplikasi", ("aplikasi", "slider", "undo", "ponsel", "notif", "chat", "saldo")),
    ("segel_kakek", ("catatan kakek", "buku catatan", "segel", "pusaran")),
    ("brankas_sandi", ("brankas", "kode sandi", "peti baja", "dial putar")),
    ("jam_waktu", ("jam tangan", "jam menara", "jam dinding", "koin", "bersin", "membeku", "mengulang waktu", "mundur")),
    ("sinyal_suara", ("morse", "sinyal kapal", "tuts", "nada", "gema", "siaran radio", "piano")),
    ("benda_lukisan", ("lukisan", "sketsa", "kanvas", "pernis")),
    ("paket_usia", ("kotak hitam", "penukar usia", "paket", "kurir", "kapur")),
    ("kuliner_nota", ("warteg", "toko roti", "menu", "nota", "sop hangat", "roti")),
    ("hewan", ("kucing", "anjing", "beruang")),
    ("bohong_kocak", ("bohong", "dinosaurus", "t-rex")),
    ("angka_kepala", ("angka keberuntungan", "skor kejujuran", "pajak huruf", "ktp", "aura")),
    ("cermin_bayangan", ("pantulan", "bayangan hitam", "cermin")),
)

_FP_FIGURE_RULES = (
    ("pembully", ("ketua geng", "mengejek", "pembully", "meremehkan")),
    ("rekan", ("rekan kerja", "sahabat", "bimo", "teman", "asisten", "mitra")),
    ("kakek", ("kakek", "nenek", "leluhur", "ayah", "paman")),
    ("penjaga", ("penjaga koridor", "mandor", "sopir", "satpam", "komandan", "pemburu")),
    ("pelanggan", ("pelanggan", "pemuda", "tamu", "pembeli", "bapak berjas")),
    ("keluarga_intim", ("suami", "adik", "ibu", "kakak")),
    ("bos", ("bos", "ceo", "kepala sekolah", "wardana", "mr. zero")),
    ("tetangga_warga", ("tetangga", "pasukan kucing", "hewan komplek", "warga")),
)

_FP_CLIMAX_RULES = (
    ("pusaran_ledakan", ("pusaran ungu", "pusaran", "ledakan", "cahaya emas", "anti-materi")),
    ("alarm_sirene", ("alarm", "sirene", "patroli", "polisi", "membakar berkas", "ditangkap")),
    ("komedi_balik", ("sosis", "salmon", "kocheng", "t-rex", "ditertawakan", "bertepuk tangan")),
    ("penyelamatan", ("selamat", "menyelamatkan", "rem", "oksigen", "bagasi", "kawat", "lonceng")),
    ("pengorbanan_moral", ("menolak", "ikhlas", "memaafkan", "membatalkan", "janji", "nota", "komponis")),
    ("tanda_tangan_waktu", ("tanda tangan", "sepuluh tahun", "rekaman sembilan", "2016", "dua ribu enam belas")),
)

_FP_LOCATION_RULES = (
    ("lapangan_sekolah", ("lapangan", "halaman sekolah", "gerbang", "atap sekolah", "aula")),
    ("ruang_arsip", ("ruang arsip", "meja arsip", "brankas", "tirai")),
    ("ruang_server", ("ruang server", "ruang kendali", "menara server", "bungker")),
    ("panggung_konser", ("panggung", "dinding panggung", "gedung konser")),
    ("hutan_tanjakan", ("hutan", "tanjakan", "bengkel")),
    ("waduk_laut", ("waduk", "bendungan", "dasar waduk", "selat", "mercusuar", "dermaga")),
    ("stasiun_rel", ("stasiun", "gerbong", "terowongan", "rel", "koridor")),
    ("dapur_warung", ("dapur", "warteg", "toko roti", "kasir")),
    ("kamar_rumah", ("kamar mandi", "ruang tamu", "kosan", "laci")),
    ("kantor_plaza", ("kantor", "supermarket", "kafe", "kota")),
)

_BEAT_VERBS = (
    "lapor", "buka", "kunci", "curi", "temukan", "pecah", "padam", "lari",
    "kabur", "kejar", "ejek", "ledak", "selamat", "bakar", "tangkap", "tolong",
    "geser", "tekan", "baca", "dengar", "ketuk", "potret", "sembunyi", "serang",
    "balas", "akui", "hapus", "putar", "tarik", "dorong", "tulis", "tutup",
)


def _dominant_slot(low: str, rules: tuple, default: str = "lainnya") -> str:
    best_name = default
    best_hits = 0
    for slot_name, keywords in rules:
        hits = 0
        for kw in keywords:
            pat = r"\b" + re.escape(kw) + r"\b"
            hits += len(re.findall(pat, low))
        if hits > best_hits:
            best_hits = hits
            best_name = slot_name
    return best_name


def _beat_signature(low: str, pacing_map: list = None) -> str:
    tokens = re.findall(r"[a-z0-9]+", low)
    if not tokens:
        return "empty"
    n = max(1, len(tokens) // 3)
    thirds = [
        " ".join(tokens[:n]),
        " ".join(tokens[n : 2 * n]),
        " ".join(tokens[2 * n :]),
    ]
    sig_parts = []
    for chunk in thirds:
        found = [v for v in _BEAT_VERBS if v in chunk][:4]
        sig_parts.append("-".join(found) if found else "none")
    tempo_sig = ""
    if isinstance(pacing_map, list) and pacing_map:
        tempo_sig = "|" + "-".join(str(p.get("tempo", "")[:1]) for p in pacing_map[:12] if isinstance(p, dict))
    raw_sig = "/".join(sig_parts) + tempo_sig
    return hashlib.sha1(raw_sig.encode("utf-8")).hexdigest()[:10]


def extract_story_fingerprint(vo_text: str, pacing_map: list = None) -> dict:
    """Sidik jari kerangka cerita dari VO final (6 slot struktural, bukan judul/premis)."""
    low = str(vo_text or "").lower()
    return {
        "setting": _dominant_slot(low, _FP_SETTING_RULES, default="umum"),
        "trigger": _dominant_slot(low, _FP_TRIGGER_RULES, default="umum"),
        "key_figure": _dominant_slot(low, _FP_FIGURE_RULES, default="mandiri"),
        "climax_mechanism": _dominant_slot(low, _FP_CLIMAX_RULES, default="resolusi"),
        "climax_location": _dominant_slot(low, _FP_LOCATION_RULES, default="umum"),
        "beat_signature": _beat_signature(low, pacing_map=pacing_map),
    }


def fingerprint_similarity(a: dict, b: dict) -> float:
    """0.0-1.0. >=0.6 = kerangka sama (tolak), 0.4-0.6 = peringatan."""
    if not isinstance(a, dict) or not isinstance(b, dict):
        return 0.0
    keys = ("setting", "trigger", "key_figure", "climax_mechanism", "climax_location")
    hits = 0.0
    for k in keys:
        va = str(a.get(k) or "")
        vb = str(b.get(k) or "")
        if va and vb and va not in ("umum", "mandiri", "resolusi") and va == vb:
            hits += 1.0
    score = hits / float(len(keys))
    if a.get("beat_signature") and a.get("beat_signature") == b.get("beat_signature"):
        score += 0.2
    return round(min(1.0, score), 3)


RETIRED_CHARACTER_NAMES = {"nadia", "raka", "bimo"}
NADIA_COOLDOWN_VIDEOS = 5

# Daftar 12 Protagonis Siap Pakai (Roster Resmi §3 perluasan-character-video.md)
CHARACTER_ROSTER = (
    {
        "id": "sinta",
        "name": "Sinta",
        "age": 18,
        "age_group": "remaja",
        "gender": "female",
        "hair": "rambut bob sebahu hitam, jepit kuning",
        "outfit": "sweater krem, celana cokelat",
        "outfit_variant": "seragam sekolah",
        "accessory": "tas selempang kecil",
        "physique": "ramping ekspresif, tinggi sedang",
        "personality": "penasaran, gampang panik tapi cepat mikir",
        "voice_preset": "female_expressive",
        "voice_profile": {"preset": "cewek_santai", "rate_offset": "+2%", "pitch_offset": "+2Hz", "desc": "cewek muda, ekspresif"},
        "genres": ("sekolah", "misteri", "horor ringan", "fantasi"),
        "avoid_heavy_horror": False,
        "character_sheet": "Sinta, 18-year-old Indonesian teenage girl, sleek shoulder-length black bob hair with bright yellow hairclip, cream knit sweater, brown trousers, small brown crossbody bag, slender alert posture",
        "character_sheet_id": "Sinta, 18 tahun, rambut bob sebahu hitam dengan jepit kuning, sweater krem celana cokelat, tas selempang kecil, postur ramping ekspresif",
    },
    {
        "id": "galih",
        "name": "Galih",
        "age": 19,
        "age_group": "remaja",
        "gender": "male",
        "hair": "rambut keriting pendek hitam",
        "outfit": "kemeja flanel merah-hitam terbuka, kaos putih",
        "outfit_variant": "kaos dan jaket jeans hitam",
        "accessory": "gelang tali di pergelangan",
        "physique": "kulit sawo matang, atletis santai",
        "personality": "santai, sok berani, humoris",
        "voice_preset": "male_energetic",
        "voice_profile": {"preset": "cowok_gaul", "rate_offset": "+2%", "pitch_offset": "+0Hz", "desc": "cowok muda, santai"},
        "genres": ("komedi", "absurd", "petualangan", "aksi"),
        "avoid_heavy_horror": False,
        "character_sheet": "Galih, 19-year-old tan Indonesian young man, short curly black hair, open red-and-black flannel shirt over crisp white tee, woven rope wristband, casual relaxed athletic build",
        "character_sheet_id": "Galih, 19 tahun, rambut keriting pendek kulit sawo matang, kemeja flanel merah-hitam terbuka dan kaos putih, gelang tali, postur santai",
    },
    {
        "id": "alya",
        "name": "Alya",
        "age": 20,
        "age_group": "mahasiswa",
        "gender": "female",
        "hair": "hijab biru muda pastel rapi",
        "outfit": "tunik biru tua, celana kulot krem",
        "outfit_variant": "gamis santai pastel",
        "accessory": "kacamata bingkai tipis",
        "physique": "tinggi ramping, sikap tenang",
        "personality": "tenang, teliti, pengamat tajam",
        "voice_preset": "female_expressive",
        "voice_profile": {"preset": "cewek_santai", "rate_offset": "-2%", "pitch_offset": "+0Hz", "desc": "cewek muda, lembut tapi tegas"},
        "genres": ("misteri", "drama", "psikologis", "thriller"),
        "avoid_heavy_horror": False,
        "character_sheet": "Alya, 20-year-old Indonesian college woman, neat pastel light-blue hijab, thin wire-framed glasses, modest navy tunic and cream culottes, poised slender observant posture",
        "character_sheet_id": "Alya, 20 tahun, hijab biru muda pastel, tunik biru tua dan kulot krem, kacamata tipis, postur tenang pengamat",
    },
    {
        "id": "fajar",
        "name": "Fajar",
        "age": 17,
        "age_group": "remaja",
        "gender": "male",
        "hair": "rambut cepak rapi hitam",
        "outfit": "hoodie hijau army",
        "outfit_variant": "seragam pramuka/sekolah",
        "accessory": "jam tangan digital besar",
        "physique": "tegak kaku, wajah serius",
        "personality": "disiplin, kaku, gampang gugup kalau rencana berantakan",
        "voice_preset": "male_energetic",
        "voice_profile": {"preset": "cowok_gaul", "rate_offset": "+0%", "pitch_offset": "+2Hz", "desc": "cowok remaja, agak tegang"},
        "genres": ("komedi situasi", "sci-fi", "sekolah", "misteri"),
        "avoid_heavy_horror": False,
        "character_sheet": "Fajar, 17-year-old Indonesian high school boy, neat short buzzcut hair, olive army-green hoodie, oversized black digital wristwatch, stiff upright nervous posture",
        "character_sheet_id": "Fajar, 17 tahun, rambut cepak rapi, hoodie hijau army, jam tangan digital besar, postur tegak gugup",
    },
    {
        "id": "rania",
        "name": "Rania",
        "age": 26,
        "age_group": "pekerja_muda",
        "gender": "female",
        "hair": "rambut panjang bergelombang cokelat diikat rendah",
        "outfit": "blazer abu-abu, kemeja putih",
        "outfit_variant": "kaos dan cardigan di rumah",
        "accessory": "ID card kantor di leher",
        "physique": "tegap profesional, sorot tajam",
        "personality": "ambisius, skeptis",
        "voice_preset": "female_energetic",
        "voice_profile": {"preset": "cewek_dramatis", "rate_offset": "+0%", "pitch_offset": "-2Hz", "desc": "cewek dewasa, tegas"},
        "genres": ("thriller", "kantor", "misteri kota", "sosial"),
        "avoid_heavy_horror": False,
        "character_sheet": "Rania, 26-year-old Indonesian career woman, wavy brown hair tied low, sharp tailored gray blazer over crisp white blouse, office lanyard ID badge around neck, confident upright posture",
        "character_sheet_id": "Rania, 26 tahun, rambut panjang bergelombang cokelat diikat rendah, blazer abu dan kemeja putih, ID card kantor di leher, postur tegas",
    },
    {
        "id": "dimas",
        "name": "Dimas",
        "age": 28,
        "age_group": "pekerja_muda",
        "gender": "male",
        "hair": "rambut pendek rapi, janggut tipis",
        "outfit": "jaket kulit cokelat, jeans gelap",
        "outfit_variant": "kemeja lengan digulung",
        "accessory": "kunci motor selalu di tangan",
        "physique": "bahu bidang tegap, tatapan tenang",
        "personality": "cuek, setia kawan",
        "voice_preset": "male_narrator",
        "voice_profile": {"preset": "cowok_dramatis", "rate_offset": "-2%", "pitch_offset": "-3Hz", "desc": "cowok dewasa, berat santai"},
        "genres": ("aksi", "jalanan", "misteri kota", "thriller"),
        "avoid_heavy_horror": False,
        "character_sheet": "Dimas, 28-year-old Indonesian man, neat short dark hair with light trimmed stubble, weathered brown leather jacket and dark jeans, silver motorbike key clutched in hand, broad-shouldered calm build",
        "character_sheet_id": "Dimas, 28 tahun, rambut pendek rapi janggut tipis, jaket kulit cokelat jeans gelap, kunci motor di tangan, bahu bidang",
    },
    {
        "id": "maya",
        "name": "Maya",
        "age": 24,
        "age_group": "pekerja_muda",
        "gender": "female",
        "hair": "rambut pirang cat sebahu dengan poni",
        "outfit": "dress santai motif polos, sneakers putih",
        "outfit_variant": "apron kafe cokelat",
        "accessory": "anting hoop kecil emas",
        "physique": "lincah ceria, senyum ekspresif",
        "personality": "ceria, impulsif",
        "voice_preset": "female_energetic",
        "voice_profile": {"preset": "cewek_santai", "rate_offset": "+5%", "pitch_offset": "+4Hz", "desc": "cewek muda, ceria cepat"},
        "genres": ("komedi", "slice of life", "fantasi", "kuliner"),
        "avoid_heavy_horror": False,
        "character_sheet": "Maya, 24-year-old Indonesian young woman, dyed blonde shoulder-length hair with bangs, cheerful casual pastel dress and white sneakers, small gold hoop earrings, lively bright expression",
        "character_sheet_id": "Maya, 24 tahun, rambut pirang sebahu berponi, dress santai dan sneakers putih, anting hoop kecil, lincah ceria",
    },
    {
        "id": "bima",
        "name": "Bima",
        "age": 30,
        "age_group": "dewasa",
        "gender": "male",
        "hair": "kepala botak bersih mengilap",
        "outfit": "kemeja batik cokelat lengan pendek",
        "outfit_variant": "kaos polos dan sarung di rumah",
        "accessory": "kacamata baca bertengger di kepala",
        "physique": "badan gempal ramah",
        "personality": "sabar, humor bapak-bapak",
        "voice_preset": "male_narrator",
        "voice_profile": {"preset": "cowok_dramatis", "rate_offset": "-4%", "pitch_offset": "-2Hz", "desc": "cowok dewasa, hangat"},
        "genres": ("komedi keluarga", "horor kampung", "sosial", "drama"),
        "avoid_heavy_horror": False,
        "character_sheet": "Bima, 30-year-old stocky cheerful Indonesian man, clean bald head, short-sleeve warm brown batik pattern shirt, reading glasses perched atop forehead, warm friendly stocky build",
        "character_sheet_id": "Bima, 30 tahun, botak, kemeja batik lengan pendek cokelat, kacamata baca di kepala, badan gempal ramah",
    },
    {
        "id": "bu_ratna",
        "name": "Bu Ratna",
        "age": 52,
        "age_group": "paruh_baya",
        "gender": "female",
        "hair": "sanggul kecil rapi beruban sebagian",
        "outfit": "kebaya santai hijau lumut, kain batik",
        "outfit_variant": "daster dan celemek warung",
        "accessory": "kacamata berantai di leher",
        "physique": "tegas berwibawa, gerak mantap",
        "personality": "tegas, hafal semua gosip kampung",
        "voice_preset": "female_expressive",
        "voice_profile": {"preset": "cewek_dramatis", "rate_offset": "-5%", "pitch_offset": "-4Hz", "desc": "cewek paruh baya, berwibawa"},
        "genres": ("misteri kampung", "drama", "kuliner", "warteg"),
        "avoid_heavy_horror": False,
        "character_sheet": "Bu Ratna, 52-year-old Indonesian woman, graying black hair tied in neat traditional small bun, moss-green cotton kebaya blouse and batik wrap skirt, chained reading glasses resting over chest, stern authoritative stance",
        "character_sheet_id": "Bu Ratna, 52 tahun, sanggul kecil beruban sebagian, kebaya santai hijau kain batik, kacamata rantai, postur berwibawa",
    },
    {
        "id": "pak_haji_usman",
        "name": "Pak Haji Usman",
        "age": 63,
        "age_group": "tua",
        "gender": "male",
        "hair": "peci hitam dan jenggot putih pendek",
        "outfit": "baju koko putih bersih, sarung kotak gelap",
        "outfit_variant": "jaket tebal malam hari",
        "accessory": "tongkat kayu berukir",
        "physique": "kurus teguh, tatapan dalam",
        "personality": "tenang, misterius, sedikit bicara",
        "voice_preset": "male_narrator",
        "voice_profile": {"preset": "cowok_dramatis", "rate_offset": "-8%", "pitch_offset": "-6Hz", "desc": "cowok tua, pelan dalam"},
        "genres": ("horor religi", "misteri", "survival", "kampung"),
        "avoid_heavy_horror": False,
        "character_sheet": "Pak Haji Usman, 63-year-old dignified Indonesian elder man, crisp black velvet peci cap, neatly trimmed short white beard, clean white koko tunic and dark checkered sarong, carved wooden walking cane",
        "character_sheet_id": "Pak Haji Usman, 63 tahun, peci hitam dan jenggot putih pendek, baju koko putih dan sarung gelap, tongkat kayu",
    },
    {
        "id": "oma_lina",
        "name": "Oma Lina",
        "age": 70,
        "age_group": "tua",
        "gender": "female",
        "hair": "rambut putih keriting pendek",
        "outfit": "blus motif bunga pastel, celana bahan abu",
        "outfit_variant": "piyama dan syal rajut",
        "accessory": "tas rajut krem di lengan",
        "physique": "kecil lincah, mata tajam berbinar",
        "personality": "cerewet, ingatannya tajam soal masa lalu",
        "voice_preset": "female_expressive",
        "voice_profile": {"preset": "cewek_santai", "rate_offset": "-3%", "pitch_offset": "+0Hz", "desc": "cewek tua, lincah"},
        "genres": ("drama keluarga", "misteri nostalgia", "waktu", "arsitektur"),
        "avoid_heavy_horror": False,
        "character_sheet": "Oma Lina, 70-year-old sprightly Indonesian grandmother, short curly snow-white hair, pastel floral cotton blouse and gray tailored trousers, cream knitted handbag hooked over wrist, sharp bright eyes",
        "character_sheet_id": "Oma Lina, 70 tahun, rambut putih keriting pendek, blus bunga pastel celana abu, tas rajut, kecil lincah",
    },
    {
        "id": "kiki",
        "name": "Kiki",
        "age": 10,
        "age_group": "anak",
        "gender": "female",
        "hair": "rambut hitam dikuncir dua",
        "outfit": "kaos kuning cerah, overall jeans biru",
        "outfit_variant": "piyama motif bintang",
        "accessory": "ransel dinosaurus hijau kecil",
        "physique": "mungil aktif, pipi ekspresif",
        "personality": "berani, polos, banyak tanya",
        "voice_preset": "female_energetic",
        "voice_profile": {"preset": "cewek_santai", "rate_offset": "+4%", "pitch_offset": "+6Hz", "desc": "anak cewek, polos semangat"},
        "genres": ("petualangan anak", "komedi keluarga", "fantasi ringan", "hewan"),
        "avoid_heavy_horror": True,
        "character_sheet": "Kiki, 10-year-old Indonesian child girl, playful black twin pigtails, bright yellow t-shirt under blue denim overalls, small green dinosaur backpack, wide curious innocent eyes",
        "character_sheet_id": "Kiki, 10 tahun, rambut dikuncir dua, kaos kuning dan overall jeans, ransel dinosaurus, mungil berani polos",
    },
)

SUPPORTING_ROSTER = (
    {
        "name": "Tio",
        "age": 18,
        "desc": "Tio (18yo friend with tied long hair, black band shirt, headphones around neck)",
        "voice_profile": {"preset": "cowok_gaul", "rate_offset": "+4%", "pitch_offset": "+2Hz", "desc": "sahabat telat tapi sigap"},
    },
    {
        "name": "Wulan",
        "age": 25,
        "desc": "Wulan (25yo rational nurse sister with long straight black hair in neat clinic uniform)",
        "voice_profile": {"preset": "cewek_santai", "rate_offset": "-2%", "pitch_offset": "+0Hz", "desc": "penyeimbang rasional"},
    },
    {
        "name": "Pak RT",
        "age": 55,
        "desc": "Pak RT (55yo neighborhood chief with thick mustache, khaki safari shirt, walkie-talkie on belt)",
        "voice_profile": {"preset": "cowok_dramatis", "rate_offset": "-5%", "pitch_offset": "-4Hz", "desc": "otoritas kampung"},
    },
)

ANTAGONIST_ROSTER = (
    {
        "name": "Sosok Berjas Abu",
        "age": 42,
        "silent": False,
        "desc": "Sosok Berjas Abu (shadow-veiled face, crisp gray tailored suit, black leather gloves)",
        "voice_profile": {"preset": "cowok_dramatis", "rate_offset": "-10%", "pitch_offset": "-6Hz", "desc": "cowok dewasa, sangat tenang"},
    },
    {
        "name": "Ibu Kos Misterius",
        "age": 62,
        "silent": False,
        "desc": "Ibu Kos Misterius (60s woman with tight dark hair bun, black kebaya, heavy iron keys at waist)",
        "voice_profile": {"preset": "cewek_dramatis", "rate_offset": "-8%", "pitch_offset": "-5Hz", "desc": "cewek tua, pelan mengancam"},
    },
    {
        "name": "Anak Kecil Berpayung Merah",
        "age": 8,
        "silent": True,
        "desc": "Anak Kecil Berpayung Merah (small silhouette holding wide-open crimson umbrella hiding face — SFX tawa jauh saja, tanpa dialog VO)",
        "voice_profile": None,
    },
)


def _norm_char_name(name_or_sheet: str) -> str:
    raw = re.sub(
        r"^(?:hero|ally|villain|protagonist|antagonist|supporting|pendukung|antagonis)\s*:\s*",
        "",
        str(name_or_sheet or ""),
        flags=re.IGNORECASE,
    ).split(",")[0].strip()
    toks = [t.lower() for t in re.findall(r"[A-Za-z]+", raw) if t.lower() not in {"pak", "bu", "mbah", "tuan", "oma", "haji", "mr"}]
    return toks[0] if toks else (raw.split()[0].lower() if raw else "")


def find_roster_character(name_or_sheet: str) -> dict:
    key = _norm_char_name(name_or_sheet)
    full_low = str(name_or_sheet or "").split(",")[0].strip().lower()
    for ch in CHARACTER_ROSTER:
        if ch["name"].lower() == full_low or _norm_char_name(ch["name"]) == key:
            return dict(ch)
    return {}


def _detect_age_group(blob: str, age_num: int = None) -> str:
    if age_num is not None:
        if age_num <= 12:
            return "anak"
        if age_num <= 20:
            return "remaja"
        if age_num <= 29:
            return "pekerja_muda"
        if age_num <= 45:
            return "dewasa"
        if age_num <= 60:
            return "paruh_baya"
        return "tua"
    m_age = re.search(r"\b(\d{1,2})\s*(?:-?\s*year|\s*yo|\s*tahun)\b", blob)
    if m_age:
        return _detect_age_group(blob, int(m_age.group(1)))
    if any(k in blob for k in ("grandmother", "elder", "70", "63", "65")):
        return "tua"
    if any(k in blob for k in ("52", "58", "middle-aged", "paruh baya")):
        return "paruh_baya"
    if any(k in blob for k in ("career woman", "office woman", "driver", "diver", "restorer", "mechanic", "baker")):
        return "pekerja_muda"
    if any(k in blob for k in ("child", "kid")):
        return "anak"
    return "remaja"


def extract_visual_fingerprint(character_sheet: str, character_profile: dict = None) -> dict:
    """Sidik jari visual 7 sumbu dari character_sheet / profil tokoh (§2 & §5)."""
    prof = character_profile if isinstance(character_profile, dict) else {}
    raw_sheet = str(character_sheet or prof.get("character_sheet") or "").strip()
    if not prof and raw_sheet:
        prof = find_roster_character(raw_sheet)

    if prof and prof.get("name"):
        return {
            "name": str(prof.get("name", "")).strip().lower(),
            "age_group": str(prof.get("age_group") or _detect_age_group(raw_sheet.lower(), prof.get("age"))),
            "hair": str(prof.get("hair", "")).strip().lower(),
            "outfit": str(prof.get("outfit", "")).strip().lower(),
            "accessory": str(prof.get("accessory", "")).strip().lower(),
            "physique": str(prof.get("physique", "")).strip().lower(),
            "personality_voice": f"{prof.get('gender', '')}|{prof.get('personality', '')}|{((prof.get('voice_profile') or {}).get('desc', ''))}".strip().lower(),
        }

    low = raw_sheet.lower()
    name_part = raw_sheet.split(",")[0].strip().lower()
    hair_rules = (
        ("ponytail", ("ponytail",)),
        ("bob_hairclip", ("bob", "hairclip")),
        ("curly_short", ("curly",)),
        ("hijab", ("hijab",)),
        ("buzzcut", ("buzzcut", "tidy short hair", "short dark hair", "spiky")),
        ("wavy_tied", ("tied low", "wavy")),
        ("blonde_bangs", ("blonde", "bangs")),
        ("bald", ("bald",)),
        ("gray_bun", ("bun", "graying")),
        ("peci_beard", ("peci", "white beard")),
        ("white_curly", ("snow-white", "curly")),
        ("twin_pigtails", ("pigtails", "dikuncir")),
    )
    outfit_rules = (
        ("denim_jacket", ("denim jacket", "denim overshirt", "jaket denim")),
        ("cream_sweater", ("cream", "sweater")),
        ("red_flannel", ("flanel", "flannel")),
        ("navy_tunic", ("tunic", "culottes")),
        ("army_hoodie", ("army-green hoodie", "olive green hoodie", "maroon hoodie", "white hoodie", "hoodie")),
        ("gray_blazer", ("blazer",)),
        ("leather_jacket", ("leather jacket",)),
        ("pastel_dress", ("dress", "sneakers")),
        ("batik_shirt", ("batik",)),
        ("kebaya", ("kebaya",)),
        ("koko_sarong", ("koko", "sarong")),
        ("floral_blouse", ("floral", "blouse")),
        ("yellow_overall", ("overall", "pinafore")),
        ("varsity", ("varsity",)),
        ("trench_coat", ("trench coat",)),
        ("apron", ("apron",)),
    )
    acc_rules = (
        ("hairclip", ("hairclip", "jepit")),
        ("crossbody_bag", ("crossbody bag", "sling", "pouch", "bag")),
        ("rope_bracelet", ("wristband", "gelang")),
        ("glasses", ("glasses", "spectacles", "monocle", "kacamata")),
        ("digital_watch", ("wristwatch", "watch")),
        ("id_card", ("lanyard", "id badge", "id card")),
        ("motorbike_key", ("motorbike key", "kunci")),
        ("hoop_earrings", ("earrings",)),
        ("wooden_cane", ("cane", "tongkat")),
        ("dino_backpack", ("backpack", "ransel")),
        ("flashlight", ("flashlight",)),
    )
    phys_rules = (
        ("stocky", ("stocky", "gempal")),
        ("broad_athletic", ("broad", "athletic", "bidang")),
        ("elder_dignified", ("elder", "grandmother", "weathered", "dignified")),
        ("child_small", ("child", "mungil")),
        ("slender_tall", ("slender", "tall", "ramping", "upright")),
    )
    gender = "female" if any(k in low for k in ("girl", "woman", "grandmother", "female", "she ", "hijab")) else ("male" if any(k in low for k in ("boy", "man", "elder man", "male", "he ")) else "neutral")
    return {
        "name": name_part,
        "age_group": _detect_age_group(low),
        "hair": _dominant_slot(low, hair_rules, default="umum"),
        "outfit": _dominant_slot(low, outfit_rules, default="umum"),
        "accessory": _dominant_slot(low, acc_rules, default="umum"),
        "physique": _dominant_slot(low, phys_rules, default="umum"),
        "personality_voice": gender,
    }


def visual_fingerprint_key(fp: dict) -> str:
    if not isinstance(fp, dict):
        return ""
    return f"{fp.get('name', '')}|{fp.get('hair', '')}|{fp.get('outfit', '')}".strip().lower()


def count_visual_axis_differences(fp_a: dict, fp_b: dict) -> tuple:
    """Hitung jumlah sumbu variasi yang berbeda dari 7 sumbu (§2)."""
    if not isinstance(fp_a, dict) or not isinstance(fp_b, dict):
        return 7, ["nama", "umur", "rambut", "pakaian", "aksesoris", "fisik", "kepribadian_suara"]
    axes = (
        ("name", "nama"),
        ("age_group", "umur"),
        ("hair", "rambut"),
        ("outfit", "pakaian"),
        ("accessory", "aksesoris"),
        ("physique", "fisik"),
        ("personality_voice", "kepribadian_suara"),
    )
    diff_labels = []
    for k, label in axes:
        va = str(fp_a.get(k) or "").strip().lower()
        vb = str(fp_b.get(k) or "").strip().lower()
        if va != vb and (va or vb):
            if va != "umum" or vb != "umum":
                diff_labels.append(label)
    return len(diff_labels), diff_labels


def pick_rotated_protagonist(
    niche: str = "",
    story_format: str = "pov_first",
    recent_visual_fps: list = None,
    exclude_names: set = None,
    avoid_heavy_horror: bool = None,
) -> dict:
    """Pilih protagonis terotasi dari roster §3 yang berbeda >=4 sumbu dan lolos aturan anti-duplikat §5."""
    niche_low = str(niche or "").lower()
    if avoid_heavy_horror is None:
        avoid_heavy_horror = any(k in niche_low for k in ("horor", "kematian", "mayat", "darah", "kutukan", "teror", "arwah"))

    recent_items = list(recent_visual_fps or [])
    prev_fp = None
    if recent_items:
        last_item = recent_items[-1]
        prev_fp = last_item.get("visual_fingerprint") if isinstance(last_item, dict) and "visual_fingerprint" in last_item else last_item

    recent3_names = set()
    recent3_keys = set()
    for item in recent_items[-3:]:
        fp = item.get("visual_fingerprint") if isinstance(item, dict) and "visual_fingerprint" in item else item
        if isinstance(fp, dict):
            n_val = str(fp.get("name") or "").strip().lower()
            if n_val:
                recent3_names.add(n_val)
            recent3_keys.add(visual_fingerprint_key(fp))

    blocked_names = set(RETIRED_CHARACTER_NAMES) | {_norm_char_name(n) for n in (exclude_names or set())} | recent3_names

    candidates = []
    for ch in CHARACTER_ROSTER:
        if avoid_heavy_horror and ch.get("avoid_heavy_horror"):
            continue
        c_key = _norm_char_name(ch["name"])
        if c_key in blocked_names or ch["name"].lower() in blocked_names:
            continue
        c_fp = extract_visual_fingerprint(ch["character_sheet"], ch)
        if visual_fingerprint_key(c_fp) in recent3_keys:
            continue
        if prev_fp:
            if c_fp["outfit"] and c_fp["outfit"] == str(prev_fp.get("outfit") or "").lower():
                continue
            diff_cnt, _ = count_visual_axis_differences(c_fp, prev_fp)
            if diff_cnt < 4:
                continue

        score = 0
        for g in ch.get("genres", ()):
            if g in niche_low:
                score += 4
        if story_format == "narrator_third" and ch["age"] >= 26:
            score += 2
        elif story_format == "pov_first" and 17 <= ch["age"] <= 30:
            score += 2
        if prev_fp:
            diff_cnt, _ = count_visual_axis_differences(c_fp, prev_fp)
            score += diff_cnt
        candidates.append((score, ch))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        return dict(candidates[0][1])

    # Fallback paling aman jika mayoritas terblokir
    for ch in CHARACTER_ROSTER:
        if avoid_heavy_horror and ch.get("avoid_heavy_horror"):
            continue
        if _norm_char_name(ch["name"]) not in RETIRED_CHARACTER_NAMES:
            return dict(ch)
    return dict(CHARACTER_ROSTER[0])


def validate_character_rotation(
    character_sheet: str,
    character_profile: dict = None,
    recent_visual_fps: list = None,
    is_series: bool = False,
    series_id: str = "",
    allow_retired_for_own_series: bool = False,
    history_manager=None,
    character_bible: str = "",
) -> list:
    """Validasi rotasi & konsistensi tokoh (§5 & §7): nama pensiun, tabrakan, >=4 sumbu beda, 3 video terakhir."""
    issues = []
    raw_sheet = str(character_sheet or "").strip()
    is_bible_paren = "(" in raw_sheet and len(raw_sheet.split()) >= 6
    if not raw_sheet or (len(raw_sheet.split(",")) < 3 and not is_bible_paren):
        issues.append("Character Sheet kosong atau kurang lengkap (wajib nama, umur, rambut, pakaian, aksesoris/ciri).")
        return issues

    cur_fp = extract_visual_fingerprint(raw_sheet, character_profile)
    lead_tok = _norm_char_name(raw_sheet)
    own_retired_allowed = allow_retired_for_own_series or (
        is_series and series_id in {"aura_nol_kronik", "aplikasi_pengubah_nasib"}
    )

    if not own_retired_allowed and lead_tok in RETIRED_CHARACTER_NAMES:
        issues.append(
            f"Tokoh '{lead_tok.title()}' sedang diistirahatkan/pensiun untuk tokoh baru; pilih tokoh lain dari roster."
        )

    recent_list = list(recent_visual_fps or [])
    prev_entry = None
    for item in reversed(recent_list):
        if isinstance(item, dict) and is_series and series_id and str(item.get("series_id") or "") == series_id:
            continue
        prev_entry = item
        break

    if prev_entry:
        prev_fp = prev_entry.get("visual_fingerprint") if isinstance(prev_entry, dict) and "visual_fingerprint" in prev_entry else prev_entry
        if isinstance(prev_fp, dict):
            if not is_series and cur_fp["name"] and cur_fp["name"] == str(prev_fp.get("name") or "").lower():
                issues.append(f"Standalone mengulang nama tokoh video sebelumnya ('{cur_fp['name']}').")
            if cur_fp["outfit"] and cur_fp["outfit"] != "umum" and cur_fp["outfit"] == str(prev_fp.get("outfit") or "").lower():
                issues.append(f"Outfit '{cur_fp['outfit']}' sama persis dengan video sebelumnya — ganti pakaian khas.")
            diff_cnt, _ = count_visual_axis_differences(cur_fp, prev_fp)
            if diff_cnt < 4:
                issues.append(
                    f"Tokoh baru hanya berbeda di {diff_cnt}/7 sumbu dari video sebelumnya (wajib >= 4 sumbu)."
                )

    cur_key = visual_fingerprint_key(cur_fp)
    for item in recent_list[-3:]:
        if isinstance(item, dict) and is_series and series_id and str(item.get("series_id") or "") == series_id:
            continue
        old_fp = item.get("visual_fingerprint") if isinstance(item, dict) and "visual_fingerprint" in item else item
        if isinstance(old_fp, dict) and cur_key and cur_key == visual_fingerprint_key(old_fp):
            issues.append("Sidik jari visual (nama + rambut + outfit) mengulang 3 video terakhir.")
            break

    # Cooldown Nadia + jaket denim (minimal 5 video)
    if lead_tok == "nadia" and not own_retired_allowed:
        if "denim" in raw_sheet.lower():
            issues.append("Nadia dengan jaket denim wajib diistirahatkan minimal 5 video setelah Aplikasi Merah.")

    if isinstance(history_manager, HistoryManager):
        names_to_check = [lead_tok] if lead_tok else []
        for _, f_tok, _ in extract_character_names_from_bible(character_bible):
            if f_tok.lower() not in names_to_check:
                names_to_check.append(f_tok.lower())
        for nm in names_to_check:
            taken, reason = history_manager.is_character_name_taken(
                nm,
                current_series_id=series_id if is_series else "",
                is_series=is_series,
            )
            if taken:
                issues.append(f"Tabrakan nama di registri: {reason}")
                break
    return issues


def extract_character_names_from_bible(char_bible: str) -> list:
    """Ambil daftar (nama, nama_depan, peran_deskripsi) dari Character Bible bertanda ';'."""
    out = []
    for raw_part in str(char_bible or "").split(";"):
        part = re.sub(
            r"^(?:hero|ally|villain|protagonist|antagonist|supporting|pendukung|antagonis)\s*:\s*",
            "",
            raw_part.strip(),
            flags=re.IGNORECASE,
        ).strip()
        if not part:
            continue
        if "(" in part:
            name = part.split("(", 1)[0].strip()
            role = part.split("(", 1)[1].rstrip(")").strip()
        elif "," in part:
            name = part.split(",", 1)[0].strip()
            role = part.split(",", 1)[1].strip()
        else:
            name = part
            role = ""
        # Abaikan awalan sapaan bila mengecek nama depan unik
        tokens = [t for t in re.findall(r"[A-Za-z]+", name) if t.lower() not in {"pak", "bu", "mbah", "tuan", "principal", "sang", "penjaga", "the"}]
        first_tok = tokens[0] if tokens else (name.split()[0] if name else "")
        if first_tok:
            out.append((name, first_tok, role))
    return out


_STORY_KW_STOPWORDS = _TITLE_STOP_WORDS | {
    "series", "full", "story", "naskah", "serial", "misteri", "rahasia", "kisah",
    "kasus", "cerita", "fenomena", "tragedi", "part", "dua", "tiga", "empat",
    "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh", "tengah", "subuh",
    "pagi", "siang", "sore", "malam", "ketika", "sebelum", "sesudah", "tanpa",
    "sampai", "hingga", "tentang", "punya", "membuat", "bikin", "mulai", "sempat",
    "sebuah", "seorang", "tiba", "tiba-tiba", "mendadak", "hampir", "justru",
    "baru", "lama", "kecil", "besar", "merah", "hitam", "putih", "tua", "muda",
    "benar", "nyata", "sendirian", "terakhir", "pertama", "kedua", "bernama",
    "gue", "nya", "aku", "kamu", "dia", "mereka", "kita", "kami", "adalah",
    "terhadap", "terpaksa", "klimaks", "season", "episode", "balik", "bawah", "atas",
}

_SYNONYM_GROUPS = (
    {"hapus", "menghapus", "terhapus", "hilang", "menghilang", "lenyap"},
    {"detak", "denyut", "detik", "berdetak", "berbunyi", "bunyi"},
    {"kunci", "terkunci", "gembok", "mengunci", "dikunci", "pintu"},
    {"tombol", "sakelar", "panel", "layar", "menu"},
    {"lift", "elevator"},
    {"lantai", "tingkat", "bawah", "ruangan", "dasar"},
    {"tembunyi", "sembunyi", "tersembunyi", "rahasia", "tertutup", "terhapus"},
    {"skor", "angka", "nilai", "poin", "klasemen", "peringkat"},
    {"napas", "bernapas", "oksigen", "udara"},
    {"banjir", "air", "hujan", "arus", "tenggelam"},
    {"kopi", "cangkir", "kafe", "seduh", "aroma"},
    {"tambang", "gunung", "batu", "bara", "galian", "lorong"},
    {"stadion", "lapangan", "penonton", "pertandingan", "peluit"},
    {"bohong", "berbohong", "dusta", "palsu"},
    {"ingatan", "memori", "kenangan", "ingat", "lupa"},
    {"piano", "tuts", "nada", "suara", "gema", "akustik"},
    {"warteg", "warung", "makanan", "lauk", "makan"},
    {"menerima", "menangkap", "terima", "mendapat", "melihat"},
    {"perbaiki", "memperbaiki", "merawat", "menjaga", "membenahi"},
    {"pembuat", "perawat", "penjaga", "tukang"},
    {"keberangkatan", "berangkat", "melaju", "gerbong", "kereta"},
    {"kurir", "mengantar", "antar", "paket", "orderan"},
    {"mati", "tiada", "hangus", "kebakaran", "meninggal", "arwah"},
    {"duel", "pertarungan", "bertarung", "melawan", "tebasan"},
    {"gerbang", "pintu", "gapura"},
    {"fajar", "pagi", "terang", "bintang", "keseimbangan", "tamat"},
    {"pulau", "karang", "laut", "selat"},
    {"menunda", "menghentikan", "menahan", "berhenti"},
    {"terhubung", "terikat", "mengendalikan", "nasib", "takdir"},
    {"khianat", "pengkhianatan", "menjebak", "fitnah", "dalang", "komplotan"},
    {"meja", "laci", "kursi", "ruang"},
)

_WORD_TO_SYNONYMS = {}
for _grp in _SYNONYM_GROUPS:
    for _w in _grp:
        _WORD_TO_SYNONYMS[_w] = _grp


def extract_content_keywords(text: str, max_keywords: int = 10) -> list:
    """Ambil kata kunci isi yang bermakna (untuk validasi Premis/Judul vs VO)."""
    cleaned = re.sub(r"\[SERIES[^\]]*\]", " ", str(text or ""), flags=re.IGNORECASE)
    words = re.findall(r"[a-z0-9]+", cleaned.lower())
    seen = set()
    out = []
    for w in words:
        if len(w) <= 3 or w in _STORY_KW_STOPWORDS or w.isdigit():
            continue
        if w not in seen:
            seen.add(w)
            out.append(w)
        if len(out) >= max_keywords:
            break
    return out


def keyword_in_text(kw: str, text_low: str) -> bool:
    """Cek keberadaan kata kunci di VO, termasuk bentuk berimbuhan/nasalisasi Indonesia & sinonim dekat."""
    kw_l = kw.lower()
    if kw_l in text_low:
        return True
    # 1. Lepas akhiran dulu agar kata berawal 'ke-'/'di-' (mis. 'kedipan' -> 'kedip') tidak terpotong salah
    suff_stem = re.sub(r"(?:nya|kan|lah|kah|an|i)$", "", kw_l)
    if len(suff_stem) >= 4 and suff_stem in text_low:
        return True
    # 2. Lepas awalan standar -> akhiran
    pref_stem = re.sub(r"^(?:meng|meny|men|mem|me|peng|peny|pen|pem|ber|ter|per|se|ke|di)", "", kw_l)
    pref_stem = re.sub(r"(?:nya|kan|lah|kah|an|i)$", "", pref_stem)
    if len(pref_stem) >= 4 and pref_stem in text_low:
        return True
    # 2b. Rekonstruksi konsonan luluh dari me-/pe- (mis. 'memakai' -> 'pakai', 'menulis' -> 'tulis')
    m_rev = re.match(r"^(?:me|pe)(ny|ng|n|m)(.+)$", suff_stem)
    if m_rev:
        rev_map = {"ny": "s", "ng": "k", "n": "t", "m": "p"}
        rev_stem = rev_map[m_rev.group(1)] + m_rev.group(2)
        if len(rev_stem) >= 4 and rev_stem in text_low:
            return True
    # 3. Tangani nasalisasi Indonesia (me-/pe- + s->ny, k->ng, t->n, p->m, mis. 'sadar' -> 'menyadari')
    base_for_nasal = suff_stem if len(suff_stem) >= 4 else kw_l
    if len(base_for_nasal) >= 4 and base_for_nasal[0] in ("s", "k", "t", "p"):
        nasal_map = {"s": "ny", "k": "ng", "t": "n", "p": "m"}
        nasal_form = nasal_map[base_for_nasal[0]] + base_for_nasal[1:]
        if re.search(r"\b(?:me|pe)" + re.escape(nasal_form), text_low):
            return True
    for syn in _WORD_TO_SYNONYMS.get(kw_l, ()) or _WORD_TO_SYNONYMS.get(suff_stem, ()):
        if syn in text_low:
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


_FALLBACK_EPISODE_SUFFIXES = (
    "awal aturan mustahil & harga pertama",
    "harga naik & pembalikan fakta",
    "konfrontasi terakhir & harga sebenarnya",
)


def _is_fallback_record(entry: dict) -> bool:
    if not isinstance(entry, dict):
        return False
    if entry.get("ignored") or str(entry.get("source") or "").strip().lower() == "fallback":
        return True
    idea_id = str(entry.get("idea_id") or "").strip().lower()
    if idea_id.startswith("proc_"):
        return True
    title_low = str(entry.get("title") or "").strip().lower()
    return any(title_low.endswith(sfx) for sfx in _FALLBACK_EPISODE_SUFFIXES)


def filter_active_fingerprints(fingerprints: list) -> list:
    """Saring entri fallback / ignored agar tidak ikut memblokir ide segar."""
    return [fp for fp in (fingerprints or []) if isinstance(fp, dict) and not _is_fallback_record(fp)]


def clean_fallback_history(data: dict, target_dates: tuple = ("2026-12-16", "2026-12-17", "2026-12-18")) -> tuple:
    """Bersihkan entri template fallback (khususnya batch 16-18 Des) dari sent_topics data."""
    if not isinstance(data, dict):
        return data, 0
    date_set = set(target_dates or ())
    removed_titles = set()
    removed_ids = set()
    kept_fps = []
    removed_count = 0

    for fp in data.get("fingerprints") or []:
        if not isinstance(fp, dict):
            continue
        is_target_fb = _is_fallback_record(fp) and ((not date_set) or str(fp.get("date") or "") in date_set)
        if is_target_fb:
            removed_count += 1
            if fp.get("title"):
                removed_titles.add(str(fp["title"]))
            if fp.get("idea_id"):
                removed_ids.add(str(fp["idea_id"]))
        else:
            if not fp.get("source"):
                fp = {**fp, "source": "ai"}
            kept_fps.append(fp)

    kept_vis = []
    for vf in data.get("visual_fingerprints") or []:
        if not isinstance(vf, dict):
            continue
        is_target_vf = (
            ((not date_set) or str(vf.get("date") or "") in date_set)
            and (_is_fallback_record(vf) or str(vf.get("title") or "") in removed_titles)
        )
        if not is_target_vf:
            if not vf.get("source"):
                vf = {**vf, "source": "ai"}
            kept_vis.append(vf)

    kept_titles = [t for t in (data.get("sent_titles") or []) if t not in removed_titles]
    kept_ids = [sid for sid in (data.get("sent_ids") or []) if sid not in removed_ids and not str(sid).startswith("proc_")]

    out = dict(data)
    out["fingerprints"] = kept_fps
    out["visual_fingerprints"] = kept_vis
    out["sent_titles"] = kept_titles
    out["sent_ids"] = kept_ids
    return out, removed_count


class HistoryManager:
    """Mengelola histori sidik jari kerangka cerita, registri nama tokoh global & rotasi Serial tanpa batas."""

    def __init__(
        self,
        history_path: str = HISTORY_FILE,
        series_path: str = SERIES_STATE_FILE,
        characters_path: str = CHARACTERS_FILE,
    ):
        self.history_path = history_path
        self.series_path = series_path
        self.characters_path = characters_path

    def load(self) -> dict:
        if os.path.exists(self.history_path):
            try:
                with open(self.history_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return {
                        "sent_ids": list(data.get("sent_ids", [])),
                        "sent_titles": list(data.get("sent_titles", [])),
                        "fingerprints": list(data.get("fingerprints", [])),
                        "visual_fingerprints": list(data.get("visual_fingerprints", [])),
                        "last_sent_wib": data.get("last_sent_wib", ""),
                        "last_duration_variant": data.get("last_duration_variant", "B"),
                        "last_motif_index": int(data.get("last_motif_index", -1) or -1),
                        "last_promise_index": int(data.get("last_promise_index", -1) or -1),
                        "standalone_counter": int(data.get("standalone_counter", 0) or 0),
                    }
            except (OSError, json.JSONDecodeError, ValueError, TypeError):
                pass
        return {
            "sent_ids": [],
            "sent_titles": [],
            "fingerprints": [],
            "visual_fingerprints": [],
            "last_sent_wib": "",
            "last_duration_variant": "B",
            "last_motif_index": -1,
            "last_promise_index": -1,
            "standalone_counter": 0,
        }

    def get_active_fingerprints(self, data: dict) -> list:
        """Kembalikan hanya sidik jari non-fallback & tidak diabaikan untuk sanitizer."""
        return filter_active_fingerprints((data or {}).get("fingerprints", []))

    def save(self, data: dict):
        os.makedirs(os.path.dirname(self.history_path), exist_ok=True)
        clean = {
            "sent_ids": data.get("sent_ids", [])[-MAX_HISTORY_RECORDS:],
            "sent_titles": data.get("sent_titles", [])[-MAX_HISTORY_RECORDS:],
            "fingerprints": data.get("fingerprints", [])[-MAX_HISTORY_RECORDS:],
            "visual_fingerprints": data.get("visual_fingerprints", [])[-MAX_HISTORY_RECORDS:],
            "last_sent_wib": data.get("last_sent_wib", ""),
            "last_duration_variant": data.get("last_duration_variant", "B"),
            "last_motif_index": int(data.get("last_motif_index", -1) or -1),
            "last_promise_index": int(data.get("last_promise_index", -1) or -1),
            "standalone_counter": int(data.get("standalone_counter", 0) or 0),
        }
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)

    def next_experiment_context(self, data: dict, offset: int = 0, is_series: bool = False) -> dict:
        """Menyiapkan varian durasi A/B bergantian, motif berulang, janji besok & cameo opsional (§10C/10E)."""
        base_var = str((data or {}).get("last_duration_variant") or "B").upper()
        # Offset 0 berlawanan dengan last_duration_variant; offset 1 berlawanan lagi agar batch A/B selang-seling
        first_var = "A" if base_var == "B" else "B"
        variant = first_var if (offset % 2 == 0) else ("B" if first_var == "A" else "A")

        m_idx = (int((data or {}).get("last_motif_index", -1) or -1) + 1 + offset) % max(1, len(RECURRING_MOTIFS))
        p_idx = int((data or {}).get("last_promise_index", -1) or -1) + 1 + offset
        s_num = int((data or {}).get("standalone_counter", 0) or 0) + offset + 1

        cameo = "tidak"
        if (not is_series) and s_num >= 3 and (s_num % 3 == 0):
            try:
                reg = self.load_characters()
                cands = [
                    str(meta.get("first_name") or "").strip()
                    for meta in (reg.get("characters") or {}).values()
                    if isinstance(meta, dict) and not meta.get("is_series") and meta.get("first_name")
                ]
                if cands:
                    cameo = cands[(s_num // 3 - 1) % len(cands)]
            except (OSError, json.JSONDecodeError, ValueError, TypeError, KeyError):
                cameo = "tidak"

        return {
            "duration_variant": variant,
            "motif_berulang": RECURRING_MOTIFS[m_idx],
            "motif_index": m_idx,
            "promise_index": p_idx,
            "tokoh_berulang": cameo or "tidak",
        }

    def load_characters(self) -> dict:
        reg = {"characters": {}, "series_casts": {}}
        if os.path.exists(self.characters_path):
            try:
                with open(self.characters_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict):
                    if isinstance(raw.get("characters"), dict):
                        reg["characters"] = raw["characters"]
                    if isinstance(raw.get("series_casts"), dict):
                        reg["series_casts"] = raw["series_casts"]
            except (OSError, json.JSONDecodeError, ValueError, TypeError):
                pass
        # Seed tokoh katalog serial utama agar konflik lintas serial (mis. 'Bimo') selalu terdeteksi
        changed = False
        active_sid = ""
        try:
            if os.path.exists(self.series_path):
                with open(self.series_path, "r", encoding="utf-8") as sf:
                    active_sid = str((json.load(sf) or {}).get("series_id", ""))
        except (OSError, json.JSONDecodeError, ValueError, TypeError):
            pass
        for cat in SERIES_CATALOG:
            sid = cat["series_id"]
            is_active = (sid == active_sid) or (sid == SERIES_CATALOG[-1]["series_id"] and not active_sid)
            for full_name, first_tok, role in extract_character_names_from_bible(cat.get("character_bible", "")):
                key = first_tok.lower()
                if key not in reg["characters"]:
                    reg["characters"][key] = {
                        "name": full_name,
                        "first_name": first_tok,
                        "series_id": sid,
                        "series_title": cat["title"],
                        "role": role,
                        "is_series": True,
                        "active_series": is_active,
                        "last_used": date.today().isoformat(),
                    }
                    changed = True
        if changed or not os.path.exists(self.characters_path):
            self.save_characters(reg)
        return reg

    def save_characters(self, reg: dict):
        os.makedirs(os.path.dirname(self.characters_path), exist_ok=True)
        with open(self.characters_path, "w", encoding="utf-8") as f:
            json.dump(reg, f, ensure_ascii=False, indent=2)

    def get_taken_series_first_names(self, exclude_series_id: str = "") -> set:
        reg = self.load_characters()
        taken = set()
        for key, meta in reg.get("characters", {}).items():
            if not isinstance(meta, dict):
                continue
            if meta.get("is_series") and meta.get("series_id") != exclude_series_id:
                taken.add(key.lower())
        return taken

    def is_character_name_taken(
        self,
        name: str,
        current_series_id: str = "",
        is_series: bool = False,
        as_of_date: str = None,
    ) -> tuple:
        tokens = [
            t for t in re.findall(r"[A-Za-z]+", str(name or ""))
            if t.lower() not in {"pak", "bu", "mbah", "tuan", "sang", "oma", "haji", "mr", "the"}
        ]
        if not tokens:
            return False, ""
        key = tokens[0].lower()
        reg = self.load_characters()
        meta = reg.get("characters", {}).get(key)
        if not isinstance(meta, dict):
            return False, ""
        if meta.get("series_id") and current_series_id and meta.get("series_id") == current_series_id:
            return False, ""
        if meta.get("is_series") and meta.get("active_series", True):
            return True, f"nama '{tokens[0]}' sudah dipakai di serial '{meta.get('series_title')}'"
        if is_series and meta.get("is_series"):
            return True, f"nama '{tokens[0]}' sudah terdaftar di serial lain ('{meta.get('series_title')}')"
        # 12 tokoh roster standalone diatur rotasinya lewat aturan 3 video terakhir & >=4 sumbu beda (bukan blokir 60 hari)
        roster_keys = {_norm_char_name(c["name"]) for c in CHARACTER_ROSTER}
        if (not is_series) and (not meta.get("is_series")) and key in roster_keys:
            return False, ""
        ref_d = date.fromisoformat(as_of_date) if as_of_date else date.today()
        try:
            prev_d = date.fromisoformat(str(meta.get("last_used", "")))
            if (ref_d - prev_d).days < 60:
                return True, f"nama '{tokens[0]}' baru dipakai dalam 60 hari terakhir ({meta.get('last_used')})"
        except (ValueError, TypeError):
            pass
        return False, ""

    def get_series_voice_cast(self, series_id: str) -> dict:
        if not series_id:
            return {}
        reg = self.load_characters()
        return dict(reg.get("series_casts", {}).get(series_id) or {})

    def register_script_characters(self, script_data: dict, date_str: str = ""):
        if not isinstance(script_data, dict):
            return
        d_label = date_str or date.today().isoformat()
        reg = self.load_characters()
        is_series = bool(script_data.get("is_series"))
        sid = str(script_data.get("series_id") or "")
        stitle = str(script_data.get("title") or "")
        bible = str(script_data.get("character_bible") or script_data.get("character_sheet") or "")
        for full_name, first_tok, role in extract_character_names_from_bible(bible):
            key = first_tok.lower()
            if len(key) < 3 or key in {"young", "expressive", "alert", "protagonist", "indonesian"}:
                continue
            existing = reg["characters"].get(key)
            # Jangan menimpa entry serial aktif oleh naskah standalone
            if existing and existing.get("is_series") and not is_series:
                continue
            reg["characters"][key] = {
                "name": full_name,
                "first_name": first_tok,
                "series_id": sid,
                "series_title": stitle,
                "role": role,
                "is_series": is_series,
                "active_series": is_series,
                "last_used": d_label,
            }
        vcast = script_data.get("voice_cast")
        if is_series and sid and isinstance(vcast, dict) and vcast:
            merged_cast = dict(reg["series_casts"].get(sid) or {})
            for spk, prof in vcast.items():
                if spk not in merged_cast:
                    merged_cast[spk] = prof
            reg["series_casts"][sid] = merged_cast
        self.save_characters(reg)

    def record_batch(self, data: dict, scripts: list, wib_date_str: str) -> dict:
        sent_ids = list(data.get("sent_ids", []))
        sent_titles = list(data.get("sent_titles", []))
        fingerprints = list(data.get("fingerprints", []))
        visual_fps = list(data.get("visual_fingerprints", []))
        for sc in scripts:
            is_ser = bool(sc.get("is_series"))
            sid = sc.get("idea_id")
            title = sc.get("title")
            src_norm = str(sc.get("source") or "ai").strip().lower()
            is_fb = src_norm == "fallback"

            if not is_fb:
                if sid and sid not in sent_ids:
                    sent_ids.append(sid)
                if (not is_ser) and title and title not in sent_titles:
                    sent_titles.append(title)
                vo_txt = " ".join(str(s.get("voiceover", "")) for s in (sc.get("scenes") or []))
                if vo_txt.strip():
                    fp = extract_story_fingerprint(vo_txt, pacing_map=sc.get("pacing_map"))
                    fingerprints.append({
                        "title": title or "",
                        "idea_id": sid or "",
                        "series_id": sc.get("series_id", "") if is_ser else "",
                        "is_series": is_ser,
                        "source": src_norm,
                        "date": wib_date_str,
                        "fingerprint": fp,
                    })
                cs = str(sc.get("character_sheet") or "").strip()
                if cs:
                    vfp = extract_visual_fingerprint(cs, sc.get("character_profile"))
                    visual_fps.append({
                        "title": title or "",
                        "series_id": sc.get("series_id", "") if is_ser else "",
                        "is_series": is_ser,
                        "source": src_norm,
                        "date": wib_date_str,
                        "character_sheet": cs,
                        "visual_fingerprint": vfp,
                    })
                self.register_script_characters(sc, date_str=wib_date_str)
            else:
                print(
                    f"   🧹 [History]: Lewati pencatatan sidik jari/blacklist untuk '{title or sid}' (source=fallback).",
                    flush=True,
                )
        data["sent_ids"] = sent_ids[-MAX_HISTORY_RECORDS:]
        data["sent_titles"] = sent_titles[-MAX_HISTORY_RECORDS:]
        data["fingerprints"] = fingerprints[-MAX_HISTORY_RECORDS:]
        data["visual_fingerprints"] = visual_fps[-MAX_HISTORY_RECORDS:]
        data["last_sent_wib"] = wib_date_str
        last_var = data.get("last_duration_variant", "B")
        last_m = int(data.get("last_motif_index", -1) or -1)
        last_p = int(data.get("last_promise_index", -1) or -1)
        s_cnt = int(data.get("standalone_counter", 0) or 0)
        for sc in scripts:
            meta = sc.get("experiment_metadata") or {}
            if not sc.get("is_series"):
                s_cnt += 1
                if str(meta.get("varian_durasi") or "") in ("A", "B"):
                    last_var = str(meta["varian_durasi"])
            if meta.get("motif_berulang") and meta["motif_berulang"] in RECURRING_MOTIFS:
                last_m = RECURRING_MOTIFS.index(meta["motif_berulang"])
            else:
                last_m = (last_m + 1) % max(1, len(RECURRING_MOTIFS))
            last_p += 1
        data["last_duration_variant"] = last_var
        data["last_motif_index"] = last_m
        data["last_promise_index"] = last_p
        data["standalone_counter"] = s_cnt
        update_detail_cooldowns(data, scripts, wib_date_str)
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
        taken_names = self.get_taken_series_first_names()

        if allow_ai and llm_client is not None:
            avoid_ctx = ", ".join(avoid_list[-15:])
            taken_ctx = ", ".join(sorted(taken_names))
            prompt = (
                f"Buat 1 KONSEP SERIAL ANIMASI BARU (Season {season_num}, 5-7 Part bersambung)!\n"
                + (f"Beda total dari: {avoid_ctx}\n" if avoid_ctx else "")
                + (f"NO nama tokoh: {taken_ctx}\n" if taken_ctx else "")
                + "JSON saja (ID natural untuk title/niche/premise_hook; EN untuk character_bible & visual_style):\n"
                "{\"title\":\"...\",\"niche\":\"Serial ...\",\"premise_hook\":\"1 kalimat premis\",\"total_planned_parts\":6,\"default_voice\":\"male_energetic|female_energetic|male_narrator|female_expressive\","
                "\"visual_style\":\"...\",\"character_bible\":\"Arga (21yo night guard in olive jacket); Tari (20yo reporter in cream trench); Sosok Nol (tall hooded figure holding lantern)\"}"
            )

            def _validate_dyn_series(d: dict) -> list:
                errs = []
                if is_title_duplicate(d.get("title", ""), avoid_list):
                    errs.append("judul serial mirip dengan yang pernah dibuat")
                for _, first_tok, _ in extract_character_names_from_bible(d.get("character_bible", "")):
                    low_t = first_tok.lower()
                    if low_t in {"hero", "ally", "villain", "protagonist", "antagonist"}:
                        errs.append(f"gunakan nama tokoh Indonesia nyata, jangan placeholder '{first_tok}'")
                    elif low_t in taken_names:
                        errs.append(f"nama tokoh '{first_tok}' bentrok dengan serial aktif/sebelumnya")
                return errs

            res = llm_client.call_json(
                prompt,
                system_role="You are a creative series showrunner inventing fresh unrepeated animated mystery/sci-fi/thriller series concepts with completely unique character names. Valid JSON only.",
                task="ideator",
                validate_fn=_validate_dyn_series,
            )
            if isinstance(res, dict) and res.get("title") and res.get("character_bible"):
                slug = re.sub(r"[^a-z0-9]+", "_", res["title"].lower()).strip("_")[:28] or f"season_{season_num}"
                voice = res.get("default_voice", "male_energetic")
                if voice not in VOICE_PRESETS:
                    voice = "male_energetic"
                try:
                    planned_p = max(5, min(7, int(res.get("total_planned_parts", 6))))
                except (ValueError, TypeError):
                    planned_p = 6
                print(f"✨ [HistoryManager]: Season baru otomatis dirancang AI: '{res['title']}' ({planned_p} Part)!", flush=True)
                return {
                    "series_id": f"season_{season_num}_{slug}",
                    "title": str(res["title"]).strip(),
                    "niche": str(res.get("niche") or "Serial Misteri Twist").strip(),
                    "premise_hook": str(res.get("premise_hook") or "").strip(),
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
            except (OSError, json.JSONDecodeError, ValueError, TypeError):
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

        if series_script.get("series_format") in ("full_arc", "mini_arc_3") or part_num >= total_parts:
            cur_id = state.get("series_id")
            cur_title = state.get("title")
            if cur_id and cur_id not in completed_ids:
                completed_ids.append(cur_id)
            if cur_title and cur_title not in completed_titles:
                completed_titles.append(cur_title)

            fmt_s = series_script.get("series_format", "per_part")
            if fmt_s == "mini_arc_3":
                label = "tamat di Mini-Arc 3 Part"
            elif fmt_s == "full_arc":
                label = "dikirim Full Story"
            else:
                label = f"tamat di Part {part_num}"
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
