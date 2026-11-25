import random


CONCEPT_POOL = [
    {
        "id": "angka_umur",
        "title": "Angka Keberuntungan Gue Minus 999",
        "niche": "Misteri Sci-Fi / Sekolah",
        "premise": "Semua orang punya angka keberuntungan 1-99 di kepala. Angka gue minus 999, bikin satu sekolah menjauh... sampai gedung sekolah terkunci otomatis!",
        "default_voice": "male_energetic",
        "visual_style": "stylized 3D animated movie frame, glowing holographic numbers, dynamic cinematic camera",
        "visual_concept": "Visual 3D Pixar-anime bersih; kontras warna angka merah terang '-999' di atas kepala tokoh utama vs angka hijau cerah milik murid lain.",
    },
    {
        "id": "dunia_bohong",
        "title": "Setiap Gue Bohong, Langsung Jadi Kenyataan",
        "niche": "Komedi Absurd / Plot Twist",
        "premise": "Pagi-pagi gue bohong ke nyokap kalau sekolah libur diserang dinosaurus... pas buka jendela, beneran ada T-Rex nyari parkir di depan gerbang!",
        "default_voice": "male_energetic",
        "visual_style": "vibrant 3D cartoon animation, exaggerated comedic expressions, sunny morning light",
        "visual_concept": "Kartun 3D penuh warna cerah ala komedi sekolah; ekspresi muka kaget ekstrim + visual absurd T-Rex & kucing oren raksasa setinggi gedung.",
    },
    {
        "id": "pesan_dari_besok",
        "title": "Chat dari Nomor Gue Sendiri Jam 3 Pagi",
        "niche": "Thriller Misteri / Time Loop",
        "premise": "Jam 3 pagi HP gue bunyi: pengirimnya nomor gue sendiri dengan pesan 'Jangan buka pintu kamar mandi jam 07.05 besok!'",
        "default_voice": "male_narrator",
        "visual_style": "cinematic dark thriller anime style, moody moonlight shadows, cold blue screen glow",
        "visual_concept": "Nuansa anime thriller malam dominan biru gelap + cahaya layar HP menyinari wajah tegang; transisi cepat antar jam dinding & gagang pintu.",
    },
    {
        "id": "harga_nama",
        "title": "Di Dunia Ini, Nama Dibayar per Huruf",
        "niche": "Distopia Komedi / Sosial",
        "premise": "Setiap huruf di KTP kena pajak bulanan mahal. Anak sultan namanya dua belas kata, sementara nama gue cuma satu huruf: 'E'.",
        "default_voice": "female_energetic",
        "visual_style": "stylized modern 3D animation, sleek futuristic city plaza, bright neon billboards",
        "visual_concept": "Dunia kota modern semi-futuristik penuh billboard pajak alfabet; komedi visual kartu KTP raksasa vs kartu mini bertuliskan huruf E.",
    },
    {
        "id": "waktu_berhenti",
        "title": "Waktu Berhenti 10 Menit Setiap Gue Bersin",
        "niche": "Fantasi Komedi / Aksi",
        "premise": "Awalnya seru bisa nyontek pas ujian tiap bersin. Sampai suatu hari gue flu berat dan seluruh dunia terancam beku selamanya!",
        "default_voice": "male_energetic",
        "visual_style": "dynamic 3D animation, frozen raindrops suspended in air, crisp dramatic sunlight",
        "visual_concept": "Efek waktu beku sinematik (tetesan air hujan & kuah bakso mengambang di udara) dengan saturasi dingin saat membeku lalu hangat saat waktu jalan.",
    },
    {
        "id": "bayangan_kabur",
        "title": "Bayangan Gue Tiba-Tiba Kabur Ninggalin Badan Gue",
        "niche": "Misteri Fantasi Unik",
        "premise": "Pas jalan pulang malam, bayangan hitam di aspal tiba-tiba berdiri sendiri, dadah-dadah ke gue, lalu lari masuk ke gang gelap!",
        "default_voice": "female_expressive",
        "visual_style": "magical realism 3D cinema, glowing streetlights at dusk, surreal shadow contrast",
        "visual_concept": "Sinematik senja berkabut dengan lampu jalan oranye kontras tinggi; fokus visual pada lantai kosong tanpa bayangan & cermin bercahaya perak.",
    },
    {
        "id": "kucing_bos",
        "title": "Bos Kantor Gue Ternyata Kucing Oren yang Menyamar",
        "niche": "Komedi Absurd / Slice of Life",
        "premise": "CEO baru gak pernah meeting tatap muka kecuali jam makan siang... ternyata di balik jas mahalnya ada tiga kucing oren numpuk!",
        "default_voice": "female_energetic",
        "visual_style": "Pixar-style office comedy animation, expressive wide-eyed characters, warm glass office",
        "visual_concept": "Kantor modern estetik dengan pencahayaan hangat; komedi fisik jas kebesaran bergerak sendiri hingga terungkap 3 kucing oren memakai dasi.",
    },
    {
        "id": "alarm_bahaya",
        "title": "Jam Tangan Ini Bunyi Deket Orang yang Bakal Celaka",
        "niche": "Thriller Aksi / Drama",
        "premise": "Sejak nemu jam antik di pasar loak, jarumnya selalu berbunyi nyaring tiap gue deket orang yang tinggal 5 menit dari bahaya maut.",
        "default_voice": "male_narrator",
        "visual_style": "cinematic suspense anime aesthetic, rainy city crosswalk, dramatic neon reflections",
        "visual_concept": "Gaya anime aksi dramatis jalanan basah habis hujan; close-up makro jarum jam menyala merah kontras saat detik-detik penyelamatan.",
    },
    {
        "id": "baca_pikiran_hewan",
        "title": "Setelah Kesetrum, Gue Bisa Denger Pikiran Kucing & Anjing",
        "niche": "Komedi / Misteri",
        "premise": "Gue pikir hewan peliharaan itu polos... sampai denger kucing komplek ngegibahin rahasia tetangga dan nyusun rencana bobol kulkas!",
        "default_voice": "female_energetic",
        "visual_style": "bright stylized 3D comedy, funny smug orange cat close-up, lively neighborhood",
        "visual_concept": "3D komedi cerah penuh warna; sudut pandang rendah sejajar mata kucing berwajah licik dengan efek gelombang telepati kartun.",
    },
    {
        "id": "lantai_minus_satu",
        "title": "Lift Sekolah Tiba-Tiba Punya Tombol Lantai Minus Satu",
        "niche": "Misteri Sekolah / Horor Ringan",
        "premise": "Gedung sekolah cuma 4 lantai. Tapi tengah malam pas lembur ekskul, muncul tombol merah menyala bertuliskan '-1'!",
        "default_voice": "female_expressive",
        "visual_style": "atmospheric mystery 3D animation, flickering elevator lights, eerie blue corridor glow",
        "visual_concept": "Koridor sekolah gelap berkabut dengan transisi warna lampu lift merah ke lorong batu tua berobor biru penuh foto siswa tahun 1950.",
    },
    {
        "id": "koin_30_detik",
        "title": "Koin Seribu yang Bisa Ngulang Waktu 30 Detik",
        "niche": "Sci-Fi / Komedi Panik",
        "premise": "Tiap kali koin tua ini dijentik, waktu mundur 30 detik. Seru banget... sampai koinnya gak sengaja ketelen adek balita gue!",
        "default_voice": "male_energetic",
        "visual_style": "energetic 3D cartoon render, glowing golden time ripples, chaotic cozy living room",
        "visual_concept": "Rumah keluarga Indonesia yang hidup dengan efek riak cahaya emas tiap waktu berputar mundur dan adegan berulang komikal.",
    },
    {
        "id": "pantulan_cermin",
        "title": "Pantulan Gue di Cermin Telat Mengikuti Gerakan",
        "niche": "Horor Misteri / Plot Twist",
        "premise": "Mulanya cuma telat sepersekian detik. Malam ini pas gue berbalik ninggalin kamar mandi, pantulan gue tetap berdiri sambil senyum!",
        "default_voice": "male_narrator",
        "visual_style": "moody cinematic horror-mystery animation, cold bathroom tile reflections, dramatic rim light",
        "visual_concept": "Pencahayaan kamar mandi dingin dramatis fokus refleksi kaca; ketegangan psikologis lewat gerakan mata & retakan cermin.",
    },
    {
        "id": "skor_kejujuran",
        "title": "Skor Kejujuran 0 sampai 100 Muncul di Atas Kepala Manusia",
        "niche": "Drama Misteri / Plot Twist",
        "premise": "Semua sahabat gue punya skor 95 ke atas. Tapi pas pacar terbaik gue ulang tahun dan bilang setia, skornya berubah merah jadi angka 2!",
        "default_voice": "female_expressive",
        "visual_style": "sleek modern anime film style, glowing digital holographic scores over heads, emotional café lighting",
        "visual_concept": "Anime romansa-drama estetik kafe malam; efek visual angka holografik hijau '100' pecah berubah merah menyala '2'.",
    },
    {
        "id": "paket_jam_usia",
        "title": "Paket Salah Alamat Berisi Penukar Usia Manusia",
        "niche": "Fantasi Gelap / Moral Twist",
        "premise": "Kotak hitam misterius itu ngasih tau gue bisa jual 1 tahun umur gue seharga satu miliar rupiah tunai... dan tombolnya nyala!",
        "default_voice": "male_narrator",
        "visual_style": "dark cinematic 3D drama, mysterious sleek black box with red screen, dramatic shadows",
        "visual_concept": "Kamar apartemen sempit berbayangan kontras tinggi dengan sorot cahaya merah dari layar mesin kotak hitam di atas meja.",
    },
    {
        "id": "aura_kosong",
        "title": "Semua Orang Punya Aura Kecuali Aku",
        "niche": "Fantasi Sekolah / Plot Twist",
        "premise": "Semua manusia lahir dengan aura bercahaya di kepala, cuma kepala gue yang kosong... sampai monster bayangan menyerang sekolah!",
        "default_voice": "male_energetic",
        "visual_style": "3D Pixar-style animated short film, neon glowing aura halos, epic dramatic lighting",
        "visual_concept": "Dunia sekolah modern penuh warna aura neon (biru, emas, oranye) dengan kontras dramatis badai ungu & ledakan cahaya anti-materi.",
    },
]


