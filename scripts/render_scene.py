"""
Blender Headless 3D Scene Renderer for AI Animation Studio
Dijalankan oleh Blender: blender --background --python scripts/render_scene.py -- <args>

Render animasi 3D pendek (5-7 detik) per adegan menggunakan karakter GLB kotak-kotak
(dengan animasi terpisah untuk Kepala, Badan, TanganKiri/Kanan, KakiKiri/Kanan)
dan environment 3D sederhana. Output: video MP4 per scene.
"""
import bpy
import sys
import os
import math
import json
from mathutils import Vector

# ============================================================
# Parse arguments setelah "--"
# ============================================================
argv = sys.argv
if "--" in argv:
    argv = argv[argv.index("--") + 1:]
else:
    argv = []

SCENE_JSON = argv[0] if len(argv) > 0 else ""
OUTPUT_PATH = argv[1] if len(argv) > 1 else "/tmp/scene_render.mp4"
CHAR_DIR = argv[2] if len(argv) > 2 else "assets/characters"
WIDTH = int(argv[3]) if len(argv) > 3 else 720
HEIGHT = int(argv[4]) if len(argv) > 4 else 1280
FPS_VAL = int(argv[5]) if len(argv) > 5 else 30

scene_data = json.loads(SCENE_JSON) if SCENE_JSON else {}
duration = float(scene_data.get("duration_seconds", 5.5))
camera_motion = scene_data.get("camera_motion", "zoom_in")
animation_action = scene_data.get("animation_action", "idle")
character_name = scene_data.get("character_model", "Kotak_Bimo")
environment = scene_data.get("environment", "outdoor_courtyard")
extra_characters = scene_data.get("extra_characters", [])

total_frames = max(30, int(duration * FPS_VAL))

# ============================================================
# 1. Reset Scene & Compatible Render Engine
# ============================================================
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = total_frames
scene.render.fps = FPS_VAL
scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT
scene.render.resolution_percentage = 100

# Auto-detect EEVEE engine name across Blender 3.x, 4.0-4.1, and 4.2+
available_engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
if "BLENDER_EEVEE_NEXT" in available_engines:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
elif "BLENDER_EEVEE" in available_engines:
    scene.render.engine = "BLENDER_EEVEE"
else:
    scene.render.engine = "CYCLES"

os.makedirs(os.path.dirname(os.path.abspath(OUTPUT_PATH)), exist_ok=True)
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
scene.render.ffmpeg.audio_codec = 'NONE'
scene.render.filepath = OUTPUT_PATH
scene.render.use_file_extension = False

# ============================================================
# 2. Environment / Background Setup
# ============================================================
ENVIRONMENTS = {
    "school_hallway": {
        "ground_color": (0.72, 0.68, 0.62, 1),
        "sky_top": (0.15, 0.25, 0.45),
        "sky_bottom": (0.5, 0.6, 0.7),
        "wall_color": (0.85, 0.82, 0.75, 1),
        "has_walls": True,
    },
    "classroom": {
        "ground_color": (0.6, 0.55, 0.45, 1),
        "sky_top": (0.2, 0.3, 0.5),
        "sky_bottom": (0.6, 0.65, 0.7),
        "wall_color": (0.9, 0.88, 0.8, 1),
        "has_walls": True,
    },
    "outdoor_courtyard": {
        "ground_color": (0.35, 0.55, 0.25, 1),
        "sky_top": (0.1, 0.35, 0.75),
        "sky_bottom": (0.55, 0.8, 0.98),
        "wall_color": None,
        "has_walls": False,
    },
    "dark_room": {
        "ground_color": (0.1, 0.1, 0.12, 1),
        "sky_top": (0.02, 0.02, 0.05),
        "sky_bottom": (0.08, 0.08, 0.12),
        "wall_color": (0.15, 0.14, 0.16, 1),
        "has_walls": True,
    },
    "sky_dramatic": {
        "ground_color": (0.2, 0.18, 0.15, 1),
        "sky_top": (0.5, 0.12, 0.12),
        "sky_bottom": (0.9, 0.45, 0.15),
        "wall_color": None,
        "has_walls": False,
    },
    "night_city": {
        "ground_color": (0.12, 0.12, 0.15, 1),
        "sky_top": (0.02, 0.02, 0.08),
        "sky_bottom": (0.1, 0.08, 0.22),
        "wall_color": (0.2, 0.18, 0.22, 1),
        "has_walls": True,
    },
}

