# The episode file

Plain text, UTF-8, ends in `.grim`. One thing per line, from top to bottom in the order it happens. Times are never written: they come from the recorded voices.

```
title: PUKAAR
part: Episode 1
next: The question that pulls people to the next episode?
cast meera: model=meera voice=Leda | ten, small honest voice
cast padosan: model=maa tint=w1 voice=Sulafat | neighbour
cast well: voice=Enceladus | the well, breath more than voice

== room night In bed, two sisters whispering; the older one pretends not to be afraid.
@ badi lie.b calm look=up
@ meera lie.a worry look=badi
[two meera badi]
MEERA (whispered, worried): अगर उसने मुझे पुकारा? | Agar usne mujhe pukaara?
~ 1.2
[close badi push]
BADI vo (quiet, slow): ... | ...
* door open 1.6
! creak
@ meera > door fear speed=.6
```

| Line starts with | Meaning |
|---|---|
| `==` | new scene: place, light, then the feeling in one sentence (the actors read it) |
| `@ name` | this person changes: spot, pose, face, `look=` `do=` `to=` `at=x,y,yaw` `speed=`. Only write what changes. `>` before the spot = walks there. `off` = leaves |
| `[ ]` | a shot: shot word, whose, camera move, seconds. `flip` = from the other side, `v2` = second wide view, `slow` / `hard` |
| `NAME flags (style):` | speech: Hindi for the voice, `\|`, Roman for the caption and the lips. Both are needed |
| `~ 1.5` | silence, in seconds |
| `*` | a thing happens: `* bucket up 3`, `* door close 1.6`, `* lamp off`, `* wet on` |
| `!` | a sound: `! rope`; `! silence` stops even the wind for two seconds |
| `#` | a note, ignored |

Everything can be written without running a command; `python grimlore.py words` prints the same words.

| | |
|---|---|
| Light | `day` `dawn` `dusk` `night` |
| Spots `well` | `rim.s` `rim.se` `rim.sw` `rim.n` `rim.ne` `rim.nw` (leaning over the edge), `near.s` `near.e` `near.w` `near.n`, `path`, `far`, `crowd1` to `crowd4`, `out`, `deep` |
| Spots `room` | `bed.a` `bed.b` (sit), `lie.a` `lie.b` (lie), `floor.a` `floor.b` `floor.c`, `door`, `window`, `stove`, `mid` |
| Spots `house` (outside, at the front door) | `door`, `in`, `step`, `yard.l` `yard.r` `yard.c`, `out`, `far`, `crowd1` to `crowd4` |
| Spots `lane` | `a` `b` (face to face), `c` `d`, `mid`, `far`, `tree`, `crowd1` to `crowd4` |
| Spots `porch` (a verandah with a lantern on the post) | `a` `b` (face to face), `mid`, `far`, `door`, `sit1` `sit2` (on the platform, legs folded), `post`, `lane`, `crowd1` to `crowd4` |
| Spots `below` (an old village under the ground, one beam of light) | `a` `b`, `mid`, `far`, `under` (in the light), `cot` (sit), `housedoor`, `water`, `lamps`, `crowd1` to `crowd4` |
| Pose | `stand` `sit` `lie` `kneel` `lean` (the spot chooses one if you do not) |
| Face | `calm` `fear` `sad` `smile` `laugh` `surprise` `worry` `asleep` `cry` `empty` `anger` `numb` |
| `look=` | a name, a spot, or `camera` `well` `bucket` `down` `up` `floor` `ahead` `away` `lamp` `house` `sky` |
| Camera move | `still` `push` `pull` `left` `right` `rise` `drop` `shake` |
| `insert` of | `bucket` `rope` `door` `water` `lamp` `wheel` `sky` `floor` `window`; in `porch` also `sign` |
| Things | `* bucket up/rim/down/deep/swing/tug`, `* door open/close/ajar`, `* lamp on/off/low/flicker`, `* wet on/off` (wet footprints in the room) |
| Sounds | `step` `steps` `creak` `door` `bucket` `rope` `drip` `splash` `wind` `thud` `knock` `silence` `drone` |

- `+ chair mid 40` after a scene line puts a thing there: its name, a spot or `x,y`, and how far it is turned. It stays for the scene. `python grimlore.py words` lists every thing.
- `to=maa` turns the body towards somebody; `look=` turns only head and eyes.
- `do=none` ends what the hands do. A new spot ends it too.
- `wide`, `well`, `up` and `insert` need no name. All other shots do.
- Somebody heard but not seen (`far`, `below`, `well`) needs no `@` line.
- Any language works. The part before `|` is what the voice reads, in the language's own script; the part after it is the same line in the letters a to z, for the caption and the lips. For English write the line twice.
- `next:` and `part:` are one line of Roman text. `card:` replaces the words "Agle Episode Mein" above the last question. The title appears by itself at the first new scene after 40 seconds.
- Moving props (rope, bucket, door, steps of somebody who walks) bring their own sound; write `!` only for extra ones.

## Shot words

`wide` the place. `two` two people from the side. `mid` waist up. `close` face. `eyes` very near. `over maa meera` Meera, past Maa's shoulder. `hands` `feet` `back` `low` `top`. `insert door` a thing. `pov` what they see. `well` into the well. `up` from inside the well, somebody looking down.

Good order: `wide` once, then faces; a new picture every 3 to 6 seconds; `eyes` only for the turn; `up` and `feet` for the threat. Shots you leave out are chosen by the engine.

## Voice flags

`vo` thought or narration, lips closed. `far` from a distance. `below` from the bottom of the well. `well` the well itself. `echo` thrown back. `close` at the ear. `quiet` `loud`.

## People

Models: `meera` (girl, 10), `tara` (girl, 14), `maa` (woman), `man` (old man), `girl` (the pale girl), `oldman` (white beard and turban), `dadi` (grandmother in white), `boy` (9). `tint=w1` or `w2` recolours a villager's clothes. A voice without `model=` is not seen. A child sleeps at `lie.a` / `lie.b`, sits at `bed.a` / `bed.b` or `floor.*`; people at `rim.*` lean over the well; at `deep` somebody stands far down in it.

`do=`: `hold:roti` `give:roti` `eat:left` `hug:maa` `cover:meera` (hand on her mouth) `point:well` `pull` (the well rope) `lantern` `pot` `tie:maa` (a scarf round both wrists) `reach:meera`. `carry:candle` holds any small thing in the right hand (`candle` and `torch` give light): `lota` `cup` `doll` `photo` `letter` `key` `book` `phone` `knife` `mirror` `bell` `matchbox` `toy_horse`. Two people tied for a while: `scarf=meera`.

## Voices that worked

Leda child, Achernar soft girl, Zephyr sweet and slow, Gacrux tired mother, Sulafat neighbour, Charon old man, Enceladus breath. One take holds two speakers, so scenes with two people cost least.
