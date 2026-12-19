#!/usr/bin/env python3
"""Builds a Souvenance Box package (.mem) from a domain spec (reference/spec.md): classes joined by "is a kind
of", the Box's relation words and property rows (relation-labels.json), items of every plain type with their sidecars,
relations (relations.jsonl), sources cited by the items, and an optional guide: Start here and numbered lessons, as RTF.
Ids are uuid5 of the Box name and each key, so building the same spec again gives a package that updates the same Box.
Refuses a spec with a dangling key, a relation outside its row's domain or range, a value of the wrong type or a
missing required one. Several spec files make one Box (their lists joined), so parts can be filled apart. Images are
downloaded once into <out-dir>/.images and reused. For the other rooms of the app (the spec's "For every room") it
writes defined classes, sentences between classes, questions for Ask with what they find, the Stack and the film, and
holds the Box to its own checks. It then says what each room gets against the floor of the Box's size, and which
texts are short for its level; with --strict a Box under a floor is refused, unless the spec says it goes without
that room. What a quality gate of the app's Box maker would take out (Souvenance's Design/QualityGates.md) it prints
as a doubt, for the agent to fix or explain. Usage: build_box.py [--strict] <spec.json> [more.json …] <out-dir>"""
import html, json, re, struct, sys, time, unicodedata, urllib.parse, urllib.request, uuid, zipfile
from datetime import date, datetime, timezone
from pathlib import Path

BUILTIN = {"contains_person": "👤", "at_place": "📍", "at_event": "📅", "is_source_for": "🔗", "related": "↔️",
           "with_person": "🏃", "parent_of": "🌳", "instance_of": "🏷️", "subclass_of": "🗂️", "cites": "📚"}
VALUES = {"text", "integer", "number", "date", "yes_no", "decimal", "money", "time", "duration", "choice", "link"}
TYPES = {"note", "link", "person", "event", "place", "record", "data", "image"}
BEHAVIOURS = ("symmetric", "transitive", "functional")
QUANTIFIERS = ("some", "only", "value", "atLeast", "atMost", "exactly")
COMPARISONS = ("is", "less", "more", "between", "contains", "empty")
KINDS = ("course", "reference", "collection", "research", "talk")
FIGURES = ("count", "sum", "mean", "median", "q1", "q3", "min", "max", "deviation")
# The places a card can go to, as the app's SouvenanceLink names them: a room, and the views a link can ask of it.
ROOMS = {"connect": ("graph", "table"), "data": ("fields", "charts", "statistics", "rules"), "model": (),
         "box": ("story", "stack", "gallery", "map", "list")}
NEVER = {"emoji": "🚫", "label": "is never also", "inverse": "is never also", "symmetric": True,
         "iri": "http://www.w3.org/2002/07/owl#disjointWith"}
ADDRESS = r"[A-Za-z][A-Za-z0-9+.-]*:\S+"
# What the last build wrote beyond what build() returns, which stays as it was for the scripts that import it.
WROTE = {}
# The rooms of the app a Box is counted in, in the order reported, and the floor of each by the Box's size (SKILL.md
# §9). A room without a floor here has a rule of its own, said in its line. The numbers were set so that the Elements
# example Box, the standard for a made Box, passes as a large one, and again on the first Box the skill made to them
# ("Statistics 1", a medium course): a course on ideas has few days of its own, and an article for most of its concepts.
ROOM = {"story": "Home › Story", "articles": "Home › Notes", "gallery": "Home › Gallery", "timeline": "Timeline", "map": "Home › Map",
        "connect": "Connect", "records": "Data › Records", "charts": "Data › Charts", "tables": "Data › Records, tables",
        "rules": "Data › Rules", "sentences": "Model › Sentences", "never": "Model › is never also", "ask": "Ask", "stack": "Stack",
        "film": "Film", "learn": "Ask › Learn", "sources": "Sources"}
SIZES = ("small", "medium", "large")
FLOORS = {"story": (4, 6, 8), "articles": (8, 20, 40), "gallery": (8, 20, 50), "timeline": (3, 6, 12), "map": (3, 8, 15),
          "charts": (12, 20, 30), "tables": (1, 2, 2), "rules": (2, 4, 6), "sentences": (2, 3, 3),
          "ask": (4, 6, 8), "stack": (8, 10, 12), "film": (6, 6, 6)}
# What a text is at least, by ISCED level (SKILL.md §10): the sentences of a thing's note, the words of an article, of a lesson.
MEASURES = {1: (1, 60, 120), 2: (2, 120, 200), 3: (3, 200, 300), 4: (3, 250, 350), 5: (3, 250, 350), 6: (4, 350, 500),
            7: (4, 500, 600), 8: (4, 500, 600)}
# The names Learn knows a course by, in the app's languages (BoxesCore's BoxDraft.Course.Term): under another name it
# finds no card.
COURSE_NAMES = {term: {name.lower() for name in names.values()} for term, names in json.loads(
    (Path(__file__).resolve().parent.parent / "reference" / "course-names.json").read_text(encoding="utf-8")).items()}
# The last build's report: its size, kind and level, a line a room, and the texts under their measure.
REPORT = {}
# What the last build doubts (`gates`): printed after the counts, and read by the scripts that import it.
DOUBTS = []
AGENT = "Souvenance-box-maker/1.0 (https://github.com/souvenance-org/box-maker)"
UNSAFE = re.compile(r'[/\\:*?"<>|\x00-\x1f]')


class SpecError(Exception):
    pass


def safe_name(title):
    """As FileNaming.safe: unsafe characters become a space, whitespace collapses, no leading dot, at most 80 characters."""
    name = re.sub(r"\s+", " ", UNSAFE.sub(" ", title)).strip().lstrip(".").strip()
    return name[:80].rstrip() or "Item"


