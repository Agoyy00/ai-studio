import json
import os
import re
import urllib.parse
import requests

# Naskah lengkap 10 adegan (~60 detik) gaya Sabian Clips POV orang pertama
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
    """Karyawan AI: Head Screenwriter (Format Cerita 1 Menit 10 Adegan POV Sabian Clips)"""
    def __init__(self):
        self.role = "Head Screenwriter"

    def _generate_with_llm(self, idea: dict) -> list:
        """Gunakan LLM gratis (Pollinations Text / Gemini) jika ada topik kustom."""
        topic = idea.get("title", "")
        char_sheet = idea.get("character_sheet", "an Indonesian teenage boy in a white hoodie")
        prompt = (
            f"Buat naskah video pendek animasi 1 menit (TEPAT 10 adegan) bergaya YouTube Shorts viral seperti Sabian Clips "
            f"tentang topik: '{topic}'.\n"
            f"Aturan ketat:\n"
            f"1. Bahasa Indonesia santai POV orang pertama ('gue', 'lu', 'tiba-tiba'), penuh rasa penasaran, klimaks dramatis, dan plot twist di adegan 9-10.\n"
            f"2. Setiap adegan memiliki 'voiceover' sepanjang 12-18 kata Indonesia.\n"
            f"3. Setiap adegan memiliki 'visual_prompt' dalam BAHASA INGGRIS yang menggambarkan aksi karakter '{char_sheet}' (jangan masukkan teks Indonesia di visual_prompt).\n"
            f"4. Kembalikan HANYA JSON array valid berisi 10 objek dengan key: scene_id (1-10), voiceover, visual_prompt, camera_motion (pilih salah satu: zoom_in, zoom_out, pan_left, pan_right)."
        )

        # Coba Gemini API dulu jika ada secret GEMINI_API_KEY
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
                payload = {"contents": [{"parts": [{"text": prompt}]}]}
                res = requests.post(url, json=payload, timeout=25)
                if res.status_code == 200:
                    text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return self._parse_json_scenes(text)
            except Exception as e:
                print(f"   ⚠️ Gemini API dilewati: {e}")

        # Fallback ke Pollinations Text API gratis
        try:
            encoded = urllib.parse.quote(prompt)
            res = requests.get(f"https://text.pollinations.ai/{encoded}", timeout=30)
            if res.status_code == 200 and len(res.text) > 100:
                parsed = self._parse_json_scenes(res.text)
                if parsed and len(parsed) >= 6:
                    return parsed
        except Exception as e:
            print(f"   ⚠️ LLM kustom dilewati: {e}")

        return None

    def _parse_json_scenes(self, raw_text: str) -> list:
        try:
            match = re.search(r'\[.*\]', raw_text, re.DOTALL)
            if match:
                data = json.loads(match.group(0))
                if isinstance(data, list) and len(data) > 0:
                    return data
        except Exception:
            pass
        return None

    def write_script(self, idea: dict) -> list:
        print(f"✍️ [{self.role}]: Menulis naskah 1 menit (10 adegan POV) gaya Sabian Clips...")
        story_id = idea.get("id", "aura_kosong")

        if idea.get("is_custom"):
            llm_scenes = self._generate_with_llm(idea)
            if llm_scenes:
                print(f"✅ Naskah AI kustom berhasil ditulis: {len(llm_scenes)} adegan!")
                return llm_scenes
            # Fallback template kustom 10 adegan jika LLM kena limit
            topic = idea.get("title", "kejadian misterius")
            print(f"   ℹ️ Menggunakan kerangka naskah 10 adegan adaptif untuk '{topic}'.")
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
