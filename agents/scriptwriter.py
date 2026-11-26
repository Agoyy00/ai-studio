from config import STANDALONE_FORMAT_NARRATOR, STANDALONE_FORMAT_POV
from agents.llm_client import LLMClient


# Bank 23 naskah terkurasi lengkap (15 POV "Gue" + 8 Narator Orang Ketiga, ~75-90 detik / 1.2-1.5 menit)
CURATED_STORY_VAULT = {
    "aura_kosong": {
        "character_sheet": "Raka, an Indonesian teenage boy with messy black hair, oversized white hoodie",
        "hook_3s": "Semua manusia lahir dengan aura bercahaya di atas kepalanya. Kecuali gue yang beneran kosong melompong!",
        "visual_concept": "Sekolah modern penuh halo neon warna-warni (biru, emas, oranye) yang kontras dengan kepala kosong Raka, memuncak pada badai gelap dan ledakan cahaya emas-hitam.",
        "scenes": [
            ("Di dunia ini, setiap manusia lahir dengan aura bercahaya di atas kepalanya. Kecuali kepala gue yang beneran kosong melompong!", "medium close-up facing bathroom mirror looking shocked at empty air above his head while passersby outside window glow"),
            ("Temen sebangku gue dapet aura biru yang artinya jenius, sementara si ketua kelas pamer aura emas super langka!", "wide classroom shot showing boy beside arrogant classmates with glowing neon blue and bright golden halos overhead"),
            ("Pas gue ngaca di toilet sekolah, gak ada warna, gak ada cahaya, bahkan nyamuk aja ogah deket kepala gue.", "comedic close-up glaring into cracked mirror with tiny dust cloud floating above empty head"),
            ("Tiap hari gue diketawain pembully satu angkatan dan dicap manusia gagal yang gak bakal punya masa depan apa-apa.", "school hallway two-shot, smug bullies with orange flame auras pointing and laughing while boy looks down sadly"),
            ("Bahkan pas pembagian kelompok praktek, gak ada satu pun anak yang mau satu tim sama si nol aura ini.", "wide school bench shot sitting alone in corner surrounded by empty chairs and whispering peers"),
            ("Tapi segalanya berubah pas hari Selasa siang, waktu langit di luar jendela mendadak berubah jadi hitam pekat disambar petir ungu!", "over-the-shoulder classroom shot looking through window as sunny sky abruptly turns pitch black with purple lightning"),
            ("Tiba-tiba seekor monster bayangan raksasa menjebol gerbang sekolah dan mulai menyedot seluruh aura bercahaya milik para murid!", "epic wide courtyard shot, towering smoky shadow monster with blazing red eyes draining neon light beams from fleeing students"),
            ("Si ketua kelas yang paling sombong dengan aura emas langsung tumbang kehabisan tenaga dalam satu kedipan mata!", "low-angle dramatic shot showing fallen arrogant student with extinguished golden halo while panicked crowd scatters"),
            ("Pas monster itu melesat mau nerjang gue, anehnya dia malah berhenti mendadak di depan wajah gue dan mundur ketakutan!", "over-the-shoulder intense standoff, protagonist standing calmly as giant shadow monster recoils backwards trembling"),
            ("Ternyata selama ini kepala gue bukan kosong karena lemah... tapi aura gue itu anti-materi hitam-emas penghancur monster!", "dramatic 360 orbit shot floating slightly as blinding black-and-gold shockwave erupts and shatters shadow monster into sparks"),
            ("Sekarang satu sekolah cuma bisa melongo diam ngeliat cahaya emas di belakang gue. Menurut kalian, aura apa yang paling keren?", "heroic front medium shot smiling coolly in sunlit courtyard with radiant golden halo while stunned classmates stare"),
        ],
    },
    "angka_umur": {
        "character_sheet": "Bima, an Indonesian teenage boy with spiky black hair, dark blue bomber jacket",
        "hook_3s": "Setiap orang punya angka keberuntungan di kepala. Tapi angka di kepala gue... minus sembilan sembilan sembilan!",
        "visual_concept": "Angka digital holografik melayang di atas kepala (merah '-999' milik Bima vs hijau '88-95' milik orang lain), berpuncak di koridor darurat berlampu alarm merah yang berubah hijau zamrud.",
        "scenes": [
            ("Di dunia ini, setiap orang terlahir dengan angka keberuntungan di atas kepala. Tapi angka gue... minus sembilan sembilan sembilan!", "close-up in crowded Indonesian street looking up nervously at blazing red glowing '-999' above his head"),
            ("Orang yang angkanya di atas delapan puluh selalu menang undian gratis, dapet beasiswa, dan langsung disayang semua orang.", "bright sunlit plaza shot showing smiling peers with glowing emerald '88' and '95' catching falling confetti"),
            ("Sedangkan hidup gue? Baru jalan tiga langkah keluar rumah aja langsung kepleset genangan air terus dikejar anjing tetangga!", "dynamic side-tracking shot sprinting down sidewalk splashing through mud puddle while angry bulldog chases behind"),
            ("Pas nyampe di kelas, semua temen langsung geser meja jauh-jauh karena takut ketularan nasib sial dari angka merah gue.", "wide classroom shot sitting isolated in back corner while classmates peek cautiously from opposite side"),
            ("Gue cuma bisa nahan kesel sendirian tiap kali nilai kuis gue nyaris nol gara-gara pensil patah tiga kali berturut-turut.", "close-up sighing heavily at wooden desk holding snapped pencil in frustration under gloomy window light"),
            ("Sampai pas hari ujian nasional, sistem komputer kota mendadak error parah dan langsung mengunci seluruh gedung sekolah!", "wide school corridor shot as red emergency alarm strobes flash and heavy metallic blast doors slam shut"),
            ("Layar pengumuman darurat cuma ngasih satu jalan keluar: pintu aman bakal kebuka kalau di-scan angka keberuntungan paling langka.", "medium shot of panicked crowd pressing against high-tech metallic wall scanner flashing bright red error"),
            ("Semua murid paling hoki berangka sembilan puluh udah gantian nyoba, tapi pintu tetap terkunci rapat sementara udara makin menipis!", "tense close-up of coughing exhausted students leaning against locked steel door with electrical sparks flying"),
            ("Dengan nekat, gue maju nempelin dahi gue langsung ke sensor scanner walau semua anak teriak panik nyuruh gue mundur!", "over-the-shoulder dramatic push forward toward glowing wall scanner while classmates yell behind in alarm"),
            ("Tiba-tiba seluruh lorong disinari cahaya hijau terang! Ternyata minus sembilan sembilan sembilan adalah kode master administrator tertinggi!", "epic low-angle shot, emerald holographic scanning beam unlocking massive steel blast doors into warm bright sunlight"),
            ("Sejak hari itu, angka minus gue jadi kode paling diburu di kota. Kalian lebih pilih angka sembilan puluh atau minus ini?", "confident walk into bright courtyard as amazed students follow respectfully behind"),
        ],
    },
    "dunia_bohong": {
        "character_sheet": "Doni, a cheerful Indonesian high school boy wearing round glasses and a red varsity jacket",
        "hook_3s": "Gue baru sadar punya kutukan paling absurd sedunia: setiap gue bohong, kebohongan itu langsung jadi nyata detik itu juga!",
        "visual_concept": "Animasi komedi 3D penuh ekspresi lebay; dunia sekolah normal yang kacau oleh gajah terbang, T-Rex hijau di gerbang, hingga kucing oren kolosal setinggi 3 lantai.",
        "scenes": [
            ("Gue baru sadar kena kutukan teraneh sedunia: setiap kali gue bohong, kebohongan itu langsung kejadian beneran detik itu juga!", "shocked medium shot in bright messy bedroom as a real miniature flying blue elephant hovers beside his bed"),
            ("Awalnya gue kira cuma halusinasi kurang tidur, sampe gue ngomong ngasal soal duit jatuh dari atap dan beneran hujan receh!", "comedic close-up staring bewildered as shiny silver coins rain gently onto wooden bedroom floor"),
            ("Masalahnya pagi tadi pas telat bangun, gue panik bohong ke nyokap kalau sekolah libur gara-gara diserang dinosaurus!", "warm cozy kitchen close-up hurriedly talking on smartphone in pajamas while grabbing burnt toast"),
            ("Begitu gue buka tirai jendela kamar buat ngecek jalan... beneran ada T-Rex hijau raksasa lagi bingung nyari parkir depan gerbang!", "over-the-shoulder peeking through bedroom curtains toward modern school gate where huge T-Rex looks around confused"),
            ("Jantung gue langsung copot! Gue lari terbirit-birit ke sekolah sambil mikir gimana caranya benerin kegilaan ini sebelum guru pingsan.", "dynamic side-tracking sprint down sunny suburban street with bouncing backpack and terrified expression"),
            ("Di depan gerbang, temen-temen udah kabur berhamburan, dan si T-Rex malah siap-siap mau ngunyah mobil sedan kesayangan kepala sekolah!", "chaotic wide courtyard shot as students flee and giant T-Rex leans jaws wide over shiny red sedan"),
            ("Otak gue langsung muter ngebut kayak prosesor! Kalau kebohongan gue jadi kenyataan, berarti gue tinggal bohong balik buat ngalahin dia!", "tight comedic close-up with eyes narrowing heroically and glowing yellow lightbulb popping above head"),
            ("Gue langsung naik ke bangku taman dan teriak sekenceng-kencengnya: 'Eh guys liat! T-Rex itu sebenernya takut sama kucing oren raksasa!'", "dramatic low-angle shot pointing dramatically toward sunny sky shouting loudly in middle of courtyard"),
            ("BOOM! Langsung muncul kucing oren gendut segede gedung tiga lantai yang mengeong menggelegar bikin si T-Rex kabur ngibrit!", "wide comedic action spectacle, colossal fluffy orange tabby cat towering over school roof as T-Rex runs away crying"),
            ("Masalahnya... sekarang giliran gue pusing setengah mati gimana cara ngilangin kucing segede gaban yang minta dielus di tengah lapangan!", "two-shot comedy moment sweating nervously next to giant purring orange cat nudging basketball hoop"),
            ("Bantu mikir dong, kira-kira kebohongan aman apa lagi yang harus gue ucapin sekarang? Tulis ide paling gokil lu di komentar!", "comedic shrug toward camera in foreground while colossal orange cat naps happily across entire school field"),
        ],
    },
    "pesan_dari_besok": {
        "character_sheet": "Aldi, an Indonesian man in his early twenties wearing a dark gray t-shirt in dimly lit room",
        "hook_3s": "Jam tiga pagi HP gue geter sendiri, dan pengirim pesan WhatsApp itu ternyata... kontak nomor gue sendiri!",
        "visual_concept": "Thriller misteri kamar kos bernuansa biru gelap & cahaya layar HP yang menyinari wajah tegang, ditutup siluet gelap di balik celah pintu kamar mandi.",
        "scenes": [
            ("Jam tiga pagi HP gue tiba-tiba geter nyala di samping bantal, dan pas gue cek... pengirim chat itu nomor gue sendiri!", "dark moody bedroom close-up illuminated strictly by cold blue glow of smartphone at 3:00 AM"),
            ("Gue sampe kucek mata tiga kali, tapi beneran di atas layar tertulis nama kontak gue lengkap dengan foto profil gue lagi senyum!", "extreme macro close-up of phone screen displaying eerie message bubble from own profile"),
            ("Isinya cuma satu kalimat singkat yang bikin bulu kuduk berdiri: 'Apapun yang terjadi, jangan buka pintu kamar mandi jam tujuh lewat lima.'", "tense reaction shot sitting upright on bed staring silently toward closed wooden bathroom door across room"),
            ("Awalnya gue coba mikir logis, paling ini bug sistem operator atau ulah iseng anak kosan yang berhasil kloning kartu SIM.", "medium shot rubbing sleepy eyes skeptically under dim early morning window light"),
            ("Tapi pas jam dinding tepat nunjukin pukul tujuh lewat empat menit, terdengar suara ketukan pelan tiga kali dari dalem kamar mandi...", "suspenseful over-the-shoulder framing focused on bathroom door vibrating faintly in silence"),
            ("Darah gue langsung berasa beku! Padahal gue tinggal sendirian di kamar lantai tiga dan rantai pintu depan masih kekunci dari dalem!", "tight close-up checking locked front door chain then turning slowly in rising panic"),
            ("Gue nahan napas pas jarum detik jam dinding nyentuh angka tujuh lewat lima... dan gagang pintu kamar mandi pelan-pelan muter sendiri ke bawah!", "low-angle thriller macro shot of silver doorknob turning downward mysteriously in dim hallway"),
            ("HP gue mendadak bunyi notifikasi pesan kedua dari nomor gue sendiri: 'Bagus lu gak buka! Sekarang lari lewat tangga darurat, CEPAT!'", "panicked wide-eyed close-up illuminated by urgent red-tinted phone alert while grabbing keys"),
            ("Kaki gue gemetar hebat pas gue pelan-pelan mundur ngebuka pintu keluar kamar kos sambil terus ngawasin celah kamar mandi di belakang.", "tense backward walk tracking shot moving silently toward main bedroom exit without turning away"),
            ("Tapi tepat sebelum gue nutup pintu depan, celah kamar mandi kebuka lebar dan keliatan sepasang mata merah natap lurus ke gue!", "chilling thriller climax wide shot revealing tall shadow silhouette peeking out of cracked bathroom door"),
            ("Gue langsung lari turun ke jalanan sampe siang. Menurut kalian, pesan dari nomor gue sendiri itu datang dari masa depan atau dunia lain?", "panting close-up outside sunny busy street looking anxiously into camera lens"),
        ],
    },
    "harga_nama": {
        "character_sheet": "Eko, a sharp Indonesian university student wearing a clean light blue button-down shirt",
        "hook_3s": "Di kota ini setiap huruf di nama KTP wajib bayar pajak sejuta per bulan. Makanya nama gue cuma satu huruf: E!",
        "visual_concept": "Kota semi-futuristik penuh billboard pajak huruf, kontras lucu antara ID card sepanjang selendang milik mahasiswa kaya melawan kartu mini berhuruf 'E'.",
        "scenes": [
            ("Di kota gue sekarang, pemerintah bikin aturan gila: setiap huruf di nama asli wajib bayar pajak sejuta rupiah tiap bulan!", "futuristic Indonesian city plaza wide shot dominated by glowing neon billboard listing alphabet letter prices"),
            ("Orang tua yang gak sanggup bayar pajak huruf harus rela motong nama anaknya waktu bikin akta di catatan sipil.", "tense city hall scene showing worried parents crossing out letters on holographic registration form"),
            ("Anak-anak sultan di kampus gue pada pamer nama dua belas kata penuh gelar, sampe dosen manggil absen butuh waktu lima menit penuh!", "comedic medium shot of smug wealthy classmate unrolling ridiculously long golden ID scroll"),
            ("Sementara keluarga gue hidup pas-pasan di pinggir kota. Jadi pas lahir, nama resmi gue di KTP cuma satu huruf doang: 'E'!", "humorous close-up holding tiny blue ID card proudly displaying single giant letter 'E'"),
            ("Tiap kali gue pesen es kopi atau kenalan sama cewek baru, satu kafe pasti ketawa ngakak ngira nama gue singkatan error!", "sunny coffee shop counter shot, barista squinting confused at cup while customers chuckle"),
            ("Bahkan pas pengumuman ranking kampus, nama 'E' di papan nilai selalu dianggap salah ketik sama panitia akademik.", "classroom bulletin board scene showing protagonist calmly ignoring snickering peers"),
            ("Tapi karma berbalik drastis waktu bulan ini pemerintah mendadak naikin tarif pajak nama sepuluh kali lipat buat nutup utang kota!", "breaking news hologram broadcast in plaza, stunned wealthy citizens gasping in terror at price surge"),
            ("Satu kota mendadak panik luar biasa! Anak-anak sultan langsung jual mobil mewah dan antre panjang di kantor pajak cuma buat hapus nama tengah.", "chaotic bank lobby with panicked wealthy students carrying stacks of cash and trimming ID cards"),
            ("Sementara pas notifikasi tagihan bulanan masuk ke HP gue... total pajaknya cuma seribu perak karena nama gue beneran cuma satu huruf!", "comedic relaxed close-up casually sipping iced tea smiling at tiny invoice alert on smartphone"),
            ("Sekarang satu huruf 'E' ini malah jadi simbol kebebasan finansial yang bikin iri satu kampus! Kalau disuruh milih, nama lu mau berapa huruf?", "confident sunny campus walk smiling coolly at camera while amazed students look on"),
        ],
    },
    "waktu_berhenti": {
        "character_sheet": "Reno, a playful Indonesian college boy wearing a bright yellow windbreaker jacket",
        "hook_3s": "Sejak kesamber petir, tiap kali gue bersin seluruh waktu di dunia langsung membeku sepuluh menit penuh!",
        "visual_concept": "Efek time-freeze dramatis dengan tetesan air hujan & kuah bakso mengapung diam di udara, palet berubah biru es saat beku dan keemasan saat normal.",
        "scenes": [
            ("Sejak kesamber petir pas hujan es bulan lalu, setiap kali gue bersin... seluruh waktu di bumi langsung membeku sepuluh menit!", "dramatic medium street shot mid-sneeze while falling raindrops freeze hovering still around him"),
            ("Gue awalnya gak percaya pas liat mobil ngebut berhenti melayang di perempatan, burung diam di langit, bahkan kuah bakso temen gue ngambang!", "wide comedic street panorama showing frozen scooter traffic and suspended meatballs in mid-air"),
            ("Buat buktiin, gue sempet jalan santai muterin kantin sambil nuker sambel temen gue yang iseng jadi kecap manis tanpa ketauan sama sekali!", "cheeky close-up strolling calmly among frozen laughing students in bright cafeteria"),
            ("Jujur seminggu pertama kekuatan ini kerasa kayak surga! Telat masuk kelas? Tinggal bersin di gerbang lalu lari duduk manis di bangku.", "energetic action shot darting past frozen security guard at school gate before unfreezing smoothly"),
            ("Tapi hidup gue langsung berubah jadi mimpi buruk waktu pagi ini gue kehujanan semalaman dan mendadak kena flu berat!", "gloomy bedroom morning shot sneezing repeatedly with tissues flying while glowing blue time-ripples pulse outward"),
            ("Pas gue bersin lima kali berturut-turut, pas gue buka pintu rumah... seluruh kota di luar beneran membeku total gak gerak sama sekali!", "eerie silent city wide shot, crowded crossroads completely frozen like colorful wax statues"),
            ("Udah hampir dua jam gue duduk nunggu di trotoar, tapi detik jam tangan gue tetap mati karena durasi lima bersin gue numpuk jadi puluhan jam!", "stressed close-up sitting helplessly on curb staring wide-eyed at frozen wristwatch"),
            ("Lebih seremnya lagi, hidung gue masih gatal parah banget! Kalau gue bersin sekali lagi, bisa-bisa dunia beku sebulan penuh dan matahari gak tenggelam!", "tense panicked run down silent frozen avenue frantically pinching nose to hold back sneeze"),
            ("Gue langsung ngebut masuk ke apotek terdekat yang pintunya kebetulan kebuka buat nyari obat flu paling manjur tanpa bikin suara berisik.", "urgent wide pharmacy interior stepping past frozen cashier grabbing bright medicine box"),
            ("Begitu obatnya ketelen dan hidung gue akhirnya lega... suara klakson kota tiba-tiba meledak nyala lagi! Kekuatan apa yang paling bahaya pas lagi sakit?", "dramatic relief close-up exhaling deeply as frozen traffic roars back into vivid sunlight motion"),
        ],
    },
    "bayangan_kabur": {
        "character_sheet": "Nadia, an expressive Indonesian young woman wearing a dark denim jacket and white canvas shoes",
        "hook_3s": "Gue pikir bayangan itu cuma benda mati yang ngikutin badan... sampai bayangan gue sendiri kabur ninggalin gue malam ini!",
        "visual_concept": "Suasana senja berkabut jalanan kota; bayangan gelap berdiri sendiri dari aspal dan mengajak masuk ke dunia cermin perak berkilau.",
        "scenes": [
            ("Gue kira semua bayangan di bumi itu cuma pantulan cahaya biasa... sampai bayangan gue sendiri mutusin kabur ninggalin badan gue malam ini!", "surreal twilight alley shot looking down in shock as dark black shadow peels upward from asphalt"),
            ("Tadi pas lagi jalan pulang kerja di bawah lampu taman yang remang, bayangan gue tiba-tiba berhenti gerak waktu gue masih melangkah.", "eerie streetlight wide shot showing young woman frozen mid-step while her shadow stands still behind"),
            ("Pas gue noleh kaget, sosok hitam pipih itu malah ngerapihin jaketnya, ngelambai dadah ke gue, lalu lari ngibrit masuk ke gang sempit!", "dynamic dramatic tracking view of shadow silhouette waving goodbye and darting into dark narrow alley"),
            ("Jantung gue berdegup kenceng pas nyoba berdiri persis di bawah lampu neon minimarket yang paling terang benderang...", "tense close-up standing beneath bright fluorescent store sign looking anxiously at pavement"),
            ("Lantai keramik di bawah kaki gue beneran KOSONG BERSIH gak ada bayangan sama sekali, kayak gue hantu yang gak punya wujud!", "shocked macro angle showing white sneakers on illuminated sidewalk with zero shadow cast"),
            ("Dua orang pejalan kaki yang papasan sama gue langsung berhenti mendadak, ngejatuhin belanjaannya, terus lari teriak dikira ketemu arwah!", "street comedy-horror shot as startled passersby drop grocery bags and run away pointing"),
            ("Gak mau selamanya dianggap hantu, gue nekad nyusul masuk ke ujung gang gelap tempat bayangan gue menghilang barusan.", "atmospheric mystery shot walking bravely down misty brick alleyway toward faint silver glow"),
            ("Di balik tembok buntu, bayangan gue ternyata lagi berdiri manis di depan sebuah cermin kayu kuno yang permukaannya berkilau kayak air perak.", "moody wide reveal of antique ornate mirror glowing mysteriously while shadow waits beside it"),
            ("Pas gue nyentuh bahunya, bayangan gue malah nunjuk ke dalam cermin sambil berbisik: 'Dunia di sini mau runtuh, ikut gue nyelametin versi asli lu.'", "intense close-up reaching toward rippling liquid silver mirror portal reflecting floating neon towers"),
            ("Sekarang sebelah kaki gue udah selangkah masuk ke dunia cermin yang dingin banget. Menurut kalian, gue harus lanjut masuk atau kabur keluar?", "cliffhanger over-the-shoulder shot halfway across glowing threshold facing mysterious mirror city"),
        ],
    },
    "kucing_bos": {
        "character_sheet": "Sinta, an Indonesian office worker wearing smart beige blazer and round glasses",
        "hook_3s": "CEO baru di kantor gue super misterius dan gak pernah mau ketemu langsung... ternyata di balik jasnya ada tiga kucing oren!",
        "visual_concept": "Komedi kantor modern bernuansa hangat; bos jas besar bergerak kaku hingga jas terlepas dan terungkap komplotan tiga kucing oren gembul berdasi.",
        "scenes": [
            ("Di perusahaan tempat gue kerja, CEO baru kami super misterius dan gak pernah muncul di rapat kecuali dari balik kaca ruangannya yang gelap.", "sleek modern office hallway wide shot gazing toward frosted glass executive suite door"),
            ("Semua karyawan dilarang keras masuk ruangannya antara jam dua belas sampe jam dua siang, katanya beliau lagi meditasi bisnis tingkat tinggi.", "curious medium shot of office coworkers whispering outside executive suite holding folders"),
            ("Tapi meja kerja gue pas banget di sebelah pintu CEO, dan tiap siang gue selalu nyium aroma ikan tuna bakar plus suara cakaran kardus!", "comedic close-up sniffing suspiciously near closed executive door holding lunchbox"),
            ("Puncaknya sore ini klien penting minta tanda tangan darurat detik itu juga, jadi gue nekad buka pintu ruangan bos tanpa ngetuk duluan!", "tense over-the-shoulder shot pushing heavy oak office door slightly open into warm sunlit room"),
            ("Pas gue masuk, pemandangan di kursi pimpinan bikin otak gue nge-lag: jas mahal ukuran XL itu berdiri sendiri sambil goyang-goyang aneh!", "hilarious mid-shot of oversized tailored suit wobbling violently on leather swivel chair"),
            ("Detik berikutnya kancing jasnya mental satu per satu... dan jatoh ke karpet ngebuka rahasia paling absurd sepanjang sejarah perusahaan!", "comedic action frame showing formal suit collapsing neatly onto floor"),
            ("Yang nongol dari dalem jas bukan manusia, tapi TIGA ekor kucing oren gembul yang lagi saling gendong sambil pake dasi merah kecil!", "peak comedy wide reveal: three chubby orange tabby cats stacked wearing tiny red tie looking caught red-handed"),
            ("Gue sampe gak bisa teriak pas liat kucing paling atas pake kacamata baca langsung melotot tajam ke arah gue sambil ngetik sesuatu di laptop.", "tight close-up of smug bespectacled orange cat glaring calmly from mahogany executive desk"),
            ("Tiba-tiba HP gue bunyi notif transferan masuk: BONUS GAJI TIGA KALI LIPAT dikirim atas nama 'Pak Direktur Meong' biar mulut gue terkunci rapat!", "funny reaction shot staring jaw-dropped at banking app notification while cat winks slowly"),
            ("Sejak hari itu gue rajin selundupin kaleng salmon ke ruang bos tiap pagi. Kalau bos kalian ternyata kucing, mau lapor HRD atau ikutan suap?", "cheerful closing shot winking playfully at camera carrying luxury cat treats into office"),
        ],
    },
    "alarm_bahaya": {
        "character_sheet": "Dika, an Indonesian young man wearing an olive green hoodie and vintage silver wristwatch",
        "hook_3s": "Jam tangan antik yang gue beli di pasar loak ini selalu teriak kenceng tiap ada orang di deket gue yang bakal celaka lima menit lagi!",
        "visual_concept": "Anime thriller aksi di jalanan basah pasca hujan; sorot lampu merah jam tangan kontras tinggi dan adegan penyelamatan dramatis slow-motion.",
        "scenes": [
            ("Sejak beli jam tangan perak tua di pasar loak minggu lalu, hidup gue gak pernah tenang lagi gara-gara bunyi alarm misteriusnya!", "cinematic close-up of tarnished antique silver wristwatch ticking violently in dimly lit room"),
            ("Anehnya jam ini gak punya fitur alarm sama sekali, tapi jarumnya muter gila tiap ada bahaya maut dalam lima menit ke depan.", "macro focus on watch face glowing ominous crimson as metallic second hand spins backward"),
            ("Kemarin sore alarmnya bunyi nyaring banget pas gue jalan ngelewatin tiang kabel tua... dan lima menit kemudian tiangnya beneran ambruk ketiup angin!", "dramatic wide street shot jumping back in shock as fallen utility pole showers blue sparks behind"),
            ("Pagi ini pas lagi beli nasi uduk di pinggir jalan raya yang lagi sepi, tiba-tiba jam tangan gue jerit paling kenceng sepanjang sejarah!", "tense bustling morning street food stall close-up covering loudly ringing silver wristwatch"),
            ("Gue langsung celingak-celinguk panik nyari sumber bahaya! Makin gue deketin seorang nenek yang bawa kantong belanja, bunyi jamnya makin memekakkan telinga.", "over-the-shoulder noticing frail elderly woman slowly stepping onto wet pedestrian crosswalk"),
            ("Detik itu juga terdengar suara klakson panjang dari arah tikungan menurun — sebuah truk barang rem blong melaju kenceng langsung ke arah zebra cross!", "high-octane wide shot showing heavy delivery truck skidding sideways down glistening wet asphalt"),
            ("Semua orang di trotoar cuma bisa teriak panik mematung karena jarak truknya udah tinggal beberapa meter di belakang si nenek!", "intense close-up of terrified bystanders shouting warnings while truck headlights glare brightly"),
            ("Tanpa mikir panjang, gue langsung lari sekuat tenaga melompat ngedorong tubuh si nenek ke atas trotoar sepersekian detik sebelum benturan!", "dramatic slow-motion action dive catching elderly woman onto safe curb as truck blasts past"),
            ("Pas debu mulai ilang dan si nenek selamat tanpa luka sedikit pun, suara alarm di pergelangan tangan gue langsung mati total dan kacanya retak terbelah dua.", "quiet emotional close-up staring at cracked silent vintage wristwatch under clearing morning clouds"),
            ("Ternyata jam antik ini emang cuma ngasih satu kesempatan buat ngubah takdir besar. Kalau ditawarin, kalian berani pake jam kayak gini gak?", "reflective wide shot walking calmly along peaceful sunny street looking thoughtfully into lens"),
        ],
    },
    "baca_pikiran_hewan": {
        "character_sheet": "Tari, an Indonesian teenage girl wearing a pastel yellow cardigan and canvas tote bag",
        "hook_3s": "Gara-gara kesetrum kabel charger bocor, sekarang gue bisa denger semua isi pikiran kucing sama anjing di komplek!",
        "visual_concept": "Komedi 3D penuh warna di lingkungan komplek perumahan ceria; kontras ekspresi imut hewan peliharaan dengan pikiran mereka yang kocak bak gangster.",
        "scenes": [
            ("Gara-gara gak sengaja nyentuh kabel charger HP yang terkelupas semalam, pagi ini telinga gue bisa denger semua isi pikiran hewan di sekitar!", "comic shocked close-up unplugging sparking phone charger while comical dizzy lightning circles head"),
            ("Awalnya gue seneng banget! Gue kira hewan peliharaan yang lucu-lucu itu pikirannya polos banget kayak 'aku sayang majikan' atau 'ayo main'.", "bright sunny porch view smiling warmly at cute stray cats lounging peacefully on grass"),
            ("Tapi ilusi gue langsung ancur pas gue lewat depan pagar tetangga yang dijaga anjing bulldog paling serem se-RT!", "medium street shot stopping cautiously beside iron gate guarded by muscular grumpy bulldog"),
            ("Pas dia gonggong garang bikin anak kecil lari, isi kepalanya yang kedengeran di otak gue malah: 'Capek banget akting galak tiap pagi, mending rebahan.'", "funny deadpan close-up of tough bulldog yawning lazily inside comical thought bubble mood"),
            ("Gak berhenti di situ, pas gue masuk dapur rumah sendiri, gue liat kucing oren kesayangan gue duduk manis natap pintu kulkas!", "bright cozy kitchen shot showing innocent-looking chubby orange cat sitting squarely before refrigerator"),
            ("Begitu gue fokusin pendengaran... suara berat mirip bos mafia langsung menggema dari kepala si oren: 'Jam dua pagi nanti, pasukan blok C serbu sosis!'", "hilarious dramatic noir-lit close-up of chubby orange cat squinting slyly like evil mastermind"),
            ("Gue langsung melotot gak percaya sambil jalan cepet ngebuka kulkas terus ngamanin semua bungkus sosis kesukaan dia ke rak paling atas!", "awkward kitchen two-shot girl locking fridge handles while orange cat freezes utterly caught"),
            ("Si kucing langsung mundur pelan sambil panik mikir: 'Bencana! Babu gue ternyata agen rahasia! Info bocor ke manusia, bubar barisan!'", "peak comedic wide shot of orange cat sprinting frantically out back door knocking over broom"),
            ("Semenjak kejadian itu, gak ada lagi aksi nyolong lauk tengah malam, tapi tiap sore seluruh kucing komplek ngumpul ngintip kamar gue penuh curiga.", "funny closing exterior shot with five colorful neighborhood cats staring solemnly through bedroom window"),
            ("Ternyata dunia hewan jauh lebih penuh drama daripada gosip tetangga! Kira-kira peliharaan di rumah kalian lagi ngerencanain apa nih?", "playful front close-up winking cheekily toward camera with smiling expression"),
        ],
    },
    "lantai_minus_satu": {
        "character_sheet": "Fajar, an Indonesian high school boy in neat white uniform carrying black backpack",
        "hook_3s": "Sekolah gue cuma punya empat lantai. Tapi tengah malam pas lembur lomba, di dalam lift muncul tombol merah bertuliskan '-1'!",
        "visual_concept": "Misteri lorong lift sekolah gelap berkabut dengan transisi dari lift metalik modern menjadi lorong batu kuno 1950 berobor api biru.",
        "scenes": [
            ("Semua orang di sekolah tau gedung utama cuma punya empat lantai tanpa basement. Tapi jam sebelas malam ini, muncul tombol merah '-1' di dalem lift!", "eerie dimly lit school elevator close-up focusing on glowing crimson '-1' button on metallic panel"),
            ("Gue yang lagi lembur ngerjain proyek lomba sendirian langsung merinding hebat dan buru-buru mencet tombol lantai satu buat langsung pulang.", "tense medium shot holding heavy backpack straps pressing lobby button nervously"),
            ("Sialnya pas lagi ngebenerin tali tas yang nyangkut, sikut gue gak sengaja kepencet keras tombol '-1' yang langsung menyala terang!", "shocked reaction inside flickering elevator as red '-1' button illuminates cabin in eerie glow"),
            ("Lampu lift langsung kedip-kedip mati nyala dan mesinnya terus turun jauh melewati lantai satu... hampir satu menit penuh gak berhenti-berhenti!", "claustrophobic close-up sweating profusely watching digital floor counter glitch downward"),
            ("Begitu bunyi ting pelan terdengar dan pintu besi kebuka... di depan mata gue bukan tempat parkir motor, tapi koridor batu tua penuh obor biru!", "mysterious wide reveal looking out of open elevator into misty underground colonial corridor lit by blue torches"),
            ("Di sepanjang dinding berjejer ratusan bingkai foto siswa berseragam jadul tahun seribu sembilan ratus lima puluhan yang berdebu tebal.", "creepy tracking shot examining rows of monochrome vintage portraits lining damp brick hallway"),
            ("Bulu kuduk gue langsung naik pas gue perhatiin lebih deket: wajah semua anak di foto jadul itu... mirip banget sama temen-temen sekelas gue sekarang!", "chilling close-up shining smartphone flashlight onto old sepia photo bearing uncanny resemblance to peers"),
            ("Mendadak dari ujung lorong gelap terdengar bunyi lonceng sekolah kuno diikuti suara langkah sepatu kulit berat lari ngejar ke arah lift!", "panicked over-the-shoulder stare into misty abyss as tall dark silhouette sprints forward"),
            ("Gue langsung loncat balik masuk lift dan neken tombol tutup sekuat tenaga sampe jari gue merah pas bayangan tinggi itu tinggal dua langkah di depan pintu!", "frantic high-stakes close-up slamming door-close button while shadowy arm reaches toward gap"),
            ("Untung pintu keburu ketutup pas banget! Besok paginya pas gue cek lift lagi, tombol '-1' udah lenyap tanpa bekas! Berani nyoba naik lift sekolah malem-malem?", "bright sunny school lobby shot staring bewildered at ordinary 4-button elevator panel"),
        ],
    },
    "koin_30_detik": {
        "character_sheet": "Bagas, an energetic Indonesian young man wearing casual maroon hoodie",
        "hook_3s": "Koin seribu tua warisan kakek gue bisa muter waktu mundur 30 detik... sampai ketelen sama adek balita gue!",
        "visual_concept": "Rumah keluarga hangat dengan efek kilau riak emas saat waktu memutar balik 30 detik berulang-ulang secara kocak.",
        "scenes": [
            ("Koin logam seribuan tua yang gue temuin di laci kayu kakek ini punya kekuatan gila: tiap dijentik, waktu dunia mundur persis tiga puluh detik!", "dramatic close-up flipping glowing golden antique coin with shimmering time-ripple distortion"),
            ("Gue udah ngebuktiin sendiri kemaren pas gelas kopi nyokap jatoh pecah, gue jentik koinnya dan gelasnya utuh lagi ke atas meja!", "playful action shot catching ceramic mug smoothly mid-air as golden clock aura fades"),
            ("Awalnya hidup gue berasa pake cheat code! Salah jawab pertanyaan dosen? Ulang tiga puluh detik! Hampir keserempet motor? Mundurin aja!", "cheerful confident medium shot smiling smugly while casually tossing vintage coin"),
            ("Tapi bencana paling kacau seumur hidup baru aja kejadian sore ini waktu gue teledor ninggalin koin itu di meja ruang tamu!", "tense living room wide shot realizing shiny coin has vanished from low wooden coffee table"),
            ("Pas gue noleh ke karpet mainan, adek gue yang masih balita lagi nyengir polos tanpa dosa... setelah BARUSAN NELEN KOIN ITU BULAT-BULAT!", "hilarious jaw-dropped close-up staring at cheerful toddler sitting beside empty snack bowl"),
            ("Detik itu juga tiap kali adek gue cegukan: HIK! Waktu di seluruh rumah mendadak ke-reset mundur tiga puluh detik terus-terusan!", "chaotic comedic animation loop showing stacked toy blocks jumping backwards off carpet endlessly"),
            ("Udah lima kali berturut-turut nyokap gue baru aja buka pintu bawa belanjaan terus kaget kenapa tahu-tahu dirinya balik lagi ke teras depan!", "funny hallway view of bewildered mother holding grocery bags repeating identical doorway entrance"),
            ("Kalau cegukan ini gak berhenti dalam lima menit, seisi keluarga bakal kejebak ngulang jam lima sore yang sama sampai kiamat!", "frantic comical sprint across living room dodging flying toys while wall clock spins backwards"),
            ("Gue langsung ngebut ke dapur nyeduh air putih hangat dan ngelus punggung adek gue pelan-pelan biar cegukannya stop sebelum reset berikutnya!", "tense comedic close-up carefully feeding warm spoonful of water while counting seconds"),
            ("Hufft... tepat di detik kedua puluh sembilan cegukannya beneran berhenti total! Kalo punya kekuatan ulang waktu 30 detik, mau lu pake buat apa?", "exhausted relief collapsing onto sofa smiling broadly at camera while toddler giggles"),
        ],
    },
    "pantulan_cermin": {
        "character_sheet": "Kevin, an Indonesian college student wearing dark t-shirt in quiet dimly lit apartment",
        "hook_3s": "Awalnya gue kira cuma efek ngantuk pas pantulan di cermin telat sepersekian detik... sampai malem ini dia berhenti ngikutin gue!",
        "visual_concept": "Horor psikologis kamar mandi bernuansa dingin biru-abu dengan ketegangan ekstrem pada gerakan pantulan mata dan retakan cermin.",
        "scenes": [
            ("Awalnya gue pikir mata gue aja yang kecapekan kerja pas liat pantulan diri sendiri di cermin telat sepersekian detik ngikutin gerakan tangan.", "moody dim bathroom mirror shot waving hand slightly while reflection lags noticeably behind"),
            ("Tapi malam berikutnya jeda keterlambatannya makin jelas! Gue udah naruh sikat gigi di wastafel, eh versi gue di cermin masih sibuk kumur.", "suspenseful medium close-up staring intensely into fluorescent-lit bathroom mirror"),
            ("Bulu kuduk gue langsung berdiri waktu gue sengaja berdiri diam terus ngedipin mata cepet... tapi pantulan di cermin melek lebar gak ngedip sama sekali!", "chilling macro close-up of eyes locked onto wide unblinking reflection staring back"),
            ("Saking takutnya gue coba ngangkat tangan kanan pelan-pelan, tapi yang di dalam cermin malah pelan-pelan nurunin tangannya sambil miringin kepala!", "eerie psychological horror framing showing asymmetrical pose between real boy and glass double"),
            ("Otak gue langsung nyuruh kaki lari sekencengnya keluar dari kamar mandi dan berbalik arah menuju pintu keluar apartemen.", "tense rushed movement spinning around away from mirror toward dim apartment hallway"),
            ("Tapi entah kenapa, tepat sebelum jari gue matiin saklar lampu kamar mandi, gue refleks ngelirik balik ke arah cermin lewat sudut mata...", "dramatic over-the-shoulder glance back toward faintly illuminated bathroom mirror"),
            ("Darah di seluruh badan gue mendadak berhenti ngalir! Di dalam cermin itu, pantulan gue sama sekali gak ikut berbalik badan!", "horrifying wide reveal showing reflection still facing forward inside glass smiling crookedly"),
            ("Lebih gilanya lagi, dia malah melangkah makin deket sampe kedua telapak tangannya nempel kuat di bagian dalam kaca cermin!", "terrifying close-up of sinister grinning doppelganger pressing palms flat against interior mirror surface"),
            ("Suara kaca berderit nyaring memecah sunyinya kamar saat retakan tajam menyebar dari telapak tangannya dan cerminnya mulai melengkung keluar!", "intense supernatural thriller shot, cracked mirror glass bulging outward into dark bedroom"),
            ("Gue langsung banting pintu apartemen dan lari turun ke jalanan yang rame! Sekarang coba lirik cermin di kamar lu... beneran ngikutin gerakan lu?", "ominous closing close-up under bright streetlights glancing suspiciously sideways at camera"),
        ],
    },
    "skor_kejujuran": {
        "character_sheet": "Lina, an Indonesian university student wearing cream jacket and neat ponytail",
        "hook_3s": "Setelah operasi mata, muncul angka kejujuran 0 sampai 100 di atas kepala semua orang... dan pacar gue mendadak jadi angka 2!",
        "visual_concept": "Anime drama modern penuh emosi; angka digital mengambang terang di atas kepala berubah warna mencolok dari hijau '100' ke merah '2'.",
        "scenes": [
            ("Setelah melepas perban operasi mata minggu lalu, hidup gue berubah selamanya karena bisa ngeliat angka skor kejujuran di atas kepala semua orang!", "sleek modern anime close-up blinking in bright sunlight seeing crisp digital numbers over passersby"),
            ("Angka itu berjalan real-time dari nol sampai seratus! Mamang bakso langganan gue punya skor sembilan puluh sembilan yang bikin tenang hati.", "warm sunlit campus street showing friendly food vendor smiling under glowing emerald '99'"),
            ("Sahabat-sahabat deket gue di kampus rata-rata angkanya delapan puluh lima ke atas, bikin gue bersyukur banget dikelilingin orang tulus.", "bright university courtyard showing laughing friends with glowing green '88' and '91' overhead"),
            ("Yang paling bikin gue bangga, pacar gue sendiri — Dimas — selalu punya angka SERATUS SEMPURNA berwarna emas tiap kali ketemu gue!", "romantic warm-lit cozy café scene as handsome smiling boyfriend sits opposite under golden '100'"),
            ("Semalam pas perayaan ulang tahun gue, Dimas dateng bawa kotak kado besar terus bilang lembut: 'Aku bakal selalu tulus dan setia sama kamu.'", "intimate birthday dinner shot, boyfriend sliding neatly wrapped red gift box across wooden table"),
            ("Tapi persis di detik kalimat 'setia' keluar dari mulutnya... angka emas seratus di atas kepalanya mendadak retak hancur berantakan!", "shocking close-up as glowing golden '100' shatters digitally in mid-air"),
            ("Kepingan angkanya berubah jadi warna merah menyala terang dan nunjukin ANGKA DUA persis di atas senyum manis wajahnya!", "dramatic thriller reveal: blazing crimson '2' hovering starkly above boyfriend smiling face"),
            ("Tangannya langsung gemetar hebat pas sadar gue cuma diem natap kosong ke atas kepalanya... lalu HP-nya di meja kebetulan nyala!", "tense close-up focusing on glowing phone notification screen on table showing suspicious incoming message"),
            ("Gue baru sadar selama dua tahun ini dia cuma manis buat manfaatin koneksi bisnis keluarga gue di proyek kantor orang tuanya.", "emotional rain-streaked glass window shot capturing protagonist calmly wiping silent tear away"),
            ("Gue cuma senyum tipis, berdiri rapi, dan ninggalin kado mahal itu di meja kafe. Kalo lu punya kemampuan ini, siap nerima kenyataannya?", "empowering closing walk down evening city boulevard looking strong and resolute"),
        ],
    },
    "paket_jam_usia": {
        "character_sheet": "Rama, an Indonesian young adult wearing dark navy jacket sitting in quiet apartment",
        "hook_3s": "Kotak hitam salah alamat di depan pintu ini ngasih penawaran gila: jual satu tahun sisa umur lu seharga satu miliar rupiah tunai!",
        "visual_concept": "Drama fantasi gelap bernuansa kontras tinggi; ruangan apartemen temaram diterangi layar merah perangkat jam usia misterius di atas meja.",
        "scenes": [
            ("Siang tadi pas lagi pusing dikejar tagihan utang keluarga, ada paket kotak hitam tanpa nama pengirim diletakin pas di depan pintu kamar gue.", "mysterious apartment doorway shot looking down at sleek matte black box with red seal"),
            ("Pas gue bawa masuk dan buka tutupnya, di dalamnya cuma ada mesin timbangan digital kuno bertombol merah sama selembar catatan:", "moody wooden desk close-up opening black box revealing antique digital counter and crisp letter"),
            ("'Setiap satu tahun sisa usia kamu bisa ditukar tunai satu miliar rupiah. Tekan tombol merah sekali untuk mengonfirmasi transaksi pertama.'", "tense macro shot of glowing crimson display reading '1 YEAR = Rp 1.000.000.000'"),
            ("Gue ketawa sinis ngira ini cuma properti prank YouTuber iseng, lalu tanpa pikir panjang jari gue iseng neken tombol merah itu sekali!", "skeptical medium shot chuckling dryly while pressing glowing red button casually"),
            ("Tiga detik kemudian suara mesin berbunyi 'TING'... dan HP gue langsung bergetar nerima SMS banking masuk saldo SATU MILIAR RUPIAH!", "shocked reaction staring wide-eyed at bright banking transfer notification on smartphone"),
            ("Tapi pas gue nengok ke cermin wastafel buat mastiin lagi gak mimpi... sehelai rambut di pelipis gue mendadak berubah putih perak!", "chilling bathroom mirror close-up touching sudden silver hair strand with trembling fingers"),
            ("Awalnya satu tahun rasanya kecil banget! Semua utang keluarga langsung lunas dan ibu gue akhirnya bisa berobat tanpa mikirin biaya.", "bittersweet warm shot looking at peaceful sleeping mother photo beside paid medical receipts"),
            ("Masalahnya, kotak hitam ini gak ilang... dan tiap malam suara kliknya kayak manggil-manggil tangan gue buat neken satu tahun lagi biar makin kaya!", "dramatic midnight close-up sitting alone in dark room bathed in tempting red device light"),
            ("Pas gue iseng ngecek layar indikator sisa waktu hari ini, napas gue berasa berhenti liat tulisan yang berkedip merah: 'SISA WAKTU: 3 TAHUN'.", "terrifying macro reveal of digital red readout blinking ominously in darkness"),
            ("Sekarang gue naruh kotak hitam ini di depan mata lu. Kalau beneran dapet tawaran kayak gini, lu berani jual berapa tahun umur lu?", "intense moral-dilemma close-up pushing sleek black box toward viewer camera"),
        ],
    },
    # === 8 NASKAH NARATOR ORANG KETIGA ("Nyeritain Seseorang" — Sinematik, Latar Luas & Dewasa) ===
    "mercusuar_terakhir": {
        "character_sheet": "Pak Darma, a weathered 58-year-old Indonesian lighthouse keeper wearing a thick yellow rain slicker and knit cap",
        "hook_3s": "Selama tiga puluh tahun menjaga pulau karang sendirian, malam itu Pak Darma menerima sinyal darurat kapal yang sudah tenggelam di tahun sembilan empat!",
        "visual_concept": "Sinematik badai lautan ganas di pulau karang malam hari; cahaya hangat lentera mercusuar beradu kabut biru es dan bangkai kapal berkarat raksasa.",
        "scenes": [
            ("Selama tiga puluh tahun menjaga menara mercusuar sendirian, malam itu Pak Darma melihat sinyal SOS dari kapal yang sudah tenggelam tiga dekade silam!", "dramatic wide shot of lonely stone lighthouse battered by towering dark ocean waves under lightning storm"),
            ("Hujan badai menghantam kaca menara setebal kepalan tangan saat pria tua itu membungkuk menatap lautan hitam lewat teropong kuningan tuanya.", "intense close-up of grizzled lighthouse keeper peering through brass telescope amidst rain streaks"),
            ("Di balik tirai kabut sekitar dua mil dari karang tajam, berkedip lampu sorot putih tepat tiga kali pendek, tiga panjang, tiga pendek secara teratur.", "ominous distant seascape shot showing faint Morse code light pulsing rhythmically through thick sea mist"),
            ("Jantung Pak Darma berdegup kencang ketika mengecek buku catatan maritim berdebu dan menemukan pola lampu itu persis milik kapal penumpang Nusantara yang hilang!", "moody dim lantern desk close-up trembling fingers tracing faded handwritten 1994 ship registry"),
            ("Namun radio pantai sudah mati terputus badai sejak sore, sementara siluet lambung baja raksasa perlahan muncul meluncur langsung menuju gugusan karang mematikan.", "epic suspense shot revealing ghostly rusted hull emerging silently out of churning mist toward jagged rocks"),
            ("Jika lampu mercusuar tetap dibiarkan berputar normal, arah sorotnya justru bisa membutakan juru mudi atau membelokkan kapal tepat ke celah jurang batu.", "tense medium shot inside lighthouse lantern room watching spinning Fresnel lens cast blinding beams"),
            ("Dengan napas memburu, Pak Darma nekad mematikan motor pemutar otomatis lalu menggeser cermin seberat dua ratus kilogram memakai tenaga tangannya sendiri!", "gritty strained close-up of weathered hands pulling rusted iron lever amidst flying oil sparks"),
            ("Tepat lima meter sebelum lambung kapal menyentuh batu karang, sorot suar darurat berhasil menyorot alur selat dalam... lalu seluruh badan kapal menghilang jadi kabut!", "breathtaking supernatural climax as golden beam illuminates empty churning sea where ship stood seconds earlier"),
            ("Keesokan paginya laut kembali tenang, tetapi di tangga batu dermaga Pak Darma menemukan pelampung tua bertuliskan Nusantara sembilan empat yang masih basah garam.", "quiet atmospheric morning wide shot standing puzzled beside rusted antique lifebuoy on misty pier steps"),
            ("Ternyata malam itu bukan cuma menyelamatkan roh masa lalu, tapi menepati janji terakhir pada kakaknya di kapal tersebut. Berani jaga mercusuar sendirian?", "reflective closing portrait looking calmly out toward calm sunlit horizon"),
        ],
    },
    "tukang_jam_stasiun": {
        "character_sheet": "Pak Hendra, a gentle 65-year-old Indonesian watchmaker wearing brass spectacles and tweed vest inside a vintage train station",
        "hook_3s": "Setiap kali Pak Hendra memutar mundur jarum jam menara stasiun itu satu menit, seluruh kereta ekspres di rel ikut berhenti di udara!",
        "visual_concept": "Film animasi nostalgia bernuansa senja keemasan klasik; detail makro roda gigi kuningan raksasa berpadu ketegangan di peron kereta api.",
        "scenes": [
            ("Selama empat puluh tahun merawat menara jam stasiun kota kecil, Pak Hendra menyimpan rahasia gila: jarum kuningan raksasa itu ternyata mengendalikan waktu seluruh kereta!", "warm nostalgic close-up adjusting intricate spinning brass clockwork gears bathed in golden sunset"),
            ("Penemuan tak masuk akal itu terjadi secara tidak sengaja saat ia menahan paksa roda gigi detik demi membantu seorang ibu hamil mengejar gerbong terakhir.", "gentle emotional medium shot watching clock hands freeze smoothly while passengers pause mid-stride below"),
            ("Sejak sore itu, ia bersumpah tidak akan pernah menyalahgunakan keajaiban kuno menara jam tersebut kecuali nyawa manusia benar-benar berada di ujung bahaya.", "solemn close-up wiping antique glass pocket watch calmly inside dusty wooden tower workshop"),
            ("Namun petang ini tepat pukul lima kurang dua menit, telegram darurat berbunyi nyaring di meja petugas: jembatan baja di kilometer empat belas baru saja runtuh!", "tense dramatic railway telegraph close-up flashing urgent crimson paper note beside vibrating clock"),
            ("Masalahnya, kereta ekspres malam penuh ratusan keluarga sudah terlanjur melesat keluar dari tikungan bukit dan mustahil menerima sinyal rem tepat waktu!", "panicked wide view looking down from tower window as dark steam train speeds toward valley"),
            ("Tanpa berpikir panjang, Pak Hendra melompat naik ke balok kayu tertinggi menara dan menarik rantai pemberat utama jam sekuat seluruh tenaganya!", "gritty action medium shot straining elderly arms around heavy rusted iron counterweight chain"),
            ("Roda gigi raksasa menjerit nyaring memercikkan api biru hingga jari-jarinya berdarah, tetapi jarum menit akhirnya berhasil berhenti tepat di angka lima!", "intense dramatic macro shot of glowing antique gears locking tight amidst showering golden sparks"),
            ("Sekejap seluruh penumpang, peluit kondektur, hingga asap lokomotif membeku diam memberi cukup celah bagi petugas peron berlari memasang suar merah darurat!", "spectacular wide railway vista bathed in frozen twilight dust as brave worker races down tracks"),
            ("Saat Pak Hendra melepas rantai dengan napas tersengal, masinis langsung menarik rem darurat tepat tiga meter sebelum bibir jurang jembatan yang terputus.", "thrilling relief shot showing screeching train wheels halting safely inches from broken steel bridge"),
            ("Keesokan harinya menara jam tua itu mati total selamanya untuk menebus keajaiban terakhirnya. Menurut kalian, pengorbanan Pak Hendra pantas dikenang sepanjang masa?", "touching warm closing shot showing smiling passengers gazing respectfully at silent sunlit clock tower"),
        ],
    },
    "kurir_malam_alamat_kosong": {
        "character_sheet": "Rian, a tired 24-year-old Indonesian night courier wearing a damp dark green jacket and open-face helmet",
        "hook_3s": "Demi biaya obat adiknya malam itu, Rian nekad mengantar paket tunai bernilai tinggi ke rumah nomor tiga belas yang sudah hangus terbakar sepuluh tahun lalu!",
        "visual_concept": "Thriller horor urban bernuansa malam pekat berkabut; kontras lampu motor tunggal di jalanan mati dengan reruntuhan rumah hangus.",
        "scenes": [
            ("Demi menebus resep obat adiknya sebelum fajar, Rian menerima order pengiriman larut malam ke komplek tua nomor tiga belas dengan bayaran lima kali lipat.", "gritty rainy midnight wide shot on solitary motorcycle illuminated by dim streetlight mist"),
            ("Aplikasi peta di layar ponselnya terus berputar bingung saat ban motornya memasuki jalan berlubang yang tertutup ilalang setinggi pinggang orang dewasa.", "tense over-the-shoulder close-up of cracked glowing GPS screen flickering inside heavy fog"),
            ("Warga warung di pertigaan sempat berteriak memperingatkan bahwa blok ujung itu sudah kosong tak berpenghuni sejak kebakaran mengerikan sepuluh tahun silam.", "eerie medium shot pausing at dark overgrown intersection flanked by boarded houses"),
            ("Namun memikirkan adiknya yang menggigil demam di rumah kontrakan, Rian menarik napas panjang dan tetap memacu motor mendekati pagar besi berkarat.", "determined intense close-up gripping rain-soaked motorcycle handlebars moving slowly forward"),
            ("Di balik gerbang yang setengah roboh berdiri bangunan dua lantai dengan dinding menghitam bekas jelaga api, gelap gulita tanpa satu pun bohlam menyala.", "chilling architectural thriller frame revealing charred skeletal ruins veiled in cold night mist"),
            ("Anehnya, suara langkah kaki pelan tiba-tiba berderak dari balik jendela lantai satu yang pecah... diikuti ketukan tiga kali dari dalam pintu utama!", "suspenseful tight close-up turning helmet visor sharply toward shattered ground-floor window"),
            ("Darah Rian mendadak terasa dingin saat pintu kayu rapuh itu berderit terbuka beberapa sentimeter, menyisakan celah gelap seukuran telapak tangan pucat.", "horrifying macro angle spotlighting pale motionless fingers resting silently on cracked doorframe edge"),
            ("Dengan suara gemetar ia meletakkan kotak kardus bersegel di teras lalu melangkah mundur... sampai sebuah suara lirih berbisik: 'Terima kasih sudah tepat waktu.'", "dramatic shivering close-up backing hastily down mossy stone steps beneath swirling fog"),
            ("Saat Rian menoleh dari atas jok motor sambil menyalakan mesin, seluruh rumah hangus itu kosong melompong... namun segepok uang tunai terikat rapi di keranjang depannya!", "shocking thriller reveal spotlighting neat stack of cash sitting inside wire basket beside empty ruins"),
            ("Sampai pagi ini Rian gak pernah berani cerita ke siapa pun soal isi kotak itu. Kalo kalian butuh uang mendesak, berani ambil orderan tengah malam begini?", "ominous closing shot speeding away into brightening dawn highway looking anxiously in side mirror"),
        ],
    },
    "pelukis_wajah_asing": {
        "character_sheet": "Maya, a thoughtful 29-year-old Indonesian portrait artist wearing a mustard wool sweater and carrying a smudged charcoal sketchbook",
        "hook_3s": "Setiap orang asing yang wajahnya tanpa sadar dilukis Maya di bangku pelabuhan tua selalu menghilang tanpa jejak... sampai pagi ini ia melukis suaminya sendiri!",
        "visual_concept": "Drama misteri bergaya lukisan arang & cat minyak di pelabuhan berkabut pagi; transisi artistik antara goresan sketsa hitam-putih dan realita mencekam.",
        "scenes": [
            ("Di bangku kayu pelabuhan tua yang berkabut, tangan Maya punya kebiasaan aneh menggambar sketsa wajah orang asing sambil melamun tanpa melihat kertasnya.", "painterly atmospheric wide shot of young woman sketching intently on wooden dock beside misty sea"),
            ("Awalnya ia mengira itu sekadar bakat alam biasa, hingga berita televisi malam menampilkan foto nelayan hilang yang persis sama dengan lukisannya kemarin pagi!", "shocked apartment living room close-up freezing with teacup in hand staring at evening news broadcast"),
            ("Ketakutannya berubah jadi teror nyata ketika korban kedua dan ketiga di surat kabar kota ternyata juga orang-orang yang baru saja masuk ke buku sketsanya.", "tense desk montage flipping rapidly through haunted charcoal portraits matched beside clipped newspaper articles"),
            ("Maya langsung melempar semua pensil arangnya ke dalam tempat sampah besi dan bersumpah tidak akan pernah lagi menyentuh kertas gambar seumur hidupnya.", "dramatic close-up slamming black charcoal pencils forcefully into metal trash bin under cold light"),
            ("Namun keesokan subuh ia terbangun duduk tegak di meja makan dengan jemari penuh debu hitam arang... dan satu lembar sketsa basah keringat tergeletak di depannya!", "chilling pre-dawn bedroom thriller shot waking suddenly in cold sweat gripping trembling dark hands"),
            ("Napas Maya seolah putus seketika saat menunduk melihat garis wajah tegas di kertas itu: pria berkacamata bulat yang sedang tersenyum adalah suaminya sendiri, Bram!", "heartbreaking horrified macro close-up illuminating crisp detailed charcoal portrait of loving husband"),
            ("Di sebelah sketsa itu terdapat detail latar belakang yang tidak seharusnya ada — jam dinding stasiun kapal feri menunjukkan pukul tujuh lewat lima belas pagi.", "urgent over-the-shoulder focusing on faint background clock details drawn behind figure shoulders"),
            ("Saat menoleh panik ke kamar tidur yang sudah kosong, pesan singkat masuk dari Bram: ia baru saja naik kapal penyeberangan pagi demi mengejar rapat mendadak!", "panicked sprinting shot checking empty hallway then slamming front door rushing outside"),
            ("Maya mengebut menembus kabut dermaga dan menarik paksa lengan suaminya keluar dari antrean dek kapal... tepat lima menit sebelum kapal tersebut mengalami kebocoran mesin!", "emotional high-stakes dock climax clinging tightly to bewildered husband while distant ferry horn blares"),
            ("Ternyata bakatnya bukanlah kutukan pembawa sial, melainkan peringatan terakhir untuk menyelamatkan nyawa. Kalau dikasih firasat lewat mimpi atau lukisan, bakal kalian percaya?", "touching calm sunlit harbor shot holding trembling husband hand while watching distant mist clear"),
        ],
    },
    "masinis_kereta_terakhir": {
        "character_sheet": "Bagus, a sharp-eyed 36-year-old Indonesian train driver wearing crisp dark blue railway uniform and headset",
        "hook_3s": "Gerbong paling belakang kereta malam lintas gunung itu selalu dikunci gelap tanpa penumpang... sampai kamera pengawas menangkap seseorang mengetuk kaca dari dalam!",
        "visual_concept": "Thriller aksi penuh ketegangan di dalam lorong kereta malam menembus terowongan pegunungan; dominan lampu indikator merah dan bayangan sempit.",
        "scenes": [
            ("Sesuai prosedur ketat jalur pegunungan larut malam, Bagus selalu mengunci mati gerbong kedelapan di paling belakang tanpa penerangan sebelum lokomotif berangkat.", "moody atmospheric railway depot wide shot closing dark rear carriage door under flickering platform lamps"),
            ("Jalur tua yang membelah hutan pinus dan terowongan batu itu terkenal rawan longsor, sehingga setiap masinis wajib fokus penuh memantau layar sensor depan.", "sleek dramatic train cab interior framing focused driver silhouetted against glowing green instrument cluster"),
            ("Namun pukul dua belas lewat seperempat, tepat saat kereta meluncur masuk ke terowongan buntu sepanjang tiga kilometer, lampu indikator gerbong delapan mendadak berkedip merah!", "suspenseful close-up of red warning bulb pulsing sharply inside dim speeding locomotive cabin"),
            ("Ketika Bagus menajamkan mata menatap monitor kamera pengawas hitam-putih, bulu kuduknya berdiri: seorang pria berbaju putih berdiri persis menempel di kaca pintu penyekat!", "chilling macro monitor shot showing blurry eerie silhouette pressing palm against dark glass corridor door"),
            ("Ia segera menghubungi kondektur lewat radio panggil untuk memeriksa kemungkinan penumpang gelap yang tersesat atau penjahat yang menyusup dari stasiun sebelumnya.", "tense two-way radio check under harsh passing tunnel lights strobing violently across driver face"),
            ("Tetapi sesaat setelah kondektur berjalan mendekat ke gerbong tujuh, suara radio mendadak terputus desis statis dan pria di layar kamera menunjuk panik ke arah depan terowongan!", "urgent escalating action framing inside shadowy corridor as flashlight beam shakes amidst howling train wind"),
            ("Baru saja Bagus heran kenapa sosok misterius itu memberi isyarat tangan menyilang kuat-kuat, lampu sorot utama lokomotif menembus tikungan gelap di depannya...", "dramatic over-the-shoulder cab windshield reveal slicing piercing halogen beams through dusty tunnel air"),
            ("Jantung Bagus langsung copot! Batuan tebing raksasa baru saja runtuh menutup seluruh rel baja hanya berjarak seratus meter di muka hidung kereta!", "shocking high-stakes wide tunnel climax revealing massive collapsed boulder mound blocking steel railway tracks"),
            ("Ia langsung membanting tuas rem darurat sekuat tenaga hingga percikan api menerangi terowongan dan seluruh rangkaian berhenti aman tepat lima meter di depan batu!", "explosive sparks visual along grinding iron train wheels screeching fiercely inside dark stone cavern"),
            ("Saat polisi kereta membuka paksa gerbong delapan sesudahnya, ruangan itu kosong berdebu tanpa satu pun jejak kaki. Menurut kalian, sosok penjaga terowongan itu nyata atau ilusi?", "eerie lingering dawn shot standing beside silent empty carriage peering quietly down mountain tracks"),
        ],
    },
    "pembuat_roti_tengah_malam": {
        "character_sheet": "Bu Sari, a warm-hearted 52-year-old Indonesian baker wearing a flour-dusted cream apron inside a cozy wooden bakery",
        "hook_3s": "Tetangga selalu heran kenapa toko roti tua di ujung jembatan sungai ini baru buka jam satu pagi—padahal hampir gak ada satu pun pembeli lewat di jam segitu!",
        "visual_concept": "Animasi malam hangat bergaya Ghibli di tepi jembatan hujan; kontras jendela toko roti keemasan lembut dengan gelap dinginnya jembatan sungai.",
        "scenes": [
            ("Selama tujuh tahun terakhir, warga kota selalu heran kenapa toko roti kecil milik Bu Sari baru menyalakan lampu neonnya tepat pukul satu dini hari!", "cozy atmospheric midnight street shot as glowing amber bakery sign illuminates empty rainy cobblestone corner"),
            ("Semua etalase lain sudah tutup rapat berjam-jam lalu, tetapi dari cerobong kayu toko mungil itu selalu mengepul aroma mentega hangat dan roti panggang manis.", "warm golden window macro showing steaming fresh croissants and rustic bread loaves glistening neatly"),
            ("Orang luar mengira Bu Sari wanita kesepian yang kurang kerjaan, tanpa ada satu pun yang tahu masa lalu kelam jembatan besi besar tepat di seberang tokonya.", "moody contrasting wide frame panning from inviting bakery door toward misty gloomy iron river bridge"),
            ("Sepuluh tahun silam di jembatan dingin itu, putranya pernah hampir mengambil keputusan mengakhiri hidup sendirian karena merasa dunia tak lagi menyisakan kehangatan.", "bittersweet emotional flashback silhouette standing helplessly on wet bridge railing under pouring rain"),
            ("Malam ini pukul dua lewat sepuluh di tengah gerimis menusuk, lonceng kuningan pintu toko berdenting pelan saat seorang pemuda bermantel basah melangkah masuk tertunduk.", "gentle emotional interior shot as soaked tired young man hesitates stepping into warm sunlit bakery aura"),
            ("Tanpa menanyakan uang atau alasan apa pun, Bu Sari tersenyum lembut lalu mengangsurkan sepotong roti sobek hangat dan segelas cokelat panas yang masih berasap.", "heartwarming two-shot framing kind elderly baker sliding comforting steaming cocoa mug across wooden counter"),
            ("Di gigitan pertama roti lembut itu, pertahanan tegar si pemuda langsung runtuh; ia menangis tersedu menceritakan utang usaha dan surat pengusiran di saku celananya.", "touching emotional close-up wiping warm tears beneath cozy hanging bulb light inside quiet shop"),
            ("Bu Sari hanya duduk mendengar dengan sabar hingga subuh menjelang, lalu menyelipkan selembar amplop kecil berisi alamat kerja kenalan bengkel untuknya.", "inspiring gentle dawn conversation across wooden table as morning blue sky begins glowing outside"),
            ("Pemuda itu pergi menatap matahari terbit dengan bahu tegak, sementara di dinding belakang toko ternyata tertempel puluhan foto pelanggan yang kini sukses bertahan hidup.", "deeply moving reveal panning across wooden memory wall filled with grateful smiling Polaroid portraits"),
            ("Ternyata satu potongan roti hangat di jam paling sunyi bisa mengalahkan dinginnya dunia. Menurut kalian, siapa sosok paling berjasa yang diam-diam menyelamatkan orang lain?", "peaceful sunlit closing portrait wiping flour hands cheerfully inside doorway"),
        ],
    },
    "restorator_lukisan_tua": {
        "character_sheet": "Laras, a meticulous 27-year-old Indonesian art restorer wearing magnification visor and crisp white lab gloves",
        "hook_3s": "Saat membersihkan lapisan kotoran lukisan bangsawan berusia seratus tahun di ruang arsip museum, Laras justru menemukan sepasang mata melotot mengintip di balik kanvas!",
        "visual_concept": "Thriller misteri ruang konservasi museum sunyi; lampu sorot meja fokus tajam ke permukaan retak cat minyak tua penuh detail mengerikan.",
        "scenes": [
            ("Tengah malam di ruang konservasi bawah tanah museum, Laras mendapat tugas merestorasi lukisan potret bangsawan kolonial tahun seribu delapan ratus sembilan puluh.", "quiet eerie museum restoration studio shot illuminated solely by focused halogen desk lamp"),
            ("Kanvas berbingkai emas besar itu konon tidak pernah laku dilelang karena semua pemilik sebelumnya selalu mengeluhkan suara garukan halus di malam hari.", "moody close-up examining ornate carved golden picture frame resting delicately on wooden easel"),
            ("Menganggap rumor itu sekadar takhayul kuno, Laras mengenakan kaca pembesar lalu mulai menyapu perlahan lapisan pernis kusam menggunakan cairan pelarut khusus.", "precision detail macro angle holding fine cotton swab brushing yellow varnish off dark oil paint"),
            ("Namun begitu debu cokelat di sudut kanan bawah lukisan terangkat bersih, tangan Laras mendadak membeku kaku di udara!", "tense reaction shot freezing mid-motion beneath stark surgical white lamp shadows"),
            ("Di balik gambar tirai beludru merah yang seharusnya gelap kosong, mulai muncul guratan jelas jari-jari tangan pucat yang mencengkeram bingkai dari sisi dalam kanvas!", "chilling visual reveal exposing faint hidden pale skeletal fingers painted underneath dark curtains"),
            ("Rasa penasaran profesional mengalahkan ketakutannya; Laras segera menyalakan pemindai sinar X portabel untuk menembus seluruh lapisan cat asli seratus tahun silam.", "suspenseful high-tech thriller scene gliding portable X-ray scanner smoothly across antique surface"),
            ("Layar laptop di samping meja mendadak memutih dan menampilkan fakta mengerikan: terdapat dua lapisan gambar yang sengaja ditimpa paksa oleh pelukis aslinya!", "shocked close-up staring wide-eyed at glowing monochrome X-ray blueprint on computer monitor"),
            ("Di lapisan paling bawah tersembunyi denah ruang bawah tanah terlarang gedung museum ini... beserta potret sosok korban yang terkunci hidup-hidup di balik dinding batu!", "horrifying forensic reveal highlighting faint hidden architectural map and terrified painted face"),
            ("Belum sempat ia melapor ke kepala kurator, bunyi ketukan berirama tiba-tiba terdengar persis dari balik dinding bata tua tepat di belakang rak lukisan tersebut!", "intense thriller climax turning sharply with flashlight toward faint cracks in stone museum wall"),
            ("Keesokan harinya tim arkeolog membongkar tembok itu dan membongkar skandal kejahatan abad lalu yang terkubur sunyi. Berani kerja lembur sendirian di arsip museum?", "chilling closing shot glancing cautiously back toward dark museum gallery hallway"),
        ],
    },
    "penyelam_palung_gelap": {
        "character_sheet": "Arman, a seasoned 34-year-old Indonesian commercial diver wearing a heavy yellow diving helmet and black wetsuit",
        "hook_3s": "Di kedalaman empat puluh meter dasar waduk bekas desa tenggelam, kabel oksigen Arman putus tepat saat lonceng gereja tua di bawah air berbunyi sendiri!",
        "visual_concept": "Thriller survival bawah air bernuansa hijau-biru pekat penuh partikel lumpur; sorot tunggal senter helm membelah reruntuhan desa tenggelam.",
        "scenes": [
            ("Tugas inspeksi retakan turbin di kedalaman empat puluh meter waduk tua hari itu awalnya tampak seperti pekerjaan rutin biasa bagi Arman.", "ominous deep emerald underwater wide shot descending along murky steel dam wall with glowing helmet beam"),
            ("Di balik kaca tebal helm selamnya, jarak pandang hanya tersisa dua meter tertutup lumpur pekat di atas bekas desa yang sengaja ditenggelamkan lima puluh tahun lalu.", "claustrophobic POV underwater shot slicing single bright flashlight cone across eerie floating silt"),
            ("Namun baru saja senternya menyapu dasar lumpur beton, arus air mendadak berputar liar menarik kakinya terperosok masuk ke alun-alun bangunan batu tua!", "dramatic swirling water turbulence engulfing heavily weighted diver drifting off safety line"),
            ("Lebih gilanya lagi, tepat ketika ia berusaha melepaskan jepitan batu dari selang udaranya, suara dentang lonceng besi berat terdengar menggema membelah keheningan air!", "chilling underwater spectacle revealing looming mossy stone bell tower vibrating faintly in murky deep"),
            ("Selang komunikasi kabel di bahunya mendadak putus tersangkut besi tua hingga suara mandor di atas permukaan hilang total menjadi sunyi yang mematikan!", "panicked tight close-up inside diving helmet as oxygen bubbles trickle weakly past wide terrified eyes"),
            ("Alarm merah cadangan tangki darurat mulai berkedip di dalam visornya: Arman hanya punya waktu sisa udara maksimal enam menit sebelum paru-parunya menyerah!", "intense red dashboard reflection flashing inside dark underwater visor above trembling gauge needle"),
            ("Mengandalkan insting dingin dan ketenangan, ia mencabut pisau selam baja dari betis lalu mulai memotong paksa belitan kabel besi yang menjerat tangki punggungnya.", "gritty high-stakes action shot sawing rusted metal wire fiercely while dark silt clouds swirl"),
            ("Saat tali terakhir putus, dentang lonceng kedua justru menyemburkan pusaran gelembung besar dari dasar menara — pusaran arus keluar menuju lubang pembuangan aman!", "breathless dramatic escape riding massive rising column of silver bubbles upward out of ruins"),
            ("Ketika helmnya akhirnya muncul menembus permukaan air dan ditarik tim penyelamat ke perahu, pengukur oksigennya tercatat tinggal tersisa satu persen!", "exhausted gasping close-up breaking dark lake surface under bright rescue boat spotlights"),
            ("Sejak sore itu tidak ada lagi penyelam yang berani turun mendekati menara lonceng dasar waduk. Kalau nyawa tinggal enam menit di bawah air, apa masih bisa tenang?", "reflective gripping portrait sitting wrapped in emergency blanket staring silently at dark calm reservoir"),
        ],
    },
}


