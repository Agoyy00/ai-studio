import random


# Bank 15 konsep cerita high-concept lintas genre untuk Shorts/Reels/TikTok (~1 menit)
CONCEPT_POOL = [
    {
        "id": "aura_kosong",
        "title": "Semua Orang Punya Aura Kecuali Aku",
        "niche": "Fantasi Sekolah / Plot Twist",
        "premise": "Di dunia di mana semua orang lahir dengan aura bercahaya di kepala, kepalaku kosong... sampai monster bayangan menyerang sekolah!",
        "default_voice": "male_energetic",
        "visual_style": "3D Pixar-style animated short film, dramatic lighting, vibrant cinematic colors",
    },
    {
        "id": "angka_umur",
        "title": "Angka Keberuntungan Gue Minus 999",
        "niche": "Misteri Sci-Fi / Sekolah",
        "premise": "Setiap orang punya angka keberuntungan 1-99 di kepala. Angka gue minus 999, bikin satu sekolah menjauh... sampai gedung terkunci sistem!",
        "default_voice": "male_energetic",
        "visual_style": "stylized 3D animated movie frame, sci-fi glow effects, dynamic camera angle",
    },
    {
        "id": "dunia_bohong",
        "title": "Setiap Gue Bohong, Langsung Jadi Kenyataan",
        "niche": "Komedi Absurd / Plot Twist",
        "premise": "Pagi-pagi gue bohong ke nyokap kalau sekolah diserang dinosaurus... pas buka jendela, beneran ada T-Rex nyari parkir!",
        "default_voice": "male_energetic",
        "visual_style": "vibrant 3D cartoon animation, expressive comedic faces, sunny morning lighting",
    },
    {
        "id": "pesan_dari_besok",
        "title": "Chat dari Nomor Gue Sendiri Jam 3 Pagi",
        "niche": "Thriller Misteri / Time Loop",
        "premise": "Jam 3 pagi HP gue bunyi: pengirimnya nomor gue sendiri dengan pesan 'Jangan buka pintu kamar jam 07.05 besok!'",
        "default_voice": "male_narrator",
        "visual_style": "cinematic dark thriller anime style, moody blue bedroom lighting, suspenseful close-up",
    },
    {
        "id": "harga_nama",
        "title": "Di Dunia Ini, Nama Dibayar per Huruf",
        "niche": "Distopia Komedi / Sosial",
        "premise": "Setiap huruf di KTP kena pajak bulanan mahal. Orang kaya namanya panjang banget, sementara gue cuma dipanggil satu huruf: 'E'.",
        "default_voice": "female_energetic",
        "visual_style": "stylized modern 3D animation, futuristic city hall, humorous contrast, crisp lighting",
    },
    {
        "id": "waktu_berhenti",
        "title": "Waktu Berhenti 10 Menit Setiap Gue Bersin",
        "niche": "Fantasi Komedi / Aksi",
        "premise": "Awalnya seru bisa nyontek pas ujian tiap bersin. Sampai suatu hari gue flu berat dan dunia terancam beku selamanya!",
        "default_voice": "male_energetic",
        "visual_style": "dynamic 3D animation, frozen raindrops in mid-air, dramatic golden hour lighting",
    },
    {
        "id": "bayangan_kabur",
        "title": "Bayangan Gue Tiba-Tiba Kabur Ninggalin Badan Gue",
        "niche": "Misteri Fantasi Unik",
        "premise": "Pas lagi jalan pulang, bayangan hitam di aspal tiba-tiba berdiri sendiri, dadah-dadah ke gue, lalu lari masuk ke gang gelap!",
        "default_voice": "female_expressive",
        "visual_style": "magical realism 3D cinema, glowing streetlights at dusk, surreal fantasy atmosphere",
    },
    {
        "id": "kucing_bos",
        "title": "Bos Kantor Gue Ternyata Kucing Oren yang Menyamar",
        "niche": "Komedi Absurd / Slice of Life",
        "premise": "Gue curiga kenapa CEO baru gak pernah keluar ruangan kecuali jam makan siang... ternyata dia cuma tiga kucing oren numpuk dalam jas!",
        "default_voice": "female_energetic",
        "visual_style": "Pixar-style office comedy animation, expressive wide-eyed characters, warm office lighting",
    },
    {
        "id": "alarm_bahaya",
        "title": "Jam Tangan Ini Bunyi Deket Orang yang Bakal Celaka",
        "niche": "Thriller Aksi / Drama",
        "premise": "Sejak nemu jam tua di pasar loak, jarumnya selalu bunyi keras setiap kali gue deket orang yang tinggal 5 menit dari kecelakaan.",
        "default_voice": "male_narrator",
        "visual_style": "cinematic suspense anime aesthetic, rainy city crosswalk, neon reflections",
    },
    {
        "id": "baca_pikiran_hewan",
        "title": "Setelah Kesetrum, Gue Bisa Denger Pikiran Kucing & Anjing",
        "niche": "Komedi / Misteri",
        "premise": "Gue pikir hewan peliharaan itu polos... sampai denger kucing komplek ngegibahin rahasia tetangga dan nyusun rencana kudeta kulkas!",
        "default_voice": "female_energetic",
        "visual_style": "bright stylized 3D comedy, funny smug orange cat close-up, lively suburban neighborhood",
    },
    {
        "id": "lantai_minus_satu",
        "title": "Lift Sekolah Tiba-Tiba Punya Tombol Lantai Minus Satu",
        "niche": "Misteri Sekolah / Horor Ringan",
        "premise": "Sekolah gue cuma punya 4 lantai. Tapi tengah malam pas lembur ekskul, muncul tombol merah menyala bertuliskan '-1'.",
        "default_voice": "female_expressive",
        "visual_style": "atmospheric mystery 3D animation, flickering elevator lights, eerie shadows",
    },
    {
        "id": "koin_30_detik",
        "title": "Koin Seribu yang Bisa Ngulang Waktu 30 Detik",
        "niche": "Sci-Fi / Plot Twist",
        "premise": "Tiap kali gue jentikkan koin tua ini, waktu mundur 30 detik. Berguna banget... sampai koinnya ketelen adek gue yang balita!",
        "default_voice": "male_energetic",
        "visual_style": "energetic 3D cartoon render, glowing golden time ripples, chaotic living room",
    },
    {
        "id": "pantulan_cermin",
        "title": "Pantulan Gue di Cermin Telat Mengikuti Gerakan",
        "niche": "Horor Misteri / Plot Twist",
        "premise": "Mulanya telat sepersekian detik, gw kira cuma ngantuk. Malam ini pas gue berbalik pergi, pantulan gue tetap berdiri sambil senyum!",
        "default_voice": "male_narrator",
        "visual_style": "moody cinematic horror-mystery animation, dim bathroom mirror, dramatic rim light",
    },
    {
        "id": "skor_kejujuran",
        "title": "Skor Kejujuran 0 sampai 100 Muncul di Atas Kepala Manusia",
        "niche": "Drama Misteri / Sosial",
        "premise": "Semua sahabat gue punya skor 95 ke atas. Tapi pas pacar terbaik gue ulang tahun, skornya mendadak turun jadi angka 2!",
        "default_voice": "female_expressive",
        "visual_style": "sleek modern anime film style, glowing holographic numbers over heads, emotional lighting",
    },
    {
        "id": "paket_jam_usia",
        "title": "Paket Salah Alamat Berisi Penukar Usia Manusia",
        "niche": "Fantasi Gelap / Moral Twist",
        "premise": "Kotak hitam itu ngasih tau gue bisa jual 1 tahun umur gue seharga 1 miliar rupiah... dan tombol 'KONFIRMASI' udah menyala.",
        "default_voice": "male_narrator",
        "visual_style": "dark cinematic 3D drama, mysterious glowing black box on desk, dramatic shadows",
    },
]


