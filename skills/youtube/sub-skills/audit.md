# Channel audit

A graded look at the creator's own channel: what holds it back, three fixes in order, and a plan for 30 days.

For a channel that belongs to somebody else, use `competitor`. For one question about numbers ("why did views drop"), use `analyze`.

## Inputs

| Input | Needed | Why |
|---|---|---|
| Channel address or handle, or a pasted list of videos with date, length and views | Yes | |
| Main goal: reach, income, authority or community | Helps | Decides the order of the fixes. Without it assume reach |
| Studio, last 90 days: engaged views, impressions, click rate, average percentage viewed, traffic sources, long videos and Shorts apart | Yes, for a grade on performance | Nothing public shows them |
| Partner Program status, Earn tab numbers, country, income streams in use | Yes, for a grade on monetisation | |
| Screenshot of the channel page | Helps | The only way to judge thumbnails and the page |

Ask once for the Studio and Earn tab numbers. If they do not come, go on: two parts stay without a grade, and the report says which screens would fill them.

## Read

- [algorithm-guide](../references/algorithm-guide.md): Judge a video fairly, Upload rhythm and publish time.
- [seo-playbook](../references/seo-playbook.md): Titles, Descriptions, Chapters.
- [analytics-guide](../references/analytics-guide.md): Compare periods across the changes, Read the funnel, Traffic sources, Channel health.
- [monetization-guide](../references/monetization-guide.md): What changes on 1 February 2027, Work it out for this creator, What blocks monetisation.
- [repurposing-guide](../references/repurposing-guide.md): Series, shows and playlists, and Content mix.
- With a screenshot or a creator on camera: [thumbnail-ctr-guide](../references/thumbnail-ctr-guide.md), Design checklist and Faces.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: 1 `kw_data_google_ads_search_volume` (`keywords`: 50) for the words in the channel's titles; 3 `serp_youtube_organic_live_advanced` (`block_depth`: 20) for one core term each.
- The one template for this type of channel, as SKILL.md lists them.

## Steps

1. **Fetch the channel** with `fetch_channel_data.py --videos 50`. If the oldest video returned is younger than 90 days and `more_available` is true, ask for more. Save it with `--output FILE`. Its limits: descriptions are cut at 200 characters, tags and playlists are missing, and thumbnails are only addresses. Hidden subscribers are "not available"; ask for the size.
2. **Fetch private numbers** if the creator is signed in: `fetch_video_analytics.py` with those video IDs, `--days 90 --traffic-sources`, long videos and Shorts in separate runs. That covers only the videos you name; a run with `--channel` instead of the IDs gives the totals of the channel. Neither has impressions, click rate or revenue. Take those from the user.
3. **Find the channel's own normal.** Run `channel_numbers.py` on the saved file. It gives the median for each format and how far each video lies from it. Compare videos of similar age. Views of videos from before and after the counting dates are not like for like; engaged views are.
4. **Work through the four parts** below. Do this in one session. Only when more than about 30 titles and descriptions must be read closely, give that reading to one reading agent, with the brief in [competitor](competitor.md) and this goal: "Sort the titles by topic and promise. Count those that do not say what the viewer gets, and list their ids."
5. **Grade** each part that has data, by the table under it.
6. **Choose three fixes.** Rank them by how many of the channel's views or how much income the problem touches, then by effort. A missing Partner Program step with a deadline comes first.

| Part | Look at | Needs for a grade |
|---|---|---|
| Search and packaging | Do titles say what the viewer gets, early? Do the first lines of the description help? Which topics lie above the channel's median, and which below? | The video list. Full descriptions, chapters and thumbnails only if the user shows them |
| Performance | Where viewers are lost: impressions, click rate, opening, middle. Largest traffic source. Share of the top 3 videos | Studio numbers or the analytics script. Public views alone give an order of videos, not a grade |
| Content | Is it clear who the channel is for? Do topics lead to each other? Formats that work here, series, balance of lasting and timely topics. Upload rhythm only as something the creator can or cannot keep up | The video list |
| Monetisation | Tier now and on 1 February 2027, terms accepted, streams open but unused, risks in "What blocks monetisation" | Status and Earn tab numbers |

| Grade | Meaning (our judgement, not a YouTube score) |
|---|---|
| A | Nothing found that should change now |
| B | Works; fixes on some videos |
| C | One problem returns on most videos, or an open source of views or income is unused |
| D | A problem stops this part from working, for example income blocked by a policy |

A reason names videos and figures from this channel: "4 of the 5 weakest videos name no result in the title". It never compares with a fixed percentage. The overall grade is the middle one of the graded parts, the weaker of the two middle ones if they are even in number, and says "from 3 of 4 parts". With only one graded part there is no overall grade.

## Output

1. **Deadline:** only if one applies. For a channel in the Partner Program, the terms and the Shorts minimum from the guide, with their dates. For a channel on its way to the ads tier, the threshold that applies when it gets there.
2. **Summary:** three sentences. The strongest asset, the biggest brake, the change to make first.
3. **Score card:** part, grade or "no grade", the reason with its figures, what data it rests on. Then the overall grade.
4. **Top 3 fixes:** for each the problem with its evidence, the exact steps on named videos, and the figure that shows whether it worked, with its value today. No forecast of growth.
5. **30 day plan:** a table by week with dates, up to three tasks each, that fits the hours the creator has. Week 4 looks at the figures again.
6. **The four parts in detail:** findings with video titles and numbers, also what works and should stay. For a creator on camera, one line on likeness detection with what it asks for.
7. **Not checked:** each missing part, and the Studio screen that would answer it.

## Check before you deliver

- [ ] Every grade has a reason from this channel's data, and no part without data has one.
- [ ] Shorts and long videos are never compared with each other.
- [ ] No fixed limit for click rate or watch time, and no lower grade for upload rhythm alone.
- [ ] Every hidden or missing count reads "not available", not 0.
- [ ] Each fix names videos and a figure to watch; no table of future views, subscribers or income.
- [ ] The number of videos read and their dates are stated.
- [ ] Listed as not checked: thumbnails nobody saw, full descriptions, playlists, and every Studio number the user did not give.
