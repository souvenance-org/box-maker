---
name: box-maker
description: Make a Souvenance Box (.mem) for any topic, a domain model or course material for teaching, researched on the web with every fact cited. Use when the user asks to make, build or generate a Box, a .mem, a domain model, an ontology, a knowledge graph, a lesson series or course material for Souvenance, or asks for a Box about some topic.
---

# Box maker

You make one Souvenance Box about a topic: classes, the relation words and typed properties a domain needs, the
things themselves (people, events, places, records, tables, notes), relations between them, sources, and a guide
with lessons. You write a **spec** (`reference/spec.md`); `scripts/build_box.py` turns it into the `.mem` and refuses
a spec that would make a broken Box. Never write sidecars, ids or zips yourself.

Three things decide whether it is a good one: its model is of what the Box is for, and a course's of *learning* the
topic (§3), every room of the app gets something (§9), and every text is written for the level asked (§10). A Box with
one sentence a thing and one property is a list, however many things it has.

## 1. Ask, once

Without a topic, ask for it first, in a sentence. Then ask these four in a single round (AskUserQuestion takes at most
four), skipping what the user already said:

- **Who learns from it:** the level of education, by ISCED 2011. Offer primary, lower secondary, upper secondary and
  bachelor's; another (vocational, master's, doctoral, professionals, the general public) they type. It decides what
  belongs in the Box and how every text reads (§10), so never guess it. It is the Box's `level`.
- **What it is for:** a course (lessons in order), a reference model of the domain, a template to collect
  observations into (fieldwork, a lab, a family history), a talk, or a research question to answer. It is the Box's
  `kind`: `course`, `reference`, `collection`, `talk`, `research`. Offer the four that fit the request best; the
  fifth they type. Never make a course because nobody said. For a talk ask in the same question how many minutes, and
  for research what the question is, unless they said (§5a).
- **How big, and in which language:** small (about 25 things), medium (about 75), large (about 200). Offer the
  user's languages: the one they write to you in first, then the others they have shown (the language of the pages
  they gave or of the topic's own sources, their system's language), as options such as "Large, English" and
  "Large, Dutch". The whole Box is written in the language they pick: titles, notes, relation words, property names
  and the guide.
- **Your sources:** "Paste the web pages I should use, one per line: an overview to follow (a museum's list of
  artists, a syllabus, an archive's index) or pages with the facts. Or none: then I use the open web and Wikidata."
  Ask it as its own question, with the options *None, use the open web* and *I'll paste URLs*; when the user picks
  the second, wait for the list in their next message. For a course, say that a syllabus, an exam programme or the
  contents of the textbook is the best page to give.

## 2. Research

- Find what the domain *is* before what is *in* it: its kinds of things, how they relate, what is measured about them.
- **For a course, the syllabus before the facts.** Find three statements of what is taught at that level, two at
  least: the curriculum or exam programme of the user's country, the contents of an open textbook (OpenStax,
  Wikibooks), a university's course page. What most of them have is the **core**, and so is what the user asked for
  by name; what only one of three has is an **extension**; what none has is not in the Box, however well known it
  is. Where two syllabi differ on a topic, a third decides: one book that leaves the box plot out does not make it
  an extension. The first syllabus is the main one: its order becomes Week and Chapter, and a concept it lacks gets
  the chapter of the syllabus that has it, named ("OpenIntro 2.1"). Each is a source (a `link`) that the concepts cite.
- **The user's URLs come first.** Read each with `python3 scripts/sources.py <url> --links --accessed <word>` (the
  word for "accessed" in the Box's language: *geraadpleegd*, *abgerufen*). An overview page gives `links`: follow the
  ones about things in the topic (pick from them when choosing the cast) and read those pages too. Where a user's page
  and the web disagree, use the user's and say so in the item's note.
