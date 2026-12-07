import random
import re
import xml.etree.ElementTree as ET
import requests
from config import (
    STANDALONE_FORMAT_META,
    STANDALONE_FORMAT_NARRATOR,
    STANDALONE_FORMAT_POV,
    VOICE_PRESETS,
)
from agents.history_manager import is_title_duplicate
from agents.llm_client import LLMClient, find_text_glitches

_LIVE_TREND_RSS_FEEDS = (
    ("Google Trends ID", "https://trends.google.com/trending/rss?geo=ID"),
    ("Berita Viral & Unik ID", "https://news.google.com/rss/search?q=viral+unik+misteri+fenomena+teknologi+Indonesia&hl=id&gl=ID&ceid=ID:id"),
)

_FRESH_HIGH_CONCEPT_ANGLES = (
    "Anomali AI / Notifikasi Ponsel / Glitch Realitas dalam Keseharian Modern",
    "Aturan Kota / Kontrak Sosial Absurd (Setiap Kebiasaan Punya Harga Aneh)",
    "Misteri Profesi Malam & Kejadian Ganjil Berlatar Tempat Lokal Indonesia",
    "Paradoks Waktu / Peringatan dari Masa Depan dengan Konsekuensi Berat",
    "Kekuatan Super Receh yang Awalnya Lucu lalu Berbalik Mengancam Nyawa",
    "Dilema Moral Ekstrem (Memilih Antara Uang, Rahasia Keluarga, atau Kejujuran)",
)


