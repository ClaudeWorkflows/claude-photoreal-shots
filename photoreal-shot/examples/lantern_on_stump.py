"""Example: an old wooden lantern glowing on a tree stump in a misty forest.

  python3 scripts/assets.py get hdris misty_pines --res 8k --to assets
  python3 scripts/assets.py get textures forrest_ground_01 --to assets
  python3 scripts/assets.py get models <id> --to assets      for wooden_lantern_01 tree_stump_01 fern_02
                                                             shrub_sorrel_01 dry_branches_medium_01
  ASSETS=assets blender -b --factory-startup -P examples/lantern_on_stump.py -- --width 1920 --samples 96 --out renders/lantern
  blender -b --factory-startup -P scripts/finish.py -- renders/lantern --exposure .7 --glow .12 --saturation 1.1 --warm -.12
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import shot as s
A = os.environ.get('ASSETS', 'assets') + '/'
model = lambda name, **k: s.load(f'{A}{name}/{name}.gltf', **k)

s.start(seed=4)
s.light_from_photo(A + 'misty_pines/misty_pines_8k.hdr', turn=120, strength=.3)
# our own ground stops after 9 metres, where the forest floor in the photo takes over
s.ground(A + 'forrest_ground_01', size=9, near=8.9, metres=1.8, relief=.07, hills=.25)

# the subject: one stump, one lantern, one candle that is bright while the wood around it is only warm
X, Y, CX = 0, 2.3, .35
s.place(model('tree_stump_01'), X, Y, turn=30, sink=.06, solid=True)
z, _ = s.height_at(X, Y)
lantern = s.place(model('wooden_lantern_01'), X, Y, turn=80, sink=.012)     # one window faces the lens
s.thin_glass(lantern, dirt=.02)
s.candle((X, Y, z + .012), height=.1, watts=80, bright=120)

# the forest floor: big leaves first, then small flowers, then a few fallen branches
clear = [(X, Y, .75), (CX, 0, .55)]
s.scatter([model('fern_02', parts=['_' + k]) for k in 'abcd'], 460, (-7, 7, 1, 9), clear + [(.2, 1.15, .55)], size=(.55, 1.25), thin=.5, lean=8)
s.scatter([model('shrub_sorrel_01', parts=['_' + k]) for k in 'abcde'], 2600, (-3.5, 3.5, .5, 6.5), [(CX, 0, .4), (X, Y, .16)], size=(1.2, 2.8), thin=.6, seed=5)
s.scatter([model('dry_branches_medium_01', parts=['_' + k]) for k in 'abc'], 26, (-4, 4, 1.2, 8), clear, size=(.5, 1), seed=7, follow=1, lean=3)

s.camera(at=(CX, 0, z + .2), look=(.1, Y, z + .14), lens=52, fstop=2.8, focus=(X, Y - .12, z + .2))
s.air(clear=26, low=.5, low_height=1)
s.render()
