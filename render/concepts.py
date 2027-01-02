"""Building concepts: the company's house in a few Spanish styles, every room lit with its agent, rendered
as stills from the street so Álvaro can pick one before the film is rebuilt around it.

blender -b --factory-startup --python render/concepts.py -- desktop --style a|b|c [--scale s] [--samples n]
Writes out/concepts/<style>-front.png and <style>-close.png. Reuses scene.py's helpers and neighbourhood.
"""
import os, sys
HERE_ = os.path.dirname(os.path.realpath(__file__))
src = open(f'{HERE_}/scene.py').read()
exec(compile(src.split('# ---------------------------------------------------------------- build and render')[0], f'{HERE_}/scene.py', 'exec'))

STYLE = opt('--style', 'a')
# A small company's house: two rooms on each floor above the shop, their windows centred on the front
# (Álvaro, 2026-12-28); the stairs run at the back, out of sight.
W, D = 11.2, 10.0
GF, FH, SLAB = 3.8, 3.0, .3
TOP = ceil(2) + SLAB
A, B_ = (.3, W / 2 - .05), (W / 2 + .05, W - .3)            # the rooms: left room, agent's room
GHOST_OF = {(2, 'A'): 'productor', (2, 'B'): 'finanzas', (1, 'A'): 'incorporacion', (1, 'B'): 'secretaria',
            (0, 'A'): 'base', (0, 'B'): 'redes'}

S = {
    'a': dict(name='Casa de ciudad', wall=('#d9a273', .85), trim='#efe4cf', shutter='#2f4a3a', roof='flat',
              doors=(1.7, 2.6), top_doors=True, base='#9c9084'),
    'b': dict(name='Casa de pueblo', wall=('#f2eee6', .9), trim='#f2eee6', shutter='#2e5a45', roof='tiles',
              doors=(1.55, 2.5), top_doors=False, base='#8f8a82'),
    'c': dict(name='Casa de ladrillo', wall=None, trim='#efe9de', shutter='#6b4a2f', roof='tiles',
              doors=(1.6, 2.6), top_doors=True, base='#8c8379'),
}[STYLE]

ROOMS = {}     # each agent's room: its lights and panels

def shifted(dx, build):
    """Runs build() as scene.py lays it out, then moves everything it made dx along the front."""
    before = set(bpy.data.objects)
    build()
    for o in bpy.data.objects:
        if o not in before and o.library is None and o.parent is None: o.location.x += dx

def office_ghost(g, x, y, z):
    ghost_at(g, x, y, z + HOVER.get(g, .18))
    GH[g].rotation_euler.z = TURN_.get(g, .2)

TURN_ = {'base': .25, 'redes': .2, 'secretaria': .18, 'finanzas': .22, 'productor': .2, 'incorporacion': .2}

def furnish():
    xb = W * .72; dx = xb - GPOS['finanzas'][0]            # the agent's office, centred on its window
    bx0, bx1 = ROOM[0] + dx, ROOM[1] + dx
    for i, g, name, lk, color in ((2, 'finanzas', 'accounts', 'books', '#ffdcb0'), (1, 'secretaria', 'service', 'admin', '#fff4e8')):
        z0, zc = fl(i), ceil(i)
        z = room(name, bx0, bx1, 0, BACK, z0, zc, M['floor_oak'], power=260)
        box(f'backB{i}', bx0, bx1, BACK, BACK + .12, z0, zc, M['wall'], c='story')
        for xx in (bx0, bx1): box(f'partB{i}{xx}', xx - .05, xx + .05, 0, BACK, z0, zc, M['wall'], c='story')
        def build(i=i, lk=lk):
            Bt = Batch(f'dress{i}', c='story')
            office_shell(Bt, i, walls(lk)); (books if i == 2 else admin)(Bt, look(lk)); Bt.done()
        shifted(dx, build)
        room_light(name, color)
        gx, gy, _ = GPOS[g]
        GPOS[g] = (gx + dx, gy, z0)
        z['lights'].append(key_light(g))
        office_ghost(g, gx + dx, gy, z0); ROOMS[g] = z
        # The other room on the floor: a working office like the ones beside the agents' before.
        a0, a1 = .3, bx0 - .05; xa = W * .28; g2 = GHOST_OF[(i, 'A')]
        z2 = room(f'r{i}A', a0, a1, 0, BACK, z0, zc, M['floor_oak'], power=220)
        box(f'backA{i}', a0, a1, BACK, BACK + .12, z0, zc, M['white_wall'], c='story')
        desk(xa, 2.0, z0, 2.0, .85)
        GPOS[g2] = (xa, 2.95, z0)
        monitor(xa - .55, 2.1, z0 + DESK, rot=facing(xa - .55, 2.1, g2))
        desk_lamp(xa + .75, 2.15, z0 + DESK, rot=math.pi)
        things(xa + .15, 1.95, z0 + DESK, 30 + i)
        prop('modern_ceiling_lamp_01', xa, 2.0, zc - 1.17)
        bookcase(1.3, z0); prop('potted_plant_02', a1 - .5, .9, z0, s=1.3)
        z2['lights'].append(key_light(g2))
        office_ghost(g2, xa, 2.95, z0); ROOMS[g2] = z2
    stock_room(); shop_room()
    own_lamps(bx0)
    for z in ROOMS.values():
        for ld, p in z['lights']: ld.energy = p