# Naskah Series Terkurasi (untuk mode fallback ketika AI tidak tersedia / quota habis)
SERIES_VAULT = {
    "aura_nol_kronik": {
        1: {
            "episode_title": "Kepala Kosong di Hari Pengukuran Aura",
            "premise": "Raka diremehkan saat hari pengukuran aura nasional, tapi mesin pengukur mendadak meledak tepat saat membaca kepalanya!",
            "part_summary": "Saat upacara pengukuran aura, semua murid dapat warna hebat sementara kepala Raka nol, namun mesin scanner malah meledak mengeluarkan peringatan hitam.",
            "open_loop": "Siapa gadis berjaket ungu yang muncul di gerbang dan memanggil Raka sebagai 'Subjek Nol'?",
            "cliffhanger": "Di balik asap mesin yang meledak, gadis berjaket ungu muncul dan berbisik: 'Akhirnya ketemu juga... lari sekarang sebelum mereka bunuh lu!'",
            "scenes": [
                ("Di hari pengukuran aura se-kota ini, nasib masa depan satu angkatan ditentukan oleh warna cahaya di atas kepala mereka.", "wide school auditorium shot filled with colorful glowing neon beams rising above cheering teenagers"),
                ("Sahabat gue, Bimo, dapet aura petir biru langka. Sementara ketua kelas nyombongin aura emasnya ke semua wartawan lokal.", "bright stage view showing proud students basking in dazzling blue and golden halos under spotlights"),
                ("Pas giliran nama gue — Raka — dipanggil ke panggung, satu aula langsung ketawa ngakak liat kepala gue yang beneran kosong melompong!", "humorous yet tense close-up standing isolated on bright stage with completely empty air overhead"),
                ("Guru pengawas sampe geleng-geleng kepala dan langsung nyap gue sebagai 'Nol Aura' pertama dalam lima puluh tahun terakhir.", "medium shot of stern teacher shaking head holding glowing clipboard while crowd snickers"),
                ("Gue udah siap jalan turun nanggung malu, tapi operator scanner tiba-tiba maksa gue nyoba helm pendeteksi level dalam sekali lagi.", "curious tense close-up sitting nervously beneath gleaming metallic sci-fi scanner helmet"),
                ("Begitu tombol scan ditekan... seluruh lampu di aula mendadak padam total dan jarum alat pengukur langsung berputar gila ke angka minus!", "dramatic dark auditorium panic as sparks erupt from digital machine and monitors flicker crimson"),
                ("Suara sirene darurat langsung meraung nyaring bersamaan sama munculnya tulisan merah raksasa di layar utama: 'PERINGATAN PROYEK NOL!'", "wide panicked hall shot bathed in rotating red alarm lights while students scramble toward exits"),
                ("Detik berikutnya kaca jendela di atap aula pecah berantakan, dan tiga sosok berjubah hitam melompat turun persis ngarah ke panggung gue!", "epic action shot as shattered ceiling glass rains down around three ominous black-cloaked pursuers"),
                ("Belum sempet gue gerak kabur, tangan dingin seseorang narik jaket gue dari balik tirai asap belakang panggung!", "fast over-the-shoulder grab pulling protagonist into smoky backstage corridor"),
                ("Seorang cewek berjaket ungu dengan belati cahaya biru menatap gue tajam: 'Lari sekarang, Raka! Mereka datang bukan buat nangkep... tapi buat ngabisin lu!' Lanjut Part 2?", "intense cliffhanger close-up of purple-jacketed girl gripping glowing cyan dagger amid smoke"),
            ],
        },
        2: {
            "episode_title": "Terowongan Rahasia di Bawah Gudang Sekolah",
            "premise": "Melanjutkan pengejaran dari aula, Vina membawa Raka kabur ke ruang bawah tanah dan mengungkap rahasia gelap kepala sekolah.",
            "part_summary": "Vina menyelamatkan Raka ke bunker rahasia di bawah sekolah dan membuktikan bahwa Pemilik Aura Nol pernah menghancurkan pasukan bayangan 20 tahun lalu.",
            "open_loop": "Kenapa foto ayah Raka terpampang di daftar buronan laboratorium sekolah?",
            "cliffhanger": "Saat pintu ruang arsip terbuka, orang yang berdiri di depannya sambil memegang pistol cahaya adalah Kepala Sekolah sendiri!",
            "scenes": [
                ("Belum sempet gue nanya siapa cewek berjaket ungu ini, tembakan laser hitam udah ngehancurin tiang panggung tepat di belakang kepala gue!", "explosive action opening shot dodging purple-black laser blasts inside smoky backstage corridor"),
                ("Cewek itu — namanya Vina — narik tangan gue lari menembus pintu besi gudang tua di sudut paling sepi belakang sekolah.", "dynamic tracking sprint down shadowy locker hallway turning sharply toward rusted storage door"),
                ("Anehnya, lantai kayu berdebu di tengah gudang ternyata bisa kebuka ke bawah ngebentuk tangga rahasia menuju bungker canggih!", "mysterious wide reveal of hidden glowing cybernetic staircase descending beneath dusty floorboards"),
                ("Begitu kami nutup paksa pintu jebakan dari dalem, napas gue baru berasa lega... tapi mata gue langsung melotot ngeliat isi ruangannya.", "atmospheric wide shot inside dark underground bunker lit by hovering blue holographic screens"),
                ("Di dinding kaca raksasa terpampang rekaman video dua puluh tahun lalu tentang seseorang ber-aura kosong yang ngalahin ratusan monster sendirian!", "dramatic medium close-up studying glowing holographic archive footage showing golden-black shockwave"),
                ("Vina jelasin kalau orang beraura kosong gak pernah lemah; energi kita sebenernya nyerep semua cahaya di sekitar makanya gak keliatan mata biasa!", "intense two-shot dialogue under glowing cyan monitor light as Vina explains urgently"),
                ("Jantung gue makin gak karuan pas Vina nunjukin arsip foto lama pemilik Aura Nol terdahulu yang hilang misterius dua belas tahun silam.", "tense over-the-shoulder focusing on glowing digital dossier file on dark glass desk"),
                ("Lutut gue mendadak lemes... pria di foto buronan tingkat S itu adalah BOKAP GUE SENDIRI yang katanya meninggal karena kecelakaan!", "emotional shocked close-up staring trembling at holographic portrait of long-lost father"),
                ("Belum sempet otak gue nyerna fakta gila itu, lampu ruang bunker berubah merah darah karena sistem deteksi mendeteksi penyusup di pintu masuk!", "high-alert red strobe lighting flashing across bunker pillars as metallic lock clicks open"),
                ("Pas pintu baja ruang arsip bergeser kebuka, yang berdiri di sana sambil nodongin pistol cahaya emas ternyata... Kepala Sekolah gue sendiri! Lanjut Part 3?", "chilling cliffhanger wide shot of tall principal in dark suit aiming glowing golden weapon"),
            ],
        },
        3: {
            "episode_title": "Pengkhianatan di Balik Meja Kepala Sekolah",
            "premise": "Terpojok di bunker, Raka dipaksa memilih menyerahkan kekuatan atau membangkitkan Aura Anti-Materi pertamanya!",
            "part_summary": "Kepala Sekolah mengaku menjebak ayah Raka dulu, memaksa Raka membangkitkan percikan pertama Aura Anti-Materi hitam-emas dan lolos ke atap sekolah.",
            "open_loop": "Apa maksud Kepala Sekolah bahwa gerbang langit bakal terbuka dalam hitungan jam?",
            "cliffhanger": "Tiba-tiba langit malam di atas atap sekolah terbelah dua membentuk pusaran hitam, dan suara berat memanggil nama Raka!",
            "scenes": [
                ("Kepala sekolah gue — Pak Wardana — berdiri tenang di ambang pintu bunker sambil muter monokel emas di matanya yang dingin.", "tense standoff framing inside red-lit bunker as tall principal steps calmly through doorway"),
                ("Vina langsung loncat ke depan masang kuda-kuda dengan belati birunya, tapi satu jentikan jari Pak Wardana bikin tubuh Vina terpental nempel ke dinding!", "dramatic action blast slamming purple-jacketed girl backwards against glowing wall"),
                ("Dengan nada santai yang bikin merinding, beliau ngaku kalau dialah yang nyerahin ayah gue ke Dewan Bayangan dua belas tahun lalu.", "villain monologue close-up under dramatic shadows highlighting cold smirk on principal face"),
                ("Emosi gue langsung meledak sampai ubun-ubun! Gak peduli kepala gue selama ini dianggap nol, gue maju nekat nyerang dia kosong tangan!", "determined sprint forward through dim bunker room with clenched fists"),
                ("Pak Wardana cuma senyum tipis dan ngelepasin gelombang aura emas raksasa buat melumpuhin gue dalam satu detik...", "explosive golden shockwave surging across chamber directly toward protagonist"),
                ("Tapi persis sebelum cahaya emas itu nyentuh dada gue, tiba-tiba seluruh lampu di ruangan tersedot gelap ke dalam telapak tangan gue!", "epic visual reversal: bright golden beam being devoured by swirling black sphere around hands"),
                ("Kedua mata gue menyala terang warna emas-hitam, dan gelombang kejut anti-materi pertama gue sukses ngebelah lantai bunker jadi jalan keluar!", "low-angle power awakening shot unleashing violent black-gold blast shattering bunker ceiling"),
                ("Gue langsung gendong Vina yang lemes dan lari manjat ke arah atap gedung sekolah buat ngindari kepungan pasukan penjaga.", "urgent rooftop climb emerging into chilly windy night air under glowing moon"),
                ("Pak Wardana muncul dari balik tangga atap sambil ketawa keras: 'Bagus Raka! Kebangkitan lu justru ngebuka kunci terakhir yang gue tunggu!'", "menacing rooftop silhouette laughing hysterically under purple clouds"),
                ("Detik itu juga langit tepat di atas kepala kami terbelah dua kayak layar robek, dan bayangan raksasa memanggil: 'SERAHKAN AURA NOL!' Lanjut Part 4?", "colossal cliffhanger wide shot of dimensional sky rift opening with monstrous glowing eyes above school roof"),
            ],
        },
        4: {
            "episode_title": "Duel di Gerbang Langit & Pilihan Mustahil",
            "premise": "Makhluk raksasa dari celah langit mulai menyedot energi seluruh kota sementara Vina terluka dan Raka harus menguasai kekuatannya.",
            "part_summary": "Raka nekat menyatukan aura biru milik Vina dengan Aura Anti-Materi miliknya untuk menutup celah langit sementara, namun sosok bertopeng muncul membawa bokapnya.",
            "open_loop": "Apakah ayah Raka sudah berubah memihak musuh?",
            "cliffhanger": "Di pinggir portal yang hampir tertutup, keluar ksatria berarmor hitam yang buka topengnya... wajahnya PERSIS wajah ayah Raka, dan matanya merah!",
            "scenes": [
                ("Celah hitam di langit malam di atas atap sekolah terus melebar dan mulai nyedot listrik serta warna aura warga satu kota!", "epic disaster wide shot of dark swirling sky vortex pulling neon light streams from city skyline"),
                ("Vina yang baru siuman nyoba berdiri walau bahunya luka parah: 'Raka! Satu-satunya cara nutup gerbang itu, lu harus lepasi batasan anti-materi lu!'", "intense close-up on stormy wind-swept rooftop as Vina grips wounded shoulder looking urgent"),
                ("Masalahnya tiap gue nyoba ngeluarin tenaga penuh, jantung gue berasa kebakar kayak mau meledak karena tubuh gue belom biasa!", "struggling medium shot dropping to one knee as crackling black-gold sparks surge wildly"),
                ("Pak Wardana terus ngirim serangan pedang cahaya dari jarak jauh biar gue gak sempet fokus ngarahin tenaga ke langit!", "fast rooftop action dodging golden energy slashes across cracked concrete roof"),
                ("Gak ada pilihan lain! Vina nekat naruh kedua tangannya di punggung gue buat nyalurin seluruh sisa aura birunya langsung ke badan gue!", "emotional teamwork shot glowing bright cyan and gold swirling dramatically around both heroes"),
                ("Kekuatan kami berdua meledak nyatu jadi pilar cahaya raksasa yang nembus langsung ke tengah pusaran hitam di langit!", "spectacular low-angle vertical beam blasting skyward from school roof into purple vortex"),
                ("Pak Wardana menjerit kaget terlempar ke belakang waktu celah dimensi mulai nutup perlahan disapu gelombang cahaya kami!", "dramatic villain defeat shot blown off feet as blinding light overwhelms dark clouds"),
                ("Tapi tepat di detik terakhir sebelum celah itu ketutup rapat, sebuah pedang hitam raksasa nyangkut menahan pintu dimensi dari dalem!", "suspenseful macro shot of massive black blade wedged inside shrinking cosmic portal"),
                ("Dari kabut hitam portal itu keluar seorang ksatria berarmor gelap yang jalannya bikin seluruh atap sekolah bergetar hebat!", "menacing armored dark knight stepping silently out of dying vortex amid purple sparks"),
                ("Pas helm armornya pelan-pelan kebuka... napas gue langsung putus! Wajah di balik topeng itu adalah AYAH GUE SENDIRI dengan mata merah menyala! Lanjut Part 5?", "jaw-dropping cliffhanger close-up revealing corrupted red-eyed father smiling coldly"),
            ],
        },
        5: {
            "episode_title": "Pertarungan Terakhir & Rahasia Dunia Terbalik",
            "premise": "Klimaks Season 1! Raka berhadapan langsung dengan ayahnya yang dikendalikan dan mengungkap kebenaran terbesar di dunia aura.",
            "part_summary": "Raka mematahkan kendali kutukan pada ayahnya dengan mengorbankan segel anti-materi, menyelamatkan kota namun membuka pintu menuju Dunia Terbalik.",
            "open_loop": "Kota selamat, tapi gerbang menuju Benua Terlarang baru saja terbuka untuk Season berikutnya.",
            "cliffhanger": "Ayah Raka tersenyum bangga sebelum menghilang ke kabut: 'Sekarang lu siap tahu siapa musuh sebenarnya di Dunia Terbalik!'",
            "scenes": [
                ("Gila! Gue mematung beku ngeliat wajah ayah gue sendiri berdiri di hadapan gue dalam armor hitam terkutuk dengan mata merah menyala!", "heartbreaking close-up staring at corrupted armored father under flickering stormy moonlight"),
                ("Di sebelah gue, Vina teriak panik ngingetin kalau kesadaran bokap gue ternyata lagi dikendaliin kristal merah yang tertanam pas di tengah dadanya!", "urgent over-the-shoulder spotting pulsing red crystal embedded in dark knight chestplate"),
                ("Setiap tebasan pedang gelapnya bikin atap beton gedung retak dalem, tapi gue sadar gak mungkin ngelawan ayah gue sendiri pake kebencian!", "intense clash dodging heavy dark sword swing creating huge concrete sparks"),
                ("Pas beliau ngangkat pedang tinggi-tinggi buat pukulan terakhir ke arah gue, gue malah nekat buang pertahanan dan maju meluk dadanya kuat-kuat!", "shocking emotional climax diving directly into opponent embrace instead of dodging"),
                ("Tiba-tiba seluruh aura anti-materi hitam-emas di tubuh gue langsung nyerep paksa energi kutukan dari kristal merah beracun di dadanya!", "blinding golden-black energy wave enveloping both figures as dark armor fractures"),
                ("Suara jeritan kutukan menggema membelah langit malam... sebelum kristal merah itu hancur berkeping-keping jadi debu cahaya putih terang!", "spectacular crystal shatter close-up illuminating relieved faces under clearing starry sky"),
                ("Seluruh armor hitam yang membelenggunya pelan-pelan luntur ke udara... dan mata ayah gue balik jernih lagi sambil tersenyum lemah di pelukan gue.", "touching emotional father-son reunion under calm night stars on ruined school roof"),
                ("Warga satu kota di bawah atap sekolah langsung bersorak haru ngeliat langit malam kembali bersih bertabur bintang terang.", "sweeping city wide view bursting with relieved cheers and gentle glowing city lights"),
                ("Di bawah sinar rembulan, ayah gue megang bahu gue pelan: 'Ini baru awal, Nak. Dewan Bayangan di Benua Terlarang baru aja nyadar keberadaan lu.'", "serious prophetic close-up handing glowing golden compass relic into son hand"),
                ("Sementara di atas kepala gue sekarang bersinar tanda baru berbentuk mahkota emas-hitam! Menurut kalian, gimana kelanjutan petualangan Raka di Dunia Terbalik? Tulis di komentar!", "epic season finale shot standing heroically with Vina looking out toward horizon sunrise"),
            ],
        },
    }
}


