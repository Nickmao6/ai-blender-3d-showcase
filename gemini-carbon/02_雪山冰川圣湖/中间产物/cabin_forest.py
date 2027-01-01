# -*- coding: utf-8 -*-
"""
Lakeside Log Boathouse, Weathered Pier & Rowboats, 4 High-Detail Snow-Dusted Spruce Prototypes,
and Subalpine Forest / Shoreline Boulder & Shallow Underwater Cobble Instancing (Blender 4.5 LTS).
"""
import bpy
import bmesh
import math
import random
import numpy as np
from mathutils import Vector, Matrix, Euler
from alpine_terrain import eval_terrain_height


def _smooth_mesh(me):
    for p in me.polygons:
        p.use_smooth = True


def _add_box(bm, center, size, mat_idx=0, rot_euler=(0.0, 0.0, 0.0), bevel=0.0):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    sx, sy, sz = size
    rot = Euler(rot_euler).to_matrix()
    c = Vector(center)
    vset = set(verts)
    for v in verts:
        p = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        v.co = c + (rot @ p)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
    if bevel > 0.0:
        edges = [e for e in bm.edges if all(v in vset for v in e.verts)]
        bres = bmesh.ops.bevel(bm, geom=edges, offset=bevel, segments=2, affect='EDGES')
        for f in bres.get("faces", []):
            f.material_index = mat_idx


def _add_cyl(bm, p0, p1, r0, r1=None, segs=12, mat_idx=0, cap=True):
    if r1 is None:
        r1 = r0
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-5:
        return
    ret = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length
    )
    verts = ret["verts"]
    vset = set(verts)
    quat = dv.to_track_quat('Z', 'Y')
    mid = (v0 + v1) * 0.5
    for v in verts:
        v.co = mid + (quat @ v.co)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx


def build_boathouse_and_pier(col, mats):
    """Build detailed joinery log boathouse, 3D stacked-stone chimney, A-frame snow roof, icicles, pier & lantern."""
    mat_list = [
        mats["weathered_log"],  # 0
        mats["pier_plank"],     # 1
        mats["roof_shingle"],   # 2
        mats["pure_snow"],      # 3
        mats["chimney_stone"],  # 4
        mats["warm_window"],    # 5
        mats["lantern_glow"],   # 6
        mats["dark_iron"],      # 7
        mats["hemp_rope"],      # 8
    ]
    bm = bmesh.new()

    # Boathouse sited on Left-Midground Peninsula: center (-31.5, 6.0), facing East-Southeast (-16 deg)
    cx, cy = -31.5, 6.0
    yaw = math.radians(-16.0)
    rot_m = Matrix.Rotation(yaw, 4, 'Z')
    base_z = max(0.95, eval_terrain_height(cx, cy) + 0.14)  # ~1.39m above lake!

    def to_world(lx, ly, lz):
        p = rot_m @ Vector((lx, ly, 0.0))
        return (cx + p.x, cy + p.y, base_z + lz)

    # 1. Foundation Stone Plinth (stacked masonry look) & Timber Stilts extending firmly into terrain/water
    _add_box(bm, to_world(0.0, 0.0, -0.58), (6.35, 5.05, 1.32), mat_idx=4, rot_euler=(0, 0, yaw), bevel=0.04)
    for sx in (-2.8, 0.0, 2.8):
        for sy in (-2.2, 2.2):
            p_top = to_world(sx, sy, 0.05)
            p_bot = (p_top[0], p_top[1], p_top[2] - 2.6)
            _add_cyl(bm, p_bot, p_top, 0.17, 0.19, segs=12, mat_idx=0)

    # Porch Deck extending East toward lake (lx = +3.0 .. +4.7)
    for i in range(9):
        lx = 3.10 + i * 0.19
        _add_box(bm, to_world(lx, 0.0, 0.04), (0.17, 4.9, 0.08), mat_idx=1, rot_euler=(0, 0, yaw), bevel=0.01)
    for sy in (-2.2, 0.0, 2.2):
        p_t = to_world(4.55, sy, 0.06)
        _add_cyl(bm, (p_t[0], p_t[1], -2.2), p_t, 0.14, 0.15, segs=10, mat_idx=0)

    # 2. Interlocking Saddle-Notch Round Log Walls (10 courses + gable log courses)
    hx, hy = 2.95, 2.30
    log_r = 0.145
    for c_idx in range(10):
        z_ew = 0.18 + c_idx * 0.255
        z_ns = z_ew + 0.127
        for sx in (-hx, hx):
            _add_cyl(bm, to_world(sx, -hy - 0.38, z_ew), to_world(sx, hy + 0.38, z_ew), log_r, log_r, segs=14, mat_idx=0)
        for sy in (-hy, hy):
            _add_cyl(bm, to_world(-hx - 0.38, sy, z_ns), to_world(hx + 0.38, sy, z_ns), log_r, log_r, segs=14, mat_idx=0)

    # Gable triangle logs (East & West gables rising from eave_z=2.74 to apex_z=4.78)
    eave_z = 2.74
    apex_z = 4.78
    dy_run = hy + 0.25  # 2.55m horizontal run from ridge (y=0) to wall eave
    dz_drop = apex_z - eave_z  # 2.04m vertical drop
    for g_idx in range(7):
        gz = eave_z + 0.14 + g_idx * 0.27
        frac = max(0.0, 1.0 - (gz - eave_z) / dz_drop)
        gy = max(0.24, dy_run * frac)
        for sx in (-hx, hx):
            _add_cyl(bm, to_world(sx, -gy, gz), to_world(sx, gy, gz), log_r * 0.90, log_r * 0.90, segs=12, mat_idx=0)

    # Roof Purlins & Ridge Beam extending over front porch (lx = -3.55 .. +4.90)
    for frac in (0.0, 0.34, 0.68, 1.0):
        pz = apex_z - frac * dz_drop
        py = frac * dy_run
        for sgn in (-1, 1) if frac > 0 else (1,):
            _add_cyl(bm, to_world(-3.55, sgn * py, pz - 0.08), to_world(4.90, sgn * py, pz - 0.08), 0.105, 0.105, segs=10, mat_idx=0)

    # Porch posts supporting overhanging gable roof
    for sy in (-2.25, 2.25):
        _add_cyl(bm, to_world(4.45, sy, 0.05), to_world(4.45, sy, eave_z - 0.02), 0.115, 0.115, segs=10, mat_idx=0)

    # 3. Authentic Steep Alpine A-Frame Wood-Shingle Roof + Thick Snow Blanket + Eave Icicles!
    # Right-hand rule around +X: on +Y slope (sgn=+1), Z must DECREASE with +Y -> rx = -pitch!
    pitch = math.atan2(dz_drop, dy_run)
    rafter_wall_len = math.hypot(dy_run, dz_drop)
    s_start = -0.06  # slight overlap at ridge apex so zero gap
    s_end = rafter_wall_len + 0.68  # generous 0.68m alpine snow-shedding eave overhang!
    slope_len = s_end - s_start
    s_mid = 0.5 * (s_start + s_end)
    roof_len = 8.65
    roof_cx = 0.68

    for sgn in (-1.0, 1.0):
        # Unit vector pointing down the slope from ridge apex (0, apex_z) toward outer eave
        u_down_y = sgn * math.cos(pitch)
        u_down_z = -math.sin(pitch)
        # Unit normal pointing outward/upward perpendicular to roof plane
        n_up_y = sgn * math.sin(pitch)
        n_up_z = math.cos(pitch)

        r_eul = Euler((-sgn * pitch, 0.0, 0.0))
        tot_eul = (Matrix.Rotation(yaw, 3, 'Z') @ r_eul.to_matrix()).to_euler()

        deck_y = s_mid * u_down_y
        deck_z = apex_z + s_mid * u_down_z + 0.06 * n_up_z
        # Wood shingle roof deck
        _add_box(bm, to_world(roof_cx, deck_y, deck_z), (roof_len, slope_len, 0.13), mat_idx=2, rot_euler=tot_eul, bevel=0.015)

        # Thick sculpted snow blanket resting directly atop the shingle deck
        snow_y = deck_y + 0.18 * n_up_y
        snow_z = deck_z + 0.18 * n_up_z
        _add_box(bm, to_world(roof_cx, snow_y, snow_z), (roof_len + 0.12, slope_len + 0.08, 0.24), mat_idx=3, rot_euler=tot_eul, bevel=0.075)

        # Exposed wooden fascia rafters under eaves for rich close-up joinery detail
        for rx_i in range(11):
            rf_x = -3.35 + rx_i * 0.80
            p_r0 = to_world(rf_x, 0.0, apex_z - 0.03)
            p_r1 = to_world(rf_x, (s_end - 0.05) * u_down_y, apex_z + (s_end - 0.05) * u_down_z - 0.03)
            _add_cyl(bm, p_r0, p_r1, 0.055, 0.050, segs=8, mat_idx=1)

        # Hanging crystalline icicles anchored directly along the overhanging snow eave drip line!
        rng_ic = random.Random(402 + int(sgn * 10))
        eave_drip_y = (s_end + 0.02) * u_down_y + 0.10 * n_up_y
        eave_drip_z = apex_z + (s_end + 0.02) * u_down_z + 0.10 * n_up_z
        for k in range(28):
            ix = -3.45 + k * 0.295 + rng_ic.uniform(-0.04, 0.04)
            ilen = rng_ic.uniform(0.20, 0.56)
            p_top = to_world(ix, eave_drip_y, eave_drip_z)
            p_tip = (p_top[0], p_top[1], p_top[2] - ilen)
            _add_cyl(bm, p_top, p_tip, 0.030, 0.004, segs=6, mat_idx=3)

    # Rounded snow ridge crest sealing the A-frame apex cleanly
    _add_cyl(bm, to_world(-3.62, 0.0, apex_z + 0.24), to_world(4.98, 0.0, apex_z + 0.24), 0.24, 0.24, segs=12, mat_idx=3)

    # 4. Authentic 3D Stacked-Stone Masonry Chimney on South-West wall + Stone Cornice + Snow Rim!
    ch_x, ch_y = -0.85, -hy - 0.34
    _add_box(bm, to_world(ch_x, ch_y, 2.65), (1.02, 0.84, 5.45), mat_idx=4, rot_euler=(0, 0, yaw), bevel=0.02)
    rng_ch = random.Random(909)
    for crs in range(16):
        cz = 0.18 + crs * 0.33
        stagger = (crs % 2) * 0.18
        # Front/back & side protruding granite masonry stones
        for bx in (-0.34 + stagger * 0.5, 0.0 + (stagger - 0.09) * 0.3, 0.34 - stagger * 0.5):
            bw = rng_ch.uniform(0.32, 0.42)
            bh = rng_ch.uniform(0.27, 0.31)
            for by_off in (-0.36, 0.36):
                _add_box(
                    bm,
                    to_world(ch_x + bx, ch_y + by_off, cz),
                    (bw, 0.26, bh),
                    mat_idx=4,
                    rot_euler=(rng_ch.uniform(-0.02, 0.02), rng_ch.uniform(-0.02, 0.02), yaw + rng_ch.uniform(-0.03, 0.03)),
                    bevel=0.032,
                )
        for by_s in (-0.20, 0.20):
            for bx_off in (-0.44, 0.44):
                _add_box(
                    bm,
                    to_world(ch_x + bx_off, ch_y + by_s, cz),
                    (0.26, rng_ch.uniform(0.36, 0.44), rng_ch.uniform(0.27, 0.31)),
                    mat_idx=4,
                    rot_euler=(0, 0, yaw + rng_ch.uniform(-0.03, 0.03)),
                    bevel=0.032,
                )
    _add_box(bm, to_world(ch_x, ch_y, 5.52), (1.36, 1.16, 0.20), mat_idx=4, rot_euler=(0, 0, yaw), bevel=0.035)
    _add_box(bm, to_world(ch_x, ch_y, 5.68), (1.30, 1.10, 0.14), mat_idx=3, rot_euler=(0, 0, yaw), bevel=0.045)

    # 5. Glowing Warm Mullioned Windows & Plank Door
    win_specs = [
        (hx + 0.08, -1.12, 1.42, 0.24, 0.88, 1.02),   # Front right window
        (hx + 0.08, 1.18, 1.42, 0.24, 0.88, 1.02),    # Front left window
        (hx + 0.08, 0.03, 3.42, 0.24, 0.68, 0.72),    # Upper gable attic window
        (0.65, -hy - 0.08, 1.42, 1.12, 0.24, 1.02),   # South wall window (hero glowing reflection!)
        (-2.05, -hy - 0.08, 1.42, 0.78, 0.24, 1.02),  # South wall rear window (clear of chimney!)
    ]
    for wx, wy, wz, wsx, wsy, wsz in win_specs:
        _add_box(bm, to_world(wx, wy, wz), (wsx + 0.08, wsy + 0.14, wsz + 0.14), mat_idx=1, rot_euler=(0, 0, yaw), bevel=0.015)
        _add_box(bm, to_world(wx, wy, wz), (wsx + 0.10, wsy - 0.04, wsz - 0.04), mat_idx=5, rot_euler=(0, 0, yaw))
        _add_box(bm, to_world(wx, wy, wz), (wsx + 0.13, 0.045 if wsx < wsy else wsy, wsz), mat_idx=2, rot_euler=(0, 0, yaw))
        _add_box(bm, to_world(wx, wy, wz), (wsx + 0.13 if wsx < wsy else wsx, wsy if wsx < wsy else 0.045, 0.045), mat_idx=2, rot_euler=(0, 0, yaw))
        _add_box(bm, to_world(wx, wy, wz - wsz * 0.5 - 0.04), (wsx + 0.20, wsy + 0.20, 0.09), mat_idx=3, rot_euler=(0, 0, yaw), bevel=0.025)

    _add_box(bm, to_world(hx + 0.06, 0.03, 1.12), (0.22, 0.96, 2.05), mat_idx=1, rot_euler=(0, 0, yaw), bevel=0.02)

    # 6. Boathouse Pier Extending Into Emerald Lake (14.2m weathered timber jetty)
    pier_len = 14.2
    pier_z_rel = -0.54  # ~0.85m above lake water surface
    for sy in (-0.82, 0.82):
        _add_box(bm, to_world(4.6 + pier_len * 0.5, sy, pier_z_rel - 0.10), (pier_len, 0.16, 0.18), mat_idx=0, rot_euler=(0, 0, yaw))
    for st in range(3):
        _add_box(bm, to_world(4.62 + st * 0.34, 0.0, -0.14 - st * 0.14), (0.32, 1.95, 0.07), mat_idx=1, rot_euler=(0, 0, yaw), bevel=0.01)

    rng_p = random.Random(77)
    n_planks = 57
    for i in range(n_planks):
        px = 5.45 + i * 0.235
        plen = 2.05 + rng_p.uniform(-0.08, 0.08)
        pz_jit = rng_p.uniform(-0.008, 0.008)
        _add_box(bm, to_world(px, rng_p.uniform(-0.03, 0.03), pier_z_rel + pz_jit), (0.205, plen, 0.065), mat_idx=1, rot_euler=(0, 0, yaw + rng_p.uniform(-0.012, 0.012)), bevel=0.008)
        if i % 3 == 0:
            s_side = rng_p.choice((-0.78, 0.78))
            _add_box(bm, to_world(px, s_side, pier_z_rel + 0.048), (0.22, 0.42, 0.045), mat_idx=3, rot_euler=(0, 0, yaw), bevel=0.02)

    post_xs = [6.0, 9.1, 12.2, 15.3, 18.4]
    for idx, px in enumerate(post_xs):
        for sy in (-0.98, 0.98):
            top_z = pier_z_rel + (0.78 if idx in (2, 4) else 0.45)
            pt = to_world(px, sy, top_z)
            pb = (pt[0], pt[1], -3.2)
            _add_cyl(bm, pb, pt, 0.115, 0.105, segs=12, mat_idx=0)
            _add_cyl(bm, pt, (pt[0], pt[1], pt[2] + 0.06), 0.11, 0.07, segs=10, mat_idx=3)
            if (idx + (1 if sy > 0 else 0)) % 2 == 0:
                for r_turn in range(4):
                    rz = pt[2] - 0.28 + r_turn * 0.038
                    _add_cyl(bm, (pt[0], pt[1], rz), (pt[0], pt[1], rz + 0.032), 0.138, 0.138, segs=12, mat_idx=8)

    # Coiled rope spiral lying neatly on end of pier
    coil_c = to_world(17.7, -0.56, pier_z_rel + 0.05)
    for ring in range(4):
        rr = 0.10 + ring * 0.045
        segs_r = 14
        for s in range(segs_r):
            a0 = (s / segs_r) * math.tau
            a1 = ((s + 1) / segs_r) * math.tau
            q0 = (coil_c[0] + rr * math.cos(a0), coil_c[1] + rr * math.sin(a0), coil_c[2])
            q1 = (coil_c[0] + rr * math.cos(a1), coil_c[1] + rr * math.sin(a1), coil_c[2])
            _add_cyl(bm, q0, q1, 0.022, 0.022, segs=6, mat_idx=8)

    # Tall Lantern Post + Iron Bracket + Glowing Vintage Storm Lantern at Pier Head (angled inward so 100% visible!)
    lp_base = to_world(18.35, -0.98, pier_z_rel)
    lp_top = (lp_base[0], lp_base[1], lp_base[2] + 1.80)
    _add_cyl(bm, lp_base, lp_top, 0.085, 0.075, segs=10, mat_idx=0)
    arm_end = to_world(18.65, -1.28, pier_z_rel + 1.74)
    _add_cyl(bm, (lp_top[0], lp_top[1], lp_top[2] - 0.08), arm_end, 0.026, 0.022, segs=8, mat_idx=7)
    lan_c = (arm_end[0], arm_end[1], arm_end[2] - 0.24)
    _add_cyl(bm, (lan_c[0], lan_c[1], lan_c[2] + 0.16), (lan_c[0], lan_c[1], lan_c[2] + 0.24), 0.04, 0.12, segs=10, mat_idx=7)
    _add_cyl(bm, (lan_c[0], lan_c[1], lan_c[2] - 0.13), (lan_c[0], lan_c[1], lan_c[2] + 0.16), 0.08, 0.09, segs=12, mat_idx=6)
    _add_cyl(bm, (lan_c[0], lan_c[1], lan_c[2] - 0.17), (lan_c[0], lan_c[1], lan_c[2] - 0.12), 0.095, 0.075, segs=10, mat_idx=7)

    # Porch lantern beside cabin front door
    pl_c = to_world(hx + 0.32, -0.55, 1.88)
    _add_cyl(bm, (pl_c[0], pl_c[1], pl_c[2] - 0.10), (pl_c[0], pl_c[1], pl_c[2] + 0.12), 0.065, 0.075, segs=10, mat_idx=6)
    _add_cyl(bm, (pl_c[0], pl_c[1], pl_c[2] + 0.12), (pl_c[0], pl_c[1], pl_c[2] + 0.18), 0.03, 0.095, segs=10, mat_idx=7)

    # 7. Second Foreground Rustic Timber Jetty (at South Shore X = +8.5, Y = -72..-57.8)
    fg_yaw = math.radians(-10.0)
    fg_rot = Matrix.Rotation(fg_yaw, 4, 'Z')
    fg_x0, fg_y0, fg_z0 = 8.5, -72.0, 0.56

    def to_fg(lx, ly, lz):
        p = fg_rot @ Vector((lx, ly, 0.0))
        return (fg_x0 + p.x, fg_y0 + p.y, fg_z0 + lz)

    for sx in (-0.68, 0.68):
        _add_box(bm, to_fg(sx, 7.0, -0.09), (0.14, 14.0, 0.15), mat_idx=0, rot_euler=(0, 0, fg_yaw))
    for i in range(52):
        py = 0.3 + i * 0.265
        _add_box(bm, to_fg(0.0, py, rng_p.uniform(-0.006, 0.006)), (1.68, 0.22, 0.058), mat_idx=1, rot_euler=(0, 0, fg_yaw + rng_p.uniform(-0.015, 0.015)), bevel=0.008)
        if i % 4 == 0:
            _add_box(bm, to_fg(rng_p.choice((-0.62, 0.62)), py, 0.042), (0.36, 0.22, 0.04), mat_idx=3, rot_euler=(0, 0, fg_yaw), bevel=0.015)
    for py in (1.2, 4.5, 7.8, 11.1, 13.8):
        for sx in (-0.82, 0.82):
            pt = to_fg(sx, py, 0.42 if py < 12.5 else 0.68)
            _add_cyl(bm, (pt[0], pt[1], -2.5), pt, 0.10, 0.095, segs=10, mat_idx=0)
            _add_cyl(bm, pt, (pt[0], pt[1], pt[2] + 0.05), 0.095, 0.06, segs=8, mat_idx=3)
            if py > 10.0 and sx < 0:
                for rt in range(3):
                    rz = pt[2] - 0.24 + rt * 0.038
                    _add_cyl(bm, (pt[0], pt[1], rz), (pt[0], pt[1], rz + 0.032), 0.125, 0.125, segs=10, mat_idx=8)

    me = bpy.data.meshes.new("Boathouse_And_Piers_Mesh")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    for m in mat_list:
        me.materials.append(m)
    ob = bpy.data.objects.new("Boathouse_And_Piers", me)
    col.objects.link(ob)

    def _pt_light(lname, loc, energy, color=(1.0, 0.58, 0.20), radius=0.25):
        ld = bpy.data.lights.new(lname, type='POINT')
        ld.energy = energy
        ld.color = color
        ld.shadow_soft_size = radius
        lo = bpy.data.objects.new(lname, ld)
        lo.location = Vector(loc)
        col.objects.link(lo)

    _pt_light("Light_CabinInterior", to_world(0.4, -0.2, 1.55), 340.0, (1.0, 0.55, 0.18), 0.6)
    _pt_light("Light_PorchLantern", pl_c, 105.0, (1.0, 0.62, 0.22), 0.15)
    _pt_light("Light_PierLantern", lan_c, 165.0, (1.0, 0.62, 0.22), 0.16)

    # Shared Wooden Clinker Rowboat prototype mesh
    boat_me = _create_rowboat_mesh(mats)

    # Boat 1: Moored alongside the Boathouse Pier Head (hero focal subject for Close-up 01)
    b1_pos = to_world(16.2, -2.05, -pier_z_rel - base_z + 0.02)
    b1 = bpy.data.objects.new("Wooden_Rowboat_Boathouse", boat_me)
    b1.location = Vector((b1_pos[0], b1_pos[1], 0.015))
    b1.rotation_euler = Euler((0.02, -0.015, yaw + 0.26))
    col.objects.link(b1)

    # Boat 2: Moored cleanly on the LEFT/INNER side of the Foreground Jetty so 100% framed in Panorama!
    fg_end = to_fg(-1.85, 11.2, 0.0)
    b2 = bpy.data.objects.new("Wooden_Rowboat_Foreground", boat_me)
    b2.location = Vector((fg_end[0], fg_end[1], 0.015))
    b2.rotation_euler = Euler((-0.015, 0.02, math.radians(76.0)))
    col.objects.link(b2)

    # Mooring tether ropes for BOTH Boat 1 and Boat 2!
    bm_r = bmesh.new()
    bow_p1 = Vector(b1.location) + (Euler(b1.rotation_euler).to_matrix() @ Vector((1.75, 0.0, 0.34)))
    pile_p1 = Vector(to_world(18.4, -0.98, pier_z_rel + 0.28))
    bow_p2 = Vector(b2.location) + (Euler(b2.rotation_euler).to_matrix() @ Vector((1.75, 0.0, 0.34)))
    pile_p2 = Vector(to_fg(-0.82, 13.8, 0.25))
    for p_start, p_end in ((bow_p1, pile_p1), (bow_p2, pile_p2)):
        prev_q = p_start
        for s in range(1, 13):
            t = s / 12.0
            q = p_start.lerp(p_end, t)
            q.z -= 0.20 * math.sin(t * math.pi)
            _add_cyl(bm_r, prev_q, q, 0.018, 0.018, segs=6, mat_idx=0)
            prev_q = q
    me_r = bpy.data.meshes.new("Mooring_Rope_Mesh")
    bm_r.to_mesh(me_r)
    bm_r.free()
    me_r.materials.append(mats["hemp_rope"])
    ob_r = bpy.data.objects.new("Boathouse_Mooring_Ropes", me_r)
    col.objects.link(ob_r)

    return {
        "boathouse": ob,
        "pier_lantern_pos": lan_c,
        "cabin_center": to_world(0.5, 0.0, 1.8),
        "boat1_pos": tuple(b1.location),
        "pier_mid_pos": to_world(12.0, -0.4, 0.4),
    }


