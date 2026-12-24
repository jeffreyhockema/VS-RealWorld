"""Offline sheets of the porcupine: make_porcupine_sheet.py <porcupine|porcupine-kit> [views,yard,over,film], into
reference/photos/graphics/porcupine/offline/ (the badger family's sheet code, make_badger_sheet.py, with our own files)."""
import sys

import make_badger_sheet as S

S.REF = S.HERE.parents[2] / "reference/photos/graphics/porcupine"
S.OUT = S.REF / "offline"
S.KINDS.update({"porcupine": ("porcupine/adult", "porcupine/adult", 0.75), "porcupine-kit": ("porcupine/baby", "porcupine/baby", 0.4)})
S.OVER["porcupine"] = ("porcupine-16.jpg", 607, 210, 460, 242, True)


def views2(kind, ppv=30):
    """Side, 3/4 front, rear 3/4, front, top, rear."""
    s, t, z = S.files(kind)
    S.col([S.row([S.one(s, t, v, ppv, win=(int(25 * ppv), int(14 * ppv))) for v in ("side", "three")]),
           S.row([S.one(s, t, v, ppv, win=(int(12.4 * ppv) if v in ("front", "rear") else int(24.9 * ppv), int(13 * ppv))) for v in ("front", "rear", "top")])]).save(S.OUT / f"views-{kind}.png")


if __name__ == "__main__":
    kind = sys.argv[1]
    S.OUT.mkdir(parents=True, exist_ok=True)
    for w in (sys.argv[2].split(",") if len(sys.argv) > 2 else ["views", "yard", "over", "film"]):
        if w == "over" and kind not in S.OVER:
            continue
        views2(kind) if w == "views" else getattr(S, w)(kind)
