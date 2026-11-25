"""
Blender Headless 3D Scene Renderer for AI Animation Studio
Dijalankan oleh Blender:
  blender --background --python-exit-code 1 --python scripts/render_scene.py -- <args>

Membaca `stage` direction per adegan dan menyusun set 3D, karakter utama + cast tambahan,
makhluk/properti khusus cerita, animasi ekspresif, kamera sinematik, serta render bersih
(OpenImageDenoise di Cycles CPU atau Workbench/EEVEE).
"""
import bpy
import sys
import os
import math
import json
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from scene_builders import (
    setup_world_sky,
    build_environment,
    build_trex,
    build_shadow_monster,
    build_angry_dog,
    build_floating_blue_elephant,
    build_prop,
    attach_head_badge,
    animate_character,
    setup_and_animate_camera,
)

# ============================================================
# Parse arguments setelah "--"
# ============================================================
argv = sys.argv
if "--" in argv:
    argv = argv[argv.index("--") + 1:]
else:
    argv = []

SCENE_JSON = argv[0] if len(argv) > 0 else "{}"
OUTPUT_PATH = argv[1] if len(argv) > 1 else "/tmp/scene_frames"
CHAR_DIR = argv[2] if len(argv) > 2 else "assets/characters"
WIDTH = int(argv[3]) if len(argv) > 3 else 432
HEIGHT = int(argv[4]) if len(argv) > 4 else 768
FPS_VAL = int(argv[5]) if len(argv) > 5 else 16

scene_data = json.loads(SCENE_JSON) if SCENE_JSON else {}
duration = float(scene_data.get("duration_seconds", 5.5))
animation_action = scene_data.get("animation_action", "talking_gesture")
camera_shot = scene_data.get("camera_shot", "medium_front")
character_name = scene_data.get("character_model", "Kotak_Bimo")
environment = scene_data.get("environment", "school_courtyard")
extra_characters = scene_data.get("extra_characters", [])
extra_action = scene_data.get("extra_action", "idle")
props = scene_data.get("props", [])
creature = scene_data.get("creature", "")
head_badge = scene_data.get("head_badge", "")
head_text = scene_data.get("head_text", "")
requested_engine = scene_data.get("render_engine", "eevee")
use_oidn = bool(scene_data.get("use_denoising", True))
probe_frames = int(scene_data.get("probe_frames", 0))

total_frames = probe_frames if probe_frames > 0 else max(20, int(round(duration * FPS_VAL)))

# ============================================================
# 1. Reset Scene & Enable Addons
# ============================================================
bpy.ops.wm.read_factory_settings(use_empty=True)

if not hasattr(bpy.ops.import_scene, "gltf"):
    import addon_utils
    addon_utils.enable("io_scene_gltf2", default_set=True)

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = total_frames
scene.render.fps = FPS_VAL
scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT
scene.render.resolution_percentage = 100
if hasattr(scene.render, "use_persistent_data"):
    scene.render.use_persistent_data = True

available_engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
if requested_engine == "cycles":
    scene.render.engine = "CYCLES"
elif requested_engine == "workbench" and "BLENDER_WORKBENCH" in available_engines:
    scene.render.engine = "BLENDER_WORKBENCH"
else:
    if "BLENDER_EEVEE_NEXT" in available_engines:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    elif "BLENDER_EEVEE" in available_engines:
        scene.render.engine = "BLENDER_EEVEE"
    else:
        scene.render.engine = "CYCLES"

os.makedirs(OUTPUT_PATH, exist_ok=True)
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.image_settings.compression = 15
scene.render.filepath = os.path.join(OUTPUT_PATH, "frame_")
scene.render.use_file_extension = True

# ============================================================
# 2. World Sky & Environment 3D
# ============================================================
world = setup_world_sky(scene, environment)
build_environment(environment)


# ============================================================
# 3. Character Importer (Auto-Grounding & Scale)
# ============================================================
def get_mesh_bounds(objects):
    min_z = float("inf")
    max_z = float("-inf")
    found = False
    for obj in objects:
        if obj.type == "MESH":
            found = True
            for corner in obj.bound_box:
                world_co = obj.matrix_world @ Vector(corner)
                min_z = min(min_z, world_co.z)
                max_z = max(max_z, world_co.z)
    return (min_z, max_z) if found else (0.0, 1.8)


