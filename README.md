# AI Script, QA & Voice Studio

Studio otomatis untuk memproduksi **3 paket naskah cerita pendek berdurasi 1–2 menit** (**2 Naskah Standalone Dual-Format + 1 Naskah Series ber-Part / Full Arc**) lengkap dengan **Script QA**, **Hook 3 Detik**, **Konsep Visual**, **Prompt AI Video siap tap-copy**, dan **Audio Voiceover MP3 jernih**, dikirim langsung ke **Telegram**.

## ✨ Fitur Utama
- **Paket 2 Standalone (2 Arah Berbeda) + 1 Series (Total 3 Naskah/Batch):**
  - **Standalone Arah 1 — POV Orang Pertama (`"Gue"`):** Gaya cepat & enerjik (*Misteri Sci-Fi, Komedi Absurd, Plot Twist*) anti-duplikat.
  - **Standalone Arah 2 — Narator Orang Ketiga (`"Nyeritain Seseorang"`):** Gaya narator sinematik dengan latar dunia lebih luas (*Thriller Psikologis, Survival Laut/Tambang, Drama Karma, Misteri Profesi & Sejarah*).
  - **1 Naskah Series** (~1.3–2 menit): Bisa dikirim **ber-Part bersambung** setiap 2 hari (`Part 1 -> Part 2 -> ...`) memakai teknik psikologi *Zeigarnik Open Loop & Cliffhanger*, atau **panjang utuh sekaligus** (`full_arc`) lewat input manual workflow.
- **Agent Script QA (`agents/script_qa.py`):** Menilai & memoles setiap naskah (Skor `0–100`) untuk menjamin Hook 3 detik tajam, durasi 1–2 menit (10–12 adegan, >= 160 kata), konsistensi sudut pandang (POV vs Narator), eskalasi ketegangan, cliffhanger psikologis pada Series, dan detail prompt AI video.
- **Voiceover MP3 Utuh (`Edge-TTS`):** Menggabungkan seluruh adegan tiap naskah menjadi 1 file `.mp3` jernih dengan jeda `0.30s` & timestamp `[MM:SS–MM:SS]`, dikirim lewat `sendAudio` Telegram.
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
