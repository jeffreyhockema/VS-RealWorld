"""Who hunts whom among our land animals: the one place the small animals' flee lists come from (their generators call foes()).

The other side, the hunters' prey lists, is in make_mustelids.py, make_badger_entity.py, make_cougar.py, make_snakes.py and
make_bobcat_patch.py: an animal added there belongs here too.

Codes: the game compares a task's entityCodes with the code's path. An entry that ends in "*" is a prefix, any other an exact path
(AiTaskBaseTargetable.InitializeTargetCodes, AiTaskIdle the same): no domain, no "*" in the middle, or it never matches.
"""
WIDE = ["coyote-*", "cougar-*", "felinae-*", "caninae-*"]       # take anything small (the last two are other mods' cats and dogs)
LIZARD = ["badger-*", "ringtail-*", "kingsnake-*"]
SNAKE = ["badger-*", "fisher-*", "marten-*", "ringtail-*"]
HUNTED_BY = {       # at any age; "young": only the young are hunted
    "douglassquirrel": ["marten-*", "fisher-*", "wolverine-*", "badger-*"],
    "flyingsquirrel": ["marten-*", "fisher-*", "wolverine-*", "ringtail-*"],
    "kangaroorat": ["badger-*", "ringtail-*", "gophersnake-*"],
    "groundsquirrel": ["marten-*", "fisher-*", "wolverine-*", "badger-*"],
    "pika": ["marten-*", "fisher-*", "wolverine-*", "badger-*", "ringtail-*"],
    "marmot": ["wolverine-*"],
    "cottontail": ["fisher-*", "wolverine-*"],
    "snowshoehare": ["fisher-*", "wolverine-*"],
    "lizard": LIZARD,
    "gophersnake": SNAKE, "gartersnake": SNAKE + ["kingsnake-*"], "kingsnake": SNAKE, "rosyboa": SNAKE,
}
YOUNG = {
    "douglassquirrel": ["ringtail-*"],
    "groundsquirrel": ["ringtail-*", "gophersnake-*"],
    "pika": ["gophersnake-*"],
    "marmot": ["fisher-*", "badger-*"],
    "cottontail": ["marten-*", "badger-*", "ringtail-*", "gophersnake-*"],
    "gophersnake": ["kingsnake-*"],
}


def foes(code, age, base):
    """`base` (the generator's own list: the player, vanilla's predators) and every land predator of ours that hunts this animal."""
    return list(dict.fromkeys([*base, *WIDE, *HUNTED_BY[code], *(YOUNG.get(code, []) if age == "baby" else [])]))