CONCEPT_POOL = [
    # === ARAH 1: POV ORANG PERTAMA ("Gue" — Cepat, Imajinatif, Relatable) ===
    {
        "id": "angka_umur",
        "format": STANDALONE_FORMAT_POV,
        "title": "Angka Keberuntungan Gue Minus 999",
        "niche": "Misteri Sci-Fi / Sekolah",
        "premise": "Semua orang punya angka keberuntungan 1-99 di kepala. Angka gue minus 999, bikin satu sekolah menjauh... sampai gedung sekolah terkunci otomatis!",
        "default_voice": "male_energetic",
        "visual_style": "stylized 3D animated movie frame, glowing holographic numbers, dynamic cinematic camera",
        "visual_concept": "Visual 3D Pixar-anime bersih; kontras warna angka merah terang '-999' di atas kepala tokoh utama vs angka hijau cerah milik murid lain.",
    },
    {
        "id": "dunia_bohong",
        "format": STANDALONE_FORMAT_POV,
        "title": "Setiap Gue Bohong, Langsung Jadi Kenyataan",
        "niche": "Komedi Absurd / Plot Twist",
        "premise": "Pagi-pagi gue bohong ke nyokap kalau sekolah libur diserang dinosaurus... pas buka jendela, beneran ada T-Rex nyari parkir di depan gerbang!",
        "default_voice": "male_energetic",
        "visual_style": "vibrant 3D cartoon animation, exaggerated comedic expressions, sunny morning light",
        "visual_concept": "Kartun 3D penuh warna cerah ala komedi sekolah; ekspresi muka kaget ekstrim + visual absurd T-Rex & kucing oren raksasa setinggi gedung.",
    },
    {
        "id": "pesan_dari_besok",
        "format": STANDALONE_FORMAT_POV,
        "title": "Chat dari Nomor Gue Sendiri Jam 3 Pagi",
        "niche": "Thriller Misteri / Time Loop",
        "premise": "Jam 3 pagi HP gue bunyi: pengirimnya nomor gue sendiri dengan pesan 'Jangan buka pintu kamar mandi jam 07.05 besok!'",
        "default_voice": "male_narrator",
        "visual_style": "cinematic dark thriller anime style, moody moonlight shadows, cold blue screen glow",
        "visual_concept": "Nuansa anime thriller malam dominan biru gelap + cahaya layar HP menyinari wajah tegang; transisi cepat antar jam dinding & gagang pintu.",
    },
    {
        "id": "harga_nama",
        "format": STANDALONE_FORMAT_POV,
        "title": "Di Dunia Ini, Nama Dibayar per Huruf",
        "niche": "Distopia Komedi / Sosial",
        "premise": "Setiap huruf di KTP kena pajak bulanan mahal. Anak sultan namanya dua belas kata, sementara nama gue cuma satu huruf: 'E'.",
        "default_voice": "female_energetic",
        "visual_style": "stylized modern 3D animation, sleek futuristic city plaza, bright neon billboards",
        "visual_concept": "Dunia kota modern semi-futuristik penuh billboard pajak alfabet; komedi visual kartu KTP raksasa vs kartu mini bertuliskan huruf E.",
    },
    {
        "id": "waktu_berhenti",
        "format": STANDALONE_FORMAT_POV,
        "title": "Waktu Berhenti 10 Menit Setiap Gue Bersin",
        "niche": "Fantasi Komedi / Aksi",
        "premise": "Awalnya seru bisa nyontek pas ujian tiap bersin. Sampai suatu hari gue flu berat dan seluruh dunia terancam beku selamanya!",
        "default_voice": "male_energetic",
        "visual_style": "dynamic 3D animation, frozen raindrops suspended in air, crisp dramatic sunlight",
        "visual_concept": "Efek waktu beku sinematik (tetesan air hujan & kuah bakso mengambang di udara) dengan saturasi dingin saat membeku lalu hangat saat waktu jalan.",
    },
    {
        "id": "bayangan_kabur",
        "format": STANDALONE_FORMAT_POV,
        "title": "Bayangan Gue Tiba-Tiba Kabur Ninggalin Badan Gue",
        "niche": "Misteri Fantasi Unik",
        "premise": "Pas jalan pulang malam, bayangan hitam di aspal tiba-tiba berdiri sendiri, dadah-dadah ke gue, lalu lari masuk ke gang gelap!",
        "default_voice": "female_expressive",
        "visual_style": "magical realism 3D cinema, glowing streetlights at dusk, surreal shadow contrast",
        "visual_concept": "Sinematik senja berkabut dengan lampu jalan oranye kontras tinggi; fokus visual pada lantai kosong tanpa bayangan & cermin bercahaya perak.",
    },
    {
        "id": "kucing_bos",
        "format": STANDALONE_FORMAT_POV,
        "title": "Bos Kantor Gue Ternyata Kucing Oren yang Menyamar",
        "niche": "Komedi Absurd / Slice of Life",
        "premise": "CEO baru gak pernah meeting tatap muka kecuali jam makan siang... ternyata di balik jas mahalnya ada tiga kucing oren numpuk!",
        "default_voice": "female_energetic",
        "visual_style": "Pixar-style office comedy animation, expressive wide-eyed characters, warm glass office",
        "visual_concept": "Kantor modern estetik dengan pencahayaan hangat; komedi fisik jas kebesaran bergerak sendiri hingga terungkap 3 kucing oren memakai dasi.",
    },
    {
        "id": "alarm_bahaya",
        "format": STANDALONE_FORMAT_POV,
        "title": "Jam Tangan Ini Bunyi Deket Orang yang Bakal Celaka",
        "niche": "Thriller Aksi / Drama",
        "premise": "Sejak nemu jam antik di pasar loak, jarumnya selalu berbunyi nyaring tiap gue deket orang yang tinggal 5 menit dari bahaya maut.",
        "default_voice": "male_narrator",
        "visual_style": "cinematic suspense anime aesthetic, rainy city crosswalk, dramatic neon reflections",
        "visual_concept": "Gaya anime aksi dramatis jalanan basah habis hujan; close-up makro jarum jam menyala merah kontras saat detik-detik penyelamatan.",
    },
    {
        "id": "baca_pikiran_hewan",
        "format": STANDALONE_FORMAT_POV,
        "title": "Setelah Kesetrum, Gue Bisa Denger Pikiran Kucing & Anjing",
        "niche": "Komedi / Misteri",
        "premise": "Gue pikir hewan peliharaan itu polos... sampai denger kucing komplek ngegibahin rahasia tetangga dan nyusun rencana bobol kulkas!",
        "default_voice": "female_energetic",
        "visual_style": "bright stylized 3D comedy, expressive funny orange cat character, lively neighborhood",
        "visual_concept": "3D komedi cerah penuh warna; sudut pandang rendah sejajar mata kucing berwajah licik dengan efek gelombang telepati kartun.",
    },
    {
        "id": "lantai_minus_satu",
        "format": STANDALONE_FORMAT_POV,
        "title": "Lift Sekolah Tiba-Tiba Punya Tombol Lantai Minus Satu",
        "niche": "Misteri Sekolah / Horor Ringan",
        "premise": "Gedung sekolah cuma 4 lantai. Tapi tengah malam pas lembur ekskul, muncul tombol merah menyala bertuliskan '-1'!",
        "default_voice": "female_expressive",
        "visual_style": "atmospheric mystery 3D animation, flickering elevator lights, eerie blue corridor glow",
        "visual_concept": "Koridor sekolah gelap berkabut dengan transisi warna lampu lift merah ke lorong batu tua berobor biru penuh foto siswa tahun 1950.",
    },
    {
        "id": "koin_30_detik",
        "format": STANDALONE_FORMAT_POV,
        "title": "Koin Seribu yang Bisa Ngulang Waktu 30 Detik",
        "niche": "Sci-Fi / Komedi Panik",
        "premise": "Tiap kali koin tua ini dijentik, waktu mundur 30 detik. Seru banget... sampai koinnya gak sengaja ketelen adek balita gue!",
        "default_voice": "male_energetic",
        "visual_style": "energetic 3D cartoon render, glowing golden time ripples, chaotic cozy living room",
        "visual_concept": "Rumah keluarga Indonesia yang hidup dengan efek riak cahaya emas tiap waktu berputar mundur dan adegan berulang komikal.",
    },
    {
        "id": "pantulan_cermin",
        "format": STANDALONE_FORMAT_POV,
        "title": "Pantulan Gue di Cermin Telat Mengikuti Gerakan",
        "niche": "Horor Misteri / Plot Twist",
        "premise": "Mulanya cuma telat sepersekian detik. Malam ini pas gue berbalik ninggalin kamar mandi, pantulan gue tetap berdiri sambil senyum!",
        "default_voice": "male_narrator",
        "visual_style": "moody cinematic horror-mystery animation, cold bathroom tile reflections, dramatic rim light",
        "visual_concept": "Pencahayaan kamar mandi dingin dramatis fokus refleksi kaca; ketegangan psikologis lewat gerakan mata & retakan cermin.",
    },
    {
        "id": "skor_kejujuran",
        "format": STANDALONE_FORMAT_POV,
        "title": "Skor Kejujuran 0 sampai 100 Muncul di Atas Kepala Manusia",
        "niche": "Drama Misteri / Plot Twist",
        "premise": "Semua sahabat gue punya skor 95 ke atas. Tapi pas pacar terbaik gue ulang tahun dan bilang setia, skornya berubah merah jadi angka 2!",
        "default_voice": "female_expressive",
        "visual_style": "sleek modern anime film style, glowing digital holographic scores over heads, emotional cafe lighting",
        "visual_concept": "Anime romansa-drama estetik kafe malam; efek visual angka holografik hijau '100' pecah berubah merah menyala '2'.",
    },
    {
        "id": "paket_jam_usia",
        "format": STANDALONE_FORMAT_POV,
        "title": "Paket Salah Alamat Berisi Penukar Usia Manusia",
        "niche": "Fantasi Gelap / Moral Twist",
        "premise": "Kotak hitam misterius itu ngasih tau gue bisa jual 1 tahun umur gue seharga satu miliar rupiah tunai... dan tombolnya nyala!",
        "default_voice": "male_narrator",
        "visual_style": "dark cinematic 3D drama, mysterious sleek black box with red screen, dramatic shadows",
        "visual_concept": "Kamar apartemen sempit berbayangan kontras tinggi dengan sorot cahaya merah dari layar mesin kotak hitam di atas meja.",
    },
    {
        "id": "aura_kosong",
        "format": STANDALONE_FORMAT_POV,
        "title": "Semua Orang Punya Aura Kecuali Aku",
        "niche": "Fantasi Sekolah / Plot Twist",
        "premise": "Semua manusia lahir dengan aura bercahaya di kepala, cuma kepala gue yang kosong... sampai monster bayangan menyerang sekolah!",
        "default_voice": "male_energetic",
        "visual_style": "3D Pixar-style animated short film, neon glowing aura halos, epic dramatic lighting",
        "visual_concept": "Dunia sekolah modern penuh warna aura neon (biru, emas, oranye) dengan kontras dramatis badai ungu & ledakan cahaya anti-materi.",
    },

    # === ARAH 2: NARATOR ORANG KETIGA ("Nyeritain Seseorang" — Sinematik, Latar Luas & Dewasa) ===
    {
        "id": "mercusuar_terakhir",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Penjaga Mercusuar yang Menjawab Sinyal Kapal Tenggelam 1994",
        "niche": "Misteri Laut / Survival",
        "premise": "Di pulau karang terpencil, Pak Darma menerima kedipan lampu Morse SOS dari tengah badai... milik kapal penumpang yang tenggelam tiga puluh tahun silam.",
        "default_voice": "male_narrator",
        "visual_style": "cinematic dark storm animation film, dramatic ocean waves, warm golden lighthouse beam vs cold slate mist",
        "visual_concept": "Sinematik gelap badai lautan ganas; kontras hangat lampu minyak menara mercusuar tua melawan kabut biru dingin dan siluet kapal raksasa.",
    },
    {
        "id": "tukang_jam_stasiun",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Pembuat Jam Tua yang Menunda Keberangkatan Terakhir",
        "niche": "Drama Emosional / Time Twist",
        "premise": "Pak Hendra sadar jam menara stasiun yang ia perbaiki ternyata terhubung langsung dengan takdir para penumpang kereta ekspres pukul lima sore.",
        "default_voice": "male_narrator",
        "visual_style": "warm nostalgic anime cinema, golden sunset train platform, intricate brass clockwork gears",
        "visual_concept": "Estetik film anime senja keemasan di stasiun klasik; detail makro roda gigi kuningan jam raksasa beradu ketegangan peron kereta penuh penumpang.",
    },
    {
        "id": "kurir_malam_alamat_kosong",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Kurir Shift Malam di Komplek Mati Nomor 13",
        "niche": "Horor Urban / Thriller",
        "premise": "Demi biaya berobat adiknya, Rian tetap mengantar paket tunai bernilai besar ke sebuah rumah hangus yang kosong sejak kebakaran sepuluh tahun lalu.",
        "default_voice": "male_narrator",
        "visual_style": "gritty atmospheric thriller animation, solitary motorcycle headlight piercing dense night fog, burned ruins",
        "visual_concept": "Suasana malam berkabut pekat berpalet hijau-kelabu dingin; sorot tunggal lampu motor kurir membelah jalanan komplek sepi penuh rumah hangus.",
    },
    {
        "id": "pelukis_wajah_asing",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Pelukis Pelabuhan yang Sketsanya Meramal Orang Hilang",
        "niche": "Misteri Psikologis / Drama",
        "premise": "Maya baru sadar setiap orang asing yang wajahnya tanpa sadar ia lukis di tepi dermaga selalu menghilang besoknya... sampai pagi ini ia melukis suaminya sendiri.",
        "default_voice": "female_expressive",
        "visual_style": "painterly cinematic anime drama, misty harbor pier lighting, charcoal sketchbook textures",
        "visual_concept": "Gaya drama sinematik bernuansa cat minyak & arang di pelabuhan berkabut; transisi halus goresan pensil sketsa menjadi adegan nyata.",
    },
    {
        "id": "masinis_kereta_terakhir",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Masinis Kereta Malam dan Penumpang Gerbong Terkunci",
        "niche": "Thriller Misteri / Aksi",
        "premise": "Gerbong terakhir kereta malam lintas pegunungan selalu dikunci kosong tanpa lampu. Malam ini kamera pengawas merekam seorang pria berdiri mengetuk kaca dari dalam.",
        "default_voice": "male_narrator",
        "visual_style": "sleek suspense thriller 3D film, speeding train through dark mountain tunnel, harsh flickering cabin lights",
        "visual_concept": "Ketegangan di dalam lorong kereta cepat menembus terowongan gelap; dominan bayangan tajam, lampu merah panel masinis & pantulan jendela.",
    },
    {
        "id": "pembuat_roti_tengah_malam",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Toko Roti yang Hanya Buka Jam Satu Pagi di Dekat Jembatan",
        "niche": "Drama Menyentuh / Karma",
        "premise": "Tetangga heran kenapa Bu Sari baru membuka toko rotinya tepat pukul satu dini hari—bukan demi untung, melainkan demi orang-orang yang hampir menyerah di jembatan.",
        "default_voice": "female_expressive",
        "visual_style": "Studio Ghibli inspired warm night cinema, glowing amber bakery window against cold rainy bridge",
        "visual_concept": "Kontras emosional antara jembatan sungai berhujan biru gelap dengan jendela toko roti hangat berwarna kuning keemasan dan kepulan uap hangat.",
    },
    {
        "id": "restorator_lukisan_tua",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Rahasia Tersembunyi di Balik Lukisan Bangsawan 1890",
        "niche": "Misteri Sejarah / Thriller",
        "premise": "Saat membersihkan lapisan debu lukisan tua di ruang arsip museum, Laras justru menemukan sepasang mata baru mengintip dari balik retakan cat.",
        "default_voice": "female_expressive",
        "visual_style": "dark museum conservation thriller animation, focused desk lamp spotlight, ornate antique oil painting",
        "visual_concept": "Ruang restorasi museum sunyi berbayangan tajam dengan satu sorot lampu meja; detail makro kuas mengupas cat kuno yang menyingkap rahasia mengerikan.",
    },
    {
        "id": "penyelam_palung_gelap",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Penyelam Bendungan Tua dan Lonceng Desa Tenggelam",
        "niche": "Survival Ekstrem / Thriller",
        "premise": "Di kedalaman empat puluh meter dasar waduk bekas desa tenggelam, kabel oksigen Arman tersangkut tepat saat lonceng menara tua itu berbunyi sendiri.",
        "default_voice": "male_narrator",
        "visual_style": "underwater survival thriller 3D film, murky emerald-teal water beam, eerie submerged ruins",
        "visual_concept": "Visual bawah air pekat bernuansa hijau-biru gelap penuh partikel lumpur; sorot tunggal senter helm menyelusuri atap bangunan desa tenggelam.",
    },
]


