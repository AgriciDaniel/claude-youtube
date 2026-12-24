# Read the numbers

A direct answer to the creator's question, the biggest cause with the figures that show it, and at most five next steps.

## Inputs

| Input | Needed | Why |
|---|---|---|
| Studio numbers: screenshots, an export, typed figures, or a sign-in for the script | Yes | |
| The dates of the period, and of the one it is compared with | Yes, if it is about a rise or a fall | Decides whether a counting change lies in between |
| Engaged views beside views | Helps most | Views alone cannot be compared across the counting dates |
| The same numbers by traffic source, video and format | Helps | Shows where a change comes from |
| The question behind it, and what changed on the channel then | Helps | |

If the user is signed in, use the script and ask only for what it lacks. If there is one screenshot and nothing else, read it, answer what it can answer, and name the one report that would settle the question.

## Read

- [analytics-guide](../references/analytics-guide.md): everything up to Channel health.
- [algorithm-guide](../references/algorithm-guide.md): Judge a video fairly, When views fall.
- With a retention graph: [retention-scripting-guide](../references/retention-scripting-guide.md), Retention graph patterns.
- With click rates: [thumbnail-ctr-guide](../references/thumbnail-ctr-guide.md), Reading click rate.
- With income: [monetization-guide](../references/monetization-guide.md), Estimate ad income, and What changes on 1 February 2027 for a partner.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: 1 `dataforseo_labs_google_keyword_overview` (`keywords`: 10) for the terms of the videos in question; 3 `serp_youtube_organic_live_advanced` (`block_depth`: 20) for one term each, to see whether the videos appear.

## Steps

1. **Check the dates first.** Do the two periods lie on different sides of 24 to 27 August or 16 November 2026, or does one contain such a day? YouTube names both 24 and 27 August, so a period that begins or ends on one of these four days is not clean. Write the answer down, by date, before any other reading. If the dates are unknown, ask; if nobody answers, treat every view comparison as unsafe.
2. **Get the numbers.**
   - Signed in: `fetch_channel_data.py` gives the video IDs, then `fetch_video_analytics.py` with those IDs, `--daily --traffic-sources`. Run it once for each period, with `--start` and `--end` (YYYY-MM-DD). The last day can be three days ago at the latest, and YouTube may not have it yet.
   - Read `last_day` in each result. If `confirmed` is false for a period that ends on that latest day, move the first and the last day of both periods one day earlier and run both again. Do this only once: if the day is still not confirmed, keep the dates and give the `reason` in the answer. Do not move for an older period; give the `reason`.
   - After a move, repeat step 1 with the new dates before you go on. A move can put 16 November or a day in August into a period that was clean before.
   - Reports by video and by source are sums or averages over the whole range. Never subtract two ranges to get a third: that is wrong for averages.
   - The script counts only the videos you name, up to 200. Call the sum "these videos", not "the channel", if there are more. For the channel itself run it with `--channel` instead of the IDs; long videos and Shorts are then together. Run long videos and Shorts apart.
   - Impressions, click rate, revenue and the retention graph come from the user.
3. **Compare like with like.** The same number of days and the same weekdays, the same format, videos of similar length and age. A period with a big hit in it is no normal one: show the result with and without it. For seasonal topics, the same weeks of last year are the better comparison.
4. **Use engaged views** for the trend, for rates and for money. If the user has only views, say what follows and what does not:
   - Shorts were already counted from the first moment, so only the November date touches them.
   - A rise across a date may be the new count, in part or in full. Whether the audience grew cannot be concluded.
   - A fall is not explained by the change, because both changes only add views. The real fall may be larger than it looks.
   - Likes or subscribers per view fall by themselves when more views are counted.
5. **Find where the change sits.** Split the difference by traffic source, by video and by format: before, after, difference, and share of the total difference. The biggest share is the place to explain. Then follow it down: fewer impressions, lower click rate, shorter watching, fewer uploads, one video that faded.
6. **Name the cause, and how sure it is.** The figures show where; the reason is often an inference. Say "shown" or "likely", and what would disprove it.
7. **Choose the steps.** At most five, fewer if fewer are justified, ordered by the size of the problem they address. Run `date` for the days to look again, and leave time for enough data: a week or more after a new title or thumbnail, several uploads for a change in scripts.

## Output

1. **Answer:** two to four sentences on the user's question, with the main figures and how sure it is.
2. **Period and counting:** both periods with dates, the counting change between them or "none", and which measure is used. If the periods were moved: the dates asked for, the dates used and the reason. If a last day is not confirmed, say that the period may be short.
3. **Biggest cause:** a table with before, after, difference and share of the total difference, and one paragraph.
4. **Funnel:** impressions, click rate, engaged views, average view duration, average percentage viewed, each with the channel's own normal beside it. Name one weak step. A missing row says "not provided".
5. **Traffic sources:** share now and before, and what moved. Over the guide's single source limit, name it as a risk, not as a fault.
6. **Videos above and below normal:** each with its distance from the median of its format, and the likely reason. One video is a hint, not a pattern.
7. **Retention:** only with a graph. Pattern name, time, what happened there, one change.
8. **Income:** only with revenue figures. Own RPM worked out as the guide says, long videos and Shorts apart. No niche average.
9. **Next steps:**

| # | Do this | Because (figure) | Watch | Value now | Look again on |
|---|---|---|---|---|---|

Leave out sections 4 to 8 for which nothing was supplied, and list them in one line at the end with the Studio report that holds them.

## Check before you deliver

- [ ] The two counting dates were compared with both periods as they were used, also after a move, and the result is in the text by date.
- [ ] No statement about growth or loss across those dates rests on views alone.
- [ ] The differences by source or video add up to the total, or the text says what is missing.
- [ ] The first lines answer the question that was asked.
- [ ] No more than five steps, each with a figure, its value now and a real date.
- [ ] No outside average and no fixed limit is used as a pass mark.
- [ ] Listed as not checked: reports not seen, videos not included, and causes that are only likely.