class IdeatorAgent:
    """Karyawan AI: Creative Director (Menyiapkan 4 Ide Standalone Segar + 1 Slot Series)"""

    def __init__(self):
        self.role = "Creative Director & Trend Researcher"

    def pick_standalone_ideas(self, count: int = 4, sent_ids: list = None, custom_topic: str = None) -> list:
        sent_set = set(sent_ids or [])

        if custom_topic and custom_topic.strip():
            clean = custom_topic.strip()
            print(f"✨ [{self.role}]: Meracik {count} variasi unik dari topik '{clean}'...", flush=True)
            angles = [
                ("Aksi & Twist Epik", "male_energetic", "3D Pixar-style action cinema, dramatic lighting"),
                ("Misteri Gelap & Tegang", "male_narrator", "cinematic thriller anime style, moody shadows"),
                ("Komedi Absurd & Kocak", "female_energetic", "bright 3D cartoon comedy, expressive faces"),
                ("Drama Emosional & Karma", "female_expressive", "emotional modern anime film look, warm golden light"),
                ("Sci-Fi Dunia Paralel", "male_energetic", "stylized sci-fi 3D animation, neon holographic glow"),
            ]
            ideas = []
            for idx in range(count):
                angle, voice, vstyle = angles[idx % len(angles)]
                ideas.append({
                    "id": f"custom_{idx + 1}",
                    "title": f"{clean} — Versi {angle}",
                    "niche": angle,
                    "premise": f"Cerita short movie 1-2 menit sudut pandang {angle} tentang: {clean}.",
                    "default_voice": voice,
                    "visual_style": vstyle,
                    "visual_concept": f"Gaya {angle} konsisten 9:16 tentang {clean} dengan hook pembuka kuat & transisi dinamis.",
                    "is_custom": True,
                    "custom_topic": clean,
                })
            return ideas

        fresh = [c for c in CONCEPT_POOL if c["id"] not in sent_set]
        if len(fresh) < count:
            older = [c for c in CONCEPT_POOL if c["id"] in sent_set]
            random.shuffle(fresh)
            random.shuffle(older)
            chosen = fresh + older[: max(0, count - len(fresh))]
        else:
            random.shuffle(fresh)
            chosen = fresh[:count]

        print(f"🎬 [{self.role}]: Memilih {len(chosen)} konsep Standalone segar:", flush=True)
        for i, idea in enumerate(chosen, start=1):
            print(f"   {i}. {idea['title']} ({idea['niche']})", flush=True)
        return chosen
