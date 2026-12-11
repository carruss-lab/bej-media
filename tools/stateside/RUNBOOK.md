# Stateside: how to make and publish an edition

Stateside is BEJ's U.S. business bulletin for The Boardroom Feed (24/7 YouTube stream on the Lightsail server
bej-boardroom-feed). Two editions a day, 6 AM and 6 PM Arizona time. The server picks up whatever
`videos/stateside/latest.json` points to, so publishing = pushing the files below.

## Standard (from the publisher, Dec 9, 2026): enterprise level, people are watching. No mistakes.

## Steps
1. Setup: clone `carruss-lab/the-six` (for its `.env`, which holds CARTESIA_API_KEY; source it, never print it or
   copy it anywhere) and `carruss-lab/bej-media` (push). Read `videos/stateside/latest.json` and the last
   `edition.json` so you know what already aired.
2. Gather: BEJ data via The Black Executive Journal MCP tools: `get_deals` with country US, CA and MX (newest first),
   `search_journalism` for U.S. Black business, and `get_leadership_changes`. A story qualifies only if it is about
   business (deals, funding, banks, companies, jobs, policy that affects Black business) in the U.S., Canada or
   Mexico. Fetch each story's linked sources and use only facts they state. Never invent or estimate.
3. Decide: EVERY run publishes a new edition dated today. An edition dated an earlier day must never stay on air
   (the title card shows the date). Lead with stories that are new or updated since the last edition. If there are
   fewer than 3, fill with the most recent earlier stories from the last 14 days, re-checked against their sources
   today and worded as still-current context (no "today" or "just announced" for older news). Re-voice everything
   with today's date. Only if fewer than 2 qualifying stories exist in the last 14 days: do not publish and send a
   PushNotification saying Stateside had too little U.S. news to publish.
4. Write `edition.json` (format: `tools/stateside/example-edition.json`):
   - one `title` segment to open ("This is Stateside, Black business across America, for <weekday>, <month> <day in words>."
     then a one-sentence preview), one `story` segment per story, one `title` segment to close
     ("That's Stateside, from The Black Executive Journal. We'll be back with the next edition.").
   - each story has 2 or 3 `parts` (spoken, one continuous read) and one card per part.
   - Spoken text: numbers and years in words; acronyms dotted (H.B.C.U., F.D.I.C., A.I.) so they are read as letters;
     no time-of-day words (no "this morning", "tonight"): editions air all day. Natural, spoken sentences.
   - Cards: NO COLONS anywhere (use commas or "and"); headline up to 3 lines, meta up to 2; `src` names the outlet
     and month; city line in caps style is applied automatically.
5. Build: `python3 tools/stateside/make_edition.py edition.json out/`. It rejects digits, undotted acronyms,
   time-of-day words and colons. Fix and rerun until it passes.
6. Check before publishing (all must pass): read `out/transcript.txt` against the script word by word (names,
   numbers, acronyms said correctly); look at every card in `out/cards/` (no cut-off, crowded or wrong text, no
   colons); every fact traces to a source you fetched today.
7. Publish: copy `out/stateside.mp4` and `edition.json` to `videos/stateside/<YYYY-MM-DD>-<am|pm>/`, add
   `meta.json` {"title": "Stateside | <weekday> <Mon> <D>, <YYYY>", "stories": [headlines], "posted": true}, then set
   `videos/stateside/latest.json` to {"id": "<YYYY-MM-DD>-<am|pm>", "path": "videos/stateside/<id>/stateside.mp4",
   "title": <same title>}. Commit and push to main.
   Never put Stateside under `videos/YYYY-MM-<slug>/` or name a file `*-16x9.mp4`: those air on the other stream.
8. If anything fails and cannot be fixed, do not publish; send a short PushNotification saying what failed.