def import_character(char_name, position=(0, 0, 0), target_height=1.8, yaw_deg=0.0):
    glb_file = os.path.join(CHAR_DIR, f"{char_name}.glb")
    if not os.path.exists(glb_file) and os.path.isdir(CHAR_DIR):
        for f in sorted(os.listdir(CHAR_DIR)):
            if f.endswith(".glb"):
                glb_file = os.path.join(CHAR_DIR, f)
                break

    if not os.path.exists(glb_file):
        bpy.ops.mesh.primitive_cube_add(size=1.2, location=(position[0], position[1], 0.6))
        placeholder = bpy.context.active_object
        return {"root": placeholder, "parts": {}}

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_file)
    after = set(bpy.data.objects)
    new_objects = list(after - before)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    rig_root = bpy.context.active_object
    rig_root.name = f"Rig_{char_name}"

    for obj in new_objects:
        if obj.parent is None or obj.parent not in new_objects:
            obj.parent = rig_root

    bpy.context.view_layer.update()
    min_z, max_z = get_mesh_bounds(new_objects)
    height = max(0.1, max_z - min_z)
    scale_factor = target_height / height
    rig_root.scale = (scale_factor, scale_factor, scale_factor)
    bpy.context.view_layer.update()

    min_z_scaled, _ = get_mesh_bounds(new_objects)
    rig_root.location = (position[0], position[1], position[2] - min_z_scaled)
    rig_root.rotation_euler.z = math.radians(yaw_deg)
    bpy.context.view_layer.update()

    for obj in new_objects:
        if obj.rotation_mode != "XYZ":
            obj.rotation_euler = obj.rotation_quaternion.to_euler("XYZ") if obj.rotation_mode == "QUATERNION" else obj.rotation_euler
            obj.rotation_mode = "XYZ"

    # Sync ke diffuse_color untuk mode Workbench
    for obj in new_objects:
        if obj.type == "MESH" and obj.data:
            for mat in obj.data.materials:
                if mat and mat.use_nodes and mat.node_tree:
                    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bsdf and "Base Color" in bsdf.inputs:
                        mat.diffuse_color = tuple(bsdf.inputs["Base Color"].default_value)

    parts = {}
    part_keywords = {
        "head": ["kepala", "head"],
        "body": ["badan", "body", "torso"],
        "arm_l": ["tangankiri", "arm_l", "leftarm"],
        "arm_r": ["tangankanan", "arm_r", "rightarm"],
        "leg_l": ["kakikiri", "leg_l", "leftleg"],
        "leg_r": ["kakikanan", "leg_r", "rightleg"],
    }
    for obj in new_objects:
        low_name = obj.name.lower()
        for key, kws in part_keywords.items():
            if any(kw in low_name for kw in kws) and key not in parts:
                parts[key] = obj

    return {"root": rig_root, "parts": parts}


# Posisikan karakter utama agar pas dengan komposisi shot
main_pos = (0.0, 0.0, 0.0)
main_yaw = 0.0
if camera_shot == "over_shoulder":
    main_pos = (0.4, -0.4, 0.0)
    main_yaw = 160.0  # Menghadap ke arah bahu memandang objek di depan
elif camera_shot == "two_shot_dialogue" and extra_characters:
    main_pos = (-1.1, 0.0, 0.0)
    main_yaw = 40.0

main_char = import_character(character_name, position=main_pos, target_height=1.8, yaw_deg=main_yaw)

# Badge di atas kepala utama (misal angka -999 atau aura emas)
if head_badge in ("num_-999", "num_-999_green"):
    attach_head_badge(main_char["root"], head_badge, "-999")
elif head_badge in ("gold_aura", "black_gold_aura"):
    attach_head_badge(main_char["root"], "aura_black_gold" if head_badge == "black_gold_aura" else "aura_gold")

# Extra cast dengan posisi proporsional agar tidak kepotong frame
extra_char_rigs = []
for i, ec in enumerate(extra_characters[:2]):
    if camera_shot == "two_shot_dialogue":
        pos = (1.15 + i * 1.4, 0.3, 0.0)
        yaw = -40.0
    elif camera_shot == "over_shoulder":
        pos = (-1.2 + i * 2.2, 2.2, 0.0)
        yaw = -15.0
    else:
        side = 1 if i % 2 == 0 else -1
        pos = (side * (1.5 + i * 0.5), 1.4, 0.0)
        yaw = -25.0 * side

    ec_rig = import_character(ec, position=pos, target_height=1.8, yaw_deg=yaw)
    extra_char_rigs.append(ec_rig)

    if head_badge == "others_aura":
        attach_head_badge(ec_rig["root"], "aura_blue" if i == 0 else "aura_gold")
    elif head_badge == "num_others_good":
        attach_head_badge(ec_rig["root"], "num_green", "92" if i == 0 else "85")

# ============================================================
# 4. Story Creatures & Props
# ============================================================
if creature == "trex_outside":
    build_trex(loc=(1.8, 3.8, 0.0), yaw_deg=-25.0)
elif creature == "trex_attack":
    build_trex(loc=(2.1, 3.4, 0.0), yaw_deg=-35.0)
elif creature == "giant_cat_vs_trex":
    cat_rig = import_character("Kotak_Oyen", position=(-1.4, 4.5, 0.0), target_height=5.2, yaw_deg=-15.0)
    animate_character(cat_rig, "celebrate", total_frames, FPS_VAL)
    build_trex(loc=(2.8, 5.2, 0.0), yaw_deg=-140.0)
