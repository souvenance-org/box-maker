# Box maker

A Claude skill that makes a [Souvenance](https://sunshine-it.eu/souvenance/) Box about any topic: it asks who the Box
is for, shows you the model (the kinds of things, the words that relate them, the values they carry), and when you
say so fills it from the web and from pages you give it, with every fact cited and a sample of images from Wikimedia
Commons. The result is a `.mem` file: open it on an iPhone, iPad or Mac and it unpacks as a Box.

## Install

### With Claude

**[Add box-reader and box-maker to Claude](https://claude.ai/new?q=Install%20the%20box-reader%20and%20box-maker%20skills%20from%20https%3A%2F%2Fgithub.com%2Fsouvenance-org%2Fbox-maker)**

The link opens Claude with the request written for you. Send it, and Claude puts both skills up for you to save.
Nothing is added to your account until you save it. [box-reader](../box-reader) reads a Box and answers from it: the two go together.

If the link does not fill in the request, send Claude this:

> Install the box-reader and box-maker skills from https://github.com/souvenance-org/box-maker

If your Claude cannot read GitHub or offer skills, install by hand.

### By hand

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
| `sample/` | Two small specs that between them use every part of the spec, and the Boxes they make |

## Good to know

- Check the facts before you teach or publish them. Every item cites its source, so that is quick to do.
- Images carry their maker and license; whether a license fits your use is yours to judge.
- Building again from the same spec updates the same Box on a device rather than making a second one.

More for developers: <https://sunshine-it.eu/souvenance/developers/>
