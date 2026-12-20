import re
from agents.history_manager import extract_character_names_from_bible, extract_content_keywords
from agents.scriptwriter.director import _CAMERA_SHOT_CYCLE
from agents.scriptwriter.retention import _truncate_at_word

def _build_series_part1_setup_beats(
    title: str,
    char_bible: str,
    niche: str,
    series_state: dict,
    next_part_word: str = "dua",
) -> tuple:
    """Bangun 12 adegan SETUP Part 1 khusus serial dinamis: kenalkan dunia, tokoh & premis judul SEBELUM bahaya."""
    entries = extract_character_names_from_bible(char_bible)
    lead_name = entries[0][0] if entries else "Nara"
    ally_name = entries[1][0] if len(entries) >= 2 else "Damar"
    premise_hook = str(series_state.get("premise_hook") or "").strip()
    kws = extract_content_keywords(f"{title} {premise_hook}", max_keywords=5)
    kw_line = ", ".join(kws[:3]) if kws else title.lower()
    t_short = title.split(":", 1)[0].strip()

    obj = f"Menyelidiki kejanggalan nyata {t_short} agar {lead_name} memahami aturan tersembunyi tempat tersebut sebelum terlambat."
    mys = f"Mengapa anomali {t_short} ({kw_line}) muncul tepat ketika {lead_name} bertugas sendirian?"
    anom = f"Pada catatan pengawasan lokasi {t_short}, nama {lead_name} justru sudah tercatat masuk tiga tahun sebelum hari pertamanya bekerja."

    beats = [
        (f"Hari pertama gue bertugas malam ini terasa biasa saja... sampai gue berhadapan langsung dengan misteri {t_short}!", "halting startled in three-quarter stance gazing upward with crisp curious focus", _CAMERA_SHOT_CYCLE[0]),
        (f"Namaku {lead_name}, dan malam ini jadwal rutin membawa langkah gue memeriksa bagian yang berkaitan erat dengan {kw_line}.", "leaning slightly forward adjusting lanyard card beside dim concrete doorway", _CAMERA_SHOT_CYCLE[1]),
        (f"Menurut {ally_name}, senior yang berjaga sebelumnya, {premise_hook or ('jangan pernah mencoba membuka jalur ' + t_short + ' setelah tengah malam.')}", "glancing sideways listening carefully to urgent warning beside dim desk", _CAMERA_SHOT_CYCLE[2]),
        (f"Awalnya gue mengira itu cuma lelucon anak lama buat menakut-nakuti pegawai baru biar nggak melanggar aturan.", "smirking skeptically half-turned sliding pocket notebook neatly into jacket", _CAMERA_SHOT_CYCLE[3]),
        (f"Namun pukul dua belas tepat, indikator utama menyala aneh memicu suara mekanis tepat dari arah {t_short}!", "freezing mid-step widening startled eyes toward glowing pulsing panel ahead", _CAMERA_SHOT_CYCLE[4]),
        (f"Demi memastikan bukan sekadar korsleting listrik, gue mendekat pelan untuk memeriksa sumber sinyal ganjil tersebut.", "creeping forward holding steady flashlight beam across quiet shadowed hall", _CAMERA_SHOT_CYCLE[5]),
        (f"Seketika pintu akses di belakang gue mengunci rapat otomatis—meninggalkan udara dingin menusuk sampai ke tulang!", "whipping sharply backward gripping cold unyielding handle in rising tension", _CAMERA_SHOT_CYCLE[6]),
        (f"Di dalam ruang sunyi itu tergeletak buku catatan harian dengan aturan tertulis tentang bahaya {kw_line}!", "lifting dusty weathered logbook carefully under harsh side pocket lantern beam", _CAMERA_SHOT_CYCLE[7]),
        (f"Saat {ally_name} mencoba menghubungi lewat interkom, suaranya mendadak terputus disusul langkah kaki berat mendekat dari balik kaca.", "spinning briskly toward shadowed glass partition gripping intercom tightly", _CAMERA_SHOT_CYCLE[8]),
        (f"Supaya nggak tertangkap tangan sebelum mencari jalan keluar, gue memadamkan senter lalu bersembunyi di balik meja utama!", "ducking swiftly sideways behind metal desk shielding face in tight shadow", _CAMERA_SHOT_CYCLE[9]),
        (f"Ketika sorot cahaya penelusuran lewat, layar pengawas di dinding menyala menampilkan arsip pengawasan tahun lalu!", "peeking cautiously upward squinting intensely at glowing blue security ledger", _CAMERA_SHOT_CYCLE[10]),
        (f"Gila... di daftar penghuni {t_short} tertulis jelas nama lengkap gue sejak tiga tahun silam—padahal ini hari pertamaku?! Lanjut Part {next_part_word}?", "widening terrified pupils illuminated purely by crisp crimson record glow before blackout", _CAMERA_SHOT_CYCLE[11]),
    ]
    return obj, mys, anom, beats


