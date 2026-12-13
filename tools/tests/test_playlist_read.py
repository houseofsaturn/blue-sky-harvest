#!/usr/bin/env python3
"""Tests for tools/playlist_read.py on made-up pages (no network).  python3 tools/tests/test_playlist_read.py"""
import json
import os
import subprocess
import sys
import tempfile

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "playlist_read.py")

tracks = [{"uri": f"spotify:track:{i:022d}", "uid": str(i), "title": f"Song &amp; {i}",
           "subtitle": "Artist A, Artist B" if i == 2 else f"Artist {i}"} for i in range(1, 41)]
tracks.insert(5, dict(tracks[0]))                       # a repeat: must be dropped
data = {"props": {"pageProps": {"state": {"data": {"entity": {
    "name": "Made Up Mix", "trackList": tracks}}}}}}
page = ('<html><head><meta property="og:title" content="Wrong Name"></head><body>'
        '<script id="__NEXT_DATA__" type="application/json">' + json.dumps(data) + '</script></body></html>')

tmp = tempfile.mkdtemp()
good, bad = os.path.join(tmp, "good.html"), os.path.join(tmp, "bad.html")
open(good, "w", encoding="utf-8").write(page)
open(bad, "w", encoding="utf-8").write("<html><body>Please log in</body></html>")


def run(*args):
    return subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True, timeout=30)


n = 0


def check(cond, msg):
    global n
    n += 1
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


r = run("--file", good, "--n", "30")
lines = r.stdout.splitlines()
check(r.returncode == 0, "reads the page\n" + r.stderr)
check(lines[0] == "# title: Made Up Mix (first 30)", "title from the data, not og:title\n" + lines[0])
check("# kind: song" in lines, "kind: song header")
body = [l for l in lines if not l.startswith("#")]
check(len(body) == 30, f"first 30 only, got {len(body)}")
check(body[0] == "1 | Artist 1 | Song & 1", "html entities decoded\n" + body[0])
check(body[1] == "2 | Artist A, Artist B | Song & 2", "non-breaking space cleaned\n" + body[1])
check(len({l.split(" | ")[2] for l in body}) == 30, "repeat dropped")
out = os.path.join(tmp, "list.txt")
r = run("--file", good, "--n", "5", "--out", out)
check("Wrote 5 of 40" in r.stdout and len(open(out, encoding="utf-8").read().splitlines()) == 9, "--out writes a file")
r = run("--file", bad)
check(r.returncode != 0 and "no embedded data block" in r.stderr, "says what it found when nothing matches\n" + r.stderr)
check(run("https://open.spotify.com/playlist/6JKOnJvxZQVjC35TLOLojk?si=abc", "--file", good).returncode == 0, "link form accepted")
print(f"playlist_read: {n} checks passed")
