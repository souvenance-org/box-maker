#!/usr/bin/env python3
"""Builds a Souvenance Box package (.mem) from a domain spec (reference/spec.md): classes as notes joined by "is a kind
of", the Box's relation words and property rows (relation-labels.json), items of every plain type with their sidecars,
relations (relations.jsonl), sources cited by the items, and an optional guide: Start here and numbered lessons, as RTF.
Ids are uuid5 of the Box name and each key, so building the same spec again gives a package that updates the same Box.
Refuses a spec with a dangling key, a relation outside its row's domain or range, a value of the wrong type or a
missing required one. Several spec files make one Box (their lists joined), so parts can be filled apart. Images are
downloaded once into <out-dir>/.images and reused. Usage: build_box.py <spec.json> [more.json …] <out-dir>"""
import json, re, struct, sys, time, urllib.request, uuid, zipfile
from datetime import date, datetime, timezone
from pathlib import Path

BUILTIN = {"contains_person": "👤", "at_place": "📍", "at_event": "📅", "is_source_for": "🔗", "related": "↔️",
           "with_person": "🏃", "parent_of": "🌳", "instance_of": "🏷️", "subclass_of": "🗂️", "cites": "📚"}
VALUES = {"text", "integer", "number", "date", "yes_no", "decimal", "money", "time", "duration"}
TYPES = {"note", "link", "person", "event", "place", "record", "data", "image"}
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
    ok = {"text": isinstance(v, str), "integer": isinstance(v, int) and not isinstance(v, bool),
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
        return Path(src).read_bytes()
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


KINDS = ("course", "reference", "collection", "research", "talk")


def catalogue(spec):
    """What a catalogue asks of the Box (Format.md §2), from the spec to memory.json: summary, language, subjects,
    audience, level (ISCED 2011, 0 to 8) and kind. One that would not read is refused, not written."""
    said = {}
    for key in ("summary", "audience"):
        if key in spec:
            if not isinstance(spec[key], str) or not spec[key].strip():
                raise SpecError(f"{key} is not a text")
            said[key] = spec[key].strip()
    if "language" in spec:
        if not isinstance(spec["language"], str) or not re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8})*", spec["language"]):
            raise SpecError(f"language {spec['language']!r} is not a language tag such as nl or en-GB")
        said["language"] = spec["language"]
    if "subjects" in spec:
        subjects = []
        for subject in spec["subjects"] if isinstance(spec["subjects"], list) else [None]:
            subject = {"name": subject} if isinstance(subject, str) else subject
            if not isinstance(subject, dict) or not isinstance(subject.get("name"), str) or not subject["name"].strip():
                raise SpecError("subjects is not a list of names, or of {name, iri}")
            if "iri" in subject and not (isinstance(subject["iri"], str) and re.fullmatch(r"https?://[^\s<>\"]+", subject["iri"])):
                raise SpecError(f"subject {subject['name']}: its iri is not a web address")
            subjects.append({"name": subject["name"].strip(), **({"iri": subject["iri"]} if "iri" in subject else {})})
        said["subjects"] = subjects
    if "level" in spec:
        levels = spec["level"] if isinstance(spec["level"], list) else [spec["level"]]
        if not levels or not all(isinstance(n, int) and not isinstance(n, bool) and 0 <= n <= 8 for n in levels):
            raise SpecError(f"level {spec['level']!r} is not ISCED 2011 levels, whole numbers from 0 to 8")
        said["level"] = sorted(set(levels))
    if "kind" in spec:
        if spec["kind"] not in KINDS:
            raise SpecError(f"kind {spec['kind']!r} is not one of {', '.join(KINDS)}")
        said["kind"] = spec["kind"]
    return said