def _create_rowboat_mesh(mats):
    """Detailed clinker-built wooden skiff with curved hull strakes, ribs, seats, and pair of oars."""
    bm = bmesh.new()
    nu, nv = 26, 14
    hull_verts = []
    L = 1.95
    for i in range(nu):
        u = -1.0 + 2.0 * i / (nu - 1)
        x = u * L
        if u >= 0:
            w_prof = math.cos(u * math.pi * 0.5) ** 0.72
        else:
            w_prof = max(0.26, math.cos(u * math.pi * 0.46) ** 0.65)
        half_w = 0.68 * w_prof
        rocker_z = 0.14 * (u * u)
        row = []
        for j in range(nv):
            v = -1.0 + 2.0 * j / (nv - 1)
            av = abs(v)
            y = v * half_w
            z = -0.14 + rocker_z + 0.46 * (av ** 1.65)
            row.append(bm.verts.new((x, y, z)))
        hull_verts.append(row)

    for i in range(nu - 1):
        for j in range(nv - 1):
            f = bm.faces.new((
                hull_verts[i][j], hull_verts[i + 1][j],
                hull_verts[i + 1][j + 1], hull_verts[i][j + 1]
            ))
            f.material_index = 0

    for sgn in (-1, 1):
        j_edge = 0 if sgn < 0 else nv - 1
        for i in range(nu - 1):
            p0 = hull_verts[i][j_edge].co
            p1 = hull_verts[i + 1][j_edge].co
            _add_cyl(bm, p0, p1, 0.032, 0.032, segs=8, mat_idx=1)

    for i in range(nu - 1):
        m0 = (hull_verts[i][nv // 2 - 1].co + hull_verts[i][nv // 2].co) * 0.5
        m1 = (hull_verts[i + 1][nv // 2 - 1].co + hull_verts[i + 1][nv // 2].co) * 0.5
        _add_cyl(bm, m0 - Vector((0, 0, 0.02)), m1 - Vector((0, 0, 0.02)), 0.035, 0.035, segs=6, mat_idx=1)

    for i in range(2, nu - 2, 2):
        for j in range(nv - 1):
            p0 = hull_verts[i][j].co + Vector((0, 0, 0.02))
            p1 = hull_verts[i][j + 1].co + Vector((0, 0, 0.02))
            _add_cyl(bm, p0, p1, 0.018, 0.018, segs=6, mat_idx=1)

    for sx, sw in ((-1.05, 0.86), (-0.05, 1.18), (0.88, 0.88)):
        _add_box(bm, (sx, 0.0, 0.20), (0.24, sw, 0.035), mat_idx=1, bevel=0.006)
        _add_box(bm, (sx, 0.08, 0.228), (0.18, sw * 0.55, 0.022), mat_idx=2, bevel=0.01)

    for sgn in (-1, 1):
        _add_cyl(bm, (-0.1, sgn * 0.64, 0.32), (-0.1, sgn * 0.64, 0.40), 0.018, 0.018, segs=8, mat_idx=3)
        p_handle = (-0.95, sgn * 0.22, 0.26)
        p_shaft = (0.95, sgn * 0.34, 0.28)
        _add_cyl(bm, p_handle, p_shaft, 0.022, 0.020, segs=8, mat_idx=0)
        _add_box(bm, (1.18, sgn * 0.36, 0.285), (0.52, 0.11, 0.018), mat_idx=0, rot_euler=(0.15 * sgn, 0.0, 0.06 * sgn), bevel=0.004)

    me = bpy.data.meshes.new("Wooden_Clinker_Rowboat_Mesh")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mats["boat_wood"])
    me.materials.append(mats["pier_plank"])
    me.materials.append(mats["pure_snow"])
    me.materials.append(mats["dark_iron"])
    return me


def create_spruce_prototypes(mats):
    """Build 4 high-detail snow-laden subalpine spruce prototypes."""
    protos = []
    specs = [
        ("Spruce_Proto_Tall", 15.5, 2.75, 19, 7, 101),
        ("Spruce_Proto_Full", 13.0, 3.05, 17, 7, 202),
        ("Spruce_Proto_Slim", 16.8, 2.35, 20, 6, 303),
        ("Spruce_Proto_Young", 9.8, 2.45, 15, 6, 404),
    ]
    for name, height, max_rad, n_whorls, br_per_whorl, seed in specs:
        rng = random.Random(seed)
        bm = bmesh.new()
        _add_cyl(bm, (0, 0, -0.4), (0, 0, height), 0.26, 0.03, segs=10, mat_idx=0)

        for w in range(n_whorls):
            t = w / max(1, n_whorls - 1)
            wz = height * (0.13 + 0.84 * t)
            w_rad = max_rad * ((1.0 - t * 0.88) ** 0.82) * rng.uniform(0.90, 1.10)
            droop = (0.38 - 0.20 * t) * w_rad
            az_off = w * 0.68 + rng.uniform(-0.15, 0.15)
            cnt = max(4, br_per_whorl - int(t * 2.5))

            for b in range(cnt):
                ang = az_off + (b / cnt) * math.tau + rng.uniform(-0.18, 0.18)
                ca, sa = math.cos(ang), math.sin(ang)
                p0 = Vector((0.0, 0.0, wz))
                pmid = Vector((ca * w_rad * 0.55, sa * w_rad * 0.55, wz - droop * 0.62))
                ptip = Vector((ca * w_rad, sa * w_rad, wz - droop * 0.92))

                _add_cyl(bm, p0, pmid, 0.045 * (1.0 - 0.5 * t), 0.022, segs=5, mat_idx=0, cap=False)

                for f_frac, f_scale in ((0.36, 0.85), (0.68, 1.0), (0.95, 0.72)):
                    fc = p0.lerp(pmid, f_frac * 1.4) if f_frac < 0.6 else pmid.lerp(ptip, (f_frac - 0.5) * 2.0)
                    flen = w_rad * 0.44 * f_scale
                    fwid = max(0.18, w_rad * 0.28 * f_scale)
                    f_dir = Vector((ca * flen, sa * flen, -droop * 0.28 * f_scale))
                    _add_cyl(bm, fc - f_dir * 0.35, fc + f_dir * 0.65, fwid, fwid * 0.22, segs=6, mat_idx=1, cap=True)
                    if t < 0.72 and f_frac > 0.5:
                        lat = Vector((-sa, ca, 0.0)) * (fwid * 0.75 * (1 if b % 2 == 0 else -1))
                        _add_cyl(bm, fc, fc + f_dir * 0.48 + lat, fwid * 0.68, fwid * 0.16, segs=5, mat_idx=1, cap=True)

        _add_cyl(bm, (0, 0, height * 0.92), (0, 0, height * 1.04), 0.26, 0.02, segs=6, mat_idx=1)

        me = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(me)
        bm.free()
        _smooth_mesh(me)
        me.materials.append(mats["spruce_trunk"])
        me.materials.append(mats["spruce_foliage"])
        protos.append(me)
    return protos


def create_boulder_and_ice_prototypes(mats):
    """Create 4 crisp high-res fractured granite boulder/cobble meshes (5,120 tris each) + 2 ice floe meshes."""
    boulders = []
    for idx in range(4):
        rng = random.Random(500 + idx * 31)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
        planes = [
            (Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.35, 1.0))).normalized(), rng.uniform(0.58, 0.86))
            for _ in range(9)
        ]
        for v in bm.verts:
            p = Vector((v.co.x * 1.25, v.co.y * 0.96, v.co.z * 0.70))
            for nrm, dist in planes:
                d = p.dot(nrm)
                if d > dist:
                    p -= nrm * ((d - dist) * 0.82)
            # Crisp multi-frequency ridged crag displacement (eliminates smooth doughy pillow look!)
            r1 = 1.0 - abs(math.sin(p.x * 3.7 + p.y * 2.3 + idx * 1.7))
            r2 = math.sin(p.x * 8.5 - p.z * 7.1) * math.cos(p.y * 7.9 + idx)
            v.co = p * (0.94 + 0.11 * (r1 * r1) + 0.04 * r2)
        me = bpy.data.meshes.new(f"Granite_Boulder_Proto_{idx}")
        bm.to_mesh(me)
        bm.free()
        _smooth_mesh(me)
        me.materials.append(mats["granite_boulder"])
        boulders.append(me)

    ice_protos = []
    for idx in range(2):
        rng_i = random.Random(810 + idx * 29)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        i_planes = [
            (Vector((rng_i.uniform(-1, 1), rng_i.uniform(-1, 1), 0.15)).normalized(), rng_i.uniform(0.55, 0.85))
            for _ in range(6)
        ]
        for v in bm.verts:
            p = Vector((v.co.x * 1.35, v.co.y * 0.95, v.co.z))
            for nrm, dist in i_planes:
                d = p.dot(nrm)
                if d > dist:
                    p -= nrm * ((d - dist) * 0.88)
            p.z = max(-0.08, min(0.09, p.z * 0.12)) + 0.015 * math.sin(p.x * 6.0 + p.y * 5.0)
            v.co = p
        me = bpy.data.meshes.new(f"Glacier_IceFloe_Proto_{idx}")
        bm.to_mesh(me)
        bm.free()
        _smooth_mesh(me)
        me.materials.append(mats["ice_float"])
        ice_protos.append(me)

    return boulders, ice_protos


