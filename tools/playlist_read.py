#!/usr/bin/env python3
"""playlist_read.py 0.1: list the first N tracks of a PUBLIC Spotify playlist, with no Spotify account.

    python3 playlist_read.py https://open.spotify.com/playlist/6JKOnJvxZQVjC35TLOLojk --n 30
    python3 playlist_read.py PLAYLIST_URL_OR_ID --n 30 --out lists/numero-95.txt
    python3 playlist_read.py --file saved_page.html        # read a page you saved yourself

It reads the playlist's public embed page (the one a website uses to show a little Spotify
player), the same page any browser can open. This is NOT an official Spotify interface, so it
can stop working without warning, and it is only meant for a few tracks now and then. It
never logs in and writes nothing to ctx.fm.

Output is a list file in the same shape ctx_collage.py reads:  rank | artist | title
(plus "# title:", "# kind: song" and "# source:" lines). Nothing is printed except the list
unless nothing is found, in which case --debug-style notes say what the page contained.
"""
import argparse
import html as htmllib
import json
import re
import sys
import urllib.error
import urllib.request

VERSION = "0.1"
EMBED = "https://open.spotify.com/embed/playlist/{id}"
UA = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"


def playlist_id(arg):
    m = re.search(r"playlist[/:]([A-Za-z0-9]{10,40})", arg)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9]{10,40}", arg):
        return arg
    sys.exit(f"Can't find a playlist id in {arg!r}")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        sys.exit(f"The page answered {e.code}.")
    except urllib.error.URLError as e:
        sys.exit(f"No answer from the page ({e.reason}).")


def page_data(page):
    m = re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def walk(obj):
    """Every dict anywhere inside obj."""
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk(v)


def clean(text):
    return re.sub(r"\s+", " ", htmllib.unescape(str(text or ""))).strip()


def tracks_from(data):
    """Tracks in page order: a dict with a spotify:track: uri and a title; the artist(s) are its subtitle."""
    out, seen = [], set()
    for d in walk(data):
        uri = d.get("uri")
        if isinstance(uri, str) and uri.startswith("spotify:track:") and d.get("title") and uri not in seen:
            seen.add(uri)
            out.append({"artist": clean(d.get("subtitle")), "title": clean(d["title"]), "uri": uri})
    return out


def playlist_name(data, page):
    for d in walk(data):
        if "trackList" in d and (d.get("name") or d.get("title")):
            return clean(d.get("name") or d.get("title"))
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', page)
    return clean(m.group(1)) if m else "Playlist"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("playlist", nargs="?", help="playlist link or id")
    p.add_argument("--n", type=int, default=30, help="how many tracks to keep (default 30)")
    p.add_argument("--out", help="write the list here instead of printing it")
    p.add_argument("--file", help="read a saved copy of the page instead of fetching it")
    a = p.parse_args()
    if not a.playlist and not a.file:
        p.error("give a playlist link or --file")

    source = a.playlist or a.file
    if a.file:
        page = open(a.file, encoding="utf-8", errors="replace").read()
    else:
        page = fetch(EMBED.format(id=playlist_id(a.playlist)))
    data = page_data(page)
    tracks = tracks_from(data) if data else []
    if not tracks:
        why = ("the page has no embedded data block" if data is None else
               "the page has a data block but no tracks I recognise (Spotify may have changed it)")
        sys.exit(f"Found no tracks: {why}. Page size {len(page)} bytes; "
                 f"start: {clean(page[:160])!r}")

    kept = tracks[:a.n]
    lines = [f"# title: {playlist_name(data, page)} (first {len(kept)})",
             "# kind: song",
             f"# source: {source}",
             "# format: rank | artist | title"]
    lines += [f"{i} | {t['artist']} | {t['title']}" for i, t in enumerate(kept, 1)]
    text = "\n".join(lines) + "\n"
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        print(f"Wrote {len(kept)} of {len(tracks)} tracks to {a.out}")
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
