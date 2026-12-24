# From nothing to a finished film

## 1. Install

1. Python 3.10 to 3.13 from [python.org](https://www.python.org/downloads/). On Windows tick "Add python.exe to PATH".
2. ffmpeg. Windows: `winget install Gyan.FFmpeg`. macOS: `brew install ffmpeg`. Linux: `apt install ffmpeg`. Close the terminal and open it again.
3. Chrome, Edge, Brave or Chromium. Most computers have one.
4. The engine:

```
git clone --depth 1 https://github.com/oggynjack/grimlore-engine
cd grimlore-engine
python setup.py
```

`setup.py` makes a private Python inside the folder and ends with a check. Every line that says `MISSING` tells you what to do.

## 2. First film, without any key

```
cd engine
python grimlore.py make ../episodes/dastak.grim --silent
```

You get `episodes/dastak_silent.mp4`: pictures, acting, captions and sounds, no voices.

## 3. Voices

The voices come from Google's Gemini speech service. The free plan gives about 10 takes a day; one take holds up to 16 lines of two people, so an 8 minute episode fits into one or two days.

1. Sign in at [aistudio.google.com](https://aistudio.google.com/apikey) and create a key.
2. Save it as the environment variable `GEMINI_API_KEY`. Windows: `setx GEMINI_API_KEY "your key"`, then open a new terminal. macOS and Linux: `export GEMINI_API_KEY="your key"` in your shell profile.
3. Record and render:

```
python grimlore.py voice ../episodes/dastak.grim
python grimlore.py make  ../episodes/dastak.grim
```

The text of your lines is sent to that service. Never write the key into an episode or `config.json`.

## 4. The best picture

Level high needs a graphics card with 6 GB or more and two free programs:

| Program | Get it | Used for |
|---|---|---|
| Blender 5.0 or newer | [blender.org/download](https://www.blender.org/download/) | full bodies, faces and cloth |
| raea | [raea.io](https://raea.io) | the final light, fog and film look |

Both are found by themselves when they are installed in their usual place. Otherwise copy `engine/config.example.json` to `engine/config.json` and write the paths there. `python grimlore.py doctor` then says `LEVEL HIGH`.

## 5. Your own story

```
python grimlore.py new   ../episodes/mine.grim
python grimlore.py check ../episodes/mine.grim
python grimlore.py voice ../episodes/mine.grim
python grimlore.py look  ../episodes/mine.grim
python grimlore.py make  ../episodes/mine.grim
```

1. Write the story first. `STORY.md` explains what keeps people watching.
2. Write the file. `FORMAT.md` has every word; `python grimlore.py words` prints them.
3. `check` finds mistakes and weak points. It is free and takes a second.
4. `voice` records only lines that are new or changed. Listen to `voice.mp3` in the `_work` folder.
5. `look` puts one small picture of every shot on a sheet. Fix shots here, not after the render.
6. `make` renders what changed. You can stop it at any time and run the same command again.

## 6. With an AI agent

Give your agent this, in any agent that can run commands:

> Read skills/grimlore/SKILL.md in this folder and follow it. Make an 8 minute suspense episode about ... . Show me the story before you record, and the picture sheet before you render.

To have the skill in every project, copy `skills/grimlore` into your agent's skills folder and write the full path of this engine into a file `engine_path.txt` next to `SKILL.md`.

## When it does not work

| You see | Do |
|---|---|
| `python` is not found | Install Python again with "Add python.exe to PATH", or use `py` in place of `python` on Windows |
| `... is not installed yet` | `python setup.py` in the main folder |
| `free speech quota for today is used up` | Finished takes are kept. Run the same command after the time it names |
| `graphics card is busy` | Close games and other renders, or add `--wait` |
| `CAMERA is blocked` | Another shot word, `flip`, or move the person; then `look` with the shot numbers |
| A face or a hand looks wrong | `look <file> <shot number>`, then change the shot or the pose |
| Level is lower than you expect | `doctor` prints the card it found and what level high still needs |
