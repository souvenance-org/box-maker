---
name: box-maker
description: Make a Souvenance Box (.mem) for any topic, a domain model or course material for teaching, researched on the web with every fact cited. Use when the user asks to make, build or generate a Box, a .mem, a domain model, an ontology, a knowledge graph, a lesson series or course material for Souvenance, or asks for a Box about some topic.
---

# Box maker

You make one Souvenance Box about a topic: classes, the relation words and typed properties a domain needs, the
things themselves (people, events, places, records, tables, notes), relations between them, sources, and a guide
with lessons. You write a **spec** (`reference/spec.md`); `scripts/build_box.py` turns it into the `.mem` and refuses
a spec that would make a broken Box. Never write sidecars, ids or zips yourself.

## 1. Ask, once

Without a topic, ask for it first, in a sentence. Then ask these four in a single round (AskUserQuestion takes at most
four), skipping what the user already said:

- **Who learns from it:** primary school, secondary school, university, professionals.
- **What it is for:** a course (lessons in order), a reference model of the domain, or a template to collect
  observations into (fieldwork, a lab, a family history).
- **How big, and in which language:** small (about 25 things), medium (about 75), large (about 200). Offer the
  user's languages: the one they write to you in first, then the others they have shown (the language of the pages
  they gave or of the topic's own sources, their system's language), as options such as "Large, English" and
  "Large, Dutch". The whole Box is written in the language they pick: titles, notes, relation words, property names
  and the guide.
- **Your sources:** "Paste the web pages I should use, one per line: an overview to follow (a museum's list of
  artists, a syllabus, an archive's index) or pages with the facts. Or none: then I use the open web and Wikidata."
  Ask it as its own question, with the options *None, use the open web* and *I'll paste URLs*; when the user picks
  the second, wait for the list in their next message.

Keep the answers in the spec (`reference/spec.md`), so a library can catalogue the Box without asking again:
`audience`, who learns from it, in the Box's language; `level`, the same as ISCED 2011 levels (primary school `[1]`,
secondary school `[2, 3]`, university `[6, 7]`; leave it out for professionals); `kind`, what it is for (`course`, a
reference model `reference`, a template to collect into `collection`); `language`, the tag of the language picked
(`nl`, `en`); `summary`, a sentence or two on what the Box is, written once the model is approved; and `subjects`,
the topic and its main fields by name, each with its Wikidata address when you looked it up.

## 2. Research

- Find what the domain *is* before what is *in* it: its kinds of things, how they relate, what is measured about them.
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
- how many of each class you plan, and the lessons' titles if it is a course.

This is the step that decides the quality of the Box. Keep classes to what a learner can tell apart (about 3-10);
prefer a word with a domain and range over `related`; a number goes in a property, not in a note; a list of things is
relations, not a property.

## 4. Ask: shall I fill the Box?

Once the model is approved, ask **"Shall I fill the Box?"**. No: build the model alone (classes, words, properties,
the guide, a record or two per class so Data offers **New <class>**) and stop. Yes: fill it as below.

## 5. Fill it

1. **The cast first.** Write `model.json` (box, date, classes, relations, properties, guide) and a cast: every thing the
   Box will hold, as `key`, title and class, at the planned counts. Choose what a learner at that level should meet:
   the canonical ones first, then enough variety to compare (not ten paintings by one painter). Keys are short and
   stable (`rembrandt`, `night-watch`).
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

## 6. Build, fix

0. **Check what is unconfirmed.** Each part reports the facts it could not tie to a source; a fact "from memory" is
   one of them. Look each up (Wikidata, then an encyclopedia page via `sources.py`) and correct or cite it, or take it
   out. Where the user gave a source, compare the parts' facts with it (dates, places, titles) and resolve differences.
1. Run `python3 scripts/build_box.py model.json part1.json … <out-dir>`. A refusal names the key and the reason: fix
   the spec and run again. Do not loosen a domain to make a refusal go away unless the model was wrong.
2. Use `{"loose": true}` only for a loose end you leave on purpose, as an exercise.

## 7. The guide

- **Start here:** what the Box is about, for whom, what is in it, and how to walk through it in Souvenance: Home
  keeps the shelves and the Timeline, **Connect** shows the graph (tap a thing to recenter, follow a word), **Data**
  shows the same relations as a table and each class's records, Search finds a path between two things.
- **Lessons** (for a course): 4-8, each with a learning goal in its first line, a short explanation, two or three questions that
  are answered by following relations in the Box, and `uses` naming the items it is about. A last lesson can ask the
  learner to fix the loose end or add one record with Data's **New <class>**.

## 8. Hand it over

Tell the user where the `.mem` is, the counts the script printed, the sources used, and what you left out or could
not confirm. Opening the `.mem` on an iPhone, iPad or Mac (AirDrop, Files, Mail) unpacks it as a Box; building again
from the same spec updates that Box. Build into the same folder as before: the script compares with the `.mem`
there to mark what changed, and the app takes only what is marked.
