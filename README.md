# Grimlore Engine

Write a story in one text file. Get a finished 3D animated film: voices, acting, faces, cameras, light, sound and captions. Made for horror, suspense and folk tales.

[![Opening of a film made with Grimlore](docs/media/kuan.webp)](docs/media/kuan_opening.mp4)

**Sample videos**

- [Opening of "Kuan", with voices](docs/media/kuan_opening.mp4), 48 seconds
- [The whole first episode of "Kuan" on YouTube](https://youtu.be/0WMArx5xp4o), 8 minutes
- ["Dastak" at level high](docs/media/dastak_high.mp4), 40 seconds, before its voices are recorded. [Its complete source](episodes/dastak.grim) is 51 lines of text

## What you write, what you get

```
== room night An old woman teaches a child the one rule of this house.
@ dadi bed.a worry look=door
@ chhotu bed.b calm look=dadi
[two chhotu dadi push]
DADI (low, controlled): रात को दस्तक हो, तो गिनना। | Raat ko dastak ho, toh ginna.
```

A place, who sits where and feels what, a shot, a line. Everything you leave out, the engine decides: steps, breathing, looks, lips, camera positions that see the face, sounds, and the shots in between. Any language works.

[![Dastak](docs/media/dastak.webp)](docs/media/dastak_high.mp4)

## Three levels, one story file

![The same shots at low, medium and high](docs/media/levels.jpg)

| Level | Computer | Picture | One minute of film |
|---|---|---|---|
| low | any, even without a graphics card | 1280x720 | about 1 minute with a graphics card, about 17 minutes on the processor alone |
| medium | graphics card with 2 GB or more | 1920x1080, soft shadows | about 1.5 minutes |
| high | graphics card with 6 GB or more, plus Blender and raea | 1920x1080, full light, fog and faces | 4 to 5 minutes |

Times are from an RTX 5060. The engine picks the best level your computer can do.

## What you need

| | Program | For |
|---|---|---|
| Must | [Python](https://www.python.org/downloads/) 3.10 to 3.13 | runs the engine |
| Must | [ffmpeg](https://ffmpeg.org/download.html) | joins picture and sound |
| Must | Chrome, Edge, Brave or Chromium | draws levels low and medium |
| Must | 8 GB memory (16 GB for level high), 6 GB free disk | |
| For voices | a free [Gemini API key](https://aistudio.google.com/apikey) | about 10 recordings a day are free, enough for one episode |
| For the best picture | [Blender](https://www.blender.org/download/) 5.0 or newer, free | full bodies, faces and cloth |
| For the best picture | [raea](https://raea.io), free for making films | final light and film look |
| For new people | [MPFB](https://static.makehumancommunity.org/mpfb.html), a free Blender add-on | builds a new face and body |

Tested on Windows 11. macOS and Linux should work for low and medium; they are not tested yet.

## Start

```
git clone --depth 1 https://github.com/oggynjack/grimlore-engine
cd grimlore-engine
python setup.py
cd engine
python grimlore.py make ../episodes/dastak.grim --silent
```

That is your first film, with captions and sounds and without a key. `setup.py` tells you what is missing. The next steps, voices, level high and your own story, are in the **[guide](docs/GUIDE.md)**.

## Let your AI agent do it

Open this folder in any AI agent that can run commands and say:

> Read skills/grimlore/SKILL.md and follow it. Make an 8 minute suspense episode about a lighthouse that answers. Show me the story before you record, and the picture sheet before you render.

The skill covers everything from the story to the finished film. To use it in every project, copy `skills/grimlore` into your agent's skills folder.

## What is inside

![Eight people](docs/media/people.jpg)
![Places at different times of day](docs/media/places.jpg)

8 people, 6 places at day, dawn, dusk and night, more than 30 things to hold or put in a room, 12 faces, 15 kinds of shots. You can add your own people, places and things.

| Read | For |
|---|---|
| [docs/GUIDE.md](docs/GUIDE.md) | install, first film, voices, problems |
| [docs/STORY.md](docs/STORY.md) | writing a story people cannot leave |
| [docs/FORMAT.md](docs/FORMAT.md) | every word of the story file |
| [docs/ENGINE.md](docs/ENGINE.md) | how the engine works, new people, places and things |
| [skills/grimlore/SKILL.md](skills/grimlore/SKILL.md) | the skill for AI agents |

## Better videos

1. Decide the rule of the story first: one impossible thing that touches something everybody has.
2. Keep lines at 3 to 8 words and leave silence after a blow.
3. Look at the picture sheet before you render. A covered face costs seconds there and minutes later.
4. Give a new series new faces and new voices.
5. Work at level low. Render the last version at level high.

## Terms

Copyright 2026 [0Code](https://0code.uk). Free to use, change and share. Your films are yours, also when you earn with them. You may not use the engine to offer a product that competes with it. The files that run inside Blender are under the GPL. Details: [LICENSE.md](LICENSE.md) and [LICENSES](LICENSES/README.md).
