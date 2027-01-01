# -*- coding: utf-8 -*-
"""
Procedural PBR Material Library & Hard-Surface BMesh Helpers for Blender 4.5 LTS.
Scene: 04_量子超算核心舱 (Quantum Supercomputing Core Pod)
"""
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler


# ==============================================================================
# COLLECTION & OBJECT INSTANCING HELPERS
# ==============================================================================

def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def spawn_instance(name, mesh_data, col, loc=(0.0, 0.0, 0.0), rot=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), cast_shadow=True):
    ob = bpy.data.objects.new(name, mesh_data)
    ob.location = Vector(loc)
    ob.rotation_euler = Euler(rot, 'XYZ')
    ob.scale = Vector(scale)
    if not cast_shadow:
        ob.visible_shadow = False
    col.objects.link(ob)
    return ob


def finalize_mesh(bm, mesh_name, materials=None, smooth=True, bevel_width=0.0, bevel_segments=2, weighted_normal=False):
    """Convert BMesh into a clean Mesh datablock with optional baked BMesh bevel."""
    if bevel_width > 0.0:
        # Select sharp-ish edges (> 28 deg) so flat rings don't get over-beveled
        sharp_edges = []
        for e in bm.edges:
            if len(e.link_faces) == 2:
                ang = e.calc_face_angle(0.0)
                if ang > math.radians(26.0):
                    sharp_edges.append(e)
            elif len(e.link_faces) == 1:
                sharp_edges.append(e)
        if sharp_edges:
            bmesh.ops.bevel(
                bm,
                geom=sharp_edges,
                offset=bevel_width,
                offset_type='OFFSET',
                segments=bevel_segments,
                profile=0.68,
                clamp_overlap=True,
            )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(mesh_name)
    bm.to_mesh(me)
    bm.free()

    if smooth:
        for p in me.polygons:
            p.use_smooth = True

    if materials:
        for mat in materials:
            me.materials.append(mat)

    me.update()
    return me


def add_weighted_normal(obj):
    """Attach WeightedNormal modifier in Blender 4.5 for dead-flat CNC surfaces."""
    mod = obj.modifiers.new(name="WeightedNormal", type='WEIGHTED_NORMAL')
    mod.weight = 50
    mod.keep_sharp = True
    return mod


# ==============================================================================
# HARD-SURFACE BMESH PRIMITIVE BUILDERS
# ==============================================================================

def make_hex_nut_mesh(name, radius, height, hole_radius=0.0, mat=None, bevel=0.0012):
    """Precision 6-sided machined nut/collar with inner bore."""
    bm = bmesh.new()
    segs = 6
    if hole_radius <= 0.0001:
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=height)
    else:
        verts_top_out, verts_top_in = [], []
        verts_bot_out, verts_bot_in = [], []
        z_hi, z_lo = height * 0.5, -height * 0.5
        for i in range(segs):
            ang = i * (2.0 * math.pi / segs)
            ca, sa = math.cos(ang), math.sin(ang)
            verts_top_out.append(bm.verts.new((radius * ca, radius * sa, z_hi)))
            verts_bot_out.append(bm.verts.new((radius * ca, radius * sa, z_lo)))
        inner_segs = 12
        # Use matching 12-seg outer/inner for clean quad bridge: hex outer has midpoints
        bm.clear()
        pts_out = []
        for i in range(6):
            a0 = i * math.pi / 3.0
            a1 = (i + 1) * math.pi / 3.0
            p0 = Vector((radius * math.cos(a0), radius * math.sin(a0), 0.0))
            p1 = Vector((radius * math.cos(a1), radius * math.sin(a1), 0.0))
            pts_out.append(p0)
            pts_out.append((p0 + p1) * 0.5)
        n = len(pts_out)  # 12
        top_o, bot_o, top_i, bot_i = [], [], [], []
        for k, po in enumerate(pts_out):
            ang = math.atan2(po.y, po.x)
            pi = Vector((hole_radius * math.cos(ang), hole_radius * math.sin(ang), 0.0))
            top_o.append(bm.verts.new((po.x, po.y, z_hi)))
            bot_o.append(bm.verts.new((po.x, po.y, z_lo)))
            top_i.append(bm.verts.new((pi.x, pi.y, z_hi)))
            bot_i.append(bm.verts.new((pi.x, pi.y, z_lo)))
        for k in range(n):
            kn = (k + 1) % n
            bm.faces.new((bot_o[k], bot_o[kn], top_o[kn], top_o[k]))
            bm.faces.new((top_i[k], top_i[kn], bot_i[kn], bot_i[k]))
            bm.faces.new((top_o[k], top_o[kn], top_i[kn], top_i[k]))
            bm.faces.new((bot_i[k], bot_i[kn], bot_o[kn], bot_o[k]))

    return finalize_mesh(bm, name, materials=[mat] if mat else None, smooth=True, bevel_width=bevel, bevel_segments=2)


