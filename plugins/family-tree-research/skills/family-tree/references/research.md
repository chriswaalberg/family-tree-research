# Research: method and rules of evidence

## Order

1. Determine the **search frontier**: all direct ancestors without (confirmed) parents. Work from young to old; finish one generation before starting the next, unless the user wants to follow one line.
2. Per person, first set the focus on them in Claude Code (`live.py focus <GEDCOM id>`, see `workshop.md`), then search in this order of usefulness:
   - **Marriage record** of the person: almost always names both parents (Netherlands from 1811), plus age and birthplace.
   - **Birth record** or **baptism entry**: parents, date, place.
   - **Death record**: parents and partner (Netherlands from 1811), age.
   - Then: population registers and censuses, family cards, notarial deeds, church membership registers, memorial cards, family announcements in newspapers.
3. Before civil registration (Netherlands/Belgium before ~1811, other countries see sources.md) there are only church registers (in Dutch: DTB — *doop, trouw, begraven*: baptism, marriage, burial). Baptism registers name the parents, often only the father in full; marriage registers often name no parents. Combine: baptism of the child + marriage of the parents + baptism of the parents, and watch the naming patterns.
4. After every person, record what you found *and* what you didn't, in `data/worklog.md`.

## Rules of evidence

- **No new parent without a source.** Source = archive + kind of record + date + place + link (or inventory/record number). Give it as `source` in the round's step; `rebuild` puts it in the GEDCOM and the CSV. The viewer shows a person's own sources (GEDCOM `SOUR` on the person and their events) under their name, so a parent known only from a child's record gets that record too; `make_viewer_data.py` warns about direct ancestors without any source of their own.
- **Read the rejected register first.** Before adding a parent, look in `reports/rejected.md` (Dutch: `rapporten/afgewezen.md`). If the link is there, don't add it again, unless a new source refutes the reason (then say so with `despite`, see gedcom-tool.md).
- **A wrong link goes out.** Does a source contradict a parent in the tree? Remove the link with `drop_link` and a reason (and where it came from, e.g. "Ancestry export" or a hint from someone else's tree). Don't keep it with status `error`. The reason goes into the register, so the link doesn't come back in a later round.
- **Has the record a scan link? Read the scan first.** The index gives names; the hard link (age, partner, a parent as witness or giving consent) is often only on the scan. Read the whole record, not just the search snippet: machine-read text is messy (see sources.md).
- **The scan you read goes on the person.** A record you read on a scan is shown, not only cited: see "Source images" below.
- A found record only fits if at least two of these three match: name (including spelling variants), age/year (±3 years), place or region. Plus: the parents in the record must fit what's already known (e.g. the partner).
- **Look for a namesake before *certain*.** Villages were full of people with the same name and about the same age, often cousins named after the same grandparent. Before a link becomes *certain*, search the same place and the parishes around it for a second person of that name, born within about 5 years. Say what you found in the `note` ("the only Jan Bakker baptised in Ede between 1738 and 1748"). Found one? Then something must rule them out (a burial as a child, another partner, another trade); until then the link is at most *probable*.
- **Two candidates** that both fit? Don't choose. Note both in `reports/questions.md` and look for a record that settles it (marriage, death with partner's name, witnesses).
- Data from an imported GEDCOM is a hypothesis, not proof. Confirm it with a source before calling it *certain*.
- Don't take anything from other people's online trees as proof. They're only a lead: find the record behind it.

## Statuses (per parent-child relation)

Write the status in the user's language; both are accepted.

| status (en / nl) | when |
|---|---|
| `certain` / `zeker` | A record names this parent for this child **and** there is a hard link to the person in the tree: an age that fits, the right partner, or the parent as witness, godparent or giving consent at an event of the child. |
| `probable` / `waarschijnlijk` | Strong indications, but no hard link: e.g. a patronymic + a child named after the grandparent + the only candidate in the place, or a baptism with only the father's name + a matching marriage. |
| `possible` / `mogelijk` | Plausible candidate, but there are alternatives or too little data. |
| `unknown` / `onbekend` | Searched, nothing found yet. |
| `error` / `fout` | Only for a doubt you can't settle yet (two sources disagree): explain in questions.md. If a source clearly contradicts the relation, remove it with `drop_link` instead. |
| `not checked` / `niet gecheckt` | Not yet researched (default on import) or a living/recent person. |

