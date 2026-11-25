"""
Modular 3D Scene Builders untuk Blender AI Animation Studio.
Menyediakan environment lengkap (gaya Dikotaku/Minecraft blocky), properti cerita,
makhluk prosedural (T-Rex, Shadow Monster, Anjing, dll), efek aura/teks 3D,
14 aksi animasi ekspresif, dan 8 sudut kamera sinematik.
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
    """Helper cepat membuat balok 3D berukuran `scale` di posisi `loc`."""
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
# 1. ENVIRONMENTS (7 Set Lengkap)
# ============================================================
ENV_SKY_COLORS = {
    "bedroom": ((0.75, 0.85, 0.96), (0.35, 0.58, 0.88)),
    "kitchen": ((0.85, 0.90, 0.96), (0.45, 0.68, 0.92)),
    "classroom": ((0.78, 0.88, 0.98), (0.38, 0.62, 0.90)),
    "school_hallway": ((0.80, 0.82, 0.85), (0.55, 0.58, 0.62)),
    "school_courtyard": ((0.58, 0.84, 0.98), (0.14, 0.42, 0.82)),
    "city_street": ((0.62, 0.84, 0.96), (0.20, 0.48, 0.85)),
    "dark_lab": ((0.03, 0.05, 0.12), (0.01, 0.01, 0.04)),
    "storm_sky": ((0.22, 0.12, 0.30), (0.04, 0.02, 0.08)),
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

    bg.inputs["Strength"].default_value = 0.85 if env_name in ("dark_lab", "storm_sky") else 1.25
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
    win_mat = make_mat("SchoolWin", (0.45, 0.78, 0.95), roughness=0.2, emission_strength=0.25)
    door_mat = make_mat("SchoolDoor", (0.38, 0.22, 0.10))
    sign_mat = make_mat("SchoolSign", (0.18, 0.32, 0.58))

    # Gedung sekolah utama
    add_box("SchoolBody", (0, 11.5, 3.0), (13.0, 3.0, 6.0), wall_mat)
    add_box("SchoolRoof", (0, 11.5, 6.4), (13.8, 3.6, 0.9), roof_mat)
    add_box("SchoolEntranceDoor", (0, 9.95, 1.3), (2.2, 0.2, 2.6), door_mat)
    add_box("SchoolBoard", (0, 9.85, 3.4), (4.2, 0.2, 0.75), sign_mat)

    for wx in [-4.5, -2.5, 2.5, 4.5]:
        add_box(f"Win1_{wx}", (wx, 9.95, 2.0), (1.1, 0.15, 1.2), win_mat)
        add_box(f"Win2_{wx}", (wx, 9.95, 4.5), (1.1, 0.15, 1.2), win_mat)

    # Tiang Gerbang Depan Sekolah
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
        sky_view = make_mat("WinSky", (0.55, 0.82, 0.98), emission_strength=0.45)

        add_box("Floor", (0, 0, -0.05), (16, 16, 0.1), floor_m)
        add_box("BackWall", (0, 5.5, 3.0), (16, 0.3, 6.0), wall_m)
        add_box("LeftWall", (-5.5, 0, 3.0), (0.3, 14, 6.0), wall_m)
        add_box("RightWall", (5.5, 0, 3.0), (0.3, 14, 6.0), wall_m)

        # Tempat tidur di kiri belakang
        add_box("BedBase", (-2.6, 3.8, 0.25), (2.0, 2.8, 0.5), bed_frame)
        add_box("BedMattress", (-2.6, 3.8, 0.60), (1.85, 2.6, 0.25), mattress)
        add_box("BedBlanket", (-2.6, 3.3, 0.72), (1.9, 1.6, 0.14), blanket)
        add_box("Pillow", (-2.6, 4.6, 0.80), (1.1, 0.55, 0.2), mattress)

        # Jendela + tirai di dinding belakang
        add_box("WindowFrame", (1.8, 5.3, 2.2), (2.2, 0.18, 1.8), bed_frame)
        add_box("WindowGlass", (1.8, 5.25, 2.2), (1.9, 0.12, 1.5), sky_view)
        add_box("CurtainL", (0.85, 5.15, 2.2), (0.45, 0.18, 2.0), curtain)
        add_box("CurtainR", (2.75, 5.15, 2.2), (0.45, 0.18, 2.0), curtain)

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

        # Meja makan + kabinet dapur + kulkas
        add_box("KitchenCounter", (0, 4.5, 0.6), (4.8, 1.0, 1.2), counter)
        add_box("Fridge", (-3.3, 4.4, 1.4), (1.3, 1.1, 2.8), fridge)
        add_box("DiningTable", (1.4, 1.2, 0.75), (1.8, 1.1, 0.12), wood)
        add_box("TableLeg1", (0.7, 1.2, 0.35), (0.12, 0.9, 0.7), wood)
        add_box("TableLeg2", (2.1, 1.2, 0.35), (0.12, 0.9, 0.7), wood)

    elif env_name == "classroom":
        floor_m = make_mat("ClassFloor", (0.72, 0.64, 0.50))
        wall_m = make_mat("ClassWall", (0.92, 0.90, 0.82))
        board_m = make_mat("Blackboard", (0.10, 0.34, 0.18))
        wood_m = make_mat("DeskWood", (0.55, 0.34, 0.16))
        win_m = make_mat("ClassWin", (0.65, 0.88, 0.98), emission_strength=0.4)

        add_box("Floor", (0, 0, -0.05), (18, 18, 0.1), floor_m)
        add_box("BackWall", (0, 6.2, 3.2), (18, 0.3, 6.4), wall_m)
        add_box("LeftWall", (-5.8, 0, 3.2), (0.3, 16, 6.4), wall_m)
        add_box("RightWall", (5.8, 0, 3.2), (0.3, 16, 6.4), wall_m)

        # Papan tulis besar di belakang + jendela samping
        add_box("BlackboardFrame", (0, 6.0, 2.4), (5.4, 0.15, 2.2), wood_m)
        add_box("Blackboard", (0, 5.92, 2.4), (5.0, 0.12, 1.9), board_m)
        add_box("SideWindow", (-5.6, 2.0, 2.4), (0.15, 4.5, 2.0), win_m)

        # Meja murid di sekitar tengah
        for dx, dy in [(-2.0, 0.3), (0.0, 0.3), (2.0, 0.3), (-1.5, 2.6), (1.5, 2.6)]:
            add_box(f"DeskTop_{dx}_{dy}", (dx, dy - 0.55, 0.78), (1.15, 0.65, 0.08), wood_m)
            add_box(f"DeskBase_{dx}_{dy}", (dx, dy - 0.55, 0.38), (0.95, 0.1, 0.72), wood_m)

    elif env_name == "school_hallway":
        floor_m = make_mat("HallFloor", (0.76, 0.74, 0.70))
        wall_m = make_mat("HallWall", (0.88, 0.86, 0.80))
        locker_blue = make_mat("LockerB", (0.22, 0.42, 0.74))
        locker_red = make_mat("LockerR", (0.72, 0.24, 0.24))

        add_box("Floor", (0, 0, -0.05), (16, 24, 0.1), floor_m)
        add_box("BackWall", (0, 8.5, 3.0), (14, 0.3, 6.0), wall_m)
        add_box("LeftWall", (-4.8, 0, 3.0), (0.3, 22, 6.0), wall_m)
        add_box("RightWall", (4.8, 0, 3.0), (0.3, 22, 6.0), wall_m)

        # Deretan loker kiri kanan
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

        # Gedung warna-warni di belakang jalan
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
        glow_cyan = make_mat("LabGlow", (0.10, 0.75, 0.98), emission_strength=3.5)

        add_box("Floor", (0, 0, -0.05), (18, 18, 0.1), floor_m)
        add_box("BackWall", (0, 7.0, 3.5), (18, 0.3, 7.0), wall_m)
        add_box("LeftWall", (-6.0, 0, 3.5), (0.3, 18, 7.0), wall_m)
        add_box("RightWall", (6.0, 0, 3.5), (0.3, 18, 7.0), wall_m)
        # Kapsul & konsol bercahaya
        add_box("LabConsole", (0, 4.5, 0.8), (2.4, 0.9, 1.6), wall_m)
        add_box("LabScreen", (0, 4.0, 1.6), (1.8, 0.15, 1.0), glow_cyan)
        for px in [-3.5, 3.5]:
            add_box(f"LabPillar_{px}", (px, 4.0, 2.5), (0.7, 0.7, 5.0), wall_m)
            add_box(f"LabStrip_{px}", (px, 3.6, 2.5), (0.2, 0.1, 4.0), glow_cyan)

    elif env_name == "storm_sky":
        ground_m = make_mat("StormGround", (0.24, 0.28, 0.22))
        road_m = make_mat("StormRoad", (0.20, 0.20, 0.23))
        cloud_dark = make_mat("StormCloud", (0.18, 0.10, 0.28), emission_strength=0.4)
        lightning_m = make_mat("LightningMat", (0.72, 0.35, 1.0), emission_strength=5.0)

        add_box("Floor", (0, 0, -0.05), (45, 45, 0.1), ground_m)
        add_box("YardPath", (0, 3.0, -0.02), (10, 25, 0.08), road_m)
        _build_school_building()
        for idx, (cx, cy, cz) in enumerate([(-4, 14, 8), (3, 16, 8.5), (0, 18, 9.5)]):
            add_box(f"DarkCloud_{idx}", (cx, cy, cz), (4.5, 1.5, 1.1), cloud_dark)
        add_box("LightningBolt", (-3.5, 13.0, 6.2), (0.25, 0.25, 4.5), lightning_m, rot=(0, 0.25, 0))

    else:  # school_courtyard default
        grass_m = make_mat("YardGrass", (0.30, 0.58, 0.22))
        path_m = make_mat("YardPath", (0.70, 0.68, 0.62))
        add_box("Floor", (0, 0, -0.05), (45, 45, 0.1), grass_m)
        add_box("CourtyardPath", (0, 2.0, -0.01), (8.0, 24.0, 0.06), path_m)
        _build_school_building()
        _build_blocky_tree("TreeL", -5.8, 3.0)
        _build_blocky_tree("TreeR", 5.8, 3.0)
        _build_clouds()


# ============================================================
# 2. STORY PROPS & CREATURES
# ============================================================
def build_trex(loc=(2.5, 4.2, 0.0), yaw_deg=-25.0):
    """T-Rex kotak hijau raksasa gaya Dikotaku."""
    skin = make_mat("TRexSkin", (0.18, 0.62, 0.22))
    belly = make_mat("TRexBelly", (0.58, 0.80, 0.36))
    eye_m = make_mat("TRexEye", (0.98, 0.82, 0.10), emission_strength=1.5)
    tooth_m = make_mat("TRexTooth", (0.96, 0.96, 0.96))

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.active_object
    root.name = "Creature_TRex"
    root.rotation_euler.z = math.radians(yaw_deg)

    # Kaki besar
    add_box("TRexLegL", (-0.65, 0, 0.8), (0.65, 0.8, 1.6), skin, parent=root)
    add_box("TRexLegR", (0.65, 0, 0.8), (0.65, 0.8, 1.6), skin, parent=root)
    # Badan + Perut + Ekor
    add_box("TRexBody", (0, 0.3, 2.2), (1.7, 2.2, 1.8), skin, rot=(0.25, 0, 0), parent=root)
    add_box("TRexBelly", (0, -0.7, 2.0), (1.2, 0.25, 1.4), belly, rot=(0.25, 0, 0), parent=root)
    add_box("TRexTail", (0, 2.1, 1.8), (0.85, 2.4, 0.85), skin, rot=(-0.2, 0, 0), parent=root)
    # Tangan mungil
    add_box("TRexArmL", (-0.9, -0.8, 2.2), (0.25, 0.65, 0.25), skin, parent=root)
    add_box("TRexArmR", (0.9, -0.8, 2.2), (0.25, 0.65, 0.25), skin, parent=root)
    # Kepala + Rahang menganga + Gigi + Mata
    add_box("TRexHeadUpper", (0, -1.2, 3.65), (1.45, 2.0, 0.85), skin, parent=root)
    add_box("TRexJawLower", (0, -1.15, 2.95), (1.25, 1.75, 0.42), skin, rot=(0.22, 0, 0), parent=root)
    add_box("TRexEyeL", (-0.74, -1.0, 3.85), (0.10, 0.30, 0.30), eye_m, parent=root)
    add_box("TRexEyeR", (0.74, -1.0, 3.85), (0.10, 0.30, 0.30), eye_m, parent=root)
    for tx in [-0.45, 0.0, 0.45]:
        add_box(f"Tooth_{tx}", (tx, -2.05, 3.22), (0.16, 0.16, 0.25), tooth_m, parent=root)
    return root


def build_shadow_monster(loc=(0.0, 4.0, 0.0), shattered=False):
    """Monster bayangan hitam raksasa dengan mata merah menyala."""
    dark_m = make_mat("ShadowBody", (0.04, 0.03, 0.06), roughness=0.95)
    eye_red = make_mat("ShadowEye", (1.0, 0.08, 0.08), emission_strength=6.0)
    aura_p = make_mat("ShadowAura", (0.45, 0.05, 0.65), emission_strength=2.5)

    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.active_object
    root.name = "Creature_ShadowMonster"

    if shattered:
        # Pecah berkeping-keping kena serangan anti-materi
        for i in range(8):
            ang = i * (math.pi / 4.0)
            add_box(
                f"Shatter_{i}",
                (math.cos(ang) * 2.2, math.sin(ang) * 1.2, 1.5 + (i % 3) * 0.9),
                (0.6, 0.6, 0.6),
                dark_m if i % 2 == 0 else aura_p,
                rot=(ang, ang * 0.5, 0),
                parent=root,
            )
        return root

    add_box("ShadowTorso", (0, 0, 2.3), (2.4, 1.5, 3.2), dark_m, parent=root)
    add_box("ShadowHead", (0, -0.1, 4.3), (1.8, 1.5, 1.5), dark_m, parent=root)
    add_box("ShadowHornL", (-1.1, -0.1, 5.1), (0.45, 0.45, 1.2), dark_m, rot=(0, -0.35, 0), parent=root)
    add_box("ShadowHornR", (1.1, -0.1, 5.1), (0.45, 0.45, 1.2), dark_m, rot=(0, 0.35, 0), parent=root)
    add_box("ShadowArmL", (-1.8, -0.5, 2.6), (0.7, 1.6, 0.7), dark_m, rot=(0.4, 0, 0), parent=root)
    add_box("ShadowArmR", (1.8, -0.5, 2.6), (0.7, 1.6, 0.7), dark_m, rot=(0.4, 0, 0), parent=root)
    add_box("ShadowEyeL", (-0.42, -0.88, 4.4), (0.38, 0.12, 0.24), eye_red, parent=root)
    add_box("ShadowEyeR", (0.42, -0.88, 4.4), (0.38, 0.12, 0.24), eye_red, parent=root)
    return root


def build_angry_dog(loc=(-0.9, 1.8, 0.0)):
    """Anjing kotak coklat galak mengejar dari belakang."""
    fur = make_mat("DogFur", (0.58, 0.34, 0.16))
    nose = make_mat("DogNose", (0.08, 0.08, 0.08))
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    root = bpy.context.active_object
    root.name = "Creature_Dog"
    add_box("DogBody", (0, 0, 0.45), (0.5, 0.9, 0.45), fur, parent=root)
    add_box("DogHead", (0, -0.55, 0.72), (0.48, 0.48, 0.45), fur, parent=root)
    add_box("DogSnout", (0, -0.82, 0.65), (0.28, 0.22, 0.20), nose, parent=root)
    add_box("DogTail", (0, 0.55, 0.70), (0.12, 0.12, 0.35), fur, rot=(0.5, 0, 0), parent=root)
    return root


def build_floating_blue_elephant(loc=(1.4, -0.4, 2.0)):
    """Gajah biru kotak melayang untuk hook adegan 1 Dunia Bohong."""
    blue = make_mat("BlueEle", (0.22, 0.58, 0.95))
    ear = make_mat("BlueEar", (0.45, 0.75, 0.98))
    add_box("EleBody", loc, (0.95, 1.15, 0.85), blue)
    add_box("EleHead", (loc[0], loc[1] - 0.65, loc[2] + 0.2), (0.72, 0.65, 0.68), blue)
    add_box("EleTrunk", (loc[0], loc[1] - 1.1, loc[2] - 0.05), (0.22, 0.48, 0.22), blue)
    add_box("EleEarL", (loc[0] - 0.5, loc[1] - 0.5, loc[2] + 0.25), (0.15, 0.45, 0.55), ear)
    add_box("EleEarR", (loc[0] + 0.5, loc[1] - 0.5, loc[2] + 0.25), (0.15, 0.45, 0.55), ear)


def build_prop(prop_name, loc=None):
    """Membangun properti cerita spesifik."""
    if prop_name == "mirror":
        frame_m = make_mat("MirrorFrame", (0.35, 0.22, 0.12))
        glass_m = make_mat("MirrorGlass", (0.72, 0.88, 0.96), roughness=0.1, emission_strength=0.35)
        pos = loc or (-1.6, 1.5, 1.3)
        add_box("MirrorFrame", pos, (1.3, 0.14, 1.9), frame_m, rot=(0, 0, math.radians(-25)))
        add_box("MirrorGlass", (pos[0] + 0.04, pos[1] - 0.06, pos[2]), (1.05, 0.10, 1.65), glass_m, rot=(0, 0, math.radians(-25)))

    elif prop_name == "red_car":
        car_r = make_mat("CarRed", (0.85, 0.12, 0.12))
        car_w = make_mat("CarGlass", (0.60, 0.85, 0.95))
        tire_m = make_mat("CarTire", (0.08, 0.08, 0.09))
        cx, cy = loc[0], loc[1] if loc else (0.2, 2.2)
        add_box("CarBody", (cx, cy, 0.55), (3.0, 1.5, 0.65), car_r)
        add_box("CarCabin", (cx, cy, 1.08), (1.7, 1.35, 0.55), car_w)
        for wx, wy in [(-0.95, -0.78), (0.95, -0.78), (-0.95, 0.78), (0.95, 0.78)]:
            add_box(f"Wheel_{wx}_{wy}", (cx + wx, cy + wy, 0.25), (0.45, 0.2, 0.45), tire_m)

    elif prop_name in ("security_door", "security_door_open"):
        is_open = prop_name == "security_door_open"
        steel = make_mat("BlastSteel", (0.32, 0.35, 0.40))
        scr_mat = make_mat(
            "ScannerScreen",
            (0.10, 0.95, 0.30) if is_open else (0.98, 0.15, 0.15),
            emission_strength=4.5,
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
        alarm_m = make_mat("AlarmRed", (1.0, 0.08, 0.08), emission_strength=6.0)
        add_box("AlarmBulb", (0, 3.8, 3.8), (0.6, 0.4, 0.35), alarm_m)

    elif prop_name == "lightbulb":
        bulb_m = make_mat("IdeaBulb", (1.0, 0.92, 0.22), emission_strength=6.0)
        add_box("IdeaBulb", (0, 0, 2.35), (0.35, 0.35, 0.40), bulb_m)

    elif prop_name == "toast_plate":
        plate_m = make_mat("Plate", (0.95, 0.95, 0.95))
        toast_m = make_mat("Toast", (0.85, 0.62, 0.28))
        add_box("Plate", (1.1, 1.1, 0.84), (0.45, 0.45, 0.06), plate_m)
        add_box("Toast", (1.1, 1.1, 0.90), (0.28, 0.28, 0.06), toast_m)

    elif prop_name == "explosion_sparks":
        gold = make_mat("SparkGold", (1.0, 0.85, 0.18), emission_strength=5.0)
        cyan = make_mat("SparkCyan", (0.18, 0.92, 1.0), emission_strength=5.0)
        for i in range(10):
            ang = i * (2 * math.pi / 10)
            rad = 1.6 + (i % 3) * 0.7
            add_box(
                f"Spark_{i}",
                (math.cos(ang) * rad, math.sin(ang) * 0.8 + 0.5, 1.2 + (i % 4) * 0.65),
                (0.24, 0.24, 0.24),
                gold if i % 2 == 0 else cyan,
                rot=(ang, ang, 0),
            )


def attach_head_badge(rig_root, badge_type, text_value=None):
    """Menempelkan cincin aura atau teks angka 3D melayang di atas kepala karakter."""
    if not badge_type or badge_type == "none":
        return

    if badge_type.startswith("aura_"):
        color_map = {
            "aura_blue": (0.18, 0.62, 1.0),
            "aura_gold": (1.0, 0.82, 0.12),
            "aura_orange": (1.0, 0.42, 0.08),
            "aura_black_gold": (0.95, 0.78, 0.10),
        }
        col = color_map.get(badge_type, (1.0, 0.85, 0.15))
        halo_mat = make_mat(f"HaloMat_{badge_type}", col, emission_strength=4.5)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.48,
            minor_radius=0.07,
            location=(rig_root.location.x, rig_root.location.y, rig_root.location.z + 2.25),
        )
        halo = bpy.context.active_object
        halo.data.materials.append(halo_mat)
        if badge_type == "aura_black_gold":
            dark_ring = make_mat("AntiMatterDark", (0.05, 0.02, 0.12), emission_strength=2.0)
            add_box(
                "AntiMatterBurst",
                (rig_root.location.x, rig_root.location.y + 0.2, rig_root.location.z + 1.2),
                (2.1, 0.12, 2.1),
                dark_ring,
                rot=(0, math.radians(45), 0),
            )

    elif badge_type.startswith("num_") and text_value:
        col = (0.12, 0.95, 0.35) if "green" in badge_type else (1.0, 0.15, 0.15)
        txt_mat = make_mat(f"NumMat_{text_value}", col, emission_strength=4.5)
        bpy.ops.object.text_add(
            location=(rig_root.location.x, rig_root.location.y, rig_root.location.z + 2.15),
            rotation=(math.radians(90.0), 0.0, 0.0),
        )
        txt = bpy.context.active_object
        txt.data.body = str(text_value)
        txt.data.align_x = "CENTER"
        txt.data.extrude = 0.05
        txt.data.size = 0.55
        txt.data.materials.append(txt_mat)


# ============================================================
# 3. 14 CHARACTER ANIMATION ACTIONS (Ekspresif Gaya Dikotaku)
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
    """Animasikan root + Kepala + TanganKiri/Kanan + KakiKiri/Kanan."""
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
        arm_l_ry, arm_r_ry = 0.0, 0.0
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
            arm_l_ry = -0.40
            arm_r_ry = 0.40
            head_rx = -0.22

        elif action_name in ("talking", "talking_gesture"):
            phase = sec * 5.5
            dz = abs(math.sin(phase * 0.7)) * 0.03
            head_rx = math.sin(phase * 1.4) * 0.14
            head_rz = math.sin(phase * 0.8) * 0.18
            arm_l_rx = -0.55 + math.sin(phase) * 0.35
            arm_r_rx = -0.65 + math.cos(phase) * 0.35
            arm_l_ry = -0.18

        elif action_name == "phone_call":
            phase = sec * 4.0
            dz = math.sin(phase * 0.6) * 0.03
            head_rz = math.sin(phase) * 0.15
            arm_r_rx = -1.85  # Tangan kanan terangkat memegang telepon ke telinga
            arm_r_ry = -0.35
            arm_l_rx = -0.3 + math.sin(phase) * 0.2

        elif action_name == "peek_window":
            phase = sec * 3.0
            dy = -0.4 * min(1.0, t * 2.0)
            root_rx = 0.20 * min(1.0, t * 2.0)
            head_rx = -0.15
            head_rz = math.sin(phase) * 0.25
            arm_l_rx = -0.7
            arm_r_rx = -0.7

        elif action_name in ("sit_desk", "sit_gloomy", "sitting"):
            dz = -0.32
            leg_l_rx = -1.25  # Kaki menekuk duduk ke depan
            leg_r_rx = -1.25
            if action_name == "sit_gloomy":
                head_rx = 0.32
                arm_l_rx = -0.2
                arm_r_rx = -0.2
            else:
                phase = sec * 2.5
                head_rz = math.sin(phase) * 0.30
                arm_l_rx = -0.5
                arm_r_rx = -0.5

        elif action_name == "point_shout":
            phase = sec * 7.0
            dz = abs(math.sin(phase * 0.5)) * 0.06
            head_rx = -0.25  # Dongak teriak ke atas
            arm_r_rx = -1.75  # Nunjuk ke atas/depan!
            arm_l_rx = -0.9 + math.sin(phase) * 0.2

        elif action_name == "think_bulb":
            phase = sec * 2.5
            head_rz = 0.15 + math.sin(phase) * 0.10
            arm_r_rx = -1.55
            arm_r_ry = -0.42  # Tangan mikir dekat dagu
            arm_l_rx = -0.25

        elif action_name in ("heroic_charge", "heroic_pose"):
            phase = sec * 3.5
            dz = 0.25 + math.sin(phase) * 0.10
            root_rx = -0.08
            arm_l_rx = -0.65
            arm_r_rx = -0.65
            arm_l_ry = -0.60
            arm_r_ry = 0.60
            head_rx = -0.18

        elif action_name in ("cower_fear", "bullied_sad"):
            phase = sec * 14.0
            dz = -0.18 + math.sin(phase) * 0.02
            root_rx = 0.22
            head_rx = 0.30
            head_rz = math.sin(phase * 0.5) * 0.08
            arm_l_rx = -1.1
            arm_r_rx = -1.1
            arm_l_ry = 0.30
            arm_r_ry = -0.30

        elif action_name == "shrug_awkward":
            phase = sec * 3.0
            arm_l_rx = -0.75
            arm_r_rx = -0.75
            arm_l_ry = -0.65 - abs(math.sin(phase)) * 0.20
            arm_r_ry = 0.65 + abs(math.sin(phase)) * 0.20
            head_rz = math.sin(phase) * 0.22

        elif action_name == "laugh_point":
            phase = sec * 8.0
            dz = abs(math.sin(phase)) * 0.08
            root_rx = -0.12
            arm_r_rx = -1.35  # Nunjuk sambil ngetawain!
            head_rx = -0.15 + math.sin(phase) * 0.1

        elif action_name == "flee":
            phase = sec * 12.0
            dy = t * 4.5  # Lari kabur ke belakang menjauh dari bahaya!
            dz = abs(math.sin(phase)) * 0.16
            leg_l_rx = math.sin(phase) * 0.90
            leg_r_rx = -math.sin(phase) * 0.90
            arm_l_rx = -1.8 + math.sin(phase) * 0.4
            arm_r_rx = -1.8 - math.sin(phase) * 0.4

        elif action_name == "celebrate":
            phase = sec * 8.0
            dz = abs(math.sin(phase)) * 0.34
            arm_l_rx = -2.35 + math.sin(phase) * 0.22
            arm_r_rx = -2.35 - math.sin(phase) * 0.22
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
            head_rx = -0.12 if action_name == "idle_confused" else 0.0
            arm_r_rx = -1.55 if action_name == "idle_confused" else math.sin(phase) * 0.06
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
# 4. 8 CINEMATIC CAMERA SHOTS
# ============================================================
def setup_and_animate_camera(scene, shot_type, frames, target_loc=(0.0, 0.2, 1.1)):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=target_loc)
    cam_target = bpy.context.active_object
    cam_target.name = "CameraTarget"

    bpy.ops.object.camera_add(location=(0.0, -5.0, 1.7))
    cam = bpy.context.active_object
    cam.name = "MainCamera"
    scene.camera = cam
    cam.data.lens = 42
    cam.data.sensor_width = 36

    track = cam.constraints.new(type="TRACK_TO")
    track.target = cam_target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    if frames <= 1:
        cam.location = (0.0, -5.5, 1.7)
        return

    is_giant = target_loc[2] > 1.5

    if shot_type == "closeup_face":
        cam_target.location = (0.0, 0.0, 1.42)
        cam.data.lens = 52
        cam.location = (0.2, -3.3, 1.65)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (-0.1, -2.7, 1.55)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "wide_establishing":
        cam_target.location = (0.0, 2.0, 2.2) if is_giant else (0.0, 1.5, 1.35)
        cam.data.lens = 32 if is_giant else 35
        cam.location = (0.0, -9.2, 2.8) if is_giant else (0.0, -7.8, 2.6)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (0.7, -8.2, 2.5) if is_giant else (0.6, -6.8, 2.2)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "two_shot_dialogue":
        cam_target.location = (0.2, 1.5, 2.0) if is_giant else (0.0, 0.6, 1.15)
        cam.data.lens = 34 if is_giant else 42
        cam.location = (-2.2, -7.4, 2.0) if is_giant else (-1.8, -5.2, 1.75)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (1.6, -7.0, 1.9) if is_giant else (1.5, -5.0, 1.70)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "low_angle_epic":
        cam_target.location = (0.0, 2.0, 2.5) if is_giant else (0.0, 1.0, 1.85)
        cam.data.lens = 34 if is_giant else 36
        cam.location = (-0.9, -6.8, 0.60) if is_giant else (-0.8, -5.2, 0.55)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (0.7, -5.8, 0.70) if is_giant else (0.6, -4.4, 0.65)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "over_shoulder":
        cam_target.location = (0.0, 3.0, 2.1 if is_giant else 1.65)
        cam.data.lens = 36
        cam.location = (1.55, -2.9, 1.85)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (1.20, -2.3, 1.75)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "side_tracking":
        cam.data.lens = 42
        cam_target.location = (0.0, 1.0, 1.05)
        cam_target.keyframe_insert(data_path="location", frame=1)
        cam_target.location = (0.0, -1.0, 1.05)
        cam_target.keyframe_insert(data_path="location", frame=frames)
        cam.location = (-3.6, 0.8, 1.6)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (-3.6, -1.6, 1.6)
        cam.keyframe_insert(data_path="location", frame=frames)

    elif shot_type == "dramatic_orbit":
        cam_target.location = (0.0, 1.2, 1.8) if is_giant else (0.0, 0.2, 1.30)
        cam.data.lens = 36 if is_giant else 40
        step = max(1, frames // 12)
        for f in range(1, frames + 1, step):
            angle = (f / frames) * math.radians(50) - math.radians(25)
            radius = 6.8 if is_giant else 5.2
            cam.location = (math.sin(angle) * radius, -math.cos(angle) * radius, 1.9)
            cam.keyframe_insert(data_path="location", frame=f)

    else:  # medium_front
        cam_target.location = (0.0, 1.4, 2.0) if is_giant else (0.0, 0.2, 1.15)
        cam.data.lens = 35 if is_giant else 42
        cam.location = (0.0, -7.2, 2.0) if is_giant else (0.0, -5.6, 1.85)
        cam.keyframe_insert(data_path="location", frame=1)
        cam.location = (0.0, -5.8, 1.8) if is_giant else (0.0, -4.3, 1.55)
        cam.keyframe_insert(data_path="location", frame=frames)
