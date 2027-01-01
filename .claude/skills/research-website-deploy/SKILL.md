---
name: research-website-deploy
description: Release a new version of this hackathon. Builds the zip, tests that exact zip, and publishes it after the maintainer has said yes.
---
# Release a version
Publishing cannot be fully undone. Do steps 1 to 4, show the result, and wait for a clear yes from the maintainer.
1. The review, qa and cleanup skills are done for this version. `TODO.md` has no serious problem.
2. Build the zip: `python tools/build_zip.py`. It writes to `dist/`, which stays out of the repository, and prints the SHA-256.
   Put that SHA-256 in `TEST-RESULTS.md`. Building again makes a new release that needs testing again.
3. Test that zip (qa skill, steps 2 to 4).
4. `python tools/check.py --release`. Here "NOT RUN" counts as a failure.
5. After the yes: commit, tag `v` + the version, push, and create a GitHub release with the zip attached. Copy the text from `CHANGELOG.md`, and
   the list of what was not tested from `TEST-RESULTS.md`.
6. Download the zip from the release page and compare its SHA-256. Open the README on the web and follow its first three steps.
