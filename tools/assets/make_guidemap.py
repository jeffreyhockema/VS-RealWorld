"""Draws the zoo's and the museum's paper guide map (the item realworldassets:guidemap-{zoo,museum}): its shape and its textures.

    tools/.venv/Scripts/python.exe tools/assets/make_guidemap.py [--preview FILE]

Writes, under realworldassets/assets/realworldassets:
  shapes/item/guidemap.json               a sheet 16 x 12 in four panels, folded zigzag, lying with the map up
  textures/item/guidemap/zoo.png          the printed side, 32 x 32 (the sheet uses the upper 32 x 24), two pixels a unit as
  textures/item/guidemap/museum.png       vanilla's treasure maps
  textures/item/guidemap/{zoo,museum}-back.png   the cover on the last panel, lines of text on the others

The paper's colours are those of vanilla's map-blank.png, the pigments those of the open map (src/Zoo/ZooGuideDrawing.cs).
"""
import argparse
import json
import math
import random
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
RWA = HERE.parent.parent / "realworldassets" / "assets" / "realworldassets"
W, H = 32, 24          # the sheet in pixels
PANEL = 8              # a panel's width in pixels
FOLD = 15              # degrees each panel leans

PAPER = [(222, 209, 164), (221, 207, 161), (223, 211, 167), (206, 193, 144)]
SHADE = [(206, 193, 144), (204, 190, 140), (192, 178, 134)]
INK, DARK, RED = (92, 70, 46), (62, 46, 33), (156, 58, 44)
COL = {"f": (108, 130, 78), "F": (84, 106, 62), "c": (201, 168, 96), "o": (158, 156, 82), "d": (186, 122, 78), "g": (164, 140, 100),
       "s": (124, 150, 140), "w": (86, 128, 144), "p": (236, 226, 192), "k": DARK, "i": INK, "r": RED, "l": (150, 152, 104),
       "a": (172, 126, 112), "v": (142, 132, 150), "n": (126, 146, 158), "t": (206, 188, 144)}

# the printed sides: '.' bare paper; letters are the pigments above
ZOO = """
................................
..rr.r.rrr.r.rr..rrr.rr.rrr.r...
................................
...............ipi..............
.............iiipiiii...........
............ifffppsssii.........
.........iiifFffpssssssi........
........iffffppppppsssssii......
.......iffFfpfffffppsssgggi.....
.......ifffpffwwffspsssggggi....
......iffFfpfwwwssspssggggggi...
......iffffppwwsssspsggggggggi..
.....icccfffppppsssppppggggggi..
.....iccccoooopppppsssgppggggi..
....icpcccooooopoosssggggpgggi..
....icwpccoooooppooodddggppgi...
....icwwpppooooopooddddddgpgi...
.....iccccpoooooppodddddddpi....
......iccoopoooooppdddwdddpi....
.......iooopppppppddddwdppi.....
........iooooooooodddpppdi......
.........iiooooooiiddddii.......
...........iiiiii..iiii.........
................................
"""
MUSEUM = """
................................
.r.rr.rrr.r.rrr..r.rrr.rr.rrr...
................................
..kkkkkkkkkkkkkkkkkkkkkkkkkkkk..
..kffffkcccckoooookddddkaaaaak..
..kftffkctcckotootkdtddkattaak..
..kffffkcccckoooookddddkaaaaak..
..kfttfkctcckotootkdttdkattaak..
..kffffkcccckoooookddddkaaaaak..
..kkkpkkkpkkkkkpkkkkpkkkkkpkkk..
..kttttttttttttttttttttttttttk..
..kttttttttnnnnnnnnnnttttttttk..
..kttttttttnwwwwwwwwnttttttttk..
..kttttttttnnnnnnnnnnttttttttk..
..kttttttttttttttttttttttttttk..
..kkkkpkkkkpkktttttkkpkkkkpkkk..
..kvvvvvksssskttttktgggkffffk...
..kvttvvksstskttttktgtgkfttfk...
..kvvvvvksssskttttktgggkffffk...
..kkkkkkkkkkkkkppkkkkkkkkkkkk...
....l...l.....ipppi....l...l....
..l....l......ipppi..l...l......
................................
................................
"""
# the covers, 8 x 24: a bear's head over the title, a columned front over the title
COVER = {"zoo": """
FFFFFFFF
FppppppF
FppppppF
FFFFFFFF
FFFFFFFF
FkFFFFkF
FkkkkkkF
FkkkkkkF
FkpkkpkF
FkkkkkkF
FkkppkkF
FFkpkkFF
FFFkkFFF
FFFFFFFF
FFFFFFFF
FpFppFpF
FFFFFFFF
FppFpppF
FFFFFFFF
FFFFFFFF
FFFFFFFF
FccccccF
FFFFFFFF
FFFFFFFF
""", "museum": """
aaaaaaaa
appppppa
appppppa
aaaaaaaa
aaaaaaaa
aaappaaa
aappppaa
appppppa
aaaaaaaa
apapapaa
apapapaa
apapapaa
apapapaa
appppppa
aaaaaaaa
apappapa
aaaaaaaa
appapppa
aaaaaaaa
aaaaaaaa
aaaaaaaa
acccccca
aaaaaaaa
aaaaaaaa
"""}


