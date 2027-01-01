# -*- coding: utf-8 -*-
"""
Main Scene Orchestrator for 04_量子超算核心舱 (Quantum Supercomputing Core Pod)
Blender 4.5 LTS | Cycles OptiX 4K (3840x2160) | Zero Global Haze Cleanroom Clarity
"""
import os
import sys
sys.dont_write_bytecode = True
import math
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import render_utils as ru
import tech_mats as tm
import quantum_core as qc
import vault_hall as vh

SCENE_ROOT = os.path.dirname(SCRIPT_DIR)
WORK_DIR = os.path.join(SCENE_ROOT, "中间产物")
FINAL_DIR = os.path.join(SCENE_ROOT, "最终产物")


def _add_area_light(name, col, loc, target, energy, color=(1.0, 1.0, 1.0), shape='RECTANGLE', size=2.0, size_y=1.0, spread=math.pi):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy = energy
    ld.color = color
    ld.shape = shape
    ld.size = size
    if shape in ('RECTANGLE', 'ELLIPSE'):
        ld.size_y = size_y
    if hasattr(ld, "spread"):
        ld.spread = spread
    ob = bpy.data.objects.new(name, ld)
    ob.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    ob.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(ob)
    return ob


def _add_point_light(name, col, loc, energy, color=(1.0, 1.0, 1.0), radius=0.35):
    ld = bpy.data.lights.new(name, type='POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = Vector(loc)
    col.objects.link(ob)
    return ob


def setup_cleanroom_lighting():
    """Class-100 Cleanroom Cinema Lighting (High-Contrast Sculpted Sci-Fi Masterpiece):
    - Deep obsidian cleanroom slate world (zero atmospheric fog, deep dark reflections so 24K gold gleams richly!)
    - Controlled 5800K overhead softboxes + warm-gold / cool-cyan anisotropic grazing strips for 24K gold cold plates
    - Sub-zero cryo-pit cyan uplight + dedicated QPU macro key + optical interferometer bench studio key
    """
    sc = bpy.context.scene
    world = bpy.data.worlds.new("World_Cleanroom_Vault")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.005, 0.008, 0.014, 1.0)
    bg.inputs['Strength'].default_value = 0.20
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    sc.world = world

    col_lgt = tm.get_or_create_collection("03_Cleanroom_Studio_Lighting")

    # 1. Overhead 5800K Ring Softbox Array (6 sculpted softboxes around R=4.6m, Z=10.4m - zero blown-out bell!)
    for k in range(6):
        ang = k * 2.0 * math.pi / 6.0 + 0.25
        lx, ly = 4.6 * math.cos(ang), 4.6 * math.sin(ang)
        ob_k = _add_area_light(
            f"Key_Ring_Softbox_5800K_{k}",
            col_lgt,
            loc=(lx, ly, 10.4),
            target=(0.0, 0.0, 3.6),
            energy=260.0,
            color=(0.95, 0.97, 1.00),
            shape='RECTANGLE',
            size=3.0,
            size_y=1.1,
            spread=math.radians(105.0),
        )
        ob_k.visible_transmission = False

    # 2. Hero Golden Core Anisotropic Specular Sculpting Strips (broad, non-clipping warm champagne-amber 24K gold sheen!)
    for l_name, l_loc, l_tgt, l_eng, l_col, l_sx, l_sy in (
        ("Hero_Gold_Key_Left",  (-4.8, -5.0, 4.7), (0.0, 0.0, 3.4), 340.0, (1.00, 0.89, 0.70), 2.2, 5.4),
        ("Hero_Gold_Rim_Right", ( 4.9, -2.9, 4.3), (0.0, 0.0, 3.1), 240.0, (0.78, 0.92, 1.00), 1.8, 5.0),
        ("Hero_Gold_BackRim",   (-1.0,  5.1, 4.6), (0.0, 0.0, 3.3), 240.0, (0.70, 0.88, 1.00), 2.4, 4.8),
    ):
        ob_g = _add_area_light(
            l_name, col_lgt, loc=l_loc, target=l_tgt, energy=l_eng, color=l_col,
            shape='RECTANGLE', size=l_sx, size_y=l_sy, spread=math.radians(105.0),
        )
        ob_g.visible_transmission = False

    # 3. Cryogenic Sunken Pit Cyan Uplight (rich cryo-cyan glow on bottom Sapphire QPU & gold undersides, no white clip!)
    ob_pit = _add_area_light(
        "CryoPit_Cyan_Core_Uplight",
        col_lgt,
        loc=(0.0, 0.0, -1.05),
        target=(0.0, 0.0, 3.8),
        energy=195.0,
        color=(0.04, 0.76, 1.00),
        shape='DISK',
        size=3.0,
        spread=math.radians(115.0),
    )
    ob_pit.visible_glossy = False
    ob_pit.visible_transmission = False

    # Dedicated QPU & Lower Gold Stage Macro Sculpting Key so Sapphire QPU & 64 gold leads gleam in Closeup 01
    ob_qm = _add_area_light(
        "QPU_Macro_Gold_Key",
        col_lgt,
        loc=(-1.75, -2.55, 1.78),
        target=(0.0, 0.0, 1.46),
        energy=75.0,
        color=(1.00, 0.92, 0.76),
        shape='RECTANGLE',
        size=1.15,
        size_y=1.20,
        spread=math.radians(95.0),
    )
    ob_qm.visible_transmission = False
    _add_point_light("QPU_Sapphire_Rim_Fill", col_lgt, loc=(0.95, -1.75, 1.32), energy=28.0, color=(0.45, 0.85, 1.00), radius=0.35)

    # 4. Outer Vault Hall & 3-Tier Server Rack Architectural Grazing Wash (diffuse-only fill so zero white glare blocks!)
    for k in range(8):
        ang = k * 2.0 * math.pi / 8.0
        lx, ly = 10.8 * math.cos(ang), 10.8 * math.sin(ang)
        tx, ty = 15.4 * math.cos(ang), 15.4 * math.sin(ang)
        ob_w = _add_area_light(
            f"Vault_Gallery_Wash_{k}",
            col_lgt,
            loc=(lx, ly, 11.4),
            target=(tx, ty, 4.2),
            energy=240.0,
            color=(0.82, 0.91, 1.00),
            shape='RECTANGLE',
            size=3.0,
            size_y=1.3,
            spread=math.radians(110.0),
        )
        ob_w.visible_glossy = False
        ob_w.visible_transmission = False

    # 5. Optical Interferometer Bench Studio Fill (soft off-axis key without white hot-spot on black laser box or prisms!)
    ob_opt = _add_area_light(
        "Optical_Bench_Key_332",
        col_lgt,
        loc=(4.55, -4.35, 2.55),
        target=(5.15, -2.70, 1.09),
        energy=85.0,
        color=(0.94, 0.97, 1.00),
        shape='RECTANGLE',
        size=1.85,
        size_y=1.25,
        spread=math.radians(100.0),
    )
    ob_opt.visible_transmission = False

    # Overhead 6-Axis Robotic Arm Rim Accent (at 24 deg, R=5.45m -> (4.98, 2.22, 4.2..7.5))
    ob_rob = _add_area_light(
        "Robotic_Arm_Rim_24",
        col_lgt,
        loc=(6.8, -0.4, 6.4),
        target=(4.3, 1.9, 5.1),
        energy=145.0,
        color=(0.85, 0.94, 1.00),
        shape='RECTANGLE',
        size=1.6,
        size_y=2.4,
        spread=math.radians(95.0),
    )
    ob_rob.visible_transmission = False
    return col_lgt


