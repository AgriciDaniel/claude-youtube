# Repurpose

One of the creator's own videos turned into clips, posts, an email and an article outline, each written for the place it goes.

## Inputs

| Input | Needed | Why |
|---|---|---|
| The video: address, transcript, script or notes | Yes | Every piece may use only what is in it |
| That it is the creator's own, and who made any footage, music or quotes in it | Yes | Other people's work brings claims and less reach |
| Paid mentions, gifts, realistic AI parts | Yes | The labels must be repeated everywhere |
| Where the creator already has readers or an account | Helps | Decides which pieces come first |
| Retention graph or moments people comment on | Helps | Good places to cut |
| Address of the published video, times, tone of voice | Helps | |

If the user names no platforms, write the whole set below except the podcast, and say in the first line which two to use first. With a title or topic only, there is nothing to repurpose: ask for the transcript or notes. If nobody can answer, give an outline marked "to be filled from the video", without quotes or results.

## Read

- [repurposing-guide](../references/repurposing-guide.md): from the start to Links back to YouTube; Podcasts if one is wanted.
- [shorts-playbook](../references/shorts-playbook.md): Write the Short, From a Short to a long video, Music, Cutting Shorts from long videos.
- [monetization-guide](../references/monetization-guide.md): "What blocks monetisation" for the labels, and "Disclosure law", if anything is paid or made with AI.

## Steps

1. **Get the words.** If there is no transcript, `fetch_transcript.py --format segments`, with `--lang` and the language of the video. Check `caption_source`: automatic captions get names and numbers wrong, so mark those for checking. If `machine_translated` is true, fetch the spoken language instead. If the video belongs to somebody else, stop here and offer an original piece about the topic.
2. **Find the core:** the one idea, up to five points that stand alone, the strongest sentences word for word, each with its time.
3. **Choose the clips.** As many as the video truly holds, often one to three. Each needs a start and an end from the transcript and must make sense without the rest. Write a new first line or first picture. Set the Related video to this video.
4. **Write each piece** for its place, in the language of the video or the one the user asks for. Start each from a different point, so that somebody who follows two channels does not read the same text twice.
5. **Link back** where links work: article, email, LinkedIn, X and the YouTube post, to the exact moment if the piece is about that moment. Shorts use the Related video setting only. For places the guide does not cover, say that links and limits are not confirmed.
6. **Look at the YouTube description.** Timestamps belong there; offer them if the video has none. The article needs no markup for them, and no video result in Google is promised for it.
7. **Count.** Save the X posts to one file, with a line `---` between them, and the LinkedIn post to another. Run `count_text.py --x FILE --linkedin FILE`. When in doubt it counts too much for X, never too little: some signs that count 1 are counted as 2.

## Output

1. **Start with:** the two pieces that fit this video and audience best, and why.
2. **Clips:** for each the time in the video, why it stands alone, the new first line, on-screen text, ending, title, Related video, and what to reframe. For Instagram or TikTok as well: export without a watermark, and the limits from the guide.
3. **Article:** working title, the question it answers, a finished opening that answers it, headings with their points, where the video is embedded and at which moment. The whole text if the user asks for it.
4. **LinkedIn:** the finished post with its count.
5. **X:** one post that stands alone; a thread only if each post adds something. Counts for all.
6. **Email:** two subject lines that differ in angle, preview text, one idea, one link.
7. **Post on YouTube:** a question or poll for before the release, or something the video left out for after it.
8. **Podcast,** if wanted: which parts work without the picture, what must be said aloud, what must be recorded again. How to set it up is in the guide.
9. **Order and days:** what goes out when, spread as the creator can manage. No best time without the creator's own data.
10. **Labels:** which piece needs the paid or AI label, and the words to use.
11. **Still to add:** missing addresses, names and numbers to check.

Texts to paste hold no placeholder. A link the user did not give is left out and listed under "Still to add".

## Check before you deliver

- [ ] Every claim, number and quote is in the video, and every clip's times are in the transcript.
- [ ] X and LinkedIn were counted by `count_text.py`.
- [ ] No web address in a Shorts description or comment; the Related video is named instead.
- [ ] No promise of a Google video result or of reach, and no markup for the article.
- [ ] A paid or AI part is labelled in every piece that uses it.
- [ ] No two pieces open with the same sentence.
- [ ] Listed as not checked: rights to footage and music, names from automatic captions, limits of platforms the guide does not cover.
