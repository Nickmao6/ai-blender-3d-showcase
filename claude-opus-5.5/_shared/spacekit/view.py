# spacekit.view — 景深相机 / 合成器（辉光、色散、暗角）
import bpy, math
from mathutils import Vector
from .nodes import NB


def camera(name, loc, target, lens=50.0, fstop=2.8, focus=None, sensor=36.0, blades=7, clip=(0.05, 20000.0), shift=(0, 0)):
    """focus: 对焦点坐标（默认 target）。创建空物体作为对焦目标，开启景深。"""
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width = lens, sensor
    cd.clip_start, cd.clip_end = clip
    cd.shift_x, cd.shift_y = shift
    o = bpy.data.objects.new(name, cd)
    sc = bpy.context.scene
    sc.collection.objects.link(o)
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    fe = bpy.data.objects.new(name + "_Focus", None)
    fe.empty_display_size = 0.2
    sc.collection.objects.link(fe)
    fe.location = focus if focus is not None else target
    cd.dof.use_dof = True
    cd.dof.focus_object = fe
    cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = blades
    cd.dof.aperture_rotation = math.radians(12)
    return o


def _set(node, attr, sock, val):
    """兼容 4.x 合成器节点属性→输入接口的变化。"""
    if attr and hasattr(node, attr):
        setattr(node, attr, val)
        return True
    if sock and sock in node.inputs:
        node.inputs[sock].default_value = val
        return True
    return False


def compositor(glare=0.35, threshold=1.0, size=0.55, dispersion=0.006, vignette=0.22):
    """辉光（Bloom）+ 轻微色散 + 暗角。兼容 4.5 输入接口。"""
    sc = bpy.context.scene
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    b = NB(nt)
    rl = b.new('CompositorNodeRLayers')
    img = rl.outputs['Image']
    if glare > 0:
        g = b.new('CompositorNodeGlare', glare_type='BLOOM', quality='HIGH')
        for k, v in (('Threshold', threshold), ('Strength', glare), ('Size', size), ('Saturation', 1.0)):
            if k in g.inputs:
                g.inputs[k].default_value = v
        b.link(img, g.inputs['Image'])
        img = g.outputs['Image']
    if dispersion > 0:
        ld = b.new('CompositorNodeLensdist')
        _set(ld, None, 'Fit', True)
        ld.inputs['Dispersion'].default_value = dispersion
        b.link(img, ld.inputs['Image'])
        img = ld.outputs['Image']
    if vignette > 0:
        em = b.new('CompositorNodeEllipseMask')
        if 'Size' in em.inputs:
            em.inputs['Size'].default_value = (0.98, 0.98)
        else:
            em.mask_width = em.mask_height = 0.98
        bl = b.new('CompositorNodeBlur', filter_type='GAUSS')
        if 'Size' in bl.inputs:
            bl.inputs['Size'].default_value = (500, 500)
        else:
            bl.size_x = bl.size_y = 500
        b.link(em.outputs['Mask'], bl.inputs['Image'])
        mr = b.new('CompositorNodeMapRange')
        b.link(bl.outputs['Image'], mr.inputs['Value'])
        mr.inputs['To Min'].default_value = 1.0 - vignette
        mr.inputs['To Max'].default_value = 1.0
        mx = b.new('CompositorNodeMixRGB', blend_type='MULTIPLY')
        mx.inputs[0].default_value = 1.0
        b.link(img, mx.inputs[1])
        b.link(mr.outputs[0], mx.inputs[2])
        img = mx.outputs['Image']
    out = b.new('CompositorNodeComposite')
    b.link(img, out.inputs['Image'])
    return nt