_PROC_POV_SEEDS = (
    ("Dika", "Jam Dinding Rumah Gue Jalan Mundur Tiap Malam", "Misteri Waktu / Rumah", "Setiap tengah malam jarum jam dinding kamar berputar mundur dan memanggil kejadian kemarin yang belum selesai."),
    ("Farhan", "Kamera Bekas Pasar Loak Bisa Memfoto Masa Depan Lima Menit", "Thriller Sci-Fi", "Foto jepretan kamera tua selalu menunjukkan bahaya yang menimpa orang di depan lensa lima menit kemudian."),
    ("Bella", "Semua Orang Lupa Nama Gue Setiap Matahari Terbit", "Drama Misteri / Plot Twist", "Setiap pagi sahabat dan keluargaku bangun tanpa ingat siapa gue kecuali satu orang asing di halte."),
    ("Andre", "Kopi Buatan Gue Bikin Orang Bicara Jujur Tanpa Rem", "Komedi Absurd / Kantor", "Salah mencampur bubuk aneh, siapa pun yang meminum kopi racikan gue langsung membocorkan rahasia paling memalukan."),
    ("Tania", "Nomor Kursi Bioskop yang Nggak Pernah Ada di Denah", "Horor Misteri", "Tiket nonton tengah malam menuntun gue duduk di baris M yang seharusnya tembok bata kosong."),
    ("Gilang", "Suara Langkah Kaki Gue Terdengar dari Lantai Atas Kosong", "Thriller Psikologis", "Tiap kali gue menginjak ubin kamar, gema langkah kembar selalu menjawab persis satu detik setelahnya dari loteng terkunci."),
    ("Nando", "Notifikasi Saldo Bank Bertambah Tiap Kali Gue Menolong Orang", "Drama Moral / Fantasi", "Ponsel usang gue menerima transfer uang nyata setiap berbuat baik tanpa ada pengirim yang terlacak."),
    ("Salsa", "Resep Masakan Nenek Mengembalikan Ingatan yang Hilang", "Drama Menyentuh / Fantasi", "Semangkuk sup hangat dari catatan lama membuat kakek yang pikun mendadak mengingat rahasia keluarga."),
    ("Yoga", "Peta Ponsel Selalu Mengarahkan Motor ke Alamat Misterius", "Thriller Aksi", "Setiap menyalakan navigasi rute pulang, garis biru peta berbelok memaksa masuk ke gudang pelabuhan tua."),
    ("Reno", "Lagu di Earphone Gue Selalu Bocor Suara Masa Kecil", "Misteri Psikologis", "Tengah malam saat memutar musik santai, terselip rekaman suara anak kecil memanggil dari ruang bawah tanah."),
)

