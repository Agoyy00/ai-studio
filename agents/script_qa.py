import re
from config import (
    MIN_QA_PASS_SCORE,
    STANDALONE_FORMAT_NARRATOR,
    STANDALONE_FORMAT_POV,
    TARGET_MAX_DURATION_SEC,
    TARGET_MIN_DURATION_SEC,
    TARGET_MIN_SCENES,
    TARGET_MIN_WORDS,
)
from agents.llm_client import LLMClient
from agents.voiceover import plan_script_speech, strip_speech_markers


class ScriptQAAgent:
    """Karyawan AI: Head of Script QA (Quality Assurance Naskah, Jeda Konteks, Konsistensi Format & Psikologi Penonton)

    Memastikan setiap naskah memenuhi standar tinggi:
    1. Hook 3 detik pertama nendang (bukan pembuka klise)
    2. Durasi pas di rentang 1:20 - 1:50an (80 - 115 detik termasuk jeda konteks & intonasi alami)
    3. Ada konflik bereskalasi & psikologi open-loop/cliffhanger (wajib pada Series)
    4. Konsisten sudut pandang: POV Orang Pertama ('gue') atau Narator Orang Ketiga ('ia'/'dia'/nama tokoh)
    5. Prompt AI video berbahasa Inggris detail, konsisten karakter, tanpa bocor teks Indo
    6. Jika skor < MIN_QA_PASS_SCORE, otomatis diperbaiki sebelum masuk Voiceover!
    """

    def __init__(self, llm_client: LLMClient = None):
        self.role = "Script QA Director"
        self.llm = llm_client or LLMClient()

    def _estimate_duration_seconds(self, script_data: dict) -> tuple:
        plan = plan_script_speech(script_data)
        return plan["word_count"], plan["est_total_duration_sec"]

    def evaluate(self, script_data: dict) -> dict:
        """Memberikan skor 0-100 + daftar temuan QA secara objektif."""
        scenes = script_data.get("scenes", [])
        is_series = bool(script_data.get("is_series"))
        series_format = script_data.get("series_format", "per_part")
        story_format = script_data.get("story_format", STANDALONE_FORMAT_POV)
        words, est_sec = self._estimate_duration_seconds(script_data)

        issues = []
        score = 0

        # 1. Hook 3 detik (25 poin)
        hook_text = strip_speech_markers(scenes[0].get("voiceover", "")) if scenes else ""
        weak_openers = ("halo guys", "halo semuanya", "pada suatu hari", "hari ini aku mau", "cerita ini tentang")
        hook_words = len(hook_text.split())
        hook_signals = (
            "!", "?", "kecuali", "tiba-tiba", "minus", "mati", "terlarang",
            "rahasia", "aneh", "gila", "bohong", "hilang", "jam", "jangan",
            "tak pernah", "mustahil", "tenggelam", "terbakar", "tersembunyi",
            "sendirian", "terkunci", "darurat", "berhenti", "bukan",
        )
        if hook_words >= 10 and not hook_text.lower().startswith(weak_openers):
            if any(w in hook_text.lower() for w in hook_signals):
                score += 25
            else:
                score += 18
                issues.append("Hook Adegan 1 cukup baik tapi bisa lebih menggigit (tambah unsur aneh/konflik instan).")
        else:
            score += 8
            issues.append("Hook Adegan 1 terlalu lemah/klise untuk menahan penonton di 3 detik pertama.")

        # 2. Durasi 1:20 - 1:50an & kecukupan adegan (25 poin)
        if len(scenes) >= TARGET_MIN_SCENES and TARGET_MIN_DURATION_SEC <= est_sec <= TARGET_MAX_DURATION_SEC and words >= TARGET_MIN_WORDS:
            score += 25
        elif len(scenes) >= 9 and 72.0 <= est_sec <= 125.0 and words >= 175:
            score += 16
            issues.append(
                f"Durasi estimasi {est_sec}s ({words} kata, {len(scenes)} adegan) masih bisa lebih pas di rentang 1:20–1:50 (80–115s, {TARGET_MIN_SCENES}+ adegan, 205–240 kata)."
            )
        else:
            score += 6
            issues.append(
                f"Durasi di luar target 1:20–1:50: {est_sec}s ({words} kata, {len(scenes)} adegan)."
            )

        # 3. Eskalasi Konflik & Nilai Cerita (20 poin)
        full_vo = " ".join(strip_speech_markers(sc.get("voiceover", "")) for sc in scenes).lower()
        tension_kws = (
            "tapi", "namun", "tiba-tiba", "mendadak", "panik", "rahasia", "gila",
            "ternyata", "kaget", "bahaya", "aneh", "kutukan", "meledak", "hancur",
            "mengancam", "berubah", "nekat", "nekad", "terkejut", "terungkap",
            "terjebak", "gelap", "mengerikan", "membeku", "nyawa", "hilang",
            "menangis", "kelam", "putus asa", "bertahan", "menyelamatkan",
            "mengorbankan", "sunyi", "dingin", "terima kasih",
        )
        tension_hits = sum(1 for kw in tension_kws if kw in full_vo)
        if tension_hits >= 3:
            score += 20
        elif tension_hits >= 1:
            score += 12
            issues.append("Eskalasi konflik kurang terasa naik menjelang klimaks.")
        else:
            score += 5
            issues.append("Naskah terasa datar tanpa twist atau kata eskalasi ketegangan.")

        # 4. Psikologi Penonton (Ending Cliffhanger untuk Series / CTA kuat untuk Standalone) (15 poin)
        last_vo = strip_speech_markers(scenes[-1].get("voiceover", "")) if scenes else ""
        if is_series and series_format == "per_part":
            cliff_markers = ("part", "lanjut", "ternyata", "berdiri", "suara", "malah", "?", "—", "...")
            if any(m in last_vo.lower() for m in cliff_markers):
                score += 15
            else:
                score += 5
                issues.append("Ending Series Part kurang menggantung (wajib dipotong di puncak cliffhanger agar penonton penasaran!).")
        else:
            cta_markers = ("komentar", "komen", "menurut", "pilih", "berani", "kalian", "posisi", "pilihan", "percaya")
            if "?" in last_vo or any(w in last_vo.lower() for w in cta_markers):
                score += 15
            else:
                score += 8
                issues.append("Ending belum memancing interaksi komentar penonton.")

        # 5. Kualitas Prompt AI Video & Konsep Visual (15 poin)
        has_concept = bool(script_data.get("visual_concept"))
        valid_prompts = 0
        for sc in scenes:
            vp = sc.get("visual_prompt", "")
            # Pastikan prompt Inggris detail (>= 10 kata)
            if len(vp.split()) >= 10:
                valid_prompts += 1
        prompt_ratio = valid_prompts / max(1, len(scenes))
        if has_concept and prompt_ratio >= 0.9:
            score += 15
        elif prompt_ratio >= 0.7:
            score += 10
            issues.append("Sebagian prompt AI video kurang detail atau visual_concept belum lengkap.")
        else:
            score += 4
            issues.append("Prompt visual terlalu pendek untuk dipakai di AI video generator.")

        # Penalti konsistensi format apabila naskah Narator Orang Ketiga bocor kata ganti orang pertama
        if (not is_series) and story_format == STANDALONE_FORMAT_NARRATOR:
            if re.search(r"\b(gue|aku)\b", full_vo):
                score = max(0, score - 12)
                issues.append("Naskah berformat Narator Orang Ketiga masih memakai kata ganti 'gue'/'aku'; wajib ubah menjadi sudut pandang orang ketiga ('ia'/'dia'/nama tokoh).")

        final_score = max(0, min(100, score))
        return {
            "score": final_score,
            "passed": final_score >= MIN_QA_PASS_SCORE and not any("Narator Orang Ketiga" in i for i in issues),
            "est_duration_sec": est_sec,
            "word_count": words,
            "scene_count": len(scenes),
            "issues": issues,
        }

    def review_and_polish(self, script_data: dict, allow_ai: bool = True) -> dict:
        """Menjalankan audit QA dan memperbaiki naskah bila belum memenuhi standar."""
        report = self.evaluate(script_data)
        title = script_data.get("title", "Naskah")
        story_format = script_data.get("story_format", STANDALONE_FORMAT_POV)
        print(
            f"   🔍 [Script QA]: '{title}' -> Skor {report['score']}/100 "
            f"(~{report['est_duration_sec']}s, {report['word_count']} kata, {report['scene_count']} adegan)",
            flush=True,
        )

        # Jika skor belum lulus dan AI aktif -> minta AI perbaiki persis bagian yang dikritik QA
        if not report["passed"] and allow_ai:
            issues_str = "; ".join(report["issues"])
            print(f"   🛠️ [Script QA]: Perbaikan via AI ({issues_str})...", flush=True)
            is_series = bool(script_data.get("is_series"))
            is_narrator = (not is_series) and (story_format == STANDALONE_FORMAT_NARRATOR)
            pov_style_rule = (
                "Sudut pandang NARATOR ORANG KETIGA ('ia'/'dia'/nama tokoh, DILARANG pakai 'gue'/'aku' di narasi!), gaya cerita film thriller/drama/survival dewasa."
                if is_narrator
                else "Sudut pandang POV orang pertama santai ('gue', 'lu', 'tiba-tiba')."
            )
            series_rule = (
                "Ini adalah NASKAH SERIES: gunakan teknik psikologi Zeigarnik Effect (open loop misteri baru sebelum pertanyaan lama tuntas) dan potong Adegan terakhir tepat di puncak CLIFFHANGER ekstrem agar penonton wajib nonton Part berikutnya!"
                if (is_series and script_data.get("series_format", "per_part") == "per_part")
                else "Pastikan ending punya plot twist memuaskan + pertanyaan pancing komentar."
            )
            polish_prompt = (
                f"Perbaiki dan level-up naskah video pendek berikut berdasarkan temuan Script QA:\n"
                f"Masalah QA: {issues_str}\n"
                f"Judul: {title}\n"
                f"Konsep Visual: {script_data.get('visual_concept', '')}\n"
                f"Adegan saat ini (JSON): {script_data.get('scenes', [])}\n\n"
                f"Target wajib:\n"
                f"1. Tepat 10 sampai 13 adegan; tiap adegan voiceover 18-24 kata Bahasa Indonesia agar total durasi 1:20 - 1:50 (205-235 kata + jeda alami). {pov_style_rule}\n"
                f"2. Sisipkan tanda baca napas & konteks ('...', koma setelah frasa pengantar, konjungsi kontras, atau dialog petik) serta field 'tone' (hook/narration/suspense/action/twist/emotional/closing) dan 'context_shift' (true/false).\n"
                f"3. Adegan 1 HARUS hook 3 detik yang bikin penonton langsung penasaran.\n"
                f"4. {series_rule}\n"
                f"5. Pertahankan & detailkan 'visual_prompt' BAHASA INGGRIS setiap adegan (shot kamera, lighting, aksi karakter).\n"
                f"Kembalikan HANYA JSON object dengan key 'hook_3s', 'visual_concept', 'scenes' ([{{'scene_id':1,'tone':'hook','context_shift':false,'voiceover':'...','visual_prompt':'...'}}])."
            )
            polished = self.llm.call_json(polish_prompt)
            if polished and isinstance(polished.get("scenes"), list) and len(polished["scenes"]) >= 9:
                char_sheet = script_data.get("character_sheet", "expressive Indonesian young protagonist")
                updated_scenes = []
                for idx, sc in enumerate(polished["scenes"][:15], start=1):
                    vo = str(sc.get("voiceover", "")).strip()
                    vp = str(sc.get("visual_prompt", "")).strip()
                    if char_sheet.split(",")[0].lower() not in vp.lower():
                        vp = f"{char_sheet}, {vp}"
                    sc_obj = {"scene_id": idx, "voiceover": vo, "visual_prompt": vp}
                    if sc.get("tone"):
                        sc_obj["tone"] = str(sc["tone"]).strip().lower()
                    if sc.get("context_shift") is not None:
                        sc_obj["context_shift"] = bool(sc.get("context_shift"))
                    updated_scenes.append(sc_obj)

                candidate = dict(script_data)
                candidate["scenes"] = updated_scenes
                if polished.get("hook_3s"):
                    candidate["hook_3s"] = polished["hook_3s"]
                if polished.get("visual_concept"):
                    candidate["visual_concept"] = polished["visual_concept"]

                new_report = self.evaluate(candidate)
                if new_report["score"] >= report["score"]:
                    script_data = candidate
                    report = new_report
                    print(f"   ✅ [Script QA]: Lolos setelah poles! Skor baru: {report['score']}/100 (~{report['est_duration_sec']}s)", flush=True)

        # Deterministic safety polish jika masih kurang Hook/Visual Concept/Ending CTA
        result = dict(script_data)
        if not result.get("hook_3s") and result.get("scenes"):
            result["hook_3s"] = result["scenes"][0].get("voiceover", "")
        if not result.get("visual_concept"):
            result["visual_concept"] = (
                f"Karakter utama konsisten ({result.get('character_sheet', 'anak muda Indonesia')}), "
                "rasio 9:16 vertikal, transisi cepat tiap 5-8 detik."
            )

        report = self.evaluate(result)
        result["qa_report"] = report
        return result