- A page that the helper gets no text from (it is built by script, or refuses robots) often has open data behind it:
  look for the site's API, Linked Data, IIIF or a CSV download (the Rijksmuseum has `data.rijksmuseum.nl`), else tell
  the user which pages could not be read. Read at most one page a second from a site. `sources.py` sets `warning`
  when the page is a script's template.
- **A source must fit the topic.** Read each user page's description first. One about another subject or period (a
  Van Gogh collection for the Golden Age) is not used: tell the user, and ask whether they meant another page.
- Then structured sources: Wikidata (`https://www.wikidata.org/wiki/Special:EntityData/<Q-id>.json`) for dates,
  coordinates, "instance of" and "subclass of"; then encyclopedias, official and academic pages. Use the user's own
  material first when given.
- **Annotate every source.** Every fact a teacher might check gets a source: a `link` item, cited by the items that
  use it (`cites`). Cite the page the fact is on (the artist's page, the object's page), not the site's home page;
  `sources.py` prints that page's link item, with `note` "<site> · <page title> · <accessed> <date>". Key it
  `source-<site>-<thing>` so one site's pages group together. An overview page the user gave is a link item too, related
  to the pages followed from it. An image from a site other than Commons carries the maker, the license or rights
  statement as the site gives it, and the site in `note`, the object's page in `url`.
- **Names in the Box's language.** A thing with a Wikidata item takes the item's label in that language ("Brazilië"
  in a Dutch Box, not "Brazil"); a relation word and its inverse are both in it, never an English inverse beside a
  Dutch word.
- Write down what you could not confirm. Leave a value out rather than guess one. A source that did not answer (a 429,
  a time-out) has not said that a thing is unknown: wait and ask again before you leave the thing out.
- Write a plain hyphen, never an en dash or em dash: "1969-1972", "Hadley-Apennine", and "--" where a dash sets a
  phrase apart. Names become file names, and a dash outside ASCII travels badly in a zip. The build replaces any that
  slip through, but not in a URL.

## 3. Show the model, and wait

Before you write any instance, show the user the model in a compact form and ask for changes:

- the classes as a tree (`kindOf`),
- the relation words: `label` / `inverse`, domain → range,
- the properties per class: name, type, unit, required,
- how many of each class you plan, and the lessons' titles if it is a course,
- what each room gets (§9): which class is the one to compare in Charts, where the days and the places come from,
  and which room the Box goes `without`.

This is the step that decides the quality of the Box. Keep classes to what a learner can tell apart (about 3-10);
prefer a word with a domain and range over `related`; a number goes in a property, not in a note; a list of things is
relations, not a property.

