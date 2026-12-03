# Where the retired-line Shorts were coming from

## Answer

The Base44 workflow **"Ramu Ka Gaon Daily Shorts"** — a scheduled workflow, not GitHub,
not the vidkit repo, not a cron job, not the uploaded AI Studio files.

## Evidence

Channel upload timestamps (UTC), from the uploads playlist:

| Uploaded | Video | Title at the time |
| --- | --- | --- |
| 2026-12-02 00:20 | i04qgGWV6-E | retired-line Short |
| 2026-12-03 00:20 | PSVCE_Wrbjs, 3uaX1B8jUvA | retired-line Shorts (two at once) |

00:20 UTC = 05:50 IST, the same instant on two consecutive days: a daily schedule, and it
posted two at a time — exactly the two-per-day rule that workflow carried.

The workflow was archived at 05:58 IST on 3 Dec, eight minutes after the last run. Nothing
has uploaded since (verified against the uploads playlist at 07:10 IST).

## Ruled out

1. GitHub Actions: vidkit has only `ci.yml` (push/PR, tests only); kathasutra-reels has only
   the Pages build; axon-voice-agent has only the APK build. No scheduled upload job anywhere.
2. Sandbox: no crontab, no upload process.
3. Uploaded AI Studio files: they contain the skill text only, no `videos.insert` code.
4. Base44 backend functions: none exist.
5. Remaining workflows: only "Daily YouTube Short Upload" and "Daily UAE Product Research",
   both inactive.

## Current state of the channel (46 videos)

* 15 private
* 21 public still carrying the retired wording — blocked by YouTube quota 403
* 10 public and clean (horror titles)

## Scheduled finish

Workflow **"KathaSutra Quota Cleanup"** — one-time run at 2026-12-03T08:10:00Z (13:40 IST),
after the quota resets. It privates the 21, retitles the three old titles to Roman horror
packaging, applies the KathaSutra bio and keywords, then verifies and reports. It never
deletes a video.