**Every link gets a source and a reason.** Each certain, probable or possible link gets a `source` (record with link or location) **and** a `note`: one sentence in plain words saying why the status holds: which record, which place and year, who is named as parent, and what ties it to the person in the tree. For probable and possible, also say what is missing ("no baptism found yet", "the mother's name only from a burial"). The viewer shows it on every person card as "Why certain:" with the source below, so readers who aren't genealogists see the reasoning. Someone else's family tree (Geneanet, MyHeritage, a website) is a signpost to the records, never the only reason for *certain*. `make_viewer_data.py` warns about certain/probable/possible links without a source or with a reason under 25 characters.

**A parent no record will ever name.** Sometimes the search is over: the baptism names only the mother and the space for the father is blank, a foundling, a father the records hide on purpose. Don't leave that as an open gap that every round searches again: close it with a `no_parent` step (gedcom-tool.md) with the record as `source` and a `reason` in plain words ("The baptism in Ede, 1764, names only the mother; the space for the father is blank"). Only close it after the brick-wall steps below, and when the records around it were read too: a later marriage or a recognition can still name a father. If one turns up later, adding the parent opens the gap again.

**A real doubt doesn't go into the tree.** If even `possible` would be a guess, leave the link out and describe it in the work log or round report (what fits, what doesn't, which record would settle it).

**The user's own knowledge** of recent relations ("John really was my father") is a valid source: status `certain`, source "<name> (own knowledge, confirmed <date>)". At the first viewer, ask whether the user wants to confirm their own parents and grandparents this way.

**Kind of relation** (optional column `type`): `biological` (default), `raised` (raised as their own child), `adopted` or `foster` (Dutch: `biologisch`, `aangenomen`, `adoptie`, `pleeg`). Status and type are independent: a father who raised the child can be *certain*.

`data/relations.csv` is made by `rebuild` from the rounds (`parents` and `status` steps); don't edit it by hand. Format (UTF-8, commas, quotes `"`; Dutch column names also work, see `viewer/DATA-FORMAT.md`; `rebuild` adds the names in `child_name`/`parent_name` for reading):

```
child_id,parent_id,status,source,note,type
@I12@,@I15@,certain,"Marriage record Leiden 1902, no. 112, https://www.openarchieven.nl/...","The marriage record (Leiden, 1902) names Jan de Wit, 54, carpenter, as the groom's father; same age and trade as in the 1880 census.",
@I20@,@I22@,certain,"Sanne (own knowledge, confirmed 2026-11-19)","Sanne confirmed it herself: not her biological father, but the dad who raised her.",raised
```

## Source images

A reader believes a link much sooner when they can see the old record itself. So every person you add or confirm gets an image of the record their link rests on, and for people born before 1900 this is a fixed step of every round, not an extra. The viewer shows it under "Photos and documents" on the person card and in Story and Cards.

