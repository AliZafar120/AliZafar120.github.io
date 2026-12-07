# Writing a chapter of Iron Concord

Read `BIBLE.md` first, then `chapters/001.md` with `scenes/001.json` as the model of tone, length and staging.

Each chapter is two files with the same three-digit number: `chapters/NNN.md` (prose) and `scenes/NNN.json` (the animated scene script).

## Prose file `chapters/NNN.md`

```
# Chapter Title
arc: Arc 2 · The Margin
pov: Ren

First paragraph...

Second paragraph...

`[CIVIC STANDING: 712 → 698]`

Third paragraph...
```

- **9 or 10 prose paragraphs**, 1,100 to 1,900 words in total (aim for about 1,400). Paragraphs of 100 to 200 words.
- Up to two system notices, each on its own line wrapped in backticks and brackets. They count as paragraphs for scene numbering but not for the 9 to 10 rule.
- Italics with single asterisks: `*Unbound*`. No other markdown. **No em dashes**: use commas, colons, or a new sentence.
- Third person limited, past tense. `pov` names the viewpoint character.
- One clear event per chapter; end on a turn, a reveal or a hook. Show, do not summarise. Keep Concord truthful but framing.
- Original writing only. Do not imitate any existing novel's text, characters or names.

## Scene file `scenes/NNN.json`

```json
{ "scenes": [ { "from_p": 1, "location": "ironmere/foundry", "time": "night", "weather": "ash",
                "caption": "Ironmere · Furnace Row", "cast": [ {"id": "ren-warden", "at": [4, 7], "face": "right"} ] } ],
  "beats": { "1": [ {"cmd": "move", "who": "ren-warden", "to": [9, 7]}, {"cmd": "say", "who": "ren-warden", "text": "Short line."} ] } }
```

Paragraphs are numbered from 1 in the order they appear (notices included). A new scene starts at `from_p` and runs until the next scene. Use 1 to 5 scenes per chapter (6 at most), and give **every paragraph** at least one beat (one empty paragraph allowed). Keep each paragraph to 3 to 12 commands. The stage should *show* the paragraph: who arrives, who walks where, who speaks, what explodes.

**Stage:** 20 × 12 tiles. `at`/`to` are `[x, y]` integers, x 0 to 19, y 0 to 11. Movement is two straight legs (the longer axis first, then the other), no collision, so keep characters on open ground:

| type | open ground (rows) | notes |
|---|---|---|
| plaza, street, market, academy | y 4 to 10 | buildings at y 0 to 2; street road y 6 to 8, more buildings y 10 to 11 |
| garden, battlefield, wasteland, snowfield, camp, slum | y 2 to 10 | trees, rocks, tents and shacks around the edges |
| harbor | y 3 to 8 | water at y 9 to 11 |
| wall | y 4 to 11 | wall at y 0 to 3; gate at x 9 to 10 |
| tunnel | y 3 to 9 | rails at y 6 |
| rooftop | y 3 to 11 | city facades at y 0 to 2 |
| foundry, barracks, home, council, control, prison, core | y 3 to 10 | interiors; machines and furniture at y 0 to 2 |
| train | y 4 to 8 | train cars at y 9 to 10 |

**Locations:** `<city>/<type>`. Cities: `vel-arcadia ironmere saltreach greywater sunder hollowmarch fringe concord-core`. Types: `plaza street garden slum foundry harbor council control barracks home wall battlefield wasteland tunnel rooftop camp snowfield core train market prison academy`.

**Scene fields:** `time` dawn/day/dusk/night (night shows lamp and fire glow); `weather` clear/rain/snow/ash/fog; `caption` the banner text shown at scene start.

**Cast ids:** named characters from `../assets/characters.json`, including uniform variants: `ren`, `ren-warden`, `ren-lantern`, `dax`, `dax-warden`, `dax-augmented`, `sefa`, `sefa-warden`, `tomas`, `tomas-warden`, `isla`, `varga`, `aldric`, `noor`, `old-crane`, `osric`, `pell`, `concord`, `kade`, `juno`, `juno-cadet`, `mara`. Use the outfit that fits the story moment. For extras give any unique id plus a `kind`: `warden rebel citizen worker child elder soldier drone war-drone robot enforcer mech concord-mech rebel-mech concord`.

**Commands** (each runs to completion before the next unless `"async": true`):

| cmd | fields | effect (blocking unless "async": true; effects such as smoke or fire keep animating after the command returns) |
|---|---|---|
| move | who, to, face? | walk there |
| face | who, dir (up/down/left/right) | turn |
| say | who, text (≤ 90 chars), mood? | speech; keep lines short and true to the prose. `mood`: neutral, angry, sad, surprised or smile (sets the face in close-ups) |
| emote | who, icon | `! ? ... heart anger sweat music zzz light skull` |
| spawn | id, kind?, at, face?, fx? | add an actor (fx e.g. `hologram`, `explosion`) |
| despawn | who, fx? (`explode`) | remove an actor |
| fx | type, at, to?, big?, count?, ms?, persist? | `explosion smoke sparks fire flash gunfire laser emp hologram`; gunfire/laser need `to`; fire with `persist: true` keeps burning |
| weather | type | change weather mid-scene |
| time | time | change time of day |
| shake | power | camera shake |
| caption | text | banner |
| wait | ms | pause |
| strike | who, target | melee hit: `who` lunges at `target`, impact sparks, target flinches |
| hurt | who | flinch and flash, for being hit by something off-stage |
| closeup | who, with?, ms? / off | force the illustrated close-up of two characters (normally automatic) |

Concord speaks by spawning `concord` (its floating ring) near the listener, `say`, then `despawn`. Battles: combine `spawn` of mechs and drones, `gunfire`/`laser` between positions, `explosion` at the target, `despawn` with `fx: "explode"` for destroyed machines, `shake` for big hits.

## Check your work

From `_src`: `python3 validate.py NNN [NNN ...]` must print PASS for every chapter you write. `python3 build.py` publishes the contiguous run from chapter 1.

## Close-ups

When a character speaks with another character within about 6 tiles, the reader automatically cuts to a close-up: the pixel scene dims and both appear as large illustrated busts facing each other, the speaker lit and the listener shaded, with the line in a dialogue box. `strike` does the same for melee fights with an impact burst. Big explosions return to the wide pixel view. Use `mood` on emotional lines and `strike`/`hurt` in close fights; use `closeup` only to force a pairing the automatic rule would not pick.