def make_lathe_mesh(name, profile_rz, segments=48, mat_slots=None, face_mat_fn=None, smooth=True, bevel=0.0):
    """Build an axially symmetric closed mesh from a list of (r, z) profile coordinates."""
    bm = bmesh.new()
    rings = []
    m = len(profile_rz)
    for r, z in profile_rz:
        if r <= 1e-6:
            v = bm.verts.new((0.0, 0.0, z))
            rings.append([v])
        else:
            ring = []
            for s in range(segments):
                ang = s * (2.0 * math.pi / segments)
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring)

    for idx in range(m - 1):
        r0 = rings[idx]
        r1 = rings[idx + 1]
        z_mid = 0.5 * (profile_rz[idx][1] + profile_rz[idx + 1][1])
        r_mid = 0.5 * (profile_rz[idx][0] + profile_rz[idx + 1][0])
        mat_idx = face_mat_fn(idx, r_mid, z_mid) if face_mat_fn else 0
        if len(r0) == 1 and len(r1) > 1:
            vc = r0[0]
            for s in range(segments):
                sn = (s + 1) % segments
                f = bm.faces.new((vc, r1[sn], r1[s]))
                f.material_index = mat_idx
        elif len(r0) > 1 and len(r1) == 1:
            vc = r1[0]
            for s in range(segments):
                sn = (s + 1) % segments
                f = bm.faces.new((r0[s], r0[sn], vc))
                f.material_index = mat_idx
        elif len(r0) > 1 and len(r1) > 1:
            for s in range(segments):
                sn = (s + 1) % segments
                f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
                f.material_index = mat_idx

    return finalize_mesh(bm, name, materials=mat_slots, smooth=smooth, bevel_width=bevel, bevel_segments=2)


