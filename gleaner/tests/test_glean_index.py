#!/usr/bin/env python3
"""
Test gleaner's #glean-index without Discord or Dropbox.

Uses a pretend Dropbox app folder (a temporary directory, MODE=local) holding gleans in
exactly the format cyby's plugin sends, and a pretend Discord channel.

    python3 gleaner/tests/test_glean_index.py
"""
import asyncio
import json
import os
import sys
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import gleaner  # noqa: E402

failures = 0


def check(name, ok, detail=""):
    global failures
    print(("  ok   " if ok else "  FAIL ") + name + ("" if ok else f"  {detail}"))
    if not ok:
        failures += 1


class FakeMessage:
    _next = 1000

    def __init__(self, channel, content, reference=None):
        FakeMessage._next += 1
        self.id = FakeMessage._next
        self.channel = channel
        self.content = content
        self.reference = types.SimpleNamespace(message_id=reference) if reference else None
        self.replies = []

    async def reply(self, text, **kw):
        m = await self.channel.send(text, **kw)
        self.replies.append(text)
        return m


class FakeChannel:
    name = "glean-index"

    def __init__(self):
        self.sent = {}              # id -> text
        self.deleted = []

    async def send(self, text, **kw):
        m = FakeMessage(self, text)
        self.sent[m.id] = text
        return m

    def get_partial_message(self, mid):
        chan = self

        class P:
            async def delete(self_inner):
                chan.deleted.append(mid)
                chan.sent.pop(mid, None)
        return P()


def make_bot(tmp: Path, channel: FakeChannel):
    s = gleaner.Settings(discord_token="test", output_dir=tmp / "dropbox")
    bot = types.SimpleNamespace(
        settings=s,
        delivery=gleaner.Delivery(s),
        glean_state=gleaner.GleanState(tmp / "state.json"),
        glean_lock=asyncio.Lock(),
        user=types.SimpleNamespace(id=1),
    )
    bot.get_channel = lambda cid: channel
    bot.kind_of = lambda ch: "glean" if getattr(ch, "name", None) == "glean-index" else None
    bot.shelf = gleaner.Shelf(tmp / "shelf")
    for name in ("post_gleans", "handle_glean", "on_raw_reaction_add", "shelve"):
        setattr(bot, name, types.MethodType(getattr(gleaner.Gleaner, name), bot))
    return bot


def cyby_glean(id_, kind, text, **extra):
    g = {"v": 1, "id": id_, "kind": kind, "text": text, "gleaned_at": "2026-12-30 21:14",
         "device": "cyby"}
    g.update(extra)
    return json.dumps(g).encode()