0. **Focus first** (Claude Code with the Workshop): `live.py focus <GEDCOM id>` for the person, before you fetch, read, crop or link their record. This applies in every round and in every portion of a backfill, one person at a time, so the Workshop and the live viewer show who is being researched (see "Say who you are working on" in `workshop.md`).
1. **Always try.** Per person, the key record: the one in the link's `source` (baptism, marriage, burial, civil birth/marriage/death, population register, notarial deed, a newspaper announcement).
2. **Fetch it** by the first route that works (details per archive in `sources.md`, "Getting the scan"): `archives.py oa scans <archive:id> --out scans/` when `oa show` lists scans; `saa` and `transkribus page` for Amsterdam; `leiden … --scans` for Erfgoed Leiden; `delpher.py cut` for a newspaper; otherwise the archive's own scan viewer in a browser (the built-in one or Chrome); otherwise ask the user for a screenshot or photo.
3. **Read the whole scan yourself** (it often adds a witness, an age or an occupation the index lacks) and transcribe what matters in the work log.
4. **Crop to the entry** when the page holds many (a church book page with ten baptisms): the entry plus the page heading or folio number, with a little margin, at least ~1000 px wide so it stays readable on a phone (`scans.py crop`, or Pillow). A civil record that fills the page stays whole. Keep the full page in `scans/` too when you crop, but link only the crop.
5. **Name and link it.** File name `year – kind – place – who (archive, inventory, page).jpg` in `scans/`; one row per person in `data/media.csv` (type `scan`, a title saying what it is: "Marriage Leiden 1802: Jan Bakker and Maartje Hijg", and `added`). Link it to **everyone in the tree the record names**: a marriage record goes on the bride, the groom and their parents; a baptism on the child and the parents.
6. **No scan online?** That never stops the person going in. Write in the work log where you looked, and put a concrete request in `reports/questions.md` ("Gelders Archief, baptisms Ede 1764, Hendrik son of Gerrit: a screenshot of the entry"), so the user can fetch it in one go later.
7. **Not scanned at all, or only on request?** Then the archive itself can often help. Find out who holds the record (archive, collection, inventory number), where requests go (a form or an email address) and what it costs, and write the request for the user in the archive's own language: who you are looking for, which record, place and date, the inventory number, and a request for a scan or photo. Put it in your last message and in `reports/questions.md`. The user sends it; you never send it yourself. Small archives, parishes and town halls often answer within a few weeks.

In the round report, say how many people got a source image and how many are still without one; `make_viewer_data.py` prints the count of direct ancestors born before 1900 with a source but no image, youngest first. Filling those in afterwards works the same way, generation by generation from young to old, starting with the archives that give scans by script.

## Plausibility checks (do them for every new person)

- Mother between 14 and 50 at the child's birth; father between 16 and 75.
- Child not born after the mother's death, or more than 10 months after the father's death.
- Not married before age 14; nobody older than ~105.
- Same person twice? (Pedigree collapse can be real: cousin marriages. Then one person, two routes.)

## Names

- Spelling variants are normal (Waalberg/Walberg/Wahlberg; Jansen/Janssen/Janse; Smith/Smyth). Search with variants and wildcards.
- The same person appears under translated first names: Catholic registers write Latin (Joannes = Jan, Wilhelmus = Willem, Maria Elisabetha), and in border regions or after a change of rule the same name is written in another language (Jan, Johann, Jean). Search under each form.
- Patronymics (in the Netherlands until ~1811, longer in Friesland and Scandinavia): "Jan Pietersz" = Jan, son of Pieter. A surname can change every generation. In Sweden and Norway: -son/-dotter, -sen/-datter.
- In Dutch and Belgian records women appear under their own birth name. In English-speaking records, look for both maiden and married name.
- Children were often named after grandparents (first son after the father's father, first daughter after the mother's mother): a useful hint, not proof.

## Working in rounds

A round = one generation (or ±10 people). The original GEDCOM in `source/` is never changed; every round is a block of its own, and the working version is rebuilt from the original plus all rounds every time. That way a mistake in an old round can be fixed in that round, and nothing gets lost.

1. Write what you found as one round file: `rounds/<number>-<short name>.json` (Dutch: `rondes/`), with a title, the date and a source per step (format and steps in gedcom-tool.md). New people, parents, events, occupations, notes, other names, wrong links out (`drop_link` with a reason), duplicates merged, place names made uniform ("Place, Province, Country"). The scans of the records you used go to `scans/` and `data/media.csv` at the same time (see "Source images").
2. Rebuild: `gedcom_tool.py rebuild <original> rounds source/tree.ged --csv data/relations.csv --rejected reports/rejected.md --media data/media.csv --lang <user language>`. It stops with the round and step if something doesn't fit; fix the round and run again. Look at what changed (a diff of `tree.ged`, or the list it prints): only what you meant?
3. Build the viewer data and publish (see viewer.md).
4. Add to `reports/new.md` (who, what, source) and regenerate the gaps (`gedcom_tool.py check`). If the tree has a Mysteries page (`data/mysteries.json`, see viewer.md), update it: mark what this round solved, add a new real dead end.
5. **Have another agent check the sources** (see "The independent check" below), fix what it finds, and only then start on new people.
6. Short report to the user in plain words: "This round I found 6 new ancestors. Your oldest known ancestor is now … (born c. 1742 in …). I got stuck at …; could you have a look there?" Follow the agreement from onboarding step 4 on how independently you continue. Say how the check went too: how many records were read again, what was wrong and is fixed, what couldn't be checked.

