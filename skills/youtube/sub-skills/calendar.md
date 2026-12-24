# Content calendar

A month of uploads on real dates that fits the creator's hours, with a title, a brief and work deadlines for each video.

## Inputs

| Input | Needed | Why |
|---|---|---|
| Month or dates | Yes; otherwise the next full month | |
| Pillars or topics, from `strategy` or the user's own list | Yes; with a subject only, propose two or three and mark them as proposals | |
| Uploads per week, or hours per week and per video | Yes, one of them | The calendar must be possible |
| Days off, launches, events, videos already finished | Helps | |
| Studio report "When your viewers are on YouTube", and time zone | Helps | The only basis for a publish time |
| Country of the audience | Helps | For holidays |
| Monthly CPM of last year from Studio | Helps | The only basis for a season in ad prices |

If neither rhythm nor hours are known, plan one long video a week, and say that it is an assumption.

## Read

- [algorithm-guide](../references/algorithm-guide.md): Upload rhythm and publish time; Hype for a channel that qualifies.
- [repurposing-guide](../references/repurposing-guide.md): Content mix, Series, shows and playlists.
- [seo-playbook](../references/seo-playbook.md): Titles.
- [analytics-guide](../references/analytics-guide.md): the season paragraph in "RPM and CPM", only if income matters this month.
- [shorts-playbook](../references/shorts-playbook.md): From a Short to a long video, Cutting Shorts from long videos, if Shorts are planned.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: 1 `kw_data_google_trends_explore` (`keywords`: 5) for the topics with a season.
- The one template for this type of channel, as SKILL.md lists them.

## Steps

1. **Print the real month.** Run `date`, then this with the year and month, once for each month in the range:

```bash
python3 -I -c 'import calendar, sys; print(calendar.TextCalendar(0).formatmonth(*map(int, sys.argv[1:3])))' 2027 2
```

2. **Add fixed dates.** The user's own first. Look up holidays and events that move from year to year with the current year, and give the source; do not date them from memory. If the creator is in the Partner Program and the range touches 31 January 2027, enter the task from "What changes on 1 February 2027" in [monetization-guide](../references/monetization-guide.md).
3. **Check the hours.** Uploads times hours per video, plus Shorts, against the hours available. If it does not fit, plan fewer uploads and say so. The first upload comes no earlier than the work for it can be done.
4. **Place the videos.** Dated topics first, each early enough that viewers can still use it. Then the lasting ones, pillars spread out. Keep one finished lasting video as a reserve, or plan the week in which it is made.
5. **Fill in each video.** Ideas come from the user's list, their data or `ideate`. Check their existing titles, if known, for repeats.
6. **Set times** only from the creator's report. Without it, write "same time each week, your choice": publish time is not known to change the long-term result, so do not present a weekday as better.
7. **Plan Shorts** from a long video only where it holds a moment that stands alone. With the long video not yet filmed, name the planned moment and mark it as "after the cut". Set the Related video on each.
8. **Work back from each date** to script, filming, editing, thumbnail and upload.

## Output

1. **Month at a glance:** dates, number of long videos and Shorts, hours needed and available, fixed dates, assumptions.
2. **Grid:** one row a week, Monday to Sunday, with the day of the month in every cell and the video number where one goes out. Days outside the month stay empty.
3. **Videos,** one block for each:
   - number, weekday and date, time or "your choice", format, pillar;
   - working title, and one alternative built on another idea;
   - where viewers meet it: search, Home, suggested or Shorts feed;
   - what the viewer gets, in two sentences, and what only this creator adds;
   - thumbnail idea in one sentence, first line or picture;
   - lasting or timely; for a timely one the last day on which it still makes sense;
   - hours.
4. **Balance:** counts by pillar and by lasting and timely. If a late week would make several videos useless, swap one.
5. **Shorts:** which long video, which moment, day, Related video.
6. **Season:** events with the day the video must be out. Ad prices only from the creator's own figures of last year; otherwise one line that says they are not known for this channel.
7. **Work plan:** by week: write, film, edit, publish, with deadlines and the reserve.
8. **After the month:** what to look at, on which day, and what would change the next month.

## Check before you deliver

- [ ] Every weekday and date in the grid, the blocks and the work plan matches the printed month.
- [ ] The number of videos in the grid equals the number of blocks and the total.
- [ ] The hours needed are within the hours available, or the gap is named.
- [ ] Every event has a source, and its video comes out before it.
- [ ] No publish time without the creator's report, and no weekday called best.
- [ ] No claim about ad prices in this month without the creator's figures.
- [ ] Listed as not checked: search volume of the topics, unless a keyword file gave it (trends from DataForSEO are relative, not a number of searches), existing videos not seen, events that may move.
