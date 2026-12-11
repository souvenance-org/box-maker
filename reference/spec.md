# The domain spec

One JSON file, or several: `scripts/build_box.py spec.json [part.json …] <out-dir>` makes `<box>.mem`, the first
file giving `box`, `date` and `guide` and every list joined, so parts can be filled apart. Every `key` is yours, unique in
the spec, and stable: building again with the same box name and keys updates the same Box on a device instead of
making a second one. `sample/sample.json` uses every member below.

```json
{
  "box": "Photosynthesis",              // the Box's name
  "date": "2026-11-24",                 // when the Box was made; items without a date of their own get it
  "tags": ["biology"],                  // optional; default: the box name in lower case
  "madeBy": "Ms Jansen",                // optional; the receiver's Box becomes "<box> - <madeBy>"
  "license": "https://creativecommons.org/licenses/by/4.0/",   // optional; how others may reuse the Box: a URL or a sentence
  "summary": "How plants make sugar from light, for a second-year class.",   // optional; what the Box is, in a sentence or two
  "language": "en",                     // optional; the language the Box is written in, a tag such as nl or en-GB
  "subjects": [{"name": "Photosynthesis", "iri": "http://www.wikidata.org/entity/Q11982"}, "Plants"],
                                        // optional; what it is about: names, each with its Wikidata address when you looked it up
  "audience": "Lower secondary school", // optional; who learns from it, in words
  "level": [2],                         // optional; ISCED 2011: 0 early childhood, 1 primary, 2 lower secondary, 3 upper
                                        // secondary, 4 post-secondary, 5 short-cycle tertiary, 6 bachelor, 7 master, 8 doctoral
  "kind": "course",                     // optional; course, reference, collection, research or talk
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

## guide

`start`: the text of the **Start here** note, titled "0 · Start here"; `title` names it in the Box's language ("Begin hier"
becomes "0 · Begin hier"). A reader finds the guide by these numbers: the RTF notes whose title starts with one. `lessons`: `[{"title": "Where the energy comes from", "body": "...",
"uses": ["light-reactions", "chlorophyll"]}]`, numbered "1 · …" in order, each related to what it `uses` by the word
*explains*. In `start` and `body` a line is a paragraph; the first is the lede; a line starting with `# ` is a heading,
`- ` a bullet; `**bold**`, `*italic*`.
