#!/usr/bin/env bash
# Makes the files of this case in the empty workspace of the run.
set -euo pipefail
cat > 'views.csv' <<'EVAL_FILE'
week_start,views,watch_hours
2026-10-19,10100,580
2026-10-26,9900,570
2026-11-02,10000,575
2026-11-09,10000,575
2026-11-16,11700,670
2026-11-23,11800,680
2026-11-30,11700,675
2026-12-07,11800,675
EVAL_FILE
