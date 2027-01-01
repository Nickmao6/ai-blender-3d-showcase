# -*- coding: utf-8 -*-
"""
Hero 6-Stage 24K Gold Dilution Refrigerator Quantum Core Pod (quantum_core.py)
Inspired by IBM Quantum System Two & Google Sycamore cryogenic engineering.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler
import tech_mats as tm


STAGE_SPECS = [
    # (name, z, radius, thickness, n_holes, hole_r_frac, hole_rad, n_struts, strut_r_frac)
    ("300K_TopFlange",   7.30, 1.98, 0.085, 24, 0.72, 0.072, 16, 0.88),
    ("50K_Plate",        6.08, 1.72, 0.072, 22, 0.70, 0.064, 14, 0.87),
    ("4K_Plate",         4.88, 1.48, 0.065, 20, 0.68, 0.056, 12, 0.86),
    ("Still_800mK",      3.78, 1.24, 0.058, 18, 0.66, 0.048, 10, 0.86),
    ("ColdPlate_100mK",  2.76, 0.99, 0.052, 16, 0.64, 0.042,  8, 0.85),
    ("Mixing_15mK",      1.86, 0.75, 0.048, 12, 0.60, 0.035,  6, 0.84),
]


def _build_cnc_cold_plate_mesh(name, radius, thickness, n_holes, hole_ring_r, hole_rad, mat_gold):
    """Build a CNC-milled circular OFHC gold-plated cold plate with real through-holes,
    stepped flange rim, and recessed weight-reduction pockets."""
    bm = bmesh.new()
    segs = n_holes * 6  # e.g. 144..72 segments for ultra-round rim
    r_center_bore = radius * 0.14
    r_inner_land = hole_ring_r - hole_rad * 1.65
    r_outer_land = hole_ring_r + hole_rad * 1.65
    r_pocket_in = r_outer_land + (radius - r_outer_land) * 0.12
    r_pocket_out = radius * 0.91
    r_rim_step = radius * 0.965

    zh = thickness * 0.5
    zl = -thickness * 0.5
    pocket_d = thickness * 0.24

    # 1. Build radial rings excluding the hole-band [r_inner_land .. r_outer_land]
    # Inner hub [r_center_bore -> r_inner_land]
    def add_annulus(r0, r1, z_top, z_bot):
        ring_t0, ring_t1, ring_b0, ring_b1 = [], [], [], []
        for s in range(segs):
            a = s * 2.0 * math.pi / segs
            ca, sa = math.cos(a), math.sin(a)
            ring_t0.append(bm.verts.new((r0 * ca, r0 * sa, z_top)))
            ring_t1.append(bm.verts.new((r1 * ca, r1 * sa, z_top)))
            ring_b0.append(bm.verts.new((r0 * ca, r0 * sa, z_bot)))
            ring_b1.append(bm.verts.new((r1 * ca, r1 * sa, z_bot)))
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ring_t0[s], ring_t1[s], ring_t1[sn], ring_t0[sn]))
            bm.faces.new((ring_b1[s], ring_b0[s], ring_b0[sn], ring_b1[sn]))
        return ring_t0, ring_t1, ring_b0, ring_b1

    def bridge_rings(ra, rb):
        for s in range(len(ra)):
            sn = (s + 1) % len(ra)
            bm.faces.new((ra[s], rb[s], rb[sn], ra[sn]))

    # Inner solid land
    it0, it1, ib0, ib1 = add_annulus(r_center_bore, r_inner_land, zh, zl)
    bridge_rings(ib0, it0)  # center bore wall

    # Outer CNC pocketed flange: [r_outer_land -> r_pocket_in -> r_pocket_out -> r_rim_step -> radius]
    ot0, ot1, ob0, ob1 = add_annulus(r_outer_land, r_pocket_in, zh, zl)
    pt0, pt1, pb0, pb1 = add_annulus(r_pocket_in, r_pocket_out, zh - pocket_d, zl + pocket_d * 0.6)
    rt0, rt1, rb0, rb1 = add_annulus(r_pocket_out, r_rim_step, zh, zl)
    ft0, ft1, fb0, fb1 = add_annulus(r_rim_step, radius, zh - thickness * 0.14, zl + thickness * 0.14)

    bridge_rings(ot1, pt0)
    bridge_rings(pb0, ob1)
    bridge_rings(pt1, rt0)
    bridge_rings(rb0, pb1)
    bridge_rings(rt1, ft0)
    bridge_rings(fb0, rb1)
    bridge_rings(ft1, fb1)  # outer rim wall

    # 2. Perforated hole band [r_inner_land -> r_outer_land]: n_holes sectors, 6 boundary segs per sector
    # Each sector spans 6 outer/inner segments -> 24 boundary vertices around a 24-gon circular bore!
    hole_segs = 24
    for h in range(n_holes):
        s_start = h * 6
        a_mid = (s_start + 3.0) * 2.0 * math.pi / segs
        hx = hole_ring_r * math.cos(a_mid)
        hy = hole_ring_r * math.sin(a_mid)

        # Build 24 perimeter verts matching inner(6), radial_hi(6), outer(6), radial_lo(6)
        perim_t, perim_b = [], []
        # Inner edge s_start .. s_start+6 (7 verts -> 6 edges)
        in_t = [it1[(s_start + k) % segs] for k in range(7)]
        in_b = [ib1[(s_start + k) % segs] for k in range(7)]
        out_t = [ot0[(s_start + k) % segs] for k in range(7)]
        out_b = [ob0[(s_start + k) % segs] for k in range(7)]

        # Create intermediate radial verts on radial_lo (s_start) and radial_hi (s_start+6)
        # Wait: adjacent sectors share radial ribs! Cache radial rib verts by sector index
        pass

    # Cleanest manifold perforated band: pre-create radial rib vertices for all n_holes boundaries
    rib_t, rib_b = {}, {}
    for h in range(n_holes):
        s_idx = (h * 6) % segs
        p_in = it1[s_idx].co
        p_out = ot0[s_idx].co
        rib_t[h] = [it1[s_idx]]
        rib_b[h] = [ib1[s_idx]]
        for step in range(1, 6):
            fac = step / 6.0
            vt = bm.verts.new((p_in.x + (p_out.x - p_in.x) * fac, p_in.y + (p_out.y - p_in.y) * fac, zh))
            vb = bm.verts.new((p_in.x + (p_out.x - p_in.x) * fac, p_in.y + (p_out.y - p_in.y) * fac, zl))
            rib_t[h].append(vt)
            rib_b[h].append(vb)
        rib_t[h].append(ot0[s_idx])
        rib_b[h].append(ob0[s_idx])

    for h in range(n_holes):
        hn = (h + 1) % n_holes
        s_start = h * 6
        a_mid = (s_start + 3.0) * 2.0 * math.pi / segs
        cx, cy = hole_ring_r * math.cos(a_mid), hole_ring_r * math.sin(a_mid)

        # Counterclockwise 24 perimeter verts on top & bottom
        loop_t, loop_b = [], []
        # Bottom edge of sector (inner radius, s_start -> s_start+6): 6 steps
        for k in range(6):
            loop_t.append(it1[(s_start + k) % segs])
            loop_b.append(ib1[(s_start + k) % segs])
        # Right radial rib (hn, inner -> outer): 6 steps
        for k in range(6):
            loop_t.append(rib_t[hn][k])
            loop_b.append(rib_b[hn][k])
        # Top edge of sector (outer radius, s_start+6 -> s_start): 6 steps
        for k in range(6, 0, -1):
            loop_t.append(ot0[(s_start + k) % segs])
            loop_b.append(ob0[(s_start + k) % segs])
        # Left radial rib (h, outer -> inner): 6 steps
        for k in range(6, 0, -1):
            loop_t.append(rib_t[h][k])
            loop_b.append(rib_b[h][k])

        # Create 24-vert circular hole aligned in angle to each perimeter vertex!
        bore_t, bore_b = [], []
        for vt in loop_t:
            ang = math.atan2(vt.co.y - cy, vt.co.x - cx)
            bx = cx + hole_rad * math.cos(ang)
            by = cy + hole_rad * math.sin(ang)
            bore_t.append(bm.verts.new((bx, by, zh)))
            bore_b.append(bm.verts.new((bx, by, zl)))

        for k in range(24):
            kn = (k + 1) % 24
            bm.faces.new((loop_t[k], loop_t[kn], bore_t[kn], bore_t[k]))
            bm.faces.new((bore_b[k], bore_b[kn], loop_b[kn], loop_b[k]))
            bm.faces.new((bore_t[k], bore_t[kn], bore_b[kn], bore_b[k]))

    return tm.finalize_mesh(bm, name, materials=[mat_gold], smooth=True, bevel_width=0.0028, bevel_segments=2)


def _make_sma_connector_mesh(mats):
    """Precision turned 24K gold SMA microwave connector + hex coupling nut (shared instance mesh)."""
    bm = bmesh.new()
    # Cylindrical gold barrel + grooved collar (total length ~0.046m)
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=18, radius1=0.0085, radius2=0.0085, depth=0.044)
    # Hex wrench nut in middle
    nut_verts = []
    for z_off in (-0.008, 0.008):
        ring = []
        for i in range(6):
            a = i * math.pi / 3.0
            ring.append(bm.verts.new((0.0125 * math.cos(a), 0.0125 * math.sin(a), z_off)))
        nut_verts.append(ring)
    for i in range(6):
        inext = (i + 1) % 6
        bm.faces.new((nut_verts[0][i], nut_verts[0][inext], nut_verts[1][inext], nut_verts[1][i]))
    bm.faces.new(nut_verts[1])
    bm.faces.new(list(reversed(nut_verts[0])))
    return tm.finalize_mesh(bm, "Mesh_Gold_SMA_Connector", materials=[mats['gold_sma']], smooth=True, bevel_width=0.0009, bevel_segments=2)


def _make_cryo_attenuator_mesh(mats):
    """Machined cryo-RF attenuator / HEMT low-noise amplifier module block with cooling fins."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.072, 0.046, 0.115), verts=bm.verts)
    for f in bm.faces:
        f.material_index = 0
    # Add 4 gold mounting flanges/fins
    for i in range(4):
        z_f = -0.036 + i * 0.024
        ret = bmesh.ops.create_cube(bm, size=1.0)
        fv = ret['verts']
        bmesh.ops.scale(bm, vec=(0.084, 0.054, 0.007), verts=fv)
        bmesh.ops.translate(bm, vec=(0.0, 0.0, z_f), verts=fv)
        for v in fv:
            for lf in v.link_faces:
                lf.material_index = 1
    return tm.finalize_mesh(
        bm,
        "Mesh_Cryo_RF_Module",
        materials=[mats['black_anodized'], mats['gold_sma']],
        smooth=True,
        bevel_width=0.0022,
        bevel_segments=2,
    )


