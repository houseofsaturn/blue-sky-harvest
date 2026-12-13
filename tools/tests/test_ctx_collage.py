#!/usr/bin/env python3
"""Tests for tools/ctx_collage.py against a made-up ctx.fm (no network, no real key).

python3 tools/tests/test_ctx_collage.py
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "ctx_collage.py")


class FakeCtx:
    """Just enough of ctx.fm: collages, library entries, plain-language-add jobs."""

    def __init__(self, vanish=False):
        self.vanish = vanish            # True: removing a queue entry also empties collages (the bad case)
        self.collages, self.library, self.jobs, self.objects = {}, {}, {}, {}
        self.adds = 0
        self.preexisting = {}           # query -> object id already in the library
        k = self.obj("Kelela New Avatar")
        self.preexisting["Kelela New Avatar"] = k
        self.library[str(uuid.uuid4())] = k

    def obj(self, name):
        oid = self.objects.setdefault(name, str(uuid.uuid4()))
        return oid

    def library_has(self, oid):
        return oid in self.library.values()


def make_handler(fake):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, code, body=None):
            raw = json.dumps(body if body is not None else {}).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def body(self):
            n = int(self.headers.get("Content-Length") or 0)
            return json.loads(self.rfile.read(n)) if n else {}

        def auth(self):
            if self.headers.get("Authorization") != "Bearer ctx_fake":
                self.send(401, {"detail": "bad key"})
                return False
            return True

        def do_POST(self):
            if not self.auth():
                return
            p, b = self.path, self.body()
            if p == "/api/collages/":
                cid = str(uuid.uuid4())
                fake.collages[cid] = {"id": cid, "title": b["title"], "items": []}
                return self.send(201, fake.collages[cid])
            m = re.fullmatch(r"/api/collages/([^/]+)/items/", p)
            if m:
                c = fake.collages.get(m.group(1))
                if not c:
                    return self.send(404, {"detail": "no collage"})
                c["items"].append({"relation_id": str(uuid.uuid4()), "position": len(c["items"]),
                                   "media_object": {"id": b["media_object_id"]}, "library_entry": None})
                return self.send(201, c["items"][-1])
            if p == "/api/plain-language-add/":
                fake.adds += 1
                q = b["query"]
                jid = str(uuid.uuid4())
                fake.jobs[jid] = {"id": jid, "query": q, "status": "RUNNING", "stage": "x", "candidates": [],
                                  "media_object": None, "library_entry": None,
                                  "library_entry_was_existing": None, "error_message": None,
                                  "target_status": b["target_status"]}
                return self.send(202, dict(fake.jobs[jid], status="PENDING"))
            m = re.fullmatch(r"/api/plain-language-add/([^/]+)/(select|dismiss)/", p)
            if m:
                j = fake.jobs[m.group(1)]
                if m.group(2) == "select":
                    j["picked"] = b["candidate_id"]
                else:
                    j["status"] = "DISMISSED"
                return self.send(200, {})
            self.send(404, {"detail": "no route " + p})

        def do_GET(self):
            if not self.auth():
                return
            m = re.fullmatch(r"/api/plain-language-add/([^/]+)/", self.path)
            if m:
                j = fake.jobs[m.group(1)]
                q = j["query"]
                if j["status"] == "RUNNING":
                    if q.startswith("Twin Peaks") and "picked" not in j:
                        j["status"] = "AWAITING_DISAMBIGUATION"
                        j["candidates"] = [{"candidate_id": "t1", "display_name": "Echo",
                                            "artist_line": "Twin Peaks", "primary_type": "album"},
                                           {"candidate_id": "t2", "display_name": "Echo",
                                            "artist_line": "Twin Peaks", "primary_type": "album"}]
                    elif q.startswith("Song Duo Hovercraft") and "picked" not in j:
                        j["status"] = "AWAITING_DISAMBIGUATION"
                        j["candidates"] = [
                            {"candidate_id": "s0", "display_name": "Hovercraft", "artist_line": "Song Duo",
                             "primary_type": "album"},
                            {"candidate_id": "s1", "display_name": "Hovercraft (Original Version)",
                             "artist_line": "Song Duo", "primary_type": "song"},
                            {"candidate_id": "s2", "display_name": "Hovercraft (Original Version)",
                             "artist_line": "Song Duo", "primary_type": "song"}]
                    elif q.startswith("Song Duo Wrong") and "picked" not in j:
                        j["status"] = "AWAITING_DISAMBIGUATION"
                        j["candidates"] = [{"candidate_id": "w1", "display_name": "Wrong",
                                            "artist_line": "Song Duo", "primary_type": "album"}]
                    elif q.startswith("Gilla Band") and "picked" not in j:
                        j["status"] = "AWAITING_DISAMBIGUATION"
                        j["candidates"] = [{"candidate_id": "c1", "display_name": "Pugnello",
                                            "artist_line": "Gilla Band", "primary_type": "album"},
                                           {"candidate_id": "c3", "display_name": "Pugnello",
                                            "artist_line": "Gilla Band", "primary_type": "song"},
                                           {"candidate_id": "c2", "display_name": "Pugnello (live)",
                                            "artist_line": "Gilla Band", "primary_type": "album"}]
                    elif q.startswith("Nobody"):
                        j["status"] = "NO_MATCH"
                    else:
                        oid = fake.obj(q)
                        existed = fake.library_has(oid)
                        eid = next((e for e, o in fake.library.items() if o == oid), None)
                        if not existed:
                            eid = str(uuid.uuid4())
                            fake.library[eid] = oid
                        j.update(status="COMPLETED", media_object={"id": oid, "display_name": q},
                                 library_entry={"id": eid}, library_entry_was_existing=existed)
                elif j["status"] == "AWAITING_DISAMBIGUATION" and "picked" in j:
                    oid = fake.obj(q)
                    eid = str(uuid.uuid4())
                    fake.library[eid] = oid
                    j.update(status="COMPLETED", media_object={"id": oid, "display_name": q},
                             library_entry={"id": eid}, library_entry_was_existing=False)
                return self.send(200, j)
            m = re.fullmatch(r"/api/collages/([^/]+)/", self.path)
            if m and m.group(1) in fake.collages:
                return self.send(200, fake.collages[m.group(1)])
            self.send(404, {"detail": "no route"})

        def do_DELETE(self):
            if not self.auth():
                return
            m = re.fullmatch(r"/api/library-entries/([^/]+)/", self.path)
            if m:
                oid = fake.library.pop(m.group(1), None)
                if oid and fake.vanish:
                    for c in fake.collages.values():
                        c["items"] = [i for i in c["items"] if i["media_object"]["id"] != oid]
                return self.send(204)
            m = re.fullmatch(r"/api/collages/([^/]+)/", self.path)
            if m:
                fake.collages.pop(m.group(1), None)
                return self.send(204)
            self.send(404, {"detail": "no route"})

    return H


def serve(fake):
    srv = HTTPServer(("127.0.0.1", 0), make_handler(fake))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def run(srv, home, *args):
    env = dict(os.environ, HOME=home, CTX_API_KEY="ctx_fake", CTX_POLL="0.01",
               CTX_BASE=f"http://127.0.0.1:{srv.server_address[1]}")
    return subprocess.run([sys.executable, "-I", SCRIPT, *args], env=env, capture_output=True,
                          text=True, stdin=subprocess.DEVNULL, timeout=60)


LIST = """# title: Test chart (top 4)
1 | Kelela | New Avatar
2 | Tinashe | Popstar
3 | Gilla Band | Pugnello
4 | Nobody | Atall
5 | Underscores | U
6 | Twin Peaks | Echo
"""

checks = 0


def check(cond, msg):
    global checks
    checks += 1
    if not cond:
        print("FAIL:", msg)
        sys.exit(1)


def main():
    tmp = tempfile.mkdtemp()
    lst = os.path.join(tmp, "chart.txt")
    open(lst, "w", encoding="utf-8").write(LIST)
    os.makedirs(os.path.join(tmp, ".gleaner"))

    # 1. the throw-away test, album new to the library: kept in the collage, entry removed, collage deleted
    fake = FakeCtx()
    srv = serve(fake)
    r = run(srv, tmp, "test", lst, "--rank", "2")
    check(r.returncode == 0 and "KEEPS" in r.stdout, "test: collage keeps album\n" + r.stdout + r.stderr)
    check(not fake.library_has(fake.objects["Tinashe Popstar"]), "test: queue entry removed")
    check(not fake.collages, "test: throw-away collage deleted")
    check("ctx_fake" not in r.stdout + r.stderr, "test: key never printed")

    # 2. album already in the library: nothing removed, says the test is inconclusive
    fake = FakeCtx()
    srv = serve(fake)
    r = run(srv, tmp, "test", lst, "--rank", "1", "--keep")
    check(r.returncode == 2 and "already in your queue" in r.stdout, "test: existing album flagged\n" + r.stdout)
    check(fake.library_has(fake.preexisting["Kelela New Avatar"]), "test: existing entry untouched")
    check(len(fake.collages) == 1, "test --keep keeps the collage")

    # 3. the bad case: the collage loses the album when the entry goes
    fake = FakeCtx(vanish=True)
    srv = serve(fake)
    r = run(srv, tmp, "test", lst, "--rank", "2")
    check(r.returncode == 3 and "VANISHED" in r.stdout, "test: vanishing detected\n" + r.stdout)

    # 4. full run: one album already owned (left alone), one new, one picked by exact match,
    #    one truly ambiguous, one unmatched, one new
    state = os.path.join(tmp, ".gleaner", "ctx-collage-chart.json")
    fake = FakeCtx()
    srv = serve(fake)
    r = run(srv, tmp, "run", lst)
    check(r.returncode == 0, "run exits 0\n" + r.stdout + r.stderr)
    check("picked Pugnello" in r.stdout and "NEEDS YOU: Gilla Band" not in r.stdout, "run: exact album picked\n" + r.stdout)
    check("NEEDS YOU: Twin Peaks" in r.stdout and "NEEDS YOU: Nobody" in r.stdout, "run: flags the two\n" + r.stdout)
    check("4 of 6" in r.stdout, "run: 4 of 6\n" + r.stdout)
    (cid, coll), = fake.collages.items()
    check(coll["title"] == "Test chart (top 4)", "collage title from the list")
    names = {v: k for k, v in fake.objects.items()}
    check([names[i["media_object"]["id"]] for i in coll["items"]] ==
          ["Kelela New Avatar", "Tinashe Popstar", "Gilla Band Pugnello", "Underscores U"],
          "collage order = rank order")
    check(fake.library_has(fake.preexisting["Kelela New Avatar"]), "owned album left in the library")
    check(not fake.library_has(fake.objects["Tinashe Popstar"]), "new album's queue entry removed")
    check(len(fake.library) == 1, "library holds only what JC already had")

    # 5. run again: carries on, no duplicates, retries the two that failed
    before = fake.adds
    r = run(srv, tmp, "run", lst)
    check("Carrying on" in r.stdout, "run again carries on")
    check(fake.adds == before + 2, "only the two unfinished are retried")
    check(len(coll["items"]) == 4, "no duplicates in the collage")
    check(json.load(open(state))["collage_id"] == cid, "state file keeps the collage id")

    # 6. run with the bad case: stops after the first removal and removes nothing more
    os.remove(state)
    fake = FakeCtx(vanish=True)
    srv = serve(fake)
    lst2 = os.path.join(tmp, "chart2.txt")
    open(lst2, "w").write("# title: Bad\n1 | Tinashe | Popstar\n2 | Underscores | U\n")
    r = run(srv, tmp, "run", lst2)
    check(r.returncode == 3 and "STOP" in r.stdout, "run stops on vanishing\n" + r.stdout)
    check(fake.library_has(fake.objects["Tinashe Popstar"]) is False, "(first entry was the one removed)")
    check("Underscores U" not in fake.objects, "run: second album never searched for")

    # 6b. --ask-always never picks for me (no terminal here, so it is skipped)
    fake = FakeCtx()
    srv = serve(fake)
    r = run(srv, tmp, "run", lst, "--ask-always")
    check("NEEDS YOU: Gilla Band" in r.stdout and "picked Pugnello" not in r.stdout, "ask-always skips ambiguity\n" + r.stdout)

    # 6c. a list of songs: songs are picked as songs, never albums; identical song listings count once
    songs = os.path.join(tmp, "songs.txt")
    open(songs, "w", encoding="utf-8").write(
        "# title: Song mix (first 3)\n# kind: song\n"
        "1 | Quiet Force | Listen to the Music\n"
        "2 | Song Duo | Hovercraft - Original Version\n"
        "3 | Song Duo | Wrong\n")
    fake = FakeCtx()
    srv = serve(fake)
    r = run(srv, tmp, "run", songs)
    check("picked Hovercraft (Original Version) - Song Duo (exact title and artist, song)" in r.stdout,
          "song picked as a song\n" + r.stdout)
    check("NEEDS YOU: Song Duo - Wrong" in r.stdout, "an album is not taken for a song\n" + r.stdout)
    check("2 of 3" in r.stdout, "songs: 2 of 3\n" + r.stdout)
    r = run(srv, tmp, "test", songs)
    check("first entry" not in r.stderr and r.returncode in (0, 1, 2), "test works on a song list without --rank\n" + r.stdout + r.stderr)

    # 7. dry run: no network needed
    r = run(srv, tmp, "run", lst, "--dry-run")
    check(r.returncode == 0 and "6 albums" in r.stdout and "Kelela New Avatar" in r.stdout, "dry run lists the albums")

    print(f"ctx_collage: {checks} checks passed")


if __name__ == "__main__":
    main()
