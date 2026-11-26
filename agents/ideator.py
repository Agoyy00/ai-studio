import random
from config import (
    STANDALONE_FORMAT_META,
    STANDALONE_FORMAT_NARRATOR,
    STANDALONE_FORMAT_POV,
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


class IdeatorAgent:
    """Karyawan AI: Creative Director (Memilih Ide Dual-Format Standalone: POV + Narator)"""

    def __init__(self):
        self.role = "Creative Director & Trend Researcher"

    def _pick_from_pool(self, pool: list, sent_set: set, used_ids: set) -> dict:
        fresh = [c for c in pool if c["id"] not in sent_set and c["id"] not in used_ids]
        if fresh:
            return random.choice(fresh)
        older = [c for c in pool if c["id"] not in used_ids]
        if older:
            return random.choice(older)
        return random.choice(pool)

    def pick_standalone_ideas(self, count: int = 2, sent_ids: list = None, custom_topic: str = None) -> list:
        sent_set = set(sent_ids or [])

        if custom_topic and custom_topic.strip():
            clean = custom_topic.strip()
            print(f"✨ [{self.role}]: Meracik {count} variasi dual-arah dari topik '{clean}'...", flush=True)
            angles = [
                ("POV 'Gue' — Aksi & Twist Cepat", STANDALONE_FORMAT_POV, "male_energetic", "3D Pixar-style action cinema, dramatic lighting"),
                ("Narator Sinematik — Drama & Thriller", STANDALONE_FORMAT_NARRATOR, "male_narrator", "cinematic thriller film look, moody shadows, wide atmospheric framing"),
                ("POV 'Gue' — Komedi Absurd & Kocak", STANDALONE_FORMAT_POV, "female_energetic", "bright 3D cartoon comedy, expressive faces"),
                ("Narator Sinematik — Misteri & Karma", STANDALONE_FORMAT_NARRATOR, "female_expressive", "emotional modern anime cinema, warm and cool contrast lighting"),
            ]
            ideas = []
            for idx in range(count):
                angle, fmt, voice, vstyle = angles[idx % len(angles)]
                fmt_label = STANDALONE_FORMAT_META[fmt]["short_label"]
                ideas.append({
                    "id": f"custom_{fmt}_{idx + 1}",
                    "format": fmt,
                    "title": f"{clean} — {angle.split('—')[0].strip()}",
                    "niche": angle,
                    "premise": f"Cerita short movie 1-2 menit ({fmt_label}) sudut pandang {angle} tentang: {clean}.",
                    "default_voice": voice,
                    "visual_style": vstyle,
                    "visual_concept": f"Gaya {angle} konsisten 9:16 tentang {clean} dengan hook 3 detik kuat & transisi sinematik.",
                    "is_custom": True,
                    "custom_topic": clean,
                })
            return ideas

        pov_pool = [c for c in CONCEPT_POOL if c.get("format") == STANDALONE_FORMAT_POV]
        narrator_pool = [c for c in CONCEPT_POOL if c.get("format") == STANDALONE_FORMAT_NARRATOR]

        chosen = []
        used_ids = set()

        if count == 1:
            picked = self._pick_from_pool(CONCEPT_POOL, sent_set, used_ids)
            chosen.append(picked)
        else:
            # Bergantian Arah 1 (POV "Gue") dan Arah 2 (Narator "Nyeritain Seseorang")
            format_order = [STANDALONE_FORMAT_POV, STANDALONE_FORMAT_NARRATOR]
            for idx in range(count):
                target_fmt = format_order[idx % 2]
                target_pool = pov_pool if target_fmt == STANDALONE_FORMAT_POV else narrator_pool
                if not target_pool:
                    target_pool = CONCEPT_POOL
                picked = self._pick_from_pool(target_pool, sent_set, used_ids)
                used_ids.add(picked["id"])
                chosen.append(picked)

        print(f"🎬 [{self.role}]: Memilih {len(chosen)} konsep Standalone (Dual-Scope):", flush=True)
        for i, idea in enumerate(chosen, start=1):
            fmt = idea.get("format", STANDALONE_FORMAT_POV)
            fmt_tag = STANDALONE_FORMAT_META.get(fmt, {}).get("short_label", fmt)
            print(f"   {i}. [{fmt_tag}] {idea['title']} ({idea['niche']})", flush=True)
        return chosen
