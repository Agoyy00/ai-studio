# AI Script & Voice Studio

Studio otomatis untuk memproduksi **5 paket naskah cerita pendek viral (~1 menit)** lengkap beserta **audio voiceover MP3 jernih** dan **prompt visual AI video siap tap-copy** (untuk Kling, Veo, Runway, Sora, Meta AI, dll.), dikirim langsung ke **Telegram** secara terjadwal.

## ✨ Fitur Utama
- **5 Naskah Menarik per Batch**: Campuran genre (*Misteri Sci-Fi, Komedi Absurd, Thriller Sekolah, Fantasi Aksi, Drama Twist*) dengan memori anti-duplikat di `history/sent_topics.json`.
- **Voiceover Indonesia Alami (`Edge-TTS`)**: Menggabungkan seluruh adegan tiap naskah menjadi 1 file `.mp3` utuh dengan jeda napas pas `0.25s`, langsung dikirim via `sendAudio` Telegram agar bisa diputar & diunduh di HP.
- **Timeline + Prompt Copy-Paste**: Setiap adegan dilengkapi timestamp `[MM:SS–MM:SS]` dan prompt visual berbahasa Inggris dalam format `<code>` Telegram (sekali tap langsung tercopy).
- **Jadwal Otomatis 2 Hari Sekali Jam 06:00 WIB**: Berjalan otomatis lewat GitHub Actions (`23:00 UTC` dengan gate tanggal anchor `2026-11-26` WIB).

## 📁 Struktur Proyek
```
AI Studio/
├── .github/workflows/ai_studio.yml   # Jadwal 06:00 WIB (2 hari sekali) + Run workflow manual
├── agents/
│   ├── ideator.py                    # Bank 15+ konsep & pemilih ide anti-duplikat
│   ├── scriptwriter.py               # Penulis naskah AI + 15 cerita vault terkurasi
│   ├── voiceover.py                  # Microsoft Edge-TTS + penggabung MP3 via FFmpeg
│   ├── telegram_sender.py            # Pengirim HTML terformat + audio MP3 ke Telegram
│   └── history_manager.py            # Memori naskah yang sudah pernah dikirim
├── history/                          # Disimpan otomatis ke GitHub setelah pengiriman
├── config.py                         # Konfigurasi jadwal & preset suara
├── studio.py                         # Orkestrator utama
└── requirements.txt
```

## 🚀 Cara Pakai
- **Otomatis:** Mulai **26 November 2026 jam 06:00 WIB**, bot mengirim 5 naskah + 5 audio MP3 setiap **2 hari sekali** ke Telegram. *(Catatan: jam trigger cron gratis GitHub Actions kadang bergeser 15–50 menit di jam sibuk).*
- **Manual Kapan Saja:** Buka tab **Actions** → **AI Script & Voice Studio** → klik **Run workflow**.
