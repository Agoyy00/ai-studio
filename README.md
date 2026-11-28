# AI Script, QA & Voice Studio

Studio otomatis untuk memproduksi **3 paket naskah cerita pendek berdurasi 1:20–1:50** (**2 Naskah Standalone Dual-Format + 1 Naskah Series ber-Part / Full Arc**) lengkap dengan **Script QA**, **Hook 3 Detik**, **Konsep Visual**, **Prompt AI Video siap tap-copy**, dan **Audio Voiceover MP3 berintonasi dinamis & jeda konteks**, dikirim langsung ke **Telegram**.

## ✨ Fitur Utama
- **Paket 2 Standalone (2 Arah Berbeda) + 1 Series (Total 3 Naskah/Batch):**
  - **Standalone Arah 1 — POV Orang Pertama (`"Gue"`):** Gaya cepat & relatable (*Misteri Sci-Fi, Komedi Absurd, Plot Twist*) dengan pelacakan anti-duplikat permanen & auto-ideation AI bila stok bank konsep habis.
  - **Standalone Arah 2 — Narator Orang Ketiga (`"Nyeritain Seseorang"`):** Gaya narator sinematik dengan latar dunia lebih luas (*Thriller Psikologis, Survival Laut/Waduk, Drama Karma, Misteri Profesi & Sejarah*) plus auto-generate konsep baru tanpa mengulang judul lama.
  - **1 Naskah Series** (~1:20–1:50): Bisa dikirim **ber-Part bersambung** setiap 2 hari (`Part 1 -> Part 2 -> ...`) memakai teknik psikologi *Zeigarnik Open Loop & Cliffhanger*, atau **panjang utuh sekaligus** (`full_arc`). Setelah seluruh serial katalog tamat, sistem otomatis menciptakan Season baru tanpa berputar ke Season 1.
- **Blueprint Sutradara 3D 5 Lapisan, Peta Objektif Cerita & Sinematografi Terukur (`Script-as-Director`):** Setiap naskah kini wajib memiliki **Peta Cerita (`story_blueprint`)** (*Objektif Utama, Pertanyaan Misteri Inti, serta Alur Kausal 4 Babak: Hook -> Investigasi -> Klimaks -> Resolusi*) yang ditampilkan di bagian atas dokumen Telegram & Markdown, plus **Preset Mood** & aturan warna **60-30-10**, kecerahan aman layar HP 50% (`Ambient 18%–25%` malam / `65%–75%` siang, `Key Light 65%–75%` sudut `45°–60°`, `Rim Light 80%–90%`, `Bloom ≤25%`), rasio bayangan `2:1`/`4:1`, roughness material PBR (`kain 0.85–0.95`, `kulit 0.65–0.75`, `dinding 0.70–0.85`, `lantai 0.30–0.45`), `DoF 25%–40%` Close-Up, zona aman subtitle `68%–72%`, `[CUE]`/`[EXPR]` inline standar, pose 3/4 `15°–25°`, transisi `80% Hard Cut / 20% Zoom Punch`, serta **SFX Beat** tersinkron latar genre & timestamp asli MP3.
- **Agent Script QA — 4 Hard Gates (`agents/script_qa.py`):** Menilai setiap naskah (30 Bahasa + 30 Objektif, Alur Kausal, Hook & Durasi + 25 Sinematografi Visual + 15 Director Acting & Metrik Terukur, minimum lolos **`85/100`** + auto-rewrite maks 2 kali):
  1. **Hard Gate #1 (Bahasa & Anti-Gibberish):** Nol kata ngawur/typo/bocor bahasa asing, konsisten POV vs Narator.
  2. **Hard Gate #2 (Kebersihan TTS):** Normalisasi otomatis singkatan (`yg`, `dgn`, `tdk`, `gak`, `bgt`) dan membersihkan tag `[...]` sebelum Edge-TTS (`VoiceoverAgent`).
  3. **Hard Gate #3 (Prompt Sinematik 4 Elemen + Terukur):** 100% Bahasa Inggris (`[Character Sheet + Pose 3/4 15–25°] + [Shot, Angle & Lens Bervariasi] + [Key/Rim Light & Bayangan 2:1/4:1] + [Roughness Material & Kedalaman]`), tanpa sudut kamera kembar berurutan.
  4. **Hard Gate #4 (Director Acting, Cues & Metrik Terukur):** Minimal 2 inline `[CUE]` per adegan, 2 beat micro-expression anatomis, `camera_motion`, `sfx_beats`, serta parameter pencahayaan/bayangan/roughness terukur.
- **Anti-Glitch LLM Client (`agents/llm_client.py`):** Pemisahan `temperature` (`0.65` kreatif vs `0.2` QA objektif), daftar model prioritas tetap, dan sanitizer non-ASCII/kata asing dengan retry otomatis maks 2 kali.
- **Voiceover Prosody & Jeda Konteks (`Edge-TTS` + FFmpeg):** Memecah narasi per klausa & perpindahan konteks dengan jeda yang tepat (jeda hook, suspens `...`, dialog petik, ganti waktu/tempat) dan modulasi rate/pitch per momen cerita, lalu di-master menjadi `.mp3` 192kbps jernih dengan timestamp akurat `[MM:SS–MM:SS]`.
- **Telegram Smart Delivery (`.md` Lengkap + MP3):** Bila detail 12 prompt adegan melebihi batas pesan ringkas Telegram, bot otomatis mengirim kartu ringkasan singkat + file `.md` lengkap (`sendDocument`) beserta audio `.mp3` (`sendAudio`).
- **Jadwal Otomatis Jam 06:00 WIB (2 Hari Sekali):** Berjalan otomatis lewat GitHub Actions (`23:00 UTC`) dengan gate tanggal anchor `2026-11-26` WIB dan auto-commit progres serial di `history/series_state.json`.

## 📁 Struktur Proyek
```
AI Studio/
├── .github/workflows/ai_studio.yml   # Jadwal 06:00 WIB 2 hari sekali + Run workflow manual
├── agents/
│   ├── llm_client.py                 # Client LLM terpusat (Gemini / Pollinations + cooldown)
│   ├── ideator.py                    # Bank konsep & pemilihan topik non-duplikat
│   ├── scriptwriter.py               # Penulis naskah 1-2m + Series bersambung (AI + Vault)
│   ├── script_qa.py                  # Agent QA & auto-polish kualitas naskah
│   ├── voiceover.py                  # Microsoft Edge-TTS + penggabung MP3 FFmpeg
│   ├── telegram_sender.py            # Format HTML + prompt tap-copy + sendAudio MP3
│   └── history_manager.py            # Memori histori standalone & state Part Serial
├── history/
│   ├── sent_topics.json              # Histori judul yang pernah terkirim
│   └── series_state.json             # Memori kelanjutan cerita Serial
├── config.py
├── studio.py
└── requirements.txt
```
