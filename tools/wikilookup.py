#!/usr/bin/env python3
"""
wikilookup: find a Wikipedia article in the local .zim and print its opening as JSON.

Used by gleaner's #glean-index (reply `wiki` / `link` to a glean). gleaner runs in its own
Python environment without libzim, so it calls this with the system python3 (which has
python3-libzim and python3-lxml on fatline, same as connections.py).

    python3 wikilookup.py "Library of Babel"          # one JSON object on stdout
    python3 wikilookup.py --zim ~/zim/x.zim "fuligin"

Output: {"found": true, "title": ..., "url": ..., "intro": ..., "exact": true|false,
         "disambig": bool, "suggestions": [...]}  or  {"found": false, "suggestions": [...]}
"exact" is false when the text wasn't a title and the nearest title suggestion was used.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from connections import REFMARK, Wiki, classes, find_zim, norm  # noqa: E402

import lxml.html  # noqa: E402

__version__ = "0.1.0"
INTRO_MAX = 900          # characters; a Discord post stops at 2000
LONG_TEXT_WORDS = 8      # longer than this is a passage, not a title: suggestions only


def wikipedia_url(title: str) -> str:
    return "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe="()_,'-.:")


def opening(raw: bytes) -> tuple[str, bool]:
    """the first real paragraph of an article, and whether it's a disambiguation page"""
    disambig = bool(re.search(rb"dmbox-disambig|id=.disambigbox", raw))
    root = lxml.html.fromstring(raw)
    try:
        content = root.get_element_by_id("mw-content-text")
    except Exception:
        content = root.find("body") if root.find("body") is not None else root
    for tbl in list(content.iter("table")):          # infoboxes and navboxes are not the opening
        if tbl.getparent() is not None:
            tbl.drop_tree()
    for p in content.iter("p"):
        if "mw-empty-elt" in classes(p):
            continue
        text = REFMARK.sub("", norm(p.text_content()))
        if len(text) > 40 or (text.endswith(":") and len(text) > 10):
            if len(text) > INTRO_MAX:
                cut = text[:INTRO_MAX].rsplit(" ", 1)[0]
                text = cut.rstrip(",;:") + "…"
            if re.search(r"\b(?:may|might|can|most commonly) (?:also )?refers? to\b", text):
                disambig = True
            return text, disambig
    return "", disambig


def lookup(wiki: Wiki, text: str) -> dict:
    text = norm(text).strip(" \"'“”‘’.,;:!?()[]")
    if not text:
        return {"found": False, "suggestions": []}
    exact = None
    if len(text.split()) <= LONG_TEXT_WORDS:
        exact = wiki.exact(text)
    entry = exact
    if entry is None:
        for path in wiki.suggestions(text, 5):
            entry = wiki.entry(path)
            if entry is not None:
                break
    suggestions = [s for s in wiki.suggestions(text, 6)]
    if entry is None:
        return {"found": False, "suggestions": suggestions}
    title = entry.title or entry.path.replace("_", " ")
    intro, disambig = opening(Wiki.html(entry))
    return {
        "found": True,
        "title": title,
        "url": wikipedia_url(title),
        "intro": intro,
        "exact": exact is not None,
        "disambig": disambig,
        "suggestions": [s for s in suggestions if s != title][:5],
    }


def main():
    ap = argparse.ArgumentParser(description="Look a word or title up in the local Wikipedia .zim.")
    ap.add_argument("text")
    ap.add_argument("--zim", help="the Wikipedia .zim (default: biggest wikipedia*.zim in ~/zim)")
    args = ap.parse_args()
    wiki = Wiki(find_zim(args.zim))
    print(json.dumps(lookup(wiki, args.text), ensure_ascii=False))


if __name__ == "__main__":
    main()
