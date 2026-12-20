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
        end_line = (
            "A11 jawab `want` dengan pilihan sulit & payoff berbayar + tanya A/B 'Lu pilih X atau Y?' + janji besok jam sepuluh malam."
            if is_climax
            else f"A11 tutup kejanggalan + tanya A/B + 'Part {next_w} besok jam sepuluh malam'."
        )
        return (
            f"{arc_instruction}\n"
            f"Arc: {title} ({niche}) | Tokoh: {char_bible[:120]}\n"
            "Aturan imperatif: tepat 11 objek `scenes` (`id` 1..11), total 140-165 kata. POV 'gue'/'lu' konsisten, kalimat <=14 kata (<=2 koma), angka ditulis kata. "
            "P1 A1 langsung akibat aneh, 1 mekanisme konsisten, tanam `twist_seed` di A2-4, wajib 1 pilihan sulit, tokoh VO=visual. "
            f"`emo` beda tiap adegan (NO 3x tegang berurut), `pose`(4-6w EN 1 aksi sesuai VO, NO pose berulang) & `loc`(3-4w EN spesifik cerita). {end_line}\n"
            "❌G: 'Baru lima menit... lima ribu orang panik tanpa korban dekat'\n"
            "✅L: 'Gigi belakang Raka ngilu tiap kode diketik! Ia memilih membakar kartu atau melanggar janji.'\n"
            "JSON saja:\n"
            "{\"mood_preset\":\"misteri_malam\",\"episode_title\":\"...\",\"bp\":{\"want\":\"<=5w\",\"fear\":\"<=5w\",\"stakes\":\"<=5w\",\"twist_seed\":\"<=6w\",\"obj\":\"<=7w\",\"mys\":\"<=7w\",\"sec\":\"<=7w\",\"clues\":[\"A2:...\",\"A5:...\"],\"anomaly\":\"<=8w\"},"
            "\"scenes\":[{\"id\":1,\"vo\":\"12-15 kata, <=14w/kalimat\",\"pose\":\"4-6 EN words\",\"loc\":\"3-4 EN words\",\"emo\":\"penasaran\",\"tempo\":\"fast\"}]} "
            "(ULANGI tepat `id` 1..11)"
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
