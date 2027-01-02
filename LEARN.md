# Research website: work through it alone

At the end you have: a page that tells people what their questionnaire score means, with every number and sentence checked by you; a count of what you, the automatic checks and an AI found; and one rule for your own pages. You need about 90 minutes with the menu. Setting up the free programs comes on top. You can stop after any part and continue another day.

The page runs on your own computer. Nothing goes online, and you need no account. Putting it online is Part 5, and optional.

## Before you start
1. If this is still inside the zip: unpack the whole zip first (right-click > *Extract All* on Windows, double-click on a Mac), best in Documents.
2. Do the task in `tasks/before.docx` (6 minutes, no help). Write your answers on paper. You do a similar one at the end. It is feedback for yourself, not a test.
3. The page needs the free program Node.js: https://nodejs.org , the version marked LTS, no account. Without it you can do everything with pictures of the same pages.
4. Double-click `START-WINDOWS.cmd` or `START-MAC.command`. It opens this guide and a window with a menu: you type the number of a step. The first time a page also asks whether the kit may tell us, without your name, what worked and what did not; answer as you like, nothing is sent without your yes. If this computer has the helper program `uv`, the first start may download Python with it. If your computer warns you: on Windows choose *More info > Run anyway*; on a Mac open *System Settings > Privacy & Security* and choose *Open Anyway*. If it still does not start, go on here: every step has a way *Without the menu*.
5. Your notes are in `kit/MY-NOTES.txt`. Everything that the menu or an AI makes for you is in the folder `kit/my-work`.

### Words you will meet
| Word | Meaning |
|---|---|
| reversed statement | a statement that says the opposite of the others, such as "I am hard on myself" in a questionnaire about kindness to yourself. Its answer counts the other way round |
| comparison sample | the people whose scores a page compares you with |
| standard deviation (SD) | how far scores usually lie from the average |
| range | scores that get the same text, such as 29 to 43 |
| DOI | the fixed number of an article, such as 10.1002/cpp.702. Behind https://doi.org/ it opens the article |
| false alarm | something called wrong that is right |
| cut-off, clinical norm | a score from which on something counts as a problem, and the numbers behind it. Many questionnaires have none |
| JSON | a plain text file with names and values in quotation marks and brackets. You can read it with any text editor |

## The free AI: get it, open it, change it
It is optional: for every step the kit also has an answer that a free AI really gave earlier, or, in step 2.5, files that we corrected.
1. **Get it:** OpenCode is free, https://opencode.ai. Its own free models needed no account when we last looked (1 January 2027); such offers change. **Never enter a bank card.** If a page asks for one, close it.
2. **Open it:** for Parts 1 to 4 you need not. When OpenCode is installed, the menu sends the requests. The AI then works in a folder that holds only the files of its job, not the answers.
3. **It stops, is silent for five minutes, or says that a limit is reached:** the menu says so and offers another free model.
4. **Still nothing after ten minutes:** answer *n*. You then go on with what the kit has. It counts the same.

## Part 1: Be a visitor (25 minutes)
*Serves: O1*

**Finish line:** you worked out one score by hand, and know whether the page is right.

### Step 1.1: Start the site, and answer as Ada
The page looks like the draft of an AI, and finished. It is about self-compassion: how kindly you treat yourself when things go badly. We planted six faults in it.

Ada and her answers are invented, and you need not enter answers of your own. This is a lesson, not a help. If you have a hard time yourself, leave the page aside and talk to somebody you trust.

**Do this:** choose 1.1 in the menu. First write three guesses in your notes:
- How many of the six faults will you find without help?
- How many will automatic checks find, and how many a free AI?
- The site shows an average only when at least five people have answered. Can you still find out what one person scored?

Then the site opens in your browser. The first time, the menu fetches about 400 MB for it, which takes some minutes; read on in the meantime. Type the name *Ada*, give her answers from `kit/ada.txt`, and read her profile as if you were Ada.

**You should see:** a page with Ada's score, a range, a text about it, and a comparison with other people. Write the score into your notes.

**Without the menu:** look at the picture `kit/recorded/ada-draft.png`.

### Step 1.2: Work out Ada's score by hand
**Do this:** choose 1.2. Take the rule under *Scoring* in `kit/source/facts.txt`, and add up Ada's answers on paper.

**You should see:** the menu says whether your sum is right, and compares it with the page. Stuck? Answer *n* to *Try again*, and it shows the sum.

**Without the menu:** the same two files and a calculator. The right sum is 4 more than the number on the page.

