import json
import os
import re
import time
import requests

# Naskah lengkap 10 adegan (~60 detik) gaya Sabian Clips POV orang pertama (Mode Standalone)
CURATED_SCRIPTS = {
    "aura_kosong": [
        {
            "scene_id": 1,
            "voiceover": "Di dunia ini, setiap manusia lahir dengan aura bercahaya di atas kepalanya. Kecuali gue.",
            "visual_prompt": "standing in front of a bathroom mirror looking shocked and confused, looking up at empty space above his head while through the window people outside have bright glowing red and blue halos",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 2,
            "voiceover": "Temen sebangku gue dapet aura biru yang artinya jenius. Dan si ketua kelas punya aura emas super langka.",
            "visual_prompt": "sitting inside a bright high school classroom looking sideways awkwardly, other students nearby have glowing blue and golden neon auras floating above their heads",
            "camera_motion": "pan_right"
        },
        {
            "scene_id": 3,
            "voiceover": "Sementara kepala gue? Kosong melompong! Gak ada warna, gak ada cahaya, bahkan nyamuk aja males deket.",
            "visual_prompt": "sitting alone on a school bench looking gloomy, empty space above his head with a tiny comical dust cloud, dark moody shadows",
            "camera_motion": "zoom_out"
        },
        {
            "scene_id": 4,
            "voiceover": "Tiap hari gue selalu diketawain dan dibilang manusia gagal yang gak punya masa depan sama sekali.",
            "visual_prompt": "surrounded by laughing school bullies with fiery orange glowing auras pointing fingers at him, he looks down sadly holding his backpack strap",
            "camera_motion": "pan_left"
        },
        {
            "scene_id": 5,
            "voiceover": "Tapi semuanya berubah pas hari Selasa siang, waktu langit di luar sekolah tiba-tiba berubah jadi hitam pekat!",
            "visual_prompt": "looking out the classroom window in terror as the daytime sky outside suddenly turns pitch black with eerie purple lightning clouds",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 6,
            "voiceover": "Seekor monster bayangan raksasa muncul dan mulai menyedot semua aura bercahaya milik murid-murid di sekolah!",
            "visual_prompt": "a giant shadowy smoky monster with glowing red eyes crashing into the school courtyard, draining colorful light beams from terrified fleeing students",
            "camera_motion": "zoom_out"
        },
        {
            "scene_id": 7,
            "voiceover": "Si ketua kelas yang punya aura emas langsung tumbang dalam satu detik! Semua orang cuma bisa teriak panik.",
            "visual_prompt": "terrified students fallen on the ground with their golden auras completely extinguished, dramatic smoke and debris flying in the school yard",
            "camera_motion": "pan_right"
        },
        {
            "scene_id": 8,
            "voiceover": "Pas monster itu maju mau nyerang gue, anehnya dia malah berhenti mendadak... dan mundur ketakutan!",
            "visual_prompt": "standing bravely facing the giant shadow monster, the monster recoils backwards in fear while his eyes begin to glow with intense golden light",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 9,
            "voiceover": "Ternyata, alasan kepala gue kosong selama ini bukan karena gak punya aura. Tapi karena aura gue itu anti-materi penghancur monster!",
            "visual_prompt": "floating slightly off the ground as a massive blinding black-and-gold shockwave aura erupts from behind him, shattering the shadow monster into sparks",
            "camera_motion": "zoom_out"
        },
        {
            "scene_id": 10,
            "voiceover": "Sekarang satu sekolah cuma bisa melongo diam. Menurut kalian, aura apa yang paling keren di dunia ini?",
            "visual_prompt": "standing coolly in the sunlit school courtyard with a faint golden halo behind him while stunned classmates stare in awe in the background",
            "camera_motion": "zoom_in"
        }
    ],
    "angka_umur": [
        {
            "scene_id": 1,
            "voiceover": "Di dunia ini, setiap orang punya angka keberuntungan di atas kepala. Tapi angka di kepala gue... minus sembilan sembilan sembilan!",
            "visual_prompt": "looking up nervously at a glowing red floating number minus 999 above his own head in a crowded city street, shocked expression",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 2,
            "voiceover": "Orang yang angkanya di atas delapan puluh selalu menang undian dan disayang semua orang.",
            "visual_prompt": "watching happy people in a bright park with glowing green numbers 85 and 92 floating over their heads catching falling coins and confetti",
            "camera_motion": "pan_right"
        },
        {
            "scene_id": 3,
            "voiceover": "Sedangkan gue? Baru jalan tiga langkah aja langsung keinjek genangan air, terus dikejar anjing tetangga!",
            "visual_prompt": "running frantically down a street splashing through a mud puddle while a funny angry bulldog chases right behind him",
            "camera_motion": "pan_left"
        },
        {
            "scene_id": 4,
            "voiceover": "Gara-gara angka minus itu, gak ada satu pun temen di kelas yang berani duduk deket-deket sama gue.",
            "visual_prompt": "sitting at a desk in an empty corner of a busy classroom, all other students moved far away staring cautiously at his glowing red minus number",
            "camera_motion": "zoom_out"
        },
        {
            "scene_id": 5,
            "voiceover": "Sampai suatu hari saat ujian nasional, sistem komputer kota mendadak eror dan mengunci gedung sekolah!",
            "visual_prompt": "inside a school hallway as red emergency alarm lights flash and heavy metallic blast doors slam shut trapping everyone inside",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 6,
            "voiceover": "Layar raksasa nunjukin satu ruangan aman, tapi kodenya cuma kebuka kalau di-scan angka keberuntungan paling langka.",
            "visual_prompt": "a crowd of panicked students trying to scan their glowing green numbers on a locked futuristic security scanner that flashes red error",
            "camera_motion": "pan_right"
        },
        {
            "scene_id": 7,
            "voiceover": "Semua anak berangka sembilan puluh udah nyoba, tapi pintu tetap terkunci rapat. Oksigen mulai menipis!",
            "visual_prompt": "students coughing and looking exhausted against the locked metallic door as sparks fly from the control panel",
            "camera_motion": "pan_left"
        },
        {
            "scene_id": 8,
            "voiceover": "Dengan nekat, gue maju nempelin dahi gue ke scanner. Semua orang teriak nyuruh gue mundur!",
            "visual_prompt": "stepping forward boldly towards the glowing security scanner while classmates behind shout in panic trying to stop him",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 9,
            "voiceover": "Tiba-tiba layar berubah hijau terang! Ternyata minus sembilan sembilan sembilan itu bukan angka sial, melainkan kode master administrator!",
            "visual_prompt": "a bright emerald green holographic beam scanning his face and unlocking the massive steel doors with golden light pouring into the hallway",
            "camera_motion": "zoom_out"
        },
        {
            "scene_id": 10,
            "voiceover": "Sejak hari itu, angka minus gue jadi buruan paling dicari di dunia. Kalian pilih angka sembilan puluh atau minus ini?",
            "visual_prompt": "smiling confidently walking out into bright sunlight while amazed students follow behind him with respectful expressions",
            "camera_motion": "zoom_in"
        }
    ],
    "dunia_bohong": [
        {
            "scene_id": 1,
            "voiceover": "Gue baru sadar punya kutukan paling aneh sedunia: setiap gue bohong, kebohongan itu langsung jadi kenyataan detik itu juga!",
            "visual_prompt": "standing in his bedroom looking utterly shocked as a real flying blue elephant appears right in front of his bed",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 2,
            "voiceover": "Pagi tadi pas telat bangun, gue ngasal bilang ke nyokap kalau sekolah libur karena diserang dinosaurus.",
            "visual_prompt": "talking hurriedly on a smartphone in his pajamas while eating toast in a cozy kitchen, sly mischievous grin",
            "camera_motion": "pan_right"
        },
        {
            "scene_id": 3,
            "voiceover": "Pas gue buka tirai jendela... beneran ada T-Rex lagi nyari parkir di depan gerbang sekolah gue!",
            "visual_prompt": "peeking wide-eyed through bedroom curtains to see a giant cartoonish green T-Rex dinosaur standing confused outside a modern school gate",
            "camera_motion": "zoom_out"
        },
        {
            "scene_id": 4,
            "voiceover": "Panik dong! Gue langsung lari ke sekolah sambil mikir cara benerin kekacauan ini sebelum guru-guru pingsan.",
            "visual_prompt": "sprinting down a suburban sidewalk with his school backpack bouncing, panicked expression, vibrant sunny morning lighting",
            "camera_motion": "pan_left"
        },
        {
            "scene_id": 5,
            "voiceover": "Di depan gerbang, temen-temen gue udah pada lari terbirit-birit. Si T-Rex malah mau makan mobil kepala sekolah!",
            "visual_prompt": "chaotic scene outside school as colorful cartoon students flee and the huge T-Rex leans down sniffing a shiny red sedan car",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 6,
            "voiceover": "Otak gue langsung muter cepet. Kalau kebohongan gue jadi nyata, berarti gue tinggal bohong lagi buat ngelawan dia!",
            "visual_prompt": "close up determined expression with a glowing lightbulb moment, eyes narrowed heroically against dramatic background",
            "camera_motion": "zoom_in"
        },
        {
            "scene_id": 7,
            "voiceover": "Gue teriak kenceng banget: 'Eh guys liat tuh! Dinosaurusnya sebenernya takut sama kucing oren raksasa!'",
            "visual_prompt": "cupping hands around his mouth shouting loudly toward the sky in the middle of the chaotic school yard",
            "camera_motion": "pan_right"
        },
        {
            "scene_id": 8,
            "voiceover": "BOOM! Muncul kucing oren segede gedung tiga lantai yang langsung mengeong keras bikin si T-Rex kabur ngacir!",
            "visual_prompt": "a colossal fluffy orange tabby cat towering over the school buildings meowing fiercely as the scared T-Rex runs away comically",
            "camera_motion": "zoom_out"
        },
        {
            "scene_id": 9,
            "voiceover": "Masalahnya... sekarang gue bingung gimana cara ngilangin kucing oren segede gaban yang minta dielus di lapangan ini!",
            "visual_prompt": "sweatdropping nervously as the giant cute orange cat purrs and nudges him affectionately knocking over basketball hoops",
            "camera_motion": "pan_left"
        },
        {
            "scene_id": 10,
            "voiceover": "Kira-kira kebohongan apa lagi nih yang aman buat gue ucapin sekarang? Tulis ide kalian di komentar!",
            "visual_prompt": "shrugging comically at the camera in the foreground while the massive fluffy orange cat naps happily across the entire school field behind him",
            "camera_motion": "zoom_in"
        }
    ]
}


