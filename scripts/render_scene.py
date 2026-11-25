"""
Blender Headless 3D Scene Renderer for AI Animation Studio
Dijalankan oleh Blender: blender --background --python scripts/render_scene.py -- <args>

Render animasi 3D pendek (5-7 detik) per adegan menggunakan karakter GLB kotak-kotak
dan environment sederhana. Output: video MP4 per scene.
"""
import bpy
import sys
import os
import math
import json
import random

# ============================================================
# Parse arguments setelah "--"
# ============================================================
argv = sys.argv
if "--" in argv:
    argv = argv[argv.index("--") + 1:]
else:
    argv = []

# Default values
SCENE_JSON = argv[0] if len(argv) > 0 else ""
OUTPUT_PATH = argv[1] if len(argv) > 1 else "/tmp/scene_render.mp4"
CHAR_DIR = argv[2] if len(argv) > 2 else "assets/characters"
WIDTH = int(argv[3]) if len(argv) > 3 else 720
HEIGHT = int(argv[4]) if len(argv) > 4 else 1280
FPS_VAL = int(argv[5]) if len(argv) > 5 else 30

# Parse scene data
scene_data = json.loads(SCENE_JSON) if SCENE_JSON else {}
duration = float(scene_data.get("duration_seconds", 5.5))
camera_motion = scene_data.get("camera_motion", "zoom_in")
animation_action = scene_data.get("animation_action", "idle")
character_name = scene_data.get("character_model", "Kotak_Bimo")
environment = scene_data.get("environment", "outdoor_courtyard")
num_characters = scene_data.get("num_characters", 1)
extra_characters = scene_data.get("extra_characters", [])

total_frames = int(duration * FPS_VAL)

# ============================================================
# 1. Reset Scene
# ============================================================
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = total_frames
scene.render.fps = FPS_VAL
scene.render.resolution_x = WIDTH
scene.render.resolution_y = HEIGHT
scene.render.resolution_percentage = 100

# Use EEVEE for speed (works headless with xvfb)
scene.render.engine = 'BLENDER_EEVEE_NEXT'

# Output settings - render to MP4
scene.render.image_settings.file_format = 'FFMPEG'
scene.render.ffmpeg.format = 'MPEG4'
scene.render.ffmpeg.codec = 'H264'
scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
scene.render.ffmpeg.audio_codec = 'AAC'
scene.render.filepath = OUTPUT_PATH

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
        "sky_top": (0.1, 0.3, 0.7),
        "sky_bottom": (0.5, 0.75, 0.95),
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
        "sky_top": (0.6, 0.15, 0.1),
        "sky_bottom": (0.9, 0.5, 0.2),
        "wall_color": None,
        "has_walls": False,
    },
    "night_city": {
        "ground_color": (0.12, 0.12, 0.15, 1),
        "sky_top": (0.02, 0.02, 0.08),
        "sky_bottom": (0.1, 0.08, 0.2),
        "wall_color": (0.2, 0.18, 0.22, 1),
        "has_walls": True,
    },
}

env_cfg = ENVIRONMENTS.get(environment, ENVIRONMENTS["outdoor_courtyard"])

# World background gradient
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
nodes = world.node_tree.nodes
links = world.node_tree.links
nodes.clear()

bg_node = nodes.new("ShaderNodeBackground")
out_node = nodes.new("ShaderNodeOutputWorld")

# Use gradient for sky
grad_node = nodes.new("ShaderNodeTexGradient")
mapping_node = nodes.new("ShaderNodeMapping")
coord_node = nodes.new("ShaderNodeTexCoord")
ramp_node = nodes.new("ShaderNodeValToRGB")

links.new(coord_node.outputs["Generated"], mapping_node.inputs["Vector"])
links.new(mapping_node.outputs["Vector"], grad_node.inputs["Vector"])
links.new(grad_node.outputs["Fac"], ramp_node.inputs["Fac"])
links.new(ramp_node.outputs["Color"], bg_node.inputs["Color"])
links.new(bg_node.outputs["Background"], out_node.inputs["Surface"])

bg_node.inputs["Strength"].default_value = 1.5
# Color ramp: bottom color to top color
ramp_node.color_ramp.elements[0].color = (*env_cfg["sky_bottom"], 1)
ramp_node.color_ramp.elements[1].color = (*env_cfg["sky_top"], 1)

# Ground plane
bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
ground = bpy.context.active_object
ground.name = "Ground"
ground_mat = bpy.data.materials.new("GroundMat")
ground_mat.use_nodes = True
ground_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = env_cfg["ground_color"]
ground_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
ground.data.materials.append(ground_mat)