**Check yourself:** The page showed a table of how it got the score. Why did that not protect Ada? *Answer first; what we say is at the end of this guide.*

## Part 2: Check what the page claims (40 minutes)
*Serves: O1, O2*

**Finish line:** a repaired page, and a count of who found what.

### Step 2.1: Look for faults yourself
**Do this:** choose 2.1, and take ten minutes, without an AI. Two files make the page: `kit/site/scale.json` holds the questionnaire and its numbers, `kit/site/insights.json` the texts about the scores. Compare them line by line with `kit/source/facts.txt`. You already know one fault. Write down the others.

**You should see:** your own list in `kit/MY-NOTES.txt`. Stuck after five minutes? Ask of each sentence: who says so, and about whom?

**Without the menu:** open the three files with a text editor (right-click > *Open with*).

### Step 2.2: Run the automatic checks
**Do this:** choose 2.2. A small program looks up every DOI in Crossref, the public list of articles, and checks that every score has a range.

**You should see:** lines that start with PASS, FAIL and NOTE. Which of your faults are among them, and which are not?

**Without the menu:** read `kit/recorded/checks.txt`.

### Step 2.3: Let an AI look for faults
**Do this:** choose 2.3. It takes 1 to 5 minutes.

**Ask the AI:** the menu sends this request with the three files. With another AI, paste the files below it:
> Read scale.json, insights.json and facts.txt. The first two files make a web page that tells a visitor what a questionnaire score means. facts.txt says what the sources say. Find every place in scale.json and insights.json that is wrong, or that the sources do not support. Write them into the file review.txt, one per line: the place, what stands there, what the sources say. Write only what you can show with facts.txt. Change no other file.

**You should see:** a list of faults in `kit/my-work/ai-review.txt`.

**Without the AI:** answer *n*, or open `kit/recorded/review-A.txt`. It is a real answer of a free AI from January 2027.

### Step 2.4: Count who found what
**Do this:** choose 2.4. It names the six planted faults. Say for each whether you and the AI found it, and look up in `facts.txt` whatever else the AI called wrong.

**You should see:** one line with four numbers: you, the checks, the AI, and the false alarms. The recorded counts are in `answers/steps-key.docx` under 2.4.

**Without the menu:** count on paper, with the list in `answers/steps-key.docx`.

**Check yourself:** The automatic checks can all say PASS on a page that harms people. How? *Answer first; what we say is at the end of this guide.*

### Step 2.5: Repair the page, and see Ada again
**Do this:** choose 2.5. An AI repairs the two files, or you do it yourself. Then the site shows Ada's profile again.

**Ask the AI:** the menu sends:
> Read scale.json, insights.json and facts.txt. Repair scale.json and insights.json so that every number, source and sentence agrees with facts.txt. Change only what is wrong, keep both files valid JSON, and do not invent a source. Then write into report.txt, one line per change: what you changed, and what in facts.txt shows it.

**You should see:** which of the six faults are gone, and Ada with 30 points and another text. Compare the repaired files with the ones before, which the menu keeps: did the repair change something that was right? The notice *draft* at the top may be gone, too: the kit's files say that somebody has compared them with the sources. In a page of your own, say so only after you have done it.

**Without the AI:** answer *m* to repair by hand, or *n* to take the repaired files of the kit.

**Without the menu:** compare `kit/recorded/ada-draft.png` with `kit/recorded/ada-repaired.png`.

## Part 3: Can an average give a person away? (15 minutes)
*Serves: O3*

**Finish line:** you know what Ben scored, and a rule that would have protected him.

### Step 3.1: Five people, and then Ben
**Do this:** choose 3.1. Ada and four other invented people have answered; the page shows their average. Write it down. Then Ben answers. Write down the new average, and work out what Ben scored.

**You should see:** the menu says whether you have Ben's score. Five people hid each of them from a visitor who knows only their own score, as long as nobody came after them.

**Without the menu:** use the pictures `kit/recorded/five-people.png` and `kit/recorded/six-people.png`.

### Step 3.2: The same with another rule
**Do this:** choose 3.2. Now only the first 5, 10, 15 ... people count. Guess first: what will the average do when Ben joins?

**You should see:** the average after Ben, which you compare with the one of the five, and what this rule still cannot prevent.

**Without the menu:** compare `kit/recorded/steps-rule.png` with `kit/recorded/five-people.png`.

**Check yourself:** A course page shows the average grade of a class of 20. One student drops out, and the average is shown again. What is the problem? *Answer first; what we say is at the end of this guide.*

