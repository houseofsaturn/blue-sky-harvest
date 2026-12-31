#!/usr/bin/env python3
"""
Test the shelf: seasons, the master list (.txt and .epub), and that nothing is ever overwritten.

    python3 gleaner/tests/test_shelf.py
"""
import datetime as dt
import io
import re
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import shelf  # noqa: E402

failures = 0
UTC = dt.timezone.utc


def check(name, ok, detail=""):
    global failures
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"  {detail}"))
    if not ok:
        failures += 1


def png(shade=128):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (900, 1200), (shade, 90, 40)).save(buf, "PNG")
    return buf.getvalue()


def main():
    print("seasons")
    known = {   # published UTC times
        ("autumn", 2026): dt.datetime(2026, 9, 23, 0, 5, tzinfo=UTC),
        ("winter", 2026): dt.datetime(2026, 12, 21, 20, 50, tzinfo=UTC),
        ("spring", 2027): dt.datetime(2027, 3, 20, 20, 24, tzinfo=UTC),
        ("summer", 2027): dt.datetime(2027, 6, 21, 14, 11, tzinfo=UTC),
    }
    for (name, year), when in known.items():
        got = shelf.season_start(name, year)
        check(f"{name} {year} starts within 5 minutes of {when:%d %b %H:%M}", abs((got - when).total_seconds()) < 300, got)
    check("30 Dec 2026 is winter-2026-27", shelf.season_for(dt.datetime(2026, 12, 30, 21, tzinfo=UTC)).slug == "winter-2026-27")
    check("1 Dec 2026 is autumn-2026", shelf.season_for(dt.datetime(2026, 12, 1, tzinfo=UTC)).slug == "autumn-2026")
    check("5 Jan 2027 is still winter-2026-27", shelf.season_for(dt.datetime(2027, 1, 5, tzinfo=UTC)).slug == "winter-2026-27")
    check("25 Mar 2027 is spring-2027", shelf.season_for(dt.datetime(2027, 3, 25, tzinfo=UTC)).slug == "spring-2027")
    check("heading is plain: 'winter 2026-27'", shelf.season_for(dt.datetime(2027, 1, 5, tzinfo=UTC)).heading == "winter 2026-27")

    root = Path(tempfile.mkdtemp())
    sh = shelf.Shelf(root)
    t = lambda d, h=12: dt.datetime(2026, 12, d, h, tzinfo=UTC)

    print("adding things (winter)")
    sh.add("article", "Cross-Post Minimalism", "Nuda Paper", data=b"EPUB1", filename="Cross-Post Minimalism.epub",
           source="https://nudapaper.com/cross-post-minimalism/", when=t(30, 21))
    sh.add("glean", "slop", when=t(30, 21, ) + dt.timedelta(minutes=1))
    sh.add("glean", "And so I began to conspire", when=t(30, 21) + dt.timedelta(minutes=2))
    sh.add("article", "The Attention Economy Is Over", "Kevin Munger", data=b"EPUB2", filename="attention.epub",
           when=t(30, 22))
    sh.add("image", "garden", data=png(), filename="1234-1-garden.png", when=t(30, 22) + dt.timedelta(minutes=5))
    sh.add("music", "Bäbi", "Milford Graves", source="https://example.org/babi", when=t(30, 23))
    sh.add("book", "Labyrinths", "Jorge Luis Borges — and others", data=b"BOOK", filename="Labyrinths.epub",
           when=t(31, 9))
    sh.add("glean", "fuligin", when=t(31, 10))
    sh.add("article", "Cross-Post Minimalism", "Nuda Paper", data=b"EPUB1-again", filename="Cross-Post Minimalism.epub",
           when=t(31, 11))
    folder = root / "winter-2026-27"
    txt = (folder / "winter-2026-27.txt").read_text().splitlines()
    want = [
        "winter 2026-27",
        "",
        "Cross-Post Minimalism - Nuda Paper",
        "“slop”",
        "“And so I began to conspire”",
        "The Attention Economy Is Over - Kevin Munger",
        "[image 1]",
        "♪ Bäbi - Milford Graves",
        "LABYRINTHS - Jorge Luis Borges - and others",
        "“fuligin”",
        "Cross-Post Minimalism - Nuda Paper",
    ]
    check("master list reads exactly as designed", txt == want, "\n".join(txt))
    check("no em dash anywhere in the list", "—" not in "\n".join(txt) and "–" not in "\n".join(txt))
    check("no dates or links in the list", not re.search(r"20\d\d-|http", "\n".join(txt[1:])))
    files = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
    check("files kept behind the list, nothing overwritten (the same article twice = two copies)",
          "articles/Cross-Post Minimalism.epub" in files and "articles/Cross-Post Minimalism (2).epub" in files
          and "books/Labyrinths.epub" in files and "images/001-1234-1-garden.png" in files, files)
    items = sh.items(shelf.season_for(t(30)))
    check("facts kept quietly in items.jsonl (when, source)",
          items[0]["source"].startswith("https://nudapaper") and items[0]["when"].startswith("2026-12-30T21:00"))

    print("the season's book for cyby")
    with zipfile.ZipFile(folder / "winter-2026-27.epub") as z:
        names = z.namelist()
        page = next(z.read(n).decode() for n in names if n.endswith("list.xhtml"))
        imgs = [n for n in names if n.endswith(".jpg")]
    check("gleans in italics", "<i>slop</i>" in page and "<i>And so I began to conspire</i>" in page)
    check("books in small capitals", '<span class="sc">LABYRINTHS</span> - Jorge Luis Borges' in page, page[:600])
    check("music with its note", "♪</span> Bäbi - Milford Graves" in page)
    check("the image itself, greyscale, in the book", len(imgs) == 1 and "<img src=\"images/001.jpg\"" in page, imgs)
    from PIL import Image
    with zipfile.ZipFile(folder / "winter-2026-27.epub") as z:
        im = Image.open(io.BytesIO(z.read(imgs[0])))
    check("image is greyscale and narrow enough for cyby", im.mode == "L" and im.width == 600, (im.mode, im.width))
    check("heading in the book", "<h1>winter 2026-27</h1>" in page)

    print("another season")
    sh.add("article", "An autumn thing", "Someone", data=b"x", filename="autumn.epub",
           when=dt.datetime(2026, 11, 20, tzinfo=UTC))
    check("autumn goes in its own folder", (root / "autumn-2026" / "autumn-2026.txt").read_text().splitlines()
          == ["autumn 2026", "", "An autumn thing - Someone"])
    check("winter untouched by it", len(sh.items(shelf.season_for(t(30)))) == 9)

    print("tidying names")
    sh.add("book", "Labyrinths", "Borges, Jorge Luis", when=t(31, 13))
    sh.add("article", "How to Archive", "Born Digital; Helen Vogelsong-Donahue", when=t(31, 13, ) + dt.timedelta(minutes=1))
    sh.add("music", "Power Tools - 1987 Strange Meeting (Jazz RockFusion - United States) A1 Strange Meeting",
           when=t(31, 13) + dt.timedelta(minutes=2))
    sh.add("music", "Ken-Ichiro Isoda: Natural Trip (1990) [Full Album]", when=t(31, 13) + dt.timedelta(minutes=3))
    tail = (folder / "winter-2026-27.txt").read_text().splitlines()[-4:]
    check("surname-first authors turned round, semicolons become commas, video clutter trimmed", tail == [
        "LABYRINTHS - Jorge Luis Borges",
        "How to Archive - Born Digital, Helen Vogelsong-Donahue",
        "♪ Power Tools - 1987 Strange Meeting",
        "♪ Ken-Ichiro Isoda: Natural Trip (1990)",
    ], tail)

    print("odd input")
    sh.add("glean", "  a passage\nacross   two lines ", when=t(31, 12))
    lines = (folder / "winter-2026-27.txt").read_text().splitlines()
    check("passages become one line", "“a passage across two lines”" in lines, lines[-6:])
    try:
        sh.add("poem", "x")
        check("unknown kinds refused", False)
    except ValueError:
        check("unknown kinds refused", True)

    print()
    print("all passed" if failures == 0 else f"{failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