# Optional walls
if env_cfg["has_walls"]:
    wall_mat = bpy.data.materials.new("WallMat")
    wall_mat.use_nodes = True
    wall_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = env_cfg["wall_color"]
    wall_mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8

    # Back wall
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 6, 3))
    back_wall = bpy.context.active_object
    back_wall.scale = (15, 0.3, 6)
    back_wall.name = "BackWall"
    back_wall.data.materials.append(wall_mat)

    # Side walls
    for x_pos, name in [(-7, "LeftWall"), (7, "RightWall")]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x_pos, 3, 3))
        wall = bpy.context.active_object
        wall.scale = (0.3, 6, 6)
        wall.name = name
        wall.data.materials.append(wall_mat)

# ============================================================
# 3. Import GLB Character(s)
# ============================================================
def import_character(char_name, position=(0, 0, 0)):
    """Import a GLB character and return the root object."""
    glb_file = os.path.join(CHAR_DIR, f"{char_name}.glb")
    if not os.path.exists(glb_file):
        # Fallback: try without exact match
        for f in os.listdir(CHAR_DIR):
            if f.endswith(".glb"):
                glb_file = os.path.join(CHAR_DIR, f)
                break

    if not os.path.exists(glb_file):
        print(f"WARNING: Character file not found: {glb_file}")
        # Create a placeholder cube character
        bpy.ops.mesh.primitive_cube_add(size=1.2, location=position)
        placeholder = bpy.context.active_object
        placeholder.location.z = 0.6
        placeholder.name = f"Char_{char_name}"
        mat = bpy.data.materials.new(f"CharMat_{char_name}")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.2, 0.5, 0.9, 1)
        placeholder.data.materials.append(mat)
        return placeholder

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_file)
    after = set(bpy.data.objects)
    new_objects = after - before

    # Find the root object (usually the armature or the top-level mesh)
    root = None
    for obj in new_objects:
        if obj.parent is None or obj.parent not in new_objects:
            root = obj
            break
    if root is None and new_objects:
        root = list(new_objects)[0]

    if root:
        root.location = position
        # Scale character to reasonable size (auto-detect)
        bpy.context.view_layer.update()
        # Calculate bounding box
        max_dim = max(root.dimensions) if max(root.dimensions) > 0 else 1.0
        target_height = 1.8  # ~1.8 meters
        scale_factor = target_height / max_dim
        root.scale = (scale_factor, scale_factor, scale_factor)
        bpy.context.view_layer.update()
        root.name = f"Char_{char_name}"

    return root


# Import main character
main_char = import_character(character_name, position=(0, 0, 0))

# Import extra characters if needed
extra_char_objects = []
for i, ec in enumerate(extra_characters):
    x_offset = (i + 1) * 2.0 * (1 if i % 2 == 0 else -1)
    ec_obj = import_character(ec, position=(x_offset, 0.5, 0))
    extra_char_objects.append(ec_obj)

# ============================================================
# 4. Lighting Setup
# ============================================================
# Key light (sun)
bpy.ops.object.light_add(type='SUN', location=(4, -3, 8))
sun = bpy.context.active_object
sun.data.energy = 3.0
sun.data.color = (1.0, 0.95, 0.85)
sun.rotation_euler = (math.radians(50), math.radians(15), math.radians(-30))

# Fill light (area)
bpy.ops.object.light_add(type='AREA', location=(-3, -4, 4))
fill = bpy.context.active_object
fill.data.energy = 100
fill.data.size = 5
fill.data.color = (0.7, 0.8, 1.0)
fill.rotation_euler = (math.radians(60), 0, math.radians(45))

# Rim light
bpy.ops.object.light_add(type='SPOT', location=(0, 5, 5))
rim = bpy.context.active_object
rim.data.energy = 200
rim.data.color = (1.0, 0.9, 0.7)
rim.data.spot_size = math.radians(60)
rim.rotation_euler = (math.radians(-45), 0, math.radians(180))

# ============================================================
# 5. Camera Setup & Animation
# ============================================================
bpy.ops.object.camera_add(location=(0, -5, 2))
cam = bpy.context.active_object
cam.name = "MainCamera"
scene.camera = cam

# Point camera at character center
cam_target_z = 1.2  # Roughly chest height for 9:16 portrait
cam.rotation_euler = (math.radians(80), 0, 0)

# Camera lens for portrait/close feel
cam.data.lens = 50
cam.data.sensor_width = 36

