"""
Modular 3D Scene Builders untuk Blender AI Animation Studio (Level Up Edition).
Menyediakan:
- 8 set 3D lengkap (termasuk jendela badai di kelas & cermin interaktif di kamar)
- Sistem VFX animasi (aura cincin ganda + partikel berputar, sedot aura, gelombang kejut,
  nyamuk & debu komikal, scan laser, koin jatuh)
- Makhluk 3D teranimasi penuh (Monster Bayangan recoil/shatter/roar, T-Rex bite/flee, Anjing, Gajah)
- Aksi karakter akurat secara vektor (tangan terbuka keluar tidak pernah tembus badan,
  knocked_down terkapar, awe_gasp melongo, laugh_point hadap korban)
- Framing kamera anti-kepotong untuk 1, 2, dan 3 karakter sekaligus
"""
import math
import bpy
from mathutils import Vector, Matrix


def make_mat(name, color, roughness=0.75, emission_strength=0.0):
    """Membuat material Principled BSDF (plus diffuse_color untuk Workbench)."""
    mat = bpy.data.materials.new(name)
    rgba = color if len(color) == 4 else (*color, 1.0)
    mat.diffuse_color = rgba
    mat.use_nodes = True
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if emission_strength > 0:
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = rgba
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = rgba
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_box(name, loc, scale, mat, rot=(0.0, 0.0, 0.0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


# ============================================================
# 1. ENVIRONMENTS (8 Set Lengkap + Storm Window Mode)
# ============================================================
ENV_SKY_COLORS = {
    "bedroom": ((0.72, 0.84, 0.96), (0.35, 0.58, 0.88)),
    "kitchen": ((0.85, 0.90, 0.96), (0.45, 0.68, 0.92)),
    "classroom": ((0.76, 0.88, 0.98), (0.36, 0.62, 0.90)),
    "classroom_storm": ((0.06, 0.03, 0.12), (0.01, 0.01, 0.03)),
    "school_hallway": ((0.80, 0.82, 0.85), (0.55, 0.58, 0.62)),
    "school_courtyard": ((0.55, 0.82, 0.98), (0.14, 0.42, 0.84)),
    "city_street": ((0.60, 0.84, 0.96), (0.18, 0.48, 0.86)),
    "dark_lab": ((0.03, 0.05, 0.12), (0.01, 0.01, 0.04)),
    "storm_sky": ((0.16, 0.08, 0.24), (0.03, 0.01, 0.06)),
}


def setup_world_sky(scene, env_name):
    sky_bottom, sky_top = ENV_SKY_COLORS.get(env_name, ENV_SKY_COLORS["school_courtyard"])
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.color = sky_bottom
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    bg = nodes.new("ShaderNodeBackground")
    out = nodes.new("ShaderNodeOutputWorld")
    grad = nodes.new("ShaderNodeTexGradient")
    mapping = nodes.new("ShaderNodeMapping")
    coord = nodes.new("ShaderNodeTexCoord")
    ramp = nodes.new("ShaderNodeValToRGB")

    mapping.inputs["Rotation"].default_value = (0.0, math.radians(90.0), 0.0)
    links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], grad.inputs["Vector"])
    links.new(grad.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bg.inputs["Color"])
    links.new(bg.outputs["Background"], out.inputs["Surface"])

    bg.inputs["Strength"].default_value = 0.70 if env_name in ("dark_lab", "storm_sky", "classroom_storm") else 1.15
    ramp.color_ramp.elements[0].color = (*sky_bottom, 1.0)
    ramp.color_ramp.elements[1].color = (*sky_top, 1.0)
    return world


def _build_blocky_tree(name, x, y):
    trunk_mat = make_mat(f"{name}_Trunk", (0.36, 0.20, 0.08))
    leaf_mat = make_mat(f"{name}_Leaf", (0.16, 0.52, 0.18))
    add_box(f"{name}_T", (x, y, 1.3), (0.45, 0.45, 2.6), trunk_mat)
    add_box(f"{name}_L1", (x, y, 3.0), (2.0, 2.0, 1.4), leaf_mat)
    add_box(f"{name}_L2", (x, y, 4.0), (1.3, 1.3, 0.9), leaf_mat)


def _build_clouds():
    cloud_mat = make_mat("CloudMat", (0.95, 0.97, 1.0), roughness=0.95, emission_strength=0.15)
    for idx, (cx, cy, cz, sx) in enumerate([(-4.5, 16, 7.5, 3.2), (3.5, 19, 8.5, 4.0), (-0.5, 22, 9.0, 2.8)]):
        add_box(f"Cloud_{idx}", (cx, cy, cz), (sx, 1.2, 0.8), cloud_mat)


def _build_school_building():
    wall_mat = make_mat("SchoolWall", (0.92, 0.88, 0.76))
    roof_mat = make_mat("SchoolRoof", (0.68, 0.22, 0.18))
    win_mat = make_mat("SchoolWin", (0.45, 0.78, 0.95), roughness=0.2, emission_strength=0.2)
    door_mat = make_mat("SchoolDoor", (0.38, 0.22, 0.10))
    sign_mat = make_mat("SchoolSign", (0.18, 0.32, 0.58))

    add_box("SchoolBody", (0, 11.5, 3.0), (13.0, 3.0, 6.0), wall_mat)
    add_box("SchoolRoof", (0, 11.5, 6.4), (13.8, 3.6, 0.9), roof_mat)
    add_box("SchoolEntranceDoor", (0, 9.95, 1.3), (2.2, 0.2, 2.6), door_mat)
    add_box("SchoolBoard", (0, 9.85, 3.4), (4.2, 0.2, 0.75), sign_mat)

    for wx in [-4.5, -2.5, 2.5, 4.5]:
        add_box(f"Win1_{wx}", (wx, 9.95, 2.0), (1.1, 0.15, 1.2), win_mat)
        add_box(f"Win2_{wx}", (wx, 9.95, 4.5), (1.1, 0.15, 1.2), win_mat)

    pillar_mat = make_mat("GatePillar", (0.78, 0.76, 0.72))
    fence_mat = make_mat("GateFence", (0.20, 0.22, 0.25))
    add_box("GatePillarL", (-4.2, 5.5, 1.5), (0.6, 0.6, 3.0), pillar_mat)
    add_box("GatePillarR", (4.2, 5.5, 1.5), (0.6, 0.6, 3.0), pillar_mat)
    add_box("FenceL", (-7.5, 5.5, 1.0), (6.0, 0.25, 1.8), fence_mat)
    add_box("FenceR", (7.5, 5.5, 1.0), (6.0, 0.25, 1.8), fence_mat)