def _make_hex_standoff_mesh(name, length, radius, mats):
    """Turned hex brass/gold standoff pillar with top & bottom machined flange collars."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=radius, radius2=radius, depth=length)
    for f in bm.faces:
        f.material_index = 0
    for sgn in (-1.0, 1.0):
        ret = bmesh.ops.create_cone(
            bm, cap_ends=True, cap_tris=False, segments=18,
            radius1=radius * 1.45, radius2=radius * 1.45, depth=0.034
        )
        cv = ret['verts']
        bmesh.ops.translate(bm, vec=(0.0, 0.0, sgn * (length * 0.5 - 0.017)), verts=cv)
        for v in cv:
            for lf in v.link_faces:
                lf.material_index = 1
    return tm.finalize_mesh(
        bm, name, materials=[mats['brass'], mats['gold_sma']], smooth=True, bevel_width=0.0018, bevel_segments=2
    )


def _make_flange_bolt_mesh(mats):
    """Machined 24K gold M8 socket-head cap bolt + washer collar for cold-plate rims."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.011, radius2=0.011, depth=0.005)
    ret = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0078, radius2=0.0078, depth=0.012)
    bmesh.ops.translate(bm, vec=(0.0, 0.0, 0.006), verts=ret['verts'])
    return tm.finalize_mesh(bm, "Mesh_Gold_Flange_CapBolt", materials=[mats['gold_sma']], smooth=True, bevel_width=0.0008)