def own_lamps(bx0):
    """Some lamps glow by themselves (the shop's pendants, the offices' globes), lit or not: each room gets its
    own copy of their material, dimmed with the room's lights (ROOMS[g]['lamps'])."""
    copies = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.users_collection or not o.parent: continue
        for slot in o.material_slots:
            m = slot.material
            b = m and m.node_tree and m.node_tree.nodes.get('Principled BSDF')
            if not b or b.inputs['Emission Strength'].default_value <= 0 or m.name not in ('hanging_industrial_lamp', 'modern_ceiling_globe'): continue
            w = o.matrix_world.translation
            i = 0 if w.z < GF else 1 if w.z < fl(2) else 2
            g = GHOST_OF[(i, 'A' if w.x < (4.25 if i == 0 else bx0) else 'B')]
            if (g, m.name) not in copies:
                c = m.copy(); copies[(g, m.name)] = c
                e = c.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
                ROOMS[g].setdefault('lamps', []).append((e, e.default_value))
            slot.link = 'OBJECT'; slot.material = copies[(g, m.name)]

def stock_room():
    """Compras: the clean hall Álvaro picked, narrower: racks filled at random, a pallet, the hand truck, the
    agent with its stock count."""
    x0, x1, yb = .3, 4.2, SHOP_BACK
    z = room('warehouse', x0, x1, 0, yb, 0, GF, M['epoxy'], power=240, color='#f4f7ff')
    box('backW', x0, x1, yb, yb + .12, 0, GF, M['white_wall'], c='story')
    for xx in (x0, x1): box(f'partW{xx}', xx - .05, xx + .05, 0, yb, 0, GF, M['white_wall'], c='story')
    B = Batch('wh.lanes', c='story')
    for lx in (1.4, 3.1): B.box(lx - .05, lx + .05, .4, yb - .8, .006, .012, M['lane'])
    for k, (pid, sx, w) in enumerate((('steel_frame_shelves_01', .95, 1.1), ('steel_frame_shelves_02', 1.85, .6),
                                      ('steel_frame_shelves_01', 2.8, 1.1), ('steel_frame_shelves_02', 3.7, .6))):
        prop(pid, sx, yb - .3, 0)
        fill(sx, yb - .3, 0, (.05, .56, 1.07, 1.58), w - .06, 50 + k, STORES)
    rng = random.Random(9); px, py = 3.3, 4.9
    pallet(B, px, py); B.done()
    for i in range(3):
        for j in range(2):
            for lv in range(rng.randint(1, 3)):
                prop('cardboard_box_01', px - .38 + i * .38 + rng.uniform(-.03, .03), py - .2 + j * .4, .125 + lv * .34,
                     rot=math.pi / 2 + rng.uniform(-.12, .12), s=.95)
    prop('hand_truck', .62, 4.75, 0, rot=.25); prop('cardboard_box_01', .64, 4.52, .02, rot=.15, s=.8)
    for (bx, by, bz, r, sc) in ((3.2, 1.6, 0, .3, .9), (3.6, 1.75, 0, -.2, .75), (3.35, 1.65, .31, .6, .7)):
        prop('cardboard_box_01', bx, by, bz, rot=r, s=sc)
    prop('plastic_jerrycan', .55, 3.5, 0, rot=1.4); prop('metal_jerrycan', .58, 3.95, 0, rot=1.6)
    prop('WetFloorSign_01', 1.0, 1.2, 0, rot=.6)
    prop('korean_fire_extinguisher_01', 4.05, 1.3, 0, rot=-math.pi / 2)
    for y in (2.0, 5.0): prop('mounted_fluorescent_lights', 2.25, y, GF - .01)
    GPOS['base'] = (2.25, 2.8, 0.)
    z['lights'].append(key_light('base'))
    office_ghost('base', 2.25, 2.8, 0.); clipboard_for('base'); ROOMS['base'] = z

