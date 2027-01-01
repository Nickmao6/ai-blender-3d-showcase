# -*- coding: utf-8 -*-
"""
Jiangnan Wupeng Boats (乌篷船 + 竹编船篷 + 船头铜风灯), Weeping Willows (垂柳 + 数千细长柳叶实例),
Waterside Stone Furniture & Wine Jars, Distant Multi-Tiered Pagoda & Misty Mountains,
and Blue-Hour Sky + Distant Volumetric Mist (>= 12m from main camera).
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix
from scene_bridge_canal import (
    canal_center_x,
    canal_tangent_yaw,
    CANAL_HALF_W,
    BRIDGE_Y,
    set_smooth,
    get_or_make_col,
    link_instance,
    make_beveled_box_mesh,
)


def _bm_box(bm, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, rx=0.0, ry=0.0, rz=0.0, mat_idx=0, bev=0.0):
    g = bmesh.ops.create_cube(bm, size=1.0)
    vs = g["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=vs)
    if rx or ry or rz:
        rm = Matrix.Rotation(rz, 3, "Z") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X")
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rm, verts=vs)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=vs)
    vset = set(vs)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
    if bev > 0:
        es = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=es, offset=min(bev, min(sx, sy, sz) * 0.25), segments=1, affect="EDGES")


def make_wupeng_boat_mesh(name, mat_hull, mat_bamboo, mat_wood, mat_brass, mat_glow):
    """Authentic Jiangnan Wupeng Boat (乌篷船): curved planked hull, upturned bow/stern,
    arched woven split-bamboo canopy with bamboo ribs, sculling oar (摇橹), and brass bow wind-lantern."""
    bm = bmesh.new()
    L = 5.40
    half_L = L * 0.5
    ny, nu = 28, 14

    # 1. Curved wooden hull shell (outer & inner thickness)
    outer_rings, inner_rings = [], []
    for iy in range(ny + 1):
        v = (iy / ny) * 2.0 - 1.0  # -1 stern, +1 bow
        yy = v * half_L
        # Smooth pointed bow/stern profile & rocker sheer lift
        beam = 0.64 * max(0.08, (1.0 - abs(v) ** 2.35))
        rocker_z = 0.26 * (abs(v) ** 2.6) - 0.12
        gunwale_z = rocker_z + 0.36 + 0.12 * (abs(v) ** 2.2)
        ro, ri = [], []
        for iu in range(nu + 1):
            u = (iu / nu) * 2.0 - 1.0  # -1 port to +1 starboard
            xx_o = u * beam
            zz_o = rocker_z + (gunwale_z - rocker_z) * (abs(u) ** 1.75)
            thick = 0.038
            xx_i = u * max(0.02, beam - thick)
            zz_i = zz_o + thick * (1.0 - 0.65 * abs(u))
            ro.append(bm.verts.new((xx_o, yy, zz_o)))
            ri.append(bm.verts.new((xx_i, yy, zz_i)))
        outer_rings.append(ro)
        inner_rings.append(ri)

    for iy in range(ny):
        for iu in range(nu):
            f1 = bm.faces.new([outer_rings[iy][iu], outer_rings[iy + 1][iu], outer_rings[iy + 1][iu + 1], outer_rings[iy][iu + 1]])
            f2 = bm.faces.new([inner_rings[iy][iu + 1], inner_rings[iy + 1][iu + 1], inner_rings[iy + 1][iu], inner_rings[iy][iu]])
            f1.material_index = 0
            f2.material_index = 0
        # Gunwale rim faces along u=0 and u=nu
        fg1 = bm.faces.new([outer_rings[iy][0], inner_rings[iy][0], inner_rings[iy + 1][0], outer_rings[iy + 1][0]])
        fg2 = bm.faces.new([outer_rings[iy + 1][nu], inner_rings[iy + 1][nu], inner_rings[iy][nu], outer_rings[iy][nu]])
        fg1.material_index = 2
        fg2.material_index = 2

    # Deck floorboards, bow/stern platforms & cross thwarts
    _bm_box(bm, 0.92, 3.30, 0.035, 0.0, 0.0, 0.06, mat_idx=2, bev=0.006)
    _bm_box(bm, 0.56, 0.95, 0.04, 0.0, 1.95, 0.24, rx=0.08, mat_idx=2, bev=0.008)
    _bm_box(bm, 0.56, 0.95, 0.04, 0.0, -1.95, 0.24, rx=-0.08, mat_idx=2, bev=0.008)
    for ty in (-1.35, -0.55, 0.55, 1.35):
        _bm_box(bm, 1.12, 0.16, 0.045, 0.0, ty, 0.24, mat_idx=2, bev=0.008)

    # 2. Iconic Arched Woven Split-Bamboo Canopy (竹篾拱篷 + 外箍竹肋条)
    can_y0, can_y1 = -1.18, 1.12
    nc_y, nc_u = 18, 16
    c_out, c_in = [], []
    for iy in range(nc_y + 1):
        yy = can_y0 + (can_y1 - can_y0) * (iy / nc_y)
        # Subtle barrel crown higher in middle
        crown = 1.0 + 0.05 * math.sin(math.pi * iy / nc_y)
        ro, ri = [], []
        for iu in range(nc_u + 1):
            ang = -math.pi * 0.48 + math.pi * 0.96 * (iu / nc_u)
            rx_c = 0.58 * math.sin(ang)
            rz_c = 0.24 + 0.66 * crown * math.cos(ang)
            ro.append(bm.verts.new((rx_c, yy, rz_c)))
            ri.append(bm.verts.new((rx_c * 0.95, yy, rz_c - 0.025)))
        c_out.append(ro)
        c_in.append(ri)
    for iy in range(nc_y):
        for iu in range(nc_u):
            fo = bm.faces.new([c_out[iy][iu], c_out[iy + 1][iu], c_out[iy + 1][iu + 1], c_out[iy][iu + 1]])
            fi = bm.faces.new([c_in[iy][iu + 1], c_in[iy + 1][iu + 1], c_in[iy + 1][iu], c_in[iy][iu]])
            fo.material_index = 1
            fi.material_index = 1
    for iu in range(nc_u):
        for end_i, sgn in ((0, 1), (nc_y, -1)):
            verts = [c_out[end_i][iu], c_out[end_i][iu + 1], c_in[end_i][iu + 1], c_in[end_i][iu]]
            f = bm.faces.new(verts if sgn > 0 else verts[::-1])
            f.material_index = 2

    # Arched bamboo hoop ribs binding the canopy
    for ir in range(7):
        ry = can_y0 + (can_y1 - can_y0) * (ir / 6.0)
        for iu in range(nc_u):
            a0 = -math.pi * 0.48 + math.pi * 0.96 * ((iu + 0.5) / nc_u)
            rx_r = 0.595 * math.sin(a0)
            rz_r = 0.24 + 0.68 * math.cos(a0)
            _bm_box(bm, 0.11, 0.032, 0.022, rx_r, ry, rz_r, ry=a0, mat_idx=2)

    # 3. Traditional Stern Sculling Oar (长摇橹) resting along stern port side
    _bm_box(bm, 0.055, 2.55, 0.055, -0.34, -2.35, 0.42, rx=0.14, rz=0.10, mat_idx=2, bev=0.01)
    _bm_box(bm, 0.17, 1.05, 0.022, -0.44, -3.55, 0.24, rx=0.14, rz=0.10, mat_idx=2, bev=0.005)
    # Conical woven bamboo fisherman's rain-hat (江南竹编斗笠) resting on forward canopy/deck
    g_hat = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=True, segments=20, radius1=0.28, radius2=0.015, depth=0.14)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(0.18, 3, "Y"), verts=g_hat["verts"])
    bmesh.ops.translate(bm, vec=(-0.14, 1.52, 0.34), verts=g_hat["verts"])
    vhat = set(g_hat["verts"])
    for f in bm.faces:
        if all(v in vhat for v in f.verts):
            f.material_index = 1

    # 4. Bow Curved Wooden Lantern Hook & Caged Warm Brass Wind-Lantern (船头铜框防风马灯)
    _bm_box(bm, 0.04, 0.04, 0.62, 0.18, 2.24, 0.62, rx=-0.22, mat_idx=2, bev=0.006)
    _bm_box(bm, 0.035, 0.28, 0.035, 0.18, 2.38, 0.90, rx=0.15, mat_idx=2, bev=0.005)
    lx, ly, lz = 0.18, 2.48, 0.72
    # Brass top pagoda cap & bottom base
    g_top = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.135, radius2=0.025, depth=0.080)
    bmesh.ops.translate(bm, vec=(lx, ly, lz + 0.115), verts=g_top["verts"])
    g_bot = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.078, radius2=0.095, depth=0.038)
    bmesh.ops.translate(bm, vec=(lx, ly, lz - 0.10), verts=g_bot["verts"])
    # Glowing warm glass flame core (slightly tapered cylinder inside brass cage)
    g_core = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.056, radius2=0.064, depth=0.155)
    bmesh.ops.translate(bm, vec=(lx, ly, lz), verts=g_core["verts"])
    top_set, bot_set, core_set = set(g_top["verts"]), set(g_bot["verts"]), set(g_core["verts"])
    for f in bm.faces:
        if all(v in top_set for v in f.verts) or all(v in bot_set for v in f.verts):
            f.material_index = 3
        elif all(v in core_set for v in f.verts):
            f.material_index = 4
    # 6 delicate brass protective cage wires around the glass core
    for k_c in range(6):
        ca = k_c * math.pi / 3.0
        _bm_box(bm, 0.010, 0.010, 0.18, lx + 0.072 * math.cos(ca), ly + 0.072 * math.sin(ca), lz, mat_idx=3)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    for _m in (mat_hull, mat_bamboo, mat_wood, mat_brass, mat_glow):
        me.materials.append(_m)
    return me


def make_willow_branch_strand_mesh(name, length_z=2.85, n_leaves=72, mat_bark=None, mat_leaf=None, seed=1):
    """Gracefully drooping weeping-willow pendulous twig (垂柳柔美下垂丝绦) bearing dozens of 3D lanceolate leaves."""
    rng = random.Random(seed)
    bm = bmesh.new()
    # Thin curved twig hanging from (0,0,0) downward to z = -length_z with gentle breeze sway
    n_seg = 12
    sway_x = rng.uniform(0.18, 0.42) * (1 if seed % 2 == 0 else -1)
    sway_y = rng.uniform(0.15, 0.35)

    def twig_pt(t):
        return Vector((
            sway_x * (t ** 1.65) + 0.04 * math.sin(t * 7.0 + seed),
            sway_y * (t ** 1.55) + 0.04 * math.cos(t * 6.0 + seed),
            -length_z * t,
        ))

    rings = []
    for i in range(n_seg + 1):
        t = i / n_seg
        c = twig_pt(t)
        rad = 0.011 * (1.0 - 0.72 * t)
        ring = []
        for k in range(5):
            a = 2.0 * math.pi * k / 5.0
            ring.append(bm.verts.new((c.x + rad * math.cos(a), c.y + rad * math.sin(a), c.z)))
        rings.append(ring)
    for i in range(n_seg):
        for k in range(5):
            kn = (k + 1) % 5
            f = bm.faces.new([rings[i][k], rings[i][kn], rings[i + 1][kn], rings[i + 1][k]])
            f.material_index = 0

    # Lanceolate 3D curved willow leaves (8-face curved blade per leaf -> rich organic silhouette)
    for il in range(n_leaves):
        t = 0.08 + 0.91 * (il / max(1, n_leaves - 1))
        base = twig_pt(t)
        az = il * 2.39996 + rng.uniform(-0.25, 0.25)  # golden-angle spiral around twig
        droop = 1.05 + rng.uniform(-0.22, 0.22)       # leaves hang softly downward
        lf_len = rng.uniform(0.13, 0.19)
        lf_w = rng.uniform(0.016, 0.024)
        rm = Matrix.Rotation(az, 3, "Z") @ Matrix.Rotation(droop, 3, "Y")

        # 4-segment tapered curved willow leaf blade
        pts_l, pts_r = [], []
        for s_i, (st, wf, zc) in enumerate(((0.0, 0.15, 0.0), (0.30, 1.0, 0.010), (0.68, 0.72, 0.004), (1.0, 0.04, -0.016))):
            lx = st * lf_len
            ly = wf * lf_w
            pts_l.append(bm.verts.new(base + (rm @ Vector((lx, -ly, zc)))))
            pts_r.append(bm.verts.new(base + (rm @ Vector((lx, ly, zc)))))
        for s_i in range(3):
            f = bm.faces.new([pts_l[s_i], pts_r[s_i], pts_r[s_i + 1], pts_l[s_i + 1]])
            f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    for _m in (mat_bark, mat_leaf):
        me.materials.append(_m)
    return me


def make_willow_trunk_mesh(name, lean_x=1.45, lean_y=0.35, height=4.4, mat_bark=None, seed=10):
    """Gnarled Jiangnan waterside willow trunk + primary scaffold boughs using twist-free Parallel Transport (Bishop) frames."""
    rng = random.Random(seed)
    bm = bmesh.new()

    def add_limb(pts, r0, r1, n_sides=16, root_flare=False):
        rings = []
        u_ax = None
        for idx, p in enumerate(pts):
            t = idx / max(1, len(pts) - 1)
            # Natural taper + organic root flare swelling near ground (t < 0.18)
            rr = r0 * ((1.0 - t) ** 0.72) + r1 * (t ** 0.72)
            if root_flare and t < 0.20:
                rr += 0.13 * ((1.0 - t / 0.20) ** 2.2)

            if idx == 0:
                tang = (pts[1] - pts[0]).normalized()
            elif idx == len(pts) - 1:
                tang = (pts[-1] - pts[-2]).normalized()
            else:
                tang = (pts[idx + 1] - pts[idx - 1]).normalized()

            # Smooth Parallel-Transport frame: zero sudden 90-degree flips or kinks!
            if u_ax is None:
                ref = Vector((0, 1, 0)) if abs(tang.y) < 0.85 else Vector((1, 0, 0))
                u_ax = tang.cross(ref).normalized()
            else:
                proj = u_ax - tang * u_ax.dot(tang)
                if proj.length > 1e-5:
                    u_ax = proj.normalized()
            v_ax = tang.cross(u_ax).normalized()

            ring = []
            for s in range(n_sides):
                ang = 2.0 * math.pi * s / n_sides
                root_lobe = (0.14 * ((1.0 - t / 0.25) ** 2) * math.cos(5 * ang + seed)) if (root_flare and t < 0.25) else 0.0
                flute = 1.0 + 0.055 * math.sin(4 * ang + t * 3.5) + root_lobe
                pt = p + (u_ax * math.cos(ang) + v_ax * math.sin(ang)) * (rr * flute)
                ring.append(bm.verts.new(pt))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for s in range(n_sides):
                sn = (s + 1) % n_sides
                bm.faces.new([rings[i][s], rings[i][sn], rings[i + 1][sn], rings[i + 1][s]])
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    # High-resolution 28-segment smooth S-curved leaning willow trunk
    n_t = 28
    trunk_pts = []
    for i in range(n_t):
        t = i / (n_t - 1)
        # Smooth cubic ease-in-out curve leaning gracefully out toward canal water
        ease = (t ** 1.45)
        px = lean_x * ease + 0.08 * math.sin(t * math.pi * 1.4)
        py = lean_y * (t ** 1.2) + 0.06 * math.sin(t * math.pi)
        pz = -0.06 + height * 0.64 * (t ** 0.94)
        trunk_pts.append(Vector((px, py, pz)))
    add_limb(trunk_pts, 0.31, 0.155, n_sides=18, root_flare=True)

    # 6 spreading scaffold boughs arching organically from upper trunk (starting slightly inside trunk for seamless union)
    tip_anchors = []
    for b_i in range(6):
        attach_idx = max(18, n_t - 7 + (b_i % 4))
        base_p = trunk_pts[attach_idx]
        ang = -0.92 + 1.84 * (b_i / 5.0) + rng.uniform(-0.10, 0.10)
        reach = rng.uniform(1.55, 2.30)
        lift = rng.uniform(1.25, 1.95)
        dx = math.cos(ang) * reach * (1.0 if lean_x >= 0 else -1.0)
        dy = math.sin(ang) * reach + lean_y * 0.35
        b_pts = []
        n_bs = 14
        for s in range(n_bs):
            st = s / (n_bs - 1)
            bp = base_p + Vector((
                dx * (st ** 1.12),
                dy * (st ** 1.08),
                lift * math.sin(st * math.pi * 0.70),
            ))
            b_pts.append(bp)
            if s in (6, 9, 11, 13):
                tip_anchors.append(bp.copy())
        add_limb(b_pts, 0.135, 0.032, n_sides=12, root_flare=False)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    if mat_bark:
        me.materials.append(mat_bark)
    return me, tip_anchors


def make_distant_pagoda_mesh(name, tiers=7, mat_wall=None, mat_tile=None, mat_gold=None):
    """Multi-tiered octagonal Jiangnan flying-eave ancient pagoda (远景重檐飞檐古塔) for misty horizon."""
    bm = bmesh.new()
    z_cur = 0.0
    for t in range(tiers):
        scale_t = 1.0 - 0.10 * t
        r_body = 2.65 * scale_t
        h_body = 2.65 * (1.0 - 0.06 * t)
        # Octagonal tower body
        g_b = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=r_body, radius2=r_body * 0.95, depth=h_body)
        bmesh.ops.translate(bm, vec=(0, 0, z_cur + h_body * 0.5), verts=g_b["verts"])
        vb = set(g_b["verts"])
        for f in bm.faces:
            if all(v in vb for v in f.verts):
                f.material_index = 0
        z_cur += h_body
        # Wide upturned octagonal flying eave skirt + 8 corner spur tips
        r_eave = r_body * 1.62
        g_e = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=r_eave, radius2=r_body * 0.88, depth=0.78 * scale_t)
        bmesh.ops.translate(bm, vec=(0, 0, z_cur + 0.32 * scale_t), verts=g_e["verts"])
        ve = set(g_e["verts"])
        for f in bm.faces:
            if all(v in ve for v in f.verts):
                f.material_index = 1
        for c_i in range(8):
            ca = (c_i + 0.5) * (2.0 * math.pi / 8.0)
            _bm_box(
                bm, 0.55 * scale_t, 0.16 * scale_t, 0.24 * scale_t,
                r_eave * 0.98 * math.cos(ca), r_eave * 0.98 * math.sin(ca), z_cur + 0.25 * scale_t,
                ry=-0.48, rz=ca, mat_idx=1
            )
        z_cur += 0.52 * scale_t

    # Tall bronze pagoda spire finial (塔刹)
    g_sp = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.45, radius2=0.04, depth=3.8)
    bmesh.ops.translate(bm, vec=(0, 0, z_cur + 1.9), verts=g_sp["verts"])
    vsp = set(g_sp["verts"])
    for f in bm.faces:
        if all(v in vsp for v in f.verts):
            f.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    for _m in (mat_wall, mat_tile, mat_gold):
        me.materials.append(_m)
    return me


def build_boats_willows_and_props(mats):
    col_props = get_or_make_col("04_Boats_Willows_Props")
    rng = random.Random(202612)

    # 1. Wupeng Boats (4 detailed boats moored & gliding under the stone arch bridge)
    boat_proto = make_wupeng_boat_mesh(
        "Proto_WupengBoat",
        mats["carved_wood"],
        mats["bamboo_weave"],
        mats["aged_wood"],
        mats["gold_brass"],
        mats["wind_lantern_glow"],
    )
    # Boat placements: (x, y, z, rot_z, light_energy) with authentic -0.055m waterline draft
    # Boat 0: Moored near foreground left dock (Y = -4.2), angled gently into canal
    # Boat 1: HERO boat emerging gracefully from the stone arch bridge (Y = 12.15, X = 0.58) -> star of Panorama & Close-up 01!
    # Boat 2: Moored along right bank tea-house (Y = 5.8, X = +3.55)
    # Boat 3: Beyond the bridge in misty mid-far canal (Y = 26.5, X = -2.25)
    boat_placements = [
        (canal_center_x(-4.2) - 2.95, -4.2, -0.055, -0.16, 15.0),
        (0.52, 11.45, -0.055, 2.84, 18.0),   # Bow (+Y rotated by ~163 deg) gliding comfortably in front of stone arch!
        (canal_center_x(5.8) + 3.55, 5.8, -0.055, 3.04, 13.0),
        (canal_center_x(26.5) - 2.25, 26.5, -0.055, 0.14, 14.0),
    ]
    for bi, (bx, by, bz, brz, l_en) in enumerate(boat_placements):
        link_instance(col_props, f"WupengBoat_{bi}", boat_proto, loc=(bx, by, bz), rot=(0.012 * ((bi % 2) * 2 - 1), 0.0, brz))
        # Warm 2300K point light gently offset from bow wind-lantern for golden deck & water shimmer
        rm = Matrix.Rotation(brz, 3, "Z")
        lp = Vector((bx, by, bz)) + (rm @ Vector((0.24, 2.58, 0.70)))
        ld = bpy.data.lights.new(f"Light_BoatLantern_{bi}", type="POINT")
        ld.color = (1.0, 0.44, 0.11)
        ld.energy = l_en
        ld.shadow_soft_size = 0.16
        lo = bpy.data.objects.new(f"Light_BoatLantern_{bi}", ld)
        lo.location = lp
        col_props.objects.link(lo)

    # 2. Weeping Willow Trees (垂柳: 5 trees framing foreground corners & canal banks with zero bridge/building collision)
    strand_protos = [
        make_willow_branch_strand_mesh(
            f"Proto_WillowStrand_{i}",
            length_z=2.55 + 0.30 * (i % 3),
            n_leaves=78,
            mat_bark=mats["willow_bark"],
            mat_leaf=mats["willow_leaf"],
            seed=700 + i,
        )
        for i in range(5)
    ]
    trunk_L, anchors_L = make_willow_trunk_mesh("Proto_WillowTrunk_LeanR", lean_x=1.45, lean_y=0.22, height=4.6, mat_bark=mats["willow_bark"], seed=11)
    trunk_R, anchors_R = make_willow_trunk_mesh("Proto_WillowTrunk_LeanL", lean_x=-1.45, lean_y=0.22, height=4.6, mat_bark=mats["willow_bark"], seed=22)

    # Carved octagonal bluestone tree-pit curb (青石树池围栏) grounding every waterside willow naturally onto the stone bank
    bm_pit = bmesh.new()
    for s_p in range(8):
        a0 = s_p * math.pi / 4.0
        a1 = (s_p + 1) * math.pi / 4.0
        mx_p = 0.52 * math.cos(a0 + math.pi / 8.0)
        my_p = 0.52 * math.sin(a0 + math.pi / 8.0)
        _bm_box(bm_pit, 0.44, 0.14, 0.18, mx_p, my_p, 0.09, rz=a0 + math.pi * 0.625, mat_idx=0, bev=0.018)
    bmesh.ops.recalc_face_normals(bm_pit, faces=bm_pit.faces[:])
    pit_proto = bpy.data.meshes.new("Proto_StoneTreePit")
    bm_pit.to_mesh(pit_proto)
    bm_pit.free()
    set_smooth(pit_proto)
    pit_proto.materials.append(mats["bluestone_wet"])

    # Carefully placed so foreground left/right willows delicately frame only top corners (~10-12%) and NEVER collide with stone bridge!
    willow_specs = [
        (-1,  -8.4,  0.08, 0.92),  # Foreground left bank: subtle willow tips at top-left edge
        ( 1, -10.4, -0.10, 1.32),  # Foreground right bank (behind Cam_03 so Close-up 02 is 100% unobstructed!)
        (-1,   8.3,  0.16, 1.05),  # Left bank between Hero Pavilion and Bridge dock (zero bridge balustrade intersection!)
        ( 1,  19.8, -0.12, 0.90),  # Right bank peacefully behind stone bridge
        (-1,  32.2,  0.06, 0.85),  # Mid-distance left bank
    ]
    for wi, (side, wy, w_rot, bank_off) in enumerate(willow_specs):
        cx = canal_center_x(wy)
        wx = cx + side * (CANAL_HALF_W + bank_off)
        wz = 0.98
        link_instance(col_props, f"Willow_StonePit_{wi}", pit_proto, loc=(wx, wy, wz), rot=(0, 0, w_rot))
        t_me = trunk_L if side < 0 else trunk_R
        t_anc = anchors_L if side < 0 else anchors_R
        link_instance(col_props, f"Willow_Trunk_{wi}", t_me, loc=(wx, wy, wz + 0.04), rot=(0, 0, w_rot))
        rm_w = Matrix.Rotation(w_rot, 3, "Z")
        for ai, anc in enumerate(t_anc):
            for sub in range(2):
                jitter = Vector((rng.uniform(-0.30, 0.30), rng.uniform(-0.30, 0.30), rng.uniform(-0.08, 0.18)))
                sp = Vector((wx, wy, wz)) + (rm_w @ (anc + jitter))
                proto_s = strand_protos[(wi + ai + sub) % len(strand_protos)]
                link_instance(
                    col_props,
                    f"Willow_Strand_{wi}_{ai}_{sub}",
                    proto_s,
                    loc=sp,
                    rot=(rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), rng.uniform(0, math.tau)),
                    scale=(1.0, 1.0, rng.uniform(0.84, 1.12)),
                )

    # 3. Waterside Stone Tables, Stools & Shaoxing Ceramic Wine Jars (石桌石凳与酒坛盆栽)
    bm_jar = bmesh.new()
    prof_jar = [(0.11, 0.0), (0.18, 0.14), (0.20, 0.28), (0.14, 0.40), (0.09, 0.45), (0.11, 0.48)]
    j_rings = []
    for rad, pz in prof_jar:
        j_rings.append([bm.verts.new((rad * math.cos(a), rad * math.sin(a), pz)) for a in [2 * math.pi * k / 16 for k in range(16)]]
                       if False else [])
    # Clean 16-seg revolved wine jar
    bm_jar.free()
    bm_jar = bmesh.new()
    j_rings = []
    for rad, pz in prof_jar:
        ring = [bm_jar.verts.new((rad * math.cos(2 * math.pi * k / 16), rad * math.sin(2 * math.pi * k / 16), pz)) for k in range(16)]
        j_rings.append(ring)
    for i in range(len(j_rings) - 1):
        for k in range(16):
            kn = (k + 1) % 16
            bm_jar.faces.new([j_rings[i][k], j_rings[i][kn], j_rings[i + 1][kn], j_rings[i + 1][k]])
    bm_jar.faces.new(j_rings[0][::-1])
    bm_jar.faces.new(j_rings[-1])
    bmesh.ops.recalc_face_normals(bm_jar, faces=bm_jar.faces[:])
    jar_proto = bpy.data.meshes.new("Proto_WineJar")
    bm_jar.to_mesh(jar_proto)
    bm_jar.free()
    set_smooth(jar_proto)
    jar_proto.materials.append(mats["ceramic_jar"])

    bm_tbl = bmesh.new()
    g1 = bmesh.ops.create_cone(bm_tbl, cap_ends=True, cap_tris=False, segments=24, radius1=0.48, radius2=0.48, depth=0.07)
    bmesh.ops.translate(bm_tbl, vec=(0, 0, 0.66), verts=g1["verts"])
    g2 = bmesh.ops.create_cone(bm_tbl, cap_ends=True, cap_tris=False, segments=16, radius1=0.22, radius2=0.16, depth=0.63)
    bmesh.ops.translate(bm_tbl, vec=(0, 0, 0.315), verts=g2["verts"])
    bmesh.ops.recalc_face_normals(bm_tbl, faces=bm_tbl.faces[:])
    tbl_proto = bpy.data.meshes.new("Proto_StoneTable")
    bm_tbl.to_mesh(tbl_proto)
    bm_tbl.free()
    set_smooth(tbl_proto)
    tbl_proto.materials.append(mats["bluestone_wet"])

    bm_stl = bmesh.new()
    gs = bmesh.ops.create_cone(bm_stl, cap_ends=True, cap_tris=False, segments=16, radius1=0.17, radius2=0.17, depth=0.38)
    bmesh.ops.translate(bm_stl, vec=(0, 0, 0.19), verts=gs["verts"])
    bmesh.ops.recalc_face_normals(bm_stl, faces=bm_stl.faces[:])
    stool_proto = bpy.data.meshes.new("Proto_StoneStool")
    bm_stl.to_mesh(stool_proto)
    bm_stl.free()
    set_smooth(stool_proto)
    stool_proto.materials.append(mats["bluestone_wet"])

    # Place stone tables & wine jar clusters along riverside walkways
    for ti, (side, ty) in enumerate(((-1, -8.5), (1, 0.8), (-1, 8.2), (1, 25.0))):
        tx = canal_center_x(ty) + side * (CANAL_HALF_W + 1.15)
        link_instance(col_props, f"StoneTable_{ti}", tbl_proto, loc=(tx, ty, 1.02))
        for si in range(3):
            sa = si * 2.1 + ti
            link_instance(col_props, f"StoneStool_{ti}_{si}", stool_proto, loc=(tx + 0.68 * math.cos(sa), ty + 0.68 * math.sin(sa), 1.02))
    for ji, (side, jy) in enumerate(((-1, 2.2), (-1, 6.8), (1, 9.2), (-1, 20.5), (1, 21.2))):
        jx = canal_center_x(jy) + side * (CANAL_HALF_W + 1.42)
        for sub in range(3):
            link_instance(
                col_props, f"WineJar_{ji}_{sub}", jar_proto,
                loc=(jx + rng.uniform(-0.25, 0.25), jy + sub * 0.36, 1.02),
                scale=(1.0, 1.0, rng.uniform(0.88, 1.12)),
            )

    return col_props


def build_horizon_sky_and_mist(mats):
    """Build Distant Multi-Tiered Pagoda, Layered Misty Jiangnan Hills, Blue-Hour Nishita Sky,
    and Distant Mist Box strictly >= 16m away from main camera (never fogging foreground/midground)."""
    col_env = get_or_make_col("05_Horizon_Sky_And_Mist")

    # 1. Multi-Tiered Flying-Eave Ancient Pagoda Seated Firmly on a Misty Hillside Headland (远景山麓重檐古塔，带坚实山丘台基绝不悬空)
    pagoda_me = make_distant_pagoda_mesh("Mesh_DistantPagoda", tiers=7, mat_wall=mats["white_wall"], mat_tile=mats["roof_tile"], mat_gold=mats["gold_brass"])
    py_pag = 108.0
    px_pag = canal_center_x(py_pag) - 7.6  # Perched on left-bank hillside overlooking far river bend, rising above bridge skyline
    # Build solid stone terrace & wooded hillock mound underneath pagoda down to Z=-1.5m
    bm_hill = bmesh.new()
    g_h = bmesh.ops.create_icosphere(bm_hill, subdivisions=3, radius=1.0)
    for v in g_h["verts"]:
        v.co.x *= 24.0
        v.co.y *= 18.0
        v.co.z = max(-1.6, v.co.z * 6.8 + 0.6)
    me_hill = bpy.data.meshes.new("Mesh_PagodaHillock")
    bm_hill.to_mesh(me_hill)
    bm_hill.free()
    set_smooth(me_hill)
    me_hill.materials.append(mats["mountain"])
    link_instance(col_env, "Pagoda_Misty_Hillock", me_hill, loc=(px_pag - 2.5, py_pag + 1.5, 0.0))

    pag_base_proto = make_beveled_box_mesh("Proto_PagodaTerrace", 8.8, 8.8, 3.2, bevel_w=0.08, segs=2, mat=mats["bluestone_wet"], noise_amp=0.01)
    link_instance(col_env, "Pagoda_Stone_Terrace", pag_base_proto, loc=(px_pag, py_pag, 4.6))
    link_instance(col_env, "Distant_Ancient_Pagoda", pagoda_me, loc=(px_pag, py_pag, 6.1), rot=(0, 0, 0.22), scale=(1.05, 1.05, 1.05))
    for pt_z in (13.5, 19.5):
        ld = bpy.data.lights.new(f"Light_Pagoda_{int(pt_z)}", type="POINT")
        ld.color = (1.0, 0.48, 0.14)
        ld.energy = 45.0
        ld.shadow_soft_size = 0.8
        lo = bpy.data.objects.new(f"Light_Pagoda_{int(pt_z)}", ld)
        lo.location = (px_pag, py_pag - 0.8, pt_z)
        col_env.objects.link(lo)

    # 2. Three Layered Jiangnan Ink-Wash Distant Mountain Ridges (自然舒缓的层叠烟雨远山，避免尖锐正弦波)
    ridge_configs = [
        ("Mountain_Layer1_Mid", 132.0, 110.0, 14.5, 0.032, 0.6),
        ("Mountain_Layer2_Far", 172.0, 150.0, 23.0, 0.024, 2.1),
        ("Mountain_Layer3_Horizon", 218.0, 195.0, 34.0, 0.018, 3.8),
    ]
    for rname, y_c, half_wx, peak_h, freq, phase in ridge_configs:
        bm_m = bmesh.new()
        nx_m, ny_m = 112, 18
        grid = []
        for iy in range(ny_m + 1):
            ty = iy / ny_m
            yy = y_c - 26.0 + ty * 52.0
            prof = math.sin(ty * math.pi) ** 0.80
            row = []
            for ix in range(nx_m + 1):
                xx = -half_wx + 2.0 * half_wx * (ix / nx_m)
                h = (
                    0.42 * math.sin(xx * freq + phase)
                    + 0.31 * math.cos(xx * freq * 1.73 - phase * 1.1)
                    + 0.18 * math.sin(xx * freq * 3.17 + 0.9)
                    + 0.09 * math.cos(xx * freq * 5.8 - 0.4)
                    + 0.72
                )
                zz = -1.2 + max(0.0, h) * peak_h * prof
                row.append(bm_m.verts.new((xx, yy, zz)))
            grid.append(row)
        for iy in range(ny_m):
            for ix in range(nx_m):
                bm_m.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]])
        me_m = bpy.data.meshes.new(f"Mesh_{rname}")
        bm_m.to_mesh(me_m)
        bm_m.free()
        set_smooth(me_m)
        me_m.materials.append(mats["mountain"])
        link_instance(col_env, rname, me_m)

    # 3. Blue-Hour Nishita Sky + Soft Indigo Skylight Fill (浓郁暮色蓝调时刻，强化冷暖对比)
    sc = bpy.context.scene
    world = bpy.data.worlds.get("World_JiangnanBlueHour") or bpy.data.worlds.new("World_JiangnanBlueHour")
    sc.world = world
    world.use_nodes = True
    wnt = world.node_tree
    wnt.nodes.clear()

    w_out = wnt.nodes.new("ShaderNodeOutputWorld")
    w_out.location = (620, 0)
    w_bg = wnt.nodes.new("ShaderNodeBackground")
    w_bg.location = (380, 0)
    w_bg.inputs["Strength"].default_value = 0.68

    sky = wnt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = "NISHITA"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(1.2)
    sky.sun_rotation = math.radians(152.0)
    sky.air_density = 1.40
    sky.dust_density = 1.10
    sky.ozone_density = 3.4  # Rich twilight cobalt-indigo blue-hour sky
    sky.location = (-160, 80)

    mix_sky = wnt.nodes.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    mix_sky.blend_type = "MULTIPLY"
    mix_sky.inputs["Factor"].default_value = 0.56
    mix_sky.inputs["B"].default_value = (0.40, 0.58, 0.96, 1.0)
    mix_sky.location = (120, 60)

    wnt.links.new(sky.outputs["Color"], mix_sky.inputs["A"])
    wnt.links.new(mix_sky.outputs["Result"], w_bg.inputs["Color"])
    wnt.links.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

    # Low-angle cool-blue twilight horizon rim/sky fill from distant horizon (aligned with Nishita sun_rotation=152°)
    sun_data = bpy.data.lights.new("Light_BlueHour_SkyFill", type="SUN")
    sun_data.color = (0.48, 0.68, 1.0)
    sun_data.energy = 0.82
    sun_data.angle = math.radians(36.0)
    sun_obj = bpy.data.objects.new("Light_BlueHour_SkyFill", sun_data)
    sun_obj.rotation_euler = (math.radians(66.0), math.radians(12.0), math.radians(152.0))
    col_env.objects.link(sun_obj)

    # 4. Distant Mist Volume Box (主相机在 Y=-12.6，雾盒前沿从 Y=+22.0 起，距主相机 34.6m > 12m，前中景零发灰！)
    bm_fog = bmesh.new()
    bmesh.ops.create_cube(bm_fog, size=1.0)
    for v in bm_fog.verts:
        v.co.x = v.co.x * 380.0
        v.co.y = 22.0 + (v.co.y + 0.5) * 225.0
        v.co.z = -1.0 + (v.co.z + 0.5) * 62.0
    me_fog = bpy.data.meshes.new("Mesh_DistantMistBox")
    bm_fog.to_mesh(me_fog)
    bm_fog.free()
    me_fog.materials.append(mats["distant_fog"])
    fog_obj = link_instance(col_env, "Distant_Jiangnan_Mist_Box", me_fog)
    fog_obj.display_type = "WIRE"

    return col_env
