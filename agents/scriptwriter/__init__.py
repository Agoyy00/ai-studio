"""Paket modular Head Screenwriter (menggantikan monolit scriptwriter.py dengan antarmuka identik)."""

from agents.scriptwriter.director import (
    _CAMERA_SHOT_CYCLE,
    _CINEMATIC_ENVIRONMENTS,
    _ENV_MEASURED_PROFILES,
    _build_director_layers,
    _build_story_blueprint,
    _compose_4part_prompt,
    _pad_short_scenes,
    _shot_family_key,
)
from agents.scriptwriter.expression import (
    _EMOTION_SYNONYM_MAP,
    _build_pacing_and_highlights,
    _classify_vo_emotion,
    _enrich_vo_segments,
    _extract_vo_emphasis,
    _extract_voice_cast_and_segments,
    _normalize_std_emotion,
    _pick_segment_intonation,
)
from agents.scriptwriter.parser import (
    _validate_ai_script_payload,
    build_mini_arc_compilation,
    derive_premise_from_vo,
)
from agents.scriptwriter.retention import (
    _build_engagement_and_metadata,
    _ensure_retention_vo_guards,
    _infer_hook_category,
    _strip_early_subscribe_cta,
    _trim_beats_for_variant_b,
    _truncate_at_word,
)
from agents.scriptwriter.templates.fallback import (
    _build_mini_arc_fallback_beats,
    _build_series_part1_setup_beats,
    build_diverse_fallback_beats,
    select_fallback_archetype,
)
from agents.scriptwriter.templates.vaults import CURATED_STORY_VAULT, SERIES_VAULT
from agents.scriptwriter.writer import ScriptwriterAgent

__all__ = [
    "ScriptwriterAgent",
    "CURATED_STORY_VAULT",
    "SERIES_VAULT",
    "build_mini_arc_compilation",
    "derive_premise_from_vo",
    "_validate_ai_script_payload",
    "_build_pacing_and_highlights",
    "_extract_voice_cast_and_segments",
    "_normalize_std_emotion",
    "_EMOTION_SYNONYM_MAP",
]
