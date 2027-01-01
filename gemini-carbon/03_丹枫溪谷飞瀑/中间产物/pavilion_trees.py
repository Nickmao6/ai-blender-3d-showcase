# -*- coding: utf-8 -*-
"""
Classical Cliffside Hexagonal Double-Eave Pavilion (六角重檐攒尖飞檐古亭),
Winding Stone Steps & Classical Stone Lanterns, Gnarled Red Maple & Golden Ginkgo Trees,
5-Lobed Palmate Maple Leaf Cluster Instancing & Floating/Resting Fallen Leaves.
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler
from canyon_water import canyon_elevation, _smooth_mesh, _link_obj

PAV_CENTER = Vector((9.6, 17.8, 5.25))


def _make_box(bm, center, size, rot_z=0.0, mat_idx=0):
    m = (
        Matrix.Translation(Vector(center))
        @ Matrix.Rotation(rot_z, 4, 'Z')
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    res = bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def _make_cyl(bm, p0, p1, r0, r1, segs=16, mat_idx=0, cap=True):
    v0, v1 = Vector(p0), Vector(p1)
    dv = v1 - v0
    length = dv.length
    if length < 1e-5:
        return
    mid = (v0 + v1) * 0.5
    quat = dv.normalized().to_track_quat('Z', 'Y')
    m = Matrix.Translation(mid) @ quat.to_matrix().to_4x4()
    res = bmesh.ops.create_cone(
        bm, cap_ends=cap, cap_tris=False, segments=segs,
        radius1=r0, radius2=r1, depth=length, matrix=m
    )
    for v in res["verts"]:
        for f in v.link_faces:
            f.material_index = mat_idx


def _create_tile_proto(mat):
    """Curved classical Chinese semicylindrical roof tile (小青瓦筒瓦/板瓦组合, ~36 faces)."""
    bm = bmesh.new()
    segs_u, segs_v = 7, 4
    length, width, arch = 0.24, 0.145, 0.042
    grid = []
    for iv in range(segs_v + 1):
        tv = iv / segs_v
        y = (tv - 0.5) * length
        lip = 1.12 if iv == 0 else 1.0
        row = []
        for iu in range(segs_u + 1):
            tu = iu / segs_u
            ang = (tu - 0.5) * math.pi * 0.92
            x = math.sin(ang) * (width * 0.5) * lip
            z = math.cos(ang) * arch * lip
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for iv in range(segs_v):
        for iu in range(segs_u):
            bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
    bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=0.012)
    me = bpy.data.meshes.new("Proto_ClassicalGreyTile")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat)
    return me


def _create_windbell_proto(mat_bronze):
    """Classical bronze eave wind-chime bell (檐角铜风铃) with hanging leaf vane."""
    bm = bmesh.new()
    _make_cyl(bm, (0, 0, 0.0), (0, 0, -0.06), 0.004, 0.004, segs=6)
    _make_cyl(bm, (0, 0, -0.06), (0, 0, -0.10), 0.015, 0.048, segs=16)
    _make_cyl(bm, (0, 0, -0.10), (0, 0, -0.20), 0.048, 0.068, segs=16)
    _make_cyl(bm, (0, 0, -0.20), (0, 0, -0.215), 0.074, 0.070, segs=16)
    # Clapper & wind vane plate
    _make_cyl(bm, (0, 0, -0.19), (0, 0, -0.31), 0.005, 0.005, segs=6)
    _make_box(bm, (0, 0, -0.35), (0.065, 0.004, 0.095), rot_z=0.35)
    me = bpy.data.meshes.new("Proto_BronzeWindBell")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat_bronze)
    return me


def build_hexagonal_pavilion(col, mats):
    """
    Build the Cliffside Hexagonal Double-Eave Pavilion (六角重檐飞檐古亭) firmly rooted at PAV_CENTER:
    - Deep stone foundation plinth embedded 2.2m down into the basalt cliff promontory (zero floating!)
    - Carved hexagonal stone terrace & railings (entry opening on SE staircase side)
    - 6 vermilion lacquer pillars with carved lotus stone bases (覆盆石柱础)
    - Layered Efang beams, 12 multi-tier Dougong bracket sets, Plaque (丹枫亭)
    - Double-eave curved hexagonal roofs with 1,500+ real instanced grey tiles, upturned ridges, bronze finial & 12 bronze bells
    - Interior carved stone table, Go board + black/white stones, celadon tea set, 4 stone drum stools.
    """
    cx, cy, cz = PAV_CENTER.x, PAV_CENTER.y, PAV_CENTER.z
    # Rotate hexagon by 15 deg so west-facing bay opens directly toward the waterfall & main camera!
    rot0 = math.radians(15.0)
    hex_angles = [rot0 + k * (math.pi / 3.0) for k in range(6)]

    # Material slots: 0=carved_stone, 1=red_wood, 2=dark_wood, 3=grey_tile, 4=bronze, 5=plaque_wood
    bm = bmesh.new()

    # 1. Classical Layered Sumeru Stone Plinth (分层须弥座束腰线脚与砌石角柱 — never a plain flat grey wall!)
    # Stepped lower ashlar masonry courses
    _make_cyl(bm, (cx, cy, cz - 2.4), (cx, cy, cz - 1.15), 4.18, 4.02, segs=6, mat_idx=0)
    _make_cyl(bm, (cx, cy, cz - 1.15), (cx, cy, cz - 0.96), 4.10, 4.08, segs=6, mat_idx=0)  # Projecting stone belt course
    _make_cyl(bm, (cx, cy, cz - 0.96), (cx, cy, cz - 0.32), 3.84, 3.80, segs=6, mat_idx=0)  # Recessed Sumeru waist (束腰)
    _make_cyl(bm, (cx, cy, cz - 0.32), (cx, cy, cz - 0.12), 4.02, 3.98, segs=6, mat_idx=0)  # Overhanging lotus drip cornice (上枭混)
    _make_cyl(bm, (cx, cy, cz - 0.12), (cx, cy, cz + 0.16), 3.72, 3.68, segs=6, mat_idx=0)
    _make_cyl(bm, (cx, cy, cz + 0.16), (cx, cy, cz + 0.35), 3.48, 3.45, segs=6, mat_idx=0)
    _make_cyl(bm, (cx, cy, cz + 0.35), (cx, cy, cz + 0.50), 3.28, 3.25, segs=6, mat_idx=0)
    floor_z = cz + 0.50

    # Rotate hexagonal plinth courses to match hex_angles
    bmesh.ops.rotate(bm, verts=list(bm.verts), cent=(cx, cy, cz), matrix=Matrix.Rotation(rot0, 3, 'Z'))

    # Add 6 carved corner stone pilasters & recessed waist relief frames on the Sumeru pedestal!
    for k in range(6):
        ca = hex_angles[k]
        na = hex_angles[(k + 1) % 6]
        c_pos = Vector((cx + 3.86 * math.cos(ca), cy + 3.86 * math.sin(ca), cz - 0.64))
        _make_box(bm, c_pos, (0.36, 0.36, 0.68), rot_z=ca, mat_idx=0)
        mid_ang = (ca + na) * 0.5
        w_pos = Vector((cx + 3.36 * math.cos(mid_ang), cy + 3.36 * math.sin(mid_ang), cz - 0.64))
        _make_box(bm, w_pos, (0.14, 1.95, 0.36), rot_z=mid_ang, mat_idx=0)

    # 2. Carved Stone Balustrades & 美人靠 Bench on 5 sides (leave side k=4 SSW open for front-facing winding stone staircase!)
    r_rail = 2.98
    r_col = 2.38
    for k in range(6):
        a0, a1 = hex_angles[k], hex_angles[(k + 1) % 6]
        p0 = Vector((cx + r_rail * math.cos(a0), cy + r_rail * math.sin(a0), floor_z))
        p1 = Vector((cx + r_rail * math.cos(a1), cy + r_rail * math.sin(a1), floor_z))
        # Corner balustrade post + carved finial ball
        _make_box(bm, (p0.x, p0.y, floor_z + 0.44), (0.17, 0.17, 0.88), rot_z=a0, mat_idx=0)
        _make_cyl(bm, (p0.x, p0.y, floor_z + 0.88), (p0.x, p0.y, floor_z + 1.02), 0.10, 0.04, segs=12, mat_idx=0)

        if k == 4:
            # Front-valley entryway threshold steps leading directly onto the winding cliffside stone staircase!
            mid_e = (p0 + p1) * 0.5
            out_dir = (Vector((mid_e.x - cx, mid_e.y - cy, 0))).normalized()
            ang_e = math.atan2(out_dir.y, out_dir.x) + math.pi * 0.5
            for st in range(4):
                sp = mid_e + out_dir * (0.28 + st * 0.36)
                _make_box(bm, (sp.x, sp.y, floor_z - 0.07 - st * 0.13), (1.85, 0.40, 0.15), rot_z=ang_e, mat_idx=0)
            continue

        # Balustrade bottom sill, carved lattice panels, top handrail & inner timber bench (美人靠)
        mid = (p0 + p1) * 0.5
        edge = p1 - p0
        elen = edge.length
        eang = math.atan2(edge.y, edge.x)
        _make_box(bm, (mid.x, mid.y, floor_z + 0.10), (elen, 0.13, 0.14), rot_z=eang, mat_idx=0)
        _make_box(bm, (mid.x, mid.y, floor_z + 0.38), (elen - 0.18, 0.07, 0.36), rot_z=eang, mat_idx=0)
        _make_box(bm, (mid.x, mid.y, floor_z + 0.64), (elen, 0.16, 0.10), rot_z=eang, mat_idx=0)
        # Openwork carved window slots inside stone panel
        for s_off in (-0.32, 0.0, 0.32):
            tangent = edge.normalized() * (elen * s_off)
            _make_box(bm, (mid.x + tangent.x, mid.y + tangent.y, floor_z + 0.38), (0.12, 0.11, 0.30), rot_z=eang, mat_idx=0)

        # Inner wooden bench along back/side bays (skip k=2 & k=3 so view into carved stone table & Go board is crystal clear!)
        if k not in (2, 3):
            c0 = Vector((cx + r_col * math.cos(a0), cy + r_col * math.sin(a0), floor_z))
            c1 = Vector((cx + r_col * math.cos(a1), cy + r_col * math.sin(a1), floor_z))
            cmid = (c0 + c1) * 0.5
            cang = math.atan2(c1.y - c0.y, c1.x - c0.x)
            _make_box(bm, (cmid.x, cmid.y, floor_z + 0.44), ((c1 - c0).length - 0.25, 0.38, 0.07), rot_z=cang, mat_idx=1)

    # 3. Six Vermilion Pillars, Carved Lotus Stone Plinths (覆盆石柱础), Beams & Layered Dougong (斗拱)
    col_top_z = floor_z + 2.95
    upper_top_z = col_top_z + 1.38
    r_inner = 1.62

    def add_dougong(pos, rot_ang, scale=1.0):
        """3-tier interlocking classical Dougong bracket cluster."""
        px, py, pz = pos
        _make_box(bm, (px, py, pz + 0.05 * scale), (0.24 * scale, 0.24 * scale, 0.10 * scale), rot_z=rot_ang, mat_idx=2)
        _make_box(bm, (px, py, pz + 0.15 * scale), (0.48 * scale, 0.16 * scale, 0.10 * scale), rot_z=rot_ang, mat_idx=2)
        _make_box(bm, (px, py, pz + 0.15 * scale), (0.16 * scale, 0.54 * scale, 0.10 * scale), rot_z=rot_ang, mat_idx=2)
        _make_box(bm, (px, py, pz + 0.26 * scale), (0.68 * scale, 0.15 * scale, 0.11 * scale), rot_z=rot_ang, mat_idx=1)
        _make_box(bm, (px, py, pz + 0.26 * scale), (0.15 * scale, 0.76 * scale, 0.11 * scale), rot_z=rot_ang, mat_idx=1)

    for k in range(6):
        a0, a1 = hex_angles[k], hex_angles[(k + 1) % 6]
        px, py = cx + r_col * math.cos(a0), cy + r_col * math.sin(a0)
        qx, qy = cx + r_col * math.cos(a1), cy + r_col * math.sin(a1)

        # Carved lotus stone column base (石柱础)
        _make_box(bm, (px, py, floor_z + 0.05), (0.42, 0.42, 0.10), rot_z=a0, mat_idx=0)
        _make_cyl(bm, (px, py, floor_z + 0.10), (px, py, floor_z + 0.23), 0.22, 0.175, segs=18, mat_idx=0)
        # Main vermilion lacquer circular pillar
        _make_cyl(bm, (px, py, floor_z + 0.23), (px, py, col_top_z), 0.155, 0.145, segs=20, mat_idx=1)

        # Lower Efang & Pingbanfang lintel beams + Swallowtail lattice frieze (雀替/挂落)
        mx, my = (px + qx) * 0.5, (py + qy) * 0.5
        blen = math.hypot(qx - px, qy - py)
        bang = math.atan2(qy - py, qx - px)
        _make_box(bm, (mx, my, col_top_z - 0.16), (blen, 0.18, 0.22), rot_z=bang, mat_idx=1)
        _make_box(bm, (mx, my, col_top_z - 0.42), (blen, 0.12, 0.12), rot_z=bang, mat_idx=2)
        _make_box(bm, (mx, my, col_top_z + 0.02), (blen + 0.16, 0.24, 0.12), rot_z=bang, mat_idx=2)

        # Corner & mid-span Dougong brackets on lower eave
        add_dougong((px, py, col_top_z + 0.08), a0 + math.pi * 0.5, scale=1.0)
        add_dougong((mx, my, col_top_z + 0.08), bang, scale=0.92)

        # Upper tier recessed structure supporting the second roof eave
        ix, iy = cx + r_inner * math.cos(a0), cy + r_inner * math.sin(a0)
        jx, jy = cx + r_inner * math.cos(a1), cy + r_inner * math.sin(a1)
        _make_cyl(bm, (ix, iy, col_top_z + 0.15), (ix, iy, upper_top_z), 0.125, 0.118, segs=16, mat_idx=1)
        umx, umy = (ix + jx) * 0.5, (iy + jy) * 0.5
        ublen = math.hypot(jx - ix, jy - iy)
        _make_box(bm, (umx, umy, upper_top_z - 0.12), (ublen, 0.16, 0.18), rot_z=bang, mat_idx=1)
        add_dougong((ix, iy, upper_top_z), a0 + math.pi * 0.5, scale=0.85)
        add_dougong((umx, umy, upper_top_z), bang, scale=0.80)

        # Hanging classical inscribed plaque "丹枫亭" on the SW front bay (k=3, with gilded rim & 3D gold relief glyphs!)
        if k == 3:
            pz_plq = col_top_z - 0.30
            _make_box(bm, (mx, my, pz_plq), (1.16, 0.08, 0.46), rot_z=bang, mat_idx=4)
            _make_box(bm, (mx, my, pz_plq), (1.06, 0.10, 0.38), rot_z=bang, mat_idx=5)
            t_vec = Vector((math.cos(bang), math.sin(bang), 0.0))
            for g_off in (-0.30, 0.0, 0.30):
                gp = Vector((mx, my, pz_plq)) + t_vec * g_off
                _make_box(bm, gp, (0.16, 0.115, 0.18), rot_z=bang, mat_idx=4)

    # 4. Double-Eave Curved Hexagonal Roof Underlayment + Sweeping Upturned Ridges + Rafters + Bronze Finial
    def roof_point(r_in, r_out, z_in, z_out, u_rad, angle_offset, side_k, s_frac, flare_h):
        """Evaluate curved concave Chinese hexagonal roof facet with graceful wing-corner upturn (翼角起翘)."""
        a0 = angle_offset + side_k * (math.pi / 3.0)
        a1 = angle_offset + ((side_k + 1) % 6) * (math.pi / 3.0)
        p_in0 = Vector((cx + r_in * math.cos(a0), cy + r_in * math.sin(a0)))
        p_in1 = Vector((cx + r_in * math.cos(a1), cy + r_in * math.sin(a1)))
        p_out0 = Vector((cx + r_out * math.cos(a0), cy + r_out * math.sin(a0)))
        p_out1 = Vector((cx + r_out * math.cos(a1), cy + r_out * math.sin(a1)))

        pin = p_in0.lerp(p_in1, s_frac)
        pout = p_out0.lerp(p_out1, s_frac)
        xy = pin.lerp(pout, u_rad)
        # Concave catenary roof curve (举折曲线) + dramatic corner flare near s_frac=0 or 1 at outer eave
        sag_z = z_in + (z_out - z_in) * (u_rad ** 0.74)
        corner_factor = (abs(s_frac - 0.5) * 2.0) ** 2.3
        flare = flare_h * (u_rad ** 2.1) * corner_factor
        # Extra outward projection at upturned corner tips
        radial_dir = (Vector((xy.x - cx, xy.y - cy))).normalized()
        xy += radial_dir * (flare * 0.55)
        return Vector((xy.x, xy.y, sag_z + flare))

    tile_proto = _create_tile_proto(mats["grey_tile"])
    bell_proto = _create_windbell_proto(mats["bronze"])

    roof_specs = [
        # (name, r_in, r_out, z_in, z_out, flare_h, rows_u)
        ("LowerEave", 1.48, 3.68, col_top_z + 1.05, col_top_z + 0.30, 0.44, 11),
        ("UpperEave", 0.04, 2.86, upper_top_z + 1.78, upper_top_z + 0.28, 0.48, 13),
    ]

    tile_idx = 0
    bell_idx = 0
    for r_name, r_in, r_out, z_in, z_out, flare_h, rows_u in roof_specs:
        nu_m, ns_m = 10, 12
        for k in range(6):
            # Dark timber roof deck slab
            grid = []
            for iu in range(nu_m + 1):
                u = iu / nu_m
                row = [bm.verts.new(roof_point(r_in, r_out, z_in - 0.04, z_out - 0.04, u, rot0, k, is_ / ns_m, flare_h))
                       for is_ in range(ns_m + 1)]
                grid.append(row)
            for iu in range(nu_m):
                for is_ in range(ns_m):
                    f = bm.faces.new((grid[iu][is_], grid[iu + 1][is_], grid[iu + 1][is_ + 1], grid[iu][is_ + 1]))
                    f.material_index = 2

            # Exposed underside wooden rafters (飞椽)
            for ir in range(9):
                sf = (ir + 0.5) / 9.0
                p_start = roof_point(r_in, r_out, z_in - 0.07, z_out - 0.07, 0.25, rot0, k, sf, flare_h)
                p_end = roof_point(r_in, r_out, z_in - 0.07, z_out - 0.07, 1.01, rot0, k, sf, flare_h)
                _make_cyl(bm, p_start, p_end, 0.032, 0.028, segs=6, mat_idx=2)

            # Sweeping curved hip ridge (戗脊) along corner s_frac=0
            ridge_pts = [roof_point(r_in, r_out * 1.03, z_in + 0.06, z_out + 0.05, iu / 10.0, rot0, k, 0.0, flare_h * 1.12)
                         for iu in range(11)]
            for iu in range(10):
                _make_cyl(bm, ridge_pts[iu], ridge_pts[iu + 1], 0.085, 0.075, segs=8, mat_idx=3)
            # Upturned ridge beast / finial curl at tip
            tip = ridge_pts[-1]
            _make_cyl(bm, tip, tip + Vector((0, 0, 0.24)), 0.065, 0.022, segs=8, mat_idx=3)

            # Bronze wind-chime bell hanging beneath each upturned eave corner!
            bell_pos = roof_point(r_in, r_out * 1.02, z_in, z_out - 0.05, 1.0, rot0, k, 0.0, flare_h * 1.05)
            _link_obj(f"Pavilion_WindBell_{bell_idx:02d}", bell_proto, col, bell_pos)
            bell_idx += 1

            # Real instanced classical grey roof tiles (小青瓦) across every facet!
            for iu in range(rows_u):
                u_mid = (iu + 0.5) / rows_u
                p_l = roof_point(r_in, r_out, z_in, z_out, u_mid, rot0, k, 0.03, flare_h)
                p_r = roof_point(r_in, r_out, z_in, z_out, u_mid, rot0, k, 0.97, flare_h)
                span_w = (p_r - p_l).length
                n_cols = max(2, int(span_w / 0.145))
                for ic in range(n_cols):
                    sf = 0.04 + 0.92 * ((ic + 0.5) / n_cols)
                    pt = roof_point(r_in, r_out, z_in + 0.02, z_out + 0.02, u_mid, rot0, k, sf, flare_h)
                    pt_dn = roof_point(r_in, r_out, z_in + 0.02, z_out + 0.02, min(1.0, u_mid + 0.06), rot0, k, sf, flare_h)
                    pt_sd = roof_point(r_in, r_out, z_in + 0.02, z_out + 0.02, u_mid, rot0, k, min(1.0, sf + 0.05), flare_h)
                    y_axis = (pt_dn - pt).normalized()
                    x_axis = (pt_sd - pt).normalized()
                    z_axis = x_axis.cross(y_axis).normalized()
                    y_axis = z_axis.cross(x_axis).normalized()
                    rot_m = Matrix((x_axis, y_axis, z_axis)).transposed().to_euler('XYZ')
                    _link_obj(f"PavTile_{tile_idx:04d}", tile_proto, col, pt, rot_m)
                    tile_idx += 1

    # 5. Gilded Bronze Crown Finial (攒尖宝顶) atop upper roof apex
    apex_z = upper_top_z + 1.80
    _make_cyl(bm, (cx, cy, apex_z - 0.05), (cx, cy, apex_z + 0.16), 0.34, 0.22, segs=16, mat_idx=3)
    _make_cyl(bm, (cx, cy, apex_z + 0.16), (cx, cy, apex_z + 0.34), 0.22, 0.26, segs=20, mat_idx=4)
    _make_cyl(bm, (cx, cy, apex_z + 0.34), (cx, cy, apex_z + 0.62), 0.24, 0.08, segs=20, mat_idx=4)
    _make_cyl(bm, (cx, cy, apex_z + 0.62), (cx, cy, apex_z + 0.98), 0.06, 0.012, segs=14, mat_idx=4)

    # 6. Interior Stone Table, Carved Stone Drum Stools (石鼓凳) & Go Board Grid
    _make_cyl(bm, (cx, cy, floor_z), (cx, cy, floor_z + 0.12), 0.38, 0.32, segs=18, mat_idx=0)
    _make_cyl(bm, (cx, cy, floor_z + 0.12), (cx, cy, floor_z + 0.66), 0.24, 0.28, segs=18, mat_idx=0)
    _make_cyl(bm, (cx, cy, floor_z + 0.66), (cx, cy, floor_z + 0.76), 0.74, 0.75, segs=28, mat_idx=0)
    tbl_z = floor_z + 0.76
    # Engraved Go chessboard frame on table top
    _make_box(bm, (cx - 0.06, cy + 0.04, tbl_z + 0.012), (0.46, 0.46, 0.022), rot_z=0.25, mat_idx=2)

    for s_ang in (0.2, 1.75, 3.35, 4.9):
        sx, sy = cx + 1.18 * math.cos(s_ang), cy + 1.18 * math.sin(s_ang)
        _make_cyl(bm, (sx, sy, floor_z), (sx, sy, floor_z + 0.22), 0.18, 0.23, segs=18, mat_idx=0)
        _make_cyl(bm, (sx, sy, floor_z + 0.22), (sx, sy, floor_z + 0.44), 0.23, 0.18, segs=18, mat_idx=0)

    me_pav = bpy.data.meshes.new("Mesh_HexagonalPavilion_Structure")
    bm.to_mesh(me_pav)
    bm.free()
    _smooth_mesh(me_pav)
    for m_key in ("carved_stone", "red_wood", "dark_wood", "grey_tile", "bronze", "plaque_wood"):
        me_pav.materials.append(mats[m_key])
    _link_obj("Hexagonal_Pavilion_Main", me_pav, col)

    # Scatter Go stones (黑白棋子) & celadon teapot/cups on the pavilion stone table
    rng = random.Random(77)
    for m_name, cnt in (("go_black", 14), ("go_white", 13)):
        bm_g = bmesh.new()
        bmesh.ops.create_icosphere(bm_g, subdivisions=2, radius=0.013)
        for v in bm_g.verts:
            v.co.z *= 0.45
        me_g = bpy.data.meshes.new(f"Proto_{m_name}")
        bm_g.to_mesh(me_g)
        bm_g.free()
        _smooth_mesh(me_g)
        me_g.materials.append(mats[m_name])
        for i in range(cnt):
            gx = cx - 0.06 + rng.uniform(-0.18, 0.18)
            gy = cy + 0.04 + rng.uniform(-0.18, 0.18)
            _link_obj(f"{m_name}_{i:02d}", me_g, col, (gx, gy, tbl_z + 0.026))

    bm_cup = bmesh.new()
    _make_cyl(bm_cup, (0, 0, 0), (0, 0, 0.055), 0.024, 0.036, segs=16)
    me_cup = bpy.data.meshes.new("Proto_CeladonCup")
    bm_cup.to_mesh(me_cup)
    bm_cup.free()
    _smooth_mesh(me_cup)
    me_cup.materials.append(mats["celadon"])
    _link_obj("Celadon_Teapot", me_cup, col, (cx + 0.34, cy - 0.22, tbl_z), (0, 0, 0), (1.9, 1.9, 1.8))
    _link_obj("Celadon_Cup1", me_cup, col, (cx + 0.22, cy - 0.34, tbl_z))
    _link_obj("Celadon_Cup2", me_cup, col, (cx + 0.42, cy - 0.06, tbl_z))


def build_stairs_and_lanterns(col, mats):
    """Winding cliffside stone steps descending visibly from pavilion k=4 SSW threshold down to the stream bank!"""
    bm = bmesh.new()
    # Bay k=4 threshold ends around (10.35, 14.35, 5.25); wind gracefully along the front cliff edge to (5.2, 5.6, 0.28)
    n_steps = 30
    pts = []
    for i in range(n_steps + 1):
        t = i / n_steps
        px = 10.25 * (1.0 - t) + 5.15 * t - 1.15 * math.sin(t * math.pi)
        py = 14.35 * (1.0 - t) + 5.65 * t + 0.55 * math.sin(t * math.pi * 1.2)
        pz = 5.24 * (1.0 - t) + 0.26 * (t ** 1.05)
        pts.append(Vector((px, py, pz)))

    for i in range(n_steps):
        p0, p1 = pts[i], pts[i + 1]
        mid = (p0 + p1) * 0.5
        dv = p1 - p0
        ang = math.atan2(dv.y, dv.x) + math.pi * 0.5
        # Crisp overhanging bluestone stair tread slab + recessed coursed ashlar retaining wall & stepped stone buttresses!
        _make_box(bm, (mid.x, mid.y, p0.z - 0.06), (1.70, 0.52, 0.14), rot_z=ang, mat_idx=0)
        _make_box(bm, (mid.x, mid.y, p0.z - 0.80), (1.46, 0.44, 1.36), rot_z=ang, mat_idx=0)
        if i % 4 == 0:
            _make_box(bm, (mid.x, mid.y, p0.z - 0.82), (1.64, 0.32, 1.30), rot_z=ang, mat_idx=0)
        # Outer stream-facing stone bollard & guardrail bar every 3 steps
        out_n = Vector((dv.y, -dv.x, 0)).normalized()
        if out_n.x > 0:
            out_n = -out_n
        rp = mid + out_n * 0.78
        if i % 3 == 0:
            _make_box(bm, (rp.x, rp.y, p0.z + 0.08), (0.16, 0.16, 1.12), rot_z=ang, mat_idx=0)
        if i < n_steps - 1:
            _make_box(bm, (rp.x, rp.y, p0.z + 0.54), (0.12, 0.52, 0.10), rot_z=ang, mat_idx=0)

    me_st = bpy.data.meshes.new("Mesh_MountainStoneSteps")
    bm.to_mesh(me_st)
    bm.free()
    _smooth_mesh(me_st)
    me_st.materials.append(mats["carved_stone"])
    _link_obj("Mountain_Stone_Staircase", me_st, col)

    # Classical Hexagonal Bluestone Lanterns (青石灯笼) with warm glowing core + point light
    bm_l = bmesh.new()
    _make_cyl(bm_l, (0, 0, -0.35), (0, 0, 0.18), 0.34, 0.28, segs=6, mat_idx=0)
    _make_cyl(bm_l, (0, 0, 0.18), (0, 0, 0.92), 0.11, 0.10, segs=12, mat_idx=0)
    _make_cyl(bm_l, (0, 0, 0.92), (0, 0, 1.04), 0.16, 0.26, segs=6, mat_idx=0)
    # Lantern light chamber pillars + warm glowing paper core
    for k in range(6):
        la = k * math.pi / 3.0
        _make_cyl(bm_l, (0.19 * math.cos(la), 0.19 * math.sin(la), 1.04),
                  (0.19 * math.cos(la), 0.19 * math.sin(la), 1.36), 0.025, 0.025, segs=6, mat_idx=0)
    _make_cyl(bm_l, (0, 0, 1.06), (0, 0, 1.34), 0.135, 0.135, segs=6, mat_idx=1)
    # Curved hexagonal pagoda cap
    _make_cyl(bm_l, (0, 0, 1.36), (0, 0, 1.56), 0.38, 0.08, segs=6, mat_idx=0)
    _make_cyl(bm_l, (0, 0, 1.56), (0, 0, 1.70), 0.07, 0.015, segs=10, mat_idx=0)

    me_lan = bpy.data.meshes.new("Proto_StoneLantern")
    bm_l.to_mesh(me_lan)
    bm_l.free()
    _smooth_mesh(me_lan)
    me_lan.materials.append(mats["carved_stone"])
    me_lan.materials.append(mats["lantern_paper"])

    lantern_locs = [
        (PAV_CENTER.x - 2.95, PAV_CENTER.y - 1.25, PAV_CENTER.z + 0.18),  # Firmly seated on pavilion stone plinth terrace!
        (pts[2].x - 0.98, pts[2].y - 0.18, pts[2].z - 0.04),              # Pavilion staircase head
        (pts[11].x - 0.92, pts[11].y - 0.15, pts[11].z - 0.04),           # Mid-stairway bend (visible in Cam_01 & Cam_02!)
        (pts[23].x - 0.88, pts[23].y - 0.10, pts[23].z - 0.04),           # Lower trail near stream
    ]
    for idx, lpos in enumerate(lantern_locs):
        _link_obj(f"StoneLantern_{idx:02d}", me_lan, col, lpos, (0, 0, idx * 0.5))
        lt = bpy.data.lights.new(f"LanternWarmLight_{idx:02d}", type='POINT')
        lt.color = (1.0, 0.62, 0.24)
        lt.energy = 38.0
        lt.shadow_soft_size = 0.14
        lo = bpy.data.objects.new(f"LanternWarmLight_{idx:02d}", lt)
        lo.location = Vector(lpos) + Vector((0, 0, 1.20))
        col.objects.link(lo)


def _add_palmate_maple_leaf(bm, mat_xform, rand_val, rand_layer, vein_layer):
    """Append one realistic 5-lobed palmate Japanese maple leaf (五角掌状鸡爪槭红叶, 15 faces) into bm."""
    # Central palm hub + 5 gracefully arched acuminate lobes + petiole stem
    lobe_specs = [
        (0.0, 1.00, 0.20, 0.022),          # Center main lobe
        (0.76, 0.86, 0.17, 0.016),         # Upper left lobe
        (-0.76, 0.86, 0.17, 0.016),        # Upper right lobe
        (1.52, 0.60, 0.13, 0.010),         # Lower left lobe
        (-1.52, 0.60, 0.13, 0.010),        # Lower right lobe
    ]
    s = 0.115  # ~11.5cm leaf length so individual 5-pointed silhouettes read crisply in 4K!
    v_base = bm.verts.new(mat_xform @ Vector((0.0, 0.0, 0.0)))
    v_hub = bm.verts.new(mat_xform @ Vector((0.0, 0.20 * s, 0.004)))

    created_faces = []
    # Tiny petiole stem
    ps1 = bm.verts.new(mat_xform @ Vector((-0.018 * s, -0.26 * s, -0.004)))
    ps2 = bm.verts.new(mat_xform @ Vector((0.018 * s, -0.26 * s, -0.004)))
    created_faces.append((bm.faces.new((ps1, ps2, v_base)), 0.0))

    sinus_verts = []
    for ang, l_len, l_wid, arch in lobe_specs:
        ca, sa = math.cos(ang), math.sin(ang)
        def lp(lx, ly, lz):
            rx = lx * ca - ly * sa
            ry = lx * sa + ly * ca + 0.18 * s
            return mat_xform @ Vector((rx, ry, lz))

        vl1 = bm.verts.new(lp(-l_wid * 0.55 * s, 0.28 * l_len * s, arch * 0.6))
        vr1 = bm.verts.new(lp(l_wid * 0.55 * s, 0.28 * l_len * s, arch * 0.6))
        vm = bm.verts.new(lp(0.0, 0.45 * l_len * s, arch))
        vl2 = bm.verts.new(lp(-l_wid * 0.72 * s, 0.62 * l_len * s, arch * 0.5))
        vr2 = bm.verts.new(lp(l_wid * 0.72 * s, 0.62 * l_len * s, arch * 0.5))
        vtip = bm.verts.new(lp(0.0, l_len * s, -arch * 0.35))

        created_faces.append((bm.faces.new((v_hub, vr1, vm)), 0.25))
        created_faces.append((bm.faces.new((v_hub, vm, vl1)), 0.25))
        created_faces.append((bm.faces.new((vr1, vr2, vtip, vm)), 0.75))
        created_faces.append((bm.faces.new((vm, vtip, vl2, vl1)), 0.75))
        sinus_verts.append((vl1, vr1))

    # Basal web connecting outer lobes to petiole base
    created_faces.append((bm.faces.new((v_base, v_hub, sinus_verts[3][0])), 0.15))
    created_faces.append((bm.faces.new((v_base, sinus_verts[4][1], v_hub)), 0.15))

    for f, v_fac in created_faces:
        for v in f.verts:
            v[rand_layer] = rand_val
            v[vein_layer] = v_fac


def _create_maple_cluster_proto(seed, mat, leaves_per_cluster=44, single=False):
    """Build a dense natural spray of 5-lobed palmate maple leaves (or single fallen leaf)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    rand_layer = bm.verts.layers.float.new("leaf_rand")
    vein_layer = bm.verts.layers.float.new("leaf_vein")

    if single:
        _add_palmate_maple_leaf(bm, Matrix.Identity(4), rng.random(), rand_layer, vein_layer)
    else:
        for i in range(leaves_per_cluster):
            # Fan leaves organically across a flattened dome twig spray (radius ~0.62m)
            rad = 0.12 + 0.54 * (rng.random() ** 0.65)
            az = i * 2.39996 + rng.uniform(-0.25, 0.25)  # Golden-angle phyllotaxis!
            px = rad * math.cos(az)
            py = rad * math.sin(az)
            pz = rng.uniform(-0.18, 0.22) - 0.12 * (rad ** 1.5)
            rot_e = Euler((
                rng.uniform(-0.55, 0.45),
                rng.uniform(-0.45, 0.45),
                az - math.pi * 0.5 + rng.uniform(-0.4, 0.4)
            ), 'XYZ')
            sc = rng.uniform(0.82, 1.32)
            xf = Matrix.Translation((px, py, pz)) @ rot_e.to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
            _add_palmate_maple_leaf(bm, xf, rng.random(), rand_layer, vein_layer)

    me = bpy.data.meshes.new(f"Proto_MapleCluster_{seed}")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat)
    return me


