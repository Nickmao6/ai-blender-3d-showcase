# -*- coding: utf-8 -*-
"""
High-Resolution Eroded Alpine Massif, Glacial Cirques & Lake Basin Terrain (Blender 4.5 LTS)
Vectorized NumPy Ridged Multifractal + Directional Arête Folding + Glacial Cirque heightfield.
"""
import bpy
import bmesh
import math
import numpy as np


def _hash2(ix, iy):
    n = (ix * 374761393 + iy * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0x1000000)


def _value_noise_2d(x, y):
    """Fast vectorized 2D quintic-interpolated value noise in [0, 1]."""
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    fx = x - ix
    fy = y - iy
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)

    v00 = _hash2(ix, iy)
    v10 = _hash2(ix + 1, iy)
    v01 = _hash2(ix, iy + 1)
    v11 = _hash2(ix + 1, iy + 1)

    a = v00 + ux * (v10 - v00)
    b = v01 + ux * (v11 - v01)
    return a + uy * (b - a)


def _fbm(x, y, octaves=5, lacunarity=2.05, gain=0.5):
    val = np.zeros_like(x, dtype=np.float64)
    amp = 0.5
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        ca, sa = math.cos(0.55 * i), math.sin(0.55 * i)
        rx = (x * ca - y * sa) * freq
        ry = (x * sa + y * ca) * freq
        val += amp * _value_noise_2d(rx + 17.3 * i, ry - 31.7 * i)
        norm += amp
        amp *= gain
        freq *= lacunarity
    return val / max(norm, 1e-8)


def _ridged_multifractal(x, y, octaves=7, lacunarity=2.12, gain=0.52):
    """Sharp knife-edge alpine arêtes and pyramidal granite facets."""
    sum_val = np.zeros_like(x, dtype=np.float64)
    amp = 0.55
    freq = 1.0
    weight = np.ones_like(x, dtype=np.float64)
    norm = 0.0
    for i in range(octaves):
        ca, sa = math.cos(0.62 * i + 0.2), math.sin(0.62 * i + 0.2)
        rx = (x * ca - y * sa) * freq
        ry = (x * sa + y * ca) * freq
        n = _value_noise_2d(rx + 43.1 * i, ry + 19.7 * i) * 2.0 - 1.0
        signal = 1.0 - np.abs(n)
        signal = signal * signal
        signal *= weight
        weight = np.clip(signal * 1.85, 0.15, 1.0)
        sum_val += signal * amp
        norm += amp
        amp *= gain
        freq *= lacunarity
    return sum_val / max(norm, 1e-8)


