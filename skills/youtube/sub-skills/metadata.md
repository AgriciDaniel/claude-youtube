# Metadata

Everything to paste and choose in the upload form for one video: titles, description, chapters, tags, hashtags, settings, cards and end screen.

`seo` decides which search terms and wording to go for; this command fills the form. If a result from `seo` exists, use its terms and titles and do not redo the research.

## Inputs

| Input | Needed | Why |
|---|---|---|
| What the video shows, or its transcript or script | Yes | The texts may promise only what is in the video |
| Language spoken in the video | Yes, usually clear from the transcript | The texts follow it |
| Realistic AI-made parts, AI music, paid mentions, gifts, affiliate links | Yes | They decide required settings and the description |
| Working title, main search term, links to include, usual description footer | Helps | |
| Length and the time each part starts | Helps | Without times there are no chapters |
| Who else appears; where music and footage come from | Helps | Collaborators, credits, claims |

For a video that is already online, `fetch_transcript.py` gives the words and their times (`--format segments`, and `--lang` with the language of the video).

If the user gave only a topic, ask in one message for the content, the AI and paid parts and the links. If nobody can answer, write titles and a short description that claim nothing beyond the topic, leave out chapters and links, and mark those settings "you decide".

## Read

- [seo-playbook](../references/seo-playbook.md): Titles, Descriptions, Chapters, Hashtags, Tags, Captions, Languages and dubbing, Cards, end screens and collaborators.
- [monetization-guide](../references/monetization-guide.md): the AI use and paid promotion labels in "What blocks monetisation", and "Disclosure law" if anything is paid.
- For a Short, also [shorts-playbook](../references/shorts-playbook.md): From a Short to a long video, Music.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: nothing if `seo` ran before; otherwise 1 `dataforseo_labs_google_keyword_overview` (`keywords`: 50) for the candidate terms.

## Steps

1. Say in one sentence what the video delivers, and decide whether viewers will search for it or meet it on Home.
2. Write three titles built on different ideas. One should suit search, one should suit Home. Recommend one and say why.
3. Write the description in the order the playbook gives. If anything is paid, the disclosure stands in the first lines, in plain words such as "This video is sponsored by" and the name. Give credit where a licence asks for it.
4. Set chapters only at times taken from the transcript, the script's timing or the user. A planned time is marked in the note as "check after the final cut".
5. Add a few tags and three to five hashtags as the playbook advises.
6. Go through the settings. Fill in what the inputs show. What only the creator can know stays "you decide", with the question.
7. Save the titles (one per line), the tags and the description as UTF-8 files in a temporary folder, or in the files the user named, and count them with `count_text.py --titles FILE --tags FILE --description FILE`. It also finds `<` and `>`, which YouTube refuses. Mend what does not fit, every chapter problem it names and every tag under `dropped_by_youtube`. Look at each time under `times_to_check_by_hand`: write a chapter with its time at the start of the line, in one list, and move other times away from the start of a line. Check the last chapter by hand against the length of the video. How YouTube counts emoji was not checked, so leave some room if a text is close to its limit and has them.

## Output

Plain text blocks to copy, each complete as it stands. No placeholder such as "link here": a link the user did not give is left out of the block and listed under "Still to add".

1. **Titles:** three, each with its count and the viewer it is for. The recommended one first.
2. **Description:** one block with chapters and hashtags in it, and the count below it.
3. **Tags:** one block, separated by commas, up to 500 characters in total, with its count.
4. **Thumbnail:** one line with the idea; `thumbnail` writes the brief.
5. **Cards and end screen:** the moment, the video it leads to and the words to say. Use only videos the user named or that were read from the channel; otherwise describe what kind of video fits.
6. **Settings:**

| Setting | What to give |
|---|---|
| AI use | Yes or No with the part that decides it. Say which AI help needs no label |
| Paid promotion | Yes or No. With Yes, ask whether the brand or the law wants an age or country limit. The label does not replace the creator's own disclosure in the video and the description |
| Audience | Made for kids or not. The creator answers this; say what "made for kids" switches off if it applies |
| Video language | The language spoken |
| Title and description language | The language of the texts above |
| Translations and automatic dubs | Which one or two languages, only if the audience report shows them; review dubs before they go out |
| Captions | Names, numbers and terms from this video to correct in the automatic captions |
| Category | The one that describes the video |
| Collaborators | Who to invite, if somebody else appears |
| Music, footage, linked material | Source, licence and required credit of each; what is unknown |
| Related video | For a Short only: the long video that continues the idea |
| Visibility | Public, unlisted or scheduled. A Premiere only if the creator will be there to chat |
| Publish time | From the creator's own report "When your viewers are on YouTube". It helps the first hours, not the long-term result. Without the report: no time given |

7. **Still to add:** missing links, open questions, and the settings only the creator can decide.

## Check before you deliver

- [ ] `count_text.py` ran on the final texts, and everything fits.
- [ ] Every claim, name and number in the texts is in the video, script or user's notes.
- [ ] Chapters are absent, or `count_text.py` found no problem in them and has no time left to check by hand.
- [ ] No placeholder in any block to copy.
- [ ] AI use, paid promotion and audience are answered or listed as open.
- [ ] A paid mention is disclosed in the first lines of the description.
- [ ] Listed as not checked: demand for each search term without a figure from a keyword file or DataForSEO (which has no search volume for YouTube itself), links nobody opened, licences the user did not show.
