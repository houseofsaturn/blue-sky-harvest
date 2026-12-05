#!/usr/bin/env python3
"""PDF (made from an ebook) -> clean EPUB for cyby.

Uses the PDF outline for chapters, rebuilds paragraphs, keeps italics, note numbers
and every internal link (notes <-> text, contents, index locators), drops ligatures.
Tuned on TechGnosis (Internet Archive render of the 2015 North Atlantic ebook).
usage: pdf2epub.py in.pdf out.epub
"""
import html, io, re, sys, uuid
import pymupdf as fitz
from ebooklib import epub
from PIL import Image

LIG = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "­": ""}
BODY_X, INDENT_X = 27.0, 38.0


def clean(s):
    for k, v in LIG.items():
        s = s.replace(k, v)
    return s


class Line:
    def __init__(self, page, bbox, segs, kind, level=0, small=False):
        self.page, self.bbox, self.segs, self.kind, self.level, self.small = page, bbox, segs, kind, level, small
        self.anchors = []

    @property
    def x0(self): return self.bbox[0]
    @property
    def y0(self): return self.bbox[1]
    @property
    def y1(self): return self.bbox[3]
    @property
    def x1(self): return self.bbox[2]

    def text(self):
        return "".join(t for t, _, _ in self.segs)


def read_pages(doc):
    """-> list of items per page (Line or ('img', page, bbox, bytes)) and the links."""
    pages, links = [], []
    for pno, page in enumerate(doc):
        plinks = []
        for L in page.get_links():
            if L.get("kind") == fitz.LINK_GOTO and L.get("page", -1) >= 0:
                to = L.get("to")
                plinks.append((fitz.Rect(L["from"]), ("goto", L["page"], to.y if to else 0)))
            elif L.get("kind") == fitz.LINK_URI:
                plinks.append((fitz.Rect(L["from"]), ("uri", L["uri"])))
        items = []
        raw = page.get_text("rawdict")
        for b in raw["blocks"]:
            if b["type"] != 0:
                continue
            for l in b["lines"]:
                spans = l["spans"]
                sizes = [s["size"] for s in spans if "".join(c["c"] for c in s["chars"]).strip()]
                if not sizes:
                    continue
                fonts = [s["font"] for s in spans]
                big = max(sizes)
                body_size = any(abs(s - 11) < 0.5 for s in sizes)
                if all("Neue" in f or "Noto" in f for f in fonts) and big >= 12:
                    kind, level = "head", (2 if big < 14 else 1)
                elif all("Bold" in f for f, s in zip(fonts, spans) if "".join(c["c"] for c in s["chars"]).strip()):
                    kind, level = "subhead", 3
                else:
                    kind, level = "text", 0
                segs = []
                for s in spans:
                    sz = s["size"]
                    style = ""
                    if "Italic" in s["font"]:
                        style += "i"
                    if "Bold" in s["font"] and kind == "text":
                        style += "b"
                    if sz < 9.5 and body_size:
                        style += "s"          # superscript note number
                    for c in s["chars"]:
                        cx, cy = (c["bbox"][0] + c["bbox"][2]) / 2, (c["bbox"][1] + c["bbox"][3]) / 2
                        href = None
                        for r, tgt in plinks:
                            if r.contains(fitz.Point(cx, cy)):
                                href = tgt
                                break
                        ch = clean(c["c"])
                        if segs and segs[-1][1] == style and segs[-1][2] == href:
                            segs[-1] = (segs[-1][0] + ch, style, href)
                        else:
                            segs.append((ch, style, href))
                items.append(Line(pno, l["bbox"], segs, kind, level, small=big < 9.5))
        items = merge_rows(items)
        for im in page.get_images(full=True):
            rects = page.get_image_rects(im[0])
            if rects:
                items.append(("img", pno, tuple(rects[0]), doc.extract_image(im[0])["image"]))
        items.sort(key=lambda it: (it[2][1] if isinstance(it, tuple) else it.y0))
        pages.append(items)
        links.extend(t for _, t in plinks)
    return pages, links


def merge_rows(lines):
    """Justified text sometimes comes out as several 'lines' on one baseline: rejoin them."""
    lines = sorted(lines, key=lambda l: ((l.y0 + l.y1) / 2, l.x0))
    out = []
    for l in lines:
        m = out[-1] if out else None
        if m and abs((m.y0 + m.y1) / 2 - (l.y0 + l.y1) / 2) < 2.5 and l.x0 >= m.x1 - 1 \
                and m.kind == l.kind == "text":
            segs = list(m.segs)
            if not segs[-1][0].endswith(" ") and not l.segs[0][0].startswith(" "):
                t, st, h = segs[-1]
                segs[-1] = (t + " ", st, h) if not h else segs[-1]
                if h:
                    segs.append((" ", "", None))
            segs.extend(l.segs)
            n = Line(m.page, (m.x0, min(m.y0, l.y0), l.x1, max(m.y1, l.y1)), segs, m.kind, m.level, m.small and l.small)
            out[-1] = n
        else:
            out.append(l)
    return out


