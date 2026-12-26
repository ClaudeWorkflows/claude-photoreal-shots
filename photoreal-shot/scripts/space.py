"""Space for shot.py: a black hole with really bent light, planets with rings, sharp little stars, a small round moon, one lamp.

A scene file imports it next to shot.py:
  import shot as s, space
  s.start()
  space.moon('assets/moon_dusted_03', radius=60)
  hole = space.BlackHole(wide=46)                     # the gas disc fills 46 degrees of the view
  space.sky(hole, turn=0, up=8, lean=14)              # where it stands: degrees to the right, degrees above the horizon
  s.camera(at=(0, 0, 1.6), look=(0, 10, 3), lens=35, fstop=8)
  space.render()                                      # instead of s.render()

Three rules make space look real, and this file follows them:
  one lamp       the gas around the black hole is the only light, so everything facing away from it is almost black
  no air         nothing gets softer with distance, and stars are tiny
  bolted camera  the camera stands still on the ground or on the ship, and the black hole moves behind it
Needs only what Blender brings along (numpy).
"""
import json, math, os, time
import bpy
import numpy as np
from mathutils import Matrix, Vector
import shot

INNER, OUTER = 2.7, 12.5        # the gas disc, measured in sizes of the black hole
FAR = 19.                       # from how far away it is seen
HALF_W, HALF_H = math.radians(41), math.radians(21)
_sky = None


# ---------------------------------------------------------------- helpers
def _blur(a, sy, sx):
    """Soft blur that wraps around in x."""
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h * 2)[:, None], np.fft.rfftfreq(w)[None]
    k = np.exp(-2 * np.pi ** 2 * ((fy * sy) ** 2 + (fx * sx) ** 2))
    return np.fft.irfft2(np.fft.rfft2(np.concatenate([a, a[::-1]])) * k, s=(h * 2, w))[:h].astype(np.float32)


def _pick(img, y, x, wrap=False):
    """Read a picture between its dots."""
    h, w = img.shape[:2]
    y = np.clip(y, 0, h - 1.001)
    x = x % w if wrap else np.clip(x, 0, w - 1.001)
    i, j = y.astype(np.int32), x.astype(np.int32)
    j = np.minimum(j, w - 1)
    a, b = (y - i).astype(np.float32), (x - j).astype(np.float32)
    if img.ndim == 3:
        a, b = a[..., None], b[..., None]
    k = (j + 1) % w
    return (img[i, j] * (1 - b) + img[i, k] * b) * (1 - a) + (img[i + 1, j] * (1 - b) + img[i + 1, k] * b) * a


def _heat_colour(t):
    """Colour of glowing gas at a temperature, as linear light."""
    t = np.clip(t, 1000, 20000) / 100
    hot = t > 66
    r = np.where(hot, 1.292 * np.maximum(t - 60, 1) ** -.1332, 1.)
    g = np.where(hot, 1.13 * np.maximum(t - 60, 1) ** -.0755, .39 * np.log(t) - .632)
    b = np.where(hot, 1., .543 * np.log(np.maximum(t - 10, 1)) - 1.196)
    return np.clip(np.stack([r, g, b], -1), 0, 1) ** 2.2


