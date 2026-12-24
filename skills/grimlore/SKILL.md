---
name: grimlore
description: Use when someone wants a 3D animated story film made from text, such as a horror, ghost, suspense, thriller, folk tale or village story, a Hindi or other language story video for YouTube, a remake of a classic tale, the next episode or season of such a series, or when a grimlore command stopped or an episode looks or sounds wrong.
---

# Grimlore Engine

You write one text file. The engine casts it, records the voices, stages the people, places the cameras, lights, renders and mixes. An 8 minute episode costs you one story, two or three short commands and a look at five contact sheets. The computer does the hours.

## Find the engine

The folder that holds `engine/grimlore.py`. If this file sits in `<folder>/skills/grimlore/`, that is it. Otherwise read `engine_path.txt` next to this file. Not there? `git clone --depth 1 https://github.com/oggynjack/grimlore-engine`, run `python setup.py` in it once, and write its path into `engine_path.txt`. Run everything from `<folder>/engine`.

## The six steps

| # | Do | Command |
|---|---|---|
| 1 | Check the computer. `MISSING` lines say what to do; ask the person before you install a program | `python grimlore.py doctor` |
| 2 | Write the story: read `docs/STORY.md`, then the season file in `episodes/` if one exists | |
| 3 | Write the episode: read `docs/FORMAT.md`; start with | `python grimlore.py new ../episodes/<name>.grim` |
| 4 | Fix every reported line, and every `STORY:` line | `python grimlore.py check <file>` |
| 5 | Record and look. Open the sheets it names, once | `python grimlore.py voice <file>` and `python grimlore.py look <file>` |
| 6 | Render in the background; `doctor` says which level this computer gets. High takes 30 to 60 minutes: run it when nobody needs the graphics card | `python grimlore.py make <file>` (high: add `--wait`) |

No speech key yet, or only a test? `look` and `make` with `--silent` give the film with captions and sounds and no voices. Its files are kept apart from the real ones.

`--level low`, `medium` or `high` forces a level. The staging is shared, so an episode checked at low looks the same at high, only finer.

Stopped at any point? The same command continues. Only what changed is recorded, drawn or rendered again.

**Faces.** Episodes of one series keep their people. A new story or a new series gets new faces for its main people, or the audience believes it sees the old story again: make them as `docs/ENGINE.md` says under "New person" (needs Blender), or, where that is not possible, choose models the last series did not use and change clothes with `tint=`. Keep a line in the season file that says which models are taken.

Show the person the story in a few lines after step 4, and one sheet after step 5, before the long render.

## Keep it cheap

- Read `docs/STORY.md`, `docs/FORMAT.md` and the season file. That is all the reading a new episode needs. `python grimlore.py words` prints every allowed word. The engine's code stays closed unless you were asked to change the engine.
- Write the whole episode in one go, then `check`. Direct only the shots that carry the story (4 to 6 a scene); the engine covers the rest.
- Look at full sheets once. After a fix, draw only those shots: `look <file> 41 42`, and open `pick1.jpg`.
- Long commands run in the background. Their last line says what happened: `VOICE OK`, `LOOK OK`, `FILM OK`, or the reason it stopped. No need to poll.

## What to check on the sheets

1. Every face the shot is about can be seen, not covered by a shoulder or a cloth.
2. The person who speaks is in the scene, at the place the story says.
3. Two shots in a row are not the same picture.
4. Shots named in the `CAMERA is blocked` line: use another shot word, `flip`, or move the person.

## When something stops

| It says | Do |
|---|---|
| `free speech quota for today is used up` | 10 takes a day are free (a take is up to 16 lines of two people). Run `voice` again after the time it names |
| `GEMINI_API_KEY is not set` | The person makes a free key at aistudio.google.com and sets the variable. Never ask for the key in the chat and never print it. Until then use `--silent` |
| `graphics card is busy` | Another program uses it. `--wait`, or later. Ask before `--force-gpu` |
| `CHECK by ear` with line numbers | `voice <file> --again <line numbers>` |
| `the renderer stopped` | Read the last lines of the log it names. Run the command once more. Same stop twice: report it |
| A line feels wrong | Change the style in brackets, or the words. Only that line is recorded again |

## Report

The film file, its length, how many shots, what you saw on the sheets, and "I cannot hear it as you do, please listen to the voices". Publishing is the person's step.

New place, person or prop: `docs/ENGINE.md`.