# Animate camera based on camera_motion type
def animate_camera(cam_obj, motion_type, frames):
    """Apply camera animation keyframes."""
    if motion_type == "zoom_in":
        # Start wide, end close
        cam_obj.location = (0, -6.5, 2.2)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -4.0, 1.8)
        cam_obj.keyframe_insert(data_path="location", frame=frames)

    elif motion_type == "zoom_out":
        # Start close, end wide
        cam_obj.location = (0, -4.0, 1.8)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -6.5, 2.2)
        cam_obj.keyframe_insert(data_path="location", frame=frames)

    elif motion_type == "pan_right":
        # Slide camera right
        cam_obj.location = (-2.0, -5.0, 2.0)
        cam_obj.rotation_euler = (math.radians(80), 0, math.radians(-10))
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=1)
        cam_obj.location = (2.0, -5.0, 2.0)
        cam_obj.rotation_euler = (math.radians(80), 0, math.radians(10))
        cam_obj.keyframe_insert(data_path="location", frame=frames)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=frames)

    elif motion_type == "pan_left":
        # Slide camera left
        cam_obj.location = (2.0, -5.0, 2.0)
        cam_obj.rotation_euler = (math.radians(80), 0, math.radians(10))
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=1)
        cam_obj.location = (-2.0, -5.0, 2.0)
        cam_obj.rotation_euler = (math.radians(80), 0, math.radians(-10))
        cam_obj.keyframe_insert(data_path="location", frame=frames)
        cam_obj.keyframe_insert(data_path="rotation_euler", frame=frames)

    elif motion_type == "orbit":
        # Orbit around character
        for f in range(1, frames + 1, max(1, frames // 20)):
            angle = (f / frames) * math.radians(45) - math.radians(22.5)
            radius = 5.5
            cam_obj.location = (
                math.sin(angle) * radius,
                -math.cos(angle) * radius,
                2.0
            )
            cam_obj.rotation_euler = (math.radians(80), 0, angle)
            cam_obj.keyframe_insert(data_path="location", frame=f)
            cam_obj.keyframe_insert(data_path="rotation_euler", frame=f)

    else:
        # Default: gentle zoom in
        cam_obj.location = (0, -5.5, 2.0)
        cam_obj.keyframe_insert(data_path="location", frame=1)
        cam_obj.location = (0, -4.5, 1.9)
        cam_obj.keyframe_insert(data_path="location", frame=frames)


animate_camera(cam, camera_motion, total_frames)

# ============================================================
# 6. Character Animation (Procedural Keyframes)
# ============================================================
ANIMATION_ACTIONS = {
    "idle": {
        "description": "Subtle breathing/bobbing motion",
        "loc_z_amplitude": 0.08,
        "rot_y_amplitude": 0.03,
        "rot_z_amplitude": 0.02,
        "speed": 1.5,
    },
    "talking": {
        "description": "Slight head movements and gestures",
        "loc_z_amplitude": 0.06,
        "rot_y_amplitude": 0.08,
        "rot_z_amplitude": 0.06,
        "speed": 2.5,
    },
    "walk": {
        "description": "Walking forward with bobbing",
        "loc_z_amplitude": 0.12,
        "rot_y_amplitude": 0.05,
        "rot_z_amplitude": 0.08,
        "speed": 3.0,
        "move_y": 2.0,
    },
    "shocked": {
        "description": "Jump back shocked reaction",
        "loc_z_amplitude": 0.25,
        "rot_y_amplitude": 0.15,
        "rot_z_amplitude": 0.0,
        "speed": 4.0,
    },
    "angry": {
        "description": "Aggressive forward lean and gestures",
        "loc_z_amplitude": 0.1,
        "rot_y_amplitude": 0.12,
        "rot_z_amplitude": 0.1,
        "speed": 3.5,
    },
    "heroic_pose": {
        "description": "Rising up dramatically",
        "loc_z_amplitude": 0.3,
        "rot_y_amplitude": 0.05,
        "rot_z_amplitude": 0.0,
        "speed": 1.0,
    },
    "run": {
        "description": "Running with exaggerated bounce",
        "loc_z_amplitude": 0.2,
        "rot_y_amplitude": 0.08,
        "rot_z_amplitude": 0.12,
        "speed": 5.0,
        "move_y": 4.0,
    },
    "look_around": {
        "description": "Looking left and right nervously",
        "loc_z_amplitude": 0.04,
        "rot_y_amplitude": 0.02,
        "rot_z_amplitude": 0.2,
        "speed": 2.0,
    },
    "sitting": {
        "description": "Seated with gentle sway",
        "loc_z_amplitude": 0.03,
        "rot_y_amplitude": 0.02,
        "rot_z_amplitude": 0.03,
        "speed": 1.0,
    },
    "celebrate": {
        "description": "Jumping celebration",
        "loc_z_amplitude": 0.4,
        "rot_y_amplitude": 0.1,
        "rot_z_amplitude": 0.15,
        "speed": 3.0,
    },
}


def animate_character(char_obj, action_name, frames, start_frame=1):
    """Apply procedural animation keyframes to a character."""
    if char_obj is None:
        return

    action_cfg = ANIMATION_ACTIONS.get(action_name, ANIMATION_ACTIONS["idle"])
    base_loc = list(char_obj.location)
    base_rot = list(char_obj.rotation_euler)

    move_y = action_cfg.get("move_y", 0)
    speed = action_cfg["speed"]

    keyframe_step = max(1, FPS_VAL // 10)  # Keyframe every ~3 frames

    for f in range(start_frame, start_frame + frames, keyframe_step):
        t = (f - start_frame) / max(1, frames - 1)
        phase = (f - start_frame) * speed * (2 * math.pi / FPS_VAL)

        # Vertical bobbing
        z_offset = math.sin(phase) * action_cfg["loc_z_amplitude"]

        # Slight rotation wobble
        ry_offset = math.sin(phase * 0.7) * action_cfg["rot_y_amplitude"]
        rz_offset = math.sin(phase * 0.5 + 1.0) * action_cfg["rot_z_amplitude"]

        # Forward movement for walk/run
        y_offset = t * move_y

        char_obj.location = (
            base_loc[0],
            base_loc[1] + y_offset,
            base_loc[2] + max(0, z_offset) if action_name in ("run", "walk", "celebrate", "shocked") else base_loc[2] + z_offset * 0.5
        )
        char_obj.rotation_euler = (
            base_rot[0] + ry_offset,
            base_rot[1] + ry_offset * 0.5,
            base_rot[2] + rz_offset
        )
        char_obj.keyframe_insert(data_path="location", frame=f)
        char_obj.keyframe_insert(data_path="rotation_euler", frame=f)

    # Set interpolation to smooth
    if char_obj.animation_data and char_obj.animation_data.action:
        for fc in char_obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = 'AUTO_CLAMPED'
                kp.handle_right_type = 'AUTO_CLAMPED'


# Animate main character
animate_character(main_char, animation_action, total_frames)

# Animate extra characters with idle/random actions
extra_actions = ["idle", "talking", "look_around", "idle"]
for i, ec_obj in enumerate(extra_char_objects):
    ea = extra_actions[i % len(extra_actions)]
    animate_character(ec_obj, ea, total_frames)

# ============================================================
# 7. Optional: Simple Props Based on Environment
# ============================================================
if environment == "classroom":
    # Add a desk
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 2, 0.5))
    desk = bpy.context.active_object
    desk.scale = (1.5, 0.8, 0.05)
    desk.name = "Desk"
    desk_mat = bpy.data.materials.new("DeskMat")
    desk_mat.use_nodes = True
    desk_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.45, 0.3, 0.15, 1)
    desk.data.materials.append(desk_mat)

