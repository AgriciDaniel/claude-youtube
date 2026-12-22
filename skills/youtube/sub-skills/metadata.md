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

## Steps

1. Say in one sentence what the video delivers, and decide whether viewers will search for it or meet it on Home.
2. Write three titles built on different ideas. One should suit search, one should suit Home. Recommend one and say why.
3. Write the description in the order the playbook gives. If anything is paid, the disclosure stands in the first lines, in plain words such as "This video is sponsored by" and the name. Give credit where a licence asks for it.
4. Set chapters only at times taken from the transcript, the script's timing or the user. A planned time is marked in the note as "check after the final cut".
5. Add a few tags and three to five hashtags as the playbook advises.
6. Go through the settings. Fill in what the inputs show. What only the creator can know stays "you decide", with the question.
7. Save the titles (one per line) and the description as UTF-8 files in a temporary folder, or in the files the user named, and count:

```bash
python3 -I -c '
import re, sys
titles, desc = [open(p, encoding="utf-8").read().strip() for p in sys.argv[1:3]]
for t in titles.splitlines(): print(len(t), "of 100:", t)
print(len(desc), "of 5000: description;", len(re.findall(r"(?<!\S)#\w+", desc)), "hashtags")
marks = re.findall(r"(?m)^((?:\d+:)?\d+:\d\d)\b", desc)
s = [sum(int(n) * 60**i for i, n in enumerate(reversed(m.split(":")))) for m in marks]
print(len(s), "chapters, first at second", s[:1], "shortest", min([b - a for a, b in zip(s, s[1:])], default="none"))
' "titles.txt" "description.txt"
```

A shortest chapter below 10, or a negative number, means that the times are wrong or out of order. The last chapter is checked by hand against the length of the video. How YouTube counts emoji was not checked, so leave some room if a text is close to its limit and has them.

## Output

Plain text blocks to copy, each complete as it stands. No placeholder such as "link here": a link the user did not give is left out of the block and listed under "Still to add".

1. **Titles:** three, each with its count and the viewer it is for. The recommended one first.
2. **Description:** one block with chapters and hashtags in it, and the count below it.
3. **Tags:** one block, separated by commas.
4. **Thumbnail:** one line with the idea; `thumbnail` writes the brief.
5. **Cards and end screen:** the moment, the video it leads to and the words to say. Use only videos the user named or that were read from the channel; otherwise describe what kind of video fits.
6. **Settings:**

| Setting | What to give |
|---|---|
| AI use | Yes or No with the part that decides it. Say which AI help needs no label |
| Paid promotion | Yes or No. The label does not replace the creator's own disclosure in the video and the description |
| Audience | Made for kids or not. The creator answers this; say what "made for kids" switches off if it applies |
| Video language | The language spoken |
| Title and description language | The language of the texts above |
| Translations and automatic dubs | Which one or two languages, only if the audience report shows them; review dubs before they go out |
| Captions | Names, numbers and terms from this video to correct in the automatic captions |
| Category | The one that describes the video |
| Collaborators | Who to invite, if somebody else appears |
| Music, footage, linked material | Source, licence and required credit of each; what is unknown |
| Related video | For a Short only: the long video that continues the idea |
| Publish time | From the creator's own report "When your viewers are on YouTube". It helps the first hours, not the long-term result. Without the report: no time given |

7. **Still to add:** missing links, open questions, and the settings only the creator can decide.

## Check before you deliver

- [ ] The count ran on the final texts: titles up to 100 characters, description up to 5,000.
- [ ] Every claim, name and number in the texts is in the video, script or user's notes.
- [ ] Chapters are absent, or start at 00:00 with at least three times in rising order.
- [ ] No placeholder in any block to copy.
- [ ] AI use, paid promotion and audience are answered or listed as open.
- [ ] A paid mention is disclosed in the first lines of the description.
- [ ] Listed as not checked: demand for the search terms, links nobody opened, licences the user did not show.