_PROC_NARRATOR_SEEDS = (
    ("Pak Herman", "Penjaga Pintu Rel Tua yang Menghentikan Kereta Tengah Kabut", "Thriller Aksi / Survival", "Di pos penjagaan sunyi, Pak Herman melihat sinyal lampu kereta malam padahal jalur itu ditutup bertahun-tahun lalu."),
    ("Sari", "Pramugari Penerbangan Larut Malam dan Kursi Kosong Tiga Belas A", "Misteri Psikologis / Udara", "Sepanjang penerbangan melewati badai, tombol panggil penumpang terus menyala dari kursi kosong yang sabuknya terpasang rapi."),
    ("Pak Wahyu", "Petugas Kebersihan Stadion yang Menemukan Ruang Loker Terkunci", "Horor Urban / Misteri", "Usai pertandingan malam berakhir, Pak Wahyu membersihkan lorong stadion namun menemukan ruang ganti tahun delapan puluhan menyala terang."),
    ("Nadia", "Penerjemah Kaset Pita Tua yang Mendengar Suara Dirinya Sendiri", "Thriller Misteri / Audio", "Saat mendigitalkan kaset rekaman arsip lawas museum, Nadia kaget mendengar suara dirinya berteriak meminta tolong di pita itu."),
    ("Haris", "Penjaga Kebun Binatang Malam Saat Seluruh Hewan Terdiam Menatap Langit", "Misteri Sci-Fi / Alam", "Tepat pukul dua pagi, puluhan satwa buas di kandang masing-masing berhenti bergerak dan kompak menatap ke satu arah."),
    ("Bu Ratna", "Penjahit Gaun Pengantin Tua dan Benang Emas Berbisik", "Drama Misteri / Karma", "Setiap kali menjahit ulang kebaya warisan langka, Bu Ratna melihat bayangan pemilik aslinya memberi petunjuk keberadaan ahli waris."),
    ("Ilham", "Montir Bengkel Pinggir Hutan yang Memperbaiki Mobil Tanpa Pengemudi", "Thriller Horor Urban", "Sebuah sedan klasik berhenti di depan bengkel pukul tiga pagi, tetapi kabin setirnya benar-benar kosong meski mesin menyala."),
    ("Laras", "Jurnalis Desa Terpencil yang Menemukan Surat Kabar Terbit Besok", "Misteri Time Twist", "Di bawah pintu penginapan tua, Laras menemukan koran lokal berbau tinta segar dengan tanggal penerbitan hari esok."),
    ("Pak Joko", "Nelayan Pulau Karang yang Menarik Jaring Berisi Kotak Besi Tersegel", "Survival Laut / Misteri", "Dari kedalaman selat sunyi, jaring Pak Joko mengangkat peti baja berdetak lambat yang berisi catatan pencarian dirinya sendiri."),
    ("Dewi", "Pustakawan Arsip Malam dan Buku Kosong yang Menulis Sendiri", "Fantasi Misteri", "Setiap tengah malam di lantai tiga perpustakaan kota, tinta hitam muncul perlahan di halaman kosong mencatat nama pengunjung berikutnya."),
)