def _make_cryo_circulator_bank_mesh(mats):
    """Triple-junction cryogenic microwave magnetic circulator/isolator bank with gold ports."""
    bm = bmesh.new()
    # Gold mounting bracket
    ret_b = bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.155, 0.036, 0.068), verts=ret_b['verts'])
    for f in bm.faces:
        f.material_index = 0
    # 3 cylindrical Cryoperm/anodized isolator pucks + 9 gold SMA micro-ports
    for k, xk in enumerate((-0.048, 0.0, 0.048)):
        ret_c = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=20, radius1=0.021, radius2=0.021, depth=0.028)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Euler((math.pi * 0.5, 0.0, 0.0)).to_matrix(), verts=ret_c['verts'])
        bmesh.ops.translate(bm, vec=(xk, 0.018, -0.004), verts=ret_c['verts'])
        for v in ret_c['verts']:
            for lf in v.link_faces:
                lf.material_index = 1
        for sgn in (-1.0, 1.0):
            ret_p = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.0055, radius2=0.0055, depth=0.022)
            bmesh.ops.translate(bm, vec=(xk, 0.018, sgn * 0.034), verts=ret_p['verts'])
            for v in ret_p['verts']:
                for lf in v.link_faces:
                    lf.material_index = 0
    return tm.finalize_mesh(
        bm, "Mesh_Cryo_Circulator_Bank", materials=[mats['gold_sma'], mats['black_anodized']], smooth=True, bevel_width=0.0014
    )


