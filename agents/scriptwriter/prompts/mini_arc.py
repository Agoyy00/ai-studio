"""Prompt builder khusus Mini-Arc 3 Part (terstruktur per Part 1/2/3 + ringkas untuk model gratis)."""


def build_mini_arc_prompt(
    *,
    title: str,
    niche: str,
    char_bible: str,
    part_num: int,
    summary: str,
    last_cliff: str,
    open_loops: list,
    part1_context: dict = None,
    is_compact: bool = False,
) -> str:
    """Susun prompt Mini-Arc Part 1/2/3 durasi 55-75s (11 adegan, 140-170 kata)."""
    if part_num == 1:
        arc_instruction = (
            "Buat MINI-ARC PART 1/3 durasi 55-75 detik (tepat 11 adegan, total WAJIB 140-170 kata VO bersih). "
            "WAJIB ramah penonton baru (hook mustahil + aturan main + taruhan personal, NO kata 'subscribe' di awal), "
            "payoff mini di tengah, lalu akhiri CLIFFHANGER PERTANYAAN SPESIFIK (bukan potong tengah adegan/bukan 'bersambung') + 'Part dua besok jam sepuluh'."
        )
    elif part_num == 2:
        p1_ctx_line = ""
        if isinstance(part1_context, dict) and part1_context.get("premise"):
            p1_ctx_line = f"Premis Part 1: {part1_context['premise']} | Blueprint Part 1: {str(part1_context.get('story_blueprint', {}))[:240]}\n"
        arc_instruction = (
            "Buat MINI-ARC PART 2/3 durasi 55-75 detik (tepat 11 adegan, total WAJIB 140-170 kata VO bersih).\n"
            f"Ringkasan Part 1: {summary}\nCliffhanger Part 1: {last_cliff}\n{p1_ctx_line}"
            "Adegan 1 WAJIB recap maks 1 kalimat menyatu dengan hook ('Kemarin gue ..., sekarang ...'; DILARANG 'di episode sebelumnya' / 'Melanjutkan detik tadi'), "
            "eskalasi harga naik + pihak lain ikut campur + aturan punya pengecualian, dan akhiri titik terendah/pembalikan fakta + CLIFFHANGER PERTANYAAN SPESIFIK + 'Part tiga besok jam sepuluh'."
        )
    else:
        arc_instruction = (
            "Buat MINI-ARC PART 3/3 (TAMAT) durasi 55-75 detik (tepat 11 adegan, total WAJIB 140-170 kata VO bersih).\n"
            f"Ringkasan Part 1-2: {summary}\nCliffhanger Part 2: {last_cliff}\nOpen loops WAJIB dijawab tuntas: {open_loops}\n"
            "Adegan 1 recap maks 1 kalimat menyatu hook ('Kemarin ..., malam ini ...'), konfrontasi klimaks + jawab tuntas SEMUA pertanyaan Part 1-2, "
            "tutup ending 3 lapis: payoff -> pertanyaan komentar spesifik -> janji besok jam sepuluh malam."
        )

    is_climax = part_num >= 3
    next_w = "dua" if part_num == 1 else "tiga"

    if is_compact:
        return (
            f"{arc_instruction}\n"
            "ATURAN MUTLAK JUMLAH ADEGAN: Array `scenes` WAJIB berisi TEPAT 11 objek (`id` 1 sampai 11, DILARANG kurang!), total ~140-170 kata.\n"
            f"Judul Arc: {title} ({niche}) | Tokoh: {char_bible[:140]}\n"
            "Checklist:\n"
            "1. POV 'gue', 100% Bahasa Indonesia alami (nol singkatan/typo/kata asing). Kata kunci judul Arc wajib muncul di VO.\n"
            "2. Variasi `tempo` (`fast`/`moderate`/`slow`/`pause`) & `emo` (`penasaran`,`waspada`,`tegang`,`kaget`,`takut`,`sedih`,`haru`,`lega`,`marah`,`sinis`,`ceria`,`netral`), `[jeda 0.45s]` sebelum kejutan.\n"
            + ("3. Adegan terakhir menuntaskan konflik dengan pertanyaan komentar + janji besok jam sepuluh.\n" if is_climax else f"3. Adegan terakhir kejanggalan + pertanyaan spesifik + 'Part {next_w} besok jam sepuluh'.\n")
            + "4. `pose` (4-7 kata) & `loc` (3-5 kata) WAJIB BAHASA INGGRIS murni.\n"
            "Kembalikan JSON valid padat:\n"
            "{\"mood_preset\":\"misteri_malam\",\"episode_title\":\"...\",\"bp\":{\"want\":\"<=6 kata\",\"fear\":\"<=6 kata\",\"stakes\":\"<=6 kata\",\"obj\":\"<=8 kata\",\"mys\":\"<=8 kata\",\"sec\":\"<=8 kata\",\"clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"],\"anomaly\":\"<=10 kata\"},"
            "\"scenes\":[{\"id\":1,\"vo\":\"12-15 kata\",\"pose\":\"4-7 English words\",\"loc\":\"3-5 English words\",\"emo\":\"penasaran\",\"tempo\":\"fast\"}]} "
            "(ULANGI objek scene untuk seluruh `id` 1..11!)"
        )

    return (
        f"{arc_instruction}\n"
        f"Judul Arc: {title} ({niche})\n"
        f"Story Bible Karakter Tetap (KUNCI PERSIS di setiap visual_prompt): {char_bible}\n\n"
        "CHECKLIST CERITA & PRODUKSI:\n"
        "- Isi `story_blueprint` (`protagonist_profile`, `ending_secret` + 2 `planted_clues`, `scene_causal_chain`, `main_objective`, `central_mystery`, 4 `plot_progression`"
        + ("" if is_climax else ", `lingering_anomaly`")
        + ").\n"
        "- Sumber info jelas; tokoh bernama berfungsi; relasi penting <= Adegan 4; emosi lewat tindakan spesifik.\n"
        "1. POV ('gue', 'lu') 100% Bahasa Indonesia alami, nol singkatan/kata asing; variasi kalimat panjang-pendek & 12 emosi baku, lengkapi `vo_segments`.\n"
        "2. `acting_beats` 1-to-1 per gerakan `[CUE ...]` & jeda `[jeda 0.35s]`, two-shot hanya 2 subjek, lengkap dengan `pacing_map` & `highlight_map`.\n"
        "3. `visual_prompt` 100% BAHASA INGGRIS (NO hex #RRGGBB!) khusus adegan itu + `3D stylized cinematic animation, vertical 9:16 portrait video`.\n"
        "Kembalikan HANYA JSON object valid:\n"
        "{\"mood_preset\":\"misteri_malam\",\"episode_title\":\"...\",\"premise\":\"...\",\"hook_3s\":\"...\",\"visual_concept\":\"...\","
        "\"story_blueprint\":{\"protagonist_profile\":{\"want\":\"...\",\"fear\":\"...\",\"stakes\":\"...\"},\"ending_secret\":{\"secret\":\"...\",\"planted_clues\":[\"Adegan 2: ...\",\"Adegan 5: ...\"]}," + ("" if is_climax else "\"lingering_anomaly\":\"...\",") + "\"scene_causal_chain\":[\"Adegan 1: ...\",\"Adegan 2: ...\"],\"main_objective\":\"...\",\"central_mystery\":\"...\",\"plot_progression\":[\"1. Setup & Objektif: ...\",\"2. Clue & Hambatan: ...\",\"3. Aksi Menuju Objektif: ...\",\"4. " + ("Klimaks & Resolusi Tuntas" if is_climax else "Klimaks & Pertanyaan Spesifik") + ": ...\"]},"
        "\"psychology_note\":\"...\",\"part_summary\":\"...\",\"open_loop\":\"...\",\"cliffhanger\":\"...\","
        "\"pacing_map\":[{\"scene_id\":1,\"tempo\":\"fast\",\"est_sec\":6.0,\"emotion\":\"penasaran\",\"focus\":\"hook pembuka\"}],"
        "\"highlight_map\":{\"emotion_curve\":\"Penasaran -> netral -> tegang -> kaget -> penasaran\",\"story_highlight\":\"Adegan 9 — ...\",\"scene_highlights\":[\"Adegan 1 — ...\",\"Adegan 9 — ...\"],\"spotlights\":[\"Adegan 2 — ... (payoff: Adegan 9)\"]},"
        "\"voice_cast\":{\"narator\":{\"gender\":\"male\",\"age\":\"young\",\"tone\":\"ekspresif\"}},"
        "\"vo_segments\":[{\"scene_id\":1,\"scene\":1,\"speaker\":\"narator\",\"text\":\"...\",\"emotion\":\"penasaran\",\"intensity\":0.8,\"intonation\":\"naik di akhir\",\"emphasis\":[\"kata_kunci\"],\"pause_before_ms\":0,\"pause_after_ms\":600,\"rate\":\"+5%\",\"pitch\":\"+3Hz\"}],"
        "\"scenes\":[{\"scene_id\":1,\"tone\":\"hook\",\"context_shift\":false,"
        "\"voiceover\":\"... [CUE 1: EXPR: SHOCK, ...] ... [CUE 2: EXPR: PANIC, ...].\","
        "\"acting_beats\":[\"Beat 1 (0.0s-2.5s): Bahu 3/4 20 derajat...\",\"Beat 2 (2.5s-5.5s): Hold 0.3s...\"],"
        "\"camera_shot\":\"...\",\"camera_angle\":\"...\",\"camera_lens\":\"...\",\"camera_motion\":\"...\",\"env_specs\":\"...\",\"lighting_specs\":\"...\",\"shadow_specs\":\"...\",\"lighting_props_env\":\"...\","
        "\"sfx_beats\":[\"[rel:0.15] ...\",\"[rel:0.65] ...\"],\"transition_cut\":\"Hard Cut\",\"visual_prompt\":\"...\"}]}"
    )