def _create_ginkgo_cluster_proto(seed, mat, leaves_per_cluster=42):
    """Build a fan-shaped golden autumn ginkgo leaf cluster (扇形金秋银杏叶簇)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    rand_layer = bm.verts.layers.float.new("leaf_rand")

    for i in range(leaves_per_cluster):
        rad = 0.10 + 0.50 * (rng.random() ** 0.65)
        az = i * 2.39996 + rng.uniform(-0.2, 0.2)
        rot_e = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.5, 0.5), az + rng.uniform(-0.5, 0.5)), 'XYZ')
        sc = rng.uniform(0.85, 1.25) * 0.095
        xf = Matrix.Translation((rad * math.cos(az), rad * math.sin(az), rng.uniform(-0.2, 0.22))) @ rot_e.to_matrix().to_4x4()

        v0 = bm.verts.new(xf @ Vector((0, 0, 0)))
        fan_v = []
        for k in range(7):
            fa = (k / 6.0 - 0.5) * 1.65
            notch = 0.80 if k == 3 else 1.0  # Classic central bilobed ginkgo notch!
            r = sc * notch
            fan_v.append(bm.verts.new(xf @ Vector((r * math.sin(fa), r * math.cos(fa), 0.012 * math.cos(fa * 2.0)))))
        rv = rng.random()
        v0[rand_layer] = rv
        for fv in fan_v:
            fv[rand_layer] = rv
        for k in range(6):
            bm.faces.new((v0, fan_v[k], fan_v[k + 1]))

    me = bpy.data.meshes.new(f"Proto_GinkgoCluster_{seed}")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat)
    return me


def _add_seamless_tube(bm, points_radii, segs=10):
    """Build a continuous seamless vertex-bridged organic bark tube (ZERO bamboo/sausage joint seams!)."""
    if len(points_radii) < 2:
        return
    rings = []
    prev_quat = None
    for idx, (pt, rad) in enumerate(points_radii):
        if idx == 0:
            tangent = (points_radii[1][0] - pt).normalized()
        elif idx == len(points_radii) - 1:
            tangent = (pt - points_radii[idx - 1][0]).normalized()
        else:
            tangent = (points_radii[idx + 1][0] - points_radii[idx - 1][0]).normalized()
        if tangent.length < 1e-5:
            tangent = Vector((0, 0, 1))
        quat = tangent.to_track_quat('Z', 'Y')
        if prev_quat is not None and prev_quat.dot(quat) < 0:
            quat.negate()
        prev_quat = quat

        ring = []
        for s in range(segs):
            ang = s * (math.tau / segs)
            # Subtle organic bark fluting near trunk base
            flute = 1.0 + (0.06 * math.sin(ang * 4.0) if rad > 0.12 else 0.0)
            local_v = Vector((rad * flute * math.cos(ang), rad * flute * math.sin(ang), 0.0))
            ring.append(bm.verts.new(pt + (quat @ local_v)))
        rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    # Cap tip cleanly
    tip_r = rings[-1]
    tip_c = sum((v.co for v in tip_r), Vector((0, 0, 0))) / len(tip_r)
    vc = bm.verts.new(tip_c)
    for s in range(segs):
        bm.faces.new((tip_r[s], tip_r[(s + 1) % segs], vc))


def _build_gnarled_tree(name, root_pos, lean_dir, height, trunk_r, seed, col, mat_bark, leaf_protos, cluster_scale=1.0, idx_start=0):
    """Build recursive seamless curved gnarled trunk & branches + return new leaf cluster index."""
    rng = random.Random(seed)
    bm = bmesh.new()
    twig_tips = []

    def grow_branch(p_start, direction, length, r_base, depth):
        segs = 7 if depth == 0 else (5 if depth == 1 else 4)
        ring_res = 14 if depth == 0 else (10 if depth == 1 else 7)
        cur_p = Vector(p_start)
        cur_d = direction.normalized()
        cur_r = r_base
        # Slight overlap into parent branch (-0.08m) so fork junctions weld visually seamlessly
        pts_r = [(cur_p - cur_d * (0.08 if depth > 0 else 0.15), cur_r * (1.05 if depth == 0 else 0.96))]
        pts_r.append((cur_p, cur_r))
        mid_spawns = []

        for s in range(segs):
            wobble = Vector((rng.uniform(-0.20, 0.20), rng.uniform(-0.20, 0.20), rng.uniform(0.05, 0.22) if depth > 0 else 0.04))
            cur_d = (cur_d + wobble * 0.50).normalized()
            nxt_p = cur_p + cur_d * (length / segs)
            nxt_r = max(0.016, cur_r * (0.78 if s == segs - 1 else 0.89))
            pts_r.append((nxt_p, nxt_r))
            cur_p, cur_r = nxt_p, nxt_r

            if depth < 2 and s == segs // 2 and rng.random() < 0.78:
                side_d = (cur_d + Vector((rng.uniform(-0.85, 0.85), rng.uniform(-0.85, 0.85), rng.uniform(0.12, 0.45)))).normalized()
                mid_spawns.append((cur_p.copy(), side_d, length * 0.62, cur_r * 0.72))

        _add_seamless_tube(bm, pts_r, segs=ring_res)

        for sp_p, sp_d, sp_l, sp_r in mid_spawns:
            grow_branch(sp_p, sp_d, sp_l, sp_r, depth + 1)

        if depth < 3:
            n_ch = 3 if depth < 2 else 2
            for c in range(n_ch):
                ang = c * (math.tau / n_ch) + rng.uniform(-0.42, 0.42)
                spread = 0.58 + 0.15 * depth
                ch_d = Vector((
                    cur_d.x * 0.55 + spread * math.cos(ang),
                    cur_d.y * 0.55 + spread * math.sin(ang),
                    max(0.12, cur_d.z * 0.45 + rng.uniform(0.05, 0.30))
                )).normalized()
                grow_branch(cur_p, ch_d, length * rng.uniform(0.60, 0.74), cur_r * 0.76, depth + 1)
        else:
            twig_tips.append(cur_p)

    # Seamless curved surface roots gripping the cliff / stream bank
    rp = Vector(root_pos)
    for r_k in range(5):
        ra = r_k * (math.tau / 5.0) + rng.uniform(-0.28, 0.28)
        dir_xy = Vector((math.cos(ra), math.sin(ra), 0.0))
        root_pts = [
            (rp + Vector((0, 0, 0.32)), trunk_r * 0.58),
            (rp + dir_xy * (trunk_r * 1.6) + Vector((0, 0, 0.05)), trunk_r * 0.42),
            (rp + dir_xy * (trunk_r * 3.2) + Vector((0, 0, -0.25)), trunk_r * 0.24),
            (rp + dir_xy * (trunk_r * 4.5) + Vector((0, 0, -0.62)), trunk_r * 0.10),
        ]
        _add_seamless_tube(bm, root_pts, segs=8)

    grow_branch(rp, Vector(lean_dir), height * 0.42, trunk_r, 0)

    me_tr = bpy.data.meshes.new(f"Mesh_{name}")
    bm.to_mesh(me_tr)
    bm.free()
    _smooth_mesh(me_tr)
    me_tr.materials.append(mat_bark)
    _link_obj(name, me_tr, col)

    c_idx = idx_start
    for tip in twig_tips:
        # Place 2-3 overlapping foliage sprays per twig tip for lush layered autumn canopy
        for j in range(2):
            off = Vector((rng.uniform(-0.32, 0.32), rng.uniform(-0.32, 0.32), rng.uniform(-0.14, 0.18)))
            proto = leaf_protos[c_idx % len(leaf_protos)]
            sc = cluster_scale * rng.uniform(0.85, 1.25)
            rot = (rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), rng.uniform(0, math.tau))
            _link_obj(f"LeafCluster_{c_idx:04d}", proto, col, tip + off, rot, (sc, sc, sc * 0.85))
            c_idx += 1
    return c_idx


def build_autumn_forest_and_fallen_leaves(col, mats, rock_tops):
    """
    Build:
    1. 6 Hero gnarled Japanese Red Maple & Ancient Golden Ginkgo trees (framing foreground, pavilion & waterfall!)
    2. 38 Canyon cliff & mountainside red maple / golden ginkgo trees bathing the entire valley in autumn crimson & gold
    3. 420+ floating & rock-resting individual 5-lobed fallen red maple leaves + streamside ferns.
    """
    rng = random.Random(808)
    maple_protos = [_create_maple_cluster_proto(200 + i, mats["maple_leaf"], leaves_per_cluster=48) for i in range(5)]
    ginkgo_protos = [_create_ginkgo_cluster_proto(300 + i, mats["ginkgo_leaf"], leaves_per_cluster=46) for i in range(3)]
    single_leaf_protos = [_create_maple_cluster_proto(400 + i, mats["fallen_leaf"], single=True) for i in range(3)]

    c_idx = 0
    # 1. Hero Gnarled Trees carefully choreographed for all 3 camera compositions (crimson maple + golden ginkgo harmony!)
    hero_specs = [
        # Foreground LEFT backlit red maple reaching gracefully across upper-left corner of Hero Panorama!
        ("HeroMaple_FG_Left", (-5.85, -2.8, 0.15), (0.58, 0.32, 0.75), 5.6, 0.29, 11, maple_protos, 1.05),
        # Foreground RIGHT red maple branch reaching into top-right corner of Hero Panorama
        ("HeroMaple_FG_Right", (6.3, -3.2, 0.18), (-0.60, 0.30, 0.76), 5.8, 0.31, 12, maple_protos, 1.05),
        # Pavilion companion gnarled crimson maple on cliff edge right beside/behind pavilion (stars in Closeup 01!)
        ("HeroMaple_PavilionSide", (13.3, 18.8, canyon_elevation(13.3, 18.8) - 0.45), (-0.42, -0.20, 0.88), 6.5, 0.34, 13, maple_protos, 1.18),
        # Tall Ancient Golden Ginkgo rising on the ridge behind the pavilion (roots deeply embedded, zero spider-leg roots!)
        ("HeroGinkgo_PavilionRidge", (14.4, 23.6, canyon_elevation(14.4, 23.6) - 0.65), (-0.28, -0.15, 0.95), 8.5, 0.42, 17, ginkgo_protos, 1.28),
        # Waterfall Closeup 02 hero overhanging red maple on left plunge pool bank (backlit ruby leaves against white cascade!)
        ("HeroMaple_WaterfallBank", (-5.35, 16.8, 0.18), (0.62, 0.28, 0.73), 5.2, 0.27, 15, maple_protos, 1.04),
        # Sunlit Ancient Golden Ginkgo on left cliff terrace above plunge pool (visible in Panorama & Closeup 02!)
        ("HeroGinkgo_LeftCliff", (-7.8, 22.6, canyon_elevation(-7.8, 22.6) - 0.45), (0.38, 0.10, 0.92), 7.2, 0.38, 16, ginkgo_protos, 1.22),
    ]
    for t_name, pos, lean, h, tr, sd, protos, csc in hero_specs:
        c_idx = _build_gnarled_tree(t_name, pos, lean, h, tr, sd, col, mats["bark"], protos, csc, c_idx)

    # 2. 46 Lush Valley Slope & Ridge-Crest Maple & Ginkgo Trees with seamless gnarled multi-branch trunks (deeply rooted!)
    proto_trunk_bm = bmesh.new()
    _add_seamless_tube(proto_trunk_bm, [(Vector((0, 0, -1.2)), 0.28), (Vector((0.08, 0.05, 0.8)), 0.21), (Vector((0.22, 0.12, 2.3)), 0.14)], segs=10)
    for b_ang, b_z in ((0.4, 3.9), (2.3, 4.1), (4.2, 3.8), (5.5, 4.3)):
        _add_seamless_tube(proto_trunk_bm, [
            (Vector((0.18, 0.10, 1.9)), 0.12),
            (Vector((0.75 * math.cos(b_ang), 0.75 * math.sin(b_ang), 2.9)), 0.08),
            (Vector((1.45 * math.cos(b_ang), 1.45 * math.sin(b_ang), b_z)), 0.035),
        ], segs=7)
    me_dist_trunk = bpy.data.meshes.new("Proto_SlopeMapleTrunk")
    proto_trunk_bm.to_mesh(me_dist_trunk)
    proto_trunk_bm.free()
    _smooth_mesh(me_dist_trunk)
    me_dist_trunk.materials.append(mats["bark"])

    forest_zones = []
    # Left canyon ridge & mid-slopes
    for i in range(18):
        fy = 2.0 + i * 2.4 + rng.uniform(-0.7, 0.7)
        fx = -8.2 - rng.uniform(0.6, 9.2)
        forest_zones.append((fx, fy, rng.random() < 0.28))
    # Right canyon ridge & hillside beside/behind staircase & pavilion (dense autumn forest & understory shrubs!)
    for i in range(30):
        fy = 2.5 + i * 1.55 + rng.uniform(-0.6, 0.6)
        fx = 8.8 + rng.uniform(0.6, 12.0)
        # Keep pavilion footprint & front sightline open while enriching the right slope!
        if 5.5 < fx < 13.5 and 13.8 < fy < 20.8:
            fx += 5.8
        if fx < 11.2 and fy < 14.5:
            fx += 2.6
        forest_zones.append((fx, fy, rng.random() < 0.32))
    # Upper waterfall gorge backdrop (y=36..52) framing the top of the 3-tier waterfall
    for i in range(12):
        fx = rng.uniform(-14.0, 14.0)
        if abs(fx) < 3.8:
            fx += 5.2 if fx >= 0 else -5.2
        fy = rng.uniform(37.5, 51.0)
        forest_zones.append((fx, fy, rng.random() < 0.32))

    for t_i, (fx, fy, is_ginkgo) in enumerate(forest_zones):
        fz = canyon_elevation(fx, fy) - 0.35
        tsc = rng.uniform(0.95, 1.45)
        _link_obj(f"ValleyTreeTrunk_{t_i:02d}", me_dist_trunk, col, (fx, fy, fz),
                  (rng.uniform(-0.08, 0.08), rng.uniform(-0.08, 0.08), rng.uniform(0, math.tau)), (tsc, tsc, tsc))
        protos = ginkgo_protos if is_ginkgo else maple_protos
        # Dense 20-cluster layered crown per valley tree -> full lush autumn canopy (never sparse sticks!)
        for k in range(20):
            ca = k * 2.39996
            cr = rng.uniform(0.25, 2.25) * tsc
            ch = (2.2 + rng.uniform(0.0, 2.4)) * tsc
            lsc = rng.uniform(1.18, 1.68) * tsc
            _link_obj(
                f"LeafCluster_{c_idx:04d}", protos[c_idx % len(protos)], col,
                (fx + cr * math.cos(ca), fy + cr * math.sin(ca), fz + ch),
                (rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(0, math.tau)),
                (lsc, lsc, lsc * 0.90)
            )
            c_idx += 1

    # 3. Gracefully Curved Seamless Backlit Maple Branch for Closeup_02 (叠水红叶) growing organically from HeroMaple_WaterfallBank!
    bm_br = bmesh.new()
    main_bough = [
        (Vector((-4.65, 16.95, 2.35)), 0.085),
        (Vector((-3.75, 17.25, 2.52)), 0.064),
        (Vector((-2.85, 17.65, 2.48)), 0.044),
        (Vector((-2.05, 18.00, 2.30)), 0.026),
        (Vector((-1.42, 18.25, 2.08)), 0.013),
    ]
    upper_twig = [
        (Vector((-2.90, 17.62, 2.48)), 0.036),
        (Vector((-2.25, 17.50, 2.74)), 0.022),
        (Vector((-1.65, 17.42, 2.86)), 0.011),
    ]
    _add_seamless_tube(bm_br, main_bough, segs=9)
    _add_seamless_tube(bm_br, upper_twig, segs=7)
    me_br = bpy.data.meshes.new("Mesh_CloseupHeroMapleBranch")
    bm_br.to_mesh(me_br)
    bm_br.free()
    _smooth_mesh(me_br)
    me_br.materials.append(mats["bark"])
    _link_obj("Closeup02_HeroMapleBranch", me_br, col)

    hero_sprays = [
        (-2.55, 17.75, 2.46, 0.76),
        (-1.95, 18.05, 2.28, 0.72),
        (-1.45, 18.26, 2.08, 0.65),
        (-1.75, 17.45, 2.84, 0.70),
        # Subtle upper-left & upper-right framing twigs for Panorama camera
        (-3.25, -3.5, 2.85, 0.78),
        (-2.50, -3.2, 3.05, 0.72),
        (2.55, -3.4, 2.95, 0.74),
    ]
    for sx, sy, sz, ssc in hero_sprays:
        _link_obj(f"LeafCluster_{c_idx:04d}", maple_protos[c_idx % len(maple_protos)], col,
                  (sx, sy, sz), (0.15, -0.12, rng.uniform(0, math.tau)), (ssc, ssc, ssc))
        c_idx += 1

    # 4. 450 Individual 5-Lobed Fallen Red Maple Leaves drifting on the stream surface, stepping stones & pavilion terrace!
    f_idx = 0
    # Floating on shallow foreground stream & plunge pool eddies
    for _ in range(240):
        ly = rng.uniform(-5.5, 22.8)
        cx_s = 1.6 * math.sin(ly * 0.09) - 0.5 * math.cos(ly * 0.045)
        lx = cx_s + rng.uniform(-4.4, 4.4)
        if canyon_elevation(lx, ly) < -0.03:
            sc = rng.uniform(0.95, 1.45)
            _link_obj(f"FallenLeaf_Water_{f_idx:03d}", single_leaf_protos[f_idx % 3], col,
                      (lx, ly, 0.012), (rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), rng.uniform(0, math.tau)),
                      (sc, sc, sc))
            f_idx += 1

    # Resting on wet mossy stepping stones & shoreline boulders
    for rx, ry, rz, rrad in rock_tops[:90]:
        for _ in range(rng.randint(1, 3)):
            ang = rng.uniform(0, math.tau)
            rr = rng.uniform(0.0, rrad * 0.75)
            sc = rng.uniform(0.9, 1.35)
            _link_obj(f"FallenLeaf_Rock_{f_idx:03d}", single_leaf_protos[f_idx % 3], col,
                      (rx + rr * math.cos(ang), ry + rr * math.sin(ang), rz + 0.015),
                      (rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, math.tau)),
                      (sc, sc, sc))
            f_idx += 1

    # Scattered across the pavilion stone terrace, stone table & cliff staircase
    for _ in range(55):
        ang = rng.uniform(0, math.tau)
        rr = rng.uniform(0.4, 2.8)
        sc = rng.uniform(0.85, 1.25)
        _link_obj(f"FallenLeaf_Pav_{f_idx:03d}", single_leaf_protos[f_idx % 3], col,
                  (PAV_CENTER.x + rr * math.cos(ang), PAV_CENTER.y + rr * math.sin(ang), PAV_CENTER.z + 0.515),
                  (0, 0, rng.uniform(0, math.tau)), (sc, sc, sc))
        f_idx += 1

    # 5. Streamside Mountain Ferns (溪畔蕨类草丛) nestling between wet basalt boulders
    bm_fn = bmesh.new()
    for k in range(9):
        fa = k * (math.tau / 9.0)
        p0 = Vector((0, 0, 0))
        pm = Vector((0.28 * math.cos(fa), 0.28 * math.sin(fa), 0.24))
        p1 = Vector((0.56 * math.cos(fa), 0.56 * math.sin(fa), 0.12))
        n_s = Vector((-math.sin(fa) * 0.06, math.cos(fa) * 0.06, 0))
        v0 = bm_fn.verts.new(p0)
        vm1, vm2 = bm_fn.verts.new(pm - n_s), bm_fn.verts.new(pm + n_s)
        vt = bm_fn.verts.new(p1)
        bm_fn.faces.new((v0, vm1, vt, vm2))
    me_fern = bpy.data.meshes.new("Proto_MountainFern")
    bm_fn.to_mesh(me_fern)
    bm_fn.free()
    _smooth_mesh(me_fern)
    me_fern.materials.append(mats["fern"])

    for i in range(52):
        fy = rng.uniform(-3.0, 24.0)
        side = -1.0 if i % 2 == 0 else 1.0
        fx = (1.6 * math.sin(fy * 0.09)) + side * rng.uniform(4.2, 6.6)
        fz = max(0.08, canyon_elevation(fx, fy))
        fsc = rng.uniform(0.75, 1.35)
        _link_obj(f"StreamFern_{i:02d}", me_fern, col, (fx, fy, fz), (0, 0, rng.uniform(0, math.tau)), (fsc, fsc, fsc))

    # 6. Hillside Understory Ferns & Low Crimson/Gold Autumn Shrub Clusters across the Right Slope!
    for i in range(110):
        hx = rng.uniform(8.4, 20.5)
        hy = rng.uniform(2.8, 25.0)
        if math.hypot(hx - 9.6, hy - 17.8) < 4.4:
            continue
        if 5.2 < hx < 10.6 and 5.2 < hy < 14.8 and abs(hx - (5.2 + (hy - 5.6) * 0.55)) < 1.65:
            continue
        hz = canyon_elevation(hx, hy) - 0.03
        fsc = rng.uniform(0.95, 1.85)
        _link_obj(f"HillsideFern_{i:03d}", me_fern, col, (hx, hy, hz),
                  (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, math.tau)), (fsc, fsc, fsc))
        if i % 3 == 0:
            protos = ginkgo_protos if (i % 9 == 0) else maple_protos
            ssc = rng.uniform(1.05, 1.65)
            _link_obj(f"HillsideAutumnShrub_{i:03d}", protos[i % len(protos)], col,
                      (hx, hy, hz + 0.42 * ssc), (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, math.tau)),
                      (ssc, ssc, ssc * 0.88))
