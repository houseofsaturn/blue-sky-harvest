"""
shelf: gleaner's quiet archive of everything it delivers, filed by season.

    ~/shelf/winter-2026-27/
        winter-2026-27.txt      the master list: one line per thing, in arrival order, nothing else
        winter-2026-27.epub     the same list as a small book for cyby (italics, small capitals, the images)
        items.jsonl             the facts behind the list (when, kind, source), one JSON object per line
        articles/ books/ images/

Seasons run from solstice or equinox to the next, named plainly: spring-2027, summer-2027,
autumn-2027, winter-2027-28. Nothing on the shelf is ever edited or removed (JC, 30 Dec 2026):
whatever is gathered sits side by side, and the threads between things are found later.

Line formats (always a plain hyphen, never an em dash):
    glean (word or passage)   “slop”                         italic in the EPUB
    article / sstack          Title - Author
    book                      LABYRINTHS - Jorge Luis Borges small capitals in the EPUB
    music                     ♪ Album - Artist
    image                     [image 3]                      the picture itself in the EPUB
"""
from __future__ import annotations

import datetime as dt
import html
import io
import json
import math
import os
import re
import threading
from pathlib import Path

SHELF_DIR = Path(os.path.expanduser(os.environ.get("SHELF_DIR", "~/shelf")))
KINDS = ("glean", "article", "book", "music", "image")
FOLDERS = {"article": "articles", "book": "books", "image": "images"}
EPUB_IMAGE_WIDTH = 600          # keeps a season's book small; cyby's screen is 758 wide

_lock = threading.Lock()


# --------------------------------------------------------------------------
# seasons: solstices and equinoxes (Meeus, Astronomical Algorithms, ch. 27)
# --------------------------------------------------------------------------

_MEAN = {   # mean instants (JDE) for years 2000-3000, as polynomials in Y = (year - 2000) / 1000
    "spring": (2451623.80984, 365242.37404, 0.05169, -0.00411, -0.00057),
    "summer": (2451716.56767, 365241.62603, 0.00325, 0.00888, -0.00030),
    "autumn": (2451810.21715, 365242.01767, -0.11575, 0.00337, 0.00078),
    "winter": (2451900.05952, 365242.74049, -0.06223, -0.00823, 0.00032),
}
_TERMS = (
    (485, 324.96, 1934.136), (203, 337.23, 32964.467), (199, 342.08, 20.186), (182, 27.85, 445267.112),
    (156, 73.14, 45036.886), (136, 171.52, 22518.443), (77, 222.54, 65928.934), (74, 296.72, 3034.906),
    (70, 243.58, 9037.513), (58, 119.81, 33718.147), (52, 297.17, 150.678), (50, 21.02, 2281.226),
    (45, 247.54, 29929.562), (44, 325.15, 31555.956), (29, 60.93, 4443.417), (18, 155.12, 67555.328),
    (17, 288.79, 4562.452), (16, 198.04, 62894.029), (14, 199.76, 31436.921), (12, 95.39, 14577.848),
    (12, 287.11, 31931.756), (12, 320.81, 34777.259), (9, 227.73, 1222.114), (8, 15.45, 16859.074),
)


def season_start(season: str, year: int) -> dt.datetime:
    """the UTC moment a season begins in a given year (within a minute or two)"""
    y = (year - 2000) / 1000
    a = _MEAN[season]
    jde0 = a[0] + a[1] * y + a[2] * y ** 2 + a[3] * y ** 3 + a[4] * y ** 4
    t = (jde0 - 2451545.0) / 36525
    w = math.radians(35999.373 * t - 2.47)
    dl = 1 + 0.0334 * math.cos(w) + 0.0007 * math.cos(2 * w)
    s = sum(A * math.cos(math.radians(B + C * t)) for A, B, C in _TERMS)
    jde = jde0 + 0.00001 * s / dl
    return dt.datetime(2000, 1, 1, 12, tzinfo=dt.timezone.utc) + dt.timedelta(days=jde - 2451545.0)


class Season:
    def __init__(self, name: str, year: int):
        self.name, self.year = name, year            # winter 2026 = winter 2026-27
        order = ("spring", "summer", "autumn", "winter")
        self.start = season_start(name, year)
        nxt = order[(order.index(name) + 1) % 4]
        self.end = season_start(nxt, year + 1 if name == "winter" else year)

    @property
    def slug(self) -> str:
        if self.name == "winter":
            return f"winter-{self.year}-{(self.year + 1) % 100:02d}"
        return f"{self.name}-{self.year}"

    @property
    def heading(self) -> str:
        return self.slug.replace("-", " ", 1)           # "winter 2026-27"

    def __repr__(self):
        return f"Season({self.slug}, {self.start:%Y-%m-%d %H:%M}Z to {self.end:%Y-%m-%d %H:%M}Z)"


