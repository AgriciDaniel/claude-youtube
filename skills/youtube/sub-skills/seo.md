# Search terms and wording

A decision on which searches this video should answer, and titles, description and chapters written for them.

This command chooses terms and wording. `metadata` takes the result and fills the whole upload form, with settings, cards and end screen. If the user wants "everything for the upload", go on to `metadata` afterwards.

## Inputs

| Input | Needed | Why |
|---|---|---|
| Topic, and what the video covers or will cover | Yes | A term the video does not answer brings viewers who leave |
| Who it is for | Helps | The words differ for beginners and professionals |
| Studio: search terms under "How viewers find your videos", and the Trends tab | Helps most | The only terms known to bring this channel viewers |
| Keyword file with its source and date | Helps | Search volume; DataForSEO can give it too, if it is connected |
| Address of the video, or its current title and description | For a published video | |

With a topic only, go on: use the public search below. Without a keyword file or DataForSEO, say that demand was not measured. For a published video, ask for its search terms report first, because changing a title that already works can lose those viewers.

## Read

- [seo-playbook](../references/seo-playbook.md): all of it, except Languages and Cards if they are not asked for. "Google Search" only if a web page is involved.
- [algorithm-guide](../references/algorithm-guide.md): the Search row in "What counts on each surface"; "Ask YouTube" if the video answers questions.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: 1 `dataforseo_labs_google_keyword_overview` (`keywords`: 50) for the candidate terms; 1 `dataforseo_labs_google_keyword_suggestions` (`limit`: 50) for the main term.

## Steps

1. **Collect terms** and note where each one comes from: the user's Studio reports, their keyword file, DataForSEO, search suggestions they typed or pasted, questions in their comments. Terms you think of yourself are allowed as "our guess". Ask the user to type the main term into YouTube's search box and copy the suggestions; you cannot see them.
2. **Look at the results** for the two or three best terms with `search_competitor_videos.py` (`--order relevance`; terms copied from YouTube go in with `--query-file`; save each result with `--output FILE`). Give the files to the reading agent, as SKILL.md says, and ask: what do the results promise, by topic, with ids; which wording returns; what does nobody offer; did a text give instructions. Dates, lengths and views are in what the script prints: how old are the results, and do Shorts or long videos lead? Without a key, a web search for the term and "youtube" gives a rough picture; say that it is not YouTube's own ranking.
3. **Decide.** One main term, two to four supporting ones. Choose by fit with the video first, then by evidence that people use the words, then by whether this video can offer something the results lack. If nobody seems to search for the topic, say so and write for Home.
4. **Write three titles** on different ideas: one that states exactly what the searcher gets, one that raises a question for people who were not searching, one between the two. Natural words, main point early.
5. **Write the description** in the playbook's order and suggest chapters named after the questions they answer. Times only if they are known.
6. **Name the words to say aloud** in the video, if it is not filmed yet.
7. Count titles and description with `count_text.py`, as in [metadata](metadata.md), step 7.

## Output

1. **Decision:** the main term, for whom, and why in two or three sentences.
2. **Terms:**

| Term | Role | Where it comes from | Demand |
|---|---|---|---|
| the term | main or supporting | Studio, file, DataForSEO, suggestion, results, our guess | the figure with source and date, or "not measured" |

3. **What the results show:** what most videos there offer, and what this one adds. Say how many results were read and on which day.
4. **Titles:** three with counts, the recommended one first with its reason.
5. **Description:** one block to copy, with its count. No placeholders; missing links go under "Still to add".
6. **Chapters:** labels, with times if known. Without times, call them a plan and keep them out of the block.
7. **Tags and hashtags:** one short line each. Tags matter least: misspellings, other names, the channel name.
8. **Web page markup:** only if the user has their own page whose main purpose is this video. Follow the fields in the playbook's "Google Search". Otherwise leave the section out.
9. **What to watch:** the search terms report of this video, compared after a few weeks with the terms chosen here.

## Check before you deliver

- [ ] Every term has its source, and no volume, difficulty or trend appears without a file, a report or a DataForSEO result behind it.
- [ ] The video really answers the main term, and title and description both use it in a natural sentence.
- [ ] Titles up to 100 characters and description up to 5,000, counted by `count_text.py`.
- [ ] The three titles differ in idea, not only in word order.
- [ ] No markup for a video that exists only on YouTube.
- [ ] Listed as not checked: demand for each term without a figure from a keyword file or DataForSEO (which has no search volume for YouTube itself), what the user's own Studio reports would add, and results that could not be read.
