#!/usr/bin/env python3
"""ctx_collage.py 0.3: put a list of albums (or songs) into a ctx.fm *collage* (not the queue).

ctx.fm can only add an album by description with a library status (queue or
collection), so each album is added to the queue, put in the collage, and then
its queue entry is removed again, but only if this script just created it
(an album already in JC's queue or collection is never touched).

    python3 ctx_collage.py test lists/quietus-2026-top50.txt [--rank 20]
    python3 ctx_collage.py run  lists/quietus-2026-top50.txt [--dry-run]

test: one album into a throw-away collage, checks the collage keeps it after the
      queue entry is removed, then deletes the throw-away collage (--keep to keep it).
run:  creates the collage named in the list file and adds every album, rank 1
      first. Safe to run again: it carries on from ~/.gleaner/ctx-collage-<list>.json.
      After the first removal it checks the collage still holds the album, and
      stops if not.

The API key is read from CTX_API_KEY or ~/.gleaner/gleaner.env. Never printed.
List file: lines "rank | artist | album"; "# title: ..." names the collage; "# kind: song" makes
it a list of songs (the third column is then the song title) instead of albums.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

VERSION = "0.3"
BASE = os.environ.get("CTX_BASE", "https://ctx.fm").rstrip("/")
POLL = float(os.environ.get("CTX_POLL", "2"))      # seconds between job checks
POLL_LIMIT = float(os.environ.get("CTX_POLL_LIMIT", "180"))
HOURLY_ADDS = 60                                   # ctx's limit for plain-language-add


class CtxError(Exception):
    def __init__(self, code, detail=""):
        super().__init__(f"ctx.fm said {code}: {detail}" if detail else f"ctx.fm said {code}")
        self.code = code


def say(msg=""):
    print(msg, flush=True)


def load_key():
    key = os.environ.get("CTX_API_KEY", "").strip()
    if key:
        return key
    path = os.path.expanduser("~/.gleaner/gleaner.env")
    try:
        for line in open(path, encoding="utf-8"):
            m = re.match(r"\s*(?:export\s+)?CTX_API_KEY\s*=\s*(.*)$", line)
            if m:
                return m.group(1).strip().strip("'\"")
    except OSError:
        pass
    sys.exit("No ctx.fm key found: expected CTX_API_KEY in ~/.gleaner/gleaner.env (run this on fatline).")


class Ctx:
    def __init__(self, key, base=BASE):
        self.key, self.base = key, base

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        for attempt in (1, 2):
            headers = {"Authorization": "Bearer " + self.key, "Accept": "application/json",
                       "User-Agent": "blue-sky-harvest/ctx_collage"}
            if data is not None:
                headers["Content-Type"] = "application/json"
            req = urllib.request.Request(self.base + path, data=data, method=method, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    raw = r.read()
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as e:
                raw = e.read().decode("utf-8", "replace")
                if e.code == 429 and attempt == 1:
                    try:
                        wait = int(e.headers.get("Retry-After") or 30)
                    except ValueError:
                        wait = 30
                    if wait <= 120:
                        say(f"  ctx.fm says slow down; waiting {wait}s")
                        time.sleep(wait + 1)
                        continue
                try:
                    detail = json.loads(raw).get("detail", raw)
                except (ValueError, AttributeError):
                    detail = raw
                raise CtxError(e.code, str(detail)[:200])
            except urllib.error.URLError as e:
                raise CtxError("no answer", str(e.reason))


# ---------------------------------------------------------------- list file

def read_list(path):
    title, kind, albums = None, "album", []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        m = re.match(r"#\s*title:\s*(.+)", line)
        if m:
            title = m.group(1).strip()
            continue
        m = re.match(r"#\s*kind:\s*(album|song)\s*$", line)
        if m:
            kind = m.group(1)
            continue
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3 or not parts[0].isdigit():
            sys.exit(f"Can't read this line of {path}: {line!r}")
        albums.append({"rank": int(parts[0]), "artist": parts[1], "album": parts[2]})
    if not albums:
        sys.exit(f"No albums found in {path}")
    for a in albums:
        a["kind"] = kind
    albums.sort(key=lambda a: a["rank"])
    return title or os.path.splitext(os.path.basename(path))[0], albums


def query_for(a):
    return f"{a['artist']} {a['album']}"


# ------------------------------------------------------------------- ctx jobs

def poll_job(ctx, job):
    """Wait for a plain-language-add job to stop moving."""
    deadline = time.time() + POLL_LIMIT
    while job.get("status") in ("PENDING", "RUNNING"):
        if time.time() > deadline:
            raise CtxError("timeout", "ctx.fm took too long to find it")
        time.sleep(POLL)
        job = ctx.call("GET", f"/api/plain-language-add/{job['id']}/")
    return job


def norm(text):
    """Lower case, letters and digits only, so 'Cloch 's Claí' and "Cloch's Claí" compare equal."""
    return re.sub(r"[\W_]+", "", (text or "").casefold())


