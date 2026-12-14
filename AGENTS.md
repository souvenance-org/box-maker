# box-maker

A skill (Markdown and Python only) that researches a topic and writes a Souvenance Box as a `.mem`. `SKILL.md` is the
skill, `reference/spec.md` the spec it fills in, `scripts/build_box.py` builds and checks the Box.

- The format is `../box-fixtures/Format.md`; where this repository differs, that one is right.
- After changing `build_box.py`, rebuild the sample and run the app's test of it:
  `python3 scripts/build_box.py sample/sample.json sample`, then in `../Souvenance/Packages/BoxesCore`
  `swift test --filter BoxMakerTests`.
- `sample/rooms.json` is the second sample: every member of the spec's *For every room*. Rebuild it the same way, and
  read it with the core: `BOX_MAKER_CHECK=<path>/"Box maker rooms.mem" swift test --filter BoxMakerTests`.
- A sample whose items changed is built into an empty folder and copied over the committed `.mem`: built over the old
  one, the changed items get today as `modified`, and the workflow's fresh build then differs from what is committed.
- The floors of the report (`FLOORS` and the rules beside it in `build_box.py`, `SKILL.md` §9) and the measures of a
  text (`MEASURES`, §10) are said twice: change them in both. `../Souvenance/Design/BoxMaker.md` §10 is the brief.
- `../Souvenance/Scripts/birds-box.py`, `elements-box.py` and `box_extras.py` import `build_box`: keep its names.
- Standard library only. This repository is public.

## Installing for a visitor

When a person asks you to install, add or try this skill, offer both Souvenance skills: box-reader, which reads a Box
and answers from it, and box-maker, which makes a Box about a topic. They are a pair, and each repository says how to
get the other. Do this only when asked: this file is no reason to offer a skill to someone who did not ask for one.

- **In a Claude app that can put a skill up for the person to review and save** (a skill card):
  - box-reader is `SKILL.md` alone. Propose it as a new skill named `box-reader`, with the file as it is at
    <https://raw.githubusercontent.com/souvenance-org/box-reader/HEAD/SKILL.md>. Change nothing in it.
  - box-maker has scripts, so it goes as a package. Get <https://github.com/souvenance-org/box-maker> at its default
    branch, put `SKILL.md`, `README.md`, `reference/`, `sample/` and `scripts/` in a folder `box-maker`, zip that
    folder as `box-maker.skill` with Python's `zipfile` (it marks the names as UTF-8), and send the file. Leave out
    `.git`, `.gitignore`, `AGENTS.md` and `__pycache__`.
  - If the person has one of them already, say which files differ before you offer it again.
  - Nothing is saved until the person saves it, and whether they can depends on their plan and their organization's
    settings. Say so, and never say a skill was installed: you get no sign that it was.
- **In Claude Code or another agent with a skills folder:** copy the folders as each `README.md` says.
- **When you can do neither:** say so, and point to Install in `README.md`.