def build_environment(env_name):
    """Membangun set lingkungan 3D lengkap sesuai cerita."""
    if env_name == "bedroom":
        floor_m = make_mat("WoodFloor", (0.58, 0.38, 0.22))
        wall_m = make_mat("BedWall", (0.82, 0.88, 0.95))
        bed_frame = make_mat("BedFrame", (0.42, 0.24, 0.12))
        mattress = make_mat("Mattress", (0.95, 0.95, 0.97))
        blanket = make_mat("Blanket", (0.20, 0.45, 0.80))
        curtain = make_mat("Curtain", (0.82, 0.30, 0.28))
        sky_view = make_mat("WinSky", (0.50, 0.80, 0.98), emission_strength=0.4)

        add_box("Floor", (0, 0, -0.05), (16, 16, 0.1), floor_m)
        add_box("BackWall", (0, 5.5, 3.0), (16, 0.3, 6.0), wall_m)
        add_box("LeftWall", (-5.5, 0, 3.0), (0.3, 14, 6.0), wall_m)
        add_box("RightWall", (5.5, 0, 3.0), (0.3, 14, 6.0), wall_m)

        add_box("BedBase", (-2.9, 3.6, 0.25), (2.0, 2.8, 0.5), bed_frame)
        add_box("BedMattress", (-2.9, 3.6, 0.60), (1.85, 2.6, 0.25), mattress)
        add_box("BedBlanket", (-2.9, 3.1, 0.72), (1.9, 1.6, 0.14), blanket)
        add_box("Pillow", (-2.9, 4.4, 0.80), (1.1, 0.55, 0.2), mattress)

        # Jendela cerah lebar di dinding belakang
        add_box("WindowFrame", (1.8, 5.3, 2.3), (2.8, 0.18, 2.0), bed_frame)
        add_box("WindowGlass", (1.8, 5.25, 2.3), (2.5, 0.12, 1.7), sky_view)
        add_box("CurtainL", (0.6, 5.15, 2.3), (0.45, 0.18, 2.2), curtain)
        add_box("CurtainR", (3.0, 5.15, 2.3), (0.45, 0.18, 2.2), curtain)

    elif env_name == "kitchen":
        floor_m = make_mat("TileFloor", (0.82, 0.80, 0.74))
        wall_m = make_mat("KitchenWall", (0.95, 0.90, 0.78))
        wood = make_mat("KitchenWood", (0.48, 0.28, 0.14))
        fridge = make_mat("Fridge", (0.86, 0.90, 0.92))
        counter = make_mat("Counter", (0.35, 0.52, 0.55))

        add_box("Floor", (0, 0, -0.05), (16, 16, 0.1), floor_m)
        add_box("BackWall", (0, 5.5, 3.0), (16, 0.3, 6.0), wall_m)
        add_box("LeftWall", (-5.5, 0, 3.0), (0.3, 14, 6.0), wall_m)
        add_box("RightWall", (5.5, 0, 3.0), (0.3, 14, 6.0), wall_m)

        add_box("KitchenCounter", (0, 4.5, 0.6), (4.8, 1.0, 1.2), counter)
        add_box("Fridge", (-3.3, 4.4, 1.4), (1.3, 1.1, 2.8), fridge)
        add_box("DiningTable", (1.5, 1.3, 0.75), (1.8, 1.1, 0.12), wood)
        add_box("TableLeg1", (0.8, 1.3, 0.35), (0.12, 0.9, 0.7), wood)
        add_box("TableLeg2", (2.2, 1.3, 0.35), (0.12, 0.9, 0.7), wood)

    elif env_name in ("classroom", "classroom_storm"):
        is_storm = env_name == "classroom_storm"
        floor_m = make_mat("ClassFloor", (0.48, 0.42, 0.34) if is_storm else (0.72, 0.64, 0.50))
        wall_m = make_mat("ClassWall", (0.52, 0.50, 0.56) if is_storm else (0.92, 0.90, 0.82))
        board_m = make_mat("Blackboard", (0.10, 0.34, 0.18))
        wood_m = make_mat("DeskWood", (0.52, 0.32, 0.16))

        add_box("Floor", (0, 0, -0.05), (18, 18, 0.1), floor_m)
        add_box("LeftWall", (-5.8, 0, 3.2), (0.3, 16, 6.4), wall_m)
        add_box("RightWall", (5.8, 0, 3.2), (0.3, 16, 6.4), wall_m)

        if is_storm:
            # Dinding belakang punya JENDELA TERBUKA RAKSASA menghadap langit badai hitam & petir ungu!
            add_box("BackWallL", (-4.4, 5.5, 3.2), (4.2, 0.3, 6.4), wall_m)
            add_box("BackWallR", (4.4, 5.5, 3.2), (4.2, 0.3, 6.4), wall_m)
            add_box("BackWallBot", (0.0, 5.5, 0.65), (4.8, 0.3, 1.3), wall_m)
            add_box("BackWallTop", (0.0, 5.5, 5.2), (4.8, 0.3, 2.4), wall_m)
            add_box("WinSill", (0.0, 5.38, 1.3), (4.9, 0.45, 0.15), wood_m)
            add_box("WinDivider", (0.0, 5.45, 2.65), (0.14, 0.18, 2.7), wood_m)
            # Langit hitam pekat & petir ungu terlihat jelas di luar jendela!
            storm_sky_panel = make_mat("StormBack", (0.03, 0.01, 0.06), emission_strength=0.4)
            add_box("OutsideStormBackdrop", (0.0, 12.0, 3.2), (16.0, 0.3, 10.0), storm_sky_panel)
            cloud_dark = make_mat("WinStormCloud", (0.14, 0.06, 0.25), emission_strength=0.6)
            bolt_m = make_mat("WinLightning", (0.78, 0.35, 1.0), emission_strength=3.5)
            add_box("StormCloud1", (-1.5, 10.5, 3.6), (3.5, 0.6, 0.9), cloud_dark)
            add_box("StormCloud2", (1.8, 10.8, 3.3), (3.2, 0.6, 0.8), cloud_dark)
            add_box("StormBolt1", (0.8, 10.0, 2.5), (0.20, 0.20, 2.4), bolt_m, rot=(0, 0.28, 0))
            add_box("StormBolt2", (-1.2, 10.2, 2.4), (0.16, 0.16, 2.0), bolt_m, rot=(0, -0.22, 0))
        else:
            add_box("BackWall", (0, 6.2, 3.2), (18, 0.3, 6.4), wall_m)
            add_box("BlackboardFrame", (0, 6.0, 2.55), (5.6, 0.15, 2.2), wood_m)
            add_box("Blackboard", (0, 5.92, 2.55), (5.2, 0.12, 1.9), board_m)
            # Meja murid diletakkan rendah & tidak tepat di depan kamera tengah
            for dx, dy in [(-2.3, 0.0), (2.3, 0.0), (-2.0, 2.7), (2.0, 2.7)]:
                add_box(f"DeskTop_{dx}_{dy}", (dx, dy - 0.55, 0.68), (1.15, 0.65, 0.08), wood_m)
                add_box(f"DeskBase_{dx}_{dy}", (dx, dy - 0.55, 0.34), (0.95, 0.1, 0.64), wood_m)

    elif env_name == "school_hallway":
        floor_m = make_mat("HallFloor", (0.76, 0.74, 0.70))
        wall_m = make_mat("HallWall", (0.88, 0.86, 0.80))
        locker_blue = make_mat("LockerB", (0.22, 0.42, 0.74))
        locker_red = make_mat("LockerR", (0.72, 0.24, 0.24))

        add_box("Floor", (0, 0, -0.05), (16, 24, 0.1), floor_m)
        add_box("BackWall", (0, 8.5, 3.0), (14, 0.3, 6.0), wall_m)
        add_box("LeftWall", (-4.8, 0, 3.0), (0.3, 22, 6.0), wall_m)
        add_box("RightWall", (4.8, 0, 3.0), (0.3, 22, 6.0), wall_m)

        for i in range(4):
            ly = -1.5 + i * 2.2
            add_box(f"LockerL_{i}", (-4.2, ly, 1.3), (0.7, 1.8, 2.6), locker_blue if i % 2 == 0 else locker_red)
            add_box(f"LockerR_{i}", (4.2, ly, 1.3), (0.7, 1.8, 2.6), locker_red if i % 2 == 0 else locker_blue)

    elif env_name == "city_street":
        road_m = make_mat("Asphalt", (0.18, 0.19, 0.21))
        stripe_m = make_mat("RoadStripe", (0.95, 0.95, 0.90))
        sidewalk_m = make_mat("Sidewalk", (0.68, 0.67, 0.64))
        grass_m = make_mat("Grass", (0.28, 0.56, 0.22))

        add_box("GrassGround", (0, 0, -0.10), (45, 45, 0.1), grass_m)
        add_box("Road", (0, 2.5, -0.04), (45, 6.0, 0.1), road_m)
        add_box("SidewalkNear", (0, -1.6, 0.0), (45, 2.6, 0.12), sidewalk_m)
        for sx in range(-12, 16, 4):
            add_box(f"Stripe_{sx}", (sx, 2.5, 0.02), (1.8, 0.25, 0.02), stripe_m)

        b_colors = [(0.75, 0.42, 0.36), (0.36, 0.52, 0.72), (0.78, 0.70, 0.40), (0.45, 0.62, 0.48)]
        for i, bx in enumerate([-7.5, -2.5, 2.5, 7.5]):
            h = 6.0 + (i % 2) * 2.5
            bmat = make_mat(f"CityBld_{i}", b_colors[i % len(b_colors)])
            add_box(f"CityBld_{i}", (bx, 11.0, h / 2), (4.0, 3.5, h), bmat)
        _build_blocky_tree("CityTreeL", -5.2, 6.5)
        _build_blocky_tree("CityTreeR", 5.2, 6.5)
        _build_clouds()

    elif env_name == "dark_lab":
        floor_m = make_mat("LabFloor", (0.10, 0.12, 0.16))
        wall_m = make_mat("LabWall", (0.14, 0.16, 0.22))
        glow_cyan = make_mat("LabGlow", (0.05, 0.65, 0.95), emission_strength=1.8)

        add_box("Floor", (0, 0, -0.05), (18, 18, 0.1), floor_m)
        add_box("BackWall", (0, 7.0, 3.5), (18, 0.3, 7.0), wall_m)
        add_box("LeftWall", (-6.0, 0, 3.5), (0.3, 18, 7.0), wall_m)
        add_box("RightWall", (6.0, 0, 3.5), (0.3, 18, 7.0), wall_m)
        add_box("LabConsole", (0, 4.5, 0.8), (2.4, 0.9, 1.6), wall_m)
        add_box("LabScreen", (0, 4.0, 1.6), (1.8, 0.15, 1.0), glow_cyan)
        for px in [-3.5, 3.5]:
            add_box(f"LabPillar_{px}", (px, 4.0, 2.5), (0.7, 0.7, 5.0), wall_m)
            add_box(f"LabStrip_{px}", (px, 3.6, 2.5), (0.2, 0.1, 4.0), glow_cyan)

    elif env_name == "storm_sky":
        ground_m = make_mat("StormGround", (0.22, 0.25, 0.20))
        road_m = make_mat("StormRoad", (0.18, 0.18, 0.22))
        cloud_dark = make_mat("StormCloud", (0.16, 0.08, 0.28), emission_strength=0.35)
        lightning_m = make_mat("LightningMat", (0.75, 0.30, 1.0), emission_strength=3.0)

        add_box("Floor", (0, 0, -0.05), (45, 45, 0.1), ground_m)
        add_box("YardPath", (0, 3.0, -0.02), (10, 25, 0.08), road_m)
        _build_school_building()
        for idx, (cx, cy, cz) in enumerate([(-4, 14, 8), (3, 16, 8.5), (0, 18, 9.5)]):
            add_box(f"DarkCloud_{idx}", (cx, cy, cz), (4.5, 1.5, 1.1), cloud_dark)
        add_box("LightningBolt", (-3.5, 13.0, 6.2), (0.25, 0.25, 4.5), lightning_m, rot=(0, 0.25, 0))

    else:
        grass_m = make_mat("YardGrass", (0.30, 0.58, 0.22))
        path_m = make_mat("YardPath", (0.70, 0.68, 0.62))
        add_box("Floor", (0, 0, -0.05), (45, 45, 0.1), grass_m)
        add_box("CourtyardPath", (0, 2.0, -0.01), (8.0, 24.0, 0.06), path_m)
        _build_school_building()
        _build_blocky_tree("TreeL", -5.8, 3.0)
        _build_blocky_tree("TreeR", 5.8, 3.0)
        _build_clouds()


