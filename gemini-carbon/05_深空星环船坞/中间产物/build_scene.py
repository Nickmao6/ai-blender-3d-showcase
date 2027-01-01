# -*- coding: utf-8 -*-
"""
05_深空星环船坞 (Deep-Space Star-Ring Drydock & CNS-09 Kunlun Heavy Fusion Cruiser)
Master 4K Cycles OptiX Scene Builder & Render Pipeline (Blender 4.5 LTS).
"""
import os
import sys
import math
import bpy
from mathutils import Vector

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
SCENE_ROOT = os.path.dirname(WORK_DIR)
FINAL_DIR = os.path.join(SCENE_ROOT, "最终产物")
if WORK_DIR not in sys.path:
    sys.path.insert(0, WORK_DIR)

import render_utils as ru
import space_mats as sm
import cruiser_ship as cs
import drydock_ring as dr


def add_directional_light(name, light_type, loc, target, energy, color=(1.0, 1.0, 1.0), angle_deg=0.53, spot_deg=42.0, size=10.0):
    ldata = bpy.data.lights.new(name=name, type=light_type)
    ldata.energy = energy
    ldata.color = color
    if light_type == 'SUN':
        ldata.angle = math.radians(angle_deg)
    elif light_type == 'SPOT':
        ldata.spot_size = math.radians(spot_deg)
        ldata.spot_blend = 0.38
        ldata.shadow_soft_size = 0.55
    elif light_type == 'AREA':
        ldata.shape = 'DISK'
        ldata.size = size
    lobj = bpy.data.objects.new(name, ldata)
    bpy.context.scene.collection.objects.link(lobj)
    lobj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return lobj


def setup_orbital_lighting():
    """Authentic LEO vacuum lighting: Razor-sharp orbital sunrise key + cool blue Earthshine + gantry work spots."""
    # 1. Primary Hard Orbital Sunlight (aligned 100% with space_mats.SUN_VEC so real shadows & Earth terminator match!)
    sun_pos = sm.SUN_VEC * 600.0
    add_directional_light(
        "Sun_Orbital_Key",
        'SUN',
        loc=sun_pos,
        target=(0.0, 0.0, 0.0),
        energy=5.4,
        color=(1.00, 0.97, 0.93),
        angle_deg=0.53,
    )

    # 2. Earthshine Upward Sky-Blue Albedo Fill (illuminates ventral hulls & trusses without hitting Earth top!)
    add_directional_light(
        "Earth_Albedo_Bounce_Sun",
        'SUN',
        loc=(60.0, -90.0, -500.0),
        target=(0.0, 0.0, 0.0),
        energy=0.62,
        color=(0.30, 0.58, 1.00),
        angle_deg=46.0,
    )

    # 3. Focused Port-Side Cruiser Rim Spotlight (strictly aimed forward/inward at cruiser hull so it NEVER hits the Star-Ring or Earth!)
    add_directional_light(
        "Cruiser_Port_RimSpot",
        'SPOT',
        loc=(-36.0, 42.0, 26.0),
        target=(-12.0, 0.0, 2.0),
        energy=32000.0,
        color=(0.56, 0.76, 1.00),
        spot_deg=52.0,
    )

    # 4. Gantry Floodlight Spotlights focusing onto Cruiser Bridge, Foredeck Railguns, Hangar & Aft Fusion Array
    spot_specs = [
        ("Spot_Gantry_Bridge_Stbd", ( 46.0, -24.0, 22.0), ( 33.0, -2.0, 10.2), 20000.0, (0.92, 0.96, 1.00), 46.0),
        ("Spot_Gantry_Prow_Stbd",   ( 66.0, -20.0, 17.0), ( 53.0, -2.0,  3.5), 16000.0, (0.95, 0.98, 1.00), 46.0),
        ("Spot_Gantry_Hangar_Stbd", ( 10.0, -25.0, 14.0), (  5.0, -9.5,  0.5), 16000.0, (1.00, 0.88, 0.72), 50.0),
        ("Spot_Gantry_Engines_Aft", (-86.0, -28.0, 16.0), (-64.0, -1.0,  0.0), 34000.0, (0.86, 0.94, 1.00), 56.0),
        ("Spot_Gantry_MLI_Tanks",   (-36.0, -28.0, 14.0), (-48.0, -4.0,  0.0), 22000.0, (1.00, 0.95, 0.86), 54.0),
    ]
    for sname, sloc, stgt, pwr, col, sdeg in spot_specs:
        add_directional_light(sname, 'SPOT', sloc, stgt, energy=pwr, color=col, spot_deg=sdeg)


