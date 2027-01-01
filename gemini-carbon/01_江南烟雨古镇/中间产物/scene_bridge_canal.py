# -*- coding: utf-8 -*-
"""
Canal Waterway, Beveled Stone Embankments, Water-Landing Docks (青石埠头),
and Radial-Voussoir Single-Arch Stone Bridge (单孔石拱桥) for 01_江南烟雨古镇.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


BRIDGE_Y = 16.0
CANAL_HALF_W = 5.55


def canal_center_x(y):
    """Gentle Jiangnan S-curve waterway centered at X=0 around the stone bridge (Y=16)."""
    dy = y - BRIDGE_Y
    # Flat tangent right around the stone bridge (y in [11, 21]) for clean bridge alignment
    blend = min(1.0, (abs(dy) / 8.0) ** 1.4)
    return blend * 1.75 * math.sin(dy * 0.036)


def canal_tangent_yaw(y):
    eps = 0.25
    dx = canal_center_x(y + eps) - canal_center_x(y - eps)
    return math.atan2(dx, 2.0 * eps)


def set_smooth(me):
    if len(me.polygons) > 0:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))


def get_or_make_col(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.objects
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def link_instance(col, name, mesh, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.scale = scale
    col.objects.link(obj)
    return obj


def make_beveled_box_mesh(name, sx, sy, sz, bevel_w=0.022, segs=2, mat=None, noise_amp=0.006, seed=1):
    """Create a beveled, subtly organic stone/timber block shared mesh."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    # Subdivide long stones slightly so faces catch subtle rock irregularity
    if max(sx, sy) > 0.65:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
    bmesh.ops.bevel(
        bm,
        geom=bm.edges[:],
        offset=min(bevel_w, min(sx, sy, sz) * 0.28),
        segments=segs,
        profile=0.55,
        affect="EDGES",
    )
    if noise_amp > 0:
        rng = random.Random(seed)
        for v in bm.verts:
            v.co.x += rng.uniform(-noise_amp, noise_amp)
            v.co.y += rng.uniform(-noise_amp, noise_amp)
            v.co.z += rng.uniform(-noise_amp * 0.6, noise_amp * 0.6)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    if mat:
        me.materials.append(mat)
    return me


def make_voussoir_mesh(name, r_in, r_out, d_angle, depth_y, bevel_w=0.018, mat=None):
    """Create a true radial wedge-shaped beveled arch voussoir stone (拱券楔形青石)."""
    bm = bmesh.new()
    a0 = -d_angle * 0.492  # tiny mortar reveal gap between stones
    a1 = d_angle * 0.492
    sub = 3
    ring_front = []
    ring_back = []
    for k in range(sub + 1):
        a = a0 + (a1 - a0) * (k / sub)
        ring_front.append((r_in * math.sin(a), -depth_y * 0.5, r_in * math.cos(a)))
    for k in range(sub, -1, -1):
        a = a0 + (a1 - a0) * (k / sub)
        ring_front.append((r_out * math.sin(a), -depth_y * 0.5, r_out * math.cos(a)))

    fv = [bm.verts.new(p) for p in ring_front]
    bv = [bm.verts.new((p[0], depth_y * 0.5, p[2])) for p in ring_front]
    f_front = bm.faces.new(fv[::-1])
    f_back = bm.faces.new(bv)
    n = len(fv)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([fv[i], fv[j], bv[j], bv[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel_w, segments=2, profile=0.65, affect="EDGES")
    # Planar guard inset on front/back faces so smooth shading never bends flat stone face normals into convex mirrors!
    cap_faces = [f for f in bm.faces if abs(f.normal.y) > 0.95 and len(f.verts) >= 6]
    if cap_faces:
        bmesh.ops.inset_individual(bm, faces=cap_faces, thickness=0.012, depth=0.0)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    if mat:
        me.materials.append(mat)
    return me


def make_lotus_post_mesh(name, height=1.18, width=0.22, mat=None):
    """Carved stone balustrade post (雕花石栏望柱) with square shaft, waist moulding, and 3D lotus-bud finial."""
    bm = bmesh.new()
    # Square chamfered shaft from z=0 to z=height*0.72
    shaft_h = height * 0.72
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= width
        v.co.y *= width
        v.co.z = (v.co.z + 0.5) * shaft_h
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.015, segments=2, affect="EDGES")

    # Carved necking & lotus-petal finial (revolved profile with 16 radial segments + petal fluting)
    profile = [
        (width * 0.56, shaft_h),
        (width * 0.62, shaft_h + 0.03),
        (width * 0.56, shaft_h + 0.06),
        (width * 0.36, shaft_h + 0.09),
        (width * 0.52, shaft_h + 0.14),
        (width * 0.58, shaft_h + 0.20),
        (width * 0.46, shaft_h + 0.26),
        (width * 0.24, shaft_h + 0.31),
        (width * 0.05, height),
        (0.0, height + 0.015),
    ]
    n_seg = 20
    rings = []
    for r_idx, (rad, pz) in enumerate(profile):
        ring = []
        for s in range(n_seg):
            ang = 2.0 * math.pi * s / n_seg
            # Add lotus-petal relief undulation on bulb rings
            petal = 1.0 + (0.09 * math.cos(8.0 * ang) if 4 <= r_idx <= 7 else 0.0)
            rr = rad * petal
            ring.append(bm.verts.new((rr * math.cos(ang), rr * math.sin(ang), pz)))
        rings.append(ring)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(n_seg):
            sn = (s + 1) % n_seg
            if i == len(rings) - 2:
                bm.faces.new([r0[s], r0[sn], r1[0]])
                break
        if i < len(rings) - 2:
            for s in range(n_seg):
                sn = (s + 1) % n_seg
                bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])
    # Cap bottom of collar
    bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    if mat:
        me.materials.append(mat)
    return me


