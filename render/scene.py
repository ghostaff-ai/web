"""Ghostaff tower at dusk: builds the scene in Blender and renders the scroll story as frames.

blender -b --factory-startup --python render/scene.py -- <variant> [options]   (docs/tower.md)
  variant: desktop (16:9) or mobile (9:16)
  --frames a:b   render only these sample frames (default: all)
  --still p,p    render single scroll positions (0..1) to out/<variant>/still-<p>.png
  --photo        render the Instagram draft's photo to out/photo.png
  --scale s      resolution scale for quick previews (default 1)
  --samples n    Cycles samples (default 48)
  --force        render frames again even if they exist
  --save         also save the .blend next to the frames

The story follows the page's scroll beats (src/scripts/story.ts): hero, then for each floor a travel and
a hold, then the wide shot. Every sample frame is a scroll position p; frames.json lists them with where
each agent's spot lands on the frame, so the page can draw its lines from the right place.
Models and textures: render/fetch.sh (Poly Haven, CC0) into render/assets. The ghosts are the app's
3D models, read from its checkout beside this one (APP_DIR, default ../app).
"""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
VARIANT = ARGS[0] if ARGS else 'desktop'
def opt(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default
HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = f'{HERE}/assets'
APP_DIR = os.environ.get('APP_DIR', os.path.join(ROOT, '..', 'app'))
GHOSTS = os.path.realpath(os.path.join(APP_DIR, 'apps', 'mobile', 'assets', 'ghosts'))
OUT = f'{HERE}/out/{VARIANT}'
random.seed(7)

# ---------------------------------------------------------------- the tower's measures (metres)
FH, SLAB, CEIL = 3.8, .35, .5          # floor to floor, slab, ceiling plenum (hidden behind the spandrel)
FLOORS = 32                             # the tower's floors; the story happens on the lowest four
TW, TD, BAY = 27.0, 18.0, 4.5           # width (x), depth (y), mullion spacing
WIDE_D = 240                            # how far the wide shot stands from the tower
GX = 2.25                               # the agents stand in the middle of a bay, between fins
X0, X1 = -TW / 2, TW / 2
GHOST_H = 1.4
STORY = ['base', 'redes', 'secretaria', 'finanzas']   # floor 0 up to floor 3
# The page lists the floors top first: Contabilidad (finanzas), Atención, Marketing, Compras.
PAGE_ORDER = [3, 2, 1, 0]

def fl(i):  # the finished floor level of floor i
    return i * FH + SLAB

# ---------------------------------------------------------------- scroll beats, as in src/scripts/story.ts
HERO_END, TRAVEL, HOLD, FINAL = .05, .065, .125, (.82, .92)
BEATS = []
for i in range(4):
    s = HERO_END + i * (TRAVEL + HOLD)
    BEATS.append({'s': s, 'a': s + TRAVEL, 'e': s + TRAVEL + HOLD})
DONE_AT = [.6, .6, .55, .6]  # share of each hold when its agent is done (page order)

def samples():
    """The scroll positions rendered: denser while the camera travels, sparser while it holds."""
    ps = []
    def span(a, b, n, end=False):
        for k in range(n + (1 if end else 0)):
            ps.append(a + (b - a) * k / n)
    span(0, HERO_END, 6)
    for i, b in enumerate(BEATS):
        span(b['s'] if i else HERO_END, b['a'], 14)
        span(b['a'], b['e'], 16)
    span(BEATS[-1]['e'], FINAL[1], 22)
    span(FINAL[1], 1, 6, end=True)
    return [round(p, 5) for p in ps]

# ---------------------------------------------------------------- scene and render settings
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    for d in prefs.get_devices_for_type('METAL'): d.use = True
    sc.cycles.device = 'GPU'
    sc.cycles.samples = int(opt('--samples', 48))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = .02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces, sc.cycles.diffuse_bounces, sc.cycles.glossy_bounces = 6, 3, 3
    sc.cycles.transmission_bounces, sc.cycles.transparent_max_bounces = 8, 16
    sc.cycles.sample_clamp_indirect = 6
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try: sc.view_settings.look = look; break
        except TypeError: pass
    sc.view_settings.exposure = 0
    sc.render.film_transparent = False
    sc.render.use_persistent_data = True
    sc.view_layers[0].use_pass_mist = True
    w, h = (1920, 1080) if VARIANT == 'desktop' else (900, 1600)
    k = float(opt('--scale', 1))
    sc.render.resolution_x, sc.render.resolution_y = int(w * k), int(h * k)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    return sc

# ---------------------------------------------------------------- materials
def mat(name, color=(.8, .8, .8), rough=.5, metal=0., **kw):
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v if not isinstance(v, tuple) else (*v, 1) if len(v) == 3 else v
    return m

def hexc(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def tex_mat(name, tex, size=2.0, tint=None, rough_k=1.0):
    """A PBR material from a Poly Haven texture set, box-projected in object space (metres)."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / size,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(kind, non_color):
        t = N.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(f'{ASSETS}/tex/{tex}_{kind}.jpg', check_existing=True)
        if non_color: t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'; t.projection_blend = .2
        L.new(mp.outputs['Vector'], t.inputs['Vector'])
        return t
    d = img('diff', False)
    if tint:
        mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.inputs['Factor'].default_value = 1
        L.new(d.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (*tint, 1)
        L.new(mix.outputs['Result'], b.inputs['Base Color'])
    else:
        L.new(d.outputs['Color'], b.inputs['Base Color'])
    r = img('rough', True)
    if rough_k != 1:
        mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_k
        L.new(r.outputs['Color'], mm.inputs[0]); L.new(mm.outputs[0], b.inputs['Roughness'])
    else:
        L.new(r.outputs['Color'], b.inputs['Roughness'])
    n = img('nor', True); nm = N.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .6
    L.new(n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    nt = m.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    e = N.new('ShaderNodeEmission'); o = N.new('ShaderNodeOutputMaterial')
    e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
    return m

def glass_mat():
    # Architectural glass: thin wall, faintly tinted, a little rough so reflections stay soft.
    return mat('glass', hexc('#dfe8ec'), rough=.03, **{'Transmission Weight': 1.0, 'Thin Wall': True, 'IOR': 1.5})

def facade_mat(name, seed, lit_share=.42, base=hexc('#2a3240')):
    """City towers: a curtain wall whose windows light up at random, per bay and floor."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree; N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = (*base, 1)
    b.inputs['Metallic'].default_value = .8
    b.inputs['Roughness'].default_value = .1
    tc = N.new('ShaderNodeTexCoord'); sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Object'], sep.inputs[0])
    def math(op, a, bb=None):
        n = N.new('ShaderNodeMath'); n.operation = op
        for idx, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[idx].default_value = v
            else: L.new(v, n.inputs[idx])
        return n.outputs[0]
    u = math('DIVIDE', math('ADD', sep.outputs['X'], sep.outputs['Y']), 1.7)
    v = math('DIVIDE', sep.outputs['Z'], 3.6)
    cu, cv = math('FLOOR', u), math('FLOOR', v)
    fu, fv = math('FRACT', u), math('FRACT', v)
    mask = math('MULTIPLY', math('MULTIPLY', math('GREATER_THAN', fu, .05), math('LESS_THAN', fu, .95)),
                math('MULTIPLY', math('GREATER_THAN', fv, .28), math('LESS_THAN', fv, .96)))
    comb = N.new('ShaderNodeCombineXYZ')
    L.new(cu, comb.inputs['X']); L.new(cv, comb.inputs['Y']); comb.inputs['Z'].default_value = seed
    # Floors light up in runs, like real offices: a noise along the floor decides the zone, a white noise the bay.
    wn = N.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
    L.new(comb.outputs[0], wn.inputs['Vector'])
    zone = N.new('ShaderNodeTexNoise'); zone.inputs['Scale'].default_value = .11
    zc = N.new('ShaderNodeCombineXYZ'); L.new(cu, zc.inputs['X']); L.new(math('MULTIPLY', cv, 3.0), zc.inputs['Y'])
    zc.inputs['Z'].default_value = seed * 1.7
    L.new(zc.outputs[0], zone.inputs['Vector'])
    on = math('GREATER_THAN', math('ADD', math('MULTIPLY', wn.outputs['Value'], .55), math('MULTIPLY', zone.outputs['Fac'], .9)), 1.05 - lit_share * .6)
    # Warm or cool light, and a little variation in strength.
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*hexc('#ffd6a0'), 1)
    ramp.color_ramp.elements[1].color = (*hexc('#e8f0ff'), 1)
    wn2 = N.new('ShaderNodeTexWhiteNoise'); wn2.noise_dimensions = '3D'
    c2 = N.new('ShaderNodeCombineXYZ'); L.new(cv, c2.inputs['X']); c2.inputs['Y'].default_value = seed * 3.1
    L.new(c2.outputs[0], wn2.inputs['Vector'])
    L.new(wn2.outputs['Value'], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], b.inputs['Emission Color'])
    strength = math('MULTIPLY', math('MULTIPLY', mask, on), math('ADD', math('MULTIPLY', wn.outputs['Value'], .5), .22))
    L.new(strength, b.inputs['Emission Strength'])
    return m

