import random
import re
import time
import xml.etree.ElementTree as ET
import requests
from config import (
    STANDALONE_FORMAT_META,
    STANDALONE_FORMAT_NARRATOR,
    STANDALONE_FORMAT_POV,
    VOICE_PRESETS,
)
from agents.history_manager import (
    describe_recent_concept_blocks,
    extract_story_fingerprint,
    filter_active_fingerprints,
    fingerprint_similarity,
    is_concept_duplicate,
    is_title_duplicate,
)
from agents.llm_client import LLMClient, find_text_glitches

_LIVE_TREND_RSS_FEEDS = (
    ("Google Trends ID", "https://trends.google.com/trending/rss?geo=ID"),
    ("Berita Viral & Unik ID", "https://news.google.com/rss/search?q=viral+unik+misteri+fenomena+teknologi+Indonesia&hl=id&gl=ID&ceid=ID:id"),
    ("Google News Sains & Tekno ID", "https://news.google.com/rss/search?q=penemuan+unik+teknologi+fenomena+alam+Indonesia&hl=id&gl=ID&ceid=ID:id"),
    ("Antara News Top ID", "https://www.antaranews.com/rss/terkini.xml"),
)

_FRESH_HIGH_CONCEPT_ANGLES = (
    "Kuliner Tengah Malam / Warung Kaki Lima dengan Transaksi & Harga Emosional Unik",
    "Profesi Tukang Sunyi (Tukang Kunci, Penyetem Piano, Penambal Ban, Tukang Sol) Penemu Rahasia Kota",
    "Arsitektur Mustahil / Kamar Kosan / Gedung Apartemen dengan Ruangan Terlarang",
    "Komedi Absurd Benda Rumah Tangga Hidup atau Tukar Fungsi Sehari-hari yang Kacau Lucu",
    "Lelang Barang Hilang / Pegadaian Tengah Malam Menyimpan Benda Berpemilik Misterius",
    "Survival Alam Ekstrem Indonesia (Hutan Kabut, Goa Kapur, Gunung, Rawa Terpencil)",
    "Anomali Suara / Siaran Radio Bajakan / Piringan Hitam / Akustik Gedung Kosong",
    "Teka-Teki Kerajinan Tradisional (Batik, Topeng Kayu, Tenun, Gerabah) yang Menyimpan Peringatan",
    "Aturan Kota / Pajak Sosial Satire Absurd dengan Celah Hukum Lucu sekaligus Menohok",
    "Misteri Jasa Transportasi Sunyi (Bus Lintas Malam, Kapal Kargo, Feri Penyeberangan)",
    "Dilema Moral Ekstrem (Memilih Antara Rahasia Keluarga, Utang Budi, atau Kejujuran Pahit)",
    "Fenomena Tetangga & Budaya Komplek Lokal dengan Plot Twist Tak Terduga",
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
    {
        "id": "menu_warteg_tengah_malam",
        "format": STANDALONE_FORMAT_POV,
        "title": "Gue Kerja di Warteg yang Cuma Buka Saat Hujan Deras",
        "niche": "Misteri Hangat / Kuliner Unik",
        "premise": "Sebagai kasir part-time, gue bingung semua menu di warteg ini tak berharga rupiah... pembeli wajib menukar satu penyesalan mereka sebelum makan!",
        "default_voice": "female_energetic",
        "visual_style": "Studio Ghibli-inspired warm rainy night animation, steaming Indonesian dishes, amber incandescent bulb",
        "visual_concept": "Suasana hangat warteg kayu tradisional di tengah hujan malam deras dengan uap lauk keemasan beradu sinar lampu jalan basah.",
    },
    {
        "id": "tukang_kunci_panggilan",
        "format": STANDALONE_FORMAT_POV,
        "title": "Tukang Kunci Jam Dua Pagi yang Diminta Membuka Kotak Tanpa Lubang",
        "niche": "Thriller Misteri / Profesi Unik",
        "premise": "Panggilan darurat tengah malam membawaku ke rumah tua terkunci demi membuka peti baja tanpa celah... sampai gue mengenali ukiran namaku di dalamnya.",
        "default_voice": "male_energetic",
        "visual_style": "cinematic stylized 3D night thriller, brass lockpick macro shots, cold tungsten overhead shadows",
        "visual_concept": "Detail sinematik perkakas tukang kunci kuningan di bawah cahaya lampu meja dingin, membangun ketegangan ruang sempit.",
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
    {
        "id": "penyetem_piano_gedung_tua",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Penyetem Piano Buta yang Mendengar Nada Hilang di Gedung Konser",
        "niche": "Misteri Akustik / Psikologis",
        "premise": "Saat menyetem piano grand tua sebelum pembongkaran gedung konser, Pak Baskoro menyadari satu tuts bisu ternyata memicu gema sandi dari balik dinding panggung.",
        "default_voice": "male_narrator",
        "visual_style": "cinematic dark concert hall 3D drama, dusty golden stage beams, gleaming ebony piano keys",
        "visual_concept": "Aula konser kayu tua redup berselimut berkas cahaya debu keemasan; fokus makro senar piano tembaga dan ekspresi pendengaran tajam.",
    },
    {
        "id": "penambal_ban_hutan_kabut",
        "format": STANDALONE_FORMAT_NARRATOR,
        "title": "Penambal Ban Tengah Hutan yang Menolong Bus Tanpa Penumpang",
        "niche": "Horor Urban / Jalan Raya",
        "premise": "Pukul setengah dua pagi di tanjakan hutan berkabut, Darman diminta menambal ban sebuah bus antar kota yang seluruh kursinya kosong tetapi mesinnya hangat berdetak.",
        "default_voice": "female_expressive",
        "visual_style": "gritty misty roadside thriller 3D cinema, glowing red tail lights in pine forest fog, wet gravel sparks",
        "visual_concept": "Pinggir jalan hutan pinus berkabut dingin dengan sorot lampu merah belakang bus tua beradu percikan api kompresor bengkel kecil.",
    },
    {
        "id": "arsitektur_lorong_lipat",
        "format": STANDALONE_FORMAT_POV,
        "title": "Kamar Kosan Baru yang Jendelanya Menghadap Tahun Delapan Puluh",
        "niche": "Arsitektur Mustahil / Misteri",
        "premise": "Arsitektur aneh kamar baruku membuat jendelanya menghadap taman kota tahun delapan puluhan tempat seorang anak melambai minta suratnya diantar.",
        "default_voice": "female_expressive",
        "visual_style": "atmospheric magical realism 3D cinema, warm vintage amber glow outside modern concrete window",
        "visual_concept": "Kontras tajam kamar kos modern abu-abu dengan cahaya sore keemasan klasik tahun delapan puluhan di luar kusen jendela.",
    },
]

_SCHOOL_KEYWORDS_RE = re.compile(r"\b(sekolah|kampus|ujian|ekskul|kelas|murid|siswa|mahasiswa|asrama)\b", re.IGNORECASE)


def _is_school_concept(text: str) -> bool:
    return bool(_SCHOOL_KEYWORDS_RE.search(str(text or "")))

_PROC_POV_SEEDS = (
    ("Dika", "Kulkas Kosan Gue Mengeluarkan Bahan Masakan Tahun Sembilan Lima", "Komedi Misteri / Kosan", "Setiap pukul dua belas malam rak paling bawah kulkas bekas itu terisi jajanan dan koran lama yang sudah punah."),
    ("Farhan", "Warung Bakso Pojok yang Cuma Muncul Setelah Hujan Reda", "Misteri Kuliner / Kota", "Setiap selesai hujan deras, gerobak bakso lampu hijau muncul di gang buntu menjajakan resep pereda rindu."),
    ("Bella", "Semua Orang Lupa Nama Gue Setiap Matahari Terbit", "Drama Misteri / Plot Twist", "Setiap pagi sahabat dan keluargaku bangun tanpa ingat siapa gue kecuali satu penjual bunga di halte."),
    ("Andre", "Kopi Buatan Gue Bikin Orang Bicara Jujur Tanpa Rem", "Komedi Absurd / Kantor", "Salah mencampur biji kopi liar, siapa pun yang meminum racikan gue langsung membocorkan rahasia paling memalukan."),
    ("Tania", "Nomor Kursi Bioskop yang Nggak Pernah Ada di Denah", "Horor Misteri / Gedung", "Tiket nonton tengah malam menuntun gue duduk di baris M yang seharusnya tembok bata kosong."),
    ("Gilang", "Suara Ketukan Pipa Air Mengirim Kode dari Apartemen Kosong", "Thriller Psikologis", "Tiap kali gue membuka keran kamar mandi, pipa besi menjawab dengan ritme kode ketukan minta tolong dari lantai atas yang disegel."),
    ("Nando", "Saldo Rekening Gue Bertambah Saat Menyelamatkan Barang Rusak", "Drama Moral / Satire", "Setiap berhasil memperbaiki mainan atau alat usang milik tetangga miskin, saldo tabunganku bertambah persis sebesar nilai kenangannya."),
    ("Salsa", "Resep Masakan Nenek Mengembalikan Ingatan yang Hilang", "Drama Menyentuh / Keluarga", "Semangkuk sup hangat dari catatan lama membuat kakek yang pikun mendadak mengingat lokasi warisan penting."),
    ("Yoga", "Peta Pengantar Barang Selalu Memutar Masuk Kebun Bambu", "Thriller Aksi / Jalan", "Setiap mengantar orderan di atas jam sebelas, jalur navigasi mengarah ke gerbang perkebunan kosong bertuliskan namaku."),
    ("Reno", "Kipas Angin Tua Kosan Meniupkan Bisikan Penghuni Sebelumnya", "Misteri Psikologis / Audio", "Ketika baling-baling berputar di kecepatan tiga, dengungan angin membentuk kalimat pengakuan pemilik kamar terdahulu."),
)

_PROC_NARRATOR_SEEDS = (
    ("Pak Wahyu", "Petugas Kebersihan Stadion yang Menemukan Ruang Ganti Terkunci", "Horor Urban / Bangunan", "Usai laga bubar tengah malam, Pak Wahyu menemukan lorong ruang ganti tahun delapan puluhan masih menyala terang."),
    ("Sari", "Pramugari Penerbangan Larut Malam dan Kursi Kosong Tiga Belas A", "Misteri Psikologis / Udara", "Sepanjang penerbangan melewati badai, tombol panggil penumpang terus menyala dari kursi kosong yang sabuknya terpasang rapi."),
    ("Haris", "Penjaga Kebun Binatang Malam Saat Seluruh Hewan Terdiam Menatap Langit", "Misteri Sci-Fi / Alam", "Tepat pukul dua pagi, puluhan satwa buas di kandang masing-masing berhenti bergerak dan kompak menatap ke satu arah."),
    ("Bu Ratna", "Penjahit Gaun Pengantin Tua dan Benang Emas Berbisik", "Drama Misteri / Kerajinan", "Setiap kali menjahit ulang kebaya warisan langka, Bu Ratna menemukan potongan surat tersembunyi di balik lipatan bordir."),
    ("Ilham", "Montir Bengkel Pinggir Hutan yang Memperbaiki Sedan Tanpa Pengemudi", "Thriller Horor Urban", "Sebuah sedan klasik berhenti di depan bengkel pukul tiga pagi, tetapi kabin setirnya benar-benar kosong meski mesin menyala."),
    ("Dewi", "Pustakawan Arsip Malam dan Buku Tamu yang Menulis Sendiri", "Fantasi Misteri / Perpustakaan", "Setiap tengah malam di lantai tiga perpustakaan kota, tinta hitam muncul di halaman tamu mencatat nama pengunjung berikutnya."),
    ("Pak Ridwan", "Teknisi Menara Pemancar Gunung yang Menerima Siaran Suara Masa Lalu", "Survival Thriller / Pegunungan", "Di tengah badai petir puncak bukit, radio pemancar tua memutar panggilan darurat pendaki yang hilang sepuluh tahun lalu."),
    ("Tari", "Kurator Lelang Koper Tak Bertuan di Gudang Bandara", "Misteri Lelang / Drama", "Membuka koper kulit berdebu tanpa pemilik di ruang lelang bandara, Tari menemukan paspor bergambar wajah ibunya sendiri."),
    ("Bagas", "Penjaga Pintu Air Bendungan Saat Hujan Badai Mengirim Peti Besi", "Survival Ekstrem / Sungai", "Di tengah derasnya arus pintu air tengah malam, kait besi Bagas menarik kotak logam bersegel bertuliskan koordinat desanya."),
    ("Citra", "Pengrajin Topeng Kayu yang Mendengar Ketukan dari Batang Pohon Tua", "Misteri Folklore / Kerajinan", "Saat memahat topeng pertunjukan desa, pahat Citra mengenai rongga dalam kayu jati berisi medali perak peninggalan pendiri kampung."),
)


class IdeatorAgent:
    """Karyawan AI: Creative Director (Dual-Scope POV + Narator + Auto-Ideation Anti-Ulang Permanen)"""

    def __init__(self, llm_client: LLMClient = None):
        self.role = "Creative Director & Trend Researcher"
        self.llm = llm_client or LLMClient()
        self._cached_trends = None

    def fetch_live_trend_signals(self, max_items: int = 8) -> list:
        """Ambil sinyal topik terbaru Indonesia dari RSS publik (timeout 12s, retry 2x + feed cadangan)."""
        if isinstance(self._cached_trends, list):
            return self._cached_trends

        collected = []
        seen_low = set()
        headers = {"User-Agent": "AIStudioTrendBot/1.0 (+https://github.com)"}
        for source_name, url in _LIVE_TREND_RSS_FEEDS:
            res = None
            for attempt in range(2):
                try:
                    resp = requests.get(url, timeout=12.0, headers=headers)
                    if resp.status_code == 200 and resp.text.strip():
                        res = resp
                        break
                except requests.RequestException:
                    if attempt == 0:
                        time.sleep(1.5)
                        continue
            if res is None:
                continue
            try:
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
            except (ET.ParseError, ValueError):
                continue
            if len(collected) >= max_items:
                break

        self._cached_trends = collected
        if collected:
            print(f"🌐 [{self.role}]: Menarik {len(collected)} sinyal tren terkini sebagai pemantik ide segar.", flush=True)
        return collected

    def _pick_fresh_from_pool(
        self,
        pool: list,
        sent_set: set,
        used_ids: set,
        seen_titles: list,
        batch_texts: list = None,
        allow_school: bool = True,
        recent_fingerprints: list = None,
    ):
        def _pool_ok(c: dict, check_fp: bool = True) -> bool:
            if c["id"] in sent_set or c["id"] in used_ids:
                return False
            if is_title_duplicate(c["title"], seen_titles):
                return False
            blob = f"{c['title']} {c.get('premise', '')}"
            if (not allow_school) and _is_school_concept(blob):
                return False
            if is_concept_duplicate(blob, seen_titles, extra_batch_texts=batch_texts)[0]:
                return False
            if check_fp and recent_fingerprints:
                fp_c = extract_story_fingerprint(blob)
                if any(fingerprint_similarity(fp_c, (p.get("fingerprint") if isinstance(p, dict) else {})) >= 0.6 for p in recent_fingerprints[-12:]):
                    return False
            return True

        strict_fresh = [c for c in pool if _pool_ok(c, check_fp=True)]
        if strict_fresh:
            return random.choice(strict_fresh)
        fresh = [
            c for c in pool
            if c["id"] not in sent_set
            and c["id"] not in used_ids
            and not is_title_duplicate(c["title"], seen_titles)
            and (allow_school or not _is_school_concept(f"{c['title']} {c.get('premise', '')}"))
        ]
        if fresh:
            return random.choice(fresh)
        return None

    def _filter_fresh_trends(self, trend_signals: list, seen_titles: list, batch_texts: list = None) -> list:
        """Saring sinyal tren agar topik berita yang masih serumpun dengan kiriman terbaru tidak didaur ulang terus."""
        filtered = []
        for sig in trend_signals or []:
            dup_title = is_title_duplicate(sig, (seen_titles or [])[-12:], threshold=0.45)
            dup_concept, _ = is_concept_duplicate(
                sig,
                seen_titles,
                recent_window=10,
                extra_batch_texts=batch_texts,
            )
            if not dup_title and not dup_concept:
                filtered.append(sig)
        return filtered

    def _generate_fresh_idea_via_ai(
        self,
        target_fmt: str,
        seen_titles: list,
        used_ids: set,
        trend_signals: list = None,
        slot_idx: int = 0,
        batch_texts: list = None,
        allow_school: bool = True,
    ):
        is_narrator = target_fmt == STANDALONE_FORMAT_NARRATOR
        fmt_desc = (
            "NARATOR ORANG KETIGA ('nyeritain seseorang': tokoh dewasa/profesi unik seperti penyetem piano, penambal ban malam, kurator lelang, teknisi menara, petugas pos, arsitek; latar luas, thriller/survival/drama karma/misteri)"
            if is_narrator
            else "POV ORANG PERTAMA ('gue': cepat, imajinatif, high-concept sci-fi/komedi absurd/thriller psikologis/kuliner aneh/profesi sampingan)"
        )
        avoid_ctx = ", ".join((seen_titles or [])[-40:])
        blocked_motifs = describe_recent_concept_blocks(seen_titles, recent_window=12, extra_batch_texts=batch_texts)
        angle_offset = (len(seen_titles or []) + slot_idx * 5) % len(_FRESH_HIGH_CONCEPT_ANGLES)
        angle_hint = _FRESH_HIGH_CONCEPT_ANGLES[angle_offset]

        fresh_trends = self._filter_fresh_trends(trend_signals or [], seen_titles, batch_texts=batch_texts)
        # Slot berbeda mendapat pemicu tren berbeda (atau murni fiksi orisinal bila tren kurang relevan)
        trend_slice = fresh_trends[slot_idx::2][:2] if fresh_trends else []
        trend_ctx = "; ".join(trend_slice)

        batch_avoid = " | ".join(batch_texts or [])
        school_rule_txt = "" if allow_school else "BATAS LATAR SEKOLAH: Slot lain sudah berlatar sekolah/kampus; konsep ini WAJIB NON-SEKOLAH/NON-KAMPUS.\n"
        prompt = (
            f"Buat 1 KONSEP IDE CERITA PENDEK FIKSI/SEMI-FIKSI PALING SEGAR, UNIK, & BERBEDA JAUH untuk YouTube Shorts (durasi 1:20-1:50).\n"
            f"Format: {fmt_desc}\n"
            f"Arah & Dunia Cerita Wajib: {angle_hint}\n"
            + school_rule_txt
            + (
                f"Referensi Tren Tambahan (hanya pakai sebagai pemantik latar bila cocok dengan dunia cerita di atas, BUKAN berita datar): {trend_ctx}\n"
                if trend_ctx
                else ""
            )
            + (f"SLOT LAIN DALAM PAKET HARI INI (WAJIB 100% BEDA DUNIA, BEDA BENDA, BEDA KONFLIK): {batch_avoid}\n" if batch_avoid else "")
            + (f"BLOKIR RUMPUN KONSEP TERAKHIR (DILARANG KERAS mengambil benda, profesi, latar, atau gimmick yang mirip dengan elemen ini): {blocked_motifs}\n" if blocked_motifs else "")
            + (f"DILARANG mengulang ide atau pola judul lama ini: {avoid_ctx}\n" if avoid_ctx else "")
            + "ANTI-KLISE KERAS: Jangan pakai 'papan skor/klasemen/stadion/peluit', 'angka/aura di atas kepala', 'jam mundur/henti waktu', 'brankas kakek/gedung arsip', 'aplikasi pengubah nasib', atau 'cermin/bayangan'. Ciptakan mekanik cerita BARU yang mengejutkan di 3 detik pertama!\n"
            + "Pastikan 'premise' secara eksplisit menjelaskan: (1) siapa tokohnya, (2) apa mekanik unik/misterinya, (3) apa OBJEKTIF/tujuan aksinya, dan (4) apa taruhan jika gagal.\n"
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
            premise = str(data.get("premise", "")).strip()
            if not title or len(title.split()) < 4:
                errs.append("judul terlalu pendek")
            elif (not allow_school) and _is_school_concept(f"{title} {premise}"):
                errs.append("jatah latar sekolah/kampus per batch sudah terpakai di slot lain")
            elif is_title_duplicate(title, seen_titles):
                errs.append(f"judul terlalu mirip ide sebelumnya: '{title}'")
            else:
                dup_concept, reason = is_concept_duplicate(
                    f"{title} {premise}",
                    seen_titles,
                    recent_window=10,
                    extra_batch_texts=batch_texts,
                )
                if dup_concept:
                    errs.append(f"konsep masih serumpun/nyambung dengan ide lama ({reason})")
            errs.extend(find_text_glitches(title, expected_lang="id"))
            errs.extend(find_text_glitches(premise, expected_lang="id"))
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

    def _generate_procedural_idea(
        self,
        target_fmt: str,
        seen_titles: list,
        sent_set: set,
        used_ids: set,
        batch_texts: list = None,
    ) -> dict:
        """Cadangan ide dinamis anti-ulang saat bank Vault habis dan AI sedang tidak tersedia."""
        is_narrator = target_fmt == STANDALONE_FORMAT_NARRATOR
        seeds = _PROC_NARRATOR_SEEDS if is_narrator else _PROC_POV_SEEDS

        for idx, (lead, title, niche, premise) in enumerate(seeds, start=1):
            pid = f"proc_{target_fmt}_{idx}"
            if (
                pid not in sent_set
                and pid not in used_ids
                and not is_title_duplicate(title, seen_titles)
                and not is_concept_duplicate(f"{title} {premise}", seen_titles, extra_batch_texts=batch_texts)[0]
            ):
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
        recent_fingerprints: list = None,
    ) -> list:
        sent_set = set(sent_ids or [])
        seen_titles = list(sent_titles or [])
        recent_fingerprints = filter_active_fingerprints(recent_fingerprints)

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
        batch_texts = []
        school_used = 0
        format_order = [STANDALONE_FORMAT_POV, STANDALONE_FORMAT_NARRATOR]

        for idx in range(count):
            target_fmt = format_order[idx % 2] if count > 1 else random.choice(format_order)
            target_pool = pov_pool if target_fmt == STANDALONE_FORMAT_POV else narrator_pool
            allow_school = school_used < 1
            picked = None

            # Saat mode AI aktif, utamakan racikan konsep BARU berbasis tren terkini dulu agar selalu segar
            if allow_ai:
                picked = self._generate_fresh_idea_via_ai(
                    target_fmt,
                    seen_titles,
                    used_ids,
                    trend_signals=trend_signals,
                    slot_idx=idx,
                    batch_texts=batch_texts,
                    allow_school=allow_school,
                )

            if not picked:
                picked = self._pick_fresh_from_pool(
                    target_pool,
                    sent_set,
                    used_ids,
                    seen_titles,
                    batch_texts=batch_texts,
                    allow_school=allow_school,
                    recent_fingerprints=recent_fingerprints,
                )
            if not picked:
                print(f"💡 [{self.role}]: Stok bank konsep '{target_fmt}' habis / butuh variasi baru -> meracik cadangan anti-duplikat...", flush=True)
                picked = self._generate_procedural_idea(target_fmt, seen_titles, sent_set, used_ids, batch_texts=batch_texts)

            used_ids.add(picked["id"])
            seen_titles.append(picked["title"])
            blob_p = f"{picked['title']} {picked.get('premise', '')}"
            if _is_school_concept(blob_p):
                school_used += 1
            batch_texts.append(blob_p)
            chosen.append(picked)

        print(f"🎬 [{self.role}]: Memilih {len(chosen)} konsep Standalone segar (Dual-Scope Anti-Ulang):", flush=True)
        for i, idea in enumerate(chosen, start=1):
            fmt = idea.get("format", STANDALONE_FORMAT_POV)
            fmt_tag = STANDALONE_FORMAT_META.get(fmt, {}).get("short_label", fmt)
            src_tag = "BARU/Auto" if idea.get("is_auto_generated") else "Vault Segar"
            print(f"   {i}. [{fmt_tag} | {src_tag}] {idea['title']} ({idea['niche']})", flush=True)
        return chosen
