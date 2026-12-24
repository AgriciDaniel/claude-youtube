# Ideas

Ten video ideas that rest on what this channel and its viewers have shown, in the order to make them, each with enough detail to begin.

## Inputs

| Input | Needed | Why |
|---|---|---|
| Channel, or its subject | Yes | |
| Recent videos with views, better with engaged views and watch time | Helps most | Shows what these viewers choose |
| What Studio shows: Trends tab, search terms, Audience tab; answers from Ask Studio | Helps | Searches and gaps that no public source shows |
| Questions from comments, customers or lessons | Helps | Ideas in the viewers' own words |
| Rival channels or their best videos | Helps | Shows what works nearby |
| Skills, access, equipment, hours for each video | Helps | An idea nobody can film is no idea |
| Topics to avoid, dates, keyword file | Helps | |

Take the channel's public videos with `fetch_channel_data.py` if there is a key. Ask the user to paste Studio's lists and Ask Studio's answers: this skill cannot open them. Pasted answers are ideas, not proof.

With a subject only, go on, but say in the first line that the ideas rest on public results and craft, not on the channel's data, and name the one report that would improve them most.

## Read

- [seo-playbook](../references/seo-playbook.md): Finding topics and search terms.
- [algorithm-guide](../references/algorithm-guide.md): What counts on each surface, Judge a video fairly.
- [analytics-guide](../references/analytics-guide.md): Compare periods across the changes, when videos from before and after August or November 2026 are compared.
- [monetization-guide](../references/monetization-guide.md): "What blocks monetisation", for a series, AI-made videos or a sensitive topic.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: 1 `dataforseo_labs_google_keyword_ideas` (`limit`: 50) from the niche; 1 `kw_data_google_ads_search_volume` (`keywords`: 50) for the candidates; 1 `kw_data_google_trends_explore` (`keywords`: 5) for the main ones.
- The one template for this type of channel, as SKILL.md lists them.

## Steps

1. **Find what worked.** Compare the channel's videos with its own median for the same format and a similar age. Name the two or three that stand out, and what they have in common: topic, form, promise. One video is a hint, not a pattern.
2. **Collect demand.** Studio's lists, viewers' questions, and results of `search_competitor_videos.py` (`--days` for what is recent), saved with `--output FILE`. Give those files to the reading agent, as SKILL.md says, and ask for topics, promises and questions left open, each with ids. `--flag-outliers` marks a video only when the result holds at least three from the same channel, so use it with `--channel-id` for one rival. For news, search the web with the current year (run `date`), and note the date of each source.
3. **Look for the gap.** What do the results leave out, get wrong or show only to experts? Check the channel's own list, so that no idea repeats a video it already has. If it could be a follow-up, say so.
4. **Write more ideas than needed and keep ten.** Each needs a reason for this channel's viewers, and something only this creator can add: a test, access, a view, a story. Drop ideas that any channel could make from a summary of others, and formats that repeat one template with new nouns.
5. **Mix on purpose:** some for search, some for Home, one or two follow-ups to what worked, at most two that depend on a date.
6. **Put them in order** by strength of evidence, fit with the channel, and effort. Give the order and the reason in words. Do not work out a score: the parts are not measured on one scale.

## Output

1. **What this rests on:** the data used with its dates, and what the channel's own videos show.
2. **Order:**

| Rank | Working title | Meets viewers in | Evidence | Effort | When |
|---|---|---|---|---|---|
| 1 | up to 100 characters | search, Home, suggested or Shorts feed | own data, viewers' question, rival's video, search result or our guess | low, medium or high | any time, or the date and why |

3. **Ideas:** for each of the ten, one short block:
   - what the viewer gets, and which viewer,
   - why this channel: the video, question or number behind it,
   - what only this creator adds,
   - the first line or first picture,
   - the thumbnail in one sentence,
   - format and rough length, compared with the channel's own videos,
   - first thing to do.
4. **Make first:** up to three, with the reason for the order. `script`, `hook` or `thumbnail` take over from there; `calendar` sets the days.
5. **Left out:** two or three obvious ideas that were dropped, and why.
6. **Demand:** what was measured and with which source. Search volume only from the user's file or DataForSEO, otherwise "not measured".

If the user asks about money, say which ideas suit a product, a sponsor or a membership and why, without figures, and point to `monetize`.

## Check before you deliver

- [ ] Ten ideas, or the number asked for, and no two that would make the same video.
- [ ] Every idea names its evidence, and "our guess" is written where that is all there is.
- [ ] No search volume, trend, view forecast or income without a source.
- [ ] Every idea says what only this creator adds.
- [ ] None repeats a video the channel already has, if its list was read.
- [ ] Every dated idea can still be made in time.
- [ ] Listed as not checked: Studio reports nobody pasted, demand for each idea without a figure from a keyword file or DataForSEO (which has no search volume for YouTube itself), and channels that were not looked at.
