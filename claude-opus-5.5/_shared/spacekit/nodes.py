# spacekit.nodes — 节点树构建工具（着色器 / 世界 / 合成器通用）
import bpy


def _is_sock(v):
    return isinstance(v, bpy.types.NodeSocket)


class NB:
    """Node builder: nb.new(type, inputs={...}, **props); 输入可为常量或 socket。"""

    def __init__(self, nt):
        self.nt = nt
        self.nodes = nt.nodes
        self.links = nt.links
        self._tc = None

    # ---------- 基础 ----------
    def new(self, type_, inputs=None, **props):
        n = self.nodes.new(type_)
        for k, v in props.items():
            setattr(n, k, v)
        if inputs:
            for k, v in inputs.items():
                self.set(n.inputs[k], v)
        return n

    def set(self, sock, v):
        if v is None:
            return
        if _is_sock(v):
            self.links.new(v, sock)
            return
        t = sock.type
        if t == 'RGBA':
            v = tuple(v) if hasattr(v, '__len__') else (v, v, v)
            if len(v) == 3:
                v = v + (1.0,)
        elif t == 'VECTOR' and not hasattr(v, '__len__'):
            v = (v, v, v)
        sock.default_value = v

    def link(self, a, b):
        self.links.new(a, b)

    def texcoord(self):
        if self._tc is None:
            self._tc = self.new('ShaderNodeTexCoord')
        return self._tc

    # ---------- 数学 ----------
    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.new('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.set(n.inputs[i], v)
        return n.outputs[0]

    def add(self, a, b, clamp=False):
        return self.math('ADD', a, b, clamp=clamp)

    def mul(self, a, b, clamp=False):
        return self.math('MULTIPLY', a, b, clamp=clamp)

    def madd(self, a, b, c, clamp=False):  # a*b+c
        return self.math('MULTIPLY_ADD', a, b, c, clamp=clamp)

    def vmath(self, op, a, b=None, c=None, scale=None):
        n = self.new('ShaderNodeVectorMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.set(n.inputs[i], v)
        if scale is not None:
            self.set(n.inputs[3], scale)
        if op in ('DOT_PRODUCT', 'DISTANCE', 'LENGTH'):
            return n.outputs[1]
        return n.outputs[0]

    def maprange(self, v, a, b, c=0.0, d=1.0, interp='LINEAR', clamp=True):
        n = self.new('ShaderNodeMapRange', interpolation_type=interp, clamp=clamp)
        for i, x in enumerate((v, a, b, c, d)):
            self.set(n.inputs[i], x)
        return n.outputs[0]

    def sep(self, vec):
        n = self.new('ShaderNodeSeparateXYZ')
        self.set(n.inputs[0], vec)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def comb(self, x, y, z):
        n = self.new('ShaderNodeCombineXYZ')
        for i, v in enumerate((x, y, z)):
            self.set(n.inputs[i], v)
        return n.outputs[0]

    # ---------- 混合 ----------
    def mix(self, fac, a, b, blend='MIX', clamp=True):
        n = self.new('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        n.clamp_result = clamp
        self.set(n.inputs[0], fac)
        self.set(n.inputs[6], a)
        self.set(n.inputs[7], b)
        return n.outputs[2]

    def mixf(self, fac, a, b):
        n = self.new('ShaderNodeMix', data_type='FLOAT')
        self.set(n.inputs[0], fac)
        self.set(n.inputs[2], a)
        self.set(n.inputs[3], b)
        return n.outputs[0]

    def mixsh(self, fac, a, b):
        n = self.new('ShaderNodeMixShader')
        self.set(n.inputs[0], fac)
        self.link(a, n.inputs[1])
        self.link(b, n.inputs[2])
        return n.outputs[0]

    # ---------- 纹理 ----------
    def noise(self, vec=None, scale=5.0, detail=2.0, rough=0.5, lac=2.0, dist=0.0,
              ntype='FBM', dims='3D', normalize=True):
        n = self.new('ShaderNodeTexNoise', noise_dimensions=dims, noise_type=ntype)
        n.normalize = normalize
        self.set(n.inputs['Vector'], vec)
        self.set(n.inputs['Scale'], scale)
        self.set(n.inputs['Detail'], detail)
        self.set(n.inputs['Roughness'], rough)
        self.set(n.inputs['Lacunarity'], lac)
        self.set(n.inputs['Distortion'], dist)
        return n

    def voronoi(self, vec=None, scale=5.0, feature='F1', metric='EUCLIDEAN', rand=1.0, dims='3D'):
        n = self.new('ShaderNodeTexVoronoi', voronoi_dimensions=dims, feature=feature, distance=metric)
        self.set(n.inputs['Vector'], vec)
        self.set(n.inputs['Scale'], scale)
        self.set(n.inputs['Randomness'], rand)
        return n

    def white(self, vec, dims='3D'):
        n = self.new('ShaderNodeTexWhiteNoise', noise_dimensions=dims)
        self.set(n.inputs['Vector'], vec)
        return n

    def ramp(self, fac, stops, interp='LINEAR'):
        """stops: [(pos, color_or_float), ...]；返回 Color 输出"""
        n = self.new('ShaderNodeValToRGB')
        cr = n.color_ramp
        cr.interpolation = interp
        els = cr.elements
        for i, (p, c) in enumerate(stops):
            e = els[i] if i < 2 else els.new(p)
            e.position = p
            c = (c, c, c) if not hasattr(c, '__len__') else c
            e.color = tuple(c) + ((1.0,) if len(c) == 3 else ())
        self.set(n.inputs[0], fac)
        return n.outputs[0]


def auto_layout(nt, dx=240, dy=190):
    """按依赖深度排列节点，便于在 .blend 中阅读。"""
    names = [n.name for n in nt.nodes]
    depth = {k: 0 for k in names}
    for _ in range(len(names)):
        changed = False
        for l in nt.links:
            a, b = l.from_node.name, l.to_node.name
            if depth[b] < depth[a] + 1:
                depth[b] = depth[a] + 1
                changed = True
        if not changed:
            break
    cols = {}
    for n in nt.nodes:
        cols.setdefault(depth[n.name], []).append(n)
    for d, ns in cols.items():
        for i, n in enumerate(ns):
            n.location = (d * dx, -i * dy)