env_cfg = ENVIRONMENTS.get(environment, ENVIRONMENTS["outdoor_courtyard"])

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
nodes = world.node_tree.nodes
links = world.node_tree.links
nodes.clear()

bg_node = nodes.new("ShaderNodeBackground")
out_node = nodes.new("ShaderNodeOutputWorld")
grad_node = nodes.new("ShaderNodeTexGradient")
mapping_node = nodes.new("ShaderNodeMapping")
coord_node = nodes.new("ShaderNodeTexCoord")
ramp_node = nodes.new("ShaderNodeValToRGB")

# Rotate gradient 90 deg on Y so it goes vertically Z bottom->top
mapping_node.inputs["Rotation"].default_value = (0, math.radians(90), 0)
links.new(coord_node.outputs["Generated"], mapping_node.inputs["Vector"])
links.new(mapping_node.outputs["Vector"], grad_node.inputs["Vector"])
links.new(grad_node.outputs["Fac"], ramp_node.inputs["Fac"])
links.new(ramp_node.outputs["Color"], bg_node.inputs["Color"])
links.new(bg_node.outputs["Background"], out_node.inputs["Surface"])

bg_node.inputs["Strength"].default_value = 1.4
ramp_node.color_ramp.elements[0].color = (*env_cfg["sky_bottom"], 1)
ramp_node.color_ramp.elements[1].color = (*env_cfg["sky_top"], 1)

# Ground plane
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
ground_mat = bpy.data.materials.new("GroundMat")
ground_mat.use_nodes = True
ground_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = env_cfg["ground_color"]
ground_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
ground.data.materials.append(ground_mat)

if env_cfg["has_walls"]:
    wall_mat = bpy.data.materials.new("WallMat")
    wall_mat.use_nodes = True
    wall_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = env_cfg["wall_color"]
    wall_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 7, 3.5))
    back_wall = bpy.context.active_object
    back_wall.scale = (20, 0.3, 7)
    back_wall.name = "BackWall"
    back_wall.data.materials.append(wall_mat)

    for x_pos, name in [(-8, "LeftWall"), (8, "RightWall")]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x_pos, 0, 3.5))
        wall = bpy.context.active_object
        wall.scale = (0.3, 18, 7)
        wall.name = name
        wall.data.materials.append(wall_mat)


# ============================================================
# 3. Import GLB Character(s) + Find Limbs + Grounding
# ============================================================
def get_mesh_bounds(objects):
    """Hitung min_z dan max_z world-space dari semua mesh dalam objects."""
    min_z = float("inf")
    max_z = float("-inf")
    found = False
    for obj in objects:
        if obj.type == "MESH":
            found = True
            for corner in obj.bound_box:
                world_co = obj.matrix_world @ Vector(corner)
                if world_co.z < min_z:
                    min_z = world_co.z
                if world_co.z > max_z:
                    max_z = world_co.z
    if not found:
        return 0.0, 1.8
    return min_z, max_z


def import_character(char_name, position=(0, 0, 0)):
    """Import GLB character, normalize tinggi ke 1.8m, napak di Z=0, dan deteksi bagian tubuh."""
    glb_file = os.path.join(CHAR_DIR, f"{char_name}.glb")
    if not os.path.exists(glb_file) and os.path.isdir(CHAR_DIR):
        for f in sorted(os.listdir(CHAR_DIR)):
            if f.endswith(".glb"):
                glb_file = os.path.join(CHAR_DIR, f)
                break

    if not os.path.exists(glb_file):
        print(f"WARNING: Character file not found: {glb_file}")
        bpy.ops.mesh.primitive_cube_add(size=1.2, location=(position[0], position[1], 0.6))
        placeholder = bpy.context.active_object
        placeholder.name = f"Char_{char_name}"
        return {"root": placeholder, "parts": {}}

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_file)
    after = set(bpy.data.objects)
    new_objects = list(after - before)

    # Buat Empty parent sebagai rig kontrol utama
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    rig_root = bpy.context.active_object
    rig_root.name = f"Rig_{char_name}"

    for obj in new_objects:
        if obj.parent is None or obj.parent not in new_objects:
            obj.parent = rig_root

    bpy.context.view_layer.update()
    min_z, max_z = get_mesh_bounds(new_objects)
    height = max(0.1, max_z - min_z)
    scale_factor = 1.8 / height
    rig_root.scale = (scale_factor, scale_factor, scale_factor)
    bpy.context.view_layer.update()

    # Geser Z supaya kaki tepat menyentuh lantai (Z = 0)
    min_z_scaled, _ = get_mesh_bounds(new_objects)
    rig_root.location = (position[0], position[1], position[2] - min_z_scaled)
    bpy.context.view_layer.update()

    # Deteksi bagian tubuh karakter kotak (Badan, Kepala, TanganKiri, TanganKanan, KakiKiri, KakiKanan)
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