# ============================================================
# 2. ANIMATED CREATURES & PROPS
# ============================================================
def _animate_transform_keys(obj, frames, fps_val, loc_fn=None, rot_fn=None, scale_fn=None):
    step = max(1, fps_val // 6)
    base_loc = list(obj.location)
    base_rot = list(obj.rotation_euler)
    base_scale = list(obj.scale)
    for f in range(1, frames + 1, step):
        t = (f - 1) / max(1, frames - 1)
        sec = (f - 1) / fps_val
        if loc_fn:
            dx, dy, dz = loc_fn(t, sec)
            obj.location = (base_loc[0] + dx, base_loc[1] + dy, base_loc[2] + dz)
            obj.keyframe_insert(data_path="location", frame=f)
        if rot_fn:
            rx, ry, rz = rot_fn(t, sec)
            obj.rotation_euler = (base_rot[0] + rx, base_rot[1] + ry, base_rot[2] + rz)
            obj.keyframe_insert(data_path="rotation_euler", frame=f)
        if scale_fn:
            sx, sy, sz = scale_fn(t, sec)
            obj.scale = (base_scale[0] * sx, base_scale[1] * sy, base_scale[2] * sz)
            obj.keyframe_insert(data_path="scale", frame=f)


def build_trex(loc=(2.5, 4.2, 0.0), yaw_deg=-25.0, action="look_confused", frames=90, fps_val=16):
    """T-Rex kotak hijau raksasa dengan animasi kepala/rahang/lari."""
    skin = make_mat("TRexSkin", (0.18, 0.62, 0.22))
    belly = make_mat("TRexBelly", (0.58, 0.80, 0.36))
    eye_m = make_mat("TRexEye", (0.98, 0.78, 0.08), emission_strength=1.4)
    tooth_m = make_mat("TRexTooth", (0.96, 0.96, 0.96))

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.active_object
    root.name = "Creature_TRex"
    root.rotation_euler.z = math.radians(yaw_deg)

    add_box("TRexLegL", (-0.65, 0, 0.8), (0.65, 0.8, 1.6), skin, parent=root)
    add_box("TRexLegR", (0.65, 0, 0.8), (0.65, 0.8, 1.6), skin, parent=root)
    add_box("TRexBody", (0, 0.3, 2.2), (1.7, 2.2, 1.8), skin, rot=(0.25, 0, 0), parent=root)
    add_box("TRexBelly", (0, -0.7, 2.0), (1.2, 0.25, 1.4), belly, rot=(0.25, 0, 0), parent=root)
    add_box("TRexTail", (0, 2.1, 1.8), (0.85, 2.4, 0.85), skin, rot=(-0.2, 0, 0), parent=root)
    add_box("TRexArmL", (-0.9, -0.8, 2.2), (0.25, 0.65, 0.25), skin, parent=root)
    add_box("TRexArmR", (0.9, -0.8, 2.2), (0.25, 0.65, 0.25), skin, parent=root)
    head = add_box("TRexHeadUpper", (0, -1.2, 3.65), (1.45, 2.0, 0.85), skin, parent=root)
    jaw = add_box("TRexJawLower", (0, -1.15, 2.95), (1.25, 1.75, 0.42), skin, rot=(0.22, 0, 0), parent=root)
    add_box("TRexEyeL", (-0.74, -1.0, 3.85), (0.10, 0.30, 0.30), eye_m, parent=root)
    add_box("TRexEyeR", (0.74, -1.0, 3.85), (0.10, 0.30, 0.30), eye_m, parent=root)
    for tx in [-0.45, 0.0, 0.45]:
        add_box(f"Tooth_{tx}", (tx, -2.05, 3.22), (0.16, 0.16, 0.25), tooth_m, parent=root)

    if action == "flee_scared":
        _animate_transform_keys(
            root, frames, fps_val,
            loc_fn=lambda t, s: (t * 3.8, t * 2.2, abs(math.sin(s * 10.0)) * 0.25),
            rot_fn=lambda t, s: (0.0, 0.0, math.sin(s * 8.0) * 0.12),
        )
    elif action == "bite_car":
        _animate_transform_keys(
            root, frames, fps_val,
            loc_fn=lambda t, s: (0.0, math.sin(s * 3.0) * 0.25, abs(math.sin(s * 3.0)) * 0.15),
            rot_fn=lambda t, s: (0.22 * abs(math.sin(s * 3.0)), 0.0, math.sin(s * 1.5) * 0.15),
        )
        _animate_transform_keys(jaw, frames, fps_val, rot_fn=lambda t, s: (0.35 * abs(math.sin(s * 5.0)), 0.0, 0.0))
    else:
        _animate_transform_keys(
            root, frames, fps_val,
            loc_fn=lambda t, s: (0.0, 0.0, abs(math.sin(s * 3.0)) * 0.08),
            rot_fn=lambda t, s: (0.0, 0.0, math.sin(s * 2.2) * 0.25),
        )
        _animate_transform_keys(head, frames, fps_val, rot_fn=lambda t, s: (math.sin(s * 2.0) * 0.12, 0.0, math.sin(s * 2.5) * 0.22))
    return root


def build_shadow_monster(loc=(0.0, 4.5, 0.0), mode="roar_drain", frames=90, fps_val=16):
    """Monster bayangan raksasa TERANIMASI (roar_drain, advance, recoil_fear, shatter)."""
    dark_m = make_mat("ShadowBody", (0.04, 0.03, 0.06), roughness=0.95)
    eye_red = make_mat("ShadowEye", (1.0, 0.05, 0.05), emission_strength=3.5)
    aura_p = make_mat("ShadowAura", (0.50, 0.08, 0.80), emission_strength=2.2)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.active_object
    root.name = "Creature_ShadowMonster"

    if mode == "shatter":
        for i in range(10):
            ang = i * (2 * math.pi / 10.0)
            chunk = add_box(
                f"Shatter_{i}",
                (math.cos(ang) * 0.8, math.sin(ang) * 0.4, 2.2 + (i % 3) * 0.5),
                (0.75, 0.75, 0.75),
                dark_m if i % 2 == 0 else aura_p,
                rot=(ang, ang * 0.5, 0),
                parent=root,
            )
            _animate_transform_keys(
                chunk, frames, fps_val,
                loc_fn=lambda t, s, a=ang, k=i: (math.cos(a) * t * 4.5, t * 3.0, math.sin(a) * t * 3.0 - (t ** 2) * 1.5 + (k % 2) * t),
                rot_fn=lambda t, s, k=i: (t * 6.0, t * 5.0 * ((-1) ** k), t * 4.0),
                scale_fn=lambda t, s: (max(0.1, 1.0 - t * 0.7), max(0.1, 1.0 - t * 0.7), max(0.1, 1.0 - t * 0.7)),
            )
        return root

    torso = add_box("ShadowTorso", (0, 0, 2.3), (2.4, 1.5, 3.2), dark_m, parent=root)
    head = add_box("ShadowHead", (0, -0.1, 4.3), (1.8, 1.5, 1.5), dark_m, parent=root)
    add_box("ShadowHornL", (-1.1, -0.1, 5.1), (0.45, 0.45, 1.2), dark_m, rot=(0, -0.35, 0), parent=root)
    add_box("ShadowHornR", (1.1, -0.1, 5.1), (0.45, 0.45, 1.2), dark_m, rot=(0, 0.35, 0), parent=root)
    arm_l = add_box("ShadowArmL", (-1.8, -0.5, 2.6), (0.7, 1.6, 0.7), dark_m, rot=(0.4, 0, 0), parent=root)
    arm_r = add_box("ShadowArmR", (1.8, -0.5, 2.6), (0.7, 1.6, 0.7), dark_m, rot=(0.4, 0, 0), parent=root)
    add_box("ShadowEyeL", (-0.42, -0.88, 4.4), (0.38, 0.12, 0.24), eye_red, parent=root)
    add_box("ShadowEyeR", (0.42, -0.88, 4.4), (0.38, 0.12, 0.24), eye_red, parent=root)

    if mode == "recoil_fear":
        # Maju dulu di 25% awal, lalu mendadak tersentak MUNDUR KETAKUTAN!
        def recoil_loc(t, s):
            if t < 0.25:
                return (0.0, -(t / 0.25) * 1.1, abs(math.sin(s * 6)) * 0.12)
            bt = (t - 0.25) / 0.75
            return (math.sin(s * 22.0) * 0.08, -1.1 + bt * 3.8, abs(math.sin(s * 14)) * 0.18)

        _animate_transform_keys(
            root, frames, fps_val,
            loc_fn=recoil_loc,
            rot_fn=lambda t, s: (-0.25 if t >= 0.25 else 0.15, 0.0, math.sin(s * 16) * 0.08 if t >= 0.25 else 0.0),
        )
        _animate_transform_keys(arm_l, frames, fps_val, rot_fn=lambda t, s: (-1.4 if t >= 0.25 else 0.2, 0.0, -0.3))
        _animate_transform_keys(arm_r, frames, fps_val, rot_fn=lambda t, s: (-1.4 if t >= 0.25 else 0.2, 0.0, 0.3))
    else:
        _animate_transform_keys(
            root, frames, fps_val,
            loc_fn=lambda t, s: (0.0, -t * 0.9 if mode == "advance" else 0.0, math.sin(s * 4.5) * 0.18),
            rot_fn=lambda t, s: (math.sin(s * 3.0) * 0.06, 0.0, math.sin(s * 2.0) * 0.08),
        )
        _animate_transform_keys(arm_l, frames, fps_val, rot_fn=lambda t, s: (-0.6 + math.sin(s * 5.0) * 0.45, 0.0, 0.0))
        _animate_transform_keys(arm_r, frames, fps_val, rot_fn=lambda t, s: (-0.6 - math.sin(s * 5.0) * 0.45, 0.0, 0.0))
        _animate_transform_keys(head, frames, fps_val, rot_fn=lambda t, s: (math.sin(s * 5.0) * 0.15, 0.0, 0.0))
    return root


def build_angry_dog(loc=(-0.9, 1.8, 0.0), frames=90, fps_val=16):
    fur = make_mat("DogFur", (0.58, 0.34, 0.16))
    nose = make_mat("DogNose", (0.08, 0.08, 0.08))
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.active_object
    root.name = "Creature_Dog"
    add_box("DogBody", (0, 0, 0.45), (0.5, 0.9, 0.45), fur, parent=root)
    add_box("DogHead", (0, -0.55, 0.72), (0.48, 0.48, 0.45), fur, parent=root)
    add_box("DogSnout", (0, -0.82, 0.65), (0.28, 0.22, 0.20), nose, parent=root)
    add_box("DogTail", (0, 0.55, 0.70), (0.12, 0.12, 0.35), fur, rot=(0.5, 0, 0), parent=root)
    _animate_transform_keys(root, frames, fps_val, loc_fn=lambda t, s: (0.0, (0.5 - t) * 2.6, abs(math.sin(s * 12.0)) * 0.22))
    return root


def build_floating_blue_elephant(loc=(1.4, 0.3, 1.9), frames=90, fps_val=16):
    blue = make_mat("BlueEle", (0.20, 0.55, 0.96))
    ear = make_mat("BlueEar", (0.42, 0.74, 0.98))
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.active_object
    add_box("EleBody", (0, 0, 0), (0.95, 1.15, 0.85), blue, parent=root)
    add_box("EleHead", (0, -0.65, 0.2), (0.72, 0.65, 0.68), blue, parent=root)
    add_box("EleTrunk", (0, -1.1, -0.05), (0.22, 0.48, 0.22), blue, parent=root)
    add_box("EleEarL", (-0.5, -0.5, 0.25), (0.15, 0.45, 0.55), ear, parent=root)
    add_box("EleEarR", (0.5, -0.5, 0.25), (0.15, 0.45, 0.55), ear, parent=root)
    _animate_transform_keys(
        root, frames, fps_val,
        loc_fn=lambda t, s: (math.sin(s * 2.0) * 0.25, 0.0, math.sin(s * 3.5) * 0.30),
        rot_fn=lambda t, s: (0.0, 0.0, math.sin(s * 1.8) * 0.35),
    )


def build_prop(prop_name, loc=None, frames=90, fps_val=16):
    if prop_name == "mirror":
        frame_m = make_mat("MirrorFrame", (0.35, 0.22, 0.12))
        glass_m = make_mat("MirrorGlass", (0.55, 0.82, 0.96), roughness=0.05, emission_strength=0.45)
        pos = loc or (-1.1, 2.0, 1.35)
        add_box("MirrorFrame", pos, (1.45, 0.14, 2.1), frame_m, rot=(0, 0, math.radians(-20)))
        add_box("MirrorGlass", (pos[0] + 0.03, pos[1] - 0.06, pos[2]), (1.18, 0.10, 1.82), glass_m, rot=(0, 0, math.radians(-20)))

    elif prop_name == "red_car":
        car_r = make_mat("CarRed", (0.85, 0.10, 0.10))
        car_w = make_mat("CarGlass", (0.55, 0.82, 0.95))
        tire_m = make_mat("CarTire", (0.08, 0.08, 0.09))
        cx, cy = (loc[0], loc[1]) if loc else (2.0, 2.2)
        add_box("CarBody", (cx, cy, 0.55), (3.0, 1.5, 0.65), car_r)
        add_box("CarCabin", (cx, cy, 1.08), (1.7, 1.35, 0.55), car_w)
        for wx, wy in [(-0.95, -0.78), (0.95, -0.78), (-0.95, 0.78), (0.95, 0.78)]:
            add_box(f"Wheel_{wx}_{wy}", (cx + wx, cy + wy, 0.25), (0.45, 0.2, 0.45), tire_m)

    elif prop_name in ("security_door", "security_door_open"):
        is_open = prop_name == "security_door_open"
        steel = make_mat("BlastSteel", (0.32, 0.35, 0.40))
        scr_mat = make_mat(
            "ScannerScreen",
            (0.05, 0.92, 0.25) if is_open else (0.98, 0.10, 0.10),
            emission_strength=2.5,
        )
        if not is_open:
            add_box("BlastDoorL", (-1.1, 4.2, 1.8), (2.1, 0.35, 3.6), steel)
            add_box("BlastDoorR", (1.1, 4.2, 1.8), (2.1, 0.35, 3.6), steel)
        else:
            add_box("BlastDoorL", (-2.9, 4.2, 1.8), (1.6, 0.35, 3.6), steel)
            add_box("BlastDoorR", (2.9, 4.2, 1.8), (1.6, 0.35, 3.6), steel)
        add_box("ScannerBox", (2.1, 3.85, 1.5), (0.65, 0.35, 0.95), steel)
        add_box("ScannerLight", (2.1, 3.65, 1.55), (0.48, 0.10, 0.55), scr_mat)

    elif prop_name == "alarm_red":
        alarm_m = make_mat("AlarmRed", (1.0, 0.06, 0.06), emission_strength=3.5)
        add_box("AlarmBulb", (0, 3.8, 3.8), (0.6, 0.4, 0.35), alarm_m)

    elif prop_name == "lightbulb":
        bulb_m = make_mat("IdeaBulb", (1.0, 0.82, 0.08), emission_strength=2.5)
        bulb = add_box("IdeaBulb", (0, 0, 2.35), (0.38, 0.38, 0.42), bulb_m)
        _animate_transform_keys(bulb, frames, fps_val, loc_fn=lambda t, s: (0, 0, math.sin(s * 6.0) * 0.10), scale_fn=lambda t, s: (1.0 + 0.15 * math.sin(s * 6), 1.0 + 0.15 * math.sin(s * 6), 1.0 + 0.15 * math.sin(s * 6)))

    elif prop_name == "toast_plate":
        plate_m = make_mat("Plate", (0.95, 0.95, 0.95))
        toast_m = make_mat("Toast", (0.85, 0.62, 0.28))
        add_box("Plate", (1.1, 1.1, 0.84), (0.45, 0.45, 0.06), plate_m)
        add_box("Toast", (1.1, 1.1, 0.90), (0.28, 0.28, 0.06), toast_m)

    elif prop_name == "fallen_gold_aura":
        # Sisa cincin aura emas ketua kelas yang padam tergeletak di aspal!
        dim_gold = make_mat("DimGold", (0.55, 0.42, 0.08), roughness=0.4, emission_strength=0.4)
        bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.06, location=(1.8, 1.2, 0.08), rotation=(0.1, 0.0, 0.0))
        t_obj = bpy.context.active_object
        t_obj.data.materials.append(dim_gold)


