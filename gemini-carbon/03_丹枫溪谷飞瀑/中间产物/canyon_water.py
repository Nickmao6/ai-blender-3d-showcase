# -*- coding: utf-8 -*-
"""
Canyon Terrain, Columnar Basalt Cliffs, 3-Tier Cascading Waterfall,
Churning Foam Rings, Emerald Plunge Pool & Stepping Stones (Blender 4.5 LTS).
"""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Euler, noise


def _smooth_mesh(me):
    for p in me.polygons:
        p.use_smooth = True
    me.update()


def _link_obj(name, mesh, col, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    ob = bpy.data.objects.new(name, mesh)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler(rot, 'XYZ')
    ob.scale = Vector(scale)
    col.objects.link(ob)
    return ob


def canyon_elevation(x, y):
    """Deterministic heightfield for canyon floor, 3 waterfall shelves, cliffs & pavilion ledge."""
    n1 = noise.noise(Vector((x * 0.06, y * 0.06, 1.3))) * 1.4
    n2 = noise.noise(Vector((x * 0.19, y * 0.19, 4.7))) * 0.42

    # Winding stream centerline
    cx = 1.6 * math.sin(y * 0.09) - 0.5 * math.cos(y * 0.045)
    if y > 16.0:
        cx *= max(0.0, 1.0 - (y - 16.0) / 8.0)

    # Stream half-width (wider at plunge pool around y=22, wider in foreground shallows)
    pool_dist = math.hypot(x - 0.0, (y - 21.5) * 0.85)
    stream_w = 5.4 + 2.4 * math.exp(-((y - 21.0) / 5.5) ** 2) + 1.2 * math.exp(-((y - 1.5) / 7.0) ** 2)
    dx = abs(x - cx)

    # Base waterfall step profile along Y (Z=0 stream -> 3.6m shelf1 -> 7.4m shelf2 -> 11.4m upper gorge)
    def smoothstep(a, b, v):
        t = max(0.0, min(1.0, (v - a) / (b - a)))
        return t * t * (3.0 - 2.0 * t)

    step_z = (
        3.7 * smoothstep(25.2, 27.2, y)
        + 3.9 * smoothstep(30.4, 32.5, y)
        + 4.1 * smoothstep(35.8, 38.2, y)
    )

    # Valley wall rise outside stream channel: natural craggy V-gorge rolling over into scenic autumn mountain ridges!
    wall_t = max(0.0, dx - stream_w)
    raw_wall = 0.34 * (wall_t ** 1.38)
    if y > 16.0:
        gorge_pinch = smoothstep(16.0, 27.0, y)
        extra_t = max(0.0, dx - (5.0 - 0.65 * gorge_pinch))
        raw_wall += gorge_pinch * 0.22 * (extra_t ** 1.32)

    # Multi-octave craggy ridge noise so distant slopes have natural rock outcrops (never a smooth concrete ramp!)
    n_crag = (1.0 - abs(noise.noise(Vector((x * 0.11, y * 0.11, 8.2))))) * 1.65
    n_ridge = noise.noise(Vector((x * 0.035, y * 0.035, 3.4))) * 2.2

    # Roll over mountain ridge elevation naturally: left/west ridge ~9.5-11.5m (lets golden afternoon sunbeams flood the gorge!),
    # right/east ridge behind pavilion ~12.5-15.5m (shows lush maple/ginkgo treeline against the sky!)
    max_wall = (9.6 if x < 0.0 else 12.8) + n_ridge
    wall_z = max_wall * (1.0 - math.exp(-raw_wall / max(4.0, max_wall)))
    if wall_t > 1.5:
        wall_z += n_crag * min(1.0, (wall_t - 1.5) / 5.0)

    z = -0.30 + step_z * (1.0 - 0.35 * smoothstep(7.0, 18.0, dx)) + wall_z + n1 * min(1.0, wall_t * 0.18 + 0.08) + n2 * 0.45

    # Carve deep 2.4m emerald plunge pool at base of lower waterfall (x~0, y~21.8)
    if pool_dist < 7.0:
        t_pool = 1.0 - (pool_dist / 7.0) ** 2
        z -= 2.30 * (t_pool ** 1.25)

    # Carve shallow foreground riverbed (Z ~ -0.36 to -0.16 so water at Z=0.0 is crystal clear)
    if y < 18.5 and dx < stream_w:
        chan = 1.0 - (dx / stream_w) ** 2
        z = min(z, -0.11 - 0.32 * chan + 0.07 * n2)

    # Carve shelf pools on Tier 2 (y~28.8, z~3.35) and Tier 3 (y~34.2, z~7.25)
    d_p2 = math.hypot(x * 0.85, y - 28.8)
    if d_p2 < 4.4:
        z -= 0.78 * (1.0 - (d_p2 / 4.4) ** 2)
    d_p3 = math.hypot(x * 0.85, y - 34.2)
    if d_p3 < 4.4:
        z -= 0.78 * (1.0 - (d_p3 / 4.4) ** 2)

    # Tight rocky promontory core on RIGHT bank at (9.6, 17.8, Z=5.25) so sheer basalt buttresses wrap its outer rim cleanly!
    d_pav = math.hypot((x - 9.6) * 0.94, (y - 17.8) * 0.92)
    if d_pav < 4.45:
        w_pav = smoothstep(4.45, 2.85, d_pav)
        z = z * (1.0 - w_pav) + 5.22 * w_pav

    return z


def build_canyon_terrain(col, mats):
    """High-resolution displaced canyon floor, gorge walls, and distant autumn ridges."""
    bm = bmesh.new()
    nx, ny = 150, 190
    x0, x1 = -34.0, 36.0
    y0, y1 = -16.0, 62.0

    verts_grid = []
    for iy in range(ny + 1):
        vy = y0 + (y1 - y0) * (iy / ny)
        row = []
        for ix in range(nx + 1):
            vx = x0 + (x1 - x0) * (ix / nx)
            vz = canyon_elevation(vx, vy)
            row.append(bm.verts.new((vx, vy, vz)))
        verts_grid.append(row)

    for iy in range(ny):
        for ix in range(nx):
            v00 = verts_grid[iy][ix]
            v10 = verts_grid[iy][ix + 1]
            v11 = verts_grid[iy + 1][ix + 1]
            v01 = verts_grid[iy + 1][ix]
            bm.faces.new((v00, v10, v11, v01))

    me = bpy.data.meshes.new("Mesh_CanyonTerrain")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mats["forest_ground"])
    _link_obj("Canyon_Terrain", me, col)


