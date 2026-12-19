# The domain spec

One JSON file, or several: `scripts/build_box.py spec.json [part.json …] <out-dir>` makes `<box>.mem`, the first
file giving `box`, `date` and `guide` and every list joined, so parts can be filled apart. Every `key` is yours, unique in
the spec, and stable: building again with the same box name and keys updates the same Box on a device instead of
making a second one. `sample/sample.json` uses every member below up to *For every room*, and `sample/rooms.json` every member of that section.

```json
{
  "box": "Photosynthesis",              // the Box's name
  "date": "2026-11-24",                 // when the Box was made; items without a date of their own get it
  "tags": ["biology"],                  // optional; default: the box name in lower case
  "madeBy": "Ms Jansen",                // optional; the receiver's Box becomes "<box> - <madeBy>"
  "license": "https://creativecommons.org/licenses/by/4.0/",   // optional; how others may reuse the Box: a URL or a sentence
  "classes":    [ ... ],
  "relations":  [ ... ],
  "properties": [ ... ],
  "items":      [ ... ],
  "edges":      [ ... ],
  "guide":      { "start": "...", "lessons": [ ... ] }
}
```

## classes

`{"key": "organelle", "title": "Organelle", "note": "A part of a cell with a job of its own.", "kindOf": "cell-part"}`

A note in the Box. `kindOf` (optional) is another class: "Organelle *is a kind of* Cell part". A class with properties
is a template: the app's Data "+" offers **New Organelle**.

## relations

`{"key": "produces", "label": "produces", "inverse": "is produced by", "emoji": "⚗️", "domain": "process", "range": "substance"}`

A word of the Box's own. `domain` and `range` (optional) are classes; an edge from something that is not a member of
`domain` (directly or through `kindOf`) is refused, unless the edge says `"loose": true`, which leaves a deliberate
loose end for the learner to fix. `type` (optional) puts the word on a built-in type, e.g. `"type": "parent_of"`.

## properties

`{"name": "Formula", "value": "text", "domain": "substance", "unit": "", "required": true, "preset": ""}`

`value`: `text`, `integer`, `number`, `date` (`1969-07-16`), `yes_no`, and four written as strings: `decimal` (an exact
amount, `"12.011"`: use it where the digits matter, an atomic mass, a price), `money` (the same, with the currency as
`unit`, `"EUR"`), `time` (`"09:30"`) and `duration` (ISO 8601, `"PT2H30M"`, `"P3D"`). `domain` is a class (members have it) or a
relation key (relations made with that word have it); without one, any item may have it (a scientific name on species
and pests alike), and it cannot be `required`. A name is one row: two classes that share a property share it this way. `required`: every member must have it, or the build is refused. A value under a name that is not in `properties` is refused too: declare every property an item or edge holds.
One name has one type in the whole Box. Prefer a `date` to a year as an `integer` (integers show with a thousands
separator).

## items

