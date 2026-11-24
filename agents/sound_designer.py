import math
import os
import struct
import wave
from config import OUTPUT_DIR

class SoundDesignerAgent:
    """Karyawan AI: Sound Designer (Menghasilkan Backsound Atmosferik Sinematik Bebas Hak Cipta)"""
    def __init__(self):
        self.role = "Sound & Music Designer"

    def generate_bgm(self, duration_seconds: float, filename: str = "bgm.wav") -> str:
        """Membuat track musik ambient/suspense lo-fi hangat secara prosedural (100% Offline & Gratis)."""
        print(f"🎵 [{self.role}]: Menyusun backsound atmosferik untuk durasi {duration_seconds:.1f} detik...")
        bgm_path = os.path.join(OUTPUT_DIR, filename)

        sample_rate = 22050
        num_samples = int(duration_seconds * sample_rate)

        # Progresi kord sinematik lembut: Am -> F -> C -> G (frekuensi Hz)
        chords = [
            [220.00, 261.63, 329.63],  # A minor
            [174.61, 220.00, 261.63],  # F major
            [130.81, 196.00, 261.63],  # C major
            [196.00, 246.94, 293.66],  # G major
        ]
        chord_duration = 4.0  # ganti kord tiap 4 detik
        beat_period = 0.5     # 120 BPM subtle pulse

        with wave.open(bgm_path, "w") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)

            frames = bytearray()
            for i in range(num_samples):
                t = i / sample_rate
                chord_idx = int(t / chord_duration) % len(chords)
                chord_t = t % chord_duration

                # Envelope halus tiap perpindahan kord agar tidak terdengar putus
                fade_chord = min(1.0, chord_t / 0.4) * min(1.0, (chord_duration - chord_t) / 0.4)
                # Global fade-in & fade-out
                global_env = min(1.0, t / 1.5) * min(1.0, (duration_seconds - t) / 1.5)

                # Pad suara lembut (kombinasi nada dasar + oktaf bawah hangat)
                pad_val = 0.0
                for freq in chords[chord_idx]:
                    pad_val += math.sin(2 * math.pi * freq * t) * 0.25
                    pad_val += math.sin(2 * math.pi * (freq * 0.5) * t) * 0.15

                # Pulse sub-bass ringan tiap ketukan
                beat_t = t % beat_period
                pulse_env = math.exp(-beat_t * 10.0)
                sub_freq = chords[chord_idx][0] * 0.25
                pulse_val = math.sin(2 * math.pi * sub_freq * t) * pulse_env * 0.35

                sample = (pad_val * fade_chord + pulse_val) * global_env * 0.45
                sample = max(-0.95, min(0.95, sample))
                frames += struct.pack("<h", int(sample * 32767))

            wav_file.writeframes(frames)

        print(f"✅ Backsound selesai: {filename}")
        return bgm_path
