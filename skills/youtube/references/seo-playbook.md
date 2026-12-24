# Titles, descriptions and search

Read this when you write or review a title, description, tags, hashtags, chapters, captions or language settings, or when a creator wants to be found in YouTube or Google Search.

What to do first: decide whether viewers will search for the video or meet it on Home. Then write the title, the first two lines of the description and the chapters, in that order. Tags come last.

Work from Studio, from YouTube's search suggestions, and from a keyword file if the user supplies one. Keyword volume comes only from such a file or from [DataForSEO](dataforseo-integration.md), if it is connected.

## Contents

- [Titles](#titles)
- [Descriptions](#descriptions)
- [Chapters](#chapters)
- [Hashtags](#hashtags)
- [Tags](#tags)
- [Captions](#captions)
- [Languages and dubbing](#languages-and-dubbing)
- [Cards, end screens and collaborators](#cards-end-screens-and-collaborators)
- [Finding topics and search terms](#finding-topics-and-search-terms)
- [Google Search](#google-search)

## Titles

- Limit: 100 characters ([upload page](https://support.google.com/youtube/answer/57407), read 2026-12-22). There is no minimum.
- YouTube's advice: be accurate, keep it short, put the most important words near the beginning, leave episode numbers and branding for the end, and limit capitals and emoji ([thumbnail and title tips](https://support.google.com/youtube/answer/12340300), read 2026-12-22).
- Our working rule: the promise must be clear from the first 50 characters, because viewers may see only part of the title.
- Pick the type by where viewers will come from. A searchable title says exactly what to expect. An intriguing title raises a question for people who were not looking for the topic.
- YouTube acts against titles and thumbnails that promise what the video does not deliver, above all on news and politics. The stricter enforcement began in India; the page does not say where it applies now ([policy updates, January 2025](https://support.google.com/youtube/answer/10008196), read 2026-12-23).

Title patterns that are worth trying (craft, no performance claim):

| Pattern | Example |
|---|---|
| Keyword, then benefit | "Sourdough for Beginners: One Bowl, No Mixer" |
| Result and time | "I Rebuilt My Kitchen in 30 Days" |
| Contradiction | "Why Working Less Made Me Finish More" |
| Long experience, short time | "30 Years of Investing in 30 Minutes" |
| System | "The Checklist I Use Before Every Flight" |
| Context in brackets | "Edit Faster in Resolve [Free Version]" |

Use a number or result only if the video proves it. Offer three titles built on different ideas; `thumbnail-ctr-guide.md` explains how to test them.

## Descriptions

- Limit: 5,000 characters. Viewers see the first few lines before they expand the text, so describe the video there.
- Choose one or two main terms and use them in both the title and the description. Write a unique description for each video.
- Search terms are matched with the video and its description.

Source: [tips for video descriptions](https://support.google.com/youtube/answer/12948449), read 2026-12-22.

Order that works well (craft):

1. Two lines: what the viewer gets, in natural words with the main term.
2. A short summary of what the video covers, with the names and terms people would search for.
3. Chapters.
4. Links and sources. Mark paid ones as `monetization-guide.md` explains.
5. Related video or playlist, then hashtags.

Do not repeat keywords or paste tag lists into the description. YouTube's spam rules forbid excessive tags there ([tags](https://support.google.com/youtube/answer/146402), read 2026-12-22). External links in a long video's description are clickable once the channel has advanced features ([links](https://support.google.com/youtube/answer/13748639), read 2026-12-22). For Shorts, see `shorts-playbook.md`.

## Chapters

- Start the list at 00:00, give at least three timestamps in rising order, and make each chapter at least 10 seconds long.
- Your own list replaces YouTube's automatic chapters. Automatic ones are on by default, so check them if you add none.
- Chapters are not available if the channel has an active strike, or if the content may be inappropriate for some viewers. A channel that has no access to chapters must apply for advanced features.

Source: [video chapters](https://support.google.com/youtube/answer/9884579), read 2026-12-22.

Name each chapter after the question it answers, in plain words. Do not give away the ending in a label if the video depends on it.

## Hashtags

- With more than 60 hashtags on a video, YouTube ignores all of them. Too many or unrelated ones can get a video removed.
- Up to three of the description's hashtags appear by the title. YouTube picks the most engaging ones, not the first three.
- Hashtags work in titles and in descriptions.

Source: [hashtags](https://support.google.com/youtube/answer/6390658), read 2026-12-22.

Our style choice for long videos and Shorts: three to five that fit the video exactly. More is allowed but rarely useful.

## Tags

Tags play a minimal role. YouTube recommends them for words that are often misspelled ([tags](https://support.google.com/youtube/answer/146402), read 2026-12-22). Add a few: common misspellings, other names of the topic, the channel name. Do not spend research time on them.

All tags of a video together may have 500 characters. Each gap between two tags counts one, and a tag with a space in it counts two more. Tags longer than 100 characters, tags of a single Latin character and duplicates are "silently dropped", without an error. A title or a description with `<` or `>` in it is refused ([videos resource](https://developers.google.com/youtube/v3/docs/videos), read 2026-12-23). `count_text.py` checks all of this.

## Captions

- Correct the automatic captions, at least names, numbers and technical terms, or upload a transcript and let YouTube set the timing. YouTube does not recommend transcripts for videos over an hour or with poor sound ([subtitles](https://support.google.com/youtube/answer/2734796), read 2026-12-22).
- Captions serve deaf and hard-of-hearing viewers, non-native speakers and people in loud places ([translation tools](https://support.google.com/youtube/answer/4792576), read 2026-12-22).
- Say the topic and the main terms aloud in natural sentences. YouTube says search compares the video's content, as well as its title and description, with the query ([performance FAQ](https://support.google.com/youtube/answer/141805), read 2026-12-22). That speech counts is our inference.

## Languages and dubbing

1. Set the original language correctly. With a wrong setting, automatic dubs may be mistranslated.
2. Automatic dubbing is on by default for eligible channels. Review the dubs, or choose "Publish manually" in the settings so that nothing goes out unseen. Dubs cannot be edited.
3. Translate titles and descriptions for the languages the audience already uses. Viewers can then find the video in their own language.
4. Channels with advanced features can upload their own audio tracks. Long videos can also carry a thumbnail per language.
5. YouTube advises depth: one or two languages, done for as many videos as possible.

Sources: [automatic dubbing](https://support.google.com/youtube/answer/15569972), [multi-language features](https://support.google.com/youtube/answer/13338784), read 2026-12-22.

## Cards, end screens and collaborators

- End screen: the last 5 to 20 seconds of a video of at least 25 seconds, with up to four elements in 16:9 ([end screens](https://support.google.com/youtube/answer/6388789), read 2026-12-22). Plan the shot for it. Point to one specific next video and say why it follows.
- Cards: up to 5 per video ([info cards](https://support.google.com/youtube/answer/6140493), read 2026-12-22). One or two at the moment they are useful are enough.
- Neither is available on videos made for kids.
- Collaborators: invite up to 10 creators on a long video or a Short. Each gets a subscribe button, and YouTube aims to recommend the video to their audiences too. Views and income stay with the channel that posted it. From January 2027 such videos also show in the Videos, Shorts and Live tabs of each collaborator by default; the switch is in Studio, Customization, Profile ([collaborations](https://support.google.com/youtube/answer/16554898), read 2026-12-23).

## Finding topics and search terms

| Source | What it gives |
|---|---|
| Studio, Trends tab (some help pages call it Research) | What your audience and viewers across YouTube search for, and content gaps ([Insights](https://support.google.com/youtube/answer/9002587), read 2026-12-22) |
| Studio, "How viewers find your videos" | The search terms that already bring viewers |
| Studio, Audience tab | Other channels and videos the audience watches |
| Ask Studio | Ideas, titles, and feedback on scripts and drafts from the channel's own data. Open to most creators, but not to Official Artist Channels, channels made for kids or creators under 18 ([Ask Studio](https://support.google.com/youtube/answer/16291691), read 2026-12-23) |
| YouTube's search suggestions | The words people really type |
| Google Trends | Relative interest over time; its data covers Google and YouTube searches ([Google Search Central](https://developers.google.com/search/docs/monitor-debug/trends-start), read 2026-12-22) |
| A keyword file from the user | Volume, if they have it. Name the file and its date in the output |
| [DataForSEO](dataforseo-integration.md), if it is connected | Volume on Google, and how interest on YouTube moves. Paid, with a prompt for each call |

Ask the user to paste what Ask Studio or the Trends tab shows; this skill cannot open them. Do not send users to the Inspiration tab: YouTube has been removing it since August 2026 ([YouTube Help](https://support.google.com/youtube/answer/15575509), read 2026-12-22). Never invent a volume or a difficulty score.

Viewers can filter search results by type, including Shorts ([search filters](https://support.google.com/youtube/answer/111997), read 2026-12-22). Look at the results for the term with and without Shorts before you choose the format.

## Google Search

For a video hosted on YouTube, the description does the work. Google can find key moments by itself, but prefers the timestamps and labels you write there ([video structured data](https://developers.google.com/search/docs/appearance/structured-data/video), updated 2026-09-24, read 2026-12-22). No special markup is needed for Google's AI answers ([AI features](https://developers.google.com/search/docs/appearance/ai-features), updated 2026-12-02, read 2026-12-22).

Offer `VideoObject` markup only if the user has their own page whose main purpose is that one video. A blog post with an embedded video is not such a page ([video best practices](https://developers.google.com/search/docs/appearance/video), updated 2025-12-18, read 2026-12-22). For that page, following the structured data page linked above:

- Required: `name`, `thumbnailUrl`, `uploadDate`. Google recommends a time zone in the date; without one it takes that of its crawler.
- For a YouTube embed, use `embedUrl` with the player address. Leave out `contentUrl`: it must point to the video file itself, not to a page.
- Leave out view counts unless they are real and kept up to date.
