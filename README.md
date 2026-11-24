# 🎬 AI Studio - Automated Short Movie Generator (100% Free)

AI Studio otomatis untuk memproduksi video animasi pendek (Shorts/TikTok/Reels 9:16) menggunakan tim "Karyawan AI" virtual tanpa biaya langganan.

---

## 👥 Tim Karyawan AI di Studio Anda

1. **Creative Director (`agents/ideator.py`)**: Meriset ide viral, niche, dan hook 3 detik pertama.
2. **Screenwriter (`agents/scriptwriter.py`)**: Menyusun naskah scene-by-scene & storyboard terstruktur.
3. **Art Director (`agents/art_director.py`)**: Menyelaraskan konsistensi karakter & gaya visual (Pixar 3D, Anime, dll).
4. **Voiceover Engineer (`agents/voiceover.py`)**: Merekam dubbing bahasa Indonesia alami menggunakan **Microsoft Edge-TTS** (Gratis & Unlimited).
5. **Lead Animator (`agents/animator.py`)**: Me-render frame vertikal 9:16 berkualitas tinggi via **Flux AI (Pollinations)** (100% Gratis).
6. **Video Editor (`agents/video_editor.py`)**: Menggabungkan adegan dengan efek animasi kamera *Ken Burns Pan & Zoom* dan sinkronisasi audio via **FFmpeg**.

---

## ☁️ Menjalankan di GitHub Actions (Laptop Mati / 24 Jam Nonstop)

Untuk membuat studio ini berjalan otomatis di cloud tanpa perlu laptop Anda nyala:

1. **Inisialisasi Git & Buat Repo Baru di GitHub:**
   ```bash
   git init
   git add .
   git commit -m "Initial commit AI Studio"
   git branch -M main
   git remote add origin https://github.com/USERNAME_ANDA/NAMA_REPO_ANDA.git
   git push -u origin main
   ```

2. **Jalankan Kapan Saja dari HP / Browser:**
   - Buka tab **Actions** di repositori GitHub Anda.
   - Klik workflow **AI Studio 24/7 Video Generator**.
   - Klik tombol **Run workflow** (Anda bisa isi topik atau biarkan kosong agar AI memilih sendiri).
   - Video selesai diproduksi di cloud dan bisa langsung diunduh dari menu **Artifacts**!

3. **Jadwal Otomatis (Cron):**
   - File `.github/workflows/ai_studio.yml` sudah diset otomatis jalan setiap jam 09.00 WIB setiap hari.

---

## 💻 Menjalankan di Komputer Lokal

1. **Install Requirements:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Jalankan Studio:**
   ```bash
   python studio.py --topic "Kucing detektif di masa depan" --style "pixar-3d"
   ```
   *File video hasil akhir akan tersimpan di folder `output/`.*
