# -*- coding: utf-8 -*-
"""
Heavy Fusion Deep-Space Cruiser 'CNS-09 KUNLUN' (昆仑号, Length ~148m along X axis: -77m aft to +73m bow).
Faceted wedge armor, superfiring twin-barrel railgun turrets, 24-cell VLS missile deck,
recessed illuminated multi-tier command bridge tower, open warm-lit side hangars with docked shuttles,
surface-locked dorsal/shoulder/ventral mechanical greebles, twin counter-rotating centrifuge hab rings,
12 crinkled 24K gold MLI fuel spheres with geodesic cages, 8 glowing graphene radiator wings,
and quad magnetic-confinement fusion bell nozzles with multi-stage plasma cores.
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix

HULL_SECTIONS = [
    (-20.0,  9.2, 6.4, 6.0, 0.26),
    ( -4.0, 10.6, 7.2, 6.6, 0.24),
    ( 16.0, 10.2, 6.8, 6.2, 0.25),
    ( 34.0,  8.4, 5.6, 5.0, 0.28),
    ( 50.0,  6.0, 4.1, 3.6, 0.30),
    ( 63.0,  3.5, 2.5, 2.2, 0.34),
    ( 72.0,  1.2, 0.9, 0.8, 0.40),
]


def hull_profile_at(x):
    """Exact piecewise-linear interpolation of (wy, hzt, hzb, ch) along Kunlun's primary hull."""
    if x <= HULL_SECTIONS[0][0]:
        return HULL_SECTIONS[0][1:]
    if x >= HULL_SECTIONS[-1][0]:
        return HULL_SECTIONS[-1][1:]
    for s0, s1 in zip(HULL_SECTIONS[:-1], HULL_SECTIONS[1:]):
        if s0[0] <= x <= s1[0]:
            t = (x - s0[0]) / max(1e-6, (s1[0] - s0[0]))
            return tuple(s0[k] + t * (s1[k] - s0[k]) for k in range(1, 5))
    return HULL_SECTIONS[2][1:]


def get_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if not col:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def finish_mesh(me, mat, smooth=True):
    if mat and len(me.materials) == 0:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = smooth
    me.update()
    return me


def add_bevel(obj, width=0.045, segments=2):
    bv = obj.modifiers.new("Bevel", 'BEVEL')
    bv.width = width
    bv.segments = segments
    bv.limit_method = 'ANGLE'
    bv.angle_limit = math.radians(28.0)
    bv.harden_normals = False
    wn = obj.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
    wn.keep_sharp = True
    return obj


def add_weighted_normal(obj):
    wn = obj.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
    wn.keep_sharp = True
    return obj


def spawn_instance(name, mesh, col, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), bevel_w=0.0, weighted_n=False):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = loc
    ob.rotation_euler = rot
    ob.scale = scale
    col.objects.link(ob)
    if bevel_w > 0:
        add_bevel(ob, width=bevel_w, segments=2)
    elif weighted_n:
        add_weighted_normal(ob)
    return ob


def make_faceted_hull_mesh(name, sections, mat):
    """Loft octagonal faceted armored hull along X from list of (x, wy, hz_top, hz_bot, chamfer)."""
    bm = bmesh.new()
    rings = []
    for (x, wy, hzt, hzb, ch) in sections:
        pts = [
            (x, -wy * (1.0 - ch), hzt),
            (x,  wy * (1.0 - ch), hzt),
            (x,  wy,  hzt * (1.0 - ch * 1.1)),
            (x,  wy, -hzb * (1.0 - ch * 1.1)),
            (x,  wy * (1.0 - ch), -hzb),
            (x, -wy * (1.0 - ch), -hzb),
            (x, -wy, -hzb * (1.0 - ch * 1.1)),
            (x, -wy,  hzt * (1.0 - ch * 1.1)),
        ]
        rings.append([bm.verts.new(p) for p in pts])

    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(8):
            j = (i + 1) % 8
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(reversed(rings[0]))
    bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return finish_mesh(me, mat, smooth=False)


def make_greeble_plate_mesh(name, seed, mat_base, mat_dark, mat_accent):
    """High-detail reusable mechanical greeble module (~3,600 tris) for dorsal, shoulder & ventral trenches."""
    rng = random.Random(seed)
    bm = bmesh.new()
    # Recessed armored equipment tray frame
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((3.7, 2.5, 0.22, 1.0)))

    # Precision avionics/reactor machinery housings
    for _ in range(18):
        sx = rng.uniform(0.30, 0.92)
        sy = rng.uniform(0.26, 0.74)
        sz = rng.uniform(0.20, 0.66)
        px = rng.uniform(-1.45, 1.45)
        py = rng.uniform(-0.92, 0.92)
        m = Matrix.Translation((px, py, 0.11 + sz * 0.5)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # Heat-exchanger cooling fin array (14 fine louvers)
    fin_y = rng.choice((-0.62, 0.62))
    for i in range(14):
        fx = -1.35 + i * 0.15
        m = Matrix.Translation((fx, fin_y, 0.28)) @ Matrix.Diagonal((0.055, 0.72, 0.34, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # Triple high-pressure coolant pipe manifolds + bolted flange rings
    pipe_y_base = -fin_y * 0.85
    for idx_p, py in enumerate((pipe_y_base - 0.20, pipe_y_base, pipe_y_base + 0.20)):
        rad_p = 0.068 if idx_p != 1 else 0.088
        m = Matrix.Translation((0.0, py, 0.28)) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y')
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=rad_p, radius2=rad_p, depth=3.55, matrix=m)
        for fx in (-1.2, 0.0, 1.2):
            mf = Matrix.Translation((fx, py, 0.28)) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y')
            bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=rad_p * 1.42, radius2=rad_p * 1.42, depth=0.09, matrix=mf)

    # Spherical & cylindrical helium/hydrazine accumulators
    for cx in (-1.05, 0.20, 1.15):
        m = Matrix.Translation((cx, 0.05, 0.40))
        bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=14, radius=0.24, matrix=m)

    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat_base)
    me.materials.append(mat_dark)
    me.materials.append(mat_accent)
    for idx, p in enumerate(me.polygons):
        if idx % 19 == 0:
            p.material_index = 2
        elif idx % 4 == 0:
            p.material_index = 1
        else:
            p.material_index = 0
        p.use_smooth = False
    me.update()
    return me