def eval_terrain_height(x_in, y_in):
    """Evaluate exact terrain elevation Z(x, y) for both mesh generation & object placement.
    Water level is Z = 0.0.
    """
    scalar = np.ndim(x_in) == 0
    x = np.atleast_1d(np.asarray(x_in, dtype=np.float64))
    y = np.atleast_1d(np.asarray(y_in, dtype=np.float64))

    # 1. Domain warp for authentic tectonic & glacial couloir erosion
    wx = x + 26.0 * (_fbm(x * 0.0048, y * 0.0048, octaves=3) - 0.5)
    wy = y + 26.0 * (_fbm(x * 0.0048 + 11.4, y * 0.0048 - 8.2, octaves=3) - 0.5)

    ridge_macro = _ridged_multifractal(wx * 0.0042, wy * 0.0042, octaves=7)
    ridge_med = _ridged_multifractal(wx * 0.012 + 3.7, wy * 0.012 - 2.1, octaves=5)
    ridge_fine = _ridged_multifractal(x * 0.032, y * 0.032, octaves=4)
    # Down-slope couloir erosion chutes running North-South on mountain faces
    chute_cut = _ridged_multifractal(wx * 0.016 + 5.2, wy * 0.0045, octaves=5)

    z = np.zeros_like(x)

    # 2. Sculpted Pyramidal Alpine Peaks (Kawagarbo / Matterhorn / Valley of the Ten Peaks inspired!)
    # Uses angular star-ridge folding so each summit radiates sharp knife-edge arêtes & planar faces!
    peaks = [
        # (cx, cy, height, rx, ry, rot_deg, sharpness, n_aretes)
        (12.0, 475.0, 246.0, 195.0, 175.0, 16.0, 1.24, 4),    # Hero Central Golden Horn
        (-62.0, 468.0, 182.0, 120.0, 115.0, -28.0, 1.30, 3),  # Hero West Sub-Spire Shoulder
        (82.0, 466.0, 188.0, 125.0, 115.0, 34.0, 1.28, 3),    # Hero East Sub-Spire Shoulder
        (-148.0, 492.0, 214.0, 165.0, 150.0, -19.0, 1.26, 4), # West Flanking Spire
        (162.0, 485.0, 222.0, 170.0, 155.0, 24.0, 1.25, 4),   # East Flanking Needle Peak
        (-285.0, 435.0, 186.0, 175.0, 155.0, -35.0, 1.22, 3), # Left Wing Massif
        (295.0, 445.0, 192.0, 180.0, 160.0, 32.0, 1.22, 3),  # Right Wing Massif
        (-435.0, 535.0, 212.0, 215.0, 185.0, -18.0, 1.20, 4), # Far Left Peak
        (445.0, 545.0, 218.0, 220.0, 190.0, 20.0, 1.20, 4),  # Far Right Peak
    ]

    peak_env = np.zeros_like(x)
    for cx, cy, h, rx, ry, rot, p_sharp, n_ar in peaks:
        ang = math.radians(rot)
        ca, sa = math.cos(ang), math.sin(ang)
        dx = ((x - cx) * ca - (y - cy) * sa) / rx
        dy = ((x - cx) * sa + (y - cy) * ca) / ry
        d_rad = np.sqrt(dx * dx + dy * dy + 1e-6)
        theta = np.arctan2(dy, dx)
        # Star-shaped arête ridge modulation: sharp protruding buttress ridges + concave faces between them!
        arete_wave = np.abs(np.cos(n_ar * 0.5 * theta + 0.35 * ridge_macro))
        eff_d = d_rad * (1.08 - 0.24 * (arete_wave ** 1.6))
        facet = 0.76 * eff_d + 0.24 * (np.abs(dx) * 0.82 + np.abs(dy) * 0.82)
        cone = np.clip(1.0 - facet, 0.0, 1.0) ** p_sharp
        peak_env = np.maximum(peak_env, h * cone)

    # Carve U-shaped Glacial Cirque Amphitheaters + Hanging Glacier Snow Aprons on South Face!
    cirque_apron = np.zeros_like(x)
    for bcx, bcy, bdepth, brx, bry in [
        (-42.0, 412.0, 44.0, 62.0, 64.0),
        (68.0, 415.0, 40.0, 58.0, 62.0),
        (-185.0, 425.0, 34.0, 56.0, 58.0),
        (205.0, 430.0, 36.0, 58.0, 58.0),
    ]:
        bd = ((x - bcx) / brx) ** 2 + ((y - bcy) / bry) ** 2
        cirque = bdepth * np.exp(-bd * 1.45)
        peak_env = np.maximum(0.0, peak_env - cirque)
        # Gentle glacial moraine/snow tongue apron spilling below each cirque bowl (Z ~ 55..95m)
        apron_d = ((x - bcx) / (brx * 0.92)) ** 2 + ((y - (bcy - 48.0)) / 58.0) ** 2
        cirque_apron += 22.0 * np.exp(-apron_d * 1.3)

    # Combine peak envelope with deep tectonic ridged cliffs, sharp crag teeth & down-slope couloirs
    crag_teeth = (ridge_fine - 0.45) * 6.5 * np.clip((peak_env - 45.0) / 95.0, 0.0, 1.0)
    mtn_height = (
        peak_env * (0.62 + 0.48 * ridge_macro + 0.17 * ridge_med + 0.06 * ridge_fine - 0.16 * chute_cut)
        + cirque_apron * (0.75 + 0.25 * ridge_med)
        + crag_teeth
    )
    z += mtn_height

    # 3. Capped Subalpine Valley Flanking Forest Slopes (frame the lake up to Z ~ 82..98m without blocking sky or dawn sun!)
    valley_w = 108.0 + 20.0 * np.sin(y * 0.018)
    side_excess = np.maximum(0.0, np.abs(x) - valley_w)
    flank_raw = (side_excess ** 1.15) * 0.24
    flank_capped = 84.0 * (1.0 - np.exp(-flank_raw / 84.0))
    flank_h = flank_capped * (0.68 + 0.44 * ridge_macro + 0.10 * ridge_med)
    fg_damp = np.clip((y + 95.0) / 85.0, 0.25, 1.0)
    z += flank_h * fg_damp

    # Off-Camera Eastern Dawn Horizon Shadow Ridge (X = +325, Y = -85..+235, Crest Z ~ 68m)
    # Physically shades the lower valley, cabin & lake (Z < 20m) in cool sapphire dawn twilight,
    # while leaving the entire Hero Snow Massif (Y > 330, Z = 45..246m) blazing in fiery golden Alpenglow!
    east_x = ((x - 325.0) / 88.0) ** 2
    east_y = np.maximum(0.0, np.abs(y - 72.0) - 135.0) / 65.0
    east_env = np.exp(-(east_x + east_y * east_y) * 1.25)
    z = np.maximum(z, 68.0 * east_env * (0.84 + 0.22 * ridge_macro))

    # Base undulating subalpine ground & gentle foothill rise behind far shore (Y > 185)
    undul = 3.0 * (_fbm(x * 0.018, y * 0.018, octaves=4) - 0.42)
    back_rise = np.clip((y - 180.0) / 75.0, 0.0, 1.0) ** 1.55 * 28.0 * (0.68 + 0.42 * ridge_med)
    z += undul + back_rise

    # 4. Sculpt the Emerald Glacial Lake Basin (Z < 0.0), Shallow Cobble Shoals & Cabin Peninsula!
    lx = (x - 6.0 * np.sin(y * 0.022)) / (95.0 + 16.0 * np.sin(y * 0.019 + 0.7))
    ly = (y - 58.0) / 126.0
    lake_r = np.sqrt(lx * lx + ly * ly)

    in_lake = np.clip((1.03 - lake_r) / 0.32, 0.0, 1.0)
    shelf = in_lake ** 1.85 * 11.2
    z = z * (1.0 - in_lake * 0.92) - shelf

    # Foreground shallow crystal-clear pebble beach & cobble bar around south shore & jetty (Y = -88..-52, X = -48..+45)
    # Ultra-gentle shallow wading shelf (-0.06m .. -0.42m across Y = -70..-59) so underwater cobbles gleam clearly!
    fg_shore_d = np.exp(-(((x + 1.0) / 44.0) ** 2 + ((y + 65.5) / 18.0) ** 2))
    target_shore_z = (-70.2 - y) * 0.045
    z = z * (1.0 - fg_shore_d * 0.92) + target_shore_z * (fg_shore_d * 0.92)

    # Left-Midground Boathouse Peninsula + Extended Crystal-Clear Shallow Underwater Cobble Shoal!
    # 1) Broad shallow underwater gravel shelf (-0.10m .. -0.45m) under the pier & in front of Close-up 01 camera
    shoal_d = np.exp(-(((x + 21.5) / 19.5) ** 2 + ((y - 0.5) / 17.5) ** 2))
    shoal_target = -0.22 - 0.022 * np.maximum(0.0, x + 25.0) + 0.06 * (_fbm(x * 0.15, y * 0.15, octaves=3) - 0.5)
    z = z * (1.0 - shoal_d * 0.88) + shoal_target * (shoal_d * 0.88)

    # 2) Dry rocky/snowy peninsula promontory for the Boathouse around (-31.5, +6.0) at Z = +1.30m
    pen_d = np.exp(-(((x + 36.5) / 15.5) ** 2 + ((y - 6.5) / 13.5) ** 2))
    pen_z = 1.52 - 0.085 * np.maximum(0.0, x + 33.5)
    z = np.maximum(z, pen_z * pen_d * 1.25 - (1.0 - pen_d) * 3.0)
    plat_d = np.exp(-(((x + 32.5) / 8.5) ** 2 + ((y - 6.0) / 7.5) ** 2))
    z = z * (1.0 - plat_d * 0.85) + 1.25 * (plat_d * 0.85)

    if scalar:
        return float(z[0])
    return z