main_char = import_character(character_name, position=(0, 0, 0))

extra_char_rigs = []
for i, ec in enumerate(extra_characters):
    x_offset = (i + 1) * 1.6 * (1 if i % 2 == 0 else -1)
    ec_rig = import_character(ec, position=(x_offset, 0.8, 0))
    # Hadapkan sedikit ke karakter utama
    ec_rig["root"].rotation_euler.z = math.radians(-20 if x_offset > 0 else 20)
    extra_char_rigs.append(ec_rig)

# ============================================================
# 4. Lighting Setup
# ============================================================
bpy.ops.object.light_add(type='SUN', location=(4, -3, 8))
sun = bpy.context.active_object
sun.data.energy = 3.0
sun.data.color = (1.0, 0.95, 0.88)
sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-30))

bpy.ops.object.light_add(type='AREA', location=(-3, -4, 4))
fill = bpy.context.active_object
fill.data.energy = 120
fill.data.size = 5
fill.data.color = (0.75, 0.85, 1.0)
fill.rotation_euler = (math.radians(60), 0, math.radians(45))

bpy.ops.object.light_add(type='SPOT', location=(0, 5, 5))
rim = bpy.context.active_object
rim.data.energy = 220
rim.data.color = (1.0, 0.9, 0.75)
rim.data.spot_size = math.radians(60)
rim.rotation_euler = (math.radians(-45), 0, math.radians(180))

# ============================================================
# 5. Camera Setup & Tracking Target
# ============================================================
bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 1.0))
cam_target = bpy.context.active_object
cam_target.name = "CameraTarget"

bpy.ops.object.camera_add(location=(0, -5.0, 1.8))
cam = bpy.context.active_object
cam.name = "MainCamera"
scene.camera = cam
cam.data.lens = 45
cam.data.sensor_width = 36

track_constraint = cam.constraints.new(type="TRACK_TO")
track_constraint.target = cam_target
track_constraint.track_axis = "TRACK_NEGATIVE_Z"
track_constraint.up_axis = "UP_Y"