def _create_basalt_cluster_proto(seed, mat):
    """
    Build a crisp geological hexagonal columnar basalt cluster (~1,450 faces per cluster):
    - Normalized max column top Z ~= 5.0m (base Z = -1.6m) so exact cliff top heights are deterministic!
    - Horizontal cross-jointing crack notches + 2-segment edge bevels so flat hexagonal rock facets
      hold razor-sharp geological normals without bloated smooth-cylinder shading!
    """
    rng = random.Random(seed)
    bm = bmesh.new()

    hex_offsets = [(0.0, 0.0)]
    r_ring1 = 0.88
    for k in range(6):
        ang = k * math.pi / 3.0 + 0.12
        hex_offsets.append((r_ring1 * math.cos(ang), r_ring1 * math.sin(ang)))
    r_ring2 = 1.56
    for k in range(6):
        ang = k * math.pi / 3.0 + math.pi / 6.0 + 0.12
        hex_offsets.append((r_ring2 * math.cos(ang), r_ring2 * math.sin(ang)))

    for idx, (ox, oy) in enumerate(hex_offsets):
        dist = math.hypot(ox, oy)
        # Controlled stepped column heights: center ~4.6..5.0m, outer ring ~3.1..4.2m
        col_h = rng.uniform(4.45, 4.98) - dist * rng.uniform(0.55, 0.92)
        col_r = rng.uniform(0.44, 0.53)
        tilt_x = rng.uniform(-0.028, 0.028)
        tilt_y = rng.uniform(-0.028, 0.028)
        rot_z = rng.uniform(-0.10, 0.10)
        segs_z = 16

        rings = []
        for iz in range(segs_z + 1):
            tz = iz / segs_z
            z = -1.6 + tz * (col_h + 1.6)
            # Crisp horizontal cooling-joint fracture notches + natural rugged rock irregularity!
            is_joint = (iz in (4, 8, 12))
            r_scale = 0.925 if is_joint else (0.93 if iz == segs_z else 1.0)
            ring_v = []
            # 12 verts around hexagon (6 corners + 6 face-midpoints) with 3D rock displacement!
            corners = []
            for s in range(6):
                a = s * math.pi / 3.0 + rot_z
                rr = col_r * r_scale * (1.0 + 0.055 * math.sin(a * 3.0 + seed + idx))
                n_chip = noise.noise(Vector((ox * 1.5 + math.cos(a) * 1.8, oy * 1.5 + math.sin(a) * 1.8, z * 1.35 + seed)))
                rr *= (1.0 + 0.065 * n_chip)
                px = ox + rr * math.cos(a) + tilt_x * z
                py = oy + rr * math.sin(a) + tilt_y * z
                pz = z + 0.035 * n_chip
                if iz == segs_z:
                    # Craggy irregular cleaved rock crown (never a flat uniform green lid!)
                    pz += 0.24 * math.cos(a * 2.0 + idx) + 0.16 * n_chip + rng.uniform(-0.11, 0.12)
                corners.append(Vector((px, py, pz)))
            for s in range(6):
                c0 = corners[s]
                c1 = corners[(s + 1) % 6]
                ring_v.append(bm.verts.new(c0))
                mid = (c0 + c1) * 0.5
                n_face = noise.noise(Vector((mid.x * 2.6, mid.y * 2.6, mid.z * 2.2 + seed * 3.1)))
                out_d = Vector((mid.x - ox, mid.y - oy, 0.0)).normalized()
                mid_disp = mid + out_d * (0.024 * n_face) + Vector((0, 0, 0.02 * n_face))
                ring_v.append(bm.verts.new(mid_disp))
            rings.append(ring_v)

        n_ring = 12
        for iz in range(segs_z):
            for s in range(n_ring):
                sn = (s + 1) % n_ring
                bm.faces.new((rings[iz][s], rings[iz][sn], rings[iz + 1][sn], rings[iz + 1][s]))

        top_r = rings[-1]
        cx = sum(v.co.x for v in top_r) / n_ring
        cy = sum(v.co.y for v in top_r) / n_ring
        cz = sum(v.co.z for v in top_r) / n_ring + rng.uniform(-0.08, 0.22)
        vc = bm.verts.new((cx, cy, cz))
        for s in range(n_ring):
            bm.faces.new((top_r[s], top_r[(s + 1) % n_ring], vc))

    # Crisp edge bevel holds angular rock facets while catching golden rim highlights
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.018, segments=1, affect='EDGES')

    me = bpy.data.meshes.new(f"Proto_BasaltCluster_{seed}")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat)
    return me


