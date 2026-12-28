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
    wh = (.9, 3.7, 0, 3.0); shopw = (4.8, 7.0, .6, 3.0); shopd = (7.2, 8.1, 0, 3.0); portal_ = (9.1, 10.3, 0, 2.9)
    wall(Bb, 'y', -.3, .3, 0, W, 0, GF, [wh, shopw, shopd, portal_], base if STYLE != 'b' else facade)
    if STYLE == 'b': Bb.box(-.05, W, -.36, -.3, 0, 1.0, base)                    # the stone plinth
    # Glass and frames.
    for (i, x, (x0, x1, c0, c1)) in ups:
        agent = abs(x - xb) < .01
        glazing(Bb, x0, x1, -.15, c0, c1, splits=() if agent else ((x0 + x1) / 2,))
        # Stone or plaster surround, the sill and the lintel.
        Bb.box(x0 - .16, x0, -.36, -.3, c0, c1 + .16, trim); Bb.box(x1, x1 + .16, -.36, -.3, c0, c1 + .16, trim)
        Bb.box(x0 - .16, x1 + .16, -.38, -.3, c1, c1 + .2, trim)
        # Shutters folded open beside it.
        sw = (x1 - x0) / 2
        Bb.box(x0 - .16 - sw, x0 - .16, -.4, -.36, c0 + .05, c1 - .02, shut)
        Bb.box(x1 + .16, x1 + .16 + sw, -.4, -.36, c0 + .05, c1 - .02, shut)
        if c0 - fl(i) < .1:
            # An iron balcony on a stone slab.
            Bb.box(x0 - .35, x1 + .35, -.95, -.3, fl(i) - .12, fl(i) + .02, trim)
            railing(Bb, x0 - .3, x1 + .3, -.9, fl(i) + .02, h=1.0, step=.11)
            Bb.box(x0 - .33, x0 - .3, -.9, -.3, fl(i) + .02, fl(i) + 1.02, M['steel']); Bb.box(x1 + .3, x1 + .33, -.9, -.3, fl(i) + .02, fl(i) + 1.02, M['steel'])
            prop('planter_pot_clay', x1 + .05, -.65, fl(i) + .02, s=.9)
        else:
            Bb.box(x0 - .1, x1 + .1, -.42, -.3, c0 - .08, c0, trim)
            # A window grille, as on a village house.
            if not agent:
              for k in range(6): Bb.box(x0 + (k + .5) * (x1 - x0) / 6 - .01, x0 + (k + .5) * (x1 - x0) / 6 + .01, -.24, -.22, c0, c1, M['steel'])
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
    Dd.box(-w, 0, -.03, .03, 0, 1.1, M['door_wood']); Dd.box(-w, 0, -.03, .03, 2.65, portal_[3], M['door_wood'])
    Dd.box(-w, -w + .16, -.03, .03, 1.1, 2.65, M['door_wood']); Dd.box(-.16, 0, -.03, .03, 1.1, 2.65, M['door_wood'])
    Dd.quad([(-w + .16, 0, 1.1), (-.16, 0, 1.1), (-.16, 0, 2.65), (-w + .16, 0, 2.65)], M['clear'])
    door = Dd.done(); door.location = (portal_[1], -.15, 0); PORTAL['door'] = door
    text('14', 9.7, -.32, 3.25, .24, M['brass'])
    Bb.done()
    # Inside: every room lit, every agent there.
    for i, z0, zc, depth in ((0, 0, GF, 5.6), (1, fl(1), ceil(1), 4.6), (2, fl(2), ceil(2), 4.6)):
        for key, (x0, x1) in (('A', A), ('B', B_)):
            if i == 0: x0, x1 = ((.3, 4.2) if key == 'A' else (4.3, 8.5))
            fm = M['concrete'] if (i, key) == (0, 'A') else (M['terracotta'] if i == 0 else M['floor_oak'])
            z = room(f'r{i}{key}', x0, x1, 0, depth, z0, zc, fm, power=220)
            for ld, p in z['lights']: ld.energy = p
            ROOMS[GHOST_OF[(i, key)]] = z
            wm = M['green_wall'] if (i, key) == (2, 'B') else (M['brick'] if i == 0 else M['white_wall'])
            box(f'back{i}{key}', x0, x1, depth, depth + .12, z0, zc, wm, c='story')
            for xx in (x0, x1): box(f'part{i}{key}{xx}', xx - .05, xx + .05, 0, depth, z0, zc, M['wall'], c='story')
            g = GHOST_OF[(i, key)]; cx = (x0 + x1) / 2
            if i == 0 and key == 'A':
                for k, sx in enumerate((x0 + .9, x0 + 2.4)): prop('steel_frame_shelves_01', sx, depth - .45, z0)
                for k in range(3): prop('cardboard_box_01', x1 - .7, 1.4 + k * .1, z0 + k * .38, rot=k * .4)
                ghost_at(g, cx - .2, 2.4, z0 + .5)
            elif i == 0:
                prop('wooden_display_shelves_01', x0 + 1.0, depth - .4, z0); prop('wooden_display_shelves_01', x1 - 1.0, depth - .4, z0)
                counter(cx, 2.0, z0)
                ghost_at(g, cx, 2.9, z0 + .25)
            else:
                desk(cx + .5, 2.9, z0, 1.6, .75)
                monitor(cx + .2, 2.95, z0 + DESK, rot=math.pi)
                desk_lamp(cx + 1.05, 3.0, z0 + DESK, rot=math.pi)
                prop('potted_plant_02', x1 - .5, depth - .6, z0, s=1.1)
                prop('hanging_picture_frame_02', cx + .6, depth - .02, z0 + 1.6)
                ghost_at(g, cx - (.1 if key == 'B' else .45), 1.7, z0 + .65)
    # The hall behind the street door.
    plane('hall', [(9.0, .6, 0), (10.4, .6, 0), (10.4, .6, 3.0), (9.0, .6, 3.0)], M['lit'][0], c='story')
    # The agents fully there, without their appearing flash.
    for name, ms in GMAT.items():
        for m in ms: m.node_tree.nodes['appear'].inputs[0].default_value = 1
    for gd in GLOW.values(): gd.energy = 0
    for name, r in GH.items(): r.rotation_euler.z = .2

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