class IdeatorAgent:
    """Karyawan AI: Creative Director (Dual-Scope POV + Narator + Auto-Ideation Anti-Ulang Permanen)"""

    def __init__(self, llm_client: LLMClient = None):
        self.role = "Creative Director & Trend Researcher"
        self.llm = llm_client or LLMClient()
        self._cached_trends = None

    def fetch_live_trend_signals(self, max_items: int = 8) -> list:
        """Ambil sinyal topik & fenomena viral terbaru Indonesia dari RSS publik (timeout cepat, aman offline)."""
        if isinstance(self._cached_trends, list):
            return self._cached_trends

        collected = []
        seen_low = set()
        headers = {"User-Agent": "AIStudioTrendBot/1.0 (+https://github.com)"}
        for source_name, url in _LIVE_TREND_RSS_FEEDS:
            try:
                res = requests.get(url, timeout=4.5, headers=headers)
                if res.status_code != 200 or not res.text.strip():
                    continue
                root = ET.fromstring(res.text)
                for item in root.findall(".//item")[:8]:
                    t_el = item.find("title")
                    if t_el is None or not t_el.text:
                        continue
                    clean_t = re.sub(r"\s+-\s+[^-]+$", "", t_el.text).strip()
                    clean_t = re.sub(r"\s+", " ", clean_t)
                    if len(clean_t) < 4 or clean_t.lower() in seen_low:
                        continue
                    seen_low.add(clean_t.lower())
                    collected.append(f"[{source_name}] {clean_t}")
                    if len(collected) >= max_items:
                        break
            except Exception:
                continue
            if len(collected) >= max_items:
                break

        self._cached_trends = collected
        if collected:
            print(f"🌐 [{self.role}]: Menarik {len(collected)} sinyal tren terkini sebagai pemantik ide segar.", flush=True)
        return collected

    def _pick_fresh_from_pool(self, pool: list, sent_set: set, used_ids: set, seen_titles: list):
        fresh = [
            c for c in pool
            if c["id"] not in sent_set
            and c["id"] not in used_ids
            and not is_title_duplicate(c["title"], seen_titles)
        ]
        if fresh:
            return random.choice(fresh)
        return None

    def _generate_fresh_idea_via_ai(
        self,
        target_fmt: str,
        seen_titles: list,
        used_ids: set,
        trend_signals: list = None,
        slot_idx: int = 0,
    ):
        is_narrator = target_fmt == STANDALONE_FORMAT_NARRATOR
        fmt_desc = (
            "NARATOR ORANG KETIGA ('nyeritain seseorang': tokoh dewasa/profesi unik seperti teknisi malam, penyelam, barista, jurnalis, petugas pos, arsitek; latar luas, thriller/survival/drama karma/misteri)"
            if is_narrator
            else "POV ORANG PERTAMA ('gue': cepat, imajinatif, high-concept sci-fi/komedi absurd/thriller psikologis/aturan aneh)"
        )
        avoid_ctx = ", ".join((seen_titles or [])[-40:])
        angle_hint = _FRESH_HIGH_CONCEPT_ANGLES[(len(seen_titles or []) + slot_idx) % len(_FRESH_HIGH_CONCEPT_ANGLES)]
        trend_ctx = "; ".join((trend_signals or [])[:6])
        prompt = (
            f"Buat 1 KONSEP IDE CERITA PENDEK FIKSI/SEMI-FIKSI PALING SEGAR, UNIK, & BERBEDA untuk YouTube Shorts (durasi 1:20-1:50).\n"
            f"Format: {fmt_desc}\n"
            f"Arah Kreatif Wajib: {angle_hint}\n"
            + (
                f"Referensi Tren/Topik Terkini Hari Ini (jadikan pemantik dunia/isu/tema fiksi yang relevan, BUKAN berita datar): {trend_ctx}\n"
                if trend_ctx
                else ""
            )
            + (f"WAJIB 100% ORISINAL dan DILARANG mengulang ide atau pola judul lama ini: {avoid_ctx}\n" if avoid_ctx else "")
            + "ANTI-KLISE: Jangan pakai klise membosankan seperti 'brankas kakek', 'ruang arsip terkunci', atau 'babak di balik pintu'. Buat konsep visual yang mengejutkan dalam 3 detik pertama!\n"
            + "Pastikan 'premise' secara eksplisit menjelaskan: (1) siapa tokohnya, (2) apa misteri/konfliknya, (3) apa OBJEKTIF/tujuan aksinya, dan (4) apa taruhan jika gagal.\n"
            + "Kembalikan HANYA JSON valid (strict ASCII Bahasa Indonesia untuk title/niche/premise/protagonist; Bahasa Inggris untuk visual_style & setting_hint):\n"
            "{\"title\":\"...\",\"niche\":\"...\",\"premise\":\"...\",\"protagonist\":\"Nama, usia & peran singkat\","
            "\"default_voice\":\"male_energetic|female_energetic|male_narrator|female_expressive\","
            "\"visual_style\":\"cinematic 3D animation style, vibrant atmospheric mood\","
            "\"visual_concept\":\"1 kalimat konsep warna & gaya visual 9:16\","
            "\"setting_hint\":\"english short scene setting description\"}"
        )

        def _validate_idea(data):
            errs = []
            title = str(data.get("title", "")).strip()
            if not title or len(title.split()) < 4:
                errs.append("judul terlalu pendek")
            elif is_title_duplicate(title, seen_titles):
                errs.append(f"judul terlalu mirip ide sebelumnya: '{title}'")
            errs.extend(find_text_glitches(title, expected_lang="id"))
            errs.extend(find_text_glitches(str(data.get("premise", "")), expected_lang="id"))
            return errs

        ai_res = self.llm.call_json(
            prompt,
            system_role="You are a viral YouTube Shorts creative director inventing completely original, trend-aware, unrepeated story premises. Valid JSON only.",
            task="ideator",
            validate_fn=_validate_idea,
            sanitize=False,
        )
        if not ai_res:
            return None

        title = str(ai_res["title"]).strip()
        slug = re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")[:26] or "cerita"
        cand_id = f"ai_{target_fmt}_{slug}"
        n = 1
        while cand_id in used_ids:
            n += 1
            cand_id = f"ai_{target_fmt}_{slug}_{n}"

        voice = ai_res.get("default_voice", "male_narrator" if is_narrator else "male_energetic")
        if voice not in VOICE_PRESETS:
            voice = "male_narrator" if is_narrator else "male_energetic"

        return {
            "id": cand_id,
            "format": target_fmt,
            "title": title,
            "niche": str(ai_res.get("niche") or ("Thriller / Misteri" if is_narrator else "Fantasi / Plot Twist")).strip(),
            "premise": str(ai_res.get("premise") or title).strip(),
            "protagonist": str(ai_res.get("protagonist") or ("Ardi, 30yo investigator" if is_narrator else "Rama, 20yo young man")).strip(),
            "setting_hint": str(ai_res.get("setting_hint") or "rainy evening Indonesian street corner").strip(),
            "creative_angle": angle_hint,
            "trend_inspiration": trend_ctx[:220] if trend_ctx else "",
            "default_voice": voice,
            "visual_style": str(ai_res.get("visual_style") or "cinematic stylized 3D animated film, dramatic rim light").strip(),
            "visual_concept": str(ai_res.get("visual_concept") or f"Visual sinematik 9:16 tentang {title}.").strip(),
            "is_auto_generated": True,
        }

    def _generate_procedural_idea(self, target_fmt: str, seen_titles: list, sent_set: set, used_ids: set) -> dict:
        """Cadangan ide dinamis anti-ulang saat bank Vault habis dan AI sedang tidak tersedia."""
        is_narrator = target_fmt == STANDALONE_FORMAT_NARRATOR
        seeds = _PROC_NARRATOR_SEEDS if is_narrator else _PROC_POV_SEEDS

        for idx, (lead, title, niche, premise) in enumerate(seeds, start=1):
            pid = f"proc_{target_fmt}_{idx}"
            if pid not in sent_set and pid not in used_ids and not is_title_duplicate(title, seen_titles):
                return {
                    "id": pid,
                    "format": target_fmt,
                    "title": title,
                    "niche": niche,
                    "premise": premise,
                    "protagonist": lead,
                    "default_voice": "male_narrator" if is_narrator else "male_energetic",
                    "visual_style": "cinematic atmospheric 3D thriller animation, sharp contrast shadows" if is_narrator else "vibrant stylized 3D short film, dynamic rim lighting",
                    "visual_concept": f"Konsep visual 9:16 tentang {title} dengan komposisi kontras dan ketegangan naik.",
                    "is_auto_generated": True,
                }

        # Kombinatorik tak terbatas jika cadangan prosedural dasar terpakai semua
        objects = ("Sinyal Radio", "Kunci Kuningan", "Peta Tua", "Catatan Harian", "Koper Besi", "Rekaman Kaset", "Kompas Perak", "Tiket Kuno")
        places = ("Dermaga Kabut", "Gudang Garam", "Stasiun Selatan", "Hotel Tua", "Menara Air", "Jembatan Timur", "Bengkel Sunyi", "Terowongan Batu")
        batch_num = len(sent_set) + len(used_ids) + 1
        obj = objects[batch_num % len(objects)]
        plc = places[(batch_num // len(objects)) % len(places)]
        lead_choices = ("Arga", "Bram", "Citra", "Dani", "Eka", "Fajar", "Gita", "Hadi")
        lead_pick = lead_choices[batch_num % len(lead_choices)]
        if is_narrator:
            title = f"{obj} dari {plc} Episode {batch_num}"
            premise = f"Ketika menemukan {obj.lower()} di {plc.lower()}, {lead_pick} justru terseret konspirasi lama yang mengancam nyawa."
        else:
            title = f"Gue Menemukan {obj} di {plc} Ke-{batch_num}"
            premise = f"Awalnya gue mengira {obj.lower()} di {plc.lower()} cuma barang rongsokan biasa sampai benda itu mengubah takdir."
        return {
            "id": f"proc_{target_fmt}_dyn_{batch_num}",
            "format": target_fmt,
            "title": title,
            "niche": "Misteri Thriller / Twist",
            "premise": premise,
            "protagonist": lead_pick if not is_narrator else f"Pak {lead_pick}",
            "default_voice": "male_narrator" if is_narrator else "male_energetic",
            "visual_style": "cinematic stylized 3D suspense film, moody night contrast lighting",
            "visual_concept": f"Visual sinematik 9:16 untuk {title} dengan pencahayaan kontras dramatis.",
            "is_auto_generated": True,
        }

    def pick_standalone_ideas(
        self,
        count: int = 2,
        sent_ids: list = None,
        custom_topic: str = None,
        sent_titles: list = None,
        allow_ai: bool = True,
    ) -> list:
        sent_set = set(sent_ids or [])
        seen_titles = list(sent_titles or [])

        if custom_topic and custom_topic.strip():
            clean = custom_topic.strip()
            print(f"✨ [{self.role}]: Meracik {count} variasi dual-arah dari topik '{clean}'...", flush=True)
            angles = [
                ("POV 'Gue' — Aksi & Twist Cepat", STANDALONE_FORMAT_POV, "male_energetic", "3D Pixar-style action cinema, dramatic lighting"),
                ("Narator Sinematik — Drama & Thriller", STANDALONE_FORMAT_NARRATOR, "male_narrator", "cinematic thriller film look, moody shadows, atmospheric night mist"),
                ("POV 'Gue' — Komedi Absurd & Kocak", STANDALONE_FORMAT_POV, "female_energetic", "bright 3D cartoon comedy, expressive faces"),
                ("Narator Sinematik — Misteri & Karma", STANDALONE_FORMAT_NARRATOR, "female_expressive", "emotional modern anime cinema, warm and cool contrast lighting"),
            ]
            ideas = []
            for idx in range(count):
                angle, fmt, voice, vstyle = angles[idx % len(angles)]
                fmt_label = STANDALONE_FORMAT_META[fmt]["short_label"]
                ideas.append({
                    "id": f"custom_{fmt}_{len(sent_set) + idx + 1}",
                    "format": fmt,
                    "title": f"{clean} — {angle.split('—')[0].strip()}",
                    "niche": angle,
                    "premise": f"Cerita short movie 1:20-1:50 ({fmt_label}) sudut pandang {angle} tentang: {clean}.",
                    "default_voice": voice,
                    "visual_style": vstyle,
                    "visual_concept": f"Gaya {angle} konsisten 9:16 tentang {clean} dengan hook 3 detik kuat & transisi sinematik.",
                    "is_custom": True,
                    "custom_topic": clean,
                })
            return ideas

        pov_pool = [c for c in CONCEPT_POOL if c.get("format") == STANDALONE_FORMAT_POV]
        narrator_pool = [c for c in CONCEPT_POOL if c.get("format") == STANDALONE_FORMAT_NARRATOR]

        trend_signals = self.fetch_live_trend_signals() if allow_ai else []
        chosen = []
        used_ids = set()
        format_order = [STANDALONE_FORMAT_POV, STANDALONE_FORMAT_NARRATOR]

        for idx in range(count):
            target_fmt = format_order[idx % 2] if count > 1 else random.choice(format_order)
            target_pool = pov_pool if target_fmt == STANDALONE_FORMAT_POV else narrator_pool
            picked = None

            # Saat mode AI aktif, utamakan racikan konsep BARU berbasis tren terkini dulu agar selalu segar
            if allow_ai:
                picked = self._generate_fresh_idea_via_ai(
                    target_fmt,
                    seen_titles,
                    used_ids,
                    trend_signals=trend_signals,
                    slot_idx=idx,
                )

            if not picked:
                picked = self._pick_fresh_from_pool(target_pool, sent_set, used_ids, seen_titles)
            if not picked:
                print(f"💡 [{self.role}]: Stok bank konsep '{target_fmt}' habis / butuh variasi baru -> meracik cadangan anti-duplikat...", flush=True)
                picked = self._generate_procedural_idea(target_fmt, seen_titles, sent_set, used_ids)

            used_ids.add(picked["id"])
            seen_titles.append(picked["title"])
            chosen.append(picked)

        print(f"🎬 [{self.role}]: Memilih {len(chosen)} konsep Standalone segar (Dual-Scope Anti-Ulang):", flush=True)
        for i, idea in enumerate(chosen, start=1):
            fmt = idea.get("format", STANDALONE_FORMAT_POV)
            fmt_tag = STANDALONE_FORMAT_META.get(fmt, {}).get("short_label", fmt)
            src_tag = "BARU/Auto" if idea.get("is_auto_generated") else "Vault Segar"
            print(f"   {i}. [{fmt_tag} | {src_tag}] {idea['title']} ({idea['niche']})", flush=True)
        return chosen
