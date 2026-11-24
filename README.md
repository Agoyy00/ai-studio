# 🎬 AI Studio - Automated 1-Minute & Multi-Part Short Movie Generator (100% Free)

AI Studio otomatis untuk memproduksi film animasi pendek (~1 menit) maupun **serial bersambung ber-part** bergaya storytelling POV viral seperti **Sabian Clips**, lengkap dengan **sistem approval draft interaktif via Telegram**.

---

## 👥 Tim Karyawan AI di Studio Anda

1. **Series Showrunner (`agents/series_manager.py`)**: Mengelola memori serial ber-part (`series/*.json`) berisi *character bible*, ringkasan cerita, cliffhanger terakhir, dan draft tertunda.
2. **Creative Director (`agents/ideator.py`)**: Meriset ide high-concept viral & mengunci desain karakter utama.
3. **Head Screenwriter (`agents/scriptwriter.py`)**: Menyusun 3 alternatif draft naskah 10-adegan (~60 detik) yang menyambung dari part sebelumnya + menerima revisi sutradara.
4. **Art Director (`agents/art_director.py`)**: Mengunci konsistensi wajah, pakaian, dan gaya 3D karakter di seluruh adegan.
5. **Voice Actor & Engineer (`agents/voiceover.py`)**: Dubbing Bahasa Indonesia cepat ala Shorts (`edge-tts` Gratis) + presisi durasi `ffprobe`.
6. **Sound Designer (`agents/sound_designer.py`)**: Backsound atmosferik bebas hak cipta (`bgm.wav`).
7. **Lead Animator (`agents/animator.py`)**: Render visual 9:16 dengan jeda kuota gratis otomatis + backup Stable Horde.
8. **Post-Production Editor (`agents/video_editor.py`)**: Subtitle pop kuning dinamis, 4 variasi gerak kamera 2x upscale, dan mixing audio via **FFmpeg**.
9. **Telegram Dispatcher (`agents/telegram_sender.py`)**: Mengirimkan 3 opsi draft naskah lengkap dengan tombol pilihan ke Telegram, menerima instruksi revisi, dan mengirim video final `.mp4`.

---

## 📲 Alur Kerja Mode Serial (Ber-Part + Draft Approval Telegram)

1. Buka tab **Actions** $\rightarrow$ **AI Studio 24/7 Video Generator** $\rightarrow$ **Run workflow**.
2. Pilih mode **`series`** dan `series_id` (default: `aura_kosong`, atau ketik nama baru + isi `topic` untuk serial baru).
3. Dalam ~20 detik, bot **`@vid_short_bot`** di Telegram akan mengirimkan **3 Alternatif Draft Naskah** untuk Part tersebut lengkap dengan premis, naskah 10 adegan, cliffhanger, dan tombol pilihan.
4. Anda bisa:
   - Langsung tap tombol **`🎬 Eksekusi Draft 1 / 2 / 3`** di Telegram (studio standby 5 menit dan langsung mulai render ~8 menit!).
   - Atau balas chat dengan revisi: **`revisi: tambahkan karakter cewek misterius berpedang`** untuk dibuatkan 3 opsi baru sesuai selera Anda.
   - Jika Anda belum sempat membalas dalam 5 menit, draft otomatis tersimpan di GitHub—kapanpun Anda sudah membalas/memilih di Telegram, jalankan **Run workflow** lagi dan studio langsung lanjut eksekusi!
5. Begitu selesai, video `.mp4` dikirim ke Telegram dan memori cerita otomatis naik ke Part berikutnya!