def season_for(when: dt.datetime) -> Season:
    if when.tzinfo is None:
        when = when.astimezone()                        # local time on fatline
    when = when.astimezone(dt.timezone.utc)
    for year in (when.year, when.year - 1):
        for name in ("winter", "autumn", "summer", "spring"):
            s = Season(name, year)
            if s.start <= when < s.end:
                return s
    raise ValueError(f"no season for {when}")


# --------------------------------------------------------------------------
# the master list
# --------------------------------------------------------------------------

def clean(text: str) -> str:
    """one line, plain hyphens"""
    text = " ".join(str(text or "").split())
    return text.replace(" — ", " - ").replace(" – ", " - ").replace("—", "-")


_SURNAME_FIRST = re.compile(r"^\s*([^,\d]{2,40}),\s*([^,\d]{2,40})\s*$")
_VIDEO_CLUTTER = re.compile(
    r"\s*[\[(](?:full\s+(?:album|lp|ep)|official\s+(?:music\s+)?(?:video|audio|visuali[sz]er)|"
    r"(?:hd|hq|4k)(?:\s+audio)?|audio|lyrics?(?:\s+video)?|visuali[sz]er|remaster(?:ed)?(?:\s+\d{4})?|"
    r"vinyl\s+rip|full\s+album\s+stream)[\])]", re.I)


def tidy_author(author: str) -> str:
    """'Borges, Jorge Luis' -> 'Jorge Luis Borges'; 'A; B; C' -> 'A, B, C' (books and articles)"""
    parts = [p.strip() for p in re.split(r"\s*;\s*|\s+&\s+(?=[^,]+,)", author or "") if p.strip()]
    out = []
    for p in parts:
        m = _SURNAME_FIRST.match(p)
        if m and len(m.group(1).split()) <= 3 and len(m.group(2).split()) <= 3:
            p = f"{m.group(2).strip()} {m.group(1).strip()}"
        out.append(p)
    return ", ".join(out)


def tidy_music(title: str) -> str:
    """trim video clutter from names that came from YouTube: [Full Album], (Official Video)…"""
    t = _VIDEO_CLUTTER.sub("", title or "")
    t = re.sub(r"\s+(?:full\s+album|official\s+video)\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*\([^()]*\w\s-\s\w[^()]*\)", "", t)          # uploaders' "(Jazz Rock - United States)"
    t = re.sub(r"\s+[A-D][1-9]\d?\s+\S.*$", "", t)                # a vinyl side/track code and what follows
    return t.strip(" -|") or (title or "").strip()


def txt_line(item: dict) -> str:
    kind, text, who = item["kind"], clean(item.get("text")), clean(item.get("author"))
    if kind == "glean":
        return f"“{text}”"
    if kind == "image":
        return f"[image {item.get('image_no', '?')}]"
    if kind == "book":
        text = text.upper()
    line = f"{text} - {who}" if who else text
    return f"♪ {line}" if kind == "music" else line


def html_line(item: dict) -> str:
    kind, text, who = item["kind"], clean(item.get("text")), clean(item.get("author"))
    e = html.escape
    if kind == "glean":
        return f'<p class="glean"><i>{e(text)}</i></p>'
    if kind == "image":
        return (f'<div class="image"><img src="{e(item["epub_image"])}" alt="image {item.get("image_no", "")}"/></div>'
                if item.get("epub_image") else f"<p>[image {item.get('image_no', '?')}]</p>")
    if kind == "book":   # small capitals made by hand: crengine's own small-caps depend on the font
        body = f'<span class="sc">{e(text.upper())}</span>'
    else:
        body = e(text)
    if who:
        body += f" - {e(who)}"
    if kind == "music":
        body = f'<span class="note">♪</span> {body}'
    return f'<p class="{kind}">{body}</p>'


CSS = """
body { margin: 0 1em; }
h1 { font-size: 1.2em; font-weight: normal; letter-spacing: 0.05em; margin: 2em 0 1.5em; }
p { margin: 0 0 0.9em; text-indent: 0; text-align: left; }
.sc { font-size: 0.82em; letter-spacing: 0.06em; }
.note { color: #666; }
.image { margin: 1em 0 1.4em; text-align: center; }
.image img { max-width: 100%; }
"""