def setup_cameras():
    """Three 4K UHD (3840x2160) cinema cameras with deep crisp f-stops for knife-edge 4K optical clarity."""
    # 1. Panorama Wide Architectural Hero Shot (20.5mm wide lens, f/11.0):
    #    Unobstructed front-left view (-97.7°) showcasing the 6-stage 24K gold dilution core, iridescent AR quartz
    #    flanking panels, glowing cyan cryo-pit, radial glass bridges, laser interferometer tables firing cyan beams,
    #    telescoping 6-axis gantry robots, and 3-tier circular matrix of 90 Micro-LED liquid-cooled server racks!
    cam_pano = ru.make_camera(
        name="Cam_00_Panorama_4K",
        loc=(-1.65, -12.15, 3.18),
        target=(0.0, 0.35, 4.05),
        lens=20.5,
        fstop=11.0,
        focus_point=(0.0, -0.50, 3.90),
    )

    # 2. Closeup 01: Macro Hard-Surface 24K Gold Dilution Core, Coax U-Loops, Gold SMA Nuts & Bottom Sapphire QPU!
    #    Frames 3 cascading 24K gold CNC cold plates (Still 800mK, 100mK, 15mK Mixing Chamber), helical copper coils,
    #    cryo-circulators, hundreds of U-bent coax waveguides, AND the glowing Blue Sapphire QPU head in the lower third!
    cam_core = ru.make_camera(
        name="Cam_01_Golden_Dilution_Core_4K",
        loc=(-0.86, -3.55, 2.22),
        target=(0.02, 0.0, 2.10),
        lens=31.0,
        fstop=8.0,
        focus_point=(0.0, -0.62, 1.98),
    )

    # 3. Closeup 02: Foreground Mach-Zehnder Laser Optical Interferometer Bench (332°: x=5.165, y=-2.746, z=1.09)
    #    with 8 gold-micrometer mirror mounts, 4 thin-film beamsplitter prisms & twin cyan laser beams -> diagonally
    #    across tempered-glass bridge (0°), telescoping 6-axis robotic arm (24°), and 3-tier Micro-LED server matrix!
    #    25mm @ f/13 hyperfocal focus keeps foreground prisms/heatsinks (1.88m) AND 18m server LEDs 100% tack-sharp!
    cam_matrix = ru.make_camera(
        name="Cam_02_Optical_Server_Matrix_4K",
        loc=(6.42, -4.82, 1.68),
        target=(3.45, 4.80, 2.38),
        lens=24.5,
        fstop=13.0,
        focus_point=(5.05, -2.25, 1.25),
    )

    return {
        "量子超算核心舱_全景_4K": cam_pano,
        "量子超算核心舱_特写01_黄金稀释制冷芯_4K": cam_core,
        "量子超算核心舱_特写02_环形算力矩阵_4K": cam_matrix,
    }