# ---------------------------------------------------------------- geometry helpers
COLL = {}
def coll(name, link=True):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        if link: bpy.context.scene.collection.children.link(c)
        COLL[name] = c
    return COLL[name]

class Batch:
    """Many boxes and quads with any materials, built into one mesh: far fewer objects to render."""
    def __init__(self, name, c='tower'):
        self.name, self.c, self.bm, self.mats = name, c, bmesh.new(), []
    def mi(self, m):
        if m not in self.mats: self.mats.append(m)
        return self.mats.index(m)
    def box(self, x0, x1, y0, y1, z0, z1, m):
        V = [self.bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        i = self.mi(m)
        for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)):
            self.bm.faces.new([V[k] for k in f]).material_index = i
    def quad(self, verts, m):
        self.bm.faces.new([self.bm.verts.new(v) for v in verts]).material_index = self.mi(m)
    def done(self):
        if not self.bm.faces: self.bm.free(); return None
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        o = bpy.data.objects.new(self.name, me); coll(self.c).objects.link(o)
        return o

def box(name, x0, x1, y0, y1, z0, z1, m, c='tower', bevel=0., into=None):
    if into is not None and not bevel:
        into.box(x0, x1, y0, y1, z0, z1, m); return None
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    if bevel:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES')
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); me.materials.append(m)
    for p in me.polygons: p.use_smooth = bool(bevel)
    coll(c).objects.link(o)
    return o

def plane(name, verts, m, c='tower', into=None):
    if into is not None:
        into.quad(verts, m); return None
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [list(range(len(verts)))])
    o = bpy.data.objects.new(name, me); me.materials.append(m); coll(c).objects.link(o)
    return o

def cyl(name, x, y, z0, z1, r, m, c='tower', seg=32):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=z1 - z0)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(x, y, (z0 + z1) / 2))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); me.materials.append(m); coll(c).objects.link(o)
    return o

# ---------------------------------------------------------------- Poly Haven props, placed as linked copies
LIB = {}
def prop(pid, x, y, z, rot=0., s=1., c='props', only=None):
    if pid not in LIB:
        with bpy.data.libraries.load(f'{ASSETS}/ph/{pid}/{pid}.blend') as (src, dst):
            dst.objects = [n for n in src.objects]
        LIB[pid] = [o for o in dst.objects if o and o.type == 'MESH']
    root = bpy.data.objects.new(f'{pid}.root', None)
    root.location = (x, y, z); root.rotation_euler = (0, 0, rot); root.scale = (s, s, s)
    coll(c).objects.link(root)
    for o in LIB[pid]:
        if only and not any(k in o.name for k in only): continue
        d = o.copy(); d.parent = root; d.matrix_parent_inverse = Matrix.Identity(4)
        # Library objects are not evaluated: build their placement from the parent chain.
        mw, q = o.matrix_basis.copy(), o
        while q.parent is not None:
            mw = q.parent.matrix_basis @ q.matrix_parent_inverse @ mw; q = q.parent
        d.matrix_basis = mw
        coll(c).objects.link(d)
    return root