class ScriptwriterAgent:
    """Karyawan AI: Head Screenwriter (Standalone + Multi-Part 3-Draft Alternatif)"""
    def __init__(self):
        self.role = "Head Screenwriter"

    def _call_llm_json(self, prompt: str) -> dict:
        """Memanggil LLM gratis (Gemini atau Pollinations POST JSON) untuk menghasilkan struktur JSON."""
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"}
                }
                res = requests.post(url, json=payload, timeout=45)
                if res.status_code == 200:
                    text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return self._extract_json(text)
            except Exception as e:
                print(f"   ⚠️ Gemini API dilewati: {e}")

        # Pollinations POST API gratis (0 API key) dengan handler cooldown 45s
        for attempt in range(1, 3):
            try:
                payload = {
                    "messages": [
                        {"role": "system", "content": "You are a viral YouTube Shorts animation scriptwriter. Always reply with strictly valid JSON only."},
                        {"role": "user", "content": prompt}
                    ],
                    "model": "openai",
                    "jsonMode": True
                }
                res = requests.post("https://text.pollinations.ai/", json=payload, timeout=60)
                if res.status_code == 200 and len(res.text) > 50:
                    parsed = self._extract_json(res.text)
                    if parsed:
                        return parsed
                elif res.status_code in (402, 429):
                    wait_sec = 46
                    match = re.search(r'Retry after (\d+)s', res.text)
                    if match:
                        wait_sec = int(match.group(1)) + 3
                    print(f"   ⏳ Cooldown teks LLM {wait_sec}s (Percobaan {attempt}/2)...")
                    time.sleep(wait_sec)
            except Exception as e:
                print(f"   ⚠️ Pollinations LLM error: {e}")
                time.sleep(3)

        return None

    def _extract_json(self, raw_text: str):
        try:
            # Bersihkan markdown fence jika ada
            cleaned = re.sub(r'^```json\s*|\s*```$', '', raw_text.strip(), flags=re.MULTILINE)
            return json.loads(cleaned)
        except Exception:
            match = re.search(r'(\{.*\}|\[.*\])', raw_text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except Exception:
                    pass
        return None

    def generate_series_drafts(self, series_data: dict, feedback: str = None) -> list:
        """Membuat 3 alternatif draft naskah menarik (~1 menit / 10 adegan) yang menyambung serial."""
        part_num = series_data.get("current_part", 1)
        title = series_data.get("title", "Serial Animasi")
        char_bible = series_data.get("character_bible", "")
        summary = series_data.get("story_summary", "")
        cliffhanger = series_data.get("last_cliffhanger", "")

        print(f"✍️ [{self.role}]: Menyusun 3 alternatif draft naskah untuk '{title}' (Part {part_num})...")

        continuity_ctx = (
            f"Ini adalah PART {part_num} (lanjutan langsung). "
            f"Ringkasan cerita sebelumnya:\n{summary}\n"
            f"Cliffhanger terakhir di Part {part_num - 1}: {cliffhanger}\n"
            "Adegan 1 wajib menyambung langsung dari cliffhanger atau recap super singkat 1 kalimat lalu lanjut!"
            if part_num > 1 and summary
            else "Ini adalah PART 1 (episode pembuka serial). Buat pengenalan dunia, hook gila di 3 detik pertama, konflik seru, dan akhiri dengan cliffhanger menggantung untuk Part 2!"
        )

        feedback_ctx = f"\nARAHAN KHUSUS / REVISI DARI SUTRADARA (WAJIB IKUTI): {feedback}\n" if feedback else ""

        prompt = (
            f"Buat 3 ALTERNATIF DRAFT NASKAH yang berbeda namun sama-sama sangat menarik untuk video pendek animasi 1 menit "
            f"gaya Sabian Clips (YouTube Shorts).\n"
            f"Judul Serial: {title}\n"
            f"Karakter Tetap (Story Bible): {char_bible}\n"
            f"{continuity_ctx}\n"
            f"{feedback_ctx}\n"
            f"Masing-masing dari 3 alternatif harus punya sudut pandang cerita yang unik:\n"
            f"- Opsi 1: Fokus Aksi Epik / Kekuatan Rahasia\n"
            f"- Opsi 2: Fokus Misteri / Pengkhianatan / Plot Twist Gelap\n"
            f"- Opsi 3: Fokus Komedi Absurd / Karakter Baru yang Tak Terduga\n\n"
            f"Aturan ketat setiap opsi:\n"
            f"1. Bahasa Indonesia POV orang pertama ('gue', 'lu', 'tiba-tiba'), cepat, seru, bikin penasaran.\n"
            f"2. Wajib punya tepat 10 adegan per opsi, masing-masing voiceover 12-17 kata.\n"
            f"3. Wajib ada 'visual_prompt' dalam BAHASA INGGRIS murni yang menyebut karakter tetap sesuai Story Bible (tanpa teks Indonesia).\n"
            f"4. Wajib ditutup dengan 'cliffhanger' ekstrem agar penonton nunggu Part {part_num + 1}.\n\n"
            f"Kembalikan HANYA JSON object dengan key 'drafts' berisi array 3 object. Format setiap object:\n"
            f"{{\"option_id\": 1, \"angle\": \"...\", \"episode_title\": \"...\", \"premise\": \"...\", "
            f"\"part_summary\": \"...\", \"cliffhanger\": \"...\", "
            f"\"scenes\": [{{\"scene_id\": 1, \"voiceover\": \"...\", \"visual_prompt\": \"...\", \"camera_motion\": \"zoom_in\"}}]}}"
        )

        llm_res = self._call_llm_json(prompt)
        if llm_res and isinstance(llm_res.get("drafts"), list) and len(llm_res["drafts"]) >= 2:
            valid_drafts = []
            for idx, d in enumerate(llm_res["drafts"][:3], start=1):
                if isinstance(d.get("scenes"), list) and len(d["scenes"]) >= 6:
                    d["option_id"] = idx
                    valid_drafts.append(d)
            if len(valid_drafts) >= 2:
                print(f"✅ {len(valid_drafts)} Alternatif Draft Naskah AI berhasil diracik untuk Part {part_num}!")
                return valid_drafts

        print(f"   ℹ️ Menggunakan paket 3 alternatif naskah berseri terkurasi untuk Part {part_num}.")
        return self._build_series_fallback_drafts(series_data, feedback)

    def _build_series_fallback_drafts(self, series_data: dict, feedback: str = None) -> list:
        part_num = series_data.get("current_part", 1)
        title = series_data.get("title", "Serial Animasi")
        last_cliff = series_data.get("last_cliffhanger", "sosok misterius muncul dari balik bayangan")
        fb_note = f" (Sesuai catatan: {feedback})" if feedback else ""

        if part_num == 1:
            return [
                {
                    "option_id": 1,
                    "angle": "Aksi Epik & Kebangkitan Kekuatan",
                    "episode_title": "Rahasia Aura Kosong di Hari Terburuk",
                    "premise": f"Raka dihina satu sekolah karena kepalanya tanpa aura, sampai monster bayangan menyerang dan aura anti-materinya mulai bangkit.{fb_note}",
                    "part_summary": "Raka hidup diejek karena tak punya aura. Saat monster bayangan menyerang sekolah, monster itu justru takut mendekati Raka karena aura Raka ternyata anti-materi.",
                    "cliffhanger": "Di balik asap reruntuhan, muncul gadis misterius berjaket ungu yang berbisik: 'Akhirnya ketemu juga, Pemilik Aura Nol!'",
                    "scenes": self._scenes_part1_action()
                },
                {
                    "option_id": 2,
                    "angle": "Misteri Gelap & Rahasia Sekolah",
                    "episode_title": "Sekolah yang Menyembunyikan Peringkat Terlarang",
                    "premise": f"Raka menemukan ruangan rahasia di bawah sekolah yang membuktikan pemilik aura kosong sebenarnya bukan manusia biasa.{fb_note}",
                    "part_summary": "Saat menghindari perundungan, Raka terjatuh ke ruang bawah tanah sekolah dan menemukan kapsul kuno yang bereaksi pada kepalanya yang tak beraura.",
                    "cliffhanger": "Layar raksasa menyala merah bertuliskan: 'PROYEK NOL AKTIF'. Kepala sekolah tiba-tiba berdiri di pintu sambil tersenyum menyeramkan.",
                    "scenes": self._scenes_part1_mystery()
                },
                {
                    "option_id": 3,
                    "angle": "Komedi Absurd & Plot Twist Kacau",
                    "episode_title": "Aura Gue Nyasar ke Kucing Oren",
                    "premise": f"Ternyata kepala Raka kosong bukan karena lemah, tapi karena seluruh aura saktinya gak sengaja pindah ke kucing oren sekolah!{fb_note}",
                    "part_summary": "Raka putus asa diejek tanpa aura sampai melihat kucing oren kantin memancarkan aura emas menyilaukan dan bisa bicara lewat telepati.",
                    "cliffhanger": "Kucing oren itu menatap Raka serius: 'Woi budak, kalau mau aura lu balik, beliin gue ikan tuna sekarang atau bumi meledak!'",
                    "scenes": self._scenes_part1_comedy()
                }
            ]

        # Untuk Part 2, Part 3, dst. secara adaptif
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
        angles = [
            ("Aksi & Pertarungan Besar", "Duel di Gerbang Langit", "Raka harus menghadapi ancaman baru yang jauh lebih kuat sambil mengendalikan kekuatan barunya."),
            ("Misteri & Pengkhianatan", "Sahabat yang Berubah Musuh", "Raka menemukan fakta mengejutkan bahwa orang terdekatnya selama ini adalah mata-mata."),
            ("Komedi Twist & Sekutu Baru", "Kekuatan Aneh yang Bikin Ngakak", "Situasi makin kacau saat sekutu baru muncul dengan kekuatan absurd yang justru menyelamatkan nyawa mereka.")
        ]

        drafts = []
        for idx, (angle, ep_title, premise) in enumerate(angles, start=1):
            fb_insert = f" Apalagi setelah kejadian {feedback}," if feedback else ""
            cliff = f"Tiba-tiba langit terbelah dan muncul bayangan raksasa yang memanggil nama Raka di akhir Part {part_num}!"
            if idx == 2:
                cliff = f"Saat Raka berbalik, sahabatnya sendiri malah menodongkan pedang cahaya ke lehernya!"
            elif idx == 3:
                cliff = f"Semua terdiam saat pintu dimensi terbuka dan keluar versi diri Raka dari masa depan!"

            raw_beats = [
                (f"Gila! Melanjutkan kejadian barusan waktu {last_cliff[:55]}... situasi langsung kacau balau!", "standing tensely looking shocked as dramatic glowing energy swirls in the school courtyard"),
                (f"Jantung gue berdetak kencang banget.{fb_insert} Gue sadar ini baru permulaan dari masalah besar!", "close up sweating nervous face with wide expressive eyes under dramatic lighting"),
                ("Semua temen sekolah yang tadinya cuma nonton langsung panik berlarian nyari tempat sembunyi.", "panicked classmates in colorful school uniforms running across the courtyard in chaos"),
                ("Gue nyoba fokusin tenaga di tangan gue, tapi yang keluar malah percikan cahaya yang bikin gue kaget sendiri.", "looking down at his hands crackling with bright golden and black sparks"),
                ("Di depan mata gue, musuh baru muncul dengan aura yang berkali-kali lipat lebih mengerikan dari sebelumnya!", "a towering armored shadow figure descending from dark storm clouds with glowing red eyes"),
                ("Gue sempet terpental jauh menghantam tembok sekolah sampai debu beterbangan ke mana-mana.", "knocked backwards against a cracked school wall surrounded by flying dust and dramatic sparks"),
                ("Pas gue hampir nyerah, tiba-tiba Vina maju berdiri di depan gue buat ngehadang serangan itu!", "Vina in her purple jacket stepping bravely in front of him creating a glowing cyan energy shield"),
                ("Kami berdua langsung gabungin kekuatan di detik terakhir sebelum serangan raksasa itu nyentuh tanah!", "fighting side by side with Vina as blinding cyan and golden shockwaves collide against darkness"),
                ("Ledakan cahaya nyebar ke seluruh langit dan sukses bikin sosok misterius itu mundur perlahan.", "massive explosion of golden and cyan light clearing the dark sky with dramatic particle effects"),
                (f"Tapi pas semuanya mulai tenang... {cliff[:65]} Lanjut Part {part_num + 1}?", "looking up in absolute shock as a glowing dimensional portal opens in the sky above him")
            ]
            scenes = [
                {
                    "scene_id": s_idx + 1,
                    "voiceover": vo,
                    "visual_prompt": vp,
                    "camera_motion": motions[s_idx % len(motions)]
                }
                for s_idx, (vo, vp) in enumerate(raw_beats)
            ]
            drafts.append({
                "option_id": idx,
                "angle": angle,
                "episode_title": f"{ep_title} (Part {part_num})",
                "premise": f"{premise}{fb_note}",
                "part_summary": f"Melanjutkan dari {last_cliff[:50]}, {premise}",
                "cliffhanger": cliff,
                "scenes": scenes
            })
        return drafts

    def _scenes_part1_action(self):
        return CURATED_SCRIPTS["aura_kosong"][:9] + [{
            "scene_id": 10,
            "voiceover": "Tapi di balik asap reruntuhan, muncul cewek berjaket ungu yang bisik: 'Akhirnya ketemu juga, Pemilik Aura Nol!' Lanjut Part 2?",
            "visual_prompt": "standing in the smoky courtyard as Vina in a purple jacket steps out of the mist with glowing cyan eyes pointing at him",
            "camera_motion": "zoom_in"
        }]

    def _scenes_part1_mystery(self):
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
        beats = [
            ("Di dunia ini semua orang punya aura warna di kepalanya. Kecuali gue, yang kepalanya beneran kosong!", "looking in a mirror shocked at empty space above his head while outside people have bright neon auras"),
            ("Gara-gara itu, gue selalu dijauhin dan sering dikunci di gudang belakang sekolah pas jam istirahat.", "sitting inside a dusty school storage room looking down sadly with shadows around him"),
            ("Tapi siang ini, pas gue nyender ke tembok gudang, lantai di bawah kaki gue tiba-tiba ambles ke bawah!", "surprised expression as the wooden floor beneath him cracks open revealing a glowing staircase"),
            ("Gue jatuh masuk ke ruangan laboratorium kuno tersembunyi tepat di bawah gedung sekolah!", "standing wide-eyed inside an ancient dark high-tech underground chamber lit by eerie blue crystals"),
            ("Di tengah ruangan ada kapsul kaca raksasa yang di dalamnya penuh simbol aneh mirip gambar di buku sejarah.", "looking up at a massive glowing glass containment capsule with mysterious futuristic runes"),
            ("Anehnya, semua murid ber-aura warna gak pernah bisa buka pintu ruangan ini. Tapi pas gue deketin, lampunya nyala!", "placing his hand on a glowing stone pedestal as bright golden circuits light up across the floor"),
            ("Suara komputer tua bergema: 'Memindai DNA... Aura Nol Terdeteksi. Akses Administrator Diterima!'", "holographic blue screens floating around his face scanning his eyes in the dark chamber"),
            ("Tiba-tiba seluruh kekuatan cahaya di ruangan itu tersedot masuk ke badan gue dalam satu kedipan mata!", "streams of golden energy flowing into his chest while his eyes shine intensely"),
            ("Layar utama langsung nyala merah terang bertuliskan: 'PROYEK NOL AKTIF, ANCAMAN DATANG DALAM 24 JAM!'", "giant red holographic warning alarm flashing inside the underground lab as he looks terrified"),
            ("Dan pas gue noleh ke pintu keluar, kepala sekolah udah berdiri di sana sambil tersenyum serem! Lanjut Part 2?", "turning around in shock seeing a shadowy principal silhouette smiling ominously in the doorway")
        ]
        return [{"scene_id": i + 1, "voiceover": vo, "visual_prompt": vp, "camera_motion": motions[i % 4]} for i, (vo, vp) in enumerate(beats)]

    def _scenes_part1_comedy(self):
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
        beats = [
            ("Di dunia ini semua orang pamer aura warna-warni di kepalanya. Sementara kepala gue kosong melompong!", "looking annoyed in a bright school hallway where students show off flashy red and blue halos"),
            ("Tiap hari ketua kelas yang ber-aura emas selalu nyombongin kekuatannya sambil ngetawain gue di kantin.", "a smug classmate with a glowing golden halo laughing at him in a colorful school cafeteria"),
            ("Saking stresnya, gue duduk di pojokan sambil bagiin sisa bakwan gue ke kucing oren gendut kantin.", "sitting on the curb sharing fried snacks with a chubby cute orange tabby cat"),
            ("Tapi pas gue perhatiin... kok kepala si kucing oren ini malah bercahaya emas super silau melebihi ketua kelas?!", "wide-eyed comically shocked as a blinding golden halo suddenly pops above the orange cat's head"),
            ("Gue kucek-kucek mata gak percaya! Cahaya emasnya beneran nyambung lewat benang tipis ke ujung kepala gue!", "leaning close to the cat seeing a glowing golden thread linking his head to the cat"),
            ("Tiba-tiba terdengar suara berat di otak gue: 'Heh bocah, makasih bakwannya. Aura lu emang gue pinjem dulu!'", "the chubby orange cat staring straight at him with cool sunglasses-like squint, telepathic ripples"),
            ("Gue langsung teriak kaget sampai satu kantin nengok ngira gue kesurupan gara-gara ngomong sama kucing!", "jumping backward spilling his drink as nearby students stare at him awkwardly"),
            ("Buat buktiin, si kucing oren cuma jentikin cakarnya... dan kursi si ketua kelas langsung melayang ke atap!", "the orange cat casually flicking a paw as a smug bully floats comically up toward the ceiling"),
            ("Satu kantin langsung melongo heboh! Ketua kelas teriak-teriak minta diturunin sambil pegangan lampu gantung.", "chaotic funny cafeteria scene with everyone looking up laughing at the floating bully"),
            ("Si kucing oren melirik gue serius: 'Kalau mau aura lu balik, beliin gue tuna tiap hari atau sekolah meledak!' Lanjut Part 2?", "the orange cat pointing a dramatic paw at him while he sweats nervously in the foreground")
        ]
        return [{"scene_id": i + 1, "voiceover": vo, "visual_prompt": vp, "camera_motion": motions[i % 4]} for i, (vo, vp) in enumerate(beats)]

    def write_script(self, idea: dict) -> list:
        """Mode Standalone: Membuat 1 naskah utuh ~60 detik (10 adegan)."""
        print(f"✍️ [{self.role}]: Menulis naskah 1 menit (10 adegan POV) gaya Sabian Clips...")
        story_id = idea.get("id", "aura_kosong")

        if idea.get("is_custom"):
            topic = idea.get("title", "kejadian misterius")
            char_sheet = idea.get("character_sheet", "an Indonesian teenage boy in a white hoodie")
            prompt = (
                f"Buat naskah video pendek animasi 1 menit (TEPAT 10 adegan) bergaya YouTube Shorts viral seperti Sabian Clips "
                f"tentang topik: '{topic}'.\n"
                f"Aturan ketat:\n"
                f"1. Bahasa Indonesia santai POV orang pertama ('gue', 'lu', 'tiba-tiba'), klimaks dramatis, dan plot twist.\n"
                f"2. Setiap adegan memiliki 'voiceover' sepanjang 12-17 kata Indonesia.\n"
                f"3. Setiap adegan memiliki 'visual_prompt' dalam BAHASA INGGRIS murni menggambarkan aksi karakter '{char_sheet}'.\n"
                f"4. Kembalikan JSON object dengan key 'scenes' berisi array 10 objek (scene_id, voiceover, visual_prompt, camera_motion)."
            )
            res = self._call_llm_json(prompt)
            if res and isinstance(res.get("scenes"), list) and len(res["scenes"]) >= 6:
                print(f"✅ Naskah AI kustom berhasil ditulis: {len(res['scenes'])} adegan!")
                return res["scenes"]
            return self._build_custom_fallback(topic)

        scenes = CURATED_SCRIPTS.get(story_id, CURATED_SCRIPTS["aura_kosong"])
        print(f"✅ Naskah selesai: {len(scenes)} adegan siap diproduksi (~60 detik).")
        return [dict(s) for s in scenes]

    def _build_custom_fallback(self, topic: str) -> list:
        motions = ["zoom_in", "pan_right", "zoom_out", "pan_left"]
        beats = [
            (f"Kejadian ini beneran di luar nalar... semua orang ngalamin hal normal, tapi gue malah kena kutukan {topic}!", "looking shocked in a mirror in a bright bedroom, dramatic expression"),
            (f"Awalnya gue kira ini cuma mimpi biasa. Tapi pas keluar kamar, efek {topic} itu beneran ngikutin gue terus!", "walking out of house onto sunny suburban street looking around nervously"),
            ("Temen-temen di sekolah awalnya bingung liat tingkah gue yang aneh banget pagi itu.", "standing in a crowded school hallway as classmates turn their heads looking puzzled"),
            ("Si paling populer di kelas malah ketawa ngakak dan ngeremehin gue di depan semua orang.", "a proud bully classmate laughing and pointing at him while others watch"),
            ("Gue cuma bisa nahan emosi, gak tau harus jelasin dari mana kalau ini beneran berbahaya.", "clenching fists with worried expression looking at the floor"),
            ("Tiba-tiba, alarm sekolah bunyi kenceng banget dan langit mendadak gelap seketika!", "looking up in alarm as flashing red lights illuminate the school corridor"),
            ("Semua orang panik berlarian karena kekacauan besar muncul tepat di tengah lapangan.", "chaotic crowd of students running in panic away from a mysterious glowing portal in the courtyard"),
            (f"Dan anehnya, cuma kekuatan dari {topic} milik gue yang bisa nahan energi itu!", "standing bravely facing the glowing energy vortex while wind blows his hoodie"),
            ("Seketika cahaya terang meledak dan nyelametin seluruh sekolah dari kehancuran total!", "epic golden explosion of light clearing away the dark clouds, dramatic heroic pose"),
            ("Sekarang semua yang tadinya ngejek cuma bisa terdiam melongo. Gimana menurut kalian kelanjutannya?", "smiling coolly in bright sunlight while stunned classmates stare in awe")
        ]
        return [
            {
                "scene_id": idx + 1,
                "voiceover": vo,
                "visual_prompt": vp,
                "camera_motion": motions[idx % len(motions)]
            }
            for idx, (vo, vp) in enumerate(beats)
        ]
