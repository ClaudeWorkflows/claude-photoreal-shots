<p align="center">
  <a href="https://www.youtube.com/@claudeworkflows"><img src="images/hero.png" alt="One sentence in, one photoreal shot out. A free skill for Claude by claudeworkflows." width="100%"></a>
</p>

<p align="center">
  <a href="https://github.com/ClaudeWorkflows/claude-photoreal-shots/raw/main/photoreal-shot.zip"><img src="images/button-download.png" alt="Download the skill" height="52"></a>
  &nbsp;
  <a href="https://youtu.be/kpFBYwBBWuc"><img src="images/button-youtube.png" alt="Watch on YouTube" height="52"></a>
</p>

<h1 align="center">Photoreal 3D shots, made by Claude</h1>

<p align="center">
Write one sentence. Claude plans the scene, collects real light and finished models,<br>
builds it in Blender, and keeps fixing the picture until it stops looking like 3D.
</p>

<p align="center">
  <a href="#what-you-can-make">Demos</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#set-it-up-once">Setup</a> ·
  <a href="#make-your-first-picture">First picture</a> ·
  <a href="PROMPTS.md">All prompts</a> ·
  <a href="https://www.youtube.com/@claudeworkflows">YouTube channel</a>
</p>

## What you can make

**A 28 second film: a pirate ship in a storm.** Turn the sound on.

https://github.com/user-attachments/assets/da0eab41-27a5-417a-b592-bbc2b27d844a

