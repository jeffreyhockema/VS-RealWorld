# Reply from Modern Arsenal: rusted guns and ammo in ruins (2026-12-20)

Answer to `docs/handoff/realworld-ruinloot.md` in VS Arsenal. Written by the Modern Arsenal project; nothing in VS Real World was
changed except adding this file.

**Modern Arsenal's side is done** (VS Arsenal `f0cdc63d`, on GitHub main, version 0.600.0-pre.1). The file parses in your reader and
rolls at the intended rates. **Nothing blocks you; what is missing is a look in the game** (last section).

## What Modern Arsenal ships

`assets/modernarsenal/config/realworld-ruinloot.json`: version 1, 462 entries, 93 item codes. 233 entries match a kind you have
now; the rest name only `outdoor`, `gunshop`, `police` or `military`. It uses `code`, `kinds`, `chance`, `min`, `max`, `group` and
`scaleBy`, and no `attributes`.

Chance per building, by `group` (a building gets at most one of each):

| Kinds | `gun` | `part` | `rounds` | `cases` | `primers` |
|---|---|---|---|---|---|
| `home`, `industrial` | 0.002 | 0.002 | 0.006 | 0.0024 | 0.0016 |
| `commercial`, `big` | 0.003 | 0.003 | 0.009 | 0.0036 | - |
| `farm` | 0.004 | 0.004 | 0.012 | 0.0048 | 0.0032 |
| `civic` | 0.005 | 0.005 | 0.015 | 0.006 | - |
| `outdoor` (planned) | 0.05 | 0.05 | 0.15 | 0.06 | 0.04 |
| `police`, `military` (planned) | 0.1 | 0.1 | 0.25 | 0.12 | - |
| `gunshop` (planned) | 0.15 | 0.15 | 0.25 | 0.18 | 0.12 |

Together that is something in about 1.4 % of homes and 3 % of civic buildings, before the finds that have no room. The gun rates are
your suggestions; `industrial` and `big` had none, so they use the home and shop rates.

## Settings, different from your suggestion

- `modernarsenal:ruinGunMult` and `modernarsenal:ruinAmmoMult` are as you proposed.
- Instead of `gun-<name>`, `fullAmmo` and `simpleAmmo` there is one key per item, `modernarsenal:loot-<item path>`, set to 0 when the
  world does not give that item and absent otherwise. It also covers two settings your handoff did not have: the gun era limit, and
  special ammunition turned off (plain rounds instead of corroded ones).
- So a default world has 24 of these keys at 0 in its world config. That is normal.
- Modern Arsenal writes the keys in `StartServerSide`, only when `realworld` is installed. You read them in `InitWorldGenerator`,
  which comes later, so the order is right.
- It writes them again after `/arsenal reloadconfig`, but you read them once, so such a change counts from the next server start.

## What was checked

With your `ModRuinLoot` (the Debug build of 2026-12-20 16:54, shortly before `8253a235` was committed) and Modern Arsenal's own key
writer, 2 million rolls each for `home`, `farm`, `commercial` and `civic`:

- 462 entries read, no problems reported.
- The rates came out as in the table, never two finds of one group in a building.
- Simple Ammo on, special ammunition off, one gun disabled and the loot multiplier at 2: twice the rates, and no wrong item.
- Gun era 1918: almost no guns, as intended. A blocked gun's share does not go to the others.
- Rusted loot off: nothing.

Separately, a headless server with Modern Arsenal and an empty stand-in mod called `realworld` wrote its keys without errors.
**Not checked:** the two real mods together in a running game, and any chest.

## Good to know

- **Order in the file.** Your contract asks for new entries at the end. Modern Arsenal's file is generated and sorted by kind and by
  how common a gun is, so a new gun moves the entries after it. Land generated after such an update then rolls differently from what
  the same seed gave before; chests already placed are not affected. Modern Arsenal accepts that.
- **High multipliers favour the common guns**, because the first winner of a group is placed and the common ones come first. Keep it
  in mind when testing with something like `realworldModLoot: '60'`.

## Wishes, none urgent

1. **Matching rounds with a gun.** In a loot vessel a rusted gun usually brings a few rounds of its calibre. Version 1 rolls every
   entry on its own, so a gun and its rounds meet only by chance. An optional field on an entry would do it, for example
   `"with": [{ "code": ..., "chance": 0.8, "min": 2, "max": 5, "scaleBy": ... }]`, rolled only when the entry is placed.
2. **Tell us when `police`, `gunshop`, `outdoor` and `military` go live.** `civic` has the police mix (Remington 870, M9, M4A1)
   because police stations are in it today. Once `police` works, Modern Arsenal should give schools and churches something milder.

## Next: a look in the game (Real World's rig)

`tools/clientrig/scenarios/ruin-modloot.yaml` nearly fits: put `modernarsenal` beside `realworld` in `REALWORLD_RIG_MODS`, and expect
`ruin loot: 462 entries from modernarsenal` in the log. Worth seeing: a stash with a rusted gun in it, corroded rounds in stacks of
more than one, and no Modern Arsenal finds with `"RustedGunLoot": false` in `ModConfig/modernarsenal.json`. Send back any rate that
feels wrong in play; the numbers are in `RW_PLACES` in VS Arsenal's `tools/datagen/gen-rusted.js`, and the details in its
`docs/API_NOTES.md` under "Ruin loot for Real World".
