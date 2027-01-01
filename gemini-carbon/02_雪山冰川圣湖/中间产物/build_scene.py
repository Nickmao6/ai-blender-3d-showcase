# -*- coding: utf-8 -*-
"""
Master Scene Builder for 02_雪山冰川圣湖 (Blender 4.5 LTS)
Alpenglow Golden Sunrise + Emerald Glacial Lake + Snow-Capped Granite Peaks + Spruce Forest + Log Boathouse.
"""
import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.dirname(WORK_DIR)
FINAL_DIR = os.path.join(SCENE_ROOT, "最终产物")
if WORK_DIR not in sys.path:
    sys.path.insert(0, WORK_DIR)

import render_utils as ru
from terrain_mats import build_materials
from alpine_terrain import build_alpine_terrain_meshes, eval_terrain_height
from cabin_forest import build_boathouse_and_pier, populate_forest_and_shoreline


def _make_subcol(parent, name):
    col = bpy.data.collections.new(name)
    parent.children.link(col)
    return col


def setup_alpenglow_world_and_lighting(col_fx, mats):
    """Configure crisp Nishita dawn blue sky + low-elevation Raking Golden-Pink Alpenglow Sun + bounded lake mist."""
    sc = bpy.context.scene
    world = bpy.data.worlds.new("World_AlpineAlpenglow")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    nodes, links = nt.nodes, nt.links

    out = nodes.new("ShaderNodeOutputWorld")

    sky = nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(2.0)
    sky.sun_rotation = math.radians(108.0)
    sky.altitude = 2600.0
    sky.air_density = 1.05
    sky.dust_density = 0.50
    sky.ozone_density = 2.85

    sky_tint = nodes.new("ShaderNodeMix")
    sky_tint.data_type = 'RGBA'
    sky_tint.blend_type = 'MULTIPLY'
    sky_tint.inputs["Factor"].default_value = 1.0
    sky_tint.inputs["B"].default_value = (0.78, 0.88, 1.14, 1.0)
    links.new(sky.outputs["Color"], sky_tint.inputs["A"])

    # Split Camera/Reflection sky dome (luminous deep cobalt 0.55) vs Diffuse bounce (0.30)
    # so shadow spruce slopes & foreground jetty stay crisp and transparent while snow peaks blaze in molten gold!
    lp = nodes.new("ShaderNodeLightPath")
    vis_max = nodes.new("ShaderNodeMath")
    vis_max.operation = 'MAXIMUM'
    links.new(lp.outputs["Is Camera Ray"], vis_max.inputs[0])
    links.new(lp.outputs["Is Glossy Ray"], vis_max.inputs[1])

    bg_cam = nodes.new("ShaderNodeBackground")
    bg_cam.inputs["Strength"].default_value = 0.55
    links.new(sky_tint.outputs["Result"], bg_cam.inputs["Color"])

    bg_diff = nodes.new("ShaderNodeBackground")
    bg_diff.inputs["Strength"].default_value = 0.30
    links.new(sky_tint.outputs["Result"], bg_diff.inputs["Color"])

    mix_bg = nodes.new("ShaderNodeMixShader")
    links.new(vis_max.outputs["Value"], mix_bg.inputs["Fac"])
    links.new(bg_diff.outputs["Background"], mix_bg.inputs[1])
    links.new(bg_cam.outputs["Background"], mix_bg.inputs[2])
    links.new(mix_bg.outputs["Shader"], out.inputs["Surface"])

    # Raking Fiery Molten-Gold / Amber-Orange Alpenglow Sunrise Light ("日照金山")
    # Calibrated below AgX's highlight-desaturation knee so sunlit snow blazes in rich golden-amber
    # while valley shadows stay deep sapphire blue and clipped_white_pct stays < 0.5%!
    sun_data = bpy.data.lights.new("Sun_Alpenglow_Dawn", type='SUN')
    sun_data.energy = 5.2
    sun_data.color = (1.0, 0.35, 0.07)  # Deep fiery sunrise amber-gold -> vivid molten gold on snow under AgX!
    sun_data.angle = math.radians(0.65)
    sun_obj = bpy.data.objects.new("Sun_Alpenglow_Dawn", sun_data)
    sun_dir = Vector((-0.88, 0.44, -0.145)).normalized()  # ~8.3 deg dawn elevation raking across South/East faces
    sun_obj.rotation_euler = sun_dir.to_track_quat('-Z', 'Y').to_euler()
    col_fx.objects.link(sun_obj)

    # Strictly Bounded Low-Lying Lake Morning Mist Box (Anti-Haze Rule!)
    # Z strictly between 0.02m and 4.4m above lake water, Y in [+42m, +208m] (> 45m away from main cameras!).
    # Never touches or dulls the razor-sharp 246m granite snow peaks!
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * 215.0
        v.co.y = 125.0 + v.co.y * 166.0  # Y from +42m to +208m
        v.co.z = 0.02 if v.co.z < 0 else 4.40
    me_m = bpy.data.meshes.new("Lake_Morning_Mist_Mesh")
    bm.to_mesh(me_m)
    bm.free()
    me_m.materials.append(mats["morning_mist"])
    ob_m = bpy.data.objects.new("Lake_Morning_Mist_Box", me_m)
    col_fx.objects.link(ob_m)