def _build_mini_arc_fallback_beats(
    title: str,
    part_num: int,
    char_bible: str,
    series_state: dict,
    last_cliff: str = "",
) -> tuple:
    """Bangun 11 adegan terkurasi khusus Mini-Arc 3 Part (§10D) dengan rotasi arketipe anti-pengulangan."""
    entries = extract_character_names_from_bible(char_bible)
    lead_name = entries[0][0] if entries else "Nara"
    ally_name = entries[1][0] if len(entries) >= 2 else "Damar"
    premise_hook = str(series_state.get("premise_hook") or "").strip()
    kws = extract_content_keywords(f"{title} {premise_hook}", max_keywords=4)
    kw_line = ", ".join(kws[:3]) if kws else title.lower()
    t_short = title.split(":", 1)[0].strip()

    style_idx = sum(ord(c) for c in t_short) % 3
    p1_openers = (
        f"Begitu pintu {t_short} bergeser terbuka, catatan aneh langsung menyala memanggil namaku!",
        f"Tepat tengah malam di lokasi {t_short}, jarum kompas berputar liar menunjuk meja kosong!",
        f"Tidak ada yang percaya waktu {t_short} bisa berbalik sampai kertas bukti muncul di tanganku!",
    )
    p2_openers = (
        f"Setelah kejadian kemarin, syarat bertahan di {t_short} mendadak berubah jauh lebih berbahaya!",
        f"Petunjuk malam lalu baru membuka tabir awal—sekarang seluruh akses {t_short} berbalik mengepung kami!",
        f"Usai kejutan kemarin, {t_short} ternyata menuntut bayaran ingatan dari orang yang paling kupercaya!",
    )
    p3_openers = (
        f"Setelah jebakan kemarin hampir menelan segalanya, malam ini pertarungan akhir di {t_short} dimulai!",
        f"Berbekal satu kunci tersisa dari malam kemarin, aku dan {ally_name} berhadapan langsung dengan pusat {t_short}!",
        f"Rahasia kemarin kini terbuka terang benderang, menyisakan satu keputusan nekat untuk menghentikan {t_short}!",
    )

    if part_num == 1:
        ep_title = "Awal Aturan Mustahil & Harga Pertama"
        obj = f"Menguji aturan nyata di balik {t_short} agar {lead_name} bisa menyelamatkan orang terdekat tanpa terjebak."
        mys = f"Kenapa {t_short} ({kw_line}) sudah mencatat nama {lead_name} jauh sebelum ia datang ke sini?"
        anom = f"Tiga menit setelah uji coba pertama di {t_short}, jam dinding di ruangan mundur persis satu jam."
        beats = [
            (p1_openers[style_idx], "halting startled in three-quarter stance gazing intently at glowing impossible panel", _CAMERA_SHOT_CYCLE[0]),
            (f"Namaku {lead_name}, dan aturan tempat ini terkait erat dengan {kw_line}.", "leaning slightly forward adjusting lanyard card beside dim doorway", _CAMERA_SHOT_CYCLE[1]),
            (f"Menurut {ally_name}, siapapun dilarang melanggar batas {t_short} agar nggak celaka malam ini.", "glancing sideways listening carefully to urgent warning beside dim desk", _CAMERA_SHOT_CYCLE[2]),
            (f"Malam ini gue nekat menguji sekali demi memastikan {premise_hook[:42] or kw_line} itu nyata.", "reaching cautiously forward pressing glowing switch under cool blue lamp", _CAMERA_SHOT_CYCLE[3]),
            (f"Berhasil! Tapi suasananya mendadak tegang karena suara mekanis mengunci pintu di belakang!", "widening amazed eyes glancing sharply backward toward quiet shadowed hall", _CAMERA_SHOT_CYCLE[4]),
            (f"Saat pintu layanan dibuka paksa, ternyata buku tarif mencatat harga bahaya amat kejam.", "lifting weathered rulebook carefully inspecting fine printed crimson clause", _CAMERA_SHOT_CYCLE[5]),
            (f"Setiap keberhasilan di {t_short} memotong satu kenangan penting secara permanen!", "recoiling half-step clutching notebook tightly against tense chest", _CAMERA_SHOT_CYCLE[6]),
            (f"Parahnya, {ally_name} mendadak hilang ingatan tepat saat lampu ruangan berkedip aneh.", "turning sharply stunned toward puzzled ally standing beneath flickering light", _CAMERA_SHOT_CYCLE[7]),
            (f"Supaya {ally_name} pulih, tujuanku sekarang membalikkan transaksi {t_short} sebelum batas waktunya.", "clenching jaw weighing glowing switch against fading keycard reflection", _CAMERA_SHOT_CYCLE[8]),
            (f"Namun pas cek log utama {t_short}, muncul transaksi lama bertanggal tiga tahun lalu!", "peeking anxiously downward illuminating dark glass screen in tight close-up", _CAMERA_SHOT_CYCLE[9]),
            (f"Siapa yang menekan tombol pertama pakai namaku tiga tahun silam? Part dua besok jam sepuluh!", "widening terrified pupils illuminated purely by crisp crimson record glow", _CAMERA_SHOT_CYCLE[10]),
        ]
    elif part_num == 2:
        ep_title = "Taruhan Meningkat & Pembalikan Fakta"
        obj = f"Memburu sumber catatan tiga tahun lalu di {t_short} sebelum harga berikutnya menghapus ingatan keluarga."
        mys = f"Mengapa {ally_name} ternyata sudah menandatangani pengecualian aturan {t_short} sejak awal?"
        anom = f"Pintu cadangan {t_short} hanya bisa dibuka oleh dua sidik jari: milik {lead_name} dan orang yang menghilang tahun lalu."
        beats = [
            (p2_openers[style_idx], "jerking alertly sideways reading urgent flashing warning on handheld screen", _CAMERA_SHOT_CYCLE[0]),
            (f"Belum sempat hapus jejak, pengelola datang mengancam dan mengunci seluruh jalur keluar!", "pressing back tensely against cold steel partition watching corridor lights dim", _CAMERA_SHOT_CYCLE[1]),
            (f"Celakanya aturan {kw_line} ternyata punya pengecualian rahasia di luar buku panduan.", "scanning torn laminated protocol sheet intensely under narrow pocket torch", _CAMERA_SHOT_CYCLE[2]),
            (f"Karena curiga, gue memutar rekaman cadangan dan melihat {ally_name} masuk sebelum terkunci.", "narrowing stunned gaze closely at grainy security playback frame", _CAMERA_SHOT_CYCLE[3]),
            (f"Kenapa dia bohong soal hari pertamanya di {t_short}? Supaya melindungiku atau menjebakku?", "confronting empty doorway gripping security tablet in tense knuckles", _CAMERA_SHOT_CYCLE[4]),
            (f"Demi membongkar fakta {kw_line}, gue memindai kunci kendali hingga brankas terbuka!", "sliding metallic latch open carefully revealing twin sealed dossier folders", _CAMERA_SHOT_CYCLE[5]),
            (f"Isinya bikin kaget: transaksi tiga tahun lalu dibuat untuk menyelamatkan nyawaku sendiri!", "lowering shoulders abruptly in pale shocked disbelief holding aged receipt", _CAMERA_SHOT_CYCLE[6]),
            (f"Pengorbanan {ally_name} ternyata agar tagihan bahaya {t_short} nggak jatuh ke tanganku.", "tracing inked signature gently while warm realization flashes across face", _CAMERA_SHOT_CYCLE[7]),
            (f"Namun sistem mendeteksi pelanggaran dan menghitung mundur penghapusan total yang mengerikan!", "whipping chin abruptly toward shrill crimson countdown timer overhead", _CAMERA_SHOT_CYCLE[8]),
            (f"Dengan sisa dua menit, cara satu-satunya adalah membongkar kunci inti sebelum lenyap.", "bracing boots steadily gripping glowing brass token before control panel", _CAMERA_SHOT_CYCLE[9]),
            (f"Jika suara interkom itu bukan {ally_name}, siapa bos asli di balik {t_short}? Part tiga besok jam sepuluh!", "widening shocked eyes reflecting intense cyan monitor beam before blackout", _CAMERA_SHOT_CYCLE[10]),
        ]
    else:
        ep_title = "Konfrontasi Terakhir & Harga Sebenarnya"
        obj = f"Menutup sistem {t_short} secara permanen sekaligus mengembalikan semua ingatan yang sempat disita."
        mys = f"Siapa suara di balik interkom {t_short} dan sanggupkah {lead_name} membayar kunci terakhirnya?"
        anom = ""
        beats = [
            (p3_openers[style_idx], "striding fiercely through swirling mist facing towering illuminated control gate", _CAMERA_SHOT_CYCLE[0]),
            (f"Ternyata sosok di balik layar adalah mantan penjaga {kw_line} yang terjebak bahaya sistem!", "squinting intently at silhouetted figure standing behind shimmering glass monitor", _CAMERA_SHOT_CYCLE[1]),
            (f"Ia menawari jalan bebas asal {ally_name} jadi tumbal pengganti nyawaku malam ini.", "clenching angry fists tightly rejecting sleek golden release key offered ahead", _CAMERA_SHOT_CYCLE[2]),
            (f"Karena ingat catatan Part satu, sistem berhenti jika dua saksi menekan tuas bersamaan!", "spinning swiftly sideways grabbing secondary emergency handle beside steel console", _CAMERA_SHOT_CYCLE[3]),
            (f"Melawan alarm darurat, {ally_name} nekat menerobos masuk menuju panel seberang.", "nodding fiercely across glowing table locking eyes with arriving loyal ally", _CAMERA_SHOT_CYCLE[4]),
            (f"Demi menyelamatkan semuanya, mampukah kami membayar harga sebenarnya menutup {t_short} selamanya?", "exchanging tense steady breath poised hands hovering over twin switches", _CAMERA_SHOT_CYCLE[5]),
            (f"Supaya kunci hancur total, kami menarik kedua tuas hingga aliran {kw_line} meledak terang!", "yanking both heavy levers downward squinting hard against crisp golden flare", _CAMERA_SHOT_CYCLE[6]),
            (f"Kaca penanda retak dan seluruh catatan transaksi tiga tahun lalu akhirnya lenyap bersih!", "shielding eyes calmly watching glowing crimson ledger numbers dissolve like ash", _CAMERA_SHOT_CYCLE[7]),
            (f"Saat fajar menyapa, {ally_name} selamat dan kembali mengingat namaku penuh haru.", "exhaling warm emotional relief hugging loyal friend gently under golden dawn light", _CAMERA_SHOT_CYCLE[8]),
            (f"Semua teka-teki {t_short} kini tuntas terjawab agar tak ada lagi korban berikutnya.", "walking calmly out glass lobby tossing extinguished key tag smoothly into bin", _CAMERA_SHOT_CYCLE[9]),
            (f"Kalau lu ditawari kekuatan seperti ini dengan risiko lupa orang terdekat, berani coba atau langsung buang? Besok jam sepuluh, pintu terbuka!", "turning smoothly toward sunlit horizon with knowing resolute half-smile", _CAMERA_SHOT_CYCLE[10]),
        ]
    return ep_title, obj, mys, anom, beats




