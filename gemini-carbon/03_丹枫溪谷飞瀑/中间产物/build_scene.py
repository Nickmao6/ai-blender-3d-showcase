# -*- coding: utf-8 -*-
"""
Main 4K Scene Builder & Render Pipeline for:
03_丹枫溪谷飞瀑 (Deep Autumn Red Maple Canyon, Columnar Basalt Mossy Cliffs,
3-Tier Cascading Waterfall & Emerald Pool, Cliffside Hexagonal Double-Eave Pavilion)
Blender 4.5 LTS | Cycles OptiX 3840x2160
"""
import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import render_utils as ru
from materials import create_all_materials
from canyon_water import (
    build_canyon_terrain,
    build_basalt_cliffs,
    build_water_system,
    build_stream_stones,
)
from pavilion_trees import (
    PAV_CENTER,
    build_hexagonal_pavilion,
    build_stairs_and_lanterns,
    build_autumn_forest_and_fallen_leaves,
)

TASK_ROOT = os.path.dirname(SCRIPT_DIR)
WORK_DIR = os.path.join(TASK_ROOT, "中间产物")
FINAL_DIR = os.path.join(TASK_ROOT, "最终产物")


def _new_collection(name, parent):
    c = bpy.data.collections.new(name)
    parent.children.link(c)
    return c


def setup_golden_autumn_lighting(col):
    """
    Golden autumn late-afternoon slanted sun & Nishita azure sky:
    - ShaderNodeTexSky(sky_type='NISHITA', sun_disc=False, sun_elevation=18 deg)
    - Warm golden-amber SUN light angling diagonally across the gorge (side-backlit!)
      to ignite translucent crimson maple leaves, waterfall spray & the cliffside pavilion!
    """
    sc = bpy.context.scene
    world = bpy.data.worlds.new("World_GoldenAutumnCanyon")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.76

    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(18.5)
    sky.sun_rotation = math.radians(108.0)
    sky.air_density = 1.18
    sky.dust_density = 1.48
    sky.ozone_density = 1.32

    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Rich Golden-Hour Autumn Slanted Sun (~31 deg elevation angling over western ridge for strong warm side-backlit contrast!)
    sun_data = bpy.data.lights.new("GoldenAutumn_Sun", type='SUN')
    sun_data.color = (1.0, 0.73, 0.42)
    sun_data.energy = 5.2
    sun_data.angle = math.radians(1.15)
    sun_obj = bpy.data.objects.new("GoldenAutumn_Sun", sun_data)
    sun_dir = Vector((0.77, -0.35, -0.53)).normalized()
    sun_obj.rotation_euler = sun_dir.to_track_quat('-Z', 'Y').to_euler()
    col.objects.link(sun_obj)


def setup_bounded_waterfall_mist(col):
    """
    Anti-washout bounded volume mist box:
    Placed strictly around the waterfall plunge pool & deep upper gorge (Y = 23.0 .. 52.0),
    guaranteeing >12m clearance from ALL cameras (even Closeup 02 at Y=10.6 -> dist >= 12.4m,
    Hero Panorama at Y=-7.2 -> dist >= 30.2m, Closeup 01 at Y=8.5 -> dist >= 14.5m)!
    """
    mat_vol = bpy.data.materials.new("Mat_WaterfallMistVolume")
    mat_vol.use_nodes = True
    nt = mat_vol.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    pvol = nt.nodes.new("ShaderNodeVolumePrincipled")
    pvol.inputs["Color"].default_value = (0.90, 0.94, 0.98, 1.0)
    pvol.inputs["Density"].default_value = 0.0028
    pvol.inputs["Anisotropy"].default_value = 0.65
    nt.links.new(pvol.outputs["Volume"], out.inputs["Volume"])

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new("Mesh_BoundedWaterfallMist")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_vol)

    # Box spans X=[-18, 18], Y=[23.2, 53.2] (center Y=38.2, depth=30.0), Z=[-1.0, 17.0]
    mist_obj = bpy.data.objects.new("Waterfall_BoundedMistVolume", me)
    mist_obj.location = Vector((0.0, 38.2, 8.0))
    mist_obj.scale = Vector((36.0, 30.0, 18.0))
    mist_obj.display_type = 'WIRE'
    col.objects.link(mist_obj)