elif creature == "giant_cat":
    cat_rig = import_character("Kotak_Oyen", position=(0.8, 3.6, 0.0), target_height=4.8, yaw_deg=-20.0)
    animate_character(cat_rig, "idle_confused", total_frames, FPS_VAL)
elif creature == "shadow_monster":
    build_shadow_monster(loc=(0.0, 4.5, 0.0), shattered=False)
elif creature == "shadow_monster_shatter":
    build_shadow_monster(loc=(0.0, 4.5, 0.0), shattered=True)
elif creature == "angry_dog":
    build_angry_dog(loc=(-0.9, 1.8, 0.0))
elif creature == "floating_blue_cube":
    build_floating_blue_elephant(loc=(1.4, 0.3, 1.9))

for prop in props:
    loc = (2.0, 2.2, 0.0) if prop == "red_car" else None
    build_prop(prop, loc=loc)

# ============================================================
# 5. Character Actions & Camera Choreography
# ============================================================
animate_character(main_char, animation_action, total_frames, FPS_VAL)
for i, ec_rig in enumerate(extra_char_rigs):
    act = extra_action if extra_action else ("talking_gesture" if i == 0 else "idle")
    animate_character(ec_rig, act, total_frames, FPS_VAL)

# Lighting
bpy.ops.object.light_add(type="SUN", location=(4.0, -4.0, 9.0))
sun = bpy.context.active_object
sun.data.energy = 1.6 if environment in ("dark_lab", "storm_sky") else 3.2
sun.data.color = (0.85, 0.88, 1.0) if environment in ("dark_lab", "storm_sky") else (1.0, 0.96, 0.90)
sun.rotation_euler = (math.radians(52), math.radians(15), math.radians(-28))

if scene.render.engine != "CYCLES":
    bpy.ops.object.light_add(type="AREA", location=(-3.0, -4.0, 4.0))
    fill = bpy.context.active_object
    fill.data.energy = 90
    fill.data.size = 5
    fill.rotation_euler = (math.radians(60), 0, math.radians(45))

# Target kamera menyesuaikan apakah ada makhluk raksasa di adegan
cam_target_loc = (0.0, 1.6, 2.0) if creature in ("giant_cat", "giant_cat_vs_trex", "trex_outside", "trex_attack", "shadow_monster") else (0.0, 0.2, 1.15)
setup_and_animate_camera(scene, camera_shot, total_frames, target_loc=cam_target_loc)

# ============================================================
# 6. Render Engine Quality & Speed Tuning
# ============================================================
if scene.render.engine == "CYCLES":
    if not hasattr(scene, "cycles"):
        import addon_utils
        addon_utils.enable("cycles", default_set=True)
    cycles_cfg = getattr(scene, "cycles", None)
    if cycles_cfg:
        settings = [
            ("device", "CPU"),
            ("samples", 4),
            ("use_adaptive_sampling", False),
            ("max_bounces", 1),
            ("diffuse_bounces", 1),
            ("glossy_bounces", 0),
            ("transmission_bounces", 0),
            ("volume_bounces", 0),
            ("transparent_max_bounces", 2),
            ("use_denoising", use_oidn),
        ]
        if use_oidn:
            settings.extend([
                ("denoiser", "OPENIMAGEDENOISE"),
                ("denoising_input_passes", "RGB_ALBEDO_NORMAL"),
            ])
        for attr, val in settings:
            if hasattr(cycles_cfg, attr):
                try:
                    setattr(cycles_cfg, attr, val)
                except Exception:
                    pass

elif scene.render.engine == "BLENDER_WORKBENCH":
    world.use_nodes = False
    shading = scene.display.shading
    for attr, val in [
        ("light", "STUDIO"),
        ("color_type", "MATERIAL"),
        ("background_type", "WORLD"),
        ("show_shadows", True),
        ("show_object_outline", True),
        ("show_cavity", True),
    ]:
        if hasattr(shading, attr):
            setattr(shading, attr, val)

else:
    eevee = getattr(scene, "eevee", None)
    if eevee:
        for attr, val in [
            ("taa_render_samples", 4),
            ("use_raytracing", False),
            ("use_taa_reprojection", False),
            ("shadow_step_count", 2),
            ("gi_diffuse_bounces", 0),
            ("use_bloom", False),
        ]:
            if hasattr(eevee, attr):
                setattr(eevee, attr, val)

print(
    f"🎬 Rendering {total_frames}f {WIDTH}x{HEIGHT}@{FPS_VAL}fps | {scene.render.engine} | "
    f"env={environment} act={animation_action} shot={camera_shot} creature={creature or 'none'}",
    flush=True,
)
bpy.ops.render.render(animation=True)
print(f"✅ Render complete: {OUTPUT_PATH}", flush=True)