All have `key`, `type`, `title`; optional `isA` (a class key or a list), `note` (shown on the item), `url` (where it
came from: a Commons page, a museum page), `picture` (the key of an image this item shows as its face: a painting's
record shows the painting, a person their portrait), `properties`
(name → value), `cites` (keys of `link` items), `date` (`YYYY-MM-DD` or ISO 8601: the
item's own moment, which puts it on the Timeline).

| `type` | Also needs | Becomes |
|---|---|---|
| `note` | `body` (Markdown) | `<title>.md` |
| `link` | `url` (http/https) | `<title>.webloc`, opens the page. As a source: `note` "<site> · <page title> · accessed <date>" (`scripts/sources.py` prints it) |
| `person` | | `<title>.vcf`; `date` is the birth |
| `event` | `start`, optional `end` (day or `…T13:32:00Z`) | `<title>.ics`, on the Timeline at `start` |
| `place` | `lat`, `lng`, optional `radius` (m) | `<title>.place.json`, a GeoJSON Feature, on the Map |
| `record` | `properties` | a thing that is only its values: a row of a dataset |
| `data` | `csv` (with a header line) | `<title>.csv`, shown as a table |
| `image` | `src`: a URL or a file beside the spec; JPEG or PNG | `<title>.jpg`; downloaded once into `<out-dir>/.images` |

`scripts/commons.py` prints Commons images as image items (`src`, `url`, and author · license in `note`); add a `key`
and `date`, and drop its `license`, `size` and `description`, which are there for choosing.

## edges

`["light-reactions", "produces", "atp"]`, or with a fourth member
`{"note": "...", "properties": {"Yield": 2}, "loose": true}`.

The middle is a relation key or a built-in type: `contains_person` (shows → a person), `at_place` (is at → a place),
`at_event` (is part of → an event), `is_source_for`, `related`, `with_person`, `parent_of`, `instance_of` (is a),
`subclass_of` (is a kind of), `cites`. `isA` and `cites` on an item make those edges for you.

**A value's source.** A `cites` edge whose properties name a `property` is the source of that one value
(`../box-fixtures/Format.md`, a value's source): `["colombia", "cites", "source-wikidata", {"properties": {"property":
"Production", "address": "https://www.wikidata.org/wiki/Q739", "read": "2026-12-18", "year": 2023}}]`. The item has a
value for the property; `address` is where it was read (http/https), `read` the day, `year` (a whole number) the year
it applies to. One such edge a value.

**Doubts.** After the counts the build prints `doubt:` lines: what a quality gate of the app's Box maker would take
out (an unused word, an empty class, a kind or a phrase posing as a thing, a thing that cites nothing, one thing
twice, a word joining most pairs of its classes (both of five members or more), a day on 1 January, a property under
40% of its class (none of a class of one or two), a class with members and no property (a table's class aside), a
number a thousand times off its class's median or a date to come (without a source of its own), a symmetric word told
from both ends, filler openings and notes that only say the title). The Box is built all the same.

## guide

`start`: the text of the **Start here** note, titled "0 · Start here"; `title` names it in the Box's language ("Begin hier"
becomes "0 · Begin hier"). A reader finds the guide by these numbers: the RTF notes whose title starts with one. `lessons`: `[{"title": "Where the energy comes from", "body": "...",
"uses": ["light-reactions", "chlorophyll"]}]`, numbered "1 · …" in order, each related to what it `uses` by the word
*explains*. In `start` and `body` a line is a paragraph; the first is the lede; a line starting with `# ` is a heading,
`- ` a bullet; `**bold**`, `*italic*`.

## For every room

`sample/rooms.json` uses every member of this section.

