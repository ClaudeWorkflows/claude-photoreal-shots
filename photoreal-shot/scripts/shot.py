"""Building blocks for a photoreal still or shot in Blender (4.2 or newer, Cycles).

A scene file imports this, places real ingredients and calls render(). Run it with
  blender -b --factory-startup -P my_scene.py -- --width 640 --samples 32 --out renders/test
Units are metres. +Y is straight ahead, +X is right, +Z is up, and the ground is at 0.
"""
import argparse, json, math, os, sys, time
import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector
from mathutils.bvhtree import BVHTree

S = None            # the scene
OPT = None          # command line options
rng = np.random.default_rng(1)
_ground = []        # objects that things stand on
_haze = None


# ---------------------------------------------------------------- start and render settings
def start(seed=1, aspect=16 / 9):
    """Empty scene with sensible film settings. Reads --width --samples --out --frame --threads."""
    global S, OPT, rng
    p = argparse.ArgumentParser()
    p.add_argument('--width', type=int, default=640)
    p.add_argument('--samples', type=int, default=32)
    p.add_argument('--out', default='renders/test')
    p.add_argument('--first', type=int, default=0)
    p.add_argument('--last', type=int, default=0)
    p.add_argument('--threads', type=int, default=0)
    p.add_argument('--cpu', action='store_true')
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    OPT = p.parse_args(args)
    rng = np.random.default_rng(seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S = bpy.context.scene
    r = S.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = OPT.width, round(OPT.width / aspect / 2) * 2
    r.fps = 24
    if OPT.threads:
        r.threads_mode, r.threads = 'FIXED', OPT.threads
    c = S.cycles
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = OPT.samples, True, .01
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.denoising_input_passes, c.denoising_prefilter = 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    c.max_bounces, c.transparent_max_bounces, c.sample_clamp_indirect = 8, 32, 6
    c.caustics_reflective = c.caustics_refractive = False
    r.film_transparent = False
    c.device = 'CPU' if OPT.cpu else _gpu()
    print('Rendering on', c.device)
    return S


def _gpu():
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'METAL', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            prefs.get_devices()
            found = [d for d in prefs.devices if d.type == kind]
            if found:
                for d in prefs.devices:
                    d.use = d.type == kind
                return 'GPU'
    except (KeyError, AttributeError):
        pass
    return 'CPU'


# ---------------------------------------------------------------- light
def light_from_photo(path, turn=0., strength=1., warmth=0.):
    """One all-round photo lights everything and is the background. turn: degrees the photo is turned to the right."""
    w = bpy.data.worlds.new('sky')
    S.world = w
    w.use_nodes = True
    n, l = w.node_tree.nodes, w.node_tree.links
    tex = n.new('ShaderNodeTexEnvironment')
    tex.image = bpy.data.images.load(os.path.abspath(path))
    place, co = n.new('ShaderNodeMapping'), n.new('ShaderNodeTexCoord')
    place.inputs['Rotation'].default_value[2] = math.radians(turn)
    bg = n['Background'] if 'Background' in n else n.new('ShaderNodeBackground')
    out = next((x for x in n if x.type == 'OUTPUT_WORLD'), None) or n.new('ShaderNodeOutputWorld')
    l.new(co.outputs['Generated'], place.inputs[0])
    l.new(place.outputs[0], tex.inputs[0])
    l.new(tex.outputs[0], bg.inputs[0])
    l.new(bg.outputs[0], out.inputs[0])
    bg.inputs[1].default_value = strength
    if warmth:
        tint = n.new('ShaderNodeMix'); tint.data_type, tint.blend_type = 'RGBA', 'MULTIPLY'
        tint.inputs[0].default_value = 1
        tint.inputs[7].default_value = (1 + warmth, 1, 1 - warmth, 1)
        l.new(tex.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0])
    w.cycles.sampling_method = 'AUTOMATIC'
    return w


def lamp(at, watts, size=.05, colour=(1, .55, .22), hide=True):
    """A small warm light such as a flame. Keep it weak: the flame is bright, the wood around it only warm."""
    d = bpy.data.lights.new('lamp', 'POINT')
    d.energy, d.color, d.shadow_soft_size = watts, colour, size
    o = bpy.data.objects.new('lamp', d)
    o.location = at
    S.collection.objects.link(o)
    o.visible_camera = not hide
    return o


