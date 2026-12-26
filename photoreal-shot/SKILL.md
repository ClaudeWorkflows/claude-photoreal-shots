---
name: photoreal-shot
description: Makes a photorealistic 3D picture or short film shot in Blender from one sentence, such as "an old lantern glowing in a misty forest", "a pirate ship in a storm" or "a ringed planet drifting in front of a black hole": plan, real photo light, ready-made models, honest review of its own pictures, movement, sound. Use for any realistic 3D render, product shot, landscape, space or cinematic scene.
---
# Photoreal shot

Turn one sentence into a 3D picture, or a short shot, that looks photographed. The person writes the sentence, looks at pictures and says yes or no. You do everything else.

Four ideas carry the workflow:

1. **Start from real things.** A real all-round photo is the light and the background, a finished free model is the subject, and a scanned texture is the ground. Things modelled from nothing look fake first.
2. **One still before any movement.** A picture that does not look real will not start to look real when it moves.
3. **Look at the picture, not at the code.** Open every render at full size and name what looks fake before you change anything.
4. **Take out what does not hold up.** A stiff person or a bad detail costs more to repair than to remove.

## 1. Check the computer
Find Blender 4.2 or newer (`blender --version`, on a Mac `/Applications/Blender.app/Contents/MacOS/Blender`), the graphics chip, memory and free disk space. If Blender is missing, ask the person to install it from blender.org. Never close their programs.

## 2. Shape the idea
Write a plan that takes a minute to read: subject, place, weather, time of day, where the light comes from, the lens, and what the picture should feel like. If the idea depends on something people judge harshly (a face near the lens, hands, a famous car, a crowd, readable text), say so and offer a version that keeps the feeling without it. Use no real person's face and no brand badges.

For a film, also write a shot list of 4 to 8 shots and make one small grey picture of each from the real scene, so every camera position is possible.

## 3. Collect real ingredients
`scripts/assets.py` finds and downloads free ingredients from Poly Haven. All of them may be used for anything.

```
python3 scripts/assets.py find hdris forest mist
python3 scripts/assets.py find models lantern
python3 scripts/assets.py get hdris misty_pines --res 8k --to my-shot/assets
python3 scripts/assets.py get models wooden_lantern_01 --res 2k --to my-shot/assets
```

Pick the light first, because it decides the mood: look for a photo with one clear direction of light. Then the subject, then the ground, then three to six small things for the foreground. If the person has their own model or photo, use it, and ask about its licence. `sources.md` is written for you, keep it.

## 4. Build the scene
Write `my-shot/scene.py`. It imports `scripts/shot.py` and places real things in metres, with the camera looking along +Y. Read the function notes in `shot.py`, and start from `examples/lantern_on_stump.py`, which uses nearly all of them:

| Call | What it does |
|---|---|
| `start()` | empty scene, film settings, graphics chip if there is one |
| `light_from_photo(path, turn, strength)` | the photo is the light and the background |
| `ground(folder, size, relief, hills, wet)` | scanned ground whose bumps are real shapes |
| `load(path)`, `place(model, x, y, on=...)` | stands a model on the ground or on another model |
| `scatter(models, count, area, keep_clear, thin)` | plants, stones and leaves in natural patches |
| `lamp(at, watts)`, `flame(at)`, `candle(at)` | small warm lights |
| `thin_glass(model)` | glass that lets a flame shine through |
| `camera(at, look, lens, fstop, focus)` | a real camera with a real lens |
| `air(clear, low)` | haze that grows with distance |
| `render(update)` | pictures; with `update(seconds)` things move |

```
blender -b --factory-startup -P my-shot/scene.py -- --width 640 --samples 32 --out my-shot/renders/a
blender -b --factory-startup -P scripts/finish.py -- my-shot/renders/a
```

Start at 640 wide. Get these right in this order, because each one hides the next: direction of light, size and distance, contact with the ground, surfaces, small details.

### In space
Space scenes follow the same steps. The one difference is that there is no all-round photo to use as the light, so `scripts/space.py` makes the sky and the lamp. It needs nothing installed.

| Call | What it does |
|---|---|
| `BlackHole(wide, tilt)` | a black hole whose gravity really bends the light of the gas around it. tilt: 6 is almost from the side, the famous look |
| `sky(hole, turn, up, lean, light)` | black space, tiny stars, and the glowing gas as the lamp. A little lean looks better than a flat disc |
| `planet(turn, up, wide, tilt, roll, colours, rings)` | a giant planet with clouds, a thin bright edge of air, and rings that throw shadows. `rings=None` leaves them out |
| `moon(folder, radius)` | scanned ground on a small round world, so the horizon is close and bends away |
| `turned(profile, material)` | towers, tanks, domes and columns, from half of their outline |
| `render(update, every)` | instead of the one in `shot.py`: with a camera that stands still, only the sky is new in every picture. About ten times faster |

`examples/ringed_planet.py` shows how they fit together. Three habits make space look filmed:

- **Bolt the camera onto something.** Put it on the hull, on a wing or low on the ground, with a piece of that thing close to the lens. A camera that flies around a ship looks like a game.
- **One lamp, and it stands behind the subject.** A thin bright edge and a dark side look far more real than a planet that is lit from the front. Let a very weak cold light show the rest.
- **Keep the dark.** Space is black, stars are tiny, and there is no haze.

Look for the real thing first: NASA offers free 3D models of real spacecraft. Name NASA as the source, and never show its logo or suggest that it supports the film.

## 5. The three fakes
This step makes the difference, so do it at least four times, and more if the picture still gains from it.

1. Open the last picture at full size. Zoom into the corners, the edge of the subject and the brightest part.
2. Write down the three things that look most fake, worst first, and why. `references/fake-list.md` has the usual causes and fixes.
3. Fix only the first one, make the picture again, and put both next to each other.

If you can start helpers, ask for a second opinion with `references/crew.md`: each reviewer sees only the picture, never your reasons. Then show the person the best picture and the list of what you changed. A short answer such as "something feels off" is worth measuring, so find the number behind it.

Finish with one still at 1920 wide and 128 samples or more.

## 6. Only if it should move
Render four seconds at 640 first (`--first 0 --last 95`) and look at pictures in a row. Check jumps, flicker, things that move without weight, and anything that does not follow the ground or water under it. Compare every picture with the next one: a single large difference is a jerk. **Wait for the person's yes before a long render.**

Time one picture of each shot, the third one and not the first, and tell the person the total. Finished pictures are skipped, so a stopped render continues where it was. Ask them to plug in the charger and keep the computer awake.

## 7. Sound, only for films
Build it in layers: the place, the subject, then the hits, each on the exact picture where it is seen. Use the sound connector the person has, or ask them for files, and note the licence.

People stay when eye and ear pull together, so plan the feeling before the sounds. Draw one line for the whole film, from calm to tense and back, and let both follow it:

- **A pulse.** A heartbeat, a clock or a low drum that speeds up before the big moment and slows down after it.
- **Rise, then hold back.** The music swells just before a reveal and goes almost silent on it, so that the picture lands.
- **No jerks.** Let the sound of the next shot start half a second before the picture changes, and let shots melt into each other where the mood stays the same. Keep a hard cut for the one moment that should shock.
- **Voices win.** When someone speaks, turn the music down, never the voice up.

Deliver the best still or the video, and `sources.md`.