def rtf_text(s):
    """Plain text as RTF: its three special characters escaped, everything beyond ASCII as \\uN (UTF-16)."""
    made = []
    for ch in s:
        if ch in "\\{}":
            made.append("\\" + ch)
        elif ord(ch) < 128:
            made.append(ch)
        else:
            for unit in struct.unpack("<%dH" % (len(ch.encode("utf-16-le")) // 2), ch.encode("utf-16-le")):
                made.append("\\u%d?" % (unit - 65536 if unit > 32767 else unit))
    return "".join(made)


def inline(s):
    parts = re.split(r"(\*\*.+?\*\*|\*.+?\*)", s)
    return "".join("{\\b %s}" % rtf_text(p[2:-2]) if p.startswith("**") else
                   "{\\i %s}" % rtf_text(p[1:-1]) if p.startswith("*") and len(p) > 2 else rtf_text(p) for p in parts)


def rtf(title, body):
    """A guide note as RTF, as Scripts/heritage-template.py writes one: the first block is the lede, "# " a heading, "- " a bullet."""
    blocks = [b.strip() for b in body.strip().split("\n") if b.strip()]
    made = ["{\\rtf1\\ansi\\ansicpg1252\\deff0\\uc1{\\fonttbl{\\f0\\froman\\fcharset0 Georgia;}}{\\colortbl;\\red0\\green0\\blue0;}\\f0\\fs24\\cf1",
            "\\pard\\sa120\\b\\fs40 %s\\b0\\fs24\\par" % rtf_text(title)]
    for i, block in enumerate(blocks):
        if block.startswith("# "):
            made.append("\\pard\\sb200\\sa80\\keepn\\b\\fs28 %s\\b0\\fs24\\par" % rtf_text(block[2:]))
        elif block.startswith("- "):
            made.append("\\pard\\li360\\fi-360\\tx360\\sa80\\sl300\\slmult1 \\u8226?\\tab %s\\par" % inline(block[2:]))
        elif i == 0:
            made.append("\\pard\\sa240\\sl300\\slmult1\\i %s\\i0\\par" % inline(block))
        else:
            made.append("\\pard\\sa160\\sl300\\slmult1 %s\\par" % inline(block))
    return ("\n".join(made) + "}\n").encode("ascii")


def ics_stamp(value):
    """A day (1969-07-16) or a moment (1969-07-16T13:32:00Z) as an iCalendar date-time."""
    d = value.replace("-", "").replace(":", "")
    return (d + "T000000") if "T" not in d else d


def moment(value, fallback):
    """A sidecar date: a day becomes noon UTC, so it stays on its day in every time zone near Europe and America."""
    value = value or fallback
    if re.fullmatch(r"-?\d{4}-\d{2}-\d{2}", value):
        return value + "T12:00:00Z"
    datetime.fromisoformat(value.replace("Z", "+00:00"))  # refuses what is not a date
    return value


def check_value(name, kind, v, where):
    ok = {"text": isinstance(v, str), "choice": isinstance(v, str) and bool(v),
          "link": isinstance(v, str) and bool(re.fullmatch(ADDRESS, v)),
          "integer": isinstance(v, int) and not isinstance(v, bool),
          "number": isinstance(v, (int, float)) and not isinstance(v, bool), "yes_no": isinstance(v, bool),
          "date": isinstance(v, str) and bool(re.fullmatch(r"-?\d{4}-\d{2}-\d{2}(T.+)?", v)),
          # Written as strings (box-fixtures/Format.md §9): an exact decimal, the same as money (its unit the
          # currency), a time of day, an ISO 8601 duration of days and smaller.
          "decimal": isinstance(v, str) and bool(re.fullmatch(r"-?\d+(\.\d+)?", v)),
          "money": isinstance(v, str) and bool(re.fullmatch(r"-?\d+(\.\d+)?", v)),
          "time": isinstance(v, str) and bool(re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d(:[0-5]\d)?", v)),
          "duration": isinstance(v, str) and v not in ("P", "PT") and not v.endswith("T")
          and bool(re.fullmatch(r"P(\d+D)?(T(\d+H)?(\d+M)?(\d+(\.\d+)?S)?)?", v))}[kind]
    if not ok:
        raise SpecError(f"{where}: {name} = {v!r} is not a {kind}")


def image_size(data):
    """Width and height of a JPEG or PNG from its header, or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker, length = data[i + 1], struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return w, h
            i += 2 + length
    return None


def fetch(src, cache, key):
    """An image's bytes: a local path, or a URL downloaded once into the cache (Commons asks for a user agent and slows bulk downloads)."""
    if not src.startswith(("http://", "https://")):
        try:
            return Path(src).read_bytes()
        except OSError:
            raise SpecError(f"image {key}: {src} is not a file that can be read")
    cached = cache / key
    if cached.exists():
        return cached.read_bytes()
    for attempt in range(5):
        try:
            data = urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": AGENT}), timeout=60).read()
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 4:
                raise SpecError(f"image {key}: {src} gave {e.code}")
            time.sleep(2 ** attempt)
    cache.mkdir(parents=True, exist_ok=True)
    cached.write_bytes(data)
    time.sleep(0.3)
    return data


def plain(v):
    """En and em dashes as "-" and "--": a title becomes a file name, and a zip without its UTF-8 flag garbles them.
    A URL or an image's file keeps its own (a Wikipedia page named with an en dash)."""
    if isinstance(v, str):
        return v if "://" in v else v.replace("—", "--").replace("–", "-")
    if isinstance(v, list):
        return [plain(x) for x in v]
    if isinstance(v, dict):
        return {k: x if k in ("src", "url") else plain(x) for k, x in v.items()}
    return v


def merge(specs):
    """Several specs as one: the first's box, date and guide, every list joined."""
    spec = dict(specs[0])
    for more in specs[1:]:
        for k, v in more.items():
            if isinstance(v, list):
                spec[k] = spec.get(k, []) + v
            elif k == "guide" and not spec.get("guide"):
                spec[k] = v
    return spec


def keep_dates(target, entries, today):
    """The app takes an item again only when its `modified` is later. So against the Box built before at the same
    place: an item that is as it was keeps its `modified`, one that changed gets the time of this build."""
    if not target.exists():
        return
    before = {}
    with zipfile.ZipFile(target) as z:
        names = set(z.namelist())
        for n in names:
            if n.endswith(".meta.json") and n[:-len(".meta.json")] in names:
                meta = json.loads(z.read(n))
                before[meta["id"]] = (meta, z.read(n[:-len(".meta.json")]))
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    contents = dict((n, d) for n, d in entries if not isinstance(d, dict))
    for name, meta in entries:
        if not isinstance(meta, dict) or meta["id"] not in before:
            continue
        old, content = before[meta["id"]]
        # Without a date in the spec an undated item is "created" today at every build: that is no change.
        if today and meta["created"] == moment(None, today):
            meta["created"] = old["created"]
        new = json.loads(json.dumps(meta))
        same = content == contents[name[:-len(".meta.json")]] and {**old, "modified": None} == {**new, "modified": None}
        meta["modified"] = old["modified"] if same else now


def iri(of, where):
    """A name elsewhere (Format.md §4): an address with a scheme, or none."""
    value = of.get("iri")
    if value is not None and not (isinstance(value, str) and re.fullmatch(ADDRESS, value)):
        raise SpecError(f"{where}: iri {value!r} is not an address")
    return value


def catalogue(spec):
    """What a catalogue asks of the Box, as memory.json says it (Format.md §2). Refused where a reader would take it
    as absent: a made Box should say what its maker meant."""
    said = {}
    for k in ("summary", "audience"):
        if spec.get(k) is not None:
            if not (isinstance(spec[k], str) and spec[k].strip()):
                raise SpecError(f"{k}: {spec[k]!r} is not a text")
            said[k] = spec[k].strip()
    if spec.get("language") is not None:
        if not (isinstance(spec["language"], str) and re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8})*", spec["language"])):
            raise SpecError(f"language: {spec['language']!r} is not a BCP 47 tag such as nl or en-GB")
        said["language"] = spec["language"]
    subjects = []
    for subject in spec.get("subjects") or []:
        subject = {"name": subject} if isinstance(subject, str) else subject
        if not (isinstance(subject, dict) and isinstance(subject.get("name"), str) and subject["name"].strip()):
            raise SpecError(f"subjects: {subject!r} has no name")
        named = {"name": subject["name"].strip()}
        if subject.get("iri") is not None:
            if not (isinstance(subject["iri"], str) and re.fullmatch(r"https?://[^\s<>\"]+", subject["iri"])):
                raise SpecError(f"subjects: the iri of {named['name']} is not an http(s) address")
            named["iri"] = subject["iri"]
        if named not in subjects:
            subjects.append(named)
    if subjects:
        said["subjects"] = subjects
    if spec.get("level") is not None:
        levels = spec["level"] if isinstance(spec["level"], list) else [spec["level"]]
        if not levels or any(not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= 8 for n in levels):
            raise SpecError(f"level: {spec['level']!r} is not ISCED 2011, 0 to 8")
        said["level"] = sorted(set(levels))
    if spec.get("kind") is not None:
        if spec["kind"] not in KINDS:
            raise SpecError(f"kind: {spec['kind']!r} is not one of {list(KINDS)}")
        said["kind"] = spec["kind"]
    return said


def compares(op, v, a, b=None):
    """A value against the one asked, as the app's Comparison does: numbers and days by their order, text by its letters."""
    def order(x):
        if isinstance(x, (int, float)) and not isinstance(x, bool):
            return x
        if not isinstance(x, str):
            return None
        if re.fullmatch(r"-?\d+(\.\d+)?", x):
            return float(x)
        try:
            day = datetime.fromisoformat(x.replace("Z", "+00:00") if "T" in x else x + "T00:00:00+00:00")
            return (day if day.tzinfo else day.replace(tzinfo=timezone.utc)).timestamp()
        except (ValueError, OverflowError, OSError):
            return None

    def text(x):
        return ("yes" if x else "no") if isinstance(x, bool) else str(x)

    if op == "empty":
        return text(v) == ""
    if a is None:
        return False
    if op == "is":
        return a == v or text(a).casefold() == text(v).casefold() or (order(a) is not None and order(a) == order(v))
    if op == "contains":
        return text(a).casefold() in text(v).casefold()
    x, low, high = order(v), order(a), order(b)
    if x is None or low is None:
        return False
    if op == "between":
        return high is not None and min(low, high) <= x <= max(low, high)
    return x < low if op == "less" else x > low


def figure(values, which):
    """A figure of a column as the app's Statistics gives it: a quartile and the median between two neighbours in
    proportion (a spreadsheet's QUARTILE.INC, Hyndman and Fan's type 7), the deviation of a sample (divided by
    n - 1). None where there is nothing to compute it from."""
    values = sorted(v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool))
    n = len(values)
    if which == "count":
        return n
    if not n or (which == "deviation" and n < 2):
        return None

    def quantile(p):
        at = p * (n - 1)
        below = int(at)
        return values[below] + (values[min(below + 1, n - 1)] - values[below]) * (at - below)

    mean = sum(values) / n
    return {"sum": sum(values), "mean": mean, "min": values[0], "max": values[-1],
            "median": quantile(0.5), "q1": quantile(0.25), "q3": quantile(0.75),
            "deviation": (sum((v - mean) ** 2 for v in values) / (n - 1)) ** 0.5 if n > 1 else None}[which]


class Told:
    """What a spec tells of its things, asked as the app's Classifier asks a Box: a thing is known, so what the spec
    has of it is all it has. An answer is True, False, or None where nothing decides (a value that is not there
    compared with anything). Expressions are by key, as the spec writes them."""

    def __init__(self, parents, isa, definitions):
        self.parents, self.isa, self.definitions, self.values, self.other = parents, isa, definitions, {}, {}

    def relate(self, x, word, y):
        """x has the word to y; read from y it is "inverse:<word>". As told and no further: the Classifier does not
        turn a symmetric word around, so neither does this."""
        for a, w, b in ((x, word, y), (y, "inverse:" + word, x)):
            ends = self.other.setdefault((a, w), [])
            if b not in ends:
                ends.append(b)

    def ends(self, key, word):
        return self.other.get((key, word), [])

    def classes(self, key):
        """The classes a thing is told to be, and what those are a kind of."""
        found = set()
        for c in self.isa.get(key, ()):
            while c and c not in found:
                found.add(c)
                c = self.parents.get(c)
        return found

    def holds(self, e, key, depth=0):
        if depth > 12:
            return None
        (part, v), = e.items()
        if part == "class":
            if v in self.classes(key):
                return True
            # A defined class holds what its definition holds; a named one only what is told to be one.
            return self.holds(self.definitions[v], key, depth + 1) if v in self.definitions else False
        if part == "thing":
            return key == v
        if part == "oneOf":
            return key in v
        if part == "not":
            answer = self.holds(v, key, depth + 1)
            return None if answer is None else not answer
        if part in ("and", "or"):
            answers = [self.holds(x, key, depth + 1) for x in v]
            settles = part == "or"  # one True settles an "or", one False an "and"
            return settles if any(a is settles for a in answers) else None if any(a is None for a in answers) else not settles
        if part == "property":
            value = self.values.get(key, {}).get(v["name"])
            if value is None:
                return True if v["op"] == "empty" else None
            return any(compares(v["op"], one, v.get("value"), v.get("to")) for one in (value if isinstance(value, list) else [value]))
        ends = self.ends(key, v["relation"])
        if part == "value":
            return v["to"]["thing"] in ends
        fits = [self.holds(v["to"], y, depth + 1) if "to" in v else True for y in ends]
        if part == "some":
            return True if any(f is True for f in fits) else False if all(f is False for f in fits) else None
        if part == "only":
            return False if any(f is False for f in fits) else True if all(f is True for f in fits) else None
        n = sum(f is True for f in fits)
        return n >= v["n"] if part == "atLeast" else n <= v["n"] if part == "atMost" else n == v["n"]


def sentences_in(text):
    """How many sentences a text has: an end mark and a space end one, unless a small letter follows ("e.g. the mean")."""
    text = (text or "").strip()
    return (1 + sum(1 for after in re.findall(r"[.!?][\"')\]]*\s+(\S)", text) if not after.islower())) if text else 0


def build(spec, out_dir, strict=False):
    spec = plain(spec)
    box = safe_name(spec["box"])
    stamp = spec.get("date", date.today().isoformat())
    tags = spec.get("tags", [box.lower()])

    def uid(key):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, f"box-maker/{box}/{key}")).upper()

    ids, kinds, isa, files, rows_by_key, sidecars = {}, {}, {}, {}, {}, {}
    entries, edges, rows = [], [], []

    def add_item(key, kind, title, filename, content, created, **meta):
        if key in ids:
            raise SpecError(f"key {key!r} is used twice")
        double = next((e for e in (".place.json", ".record.json", ".sheet.json") if filename.endswith(e)), None)
        base, ext = (filename[:-len(double)], double) if double else (filename.rsplit(".", 1)[0], "." + filename.rsplit(".", 1)[1])
        n, name = 0, filename
        while name.lower() in files:
            n += 1
            name = f"{base} {n}{ext}"
        files[name.lower()] = key
        ids[key], kinds[key] = uid("item/" + key), kind
        # Version 6 where the sidecar holds what came after 3: a class, a name elsewhere, several values, a Sheet.
        sidecar = {"schemaVersion": meta.pop("version", 3), "id": ids[key], "type": kind, "title": title, "created": created, "modified": created,
                   "sourceApp": "Souvenance", "tags": tags, "circle": "all", "actions": []}
        sidecar.update({k: v for k, v in meta.items() if v not in (None, "", {}, [])})
        sidecars[key] = sidecar
        if kind == "place":
            # A place's file is its GeoJSON Feature with the item's id (Format.md §4), so a GIS tool opens it.
            content = json.dumps({**meta["place"], "id": ids[key]}, ensure_ascii=False)
        elif kind == "record":
            content = json.dumps({"id": ids[key]})
        entries.append((name, content if isinstance(content, bytes) else content.encode("utf-8")))
        entries.append((name + ".meta.json", sidecar))  # serialized at the end: a face may still be borrowed

    def edge(x, y, kind, row=None, note=None, properties=None, via=None, quantifier=None):
        """`via` names the relation in its id where the row's key alone does not. With a `quantifier` it is a sentence
        between two classes: what it says of every member of x (Format.md §6)."""
        e = {"schemaVersion": 6 if via else 3, "id": uid(f"edge/{x}/{via or (row['key'] if row else kind)}/{y}"), "from": ids[x], "to": ids[y],
             "type": kind, "types": [kind], "emoji": row["emoji"] if row else BUILTIN[kind], "created": moment(None, stamp)}
        if row:
            e |= {"label": row["label"], "relation": row["id"]} | ({"inverse": row["inverse"]} if row.get("inverse") else {})
        if quantifier:
            e["quantifier"] = quantifier
        if any(made["id"] == e["id"] for made in edges):
            return  # two parts may both write the same relation
        if note:
            e["note"] = note
        if properties:
            e["properties"] = properties
        edges.append(e)

    # Guide first: the Story opens on it. Numbered 0, before the lessons' 1, 2, …: the numbers mark the guide.
    guide = spec.get("guide") or {}
    if guide.get("start"):
        title = "0 · " + guide.get("title", "Start here")
        add_item("start-here", "note", title, safe_name(title) + ".rtf", rtf(title, guide["start"]), moment(None, stamp))

    # Classes: a class item each (Format.md §3), its text what it is in words; "is a kind of" its parent.
    for c in spec.get("classes", []):
        body = f"# {c['title']}\n\n{c.get('note', '')}\n"
        add_item(c["key"], "class", c["title"], safe_name(c["title"]) + ".md", body, moment(None, stamp), version=6,
                 iri=iri(c, f"class {c['key']}"))
    for c in spec.get("classes", []):
        if c.get("kindOf"):
            if c["kindOf"] not in ids:
                raise SpecError(f"class {c['key']}: kindOf {c['kindOf']!r} is not a class")
            edge(c["key"], c["kindOf"], "subclass_of")
    classes = {c["key"] for c in spec.get("classes", [])}
    parents = {c["key"]: c.get("kindOf") for c in spec.get("classes", [])}
    # A class with a definition has no told members: it is whatever meets its set expression (Data › Rules).
    definitions = {c["key"]: c["definition"] for c in spec.get("classes", []) if c.get("definition")}
    told = Told(parents, isa, definitions)

    # Relation rows, then property rows (whose domain may be a relation row).
    for r in spec.get("relations", []):
        for end in ("domain", "range"):
            if r.get(end) and r[end] not in classes:
                raise SpecError(f"relation {r['key']}: {end} {r[end]!r} is not a class")
        if r.get("type") and r["type"] not in BUILTIN:
            raise SpecError(f"relation {r['key']}: type {r['type']!r} is not built in")
        row = {"id": uid("relation/" + r["key"]), "emoji": r.get("emoji", "↔️"), "label": r["label"]}
        for k in ("inverse", "type"):
            if r.get(k):
                row[k] = r[k]
        for k in BEHAVIOURS:
            if r.get(k):
                row[k] = True
        if iri(r, f"relation {r['key']}"):
            row["iri"] = r["iri"]
        for end in ("domain", "range"):
            if r.get(end):
                row[end] = ids[r[end]]
        rows.append(row)
        rows_by_key[r["key"]] = row | {"key": r["key"], "domainKey": r.get("domain"), "rangeKey": r.get("range")}
    props = {}
    for p in spec.get("properties", []):
        if p["value"] not in VALUES:
            raise SpecError(f"property {p['name']}: value {p['value']!r} is not one of {sorted(VALUES)}")
        if p.get("domain") is None:  # a property of anything, such as a scientific name on species and pests alike
            if p.get("required"):
                raise SpecError(f"property {p['name']}: required needs a domain")
            domain = None
        else:
            domain = ids.get(p["domain"]) or (rows_by_key[p["domain"]]["id"] if p["domain"] in rows_by_key else None)
            if not domain:
                raise SpecError(f"property {p['name']}: domain {p['domain']!r} is neither a class nor a relation")
        row = {"id": uid("property/" + p["name"]), "emoji": p.get("emoji", ""), "label": p["name"], "value": p["value"]}
        if domain:
            row["domain"] = domain
        for k in ("unit", "required", "preset"):
            if p.get(k) is not None:
                row[k] = p[k]
        if p["value"] == "choice":
            choices = p.get("choices")
            if not (isinstance(choices, list) and choices and all(isinstance(c, str) and c for c in choices) and len(set(choices)) == len(choices)):
                raise SpecError(f"property {p['name']}: a choice needs its choices, each a text and each once")
            row["choices"] = choices
        if p.get("many"):
            row["many"] = True
        if iri(p, f"property {p['name']}"):
            row["iri"] = p["iri"]
        rows.append(row)
        if domain:
            props.setdefault(p["domain"], []).append(p)
    kind_of_prop = {p["name"]: p["value"] for p in spec.get("properties", [])}
    shape = {p["name"]: p for p in spec.get("properties", [])}

    def check_values(values, where):
        """Every value under a declared name and of its kind: several only where the row says `many`, a choice one of its choices."""
        for n, v in values.items():
            if n not in kind_of_prop:  # the app would show it without a row: no type, no column in Data
                raise SpecError(f"{where}: property {n!r} is not in properties")
            if isinstance(v, list) and not (shape[n].get("many") and v):
                raise SpecError(f"{where}: {n} has several values, and its property does not say many")
            for one in v if isinstance(v, list) else [v]:
                check_value(n, kind_of_prop[n], one, where)
                if kind_of_prop[n] == "choice" and one not in shape[n]["choices"]:
                    raise SpecError(f"{where}: {n} = {one!r} is not one of {shape[n]['choices']}")

    def expression(e, where):
        """A set expression by key, checked, as the Box holds it by id (Format.md §4, `definition`)."""
        if not (isinstance(e, dict) and len(e) == 1):
            raise SpecError(f"{where}: {e!r} is not a part of a set expression")
        (part, v), = e.items()
        if part == "class":
            if v not in classes:
                raise SpecError(f"{where}: {v!r} is not a class")
            return {"class": ids[v]}
        if part in ("thing", "oneOf"):
            for key in [v] if part == "thing" else v:
                if key not in ids:
                    raise SpecError(f"{where}: {key!r} is not an item")
            return {"thing": ids[v]} if part == "thing" else {"oneOf": [ids[key] for key in v]}
        if part == "not":
            return {"not": expression(v, where)}
        if part in ("and", "or"):
            if not (isinstance(v, list) and v):
                raise SpecError(f"{where}: {part} needs its parts")
            return {part: [expression(x, where) for x in v]}
        if part == "property":
            name, how = v.get("name"), v.get("op")
            if name not in kind_of_prop or how not in COMPARISONS:
                raise SpecError(f"{where}: {v!r} needs the name of a property and an op, one of {list(COMPARISONS)}")
            kind = "number" if kind_of_prop[name] == "integer" else kind_of_prop[name]  # "Group less than 2.5" is a fair question
            for end in {"empty": (), "between": ("value", "to")}.get(how, ("value",)):
                if end not in v:
                    raise SpecError(f"{where}: {name} {how} needs {end}")
                if how != "contains":
                    check_value(name, kind, v[end], where)
                if kind == "choice" and how == "is" and v[end] not in shape[name]["choices"]:
                    raise SpecError(f"{where}: {name} is never {v[end]!r}: its choices are {shape[name]['choices']}")
            return {"property": {k: v[k] for k in ("name", "op", "value", "to") if k in v}}
        if part in QUANTIFIERS:
            word = v.get("relation", "") if isinstance(v, dict) else ""
            back, bare = ("inverse:", word[len("inverse:"):]) if word.startswith("inverse:") else ("", word)
            if bare not in rows_by_key and bare not in BUILTIN:
                raise SpecError(f"{where}: {word!r} is neither a relation row nor a built-in type")
            made = {"relation": back + (rows_by_key[bare]["id"] if bare in rows_by_key else "type:" + bare)}
            if part == "value" and not (isinstance(v.get("to"), dict) and "thing" in v["to"]):
                raise SpecError(f"{where}: value needs the thing it is to")
            if "to" in v:
                made["to"] = expression(v["to"], where)
            if part in QUANTIFIERS[3:]:
                if not (isinstance(v.get("n"), int) and not isinstance(v["n"], bool) and v["n"] >= 0):
                    raise SpecError(f"{where}: {part} needs n, how many")
                made["n"] = v["n"]
            return {part: made}
        raise SpecError(f"{where}: {part!r} is not a part of a set expression")

    def lineage(c):
        while c:
            yield c
            c = parents.get(c)

    def value_source(key, source, where):
        """A value's source (Format.md, a value's source): the property it is the source of, the item has a value
        for; where it was read; the day; and the year the value applies to, when given."""
        if source["property"] not in told.values.get(key, {}):
            raise SpecError(f"{where}: {key} has no value for {source['property']!r}")
        if not str(source.get("address", "")).startswith(("http://", "https://")):
            raise SpecError(f"{where}: a value's source needs the address it was read at")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(source.get("read", ""))):
            raise SpecError(f"{where}: a value's source needs the day it was read, YYYY-MM-DD")
        if "year" in source and not (isinstance(source["year"], int) and not isinstance(source["year"], bool)):
            raise SpecError(f"{where}: year is a whole number")

    # Items.
    for it in spec.get("items", []):
        key, kind, title = it["key"], it["type"], it["title"]
        if kind not in TYPES:
            raise SpecError(f"item {key}: type {kind!r} is not one of {sorted(TYPES)}")
        name = safe_name(title)
        created = moment(it.get("date") or it.get("start"), stamp)
        values = it.get("properties", {})
        check_values(values, f"item {key}")
        told.values[key] = values
        newer = bool(it.get("iri")) or any(isinstance(v, list) for v in values.values())
        common = dict(note=it.get("note"), properties=values, originalURL=it.get("url"), iri=iri(it, f"item {key}"), version=6 if newer else 3)
        if it.get("about") and kind != "note":
            raise SpecError(f"item {key}: only a note is about other items")
        if kind == "note" and it.get("format", "md") == "rtf":
            # An article: a note in the guide's markup, written as a lesson is, without a number.
            if not it.get("body"):
                raise SpecError(f"item {key}: an article needs a body")
            add_item(key, kind, title, name + ".rtf", rtf(title, it["body"]), created, **common)
        elif kind == "note":
            if it.get("format", "md") != "md":
                raise SpecError(f"item {key}: format {it['format']!r} is neither md nor rtf")
            add_item(key, kind, title, name + ".md", f"# {title}\n\n{it.get('body', it.get('note', ''))}\n", created, **common)
        elif kind == "link":
            if not it.get("url", "").startswith(("http://", "https://")):
                raise SpecError(f"item {key}: a link needs an http(s) url")
            plist = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
                     '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n<plist version="1.0"><dict><key>URL</key><string>'
                     f'{it["url"].replace("&", "&amp;")}</string></dict></plist>\n')
            add_item(key, kind, title, name + ".webloc", plist, created, **common)
        elif kind == "person":
            note = (it.get("note") or "").replace("\n", " ")
            vcard = f"BEGIN:VCARD\r\nVERSION:3.0\r\nN:;{title};;;\r\nFN:{title}\r\n" + (f"NOTE:{note}\r\n" if note else "") + "END:VCARD\r\n"
            add_item(key, kind, title, name + ".vcf", vcard, created, **common)
        elif kind == "event":
            if not it.get("start"):
                raise SpecError(f"item {key}: an event needs a start")
            ics = (f"BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Sunshine IT//Souvenance box-maker//EN\r\nBEGIN:VEVENT\r\n"
                   f"UID:{ids.get(key) or uid('item/' + key)}\r\nDTSTART:{ics_stamp(it['start'])}\r\n"
                   + (f"DTEND:{ics_stamp(it['end'])}\r\n" if it.get("end") else "")
                   + f"SUMMARY:{title}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n")
            add_item(key, kind, title, name + ".ics", ics, created, **common)
        elif kind == "place":
            lat, lng = it.get("lat"), it.get("lng")
            if not (isinstance(lat, (int, float)) and isinstance(lng, (int, float)) and -90 <= lat <= 90 and -180 <= lng <= 180):
                raise SpecError(f"item {key}: a place needs lat and lng")
            # GeoJSON (Format.md §4): a Point, longitude first; the reach in metres as a property.
            place = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lng, lat]},
                     "properties": {"radius": it.get("radius", 150), "name": title}}
            add_item(key, kind, title, name + ".place.json", "", created, place=place, **common)
        elif kind == "record":
            add_item(key, kind, title, name + ".record.json", "", created, **common)
        elif kind == "data":
            if not it.get("csv"):
                raise SpecError(f"item {key}: a table needs csv")
            if it.get("rows") is not None and it["rows"] not in classes:
                raise SpecError(f"item {key}: rows {it['rows']!r} is not a class")
            add_item(key, kind, title, name + ".csv", it["csv"].rstrip("\n") + "\n", created, **common)
        elif kind == "image":
            if not it.get("src"):
                raise SpecError(f"item {key}: an image needs src, a URL or a file")
            data = fetch(it["src"], Path(out_dir) / ".images", key)
            size = image_size(data)
            if not size:
                raise SpecError(f"item {key}: {it['src']} is not a JPEG or PNG")
            ext = ".png" if data[:4] == b"\x89PNG" else ".jpg"
            add_item(key, kind, title, name + ext, data, created, media={"width": size[0], "height": size[1]}, **common)

    # A face borrowed from an image: a painting record shows the painting, a species its photo.
    for it in spec.get("items", []):
        if it.get("picture"):
            if kinds.get(it["picture"]) != "image":
                raise SpecError(f"item {it['key']}: picture {it['picture']!r} is not an image")
            sidecars[it["key"]]["picture"] = {"item": ids[it["picture"]]}

    # The definitions, now that every class, word and item they may name is there.
    for c, definition in definitions.items():
        sidecars[c]["definition"] = expression(definition, f"class {c}")

    # Lessons: numbered notes, related to what they use.
    explains = {"key": "_explains", "id": uid("relation/_explains"), "emoji": "🎓", "label": "explains", "inverse": "is explained in"}
    for n, lesson in enumerate(guide.get("lessons", []), 1):
        title = f"{n} · {lesson['title']}"
        add_item(f"lesson-{n}", "note", title, safe_name(title) + ".rtf", rtf(title, lesson["body"]), moment(None, stamp))
        for used in lesson.get("uses", []):
            if used not in ids:
                raise SpecError(f"lesson {n}: uses {used!r}, which is not an item")
            edge(f"lesson-{n}", used, "related", explains)
    # An article explains what it is about, as a lesson explains what it uses.
    about = [(it["key"], used) for it in spec.get("items", []) for used in it.get("about", [])]
    for key, used in about:
        if used not in ids:
            raise SpecError(f"item {key}: is about {used!r}, which is not an item")
        edge(key, used, "related", explains)
    if guide.get("lessons") or about:
        rows.append({k: v for k, v in explains.items() if k != "key"})

    # "is a", sources, and the spec's relations.
    for it in spec.get("items", []):
        for c in ([it["isA"]] if isinstance(it.get("isA"), str) else it.get("isA", [])):
            if c not in classes:
                raise SpecError(f"item {it['key']}: isA {c!r} is not a class")
            if c in definitions:
                raise SpecError(f"item {it['key']}: isA {c!r} is a defined class: its definition decides its members")
            edge(it["key"], c, "instance_of")
            isa.setdefault(it["key"], set()).add(c)
        for source in it.get("cites", []):
            if source not in ids:
                raise SpecError(f"item {it['key']}: cites {source!r}, which is not an item")
            edge(it["key"], source, "cites")
    # What the spec tells of each thing, before anything is asked of it.
    for e in spec.get("edges", []):
        if len(e) >= 3 and e[0] in ids and e[2] in ids and (e[1] in rows_by_key or e[1] in BUILTIN):
            told.relate(e[0], e[1], e[2])
    for it in spec.get("items", []):
        for source in it.get("cites", []):
            told.relate(it["key"], "cites", source)
    loose = []
    for e in spec.get("edges", []):
        x, rel, y, *more = e
        extra = more[0] if more else {}
        for end in (x, y):
            if end not in ids:
                raise SpecError(f"relation {e}: {end!r} is not an item")
        faces = (sidecars[x].get("picture", {}).get("item"), sidecars[y].get("picture", {}).get("item"))
        if rel == "related" and (faces[0] == ids[y] or faces[1] == ids[x]):
            continue  # the face ties them already; as a relation it reads "The Night Watch ↔ The Night Watch"
        if rel in BUILTIN:
            source = (extra.get("properties") or {}) if rel == "cites" else {}
            if "property" in source:
                value_source(x, source, f"relation {e}")
            # One relation a value: each its own id, as the app's maker writes them.
            edge(x, y, rel, note=extra.get("note"), properties=extra.get("properties"), via=f"cites/{source['property']}" if "property" in source else None)
            continue
        if rel not in rows_by_key:
            raise SpecError(f"relation {e}: {rel!r} is neither a relation row nor a built-in type")
        row = rows_by_key[rel]
        for end, want in ((x, row["domainKey"]), (y, row["rangeKey"])):
            if want and told.holds({"class": want}, end) is not True:
                (loose.append if extra.get("loose") else _refuse)(f"{end} {row['label']} …: {end} is not a {want}")
        check_values(extra.get("properties") or {}, f"relation {e}")
        edge(x, y, row.get("type", "related"), {k: v for k, v in row.items() if k in ("id", "emoji", "label", "inverse", "key")},
             extra.get("note"), extra.get("properties"))

    # Every member of a class has its required properties.
    for it in spec.get("items", []):
        for c in isa.get(it["key"], ()):
            for cls in lineage(c):
                for p in props.get(cls, []):
                    if p.get("required") and p["name"] not in it.get("properties", {}):
                        raise SpecError(f"item {it['key']} is a {c} but has no {p['name']}")

    # --- For every room (reference/spec.md): what the spec says beyond its things, held against what it tells. ---
    said = catalogue(spec)
    things = [it["key"] for it in spec.get("items", [])]

    def members(c):
        return [k for k in things if told.holds({"class": c}, k) is True]

    for key, row in rows_by_key.items():
        for k in things if row.get("functional") else ():
            if len(told.ends(k, key)) > 1:
                raise SpecError(f"{k} {row['label']} {' and '.join(told.ends(k, key))}: a thing has this word to one other at most")

    # Sentences: what a relation between two classes says of every member of the first (Model › Sentences).
    for s in spec.get("sentences", []):
        if not (isinstance(s, list) and len(s) in (4, 5)):
            raise SpecError(f"sentence {s}: a class, a relation, how many (and the number), a class")
        a, word, how, n, b = s if len(s) == 5 else s[:3] + [None, s[3]]
        counted = how in QUANTIFIERS[3:]
        if a not in classes or word not in rows_by_key or how not in QUANTIFIERS:
            raise SpecError(f"sentence {s}: starts at a class, by a relation of the spec, with one of {list(QUANTIFIERS)}")
        if counted != (isinstance(n, int) and not isinstance(n, bool) and n >= 0):
            raise SpecError(f"sentence {s}: {how} {'needs' if counted else 'takes no'} number")
        if (b not in ids) if how == "value" else (b not in classes):
            raise SpecError(f"sentence {s}: {b!r} is not {'an item' if how == 'value' else 'a class'}")
        claim = {how: {"relation": word, "to": {"thing" if how == "value" else "class": b}, **({"n": n} if counted else {})}}
        for k in members(a):
            if told.holds(claim, k) is not True:
                raise SpecError(f"sentence {s}: {k} is a {a} and does not meet it")
        row = rows_by_key[word]
        edge(a, b, "related", {k: v for k, v in row.items() if k in ("id", "emoji", "label", "inverse", "key")},
             via=f"{word}/{how}", quantifier={"kind": how, **({"n": n} if counted else {})})

    # "Is never also": two classes no thing is both of (OWL's disjointWith).
    if spec.get("never"):
        never = dict(NEVER, id=uid("relation/_never"))
        for pair in spec["never"]:
            if not (isinstance(pair, list) and len(pair) == 2 and all(c in classes for c in pair)):
                raise SpecError(f"never {pair}: two classes")
            both = [k for k in members(pair[0]) if told.holds({"class": pair[1]}, k) is True]
            if both:
                raise SpecError(f"never {pair}: {both[0]} is both")
            edge(pair[0], pair[1], "related", dict(never, key="_never"), via="never")
        rows.append(never)

    # Questions for Ask, each with what it finds. One that finds nothing, or all of its class, teaches nobody.
    questions = []
    for q in spec.get("questions", []):
        where = f"question {q.get('key')!r}"
        asked = q.get("expression")
        made = expression(asked, where)
        first = asked if "class" in asked else (asked.get("and") or [{}])[0]
        if "class" not in first:
            raise SpecError(f"{where}: starts with the class it is asked of")
        found, of = sum(told.holds(asked, k) is True for k in things), len(members(first["class"]))
        if found in (0, of):
            raise SpecError(f"{where}: finds {'every ' + first['class'] if found else 'nothing'}")
        questions.append({"id": uid("question/" + q["key"]), "expression": made, "count": found})
    if len({q["id"] for q in questions}) < len(questions):
        raise SpecError("questions: a key is used twice")

    def place(to, where):
        """A place in the app a card goes to, as SouvenanceLink writes it: an item, or this Box in a room, in a view, at an item."""
        if "item" in to:
            if to["item"] not in ids:
                raise SpecError(f"{where}: goes to {to['item']!r}, which is not an item")
            return "souvenance://item/" + ids[to["item"]]
        room, view, at = to.get("room"), to.get("view"), to.get("at")
        if room not in ROOMS or (view and view not in ROOMS[room]):
            raise SpecError(f"{where}: goes to {to!r}: a room of {list(ROOMS)}, and a view that room has")
        if at and (at not in ids or room not in ("connect", "box")):
            raise SpecError(f"{where}: goes to {to!r}: at an item, in connect or box")
        query = [("id", uid("box"))] + [(k, v) for k, v in (("view", view), ("at", ids.get(at))) if v]
        return f"souvenance://{'' if room == 'box' else room + '/'}box/{urllib.parse.quote(box, safe='')}?" + "&".join(f"{k}={v}" for k, v in query)

    # The Stack: Sheets as items, leafed through in this order (Format.md §3, §9).
    order = []
    for n, s in enumerate(spec.get("stack", [])):
        key, where = f"sheet-{n}", f"sheet {n + 1}"

        def node(k):
            if k not in ids:
                raise SpecError(f"{where}: shows {k!r}, which is not an item")
            return {"node": ids[k]}

        def words(t):
            return {"text": f"<p>{html.escape(str(t), quote=False)}</p>"}

        if s.get("cover"):
            template, title = "cover", s["cover"]
            cards = ([("hero", node(s["picture"]))] if s.get("picture") else []) + [("title", words(title))] \
                + ([("subtitle", words(s["subtitle"]))] if s.get("subtitle") else [])
        elif s.get("words"):
            if not s.get("body"):
                raise SpecError(f"{where}: words need a body")
            template, title = "words", s["words"]
            body = words(s["body"]) | ({"goesTo": place(s["goesTo"], where)} if s.get("goesTo") else {})
            cards = [("title", words(title)), ("body", body)] + ([("picture", node(s["picture"]))] if s.get("picture") else [])
        elif s.get("show"):
            if not (isinstance(s["show"], list) and len(s["show"]) <= 4 and s.get("title")):
                raise SpecError(f"{where}: shows one to four items, under a title")
            template, title = ("one", "two", "three", "four")[len(s["show"]) - 1], s["title"]
            cards = [(str(i), node(k)) for i, k in enumerate(s["show"])]
        elif s.get("end"):
            template, title, cards = "end", s.get("title", s["end"]), [("title", words(s["end"]))]
        else:
            raise SpecError(f"{where}: a cover, words, show or end")
        sheet = {"id": uid("item/" + key), "template": template,
                 "cards": [{"id": uid(f"card/{key}/{slot}"), "slot": slot, **card} for slot, card in cards]}
        add_item(key, "sheet", title, safe_name(f"{n + 1:02d} {title}") + ".sheet.json",
                 json.dumps(sheet, ensure_ascii=False, indent=2, sort_keys=True), moment(None, stamp), version=6)
        order.append(sheet["id"])

    for k in spec.get("film", []):
        if kinds.get(k) != "image":
            raise SpecError(f"film: {k!r} is not an image")

    def measured(c, where):
        """One side of a check: how many things meet an expression, a figure of a column, the thing with the most or
        the least, or one thing's value."""
        if "count" in c:
            expression(c["count"], where)
            return sum(told.holds(c["count"], k) is True for k in things)
        if "value" in c:
            key, name = c["value"]
            if key not in ids or name not in kind_of_prop:
                raise SpecError(f"{where}: {c['value']} is not an item and a property")
            return told.values.get(key, {}).get(name)
        for which in ("figure", "most", "least"):
            if which in c:
                cls, name, *how = c[which]
                if cls not in classes or name not in kind_of_prop or (which == "figure" and how[:1] not in [[f] for f in FIGURES]):
                    raise SpecError(f"{where}: {c[which]} is not a class, a property" + (f" and one of {list(FIGURES)}" if which == "figure" else ""))
                column = [(told.values[k][name], k) for k in members(cls)
                          if isinstance(told.values[k].get(name), (int, float)) and not isinstance(told.values[k][name], bool)]
                if which == "figure":
                    return figure([v for v, _ in column], how[0])
                if not column:
                    raise SpecError(f"{where}: no {cls} has a number for {name}")
                best = (max if which == "most" else min)(v for v, _ in column)
                first = [k for v, k in column if v == best]
                if len(first) > 1:
                    raise SpecError(f"{where}: {first[0]} and {first[1]} share it")
                return first[0]
        raise SpecError(f"{where}: says a count, a figure, the most, the least or a value")

    # Checks: what the Box's texts say of its own data. One that does not hold stops the build.
    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool)

    for c in spec.get("checks", []):
        where = f"check {c.get('says') or c!r}"
        how = next((h for h in ("is", "less", "more") if h in c), None)
        if not how:
            raise SpecError(f"{where}: compared by is, less or more")
        left, right = measured(c, where), measured(c[how], where) if isinstance(c[how], dict) else c[how]
        if how != "is":
            holds = number(left) and number(right) and (left < right if how == "less" else left > right)
        elif number(left) and number(right):
            # To the digits written: "is 41.5" holds for 41.4967; against another figure, to nine places.
            digits = 9 if isinstance(c[how], dict) else len(repr(right).partition(".")[2]) if isinstance(right, float) else 0
            holds = round(left, digits) == round(right, digits)
        else:
            holds = left == right
        if not holds:
            raise SpecError(f"{where}: does not hold, it is {left!r}" + (f" against {right!r}" if isinstance(c[how], dict) else ""))

    def as_file(value):
        return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")

    extras = ([("questions.json", as_file(questions))] if questions else []) + ([("stack.json", as_file(order))] if order else []) \
        + ([("film.json", as_file([ids[k] for k in spec["film"]]))] if spec.get("film") else [])
    DOUBTS.clear()
    DOUBTS.extend(gates(spec, told, isa, classes, parents, definitions, rows_by_key, edges, ids, kind_of_prop, props))
    WROTE.clear()
    WROTE.update({"rules": len(definitions), "sentences": len(spec.get("sentences", [])), "never": len(spec.get("never", [])),
                  "questions": len(questions), "checks held": len(spec.get("checks", []))})

    # --- The report: what each room of the app gets, against the floor of the Box's size (SKILL.md §9). ---
    without = spec.get("without") or {}
    for key, why in without.items():
        if key not in ROOM or not (isinstance(why, str) and why.strip()):
            raise SpecError(f"without {key!r}: a room of {list(ROOM)}, and why the Box leaves it empty")
    belong = [k for k in things if isa.get(k)]  # the things: what is told to be of a class
    # The rows of a table are records of a class the table names (`rows`). They are what Charts compares; they are
    # not what Connect joins, what a source is asked for one by one, or what a note explains.
    rowed = {k for it in spec.get("items", []) if it["type"] == "data" and it.get("rows") for k in members(it["rows"])}
    own = [k for k in belong if k not in rowed]
    size = spec.get("size") or ("small" if len(own) < 50 else "medium" if len(own) < 140 else "large")
    if size not in SIZES:
        raise SpecError(f"size: {size!r} is not one of {list(SIZES)}")
    column, course = SIZES.index(size), said.get("kind") == "course"
    by_key = {it["key"]: it for it in spec.get("items", [])}
    titles = {c["key"]: c["title"] for c in spec.get("classes", [])}
    articles = [it for it in spec.get("items", []) if it["type"] == "note" and it.get("format") == "rtf"]
    lessons = guide.get("lessons", [])
    REPORT.clear()
    REPORT.update({"size": size, "kind": said.get("kind"), "level": None, "rooms": [], "thin": []})

    def room(key, gets, n=None, ok=None, asked=None):
        """A line of the report. A room is under its floor when its number is, unless `ok` says how it is judged."""
        floor = FLOORS[key][column] if key in FLOORS else None
        REPORT["rooms"].append({"room": key, "name": ROOM[key], "gets": gets, "asked": asked or f"{floor} asked",
                                "ok": n >= floor if ok is None else ok, "without": without.get(key)})

    def of_type(kind):
        return sum(1 for k in kinds.values() if k == kind)

    if course:
        room("story", f"{'Start here and ' if guide.get('start') else ''}{len(lessons)} lessons", asked=f"Start here and {FLOORS['story'][column]} lessons",
             ok=bool(guide.get("start")) and len(lessons) >= FLOORS["story"][column])
        room("articles", f"{len(articles)} articles", len(articles))
    else:
        room("story", "Start here" if guide.get("start") else "no guide", ok=bool(guide.get("start")), asked="Start here")
    room("gallery", f"{of_type('image')} pictures", of_type("image"))
    dated = sum(1 for it in spec.get("items", []) if (it.get("date") or it.get("start")) and it["type"] not in ("link", "image", "data"))
    room("timeline", f"{dated} things with a day of their own", dated)
    room("map", f"{of_type('place')} places", of_type("place"))
    # Connect draws what joins one thing to another: not what a thing is, what it cites or what explains it.
    among = set(own)
    between = [(e[0], e[2]) for e in spec.get("edges", [])
               if e[1] not in ("instance_of", "subclass_of", "cites") and e[0] in among and e[2] in among and e[0] != e[2]]
    alone = [k for k in own if k not in {k for pair in between for k in pair}]
    room("connect", f"{len(between)} relations between {len(own)} things" + (f", {len(alone)} with none ({', '.join(alone[:3])}{'…' if len(alone) > 3 else ''})" if alone else ""),
         ok=len(between) >= len(own) > 0 and len(alone) * 50 <= len(own), asked="as many relations as things, and one thing in fifty at most with none")
    # A record is only its values, and a table of one column says nothing: a class of five records or more has two
    # columns that four in five fill. A person, a place, a note and a picture have something of their own to show.
    bare = []
    for c in sorted(classes - set(definitions)):
        direct = [k for k in belong if c in isa[k] and kinds[k] == "record"]
        columns = sum(1 for name in kind_of_prop if sum(name in told.values[k] for k in direct) * 5 >= len(direct) * 4)
        if len(direct) >= 5 and columns < 2:
            bare.append(titles[c])
    room("records", f"{len(bare)} classes with fewer than two filled columns ({', '.join(bare[:3])}{'…' if len(bare) > 3 else ''})" if bare else "every class of five records or more has two filled columns",
         ok=not bare, asked="two properties that four records in five have")
    # Charts and Statistics compare the members of one class: a category to put across, two amounts to plot.
    sorts = {n for n, kind in kind_of_prop.items() if kind in ("choice", "yes_no")}
    amounts = {n for n, kind in kind_of_prop.items() if kind in ("integer", "number", "decimal", "money")}

    def compared(k):
        return any(n in told.values[k] for n in sorts) and sum(n in told.values[k] for n in amounts) >= 2

    most, best = max(((sum(compared(k) for k in members(c)), c) for c in sorted(classes - set(definitions))), default=(0, None))
    room("charts", f"{most} of {titles[best]} with a choice and two amounts" if most else "no class whose members have a choice and two amounts", most)
    room("tables", f"{of_type('data')} tables", of_type("data"))

    def narrows(c):
        """A rule worth having finds some of the class it starts from, and not all of it."""
        first = definitions[c] if "class" in definitions[c] else (definitions[c].get("and") or [{}])[0]
        return 0 < len(members(c)) < len(members(first["class"]) if "class" in first else belong)

    ruled = sum(1 for c in definitions if narrows(c))
    room("rules", f"{ruled} defined classes with some members and not all", ruled)
    room("sentences", f"{len(spec.get('sentences', []))} sentences", len(spec.get("sentences", [])))
    # No floor: a count cannot tell "a metal is never a nonmetal" from a pair that is true of any two classes.
    room("never", f"{len(spec.get('never', []))} pairs", ok=True, asked="no floor")
    room("ask", f"{len(questions)} questions", len(questions))
    room("stack", f"{len(order)} Sheets", len(order))
    filmed = len(spec.get("film", [])) or min(of_type("image"), 6)
    room("film", f"{filmed} pictures" + ("" if spec.get("film") or not filmed else ", the first by date"), filmed)
    if course:
        # Learn deals a card for each of these, as BoxesCore's Learn reads them: by the names alone, in any language.
        def named(term, name):
            return name.lower() in COURSE_NAMES[term]

        def answered(term, k):
            return any(named(term, n) and str(v).strip() for n, v in told.values.get(k, {}).items())

        taught = {k for k in things if any(named("Understood", p["name"]) for c in isa.get(k, ()) for up in lineage(c) for p in props.get(up, []))}
        exercises = [k for k in things if k not in taught and answered("Question", k) and answered("Answer", k)]
        mistakes = [k for k in things if k not in taught and answered("Mistake", k) and answered("Correction", k)]
        why = sum(1 for e in spec.get("edges", []) if e[0] in taught and e[2] in taught and e[1] in rows_by_key
                  and any(named(term, rows_by_key[e[1]]["label"]) for term in ("builds on", "is confused with")))
        room("learn", f"{len(taught)} concepts, {len(exercises)} exercises, {len(mistakes)} mistakes, {why} relations to explain",
             ok=bool(taught and exercises and mistakes and why), asked="some of each, by the names in reference/course-names.json")
    uncited = [k for k in own if not by_key[k].get("cites")]
    room("sources", f"{len(own) - len(uncited)} of {len(own)} things cite a source", ok=bool(own) and len(uncited) * 10 <= len(own), asked="nine things in ten")

    # The texts, against what the level asks at least (SKILL.md §10): for the youngest the Box is for.
    if said.get("level"):
        REPORT["level"] = max(1, min(said["level"]))
        sentences, article_words, lesson_words = MEASURES[REPORT["level"]]

        def long(text):
            return sum(1 for w in (text or "").split() if re.search(r"\w", w))

        for k in own:
            text = (by_key[k].get("body") or by_key[k].get("note") or "") if kinds[k] == "note" else by_key[k].get("note") or ""
            n = sentences_in(text)
            if n < sentences:
                REPORT["thin"].append(f"the note of {k}: {n} sentences, {sentences} asked")
        for it in articles:
            if long(it["body"]) < article_words:
                REPORT["thin"].append(f"article {it['key']}: {long(it['body'])} words, {article_words} asked")
        for n, lesson in enumerate(lessons if said.get("kind") != "talk" else [], 1):  # a talk's points are as long as its minutes
            if long(lesson["body"]) < lesson_words:
                REPORT["thin"].append(f"lesson {n}: {long(lesson['body'])} words, {lesson_words} asked")
    if strict:
        under = [f"{r['name']}: {r['gets']} ({r['asked']})" for r in REPORT["rooms"] if not (r["ok"] or r["without"])]
        if under or REPORT["thin"]:
            more = len(REPORT["thin"]) - 8
            raise SpecError("under its floor: " + "; ".join(under + REPORT["thin"][:8]) + (f"; and {more} more texts" if more > 0 else ""))

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{box}.mem"
    memory = {"id": uid("box"), "name": box, "exportedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")}
    if spec.get("madeBy"):
        memory["madeBy"] = spec["madeBy"]
    if spec.get("license"):
        memory["license"] = spec["license"]
    memory.update(said)
    keep_dates(target, entries, stamp if "date" not in spec else None)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries + [("memory.json", json.dumps(memory, ensure_ascii=False, indent=2).encode()),
                                     ("relations.jsonl", "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in edges).encode()),
                                     ("relation-labels.json", json.dumps(rows, ensure_ascii=False, indent=2).encode())] + extras:
            if isinstance(data, dict):
                data = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
            # A JPEG does not deflate; stored, it unpacks without inflating.
            method = zipfile.ZIP_STORED if name.endswith((".jpg", ".png")) else zipfile.ZIP_DEFLATED
            z.writestr(zipfile.ZipInfo(f"{box}/{name}", date_time=datetime.now().timetuple()[:6]), data, compress_type=method)
    counts = {}
    for k in kinds.values():
        counts[k] = counts.get(k, 0) + 1
    return target, counts, len(edges), sum("value" not in r for r in rows), sum("value" in r for r in rows), loose


def gates(spec, told, isa, classes, parents, definitions, rows_by_key, edges, ids, kind_of_prop, props):
    """What a quality gate of the app's Box maker would take out (Souvenance's Design/QualityGates.md, 18 December
    2026), as doubts: the build goes on, and the agent fixes each or says why at hand-over. Plain code only."""
    doubts, items = [], spec.get("items", [])
    things = [it for it in items if isa.get(it["key"])]
    by_class = {}
    for it in things:
        for c in isa[it["key"]]:
            while c:
                by_class.setdefault(c, []).append(it)
                c = parents.get(c)

    def fold(t):
        return "".join(ch for ch in unicodedata.normalize("NFKD", t.casefold()) if not unicodedata.combining(ch))

    titles = {c["key"]: c["title"] for c in spec.get("classes", [])}
    # Gate 1: a word of the model that no relation uses.
    used = {e.get("relation") for e in edges}
    doubts += [f"gate 1, unused: no relation says {r['label']!r}" for k, r in rows_by_key.items() if r["id"] not in used]
    # Gate 5: a class with no members, told or defined.
    doubts += [f"gate 5, no members: class {titles[c]!r}" for c in classes if c not in definitions and c not in by_class]
    # Gate 2: a kind posing as a thing, its class's name in its title ("Koffieplantage in schaduw"); or a thing made
    # from a class's name around another ("Koffieplantages in Brazilië"); and a thing no source is cited for.
    names = [fold(t) for t in titles.values() if len(t) > 3]
    cited = {e[0] for e in spec.get("edges", []) if len(e) >= 3 and e[1] == "cites"}
    # The rows of a table cite it, not a page each (the report's Sources leaves them out too).
    rowed = {it["rows"] for it in items if it["type"] == "data" and it.get("rows")}
    for it in things:
        title = fold(it["title"])
        rest = [w for w in title.split() if not any(n in w for n in names)]
        # "The Moon" is one: what is left beside the class's name must be a word of its own.
        if not it.get("iri") and len(rest) < len(title.split()) and any(len(w) > 3 for w in rest) and not any(ch.isdigit() for ch in title):
            doubts.append(f"gate 2, a kind or a phrase: {it['key']} {it['title']!r} holds a class's name: a subclass, a choice, or the thing it names")
        if not it.get("cites") and it["key"] not in cited and not isa[it["key"]] & rowed:
            doubts.append(f"gate 2, no source: {it['key']} {it['title']!r} cites nothing")
    # Duplicates: one thing twice, by its name elsewhere or its title.
    seen = {}
    for it in items:
        for mark in filter(None, (it.get("iri"), "title:" + fold(it["title"]) if isa.get(it["key"]) else None)):
            if mark in seen:
                doubts.append(f"duplicate: {it['key']} and {seen[mark]} are one thing ({mark.removeprefix('title:')})")
            seen.setdefault(mark, it["key"])
    # Gate 3: a word that joins nearly every pair of its two classes says nothing of any one ("diplomatieke relatie").
    # Only relations between members count (a sentence joins the classes themselves), and a class of fewer than five
    # cannot tell: each worked example using one of two data sets is half the pairs, and every link true.
    for k, r in rows_by_key.items():
        domain, range_ = ({ids[it["key"]] for it in by_class.get(r[c], [])} if r[c] else set() for c in ("domainKey", "rangeKey"))
        if min(len(domain), len(range_)) < 5:
            continue
        n = sum(e.get("relation") == r["id"] and e["from"] in domain and e["to"] in range_ for e in edges)
        pairs = len(domain) * len(range_)
        if n >= 10 and n > pairs / 2:
            doubts.append(f"gate 3, too dense: {r['label']!r} joins {n} of {pairs} pairs")
    # Gate 4: a day on 1 January, which is often a year written as a day; give the year as the source does.
    jan = [it["key"] for it in items if str(it.get("date") or it.get("start") or "")[5:10] == "01-01"]
    jan += [f"{it['key']}.{n}" for it in items for n, v in it.get("properties", {}).items() if kind_of_prop.get(n) == "date" and str(v)[5:10] == "01-01"]
    if jan:
        doubts.append(f"gate 4, 1 January: {', '.join(jan[:8])}{' …' if len(jan) > 8 else ''}: the day itself, or only the year?")
    # Gate 6: a number a thousand times off its class's median is often a unit's mistake, and a day to come a slip; not
    # a value with a source of its own. And a symmetric word told from both ends, which shows twice.
    own_source = {(e[0], (e[3].get("properties") or {}).get("property")) for e in spec.get("edges", []) if len(e) > 3 and e[1] == "cites"}
    today = date.today().isoformat()
    for c, ps in props.items():
        for p in ps:
            held = {it["key"]: told.values[it["key"]][p["name"]] for it in by_class.get(c, []) if p["name"] in told.values.get(it["key"], {})}
            amounts = {k: v for k, v in held.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0}
            middle = sorted(amounts.values())[len(amounts) // 2] if len(amounts) >= 4 else None
            off = [k for k, v in amounts.items() if middle and not middle / 1000 < v < middle * 1000]
            if len(off) > max(1, len(amounts) / 20):
                off = []  # no slip of one or two: the quantity itself spans that much, as the elements' densities do
            if p["value"] == "date":
                off += [k for k, v in held.items() if isinstance(v, str) and v[:10] > today and v[:1].isdigit()]
            off = [k for k in off if (k, p["name"]) not in own_source]
            if off:
                doubts.append(f"gate 6, implausible: {p['name']!r} of {', '.join(off[:8])}{' …' if len(off) > 8 else ''}: the unit, or the day?")
    told_pairs = {(e["relation"], e["from"], e["to"]) for e in edges if e.get("relation")}
    for r in rows_by_key.values():
        twice = sum(1 for word, x, y in told_pairs if word == r["id"] and x < y and (word, y, x) in told_pairs) if r.get("symmetric") else 0
        if twice:
            doubts.append(f"gate 6, told twice: {r['label']!r} reads the same both ways and joins {twice} pair{'s' if twice > 1 else ''} from both ends")
    # Gate 5: a property filled for less than 40% of its class (the app's tuned share: half the elements have no
    # electron affinity, and the property is worth having); in a class of one or two, where a share says
    # little, one filled for none.
    for c, ps in props.items():
        members = by_class.get(c, [])
        for p in ps if members else ():
            filled = sum(p["name"] in it.get("properties", {}) for it in members)
            if filled < 0.4 * len(members) if len(members) >= 3 else not filled:
                doubts.append(f"gate 5, thin: {p['name']!r} is filled for {filled} of {len(members)} {titles.get(c, c)}")
    # And a class with members but no property, its own or a kind's above it: nothing to sort or compare them by.
    # Tables are left out: a data item's columns are its values.
    for c in classes:
        line, up = [], c
        while up and up not in line:
            line.append(up)
            up = parents.get(up)
        members = by_class.get(c, [])
        if members and c not in definitions and not any(props.get(k) for k in line) and any(it["type"] != "data" for it in members):
            doubts.append(f"gate 5, bare: class {titles.get(c, c)!r} has {len(members)} member{'s' if len(members) > 1 else ''} and no property")
    # Gate 8: notes that open alike, and notes that only say the title.
    notes = [it["note"].strip() for it in items if it.get("note") and it["type"] != "link"]
    openings = {}
    for n in notes:
        opening = " ".join(n.split()[:3]).casefold()
        openings[opening] = openings.get(opening, 0) + 1
    if len(notes) >= 5:
        doubts += [f"gate 8, filler: {k!r} opens {v} of {len(notes)} notes" for k, v in openings.items() if v > 0.2 * len(notes) and v >= 3]
    doubts += [f"gate 8, repeats: {it['key']}'s note only says its title" for it in items
               if it.get("note") and fold(it["note"].strip(" .")) == fold(it["title"])]
    return doubts


def _refuse(message):
    raise SpecError(message + ' (mark the relation {"loose": true} if that is on purpose)')


if __name__ == "__main__":
    strict, paths = "--strict" in sys.argv, [a for a in sys.argv[1:] if a != "--strict"]
    if len(paths) < 2:
        sys.exit(__doc__)
    try:
        specs = []
        for p in paths[:-1]:
            spec = json.load(open(p, encoding="utf-8"))
            for it in spec.get("items", []):  # an image file is found beside its spec
                if it.get("src") and not it["src"].startswith(("http://", "https://")):
                    it["src"] = str(Path(p).parent / it["src"])
            specs.append(spec)
        spec = merge(specs)
        target, counts, n_edges, n_words, n_props, loose = build(spec, paths[-1], strict)
    except (SpecError, KeyError, ValueError) as e:
        sys.exit(f"refused: {e!r}" if isinstance(e, KeyError) else f"refused: {e}")
    more = "".join(f", {n} {what}" for what, n in WROTE.items() if n)
    print(f"{target}: {', '.join(f'{n} {k}' for k, n in sorted(counts.items()))}; {n_edges} relations, {n_words} words, {n_props} properties{more}")
    for message in loose:
        print(f"loose end, on purpose: {message}")
    print(f"rooms of a {REPORT['size']} {'course' if REPORT['kind'] == 'course' else 'Box'}:")
    for r in REPORT["rooms"]:
        verdict = "left out: " + r["without"] if r["without"] else "ok" if r["ok"] else "under: " + r["asked"]
        print(f"  {r['name']:<24}{r['gets']}  --  {verdict}")
    if REPORT["level"]:
        print(f"texts for ISCED {REPORT['level']}: {len(REPORT['thin'])} under their measure")
        for text in REPORT["thin"][:12]:
            print(f"  {text}")
        if len(REPORT["thin"]) > 12:
            print(f"  and {len(REPORT['thin']) - 12} more")
    for message in DOUBTS:
        print(f"doubt: {message}")