def ypos(it):
    return it[2][1] if isinstance(it, tuple) else it.y0


def ybot(it):
    return it[2][3] if isinstance(it, tuple) else it.y1


def place_anchors(pages, links):
    """Give each link target a stable id on the line (or image) nearest the target point."""
    where = {}
    for tgt in links:
        if tgt[0] != "goto":
            continue
        pno, y = tgt[1], tgt[2]
        key = (pno, round(y, 1))
        if key in where:
            continue
        holder, p = None, pno
        while holder is None and p < len(pages):
            for it in pages[p]:
                if p > pno or y <= 1 or ybot(it) >= y + 1:
                    holder = it
                    break
            p += 1
        if holder is None:
            continue
        aid = f"a{pno}_{int(round(y))}"
        if isinstance(holder, tuple):
            where[key] = (holder, aid)
        else:
            if aid not in holder.anchors:
                holder.anchors.append(aid)
            where[key] = (holder, aid)
    return where


def mark_setoff(pages):
    """Block quotes and verse: set off from the text by extra space, or indented throughout."""
    for items in pages:
        run = []
        def close():
            if run and all(l.x0 >= 37.5 for l in run) and max(l.x1 for l in run) < 340:
                for l in run:
                    l.setoff = True
            run.clear()
        prev = None
        for it in items:
            if isinstance(it, tuple) or it.kind != "text":
                close(); prev = None; continue
            it.setoff = 38.6 < it.x0 < 120
            if prev is not None and it.y0 - prev.y1 >= 8:
                close()
            run.append(it)
            prev = it
        close()


def mode_for(title):
    t = title.lower()
    if t in ("notes", "bibliography"):
        return "hang"
    if t in ("index", "contents"):
        return "lines"
    return "body"


def render(segs, hrefs):
    out = []
    for text, style, href in segs:
        h = html.escape(text, quote=False)
        if "s" in style:
            h = f"<sup>{h.strip()}</sup>"
        if "i" in style:
            h = f"<i>{h}</i>"
        if "b" in style:
            h = f"<b>{h}</b>"
        if href:
            url = hrefs(href)
            if url:
                attr = ' epub:type="noteref"' if "s" in style else ""
                h = f'<a href="{html.escape(url)}"{attr}>{h}</a>'
        out.append(h)
    return "".join(out)