# ---------------------------------------------------------------- the black hole
class BlackHole:
    """wide: how many degrees of the view the whole disc fills. tilt: how far the lens is above the disc, 4 to 10 looks best.
    clouds: 0 smooth and fake, 1 torn gas. heat: 4500 deep orange, 6500 almost white. speed: how fast the gas turns.
    detail: how many dots across the black hole is worked out, 0 takes it from the size of the picture."""

    def __init__(self, wide=46., tilt=6., clouds=1., heat=5200., bright=9., speed=1.2, detail=0, seed=1):
        self.wide, self.tilt, self.clouds, self.heat = wide, math.radians(tilt), clouds, heat
        self.bright, self.speed, self.detail, self.seed = bright, speed, detail, seed
        self.zoom = math.tan(math.radians(wide) / 2) / math.tan(math.asin(OUTER / FAR))
        self.map = None

    def _paths(self):
        """Light paths near a black hole all look alike: only the angle at which they start matters. So trace 1800 of them once."""
        lost = math.asin(1.5 * math.sqrt(3) / FAR * math.sqrt(1 - 1 / FAR))         # below this angle the light falls in
        k = np.linspace(0, 1, 900)
        a = np.concatenate([lost * (1 - (1 - k[:-1]) ** 3), lost + (math.radians(48) - lost) * k ** 3 + 1e-6])
        n, d = 1500, 3.3 * math.pi / 1500
        u, v = np.full(a.shape, 1 / FAR), 1 / FAR / np.tan(np.maximum(a, 1e-5)) * math.sqrt(1 - 1 / FAR)
        out = np.zeros((len(a), n), np.float32)
        f = lambda q: 1.5 * q * q - q
        for i in range(n):
            out[:, i] = u
            for _ in range(4):                                                       # small steps keep the thin ring exact
                h = d / 4
                v1 = v + f(u) * h / 2
                u1 = u + v1 * h
                v = v1 + f(u1) * h / 2
                u = np.where((u >= 1) | (u <= 0), u, u1)
            u = np.where(u > 1, 1.01, np.where(u < 0, -.01, u))
        self.start, self.path, self.step = a, out, d

    def _gas(self, th=4096, rr=640):
        r = np.random.default_rng(self.seed)
        n = lambda sy, sx: (lambda q: q / q.std())(_blur(r.normal(0, 1, (rr, th)).astype(np.float32), sy, sx))
        t = .62 * n(26, 300) + .55 * n(11, 150) + .5 * n(5.2, 85) + .4 * n(2.6, 55) + .34 * n(1.4, 30) + .2 * n(.8, 14)
        push = n(34, 170) * 8 + n(14, 70) * 3.5                                      # a slow swirl breaks up the grooves of a record
        y, x = np.mgrid[:rr, :th].astype(np.float32)
        t = np.exp(.95 * self.clouds * _pick(t, y + push, x, True))
        self.tex, self.lift = np.minimum(t / t.mean(), 7), .7 * n(20, 150) + .5 * n(8, 60)

    def _prepare(self, dots):
        """Where does the light of every dot meet the gas? The disc is 9 thin sheets, a little different for every dot, so it has a real thickness."""
        t0 = time.time()
        self._paths(); self._gas()
        w, h = dots, int(dots * HALF_H / HALF_W)
        az, el = np.meshgrid((np.arange(w) + .5) / w * 2 * HALF_W - HALF_W, HALF_H - (np.arange(h) + .5) / h * 2 * HALF_H)
        d = np.stack([np.cos(el) * np.sin(az), np.cos(el) * np.cos(az), np.sin(el)], -1).reshape(-1, 3)
        eye = np.array([0, -math.cos(self.tilt), math.sin(self.tilt)])
        right, inward = np.array([1., 0, 0]), -eye
        up = np.cross(right, inward)
        d = d @ np.stack([right, inward, up])
        ang = np.arccos(np.clip(d @ inward, -1, 1))
        side = d - (d @ inward)[:, None] * inward
        side /= np.linalg.norm(side, axis=1)[:, None] + 1e-12                       # the path stays in the plane of eye and side
        # the innermost ring is thinner than one dot and would turn into beads: 12 rays for every dot there
        crit, dot = math.asin(1.5 * math.sqrt(3) / FAR * math.sqrt(1 - 1 / FAR)), 2 * HALF_W / w
        ring = np.nonzero(np.abs(ang - crit) < 3 * dot)[0]
        ang = np.concatenate([ang, (ang[ring][:, None] + ((np.arange(12) + .5) / 12 - .5) * dot).ravel()])
        side = np.concatenate([side, np.repeat(side[ring], 12, 0)])
        row = np.interp(ang, self.start, np.arange(len(self.start)))
        edge = int(np.sum(self.start < crit))    # never mix a path that falls in with one that gets away
        row = np.where((row > edge - 1) & (row < edge), np.where(row < edge - .5, edge - 1.001, edge), row)
        last = self.path[np.minimum(row.astype(int) + 1, len(self.start) - 1), -1]
        self.open = (last <= 0).astype(np.float32)
        A, B = eye[2], side[:, 2]
        size, zero = np.hypot(A, B), np.arctan2(B, A)
        hits, r01 = [], np.random.default_rng(self.seed + 5).random(len(ang)) - .5
        for turn in range(3):
            for sheet in range(9):
                level = (sheet - 4 + r01) / 4.5 * 2.1
                s = -1 if turn % 2 else 1                                            # above the disc first, then below it, then above again
                q = np.clip(.019 * level * s / size, -1, 1)
                psi = zero + np.where(turn % 2, -1, 1) * np.arccos(q) if turn < 2 else zero + 2 * math.pi + np.arccos(q)
                psi = np.where(psi < 0, psi + 2 * math.pi, psi)
                ok = np.nonzero((psi < self.step * (self.path.shape[1] - 2)) & (np.abs(.019 * level) < size * .999))[0]
                p = psi[ok]
                u = _pick(self.path, row[ok], p / self.step)
                r = 1 / np.maximum(u, 1e-3)
                good = (u > 0) & (u < 1) & (r > INNER) & (r < OUTER)
                ok, p, r, u = ok[good], p[good], r[good], u[good]
                if not len(ok):
                    continue
                pos = np.cos(p)[:, None] * eye + np.sin(p)[:, None] * side[ok]
                along = -np.sin(p)[:, None] * eye + np.cos(p)[:, None] * side[ok]
                du = (_pick(self.path, row[ok], p / self.step + .5) - _pick(self.path, row[ok], p / self.step - .5)) / self.step
                way = along - (du * r)[:, None] * pos                                # direction of the light where it meets the gas
                way /= np.linalg.norm(way, axis=1)[:, None]
                spin = np.minimum(np.sqrt(.5 / np.maximum(r - 1, .3)), .72)
                flat = np.hypot(pos[:, 0], pos[:, 1]) + 1e-9
                c = (-pos[:, 1] * way[:, 0] + pos[:, 0] * way[:, 1]) / flat * spin
                shift = np.sqrt(np.maximum(1 - 1 / r, .02)) * np.sqrt(1 - spin ** 2) / (1 + c)
                slant = np.minimum(1 / np.maximum(np.abs(way[:, 2] - pos[:, 2] * (way * pos).sum(1)), .06), 14.) * 2.1 / 4.5
                hits.append((p, ok, r, np.arctan2(pos[:, 1], pos[:, 0]), level[ok] * s, slant, shift))
        cat = [np.concatenate([q[i] for q in hits]) for i in range(7)]
        order = np.lexsort((cat[0], cat[1]))                                         # every dot: its gas from front to back
        p, dot, r, phi, level, slant, shift = (q[order] for q in cat)
        self.map = dict(w=w, h=h, ring=ring, dot=dot.astype(np.int32), r=r.astype(np.float32), phi=phi.astype(np.float32),
                        level=level.astype(np.float32), slant=slant.astype(np.float32), g=(shift ** .42).astype(np.float32))
        first = np.concatenate([[True], dot[1:] != dot[:-1]])
        self.map['first'] = np.nonzero(first)[0]
        print(f'Light paths of the black hole: {w} x {h} dots, {len(r) / 1e6:.1f} million meetings with the gas, {time.time() - t0:.0f} s', flush=True)

    def picture(self, seconds=0.):
        """The black hole at one moment: light (h, w, 3) and how much of the sky behind each dot is still seen (h, w)."""
        if self.map is None:
            self._prepare(self.detail or 1600)
        m = self.map
        r, n = m['r'], len(self.open)
        th = self.tex.shape[1]
        ph = (m['phi'] - .7071 * r ** -1.5 * (seconds * self.speed + 40) - 1.5 * np.log(r)) / 6.2831853 * th
        u = (r - INNER) / (OUTER - INNER) * self.tex.shape[0]
        w = m['level'] - _pick(self.lift, u, ph, True) * .75
        f = _pick(self.tex, u + 9 * w, ph + 45 * w, True)
        a, b = np.minimum((r - INNER) / .55, 1), np.minimum((OUTER - r) / 7.5, 1)
        thick = a ** 1.5 * b ** 3 * (2.5 - 1.5 * b) * (INNER / r) ** 1.45
        solid = 1 - np.exp(-np.exp(-w * w * 1.1) * f * thick * m['slant'] * 1.5)
        glow = thick * (.35 + .65 * np.minimum(f, 3)) * m['g'] ** 3.2 * self.bright
        colour = _heat_colour(self.heat * (INNER / r) ** .5 * m['g'] * (.86 + .14 * np.minimum(f, 2.5)))
        # add up front to back: what is left of the light after all gas in front of it
        left = np.log(np.maximum(1 - solid * .96, 1e-6))
        run = np.cumsum(left, dtype=np.float64) - left
        size = np.diff(np.concatenate([m['first'], [len(r)]]))
        before = np.exp(run - np.repeat(run[m['first']], size)).astype(np.float32)
        light = (before * solid * glow)[:, None] * colour
        out = np.stack([np.bincount(m['dot'], light[:, i], n) for i in range(3)], -1).astype(np.float32)
        clear = np.exp(np.bincount(m['dot'], left, n)).astype(np.float32) * self.open
        out = np.minimum(out, 16)
        flat = out[:m['w'] * m['h']].reshape(m['h'], m['w'], 3)
        for i in range(3):
            flat[..., i] = np.maximum(_blur(flat[..., i], .8, .8), 0)              # the thin sheets are a little grainy
        fine = lambda a: a[m['w'] * m['h']:].reshape(-1, 12, *a.shape[1:]).mean(1)
        out[m['ring']], clear[m['ring']] = fine(out), fine(clear)
        cut = lambda a: a[:m['w'] * m['h']].reshape(m['h'], m['w'], *a.shape[1:])
        return cut(out), cut(clear)


