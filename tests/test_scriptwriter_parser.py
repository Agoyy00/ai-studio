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
                {"scene_id": i, "vo": f"Jam dinding ruang rapat berputar terbalik tepat saat pukul sepuluh adegan {i} mulai berjalan cepat."}
                for i in range(1, 9)
            ] + [
                {"scene_id": 9, "vo": "Akhirnya jam dinding ruang rapat itu retak membayar harga waktu yang hilang. Pilih ulang waktu atau tutup selamanya? Besok jam sepuluh malam, pintu kebuka."}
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
        self.assertIn("WAJIB TEPAT 12 objek", p_standalone)
        self.assertLess(len(p_standalone), 1600)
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
        self.assertIn("taruhan acak", blob_err, errs_bad)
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

        # 2. Contoh LOLOS buatan (memenuhi Rules 1-8)
        good_warung = {
            "title": "Warung Kaki Lima yang Menangkap Sinyal Rahasia Malam",
            "character_sheet": "Arga, 22yo young Indonesian man, messy black hair, faded olive denim jacket, cracked wristwatch",
            "scenes": [
                {"id": 1, "vo": "Speaker radio di warung kaki lima milik Arga mendadak memutar suara transaksi sinyal yang belum terjadi!", "pose": "freezing mid-step raising cracked teacup listening to static", "loc": "rainy wooden street stall", "emo": "kaget", "tempo": "fast"},
                {"id": 2, "vo": "Setiap kali panci kuah mendidih, sinyal frekuensi rendah itu langsung menyiarkan niat jahat tamu di meja sudut.", "pose": "peering sharply past rising soup steam toward darkened corner", "loc": "steaming warung steel counter", "emo": "waspada", "tempo": "moderate"},
                {"id": 3, "vo": "Arga tahu warung kaki lima satu-satunya warisan keluarga bakal disita kalau laporan sinyal palsu masuk ke petugas ketertiban.", "pose": "gripping worn wooden counter edge checking crumpled stall permit", "loc": "dimly lit corner booth", "emo": "tegang", "tempo": "moderate"},
                {"id": 4, "vo": "Seorang tetangga sebelah datang memesan, sementara sinyal di speaker membocorkan rencana kotornya mencuri izin warung!", "pose": "tilting chin sideways glaring closely at sly neighbor hand", "loc": "rain-streaked tarp entrance", "emo": "sinis", "tempo": "fast"},
                {"id": 5, "vo": "Petugas ketertiban sudah berdiri di ujung jalan membawa surat segel setelah menerima aduan warga yang dipalsukan.", "pose": "ducking slightly holding rusted ladle guarding ledger drawer", "loc": "muddy lantern street edge", "emo": "takut", "tempo": "fast"},
                {"id": 6, "vo": "Demi membuktikan bukan tipuan, Arga mencari penyebab frekuensi aneh yang memantul tepat dari pelat nomor warung tua!", "pose": "crouching down wiping thick soot off bent aluminum plate", "loc": "greasy stove side panel", "emo": "penasaran", "tempo": "moderate"},
                {"id": 7, "vo": "Kabel antena tua ternyata menempel di pelat besi panas sehingga mengubah getaran sinyal radio menjadi rekaman langsung.", "pose": "pinching sparking copper wire using dry kitchen towel carefully", "loc": "cracked brick stall pillar", "emo": "kaget", "tempo": "slow"},
                {"id": 8, "vo": "Tapi kalau kabel sinyal itu diputus untuk bukti ke petugas ketertiban, radio terakhir peninggalan ayahnya hancur selamanya.", "pose": "hesitating with trembling knuckles over glowing brass dial", "loc": "flickering amber bulb desk", "emo": "sedih", "tempo": "pause"},
                {"id": 9, "vo": "Arga tetap nekat memecahkan tabung sinyal di depan tetangga sebelah hingga pengakuan kotor mereka terekam jelas!", "pose": "slamming heavy ceramic mug shattering brass vacuum tube decisively", "loc": "wet concrete stall floor", "emo": "marah", "tempo": "fast"},
                {"id": 10, "vo": "Warung selamat dari segel, meski Arga harus kehilangan suara radio kenangan yang padam dan retak selamanya malam ini. Jika lu jadi Arga, lebih baik membungkam sinyal demi kenangan atau memecahkannya demi menyelamatkan warung? Besok jam sepuluh malam, pintu warung lain terbuka.", "pose": "cradling broken brass dial calmly watching dawn clear mist", "loc": "quiet sunlit street stall", "emo": "haru", "tempo": "slow"},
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
