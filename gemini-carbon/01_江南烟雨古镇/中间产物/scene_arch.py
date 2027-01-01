# -*- coding: utf-8 -*-
"""
Jiangnan Waterside Architecture (临水楼阁群, 真实小青瓦坡屋顶, 冰裂纹雕花木窗, 美人靠, 马头墙, 红绸宫灯)
for 01_江南烟雨古镇. Modular & shared-mesh instanced for 1.2M+ effective triangles with low VRAM.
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
    set_smooth,
    get_or_make_col,
    link_instance,
    make_beveled_box_mesh,
)


def _add_bm_box(bm, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, rot_x=0.0, rot_y=0.0, rot_z=0.0, mat_idx=0, bevel_w=0.0):
    g = bmesh.ops.create_cube(bm, size=1.0)
    vs = g["verts"]
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=vs)
    if rot_x or rot_y or rot_z:
        rm = Matrix.Rotation(rot_z, 3, "Z") @ Matrix.Rotation(rot_y, 3, "Y") @ Matrix.Rotation(rot_x, 3, "X")
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rm, verts=vs)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=vs)
    # Assign material_index BEFORE bevel so beveled faces automatically inherit mat_idx!
    vset = set(vs)
    for f in bm.faces:
        if all(v in vset for v in f.verts):
            f.material_index = mat_idx
    if bevel_w > 0:
        es = list({e for v in vs for e in v.link_edges})
        bmesh.ops.bevel(bm, geom=es, offset=min(bevel_w, min(sx, sy, sz) * 0.25), segments=1, affect="EDGES")


def _make_tile_bm_unit(tile_w=0.165, tile_l=0.22, thick=0.015, arch_h=0.028, concave=True):
    """Build a single authentic curved Jiangnan clay roof tile (小青瓦仰瓦/盖瓦) in a scratch BMesh."""
    bm = bmesh.new()
    nu, nv = 5, 2
    top_g, bot_g = [], []
    sgn = -1.0 if concave else 1.0
    for iv in range(nv + 1):
        vy = (iv / nv - 0.5) * tile_l
        taper = 1.0 - 0.06 * (iv / nv)
        rt, rb = [], []
        for iu in range(nu + 1):
            u = (iu / nu) * 2.0 - 1.0
            vx = u * (tile_w * 0.5) * taper
            vz = sgn * arch_h * (1.0 - u * u)
            rt.append(bm.verts.new((vx, vy, vz + thick * 0.5)))
            rb.append(bm.verts.new((vx, vy, vz - thick * 0.5)))
        top_g.append(rt)
        bot_g.append(rb)
    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new([top_g[iv][iu], top_g[iv][iu + 1], top_g[iv + 1][iu + 1], top_g[iv + 1][iu]])
            bm.faces.new([bot_g[iv][iu + 1], bot_g[iv][iu], bot_g[iv + 1][iu], bot_g[iv + 1][iu + 1]])
    for iu in range(nu):
        bm.faces.new([bot_g[0][iu], top_g[0][iu], top_g[0][iu + 1], bot_g[0][iu + 1]])
        bm.faces.new([top_g[nv][iu], bot_g[nv][iu], bot_g[nv][iu + 1], top_g[nv][iu + 1]])
    for iv in range(nv):
        bm.faces.new([top_g[iv][0], bot_g[iv][0], bot_g[iv + 1][0], top_g[iv + 1][0]])
        bm.faces.new([bot_g[iv][nu], top_g[iv][nu], top_g[iv + 1][nu], bot_g[iv + 1][nu]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def make_tiled_roof_slope_mesh(name, length_y, span_x, rise_z, mat_tile, mat_wood, seed=101):
    """Build ONE sloped roof half (+X eave from x=0 ridge to x=span_x eave) packed with thousands of real 3D clay tiles,
    eave drip-tiles (滴水瓦当), timber rafters (椽子), ridge tiles, and upturned flying-eave corners (翘角飞檐)."""
    rng = random.Random(seed)
    bm = bmesh.new()

    def roof_surf_z(x, y):
        t = max(0.0, min(1.0, x / span_x))
        # Traditional Jiangnan concave catenary curve (举折) + corner upturn near gable ends
        sag = rise_z * ((1.0 - t) ** 1.24)
        end_t = max(0.0, (abs(y) - (length_y * 0.5 - 1.15)) / 1.15)
        corner_lift = 0.20 * (end_t ** 2) * (t ** 1.4)
        return sag + corner_lift

    # 1. Dark roof sheathing board & exposed timber rafters under eaves
    ny_s, nx_s = 14, 8
    g_top, g_bot = [], []
    for iy in range(ny_s + 1):
        yy = -length_y * 0.5 + length_y * (iy / ny_s)
        rt, rb = [], []
        for ix in range(nx_s + 1):
            xx = span_x * (ix / nx_s)
            zz = roof_surf_z(xx, yy) - 0.032
            rt.append(bm.verts.new((xx, yy, zz)))
            rb.append(bm.verts.new((xx, yy, zz - 0.04)))
        g_top.append(rt)
        g_bot.append(rb)
    for iy in range(ny_s):
        for ix in range(nx_s):
            f1 = bm.faces.new([g_top[iy][ix], g_top[iy][ix + 1], g_top[iy + 1][ix + 1], g_top[iy + 1][ix]])
            f2 = bm.faces.new([g_bot[iy][ix + 1], g_bot[iy][ix], g_bot[iy + 1][ix], g_bot[iy + 1][ix + 1]])
            f1.material_index = 1
            f2.material_index = 1

    # Rafters (椽子) protruding to eave
    n_rafters = max(6, int(length_y / 0.28))
    slope_ang = math.atan2(rise_z, span_x)
    rafter_len = math.hypot(span_x, rise_z)
    for ir in range(n_rafters + 1):
        ry = -length_y * 0.485 + (length_y * 0.97) * (ir / n_rafters)
        rz_mid = roof_surf_z(span_x * 0.52, ry) - 0.075
        _add_bm_box(bm, rafter_len, 0.055, 0.055, span_x * 0.50, ry, rz_mid, rot_y=slope_ang, mat_idx=1)

    # 2. Stamp thousands of real 3D pan tiles (仰瓦) & cover tiles (合瓦) + eave drip-tiles (滴水瓦当)
    pan_src = _make_tile_bm_unit(tile_w=0.175, tile_l=0.22, thick=0.014, arch_h=0.024, concave=True)
    cov_src = _make_tile_bm_unit(tile_w=0.130, tile_l=0.22, thick=0.014, arch_h=0.032, concave=False)

    pan_coords = [v.co.copy() for v in pan_src.verts]
    pan_faces = [[v.index for v in f.verts] for f in pan_src.faces]
    cov_coords = [v.co.copy() for v in cov_src.verts]
    cov_faces = [[v.index for v in f.verts] for f in cov_src.faces]
    pan_src.free()
    cov_src.free()

    col_pitch = 0.175
    row_step = 0.170
    n_cols = max(6, int(length_y / col_pitch))
    n_rows = max(5, int(span_x / row_step))

    rand_layer = bm.verts.layers.float.new("tile_rand")

    def stamp_tile(coords, faces, cx, cy, cz, pitch_y, jitter_z, rval):
        # Local tile length runs along Y in unit; rotate 90 deg around Z so tile channel runs down +X slope!
        rm = Matrix.Rotation(pitch_y, 3, "Y") @ Matrix.Rotation(jitter_z - math.pi * 0.5, 3, "Z")
        offset = Vector((cx, cy, cz))
        new_vs = []
        for co in coords:
            v = bm.verts.new(rm @ co + offset)
            v[rand_layer] = rval
            new_vs.append(v)
        for f_idx in faces:
            f = bm.faces.new([new_vs[k] for k in f_idx])
            f.material_index = 0

    for ic in range(n_cols):
        cy = -length_y * 0.5 + (ic + 0.5) * (length_y / n_cols)
        for ir in range(n_rows):
            xx = 0.12 + ir * ((span_x - 0.16) / max(1, n_rows - 1))
            z0 = roof_surf_z(xx, cy)
            z1 = roof_surf_z(min(span_x, xx + 0.14), cy)
            local_pitch = math.atan2(z0 - z1, 0.14) - 0.05  # slight overlapping shingle tilt
            rv1 = rng.random()
            stamp_tile(
                pan_coords, pan_faces,
                xx, cy, z0 + 0.008,
                local_pitch, rng.uniform(-0.025, 0.025), rv1
            )
            # Alternating raised cover tile (盖瓦) bridging between adjacent pan-tile columns
            if ic < n_cols - 1:
                cy_cov = cy + 0.5 * (length_y / n_cols)
                zc = roof_surf_z(xx, cy_cov)
                rv2 = rng.random()
                stamp_tile(
                    cov_coords, cov_faces,
                    xx, cy_cov, zc + 0.034,
                    local_pitch, rng.uniform(-0.025, 0.025), rv2
                )

        # Eave round tile-end disc (瓦当) & triangular drip-lip (滴水) right along x = span_x
        ze = roof_surf_z(span_x, cy)
        if ic < n_cols - 1:
            cy_cov = cy + 0.5 * (length_y / n_cols)
            g_disc = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.056, radius2=0.056, depth=0.022)
            rm_d = Matrix.Rotation(math.pi * 0.5, 3, "Y")
            bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rm_d, verts=g_disc["verts"])
            bmesh.ops.translate(bm, vec=(span_x + 0.04, cy_cov, ze + 0.022), verts=g_disc["verts"])
            rvd = rng.random()
            for v in g_disc["verts"]:
                v[rand_layer] = rvd

    # 3. Main Roof Ridge Stack (正脊叠瓦 + 两端吻兽翘脊) along x = 0
    n_ridge = max(8, int(length_y / 0.16))
    for ir in range(n_ridge):
        ry = -length_y * 0.5 + (ir + 0.5) * (length_y / n_ridge)
        rz = roof_surf_z(0.0, ry) + 0.065
        _add_bm_box(bm, 0.22, 0.145, 0.11, 0.0, ry, rz, mat_idx=0, bevel_w=0.015)
    # Upturned ridge finials (鳌鱼/翘脊吻兽) at both gable ends
    for end_s in (-1, 1):
        ey = end_s * (length_y * 0.5 - 0.06)
        ez = roof_surf_z(0.0, ey) + 0.18
        _add_bm_box(bm, 0.24, 0.22, 0.28, 0.0, ey + end_s * 0.08, ez, rot_x=-end_s * 0.35, mat_idx=0, bevel_w=0.025)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    me.materials.append(mat_tile)
    me.materials.append(mat_wood)
    return me


def make_lattice_window_mesh(name, win_w=1.12, win_h=1.38, is_door=False, mat_wood=None, mat_paper=None):
    """Intricate Jiangnan carved wooden lattice window/door (冰裂纹/步步锦格扇花窗 + 雕花裙板 + 半透宣纸暖光层)."""
    bm = bmesh.new()
    ft, fd = 0.062, 0.078
    # Outer heavy timber frame
    _add_bm_box(bm, fd, win_w, ft, 0, 0, win_h * 0.5 - ft * 0.5, mat_idx=0, bevel_w=0.008)
    _add_bm_box(bm, fd, win_w, ft, 0, 0, -win_h * 0.5 + ft * 0.5, mat_idx=0, bevel_w=0.008)
    _add_bm_box(bm, fd, ft, win_h - 2 * ft, 0, -win_w * 0.5 + ft * 0.5, 0, mat_idx=0, bevel_w=0.008)
    _add_bm_box(bm, fd, ft, win_h - 2 * ft, 0, win_w * 0.5 - ft * 0.5, 0, mat_idx=0, bevel_w=0.008)
    # Center twin casement vertical stiles (双扇格扇中缝双立梃)
    _add_bm_box(bm, fd * 0.88, 0.032, win_h - 2 * ft, 0.006, -0.020, 0, mat_idx=0, bevel_w=0.005)
    _add_bm_box(bm, fd * 0.88, 0.032, win_h - 2 * ft, 0.006,  0.020, 0, mat_idx=0, bevel_w=0.005)

    iw = win_w - 2 * ft
    ih = win_h - 2 * ft
    if is_door:
        # Ground-floor carved lattice door has solid lower dado panel (裙板 + 绦环板) & upper lattice sash
        dado_h = ih * 0.34
        dado_zc = -ih * 0.5 + dado_h * 0.5
        _add_bm_box(bm, fd * 0.72, iw, 0.045, 0.008, 0, -ih * 0.5 + dado_h, mat_idx=0, bevel_w=0.006)
        _add_bm_box(bm, 0.032, iw, dado_h, -0.004, 0, dado_zc, mat_idx=0, bevel_w=0.004)
        # Raised carved relief plaques on both lower door leaves
        for sy_leaf in (-0.25 * iw, 0.25 * iw):
            _add_bm_box(bm, 0.048, iw * 0.34, dado_h * 0.62, 0.010, sy_leaf, dado_zc, mat_idx=0, bevel_w=0.008)
        lat_z0 = -ih * 0.5 + dado_h
        lat_h = ih - dado_h
    else:
        lat_z0 = -ih * 0.5
        lat_h = ih

    lat_zc = lat_z0 + lat_h * 0.5
    mt, md = 0.018, 0.034
    # Bubujin stepped mullions + corner fretwork squares (步步锦格心+套方角花)
    for ny_f in (-0.37, -0.25, -0.13, 0.13, 0.25, 0.37):
        _add_bm_box(bm, md, mt, lat_h, 0.014, ny_f * iw, lat_zc, mat_idx=0)
    for nz_f in (-0.38, -0.22, 0.0, 0.22, 0.38):
        _add_bm_box(bm, md, iw, mt, 0.014, 0, lat_zc + nz_f * lat_h, mat_idx=0)

    # Central diamond & ice-crack medallions on left & right casement leaves
    diag_l = min(iw * 0.42, lat_h * 0.42)
    for leaf_s in (-1, 1):
        ly_c = leaf_s * iw * 0.25
        for ang in (math.pi * 0.25, -math.pi * 0.25):
            _add_bm_box(bm, md + 0.004, diag_l, mt, 0.016, ly_c, lat_zc, rot_x=ang, mat_idx=0)
        # Inner carved diamond frame ring
        sq = diag_l * 0.52
        _add_bm_box(bm, md + 0.006, sq, mt, 0.018, ly_c, lat_zc + sq * 0.5, mat_idx=0)
        _add_bm_box(bm, md + 0.006, sq, mt, 0.018, ly_c, lat_zc - sq * 0.5, mat_idx=0)

    # Inner glowing Xuan-paper backing plane strictly covering the upper lattice area
    _add_bm_box(bm, 0.012, iw, lat_h, -0.015, 0.0, lat_zc, mat_idx=1)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    me.materials.append(mat_wood)
    me.materials.append(mat_paper)
    return me


def make_meirenkao_railing_mesh(name, length_y=3.2, mat_wood=None):
    """Cantilevered Jiangnan Waterside 'Beauty-Rest' Wooden Bench Railing (临水木构美人靠鹅颈栏杆)."""
    bm = bmesh.new()
    # Bottom cantilevered floor joists & seat plank
    _add_bm_box(bm, 0.44, length_y, 0.055, 0.14, 0, 0.42, mat_idx=0, bevel_w=0.010)
    # Top curved handrail bar
    _add_bm_box(bm, 0.085, length_y + 0.08, 0.065, 0.32, 0, 0.96, mat_idx=0, bevel_w=0.015)
    # Mid decorative lattice skirt bar
    _add_bm_box(bm, 0.045, length_y, 0.05, 0.25, 0, 0.68, mat_idx=0, bevel_w=0.008)
    _add_bm_box(bm, 0.055, length_y, 0.06, 0.06, 0, 0.08, mat_idx=0, bevel_w=0.008)

    # Characteristic S-curved goose-neck balusters (鹅颈椅背立柱) every 0.36m
    n_rib = max(5, int(length_y / 0.34))
    for i in range(n_rib + 1):
        ry = -length_y * 0.48 + (length_y * 0.96) * (i / n_rib)
        # Lower vertical leg
        _add_bm_box(bm, 0.055, 0.055, 0.42, 0.06, ry, 0.21, mat_idx=0, bevel_w=0.006)
        # Outward-leaning S-curve backrest segments
        _add_bm_box(bm, 0.050, 0.048, 0.30, 0.19, ry, 0.55, rot_y=0.46, mat_idx=0, bevel_w=0.006)
        _add_bm_box(bm, 0.050, 0.048, 0.30, 0.29, ry, 0.81, rot_y=0.22, mat_idx=0, bevel_w=0.006)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    me.materials.append(mat_wood)
    return me


def make_palace_lantern_mesh(name, mat_silk, mat_gold, mat_tassel):
    """Traditional Red Silk Palace Lantern (红绸宫灯：金边木箍 + 瓜棱灯肚 + 垂坠红穗流苏)."""
    bm = bmesh.new()
    # Melon-ribbed silk body
    nu, nv = 24, 14
    rings = []
    for iv in range(nv + 1):
        t = iv / nv
        ang_v = (t - 0.5) * math.pi * 0.86
        rad_base = 0.195 * math.cos(ang_v) + 0.045
        pz = (t - 0.5) * 0.38
        ring = []
        for iu in range(nu):
            ang_u = 2.0 * math.pi * iu / nu
            rib = 1.0 + 0.035 * abs(math.cos(6.0 * ang_u))
            rr = rad_base * rib
            ring.append(bm.verts.new((rr * math.cos(ang_u), rr * math.sin(ang_u), pz)))
        rings.append(ring)
    for iv in range(nv):
        for iu in range(nu):
            iun = (iu + 1) % nu
            f = bm.faces.new([rings[iv][iu], rings[iv][iun], rings[iv + 1][iun], rings[iv + 1][iu]])
            f.material_index = 0

    # Top & bottom gilded carved collars + hanging rod
    for sz_c, rad_c in ((0.20, 0.115), (-0.20, 0.105)):
        g = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=rad_c, radius2=rad_c * 1.06, depth=0.045)
        bmesh.ops.translate(bm, vec=(0, 0, sz_c), verts=g["verts"])
        vset = set(g["verts"])
        for f in bm.faces:
            if all(v in vset for v in f.verts):
                f.material_index = 1
    # Hanging cord & wooden bracket hook reaching cleanly up into eave/beam
    _add_bm_box(bm, 0.016, 0.016, 0.56, 0, 0, 0.48, mat_idx=1)

    # Bottom golden bead & swaying silk tassel cluster
    _add_bm_box(bm, 0.036, 0.036, 0.036, 0, 0, -0.245, mat_idx=1, bevel_w=0.008)
    for k in range(10):
        a = 2.0 * math.pi * k / 10.0
        tx, ty = 0.022 * math.cos(a), 0.022 * math.sin(a)
        _add_bm_box(bm, 0.010, 0.010, 0.24, tx, ty, -0.38, rot_x=ty * 0.6, rot_y=-tx * 0.6, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    for _m in (mat_silk, mat_gold, mat_tassel):
        me.materials.append(_m)
    return me


def make_matouqiang_gable_mesh(name, depth_x, base_h, apex_h, steps=3, mat_wall=None, mat_brick=None, mat_tile=None):
    """Stepped Jiangnan Horse-Head Fire-Gable Wall (阶梯式马头墙 + 黛瓦压顶 + 翘角吻头)."""
    bm = bmesh.new()
    thick_y = 0.28
    # Main white-plastered lower & triangular gable wall
    _add_bm_box(bm, depth_x, thick_y, base_h, 0.0, 0.0, base_h * 0.5, mat_idx=0, bevel_w=0.015)

    half_d = depth_x * 0.5
    step_dx = half_d / steps
    rise = (apex_h - base_h) + 0.55
    for side_x in (-1, 1):
        for s in range(steps):
            # s=0 is outer lowest tier, s=steps-1 is highest tier near ridge
            x_out = half_d - s * step_dx
            x_in = half_d - (s + 1) * step_dx
            cx = side_x * 0.5 * (x_out + x_in)
            tier_w = step_dx + 0.06
            tier_top = base_h + rise * ((s + 1) / steps)
            tier_h = tier_top - base_h + 0.15
            _add_bm_box(bm, tier_w, thick_y, tier_h, cx, 0.0, base_h + tier_h * 0.5 - 0.08, mat_idx=0, bevel_w=0.012)
            # Dark grey brick moulding cornice + overhanging clay-tile coping cap
            _add_bm_box(bm, tier_w + 0.14, thick_y + 0.14, 0.09, cx, 0.0, tier_top + 0.03, mat_idx=1, bevel_w=0.012)
            _add_bm_box(bm, tier_w + 0.20, thick_y + 0.22, 0.07, cx, 0.0, tier_top + 0.10, mat_idx=2, bevel_w=0.015)
            # Characteristic upturned horse-head finial spur (鹊尾翘角) at outer step edge
            spur_x = side_x * (x_out + 0.08)
            _add_bm_box(bm, 0.22, thick_y + 0.18, 0.22, spur_x, 0.0, tier_top + 0.19, rot_y=-side_x * 0.45, mat_idx=2, bevel_w=0.02)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    for _m in (mat_wall, mat_brick, mat_tile):
        me.materials.append(_m)
    return me


def make_triangular_gable_mesh(name, depth_x, base_h, apex_h, mat_wall=None, mat_wood=None):
    """Solid white-plaster triangular gable end wall + timber bargeboards (封山墙+博风板) so roofs never have hollow ends."""
    bm = bmesh.new()
    thick_y = 0.22
    half_d = depth_x * 0.5
    rise = apex_h - base_h
    # Build curved-slope gable polygon matching roof catenary profile (sag = rise * (1 - t)^1.24)
    n_half = 8
    prof_pts = []
    for i in range(-n_half, n_half + 1):
        xx = (i / n_half) * half_d
        t = abs(xx) / max(0.01, half_d)
        zz = base_h + rise * ((1.0 - t) ** 1.24) + 0.02
        prof_pts.append((xx, zz))

    f_verts = [bm.verts.new((-half_d, -thick_y * 0.5, 0.0))] + [
        bm.verts.new((px, -thick_y * 0.5, pz)) for px, pz in prof_pts
    ] + [bm.verts.new((half_d, -thick_y * 0.5, 0.0))]
    b_verts = [bm.verts.new((v.co.x, thick_y * 0.5, v.co.z)) for v in f_verts]

    f_front = bm.faces.new(f_verts[::-1])
    f_back = bm.faces.new(b_verts)
    f_front.material_index = 0
    f_back.material_index = 0
    n_v = len(f_verts)
    for i in range(n_v):
        j = (i + 1) % n_v
        fs = bm.faces.new([f_verts[i], f_verts[j], b_verts[j], b_verts[i]])
        fs.material_index = 0

    # Decorative dark timber gable tie-beam & king-post (山墙穿斗木梁骨架)
    _add_bm_box(bm, depth_x * 0.96, thick_y + 0.05, 0.14, 0.0, 0.0, base_h - 0.06, mat_idx=1, bevel_w=0.012)
    _add_bm_box(bm, 0.14, thick_y + 0.05, rise * 0.92, 0.0, 0.0, base_h + rise * 0.46, mat_idx=1, bevel_w=0.012)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    me.materials.append(mat_wall)
    me.materials.append(mat_wood)
    return me


def make_tavern_flag_mesh(name, mat_wood, mat_cloth, mat_tassel, mat_gold):
    """Authentic cantilevered timber pole + crossbar + swaying indigo cloth tavern banner with carved wood/gold emblem (江南酒旗招幌)."""
    bm = bmesh.new()
    # Diagonal wooden bracket pole projecting out from column capital (0,0,0) to (+1.05, 0, +0.48)
    _add_bm_box(bm, 1.18, 0.055, 0.055, 0.52, 0.0, 0.24, rot_y=-0.42, mat_idx=0, bevel_w=0.008)
    # Angled wooden strut brace underneath + golden pole finial
    _add_bm_box(bm, 0.56, 0.042, 0.042, 0.24, 0.0, 0.02, rot_y=-0.78, mat_idx=0, bevel_w=0.006)
    _add_bm_box(bm, 0.075, 0.075, 0.075, 1.10, 0.0, 0.49, mat_idx=3, bevel_w=0.015)
    # Horizontal top crossbar at tip holding the cloth banner
    _add_bm_box(bm, 0.72, 0.044, 0.044, 0.92, 0.0, 0.44, mat_idx=0, bevel_w=0.006)
    # Gently waving subdivided cloth banner hanging from z=0.42 down to z=-0.80 with golden brocade border faces
    nu, nv = 8, 14
    f_grid, b_grid = [], []
    for iv in range(nv + 1):
        tv = iv / nv
        zz = 0.42 - tv * 1.22
        sway_y = 0.040 * math.sin(tv * 4.2) * tv
        rf, rb = [], []
        for iu in range(nu + 1):
            tu = iu / nu
            xx = 0.62 + tu * 0.60
            ripple = sway_y + 0.015 * math.cos(tu * 3.1 + tv * 5.0) * tv
            rf.append(bm.verts.new((xx, ripple - 0.008, zz)))
            rb.append(bm.verts.new((xx, ripple + 0.008, zz)))
        f_grid.append(rf)
        b_grid.append(rb)
    for iv in range(nv):
        for iu in range(nu):
            is_border = (iu == 0 or iu == nu - 1 or iv == 0 or iv == nv - 1)
            midx = 3 if is_border else 1
            f1 = bm.faces.new([f_grid[iv][iu], f_grid[iv + 1][iu], f_grid[iv + 1][iu + 1], f_grid[iv][iu + 1]])
            f2 = bm.faces.new([b_grid[iv][iu + 1], b_grid[iv + 1][iu + 1], b_grid[iv + 1][iu], b_grid[iv][iu]])
            f1.material_index = midx
            f2.material_index = midx

    # Central raised diamond plaque & stylized golden calligraphic character strokes ('茶/酒'纹章) on both sides of banner
    for side_y in (-0.016, 0.028):
        # Rotated diamond frame
        for ang in (math.pi * 0.25, -math.pi * 0.25):
            _add_bm_box(bm, 0.24, 0.008, 0.018, 0.92, side_y, -0.16 + 0.085, rot_y=ang, mat_idx=3)
            _add_bm_box(bm, 0.24, 0.008, 0.018, 0.92, side_y, -0.16 - 0.085, rot_y=-ang, mat_idx=3)
        # Calligraphic golden brush strokes inside diamond
        _add_bm_box(bm, 0.16, 0.010, 0.020, 0.92, side_y, -0.09, mat_idx=3)
        _add_bm_box(bm, 0.13, 0.010, 0.018, 0.92, side_y, -0.16, mat_idx=3)
        _add_bm_box(bm, 0.18, 0.010, 0.020, 0.92, side_y, -0.23, mat_idx=3)
        _add_bm_box(bm, 0.022, 0.010, 0.19, 0.92, side_y, -0.16, mat_idx=3)

    # Bottom weighted bamboo rod & two crimson corner tassels
    _add_bm_box(bm, 0.66, 0.032, 0.032, 0.92, 0.015, -0.81, mat_idx=0, bevel_w=0.005)
    for tx in (0.64, 1.20):
        _add_bm_box(bm, 0.018, 0.018, 0.18, tx, 0.015, -0.91, mat_idx=2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    for _m in (mat_wood, mat_cloth, mat_tassel, mat_gold):
        me.materials.append(_m)
    return me


def make_carved_plaque_mesh(name, mat_ebony, mat_wood, mat_gold, mat_seal):
    """3D Carved Jiangnan Shop Plaque (雕花泥金黑漆匾额：雕花木框 + 金边内线 + 立体泥金书法字纹 + 朱砂印章)."""
    bm = bmesh.new()
    pw, ph, pd = 1.68, 0.56, 0.08
    # Recessed black-lacquered ebony tablet board
    _add_bm_box(bm, pd, pw - 0.08, ph - 0.08, 0.0, 0.0, 0.0, mat_idx=0, bevel_w=0.008)
    # Carved outer timber frame + inner gilded fillet bead
    _add_bm_box(bm, pd + 0.035, pw, 0.055, 0.012, 0.0,  ph * 0.5 - 0.025, mat_idx=1, bevel_w=0.010)
    _add_bm_box(bm, pd + 0.035, pw, 0.055, 0.012, 0.0, -ph * 0.5 + 0.025, mat_idx=1, bevel_w=0.010)
    _add_bm_box(bm, pd + 0.035, 0.055, ph, 0.012, -pw * 0.5 + 0.025, 0.0, mat_idx=1, bevel_w=0.010)
    _add_bm_box(bm, pd + 0.035, 0.055, ph, 0.012,  pw * 0.5 - 0.025, 0.0, mat_idx=1, bevel_w=0.010)
    # Inner golden rim lines & 4 gilded corner brackets
    _add_bm_box(bm, pd + 0.022, pw - 0.11, 0.016, 0.014, 0.0,  ph * 0.5 - 0.062, mat_idx=2)
    _add_bm_box(bm, pd + 0.022, pw - 0.11, 0.016, 0.014, 0.0, -ph * 0.5 + 0.062, mat_idx=2)
    for cy_c in (-pw * 0.5 + 0.06, pw * 0.5 - 0.06):
        for cz_c in (-ph * 0.5 + 0.06, ph * 0.5 - 0.06):
            _add_bm_box(bm, pd + 0.040, 0.075, 0.075, 0.016, cy_c, cz_c, mat_idx=2, bevel_w=0.008)

    # 3 Raised 3D Gilded Calligraphic Glyphs ('烟 雨 楼' stylized traditional stroke reliefs) across the tablet face (+X)
    gx = pd * 0.5 + 0.012
    for gi, gy in enumerate((-0.44, 0.02, 0.48)):
        # Top horizontal stroke
        _add_bm_box(bm, 0.022, 0.24, 0.024, gx, gy, 0.11, rot_x=0.04, mat_idx=2, bevel_w=0.004)
        # Mid strokes & vertical spine
        _add_bm_box(bm, 0.022, 0.19, 0.020, gx, gy, 0.01, mat_idx=2, bevel_w=0.004)
        _add_bm_box(bm, 0.022, 0.026, 0.25, gx, gy - 0.04 * (gi - 1), -0.01, mat_idx=2, bevel_w=0.004)
        # Sweeping diagonal / base strokes varied per character
        _add_bm_box(bm, 0.022, 0.26, 0.022, gx, gy, -0.11, rot_x=-0.03 * (gi + 1), mat_idx=2, bevel_w=0.004)
        _add_bm_box(bm, 0.022, 0.14, 0.018, gx, gy + 0.05, -0.05, rot_x=0.52 if gi % 2 == 0 else -0.48, mat_idx=2)

    # Red cinnabar artist seal stamp (朱砂印章) on left end
    _add_bm_box(bm, 0.020, 0.065, 0.085, gx, -0.68, -0.07, mat_idx=3, bevel_w=0.004)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    set_smooth(me)
    for _m in (mat_ebony, mat_wood, mat_gold, mat_seal):
        me.materials.append(_m)
    return me


def build_jiangnan_buildings(mats):
    """Place 16 staggered 2-to-3-story Jiangnan waterside pavilions & houses along both canal banks."""
    col_arch = get_or_make_col("03_Waterside_Architecture")
    rng = random.Random(4509)

    # Pre-build shared prototype meshes for fast, memory-light instancing
    pillar_proto = make_beveled_box_mesh("Proto_TimberPillar", 0.23, 0.23, 3.05, bevel_w=0.028, segs=2, mat=mats["aged_wood"], noise_amp=0.0)
    plinth_proto = make_beveled_box_mesh("Proto_StonePlinth", 0.36, 0.36, 0.32, bevel_w=0.025, segs=2, mat=mats["bluestone_wet"], noise_amp=0.004)
    beam_proto = make_beveled_box_mesh("Proto_TimberBeam", 0.22, 1.0, 0.24, bevel_w=0.018, segs=2, mat=mats["aged_wood"], noise_amp=0.0)
    lantern_proto = make_palace_lantern_mesh("Proto_RedSilkLantern", mats["red_lantern"], mats["gold_brass"], mats["red_tassel"])
    plaque_proto = make_carved_plaque_mesh("Proto_WoodPlaque", mats["plaque_black"], mats["carved_wood"], mats["gold_brass"], mats["red_tassel"])
    banner_proto = make_tavern_flag_mesh("Proto_TavernBanner", mats["aged_wood"], mats["indigo_banner"], mats["red_tassel"], mats["gold_brass"])

    win_protos = [
        make_lattice_window_mesh(f"Proto_LatticeWin_{i}", win_w=1.08, win_h=1.36, is_door=False, mat_wood=mats["carved_wood"], mat_paper=wm)
        for i, wm in enumerate(mats["windows"])
    ]
    door_protos = [
        make_lattice_window_mesh(f"Proto_LatticeDoor_{i}", win_w=0.94, win_h=2.16, is_door=True, mat_wood=mats["carved_wood"], mat_paper=wm)
        for i, wm in enumerate(mats["windows"][:4])
    ]

    # Cache roof, railing, wall, triangular gable & matouqiang prototypes keyed by quantized dimensions so identical sizes share Mesh!
    roof_cache = {}
    rail_cache = {}
    gable_cache = {}
    trigable_cache = {}
    wall_cache = {}

    def get_roof_slope(ly, sx, rz, key_tag):
        k = (round(ly, 1), round(sx, 2), round(rz, 2), key_tag)
        if k not in roof_cache:
            roof_cache[k] = make_tiled_roof_slope_mesh(
                f"Proto_TiledRoof_{len(roof_cache)}", k[0], k[1], k[2],
                mats["roof_tile"], mats["aged_wood"], seed=300 + len(roof_cache)
            )
        return roof_cache[k]

    def get_railing(ly):
        k = round(ly, 1)
        if k not in rail_cache:
            rail_cache[k] = make_meirenkao_railing_mesh(f"Proto_Meirenkao_{k}", k, mats["carved_wood"])
        return rail_cache[k]

    def get_gable(dx, bh, ah, steps):
        k = (round(dx, 1), round(bh, 2), round(ah, 2), steps)
        if k not in gable_cache:
            gable_cache[k] = make_matouqiang_gable_mesh(
                f"Proto_Matouqiang_{len(gable_cache)}", k[0], k[1], k[2], steps,
                mats["white_wall"], mats["grey_brick"], mats["roof_tile"]
            )
        return gable_cache[k]

    def get_tri_gable(dx, bh, ah):
        k = (round(dx, 1), round(bh, 2), round(ah, 2))
        if k not in trigable_cache:
            trigable_cache[k] = make_triangular_gable_mesh(
                f"Proto_TriGable_{len(trigable_cache)}", k[0], k[1], k[2],
                mats["white_wall"], mats["aged_wood"]
            )
        return trigable_cache[k]

    def get_wall_box(sx, sy, sz):
        k = (round(sx, 2), round(sy, 2), round(sz, 2))
        if k not in wall_cache:
            wall_cache[k] = make_beveled_box_mesh(
                f"Proto_WhiteWall_{len(wall_cache)}", k[0], k[1], k[2],
                bevel_w=0.020, segs=2, mat=mats["white_wall"], noise_amp=0.004
            )
        return wall_cache[k]

    # Building layout specs: (side, y_center, len_y, depth_x, stories, setback_extra, has_gable_left, has_gable_right, hero_lights)
    # Note: Bridge approaches sit at Y in [13.8, 18.2], so buildings frame the bridge right before & after Y=16!
    bldg_specs = [
        # Left bank (-X): Hero close-up pavilion at Y=4.2 (Cam3 target!) & bridge-flanking tea house at Y=9.8
        (-1, -1.8, 6.2, 5.4, 2, 0.45, True, False, True),
        (-1,  4.6, 6.8, 5.6, 3, 0.15, False, True, True),   # HERO Pavilion for Close-up 02!
        (-1, 10.6, 4.6, 5.0, 2, 0.55, False, True, True),
        (-1, 21.8, 6.4, 5.6, 3, 0.25, True, False, True),
        (-1, 28.6, 5.8, 5.2, 2, 1.35, False, True, True),   # Recessed behind mid dock
        (-1, 35.2, 6.6, 5.6, 2, 0.30, False, True, True),
        (-1, 42.4, 6.8, 5.4, 3, 0.45, True, True, False),
        (-1, 50.2, 7.2, 5.6, 2, 0.35, False, True, False),
        # Right bank (+X): Staggered opposite tea-houses, tavern with indigo banner & lantern arcades
        ( 1, -2.5, 6.4, 5.4, 2, 0.35, True, False, True),
        ( 1,  4.2, 6.6, 5.6, 2, 1.20, False, True, True),
        ( 1, 10.4, 4.8, 5.2, 3, 0.25, False, True, True),
        ( 1, 21.6, 6.2, 5.4, 2, 0.20, True, False, True),
        ( 1, 28.4, 6.8, 5.8, 3, 0.35, False, True, True),
        ( 1, 35.8, 6.4, 5.2, 2, 0.45, False, True, True),
        ( 1, 43.0, 7.0, 5.6, 2, 0.30, True, False, False),
        ( 1, 51.0, 7.4, 5.6, 3, 0.40, False, True, False),
    ]

    for b_idx, (side, yc, ly, dx, stories, setback, gab_l, gab_r, add_pt_light) in enumerate(bldg_specs):
        cx_canal = canal_center_x(yc)
        yaw_canal = canal_tangent_yaw(yc)
        # Local +X of building points toward the canal water!
        # If side == -1 (left bank, X < 0), canal is in +X direction -> rot_z = yaw_canal
        # If side == +1 (right bank, X > 0), canal is in -X direction -> rot_z = yaw_canal + pi
        b_rot_z = yaw_canal if side < 0 else (yaw_canal + math.pi)
        rm_b = Matrix.Rotation(b_rot_z, 4, "Z")

        front_dist = CANAL_HALF_W + 1.45 + setback
        b_center_x = cx_canal + side * (front_dist + dx * 0.5)
        b_origin = Vector((b_center_x, yc, 0.98))

        def to_world(lx, ly_loc, lz):
            p = b_origin + (rm_b @ Vector((lx, ly_loc, lz)))
            return (p.x, p.y, p.z)

        h_gnd = 2.85
        h_2nd = 2.75
        h_3rd = 2.45 if stories >= 3 else 0.0
        total_wall_h = h_gnd + h_2nd + h_3rd

        # 1. Main Recessed Ground-Floor White Plaster Body & Arcade Colonade (底层骑楼木柱+石础+雕花门窗)
        gnd_wall = get_wall_box(dx - 0.95, ly - 0.24, h_gnd)
        link_instance(col_arch, f"Bldg_{b_idx}_GndWall", gnd_wall, loc=to_world(-0.42, 0.0, h_gnd * 0.5), rot=(0, 0, b_rot_z))

        n_bays = max(3, int(round(ly / 1.85)))
        bay_w = (ly - 0.40) / n_bays
        for ib in range(n_bays + 1):
            py_loc = -0.5 * (ly - 0.40) + ib * bay_w
            # Front waterfront arcade timber column & carved bluestone plinth
            link_instance(col_arch, f"Bldg_{b_idx}_Plinth_{ib}", plinth_proto, loc=to_world(dx * 0.5 - 0.12, py_loc, 0.14), rot=(0, 0, b_rot_z))
            link_instance(col_arch, f"Bldg_{b_idx}_Col_{ib}", pillar_proto, loc=to_world(dx * 0.5 - 0.12, py_loc, 1.50), rot=(0, 0, b_rot_z))

        # Ground floor lattice doors/windows & wooden shop plaque
        for ib in range(n_bays):
            my_loc = -0.5 * (ly - 0.40) + (ib + 0.5) * bay_w
            dp = door_protos[(b_idx + ib) % len(door_protos)]
            link_instance(col_arch, f"Bldg_{b_idx}_GndDoor_{ib}", dp, loc=to_world(0.08, my_loc, 1.18), rot=(0, 0, b_rot_z))

        if b_idx % 2 == 0 or b_idx == 1:
            link_instance(col_arch, f"Bldg_{b_idx}_Plaque", plaque_proto, loc=to_world(dx * 0.5 - 0.01, 0.0, h_gnd - 0.34), rot=(0, 0, b_rot_z))
        if b_idx in (1, 5, 10, 12):
            # Cantilevered timber pole + swaying cloth tavern flag mounted cleanly on corner arcade column (zero railing collision)
            link_instance(
                col_arch, f"Bldg_{b_idx}_Banner", banner_proto,
                loc=to_world(dx * 0.5 - 0.08, ly * 0.5 - 0.20, h_gnd - 0.18),
                rot=(0.0, 0.0, b_rot_z),
            )

        # 2. Cantilevered Upper Floor(s) (挑出临水楼阁 + 美人靠栏杆 + 冰裂纹花窗)
        cant_x = 0.42  # Upper floor juts out over the waterfront arcade
        up_wall = get_wall_box(dx + cant_x - 0.55, ly - 0.18, h_2nd + h_3rd)
        link_instance(
            col_arch, f"Bldg_{b_idx}_UpperWall", up_wall,
            loc=to_world(-0.18, 0.0, h_gnd + 0.5 * (h_2nd + h_3rd)),
            rot=(0, 0, b_rot_z),
        )
        # Timber floor-joist fascia beam & Meirenkao 'Beauty-Rest' waterside railing
        link_instance(
            col_arch, f"Bldg_{b_idx}_Beam2F", beam_proto,
            loc=to_world(dx * 0.5 + 0.10, 0.0, h_gnd + 0.04),
            rot=(0, 0, b_rot_z), scale=(1.0, ly, 1.0)
        )
        rail_me = get_railing(ly - 0.30)
        link_instance(
            col_arch, f"Bldg_{b_idx}_Meirenkao", rail_me,
            loc=to_world(dx * 0.5 + 0.12, 0.0, h_gnd + 0.05),
            rot=(0, 0, b_rot_z),
        )

        # 2nd Floor carved lattice windows (warm glowing Xuan paper)
        for ib in range(n_bays):
            my_loc = -0.5 * (ly - 0.40) + (ib + 0.5) * bay_w
            wp = win_protos[(b_idx * 3 + ib) % (len(win_protos) - 1)]  # active warm windows facing canal
            link_instance(
                col_arch, f"Bldg_{b_idx}_Win2F_{ib}", wp,
                loc=to_world(dx * 0.5 + 0.10, my_loc, h_gnd + 1.48),
                rot=(0, 0, b_rot_z),
            )
            if stories >= 3:
                wp3 = win_protos[(b_idx + ib + 2) % len(win_protos)]
                link_instance(
                    col_arch, f"Bldg_{b_idx}_Win3F_{ib}", wp3,
                    loc=to_world(dx * 0.5 + 0.10, my_loc, h_gnd + h_2nd + 1.25),
                    rot=(0, 0, b_rot_z),
                )

        # Intermediate pent-eave skirt roof (腰檐小青瓦挑檐) between 1F/2F or 2F/3F on 3-story pavilions
        if stories >= 3:
            skirt_roof = get_roof_slope(ly + 0.55, 1.15, 0.48, "skirt")
            link_instance(
                col_arch, f"Bldg_{b_idx}_SkirtEave", skirt_roof,
                loc=to_world(dx * 0.5 - 0.10, 0.0, h_gnd + h_2nd - 0.10),
                rot=(0, 0, b_rot_z),
            )

        # 3. Authentic Dual-Pitch Instanced Clay-Tile Main Roof (真实数千片小青瓦双坡屋顶)
        roof_span = dx * 0.5 + 0.85
        roof_rise = 1.48 + (0.22 if stories >= 3 else 0.0)
        roof_len = ly + 0.65
        slope_me = get_roof_slope(roof_len, roof_span, roof_rise, "main")
        # Front slope (+X toward canal) & Back slope (-X rotated 180 deg)
        link_instance(
            col_arch, f"Bldg_{b_idx}_RoofFront", slope_me,
            loc=to_world(0.05, 0.0, total_wall_h - 0.05),
            rot=(0, 0, b_rot_z),
        )
        link_instance(
            col_arch, f"Bldg_{b_idx}_RoofBack", slope_me,
            loc=to_world(0.05, 0.0, total_wall_h - 0.05),
            rot=(0, 0, b_rot_z + math.pi),
        )

        # 4. Stepped Horse-Head Gable Walls (阶梯式马头墙) OR Solid Triangular Gable Walls (封山墙) on every roof end
        gable_me = get_gable(dx + 0.45, total_wall_h, total_wall_h + roof_rise, steps=3 if stories == 2 else 4)
        trigable_me = get_tri_gable(dx + 0.36, total_wall_h - 0.05, total_wall_h + roof_rise - 0.04)
        if gab_l:
            link_instance(
                col_arch, f"Bldg_{b_idx}_GableL", gable_me,
                loc=to_world(0.0, -ly * 0.5 - 0.06, 0.0),
                rot=(0, 0, b_rot_z),
            )
        else:
            link_instance(
                col_arch, f"Bldg_{b_idx}_TriGableL", trigable_me,
                loc=to_world(0.05, -ly * 0.5 + 0.12, 0.0),
                rot=(0, 0, b_rot_z),
            )
        if gab_r:
            link_instance(
                col_arch, f"Bldg_{b_idx}_GableR", gable_me,
                loc=to_world(0.0, ly * 0.5 + 0.06, 0.0),
                rot=(0, 0, b_rot_z),
            )
        else:
            link_instance(
                col_arch, f"Bldg_{b_idx}_TriGableR", trigable_me,
                loc=to_world(0.05, ly * 0.5 - 0.12, 0.0),
                rot=(0, 0, b_rot_z),
            )

        # 5. Hanging Red Silk Palace Lanterns under Eaves & Corridors (廊下与檐口成串红绸宫灯 + 2150K柔和红暖光)
        lantern_ys = [-ly * 0.32, ly * 0.32] if ly < 5.5 else [-ly * 0.35, 0.0, ly * 0.35]
        for il, l_y in enumerate(lantern_ys):
            # Ground arcade lantern suspended from 2F cantilevered beam (z = h_gnd + 0.04)
            l_pos1 = to_world(dx * 0.5 + 0.16, l_y, h_gnd - 0.44)
            link_instance(col_arch, f"Bldg_{b_idx}_Lantern1F_{il}", lantern_proto, loc=l_pos1, rot=(0, 0, b_rot_z + 0.3 * il))
            # Upper roof eave lantern suspended cleanly from roof eave rafters
            l_pos2 = to_world(dx * 0.5 + 0.58, l_y, total_wall_h - 0.52)
            link_instance(col_arch, f"Bldg_{b_idx}_LanternTop_{il}", lantern_proto, loc=l_pos2, rot=(0, 0, b_rot_z - 0.2 * il))

            # Controlled 2150K crimson-amber Cycles point light so cool Blue-Hour shadow tone remains atmospheric on white walls
            if add_pt_light and (il != 1 or b_idx in (1, 2, 3, 10, 11)):
                ldata = bpy.data.lights.new(f"Light_Lantern_{b_idx}_{il}", type="POINT")
                ldata.color = (1.0, 0.28, 0.055)
                ldata.energy = 14.0 if b_idx in (1, 2, 10, 11) else 10.0
                ldata.shadow_soft_size = 0.24
                lobj = bpy.data.objects.new(f"Light_Lantern_{b_idx}_{il}", ldata)
                l_pt = to_world(dx * 0.5 + 0.34, l_y, h_gnd - 0.48)
                lobj.location = l_pt
                col_arch.objects.link(lobj)

    # Background waterside buildings further down the misty S-curve (Y = 58..92m) with arcade pillars, gables & glowing windows
    bg_roof = get_roof_slope(7.2, 3.2, 1.5, "bg")
    bg_wall = get_wall_box(5.2, 6.8, 5.8)
    bg_gable = get_gable(5.6, 5.8, 7.3, 3)
    for side in (-1, 1):
        for k, by in enumerate((59.0, 67.5, 76.0, 85.0)):
            cx = canal_center_x(by)
            yw = canal_tangent_yaw(by)
            rz = yw if side < 0 else (yw + math.pi)
            rm_bg = Matrix.Rotation(rz, 4, "Z")
            bx = cx + side * (CANAL_HALF_W + 4.3)
            bg_orig = Vector((bx, by, 0.98))
            link_instance(col_arch, f"BgBldg_Wall_{side}_{k}", bg_wall, loc=(bx, by, 3.88), rot=(0, 0, rz))
            link_instance(col_arch, f"BgBldg_RoofF_{side}_{k}", bg_roof, loc=(bx, by, 6.72), rot=(0, 0, rz))
            link_instance(col_arch, f"BgBldg_RoofB_{side}_{k}", bg_roof, loc=(bx, by, 6.72), rot=(0, 0, rz + math.pi))
            link_instance(
                col_arch, f"BgBldg_Gable_{side}_{k}", bg_gable,
                loc=tuple(bg_orig + (rm_bg @ Vector((0.0, 3.45, 0.0)))),
                rot=(0, 0, rz),
            )
            for wy_off in (-1.8, 0.0, 1.8):
                w_loc = bg_orig + (rm_bg @ Vector((2.62, wy_off, 4.25)))
                link_instance(
                    col_arch, f"BgBldg_Win_{side}_{k}_{int(wy_off*10)}",
                    win_protos[(k + int(wy_off + 2)) % (len(win_protos) - 1)],
                    loc=tuple(w_loc), rot=(0, 0, rz),
                )
                c_loc = bg_orig + (rm_bg @ Vector((2.68, wy_off, 1.48)))
                link_instance(col_arch, f"BgBldg_Col_{side}_{k}_{int(wy_off*10)}", pillar_proto, loc=tuple(c_loc), rot=(0, 0, rz))
            if k < 3:
                l_loc = bg_orig + (rm_bg @ Vector((2.85, 0.0, 2.45)))
                link_instance(col_arch, f"BgLantern_{side}_{k}", lantern_proto, loc=tuple(l_loc), rot=(0, 0, rz))

    return col_arch