def make_balustrade_panel_mesh(name, length=1.15, height=0.72, thick=0.11, mat=None):
    """Carved stone balustrade panel (浮雕栏板) with top handrail, bottom plinth, recessed panel & cloud medallion."""
    bm = bmesh.new()

    def add_part(sx, sy, sz, cx, cy, cz, bev=0.010):
        g = bmesh.ops.create_cube(bm, size=1.0)
        vs = g["verts"]
        for v in vs:
            v.co = Vector((v.co.x * sx + cx, v.co.y * sy + cy, v.co.z * sz + cz))
        es = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=es, offset=min(bev, min(sx, sy, sz) * 0.25), segments=2, affect="EDGES")

    # Bottom stone sill (地栿) & waist rail (寻杖)
    add_part(length, thick * 1.25, 0.11, 0, 0, 0.055)
    add_part(length, thick * 1.35, 0.11, 0, 0, height - 0.055, bev=0.022)
    # Recessed inner stone slab
    add_part(length * 0.94, thick * 0.65, height - 0.26, 0, 0, height * 0.50, bev=0.008)
    # Raised outer moulding frame (束腰边线)
    add_part(length * 0.84, thick * 0.92, 0.05, 0, 0, height - 0.17)
    add_part(length * 0.84, thick * 0.92, 0.05, 0, 0, 0.17)
    add_part(0.06, thick * 0.92, height - 0.34, -length * 0.40, 0, height * 0.50)
    add_part(0.06, thick * 0.92, height - 0.34, length * 0.40, 0, height * 0.50)
    # Central raised diamond/ruyi cloud medallion (如意菱花浮雕心)
    g = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=min(length * 0.18, 0.16))
    for v in g["verts"]:
        v.co.x *= 1.35
        v.co.y *= 0.48
        v.co.z = v.co.z * 0.85 + height * 0.50

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    if mat:
        me.materials.append(mat)
    return me


def make_mooring_ring_mesh(name, mat_stone, mat_iron):
    """Stone mooring pier block with wrought-iron ring (系船铁环)."""
    bm = bmesh.new()
    # Iron bracket & hanging ring
    n_u, n_v = 20, 10
    R, r = 0.095, 0.016
    rings = []
    for i in range(n_u):
        u = 2.0 * math.pi * i / n_u
        ring = []
        for j in range(n_v):
            v = 2.0 * math.pi * j / n_v
            px = (R + r * math.cos(v)) * math.cos(u)
            py = r * math.sin(v)
            pz = (R + r * math.cos(v)) * math.sin(u) - R * 0.7
            ring.append(bm.verts.new((px, py, pz)))
        rings.append(ring)
    for i in range(n_u):
        inext = (i + 1) % n_u
        for j in range(n_v):
            jnext = (j + 1) % n_v
            bm.faces.new([rings[i][j], rings[inext][j], rings[inext][jnext], rings[i][jnext]])
    for f in bm.faces:
        f.material_index = 1
    # Staple pin into stone wall
    g = bmesh.ops.create_cube(bm, size=1.0)
    for v in g["verts"]:
        v.co = Vector((v.co.x * 0.06, v.co.y * 0.12 + 0.04, v.co.z * 0.06))
    for f in bm.faces:
        if f.material_index == 0 and any(v in g["verts"] for v in f.verts):
            f.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    me.materials.append(mat_stone)
    me.materials.append(mat_iron)
    return me