def build_basalt_cliffs(col, mats):
    """
    Populate stepped columnar basalt cliffs flanking the gorge, waterfall shelves & pavilion crag:
    - Strictly capped to Z <= 5.12m beneath/in front of the Z=5.25m Pavilion Promontory & Stone Staircase
      so the pavilion, stairs & lanterns are 100% unobstructed and firmly rooted on sheer basalt columns!
    - Stepped natural canyon heights (3.5m foreground -> 10.5m upper waterfall gorge) so golden afternoon
      sunlight floods the valley and lush crimson maple & golden ginkgo forests crown the upper slopes!
    """
    rng = random.Random(303)
    protos = [_create_basalt_cluster_proto(100 + i, mats["basalt_moss"]) for i in range(4)]
    # Note: each proto has max top Z ~= 5.0 * sz + pz

    def stair_height_cap(px, py):
        """Ensure basalt columns along the front-right staircase corridor stay neatly under the stone steps!"""
        # Staircase winds from (10.3, 14.8, 5.25) -> (8.4, 11.2, 3.1) -> (6.2, 8.0, 1.2)
        if 4.5 < px < 12.2 and 5.2 < py < 16.2:
            t = max(0.0, min(1.0, (py - 5.8) / (15.2 - 5.8)))
            return 0.45 + t * 4.55
        return 999.0

    placements = []

    # 1. Left canyon cliff wall (stepped from 4.0m in foreground up to 11.5m flanking upper waterfall, leaving sun saddle!)
    for i in range(34):
        y = 1.5 + i * 1.28 + rng.uniform(-0.25, 0.25)
        base_x = -6.6 - 1.2 * math.exp(-((y - 21.0) / 8.0) ** 2) - max(0.0, (15.0 - y) * 0.24)
        # Target top height rises naturally toward the 3-tier waterfall
        target_top_low = 3.2 + 5.8 * max(0.0, min(1.0, (y - 2.0) / 34.0)) + rng.uniform(-0.4, 0.5)
        sz_low = rng.uniform(0.82, 1.08)
        pz_low = target_top_low - 5.0 * sz_low
        placements.append((base_x + rng.uniform(-0.5, 0.4), y, pz_low, rng.uniform(0.78, 1.05), sz_low))

        # Second stepped basalt tier further back (kept <= 8.2m in sun-notch y=12..30 so golden sunbeams stream in!)
        ux = base_x - rng.uniform(2.3, 3.8)
        sun_dip = 2.4 * math.exp(-((y - 21.0) / 9.0) ** 2)
        target_top_up = target_top_low + rng.uniform(2.4, 3.8) - sun_dip
        sz_up = rng.uniform(0.95, 1.25)
        placements.append((ux, y + rng.uniform(-0.5, 0.5), target_top_up - 5.0 * sz_up, rng.uniform(0.90, 1.18), sz_up))

    # 2. Right canyon cliff wall & sheer basalt foundation supporting the cliffside pavilion (9.6, 17.8, Z=5.25)
    for i in range(34):
        y = 2.5 + i * 1.26 + rng.uniform(-0.25, 0.25)
        base_x = 6.7 + 1.1 * math.exp(-((y - 21.0) / 8.0) ** 2) + max(0.0, (14.5 - y) * 0.25)
        px = base_x + rng.uniform(-0.35, 0.55)

        # Determine clean top height: strictly <= 5.05m around & in front of pavilion (y < 22.8), rising behind waterfall!
        if y < 22.8:
            target_top = min(5.05, 2.4 + 2.8 * max(0.0, (y - 3.0) / 13.0) + rng.uniform(-0.25, 0.20))
            target_top = min(target_top, stair_height_cap(px, y))
        else:
            target_top = 5.4 + 5.6 * min(1.0, (y - 22.8) / 16.0) + rng.uniform(-0.4, 0.5)

        sz = rng.uniform(0.85, 1.06)
        placements.append((px, y, target_top - 5.0 * sz, rng.uniform(0.78, 1.02), sz))

        # Upper right crag strictly BEHIND the pavilion & upper waterfall gorge (y > 23.2 or x > 14.8)
        ux = base_x + rng.uniform(2.8, 4.6)
        if y > 23.2 or (ux > 14.8 and y > 19.5):
            target_up = target_top + rng.uniform(2.5, 4.2)
            sz_u = rng.uniform(0.95, 1.25)
            placements.append((ux, y, target_up - 5.0 * sz_u, rng.uniform(0.92, 1.18), sz_u))

    # 3. Double ring of sheer basalt buttress columns wrapping the Pavilion Promontory rim (zero smooth terrain bulge!)
    for k in range(16):
        ang = math.radians(95 + k * 19.5)
        for rad_off, z_cap_rng in ((3.45, (4.95, 5.20)), (4.55, (3.65, 4.45))):
            rx = 9.6 + rad_off * math.cos(ang)
            ry = 17.8 + rad_off * 0.96 * math.sin(ang)
            sz = rng.uniform(0.92, 1.05)
            top_cap = min(rng.uniform(*z_cap_rng), stair_height_cap(rx, ry))
            placements.append((rx, ry, top_cap - 5.0 * sz, rng.uniform(0.74, 0.92), sz))

    # 4. Waterfall stepped basalt sills flanking each tier (kept outside +-3.95m so zero blocks poke into water curtain!)
    tier_sills = [
        (25.9, 3.55),   # Tier 1 crest shoulders
        (31.3, 7.45),   # Tier 2 crest shoulders
        (36.7, 11.40),  # Tier 3 crest shoulders
    ]
    for ty, t_top in tier_sills:
        for sx in (-5.2, -3.98, 4.02, 5.25):
            sz = rng.uniform(0.78, 0.95)
            top_z = t_top + rng.uniform(0.25, 0.95)
            placements.append((sx + rng.uniform(-0.18, 0.18), ty + rng.uniform(-0.3, 0.3), top_z - 5.0 * sz, 0.76, sz))

    for idx, (px, py, pz, sxy, sz) in enumerate(placements):
        me = protos[idx % len(protos)]
        rot = (rng.uniform(-0.035, 0.035), rng.uniform(-0.035, 0.035), rng.uniform(0, math.tau))
        _link_obj(f"BasaltCluster_{idx:03d}", me, col, (px, py, pz), rot, (sxy, sxy, sz))


