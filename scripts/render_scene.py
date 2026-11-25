"""
Blender Headless 3D Scene Renderer for AI Animation Studio (Level Up Edition)
Dijalankan oleh Blender:
  blender --background --python-exit-code 1 --python scripts/render_scene.py -- <args>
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
    build_vfx,
    animate_character,
    setup_and_animate_camera,
)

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
creature_action = scene_data.get("creature_action", "")
head_badge = scene_data.get("head_badge", "")
vfx = scene_data.get("vfx", "")
face_target = scene_data.get("face_target", "")
requested_engine = scene_data.get("render_engine", "eevee")
use_oidn = bool(scene_data.get("use_denoising", True))
probe_frames = int(scene_data.get("probe_frames", 0))

total_frames = probe_frames if probe_frames > 0 else max(20, int(round(duration * FPS_VAL)))

# ============================================================
# 1. Reset Scene, Color Management & Render Output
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

# Standard color transform agar emas/biru menyala tajam tidak memucat jadi putih/krem
try:
    scene.view_settings.view_transform = "Standard"
except Exception:
    pass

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
# 3. Character Importer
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


# ============================================================
# 4. Cast Staging (Posisi & Arah Hadap Akurat, Nol Terpotong!)
# ============================================================
main_pos = (0.0, 0.0, 0.0)
main_yaw = 0.0  # 0 = menghadap kamera (-Y)

if face_target == "back_window":
    main_pos = (-0.5, 1.0, 0.0)
    main_yaw = 165.0  # Menghadap jendela di belakang (+Y)
elif face_target == "mirror":
    main_pos = (0.3, 0.0, 0.0)
    main_yaw = 130.0  # Menghadap cermin di kiri-belakang (-1.1, 2.0)
elif camera_shot == "over_shoulder":
    main_pos = (0.4, -0.4, 0.0)
    main_yaw = 160.0
elif extra_characters and len(extra_characters) == 1:
    # Two-shot: Bimo di kiri, lawan bicara di kanan saling menghadap!
    main_pos = (-1.05, 0.0, 0.0)
    main_yaw = 32.0 if extra_action in ("laugh_point", "talking_gesture") else 0.0
elif extra_characters and len(extra_characters) >= 2:
    # Three-shot: Bimo tetap masuk rapi di tengah/kiri, teman di kiri & kanan tanpa kepotong
    if animation_action == "bullied_sad":
        main_pos = (-1.35, 0.0, 0.0)
        main_yaw = 35.0
    else:
        main_pos = (0.0, 0.0, 0.0)
        main_yaw = 0.0

main_char = import_character(character_name, position=main_pos, target_height=1.8, yaw_deg=main_yaw)

# Badge di atas kepala utama
if head_badge in ("num_-999", "num_-999_green"):
    attach_head_badge(main_char["root"], head_badge, "-999", total_frames, FPS_VAL)
elif head_badge in ("gold_aura", "black_gold_aura"):
    attach_head_badge(
        main_char["root"],
        "aura_black_gold" if head_badge == "black_gold_aura" else "aura_gold",
        frames=total_frames,
        fps_val=FPS_VAL,
    )

# Posisikan Extra Characters sesuai jumlah & koreografi
extra_char_rigs = []
for i, ec in enumerate(extra_characters[:2]):
    if extra_action == "knocked_down":
        if i == 0:
            # Ketua kelas tumbang telentang di depan-kanan agar terlihat jelas!
            pos = (1.55, 0.7, 0.0)
            yaw = -20.0
        else:
            # Teman lain di sebelah kiri mundur ketakutan tanpa menabrak ketua kelas
            pos = (-1.65, 0.65, 0.0)
            yaw = 20.0
    elif animation_action == "bullied_sad":
        # Para pembully berdiri di kanan MENGHADAP KE BIMO (-X)
        pos = (1.15 + i * 1.15, 0.4 + i * 0.35, 0.0)
        yaw = -75.0
    elif len(extra_characters) == 1:
        if face_target == "back_window":
            pos = (0.85, 1.3, 0.0)
            yaw = -165.0
        else:
            pos = (1.15, 0.2, 0.0)
            yaw = -35.0
    else:
        # 2 karakter ekstra mengapit kiri (-1.65) dan kanan (+1.65) di Y=0.45 agar UTUH dalam wide/three-shot!
        pos = (-1.65, 0.45, 0.0) if i == 0 else (1.65, 0.45, 0.0)
        yaw = 18.0 if i == 0 else -18.0

    ec_rig = import_character(ec, position=pos, target_height=1.8, yaw_deg=yaw)
    extra_char_rigs.append(ec_rig)

    if head_badge == "others_aura":
        if extra_action == "knocked_down" and i == 0:
            pass  # Aura emasnya padam & jatuh ke tanah lewat prop fallen_gold_aura!
        else:
            aura_type = "aura_blue" if i == 0 else ("aura_gold" if animation_action == "sit_desk" else "aura_orange")
            attach_head_badge(ec_rig["root"], aura_type, frames=total_frames, fps_val=FPS_VAL)
    elif head_badge == "num_others_good":
        attach_head_badge(ec_rig["root"], "num_green", "92" if i == 0 else "85", frames=total_frames, fps_val=FPS_VAL)

# ============================================================
# 5. Story Creatures, Props & VFX
# ============================================================
if creature == "trex_outside":
    build_trex(loc=(1.8, 3.8, 0.0), yaw_deg=-25.0, action=creature_action or "look_confused", frames=total_frames, fps_val=FPS_VAL)
elif creature == "trex_attack":
    build_trex(loc=(2.1, 3.4, 0.0), yaw_deg=-35.0, action=creature_action or "bite_car", frames=total_frames, fps_val=FPS_VAL)
elif creature == "giant_cat_vs_trex":
    cat_rig = import_character("Kotak_Oyen", position=(-1.4, 4.5, 0.0), target_height=5.0, yaw_deg=-15.0)
    animate_character(cat_rig, "celebrate", total_frames, FPS_VAL)
    build_trex(loc=(2.6, 5.0, 0.0), yaw_deg=-130.0, action="flee_scared", frames=total_frames, fps_val=FPS_VAL)
elif creature == "giant_cat":
    cat_rig = import_character("Kotak_Oyen", position=(1.2, 3.8, 0.0), target_height=4.8, yaw_deg=-25.0)
    animate_character(cat_rig, "idle_confused", total_frames, FPS_VAL)
elif creature == "shadow_monster":
    build_shadow_monster(loc=(0.0, 4.5, 0.0), mode=creature_action or "roar_drain", frames=total_frames, fps_val=FPS_VAL)
elif creature == "shadow_monster_shatter":
    build_shadow_monster(loc=(0.0, 3.8, 0.0), mode="shatter", frames=total_frames, fps_val=FPS_VAL)
elif creature == "angry_dog":
    build_angry_dog(loc=(-0.9, 1.8, 0.0), frames=total_frames, fps_val=FPS_VAL)
elif creature == "floating_blue_cube":
    build_floating_blue_elephant(loc=(1.4, 0.4, 1.9), frames=total_frames, fps_val=FPS_VAL)

for prop in props:
    loc = (2.0, 2.2, 0.0) if prop == "red_car" else None
    build_prop(prop, loc=loc, frames=total_frames, fps_val=FPS_VAL)

if vfx:
    build_vfx(vfx, frames=total_frames, fps_val=FPS_VAL)

# ============================================================
# 6. Character Actions & Camera Choreography
# ============================================================
animate_character(main_char, animation_action, total_frames, FPS_VAL)
for i, ec_rig in enumerate(extra_char_rigs):
    act = extra_action if extra_action else ("talking_gesture" if i == 0 else "idle")
    if act == "knocked_down" and i > 0:
        act = "cower_fear"
    animate_character(ec_rig, act, total_frames, FPS_VAL)

# Lighting: 1 Key SUN bershadow + 1 Soft Fill SUN tanpa shadow (0 overhead raytrace, interior tetap cerah!)
bpy.ops.object.light_add(type="SUN", location=(4.0, -4.0, 9.0))
sun = bpy.context.active_object
sun.data.energy = 1.4 if environment in ("dark_lab", "storm_sky", "classroom_storm") else 2.8
sun.data.color = (0.85, 0.88, 1.0) if environment in ("dark_lab", "storm_sky", "classroom_storm") else (1.0, 0.96, 0.90)
sun.rotation_euler = (math.radians(52), math.radians(15), math.radians(-28))

bpy.ops.object.light_add(type="SUN", location=(-4.0, -5.0, 4.0))
fill_sun = bpy.context.active_object
fill_sun.data.energy = 0.45 if environment in ("dark_lab", "storm_sky", "classroom_storm") else 0.95
fill_sun.data.color = (0.82, 0.90, 1.0)
fill_sun.rotation_euler = (math.radians(68), math.radians(-10), math.radians(32))
if hasattr(fill_sun.data, "use_shadow"):
    fill_sun.data.use_shadow = False

is_giant_creature = creature in ("giant_cat", "giant_cat_vs_trex", "trex_outside", "trex_attack", "shadow_monster")
cam_target_loc = (0.0, 1.6, 2.0) if is_giant_creature else (0.0, 0.25, 1.2)
num_cast = 1 + len(extra_char_rigs)
setup_and_animate_camera(scene, camera_shot, total_frames, target_loc=cam_target_loc, num_cast=num_cast)

# ============================================================
# 7. Engine Tuning (Cepat Tanpa Mengorbankan Kualitas)
# ============================================================
if scene.render.engine == "CYCLES":
    if not hasattr(scene, "cycles"):
        import addon_utils
        addon_utils.enable("cycles", default_set=True)
    cycles_cfg = getattr(scene, "cycles", None)
    if cycles_cfg:
        settings = [
            ("device", "CPU"),
            ("samples", 3),
            ("use_adaptive_sampling", False),
            ("max_bounces", 0),
            ("diffuse_bounces", 0),
            ("glossy_bounces", 0),
            ("transmission_bounces", 0),
            ("volume_bounces", 0),
            ("transparent_max_bounces", 1),
            ("use_auto_tile", False),
            ("use_denoising", use_oidn),
        ]
        if use_oidn:
            settings.extend([
                ("denoiser", "OPENIMAGEDENOISE"),
                ("denoising_input_passes", "RGB_ALBEDO"),
                ("denoising_prefilter", "FAST"),
            ])
        for attr, val in settings:
            if hasattr(cycles_cfg, attr):
                try:
                    setattr(cycles_cfg, attr, val)
                except Exception:
                    pass

elif scene.render.engine == "BLENDER_WORKBENCH":
    world.use_nodes = False
    if hasattr(scene.display, "render_aa"):
        scene.display.render_aa = "FXAA"
    shading = scene.display.shading
    for attr, val in [
        ("light", "STUDIO"),
        ("color_type", "MATERIAL"),
        ("background_type", "WORLD"),
        ("show_shadows", True),
        ("show_object_outline", True),
        ("show_cavity", False),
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
    f"env={environment} act={animation_action} shot={camera_shot} vfx={vfx or 'none'} creature={creature or 'none'}",
    flush=True,
)
bpy.ops.render.render(animation=True)
print(f"✅ Render complete: {OUTPUT_PATH}", flush=True)