def flame(at, height=.035, watts=5., bright=60.):
    """A small visible flame with its own weak light. at: where the wick is."""
    a, n = [], 14
    prof = [(.0, 0.), (.16, .05), (.25, .18), (.27, .32), (.21, .5), (.12, .72), (.05, .88), (0., 1.)]
    for r, z in prof:
        a += [(at[0] + r * height * math.cos(6.283 * i / n), at[1] + r * height * math.sin(6.283 * i / n), at[2] + z * height) for i in range(n)]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(prof) - 1) for i in range(n)]
    me = bpy.data.meshes.new('flame'); me.from_pydata(a, [], f)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.materials.append(material('flame', (1, .42, .1), 1., 0., bright))
    o = bpy.data.objects.new('flame', me)
    S.collection.objects.link(o)
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = False      # the lamp below does the lighting, without specks
    lamp((at[0], at[1], at[2] + height * .45), watts, size=height * .3)
    return o


def candle(at, height=.09, radius=.02, watts=12., flame_height=.045, bright=60.):
    """A wax candle with a burning flame. at: where it stands."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=radius, depth=height, location=(at[0], at[1], at[2] + height / 2))
    o = bpy.context.object
    m = material('wax', (.86, .74, .55), .45)
    b = _principled(m)
    b.inputs['Subsurface Weight'].default_value, b.inputs['Subsurface Radius'].default_value = .8, (.03, .015, .006)
    o.data.materials.append(m)
    o.modifiers.new('round', 'BEVEL').width = radius * .25
    flame((at[0], at[1], at[2] + height + .004), flame_height, watts, bright)
    return o


def soft_window(at, toward, watts, size=2., colour=(1, 1, 1)):
    """A large soft light from one side, for shape. Use it only where a real window, sky gap or screen could be."""
    d = bpy.data.lights.new('window', 'AREA')
    d.energy, d.color, d.size = watts, colour, size
    o = bpy.data.objects.new('window', d)
    o.location = at
    o.rotation_euler = (Vector(toward) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    S.collection.objects.link(o)
    o.visible_camera = False
    return o


# ---------------------------------------------------------------- materials
def _principled(m):
    return next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')


def material(name, colour=(.5, .5, .5), rough=.5, metal=0., glow=0.):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = _principled(m)
    b.inputs['Base Color'].default_value = (*colour, 1)
    b.inputs['Roughness'].default_value, b.inputs['Metallic'].default_value = rough, metal
    if glow:
        b.inputs['Emission Color'].default_value = (*colour, 1)
        b.inputs['Emission Strength'].default_value = glow
    return m


def thin_glass(o, dirt=.12):
    """Window glass that lets a flame shine through. Use it on lanterns, windows and bottles that hold a light:
    ordinary render glass is slow and keeps the light inside. dirt: 0 clean to 1 almost blind."""
    done = 0
    for m in {x for q in _meshes(o) for x in q.data.materials if x and 'glass' in x.name.lower()}:
        n, l = m.node_tree.nodes, m.node_tree.links
        out = next(x for x in n if x.type == 'OUTPUT_MATERIAL')
        clear, shine, dust = n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeBsdfGlossy'), n.new('ShaderNodeBsdfTranslucent')
        edge, a, b = n.new('ShaderNodeFresnel'), n.new('ShaderNodeMixShader'), n.new('ShaderNodeMixShader')
        shine.inputs['Roughness'].default_value, dust.inputs[0].default_value = .08, (.75, .66, .52, 1)
        a.inputs[0].default_value = dirt
        l.new(clear.outputs[0], a.inputs[1]); l.new(dust.outputs[0], a.inputs[2])
        l.new(edge.outputs[0], b.inputs[0]); l.new(a.outputs[0], b.inputs[1]); l.new(shine.outputs[0], b.inputs[2])
        l.new(b.outputs[0], out.inputs[0]); done += 1
    return done


def surface(folder, metres=2., wet=0., dark=1., bump=1., tint=None, on='Object'):
    """Material from a downloaded texture folder. metres: size of one repeat. wet: 0 dry to 1 puddles in the low parts.
    tint: a colour painted over it. on: 'UV' for walls, towers and other upright things, 'Object' for ground."""
    m = bpy.data.materials.new(os.path.basename(folder))
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = _principled(m)
    co, sc = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeMapping')
    sc.inputs['Scale'].default_value = (1 / metres,) * 3
    l.new(co.outputs[on], sc.inputs[0])

    def tex(short, data):
        f = next((os.path.join(folder, x) for x in sorted(os.listdir(folder)) if x.startswith(short + '.')), None)
        if not f:
            return None
        t = n.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.abspath(f))
        if data:
            t.image.colorspace_settings.name = 'Non-Color'
        l.new(sc.outputs[0], t.inputs[0])
        return t

    col, rough, nor, height = tex('color', False), tex('rough', True), tex('normal', True), tex('height', True)
    if col:
        # large soft light and dark areas hide that the texture repeats
        noise = n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value = .55 / metres
        l.new(co.outputs['Object'], noise.inputs[0])
        rg = n.new('ShaderNodeMapRange')
        rg.inputs['To Min'].default_value, rg.inputs['To Max'].default_value = dark * (1 - .3 * wet) * .72, dark * (1 - .3 * wet) * 1.18
        mul = n.new('ShaderNodeMix'); mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'; mul.inputs[0].default_value = 1
        l.new(noise.outputs[0], rg.inputs[0]); l.new(col.outputs[0], mul.inputs[6]); l.new(rg.outputs[0], mul.inputs[7])
        last = mul.outputs[2]
        if tint:
            paint = n.new('ShaderNodeMix'); paint.data_type, paint.blend_type = 'RGBA', 'MULTIPLY'
            paint.inputs[0].default_value, paint.inputs[7].default_value = 1, (*tint, 1)
            l.new(last, paint.inputs[6]); last = paint.outputs[2]
        l.new(last, b.inputs['Base Color'])
    if rough:
        if wet and height:
            low = n.new('ShaderNodeMapRange')
            low.inputs['From Min'].default_value, low.inputs['From Max'].default_value = .2 + .5 * wet, .05 + .5 * wet
            mix = n.new('ShaderNodeMix'); mix.inputs[3].default_value = .06
            l.new(height.outputs[0], low.inputs[0]); l.new(low.outputs[0], mix.inputs[0]); l.new(rough.outputs[0], mix.inputs[2])
            l.new(mix.outputs[0], b.inputs['Roughness'])
        else:
            l.new(rough.outputs[0], b.inputs['Roughness'])
    if nor:
        nm = n.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = bump
        l.new(nor.outputs[0], nm.inputs[1]); l.new(nm.outputs[0], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- ground
def ground(folder, size=60., metres=2., relief=.05, hills=.0, wet=0., dark=1., detail=700, near=9.):
    """Real ground: the texture's height map moves the surface near the lens, soft hills shape the rest.
    relief: height of the small shapes in metres. hills: height of the large ones."""
    f = lambda k: np.sign(k) * (np.abs(k) * near + (size - near) * np.abs(k) ** 4)      # fine in the middle, coarse far away
    a = f(np.linspace(-1, 1, detail)).astype(np.float32)
    x, y = np.meshgrid(a, a, indexing='ij')
    z = np.zeros_like(x)
    img = next((os.path.join(folder, q) for q in sorted(os.listdir(folder)) if q.startswith('height.')), None)
    if img and relief:
        im = bpy.data.images.load(os.path.abspath(img)); im.colorspace_settings.name = 'Non-Color'
        w, h = im.size
        px = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(px)
        hm = px.reshape(h, w, -1)[..., 0]
        lo, hi = np.percentile(hm, [2, 98])
        hm = (hm - lo) / max(hi - lo, 1e-6)
        k = max(1, int(w / metres * 2 * near / detail / 2))                              # smooth to what the mesh can hold
        if k > 1:
            hm = np.stack([np.roll(hm, i, 0) for i in range(-k, k + 1)]).mean(0) if k < 12 else hm
            hm = np.stack([np.roll(hm, i, 1) for i in range(-k, k + 1)]).mean(0) if k < 12 else hm
        fade = np.clip(1.4 - np.hypot(x, y) / near, 0, 1)
        z += (hm[(y / metres * h).astype(int) % h, (x / metres * w).astype(int) % w] - .5) * relief * fade
    if hills:
        for i in range(7):
            s, an, ph = rng.uniform(.12, .75), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
            z += hills * .16 / (s + .2) * np.sin((x * math.cos(an) + y * math.sin(an)) * s + ph)
    n = detail
    i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel()
    me = bpy.data.meshes.new('ground')
    me.from_pydata(np.stack([x, y, z], -1).reshape(-1, 3).tolist(), [], np.stack([i, i + n, i + n + 1, i + 1], -1).tolist())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new('ground', me)
    S.collection.objects.link(o)
    me.materials.append(surface(folder, metres, wet, dark))
    _ground.append(o)
    return o


def _tree(objects):
    """Fast 'what is under this point' for ground and anything things may stand on."""
    dg = bpy.context.evaluated_depsgraph_get()
    V, F = [], []
    for o in objects:
        e = o.evaluated_get(dg); me = e.to_mesh(); base = len(V)
        V += [o.matrix_world @ v.co for v in me.vertices]
        F += [[base + k for k in p.vertices] for p in me.polygons]
        e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)


def height_at(x, y, on=None, top=200.):
    """Height and slope of the ground (or of the objects in `on`) under a point."""
    hit = _tree(_meshes(on) if on else _ground).ray_cast(Vector((x, y, top)), Vector((0, 0, -1)))
    return (hit[0].z, hit[1]) if hit[0] else (0., Vector((0, 0, 1)))


# ---------------------------------------------------------------- ready-made models
def _meshes(o):
    todo = o if isinstance(o, (list, tuple)) else [o]
    out = []
    for q in todo:
        out += [c for c in [q, *q.children_recursive] if c.type == 'MESH']
    return out


def load(path, parts=None, skip=None):
    """Bring in a ready-made model (.gltf .glb .blend .fbx .obj). Returns one empty that holds it, standing on 0 at its middle.
    parts / skip: keep or drop objects whose name contains one of these words (many plant files hold several plants)."""
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    path = os.path.abspath(path)
    if ext in ('.gltf', '.glb'):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == '.fbx':
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == '.obj':
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == '.blend':
        with bpy.data.libraries.load(path) as (a, b):
            b.objects = a.objects
        for o in b.objects:
            if o and o.name not in S.collection.all_objects:
                S.collection.objects.link(o)
    else:
        raise ValueError(f'Cannot read {ext} files')
    new = [o for o in bpy.data.objects if o not in before]
    has = lambda o, words: any(w.lower() in o.name.lower() for w in words)
    for o in list(new):
        if o.type in ('CAMERA', 'LIGHT') or (o.type == 'MESH' and ((parts and not has(o, parts)) or (skip and has(o, skip)))):
            new.remove(o); bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    lo, hi = bounds([o for o in new if o.type == 'MESH'])
    e = bpy.data.objects.new(os.path.splitext(os.path.basename(path))[0], None)
    S.collection.objects.link(e)
    e.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)
    bpy.context.view_layer.update()
    for o in new:
        if o.parent is None:
            m = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted(); o.matrix_world = m
    e.location = (0, 0, 0)
    bpy.context.view_layer.update()
    return e


def bounds(objects):
    c = [o.matrix_world @ Vector(k) for o in objects for k in o.bound_box]
    return Vector(map(min, zip(*c))), Vector(map(max, zip(*c)))


def place(o, x, y, turn=0., height=None, scale=1., sink=0., on=None, tilt=(0, 0), solid=False):
    """Stand a loaded model on the ground, or on another object with `on`. height: make it this tall in metres.
    sink: push it down so it does not float. solid: other things may stand on it."""
    lo, hi = bounds(_meshes(o))
    k = height / (hi.z - lo.z) if height else scale
    z, _ = height_at(x, y, on)
    o.scale = (k,) * 3
    o.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(turn))
    o.location = (x, y, z - sink)
    bpy.context.view_layer.update()
    if solid:
        _ground.extend(_meshes(o))
    return o


def scatter(models, count, area, keep_clear=(), size=(.8, 1.2), seed=2, lean=8., sink=.01, follow=.5, thin=0.):
    """Spread copies of models over the ground. area: (x0, x1, y0, y1). keep_clear: list of (x, y, radius).
    follow: how much they tilt with the slope. thin: 0 even, 1 gathers them in natural patches."""
    r = np.random.default_rng(seed)
    src = models if isinstance(models, (list, tuple)) else [models]
    cols = []
    for m in src:
        c = bpy.data.collections.new(m.name + '_copies')
        for q in [m, *m.children_recursive]:
            for u in list(q.users_collection):
                u.objects.unlink(q)
            c.objects.link(q)
        cols.append(c)
    tree = _tree(_ground)
    ph = r.uniform(0, 6.28, 4)
    made = tries = 0
    while made < count and tries < count * 30:
        tries += 1
        x, y = r.uniform(area[0], area[1]), r.uniform(area[2], area[3])
        if any(math.hypot(x - a, y - b) < c for a, b, c in keep_clear):
            continue
        patch = .5 + .25 * (math.sin(x * 1.3 + ph[0]) * math.cos(y * 1.1 + ph[1]) + math.sin(x * .5 + y * .7 + ph[2]))
        if r.random() < thin * (1 - patch) * 1.5:
            continue
        hit = tree.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
        if not hit[0]:
            continue
        e = bpy.data.objects.new('copy', None)
        e.instance_type, e.instance_collection = 'COLLECTION', cols[int(r.integers(len(cols)))]
        up = Vector((0, 0, 1)).lerp(hit[1], follow).normalized()
        q = up.to_track_quat('Z', 'Y')
        e.rotation_mode = 'QUATERNION'
        e.rotation_quaternion = q @ Euler((math.radians(r.normal(0, lean)), math.radians(r.normal(0, lean)), r.uniform(0, 6.283))).to_quaternion()
        e.scale = (float(r.uniform(*size)),) * 3
        e.location = hit[0] - up * sink
        S.collection.objects.link(e)
        made += 1
    print(f'Scattered {made} copies')
    return made


# ---------------------------------------------------------------- camera, air
def camera(at, look, lens=50., fstop=2.8, focus=None, roll=0.):
    """A real camera: lens in mm on a full-frame sensor. focus: point or object that is sharp (default: where it looks)."""
    d = bpy.data.cameras.new('camera')
    d.lens, d.sensor_width, d.clip_end, d.clip_start = lens, 36., 5000., .02
    o = bpy.data.objects.new('camera', d)
    S.collection.objects.link(o)
    S.camera = o
    aim(o, at, look, roll)
    if fstop:
        f = Vector(look) if focus is None else Vector(focus) if not hasattr(focus, 'matrix_world') else focus.matrix_world.translation
        d.dof.use_dof, d.dof.aperture_fstop, d.dof.aperture_blades = True, fstop, 9
        d.dof.focus_distance = (f - Vector(at)).dot((Vector(look) - Vector(at)).normalized())
    return o


def aim(cam, at, look, roll=0.):
    cam.location = at
    q = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y')
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = q @ Quaternion((0, 0, 1), math.radians(roll))


def air(clear=60., colour=None, start=0., low=0., low_height=1.5):
    """Haze that grows with distance, mixed in by finish.py. clear: metres after which about two thirds is lost in the air.
    colour: leave empty to take it from the sky photo at the horizon. low: how much thicker the mist is near the ground
    (0 none, 3 strong), and low_height: how high that layer reaches in metres."""
    global _haze
    _haze = dict(clear=clear, colour=colour, start=start, low=low, low_height=low_height)


# ---------------------------------------------------------------- render
def render(update=None):
    """Render frames --first to --last. update(seconds) moves things before each picture. Finished pictures are skipped,
    so a stopped render continues where it was. Writes <out>_0000.exr (light) and <out>_0000_air.exr (haze)."""
    out = os.path.abspath(OPT.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    im = S.render.image_settings
    im.file_format, im.color_mode, im.color_depth, im.exr_codec = 'OPEN_EXR', 'RGB', '16', 'ZIP'
    if _haze:
        with open(out + '_air.json', 'w') as f:
            json.dump(_haze | {'colour': _haze['colour'] or _horizon_colour()}, f)
    for f in range(OPT.first, OPT.last + 1):
        name = f'{out}_{f:04d}'
        if os.path.exists(name + '.exr'):
            print('Already there:', name)
            continue
        S.frame_set(f)
        if update:
            update(f / S.render.fps)
        if _haze:
            _render_air(name + '_air.exr')
        t = time.time()
        S.render.filepath = name + '.part.exr'
        bpy.ops.render.render(write_still=True)
        os.replace(name + '.part.exr', name + '.exr')
        print(f'Picture {f} done in {time.time() - t:.0f} s', flush=True)


def _horizon_colour():
    """Average light of the sky photo just above the horizon, around the direction the camera looks."""
    tex = next((x for x in S.world.node_tree.nodes if x.type == 'TEX_ENVIRONMENT'), None) if S.world and S.world.use_nodes else None
    if not tex:
        return [.5, .5, .5]
    turn = next(x for x in S.world.node_tree.nodes if x.type == 'MAPPING').inputs['Rotation'].default_value[2]
    w, h = tex.image.size
    px = np.empty(w * h * tex.image.channels, np.float32)
    tex.image.pixels.foreach_get(px)
    d = S.camera.matrix_world.to_quaternion() @ Vector((0, 0, -1))
    a = math.atan2(d.y, d.x) + turn                                     # Blender reads the photo from the direction after turning
    u = (.5 - a / (2 * math.pi)) % 1
    cols = (np.arange(int((u - .08) * w), int((u + .08) * w), 4)) % w
    band = px.reshape(h, w, -1)[int(h * .505):int(h * .55):2][:, cols, :3]
    c = np.minimum(band, np.percentile(band, 95)).mean((0, 1)) * next(x for x in S.world.node_tree.nodes if x.type == 'BACKGROUND').inputs[1].default_value
    return [float(v) for v in c]


def _render_air(path):
    """One quick extra picture: how much of each point is lost in the air. Leaves keep their cut-out shape."""
    undo = []
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        n, l = m.node_tree.nodes, m.node_tree.links
        out = next((x for x in n if x.type == 'OUTPUT_MATERIAL' and x.is_active_output), None)
        if not out:
            continue
        old = out.inputs[0].links[0].from_socket if out.inputs[0].links else None
        cam, geo, pos, amount, glow = (n.new('ShaderNode' + k) for k in ('CameraData', 'NewGeometry', 'SeparateXYZ', 'Math', 'Emission'))
        made = [cam, geo, pos, amount, glow]

        def maths(op, a, b=0.):
            q = n.new('ShaderNodeMath'); q.operation = op; made.append(q)
            for i, v in enumerate((a, b)):
                if isinstance(v, (int, float)):
                    q.inputs[i].default_value = v
                else:
                    l.new(v, q.inputs[i])
            return q.outputs[0]

        l.new(geo.outputs['Position'], pos.inputs[0])
        far = maths('DIVIDE', maths('MAXIMUM', maths('SUBTRACT', cam.outputs['View Distance'], _haze['start']), 0.), _haze['clear'])
        low = maths('ADD', maths('MULTIPLY', maths('EXPONENT', maths('DIVIDE', maths('MAXIMUM', pos.outputs[2], 0.), -_haze['low_height'])), _haze['low']), 1.)
        amount.operation = 'SUBTRACT'; amount.inputs[0].default_value = 1.
        l.new(maths('EXPONENT', maths('MULTIPLY', maths('MULTIPLY', far, low), -1.)), amount.inputs[1])
        l.new(amount.outputs[0], glow.inputs['Strength'])
        last = glow.outputs[0]
        cut = next((x.inputs['Alpha'] for x in n if x.type == 'BSDF_PRINCIPLED' and x.inputs['Alpha'].links), None)
        if cut:
            mix, clear = n.new('ShaderNodeMixShader'), n.new('ShaderNodeBsdfTransparent')
            made += [mix, clear]
            l.new(cut.links[0].from_socket, mix.inputs[0]); l.new(clear.outputs[0], mix.inputs[1]); l.new(last, mix.inputs[2])
            last = mix.outputs[0]
        l.new(last, out.inputs[0])
        undo.append((m, out, old, made))
    c, r = S.cycles, S.render
    keep = (c.samples, c.use_denoising, c.max_bounces, r.film_transparent, r.filepath)
    lights = [o for o in S.objects if o.type == 'LIGHT' and not o.hide_render]
    for o in lights:
        o.hide_render = True
    c.samples, c.use_denoising, c.max_bounces, r.film_transparent, r.filepath = 16, False, 0, True, path
    bpy.ops.render.render(write_still=True)
    c.samples, c.use_denoising, c.max_bounces, r.film_transparent, r.filepath = keep
    for o in lights:
        o.hide_render = False
    for m, out, old, made in undo:
        for q in made:
            m.node_tree.nodes.remove(q)
        if old:
            m.node_tree.links.new(old, out.inputs[0])