def build_alpine_terrain_meshes(col, mats):
    """Build ultra-high-resolution meshes + distant mountain ring + lake water body:
    1) Foreground/Valley/Massif Hero Mesh: 740x740 grid -> 1,092,242 triangles
    2) Distant Layered Alpine Horizon Mesh: 360x220 grid -> 157,244 triangles
    3) High-res Shore Pebble Shelf Mesh: 320x220 grid -> 139,722 triangles
    4) Glacial Lake Water Volume Box (for accurate Cycles Volume Absorption & Scatter!)
    """
    objs = {}

    # 1. Main Valley & Hero Massif Terrain (820 x 820 -> 1,341,522 triangles for razor-sharp 4K crags!)
    nx, ny = 820, 820
    u = np.linspace(-1.0, 1.0, nx)
    xs = 540.0 * (0.62 * u + 0.38 * (u ** 3))
    ys = np.linspace(-125.0, 625.0, ny)
    gx, gy = np.meshgrid(xs, ys)
    gz = eval_terrain_height(gx, gy)

    objs["main_terrain"] = _grid_to_mesh_obj(
        "Alpine_Hero_Massif", gx, gy, gz, col, mats["alpine_mountain"]
    )

    # 2. Distant Layered Alpine Horizon Backdrop (Y = 590..1020, X = -880..+880)
    dnx, dny = 360, 220
    dxs = np.linspace(-880.0, 880.0, dnx)
    dys = np.linspace(590.0, 1020.0, dny)
    dgx, dgy = np.meshgrid(dxs, dys)
    rm = _ridged_multifractal(dgx * 0.0028 + 3.1, dgy * 0.0028 - 1.7, octaves=6)
    rd = _ridged_multifractal(dgx * 0.011, dgy * 0.011, octaves=4)
    env = (
        235.0 * np.clip(1.0 - np.sqrt(((dgx + 225.0) / 260.0) ** 2 + ((dgy - 770.0) / 210.0) ** 2), 0.0, 1.0) ** 1.25
        + 242.0 * np.clip(1.0 - np.sqrt(((dgx - 245.0) / 270.0) ** 2 + ((dgy - 785.0) / 215.0) ** 2), 0.0, 1.0) ** 1.25
        + 210.0 * np.clip(1.0 - np.sqrt(((dgx - 10.0) / 340.0) ** 2 + ((dgy - 840.0) / 220.0) ** 2), 0.0, 1.0) ** 1.3
    )
    dgz = np.maximum(-5.0, env * (0.54 + 0.56 * rm + 0.12 * rd) - 18.0)
    objs["distant_range"] = _grid_to_mesh_obj(
        "Alpine_Distant_Range", dgx, dgy, dgz, col, mats["alpine_mountain"]
    )

    # 3. Foreground & Cabin Shore Detailed Pebble Shelf Overlay
    pnx, pny = 320, 220
    pxs = np.linspace(-56.0, 42.0, pnx)
    pys = np.linspace(-86.0, 26.0, pny)
    pgx, pgy = np.meshgrid(pxs, pys)
    base_z = eval_terrain_height(pgx, pgy)
    cobble = 0.038 * (_value_noise_2d(pgx * 4.5, pgy * 4.5) - 0.5)
    # Surface on shallow underwater & wet pebble beaches (-1.85m < Z < +0.28m)
    shelf_mask = np.clip(1.0 - np.abs(base_z + 0.65) / 1.05, 0.0, 1.0)
    pgz = base_z + shelf_mask * (0.028 + cobble) - (1.0 - shelf_mask) * 0.20
    objs["pebble_shelf"] = _grid_to_mesh_obj(
        "Shore_Pebble_Shelf", pgx, pgy, pgz, col, mats["shore_pebble"]
    )

    # 4. Emerald Glacial Lake Water Body (closed volume mesh with Z_top = 0.0, Z_bottom = -16.0)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= 320.0
        v.co.y = v.co.y * 310.0 + 58.0
        v.co.z = 0.0 if v.co.z > 0 else -16.0
    me_w = bpy.data.meshes.new("Emerald_Lake_Water_Mesh")
    bm.to_mesh(me_w)
    bm.free()
    me_w.materials.append(mats["lake_water"])
    ob_w = bpy.data.objects.new("Emerald_Lake_Water", me_w)
    col.objects.link(ob_w)
    objs["water"] = ob_w

    return objs


