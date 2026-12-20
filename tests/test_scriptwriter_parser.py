import unittest

from agents.scriptwriter import (
    CURATED_STORY_VAULT,
    SERIES_VAULT,
    ScriptwriterAgent,
    _normalize_std_emotion,
    _validate_ai_script_payload,
    build_mini_arc_compilation,
    derive_premise_from_vo,
)
from agents.scriptwriter.director import _pad_short_scenes
from agents.scriptwriter.prompts import build_mini_arc_prompt, build_standalone_prompt
from agents.scriptwriter.retention import _truncate_at_word


class TestScriptwriterParser(unittest.TestCase):
    def test_emotion_synonyms_map_realisasi_and_fokus(self):
        self.assertEqual(_normalize_std_emotion("realisasi"), "kaget")
        self.assertEqual(_normalize_std_emotion("fokus"), "tegang")
        self.assertEqual(_normalize_std_emotion("unknown_emotion"), "netral")

    def test_truncate_at_word_avoids_mid_word_cut(self):
        text = "kenapa mata bayangan itu memantulkan wajahku sendiri di kaca"
        cut = _truncate_at_word(text, max_chars=38)
        self.assertLessEqual(len(cut), 38)
        self.assertTrue(text.startswith(cut))
        self.assertFalse(cut.endswith("w"))  # tidak terpotong di tengah 'wajahku'

    def test_validator_normalizes_emotion_synonyms_and_allows_tolerance(self):
        payload = {
            "title": "Jam Dinding Ruang Rapat Terbalik",
            "vo_segments": [{"scene_id": 1, "speaker": "narator", "text": "Tes", "emotion": "realisasi"}],
            "scenes": [
                {"scene_id": i, "vo": f"Jam dinding ruang rapat berputar terbalik tepat pukul sepuluh adegan {i} mulai bergetar."}
                for i in range(1, 5)
            ] + [
                {"scene_id": 5, "vo": "Kini gue harus memilih menyelamatkan arsip rapat atau jam dinding pusaka."},
            ] + [
                {"scene_id": i, "vo": f"Jam dinding ruang rapat berputar terbalik tepat pukul sepuluh adegan {i} makin tegang."}
                for i in range(6, 9)
            ] + [
                {"scene_id": 9, "vo": "Jam dinding itu retak membayar harga waktu yang hilang. Pilih ulang waktu atau tutup rapat? Besok jam sepuluh malam pintu kebuka."}
            ],
        }
        errs = _validate_ai_script_payload(
            payload,
            source_title="Jam Dinding Ruang Rapat Terbalik",
            source_premise="Jam dinding di ruang rapat kantor terus berputar terbalik",
            min_words=130,
            min_scenes=10,
        )
        self.assertEqual(errs, [])
        self.assertEqual(payload["vo_segments"][0]["emotion"], "kaget")
        padded = _pad_short_scenes(payload["scenes"], min_count=10)
        self.assertEqual(len(padded), 10)

    def test_modular_imports_and_prompt_builders_work(self):
        self.assertIn("aura_kosong", CURATED_STORY_VAULT)
        self.assertTrue(SERIES_VAULT)
        sw = ScriptwriterAgent()
        prem = derive_premise_from_vo([{"voiceover": "Jam ruang rapat berputar mundur."}, {"voiceover": "Semua angka berubah nyata."}])
        self.assertIn("Jam ruang rapat", prem)

        p_standalone = build_standalone_prompt(
            title="Tes", niche="Misteri", premise="Premis tes", dur_cfg={"label": "A", "scene_count": 12, "target_words": "180-210"},
            is_compact=True, is_narrator=False, rot_char={"name": "Arga", "character_sheet": "Arga", "character_sheet_id": "Arga", "personality": "kalem", "voice_profile": {"desc": "tegas"}},
            recent_char_names="", taken_series_names=set(), blocked_motifs="", avoid_ctx="", archetype_pick="object_anomaly", motif_hint="amplop", idea={},
        )
        self.assertIn("ULANGI tepat `id` 1..12", p_standalone)
        self.assertLess(len(p_standalone), 1450)
        p_mini = build_mini_arc_prompt(title="Arc Tes", niche="Misteri", char_bible="Bima (20yo)", part_num=2, summary="P1", last_cliff="Ada surat?", open_loops=[])
        self.assertIn("MINI-ARC PART 2/3", p_mini)
        comp = build_mini_arc_compilation([], {"series_id": "s1", "title": "Arc Tes", "niche": "Misteri"})
        self.assertIn("Cerita Lengkap", comp["longform_title"])

    def test_variant_b_narrator_fallback_fits_duration_gate(self):
        from agents.llm_client import LLMClient
        from agents.script_qa import ScriptQAAgent

        self.assertTrue(LLMClient().uses_concise_script_schema())
        sw = ScriptwriterAgent()
        qa = ScriptQAAgent()
        idea_nar = {
            "id": "nar_fb_var_b_test",
            "format": "narrator_third",
            "title": "Arsitek Bayangan: Pilihan Terakhir di Balik Cetak Biru Hujan",
            "niche": "thriller moral dilemma",
            "premise": "Seorang arsitek menemukan cetak biru bangunan yang memprediksi kejadian hujan mematikan.",
            "default_voice": "male_narrator",
        }
        sc = sw.write_standalone_script(idea_nar, allow_ai=False, duration_variant="B")
        rep = qa.evaluate(sc, run_llm_audit=False)
        self.assertTrue(rep["hard_gates"]["story_concept_ok"], rep)
        self.assertLessEqual(rep["est_duration_sec"], 74.0, rep)

    def test_standalone_rejects_series_cliffhanger_and_mini_arc_fallback_is_diverse(self):
        from agents.scriptwriter.templates.fallback import _build_mini_arc_fallback_beats

        bad_standalone = {
            "title": "Kotak Kunci Bengkel Malam",
            "scenes": [
                {"scene_id": i, "vo": f"Kotak kunci bengkel malam dibuka pelan saat pintu mulai bergetar hebat adegan {i}."}
                for i in range(1, 10)
            ]
            + [{"scene_id": 10, "vo": "Kotak kunci bengkel malam ternyata kosong melompong di atas meja kayu! Lanjut Part dua?"}],
        }
        errs = _validate_ai_script_payload(
            bad_standalone,
            source_title="Kotak Kunci Bengkel Malam",
            source_premise="Kotak kunci bengkel malam menyimpan catatan rahasia pemilik sebelumnya",
            is_series=False,
            min_words=100,
            min_scenes=10,
        )
        self.assertTrue(any("payoff tuntas" in e.lower() for e in errs), errs)

        _, _, _, _, b1 = _build_mini_arc_fallback_beats("Jam Kota Tua", 1, "Bima (20yo); Rini (21yo)", {})
        _, _, _, _, b2 = _build_mini_arc_fallback_beats("Jam Kota Tua", 2, "Bima (20yo); Rini (21yo)", {})
        _, _, _, _, b3 = _build_mini_arc_fallback_beats("Jam Kota Tua", 3, "Bima (20yo); Rini (21yo)", {})
        self.assertNotIn("baru lima menit pegang sistem", b1[0][0].lower())
        self.assertNotIn("naik dua kali lipat lebih kejam", b2[0][0].lower())
        self.assertNotIn("mengancam menghapus segalanya", b3[0][0].lower())

    def test_storycraft_8_rules_failing_warung_kaki_lima_and_passing_example(self):
        from agents.script_qa import ScriptQAAgent

        # 1. Contoh GAGAL ala "Warung Kaki Lima: Sinyal Rahasia" (langgar Rules 1-8)
        bad_warung = {
            "title": "Warung Kaki Lima: Sinyal Rahasia",
            "character_sheet": "Arga, expressive young man in olive jacket",
            "scenes": [
                {"scene_id": 1, "vo": "Malam itu, Bagas berdiri di depan warung kaki lima sambil memegang kuah hangat.", "visual_prompt": "Arga, holding tense three-quarter expressive stance, wide shot, warm light, textured asphalt"},
                {"scene_id": 2, "vo": "Sinyal rahasia muncul di piring bakso dan warung itu bergetar pelan.", "visual_prompt": "Dina, holding tense three-quarter expressive stance, medium shot, warm light, textured asphalt"},
                {"scene_id": 3, "vo": "Dia pergi melewati Mal Anggrek Raya sebelum bertemu penjual kopi.", "visual_prompt": "Bagas, holding tense three-quarter expressive stance, close-up, warm light, textured asphalt"},
                {"scene_id": 4, "vo": "Katanya ada aturan lama tentang buku catatan rahasia yang tak terkait listrik.", "visual_prompt": "Bagas, reading paper, low-angle shot, warm light, textured surface"},
                {"scene_id": 5, "vo": "Taruhannya dia dipaksa mengikuti ujian kepolisian besok pagi kalau gagal.", "visual_prompt": "Bagas, holding paper, high-angle shot, warm light, textured surface"},
                {"scene_id": 6, "vo": "Rekan pendukung ikut campur meski tidak disebut sama sekali di adegan ini.", "visual_prompt": "Bagas talking with Maya, two-shot, warm light, textured surface"},
                {"scene_id": 7, "vo": "Akhirnya semuanya beres karena tinggal mematikan saklar lalu selesai begitu saja.", "visual_prompt": "Bagas flicking switch, dutch-angle, warm light, textured surface"},
                {"scene_id": 8, "vo": "Semua warga pulang dengan selamat tanpa penjelasan tambahan apa pun di akhir.", "visual_prompt": "Bagas walking away, wide shot, warm light, textured surface"},
            ],
        }
        errs_bad = _validate_ai_script_payload(
            bad_warung,
            source_title="Warung Kaki Lima: Sinyal Rahasia",
            source_premise="Sinyal rahasia warung kaki lima membuat semua transaksi makanan berubah aneh",
            is_series=False,
            min_words=90,
            min_scenes=9,
            expected_protagonist="Arga",
            supporting_names=["Maya"],
        )
        blob_err = " | ".join(errs_bad).lower()
        self.assertIn("hook adegan 1 dilarang", blob_err, errs_bad)
        self.assertIn("nama tempat/instansi spesifik", blob_err, errs_bad)
        self.assertIn("taruhan tempelan/acak", blob_err, errs_bad)
        self.assertIn("payoff standalone", blob_err, errs_bad)
        self.assertIn("penutup standalone wajib 2 lapis", blob_err, errs_bad)
        self.assertIn("tokoh vo", blob_err, errs_bad)
        self.assertIn("tokoh pendukung 'maya'", blob_err, errs_bad)

        qa = ScriptQAAgent()
        rep_bad = qa.evaluate(
            {"title": bad_warung["title"], "character_sheet": bad_warung["character_sheet"], "scenes": bad_warung["scenes"]},
            run_llm_audit=False,
        )
        self.assertFalse(rep_bad["hard_gates"]["director_acting_ok"], rep_bad["issues"])

        # 2. Contoh LOLOS buatan (memenuhi semua aturan up-level: <=14w/sent, 1 mekanik, pilihan sulit, twist seed, A/B)
        good_warung = {
            "title": "Warung Kaki Lima yang Menangkap Sinyal Rahasia Malam",
            "character_sheet": "Arga, 22yo young Indonesian man, messy black hair, faded olive denim jacket, cracked wristwatch",
            "bp": {"want": "lindungi warung keluarga", "twist_seed": "pelat aluminium warung"},
            "scenes": [
                {"id": 1, "vo": "Radio di warung kaki lima Arga tiba-tiba memutar suara niat jahat tamu!", "pose": "freezing mid-step raising cracked teacup listening to static", "loc": "rainy wooden street stall", "emo": "kaget", "tempo": "fast"},
                {"id": 2, "vo": "Tiap kuah mendidih, sinyal itu menyiarkan rencana licik di meja sudut.", "pose": "peering sharply past rising soup steam toward darkened corner", "loc": "steaming warung steel counter", "emo": "penasaran", "tempo": "moderate"},
                {"id": 3, "vo": "Warung warisan keluarga terancam disita bila laporan sinyal masuk petugas ketertiban.", "pose": "gripping worn wooden counter edge checking crumpled stall permit", "loc": "dimly lit corner booth", "emo": "tegang", "tempo": "moderate"},
                {"id": 4, "vo": "Tetangga sebelah muncul diam-diam sambil melirik pelat aluminium warung untuk mencuri izin.", "pose": "tilting chin sideways glaring closely at sly neighbor hand", "loc": "rain-streaked tarp entrance", "emo": "sinis", "tempo": "fast"},
                {"id": 5, "vo": "Petugas ketertiban datang membawa segel surat usai aduan palsu diterima.", "pose": "ducking slightly holding rusted ladle guarding ledger drawer", "loc": "muddy lantern street edge", "emo": "takut", "tempo": "fast"},
                {"id": 6, "vo": "Arga memeriksa sumber sinyal yang memantul tepat dari pelat aluminium tua!", "pose": "crouching down wiping thick soot off bent aluminum plate", "loc": "greasy stove side panel", "emo": "penasaran", "tempo": "moderate"},
                {"id": 7, "vo": "Kabel antena menempel di pelat panas hingga menangkap getaran niat suara.", "pose": "pinching sparking copper wire using dry kitchen towel carefully", "loc": "cracked brick stall pillar", "emo": "kaget", "tempo": "slow"},
                {"id": 8, "vo": "Arga harus memilih menghancurkan radio kenangan atau kehilangan warung selamanya.", "pose": "hesitating with trembling knuckles over glowing brass dial", "loc": "flickering amber bulb desk", "emo": "sedih", "tempo": "pause"},
                {"id": 9, "vo": "Ia nekat memecahkan tabung sinyal hingga pengakuan kotor tetangga terdengar jelas!", "pose": "slamming heavy ceramic mug shattering brass vacuum tube decisively", "loc": "wet concrete stall floor", "emo": "marah", "tempo": "fast"},
                {"id": 10, "vo": "Warung keluarga selamat, tapi suara radio ayah padam selamanya. Lu pilih jaga kenangan atau selamatkan warung? Besok jam sepuluh malam, pintu terbuka.", "pose": "cradling broken brass dial calmly watching dawn clear mist", "loc": "quiet sunlit street stall", "emo": "haru", "tempo": "slow"},
            ],
        }
        errs_good = _validate_ai_script_payload(
            good_warung,
            source_title=good_warung["title"],
            source_premise="Warung kaki lima menangkap sinyal rahasia niat tamu demi selamat dari penyitaan warung",
            is_series=False,
            min_words=110,
            min_scenes=10,
            max_words=240,
            expected_protagonist="Arga",
        )
        self.assertEqual(errs_good, [], f"Expected compliant example to pass cleanly, got: {errs_good}")

    def test_uplevel_cpns_validators_cooldown_tts_pronunciation_and_labels(self):
        from agents.history_manager import get_active_cooldown_details, update_detail_cooldowns
        from agents.script_qa import ScriptQAAgent
        from agents.telegram_sender import TelegramSenderAgent
        from agents.voiceover import format_tts_speech_pronunciation

        # A. Test kata sulit TTS + angka ke kata + jam sepuluh malam konsisten
        spoken = format_tts_speech_pronunciation("Gigi geraham sakit jam 22.00 di depan 5.000 orang membawa 7 kunci")
        self.assertIn("gigi belakang", spoken)
        self.assertIn("jam sepuluh malam", spoken)
        self.assertIn("lima ribu", spoken)
        self.assertIn("tujuh", spoken)

        # B. Test 14-day cooldown lintas 2 batch
        hdata = {"detail_cooldowns": {}, "last_batch_phrases": ["polisi bangka belitung"]}
        cds = update_detail_cooldowns(hdata, [{"title": "Kasus Polisi Bangka Belitung", "scenes": [{"voiceover": "Tes polisi bangka belitung."}]}], "2026-12-20")
        self.assertIn("polisi bangka belitung", cds)
        self.assertEqual(cds["polisi bangka belitung"]["cooldown_until"], "2027-01-03")
        self.assertIn("polisi bangka belitung", get_active_cooldown_details(hdata, as_of_date="2026-12-25"))

        # C. Contoh GAGAL CPNS (pasal fiktif, 5000 orang A1-3, want lupa dibayar, twist_seed tak ditanam, kalimat >14w, >2 koma, tegang 3x, campur aku+gue, ya/tidak)
        bad_cpns = {
            "title": "Ujian Seleksi Pegawai yang Menyembunyikan Rahasia Ruangan",
            "bp": {"want": "lolos CPNS", "twist_seed": "tambalan gigi perak"},
            "scenes": [
                {"id": 1, "vo": "Lima ribu warga langsung pingsan saat peserta tes membuka sampul soal di ruang ujian!", "emo": "tegang", "loc": "futuristic cafe hologram"},
                {"id": 2, "vo": "Saya merasa aneh sekali ketika mendengar suara dengung keras, meja bergetar, lampu padam, panik semua.", "emo": "takut", "loc": "futuristic cafe hologram"},
                {"id": 3, "vo": "Namun polisi bangka belitung memberi pasal 99 fiktif bahwa gue bakal kena denda hukuman cambuk.", "emo": "waspada", "loc": "futuristic cafe hologram"},
                {"id": 4, "vo": "Aku bingung melihat peserta lain diam tanpa berkata apa-apa di kursi kayu.", "emo": "sedih", "loc": "empty exam bench"},
                {"id": 5, "vo": "Jam berdetak tanpa henti sepanjang ruang ujian yang sangat gelap.", "emo": "netral", "loc": "dark corridor"},
                {"id": 6, "vo": "Akhirnya semuanya selesai begitu saja tanpa ada kerugian apa pun.", "emo": "lega", "loc": "bright exit gate"},
                {"id": 7, "vo": "Semua peserta keluar dari gedung ujian sambil tersenyum tenang.", "emo": "haru", "loc": "quiet lobby"},
                {"id": 8, "vo": "Mau gue bocorkan lagi kelanjutannya besok pagi?", "emo": "ceria", "loc": "sunny courtyard"},
            ],
        }
        errs_cpns = _validate_ai_script_payload(
            bad_cpns,
            source_title=bad_cpns["title"],
            source_premise="Peserta seleksi pegawai menemukan keanehan di ruang ujian",
            is_series=False,
            min_words=80,
            min_scenes=8,
            cooldown_details=get_active_cooldown_details(hdata, as_of_date="2026-12-25"),
        )
        cpns_blob = " | ".join(errs_cpns).lower()
        self.assertIn("taruhan tempelan/acak", cpns_blob, errs_cpns)
        self.assertIn("cooldown 14 hari", cpns_blob, errs_cpns)
        self.assertIn("mau tokoh", cpns_blob, errs_cpns)
        self.assertIn("twist seed", cpns_blob, errs_cpns)
        self.assertIn("pilihan sulit", cpns_blob, errs_cpns)
        self.assertIn("skala emosi", cpns_blob, errs_cpns)
        self.assertIn("> 14 kata", cpns_blob, errs_cpns)
        self.assertIn(">2 koma", cpns_blob, errs_cpns)
        self.assertIn("suara tokoh campur", cpns_blob, errs_cpns)
        self.assertIn("tiga adegan tegang", cpns_blob, errs_cpns)
        self.assertIn("kafe/hologram", cpns_blob, errs_cpns)
        self.assertIn("penutup standalone wajib 2 lapis", cpns_blob, errs_cpns)

        # D. Verifikasi label PERLU POLISH (60-74) & GAGAL VO di Telegram / Markdown
        qa = ScriptQAAgent()
        rep_mid = qa.evaluate(
            {
                "title": "Loket Ujian Pegawai",
                "source": "AI",
                "scenes": [{"scene_id": i, "voiceover": f"Ujian ruang pegawai terus bergetar aneh adegan {i}."} for i in range(1, 9)],
            },
            run_llm_audit=False,
        )
        self.assertIn("storycraft", rep_mid)
        tg = TelegramSenderAgent()
        md = tg.build_markdown_document(
            {
                "title": "Naskah Uji Label",
                "source": "AI",
                "vo_status": "failed_after_retry",
                "audio_path": None,
                "qa_report": {"score": 68, "needs_polish": True, "storycraft": {"score": 76}},
                "scenes": [{"scene_id": 1, "voiceover": "Tes."}],
            },
            idx=1, total=3,
        )
        self.assertIn("PERLU POLISH", md)
        self.assertIn("PERINGATAN VO GAGAL", md)

    def test_regenerated_ai_candidate_score_ge_60_retained_instead_of_fallback(self):
        from unittest.mock import patch
        from agents.llm_client import log_validator_rejection
        from agents.script_qa import ScriptQAAgent

        _ = log_validator_rejection
        # Simulasi Attempt 1 ditolak -> Attempt 2 berhasil menghasilkan kandidat AI skor >=60 -> WAJIB retained (source == 'AI', bukan Fallback)
        good_payload = {
            "mood_preset": "misteri_malam",
            "title": "Loket Tiket Kereta yang Menukar Tiket dengan Rahasia",
            "bp": {"want": "jaga loket", "fear": "tiket hilang", "stakes": "kehilangan loket tua", "obj": "ungkap aturan loket", "mys": "kenapa tiket bermutu suara", "sec": "suara berasal dari kunci", "clues": ["A2: getar", "A5: kunci"]},
            "eng": {"pin": "Pilih kunci atau tiket?", "reply": "Coba cek A2!", "screen": "PILIH JAWABAN LU | 22.00 WIB"},
            "scenes": [
                {"id": 1, "vo": "Mesin loket tiket kereta malam mendadak mencetak karcis berisi pengakuan rahasia penumpang di depanku!", "pose": "rearing back startled clutching glowing paper ticket strip", "loc": "dimly lit ticket booth", "emo": "kaget", "tempo": "fast"},
                {"id": 2, "vo": "Setiap kali Arga menekan tuas loket, karcis bergetar menagih satu rahasia penumpang sebelum pintu peron terbuka.", "pose": "leaning sharply peering through scratched ticket glass window", "loc": "brass counter window ledge", "emo": "penasaran", "tempo": "moderate"},
                {"id": 3, "vo": "Kalau satu tiket gagal dicetak malam ini, loket tua tempat Arga mencari makan akan digembok petugas peron.", "pose": "rubbing tired brow gripping worn brass booth keys tightly", "loc": "cramped wooden ticket cubicle", "emo": "tegang", "tempo": "moderate"},
                {"id": 4, "vo": "Seorang penumpang asing melempar koin retak agar mesin loket membatalkan aturan penukaran rahasia itu.", "pose": "holding dented silver coin upward under cold lamp beam", "loc": "shadowed tiled waiting hall", "emo": "waspada", "tempo": "fast"},
                {"id": 5, "vo": "Tetapi semakin dipaksa, suara kunci mesin loket membesar mengguncang loket hingga alarm darurat berbunyi.", "pose": "bracing both palms firmly against shaking metal desk edge", "loc": "vibrating booth steel counter", "emo": "takut", "tempo": "fast"},
                {"id": 6, "vo": "Arga akhirnya sadar kunci utama loket menyangkut di karcis pertamanya yang rusak sejak tiga bulan lalu.", "pose": "crouching down prying jammed torn paper out ink roller", "loc": "open iron machine tray", "emo": "realisasi", "tempo": "moderate"},
                {"id": 7, "vo": "Untuk menghentikan tagihan suara di mesin loket, ia harus merobek tiket janji terakhir milik ibunya.", "pose": "pinching faded folded ticket trembling over warm desk lamp", "loc": "warm amber booth lamp corner", "emo": "sedih", "tempo": "slow"},
                {"id": 8, "vo": "Meski berat hati, Arga merobek kertas itu dan kehilangan satu-satunya suara kenangan di loket selamanya.", "pose": "tearing aged ticket slowly watching pale ash drift downward", "loc": "quiet dust-filled ticket hall", "emo": "haru", "tempo": "pause"},
                {"id": 9, "vo": "Petugas membuka gembok saat semua karcis kembali normal di meja. Berani tukar kenangan demi menjaga kerjaan?", "pose": "exhaling steady relief locking quiet counter shutters for night", "loc": "empty dawn station platform", "emo": "lega", "tempo": "slow"},
                {"id": 10, "vo": "Itulah harga jujur menjaga loket malam ini agar tak lagi memakan korban. Besok jam sepuluh malam, pintu lain kebuka.", "pose": "turning calmly stepping out glass booth into cool morning", "loc": "sunlit concrete station exit", "emo": "netral", "tempo": "moderate"},
            ],
        }

        sw = ScriptwriterAgent()
        qa = ScriptQAAgent()
        idea = {
            "id": "loket_test",
            "format": "pov_first",
            "title": "Loket Tiket Kereta yang Menukar Tiket dengan Rahasia",
            "niche": "Misteri",
            "premise": "Loket tiket mencetak rahasia penumpang demi menjaga loket tetap buka.",
            "default_voice": "male_energetic",
        }
        with patch.object(sw.llm, "call_json", return_value=good_payload):
            pkg = sw.write_standalone_script(idea, allow_ai=True, duration_variant="B", recent_fingerprints=[], sent_titles=[], recent_visual_fingerprints=[])
        rep = qa.evaluate(pkg, run_llm_audit=False)
        self.assertEqual(pkg.get("source"), "AI")
        self.assertGreaterEqual(rep["score"], 60, rep)


if __name__ == "__main__":
    unittest.main()
