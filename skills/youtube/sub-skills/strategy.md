# Channel strategy

Who the channel is for, what it makes, at which pace, and what to do and look at in the first 90 days.

## Inputs

| Input | Needed | Why |
|---|---|---|
| Subject, and what the creator knows, has done or has access to | Yes | The position rests on it |
| Viewer: one kind of person with one problem or interest | Yes; propose three if missing | |
| State of the channel: size, videos, what worked; or "not started" | Yes | |
| Hours per week, team, equipment, being on camera or not | Yes, before a rhythm is set | A pace that nobody can keep is no plan |
| Goal: reach, income, authority or community | Helps | Without it assume reach |
| Partner Program status and Earn tab numbers | Helps | For the date in the plan |
| Known rivals, products, a keyword file | Helps | |

If hours are unknown, assume one person with six to eight hours a week, say so in the first lines, and show how the plan shrinks with fewer.

## Read

- [repurposing-guide](../references/repurposing-guide.md): Positioning, Content mix, Series, shows and playlists.
- [algorithm-guide](../references/algorithm-guide.md): How YouTube says it works, What counts on each surface, Upload rhythm and publish time, Channel sizes.
- [seo-playbook](../references/seo-playbook.md): Finding topics and search terms.
- [monetization-guide](../references/monetization-guide.md): What changes on 1 February 2027, Work it out for this creator, What blocks monetisation, Income outside YouTube.
- For a channel that exists: [analytics-guide](../references/analytics-guide.md), Channel health.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: 1 `kw_data_google_ads_search_volume` (`keywords`: 15) for the words of the niche; 1 `kw_data_google_trends_explore` (`keywords`: 5) for the main ones.
- The one template for this type of channel, as SKILL.md lists them.

## Steps

1. **See what is there.** For an existing channel, `fetch_channel_data.py --videos 50` shows which topics and forms lie above its own median. Build on those before inventing new ones. A new channel has no such evidence: say that the plan is a set of tests.
2. **Look at the field.** Two or three searches with `search_competitor_videos.py --days 365 --max-results 25` on the words a viewer would type, each saved with `--output FILE`. Give the files to the reading agent, as SKILL.md says, and ask who appears with which topics and promises, with ids, and what is missing. Take age and views from what the script prints. The result has no subscriber counts; `fetch_channel_data.py ID --output FILE` prints it for a channel, which shows whether small channels get views. Without a key, use a web search and say that it is not YouTube's own ranking.
3. **Write the position** in one sentence: who, what they get, why from this creator. Test it: would a rival's name fit as well? Then it is not finished.
4. **Choose two to four pillars,** each labelled Help, Hub or Hero. A small team starts with two. Each needs a job, a form, a place where viewers meet it, and three working titles that could be filmed with the means at hand.
5. **Set the rhythm** from the hours: take a quarter off the hours per week for everything else (our working rule), and divide the rest by the honest hours per video. Then read the rhythm section for what is and is not known. The study there shows a link, not a cause; do not use it to push the pace up.
6. **Check income and rules.** Work out the Partner Program date as the guide does. The 90 days may cross 1 February 2027: say which threshold will apply when this channel gets there. If the pace does not lead there, say so. Warn now if the format is one that can be refused.
7. **Plan 90 days** with dates (run `date`). Each stage says what is done and what is looked at, and which result would change the plan.

## Output

1. **Position:** the sentence, then viewer, reason to believe this creator, what rivals leave out, where to start narrow, and the sign that it is time to widen (regular viewers watch the first tests of a neighbouring topic).
2. **Pillars:** for each the label, the job, the form, videos a month, where viewers meet it, three titles. Then the balance in one line, with a warning if one kind is missing for a reason that will hurt.
3. **Is the subject viable:**

| Question | Finding | Evidence |
|---|---|---|
| Do people look for it? | | reports, keyword file, DataForSEO, or "not measured" |
| Who is there already, and do small channels get views? | | searches with their date |
| How long do videos stay useful? | | judgement, say so |
| What can it earn, and when? | | which streams open at which step; no figures without the creator's own |
| What could block it? | | policy, footage, claims, access |

   A verdict in one sentence, with the biggest risk and the biggest chance.

4. **Rhythm:** long videos and Shorts per week, the sum of hours behind it, what is cut first in a bad week, and a week plan by day.
5. **Days 1 to 30, 31 to 60, 61 to 90:** dates; what is published and set up; what to look at in Studio; what to decide with it. No promised numbers of subscribers or views. If the user wants a target, take one from their own last 90 days and call it a target.
6. **Partner Program:** where the channel stands, which rule and date apply, low and high case, or "cannot be estimated" with the numbers needed.
7. **Template:** which one, and the two or three points taken from it.
8. **Assumptions and what was not checked.**

## Check before you deliver

- [ ] The position fits this creator and no other, and rests on something they really have.
- [ ] Every title could be made with the stated means.
- [ ] The hours behind the rhythm fit into three quarters of the hours per week.
- [ ] Every milestone is something to do or to look at, with a date; none promises growth.
- [ ] The Partner Program part uses the rule that applies on the day the channel would get there.
- [ ] No cost per thousand, income or demand figure without a source.
- [ ] Listed as not checked: demand for each topic without a figure from a keyword file or DataForSEO (which has no search volume for YouTube itself), rivals not looked at, and what only Studio shows.
