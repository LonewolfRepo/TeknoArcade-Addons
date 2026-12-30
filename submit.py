"""Turns an addon sent with the form (an issue) into a pull request, or answers what to fix. Run by submit.yml.

What was sent is only read, never run: the zip is unpacked and checked by TeknoArcade's own code."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

import yaml

import build
from teknoarcade import addons
from teknoarcade.launcher import LaunchError

FILE = re.compile(r"https://github\.com/user-attachments/files/\d+/[\w.%-]+\.zip")
FIELDS = {"Name": "name", "Kind": "category", "Version": "version", "What Does It Do?": "description"}


def run(*args: str) -> str:
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, text=True, cwd=build.HERE).stdout.strip()


def answers(body: str) -> dict:
    """The form's answers by the label of their field."""
    parts = re.split(r"^### (.+?)\s*$", body.replace("\r", ""), flags=re.M)
    out = {}
    for label, text in zip(parts[1::2], parts[2::2]):
        out.setdefault(label, text.strip())
    return out


def plain(text, limit: int = 200) -> str:
    """Someone's text as code, so that it can't mention people, link or show pictures."""
    return "`" + (re.sub(r"[`\s]+", " ", str(text)).strip()[:limit] or " ") + "`"


def download(url: str, to: Path) -> None:
    with urllib.request.urlopen(url, timeout=60) as r:
        data = r.read(build.LIMIT + 1)
    if len(data) > build.LIMIT:
        raise LaunchError(f"The zip is over {build.LIMIT >> 20} MB.")
    to.write_bytes(data)


def receive(body: str, sender: str, root: Path) -> addons.Addon:
    """The addon that was sent, checked, in a folder in root. A LaunchError says what to fix."""
    form = answers(body)
    link = FILE.search(form.get("Your Addon's Zip File", ""))
    if not link:
        raise LaunchError("There is no zip file. Drop it on the form's zip field and wait until its link appears.")
    if body.lower().count("- [x]") < 2:
        raise LaunchError("Tick both boxes at the end of the form.")
    fields = {key: re.sub(r"\s+", " ", form.get(label, ""))[:300] for label, key in FIELDS.items()}
    aid = re.sub(r"[^a-z0-9]+", "-", fields["name"].lower()).strip("-")[:64].strip("-")
    if not aid:
        raise LaunchError("Its name needs at least one letter from A to Z or a digit.")
    archive, folder = root / "sent.zip", root / aid
    download(link[0], archive)
    try:
        addons.unpack(archive, folder)
    except LaunchError:
        raise
    except Exception:  # whatever a broken zip does
        raise LaunchError("The zip file can't be opened.") from None
    a = addons.read(folder)
    if a.data:  # the form's answers go before the file's
        wanted = {**a.data, **fields, "author": a.data.get("author") or sender}
        if wanted != a.data:
            (folder / "addon.yaml").write_text(yaml.safe_dump(wanted, sort_keys=False, allow_unicode=True), encoding="utf-8")
            a = addons.read(folder)
    if why := build.problem(a):
        raise LaunchError(why)
    return a


def summary(a: addons.Addon, sender: str, number: int, old: addons.Addon | None) -> str:
    files = [p for p in sorted(a.folder.rglob("*")) if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    parts = [addons.PARTS[p] for p in addons.PARTS if any(p in x.parts for x in [a, *a.options])]
    lines = [f"Sent in by @{sender}. Closes #{number}.", "", plain(a.data["description"], 300), ""]
    if old:
        lines += [f"> [!WARNING]\n> This replaces {plain(old.name)} version {plain(old.data.get('version'))} by "
                  f"{plain(old.data.get('author'))}. Is it from the same person?", ""]
    if "memory" in a.parts or any("memory" in o.parts for o in a.options):
        lines += ["> [!WARNING]\n> It changes a running game's memory. Make sure it doesn't get around a copy protection.", ""]
    lines += ["| | |", "|---|---|", f"| What It Changes | {', '.join(parts)} |",
              f"| For | {plain(', '.join(a.games) or ', '.join(a.systems) or ('The menu' if a.data.get('theme') else 'Every game'))} |",
              f"| Author | {plain(a.data['author'])} |", "| TeknoArcade Opens It | ✅ No mistakes in addon.yaml |",
              f"| No Programs | ✅ {len(files)} files, {max(1, size >> 10)} KB |",
              "| Sender's Promise | ✅ May share it, no game content |"]
    if a.data.get("theme"):
        lines.append("| Colors | " + " ".join(f"`{a.data['theme'][k]}`" for k in build.themes.COLORS) + " |")
    lines += ["", "**Approve:** Merge pull request. **Decline:** Close pull request, with a comment that says why.", "",
              "Look at the files under Files changed first: the check finds mistakes, not whose work it is."]
    return "\n".join(lines)


def main() -> int:
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    issue = event["issue"]
    number, sender = int(issue["number"]), issue["user"]["login"]
    say = lambda text: run("gh", "issue", "comment", str(number), "--body", text)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            a = receive(issue["body"] or "", sender, Path(tmp))
        except LaunchError as e:
            say(f"This needs a fix: {plain(e, 400)}\n\nEdit your message above, and it is checked again.")
            return 0
        place = build.HERE / "addons" / a.id
        old = addons.read(place) if place.is_dir() else None
        text, title = summary(a, sender, number, old), f"Add {a.name} {a.data['version']}"
        title = re.sub(r"[\s\[\]#@]+", " ", title)[:120]  # no "[skip ci]", "fixes #1" or mentions
        branch = f"addon/{number}"
        run("git", "checkout", "-q", "-B", branch)
        if old:
            run("git", "rm", "-rq", f"addons/{a.id}")
        place.parent.mkdir(exist_ok=True)
        shutil.copytree(a.folder, place, dirs_exist_ok=True)
    run("git", "add", "-f", f"addons/{a.id}")
    if not run("git", "diff", "--cached", "--name-only"):
        say("This is the same as what is in the store already.")
        return 0
    run("git", "commit", "-q", "-m", title)
    run("git", "push", "-q", "-f", "origin", branch)
    if there := run("gh", "pr", "list", "--head", branch, "--state", "open", "--json", "number", "--jq", ".[0].number // empty"):
        run("gh", "pr", "edit", there, "--title", title, "--body", text)
    else:
        run("gh", "pr", "create", "--head", branch, "--base", "main", "--title", title, "--body", text)
    say("All good! Now a person looks at it. It is in the store once they approve it.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