def build(pdf, out):
    doc = fitz.open(pdf)
    pages, links = read_pages(doc)
    where = place_anchors(pages, links)
    mark_setoff(pages)
    toc = doc.get_toc()
    starts = [(t[2] - 1, t[1]) for t in toc]
    chap_of_page = {}
    for i, (s, _) in enumerate(starts):
        e = starts[i + 1][0] if i + 1 < len(starts) else len(pages)
        for p in range(s, e):
            chap_of_page[p] = i
    for p in range(0, starts[0][0]):
        chap_of_page[p] = 0
    fname = lambda i: f"c{i:02d}.xhtml"
    img_ids = {}

    def hrefs(tgt):
        if tgt[0] == "uri":
            return tgt[1]
        key = (tgt[1], round(tgt[2], 1))
        if key not in where:
            return None
        holder, aid = where[key]
        pno = holder[1] if isinstance(holder, tuple) else holder.page
        return f"{fname(chap_of_page[pno])}#{aid}"

    book = epub.EpubBook()
    meta = doc.metadata
    book.set_identifier(str(uuid.uuid4()))
    book.set_title(meta.get("title") or "Untitled")
    book.set_language("en")
    if meta.get("author"):
        book.add_author(meta["author"])
    css = epub.EpubItem(uid="css", file_name="style.css", media_type="text/css", content=CSS)
    book.add_item(css)

    def add_image(data, name, cover=False):
        im = Image.open(io.BytesIO(data)).convert("L")
        if im.width > 1072:
            im = im.resize((1072, round(im.height * 1072 / im.width)), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        if cover:
            book.set_cover("images/cover.jpg", buf.getvalue(), create_page=False)
            return "images/cover.jpg"
        book.add_item(epub.EpubItem(uid=name, file_name=f"images/{name}.jpg", media_type="image/jpeg",
                                    content=buf.getvalue()))
        return f"images/{name}.jpg"

    chapters = []
    for ci, (start, title) in enumerate(starts):
        end = starts[ci + 1][0] if ci + 1 < len(starts) else len(pages)
        first = 0 if ci == 0 else start
        mode = mode_for(title)
        parts = []
        cur = None        # dict(kind, cls, html)

        def flush():
            nonlocal cur
            if cur:
                tag = cur["tag"]
                cls = f' class="{cur["cls"]}"' if cur["cls"] else ""
                parts.append(f"<{tag}{cls}>{cur['html']}</{tag}>")
            cur = None

        prev = None
        for p in range(first, end):
            for it in pages[p]:
                if isinstance(it, tuple):
                    flush()
                    _, pno, bbox, data = it
                    is_cover = pno == 0 and ci == 0
                    src = add_image(data, f"img{pno}_{len(img_ids)}", cover=is_cover)
                    img_ids[pno] = src
                    ids = [a for (h, a) in where.values() if h is it]
                    idattr = f' id="{ids[0]}"' if ids else ""
                    parts.append(f'<div class="img"{idattr}><img src="{src}" alt=""/></div>')
                    prev = None
                    continue
                ln = it
                anch = "".join(f'<a id="{a}"></a>' for a in ln.anchors)
                body = anch + render(ln.segs, hrefs)
                txt = ln.text().strip()
                same_page = prev is not None and prev.page == ln.page
                gap = (ln.y0 - prev.y1) if same_page else 0
                if ln.kind == "head":
                    tag = "h1" if ln.level == 1 else "h2"
                    if cur and cur["tag"] == tag and prev is not None and prev.kind == "head" and same_page and gap < 40:
                        cur["html"] += "<br/>" + body
                    else:
                        flush()
                        cur = {"tag": tag, "cls": "", "html": body}
                    prev = ln
                    continue
                if ln.kind == "subhead" and mode == "hang":
                    flush()
                    cur = {"tag": "h3", "cls": "", "html": body}
                    flush()
                    prev = ln
                    continue
                if mode == "lines" or (mode == "body" and ln.x0 > 120 and ln.x1 < 300):
                    flush()
                    cls = ("sub" if ln.x0 > 30 and title.lower() == "index" else "") if mode == "lines" else "centre"
                    cur = {"tag": "p", "cls": cls, "html": body}
                    flush()
                    prev = ln
                    continue
                if mode == "hang":
                    new = (cur is None or cur["tag"] != "p" or prev is None or prev.kind != "text"
                           or gap >= 8 or ln.x0 < 44)
                    if new:
                        flush()
                        cur = {"tag": "p", "cls": "hang", "html": body}
                    else:
                        cur["html"] += joiner(prev) + body
                    prev = ln
                    continue
                # body text
                quote = getattr(ln, "setoff", False)
                kind = "quote" if quote else "p"
                indent = abs(ln.x0 - INDENT_X) < 0.6 and not quote
                attrib = txt.startswith("—") and prev is not None and prev.text().rstrip().endswith(("”", "\"", "."))
                cont = (cur is not None and cur.get("k") == kind and prev is not None and prev.kind == "text"
                        and gap < 8 and not indent and not attrib and ln.small == prev.small)
                if quote and cont and same_page and ln.x0 > prev.x0 + 5 and prev.x1 >= 300:
                    cont = False          # a new paragraph inside a long quotation
                if cont:
                    if quote and same_page and prev.x1 < 300:
                        sep = "<br/>" + ("\u2003" if ln.x0 > 45 else "")
                    else:
                        sep = joiner(prev)
                    cur["html"] += sep + body
                else:
                    flush()
                    cls = []
                    if quote:
                        cls.append("quote")
                    elif not indent:
                        cls.append("noindent")
                    if attrib:
                        cls = ["attrib"]
                    if ln.small:
                        cls.append("small")
                    cur = {"tag": "p", "cls": " ".join(cls), "k": kind, "html": body}
                prev = ln
        flush()
        c = epub.EpubHtml(title=title, file_name=fname(ci), lang="en")
        c.content = "\n".join(parts) or "<p></p>"
        c.add_item(css)
        book.add_item(c)
        chapters.append(c)

    book.toc = chapters
    book.spine = chapters
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    epub.write_epub(out, book)
    return len(chapters), sum(1 for t in links if t[0] == "goto"), len(where)


def joiner(prev):
    t = prev.text().rstrip()
    return "" if t.endswith(("-", "—", "–", "/")) else " "


CSS = """
body { font-family: serif; line-height: 1.4; }
h1 { font-size: 1.4em; text-align: center; margin: 2em 0 1.5em; font-weight: normal; }
h2 { font-size: 1.15em; margin: 1.5em 0 0.6em; font-weight: normal; }
h3 { font-size: 1em; margin: 1.2em 0 0.4em; font-weight: bold; }
p { margin: 0; text-indent: 1.2em; text-align: justify; }
p.noindent { text-indent: 0; }
p.quote { margin: 0.6em 1.5em; text-indent: 0; text-align: left; }
p.centre { text-align: center; text-indent: 0; margin: 0.5em 0; }
p.attrib { text-align: right; text-indent: 0; margin: 0.2em 0 1em; }
p.small { font-size: 0.85em; text-indent: 0; margin-bottom: 0.4em; }
p.hang { text-indent: -1.5em; margin: 0 0 0.35em 1.5em; text-align: left; }
p.sub { margin-left: 1.5em; text-indent: 0; }
sup { font-size: 0.7em; line-height: 0; }
a { text-decoration: none; }
div.img { text-align: center; margin: 1em 0; }
div.img img { max-width: 100%; }
"""

if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2]))