def shop_room():
    """Marketing: the brick grocer Álvaro picked, narrower: the table at the window with the tins and the
    camera, the chalkboard with the offer, shelves filled at random, the counter with the till at the back."""
    x0, x1, yb = 4.3, 8.5, SHOP_BACK
    z = room('shop', x0, x1, 0, yb, 0, GF, M['tile'], power=240)
    box('backS', x0, x1, yb, yb + .12, 0, GF, M['brick'], c='story')
    for xx in (x0, x1): box(f'partS{xx}', xx - .05, xx + .05, 0, yb, 0, GF, M['brick'], c='story')
    gx, gy = 5.9, 2.5
    desk(gx, gy - .95, 0, 2.0, .9, top=M['white'])
    prop('long_life_food', gx + .05, gy - 1.08, DESK, rot=.12, s=1.1)
    prop('russian_food_cans_01', gx + .62, gy - 1.0, DESK, rot=-.3, s=1.5)
    prop('Camera_01', gx - .7, gy - 1.1, DESK, rot=.9, s=1.1)
    prop('standing_chalkboard_01', 7.95, 3.1, 0, rot=0)
    for word, zt, size in (('-20 %', 1.13, .2), ('CONSERVAS', .9, .1)):   # chalked on its slanted face
        t = text(word, 7.95, 3.1 - .38 * (1 - zt / 1.51) - .03, zt, size, M['chalk'], depth=.002)
        t.rotation_euler.x = math.pi / 2 - math.atan(.38 / 1.51)
    for k, sx in enumerate((4.95, 6.05)):
        prop('wooden_display_shelves_01', sx, yb - .2, 0, rot=math.pi)
        fill(sx, yb - .2, math.pi, (.02, .42, .82, 1.22), 1.0, 20 + k, PANTRY, empty=.06)
        if k % 2 == 0: prop('wine_bottles_01', sx + .3, yb - .2, 1.56, rot=math.pi, s=.8)
        else: prop('wicker_basket_02', sx, yb - .2, 1.56, rot=.4 + k)
    counter(6.85, 5.0, 0)
    prop('CashRegister_01', 6.05, 4.95, .94, rot=math.pi * .9, s=.85)
    prop('wicker_basket_01', 7.75, 4.85, .94)
    for k in range(6): prop('lemon', 7.67 + (k % 3) * .07, 4.8 + (k // 3) * .07, 1.0)
    prop('Barrel_01', 8.05, yb - .45, 0, rot=.3)
    prop('hanging_picture_frame_03', 5.5, yb - .02, 2.45)
    for ddx in (-.65, .65): prop('hanging_industrial_lamp', gx + ddx, gy - .95, GF - .01)
    GPOS['redes'] = (gx, gy, 0.)
    z['lights'].append(key_light('redes'))
    office_ghost('redes', gx, gy, 0.); ROOMS['redes'] = z
def louvered(name, color, scale=40.):
    return ribbed(name, color, scale=scale, axis='Z', metal=0., rough=.6)

def tiles_mat():
    m = ribbed('roof_tiles', '#c0704f', scale=26, axis='X', metal=0., rough=.75)
    return m

def house():
    Bb = Batch('house')
    if S['wall']: facade = mat('facade', hexc(S['wall'][0]), rough=S['wall'][1])
    else: facade = tex_mat('facade', 'brick_wall_02', size=1.6, tint=hexc('#e0a184'))
    trim = mat('trim', hexc(S['trim']), rough=.8)
    base = tex_mat('plinth', 'concrete_floor_02', size=1.2, tint=hexc(S['base']))
    shut = louvered('shutters', S['shutter'])
    z1, z2 = fl(1), fl(2)
    # Slabs and roof.
    for zc, zf in ((ceil(0), z1), (ceil(1), z2), (ceil(2), TOP)): Bb.box(0, W, 0, D, zc, zf, M['slab'])
    # Front openings.
    dw, dh = S['doors']
    xa, xb = W * .28, W * .72
    holes = []
    ups = []
    for i in (1, 2):
        z = fl(i)
        for x in (xa, xb):
            if i == 2 and not S['top_doors']: h = (x - .7, x + .7, z + .75, z + 2.4)
            else: h = (x - dw / 2, x + dw / 2, z + .02, z + dh)
            holes.append(h); ups.append((i, x, h))
    wall(Bb, 'y', -.3, .3, 0, W, GF, TOP + (.9 if S['roof'] == 'flat' else 0), holes, facade)
    # Ground floor: the warehouse's door, the shop's window and door, the street door.
    wh = (.9, 3.7, 0, 3.0); shopw = (4.8, 7.0, .6, 3.0); shopd = (7.2, 8.1, 0, 3.0); portal_ = (9.1, 10.3, 0, 2.4)   # low, so the hero's words sit above its light (Álvaro, 2026-12-29)
    wall(Bb, 'y', -.3, .3, 0, W, 0, GF, [wh, shopw, shopd, portal_], base if STYLE != 'b' else facade)
    if STYLE == 'b': Bb.box(-.05, W, -.36, -.3, 0, 1.0, base)                    # the stone plinth
    # Glass and frames.
    for (i, x, (x0, x1, c0, c1)) in ups:
        agent = abs(x - xb) < .01
        glazing(Bb, x0, x1, -.15, c0, c1)       # clean glass, no mullion (Álvaro, 2026-12-29)
        # Stone or plaster surround, the sill and the lintel.
        Bb.box(x0 - .16, x0, -.36, -.3, c0, c1 + .16, trim); Bb.box(x1, x1 + .16, -.36, -.3, c0, c1 + .16, trim)
        Bb.box(x0 - .16, x1 + .16, -.38, -.3, c1, c1 + .2, trim)
        # Shutters folded open beside it.
        sw = (x1 - x0) / 2
        Bb.box(x0 - .16 - sw, x0 - .16, -.4, -.36, c0 + .05, c1 - .02, shut)
        Bb.box(x1 + .16, x1 + .16 + sw, -.4, -.36, c0 + .05, c1 - .02, shut)
        if c0 - fl(i) < .1:
            # A stone sill at the floor, no railing in front of the glass (Álvaro, 2026-12-29).
            Bb.box(x0 - .2, x1 + .2, -.5, -.3, fl(i) - .12, fl(i) + .02, trim)
        else:
            Bb.box(x0 - .1, x1 + .1, -.42, -.3, c0 - .08, c0, trim)
        if STYLE == 'c' and not agent:
            # A wooden roll blind hanging outside, half down.
            Bb.box(x0 - .02, x1 + .02, -.44, -.4, c1 - (c1 - c0) * .38, c1, louvered('blind', '#8a6a46', 60.))
    # Bands at the floors, and the cornice.
    for zb in (GF - .05, fl(2) - .1):
        Bb.box(-.05, W, -.4, -.3, zb, zb + .2, trim)
    if S['roof'] == 'flat':
        Bb.box(-.1, W, -.55, -.3, TOP - .05, TOP + .25, trim)
        Bb.box(-.05, W, -.42, -.3, TOP + .8, TOP + .95, trim)
        Bb.quad([(0, 0, TOP + .01), (W, 0, TOP + .01), (W, D, TOP + .01), (0, D, TOP + .01)], M['roof'])
        # On the roof: an air unit and an aerial.
        Bb.box(2.0, 3.0, 4.0, 4.7, TOP, TOP + .75, M['door']); Bb.box(7.0, 7.04, 6.0, 6.04, TOP, TOP + 2.4, M['steel'])
        Bb.box(6.4, 7.6, 5.98, 6.06, TOP + 2.1, TOP + 2.14, M['steel'])
    else:
        # A clay-tile roof sloping to the street, with its eave.
        tm = tiles_mat(); ridge = TOP + 2.8
        Bb.quad([(-.1, -.75, TOP - .05), (W, -.75, TOP - .05), (W, D * .55, ridge), (-.1, D * .55, ridge)], tm)
        Bb.quad([(-.1, D * .55, ridge), (W, D * .55, ridge), (W, D + .2, TOP), (-.1, D + .2, TOP)], tm)
        Bb.box(-.1, W, -.5, -.3, TOP - .2, TOP, trim)
        # The gable on the side street.
        Bb.quad([(-.3, -.3, TOP), (-.3, D, TOP), (-.3, D * .55, ridge - .05)], facade)
        Bb.box(4.0, 4.6, 6.4, 7.0, ridge - .6, ridge + .7, trim)                 # the chimney
    # The side wall onto the side street, two small windows a floor, and the back wall.
    sh = [(y, y + 1.0, fl(i) + .9, fl(i) + 2.2) for i in (1, 2) for y in (2.0, 6.0)]
    wall(Bb, 'x', -.3, .3, -.3, D, GF, TOP + (.9 if S['roof'] == 'flat' else 0), sh, facade)
    wall(Bb, 'x', -.3, .3, -.3, D, 0, GF, [], base if STYLE != 'b' else facade)
    for (a, b, c0, c1) in sh:
        plane(f'side{a}{c0}', [(-.15, a, c0), (-.15, b, c0), (-.15, b, c1), (-.15, a, c1)], M['windark'])
        Bb.box(-.38, -.3, a - .1, b + .1, c0 - .08, c1 + .1, trim)
    Bb.box(0, W, D - .3, D, 0, TOP, facade); Bb.box(W - .3, W, -.3, D, 0, TOP, facade)
    # Ground floor details: the warehouse's roller shutter half up, the shop's sign, the street door.
    Bb.box(wh[0], wh[1], -.22, -.16, 2.2, 3.0, M['shutter'])
    Bb.box(4.6, 8.3, -.45, -.3, 3.1, 3.6, M['signboard'])
    text('SUMINISTROS', 6.45, -.47, 3.35, .34, M['signlight'])
    glazing(Bb, shopw[0], shopw[1], -.15, shopw[2], shopw[3])
    glazing(Bb, shopd[0], shopd[1], -.15, shopd[2], shopd[3])
    Dd = Batch('portal.door', c='story'); w = portal_[1] - portal_[0]
    Dd.box(-w, 0, -.03, .03, 0, .95, M['door_wood']); Dd.box(-w, 0, -.03, .03, 2.2, portal_[3], M['door_wood'])
    Dd.box(-w, -w + .16, -.03, .03, .95, 2.2, M['door_wood']); Dd.box(-.16, 0, -.03, .03, .95, 2.2, M['door_wood'])
    Dd.quad([(-w + .16, 0, .95), (-.16, 0, .95), (-.16, 0, 2.2), (-w + .16, 0, 2.2)], M['clear'])
    door = Dd.done(); door.location = (portal_[1], -.15, 0); PORTAL['door'] = door
    Bb.done()
    # Inside: every room lit, every agent there. The two agents' offices and the shop and warehouse are the rooms
    # Álvaro picked on 2026-12-27, the same furniture and the agent in the same place (Álvaro, 2026-12-29).
    furnish()
    # The hall behind the street door.
    plane('hall', [(9.0, .6, 0), (10.4, .6, 0), (10.4, .6, 3.0), (9.0, .6, 3.0)], M['lit'][0], c='story')
    # The agents fully there, without their appearing flash.
    for name, ms in GMAT.items():
        for m in ms: m.node_tree.nodes['appear'].inputs[0].default_value = 1
    for gd in GLOW.values(): gd.energy = 0

sc = reset()
materials()
house()
street(); neighbours(); world(); compositor(); camera()
bpy.context.view_layer.update()
out = f'{HERE}/out/concepts'; os.makedirs(out, exist_ok=True)
views = {
    'front': aim(Vector((W * .5 + 1, -15.3, 7.0)), Vector((W * .5 + .3, 0, 5.8)), 15.5, .82) | {'f': 11},
    'close': aim(Vector((W * .5 - 1.5, -10.5, 1.7)), Vector((W * .5, 0, 5.2)), 11.8, .9) | {'f': 11},
}
# As the film comes to an agent: at its height, shallow focus, the agent half the frame's height.
for g in ('secretaria', 'finanzas'):
    t = GH[g].matrix_world @ Vector((0, 0, .5))
    views[f'zoom-{g}'] = dict(target=t, az=.08, el=.05, lens=35, f=2.2, dist=dist_for(GHOST_H, .5, 35), sx=.54, sy=.5)
if opt('--views'): views = {k: v for k, v in views.items() if k in opt('--views').split(',')}
if '--film' in ARGS:
    # The site's whole film in this house (Álvaro, 2026-12-29), beside the old one: out/casa/<cut>/, shown at
    # /?casa once exported (python3 render/export.py casa/<cut>). Same beats, frames and frames.json as scene.py.
    owner()
    def owner_path(p):
        if p > .03: return None
        inside, step, away = Vector((9.7, .5, 0)), Vector((9.75, -1.0, 0)), Vector((27.0, -1.0, 0))
        if p < .007:
            a = smooth(p, (.0015, .007)); return inside.lerp(step, a), 0., 1.5 * a
        b = (p - .007) / .023
        return step.lerp(away, b), math.pi / 2 * smooth(p, (.006, .0095)), 1.5 + 17.3 * b
    def keys():
        D_ = VARIANT == 'desktop'
        k = []
        hero = dict(target=Vector((W * .5, 0, 5.9)), el=-.29, dist=15.5, lens=16 if D_ else 17, f=16, sx=.5, sy=.66 if D_ else .7)
        eye = hero['target'] + Vector((math.sin(.37) * math.cos(-.29), -math.cos(.37) * math.cos(-.29), math.sin(-.29))) * 15.5
        # Aimed a little above the door, so it sits low in the frame under the hero's words.
        k.append((0, aim(eye, Vector((9.7, -.1, 1.85)), 3.4)))
        k.append((.006, aim(eye, Vector((9.9, -.8, 1.6)), 3.8)))
        k.append((.013, aim(eye, Vector((11.2, -.6, 1.7)), 5.6)))
        k.append((.021, aim(eye, Vector((8.0, 0, 3.0)), 9.)))
        k.append((.034, aim(eye, Vector((W * .5, 0, 5.0)), 12.5)))
        k.append((HERO_END, {**hero, 'az': .33, 'dist': 14.8}))
        lens = 35 if D_ else 30
        if CAM_PATH != 'actual':
            return start_keys(k, D_, lens, eye) + calmer_keys(D_, lens)
        for n, g in enumerate(STORY):
            t = body(g)
            v = dict(target=t, el=.05, lens=lens, f=2.2, dist=dist_for(GHOST_H, .5 if D_ else .3, lens), sx=.54 if D_ else .5, sy=.5 if D_ else .45)
            if n > 0:
                a = body(STORY[n - 1])
                k.append((BEATS[n]['s'] + TRAVEL * .5, dict(target=(a + t) / 2, az=.03, el=.07, lens=lens, f=8, dist=dist_for(max(abs(a.z - t.z), abs(a.x - t.x)) + 3.4, .9, lens), sx=.5, sy=.5)))
            else:
                k.append((BEATS[0]['s'] + TRAVEL * .45, dict(target=t + Vector((0, 0, -1.5)), az=.12, el=-.1, lens=lens, f=8, dist=dist_for(9, .9, lens), sx=.5, sy=.5)))
            k.append((BEATS[n]['a'], {**v, 'az': -.08}))
            k.append((BEATS[n]['e'], {**v, 'az': .16}))
        k.append((FINAL[0], dict(target=Vector((W * .5, 0, 5.5)), az=.25, el=.45, lens=lens, f=8, dist=dist_for(12, .9, lens), sx=.5, sy=.5)))
        # Higher and closer than scene.py's: this house is lower, and the block across the street hid it.
        wide = dict(target=Vector((W * .5, 2, 3)), el=.62 if D_ else .68, lens=24 if D_ else 26, f=16, dist=55 if D_ else 80, sx=.5, sy=.6 if D_ else .55)
        k.append((FINAL[1], {**wide, 'az': -.35}))
        k.append((1, {**wide, 'az': -.5}))
        return k
    # --cam: calmer ways from room to room for Álvaro to compare (2026-12-30: «we do more zooms than needed»).
    # actual: pull back between rooms to show both, then in; grua: the camera stays as close and slides from
    # window to window; media: the same slide, further back, the window and some front in frame; fachada:
    # the whole front stays in frame and the camera only leans toward each room.
    CAM_PATH = opt('--cam', 'actual')
    # --start / --end (grua only): how the film gets from the owner at the door to the first agent, and from
    # the last agent to the end, for Álvaro to pick (2026-12-30). actual is what grua does today.
    START, END = opt('--start', 'actual'), opt('--end', 'actual')
    def start_keys(k, D_, lens, eye):
        if START == 'actual': return k
        k = [kv for kv in k if kv[0] < .02]
        near = lambda t, size, **o: dict(target=t, az=o.get('az', .02), el=o.get('el', .05), lens=lens, f=o.get('f', 5),
                                         dist=dist_for(size, .9, lens), sx=.5, sy=o.get('sy', .5))
        # Each one shows the whole house, dark, while every room lights up at once (.03 to .04, appear()),
        # then goes in to Contabilidad's window (Álvaro, 2026-12-30).
        whole = aim(eye, Vector((W * .5, 0, 5.0)), 12.5)
        if START == 'quieto':
            # Back to the house, still while it lights up, then in.
            k += [(.023, whole), (.044, whole)]
        elif START == 'frontal':
            # The same, the house straight on from across the street, then straight in to the window.
            front = dict(target=Vector((W * .5, 0, 5.2)), az=0., el=.03, lens=24, f=11, dist=dist_for(11.5, .9, 24), sx=.5, sy=.5)
            k += [(.023, front), (.044, {**front, 'dist': front['dist'] * .98})]
        elif START == 'empuje':
            # Back to the house, then one slow push that starts as it lights up and ends in the window.
            k += [(.023, whole)]
        return k
    ARRIBA = []
    def arriba_at(p):
        """The way up at the end as one curve (Catmull-Rom) through ARRIBA, eased once from start to end."""
        u = ease(min(1, max(0, (p - BEATS[-1]['e']) / (FINAL[1] - BEATS[-1]['e'])))) * (len(ARRIBA) - 1)
        i = min(int(u), len(ARRIBA) - 2); t = u - i
        P = [ARRIBA[max(0, min(len(ARRIBA) - 1, j))] for j in (i - 1, i, i + 1, i + 2)]
        cr = lambda a, b, c, d: .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
        out = {}
        for key in ('az', 'el', 'lens', 'sx', 'sy'): out[key] = cr(*(v[key] for v in P))
        for key in ('dist', 'f'): out[key] = math.exp(cr(*(math.log(v[key]) for v in P)))
        out['target'] = Vector([cr(*(v['target'][n] for v in P)) for n in range(3)])
        return out
    def calmer_keys(D_, lens):
        k = []
        share = {'grua': .5 if D_ else .3, 'media': .26 if D_ else .17}.get(CAM_PATH)
        house = Vector((W * .5, 0, 5.2))
        for n, g in enumerate(STORY):
            t = body(g)
            if CAM_PATH == 'fachada':
                v = dict(target=house.lerp(t, .45), el=.04, lens=lens, f=8, dist=dist_for(8.5 if D_ else 6.5, .9, lens), sx=.5, sy=.5)
            else:
                v = dict(target=t, el=.05, lens=lens, f=2.2 if CAM_PATH == 'grua' else 5, dist=dist_for(GHOST_H, share, lens),
                         sx=.54 if D_ and CAM_PATH == 'grua' else .5, sy=.5 if D_ else .45)
            # Still while the agent works: a slow drift, no orbit.
            k.append((BEATS[n]['a'], {**v, 'az': .02}))
            k.append((BEATS[n]['e'], {**v, 'az': .05}))
        wide = dict(target=Vector((W * .5, 2, 3)), el=.62 if D_ else .68, lens=24 if D_ else 26, f=16, dist=55 if D_ else 80, sx=.5, sy=.6 if D_ else .55)
        front = dict(target=Vector((W * .5, 0, 5.0)), el=.04, lens=24, f=8, dist=dist_for(11.5, .9, 24), sx=.5, sy=.5)
        if END == 'atras':
            # Straight back from the warehouse to the whole front, at the street's height, and it stays there.
            k.append((FINAL[0] + .04, {**front, 'az': .04}))
            k.append((1, {**front, 'az': -.04, 'dist': front['dist'] * 1.08}))
        elif END == 'arriba':
            # Up the front past every lit window to the roof, then over the street.
            # One move without a stop (Álvaro, 2026-12-30): arriba_at() runs it through these points.
            ARRIBA[:] = [k[-1][1],
                         dict(target=Vector((5.5, 1, fl(1) + 1)), az=.03, el=.08, lens=lens, f=5, dist=dist_for(6, .9, lens), sx=.5, sy=.5),
                         dict(target=Vector((W * .5, 0, TOP + 1)), az=-.05, el=.3, lens=lens, f=8, dist=dist_for(9, .9, lens), sx=.5, sy=.5),
                         {**wide, 'az': -.35}]
            k.append((FINAL[1], ARRIBA[-1]))
            k.append((1, ARRIBA[-1]))
        else:
            k.append((FINAL[0] + .02, dict(target=Vector((W * .5, 0, 5.5)), az=.15, el=.3, lens=lens, f=8, dist=dist_for(12, .9, lens), sx=.5, sy=.5)))
            k.append((1, {**wide, 'az': -.4}))
        return k
    for g in STORY: ZONE[g] = ROOMS[g]
    # The opening (Álvaro, 2026-12-29): the day is over, only the street door's light is on while the owner
    # leaves, the rooms dim; just before its agent appears a room goes fully dark, for the contrast with the
    # agent's light; then it is dimly lit until the agent is done, as in scene.py.
    # Every room lights up at once when the agents appear (Álvaro, 2026-12-30), not one after another.
    def appear(n): return (.03, .04)
    # The two agents the camera doesn't visit appear with their floor's agent and light up when it is done.
    MATE = {'productor': 0, 'incorporacion': 1}
    ALL = [(g, n, g) for n, g in enumerate(STORY)] + [(g, n, STORY[n]) for g, n in MATE.items()]
    VACIA = opt('--vacia', 'actual')
    def apply(p):
        set_camera(arriba_at(p) if ARRIBA and BEATS[-1]['e'] < p < FINAL[1] else view_at(KEYS, p))
        on = lit_at(p)
        for g, n, _ in ALL:
            here = smooth(p, appear(n))
            dark = smooth(p, (appear(n)[0] - .006, appear(n)[0]))
            k = max(.06 * (1 - .9 * dark), .06 + .16 * here) + .78 * on[n]
            for m in GMAT[g]:
                m.node_tree.nodes['appear'].inputs['Fac'].default_value = here
                m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .18 + 3.0 * math.sin(math.pi * here)
            GLOW[g].energy = 220 * math.sin(math.pi * here)
            # --vacia lamparas|oscuras: while the office stands empty, the fittings off, or the whole room dark.
            kl = k if VACIA == 'actual' or here > 0 or on[n] > 0 else 0
            for ld, base in ROOMS[g]['lights']: ld.energy = base * (kl if VACIA == 'oscuras' else k)
            for em, base in ROOMS[g]['emit']: em.node_tree.nodes['Emission'].inputs['Strength'].default_value = base * kl
            for e, base in ROOMS[g].get('lamps', []): e.default_value = base * kl
            r = GH[g]; r['z0'] = r.get('z0', r.location.z)
            r.location.z = r['z0'] + math.sin(p * 60 + len(g) * 1.7) * .035 - .3 * (1 - here)
            r.rotation_euler.z = math.sin(p * 37 + len(g)) * .06 + TURN_[g]
        place_owner(p); place_portal(p)
        bpy.context.view_layer.update()
    for name in STORY: GH[name].rotation_euler.z = TURN[name]
    KEYS = keys()
    OUT = f'{HERE}/out/casa/{VARIANT}' if CAM_PATH == 'actual' else f'{HERE}/out/cams/{CAM_PATH}-{START}-{END}/{VARIANT}'; os.makedirs(OUT, exist_ok=True)
    # --glass suave|sin: try the office windows with fainter reflections, or with no glass the camera sees.
    GLASS = opt('--glass', 'actual')
    if GLASS == 'suave':
        bs = M['clear'].node_tree.nodes['Principled BSDF']; bs.inputs['IOR'].default_value = 1.03
    elif GLASS == 'sin':
        for o in bpy.data.objects:
            if o.name.startswith('glass') and min((o.matrix_world @ v.co).z for v in o.data.vertices) > GF:
                o.visible_camera = False
    if GLASS != 'actual': OUT += f'-glass-{GLASS}'; os.makedirs(OUT, exist_ok=True)
    if VACIA != 'actual': OUT += f'-vacia-{VACIA}'; os.makedirs(OUT, exist_ok=True)
    if opt('--still') is not None:
        for p in opt('--still').split(','):
            apply(float(p)); sc.render.filepath = f'{OUT}/still-{p}.png'
            bpy.ops.render.render(write_still=True)
        sys.exit(0)
    PS = samples()
    # --plist file: render only these scroll positions, into <out>-extra (render/fill.py plans them where the film still jumps).
    if opt('--plist'):
        PS = json.load(open(opt('--plist'))); OUT += '-extra'; os.makedirs(OUT, exist_ok=True)
    a, b = (int(x) for x in opt('--frames', f'0:{len(PS)}').split(':'))
    meta_path = f'{OUT}/frames.json'
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    meta.update({'w': sc.render.resolution_x, 'h': sc.render.resolution_y, 'p': PS})
    meta['spots'] = (meta.get('spots', []) + [None] * len(PS))[:len(PS)]
    for n in range(a, min(b, len(PS)), int(opt('--every', 1))):
        apply(PS[n])
        meta['spots'][n] = spots_now()
        sc.render.filepath = f'{OUT}/f{n:03d}.png'
        if not os.path.exists(sc.render.filepath) or '--force' in ARGS:
            bpy.ops.render.render(write_still=True)
        json.dump(meta, open(meta_path, 'w'))
        print('FRAME', n, PS[n], flush=True)
    sys.exit(0)
if opt('--clip'):
    # A short piece of the film in this house, to try it: the owner opens the street door and walks off to
    # the right; the rooms go dark, an agent appears in each one and its room lights up again; the camera
    # opens out onto the whole house, then rises to Contabilidad's window. --clip N renders N frames.
    owner()
    def owner_path(p):
        if p > .4: return None
        inside, step, away = Vector((9.7, .5, 0)), Vector((9.75, -1.0, 0)), Vector((24.0, -1.0, 0))
        if p < .08:
            a = smooth(p, (.015, .08)); return inside.lerp(step, a), 0., 1.5 * a
        b = (p - .08) / .32
        return step.lerp(away, b), math.pi / 2 * smooth(p, (.07, .11)), 1.5 + 14.3 * b
    ORDER = ['finanzas', 'productor', 'secretaria', 'incorporacion', 'redes', 'base']
    base = {g: [(ld, ld.energy) for ld, _ in ROOMS[g]['lights']] for g in ORDER}
    for g in ORDER: GH[g]['z0'] = GH[g].location.z
    eye = Vector((W * .5 + 1.5, -15.3, 1.7))
    t_fin = GH['finanzas'].matrix_world @ Vector((0, 0, .5))
    zoom = dict(target=t_fin, el=.05, lens=35, f=2.2, dist=dist_for(GHOST_H, .5, 35), sx=.54, sy=.5)
    K = [(0, aim(eye, Vector((9.7, -.1, 1.5)), 3.4)), (.08, aim(eye, Vector((9.9, -.8, 1.25)), 3.8)),
         (.17, aim(eye, Vector((11.6, -.6, 1.7)), 5.6)), (.3, aim(eye, Vector((W * .5, 0, 5.0)), 13.5) | {'f': 11}),
         (.55, aim(eye + Vector((-1.5, 0, 0)), Vector((W * .5, 0, 5.2)), 13.0) | {'f': 11}),
         (.75, dict(target=t_fin + Vector((0, 0, -1.6)), az=.1, el=-.05, lens=35, f=8, dist=dist_for(7, .9, 35), sx=.5, sy=.5)),
         (.9, {**zoom, 'az': -.06}), (1, {**zoom, 'az': .06})]
    for k in range(len(K)):
        K[k][1].setdefault('f', 5.6)
    n = int(opt('--clip')); cut = f'{HERE}/out/clip-{STYLE}'; os.makedirs(cut, exist_ok=True)
    for fi in range(n):
        p = fi / (n - 1)
        set_camera(view_at(K, p))
        PORTAL['door'].rotation_euler.z = -1.4 * smooth(p, (0, .03)) * (1 - smooth(p, (.1, .15)))
        place_owner(p)
        for j, g in enumerate(ORDER):
            off = smooth(p, (.06 + .015 * j, .14 + .015 * j))       # the working day ends: lights off
            a = smooth(p, (.16 + .03 * j, .24 + .03 * j))            # the agent appears
            on = smooth(p, (.2 + .03 * j, .3 + .03 * j))             # and its room lights up again
            k = max(1 - .94 * off, .06) * (1 - on) + on
            for ld, e in base[g]: ld.energy = e * k
            for em, e in ROOMS[g]['emit']: em.node_tree.nodes['Emission'].inputs['Strength'].default_value = e * k
            for m in GMAT[g]: m.node_tree.nodes['appear'].inputs[0].default_value = a
            GLOW[g].energy = 60 * math.sin(math.pi * a) if 0 < a < 1 else 0
            r = GH[g]; r.location.z = r['z0'] + math.sin(p * 20 + j * 1.7) * .03 - .3 * (1 - a)
        bpy.context.view_layer.update()
        sc.render.filepath = f'{cut}/f{fi:03d}.png'
        bpy.ops.render.render(write_still=True)
        print('CLIP', fi, flush=True)
    sys.exit(0)
for k, v in views.items():
    v.setdefault('f', 11)
    set_camera(v)
    sc.render.filepath = f'{out}/{STYLE}-{k}.png'
    bpy.ops.render.render(write_still=True)
