"""Makes the public repository (jeffreyhockema/VS-RealWorld) as one squashed commit of this repository's HEAD.

    python tools/release/make_public.py [--out D:/RealWorld/public/VS-RealWorld] [--force] [--build]

Decision of 2026-12-16 (docs/RELEASE.md section 8): the public repository has no history, only HEAD's tracked files in one
commit by "Jeff Hockema <jeffreyhockema@gmail.com>" (the identity of the owner's other public mods). Nothing is pushed:
the script prints the push commands. It never touches this working tree: it exports `git archive HEAD` (tracked files only,
so archive/, reference/, scratch and other sessions' uncommitted edits stay out), replaces local paths that name the
Windows user (C:\\Users\\<name>\\...) with a neutral one, commits, and checks the result. --build builds both mods and runs
the unit tests in the export. Re-run right before the push: HEAD keeps moving.
"""
import argparse, io, os, re, shutil, subprocess, sys, tarfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAME, EMAIL = "Jeff Hockema", "jeffreyhockema@gmail.com"
USER = os.path.basename(os.path.expanduser("~"))
PATHS = re.compile(r"([Cc]:)([\\/]+)Users\2" + re.escape(USER) + r"(?=[\\/\"'\s])")
OLD_EMAIL = "<email>"
TEXT = {".cs", ".py", ".md", ".json", ".yaml", ".yml", ".txt", ".html", ".sh", ".ps1", ".csproj", ".js", ".tsv", ".cfg", ".toml", ""}
DOTNET = r"C:\Program Files\dotnet\dotnet.exe"


def git(*a, cwd=ROOT, **kw):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, **kw).stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="D:/RealWorld/public/VS-RealWorld")
    ap.add_argument("--force", action="store_true", help="replace an existing --out folder")
    ap.add_argument("--build", action="store_true")
    a = ap.parse_args()
    if os.path.exists(a.out):
        if not a.force:
            sys.exit(f"{a.out} exists; pass --force to replace it")
        # git marks its object files read-only, which Windows will not delete without clearing the flag
        shutil.rmtree(a.out, onexc=lambda fn, path, exc: (os.chmod(path, 0o666), fn(path)))
    os.makedirs(a.out)
    head = git("rev-parse", "--short", "HEAD").decode().strip()
    version = re.search(r'"version"\s*:\s*"([^"]+)"', open(os.path.join(ROOT, "modinfo.json"), encoding="utf-8").read()).group(1)

    tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", "HEAD"))).extractall(a.out, filter="data")
    changed = 0
    for d, _, fs in os.walk(a.out):
        for f in fs:
            p = os.path.join(d, f)
            if os.path.splitext(f)[1].lower() not in TEXT:
                continue
            try:
                s = open(p, encoding="utf-8", newline="").read()
            except UnicodeDecodeError:
                continue
            t = PATHS.sub(lambda m: m.group(1) + m.group(2) + "Users" + m.group(2) + "<user>", s).replace(OLD_EMAIL, "<email>")
            if t != s:
                open(p, "w", encoding="utf-8", newline="").write(t)
                changed += 1
    print(f"exported HEAD {head}; local paths or the old address replaced in {changed} files")

    env = dict(os.environ, GIT_AUTHOR_NAME=NAME, GIT_AUTHOR_EMAIL=EMAIL, GIT_COMMITTER_NAME=NAME, GIT_COMMITTER_EMAIL=EMAIL)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=a.out, check=True)
    subprocess.run(["git", "add", "-A"], cwd=a.out, check=True)
    subprocess.run(["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", f"Real World {version}"], cwd=a.out, env=env, check=True)

    files = git("ls-files", cwd=a.out).decode().splitlines()
    left = subprocess.run(["git", "grep", "-I", "-n", "-e", "Users[\\\\/]" + USER, "-e", OLD_EMAIL], cwd=a.out, capture_output=True, text=True).stdout
    size = sum(os.path.getsize(os.path.join(a.out, f)) for f in files)
    print(f"{a.out}: 1 commit by {NAME} <{EMAIL}>, {len(files)} files, {size / 1e6:.0f} MB")
    print("left to check by hand:\n" + left if left.strip() else "no local paths or old address left")
    big = sorted(((os.path.getsize(os.path.join(a.out, f)), f) for f in files), reverse=True)[:5]
    print("largest files: " + ", ".join(f"{f} ({s / 1e6:.1f} MB)" for s, f in big))

    if a.build:
        # the export has no RealWorld.csproj.user (git-ignored), so the game folder comes from VINTAGE_STORY, as for any contributor
        user = os.path.join(ROOT, "RealWorld.csproj.user")
        game = os.environ.get("VINTAGE_STORY") or (re.search(r"<VintageStory[^>]*>([^<]+)<", open(user, encoding="utf-8").read()).group(1) if os.path.exists(user) else "")
        benv = dict(os.environ, VINTAGE_STORY=game) if game else os.environ
        for proj in ("RealWorld.csproj", os.path.join("tests", "RealWorld.Tests")):
            verb = "build" if proj.endswith(".csproj") else "run"
            arg = [proj] if verb == "build" else ["--project", proj]
            r = subprocess.run([DOTNET, verb, *arg, "-c", "Release", "-nologo"], cwd=a.out, env=benv, capture_output=True, text=True)
            print(f"{verb} {proj}: exit {r.returncode}; " + " | ".join(l.strip() for l in r.stdout.splitlines()[-3:]))
        for junk in ("bin", "obj", os.path.join("tests", "RealWorld.Tests", "bin"), os.path.join("tests", "RealWorld.Tests", "obj")):
            shutil.rmtree(os.path.join(a.out, junk), ignore_errors=True)

    print("\nto publish (after review; the repository must exist on GitHub, empty):")
    print(f'  cd "{a.out}"\n  git remote add origin https://github.com/jeffreyhockema/VS-RealWorld.git\n  git push -u origin main')


if __name__ == "__main__":
    main()