class ScriptwriterAgent:
    """Karyawan AI: Head Screenwriter (Naskah 1-2 Menit + Konsep Visual + Series Ber-Part)"""

    def __init__(self, llm_client: LLMClient = None):
        self.role = "Head Screenwriter"
        self.llm = llm_client or LLMClient()

    def _format_scenes(self, raw_scenes: list, char_sheet: str, style_desc: str) -> list:
        formatted = []
        for idx, item in enumerate(raw_scenes, start=1):
            extra = {}
            if isinstance(item, tuple):
                vo, vp = item
                sid = idx
            else:
                sid = int(item.get("scene_id", idx))
                vo = str(item.get("voiceover", "")).strip()
                vp = str(item.get("visual_prompt", "")).strip()
                if item.get("tone"):
                    extra["tone"] = str(item["tone"]).strip().lower()
                if item.get("context_shift") is not None:
                    extra["context_shift"] = bool(item["context_shift"])

            clean_vp = vp
            lead_name = char_sheet.split(",")[0].strip().lower()
            if lead_name and lead_name not in clean_vp.lower():
                clean_vp = f"{char_sheet}, {clean_vp}"

            full_prompt = f"{clean_vp}, {style_desc}, vertical 9:16 portrait video, cinematic motion"
            scene_dict = {
                "scene_id": sid,
                "voiceover": vo,
                "visual_prompt": full_prompt,
            }
            scene_dict.update(extra)
            formatted.append(scene_dict)
        return formatted

    def write_standalone_script(self, idea: dict, sent_titles: list = None, allow_ai: bool = True) -> dict:
        """Membuat 1 naskah standalone lengkap berdurasi 1:20 - 1:50 (Dual-Scope: POV 'Gue' atau Narator Orang Ketiga)."""
        idea_id = idea["id"]
        title = idea["title"]
        niche = idea["niche"]
        premise = idea["premise"]
        story_format = idea.get("format", STANDALONE_FORMAT_POV)
        voice_preset = idea.get("default_voice", "male_narrator" if story_format == STANDALONE_FORMAT_NARRATOR else "male_energetic")
        style_desc = idea.get("visual_style", "3D Pixar-style animated short film, dramatic lighting")
        visual_concept = idea.get("visual_concept", "")
        avoid_ctx = ", ".join((sent_titles or [])[-15:])
        is_narrator = story_format == STANDALONE_FORMAT_NARRATOR

        if allow_ai:
            pov_rule = (
                "1. Durasi target WAJIB 1:20 sampai 1:50 (tepat 10 sampai 12 adegan, masing-masing 'voiceover' 18-24 kata Bahasa Indonesia sudut pandang ORANG KETIGA / NARATOR SINEMATIK: sebut nama tokoh + kata ganti 'ia'/'dia'/'mereka'; DILARANG KERAS memakai kata 'gue' atau 'lu' di narasi cerita!) — total 205-235 kata.\n"
                if is_narrator
                else "1. Durasi target WAJIB 1:20 sampai 1:50 (tepat 10 sampai 12 adegan, masing-masing 'voiceover' 18-24 kata Bahasa Indonesia santai POV orang pertama 'gue'/'lu'/'tiba-tiba') — total 205-235 kata.\n"
            )
            prompt = (
                f"Buat 1 NASKAH SHORT MOVIE berdurasi tepat 1:20 sampai 1:50 (80-110 detik) yang SANGAT SERU, "
                f"emosional/tegang/menyentuh, dan punya HOOK KUAT untuk YouTube Shorts / TikTok.\n"
                f"Format Penceritaan: {'NARATOR ORANG KETIGA (Menceritakan Kisah Seseorang)' if is_narrator else 'POV ORANG PERTAMA (Gue)'}\n"
                f"Tema: {title} ({niche}) — {premise}\n"
                + (f"Hindari meniru cerita lama ini: {avoid_ctx}\n" if avoid_ctx else "")
                + (f"Topik custom user: {idea.get('custom_topic')}\n" if idea.get("is_custom") else "")
                + "Aturan KETAT kualitas tinggi & intonasi voiceover:\n"
                + pov_rule
                + "2. Tulis kalimat natural enak dibaca narator manusia: pakai tanda baca koma pembatas frasa, elipsis ('...') sebelum fakta/twist mengejutkan agar ada jeda suspens, serta tandai 'tone' adegan (hook/narration/suspense/action/twist/emotional/closing) dan 'context_shift' (true jika ganti waktu/tempat/konteks).\n"
                "3. Adegan 1 WAJIB 'hook_3s': kalimat pembuka ekstrem/mengejutkan yang bikin orang berhenti scroll dalam 3 detik pertama (jangan basa-basi!).\n"
                "4. Sertakan 'visual_concept' (1-2 kalimat Bahasa Indonesia menjelaskan arah visual/palet warna/gaya video yang harus dibuat user di AI video generator).\n"
                "5. Sertakan 'character_sheet' (Bahasa Inggris, deskripsi konsisten karakter utama).\n"
                "6. Setiap adegan punya 'visual_prompt' BAHASA INGGRIS detail (camera angle, action, lighting, setting) siap copy-paste ke Kling/Veo/Runway.\n"
                "Kembalikan HANYA JSON object:\n"
                "{\"title\":\"...\",\"premise\":\"...\",\"hook_3s\":\"...\",\"visual_concept\":\"...\",\"character_sheet\":\"...\","
                "\"scenes\":[{\"scene_id\":1,\"tone\":\"hook\",\"context_shift\":false,\"voiceover\":\"...\",\"visual_prompt\":\"...\"}]}"
            )
            ai_res = self.llm.call_json(prompt)
            if ai_res and isinstance(ai_res.get("scenes"), list) and len(ai_res["scenes"]) >= 9:
                char_sheet = str(ai_res.get("character_sheet") or "an expressive Indonesian protagonist").strip()
                scenes = self._format_scenes(ai_res["scenes"][:12], char_sheet, style_desc)
                final_title = str(ai_res.get("title") or title).strip()
                print(f"   ✅ Naskah Standalone AI selesai: '{final_title}' ({len(scenes)} adegan, {story_format})", flush=True)
                return {
                    "idea_id": idea_id,
                    "story_format": story_format,
                    "title": final_title,
                    "niche": niche,
                    "premise": str(ai_res.get("premise") or premise).strip(),
                    "hook_3s": str(ai_res.get("hook_3s") or scenes[0]["voiceover"]).strip(),
                    "visual_concept": str(ai_res.get("visual_concept") or visual_concept).strip(),
                    "voice_preset": voice_preset,
                    "character_sheet": char_sheet,
                    "scenes": scenes,
                    "is_series": False,
                    "source": "AI",
                }

        vault_entry = CURATED_STORY_VAULT.get(idea_id)
        if vault_entry:
            char_sheet = vault_entry["character_sheet"]
            scenes = self._format_scenes(vault_entry["scenes"], char_sheet, style_desc)
            print(f"   ℹ️ Memakai naskah terkurasi (1-2m, {story_format}): '{title}' ({len(scenes)} adegan)", flush=True)
            return {
                "idea_id": idea_id,
                "story_format": story_format,
                "title": title,
                "niche": niche,
                "premise": premise,
                "hook_3s": vault_entry["hook_3s"],
                "visual_concept": vault_entry["visual_concept"],
                "voice_preset": voice_preset,
                "character_sheet": char_sheet,
                "scenes": scenes,
                "is_series": False,
                "source": "Vault",
            }

        # Fallback custom topic 10 adegan (~75-85 detik) sesuai format (Narator vs POV)
        topic_clean = idea.get("custom_topic") or title
        if is_narrator:
            char_sheet = "Arif, a calm 32-year-old Indonesian investigator wearing a weathered dark trench coat"
            beats = [
                (f"Tak ada satu pun warga yang percaya ketika Arif melaporkan kejadian gila soal {topic_clean} tengah malam itu!", "moody cinematic wide shot under pouring rain outside quiet small-town station"),
                (f"Selama bertahun-tahun Arif bekerja sendirian tanpa mengenal takut, namun fenomena {topic_clean} kali ini benar-benar di luar nalar!", "intense close-up illuminating weathered face with warm flashlight beam in fog"),
                (f"Di balik catatan lama yang tersembunyi di ruang arsip kota, ia menemukan pola misterius yang menghubungkan {topic_clean} dengan peristiwa tiga dekade silam.", "suspenseful desk close-up examining dusty archive documents with yellow lamp light"),
                ("Namun baru saja ia mencatat koordinat lokasi terbaru, seluruh lampu gedung mendadak padam meninggalkan ruangan dalam kegelapan pekat!", "dramatic sudden blackout framing glowing lantern sparks inside shadowy archive room"),
                ("Suara langkah kaki berat terdengar berderak pelan dari ujung koridor batu sebelum pintu besi di belakangnya terbanting terkunci rapat!", "chilling over-the-shoulder stare down dark stone corridor bathed in faint cold moonlight"),
                ("Dengan napas tertahan, Arif merogoh senter darurat lalu menyorot ke sudut ruangan yang selama ini tertutup tirai beludru tua.", "tense low-angle reveal sweeping dusty red curtain aside into hidden compartment"),
                (f"Ternyata sosok yang selama ini mengendalikan rahasia {topic_clean} bukanlah orang asing, melainkan rekan kerjanya sendiri yang dikira sudah menghilang!", "shocked dramatic two-shot illuminating stunned traitor silhouette framed in silver mist"),
                ("Tanpa ragu Arif melompat merebut berkas bukti asli sebelum lawan sempat melepaskan pemicu alarm penghancur ruangan.", "dynamic high-stakes action dive across wooden table amid flying papers"),
                ("Satu cahaya suar terang berhasil menembus jendela atas tepat saat tim penyelamat mendobrak masuk menyingkirkan ancaman besar tersebut.", "epic bright dawn beam shattering stormy darkness across courtyard"),
                ("Keesokan paginya misteri itu akhirnya terungkap tuntas. Menurut kalian, kalau berada di posisi Arif malam itu, masih berani mengungkap kebenaran?", "reflective sunlit closing portrait looking calmly along peaceful morning boulevard"),
            ]
        else:
            char_sheet = "Raka, an Indonesian teenager wearing a modern casual hoodie"
            beats = [
                (f"Kejadian ini beneran di luar akal sehat... semua orang biasa aja, tapi gue kena kutukan {topic_clean}!", "medium close-up staring utterly shocked at bedroom mirror while strange energy shimmers"),
                (f"Awalnya gue kira cuma efek ngantuk semalam, tapi begitu keluar kamar, keanehan {topic_clean} beneran ngikutin ke mana-mana!", "nervous wide hallway walk looking cautiously over shoulder under morning sunlight"),
                ("Pas nyampe di depan sekolah, temen-temen gue langsung berhenti jalan sambil bisik-bisik ngeliat hal gila yang kejadian di sekitar gue.", "crowded school courtyard as startled classmates point and whisper urgently"),
                ("Ketua geng paling sombong malah ngerekam pake HP sambil ketawa ngejek di depan satu lapangan!", "arrogant bully holding up smartphone laughing loudly while mocking protagonist"),
                ("Gue cuma bisa ngepalin tangan nahan emosi, gak sadar kalau bahaya sebenernya baru aja mulai muncul dari langit.", "tight emotional close-up clenching fist beneath darkening dramatic shadow"),
                ("Menit berikutnya seluruh alarm gedung bunyi nyaring dan angin kenceng mendadak muter narik debu ke tengah lapangan!", "chaotic wide shot as emergency lights strobe red and gusty wind scatters papers everywhere"),
                ("Semua orang lari tunggang-langgang panik nyari selamat pas pusaran gelap gede banget kebentuk persis di depan gerbang.", "panicked crowd fleeing toward school building away from ominous glowing vortex"),
                (f"Anehnya, pas gue maju selangkah, cuma efek dari {topic_clean} di badan gue yang malah sanggup nahan energi gila itu!", "heroic over-the-shoulder stepping bravely toward swirling vortex as glowing barrier forms"),
                ("Satu ledakan cahaya terang langsung nyapu bersih seluruh pusaran tadi dalam hitungan detik sampai langit cerah lagi!", "epic low-angle light explosion clearing storm clouds into crisp warm golden sunlight"),
                ("Sekarang semua yang barusan ketawain cuma bisa melongo diam gak berkutik. Menurut lu, kejadian kayak gini berkah atau malah musibah?", "confident cool front medium shot while stunned classmates stare in awe"),
            ]
        scenes = self._format_scenes(beats, char_sheet, style_desc)
        return {
            "idea_id": idea_id,
            "story_format": story_format,
            "title": title,
            "niche": niche,
            "premise": premise,
            "hook_3s": scenes[0]["voiceover"],
            "visual_concept": visual_concept or f"Konsep short movie 9:16 tentang {topic_clean} dengan hook cepat & klimaks terang.",
            "voice_preset": voice_preset,
            "character_sheet": char_sheet,
            "scenes": scenes,
            "is_series": False,
            "source": "Fallback",
        }

    def write_series_script(self, series_state: dict, series_format: str = "per_part", allow_ai: bool = True) -> dict:
        """Membuat 1 Naskah SERIAL berdurasi 1-2 menit dengan teknik psikologi penonton (Zeigarnik Open Loop & Cliffhanger)."""
        series_id = series_state.get("series_id", "aura_nol_kronik")
        title = series_state.get("title", "Serial AI Studio")
        niche = series_state.get("niche", "Serial Fantasi Misteri")
        part_num = int(series_state.get("current_part", 1))
        total_parts = int(series_state.get("total_planned_parts", 5))
        char_bible = series_state.get("character_bible", "")
        style_desc = series_state.get("visual_style", "3D Pixar-meets-anime cinematic lighting")
        summary = series_state.get("story_summary", "")
        last_cliff = series_state.get("last_cliffhanger", "")
        open_loops = series_state.get("open_loops", [])

        is_full_arc = series_format == "full_arc"

        if allow_ai:
            if is_full_arc:
                arc_instruction = (
                    f"Buat naskah SERIAL PANJANG UTUH berdurasi 1:35 sampai 1:55 (tepat 12-13 adegan, total 220-245 kata) untuk '{title}' dari awal sampai puncak klimaks season!\n"
                    f"Wajib terasa seperti mini-movie lengkap dengan 3 babak, plot twist berlapis, dan penutup epik."
                )
            else:
                continuity = (
                    f"Ini adalah PART {part_num} dari {total_parts}.\n"
                    f"Ringkasan Part sebelumnya:\n{summary}\n"
                    f"Cliffhanger terakhir Part {part_num - 1}: {last_cliff}\n"
                    f"Misteri menggantung (Open Loops): {open_loops}\n"
                    "Adegan 1 WAJIB langsung menyambung detik terakhir cliffhanger Part sebelumnya dengan micro-recap super cepat!"
                    if part_num > 1 and summary
                    else f"Ini adalah PART 1 dari {total_parts} (Pembuka Serial). Perkenalkan tokoh utama, bangun dunia uniknya, lempar konflik mendadak, dan akhiri dengan cliffhanger menggantung!"
                )
                arc_instruction = (
                    f"Buat NASKAH SERIAL PART {part_num} berdurasi tepat 1:20 sampai 1:50 (tepat 10 sampai 12 adegan, total 205-235 kata).\n"
                    f"{continuity}\n"
                    "TERAPKAN PSIKOLOGI PENONTON (Zeigarnik Effect):\n"
                    "- Jawab sedikit rasa penasaran dari part lalu, TAPI sebelum selesai langsung buka misteri lebih besar ('open_loop') di pertengahan!\n"
                    "- Adegan terakhir WAJIB dipotong tepat di puncak ketegangan / pengungkapan separuh wajah/rahasia ('cliffhanger') + tutup 'Lanjut Part X?'!"
                )

            prompt = (
                f"{arc_instruction}\n"
                f"Judul Serial: {title} ({niche})\n"
                f"Story Bible Karakter Tetap: {char_bible}\n\n"
                "Aturan format & intonasi voiceover:\n"
                "1. Bahasa Indonesia POV orang pertama ('gue', 'lu', 'tiba-tiba'), emosional & penuh ketegangan, 18-24 kata per adegan dengan tanda baca alami ('...', koma pengantar, kutipan dialog) + field 'tone' & 'context_shift'.\n"
                "2. Sertakan 'episode_title', 'hook_3s', 'visual_concept', 'psychology_note' (kenapa penonton bakal ketagihan nunggu lanjutannya), 'part_summary', 'open_loop', dan 'cliffhanger'.\n"
                "3. Setiap adegan punya 'visual_prompt' BAHASA INGGRIS detail konsisten Story Bible.\n"
                "Kembalikan HANYA JSON object:\n"
                "{\"episode_title\":\"...\",\"premise\":\"...\",\"hook_3s\":\"...\",\"visual_concept\":\"...\","
                "\"psychology_note\":\"...\",\"part_summary\":\"...\",\"open_loop\":\"...\",\"cliffhanger\":\"...\","
                "\"scenes\":[{\"scene_id\":1,\"tone\":\"hook\",\"context_shift\":false,\"voiceover\":\"...\",\"visual_prompt\":\"...\"}]}"
            )
            ai_res = self.llm.call_json(prompt)
            if ai_res and isinstance(ai_res.get("scenes"), list) and len(ai_res["scenes"]) >= 9:
                ep_title = str(ai_res.get("episode_title") or f"Part {part_num}").strip()
                scenes = self._format_scenes(ai_res["scenes"][:16], char_bible.split(";")[0], style_desc)
                full_title = f"{title} — {ep_title}" if is_full_arc else f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"
                print(f"   ✅ Naskah Series AI selesai: '{full_title}' ({len(scenes)} adegan)", flush=True)
                return {
                    "idea_id": f"{series_id}_part_{part_num}",
                    "series_id": series_id,
                    "title": full_title,
                    "episode_title": ep_title,
                    "part_number": part_num,
                    "total_parts": total_parts,
                    "series_format": series_format,
                    "niche": niche,
                    "premise": str(ai_res.get("premise") or ep_title).strip(),
                    "hook_3s": str(ai_res.get("hook_3s") or scenes[0]["voiceover"]).strip(),
                    "visual_concept": str(ai_res.get("visual_concept") or f"Konsisten karakter ({char_bible}); palet serial sinematik 9:16.").strip(),
                    "psychology_note": str(ai_res.get("psychology_note") or "Memakai Zeigarnik Open Loop & cliffhanger ekstrem di detik akhir.").strip(),
                    "part_summary": str(ai_res.get("part_summary") or ai_res.get("premise") or "").strip(),
                    "open_loop": str(ai_res.get("open_loop") or "").strip(),
                    "cliffhanger": str(ai_res.get("cliffhanger") or scenes[-1]["voiceover"]).strip(),
                    "voice_preset": series_state.get("default_voice", "male_energetic"),
                    "character_sheet": char_bible.split(";")[0],
                    "scenes": scenes,
                    "is_series": True,
                    "source": "AI",
                }

        # Fallback Series Terkurasi Penuh
        lead_char = char_bible.split(";")[0].strip() if char_bible else "protagonist"
        arc_data = SERIES_VAULT.get(series_id, {}).get(part_num)
        if arc_data and not is_full_arc:
            ep_title = arc_data["episode_title"]
            scenes = self._format_scenes(arc_data["scenes"], lead_char, style_desc)
            full_title = f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"
            return {
                "idea_id": f"{series_id}_part_{part_num}",
                "series_id": series_id,
                "title": full_title,
                "episode_title": ep_title,
                "part_number": part_num,
                "total_parts": total_parts,
                "series_format": "per_part",
                "niche": niche,
                "premise": arc_data["premise"],
                "hook_3s": scenes[0]["voiceover"],
                "visual_concept": f"Konsistensi visual Serial '{title}' ({char_bible}); ketegangan naik tiap part dengan simbol aura/petunjuk misteri.",
                "psychology_note": f"Open Loop: {arc_data['open_loop']} | Dipotong tepat di cliffhanger ekstrem.",
                "part_summary": arc_data["part_summary"],
                "open_loop": arc_data["open_loop"],
                "cliffhanger": arc_data["cliffhanger"],
                "voice_preset": series_state.get("default_voice", "male_energetic"),
                "character_sheet": lead_char,
                "scenes": scenes,
                "is_series": True,
                "source": "Vault",
            }

        # Fallback generik berseri (untuk full_arc atau serial katalog ke-2/3 bila AI gagal)
        ep_title = f"Babak {part_num}: Rahasia di Balik Pintu" if not is_full_arc else f"{title} (Edisi Lengkap)"
        cliff_hook = last_cliff or "sosok misterius berdiri di ujung lorong gelap"
        beats = [
            (f"Melanjutkan detik barusan waktu {cliff_hook[:60]}... situasi di sekitar gue mendadak berubah drastis gak terkendali!", "dramatic tense continuation shot right after shocking event amid swirling fog"),
            ("Jantung gue berdetak makin kenceng karena sadar ternyata sejak awal gue udah dijebak masuk ke permainan rahasia yang jauh lebih besar!", "tight sweaty close-up glancing nervously toward flickering red corridor exit"),
            ("Di sebelah gue, sekutu yang baru muncul ngasih satu petunjuk kertas usang sambil bisik supaya gue gak percaya siapa pun malam ini.", "over-the-shoulder whispering secret note into protagonist palm under dim streetlight"),
            ("Pas kami nyoba nyelinap ngelewatin pos penjagaan, tiba-tiba seluruh layar pengawas gedung nyala merah terang nunjukin wajah kami berdua!", "high-alert corridor scene as security monitors flash bright red alarm photos"),
            ("Gak ada jalan mundur! Kami berdua langsung lari ngebut menembus hujan deras menuju gedung arsip lama sebelum gerbang dikunci mati!", "fast tracking sprint through rain-drenched courtyard splashed with neon reflections"),
            ("Begitu berhasil ngebuka pintu brankas berdebu di dalem ruang arsip, gue nemuin fakta gila tentang asal-usul kekuatan aneh ini!", "moody flashlight beam illuminating hidden secret files scattered on dusty metal table"),
            ("Ternyata orang yang paling dekat sama gue selama beberapa bulan terakhir ini... diem-diem bekerja langsung di bawah kendali musuh utama!", "shocked reaction dropping folder onto floor in disbelief beneath dramatic rim light"),
            ("Belum sempet gue mutusin langkah selanjutnya, suara langkah sepatu berat terdengar berhenti tepat di depan pintu keluar ruang arsip.", "suspenseful macro focus on heavy shadow visible beneath cracked wooden door gap"),
            ("Gue cuma ngasih kode ke temen gue buat siap-siap bertahan pas gagang pintu besi perlahan mulai diputar paksa dari luar!", "tense defensive stance raising faint glowing energy shield toward doorway"),
            (f"Begitu pintu kebanting kebuka... orang yang berdiri di ambang pintu dengan senyum dingin ternyata orang yang paling gak pernah gue duga! Lanjut Part {part_num + 1}?", "extreme cliffhanger wide shot silhouetting shocking traitor figure at doorway amid mist"),
        ]
        scenes = self._format_scenes(beats, lead_char, style_desc)
        full_title = f"{title} — Full Story" if is_full_arc else f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"
        return {
            "idea_id": f"{series_id}_part_{part_num}",
            "series_id": series_id,
            "title": full_title,
            "episode_title": ep_title,
            "part_number": part_num,
            "total_parts": total_parts,
            "series_format": series_format,
            "niche": niche,
            "premise": f"Lanjutan penuh misteri dan ketegangan serial {title}.",
            "hook_3s": scenes[0]["voiceover"],
            "visual_concept": f"Konsistensi karakter ({char_bible}); suasana misteri tegang dengan transisi cepat.",
            "psychology_note": "Memanfaatkan rasa penasaran pengkhianatan (Open Loop) dan memotong tepat saat kemunculan tokoh kejutan.",
            "part_summary": f"Tokoh utama menemukan konspirasi orang terdekat setelah {cliff_hook[:40]} dan terpojok di ruang arsip.",
            "open_loop": "Siapa dalang di balik pengkhianatan dan pintu ruang arsip?",
            "cliffhanger": scenes[-1]["voiceover"],
            "voice_preset": series_state.get("default_voice", "male_energetic"),
            "character_sheet": lead_char,
            "scenes": scenes,
            "is_series": True,
            "source": "Fallback",
        }