def paper(rnd):
    """The bare sheet: grain, darker at the rim and along the folds."""
    im = Image.new("RGBA", (32, 32))
    for y in range(32):
        for x in range(32):
            c = rnd.choice(PAPER)
            edge = x in (0, W - 1) or y in (0, H - 1)
            if edge or (x % PANEL == 0 and x) or (y == H // 2 and rnd.random() < 0.7):
                c = rnd.choice(SHADE)
            if edge and rnd.random() < 0.25:
                c = (176, 163, 123)
            im.putpixel((x, y), c + (255,))
    return im


def put(im, x, y, col, rnd, strength=0.82):
    """A pigment on the paper: the paper shows through, each pixel a little lighter or darker, as vanilla's textures are."""
    b = im.getpixel((x, y))
    j = rnd.randint(-6, 6)
    im.putpixel((x, y), tuple(max(0, min(255, int(b[i] * (1 - strength) + col[i] * strength + j))) for i in range(3)) + (255,))


def stamp(im, art, ox, rnd):
    for y, line in enumerate(art.strip("\n").split("\n")):
        for x, ch in enumerate(line):
            if ch != "." and ox + x < W:
                put(im, ox + x, y, COL[ch], rnd, 0.66 if ch in "kir" and art is not MUSEUM else 0.8)


def back(kind, rnd):
    im = paper(rnd)
    for panel in range(3):
        for y in range(3, H - 3, 2):
            if y in (9, 15):
                continue
            n = rnd.randint(3, 5) if y % 6 == 1 else 6
            for x in range(n):
                if rnd.random() < 0.86:
                    put(im, panel * PANEL + 1 + x, y, INK, rnd, 0.6)
    stamp(im, COVER[kind], 3 * PANEL, rnd)
    return im


def shape():
    """Four panels hinged along their long sides; the folds' low edges lie on the ground."""
    a = math.radians(FOLD)
    w = 4 * math.cos(a)
    t = 0.25
    els = []
    for k in range(4):
        up = k % 2 == 0
        x = 8 + (k - 2) * w
        hinge = x if up else x + w
        x0 = hinge if up else hinge - 4
        u = 4 * k
        els.append({
            "name": f"panel{k + 1}", "from": [round(x0, 4), 0.0, 2.0], "to": [round(x0 + 4, 4), t, 14.0],
            "rotationOrigin": [round(hinge, 4), 0.0, 8.0], "rotationZ": float(FOLD if up else -FOLD),
            "faces": {
                "north": {"texture": "#back", "uv": [u, 0.0, u + 4, 0.5]},
                "east": {"texture": "#back", "uv": [0.0, 0.0, 12.0, 0.5], "enabled": k == 3},
                "south": {"texture": "#back", "uv": [u, 11.5, u + 4, 12.0]},
                "west": {"texture": "#back", "uv": [0.0, 0.0, 12.0, 0.5], "enabled": k == 0},
                "up": {"texture": "#map", "uv": [u, 0.0, u + 4, 12.0]},
                # seen from below the sheet runs the other way: the cover is the first panel
                "down": {"texture": "#back", "uv": [12 - u, 0.0, 16 - u, 12.0]},
            },
        })
    return {"editor": {"allAngles": True, "entityTextureMode": False}, "textureWidth": 16, "textureHeight": 16,
            "textures": {"map": "realworldassets:item/guidemap/zoo", "back": "realworldassets:item/guidemap/zoo-back"}, "elements": els}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview")
    args = ap.parse_args()
    out = RWA / "textures" / "item" / "guidemap"
    out.mkdir(parents=True, exist_ok=True)
    ims = []
    for kind, art in (("zoo", ZOO), ("museum", MUSEUM)):
        rnd = random.Random(kind)
        im = paper(rnd)
        stamp(im, art, 0, rnd)
        im.save(out / f"{kind}.png")
        b = back(kind, rnd)
        b.save(out / f"{kind}-back.png")
        ims += [im, b]
    p = RWA / "shapes" / "item" / "guidemap.json"
    p.write_text(json.dumps(shape(), indent="\t") + "\n", encoding="utf-8")
    if args.preview:
        sheet = Image.new("RGB", (4 * 330, 250), (120, 120, 120))
        for i, im in enumerate(ims):
            sheet.paste(im.crop((0, 0, W, H)).convert("RGB").resize((W * 10, H * 10), Image.NEAREST), (i * 330 + 5, 5))
        sheet.save(args.preview)


if __name__ == "__main__":
    main()
