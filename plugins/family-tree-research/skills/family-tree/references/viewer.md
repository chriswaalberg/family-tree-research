# Building and updating the viewer

The viewer (`viewer/index.html`) contains nothing about a specific family: everything comes from `data.json`. At the top: **Story** (step by step back in time, choosing father or mother each time), **▶ Insta** (the same story as full-screen cards that play by themselves), **Tree** (Dutch: Stamboom), **Map** and **List**, with the tree views **Family** (a tree with side branches, vertical or horizontal, with a switch ↑ Ancestors / ↓ Descendants; Descendants = a tree fanning out downwards from a founder: by default the oldest ancestor who carries the start person's surname (also when the name came through a mother) and only who carries that surname; "Descendants of …" on any person card picks someone else; branches fold open and shut; vertical or horizontal), **Fan** and **Cosmos**. **Map** ("Where they lived": the direct ancestors as dots on a paper map, coloured by grandparent line, each where they lived in the chosen year; a year slider with ▶, or step by generation; needs `--coords`). **List** (everyone in the tree, to search and sort by name, by when they were added or last changed; filter on ancestors or on people with their own story). The title reads "Family tree of {start person}"; click the name to start with someone else. Search, details per person with source and certainty, English/Dutch, works on phones. Full data format: `viewer/DATA-FORMAT.md`.

## 1. Building data.json

```
python3 -I scripts/make_viewer_data.py source/tree.ged data/data.json \
  --csv data/relations.csv --regions data/regions.json --stories data/stories.json --zeitgeist zeitgeist/zeitgeist.json \
  --start @I1@:Sanne --lang en
```

- Only the GEDCOM is required. Without `--csv` everything gets "not checked".
- Once the command has more than a few options, put them in a settings file (next section), so every rebuild and every tool uses the same ones.
- Several `--start` are allowed (e.g. the user and their children); the first one opens by default, the others are offered when the reader clicks the name in the title.
- `--lang en` or `--lang nl`: the user's language (default en). The Dutch options (`--taal`, `--titel`, `--verhalen`, `--tijdgeest`, `--regios`, `--media-map`) still work.
- The footer says when the tree was last updated: the moment of the build by default (date and time). `--updated YYYY-MM-DD` (or `YYYY-MM-DDTHH:MM`) sets another moment (e.g. the day of the last research, when you only rebuild the viewer), `--updated none` leaves it out.
- **Living people**: everything is shown, including dates and places. If the user wants that hidden for living people (e.g. for a viewer that's shared widely), use `--hide-living`.
- Check the output: number of people, "CSV: N relations read, 0 rows skipped". Rows skipped? Find out why (wrong id, relation doesn't exist in the GEDCOM).
- New places without a country: add them to `data/regions.json` (start from `examples/regions-basic.json`).
- **Stories**: `--stories data/stories.json` (optional). Check "Stories: N read".
- **Maps**: `--coords data/place-coords.json` (optional). Make or update that file first with `python3 -I scripts/geocode_places.py source/tree.ged data/place-coords.json --stories data/stories.json` (needs internet; about one place per second, places already in the file are skipped). Then go through the places it marks "CHECK" and "not found" with the user: fix them by hand in the file and set `"bron": "manual"` so they stay. Old spellings in stories (`Ahuys`) get their own entry. Check "Coordinates: N of M place(s)" and "Base map: … kB". The viewer then shows a map at every moment a place is new on the trail or someone moves 300 km or more, in Story and Cards, at that point in the story. Map cards count in the card budget (a well-travelled ancestor can go over 15: check `#kaartbudget`) but break a run of text cards.
- **Photos and documents**: add `--media-dir viewer/media`. The script copies all linked files (see `gedcom-tool.md`, "media") into `viewer/media/` and reports how many weren't found. It shrinks big photos itself if Pillow is available; otherwise shrink them first. Crop screenshots first: no browser or system chrome in the viewer (see SKILL.md, "Photos and documents"). A PNG without transparency becomes a JPG; the path in data.json changes with it, so remove the old `media/<name>.png` with `remove`.

### One settings file (`family-tree.json`, Dutch `stamboom.json`)

In the tree folder, next to `PROGRESS.md`. It holds everything the build needs, so the command is just `make_viewer_data.py --config family-tree.json`, or `make_viewer_data.py` with no arguments from that folder (it then finds `family-tree.json` or `stamboom.json` by itself and says so):

```json
{
  "gedcom": "source/tree.ged",
  "output": "data/data.json",
  "lang": "en", "title": "The Smith family tree", "family_name": "Smith",
  "csv": "data/relations.csv", "regions": "data/regions.json",
  "stories": "data/stories.json", "zeitgeist": "zeitgeist/zeitgeist.json",
  "coords": "data/place-coords.json", "media_dir": "viewer/media",
  "start": ["@I1@:Sanne", {"id": "@I2@", "label": "Tom"}]
}
```

- Paths are relative to the settings file's folder, so it works from any folder. Without `output`: `data.json` next to the settings file.
- Every option has a key, in English or Dutch: `gedcom`, `output`/`uit`, `lang`/`taal`, `title`/`titel`, `family_name`/`familienaam`, `start` (list; `"@I1@:Label"` or `{"id", "label"}`), `lineage_start`/`stamlijn_start`, `csv`, `regions`/`regios`, `stories`/`verhalen`, `zeitgeist`/`tijdgeest`, `coords`/`coordinaten`, `media_dir`/`media_map`, `media_base`/`media_basis`, `media_max`, `hide_living`/`levenden_verbergen`, `living_years`/`levend_grens`, `updated`/`bijgewerkt`. Keys starting with `_` are comments. An unknown key stops the script (typos don't go unnoticed).
- Options on the command line win over the file: `--config family-tree.json /tmp/test.json --lang nl` builds a Dutch test copy elsewhere (with a settings file, one loose `.json` argument is the output). A `--start` on the command line replaces the file's list.
- Any other tool that builds data.json (a script, a shortcut, a panel) should call `make_viewer_data.py --config <file>` too, so a new option only goes into the settings file.

## Stories (`data/stories.json`)

Key = GEDCOM id (`@I12@`) or full name. Value = a book (write every new story like this):

```json
{"@I12@": {"updated": "2026-12-24 14:35",
  "book": {"cover": {"file": "media/verhalen/x.jpg", "alt": "…"}, "subtitle": "baker in Leuven, 1950–2020", "hook": "…",
    "chapters": [{"title": "Forty francs a day", "where": "Leuven, 1968", "text": "…\n\n…",
      "images": [{"scan": "scans/1968 register.jpg", "paragraph": 1, "card": 2, "alt": "…", "caption": "…", "source": 1}],
      "sources": [{"title": "Register of bakers, 14 May 1968", "where": "City archive Leuven, inv. 12", "scan": "scans/1968 register.jpg", "mark": [0.05, 0.36, 0.9, 0.09], "url": "https://…"}]}]},
  "cards": "…\n\n…"}}
```

Every text may also be `{"en": …, "nl": …}`. The older form still works: a plain text, or `{"text": …, "sources": [["Marriage banns Amsterdam 1776", "https://…"]], "images": […]}`; the viewer cuts it into chapters by itself. The build names the longer ones ("Not a book yet"): offer to rewrite them.

- With an older `text` story: optional `"images": [{"bestand": "media/verhalen/x.jpg", "titel", "maker", "datering", "bijschrift", "bron": [title, url], "alinea": 2}]`: old prints or photos with the story, at most 2–4 per story and each tied to a paragraph (`alinea`) whose place and time it fits (only freely usable work; publish them as `media/verhalen/<name>`; see "Finding images (generously)" in SKILL.md). Dutch keys (`tekst`, `bronnen`, `beelden`) also work; the image fields are explained in DATA-FORMAT.md.
- Blank line = new paragraph; `**bold**`, `*italic*` and `[text](https://…)` work, in a chapter's `text` and in an older story.
- Optional `"cards": {"en": "…", "nl": "…"}` (Dutch: `kaarten`): the short version for the Cards view; blank line = new card. Card 1 is a hook without a year or age; then one moment per card, at most ~200 characters, year or age at the front, a nudge at the end where you can, no side matters, nothing invented. The same number of cards in every language. Each image then gets `"card": n` (Dutch: `kaart`; after which card, 1-based), also an image in a chapter. Without `cards` the Cards view uses the paragraphs of the chapters. Full rules in SKILL.md ("Stories").
- Optional `"journey_map": false` (Dutch: `verzamelkaart`): no journey map for this person (Story and Cards). By default three or more places in a row in one country abroad, at most 5 years apart, become one map (in Story and in Cards) with numbered pins and a list (place, year, what happened there).
- Card budget: open the viewer with `#kaartbudget` (or `#cardbudget`) at the end of the address for the exact number of cards per person and the longest run of text cards (aim: at most 15 and 3).
- `make_viewer_data.py` warns about cards: a different number per language, a card over 250 characters, a year or age on card 1, an image without `card` or with a card that doesn't exist, and a story without cards that has a paragraph over 350 characters ("consider writing cards").
- **A story as a book**: `"book": {"cover": …, "subtitle": …, "hook": …, "chapters": [{"title", "where", "text", "images", "sources"}]}` (Dutch: `boek`) next to `cards`, instead of `text`, `images` and `sources` (Cards then gets its images from the chapters). The Story view shows everybody as a booklet: a cover, short chapters and the records under each chapter. Without a written book the viewer makes it from what is known (one chapter when that is little) or cuts an older `text` into chapters, so nobody looks different, some just have more to read. A written book is better: its chapters have real titles, one episode each, and marked lines in the records. All fields: DATA-FORMAT.md ("A story as a book"); how to write one: SKILL.md ("Stories"); an example: Jozef Peeters in `examples/example-stories.json`. Let `sources` open your own scans (`scan`, with `mark` on the lines that matter); check every mark by looking at the page.
- Never address the reader as a descendant ("your line", "your surname"): write "this family tree", "the line". The template text already does this.
- An own story replaces the template text for that person. So write it complete (who, where, when, what happened), in the user's language, warm and concrete, and stick to what the sources say. Put uncertainty in the text ("the strongest candidate is…, it's not certain yet").
- A sibling with a story appears with the ancestor on the trail as "Remarkable relative". That way an uncle who died in a camp, or a distant uncle with a famous history, comes along in the user's story.
- The richest trail scores each step by what's known (dates, places, own story +8, sibling with a story +6), weighted by the certainty of the relation. So stories pull the trail towards them.

## Zeitgeist (`zeitgeist/zeitgeist.json`)

Per place: `leven` (daily life: paragraphs per period in `tekst`, plus a short card version for Cards in `kaarten`), `gebeurtenissen` (events: year, text, source) and `beelden` (images: file, from/to, year, title, artist, dating, caption, source); plus `algemeen.gebeurtenissen` for national events. Full format and rules in `viewer/DATA-FORMAT.md` (field names are Dutch, explained there). Put the images in `zeitgeist/media/tijdgeest/` and publish them as `media/tijdgeest/<name>`; size, cropping and the fields per image are in SKILL.md, "Finding images (generously)".

Writing rules: concrete and sensory (what did people see, do and fear), short, in the user's language, and only what the sources say. After a few chapters a reader should feel they know the village.

The template text (written by the viewer for people without an own story) also gives ages: exact ages from full dates, and for the World Wars "he lived through the Second World War from age 3 to 8" (Netherlands: 10 May 1940 – 5 May 1945).

## Mysteries (`data/mysteries.json`, Dutch `raadsels.json`)

The viewer's **Mysteries** page ("Raadsels") lists the biggest open questions of the research, written for the family, so relatives can see where the work is stuck and what they could bring: a family bible, a letter, an old photo, a story grandma told. The mode button appears only when the file has mysteries; `#mysteries` or `#raadsels` at the end of the address opens the page. Below the mysteries the viewer adds, by itself, where each line of the start person ends now and the weakest links.

Build it with `--mysteries data/mysteries.json` (settings key `"mysteries"`). Format, English or Dutch keys:

```json
{"mysteries": [
  {"title": "Who was Anna's father?", "people": ["@I5@"],
   "text": "What we know and what we don't, in plain words. A blank line starts a new paragraph.",
   "settle": "Which record would settle it, and where it probably is.",
   "help": "What the family could do: a question to ask, a paper or photo to look for.",
   "updated": "2026-12-19", "sources": [{"text": "Baptism book Göteborg 1925, p. 41", "url": "https://…"}]},
  {"title": "Was Griet Bakker Pieter's mother?", "status": "solved", "people": ["@I4@"],
   "text": "…", "outcome": "No: she was his stepmother (population register Den Helder 1950).", "updated": "2026-11-23"}
]}
```

Dutch keys: `raadsels`, `titel`, `personen`, `tekst`, `sleutel`, `hulp`, `status` (`opgelost`), `uitkomst`, `bijgewerkt`, `bronnen`. The order in the file is the order on the page: the biggest first.

**When and how to write them.** Once the research has a few real dead ends, offer the page. Pick at most 5 to 7 open mysteries that matter to the family (a missing great-grandparent, a family story the records don't confirm, two candidates that can't be told apart, a closed gap), not every gap: the viewer lists those by itself. Write each one like a short story for someone who isn't a genealogist: what is known, what is odd, what is missing, warm and concrete, in the user's language, and only what the sources say. `help` asks for something a relative can really do. After every round, update the file: a solved mystery gets `"status": "solved"` and an `outcome` that says what settled it (it folds away under "Solved", which is good news worth showing); a new dead end may become a new mystery. Never put secrets about living people in it (see research.md, "Privacy"): the page is meant to be shared.

### Live (people appearing while you research)

`make_viewer_data.py --live version.json` (settings key `"live"`) makes the viewer check `version.json` next to data.json and bring new people in as they arrive, with sparks, a note and a live bar while research goes on. It only helps where data.json is updated during research and a `version.json` is kept next to it (format in viewer/DATA-FORMAT.md, "Live"): the Workshop's own viewer does this by itself (`/viewer/`), a hosted site needs both uploaded after every confirmed find: `live.py version` makes version.json, and with `live-update.json` the Workshop runs the upload by itself (references/workshop.md, any host). Only people the running research added and that are not published yet are marked: after a full publish they are just part of the tree. The live bar has a **Follow live** button: the view then goes by itself to whoever is new or being researched (in Family it opens their branch), and pauses as soon as the reader scrolls or taps. A link with `?volg=1` (or `?follow=1`) opens the site with it on, handy to send someone who wants to watch along. Never for an artifact or the standalone file (they don't change while open).

## 2. Publishing

**With the Artifact tool** (tools `mcp__claude-artifacts__*`), the best route:

- First time: `publish_files` with two files: `index.html` (from `viewer/`) and `data.json`, title "<Family name> family tree" (or "Stamboom <familienaam>" in Dutch), icon `tree`. The files must be where your file tools work; if they're only on the user's computer, stage them first.
- Note the link and the slug in the progress file.
- Media: publish every file from `viewer/media/` as `media/<name>` (in the same `publish_files` call; max. 256 files and 20 MB per file). Send new or changed media later too; removed media with `remove`.
- In an artifact only **images** work (thumbnail + view large). The artifact viewer can't open or download links to PDFs and other files. So convert a PDF record to an image (e.g. with `pdftoppm -jpeg -r 150`) before linking it; in the standalone HTML file PDF links do work.
- After that: only republish `data.json`, with `slug` + `base_version` of the live version (get it with `get_artifact`). If you get a conflict (409): read the live version again and retry. Only republish index.html when the plugin has a newer viewer.
- The artifact is private. The user can share it themselves via the share button in Claude. Tell them.
- Link to one person's chapter in Story: add `#story/<id>` (or `#verhaal/<id>`) to the address, with the GEDCOM id without @ (e.g. `#story/I4`). The 🔗 button next to a name in Story copies it (in an artifact only the `#…` part, because the page can't see its own claude.ai address).

**No Artifact tool, but the desktop app**: build a standalone file and make a Cowork artifact from it:
```
python3 -I scripts/standalone_viewer.py viewer/index.html data/data.json family-tree.html --media viewer
```
(`--media viewer` bakes all images into the file: photos of people, images with stories and zeitgeist images. Leave it out if the file gets too big; then put the `media/` folder next to the HTML file.)
→ SendUserFile → `create_artifact` (later `update_artifact`).

**No artifacts at all**: hand over `family-tree.html` as a download (SendUserFile) and put it in the connected folder. The file works offline in any browser (only the fonts come from Google Fonts) and can be emailed.

## 3. Explaining it to the user (first time, short)

- Click a person for details: dates, places, source, how certain the relation is, and photos and documents if there are any.
- Lines: solid = certain, dashed = probable/possible, dotted = not checked yet, red = wrong, double gold = raised as their own child.
- Story: start at the start person and choose father or mother each time; the gold star marks the richest trail. When it gets uncertain, the story says so. "In the tree" (right in the route bar) shows that trail in the tree views: the rest of the tree fades, a bar above the tree leads back to the story or hides the line.
- ▶ Insta (nice for children): the same story as full-screen cards that play by themselves. Tap right/left for next/back, hold to pause, swipe up for the next generation.
- The name in the title ("Family tree of Sanne ▾") is the start person: click it to start the story, the cards and the tree with someone else. Under "Family tree" you switch between the tree views; the bar below the header holds the generations slider, the colour choice and the legend. The EN/NL switch changes the language (handy when sharing with family abroad).

## 4. Checking

After a big change (or the first time): look at the viewer yourself if you can (e.g. a Playwright screenshot of the standalone file, desktop and mobile) before sharing the link. Empty view or an error? Validate `data.json` (valid JSON, has `"versie": 3` (or 2) and `personen`?).