def build(spec, out_dir):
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
        base, ext = (filename[:-len(".place.json")], ".place.json") if filename.endswith(".place.json") else \
                    (filename[:-len(".record.json")], ".record.json") if filename.endswith(".record.json") else \
                    (filename.rsplit(".", 1)[0], "." + filename.rsplit(".", 1)[1])
        n, name = 0, filename
        while name.lower() in files:
            n += 1
            name = f"{base} {n}{ext}"
        files[name.lower()] = key
        ids[key], kinds[key] = uid("item/" + key), kind
        sidecar = {"schemaVersion": 3, "id": ids[key], "type": kind, "title": title, "created": created, "modified": created,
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

    def edge(x, y, kind, row=None, note=None, properties=None):
        e = {"schemaVersion": 3, "id": uid(f"edge/{x}/{row['key'] if row else kind}/{y}"), "from": ids[x], "to": ids[y],
             "type": kind, "types": [kind], "emoji": row["emoji"] if row else BUILTIN[kind], "created": moment(None, stamp)}
        if row:
            e |= {"label": row["label"], "relation": row["id"]} | ({"inverse": row["inverse"]} if row.get("inverse") else {})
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

    # Classes: a note each; "is a kind of" its parent.
    for c in spec.get("classes", []):
        body = f"# {c['title']}\n\n{c.get('note', '')}\n"
        add_item(c["key"], "note", c["title"], safe_name(c["title"]) + ".md", body, moment(None, stamp))
    for c in spec.get("classes", []):
        if c.get("kindOf"):
            if c["kindOf"] not in ids:
                raise SpecError(f"class {c['key']}: kindOf {c['kindOf']!r} is not a class")
            edge(c["key"], c["kindOf"], "subclass_of")
    classes = {c["key"] for c in spec.get("classes", [])}
    parents = {c["key"]: c.get("kindOf") for c in spec.get("classes", [])}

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
        rows.append(row)
        if domain:
            props.setdefault(p["domain"], []).append(p)
    kind_of_prop = {p["name"]: p["value"] for p in spec.get("properties", [])}

    def lineage(c):
        while c:
            yield c
            c = parents.get(c)

    # Items.
    for it in spec.get("items", []):
        key, kind, title = it["key"], it["type"], it["title"]
        if kind not in TYPES:
            raise SpecError(f"item {key}: type {kind!r} is not one of {sorted(TYPES)}")
        name = safe_name(title)
        created = moment(it.get("date") or it.get("start"), stamp)
        values = it.get("properties", {})
        for n, v in values.items():
            if n not in kind_of_prop:  # the app would show it without a row: no type, no column in Data
                raise SpecError(f"item {key}: property {n!r} is not in properties")
            check_value(n, kind_of_prop[n], v, f"item {key}")
        common = dict(note=it.get("note"), properties=values, originalURL=it.get("url"))
        if kind == "note":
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

    # Lessons: numbered notes, related to what they use.
    explains = {"key": "_explains", "id": uid("relation/_explains"), "emoji": "🎓", "label": "explains", "inverse": "is explained in"}
    for n, lesson in enumerate(guide.get("lessons", []), 1):
        title = f"{n} · {lesson['title']}"
        add_item(f"lesson-{n}", "note", title, safe_name(title) + ".rtf", rtf(title, lesson["body"]), moment(None, stamp))
        for used in lesson.get("uses", []):
            if used not in ids:
                raise SpecError(f"lesson {n}: uses {used!r}, which is not an item")
            edge(f"lesson-{n}", used, "related", explains)
    if guide.get("lessons"):
        rows.append({k: v for k, v in explains.items() if k != "key"})

    # "is a", sources, and the spec's relations.
    for it in spec.get("items", []):
        for c in ([it["isA"]] if isinstance(it.get("isA"), str) else it.get("isA", [])):
            if c not in classes:
                raise SpecError(f"item {it['key']}: isA {c!r} is not a class")
            edge(it["key"], c, "instance_of")
            isa.setdefault(it["key"], set()).add(c)
        for source in it.get("cites", []):
            if source not in ids:
                raise SpecError(f"item {it['key']}: cites {source!r}, which is not an item")
            edge(it["key"], source, "cites")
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
            edge(x, y, rel, note=extra.get("note"), properties=extra.get("properties"))
            continue
        if rel not in rows_by_key:
            raise SpecError(f"relation {e}: {rel!r} is neither a relation row nor a built-in type")
        row = rows_by_key[rel]
        for end, want in ((x, row["domainKey"]), (y, row["rangeKey"])):
            if want and not any(want in lineage(c) for c in isa.get(end, ())):
                (loose.append if extra.get("loose") else _refuse)(f"{end} {row['label']} …: {end} is not a {want}")
        for n, v in (extra.get("properties") or {}).items():
            if n not in kind_of_prop:  # the app would show it without a row: no type, no column in Data
                raise SpecError(f"relation {e}: property {n!r} is not in properties")
            check_value(n, kind_of_prop[n], v, f"relation {e}")
        edge(x, y, row.get("type", "related"), {k: v for k, v in row.items() if k in ("id", "emoji", "label", "inverse", "key")},
             extra.get("note"), extra.get("properties"))

    # Every member of a class has its required properties.
    for it in spec.get("items", []):
        for c in isa.get(it["key"], ()):
            for cls in lineage(c):
                for p in props.get(cls, []):
                    if p.get("required") and p["name"] not in it.get("properties", {}):
                        raise SpecError(f"item {it['key']} is a {c} but has no {p['name']}")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{box}.mem"
    memory = {"id": uid("box"), "name": box, "exportedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")}
    if spec.get("madeBy"):
        memory["madeBy"] = spec["madeBy"]
    if spec.get("license"):
        memory["license"] = spec["license"]
    memory.update(catalogue(spec))
    keep_dates(target, entries, stamp if "date" not in spec else None)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in entries + [("memory.json", json.dumps(memory, ensure_ascii=False, indent=2).encode()),
                                     ("relations.jsonl", "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in edges).encode()),
                                     ("relation-labels.json", json.dumps(rows, ensure_ascii=False, indent=2).encode())]:
            if isinstance(data, dict):
                data = json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
            # A JPEG does not deflate; stored, it unpacks without inflating.
            method = zipfile.ZIP_STORED if name.endswith((".jpg", ".png")) else zipfile.ZIP_DEFLATED
            z.writestr(zipfile.ZipInfo(f"{box}/{name}", date_time=datetime.now().timetuple()[:6]), data, compress_type=method)
    counts = {}
    for k in kinds.values():
        counts[k] = counts.get(k, 0) + 1
    return target, counts, len(edges), sum("value" not in r for r in rows), sum("value" in r for r in rows), loose


def _refuse(message):
    raise SpecError(message + ' (mark the relation {"loose": true} if that is on purpose)')


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    try:
        specs = []
        for p in sys.argv[1:-1]:
            spec = json.load(open(p, encoding="utf-8"))
            for it in spec.get("items", []):  # an image file is found beside its spec
                if it.get("src") and not it["src"].startswith(("http://", "https://")):
                    it["src"] = str(Path(p).parent / it["src"])
            specs.append(spec)
        spec = merge(specs)
        target, counts, n_edges, n_words, n_props, loose = build(spec, sys.argv[-1])
    except (SpecError, KeyError, ValueError) as e:
        sys.exit(f"refused: {e!r}" if isinstance(e, KeyError) else f"refused: {e}")
    print(f"{target}: {', '.join(f'{n} {k}' for k, n in sorted(counts.items()))}; {n_edges} relations, {n_words} words, {n_props} properties")
    for message in loose:
        print(f"loose end, on purpose: {message}")