def _grid_to_mesh_obj(name, gx, gy, gz, col, mat):
    """Fast NumPy foreach_set mesh construction for hundreds of thousands of quads."""
    ny, nx = gz.shape
    n_verts = nx * ny
    n_quads = (nx - 1) * (ny - 1)

    coords = np.column_stack((gx.ravel(), gy.ravel(), gz.ravel())).astype(np.float32)

    r = np.arange(ny - 1, dtype=np.int32)[:, None] * nx
    c = np.arange(nx - 1, dtype=np.int32)[None, :]
    v0 = (r + c).ravel()
    v1 = v0 + 1
    v2 = v0 + nx + 1
    v3 = v0 + nx
    loops = np.column_stack((v0, v1, v2, v3)).ravel().astype(np.int32)
    loop_starts = np.arange(0, n_quads * 4, 4, dtype=np.int32)
    loop_totals = np.full(n_quads, 4, dtype=np.int32)

    me = bpy.data.meshes.new(name + "_Mesh")
    me.vertices.add(n_verts)
    me.vertices.foreach_set("co", coords.ravel())
    me.loops.add(n_quads * 4)
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(n_quads)
    me.polygons.foreach_set("loop_start", loop_starts)
    me.polygons.foreach_set("loop_total", loop_totals)
    me.polygons.foreach_set("use_smooth", np.ones(n_quads, dtype=bool))
    me.update(calc_edges=True)
    me.materials.append(mat)

    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob
