"""A small company's building on a neighbourhood corner at dusk: builds the scene in Blender and renders
the scroll story as frames.

blender -b --factory-startup --python render/scene.py -- <variant> [options]   (docs/story.md)
  variant: desktop (16:9) or mobile (9:16)
  --frames a:b   render only these sample frames (default: all)
  --still p,p    render single scroll positions (0..1) to out/<variant>/still-<p>.png
  --photo        render the Instagram draft's photo to out/photo.png
  --scale s      resolution scale for quick previews (default 1)
  --samples n    Cycles samples (default 48)
  --force        render frames again even if they exist
  --look r=l,..  a room's look, to compare: books, admin (the offices), shop, stock; a (default), b or c
  --save         also save the .blend next to the frames

The building: the shop and its warehouse on the ground floor, offices on the two floors above. One agent
works in each place. The story follows the page's scroll beats (src/scripts/story.ts): hero, then for
each agent a travel and a hold, then the wide shot over the neighbourhood. Every sample frame is a scroll
position p; frames.json lists them with where each agent's spot lands on the frame, so the page can draw
its lines from the right place.
Models and textures: render/fetch.sh (Poly Haven, CC0) into render/assets. The ghosts are the app's
3D models, read from its checkout beside this one (APP_DIR, default ../app). The signs use DIN Condensed
from macOS; elsewhere Blender's own font stands in.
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
# The first of these that exists: DIN Condensed on macOS, Open Sans Condensed on Linux.
FONT = next((f for f in ('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf',
                         '/usr/share/fonts/TTF/OpenSans-CondensedBold.ttf') if os.path.exists(f)), '')
OUT = f'{HERE}/out/{VARIANT}'
random.seed(7)

# ---------------------------------------------------------------- the building's measures (metres)
# The company's building stands on the corner: x from 0 (the side street) to W, y from 0 (the street
# front, facing -y) to D. Three storeys: the ground floor, taller, and two office floors.
W, D = 18.0, 14.0
GF, FH, SLAB = 4.2, 3.3, .3            # ground floor height, office floor to ceiling, slab
def fl(i):  # the finished floor level of storey i
    return 0. if i == 0 else GF + SLAB + (i - 1) * (FH + SLAB)
def ceil(i):
    return GF if i == 0 else fl(i) + FH
TOP = ceil(2) + SLAB                    # the roof
GHOST_H = 1.4
# How high each agent floats: low behind a desk, so its tail shows under the desktop (Álvaro, 2026-12-27).
HOVER = {'finanzas': .32, 'secretaria': .2, 'redes': .2, 'base': .5}
# Rooms at a real size (Álvaro, 2026-12-27: «not so big»). Each office floor is three rooms behind its four
# windows: the agent's office (one window, ROOM), a bigger office on the left and a small room on the right,
# all 5.2 m deep. On the ground floor the shop and the warehouse end at SHOP_BACK; the hall stands beside.
BACK = 5.2                              # the office floors' back wall
ROOM = (9.1, 13.5)                      # the agent's office on each office floor, between two window piers
DOOR = (9.4, 10.2)                      # its door, in the back wall
SHOP = (6.0, 15.5)                      # the shop, from the warehouse wall to the hall
SHOP_BACK = 7.0                         # the shop's and the warehouse's back wall
# The agents in the page's order (src/components/Story.astro): Contabilidad on the second floor, Administración
# on the first, Marketing in the shop and Compras in the warehouse beside it. The camera goes down the front.
STORY = ['finanzas', 'secretaria', 'redes', 'base']
GPOS = {'finanzas': (11.3, 2.6, fl(2)), 'secretaria': (11.3, 2.6, fl(1)), 'redes': (11.0, 2.5, 0.), 'base': (3.0, 2.8, 0.)}

# Each room's look (render/scene.py --look books=a,...): a, b or c; without it, the picked ones.
LOOK = dict(kv.split('=') for kv in (opt('--look') or '').split(',') if kv)
# Álvaro's picks (2026-12-27): Contabilidad with the modern furniture inside the green study's walls,
# Administración modern with its board on the left wall, the brick shop, the clean hall.
PICKED = {'books': 'b', 'admin': 'b', 'shop': 'a', 'stock': 'b'}
PICKED_WALLS = {'books': 'c', 'admin': 'b'}
def look(room): return LOOK.get(room, PICKED[room])
def walls(room):
    """An office's walls, floor and light: books_walls=… in --look, else the room's own look when it is given."""
    return LOOK.get(f'{room}_walls') or LOOK.get(room) or PICKED_WALLS[room]

# ---------------------------------------------------------------- scroll beats, as in src/scripts/story.ts
HERO_END, TRAVEL, HOLD, FINAL = .05, .065, .125, (.82, .92)
BEATS = []
for i in range(4):
    s = HERO_END + i * (TRAVEL + HOLD)
    BEATS.append({'s': s, 'a': s + TRAVEL, 'e': s + TRAVEL + HOLD})
DONE_AT = [.6, .6, .55, .6]  # share of each hold when its agent is done (page order)
# The opening, inside the hero: the working day ends and each room's light goes off, top floor first;
# then the agents appear in the dark rooms, one after another, with a glow that leaves the room dimly lit.
def lights_off(n): return (.006 + .003 * n, .016 + .003 * n)
def appear(n): return (.024 + .004 * n, .036 + .004 * n)

def samples():
    """The scroll positions rendered: denser while the camera travels, sparser while it holds."""
    ps = []
    def span(a, b, n, end=False):
        for k in range(n + (1 if end else 0)):
            ps.append(a + (b - a) * k / n)
    span(0, HERO_END, 48)   # dense: the owner leaves, the lights go off and the agents appear
    for i, b in enumerate(BEATS):
        span(b['s'] if i else HERO_END, b['a'], 28)
        span(b['a'], b['e'], 24)
    span(BEATS[-1]['e'], FINAL[1], 36)
    span(FINAL[1], 1, 6, end=True)
    return [round(p, 5) for p in ps]

# ---------------------------------------------------------------- scene and render settings
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    # The GPU: Metal on a Mac, OptiX or CUDA on an NVIDIA card elsewhere.
    for kind in (('METAL',) if sys.platform == 'darwin' else ('OPTIX', 'CUDA')):
        devs = prefs.get_devices_for_type(kind)
        if any(d.type == kind for d in devs):
            prefs.compute_device_type = kind
            for d in devs: d.use = d.type == kind
            break
    sc.cycles.device = 'GPU'
    sc.cycles.samples = int(opt('--samples', 64))
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = .015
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

# ---------------------------------------------------------------- material helpers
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

def screen_mat(name):
    """A screen showing a sheet: light cells in a grid of thin lines, gently lit."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree; N, L = nt.nodes, nt.links
    for n in list(N): N.remove(n)
    tc = N.new('ShaderNodeTexCoord'); br = N.new('ShaderNodeTexBrick'); br.offset = 0; br.squash = 1
    br.inputs['Scale'].default_value = 14; br.inputs['Mortar Size'].default_value = .004
    br.inputs['Brick Width'].default_value = .3; br.inputs['Row Height'].default_value = .06
    br.inputs['Color1'].default_value = (*hexc('#f4f7ff'), 1); br.inputs['Color2'].default_value = (*hexc('#e3ebfb'), 1)
    br.inputs['Mortar'].default_value = (*hexc('#9aaed6'), 1)
    L.new(tc.outputs['Object'], br.inputs['Vector'])
    e = N.new('ShaderNodeEmission'); e.inputs['Strength'].default_value = 1.3
    L.new(br.outputs['Color'], e.inputs['Color'])
    L.new(e.outputs[0], N.new('ShaderNodeOutputMaterial').inputs[0])
    return m

def emit_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    nt = m.node_tree; N = nt.nodes
    for n in list(N): N.remove(n)
    e = N.new('ShaderNodeEmission'); o = N.new('ShaderNodeOutputMaterial')
    e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    nt.links.new(e.outputs[0], o.inputs[0])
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
    def __init__(self, name, c='building'):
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

def box(name, x0, x1, y0, y1, z0, z1, m, c='building', bevel=0., into=None):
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

def plane(name, verts, m, c='building', into=None):
    if into is not None:
        into.quad(verts, m); return None
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], [list(range(len(verts)))])
    o = bpy.data.objects.new(name, me); me.materials.append(m); coll(c).objects.link(o)
    return o

def cyl(name, x, y, z0, z1, r, m, c='building', seg=32):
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

