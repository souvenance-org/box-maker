# Box maker

A Claude skill that makes a [Souvenance](https://sunshine-it.eu/souvenance/) Box about any topic: it asks who the Box
is for, shows you the model (the kinds of things, the words that relate them, the values they carry), and when you
say so fills it from the web and from pages you give it, with every fact cited and a sample of images from Wikimedia
Commons. The result is a `.mem` file: open it on an iPhone, iPad or Mac and it unpacks as a Box.

## Install

- **Claude Code:** unzip into `~/.claude/skills/` (every project) or `.claude/skills/` in a project, so that
  `~/.claude/skills/box-maker/SKILL.md` exists. Start a new session and ask for "a Box about …".
- **Claude apps (claude.ai, desktop):** Settings › Capabilities: switch on code execution and allow network access,
  then upload the zip under Skills.

The skill needs Python 3 (standard library only) and network access to Wikidata, Wikipedia, Wikimedia Commons and the
sites you give it.

## What is in it

| File | What |
|---|---|
| `SKILL.md` | The skill: the questions, the research rules, the model, filling, checking, handing over |
| `reference/spec.md` | The domain spec Claude writes, one JSON file or several parts |
| `scripts/build_box.py` | Turns the spec into the `.mem`; refuses a spec that would make a broken Box |
| `scripts/sources.py` | Reads a web page as an annotated source, and follows an overview page's links |
| `scripts/commons.py` | Finds images on Wikimedia Commons, with maker and license |
| `sample/` | A small spec that uses every part of the format, and the Box it makes |

## Good to know

- Check the facts before you teach or publish them. Every item cites its source, so that is quick to do.
- Images carry their maker and license; whether a license fits your use is yours to judge.
- Building again from the same spec updates the same Box on a device rather than making a second one.