def select_fallback_archetype(title: str, niche: str, premise: str) -> tuple:
    """Pilih arketipe cerita & latar sinematik paling cocok agar naskah cadangan tidak memakai pola klise yang sama."""
    blob = f"{title} {niche} {premise}".lower()
    rules = (
        ("comedy_chaos", "comedy_chaos", ("komedi", "lucu", "absurd", "kocak", "bohong", "kopi", "kucing", "hewan", "kantor")),
        ("confined_survival", "rain_action", ("survival", "hutan", "badai", "gunung", "pesawat", "udara", "bendungan", "pintu air", "pemancar", "rel", "mobil")),
        ("social_irony", "cafe_drama", ("saldo", "uang", "pajak", "lelang", "koper", "harga", "rekening", "jujur", "moral", "satire")),
        ("night_shift_mystery", "street_warung", ("warung", "kaki lima", "angkringan", "warteg", "bakso", "gerobak")),
        ("night_shift_mystery", "midnight_bakery", ("stadion", "perpustakaan", "pustakawan", "kebun binatang", "penjahit", "bengkel", "bioskop", "loket")),
        ("temporal_identity", "twilight_mirror", ("lupa", "besok", "terbit", "pipa", "peta", "kebun", "halte")),
        ("object_anomaly", "dark_box", ("kulkas", "kipas", "resep", "kaset", "kamera", "benang", "topeng", "buku", "kursi")),
    )
    for arch, env_k, kws in rules:
        if any(k in blob for k in kws):
            return arch, env_k
    rotation = (
        ("night_shift_mystery", "midnight_bakery"),
        ("object_anomaly", "dark_box"),
        ("social_irony", "cafe_drama"),
        ("confined_survival", "rain_action"),
        ("temporal_identity", "twilight_mirror"),
        ("comedy_chaos", "comedy_chaos"),
    )
    return rotation[sum(ord(ch) for ch in title) % len(rotation)]


