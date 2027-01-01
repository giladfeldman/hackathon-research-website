---
name: research-website-qa
description: Test this hackathon the way a learner uses it. Runs all checks, builds the zip, works through LEARN.md from that zip, and records honest results.
---
# Test it
1. `python tools/check.py --tests`. Fix the cause of each failure, never the check. A new check must be seen failing once.
2. Build the zip as described in the deploy skill, and unpack it in an empty folder with a space in its name.
3. Work through `LEARN.md` using only that folder. Do every step without the AI, then with a free model from `free-ai.json`. Compare each
   result with "You should see". Every place where you had to guess is a defect.
4. Break it on purpose: no internet, AI cut off halfway, a wrong file, start twice, stop and continue.
5. Look at every slide as a picture, and at each page in a phone-sized window.
6. Write the results in `TEST-RESULTS.md` with the right label. NOT RUN is a good answer; "should work" is not. An AI that plays a
   learner is a SIMULATED-LEARNER, never a person.
7. What you cannot fix now goes to `TODO.md` in plain words: who notices it, and what they can do meanwhile.