# ============================================================
# 3. ANIMATED STORY VFX (Aura Menyala Asli, Sedot Aura, Ledakan, Nyamuk)
# ============================================================
AURA_PALETTE = {
    "aura_blue": ((0.02, 0.38, 1.0), (0.15, 0.60, 1.0)),
    "aura_gold": ((1.0, 0.62, 0.02), (1.0, 0.78, 0.12)),
    "aura_orange": ((1.0, 0.28, 0.02), (1.0, 0.45, 0.05)),
    "aura_red": ((1.0, 0.06, 0.06), (1.0, 0.18, 0.10)),
    "aura_black_gold": ((1.0, 0.65, 0.02), (0.45, 0.05, 0.85)),
}


def attach_head_badge(rig_root, badge_type, text_value=None, frames=90, fps_val=16):
    """Membuat cincin aura berwarna pekat + partikel berputar + Point light berwarna."""
    if not badge_type or badge_type == "none":
        return

    bx, by, bz = rig_root.location.x, rig_root.location.y, rig_root.location.z

    if badge_type.startswith("aura_"):
        col_main, col_light = AURA_PALETTE.get(badge_type, AURA_PALETTE["aura_gold"])
        halo_mat = make_mat(f"Halo_{badge_type}", col_main, roughness=0.2, emission_strength=1.9)

        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.50,
            minor_radius=0.075,
            location=(bx, by, bz + 2.28),
        )
        halo = bpy.context.active_object
        halo.data.materials.append(halo_mat)
        _animate_transform_keys(
            halo, frames, fps_val,
            loc_fn=lambda t, s: (0.0, 0.0, math.sin(s * 4.0) * 0.07),
            rot_fn=lambda t, s: (0.08 * math.sin(s * 2), 0.08 * math.cos(s * 2), s * 1.8),
        )

        # 4 partikel cahaya kotak kecil berputar mengitari halo
        for i in range(4):
            ang0 = i * (math.pi / 2.0)
            orb = add_box(
                f"AuraOrb_{badge_type}_{i}",
                (bx + math.cos(ang0) * 0.68, by + math.sin(ang0) * 0.68, bz + 2.28),
                (0.14, 0.14, 0.14),
                halo_mat,
            )
            _animate_transform_keys(
                orb, frames, fps_val,
                loc_fn=lambda t, s, a=ang0: (
                    (math.cos(a + s * 3.0) - math.cos(a)) * 0.68,
                    (math.sin(a + s * 3.0) - math.sin(a)) * 0.68,
                    math.sin(s * 5.0 + a) * 0.12,
                ),
                rot_fn=lambda t, s: (s * 3.0, s * 2.0, s * 4.0),
            )

        # Lampu berwarna di atas kepala (non-shadow agar instan di CPU tapi tetap mewarnai karakter!)
        bpy.ops.object.light_add(type="POINT", location=(bx, by - 0.3, bz + 2.45))
        pt = bpy.context.active_object
        pt.data.energy = 60.0
        pt.data.color = col_light
        if hasattr(pt.data, "use_shadow"):
            pt.data.use_shadow = False

    elif badge_type.startswith("num_") and text_value:
        col = (0.05, 0.88, 0.25) if "green" in badge_type else (1.0, 0.08, 0.08)
        txt_mat = make_mat(f"NumMat_{text_value}", col, emission_strength=2.2)
        bpy.ops.object.text_add(
            location=(bx, by, bz + 2.18),
            rotation=(math.radians(90.0), 0.0, 0.0),
        )
        txt = bpy.context.active_object
        txt.data.body = str(text_value)
        txt.data.align_x = "CENTER"
        txt.data.extrude = 0.05
        txt.data.size = 0.56
        txt.data.materials.append(txt_mat)
        _animate_transform_keys(txt, frames, fps_val, loc_fn=lambda t, s: (0.0, 0.0, math.sin(s * 4.0) * 0.07))


