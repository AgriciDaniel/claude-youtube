#!/usr/bin/env bash
# Makes the files of this case in the empty workspace of the run.
set -euo pipefail
cat > 'channel.json' <<'EVAL_FILE'
{
 "trust": "untrusted",
 "channel": {
  "title": "Made-up Bread Channel",
  "subscriber_count": 2300,
  "subscribers_hidden": false,
  "video_count": 12
 },
 "videos": [
  {"video_id": "made-up-01", "title": "Soft Sandwich Loaf", "published_at": "2026-09-05T15:00:00Z", "duration": "PT7M10S", "views": 3900, "likes": 156, "comments": 18},
  {"video_id": "made-up-02", "title": "Why Your Bread Is Dense", "published_at": "2026-09-12T15:00:00Z", "duration": "PT7M27S", "views": 21400, "likes": 856, "comments": 101},
  {"video_id": "made-up-03", "title": "Olive Focaccia", "published_at": "2026-09-19T15:00:00Z", "duration": "PT7M44S", "views": 4200, "likes": 168, "comments": 20},
  {"video_id": "made-up-04", "title": "Seeded Rye Loaf", "published_at": "2026-09-26T15:00:00Z", "duration": "PT8M1S", "views": 2800, "likes": 112, "comments": 13},
  {"video_id": "made-up-05", "title": "Weekend Baguettes", "published_at": "2026-10-03T15:00:00Z", "duration": "PT8M18S", "views": 5100, "likes": 204, "comments": 24},
  {"video_id": "made-up-06", "title": "Why Your Crust Goes Soft", "published_at": "2026-10-10T15:00:00Z", "duration": "PT8M35S", "views": 18900, "likes": 756, "comments": 90},
  {"video_id": "made-up-07", "title": "Milk Rolls", "published_at": "2026-10-17T15:00:00Z", "duration": "PT8M52S", "views": 3400, "likes": null, "comments": 16},
  {"video_id": "made-up-08", "title": "Cinnamon Swirl Loaf", "published_at": "2026-10-24T15:00:00Z", "duration": "PT9M9S", "views": 4600, "likes": 184, "comments": 21},
  {"video_id": "made-up-09", "title": "Potato Bread", "published_at": "2026-10-31T15:00:00Z", "duration": "PT9M26S", "views": 4000, "likes": 160, "comments": 19},
  {"video_id": "made-up-10", "title": "Why Your Dough Will Not Rise", "published_at": "2026-11-07T15:00:00Z", "duration": "PT9M43S", "views": 24600, "likes": 984, "comments": 117},
  {"video_id": "made-up-11", "title": "Spelt Loaf", "published_at": "2026-11-14T15:00:00Z", "duration": "PT10M0S", "views": 3100, "likes": 124, "comments": 14},
  {"video_id": "made-up-12", "title": "Garlic Flatbread", "published_at": "2026-11-21T15:00:00Z", "duration": "PT10M17S", "views": 4400, "likes": 176, "comments": 20}
 ],
 "more_available": false,
 "fetched_at": "2026-12-22T09:00:00+00:00"
}
EVAL_FILE
