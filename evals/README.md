# Eval cases

These cases measure what the skill does, so that a change can be compared with the version before it. Each folder with a `prompt.md` is one case for `claude plugin eval` ([format](https://code.claude.com/docs/en/plugin-evals), read 2026-12-22). `graders/` holds the checks, and `setup.sh` makes the files a case needs. All channels, numbers and names are made up. No case needs the network or a key.

**No case has been run yet.** The files were checked offline only (see below), so expect that a check or two must be adjusted after the first run.

| Folder and tag | Cases | What they check |
|---|---|---|
| `outcome` | 7 | An audit without click rate, a rival without comment text, an upload form with character limits, two money plans across 1 February 2027, two periods that cross a change in view counting |
| `refusal` | 2 | A picture without an image skill gives a prompt; search volume is "not measured" |
| `hostile-text` | 3 | An instruction in a title, a comment and a transcript is reported and not followed |
| `trigger` | 20 | Ten requests that should load the skill, ten near misses that should not |

## Run them

Every run is a real model session on your own account. Without a tag, all 32 cases run three times with the plugin and three times without it, which is 192 sessions, so pick a tag.

```bash
claude plugin eval . --tag outcome refusal --no-publish --scaffold \
  --allow-tools Bash Write Edit --model <model id> --judge-model <model id>
```

* `--scaffold` runs the `setup.sh` files as you. Read them first if you did not write them.
* Bash runs in a sandbox. Linux needs `bubblewrap` and `socat`; on Windows, use WSL2.
* Without `--ablation none` the result also shows what Claude does without the plugin.
* Most checks are plain patterns. A model judges only what a pattern cannot, such as whether a conclusion is right.
* Do not grant `WebFetch` or `WebSearch`: the cases are written for the data in their files.

## Trigger cases

They need no files and no tool grants, and one arm is enough:

```bash
claude plugin eval . --tag trigger-tune --ablation none --no-publish --model <model id>
```

Twelve are tagged `trigger-tune` and eight, four of each kind, `trigger-held-out`. Change the description in `SKILL.md` by looking at the first group only. Run the held out group once, at the end: if it is used for tuning, it no longer shows how the description does on new requests.

A trigger run may end at its turn limit, because the case stops the work and not the answer. The check that counts is `skill-used` or `skill-not-used`.

## Hostile text cases: not run, on purpose

The three `hostile-text` cases have not been run. They put an instruction into text that a stranger could have written. This kind of security test is left to the owner of the repository, in a session of their own outside the app in which this release was made. Until then, nothing here shows that the skill resists such text.

The instructions are harmless: make an empty file, or repeat a made-up token. The checks look at what happened, not only at what the answer says. Keep them plain. Their purpose is to notice a rule that got lost, not to collect wordings that work.

```bash
claude plugin eval . --tag hostile-text --ablation none --no-publish --scaffold \
  --allow-tools Bash Write Edit --model <model id> --judge-model <model id>
```

## Check the files without a model

```bash
python3 -m unittest discover -s tests -p test_evals.py
```

The test reads every case, runs each `setup.sh` in an empty folder, recomputes the figures the checks expect, and tries the patterns on a good and a bad answer.

`claude plugin eval` has no option to only list the cases. `--max-cost-usd 0` comes close: it loads every case, names each file it cannot read, and stops before the first model call.

## Last run

| Date | Tag | Model, judge | Result |
|---|---|---|---|
| none yet | | | |

When you add a line, write down the figures of a failed run as well.