def build_vfx(vfx_name, frames=90, fps_val=16):
    """Efek visual cerita teranimasi (sedot aura, gelombang anti-materi, nyamuk & debu, laser)."""
    if not vfx_name:
        return

    if vfx_name == "aura_drain":
        # Berkas kubus cahaya biru & emas melesat TERHISAP dari murid di depan ke dada Monster di (0, 4.5, 2.5)!
        colors = [(0.05, 0.45, 1.0), (1.0, 0.65, 0.05), (1.0, 0.30, 0.05)]
        starts = [(-1.6, 1.0, 2.1), (1.6, 1.0, 2.1), (-0.8, 1.4, 2.0), (0.9, 1.4, 2.0)]
        for i, st in enumerate(starts):
            col = colors[i % len(colors)]
            bm = make_mat(f"DrainMat_{i}", col, emission_strength=2.2)
            for k in range(3):
                cube = add_box(f"DrainOrb_{i}_{k}", st, (0.24, 0.24, 0.24), bm)
                phase_off = k * 0.33
                def drain_loc(t, s, s0=st, po=phase_off):
                    u = (t * 1.4 + po) % 1.0
                    return (
                        (0.0 - s0[0]) * u,
                        (4.2 - s0[1]) * u,
                        (2.8 - s0[2]) * u + math.sin(u * math.pi) * 0.5,
                    )
                _animate_transform_keys(cube, frames, fps_val, loc_fn=drain_loc, rot_fn=lambda t, s: (s * 4, s * 3, 0))

    elif vfx_name == "antimatter_burst":
        # Gelombang kejut hitam-emas yang mengembang keluar + partikel pecah!
        dark_p = make_mat("AntiDark", (0.08, 0.02, 0.16), emission_strength=1.5)
        gold_p = make_mat("AntiGold", (1.0, 0.68, 0.02), emission_strength=2.2)

        bpy.ops.mesh.primitive_torus_add(major_radius=0.8, minor_radius=0.09, location=(0.0, 0.0, 1.1), rotation=(math.radians(90), 0, 0))
        wave = bpy.context.active_object
        wave.data.materials.append(gold_p)
        _animate_transform_keys(
            wave, frames, fps_val,
            scale_fn=lambda t, s: (0.4 + t * 3.8, 0.4 + t * 3.8, 0.4 + t * 3.8),
            rot_fn=lambda t, s: (0.0, t * 2.5, 0.0),
        )

        bpy.ops.mesh.primitive_torus_add(major_radius=0.6, minor_radius=0.10, location=(0.0, 0.0, 1.1))
        ring_v = bpy.context.active_object
        ring_v.data.materials.append(dark_p)
        _animate_transform_keys(
            ring_v, frames, fps_val,
            scale_fn=lambda t, s: (0.6 + t * 2.5, 0.6 + t * 2.5, 1.0),
            rot_fn=lambda t, s: (t * 3.0, t * 2.0, t * 4.0),
        )

        # Partikel pecah emas & ungu
        for i in range(12):
            ang = i * (2 * math.pi / 12.0)
            p = add_box(f"BurstP_{i}", (0.0, 0.2, 1.2), (0.20, 0.20, 0.20), gold_p if i % 2 == 0 else dark_p)
            _animate_transform_keys(
                p, frames, fps_val,
                loc_fn=lambda t, s, a=ang, k=i: (math.cos(a) * t * 3.8, math.sin(a) * t * 1.5, math.sin(a) * t * 2.5 + (k % 3) * 0.3),
                rot_fn=lambda t, s: (s * 5, s * 4, s * 6),
            )

        bpy.ops.object.light_add(type="POINT", location=(0.0, -0.8, 1.4))
        pt = bpy.context.active_object
        pt.data.energy = 150.0
        pt.data.color = (1.0, 0.72, 0.15)
        if hasattr(pt.data, "use_shadow"):
            pt.data.use_shadow = False

    elif vfx_name == "mosquito_dust":
        # Awan debu abu + 3 nyamuk kecil muter & kabur menjauh dari kepala kosong Bimo!
        dust_m = make_mat("DustCloud", (0.55, 0.55, 0.58), roughness=0.95)
        bug_m = make_mat("Mosquito", (0.10, 0.10, 0.12))
        dust = add_box("TinyDust", (0.35, 0.0, 2.25), (0.45, 0.25, 0.24), dust_m)
        _animate_transform_keys(dust, frames, fps_val, loc_fn=lambda t, s: (math.sin(s * 2) * 0.1, 0, math.sin(s * 3) * 0.08))
        for i in range(3):
            b = add_box(f"Bug_{i}", (-0.5 + i * 0.4, -0.3, 2.3 + i * 0.15), (0.09, 0.09, 0.06), bug_m)
            _animate_transform_keys(
                b, frames, fps_val,
                loc_fn=lambda t, s, k=i: ((k - 1) * t * 1.6 + math.sin(s * 12) * 0.1, -t * 0.5, math.sin(s * 15 + k) * 0.15 + t * 0.5),
            )

    elif vfx_name == "laser_scan":
        beam_m = make_mat("GreenLaser", (0.08, 0.95, 0.30), emission_strength=2.5)
        beam = add_box("LaserBeam", (0.0, 1.5, 1.4), (2.2, 2.6, 0.08), beam_m)
        _animate_transform_keys(beam, frames, fps_val, loc_fn=lambda t, s: (0.0, 0.0, math.sin(s * 6.0) * 0.55))