**A course has a model of learning it.** Start from these classes and add the one to three the field itself needs
(an art course adds Painting and Movement; a statistics course only the class of its data set's rows). Translate the
names into the Box's language.

| Class | Its members | Properties | Words |
|---|---|---|---|
| Concept | what must be understood: a `record` | Week, Chapter, Core (yes or no), Symbol, Formula, Understood (yes or no, preset no: the learner's own tick) | *builds on* / *is needed for* (transitive), *is confused with* (symmetric), *is computed from*: each from a Concept to a Concept |
| Method | a Concept that is a procedure (`kindOf` Concept) | Steps | |
| Worked example | one calculation or case, done in full: a `record` | Given, Result | *shows* a Concept, *uses* a Data set |
| Exercise | a question with its answer: a `record` | Question, Answer, Difficulty (a choice) | *practises* a Concept |
| Common mistake | what goes wrong, and why: a `record` | Mistake, Correction | *goes wrong in* a Concept |
| Person | who the idea is from: a `person` with a day and a portrait | | *introduced* a Concept |
| Data set | a table to compute on: a `data` item whose `rows` names the class of the field its rows are records of | | |

**Learn knows a course by its names.** Ask › Learn deals the concepts, exercises and mistakes as cards, and finds them
by these names alone: Understood, Week, Core, Symbol, Formula, Steps, Question, Answer, Mistake, Correction, *builds
on* and *is confused with*. Take each from `reference/course-names.json` in the Box's language, to the letter, never a
translation of your own. For a language that is not in that file keep these twelve in English, and tell the user. Give
each *builds on* and *is confused with* a `note` on why, or on what tells the two apart: Learn asks exactly that.

A property's name is one row in the whole Box: two classes with the same kind of value under one name share it, and
it can then be required of neither. So a worked example has a Result and an exercise an Answer.

*Builds on* is the spine: every concept builds on another or starts a chain, never in a circle, and the lessons
follow it. It is what lets a learner ask what rests on a concept they have not understood yet.

## 4. Ask: shall I fill the Box?

Ask **"Shall I fill the Box?"** in the same message as the model (§3), so that one answer covers both: the changes
they want, and yes or no. No: build the model alone (classes, words, properties, the guide, a record or two per class
so Data offers **New <class>**) and stop. Yes: fill it as below. Ask again only when their changes change what is
filled.

## 5. Fill it

1. **The cast first.** Write `model.json` (box, date, classes, relations, properties, guide) and a cast: every thing the
   Box will hold, as `key`, title and class, at the planned counts. Choose what a learner at that level should meet:
   the canonical ones first, then enough variety to compare (not ten paintings by one painter). Keys are short and
   stable (`rembrandt`, `night-watch`). For a course the concepts are the syllabus (§2), and the planned count is a
   ceiling, never a number to reach: one concept for a series (Percentile, with the quartiles as examples in its
   article) and three members of it at most; no thing made by joining two terms that no source names; no thing
   without a source; an extension for one concept in five at most. Every Box, not only a course, keeps to these
   (they are the app's quality gates, Souvenance's `Design/QualityGates.md`):
   - **A thing is one thing a source names.** A kind of thing is a subclass or a choice, not a member ("Coffee
     plantation in the shade"). A title built from a class's name around a real thing is that thing ("Coffee
     plantations in Brazil", in Country, is Brazil). Never a name made up to fill a class: a person's name where no
     person belongs ("Lars Bakker" as a plantation) is invented, however plausible.
   - **Each thing is what its class is.** Where it has a Wikidata item, its "instance of" (P31) or occupation (P106),
     or a kind of those (P279), is the class's own item: Peru is no shrub, "Coffee" (the drink) no company, "Jan" (a
     given name) no consumer. A thing is in one class; an item named twice is one thing.
   - **Relations that answer the question.** Take only the Wikidata relations that help with the Box's question, and
     keep the supporting ones (not about the question itself) under a sixth of the relations. A word that joins
     nearly every pair of its classes ("diplomatic relation" between all producing countries) says nothing of any one.
2. **Fill in parts.** Split the cast by class into parts of about 30-50 things (`people.json`, `works.json`,
   `places.json`, `events.json`, …); with subagents available, fill the parts in parallel, each given the model, the
   whole cast and `reference/spec.md`. A part writes only its own items, and edges from its items to any key in the
   cast, never to a key outside it. Each fact from a source; values not found are left out, not guessed.
   - **Every number and date has its source,** a unit where one applies, and a year where it changes over time.
     When a value comes from another page than the thing's own source, cite it for that value: a `cites` edge with
     `properties` (`property`, `address`, `read`, `year`; `reference/spec.md`).
   - **The source's precision:** a year the source gives is a year, never 1 January of it.
   - **Coverage:** a property is filled for two members of its class in five (40%) or more (in a class of one or
     two, for at least one), no class is empty, and a class with members has a property to compare them by;
     otherwise look once more, then take the property or class out.
   - **Plausible:** a number far from the rest of its class is read again at its source (a unit's mistake), and a
     symmetric word is told once a pair. Where two sources differ, the note gives both, each with its source.
3. **Images.** From Wikimedia Commons (`scripts/commons.py search "<query>"` to choose, `files` for known names; when
   the search says Commons is busy, a thing's Wikidata item names its picture, P18, and `files` takes that name), and
   other sources with a direct JPEG or PNG link. Licenses are the user's responsibility; still carry each image's
   author, license and page (`note`, `url`) so the user can judge. A fair sample covers the topic at the audience's
   depth, not every item:
   - about one image for every three to four things: small Box 8-12, medium 20-30, large 50-70;
   - the things a learner must *see* get one: an artwork, a building, a portrait of a key person, a map or a city
     view of the period, a document, an object; abstractions and minor figures get none;
   - prefer images of the period (paintings, maps, prints) to modern photos, and the museum's own scan when Commons
     has several;
   - an item with an image shows it: `"picture": "<image key>"`. Do not also relate the image to that item: the face
     ties them, and the relation would read "The Night Watch ↔ The Night Watch" (the build drops it). Width 1280 for artworks and maps, 800 for portraits, keeps a large Box near 30-60 MB.
4. **Tables** where the domain has numbers worth comparing (populations, fleet sizes, prices), each citing its source.
5. **Texts, in three layers,** each at the level's measure (§10):
   - a **note** on every thing: what it is, why it matters here, one example. Not a dictionary line, not only the
     thing's title or its values again, and not the same opening as a fifth of the other notes ("An example is"). A
     row of the data set needs none: its values say what it is, and a note that repeats them says nothing.
   - an **article** for every core concept (a `note` with `"format": "rtf"`, `about` the concept): what it is · how it
     works or how to compute it, step by step · a worked example with the Box's own numbers · when to use it and when
     not · the common mistake · what it builds on and what builds on it. Written from the sources it cites.
   - the **lessons** (§7).
6. **A class to compare, and a data set.** Charts and Statistics draw records, so one class has members that
   compare: a choice and two amounts each (§9). Where the things themselves have no amounts (a course on statistics,
   on grammar), add a real open data set (a statistics office, Eurostat, Our World in Data, PubChem, Wikidata): the
   file as a `data` item that cites its source, its rows as records of a class that the table names (`rows`). Rows
   are for Charts and Statistics: they are not counted in Connect or in Sources, and their notes are not measured.
   **Compute, never recall:** every figure that a worked example, an article or a lesson gives is the result of code
   you ran on that table. What the build can compute goes into `checks`: a count, a sum, a mean, a median, a
   quartile, the smallest and the largest, a deviation, the most and the least, one value. What it cannot (an
   interval, a t, a p) is held by a script of your own, kept beside the spec and named at hand-over.
7. **Rules, sentences and questions** from what the Box now holds: defined classes (Data › Rules) for the groups a
   learner should be able to name, `sentences` and `never` for what holds of every member (Model), `questions` for
   Ask that the lessons point to.
8. **The Stack and the film:** eight to twelve Sheets that tell the Box as a talk would (a cover, words, things side
   by side, a Sheet that goes to the chart, an end with a question), and six pictures for the film.
9. **Checks:** every count, largest, first and figure that a text states and the build can compute (step 6), as a
   `check`. A text names only what the Box has: whatever a lesson, an article or a Sheet names as an example, ranks
   or compares is a thing of the Box with the value it is ranked by, else the sentence goes ("Iceland and Denmark
   drink the most coffee" in a Box without Iceland). The build does not see this: read each text for it.

## 5a. A talk, and a research question

The rest of this skill holds for both, the floors too. What differs is what is made first.

**A talk** is its Stack, and the Box stands behind it for the questions from the audience.

- Write the Stack first: a cover, the points, an end. About 5 Sheets for 5 minutes, 8 for 10, 12 for 20, 20 for 40, in
  place of the numbers of §5 step 8. Where that is under the Stack's floor, say so in `without`.
- A Sheet says one thing and shows what it is about; the words to say aloud are a `lesson` a point, in the same order,
  about 130 words a minute over the whole talk. The build does not hold them to a lesson's measure (§10).
- Then the things the Sheets lean on, each with its source, and then the rest of the Box around them.
- No weeks, no exercises, no course classes.
- Where it is the user's own story (a grandfather's journey), what happened is theirs: ask, and leave open what they
  have not told. Never write it for them.

**Research** holds what is to be settled, not what you think is true.

- The question is the first line of Start here. First make a class Question (in the Box's language): four to eight
  smaller questions that a source has to settle first, the most important first, as records with **Where to look**,
  **Answer**, **Checked** (yes or no, always no: only the user ticks it) and a `cites` to the source of an answer.
- An Answer is what a source says. One no source settles stays empty, and the first of `questions` asks for those
  (`{"property": {"name": "Answer", "op": "empty"}}`), when there are some and not all.
- Nothing from memory, notes and relations included: a thing no source names is left out, and hand-over names it.
- The guide has three parts: the question, what the sources say, what is left to check.
- A floor the sources cannot fill is a room to go `without`, with that reason. If they support twelve things, the Box
  has twelve.

## 6. Build, fix

0. **Check what is unconfirmed.** Each part reports the facts it could not tie to a source; a fact "from memory" is
   one of them. Look each up (Wikidata, then an encyclopedia page via `sources.py`) and correct or cite it, or take it
   out. Where the user gave a source, compare the parts' facts with it (dates, places, titles) and resolve differences.
1. Run `python3 scripts/build_box.py model.json part1.json … <out-dir>`. A refusal names the key and the reason: fix
   the spec and run again. Do not loosen a domain to make a refusal go away unless the model was wrong.
2. Use `{"loose": true}` only for a loose end you leave on purpose, as an exercise.
3. Read the report the build prints: what each room gets (and for a course what Learn finds in it), and the texts
   shorter than the level asks. Fill what is under its floor (§9), or say `without` and why. Never pad to pass: a place invented for the Map is worse than no
   Map, and a text made longer by saying things twice is worse than a short one.
4. Read the doubts (`doubt:` lines): each is what a quality gate of the app would take out. Fix the spec, or say at
   hand-over why it stays.
5. Build the Box you hand over with `--strict`: it refuses a Box with a room under its floor or a text under its
   measure. The line of counts says what was written (rules, sentences, questions, Sheets, checks held).

## 7. The guide

- **Start here:** what the Box is about, for whom, what is in it, and how to walk through it in Souvenance: Home
  keeps the shelves and the Timeline, **Connect** shows the graph (tap a thing to recenter, follow a word), **Data**
  shows the same relations as a table and each class's records, Search finds a path between two things.
- **Lessons** (for a course): 4-8, in the order of *builds on*, each with a learning goal in its first line, an
  explanation at the level's length (§10) that teaches and does not list what is in the Box, a task in one room of
  the app (sort this table, draw this chart, follow this word, ask this question, answer a round in Learn), two or
  three questions that the
  Box answers, and `uses` naming the items it is about. Between them the lessons visit every room the Box has
  something in. A last lesson can ask the learner to fix the loose end or add one record with Data's **New <class>**.

## 8. Hand it over

Tell the user where the `.mem` is, the counts the script printed, what each room got and which the Box goes without,
the sources used, and what you left out or could not confirm, and the script that holds the figures the build cannot. Opening the `.mem` on an iPhone, iPad or Mac (AirDrop,
Files, Mail) unpacks it as a Box; building again from the same spec updates that Box. Build into the same folder as
before: the script compares with the `.mem` there to mark what changed, and the app takes only what is marked.

The `.mem` has no RO-Crate and no viewer inside: the app needs neither. Where it must read without the app,
`box-cli export <the .mem> --in-place` adds them (github.com/souvenance-org/box_cli).

## 9. Every room gets something

The app shows one Box in many rooms. Plan for each when you make the model (§3); the build counts them (§6) and
`--strict` refuses a Box under a floor. Small is about 25 things, medium about 75, large about 200. The numbers were
set on the Elements example Box, which passes as a large one, and again on the first course the skill made to them.
The rows of a table (§5) are counted in Charts only.

| Room | Gets | Small | Medium | Large |
|---|---|---|---|---|
| Home › Story | Start here, and for a course its lessons | 4 | 6 | 8 |
| Home › Notes | for a course, its articles: one for every core concept | 8 | 20 | 40 |
| Home › Gallery, the cover | pictures | 8 | 20 | 50 |
| Timeline | things with a day of their own (a birth, a discovery, an event) | 3 | 6 | 12 |
| Home › Map | places | 3 | 8 | 15 |
| Connect | relations between things, not counting "is a", "cites" and "explains": as many as there are things, and one thing in fifty at most with none | | | |
| Data › Records | every class of five records or more has two properties that four in five have | | | |
| Data › Charts, Statistics | members of the class to compare, each with a choice and two amounts | 12 | 20 | 30 |
| Data › Records, a table | `data` items | 1 | 2 | 2 |
| Data › Rules | defined classes, each with some members and not all | 2 | 4 | 6 |
| Model › Sentences | `sentences` | 2 | 3 | 3 |
| Ask | `questions`, each finding some and not all | 4 | 6 | 8 |
| Ask › Learn | for a course: concepts with Understood, exercises, mistakes, *builds on*, under the names of §3 | some | some | some |
| Stack | Sheets | 8 | 10 | 12 |
| Film | pictures | 6 | 6 | 6 |
| Sources | nine things in ten cite one | | | |

`never` has no floor: say it of two kinds a learner could mix up (a metal is never a nonmetal), not of any two
classes it happens to be true of. A person is in the Box because the syllabus names what they introduced, never to
reach the Timeline's floor.

A room the topic has nothing for is left out on purpose and said so (`without`, and a line in Start here): a course
on statistics has no Map. Any Box but a course needs no lessons (a talk has its points, §5a) and no exercises; the other rooms count the
same.

## 10. Written for the level

The level decides three things: what is in the Box (§2: the syllabus of that level), which words explain it, and how
far a text goes. The words are counted in the Box's language.

| ISCED level | A thing's note | An article | A lesson | Words and notation | Questions ask to |
|---|---|---|---|---|---|
| 1 Primary | 1-2 short sentences | 60-100 words | 120-200 | everyday words; a new word explained where it first stands; no formulas; round numbers | find, count, name |
| 2 Lower secondary | 2-3 sentences | 120-200 | 200-350 | the subject's terms, each defined once; a formula said in words | find, compare, say why |
| 3 Upper secondary | 3-4 | 200-350 | 300-500 | the terms of the exam programme; formulas with every symbol named | apply, compare, predict |
| 4-5 Post-secondary, short-cycle | 3-4 | 250-400 | 350-550 | the trade's terms; the procedure, its tolerances and its norms | carry out, choose a method for a case |
| 6 Bachelor | 4-5 | 350-600 | 500-800 | the textbook's terms and notation; assumptions named; a worked example with real numbers | compute, interpret, choose and justify |
| 7-8 Master, doctoral | 4-6 | 500-900 | 600-1000 | the literature's terms; where sources disagree; what is open | criticise, design, find the gap |

- The general public, and a user who learns for themselves, read as upper secondary unless they say otherwise;
  professionals as bachelor, with the trade's terms.
- A term is defined where it first stands, and is a thing of the Box when a lesson needs it.
- What is above the level is an extension or is left out. A first-year course gets the arithmetic mean and the
  median, not the Heinz mean.
- The build holds the lower end of each measure; the upper end is yours to keep. It counts a sentence at an end mark
  and a space, unless a small letter follows ("e.g. the mean" is one sentence).
- Depth is not length. A text reaches its words by explaining, by an example and by the mistake people make, never
  by listing what is in the Box or by saying a thing twice.
- A formula is written as text ("x̄ = Σx / n"): a guide note shows no notation and no picture.
