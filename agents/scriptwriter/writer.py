import re
import time
from config import (
    CINEMATOGRAPHY_STANDARDS,
    DURATION_VARIANTS,
    INTER_SCRIPT_DELAY_SEC,
    MINI_ARC_DURATION,
    MOOD_PRESETS,
    RECURRING_MOTIFS,
    STANDALONE_FORMAT_NARRATOR,
    STANDALONE_FORMAT_POV,
)
from agents.history_manager import (
    HistoryManager,
    describe_recent_concept_blocks,
    extract_story_fingerprint,
    extract_visual_fingerprint,
    filter_active_fingerprints,
    find_roster_character,
    get_active_cooldown_details,
    pick_rotated_protagonist,
)
from agents.llm_client import LLMClient
from agents.voiceover import (
    VO_EMOTION_RECIPES,
    apply_planned_sync_timeline,
    strip_speech_markers,
)
from agents.scriptwriter.director import (
    _CAMERA_SHOT_CYCLE,
    _CINEMATIC_ENVIRONMENTS,
    _ENV_MEASURED_PROFILES,
    _build_director_layers,
    _build_story_blueprint,
    _compose_4part_prompt,
    _derive_scene_action_pose,
    _pad_short_scenes,
    _shot_family_key,
)
from agents.scriptwriter.expression import (
    _build_pacing_and_highlights,
    _extract_voice_cast_and_segments,
    _normalize_std_emotion,
)
from agents.scriptwriter.parser import (
    _validate_ai_script_payload,
    build_mini_arc_compilation,
    derive_premise_from_vo,
)
from agents.scriptwriter.prompts import (
    build_mini_arc_prompt,
    build_series_prompt,
    build_standalone_prompt,
)
from agents.scriptwriter.retention import (
    _build_engagement_and_metadata,
    _ensure_retention_vo_guards,
    _trim_beats_for_variant_b,
)
from agents.scriptwriter.templates.fallback import (
    _build_mini_arc_fallback_beats,
    _build_series_part1_setup_beats,
    build_diverse_fallback_beats,
    select_fallback_archetype,
)
from agents.scriptwriter.templates.vaults import CURATED_STORY_VAULT, SERIES_VAULT