def setup_cameras(cabin_info):
    """Create the 3 required 4K cinema landscape cameras with exact framing & crisp f-stops."""
    cams = {}

    # 1. Hero 4K Panorama: Foreground snowy pebble beach & shallow crystal-clear underwater cobbles,
    # weathered jetty & complete moored wooden rowboat (lower right), emerald glacial lake mirroring the golden peaks,
    # warm-lit A-frame log boathouse on left peninsula, snow-dusted spruce slopes, and towering golden-rose alpenglow massif!
    fg_x, fg_y = 0.5, -75.8
    fg_z = eval_terrain_height(fg_x, fg_y)
    cams["雪山冰川圣湖_全景_4K"] = ru.make_camera(
        name="Cam_01_Panorama_4K",
        loc=(fg_x, fg_y, max(2.15, fg_z + 1.65)),
        target=(-1.5, 255.0, 46.5),
        lens=24.0,
        fstop=9.0,
        focus_point=(-8.0, 42.0, 8.0),
    )

    # 2. Close-up 01 (4K): Lakeside A-frame Log Boathouse joinery, snow-covered shingle roof & eave icicles,
    # 3D stacked-stone chimney, weathered pier planks, hemp ropes, glowing vintage storm lantern (fully framed on right!),
    # moored clinker rowboat & oars, and foreground shallow underwater cobble shoal!
    c1_x, c1_y = -9.6, -16.6
    c1_z = max(2.05, eval_terrain_height(c1_x, c1_y) + 1.95)
    cams["雪山冰川圣湖_特写01_木屋栈桥_4K"] = ru.make_camera(
        name="Cam_02_CabinPier_4K",
        loc=(c1_x, c1_y, c1_z),
        target=(-22.4, 3.6, 2.15),
        lens=30.0,
        fstop=6.3,
        focus_point=(-19.2, 0.5, 1.45),
    )

    # 3. Close-up 02 (4K): Telephoto compression across the open misty lake framing the entire Golden Horn Summit
    # & flanking spires (with deep cobalt dawn sky above!), razor-sharp granite cliffs & cirque snowfields,
    # dense snow-laden alpine spruce forest sea at the mountain foot, and golden morning mist over the emerald lake reflection!
    cams["雪山冰川圣湖_特写02_日照金山_4K"] = ru.make_camera(
        name="Cam_03_AlpenglowPeak_4K",
        loc=(16.5, -72.0, 6.0),
        target=(13.0, 475.0, 114.0),
        lens=40.0,
        fstop=8.0,
        focus_point=(13.0, 455.0, 120.0),
    )

    return cams


def main():
    sc = ru.reset_scene()

    ru.setup_4k_cycles(
        width=3840,
        height=2160,
        samples=256,
        adaptive_threshold=0.012,
        look='AgX - Punchy',
        exposure=0.32,
        max_bounces=10,
        volume_bounces=1,
        filter_size=1.20,
    )
    ru.setup_crisp_compositor(
        bloom_strength=0.12,
        bloom_threshold=1.8,
        sharpen=0.15,
        vignette=0.08,
    )

    root_col = sc.collection
    col_terrain = _make_subcol(root_col, "01_Alpine_Terrain_And_Lake")
    col_cabin = _make_subcol(root_col, "02_Boathouse_Pier_And_Boats")
    col_forest = _make_subcol(root_col, "03_Subalpine_Spruce_Forest")
    col_shore = _make_subcol(root_col, "04_Shoreline_Boulders_And_Ice")
    col_fx = _make_subcol(root_col, "05_Lighting_And_MorningMist")

    print("[02_雪山冰川圣湖] Building procedural PBR materials...", flush=True)
    mats = build_materials()

    print("[02_雪山冰川圣湖] Generating eroded alpine massif & lake basin...", flush=True)
    build_alpine_terrain_meshes(col_terrain, mats)

    print("[02_雪山冰川圣湖] Building log boathouse, piers & wooden rowboats...", flush=True)
    cabin_info = build_boathouse_and_pier(col_cabin, mats)

    print("[02_雪山冰川圣湖] Populating 850 snow-laden spruce forest & shoreline boulders/cobbles...", flush=True)
    eco_counts = populate_forest_and_shoreline(col_forest, col_shore, mats)

    print("[02_雪山冰川圣湖] Setting up Alpenglow lighting, bounded lake mist & 4K cameras...", flush=True)
    setup_alpenglow_world_and_lighting(col_fx, mats)
    cams = setup_cameras(cabin_info)

    ru.run_pipeline(
        scene_title="02_雪山冰川圣湖",
        final_dir=FINAL_DIR,
        work_dir=WORK_DIR,
        blend_filename="雪山冰川圣湖.blend",
        cameras_dict=cams,
        default_res=(3840, 2160),
        default_samples=256,
        extra_metadata={"ecosystem_counts": eco_counts},
    )


if __name__ == "__main__":
    main()
