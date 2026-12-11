# The brand that wasn't there

How I noticed that one of our two brands had gone missing from the ad dashboards, proved it without any backend access, and kept pushing until it was fixed.

This is a case study from my traineeship at a home-textile company that sells on Amazon. Company and brand names are left out on purpose.

> **What's real and what's simulated.** The story, the screenshots and the numbers in them are real, shared with the company's permission and with names, IDs and internal code blurred. The Python in this repo is a simulation I wrote afterwards on made-up brands. None of the company's code or data is here, and that's on purpose.

## What I noticed

The company sells under two brands on Amazon, which I'll call Brand A and Brand B. Our internal ERP has a brand filter on its advertising screens.

One day I set that filter to Brand A on the search-terms screen and got nothing. Not low numbers. Nothing. Every single term sat under Brand B.

Brand A was definitely running ads, and its daily PPC report in the ERP looked normal. So the data existed. It just wasn't reaching four screens the PPC team works from: campaign performance, recommendations, search terms and placement.

## The awkward part

I was about two months into the job. I was the new trainee, I had no access to the backend that builds those screens every night, and the first answer I got was that the data couldn't be wrong.

Which is fair. "The new guy thinks the dashboard is broken" is not evidence. So I went and got some.

## Proving it from the outside

Those four screens read from four caches that a nightly job rebuilds. I couldn't see the job, but my browser could see what the job had produced. So I ran a short, read-only script in the browser console that asked each cache two things: when were you built, and what do you hold for each brand?

![Browser console output: Brand A missing from all four caches](console-proof.png)
<sub>5 November 2026. The script body, a document ID and company and brand names are blurred because they show internal details.</sub>

```
adGroup    built 2026-11-05 08:56 | Brand A: MISSING | Brand B: 4385 rows
srchTerm   built 2026-11-05 08:55 | Brand A: MISSING | Brand B: 9930 rows
targeting  built 2026-11-05 08:56 | Brand A: MISSING | Brand B: 3007 rows
placement  built 2026-11-05 08:56 | Brand A: MISSING | Brand B: 30 days
NIGHTLY    phase done | finished 09:25 | still waiting for 0 report(s)
LAST ERROR 06:49 Service Spreadsheets timed out while accessing document ...
```

Four things stood out:

1. The caches were built that same morning. This wasn't old data.
2. Brand B was in all four and Brand A was in none. So it wasn't a display bug. The data had never been written.
3. The job said "done" and was waiting on zero reports. As far as it knew, the night had gone fine.
4. The only error on record was a Google Sheets timeout from hours earlier. Nothing mentioned Brand A at all.

So the job had lost an entire brand and didn't know it. My reading was that Amazon had refused or failed Brand A's report requests, and the job had skipped them and carried on.

## Handing it over

I couldn't fix it myself, so I tried to make it as easy as possible for the people who could.

![The message I sent to the backend owner](teams-message.png)
<sub>Names blurred.</sub>

The message said what was broken and what wasn't, what the PPC team was seeing because of it, and three asks:

1. **Find the cause.** I attached a read-only probe they could run to see whether Amazon had refused or failed Brand A's four reports, and why.
2. **Refill today's data** so the team wasn't working half-blind.
3. **Stop it from happening quietly again**, with four changes to the nightly job: retry when Amazon throttles or errors, ask once more for a report that failed, keep last night's data for a brand that still doesn't arrive instead of writing the cache without it, and record what happened to each brand's report rather than only the last error.

That message didn't get a reply. I was new, it was long, and it said that a system people trusted was wrong. So I walked over and explained it in person. Then I explained it to the next person. I kept at it until it was picked up and fixed.

## Where it ended up

Brand A's data is back on all four screens. The [n-gram triage](https://github.com/vishesh-techy/amazon-ppc-ngram-triage) in my other case study runs on both brands, which it couldn't have done a few weeks earlier.

One honest gap: I had no backend access during any of this, so I can't show you the fix itself. What I can show is the evidence I gathered and exactly what I asked for.

## What I took from it

- A screen that loads is not the same as data that is complete. Count rows per brand, not just per page.
- A job that fails loudly gets fixed in a day. A job that fails quietly can run for a long time.
- Evidence travels further than opinion, especially when you're the newest person in the room.
- Raising an issue isn't finished when you press send. It's finished when someone has actually heard it.

## The simulation

`nightly_sim.py` recreates the failure and the fix plan on two made-up brands. A fake ads API fails every report for one brand. The naive job drops that brand without a trace. The guarded job, with the four changes I asked for, keeps last night's data, marks it stale and writes down why.

```bash
python nightly_sim.py   # see both jobs on the same bad night
pytest                  # 5 tests
```

```
Naive job on a bad night
adGroup    | Indigo Loom: MISSING | Marigold Home: 40 rows, $1,000
...
Guarded job on the same bad night
adGroup    | Indigo Loom: 40 rows, $1,000 (from 2026-01-01) | Marigold Home: 40 rows, $1,000
  ! adGroup: Indigo Loom is stale (from 2026-01-01)
```

No dependencies beyond Python 3.10+ (and `pytest` for the tests).

---

Vishesh Gyanchandani · [LinkedIn](https://www.linkedin.com/in/vishesh-gyanchandanii) · vigyan86@gmail.com
