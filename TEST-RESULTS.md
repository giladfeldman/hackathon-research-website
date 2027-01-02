# What was tested, and what was not

Version 1.0.1. The zip offered for download has SHA-256: 0590c03b5955dd9f70c4db1819417613bf508316ac3cc7e16f040903a85bc4d1

| What | Where | How we know | Result | Date |
|---|---|---|---|---|
| Kit tests (18): the whole route without an AI and without Node.js, the AI steps with a stand-in, the six faults and their repair, every sum in the key, damaged files | Windows 11, source folder | LOCAL-OS, and STUB for the AI steps | passed | 2027-01-02 |
| The site on this computer: Ada before and after the repair, five people, Ben, both rules for averages, and the site ending with the menu; then the site's own 70 tests and a build as for going online | Windows 11, a hidden browser (Chromium) | LOCAL-OS; the build with invented login settings | passed | 2027-01-02 |
| The recorded answers: the review (step 2.3) and the repair (step 2.5) | Windows 11, OpenCode, requests as the menu sends them | REAL-AI: the free AIs named in `kit/recorded/README.txt` | the two recorded reviews found 6 of 6. Three other free AIs gave no answer within 5 minutes that day | 2027-01-01 |
| Slides: automatic check; all 15 looked at as pictures | Windows 11, hidden PowerPoint | LOCAL-OS | passed | 2027-01-01 |
| `LEARN.md` followed by a beginner | Windows 11 | SIMULATED-LEARNER, on the version before the last corrections | finished; 13 unclear points, 12 corrected, one is named in `TODO.md` | 2027-01-01 |
| Start file, then every check and the whole route without an AI, on the unpacked zip of 1.0.1; the site itself, from a fresh install, in Safari's engine on the Macs and in Chromium on Windows; the AI steps with a stand-in | fresh computers at GitHub: Mac with an Apple chip (macOS 26), Mac with an Intel chip (macOS 15), Windows Server 2025. Python was there already | REAL-OS: the workflow `real-computers.yml`; the same zip | passed on all three | 2027-01-02 |
| Start file, then every check and the whole route without an AI, on the unpacked zip of 1.0.0; the site itself, from a fresh install, in Safari's engine on the Macs and in Chromium on Windows; the AI steps with a stand-in | fresh computers at GitHub: Mac with an Apple chip (macOS 26), Mac with an Intel chip (macOS 15), Windows Server 2025. Python was there already | REAL-OS: the workflow `real-computers.yml`; the same zip | passed on all three | 2027-01-01 |
| Putting the site online (Part 5) with the script `go-online.mjs`; then the pages that need no sign-in, the shared page, and six invented visitors: no average before the fifth, no change with the sixth | Windows 11; Neon (free, Frankfurt) and Vercel (a paid account) | LOCAL-OS, with the real services, started by a script. The site was made by the script of 1.0.0, the script of 1.0.1 went on with it | the script of 1.0.0 named a wrong address, somebody else's site, and let the login trust it. The one of 1.0.1 stopped until it was told that the project is ours, took the wrong address out of the login, and published the site. Making a new site from nothing was not repeated with 1.0.1 | 2027-01-02 |
| Signing in with Google on the site online; the free Vercel plan; Part 5 done by an AI | | NOT RUN | | |
| An AI step on a Mac | | NOT RUN | | |
| In a class | | NOT RUN: an earlier version was prepared for a class | | |

STUB: with a stand-in for the AI. STAND-IN: another system playing the part. LOCAL-OS: on the author's own computer.
REAL-OS: on a fresh, real machine. REAL-AI: a real free model did it. SIMULATED-LEARNER: an AI that had only the public
files; it finds missing steps, not confusion. CLASS: used in a class. NOT RUN: not tested.

A second look by another AI model (Claude Sonnet, 2027-01-01, reading only) gave 18 findings; all were corrected. A review of the new online script (2027-01-02) gave 12 more; all were corrected.

Not known: whether people learn more with this than without it, and how it works with a screen reader.
A result older than 12 months says little about today's AI services; treat it as not tested.
