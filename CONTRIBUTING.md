# Help to make this better

You do not need to be a programmer. The most useful thing is a clear problem report: what you did, what you saw, what you expected.

**A problem or an idea:** *Issues* > *New issue*. Leave out names, student work and anything private; issues are public.

**A change:** edit the file on GitHub (the pencil), or in your own copy, and send a pull request. If you can, run
`python tools/check.py` first and paste what it says (it hides your user name). Not possible? Send the change anyway.
Changed a text that has a Word copy? `python tools/word_copies.py` makes the copy again.
The files listed in `tools/shared.json` are the same in every hackathon of the course: suggest changes to those in the course repository.

**What we look for:** does it help a learner do something they could not do before? Does every step still work without an AI, without
a card and without typing commands? Are numbers made by code? Is the source of new material in `THIRD-PARTY.md`?

**With an AI assistant:** the folder `.claude/skills/` holds five skills (review, qa, cleanup, deploy, demo) that Claude Code and
OpenCode can read. They run the same checks.

**Building the zip:** the deploy skill describes it step by step.

By contributing you agree that your work is shared under the GNU AGPL, version 3, and that Gilad Feldman, the author of this course, may also license it commercially, as the README offers. You keep the copyright in your work. This is spare-time work: we read
everything, but cannot promise when we answer.
