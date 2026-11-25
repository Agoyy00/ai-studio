import json
import os
import re
import time
import requests
from config import LLM_COOLDOWN_SECONDS


# Bank 15 naskah terkurasi lengkap (8 adegan/cerita ~50-60 detik, POV viral Shorts + prompt AI Video)
CURATED_STORY_VAULT = {
    "aura_kosong": {
        "character_sheet": "Raka, an Indonesian teenage boy with messy black hair, wearing an oversized white hoodie",
        "scenes": [
            ("Di dunia ini, setiap manusia lahir dengan aura bercahaya di atas kepalanya. Kecuali gue.", "medium close-up facing a bathroom mirror looking shocked at empty air above his head, people outside the window have glowing red and blue halos"),
            ("Temen sebangku gue dapet aura biru jenius, dan si ketua kelas punya aura emas super langka.", "wide classroom shot, boy sitting awkwardly beside classmates with glowing neon blue and golden auras over their heads"),
            ("Sementara kepala gue? Kosong melompong! Bahkan nyamuk aja males deket-deket sama gue.", "comedic close-up looking gloomy at school bench with tiny comical dust cloud above head"),
            ("Tiap hari gue diketawain pembully dan dibilang manusia gagal yang gak punya masa depan.", "school hallway two-shot, arrogant bully classmates with orange auras pointing and laughing while he looks down"),
            ("Sampai Selasa siang, waktu langit di luar kelas tiba-tiba berubah jadi hitam pekat disambar petir ungu!", "over-the-shoulder shot looking out classroom window as daytime sky turns pitch black with purple lightning"),
            ("Monster bayangan raksasa muncul di lapangan dan menyedot semua aura bercahaya milik murid!", "epic wide shot, towering smoky shadow monster with glowing red eyes draining neon light beams from fleeing students"),
            ("Si ketua kelas yang beraura emas langsung tumbang dalam satu detik. Satu sekolah teriak panik!", "low-angle dramatic shot, fallen student with dimmed golden aura on pavement while shadow monster advances"),
            ("Pas monster itu maju mau nyerang gue, anehnya dia malah berhenti mendadak dan mundur ketakutan!", "over-the-shoulder shot standing bravely facing giant shadow monster recoiling backwards in fear"),
            ("Ternyata alasan kepala gue kosong bukan karena lemah... tapi aura gue itu anti-materi penghancur monster!", "dramatic 360 orbit shot floating slightly as massive black-and-gold shockwave shatters the monster into sparks"),
            ("Sekarang satu sekolah cuma bisa melongo diam. Menurut kalian, aura apa yang paling keren di dunia?", "heroic front medium shot smiling coolly in sunlit courtyard with subtle golden halo while stunned classmates stare"),
        ],
    },
    "angka_umur": {
        "character_sheet": "Bima, an Indonesian teenage boy with short spiky black hair, dark blue bomber jacket",
        "scenes": [
            ("Semua orang punya angka keberuntungan di atas kepala. Tapi angka di kepala gue... minus sembilan sembilan sembilan!", "close-up in crowded street looking up nervously at glowing red '-999' floating over his head"),
            ("Yang angkanya di atas delapan puluh selalu menang undian dan langsung jadi idola satu sekolah.", "bright sunny park shot, happy teenagers with glowing green numbers 88 and 95 catching falling confetti"),
            ("Sedangkan gue? Baru jalan tiga langkah aja langsung keinjek genangan lumpur terus dikejar anjing tetangga!", "dynamic side-tracking shot sprinting down suburban sidewalk splashing through puddle chased by angry bulldog"),
            ("Di kelas, gak ada satu pun yang berani duduk deket gue karena takut ketularan sial.", "wide classroom shot showing empty desks surrounding him in corner while classmates stare cautiously"),
            ("Sampai pas ujian nasional, sistem gedung sekolah mendadak error dan mengunci seluruh pintu besi!", "wide school hallway shot, flashing red emergency alarm lights and heavy blast doors slamming shut"),
            ("Scanner darurat cuma mau kebuka kalau dipindai oleh pemilik angka keberuntungan paling langka.", "medium shot of panicked students pressing glowing green numbers against a red-flashing futuristic scanner"),
            ("Semua anak berangka sembilan puluh udah nyoba, tapi pintu tetap terkunci rapat. Oksigen mulai menipis!", "tense close-up of exhausted students against steel door with sparks flying from broken panel"),
            ("Dengan nekat, gue maju nempelin dahi gue ke scanner sementara semua orang teriak nyuruh mundur!", "over-the-shoulder shot stepping forward boldly toward glowing scanner while classmates shout behind"),
            ("Tiba-tiba layar berubah hijau! Ternyata minus sembilan sembilan sembilan adalah kode master administrator!", "epic low-angle shot, emerald green holographic beam scanning his face and unlocking giant steel doors into sunlight"),
            ("Sejak hari itu, angka minus gue jadi buruan paling dicari. Kalian pilih angka sembilan puluh atau minus ini?", "confident medium walk out into bright sunlight while amazed students follow respectfully behind"),
        ],
    },
    "dunia_bohong": {
        "character_sheet": "Doni, a cheerful Indonesian high school boy wearing round glasses and a red varsity jacket",
        "scenes": [
            ("Gue baru sadar punya kutukan teraneh: setiap gue bohong, kebohongan itu langsung jadi nyata detik itu juga!", "shocked reaction in sunlit bedroom as a real miniature flying blue elephant hovers beside his bed"),
            ("Pagi tadi pas telat bangun, gue ngasal bohong ke nyokap kalau sekolah libur karena diserang dinosaurus.", "warm cozy kitchen close-up talking hurriedly on smartphone in pajamas beside a plate of toast"),
            ("Pas gue buka tirai jendela... beneran ada T-Rex lagi bingung nyari parkir di depan gerbang sekolah!", "over-the-shoulder peeking through bedroom curtains toward modern school gate where giant green T-Rex stands confused"),
            ("Panik dong! Gue langsung lari ke sekolah sambil mikir cara ngeberesin kekacauan ini secepatnya.", "dynamic side-tracking shot sprinting down suburban street with bouncing backpack"),
            ("Di depan gerbang, temen-temen udah kabur terbirit-birit. Si T-Rex malah mau makan mobil kepala sekolah!", "chaotic wide courtyard shot as students flee and huge T-Rex leans down sniffing a shiny red sedan"),
            ("Otak gue muter cepet. Kalau kebohongan jadi nyata, berarti gue tinggal bohong lagi buat ngelawan dia!", "tight close-up determined face with glowing yellow lightbulb floating beside head"),
            ("Gue teriak kenceng banget: 'Eh guys liat! Dinosaurusnya sebenernya takut sama kucing oren raksasa!'", "dramatic low-angle shot pointing upward shouting loudly into the sky in school yard"),
            ("BOOM! Muncul kucing oren segede gedung tiga lantai yang ngeong keras bikin si T-Rex kabur ngacir!", "wide comedic action shot, colossal fluffy orange tabby cat towering over buildings while scared T-Rex flees"),
            ("Masalahnya... sekarang gue bingung gimana cara ngilangin kucing raksasa yang minta dielus di lapangan ini!", "two-shot comedy moment sweating nervously next to giant purring orange cat nudging him playfully"),
            ("Kira-kira kebohongan aman apa lagi nih buat nyelametin lapangan sekolah? Tulis di komentar!", "comedic shrug toward camera in foreground while giant orange cat naps peacefully behind"),
        ],
    },
    "pesan_dari_besok": {
        "character_sheet": "Aldi, a young Indonesian man in his twenties wearing a dark gray t-shirt",
        "scenes": [
            ("Jam tiga pagi HP gue bunyi, dan pengirim chat WhatsApp itu ternyata... nomor gue sendiri!", "dark moody bedroom close-up illuminated by glowing smartphone screen at 3 AM, shocked eyes"),
            ("Isinya cuma satu kalimat singkat: 'Jangan buka pintu kamar mandi jam tujuh lewat lima pagi besok.'", "extreme close-up of phone screen showing ominous Indonesian chat bubble from own contact name"),
            ("Awalnya gue kira cuma error server atau kerjaan iseng temen kosan yang lagi gabut.", "medium shot sitting on bed rubbing sleepy eyes looking skeptical in dim morning light"),
            ("Tapi pas jam tujuh lewat empat, terdengar suara ketukan pelan tiga kali dari balik pintu kamar mandi.", "tense over-the-shoulder shot staring at closed wooden bathroom door as subtle dust vibrates"),
            ("Padahal gue tinggal sendirian di kamar kos lantai tiga dan kunci kamar depan masih nyantol di dalem!", "tight close-up checking locked front door chain then turning slowly back toward bathroom"),
            ("Tepat jam tujuh lewat lima, pegangan pintu kamar mandi perlahan muter sendiri ke bawah... kreeek.", "suspenseful low-angle macro shot of metallic doorknob slowly turning on its own in dim hallway"),
            ("Jantung gue mau copot! HP gue geter lagi: 'Bagus lu gak buka. Sekarang langsung lari lewat tangga darurat!'", "panicked face lit by glowing phone alert while rushing silently toward bedroom exit door"),
            ("Pas gue noleh sekali lagi sebelum nutup pintu kamar, dari sela pintu kamar mandi keliatan sepasang mata merah nyala!", "chilling thriller wide shot showing a tall dark silhouette with glowing eyes peeking through bathroom crack"),
        ],
    },
    "harga_nama": {
        "character_sheet": "Eko, a clever Indonesian student wearing a simple plain blue shirt",
        "scenes": [
            ("Di kota ini, setiap huruf di nama asli lo wajib dibayar pajak sejuta rupiah per bulan.", "futuristic city plaza wide shot with glowing neon billboard displaying alphabet price tags"),
            ("Anak sultan di kampus gue namanya bisa dua belas kata penuh gelar, sampe absen makan waktu lima menit.", "comedic medium shot of smug rich student unrolling a ridiculously long glowing holographic ID card"),
            ("Sementara keluarga gue pas-pasan. Jadi pas lahir, nama gue di akta cuma dikasih satu huruf: 'E'.", "humorous close-up holding a tiny ID card showing a single giant letter E while sighing"),
            ("Tiap dipanggil dosen atau pesen kopi, semua orang selalu ketawa dan ngira gue gak punya identitas jelas.", "coffee shop counter shot, barista squinting confused at cup while nearby customers chuckle"),
            ("Tapi semua berubah waktu pemerintah ngumumin wajib bayar utang pajak nama dadakan akibat inflasi global.", "breaking news broadcast on giant city hologram screen, citizens gasping in shock"),
            ("Orang-orang kaya langsung panik jual mobil dan rumah cuma buat ngejaga panjang nama mereka biar gak disita!", "chaotic city bank lobby with panicking wealthy people checking skyrocketing tax bills"),
            ("Sementara pas tagihan pajak gue masuk ke HP... nominalnya cuma seribu perak karena cuma satu huruf!", "comedic close-up casually sipping iced tea while checking tiny bill notification on phone"),
            ("Sekarang satu huruf ini justru jadi simbol orang paling bebas finansial. Kalau boleh pilih, nama lo mau berapa huruf?", "confident walk down sunny street smiling coolly as people stare enviously"),
        ],
    },
    "waktu_berhenti": {
        "character_sheet": "Reno, a playful Indonesian college student wearing a yellow jacket and sneakers",
        "scenes": [
            ("Sejak kesamber petir pas hujan es, setiap kali gue bersin... seluruh dunia membeku selama sepuluh menit!", "dramatic medium shot sneezing in middle of busy street while falling raindrops freeze floating in mid-air"),
            ("Mobil berhenti di udara, burung gak gerak, bahkan kuah bakso temen gue melayang pas lagi tumpah.", "wide comedic street view with frozen cars, hovering birds, and suspended soup droplets"),
            ("Awalnya kekuatan ini surga banget! Gue bisa nyalin catatan pas ujian atau ngehindar dari guru galak.", "cheeky close-up calmly walking between frozen classmates and strict teacher mid-lecture"),
            ("Tapi semua berubah jadi mimpi buruk waktu pagi ini gue kena flu berat dan bersin lima kali berturut-turut!", "panicked wide shot inside bedroom sneezing repeatedly with glowing blue time-freeze shockwaves"),
            ("Pas gue keluar rumah, seluruh kota beneran beku total! Udara gak gerak dan matahari gak turun-turun.", "eerie silent city wide shot, everyone frozen like statues under unmoving afternoon sky"),
            ("Udah dua jam gue nunggu tapi waktu gak jalan juga. Ternyata durasi flu gue numpuk jadi puluhan jam beku!", "stressed close-up sitting on empty crosswalk surrounded by frozen traffic"),
            ("Gue panik lari nyari obat flu paling manjur di apotek sambil berdoa suaranya gak memicu bersin keenam.", "urgent tracking shot running into quiet pharmacy grabbing medicine bottle carefully"),
            ("Begitu gue minum obatnya dan napas lega... jam tangan gue akhirnya berdetak lagi! Kekuatan apa yang paling bahaya pas lagi sakit?", "dramatic relief close-up as wristwatch starts ticking and frozen city traffic roars back to life"),
        ],
    },
    "bayangan_kabur": {
        "character_sheet": "Nadia, an expressive Indonesian young woman wearing a denim jacket and white sneakers",
        "scenes": [
            ("Gue kira semua bayangan itu cuma ngikutin tuannya... sampai bayangan gue sendiri kabur ninggalin gue malam ini!", "surreal twilight alley shot looking down in shock as black shadow on asphalt stands up independently"),
            ("Pas lagi jalan pulang kerja di bawah lampu jalan, bayangan gue tiba-tiba berhenti gerak dan dadah-dadah ke gue.", "eerie streetlight shot, girl frozen in disbelief while her dark 3D shadow waves goodbye"),
            ("Detik berikutnya dia beneran loncat dari aspal, nunjuk cermin toko, lalu lari masuk ke gang sempit!", "dynamic tracking shot chasing rebellious dark shadow figure darting into neon-lit alleyway"),
            ("Anehnya, pas gue lewatin lampu neon minimarket, lantai di bawah kaki gue beneran kosong gak ada bayangan sama sekali!", "tense close-up looking down at bright concrete floor showing zero shadow beneath her shoes"),
            ("Orang-orang di jalan mulai ngelirik aneh dan muter balik karena ngira gue hantu gentayangan.", "awkward street wide shot as passersby jump back staring at her shadowless feet"),
            ("Gue nekat ngejar masuk ke ujung gang buntu dan nemuin bayangan gue lagi berdiri di depan cermin tua raksasa.", "moody alleyway shot approaching an ornate glowing antique mirror where the shadow stands waiting"),
            ("Pas gue sentuh bahunya, terdengar bisikan lembut: 'Dunia di luar cermin lagi bahaya, ikut gue masuk sekarang.'", "dramatic close-up reaching out as mirror surface ripples like glowing silver liquid"),
            ("Sekarang kaki gue udah selangkah masuk ke dunia cermin. Menurut kalian, gue lanjut masuk atau kabur?", "cliffhanger over-the-shoulder shot halfway through glowing portal mirror facing surreal floating city"),
        ],
    },
    "kucing_bos": {
        "character_sheet": "Sinta, an Indonesian office worker wearing neat smart-casual blazer and glasses",
        "scenes": [
            ("Di kantor baru gue, CEO-nya super misterius dan gak pernah mau meeting tatap muka kecuali lewat ruang kaca gelap.", "sleek modern office corridor shot looking curiously toward frosted glass executive office"),
            ("Anehnya, tiap jam makan siang, ruangan CEO selalu berbau ikan tuna bakar sama suara cakaran kardus!", "humorous close-up squinting suspiciously outside boss office holding lunchbox"),
            ("Hari ini laporan gue mendesak banget, jadi gue nekat buka pintu ruang CEO tanpa ngetuk duluan.", "tense over-the-shoulder opening heavy wooden executive door into sunlit corner office"),
            ("Pas gue masuk... jas mahal di kursi bos lagi goyang-goyang dan jatuh kebuka di atas karpet!", "comedic reveal shot as oversized tailored suit collapses on swivel chair revealing movement inside"),
            ("Dari dalem jas itu nongol bukan satu... tapi TIGA ekor kucing oren gembul yang lagi saling gendong!", "hilarious wide office reveal: three chubby orange tabby cats stacked wearing a tiny tie looking caught red-handed"),
            ("Kucing paling atas cuma meong pelan, terus mencet tombol di laptop buat transfer bonus gaji tiga kali lipat ke gue!", "cute close-up of orange cat wearing glasses casually pressing Enter key on laptop with paw"),
            ("Dia natap mata gue tajam seolah ngasih kode keras: 'Lu diem soal ini, gaji lu aman tiap bulan.'", "dramatic standoff close-up, smug squinting cat staring straight while office door stands ajar"),
            ("Sejak hari itu gue rajin bawa camilan whiskas tiap pagi. Kalau bos kalian ternyata kucing, mau lapor HRD atau ikutan?", "happy comedic close-up sneaking canned tuna into executive suite with cheerful wink"),
        ],
    },
    "alarm_bahaya": {
        "character_sheet": "Dika, an Indonesian young man wearing a dark green hoodie and silver wristwatch",
        "scenes": [
            ("Sejak beli jam tangan antik di pasar loak, jarumnya selalu berbunyi keras tiap ada bahaya maut lima menit lagi.", "cinematic close-up of vintage silver wristwatch ticking violently with red glow on rainy street"),
            ("Kemarin bunyinya nyala pas gue lewat deket tiang listrik... dan lima menit kemudian tiangnya beneran tumbang!", "dramatic wide shot looking back in shock as sparks fly from a fallen utility pole"),
            ("Pagi ini pas gue lagi antre beli sarapan di pinggir jalan, jam tangan gue tiba-tiba jerit paling kenceng sepanjang sejarah!", "tense crowded street food stall close-up covering loudly ringing wristwatch"),
            ("Anehnya, semakin gue deketin seorang nenek yang bawa belanjaan, suara alarm jamnya makin memekakkan telinga.", "over-the-shoulder noticing elderly woman slowly crossing zebra crossing while truck approaches far away"),
            ("Gue langsung sadar ada truk rem blong ngebut dari tikungan tepat menuju arah si nenek!", "action wide shot showing heavy delivery truck skidding down wet asphalt road"),
            ("Tanpa mikir dua kali, gue langsung lari sekuat tenaga ngedorong si nenek ke trotoar sepersekian detik sebelum tabrakan!", "intense slow-motion rescue dive pushing elderly woman safely onto sidewalk as truck rushes past"),
            ("Jam tangan di pergelangan gue langsung berhenti bunyi dan layarnya retak terbelah dua.", "quiet emotional close-up looking down at cracked silent vintage wristwatch after rain stops"),
            ("Ternyata jam ini cuma ngasih kesempatan satu kali buat ngubah takdir besar. Kalian berani pake jam kayak gini gak?", "reflective wide shot walking down peaceful sunny street looking thoughtfully at camera"),
        ],
    },
    "baca_pikiran_hewan": {
        "character_sheet": "Tari, an Indonesian teenage girl wearing a bright pastel cardigan and backpack",
        "scenes": [
            ("Gara-gara gak sengaja nyentuh kabel charger bocor, sekarang gue bisa denger semua isi pikiran hewan di sekitar gue!", "comic shocked reaction unplugging phone charger with cartoonish electric spark effect"),
            ("Awalnya gue pikir kucing sama anjing itu pikirannya polos kayak 'aku lapar' atau 'mau main bola'.", "sunny suburban porch shot looking down affectionately at neighborhood pets"),
            ("Pas gue lewat depan gerbang tetangga, anjing galak yang biasanya gonggong serem malah mikir: 'Kaki gue pegel nih, pura-pura galak ah.'", "funny medium close-up of tough bulldog sitting lazily thinking bored thoughts"),
            ("Yang paling parah pas gue liat kucing oren kesayangan gue duduk manis natap kulkas di dapur.", "kitchen shot focusing on chubby innocent-looking orange cat staring intently at refrigerator"),
            ("Isi kepalanya langsung terdengar jelas: 'Jam dua pagi nanti, pasukan kucing blok C siap bobol stok sosis kulkas!'", "hilarious villain-lit close-up of orange cat squinting evilly with glowing eyes"),
            ("Gue langsung melotot ngeliatin dia! Si kucing kaget kok gue tiba-tiba narik semua sosis dari rak bawah.", "awkward kitchen two-shot, girl locking fridge door while orange cat stares utterly betrayed"),
            ("Si kucing langsung mundur pelan sambil mikir: 'Gawat, babu gue udah tau rahasia sindikat oren! Kabur!'", "comedic wide shot of cat sprinting awkwardly out the back door knocking over broom"),
            ("Sekarang tiap malam kucing komplek ngeliatin kamar gue penuh curiga. Hewan peliharaan kalian kira-kira lagi mikirin apa nih?", "playful front shot winking at camera while three neighborhood cats peek suspiciously from window"),
        ],
    },
    "lantai_minus_satu": {
        "character_sheet": "Fajar, an Indonesian high school boy in white school uniform carrying backpack",
        "scenes": [
            ("Gedung sekolah gue cuma punya empat lantai. Tapi tengah malam pas lembur lomba, di lift muncul tombol merah bertuliskan '-1'!", "eerie school elevator interior shot focusing on glowing red '-1' button on metal panel"),
            ("Penasaran sekaligus merinding, gak sengaja sikut gue kepencet tombol itu waktu lagi benerin tali tas!", "shocked medium shot inside flickering elevator as red button lights up bright"),
            ("Lampu lift langsung kedip-kedip dan mesinnya turun jauh lebih lama dari biasanya... hampir satu menit penuh.", "claustrophobic dimly lit elevator close-up sweating nervously watching floor display drop"),
            ("Pas pintu besi kebuka pelan, di depan mata gue bukan parkiran... tapi koridor sekolah zaman Belanda penuh obor biru!", "mysterious wide reveal of ancient stone underground school corridor lit by eerie blue flames"),
            ("Di sepanjang dinding berjejer ratusan foto murid dari tahun 1950 yang semuanya... punya wajah mirip temen sekelas gue!", "creepy close-up examining vintage framed school portraits along misty underground wall"),
            ("Dari ujung lorong terdengar suara bel sekolah tua dan langkah kaki berat mendekat cepat ke arah lift!", "panicked over-the-shoulder staring into dark hallway mist as heavy footsteps echo closer"),
            ("Gue panik neken tombol tutup berkali-kali sambil nahan napas pas bayangan tinggi hampir nyentuh pintu lift.", "frantic close-up slamming elevator close button repeatedly while dark shadow reaches forward"),
            ("Pintu keburu nutup pas! Besoknya pas gue cek lift lagi, tombol '-1' itu udah ilang tanpa bekas!", "bright daytime school lobby shot staring bewildered at normal 4-button elevator panel"),
        ],
    },
    "koin_30_detik": {
        "character_sheet": "Bagas, an energetic Indonesian young man wearing casual hoodie",
        "scenes": [
            ("Koin seribu tua yang gue temuin di laci kakek ini punya kekuatan gila: tiap dijentik, waktu mundur 30 detik!", "dramatic close-up flipping glowing golden vintage coin in sunny living room"),
            ("Seru banget! Gue pake buat ngulang jawaban salah pas kuis, atau nyelametin gelas kopi yang hampir pecah.", "playful action shot catching falling coffee mug mid-air right after rewinding time"),
            ("Tapi hidup gue langsung kacau balau pas sore tadi gue teledor naro koinnya di atas meja ruang tamu!", "tense living room wide shot realizing shiny coin is missing from coffee table"),
            ("Pas gue noleh ke karpet... adek gue yang masih balita udah tersenyum polos sambil nelen koin itu bulat-bulat!!", "hilarious shocked close-up staring at smiling toddler sitting beside empty snack bowl"),
            ("Detik itu juga tiap kali adek gue cegukan, waktu di satu rumah mendadak loncat mundur 30 detik terus-terusan!", "chaotic comedic loop animation of toy blocks jumping back into tower every few seconds"),
            ("Nyokap gue udah masuk pintu bawa belanjaan lima kali berturut-turut dan gak sadar kenapa belanjaannya balik ke bagasi!", "funny hallway view showing confused mom repeating the exact same doorway entrance"),
            ("Gue harus buru-buru ngasih air hangat biar cegukannya berhenti sebelum kita kejebak di jam lima sore selamanya!", "frantic comical sprint to kitchen grabbing warm glass of water while clock hands spin backwards"),
            ("Untung cegukannya berhenti pas banget di detik terakhir! Kalo punya kekuatan ulang waktu 30 detik, mau lu pake buat apa?", "exhausted but relieved sofa sit smiling at camera while toddler plays peacefully"),
        ],
    },
    "pantulan_cermin": {
        "character_sheet": "Kevin, an Indonesian college student wearing black t-shirt in dim apartment",
        "scenes": [
            ("Awalnya gue kira cuma mata lelah pas liat pantulan gue di cermin telat sepersekian detik ngikutin gerakan tangan.", "moody dim bathroom shot waving hand slightly while reflection lags noticeably behind"),
            ("Malam berikutnya telatnya makin parah! Gue udah naro sikat gigi, eh di cermin gue masih pegang sikatnya.", "suspenseful medium close-up staring intensely into bathroom mirror under cold light"),
            ("Bulu kuduk gue langsung berdiri pas coba ngedip cepet, tapi pantulan di cermin malah melek lebar gak ngedip sama sekali!", "chilling macro close-up of eyes locked onto unblinking reflection in glass"),
            ("Gue langsung mutusin kabur keluar kamar mandi dan berbalik arah menuju pintu kamar.", "tense shot spinning around away from mirror toward bedroom door"),
            ("Tapi sebelum gue matiin lampu, gue ngelirik cermin sekali lagi lewat sudut mata...", "dramatic over-the-shoulder glance back toward dimly lit bathroom mirror"),
            ("Tubuh gue beku total! Di dalam cermin, pantulan gue gak ikut berbalik... dia malah melangkah maju sambil senyum miring!", "horrifying reveal shot: reflection smiling sinisterly pressing palms against inside of mirror glass"),
            ("Cerminnya langsung retak alus dengan suara kaca berderit pas tangannya mulai keluar menembus permukaan!", "intense horror-thriller action, cracked glowing mirror glass bulging outward into dark room"),
            ("Gue langsung lari keluar kosan dan gak pernah berani ngaca lagi. Sekarang coba cek cermin di kamar lu... beneran ngikutin lu gak?", "ominous cliffhanger close-up on dark street looking straight into camera"),
        ],
    },
    "skor_kejujuran": {
        "character_sheet": "Lina, an Indonesian university student wearing cream jacket and neat ponytail",
        "scenes": [
            ("Setelah operasi mata, tiba-tiba gue bisa liat angka kejujuran nol sampai seratus di atas kepala semua orang!", "sleek anime-style close-up blinking in surprise seeing glowing digital scores floating over people"),
            ("Tukang bakso langganan gue skornya sembilan puluh sembilan, dan temen-temen deket gue rata-rata delapan puluh ke atas.", "bright campus courtyard shot showing friendly peers with green glowing 88 and 99 numbers"),
            ("Gue bahagia banget ngerasa dikelilingin orang tulus... apalagi pacar gue, Dimas, skornya selalu seratus sempurna!", "warm romantic cafe scene with handsome boyfriend smiling across table, bright '100' above head"),
            ("Tapi pas hari ulang tahun gue semalam, Dimas dateng bawa kado dan bilang 'Aku bakal selalu setia sama kamu.'", "cozy birthday dinner lighting as boyfriend hands wrapped gift box smiling"),
            ("Detik itu juga angka seratus di atas kepalanya mendadak hancur... berubah warna merah terang jadi ANGKA DUA!", "shocking close-up as glowing '100' shatters digitally into blazing red '2' over his smiling face"),
            ("Tangannya gemetar pas gue diem natap angka merah itu, terus HP-nya kebetulan nyala nunjukin chat dari nomor gak dikenal!", "tense dramatic shot noticing glowing phone notification on table while he sweats nervously"),
            ("Ternyata selama ini dia pura-pura baik cuma buat manfaatin koneksi keluarga gue di proyek kantor.", "emotional dramatic close-up turning away calmly in rain-streaked glass cafe window"),
            ("Gue cuma senyum tipis dan ninggalin kado itu di meja. Kalau kalian bisa liat skor kejujuran orang lain, siap nerima kenyataannya?", "empowering walk away down evening street with calm confident expression"),
        ],
    },
    "paket_jam_usia": {
        "character_sheet": "Rama, an Indonesian young adult wearing dark jacket sitting in small apartment",
        "scenes": [
            ("Siang tadi ada kurir misterius nganter kotak hitam tanpa alamat pengirim ke depan pintu kamar gue.", "mysterious apartment doorway shot looking down at sleek black box with faint red emblem"),
            ("Pas gue buka, di dalamnya ada timbangan digital tua dan selembar kertas bertuliskan aturan mengerikan:", "moody desk close-up opening black box revealing antique digital timer device and crisp note"),
            ("'Setiap satu tahun sisa usia kamu bisa dijual seharga satu miliar rupiah tunai. Tekan tombol untuk transaksi.'", "tense macro shot of glowing digital screen displaying '1 YEAR = Rp 1.000.000.000'"),
            ("Gue ketawa ngakak ngira ini prank gila, terus iseng neken tombolnya sekali sambil mikir gak bakal kejadian.", "skeptical medium shot chuckling and pressing glowing red button casually"),
            ("Tiga detik kemudian HP gue bunyi SMS banking masuk saldo satu miliar rupiah, dan rambut di pelipis gue langsung berubah putih sehelai!", "shocked reaction staring at real bank alert on phone while touching sudden strand of silver hair"),
            ("Awalnya satu tahun gak kerasa... utang lunas, keluarga bahagia. Tapi godaan buat neken tombol kedua rasanya gila banget!", "dramatic moody close-up sitting alone staring anxiously at glowing black box at midnight"),
            ("Apalagi pas layar kotak itu nunjukin angka yang bikin napas gue berhenti: 'SISA WAKTU KAMU TINGGAL 3 TAHUN'.", "terrifying close-up of red screen flashing '3 YEARS REMAINING' in dark room"),
            ("Sekarang kotak itu ada di depan mata lu. Kalau beneran dapet penawaran ini, lu berani jual berapa tahun umur lu?", "intense moral-dilemma close-up pushing black box toward viewer camera"),
        ],
    },
}


