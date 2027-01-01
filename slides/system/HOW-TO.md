# Slides: how to write, build and check a deck

One design for every hackathon. You write a text file; the builder
makes a normal PowerPoint file that anyone can edit. **The colour block says what to do now, and the label says it in words.**

| Kind | Label | Colour | Use it for |
|---|---|---|---|
| `opening` | none | navy and red | the question of the day, never the course name |
| `goals` | YOUR GOALS | navy | 3-5 things the learner can do afterwards, and how each one shows |
| `question` | QUESTION | navy | the puzzle that makes the next idea necessary |
| `predict` | PREDICT | red | everyone writes an answer before seeing the result |
| `idea` | IDEA | navy | one concept, with a picture of it |
| `demo` | WATCH | blue | one request to the AI and what came back |
| `do` | DO | blue | the task, with a finish line in the red bar |
| `check` | CHECK | red | a question that shows who has not understood yet |
| `reveal` | REVEAL | dark red | the real result, next to what they predicted |
| `reflect` | REFLECT | navy | what the AI got wrong and how they knew; the last slide |
| `further` | TAKE IT FURTHER | blue | the extension and the own-idea route |

## Order
opening > question > predict > goals > idea (3 to 6 slides, each with a `check` or `predict` near it) > demo > do >
check > reveal > reflect. A long hackathon repeats idea > do > check > reveal per part, and each part has its own finish line.
Fewer slides are better: a slide that only the teacher needs belongs in the notes.

## What makes a slide good
1. **One idea.** If the title needs "and", make two slides.
2. **The title is the message or the question**, at most about 40 characters. "32 analyses: a gap of 4% to 12%", not "Results".
3. **A picture, a number or a task on every slide.** Never a list of sentences the teacher then reads aloud.
4. **Real material.** Real data, a real answer from the AI, a real error. Say where it is from in `foot`.
5. **Learners commit first.** Every `reveal` has an earlier `predict` or `do` it answers.
6. **Honest numbers.** Each number is made by code in this repository; the chart reads the file that code wrote (`series_file`).
   Show uncertainty, and say in words what the result does not show.
7. **Notes carry the teaching:** what to say, what to ask, the usual wrong answer, what someone working alone does instead,
   and how long it takes. At least 15 words; most need 40 to 90.
8. **Colour is never the only signal.** Series also differ in shape; labels say what the colour says.
9. **Neutral.** No teacher, university, date, course code, class link, poll or QR code. Own pictures, or CC0/CC BY with the source.
10. The last slide holds: `Free to use, change and share (AGPL-3.0)  ·  scirenity.com`.

## The text file (`slides/deck.yaml`)
Your slides are in `slides/deck.yaml`. A new repository starts with six examples in it. Each slide has `kind`, `title`, `notes`, and optionally `time`
("10 min"), `body` (full width) or `left` and `right` (with `split`, the left share in percent), `finish` (red bar) and `foot`.
`**bold**` works in every text. Blocks:

| Block | Example |
|---|---|
| `text` | `text: Think of one choice` or `text: {text: ..., size: 26, colour: blue}` |
| `lead` | `lead: {heading: Leave rank out, text: The whole gap, colour: red}` |
| `big` | `big: {value: 6 of 16, text: intervals exclude zero, mark: circle}` |
| `steps` | `steps: [[Read, the draft], [Compare, plan with code]]` (2 to 4) |
| `pairs` | `pairs: [[Say how, you checked]]` |
| `table` | `table: [[You can, You show it by], [spot an error, a list]]` (first row is the header) |
| `paste` | `paste: Read draft.md and list one problem` (a request for the AI) |
| `picture` | `picture: {file: a.png, alt: ..., source: ..., licence: CC0, caption: ...}` |
| `diagram` | boxes (`x` 0-100 across, `y` inches down) and arrows |
| `chart` | `type: bar`, `line` or `estimates` (points with intervals), always with `alt` in words; `x_title` and `y_title` name the axes |

Add `at: 2.2` next to a block to start it that many inches down, to line it up with a picture.

## Build, check, look
```
python slides/system/build_deck.py slides/deck.yaml
python slides/system/check_deck.py slides/deck.pptx
```
The builder stops and names the slide when something does not fit or is missing. The checker reads the finished file, also one
edited by hand: notes, picture descriptions, text size, fit, overlap, contrast, titles, links, file properties, licence line.
Then make pictures of every slide (`render.ps1` on Windows with PowerPoint, or export a PDF) and **look at each one**: the
checks cannot see an ugly or confusing slide. Read the deck once as a learner alone, using only slides and notes.

Changing the design: edit the master in `template.pptx`, or design in PowerPoint and run `make_template.py`; every deck then
needs a rebuild, not a restyle.
