"""The other end of a rig `live` session: sends steps to a running rig and waits for their results.

    bash tools/clientrig/rig-locked.sh tools/clientrig/scenarios/live.yaml <out dir>     (in the background; the session)
    python tools/clientrig/live.py [--lane 1] [--out DIR] "bot: cmd /rw tp 44.28 -124.11 50" "bot: ready 256" "shot: a" ...
    python tools/clientrig/live.py --lane 1 end

Steps are the scenario kinds ("kind: text"); a step without a known kind is taken as a `bot:` line, so "look 90 -5" works.
Frames named by shot: and bot: mega are copied to --out (full size) with a 1280-wide .jpg beside them for a quick look, and a
contact sheet (last.jpg) of this call's frames. Showcase sessions: REALWORLD_RIG_SHOWCASE=1 REALWORLD_RIG_VIEW=1024
REALWORLD_RIG_LIMIT_MIN=480 REALWORLD_RIG_BACKSTOP_S=30000.
"""
import argparse, os, shutil, sys, time

KINDS = ("bot", "cmd", "server", "expect_chat", "expect_log", "expect_shot", "shot", "sleep", "note")


def read(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lane", type=int, default=1)
    ap.add_argument("--out", default=None)
    ap.add_argument("--timeout", type=float, default=50)
    ap.add_argument("--nowait", action="store_true", help="queue the steps and return (a teleport and its chunk loading)")
    ap.add_argument("steps", nargs="+")
    a = ap.parse_args()
    root = os.path.join(os.environ["LOCALAPPDATA"], "realworld-clientrig" + ("" if a.lane == 1 else f"-{a.lane}"), "run")
    live, outp, bot = os.path.join(root, "live.txt"), os.path.join(root, "live-out.txt"), os.path.join(root, "bot")
    if not os.path.exists(live):
        sys.exit("no live session in lane %d (%s)" % (a.lane, live))
    steps = [s if s == "end" or s.partition(":")[0] in KINDS else "bot: " + s for s in a.steps]
    before = sum(1 for x in read(live).split("\n") if x.strip())  # (results come one line a step, also for steps of a call that ran out of time)
    t0 = time.time()
    with open(live, "a", encoding="utf-8") as f:
        f.write("".join(s + "\n" for s in steps))
    if steps[-1] == "end" or a.nowait:
        return
    while read(outp).count("\n") < before + len(steps):
        if time.time() - t0 > a.timeout:
            print("TIMEOUT")
            break
        time.sleep(0.2)
    for s, r in zip(steps, read(outp).split("\n")[before:]):
        if not r.startswith("ok") or s.startswith("cmd") or r.strip() != "ok" and not s.startswith("shot"):
            print(s, "->", r[:300])
    names = [s.split(":", 1)[1].strip() for s in steps if s.startswith("shot:")] + [s.split()[2] for s in steps if s.startswith("bot: mega")]
    frames = []
    if names:
        from PIL import Image, ImageDraw
        out = a.out or os.path.join(root, "frames")
        os.makedirs(out, exist_ok=True)
        for n in names:
            src = os.path.join(bot, n + ".png")
            end = time.time() + 25
            while not os.path.exists(src) and time.time() < end:
                time.sleep(0.3)
            time.sleep(0.3)
            if not os.path.exists(src):
                print("no frame", n)
                continue
            shutil.copyfile(src, os.path.join(out, n + ".png"))
            im = Image.open(src).convert("RGB")
            im.thumbnail((1280, 720), Image.LANCZOS)
            im.save(os.path.join(out, n + ".jpg"), quality=88)
            frames.append((n, im))
        cols = 1 if len(frames) == 1 else 2 if len(frames) <= 4 else 3
        w = 1280 if cols == 1 else 800 if cols == 2 else 560
        h = w * 9 // 16
        sheet = Image.new("RGB", (w * cols, (h + 16) * -(-len(frames) // cols)), "black")
        d = ImageDraw.Draw(sheet)
        for i, (n, im) in enumerate(frames):
            x, y = i % cols * w, i // cols * (h + 16)
            sheet.paste(im.resize((w, h), Image.LANCZOS), (x, y + 16))
            d.text((x + 4, y + 2), n, fill="white")
        sheet.save(os.path.join(out, "last.jpg"), quality=86)
        print("sheet", os.path.join(out, "last.jpg"))
    print("%.0f s" % (time.time() - t0))


if __name__ == "__main__":
    main()