class IdeatorAgent:
    """Karyawan AI: Creative Director (Memilih 5 Konsep Cerita Unik & Segar per Batch)"""

    def __init__(self):
        self.role = "Creative Director & Trend Researcher"

    def pick_batch_ideas(self, count: int = 5, sent_ids: list = None, custom_topic: str = None) -> list:
        sent_set = set(sent_ids or [])

        if custom_topic and custom_topic.strip():
            clean = custom_topic.strip()
            print(f"✨ [{self.role}]: Meracik {count} variasi cerita unik dari topik '{clean}'...", flush=True)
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
                    "premise": f"Cerita viral 1 menit sudut pandang {angle} tentang: {clean}.",
                    "default_voice": voice,
                    "visual_style": vstyle,
                    "is_custom": True,
                    "custom_topic": clean,
                })
            return ideas

        # Pilih konsep dari bank yang BELUM pernah dikirim
        fresh = [c for c in CONCEPT_POOL if c["id"] not in sent_set]
        if len(fresh) < count:
            # Jika hampir habis, lengkapi dengan sisa pool yang paling lama tidak dipakai
            older = [c for c in CONCEPT_POOL if c["id"] in sent_set]
            random.shuffle(fresh)
            chosen = fresh + older[: max(0, count - len(fresh))]
        else:
            # Usahakan campuran niche & gender suara seimbang
            chosen = list(fresh[:count])
            if len(fresh) > count:
                random.shuffle(fresh)
                chosen = fresh[:count]

        print(f"🎬 [{self.role}]: Memilih {len(chosen)} konsep cerita segar:", flush=True)
        for i, idea in enumerate(chosen, start=1):
            print(f"   {i}. {idea['title']} ({idea['niche']})", flush=True)
        return chosen
