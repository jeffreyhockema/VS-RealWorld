# Ruin loot from other mods: the contract (version 1)

Status 2026-12-20: **built** (`src/Worldgen/ModRuinLoot.cs`, `RuinLoot.cs`), from Real World 0.940.0-pre.1 on. This is how
any mod tells Real World what to put in its ruins. Real World places it; the other mod decides what, where and how rare. Neither
mod references the other's code. Real World 0.920.0-pre.1 and older do not read the file, and nothing breaks.

## The file

Each mod ships one JSON file at `assets/<its domain>/config/realworld-ruinloot.json`. Real World reads every such file
at server start (all domains), and logs how many entries it took from each mod, each code it skipped and each entry it could not
read. A file whose `version` is not 1 is not read at all.

```json
{
  "version": 1,
  "entries": [
    {
      "code": "outdoorpower:jerrycan",
      "kinds": ["garage", "farm", "fuel"],
      "chance": 0.08,
      "min": 1, "max": 1,
      "attributes": { "opeFill": { "min": 2, "max": 12 } },
      "group": "fuelcan",
      "scaleBy": "outdoorpower:ruinLootMult"
    }
  ]
}
```

| Field | Meaning |
|---|---|
| `code` | Item or block code with its domain (without one: your own). Real World looks it up as an item, then as a block; if neither exists, the entry is skipped (logged once). |
| `kinds` | Kinds of building it can be found in (below). Required. |
| `chance` | Chance per building of a listed kind, 0 to 1, before the multipliers. Rolled with the building's own hash, as Real World's own ruin loot is: a building holds the same in every world with the same settings. An entry's place in the file is part of the hash, so add new entries at the end. |
| `min`, `max` | Stack size, uniform, whole numbers, up to the item's own stack limit. Default 1, 1. |
| `attributes` | Optional stack attributes. A string or bool is set as it is, a number without a decimal point (`5`) as an int and one with it (`5.0`) as a float; `{ "min": a, "max": b }` is a uniform float, add `"int": true` for a whole number. |
| `group` | Optional. Of the entries of one mod with the same group, at most one is placed per building (the first in file order that wins its roll). |
| `scaleBy` | Optional world-config key (a float), or a list of keys, that multiply `chance`; 0 turns the entry off. A list lets one entry follow several settings (a loot multiplier and a switch for one item, say). The other mod writes it from its own settings when the server starts (`sapi.World.Config.SetFloat(key, value)` in `StartServerSide`); Real World reads it once, when the world generator starts. Missing key = 1. Use your domain as the key's prefix. |
| `with` | Optional list of things that lie beside this one when it is placed, such as the rounds of a gun. Each has `code` and `chance`, and may have `min`, `max`, `attributes`, `group` and `scaleBy`, as an entry has; no `kinds` and no `with` of its own. Its `chance` is per find (1 = always) and only its own `scaleBy` multiplies it. If one with a `group` is placed, it takes the place of a loose entry of that group in the same building: a gun has its own rounds beside it, not another calibre's. Of several with the same group, the first that wins is placed. |

## Where the loot goes

- Real World fills each ruin's vanilla loot first, as it does today. Then each entry whose `kinds` match the building rolls once.
- What wins goes into the building's collapsed chest if it has one; otherwise Real World adds a collapsed chest (a "stash") for
  it on a free spot inside the ruin. If the building has no free spot, the loot is skipped (in Waldport, Oregon: about one find in
  eight). A chest holds 8 stacks; what does not fit is skipped.
- Loot vessels stay vanilla's. (Modern Arsenal's vessel behaviour already works on them, because Real World places vanilla
  `game:lootvessel-*` blocks.)
- Only land generated after the mod is installed gets its loot.

## Kinds of building

Available now, from the baker's classes:

| Kind | What it covers | Oregon count (bake 2026-12) |
|---|---|---|
| `home` | Alias: `house` + `apartments` + `small` (the usual pick for "houses") | just under 2.0 M |
| `house` | Tagged as a house (detached, cabin, terrace...) | 398 k |
| `apartments` | Flats, dormitories, hotels | 26 k |
| `small` | Untagged building up to 400 m²: mostly homes and outbuildings | most of the 1.57 M untagged |
| `big` | Untagged building over 400 m²: warehouses, barns, big stores | the rest of them |
| `commercial` | Shops, offices, restaurants, petrol stations | 23 k |
| `industrial` | Industrial, warehouse, hangar, service | 4.5 k |
| `farm` | Barns, sheds, garages, carports, greenhouses, stables, silos | 65 k |
| `civic` | Schools, churches, hospitals, fire stations, public buildings | 7 k |

Three-quarters of all footprints carry no use tag (`small` and `big`), so `house` alone misses most homes: use `home`.
Washington has about 1.7 times Oregon's buildings, California about 6 times.

What the building was, where OpenStreetMap knows it (built 2026-12-20). These come **beside** the kinds above: a petrol station
is `fuel` and `commercial`, a garage `garage` and `farm`, and a school that Microsoft's outlines gave us is `school` and `small` or
`big`. One building can be several (a pharmacy in a supermarket). If an entry should not count twice, use `group`.

| Kind | What it covers | OR | WA | CA |
|---|---|---|---|---|
| `fuel` | Petrol stations (the shop, or the nearest building to the pumps) | 1,130 | 2,414 | 7,876 |
| `supermarket` | Supermarkets and wholesale stores | 661 | 1,121 | 4,792 |
| `convenience` | Convenience stores | 1,447 | 2,842 | 6,865 |
| `pharmacy` | Pharmacies and chemists | 368 | 545 | 2,242 |
| `hardware` | Hardware, DIY, building supply and farm supply stores | 549 | 1,058 | 1,724 |
| `gunshop` | Gun shops | 34 | 35 | 74 |
| `outdoor` | Outdoor, sports, fishing and hunting shops | 231 | 370 | 1,046 |
| `carrepair` | Car repair, tyre and car parts shops | 1,426 | 2,938 | 6,546 |
| `garage` | Garages and carports mapped as their own building | 54,896 | 27,058 | 54,262 |
| `police` | Police stations | 161 | 260 | 1,201 |
| `firestation` | Fire stations | 480 | 1,060 | 3,407 |
| `hospital` | Hospitals and clinics, with the buildings on their grounds | 1,050 | 2,031 | 8,566 |
| `school` | Schools, kindergartens, colleges and universities, with the buildings on their grounds | 8,548 | 16,919 | 152,201 |
| `library` | Libraries | 232 | 432 | 1,593 |
| `church` | Places of worship | 2,478 | 4,951 | 16,249 |
| `military` | Bases, armouries and barracks, without their housing | 1,019 | 2,929 | 11,334 |

An entry that names only these needs a much higher `chance` than one on `home`: there are few of them, and players look for them.
Many shops have no tag on the map, so a kind never covers every real one. An unknown kind name matches nothing and is logged once.

## Rates, and Real World's own settings

- `chance` is per building, so a small chance goes a long way: 0.01 on `home` is up to about 20,000 finds over Oregon, roughly one in
  every hundred houses you search.
- Real World's world setting "Other mods' loot in ruins" (`realworldModLoot`, 0 to 4, default 1) multiplies every mod's chances;
  0 = none. It counts for land generated from then on. The Ruins setting turns all ruin loot off as before.
- `/rw stats` says how many finds were placed since the server started, by mod. `/rw lootqa 48 chest` lists the chests near you with
  what is in them, and moves you beside the nearest. Each find is also in server-debug.log ("ruin find").

## Later (not in version 1)

- Loot on the floor instead of in a chest, for blocks such as cans.