## The independent check

You read a record expecting to find an ancestor, so you find one. That's why someone else reads it again: **after every round, a different agent than the one that did the research checks the sources, before any new people are added.** Always, also for a small round, also at night when nobody is watching. After an overnight round: the whole night is checked before the next night starts.

1. **Send the checker.** Start the plugin's agent `family-tree-research:source-checker` (one agent; for more than about 300 parent links, split the rounds over two or three). Give it only: the rounds folder, `tree.ged`, the round numbers, the path of the `scripts/` folder, the report language. **Don't tell it what you found, or how sure you are.** If that agent type isn't in your list, start a general-purpose subagent and tell it to read and follow `agents/source-checker.md` in the plugin folder (two folders above this skill). No subagents at all (some apps)? Ask the user to start a new conversation in the same folder with "check the sources of rounds 12 to 15", and wait with new people until that is done; never check your own round and call it independent.
2. **What it does.** `check_sources.py records` lays every cited Open Archives record next to the round (does it exist, does the date agree, are the people in it). `check_sources.py sheet` picks parent links at random; the checker reads those records blind and only then sees what the round says. It looks for namesakes and reports mistakes, doubts and what it couldn't check. It changes nothing.
3. **You fix it.** Look at the evidence for each mistake in the record itself; the checker can be wrong too. A mistake goes out in the round where it was made, or with `drop_link` in a new round if others built on it; a doubt lowers the status. If it changes a parent, also look at everyone added above that person. Stories, captions and the round report that repeat the mistake change along. Rebuild.
4. **Write it down.** `check_sources.py done rounds --rounds 12-15 --by "source-checker" --read 24 --errors 2 --note "…"` keeps it in `rounds/checks.json`. `check_sources.py status rounds` says which rounds are still waiting or changed since their check; `rebuild` says so too. Never run `done` without a real check by another agent, not even to get rid of the message. A fix you make because of the check doesn't need a second check, unless it adds a new parent.

A sample is a sample: say "24 of 140 links read again, all right", never "everything is right".

## A big round (overnight round)

When the user lets you work on your own for a long time ("search as far as you can tonight"), work in waves:

1. **Frontier.** List all ancestor couples without parents (the gaps from `gedcom_tool.py check`) and split them by region or archive into groups of ±30 couples.
2. **Helpers search in parallel.** Give each group to a research helper (a subagent), several at once. Helpers **only read**: they search the archives and write a report per couple in `reports/research-<date>/` (Dutch: `rapporten/onderzoek-<datum>/`), with every record and its link (and whether it has a scan: `oa show` says so), a proposed status with the reason, and also **what they did not find** and where they looked. They don't change the tree. In Claude Code with the Workshop open, each helper puts `FTR_WHO=<its short name>` in front of its commands, so it gets its own beam (see `workshop.md`). The same goes for **reading helpers** that don't search an archive but read downloaded scans (a parish book, 40 pages): they cut each page with `scripts/scans.py strips <image> --person <id> --task "<book>" --done <n> --total <pages>` and read the strips, so the Workshop shows what they read and how far they are. A plugin hook gives every helper its name and these instructions by itself (from the Agent call's short description), but brief them anyway: the hook can't know who the scans are about.
3. **Check every find yourself.** The main session fetches the key record of every proposal (and its scan where there is one) and checks it against the rules above. Only then does it go into a round file. Downgrade a status when the hard link is missing; leave doubts out. This is your own reading; it doesn't replace the independent check.
4. **The independent check, per wave.** Rebuild, and let another agent check this wave's rounds (above) before you build on them. A helper that searched never checks its own finds.
5. **Next wave.** Repeat from step 1 for the parents just found, until no wave finds anything or the time is up.
6. **Summary report.** One report for the user: the count at the start and at the end (people, direct ancestors, oldest ancestor), the best finds, what was left out and why, how the independent check went (read again, wrong and fixed, not checkable), and a link to the helpers' full reports.

## Stuck on one person (a brick wall)

Searching wide stops working when a line ends at someone whose parents no record names. More searching of the same kind won't help; one person and a narrow question will. Do this when a gap has survived two rounds, or when the user asks about one ancestor.

1. **One person or one couple, one question.** Not "find the parents" but "which Jan Bakker married Maartje Hijg in Leiden in 1802: the one baptised in Katwijk in 1776 or the one from Rijnsburg?". A contradiction from `reports/questions.md` is often the best question to start with.
2. **Lay out what there is.** Every record of this person in the tree and the work log, in order of time, with what each says about age, birthplace, trade and religion. Where two records disagree, that is a lead.
3. **Read the work log first**, so you don't repeat a search that found nothing. Then look where nobody looked yet:
   - **The people around them.** Brothers and sisters (their marriage and death records name the same parents, sometimes more fully), witnesses and godparents (often an uncle, aunt or grandparent), the neighbours in a population register.
   - **Other kinds of records.** Notarial deeds (wills, estate divisions, marriage contracts), guardianship and orphan-chamber records, militia and army registers, tax and land registers, citizenship and church membership books, court records, newspapers.
   - **Other places.** The parishes around it, the place a record names as birthplace, and the archive of the state that ruled there at the time.
   - **Other spellings and forms of the name** (see "Names").
4. **With helpers:** give each helper one of these directions for this one person, not a group of people. The brief names the question, what is known, and what was already searched.
5. **Close it off.** Write the outcome in the work log, also when nothing came of it: what was searched, what it ruled out, and which record could still settle it (and where it is). If only a record that isn't online can settle it, write the request to the archive (see "Source images", step 7). If the records show that no parent will ever be named (the father's space left blank), close the gap with `no_parent` (see "A parent no record will ever name" above).
6. **DNA** can help where the paper ends, usually for the last 5 to 7 generations. Only bring it up if the user wants to: a test of the oldest living relative on that line reaches furthest back, and a Y-DNA test of a man in the direct male line follows the surname. It gives matches with distant relatives, not names of ancestors; the records still have to make the link.

## Asking the user for help

Make it concrete and small:

> I can't get into the Swedish archive ArkivDigital (you need a login there). Could you look in the **baptism register of Åhus, 1750–1755**, for a **Hans**, son of a **Hans**? A photo or screenshot of the page is enough; I'll read the old handwriting.

Also put the request in `reports/questions.md` so it doesn't get lost. Put the links and the exact request in your **last message** of the turn, in full: text written in between often reaches the user shortened, without the links.

**Scans the user sends** (usually in Downloads) always go the same way: take them from Downloads, rename them to `year – kind – place – who (archive, inventory, page).jpg` (e.g. `1752 – baptism – Åhus – Hans Hansson (Riksarkivet, C 2, p. 14).jpg`), crop away browser chrome and borders, and move them to `scans/`. Then read them and link them to the person (`data/media.csv`).

## Privacy

- Don't search archives for living people; when in doubt, assume living (born < 100 years ago without a death date).
- Recent records are usually not public (Netherlands: births < 100 years, marriages < 75 years, deaths < 50 years; other countries have similar rules): don't expect to find them.
- **Hard facts about people long dead may be told.** A conviction, a police report, forced labour, a child born before the wedding: put it in the tree and the story, factually and with the source, without asking first. Stay careful with living people and their parents' secrets: ask the user first.
