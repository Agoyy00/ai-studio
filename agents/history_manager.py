from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
import re
from config import CHARACTERS_FILE, HISTORY_FILE, SERIES_STATE_FILE, VOICE_PRESETS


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


def extract_character_names_from_bible(char_bible: str) -> list:
    """Ambil daftar (nama_depan, peran_deskripsi) dari Character Bible bertanda ';'."""
    out = []
    for raw_part in str(char_bible or "").split(";"):
        part = raw_part.strip()
        if not part:
            continue
        name = part.split("(", 1)[0].strip()
        role = part.split("(", 1)[1].rstrip(")").strip() if "(" in part else ""
        # Abaikan awalan sapaan bila mengecek nama depan unik
        tokens = [t for t in re.findall(r"[A-Za-z]+", name) if t.lower() not in {"pak", "bu", "mbah", "tuan", "principal", "sang", "penjaga"}]
        first_tok = tokens[0] if tokens else name.split()[0]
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
                        "last_sent_wib": data.get("last_sent_wib", ""),
                    }
            except Exception:
                pass
        return {"sent_ids": [], "sent_titles": [], "fingerprints": [], "last_sent_wib": ""}

    def save(self, data: dict):
        os.makedirs(os.path.dirname(self.history_path), exist_ok=True)
        clean = {
            "sent_ids": data.get("sent_ids", [])[-MAX_HISTORY_RECORDS:],
            "sent_titles": data.get("sent_titles", [])[-MAX_HISTORY_RECORDS:],
            "fingerprints": data.get("fingerprints", [])[-MAX_HISTORY_RECORDS:],
            "last_sent_wib": data.get("last_sent_wib", ""),
        }
        with open(self.history_path, "w", encoding="utf-8") as f:
            json.dump(clean, f, ensure_ascii=False, indent=2)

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
            except Exception:
                pass
        # Seed tokoh katalog serial utama agar konflik lintas serial (mis. 'Bimo') selalu terdeteksi
        changed = False
        active_sid = ""
        try:
            if os.path.exists(self.series_path):
                with open(self.series_path, "r", encoding="utf-8") as sf:
                    active_sid = str((json.load(sf) or {}).get("series_id", ""))
        except Exception:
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
        tokens = [t for t in re.findall(r"[A-Za-z]+", str(name or "")) if t.lower() not in {"pak", "bu", "mbah", "tuan", "sang"}]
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
        ref_d = date.fromisoformat(as_of_date) if as_of_date else date.today()
        try:
            prev_d = date.fromisoformat(str(meta.get("last_used", "")))
            if (ref_d - prev_d).days < 60:
                return True, f"nama '{tokens[0]}' baru dipakai dalam 60 hari terakhir ({meta.get('last_used')})"
        except Exception:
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
        for sc in scripts:
            is_ser = bool(sc.get("is_series"))
            sid = sc.get("idea_id")
            title = sc.get("title")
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
                    "date": wib_date_str,
                    "fingerprint": fp,
                })
            self.register_script_characters(sc, date_str=wib_date_str)
        data["sent_ids"] = sent_ids[-MAX_HISTORY_RECORDS:]
        data["sent_titles"] = sent_titles[-MAX_HISTORY_RECORDS:]
        data["fingerprints"] = fingerprints[-MAX_HISTORY_RECORDS:]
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
        taken_names = self.get_taken_series_first_names()

        if allow_ai and llm_client is not None:
            avoid_ctx = ", ".join(avoid_list[-25:])
            taken_ctx = ", ".join(sorted(taken_names))
            prompt = (
                f"Rancang 1 KONSEP SERIAL ANIMASI PENDEK BARU (Season {season_num}, fleksibel 5 sampai 7 Part bersambung — pilih jumlah terbaik 5/6/7 agar klimaks tak terburu-buru) untuk YouTube Shorts / TikTok!\n"
                + (f"WAJIB 100% BERBEDA dan dilarang meniru serial/judul lama ini: {avoid_ctx}\n" if avoid_ctx else "")
                + (f"DILARANG memakai nama depan tokoh yang sudah dipakai serial lain: {taken_ctx}\n" if taken_ctx else "")
                + "Kembalikan HANYA JSON valid (Bahasa Indonesia lisan natural untuk title/niche/premise_hook; Bahasa Inggris bersih untuk character_bible & visual_style):\n"
                "{\"title\":\"...\",\"niche\":\"Serial ...\",\"premise_hook\":\"1 kalimat premis & mekanik dunia utama serial\",\"total_planned_parts\":6,\"default_voice\":\"male_energetic|female_energetic|male_narrator|female_expressive\","
                "\"visual_style\":\"...\",\"character_bible\":\"Hero (age, look, outfit); Ally (...); Villain (...)\"}"
            )

            def _validate_dyn_series(d: dict) -> list:
                errs = []
                if is_title_duplicate(d.get("title", ""), avoid_list):
                    errs.append("judul serial mirip dengan yang pernah dibuat")
                for _, first_tok, _ in extract_character_names_from_bible(d.get("character_bible", "")):
                    if first_tok.lower() in taken_names:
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
                except Exception:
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