def build_diverse_fallback_beats(
    archetype: str,
    topic_core: str,
    lead_name: str,
    is_narrator: bool,
    premise: str,
) -> tuple:
    """Racik 12 adegan orisinal sesuai arketipe (zero 'gedung arsip/catatan kakek/pusaran ungu')."""
    who = "gue" if not is_narrator else lead_name
    pron = "gue" if not is_narrator else "ia"
    my = " gue" if not is_narrator else "nya"
    premise_short = re.sub(r"\s+", " ", str(premise or topic_core)).strip().rstrip(".!?")
    if premise_short.lower().startswith("cerita short movie"):
        premise_short = f"keanehan nyata seputar {topic_core} mendadak terjadi tepat di depan mata"
    if len(premise_short) > 95:
        premise_short = premise_short[:92].rsplit(" ", 1)[0]

    if archetype == "comedy_chaos":
        obj = f"Mengendalikan dampak konyol dari {topic_core} sebelum acara penting hari ini berantakan total."
        mys = f"Mengapa kejadian {topic_core} justru meledak makin absurd setiap kali {lead_name} mencoba memperbaikinya?"
        beats = [
            (f"Niat awal {who} cuma ingin hari ini berjalan tenang... malah kejadian {topic_core} bikin suasana meledak kacau!", "halting stiffly widening eyes at absurd chaotic mess right beside desk", _CAMERA_SHOT_CYCLE[0]),
            (f"Semua berawal dari situasi sederhana: {premise_short}, yang ternyata memicu reaksi berantai luar biasa kocak.", "tilting brow sheepishly checking spilled supplies while backing carefully sideways", _CAMERA_SHOT_CYCLE[1]),
            (f"Karena takut dimarahi atasan atau tetangga, misi {who} sekarang cuma satu: membereskan kekacauan sebelum jam makan siang!", "glancing urgently toward ticking wall clock clutching messy emergency notes tightly", _CAMERA_SHOT_CYCLE[2]),
            (f"Celakanya setiap kali {pron} berusaha menutupi jejak, efek {topic_core} malah bertambah dua kali lipat lebih heboh!", "flinching comically sideways dodging flying lightweight papers inside sunlit room", _CAMERA_SHOT_CYCLE[3]),
            (f"Beberapa orang di sekitar sampai melotot heran karena situasi makin nggak masuk akal dan sulit dijelaskan pakai logika!", "shrugging awkwardly in tight corner offering tense forced grin toward corridor", _CAMERA_SHOT_CYCLE[4]),
            (f"Sadar cara panik nggak bakal mempan, {who} berhenti sejenak lalu membaca pola aneh di balik sumber kejadian tadi.", "squinting thoughtfully with fingertips tapping chin studying odd clues nearby", _CAMERA_SHOT_CYCLE[5]),
            (f"Ternyata akar masalah bukan pada rusaknya barang di tangan{my}, melainkan aturan konyol terbalik yang baru disadari sekarang!", "blinking brightly in sudden amused epiphany straightening posture cleanly", _CAMERA_SHOT_CYCLE[6]),
            (f"Dengan modal nekat dan trik receh seadanya, {who} langsung membalik arah efek tersebut tepat di depan mata semua orang!", "stepping boldly forward flicking wrist swiftly in exaggerated theatrical motion", _CAMERA_SHOT_CYCLE[7]),
            (f"Detik itu juga seluruh kekacauan mendadak berhenti rapi seperti sulap... bikin ruangan sunyi senyap seketika!", "freezing playfully with raised eyebrow watching wild commotion settle cleanly", _CAMERA_SHOT_CYCLE[8]),
            (f"Orang-orang yang tadi panik malah bertepuk tangan kagum karena mengira seluruh drama barusan cuma pertunjukan terencana!", "glancing sideways smoothly adjusting crumpled collar pretending total cool confidence", _CAMERA_SHOT_CYCLE[9]),
            (f"Akhirnya situasi selamat sempurna meski jantung{my} masih berdebar kencang menertawakan kejadian paling gila minggu ini.", "exhaling big relieved laugh wiping warm forehead calmly near bright window", _CAMERA_SHOT_CYCLE[10]),
            (f"Terbukti cara paling absurd sering menyelamatkan hari dari bencana kocak {topic_core}. Kalau kalian kena begini, pilih kabur atau hadapi?", "grinning mischievously straight into crisp morning key light with raised chin", _CAMERA_SHOT_CYCLE[11]),
        ]
    elif archetype == "confined_survival":
        obj = f"Menjaga keselamatan dan mengungkap fakta di balik {topic_core} sebelum kondisi lokasi terpencil memburuk."
        mys = f"Mengapa sinyal anomali {topic_core} muncul tepat di wilayah terisolasi saat jalur keluar terputus?"
        beats = [
            (f"Di tengah sunyinya jalur terpencil tanpa sinyal telepon, {who} justru dihadapkan langsung oleh misteri {topic_core}!", "bracing shoulder solidly against wet cold rail peering urgently into dense night mist", _CAMERA_SHOT_CYCLE[0]),
            (f"Kondisinya jauh lebih genting daripada dugaan: {premise_short}, sementara cuaca buruk terus menutup jarak pandang sekitar.", "tilting alert chin against howling wind sweeping focused flashlight beam sideways", _CAMERA_SHOT_CYCLE[1]),
            (f"Supaya nggak ikut celaka bersama tempat ini, tujuan {who} jelas: memastikan sumber kejanggalan lalu memberi peringatan secepatnya!", "gripping rugged utility strap tightly scanning shadowed perimeter markers cleanly", _CAMERA_SHOT_CYCLE[2]),
            (f"Namun baru melangkah puluhan meter, suara benturan keras membuat jalur kembali tertutup oleh kabut tebal serta puing berat!", "flinching sharply backward shielding squinting eyes from flying cold spray", _CAMERA_SHOT_CYCLE[3]),
            (f"Lebih parahnya lagi, lampu penanda darurat berkedip merah menandakan batas aman tinggal kurang dari sepuluh menit!", "checking pulsing emergency gauge closely beside shivering gloved palm", _CAMERA_SHOT_CYCLE[4]),
            (f"Di antara getaran struktur sekitar, {who} menemukan tanda penomoran tua yang sengaja ditinggalkan saksi terdahulu.", "kneeling cautiously sweeping beam over weathered stamped metal tag near floor", _CAMERA_SHOT_CYCLE[5]),
            (f"Dari jejak arah goresan itulah {pron} langsung paham: kejadian ini bukan gangguan alam biasa, melainkan jebakan penyelundupan lama!", "narrowing eyes in fierce sudden realization clenching weathered flashlight tightly", _CAMERA_SHOT_CYCLE[6]),
            (f"Tepat saat {pron} hendak menarik tuas pengaman manual, bayangan pelaku berusaha memutus kabel penghubung dari sisi luar!", "lunging sideways grasping loose steel cable with determined strained jaw", _CAMERA_SHOT_CYCLE[7]),
            (f"Mengandalkan kecepatan dan pengetahuan medan, {who} segera membalik aliran katup darurat memicu suar sinyal merah ke langit!", "yanking heavy iron lever hard downward illuminating storm haze with bright flare", _CAMERA_SHOT_CYCLE[8]),
            (f"Cahaya suar itu langsung menembus kabut tebal memandu tim patroli wilayah datang menyergap jalur keluar utama!", "shielding tired eyes slightly watching red-blue patrol lights sweep distant ridge", _CAMERA_SHOT_CYCLE[9]),
            (f"Semua saksi serta bukti berharga berhasil diamankan utuh sehingga rahasia gelap lokasi terpencil itu akhirnya terbongkar terang!", "standing tall wrapping cold shoulders inside dry jacket breathing crisp dawn air", _CAMERA_SHOT_CYCLE[10]),
            (f"Ternyata keberanian menghadapi {topic_core} menyelamatkan banyak nyawa malam itu. Masih sanggup tetap tenang jika sendirian di sana?", "gazing steadily toward clearing sky above misty horizon with resolute expression", _CAMERA_SHOT_CYCLE[11]),
        ]
    elif archetype == "social_irony":
        obj = f"Menguji batas aturan unik {topic_core} tanpa mengorbankan integritas dan orang-orang terdekat."
        mys = f"Apa harga moral tersembunyi di balik keuntungan mudah yang ditawarkan sistem {topic_core}?"
        beats = [
            (f"Awalnya {who} mengira aturan {topic_core} cuma keberuntungan langka yang diam-diam mengubah nasib dalam semalam!", "raising eyebrows intrigued staring at sleek glowing receipt sitting across wooden table", _CAMERA_SHOT_CYCLE[0]),
            (f"Masalahnya dimulai saat kenyataan aneh muncul di depan mata: {premise_short}, bikin siapa pun pasti tergoda memakainya.", "leaning chin lazily on knuckles observing bustling street plaza through glass cafe", _CAMERA_SHOT_CYCLE[1]),
            (f"Demi membuktikan apakah ada celah aman tanpa risiko, {who} mencoba pengujian kecil pertamanya dengan hati-hati.", "tapping fingertips thoughtfully across tabletop calculating quiet silent strategy", _CAMERA_SHOT_CYCLE[2]),
            (f"Hasilnya langsung bekerja sempurna! Seluruh kebutuhan mendesak mendadak beres tanpa perlu memohon bantuan siapa pun.", "smiling briefly with subtle confident smirk tucking receipt cleanly into pocket", _CAMERA_SHOT_CYCLE[3]),
            (f"Namun keesokan sorenya, {who} justru melihat dampak aneh menimpa orang asing tepat di depan pintu keluar!", "halting suddenly mid-stride widening shocked eyes at pale trembling bystander nearby", _CAMERA_SHOT_CYCLE[4]),
            (f"Setiap keuntungan instan yang diambil tadi ternyata memindahkan beban kesialan diam-diam ke kehidupan warga lain yang jujur!", "clenching fist tightly beside wooden rail staring coldly down at fading golden coin", _CAMERA_SHOT_CYCLE[5]),
            (f"Lebih mengejutkannya lagi, daftar nama di catatan sistem menunjukkan giliran berikutnya mengarah ke keluarga terdekat sendiri!", "recoiling stunned half-step reading unmistakable familiar street address carefully", _CAMERA_SHOT_CYCLE[6]),
            (f"Kini pilihannya berat: terus menikmati hidup nyaman berlimpah harta atau membatalkan semuanya demi menyelamatkan orang tercinta?", "lowering gaze intensely weighing glowing token against dark shadow across floor", _CAMERA_SHOT_CYCLE[7]),
            (f"Tanpa menunda satu detik pun, {who} memilih jalan paling sulit dengan membalik transaksi terakhir untuk memutus kontrak sistem!", "extending determined palm briskly forward dropping golden badge smoothly inside return slot", _CAMERA_SHOT_CYCLE[8]),
            (f"Begitu tanda batal menyala putih bersih, seluruh keuntungan instan menghilang... namun wajah orang terdekat kembali tersenyum aman!", "exhaling heavy honest sigh watching warm bustling evening crowd walk calmly past", _CAMERA_SHOT_CYCLE[9]),
            (f"Akhirnya rahasia {topic_core} terpecahkan tuntas: tidak ada jalan pintas kehidupan tanpa bayaran hati nurani.", "walking calmly down glowing amber sidewalk clutching modest warm coffee cup", _CAMERA_SHOT_CYCLE[10]),
            (f"Kalau tawaran menggiurkan seperti {topic_core} muncul di meja kalian hari ini, berani menolaknya atau tetap tergoda mencoba?", "turning head softly toward warm sunset light with steady knowing expression", _CAMERA_SHOT_CYCLE[11]),
        ]
    elif archetype == "night_shift_mystery":
        obj = f"Menyelesaikan tugas shift malam dengan selamat sekaligus menyingkap kisah tersembunyi di balik {topic_core}."
        mys = f"Siapa sosok atau pihak yang sengaja meninggalkan petunjuk {topic_core} tepat di tempat kerja larut malam?"
        beats = [
            (f"Menjalani shift malam sendirian memang sepi, tapi baru pukul satu dini hari {who} langsung disambut kejanggalan {topic_core}!", "freezing beside warm counter lamp tilting alert ear toward quiet deserted lobby", _CAMERA_SHOT_CYCLE[0]),
            (f"Semua bermula dari rutinitas biasa malam ini: {premise_short}, padahal jam operasional bangunan seharusnya sudah tutup.", "glancing puzzled toward glowing wall clock beside neatly arranged workplace tools", _CAMERA_SHOT_CYCLE[1]),
            (f"Supaya pekerjaannya tetap aman dan tidak disalahkan pengelola besok pagi, {who} memutuskan memeriksa langsung titik sumber suara.", "picking up sturdy silver flashlight striding steadily past quiet darkened aisle", _CAMERA_SHOT_CYCLE[2]),
            (f"Di meja layanan paling ujung, terdapat jejak kecil rapi yang mustahil dibuat orang luar tanpa mengetahui kode pekerja.", "leaning closely squinting down at crisp handwritten slip beneath dim tungsten lamp", _CAMERA_SHOT_CYCLE[3]),
            (f"Saat menyentuh benda peninggalan di dekatnya, lampu ruangan berkedip pelan bersamaan munculnya suara ketukan berirama tiga kali!", "jerking startled eyes abruptly upward scanning flickering ceiling fixtures alertly", _CAMERA_SHOT_CYCLE[4]),
            (f"Berbekal petunjuk jam dan nomor loker di catatan tadi, {who} melacak bagian ruang kerja yang jarang dibuka selama puluhan tahun.", "crouching gracefully inspecting tarnished brass latch hidden neatly below wooden counter", _CAMERA_SHOT_CYCLE[5]),
            (f"Ketika kompartemen rahasia itu bergeser terbuka, ternyata tersimpan kenang-kenangan asli milik petugas teladan yang hilang dulu!", "widening amazed eyes lifting faded framed staff badge beside preserved notebook", _CAMERA_SHOT_CYCLE[6]),
            (f"Di halaman terakhir tertulis pesan jujur mengungkap kesalahpahaman besar yang dulu memaksanya pergi diam-diam menjaga tempat ini.", "tracing quiet weathered ink gently beneath warm amber reflection shaking head softly", _CAMERA_SHOT_CYCLE[7]),
            (f"Esok paginya, {who} menyerahkan bukti otentik tersebut kepada pengelola utama serta keluarga ahli waris yang sudah lama mencari.", "standing calmly beside sunny front desk presenting sealed keepsake folder respectfully", _CAMERA_SHOT_CYCLE[8]),
            (f"Nama petugas lama itu akhirnya dipulihkan penuh kehormatan, sedangkan keanehan larut malam di ruangan tersebut langsung berhenti tenang!", "glancing gratefully toward peaceful sunlit hallway hanging freshly polished brass plaque", _CAMERA_SHOT_CYCLE[9]),
            (f"Berkat keberanian mengikuti rasa peduli di tengah shift malam, misteri {topic_core} berakhir damai tanpa korban sama sekali.", "wiping neat counter wooden surface calmly beneath clear early morning sunbeams", _CAMERA_SHOT_CYCLE[10]),
            (f"Ternyata hal paling menyeramkan sering kali cuma kisah yang minta didengar. Masih berani ambil lembur malam di tempat kalian?", "smiling warmly over shoulder checking quiet bright doorway before heading home", _CAMERA_SHOT_CYCLE[11]),
        ]
    elif archetype == "temporal_identity":
        obj = f"Memutus keanehan berulang dari {topic_core} sebelum batas fajar menghapus seluruh jejak kebenarannya."
        mys = f"Mengapa hanya {lead_name} yang mengingat kejanggalan {topic_core} saat sekeliling tampak berjalan normal?"
        beats = [
            (f"Malam ini segalanya terasa aneh karena {who} sadar kejadian {topic_core} bukan sekadar kebetulan yang berlalu begitu saja!", "halting sharply beneath flickering orange streetlamp glancing down at trembling hands", _CAMERA_SHOT_CYCLE[0]),
            (f"Semuanya berawal saat hal mustahil mulai mengusik keseharian: {premise_short}, padahal orang lain sama sekali tidak menyadarinya.", "turning slowly round crowded crosswalk spotting identical indifferent faces passing quietly", _CAMERA_SHOT_CYCLE[1]),
            (f"Supaya hidup nggak terus terjebak di lingkaran tanda tanya ini, misi {who} malam ini mencari satu bukti nyata sebelum subuh!", "gripping worn canvas strap striding briskly down misty cobblestone side alley", _CAMERA_SHOT_CYCLE[2]),
            (f"Mengikuti arah petunjuk kecil yang tertinggal di sekitar lokasi awal, langkah{my} berhenti di depan sudut bangunan tua.", "narrowing focused gaze upward scanning faded painted street number above locked gate", _CAMERA_SHOT_CYCLE[3]),
            (f"Tiba-tiba suara sinyal dari masa lalu terdengar jelas menyebut nama{my} seolah meminta satu janji lama segera ditepati!", "whipping head sideways pressing fingers urgently near temple listening intently", _CAMERA_SHOT_CYCLE[4]),
            (f"Dari pantulan basah permukaan jalan, {who} terkejut melihat jejak waktu menunjuk sebuah tanggal penting milik keluarga sendiri!", "crouching smoothly beside shimmering puddle tracing faint silver reflection clearly", _CAMERA_SHOT_CYCLE[5]),
            (f"Sekarang segalanya masuk akal: keanehan itu muncul karena ada pesan terakhir orang tersayang yang belum pernah tersampaikan.", "clenching trembling lips quietly clutching warm small keepsake charm tightly inside palm", _CAMERA_SHOT_CYCLE[6]),
            (f"Berpacu melawan menit terakhir menjelang matahari terbit, {who} berlari mengantarkan jawaban itu tepat ke alamat tujuan!", "leaning sharply forward hurrying rapidly along emptying pre-dawn city avenue", _CAMERA_SHOT_CYCLE[7]),
            (f"Begitu pintu diketuk dan bukti diserahkan langsung ke pemiliknya, beban berat yang mengunci tempat itu langsung sirna seketika!", "exhaling breathless relieved smile watching surprised recipient read folded note", _CAMERA_SHOT_CYCLE[8]),
            (f"Saat langit timur berubah keemasan, seluruh kejanggalan lenyap dan dunia sekitar kembali mengingat hangatnya cerita tersebut.", "looking gracefully toward glowing golden dawn clouds rising peacefully above rooftops", _CAMERA_SHOT_CYCLE[9]),
            (f"Akhirnya teka-teki {topic_core} terjawab tuntas lewat ketulusan menyelesaikan urusan yang sempat tertunda lama.", "tucking neat keepsake pen calmly inside pocket stepping briskly into sunlit street", _CAMERA_SHOT_CYCLE[10]),
            (f"Andai semesta memberi satu pertanda aneh untuk menuntaskan janji lama, siapa orang pertama yang bakal kalian temui?", "smiling softly into crisp morning breeze along bright tranquil walkway", _CAMERA_SHOT_CYCLE[11]),
        ]
    else:  # object_anomaly (default fresh archetype)
        obj = f"Menyingkap rahasia di balik benda pemicu {topic_core} sebelum kekuatannya memicu akibat tak terkendali."
        mys = f"Siapa pembuat benda misterius {topic_core} dan pesan apa yang tersembunyi di balik cara kerjanya?"
        beats = [
            (f"Gara-gara keanehan pemicu {topic_core}, suasana sunyi di rumah mendadak berubah jadi teka-teki menegangkan!", "leaning cautiously sideways squinting at strange glowing object sitting over wooden table", _CAMERA_SHOT_CYCLE[0]),
            (f"Keanehan itu muncul sejak {who} memakainya: {premise_short}, jauh berbeda dari barang normal.", "tilting brow curiously turning weathered object gently under warm study lamp", _CAMERA_SHOT_CYCLE[1]),
            (f"Karena khawatir benda ini berbahaya, tujuan {who} malam ini menguji aturan tersembunyinya sampai tuntas!", "adjusting chair briskly opening blank notebook beside mysterious glowing item", _CAMERA_SHOT_CYCLE[2]),
            (f"Pada percobaan kedua, benda itu bereaksi mengejutkan—menampilkan petunjuk alamat spesifik di ujung kampung sebelah!", "recoiling half-step shocked spotting clear handwritten coordinate mark appearing freshly", _CAMERA_SHOT_CYCLE[3]),
            (f"Namun baru saja {who} bersiap berangkat mengecek alamat itu, suara peringatan pelan menuntut pilihan jujur.", "freezing alert gripping table corner listening carefully to soft rhythmic hum", _CAMERA_SHOT_CYCLE[4]),
            (f"Tanpa gentar menghadapi risiko itu, {who} menyusuri gang sunyi hingga menemukan bengkel tua pembuatnya.", "striding determinedly down quiet misty lane holding cloth-wrapped item tightly", _CAMERA_SHOT_CYCLE[5]),
            (f"Di balik etalase berdebu, pemilik lama akhirnya menjelaskan fungsi asli benda itu demi menolong orang putus asa!", "listening attentively beneath warm lantern glow nodding thoughtfully at silver craftsman", _CAMERA_SHOT_CYCLE[6]),
            (f"Ternyata keajaiban kecil tadi bukan kutukan jahat, melainkan alat bantu bagi siapa pun yang mau berbagi kebaikan.", "lowering shoulders in gentle surprised relief turning gleaming item respectfully in palms", _CAMERA_SHOT_CYCLE[7]),
            (f"Memahami cara kerja sebenarnya, {who} memakai peluang terakhir itu untuk membantu masalah berat tetangga sebelah!", "pressing subtle wooden switch calmly watching warm golden ripple drift smoothly outward", _CAMERA_SHOT_CYCLE[8]),
            (f"Ajaibnya esok pagi masalah tetangga selesai sempurna sementara benda unik itu kembali tenang seperti biasa.", "smiling amazed over wooden fence watching cheerful relieved neighbor wave gratefully", _CAMERA_SHOT_CYCLE[9]),
            (f"Kini terbukti rahasia di balik {topic_core} menyimpan nilai kebaikan yang tak ternilai oleh uang mana pun.", "setting quiet keepsake safely atop sunlit shelf inside warm cozy living room", _CAMERA_SHOT_CYCLE[10]),
            (f"Kalau kalian menemukan benda seperti ini di rumah, bakal dipakai buat kepentingan sendiri atau menolong orang lain?", "glancing warmly into bright daylight with subtle confident half-smile", _CAMERA_SHOT_CYCLE[11]),
        ]
    return obj, mys, beats
