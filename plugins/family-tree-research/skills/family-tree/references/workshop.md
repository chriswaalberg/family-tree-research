# The Workshop: watch the tree grow while you research (Claude Code only)

The Workshop is a local page (`viewer/live.html`, served by `scripts/live.py`) that shows the start person's ancestors as a night sky and plays every change live. It opens in the **Cosmos**: every ancestor a star in a fixed place (father's side left, one orbit per generation), constellation lines from child to parent in the colour of their certainty, missing parents as hollow ghost stars; names up to the great-grandparents, a tap on any star shows who it is. A switch at the top shows the same as a **Fan** (slices with names, open questions as empty slices); every browser remembers its choice. In both: a scanner beam turns to the person being searched, new ancestors fly in from their source, a rejected link cracks, a link that became certain turns gold, open questions (`?`) breathe in the empty slots, and a log says in plain words what you are doing.

**Only in Claude Code**, where scripts run on the user's own computer. Never offer it in Cowork or claude.ai: the published viewer is an artifact and can't reach the user's computer. Don't mention it there at all.

## Open it at the start of research

In Claude Code, before the first research round of a session (or a check of an imported tree), open the Workshop without asking. It is part of the experience, like the first viewer.

Every tree has its own Workshop. Several can run at once (two family trees, or a test tree next to the real one), each on its own port; opening one that already runs reuses it. The Workshop belongs to the tree, not to one session: archiving or closing the session that started it doesn't stop it (only its small keeper process ends). It stops itself after 6 hours with no page open and nothing sent; `live.py stop` stops it at once.

**The Workshop is only open when the user can see it.** A running server is not enough: the desktop app's browser pane can be hidden, or no page has the Workshop open at all. The page tells `live.py` whether it is in view, and `/ping` answers with `viewers` (pages that have it open) and `visible`. `python3 -I <skill>/scripts/live.py status` says it in one line (exit 0 only when in view). There are three states, and the hooks, `note`, `focus` and `progress` name them:

| State | `/ping` | What to do |
|---|---|---|
| not running | no answer | the four steps below |
| running, not in view | `"visible": false` (`"viewers": 0`: no page has it; more: the page is hidden) | load and call `mcp__ccd_view__show_pane` with pane `"preview"` now (with no page: `preview_start` first), then check `/ping` again |
| in view | `"visible": true` | tell it what you do |

If the user goes to another session before the Workshop is shown, `show_pane` can't show it (it says the session isn't open in any window): say in the chat that the Workshop is ready in this session's side panel, and check again on the next request.

Never tell the user the Workshop is open, or act as if it is, while `/ping` says `"visible": false`.

**The Claude desktop app (a browser pane is available, tools named like `preview_start`)**, every time, in this order:

1. From the tree's folder: `python3 -I <skill>/scripts/live.py launch --config family-tree.json`. It writes the `workshop` entry in that folder's `.claude/launch.json` with the live.py of the current plugin version (a plugin update moves the path) and this tree's own port (its running Workshop's port, else a free one). Other entries stay. Never write that entry by hand. It prints the next steps; follow all of them.
2. `preview_start` with `name: "workshop"`.
3. Show the side panel: `show_pane` with `pane: "preview"`. It is a deferred tool (`mcp__ccd_view__show_pane`): load it with ToolSearch (`select:mcp__ccd_view__show_pane`) and call it. Never skip this step: after `preview_start` the pane is often hidden, and then the user sees nothing.
4. Check: `python3 -I <skill>/scripts/live.py status --wait 10` must say `visible` (or `curl -s http://127.0.0.1:<port>/ping`: this tree's data.json **and** `"visible": true`). Still `false`? The pane is hidden or another tab is in front: call `show_pane` again, or `tabs_select` the Workshop tab, and check again. If `show_pane` says the session isn't open in any window, the user isn't looking at this session: say in the chat that the Workshop is ready in the side panel. Also check the tab "Werkplaats · <start person>" / "Workshop · <start person>" (`tabs_context`) and close tabs of another tree's Workshop in the pane (`tabs_close`). Only then tell the user it's there.

How the page knows: it reports on every visibility change, on every resize and every 3 seconds while in view. In view means: `document.visibilityState` is "visible", the page has a size, **and** it paints at screen speed. Both checks are needed, measured in the desktop app: with the session on screen and the pane closed, the page still says "visible" and keeps its size, but paints at ~30 frames a second instead of the screen's 60–120; with the session not on screen it paints fast but is 0 × 0. Whether a page is open at all comes from its event stream, not from its timers: a hidden pane runs as a background page with slow timers, so "hidden" never turns into "closed", and a closed page is gone at once (or within about 20 seconds when it closes without saying so). After `show_pane` it takes a few seconds: `live.py status --wait 10` waits for the page's own report (exit 0 = in view) instead of guessing. `/ping` lists every page under `pages` (in view, size, frame rate, seconds since its last report) for when something looks wrong.

**The terminal (no browser pane)**: from the tree's folder, start `python3 -I <skill>/scripts/live.py serve --config family-tree.json` as a background task and give the user the address it prints. If this tree's Workshop already runs, it prints that address and reuses it.

`--config` reads the same settings file as `make_viewer_data.py` (`--data data/data.json` also works). data.json must exist: build the first viewer before you open the Workshop.

**Run the scripts from the tree's folder.** Events go only to the Workshop of the tree you are in: the one whose folder holds the current folder (for `rebuild` and `check`: the file they write or read). From elsewhere nothing arrives (never in another tree's Workshop); `note`/`progress` take `--tree <folder>`, other scripts `FTR_TREE=<folder>` in front.