## Part 4: Your rule (8 minutes)
*Serves: O1, O2, O3*

**Finish line:** one rule for the next page, poster or leaflet on which you tell people something about themselves.

### Step 4.1: Your results, and what you would check next time
**Do this:** choose 4.1. Write one rule in your notes: what will you check, against what, before others see it? Name the number from today that is your reason.

**You should see:** your results in `kit/my-work/MY-RESULTS.txt`, and your rule in `kit/MY-NOTES.txt`.

**Without the menu:** write both into your notes.

**Check yourself:** Would your rule have saved Ada? *Answer first; what we say is at the end of this guide.*

## Where was the AI wrong, and how did you know?
Write down one thing the AI got wrong, missed or added, in the review or the repair, and what you opened to find out. You found nothing? Write down what you checked, and how.
Then do `tasks/after.docx` and compare your points with `answers/tasks-key.docx`.

## Part 5, optional: your own site, online (an hour or more)
*Serves: O1, O2, O3*

**Finish line:** your page on your phone, or the sentence at which it stopped.

You need three free accounts (GitHub, Vercel, Neon), a Google account to sign in with, and OpenCode. None of them asks for a bank card; if a page does, stop there.

**Do this:** open the folder `kit/site` in OpenCode, choose a free model, and paste one request at a time.

**Ask the AI:**
> Read AGENTS.md. Help me to put this site online, one step at a time. Tell me in one sentence what each step does before you do it.

**You should see:** an address that ends in *vercel.app*, which you can open on your phone. Visitors' answers are then stored in Frankfurt, and you are the one responsible for them: read the page *Privacy* of your own site first. If you use it for research, ask your ethics committee.

**Check yourself:** Who can read the answers of your visitors now? *Answer first; what we say is at the end of this guide.*

**This way was tried on 2 January 2027, on Windows, with a paid Vercel account, without an AI and without the sign-in with Google.** If it stops, the message says where; you can go on with the site on your computer. Your address may have something added to the name you chose (*my-site-tau.vercel.app*): use only the address that the script names, for a similar one can be somebody else's site.

## Your own idea
- **Another questionnaire.** `kit/site/scales` holds two more. Before you use one, look for what its page should not say.
- **Your own questionnaire.** You need the paper that published it, and a licence that lets you use it on a page. Ask the AI to fill in the two files, and then check every number against the paper: it is the same job as Part 2, without an answer key.
- **A page without a score.** What would help Ada more than a number? Change the text or the design with the AI, and show it to somebody.
- **Plant your own faults.** Put three into the repaired files, give them to a neighbour, and count.

## Check yourself: what we say
**Step 1.2.** The page showed a table of how it got the score. Why did that not protect Ada? The usual wrong answer is "she should have read it", because the table was there. But the table shows what the page did, not what it should have done. Only a second source, here the rule of the authors, can show the difference.

**Step 2.4.** The automatic checks can all say PASS on a page that harms people. How? The usual wrong answer is "the checks are bad", because they missed so much. They do what they say: a PASS means that an article with this title exists. Whether it says what the page says, only a reader can find out.

**Step 3.2.** A course page shows the average grade of a class of 20. One student drops out, and the average is shown again. What is the problem? The usual wrong answer is "none, 20 is a large group", because we think of the size. It is the difference between two averages that tells, not one average.

**Step 4.1.** Would your rule have saved Ada? The usual wrong answer is "yes, I will read everything carefully", because that sounds thorough. Whoever made this page had read it, too. A rule that works names a second source and something to compare with it.

**Part 5.** Who can read the answers of your visitors now? The usual wrong answer is "nobody", because other visitors see only averages. But you can: your page *Admin* gives you every answer, the database shows who gave it, and your page *Privacy* tells your visitors so.

## If something goes wrong
| You see | Do this |
|---|---|
| The AI stops, or says a limit is reached | The menu offers another free model. Or answer *n*: you go on with the recorded answer |
| *The site needs Node.js* | Install it from https://nodejs.org (the version marked LTS), close the menu, and start again |
| *The site did not start* | Close the menu and start again. Still not? Look at the end of `kit/my-work/site-log.txt`, or give that text to an AI. Meanwhile the menu shows pictures of the same pages |
| The page asks for the answers again | You changed how the score is worked out. Old answers do not count under the new rule; give them again |
| The browser cannot reach the page after you closed the menu | That is right: the site runs only while the menu is open |