class Shelf:
    def __init__(self, root: Path = SHELF_DIR):
        self.root = Path(root)

    def folder(self, season: Season) -> Path:
        return self.root / season.slug

    def items(self, season: Season) -> list[dict]:
        path = self.folder(season) / "items.jsonl"
        if not path.exists():
            return []
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
        return out

    def add(self, kind: str, text: str, author: str = "", data: bytes | None = None, filename: str = "",
            source: str = "", when: dt.datetime | None = None, rebuild: bool = True) -> dict:
        """Put one thing on the shelf, in the season it arrived. Never edits what's already there."""
        if kind not in KINDS:
            raise ValueError(f"unknown kind {kind!r}")
        when = when or dt.datetime.now().astimezone()
        if when.tzinfo is None:
            when = when.astimezone()
        season = season_for(when)
        with _lock:
            folder = self.folder(season)
            folder.mkdir(parents=True, exist_ok=True)
            existing = self.items(season)
            if kind == "music":
                text = tidy_music(text)
            elif kind in ("book", "article"):
                author = tidy_author(author)
            item = {"n": len(existing) + 1, "when": when.isoformat(timespec="seconds"), "kind": kind,
                    "text": clean(text), "author": clean(author)}
            if source:
                item["source"] = source
            if kind == "image":
                item["image_no"] = 1 + sum(1 for i in existing if i["kind"] == "image")
            if data is not None and kind in FOLDERS:
                sub = folder / FOLDERS[kind]
                sub.mkdir(exist_ok=True)
                name = safe_name(filename or text or kind)
                if kind == "image":
                    name = f"{item['image_no']:03d}-{name}"
                path = unique(sub / name)
                path.write_bytes(data)
                item["file"] = f"{FOLDERS[kind]}/{path.name}"
            with open(folder / "items.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
            if rebuild:
                self.rebuild(season)
            return item

    def rebuild(self, season: Season) -> None:
        """Remake the season's master list (.txt and .epub) from items.jsonl, in arrival order."""
        folder = self.folder(season)
        items = sorted(self.items(season), key=lambda i: (i["when"], i["n"]))
        lines = [season.heading, ""] + [txt_line(i) for i in items]
        tmp = folder / f".{season.slug}.txt.part"
        tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
        tmp.replace(folder / f"{season.slug}.txt")
        data = build_season_epub(season, items, folder)
        tmp = folder / f".{season.slug}.epub.part"
        tmp.write_bytes(data)
        tmp.replace(folder / f"{season.slug}.epub")


def build_season_epub(season: Season, items: list[dict], folder: Path) -> bytes:
    from ebooklib import epub
    from PIL import Image

    book = epub.EpubBook()
    book.set_identifier(f"blue-sky-harvest-{season.slug}")
    book.set_title(season.heading)
    book.set_language("en")
    book.add_metadata("DC", "subject", "blue sky harvest")
    style = epub.EpubItem(uid="style", file_name="style.css", media_type="text/css", content=CSS.encode())
    book.add_item(style)
    parts = [f"<h1>{html.escape(season.heading)}</h1>"]
    for item in items:
        if item["kind"] == "image" and item.get("file"):
            try:
                img = Image.open(folder / item["file"])
                img = img.convert("L")
                if img.width > EPUB_IMAGE_WIDTH:
                    img = img.resize((EPUB_IMAGE_WIDTH, round(img.height * EPUB_IMAGE_WIDTH / img.width)))
                buf = io.BytesIO()
                img.save(buf, "JPEG", quality=80)
                name = f"images/{item['image_no']:03d}.jpg"
                book.add_item(epub.EpubItem(uid=f"img{item['image_no']}", file_name=name,
                                            media_type="image/jpeg", content=buf.getvalue()))
                item = {**item, "epub_image": name}
            except Exception:
                pass                                         # the list still says [image N]
        parts.append(html_line(item))
    page = epub.EpubHtml(title=season.heading, file_name="list.xhtml", lang="en")
    page.content = "\n".join(parts)
    page.add_item(style)
    book.add_item(page)
    book.toc = [epub.Link("list.xhtml", season.heading, "list")]
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = [page]
    buf = io.BytesIO()
    epub.write_epub(buf, book, {"epub3_pages": False})
    return buf.getvalue()


def safe_name(name: str) -> str:
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", name).strip(" .") or "item"
    return name[:120]


def unique(path: Path) -> Path:
    if not path.exists():
        return path
    for i in range(2, 10000):
        p = path.with_name(f"{path.stem} ({i}){path.suffix}")
        if not p.exists():
            return p
    raise OSError(f"too many files called {path.name}")


def epub_meta(data: bytes, publisher_fallback: bool = False) -> tuple[str, str]:
    """(title, author) from an EPUB's own details, or ("", ""). With publisher_fallback, an article
    with no author gets its site's name instead (gleaner stores it as the publisher), as live gleaner does."""
    import zipfile
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            container = z.read("META-INF/container.xml").decode("utf-8", "replace")
            m = re.search(r'full-path="([^"]+)"', container)
            opf = z.read(m.group(1) if m else "content.opf").decode("utf-8", "replace")
    except Exception:
        return "", ""

    def first(tag):
        m = re.search(rf"<dc:{tag}[^>]*>\s*(.*?)\s*</dc:{tag}>", opf, re.S)
        return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""
    author = first("creator")
    if not author and publisher_fallback:
        author = first("publisher")
    return first("title"), author
