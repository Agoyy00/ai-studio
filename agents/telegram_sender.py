import os
import re
import time
import requests

class TelegramSenderAgent:
    """Karyawan AI: Pengirim Video, Draft Naskah & Penerima Approval Interaktif (@vid_short_bot)"""
    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.role = "Telegram Dispatcher"
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "9296215540:AAFfdlw40Mxai-uAkzA944_Dqp4zoYTvkC0")
        self.chat_id = str(chat_id or os.getenv("TELEGRAM_CHAT_ID", "6690751848"))

    def send_text(self, text: str, reply_markup: dict = None) -> bool:
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": text[:4000],
            "parse_mode": "Markdown"
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        try:
            res = requests.post(url, json=payload, timeout=20).json()
            if not res.get("ok"):
                # Fallback kirim polos jika markdown bermasalah
                payload.pop("parse_mode", None)
                res = requests.post(url, json=payload, timeout=20).json()
            return bool(res.get("ok"))
        except Exception as e:
            print(f"⚠️ Gagal kirim pesan Telegram: {e}")
            return False

    def get_latest_update_id(self) -> int:
        """Ambil update_id terakhir agar pesan lama tidak ikut terbaca."""
        url = f"https://api.telegram.org/bot{self.bot_token}/getUpdates"
        try:
            res = requests.get(url, timeout=10).json()
            if res.get("ok") and res.get("result"):
                return max(item["update_id"] for item in res["result"])
        except Exception:
            pass
        return 0

    def _answer_callback(self, callback_id: str, text: str = "✅ Diterima!"):
        url = f"https://api.telegram.org/bot{self.bot_token}/answerCallbackQuery"
        try:
            requests.post(url, json={"callback_query_id": callback_id, "text": text}, timeout=10)
        except Exception:
            pass

    def _parse_user_command(self, text: str) -> dict:
        clean = text.strip()
        low = clean.lower()

        # Cek perintah pilihan angka: "1", "2", "3", "pilih 2", "gas 1", "ok 3"
        match_choice = re.match(r'^(?:pilih|gas|ok|oke|draft|opsi|eksekusi)?\s*([123])$', low)
        if match_choice:
            return {"action": "select", "choice": int(match_choice.group(1))}

        # Jika user balas "ok" atau "gas" tanpa angka -> pilih default 1
        if low in ("ok", "oke", "gas", "lanjut", "setuju"):
            return {"action": "select", "choice": 1}

        # Jika user minta buat ulang tanpa teks panjang
        if low in ("ulang", "regen", "ganti", "lain"):
            return {"action": "regen", "feedback": ""}

        # Sisanya dianggap instruksi revisi / arah cerita baru
        feedback = re.sub(r'^(?:revisi|arah|ubah|ganti)\s*:?\s*', '', clean, flags=re.IGNORECASE).strip()
        return {"action": "regen", "feedback": feedback or clean}

    def check_pending_reply(self, since_update_id: int = 0) -> dict:
        """Memeriksa balasan/tombol terbaru dari user di Telegram setelah since_update_id."""
        url = f"https://api.telegram.org/bot{self.bot_token}/getUpdates"
        params = {"offset": since_update_id + 1, "timeout": 2}
        try:
            res = requests.get(url, params=params, timeout=12).json()
            if not res.get("ok") or not res.get("result"):
                return None

            latest_valid = None
            max_id = since_update_id

            for item in res["result"]:
                uid = item["update_id"]
                if uid > max_id:
                    max_id = uid

                # 1. Tombol Inline Keyboard ditekan
                if "callback_query" in item:
                    cq = item["callback_query"]
                    from_id = str(cq.get("from", {}).get("id", ""))
                    if from_id == self.chat_id:
                        data = cq.get("data", "")
                        self._answer_callback(cq["id"], "✅ Pilihan diterima oleh AI Studio!")
                        if data.startswith("select_"):
                            latest_valid = {"action": "select", "choice": int(data.split("_")[1]), "update_id": max_id}
                        elif data == "regen":
                            latest_valid = {"action": "regen", "feedback": "", "update_id": max_id}

                # 2. Pesan Teks dari user
                elif "message" in item:
                    msg = item["message"]
                    msg_chat_id = str(msg.get("chat", {}).get("id", ""))
                    text = msg.get("text", "")
                    if msg_chat_id == self.chat_id and text and not text.startswith("/start"):
                        parsed = self._parse_user_command(text)
                        parsed["update_id"] = max_id
                        latest_valid = parsed

            return latest_valid
        except Exception as e:
            print(f"⚠️ Error cek Telegram updates: {e}")
        return None

    def send_draft_options(self, series_data: dict, drafts: list) -> int:
        """Kirim 3 alternatif draft naskah lengkap + tombol pilihan ke Telegram, return update_id saat dikirim."""
        part_num = series_data.get("current_part", 1)
        title = series_data.get("title", "Serial Animasi")
        prev_cliff = series_data.get("last_cliffhanger", "")

        print(f"📨 [{self.role}]: Mengirim {len(drafts)} alternatif draft Part {part_num} ke Telegram...")
        # Tangkap update_id sebelum mengirim pesan agar balasan cepat tidak terlewat
        baseline_update_id = self.get_latest_update_id()

        header_msg = f"📝 *DRAFT NASKAH SERIAL — PART {part_num}*\n🎬 *Judul:* {title}\n"
        if part_num > 1 and prev_cliff:
            header_msg += f"🔗 *Sambungan Part {part_num - 1}:* _{prev_cliff}_\n"
        header_msg += "\nBerikut alternatif cerita menarik yang disiapkan tim Scriptwriter 👇"
        self.send_text(header_msg)

        for d in drafts:
            opt_id = d.get("option_id", 1)
            angle = d.get("angle", "Alternatif Cerita")
            ep_title = d.get("episode_title", f"Part {part_num}")
            premise = d.get("premise", "")
            cliff = d.get("cliffhanger", "")

            # Rangkum dialog adegan 1-10 biar enak dibaca di HP
            scene_lines = []
            for sc in d.get("scenes", []):
                scene_lines.append(f"{sc['scene_id']}. {sc['voiceover']}")
            script_preview = "\n".join(scene_lines)

            msg = (
                f"📌 *OPSI {opt_id}: {angle}*\n"
                f"🏷️ *Sub-Judul:* {ep_title}\n"
                f"💡 *Premis:* {premise}\n\n"
                f"📜 *Naskah Lengkap (10 Adegan):*\n{script_preview}\n\n"
                f"⚡ *Cliffhanger Penutup:* {cliff}"
            )
            self.send_text(msg)
            time.sleep(0.5)

        buttons = []
        row1 = []
        for d in drafts:
            oid = d["option_id"]
            row1.append({"text": f"🎬 Eksekusi Draft {oid}", "callback_data": f"select_{oid}"})
        buttons.append(row1[:2])
        if len(row1) > 2:
            buttons.append(row1[2:] + [{"text": "🔄 Buat Alternatif Baru", "callback_data": "regen"}])
        else:
            buttons.append([{"text": "🔄 Buat Alternatif Baru", "callback_data": "regen"}])

        control_msg = (
            "👇 *KEPUTUSAN SUTRADARA:*\n"
            "• Pencet tombol di bawah kalau sudah ada draft yang cocok.\n"
            "• Atau balas langsung pesan teks untuk revisi!\n"
            "  _Contoh:_ `revisi: bikin muncul karakter cewek berpedang di adegan 6`"
        )
        self.send_text(control_msg, reply_markup={"inline_keyboard": buttons})
        return baseline_update_id

    def wait_for_approval(self, since_update_id: int, timeout_seconds: int = 300) -> dict:
        """Menunggu pilihan atau revisi dari user di Telegram hingga batas waktu tertentu."""
        if timeout_seconds <= 0:
            return None

        print(f"⏳ [{self.role}]: Standby menunggu keputusan Anda di Telegram (maks {timeout_seconds}s)...")
        start_time = time.time()
        while time.time() - start_time < timeout_seconds:
            reply = self.check_pending_reply(since_update_id)
            if reply:
                return reply
            time.sleep(4)
        return None

    def send_video(self, video_path: str, caption: str = "") -> bool:
        if not self.bot_token:
            print("⚠️ Telegram bot token tidak ditemukan.")
            return False

        print(f"✈️ [{self.role}]: Mengirim video ke Telegram Chat ID ({self.chat_id})...")
        url = f"https://api.telegram.org/bot{self.bot_token}/sendVideo"

        try:
            with open(video_path, "rb") as video_file:
                files = {"video": video_file}
                data = {
                    "chat_id": self.chat_id,
                    "caption": caption[:1024],
                    "supports_streaming": True
                }
                res = requests.post(url, data=data, files=files, timeout=180)
                json_res = res.json()
                if json_res.get("ok"):
                    print("✅ Sukses! Video hasil studio berhasil dikirim langsung ke Telegram Anda.")
                    return True
                else:
                    print(f"⚠️ Gagal kirim Telegram: {json_res}")
        except Exception as e:
            print(f"⚠️ Error kirim video ke Telegram: {e}")
        return False