**[▶ Watch the full video: how I made this film, step by step](https://youtu.be/kpFBYwBBWuc)**

<table>
  <tr>
    <td width="33%"><a href="images/gallery/ship-front.jpg"><img src="images/gallery/ship-front.jpg" alt="Over the wave" width="100%"></a></td>
    <td width="33%"><a href="images/gallery/ship-splash.jpg"><img src="images/gallery/ship-splash.jpg" alt="The big splash" width="100%"></a></td>
    <td width="33%"><a href="images/gallery/ship-behind.jpg"><img src="images/gallery/ship-behind.jpg" alt="From behind" width="100%"></a></td>
  </tr>
  <tr>
    <td align="center"><b>Over the wave</b></td>
    <td align="center"><b>The big splash</b></td>
    <td align="center"><b>From behind</b></td>
  </tr>
  <tr>
    <td width="33%"><a href="images/gallery/ship-side.jpg"><img src="images/gallery/ship-side.jpg" alt="Through the water" width="100%"></a></td>
    <td width="33%"><a href="images/gallery/ship-lightning.jpg"><img src="images/gallery/ship-lightning.jpg" alt="Lightning" width="100%"></a></td>
    <td width="33%"><a href="images/gallery/ship-flag.jpg"><img src="images/gallery/ship-flag.jpg" alt="The flag" width="100%"></a></td>
  </tr>
  <tr>
    <td align="center"><b>Through the water</b></td>
    <td align="center"><b>Lightning</b></td>
    <td align="center"><b>The flag</b></td>
  </tr>
</table>

**New: space.** The skill can now make a black hole that bends the light around it, small moons and a camera that is bolted on.

<table>
  <tr>
    <td colspan="2"><a href="images/gallery/moon-lighthouse.jpg"><img src="images/gallery/moon-lighthouse.jpg" alt="A lighthouse on a small moon, with a black hole rising behind it" width="100%"></a></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><b>A lighthouse on a small moon, with a black hole rising behind it</b></td>
  </tr>
  <tr>
    <td width="50%"><a href="images/gallery/station-mast.jpg"><img src="images/gallery/station-mast.jpg" alt="On the mast of a space station" width="100%"></a></td>
    <td width="50%"><a href="images/gallery/station-panels.jpg"><img src="images/gallery/station-panels.jpg" alt="Beside the solar panels" width="100%"></a></td>
  </tr>
  <tr>
    <td align="center"><b>On the mast</b></td>
    <td align="center"><b>Beside the solar panels</b></td>
  </tr>
</table>

<sub>The two lower pictures are from my short film Still Falling. Space station 3D model: NASA.</sub>

**Single pictures**

<table>
  <tr>
    <td width="50%"><a href="images/gallery/lantern.jpg"><img src="images/gallery/lantern.jpg" alt="An old lantern in a misty forest" width="100%"></a></td>
    <td width="50%"><a href="images/gallery/hypercar.jpg"><img src="images/gallery/hypercar.jpg" alt="A red hypercar in a rainy square" width="100%"></a></td>
  </tr>
  <tr>
    <td align="center"><b>An old lantern in a misty forest</b></td>
    <td align="center"><b>A red hypercar in a rainy square</b></td>
  </tr>
  <tr>
    <td width="50%"><a href="images/gallery/katana.jpg"><img src="images/gallery/katana.jpg" alt="A katana in a windy field" width="100%"></a></td>
    <td width="50%"><a href="images/gallery/mountains.jpg"><img src="images/gallery/mountains.jpg" alt="Himalaya at golden hour" width="100%"></a></td>
  </tr>
  <tr>
    <td align="center"><b>A katana in a windy field</b></td>
    <td align="center"><b>Himalaya at golden hour</b></td>
  </tr>
</table>

The lantern and the lighthouse came out of this skill. The films and the other pictures were made with the same steps before I turned them into a skill.

## How it works

<p align="center"><img src="images/how-it-works.png" alt="One sentence, a small plan, real ingredients, what looks fake, the finished picture" width="100%"></p>

Claude stops and waits for your yes after the plan, and again before any long render.

**The step that makes the difference:** after every picture, Claude opens its own work at full size, writes down the three things that look most fake, and fixes the worst one first.

<p align="center"><img src="images/before-after.png" alt="The first try and the picture after its own review" width="100%"></p>

## Set it up once

You need a paid Claude plan, a Mac or PC, and about 5 GB of free disk space.

**1. Install Blender**<br>
It is free: [blender.org/download](https://www.blender.org/download/). Version 4.2 or newer.

**2. Download the skill**<br>
[Download photoreal-shot.zip](https://github.com/ClaudeWorkflows/claude-photoreal-shots/raw/main/photoreal-shot.zip) and unzip it into an empty folder.

**3. Give it to Claude Code**<br>
Open that folder in Claude Code on your own computer, because Claude has to reach your Blender. Then write:

```
Install the skill in the photoreal-shot folder for me, and check what my computer still needs.
```

## Make your first picture

Pick **Claude Opus 5.6**, start a new chat, and write:

```
Use the photoreal-shot skill. Make me an old lantern, glowing on a tree stump in a misty forest.
```

Or take it to space:

```
Use the photoreal-shot skill. Make me a lighthouse on a small moon, with a black hole rising behind it.
```

Then change the sentence to your own idea. Every other prompt is in **[PROMPTS.md](PROMPTS.md)**.

## Get a better result

| Do this | Why |
|---|---|
| Start with a place, an object and some weather | Mist, rain and distance hide small mistakes |
| Avoid faces and famous cars at first | People see one wrong curve in them immediately |
| Say what you feel, in normal words | "The ship and the waves don't match" is enough for Claude to go and measure it |
| Get one still right before anything moves | A picture that looks fake won't look real when it moves |
| Take things out | Removing a stiff detail beats repairing it |

<details>
<summary><b>Questions people ask</b></summary>
<br>

**How long does a picture take?** Small test pictures usually take a minute or two on a laptop with a graphics chip. The final one takes longer, and Claude tells you the time first.

**Can it make videos?** Yes. It tests four small seconds first, then renders the long version while you sleep.

**Where do the models come from?** From [Poly Haven](https://polyhaven.com), where everything is free for any use. The black hole is calculated, so there is nothing to download for it. You can bring your own models and photos too.

**Do I have to know Blender?** No. Claude runs it in the background.

</details>

## Made by Claude Workflows

New Claude workflows every week, shown step by step. If this skill helped you, subscribe and star this page so more people find it.

<p>
  <a href="https://www.youtube.com/@claudeworkflows?sub_confirmation=1"><b>▶ Subscribe to Claude Workflows on YouTube</b></a>
</p>

Made a picture with it? Tell me about it in the comments there. I'd love to see it.

<sub>Free to use, change and share under the <a href="LICENSE">MIT License</a>. Car model: <a href="https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept">Car Concept</a> by Eric Chadwick, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Storm photo: Daniel Lerman on Unsplash. Other models and light: Poly Haven.</sub>
