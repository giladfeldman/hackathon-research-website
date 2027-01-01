---
name: research-website-cleanup
description: Make the texts true again after a change. Compares README, LEARN, TEACH, slides and known problems with what the kit does, and removes what nobody uses.
---
# Clean up
1. List what changed since the last version (`git log`, `CHANGELOG.md`). For each change, find every text that describes it:
   `README.md`, `LEARN.md`, `TEACH.md`, `slides/deck.yaml`, `answers/`, `kit/AGENTS.md`.
2. Open the kit and check that file names, button names, times and numbers in those texts are right. Do not trust the texts.
3. Build the Word copies (`python tools/word_copies.py`) and the slides (`python slides/system/build_deck.py slides/deck.yaml`) again from
   their text files. Never edit a .docx or .pptx directly.
4. Remove files that nothing refers to. List them first; if you are not sure, leave them and say so.
5. Go through `TODO.md`: close what is solved, after trying it. Go through `THIRD-PARTY.md`: every file has its row.
6. Add the change to `CHANGELOG.md`, and the same version number to `CITATION.cff` and `tools/check.json`.
7. `python tools/check.py` passes.