def setup_cameras():
    """Three Hollywood 16:9 4K cinema cameras (f/8.0 hero, f/5.6 closeups)."""
    cameras = {}

    # 1. Hero Panorama 4K: Foreground escort tug, full Kunlun cruiser in open-starboard octagonal C-frame gantry,
    #    196m Star-Ring ('万家灯火') behind, and curved Earth horizon (day ocean + twilight terminator + night city webs).
    cameras["深空星环船坞_全景_4K"] = ru.make_camera(
        name="Cam_01_Hero_Panorama_4K",
        loc=(122.0, -96.0, 28.0),
        target=(-18.0, 4.0, -12.0),
        lens=25.0,
        fstop=8.0,
        focus_point=(22.0, -3.0, 3.0),
        clip=(0.5, 35000.0),
    )

    # 2. Closeup 01: Positioned cleanly INSIDE the starboard gantry corridor (zero foreground rib obstruction!),
    #    showcasing the faceted wedge bow, superfiring twin railguns, 24-cell VLS foredeck, multi-tier illuminated
    #    command bridge, phased-array radar mast, dorsal/shoulder greebles & hovering plasma-welding robotic arm!
    cameras["深空星环船坞_特写01_巡洋舰舰桥与机械臂_4K"] = ru.make_camera(
        name="Cam_02_Bridge_And_Arms_4K",
        loc=(62.5, -16.6, 13.6),
        target=(34.0, -0.8, 8.6),
        lens=29.0,
        fstop=6.3,
        focus_point=(36.0, -2.5, 9.8),
        clip=(0.3, 35000.0),
    )

    # 3. Closeup 02: Unobstructed aft-starboard view right into the quad magnetic-confinement fusion bell nozzles
    #    (blue plasma cores, cooling channels, coils), 8 glowing crimson graphene radiators & 12 crinkled 24K gold MLI spheres!
    cameras["深空星环船坞_特写02_聚变推进阵列_4K"] = ru.make_camera(
        name="Cam_03_Fusion_Drive_Array_4K",
        loc=(-93.5, -28.5, 10.2),
        target=(-54.5, 2.5, -0.4),
        lens=30.0,
        fstop=5.6,
        focus_point=(-66.0, -4.0, 0.0),
        clip=(0.3, 35000.0),
    )

    return cameras


def main():
    ru.reset_scene()
    ru.setup_4k_cycles(
        width=3840,
        height=2160,
        samples=256,
        adaptive_threshold=0.012,
        look='AgX - Medium High Contrast',
        exposure=0.05,
        max_bounces=10,
        volume_bounces=0,  # Zero volume fog in vacuum!
        filter_size=1.18,
    )
    ru.setup_crisp_compositor(
        bloom_strength=0.12,
        bloom_threshold=2.1,
        sharpen=0.16,
        vignette=0.08,
    )

    mats = sm.build_material_palette()
    cs.build_cruiser_kunlun(mats)
    dr.build_drydock_and_starring(mats)
    dr.build_earth_horizon(mats)
    setup_orbital_lighting()
    cameras = setup_cameras()

    ru.run_pipeline(
        scene_title="05_深空星环船坞",
        final_dir=FINAL_DIR,
        work_dir=WORK_DIR,
        blend_filename="深空星环船坞.blend",
        cameras_dict=cameras,
        default_res=(3840, 2160),
        default_samples=256,
        extra_metadata={
            "hero_ship": "CNS-09 Kunlun (昆仑号重型聚变深空巡洋舰, 150m)",
            "drydock": "Octagonal Portal & Open-Starboard C-Frame Gantry + 196m Orbital Centrifuge Star-Ring",
            "vacuum_zero_fog": True,
        },
    )


if __name__ == "__main__":
    main()