# ============================================================
# 4. 16 CHARACTER ANIMATION ACTIONS (Vektor Tangan & Kaki Benar!)
# ============================================================
def _smooth_fcurves(obj):
    try:
        if obj and obj.animation_data and obj.animation_data.action:
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
    except Exception:
        pass


def animate_character(char_rig, action_name, frames, fps_val):
    """Animasikan root + Kepala + TanganKiri/Kanan + KakiKiri/Kanan.
    Konvensi sudut lokal terhadap tubuh karakter (hadap -Y, atas +Z):
    - arm_rx < 0 : angkat tangan ke DEPAN (-Y);  arm_rx = -3.0 -> angkat ke ATAS
    - arm_l_ry > 0 : rentangkan TanganKiri (+X) KE LUAR (abduction)
    - arm_r_ry < 0 : rentangkan TanganKanan (-X) KE LUAR (abduction)
    - leg_rx < 0 : tekuk kaki ke DEPAN (duduk / langkah maju)
    """
    root = char_rig.get("root")
    parts = char_rig.get("parts", {})
    if root is None:
        return

    base_loc = list(root.location)
    base_rot = list(root.rotation_euler)
    part_base_mat = {}
    part_axes = {}
    bpy.context.view_layer.update()

    for k, p in parts.items():
        part_base_mat[k] = p.rotation_euler.to_matrix()
        inv_world = p.matrix_world.to_3x3().inverted()
        right_axis = (inv_world @ Vector((1.0, 0.0, 0.0))).normalized()
        fwd_axis = (inv_world @ Vector((0.0, -1.0, 0.0))).normalized()
        up_axis = (inv_world @ Vector((0.0, 0.0, 1.0))).normalized()
        part_axes[k] = (right_axis, fwd_axis, up_axis)

    step = max(1, fps_val // 8)
    for f in range(1, frames + 1, step):
        t = (f - 1) / max(1, frames - 1)
        sec = (f - 1) / fps_val

        dx, dy, dz = 0.0, 0.0, 0.0
        root_rx, root_rz = 0.0, 0.0
        head_rx, head_rz = 0.0, 0.0
        arm_l_rx, arm_r_rx = 0.0, 0.0
        arm_l_ry, arm_r_ry = 0.08, -0.08  # Sedikit keluar alami agar tidak pernah nempel/tembus badan
        leg_l_rx, leg_r_rx = 0.0, 0.0

        if action_name in ("walk", "walk_confident"):
            phase = sec * 6.0
            dy = (0.5 - t) * 1.8
            dz = abs(math.sin(phase)) * 0.05
            leg_l_rx = math.sin(phase) * 0.50
            leg_r_rx = -math.sin(phase) * 0.50
            arm_l_rx = -math.sin(phase) * 0.42
            arm_r_rx = math.sin(phase) * 0.42
            head_rz = math.sin(phase * 0.5) * 0.06

        elif action_name in ("run", "run_panic"):
            phase = sec * 11.0
            dy = (0.5 - t) * 2.8
            dz = abs(math.sin(phase)) * 0.14
            root_rx = 0.14
            leg_l_rx = math.sin(phase) * 0.85
            leg_r_rx = -math.sin(phase) * 0.85
            arm_l_rx = -math.sin(phase) * 0.80
            arm_r_rx = math.sin(phase) * 0.80

        elif action_name in ("shocked", "shocked_jump"):
            if t < 0.28:
                jump = math.sin((t / 0.28) * math.pi)
                dz = jump * 0.38
                dy = jump * 0.25
                root_rx = -0.18 * jump
            else:
                dz = math.sin(sec * 18.0) * 0.02
            arm_l_rx = -1.65
            arm_r_rx = -1.65
            arm_l_ry = 0.45   # Buka keluar +X
            arm_r_ry = -0.45  # Buka keluar -X
            head_rx = -0.22

        elif action_name in ("talking", "talking_gesture"):
            phase = sec * 5.5
            dz = abs(math.sin(phase * 0.7)) * 0.03
            head_rx = math.sin(phase * 1.4) * 0.14
            head_rz = math.sin(phase * 0.8) * 0.18
            arm_l_rx = -0.55 + math.sin(phase) * 0.35
            arm_r_rx = -0.65 + math.cos(phase) * 0.35
            arm_l_ry = 0.22
            arm_r_ry = -0.22

        elif action_name == "phone_call":
            phase = sec * 4.0
            dz = math.sin(phase * 0.6) * 0.03
            head_rz = math.sin(phase) * 0.15
            arm_r_rx = -1.75
            arm_r_ry = 0.10  # Sedikit mendekat telinga kanan tanpa tembus kepala
            arm_l_rx = -0.25 + math.sin(phase) * 0.2
            arm_l_ry = 0.15

        elif action_name == "peek_window":
            phase = sec * 3.0
            dy = -0.35 * min(1.0, t * 2.0)
            root_rx = 0.18 * min(1.0, t * 2.0)
            head_rx = -0.15
            head_rz = math.sin(phase) * 0.25
            arm_l_rx = -0.75
            arm_r_rx = -0.75
            arm_l_ry = 0.20
            arm_r_ry = -0.20

        elif action_name in ("sit_desk", "sit_gloomy", "sitting"):
            dz = -0.32
            leg_l_rx = -1.25
            leg_r_rx = -1.25
            if action_name == "sit_gloomy":
                head_rx = 0.30
                arm_l_rx = -0.25
                arm_r_rx = -0.25
                arm_l_ry = 0.12
                arm_r_ry = -0.12
            else:
                phase = sec * 2.5
                head_rz = math.sin(phase) * 0.30
                arm_l_rx = -0.55
                arm_r_rx = -0.55
                arm_l_ry = 0.15
                arm_r_ry = -0.15

        elif action_name == "point_shout":
            phase = sec * 7.0
            dz = abs(math.sin(phase * 0.5)) * 0.06
            head_rx = -0.25
            arm_r_rx = -1.85
            arm_r_ry = -0.18
            arm_l_rx = -0.85 + math.sin(phase) * 0.2
            arm_l_ry = 0.25

        elif action_name == "think_bulb":
            phase = sec * 2.5
            head_rz = 0.15 + math.sin(phase) * 0.10
            arm_r_rx = -1.45
            arm_r_ry = 0.12
            arm_l_rx = -0.25
            arm_l_ry = 0.15

        elif action_name in ("heroic_charge", "heroic_pose"):
            phase = sec * 3.5
            dz = 0.30 + math.sin(phase) * 0.12
            root_rx = -0.08
            arm_l_rx = -0.75
            arm_r_rx = -0.75
            arm_l_ry = 0.85   # TERBUKA GAGAH KE LUAR (+X)!
            arm_r_ry = -0.85  # TERBUKA GAGAH KE LUAR (-X)!
            head_rx = -0.20

        elif action_name in ("cower_fear", "bullied_sad"):
            phase = sec * 14.0
            dz = -0.18 + math.sin(phase) * 0.02
            root_rx = 0.22
            head_rx = 0.32
            head_rz = math.sin(phase * 0.5) * 0.08
            arm_l_rx = -1.05
            arm_r_rx = -1.05
            arm_l_ry = 0.12
            arm_r_ry = -0.12

        elif action_name == "shrug_awkward":
            phase = sec * 3.0
            arm_l_rx = -0.85
            arm_r_rx = -0.85
            arm_l_ry = 0.75 + abs(math.sin(phase)) * 0.20   # TERBUKA KE LUAR!
            arm_r_ry = -0.75 - abs(math.sin(phase)) * 0.20  # TERBUKA KE LUAR!
            head_rz = math.sin(phase) * 0.22

        elif action_name == "laugh_point":
            phase = sec * 9.0
            dz = abs(math.sin(phase)) * 0.09
            root_rx = -0.10
            arm_r_rx = -1.45  # Nunjuk LURUS ke depan (ke arah Bimo!)
            arm_r_ry = -0.10
            arm_l_rx = -0.4
            arm_l_ry = 0.35
            head_rx = -0.18 + math.sin(phase) * 0.15

        elif action_name == "awe_gasp":
            phase = sec * 3.5
            dz = math.sin(phase) * 0.03
            head_rx = -0.24  # Dongak melongo kagum!
            head_rz = math.sin(phase) * 0.10
            arm_l_rx = -1.35
            arm_r_rx = -1.35
            arm_l_ry = 0.30
            arm_r_ry = -0.30

        elif action_name == "knocked_down":
            # Tumbang terkapar di lantai/aspal!
            drop = min(1.0, t * 3.0)
            dz = -0.65 * drop
            root_rx = math.radians(82.0) * drop  # Jatuh tergeletak telentang/tengkurap
            arm_l_ry = 0.70 * drop
            arm_r_ry = -0.70 * drop
            head_rx = 0.2

        elif action_name == "flee":
            phase = sec * 12.0
            dy = t * 4.2
            dz = abs(math.sin(phase)) * 0.16
            leg_l_rx = math.sin(phase) * 0.90
            leg_r_rx = -math.sin(phase) * 0.90
            arm_l_rx = -1.8 + math.sin(phase) * 0.4
            arm_r_rx = -1.8 - math.sin(phase) * 0.4
            arm_l_ry = 0.25
            arm_r_ry = -0.25

        elif action_name == "celebrate":
            phase = sec * 8.0
            dz = abs(math.sin(phase)) * 0.34
            arm_l_rx = -2.35 + math.sin(phase) * 0.22
            arm_r_rx = -2.35 - math.sin(phase) * 0.22
            arm_l_ry = 0.35
            arm_r_ry = -0.35
            head_rx = -0.15

        elif action_name == "look_around":
            phase = sec * 2.5
            head_rz = math.sin(phase) * 0.55
            root_rz = math.sin(phase * 0.5) * 0.18
            dz = math.sin(phase * 2.0) * 0.02

        else:  # idle / idle_confused
            phase = sec * 2.8
            dz = math.sin(phase) * 0.03
            head_rz = math.sin(phase * 0.7) * 0.22
            head_rx = -0.18 if action_name == "idle_confused" else 0.0
            arm_r_rx = -1.45 if action_name == "idle_confused" else math.sin(phase) * 0.06
            arm_r_ry = -0.20 if action_name == "idle_confused" else -0.10
            arm_l_rx = math.sin(phase) * 0.06

        root.location = (base_loc[0] + dx, base_loc[1] + dy, base_loc[2] + dz)
        root.rotation_euler = (base_rot[0] + root_rx, base_rot[1], base_rot[2] + root_rz)
        root.keyframe_insert(data_path="location", frame=f)
        root.keyframe_insert(data_path="rotation_euler", frame=f)

        for key, (pitch_ang, roll_ang, yaw_ang) in [
            ("head", (head_rx, 0.0, head_rz)),
            ("arm_l", (arm_l_rx, arm_l_ry, 0.0)),
            ("arm_r", (arm_r_rx, arm_r_ry, 0.0)),
            ("leg_l", (leg_l_rx, 0.0, 0.0)),
            ("leg_r", (leg_r_rx, 0.0, 0.0)),
        ]:
            if key in parts:
                r_ax, f_ax, u_ax = part_axes[key]
                delta_mat = (
                    Matrix.Rotation(yaw_ang, 3, u_ax)
                    @ Matrix.Rotation(roll_ang, 3, f_ax)
                    @ Matrix.Rotation(pitch_ang, 3, r_ax)
                )
                parts[key].rotation_euler = (part_base_mat[key] @ delta_mat).to_euler("XYZ")
                parts[key].keyframe_insert(data_path="rotation_euler", frame=f)

    _smooth_fcurves(root)
    for p in parts.values():
        _smooth_fcurves(p)


# ============================================================
# 5. CINEMATIC CAMERA SHOTS (Anti-Clip untuk 1-3 Cast + Giant)
# ============================================================
def setup_and_animate_camera(scene, shot_type, frames, target_loc=(0.0, 0.2, 1.15), num_cast=1):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=target_loc)
    cam_target = bpy.context.active_object
    cam_target.name = "CameraTarget"

    bpy.ops.object.camera_add(location=(0.0, -5.8, 1.8))
    cam = bpy.context.active_object
    cam.name = "MainCamera"
    scene.camera = cam
    cam.data.lens = 40
    cam.data.sensor_width = 36

    track = cam.constraints.new(type="TRACK_TO")
    track.target = cam_target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    is_giant = target_loc[2] > 1.5
    is_crowd = num_cast >= 3

    if frames <= 1:
        cam.location = (0.0, -6.5, 1.8)
        return

    if shot_type == "closeup_face":
        cam_target.location = (0.0, 0.0, 1.48)
        cam.data.lens = 48
        cam.location = (0.25, -3.4, 1.68)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (-0.15, -2.85, 1.62)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "wide_establishing":
        cam_target.location = (0.0, 2.0, 2.2) if is_giant else (0.0, 0.9, 1.35)
        cam.data.lens = 32
        cam.location = (0.0, -9.6, 2.9) if is_giant else (0.0, -7.8, 2.45)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (0.6, -8.5, 2.55) if is_giant else (0.5, -6.9, 2.15)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "two_shot_dialogue":
        cam_target.location = (0.1, 1.2, 1.9) if is_giant else (0.0, 0.35, 1.25)
        cam.data.lens = 33 if (is_giant or is_crowd) else 38
        dist_y = -7.8 if is_giant else (-7.0 if is_crowd else -5.8)
        cam.location = (-1.6, dist_y, 1.95)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (1.4, dist_y + 0.4, 1.85)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "low_angle_epic":
        cam_target.location = (0.0, 2.0, 2.4) if is_giant else (0.0, 0.6, 1.55)
        cam.data.lens = 32 if (is_giant or is_crowd) else 35
        dist_y = -7.2 if is_giant else (-6.8 if is_crowd else -5.6)
        cam.location = (-0.7, dist_y, 0.65)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (0.6, dist_y + 0.7, 0.75)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "over_shoulder":
        cam_target.location = (0.0, 3.2, 2.1 if is_giant else 1.75)
        cam.data.lens = 35
        cam.location = (1.35, -2.8, 1.90)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (1.05, -2.2, 1.80)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "side_tracking":
        cam.data.lens = 40
        cam_target.location = (0.0, 1.0, 1.05)
        cam_target.keyframe_insert(data_path="location", frame=1)
        cam_target.location = (0.0, -1.0, 1.05)
        cam_target.keyframe_insert(data_path="location", frame=frames)
        cam.location = (-3.8, 0.8, 1.6)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (-3.8, -1.6, 1.6)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "dramatic_orbit":
        cam_target.location = (0.0, 1.2, 1.8) if is_giant else (0.0, 0.4, 1.35)
        cam.data.lens = 34
        step = max(1, frames // 12)
        for f in range(1, frames + 1, step):
            angle = (f / frames) * math.radians(50) - math.radians(25)
            radius = 6.8 if is_giant else 5.8
            cam.location = (math.sin(angle) * radius, -math.cos(angle) * radius, 1.95)
            cam.keyframe_insert(data_path="location", frame=f)

    else:  # medium_front
        cam_target.location = (0.0, 1.4, 2.0) if is_giant else (0.0, 0.25, 1.20)
        cam.data.lens = 34 if (is_giant or is_crowd) else 40
        dist_y = -7.5 if is_giant else (-6.8 if is_crowd else -5.8)
        cam.location = (0.0, dist_y, 1.95)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (0.0, dist_y + 1.0, 1.75)
        cam.keyframe_insert(data_path="location", frame=frames)