def animate_camera(cam_obj, motion_type, frames):
    if motion_type == "zoom_in":
        cam_obj.location = (0, -6.0, 1.9)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -3.6, 1.5)
        cam_obj.keyframe_insert(data_path="location", frame=frames)

    elif motion_type == "zoom_out":
        cam_obj.location = (0, -3.6, 1.5)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -6.0, 1.9)
        cam_obj.keyframe_insert(data_path="location", frame=frames)

    elif motion_type == "pan_right":
        cam_obj.location = (-2.0, -4.8, 1.7)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (2.0, -4.8, 1.7)
        cam_obj.keyframe_insert(data_path="location", frame=frames)

    elif motion_type == "pan_left":
        cam_obj.location = (2.0, -4.8, 1.7)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (-2.0, -4.8, 1.7)
        cam_obj.keyframe_insert(data_path="location", frame=frames)

    elif motion_type == "orbit":
        step = max(1, frames // 16)
        for f in range(1, frames + 1, step):
            angle = (f / frames) * math.radians(40) - math.radians(20)
            radius = 5.0
            cam_obj.location = (math.sin(angle) * radius, -math.cos(angle) * radius, 1.7)
            cam_obj.keyframe_insert(data_path="location", frame=f)
    else:
        cam_obj.location = (0, -5.2, 1.8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -4.2, 1.6)
        cam_obj.keyframe_insert(data_path="location", frame=frames)


animate_camera(cam, camera_motion, total_frames)


# ============================================================
# 6. Character Limb & Body Animation (Dikotaku Style)
# ============================================================
def smooth_fcurves(obj):
    try:
        if obj and obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'
    except Exception:
        pass


def animate_character(char_rig, action_name, frames):
    """Animasikan root + bagian tubuh (kepala, tangan, kaki) secara prosedural."""
    root = char_rig.get("root")
    parts = char_rig.get("parts", {})
    if root is None:
        return

    base_loc = list(root.location)
    base_rot = list(root.rotation_euler)
    part_base_rot = {k: list(p.rotation_euler) for k, p in parts.items()}

    step = max(1, FPS_VAL // 10)  # ~3 frame sekali

    for f in range(1, frames + 1, step):
        t = (f - 1) / max(1, frames - 1)
        sec = (f - 1) / FPS_VAL

        # Default offsets
        dz = 0.0
        dy = 0.0
        root_rx = 0.0
        root_rz = 0.0
        head_rx, head_rz = 0.0, 0.0
        arm_l_rx, arm_r_rx = 0.0, 0.0
        arm_l_ry, arm_r_ry = 0.0, 0.0
        leg_l_rx, leg_r_rx = 0.0, 0.0

        if action_name == "walk":
            phase = sec * 6.0
            dy = (t - 0.5) * 1.8
            dz = abs(math.sin(phase)) * 0.06
            leg_l_rx = math.sin(phase) * 0.55
            leg_r_rx = -math.sin(phase) * 0.55
            arm_l_rx = -math.sin(phase) * 0.45
            arm_r_rx = math.sin(phase) * 0.45
            head_rz = math.sin(phase * 0.5) * 0.08

        elif action_name == "run":
            phase = sec * 11.0
            dy = (t - 0.5) * 3.0
            dz = abs(math.sin(phase)) * 0.14
            root_rx = 0.12  # Condong ke depan
            leg_l_rx = math.sin(phase) * 0.85
            leg_r_rx = -math.sin(phase) * 0.85
            arm_l_rx = -math.sin(phase) * 0.8
            arm_r_rx = math.sin(phase) * 0.8

        elif action_name == "shocked":
            # Lompat kaget di awal lalu gemetar
            if t < 0.25:
                dz = math.sin((t / 0.25) * math.pi) * 0.35
                root_rx = -0.15 * math.sin((t / 0.25) * math.pi)
            else:
                dz = math.sin(sec * 18.0) * 0.02
            arm_l_rx = -1.2
            arm_r_rx = -1.2
            arm_l_ry = -0.35
            arm_r_ry = 0.35
            head_rx = -0.15

        elif action_name == "talking":
            phase = sec * 5.0
            dz = math.sin(phase * 0.6) * 0.03
            head_rx = math.sin(phase * 1.3) * 0.12
            head_rz = math.sin(phase * 0.7) * 0.15
            arm_l_rx = -0.35 + math.sin(phase) * 0.25
            arm_r_rx = -0.35 + math.cos(phase) * 0.25

        elif action_name == "angry":
            phase = sec * 8.0
            dz = abs(math.sin(phase)) * 0.05
            root_rx = 0.1
            head_rx = 0.12
            arm_l_rx = -0.8 + math.sin(phase) * 0.3
            arm_r_rx = -0.8 - math.sin(phase) * 0.3

        elif action_name == "heroic_pose":
            phase = sec * 2.5
            dz = 0.1 + math.sin(phase) * 0.08
            arm_l_ry = -0.4
            arm_r_ry = 0.4
            arm_l_rx = -0.3
            arm_r_rx = -0.3
            head_rx = -0.1

        elif action_name == "look_around":
            phase = sec * 2.5
            head_rz = math.sin(phase) * 0.45
            root_rz = math.sin(phase * 0.5) * 0.12
            dz = math.sin(phase * 2.0) * 0.02

        elif action_name == "celebrate":
            phase = sec * 8.0
            dz = abs(math.sin(phase)) * 0.32
            arm_l_rx = -2.3 + math.sin(phase) * 0.2
            arm_r_rx = -2.3 - math.sin(phase) * 0.2
            head_rx = -0.15

        else:  # idle / sitting
            phase = sec * 2.5
            dz = math.sin(phase) * 0.03
            head_rz = math.sin(phase * 0.6) * 0.06
            arm_l_rx = math.sin(phase) * 0.05
            arm_r_rx = -math.sin(phase) * 0.05

        # Apply to root
        root.location = (base_loc[0], base_loc[1] + dy, base_loc[2] + dz)
        root.rotation_euler = (base_rot[0] + root_rx, base_rot[1], base_rot[2] + root_rz)
        root.keyframe_insert(data_path="location", frame=f)
        root.keyframe_insert(data_path="rotation_euler", frame=f)

        # Apply to limbs if detected
        if "head" in parts:
            br = part_base_rot["head"]
            parts["head"].rotation_euler = (br[0] + head_rx, br[1], br[2] + head_rz)
            parts["head"].keyframe_insert(data_path="rotation_euler", frame=f)
        if "arm_l" in parts:
            br = part_base_rot["arm_l"]
            parts["arm_l"].rotation_euler = (br[0] + arm_l_rx, br[1] + arm_l_ry, br[2])
            parts["arm_l"].keyframe_insert(data_path="rotation_euler", frame=f)
        if "arm_r" in parts:
            br = part_base_rot["arm_r"]
            parts["arm_r"].rotation_euler = (br[0] + arm_r_rx, br[1] + arm_r_ry, br[2])
            parts["arm_r"].keyframe_insert(data_path="rotation_euler", frame=f)
        if "leg_l" in parts:
            br = part_base_rot["leg_l"]
            parts["leg_l"].rotation_euler = (br[0] + leg_l_rx, br[1], br[2])
            parts["leg_l"].keyframe_insert(data_path="rotation_euler", frame=f)
        if "leg_r" in parts:
            br = part_base_rot["leg_r"]
            parts["leg_r"].rotation_euler = (br[0] + leg_r_rx, br[1], br[2])
            parts["leg_r"].keyframe_insert(data_path="rotation_euler", frame=f)

    smooth_fcurves(root)
    for p in parts.values():
        smooth_fcurves(p)


animate_character(main_char, animation_action, total_frames)

extra_actions = ["idle", "talking", "look_around", "idle"]
for i, ec_rig in enumerate(extra_char_rigs):
    animate_character(ec_rig, extra_actions[i % len(extra_actions)], total_frames)

# ============================================================
# 7. Simple Props Based on Environment
# ============================================================
if environment == "classroom":
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 1.8, 0.65))
    desk = bpy.context.active_object
    desk.scale = (1.6, 0.8, 0.08)
    desk.name = "Desk"
    desk_mat = bpy.data.materials.new("DeskMat")
    desk_mat.use_nodes = True
    desk_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.3, 0.15, 1)
    desk.data.materials.append(desk_mat)

