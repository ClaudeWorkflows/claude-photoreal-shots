"""Turn the raw light of a render into a film picture: air, glow around bright parts, film colours, grain, darker corners.

  blender -b --factory-startup -P finish.py -- renders/test --exposure 0 --glow .06 --grain .02 --look "Medium High Contrast"
Reads every <name>_0000.exr that shot.py wrote and saves <name>_0000.png next to it.
"""
import argparse, glob, json, os, re, sys
import bpy
import numpy as np


def read(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = 'Linear Rec.709'
    w, h = im.size
    a = np.empty(w * h * im.channels, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h, w, -1)[..., :3].copy()
    bpy.data.images.remove(im)
    return a


def half(a):
    a = a[:a.shape[0] // 2 * 2, :a.shape[1] // 2 * 2]
    return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4


def grow(a, h, w):
    y, x = np.linspace(0, a.shape[0] - 1, h), np.linspace(0, a.shape[1] - 1, w)
    i, j = np.minimum(y.astype(int), a.shape[0] - 2), np.minimum(x.astype(int), a.shape[1] - 2)
    fy, fx = (y - i)[:, None, None].astype(np.float32), (x - j)[None, :, None].astype(np.float32)
    top, low = a[i], a[i + 1]
    return (top[:, j] * (1 - fx) + top[:, j + 1] * fx) * (1 - fy) + (low[:, j] * (1 - fx) + low[:, j + 1] * fx) * fy


def soft(a):
    for ax in (0, 1):
        p = np.concatenate([np.take(a, [0, 0], ax), a, np.take(a, [-1, -1], ax)], ax)
        n = a.shape[ax]
        a = sum(k * np.take(p, np.arange(i, i + n), ax) for i, k in enumerate((.0625, .25, .375, .25, .0625)))
    return a


def glow(a, amount):
    """Light spreads a little in every real lens, wide and weak, and only bright parts show it."""
    h, w = a.shape[:2]
    small, total, n = np.minimum(a, 30.), np.zeros_like(a), 0
    while min(small.shape[:2]) > 12 and n < 7:
        small = soft(half(small)); n += 1
        total += grow(soft(small), h, w)
    return a * (1 - amount) + total / n * amount


def main():
    p = argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('--exposure', type=float, default=0.)
    p.add_argument('--glow', type=float, default=.06)
    p.add_argument('--grain', type=float, default=.022)
    p.add_argument('--corners', type=float, default=.22)
    p.add_argument('--warm', type=float, default=0., help='above 0 warmer, below 0 cooler')
    p.add_argument('--saturation', type=float, default=1.)
    p.add_argument('--look', default='Medium High Contrast')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
    s = bpy.context.scene
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - ' + a.look if a.look != 'None' else 'None'
    s.view_settings.exposure = a.exposure
    im = s.render.image_settings
    im.file_format, im.color_mode, im.color_depth, im.compression = 'PNG', 'RGB', '8', 15
    air = json.load(open(a.name + '_air.json')) if os.path.exists(a.name + '_air.json') else None
    for path in sorted(q for q in glob.glob(glob.escape(a.name) + '_*.exr') if re.search(r'_\d{4}\.exr$', q)):
        f = read(path)
        h, w = f.shape[:2]
        if air:
            k = read(path[:-4] + '_air.exr')[..., :1]
            f = f * (1 - k) + np.array(air['colour'], np.float32) * k
        f = glow(f, a.glow)
        y = f @ np.array([.2126, .7152, .0722], np.float32)
        f = y[..., None] + (f - y[..., None]) * a.saturation
        f *= np.array([1 + a.warm * .2, 1, 1 - a.warm * .2], np.float32)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r2 = ((xx / w - .5) ** 2 + ((yy / h - .5) * h / w) ** 2) / (.25 + .25 * (h / w) ** 2)
        f *= (1 - a.corners * r2 ** 1.3)[..., None]
        r = np.random.default_rng(int(path[-8:-4]) + 7)
        g = r.normal(0, 1, (h, w, 1)).astype(np.float32) * .8 + r.normal(0, 1, (h, w, 3)).astype(np.float32) * .25
        if w > 1300:
            g = soft(g) * 1.9                                       # film grain is a little larger than one dot in a big picture
        f = np.maximum(f * (1 + g * a.grain * 1.6) + g * a.grain * .012, 0)
        o = bpy.data.images.new('out', w, h, float_buffer=True, alpha=False)
        o.colorspace_settings.name = 'Linear Rec.709'
        c = np.ones((h, w, 4), np.float32); c[..., :3] = f
        o.pixels.foreach_set(c.ravel())
        o.save_render(path[:-4] + '.png', scene=s)
        bpy.data.images.remove(o)
        print('Finished', path[:-4] + '.png')


main()