def _build_waterfall_tier_mesh(name, y_top, y_bot, z_top, z_bot, width, tongues, mat):
    """
    Sculpted 3D parabolic cascading water sheet with:
    - Longitudinal streamlines & furrowed water tongues
    - Multi-stream thickness & organic crest-to-plunge curvature (never a flat plane!)
    - Clean UV flow coordinates (u across width, v from 0 crest to 1 plunge)
    """
    bm = bmesh.new()
    nu, nv = 96, 56
    uv_layer = bm.loops.layers.uv.new("UVMap")

    # Build curved water veil that stays AT upper pool surface level across the lip before rolling over (ZERO black crest seam!)
    front_grid = []
    back_grid = []
    for iv in range(nv + 1):
        v = iv / nv  # 0 deep in upper pool -> 0.20 smooth lip roll-over -> 1.0 plunge impact
        if v < 0.20:
            t = v / 0.20
            y = (y_top + 0.95) - t * 1.45
            z = (z_top + 0.015) - 0.045 * (t ** 2.6)
        else:
            t = (v - 0.20) / 0.80
            y = (y_top - 0.50) - (y_top - 0.50 - y_bot) * (0.38 * t + 0.62 * math.sin(t * math.pi * 0.5))
            z = (z_top - 0.03) - (z_top - 0.03 - z_bot) * (t ** 1.48)

        f_row, b_row = [], []
        for iu in range(nu + 1):
            u = iu / nu
            x = (u - 0.5) * width * (1.0 + 0.16 * (v ** 1.35))

            tongue_wave = math.cos(u * math.tau * tongues) * 0.18 + math.sin(u * 31.0) * 0.05
            fine_rib = math.sin(u * 76.0 + v * 6.0) * 0.026 * math.sin(v * math.pi)
            turb = noise.noise(Vector((x * 1.6, v * 3.2, z_top))) * 0.10 * v

            center_bow = -0.34 * math.cos((u - 0.5) * math.pi) * math.sin(v * math.pi * 0.85)
            fy = y + center_bow - (tongue_wave + fine_rib + turb) * min(1.0, v * 3.2)
            fz = z + 0.05 * tongue_wave * math.sin(v * math.pi)

            thickness = 0.09 + 0.09 * v + 0.04 * abs(tongue_wave)
            f_row.append(bm.verts.new((x, fy, fz)))
            b_row.append(bm.verts.new((x, fy + thickness, fz - 0.03)))
        front_grid.append(f_row)
        back_grid.append(b_row)

    def add_grid_faces(grid, flip=False):
        for iv in range(nv):
            for iu in range(nu):
                v00, v10 = grid[iv][iu], grid[iv][iu + 1]
                v11, v01 = grid[iv + 1][iu + 1], grid[iv + 1][iu]
                verts = (v00, v01, v11, v10) if flip else (v00, v10, v11, v01)
                uvs = (
                    (iu / nu, iv / nv),
                    (iu / nu, (iv + 1) / nv),
                    ((iu + 1) / nu, (iv + 1) / nv),
                    ((iu + 1) / nu, iv / nv),
                ) if flip else (
                    (iu / nu, iv / nv),
                    ((iu + 1) / nu, iv / nv),
                    ((iu + 1) / nu, (iv + 1) / nv),
                    (iu / nu, (iv + 1) / nv),
                )
                f = bm.faces.new(verts)
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv

    add_grid_faces(front_grid, flip=False)
    add_grid_faces(back_grid, flip=True)

    # Stitch side edges
    for iv in range(nv):
        bm.faces.new((front_grid[iv][0], back_grid[iv][0], back_grid[iv + 1][0], front_grid[iv + 1][0]))
        bm.faces.new((front_grid[iv][nu], front_grid[iv + 1][nu], back_grid[iv + 1][nu], back_grid[iv][nu]))

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat)
    return me


