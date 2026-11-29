# The Tour: a narrated walk through the tree

The Tour is a personal genealogist that plays by itself. A voice tells the family's most remarkable stories while the viewer changes underneath: the Fan to show how big the tree is, the Map while the years run by, Family with the line to one ancestor drawn dark, Story at someone's own story, Descendants of a founder. It needs no Claude: it's part of the viewer the family gets.

- **One tour per start person.** Femke's tour is about Femke's family, Thomas's about his. Stops may be shared between tours (same text, same voice file).
- **It plays by itself.** One tap on Start (or the headphones button at the far right of the modes), then every stop waits for its voice to end and the next begins. A tap anywhere pauses it; Continue puts that stop's view back and goes on. The bar has the caption, one segment per stop (tap to jump), back, pause, next, sound and close. Space pauses, Esc stops.
- **The first visit offers it**: a bar at the bottom asks "May I show you around {name}'s family?" with Start and Look around myself (once per start person per browser).
- **Without a voice file** a stop is shown for as long as its text takes to read, so a tour works before it has a voice.
- **Per language.** A tour shows only in a viewer language every one of its stops has a text in: a Dutch-only tour is hidden when the reader switches to EN (and a running one stops). For both languages, give every stop `{"nl": …, "en": …}` and voice both.

## When to make one

Offer a tour once the tree has something to tell: a few generations, a story or two, places on the map. Make it in the user's language (both languages if the viewer is read in both). Make it again after a big round: run `tour.py candidates` and see what changed.

## 1. Find what's remarkable

```
python3 -I scripts/tour.py candidates data/data.json > data/tour-candidates.md
```

Per start person: how many ancestors and generations, the earliest born, the oldest and who died young, most children, pedigree collapse (an ancestor who stands in the tree twice), countries of birth, who was born farthest away, the longest move in one life, who lived abroad, occupations, first names that come back, wars lived through (and who was a child then), links that are not certain, and the longest own stories. It is a list of facts, not a tour: you pick and tell. Check every fact you use against the tree before it goes in (a war "lived through" says nothing about where they were).

## 2. Write the tour

`data/tour.json` (Dutch `rondleiding.json`), English or Dutch keys:

```json
{
  "tours": [
    {"start": "@I1@", "title": {"en": "Femke's family", "nl": "De familie van Femke"},
     "stops": ["welcome-femke", "map-moves", "line-pieter", "story-pieter", "goodbye-femke"]}
  ],
  "stops": {
    "welcome-femke": {"view": "fan", "person": "@I1@", "color": "line",
      "text": {"en": "This is Femke's family tree…", "nl": "Dit is de stamboom van Femke…"}},
    "map-moves": {"view": "map", "year": 1850, "to": 1950, "text": {"nl": "Kijk waar ze woonden…"}},
    "line-pieter": {"view": "family", "person": "@I4@", "line": true, "text": {"nl": "Volg de lijn…"}},
    "story-pieter": {"view": "story", "person": "@I4@", "text": {"nl": "Pieter groeide op…"}}
  }
}
```

Per stop (Dutch keys in brackets):