Say in one sentence what it is: "Next to our conversation you can now watch your tree grow while I search."

**Open it before the first step, preparation included.** Reading the gap report, choosing the next round, checking an import, planning helpers: that is work on the tree too, and the user wants to see it. So the Workshop opens before any of it, not when the first archive search starts.

**Then say at once what you are doing.** As soon as it is open, send a note with where the session stands and what comes next ("Reading last night's report: 12 open questions in Katwijk; next the parents of Jan Plokker"). If you already did something before it was open, say that too. From then on, every step gets a `focus`, `note` or `progress`; a Workshop that stays silent while you work looks broken.

**A tree folder reminds you.** The plugin has a hook: in a folder with `family-tree.json`/`stamboom.json` every session starts with the instruction to load this skill and open the Workshop (also when the project's own CLAUDE.md already explains the research), and every request gets one line with the Workshop's state, asked of the Workshop itself: not running, running but nobody sees it, or in view. `archives.py`, `delpher.py` and `gedcom_tool.py` say it on stderr when they run in a tree's folder while the user can't see the Workshop (not running: at most every 10 minutes; not in view: every 5), and `note`, `focus` and `progress` say it every time. Act on it at once: open or show the Workshop, then check `/ping`.

**Search through the skill's scripts.** `archives.py` and `delpher.py` report to the Workshop by themselves. A search script of the project's own stays silent there: use the skill's scripts, or let the own script call `live.emit` (see "Tell what you do" below).

## What reports by itself

While a Workshop runs, these send what they do without anything extra:

- `archives.py` (every search, record and scan download; the number of hits for Open Archives) and `delpher.py` (search, text, clipping);
- `gedcom_tool.py check` (the scanner sweeps the whole fan, every person gets a ✓, then each "worth a look" lights up amber on that person) and `rebuild` (round processed, plus every **new** step of the last round that data.json can't show: notes, also "searched, nothing found", events such as a baptism or burial, removed events, other names, place names; steps it has shown before are not repeated);
- **every new data.json**: the page compares it with the previous one and animates the difference (new people, links added or removed, certainty changed, a source or reason added to a link, names, dates, occupations, new or updated stories, photos, life and times per place). Many changes at once (a round of 200 reasons) become one line and light up together. A bar under the counters shows how many links are certain, probable, possible and not checked, so verification shows as progress too. This is the heart of it: what you see is always the real tree.

When no Workshop runs, all of this does nothing (one quick file check).

## Make it live: rebuild per find

The fan only moves when data.json changes. With the Workshop open, don't wait for the end of a round: as soon as a find is confirmed (you read the record yourself), add its steps to the round file, run `rebuild` and `make_viewer_data.py --config family-tree.json`. Both take a second. The round file grows during the round; that's fine, `rebuild` replays it.

## Say who you are working on: `focus`

The user reads names in the chat ("Now Jan de Vries: first I check who Griet Bakker is"); the Workshop should show the same. **Every time you turn to a person**, before you search for them:

```
python3 -I scripts/live.py focus "Jan de Vries" "his marriage around 1946"
```

A GEDCOM id (`I87`) is surest; a name works too. It puts a ring and the name at that person's star (in the helper's colour, one per helper) and a line "Working on" above the log; it stays until your next focus or two minutes. Someone without a star of their own (a wife, a brother, a child who is not an ancestor) shows at their nearest relative in the fan, with the relation: "Griet Bakker · wife of Jan de Vries".

This is a fixed step, also in batch work: a backfill of source images, a pass over old links, a series of rebuilds. Work through people one at a time and set the focus on each (by GEDCOM id) before you fetch, read, crop or link anything for them. The live viewer and the live website use the same focus: they put a pulsing ring and "Being researched" on that person, so readers can watch along. Without it they show nobody. Fetching by record id (`archives.py oa scans <archive:id>`, `saa <uuid>`, `transkribus page`) says nothing about who the record is for, so those steps need the focus most.

Searches with a name (`archives.py`, `delpher.py`, `note --person`, `progress --person`) do this by themselves. Names are recognised the way genealogists search them: spelling variants (Marritje = Maritje = Marretje, IJ = Y, double letters), a surname with a first name, two given names or a patronymic ("Grietje Jans"), or a surname that only one person in the fan has; years in the search pick between namesakes. A name nobody in the tree has (yet) just shows in the log.

## Tell what you do: `note` and `progress`

For work the scripts don't see (reading a web page, a screenshot from the user, thinking about a candidate), one line:

```
python3 -I scripts/live.py note "Reading the baptism register of Leiden, 1802" --kind read --person I87
python3 -I scripts/live.py note "Is this Jan your great-grandfather? See the question in the chat" --kind ask --person I87
```

Kinds: `note` (default), `read`, `found`, `nothing` (searched and found nothing: say where and which years, e.g. "Burial registers Göteborg 1760-1777 read in full: no Lindqvist"; the person's slot greys out briefly; a negative result is research too), `ask` (a red callout on that person: use it when you ask the user something). `--person` is a GEDCOM id or a name; the beam turns there. Without `--person` (and without a name the Workshop knows in the text) the beam stays on the last person you worked on for 15 minutes; name the person whenever you turn to someone else. Write the text in the user's language. Don't narrate every step: one line per real step is enough.

**A long script of your own** (checking 123 families, harvesting an index) shows a progress bar with time left. Send the progress every step, with the person or family being checked:

```
python3 -I scripts/live.py progress "side branches" 42 123 --person I87 --text "family Bakker-Smit"
```

From inside a Python script, load `emit` once instead of starting a process per step:

```python
import importlib.util
spec = importlib.util.spec_from_file_location("ftr_live", "<skill>/scripts/live.py")
live = importlib.util.module_from_spec(spec); spec.loader.exec_module(live)
live.emit("progress", task="side branches", done=42, total=123, person="I87")
```

Only the start and the end of a task go into the log; the bar follows every step. A task that ends early (the baptism was on page 2) is closed with `progress "<task>" --stop`; a bar without that last step turns grey by itself ("stopped at 2 / 5") after 30 minutes without a new step, or at once when the helper that sent it ends, and leaves the list later or when a new session starts (the times are `TASK_*` in `live.py`). Reading scans page by page (a burial register, a parish book, alone or with reading helpers) is such a task too: `progress "Göteborg burials 1752-1767" 23 50 --person <whose parents you look for>`.

## Helpers (subagents)

Give every research helper a short name and let it put `FTR_WHO=<name>` in front of its commands (`FTR_WHO=Noord-Holland python3 -I scripts/archives.py oa search …`). Each name gets its own coloured beam in the fan, labelled with that name, so five helpers are five beams searching at once. Put this in the helper's brief, also for helpers that only read scans:

```
Your name in the Workshop is <reader-1>. Put FTR_WHO='<reader-1>' FTR_TREE='<tree folder>' in front of every command.
Per scan: python3 -I <skill>/scripts/scans.py strips <image> --person <id> --task "<book>" --done <n> --total <pages>,
then read the strips (scans.py crop <image> x,y for one spot at true size).
A find or a dead end: python3 -I <skill>/scripts/live.py note "<one line>" --kind found|nothing --person <id>.
```

You don't have to remember it: while the Workshop runs, a plugin hook does it for every helper. It names the helper after the Agent call's short description (`description`), shows it in the Workshop at once ("Joins the work"), gives it these instructions with the full paths, and puts `FTR_WHO`/`FTR_TREE` in front of any of the skill's scripts the helper runs without them. A brief that already sets `FTR_WHO` keeps its own name. So give helpers a description that reads well as a name ("Karlshamn 1790s", "reader Åhus").

## The viewer next to it, live

`http://127.0.0.1:<port>/viewer/` is the normal viewer with live switched on: every new data.json comes in while it is open (new people spring in with sparks, a note says who), the live bar names who you `focus` on, and people added this session are marked "just found". With **Follow live** on in the bar (or `/viewer/?follow=1`) the view goes to every newcomer and to each new `focus` by itself. Handy to show the user the tree itself growing, not only the night sky. Rebuild per find, as above.

## A live website: `live-update.json`

A tree whose website is live (see viewer.md, "Live") can let the Workshop update it by itself. The website only needs two files next to the viewer: `data.json` and `version.json`. The plugin makes both; how they get online is the tree's own business (a folder a web server serves, a `git push` to GitHub Pages, an upload to a hosting service). Put `live-update.json` next to the settings file, with the tree's own commands:

```json
{"data": "python3 -I <skill>/scripts/make_viewer_data.py --config family-tree.json --live version.json && python3 -I <skill>/scripts/live.py version --site web --out data/version.json && cp data/data.json data/version.json /var/www/family/",
 "focus": "python3 -I <skill>/scripts/live.py version --site web --keep-n --out data/version.json && cp data/version.json /var/www/family/"}
```

(GitHub Pages: replace the `cp` by copying both files into the site's repository and `git commit … && git push`.)

- `data` runs a few seconds after data.json changed **and the tree really changed** (people, links, certainty, names, dates: a rebuild after a plugin update doesn't count); `focus` after every `live.py focus`. One run at a time; a burst of changes is one run; what the command itself rebuilds doesn't count. The log shows "Live site: Site updated (12 s)" or why it failed. The commands get `FTR_TREE` and `FTR_LIVE` (data/focus).
- `live.py version` writes version.json: research activity, focus and the people found this session come from this tree's running Workshop (no Workshop: no live bar). Only real research counts as activity (focus, notes, searches, new round steps), not a rebuilt data.json; a focus counts for 10 minutes, so put a new one on whoever you turn to. `--keep-n` = only focus/session changed (viewers don't fetch data.json again). After a **full publish** (new viewer, photos) run `live.py version --site web --published data/data.json`: the session on the site ends and nobody stays "just found".
- Only confirmed finds belong in data.json: whatever is rebuilt goes online.

## Online: one Workshop for every thread (Cloudflare)

Research that runs without a local Workshop (Claude Code threads in the cloud), or several sessions at once, can report to one **online Workshop**: a small relay on the user's own Cloudflare account (`relay/worker.js`: one Worker and one Durable Object). The page is the same `live.html`; online it gets its events over a WebSocket and shows the published site's tree with every thread's work laid on top, by GEDCOM id. Each thread gets its own beam (its branch name).

**How it fits together**
- The tree's settings file says where it is: `"workshop": "https://workshop.<name>.workers.dev"` (Dutch `"werkplaats"`). No keys there: the settings file is usually in git.
- Keys: `FTR_LIVE_KEY` (write: scripts send with it) and `FTR_LIVE_READ` (read: the page's address ends in `?k=<it>`), as environment variables, or on a computer in `~/.config/family-tree-research/relay.json`: `{"https://workshop.<name>.workers.dev": {"write": "...", "read": "..."}}`. `FTR_LIVE_URL` can stand in for the settings key.
- `emit()` (every script, `live.py note/focus/progress`) sends to the local Workshop when it runs **and** to the online one. Short timeouts; a script never fails on it (after one failure a process stops trying).
- After every build of the tree's own data.json (the settings file's `output`), `make_viewer_data.py` sends the thread's **layer**: the people it added, changed or removed compared with data.json on the main branch where its branch began (`git merge-base`), so a layer never undoes another thread's work, plus a `data` event with what changed since the last build (the Changes tab). Once the thread's work is published, its layer adds nothing new; a layer nobody updates for 7 days is dropped.
- Thread name: `FTR_THREAD`, else the git branch, else this computer's name (sessions on one computer share the tree's folder and so one layer). Events without `FTR_WHO` get the branch name (without `claude/`) as their beam.

**Opening it.** In a session on a computer with the read key, the plugin's hook says to open the online page in the browser pane (`preview_start` with its `url`, then `show_pane`); the first time, the pane asks the user to allow the relay's address: tell them to allow it. `live.py status` asks the relay whether a page shows it. If the tree has a `live-update.json`, also start the local Workshop in the background (`live.py serve --config …`, no preview): it runs those commands. A cloud thread opens nothing: the user watches in their own browser; nothing nags about it there.

**Setting it up (once, by the user, with their Cloudflare login):**
```
cd <skill>/relay
npx wrangler@4 deploy --var SITE:https://<your-site>.workers.dev
npx wrangler@4 secret put WRITE_KEY        # a long random key (python3 -c 'import secrets;print(secrets.token_urlsafe(24))')
npx wrangler@4 secret put READ_KEY         # another one
```
`SITE` is the published live site whose `data.json`, `version.json` and media the page shows. The relay serves `noindex` and refuses everything without a key.

**On the live site too.** When the site keeps its data.json in an R2 bucket (a live site, `make_viewer_data.py --live`), give the relay that bucket as binding `DATA` (the commented block in `relay/wrangler.toml`; the bucket name is the user's own, so keep a copy of that file with the block on outside the plugin folder, `main` pointing at the plugin's `worker.js`, and always deploy with `--config <that copy>`: a deploy without the block removes the binding). After every layer and every focus it then writes `workshop/layers.json` and `workshop/version.json` into the bucket, beside the sites' folders. The site's Worker serves them at `/workshop/…` (one line: every `/workshop/*.json` from R2 key `workshop/…`), and `make_viewer_data.py --live` adds `"werkplaats": "workshop/"` to data.json for a tree with an online Workshop. Every open viewer then shows the threads' new people as "just found" within a check (`elke` seconds) and names each thread's focus in the live bar, with no new data.json and no deploy. The computer's own publishing (`live.py version`, data.json in R2) goes on as before: the viewer lays the layers on whatever data.json is there, and a layer whose work got published adds nothing. The relay never merges the tree itself (a Worker has too little CPU time for a big data.json). A branch that is thrown away: `curl -X DELETE -H "Authorization: Bearer $FTR_LIVE_KEY" <relay>/layer/<branch, URL-encoded>`.

**Differences with the local Workshop.** The replay plays the session's events on the tree as it is now (no stored tree versions). There is no phone button: the address itself works on a phone. Every number is in `C` at the top of `relay/worker.js`; its event logic is the same as `Hub` in `live.py` (bars that turn grey, round steps once, the Changes list): change both.

## On a phone

Always available: the Workshop also listens on the Wi-Fi. The user taps the **phone button** at the top of the Workshop on the computer; it shows a QR code to point the phone's camera at (no typing; the address is worked out on every tap, so it follows the laptop to another network). Mention it once when you open the Workshop: "Tap the phone button to watch on your phone." The first time, macOS may ask whether Python may accept incoming connections: the user clicks Allow, or the phone can't connect. `--local` (on `launch` or `serve`) keeps it to this computer, only when the user asks for that.

The address carries a secret key, because the Workshop is reachable for everyone on that network (an office, a train, a café). Without the key nobody else sees anything, and only this computer can send events. The key is fixed per tree (kept in `~/.config/family-tree-research/workshop-keys.json`, never in the tree's folder) and the phone remembers it for 30 days, so it is needed once: after that a bookmark works, also after a restart. The QR code needs the internet once (a small library from cdnjs); without it the dialog shows the address to type.

## In the page

- At the top: the start person (tap to choose another), one line of counts (people, links, open questions, sources) and a thin certainty bar. Everything else is behind the menu (☰): Cosmos | Fan, EN | NL (shared with the viewer), replay this session, on your phone (QR code), choose the start person, the viewer.
- Under the sky (on a wide screen: the right column) four tabs, each remembered per browser:
  - **Workers**: one row per agent (Claude and every helper with `FTR_WHO`), in its own colour: who it is on (with the relation for someone outside the fan, or "outside the fan"), and its last step. Rows keep their place (Claude first, helpers in the order they first showed up). A row greys out after three quiet minutes.
  - **Log**: everything in order, each line with the colour and name of its worker; archive ids show as "2 records · Het Utrechts Archief". A dot on the tab means something new.
  - **Changes**: only what really changed in the tree this session, grouped per update with the time: people added or removed, parent links added or removed, certainty, a source or reason, the kind of link (raised/adopted), names, dates, stories, photos, occupations, and the round steps data.json can't show (events, notes, other names). A summary on top; many of one kind (a round of 200 reasons) fold into one line to open. Scrolling through it lights up the people concerned in the sky (their own star, else their nearest relative); a tap on a line points to that person. The full-screen button shows the list alone, for reading back at the end of a session. The server keeps the list, so a reopened page or a phone sees all of it. Point the user to it after a round.
  - **Outside the fan**: people added who aren't ancestors of the start person, newest first, with a count on the tab; a rejected link shows crossed out.
- The beams: one per worker, labelled with its name, in the same colour as its row. A beam points at the person its worker is on and stays there; it only turns a full circle for a check of the whole tree (`check`). A step without a known person leaves it where it is. It fades when its worker has been quiet for three minutes, together with its ring and row.
- Cosmos and Fan show as many generations as the start person's tree has, plus one orbit/ring of open questions; they grow one when you get a generation further.
- The replay plays the whole session again, from the tree as it was when this Workshop started, with pause, 1×/2×/4× and "Back to live". Point the user to it after a long or overnight round.
