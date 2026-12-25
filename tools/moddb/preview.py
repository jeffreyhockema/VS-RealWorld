"""Checks and previews the two mod database pages before they are pasted into the page editor.

    python tools/moddb/preview.py [--shot] [--mobile] [--open]

The pages are docs/moddb-description.html (Real World) and realworldassets/docs/moddb-description.html (Real World: Flora & Fauna),
edited by hand. Paste each into its mod page editor's source view (the <> button), replacing everything; every style is
inline, and there are no HTML comments because the editor shows them as text.

This script never rewrites the pages. It checks that every image they use exists locally, that every GitHub link points at
one repository, that no HTML comment slipped in and that the version in the text matches modinfo.json; then it writes
review/moddb/<mod>.html (gitignored) with the images pointed at the local files, to open in a browser. --shot also renders
each with headless Chrome or Edge to review/moddb/<mod>.png (--mobile: 420 px wide).
"""
import os, re, subprocess, sys, json

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "review", "moddb")
PAGES = {"realworld": ("docs", "modinfo.json"), "realworldassets": ("realworldassets/docs", "realworldassets/modinfo.json")}
# The mod database's own style for its spoilers (mods.vintagestory.at, 2026-12-18), closed as a visitor first sees them; --open
# shows them opened. The page editor keeps <div class="spoiler">, "spoiler-toggle" and "spoiler-text".
SPOILER = ('<style>.spoiler{border:1px solid gray;background-color:#f5f5f599;border-radius:5px;margin-top:5px;margin-bottom:5px}'
           '.spoiler-toggle::before{content:"\\25BA";vertical-align:bottom}.spoiler-toggle{font-weight:bold;padding:5px;font-size:12px;cursor:pointer}'
           '.spoiler-text{padding:5px;display:' + ("block" if "--open" in sys.argv else "none") + '}</style>')
RAW = re.compile(r"https://raw\.githubusercontent\.com/([\w.-]+/[\w.-]+)/[\w.-]+/")
# The "More mods by eXception386" strip (made by tools/moddb/more_mods.py in the Modern Power Tools project, ../VS OPE) loads its
# logos from that project's repository, so they are looked for there.
SHARED = {"jeffreyhockema/VS-ModernPowerTools": os.path.join(os.path.dirname(ROOT), "VS OPE")}

os.makedirs(OUT, exist_ok=True)
problems = 0
def warn(msg):
    global problems
    problems += 1
    print("WARN " + msg)

for mod, (docs, modinfo) in PAGES.items():
    html = open(os.path.join(ROOT, docs, "moddb-description.html"), encoding="utf-8").read()
    version = json.load(open(os.path.join(ROOT, modinfo), encoding="utf-8"))["version"]
    print(f"== {mod} {version}")
    if "<!--" in html:
        warn(f"{mod}: has an HTML comment (the editor shows it as text)")
    repos = set(re.findall(r"(?:github\.com|raw\.githubusercontent\.com)/([\w.-]+/[\w.-]+)", html)) - set(SHARED)
    if len(repos) > 1:
        warn(f"{mod}: links point at more than one repo: {', '.join(sorted(repos))}")
    for v in set(re.findall(r"[Pp]re-release (\d+\.\d+\.\d+(?:-[\w.]*\w)?)", html)):
        if v != version:
            warn(f"{mod}: page says {v}, modinfo.json says {version}")
    imgs, shared = [], []
    for repo, rel in re.findall(r'src="https://raw\.githubusercontent\.com/([\w.-]+/[\w.-]+)/main/([^"]+)"', html):
        (shared if repo in SHARED else imgs).append(rel)
        if not os.path.exists(os.path.join(SHARED.get(repo, ROOT), rel)):
            warn(f"{mod}: image missing: {repo} {rel}")
    img_dir = os.path.join(ROOT, docs, "moddb", "img")
    if os.path.isdir(img_dir):
        have = {os.path.relpath(os.path.join(d, f), ROOT).replace("\\", "/") for d, _, fs in os.walk(img_dir) for f in fs}
        unused = sorted(have - set(imgs))
        print(f"images: {len(imgs)} used" + (f", not used: {', '.join(unused)}" if unused else ""))
    local = RAW.sub(lambda m: "file:///" + SHARED.get(m.group(1), ROOT).replace("\\", "/") + "/", html)
    page = os.path.join(OUT, mod + ".html")
    open(page, "w", encoding="utf-8").write(
        '<!doctype html><meta charset="utf-8"><title>' + mod + ' preview</title>' + SPOILER +
        '<body style="background:#e9e6dc;padding:24px;margin:0">' + local + "</body>")
    print("preview: " + os.path.relpath(page, ROOT))
    if "--shot" in sys.argv:
        chrome = next((p for p in ["C:/Program Files/Google/Chrome/Application/chrome.exe",
                                   "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
                                   "C:/Program Files/Microsoft/Edge/Application/msedge.exe"] if os.path.exists(p)), None)
        if not chrome:
            warn("no Chrome or Edge found for --shot")
            continue
        width = 420 if "--mobile" in sys.argv else 1200
        shot = os.path.join(OUT, mod + ("-mobile" if "--mobile" in sys.argv else "") + ".png")
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        f"--window-size={width},9000", "--virtual-time-budget=10000", f"--screenshot={shot}",
                        "file:///" + page.replace("\\", "/")], capture_output=True)
        print("shot: " + os.path.relpath(shot, ROOT))

print(f"{problems} warning(s)")
sys.exit(1 if problems else 0)