| key | what |
|---|---|
| `view` (`weergave`) | `fan` (`waaier`), `cosmos` (`kosmos`), `family` (`familie`), `descendants` (`nazaten`), `map` (`kaart`), `story` (`verhaal`), `list` (`lijst`), `network` (`netwerk`) or `none` (`geen`: stay in the view of the stop before) |
| `person` (`persoon`) | GEDCOM id. Fan, Cosmos, Family, Descendants, Map and List mark that person with a pulsing ring and bring them into sight above the bar (a slice of a few pixels deep in the Fan gets a beacon around it); Family opens the branch to them; Story opens their chapter; Descendants starts at them; Map zooms out until their place is in the picture, however far, and without a `year` starts at their birth year |
| `line` (`lijn`) | Family only: draw the line from the start person to `person` dark, the rest dimmed |
| `color` (`kleur`) | Fan/Cosmos colours: `line` (grandparent line), `country`, `certainty`, `line-certainty` |
| `generations` (`generaties`) | Fan/Cosmos depth |
| `year` (`jaar`), `to` (`tot`), `speed` (`snelheid`) | Map: start at `year`; with `to` the year slider plays to that year (`slow` by default, or `normal`/`fast`). With `by_generation` (`per_generatie`): `year`/`to` are generations |
| `text` (`tekst`) | The caption, and what the narrator says. A string (the tree's language) or `{"en": …, "nl": …}` |
| `spoken` (`uitspraak`) | Optional: what the narrator says when it must differ from the caption. Voices read digits badly ("1752" can come out as nonsense) and say foreign names the Dutch way, so write years in words and names as they sound ("In zeventien tweeënvijftig trouwde Sjon…") while `text` keeps "In 1752 trouwde John…". `{start}`/`{rel}` work here too. Only the spoken text counts for the voice: fixing a typo in the caption needs no new voice |

A stop of a living person is left out when the viewer hides living people (`--hide-living`).

**One stop, several tours: `{start}` and `{rel}`.** Tours of people who share ancestors (brothers and sisters, a parent and child) can share most stops. Words that depend on whose tour it is go in placeholders, filled in per tour when the viewer data is built:

| placeholder | filled in as (Dutch / English) |
|---|---|
| `{start}` | the start person's label ("Cas"), else their nickname, else first name (the offer "May I show you around …" uses the same name) |
| `{rel}` | the stop's `person` relative to the start person: "de overgrootvader van Cas" / "Cas's great-grandfather"; the start person themselves: their name |
| `{rel:@I12@}` | the same for another person |
| `{Start}`, `{Rel}` | with a capital, for the start of a sentence |

`{rel}` covers direct ancestors (vader, grootvader, overgrootvader, betovergrootvader, oudvader, … as in the viewer); for anyone else it says "familie van Cas" / "a relative of Cas" and the build warns. Write the sentence so it reads well filled in: "Dit is Jan Waalberg, {rel}, geboren in 1890." Every distinct filled-in sentence is voiced once, as a whole sentence (no words glued together), so a stop with `{rel}` costs a voice per relation that differs: Cas and Eva share theirs, their father hears another. A stop without placeholders is voiced once for every tour that uses it. `tour.py voice` needs the built data.json for this (`--data`, default: next to the tour file), so build first, then voice, then build again.

A good shape for a family: one block of stops per grandparent side, shared by every tour that has that side, with `{rel}` where a relation word helps; a welcome and goodbye stop with `{start}` (one stop for all tours); per tour only what is really theirs.

**How to tell it**

- **The arc**: welcome (the tree in one sentence, Fan) → where they come from (Map, with the years playing) → the four grandparent lines (Fan or Cosmos in colour) → three to five people with the best stories (Family with the line, then Story) → a surprise or two (pedigree collapse, the farthest move, the oldest, a name that comes back seven generations) → an open question (a link that isn't certain yet: the Fan in line-certainty colours) → goodbye, inviting them to look around. 8 to 12 stops, about 4 to 6 minutes.
- **Short stops**: 25 to 50 words each (10 to 20 seconds spoken). One thought per stop; the picture does half the work, so say what the eye should look at ("the green slice on the left", "watch the dots move north").
- **Warm and plain**, like the stories: names, ages, places and years, no jargon (not "Ahnentafel", not "patronymic" without explaining it). Speak to the reader as a guest, not as a descendant ("Femke's grandfather", not "your grandfather"): the viewer is shared.
- **Only what the tree supports.** Every fact comes from the tree, a story or a source; a guess is told as a guess ("probably"). Write numbers as they are spoken ("in 1925", "eighty-six years").
- **Written to be heard**: no brackets, abbreviations or lists; short sentences; names the voice can say (write "Göteborg" the way the language says it: "Gothenburg" in English). Names the voice gets wrong go in `spoken`, so the caption stays readable.
- **Dutch years are written out for the voice by themselves**: after "in", "rond", "sinds", "tot", "tussen … en", a month or a comma, "1752" is sent as "zeventien tweeënvijftig", "1805" as "achttienhonderd vijf", "2009" as "tweeduizend negen" (the caption keeps the digits). A number without such a word before it ("1430 voorouders") stays a number. If the voice still says a year oddly, try another spelling in `spoken` with a short `tour.py sample` first (a few dozen credits).

## 3. The voice

`tour.py voice` makes one audio file per stop and language in `media/tour/` (next to the tour file, or `--media-root viewer` so it sits next to the published `viewer/media/`) and notes in the tour file which text each file was made for. Change a stop's text and only that stop needs a new voice; `make_viewer_data.py` drops a voice that no longer matches its text and says so.

```
python3 -I scripts/tour.py voice data/tour.json --dry                                 # what it would make: characters and cost (filled-in sentences shown)
python3 -I scripts/tour.py voice data/tour.json --provider elevenlabs --voice <id> --media-root viewer
python3 -I scripts/tour.py voice data/tour.json --provider mac --media-root viewer    # free
```

**ElevenLabs** (a real voice, the best by far):

1. The user makes an account at elevenlabs.io. The free plan (10,000 characters a month, non-commercial) is enough for one or two tours; Starter is about $6 a month for 30,000 to 40,000.
2. A key: Profile → API keys → Create, with the permissions **Text to Speech** and **Voices: Read**. The user puts it in their shell profile themselves (never in the chat, never in a file in the tree): `export STAMBOOM_ELEVENLABS_API_KEY="…"` (or `ELEVENLABS_API_KEY`). A new key only reaches a new terminal; in Claude Code, read it with `zsh -ic 'printf %s "$STAMBOOM_ELEVENLABS_API_KEY"'`.
3. **What it costs**: one credit per character (`eleven_multilingual_v2`), or about $0.08 per 1,000 characters pay-as-you-go. A tour of 10 stops is 2,000 to 4,000 characters, so about $0.15 to $0.30, or 2,000 to 4,000 credits. `--dry` shows the count first. A run never sends more than 20,000 characters without `--max-chars`. **Always tell the user the count and cost and get a yes before every paid run** (and before every sample).
4. **Choosing a voice**: `tour.py voices` lists the voices the key has; the shared Voice Library has native Dutch narrators (filter Dutch, "Narrative & Story"); each has a free preview. Let the user listen to a few previews first (a page with numbered players), then make a paid sample of the welcome stop with two or three of them (`tour.py sample "…" --voice <id> --out sample-1.mp3`, about 150 credits each) and let them pick. A library voice that the API refuses must first be added to "My Voices" on elevenlabs.io.
5. The voice id goes in the tour file (`"voice": {"provider": "elevenlabs", "id": "<id>"}`, or `"id": {"nl": …, "en": …}`), so later runs use the same voice.

**Equally loud.** Voices come out of ElevenLabs up to 20 dB apart (a soft voice can be three times quieter than the next stop). With ffmpeg installed (Mac: `brew install ffmpeg`), `voice` and `sample` bring every file to −16 LUFS by themselves; without it they say so. Files made before: `tour.py loudness media/tour/*.mp3` (no new voice, no credits).

**The Mac's own voice** (`--provider mac`): free and offline, Dutch "Xander", English "Daniel"; it sounds like a computer. Good for trying a tour out, or for users without an account.

## 4. Into the viewer

Add the tour to the settings file (`"tour": "data/tour.json"`, Dutch `"rondleiding"`) or the command (`--tour data/tour.json`) and build. Check `Tour: N tour(s), N stop(s), N with voice` and the warnings (unknown person, a stop of a living person, a voice that is out of date or missing).

- **Standalone file**: `standalone_viewer.py … --media viewer` bakes the voice files in (64 kbit/s: about 0.5 MB per minute).
- **Published**: publish `media/tour/*.mp3` with index.html and data.json, like photos.
- **Test**: open the viewer, wait for the offer (or clear `ftrTourSeen` in the browser's storage), tap Start, listen to the first two stops, tap the tree once (it must pause), Continue, skip to the last stop. On a phone too.