elif environment in ("school_hallway", "night_city"):
    for i in range(3):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(4 - i * 2.5, 5.5, 1.2))
        prop = bpy.context.active_object
        prop.scale = (0.7, 0.4, 2.4)
        prop.name = f"Prop_{i}"
        prop_mat = bpy.data.materials.new(f"PropMat_{i}")
        prop_mat.use_nodes = True
        colors = [(0.3, 0.35, 0.5, 1), (0.5, 0.3, 0.3, 1), (0.3, 0.5, 0.35, 1)]
        prop_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = colors[i % 3]
        prop.data.materials.append(prop_mat)

# ============================================================
# 8. EEVEE Render Settings (Version-Safe)
# ============================================================
eevee = getattr(scene, "eevee", None)
if eevee:
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = 16
    if hasattr(eevee, "use_bloom"):
        eevee.use_bloom = True
        eevee.bloom_threshold = 0.8
        eevee.bloom_intensity = 0.25

# ============================================================
# 9. RENDER!
# ============================================================
print(f"🎬 Rendering {total_frames} frames ({duration}s) at {WIDTH}x{HEIGHT} {FPS_VAL}fps via {scene.render.engine}...")
print(f"   Character: {character_name}, Action: {animation_action}, Parts: {list(main_char['parts'].keys())}")
print(f"   Environment: {environment}, Camera: {camera_motion}")
print(f"   Output: {OUTPUT_PATH}")

bpy.ops.render.render(animation=True)
print(f"✅ Render complete: {OUTPUT_PATH}")
