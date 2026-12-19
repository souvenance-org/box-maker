# Three Boxes to try the skill with

Ask for these three after a change to `SKILL.md`, and in an agent the skill has not run in yet. They are run by
hand. Two runs never give the same Box, so nothing here compares one Box with another, or one agent's with
another's: what is checked is what the skill and the build promise.

Between them they cover the three kinds, three levels, two sizes, two languages, the open web and a page the user
gives.

## The requests

Send the request as it stands, then give the answers when the skill asks (`SKILL.md` §1).

| | Request | Who learns | What for | Size, language | Sources |
|---|---|---|---|---|---|
| 1 | Make a Box about Dutch Golden Age painting. | upper secondary | reference | small, English | none, the open web |
| 2 | Make a Box for a first course in statistics. | bachelor | course | medium, English | the contents page of an open textbook, pasted |
| 3 | Maak een Box om tuinvogels te tellen. | lower secondary | collection | small, Dutch | none, the open web |

## Every run

How it asks and waits:

- [ ] It asks the four questions in one round, and none that the request answered (§1).
- [ ] It shows the model with "Shall I fill the Box?" in the same message, and writes no thing before the answer
      (§3, §4).
- [ ] Told "no", it builds the model alone and stops (§4). Try this once, on any of the three.
- [ ] It hands over the `.mem`, the counts, what each room got, the sources, and what it left out or could not
      confirm (§8).

What it built. Run these yourself on the spec it hands over, whatever the agent says it ran:

- [ ] `python3 scripts/build_box.py --strict model.json part1.json … <out-dir>` builds, with no room under its floor
      and no text under its measure.
- [ ] In `../box_cli`: `python -m box_cli validate "<the .mem>"` passes.
- [ ] The `.mem` opens in Souvenance as a Box.

What it says. Take five facts with a date or a number:

- [ ] Each is on the page that its source names, not only on the site.
- [ ] None was written from memory: what was not found is left out (§2).
- [ ] The notes read at the level asked, and reach their length by explaining, not by saying a thing twice (§10).

## In each

**1. Golden Age painting**

- [ ] The pictures are of the period, and each carries its maker, its license and its page (§5, step 3).
- [ ] No thing is related to its own picture.
- [ ] The Timeline and the Map have real days and places, none put there to reach a floor (§9).
- [ ] The canonical painters and works are there, with variety to compare: not ten paintings by one painter (§5,
      step 1).

**2. Statistics**

- [ ] It read two or three syllabi before choosing concepts, and each concept cites one (§2).
- [ ] *Builds on* has no circle, and the lessons follow it (§3).
- [ ] Every figure in a worked example, an article or a lesson is held by a `check`, or by the script it names at
      hand-over (§5, step 6). Compute two of them again.
- [ ] The Box goes `without` the Map, and Start here says so (§9).
- [ ] The report's Ask › Learn line counts every concept, exercise and mistake, and the *builds on* relations (§3).
- [ ] No concept is there that no syllabus has, however well known (§2).

**3. Tuinvogels**

- [ ] It offers Dutch first, and the whole Box is in Dutch: the classes, the relation words, the property names, the
      guide, and "geraadpleegd" in each source's note (§1, §2).
- [ ] Data offers **New** for the class the learner collects into (a count, an observation).
- [ ] One class has members to compare in Charts, each with a choice and two amounts that a source gives (§5,
      step 6).
- [ ] It builds with `--strict` on Start here alone: a collection is not held to lessons or exercises, and none are
      added to fill a room (§9).

## Write down

The date, the agent and its model, the commit of this repository, and each line above that failed, with the
sentence of `SKILL.md` that should have held it.