# ---------------------------------------------------------------- materials
M = {}
def materials():
    M['slab'] = tex_mat('slab', 'concrete_floor_02', size=3, tint=hexc('#b8b4ae'))
    M['ceiling'] = mat('ceiling', hexc('#e9e8e4'), rough=.8)
    M['wall'] = tex_mat('wall', 'beige_wall_001', size=2.5, tint=hexc('#ffffff'))
    M['skirting'] = mat('skirting', hexc('#3b2f27'), rough=.45)
    M['door_wood'] = tex_mat('door_wood', 'grey_oak_veneer_01', size=1.2, tint=hexc('#5a4030'))
    M['brass'] = mat('brass', hexc('#b8914a'), rough=.3, metal=1.)
    M['rug'] = tex_mat('rug', 'poly_wool_herringbone', size=.8, tint=hexc('#8a7a6a'))
    M['lamp'] = emit_mat('lamp', hexc('#ffd7a0'), 12.0)
    M['oak'] = tex_mat('oak', 'grey_oak_veneer_01', size=1.6)
    M['floor_oak'] = tex_mat('floor_oak', 'laminate_floor_02', size=2.2)
    M['marble'] = tex_mat('marble', 'marble_01', size=2.0, rough_k=.5)
    M['concrete'] = tex_mat('concrete', 'concrete_floor_02', size=3.0)
    M['tile'] = mat('tile', hexc('#d6d2ca'), rough=.32)
    M['stone'] = tex_mat('stone', 'concrete_floor_02', size=1.5, tint=hexc('#a49c90'))
    M['steel'] = mat('steel', hexc('#1d1f24'), rough=.35, metal=.9)
    M['white'] = mat('white', hexc('#f1f0ec'), rough=.35)
    M['black'] = mat('black', hexc('#121317'), rough=.4)
    M['screen'] = emit_mat('screen', hexc('#dfe9ff'), 3.0)
    M['asphalt'] = tex_mat('asphalt', 'asphalt_floor', size=4.0, tint=hexc('#7d7f86'))
    M['pavement'] = tex_mat('pavement', 'concrete_floor_02', size=2.5, tint=hexc('#a7a39c'))
    M['door'] = mat('door', hexc('#8d8f94'), rough=.25, metal=1.)
    M['line'] = mat('line', hexc('#e8e6df'), rough=.6)
    # Low-reflection glass, so the rooms read clearly from outside.
    M['clear'] = mat('clear_glass', hexc('#e6eef0'), rough=.02, **{'Transmission Weight': 1.0, 'Thin Wall': True, 'IOR': 1.18})
    M['plaster'] = mat('plaster', hexc('#dcc8a4'), rough=.88)
    M['shutter'] = ribbed('shutter', '#7b8087', scale=14, axis='Z')
    M['shutter_old'] = ribbed('shutter_old', '#5f646b', scale=14, axis='Z')
    M['awning'] = mat('awning', hexc('#2f5e52'), rough=.85)
    M['signboard'] = mat('signboard', hexc('#1a1f2a'), rough=.4)
    M['signlight'] = emit_mat('signlight', hexc('#fff3dd'), 6.0)
    M['signwarm'] = emit_mat('signwarm', hexc('#ffb25c'), 7.0)
    # The rooms' dressing (dress).
    M['panel'] = tex_mat('panel', 'wooden_panels', size=2.4, tint=hexc('#ffffff'))
    M['brick'] = tex_mat('brick', 'brick_wall_02', size=2.6, tint=hexc('#e8d6c4'))
    M['block'] = tex_mat('block', 'concrete_block_wall', size=2.6, tint=hexc('#ffffff'))
    M['pallet'] = mat('pallet', hexc('#b08a5e'), rough=.85)
    M['cork'] = mat('cork', hexc('#a8794e'), rough=.95)
    M['notes'] = [mat(f'note{k}', hexc(c), rough=.8) for k, c in enumerate(['#f6d66b', '#f4a7b9', '#8fd3f4', '#a8e6a1', '#f7f3ea'])]
    M['paper'] = mat('paper', hexc('#f4f2ec'), rough=.7)
    M['envelope'] = mat('envelope', hexc('#e7d7b6'), rough=.75)
    M['ink'] = mat('ink', hexc('#3a3f4c'), rough=.7)
    M['mug'] = mat('mug', hexc('#2f5e52'), rough=.3)
    M['files'] = [mat(f'file{k}', hexc(c), rough=.5) for k, c in enumerate(['#2c4a7a', '#7a2c2c', '#3d6b45'])]
    M['chalk'] = emit_mat('chalk', hexc('#f2efe6'), .8)   # lit a little, so it reads from the street at night
    M['white_wall'] = tex_mat('white_wall', 'painted_plaster_wall', size=2.5, tint=hexc('#ffffff'))
    M['green_wall'] = tex_mat('green_wall', 'painted_plaster_wall', size=2.5, tint=hexc('#3f6656'))
    M['brick_old'] = tex_mat('brick_old', 'brick_wall_02', size=2.6, tint=hexc('#c99a7c'))
    M['tiles'] = tex_mat('tiles', 'long_white_tiles', size=1.2, tint=hexc('#ffffff'))
    M['planks'] = tex_mat('planks', 'white_planks_clean', size=2.4, tint=hexc('#ffffff'))
    M['terracotta'] = tex_mat('terracotta', 'terracotta_floor_tiles', size=1.6)
    M['polished'] = tex_mat('polished', 'smooth_concrete_floor', size=3.0, tint=hexc('#d9d9d6'), rough_k=.6)
    M['epoxy'] = mat('epoxy', hexc('#7c8088'), rough=.3)
    M['lane'] = mat('lane', hexc('#f2c230'), rough=.5)
    M['old_wood'] = tex_mat('old_wood', 'old_wood_floor', size=2.2)
    M['dark_oak'] = tex_mat('dark_oak', 'laminate_floor_02', size=2.2, tint=hexc('#9a7a5e'))
    # A screen in use: a cool page with darker lines, gently lit.
    M['ui'] = screen_mat('ui')
    M['ui_dim'] = emit_mat('ui_dim', hexc('#3b4a6b'), 1.2)
    M['signs'] = [emit_mat(f'sign{k}', hexc(c), 6.0) for k, c in enumerate(['#fff3dd', '#ffb25c', '#59e0a2', '#8fc3ff', '#ff8a7a'])]
    # Neighbours' windows: dark, or lit warm or cool, some with a curtain half drawn.
    M['windark'] = mat('windark', hexc('#0e1219'), rough=.06, metal=.2)
    M['lit'] = [emit_mat(f'lit{k}', hexc(c), s) for k, (c, s) in enumerate([('#ffd9a8', 2.2), ('#ffe6c4', 3.2), ('#ffcf96', 1.6), ('#d8e4ff', 1.2)])]
    M['curtain'] = emit_mat('curtain', hexc('#f3d6b0'), .9)
    M['roof'] = tex_mat('roof', 'concrete_floor_02', size=3, tint=hexc('#c9c2b6'))

def ribbed(name, color, scale=9.0, axis='X', metal=.6, rough=.42):
    """Corrugated metal (roller shutters): wave bands in object space, as a bump."""
    m = mat(name, hexc(color), rough=rough, metal=metal)
    nt = m.node_tree; N, L = nt.nodes, nt.links; b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord'); w = N.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'; w.bands_direction = axis; w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 0
    L.new(tc.outputs['Object'], w.inputs['Vector'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .02
    L.new(w.outputs['Color'], bp.inputs['Height']); L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def light_panel_mat(name, k):
    return emit_mat(name, hexc('#fff1dc'), k)

# ---------------------------------------------------------------- building helpers
def wall(B, axis, coord, thick, a0, a1, z0, z1, holes, m):
    """A wall with rectangular openings (a0, a1, z0, z1). axis 'y': it runs along x, from y=coord;
    axis 'x': it runs along y, from x=coord."""
    cuts = sorted({a0, a1, *[h[0] for h in holes], *[h[1] for h in holes]})
    def piece(s0, s1, za, zb):
        if zb - za < 1e-3 or s1 - s0 < 1e-3: return
        if axis == 'y': B.box(s0, s1, coord, coord + thick, za, zb, m)
        else: B.box(coord, coord + thick, s0, s1, za, zb, m)
    for s0, s1 in zip(cuts, cuts[1:]):
        hs = sorted([h for h in holes if h[0] <= s0 + 1e-6 and h[1] >= s1 - 1e-6], key=lambda h: h[2])
        z = z0
        for h in hs:
            piece(s0, s1, z, h[2]); z = max(z, h[3])
        piece(s0, s1, z, z1)

def glazing(B, x0, x1, y, z0, z1, splits=()):
    """A window's glass and its frame, with mullions at the given x."""
    plane(f'glass{x0}{z0}', [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], M['clear'])
    for x in (x0, x1, *splits):
        B.box(x - .04, x + .04, y - .05, y + .05, z0, z1, M['steel'])
    B.box(x0, x1, y - .05, y + .05, z1 - .06, z1, M['steel'])

def text(txt, x, y, z, size, m, axis='y', depth=.03):
    cu = bpy.data.curves.new(txt, 'FONT'); cu.body = txt; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.extrude = depth
    if os.path.exists(FONT): cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    o = bpy.data.objects.new(txt, cu); o.location = (x, y, z)
    o.rotation_euler = (math.pi / 2, 0, 0) if axis == 'y' else (math.pi / 2, 0, -math.pi / 2)
    o.data.materials.append(m); coll('signs').objects.link(o)
    return o

def railing(B, x0, x1, y, z, h=1.0, step=.12):
    B.box(x0, x1, y - .03, y + .03, z + h - .04, z + h, M['steel'])
    B.box(x0, x1, y - .02, y + .02, z + .08, z + .12, M['steel'])
    n = int((x1 - x0) / step)
    for k in range(n + 1):
        xx = x0 + k * (x1 - x0) / n
        B.box(xx - .012, xx + .012, y - .012, y + .012, z, z + h, M['steel'])

def room(name, x0, x1, y0, y1, zf, zc, floor_m, power=220., color='#ffe7c9'):
    """A room's floor, ceiling and light: strip panels and an area light over each, hidden from the camera
    so the room glows without hot spots. Returns the lights and the panels' material, to dim them."""
    plane(f'{name}.floor', [(x0, y0, zf + .005), (x1, y0, zf + .005), (x1, y1, zf + .005), (x0, y1, zf + .005)], floor_m, c='story')
    plane(f'{name}.ceil', [(x0, y0, zc - .005), (x0, y1, zc - .005), (x1, y1, zc - .005), (x1, y0, zc - .005)], M['ceiling'], c='story')
    em = light_panel_mat(f'{name}.panel', 6.0)
    P = Batch(f'{name}.panels', c='story')
    lights = []
    nx = max(1, round((x1 - x0) / 4)); ny = max(1, round((y1 - y0) / 4))
    for i in range(nx):
        for j in range(ny):
            cx = x0 + (i + .5) * (x1 - x0) / nx; cy = y0 + (j + .5) * (y1 - y0) / ny
            P.quad([(cx - .7, cy - .12, zc - .01), (cx - .7, cy + .12, zc - .01), (cx + .7, cy + .12, zc - .01), (cx + .7, cy - .12, zc - .01)], em)
            ld = bpy.data.lights.new(f'{name}.a{i}{j}', 'AREA'); ld.shape = 'RECTANGLE'
            ld.size, ld.size_y = (x1 - x0) / nx * .7, (y1 - y0) / ny * .7; ld.color = hexc(color)
            lo = bpy.data.objects.new(ld.name, ld); lo.location = (cx, cy, zc - .03)
            lo.visible_camera = lo.visible_glossy = lo.visible_transmission = False
            coll('story').objects.link(lo); lights.append((ld, power))
    P.done()
    return {'lights': lights, 'emit': [(em, 6.0)]}

def key_light(ghost, power=60.):
    """A warm key on the agent from the room side, so it reads against the glass reflections."""
    gx, gy, z = GPOS[ghost]
    kd = bpy.data.lights.new(f'key.{ghost}', 'AREA'); kd.shape = 'DISK'; kd.size = 1.4; kd.color = hexc('#fff3e6')
    ko = bpy.data.objects.new(kd.name, kd); ko.location = (gx - 1.2, gy - 1.4, z + 2.6)
    ko.visible_camera = ko.visible_glossy = ko.visible_transmission = False
    ko.rotation_euler = (Vector((gx, gy, z + 1.3)) - ko.location).to_track_quat('-Z', 'Y').to_euler()
    coll('story').objects.link(ko)
    return (kd, power)

# ---------------------------------------------------------------- the company's building
NEXT = []   # the other rooms of the office floors: (page order of the floor's agent, its lights)
ZONE = {}   # per agent: its room's lights and panel materials, dimmed until the agent is done

def building():
    B = Batch('building')
    z1, z2 = fl(1), fl(2)
    # Slabs, roof, cornice and parapet.
    B.box(0, W, 0, D, ceil(0), z1, M['slab']); B.box(0, W, 0, D, ceil(1), z2, M['slab']); B.box(0, W, 0, D, ceil(2), TOP, M['slab'])
    B.box(-.15, W + .15, -.45, D, TOP, TOP + .2, M['stone'])
    B.quad([(0, 0, TOP + .21), (W, 0, TOP + .21), (W, D, TOP + .21), (0, D, TOP + .21)], M['roof'])
    B.box(-.3, W, -.3, D, TOP + .2, TOP + .9, M['plaster'])
    # Ground floor front: the warehouse's roller door, rolled up; the shop window and the shop door.
    # The shop's window in three panes, its glass door in the middle; on the right the building's own
    # street door (the portal), to a hall with the stairs up to the offices.
    hw, door = (.6, 5.4, 0, 3.6), (15.9, 17.4, 0, 3.1)
    shop = [(6.6, 9.53, 0, 3.5), (9.53, 15.4, .55, 3.5)]
    wall(B, 'y', -.3, .3, 0, W, 0, z1, [hw, *shop, door], M['stone'])
    B.box(.5, 5.5, -.5, -.3, 3.45, 3.75, M['shutter'])
    glazing(B, 9.53, 15.4, -.15, .55, 3.5, splits=(12.47,))
    glazing(B, 6.6, 9.53, -.15, 0, 3.5, splits=(8.065,))
    B.box(6.6, 9.53, -.2, -.1, 2.45, 2.53, M['steel'])                           # the door's transom
    for x in (7.85, 8.28): B.box(x - .015, x + .015, -.26, -.22, .9, 1.3, M['steel'])     # its handles
    portal(B)
    # The sign band over the shop, its awning, and the warehouse's sign.
    B.box(6.4, 17.6, -.45, -.3, 3.62, 4.12, M['signboard'])
    text('SUMINISTROS', 12.0, -.47, 3.88, .5, M['signlight'])
    text('ALMACÉN', 3.0, -.52, 3.98, .32, M['signwarm'])
    plane('awning', [(6.5, -.46, 3.6), (15.5, -.46, 3.6), (15.5, -1.5, 3.12), (6.5, -1.5, 3.12)], M['awning'])
    B.box(-.3, W, -.42, -.3, z1 - .25, z1 + .02, M['stone'])
    # The two office floors: four wide windows each, nearly floor to ceiling.
    for i in (1, 2):
        z = fl(i)
        hs = [(x, x + 3.0, z + .45, z + 2.9) for x in (1.0, 5.4, 9.8, 14.2)]
        wall(B, 'y', -.3, .3, 0, W, z, ceil(i) + SLAB, hs, M['plaster'])
        for (a, b, c0, c1) in hs:
            glazing(B, a, b, -.15, c0, c1)
            B.box(a - .08, b + .08, -.45, -.28, c0 - .1, c0, M['stone'])
        B.box(-.3, W, -.4, -.3, ceil(i) + .05, ceil(i) + .2, M['stone'])
    # The corner wall onto the side street: windows upstairs; the company's name painted on it.
    hs = [(y, y + 1.4, fl(i) + .8, fl(i) + 2.6) for i in (1, 2) for y in (1.2, 3.4)]
    wall(B, 'x', -.3, .3, -.3, D, z1, TOP, hs, M['plaster'])
    wall(B, 'x', -.3, .3, -.3, D, 0, z1, [], M['stone'])
    for (a, b, c0, c1) in hs:
        plane(f'side{a}{c0}', [(-.15, a, c0), (-.15, b, c0), (-.15, b, c1), (-.15, a, c1)], M['clear'])
    # Back and party walls, and the wall between the warehouse and the shop.
    B.box(0, W, D - .3, D, 0, TOP, M['plaster']); B.box(W - .3, W, -.3, D, 0, TOP, M['plaster'])
    for i in range(3):
        B.box(0, W - .3, D - .5, D - .3, fl(i), ceil(i), M['wall'])
    B.box(5.8, 6.0, 0, D - .5, 0, GF, M['wall'])
    # The rooms' own walls: the back walls, the agent's office's partitions, the shop's wall to the stairs.
    for i in (1, 2):
        B.box(0, W - .3, BACK, BACK + .15, fl(i), ceil(i), M['wall'])
        for x in ROOM: B.box(x - .05, x + .05, .3, BACK, fl(i), ceil(i), M['wall'])
    B.box(0, SHOP[1] + .15, SHOP_BACK, SHOP_BACK + .15, 0, GF, M['wall'])
    B.box(SHOP[1], SHOP[1] + .15, 5.0, SHOP_BACK, 0, GF, M['wall'])
    B.done()
    # The four places where the agents work.
    ZONE['finanzas'] = room('accounts', *ROOM, 0, BACK, fl(2), ceil(2), M['floor_oak'], power=260)
    ZONE['secretaria'] = room('service', *ROOM, 0, BACK, fl(1), ceil(1), M['floor_oak'], power=260)
    ZONE['redes'] = room('shop', *SHOP, 0, SHOP_BACK, 0, GF, M['tile'], power=240)
    ZONE['base'] = room('warehouse', 0, 5.8, 0, SHOP_BACK, 0, GF, M['concrete'], power=240, color='#eef2ff')
    # The rooms beside the agents' offices: lit by day, then left with a night light (page order n of the floor's agent).
    for i, n in ((2, 0), (1, 1)):
        for k, (a, b) in enumerate(((0, ROOM[0] - .05), (ROOM[1] + .05, W - .3))):
            NEXT.append((n, room(f'next{i}{k}', a, b, 0, BACK, fl(i), ceil(i), M['floor_oak'], power=200)))
    for g in STORY:
        ZONE[g]['lights'].append(key_light(g))
        ghost_at(g, *GPOS[g][:2], GPOS[g][2] + HOVER[g])
    clipboard_for('base')

PORTAL = {}
def portal(B):
    """The building's street door, its hall and the first flight of stairs up to the offices."""
    x0, x1, y1 = 15.65, W - .3, 5.0
    B.box(15.5, x0, 0, y1, 0, GF, M['wall']); B.box(15.5, x1, y1, y1 + .15, 0, GF, M['wall'])
    B.box(x0, x1, 0, y1, GF - .32, GF - .3, M['ceiling'])                       # its lower ceiling
    plane('hall.floor', [(x0, 0, .008), (x1, 0, .008), (x1, y1, .008), (x0, y1, .008)], M['marble'], c='story')
    for k in range(11):                                                         # the stairs, rising to the back
        B.box(16.05, x1, 2.8 + k * .2, y1, k * .17, (k + 1) * .17, M['marble'])
    B.box(16.0, 16.05, 2.8, y1, .9, .95, M['steel'])
    B.box(x0, x0 + .06, 1.0, 1.9, 1.1, 1.7, M['brass'])                          # the letterboxes
    plane('hall.lamp', [(16.4, 1.2, GF - .33), (16.4, 1.8, GF - .33), (17.0, 1.8, GF - .33), (17.0, 1.2, GF - .33)], M['lamp'], c='story')
    ld = bpy.data.lights.new('hall.light', 'AREA'); ld.size = .6; ld.energy = 60; ld.color = hexc('#ffd9a8')
    lo = bpy.data.objects.new('hall.light', ld); lo.location = (16.7, 1.5, GF - .36)
    lo.visible_camera = lo.visible_glossy = False; coll('story').objects.link(lo)
    # Outside: the lintel, the house number and a lamp beside the door.
    B.box(15.9, 17.4, -.22, -.1, 3.0, 3.1, M['steel'])
    text('14', 16.65, -.32, 3.32, .26, M['brass'])
    B.box(17.55, 17.75, -.42, -.3, 2.35, 2.75, M['steel'])
    plane('portal.lamp', [(17.57, -.425, 2.4), (17.73, -.425, 2.4), (17.73, -.425, 2.7), (17.57, -.425, 2.7)], M['lamp'], c='story')
    pd = bpy.data.lights.new('portal.light', 'POINT'); pd.energy = 25; pd.color = hexc('#ffc98a'); pd.shadow_soft_size = .1
    po = bpy.data.objects.new('portal.light', pd); po.location = (17.65, -.6, 2.55); coll('story').objects.link(po)
    # The door: dark wood with a tall glass pane, hinged on the right, opening inward.
    D_ = Batch('portal.door', c='story')
    w = 17.35 - 15.95
    D_.box(-w, 0, -.03, .03, 0, 1.05, M['door_wood']); D_.box(-w, 0, -.03, .03, 2.75, 3.0, M['door_wood'])
    D_.box(-w, -w + .14, -.03, .03, 1.05, 2.75, M['door_wood']); D_.box(-.14, 0, -.03, .03, 1.05, 2.75, M['door_wood'])
    D_.quad([(-w + .14, 0, 1.05), (-.14, 0, 1.05), (-.14, 0, 2.75), (-w + .14, 0, 2.75)], M['clear'])
    D_.box(-w + .08, -w + .11, -.08, .08, .95, 1.25, M['brass'])
    door = D_.done(); door.location = (17.35, -.17, 0)
    PORTAL['door'] = door

def place_portal(p):
    """The door is opening as the film starts, and shuts behind the owner."""
    PORTAL['door'].rotation_euler.z = -1.4 * smooth(p, (-.002, .003)) * (1 - smooth(p, (.008, .012)))

def facing(x, y, ghost):
    """The rotation that turns a screen at (x, y) to face the agent."""
    gx, gy, _ = GPOS[ghost]
    return math.atan2(gx - x, -(gy - y))

def monitor(x, y, z, rot=math.pi):
    """A desk screen on its stand, lit; rot points its face (math.pi: towards +y, where the chair is)."""
    root = bpy.data.objects.new('monitor', None); root.location = (x, y, z); root.rotation_euler = (0, 0, rot)
    coll('story').objects.link(root)
    for o in (box('mon_foot', -.12, .12, -.08, .1, 0, .012, M['black'], c='story', bevel=.004),
              box('mon_neck', -.025, .025, .03, .06, 0, .2, M['black'], c='story'),
              box('mon_body', -.31, .31, -.015, .03, .12, .48, M['black'], c='story', bevel=.006),
              box('mon_face', -.295, .295, -.018, -.016, .135, .465, M['ui'], c='story')):
        o.parent = root
    k = box('keyboard', -.22, .22, -.3, -.16, 0, .018, M['black'], c='story', bevel=.004); k.parent = root
    return root

def desk_lamp(x, y, z, rot=0.):
    """A small desk lamp with a warm light under its shade."""
    root = bpy.data.objects.new('desk_lamp', None); root.location = (x, y, z); root.rotation_euler = (0, 0, rot)
    coll('story').objects.link(root)
    for o in (cyl('lamp_foot', 0, 0, 0, .02, .07, M['black'], c='story'),
              cyl('lamp_stem', 0, 0, .02, .42, .008, M['brass'], c='story', seg=12),
              box('lamp_arm', -.006, .006, -.2, 0, .41, .425, M['brass'], c='story'),
              cyl('lamp_shade', 0, -.2, .34, .43, .075, M['black'], c='story'),
              cyl('lamp_bulb', 0, -.2, .335, .345, .06, M['lamp'], c='story')):
        o.parent = root
    ld = bpy.data.lights.new('desk_lamp', 'POINT'); ld.energy = 6; ld.color = hexc('#ffcf96'); ld.shadow_soft_size = .05
    lo = bpy.data.objects.new(ld.name, ld); lo.location = (0, -.2, .31); lo.parent = root
    coll('story').objects.link(lo)
    return root

def things(x, y, z, seed, rot=0.):
    """What sits on a desk people use: a mug, a stack of papers, a pen pot or a photo."""
    rng = random.Random(seed)
    cyl(f'mug{seed}', x + .25, y + .05, z, z + .095, .04, rng.choice([M['white'], M['mug']]), c='story')
    for k in range(rng.randint(2, 5)):
        p = box(f'paper{seed}{k}', -.105, .105, -.148, .148, k * .003, k * .003 + .002, M['paper'], c='story')
        p.location = (x - .3, y, z); p.rotation_euler.z = rot + rng.uniform(-.25, .25)
    if rng.random() < .5: prop('standing_picture_frame_01', x + .5, y + .1, z, rot=rot + math.pi + .3)
    else: prop('stationery_supplies', x + .5, y + .05, z, rot=rng.uniform(0, 3), s=.8)

def cork_board(x, z, seed, left=None):
    """A planning board: a week of meetings as coloured cards. On the back wall at x, or, with left=(x, y),
    on the side wall at x facing into the room, centred at y."""
    B = Batch(f'cork{seed}', c='story')
    B.box(-.8, .8, -.03, 0, 0, 1.0, M['cork'])
    B.box(-.84, .84, -.035, .001, -.04, 0, M['door_wood']); B.box(-.84, .84, -.035, .001, 1.0, 1.04, M['door_wood'])
    rng = random.Random(seed)
    for col in range(5):
        for row in range(rng.randint(1, 3)):
            cx, cz = -.64 + col * .32, .82 - row * .26
            m = rng.choice(M['notes'])
            B.quad([(cx - .11, -.032, cz - .09), (cx + .11, -.032, cz - .09), (cx + .11, -.032, cz + .09), (cx - .11, -.032, cz + .09)], m)
    o = B.done()
    if left: o.location = (left[0], left[1], z); o.rotation_euler.z = math.pi / 2
    else: o.location = (x, BACK - .035, z)
    return o

def bookcase(x, z):
    """A bookcase against the back wall, books on four of its shelves and a plant on another."""
    prop('wooden_bookshelf_worn', x, BACK - .35, z, rot=math.pi)
    for k, h in enumerate((.11, .39, .96, 1.28)):
        prop('decorative_book_set_01', x + .66 - .1 * (k % 2), BACK - .33, z + h, rot=math.pi, s=.54)
    prop('planter_pot_clay', x + .3, BACK - .33, z + .67, s=1.1)

def office_shell(B, i, lk):
    """The agent's office on floor i: its walls in the look's finish, a closed door at the back, panelling in
    the wooden looks, skirting all round."""
    z, zc = fl(i), ceil(i)
    x0, x1 = ROOM
    wm = {'a': M['wall'], 'b': M['white_wall'], 'c': M['green_wall']}[lk]
    plane(f'back{i}', [(x0, BACK - .005, z), (x1, BACK - .005, z), (x1, BACK - .005, zc), (x0, BACK - .005, zc)], wm, c='story')
    for x in (x0 + .055, x1 - .055):
        plane(f'lining{i}{x}', [(x, .3, z), (x, BACK, z), (x, BACK, zc), (x, .3, zc)], wm, c='story')
    if lk != 'b':   # wainscot to 1.15 m with a rail
        zt = z + 1.15
        B.box(x0 + .05, x1 - .05, BACK - .035, BACK - .005, z, zt, M['panel'])
        B.box(x0 + .05, x1 - .05, BACK - .06, BACK - .035, zt - .02, zt + .05, M['skirting'])
    d0, d1 = DOOR
    B.box(d0, d1, BACK - .07, BACK - .04, z, z + 2.1, M['door_wood'])
    for (a, b) in ((d0 - .1, d0), (d1, d1 + .1)): B.box(a, b, BACK - .08, BACK - .03, z, z + 2.2, M['skirting'])
    B.box(d0 - .1, d1 + .1, BACK - .08, BACK - .03, z + 2.1, z + 2.2, M['skirting'])
    B.box(d1 - .18, d1 - .06, BACK - .11, BACK - .07, z + 1.02, z + 1.05, M['brass'])
    B.box(x0 + .05, x1 - .05, BACK - .04, BACK - .02, z, z + .1, M['skirting'])
    for x in (x0 + .05, x1 - .07): B.box(x, x + .02, .3, BACK, z, z + .1, M['skirting'])
    floor = bpy.data.objects['accounts.floor' if i == 2 else 'service.floor']
    floor.data.materials[0] = {'a': M['floor_oak'], 'b': M['floor_oak'], 'c': M['dark_oak']}[lk]
    room_light('accounts' if i == 2 else 'service', {'a': '#ffe7c9', 'b': '#fff4e8', 'c': '#ffdcb0'}[lk])

def books(B, lk):
    """Contabilidad, second floor. a: a traditional gestoría (oak, bookcase, filing cabinet, rug). b: a bright
    modern office (white desk, two screens, a low sideboard, plants, a pendant). c: a green study (dark wood,
    bookcase, filing cabinet, pictures, a brass lamp)."""
    z = fl(2); dz = z + .76
    gx, gy, _ = GPOS['finanzas']
    desk(gx, gy - .95, z, 2.0, .85, top=M['white'] if lk == 'b' else M['oak'])
    monitor(gx - .78, gy - .85, dz, rot=facing(gx - .78, gy - .85, 'finanzas'))
    cyl('mug.books', gx + .5, gy - .62, dz, dz + .095, .04, M['white'] if lk == 'b' else M['mug'], c='story')
    if lk == 'b':
        monitor(gx + .78, gy - .85, dz, rot=facing(gx + .78, gy - .85, 'finanzas'))
        prop('office_notepads', gx + .15, gy - 1.1, dz, rot=.2, s=.5)
        prop('modern_arm_chair_01', gx + .2, gy + .55, z, rot=math.pi + .3)
        prop('modern_wooden_cabinet', 11.9, BACK - .36, z, rot=math.pi)
        prop('potted_plant_04', 11.0, BACK - .33, z + .68, s=1.0)
        for k in range(4): prop('binder_notebook', 12.3 + k * .07, BACK - .3, z + .68, rot=math.pi / 2 + .05 * k)
        prop('standing_picture_frame_01', 12.9, BACK - .3, z + .68, rot=math.pi + .2)
        prop('hanging_picture_frame_02', 11.9, BACK - .02, z + 1.7)
        prop('potted_plant_01', 13.0, .9, z, s=1.3)
        prop('modern_ceiling_lamp_01', gx, gy - .95, ceil(2) - 1.17)
        return
    desk_lamp(gx + .85, gy - .7, dz, rot=math.pi - .4)
    for k in range(3): prop('binder_notebook', gx + .25, gy - .75, dz + k * .022, rot=.4 + k * .15)
    bookcase(11.0, z)
    B.box(9.8, 12.8, .9, 3.9, z + .006, z + .018, M['rug'])
    if lk == 'a':
        prop('vintage_stapler', gx + .58, gy - 1.2, dz, rot=.3)
        prop('modern_arm_chair_01', gx + 1.0, gy + .4, z, rot=math.pi + .6)
        prop('drawer_cabinet', 12.75, BACK - .3, z, rot=math.pi)
        prop('wall_clock', 12.75, BACK - .02, z + 2.4)
        prop('hanging_picture_frame_01', 13.44, 2.8, z + 1.5, rot=-math.pi / 2)
        prop('potted_plant_02', 13.0, .9, z, s=1.2)
        prop('hanging_picture_frame_03', 9.16, 2.6, z + 1.6, rot=math.pi / 2)
    else:
        prop('stationery_supplies', gx + .6, gy - 1.15, dz, rot=2.6)
        prop('drawer_cabinet', 12.75, BACK - .3, z, rot=math.pi)
        prop('potted_plant_02', 13.0, .9, z, s=1.2)
        prop('hanging_picture_frame_03', 13.44, 2.6, z + 1.6, rot=-math.pi / 2)
        prop('wall_clock', 9.16, 2.8, z + 2.2, rot=math.pi / 2)

def admin(B, lk):
    """Administración, first floor: the mail and the diary. a: wood, a small meeting table for four and the
    week's planning board on the left wall. b: modern, white, a sofa corner and a screen for calls. c: a classic secretary's
    office, a sideboard with tea and a wall planner."""
    z = fl(1); dz = z + .76
    gx, gy, _ = GPOS['secretaria']
    desk(gx, gy - .95, z, 2.0, .85, top=M['white'] if lk == 'b' else M['oak'])
    monitor(gx - .8, gy - .85, dz, rot=facing(gx - .8, gy - .85, 'secretaria'))
    box('phone.base', gx + .2, gx + .42, gy - .8, gy - .62, dz, dz + .04, M['black'], c='story', bevel=.008)
    box('phone.hand', gx + .22, gx + .4, gy - .79, gy - .74, dz + .04, dz + .07, M['black'], c='story', bevel=.01)
    for k in range(4):   # the post, opened
        e = box(f'letter{k}', -.11, .11, -.055, .055, k * .004, k * .004 + .002, M['paper'] if k % 2 else M['envelope'], c='story')
        e.location = (gx + .62, gy - 1.2, dz); e.rotation_euler.z = -.3 + k * .22
    prop('binder_notebook', gx - .1, gy - .62, dz, rot=-.1)
    if lk == 'a':
        prop('wooden_table_02', 12.55, 4.15, z)
        for (cx, cy, r) in ((12.2, 3.55, 0), (12.9, 3.55, 0), (12.55, 4.75, math.pi)):
            prop('dining_chair_02', cx, cy, z, rot=r)
        prop('tea_set_01', 12.55, 4.15, z + .8, rot=.2, s=.5)
        prop('office_notepads', 12.25, 4.0, z + .8, rot=.3, s=.45)
        cork_board(0, z + 1.25, 7, left=(ROOM[0] + .06, 3.0))
        prop('hanging_picture_frame_01', 11.2, BACK - .02, z + 1.55)
        prop('wall_clock', 12.9, BACK - .02, z + 2.4)
        prop('potted_plant_01', 13.05, .9, z, s=1.2)
        B.box(11.6, 13.4, 3.1, 5.1, z + .006, z + .018, M['rug'])
    elif lk == 'b':
        prop('sofa_02', 12.6, BACK - .55, z, rot=math.pi)
        prop('modern_coffee_table_02', 12.6, 3.75, z, s=.6)
        prop('office_notepads', 12.5, 3.75, z + .23, rot=.4, s=.45)
        cork_board(0, z + 1.25, 7, left=(ROOM[0] + .06, 3.0))
        box('call.screen', 10.45, 11.75, BACK - .1, BACK - .05, z + 1.2, z + 1.94, M['black'], c='story', bevel=.01)
        box('call.face', 10.49, 11.71, BACK - .105, BACK - .1, z + 1.24, z + 1.9, M['ui_dim'], c='story')
        prop('potted_plant_01', 13.05, .9, z, s=1.3)
        prop('potted_plant_02', 11.25, BACK - .4, z, s=1.0)
        prop('modern_ceiling_lamp_01', gx, gy - .95, ceil(1) - 1.17)
    else:
        prop('modern_wooden_cabinet', 11.95, BACK - .36, z, rot=math.pi)
        prop('tea_set_01', 12.6, BACK - .4, z + .68, rot=math.pi + .2, s=.6)
        for k in range(3): prop('binder_notebook', 11.2 + k * .08, BACK - .32, z + .68, rot=math.pi / 2)
        cork_board(11.95, z + 1.2, 11)
        prop('hanging_picture_frame_03', 13.44, 2.0, z + 1.6, rot=-math.pi / 2)
        prop('wall_clock', 9.16, 2.8, z + 2.2, rot=math.pi / 2)
        B.box(9.8, 12.8, .9, 3.9, z + .006, z + .018, M['rug'])

def shop(B, lk):
    """The shop, Marketing. a: a brick-walled grocer with wooden shelves and crates of fruit. b: a traditional
    ultramarinos, white tiles and terracotta, wooden shelves on two walls, fruit in baskets, brass pendants.
    c: a modern shop, steel gondolas, white planks, a polished floor."""
    x0, x1 = SHOP
    sm = {'a': M['brick'], 'b': M['tiles'], 'c': M['planks']}[lk]
    plane('shop.back', [(x0, SHOP_BACK - .005, 0), (x1, SHOP_BACK - .005, 0), (x1, SHOP_BACK - .005, GF), (x0, SHOP_BACK - .005, GF)], sm, c='story')
    if lk != 'a':
        plane('shop.side', [(x0 + .01, .3, 0), (x0 + .01, SHOP_BACK, 0), (x0 + .01, SHOP_BACK, GF), (x0 + .01, .3, GF)], sm, c='story')
        bpy.data.objects['shop.floor'].data.materials[0] = {'b': M['terracotta'], 'c': M['polished']}[lk]
        room_light('shop', {'b': '#ffe2bd', 'c': '#fff6ec'}[lk])
    gx, gy, z = GPOS['redes']
    # Marketing's table at the window: tins ready for a photo, the camera.
    desk(gx, gy - .95, z, 2.2, .9, top=M['white'])
    prop('long_life_food', gx + .05, gy - 1.08, z + .76, rot=.12, s=1.1)
    prop('russian_food_cans_01', gx + .62, gy - 1.0, z + .76, rot=-.3, s=1.5)
    prop('Camera_01', gx - .8, gy - 1.1, z + .76, rot=.9, s=1.1)
    # The chalkboard with the offer Marketing is preparing.
    prop('standing_chalkboard_01', 14.1, 1.0, 0, rot=0)
    for word, zt, size in (('-20 %', 1.13, .2), ('CONSERVAS', .9, .1)):   # chalked on its slanted face
        t = text(word, 14.1, 1.0 - .38 * (1 - zt / 1.51) - .03, zt, size, M['chalk'], depth=.002)
        t.rotation_euler.x = math.pi / 2 - math.atan(.38 / 1.51)
    # The counter at the back right, the till on it; shelves behind.
    counter(13.6, 5.5, 0)
    prop('CashRegister_01', 14.4, 5.45, .94, rot=math.pi * .85, s=.8)
    prop('wicker_basket_01', 12.6, 5.35, .94)
    for k in range(6): prop('lemon', 12.52 + (k % 3) * .07, 5.3 + (k // 3) * .07, 1.0)
    fruit = [(7.0, 'food_apple_01'), (7.6, 'lemon'), (8.2, 'yellow_onion')]
    if lk == 'c':   # steel gondolas, crates of fruit on a white stand, modern lamps
        for sx in (6.9, 8.0, 9.1, 10.2): shelf_row(sx, SHOP_BACK - .3, 0)
        for (sx, sy) in ((7.6, 3.6), (7.6, 4.6)): shelf_row(sx, sy, 0)
        for k, (fx, f) in enumerate(fruit):
            box(f'stand{k}', fx - .28, fx + .28, .72, 1.22, 0, .45, M['white'], c='story')
            prop('plastic_crate_02', fx, .97, .45)
            heap(f, fx, .97, .6, k, .19, .14)
        for px in (8.0, 13.6): prop('modern_ceiling_lamp_01', px, 4.5, GF - 1.17)
        return
    if lk == 'a':
        grocer()
    else:
        for sx in (6.75, 7.85, 8.95, 10.05, 11.15, 12.85, 13.95, 15.0):
            wooden_shelf(sx, SHOP_BACK - .2, math.pi)
        for k, (fx, f) in enumerate(fruit):   # baskets on old wooden crates
            prop('wooden_crate_02', fx, .97, 0, rot=math.pi / 2, s=.9)
            prop('wooden_crate_02', fx, .97, .4, rot=math.pi / 2 + .05, s=.9)
            heap(f, fx, .97, .8, k, .17, .3)
        for sy in (1.9, 3.0, 4.1, 5.2): wooden_shelf(x0 + .2, sy, -math.pi / 2)
        for dx in (-.7, .7):
            prop('hanging_industrial_lamp', 13.6 + dx, 5.5, GF - .01)
    prop('hanging_picture_frame_02', 7.9 if lk == 'a' else 9.0, SHOP_BACK - .02, 2.5)
    for dx in (-.65, .65):
        prop('hanging_industrial_lamp', gx + dx, gy - .95, GF - .01)
        ld = bpy.data.lights.new(f'pendant{dx}', 'POINT'); ld.color = hexc('#ffd6a0'); ld.shadow_soft_size = .12
        lo = bpy.data.objects.new(ld.name, ld); lo.location = (gx + dx, gy - .95, GF - 1.45)
        coll('story').objects.link(lo); ZONE['redes']['lights'].append((ld, 40.))

# What goes on a shelf: model, its width along the shelf at scale 1, its scale range.
PANTRY = [('russian_food_cans_01', .14, (1.1, 1.4)), ('long_life_food', .53, (.7, .85)), ('jug_01', .27, (.7, .9)),
          ('metal_jug', .2, (.6, .8)), ('CheeseBox_01', .24, (.9, 1.1)), ('wicker_basket_01', .38, (.7, .8))]
STORES = [('cardboard_box_01', .38, (.55, .8)), ('cardboard_box_01', .38, (.55, .8)), ('plastic_crate_03', .48, (.8, .95)),
          ('plastic_crate_01', .3, (.9, 1.1)), ('industrial_pastic_container', .46, (.8, .9)), ('multi_cleaner_5_litre', .21, (1, 1)),
          ('metal_toolbox', .4, (.9, 1)), ('medical_box', .52, (.8, .9)), ('plastic_jerrycan', .26, (1, 1.1))]

def fill(x, y, rot, levels, width, seed, goods, empty=.2):
    """Fills a shelf's levels left to right with goods picked at random: their own sizes, a little turned,
    some gaps, some stacked, never two levels alike."""
    rng = random.Random(seed)
    c, s = math.cos(rot), math.sin(rot)
    for lv in levels:
        u = -width / 2 + rng.uniform(0, .08)
        while u < width / 2:
            if rng.random() < empty:
                u += rng.uniform(.1, .3); continue
            pid, w, (s0, s1) = rng.choice(goods)
            sc = rng.uniform(s0, s1); w *= sc
            if u + w > width / 2: break
            cu = u + w / 2 + rng.uniform(-.02, .02)
            o = prop(pid, x + cu * c, y + cu * s + rng.uniform(-.03, .03), lv, rot=rot + rng.uniform(-.25, .25), s=sc)
            if pid == 'wicker_basket_01':
                for k in range(5): prop(rng.choice(['lemon', 'food_lime_01']), x + (cu + rng.uniform(-.08, .08)) * c, y + cu * s + rng.uniform(-.05, .05), lv + .07)
            if pid == 'russian_food_cans_01' and rng.random() < .5:
                prop(pid, x + cu * c, y + cu * s, lv + .08 * sc, rot=rot + rng.uniform(-.4, .4), s=sc)
            if pid == 'cardboard_box_01' and sc < .62 and rng.random() < .5:
                prop(pid, x + cu * c, y + cu * s, lv + .34 * sc, rot=rot + rng.uniform(-.2, .2), s=sc * rng.uniform(.8, 1))
            u += w + rng.uniform(.01, .06)

def grocer():
    """The brick-walled grocer, not tidy: shelves of different kinds and heights along the back, each filled
    at random; a glass cabinet, a barrel of limes; by the window a fruit stand of mixed crates and baskets at
    different heights; bread and cheese on a table in the middle."""
    yb = SHOP_BACK
    prop('painted_wooden_shelves', 6.45, yb - .38, 0, rot=math.pi)
    for (px, pid) in ((6.35, 'jug_01'), (6.55, 'metal_jug')): prop(pid, px, yb - .2, 1.12, rot=rng_r(px))
    for k, sx in enumerate((7.25, 8.4)):
        prop('wooden_display_shelves_01', sx, yb - .2, 0, rot=math.pi)
        fill(sx, yb - .2, math.pi, (.02, .42, .82, 1.22), 1.0, 20 + k, PANTRY, empty=.06)
        if k == 0: prop('wine_bottles_01', sx + .3, yb - .2, 1.56, rot=math.pi, s=.8)
        else: prop('wicker_basket_02', sx, yb - .2, 1.56, rot=.4)
    prop('vintage_cabinet_01', 10.0, yb - .4, 0, rot=math.pi)
    prop('Barrel_01', 11.5, yb - .45, 0, rot=.3)
    prop('wicker_basket_01', 11.5, yb - .45, .87, rot=.2)
    for k in range(7): prop('food_lime_01', 11.44 + (k % 4) * .05, yb - .5 + (k // 4) * .06, .93)
    for k, sx in enumerate((12.9, 14.05)):   # behind the counter: wine and tins
        prop('wooden_display_shelves_01', sx, yb - .2, 0, rot=math.pi)
        fill(sx, yb - .2, math.pi, (.42, .82, 1.22), 1.0, 30 + k, PANTRY, empty=.1)
        prop('wine_bottles_01', sx - .35, yb - .2, .02, rot=math.pi, s=.85)
        prop('wine_bottles_01', sx + (.3 if k else -.35), yb - .2, 1.56, rot=math.pi, s=.8)
    prop('painted_wooden_shelves', 15.15, yb - .38, 0, rot=math.pi)
    # The fruit stand by the window: crates and baskets on stands of different heights, two rows.
    stand = [(6.75, .85, .3, 'wooden_crate_01', 'food_apple_01'), (7.35, .82, .4, 'plastic_crate_02', 'lemon'),
             (7.95, .88, .25, 'wooden_crate_01', 'yellow_onion'), (8.55, .84, .36, 'plastic_crate_02', 'food_pomegranate_01'),
             (7.0, 1.38, .62, 'wicker_basket_02', 'food_avocado_01'), (7.65, 1.4, .7, 'wooden_crate_01', 'sweet_potato'),
             (8.3, 1.36, .58, 'wicker_basket_02', 'food_kiwi_01')]
    for k, (fx, fy, h, holder, fruit) in enumerate(stand):
        r = random.Random(40 + k).uniform(-.12, .12)
        box(f'fstand{k}', fx - .27, fx + .27, fy - .22, fy + .22, 0, h, M['oak'], c='story')
        if holder == 'wicker_basket_02':
            prop(holder, fx - .06, fy - .02, h, rot=r)
            heap(fruit, fx, fy, h + .06, k, .1, .08, n=10)
        elif holder == 'wooden_crate_01':
            prop(holder, fx, fy, h, rot=r, s=.62)
            heap(fruit, fx, fy, h + .1, k, .2, .08, n=22)
        else:
            prop(holder, fx, fy, h, rot=r, s=.95)
            heap(fruit, fx, fy, h + .1, k, .17, .12, n=24)
    for k in range(2): prop('bananas', 8.95, 1.1 + k * .2, .35 + k * .04, rot=.4 + k * .7, s=.9)
    box('fstand_bananas', 8.7, 9.2, .85, 1.45, 0, .35, M['oak'], c='story')
    # Bread and cheese on a table in the middle.
    desk(7.8, 3.9, 0, 1.5, .8)
    for k, (bx, by) in enumerate(((7.3, 3.75), (7.5, 4.05), (7.75, 3.8))): prop('croissant', bx, by, .76, rot=k * 1.3)
    prop('hamburger_buns', 7.6, 3.95, .76, rot=-.3)
    for k in range(3): prop('CheeseBox_01', 8.2 + (k % 2) * .05, 3.85, .76 + k * .09, rot=.2 * k)
    prop('wicker_basket_02', 8.35, 4.15, .76, rot=1.2)
    prop('jug_01', 8.0, 4.1, .76, rot=2.1)

def rng_r(seed): return random.Random(seed).uniform(0, 6.28)

def heap(fruit, x, y, z, seed, rx, ry, n=26):
    """Fruit heaped in a crate or basket."""
    rng = random.Random(seed)
    for j in range(n):
        prop(fruit, x + rng.uniform(-rx, rx), y + rng.uniform(-ry, ry), z + rng.uniform(0, .1), rot=rng.uniform(0, 6))

def wooden_shelf(x, y, rot):
    """A wooden display shelf, four levels of tins and jars, wine on top."""
    prop('wooden_display_shelves_01', x, y, 0, rot=rot)
    c, s = math.cos(rot), math.sin(rot)
    for lv in (.02, .42, .82, 1.22):
        for k in range(4):
            u = -.39 + k * .26
            tin = (k + int(lv * 10)) % 2
            prop('long_life_food' if tin else 'russian_food_cans_01', x - u * c, y - u * s, lv, rot=rot + (k - 1.5) * .1, s=.8 if tin else 1.2)
    prop('wine_bottles_01', x, y, 1.56, rot=rot, s=.8)

def stock(B, lk):
    """The warehouse, Compras. a: concrete block, steel shelving, pallets of boxes. b: a clean hall, white walls,
    a resin floor with yellow lanes, tidy narrow racks. c: an old storeroom, brick and wood, crates and baskets."""
    x0, x1 = 0.3, 5.8
    wh = {'a': M['block'], 'b': M['white_wall'], 'c': M['brick_old']}[lk]
    plane('wh.back', [(x0, SHOP_BACK - .005, 0), (x1, SHOP_BACK - .005, 0), (x1, SHOP_BACK - .005, GF), (x0, SHOP_BACK - .005, GF)], wh, c='story')
    plane('wh.side', [(x0 + .01, .3, 0), (x0 + .01, SHOP_BACK, 0), (x0 + .01, SHOP_BACK, GF), (x0 + .01, .3, GF)], wh, c='story')
    plane('wh.part', [(x1 - .01, .3, 0), (x1 - .01, SHOP_BACK, 0), (x1 - .01, SHOP_BACK, GF), (x1 - .01, .3, GF)], wh, c='story')
    gx, gy, z = GPOS['base']
    if lk == 'b':
        clean_hall(B)
        return
    if lk == 'c':
        bpy.data.objects['warehouse.floor'].data.materials[0] = M['old_wood']
        room_light('warehouse', '#ffd9a8')
        for sx in (1.0, 2.15, 3.3, 4.45): wooden_shelf(sx, SHOP_BACK - .2, math.pi)
        for (cx, cy, n, r) in ((1.1, 4.2, 3, .1), (4.7, 4.4, 2, -.15), (1.2, 2.2, 2, .3)):
            for k in range(n): prop('wooden_crate_02', cx, cy, k * .44, rot=r + .04 * k)
        for k in range(3): prop('wicker_basket_02', 4.4 + k * .35, 2.0, 0, rot=k)
        prop('wooden_ladder', 5.4, 5.6, 0, rot=-math.pi / 2 + .2)
        for y in (2.5, 5.0): prop('hanging_industrial_lamp', 2.9, y, GF - .01)
        return
    for sx in (1.0, 2.15, 3.3, 4.45): shelf_row(sx, SHOP_BACK - .3, 0)
    for (px, py, n) in ((1.2, 4.6, 3), (4.5, 4.7, 2)):
        pallet(B, px, py)
        for lv in range(n):
            for i in range(3):
                for j in range(2):
                    prop('cardboard_box_01', px - .38 + i * .38, py - .2 + j * .4, .145 + lv * .35, rot=math.pi / 2, s=.95)
    prop('hand_truck', gx - 1.25, gy - .3, z, rot=.5)
    for (bx, by, bz, r) in [(0, 0, 0, .1), (.45, .05, 0, -.1), (.2, 0, .34, .25)]:
        prop('cardboard_box_01', gx + 1.0 + bx, gy - .9 + by, z + bz, rot=r)
    for k in range(4): prop('plastic_crate_02', .9, 2.4, k * .25, rot=.05 * k)
    prop('wooden_ladder', 5.4, 5.8, 0, rot=-math.pi / 2 + .2)
    for y in (2.0, 5.0): prop('mounted_fluorescent_lights', 2.9, y, GF - .01)

def clean_hall(B):
    """The warehouse as a clean hall, but a working one: racks of two widths along the back, filled at random
    with boxes, crates, containers and cans; two pallets stacked unevenly; a barrel, jerrycans, a broom, a
    wet-floor sign, an extinguisher; a walkway between two yellow lines."""
    yb = SHOP_BACK
    gx, gy, z = GPOS['base']
    bpy.data.objects['warehouse.floor'].data.materials[0] = M['epoxy']
    for lx in (2.0, 4.0): B.box(lx - .05, lx + .05, .4, yb - .8, .006, .012, M['lane'])
    room_light('warehouse', '#f4f7ff')
    for k, (pid, sx, w) in enumerate((('steel_frame_shelves_01', .95, 1.1), ('steel_frame_shelves_02', 1.85, .6),
                                      ('steel_frame_shelves_01', 2.8, 1.1), ('steel_frame_shelves_02', 3.7, .6),
                                      ('steel_frame_shelves_01', 4.65, 1.1))):
        prop(pid, sx, yb - .3, 0)
        fill(sx, yb - .3, 0, (.05, .56, 1.07, 1.58), w - .06, 50 + k, STORES)
    prop('barrel_03', 5.42, yb - .55, 0, rot=.4)
    rng = random.Random(9)
    for (px, py, cols) in ((4.65, 4.6, 'boxes'), (1.25, 4.8, 'tubs')):
        pallet(B, px, py)
        for i in range(3):
            for j in range(2):
                n = rng.randint(1, 3) if cols == 'boxes' else rng.randint(1, 2)
                for lv in range(n):
                    if cols == 'boxes':
                        prop('cardboard_box_01', px - .38 + i * .38 + rng.uniform(-.03, .03), py - .2 + j * .4, .125 + lv * .34,
                             rot=math.pi / 2 + rng.uniform(-.12, .12), s=.95)
                    elif i < 2:
                        prop('industrial_pastic_container', px - .25 + i * .5, py - .18 + j * .4, .125 + lv * .42, rot=rng.uniform(-.1, .1), s=.85)
    prop('hand_truck', gx - 1.3, gy - .4, z, rot=.5)
    prop('cardboard_box_01', gx - 1.25, gy - .62, z + .02, rot=.4, s=.8)
    for (bx, by, bz, r, sc) in ((3.95, 1.6, 0, .3, .9), (4.35, 1.75, 0, -.2, .75), (4.1, 1.65, .31, .6, .7)):
        prop('cardboard_box_01', bx, by, bz, rot=r, s=sc)
    prop('plastic_jerrycan', .55, 3.5, 0, rot=1.4); prop('metal_jerrycan', .58, 3.95, 0, rot=1.6)
    prop('plastic_jerrycan', .6, 3.15, 0, rot=1.2, s=.9)
    prop('WetFloorSign_01', 1.55, 1.2, 0, rot=.6)
    prop('plastic_broom', 5.55, 3.4, 0, rot=-math.pi / 2)
    prop('korean_fire_extinguisher_01', 5.68, 1.3, 0, rot=-math.pi / 2)
    for y in (2.0, 5.0): prop('mounted_fluorescent_lights', 2.9, y, GF - .01)

def next_rooms():
    """The rooms beside each agent's office, seen through the other windows: desks on the left, a meeting
    room (second floor) and a small office (first floor) on the right."""
    for i in (1, 2):
        z = fl(i); dz = z + .76
        for (px, py) in ((2.5, 2.2), (6.5, 2.2)):
            desk(px, py, z, 2.0, .85)
            prop('modern_arm_chair_01', px, py + .9, z, rot=math.pi)
            monitor(px, py - .05, dz, rot=math.pi)
            desk_lamp(px - .8, py + .05, dz, rot=math.pi)
            things(px + .05, py + .05, dz, int(px * 10) + i)
            prop('modern_ceiling_lamp_01', px, py, ceil(i) - 1.17)
        bookcase(4.5, z)
        prop('potted_plant_02', 8.6, .9, z, s=1.3)
        if i == 2:
            desk(15.6, 2.8, z, 2.4, 1.0)
            for (cx, cy, r) in ((15.0, 2.0, 0), (16.2, 2.0, 0), (15.0, 3.6, math.pi), (16.2, 3.6, math.pi)):
                prop('dining_chair_02', cx, cy, z, rot=r)
        else:
            desk(15.6, 2.4, z, 1.6, .8)
            for cx in (15.2, 16.0): prop('dining_chair_02', cx, 3.1, z, rot=math.pi)
            prop('potted_plant_01', 17.1, .9, z, s=1.3)

def dress():
    B = Batch('dress', c='story')
    office_shell(B, 2, walls('books')); office_shell(B, 1, walls('admin'))
    books(B, look('books')); admin(B, look('admin')); shop(B, look('shop')); stock(B, look('stock'))
    next_rooms()
    B.done()

def room_light(name, color):
    """Sets the colour of a room's ceiling light."""
    for ld in bpy.data.lights:
        if ld.name.startswith(f'{name}.a'): ld.color = hexc(color)

def pallet(B, x, y):
    """A wooden pallet, 1.2 by 0.8 m."""
    for k in range(3): B.box(x - .6, x + .6, y - .4 + k * .36, y - .32 + k * .36, 0, .1, M['pallet'])
    for k in range(7): B.box(x - .6 + k * .19, x - .5 + k * .19, y - .4, y + .4, .1, .125, M['pallet'])

def clipboard_for(name):
    """The stock count on a clipboard, held by the agent (it bobs with it)."""
    root = GH[name]
    o = prop('clipboard', 0, 0, 0, s=1.3 / GHOST_H)
    o.parent = root; o.location = (.36, -.14, .42); o.rotation_euler = (1.25, 0, .5)
    sh = plane('count', [(-.085, -.12, .0045), (.085, -.12, .0045), (.085, .1, .0045), (-.085, .1, .0045)], M['paper'], c='story')
    sh.parent = o
    for k in range(7):
        ln = plane(f'count{k}', [(-.07, .08 - k * .026, .005), (.05, .08 - k * .026, .005), (.05, .084 - k * .026, .005), (-.07, .084 - k * .026, .005)], M['ink'], c='story')
        ln.parent = o
    SPOT[name] = Vector((.36, -.2, .42))


# ---------------------------------------------------------------- the agents
GH = {}       # ghost roots, by name
SPOT = {}     # each ghost's spot (where its line starts), in its own space
GMAT = {}     # each ghost's materials, to fade it in
GLOW = {}     # each ghost's appearing flash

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
                if not b or 'appear' in m.node_tree.nodes: continue
                # The brand's ghosts glow a little, like in the app.
                src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
                if src: m.node_tree.links.new(src, b.inputs['Emission Color'])
                b.inputs['Emission Strength'].default_value = .18
                b.inputs['Coat Weight'].default_value = .35
                b.inputs['Coat Roughness'].default_value = .15
                # Fades in when it appears: a mix with a transparent shader, 0 hidden, 1 there.
                N, L = m.node_tree.nodes, m.node_tree.links
                out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
                mix = N.new('ShaderNodeMixShader'); mix.name = 'appear'
                L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], mix.inputs[1])
                L.new(b.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs['Surface'])
                GMAT.setdefault(name, []).append(m)
    root.location = (x, y, z); root.scale = (GHOST_H,) * 3
    GH[name] = root
    # The flash it brings when it appears: a violet light at its chest, out the rest of the story.
    gd = bpy.data.lights.new(f'glow.{name}', 'POINT'); gd.color = hexc('#7a5cff'); gd.shadow_soft_size = .4
    go = bpy.data.objects.new(gd.name, gd); go.location = (x, y - .2, z + GHOST_H * .5)
    go.visible_camera = go.visible_glossy = False
    coll('story').objects.link(go); GLOW[name] = gd
    # Where its line starts: in front of its chest (finanzas: its clipboard).
    SPOT[name] = Vector((.0, -.32, .5))
    clip = [o for o in new if o.name.startswith('clipboard')]
    if clip:
        bpy.context.view_layer.update()
        ws = [clip[0].matrix_world @ Vector(c) for c in clip[0].bound_box]
        c = sum(ws, Vector()) / 8
        SPOT[name] = root.matrix_world.inverted() @ c

# ---------------------------------------------------------------- the owner, leaving at closing time
# A dark figure in a coat with a briefcase: he comes out of the building's street door and walks off to the
# right along the pavement while the agents appear behind him. Seen from the street, a silhouette.
OWNER = {}
def owner():
    root = bpy.data.objects.new('owner', None); coll('story').objects.link(root)
    coat, trousers = mat('owner.coat', hexc('#23252c'), rough=.85), mat('owner.trousers', hexc('#16171b'), rough=.7)
    skin, hair = mat('owner.skin', hexc('#7a5a48'), rough=.55), mat('owner.hair', hexc('#1a1412'), rough=.7)
    shoe, bag = mat('owner.shoe', hexc('#0e0d0c'), rough=.3), mat('owner.bag', hexc('#3a2618'), rough=.45)
    parts = []
    def piece(kind, parent, loc, m, r=(1, 1, 1), size=None, rot=(0, 0, 0)):
        if kind == 'cone':
            r1, r2, depth = size
            bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r1, radius2=r2, depth=depth)
        else:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1)
        o = bpy.context.active_object
        for c in o.users_collection: c.objects.unlink(o)
        coll('story').objects.link(o)
        o.parent = parent; o.location = loc; o.rotation_euler = rot
        if kind != 'cone': o.scale = r
        else: o.scale = (r[0], r[1], 1)
        o.data.materials.append(m); bpy.ops.object.select_all(action='DESELECT')
        for poly in o.data.polygons: poly.use_smooth = True
        parts.append(o); return o
    def pivot(name, loc):
        e = bpy.data.objects.new(name, None); coll('story').objects.link(e); e.parent = root; e.location = loc; return e
    # Legs from the hip: trousers narrowing to the ankle, and shoes.
    legs = [pivot(f'owner.hip{s}', (s * .1, 0, .92)) for s in (-1, 1)]
    for L in legs:
        piece('cone', L, (0, 0, -.44), trousers, size=(.055, .075, .88))
        piece('ball', L, (0, -.05, -.88), shoe, r=(.055, .13, .045))
    # A coat to the knee, wider at the hem, over the chest and shoulders.
    piece('cone', root, (0, 0, 1.0), coat, r=(1, .62, 1), size=(.25, .2, .56))
    piece('cone', root, (0, 0, 1.38), coat, r=(1, .6, 1), size=(.2, .22, .3))
    piece('ball', root, (0, 0, 1.5), coat, r=(.235, .13, .07))
    piece('cone', root, (0, 0, 1.58), skin, size=(.05, .045, .1))
    piece('ball', root, (0, -.01, 1.7), skin, r=(.088, .1, .115))
    piece('ball', root, (0, .015, 1.735), hair, r=(.093, .1, .095))
    # Arms from the shoulder, with hands; the briefcase in the right one.
    arms = [pivot(f'owner.shoulder{s}', (s * .225, 0, 1.47)) for s in (-1, 1)]
    for A in arms:
        piece('cone', A, (0, 0, -.29), coat, size=(.045, .06, .58))
        piece('ball', A, (0, 0, -.62), skin, r=(.04, .03, .06))
    piece('ball', arms[1], (.04, 0, -.84), bag, r=(.045, .22, .15))
    piece('cone', arms[1], (.04, 0, -.68), bag, size=(.012, .012, .06))
    OWNER.update(root=root, legs=legs, arms=arms, parts=parts)

def owner_path(p):
    """Where the owner is at p, which way he faces, and how far into his walk (None: not in the scene).
    He is already at the street door, opening it; he steps out onto the pavement, turns right and walks
    away along the street, out of the shot, while the camera opens out onto the building."""
    if p > .03: return None
    inside, step, away = Vector((16.65, .5, 0)), Vector((16.7, -1.0, 0)), Vector((34.0, -1.0, 0))
    if p < .007:
        a = smooth(p, (.0015, .007))
        return inside.lerp(step, a), 0., 1.5 * a
    b = (p - .007) / .023
    return step.lerp(away, b), math.pi / 2 * smooth(p, (.006, .0095)), 1.5 + 17.3 * b

def place_owner(p):
    at = owner_path(p)
    for o in OWNER['parts']: o.hide_render = at is None
    if at is None: return
    loc, face, walked = at
    phase = walked / 1.4 * 2 * math.pi
    r = OWNER['root']; r.location = loc + Vector((0, 0, abs(math.sin(phase)) * .03)); r.rotation_euler.z = face
    swing = .42 * math.sin(phase) * min(1, walked * 2)
    for s, L in zip((1, -1), OWNER['legs']): L.rotation_euler.x = s * swing
    for s, A in zip((-1, 1), OWNER['arms']): A.rotation_euler.x = s * swing * .7

# ---------------------------------------------------------------- furniture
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

# ---------------------------------------------------------------- the street and the neighbourhood
SHOPS = ['BAR', 'FARMACIA', 'PANADERÍA', 'PELUQUERÍA', 'ÓPTICA', 'CLÍNICA DENTAL', 'GESTORÍA', 'FERRETERÍA', 'TALLER', 'FRUTERÍA']

def block(name, length, floors, color, seed, depth=12., lit=.4):
    """A block of flats on the street, built along x from 0 with its front at y=0, facing -y: plaster,
    windows and balconies with iron railings, small businesses on the ground floor, some open and lit."""
    rng = random.Random(seed)
    B = Batch(name, c='city')
    m = mat(f'plaster.{name}', hexc(color), rough=.88)
    gf, fh, bay = 4.2, 3.05, 3.4
    H = gf + floors * fh
    B.box(.02, length - .02, .3, depth, 0, H, m)
    B.quad([(.1, .35, H + .01), (length - .1, .35, H + .01), (length - .1, depth - .1, H + .01), (.1, depth - .1, H + .01)], M['roof'])
    B.box(-.15, length + .15, -.3, depth, H, H + .25, M['stone'])
    B.box(0, length, -.05, .3, H + .25, H + .9, m)
    nb = max(1, int(length / bay)); bw = length / nb
    holes = []
    for f in range(floors):
        z = gf + f * fh
        for k in range(nb):
            cx = (k + .5) * bw; door = rng.random() < .55; w = 1.25
            hz0, hz1 = (z + .05, z + 2.35) if door else (z + .9, z + 2.35)
            holes.append((cx - w / 2, cx + w / 2, hz0, hz1))
            on = rng.random() < lit
            B.quad([(cx - w / 2, .2, hz0), (cx + w / 2, .2, hz0), (cx + w / 2, .2, hz1), (cx - w / 2, .2, hz1)], rng.choice(M['lit']) if on else M['windark'])
            if on and rng.random() < .5:
                B.quad([(cx - w / 2, .19, hz0), (cx - w / 2 + w * .45, .19, hz0), (cx - w / 2 + w * .45, .19, hz1), (cx - w / 2, .19, hz1)], M['curtain'])
            B.box(cx - w / 2 - .06, cx + w / 2 + .06, -.04, .05, hz0 - .06, hz0, M['stone'])
            if door:
                B.box(cx - 1.0, cx + 1.0, -.8, 0, z, z + .14, M['stone'])
                railing(B, cx - 1.0, cx + 1.0, -.78, z + .14)
                B.box(cx - 1.0, cx - .97, -.8, 0, z + .14, z + 1.14, M['steel']); B.box(cx + .97, cx + 1.0, -.8, 0, z + .14, z + 1.14, M['steel'])
    wall(B, 'y', 0, .3, 0, length, gf, H, holes, m)
    B.box(-.05, length + .05, -.12, .3, gf - .25, gf, M['stone'])
    # Ground floor: shops, shut or open; an open one is lit and has its sign.
    gh, signs = [], []
    x = .4
    while x + 3 < length:
        w = min(rng.choice([3.4, 4.2, 5.0]), length - .4 - x)
        gh.append((x, x + w, 0, 3.3))
        if rng.random() < .45:
            B.quad([(x, .18, 0), (x + w, .18, 0), (x + w, .18, 3.3), (x, .18, 3.3)], M['lit'][1])
            B.box(x, x + w, -.15, 0, 3.4, 3.85, M['signboard'])
            signs.append((x + w / 2, rng.choice(SHOPS), rng.choice(M['signs'])))
        else:
            B.quad([(x, .18, 0), (x + w, .18, 0), (x + w, .18, 3.3), (x, .18, 3.3)], rng.choice([M['shutter'], M['shutter_old']]))
        x += w + .8
    wall(B, 'y', 0, .3, 0, length, 0, gf - .25, gh, M['stone'])
    o = B.done()
    for (sx, word, sm) in signs:
        t = text(word, sx, -.17, 3.62, .3, sm, depth=.01); t.parent = o
    return o

def place(o, x, y, rot=0.):
    o.location = (x, y, 0); o.rotation_euler = (0, 0, rot)
    return o

def road(x0, x1, y0, y1):
    plane(f'road{x0}{y0}', [(x0, y0, .01), (x1, y0, .01), (x1, y1, .01), (x0, y1, .01)], M['asphalt'], c='city')

def pavement(x0, x1, y0, y1):
    box(f'pave{x0}{y0}', x0, x1, y0, y1, -.2, .15, M['pavement'], c='city')

def street_lights(x0, x1, y, side, step=18.):
    head = emit_mat('lamp', hexc('#ffd59a'), 30)
    x = x0
    while x < x1:
        dy = 1.6 * side
        cyl(f'pole{x}{y}', x, y, .15, 7.2, .07, M['steel'], c='city', seg=12)
        box(f'arm{x}{y}', x - .05, x + .05, min(y, y + dy), max(y, y + dy), 7.1, 7.2, M['steel'], c='city')
        box(f'head{x}{y}', x - .14, x + .14, y + dy - .3, y + dy + .3, 7.0, 7.12, M['steel'], c='city')
        plane(f'glow{x}{y}', [(x - .12, y + dy - .28, 6.99), (x + .12, y + dy - .28, 6.99), (x + .12, y + dy + .28, 6.99), (x - .12, y + dy + .28, 6.99)], head, c='city')
        ld = bpy.data.lights.new(f'st{x}{y}', 'SPOT'); ld.energy = 700; ld.spot_size = 1.9; ld.color = hexc('#ffcf8f'); ld.shadow_soft_size = .3
        lo = bpy.data.objects.new(ld.name, ld); lo.location = (x, y + dy, 6.95); coll('city').objects.link(lo)
        x += step

def street():
    """The street in front (along x) and the side street (along y, at the corner), with a crossing."""
    plane('ground', [(-2000, -2000, -.05), (2000, -2000, -.05), (2000, 2000, -.05), (-2000, 2000, -.05)], M['asphalt'], c='city')
    road(-300, 300, -14, -3); road(-12, -3, -14, 400)
    pavement(-300, 300, -3, -.3); pavement(-3, -.3, -.3, 400); pavement(-300, -12, -17, -14); pavement(-3, 300, -17, -14)
    pavement(-300, -12, -3, 400)
    B = Batch('crossing', c='city')
    x = -11.5
    while x < -3.5: B.box(x, x + .5, -12.5, -4.5, .01, .02, M['line']); x += 1.0
    B.done()
    # Poles at the building's corners, none in front of its windows or of the hero's camera.
    street_lights(-126, 140, -2.6, -1); street_lights(-117, 140, -14.4, 1)

def neighbours():
    rng = random.Random(3)
    cols = ['#d8c9b0', '#c9a98a', '#b9b3a8', '#e3dccd', '#b98d70', '#cfc3ad', '#a9a49a']
    # Along our street: the rest of our block to the right, and the blocks across the side street.
    place(block('right1', 40, 4, '#c9a98a', 21), W + .2, 0)
    place(block('right2', 40, 6, '#d8c9b0', 22), W + 40.4, 0)
    place(block('right3', 44, 5, '#b9b3a8', 28), W + 80.6, 0)
    place(block('left1', 40, 3, '#b9b3a8', 23), -55, 0)
    place(block('left2', 40, 6, '#e3dccd', 24), -95.2, 0)
    place(block('left3', 44, 5, '#cfc3ad', 29), -139.4, 0)
    # Across the street, low near us so the wide shot sees over them.
    for k, (x, n, c) in enumerate([(78.2, 3, '#cfc3ad'), (30, 2, '#b98d70'), (-18.2, 2, '#d8c9b0'), (-66.4, 4, '#c9a98a'), (126.4, 5, '#e3dccd'), (-114.6, 5, '#a9a49a')]):
        place(block(f'across{k}', 48, n, c, 25 + k), x, -17, math.pi)
    # Along the side street, behind us and across it.
    for k in range(5):
        place(block(f'side{k}', 26, rng.randint(4, 6), rng.choice(cols), 40 + k), -.3, 42 + k * 26.2, -math.pi / 2)
        place(block(f'sidel{k}', 26, rng.randint(4, 6), rng.choice(cols), 60 + k), -15.0, -2 + k * 26.2, math.pi / 2)
    # Further blocks, for the wide shot: pairs facing each other across streets.
    n = 0
    for x in range(-200, 260, 92):
        for y in range(52, 420, 64):
            if -40 < x < 60 and y < 160: continue
            for side in (0, 1):
                o = block(f'nb{n}', 44, rng.randint(4, 7), rng.choice(cols), 100 + n, lit=.35); n += 1
                if side == 0: place(o, x - 22, y)
                else: place(o, x + 22, y + 30, math.pi)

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
    w.mist_settings.start, w.mist_settings.depth, w.mist_settings.falloff = 120, 900, 'QUADRATIC'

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

def aim(eye, target, size, share=.9):
    """A view from eye at target, with the lens long enough that size metres fill share of the frame's height."""
    d = eye - target; dist = d.length
    el = math.asin(d.z / dist); az = math.atan2(d.x, -d.y)
    lo, hi = 8., 400.
    for _ in range(40):
        mid = (lo + hi) / 2
        if 2 * dist * math.tan(vfov(mid) / 2) > size / share: lo = mid
        else: hi = mid
    return dict(target=target, az=az, el=el, dist=dist, lens=lo, f=5.6, sx=.5, sy=.5)

def keys():
    """Camera keyframes [p, view]: view = target, az, el (radians), dist, lens, f-stop, and where the target
    sits on the frame (sx, sy, 0..1 from the top left)."""
    D_ = VARIANT == 'desktop'
    k = []
    # Hero: from the pavement across the street, looking up at the corner; the headline sits on the sky.
    hero = dict(target=Vector((W * .5, 0, 6.5)), el=-.29, dist=17.3, lens=16 if D_ else 17, f=16, sx=.5, sy=.66 if D_ else .7)
    # The opening, from the same spot across the street with a long lens: close on the street door as the
    # owner opens it and steps out; he turns right and walks off along the pavement, and the camera lets him
    # go, swinging left and widening to the whole building, where the agents are appearing.
    eye = hero['target'] + Vector((math.sin(.37) * math.cos(-.29), -math.cos(.37) * math.cos(-.29), math.sin(-.29))) * 17.3
    k.append((0, aim(eye, Vector((16.65, -.1, 1.5)), 3.4)))
    k.append((.006, aim(eye, Vector((16.85, -.8, 1.25)), 3.8)))
    k.append((.013, aim(eye, Vector((18.2, -.6, 1.7)), 5.6)))
    k.append((.021, aim(eye, Vector((14.0, 0, 3.0)), 9.)))
    k.append((.034, aim(eye, Vector((10.0, 0, 5.0)), 13.)))
    k.append((HERO_END, {**hero, 'az': .33, 'dist': 16.5}))
    lens = 35 if D_ else 30
    for n, g in enumerate(STORY):
        t = body(g)
        v = dict(target=t, el=.05, lens=lens, f=2.2, dist=dist_for(GHOST_H, .5 if D_ else .3, lens), sx=.54 if D_ else .5, sy=.5 if D_ else .45)
        if n > 0:
            a = body(STORY[n - 1])
            k.append((BEATS[n]['s'] + TRAVEL * .5, dict(target=(a + t) / 2, az=.03, el=.07, lens=lens, f=8, dist=dist_for(max(abs(a.z - t.z), abs(a.x - t.x)) + 3.4, .9, lens), sx=.5, sy=.5)))
        else:
            # From the street up to the second floor, the camera rises along the front.
            k.append((BEATS[0]['s'] + TRAVEL * .45, dict(target=t + Vector((0, 0, -1.5)), az=.12, el=-.1, lens=lens, f=8, dist=dist_for(9, .9, lens), sx=.5, sy=.5)))
        k.append((BEATS[n]['a'], {**v, 'az': -.08}))
        k.append((BEATS[n]['e'], {**v, 'az': .16}))
    # The end: back out to the whole building, then up over the neighbourhood, our corner in the middle.
    k.append((FINAL[0], dict(target=Vector((W * .5, 0, 6)), az=.25, el=.45, lens=lens, f=8, dist=dist_for(13, .9, lens), sx=.5, sy=.5)))
    wide = dict(target=Vector((W * .5, 2, 3)), el=.4 if D_ else .48, lens=24 if D_ else 26, f=16, dist=70 if D_ else 100, sx=.5, sy=.64 if D_ else .55)
    k.append((FINAL[1], {**wide, 'az': -.5}))
    k.append((1, {**wide, 'az': -.7}))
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
                dist=math.exp(mix(math.log(a['dist']), math.log(b['dist']))), lens=math.exp(mix(math.log(a['lens']), math.log(b['lens']))) if p1 <= HERO_END else mix(a['lens'], b['lens']),
                f=math.exp(mix(math.log(a['f']), math.log(b['f']))),
                sx=mix(a['sx'], b['sx']), sy=mix(a['sy'], b['sy']))

def set_camera(v):
    t, az, el, d = v['target'], v['az'], v['el'], v['dist']
    look = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    # Low over the street, the camera never backs into the buildings across it (their front is at y -17):
    # it comes closer along the same line instead. Without this the shop-to-warehouse travel renders black.
    pos = t + look * d
    if pos.z < 10 and pos.y < -15.5:
        d = (-15.5 - t.y) / look.y; pos = t + look * d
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
    """How lit each agent's room is (page order): dim until its agent is done, then full."""
    out = []
    for n in range(len(STORY)):
        d = BEATS[n]['a'] + HOLD * DONE_AT[n]
        out.append(min(1, max(0, (p - (d - .01)) / .014)))
    return out

def smooth(p, ab):
    t = min(1, max(0, (p - ab[0]) / (ab[1] - ab[0]))); return t * t * (3 - 2 * t)

def apply(p):
    set_camera(view_at(KEYS, p))
    for n, (g, on) in enumerate(zip(STORY, lit_at(p))):
        off, here = smooth(p, lights_off(n)), smooth(p, appear(n))
        # The day's full light, then dark, then the agent's dim light, then full again once it is done.
        k = max(1 - .94 * off, .06 + .16 * here) + .78 * on
        for m in GMAT[g]: m.node_tree.nodes['appear'].inputs['Fac'].default_value = here
        for m in GMAT[g]:
            b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Strength'].default_value = .18 + 3.0 * math.sin(math.pi * here)
        GLOW[g].energy = 220 * math.sin(math.pi * here)
        for ld, base in ZONE[g]['lights']: ld.energy = base * k
        for em, base in ZONE[g]['emit']: em.node_tree.nodes['Emission'].inputs['Strength'].default_value = base * k
    for n, z in NEXT:
        k = max(1 - .94 * smooth(p, lights_off(n)), .1)
        for ld, base in z['lights']: ld.energy = base * k
        for em, base in z['emit']: em.node_tree.nodes['Emission'].inputs['Strength'].default_value = base * k
    # The ghosts float, a slow bob that follows the scroll.
    for n, name in enumerate(STORY):
        r = GH[name]; r['z0'] = r.get('z0', r.location.z)
        r.location.z = r['z0'] + math.sin(p * 60 + n * 1.7) * .035 - .3 * (1 - smooth(p, appear(n)))
        r.rotation_euler.z = math.sin(p * 37 + n) * .06 + TURN[name]
    place_owner(p); place_portal(p)
    bpy.context.view_layer.update()

TURN = {'base': .25, 'redes': .2, 'secretaria': .18, 'finanzas': .22}

def spots_now():
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; out = []
    for g in STORY:
        c = world_to_camera_view(sc, CAM, spot(g))
        out.append([round(c.x, 4), round(1 - c.y, 4)] if c.z > 0 else None)
    return out

# ---------------------------------------------------------------- build and render
sc = reset()
materials()
building(); dress(); owner()
street(); neighbours(); world(); compositor(); camera()
for name in STORY: GH[name].rotation_euler.z = TURN[name]
bpy.context.view_layer.update()
KEYS = keys()

os.makedirs(OUT, exist_ok=True)
if '--save' in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/scene.blend')
if '--photo' in ARGS:
    # The photo in the Instagram draft: the tins on the shop's table, the agent soft behind them.
    apply(BEATS[2]['e'])
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    gx, gy, z = GPOS['redes']
    t = Vector((gx + .15, gy - 1.05, z + .86))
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
meta['spots'] = (meta.get('spots', []) + [None] * len(PS))[:len(PS)]   # the frame count may have changed
for n in range(a, min(b, len(PS))):
    apply(PS[n])
    meta['spots'][n] = spots_now()
    sc.render.filepath = f'{OUT}/f{n:03d}.png'
    if not os.path.exists(sc.render.filepath) or '--force' in ARGS:
        bpy.ops.render.render(write_still=True)
    json.dump(meta, open(meta_path, 'w'))
    print('FRAME', n, PS[n], flush=True)