A Box made from the members above fills Home and Connect. These fill the other rooms (Data's Charts, Statistics and
Rules, Model's Sentences, Ask, the Stack, the film) and say what a catalogue asks of the Box.

### The Box in a catalogue

```json
"summary": "How a plant makes sugar from light, water and air, for a second-year biology class.",
"language": "en",                                   // BCP 47: the language the whole Box is written in
"subjects": [{"name": "Photosynthesis"}],           // each may have "iri", an http(s) URL that names it elsewhere
"audience": "Second-year secondary school pupils",
"level": [2],                                       // ISCED 2011, 0 to 8
"kind": "course"                                    // course, reference, collection, research or talk
```

All optional; written into `memory.json` as `box-fixtures/Format.md` §2 reads them. `level` is also what the build
holds the Box's texts to (SKILL.md §10): 1 primary, 2 lower secondary, 3 upper secondary, 4 post-secondary
non-tertiary, 5 short-cycle tertiary, 6 bachelor, 7 master, 8 doctoral.

### Names elsewhere

`"iri": "http://www.wikidata.org/entity/Q…"` on a class, an item, a relation or a property: its name in the
vocabulary or data set it came from. The app, the RO-Crate and the OWL export say the two are the same, and a later
import finds the thing by it. Only an address you looked up: never one from memory.

### Classes, told and defined

A class is written as a `class` item (Format.md §3), no longer as a note. One with a `definition` has no told
members: it is whatever meets its set expression, and Data › Rules shows it. `isA` naming a defined class is refused.
A relation's `domain` or `range` may be a defined class: the definition decides who may have the word.

`{"key": "organic-substance", "title": "Organic substance", "note": "A substance built on carbon.",
"definition": {"and": [{"class": "substance"}, {"property": {"name": "Organic", "op": "is", "value": true}}]}}`

Name a defined class with a noun that reads after "A … is exactly".

### Set expressions

A tree over the spec's own keys. A definition, a question and a check are each one.

| Part | Holds for |
|---|---|
| `{"class": "substance"}` | a member of the class, directly or through `kindOf` |
| `{"thing": "atp"}` | that one item |
| `{"oneOf": ["atp", "nadph"]}` | one of those items |
| `{"and": [..]}`, `{"or": [..]}`, `{"not": x}` | as they read |
| `{"property": {"name": "Carbon atoms", "op": "more", "value": 3}}` | a thing whose value compares so. `op`: `is`, `less`, `more`, `between` (with `to`, the far end), `contains`, `empty` (has no value) |
| `{"some": {"relation": "produces", "to": x}}` | a thing with that word to something meeting `x`. Also `only`, `value` (`to` a `thing`), and with `"n"`: `atLeast`, `atMost`, `exactly` |

`"relation": "inverse:produces"` reads the word from its other end; a built-in type (`cites`, `at_place`) is a word
too. An expression starts with the class it is asked of:
`{"and": [{"class": "process"}, {"some": {"relation": "produces", "to": {"thing": "oxygen"}}}]}`.

The build answers an expression as the app does, from what the spec tells and no further. A thing without a value is
found by `empty` and by no other comparison. A word is read the way its relation was written, a symmetric one too:
ask it both ways with `or` and `inverse:`.

### How a word behaves

On a relation, each `true` or left out: `symmetric` (reads the same both ways: "is confused with"), `transitive`
(passes along: "builds on"), `functional` (a thing has it to one other at most).

### Choices, links, several values

`{"name": "State", "value": "choice", "choices": ["Solid", "Liquid", "Gas"], "domain": "substance"}`: text that is
one of the row's choices, in the order offered. A value outside them is refused. A choice is what Charts puts across
and what a box plot compares, so a class to compare needs one. `"value": "link"` is a web address. `"many": true`
lets a member have several values, written as a list.

### Articles

A `note` item with `"format": "rtf"` is an article: `body` in the guide's markup (the first line the lede, `# ` a
heading, `- ` a bullet, `**bold**`, `*italic*`), written as `<title>.rtf` like a lesson, without a number. `about`
names the items it explains, related by *explains*. It may cite sources as any item does.

`{"key": "about-chlorophyll", "type": "note", "format": "rtf", "title": "Chlorophyll: why leaves are green",
"about": ["chlorophyll"], "cites": ["source-wikipedia-chlorophyll"], "body": "…"}`

An RTF note shows text only. A figure is the picture of the item the article is about; a formula is written as text
("6 CO2 + 6 H2O → C6H12O6 + 6 O2").

### sentences, never

What the model says of every member of a class, shown in Model › Sentences.

`"sentences": [["process", "produces", "some", "substance"], ["cell", "contains", "atLeast", 1, "organelle"]]`: from
a class, a relation key of the spec, how many (`some`, `only`, `value`, or `atLeast`, `atMost`, `exactly` followed by
a number), to a class (to an item with `value`). A sentence that a member of the class does not meet is refused: with
`some`, every member needs one.

`"never": [["process", "substance"]]`: no thing is both. A thing told to be both is refused.

### questions

`"questions": [{"key": "makes-oxygen", "expression": { … }}]`: questions for Ask that travel with the Box. The app
words each from its expression. The build counts the answer; a question that finds nothing, or every member of its
class, is refused: nobody learns from it.

### stack, film

The Box's Stack, a slide show of its own things, in order:

```json
"stack": [
  {"cover": "Photosynthesis", "subtitle": "From light to sugar in six steps", "picture": "leaf"},
  {"words": "Where it happens", "body": "Every green cell has dozens of chloroplasts.", "picture": "chloroplast"},
  {"show": ["chlorophyll", "thylakoid", "stroma"], "title": "Inside a chloroplast"},
  {"words": "Compare them", "body": "Tap here for the chart.", "goesTo": {"room": "data", "view": "charts"}},
  {"end": "What would a leaf do in green light?"}
]
```

`show` takes one to four items; `end` may have a `title` that names its Sheet. `goesTo` opens a place in the app from
the card: `{"item": "chlorophyll"}`, or this Box in a `room` with an optional `view`, and `at` an item where the room
has a middle:

| `room` | `view` | `at` |
|---|---|---|
| `connect` | `graph`, `table` | yes |
| `data` | `fields`, `charts`, `statistics`, `rules` | no |
| `model` | | no |
| `box` | `story`, `stack`, `gallery`, `map`, `list` | yes |

