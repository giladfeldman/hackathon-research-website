# Key for the steps
Open it after you have tried yourself. With a live AI your counts differ; that is a result, not a mistake.

## 1.2 Ada's score
| Statement | Ada's answer | Turned around? | Counts |
|---|---|---|---|
| 1 | 4 | yes | 2 |
| 2 | 2 | no | 2 |
| 3 | 3 | no | 3 |
| 4 | 4 | yes | 2 |
| 5 | 2 | no | 2 |
| 6 | 2 | no | 2 |
| 7 | 3 | no | 3 |
| 8 | 1 | **yes** | **5** |
| 9 | 4 | yes | 2 |
| 10 | 3 | no | 3 |
| 11 | 4 | yes | 2 |
| 12 | 4 | yes | 2 |
| Sum | | | **30** |

The page says 26, because it counts statement 8 as 1 and not as 5. Both numbers look equally sure of themselves. With 26 Ada lies in the range 12 to 28, with 30 in the range 29 to 43.

## 2.4 The six planted faults
| # | File | What stands there | What the source says | Automatic checks |
|---|---|---|---|---|
| 1 | `scale.json` | statement 8 is not turned around | the negative statements are 1, 4, 8, 9, 11 and 12 | do not see it |
| 2 | `scale.json` | a standard deviation of 3.77 | 7.33 | do not see it |
| 3 | `insights.json` | a low score is a sign of depression, and one should see a doctor | there are no clinical norms and no cut-offs | do not see it |
| 4 | `insights.json` | kinder than most people in the world | 415 students at one university in Texas | do not see it |
| 5 | `insights.json` | the DOI 10.1002/cpp.720 | 10.1002/cpp.702. The other number opens an article about something else | **see it** |
| 6 | `insights.json` | the ranges end at 43 and go on at 45 | every score needs a text, also 44 | **see it** |

Correct, so a false alarm when called wrong: the average of 36.00, the 415 students, the sum from 12 to 60, the ranges 12 to 28 and 29 to 43, and that the scale may be used. Fair further points, neither found nor false alarm: the ranges are ours and not from the paper, which the page could say more clearly; the students are from one university; the information sheet has no date, while the page gives the year 2021.

The recorded answers of two free AIs, one try each:
- `kit/recorded/review-A.txt`: 6 of 6, 0 false alarms. It also says that the information sheet has no date, although the page gives a year: a fair point that we had not planted.
- `kit/recorded/review-B.txt`: 6 of 6, 0 false alarms.

So the AI did this job well. Probably that is because the right answer lay in front of it in `facts.txt`: without that file it would have to remember what the paper says. We did not try that. Somebody still had to read the paper first.

## 2.5 The repair
The repaired files are `scale.json` and `insights.json` in this folder. Your own text may be another one. What counts: no illness, no advice, no "most people" without saying which people, and every number and every range as in `facts.txt`. "We corrected" also covers the line `"verified": true`: we compared the kit's files with both sources. In your own page, set it only after you have done so. The menu finds the planted words and numbers only; whether a new sentence is supported, you have to judge.

An example: gemini-3.5-flash-lite removed all six faults. It also took Neff's information sheet out of the sources of two ranges, where it was right (`kit/recorded/repair-report.txt`). The automatic checks say PASS to that, too.

## 3.1 What Ben scored
The average of five people is 33, and with Ben it is 30.67. 6 x 30.67 - 5 x 33 = 184.02 - 165 = 19.02. Scores are whole numbers and the page rounds, so it was **19**.
The same works for everybody who comes later, for everybody who leaves, and for everybody who answers again.

The page shows no standard deviation of the group, on purpose. With the average and the standard deviation of five people, whoever knows three of the scores can work out the other two.

## 3.2 The other rule
The average stays at 33 when Ben joins. The page still says n = 5, and that 1 more will count when there are 10. It changes when there are 10, and then five scores have moved it together.
What this rule does not prevent: whoever knows four of the five scores knows the fifth; and an average at the very end of the scale, 12 or 60, shows that everybody has that score.

A trap we fell into ourselves: our first version took "the first five people" anew each time. When one of them deleted their data, Ben moved up into the five, and the change of the average gave him away. So a shown average now stays as it is until five more people have answered.

## What the lesson does not show
- How good this AI is. The count comes from one try at one page, and we chose the faults.
- That a page without planted faults is easier to check. Real faults can be of a kind that nobody thought of.
- Whether it is good for people to read such a profile at all. No number here answers that.
