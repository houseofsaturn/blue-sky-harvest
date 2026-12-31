# gleaner

The Discord courier for **cyby**. It watches five channels on Blue Sky Harvest.

### #gleanings → cyby's library
| You post | cyby gets |
|---|---|
| a link to an article | a clean EPUB: title, byline, text, greyscale images |
| a link to a PDF or EPUB | the file, as-is (up to 60 MB) |
| an attached PDF or EPUB | the file, as-is (within Discord's upload limit) |
| an attached .txt / .md / .html | an EPUB |
| a block of pasted text (25+ words) | an EPUB, titled from its first line |

Short chat lines are ignored.

### #sleepy-screens → cyby's sleep screens
Post images (attached or linked). Each becomes a 758×1024 greyscale PNG: never cropped or
enlarged, at least a 5 mm white margin, usually placed towards a corner (one in five centred).
Put the word `centre` in the message to centre it. Delete the post to delete the sleep screen.

### #readings → cyby's books folder
Attach an ebook (EPUB, PDF, MOBI, AZW3, FB2, DjVu, CBZ, TXT and other formats KOReader opens),
or post a direct download link (up to 60 MB). It's passed through untouched, keeping its own
filename (made plain ASCII), and cyby files it in `documents/readings`. Files too big for Discord
can be dropped straight into Dropbox → Apps → cyby → readings.
Cover and metadata files posted with a book (Calibre's `.opf`, `cover.jpg`) are left out quietly.

### #sstacks → cyby's sstacks folder
A few chosen Substack writers. Post a Substack link (`name.substack.com`, a post, or
`substack.com/@writer`) to subscribe. gleaner checks every 3 hours and sends each new **free**
post as a clean EPUB; paid-only posts are skipped with a 🔒 note, podcasts and threads ignored.
Only posts published after you subscribe, never a back catalogue.

`!list` · `!unsubscribe name` · `!cap 3` (at most 3 a week) · `!cap` (this week so far) ·
`!cap off` · `!check` (look now) · `!recent`. Over the cap, posts wait for next week, but never
more than a week's worth: the oldest waiting is let go. State lives in `~/.gleaner/sstacks.json`.

Try a publication without Discord: `.venv/bin/python gleaner.py --sstack https://name.substack.com ~/Desktop/test`

### #listenings → ctx.fm
Post a music link (Bandcamp, YouTube and so on) and it is added to the ctx.fm queue.
Include the word `collection` to add it to the collection instead.

### #glean-index ← cyby's glean button
The other direction: tap **glean** on cyby (dictionary window for a word, highlight menu for a
passage). cyby uploads one small JSON file to Dropbox `glean-index/`; gleaner checks every minute,
posts it here (the word in bold or the passage quoted, where it came from, and a link back to the
article read from the gleaned EPUB), adds a line to `~/glean-index.txt` on fatline (the full record,
never posted, never in this repo) and removes the file.
- React **🍃** to clear a glean (and gleaner's replies to it); the record keeps it. **🌱** = keep.
- Reply **`wiki`** to a glean: the opening of its Wikipedia article; **`link`**: just the link. Both
  come from fatline's own .zim via `tools/wikilookup.py`, run with the system python3
  (`WIKI_PYTHON`, default `/usr/bin/python3`, needs python3-libzim + python3-lxml).
- **`!last`** / **`!last 20`** lists recent gleans from the record; **`!check`** looks for new ones now.
- Settings: `GLEAN_CHANNEL` (default `glean-index`), `GLEAN_RECORD` (default `~/glean-index.txt`).
- Tests: `python3 gleaner/tests/test_glean_index.py` (pretend Dropbox + Discord).

### The shelf (every season, on fatline)
Everything gleaner delivers (articles, sstacks, books, sleep screens, music it passes to ctx.fm,
gleans from cyby) is also copied to `~/shelf/<season>/` on fatline, by the date it arrived. Seasons
run solstice/equinox to solstice/equinox (`autumn-2026`, `winter-2026-27`, `spring-2027`…). Nothing
there is ever edited or removed. Each season has one master list, remade as things arrive:
`<season>.txt` (one line per thing, in arrival order, nothing else) and `<season>.epub` (a small
catalogue for cyby: title page with the season's dates, the numbered list, the images in a grid, and an
index of names). `.venv/bin/python shelf.py` remakes them all, e.g. after a design change. The typeface
is EB Garamond (`gleaner/fonts/`, SIL Open Font License). The facts (when, where from) sit in `items.jsonl`; the things themselves
in `articles/`, `books/`, `images/`. Code: `gleaner/shelf.py`; tests: `gleaner/tests/test_shelf.py`.
`SHELF_DIR` changes the place (default `~/shelf`).

### Reactions and commands
⏳ working · ✅ done · ⚠️ partly done · ❌ failed. Anything posted while gleaner was
offline (the Mac asleep, say) is picked up when it comes back, up to 7 days.

`!help` (per channel), `!ping`, `!recent`, `!count`, `!ctx`.

## Set up (Mac)

```bash
cd ~/gleaner
bash setup.sh             # once: installs libraries, asks for the Discord token
bash service.sh install   # run in the background, start at login, restart if it stops
```

`service.sh` also has `status`, `log`, `restart` (after updating gleaner.py) and `uninstall`.
`bash run.sh` runs it in a Terminal window instead.

### Settings: `~/.gleaner/gleaner.env` (private, never commit it)

```
DISCORD_TOKEN=…
CHANNEL=gleanings
SCREENSAVER_CHANNEL=sleepy-screens
LISTEN_CHANNEL=listenings
BOOKS_CHANNEL=readings
SSTACKS_CHANNEL=sstacks
CTX_API_KEY=ctx_…
MODE=local
# CTX_BASE_URL=https://ctx.fm
# OUTPUT_DIR=~/Library/CloudStorage/Dropbox/Apps/cyby
# DROPBOX_SUBFOLDER=
```

Save secrets without them showing on screen (zsh):
`read -s "K?ctx API key: "; echo "CTX_API_KEY=$K" >> ~/.gleaner/gleaner.env; unset K`

## Test a conversion without Discord

```bash
.venv/bin/python gleaner.py --test "https://some.site/article" ~/Desktop/gleaner-test
```

## Moving to fatline (or any Linux machine)

The full walk-through is in [`../fatline/README.md`](../fatline/README.md). In short:
copy `~/.gleaner/` across, set `MODE=api`, run `python3 dropbox_login.py` (writes
`~/.gleaner/dropbox.env`; `--check` tests it), `bash setup.sh`, then stop the Mac's copy
(`bash service.sh uninstall`) and start this one (`bash service.sh install`). On Linux,
`service.sh` makes a systemd user service that runs from boot; `status`, `log`, `restart`
and `uninstall` work the same as on the Mac.
