# Inside the engine

| File | Job |
|---|---|
| `grimlore.py` | the commands |
| `script.py` | reads the episode, all allowed words, story check |
| `voice.py` `align.py` | speech, exact line times, voice mix |
| `sound.py` `sfx/` | wind, steps, rope, door, water, low tone (recordings are CC0) |
| `plan.py` | written shots plus automatic cover = the shot list |
| `core/shot.py` | one shot: where everybody stands, how they act, and a camera that finds a clear view itself. Plain numbers, no other program |
| `core/body.py` `solid.py` `places.py` `vec.py` | bodies, things, places and the maths behind them |
| `core/out.py` `core/draw.py` `web/player.js` | a staged shot becomes a small file, a hidden browser window draws it (low, medium, and the `look` sheets) |
| `assets/` | people, places, things and skies, ready to draw. `pack.py` makes them from `lib/` |
| `shot.py` | the old staging inside Blender, only for `bake.py look`. Films of every level use `core/shot.py` |
| `stage.py` `act.py` `lips.py` `facebones.py` | bodies, walking, breathing, looking, faces, lips |
| `world.py` `sets.py` `props_*.py` | the places, their spots, cameras and things |
| `people.py` `mk.py` | builds a person: `blender -b -P mk.py -- girl` |
| `bake.py` | moving models for the renderer of level high |
| `film.py` `film/film.tsx` | joins the shots, captions, titles, final mix |

**New prop**: a function in `props_out.py` or `props_in.py` that returns one object standing at 0,0,0, one unit = one metre. See all props on one sheet: `blender -b -P propsheet.py`. Place it in `world.py`.
**New carried thing or furniture**: a function in `props_hand.py`, then `blender -b -P pack.py -- hand`. It is a word at once.
**New place, the short way**: one file `places/<name>.py` like `places/porch.py`, with the builder and its spots, cameras, lamps, close-ups (`things`) and look in one place. Then `blender -b -P world.py -- <name> day` (and `night`), `blender -b -P pack.py -- places <name>`. The script knows the place at once. All three levels draw it.
**New place, inside the engine**: builder and spots (`MARK`), wide cameras (`WIDE`), floor height, and its name in `script.py`. Rebuild: `blender -b -P world.py -- <place> <light>` for each light.
Making new people, places and things needs Blender 5.0 or newer, also for the levels low and medium. New people also need the free Blender add-on MPFB with its packs `makehuman_system_assets`, `hair01`, `faceunits01` and `visemes02`.
**New person** (Blender with MPFB and its system assets pack; about two minutes). A new series needs new faces, so expect to do this.

1. Add an entry to `CAST` in `people.py`. `like` names the person whose clothes and hair cut are used, `m` sets the body (gender 0 woman to 1 man, age .16 child, .45 adult, .92 old), `f` the face, and `skin`, `top`, `skirt`, `veil` are pictures in `tex/`:

```python
'kamla': dict(like='maa', m=dict(gender=.04, age=.44, muscle=.42, weight=.40, height=.50, proportions=.65),
   skin='skin_tara', hair='', brow='eyebrow001',
   f={'eyes/*-eye-scale-incr': .9, 'head/head-round': .45, 'nose/nose-width2-decr': .3, 'mouth/mouth-lowerlip-volume-incr': .35},
   top='teal', skirt='navy', veil='teal_f', sleeve=.85, hem=.55),
```

2. `blender -b -P mk.py -- kamla` builds the person and puts four test pictures in `episodes/_people`. Look at them, change the numbers, run it again.
3. `blender -b -P pack.py -- people kamla` makes the person ready for all levels. In a story: `cast kamla: model=kamla voice=...`.

The face words are the target names in MPFB's `targets` folder. More skin and cloth pictures come from `tex_more.py`; `tex.py` would overwrite pictures finished by hand.

Facts that cost time to learn: the renderer plays one moving skeleton per file, so every person is one file per shot. Shape keys arrive broken, so faces move by bones (`facebones.py`). Ambient occlusion spoils faces. Every shot sets its own sky. Baked files are deleted after each batch because an episode would need several GB.

Any change to the engine's staging code makes every shot count as changed, so finish engine work before a long render.
