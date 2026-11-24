import os
import requests

class TelegramSenderAgent:
    """Karyawan AI: Pengirim Video ke Telegram Pribadi (@vid_short_bot)"""
    def __init__(self, bot_token: str = None, chat_id: str = None):
        self.role = "Telegram Dispatcher"
        # Token dari bot @vid_short_bot
        self.bot_token = bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "9296215540:AAFfdlw40Mxai-uAkzA944_Dqp4zoYTvkC0")
        # Chat ID pribadi Anda (Agyys)
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID", "6690751848")

    def get_latest_chat_id(self) -> str:
        """Mendeteksi otomatis chat_id dari pesan terakhir yang masuk ke bot."""
        url = f"https://api.telegram.org/bot{self.bot_token}/getUpdates"
        try:
            res = requests.get(url, timeout=10).json()
            if res.get("ok") and res.get("result"):
                # Cari update yang memiliki message chat id
                for item in reversed(res["result"]):
                    msg = item.get("message") or item.get("channel_post")
                    if msg and "chat" in msg:
                        return str(msg["chat"]["id"])
        except Exception as e:
            print(f"⚠️ Gagal deteksi chat_id otomatis: {e}")
        return None

    def send_video(self, video_path: str, caption: str = "") -> bool:
        if not self.bot_token:
            print("⚠️ Telegram bot token tidak ditemukan.")
            return False

        target_chat_id = self.chat_id or self.get_latest_chat_id()
        if not target_chat_id:
            print("⚠️ Belum ada Chat ID! Silakan buka Telegram, cari @vid_short_bot dan klik START / kirim pesan apa saja.")
            return False

        print(f"✈️ [{self.role}]: Mengirim video ke Telegram Chat ID ({target_chat_id})...")
        url = f"https://api.telegram.org/bot{self.bot_token}/sendVideo"
        
        try:
            with open(video_path, "rb") as video_file:
                files = {"video": video_file}
                data = {
                    "chat_id": target_chat_id,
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
