#!/usr/bin/env python3
"""Reads a web page the user gave as a source and prints it as JSON: `item`, a link item for the spec annotated as a
source ("<site> · <page title> · <accessed> <date>" in `note`, the page's canonical address in `url`), the page's
description and image, its readable text, and with --links the links to other pages on the same site (to follow an
overview page, such as a museum's list of artists, to the pages of the things themselves).
Usage: sources.py <url> [--links] [--text 4000] [--accessed geraadpleegd]"""
import argparse, html, json, re, sys, urllib.parse, urllib.request
from datetime import date

AGENT = "Souvenance-box-maker/1.0 (https://sunshine-it.eu/souvenance/box-maker/)"


def meta(page, name):
    m = re.search(r'<meta\s+(?:property|name)="%s"\s+content="([^"]*)"' % re.escape(name), page, re.I) or \
        re.search(r'<meta\s+content="([^"]*)"\s+(?:property|name)="%s"' % re.escape(name), page, re.I)
    return html.unescape(m.group(1)).strip() if m else ""


def readable(page):
    """The page's own text: <main> when it has one, without scripts, styles, navigation, header and footer."""
    main = re.search(r"<main\b.*?</main>", page, re.S | re.I)
    body = main.group(0) if main else page
    body = re.sub(r"<(script|style|nav|header|footer|noscript|svg)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<(br|p|li|h[1-6]|tr|div)\b[^>]*>", "\n", body, flags=re.I)
    text = html.unescape(re.sub(r"<[^>]+>", " ", body))
    return "\n".join(line for line in (re.sub(r"[ \t]+", " ", l).strip() for l in text.splitlines()) if line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--links", action="store_true")
    ap.add_argument("--text", type=int, default=4000)
    ap.add_argument("--accessed", default="accessed", help="the word for 'accessed' in the Box's language")
    a = ap.parse_args()
    request = urllib.request.Request(a.url, headers={"User-Agent": AGENT, "Accept-Language": "nl,en;q=0.8"})
    with urllib.request.urlopen(request, timeout=60) as r:
        final, page = r.geturl(), r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
    canonical = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', page, re.I)
    url = meta(page, "og:url") or (canonical.group(1) if canonical else final)
    title = meta(page, "og:title") or html.unescape(re.sub(r"\s+", " ", (re.search(r"<title>(.*?)</title>", page, re.S | re.I) or [None, ""])[1])).strip()
    site = meta(page, "og:site_name") or urllib.parse.urlparse(url).netloc.removeprefix("www.")
    out = {"item": {"type": "link", "title": f"{title} – {site}" if site.lower() not in title.lower() else title, "url": url,
                    "note": f"{site} · {title} · {a.accessed} {date.today().isoformat()}"},
           "description": meta(page, "og:description") or meta(page, "description"),
           "image": meta(page, "og:image"), "text": readable(page)[:a.text]}
    whole = readable(page)
    if re.search(r"\{\{[^}]+\}\}", whole):
        out["warning"] = "the page is built by a script in the browser: its text is a template, not content; look for the site's open data"
    if a.links:
        host, seen, links = urllib.parse.urlparse(final).netloc, set(), []
        for href, label in re.findall(r'<a\b[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', page, re.S | re.I):
            target = urllib.parse.urljoin(final, html.unescape(href))
            text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", label))).strip()
            if urllib.parse.urlparse(target).netloc == host and target not in seen and text:
                seen.add(target)
                links.append({"text": text[:120], "url": target})
        out["links"] = links
    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    print()


if __name__ == "__main__":
    main()
