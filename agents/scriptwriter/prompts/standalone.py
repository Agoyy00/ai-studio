"""Prompt builder untuk naskah Standalone (Dual-Scope POV 'Gue' / Narator Orang Ketiga)."""


def build_standalone_prompt(
    *,
    title: str,
    niche: str,
    premise: str,
    dur_cfg: dict,
    is_compact: bool,
    is_narrator: bool,
    rot_char: dict,
    recent_char_names: str,
    taken_series_names: set,
    blocked_motifs: str,
    avoid_ctx: str,
    archetype_pick: str,
    motif_hint: str,
    idea: dict,
) -> str:
    """Susun prompt standalone ringkas (compact <1000 token) atau penuh tanpa instruksi duplikat/kontradiktif."""
    pov_rule = (
        "Sudut pandang NARATOR ORANG KETIGA (nama tokoh + 'ia'/'dia', DILARANG pakai 'gue'/'lu'/'aku')."
        if is_narrator
        else "Sudut pandang POV ORANG PERTAMA ('gue', 'lu'), santai namun tajam."
    )

    if is_compact:
        n_req = int(dur_cfg.get("scene_count", 12))
        return (
            f"Buat 1 naskah short movie {dur_cfg['label']}.\n"
            f"ATURAN MUTLAK JUMLAH ADEGAN: Array JSON `scenes` WAJIB berisi TEPAT {n_req} objek (`id` 1 sampai {n_req}, TIDAK BOLEH kurang!), "
            f"dengan total gabungan kata `vo` = {dur_cfg['target_words']} kata (masing-masing adegan ~13-17 kata VO bersih).\n"
            f"Judul & Premis: {title} ({niche}) — {premise}\n"
            f"Tokoh: {rot_char['name']} (DILARANG Nadia/Raka/Bimo/{recent_char_names or '-'}).\n"
            + (f"BLOKIR tema lama: {blocked_motifs}\n" if blocked_motifs else "")
            + "Checklist wajib:\n"
            f"1. {pov_rule} 100% Bahasa Indonesia alami (nol singkatan/typo/kata asing/klise gedung arsip/pusaran ungu).\n"
            f"2. Kata kunci judul & premis wajib muncul di VO. Retensi (§10C/10E): hook mustahil di Adegan 1 (NO kata 'subscribe' di Adegan 1-2), "
            f"re-hook baru tiap 2 adegan, tanam 1 pertanyaan di adegan tengah, sisipkan motif visual '{motif_hint}' sekilas.\n"
            "3. Ending 3 lapis di adegan terakhir: payoff tuntas + pertanyaan komen biner spesifik (bukan 'gimana menurut kalian') + janji besok jam sepuluh malam.\n"
            "4. Variasikan `tempo` (`fast`/`moderate`/`slow`/`pause`, jangan 3x sama berturut) & `emo` (`penasaran`,`waspada`,`tegang`,`kaget`,`takut`,`sedih`,`haru`,`lega`,`marah`,`sinis`,`ceria`,`netral`).\n"
            "5. `pose` (4-7 kata) & `loc` (3-5 kata) WAJIB BAHASA INGGRIS murni khusus adegan itu.\n"
            "Kembalikan JSON valid padat:\n"
            "{\"mood_preset\":\"misteri_malam\",\"title\":\"...\",\"bp\":{\"want\":\"<=6 kata\",\"fear\":\"<=6 kata\",\"stakes\":\"<=6 kata\",\"obj\":\"<=8 kata\",\"mys\":\"<=8 kata\",\"sec\":\"<=8 kata\",\"clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"]},"
            "\"eng\":{\"pin\":\"pertanyaan komentar spesifik?\",\"reply\":\"pertanyaan lanjutan?\",\"screen\":\"PILIH JAWABAN LU | 22.00 WIB\"},"
            f"\"scenes\":[{{\"id\":1,\"vo\":\"13-17 kata\",\"pose\":\"4-7 English words\",\"loc\":\"3-5 English words\",\"emo\":\"penasaran\",\"tempo\":\"fast\"}}]}} "
            f"(ULANGI pola objek scene ini untuk seluruh `id` 1..{n_req}!)"
        )

    char_directive = (
        "IDENTITAS TOKOH WAJIB (§5 & §6):\n"
        f"- Pakai tokoh berbeda minimal 4/7 sumbu: `{rot_char['character_sheet']}` "
        f"(ID: {rot_char['character_sheet_id']}; Kepribadian: {rot_char['personality']}; Suara: {rot_char['voice_profile']['desc']}).\n"
        f"- DILARANG nama Nadia, Raka, Bimo, tokoh terbaru ({recent_char_names or 'tidak ada'}), atau nama serial ({', '.join(sorted(taken_series_names)) or 'kosong'}).\n"
        "- Salin blok `character_sheet` IDENTIK di setiap `visual_prompt` adegan.\n"
    )
    return (
        f"Buat 1 NASKAH SHORT MOVIE {dur_cfg['label']} (tepat {dur_cfg['scene_count']} adegan, total {dur_cfg['target_words']} kata) untuk YouTube Shorts.\n"
        f"Tema: {title} ({niche}) — {premise}\n"
        f"{char_directive}"
        f"Arketipe: {archetype_pick} (konflik & twist harus lahir langsung dari '{premise}').\n"
        + (f"Arah kreativitas: {idea.get('creative_angle')}\n" if idea.get("creative_angle") else "")
        + (f"Konteks tren terkini: {idea.get('trend_inspiration')}\n" if idea.get("trend_inspiration") else "")
        + (f"BLOKIR tema lama: {blocked_motifs}\n" if blocked_motifs else "")
        + (f"Hindari judul/cerita lama: {avoid_ctx}\n" if avoid_ctx else "")
        + (f"Topik custom user: {idea.get('custom_topic')}\n" if idea.get("is_custom") else "")
        + "ANTI-CLICHE: Hindari klise gedung arsip tua, brankas kakek, pusaran ungu di lapangan, rekan pembakar berkas, papan skor stadion.\n"
        "CHECKLIST CERITA & BLUEPRINT:\n"
        "- Isi `story_blueprint` (`protagonist_profile`: want/fear/stakes; `ending_secret`: secret + 2 planted_clues; `scene_causal_chain`; `main_objective`; `central_mystery`; 4 langkah `plot_progression`).\n"
        "- Kata kunci judul & premis wajib muncul di VO; sumber info tokoh jelas; relasi penting hadir <= Adegan 4; emosi lewat tindakan spesifik.\n"
        f"- Retensi (§10C/10E): hook mustahil tanpa CTA subscribe di 10s awal; re-hook ±5/12/20/35s; 1 pertanyaan tengah (±25-35s); motif '{motif_hint}' di awal/akhir; ending 3 lapis (payoff tuntas + pertanyaan biner spesifik + janji 'Besok jam sepuluh malam...').\n"
        "CHECKLIST PRODUKSI & VISUAL:\n"
        f"1. {pov_rule} Bahasa Indonesia lisan natural, nol singkatan chat & nol kata asing/gibberish; sisipkan `[jeda 0.45s]` sebelum kejutan & jeda antar gerakan dalam `[CUE 1: EXPR: ...]`. Variasikan panjang kalimat & pakai ~60% `netral` / ~40% dari 12 emosi baku (`penasaran`,`waspada`,`tegang`,`kaget`,`takut`,`sedih`,`haru`,`lega`,`marah`,`sinis`,`ceria`,`netral`).\n"
        "2. Lengkapi `pacing_map` (variasi `fast/moderate/slow/pause`, jangan 3x berturut-turut sama), `highlight_map` (1 `story_highlight` + spotlights ber-payoff), `voice_cast` (<=3 suara), & `vo_segments` (dialog <=40%, Hook intensity >=0.7).\n"
        "3. `acting_beats` 1-to-1 per gerakan VO; two-shot hanya untuk 2 subjek; `visual_prompt` 100% BAHASA INGGRIS (NO hex #RRGGBB!) hanya untuk lokasi/waktu/cuaca/properti adegan itu + `3D stylized cinematic animation, vertical 9:16 portrait video`.\n"
        "Kembalikan HANYA JSON valid:\n"
        "{\"mood_preset\":\"misteri_malam\",\"title\":\"...\",\"premise\":\"...\",\"hook_3s\":\"...\",\"visual_concept\":\"...\",\"character_sheet\":\"...\","
        "\"story_blueprint\":{\"protagonist_profile\":{\"want\":\"...\",\"fear\":\"...\",\"stakes\":\"...\"},\"ending_secret\":{\"secret\":\"...\",\"planted_clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"]},\"scene_causal_chain\":[\"Adegan 1: ...\",\"Adegan 2: ...\"],\"main_objective\":\"...\",\"central_mystery\":\"...\",\"plot_progression\":[\"1. Setup & Objektif: ...\",\"2. Clue & Hambatan: ...\",\"3. Aksi Menuju Objektif: ...\",\"4. Klimaks & Jawaban: ...\"]},"
        "\"pacing_map\":[{\"scene_id\":1,\"tempo\":\"fast\",\"est_sec\":7.5,\"emotion\":\"penasaran\",\"focus\":\"anomali pembuka\"}],"
        "\"highlight_map\":{\"emotion_curve\":\"Penasaran -> curiga -> tegang -> kejut -> lega\",\"story_highlight\":\"Adegan 9 — ...\",\"scene_highlights\":[\"Adegan 1 — ...\",\"Adegan 9 — ...\"],\"spotlights\":[\"Adegan 2 — ... (payoff: Adegan 9)\"]},"
        "\"voice_cast\":{\"narator\":{\"gender\":\"male\",\"age\":\"young\",\"tone\":\"ekspresif\"}},"
        "\"vo_segments\":[{\"scene_id\":1,\"scene\":1,\"speaker\":\"narator\",\"text\":\"...\",\"emotion\":\"penasaran\",\"intensity\":0.8,\"intonation\":\"naik di akhir\",\"emphasis\":[\"kata_aneh\"],\"pause_before_ms\":0,\"pause_after_ms\":600,\"rate\":\"+5%\",\"pitch\":\"+3Hz\"}],"
        "\"scenes\":[{\"scene_id\":1,\"tone\":\"hook\",\"context_shift\":false,"
        "\"voiceover\":\"Kalimat [CUE 1: EXPR: SUSPICIOUS, lirik ke pintu] lanjutan [CUE 2: EXPR: SHOCK, tersentak].\","
        "\"acting_beats\":[\"Beat 1 (0.0s-2.5s): Bahu 3/4 20 derajat...\",\"Beat 2 (2.5s-5.5s): Hold 0.3s...\"],"
        "\"camera_shot\":\"...\",\"camera_angle\":\"...\",\"camera_lens\":\"...\",\"camera_motion\":\"...\",\"env_specs\":\"...\",\"lighting_specs\":\"...\",\"shadow_specs\":\"...\",\"lighting_props_env\":\"...\","
        "\"sfx_beats\":[\"[rel:0.15] ...\",\"[rel:0.60] ...\"],\"transition_cut\":\"Hard Cut\",\"visual_prompt\":\"...\"}]}"
    )