def make_curve_tube_object(name, points, radius, col, mat, bevel_res=3, res_u=14, cyclic=False, cast_shadow=True):
    """Create a 3D smooth NURBS/Bezier Curve and convert to clean Mesh so evaluate_scene_stats counts triangles."""
    cu = bpy.data.curves.new(name + "_cu", 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = bevel_res
    cu.use_fill_caps = not cyclic

    sp = cu.splines.new('NURBS')
    sp.points.add(len(points) - 1)
    for i, pt in enumerate(points):
        sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
    sp.use_endpoint_u = not cyclic
    sp.use_cyclic_u = cyclic
    sp.order_u = min(4, len(points))
    sp.resolution_u = res_u

    temp_ob = bpy.data.objects.new(name + "_tmp", cu)
    bpy.context.scene.collection.objects.link(temp_ob)
    dg = bpy.context.evaluated_depsgraph_get()
    eval_ob = temp_ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(eval_ob)
    me.name = name + "_me"
    for p in me.polygons:
        p.use_smooth = True
    if mat:
        me.materials.append(mat)

    bpy.context.scene.collection.objects.unlink(temp_ob)
    bpy.data.objects.remove(temp_ob)
    bpy.data.curves.remove(cu)

    ob = bpy.data.objects.new(name, me)
    if not cast_shadow:
        ob.visible_shadow = False
    col.objects.link(ob)
    return ob


def make_multi_spline_mesh(name, splines_list, radii_list, mats_list, bevel_res=3, res_u=12):
    """Batch-build many 3D spline tubes into a single Mesh datablock (super fast & clean!).
    splines_list: list of point-lists; radii_list: float or list; mats_list: single mat or list of mats + indices.
    """
    # Group by (radius, mat_idx) into Curve objects and convert once per group, then join via BMesh!
    bm_all = bmesh.new()
    unique_mats = mats_list if isinstance(mats_list, list) else [mats_list]

    # Bucket splines by (round(radius,5), mat_index)
    buckets = {}
    for idx, pts in enumerate(splines_list):
        r = radii_list[idx] if isinstance(radii_list, list) else radii_list
        m_idx = idx % len(unique_mats) if isinstance(mats_list, list) and len(unique_mats) > 1 else 0
        key = (round(r, 6), m_idx)
        buckets.setdefault(key, []).append(pts)

    dg = None
    temp_objs = []
    temp_curves = []
    for (r, m_idx), group_pts in buckets.items():
        cu = bpy.data.curves.new(f"{name}_b_{m_idx}", 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = r
        cu.bevel_resolution = bevel_res
        cu.use_fill_caps = True
        for pts in group_pts:
            sp = cu.splines.new('NURBS')
            sp.points.add(len(pts) - 1)
            for i, pt in enumerate(pts):
                sp.points[i].co = (pt[0], pt[1], pt[2], 1.0)
            sp.use_endpoint_u = True
            sp.order_u = min(4, len(pts))
            sp.resolution_u = res_u
        tob = bpy.data.objects.new(f"{name}_tob_{m_idx}", cu)
        bpy.context.scene.collection.objects.link(tob)
        temp_objs.append((tob, m_idx))
        temp_curves.append(cu)

    dg = bpy.context.evaluated_depsgraph_get()
    for tob, m_idx in temp_objs:
        eob = tob.evaluated_get(dg)
        tme = bpy.data.meshes.new_from_object(eob)
        bm_part = bmesh.new()
        bm_part.from_mesh(tme)
        for f in bm_part.faces:
            f.material_index = m_idx
            f.smooth = True
        bm_tmp_me = bpy.data.meshes.new("_tmp_part")
        bm_part.to_mesh(bm_tmp_me)
        bm_part.free()
        bm_all.from_mesh(bm_tmp_me)
        bpy.data.meshes.remove(bm_tmp_me)
        bpy.data.meshes.remove(tme)
        bpy.context.scene.collection.objects.unlink(tob)
        bpy.data.objects.remove(tob)

    for cu in temp_curves:
        bpy.data.curves.remove(cu)

    me = bpy.data.meshes.new(name)
    bm_all.to_mesh(me)
    bm_all.free()
    for p in me.polygons:
        p.use_smooth = True
    for mat in unique_mats:
        me.materials.append(mat)
    me.update()
    return me


# ==============================================================================
# PROCEDURAL SHADER GRAPH HELPERS (BLENDER 4.5 SAFE)
# ==============================================================================

def _new_mat(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (250, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def _set_bsdf(bsdf, **kwargs):
    for k, v in kwargs.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
        else:
            raise KeyError(f"Principled BSDF missing socket '{k}' in Blender {bpy.app.version_string}")


def build_material_library():
    """Construct complete procedural PBR material dictionary for 04_量子超算核心舱."""
    mats = {}

    # ------------------------------------------------------------------
    # 1. HERO 24K GOLD-PLATED OFHC COPPER (Machined Cold Plates)
    #    Radial circular lathe anisotropy + CNC micro-groove roughness
    #    Zero white dielectric clearcoat so specular highlights stay pure 24K gold!
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_24K_Gold_Machined")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Base Color': (1.00, 0.68, 0.17, 1.0),
            'Metallic': 1.0,
            'Roughness': 0.105,
            'Anisotropic': 0.56,
            'Coat Weight': 0.0,
        }
    )
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])

    # Radial distance r = sqrt(x^2 + y^2)
    mx2 = nt.nodes.new('ShaderNodeMath')
    mx2.operation = 'POWER'
    mx2.inputs[1].default_value = 2.0
    nt.links.new(sep.outputs['X'], mx2.inputs[0])

    my2 = nt.nodes.new('ShaderNodeMath')
    my2.operation = 'POWER'
    my2.inputs[1].default_value = 2.0
    nt.links.new(sep.outputs['Y'], my2.inputs[0])

    msum = nt.nodes.new('ShaderNodeMath')
    msum.operation = 'ADD'
    nt.links.new(mx2.outputs['Value'], msum.inputs[0])
    nt.links.new(my2.outputs['Value'], msum.inputs[1])

    mr = nt.nodes.new('ShaderNodeMath')
    mr.operation = 'SQRT'
    nt.links.new(msum.outputs['Value'], mr.inputs[0])

    # Circular angle atan2(y, x) / (2*pi) + 0.5 -> Anisotropic Rotation
    matan = nt.nodes.new('ShaderNodeMath')
    matan.operation = 'ARCTAN2'
    nt.links.new(sep.outputs['Y'], matan.inputs[0])
    nt.links.new(sep.outputs['X'], matan.inputs[1])

    mdiv = nt.nodes.new('ShaderNodeMath')
    mdiv.operation = 'DIVIDE'
    mdiv.inputs[1].default_value = 2.0 * math.pi
    nt.links.new(matan.outputs['Value'], mdiv.inputs[0])

    madd = nt.nodes.new('ShaderNodeMath')
    madd.operation = 'ADD'
    madd.inputs[1].default_value = 0.5
    nt.links.new(mdiv.outputs['Value'], madd.inputs[0])
    if 'Anisotropic Rotation' in bsdf.inputs:
        nt.links.new(madd.outputs['Value'], bsdf.inputs['Anisotropic Rotation'])

    # Concentric CNC turning grooves from r
    comb_r = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(mr.outputs['Value'], comb_r.inputs['X'])
    nt.links.new(sep.outputs['Z'], comb_r.inputs['Y'])

    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.inputs['Scale'].default_value = 95.0
    wave.inputs['Distortion'].default_value = 1.2
    wave.inputs['Detail'].default_value = 4.0
    nt.links.new(comb_r.outputs['Vector'], wave.inputs['Vector'])

    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 180.0
    noise.inputs['Detail'].default_value = 6.0
    noise.inputs['Roughness'].default_value = 0.55
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])

    mix_r = nt.nodes.new('ShaderNodeMix')
    mix_r.data_type = 'FLOAT'
    mix_r.inputs['Factor'].default_value = 0.45
    nt.links.new(wave.outputs['Fac'], mix_r.inputs['A'])
    nt.links.new(noise.outputs['Fac'], mix_r.inputs['B'])

    mr_rough = nt.nodes.new('ShaderNodeMapRange')
    mr_rough.inputs['To Min'].default_value = 0.072
    mr_rough.inputs['To Max'].default_value = 0.160
    nt.links.new(mix_r.outputs['Result'], mr_rough.inputs['Value'])
    nt.links.new(mr_rough.outputs['Result'], bsdf.inputs['Roughness'])

    # Deep rich 24K Imperial Gold color nuance
    mix_col = nt.nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.inputs['A'].default_value = (1.00, 0.71, 0.19, 1.0)
    mix_col.inputs['B'].default_value = (0.94, 0.56, 0.11, 1.0)
    nt.links.new(noise.outputs['Fac'], mix_col.inputs['Factor'])
    nt.links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.14
    bump.inputs['Distance'].default_value = 0.00025
    nt.links.new(mix_r.outputs['Result'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    mats['gold_plate'] = mat

    # ------------------------------------------------------------------
    # 2. POLISHED 24K GOLD SMA CONNECTORS & PRECISION HARDWARE
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Gold_SMA_Polished")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (1.00, 0.72, 0.20, 1.0), 'Metallic': 1.0, 'Roughness': 0.085, 'Anisotropic': 0.32})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 320.0
    ns.inputs['Detail'].default_value = 4.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mrr = nt.nodes.new('ShaderNodeMapRange')
    mrr.inputs['To Min'].default_value = 0.062
    mrr.inputs['To Max'].default_value = 0.130
    nt.links.new(ns.outputs['Fac'], mrr.inputs['Value'])
    nt.links.new(mrr.outputs['Result'], bsdf.inputs['Roughness'])
    mats['gold_sma'] = mat

    # ------------------------------------------------------------------
    # 3. OFHC POLISHED ROSE COPPER (Capillary Coils & Coax Jackets)
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_OFHC_Copper")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.96, 0.46, 0.25, 1.0), 'Metallic': 1.0, 'Roughness': 0.135, 'Anisotropic': 0.42})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 220.0
    ns.inputs['Detail'].default_value = 5.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mrr = nt.nodes.new('ShaderNodeMapRange')
    mrr.inputs['To Min'].default_value = 0.12
    mrr.inputs['To Max'].default_value = 0.22
    nt.links.new(ns.outputs['Fac'], mrr.inputs['Value'])
    nt.links.new(mrr.outputs['Result'], bsdf.inputs['Roughness'])
    mats['copper'] = mat

    # ------------------------------------------------------------------
    # 4. SILVER-PLATED CuNi SEMI-RIGID COAX & CRYO-BLUE PTFE COAX
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Silver_CuNi_Coax")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.85, 0.88, 0.92, 1.0), 'Metallic': 1.0, 'Roughness': 0.17, 'Anisotropic': 0.35})
    mats['coax_silver'] = mat

    mat = _new_mat("Mat_CryoBlue_Coax")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Base Color': (0.10, 0.36, 0.58, 1.0),
            'Metallic': 0.55,
            'Roughness': 0.24,
            'Coat Weight': 0.45,
            'Coat Roughness': 0.08,
        }
    )
    mats['coax_blue'] = mat

    # ------------------------------------------------------------------
    # 5. TURNED HEX BRASS STANDOFFS
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Turned_Brass")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.95, 0.65, 0.24, 1.0), 'Metallic': 1.0, 'Roughness': 0.145, 'Anisotropic': 0.45})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (12.0, 12.0, 260.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    mrr = nt.nodes.new('ShaderNodeMapRange')
    mrr.inputs['To Min'].default_value = 0.12
    mrr.inputs['To Max'].default_value = 0.22
    nt.links.new(ns.outputs['Fac'], mrr.inputs['Value'])
    nt.links.new(mrr.outputs['Result'], bsdf.inputs['Roughness'])
    mats['brass'] = mat

    # ------------------------------------------------------------------
    # 6. BRUSHED AEROSPACE TITANIUM (Bridges, Gantry, Shield Mullions)
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Brushed_Titanium")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.58, 0.61, 0.66, 1.0), 'Metallic': 1.0, 'Roughness': 0.25, 'Anisotropic': 0.44})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (85.0, 9.0, 85.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 8.0
    ns.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    mrr = nt.nodes.new('ShaderNodeMapRange')
    mrr.inputs['To Min'].default_value = 0.19
    mrr.inputs['To Max'].default_value = 0.31
    nt.links.new(ns.outputs['Fac'], mrr.inputs['Value'])
    nt.links.new(mrr.outputs['Result'], bsdf.inputs['Roughness'])
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.10
    bmp.inputs['Distance'].default_value = 0.0003
    nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    mats['titanium'] = mat

    # ------------------------------------------------------------------
    # 7. BEAD-BLASTED SPACE-GREY ANODIZED ALUMINUM (Racks, Cryo Blocks)
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Anodized_Gunmetal")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.064, 0.074, 0.090, 1.0), 'Metallic': 0.88, 'Roughness': 0.30})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 380.0
    ns.inputs['Detail'].default_value = 7.0
    ns.inputs['Roughness'].default_value = 0.65
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mrr = nt.nodes.new('ShaderNodeMapRange')
    mrr.inputs['To Min'].default_value = 0.25
    mrr.inputs['To Max'].default_value = 0.38
    nt.links.new(ns.outputs['Fac'], mrr.inputs['Value'])
    nt.links.new(mrr.outputs['Result'], bsdf.inputs['Roughness'])
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.08
    bmp.inputs['Distance'].default_value = 0.0002
    nt.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    mats['gunmetal'] = mat

    # Darker black-anodized aluminum for optical mirror mounts & RF attenuators
    mat = _new_mat("Mat_Black_Anodized_Optics")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.042, 0.048, 0.058, 1.0), 'Metallic': 0.85, 'Roughness': 0.27})
    mats['black_anodized'] = mat

    # ------------------------------------------------------------------
    # 8. WOVEN TWILL CARBON FIBER WITH CLEARCOAT (Coat Weight = 0.62)
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Woven_Carbon_Fiber")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Metallic': 0.38,
            'Roughness': 0.28,
            'Coat Weight': 0.62,
            'Coat Roughness': 0.055,
        }
    )
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(45.0))
    mp.inputs['Scale'].default_value = (135.0, 135.0, 135.0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    chk = nt.nodes.new('ShaderNodeTexChecker')
    chk.inputs['Scale'].default_value = 2.0
    chk.inputs['Color1'].default_value = (0.024, 0.028, 0.034, 1.0)
    chk.inputs['Color2'].default_value = (0.085, 0.095, 0.112, 1.0)
    nt.links.new(mp.outputs['Vector'], chk.inputs['Vector'])
    nt.links.new(chk.outputs['Color'], bsdf.inputs['Base Color'])

    wv = nt.nodes.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.inputs['Scale'].default_value = 4.0
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector'])

    mix_cf = nt.nodes.new('ShaderNodeMix')
    mix_cf.data_type = 'FLOAT'
    mix_cf.inputs['Factor'].default_value = 0.5
    nt.links.new(chk.outputs['Fac'], mix_cf.inputs['A'])
    nt.links.new(wv.outputs['Fac'], mix_cf.inputs['B'])

    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.22
    bmp.inputs['Distance'].default_value = 0.0004
    nt.links.new(mix_cf.outputs['Result'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    mats['carbon_fiber'] = mat

    # ------------------------------------------------------------------
    # 9. THIN-FILM INTERFERENCE AR QUARTZ VACUUM SHIELD (420nm, 100% Crystal Clear!)
    #    99.8% pure optical transparency across panel faces (ZERO cloudy patches or
    #    white reflections!), with a razor-thin 420nm blue-violet AR rim contour!
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_ThinFilm_Quartz_Shield")
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')

    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value = (0.992, 0.997, 1.000, 1.0)

    rim_emit = nt.nodes.new('ShaderNodeEmission')
    rim_emit.inputs['Color'].default_value = (0.16, 0.58, 1.00, 1.0)
    rim_emit.inputs['Strength'].default_value = 1.05

    # Only Camera rays at extreme grazing cylinder silhouette edges ((1 - Facing)^7.5) show delicate AR contour!
    lp = nt.nodes.new('ShaderNodeLightPath')
    lw_q = nt.nodes.new('ShaderNodeLayerWeight')
    lw_q.inputs['Blend'].default_value = 0.50

    one_minus = nt.nodes.new('ShaderNodeMath')
    one_minus.operation = 'SUBTRACT'
    one_minus.inputs[0].default_value = 1.0
    nt.links.new(lw_q.outputs['Facing'], one_minus.inputs[1])

    rim_pow = nt.nodes.new('ShaderNodeMath')
    rim_pow.operation = 'POWER'
    rim_pow.inputs[1].default_value = 7.5
    nt.links.new(one_minus.outputs['Value'], rim_pow.inputs[0])

    rim_scale = nt.nodes.new('ShaderNodeMath')
    rim_scale.operation = 'MULTIPLY'
    rim_scale.inputs[1].default_value = 0.42
    nt.links.new(rim_pow.outputs['Value'], rim_scale.inputs[0])

    cam_only = nt.nodes.new('ShaderNodeMath')
    cam_only.operation = 'MULTIPLY'
    nt.links.new(rim_scale.outputs['Value'], cam_only.inputs[0])
    nt.links.new(lp.outputs['Is Camera Ray'], cam_only.inputs[1])

    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(cam_only.outputs['Value'], mix_sh.inputs['Fac'])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(rim_emit.outputs['Emission'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    mats['quartz_shield'] = mat

    # ------------------------------------------------------------------
    # 10. THIN-FILM OPTICAL BEAMSPLITTER PRISM GLASS (420nm, Crystal Clear!)
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_ThinFilm_Optical_Prism")
    nt = mat.node_tree
    out = nt.nodes['Material Output']
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Base Color': (0.82, 0.95, 1.00, 1.0),
            'Metallic': 0.0,
            'Roughness': 0.005,
            'IOR': 1.48,
            'Transmission Weight': 1.0,
            'Specular IOR Level': 0.25,
            'Thin Film Thickness': 425.0,
            'Thin Film IOR': 1.38,
        }
    )
    lp = nt.nodes.new('ShaderNodeLightPath')
    m_pr_or = nt.nodes.new('ShaderNodeMath')
    m_pr_or.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Shadow Ray'], m_pr_or.inputs[0])
    nt.links.new(lp.outputs['Is Diffuse Ray'], m_pr_or.inputs[1])
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value = (0.92, 0.98, 1.00, 1.0)
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(m_pr_or.outputs['Value'], mix_sh.inputs['Fac'])
    nt.links.new(bsdf.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    mats['optical_prism'] = mat

    # Dichroic 45-deg internal splitter coating inside prism cubes (crisp cyan-violet interference plane)
    mat = _new_mat("Mat_Dichroic_Splitter_Film")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Base Color': (0.06, 0.72, 1.00, 1.0),
            'Metallic': 0.25,
            'Roughness': 0.015,
            'IOR': 1.52,
            'Transmission Weight': 0.78,
            'Thin Film Thickness': 435.0,
            'Thin Film IOR': 1.38,
            'Emission Color': (0.04, 0.66, 1.0, 1.0),
            'Emission Strength': 1.35,
        }
    )
    mats['dichroic_film'] = mat

    # ------------------------------------------------------------------
    # 11. SAPPHIRE QUANTUM PROCESSOR (QPU) WAFER & PHOTONIC LATTICE
    #    Deep royal-blue sapphire crystal (0.22 base glow) + bright cyan/gold
    #    superconducting qubit traces (Fac=1 mortar -> 6.8 emission, zero white blowout!)
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Sapphire_QPU_Wafer")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Base Color': (0.008, 0.055, 0.36, 1.0),
            'Metallic': 0.55,
            'Roughness': 0.16,
            'IOR': 1.77,
            'Transmission Weight': 0.0,
            'Thin Film Thickness': 410.0,
            'Thin Film IOR': 1.44,
        }
    )
    tc = nt.nodes.new('ShaderNodeTexCoord')
    brk = nt.nodes.new('ShaderNodeTexBrick')
    brk.offset = 0.0
    brk.inputs['Scale'].default_value = 64.0
    brk.inputs['Mortar Size'].default_value = 0.11
    brk.inputs['Mortar Smooth'].default_value = 0.03
    brk.inputs['Color1'].default_value = (0.012, 0.10, 0.46, 1.0)
    brk.inputs['Color2'].default_value = (0.025, 0.24, 0.78, 1.0)
    brk.inputs['Mortar'].default_value = (0.08, 0.86, 1.00, 1.0)
    nt.links.new(tc.outputs['Object'], brk.inputs['Vector'])

    brk_fine = nt.nodes.new('ShaderNodeTexBrick')
    brk_fine.offset = 0.0
    brk_fine.inputs['Scale'].default_value = 192.0
    brk_fine.inputs['Mortar Size'].default_value = 0.09
    brk_fine.inputs['Color1'].default_value = (0.015, 0.14, 0.55, 1.0)
    brk_fine.inputs['Color2'].default_value = (0.035, 0.32, 0.85, 1.0)
    brk_fine.inputs['Mortar'].default_value = (1.00, 0.74, 0.22, 1.0)
    nt.links.new(tc.outputs['Object'], brk_fine.inputs['Vector'])

    mix_qcol = nt.nodes.new('ShaderNodeMix')
    mix_qcol.data_type = 'RGBA'
    mix_qcol.inputs['Factor'].default_value = 0.35
    nt.links.new(brk.outputs['Color'], mix_qcol.inputs['A'])
    nt.links.new(brk_fine.outputs['Color'], mix_qcol.inputs['B'])
    nt.links.new(mix_qcol.outputs['Result'], bsdf.inputs['Emission Color'])

    # Fac=0 is Sapphire crystal interior (0.28 subtle deep blue glow); Fac=1 is Qubit waveguide mortar (6.4 crisp glow!)
    max_trace = nt.nodes.new('ShaderNodeMath')
    max_trace.operation = 'MAXIMUM'
    nt.links.new(brk.outputs['Fac'], max_trace.inputs[0])
    nt.links.new(brk_fine.outputs['Fac'], max_trace.inputs[1])

    mr_em = nt.nodes.new('ShaderNodeMapRange')
    mr_em.inputs['From Min'].default_value = 0.0
    mr_em.inputs['From Max'].default_value = 1.0
    mr_em.inputs['To Min'].default_value = 0.14
    mr_em.inputs['To Max'].default_value = 3.2
    nt.links.new(max_trace.outputs['Value'], mr_em.inputs['Value'])
    nt.links.new(mr_em.outputs['Result'], bsdf.inputs['Emission Strength'])
    mats['sapphire_qpu'] = mat

    # ------------------------------------------------------------------
    # 12. SERVER RACK 4K PINPOINT MICRO-LED MATRIX (True 2D XZ Circular Pinpoints!)
    #    Rack front face is local +Y (X horizontal, Z vertical). Pure 2D (X, Z) cells
    #    produce thousands of razor-sharp circular 4K LED dots on dark obsidian bezels!
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Server_MicroLED_Matrix")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.008, 0.010, 0.014, 1.0), 'Metallic': 0.35, 'Roughness': 0.20})

    tc = nt.nodes.new('ShaderNodeTexCoord')
    ob_info = nt.nodes.new('ShaderNodeObjectInfo')

    # Scale local Object coords into discrete 4K LED grid cells (~17mm pitch -> crisp discrete pinpoints!)
    v_scale = nt.nodes.new('ShaderNodeVectorMath')
    v_scale.operation = 'SCALE'
    v_scale.inputs['Scale'].default_value = 58.0
    nt.links.new(tc.outputs['Object'], v_scale.inputs['Vector'])

    v_frac = nt.nodes.new('ShaderNodeVectorMath')
    v_frac.operation = 'FRACTION'
    nt.links.new(v_scale.outputs['Vector'], v_frac.inputs['Vector'])

    sep_f = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(v_frac.outputs['Vector'], sep_f.inputs['Vector'])

    # Circular LED dot radius in 2D (X, Z) plane: sqrt((fx-0.5)^2 + (fz-0.5)^2) < 0.22
    dx = nt.nodes.new('ShaderNodeMath')
    dx.operation = 'SUBTRACT'
    dx.inputs[1].default_value = 0.5
    nt.links.new(sep_f.outputs['X'], dx.inputs[0])
    dx2 = nt.nodes.new('ShaderNodeMath')
    dx2.operation = 'POWER'
    dx2.inputs[1].default_value = 2.0
    nt.links.new(dx.outputs['Value'], dx2.inputs[0])

    dz = nt.nodes.new('ShaderNodeMath')
    dz.operation = 'SUBTRACT'
    dz.inputs[1].default_value = 0.5
    nt.links.new(sep_f.outputs['Z'], dz.inputs[0])
    dz2 = nt.nodes.new('ShaderNodeMath')
    dz2.operation = 'POWER'
    dz2.inputs[1].default_value = 2.0
    nt.links.new(dz.outputs['Value'], dz2.inputs[0])

    d2_sum = nt.nodes.new('ShaderNodeMath')
    d2_sum.operation = 'ADD'
    nt.links.new(dx2.outputs['Value'], d2_sum.inputs[0])
    nt.links.new(dz2.outputs['Value'], d2_sum.inputs[1])

    dot_mask = nt.nodes.new('ShaderNodeMath')
    dot_mask.operation = 'LESS_THAN'
    dot_mask.inputs[1].default_value = 0.052  # radius = sqrt(0.052) = 0.228 of cell!
    nt.links.new(d2_sum.outputs['Value'], dot_mask.inputs[0])

    # Discrete 2D (floor(X), floor(Z), instance_random) cell ID so constant Y never affects seed
    v_floor = nt.nodes.new('ShaderNodeVectorMath')
    v_floor.operation = 'FLOOR'
    nt.links.new(v_scale.outputs['Vector'], v_floor.inputs['Vector'])
    sep_fl = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(v_floor.outputs['Vector'], sep_fl.inputs['Vector'])

    rnd_mul = nt.nodes.new('ShaderNodeMath')
    rnd_mul.operation = 'MULTIPLY'
    rnd_mul.inputs[1].default_value = 317.0
    nt.links.new(ob_info.outputs['Random'], rnd_mul.inputs[0])

    comb_seed = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(sep_fl.outputs['X'], comb_seed.inputs['X'])
    nt.links.new(rnd_mul.outputs['Value'], comb_seed.inputs['Y'])
    nt.links.new(sep_fl.outputs['Z'], comb_seed.inputs['Z'])

    wn = nt.nodes.new('ShaderNodeTexWhiteNoise')
    wn.noise_dimensions = '3D'
    nt.links.new(comb_seed.outputs['Vector'], wn.inputs['Vector'])

    # Color ramp: 0..0.58 OFF (sleek dark space!), 0.58..0.82 Cyan, 0.82..0.91 Electric-Blue, 0.91..0.96 White, 0.96..1.0 Amber
    cr = nt.nodes.new('ShaderNodeValToRGB')
    cr.color_ramp.interpolation = 'CONSTANT'
    els = cr.color_ramp.elements
    els[0].position = 0.0
    els[0].color = (0.0, 0.0, 0.0, 1.0)
    els[1].position = 0.58
    els[1].color = (0.02, 0.82, 1.00, 1.0)
    e2 = els.new(0.82)
    e2.color = (0.06, 0.40, 1.00, 1.0)
    e3 = els.new(0.915)
    e3.color = (0.76, 0.94, 1.00, 1.0)
    e4 = els.new(0.96)
    e4.color = (1.00, 0.46, 0.03, 1.0)
    nt.links.new(wn.outputs['Value'], cr.inputs['Fac'])
    nt.links.new(cr.outputs['Color'], bsdf.inputs['Emission Color'])

    on_mask = nt.nodes.new('ShaderNodeMath')
    on_mask.operation = 'GREATER_THAN'
    on_mask.inputs[1].default_value = 0.58
    nt.links.new(wn.outputs['Value'], on_mask.inputs[0])

    m_both = nt.nodes.new('ShaderNodeMath')
    m_both.operation = 'MULTIPLY'
    nt.links.new(dot_mask.outputs['Value'], m_both.inputs[0])
    nt.links.new(on_mask.outputs['Value'], m_both.inputs[1])

    m_str = nt.nodes.new('ShaderNodeMath')
    m_str.operation = 'MULTIPLY'
    m_str.inputs[1].default_value = 5.4
    nt.links.new(m_both.outputs['Value'], m_str.inputs[0])
    nt.links.new(m_str.outputs['Value'], bsdf.inputs['Emission Strength'])
    mats['server_leds'] = mat

    # ------------------------------------------------------------------
    # 13. TEMPERED WALKWAY GLASS & SMOKED RACK WINDOW GLASS (Zero Milky Glare!)
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Tempered_Walkway_Glass")
    nt = mat.node_tree
    out = nt.nodes['Material Output']
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Base Color': (0.72, 0.91, 0.97, 1.0),
            'Roughness': 0.008,
            'IOR': 1.06,
            'Transmission Weight': 1.0,
            'Specular IOR Level': 0.25,
        }
    )
    lp = nt.nodes.new('ShaderNodeLightPath')
    m_or = nt.nodes.new('ShaderNodeMath')
    m_or.operation = 'MAXIMUM'
    nt.links.new(lp.outputs['Is Shadow Ray'], m_or.inputs[0])
    nt.links.new(lp.outputs['Is Diffuse Ray'], m_or.inputs[1])
    m_or_g = nt.nodes.new('ShaderNodeMath')
    m_or_g.operation = 'MAXIMUM'
    nt.links.new(m_or.outputs['Value'], m_or_g.inputs[0])
    nt.links.new(lp.outputs['Is Glossy Ray'], m_or_g.inputs[1])

    lw_w = nt.nodes.new('ShaderNodeLayerWeight')
    lw_w.inputs['Blend'].default_value = 0.18
    w_map = nt.nodes.new('ShaderNodeMapRange')
    w_map.inputs['From Min'].default_value = 0.0
    w_map.inputs['From Max'].default_value = 1.0
    w_map.inputs['To Min'].default_value = 0.84
    w_map.inputs['To Max'].default_value = 0.22
    nt.links.new(lw_w.outputs['Fresnel'], w_map.inputs['Value'])

    fac_w = nt.nodes.new('ShaderNodeMath')
    fac_w.operation = 'MAXIMUM'
    nt.links.new(m_or_g.outputs['Value'], fac_w.inputs[0])
    nt.links.new(w_map.outputs['Result'], fac_w.inputs[1])

    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value = (0.86, 0.94, 0.97, 1.0)
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fac_w.outputs['Value'], mix_sh.inputs['Fac'])
    nt.links.new(bsdf.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    mats['walkway_glass'] = mat

    mat = _new_mat("Mat_Smoked_Rack_Glass")
    nt = mat.node_tree
    out = nt.nodes['Material Output']
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(
        bsdf,
        **{
            'Base Color': (0.55, 0.68, 0.78, 1.0),
            'Roughness': 0.04,
            'IOR': 1.49,
            'Transmission Weight': 0.88,
            'Specular IOR Level': 0.35,
        }
    )
    lp = nt.nodes.new('ShaderNodeLightPath')
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value = (0.85, 0.92, 0.96, 1.0)
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mix_sh.inputs['Fac'])
    nt.links.new(bsdf.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    mats['smoked_glass'] = mat

    # ------------------------------------------------------------------
    # 14. CLEANROOM ANTI-STATIC FLOOR & VAULT ARCHITECTURAL CONCRETE/PANELS
    # ------------------------------------------------------------------
    mat = _new_mat("Mat_Cleanroom_Floor")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.038, 0.045, 0.055, 1.0), 'Metallic': 0.35, 'Roughness': 0.24})
    tc = nt.nodes.new('ShaderNodeTexCoord')
    brk = nt.nodes.new('ShaderNodeTexBrick')
    brk.offset = 0.0
    brk.inputs['Scale'].default_value = 1.25
    brk.inputs['Mortar Size'].default_value = 0.012
    brk.inputs['Color1'].default_value = (0.036, 0.042, 0.052, 1.0)
    brk.inputs['Color2'].default_value = (0.048, 0.056, 0.068, 1.0)
    brk.inputs['Mortar'].default_value = (0.016, 0.020, 0.026, 1.0)
    nt.links.new(tc.outputs['Object'], brk.inputs['Vector'])
    nt.links.new(brk.outputs['Color'], bsdf.inputs['Base Color'])

    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 140.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mrr = nt.nodes.new('ShaderNodeMapRange')
    mrr.inputs['To Min'].default_value = 0.19
    mrr.inputs['To Max'].default_value = 0.29
    nt.links.new(ns.outputs['Fac'], mrr.inputs['Value'])
    nt.links.new(mrr.outputs['Result'], bsdf.inputs['Roughness'])
    mats['cleanroom_floor'] = mat

    mat = _new_mat("Mat_Vault_Panel_Grey")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.052, 0.060, 0.074, 1.0), 'Metallic': 0.62, 'Roughness': 0.34})
    mats['vault_panel'] = mat

    mat = _new_mat("Mat_Optical_Steel_Breadboard")
    nt = mat.node_tree
    bsdf = nt.nodes['Principled BSDF']
    _set_bsdf(bsdf, **{'Base Color': (0.34, 0.37, 0.41, 1.0), 'Metallic': 0.96, 'Roughness': 0.20, 'Anisotropic': 0.38})
    # Subtle M6 tapped hole grid on top surface via Brick/Voronoi
    tc = nt.nodes.new('ShaderNodeTexCoord')
    vor = nt.nodes.new('ShaderNodeTexVoronoi')
    vor.feature = 'F1'
    vor.inputs['Scale'].default_value = 40.0  # 25mm metric pitch!
    vor.inputs['Randomness'].default_value = 0.0
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])

    hole = nt.nodes.new('ShaderNodeMath')
    hole.operation = 'GREATER_THAN'
    hole.inputs[1].default_value = 0.16
    nt.links.new(vor.outputs['Distance'], hole.inputs[0])

    mix_sb = nt.nodes.new('ShaderNodeMix')
    mix_sb.data_type = 'RGBA'
    mix_sb.inputs['A'].default_value = (0.018, 0.020, 0.024, 1.0)
    mix_sb.inputs['B'].default_value = (0.42, 0.45, 0.49, 1.0)
    nt.links.new(hole.outputs['Value'], mix_sb.inputs['Factor'])
    nt.links.new(mix_sb.outputs['Result'], bsdf.inputs['Base Color'])

    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.35
    bmp.inputs['Distance'].default_value = 0.0015
    nt.links.new(hole.outputs['Value'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    mats['optical_breadboard'] = mat

    # ------------------------------------------------------------------
    # 15. EMISSIVE SCIENTIFIC LIGHTS, LASERS, COOLANT TUBES & LOCAL MIST
    # ------------------------------------------------------------------
    def _make_emissive(mname, color, strength):
        m = _new_mat(mname)
        b = m.node_tree.nodes['Principled BSDF']
        _set_bsdf(b, **{'Base Color': color, 'Roughness': 0.15, 'Emission Color': color, 'Emission Strength': strength})
        return m

    mats['emit_cyan'] = _make_emissive("Mat_Emit_Cryo_Cyan", (0.03, 0.76, 1.00, 1.0), 2.8)
    mats['emit_amber'] = _make_emissive("Mat_Emit_Status_Amber", (1.00, 0.48, 0.04, 1.0), 3.1)
    mats['emit_softbox'] = _make_emissive("Mat_Emit_Ceiling_5800K", (0.92, 0.96, 1.00, 1.0), 2.0)

    # Liquid coolant glowing tube (translucent cyan fluid tube)
    mat = _new_mat("Mat_Liquid_Coolant_Tube")
    b = mat.node_tree.nodes['Principled BSDF']
    _set_bsdf(
        b,
        **{
            'Base Color': (0.03, 0.68, 1.00, 1.0),
            'Roughness': 0.06,
            'IOR': 1.36,
            'Transmission Weight': 0.75,
            'Emission Color': (0.03, 0.72, 1.00, 1.0),
            'Emission Strength': 2.0,
        }
    )
    mats['coolant_tube'] = mat

    # Collimated Laser Beam Core (vivid electric ice-cyan beam without white desaturation!)
    mat = bpy.data.materials.new("Mat_Collimated_Laser_Core")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.02, 0.76, 1.00, 1.0)
    em.inputs['Strength'].default_value = 14.5
    nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    mats['laser_core'] = mat

    # Laser Outer Soft Optical Sheath (camera-facing soft falloff)
    mat = bpy.data.materials.new("Mat_Collimated_Laser_Halo")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.35
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 2.8
    nt.links.new(inv.outputs['Value'], pw.inputs[0])

    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.01, 0.58, 1.00, 1.0)
    em.inputs['Strength'].default_value = 2.1
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(pw.outputs['Value'], mix_sh.inputs['Fac'])
    nt.links.new(transp.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(em.outputs['Emission'], mix_sh.inputs[2])
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])
    mats['laser_halo'] = mat

    # Localized Cryo-Pit Thin Vapor ONLY inside sunken pit (Z < -0.35m)
    mat = bpy.data.materials.new("Mat_Local_CryoPit_Mist")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    pv = nt.nodes.new('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (0.55, 0.86, 1.00, 1.0)
    pv.inputs['Anisotropy'].default_value = 0.25

    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])

    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 4.5
    ns.inputs['Detail'].default_value = 4.0
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])

    # Vertical fade to 0 at top of sunken pit so zero mist escapes into cleanroom!
    z_fade = nt.nodes.new('ShaderNodeMapRange')
    z_fade.inputs['From Min'].default_value = 0.15
    z_fade.inputs['From Max'].default_value = 0.92
    z_fade.inputs['To Min'].default_value = 0.11
    z_fade.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Z'], z_fade.inputs['Value'])

    d_mul = nt.nodes.new('ShaderNodeMath')
    d_mul.operation = 'MULTIPLY'
    nt.links.new(z_fade.outputs['Result'], d_mul.inputs[0])
    nt.links.new(ns.outputs['Fac'], d_mul.inputs[1])
    nt.links.new(d_mul.outputs['Value'], pv.inputs['Density'])
    nt.links.new(pv.outputs['Volume'], out.inputs['Volume'])
    mats['pit_mist'] = mat

    return mats