`"film": ["leaf", "chloroplast", …]`: images, in the order they play; the app's own film has six. Without it the
first six by date play.

### checks

What the guide, the articles and the Stack say of the Box's own data, said once more so the build can hold it. A
check that fails stops the build: the text is wrong or the data is.

```json
"checks": [
  {"says": "Two processes produce ATP", "is": 2,
   "count": {"and": [{"class": "process"}, {"some": {"relation": "produces", "to": {"thing": "atp"}}}]}},
  {"says": "Glucose has the most carbon atoms", "most": ["substance", "Carbon atoms"], "is": "glucose"},
  {"says": "The median leaf is smaller than the mean", "figure": ["leaf-sample", "Area", "median"],
   "less": {"figure": ["leaf-sample", "Area", "mean"]}},
  {"says": "Chlorophyll a absorbs at 430 nm", "value": ["chlorophyll-a", "Absorption peak"], "is": 430}
]
```

One of `count` (how many things meet an expression), `figure` (a class, a number property, and `count`, `sum`,
`mean`, `median`, `q1`, `q3`, `min`, `max` or `deviation`), `most` or `least` (the item with the largest or smallest
value) and `value` (an item's own value); compared by `is`, `less` or `more` with a value or another of the four.
Numbers are compared to the digits written. Figures are computed as the app's Statistics computes them: the median
and the quartiles between two neighbours in proportion (a spreadsheet's `QUARTILE.INC`), the standard deviation of a
sample (divided by n - 1). What the build cannot compute (an interval, a t, a p) is no check: hold it with a script
of your own.

### size, without, and the report

The build ends by saying what each room of the app gets, a line a room, against the floor of the Box's size
(SKILL.md §9), and with `level` given which notes, articles and lessons are shorter than that level asks (§10):

```
rooms of a small course:
  Home › Gallery          4 pictures  --  under: 8 asked
  Home › Map              0 places  --  left out: Statistics has no places.
  Ask                     5 questions  --  ok
texts for ISCED 6: 1 under their measure
  article about-median: 212 words, 350 asked
```

`build_box.py --strict …` refuses a Box with a room under its floor or a text under its measure, and writes nothing.

`"size": "small"` (or `medium`, `large`) says which floor counts. Without it the things decide, a thing being an item
with `isA`: fewer than 50 is small, fewer than 140 medium.

`"rows": "leaf-sample"` on a `data` item names the class whose records are the table's rows. Rows are what Charts
and Statistics compare; they are not counted as things in `connect` and `sources`, their notes are not measured, and
they do not make the Box larger.

`"without": {"map": "Photosynthesis happens in every leaf: there is no place to show."}` leaves a room out on
purpose, with the reason; `--strict` then lets it be. The rooms: `story`, `articles`, `gallery`, `timeline`, `map`,
`connect`, `records`, `charts`, `tables`, `rules`, `sentences`, `never`, `ask`, `stack`, `film`, `learn`, `sources`.

How a room is counted:

- `story` and `articles` ask lessons and articles of a `course` only; any other Box needs Start here.
- `timeline`: items with a `date` or `start` of their own, not links, images and tables.
- `connect`: relations between two things that are no rows, not `instance_of`, `subclass_of` and `cites`.
- `never` has no floor: a count cannot tell a pair worth saying from one that is true of any two classes.
- `records`: classes with five records or more; a column is a property that four of them in five have.
- `charts`: the class with the most members that have a `choice` or `yes_no` value and two amounts (`integer`,
  `number`, `decimal`, `money`).
- `rules`: defined classes that find some of the class their definition starts with, and not all of it.
- `film`: the `film`, or without one the Box's first six pictures.
- `learn`, of a `course` only: what the app's Learn finds by the names in `reference/course-names.json`, in any of
  their languages. A concept is a thing of a class with the property Understood, an exercise has a Question and an
  Answer, a mistake a Mistake and a Correction; to explain are *builds on* and *is confused with* between concepts.
- The texts (a `talk`'s points aside) are measured for the lowest `level`, at their lower end: the `note` of a thing that is no row in
  sentences, an article and a lesson in words. A sentence ends at an end mark and a space, unless a small letter
  follows ("e.g. the mean").