async def main():
    tmp = Path(tempfile.mkdtemp())
    gleaner.GLEAN_RECORD = tmp / "glean-index.txt"
    channel = FakeChannel()
    bot = make_bot(tmp, channel)
    d = bot.delivery

    print("link back to the article")
    art = gleaner.Article(title="On Slop", author="A. Writer", source="Example Review",
                          url="https://example.org/on-slop", date="2026-12-01",
                          html_body="<p>Words about slop and the feed.</p>")
    stored = d.save(gleaner.safe_filename(art.title, "epub"), gleaner.build_epub(art))
    check("EPUB keeps its web address", gleaner.epub_source(d.read(stored)) == "https://example.org/on-slop",
          gleaner.epub_source(d.read(stored)))
    check("a broken file gives no link (no crash)", gleaner.epub_source(b"not a zip") is None)

    # three gleans as cyby sends them: a word, a passage, a word from a book with no link
    d.save("20261230-211418-1-794.json", cyby_glean("20261230-211418-1-794", "word", "slop",
           title="On Slop", authors="A. Writer", file=stored, folder="gleanings", chapter="On Slop"),
           gleaner.GLEAN_FOLDER)
    d.save("20261230-211533-2-698.json", cyby_glean("20261230-211533-2-698", "passage",
           "the Library of Babel, a *universe* of hexagons", title="Labyrinths", authors="Jorge Luis Borges",
           file="Labyrinths.epub", folder="readings", chapter="The Library of Babel"), gleaner.GLEAN_FOLDER)
    d.save("20261230-211838-3-590.json", cyby_glean("20261230-211838-3-590", "word", "fuligin",
           title="The Shadow of the Torturer", file="shadow.epub", folder="readings"), gleaner.GLEAN_FOLDER)
    d.save("not-a-glean.json", b"{oops", gleaner.GLEAN_FOLDER)

    print("posting")
    n = await bot.post_gleans(channel)
    posts = list(channel.sent.items())
    check("three gleans posted, oldest first", n == 3 and len(posts) == 3, (n, len(posts)))
    word = posts[0][1] if posts else ""
    check("word quoted, like passages", word.startswith("> slop\n"), word)
    check("source line: title, author", "-# from *On Slop*, A. Writer" in word, word)
    check("chapter left out when it's just the title", "·" not in word.splitlines()[1], word)
    check("link back to the article", "-# <https://example.org/on-slop>" in word, word)
    passage = posts[1][1] if len(posts) > 1 else ""
    check("passage quoted", passage.startswith("> the Library of Babel"), passage)
    check("markdown in the passage is shown as typed", "\\*universe\\*" in passage, passage)
    check("chapter shown", "· The Library of Babel" in passage, passage)
    check("no link when the book has none", "<http" not in passage, passage)
    left = d.names(gleaner.GLEAN_FOLDER)
    check("posted gleans removed from Dropbox; the broken one left alone", left == ["not-a-glean.json"], left)
    rec = (tmp / "glean-index.txt").read_text().splitlines()
    check("three lines in the record", len(rec) == 3, rec)
    check("record line: date · word · source · link",
          rec[0] == "2026-12-30 21:14 · slop · On Slop - A. Writer · https://example.org/on-slop", rec[:1])
    check("record line for a passage", rec[1].startswith("2026-12-30 21:14 · the Library of Babel, a *universe*"
                                                         " of hexagons · Labyrinths - Jorge Luis Borges · The Library of Babel"), rec[1:2])

    shelved = sorted((tmp / "shelf").rglob("*.txt"))
    lines = shelved[0].read_text().splitlines() if shelved else []
    check("gleans go on the shelf too", "“slop”" in lines and "“fuligin”" in lines, lines)

    print("nothing twice")
    d.save("20261230-211418-1-794.json", cyby_glean("20261230-211418-1-794", "word", "slop"),
           gleaner.GLEAN_FOLDER)                 # a file whose delete didn't go through last time
    n2 = await bot.post_gleans(channel)
    check("an already-posted glean isn't posted again", n2 == 0 and len(channel.sent) == 3, n2)
    check("...and its leftover file is removed", "20261230-211418-1-794.json" not in d.names(gleaner.GLEAN_FOLDER))

    print("replies: wiki / link")
    word_id = posts[0][0]
    asked = []

    def fake_lookup(text):
        asked.append(text)
        return {"found": True, "title": "Slop (artificial intelligence)", "exact": False, "disambig": False,
                "url": "https://en.wikipedia.org/wiki/Slop_(artificial_intelligence)",
                "intro": "In the context of AI, slop is low-quality content.", "suggestions": []}
    gleaner.wiki_lookup = fake_lookup
    q = FakeMessage(channel, "wiki", reference=word_id)
    await bot.handle_glean(q, "wiki", "wiki")
    check("looked up the glean's own text", asked == ["slop"], asked)
    check("opening paragraph quoted, closest page named, link small",
          q.replies and q.replies[0].startswith("Closest page: **Slop (artificial intelligence)**\n> In the context")
          and "-# <https://en.wikipedia.org/wiki/Slop_(artificial_intelligence)>" in q.replies[0], q.replies)
    q2 = FakeMessage(channel, "Link", reference=word_id)
    await bot.handle_glean(q2, "Link", "link")
    check("link: just the title and link", q2.replies and q2.replies[0].count("\n") == 1 and "<https://" in q2.replies[0],
          q2.replies)
    q3 = FakeMessage(channel, "wiki")
    await bot.handle_glean(q3, "wiki", "wiki")
    check("wiki without replying to a glean explains how", q3.replies and "Reply to" in q3.replies[0] or
          (q3.replies and "react" in q3.replies[0]), q3.replies)

    print("!last")
    q4 = FakeMessage(channel, "!last 2")
    before = set(channel.sent)
    await bot.handle_glean(q4, "!last 2", "!last 2")
    new = [channel.sent[i] for i in channel.sent if i not in before]
    check("lists the last two from the record", new and new[0].startswith("**Last 2 gleans**")
          and "1. 2026-12-30 21:14 · the Library of Babel" in new[0] and "2. 2026-12-30 21:14 · fuligin" in new[0], new)

    print("reactions")
    passage_id = posts[1][0]
    keep = types.SimpleNamespace(user_id=5, channel_id=9, message_id=passage_id, emoji="🌱")
    await bot.on_raw_reaction_add(keep)
    check("🌱 marks it kept", bot.glean_state.post(passage_id)["kept"] is True)
    other = types.SimpleNamespace(user_id=5, channel_id=9, message_id=passage_id, emoji="👍")
    await bot.on_raw_reaction_add(other)
    check("other emoji do nothing", passage_id in channel.sent)
    clear = types.SimpleNamespace(user_id=5, channel_id=9, message_id=word_id, emoji="🍃")
    await bot.on_raw_reaction_add(clear)
    check("🍃 clears the glean", word_id not in channel.sent)
    check("...and the wiki/link replies to it (and the questions)", len(channel.deleted) == 5, channel.deleted)
    check("...but the record keeps it", "slop" in (tmp / "glean-index.txt").read_text())
    check("...and gleaner forgets the post", bot.glean_state.post(word_id) is None)
    bots_own = types.SimpleNamespace(user_id=1, channel_id=9, message_id=passage_id, emoji="🍃")
    await bot.on_raw_reaction_add(bots_own)
    check("gleaner's own reactions are ignored", passage_id in channel.sent)

    print("state survives a restart")
    again = gleaner.GleanState(tmp / "state.json")
    check("posts remembered after restart", again.post(passage_id) is not None and again.posted("20261230-211533-2-698"))

    print()
    print("all passed" if failures == 0 else f"{failures} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