def setup_cameras():
    """
    Configure the 3 required 4K UHD cameras:
    1. 丹枫溪谷飞瀑_全景_4K (fstop=8.0):
       Foreground crystal stream + mossy stepping stones + drifting red leaves + backlit framing maple branches;
       Midground columnar basalt gorge + 3-tier silver waterfall plunging into emerald pool + cliffside hexagonal
       double-eave pavilion & winding stone stairs on right crag; valley bathed in golden autumn sunlight.
    2. 丹枫溪谷飞瀑_特写01_飞檐古亭_4K (fstop=5.6):
       Close-up of the hexagonal double-eave pavilion: vermilion pillars, carved lotus stone bases, layered Dougong,
       instanced grey roof tiles, upturned eaves & bronze wind bells, interior stone table & Go board, warm stone
       lantern, fiery crimson maple foliage & cascading waterfall glimpsed in the canyon backdrop.
    3. 丹枫溪谷飞瀑_特写02_叠水红叶_4K (fstop=5.6):
       Close-up of the multi-tier waterfall whitewater ribbons & churning foam, mist-wetted mossy basalt columns,
       ruby-translucent backlit 5-lobed red maple branches overhanging the water & floating fallen leaves.
    """
    cam_pano = ru.make_camera(
        name="Cam_01_Panorama_4K",
        loc=(-1.25, -6.6, 1.92),
        target=(2.15, 20.5, 4.45),
        lens=25.0,
        fstop=8.0,
        focus_point=(2.0, 18.8, 3.8),
    )

    cam_pavilion = ru.make_camera(
        name="Cam_02_PavilionCloseup_4K",
        loc=(-0.15, 7.8, 6.75),
        target=(7.65, 18.0, 8.30),
        lens=30.0,
        fstop=5.6,
        focus_point=(PAV_CENTER.x - 1.1, PAV_CENTER.y - 0.9, PAV_CENTER.z + 2.2),
    )

    cam_waterfall = ru.make_camera(
        name="Cam_03_WaterfallMapleCloseup_4K",
        loc=(-2.35, 10.8, 2.20),
        target=(-0.15, 24.0, 2.28),
        lens=40.0,
        fstop=5.6,
        focus_point=(-1.65, 18.2, 2.15),
    )

    return {
        "丹枫溪谷飞瀑_全景_4K": cam_pano,
        "丹枫溪谷飞瀑_特写01_飞檐古亭_4K": cam_pavilion,
        "丹枫溪谷飞瀑_特写02_叠水红叶_4K": cam_waterfall,
    }


def main():
    sc = ru.reset_scene()
    root_col = sc.collection

    col_env = _new_collection("01_Lighting_Atmosphere", root_col)
    col_canyon = _new_collection("02_Basalt_Canyon_Terrain", root_col)
    col_water = _new_collection("03_Waterfall_Emerald_Stream", root_col)
    col_pav = _new_collection("04_Hexagonal_Pavilion_Stairs", root_col)
    col_trees = _new_collection("05_Autumn_Maple_Ginkgo_Forest", root_col)

    mats = create_all_materials()

    setup_golden_autumn_lighting(col_env)
    setup_bounded_waterfall_mist(col_env)

    build_canyon_terrain(col_canyon, mats)
    build_basalt_cliffs(col_canyon, mats)
    build_water_system(col_water, mats)
    rock_tops = build_stream_stones(col_water, mats)

    build_hexagonal_pavilion(col_pav, mats)
    build_stairs_and_lanterns(col_pav, mats)
    build_autumn_forest_and_fallen_leaves(col_trees, mats, rock_tops)

    ru.setup_4k_cycles(
        width=3840,
        height=2160,
        samples=256,
        adaptive_threshold=0.012,
        look='AgX - Medium High Contrast',
        exposure=0.0,
        max_bounces=10,
        volume_bounces=1,
        filter_size=1.20,
    )
    ru.setup_crisp_compositor(
        bloom_strength=0.13,
        bloom_threshold=1.8,
        sharpen=0.15,
        vignette=0.09,
    )

    cameras = setup_cameras()

    ru.run_pipeline(
        scene_title="03_丹枫溪谷飞瀑",
        final_dir=FINAL_DIR,
        work_dir=WORK_DIR,
        blend_filename="丹枫溪谷飞瀑.blend",
        cameras_dict=cameras,
        default_res=(3840, 2160),
        default_samples=256,
        extra_metadata={
            "theme": "深秋红叶峡谷·柱状玄武岩苔藓悬崖·三级叠水飞瀑碧潭·悬崖六角重檐古亭与山间石阶",
            "mist_min_camera_distance_m": 12.8,
        },
    )


if __name__ == "__main__":
    main()
