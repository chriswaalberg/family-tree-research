# Family Tree Research

[![Latest version](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2Fchriswaalberg%2Ffamily-tree-research%2Fmain%2Fplugins%2Ffamily-tree-research%2F.claude-plugin%2Fplugin.json&query=%24.version&label=version&color=b48a3c)](https://github.com/chriswaalberg/family-tree-research/commits/main)

**Find your ancestors with Claude, and turn them into a story your family will actually read.**

It started with an old Ancestry export and a family story about the Swedish origin of our surname. I asked Claude to check it. It went through every link and found a lot of new ancestors, each one with a record to back it up. Then I turned that way of working into a plugin, so you can do the same.

![Three views side by side. Story: a chapter from a grandfather's booklet, with the line in the register it rests on marked. Insta: another grandfather's life as full-screen cards, here his town over a 1955 photo. Family tree, fan view: all ancestors over 8 generations. Fictional example families that come with the plugin.](docs/screenshots/views.png)

## What you get

- **A research partner with good habits.** You start with what you know (yourself, your parents, your grandparents) or a GEDCOM export from Ancestry or MyHeritage. Claude searches public archives generation by generation and reads the old handwriting for you.
- **Proof for every ancestor.** Nobody enters your tree without a record. Every link says how sure it is (certain, probable, possible) and why, in one plain sentence, with the scan of the record right on the person.
- **A story, not just a chart.** Walk back through the generations and read about each of them in a few short chapters, with old prints, local events, maps of their town and the records it rests on. Or play it as full-screen cards, made for the relatives who won't read.
- **A family tree to explore.** Fan, family tree, descendants, a map that plays your family's moves through the years, and a list of everyone.
- **A Mysteries page.** The biggest open questions in plain words, with what would settle them and what a relative could look for. Who has the family bible?
- **One file to share.** The whole viewer fits in a single HTML file you can email to the family.

It works in **English and Dutch**. My favourite part is the Story view.

## How sure can you be?

AI can make things up, and in genealogy that's the last thing you want. So the plugin is strict by design:

- A parent only counts as *certain* when a record names them **and** something ties it to your ancestor: an age that fits, the right spouse, the parent as a witness. A matching name isn't enough, and Claude checks for a namesake in the same village first.
- After every research round, a second agent reads the sources again without knowing what the first one concluded. Mistakes are fixed before any new people are added.
- Other people's online trees are clues, never proof.
- Your original GEDCOM is never changed. Every research round is saved separately, so a mistake can always be undone, and a link that was thrown out doesn't sneak back in.
- Searches that found nothing are written down too, so nobody repeats them.

You stay the judge. The plugin just makes sure you can always see the evidence.

## Install (with automatic updates)

1. Open the Claude app → **Customize** → **Plugins**.
2. Click **Add** (top right) → **Add marketplace** and enter: `chriswaalberg/family-tree-research`
3. Install **family-tree-research**.
4. Turn on automatic updates: select the **Plugins** tab, click **Add** (top right) → **Manage marketplaces** → **···** next to family-tree-research → **Sync automatically**.

**Not getting the latest version?** The badge at the top shows the newest one. Customize → **Plugins** → **Add** → **Manage marketplaces** → **···** → **Check for updates**. The "Synced commit" there should match the latest commit on GitHub.

## Get started

1. Make an empty folder on your computer, for example `Family tree`.
2. Start a new Cowork task and add that folder (**Add folder**).
3. Say: **"I want to research my family tree."** (Dutch works too: "Ik wil mijn stamboom uitzoeken.")

Coming back later? New task, same folder: **"Continue my family tree."**

## Prefer Claude Code?

```
/plugin marketplace add chriswaalberg/family-tree-research
/plugin install family-tree-research@chriswaalberg
```

Then you can watch the research live in the **Workshop**: helpers search the archives side by side, new ancestors fly into the tree, and links turn gold once they're certain.

[![Claude Code on the left sends three helpers into Swedish archives; on the right the Workshop shows 37 ancestors flying into the tree, links turning gold and one rejected link cracking. Fictional demo family.](docs/screenshots/workshop-demo.gif)](docs/screenshots/workshop-demo.mp4)

It works on your phone too, over your own Wi-Fi:

<a href="docs/screenshots/workshop-phone.mp4"><img src="docs/screenshots/workshop-phone.gif" width="300" alt="The same Workshop on an iPhone: helpers searching, ancestors flying into the tree, links turning gold. Fictional demo family."></a>

## Good to know

- It's strongest for the Netherlands, Belgium and Sweden, where it can search archives and download scans by itself. For other countries it uses your browser, or tells you exactly what to look up.
- Paid sites like Ancestry and MyHeritage only through your own login. When an archive won't let Claude in, it asks you for one specific screenshot.
- Living people are never looked up in archives.

## Found something? Want to help?

A great-great-grandparent, or a bug? [Open an issue](https://github.com/chriswaalberg/family-tree-research/issues). I'd love to hear both.

**Pull requests are very welcome**, especially connectors for archives in other countries (Poland, Germany, the UK, the US). Small fixes to the texts or the viewer are welcome too.

## License

MIT, see [LICENSE](LICENSE). Made by Chris Waalberg, with Claude.
