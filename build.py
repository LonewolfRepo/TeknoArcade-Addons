"""Checks every folder in addons/ and makes store.json and zips/ from them (the store TeknoArcade reads).

    python build.py --check   # only check, as the pull request does
    python build.py           # and write store.json and zips/

Needs TeknoArcade itself, whose own rules an addon is checked with: pip install git+https://github.com/LonewolfRepo/TeknoArcade"""
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

from teknoarcade import addons, themes
from teknoarcade.launcher import load_data

HERE = Path(__file__).parent
LIMIT = 25 << 20  # of one addon: the repository holds its zip too


def problem(a: addons.Addon) -> str:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", a.id):
        return "Name its folder with small letters, digits, dots and dashes only."
    if addons.builtin(a.id):
        return "TeknoArcade already comes with an addon in a folder of this name."
    if a.problem:
        return a.problem
    for key in ("author", "version", "description"):
        if not a.data.get(key):
            return f"It has no {key} in addon.yaml."
    if a.data.get("category") not in addons.CATEGORIES:
        return f"Its category must be one of {', '.join(addons.CATEGORIES)}."
    if sum(p.stat().st_size for p in a.folder.rglob("*") if p.is_file()) > LIMIT:
        return f"It is over {LIMIT >> 20} MB."
    return ""


def pack(folder: Path) -> bytes:
    """The folder's zip, the same bytes every time: an unchanged addon isn't an update."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_STORED) as z:
        for p in sorted(folder.rglob("*")):
            if p.is_file():
                z.writestr(zipfile.ZipInfo(p.relative_to(folder).as_posix()), p.read_bytes())
    return out.getvalue()


def entry(a: addons.Addon, sha256: str) -> dict:
    d = a.data
    e = {"kind": "addon", "id": a.id, **{k: str(d[k]) for k in ("name", "author", "version", "category", "description")}}
    e.update({k: d[k] for k in ("system", "game", "game_checksum") if d.get(k)})
    systems = load_data("systems.yaml")
    e["for"] = ", ".join(a.games or [systems[s]["name"] for s in a.systems]) or "every game"  # for the website
    if d.get("theme"):
        e["theme"] = {k: d["theme"][k] for k in themes.COLORS}
    return {**e, "url": f"zips/{a.id}.zip", "sha256": sha256}


def main(check: bool) -> int:
    found = [addons.read(d) for d in sorted((HERE / "addons").iterdir()) if d.is_dir()]
    bad = [(a, why) for a in found if (why := problem(a))]
    for a, why in bad:
        print(f"addons/{a.id}: {why}")
    if bad:
        return 1
    print(f"{len(found)} addons, all good.")
    if check:
        return 0
    zips = HERE / "zips"
    zips.mkdir(exist_ok=True)
    entries = []
    for a in found:
        data = pack(a.folder)
        (zips / f"{a.id}.zip").write_bytes(data)
        entries.append(entry(a, hashlib.sha256(data).hexdigest()))
    for old in zips.glob("*.zip"):
        if old.stem not in {a.id for a in found}:
            old.unlink()
    (HERE / "store.json").write_text(json.dumps({"format": 1, "name": "TeknoArcade Community", "entries": entries}, indent=2) + "\n",
                                     encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv[1:]))
