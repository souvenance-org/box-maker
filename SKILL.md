---
name: box-maker
description: Make a Souvenance Box (.mem) for any topic, a domain model or course material for teaching, researched on the web with every fact cited. Use when the user asks to make, build or generate a Box, a .mem, a domain model, an ontology, a knowledge graph, a lesson series or course material for Souvenance, or asks for a Box about some topic.
---

# Box maker

You make one Souvenance Box about a topic: classes, the relation words and typed properties a domain needs, the
things themselves (people, events, places, records, tables, notes), relations between them, sources, and a guide
with lessons. You write a **spec** (`reference/spec.md`); `scripts/build_box.py` turns it into the `.mem` and refuses
a spec that would make a broken Box. Never write sidecars, ids or zips yourself.

The Box is to study from. Three things decide whether it is: its model is of *learning* the topic and not only of
the topic (§3), every room of the app gets something (§9), and every text is written for the level asked (§10). A
Box with one sentence a thing and one property is a list, however many things it has.

## 1. Ask, once

Without a topic, ask for it first, in a sentence. Then ask these four in a single round, skipping what the user
already said. With a tool that puts questions to the user as choices, use it (Claude's AskUserQuestion takes at most
four); without one, ask them in one message, numbered, each with its options:

- **Who learns from it:** the level of education, by ISCED 2011. Offer primary, lower secondary, upper secondary and
  bachelor's; another (vocational, master's, doctoral, professionals, the general public) they type. It decides what
  belongs in the Box and how every text reads (§10), so never guess it. It is the Box's `level`.
