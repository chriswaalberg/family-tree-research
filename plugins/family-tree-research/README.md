# Family Tree Research

A plugin for Claude that helps you find your ancestors in public archives, with proof for every one of them, and turns them into a family tree and a story your family will want to read. Works in **English and Dutch**.

## Get started

1. Make an empty folder on your computer, for example `Family tree`.
2. Start a new Cowork task and add that folder (**Add folder**).
3. Say: **"I want to research my family tree."** (Dutch works too: "Ik wil mijn stamboom uitzoeken.")

Coming back later? New task, same folder: **"Continue my family tree."**

In Claude Code: `/plugin marketplace add chriswaalberg/family-tree-research`, then `/plugin install family-tree-research@chriswaalberg`.

Screenshots, what you get, how sure you can be, and installing with automatic updates: **https://github.com/chriswaalberg/family-tree-research**

## What's inside

- `skills/family-tree/SKILL.md`: the instructions Claude follows, with `references/` for onboarding, research, sources per country, the scripts and the viewer.
- `skills/family-tree/scripts/`: the tools Claude runs (building and checking the family tree, searching archives, building the viewer). Python 3.8+, standard library only.
- `agents/source-checker.md`: the second pair of eyes. After every research round this agent reads the sources again, before new people are added.
- `skills/family-tree/viewer/`: the viewer (`index.html`) and its data format (`DATA-FORMAT.md`).
- `skills/family-tree/examples/`: a small, fictional example family.

Made by Chris Waalberg, with Claude. MIT license.