def build_quantum_core(mats):
    """Build the entire central 6-stage golden dilution refrigerator core pod + segmented AR quartz shield."""
    rng = random.Random(202604)
    col_core = tm.get_or_create_collection("01_Quantum_Dilution_Core")
    col_coax = tm.get_or_create_collection("01a_Microwave_Coax_Arrays", col_core)
    col_hw = tm.get_or_create_collection("01b_Cryo_Hardware_SMA", col_core)

    sma_mesh = _make_sma_connector_mesh(mats)
    rf_mod_mesh = _make_cryo_attenuator_mesh(mats)
    bolt_mesh = _make_flange_bolt_mesh(mats)
    circ_mesh = _make_cryo_circulator_bank_mesh(mats)

    # ------------------------------------------------------------------
    # 1. CENTRAL PULSE-TUBE CRYOCOOLER & VACUUM SUPPORT SPINE
    # ------------------------------------------------------------------
    spine_prof = [
        (0.0, 1.88), (0.09, 1.88), (0.09, 3.80), (0.125, 3.85),
        (0.125, 6.10), (0.175, 6.15), (0.175, 8.95), (0.34, 9.05), (0.34, 9.60), (0.0, 9.60)
    ]
    spine_me = tm.make_lathe_mesh(
        "Mesh_Central_Cryo_Spine", spine_prof, segments=48,
        mat_slots=[mats['gold_plate'], mats['titanium']],
        face_mat_fn=lambda idx, r, z: 1 if z > 7.35 else 0,
        bevel=0.003,
    )
    ob_spine = tm.spawn_instance("Cryo_Central_Spine", spine_me, col_core)
    tm.add_weighted_normal(ob_spine)

    # 3 Auxiliary Pulse-Tube Coldhead Cylinders from top dome (Z=9.2) down to 4K Plate (Z=4.88)
    pt_prof = [(0.0, 4.90), (0.085, 4.90), (0.085, 7.25), (0.115, 7.32), (0.115, 9.10), (0.0, 9.10)]
    pt_me = tm.make_lathe_mesh("Mesh_PulseTube_Cylinder", pt_prof, segments=36, mat_slots=[mats['gold_sma']], bevel=0.002)
    for k in range(3):
        ang = k * 2.0 * math.pi / 3.0 + 0.35
        tm.spawn_instance(f"PulseTube_Coldhead_{k}", pt_me, col_core, loc=(0.56 * math.cos(ang), 0.56 * math.sin(ang), 0.0))

    # Top Stainless/Titanium Vacuum Manifold Bell & Suspension Gantry Flange (Z=7.35 .. 10.6m)
    bell_prof = [
        (1.88, 7.34), (2.06, 7.34), (2.06, 7.52), (1.94, 7.58),
        (1.82, 8.35), (1.42, 9.15), (1.42, 10.50), (1.18, 10.50),
        (1.18, 9.05), (1.68, 8.28), (1.88, 7.50), (1.88, 7.34)
    ]
    bell_me = tm.make_lathe_mesh(
        "Mesh_Top_Vacuum_Bell", bell_prof, segments=72,
        mat_slots=[mats['titanium'], mats['gunmetal']],
        face_mat_fn=lambda idx, r, z: 1 if 8.0 < z < 9.2 else 0,
        bevel=0.004,
    )
    tm.spawn_instance("Top_Vacuum_Manifold_Bell", bell_me, col_core)

    # ------------------------------------------------------------------
    # 2. SIX 24K GOLD CNC COLD PLATES + STANDOFFS + HELICAL COILS
    # ------------------------------------------------------------------
    for idx, (st_name, z_p, rad, thk, n_holes, hr_frac, h_rad, n_struts, sr_frac) in enumerate(STAGE_SPECS):
        plate_me = _build_cnc_cold_plate_mesh(
            f"Mesh_ColdPlate_{st_name}", rad, thk, n_holes, rad * hr_frac, h_rad, mats['gold_plate']
        )
        ob_p = tm.spawn_instance(f"ColdPlate_{idx}_{st_name}", plate_me, col_core, loc=(0.0, 0.0, z_p))
        tm.add_weighted_normal(ob_p)

        # Perimeter M8 24K Gold Cap Bolts on upper & lower stepped rims for macro CNC realism
        n_bolts = n_holes * 2
        r_bolt = rad * 0.935
        for b_i in range(n_bolts):
            ba = b_i * 2.0 * math.pi / n_bolts
            bx, by = r_bolt * math.cos(ba), r_bolt * math.sin(ba)
            tm.spawn_instance(f"RimBolt_T_S{idx}_{b_i:02d}", bolt_mesh, col_hw, loc=(bx, by, z_p + thk * 0.5))
            if idx >= 2:
                tm.spawn_instance(
                    f"RimBolt_B_S{idx}_{b_i:02d}", bolt_mesh, col_hw,
                    loc=(bx, by, z_p - thk * 0.5), rot=(math.pi, 0.0, 0.0)
                )

        # Mount Cryo Microwave Circulator Banks beneath 4K, Still, 100mK & 15mK plates
        if idx >= 2:
            n_circ = 6 if idx < 5 else 4
            r_circ = rad * 0.50
            for c_k in range(n_circ):
                ca = c_k * 2.0 * math.pi / n_circ + 0.38
                tm.spawn_instance(
                    f"Cryo_Circulator_S{idx}_{c_k}",
                    circ_mesh,
                    col_hw,
                    loc=(r_circ * math.cos(ca), r_circ * math.sin(ca), z_p - thk * 0.5 - 0.042),
                    rot=(0.0, 0.0, ca + math.pi * 0.5),
                )

        # Inter-stage Hex Brass/Gold Standoff Struts & Helical Capillary Heat-Exchanger Coils
        if idx < len(STAGE_SPECS) - 1:
            next_spec = STAGE_SPECS[idx + 1]
            z_top = z_p - thk * 0.5
            z_bot = next_spec[1] + next_spec[3] * 0.5
            span = z_top - z_bot
            r_strut = min(rad * sr_frac, next_spec[2] * 0.91)
            strut_rad = 0.024 - idx * 0.0022
            st_me = _make_hex_standoff_mesh(f"Mesh_Standoff_S{idx}", span, strut_rad, mats)
            for s_i in range(n_struts):
                ang = s_i * 2.0 * math.pi / n_struts + idx * 0.19
                sx, sy = r_strut * math.cos(ang), r_strut * math.sin(ang)
                tm.spawn_instance(f"Standoff_S{idx}_{s_i:02d}", st_me, col_hw, loc=(sx, sy, 0.5 * (z_top + z_bot)))

            # 2 Helical OFHC Copper Capillary Cooling Coils per stage gap
            coil_splines = []
            for c_i in range(2):
                c_ang = c_i * math.pi + idx * 0.65
                cx = (r_strut * 0.52) * math.cos(c_ang)
                cy = (r_strut * 0.52) * math.sin(c_ang)
                helix_r = 0.078 - idx * 0.008
                turns = 6.5
                n_pts = 56
                pts = []
                for p_i in range(n_pts):
                    t = p_i / (n_pts - 1)
                    th = t * turns * 2.0 * math.pi
                    zz = z_top - t * span
                    # Taper ends straight into plates
                    env = min(1.0, t * 8.0, (1.0 - t) * 8.0)
                    pts.append((cx + helix_r * env * math.cos(th), cy + helix_r * env * math.sin(th), zz))
                coil_splines.append(pts)
            coil_me = tm.make_multi_spline_mesh(
                f"Mesh_Helical_Coils_S{idx}", coil_splines, 0.0068 - idx * 0.0005, mats['copper'], bevel_res=4, res_u=10
            )
            tm.spawn_instance(f"Helical_Capillary_Coils_S{idx}", coil_me, col_coax)

    # ------------------------------------------------------------------
    # 3. HUNDREDS OF 3D SEMI-RIGID COAXIAL WAVEGUIDES WITH S/U THERMAL LOOPS
    #    + GOLD SMA CONNECTORS & CRYO ATTENUATOR MODULES
    # ------------------------------------------------------------------
    tier_cable_counts = [84, 76, 68, 56, 48]  # 332 multi-bend 3D coaxial cables + bottom 40 QPU leads = 372!
    sma_idx = 0
    mod_idx = 0

    for idx in range(len(STAGE_SPECS) - 1):
        z_hi = STAGE_SPECS[idx][1] - STAGE_SPECS[idx][3] * 0.5
        z_lo = STAGE_SPECS[idx + 1][1] + STAGE_SPECS[idx + 1][3] * 0.5
        r_hi_base = STAGE_SPECS[idx][2] * 0.78
        r_lo_base = STAGE_SPECS[idx + 1][2] * 0.80
        n_cab = tier_cable_counts[idx]
        span = z_hi - z_lo

        splines_copper, splines_silver, splines_blue = [], [], []

        for c in range(n_cab):
            ring_layer = c % 3
            r_scale = 1.0 - ring_layer * 0.14
            ang0 = (c / n_cab) * 2.0 * math.pi + ring_layer * 0.07 + rng.uniform(-0.018, 0.018)
            # Graceful azimuthal S-twist + characteristic outward U-shaped thermal expansion loop!
            d_ang = 0.16 * (1 if c % 2 == 0 else -1) + rng.uniform(-0.04, 0.04)
            r0 = r_hi_base * r_scale
            r1 = r_lo_base * r_scale
            loop_amp = (0.095 + 0.035 * (c % 2)) * (1.0 - idx * 0.08)
            omega = 0.22 * (1 if (c // 2) % 2 == 0 else -1)

            p0 = (r0 * math.cos(ang0), r0 * math.sin(ang0), z_hi + 0.005)
            p1 = (r0 * math.cos(ang0), r0 * math.sin(ang0), z_hi - span * 0.13)
            # Outward & tangential U/omega thermal relief loop in mid-gap
            rm2 = (0.72 * r0 + 0.28 * r1) + loop_amp
            a2 = ang0 + d_ang * 0.30 + omega
            p2 = (rm2 * math.cos(a2), rm2 * math.sin(a2), z_hi - span * 0.34)

            rm3 = (0.50 * r0 + 0.50 * r1) + loop_amp * 1.25
            a3 = ang0 + d_ang * 0.55
            p3 = (rm3 * math.cos(a3), rm3 * math.sin(a3), z_hi - span * 0.53)

            rm4 = (0.28 * r0 + 0.72 * r1) + loop_amp * 0.85
            a4 = ang0 + d_ang * 0.82 - omega * 0.7
            p4 = (rm4 * math.cos(a4), rm4 * math.sin(a4), z_hi - span * 0.73)

            a5 = ang0 + d_ang
            p5 = (r1 * math.cos(a5), r1 * math.sin(a5), z_lo + span * 0.12)
            p6 = (r1 * math.cos(a5), r1 * math.sin(a5), z_lo - 0.005)

            pts = [p0, p1, p2, p3, p4, p5, p6]
            bucket = c % 5
            if bucket in (0, 1):
                splines_copper.append(pts)
            elif bucket in (2, 3):
                splines_silver.append(pts)
            else:
                splines_blue.append(pts)

            # Spawn precision Gold SMA connectors at outer visible ring terminations
            if ring_layer in (0, 1) and (c % 2 == 0):
                tm.spawn_instance(f"SMA_Top_T{idx}_{sma_idx:03d}", sma_mesh, col_hw, loc=(p0[0], p0[1], z_hi - 0.018))
                tm.spawn_instance(f"SMA_Bot_T{idx}_{sma_idx:03d}", sma_mesh, col_hw, loc=(p6[0], p6[1], z_lo + 0.018))
                sma_idx += 1

            # Spawn Cryo RF Attenuator / Amplifier blocks along middle ring
            if ring_layer == 0 and (c % 5 == 0):
                tm.spawn_instance(
                    f"Cryo_RF_Block_T{idx}_{mod_idx:03d}",
                    rf_mod_mesh,
                    col_hw,
                    loc=(p1[0], p1[1], z_hi - 0.085),
                    rot=(0.0, 0.0, ang0 + math.pi * 0.5),
                )
                mod_idx += 1

        c_rad = 0.0044 - idx * 0.00025
        for tag, sp_list, m_use in (
            ("Copper", splines_copper, mats['copper']),
            ("SilverCuNi", splines_silver, mats['coax_silver']),
            ("CryoBlue", splines_blue, mats['coax_blue']),
        ):
            if sp_list:
                cme = tm.make_multi_spline_mesh(f"Mesh_Coax_T{idx}_{tag}", sp_list, c_rad, m_use, bevel_res=3, res_u=11)
                tm.spawn_instance(f"Coax_Array_T{idx}_{tag}", cme, col_coax)

    # ------------------------------------------------------------------
    # 4. BOTTOM 15mK SAPPHIRE QPU SHOWCASE MODULE & CUTAWAY SHIELD CALIPERS
    #    Multi-plane open-architecture Sapphire Quantum Processor head so the
    #    glowing blue sapphire qubit lattice & 24K gold interconnects shine in 3/4 view!
    # ------------------------------------------------------------------
    z_mix = STAGE_SPECS[-1][1]  # 1.86m
    # Upper 15mK Gold Coldfinger + Radial 64-Port SMPM Distribution Ring at Z=1.56m
    qpu_ped_prof = [
        (0.0, 1.15), (0.40, 1.15), (0.44, 1.19), (0.44, 1.25),
        (0.24, 1.29), (0.16, 1.52), (0.45, 1.54), (0.45, 1.59),
        (0.18, 1.62), (0.18, 1.76), (0.34, 1.81), (0.34, 1.84), (0.0, 1.84)
    ]
    ped_me = tm.make_lathe_mesh("Mesh_QPU_Gold_Coldfinger", qpu_ped_prof, segments=64, mat_slots=[mats['gold_plate']], bevel=0.0025)
    ob_cf = tm.spawn_instance("QPU_Gold_Coldfinger", ped_me, col_core)
    tm.add_weighted_normal(ob_cf)

    # 32 Miniature Gold SMPM Connectors around the Z=1.56m Distribution Flange
    for k in range(32):
        ang = k * 2.0 * math.pi / 32.0
        tm.spawn_instance(
            f"SMPM_Dist_Ring_{k:02d}", sma_mesh, col_hw,
            loc=(0.41 * math.cos(ang), 0.41 * math.sin(ang), 1.565),
            scale=(0.75, 0.75, 0.75),
        )

    # Octagonal 24K Gold QPU Master Wafer Chuck + Glowing 160mm Horizontal Sapphire Wafer at Z=1.22m
    bm_qpu = bmesh.new()
    bmesh.ops.create_cone(bm_qpu, cap_ends=True, cap_tris=False, segments=8, radius1=0.41, radius2=0.43, depth=0.052)
    for f in bm_qpu.faces:
        f.material_index = 0
    # Horizontal Master Sapphire QPU Die exposed on top, bevel & bottom
    ret_w = bmesh.ops.create_cone(bm_qpu, cap_ends=True, cap_tris=False, segments=48, radius1=0.33, radius2=0.31, depth=0.066)
    for v in ret_w['verts']:
        for lf in v.link_faces:
            lf.material_index = 1
    # 8 Gold Precision Retention Clamps around Sapphire Wafer Perimeter
    for c_i in range(8):
        ca = c_i * math.pi * 0.25 + math.pi * 0.125
        ret_cl = bmesh.ops.create_cube(bm_qpu, size=1.0)
        bmesh.ops.scale(bm_qpu, vec=(0.065, 0.032, 0.076), verts=ret_cl['verts'])
        bmesh.ops.rotate(bm_qpu, cent=(0, 0, 0), matrix=Euler((0, 0, ca)).to_matrix(), verts=ret_cl['verts'])
        bmesh.ops.translate(bm_qpu, vec=(0.34 * math.cos(ca), 0.34 * math.sin(ca), 0.0), verts=ret_cl['verts'])
        for v in ret_cl['verts']:
            for lf in v.link_faces:
                lf.material_index = 0
    qpu_me = tm.finalize_mesh(bm_qpu, "Mesh_Sapphire_QPU_Package", materials=[mats['gold_sma'], mats['sapphire_qpu']], bevel_width=0.002)
    tm.spawn_instance("Sapphire_QPU_Processor_Head", qpu_me, col_core, loc=(0.0, 0.0, 1.21))

    # 6 Angled Sapphire Quantum Co-Processor / Photonic Interconnect Cards
    # Built flat in local XY (so 2D TexBrick generates razor-sharp qubit grid across the die!)
    # and tilted outward by +62 deg so local +Z points radially outward/slightly downward (zero ceiling glare!)
    bm_card = bmesh.new()
    # Gold CNC carrier frame (0.185m x 0.165m in XY, 0.018m thick in Z)
    ret_cf = bmesh.ops.create_cube(bm_card, size=1.0)
    bmesh.ops.scale(bm_card, vec=(0.185, 0.165, 0.018), verts=ret_cf['verts'])
    for f in bm_card.faces:
        f.material_index = 0
    # Embedded Royal-Blue Sapphire QPU Crystal Chip on outer (+Z) showcase face
    ret_sd = bmesh.ops.create_cube(bm_card, size=1.0)
    bmesh.ops.scale(bm_card, vec=(0.148, 0.130, 0.016), verts=ret_sd['verts'])
    bmesh.ops.translate(bm_card, vec=(0.0, 0.0, 0.006), verts=ret_sd['verts'])
    for v in ret_sd['verts']:
        for lf in v.link_faces:
            lf.material_index = 1
    # 4 Gold SMPM coaxial header pins along top edge of card (-X in local XY -> top when tilted +Y)
    for py in (-0.052, -0.017, 0.017, 0.052):
        ret_pin = bmesh.ops.create_cone(bm_card, cap_ends=True, cap_tris=False, segments=12, radius1=0.006, radius2=0.006, depth=0.024)
        bmesh.ops.rotate(bm_card, cent=(0, 0, 0), matrix=Euler((0.0, math.pi * 0.5, 0.0)).to_matrix(), verts=ret_pin['verts'])
        bmesh.ops.translate(bm_card, vec=(-0.102, py, 0.004), verts=ret_pin['verts'])
        for v in ret_pin['verts']:
            for lf in v.link_faces:
                lf.material_index = 0
    card_me = tm.finalize_mesh(
        bm_card, "Mesh_Sapphire_QPU_Facet_Card",
        materials=[mats['gold_sma'], mats['sapphire_qpu']],
        bevel_width=0.0018,
    )
    for f_i in range(6):
        ang = math.radians(f_i * 60.0 + 30.0)  # 30, 90, 150, 210, 270 (-90 front!), 330 (-30 right-front!)
        # Rotate +72 deg around local Y so +Z face points radially outward (+X) & slightly downward (zero overhead reflection!)
        tm.spawn_instance(
            f"Sapphire_QPU_Facet_Card_{f_i}",
            card_me,
            col_core,
            loc=(0.29 * math.cos(ang), 0.29 * math.sin(ang), 1.355),
            rot=(0.0, math.radians(72.0), ang),
        )

    # 64 High-Density QPU Microwave Feedlines with graceful U-loops from 15mK Plate (1.84m) -> QPU Stage (1.24m)
    qpu_leads_gold, qpu_leads_copper = [], []
    for k in range(64):
        a = k * 2.0 * math.pi / 64.0
        r_top = 0.62 if k % 2 == 0 else 0.50
        r_mid = r_top + 0.095
        r_bot = 0.38 if k % 2 == 0 else 0.31
        a_mid = a + (0.16 if k % 2 == 0 else -0.16)
        pts = [
            (r_top * math.cos(a), r_top * math.sin(a), 1.84),
            (r_top * math.cos(a), r_top * math.sin(a), 1.70),
            (r_mid * math.cos(a_mid), r_mid * math.sin(a_mid), 1.54),
            ((r_bot + 0.06) * math.cos(a), (r_bot + 0.06) * math.sin(a), 1.38),
            (r_bot * math.cos(a), r_bot * math.sin(a), 1.24),
        ]
        if k % 3 == 0:
            qpu_leads_copper.append(pts)
        else:
            qpu_leads_gold.append(pts)
        if k % 2 == 0:
            tm.spawn_instance(f"SMA_QPU_{k:02d}", sma_mesh, col_hw, loc=(r_top * math.cos(a), r_top * math.sin(a), 1.81))
    qpu_lead_g_me = tm.make_multi_spline_mesh("Mesh_QPU_Coax_Leads_Gold", qpu_leads_gold, 0.0036, mats['gold_sma'], bevel_res=3, res_u=11)
    qpu_lead_c_me = tm.make_multi_spline_mesh("Mesh_QPU_Coax_Leads_Copper", qpu_leads_copper, 0.0036, mats['copper'], bevel_res=3, res_u=11)
    tm.spawn_instance("QPU_Coax_Lead_Bundle_Gold", qpu_lead_g_me, col_coax)
    tm.spawn_instance("QPU_Coax_Lead_Bundle_Copper", qpu_lead_c_me, col_coax)

    # Open-Window Superconducting Magnetic Shield Frame around QPU (Z=0.98 .. 1.80m)
    # Wide unobstructed front showcase window (-142° .. -38°) so 100% of Sapphire QPU sparkles in hero & closeup!
    bm_sh = bmesh.new()
    for rz in (1.00, 1.79):
        t_out, t_in, b_out, b_in = [], [], [], []
        # Leave front showcase arc open on lower/upper caliper ring? Keep full sleek bottom base ring at Z=1.00
        for s in range(32):
            ang = s * 2.0 * math.pi / 32.0
            ca, sa = math.cos(ang), math.sin(ang)
            t_out.append(bm_sh.verts.new((0.62 * ca, 0.62 * sa, rz + 0.022)))
            b_out.append(bm_sh.verts.new((0.62 * ca, 0.62 * sa, rz - 0.022)))
            t_in.append(bm_sh.verts.new((0.55 * ca, 0.55 * sa, rz + 0.022)))
            b_in.append(bm_sh.verts.new((0.55 * ca, 0.55 * sa, rz - 0.022)))
        for s in range(32):
            sn = (s + 1) % 32
            bm_sh.faces.new((b_out[s], b_out[sn], t_out[sn], t_out[s]))
            bm_sh.faces.new((t_in[s], t_in[sn], b_in[sn], b_in[s]))
            bm_sh.faces.new((t_out[s], t_out[sn], t_in[sn], t_in[s]))
            bm_sh.faces.new((b_in[s], b_in[sn], b_out[sn], b_out[s]))
    for deg_p in (36.0, 144.0, 214.0, 326.0):  # leaves full 112-deg wide front window (214°..326°) completely clear!
        ang = math.radians(deg_p)
        ret = bmesh.ops.create_cube(bm_sh, size=1.0)
        pv = ret['verts']
        bmesh.ops.scale(bm_sh, vec=(0.042, 0.064, 0.79), verts=pv)
        bmesh.ops.rotate(bm_sh, cent=(0, 0, 0), matrix=Euler((0, 0, ang)).to_matrix(), verts=pv)
        bmesh.ops.translate(bm_sh, vec=(0.585 * math.cos(ang), 0.585 * math.sin(ang), 1.395), verts=pv)
    sh_me = tm.finalize_mesh(bm_sh, "Mesh_QPU_Magnetic_Shield_Cage", materials=[mats['titanium']], bevel_width=0.0025)
    tm.spawn_instance("QPU_Magnetic_Shield_Cage", sh_me, col_core)

    # ------------------------------------------------------------------
    # 5. SEGMENTED HALF-OPEN THIN-FILM AR QUARTZ VACUUM ENCLOSURE
    #    Curved precision panels leave the front showcase aperture unobstructed
    #    while flanking & framing the golden core with 420nm violet-cyan AR reflections!
    # ------------------------------------------------------------------
    col_glass = tm.get_or_create_collection("01c_Quartz_Vacuum_Shield", col_core)
    r_glass = 2.34
    # Three curved quartz arc panels placed on flanks & rear (leaving camera front -Y sector wide open!)
    # Camera views are around -Y / +X-Y, i.e., angles ~235°..315° (-125°..-45°).
    # Place curved glass panels at: Left-Front/Side (155°..222°), Rear (50°..135°), Right-Side (-32°..35°)
    arc_spans_deg = [(152.0, 220.0), (52.0, 132.0), (-30.0, 36.0)]
    z_tiers = [(0.82, 4.05), (4.22, 7.28)]

    for t_i, (z0, z1) in enumerate(z_tiers):
        for a_i, (deg0, deg1) in enumerate(arc_spans_deg):
            bm_g = bmesh.new()
            arc_segs = 32
            thk_g = 0.018
            vo_b, vo_t, vi_b, vi_t = [], [], [], []
            for s in range(arc_segs + 1):
                ang = math.radians(deg0 + (deg1 - deg0) * (s / arc_segs))
                ca, sa = math.cos(ang), math.sin(ang)
                vo_b.append(bm_g.verts.new(((r_glass + thk_g) * ca, (r_glass + thk_g) * sa, z0)))
                vo_t.append(bm_g.verts.new(((r_glass + thk_g) * ca, (r_glass + thk_g) * sa, z1)))
                vi_b.append(bm_g.verts.new((r_glass * ca, r_glass * sa, z0)))
                vi_t.append(bm_g.verts.new((r_glass * ca, r_glass * sa, z1)))
            for s in range(arc_segs):
                bm_g.faces.new((vo_b[s], vo_b[s + 1], vo_t[s + 1], vo_t[s]))
                bm_g.faces.new((vi_t[s], vi_t[s + 1], vi_b[s + 1], vi_b[s]))
                bm_g.faces.new((vo_t[s], vo_t[s + 1], vi_t[s + 1], vi_t[s]))
                bm_g.faces.new((vi_b[s], vi_b[s + 1], vo_b[s + 1], vo_b[s]))
            bm_g.faces.new((vi_b[0], vo_b[0], vo_t[0], vi_t[0]))
            bm_g.faces.new((vo_b[-1], vi_b[-1], vi_t[-1], vo_t[-1]))
            g_me = tm.finalize_mesh(bm_g, f"Mesh_Quartz_Arc_T{t_i}_A{a_i}", materials=[mats['quartz_shield']], bevel_width=0.002)
            tm.spawn_instance(f"Quartz_Vacuum_Panel_T{t_i}_A{a_i}", g_me, col_glass, cast_shadow=False)

    # Titanium Elevator Hoist Rings at Z=0.80, Z=4.13 (split), Z=7.30 + 3 Vertical Guide Columns
    for r_idx, rz in enumerate((0.80, 4.13, 7.32)):
        bm_r = bmesh.new()
        segs_r = 96
        # For middle & bottom ring, leave front inspection cutaway (-118° .. -52°) open on middle ring?
        # Full sleek thin titanium hoist ring at Z=0.80 & Z=7.32, and retracted upper hoist ring at Z=4.13 with front gap
        if r_idx == 1:
            d0, d1 = -48.0, 232.0  # open front showcase sector (-128° .. -48°)!
            n_s = 80
            pts_ang = [math.radians(d0 + (d1 - d0) * (i / n_s)) for i in range(n_s + 1)]
            cyclic = False
        else:
            n_s = 96
            pts_ang = [i * 2.0 * math.pi / n_s for i in range(n_s)]
            cyclic = True

        ro, ri, hz = 2.41, 2.31, 0.036
        to, bo, ti, bi = [], [], [], []
        for ang in pts_ang:
            ca, sa = math.cos(ang), math.sin(ang)
            to.append(bm_r.verts.new((ro * ca, ro * sa, rz + hz)))
            bo.append(bm_r.verts.new((ro * ca, ro * sa, rz - hz)))
            ti.append(bm_r.verts.new((ri * ca, ri * sa, rz + hz)))
            bi.append(bm_r.verts.new((ri * ca, ri * sa, rz - hz)))
        cnt = len(pts_ang) - (0 if cyclic else 1)
        for s in range(cnt):
            sn = (s + 1) % len(pts_ang)
            bm_r.faces.new((bo[s], bo[sn], to[sn], to[s]))
            bm_r.faces.new((ti[s], ti[sn], bi[sn], bi[s]))
            bm_r.faces.new((to[s], to[sn], ti[sn], ti[s]))
            bm_r.faces.new((bi[s], bi[sn], bo[sn], bo[s]))
        if not cyclic:
            bm_r.faces.new((bi[0], bo[0], to[0], ti[0]))
            bm_r.faces.new((bo[-1], bi[-1], ti[-1], to[-1]))
        rme = tm.finalize_mesh(bm_r, f"Mesh_Shield_Hoist_Ring_{r_idx}", materials=[mats['titanium']], bevel_width=0.003)
        tm.spawn_instance(f"Shield_Hoist_Ring_{r_idx}", rme, col_glass)

    # 3 Precision Vertical Linear-Rail Hoist Columns at panel junctions (38°, 142°, 224°)
    bm_rail = bmesh.new()
    bmesh.ops.create_cube(bm_rail, size=1.0)
    bmesh.ops.scale(bm_rail, vec=(0.065, 0.085, 6.60), verts=bm_rail.verts)
    rail_me = tm.finalize_mesh(bm_rail, "Mesh_Shield_Linear_Rail", materials=[mats['titanium']], bevel_width=0.004)
    for k, deg in enumerate((38.0, 142.0, 224.0)):
        ang = math.radians(deg)
        tm.spawn_instance(
            f"Shield_Hoist_Rail_{k}",
            rail_me,
            col_glass,
            loc=(2.38 * math.cos(ang), 2.38 * math.sin(ang), 4.06),
            rot=(0.0, 0.0, ang),
        )

    return col_core