- **What it is for:** a course (lessons in order), a reference model of the domain, or a template to collect
  observations into (fieldwork, a lab, a family history). It is the Box's `kind`: `course`, `reference`, `collection`.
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
- **For a course, the syllabus before the facts.** Find two or three statements of what is taught at that level: the
  curriculum or exam programme of the user's country, the contents of an open textbook (OpenStax, Wikibooks), a
  university's course page. What they share is the **core**; what one of them has is an **extension**; what none has
  is not in the Box, however well known it is. Keep their order: it becomes Week and Chapter. Each is a source (a
  `link`) that the concepts cite.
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
- Write down what you could not confirm. Leave a value out rather than guess one.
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
| Concept | what must be understood: a `record` | Week, Chapter, Core (yes or no), Symbol, Formula, Understood (yes or no, preset no: the learner's own tick) | *builds on* / *is needed for* (transitive), *is confused with* (symmetric) |
| Method | a Concept that is a procedure (`kindOf` Concept) | Steps | *is computed from* |
| Worked example | one calculation or case, done in full: a `record` | Given, Answer | *shows* a Concept, *uses* a Data set |
| Exercise | a question with its answer: a `record` | Question, Answer, Difficulty (a choice) | *practises* a Concept |
| Common mistake | what goes wrong, and why: a `record` | | *goes wrong in* a Concept |
| Person | who the idea is from: a `person` with a day and a portrait | | *introduced* a Concept |
| Data set | a table to compute on: a `data` item, its rows records of a class of the field | | |

*Builds on* is the spine: every concept builds on another or starts a chain, never in a circle, and the lessons
follow it. It is what lets a learner ask what rests on a concept they have not understood yet.

## 4. Ask: shall I fill the Box?

Once the model is approved, ask **"Shall I fill the Box?"**. No: build the model alone (classes, words, properties,
the guide, a record or two per class so Data offers **New <class>**) and stop. Yes: fill it as below.

## 5. Fill it

1. **The cast first.** Write `model.json` (box, date, classes, relations, properties, guide) and a cast: every thing the
   Box will hold, as `key`, title and class, at the planned counts. Choose what a learner at that level should meet:
   the canonical ones first, then enough variety to compare (not ten paintings by one painter). Keys are short and
   stable (`rembrandt`, `night-watch`). For a course the concepts are the syllabus (§2), and the planned count is a
   ceiling, never a number to reach: one concept for a series (Percentile, with the quartiles as examples in its
   article) and three members of it at most; no thing made by joining two terms that no source names; no thing
   without a source; an extension for one thing in seven at most.
2. **Fill in parts.** Split the cast by class into parts of about 30-50 things (`people.json`, `works.json`,
   `places.json`, `events.json`, …); with subagents available, fill the parts in parallel, each given the model, the
   whole cast and `reference/spec.md`. A part writes only its own items, and edges from its items to any key in the
   cast, never to a key outside it. Each fact from a source; values not found are left out, not guessed.
3. **Images.** From Wikimedia Commons (`scripts/commons.py search "<query>"` to choose, `files` for known names), and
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
   - a **note** on every thing: what it is, why it matters here, one example. Not a dictionary line.
   - an **article** for every core concept (a `note` with `"format": "rtf"`, `about` the concept): what it is · how it
     works or how to compute it, step by step · a worked example with the Box's own numbers · when to use it and when
     not · the common mistake · what it builds on and what builds on it. Written from the sources it cites.
   - the **lessons** (§7).
6. **A class to compare, and a data set.** Charts and Statistics draw records, so one class has members that
   compare: a choice and two amounts each (§9). Where the things themselves have no amounts (a course on statistics,
   on grammar), add a real open data set (a statistics office, Eurostat, Our World in Data, PubChem, Wikidata): the
   file as a `data` item that cites its source, its rows as records. **Compute, never recall:** every figure that a
   worked example, an article or a lesson gives is the result of code you ran on that table, and goes into `checks`.
7. **Rules, sentences and questions** from what the Box now holds: defined classes (Data › Rules) for the groups a
   learner should be able to name, `sentences` and `never` for what holds of every member (Model), `questions` for
   Ask that the lessons point to.
8. **The Stack and the film:** eight to twelve Sheets that tell the Box as a talk would (a cover, words, things side
   by side, a Sheet that goes to the chart, an end with a question), and six pictures for the film.
9. **Checks:** every count, largest, first and figure that a text states, as a `check`.

## 6. Build, fix

0. **Check what is unconfirmed.** Each part reports the facts it could not tie to a source; a fact "from memory" is
   one of them. Look each up (Wikidata, then an encyclopedia page via `sources.py`) and correct or cite it, or take it
   out. Where the user gave a source, compare the parts' facts with it (dates, places, titles) and resolve differences.
1. Run `python3 scripts/build_box.py model.json part1.json … <out-dir>`. A refusal names the key and the reason: fix
   the spec and run again. Do not loosen a domain to make a refusal go away unless the model was wrong.
2. Use `{"loose": true}` only for a loose end you leave on purpose, as an exercise.
3. Read the report: what each room gets, and the texts shorter than the level asks. Fill what is under its floor
   (§9), or say `without` and why. Never pad to pass: a place invented for the Map is worse than no Map.
4. The line of counts says what was written. A member of your spec that it does not count (rules, sentences,
   questions, Sheets, checks held) was not written, by a script older than this skill: say so at hand-over, and do
   not claim that room. The report and `--strict` are not built yet: until they are, count each room against §9
   yourself from that line.

## 7. The guide

- **Start here:** what the Box is about, for whom, what is in it, and how to walk through it in Souvenance: Home
  keeps the shelves and the Timeline, **Connect** shows the graph (tap a thing to recenter, follow a word), **Data**
  shows the same relations as a table and each class's records, Search finds a path between two things.
- **Lessons** (for a course): 4-8, in the order of *builds on*, each with a learning goal in its first line, an
  explanation at the level's length (§10) that teaches and does not list what is in the Box, a task in one room of
  the app (sort this table, draw this chart, follow this word, ask this question), two or three questions that the
  Box answers, and `uses` naming the items it is about. Between them the lessons visit every room the Box has
  something in. A last lesson can ask the learner to fix the loose end or add one record with Data's **New <class>**.

## 8. Hand it over

Tell the user where the `.mem` is, the counts the script printed, what each room got and which the Box goes without,
the sources used, and what you left out or could not confirm. Opening the `.mem` on an iPhone, iPad or Mac (AirDrop,
Files, Mail) unpacks it as a Box; building again from the same spec updates that Box. Build into the same folder as
before: the script compares with the `.mem` there to mark what changed, and the app takes only what is marked.

## 9. Every room gets something

The app shows one Box in many rooms. Plan for each when you make the model (§3), and count when you build (§6).
Small is about 25 things, medium about 75, large about 200.

| Room | Gets | Small | Medium | Large |
|---|---|---|---|---|
| Home › Story | Start here, and for a course its lessons | 4 | 6 | 8 |
| Home › Gallery, the cover | pictures | 8 | 20 | 50 |
| Timeline | things with a day of their own (a birth, a discovery, an event) | 5 | 12 | 25 |
| Home › Map | places | 3 | 8 | 15 |
| Connect | relations between things, not counting "is a", "cites" and "explains": two a thing on average, and no thing without one | | | |
| Data › Records | every class with members has three properties or more, filled for four members in five | | | |
| Data › Charts, Statistics | members of the class to compare, each with a choice and two amounts | 12 | 20 | 30 |
| Data › Records, a table | `data` items | 1 | 2 | 3 |
| Data › Rules | defined classes, each with some members and not all | 2 | 4 | 6 |
| Model › Sentences | `sentences`, and `never` | 2, 1 | 3, 2 | 5, 3 |
| Ask | `questions`, each finding some and not all | 4 | 6 | 8 |
| Stack | Sheets | 8 | 10 | 12 |
| Film | pictures | 6 | 6 | 6 |
| Sources | every thing cites one | | | |

A room the topic has nothing for is left out on purpose and said so (`without`, and a line in Start here): a course
on statistics has no Map. A reference or a collection needs no lessons and no exercises; the other rooms count the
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
- Depth is not length. A text reaches its words by explaining, by an example and by the mistake people make, never
  by listing what is in the Box or by saying a thing twice.
- A formula is written as text ("x̄ = Σx / n"): a guide note shows no notation and no picture.
