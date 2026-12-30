# TeknoArcade Community Addons

**[See the addons](https://lonewolfrepo.github.io/TeknoArcade-Addons/)** · **[Submit yours](https://github.com/LonewolfRepo/TeknoArcade-Addons/issues/new?template=addon.yml)**

The addons in this repository are the community store of [TeknoArcade](https://github.com/LonewolfRepo/TeknoArcade):
menu themes, button layouts, cheats, patches and pictures that people made for it.

## Use This Store

In TeknoArcade: Settings > Games > Addons > Addon Store > Your Stores. Type this address and choose Add This Store:

    https://raw.githubusercontent.com/LonewolfRepo/TeknoArcade-Addons/main/store.json

## Add Your Addon

1. Make it and try it on your own TeknoArcade first. In a game's Addons page, Make An Addon For This Game creates its
   folder; [docs/addons.md](https://github.com/LonewolfRepo/TeknoArcade/blob/main/docs/addons.md) lists all it can change.
2. Zip its folder and send it with the [form](https://github.com/LonewolfRepo/TeknoArcade-Addons/issues/new?template=addon.yml).
   In a few minutes you get an answer: all good, or what to fix. For an update, use the form again with the same name
   and a higher version.

If you know GitHub, you can send a pull request instead:

1. Put the folder in `addons/`, named with small letters, digits and dashes, such as `addons/red-armor/`. In its
   `addon.yaml`, fill in `name`, `author`, `version`, `category` and `description`.
2. Send a pull request with only that folder. A check tells you within a few minutes if something needs a fix.
   Leave `store.json` and `zips/` alone: they are made when the pull request is merged.

A theme is the easiest start, `addons/my-theme/addon.yaml`:

    name: My Theme
    author: Your Name
    version: "1.0"
    category: Look And Sound
    description: What it looks like, in one sentence.
    theme: {background: "#0b1a2c", surface: "#1d3a5c", accent: "#0f766e", accent_end: "#2563eb"}

The colors must be dark enough for the menu's white text; the check says which one isn't.

## What Can Be In Here

- Your own work, or work its maker lets you share. Say in `description` whose it is when it isn't yours.
- No games, and no parts of games: no ROMs, dumps, BIOS files, or pictures and music taken from a game. A patch
  (.ips, .bps, .ups) holds only the changes, and is fine.
- Nothing that gets around a copy protection, a license or a disk or dongle check.
- No programs. TeknoArcade refuses them.

A person looks at every addon before it is listed.

## For The Admin

- Each addon waits as a pull request. Look at **Files changed**, then **Merge** (it is listed within minutes) or **Close**.
- One-time setup: Settings > Actions > General > **Allow GitHub Actions to create and approve pull requests** (for the
  form), and Settings > Pages > Deploy from a branch, `main`, `/ (root)` (for the website).
- `python test_submit.py` checks the form's code.

The website's icons are from [Material Design Icons](https://pictogrammers.com/library/mdi/) (Apache 2.0).