def _build_lacy_foam_wake_mesh(name, width_x, length_y, arch_z, mat):
    """Undulating lacy whitewater surface foam skirt dissolving downstream from waterfall impact."""
    bm = bmesh.new()
    nu, nv = 64, 42
    uv_layer = bm.loops.layers.uv.new("UVMap")
    grid = []
    for iv in range(nv + 1):
        v = iv / nv  # 0 at plunge line -> 1 downstream into emerald pool
        row = []
        for iu in range(nu + 1):
            u = iu / nu
            # Fan outward gently downstream along bowed plunge arc
            x = (u - 0.5) * width_x * (0.92 + 0.28 * v)
            bow_y = -0.45 * math.cos((u - 0.5) * math.pi)
            y = bow_y - v * length_y
            n_val = noise.noise(Vector((x * 1.8, y * 1.8, 3.1)))
            # Billow gently right at plunge (v < 0.18), then hug water surface (Z ~ 0.015m)
            plunge_billow = arch_z * math.exp(-((v - 0.08) / 0.12) ** 2) * (0.6 + 0.4 * math.cos((u - 0.5) * math.pi))
            z = 0.014 + plunge_billow + 0.025 * n_val * (1.0 - 0.7 * v)
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)

    for iv in range(nv):
        for iu in range(nu):
            f = bm.faces.new((grid[iv][iu], grid[iv][iu + 1], grid[iv + 1][iu + 1], grid[iv + 1][iu]))
            uvs = ((iu / nu, iv / nv), ((iu + 1) / nu, iv / nv), ((iu + 1) / nu, (iv + 1) / nv), (iu / nu, (iv + 1) / nv))
            for loop, uv in zip(f.loops, uvs):
                loop[uv_layer].uv = uv

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat)
    return me


