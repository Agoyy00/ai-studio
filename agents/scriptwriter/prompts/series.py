"""Prompt builder untuk naskah Serial (per_part / full_arc)."""


def build_series_prompt(
    *,
    title: str,
    niche: str,
    char_bible: str,
    part_num: int,
    total_parts: int,
    is_full_arc: bool,
    is_climax_part: bool,
    summary: str,
    last_cliff: str,
    open_loops: list,
    next_part_word: str,
    is_compact: bool,
) -> str:
    """Susun prompt serial per_part / full_arc ringkas atau penuh."""
    if is_full_arc:
        arc_instruction = (
            f"Buat naskah SERIAL PANJANG UTUH durasi 1:30-1:50 (tepat 12-13 adegan, masing-masing 14-18 kata) untuk '{title}' dengan klimaks akhir tuntas!"
        )
    else:
        continuity = (
            f"Ini PART {part_num}/{total_parts}.\nRingkasan Part lalu:\n{summary}\n"
            f"Cliffhanger terakhir: {last_cliff}\nOpen Loops sebelumnya: {open_loops}\n"
            "Adegan 1 WAJIB menyambung detik terakhir Part lalu dan tetapkan OBJEKTIF spesifik episode ini!"
            if part_num > 1 and summary
            else f"Ini PART 1/{total_parts}. Bangun dunia unik, tetapkan OBJEKTIF awal tokoh, lempar bahaya mendadak, dan tanam kejanggalan di akhir!"
        )
        ending_rule = (
            "PART KLIMAKS TERAKHIR: Tuntaskan seluruh misteri & kejanggalan dari Part 1 secara memuaskan."
            if is_climax_part
            else (
                "WAJIB KEJANGGALAN PEMBEKAS DI AKHIR: Tutup adegan terakhir dengan kejanggalan spesifik + pertanyaan + "
                f"'Lanjut Part {next_part_word}?'."
            )
        )
        arc_instruction = (
            f"Buat NASKAH SERIAL PART {part_num}/{total_parts} durasi 1:20-1:50 (tepat 12 adegan, total WAJIB 185-215 kata VO bersih).\n"
            f"{continuity}\n{ending_rule}"
        )

    if is_compact:
        return (
            f"{arc_instruction}\n"
            "ATURAN MUTLAK JUMLAH ADEGAN: Array `scenes` WAJIB berisi TEPAT 12 objek (`id` 1 sampai 12, DILARANG kurang!), total ~185-215 kata.\n"
            f"Judul Serial: {title} ({niche}) | Tokoh: {char_bible[:140]}\n"
            "Checklist:\n"
            "1. POV 'gue', 100% Bahasa Indonesia alami (nol singkatan/typo/kata asing). Kata kunci judul Serial wajib muncul di VO.\n"
            "2. Variasi `tempo` (`fast`/`moderate`/`slow`/`pause`) & `emo` (`penasaran`,`waspada`,`tegang`,`kaget`,`takut`,`sedih`,`haru`,`lega`,`marah`,`sinis`,`ceria`,`netral`), `[jeda 0.45s]` sebelum kejutan.\n"
            + ("3. Adegan terakhir menuntaskan konflik dengan bukti nyata.\n" if is_climax_part else f"3. Adegan terakhir kejanggalan pembekas + pertanyaan + 'Lanjut Part {next_part_word}?'.\n")
            + "4. `pose` (4-7 kata) & `loc` (3-5 kata) WAJIB BAHASA INGGRIS murni.\n"
            "Kembalikan JSON valid padat:\n"
            "{\"mood_preset\":\"misteri_malam\",\"episode_title\":\"...\",\"bp\":{\"want\":\"<=6 kata\",\"fear\":\"<=6 kata\",\"stakes\":\"<=6 kata\",\"obj\":\"<=8 kata\",\"mys\":\"<=8 kata\",\"sec\":\"<=8 kata\",\"clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"],\"anomaly\":\"<=10 kata\"},"
            "\"scenes\":[{\"id\":1,\"vo\":\"15-17 kata\",\"pose\":\"4-7 English words\",\"loc\":\"3-5 English words\",\"emo\":\"penasaran\",\"tempo\":\"fast\"}]} "
            "(ULANGI objek scene untuk seluruh `id` 1..12!)"
        )

    return (
        f"{arc_instruction}\n"
        f"Judul Serial: {title} ({niche})\n"
        f"Story Bible Karakter Tetap (KUNCI PERSIS di setiap visual_prompt): {char_bible}\n\n"
        "CHECKLIST CERITA & PRODUKSI:\n"
        "- Isi `story_blueprint` (`protagonist_profile`, `ending_secret` + 2 `planted_clues`, `scene_causal_chain`, `main_objective`, `central_mystery`, 4 `plot_progression`"
        + ("" if is_climax_part else ", `lingering_anomaly`")
        + ").\n"
        "- Sumber info jelas; tokoh bernama berfungsi; hubungan penting hadir <= Adegan 4; emosi lewat tindakan spesifik.\n"
        "1. POV ('gue', 'lu') 100% Bahasa Indonesia lisan alami, nol singkatan/kata asing; variasi kalimat panjang-pendek & 12 emosi baku (~60% `netral`, Hook intensity >=0.7, Klimaks tertinggi), lengkapi `vo_segments`.\n"
        "2. `acting_beats` 1-to-1 per gerakan `[CUE ...]` & jeda `[jeda 0.35s]`, two-shot hanya 2 subjek, lengkap dengan `pacing_map` & `highlight_map`.\n"
        "3. `visual_prompt` 100% BAHASA INGGRIS (NO hex #RRGGBB!) khusus adegan itu + `3D stylized cinematic animation, vertical 9:16 portrait video`.\n"
        + ("4. Adegan terakhir menuntaskan seluruh konflik.\n" if is_climax_part else f"4. Adegan terakhir wajib kejanggalan + pertanyaan + 'Lanjut Part {next_part_word}?' bervisual ultra close-up before blackout.\n")
        + "Kembalikan HANYA JSON object valid:\n"
        "{\"mood_preset\":\"misteri_malam\",\"episode_title\":\"...\",\"premise\":\"...\",\"hook_3s\":\"...\",\"visual_concept\":\"...\","
        "\"story_blueprint\":{\"protagonist_profile\":{\"want\":\"...\",\"fear\":\"...\",\"stakes\":\"...\"},\"ending_secret\":{\"secret\":\"...\",\"planted_clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"]}," + ("" if is_climax_part else "\"lingering_anomaly\":\"...\",") + "\"scene_causal_chain\":[\"Adegan 1: ...\",\"Adegan 2: ...\"],\"main_objective\":\"...\",\"central_mystery\":\"...\",\"plot_progression\":[\"1. Setup & Objektif: ...\",\"2. Clue & Hambatan: ...\",\"3. Aksi Menuju Objektif: ...\",\"4. " + ("Klimaks & Resolusi Tuntas" if is_climax_part else "Klimaks, Kejanggalan & Cliffhanger") + ": ...\"]},"
        "\"psychology_note\":\"...\",\"part_summary\":\"...\",\"open_loop\":\"...\",\"cliffhanger\":\"...\","
        "\"pacing_map\":[{\"scene_id\":1,\"tempo\":\"fast\",\"est_sec\":7.5,\"emotion\":\"penasaran\",\"focus\":\"hook pembuka\"}],"
        "\"highlight_map\":{\"emotion_curve\":\"Penasaran -> netral -> tegang -> kaget -> penasaran\",\"story_highlight\":\"Adegan 10 — ...\",\"scene_highlights\":[\"Adegan 1 — ...\",\"Adegan 10 — ...\"],\"spotlights\":[\"Adegan 2 — ... (payoff: Adegan 10)\"]},"
        "\"voice_cast\":{\"narator\":{\"gender\":\"male\",\"age\":\"young\",\"tone\":\"ekspresif\"}},"
        "\"vo_segments\":[{\"scene_id\":1,\"scene\":1,\"speaker\":\"narator\",\"text\":\"...\",\"emotion\":\"penasaran\",\"intensity\":0.8,\"intonation\":\"naik di akhir\",\"emphasis\":[\"kata_kunci\"],\"pause_before_ms\":0,\"pause_after_ms\":600,\"rate\":\"+5%\",\"pitch\":\"+3Hz\"}],"
        "\"scenes\":[{\"scene_id\":1,\"tone\":\"hook\",\"context_shift\":false,"
        "\"voiceover\":\"... [CUE 1: EXPR: SHOCK, ...] ... [CUE 2: EXPR: PANIC, ...].\","
        "\"acting_beats\":[\"Beat 1 (0.0s-2.5s): Bahu 3/4 20 derajat...\",\"Beat 2 (2.5s-5.5s): Hold 0.3s...\"],"
        "\"camera_shot\":\"...\",\"camera_angle\":\"...\",\"camera_lens\":\"...\",\"camera_motion\":\"...\",\"env_specs\":\"...\",\"lighting_specs\":\"...\",\"shadow_specs\":\"...\",\"lighting_props_env\":\"...\","
        "\"sfx_beats\":[\"[rel:0.15] ...\",\"[rel:0.65] ...\"],\"transition_cut\":\"Hard Cut\",\"visual_prompt\":\"...\"}]}"
    )