elif environment in ("school_hallway", "night_city"):
    # Add some box props as lockers / obstacles
    for i in range(3):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(5 - i * 2.5, 5, 1.2))
        prop = bpy.context.active_object
        prop.scale = (0.6, 0.3, 1.2)
        prop.name = f"Prop_{i}"
        prop_mat = bpy.data.materials.new(f"PropMat_{i}")
        prop_mat.use_nodes = True
        colors = [(0.3, 0.35, 0.5, 1), (0.5, 0.3, 0.3, 1), (0.3, 0.5, 0.35, 1)]
        prop_mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = colors[i % 3]
        prop.data.materials.append(prop_mat)

# ============================================================
# 8. EEVEE Render Settings (Optimized for Speed)
# ============================================================
eevee = scene.eevee
eevee.taa_render_samples = 32  # Reasonable quality, fast
eevee.use_bloom = True
eevee.bloom_threshold = 0.8
eevee.bloom_intensity = 0.3

# ============================================================
# 9. RENDER!
# ============================================================
print(f"🎬 Rendering {total_frames} frames ({duration}s) at {WIDTH}x{HEIGHT} {FPS_VAL}fps...")
print(f"   Character: {character_name}, Action: {animation_action}")
print(f"   Environment: {environment}, Camera: {camera_motion}")
print(f"   Output: {OUTPUT_PATH}")

bpy.ops.render.render(animation=True)

print(f"✅ Render complete: {OUTPUT_PATH}")
