import html
import os
import time
import requests


class TelegramSenderAgent:
    """Karyawan AI: Pengirim Paket 5 Naskah & Voiceover MP3 ke Telegram (@vid_short_bot)"""

    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.role = "Telegram Dispatcher"
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "9296215540:AAFfdlw40Mxai-uAkzA944_Dqp4zoYTvkC0")
        self.chat_id = str(chat_id or os.getenv("TELEGRAM_CHAT_ID", "6690751848"))

    def send_html(self, html_text: str) -> bool:
        """Mengirim teks HTML aman ke Telegram (otomatis pecah jika > 3800 karakter)."""
        if not self.bot_token:
            print("⚠️ Telegram bot token kosong.", flush=True)
            return False

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        chunks = self._split_text(html_text, limit=3800)
        all_ok = True

        for chunk in chunks:
            payload = {
                "chat_id": self.chat_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
            try:
                res = requests.post(url, json=payload, timeout=20).json()
                if not res.get("ok"):
                    # Fallback plain text jika ada tag HTML tidak valid
                    plain = re_strip_tags(chunk)
                    res2 = requests.post(url, json={"chat_id": self.chat_id, "text": plain}, timeout=20).json()
                    if not res2.get("ok"):
                        print(f"⚠️ Gagal kirim pesan Telegram: {res2}", flush=True)
                        all_ok = False
            except Exception as e:
                print(f"⚠️ Error kirim pesan Telegram: {e}", flush=True)
                all_ok = False
            time.sleep(0.4)

        return all_ok

    def _split_text(self, text: str, limit: int = 3800) -> list:
        if len(text) <= limit:
            return [text]
        chunks = []
        current = []
        curr_len = 0
        for line in text.split("\n"):
            if curr_len + len(line) + 1 > limit and current:
                chunks.append("\n".join(current))
                current = [line]
                curr_len = len(line) + 1
            else:
                current.append(line)
                curr_len += len(line) + 1
        if current:
            chunks.append("\n".join(current))
        return chunks

    def _fmt_mmss(self, sec: float) -> str:
        total = max(0, int(round(sec)))
        return f"{total // 60:02d}:{total % 60:02d}"

    def send_batch_summary(self, ideas: list, wib_date_label: str) -> bool:
        lines = [
            f"☀️ <b>AI STUDIO — PAKET {len(ideas)} NASKAH & VOICEOVER</b>",
            f"📅 <i>{html.escape(wib_date_label)}</i>\n",
            "Berikut daftar naskah siap produksi (tiap naskah dilengkapi audio MP3 + prompt AI video siap tap-copy untuk Kling/Veo/Runway):\n",
        ]
        for idx, idea in enumerate(ideas, start=1):
            lines.append(f"<b>{idx}. {html.escape(idea['title'])}</b> — <i>{html.escape(idea['niche'])}</i>")
        return self.send_html("\n".join(lines))

    def send_script_package(self, script_data: dict, idx: int, total: int) -> bool:
        """Mengirim 1 paket lengkap (Naskah + Timeline Prompt Copyable + File Audio MP3)."""
        title = script_data.get("title", f"Naskah {idx}")
        niche = script_data.get("niche", "Storytelling")
        premise = script_data.get("premise", "")
        voice_label = script_data.get("voice_label", "AI Voice")
        total_dur = script_data.get("total_duration", 0)
        scenes = script_data.get("scenes", [])

        full_vo = " ".join(sc.get("voiceover", "").strip() for sc in scenes)

        header = [
            f"🎬 <b>NASKAH {idx}/{total}: {html.escape(title)}</b>",
            f"🏷️ <b>Genre:</b> {html.escape(niche)} | 🎙️ <b>Suara:</b> {html.escape(voice_label)} | ⏱️ <b>Durasi:</b> ~{int(round(total_dur))}s",
            f"💡 <b>Konsep:</b> {html.escape(premise)}\n",
            "📜 <b>FULL VOICEOVER (Siap Paste Subtitle):</b>",
            f"<i>{html.escape(full_vo)}</i>\n",
            "🎞️ <b>TIMELINE ADEGAN &amp; PROMPT AI VIDEO</b> <i>(Ketuk kode biru di bawah untuk auto-copy):</i>",
        ]

        scene_blocks = []
        for sc in scenes:
            sid = sc.get("scene_id", 1)
            t_start = self._fmt_mmss(sc.get("start_time", 0))
            t_end = self._fmt_mmss(sc.get("end_time", 0))
            dur = sc.get("duration_seconds", 0)
            vo = sc.get("voiceover", "")
            vp = sc.get("visual_prompt", "")
            scene_blocks.append(
                f"\n<b>Adegan {sid}</b> [{t_start}–{t_end}] ({dur:.1f}s)\n"
                f"🗣️ {html.escape(vo)}\n"
                f"🎨 <code>{html.escape(vp)}</code>"
            )

        msg_ok = self.send_html("\n".join(header) + "\n".join(scene_blocks))

        audio_ok = True
        audio_path = script_data.get("audio_path")
        if audio_path and os.path.exists(audio_path):
            audio_ok = self.send_audio(
                audio_path=audio_path,
                title=f"Naskah {idx} - {title[:48]}",
                duration=int(round(total_dur)),
                caption=f"🎙️ Voiceover Naskah {idx}/{total}: {title} (~{int(round(total_dur))}s)",
            )
        else:
            self.send_html(f"⚠️ <i>Audio MP3 untuk Naskah {idx} gagal dibuat.</i>")
            audio_ok = False

        return msg_ok and audio_ok

    def send_audio(self, audio_path: str, title: str, duration: int = 0, caption: str = "") -> bool:
        if not self.bot_token:
            return False

        print(f"✈️ [{self.role}]: Mengirim audio '{title}' ke Telegram ({self.chat_id})...", flush=True)
        url = f"https://api.telegram.org/bot{self.bot_token}/sendAudio"

        try:
            with open(audio_path, "rb") as audio_file:
                files = {"audio": (os.path.basename(audio_path), audio_file, "audio/mpeg")}
                data = {
                    "chat_id": self.chat_id,
                    "title": title[:64],
                    "performer": "AI Studio Voice",
                    "caption": caption[:1024],
                }
                if duration > 0:
                    data["duration"] = duration
                res = requests.post(url, data=data, files=files, timeout=90).json()
                if res.get("ok"):
                    print(f"   ✅ Audio '{title}' terkirim!", flush=True)
                    return True
                print(f"⚠️ Gagal kirim audio ke Telegram: {res}", flush=True)
        except Exception as e:
            print(f"⚠️ Error kirim audio ke Telegram: {e}", flush=True)
        return False


def re_strip_tags(text: str) -> str:
    return html.unescape(text.replace("<b>", "").replace("</b>", "").replace("<i>", "").replace("</i>", "").replace("<code>", "").replace("</code>", ""))
