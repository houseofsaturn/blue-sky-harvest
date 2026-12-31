#!/usr/bin/env python3
"""
backfill: put what gleaner delivered *before the shelf existed* onto the shelf, once.

Reads what's still around:
  - Dropbox: articles (the app folder itself), readings/, sstacks/, screensavers/
    dated by when gleaner delivered them; titles and authors from inside each file
  - Discord: #listenings history, for the records gleaner passed to ctx.fm
  - ~/glean-index.txt: the gleans from cyby

Only things that arrived before the shelf's first live item are added, so nothing is doubled.
Then each touched season's master list (.txt and .epub) is remade.

    cd ~/blue-sky-harvest/gleaner
    .venv/bin/python backfill.py            # a trial: shows what it would do, writes nothing
    .venv/bin/python backfill.py --go       # does it
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import gleaner
from gleaner import (BOOKS_FOLDER, GLEAN_RECORD, SCREENS_FOLDER, SSTACKS_FOLDER, Delivery, Settings, book_title)
from shelf import Shelf, epub_meta, season_for, tidy_author, tidy_music, txt_line

__version__ = "0.1.2"

DATE_PREFIX = re.compile(r"^\d{4}-\d{2}-\d{2} ")
MUSIC = re.compile(r"🎵 \*\*(?P<album>.+?)\*\*(?: by (?P<artist>.+?))?(?: \([^()]*\))?(?:, already in your library| →)")
DISCORD_EPOCH = 1420070400000


def snowflake_time(i: int) -> dt.datetime:
    return dt.datetime.fromtimestamp(((i >> 22) + DISCORD_EPOCH) / 1000, dt.timezone.utc)


def listing(delivery: Delivery, sub: str) -> list[tuple[str, dt.datetime]]:
    """(file name, when it was delivered) for every file in a Dropbox folder"""
    if delivery.s.mode == "api":
        try:
            data = delivery._api("files/list_folder", {"path": delivery._remote_folder(sub)})
        except Exception as e:
            if "409" in str(e):
                return []
            raise
        entries = list(data["entries"])
        while data.get("has_more"):
            data = delivery._api("files/list_folder/continue", {"cursor": data["cursor"]})
            entries += data["entries"]
        out = []
        for e in entries:
            if e.get(".tag") == "file":
                when = dt.datetime.fromisoformat(e["server_modified"].replace("Z", "+00:00"))
                out.append((e["name"], when))
        return out
    folder = delivery.target_dir() / sub if sub else delivery.target_dir()
    if not folder.exists():
        return []
    return [(p.name, dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc))
            for p in folder.iterdir() if p.is_file() and not p.name.startswith(".")]


def plain_title(name: str) -> str:
    stem = DATE_PREFIX.sub("", Path(name).stem).strip() or Path(name).stem
    if " " not in stem:                      # Borges-Kafka-and-His-Precursors -> Borges Kafka and His Precursors
        stem = re.sub(r"[_-]+", " ", stem).strip() or stem
    return stem


def resolve(delivery: Delivery, i: dict) -> bytes | None:
    """Read the file and take its own title and author (EPUBs); returns the bytes."""
    try:
        data = delivery.read(i["name"], i["sub"])
    except Exception as e:
        print(f"  couldn't read {i['name']}: {e} (listed without its file)")
        return None
    if i["name"].lower().endswith(".epub"):
        t, a = epub_meta(data, publisher_fallback=i["kind"] == "article")
        if t:
            i["text"] = " ".join(t.split())
        if a:
            i["author"] = " ".join(a.split())
    return data


def from_dropbox(delivery: Delivery, log) -> list[dict]:
    found = []
    for sub, kind in (("", "article"), (SSTACKS_FOLDER, "article"), (BOOKS_FOLDER, "book"), (SCREENS_FOLDER, "image")):
        files = listing(delivery, sub)
        log(f"  Dropbox {sub or '(articles)'}/: {len(files)} files")
        for name, when in files:
            low = name.lower()
            if kind == "image":
                if not low.endswith((".png", ".jpg", ".jpeg")):
                    continue
                m = re.match(r"(\d{15,})-\d+", name)
                if m:
                    when = snowflake_time(int(m.group(1)))       # when the picture was posted
                found.append({"kind": "image", "text": Path(name).stem, "when": when, "sub": sub, "name": name})
                continue
            if not low.endswith((".epub", ".pdf", ".mobi", ".azw3", ".djvu", ".cbz", ".txt")):
                continue
            found.append({"kind": kind, "when": when, "sub": sub, "name": name,
                          "text": plain_title(book_title(name)) if kind == "book" else plain_title(name),
                          "author": ""})
    return found


def from_gleans(path: Path) -> list[dict]:
    out = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return out
    for line in lines:
        parts = line.split(" · ")
        if len(parts) < 2:
            continue
        try:
            when = dt.datetime.strptime(parts[0].strip(), "%Y-%m-%d %H:%M").astimezone()
        except ValueError:
            continue
        out.append({"kind": "glean", "text": parts[1], "when": when})
    return out


async def from_listenings(settings: Settings, log) -> list[dict]:
    import discord
    client = discord.Client(intents=discord.Intents.none())
    out = []
    try:
        await client.login(settings.discord_token)
        async for guild in client.fetch_guilds():
            for ch in await guild.fetch_channels():
                if getattr(ch, "name", "") != settings.listen_channel or not hasattr(ch, "history"):
                    continue
                n = 0
                async for msg in ch.history(limit=None, oldest_first=True):
                    if msg.author.id != client.user.id:
                        continue
                    for m in MUSIC.finditer(msg.content):
                        out.append({"kind": "music", "text": m.group("album"), "author": m.group("artist") or "",
                                    "when": msg.created_at})
                        n += 1
                log(f"  Discord #{ch.name}: {n} records")
    finally:
        await client.close()
    return out


def main():
    ap = argparse.ArgumentParser(description="Put what gleaner delivered before the shelf onto the shelf.")
    ap.add_argument("--go", action="store_true", help="actually write to the shelf (without it: a trial)")
    ap.add_argument("--no-discord", action="store_true", help="skip #listenings")
    ap.add_argument("--leave-out", action="append", default=[], metavar="TEXT",
                    help="leave out anything whose file name or title contains TEXT (can repeat)")
    args = ap.parse_args()
    log = print
    settings = Settings.load()
    delivery = Delivery(settings)
    shelf = Shelf()

    print(f"backfill {__version__} · shelf at {shelf.root} · {'WRITING' if args.go else 'trial run, nothing written'}")
    # the moment the shelf went live = its earliest item; everything before it gets backfilled
    first_live = None
    if shelf.root.exists():
        for f in shelf.root.glob("*/items.jsonl"):
            for line in f.read_text(encoding="utf-8").splitlines():
                if '"when"' in line and '"backfill"' not in line:
                    w = dt.datetime.fromisoformat(gleaner.json.loads(line)["when"])
                    first_live = w if first_live is None or w < first_live else first_live
    if shelf.root.exists() and any('"source": "backfill"' in f.read_text(encoding="utf-8")
                                   for f in shelf.root.glob("*/items.jsonl")):
        print("The shelf has already been backfilled once; running again would put things on it twice. Stopping.")
        return
    cutoff = first_live or dt.datetime.now(dt.timezone.utc)
    print(f"Taking everything that arrived before {cutoff.astimezone():%d %b %Y %H:%M}"
          f"{' (when the shelf went live)' if first_live else ''}.")

    print("Looking:")
    items = from_dropbox(delivery, log)
    gl = from_gleans(GLEAN_RECORD)
    print(f"  {GLEAN_RECORD}: {len(gl)} gleans")
    items += gl
    if not args.no_discord:
        try:
            items += asyncio.run(from_listenings(settings, log))
        except Exception as e:
            print(f"  Discord: couldn't read #{settings.listen_channel} ({e}); records left out")
    items = [i for i in items if i["when"] < cutoff]
    items.sort(key=lambda i: i["when"])

    print("Reading titles from inside the files…")
    for i in items:
        if "name" in i and i["kind"] != "image":
            resolve(delivery, i)

    if args.leave_out:
        keep = []
        for i in items:
            hay = f"{i.get('name', '')} {i['text']}".lower()
            if any(x.lower() in hay for x in args.leave_out):
                print(f"  leaving out: {i['text'][:70]}")
            else:
                keep.append(i)
        items = keep
    for i in items:                           # tidy exactly as the shelf will, so the trial shows the truth
        if i["kind"] == "music":
            i["text"] = tidy_music(i["text"])
        elif i["kind"] in ("book", "article"):
            i["author"] = tidy_author(i.get("author", ""))

    by_season = defaultdict(list)
    for i in items:
        by_season[season_for(i["when"]).slug].append(i)
    if not items:
        print("Nothing to backfill.")
        return
    for slug, its in sorted(by_season.items(), key=lambda kv: kv[1][0]["when"]):
        c = Counter(i["kind"] for i in its)
        print(f"\n{slug}: {len(its)} things ({', '.join(f'{n} {k}' for k, n in c.most_common())})")
        if not args.go:
            for i in its:                     # every line, exactly as the master list will show it
                print(f"   {i['when'].astimezone():%d %b}  {txt_line({**i, 'image_no': '·'})}")

    if not args.go:
        print("\nThat was a trial. Run again with --go to put these on the shelf.")
        return

    print("\nWriting…")
    touched = {}
    for n, i in enumerate(items, 1):
        data = resolve(delivery, i) if "name" in i else None
        item = shelf.add(i["kind"], i["text"], i.get("author", ""), data=data, filename=i.get("name", ""),
                         source="backfill", when=i["when"], rebuild=False)
        touched[season_for(i["when"]).slug] = season_for(i["when"])
        if n % 25 == 0:
            print(f"  {n}/{len(items)}")
    for season in touched.values():
        shelf.rebuild(season)
        print(f"  remade {season.slug}.txt and .epub")
    print(f"\nDone: {len(items)} things on the shelf.")


if __name__ == "__main__":
    main()
