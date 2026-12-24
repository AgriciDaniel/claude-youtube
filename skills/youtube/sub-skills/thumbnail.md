# Thumbnail

A brief a designer can work from, with up to three different ideas, one ready image prompt for each, and a plan for the test in Studio.

This skill makes no image. It writes the brief and the prompts. It starts no paid call for one, and a yes in this chat approves none: only the image plugin asks for that, with its own price.

## Inputs

| Input | Needed | Why |
|---|---|---|
| Topic, and what the video really shows | Yes | The picture may show only what is in the video |
| Title, or the candidates | Helps | Picture and title share the work; without one, draft a working title and say so |
| The creator's own photos, or frames from the video | Helps | Real faces and objects only from the user |
| Channel colours, font, earlier thumbnails | Helps | Recognition |
| Thumbnails that compete with it, as pictures or descriptions | Helps | To choose a clear difference |
| Click rate by traffic source of similar videos | For a weak thumbnail | Compared with this channel only |

With a topic only, build the ideas on objects, results or scenes the video must contain, mark each one "film or photograph this", and leave out faces.

## Read

- [thumbnail-ctr-guide](../references/thumbnail-ctr-guide.md): What a good thumbnail does, Design checklist, Faces, File rules, A/B tests, and Dynamic thumbnails. "Reading click rate" only if the user brought numbers.
- [shorts-playbook](../references/shorts-playbook.md): "Title, hashtags and thumbnail" for a Short. Shorts cannot be tested, so give one idea.
- With DataForSEO connected: [dataforseo-integration](../references/dataforseo-integration.md). At most these calls: 1 `serp_youtube_organic_live_advanced` (`block_depth`: 20) for the main term, in the viewers' country.

## Steps

1. Write what the title already says, and the one thing the picture must add.
2. Look at the competition if you can: pictures from the user, or a result of `search_competitor_videos.py`, saved with `--output FILE`: the reading agent (see SKILL.md) reports what the titles promise. If you did not see the pictures, say so and do not describe them.
3. Make at most three options in total, each a different idea, not a new colour for the same one. For each, note what it assumes about the viewer. "Face or no face" can be one of the differences.
4. Work out the brief for each. Put the preferred one first, because Studio falls back to the first option when no winner is found.
5. Write one prompt per option. It stands alone and holds subject, action, place, light, camera distance, background, colours as hex codes, the free area, the exact text in quotation marks or "no text", and the shape: 16:9, or 9:16 for a Short.
6. Plan the test.

**People.** Use the creator's own photos only, and do not change the face, not even the expression. The safest way is a prompt for the scene with free space, into which the real photo is placed afterwards. Other people need their consent. No invented person stands in for a real one.

**If the user wants the picture made.** If the skill `banana` (plugin banana-claude) is in the list of available skills, hand it the prompts. From version 4.0.0 on, banana-claude shows the exact plan with its price and asks before it pays for that plan; one yes can cover a set of up to nine pictures. Older versions do not make sure that a person is asked. Suggest a small draft of each option first, and full size only for the chosen ones. Do not call an image tool directly. If the skill is not there, give the prompts to the user for a tool or designer of their choice.

## Output

1. **Title and picture:** what the title says, what the picture adds, and whether either repeats the other.
2. **Options:** one block for each, the preferred one first:

| Part | What it says |
|---|---|
| Idea | one sentence a stranger would understand, and what it assumes about the viewer |
| Focal point | what, where in the frame, how large |
| Person | which photo and expression, or none |
| Text | the exact words, up to three, position and colour; or none |
| Colours | two or three hex codes with their role |
| Background and empty space | what is there, what stays free |
| Leave out | what would clutter or mislead here |

3. **Prompts:** one block to copy for each option.
4. **Files:** size, format and limit from "File rules", the same size for all options.
5. **Test:** thumbnails only, titles only, or both together; which options, and which title goes with which picture if both are tested; how long; that the share of watch time decides, not click rate. Say what to do with each result, also without a winner: keep the first option, and test bolder differences next time. If the video speaks to clearly different groups, say whether dynamic thumbnails fit better. If the video or channel cannot run a test, say why and choose one.
6. **Click rate:** only if the user gave numbers. Compare with the channel's own videos by traffic source. The guide holds no benchmark by niche or size, so say "no reliable benchmark" if asked.

## Check before you deliver

- [ ] At most three options, and each could be told from the others by its idea alone.
- [ ] Text of three words or fewer, not repeating the title, and nothing in the lower right corner.
- [ ] The main subject and the words can still be read at about 160 pixels wide. For a finished picture, look at it at that size; for a brief, say that this is still to be done.
- [ ] Every colour has a hex code, and every prompt works without the brief.
- [ ] Everything shown is in the video.
- [ ] No image tool was called, and no result is promised.
- [ ] Listed as not checked: competing thumbnails nobody saw, rights to photos, whether the channel has access to tests.
