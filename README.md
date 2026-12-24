<p align="center">
  <a href="https://www.youtube.com/@claudeworkflows"><img src="images/hero.png" alt="One sentence in, one photoreal shot out. A free skill for Claude by claudeworkflows." width="100%"></a>
</p>

<p align="center">
  <a href="https://github.com/ClaudeWorkflows/claude-photoreal-shots/raw/main/photoreal-shot.zip"><img src="images/button-download.png" alt="Download the skill" height="52"></a>
  &nbsp;
  <a href="https://www.youtube.com/@claudeworkflows"><img src="images/button-youtube.png" alt="Watch on YouTube" height="52"></a>
</p>

<h1 align="center">Photoreal 3D shots, made by Claude</h1>

<p align="center">
Write one sentence. Claude plans the scene, collects real light and finished models,<br>
builds it in Blender, and keeps fixing the picture until it stops looking like 3D.
</p>

<p align="center">
  <a href="#how-it-works">How it works</a> ·
  <a href="#set-it-up-once">Setup</a> ·
  <a href="#make-your-first-picture">First picture</a> ·
  <a href="PROMPTS.md">All prompts</a> ·
  <a href="https://www.youtube.com/@claudeworkflows">YouTube channel</a>
</p>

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

**Where do the models come from?** From [Poly Haven](https://polyhaven.com), where everything is free for any use. You can bring your own models and photos too.

**Do I have to know Blender?** No. Claude runs it in the background.

</details>

## Made by Claude Workflows

New Claude workflows every week, shown step by step. If this skill helped you, subscribe and star this page so more people find it.

<p>
  <a href="https://www.youtube.com/@claudeworkflows?sub_confirmation=1"><b>▶ Subscribe to Claude Workflows on YouTube</b></a>
</p>

Made a picture with it? Tell me about it in the comments there. I'd love to see it.

<sub>Free to use, change and share under the <a href="LICENSE">MIT License</a>.</sub>