def build_canal_and_embankments(mats):
    col_water = get_or_make_col("01_Canal_And_Embankments")
    rng = random.Random(2026)

    # 1. Subdivided Water Surface (Z = 0.0) & Riverbed (Z = -1.8)
    ny, nx = 280, 72
    y_min, y_max = -24.0, 145.0
    bm_w = bmesh.new()
    grid = []
    for iy in range(ny + 1):
        y = y_min + (y_max - y_min) * (iy / ny)
        cx = canal_center_x(y)
        row = []
        for ix in range(nx + 1):
            t = (ix / nx) * 2.0 - 1.0
            x = cx + t * (CANAL_HALF_W + 4.5)
            # Micro vertex wave so silhouette edge against stones is organic
            wz = 0.008 * math.sin(x * 2.4 + y * 1.7) * math.cos(y * 1.1 - x * 0.9)
            row.append(bm_w.verts.new((x, y, wz)))
        grid.append(row)
    for iy in range(ny):
        for ix in range(nx):
            bm_w.faces.new([grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]])
    me_w = bpy.data.meshes.new("Mesh_CanalWater")
    bm_w.to_mesh(me_w)
    bm_w.free()
    set_smooth(me_w)
    me_w.materials.append(mats["water"])
    link_instance(col_water, "Canal_Water_Surface", me_w)

    # Riverbed plane
    bm_rb = bmesh.new()
    v0 = bm_rb.verts.new((-45.0, y_min, -1.85))
    v1 = bm_rb.verts.new((45.0, y_min, -1.85))
    v2 = bm_rb.verts.new((45.0, y_max, -1.85))
    v3 = bm_rb.verts.new((-45.0, y_max, -1.85))
    bm_rb.faces.new([v0, v1, v2, v3])
    me_rb = bpy.data.meshes.new("Mesh_Riverbed")
    bm_rb.to_mesh(me_rb)
    bm_rb.free()
    me_rb.materials.append(mats["riverbed"])
    link_instance(col_water, "Canal_Riverbed", me_rb)

    # 2. Shared Ashlar Stone Block Prototypes for Embankments, Coping & Walkways
    stone_protos = [
        make_beveled_box_mesh(f"Proto_BankStone_{i}", 0.52, 0.95 + 0.14 * (i % 3), 0.32,
                              bevel_w=0.024, segs=2, mat=mats["bluestone_wet"], noise_amp=0.007, seed=10 + i)
        for i in range(6)
    ]
    coping_proto = make_beveled_box_mesh(
        "Proto_CopingSlab", 0.68, 1.12, 0.16, bevel_w=0.022, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.004, seed=77
    )
    paver_protos = [
        make_beveled_box_mesh(f"Proto_Paver_{i}", 0.92, 0.58, 0.10, bevel_w=0.016, segs=2,
                              mat=mats["bluestone_wet"], noise_amp=0.003, seed=90 + i)
        for i in range(4)
    ]
    ring_proto = make_mooring_ring_mesh("Proto_MooringRing", mats["bluestone_wet"], mats["iron"])

    # Dock cutout Y intervals where stone steps descend into the water:
    # Left bank (-1): Hero foreground dock at y=-6.2, Bridge-side mossy dock at y=11.6, Mid dock at y=28.5
    # Right bank (+1): Opposite dock at y=3.0, Mid dock at y=23.0
    left_docks = [-6.2, 11.6, 28.5]
    right_docks = [3.0, 23.0]

    def in_dock_gap(side, y):
        docks = left_docks if side < 0 else right_docks
        return any(abs(y - dy) < 1.55 for dy in docks)

    # Build staggered 4-course stone embankments along both sides from y=-18 to y=74
    idx = 0
    for side in (-1, 1):
        for course in range(4):
            cz = -0.10 + course * 0.31
            y_cur = -18.0 + (0.52 if course % 2 else 0.0)
            while y_cur < 74.0:
                step_y = 1.04
                # Leave space for top 2 courses at water-landing docks
                if course >= 2 and in_dock_gap(side, y_cur):
                    y_cur += step_y
                    continue
                cx = canal_center_x(y_cur)
                yaw = canal_tangent_yaw(y_cur)
                bx = cx + side * (CANAL_HALF_W + 0.22 + rng.uniform(-0.015, 0.015))
                proto = stone_protos[(idx + course) % len(stone_protos)]
                link_instance(
                    col_water,
                    f"BankStone_{'L' if side < 0 else 'R'}_{idx}",
                    proto,
                    loc=(bx, y_cur, cz),
                    rot=(rng.uniform(-0.008, 0.008), rng.uniform(-0.008, 0.008), yaw),
                )
                idx += 1
                y_cur += step_y

        # Top coping stone bar & 3-row riverside bluestone walkway (Z = 0.98m)
        y_cur = -18.0
        while y_cur < 74.0:
            cx = canal_center_x(y_cur)
            yaw = canal_tangent_yaw(y_cur)
            if not in_dock_gap(side, y_cur):
                bx = cx + side * (CANAL_HALF_W + 0.28)
                link_instance(
                    col_water,
                    f"BankCoping_{'L' if side < 0 else 'R'}_{idx}",
                    coping_proto,
                    loc=(bx, y_cur, 1.04),
                    rot=(0.0, 0.0, yaw),
                )
                idx += 1
            # Mooring iron rings every ~5.5m along waterfront
            if abs((y_cur + 18.0) % 5.6) < 0.55 and y_cur < 48.0 and not in_dock_gap(side, y_cur):
                rx = cx + side * (CANAL_HALF_W - 0.02)
                ryaw = yaw + (math.pi * 0.5 if side < 0 else -math.pi * 0.5)
                link_instance(col_water, f"MooringRing_{idx}", ring_proto, loc=(rx, y_cur, 0.58), rot=(0, 0, ryaw))
            y_cur += 1.12

        # Wet cobblestone walkway slabs behind coping (width ~2.8m)
        y_cur = -18.0
        row_id = 0
        while y_cur < 66.0:
            cx = canal_center_x(y_cur)
            yaw = canal_tangent_yaw(y_cur)
            for r in range(4):
                px = cx + side * (CANAL_HALF_W + 1.05 + r * 0.90)
                stagger_y = y_cur + (0.28 if r % 2 else 0.0)
                link_instance(
                    col_water,
                    f"WalkPaver_{'L' if side < 0 else 'R'}_{row_id}_{r}",
                    paver_protos[(row_id + r) % len(paver_protos)],
                    loc=(px, stagger_y, 0.98 + rng.uniform(-0.005, 0.005)),
                    rot=(rng.uniform(-0.01, 0.01), rng.uniform(-0.01, 0.01), yaw),
                )
            row_id += 1
            y_cur += 0.60

        # Continuous ground base strip under buildings & rear alleys all the way to distant horizon so zero water/sky gaps
        bm_g = bmesh.new()
        g_rows = []
        for iy in range(68):
            yy = -22.0 + iy * 2.45
            cx = canal_center_x(yy)
            x_in = cx + side * (CANAL_HALF_W + 0.25)
            x_out = cx + side * (CANAL_HALF_W + 38.0)
            if side < 0:
                g_rows.append((bm_g.verts.new((x_out, yy, 0.94)), bm_g.verts.new((x_in, yy, 0.94))))
            else:
                g_rows.append((bm_g.verts.new((x_in, yy, 0.94)), bm_g.verts.new((x_out, yy, 0.94))))
        for iy in range(len(g_rows) - 1):
            bm_g.faces.new([g_rows[iy][0], g_rows[iy][1], g_rows[iy + 1][1], g_rows[iy + 1][0]])
        me_g = bpy.data.meshes.new(f"Mesh_BankGround_{'L' if side < 0 else 'R'}")
        bm_g.to_mesh(me_g)
        bm_g.free()
        me_g.materials.append(mats["bluestone_wet"])
        link_instance(col_water, f"BankGround_{'L' if side < 0 else 'R'}", me_g)

    # 3. Build Water-Landing Stone Step Docks (下水青石埠头台阶：分层错缝砌石侧墙+系船石柱)
    step_proto = make_beveled_box_mesh(
        "Proto_DockStep", 0.38, 2.55, 0.19, bevel_w=0.022, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.005, seed=303
    )
    cheek_block_proto = make_beveled_box_mesh(
        "Proto_DockCheekBlock", 1.38, 0.30, 0.30, bevel_w=0.022, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.005, seed=304
    )
    cheek_cap_proto = make_beveled_box_mesh(
        "Proto_DockCheekCap", 1.46, 0.36, 0.14, bevel_w=0.020, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.004, seed=305
    )
    bollard_proto = make_lotus_post_mesh("Proto_DockBollard", height=0.66, width=0.20, mat=mats["bluestone_wet"])

    for side, docks in ((-1, left_docks), (1, right_docks)):
        for d_i, dy in enumerate(docks):
            cx = canal_center_x(dy)
            yaw = canal_tangent_yaw(dy)
            # 6 steps descending from Z=0.90 down into water Z=-0.05 (tucked cleanly into embankment line)
            for s in range(6):
                sz = 0.88 - s * 0.18
                dist = (CANAL_HALF_W + 0.58) - s * 0.25
                sx = cx + side * dist
                link_instance(
                    col_water,
                    f"DockStep_{side}_{d_i}_{s}",
                    step_proto,
                    loc=(sx, dy, sz),
                    rot=(0.0, 0.0, yaw),
                )
            # Flanking 3-course ashlar stone cheek walls + coping cap & mooring bollards
            for end_s in (-1, 1):
                cy = dy + end_s * 1.42
                for c_lv in range(3):
                    kx = cx + side * (CANAL_HALF_W + 0.05 + c_lv * 0.12)
                    link_instance(
                        col_water,
                        f"DockCheek_{side}_{d_i}_{end_s}_{c_lv}",
                        cheek_block_proto,
                        loc=(kx, cy, 0.16 + c_lv * 0.30),
                        rot=(0.0, 0.0, yaw),
                    )
                link_instance(
                    col_water,
                    f"DockCheekCap_{side}_{d_i}_{end_s}",
                    cheek_cap_proto,
                    loc=(cx + side * (CANAL_HALF_W + 0.22), cy, 0.98),
                    rot=(0.0, 0.0, yaw),
                )
                link_instance(
                    col_water,
                    f"DockBollard_{side}_{d_i}_{end_s}",
                    bollard_proto,
                    loc=(cx + side * (CANAL_HALF_W + 0.62), cy, 0.98),
                    rot=(0.0, 0.0, yaw),
                )

    return col_water