def populate_forest_and_shoreline(col_forest, col_shore, mats):
    """Scatter ~850 instanced alpine spruce trees + ~460 shoreline boulders & shallow underwater cobbles."""
    spruce_meshes = create_spruce_prototypes(mats)
    boulder_meshes, ice_meshes = create_boulder_and_ice_prototypes(mats)
    rng = random.Random(202612)

    # 1. Subalpine Conifer Forest Scattering (850 trees across valley flanks, peninsula backdrop & mountain foot!)
    candidates_x = []
    candidates_y = []
    for _ in range(4400):
        side = -1.0 if rng.random() < 0.52 else 1.0
        y = rng.uniform(-75.0, 310.0)
        if y < 178.0:
            x = side * rng.uniform(36.0, 235.0)
        else:
            x = rng.uniform(-255.0, 255.0)
        candidates_x.append(x)
        candidates_y.append(y)

    for _ in range(360):
        candidates_x.append(rng.uniform(-82.0, -39.5))
        candidates_y.append(rng.uniform(-22.0, 48.0))

    cx_arr = np.array(candidates_x)
    cy_arr = np.array(candidates_y)
    cz_arr = eval_terrain_height(cx_arr, cy_arr)
    cz_dx = eval_terrain_height(cx_arr + 1.5, cy_arr) - cz_arr
    cz_dy = eval_terrain_height(cx_arr, cy_arr + 1.5) - cz_arr
    slope = np.sqrt(cz_dx * cz_dx + cz_dy * cz_dy) / 1.5

    tree_count = 0
    target_trees = 850
    placed_xy = []

    for i in range(len(cx_arr)):
        if tree_count >= target_trees:
            break
        x, y, z, sl = float(cx_arr[i]), float(cy_arr[i]), float(cz_arr[i]), float(slope[i])
        if z < 0.75 or z > 66.0 or sl > 0.88:
            continue
        # Keep boathouse footprint clear
        if (x + 31.5) ** 2 + (y - 6.0) ** 2 < 10.5 ** 2:
            continue
        # Keep foreground panorama & Cam_03 telephoto sightline corridor clear
        if abs(x - 6.0) < 30.0 and y < -42.0:
            continue
        # Keep close-up 01 camera corridor clear
        if -36.0 < x < -6.0 and -26.0 < y < -2.0:
            continue

        clump = 0.5 + 0.5 * math.sin(x * 0.055 + 1.2) * math.cos(y * 0.048 - 0.7)
        if rng.random() > (0.35 + 0.65 * clump):
            continue

        if y < 120.0:
            too_close = False
            for px, py in placed_xy[-120:]:
                if (x - px) ** 2 + (y - py) ** 2 < 7.5:
                    too_close = True
                    break
            if too_close:
                continue

        placed_xy.append((x, y))
        me = spruce_meshes[tree_count % len(spruce_meshes)]
        ob = bpy.data.objects.new(f"Alpine_Spruce_{tree_count:03d}", me)
        alt_scale = max(0.62, 1.08 - max(0.0, z - 15.0) * 0.007)
        sc = rng.uniform(0.78, 1.26) * alt_scale
        ob.location = Vector((x, y, z - 0.22))
        ob.rotation_euler = Euler((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(0, math.tau)))
        ob.scale = Vector((sc * rng.uniform(0.92, 1.08), sc * rng.uniform(0.92, 1.08), sc))
        col_forest.objects.link(ob)
        tree_count += 1

    # 2A. Shoreline Granite Boulders (~240 natural-sized boulders, NO oversized blobs in front of cabin!)
    rock_count = 0
    for i in range(2600):
        if rock_count >= 240:
            break
        if i < 950:
            if rng.random() < 0.58:
                x = rng.uniform(-42.0, 38.0)
                y = rng.uniform(-80.0, -56.0)
            else:
                x = rng.uniform(-44.0, -14.0)
                y = rng.uniform(-12.0, 20.0)
        else:
            x = rng.uniform(-125.0, 125.0)
            y = rng.uniform(-78.0, 205.0)

        z = eval_terrain_height(x, y)
        if z < -0.55 or z > 1.35:
            continue
        # Keep boathouse walls, front porch & boat hulls completely unobstructed
        if (x + 31.5) ** 2 + (y - 6.0) ** 2 < 6.2 ** 2:
            continue
        if (x + 16.0) ** 2 + (y - 0.2) ** 2 < 3.0 ** 2:
            continue
        if (x - 5.2) ** 2 + (y + 60.5) ** 2 < 3.0 ** 2:
            continue
        # Keep Cam_01 & Cam_02 immediate foreground sightlines clear of big boulders so shallow cobbles shine!
        if abs(x - 0.5) < 7.5 and -78.0 < y < -66.0:
            continue
        if (x + 9.6) ** 2 + (y + 16.5) ** 2 < 4.5 ** 2:
            continue

        me = boulder_meshes[rock_count % len(boulder_meshes)]
        ob = bpy.data.objects.new(f"Shore_Boulder_{rock_count:03d}", me)
        near_cabin = (-46.0 < x < -12.0 and -16.0 < y < 22.0)
        if z < -0.05:
            sx = rng.uniform(0.14, 0.38)
        elif near_cabin:
            # Modest natural alpine bank stones around cabin peninsula (0.24m..0.78m)
            sx = rng.uniform(0.24, 0.78)
        else:
            sx = rng.uniform(0.26, 0.98) if rng.random() < 0.86 else rng.uniform(1.0, 1.55)
        sy = sx * rng.uniform(0.76, 1.24)
        sz = sx * rng.uniform(0.48, 0.82)
        ob.location = Vector((x, y, z + sz * 0.16))
        ob.rotation_euler = Euler((rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), rng.uniform(0, math.tau)))
        ob.scale = Vector((sx, sy, sz))
        col_shore.objects.link(ob)
        rock_count += 1

    # 2B. Shallow Crystal-Clear Underwater & Waterline River Cobbles (320 stones in Cam_01 & Cam_02 foreground shoals!)
    cobble_count = 0
    for _ in range(3800):
        if cobble_count >= 320:
            break
        if rng.random() < 0.52:
            # Cam_01 Panorama foreground shallow pebble bar (right in lower foreground 5-14m ahead!)
            x = rng.uniform(-14.0, 14.0)
            y = rng.uniform(-71.2, -59.5)
        else:
            # Cam_02 Cabin & Pier foreground shallow cobble shoal
            x = rng.uniform(-30.5, -11.0)
            y = rng.uniform(-13.8, 6.0)
        z = eval_terrain_height(x, y)
        # Strictly shallow water & wet waterline (-0.52m < Z < +0.10m) so underwater refraction shines!
        if z < -0.52 or z > 0.10:
            continue
        if (x + 16.0) ** 2 + (y - 0.2) ** 2 < 2.1 ** 2:
            continue
        if (x - 5.2) ** 2 + (y + 60.5) ** 2 < 2.1 ** 2:
            continue

        me = boulder_meshes[(cobble_count + 1) % len(boulder_meshes)]
        ob = bpy.data.objects.new(f"Underwater_Cobble_{cobble_count:03d}", me)
        sx = rng.uniform(0.10, 0.29)
        sy = sx * rng.uniform(0.75, 1.25)
        sz = sx * rng.uniform(0.42, 0.68)
        ob.location = Vector((x, y, z + sz * 0.28))
        ob.rotation_euler = Euler((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, math.tau)))
        ob.scale = Vector((sx, sy, sz))
        col_shore.objects.link(ob)
        cobble_count += 1

    # 3. Crystal Floating Glacier Ice Shards near shoreline coves & foreground flanks (54 instances)
    ice_count = 0
    # Deterministic hero floating ice floes near shoreline coves (leaving boat & mountain reflections pure!)
    hero_ice_xy = [
        (-10.5, -61.5, 0.45), (-7.8, -58.8, 0.34), (-14.2, -56.5, 0.56),
        (14.2, -57.5, 0.48), (16.8, -53.5, 0.58), (-29.8, -7.8, 0.34),
        (-33.5, -6.5, 0.28), (-9.2, 7.5, 0.38), (-39.0, -3.5, 0.46),
        (-28.0, 142.0, 0.85), (34.0, 148.0, 0.95), (-46.0, 135.0, 0.78),
    ]
    for hx_i, hy_i, hsc in hero_ice_xy:
        me = ice_meshes[ice_count % len(ice_meshes)]
        ob = bpy.data.objects.new(f"Lake_IceFloe_{ice_count:02d}", me)
        ob.location = Vector((hx_i, hy_i, -0.008))
        ob.rotation_euler = Euler((rng.uniform(-0.02, 0.02), rng.uniform(-0.02, 0.02), rng.uniform(0, math.tau)))
        ob.scale = Vector((hsc, hsc * rng.uniform(0.75, 1.15), hsc * 0.95))
        col_shore.objects.link(ob)
        ice_count += 1

    for _ in range(550):
        if ice_count >= 54:
            break
        x = rng.uniform(-80.0, 80.0)
        y = rng.uniform(-62.0, 155.0)
        z = eval_terrain_height(x, y)
        if z > -0.20 or z < -3.5 or abs(x) < 14.0:
            continue
        me = ice_meshes[ice_count % len(ice_meshes)]
        ob = bpy.data.objects.new(f"Lake_IceFloe_{ice_count:02d}", me)
        sc = rng.uniform(0.35, 1.05)
        ob.location = Vector((x, y, -0.008))
        ob.rotation_euler = Euler((rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03), rng.uniform(0, math.tau)))
        ob.scale = Vector((sc, sc * rng.uniform(0.7, 1.2), sc * rng.uniform(0.7, 1.3)))
        col_shore.objects.link(ob)
        ice_count += 1

    # 4. Weathered Shoreline Driftwood Logs (8 instances)
    bm_dw = bmesh.new()
    _add_cyl(bm_dw, (-1.8, 0.0, 0.0), (0.2, 0.12, 0.08), 0.15, 0.10, segs=10, mat_idx=0)
    _add_cyl(bm_dw, (0.2, 0.12, 0.08), (1.9, -0.08, 0.16), 0.10, 0.05, segs=8, mat_idx=0)
    _add_cyl(bm_dw, (0.4, 0.10, 0.10), (1.15, 0.55, 0.38), 0.055, 0.02, segs=6, mat_idx=0)
    me_dw = bpy.data.meshes.new("Shore_Driftwood_Proto")
    bm_dw.to_mesh(me_dw)
    bm_dw.free()
    _smooth_mesh(me_dw)
    me_dw.materials.append(mats["weathered_log"])

    dw_spots = [
        (-8.5, -69.5), (16.8, -68.8), (-22.0, -64.5), (-29.5, -6.5),
        (-36.5, 20.5), (28.0, -58.0), (-48.0, -45.0), (42.0, -35.0),
    ]
    for idx, (dx, dy) in enumerate(dw_spots):
        dz = eval_terrain_height(dx, dy)
        ob = bpy.data.objects.new(f"Shore_Driftwood_{idx:02d}", me_dw)
        ob.location = Vector((dx, dy, dz + 0.07))
        ob.rotation_euler = Euler((0.04, -0.05, rng.uniform(0, math.tau)))
        sc = rng.uniform(0.85, 1.30)
        ob.scale = Vector((sc, sc, sc))
        col_shore.objects.link(ob)

    return {
        "spruce_instances": tree_count,
        "boulder_instances": rock_count,
        "underwater_cobble_instances": cobble_count,
        "ice_instances": ice_count,
    }
