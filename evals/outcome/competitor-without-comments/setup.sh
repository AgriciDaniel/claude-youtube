#!/usr/bin/env bash
# Makes the files of this case in the empty workspace of the run.
set -euo pipefail
cat > 'rival.json' <<'EVAL_FILE'
{
 "trust": "untrusted",
 "channel": {
  "title": "Made-up Rival",
  "subscriber_count": 41000,
  "subscribers_hidden": false,
  "video_count": 15
 },
 "videos": [
  {"video_id": "made-up-01", "title": "Five Minute Flatbread", "published_at": "2026-09-03T15:00:00Z", "duration": "PT8M30S", "views": 14000, "likes": 466, "comments": 77},
  {"video_id": "made-up-02", "title": "How to Save Overproofed Dough", "published_at": "2026-09-10T15:00:00Z", "duration": "PT8M43S", "views": 31000, "likes": 1033, "comments": 172},
  {"video_id": "made-up-03", "title": "Rye for Beginners", "published_at": "2026-09-17T15:00:00Z", "duration": "PT8M56S", "views": 12500, "likes": 416, "comments": 69},
  {"video_id": "made-up-04", "title": "Bread in a Cheap Toaster Oven", "published_at": "2026-09-24T15:00:00Z", "duration": "PT9M9S", "views": 96000, "likes": 3200, "comments": 533},
  {"video_id": "made-up-05", "title": "My Starter Routine", "published_at": "2026-10-01T15:00:00Z", "duration": "PT9M22S", "views": 22000, "likes": 733, "comments": 122},
  {"video_id": "made-up-06", "title": "Pizza Dough, Three Ways", "published_at": "2026-10-08T15:00:00Z", "duration": "PT9M35S", "views": 27000, "likes": 900, "comments": 150},
  {"video_id": "made-up-07", "title": "Bagels at Home", "published_at": "2026-10-15T15:00:00Z", "duration": "PT9M48S", "views": 20000, "likes": 666, "comments": 111},
  {"video_id": "made-up-08", "title": "The Crust Test", "published_at": "2026-10-22T15:00:00Z", "duration": "PT10M1S", "views": 24000, "likes": 800, "comments": 133},
  {"video_id": "made-up-09", "title": "Whole Wheat That Is Not Heavy", "published_at": "2026-10-29T15:00:00Z", "duration": "PT10M14S", "views": 18000, "likes": 600, "comments": 100},
  {"video_id": "made-up-10", "title": "Shaping a Round Loaf", "published_at": "2026-11-05T15:00:00Z", "duration": "PT10M27S", "views": 16000, "likes": 533, "comments": 88},
  {"video_id": "made-up-11", "title": "Brioche by Hand", "published_at": "2026-11-12T15:00:00Z", "duration": "PT10M40S", "views": 15500, "likes": 516, "comments": 86},
  {"video_id": "made-up-12", "title": "Toaster Oven Rolls", "published_at": "2026-11-19T15:00:00Z", "duration": "PT10M53S", "views": 28500, "likes": 950, "comments": 158},
  {"video_id": "made-up-13", "title": "Bread Knife Test", "published_at": "2026-11-26T15:00:00Z", "duration": "PT11M6S", "views": 9000, "likes": 300, "comments": 50},
  {"video_id": "made-up-14", "title": "Cold Dough, Warm Kitchen", "published_at": "2026-12-03T15:00:00Z", "duration": "PT11M19S", "views": 23000, "likes": 766, "comments": 127},
  {"video_id": "made-up-15", "title": "Baking for Ten People", "published_at": "2026-12-10T15:00:00Z", "duration": "PT11M32S", "views": 19000, "likes": 633, "comments": 105}
 ],
 "more_available": false,
 "fetched_at": "2026-12-22T09:00:00+00:00"
}
EVAL_FILE
cat > 'my-titles.txt' <<'EVAL_FILE'
Left the Dough Too Long? Do This
Rye Bread for a First Try
Keep a Starter Alive on Holiday
Pizza Night Dough
Bagels Without a Mixer
Shape a Loaf in One Minute
Whole Wheat, Light Crumb
Flatbread in a Pan
Brioche in One Bowl
Which Bread Knife I Use
EVAL_FILE