# ---------------------------------------------------------------- the tower
M = {}
def materials():
    M['glass'] = glass_mat()
    M['mullion'] = mat('mullion', hexc('#9aa0a8'), rough=.32, metal=1.)
    M['spandrel'] = mat('spandrel', hexc('#1b2029'), rough=.22, metal=.7)
    M['slab'] = tex_mat('slab', 'concrete_floor_02', size=3, tint=hexc('#b8b4ae'))
    M['ceiling'] = mat('ceiling', hexc('#e9e8e4'), rough=.8)
    M['wall'] = mat('wall', hexc('#d9d4cc'), rough=.75)
    M['core'] = tex_mat('core', 'grey_oak_veneer_01', size=2.5, tint=hexc('#8a6a4c'))
    M['oak'] = tex_mat('oak', 'grey_oak_veneer_01', size=1.6)
    M['floor_oak'] = tex_mat('floor_oak', 'laminate_floor_02', size=2.2)
    M['marble'] = tex_mat('marble', 'marble_01', size=2.0, rough_k=.5)
    M['concrete'] = tex_mat('concrete', 'concrete_floor_02', size=3.0)
    M['carpet'] = mat('carpet', hexc('#3a3d44'), rough=.95)
    M['steel'] = mat('steel', hexc('#1d1f24'), rough=.35, metal=.9)
    M['white'] = mat('white', hexc('#f1f0ec'), rough=.35)
    M['black'] = mat('black', hexc('#121317'), rough=.4)
    M['screen'] = emit_mat('screen', hexc('#dfe9ff'), 3.0)
    M['asphalt'] = tex_mat('asphalt', 'asphalt_floor', size=4.0, tint=hexc('#7d7f86'))
    M['pavement'] = tex_mat('pavement', 'concrete_floor_02', size=2.5, tint=hexc('#a7a39c'))
    M['door'] = mat('door', hexc('#8d8f94'), rough=.25, metal=1.)
    M['fabric'] = mat('fabric', hexc('#c7c2b8'), rough=.9, **{'Sheen Weight': .4})

def light_panel_mat(name, k):
    m = emit_mat(name, hexc('#fff1dc'), k)
    return m

def glass_tower(c, w, d, floors, fh=FH, bay=BAY, glass=None, frame=None, band=None, light=None, lit=.55,
                seed=0, sides=4, from_floor=0, band_h=None):
    """A curtain-wall office tower, origin at the middle of its front foot: x from -w/2 to w/2, y from 0 to d.
    Glass on the sides given (3: not the back), lit ceilings in runs behind it, desks as silhouettes."""
    x0, x1, top = -w / 2, w / 2, floors * fh
    glass, frame, band, light = glass or M['glass'], frame or M['mullion'], band or M['spandrel'], light or M['upper_light']
    bh = band_h if band_h is not None else CEIL + .02
    S = Batch(f'{c}.shell', c=c)
    for i in range(floors + 1):
        z = i * fh
        S.box(x0 + .05, x1 - .05, .08, d - .08, z, z + SLAB, M['slab'])
        S.box(x0 - .02, x1 + .02, -.06, .05, z - bh, z + SLAB, band)
        S.box(x0 - .06, x0 + .05, -.02, d + .02, z - bh, z + SLAB, band)
        S.box(x1 - .05, x1 + .06, -.02, d + .02, z - bh, z + SLAB, band)
        if sides == 4: S.box(x0 - .02, x1 + .02, d - .05, d + .06, z - bh, z + SLAB, band)
        if i > 0:
            S.quad([(x0 + .05, .08, z - CEIL), (x0 + .05, d - .08, z - CEIL), (x1 - .05, d - .08, z - CEIL), (x1 - .05, .08, z - CEIL)], M['ceiling'])
    nx, ny = max(1, round(w / bay)), max(1, round(d / bay))
    for k in range(nx + 1):
        x = x0 + k * w / nx
        S.box(x - .05, x + .05, -.32, 0, 0, top + .6, frame)
        if sides == 4: S.box(x - .05, x + .05, d, d + .32, 0, top + .6, frame)
    for k in range(ny + 1):
        y = k * d / ny
        S.box(x0 - .32, x0, y - .05, y + .05, 0, top + .6, frame)
        S.box(x1, x1 + .32, y - .05, y + .05, 0, top + .6, frame)
    S.box(x0 - .3, x1 + .3, -.35, d + .3, top, top + 1.4, band)
    S.box(x0 + w * .15, x1 - w * .15, d * .2, d * .8, top + 1.4, top + 5.5, band)
    if sides == 3: S.box(x0, x1, d - .05, d + .2, 0, top, band)
    S.box(-w * .2, w * .2, d * .62, d * .9, 0, top, M['wall'])
    S.done()
    G = Batch(f'{c}.glass', c=c)
    G.quad([(x0, 0, 0), (x1, 0, 0), (x1, 0, top), (x0, 0, top)], glass)
    G.quad([(x0, d, 0), (x0, 0, 0), (x0, 0, top), (x0, d, top)], glass)
    G.quad([(x1, 0, 0), (x1, d, 0), (x1, d, top), (x1, 0, top)], glass)
    if sides == 4: G.quad([(x1, d, 0), (x0, d, 0), (x0, d, top), (x1, d, top)], glass)
    G.done()
    rng = random.Random(seed)
    U = Batch(f'{c}.floors', c=c)
    nz = max(1, round(w / 5.4))
    for i in range(from_floor, floors):
        z = i * fh + SLAB; cz = (i + 1) * fh - CEIL - .01
        U.quad([(x0 + .05, .08, z + .01), (x1 - .05, .08, z + .01), (x1 - .05, d - .08, z + .01), (x0 + .05, d - .08, z + .01)], M['carpet'])
        busy = lit * (1.25 if i > floors * .5 else .85)
        for zx in range(nz):
            for zy in range(2):
                on = rng.random() < busy
                for gx in range(3):
                    for gy in range(2):
                        if not on and rng.random() < .93: continue
                        cx = x0 + (zx + .5) * w / nz + (gx - 1) * 1.7
                        cy = d * (.12 + zy * .5) + gy * 2.2
                        if cy > d - .5: continue
                        U.quad([(cx - .6, cy - .12, cz), (cx - .6, cy + .12, cz), (cx + .6, cy + .12, cz), (cx + .6, cy - .12, cz)], light)
        for k in range(rng.randint(2, max(3, int(w / 4)))):
            cx = rng.uniform(x0 + 2, x1 - 2); cy = rng.uniform(2, min(9, d - 2))
            U.box(cx - 1.4, cx + 1.4, cy - .7, cy + .7, z + .72, z + .76, M['white'])
            U.box(cx - 1.4, cx + 1.4, cy + .68, cy + .72, z + .76, z + 1.25, M['fabric'])
    U.done()