def build_water_system(col, mats):
    """Build the 3-tier waterfall curtains, churning foam rings, splash droplets & emerald water bodies."""
    rng = random.Random(405)

    # 1. Main Emerald Plunge Pool & Foreground Mountain Stream Volume (Z = 0.0, bottom Z = -2.6 for Volume Absorption!)
    def make_water_volume(name, x_span, y_span, z_surf, z_bot, nx=90, ny=120):
        bm = bmesh.new()
        top_g = []
        for iy in range(ny + 1):
            vy = y_span[0] + (y_span[1] - y_span[0]) * (iy / ny)
            row = []
            for ix in range(nx + 1):
                vx = x_span[0] + (x_span[1] - x_span[0]) * (ix / nx)
                # Subtle organic surface ripples near waterfall impact (0, 23.8)
                d_imp = math.hypot(vx, vy - 23.8)
                rip = 0.032 * math.sin(d_imp * 3.8) * math.exp(-d_imp * 0.16)
                rip += 0.012 * noise.noise(Vector((vx * 0.9, vy * 0.7, 2.1)))
                row.append(bm.verts.new((vx, vy, z_surf + rip)))
            top_g.append(row)

        for iy in range(ny):
            for ix in range(nx):
                bm.faces.new((top_g[iy][ix], top_g[iy][ix + 1], top_g[iy + 1][ix + 1], top_g[iy + 1][ix]))

        # Closed bottom box so Cycles Volume Absorption works accurately
        c00 = bm.verts.new((x_span[0], y_span[0], z_bot))
        c10 = bm.verts.new((x_span[1], y_span[0], z_bot))
        c11 = bm.verts.new((x_span[1], y_span[1], z_bot))
        c01 = bm.verts.new((x_span[0], y_span[1], z_bot))
        bm.faces.new((c00, c01, c11, c10))

        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        _smooth_mesh(me)
        me.materials.append(mats["emerald_water"])
        _link_obj(name, me, col)

    # Lower emerald plunge pool & foreground stream (y=-15..26.4, z=0.0)
    make_water_volume("Emerald_PlungePool_Stream", (-13.0, 13.0), (-15.0, 26.4), 0.0, -2.8, nx=96, ny=136)
    # Tier 2 middle terrace pool (y=25.6..31.8, z=3.68)
    make_water_volume("Waterfall_Tier2_Pool", (-6.0, 6.0), (25.6, 31.8), 3.68, 2.2, nx=36, ny=28)
    # Tier 3 upper terrace pool (y=31.0..37.4, z=7.58)
    make_water_volume("Waterfall_Tier3_Pool", (-6.2, 6.2), (31.0, 37.4), 7.58, 6.0, nx=36, ny=28)
    # Upper gorge headwater stream (y=36.5..48.0, z=11.55)
    make_water_volume("Waterfall_Headwater", (-6.5, 6.5), (36.5, 48.0), 11.55, 10.2, nx=32, ny=28)

    # 2. Three Sculpted Waterfall Curtains + Side Ribbon Cascades
    wf1 = _build_waterfall_tier_mesh("Mesh_WF_Tier1_Lower", 26.2, 23.7, 3.72, -0.25, 5.8, 3.0, mats["waterfall"])
    _link_obj("Waterfall_Tier1_Lower", wf1, col)

    wf2 = _build_waterfall_tier_mesh("Mesh_WF_Tier2_Mid", 31.6, 29.2, 7.62, 3.48, 5.4, 3.0, mats["waterfall"])
    _link_obj("Waterfall_Tier2_Mid", wf2, col, (0.15, 0.0, 0.0))

    wf3 = _build_waterfall_tier_mesh("Mesh_WF_Tier3_Upper", 37.0, 34.5, 11.58, 7.38, 5.1, 2.5, mats["waterfall"])
    _link_obj("Waterfall_Tier3_Upper", wf3, col, (-0.2, 0.0, 0.0))

    # Secondary delicate side-streamlets trickling down mossy basalt ledges
    wf_side = _build_waterfall_tier_mesh("Mesh_WF_SideRibbon", 25.9, 24.4, 3.65, -0.15, 1.15, 1.0, mats["waterfall"])
    _link_obj("Waterfall_SideRibbon_L", wf_side, col, (-3.45, -0.2, 0.0), (0, 0, -0.15))
    _link_obj("Waterfall_SideRibbon_R", wf_side, col, (3.35, -0.1, 0.0), (0, 0, 0.14))

    # 3. Lacy Whitewater Surface Foam Wakes & Ultra-Fine Sparkling Mist Spray (melts naturally into emerald pool!)
    wake1 = _build_lacy_foam_wake_mesh("Mesh_LacyFoamWake_Lower", 7.0, 4.2, 0.22, mats["lacy_foam"])
    _link_obj("FoamWake_Tier1_Main", wake1, col, (0.0, 24.20, 0.0))
    wake1_inner = _build_lacy_foam_wake_mesh("Mesh_LacyFoamWake_Inner", 6.4, 1.45, 0.28, mats["lacy_foam"])
    _link_obj("FoamWake_Tier1_InnerCrest", wake1_inner, col, (0.0, 23.95, 0.02))

    wake2 = _build_lacy_foam_wake_mesh("Mesh_LacyFoamWake_Mid", 5.8, 2.3, 0.16, mats["lacy_foam"])
    _link_obj("FoamWake_Tier2", wake2, col, (0.15, 29.55, 3.68))
    _link_obj("FoamWake_Tier3", wake2, col, (-0.2, 34.85, 7.58), (0, 0, 0.0), (0.94, 0.94, 0.9))

    # True micro-spray water droplets (1.2cm - 2.6cm stretched droplets, NEVER floating ping-pong balls!)
    bm_sp = bmesh.new()
    bmesh.ops.create_icosphere(bm_sp, subdivisions=1, radius=0.018)
    me_splash = bpy.data.meshes.new("Proto_FineWaterDroplet")
    bm_sp.to_mesh(me_splash)
    bm_sp.free()
    _smooth_mesh(me_splash)
    me_splash.materials.append(mats["foam"])

    splash_zones = [
        (23.75, 0.04, 3.2, 140),
        (29.25, 3.72, 2.6, 55),
        (34.55, 7.62, 2.4, 40),
    ]
    sp_idx = 0
    for zy, zz, xw, cnt in splash_zones:
        for _ in range(cnt):
            sx = rng.uniform(-xw, xw)
            sy = zy + rng.uniform(-0.55, 0.30)
            sz = zz + rng.uniform(0.01, 0.42) * (rng.random() ** 1.6)
            sc = rng.uniform(0.55, 1.35)
            _link_obj(f"WaterDroplet_{sp_idx:03d}", me_splash, col, (sx, sy, sz),
                      (0, 0, rng.uniform(0, 6)),
                      (sc * 0.85, sc * 0.85, sc * 1.9))
            sp_idx += 1

    # Natural wet mossy basalt sill & splitter rocks perched along the waterfall lips!
    crest_rock_proto = _create_river_stone_proto(99, mats["basalt_moss"], flat_stepping=False)
    crest_rocks = [
        (-2.85, 25.55, 3.62, 0.72, 0.55, 0.45),
        (-1.45, 25.58, 3.60, 0.88, 0.68, 0.56),
        (-0.15, 25.52, 3.52, 0.65, 0.48, 0.38),
        (1.50, 25.62, 3.62, 0.82, 0.64, 0.54),
        (2.85, 25.56, 3.60, 0.70, 0.52, 0.44),
        (-1.30, 31.05, 7.50, 0.78, 0.62, 0.52),
        (0.15, 31.02, 7.42, 0.58, 0.45, 0.36),
        (1.42, 31.12, 7.52, 0.80, 0.62, 0.54),
        (-1.05, 36.48, 11.46, 0.76, 0.58, 0.50),
        (1.22, 36.55, 11.48, 0.74, 0.58, 0.48),
    ]
    for ci, (rx, ry, rz, sx, sy, sz) in enumerate(crest_rocks):
        _link_obj(f"WaterfallCrestRock_{ci:02d}", crest_rock_proto, col, (rx, ry, rz),
                  (0.05, -0.08, ci * 1.1), (sx, sy, sz))


