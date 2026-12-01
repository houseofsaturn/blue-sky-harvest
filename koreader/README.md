# gleanings.koplugin

cyby's half of gleaner. It downloads new files from the `cyby` Dropbox app folder into
`documents/gleanings`, ebooks from `readings/` into `documents/readings`, Substack posts from `sstacks/` into `documents/sstacks`, and mirrors `screensavers/` into `/mnt/us/screensavers` for sleep screens.

- Syncs by itself when Wi-Fi connects or cyby wakes (Tools → Gleanings → Sync automatically).
- Downloads by Dropbox file id, so non-English filenames work, and remembers what it has
  delivered, so files you delete on cyby don't come back.
- Use **Tools → Gleanings → Sync now**, not KOReader's Cloud storage → Synchronize now
  (that one re-downloads deleted files).
- Tools → Gleanings → "Use #sleepy-screens images as sleep screen" switches KOReader's sleep
  screen to a random image from the folder.

**Install:** copy `gleanings.koplugin/` to `koreader/plugins/` on the Kindle and restart
KOReader. It uses the Dropbox server named `cyby` in KOReader's Cloud storage, which needs a
sync folder set (`/mnt/us/documents/gleanings`).

## glean (from cyby back to the glean-index)

- **Highlight menu → glean**: sends the selected passage. It stays underlined in the book.
- **Dictionary window → glean**: sends the looked-up word (look first; glean only if cyby can't answer).
  If the button doesn't show, turn it on in the dictionary's "Customize buttons".
- Gleans are queued in `koreader/settings/glean-index-queue.lua`, so they survive without Wi-Fi, and go
  up to Dropbox `glean-index/<id>.json` at the next sync (straight away if Wi-Fi is on). gleaner on
  fatline posts them to #glean-index and keeps `~/glean-index.txt`.
- Tools → Gleanings shows how many are waiting.
- Each glean: `{v, id, kind (passage|word), text, title, authors, file, folder, chapter, gleaned_at, device}`.
  gleaner finds the link back to an article from `file` (it made the EPUB).
- Tests (no Kindle needed): `pip install lupa`, then `python3 koreader/tests/test_glean.py`.
