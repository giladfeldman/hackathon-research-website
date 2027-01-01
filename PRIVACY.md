# Privacy

Without your yes, this kit sends nothing to us.

## The question at the start
The first time you start a hackathon of this course, a page on your own computer asks whether it may send short messages about how it
goes. Yes and No are equal, and neither is chosen for you. No answer means no. The messages show which steps fail, on which kind of computer, so that we can repair them. The hackathon works the same either way.
One answer counts for all hackathons of the course. After a yes we ask again only if what is sent changes; after a no we do not ask again. If you do not answer, the
question comes again the next time you start.

**Each message contains exactly this, and only the day it arrived is kept with it:**

| What | Example |
|---|---|
| what happened | `step_failed` |
| which hackathon | `many-analysts` |
| its version | `1.0` |
| the kind of computer | `windows-11` |
| first time or again | `first` |
| how many tries, roughly | `2-3` |
| which step, from our own list | `1.2` |
| the kind of error | `network` |
| the file and line of our own code | `start.py:120` |
| the free AI model, if the kit itself used it | `unknown` |
| how long it took, roughly | `6-15` |
| which version of this question you agreed to | `1` |

**Never:**
- your name, e-mail address, computer name or folder names
- what you write to the AI, or what it answers
- your answers, notes, data or manuscripts
- an identity number that could connect two messages

A copy of each message is saved on your computer in the folder `sent` just before it goes out, so you can read it. A message that did not arrive has a copy there too.

**Change your mind:** ask the AI in the kit to turn sharing off, or run `python share/share.py off`, or set `HACKATHON_SHARE=off`. Messages that were
already sent cannot be found again, because nothing in them points to you.

## Reports about a problem
When something breaks, the kit may offer to send a report. That is a separate question each time. You see the whole text first, and can
change or delete any part of it. Names, folder names, e-mail addresses and keys are taken out by the program before you see it, but a
program can miss one, and the report may show lines that the kit printed about your data. So please read it. We therefore do not call reports anonymous. You get a code. With that code you can
ask us to delete the report: `python share/share.py delete CODE`.

## Where it goes and how long
Messages are kept for 400 days and reports for 180 days, in a database in the European Union (Cloudflare). To reach it, the
message passes through Cloudflare's worldwide network, which sees your internet address in passing, as every website does. We do not
store that address. Only the course author can read the database. We use it to repair the hackathons, and may publish counts such as
"step 3 failed 12 times". These are counts of messages from people who said yes, not of people.

## Looking for a newer list of free models
At the start the kit fetches one small public file from GitHub, whatever you answered, to see which AI models are free now. Nothing about you or
your work is sent with it. GitHub sees your internet address, as with any page you open there. Without internet the kit uses its own list.
If this computer has the helper program `uv`, the start file uses it, and `uv` may download Python from its makers the first time.

## The AI service you use
The AI in the kit is a service of another company that you choose. It receives what you write to it and the files you let it
read, under its own terms. Do not give it unpublished manuscripts, personal data or anything confidential.

## Websites you build
If you make and publish a website with this kit, it sends us nothing about its visitors.

## Who is responsible, and your rights
Gilad Feldman (https://scirenity.com). You can take back your yes at any time, ask what we keep, and complain to the data protection authority of
your country. The AI in the kit is told not to answer the question for you. That is an instruction to the AI, not a lock.