# ---------------------------------------------------------------- the sky
def _stars(count=26000, seed=9):
    r = np.random.default_rng(seed)
    z, a = 1 - 2 * r.random(count), r.random(count) * 2 * np.pi
    d = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
    t = r.normal(0, 1, count)
    c = np.clip(np.stack([1 + .16 * t, np.ones(count), 1 - .2 * t], -1), .55, 1.5)
    return d, c * np.minimum(r.pareto(1.25, count) * .02, 2.5)[:, None]


class Sky:
    """Where the black hole stands. Change turn, up and lean between pictures to let it rise."""

    def __init__(self, hole, turn, up, lean, light, stars):
        self.hole, self.turn, self.up, self.lean, self.light, self.stars = hole, turn, up, lean, light, stars
        self.points = _stars()
        self.lamp = self.card = None

    def frame(self):
        """Direction to the hole, and its own right and up."""
        t, u, k = (math.radians(v) for v in (self.turn, self.up, self.lean))
        f = Vector((math.sin(t) * math.cos(u), math.cos(t) * math.cos(u), math.sin(u)))
        r = f.cross(Vector((0, 0, 1))).normalized()
        v = r.cross(f)
        return f, r * math.cos(k) + v * math.sin(k), v * math.cos(k) - r * math.sin(k)

    def move(self):
        f, r, u = self.frame()
        for o, x, z in ((self.lamp, -r, f), (self.card, r, -f)):                     # a lamp shines backwards along its own z
            if o:
                o.matrix_world = Matrix.Translation(f * 3000) @ Matrix((x, u, z)).transposed().to_4x4()