def build_single_arch_stone_bridge(mats):
    """Build the Hero Single-Arch Stone Bridge (单孔石拱桥) at Y = BRIDGE_Y (16.0m)."""
    col_br = get_or_make_col("02_Single_Arch_Stone_Bridge")
    rng = random.Random(8801)

    # Geometry constants
    # Arch center at (0, BRIDGE_Y, z_center=0.45), inner arch radius R_in = 3.90m (clear span = 7.80m, crown z = 4.35m)
    z_c = 0.42
    r_in = 3.92
    r_out = 4.36
    br_w = 3.65  # Bridge width along Y: [BRIDGE_Y - 1.825, BRIDGE_Y + 1.825]
    half_total_x = 8.35  # Total bridge span including stepped approaches reaching onto both banks

    def deck_z(ax):
        """Smooth traditional Jiangnan humpback bridge deck curve Z(x) from bank Z=1.08 up to crown Z=5.12.
        Strictly stays >= 0.24m ABOVE the arch extrados & keystone (z_c + r_out + 0.09 = 4.87m) so balustrades
        sit cleanly on the stone deck cornice with ZERO intersection against the radial arch voussoirs!
        """
        ax = abs(ax)
        if ax >= half_total_x:
            return 1.08
        t = ax / half_total_x
        return 1.08 + (5.12 - 1.08) * (math.cos(t * math.pi * 0.5) ** 1.18)

    # 1. Outer Ring Radial Beveled Voussoirs (前后两道外露径向倒角拱券石 + 龙门石)
    n_voussoirs = 35
    max_ang = math.radians(87.0)
    d_ang = (2.0 * max_ang) / n_voussoirs
    voussoir_proto = make_voussoir_mesh(
        "Proto_BridgeVoussoir", r_in=r_in, r_out=r_out, d_angle=d_ang, depth_y=0.42,
        bevel_w=0.018, mat=mats["bluestone_wet"]
    )
    keystone_proto = make_voussoir_mesh(
        "Proto_BridgeKeystone", r_in=r_in - 0.04, r_out=r_out + 0.09, d_angle=d_ang * 1.12, depth_y=0.48,
        bevel_w=0.020, mat=mats["bluestone_wet"]
    )

    for face_s in (-1, 1):
        fy = BRIDGE_Y + face_s * (br_w * 0.5 - 0.19)
        for i in range(n_voussoirs):
            ang = -max_ang + (i + 0.5) * d_ang
            is_key = (i == n_voussoirs // 2)
            # Rotate around Y axis so (r*sin(a), y, r*cos(a)) sits radially around (0, fy, z_c)
            link_instance(
                col_br,
                f"Bridge_Voussoir_{'F' if face_s < 0 else 'B'}_{i}",
                keystone_proto if is_key else voussoir_proto,
                loc=(0.0, fy, z_c),
                rot=(0.0, ang, 0.0),
            )

    # 2. Inner Barrel-Vault Staggered Stone Courses (券洞内壁错缝条石砌块)
    n_vault_courses = 33
    d_vang = (2.0 * max_ang) / n_vault_courses
    vault_stone_proto = make_voussoir_mesh(
        "Proto_VaultLinerStone", r_in=r_in + 0.005, r_out=r_in + 0.34, d_angle=d_vang, depth_y=0.62,
        bevel_w=0.015, mat=mats["bluestone_wet"]
    )
    for ic in range(n_vault_courses):
        ang = -max_ang + (ic + 0.5) * d_vang
        y_shift = 0.28 if (ic % 2 == 1) else 0.0
        y_pos = -br_w * 0.5 + 0.52 + y_shift
        s_idx = 0
        while y_pos <= br_w * 0.5 - 0.45:
            link_instance(
                col_br,
                f"Bridge_VaultStone_{ic}_{s_idx}",
                vault_stone_proto,
                loc=(0.0, BRIDGE_Y + y_pos, z_c),
                rot=(0.0, ang, 0.0),
            )
            y_pos += 0.62
            s_idx += 1

    # 3. Solid Stone Abutment Piers & Spandrel Ashlar Courses (桥台与桥身侧墙错缝青石块)
    spandrel_protos = [
        make_beveled_box_mesh(f"Proto_SpandrelStone_{k}", 0.68, 0.38, 0.30,
                              bevel_w=0.018, segs=2, mat=mats["bluestone_wet"], noise_amp=0.005, seed=500 + k)
        for k in range(4)
    ]
    abut_proto = make_beveled_box_mesh(
        "Proto_BridgeAbutment", 2.1, br_w + 0.36, 1.65, bevel_w=0.028, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.008, seed=510
    )
    for side in (-1, 1):
        # Heavy stone bridge abutment pier seated in canal water on each side of the arch
        link_instance(
            col_br,
            f"Bridge_Abutment_{'L' if side < 0 else 'R'}",
            abut_proto,
            loc=(side * (r_in + 0.98), BRIDGE_Y, 0.32),
        )
        # Sculpted beast-head stone drainage spouts (螭首吸水兽) on spandrels
        bm_sp = bmesh.new()
        for sx_p, sy_p, sz_p, cy_p, cz_p in (
            (0.28, 0.24, 0.24, 0.06, 0.02),
            (0.22, 0.26, 0.17, 0.22, -0.02),
            (0.16, 0.14, 0.10, 0.34, -0.05),
        ):
            g_s = bmesh.ops.create_cube(bm_sp, size=1.0)
            for v in g_s["verts"]:
                v.co = Vector((v.co.x * sx_p, v.co.y * sy_p + cy_p, v.co.z * sz_p + cz_p))
        bmesh.ops.bevel(bm_sp, geom=bm_sp.edges[:], offset=0.022, segments=2, affect="EDGES")
        bmesh.ops.recalc_face_normals(bm_sp, faces=bm_sp.faces[:])
        spout_proto = bpy.data.meshes.new(f"Proto_CarvedSpout_{side}")
        bm_sp.to_mesh(spout_proto)
        bm_sp.free()
        set_smooth(spout_proto)
        spout_proto.materials.append(mats["bluestone_wet"])
        for f_s in (-1, 1):
            link_instance(
                col_br,
                f"Bridge_Spout_{side}_{f_s}",
                spout_proto,
                loc=(side * 3.65, BRIDGE_Y + f_s * (br_w * 0.5 - 0.04), 2.95),
                rot=(0.0, 0.0, 0.0 if f_s > 0 else math.pi),
            )

    # Spandrel side-wall ashlar blocks filling strictly between arch extrados (r_out + 0.14) and deck cornice (deck_z - 0.16)
    sp_id = 0
    for face_s in (-1, 1):
        fy = BRIDGE_Y + face_s * (br_w * 0.5 - 0.20)
        zc = 0.65
        row = 0
        while zc < 4.95:
            xc = -half_total_x + (0.34 if row % 2 else 0.0)
            while xc <= half_total_x:
                top_z = deck_z(xc) - 0.17
                # Keep full half-block margin outside arch extrados so rectangular spandrel corners never clip curved voussoirs
                arch_ext_z = (z_c + math.sqrt(max(0.0, (r_out + 0.12) ** 2 - (max(0.0, abs(xc) - 0.34)) ** 2))) if abs(xc) < r_out + 0.46 else 0.0
                if (zc + 0.15) < top_z and (zc - 0.15) > arch_ext_z:
                    link_instance(
                        col_br,
                        f"Bridge_Spandrel_{'F' if face_s < 0 else 'B'}_{sp_id}",
                        spandrel_protos[sp_id % len(spandrel_protos)],
                        loc=(xc, fy, zc),
                    )
                    sp_id += 1
                xc += 0.68
            zc += 0.30
            row += 1

    # Solid inner bridge core fill recessed cleanly behind voussoirs & vault liner so zero z-fighting or light leaks
    bm_core = bmesh.new()
    n_cx = 48
    front_top, front_bot, back_top, back_bot = [], [], [], []
    core_wy = br_w * 0.5 - 0.44
    for i in range(n_cx + 1):
        xx = -half_total_x + 2.0 * half_total_x * (i / n_cx)
        zt = deck_z(xx) - 0.12
        if abs(xx) < r_in + 0.36:
            zb = z_c + math.sqrt(max(0.0, (r_in + 0.36) ** 2 - xx * xx))
        else:
            zb = 0.45
        zb = min(zb, zt - 0.12)
        front_top.append(bm_core.verts.new((xx, BRIDGE_Y - core_wy, zt)))
        front_bot.append(bm_core.verts.new((xx, BRIDGE_Y - core_wy, zb)))
        back_top.append(bm_core.verts.new((xx, BRIDGE_Y + core_wy, zt)))
        back_bot.append(bm_core.verts.new((xx, BRIDGE_Y + core_wy, zb)))
    for i in range(n_cx):
        bm_core.faces.new([front_bot[i], front_bot[i + 1], front_top[i + 1], front_top[i]])
        bm_core.faces.new([back_top[i], back_top[i + 1], back_bot[i + 1], back_bot[i]])
        bm_core.faces.new([front_top[i], back_top[i], back_top[i + 1], front_top[i + 1]])
        bm_core.faces.new([front_bot[i + 1], back_bot[i + 1], back_bot[i], front_bot[i]])
    bmesh.ops.recalc_face_normals(bm_core, faces=bm_core.faces[:])
    me_core = bpy.data.meshes.new("Mesh_BridgeCore")
    bm_core.to_mesh(me_core)
    bm_core.free()
    me_core.materials.append(mats["bluestone_wet"])
    link_instance(col_br, "Bridge_SolidCore", me_core)

    # Continuous curved stone deck cornice / fascia ledge (桥面外挑压栏石檐) seating the balustrades cleanly above arch ring
    cornice_seg_proto = make_beveled_box_mesh(
        "Proto_BridgeCorniceSeg", 1.0, 0.32, 0.14, bevel_w=0.020, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.003, seed=605
    )

    # 4. Stepped Bluestone Bridge Deck (桥面条石台阶 + 桥顶石板，收于侧墙之内绝不穿出拱侧)
    step_bar_proto = make_beveled_box_mesh(
        "Proto_BridgeStepBar", 0.46, br_w - 0.54, 0.20, bevel_w=0.020, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.004, seed=601
    )
    crown_slab_proto = make_beveled_box_mesh(
        "Proto_BridgeCrownSlab", 1.75, br_w - 0.48, 0.20, bevel_w=0.022, segs=2,
        mat=mats["bluestone_wet"], noise_amp=0.003, seed=602
    )
    # Central crown platform
    link_instance(col_br, "Bridge_CrownSlab", crown_slab_proto, loc=(0.0, BRIDGE_Y, deck_z(0.0)))
    # Steps ascending both sides
    for side in (-1, 1):
        for s in range(19):
            xx = side * (1.02 + s * 0.39)
            zz = deck_z(xx)
            link_instance(col_br, f"Bridge_Step_{'L' if side < 0 else 'R'}_{s}", step_bar_proto, loc=(xx, BRIDGE_Y, zz - 0.04))

    # 5. Carved Stone Balustrades & Lotus-Capped Posts (雕花石栏望柱与浮雕栏板)
    post_proto = make_lotus_post_mesh("Proto_BridgeLotusPost", height=1.18, width=0.22, mat=mats["bluestone_wet"])
    panel_proto = make_balustrade_panel_mesh("Proto_BridgeReliefPanel", length=1.06, height=0.74, thick=0.11, mat=mats["bluestone_wet"])
    drum_proto = make_beveled_box_mesh(
        "Proto_BridgeDrumStone", 0.58, 0.26, 0.78, bevel_w=0.08, segs=3,
        mat=mats["bluestone_wet"], noise_amp=0.004, seed=620
    )

    n_posts_half = 7
    post_xs = [-half_total_x + i * (half_total_x / n_posts_half) for i in range(n_posts_half)] + [0.0] + [
        (i + 1) * (half_total_x / n_posts_half) for i in range(n_posts_half)
    ]
    for face_s in (-1, 1):
        py = BRIDGE_Y + face_s * (br_w * 0.5 - 0.15)
        for idx_p, px in enumerate(post_xs):
            pz = deck_z(px) + 0.05
            link_instance(col_br, f"Bridge_Post_{'F' if face_s < 0 else 'B'}_{idx_p}", post_proto, loc=(px, py, pz))
            if idx_p < len(post_xs) - 1:
                px_next = post_xs[idx_p + 1]
                pz_next = deck_z(px_next) + 0.05
                mx = 0.5 * (px + px_next)
                mz = 0.5 * (pz + pz_next)
                dx = px_next - px
                dz = pz_next - pz
                seg_len = math.hypot(dx, dz)
                pitch = -math.atan2(dz, dx)
                # Projecting stone cornice bar directly under the balustrade bay
                link_instance(
                    col_br,
                    f"Bridge_Cornice_{'F' if face_s < 0 else 'B'}_{idx_p}",
                    cornice_seg_proto,
                    loc=(mx, BRIDGE_Y + face_s * (br_w * 0.5 - 0.13), mz - 0.07),
                    rot=(0.0, pitch, 0.0),
                    scale=(seg_len + 0.06, 1.0, 1.0),
                )
                link_instance(
                    col_br,
                    f"Bridge_Panel_{'F' if face_s < 0 else 'B'}_{idx_p}",
                    panel_proto,
                    loc=(mx, py, mz),
                    rot=(0.0, pitch, 0.0),
                    scale=((seg_len - 0.18) / 1.06, 1.0, 1.0),
                )
        # Entrance drum-stones (抱鼓石) at both ends
        for end_s in (-1, 1):
            ex = end_s * (half_total_x + 0.34)
            link_instance(col_br, f"Bridge_Drum_{face_s}_{end_s}", drum_proto, loc=(ex, py, 1.38))

    return col_br
