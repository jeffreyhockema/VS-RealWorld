"""Framing check for a rig run: diff each shot X.png against its plate X-plate.png (same camera, taken before the subject
was spawned or placed) and FAIL a shot whose subject is cut off, tiny, huge or off-centre.

    python tools/clientrig/shotcheck.py <run out dir> [--plate-suffix -plate]

Writes <out>/shotcheck.md (one line per shot: PASS, FAIL with reasons, or "no plate") and exits 1 if any shot FAILs.
A shot with no plate is reported as "no plate", never guessed. Rules (box = bounding box of the changed pixels):
  edge: the box comes within 2% of a frame edge; size: the box covers < 3% or > 70% of the frame;
  centre: the box centre lies outside the middle 60% of the frame (x or y outside 0.2-0.8).
No change at all also FAILs (the subject is missing). See docs/reviews/graphics/WORKFLOW.md.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shotlib  # noqa: E402


def judge(box, size):
    W, H = size
    if box is None:
        return ["no change from the plate (subject missing, or hidden)"], None
    x0, y0, x1, y1 = box
    why = []
    mx, my = 0.02 * W, 0.02 * H
    edges = [n for n, t in (("left", x0 <= mx), ("right", x1 >= W - mx), ("top", y0 <= my), ("bottom", y1 >= H - my)) if t]
    if edges:
        why.append("touches the frame edge (" + ", ".join(edges) + ")")
    cover = (x1 - x0) * (y1 - y0) / (W * H)
    if cover < 0.03:
        why.append(f"too small ({cover:.1%} of the frame, min 3%)")
    if cover > 0.70:
        why.append(f"too large ({cover:.1%} of the frame, max 70%)")
    cx, cy = (x0 + x1) / 2 / W, (y0 + y1) / 2 / H
    if not (0.2 <= cx <= 0.8 and 0.2 <= cy <= 0.8):
        why.append(f"off-centre (box centre at {cx:.0%},{cy:.0%} of the frame; middle 60% is 20-80%)")
    return why, cover


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("out", help="run output dir (the one holding bot/)")
    ap.add_argument("--plate-suffix", default="-plate")
    a = ap.parse_args()
    shots, plates = shotlib.list_shots(a.out, a.plate_suffix)
    if not shots:
        print(f"no shots under {shotlib.bot_dir(a.out)}", file=sys.stderr)
        return 2
    lines, fails, nop = [], 0, 0
    for name, path in shots.items():
        plate = shotlib.plate_for(name, plates)
        if not plate:
            lines.append(f"- {name}: no plate")
            nop += 1
            continue
        try:
            box, size = shotlib.subject_box(plate, path)
        except ValueError as e:
            lines.append(f"- {name}: FAIL {e}")
            fails += 1
            continue
        why, cover = judge(box, size)
        if why:
            fails += 1
            lines.append(f"- {name}: FAIL " + "; ".join(why) + (f" [box {box}]" if box else ""))
        else:
            lines.append(f"- {name}: PASS (box {box}, {cover:.1%} of the frame)")
    npass = len(shots) - fails - nop
    head = f"# shotcheck: {os.path.basename(os.path.abspath(a.out))}\n\n{npass} pass, {fails} fail, {nop} no plate (of {len(shots)} shots)\n\n"
    with open(os.path.join(a.out, "shotcheck.md"), "w", encoding="utf-8") as f:
        f.write(head + "\n".join(lines) + "\n")
    print(head + "\n".join(lines))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