def make_railgun_turret_mesh(mats):
    """Twin-barrel heavy electromagnetic railgun turret for Kunlun's dorsal/ventral armored decks."""
    bm = bmesh.new()
    # Rotating armored barbette & faceted low-RCS turret cupola
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=2.05, radius2=1.85, depth=0.65,
                          matrix=Matrix.Translation((0, 0, 0.32)))
    cupola_pts = [
        (-2.2, -1.5, 0.62), (1.8, -1.2, 0.62), (2.5, -0.7, 0.62), (2.5, 0.7, 0.62), (1.8, 1.2, 0.62), (-2.2, 1.5, 0.62),
        (-1.7, -1.05, 1.72), (1.2, -0.82, 1.65), (1.9, -0.45, 1.38), (1.9, 0.45, 1.38), (1.2, 0.82, 1.65), (-1.7, 1.05, 1.72),
    ]
    v = [bm.verts.new(p) for p in cupola_pts]
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((v[i], v[j], v[j + 6], v[i + 6]))
    bm.faces.new(reversed(v[:6]))
    bm.faces.new(v[6:])

    # Twin superfiring railgun accelerator barrels with cooling shrouds & magnetic clamp rings
    elev = math.radians(-9.0)
    for sy in (-0.54, 0.54):
        m_bar = Matrix.Translation((3.8, sy, 1.32)) @ Matrix.Rotation(elev, 4, 'Y') @ Matrix.Diagonal((5.6, 0.30, 0.36, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m_bar)
        for c_step in range(5):
            bx = 1.9 + c_step * 0.92
            bz = 1.15 - math.sin(elev) * (bx - 1.8)
            mc = Matrix.Translation((bx, sy, bz + 0.14)) @ Matrix.Rotation(elev, 4, 'Y') @ Matrix.Diagonal((0.28, 0.44, 0.50, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mc)

    # Optical rangefinder pod on turret roof
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((-0.6, 0.92, 1.92)) @ Matrix.Diagonal((1.1, 0.52, 0.48, 1.0)))

    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.03, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Kunlun_Railgun_Turret")
    bm.to_mesh(me)
    bm.free()
    return finish_mesh(me, mats["hull_light"], smooth=False)


def make_ciws_turret_mesh(mats):
    """Point-defense CIWS laser/gatling dome turret."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.82, radius2=0.68, depth=0.55,
                          matrix=Matrix.Translation((0, 0, 0.27)))
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=0.64, matrix=Matrix.Translation((0, 0, 0.72)))
    for sy in (-0.28, 0.28):
        m = Matrix.Translation((0.85, sy, 0.78)) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y')
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=0.08, radius2=0.06, depth=1.35, matrix=m)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Kunlun_CIWS_Turret")
    bm.to_mesh(me)
    bm.free()
    return finish_mesh(me, mats["hull_dark"], smooth=True)


def make_fusion_nozzle_meshes(mats):
    """Ultra-detailed magnetic confinement bell nozzle (~65,000 tris each):
    - Outer tempered titanium bell + 36 cooling channels + 6 superconducting coils + 8 TVC struts (mat 0: nozzle_ti)
    - Inner dark refractory liner + 32 longitudinal guiding channels + 5 magnetic stator rings + central magnetic aerospike cone (mat 1: nozzle_inner)
    - Translucent dual-shell deep-blue / cyan-white annular plasma plume + throat injector pinch ring!
    """
    bm = bmesh.new()
    steps = 36
    segs = 80
    rings = []
    inner_rings = []
    for s in range(steps + 1):
        t = s / steps  # 0 = throat (x=0), 1 = exit lip (x=-12.8)
        x = -12.8 * t
        r = 1.68 + 3.58 * (1.0 - (1.0 - t) ** 1.85)
        ring = []
        iring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ca, sa = math.cos(ang), math.sin(ang)
            ring.append(bm.verts.new((x, r * ca, r * sa)))
            iring.append(bm.verts.new((x, (r - 0.18) * ca, (r - 0.18) * sa)))
        rings.append(ring)
        inner_rings.append(iring)

    for s in range(steps):
        for k in range(segs):
            kn = (k + 1) % segs
            f_out = bm.faces.new((rings[s][k], rings[s][kn], rings[s + 1][kn], rings[s + 1][k]))
            f_out.material_index = 0
            f_in = bm.faces.new((inner_rings[s][kn], inner_rings[s][k], inner_rings[s + 1][k], inner_rings[s + 1][kn]))
            f_in.material_index = 1

    for k in range(segs):
        kn = (k + 1) % segs
        f_lip = bm.faces.new((rings[-1][k], inner_rings[-1][k], inner_rings[-1][kn], rings[-1][kn]))
        f_lip.material_index = 0
        f_thr = bm.faces.new((inner_rings[0][k], rings[0][k], rings[0][kn], inner_rings[0][kn]))
        f_thr.material_index = 1

    # 36 Contoured regenerative cooling longitudinal channels along bell EXTERIOR (mat 0)
    for rib in range(36):
        ang = 2.0 * math.pi * rib / 36
        cy, cz = math.cos(ang), math.sin(ang)
        for seg_idx in range(6):
            t_mid = 0.10 + seg_idx * 0.155
            x_mid = -12.8 * t_mid
            r_mid = 1.75 + 3.58 * (1.0 - (1.0 - t_mid) ** 1.85)
            rot_m = Matrix.Rotation(ang, 4, 'X') @ Matrix.Rotation(math.radians(-16.0 * (1.0 - t_mid)), 4, 'Z')
            m = Matrix.Translation((x_mid, r_mid * cy, r_mid * cz)) @ rot_m @ Matrix.Diagonal((1.92, 0.20, 0.13, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # 6 External superconducting magnetic confinement torus coils (mat 0)
    for t_c in (0.10, 0.25, 0.42, 0.60, 0.77, 0.92):
        xc = -12.8 * t_c
        rc = 1.92 + 3.58 * (1.0 - (1.0 - t_c) ** 1.85)
        for k in range(64):
            a0 = 2.0 * math.pi * k / 64
            a1 = 2.0 * math.pi * (k + 1) / 64
            amid = 0.5 * (a0 + a1)
            seg_len = 2.0 * rc * math.sin(math.pi / 64) * 1.04
            m = (
                Matrix.Translation((xc, rc * math.cos(amid), rc * math.sin(amid)))
                @ Matrix.Rotation(amid + math.pi * 0.5, 4, 'X')
                @ Matrix.Diagonal((0.34, seg_len, 0.30, 1.0))
            )
            bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # 8 Hydraulic Thrust Vector Control (TVC) actuator struts (mat 0)
    for q in range(8):
        ang = q * math.pi * 0.25
        m = (
            Matrix.Translation((-3.5, 3.25 * math.cos(ang), 3.25 * math.sin(ang)))
            @ Matrix.Rotation(ang, 4, 'X')
            @ Matrix.Rotation(math.radians(72), 4, 'Z')
        )
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=0.17, radius2=0.13, depth=6.2, matrix=m)

    # --- INTERNAL NOZZLE STRUCTURES (mat 1: dark refractory liner, clearly visible through translucent plasma!) ---
    bm_in = bmesh.new()

    # 1) 32 Internal longitudinal plasma guiding & regenerative cooling channels along bell interior wall
    for vane in range(32):
        ang = 2.0 * math.pi * vane / 32
        cy, cz = math.cos(ang), math.sin(ang)
        for seg_idx in range(7):
            t_mid = 0.08 + seg_idx * 0.135
            x_mid = -12.8 * t_mid
            r_in = 1.44 + 3.58 * (1.0 - (1.0 - t_mid) ** 1.85)
            slope_deg = -16.5 * (1.0 - t_mid)
            rot_v = Matrix.Rotation(ang, 4, 'X') @ Matrix.Rotation(math.radians(slope_deg), 4, 'Z')
            mv = Matrix.Translation((x_mid, r_in * cy, r_in * cz)) @ rot_v @ Matrix.Diagonal((1.68, 0.18, 0.14, 1.0))
            bmesh.ops.create_cube(bm_in, size=1.0, matrix=mv)

    # 2) 5 Internal magnetic pinch stator rings lining the nozzle wall
    for t_s in (0.16, 0.34, 0.52, 0.70, 0.86):
        xs = -12.8 * t_s
        rs = 1.42 + 3.58 * (1.0 - (1.0 - t_s) ** 1.85)
        for k in range(48):
            amid = 2.0 * math.pi * (k + 0.5) / 48
            slen = 2.0 * rs * math.sin(math.pi / 48) * 1.03
            ms = (
                Matrix.Translation((xs, rs * math.cos(amid), rs * math.sin(amid)))
                @ Matrix.Rotation(amid + math.pi * 0.5, 4, 'X')
                @ Matrix.Diagonal((0.24, slen, 0.18, 1.0))
            )
            bmesh.ops.create_cube(bm_in, size=1.0, matrix=ms)

    # 3) Central Magnetic Nozzle Cone (Multi-Stage Stepped Aerospike Centerbody: X = 0.0 to -8.4m!)
    cone_prof = [
        ( 0.0, 1.28),
        (-1.2, 1.18),
        (-1.5, 1.02),
        (-3.2, 0.84),
        (-3.5, 0.70),
        (-5.6, 0.46),
        (-7.4, 0.18),
        (-8.4, 0.03),
    ]
    c_rings = []
    c_segs = 48
    for cx, cr in cone_prof:
        c_rings.append([bm_in.verts.new((cx, cr * math.cos(2 * math.pi * k / c_segs), cr * math.sin(2 * math.pi * k / c_segs))) for k in range(c_segs)])
    for r0, r1 in zip(c_rings[:-1], c_rings[1:]):
        for k in range(c_segs):
            kn = (k + 1) % c_segs
            bm_in.faces.new((r0[kn], r0[k], r1[k], r1[kn]))
    bm_in.faces.new(c_rings[-1])

    # 12 Radial magnetic field guide fins around the central magnetic nozzle cone
    for fin_i in range(12):
        ang = 2.0 * math.pi * fin_i / 12
        mf = (
            Matrix.Translation((-3.1, 0.72 * math.cos(ang), 0.72 * math.sin(ang)))
            @ Matrix.Rotation(ang, 4, 'X')
            @ Matrix.Rotation(math.radians(9.5), 4, 'Z')
            @ Matrix.Diagonal((4.8, 0.42, 0.09, 1.0))
        )
        bmesh.ops.create_cube(bm_in, size=1.0, matrix=mf)

    for f in bm_in.faces:
        f.material_index = 1

    # Merge internal structures into main bell bmesh cleanly preserving material_index=1
    me_tmp = bpy.data.meshes.new("_tmp_nozzle_in")
    bm_in.to_mesh(me_tmp)
    bm_in.free()
    bm.from_mesh(me_tmp)
    bpy.data.meshes.remove(me_tmp)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_bell = bpy.data.meshes.new("Cruiser_Fusion_Nozzle")
    bm.to_mesh(me_bell)
    bm.free()
    me_bell.materials.append(mats["nozzle_ti"])
    me_bell.materials.append(mats["nozzle_inner"])
    for p in me_bell.polygons:
        p.use_smooth = True
    me_bell.update()

    # Translucent Dual-Shell Open Annular Magnetic Plasma Plume (open ends so center aerospike cone shines through!)
    bm_p = bmesh.new()
    p_steps = 24
    p_segs = 64
    for r_scale in (0.80, 0.52):
        prings = []
        for s in range(p_steps + 1):
            t = s / p_steps
            x = -0.35 - 10.9 * t
            r_wall = 1.40 + 3.45 * (1.0 - (1.0 - t) ** 1.85)
            r_core = max(0.08, 1.25 * (1.0 - t * 1.15))
            rp = r_core + (r_wall - r_core) * r_scale
            prings.append([bm_p.verts.new((x, rp * math.cos(2 * math.pi * k / p_segs), rp * math.sin(2 * math.pi * k / p_segs))) for k in range(p_segs)])
        for r0, r1 in zip(prings[:-1], prings[1:]):
            for k in range(p_segs):
                kn = (k + 1) % p_segs
                bm_p.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
    me_plasma = bpy.data.meshes.new("Cruiser_Plasma_Core")
    bm_p.to_mesh(me_plasma)
    bm_p.free()
    finish_mesh(me_plasma, mats["plasma_plume"], smooth=True)

    # Delicate cyan-white annular injector rings recessed around central cone steps (never blocks or blows out!)
    bm_th = bmesh.new()
    for rx_t, rr_t, thick_t in ((-0.55, 1.36, 0.10), (-1.45, 1.12, 0.08), (-3.45, 0.78, 0.07)):
        for k in range(48):
            ang = 2.0 * math.pi * k / 48
            slen = 2.0 * rr_t * math.sin(math.pi / 48) * 1.05
            mr = (
                Matrix.Translation((rx_t, rr_t * math.cos(ang), rr_t * math.sin(ang)))
                @ Matrix.Rotation(ang + math.pi * 0.5, 4, 'X')
                @ Matrix.Diagonal((thick_t, slen, thick_t, 1.0))
            )
            bmesh.ops.create_cube(bm_th, size=1.0, matrix=mr)
    bmesh.ops.recalc_face_normals(bm_th, faces=bm_th.faces)
    me_throat = bpy.data.meshes.new("Cruiser_Plasma_Throat")
    bm_th.to_mesh(me_throat)
    bm_th.free()
    finish_mesh(me_throat, mats["glow_plasma_core"], smooth=True)

    return me_bell, me_plasma, me_throat


def make_dish_turret_mesh(mats):
    """Parabolic deep-space comm dish & phased-array sensor pedestal."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=28, radius1=0.78, radius2=0.58, depth=0.68,
                          matrix=Matrix.Translation((0, 0, 0.34)))
    rings = []
    for r_step in range(10):
        t = r_step / 9.0
        rad = 0.12 + 1.58 * t
        z = 0.86 + 0.50 * (t ** 2)
        ring = [bm.verts.new((rad * math.cos(2 * math.pi * k / 40), rad * math.sin(2 * math.pi * k / 40), z)) for k in range(40)]
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(40):
            kn = (k + 1) % 40
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    # Tripod feed horn struts
    for s_i in range(3):
        ang = s_i * 2.0 * math.pi / 3.0
        m = (
            Matrix.Translation((0.62 * math.cos(ang), 0.62 * math.sin(ang), 1.45))
            @ Matrix.Rotation(ang, 4, 'Z')
            @ Matrix.Rotation(math.radians(-30), 4, 'Y')
        )
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.04, radius2=0.03, depth=1.25, matrix=m)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.14, radius2=0.09, depth=0.35,
                          matrix=Matrix.Translation((0, 0, 1.95)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("Cruiser_Comm_Dish")
    bm.to_mesh(me)
    bm.free()
    return finish_mesh(me, mats["hull_light"], smooth=True)


def build_cruiser_kunlun(mats):
    """Construct CNS-09 Kunlun heavy fusion cruiser centered at origin along X (-77..+73)."""
    col = get_collection("01_Cruiser_Kunlun")

    # 1. Forward & Mid Faceted Wedge Armored Hull (X: -20m to +72m)
    me_hull = make_faceted_hull_mesh("Kunlun_Primary_Wedge_Hull", HULL_SECTIONS, mats["hull_light"])
    spawn_instance("Kunlun_Primary_Hull", me_hull, col, bevel_w=0.08)

    # Layered cheek & prow reactive armor belts
    cheek_sec = [
        (12.0, 11.25, 3.55, 3.35, 0.20),
        (36.0,  9.15, 3.05, 2.75, 0.22),
        (58.0,  4.45, 1.80, 1.60, 0.28),
        (69.5,  1.72, 0.90, 0.80, 0.35),
    ]
    me_cheek = make_faceted_hull_mesh("Kunlun_Cheek_Armor", cheek_sec, mats["hull_navy"])
    spawn_instance("Kunlun_Cheek_Belt", me_cheek, col, bevel_w=0.06)

    # Forward prow splitter blades, heavy docking airlock collar & 24-cell VLS vertical missile hatches
    bm_prow = bmesh.new()
    for side in (-1, 1):
        m = Matrix.Translation((66.5, side * 2.15, 0.15)) @ Matrix.Diagonal((11.5, 0.55, 1.88, 1.0))
        bmesh.ops.create_cube(bm_prow, size=1.0, matrix=m)
    bmesh.ops.create_cone(bm_prow, cap_ends=True, cap_tris=False, segments=32, radius1=1.48, radius2=1.25, depth=2.8,
                          matrix=Matrix.Translation((72.4, 0, 0.05)) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y'))
    # 24 Armored VLS vertical launch hatches flush along dorsal foredeck (X = 39..49)
    for row_x in range(6):
        vx = 39.2 + row_x * 1.65
        _, hzt_v, _, _ = hull_profile_at(vx)
        for col_y in (-2.1, -0.75, 0.75, 2.1):
            mv = Matrix.Translation((vx, col_y, hzt_v + 0.10)) @ Matrix.Diagonal((1.35, 1.12, 0.24, 1.0))
            bmesh.ops.create_cube(bm_prow, size=1.0, matrix=mv)

    bmesh.ops.bevel(bm_prow, geom=bm_prow.edges[:], offset=0.025, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_prow, faces=bm_prow.faces)
    me_prow = bpy.data.meshes.new("Kunlun_Prow_And_VLS")
    bm_prow.to_mesh(me_prow)
    bm_prow.free()
    finish_mesh(me_prow, mats["hull_dark"], smooth=False)
    spawn_instance("Kunlun_Prow_Assembly", me_prow, col)

    # Superfiring Twin-Barrel Electromagnetic Railgun Turrets & Point-Defense CIWS Turrets
    me_rail = make_railgun_turret_mesh(mats)
    for idx_r, (rx, rz_off, yaw, flip) in enumerate([
        (51.5, 0.02,  math.radians(-6.0), False),
        (60.2, 0.02,  math.radians( 5.0), False),
        (46.0,-0.02,  math.radians(-4.0), True),
        (24.0,-0.02,  math.radians( 8.0), True),
    ]):
        _, hzt_r, hzb_r, _ = hull_profile_at(rx)
        if not flip:
            spawn_instance(f"Kunlun_Dorsal_Railgun_{idx_r}", me_rail, col, loc=(rx, 0.0, hzt_r + rz_off), rot=(0, 0, yaw), weighted_n=True)
        else:
            spawn_instance(f"Kunlun_Ventral_Railgun_{idx_r}", me_rail, col, loc=(rx, 0.0, -hzb_r + rz_off), rot=(math.pi, 0, yaw), weighted_n=True)

    me_ciws = make_ciws_turret_mesh(mats)
    for idx_c, (cx, cy, cz, cyaw) in enumerate([
        (32.5, -5.8,  5.85, -0.7),
        (32.5,  5.8,  5.85,  0.7),
        (16.0, -7.2,  6.75, -1.2),
        (16.0,  7.2,  6.75,  1.2),
        (-8.0, -6.8,  6.85, -2.1),
        (-8.0,  6.8,  6.85,  2.1),
    ]):
        spawn_instance(f"Kunlun_CIWS_{idx_c}", me_ciws, col, loc=(cx, cy, cz), rot=(0, 0, cyaw))

    # 2. Elevated Multi-Tier Command Bridge Citadel with True Exposed Wrap-Around Illuminated Viewports!
    # Carefully tiered so overhanging armor visors frame recessed glowing viewport bands (100% visible outside hull!)
    bridge_tiers = [
        # (name, x_aft, x_mid, x_fore, wy_aft, wy_mid, wy_fore, h_half, z_center, mat)
        ("Bridge_Base_Neck",   19.0, 31.5, 36.2, 4.9, 4.1, 2.5, 1.35,  7.35, mats["hull_dark"]),
        ("Bridge_Lower_Sill",  19.5, 34.5, 39.8, 5.7, 4.6, 2.6, 0.52,  8.75, mats["hull_light"]),
        ("Bridge_Lower_Core",  20.0, 33.4, 38.2, 5.1, 4.0, 2.1, 0.58,  9.65, mats["hull_dark"]),   # Recessed window core!
        ("Bridge_Mid_Visor",   19.8, 35.0, 40.4, 5.8, 4.7, 2.7, 0.48, 10.55, mats["hull_light"]),  # Overhanging brow!
        ("Bridge_Upper_Core",  21.5, 33.6, 38.0, 4.4, 3.4, 1.8, 0.55, 11.42, mats["hull_navy"]),   # Recessed citadel core!
        ("Bridge_Roof_Visor",  21.0, 34.8, 39.6, 4.9, 3.9, 2.2, 0.42, 12.28, mats["hull_light"]),  # Top armored roof visor!
    ]
    for bname, xa, xm, xf, wya, wym, wyf, hh, bz, bmat in bridge_tiers:
        sec = [
            (xa, wya, hh, hh, 0.22),
            (xm, wym, hh * 0.96, hh * 0.96, 0.26),
            (xf, wyf, hh * 0.85, hh * 0.85, 0.32),
        ]
        me_b = make_faceted_hull_mesh(bname + "_Mesh", sec, bmat)
        spawn_instance(bname, me_b, col, loc=(0, 0, bz), bevel_w=0.04)

    # Port & Starboard Admiralty Bridge Observation Wings (X = 27.5, Y = ±6.8, Z = 10.55)
    bm_bwing = bmesh.new()
    for side in (-1, 1):
        bmesh.ops.create_cube(bm_bwing, size=1.0, matrix=Matrix.Translation((28.0, side * 6.4, 10.55)) @ Matrix.Diagonal((5.2, 3.2, 1.35, 1.0)))
    bmesh.ops.bevel(bm_bwing, geom=bm_bwing.edges[:], offset=0.05, segments=2, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_bwing, faces=bm_bwing.faces)
    me_bwing = bpy.data.meshes.new("Bridge_Admiralty_Wings")
    bm_bwing.to_mesh(me_bwing)
    bm_bwing.free()
    finish_mesh(me_bwing, mats["hull_navy"], smooth=False)
    spawn_instance("Kunlun_Bridge_Wings", me_bwing, col)

    # Illuminated Wrap-Around Panoramic Bridge Windows + Vertical Armored Mullions (100% OUTSIDE recessed cores!)
    bm_win = bmesh.new()
    bm_mul = bmesh.new()
    # Lower Navigation Bridge Gallery (Z = 9.65, protruding clearly outside Bridge_Lower_Core X=38.2, Y=4.0!)
    lower_pts = [
        (38.45, 0.0, 0.0),
        (38.10, -1.05, -0.34), (38.10, 1.05, 0.34),
        (37.35, -2.05, -0.42), (37.35, 2.05, 0.42),
        (36.10, -3.05, -0.48), (36.10, 3.05, 0.48),
        (34.20, -4.02, -1.15), (34.20, 4.02, 1.15),
        (31.40, -4.35, -1.48), (31.40, 4.35, 1.48),
        (28.40, -4.60, -1.52), (28.40, 4.60, 1.52),
    ]
    for px, py, yaw in lower_pts:
        mw = Matrix.Translation((px, py, 9.65)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((0.36, 0.86, 0.72, 1.0))
        bmesh.ops.create_cube(bm_win, size=1.0, matrix=mw)
        for m_off in (-0.47, 0.47):
            mm = Matrix.Translation((px, py, 9.65)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Translation((0.04, m_off, 0.0)) @ Matrix.Diagonal((0.44, 0.10, 0.84, 1.0))
            bmesh.ops.create_cube(bm_mul, size=1.0, matrix=mm)

    # Upper Flag Command Citadel Gallery (Z = 11.42, outside Bridge_Upper_Core X=38.0, Y=3.4!)
    upper_pts = [
        (38.25, 0.0, 0.0),
        (37.85, -0.92, -0.35), (37.85, 0.92, 0.35),
        (37.00, -1.82, -0.44), (37.00, 1.82, 0.44),
        (35.60, -2.68, -0.52), (35.60, 2.68, 0.52),
        (33.50, -3.45, -1.20), (33.50, 3.45, 1.20),
        (30.80, -3.72, -1.50), (30.80, 3.72, 1.50),
        # Admiralty wing forward windows
        (30.65, -6.95, 0.0),   (30.65, 6.95, 0.0),
        (28.00, -8.02, -1.57), (28.00, 8.02, 1.57),
    ]
    for px, py, yaw in upper_pts:
        mw = Matrix.Translation((px, py, 11.42 if abs(py) < 5.5 else 10.55)) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Diagonal((0.34, 0.78, 0.66, 1.0))
        bmesh.ops.create_cube(bm_win, size=1.0, matrix=mw)

    me_win = bpy.data.meshes.new("Bridge_Viewport_Glow")
    bm_win.to_mesh(me_win)
    bm_win.free()
    finish_mesh(me_win, mats["glow_bridge"], smooth=False)
    spawn_instance("Kunlun_Bridge_Windows", me_win, col)

    me_mul = bpy.data.meshes.new("Bridge_Viewport_Mullions")
    bm_mul.to_mesh(me_mul)
    bm_mul.free()
    finish_mesh(me_mul, mats["hull_dark"], smooth=False)
    spawn_instance("Kunlun_Bridge_Mullions", me_mul, col)

    # Lattice Sensor Mast, Phased-Array Radar Panels & Whip Antennas atop Bridge
    bm_mast = bmesh.new()
    bmesh.ops.create_cone(bm_mast, cap_ends=True, cap_tris=False, segments=20, radius1=0.52, radius2=0.20, depth=4.8,
                          matrix=Matrix.Translation((28.8, 0, 14.8)))
    bmesh.ops.create_cube(bm_mast, size=1.0, matrix=Matrix.Translation((28.8, 0, 16.0)) @ Matrix.Diagonal((0.72, 6.2, 0.42, 1.0)))
    bmesh.ops.create_cube(bm_mast, size=1.0, matrix=Matrix.Translation((28.8, 0, 14.1)) @ Matrix.Diagonal((0.60, 4.2, 0.34, 1.0)))
    # Four angled octagonal Aegis-style phased-array radar faces around mast base
    for ang_r in (0.0, math.pi * 0.5, math.pi, -math.pi * 0.5):
        mr = Matrix.Translation((28.8 + 1.15 * math.cos(ang_r), 1.15 * math.sin(ang_r), 13.1)) @ Matrix.Rotation(ang_r, 4, 'Z') @ Matrix.Rotation(math.radians(-18), 4, 'Y') @ Matrix.Diagonal((0.20, 1.35, 1.15, 1.0))
        bmesh.ops.create_cube(bm_mast, size=1.0, matrix=mr)
    # Twin whip communication antennas
    for sy in (-1.9, 1.9):
        bmesh.ops.create_cone(bm_mast, cap_ends=True, cap_tris=False, segments=10, radius1=0.05, radius2=0.015, depth=3.6,
                              matrix=Matrix.Translation((26.2, sy, 14.3)))
    bmesh.ops.bevel(bm_mast, geom=bm_mast.edges[:], offset=0.02, segments=1, affect='EDGES')
    bmesh.ops.recalc_face_normals(bm_mast, faces=bm_mast.faces)
    me_mast = bpy.data.meshes.new("Bridge_Radar_Mast")
    bm_mast.to_mesh(me_mast)
    bm_mast.free()
    finish_mesh(me_mast, mats["hull_light"], smooth=False)
    spawn_instance("Kunlun_Radar_Mast", me_mast, col)

    # 3. Port & Starboard Modular Sponson Hangar Bays (X: -8m to +18m, Y: ±11.4m) + Docked Mini-Craft Inside!
    bm_hng = bmesh.new()
    bm_hglow = bmesh.new()
    for side in (-1, 1):
        bmesh.ops.create_cube(bm_hng, size=1.0, matrix=Matrix.Translation((5.0, side * 11.4,  2.75)) @ Matrix.Diagonal((24.2, 4.4, 0.85, 1.0)))
        bmesh.ops.create_cube(bm_hng, size=1.0, matrix=Matrix.Translation((5.0, side * 11.4, -2.75)) @ Matrix.Diagonal((24.2, 4.4, 0.85, 1.0)))
        for bx in (-6.5, 16.5):
            bmesh.ops.create_cube(bm_hng, size=1.0, matrix=Matrix.Translation((bx, side * 11.4, 0.0)) @ Matrix.Diagonal((1.4, 4.4, 4.8, 1.0)))
        # Interior structural ribs & deck guide rails (avoids flat glowing rectangle!)
        for rx in range(-5, 16, 3):
            bmesh.ops.create_cube(bm_hng, size=1.0, matrix=Matrix.Translation((rx, side * 9.6, 0.0)) @ Matrix.Diagonal((0.42, 0.55, 4.6, 1.0)))
            bmesh.ops.create_cube(bm_hng, size=1.0, matrix=Matrix.Translation((rx, side * 11.3, -2.25)) @ Matrix.Diagonal((0.35, 3.8, 0.18, 1.0)))
        # Discrete ceiling light strips & landing pad marker bars inside bay
        for lx in range(-3, 4):
            bmesh.ops.create_cube(bm_hglow, size=1.0, matrix=Matrix.Translation((5.0 + lx * 2.9, side * 11.4, 2.22)) @ Matrix.Diagonal((1.5, 2.6, 0.14, 1.0)))
            bmesh.ops.create_cube(bm_hglow, size=1.0, matrix=Matrix.Translation((5.0 + lx * 2.9, side * 9.48, 0.0)) @ Matrix.Diagonal((0.9, 0.12, 2.6, 1.0)))
        # Parked utility shuttle craft inside each open hangar bay
        bmesh.ops.create_cube(bm_hng, size=1.0, matrix=Matrix.Translation((6.5, side * 11.5, -1.35)) @ Matrix.Diagonal((4.6, 2.1, 1.35, 1.0)))

    me_hng = bpy.data.meshes.new("Kunlun_Sponson_Hangar")
    bm_hng.to_mesh(me_hng)
    bm_hng.free()
    finish_mesh(me_hng, mats["hull_dark"], smooth=False)
    spawn_instance("Kunlun_Hangar_Bays", me_hng, col, bevel_w=0.05)

    me_hglow = bpy.data.meshes.new("Kunlun_Hangar_Interior_Glow")
    bm_hglow.to_mesh(me_hglow)
    bm_hglow.free()
    finish_mesh(me_hglow, mats["glow_hangar"], smooth=False)
    spawn_instance("Kunlun_Hangar_Lights", me_hglow, col)

    # Crew habitat window bands flush along mid & forward hull flanks
    bm_cwin = bmesh.new()
    for side in (-1, 1):
        for wx_start, wx_end, wz in ((19.0, 32.0, 1.25), (38.0, 50.0, 0.85), (-17.0, -7.5, 1.50)):
            wx_mid = 0.5 * (wx_start + wx_end)
            wy_m, _, _, _ = hull_profile_at(wx_mid)
            yaw_flank = math.atan2(hull_profile_at(wx_end)[0] - hull_profile_at(wx_start)[0], wx_end - wx_start) * side
            mw = Matrix.Translation((wx_mid, side * (wy_m + 0.08), wz)) @ Matrix.Rotation(yaw_flank, 4, 'Z') @ Matrix.Diagonal((wx_end - wx_start, 0.24, 1.45, 1.0))
            bmesh.ops.create_cube(bm_cwin, size=1.0, matrix=mw)
    me_cwin = bpy.data.meshes.new("Kunlun_Flank_Windows")
    bm_cwin.to_mesh(me_cwin)
    bm_cwin.free()
    finish_mesh(me_cwin, mats["ship_windows"], smooth=False)
    spawn_instance("Kunlun_Crew_Windows", me_cwin, col)

    # 4. Dense Surface-Locked Mechanical Greeble Bays along Dorsal, Ventral, Shoulder & Aft Spine (~210 instances!)
    greeble_variants = [
        make_greeble_plate_mesh(f"Greeble_Mod_{i}", 200 + i, mats["hull_dark"], mats["truss_steel"], mats["hazard_orange"])
        for i in range(6)
    ]
    g_idx = 0
    for gx in range(-18, 60, 4):
        wy, hzt, hzb, ch = hull_profile_at(gx)
        wy_next, hzt_next, hzb_next, _ = hull_profile_at(gx + 2.0)
        wy_prev, hzt_prev, hzb_prev, _ = hull_profile_at(gx - 2.0)
        pitch_top = -math.atan2(hzt_next - hzt_prev, 4.0)
        pitch_bot = math.atan2(-hzb_next - (-hzb_prev), 4.0)
        top_half_w = wy * (1.0 - ch)

        # Dorsal equipment bays (fore & aft of bridge, and outboard of VLS deck)
        if (gx < 18.0 or (36.5 <= gx <= 38.0)) and top_half_w > 2.0:
            for side in (-1, 1):
                gy = side * min(2.4, top_half_w * 0.48)
                spawn_instance(
                    f"Kunlun_Dorsal_Greeble_{g_idx}",
                    greeble_variants[g_idx % 6],
                    col,
                    loc=(gx, gy, hzt + 0.04),
                    rot=(0.0, pitch_top, (g_idx % 2) * math.pi),
                    scale=(0.94, min(0.95, top_half_w * 0.34), 1.0),
                )
                g_idx += 1

        # Ventral keel greeble trench (avoiding ventral railgun mounts at X=24, 46)
        if abs(gx - 24.0) > 3.2 and abs(gx - 46.0) > 3.2 and top_half_w > 1.6:
            for side in (-1, 1):
                gy = side * min(2.3, top_half_w * 0.46)
                spawn_instance(
                    f"Kunlun_Ventral_Greeble_{g_idx}",
                    greeble_variants[g_idx % 6],
                    col,
                    loc=(gx, gy, -hzb - 0.04),
                    rot=(math.pi, -pitch_bot, (g_idx % 2) * math.pi),
                    scale=(0.94, min(0.92, top_half_w * 0.32), 1.0),
                )
                g_idx += 1

        # Upper & Lower 45-degree chamfered armor shoulder greeble strips (100% flush on hull bevel facet!)
        if -18 <= gx <= 56:
            y_in, z_in = wy * (1.0 - ch), hzt
            y_out, z_out = wy, hzt * (1.0 - ch * 1.1)
            ym = 0.5 * (y_in + y_out)
            zm = 0.5 * (z_in + z_out)
            facet_w = math.hypot(y_out - y_in, z_in - z_out)
            roll_ang = math.atan2(z_in - z_out, y_out - y_in)
            yaw_ang = math.atan2(wy_next - wy_prev, 4.0)
            for side in (-1, 1):
                spawn_instance(
                    f"Kunlun_Shoulder_Greeble_{g_idx}",
                    greeble_variants[g_idx % 6],
                    col,
                    loc=(gx, side * ym, zm),
                    rot=(-side * roll_ang, pitch_top * 0.7, side * yaw_ang),
                    scale=(0.94, max(0.32, min(0.88, facet_w / 2.7)), 0.92),
                )
                g_idx += 1

    # Aft reactor spine mechanical greeble bays (X = -60..-22 on 4 faces of central engineering core)
    for gx in range(-58, -20, 4):
        for q in range(4):
            ang = q * math.pi * 0.5
            spawn_instance(
                f"Kunlun_Spine_Greeble_{g_idx}",
                greeble_variants[g_idx % 6],
                col,
                loc=(gx, 4.25 * math.cos(ang), 4.25 * math.sin(ang)),
                rot=(ang - math.pi * 0.5, 0.0, 0.0),
                scale=(0.92, 0.85, 1.05),
            )
            g_idx += 1

    # Parabolic comm dishes mounted flush on hull surface
    me_dish = make_dish_turret_mesh(mats)
    for idx, (dx, dy_frac, drot) in enumerate([
        (43.2, -0.68, ( 0.18, -0.25,  0.4)),
        (43.2,  0.68, (-0.18, -0.25, -0.4)),
        (13.5, -0.72, ( 0.22,  0.10,  1.1)),
        (13.5,  0.72, (-0.22,  0.10, -1.1)),
        (-6.5,  0.00, ( 0.00,  0.22,  3.14)),
    ]):
        wy_d, hzt_d, _, ch_d = hull_profile_at(dx)
        dy = dy_frac * wy_d * (1.0 - ch_d)
        spawn_instance(f"Kunlun_Comm_Dish_{idx}", me_dish, col, loc=(dx, dy, hzt_d - 0.05), rot=drot)

    # 5. Mid-Aft Heavy Engineering Spine & Counter-Rotating Twin Centrifuge Hab Rings (X: -60m to -18m)
    bm_sp = bmesh.new()
    bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=24, radius1=4.25, radius2=4.25, depth=44.0,
                          matrix=Matrix.Translation((-40.0, 0, 0)) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y'))
    for a in range(4):
        ang = a * math.pi * 0.5 + math.pi * 0.25
        m = Matrix.Translation((-40.0, 5.15 * math.cos(ang), 5.15 * math.sin(ang))) @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Diagonal((44.0, 1.15, 1.15, 1.0))
        bmesh.ops.create_cube(bm_sp, size=1.0, matrix=m)
    # Cryogenic deuterium transfer pipes running from MLI tanks into aft thrust block
    for a in range(6):
        ang = a * math.pi / 3.0
        mp = Matrix.Translation((-49.0, 6.1 * math.cos(ang), 6.1 * math.sin(ang))) @ Matrix.Rotation(math.pi * 0.5, 4, 'Y')
        bmesh.ops.create_cone(bm_sp, cap_ends=True, cap_tris=False, segments=16, radius1=0.34, radius2=0.34, depth=26.0, matrix=mp)
    me_sp = bpy.data.meshes.new("Kunlun_Aft_Spine")
    bm_sp.to_mesh(me_sp)
    bm_sp.free()
    finish_mesh(me_sp, mats["truss_steel"], smooth=False)
    spawn_instance("Kunlun_Engineering_Spine", me_sp, col, bevel_w=0.05)

    # Centrifuge Hab Ring Mesh (R=15.6m, 32 faceted habitat modules + 4 spokes)
    bm_cr = bmesh.new()
    bm_cr_win = bmesh.new()
    r_hab = 15.6
    n_seg = 32
    for k in range(n_seg):
        ang = 2.0 * math.pi * k / n_seg
        seg_l = 2.0 * r_hab * math.sin(math.pi / n_seg) * 0.96
        m = (
            Matrix.Translation((0, r_hab * math.cos(ang), r_hab * math.sin(ang)))
            @ Matrix.Rotation(ang + math.pi * 0.5, 4, 'X')
            @ Matrix.Diagonal((3.4, seg_l, 2.6, 1.0))
        )
        bmesh.ops.create_cube(bm_cr, size=1.0, matrix=m)
        mw = (
            Matrix.Translation((0, (r_hab - 1.33) * math.cos(ang), (r_hab - 1.33) * math.sin(ang)))
            @ Matrix.Rotation(ang + math.pi * 0.5, 4, 'X')
            @ Matrix.Diagonal((2.4, seg_l * 0.84, 0.20, 1.0))
        )
        bmesh.ops.create_cube(bm_cr_win, size=1.0, matrix=mw)
    for sp in range(4):
        ang = sp * math.pi * 0.5
        ms = Matrix.Translation((0, 0.5 * r_hab * math.cos(ang), 0.5 * r_hab * math.sin(ang))) @ Matrix.Rotation(ang, 4, 'X') @ Matrix.Diagonal((1.35, r_hab - 3.0, 1.15, 1.0))
        bmesh.ops.create_cube(bm_cr, size=1.0, matrix=ms)

    me_cr = bpy.data.meshes.new("Kunlun_Centrifuge_Ring")
    bm_cr.to_mesh(me_cr)
    bm_cr.free()
    finish_mesh(me_cr, mats["hull_light"], smooth=False)

    me_crw = bpy.data.meshes.new("Kunlun_Centrifuge_Win")
    bm_cr_win.to_mesh(me_crw)
    bm_cr_win.free()
    finish_mesh(me_crw, mats["ship_windows"], smooth=False)

    for idx, (rx, rrot) in enumerate(((-25.5, 0.18), (-33.5, 0.96))):
        spawn_instance(f"Kunlun_HabRing_{idx}", me_cr, col, loc=(rx, 0, 0), rot=(rrot, 0, 0), bevel_w=0.05)
        spawn_instance(f"Kunlun_HabRing_Win_{idx}", me_crw, col, loc=(rx, 0, 0), rot=(rrot, 0, 0))

    # 6. 12 Golden Crinkled MLI Deuterium-He3 Spherical Propellant Tanks (64x48 high-res + Geodesic Cages)
    bm_tk = bmesh.new()
    bmesh.ops.create_uvsphere(bm_tk, u_segments=64, v_segments=48, radius=3.48)
    # Subtle physical foil facet jitter for genuine light-catching MLI crinkles in 4K closeups!
    rng_tk = random.Random(77)
    for v in bm_tk.verts:
        v.co *= rng_tk.uniform(0.992, 1.008)
    bmesh.ops.recalc_face_normals(bm_tk, faces=bm_tk.faces)
    me_tank = bpy.data.meshes.new("Kunlun_MLI_Fuel_Sphere")
    bm_tk.to_mesh(me_tank)
    bm_tk.free()
    finish_mesh(me_tank, mats["mli_gold"], smooth=True)

    bm_tc = bmesh.new()
    for a in (0.0, math.pi / 3.0, -math.pi / 3.0):
        m = Matrix.Rotation(a, 4, 'Y')
        bmesh.ops.create_cone(bm_tc, cap_ends=False, cap_tris=False, segments=48, radius1=3.58, radius2=3.58, depth=0.38, matrix=m)
    bmesh.ops.create_cone(bm_tc, cap_ends=True, cap_tris=False, segments=24, radius1=0.85, radius2=0.65, depth=0.95,
                          matrix=Matrix.Translation((0, 0, 3.45)))
    me_tcollar = bpy.data.meshes.new("Kunlun_Tank_Collar")
    bm_tc.to_mesh(me_tcollar)
    bm_tc.free()
    finish_mesh(me_tcollar, mats["truss_steel"], smooth=True)

    t_id = 0
    for tx in (-43.5, -51.5):
        for k in range(6):
            ang = k * (math.pi / 3.0) + (0.26 if tx < -48 else 0.0)
            rad = 8.45
            ty, tz = rad * math.cos(ang), rad * math.sin(ang)
            spawn_instance(f"Kunlun_MLI_Tank_{t_id}", me_tank, col, loc=(tx, ty, tz))
            spawn_instance(f"Kunlun_Tank_Strap_{t_id}", me_tcollar, col, loc=(tx, ty, tz), rot=(ang, 0.3, 0))
            t_id += 1

    # 7. 8 Symmetrical Dark-Red Glowing Graphene Thermal Radiator Wings (X: -58m to -40m)
    bm_rad = bmesh.new()
    verts = [
        bm_rad.verts.new((-6.5, 0.0, -0.10)),
        bm_rad.verts.new(( 6.5, 0.0, -0.10)),
        bm_rad.verts.new(( 4.2, 16.8, -0.06)),
        bm_rad.verts.new((-5.2, 16.8, -0.06)),
        bm_rad.verts.new((-6.5, 0.0,  0.10)),
        bm_rad.verts.new(( 6.5, 0.0,  0.10)),
        bm_rad.verts.new(( 4.2, 16.8,  0.06)),
        bm_rad.verts.new((-5.2, 16.8,  0.06)),
    ]
    for fi in [(0,1,2,3), (7,6,5,4), (0,4,5,1), (1,5,6,2), (2,6,7,3), (3,7,4,0)]:
        bm_rad.faces.new([verts[i] for i in fi])
    bmesh.ops.recalc_face_normals(bm_rad, faces=bm_rad.faces)
    me_rad = bpy.data.meshes.new("Kunlun_Graphene_Radiator")
    bm_rad.to_mesh(me_rad)
    bm_rad.free()
    finish_mesh(me_rad, mats["radiator"], smooth=False)

    bm_rframe = bmesh.new()
    bmesh.ops.create_cube(bm_rframe, size=1.0, matrix=Matrix.Translation((0.0, 8.4, 0.0)) @ Matrix.Diagonal((0.88, 17.0, 0.44, 1.0)))
    bmesh.ops.create_cube(bm_rframe, size=1.0, matrix=Matrix.Translation((6.0, 7.9, 0.0)) @ Matrix.Rotation(math.radians(-8), 4, 'Z') @ Matrix.Diagonal((0.55, 16.4, 0.38, 1.0)))
    for rib_y in (3.5, 7.5, 11.5, 15.2):
        w_x = 12.2 - rib_y * 0.22
        bmesh.ops.create_cube(bm_rframe, size=1.0, matrix=Matrix.Translation((-0.3, rib_y, 0.0)) @ Matrix.Diagonal((w_x, 0.24, 0.30, 1.0)))
    me_rframe = bpy.data.meshes.new("Kunlun_Radiator_Spine")
    bm_rframe.to_mesh(me_rframe)
    bm_rframe.free()
    finish_mesh(me_rframe, mats["hull_dark"], smooth=False)

    rad_idx = 0
    for rx in (-45.0, -56.0):
        for q in range(4):
            ang = math.pi * 0.25 + q * math.pi * 0.5
            ry, rz = 5.4 * math.cos(ang), 5.4 * math.sin(ang)
            rot = (ang - math.pi * 0.5, 0.0, 0.0)
            spawn_instance(f"Kunlun_Radiator_Wing_{rad_idx}", me_rad, col, loc=(rx, ry, rz), rot=rot)
            spawn_instance(f"Kunlun_Radiator_Boom_{rad_idx}", me_rframe, col, loc=(rx, ry, rz), rot=rot, bevel_w=0.03)
            rad_idx += 1

    # 8. Aft Drive Block Thrust Plate & Quad Magnetic-Confinement Fusion Nozzles (X: -64m to -77m)
    thrust_sec = [
        (-64.5, 10.4, 9.8, 9.8, 0.28),
        (-58.0,  8.9, 8.5, 8.5, 0.28),
    ]
    me_thrust = make_faceted_hull_mesh("Kunlun_Thrust_Block", thrust_sec, mats["hull_dark"])
    spawn_instance("Kunlun_Aft_Thrust_Block", me_thrust, col, bevel_w=0.08)

    me_bell, me_plasma, me_throat = make_fusion_nozzle_meshes(mats)
    nozzle_offsets = [(-5.2, -4.9), (5.2, -4.9), (-5.2, 4.9), (5.2, 4.9)]
    for idx, (ny, nz) in enumerate(nozzle_offsets):
        spawn_instance(f"Kunlun_Fusion_Nozzle_{idx}", me_bell, col, loc=(-64.2, ny, nz))
        ob_pl = spawn_instance(f"Kunlun_Plasma_Core_{idx}", me_plasma, col, loc=(-64.2, ny, nz))
        ob_pl.visible_shadow = False
        ob_pl.visible_diffuse = False  # Prevents washing out dark inner guiding ribs while preserving glossy reflections!
        ob_th = spawn_instance(f"Kunlun_Plasma_Throat_{idx}", me_throat, col, loc=(-64.2, ny, nz))
        ob_th.visible_shadow = False

    # Navigation Strobes (Port Red / Starboard Green)
    bm_red = bmesh.new()
    bmesh.ops.create_uvsphere(bm_red, u_segments=16, v_segments=12, radius=0.30)
    me_red = bpy.data.meshes.new("Nav_Beacon_Red")
    bm_red.to_mesh(me_red)
    bm_red.free()
    finish_mesh(me_red, mats["glow_nav_red"], smooth=True)

    bm_grn = bmesh.new()
    bmesh.ops.create_uvsphere(bm_grn, u_segments=16, v_segments=12, radius=0.30)
    me_grn = bpy.data.meshes.new("Nav_Beacon_Green")
    bm_grn.to_mesh(me_grn)
    bm_grn.free()
    finish_mesh(me_grn, mats["glow_nav_green"], smooth=True)

    for nx, ny, nz in ((5.0, 13.7, 2.8), (64.0, 3.8, 1.8), (-63.5, 10.4, 6.2)):
        # Standard maritime/aerospace convention: Port (+Y) Red, Starboard (-Y) Green
        spawn_instance(f"Kunlun_NavRed_{int(nx)}", me_red, col, loc=(nx, ny, nz))
        spawn_instance(f"Kunlun_NavGrn_{int(nx)}", me_grn, col, loc=(nx, -ny, nz))

    return col