def main():
    ru.reset_scene()

    # Exact required 4K Cycles & Crisp Compositor parameters
    ru.setup_4k_cycles(
        width=3840,
        height=2160,
        samples=288,
        adaptive_threshold=0.010,
        look='AgX - Medium High Contrast',
        exposure=-0.22,
        max_bounces=10,
        volume_bounces=1,
        filter_size=1.16,
    )
    ru.setup_crisp_compositor(
        bloom_strength=0.10,
        bloom_threshold=2.2,
        sharpen=0.18,
        vignette=0.12,
    )

    mats = tm.build_material_library()
    qc.build_quantum_core(mats)
    vh.build_vault_hall(mats)
    setup_cleanroom_lighting()
    cameras = setup_cameras()

    ru.run_pipeline(
        scene_title="04_量子超算核心舱",
        final_dir=FINAL_DIR,
        work_dir=WORK_DIR,
        blend_filename="量子超算核心舱.blend",
        cameras_dict=cameras,
        default_res=(3840, 2160),
        default_samples=288,
        extra_metadata={
            "cleanroom_zero_haze": True,
            "cryo_stages": ["300K", "50K", "4K", "Still_800mK", "ColdPlate_100mK", "Mixing_15mK", "Sapphire_QPU"],
            "server_racks_count": 90,
            "optical_interferometer_benches": 4,
            "robotic_arms": 3,
        },
    )


if __name__ == "__main__":
    main()