def _create_river_stone_proto(seed, mat, flat_stepping=False):
    """High-detail chiseled & water-worn mountain stream rock / stepping stone (~5,120 faces, zero smooth pebble-ball look!)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=5 if flat_stepping else 4, radius=1.0)
    z_squash = 0.28 if flat_stepping else rng.uniform(0.38, 0.62)
    yx_ratio = rng.uniform(0.74, 1.24)

    for v in bm.verts:
        p = v.co.copy()
        n1 = noise.noise(p * 1.45 + Vector((seed * 1.7, 0.0, 0.0)))
        # Multi-octave sharp geological fracture ridges & micro-chipping
        ridge1 = 1.0 - abs(noise.noise(p * 2.5 + Vector((0.0, seed * 2.1, 1.3))))
        ridge2 = 1.0 - abs(noise.noise(p * 5.8 + Vector((seed * 1.2, 0.7, seed * 0.9))))
        n_fine = noise.noise(p * 13.5 + Vector((seed * 0.5, seed * 1.8, 2.4)))
        disp = 0.88 + 0.22 * n1 + 0.16 * (ridge1 ** 1.8) + 0.065 * (ridge2 ** 1.6) + 0.028 * n_fine
        v.co.x = p.x * disp
        v.co.y = p.y * yx_ratio * disp
        v.co.z = p.z * z_squash * disp
        if flat_stepping and v.co.z > 0.105:
            # Natural stepped rock cleavage slab top with subtle micro-relief
            v.co.z = 0.105 + (v.co.z - 0.105) * 0.22 + 0.018 * (ridge2 - 0.5) + 0.009 * n_fine

    me = bpy.data.meshes.new(f"Proto_StreamStone_{seed}")
    bm.to_mesh(me)
    bm.free()
    _smooth_mesh(me)
    me.materials.append(mat)
    return me


def build_stream_stones(col, mats):
    """
    Scatter:
    - Foreground mossy stepping stones (青苔踏步汀步石) leading gracefully across the shallow stream
    - 180+ wet riverbed cobbles, shoreline boulders & waterfall plunge boulders.
    Returns list of surface rock positions (x, y, top_z) for resting fallen maple leaves!
    """
    rng = random.Random(509)
    step_protos = [_create_river_stone_proto(10 + i, mats["wet_stone"], flat_stepping=True) for i in range(3)]
    cobble_protos = [_create_river_stone_proto(20 + i, mats["wet_stone"], flat_stepping=False) for i in range(5)]
    boulder_protos = [_create_river_stone_proto(30 + i, mats["basalt_moss"], flat_stepping=False) for i in range(3)]

    rock_tops = []

    # 1. Hero Foreground Mossy Stepping Stones (汀步石) arcing across the crystal-clear foreground stream!
    stepping_coords = [
        (-2.65, -2.4, 0.92, 0.72),
        (-1.65, -1.5, 0.98, 0.78),
        (-0.55, -0.7, 1.05, 0.82),
        (0.58, 0.15, 1.02, 0.80),
        (1.62, 1.05, 0.96, 0.76),
        (2.45, 2.05, 0.94, 0.75),
        (3.05, 3.20, 0.90, 0.72),
        (3.35, 4.45, 0.88, 0.70),
    ]
    for i, (sx, sy, rx, ry) in enumerate(stepping_coords):
        me = step_protos[i % len(step_protos)]
        rot_z = math.atan2(0.9, 1.0) + rng.uniform(-0.35, 0.35)
        # Top sits ~0.10-0.14m above Z=0.0 water surface
        _link_obj(f"SteppingStone_{i:02d}", me, col, (sx, sy, -0.04), (0, 0, rot_z), (rx, ry, 0.85))
        rock_tops.append((sx, sy, 0.11, rx * 0.55))

    # 2. Submerged & Semi-submerged Stream Cobbles visible through crystal-clear shallow water
    for i in range(165):
        sy = rng.uniform(-7.5, 24.5)
        cx = 1.6 * math.sin(sy * 0.09) - 0.5 * math.cos(sy * 0.045)
        # Either underwater pebbles or shoreline rock clusters
        if rng.random() < 0.55:
            sx = cx + rng.uniform(-5.2, 5.2)
            bed_z = canyon_elevation(sx, sy)
            sc = rng.uniform(0.22, 0.65)
            sz = max(bed_z + 0.04, -0.32) if sy < 17.0 else bed_z + 0.05
        else:
            side = -1.0 if rng.random() < 0.5 else 1.0
            sx = cx + side * rng.uniform(3.4, 7.2)
            sz = max(-0.08, canyon_elevation(sx, sy) - 0.05)
            sc = rng.uniform(0.48, 1.35)

        me = cobble_protos[i % len(cobble_protos)]
        _link_obj(
            f"StreamCobble_{i:03d}", me, col, (sx, sy, sz),
            (rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), rng.uniform(0, math.tau)),
            (sc * rng.uniform(0.85, 1.2), sc * rng.uniform(0.85, 1.2), sc * rng.uniform(0.7, 1.05))
        )
        top_z = sz + 0.48 * sc
        if top_z > 0.03 and -5.0 < sy < 25.0:
            rock_tops.append((sx, sy, top_z, sc * 0.45))

    # 3. Large Mossy Basalt Boulders framing the waterfall plunge pool & closeup_02 foreground bank
    hero_boulders = [
        (-4.6, 22.8, 0.15, 1.85),
        (4.5, 22.4, 0.10, 1.75),
        (-3.2, 19.6, -0.05, 1.35),
        (3.8, 18.8, 0.02, 1.45),
        (-2.6, 15.8, -0.06, 1.15),
        (2.4, 16.4, -0.08, 0.98),
        (-4.4, 8.5, 0.08, 1.55),
        (4.8, 9.2, 0.12, 1.62),
    ]
    for idx, (bx, by, bz, bsc) in enumerate(hero_boulders):
        me = boulder_protos[idx % len(boulder_protos)]
        _link_obj(f"PlungeBoulder_{idx:02d}", me, col, (bx, by, bz),
                  (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), rng.uniform(0, math.tau)),
                  (bsc * 1.15, bsc * 0.95, bsc * 0.85))
        rock_tops.append((bx, by, bz + 0.46 * bsc, bsc * 0.55))

    # 4. Exposed Craggy Mountain Rock Outcrops scattered across the Right Hillside & Upper Ridges!
    for r_i in range(44):
        if r_i < 32:
            hx = rng.uniform(8.8, 20.5)
            hy = rng.uniform(3.2, 26.0)
        else:
            hx = rng.choice((-1.0, 1.0)) * rng.uniform(4.8, 11.5)
            hy = rng.uniform(25.5, 38.5)
        # Skip pavilion terrace & narrow staircase corridor
        if math.hypot(hx - 9.6, hy - 17.8) < 4.7:
            continue
        if 5.0 < hx < 11.0 and 5.2 < hy < 15.2 and abs(hx - (5.2 + (hy - 5.6) * 0.55)) < 1.7:
            continue
        hz = canyon_elevation(hx, hy) - rng.uniform(0.16, 0.38)
        hsc = rng.uniform(0.85, 2.05)
        me = boulder_protos[r_i % len(boulder_protos)]
        _link_obj(f"HillsideOutcrop_{r_i:02d}", me, col, (hx, hy, hz),
                  (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, math.tau)),
                  (hsc * 1.25, hsc * 0.95, hsc * rng.uniform(0.75, 1.15)))

    return rock_tops
