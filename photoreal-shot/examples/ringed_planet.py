"""Example: a giant planet with rings, and a black hole rising behind it. Needs no downloads.

  blender -b --factory-startup -P examples/ringed_planet.py -- --width 1920 --samples 1 --out renders/planet
  blender -b --factory-startup -P scripts/finish.py -- renders/planet --exposure .35 --glow .1 --look None
Add --last 167 to the first line for a seven second shot in which the black hole rises.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import shot as s, space

s.start(seed=4)
hole = space.BlackHole(wide=46, tilt=6, heat=4500, bright=6.5)
space.sky(hole, turn=16, up=12, lean=-14, light=2.2)
space.planet(turn=-19, up=-7, wide=50, tilt=9, roll=-17)
s.camera(at=(0, 0, 0), look=(0, 10, 0), lens=26, fstop=11)


def move(seconds, sky):
    sky.turn, sky.up = 2.5 + 2 * seconds, 9.4 + .4 * seconds            # we fly on, so the black hole comes out from behind the planet


if s.OPT.last:
    space.render(move, every=168)
else:
    space.render()