class ScriptwriterAgent:
    """Karyawan AI: Head Screenwriter (Batch 5 Naskah Menarik + Prompt AI Video)"""

    def __init__(self):
        self.role = "Head Screenwriter"

    def _extract_json(self, raw_text: str):
        try:
            cleaned = re.sub(r"^```json\s*|\s*```$", "", raw_text.strip(), flags=re.MULTILINE)
            return json.loads(cleaned)
        except Exception:
            match = re.search(r"(\{.*\}|\[.*\])", raw_text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except Exception:
                    pass
        return None

    def _call_llm_json(self, prompt: str) -> dict:
        """Memanggil LLM gratis (Gemini atau Pollinations POST JSON) untuk menulis naskah baru."""
        gemini_key = os.getenv("GEMINI_API_KEY")
        if gemini_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}"
                payload = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json"},
                }
                res = requests.post(url, json=payload, timeout=45)
                if res.status_code == 200:
                    text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                    parsed = self._extract_json(text)
                    if parsed:
                        return parsed
            except Exception as e:
                print(f"   ⚠️ Gemini API dilewati: {e}", flush=True)

        for attempt in range(1, 3):
            try:
                payload = {
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a viral YouTube Shorts storytelling screenwriter. Always reply strictly with valid JSON only.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                    "model": "openai",
                    "jsonMode": True,
                }
                res = requests.post("https://text.pollinations.ai/", json=payload, timeout=60)
                if res.status_code == 200 and len(res.text) > 50:
                    parsed = self._extract_json(res.text)
                    if parsed:
                        return parsed
                elif res.status_code in (402, 429):
                    wait_sec = LLM_COOLDOWN_SECONDS
                    match = re.search(r"Retry after (\d+)s", res.text)
                    if match:
                        wait_sec = int(match.group(1)) + 3
                    print(f"   ⏳ Cooldown LLM {wait_sec}s (percobaan {attempt}/2)...", flush=True)
                    time.sleep(wait_sec)
            except Exception as e:
                print(f"   ⚠️ Pollinations LLM error: {e}", flush=True)
                time.sleep(3)
        return None

    def _format_scenes(self, raw_scenes: list, char_sheet: str, style_desc: str) -> list:
        formatted = []
        for idx, item in enumerate(raw_scenes, start=1):
            if isinstance(item, tuple):
                vo, vp = item
                sid = idx
            else:
                sid = int(item.get("scene_id", idx))
                vo = str(item.get("voiceover", "")).strip()
                vp = str(item.get("visual_prompt", "")).strip()

            full_prompt = f"{char_sheet}, {vp}, {style_desc}, vertical 9:16 portrait video, smooth cinematic motion"
            formatted.append({
                "scene_id": sid,
                "voiceover": vo,
                "visual_prompt": full_prompt,
            })
        return formatted

    def write_one_script(self, idea: dict, sent_titles: list = None, allow_ai: bool = True) -> dict:
        """Membuat 1 naskah penuh (8-10 adegan menarik + prompt AI video siap pakai)."""
        idea_id = idea["id"]
        title = idea["title"]
        niche = idea["niche"]
        premise = idea["premise"]
        voice_preset = idea.get("default_voice", "male_energetic")
        style_desc = idea.get("visual_style", "3D Pixar-style animated short film, dramatic lighting")
        avoid_ctx = ", ".join((sent_titles or [])[-15:])

        if allow_ai:
            prompt = (
                f"Buat 1 NASKAH VIDEO PENDEK (~55-65 detik) yang super menarik, seru, dan bikin nagih "
                f"untuk YouTube Shorts/TikTok bergaya Sabian Clips.\n"
                f"Tema/Konsep Awal: {title} ({niche}) — {premise}\n"
                + (f"Hindari meniru judul/cerita lama ini: {avoid_ctx}\n" if avoid_ctx else "")
                + (f"Sudut pandang custom: {idea.get('custom_topic')}\n" if idea.get("is_custom") else "")
                + "Aturan wajib:\n"
                "1. Bahasa Indonesia santai POV orang pertama ('gue', 'lu', 'tiba-tiba'), hook gila di adegan 1, klimaks seru, ditutup pertanyaan komentar/cliffhanger.\n"
                "2. Buat tepat 8 sampai 10 adegan; setiap 'voiceover' sepanjang 12-17 kata Indonesia alami.\n"
                "3. Sertakan 'character_sheet' singkat berbahasa Inggris (ciri khas karakter agar konsisten di AI video lain).\n"
                "4. Setiap adegan wajib punya 'visual_prompt' BAHASA INGGRIS yang detail (shot kamera, ekspresi, aksi, pencahayaan, background) siap pakai di Kling/Veo/Runway.\n"
                "Kembalikan HANYA JSON object:\n"
                "{\"title\": \"...\", \"premise\": \"...\", \"character_sheet\": \"...\", "
                "\"scenes\": [{\"scene_id\": 1, \"voiceover\": \"...\", \"visual_prompt\": \"...\"}]}"
            )

            ai_res = self._call_llm_json(prompt)
            if ai_res and isinstance(ai_res.get("scenes"), list) and len(ai_res["scenes"]) >= 6:
                final_title = str(ai_res.get("title") or title).strip()
                final_premise = str(ai_res.get("premise") or premise).strip()
                char_sheet = str(ai_res.get("character_sheet") or "an expressive young Indonesian protagonist").strip()
                scenes = self._format_scenes(ai_res["scenes"][:10], char_sheet, style_desc)
                print(f"   ✅ Naskah AI berhasil dibuat: '{final_title}' ({len(scenes)} adegan)", flush=True)
                return {
                    "idea_id": idea_id,
                    "title": final_title,
                    "niche": niche,
                    "premise": final_premise,
                    "voice_preset": voice_preset,
                    "character_sheet": char_sheet,
                    "scenes": scenes,
                    "source": "AI",
                }

        # Fallback terkurasi penuh (tidak pernah gagal!)
        vault_entry = CURATED_STORY_VAULT.get(idea_id)
        if vault_entry:
            char_sheet = vault_entry["character_sheet"]
            scenes = self._format_scenes(vault_entry["scenes"], char_sheet, style_desc)
            print(f"   ℹ️ Memakai naskah terkurasi: '{title}' ({len(scenes)} adegan)", flush=True)
            return {
                "idea_id": idea_id,
                "title": title,
                "niche": niche,
                "premise": premise,
                "voice_preset": voice_preset,
                "character_sheet": char_sheet,
                "scenes": scenes,
                "source": "Vault",
            }

        # Fallback custom topic bila LLM gagal
        topic_clean = idea.get("custom_topic") or title
        char_sheet = "Raka, an Indonesian teenager wearing a modern casual hoodie"
        custom_beats = [
            (f"Kejadian ini beneran di luar nalar... semua orang biasa aja, tapi gue kena fenomena {topic_clean}!", "medium close-up looking utterly shocked at reflection while strange glowing glow surrounds him"),
            (f"Awalnya gue kira ini cuma mimpi siang bolong. Tapi pas keluar rumah, efek {topic_clean} terus ngikutin!", "walking nervously out onto sunny Indonesian street looking around suspiciously"),
            ("Temen-temen di kampus awalnya bingung dan mulai bisik-bisik ngeliat keanehan gue hari itu.", "campus hallway two-shot as classmates turn their heads whispering curiously"),
            ("Si paling sok keren malah ketawa meremehkan gue di depan semua orang gara-gara hal itu.", "arrogant student laughing and pointing at protagonist while others watch"),
            ("Gue cuma bisa nahan emosi, gak sadar bahaya gede sebenarnya baru aja mulai datang.", "determined close-up clenching fist under dramatic moody shadow"),
            ("Tiba-tiba langit mendadak gelap dan suara dentuman keras bikin semua orang panik lari!", "dramatic wide shot looking up as dark storm clouds swirl and crowd scatters"),
            (f"Anehnya, di tengah kekacauan itu cuma efek {topic_clean} milik gue yang sanggup nahan ancamannya!", "heroic low-angle shot stepping forward bravely as glowing energy shields him"),
            ("Sekarang semua yang tadi ngejek cuma bisa terdiam melongo. Menurut lu, ini berkah atau kutukan?", "cool confident closing shot under warm sunlight as stunned crowd watches"),
        ]
        scenes = self._format_scenes(custom_beats, char_sheet, style_desc)
        return {
            "idea_id": idea_id,
            "title": title,
            "niche": niche,
            "premise": premise,
            "voice_preset": voice_preset,
            "character_sheet": char_sheet,
            "scenes": scenes,
            "source": "Fallback",
        }
