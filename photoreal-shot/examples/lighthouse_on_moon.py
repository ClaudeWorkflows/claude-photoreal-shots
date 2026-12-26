"""Example: a lighthouse on a small moon, with a black hole rising behind it.

  python3 scripts/assets.py get textures <id> --to assets     for moon_dusted_03 whitewashed_brick rusty_painted_metal
  python3 scripts/assets.py get models <id> --to assets       for moon_rock_01 moon_rock_03 moon_rock_05 moon_rock_07
  ASSETS=assets blender -b --factory-startup -P examples/lighthouse_on_moon.py -- --width 1920 --samples 96 --out renders/moon
  blender -b --factory-startup -P scripts/finish.py -- renders/moon --exposure .2 --glow .1 --look None
Add --last 167 to the first line for a seven second shot in which the black hole rises.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import bpy
import shot as s, space
A = os.environ.get('ASSETS', 'assets') + '/'

s.start(seed=4)
space.moon(A + 'moon_dusted_03', radius=150, metres=4, relief=.22, hills=.35, craters=26, seed=11)
hole = space.BlackHole(wide=50, tilt=6)
space.sky(hole, turn=17, up=11, lean=-14, light=110)
# a far cold star behind the camera: without it everything that faces us stays black
far = bpy.data.lights.new('far star', 'SUN'); far.energy, far.color, far.angle = .85, (.62, .76, 1), .01
far = bpy.data.objects.new('far star', far); s.S.collection.objects.link(far); far.rotation_euler = (math.radians(66), 0, math.radians(-38))

# ---- the lighthouse: 11 metres tall, a round tower from its outline, old bricks, a rusty iron lamp room
X, Y = -5.2, 21
z = s.height_at(X, Y)[0] - .15
brick = s.surface(A + 'whitewashed_brick', metres=2.2, on='UV', bump=1.3)
red = s.surface(A + 'whitewashed_brick', metres=2.2, on='UV', bump=1.3, tint=(.42, .045, .03))
iron = s.surface(A + 'rusty_painted_metal', metres=1.4, on='UV', tint=(.32, .34, .36))
stone = s.surface(A + 'whitewashed_brick', metres=2.8, on='UV', dark=.42, bump=1.6)
dark = s.material('dark', (.012, .012, .014), .5)
at = (X, Y, z)
R = lambda h: 1.62 - .058 * h - .012 * math.sin(h)                    # the wall leans in towards the top
wall = lambda a, b, m: space.turned([(R(a + (b - a) * i / 12), a + (b - a) * i / 12) for i in range(13)], m, at=at)
space.turned([(0, -1), (2.5, -1), (2.5, .28), (2.42, .34), (2.15, .34), (2.15, .62), (2.08, .68), (0, .68)], stone, at=at)
wall(.6, 3.1, brick); wall(3.1, 5.3, red); wall(5.3, 7.6, brick)
space.turned([(1.1, 7.45), (1.35, 7.6), (1.78, 7.78), (1.8, 7.9), (0, 7.9)], iron, at=at)                                        # balcony
space.turned([(.98, 7.9), (.98, 8.45), (1.03, 8.47), (1.03, 8.53), (.9, 8.55)], iron, at=at)                                     # lamp room, wall
space.turned([(.9, 9.75), (1.16, 9.77), (1.2, 9.85), (1.0, 10.1), (.7, 10.38), (.32, 10.56), (.13, 10.6), (.13, 10.72)], iron, at=at)  # roof
space.turned([(.001, 11.0), (.1, 10.97), (.15, 10.86), (.1, 10.75), (.001, 10.72)], iron, at=at)
space.turned([(.018, 10.95), (.014, 11.7)], iron, sides=12, at=at)


def bar(a, b, r=.018, m=iron):
    """A thin round bar between two points of the lighthouse."""
    a, b = (s.Vector(at) + s.Vector(k) for k in (a, b))
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (b - a).to_track_quat('Z', 'Y'); o.data.materials.append(m)
    return o


ring = lambda r, h, i, n: (r * math.cos(6.28319 * i / n), r * math.sin(6.28319 * i / n), h)
for i in range(20):
    bar(ring(1.72, 7.9, i, 20), ring(1.72, 8.82, i, 20), .014)
for h, r in ((8.82, .022), (8.5, .012), (8.2, .012)):
    for i in range(60):
        bar(ring(1.72, h, i, 60), ring(1.72, h, i + 1, 60), r)
for i in range(10):
    bar(ring(.95, 8.5, i, 10), ring(.95, 9.8, i, 10), .026)
glass = bpy.data.materials.new('glass'); glass.use_nodes = True
pane = space.turned([(.93, 8.52), (.93, 9.78)], glass, sides=10, at=at)
s.thin_glass(pane, dirt=.05)

# the lamp itself: a big old lens around a bright bulb, and its light on the balcony and the ground
bulb = space.turned([(.12, 8.6), (.3, 8.75), (.36, 9.1), (.3, 9.45), (.12, 9.6)], s.material('lamp', (1, .62, .3), glow=22), sides=32, at=at)
bulb.visible_shadow = False
s.lamp((X, Y, z + 9.1), 1500, size=.3, colour=(1, .62, .32))

# a door and small windows, cut into the side we see
toward = math.atan2(-Y, -X)
for h, w, t, turn, m in ((1.55, .42, .9, .32, dark), (3.95, .16, .3, -.1, s.material('window', (1, .52, .2), glow=5)), (6.3, .15, .27, .25, dark)):
    a = toward + turn
    for grow, mat, out in ((1.32, stone, .0), (1., m, .035)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(X + (R(h) + out - .03) * math.cos(a), Y + (R(h) + out - .03) * math.sin(a), z + h))
        o = bpy.context.object; o.scale = (.16, w * 2 * grow, t * 2 * (1 + (grow - 1) * .5)); o.rotation_euler = (0, 0, a); o.data.materials.append(mat)
        b = o.modifiers.new('soft', 'BEVEL'); b.width = .02

# stones, from pebbles to boulders (the models are 7 to 21 cm wide, size multiplies that)
rocks = [s.load(f'{A}moon_rock_0{k}/moon_rock_0{k}.gltf', parts=['LOD0']) for k in (1, 3, 5, 7)]
clear = [(X, Y, 3.4), (0, 0, 1.4), (.6, 6, 2.2)]
s.scatter(rocks, 1500, (-14, 14, 1.4, 26), clear, size=(.3, 2.2), thin=.7, seed=5, sink=.02, follow=.6, lean=40)
s.scatter(rocks, 90, (-22, 22, 5, 44), clear, size=(2.5, 8), thin=.8, seed=21, sink=.16, lean=30)

s.camera(at=(0, 0, s.height_at(0, 0)[0] + 1.15), look=(.6, 21, 3.7), lens=28, fstop=11, focus=(X, Y, z + 4))


def move(seconds, sky):
    sky.up = -6.5 + 2.4 * seconds                                          # the camera is bolted to the ground, only the sky moves


if s.OPT.last:
    space.render(move, every=6)
else:
    space.render()