TYPES = {"album": ("album", "ep"), "song": ("song",)}


def auto_pick(cands, album):
    """The one candidate of the right type (album/EP, or song) with exactly the listed title and
    the listed artist(s), or None if there isn't exactly one. Plain matching, no guessing.
    For songs, candidates that read identically (the same song listed twice) count as one."""
    kind = album.get("kind", "album")
    title = norm(album["album"])
    artists = [norm(x) for x in re.split(r"\s*,\s*", album["artist"]) if norm(x)]
    hits = [c for c in cands
            if (c.get("primary_type") or "").lower() in TYPES.get(kind, TYPES["album"])
            and norm(c.get("display_name")) == title
            and artists and all(a in norm(c.get("artist_line")) for a in artists)]
    if kind == "song":
        same = {(norm(c.get("display_name")), norm(c.get("artist_line"))) for c in hits}
        return hits[0] if len(same) == 1 else None
    return hits[0] if len(hits) == 1 else None


def choose(ctx, job, label, album, interactive, auto=True):
    """A job asked which release is meant. Pick the exact album match if there is one;
    otherwise ask JC (if at a terminal), else skip."""
    cands = job.get("candidates") or []
    if not cands:
        return None
    hit = auto_pick(cands, album) if auto else None
    if hit:
        say(f"  {label}: picked {hit.get('display_name')} - {hit.get('artist_line')} (exact title and artist, {album.get('kind', 'album')})")
        ctx.call("POST", f"/api/plain-language-add/{job['id']}/select/", {"candidate_id": hit["candidate_id"]})
        return poll_job(ctx, ctx.call("GET", f"/api/plain-language-add/{job['id']}/"))
    if not interactive:
        return None
    say(f"  {label}: ctx.fm isn't sure which release is meant:")
    for i, c in enumerate(cands, 1):
        say(f"    {i}. {c.get('display_name')} - {c.get('artist_line') or '?'} ({c.get('primary_type')})")
    ans = input("  Number to use, or Enter to skip: ").strip()
    if not ans.isdigit() or not 1 <= int(ans) <= len(cands):
        return None
    ctx.call("POST", f"/api/plain-language-add/{job['id']}/select/",
             {"candidate_id": cands[int(ans) - 1]["candidate_id"]})
    return poll_job(ctx, ctx.call("GET", f"/api/plain-language-add/{job['id']}/"))


def collage_has(ctx, collage_id, object_id):
    c = ctx.call("GET", f"/api/collages/{collage_id}/")
    return any((i.get("media_object") or {}).get("id") == object_id for i in c.get("items", []))


def add_one(ctx, collage_id, album, interactive, remove_entry=True, auto=True):
    """Find the album, put it in the collage, drop the queue entry we made.
    Returns a result dict; never raises for a single album."""
    label = f"{album['rank']:>2}. {album['artist']} - {album['album']}"
    try:
        job = poll_job(ctx, ctx.call("POST", "/api/plain-language-add/",
                                     {"query": query_for(album), "target_status": "queue"}))
        if job["status"] == "AWAITING_DISAMBIGUATION":
            picked = choose(ctx, job, label, album, interactive, auto)
            if picked is None:
                try:
                    ctx.call("POST", f"/api/plain-language-add/{job['id']}/dismiss/")
                except CtxError:
                    pass
                return {"state": "needs_you", "why": "ctx.fm wasn't sure which release is meant"}
            job = picked
        if job["status"] == "NO_MATCH":
            return {"state": "needs_you", "why": "ctx.fm found no match"}
        if job["status"] != "COMPLETED" or not job.get("media_object"):
            return {"state": "needs_you", "why": f"{job['status']}: {job.get('error_message') or 'no detail'}"}
        obj = job["media_object"]
        entry = job.get("library_entry") or {}
        existed = job.get("library_entry_was_existing")
        ctx.call("POST", f"/api/collages/{collage_id}/items/", {"media_object_id": obj["id"]})
        removed = False
        if remove_entry and entry.get("id") and existed is False:
            ctx.call("DELETE", f"/api/library-entries/{entry['id']}/")
            removed = True
        return {"state": "added", "object_id": obj["id"], "name": obj.get("display_name"),
                "already_in_library": existed is True, "queue_entry_removed": removed,
                "unsure_if_existing": existed is None}
    except CtxError as e:
        return {"state": "needs_you", "why": str(e)}


# ------------------------------------------------------------------- commands