def tower():
    # Low-reflection glass on our tower, so the rooms read clearly from outside.
    M['clear'] = mat('clear_glass', hexc('#e6eef0'), rough=.02, **{'Transmission Weight': 1.0, 'Thin Wall': True, 'IOR': 1.18})
    glass_tower('tower', TW, TD, FLOORS, sides=3, from_floor=4, lit=.8, seed=3, glass=M['clear'])

DESIGNS = []
def designs():
    """A dozen tower designs for the city: glass tint, frame, light colour, module and height vary."""
    tints = [('#dfe8ec', '#9aa0a8', '#1b2029'), ('#cfe3e6', '#3a3f47', '#20262e'), ('#e8e0d6', '#7d6c5a', '#2a2622'),
             ('#d9e2ef', '#c9ced6', '#2d3440'), ('#e2e6e2', '#1d1f24', '#15171b')]
    lights = [emit_mat('city_warm', hexc('#ffe2b8'), 9.0), emit_mat('city_cool', hexc('#eef3ff'), 10.0), M['upper_light']]
    rng = random.Random(5)
    for k in range(12):
        gt, fr, bd = tints[k % len(tints)]
        gm = mat(f'glass{k}', hexc(gt), rough=.02, **{'Transmission Weight': 1.0, 'Thin Wall': True, 'IOR': 1.5})
        fm = mat(f'frame{k}', hexc(fr), rough=.3, metal=1.)
        bm_ = mat(f'band{k}', hexc(bd), rough=.25, metal=.6)
        w, d = rng.choice([(22, 22), (26, 20), (30, 24), (20, 28), (24, 24), (32, 26)])
        floors = [9, 12, 14, 16, 18, 20, 22, 24, 26, 12, 15, 10][k]
        name = f'design{k}'
        coll(name, link=False)
        glass_tower(name, w, d, floors, bay=rng.choice([1.5, 3.0, 4.5]), glass=gm, frame=fm, band=bm_,
                    light=lights[k % 3], lit=rng.uniform(.4, .7), seed=k + 20, band_h=rng.choice([CEIL + .02, 1.2]))
        coll(name, link=False)
        DESIGNS.append({'c': COLL[name], 'w': w, 'd': d, 'h': floors * FH})

# ---------------------------------------------------------------- the four story floors
GH = {}       # ghost roots, by name
SPOT = {}     # each ghost's spot (where its line starts), in its own space
STORY_LIGHTS = []   # per floor: list of (light, base power) and emissive materials