def sky(hole, turn=0., up=8., lean=12., light=1., stars=1.):
    """Black space, tiny stars and one lamp: the gas. lean: how far the disc is tipped sideways, a flat one looks dull.
    light: how strongly the gas lights the ground compared with how bright it looks."""
    global _sky
    w = bpy.data.worlds.new('space')
    shot.S.world = w
    w.use_nodes = True
    next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (0, 0, 0, 1)
    _sky = Sky(hole, turn, up, lean, light, stars)
    hole.detail = hole.detail or min(max(1600, int(shot.OPT.width * 1.5)), 3200)
    pic, _ = hole.picture()
    k = 3000 * hole.zoom
    # the lamp: as wide as the bright part of the disc, with its true amount of light and colour
    y, x = np.mgrid[:pic.shape[0], :pic.shape[1]]
    lum = pic.sum(2)
    area = (2 * HALF_W / pic.shape[1]) * (2 * HALF_H / pic.shape[0]) * k * k
    total = pic.sum((0, 1)) * area                                                  # light times surface
    sx, sy = (math.sqrt((lum * (q - (lum * q).sum() / lum.sum()) ** 2).sum() / lum.sum()) for q in (x, y))
    d = bpy.data.lights.new('gas', 'AREA')
    d.shape, d.size, d.size_y = 'ELLIPSE', sx * 4 * 2 * HALF_W / pic.shape[1] * k, sy * 4 * 2 * HALF_H / pic.shape[0] * k
    d.color = tuple(float(v) for v in total / total.max())
    d.energy = float(total.max()) * math.pi * light
    lamp = bpy.data.objects.new('gas', d)
    shot.S.collection.objects.link(lamp)
    lamp.visible_camera = lamp.visible_glossy = False
    _sky.lamp = lamp
    # a card with its picture, seen only in reflections: glass and metal show a real black hole
    im = bpy.data.images.new('black hole', pic.shape[1], pic.shape[0], float_buffer=True, alpha=False)
    c = np.ones((*pic.shape[:2], 4), np.float32); c[..., :3] = pic[::-1]
    im.pixels.foreach_set(c.ravel()); im.update()
    mw, mh = math.tan(HALF_W) * k, math.tan(HALF_H) * k
    me = bpy.data.meshes.new('mirror'); me.from_pydata([(-mw, -mh, 0), (mw, -mh, 0), (mw, mh, 0), (-mw, mh, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    m = bpy.data.materials.new('mirror'); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    out, e, t = next(q for q in n if q.type == 'OUTPUT_MATERIAL'), n.new('ShaderNodeEmission'), n.new('ShaderNodeTexImage')
    t.image = im; l.new(t.outputs[0], e.inputs[0]); l.new(e.outputs[0], out.inputs[0])
    m.cycles.emission_sampling = 'NONE'
    me.materials.append(m)
    card = bpy.data.objects.new('mirror', me); shot.S.collection.objects.link(card)
    card.visible_camera = card.visible_diffuse = card.visible_shadow = False
    _sky.card = card
    _sky.move()
    return _sky


def moon(folder, radius=60., metres=3., relief=.12, hills=.25, dark=.8, craters=14, seed=3, detail=900, near=12.):
    """A small round moon: the ground bends away, so the horizon is close. radius: in metres, 60 is a toy planet, 1700 feels large."""
    size = min(radius * .95, 400.)
    g = shot.ground(folder, size=size, near=min(near, size * .6), metres=metres, relief=relief, hills=0, dark=dark, detail=detail)
    me = g.data
    v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    r = np.random.default_rng(seed)
    x, y = v[:, 0], v[:, 1]
    for i in range(8):
        s, a, p = r.uniform(.05, .5), r.uniform(0, 6.28), r.uniform(0, 6.28)
        v[:, 2] += hills * .16 / (s + .2) * np.sin((x * math.cos(a) + y * math.sin(a)) * s + p)
    for i in range(craters):
        a, far = r.uniform(-1.1, 1.1), r.uniform(.12, .8) * size
        cx, cy, c = far * math.sin(a), far * math.cos(a), r.uniform(.03, .12) * far + .5
        q = np.hypot(x - cx, y - cy) / c
        v[:, 2] += c * (np.where(q < 1, .24 * (q * q - 1), 0) + .09 * np.exp(-((q - 1.05) / .22) ** 2))
    v[:, 2] -= radius - np.sqrt(np.maximum(radius ** 2 - np.minimum(x * x + y * y, (radius * .999) ** 2), 0))
    me.vertices.foreach_set('co', v.ravel()); me.update()
    bpy.context.view_layer.update()
    return g


def turned(profile, material, sides=96, at=(0, 0, 0)):
    """A round thing from its outline, like on a potter's wheel: towers, domes, lamps, tanks. profile: list of (radius, height)."""
    n, k = sides, len(profile)
    a = np.arange(n) / n * 2 * np.pi
    v = [(q * math.cos(b), q * math.sin(b), z) for q, z in profile for b in a]
    f = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
    me = bpy.data.meshes.new('turned'); me.from_pydata(v, [], f); me.materials.append(material)
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    wide, run = max(q for q, _ in profile), np.concatenate([[0], np.cumsum([math.dist(profile[i], profile[i + 1]) for i in range(k - 1)])])
    uv = [(c * 2 * math.pi * wide / n, run[e]) for i in range(k - 1) for j in range(n) for c, e in ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))]
    me.uv_layers.new().data.foreach_set('uv', np.array(uv, np.float32).ravel())       # in metres: use surface(..., on='UV')
    o = bpy.data.objects.new('turned', me); shot.S.collection.objects.link(o)
    o.location = at
    e = o.modifiers.new('edges', 'EDGE_SPLIT'); e.split_angle = math.radians(28)
    return o


# ---------------------------------------------------------------- a planet with rings
class Planet:
    """turn, up: where its middle stands, in degrees. wide: how many degrees of the view the globe fills (without the rings).
    tilt: how far we are above the rings, 5 to 15 looks best. roll: the whole planet tipped sideways.
    colours: dark band, light band, haze at the edge. rings: (inner, outer) in planet sizes, or None.
    dusk: how softly day turns into night.
    crescent: a film trick, the light on the globe comes this many degrees more from our side, so that the bright edge is wider.
    night: how much of the side that faces away from the gas can be seen (weak cold light behind the camera)."""

    def __init__(self, turn=-14., up=-6., wide=44., tilt=9., roll=-14., rings=(1.28, 2.35), night=.05, spin=.6, through=True, dusk=.1, crescent=22.,
                 colours=((.13, .20, .29), (.70, .64, .55), (.26, .52, 1.)), seed=4):
        self.turn, self.up, self.wide, self.tilt, self.roll, self.rings = turn, up, wide, tilt, roll, rings
        self.through, self.crescent, self.night, self.spin, self.dusk, self.seed = through, crescent, night, spin, dusk, seed
        self.dark, self.pale, self.haze = (np.array(c, np.float32) for c in colours)
        r = np.random.default_rng(seed)
        # the clouds: bands of latitude, pulled into swirls where two bands slide past each other
        H, W = 2048, 6144
        lat = np.linspace(-1, 1, H)
        soft = lambda a, k: np.convolve(np.pad(a, 200, 'edge'), np.exp(-.5 * (np.arange(-150, 151) / k) ** 2), 'same')[200:-200]
        line = lambda k: (lambda q: q / q.std())(soft(r.normal(0, 1, H), k * 1.33))
        band = .9 * line(46) + .6 * line(20) + .32 * line(8) + .16 * line(3)
        flow = (lambda q: q / np.abs(q).max())(np.gradient(soft(band, 6)))
        n = lambda sy, sx: (lambda q: q / q.std())(_blur(r.normal(0, 1, (H, W)).astype(np.float32), sy, sx))
        y, x = np.mgrid[:H, :W].astype(np.float32)
        curl = 8 * n(12, 60) + 5 * n(5.5, 24) + 3 * n(2.6, 10) + 1.6 * n(1.3, 4.5)
        strong = (.25 + np.abs(flow))[:, None].astype(np.float32)
        t = np.repeat(band[:, None].astype(np.float32), W, 1) + .13 * n(1.5, 70) + .12 * n(3.5, 32) + .10 * n(1.2, 7) * strong * 2
        t = _pick(t, y + curl * strong * 1.5, x + 52 * n(18, 75) * strong, True)
        self.clouds = 1 / (1 + np.exp(-1.45 * t)).astype(np.float32)
        # the rings: thousands of thin ones, a few empty gaps
        k = 6000
        v = np.linspace(0, 1, k)
        long = lambda w: (lambda q: q / q.std())(np.convolve(np.pad(r.normal(0, 1, k), 3000, 'wrap'), np.exp(-.5 * (np.arange(-int(4 * w), int(4 * w) + 1) / w) ** 2), 'same')[3000:-3000])
        q = .75 * long(420) + .6 * long(130) + .5 * long(38) + .42 * long(12) + .34 * long(4)
        tau = np.exp(.8 * q - .35)
        step = lambda a, b: 1 / (1 + np.exp(np.clip(-(v - a) / b, -60, 60)))
        tau *= step(.02, .006) * (1 - step(.985, .003)) * (.12 + .88 * step(.2, .012))    # a thin veil inside, a sharp end outside
        for at, w, keep in ((.615, .021, .03), (.655, .006, .2), (.874, .0045, .01), (.36, .003, .1), (.952, .0016, .02)):
            tau *= 1 - (1 - keep) * (step(at - w, .0012) - step(at + w, .0012))
        self.tau = np.minimum(tau, 3.2).astype(np.float32)
        warm = soft(r.normal(0, 1, k), 60)
        self.tone = (1 + .13 * np.clip(warm / warm.std(), -2, 2)).astype(np.float32)
        self.sum = np.concatenate([[0], np.cumsum(self.tau, dtype=np.float64)]) / k
        g = .7 * n(1.2, 9) + .6 * n(3, 30) + .5 * n(9, 90)                                 # clumps of ice, seen only close by
        self.clumps = (g / g.std()).astype(np.float32)

    def frame(self):
        t, u = math.radians(self.turn), math.radians(self.up)
        c = np.array([math.sin(t) * math.cos(u), math.cos(t) * math.cos(u), math.sin(u)])
        right = np.cross(c, [0, 0, 1.]); right /= np.linalg.norm(right)
        top = np.cross(right, c)
        a, b = math.radians(self.roll), math.radians(self.tilt)
        axis = (top * math.cos(a) + right * math.sin(a)) * math.cos(b) - c * math.sin(b)
        return c / math.sin(math.radians(self.wide) / 2), axis                          # its middle, one unit is the size of the globe

    def over(self, d, back, sun, glow, seconds, dot):
        """Lay the planet over the sky. d: directions (n, 3), back: light behind it, sun: direction of the gas, glow: its colour,
        dot: how wide one ray is."""
        C, N = self.frame()
        C, N, L = C.astype(np.float32), N.astype(np.float32), np.asarray(sun, np.float32)
        ease = lambda x, s: s * np.logaddexp(0, x / s)                                    # the lamp is wide, so day fades softly into night
        up = np.array([0, 0, 1.], np.float32)
        X = np.cross(N, up); X /= np.linalg.norm(X); Y = np.cross(N, X)
        mid = d @ C
        far2 = float(C @ C)
        b2 = np.maximum(far2 - mid * mid, 0)                                               # how close the ray passes to the middle, squared
        b = np.sqrt(b2)
        out = back.copy()
        # ---- the globe
        c = C / np.linalg.norm(C)
        side = L - (L @ c) * c
        g = min(math.acos(min(max(float(L @ c), -1), 1)) + math.radians(self.crescent), 2.6)
        S = (c * math.cos(g) + side / (np.linalg.norm(side) + 1e-6) * math.sin(g)).astype(np.float32)
        hit = (b < 1) & (mid > 0)
        t = np.full(len(d), np.inf, np.float32)
        t[hit] = mid[hit] - np.sqrt(1 - b2[hit])
        p = d[hit] * t[hit][:, None] - C
        mu, day = np.maximum(-(p * d[hit]).sum(1), 0), p @ S
        lat, lon = np.clip(p @ N, -1, 1), np.arctan2(p @ Y, p @ X)
        H, W = self.clouds.shape
        c = _pick(self.clouds, (lat + 1) / 2 * (H - 1), (lon / 6.2831853 + .5) * W + seconds * self.spin * W / 360, True)[:, None]
        skin = self.dark * (1 - c) + self.pale * c
        light = ease(day, self.dusk)
        if self.rings:                                                                     # the thin shadows of the rings on the clouds
            q = -(p @ N) / (S @ N if abs(S @ N) > .02 else .02)
            r = np.linalg.norm(p + q[:, None] * S, axis=1)
            light = light * np.where(q > 0, np.exp(-self._tau(r) / max(abs(float(S @ N)), .12)), 1)
        thick = 1 - np.exp(-.10 / (mu + .035))                                             # haze: more of it towards the edge
        col = skin * light[:, None] * glow * 1.5 * (.35 + .65 * mu[:, None] ** .4)
        col += thick[:, None] * self.haze * glow * (ease(day + .06, .05) * .9)[:, None]
        shine = np.exp(-((np.abs(lat) - .30) / .34) ** 2) if self.rings else 0 * lat       # bright rings light up the night side a little
        away = np.maximum(p @ (-C / np.linalg.norm(C) * .8 + X * .6), 0)
        col += skin * self.night * (1.6 * away[:, None] * np.array([.50, .74, 1.]) + .45 * np.asarray(shine)[:, None] * glow) * (mu[:, None] ** .35)
        out[hit] = col
        # ---- the air around the edge, very bright where the gas stands right behind it
        rim = ~hit & (b < 1.09) & (mid > 0)
        n = d[rim] * mid[rim][:, None] - C
        h = b[rim] - 1
        lit = ease((n @ S) / b[rim] + .10, .07) / (1 + np.exp(-((n @ N) / b[rim] + (.10 if self.rings else 9)) / .05))   # the rings keep the light away below them
        near = np.exp(-(1 - np.clip(d[rim] @ L, -1, 1)) / .10)
        a = np.exp(-h / .0042) * .85
        g = (np.exp(-h / .0042) * (.6 + 3.5 * near) + .05 * np.exp(-h / .016) * (.4 + 2 * near)) * lit
        out[rim] = out[rim] * (1 - a)[:, None] + g[:, None] * (self.haze * .88 + .12) * glow
        # ---- the rings
        if self.rings:
            dn = d @ N
            s = (C @ N) / np.where(np.abs(dn) < 1e-6, 1e-6, dn)
            ok = np.nonzero((s > 0) & (s < t) & (s < 40))[0]
            q = d[ok] * s[ok][:, None] - C
            r = np.linalg.norm(q, axis=1)
            near = 2.2 * s[ok] * dot / (np.abs(dn[ok]) + .004)                                    # a soft edge needs a little room
            keep = (r > self.rings[0] - near) & (r < self.rings[1] + near)
            ok, q, r = ok[keep], q[keep], r[keep]
            m, m0 = np.abs(dn[ok]) + .004, abs(float(L @ N)) + .05
            flat = d[ok] - dn[ok][:, None] * N
            cos = (flat * q).sum(1) / (np.linalg.norm(flat, axis=1) * r)
            wide = 2.2 * s[ok] * dot * np.sqrt((cos / m) ** 2 + 1 - cos * cos)                    # far away one dot covers many thin rings
            tau = self._tau(r, wide)
            size = np.clip(1.3 - wide / .009, 0, 1)                                           # clumps fade out before they get smaller than a dot
            h2, w2 = self.clumps.shape
            around = (np.arctan2(q @ Y, q @ X) / 6.2831853 - seconds * .0006 * r ** -1.5) * 9
            tau = tau * np.exp(.11 * size * _pick(self.clumps, (r * .9 % 1) * (h2 - 2), around * w2, True))
            tone = np.interp((r - self.rings[0]) / (self.rings[1] - self.rings[0]), np.linspace(0, 1, len(self.tone)), self.tone).astype(np.float32)
            m = m + .02
            clear = np.exp(-tau / m)
            same = not self.through and (L @ N) * -(C @ N) > 0                             # do we see the side that the gas lights?
            if same:
                back_light = m0 / (m + m0) * (1 - np.exp(-tau * (1 / m + 1 / m0)))
            else:
                back_light = m0 / np.maximum(np.abs(m - m0), .02) * np.abs(clear - np.exp(-tau / m0))
            ahead = np.clip(d[ok] @ L, -1, 1)
            dust = .16 + 3.2 * np.exp(-(1 - ahead) / .05) + 1.0 * np.exp(-(1 - ahead) / .28)   # ice dust glows when the light is behind it
            along = q @ L
            miss = np.sqrt(np.maximum(r * r - along * along, 0))
            shade = np.where(along < 0, 1 / (1 + np.exp(-(miss - 1) / .035)), 1)             # the shadow of the globe on the rings
            ice = np.array([.90, .77, .62], np.float32) * tone[:, None]
            lum = (back_light * dust * (.012 + shade))[:, None] * ice * glow
            lum += (self.night * .35 * (1 - clear))[:, None] * ice * np.array([.62, .78, 1.], np.float32)
            out[ok] = out[ok] * clear[:, None] + lum
        return out

    def _tau(self, r, wide=.002):
        a, b = self.rings
        v, w = (r - a) / (b - a), np.maximum(wide / (b - a), 1 / len(self.tau))
        k = np.linspace(0, 1, len(self.sum))
        return ((np.interp(v + w / 2, k, self.sum) - np.interp(v - w / 2, k, self.sum)) / w).astype(np.float32)


_planet = None


def planet(**settings):
    """A big planet with rings between us and the black hole. Everything in Planet can be set here and changed while it moves."""
    global _planet
    _planet = Planet(**settings)
    return _planet


# ---------------------------------------------------------------- pictures
def _background(width, height, seconds):
    """Stars and the black hole exactly as the camera sees them, sharp to the last dot."""
    cam = shot.S.camera
    R = np.array(cam.matrix_world.to_quaternion().to_matrix())
    k = cam.data.sensor_width / 2 / cam.data.lens
    x, y = np.meshgrid((np.arange(width) + .5 - width / 2) / (width / 2) * k, -(np.arange(height) + .5 - height / 2) / (width / 2) * k)
    d = np.stack([x, y, -np.ones_like(x)], -1).astype(np.float32) @ R.T.astype(np.float32)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    # stars first
    out = np.zeros((height, width, 3), np.float32)
    p, c = _sky.points
    q = p @ R
    ok = q[:, 2] < -.05
    q, c = q[ok], c[ok]
    px, py = (-q[:, 0] / q[:, 2] / k + 1) * width / 2 - .5, (q[:, 1] / q[:, 2] / k) * width / 2 + height / 2 - .5
    ok = (px > 1) & (px < width - 2) & (py > 1) & (py < height - 2)
    px, py, c = px[ok], py[ok], c[ok] * _sky.stars * 1.6
    i, j = py.astype(int), px.astype(int)
    fy, fx = py - i, px - j
    for a, b, s in ((0, 0, (1 - fy) * (1 - fx)), (0, 1, (1 - fy) * fx), (1, 0, fy * (1 - fx)), (1, 1, fy * fx)):
        np.add.at(out, (i + a, j + b), (c * s[:, None]).astype(np.float32))
    # then the hole in front of them
    hole = _sky.hole
    pic, clear = hole.picture(seconds)
    f, r, u = (np.array(v, np.float32) for v in _sky.frame())
    df, dx, dy = d @ f, d @ r, d @ u
    # a smaller or larger hole is the same picture, scaled around its middle
    tx, ty = dx / np.maximum(df, 1e-4) / hole.zoom, dy / np.maximum(df, 1e-4) / hole.zoom
    az, el = np.arctan(tx), np.arctan(ty / np.sqrt(1 + tx * tx))
    ins = (df > 0) & (np.abs(az) < HALF_W * .995) & (np.abs(el) < HALF_H * .995)
    h, w = clear.shape
    gx, gy = (az[ins] + HALF_W) / (2 * HALF_W) * w - .5, (HALF_H - el[ins]) / (2 * HALF_H) * h - .5
    m = max(1, round(w / (2 * HALF_W) * k * 2 / width / hole.zoom))               # several dots of the hole in one dot of the picture
    light, through = np.zeros((len(gx), 3), np.float32), np.zeros(len(gx), np.float32)
    for a in range(m):
        for b in range(m):
            oy, ox = gy + (a - (m - 1) / 2), gx + (b - (m - 1) / 2)
            light += _pick(pic, oy, ox) / m ** 2
            through += _pick(clear, oy, ox) / m ** 2
    out[ins] = out[ins] * through[:, None] + light
    if _planet:
        # a planet has razor thin lines: five rays for every dot, never at the same place in two dots
        lum = pic.reshape(-1, 3).mean(0)
        glow = ((lum / lum.max()) ** .72 * _sky.light).astype(np.float32)            # our eyes get used to orange light
        e, dots, rand = k / width, np.zeros_like(out), np.random.default_rng(3)
        ja, jb = (rand.random(d.shape[:2] + (1,), np.float32) for _ in 'ab')
        for i in range(5):
            a, b = (i / 5 + ja) % 1 - .5, (i * 2 % 5 / 5 + jb) % 1 - .5
            v = (d + a * 2 * e * R[:, 0].astype(np.float32) + b * 2 * e * R[:, 1].astype(np.float32)).reshape(-1, 3)
            v /= np.linalg.norm(v, axis=1, keepdims=True)
            dots += _planet.over(v, out.reshape(-1, 3), f, glow, seconds, 1.2 * e).reshape(out.shape) / 5
        out = dots
    return out


def _read(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name, im.alpha_mode = 'Linear Rec.709', 'PREMUL'
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1].copy()
    bpy.data.images.remove(im)
    return a


def _write(path, a):
    im = bpy.data.images.new('out', a.shape[1], a.shape[0], float_buffer=True, alpha=False)
    im.colorspace_settings.name = 'Linear Rec.709'
    c = np.ones((*a.shape[:2], 4), np.float32); c[..., :3] = a[::-1]
    im.pixels.foreach_set(c.ravel())
    s = shot.S.render.image_settings
    s.file_format, s.color_mode, s.color_depth, s.exr_codec = 'OPEN_EXR', 'RGB', '16', 'ZIP'
    im.save_render(path + '.part.exr', scene=shot.S)
    os.replace(path + '.part.exr', path)
    bpy.data.images.remove(im)


def render(update=None, every=12):
    """Pictures --first to --last. update(seconds, sky) moves the black hole (sky.up, sky.turn, sky.lean) or things in the scene.
    The camera must stand still. Its light changes slowly, so Blender draws the ground and the subject only once in `every`
    pictures and blends in between. The black hole itself is new in every picture. That makes a shot about ten times faster.
    Set every=1 when something in front moves fast. Finished pictures are skipped, so a stopped render goes on where it was."""
    out = os.path.abspath(shot.OPT.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    S, r = shot.S, shot.S.render
    r.film_transparent = True
    first, last, fps = shot.OPT.first, shot.OPT.last, r.fps
    bpy.context.view_layer.update()                                       # otherwise a continued render does not know where the camera is

    def front(k):
        path = f'{out}_front{k:04d}.exr'
        if not os.path.exists(path):
            if update:
                update(k / fps, _sky)
            _sky.move(); bpy.context.view_layer.update()
            im = r.image_settings
            im.file_format, im.color_mode, im.color_depth, im.exr_codec = 'OPEN_EXR', 'RGBA', '16', 'ZIP'
            t = time.time()
            r.filepath = path[:-4] + '.part.exr'
            bpy.ops.render.render(write_still=True)
            os.replace(path[:-4] + '.part.exr', path)
            print(f'Ground and subject for picture {k} done in {time.time() - t:.0f} s', flush=True)
        return _read(path)

    kept = {}
    for f in range(first, last + 1):
        path = f'{out}_{f:04d}.exr'
        if os.path.exists(path):
            continue
        a = f // every * every
        b = a + every if f > a else a
        for k in (a, b):
            if k not in kept:
                kept[k] = front(k)
        for k in [k for k in kept if k < a]:
            del kept[k]
        t = (f - a) / every
        near = kept[a] * (1 - t) + kept[b] * t
        if update:
            update(f / fps, _sky)
        back = _background(r.resolution_x, r.resolution_y, f / fps)
        _write(path, near[..., :3] + back * (1 - np.clip(near[..., 3:4], 0, 1)))
        print(f'Picture {f} done', flush=True)
