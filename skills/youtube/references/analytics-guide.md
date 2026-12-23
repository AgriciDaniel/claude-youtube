# YouTube Analytics Guide

Home for view counting, metric meanings, RPM and CPM, and API metric names. Click rate ranges are in `thumbnail-ctr-guide.md`, retention graphs in `retention-scripting-guide.md`, pay rules in `monetization-guide.md`.

## Contents

1. [The two counting changes of 2026](#the-two-counting-changes-of-2026)
2. [Compare periods across the changes](#compare-periods-across-the-changes)
3. [Which metric for which question](#which-metric-for-which-question)
4. [Studio names](#studio-names)
5. [RPM and CPM](#rpm-and-cpm)
6. [Read the funnel](#read-the-funnel)
7. [Traffic sources](#traffic-sources)
8. [Channel health](#channel-health)
9. [APIs](#apis)

## The two counting changes of 2026

* **24 to 27 August 2026:** a public view counts the moment a video starts to play, in every format. That includes autoplay and holding the pointer over a video. Before, this was so for Shorts only. YouTube names two days: its blog says "Starting August 24, 2026" ([YouTube blog](https://blog.youtube/inside-youtube/engaged-views-youtube-explained/), 2026-08-19, read 2026-12-22), and the API notes are dated 27 August. Treat all four days as the change.
* **16 November 2026:** public views and watch time include co-views, an estimate of several people watching one TV screen. Live concurrent viewers include them too.

Creator earnings and Partner Program eligibility did not change. Sources: [API revision history](https://developers.google.com/youtube/analytics/revision_history), entries of both dates, and [YouTube Help](https://support.google.com/youtube/answer/12220281), read 2026-12-22.

| Metric | What it means now | Changed in 2026 |
| --- | --- | --- |
| Views | Every start of playback, plus co-views | 24 to 27 August and 16 November |
| Engaged views | Viewer stayed past the start, loops and co-views left out | No |
| Watch time (hours) | Time watched, co-views included | 16 November |
| Average view duration, average percentage viewed | Based on engaged views and their watch time | No |
| Thumbnail impressions, click-through rate | Thumbnail shown; how often a viewer then watched | No |
| Unique viewers | Estimated people, based on engaged views, no co-viewers | Not stated |
| Unique reach | Estimated people, shared viewing included | Not stated |
| Qualified hours and Shorts views | Threshold count, in the Earn tab only | New name for "valid public" |

YouTube words the engaged view in two ways: Help says "past the initial seconds", the API page says "past the first frame, or the user clicks/taps to play". Use the metric; do not promise an exact number of seconds.

`views` and `engagedViews` therefore differ for long videos as well as for Shorts.

## Compare periods across the changes

Ask first: does either period reach over 24 to 27 August or 16 November 2026, or begin or end on one of these days?

1. **Trends and money:** use engaged views on both sides. They are the like for like number across both dates.
2. **Views across 24 to 27 August:** a jump is partly or wholly the new count. The pages read give no factor to convert old into new, so do not invent one.
3. **Views across 16 November:** divide total views by the co-view rate in Studio to get views without co-viewers. The separate "Views (Co-viewed)" metric in Advanced Mode is only there until May 2027 ([YouTube Help](https://support.google.com/youtube/answer/12220281), read 2026-12-22).
4. **Watch time across 16 November:** channels with many TV viewers can rise without more viewing sessions. Use average view duration to check.
5. **Rates per view** (likes, comments, subscribers per 1,000 views) fall when views are counted more generously. Work them out per engaged view.
6. **Competitors:** only public views are visible. Compare videos published in the same counting period, and say what cannot be separated.

If the user gives only public views, name the limit in the report and ask for engaged views from Studio, Insights, Advanced Mode.

## Which metric for which question

| Question | Use | Not |
| --- | --- | --- |
| Is the channel growing? | Engaged views, unique viewers, regular viewers | Public views, subscriber total |
| Did the package work? | Click rate with impressions and traffic source | Click rate alone |
| Did the video hold people? | Average percentage viewed, retention graph | Likes |
| Did the Short stop the scroll? | Stayed to watch | Views |
| What will it earn? | Engaged views and own RPM | Public views |
| Does it turn viewers into followers? | Subscribers gained per 1,000 engaged views | Subscriber total |

Compare a video with the channel's own last 10 videos of the same format and length. We give no fixed grades: a good number depends on format, length, traffic source and niche.

## Studio names

| Now | Before |
| --- | --- |
| Insights (on desktop) | Analytics |
| New, casual, regular viewers | New and returning viewers |
| Stayed to watch, "How viewers engaged" | Viewed vs swiped away |
| Posts tab | Community tab |

* "Returning viewers" still exists as a metric of its own.
* **Casual:** watched at least once a month for 1 to 5 months in the past year. **Regular:** for more than 6 months.
* **Trends tab:** what viewers search for, and content gaps.
* **Audience tab:** when viewers are online, what else they watch, formats they watch.

Sources: [Insights overview](https://support.google.com/youtube/answer/9002587), [audience](https://support.google.com/youtube/answer/9314416), [content](https://support.google.com/youtube/answer/12220281), read 2026-12-22. Some Help pages still say "Analytics", and the change is announced for desktop, so a creator may see either name.

## RPM and CPM

* **CPM:** what advertisers pay per 1,000 ad impressions, before YouTube's share.
* **Playback-based CPM:** the same per 1,000 playbacks that showed an ad. Often higher than CPM.
* **RPM:** what the creator earned per 1,000 views after YouTube's share, from ads, Premium, memberships, Super Chat and Super Stickers. It leaves out merchandise and most brand deals.

RPM is lower than CPM because it comes after the revenue share and counts views without ads. It can fall while income holds, when unmonetised views grow. YouTube's own page is not consistent about which views RPM divides by; the safe way to estimate income is in `monetization-guide.md`.

**Season:** "many advertisers bid higher just before holidays". The page gives no percentages and no months, so plan with the creator's own monthly CPM from last year. **Country:** a shift in where viewers live moves CPM as well.

Source: [YouTube Help](https://support.google.com/youtube/answer/9314357), read 2026-12-22.

## Read the funnel

Click rate falls as YouTube shows a video to people who know the channel less. Read it together with impressions and per traffic source.

| Impressions | Click rate against own normal | Watching | Look at |
| --- | --- | --- | --- |
| High | Low | Any | Title and thumbnail |
| High | High | Low | The opening: does it deliver what the package promised? |
| Low | High | High | Topic too narrow, or shown mostly to existing fans |
| Low | Low | Low | Topic and package together |

These are first guesses to test, not verdicts. Change one thing, then compare the same number of days.

## Traffic sources

| Pattern | Reading |
| --- | --- |
| Browse and suggested grow | YouTube finds an audience beyond search |
| Search leads, little suggested | Useful topics; add a clear next video |
| External leads | Growth depends on promotion elsewhere |
| Shorts feed leads, long videos flat | Shorts viewers are not crossing over |

**One warning limit, our rule of thumb:** when a single source brings more than 60% of engaged views, name it as a risk and plan a second source. It is not a YouTube figure. A search-led tutorial channel or a Shorts channel can be healthy above it.

## Channel health

Check direction over 90 days, against the channel's own past:

* engaged views per video, by format
* average percentage viewed for videos of similar length
* regular viewers as a share of the monthly audience
* subscribers gained per 1,000 engaged views
* share of the largest traffic source
* how much of the total comes from the top 3 videos

Report numbers the user did not give as "not provided", never as a guess.

## APIs

**Analytics API** (own channel, OAuth). Names as in the [metrics list](https://developers.google.com/youtube/analytics/metrics), read 2026-12-22:

* Views: `views`, `engagedViews`, `estimatedMinutesWatched`, `averageViewDuration`, `averageViewPercentage`
* Audience retention: `audienceWatchRatio` with the dimension `elapsedVideoTimeRatio`
* Actions: `likes`, `comments`, `shares`, `subscribersGained`, `subscribersLost`, `cardClickRate`
* Money: `estimatedRevenue`, `estimatedAdRevenue`, `estimatedRedPartnerRevenue` (Premium), `grossRevenue`, `cpm`, `playbackBasedCpm`, `monetizedPlaybacks`, `adImpressions`

`adImpressions` counts ads. Thumbnail impressions and click rate are not in this API.

* **Dimensions:** `day`, `month`, `country`, `province`, `city`, `ageGroup`, `gender`, `deviceType`, `operatingSystem`, `insightTrafficSourceType`, `video`, `playlist`, `subscribedStatus`, `liveOrOnDemand`, `creatorContentType` ([list](https://developers.google.com/youtube/analytics/dimensions), read 2026-12-23). Not every combination works; a bad one returns 400. `province` works only with the filter `country==US`, and `month` needs a start date and an end date that are both the first day of a month. Among the traffic sources, `SHORTS_CONTENT_LINKS` counts views from the Related video link of a Short.
* **Money metrics** need the scope `yt-analytics-monetary.readonly` and a channel in the Partner Program, else 403. Top video reports need `sort` and `maxResults` of 200 or less, the city report needs `sort` and `maxResults` of 250 or less, and detail reports of 25 or less ([channel reports](https://developers.google.com/youtube/analytics/channel_reports), read 2026-12-23).
* **Delay:** data takes 48 to 72 hours, so end a date range three days back ([revision history](https://developers.google.com/youtube/analytics/revision_history), 2026-09-09, read 2026-12-22). Even that day can be missing: a report "only includes data up until the last day for which all requested metrics are fully processed" ([data model](https://developers.google.com/youtube/analytics/data_model), read 2026-12-23). YouTube cuts each query by its own metrics, "even if data for some of the requested metrics is available" for a later day ([endDate](https://developers.google.com/youtube/analytics/reference/reports/query), read 2026-12-23). So a day in one report does not prove that another report has it.

**Reporting API** (bulk CSV files, one per 24 hours, own channel): `channel_reach_basic_a1` holds `video_thumbnail_impressions` and `video_thumbnail_impressions_ctr`, added on 2026-01-15 (same revision history). Reports can be downloaded for 60 days, historical ones for 30 ([Reporting API](https://developers.google.com/youtube/reporting/v1/reports), read 2026-12-22).

No API gives a competitor's retention, click rate or revenue.