def story_floor(i, ghost, floor_mat, gx, gy):
    z = fl(i)
    plane(f'floor{i}', [(X0 + .05, .08, z + .005), (X1 - .05, .08, z + .005), (X1 - .05, 11, z + .005), (X0 + .05, 11, z + .005)], floor_mat, c='story')
    # Core faced in oak, with two lift doors.
    box(f'coreface{i}', -5.6, 5.6, 10.9, 11.0, z, z + FH - SLAB - CEIL, M['core'], c='story')
    for dx in (-1.6, 1.6):
        box(f'lift{i}{dx}', dx - .6, dx + .6, 10.86, 10.9, z, z + 2.4, M['door'], c='story')
    # Back walls either side of the core.
    box(f'wallL{i}', X0 + .1, -5.6, 10.9, 11.0, z, z + FH - SLAB - CEIL, M['core'], c='story')
    box(f'wallR{i}', 5.6, X1 - .1, 10.9, 11.0, z, z + FH - SLAB - CEIL, M['core'], c='story')
    # Ceiling lights: linear panels, and real area lights to light the room.
    cz = z + FH - SLAB - CEIL - .01
    em = light_panel_mat(f'panel{i}', 6.0)
    panels = Batch(f'panels{i}', c='story')
    lights = []
    for cx in (-9, -4.5, 0, 4.5, 9):
        for cy in (2.2, 5.2, 8.2):
            panels.quad([(cx - 1.4, cy - .09, cz), (cx - 1.4, cy + .09, cz), (cx + 1.4, cy + .09, cz), (cx + 1.4, cy - .09, cz)], em)
        ld = bpy.data.lights.new(f'area{i}_{cx}', 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = 2.8, 7.0
        ld.color = hexc('#ffe7c9'); lo = bpy.data.objects.new(ld.name, ld); lo.location = (cx, 5.2, cz - .02)
        lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
        coll('story').objects.link(lo); lights.append((ld, 260.0))
    panels.done()
    # A warm key on the agent from the room side, so it reads against the glass reflections.
    kd = bpy.data.lights.new(f'key{i}', 'AREA'); kd.shape = 'DISK'; kd.size = 1.6; kd.color = hexc('#fff3e6')
    ko = bpy.data.objects.new(kd.name, kd); ko.location = (gx - 1.2, gy - 1.6, z + 2.6)
    ko.visible_camera = ko.visible_glossy = ko.visible_transmission = False
    ko.rotation_euler = (Vector((gx, gy, z + 1.3)) - ko.location).to_track_quat('-Z', 'Y').to_euler()
    coll('story').objects.link(ko); lights.append((kd, 60.0))
    STORY_LIGHTS.append({'lights': lights, 'emit': em})
    ghost_at(ghost, gx, gy, z + .5)

def ghost_at(name, x, y, z):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{GHOSTS}/{name}.glb')
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(f'ghost.{name}', None)
    coll('story').objects.link(root)
    for o in new:
        for c in o.users_collection: c.objects.unlink(o)
        coll('story').objects.link(o)
        if o.parent is None: o.parent = root
        if o.type == 'MESH':
            for s in o.material_slots:
                m = s.material
                if not m or not m.node_tree: continue
                b = m.node_tree.nodes.get('Principled BSDF')
                if not b: continue
                # The brand's ghosts glow a little, like in the app.
                src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
                if src: m.node_tree.links.new(src, b.inputs['Emission Color'])
                b.inputs['Emission Strength'].default_value = .18
                b.inputs['Coat Weight'].default_value = .35
                b.inputs['Coat Roughness'].default_value = .15
    root.location = (x, y, z); root.scale = (GHOST_H,) * 3
    GH[name] = root
    # Where its line starts: in front of its chest (finanzas: its clipboard).
    SPOT[name] = Vector((.0, -.32, .5))
    clip = [o for o in new if o.name.startswith('clipboard')]
    if clip:
        bpy.context.view_layer.update()
        ws = [clip[0].matrix_world @ Vector(c) for c in clip[0].bound_box]
        c = sum(ws, Vector()) / 8
        SPOT[name] = root.matrix_world.inverted() @ c

def furnish():
    # Floor 3, Contabilidad: an oak desk by the window, files and a laptop; a second desk behind.
    z = fl(3); gx, gy = GX, 3.3
    desk(gx, gy - .95, z, 2.0, .85)
    laptop(gx - .35, gy - 1.05, z + .76, rot=math.pi)
    prop('office_notepads', gx + .55, gy - 1.05, z + .76, rot=.3, s=.55)
    prop('stationery_supplies', gx + .82, gy - .75, z + .76, rot=2.6)
    prop('potted_plant_04', gx - .85, gy - .7, z + .76, s=1.1)
    desk(-.6, 7.0, z, 2.0, .85); prop('modern_arm_chair_01', -.6, 7.8, z, rot=math.pi * .95)
    laptop(-.7, 6.95, z + .76, rot=0)
    desk(5.4, 6.6, z, 2.0, .85); prop('modern_arm_chair_01', 5.3, 7.5, z, rot=math.pi * 1.05)
    laptop(5.5, 6.55, z + .76, rot=0)
    prop('potted_plant_02', 7.4, 9.6, z, s=1.4)
    prop('drawer_cabinet', -1.2, 10.55, z, rot=math.pi)
    prop('drawer_cabinet', -2.4, 10.55, z, rot=math.pi)
    prop('decorative_book_set_01', -2.9, 10.55, z + 1.88, rot=0, s=.9)
    prop('potted_plant_01', 4.3, 9.6, z, s=1.2)
    prop('potted_plant_02', -9.5, 2.0, z, s=1.3)
    for px, py in ((gx, gy - .95), (-.6, 7.0), (5.4, 6.6)):
        prop('modern_ceiling_lamp_01', px, py, fl(4) - SLAB - CEIL - .95, s=1.0)
    # Floor 2, Atención: a reception counter with oak slats and a marble top; a lounge behind.
    z = fl(2); gx, gy = GX, 3.4
    counter(gx, gy - .9, z)
    prop('sofa_02', -4.6, 7.4, z, rot=0)
    prop('modern_coffee_table_02', -4.6, 5.6, z, s=.9)
    prop('mid_century_lounge_chair', -7.6, 5.4, z, rot=-1.9)
    prop('mid_century_lounge_chair', 5.8, 6.0, z, rot=2.3)
    prop('potted_plant_01', -9.8, 8.8, z, s=1.3)
    prop('potted_plant_02', 8.2, 8.5, z, s=1.4)
    prop('potted_plant_04', gx + .9, gy - 1.0, z + .94, s=1.2)
    laptop(gx - .5, gy - .7, z + .78, rot=math.pi)
    # Floor 1, Marketing: a white table with tins and jars ready for a photo, a softbox and a backdrop.
    z = fl(1); gx, gy = GX, 3.3
    desk(gx, gy - .95, z, 2.2, .9, top=M['white'])
    prop('long_life_food', gx + .05, gy - 1.08, z + .76, rot=.12, s=1.1)
    prop('russian_food_cans_01', gx + .62, gy - 1.0, z + .76, rot=-.3, s=1.5)
    prop('Camera_01', gx - .8, gy - 1.1, z + .76, rot=.9, s=1.1)
    prop('standing_picture_frame_01', gx + .9, gy - .8, z + .76, rot=-.4, s=1.1)
    softbox(-2.6, 3.0, z)
    prop('projector_screen', -1.0, 6.2, z, rot=0, s=1.3)
    prop('wooden_display_shelves_01', 5.4, 10.6, z, rot=math.pi)
    for k, xx in enumerate((4.9, 5.4, 5.9)):
        prop('long_life_food', xx, 10.55, z + .82, rot=math.pi, s=.8)
    prop('potted_plant_02', 8.6, 3.0, z, s=1.3)
    prop('potted_plant_01', -9.5, 8.5, z, s=1.2)
    # Floor 0, Compras: steel shelving with boxes and tins, a hand truck and a stack to check.
    z = fl(0); gx, gy = GX, 3.4
    for sx in (-6.8, -3.9):
        shelf_row(sx, 7.8, z)
    shelf_row(5.4, 7.8, z); shelf_row(8.3, 7.8, z)
    for sx in (-1.4, 1.0, 3.4):
        shelf_row(sx, 10.4, z)
    prop('hand_truck', gx - 1.25, gy - .3, z, rot=.5)
    for k, (bx, by, bz, r) in enumerate([(0, 0, 0, .1), (.45, .05, 0, -.1), (.2, 0, .34, .25)]):
        prop('cardboard_box_01', gx + 1.0 + bx, gy - .9 + by, z + bz, rot=r)
    prop('plastic_crate_01', gx - .6, gy - 1.2, z, rot=.3)
    prop('wooden_crate_02', -1.6, 5.2, z, rot=.2)
    prop('potted_plant_02', -10.0, 2.2, z, s=1.3)

def desk(x, y, z, w, d, top=None):
    top = top or M['oak']
    box(f'desktop{x}{y}{z}', x - w / 2, x + w / 2, y - d / 2, y + d / 2, z + .72, z + .76, top, c='story', bevel=.006)
    for sx in (-1, 1):
        box(f'leg{x}{y}{z}{sx}', x + sx * (w / 2 - .08) - .03, x + sx * (w / 2 - .08) + .03, y - d / 2 + .06, y + d / 2 - .06, z, z + .72, M['steel'], c='story')

def laptop(x, y, z, rot):
    root = bpy.data.objects.new('laptop', None); root.location = (x, y, z); root.rotation_euler = (0, 0, rot)
    coll('story').objects.link(root)
    b = box('lap_base', -.17, .17, -.12, .12, 0, .015, M['door'], c='story', bevel=.003); b.parent = root
    lid = box('lap_lid', -.17, .17, -.006, .006, 0, .23, M['door'], c='story', bevel=.003); lid.parent = root
    lid.location = (0, .12, .015); lid.rotation_euler = (-.3, 0, 0)
    sc = box('lap_scr', -.155, .155, -.0075, -.0065, .012, .215, M['screen'], c='story'); sc.parent = lid

def counter(x, y, z):
    box('counter_top', x - 1.6, x + 1.6, y - .45, y + .3, z + .9, z + .94, M['marble'], c='story', bevel=.006)
    box('counter_body', x - 1.55, x + 1.55, y - .38, y + .28, z, z + .9, M['black'], c='story')
    slats = Batch('counter_slats', c='story')
    n = 40
    for k in range(n):
        sx = x - 1.55 + (k + .5) * 3.1 / n
        slats.box(sx - .028, sx + .028, y - .46, y - .38, z + .05, z + .9, M['oak'])
    slats.done()
    box('counter_desk', x - 1.5, x + 1.5, y + .28, y + .75, z + .74, z + .78, M['oak'], c='story')

def softbox(x, y, z):
    cyl('sb_pole', x, y, z, z + 1.7, .015, M['steel'], c='story')
    for a in range(3):
        ang = a * 2.094
        o = cyl(f'sb_leg{a}', 0, 0, 0, .55, .01, M['steel'], c='story')
        o.location = (x + .2 * math.cos(ang), y + .2 * math.sin(ang), z); o.rotation_euler = (.4 * math.sin(ang), -.4 * math.cos(ang), 0)
    head = box('sb_head', -.45, .45, -.18, .18, -.35, .35, M['black'], c='story')
    face = plane('sb_face', [(-.42, -.185, -.32), (.42, -.185, -.32), (.42, -.185, .32), (-.42, -.185, .32)], emit_mat('softbox', hexc('#fff8ee'), 9.0), c='story')
    face.parent = head
    head.location = (x, y, z + 1.8); head.rotation_euler = (0, 0, -2.4)
    ld = bpy.data.lights.new('softbox', 'AREA'); ld.size, ld.shape = .8, 'SQUARE'; ld.energy = 120; ld.color = hexc('#fff8ee')
    lo = bpy.data.objects.new('softbox_light', ld); lo.parent = head
    lo.visible_camera = lo.visible_glossy = False; lo.location = (0, -.2, 0); lo.rotation_euler = (math.pi / 2, 0, 0)
    coll('story').objects.link(lo)

def shelf_row(x, y, z):
    prop('steel_frame_shelves_01', x, y, z, rot=0, s=1.0)
    rng = random.Random(int(x * 10))
    for lvl in (.05, .56, 1.07, 1.58):
        for k in range(3):
            if rng.random() < .9:
                pid = rng.choice(['cardboard_box_01', 'cardboard_box_01', 'plastic_crate_01', 'long_life_food'])
                prop(pid, x - .36 + k * .36, y + rng.uniform(-.04, .04), z + lvl + .02, rot=rng.uniform(-.15, .15) + (math.pi / 2 if pid == 'cardboard_box_01' else 0), s=.68 if pid == 'cardboard_box_01' else .85)

# ---------------------------------------------------------------- the street and the city
def street():
    plane('road', [(-900, -40, 0), (900, -40, 0), (900, -4, 0), (-900, -4, 0)], M['asphalt'], c='city')
    box('pavement', -900, 900, -4, TD + 30, -.2, .15, M['pavement'], c='city')
    box('curb', -900, 900, -4.1, -3.9, -.2, .17, M['concrete'], c='city')
    plane('ground', [(-2000, -2000, -.05), (2000, -2000, -.05), (2000, 2000, -.05), (-2000, 2000, -.05)], M['asphalt'], c='city')
    # Street lights: slim poles with a warm head.
    head = emit_mat('lamp', hexc('#ffd59a'), 30)
    for k in range(-6, 7):
        x = k * 18 + 4
        cyl(f'pole{k}', x, -4.6, .15, 7.5, .07, M['steel'], c='city', seg=12)
        box(f'arm{k}', x - .05, x + .05, -6.2, -4.6, 7.4, 7.5, M['steel'], c='city')
        box(f'head{k}', x - .14, x + .14, -6.6, -6.0, 7.3, 7.42, M['steel'], c='city')
        plane(f'glow{k}', [(x - .12, -6.58, 7.29), (x + .12, -6.58, 7.29), (x + .12, -6.02, 7.29), (x - .12, -6.02, 7.29)], head, c='city')
        ld = bpy.data.lights.new(f'street{k}', 'SPOT'); ld.energy = 900; ld.spot_size = 1.9; ld.color = hexc('#ffcf8f'); ld.shadow_soft_size = .3
        lo = bpy.data.objects.new(ld.name, ld); lo.location = (x, -6.3, 7.2); coll('city').objects.link(lo)

def wide_camera_xy():
    """Where the wide shot's camera stands (az -0.42 to -0.6), so no block stands in its way."""
    out = []
    for az in (-.42, -.6):
        d = WIDE_D
        out.append((math.sin(az) * d, 9 - math.cos(az) * d))
    return out

def blocked(cx, cy, r):
    for camx, camy in wide_camera_xy():
        # Distance from the block to the segment camera -> tower.
        tx, ty = 0, 9; vx, vy = tx - camx, ty - camy
        t = max(0, min(1, ((cx - camx) * vx + (cy - camy) * vy) / (vx * vx + vy * vy)))
        if math.hypot(cx - (camx + t * vx), cy - (camy + t * vy)) < r + 45: return True
    return False

def city():
    rng = random.Random(11)
    designs()
    root = coll('city')
    def place(x, y, hmax, rot=None):
        fit = [d for d in DESIGNS if d['h'] <= hmax] or [min(DESIGNS, key=lambda d: d['h'])]
        d = rng.choice(fit)
        o = bpy.data.objects.new('bld', None); o.instance_type = 'COLLECTION'; o.instance_collection = d['c']
        o.location = (x, y, 0); o.rotation_euler = (0, 0, rot if rot is not None else rng.choice([0, math.pi / 2, math.pi, -math.pi / 2]))
        root.objects.link(o)
    # Neighbours on the street, facing it, lower than the tower and set back from it.
    place(-40, 4, 60, 0); place(40, 2, 70, 0); place(78, 6, 50, 0); place(-78, 4, 80, 0)
    for gx in range(-12, 13):
        for gy in range(-10, 14):
            cx, cy = gx * 70, gy * 70 + 35
            if abs(gx) <= 1 and -1 <= gy <= 1: continue   # the tower's own block, the street and the one behind
            if -1 <= gy <= 0 and abs(gx) <= 2: continue
            d = math.hypot(cx, cy - 250)
            if d > 1000: continue
            for sub in range(rng.choice([1, 2])):
                ox, oy = (rng.uniform(-12, 12), rng.uniform(-12, 12)) if sub == 0 else (rng.choice([-18, 18]), rng.choice([-18, 18]))
                x, y = cx + ox, cy + oy
                if cy < 60 and blocked(x, y, 22): continue
                near = math.hypot(x, y - 9)
                hmax = 150 if y > 60 else 70
                hmax *= max(.4, 1.2 - d / 900)
                if near < 450: hmax = min(hmax, 34 + near * .18)   # nothing near the tower outgrows it
                place(x, y, max(hmax, 30))
    # Street lights across the city: small warm points along the avenues.
    B = Batch('citydots', c='city')
    em = emit_mat('citydots', hexc('#ffc27a'), 18)
    for gx in range(-13, 14):
        for t in range(-40, 41):
            x = gx * 70; y = t * 23 + 35
            if math.hypot(x, y - 250) > 1000 or (abs(x) < 40 and -45 < y < 40): continue
            B.box(x - .35, x + .35, y - .35, y + .35, 7, 7.5, em)
    B.done()

def world():
    w = bpy.data.worlds.new('dusk'); bpy.context.scene.world = w
    nt = w.node_tree; N, L = nt.nodes, nt.links
    for n in list(N): N.remove(n)
    sky = N.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
    sky.sun_disc = False; sky.sun_elevation = math.radians(float(opt('--sunel', -2.5))); sky.sun_rotation = math.radians(float(opt('--sunrot', 20)))
    sky.altitude = 200; sky.air_density = 1.2; sky.aerosol_density = 1.6
    bg = N.new('ShaderNodeBackground'); bg.inputs['Strength'].default_value = float(opt('--sky', 1.4))
    out = N.new('ShaderNodeOutputWorld')
    L.new(sky.outputs['Color'], bg.inputs['Color']); L.new(bg.outputs[0], out.inputs['Surface'])
    w.mist_settings.start, w.mist_settings.depth, w.mist_settings.falloff = 380, 1400, 'QUADRATIC'

def compositor():
    """Haze on far things (not on the sky, which keeps its dusk gradient) and a soft glow on the lights."""
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.view_layers[0].use_pass_environment = True
    ng = bpy.data.node_groups.new('post', 'CompositorNodeTree'); sc.compositing_node_group = ng
    ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N, L = ng.nodes, ng.links
    rl = N.new('CompositorNodeRLayers')
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MIX'
    L.new(rl.outputs['Mist'], mix.inputs['Factor'])
    L.new(rl.outputs['Image'], mix.inputs['A'])
    mix.inputs['B'].default_value = (*[c * .5 for c in hexc('#5d6a8c')], 1)
    keep = N.new('CompositorNodeSetAlpha')
    L.new(mix.outputs['Result'], keep.inputs['Image']); L.new(rl.outputs['Alpha'], keep.inputs['Alpha'])
    over = N.new('CompositorNodeAlphaOver')
    L.new(rl.outputs['Environment'], over.inputs['Background']); L.new(keep.outputs['Image'], over.inputs['Foreground'])
    gl = N.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Fog Glow'
    gl.inputs['Quality'].default_value = 'High'
    gl.inputs['Threshold'].default_value = 1.4
    gl.inputs['Strength'].default_value = .35
    L.new(over.outputs['Image'], gl.inputs['Image'])
    out = N.new('NodeGroupOutput')
    L.new(gl.outputs['Image'], out.inputs[0])

# ---------------------------------------------------------------- the camera, driven by the scroll
CAM = None
def camera():
    global CAM
    cd = bpy.data.cameras.new('cam'); CAM = bpy.data.objects.new('cam', cd)
    bpy.context.scene.collection.objects.link(CAM); bpy.context.scene.camera = CAM
    cd.sensor_fit = 'AUTO'; cd.sensor_width = 36; cd.clip_start = .05; cd.clip_end = 5000

def body(name):
    r = GH[name]; return r.matrix_world @ Vector((0, 0, .5))

def spot(name):
    return GH[name].matrix_world @ SPOT[name]

def vfov(lens):
    sc = bpy.context.scene; w, h = sc.render.resolution_x, sc.render.resolution_y
    big = 2 * math.atan(18 / lens)
    return big if h >= w else 2 * math.atan(math.tan(big / 2) * h / w)

def dist_for(size, share, lens):
    return size / share / (2 * math.tan(vfov(lens) / 2))

def keys():
    """Camera keyframes [p, view]: view = target, az, el (radians), dist, lens, f-stop, and where the target
    sits on the frame (sx, sy, 0..1 from the top left)."""
    D = VARIANT == 'desktop'
    k = []
    # Hero: from across the street, looking up the tower; the headline sits on the sky and the glass.
    hero = dict(target=Vector((0, 9, 40)), el=-.70, dist=59.4, lens=20 if D else 15, f=16, sx=.5, sy=.4 if D else .5)
    k.append((0, {**hero, 'az': .14}))
    k.append((HERO_END, {**hero, 'az': .1, 'dist': 57}))
    lens = 35 if D else 30
    for n, fi in enumerate(PAGE_ORDER):
        g = STORY[fi]; t = body(g)
        v = dict(target=t, el=.05, lens=lens, f=2.2, dist=dist_for(GHOST_H, .5 if D else .3, lens), sx=.54 if D else .5, sy=.5 if D else .45)
        if n > 0:
            a = body(STORY[PAGE_ORDER[n - 1]])
            k.append((BEATS[n]['s'] + TRAVEL * .5, dict(target=(a + t) / 2, az=.03, el=.07, lens=lens, f=8, dist=dist_for(FH * 1.9, .9, lens), sx=.5, sy=.5)))
        else:
            # From the street up to the top story floor, the camera rises along the glass.
            k.append((BEATS[0]['s'] + TRAVEL * .45, dict(target=t + Vector((0, 0, 2.5)), az=.08, el=-.12, lens=lens, f=8, dist=dist_for(FH * 3.4, .9, lens), sx=.5, sy=.5)))
        k.append((BEATS[n]['a'], {**v, 'az': -.08}))
        k.append((BEATS[n]['e'], {**v, 'az': .16}))
    wl = 30 if D else 24
    wide = dict(target=Vector((0, 9, FLOORS * FH * .46)), el=.13, lens=wl, f=16, sx=.5, sy=.5 if D else .44)
    wide['dist'] = WIDE_D / math.cos(.13)
    k.append((FINAL[0], dict(target=body(STORY[0]) + Vector((0, 0, 6)), az=.3, el=.1, lens=lens, f=8, dist=dist_for(FH * 4.5, .9, lens), sx=.5, sy=.5)))
    k.append((FINAL[1], {**wide, 'az': -.42}))
    k.append((1, {**wide, 'az': -.6}))
    return k

def ease(t):
    return 4 * t ** 3 if t < .5 else 1 - (-2 * t + 2) ** 3 / 2

def view_at(K, p):
    i = 0
    while i < len(K) - 2 and p > K[i + 1][0]: i += 1
    (p0, a), (p1, b) = K[i], K[i + 1]
    t = ease(min(1, max(0, (p - p0) / (p1 - p0)))) if p1 > p0 else 1
    mix = lambda x, y: x + (y - x) * t
    return dict(target=a['target'].lerp(b['target'], t), az=mix(a['az'], b['az']), el=mix(a['el'], b['el']),
                dist=math.exp(mix(math.log(a['dist']), math.log(b['dist']))), lens=mix(a['lens'], b['lens']),
                f=math.exp(mix(math.log(a['f']), math.log(b['f']))),
                sx=mix(a['sx'], b['sx']), sy=mix(a['sy'], b['sy']))

def set_camera(v):
    t, az, el, d = v['target'], v['az'], v['el'], v['dist']
    pos = t + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d
    CAM.location = pos
    CAM.rotation_euler = (t - pos).to_track_quat('-Z', 'Y').to_euler()
    cd = CAM.data; cd.lens = v['lens']
    # Depth of field: shallow on the agents, everything sharp in the wide shots.
    cd.dof.use_dof = True; cd.dof.focus_distance = d; cd.dof.aperture_fstop = v['f']
    sc = bpy.context.scene; w, h = sc.render.resolution_x, sc.render.resolution_y
    big = max(w, h)
    # Lens shift puts the target at (sx, sy) on the frame instead of its centre.
    cd.shift_x = -(v['sx'] - .5) * w / big
    cd.shift_y = (v['sy'] - .5) * h / big

def lit_at(p):
    """How lit each story floor is (floor 0 up to 3): dim until its agent is done, then full."""
    out = [0.] * 4
    for n, fi in enumerate(PAGE_ORDER):
        d = BEATS[n]['a'] + HOLD * DONE_AT[n]
        out[fi] = min(1, max(0, (p - (d - .01)) / .014))
    return out

def apply(p):
    set_camera(view_at(KEYS, p))
    for fi, on in enumerate(lit_at(p)):
        L = STORY_LIGHTS[fi]
        k = .22 + .78 * on
        for ld, base in L['lights']: ld.energy = base * k
        L['emit'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 6.0 * k
    # The ghosts float, a slow bob that follows the scroll.
    for n, name in enumerate(STORY):
        r = GH[name]; r['z0'] = r.get('z0', r.location.z)
        r.location.z = r['z0'] + math.sin(p * 60 + n * 1.7) * .035
        r.rotation_euler.z = math.sin(p * 37 + n) * .06 + TURN[name]
    bpy.context.view_layer.update()

TURN = {'base': .25, 'redes': .2, 'secretaria': .18, 'finanzas': .22}

def spots_now():
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; out = []
    for fi in PAGE_ORDER:
        c = world_to_camera_view(sc, CAM, spot(STORY[fi]))
        out.append([round(c.x, 4), round(1 - c.y, 4)] if c.z > 0 else None)
    return out

# ---------------------------------------------------------------- build and render
sc = reset()
materials()
M['upper_light'] = emit_mat('upper_light', hexc('#f6efe2'), 11.0)
tower()
story_floor(0, 'base', M['concrete'], GX, 3.4)
story_floor(1, 'redes', M['floor_oak'], GX, 3.3)
story_floor(2, 'secretaria', M['marble'], GX, 3.4)
story_floor(3, 'finanzas', M['floor_oak'], GX, 3.3)
furnish()
street(); city(); world(); compositor(); camera()
for name in STORY: GH[name].rotation_euler.z = TURN[name]
bpy.context.view_layer.update()
KEYS = keys()

os.makedirs(OUT, exist_ok=True)
if '--save' in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/scene.blend')
if '--photo' in ARGS:
    # The photo in the Instagram draft: the tins on the studio table, the agent soft behind them.
    apply(.6)
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    t = Vector((GX + .15, 3.3 - 1.05, fl(1) + .86))
    set_camera(dict(target=t, az=-.25, el=.14, dist=1.55, lens=50, f=2.2, sx=.5, sy=.56))
    sc.render.filepath = f'{OUT}/../photo.png'
    bpy.ops.render.render(write_still=True)
    sys.exit(0)
if opt('--still') is not None:
    for p in opt('--still').split(','):
        apply(float(p))
        sc.render.filepath = f'{OUT}/still-{p}.png'
        bpy.ops.render.render(write_still=True)
    sys.exit(0)
PS = samples()
a, b = (int(x) for x in opt('--frames', f'0:{len(PS)}').split(':'))
meta_path = f'{OUT}/frames.json'
meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
meta.update({'w': sc.render.resolution_x, 'h': sc.render.resolution_y, 'p': PS})
meta.setdefault('spots', [None] * len(PS))
for n in range(a, min(b, len(PS))):
    apply(PS[n])
    meta['spots'][n] = spots_now()
    sc.render.filepath = f'{OUT}/f{n:03d}.png'
    if not os.path.exists(sc.render.filepath) or '--force' in ARGS:
        bpy.ops.render.render(write_still=True)
    json.dump(meta, open(meta_path, 'w'))
    print('FRAME', n, PS[n], flush=True)
