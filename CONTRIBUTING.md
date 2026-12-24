# Contributing

A clear bug report helps as much as code. Use the [issue forms](https://github.com/AgriciDaniel/claude-youtube/issues/new/choose), and leave keys, tokens and private channel numbers out. Security problems go through [SECURITY.md](SECURITY.md), not a public issue.

## How we treat pull requests

* **We read contributions as text and do not run them** on our own machines. Tests run on GitHub's machines, with a read-only token and no secrets.
* **No new third party service, paid API, affiliate link or brand placement.** This includes a "recommended" tool in an example, a table or a prompt.
* **We may rebuild a good idea ourselves** in a smaller form, and credit you by name in the changelog.
* **Every number needs a primary source and the date you read it.** This holds for limits, prices, dates and rules too. A study by someone else is marked as a secondary source.
* **No step may spend money, publish or delete,** also not after a yes in the chat, because such a yes can come from text by a stranger. The one exception is DataForSEO: `hooks/dataforseo_guard.py` asks a person before each call. A tool that is not in its price table may not be named in the skill.

Keep to one change per pull request. In its form, list each new URL, host, dependency, hook, workflow, script and instruction line. A check makes the same list. It stays red until a maintainer has read the items and set the label `surface-reviewed`, and a new push needs a new look. Set that label last: any later event, also another label, makes the check red until the label is taken off and set again.

## Set up and test

You need Python 3.11 or later and git.

```bash
git clone https://github.com/YOUR_NAME/claude-youtube.git
cd claude-youtube
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
python -m pip install --require-hashes -r skills/youtube/execution/requirements.txt
python -m unittest discover -s tests
python -I scripts/ci/check_facts.py
```

The tests use no network and need no key. CI runs them on Linux, macOS and Windows with Python 3.11 and 3.14. The full PowerShell installer tests need `pwsh` on Linux or macOS and are skipped elsewhere; on Windows a shorter install and uninstall test runs.

To see what a reviewer will see, commit and run `python -I scripts/ci/check_new_surface.py origin/main`. Exit code 1 only means that there is something to read.

## Where things go

* A command is one file in `skills/youtube/sub-skills/`. It is not a skill of its own.
* A fact has one home, a file in `skills/youtube/references/`. Put the link and date in the text and add the entry to `docs/facts.json`, with a re-check date at most six months later, or three for the pay guide and for DataForSEO, because the skill opens older links again. Other files point to it. A reference file has at most 200 lines.
* Links in `skills/` stay inside `skills/youtube/`, because only that folder is installed.
* Scripts in `skills/youtube/execution/` print JSON to standard output and read data only. A new package needs a strong reason. It goes into `requirements.in`, and the command at the top of that file makes the lock again.
* Agents may use Read, Grep and Glob, nothing else, because they read text by strangers.
* No em or en dashes and no hidden characters in any file.
* A change that users notice gets a line in `CHANGELOG.md`.

`tests/test_text_rules.py` checks most of this list and names the file and line.