def cmd_test(args):
    title, albums = read_list(args.list)
    rank = args.rank or (20 if any(a["rank"] == 20 for a in albums) else albums[0]["rank"])
    album = next((a for a in albums if a["rank"] == rank), None)
    if not album:
        sys.exit(f"Rank {rank} isn't in {args.list}")
    ctx = Ctx(load_key())
    say(f"ctx_collage {VERSION} test: {album['artist']} - {album['album']}")
    collage = ctx.call("POST", "/api/collages/", {"title": "ctx_collage test (safe to delete)"})
    say("  made a throw-away collage")
    try:
        res = add_one(ctx, collage["id"], album, sys.stdin.isatty())
        if res["state"] != "added":
            say(f"  Not added: {res['why']}. Try another with --rank N.")
            return 1
        say(f"  added to the collage: {res['name']}")
        if res["already_in_library"]:
            say("  That album was already in your queue or collection, so I left it there and "
                "removed nothing. This doesn't test the removal step: try another with --rank N.")
            return 2
        if res["unsure_if_existing"]:
            say("  ctx.fm didn't say whether you already had it, so I removed nothing. Try another with --rank N.")
            return 2
        say("  removed the queue entry it created")
        kept = collage_has(ctx, collage["id"], res["object_id"])
        say("  RESULT: the collage KEEPS the album after the queue entry is gone. Safe to run."
            if kept else
            "  RESULT: the album VANISHED from the collage when its queue entry was removed. "
            "Don't run it as it stands (the album is back in the queue? check ctx.fm).")
        return 0 if kept else 3
    finally:
        if args.keep:
            say("  (kept the throw-away collage, as asked)")
        else:
            try:
                ctx.call("DELETE", f"/api/collages/{collage['id']}/")
                say("  deleted the throw-away collage")
            except CtxError as e:
                say(f"  couldn't delete the throw-away collage ({e}); delete it in ctx.fm by hand")


def cmd_run(args):
    title, albums = read_list(args.list)
    if args.dry_run:
        say(f"{title}: {len(albums)} albums, rank 1 first\n")
        for a in albums:
            say(f"  {a['rank']:>2}. {a['artist']} - {a['album']}   [{query_for(a)}]")
        return 0
    if len(albums) > HOURLY_ADDS - 5:
        say(f"Note: {len(albums)} albums is close to ctx.fm's {HOURLY_ADDS} adds an hour; it will wait if told to.")
    state_path = os.path.expanduser("~/.gleaner/ctx-collage-" +
                                    re.sub(r"[^a-z0-9]+", "-", os.path.splitext(os.path.basename(args.list))[0].lower()) + ".json")
    state = {}
    if os.path.exists(state_path):
        state = json.load(open(state_path, encoding="utf-8"))
    ctx = Ctx(load_key())
    if not state.get("collage_id"):
        state = {"collage_id": ctx.call("POST", "/api/collages/", {"title": title})["id"],
                 "title": title, "done": {}, "checked": False}
        say(f"Made the collage: {title}")
    else:
        say(f"Carrying on with the collage: {state['title']}")
    save = lambda: json.dump(state, open(state_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    save()
    interactive = sys.stdin.isatty()
    for a in albums:
        key = str(a["rank"])
        if state["done"].get(key, {}).get("state") == "added":
            continue
        res = add_one(ctx, state["collage_id"], a, interactive, auto=not args.ask_always)
        state["done"][key] = res
        save()
        if res["state"] == "added":
            note = " (already in your library: left as it was)" if res["already_in_library"] else ""
            say(f"  {a['rank']:>2}. added: {res['name']}{note}")
            if not state["checked"] and res["queue_entry_removed"]:
                if collage_has(ctx, state["collage_id"], res["object_id"]):
                    state["checked"] = True
                    save()
                else:
                    say("\nSTOP: the first album vanished from the collage when its queue entry was removed.\n"
                        "Nothing more has been removed. Tell Claude; the plan needs changing.")
                    return 3
        else:
            say(f"  {a['rank']:>2}. NEEDS YOU: {a['artist']} - {a['album']} ({res['why']})")
    added = sum(1 for r in state["done"].values() if r["state"] == "added")
    todo = [k for k, r in state["done"].items() if r["state"] != "added"]
    say(f"\n{added} of {len(albums)} are in the collage.")
    if todo:
        say("Still to do by hand (or run this again after changing nothing: it will retry): "
            + ", ".join(sorted(todo, key=int)))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("test", help="try one album in a throw-away collage")
    t.add_argument("list")
    t.add_argument("--rank", type=int, default=None, help="which entry to try (default 20, else the first)")
    t.add_argument("--keep", action="store_true")
    r = sub.add_parser("run", help="make the collage and add every album")
    r.add_argument("list")
    r.add_argument("--dry-run", action="store_true", help="only show what would be searched for")
    r.add_argument("--ask-always", action="store_true", help="never pick for me: ask whenever ctx.fm isn't sure")
    args = p.parse_args()
    sys.exit({"test": cmd_test, "run": cmd_run}[args.cmd](args))


if __name__ == "__main__":
    main()