class ScriptwriterAgent:
    """Karyawan AI: Head Screenwriter (Modular: Prompts + Templates + Director + Retention + Expression)."""

    def __init__(self, llm_client: LLMClient = None):
        self.role = "Head Screenwriter"
        self.llm = llm_client or LLMClient()

    def _resolve_mood_preset(self, env_key: str = "", niche: str = "", raw_mood: str = "") -> str:
        if raw_mood in MOOD_PRESETS:
            return raw_mood
        if env_key in _ENV_MEASURED_PROFILES:
            return _ENV_MEASURED_PROFILES[env_key][0]
        low_niche = niche.lower()
        if any(k in low_niche for k in ("komedi", "comedy", "kantor", "office", "sekolah", "slice")):
            return "siang_komedi"
        return "misteri_malam"

    def _hydrate_ai_payload(
        self,
        ai_res: dict,
        char_sheet: str,
        env_key: str,
        style_desc: str,
        mood_key: str,
    ) -> tuple:
        """Lengkapi payload AI (ringkas <1500 tok atau penuh) jadi 5-lapis sinematografi + blueprint + pacing."""
        raw_scenes = (ai_res.get("scenes") or [])[:15]
        raw_bp = ai_res.get("story_blueprint") if isinstance(ai_res.get("story_blueprint"), dict) else {}
        mini_bp = ai_res.get("blueprint") or ai_res.get("bp")
        mini_bp = mini_bp if isinstance(mini_bp, dict) else {}
        if not raw_bp and mini_bp:
            raw_bp = {
                "main_objective": mini_bp.get("objective") or mini_bp.get("obj") or "",
                "central_mystery": mini_bp.get("mystery") or mini_bp.get("mys") or "",
                "protagonist_profile": {
                    "want": mini_bp.get("want", ""),
                    "fear": mini_bp.get("fear", ""),
                    "stakes": mini_bp.get("stakes", ""),
                },
                "ending_secret": {
                    "secret": mini_bp.get("secret") or mini_bp.get("sec") or "",
                    "planted_clues": mini_bp.get("clues") or [],
                },
                "lingering_anomaly": mini_bp.get("anomaly") or mini_bp.get("anom") or "",
                "twist_seed": mini_bp.get("twist_seed") or ((mini_bp.get("clues") or [""])[0] if isinstance(mini_bp.get("clues"), list) else ""),
                "plot_progression": mini_bp.get("plot_progression") or [],
                "scene_causal_chain": mini_bp.get("causal_chain") or [],
            }

        is_already_full = all(
            isinstance(sc, dict) and sc.get("acting_beats") and sc.get("env_specs") and sc.get("lighting_specs") and sc.get("visual_prompt")
            for sc in raw_scenes
        )
        if is_already_full:
            formatted = self._format_ai_scenes(raw_scenes, char_sheet, style_desc, mood_key=mood_key)
            return formatted, raw_bp, ai_res

        base_lighting, base_tex = _CINEMATIC_ENVIRONMENTS.get(
            env_key,
            (
                "strong side key light splitting half of face in shadow, crisp rim light outlining shoulders",
                "textured clothing fabric, damp reflective ground floor, subtle atmospheric depth fog, shallow depth of field",
            ),
        )
        hydrated_scenes = []
        synth_pacing = []
        synth_segments = []
        total_n = len(raw_scenes)

        used_poses = set()
        for idx, item in enumerate(raw_scenes, start=1):
            if not isinstance(item, dict):
                continue
            sid = int(item.get("scene_id") or item.get("id") or idx)
            vo_raw = str(item.get("vo_cues") or item.get("voiceover") or item.get("vo") or "").strip()
            pose_raw = re.sub(r"[^\x20-\x7E]", " ", str(item.get("pose_en") or item.get("pose") or "")).strip()
            is_generic_or_dup = (
                not pose_raw
                or len(pose_raw.split()) < 3
                or pose_raw.lower() in used_poses
                or "three-quarter expressive stance" in pose_raw.lower()
                or re.fullmatch(r"(?:standing|looking|posing)\s*(?:3/4|three[- ]quarter)?\s*(?:pose|stance)?", pose_raw.lower()) is not None
            )
            pose_en = _derive_scene_action_pose(vo_raw, idx, used_poses=used_poses) if is_generic_or_dup else pose_raw
            used_poses.add(pose_en.lower())
            shot = str(item.get("shot") or item.get("camera_shot") or _CAMERA_SHOT_CYCLE[(idx - 1) % len(_CAMERA_SHOT_CYCLE)]).strip()
            if len(hydrated_scenes) >= 2:
                prev1_fam = _shot_family_key(hydrated_scenes[-1].get("camera_shot", ""))
                prev2_fam = _shot_family_key(hydrated_scenes[-2].get("camera_shot", ""))
                if _shot_family_key(shot) == prev1_fam == prev2_fam:
                    for alt_shot in _CAMERA_SHOT_CYCLE:
                        if _shot_family_key(alt_shot) != prev1_fam:
                            shot = alt_shot
                            break
            loc_en = re.sub(r"[^\x20-\x7E]", " ", str(item.get("loc_en") or item.get("loc") or "")).strip()
            scene_tex = f"{loc_en}, {base_tex}" if loc_en else base_tex

            director = _build_director_layers(
                vo_raw, pose_en, shot, base_lighting, scene_tex, char_sheet, idx, total_n, env_key=env_key
            )
            measured_en = director.pop("_measured_en", "")
            lens_angle_en = director.pop("_lens_angle_en", "")
            vp = _compose_4part_prompt(
                char_sheet,
                pose_en,
                shot,
                base_lighting,
                scene_tex,
                style_desc,
                measured_en=measured_en,
                lens_angle_en=lens_angle_en,
            )
            vo_clean = strip_speech_markers(vo_raw)
            sc_obj = {
                "scene_id": sid,
                "voiceover": vo_clean,
                "visual_prompt": vp,
            }
            sc_obj.update(director)
            emo_raw = str(item.get("emo") or item.get("emotion") or "").strip().lower()
            tempo_raw = str(item.get("tempo") or "").strip().lower()
            spk_raw = str(item.get("spk") or item.get("speaker") or "narator").strip() or "narator"
            emp_raw = item.get("emp") or item.get("emphasis")

            if emo_raw:
                emo_std = _normalize_std_emotion(emo_raw, fallback="netral")
                sc_obj["tone"] = VO_EMOTION_RECIPES.get(emo_std, {}).get("tone", sc_obj.get("tone", "narration"))
                if tempo_raw in ("fast", "moderate", "slow", "pause"):
                    synth_pacing.append({
                        "scene_id": sid,
                        "tempo": tempo_raw,
                        "emotion": emo_std,
                        "focus": " ".join(vo_clean.split()[:4]),
                    })
                synth_segments.append({
                    "scene_id": sid,
                    "speaker": spk_raw,
                    "text": vo_clean,
                    "emotion": emo_std,
                    "emphasis": emp_raw if isinstance(emp_raw, list) and emp_raw else None,
                })
            hydrated_scenes.append(sc_obj)

        patched_ai = dict(ai_res)
        if not patched_ai.get("pacing_map") and len(synth_pacing) == len(hydrated_scenes):
            patched_ai["pacing_map"] = synth_pacing
        if not patched_ai.get("vo_segments") and synth_segments:
            patched_ai["vo_segments"] = synth_segments
        return hydrated_scenes, raw_bp, patched_ai

    def _format_ai_scenes(self, raw_scenes: list, char_sheet: str, style_desc: str, mood_key: str = "misteri_malam") -> list:
        """Memformat output scenes dari LLM dan mengunci blok Character Sheet identik di semua adegan."""
        formatted = []
        sheet_clean = str(char_sheet or "").strip()
        sheet_low = sheet_clean.lower()
        for idx, item in enumerate(raw_scenes, start=1):
            sid = int(item.get("scene_id", idx))
            raw_vo = str(item.get("vo_cues") or item.get("voiceover") or "").strip()
            clean_vo = strip_speech_markers(raw_vo)
            vp = str(item.get("visual_prompt", "")).strip()
            if sheet_clean and sheet_low not in vp.lower():
                vp = f"{sheet_clean}, {vp}" if vp else sheet_clean
            variant_note = str(item.get("outfit_variant") or "").strip()
            if variant_note and variant_note.lower() not in vp.lower():
                vp = f"{vp}, outfit variant: {variant_note}"
            if "3d stylized cinematic animation" not in vp.lower():
                vp = f"{vp}, {style_desc}, 3D stylized cinematic animation"
            if "9:16" not in vp.lower():
                vp = f"{vp}, vertical 9:16 portrait video"

            sc_obj = {
                "scene_id": sid,
                "voiceover": clean_vo,
                "vo_cues": raw_vo,
                "visual_prompt": vp,
            }
            if variant_note:
                sc_obj["outfit_variant"] = variant_note
            for opt_key in (
                "acting_beats", "camera_shot", "camera_angle", "camera_lens",
                "camera_motion", "env_specs", "lighting_specs", "shadow_specs",
                "lighting_props_env", "sfx_beats", "transition_cut",
            ):
                if item.get(opt_key):
                    sc_obj[opt_key] = item[opt_key]
            if item.get("tone"):
                sc_obj["tone"] = str(item["tone"]).strip().lower()
            if item.get("context_shift") is not None:
                sc_obj["context_shift"] = bool(item["context_shift"])
            formatted.append(sc_obj)
        return formatted

    def _format_vault_scenes(self, raw_scenes: list, char_sheet: str, env_key: str, style_desc: str) -> list:
        """Menyusun prompt 4-elemen sinematik terukur + 5 Lapisan Blueprint Sutradara untuk naskah Vault & Fallback."""
        lighting, texture_env = _CINEMATIC_ENVIRONMENTS.get(
            env_key,
            (
                "strong side key light splitting half of face in shadow, crisp rim light outlining shoulders",
                "textured clothing fabric, damp reflective ground floor, subtle atmospheric depth fog, shallow depth of field",
            ),
        )
        formatted = []
        total_scenes = len(raw_scenes)
        for idx, item in enumerate(raw_scenes, start=1):
            vo, pose_expr, shot = item
            director = _build_director_layers(
                vo, pose_expr, shot, lighting, texture_env, char_sheet, idx, total_scenes, env_key=env_key
            )
            measured_en = director.pop("_measured_en", "")
            lens_angle_en = director.pop("_lens_angle_en", "")
            vp = _compose_4part_prompt(
                char_sheet, pose_expr, shot, lighting, texture_env, style_desc,
                measured_en=measured_en, lens_angle_en=lens_angle_en,
            )
            sc_obj = {"scene_id": idx, "voiceover": strip_speech_markers(vo), "visual_prompt": vp}
            sc_obj.update(director)
            formatted.append(sc_obj)
        return formatted

    def _select_fallback_archetype(self, title: str, niche: str, premise: str) -> tuple:
        return select_fallback_archetype(title, niche, premise)

    def _build_diverse_fallback_beats(self, archetype: str, topic_core: str, lead_name: str, is_narrator: bool, premise: str) -> tuple:
        return build_diverse_fallback_beats(archetype, topic_core, lead_name, is_narrator, premise)

    def _finalize_script_package(
        self,
        payload: dict,
        blueprint: dict,
        mood_key: str,
        archetype: str = "",
        char_bible: str = "",
        lead_char: str = "",
        voice_preset: str = "male_energetic",
        ai_res: dict = None,
        is_fallback: bool = False,
        locked_cast: dict = None,
        char_profile: dict = None,
        exp_ctx: dict = None,
    ) -> dict:
        exp_c = dict(exp_ctx) if isinstance(exp_ctx, dict) else {"duration_variant": str(payload.get("duration_variant") or "A").upper()}
        is_ser = bool(payload.get("is_series"))
        s_fmt = str(payload.get("series_format") or "per_part")
        p_num = int(payload.get("part_number", 1) or 1)
        p_tot = int(payload.get("total_parts", 5) or 5)

        _ensure_retention_vo_guards(
            payload, exp_ctx=exp_c, is_series=is_ser, series_format=s_fmt, part_num=p_num, total_parts=p_tot,
        )

        synced = apply_planned_sync_timeline(payload, voice_override=voice_preset)
        ai_d = ai_res if isinstance(ai_res, dict) else {}
        resolved_prof = dict(char_profile) if isinstance(char_profile, dict) and char_profile else find_roster_character(lead_char or synced.get("character_sheet", ""))
        vfp = extract_visual_fingerprint(synced.get("character_sheet") or lead_char, resolved_prof or None)
        if resolved_prof:
            synced["character_profile"] = resolved_prof
        synced["visual_fingerprint"] = vfp

        pacing_map, highlight_map = _build_pacing_and_highlights(
            synced["scenes"], blueprint=blueprint, mood_key=mood_key, archetype=archetype,
            ai_pacing=ai_d.get("pacing_map"), ai_hl=ai_d.get("highlight_map"),
        )
        voice_cast, vo_segments = _extract_voice_cast_and_segments(
            synced["scenes"], char_bible=char_bible, lead_char=lead_char, voice_preset=voice_preset,
            ai_cast=ai_d.get("voice_cast"), ai_segments=ai_d.get("vo_segments"),
            is_fallback=is_fallback, locked_cast=locked_cast, pacing_map=pacing_map, highlight_map=highlight_map,
        )
        synced["pacing_map"] = pacing_map
        synced["highlight_map"] = highlight_map
        synced["voice_cast"] = voice_cast
        synced["vo_segments"] = vo_segments
        synced["recent_fingerprints"] = filter_active_fingerprints(synced.get("recent_fingerprints") or [])
        synced["recent_visual_fingerprints"] = synced.get("recent_visual_fingerprints") or []
        synced = apply_planned_sync_timeline(synced, voice_override=voice_preset)
        n_sync_sc = len(synced.get("scenes") or [])
        for pm_idx, pm_item in enumerate(synced.get("pacing_map") or []):
            if pm_idx < n_sync_sc and isinstance(pm_item, dict):
                sc_sync = synced["scenes"][pm_idx]
                ip_val = float(sc_sync.get("inter_pause_after", 0.0) or 0.0) if pm_idx < n_sync_sc - 1 else 0.0
                pm_item["est_sec"] = round(float(sc_sync.get("duration_seconds", 0.0) or 0.0) + ip_val, 1)

        eng_pkt, exp_meta = _build_engagement_and_metadata(synced, blueprint=blueprint, exp_ctx=exp_c, ai_res=ai_d)
        synced["engagement_packet"] = eng_pkt
        synced["experiment_metadata"] = exp_meta
        synced["duration_variant"] = exp_meta["varian_durasi"]
        return synced

    def write_standalone_script(
        self,
        idea: dict,
        sent_titles: list = None,
        allow_ai: bool = True,
        recent_fingerprints: list = None,
        recent_visual_fingerprints: list = None,
        duration_variant: str = "",
        experiment_ctx: dict = None,
        deadline_ts: float = None,
    ) -> dict:
        """Membuat 1 naskah standalone lengkap (Varian A 75-90s atau Varian B 50-65s; Dual-Scope POV/Narator)."""
        exp_c = dict(experiment_ctx) if isinstance(experiment_ctx, dict) else {}
        dur_var = str(duration_variant or exp_c.get("duration_variant") or "A").upper()
        if dur_var not in ("A", "B"):
            dur_var = "A"
        exp_c["duration_variant"] = dur_var
        dur_cfg = DURATION_VARIANTS[dur_var]
        motif_hint = str(exp_c.get("motif_berulang") or RECURRING_MOTIFS[0])

        idea_id = idea["id"]
        title = idea["title"]
        niche = idea["niche"]
        premise = idea["premise"]
        story_format = idea.get("format", STANDALONE_FORMAT_POV)
        style_desc = idea.get("visual_style", "3D Pixar-style animated short film, dramatic lighting")
        visual_concept = idea.get("visual_concept", "")
        avoid_ctx = ", ".join((sent_titles or [])[-15:])
        blocked_motifs = describe_recent_concept_blocks(sent_titles, recent_window=12)
        taken_series_names = set()
        cooldown_details = get_active_cooldown_details()
        if recent_fingerprints is None or recent_visual_fingerprints is None:
            try:
                hm_ref = HistoryManager()
                if allow_ai:
                    hm_loaded = hm_ref.load()
                    cooldown_details = get_active_cooldown_details(hm_loaded)
                    if recent_fingerprints is None:
                        recent_fingerprints = hm_loaded.get("fingerprints", [])
                    if recent_visual_fingerprints is None:
                        recent_visual_fingerprints = hm_loaded.get("visual_fingerprints", [])
                taken_series_names = hm_ref.get_taken_series_first_names()
            except (OSError, ValueError, TypeError, KeyError):
                recent_fingerprints = recent_fingerprints or []
                recent_visual_fingerprints = recent_visual_fingerprints or []
        if cooldown_details:
            extra_cd = ", ".join(cooldown_details[:6])
            blocked_motifs = f"{blocked_motifs}; {extra_cd}".strip("; ") if blocked_motifs else extra_cd
        recent_fingerprints = filter_active_fingerprints(recent_fingerprints or [])
        recent_visual_fingerprints = recent_visual_fingerprints or []

        rot_char = pick_rotated_protagonist(
            niche=niche, story_format=story_format,
            recent_visual_fps=recent_visual_fingerprints, exclude_names=taken_series_names,
        )
        default_v_fallback = rot_char.get("voice_preset") or ("male_narrator" if story_format == STANDALONE_FORMAT_NARRATOR else "male_energetic")
        voice_preset = idea.get("default_voice", default_v_fallback)
        is_narrator = story_format == STANDALONE_FORMAT_NARRATOR
        archetype_pick, fb_env_pick = select_fallback_archetype(title, niche, premise)

        if allow_ai:
            is_compact = self.llm.uses_compact_json() or self.llm.uses_concise_script_schema()
            recent_char_names = ", ".join(
                str((it.get("visual_fingerprint") or {}).get("name") or "").title()
                for it in recent_visual_fingerprints[-4:] if isinstance(it, dict)
            )
            prompt = build_standalone_prompt(
                title=title, niche=niche, premise=premise, dur_cfg=dur_cfg,
                is_compact=is_compact, is_narrator=is_narrator, rot_char=rot_char,
                recent_char_names=recent_char_names, taken_series_names=taken_series_names,
                blocked_motifs=blocked_motifs, avoid_ctx=avoid_ctx,
                archetype_pick=archetype_pick, motif_hint=motif_hint, idea=idea,
            )

            def _validate_fresh_script(data: dict) -> list:
                return _validate_ai_script_payload(
                    data, source_title=title, source_premise=premise,
                    recent_fingerprints=recent_fingerprints, recent_titles=sent_titles,
                    is_series=False, enforce_structural_fields=True,
                    recent_visual_fps=recent_visual_fingerprints,
                    min_words=dur_cfg["min_words"], min_scenes=dur_cfg["min_scenes"],
                    max_words=170 if allow_ai else (240 if dur_var == "A" else 170),
                    expected_protagonist=rot_char["name"],
                    story_format=story_format,
                    cooldown_details=cooldown_details,
                )

            ai_res = self.llm.call_json(
                prompt,
                system_role="Indonesian YouTube Shorts screenwriter. Follow exact scene/word counts, natural ID VO, and EN visual cues. Valid JSON only.",
                task="scriptwriter",
                validate_fn=_validate_fresh_script,
                deadline_ts=deadline_ts,
            )
            winner_model = self.llm._last_model_used
            regen_count = self.llm._last_regen_count
            min_accept = max(6, dur_cfg["min_scenes"] - 2)
            if ai_res and isinstance(ai_res.get("scenes"), list) and len(ai_res["scenes"]) >= min_accept:
                mood_key = self._resolve_mood_preset(fb_env_pick, niche, str(ai_res.get("mood_preset", "")).strip())
                char_sheet = str(ai_res.get("character_sheet") or rot_char["character_sheet"]).strip()
                if len(char_sheet.split(",")) < 3 or rot_char["name"].lower() not in char_sheet.lower():
                    char_sheet = rot_char["character_sheet"]
                scenes, ai_bp, ai_res = self._hydrate_ai_payload(ai_res, char_sheet, fb_env_pick, style_desc, mood_key=mood_key)
                scenes = _pad_short_scenes(scenes, min_count=dur_cfg["min_scenes"])
                if sum(len(strip_speech_markers(s.get("voiceover", "")).split()) for s in scenes) > 170:
                    scenes = _trim_beats_for_variant_b(scenes, target_n=max(8, min(10, len(scenes))))
                final_title = str(ai_res.get("title") or title).strip()
                derived_premise = derive_premise_from_vo(scenes, title=final_title, fallback=premise)
                blueprint = _build_story_blueprint(
                    scenes, final_title, derived_premise,
                    main_objective=ai_bp.get("main_objective", ""),
                    central_mystery=ai_bp.get("central_mystery", ""),
                    plot_progression=ai_bp.get("plot_progression"),
                    protagonist_profile=ai_bp.get("protagonist_profile"),
                    ending_secret=ai_bp.get("ending_secret"),
                    scene_causal_chain=ai_bp.get("scene_causal_chain"),
                    is_series=False,
                )
                print(f"   ✅ Naskah Standalone AI selesai: '{final_title}' ({len(scenes)} adegan, {story_format}, mood={mood_key})", flush=True)
                return self._finalize_script_package(
                    {
                        "idea_id": idea_id, "story_format": story_format, "mood_preset": mood_key,
                        "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                        "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                        "title": final_title, "niche": niche, "premise": derived_premise,
                        "hook_3s": str(ai_res.get("hook_3s") or scenes[0]["voiceover"]).strip(),
                        "visual_concept": str(ai_res.get("visual_concept") or visual_concept).strip(),
                        "story_blueprint": blueprint, "voice_preset": voice_preset,
                        "character_sheet": char_sheet, "scenes": scenes, "is_series": False,
                        "source": "AI", "duration_variant": dur_var,
                        "llm_meta": {"winner_model": winner_model, "regen_count": regen_count},
                        "recent_fingerprints": recent_fingerprints,
                        "recent_visual_fingerprints": recent_visual_fingerprints,
                    },
                    blueprint=blueprint, mood_key=mood_key, archetype=archetype_pick,
                    lead_char=char_sheet, voice_preset=voice_preset, ai_res=ai_res,
                    is_fallback=False,
                    char_profile=find_roster_character(char_sheet) or (rot_char if rot_char["name"].lower() in char_sheet.lower() else None),
                    exp_ctx=exp_c,
                )

        vault_entry = CURATED_STORY_VAULT.get(idea_id)
        if vault_entry:
            env_key = vault_entry.get("env_key", "school_aura")
            mood_key = self._resolve_mood_preset(env_key, niche)
            char_sheet = vault_entry["character_sheet"]
            vault_raw_scenes = _trim_beats_for_variant_b(vault_entry["scenes"], target_n=10) if dur_var == "B" else vault_entry["scenes"]
            scenes = self._format_vault_scenes(vault_raw_scenes, char_sheet, env_key, style_desc)
            blueprint = _build_story_blueprint(
                scenes, title, premise,
                main_objective=vault_entry.get("objective", ""),
                central_mystery=vault_entry.get("mystery", ""),
                plot_progression=vault_entry.get("plot_progression"),
                is_series=False,
            )
            print(f"   ℹ️ Memakai naskah terkurasi ({dur_cfg['label']}, {story_format}): '{title}' ({len(scenes)} adegan)", flush=True)
            return self._finalize_script_package(
                {
                    "idea_id": idea_id, "story_format": story_format, "mood_preset": mood_key,
                    "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                    "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                    "title": title, "niche": niche, "premise": premise,
                    "hook_3s": vault_entry["hook_3s"], "visual_concept": vault_entry["visual_concept"],
                    "story_blueprint": blueprint, "voice_preset": voice_preset,
                    "character_sheet": char_sheet, "scenes": scenes, "is_series": False,
                    "source": "Vault", "duration_variant": dur_var,
                    "recent_fingerprints": recent_fingerprints,
                    "recent_visual_fingerprints": recent_visual_fingerprints,
                },
                blueprint=blueprint, mood_key=mood_key, archetype=archetype_pick,
                lead_char=char_sheet, voice_preset=voice_preset, is_fallback=False, exp_ctx=exp_c,
            )

        topic_clean = re.sub(r"\s+", " ", str(idea.get("custom_topic") or title)).strip()
        topic_core = re.sub(
            r"^(?:misteri|kasus|rahasia|fenomena|kutukan|kisah|peristiwa)\s+",
            "", topic_clean, flags=re.IGNORECASE,
        ).strip() or topic_clean
        raw_lead = str(idea.get("protagonist") or "").split(",")[0].strip()
        lead_safe = re.sub(r"[^a-zA-Z ]", "", raw_lead).strip()
        if lead_safe and lead_safe.lower() not in {"nadia", "raka", "bimo"}:
            lead_name = lead_safe
            fb_prof = find_roster_character(lead_name) or dict(rot_char, name=lead_name)
            char_sheet = idea.get("protagonist") if len(str(idea.get("protagonist", "")).split(",")) >= 3 else rot_char["character_sheet"]
        else:
            lead_name = rot_char["name"]
            fb_prof = rot_char
            char_sheet = rot_char["character_sheet"]
        env_key = fb_env_pick
        custom_obj, custom_mys, beats = build_diverse_fallback_beats(
            archetype_pick, topic_core, lead_name, is_narrator, premise,
        )
        if dur_var == "B":
            beats = _trim_beats_for_variant_b(beats, target_n=10)
        scenes = self._format_vault_scenes(beats, char_sheet, env_key, style_desc)
        mood_key = self._resolve_mood_preset(env_key, niche)
        fb_premise = derive_premise_from_vo(scenes, title=title, fallback=premise)
        blueprint = _build_story_blueprint(
            scenes, title, fb_premise, main_objective=custom_obj, central_mystery=custom_mys, is_series=False,
        )
        return self._finalize_script_package(
            {
                "idea_id": idea_id, "story_format": story_format, "mood_preset": mood_key,
                "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                "title": title, "niche": niche, "premise": fb_premise,
                "hook_3s": scenes[0]["voiceover"],
                "visual_concept": visual_concept or f"Konsep short movie 9:16 tentang {topic_clean} bersama {lead_name} ({fb_prof.get('character_sheet_id', char_sheet)}).",
                "story_blueprint": blueprint, "voice_preset": voice_preset,
                "character_sheet": char_sheet, "scenes": scenes, "is_series": False,
                "source": "Fallback", "duration_variant": dur_var,
                "recent_fingerprints": recent_fingerprints,
                "recent_visual_fingerprints": recent_visual_fingerprints,
            },
            blueprint=blueprint, mood_key=mood_key, archetype=archetype_pick,
            lead_char=char_sheet, voice_preset=voice_preset, is_fallback=True,
            char_profile=fb_prof, exp_ctx=exp_c,
        )

    def write_series_script(
        self,
        series_state: dict,
        series_format: str = "per_part",
        allow_ai: bool = True,
        recent_fingerprints: list = None,
        sent_titles: list = None,
        recent_visual_fingerprints: list = None,
        experiment_ctx: dict = None,
        deadline_ts: float = None,
    ) -> dict:
        """Membuat 1 Naskah SERIAL (per_part / full_arc / mini_arc_3) dengan Open Loop, Cliffhanger, Tempo & VO 2 Arah."""
        exp_c = dict(experiment_ctx) if isinstance(experiment_ctx, dict) else {}
        series_id = series_state.get("series_id", "aura_nol_kronik")
        title = series_state.get("title", "Serial AI Studio")
        niche = series_state.get("niche", "Serial Fantasi Misteri")
        part_num = int(series_state.get("current_part", 1))
        is_mini_arc = series_format == "mini_arc_3"
        total_parts = 3 if is_mini_arc else int(series_state.get("total_planned_parts", 5))
        char_bible = series_state.get("character_bible", "")
        style_desc = series_state.get("visual_style", "3D Pixar-meets-anime cinematic lighting")
        summary = series_state.get("story_summary", "")
        last_cliff = series_state.get("last_cliffhanger", "")
        open_loops = series_state.get("open_loops", [])
        premise_hook = str(series_state.get("premise_hook") or "").strip()

        if recent_fingerprints is None or recent_visual_fingerprints is None:
            try:
                hm_data = HistoryManager().load()
                if recent_fingerprints is None and allow_ai:
                    recent_fingerprints = hm_data.get("fingerprints", [])
                if recent_visual_fingerprints is None and allow_ai:
                    recent_visual_fingerprints = hm_data.get("visual_fingerprints", [])
                if sent_titles is None:
                    sent_titles = hm_data.get("sent_titles", [])
            except (OSError, ValueError, TypeError, KeyError):
                recent_fingerprints = recent_fingerprints or []
                recent_visual_fingerprints = recent_visual_fingerprints or []
        recent_fingerprints = filter_active_fingerprints(recent_fingerprints or [])
        recent_visual_fingerprints = recent_visual_fingerprints or []

        locked_cast = {}
        try:
            locked_cast = HistoryManager().get_series_voice_cast(series_id)
        except (OSError, ValueError, TypeError, KeyError):
            locked_cast = {}

        is_full_arc = series_format == "full_arc"
        is_climax_part = is_full_arc or (part_num >= total_parts)
        _next_part_word = {2: "dua", 3: "tiga", 4: "empat", 5: "lima", 6: "enam", 7: "tujuh", 8: "delapan"}.get(part_num + 1, str(part_num + 1))

        ser_min_words = MINI_ARC_DURATION["min_words"] if is_mini_arc else 115
        ser_max_words = 170
        ser_min_scenes = MINI_ARC_DURATION["min_scenes"] if is_mini_arc else 8

        if allow_ai:
            is_compact = self.llm.uses_compact_json() or self.llm.uses_concise_script_schema()
            if is_mini_arc:
                prompt = build_mini_arc_prompt(
                    title=title, niche=niche, char_bible=char_bible, part_num=part_num,
                    summary=summary, last_cliff=last_cliff, open_loops=open_loops,
                    part1_context=series_state.get("_part1_context"), is_compact=is_compact,
                )
            else:
                prompt = build_series_prompt(
                    title=title, niche=niche, char_bible=char_bible, part_num=part_num,
                    total_parts=total_parts, is_full_arc=is_full_arc, is_climax_part=is_climax_part,
                    summary=summary, last_cliff=last_cliff, open_loops=open_loops,
                    next_part_word=_next_part_word, is_compact=is_compact,
                )

            def _validate_series_ai(data: dict) -> list:
                bible_segs = [s.strip() for s in str(char_bible or "").split(";") if s.strip()]
                lead_first = re.sub(r"^(?:hero|protagonist)\s*:\s*", "", bible_segs[0], flags=re.IGNORECASE).split("(")[0].strip() if bible_segs else ""
                sup_names = [
                    re.sub(r"^(?:ally|villain|support)\s*:\s*", "", seg, flags=re.IGNORECASE).split("(")[0].strip()
                    for seg in bible_segs[1:]
                ]
                return _validate_ai_script_payload(
                    data, source_title=title, source_premise=premise_hook or title,
                    recent_fingerprints=recent_fingerprints, recent_titles=sent_titles,
                    is_series=True, part_number=part_num, series_id=series_id,
                    enforce_structural_fields=True, recent_visual_fps=recent_visual_fingerprints,
                    min_words=ser_min_words, min_scenes=ser_min_scenes,
                    max_words=ser_max_words, series_format=series_format,
                    expected_protagonist=lead_first, supporting_names=[n for n in sup_names if n],
                    story_format="pov_first",
                    cooldown_details=get_active_cooldown_details(),
                )

            ai_res = self.llm.call_json(
                prompt,
                system_role="Indonesian animated series screenwriter. Follow exact scene/word counts, continuity, natural ID VO, and EN visual cues. Valid JSON only.",
                task="scriptwriter",
                validate_fn=_validate_series_ai,
                deadline_ts=deadline_ts,
            )
            winner_model_s = self.llm._last_model_used
            regen_count_s = self.llm._last_regen_count
            min_accept_s = max(6, ser_min_scenes - 2)
            if ai_res and isinstance(ai_res.get("scenes"), list) and len(ai_res["scenes"]) >= min_accept_s:
                mood_key = self._resolve_mood_preset("school_aura", niche, str(ai_res.get("mood_preset", "")).strip())
                ep_title = str(ai_res.get("episode_title") or ("Awal Kejanggalan" if is_mini_arc and part_num == 1 else f"Part {part_num}")).strip()
                if ep_title.lower().startswith(title.lower() + ":"):
                    ep_title = ep_title[len(title) + 1 :].strip() or "Awal Kejanggalan"
                if is_mini_arc and part_num == 1:
                    ep_title = re.sub(r"\bpart\s*1\b", "", ep_title, flags=re.IGNORECASE).strip(" :-") or "Awal Kejanggalan"
                raw_lead_ai = char_bible.split(";")[0].strip() or "Nara"
                lead_char = re.sub(r"^(?:hero|protagonist)\s*:\s*", "", raw_lead_ai, flags=re.IGNORECASE).strip()
                scenes, ai_bp, ai_res = self._hydrate_ai_payload(ai_res, lead_char, "school_aura", style_desc, mood_key=mood_key)
                scenes = _pad_short_scenes(scenes, min_count=ser_min_scenes)
                if sum(len(strip_speech_markers(s.get("voiceover", "")).split()) for s in scenes) > 170:
                    scenes = _trim_beats_for_variant_b(scenes, target_n=max(8, min(10, len(scenes))))
                if (not is_climax_part) and (not is_mini_arc) and scenes and not re.search(r"\blanjut\s+(?:ke\s+)?part\b", scenes[-1].get("voiceover", "").lower()):
                    scenes[-1]["voiceover"] = scenes[-1]["voiceover"].rstrip() + f" Lanjut Part {_next_part_word}?"
                if is_full_arc:
                    full_title = f"{title} — {ep_title}"
                elif is_mini_arc and part_num == 1:
                    full_title = f"{title}: {ep_title}"
                elif is_mini_arc:
                    full_title = f"[MINI-ARC Part {part_num}/3] {title}: {ep_title}"
                else:
                    full_title = f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"
                final_premise = derive_premise_from_vo(scenes, title=title, fallback=str(ai_res.get("premise") or ep_title))
                ai_anomaly = "" if is_climax_part else str(ai_bp.get("lingering_anomaly") or ai_res.get("lingering_anomaly") or ai_res.get("open_loop") or "").strip()
                blueprint = _build_story_blueprint(
                    scenes, full_title, final_premise,
                    main_objective=ai_bp.get("main_objective", ""),
                    central_mystery=ai_bp.get("central_mystery", "") or str(ai_res.get("open_loop") or "").strip(),
                    plot_progression=ai_bp.get("plot_progression"),
                    protagonist_profile=ai_bp.get("protagonist_profile"),
                    ending_secret=ai_bp.get("ending_secret"),
                    scene_causal_chain=ai_bp.get("scene_causal_chain"),
                    lingering_anomaly=ai_anomaly, is_series=(not is_climax_part),
                )
                print(f"   ✅ Naskah Series AI selesai: '{full_title}' ({len(scenes)} adegan, mood={mood_key})", flush=True)
                s_voice = series_state.get("default_voice", "male_energetic")
                return self._finalize_script_package(
                    {
                        "idea_id": f"{series_id}_part_{part_num}", "series_id": series_id,
                        "mood_preset": mood_key, "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                        "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                        "title": full_title, "episode_title": ep_title,
                        "part_number": part_num, "total_parts": total_parts,
                        "series_format": series_format, "niche": niche, "premise": final_premise,
                        "hook_3s": str(ai_res.get("hook_3s") or scenes[0]["voiceover"]).strip(),
                        "visual_concept": str(ai_res.get("visual_concept") or f"Konsisten karakter ({char_bible}); palet serial sinematik 9:16.").strip(),
                        "character_bible": char_bible, "story_blueprint": blueprint,
                        "lingering_anomaly": ai_anomaly,
                        "psychology_note": str(ai_res.get("psychology_note") or "Memakai Zeigarnik Open Loop & cliffhanger ekstrem di detik akhir.").strip(),
                        "part_summary": str(ai_res.get("part_summary") or final_premise).strip(),
                        "open_loop": str(ai_res.get("open_loop") or "").strip(),
                        "cliffhanger": str(ai_res.get("cliffhanger") or scenes[-1]["voiceover"]).strip(),
                        "voice_preset": s_voice, "character_sheet": lead_char,
                        "scenes": scenes, "is_series": True, "source": "AI",
                        "llm_meta": {"winner_model": winner_model_s, "regen_count": regen_count_s},
                        "recent_fingerprints": recent_fingerprints,
                        "recent_visual_fingerprints": recent_visual_fingerprints,
                    },
                    blueprint=blueprint, mood_key=mood_key, char_bible=char_bible,
                    lead_char=lead_char, voice_preset=s_voice, ai_res=ai_res,
                    is_fallback=False, locked_cast=locked_cast, exp_ctx=exp_c,
                )

        raw_lead_seg = char_bible.split(";")[0].strip() if char_bible else "Nara"
        lead_char = re.sub(r"^(?:hero|protagonist)\s*:\s*", "", raw_lead_seg, flags=re.IGNORECASE).strip()
        arc_data = SERIES_VAULT.get(series_id, {}).get(part_num)
        if arc_data and not is_full_arc and not is_mini_arc:
            env_key = arc_data.get("env_key", "school_aura")
            mood_key = self._resolve_mood_preset(env_key, niche)
            ep_title = arc_data["episode_title"]
            scenes = self._format_vault_scenes(arc_data["scenes"], lead_char, env_key, style_desc)
            full_title = f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"
            v_anomaly = "" if is_climax_part else str(arc_data.get("lingering_anomaly") or "").strip()
            blueprint = _build_story_blueprint(
                scenes, full_title, arc_data["premise"],
                main_objective=arc_data.get("objective", "") or arc_data["premise"],
                central_mystery=arc_data.get("mystery", "") or arc_data["open_loop"],
                lingering_anomaly=v_anomaly, is_series=(not is_climax_part),
            )
            s_voice = series_state.get("default_voice", "male_energetic")
            return self._finalize_script_package(
                {
                    "idea_id": f"{series_id}_part_{part_num}", "series_id": series_id,
                    "mood_preset": mood_key, "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                    "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                    "title": full_title, "episode_title": ep_title,
                    "part_number": part_num, "total_parts": total_parts,
                    "series_format": "per_part", "niche": niche, "premise": arc_data["premise"],
                    "hook_3s": scenes[0]["voiceover"],
                    "visual_concept": f"Konsistensi visual Serial '{title}' ({char_bible}); ketegangan naik tiap part dengan simbol aura/petunjuk misteri.",
                    "character_bible": char_bible, "story_blueprint": blueprint,
                    "lingering_anomaly": v_anomaly,
                    "psychology_note": f"Open Loop: {arc_data['open_loop']} | Dipotong tepat di cliffhanger ekstrem." if not is_climax_part else "Klimaks penutup yang melunasi seluruh misteri & ketegangan serial.",
                    "part_summary": arc_data["part_summary"], "open_loop": arc_data["open_loop"],
                    "cliffhanger": arc_data["cliffhanger"], "voice_preset": s_voice,
                    "character_sheet": lead_char, "scenes": scenes, "is_series": True, "source": "Vault",
                    "recent_fingerprints": recent_fingerprints,
                    "recent_visual_fingerprints": recent_visual_fingerprints,
                },
                blueprint=blueprint, mood_key=mood_key, char_bible=char_bible,
                lead_char=lead_char, voice_preset=s_voice, is_fallback=False, locked_cast=locked_cast,
            )

        from agents.history_manager import extract_content_keywords
        from agents.scriptwriter.retention import _truncate_at_word

        part_focus_titles = {
            1: "Awal Kejanggalan & Rahasia Dunia Baru",
            2: "Jejak Terhapus di Balik Lokasi Terlarang",
            3: "Jebakan Ruang Gelap & Pilihan Berbahaya",
            4: "Pengkhianatan di Balik Wajah Terdekat",
            5: "Kode Terkutuk & Retakan Kunci Utama",
            6: "Rahasia Kelahiran Eksperimen Terlarang",
            7: "Klimaks Terakhir & Pembebasan Tuntas",
        }
        ep_title = f"{title} (Edisi Lengkap)" if is_full_arc else ("Klimaks Terakhir & Pembebasan Tuntas" if is_climax_part else part_focus_titles.get(part_num, f"Babak {part_num}: Misi Penentu Nasib"))
        t_base = title.split(":", 1)[0].strip()
        kws_fb = extract_content_keywords(f"{title} {premise_hook}", max_keywords=4)
        kw_phrase = " dan ".join(kws_fb[:2]) if kws_fb else t_base.lower()

        if is_mini_arc:
            ep_title, fb_obj, fb_mys, fb_anomaly, beats = _build_mini_arc_fallback_beats(
                title=title, part_num=part_num, char_bible=char_bible,
                series_state=series_state, last_cliff=last_cliff,
            )
            full_title = (
                f"{title}: {ep_title}"
                if part_num == 1
                else f"[MINI-ARC Part {part_num}/3] {title}: {ep_title}"
            )
        else:
            if part_num == 1 or is_full_arc:
                fb_obj, fb_mys, fb_anomaly, beats = _build_series_part1_setup_beats(
                    title=title, char_bible=char_bible, niche=niche,
                    series_state=series_state, next_part_word=_next_part_word,
                )
                if is_full_arc:
                    fb_anomaly = ""
                    beats[-1] = (
                        f"Semua bukti di balik {t_base} akhirnya terbongkar tuntas sehingga seluruh korban selamat di fajar pagi! Menurut kalian pengorbanan ini sepadan?",
                        "gazing peacefully over sunlit city horizon with firm relieved smile",
                        _CAMERA_SHOT_CYCLE[11],
                    )
            else:
                cliff_hook = _truncate_at_word(last_cliff or f"anomali mendadak muncul di {t_base}", max_chars=55).rstrip(".!?")
                fb_obj = f"Menelusuri petunjuk nyata di balik {t_base} sebelum ancaman baru mengunci jalur keluar."
                fb_mys = f"Apa hubungan langsung tokoh utama dengan misteri {kw_phrase} di balik {t_base}?"
                if is_climax_part:
                    closing_beat = (f"Semua bukti di balik {t_base} akhirnya terbongkar tuntas sehingga seluruh korban selamat di fajar pagi! Menurut kalian pengorbanan ini sepadan?", "gazing peacefully over sunlit city horizon with firm relieved smile", _CAMERA_SHOT_CYCLE[11])
                    fb_anomaly = ""
                else:
                    closing_beat = (f"Di pojok layar catatan {t_base} itu justru tertulis namaku bertanggal sepuluh tahun lalu—siapa sebenarnya yang merancang semua ini?! Lanjut Part {_next_part_word}?", "widening terrified eyes bathed only by intense crimson log reflection before blackout", _CAMERA_SHOT_CYCLE[11])
                    fb_anomaly = f"Pada catatan pengirim misteri {t_base}, tercantum nama tokoh utama bertanggal sepuluh tahun sebelum hari ini."
                beats = [
                    (f"Melanjutkan detik tadi saat {cliff_hook}... misi kami malam ini menyelidiki pusat keanehan {t_base} sebelum segalanya ditutup!", "stumbling backward in tense three-quarter stance eyes darting wide amid swirling mist", _CAMERA_SHOT_CYCLE[0]),
                    (f"Napas gue memburu karena sadar kejadian {kw_phrase} terus memburu jejak langkah kami sepanjang lorong gelap!", "gripping sleeve nervously while peeking slowly past scarred steel wall corner", _CAMERA_SHOT_CYCLE[1]),
                    ("Di sebelah gue, rekan seperjuangan menunjuk pintu servis bawah supaya kami bisa memotong arah menuju ruang kendali.", "leaning head sideways absorbing urgent secret whisper beneath flickering neon tube light", _CAMERA_SHOT_CYCLE[2]),
                    (f"Tapi saat menyelinap menuju jalur inti {t_base}, sensor merah mendadak menyala mengunci seluruh akses keluar!", "ducking swiftly below glowing crimson security display clutching torn cloth bag tightly", _CAMERA_SHOT_CYCLE[3]),
                    ("Supaya nggak terkepung tanpa arah, kami berlari menembus hujan deras menuju pos kontrol sebelum sirene membangunkan penjaga!", "leaning aggressively forward sprinting hard through glistening rain puddles across courtyard", _CAMERA_SHOT_CYCLE[4]),
                    ("Di belokan tangga besi, bayangan pengejar memotong jalur sehingga kami terpaksa melompati pagar pembatas yang licin!", "glancing urgently down steep stairwell checking slippery iron steps below", _CAMERA_SHOT_CYCLE[5]),
                    (f"Begitu masuk pos pantau gelap, gue memindai rekaman kasus {kw_phrase} dan melihat sendiri siapa penggeraknya!", "pulling flickering terminal chair closer peering intensely under dim blue screen glow", _CAMERA_SHOT_CYCLE[6]),
                    ("Ternyata orang terdekat yang paling gue percaya diam-diam menandatangani izin eksperimen terlarang bersama pemimpin proyek!", "dropping secret dossier clumsily over concrete table frozen in absolute disbelief", _CAMERA_SHOT_CYCLE[7]),
                    ("Belum sempat memproses pengkhianatan itu, suara sepatu berat berhenti tepat mengurung satu-satunya pintu keluar!", "planting boots steadily crouched behind heavy desk raising glowing cyan defensive shard", _CAMERA_SHOT_CYCLE[8]),
                    ("Gagang pintu besi berderit diputar paksa dari luar sementara tenaga kami nyaris habis menahan panel pengunci darurat.", "sweeping alert gaze across dark doorway clutching weapon in tightly clenched knuckles", _CAMERA_SHOT_CYCLE[9]),
                    ("Begitu pintu terbuka paksa, komandan bertopeng melangkah masuk saat bukti layar utama menyala menyapu wajah kami!", "flinching back half-step squinting bravely against intense blinding crimson doorway flare", _CAMERA_SHOT_CYCLE[10]),
                    closing_beat,
                ]
            full_title = f"{title} — Full Story" if is_full_arc else f"[SERIES Part {part_num}/{total_parts}] {title}: {ep_title}"

        scenes = self._format_vault_scenes(beats, lead_char, "bedroom_thriller", style_desc)
        series_prem = derive_premise_from_vo(scenes, title=title, fallback=f"Kisah {t_base} seputar {kw_phrase}.")
        blueprint = _build_story_blueprint(
            scenes, full_title, series_prem, main_objective=fb_obj, central_mystery=fb_mys,
            lingering_anomaly=fb_anomaly, is_series=(not is_climax_part),
        )
        s_voice = series_state.get("default_voice", "male_energetic")
        mood_fb = self._resolve_mood_preset("bedroom_thriller", niche)
        return self._finalize_script_package(
            {
                "idea_id": f"{series_id}_part_{part_num}", "series_id": series_id,
                "mood_preset": mood_fb, "subtitle_safe_zone": CINEMATOGRAPHY_STANDARDS["subtitle_safe_zone"],
                "pacing_standard": CINEMATOGRAPHY_STANDARDS["transition_pacing"],
                "title": full_title, "episode_title": ep_title,
                "part_number": part_num, "total_parts": total_parts,
                "series_format": series_format, "niche": niche, "premise": series_prem,
                "hook_3s": scenes[0]["voiceover"],
                "visual_concept": f"Konsistensi karakter ({char_bible}); suasana misteri tegang dengan transisi sinematik.",
                "character_bible": char_bible, "story_blueprint": blueprint,
                "lingering_anomaly": fb_anomaly,
                "psychology_note": "Menanam kejanggalan spesifik yang menghantui penonton menuju Part berikutnya." if not is_climax_part else "Klimaks penutup tuntas seluruh konspirasi.",
                "part_summary": series_prem, "open_loop": fb_mys if not is_climax_part else "",
                "cliffhanger": scenes[-1]["voiceover"], "voice_preset": s_voice,
                "character_sheet": lead_char, "scenes": scenes, "is_series": True, "source": "Fallback",
                "recent_fingerprints": recent_fingerprints,
                "recent_visual_fingerprints": recent_visual_fingerprints,
            },
            blueprint=blueprint, mood_key=mood_fb, char_bible=char_bible,
            lead_char=lead_char, voice_preset=s_voice, is_fallback=True,
            locked_cast=locked_cast, exp_ctx=exp_c,
        )

    def write_mini_arc_package(
        self,
        series_state: dict,
        allow_ai: bool = True,
        recent_fingerprints: list = None,
        sent_titles: list = None,
        recent_visual_fingerprints: list = None,
        experiment_ctx: dict = None,
    ) -> tuple:
        """Bangun paket Mini-Arc 3 Part tuntas + Kompilasi Long-Form (§10D)."""
        sim_state = dict(series_state or {})
        sim_state["total_planned_parts"] = 3
        parts = []
        running_fps = filter_active_fingerprints(recent_fingerprints or [])
        running_vis_fps = list(recent_visual_fingerprints or [])
        base_ctx = dict(experiment_ctx or {})

        for p_idx in (1, 2, 3):
            sim_state["current_part"] = p_idx
            p_ctx = dict(base_ctx)
            p_ctx["promise_index"] = int(base_ctx.get("promise_index", 0) or 0) + (p_idx - 1)
            part_script = self.write_series_script(
                sim_state, series_format="mini_arc_3", allow_ai=allow_ai,
                recent_fingerprints=running_fps, sent_titles=sent_titles,
                recent_visual_fingerprints=running_vis_fps, experiment_ctx=p_ctx,
            )
            parts.append(part_script)

            part_sum = part_script.get("part_summary") or part_script.get("premise", "")
            cliff = part_script.get("cliffhanger", "")
            open_loop = part_script.get("open_loop", "")
            prev_sum = sim_state.get("story_summary", "").strip()
            entry = f"[Part {p_idx} - {part_script.get('episode_title', '')}]: {part_sum}"
            sim_state["story_summary"] = f"{prev_sum}\n{entry}".strip() if prev_sum else entry
            sim_state["last_cliffhanger"] = cliff
            if open_loop:
                loops = list(sim_state.get("open_loops", []))
                if open_loop not in loops:
                    loops.append(open_loop)
                sim_state["open_loops"] = loops[-5:]

            vo_txt = " ".join(str(s.get("voiceover", "")) for s in (part_script.get("scenes") or []))
            if vo_txt.strip() and str(part_script.get("source") or "").lower() != "fallback":
                running_fps.append({
                    "title": part_script.get("title", ""),
                    "idea_id": part_script.get("idea_id", ""),
                    "series_id": part_script.get("series_id", ""),
                    "is_series": True,
                    "source": str(part_script.get("source") or "ai").lower(),
                    "fingerprint": extract_story_fingerprint(vo_txt, pacing_map=part_script.get("pacing_map")),
                })
            if allow_ai and INTER_SCRIPT_DELAY_SEC > 0 and p_idx < 3:
                time.sleep(INTER_SCRIPT_DELAY_SEC)

        if parts:
            p1_source = parts[0].get("source", "")
            for retry_idx, part in enumerate(parts[1:], start=2):
                if part.get("source") == "Fallback" and p1_source == "AI" and allow_ai:
                    print(
                        f"   🔄 [Arc Integrity] Mini-Arc Part {retry_idx} gagal AI — retry dengan konteks Part 1...",
                        flush=True,
                    )
                    p1 = parts[0]
                    repair_state = dict(sim_state)
                    repair_state["current_part"] = retry_idx
                    repair_state["_arc_repair"] = True
                    repair_state["_part1_context"] = {
                        "title": p1.get("title", ""),
                        "episode_title": p1.get("episode_title", ""),
                        "premise": p1.get("premise", ""),
                        "cliffhanger": p1.get("cliffhanger", ""),
                        "open_loop": p1.get("open_loop", ""),
                        "story_blueprint": p1.get("story_blueprint", {}),
                    }
                    p_ctx = dict(base_ctx)
                    p_ctx["promise_index"] = int(base_ctx.get("promise_index", 0) or 0) + (retry_idx - 1)
                    repaired = self.write_series_script(
                        repair_state, series_format="mini_arc_3", allow_ai=True,
                        recent_fingerprints=running_fps, sent_titles=sent_titles,
                        recent_visual_fingerprints=running_vis_fps, experiment_ctx=p_ctx,
                    )
                    if repaired and repaired.get("source") == "AI":
                        parts[retry_idx - 1] = repaired
                        print(f"   ✅ [Arc Integrity] Part {retry_idx} berhasil diperbaiki (AI).", flush=True)
                    else:
                        print(f"   ⚠️ [Arc Integrity] Part {retry_idx} tetap fallback; menggunakan hasil sebelumnya.", flush=True)

        compilation = build_mini_arc_compilation(parts, series_state)
        for pt in parts:
            pt["mini_arc_compilation"] = compilation
        return parts, compilation
