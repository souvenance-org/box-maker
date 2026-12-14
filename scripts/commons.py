#!/usr/bin/env python3
"""Finds images on Wikimedia Commons and prints them as image items for a spec (reference/spec.md): a thumbnail URL as
`src`, the file's Commons page as `url`, and its author, license and credit in `note`, so whoever uses the Box can see
what the picture may be used for. Whether a license fits the use is the user's to judge.
Usage: commons.py search "<query>" [-n 5] [--width 1280]      what Commons has, to choose from
       commons.py files "File:A.jpg" "File:B.jpg" … [--width 1280]   those files, as items"""
import argparse, html, json, re, sys, urllib.parse, urllib.request

API = "https://commons.wikimedia.org/w/api.php"
AGENT = "Souvenance-box-maker/1.0 (https://github.com/souvenance-org/box-maker)"


def call(params):
    url = API + "?" + urllib.parse.urlencode(params | {"format": "json", "formatversion": 2})
    answer = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60))
    # Commons says why it gave nothing ("Search is currently too busy"). Printed as [], that reads as "no images".
    if "error" in answer:
        error = answer["error"]
        sys.exit(f"Commons did not answer: {str(error.get('info') or error.get('code') or error).rstrip('.')}. Try again in a minute.")
    return answer


def plain(value):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", value or ""))).strip()


def items(pages):
    made = []
    for page in pages:
        info = (page.get("imageinfo") or [None])[0]
        if not info or info.get("mime") not in ("image/jpeg", "image/png"):
            continue
        meta = info.get("extmetadata", {})
        get = lambda k: plain(meta.get(k, {}).get("value"))
        title = re.sub(r"\.(jpe?g|png)$", "", page["title"].removeprefix("File:"), flags=re.I).replace("_", " ")
        credit = " · ".join(x for x in (get("Artist"), get("LicenseShortName"), "Wikimedia Commons") if x)
        made.append({"type": "image", "title": title, "src": info.get("thumburl") or info["url"],
                     "url": info["descriptionurl"], "note": credit,
                     "license": get("LicenseShortName"), "size": [info["width"], info["height"]],
                     "description": get("ImageDescription")[:300]})
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["search", "files"])
    ap.add_argument("terms", nargs="+")
    ap.add_argument("-n", type=int, default=5)
    ap.add_argument("--width", type=int, default=1280)
    a = ap.parse_args()
    props = {"action": "query", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": a.width}
    if a.mode == "search":
        found = call(props | {"generator": "search", "gsrsearch": " ".join(a.terms) + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": a.n})
        pages = sorted(found.get("query", {}).get("pages", []), key=lambda p: p.get("index", 0))
        if not pages and found.get("warnings"):  # nothing found, and Commons has something to say about the search
            sys.exit(f"Commons found nothing and warns: {json.dumps(found['warnings'], ensure_ascii=False)}")
    else:
        pages = []
        for i in range(0, len(a.terms), 50):
            batch = [t if t.startswith("File:") else "File:" + t for t in a.terms[i:i + 50]]
            pages += call(props | {"titles": "|".join(batch)}).get("query", {}).get("pages", [])
    json.dump(items(pages), sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
