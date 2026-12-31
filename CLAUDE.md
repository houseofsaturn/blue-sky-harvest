# Blue Sky Harvest: context for Claude

Read this first in any new chat or session about this project. README.md has the
architecture; this file has the working context.

## Who and why
- **JC**, Liverpool. Works at an art gallery; plays in a touring trio. Not a programmer:
  give exact Terminal commands to copy, one step at a time, and explain what each does.
- The ethos, in JC's words: "a calmer realm in which to experience the internet … quality
  over quantity. A fine-tuned, curated, safe space." **Nothing arrives unless JC chose it.**
  No RSS dumps, no auto-feeds. The one exception is #sstacks (a few chosen Substack writers,
  free posts only, weekly cap).
- The wider ethos (JC, 11 Nov 2026):
  - a **calm network** whose infrastructure JC mostly owns
  - a project JC **learns from**
  - **giving life back** to seemingly defunct technology (old Kindle, ThinkPads, maybe an iPod)
  - a more **autonomous** network, moving away from big tech (less reliance on the iPhone
    and MacBook)
  - the original **hacker ethos**
  - **sustainable**, and sometimes **off-grid**
  Weigh every design choice against these.
- **Primer: `docs/ethos.md`** (29 Nov 2026, rewritten as an essay at JC's request): Blue Sky Harvest
  read against Willem Deisinger's "Neo-Orality: New Data with Old Models" (*Good Computer*). The big
  ideas, not a checklist: turning the stream back into still text (gleaner + e-ink); a sluice, not a
  wall (navigate oral spaces like Discord, don't withdraw); gleaning by hand, not reaping; literate
  archiving (glean-index, the shared offline Wikipedia, batches that close); sources, not voices (no
  AI in the final build); old hardware as a meditative practice of control; tensions (pause not
  withdrawal, not nostalgia, a forest of one). Read it before proposing anything new.

## How this project is organised
One chat per area inside the claude.ai project. Chats can't talk to each other directly,
so **this file is the shared notebook**: when a chat finishes something, it updates
"Current state" / "Next" here and pushes to GitHub, so the next chat starts from the
latest picture. Pull before editing (another chat may have pushed).
- **gleaner**: the Discord bot and its channels, incl. the #readings TOC fixer
- **cyby**: the Kindle, KOReader plugin, Wikipedia dictionary, saving Wikipedia pictures,
  highlights / reading notes
- **fatline**: the always-on server (spare X200) and moving gleaner onto it
- **#off-grid** (exlo off-grid): GPS (H2T), exlo's own Wi-Fi for cyby, the daily briefing card
- **maps**: #maps channel and map atlases (touches fatline, cyby and exlo)
- **parked**: iPod / Rockbox, Winlink / radio, as and when
- **#faq** (general questions): questions about the project as a whole, housekeeping, cross-area decisions
- **ctx.fm**: JC's music library (queue / collection / rotation / notes) and how it joins
  the project (#listenings, cyby, iPod). API reference: `docs/ctx-api/` (README = short version)
WIKISTACK has its own repo and project. Its *code* may be reused here (JC, 12 Nov 2026), e.g. its ZIM
reader (`Stack`), link relatedness (`LinkJudge`) and article parser in `wikistack.py`; its story
and game content stays out.

## Rules
- **Device names are lowercase**: cyby, exlo, fatline, gleaner — even at the start of a sentence.
- **Never ask JC to paste secrets into chat** (Discord token, Dropbox keys, ctx.fm key).
  Use `read -s` prompts that write to `~/.gleaner/*.env`. The Mac's shell is **zsh**:
  `read -s "K?prompt: "` (bash's `read -p` fails there).
- Secrets never go in this repo.
- Push every change to GitHub as well as sending JC the file. GitHub is the master copy.
- gleaner runs on **fatline** now. To deploy a change: push to GitHub, then JC runs
  `ssh fatline`, `cd ~/blue-sky-harvest/gleaner && git pull && bash service.sh restart`,
  and checks the status shows the new version. No more downloading gleaner.py by hand.
  On fatline (bash) secrets prompts are `read -rs -p "Key: " K`; on the Mac (zsh) `read -s "K?prompt: "`.
- Plugin update on cyby (plugged into the Mac):
  `rm -rf /Volumes/Kindle/koreader/plugins/gleanings.koplugin && unzip -o ~/Downloads/gleanings.koplugin.zip -d /Volumes/Kindle/koreader/plugins/`,
  verify with grep, eject, restart KOReader.
- The WIKISTACK project has sealed story content (`claude/SEALED_STORY.md` in that repo):
  never reveal it to JC.

## Current state (Nov 2026)
- **gleaner 0.9.1 runs on fatline** (moved 14 Nov 2026, all channels tested OK): systemd user
  service `gleaner.service` with linger, code in `~/blue-sky-harvest/gleaner` (git clone via
  read-only deploy key), settings in `~/.gleaner/` (copied from the personal MacBook with scp),
  `MODE=api` (Dropbox API, existing dropbox.env worked). `bash service.sh status | log | restart`.
  The personal MacBook's copy is uninstalled; its `~/gleaner` and `~/.gleaner` can be deleted
  after a few calm days (keep a private backup of `~/.gleaner` if wanted).
- **gleaner 0.12.0** (31 Dec 2026, in the repo): the season catalogue. 0.11.0 (30 Dec): #glean-index and the shelf
  (see the glean and batches notes under Next).
- **gleaner 0.9.2** (3 Dec 2026, in the repo; deploy with the usual `git pull && bash service.sh restart`):
  `tidy_link()` turns Substack app share links (`open.substack.com/pub/NAME/p/SLUG`) into
  `NAME.substack.com/p/SLUG` and strips tracking (`?r=`, `utm_*`, fbclid…) before #gleanings fetches.
- Discord channels (Blue Sky Harvest): `#gleanings`, `#sleepy-screens`, `#readings`,
  `#sstacks`, `#listenings`, `#glean-index`. Env has `SCREENSAVER_CHANNEL=sleepy-screens`,
  `LISTEN_CHANNEL=listenings`; readings and sstacks are the code defaults.
- **cyby** (Kindle Paperwhite 2, KOReader v2026.07.1): gleanings plugin syncs
  `documents/gleanings`, `documents/readings`, `documents/sstacks` and `/mnt/us/screensavers`.
  Use Tools → Gleanings → Sync now, never Cloud storage → Synchronize. About 1.2 GB free.
  User patches live in `koreader/patches/` (repo) → `koreader/patches/` on cyby;
  `2-cyby-title.lua` shows "cyby" instead of "KOReader" on the home screen.
  Dictionaries: English Wiktionary (first), GCIDE and **Wikipedia 100k** (23 Nov 2026: built on fatline with
  `tools/wikidict.py` from the nopic ZIM in 25 min; 99,571 entries, 22,864 other names, 40 MB; output in
  `~/wikidict/` on fatline; scp to the Mac, cp -R into `koreader/data/dict/`; works). Upgrade later with
  `--articles 250000` (~120 MB) if words are missing. Backup of KOReader data:
  `~/cyby-backup` on the Mac (rsync commands in chat history).
- #sstacks subscribed to Kevin Munger's *Never Met a Science* (kevinmunger.substack.com).
  Substack's archive API didn't answer from the Mac; the RSS fallback works.
- Other ways in: drag files into Dropbox → Apps → cyby → readings (or sstacks) on the Mac.
- ctx.fm API spec saved in `docs/ctx-api/openapi.yaml` (12 Nov 2026), with a summary of the routes that matter
  in `docs/ctx-api/README.md`. gleaner uses only `profile` and `url-add` so far.
- `tools/pdf2epub.py` (5 Dec 2026, #faq): PDF made from an ebook → EPUB for cyby. Chapters from the PDF
  outline; rebuilds paragraphs (rejoins justified rows, cross-page paragraphs), block quotes and verse;
  keeps italics, note numbers (as KOReader popup noterefs) and every internal link (notes ↔ text,
  contents, index locators); drops ligatures (fi/fl) so dictionary lookup works; greyscale images.
  Tuned on *TechGnosis* (Internet Archive render, 376 pp: 300 notes, 3,016 links, 0 broken). Layout
  thresholds (x 27/38, set-off gap 8 pt) are book-specific: check a new book's output before trusting it.
  Needs `pip install pymupdf ebooklib pillow`. Possible later: a #readings option to convert a PDF.
- `tools/mobi2epub.py` fixed *Labyrinths* (MOBI7 with a TOC KOReader couldn't read).

## Machines
- **exlo**: ThinkPad X200s, Debian + NsCDE, 480 GB SSD, full English Wikipedia ZIM for
  WIKISTACK. The off-grid cyberdeck. Python 3.13.5. Wi-Fi is an Intel 5300 (iwlwifi):
  **no AP mode** (only IBSS/managed/monitor, and Kindles can't join ad-hoc), so exlo's own
  network for cyby needs a USB Wi-Fi dongle with AP support (AR9271 / ath9k_htc preferred);
  the 5300 stays as the upstream client. The H2T shows up as `/dev/ttyACM0`.
  Lid (14 Nov 2026): `/etc/systemd/logind.conf` had `HandleLidSwitch=ignore` (and on mains);
  overridden by `/etc/systemd/logind.conf.d/99-exlo-lid.conf` → suspend on lid-close, battery
  or mains. Revisit when the hotspot exists (exlo may need to stay awake, lid shut, serving cyby).
  Fan: idles ~2400 RPM in `auto` at ~37 °C (normal); `thinkfan` / a clean are options.
- **The server ("fatline")**: decided to start with JC's spare **ThinkPad X200** (in his
  office) instead of a Pi: free, exlo's twin, battery as a UPS, easy to move. Needs a
  2.5" SATA SSD (500 GB–1 TB), Debian, TLP battery limits, lid-closed. Then gleaner moves
  there with `MODE=api` and the Mac copy is uninstalled. Pi only if power or noise bothers him.
  Hardware checked (14 Nov 2026): **8 GB RAM** (2x 4 GB DDR3-1333 fitted, shows 7.7 GiB) and a
  **128 GB SSD** (119.2 GiB) already in it; was running Ubuntu Studio. 128 GB is plenty for
  gleaner; a bigger SSD only when big archives / map data need it. Spare: 2x Kingston
  KTA-MB1600S/4G. Run memtest86+ once Debian is on.
  Drive plan (14 Nov 2026): fit JC's spare **SanDisk Extreme II 480 GB** (SDSSDXP, 2.5" SATA)
  inside *before* installing Debian, since fatline will hold archives / backups. Check its
  health with `smartctl -a` after install. Spares: the 128 GB from the X200, several SanDisk
  250 GB SSDs (could go in USB cases for backups), a LaCie Rugged Mini (USB, probably a spinning
  disk; archives only, spin-down when idle, would be reformatted).
  **Build progress (14 Nov 2026):** Debian 13.7 (trixie) netinst installed, headless, user `jc`,
  ethernet `enp0s25`; USB stick written on exlo with dd. Mac reaches both with `ssh fatline` /
  `ssh exlo` (key login, ~/.ssh/config shortcuts). Done: avahi, lid ignore, consoleblank=60,
  unattended-upgrades, contrib enabled, TLP + tp-smapi-dkms with 40/80 thresholds active
  (needed `options thinkpad_ec force_io=1`). Reboot test passed; deploy key + clone done;
  gleaner moved and running. **Checks done (14–15 Nov 2026):** memtest86+ 3 full passes, 0 errors
  (~10 h); SSD SMART PASSED (0 reallocated, avg erase count 33, spare 100%, 1,076 h; baseline
  Total_Bad_Block 582, watch it doesn't grow; 810 past unexpected power losses); smartd now
  monitors it. BIOS has **no** "Power On with AC Attach" (only SpeedStep "Mode for AC/battery"),
  so after a long power cut fatline stays off until the power button is pressed. Still to do:
  genuine battery. btop installed (15 Nov 2026). **`fatline` command** (`fatline/fatline`, bash,
  0.1.0, linked into `~/.local/bin`): status, recent, today, log, restart, update, health, learn;
  each job echoes the real commands in grey, because JC wants to *learn* the command line from
  it (keep that teaching style when extending it). Ideas JC liked, not built: a login screen
  (motd) showing what gleaner delivered since last login, Gemini/w3m small-web browsing.
  **Location / remote access (15 Nov 2026):** fatline will live in JC's **office at the gallery**
  (work network; advised to check with IT, ideally a guest network/segment: fatline only needs
  outbound internet). Remote access: **Tailscale** for the Mac and exlo (outbound only, no ports
  opened; disable key expiry for fatline); JC wants to **migrate to Headscale** (self-hosted
  coordination server) when the time is right. Possible extra: a `!fatline` status command in
  Discord via gleaner.
  **Tailscale set up (15 Nov 2026):** fatline (100.90.163.115) and the personal MacBook joined
  (tailnet login chosen by JC; fatline needed `apt install curl` first; the Mac app's sign-in
  button did nothing, so `/Applications/Tailscale.app/Contents/MacOS/Tailscale up` gave the link).
  Personal MacBook: `ssh fatline` → HostName `fatline` (MagicDNS), works anywhere. **Key expiry for
  fatline disabled** (16 Nov 2026; checked with `tailscale status --self --json | grep -i keyexpiry` →
  nothing). Still to do: Tailscale on the work laptop (and repoint its
  `fatline.local` shortcut to `fatline`), Tailscale on exlo.
  Battery: fatline's is an **unbranded clone** (label 10.8 V 5200 mAh 56.2 Wh; chip claims SANYO,
  48.8 Wh, 23 cycles, so the figures are likely fake). Stuck at 36%, won't charge even with
  `tlp fullcharge` (light green). exlo had a similar problem. JC will source a genuine Lenovo
  battery (fits X200 and X200s); fatline runs on mains meanwhile.
  Software side ready (11 Nov 2026): step-by-step guide in `fatline/README.md` (Debian netinst,
  no desktop, SSH as `fatline.local` via avahi, lid ignore, consoleblank, unattended-upgrades,
  TLP 40/80 via tp-smapi-dkms, read-only GitHub deploy key, `scp -r ~/.gleaner`),
  `gleaner/service.sh` now does Linux too (systemd user service + linger; log via journalctl),
  and `gleaner/dropbox_login.py` makes `~/.gleaner/dropbox.env` (same Dropbox app as cyby's
  KOReader; needs files.content.write). On fatline gleaner lives in `~/blue-sky-harvest/gleaner`
  and updates with `git pull && bash service.sh restart`.
- **exlomax**: high-spec Windows 11 Pro PC in JC's office (department-owned, full permission;
  reached over SSH from the MacBook). Ryzen 9 5900X (12 cores / 24 threads), 32 GB RAM,
  RTX 3080 Ti (12 GB), Python 3.12, ~1.36 TB free on D: (Oct 2026). Already holds a copy of
  exlo's Wikipedia ZIM (`wikipedia_en_all_maxi_2026-08.zim`). **Not part of Blue Sky
  Harvest's infrastructure**: only for heavy one-off processing during the build (e.g. the
  Wikipedia dictionary, map rendering). Nothing should depend on it running. Specs come
  from the WIKISTACK repo (docs/HANDOVER.md).
- **H2T**: Heltec T114 with GPS, running **MeshCore** (not Meshtastic; read it with meshcore-cli / the `meshcore` Python package). Mesh messaging rejected; GPS for exlo is the use.
- **Heltec WiFi LoRa 32 V4** dev kit with antenna (ESP32-S3, LoRa, OLED): spare, no job yet.
  Parked with the H2T for #off-grid; maybe a small gleaner status display for fatline one day.
- **USB dual-band Wi-Fi adapter** ("600 Mbps", chipset unknown): for exlo's own hotspot for
  cyby (second card, so exlo can stay connected while serving cyby). Check the chip with
  `lsusb` on exlo before relying on it. Not needed on fatline (ethernet + built-in Wi-Fi).
- **iPod** (generation unknown, check model number A1136 / A1238): idea is Rockbox + SD mod.
- GitHub account houseofsaturn (repos: wikistack, blue-sky-harvest). JC's 2FA currently lives
  on his work MacBook; he's advised to move it to a phone authenticator app.

## Next
1. ~~Wikipedia dictionary for cyby~~ done 23 Nov 2026 on fatline (not exlomax after all), see cyby above.
2. ~~Set up fatline and move gleaner to it~~ done 14 Nov 2026. Small fatline leftovers above.
3. Map atlases: `#maps` channel, greyscale PDF atlases from OpenStreetMap, rendered on the server.
5. exlo off-grid: GPS from the H2T, exlo's own Wi-Fi hotspot so cyby can collect from exlo
   away from home, local maps, a daily briefing card (sunrise/sunset, moon, saved forecast,
   barometer via a BME280, tide tables fetched ahead).
   **Progress (14 Nov 2026, #off-grid):** H2T now belongs to exlo (the phone has its own GPS; the
   Heltec V4 can be the phone's BLE board later). Reflashed over SSH to MeshCore **companion USB
   v1.18.0** (`Heltec_t114_companion_radio_usb-v1.18.0-81dbae5.zip`) with `adafruit-nrfutil dfu
   serial ... -p /dev/ttyACM0 -b 115200 --singlebank --touch 1200` (the 1200-baud touch opens the
   *serial* bootloader, not the UF2 drive; the drive needs a physical double-press). Tools in
   `~/offgrid/venv` (meshcore-cli, adafruit-nrfutil). `meshcli -s /dev/ttyACM0 infos` answers
   (node name jcjcjcjc) with adv_lat/adv_lon. GPS on/off is a custom var: `get custom`, `set gps 1`.
   **GPS fix confirmed** (14 Nov 2026: H2T clock correct after a while by the window).
   `offgrid/where.py` (0.1.0) reads position + clock and saves `~/offgrid/state/where.json`
   (fresh only if the H2T clock agrees with exlo's). Next: the briefing card (sun, moon first).
   Still to ask: which coast for tides. Hotspot needs the USB dongle (check its chip with `lsusb`).
6. #readings auto-fixing books with no working table of contents (mobi2epub, Calibre).

Idea in discussion (ctx.fm chat, 12 Nov 2026): **music conversations in #listenings**. gleaner answers
"artists connected to Milford Graves", "who mattered in 70s free jazz" from Wikipedia (links,
infoboxes, link-back / shared-link ranking). JC always names the artist or topic; gleaner does **not**
read "what's on rotation" as a starting point (decided 12 Nov 2026). ctx has two jobs only: queue
the pick JC reacts to, and mark or skip suggestions already in his queue or collection.
**No AI in the final build** (JC's decision): every suggestion comes with the Wikipedia sentence that
connects it.
**A command language, not a chatbot** (JC, 12 Nov 2026): gleaner recognises a small, fixed set of request
templates (e.g. "define X", "connected to X", "N records of X"), strips filler, looks the subject up by
title, and does one job per template. Unknown phrasing gets the list of forms it knows (and is logged so
we can decide what to teach next). JC wants to learn its language like a command line: deliberate,
focused questions fit the slow, calm network. Keep the vocabulary small and predictable. "Primer" EPUBs for cyby (a calm, finished reading pack through several articles) are **on ice**
until the conversations work.
**Prototype built (12 Nov 2026): `tools/connections.py`** (libzim + lxml only; borrows WIKISTACK's skip
lists, link handling and LinkJudge scoring rather than importing wikistack.py). `python3 connections.py
"Milford Graves" [--why] [--all]` → links ranked by mentions, lead, infobox, link-back, shared links;
grouped as musicians/groups, records, labels, scenes (people/places/other with --all), each with its
sentence. Tests: `tools/tests/test_connections.py` (made-up music archive + crash run over a real .zim;
3,821 climate-mini articles, 0 errors). Repo cloned on exlo at `~/blue-sky-harvest` (update: `git pull`).
**First real run (16 Nov 2026, exlo, maxi ZIM): "Milford Graves" read 138 linked articles in 3.6 s.**
Ranking looked right (NYAQ, Ayler, Cyrille, Logan, Pullen, W. Parker; Graves/Pullen Yale concert,
Bäbi, NYAQ albums; Tzadik, DIW, ESP; free jazz). 0.2 fixes: infobox clean-up (CSS, hlists, hidden
dates, ref marks), sentences split after "." inside brackets / quotes, "rel." etc., reason sentence
centred on the name, records no longer tie (shared cap 0.5). Open: ESP-Disk ranks low (no link back
though 6 mentions); JC to judge who's missing. Second run (0.2, --top 15) looked good to JC.
Parked: repeated reason sentences (several links share one sentence, e.g. the opening; fix idea: use
another sentence, else the target's own first line). Scores = mentioned 0.30 + lead 0.15 + infobox
0.10 + links back 0.25 + shared 0.20 (explained to JC; hide numbers in Discord).
**Next (JC at exlomax, 16 Nov 2026 pm): build the music database on exlomax** from Wikidata (facts:
genre, label, instrument, member of, active years; truthy dump ~40 GB bz2) + Wikipedia categories +
MusicBrainz (CC0; performer credits, member-of-band, collaboration). Output: one small file for exlo /
fatline. Downloads are big: start them first.
**Done 16 Nov 2026:** downloads on exlomax in `D:\musicdb\downloads` (MB snapshot 20261114-002230:
mbdump 7.2 GB, derived 505 MB; enwiki page 2.25 GB, page_props 463 MB). **Wikidata dropped for now**
(huge, slow in plain Python; MusicBrainz covers most of it). `tools/musicdb/`: `build_musicdb.py`
(stdlib; resumable steps; unpack → wiki match via Q-ids → artists → rel → performer credits →
played-together pairs (≤12 performers per item) → instruments, genres → `music.db`), `musicdb.py`
(lookup), `test_musicdb.py` (made-up dumps in real formats; passes).
First run (16 Nov 2026): unpack took only ~12 min; then a database step made exlomax freeze (likely
memory; Start menu and SSH dead for 3 h, hard restart). 0.2: memory watchdog (stops itself below 3 GB
free, exit code 3), below-normal priority, progress lines + `work\build.log`, SQLite cache 512 MB,
played-step SQL run one statement at a time. Rerun with `--redo` after a crash (work.db has no journal).
**Second run (0.2) worked: 8.2 min, never under 24.8 GB free, music.db 644 MB** (3.04M artists, 813k
relationships, 2.55M played-together pairs, 802k instruments, 485k genres). Bug: 0 Wikidata→enwiki
matches (only 10,926 direct links), because the Nov 2026 enwiki .sql.gz puts the `INSERT INTO … VALUES`
header on its own line with one row per line after it. 0.3 reads every line.
**0.3 worked (16 Nov 2026, 10.4 min): 179,616 artists matched to English Wikipedia** (173,697 via
Wikidata), `D:\musicdb\music.db` 650 MB. Graves lookup: member of NYAQ (1964–, percussion), taught
Patrick Soluri; played with W. Parker 20, Ayler 15, Montego Joe 17, D. Ayler, Cyrille, Silva, Gomez,
Gayle, Murray, H. Glover… (finds people the Wikipedia ranking missed). Known rough edges: counts are
*tracks*, so one 17-track album inflates a whole band (Montego Joe's sidemen); examples are track
titles not albums; generic instrument classes ("membranophone") show. Fix idea: map recording →
release via track/medium, count shared releases, show album titles. Then copy music.db to exlo and
fold it into connections.py.
**0.4 (16 Nov 2026, built, tested on made-up dumps):** credits traced to **albums** (release groups:
reissues once) incl. the album's own artist credit; compilations / DJ-mix / mixtape and "Various
Artists" left out; `played(a, b, albums, tracks, example, year)` ranked by albums; generic instrument
classes dropped; `label(artist, name, n)`. Needs 9 more tables (track, medium, release_group, …,
release_group_meta in derived): first run re-unpacks (~12 min). Run with `--redo`. Wikidata: JC asked;
advised to leave it out until a real question needs it (mainly non-music: works, influences, movements).
**0.4 worked on exlomax (16 Nov 2026, 25.6 min incl. re-unpack; music.db 915 MB):** 6.6M artist-album
credits, 5.5M pairs, 737k instruments, 485k genres, 1.85M artist labels, 537k compilations left out.
Graves now: Laswell 4 albums, W. Parker 3, Cyrille 2 (Dialogue of the Drums 1974), Gomez / M. Allen
(Barrage 1965), Glover / Doyle (Bäbi 1977), Pullen (Yale 1966, via joint artist credit); Montego Joe's
sidemen down to 1 album. Labels: Tzadik, DIW, ESP-Disk… MB quirk: some first-release years are
reissue dates (Arriba! 1994). Copying music.db to exlo (`~/musicdb/music.db`, via `scp -3` from the Mac).
**connections 0.3 (16 Nov 2026): music.db folded in** (found via MUSICDB, ~/musicdb/music.db, or
--musicdb; --no-musicdb to switch off). Seed matched to its MB artist by Wikipedia title (else name,
most connected). Linked musicians get a "MusicBrainz: 2 albums together, first … (year)" / "member of
(1964–1972)" / "teacher" line; MB partners not linked from the article are added (max 30), incl. ones
with no Wikipedia article ("not on Wikipedia"). Scores: Wikipedia parts (1.00) + played (albums up to
3: 0.25, else tracks: 0.10) + band/teacher 0.10, all ÷ 1.35 so still 0–1. Tests pass (made-up zim +
tiny music.db; climate crash run).
**First combined run on exlo (16 Nov 2026):** music.db copied to exlo `~/musicdb/` (scp -3 from the Mac,
873 MB, 74 s); Graves ran in ~4 s + music.db. Top 15 musicians all Wikipedia-linked, nearly all with a
MusicBrainz line (NYAQ member of 1964–; Parker 3 albums; Cyrille Dialogue of the Drums; Pullen Yale;
Bley / M. Allen / Gómez Barrage). 23 MB-only musicians added (Laswell 4 albums, H. Glover, S. Morgan,
C. Gayle) but all below the top 15: open question for JC whether MusicBrainz should weigh more.
Next: copy music.db to fatline; fatline needs its own Wikipedia (text-only "nopic", ~46 GB per Kiwix,
download on fatline itself); python3-libzim + python3-lxml on fatline.
**fatline set up for music (16 Nov 2026):** `~/musicdb/music.db` copied (scp -3 from exlomax, 872 MB);
python3-libzim 3.6 + python3-lxml installed; `~/zim/wikipedia_en_all_nopic_2026-06.zim` downloading
with `wget -bc` (latest nopic; ~60-70 GB; 20-45 MB/s, ~35 min; log `~/zim/wget-log`). Find the latest
name with `curl -sL https://download.kiwix.org/zim/wikipedia/ | grep -o 'wikipedia_en_all_nopic_[0-9-]*\.zim' | sort -u | tail -1`
(-L needed: the page redirects). **Download finished; Graves test on fatline passed (16 Nov 2026):**
`connections 0.3 · wikipedia_en_all_nopic_2026-06.zim · music.db`, 138 articles in 2.5 s, same ranking as
exlo. Small bug seen: "Yoruba language" shown under Labels (fixed in 0.4, see below). fatline now has everything the music conversations need.
Next: gleaner #listenings commands (the command language) calling connections.py on fatline.
**connections 0.4 (18 Nov 2026, from JC's tests of IRIDA Records, RVNG Intl., "nirvana")**: (1) **lower case finds the
page** (`Wiki.exact`: as typed, capital first letter, Title Case) instead of a title-search guess, which had returned
the *Nirvana* greatest-hits album. (2) **Ambiguous names are not guessed** (`choose_seed`): a name whose page is a
disambiguation page or not music ("Nirvana" the concept) is checked for music pages (its disambiguation page,
"Name (band)", "(singer)", "(album)", "(record label)" …); one musician/label reading is used and the others named;
with music.db the far better connected one wins (>= 20 connections and 5x the next); otherwise the options are listed
(exit 2) and JC asks again with the full title. (3) **A label is shaped like a label**: "Artists on the label", each
with "On the label: records (years)" (the label article's linked records hang on the artist named in their first
sentence; MusicBrainz adds the rest), then "Other records", "Related labels" (score >= 0.20), scenes; music.db
`label` roster ranks by albums on the label (score part "on label" 0.30, ÷1.30). Records/scenes/labels no longer
pull an artist's MusicBrainz partners (the Nirvana *album* had shown the band's). (4) **`kind()` label test**: the
label word must be what the page *is* ("is a(n) … record label"), so photographers and languages are no longer
labels (Charles Peterson, Yoruba). (5) **No sentence is printed twice**: the next-best sentence is used, else
"(named in the same sentence as X)" (closes the parked duplicate-sentence item). (6) music.db 0.5 adds
`label_album(label, artist, album, year)` and `label(name)` index: **to get record titles on labels, rerun
`build_musicdb.py` on exlomax *without* --redo** (few minutes), then copy music.db to exlo/fatline. Until then
labels list artists with album counts only. `musicdb.py "Label name"` also prints a roster. Tests extended (made-up
label, look-alike "Hush", "Ember"); all pass.
**Mozart hang (18 Nov 2026, JC on fatline, still 0.3 code):** stalled after "read 250 linked articles", i.e. in the music.db
step; cause not confirmed (a composer is credited on tens of thousands of albums, so his `played` rows are huge; a
synthetic 400k-pair hub ran in 0.1 s warm, so a cold disk is the suspect). Fixed regardless: partners read only the top
rows per side, composite `played` indexes in the 0.5 build, and **any music.db lookup is abandoned after 25 s** (stderr
says so; answer is Wikipedia-only). **Open design question: classical.** Composers are credited as album artists, so
"played with" really means "who recorded them"; labels matter little; the real unit is work + performers (conductor,
orchestra, soloist). Ideas, not built: a composer shape ("recorded most by", works from Wikipedia), a "recordings of
<work>" template using MusicBrainz works (needs the `work` tables, not in music.db yet). Wait for JC's view.
**music.db 0.5 built (24 Nov 2026, exlomax, 14.2 min, 1,277 MB, 3,765,151 label albums)**; copied to fatline as
`~/musicdb/music.db` (old one kept as `music.db.old` until JC is happy). **"nirvana" bug (24 Nov 2026):** read as Azealia
Banks, because (a) the band page's hatnote link to "Nirvana (disambiguation)" has class `mw-disambig`, which my check
took as "this page is a disambiguation page", so "Nirvana (band)" was dropped, and (b) every link on the disambiguation
page counted as a candidate, incl. artists merely mentioned in an entry. Fixed: only `dmbox-disambig` / `#disambigbox`
count; a candidate's own title must start with the name asked about; whole list scanned. Regression tests added.
**Composer layout (24 Nov 2026, from JC's Mozart run; connections 0.5):** a page whose first sentence says the person *is* a
composer first ("a Classical composer", not "a jazz pianist, composer") gets: **People** (Wikipedia links; family, teachers,
pupils; "person" pages count), **Works** (new kind `work`: first sentence "is an opera / symphony / concerto / quartet /
requiem …" plus a music-context word), **Most often recorded by** (MusicBrainz pairs read as "albums with his name on";
other composers dropped because those pairs are couplings, "61 albums with Bach"; top 15; score is relative to the top),
Records and scenes; no labels, no "albums together" lines. Also: `kind()` record test needs Released/Recorded/Studio
(a cathedral's "Length" or a sport's "Venue" made them records), "List of …" and "… discography" pages are `other`.
Not built: "recordings of <work>", MusicBrainz work tables.
**Quietus top 50 into a ctx collage (9 Dec 2026, DONE: 47 of 50 in the collage, JC happy to leave the other three: 22 Finn Loxbo, 35 Sourdure, 49 Relentless Youth Club):** JC wants the Quietus Albums of the
Year 2026 top 50 as a ctx **collage** (ctx's curated list), **not** his queue or collection. ctx can't add by
description without a library status, so `tools/ctx_collage.py` queues each album (`plain-language-add`), puts it in
the collage, then deletes the queue entry **only if the script just created it** (`library_entry_was_existing` is
false; owned albums are never touched). List: `tools/lists/quietus-2026-top50.txt` (rank | artist | album, from
the chart pages 3-5). `test LIST --rank N` tries one album in a throw-away collage and checks the collage KEEPS
the album after the entry is removed (the spec doesn't say; unverified on real ctx); `run LIST` stops itself if
the first album vanishes. **Real test passed on fatline (9 Dec 2026): the collage KEEPS the album after the queue entry is removed.**
ctx lists songs next to albums, so 0.2 picks by itself only when exactly one candidate is an album/EP with the
exact title and every listed artist (`--ask-always` turns that off); otherwise a numbered prompt at a terminal,
and unmatched albums are listed for JC. Resumable via `~/.gleaner/ctx-collage-<list>.json`. Tests: `tools/tests/test_ctx_collage.py` (fake ctx, 26 checks).
Reusable for other year-end lists: add a `tools/lists/<name>.txt`, then `python3 ctx_collage.py test LIST` and `run LIST` on fatline.
**Numero Group playlists into ctx collages (13 Dec 2026, JC, in progress):** JC has no Spotify and wants Numero's
playlists (numerogroup.com/blogs/stream, ~80 of them, e.g. Numero 95 "Software Sounds", 131 songs) as ctx collages, first 30
tracks each, and asked about a weekly-updating one. Found: numerogroup.com pages list **no tracks** (the track section says
"LOADING..."; the full list is Spotify only) and the stream page has **no Discover-Weekly-style list** (Discover Weekly is Spotify's
personal playlist, not Numero's; JC to say where he saw a weekly Numero one). Neither numerogroup.com nor open.spotify.com is
reachable from the claude.ai workspace; fatline can reach them. `tools/playlist_read.py` (0.1, **works on the real page**: Numero 95, 30 tracks, 13 Dec 2026) reads
a public playlist's embed page (unofficial, no account, may break) and writes `rank | artist | title` with `# kind: song`; 10 tests on
made-up pages. `ctx_collage.py` 0.3 has **song mode** (`# kind: song` in the list: picks only `song` candidates with exact title +
artist; identical duplicate listings count once; `test` now defaults to rank 20 if present, else the first). Not built yet: a
weekly "replace the collage contents" mode + systemd timer on fatline. Ethos check: a weekly auto-update is an auto-feed, so
only for playlists JC names, replacing (not piling up), capped at 30.
**Bandcamp Daily best ambient 2026 (16 Dec 2026, DONE: 12 of 12 in a ctx collage):** `tools/lists/bandcamp-ambient-2026.txt`, made with `ctx_collage.py run`. Article order, not a ranking. **Numero 95 song run: 30 of 30 in a collage (16 Dec 2026), so song mode works on real ctx.** JC parked the idea of sharing ctx_collage with the ctx.fm beta Discord (16 Dec); the share-ready plan (standalone package, own key prompt, paste-in list mode, README, no Spotify reader, ask ctx's maker first) is in chat history.

Idea in discussion (cyby chat, 14 Nov 2026): **look up later from cyby**. JC highlights a passage on
cyby, taps a button in KOReader's highlight menu, and it's queued (works offline); on the next sync the
gleanings plugin drops it in the Dropbox app folder and gleaner posts it to its own Discord channel
(quote, note, title, link to the original via the EPUB's DC:source, Wikipedia search link); react ✅
when done. Only what JC taps is sent, never all highlights. **gleaner is the one tool** (JC): this is
gleaner working in the other direction, not a new tool; channels are doors into gleaner, and this one is
separate from #gleanings because the job differs. Names are **undecided**: placeholders are button
"Look up later", channel `#lookups`, folder `lookups/`. JC is unsure "glean" is the right word for it;
rejected so far: seek/#seekings, harvest words (#sheaves, #threshing…), #marginalia, Snow Crash nouns
(#hypercards, #intel). Reading-notes button comes later, on the same pipe. **Not built yet.**
**Decided (JC, 23 Nov 2026):** the cyby button is **"glean"** (lower case, "glean this word"), in **both** the
highlight menu (passages) and the dictionary popup (single words: look first, glean only if cyby can't
answer). Name everywhere: **glean-index** (JC, 23 Nov 2026: "it is the glean index, so it should be called the same
thing across the system"): Discord **`#glean-index`**, Dropbox folder **`glean-index/`**, record on fatline
**`~/glean-index.txt`**. (Each post is a term + where it was found, like a book's index; nod to Kinbote's
index in *Pale Fire*; #memorabilia was the runner-up.) glean-index/ is the first Dropbox folder travelling *from* cyby. Record format: one line per glean
(date time · passage · source); never in the repo, it's personal. No note prompt for now (typing on cyby is slow;
revisit). Posts carry exactly what was sent: the passage + where it came from (title, link back to the
article / book title), **no Wikipedia text added**. Reactions: **🍃 = clear** (post disappears; JC found ✅
too admin-like), **🌱 = keep**; other emoji ignored. gleaner keeps a quiet plain-text record of every glean
on fatline (`~/glean-index.txt`) (never posted; feeds `!last` and maybe seasonal batches). Commands: `!last 10` / `!last 20`;
reply to a glean with `wiki` (opening paragraph) or `link` (Wikipedia link), answered from fatline's own
ZIM, not the web ("keep it in house").
**cyby half built (1 Dec 2026, not yet on cyby):** `gleanings.koplugin` now adds **glean** to the highlight
menu (`06b_glean`, after Dictionary; passage saved as an underlined highlight) and the dictionary window
(`addToDictButtons` id `glean`; turns into "gleaned"). Queue in `koreader/settings/glean-index-queue.lua`;
uploads `glean-index/<id>.json` (mode add) at each sync, or 2 s after a glean when Wi-Fi is on. JSON:
v, id, kind, text (max 1500 chars), title, authors, file, folder, chapter, gleaned_at, device. If
Dropbox refuses (e.g. KOReader's token lacks files.content.write) nothing is lost and the sync message
says why. Tests: `koreader/tests/test_glean.py` (LuaJIT via lupa, stand-in KOReader; all pass).
**Fix (30 Dec 2026):** first install on cyby hung the dictionary popup ("Searching dictionary…" stuck).
Cause: KOReader v2026.07.1's Button calls `text_func()` with **no arguments** (DictQuickLookup copies the
spec's text_func straight onto the button), despite the API comment showing `text_func(dict_popup)`.
Now a fixed `text = "glean"`; the callback relabels it "gleaned". `enable_func` *does* get the popup.
Test now calls labels the real way. (JC's first install also picked up an old zip in ~/Downloads:
`grep -c glean` gives 16 for the old plugin, 63+ for the new one.)
**Working on cyby (30 Dec 2026):** 3 test gleans arrived in Dropbox `Apps/cyby/glean-index/`. JC asked for
gleaned **words underlined too** ("so we can keep track what has been gleaned"): the dictionary glean now
sets `dict_popup.save_highlight` with drawer "underscore" (the popup's own Highlight mechanism; saved on
close) and relabels its Highlight button "Unhighlight". **Incident (30 Dec 2026):** after the dictionary
hang JC force-restarted cyby; KOReader then wouldn't start (crash.log: `module
'apps/filemanager/filemanagerbookinfo' not found`, a KOReader core file gone; `koreader/patches/` was also
missing). Fixed by unzipping `koreader-kindlepw2-v2026.07.1.zip` (GitHub release) over /Volumes/Kindle/
(keeps settings, plugins, dicts). `diskutil verifyVolume` found the FAT volume clean. Settings backed up to
`~/cyby-backup/2026-12-30` on the Mac; `2-cyby-title.lua` patch restored. If KOReader won't start again:
read `koreader/crash.log` first.
**cyby half DONE (30 Dec 2026):** JC confirmed words and passages glean and stay underlined on cyby.
**gleaner half built (30 Dec 2026, gleaner 0.10.0; JC made #glean-index):** `glean_loop` checks Dropbox
`glean-index/` every 60 s, posts each glean (quoted, `-# from *Title*, Author · Chapter`,
`-# <link>`; link read from the gleaned EPUB's DC:source by matching `file`/`folder`; books from
#readings usually have none), appends `~/glean-index.txt` (`date · text · Title - Author · Chapter ·
link`; plain hyphen since 0.10.2), then deletes the JSON. State `~/.gleaner/glean-index.json` (glean id → post; post → text,
replies, kept) so nothing posts twice. 🍃 deletes the post + gleaner's wiki/link replies (JC's own
`wiki` messages too if the bot may; else left); 🌱 sets kept. Reply `wiki` / `link` → `tools/wikilookup.py`
(0.1.0; reuses connections.py's Wiki; exact title first, else nearest suggestion labelled "Closest page")
run with system python3 because gleaner's venv has no libzim. `!last [N≤50]`, `!check`, `!help`.
Reactions made while gleaner is offline are missed (no catch-up for them). Tests:
`gleaner/tests/test_glean_index.py` (30 checks). **Live and working (30 Dec 2026).** 0.10.1: words are
quoted like passages, no bold (JC wanted one look for every glean).

**Seasonal batches: design settled (cyby chat, 30 Dec 2026), not built.** Full notes: claude.ai project doc
`ideas/batches.md`. In short: **the shelf** on fatline (`~/shelf/<season>/`): gleaner keeps a copy of
**everything** it delivers (articles, sstacks, books from #readings, sleep-screen images, #listenings
music, gleans), filed by arrival date. Seasons run solstice/equinox to solstice/equinox, **named plainly**
(`autumn-2026`, `winter-2026-27`, `spring-2027`…; heading line "winter 2026-27"). **No editing, no 🍃,
no review** (JC: "whatever is gleaned and collected sits next to one another… the context and the threads
between comes in the future when a season has passed. Like the theology idea of typology."). A season
closes untouched at the equinox/solstice. **One master list per season**, in arrival order, no dates,
links or sources: `<season>.txt` (plain, the lasting form) + `<season>.epub` (same list for cyby, remade
as items arrive). Line formats: glean (word or passage) `“slop”` (EPUB italic); article / sstack
`Title - Author`; book `TITLE IN CAPITALS - Author` (EPUB small caps); music `♪ Album - Artist`;
**always a plain hyphen " - ", never an em dash "—"** (JC: an em dash reads as AI-generated); image
`[image N]` in the txt (files in the season folder), the picture itself (greyscale) in the EPUB. The items
themselves sit in the season folder behind the list, each carrying its own source. Sizes: ~100–300 MB a
season, fine. **First:** backfill **autumn 2026** (as a finished, closed example) and **winter 2026–27**
so far, from Dropbox (dated by delivery), Discord history (#listenings, dates) and `~/glean-index.txt`.
**Reality log parked** (lives in the New Models Google Sheet, fatline can't read it). Bespoke batches later.
Batches are **for JC's own use only** (JC, 31 Dec 2026): not for offering, swapping or sharing; drop the
Small Batch stall / vendor-call idea.
**Stage 1 built (30 Dec 2026, gleaner 0.11.0, `gleaner/shelf.py`):** every delivery (run_jobs: articles,
PDFs, notes, books, sleep screens, music via `listen_to_full` + `release_names`; sstacks in
check_sstacks; gleans in post_gleans, filed by cyby's `gleaned_at`) calls `self.shelve(...)`, which never
raises. `Result` now carries `author` and `data`; `epub_meta()` reads an EPUB's title/creator for books.
Seasons from Meeus ch. 27 (checked: autumn 2026 23 Sep 00:06Z, winter 21 Dec 20:51Z, spring 2027 20 Mar
20:26Z). `~/shelf/<slug>/`: `<slug>.txt` (heading `winter 2026-27`, plain hyphens), `<slug>.epub`
(gleans `<i>`, books hand-made small caps `.sc` uppercase at 0.82em, music `♪`, images greyscale JPEG
600 px), `items.jsonl` (n, when, kind, text, author, source, file, image_no), `articles/ books/ images/`
(same name twice gets "(2)", never overwritten). Both remade on every add. Tests: `test_shelf.py`
(seasons, exact txt, EPUB parts) + glean tests. Next: a way to get the season's EPUB onto cyby (plugin
doesn't sync the shelf yet).
Heading uses a plain hyphen (`winter 2026-27`), not an en dash.
**Stage 2 built (31 Dec 2026): `gleaner/backfill.py` 0.1.2** (trial reads titles from inside the files and prints every line as the master list will show it; names with no spaces get dashes/underscores turned into spaces), run once on fatline with the venv python
(`.venv/bin/python backfill.py` = trial, `--go` = write). Sources: Dropbox listing with `server_modified`
(app folder root = articles/PDFs/notes, sstacks/, readings/ → books, screensavers/ → images dated by the
Discord snowflake in the file name), `~/glean-index.txt` (gleans), Discord #listenings history over REST
only (`client.login`, no gateway, so the running bot isn't disturbed; parses gleaner's `🎵 **Album** by
Artist (…) →` / `, already in your library` replies). Only items before the shelf's first live item
(cutoff) are added; items carry `source: "backfill"`; refuses to run a second time. Titles/authors from
each EPUB (`epub_meta(publisher_fallback=True)` for articles: site name when no author, like live).
Tested on a made-up Dropbox (autumn + winter lists exact; second run refuses). Discord part untested live.
**0.1.2 (31 Dec 2026, from JC's trial on fatline: autumn 41 things, winter 10):** shelf `tidy_author()` for
books/articles ("Borges, Jorge Luis" -> "Jorge Luis Borges"; "A; B" -> "A, B") and `tidy_music()`
([Full Album], (Official Video), (Remastered …), uploader "(Genre - Country)", trailing "A1 track"),
applied at add time live and in the backfill trial. `--leave-out TEXT` (repeatable): JC leaves out his
RVNG licence agreement (a contract that went through #readings). Failed / paywalled items never reach the
shelf (only successful deliveries, live and backfill).
**Backfill DONE (31 Dec 2026):** JC ran `backfill.py --leave-out "MASTER LICENSE" --go` on fatline;
`~/shelf/autumn-2026/` (closed, the first finished batch) and `~/shelf/winter-2026-27/` are on the shelf.
backfill.py has done its job (refuses a second run). Next: season EPUBs onto cyby.
**Season EPUB = the catalogue (31 Dec 2026, gleaner 0.12.0, built in `shelf.py`; JC still to deploy and rebuild):**
JC found the first EPUB too flat and picked this from mock-ups. Title page (AUTUMN 2026 + "23 September - 21 December
2026"); LIST numbered in arrival order (pictures in a row share a line, "5-10 *images*", linked to the picture); IMAGES
at the back, two across, captioned with list numbers, **cropped** to 3:4 (JC's choice; white padding trimmed first);
INDEX of names A-Z by surname with their numbers (JC: keep; gleans not in it). EB Garamond embedded (`gleaner/fonts/`,
latin + latin-ext merged, OFL). Small repairs (`shown()`: stray "no" after a name, author repeated in a title, artist
split from video titles, so music reads Album - Artist) happen when lists are made; **items.jsonl is never changed**.
`.venv/bin/python shelf.py` remakes every season's lists. Known: a publication or band is indexed by its last word
("Media Lens" under L). **Checked in real KOReader:** the `koreader-linux-x86_64-v2026.07.1.tar.xz` release runs in the
claude.ai workspace under Xvfb with EMULATE_READER_W=758 / _H=1024 / _DPI=212 and `import` for screenshots: use it to
test EPUBs and maybe the plugin instead of trusting a browser render.
**Paused (JC, 31 Dec 2026):** he's living with the catalogue for a couple of days ("looks good so far"); don't change
the design meanwhile. **Then:** (1) JC wants the **NM Reality Log as a third section** of the catalogue, after LIST and
IMAGES (un-parks it, for later). Open: how its rows reach fatline (it's a shared New Models Google Sheet fatline can't
read; a CSV export dropped in Dropbox is the simple way), and whether to include everyone's lines or only JC's.
(2) sync season EPUBs to cyby (idea: gleaner copies them to a Dropbox `batches/` folder, plugin syncs it to
`documents/batches`).

Parked: saving Wikipedia pictures from cyby (KOReader plugin → #sleepy-screens or a folder;
on ice, 14 Nov 2026); iPod (Rockbox, SD mod, offline music shelf, listening notes); cyby highlights to a
reading-notes forum; weekly reading note; WIKISTACK daily cards on cyby; SSH to cyby (timed
out, unresolved); Winlink / amateur radio (JC wants a Foundation licence some day);
Calibre wireless to KOReader.
