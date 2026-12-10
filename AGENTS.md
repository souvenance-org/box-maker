# box-maker

A skill (Markdown and Python only) that researches a topic and writes a Souvenance Box as a `.mem`. `SKILL.md` is the
skill, `reference/spec.md` the spec it fills in, `scripts/build_box.py` builds and checks the Box.

- The format is `../box-fixtures/Format.md`; where this repository differs, that one is right.
- After changing `build_box.py`, rebuild the sample and run the app's test of it:
  `python3 scripts/build_box.py sample/sample.json sample`, then in `../Souvenance/Packages/BoxesCore`
  `swift test --filter BoxMakerTests`.
- `../Souvenance/Scripts/birds-box.py`, `elements-box.py` and `box_extras.py` import `build_box`: keep its names.
- Standard library only. This repository is public.
