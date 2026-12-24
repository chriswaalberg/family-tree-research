# Sources: where to look for what?

## How to reach the archives

You usually have more than one way onto the internet. If one route doesn't work, **don't stop: try the next one yourself**, without waiting for the user to suggest it. A route can fail because a tool is missing or switched off (for example the Chrome extension disabled by the user's organisation, or no browser at all), not because the archive refuses you. Try them in this order:

1. **Fetch/search tools** (WebFetch, WebSearch, or whatever fetch tool you have). They don't need Chrome. Good for record pages, the Open Archives API and Wikipedia.
2. **A shell, if you have one** (Cowork's sandbox, Claude Code's terminal): use `scripts/archives.py` for the archives it knows (see "Searching archives with `scripts/archives.py`" below), or call public APIs directly, e.g. `curl -s "https://api.openarchieven.nl/1.1/records/search.json?name=..."` or Python `urllib`. Its network can be different from the fetch tools', so a site that failed in one may work in the other. A cloud sandbox often only reaches domains on an allowed list; a blocked domain there says nothing about the archive itself.
3. **A browser**: the Chrome extension (Claude in Chrome), or the **browser built into the Claude desktop app** if you have one. The built-in browser runs on the user's own computer, separate from their Chrome, so it often works when Chrome is blocked by their organisation or a site is blocked from the cloud. It only works while the desktop app is open. Use a browser for sites that only work with JavaScript and for scan viewers (e.g. Riksarkivet).
4. **The user**: tell them exactly what to look up (archive, place, period, name) and ask for a screenshot or photo (see research.md).

**A blocked API is not a blocked site.** If an organisation's data API or one URL fails, that says nothing about its normal website. Before you conclude that a source is closed, open the **website itself** in a browser (the built-in one or Chrome) and try its own search, object pages and images. Example: the Rijksmuseum's data API (`data.rijksmuseum.nl`) can be blocked while rijksmuseum.nl works fine in the built-in browser, including the images. The other way round happens too: a site that won't load may have an open API. Only call a source unreachable after trying both, and say which ones you tried.

Tell the user in one short sentence which route you're switching to ("Chrome isn't available here, so I'll fetch the archive directly"). In the progress file, note per site which route works (e.g. "Open Archives: API via fetch works; Chrome blocked by organisation"; "Rijksmuseum: data API blocked, website in built-in browser works"), so a next session starts with the route that works.

Using another tool is fine. Getting around a site's own barrier is not: if a site asks for a **login, a payment or a captcha**, or clearly refuses automated access, don't try to get in another way. Ask the user.

**Sites with a login** (Ancestry, MyHeritage, ArkivDigital): if the user has an account, they can sign in themselves, once, in Chrome or in the built-in browser. The built-in browser keeps its own profile, so they stay signed in there. Never type their password yourself. Without an account: ask for a screenshot.

## Netherlands

| source | what | how |
|---|---|---|
| **Open Archieven** (openarchieven.nl, "Open Archives") | Millions of records from dozens of archives: civil registration (BS) births/marriages/deaths, church registers (DTB), population registers, notarial deeds | Free API: `scripts/archives.py oa`, see below. First choice. |
| **Stadsarchief Amsterdam** (Amsterdam City Archives) | 36 open indexes (CC0) with scans: civil records, population registers, family cards, passport applications and police reports 1940–45, militia registers, notarial deeds, banns before 1811 | `scripts/archives.py saa` and `transkribus`, see below. |
| **SchiedamGEN** (sgen.schiedam.nl) | Schiedam, Kethel, Mathenesse, Nieuwland: births, marriages, deaths, divorces, recognitions | `scripts/archives.py schiedam`, see below. |
| **Erfgoed Leiden** (erfgoedleiden.nl) | Leiden region: archive descriptions, a person index of church records before 1811, scans (e.g. all Katwijk church books, archive 0440) | `scripts/archives.py leiden`, see below. |
| **WieWasWie** (wiewaswie.nl) | National index of civil and church records | Website; search by name, role, place, period. |
| **Archieven.nl** | Search portal of many regional archives, often with scans | Website. May be blocked; then via the user. |
| **Delpher** (delpher.nl) | Newspapers (family announcements, adverts, auctions, news) | Search name + place or address; useful after 1850. Works without a key via SRU: `scripts/delpher.py`, see below. |
| **CBG** (cbg.nl) | Family announcements, personal record cards (died after 1938 and before 1994) | Record cards cost money: only mention them. |
| **Genealogie Online** | Other people's trees | Only as a lead, never as proof. |
| **FamilySearch** | Worldwide indexes and scans | Free account needed; often via the user. |

### Searching archives with `scripts/archives.py`

One script with a subcommand per source, so you don't need a browser for these archives. Python standard library only; it waits politely between requests and slows down when a site says "too many requests". Run it in the foreground (background tasks often have no network) and use `--help` on any subcommand. Dutch names work too (`oa zoek`, `toon`, `schiedam persoon`/`akte`, `transkribus pagina`, `--van`/`--tot`, `--uit`).

| source | what's in it | command | known gaps |
|---|---|---|---|
| **Open Archives** | Index of dozens of archives: civil records, church registers, population registers | `archives.py oa search "Jan Jansen" [--from 1820 --to 1850] [--place] [--type "BS Huwelijk"] [--archive saa]`; `oa show <archive:id>` (everyone with their role, the source); `oa scans <archive:id> --out scans/` | Amsterdam births after c. 1880 (use Transkribus); Schiedam births after 1916 and marriages after c. 1945 (use SchiedamGEN); Katwijk aan Zee baptisms before 1714 (use Erfgoed Leiden); Maassluis is missing. Schiedam records rarely give an occupation |
| **Scans via Open Archives** | Scans that the archive itself passes on to Open Archives. Tested: **The Hague** (`hga`: births, marriages, deaths, population register, notarial), **Rotterdam** (`srt`: part of the civil records, population register, passenger lists), **Utrecht** (`hua`: baptisms, marriages, burials, population register, notarial; often a PDF), Amsterdam (`saa`), Noord-Holland (`nha`), Brabant (`bhi`) | `oa scans <archive:id> --out scans/` fetches every scan of a record at full size. By hand: the links are in `show.json` (not always in the same field); `proxy.archieven.nl/thumb/` → `/download/`, memorix `640x480` → `1920x1080`; the proxy redirects, so follow redirects (`curl -L`). `oa search --scans` only lists records with scans | Utrecht: no scans of the civil records. Rotterdam: not every record has a scan link. Gelders Archief, Groene Hart and Erfgoed Leiden gave no scan links in a sample: the user opens those on the archive's site |
| **Stadsarchief Amsterdam, open data** | All 36 public indexes, with scans | Find the record via `oa search … --archive saa`, then `archives.py saa <uuid or archief.amsterdam/indexen/deeds/… link> --out scans/` (record + scans through the archive's own OAI-PMH service) | Records with restricted access are not there. No name search at the service itself: search via Open Archives |
| **Transkribus, Stadsarchief Amsterdam** | Machine-read full text + scan of Amsterdam civil records, also after 1880 | `archives.py transkribus search "Landtman Geel"` (all words on one page; two surnames find a couple), then `transkribus page <doc/page> --out scans/` (text file + scan) | Not complete: births from c. 1924, marriages after 1940 and deaths after c. 1963 not seen |
| **SchiedamGEN** | Schiedam records, also beyond Open Archives' years: c. 121,000 births, 100,000 marriages, 165,000 deaths | `archives.py schiedam search "Jan Groen"` (first name + surname: a surname alone finds nothing), `schiedam person <id>`, `schiedam deed <id>` | Only the first page of hits. Scans need a login: the user downloads them. Link to a record: `https://sgen.schiedam.nl/?type=CERT&id=<id>` |
| **Riksarkivet** (Sweden), open API | Indexed birth and marriage registers of Skåne, Blekinge and Halland (DDSS; e.g. Åhus births 1706–1894), with godparents, the father's occupation and home, volume and page; plus the archive catalogue | `archives.py riksarkivet --name Hans --place Åhus --from 1750 --to 1753`, or `--text "Åhus kyrkoarkiv"` for the catalogue. No key; [terms of use](https://sok.riksarkivet.se/en/data-api/api/anvandarvillkor-api); only data older than 110 years | No deaths (the death register is only on the search site). Karlshamn not indexed. Church-book scans of e.g. Åhus give 403 |
| **Erfgoed Leiden** | Archive descriptions, a person index (e.g. baptisms before 1811 with child, parents, witnesses) and scans (IIIF) | `archives.py leiden "Maartje Hijg" --scans 1 --out scans/`; `leiden "DTB Katwijk" --filter 0440` for the Katwijk church books | The person index lists names without dates per person: open the record and its scan |

**Read every scan in full yourself.** The machine-read text (Transkribus, OCR) is messy: names come out misspelled, lines in the wrong order, words missing. Use the search text only to find the record; then read the whole scan, all of it (a witness, an occupation or a note in the margin is easy to miss) and transcribe what matters in `data/worklog.md`.

### Getting the scan (source images)

Every person you add or confirm gets an image of their key record (see "Source images" in research.md). Where it comes from, quickest first:

1. **Open Archives** record: `archives.py oa show <archive:id>` says `scans: n`; then `oa scans <archive:id> --out scans/`. In a sample of a real tree (2026) scans came through for The Hague (`hga`), Rotterdam (`srt`, most records), Utrecht (`hua`, baptisms, marriages, burials, population registers), Amsterdam (`saa`), Noord-Holland (`nha`), Brabant (`bhi`), Den Bosch (`sha`), Drenthe (`raa`), West-Brabant (`wfa`), Zeeland (`zar`), Erfgoed Leiden (`elo`, IIIF), Schiedam (`sch`, SchiedamGEN scans) and a few smaller archives. Not for Gelders Archief (`gld`), Groene Hart (`ghn`), Waterland (`haw`) or Midden-Holland (`rzh`): open the record's page on the archive's own site in a browser, where the scan viewer usually shows it; otherwise ask the user.
2. **Amsterdam**: `archives.py saa <uuid> --out scans/` (any index), `transkribus page <doc/page> --out scans/` (civil records after 1880).
3. **Erfgoed Leiden**: `archives.py leiden "<name>" --scans 1 --out scans/`; a IIIF link (`…/iiif/3/<id>/full/max/0/default.jpg`) can be fetched as it is.
4. **Newspapers**: `delpher.py locate` + `cut` (see below).
5. **WieWasWie, FamilySearch, Matricula, Riksarkivet scans, SchiedamGEN** and other sites with a login or no script route: the record page in a browser if it shows the scan without a login, else the user (one list per archive in `reports/questions.md`).
6. A source that is only someone else's tree (Ancestry, Geneanet, Genealogie Online): first find the real record behind it; that record's scan is the image.

Big Open Archives harvests: one record at a time, in the foreground, the script already waits between requests.

**Closed for scripts** (the user looks these up, or use another route above): the Riksarkivet search site (captcha; births and marriages go via its open API), Matricula scans, FamilySearch, gedbas, the website of the Haags Gemeentearchief (its scans do come through Open Archives), scans of the Utrecht civil records, the SchiedamGEN scans. Don't try to get around a login or captcha.

### Open Archives API by hand

- Search: `https://api.openarchieven.nl/1.1/records/search.json?name=<name>&number_show=50&lang=en`
  - `name` may include a period: `Jan Jansen 1820-1850`.
  - **Two names joined with `&`** finds records in which both appear: `Hendrik Jansen %26 Geesje Smit` (URL-encode `&` as `%26`). Ideal for marriages and for someone's death record via the partner's name.
  - Filters: `eventplace`, `sourcetype` (e.g. `BS Huwelijk` = civil marriage, `BS Geboorte` = civil birth, `BS Overlijden` = civil death, `DTB Dopen` = church baptism), `relationtype`, `archive_code`, `country_code` (nl, be…), `start` (paging).
  - Per result: `personname`, `relationtype`, `eventtype`, `eventdate`, `eventplace`, `archive`, `url`.
- Opening a record: the `url` from the result (it lists everyone in the record with their roles: father, mother, bride, witness…). Use that URL as the source too.
- Max. 4 requests per second: take it easy, no tight loops.
- Coverage differs per region and period. Nothing found doesn't mean it doesn't exist. Then try WieWasWie and the regional archive.

### Delpher (newspapers) via SRU

Delpher's website can be awkward for a script, but the KB's SRU service answers directly, without a key. `scripts/delpher.py` wraps it (`search`, `text`, `locate`, `cut`; run it with `--help`). By hand:

- Search: `https://jsru.kb.nl/sru/sru?version=1.2&operation=searchRetrieve&x-collection=DDD_artikel&recordSchema=ddd&maximumRecords=20&query=<CQL>`, e.g. `"F. Jansen" AND Leiden`, `Jansen AND "Breestraat 12"`, plus `AND date within "1910-01-01 1920-12-31"`. Each record has the date, paper title, page and `ddd:metadataKey` (the article urn, e.g. `MMKB04:000139340:mpeg21:a0065`).
- Text of an article: `http://resolver.kb.nl/resolve?urn=<article urn>:ocr`. The article itself (to cite): `http://resolver.kb.nl/resolve?urn=<article urn>`.
- Page of an article: `ddd:pageurl` in the SRU record (query `metadataKey="<article urn>"`), else the page named most often on the article's Delpher page. Pages are `p` + 3 to 5 digits.
- Page scan (JPEG 2000): `…resolve?urn=<issue urn>:pNNN:image`; word positions (ALTO, pixels of that scan): `…:pNNN:alto`.
- Names, addresses and business names find a lot (adverts, auctions, anniversaries), much more than the civil records say about occupations and shops. OCR misspells: also try one word, or the surname with the street.

### Dutch timeline
- From 1811: civil registration (Burgerlijke Stand, BS). Marriage and death records name the parents.
- Public after: births 100 years, marriages 75 years, deaths 50 years.
- Before 1811: church registers (DTB) per denomination (Dutch Reformed, Roman Catholic, Lutheran, Mennonite…). Patronymics common until ~1811.
- Population registers (c. 1850–1920): whole households with birth dates and places. Gold for completing families.

## Researching abroad

Five rules that hold everywhere outside the Netherlands:

1. **Search where the records lie, under the state of that time.** Borders moved; archives stayed. Kraków was Austrian until 1918 (Galicia), Wrocław was German Breslau, Strasbourg was French, then German, then French again. Find out who ruled the place in the year you need, and look in that state's records as well as today's country's. A historical gazetteer gives the old name and the parish and registry office: Meyers Gazetteer (meyersgaz.org) for the German Empire of 1871–1918, the JewishGen Gazetteer for Central and Eastern Europe.
2. **One person, many name forms.** Records are written in the language of the clerk: Latin in Catholic registers (Joannes, Wilhelmus), German, Polish, Russian in Cyrillic (Russian Poland 1868–1917), Swedish. Search every form, and for Eastern European names search by sound (Daitch-Mokotoff, which Steve Morse's tools and JewishGen use) rather than by spelling.
3. **Follow the person across the border.** A soldier who fell abroad, a sailor, a seasonal worker or an emigrant left records in the other country too: a burial, a muster roll, an arrival list. Search there as well.
4. **Find the unit, not only the man.** Military indexes usually give the regiment or the captain. Newspapers, regiment histories and war records then say where that unit fought, which the man's own record never does.
5. **Not online is not lost.** Many church books, wills, guardianship and land records were never scanned. Write to the archive, parish or registry office in its own language (see research.md, "Source images", step 7).

Paid sites (Ancestry, MyHeritage, FindMyPast, Archion, Fold3, newspapers.com) only via the user's own account (see "Sites with a login" above). They often have sales around the holidays; say so when a month would settle a lot.

## Belgium
- **Search.arch.be** (State Archives): parish registers and civil registration, many with scans. Name search can be limited; browsing scans often goes via the user.
- Open Archives also has Belgian sources (`country_code=be`).
- Civil registration from 1796 (French period).

## Germany
- **Matricula** (data.matricula-online.eu): free scans of (mainly Catholic) church books, not searchable by name. Give the user the parish and period.
- **Archion**: Protestant church books, paid → via the user.
- **Arcinsys** (arcinsys.hessen.de, arcinsys.niedersachsen.de): the catalogues of the state archives of Hesse and Lower Saxony, some with scans: emigration files, court and land records, civil registers.
- **CompGen** (Verein für Computergenealogie, compgen.de): the casualty lists of the First World War (Verlustlisten, searchable by name and home town), online village family books (Online-Ortsfamilienbücher: whole parishes reconstructed family by family) and GEDBAS (other people's trees: only a lead).
- **Civil registration** began in 1874 in Prussia and in 1876 in the rest of the Empire; on the left bank of the Rhine already under French rule (1798). The records are at the registry office (Standesamt) or, once old enough, at the city or state archive: births after 110 years, marriages after 80, deaths after 30.
- FamilySearch has many German indexes.

## Poland
- **Geneteka** (geneteka.genealodzy.pl): the free name index of the Polish Genealogical Society, tens of millions of baptisms, marriages and deaths, searchable per parish or per province. A "SKAN" button opens the scan when there is one.
- **Skanoteka** (skanoteka.genealodzy.pl, formerly Metryki): the society's free scans of church and civil books, by village, not by name. It often has years Geneteka hasn't indexed yet: check both.
- **Szukaj w Archiwach** (szukajwarchiwach.gov.pl): scans of the Polish State Archives. Also GenBaza.
- **Three partitions, three kinds of records.** Russian Poland: civil-religious records from 1808, in Polish, from 1868 to 1917 in Russian. Prussian Poland (Posen, West Prussia, Silesia, Pomerania): German, with German civil registration from 1874. Austrian Galicia (Kraków, Rzeszów, Lviv): Latin church books; Galician records are also in Ukrainian and Austrian archives.

## Austria and the Czech lands
- **Matricula** also holds the church books of many Austrian dioceses (e.g. Vienna, Linz, St. Pölten).
- **Porta fontium** (portafontium.eu): church books and town records of western Bohemia and the Bavarian border region, free.
- The Czech regional archives each put their church books online for free, with their own viewer (searchable by parish, not by name).

## France

French records are kept per commune (town or village) and per département. There is no national name index of civil records, so the first question is always: **which commune?** Later records usually name the commune of birth.

| source | what | how |
|---|---|---|
| **Archives départementales** | Free scans of the parish registers (before 1792) and civil registers (from 1792), often also censuses, military registers and notarial records | One site per département, each with its own viewer. FranceArchives lists them all: [online civil records per département](https://francearchives.gouv.fr/article/38170). Some big cities have their own archive site, listed on the same page. Search by commune, kind of record and year; few have a name index. |
| **Decennial tables** (*tables décennales*) | Per commune and per ten years, from 1792: an alphabetical list of births, marriages and deaths with the date | Online next to the registers. **Always start here**: one page gives the exact date, then open the register at that date. |
| **INSEE deaths file** (*fichier des personnes décédées*) | Deaths registered since 1970: names, sex, date and place of birth, date and place of death, record number | Free search at [deces.matchid.io](https://deces.matchid.io), with an [open API](https://deces.matchid.io/deces/api/v1/docs/) (1 request per second). It has gaps, mainly 1970–1975, and doesn't name the parents: an index, so *probable* at most. Its exact birth place and date lead to the birth record. |
| **Grand Mémorial** (Ministry of Culture) | National name index of soldiers' service records (*registres matricules*), classes 1887–1921 | [donnees.culture.gouv.fr/grand-memorial](https://donnees.culture.gouv.fr/grand-memorial). A man's class is normally his birth year + 20. The record itself, on the département's site, names the parents, birthplace, trade, looks and addresses. A man who isn't in the index may still be on that site. |
| **Geneanet** | Indexes and transcriptions by volunteers, partly free, and other people's trees | A lead to the record, never proof. |
| **Filae** | Name index of civil records and censuses | Paid → via the user. |

**What a record gives**
- **Marriage** (civil, from 1792): the best one. Age, birthplace, trade and address of both spouses, their parents by name, and often where and when dead parents died. Four witnesses, often family.
- **Birth** (civil): date, hour, parents, usually their ages and trade. "Père inconnu" or "fille naturelle" means that no father is named; look for a later recognition or legitimation, often in the parents' marriage record.
- **Marginal notes** (*mentions marginales*) on a birth record: the marriage (from 1897) and the death (from 1945). They give the next record for free.
- **Death**: can name the parents, but the informant often didn't know them. Trust the birth record over ages and dates in later records.
- **Parish registers** (from the 16th or 17th century, with gaps): a baptism names the parents and godparents; a marriage sometimes names the parents. Two copies were required from 1667 and really kept nearly everywhere from 1736, so if a year is missing, check whether the other copy (the commune's or the court's) is online too.

**Republican calendar.** Records from late 1793 to the end of 1805 are dated in it ("1er nivôse an VI"). Convert the date for the tree and keep the original wording in a note. Read the month name twice: *germinal*/*prairial* or *ventôse*/*pluviôse* mixed up moves a birth by months.

**Reading.** Women appear under their birth name. *Feu/feue* = deceased; *journalier*, *manouvrier* = day labourer; *7bre, 8bre, 9bre, Xbre* = September to December, not July to October. In Alsace and Moselle civil records are in German from 1871 to 1918.

**Not open yet.** Births and marriages open after 75 years, or 25 years after the person's death if that comes first (100 years if the record concerns a minor); deaths can be consulted at once, but recent ones are rarely online. Registers under 75 years old are usually still at the town hall (*mairie*). So the last three generations mostly come from requests, not from scans.

**Asking for what isn't online.** Draft the request, let the user check it and send it: it goes out in their name, and it may need their proof of identity or descent. Note in `PROGRESS.md` what was asked, where and when, so nobody asks twice.

| ask | for | how |
|---|---|---|
| **Town hall** (*mairie*) of the place of the event | A [full copy](https://www.service-public.gouv.fr/particuliers/vosdroits/F1427) (*copie intégrale*) of a birth or marriage record under 75 years old, or a death record of any age | Birth and [marriage](https://www.service-public.gouv.fr/particuliers/vosdroits/F1432): the person, their spouse, parents, grandparents, children and grandchildren may ask at any time; an uncle, an aunt or other relatives have to wait. [Death](https://www.service-public.gouv.fr/particuliers/vosdroits/F1444): anyone, without giving a reason. Free of charge; sites that ask for money are not official. Online, by post or at the desk; many town halls also answer an email. Find the address in the [public services directory](https://lannuaire.service-public.gouv.fr). In a big city the older registers may be at the municipal archives instead. |
| **Service central d'état civil** (Nantes) | Births, marriages and deaths of French citizens abroad, and in former colonies | Online or by post, see the [same page](https://www.service-public.gouv.fr/particuliers/vosdroits/F1427). Allow about a month. |
| **Archives départementales** or **municipales** | A copy of one record that isn't online, or that can't be read on the scan | By email or post, with names, date, commune and the reference (*cote*) if known. They look up a precise record; doing the research for you is a courtesy, not a duty. Copies may cost something. |
| **Local genealogical society** (*cercle* or *association généalogique*) | Help with a dead end: their own indexes of marriages and baptisms, someone who knows the parish or can read the hand, families already studied | Find it by département in the [RFG directory](https://www.rfgenealogie.com/annuaire/associations) or by region on [Geneawiki](https://fr.geneawiki.com/wiki/Associations_et_F%C3%A9d%C3%A9rations_g%C3%A9n%C3%A9alogiques_et_d%27Histoire_locale). Choose the circle of the place where the family lived, not where the user lives, and check which cantons it covers: a département can have several. Its indexes are often for members only (a yearly fee), so ask on what terms it can help. |
| **Fil d'Ariane** | Volunteers who look up a record in an archive near them | [entraide-genealogique.net](https://www.entraide-genealogique.net): register, then place a request for the département. Read that sector's rules first; some are closed for a while. |

- **One request, one record.** Give the names (birth name for a woman), the date or the narrowest range you have, the place, the parents if known, and how the user descends from the person. Look in the decennial tables and the INSEE deaths file first: an exact date is what gets an answer.
- **Ask for the *copie intégrale***, not an *extrait*: only the full copy surely has the parents, trades and marginal notes.
- **To a circle, say what you already searched**: which registers, which years, what you found and where it stops. Offer your own finds back.
- **No answer after a month or so**: one polite reminder. Put the open request with the gap it would close, so the tree shows it is being worked on.

A request to a town hall, to adapt:

> Madame, Monsieur,
> Dans le cadre de recherches généalogiques, je souhaite obtenir la copie intégrale de l'acte de naissance de [Prénoms NOM], né(e) le [date] dans votre commune, enfant de [père] et de [mère]. Je suis son [enfant / petit-enfant] ; vous trouverez ci-joint une copie de ma pièce d'identité et les actes qui établissent notre lien.
> Je vous remercie par avance et vous prie d'agréer, Madame, Monsieur, mes salutations distinguées.

**Soldiers of the two World Wars.** Nearly every man has a military service record (*fiche matricule*), so look for one for each man born from about 1867.
1. **Class and office.** Class = birth year + 20. The recruiting office (*bureau de recrutement*) follows from where he lived at 20, not from where he was born.
2. **Grand Mémorial**, then the **département's own site**: some départements are missing from the national index and some of its links are out of date. Note the *matricule* number, the office and the class; they find the record on the département's site. Those sites sometimes go past class 1921, where the national index stops: look in the alphabetical table of the class first. Try spellings: with and without the particle, with and without a silent last letter.
3. **[Mémoire des hommes](https://www.memoiredeshommes.defense.gouv.fr)** (Ministry of Defence): those who died for France, war graves, resistance, civilian victims of 1939–1945. Someone who isn't there may simply have survived. It can be slow: an empty list is worth one reload.

Reading a record: the service history often goes on on a slip of paper glued to the page ("Campagne contre l'Allemagne"), and not every site shows all the slips. *Détaché* to a factory or farm = still a soldier, working behind the front; *affecté spécial* (about 1938) = kept in his job if war came; "père de N enfants" gives the number of living children at that date. The list of addresses with dates points to the right censuses and births. Records of the classes 1919–1921 often run to 1940. They can hold medical and criminal details: ask the user before showing those to the family.

For 1939–1945, or a record that isn't online, ask:

| man or woman | ask |
|---|---|
| Soldier or NCO born before about 1920 | The Archives départementales of the place where he was called up. Not online: write to them with the *matricule* number and the reference of the register. |
| Soldier or NCO born later | Service historique de la Défense, [Pau](https://demarche.numerique.gouv.fr/commencer/demande-aupres-du-centre-des-archives-de-pau). Sources put the line between birth years 1919 and 1921: around it, try the département first. They ask for proof of the family link. Conscription files are kept only until the man's 90th birthday (those of volunteers and career soldiers longer), so the answer may be that nothing is left. |
| Prisoner of war, deported or interned person, worker sent to Germany, civilian victim | Service historique de la Défense, [Caen](https://demarche.numerique.gouv.fr/commencer/demande-shd-davcc). Allow several months; copies over 10 pages are paid. |
| Officer | Service historique de la Défense, Vincennes (Pau for those who left the army from 1971) |

Give the names, date and place of birth, address at 20, class and office if known, which war, and whether a copy is wanted. Military files open 50 years after the date of the document; with medical details, 25 years after the death, or 120 years after the birth if the death is unknown. Open is not the same as online: many archives wait 100 years before putting a register on their site.

**Paris.** Nearly all civil and parish records from before 1860 burned in 1871; about a third was reconstructed. Look for the family's records outside Paris first.

**Go slowly.** Some département sites block visitors who load many pages quickly, and then the user's own connection is shut out too. One helper per site, one page every 5 to 10 seconds, no loops over page numbers, and stop at the first refusal or "too many requests". Some sites show a robot check or ask the reader to accept terms of use: leave both to the user.

## Italy
- **Portale Antenati** (antenati.cultura.gov.it): free scans of the civil registers held by the State Archives (Napoleonic period 1809–1815, the Restoration, and from 1866 the Kingdom of Italy), partly indexed by name.
- Before that: parish books (Latin), at the parish or the diocesan archive; FamilySearch filmed many.

## Scandinavia
- **Sweden**: Riksarkivet (free, scans and censuses; births and marriages of Skåne, Blekinge and Halland via its open API: `scripts/archives.py riksarkivet`, see above) and ArkivDigital (paid, best scans). Household examination rolls (husförhörslängder) follow families year by year: ideal. Patronymics (-son/-dotter) until c. 1900. May be blocked; then via the user.
- **Norway**: Digitalarkivet (free, well searchable, censuses 1801/1865/1875/1900/1910).
- **Denmark**: Danish Family Search (censuses), Arkivalieronline/Sa.dk (church books, scans). The Danish National Archives (Rigsarkivet) also hold military records of foreigners who served or died in Denmark.

## UK and Ireland
- FreeBMD (index of births/marriages/deaths 1837+), FreeREG (parish registers), FreeCEN (censuses). Free.
- GRO (General Register Office) indexes: free account; certificates cost money.
- **FindMyPast**: the strongest paid site for England, Wales, Scotland and Ireland (parish records, censuses, the British Newspaper Archive) → via the user.
- **Wales**: the National Library of Wales has Welsh Newspapers Online (free) and the wills proved in the Welsh church courts before 1858. Wills of England and Wales after 1858: the government's probate search (gov.uk).
- Scotland: ScotlandsPeople (paid per image).
- Ireland: irishgenealogy.ie (civil and church records, free), National Archives of Ireland census 1901/1911.

## United States and Canada
- FamilySearch (free account), FindAGrave and BillionGraves (graves, often with relatives), censuses 1850–1950 (free on FamilySearch; the 1950 census also on archives.gov).
- **Newspapers**: Chronicling America (Library of Congress, free, up to 1963), newspapers.com (paid). Arrivals of ships, obituaries, court news.
- **State archives and county courthouses**: wills, orphans' court and guardianship records, land deeds, naturalisations. Much is not online; a county clerk sends copies by mail for a small fee. Find the address and write the request (rule 5 above).
- **Military**: Fold3 (paid: service records, pensions). For the Revolutionary War, find the company and its captain first (rule 4). Civil War: three kinds of records: the compiled service record, the pension file (often the richest: marriage, children, addresses) and the veterans' organisations (e.g. the Grand Army of the Republic). Pension and service files are at the National Archives (NARA).
- **Maps of houses**: Sanborn fire insurance maps (c. 1867–1970, Library of Congress and many university libraries) show the shape and material of each building on a street.
- Canada: Library and Archives Canada (censuses, passenger lists), provincial vital records.

## Emigrants and ships
- **Ellis Island** (New York, 1892–1924): the Statue of Liberty–Ellis Island Foundation's search (free account), and Steve Morse's One-Step tools (stevemorse.org), which search the same lists by sound and by town, so misspelt names still turn up. Before 1892: Castle Garden (1855–1890).
- **Departure lists**: Hamburg (1850–1934, Hamburg State Archives, on Ancestry), Rotterdam (Holland America Line, Stadsarchief Rotterdam: `archives.py oa … --archive srt`), Antwerp (Red Star Line). Most Bremen lists are lost.
- A manifest from about 1900 often names the home town, the person met at arrival, sometimes the money and luggage carried; anything unusual at arrival (a night in detention, a hospital stay) can have its own record.
- **The ship itself**: a photo of the ship is often on Wikimedia Commons or a maritime museum's site; it belongs in the story.

## Other
- Indonesia / Dutch East Indies: Open Archives and Delpher (East Indies newspapers); the CBG has an East Indies collection.
- Suriname/Dutch Caribbean: Open Archives (`country_code=sr`), Nationaal Archief (slave registers, emancipation registers 1863).
- **Jewish families**: JewishGen (free account): indexes, the gazetteer, burial registers and town groups for Central and Eastern Europe.
- **Latin America**: FamilySearch holds very large collections of Catholic parish and civil records (Mexico, Argentina, Brazil and others), mostly as scans, some indexed. Where a line stops, a FamilySearch centre or the parish itself is the next step.
- **Elsewhere outside Europe**: free records are scarce. Ask early which papers the family still has (passports, naturalisation papers, letters, family registers such as Chinese jiapu or Japanese koseki copies) and where the parents or grandparents were born; FamilySearch has collections for many countries, and the country's own embassy or archive is often the way in.

## Images

Search in this order (see "Finding images (generously)" in SKILL.md for targets, checks and processing). Use search terms per story and place: occupation, place, event, year, in the language of the country.

1. **Rijksmuseum** (Netherlands, also prints of other countries). Linked Art search API: `https://data.rijksmuseum.nl/search/collection?description=<term>&imageAvailable=true` (also `title=`, `creator=`, `type=`). Each hit is an object `https://id.rijksmuseum.nl/<id>`; fetch it with `Accept: application/ld+json` and read the licence there: `publicdomain/mark` or CC0 = free; `rightsstatements.org/vocab/InC` = copyright (skip, often there is no image online anyway). The image itself is on IIIF (`https://iiif.micr.io/<image-id>/full/1400,/0/default.jpg`); follow the object's link to its digital image to get the image id, which is not the object number.
2. **Wikimedia Commons** (everything, all countries). Search files: `https://commons.wikimedia.org/w/api.php?action=query&list=search&srnamespace=6&srsearch=<term>&format=json&srlimit=50`. Then per file `action=query&titles=File:<name>&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=1400&format=json` for licence (`LicenseShortName`), maker (`Artist`) and date (`DateTimeOriginal`). Only PD/CC0, or CC BY(-SA) with the maker's name.
3. **Dutch National Archives** (Nationaal Archief): the Anefo press photos (1945–1989) and the Van de Poll collection are CC0, many also on Commons ("Nationaal Archief", "Anefo", "Collectie Van de Poll").
4. **Regional image banks** (beeldbanken), e.g. Noord-Hollands Archief, Haags Gemeentearchief, Stadsarchief Amsterdam, Erfgoed Leiden, Zeeuws Archief. The licence differs per image: read it per item.
5. **Abroad**: national museums and libraries with open collections (e.g. Nationalmuseum and DigitaltMuseum in Sweden, Deutsche Digitale Bibliothek, Library of Congress, the British Library on Flickr Commons, Europeana as a portal), and Commons. Here too: read the licence per item.

**20th century**: national museums often have little that is free. Look for photographers who died more than 70 years ago (in the Netherlands e.g. Emmy Andriesse, d. 1953), government photo archives released as CC0 (Anefo, Van de Poll) and CC BY-SA collections on Commons (e.g. IISG).

**API blocked?** Then use the museum's website in the browser (see "A blocked API is not a blocked site" above): open a page on the museum's own site, run the search there with `fetch` on the same origin, and save the images as a blob download. One at a time, with about 2.5 seconds between requests; never in parallel. If a download doesn't reach the disk, fall back to a screenshot and crop it. Clean up temporary files and downloads afterwards. As everywhere: no logins, captchas or paywalls, and stop when a site says it doesn't want automated access.

## Reading scans and old handwriting
When the user sends a photo or screenshot: read it yourself. Transcribe the relevant lines literally in `data/worklog.md` (uncertain letters in [square brackets]), translate where needed (Latin, Swedish, German, old Dutch) and name the source. Gothic script and Latin baptism registers are hard: say honestly what you can read with certainty and what you can't.
