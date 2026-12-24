# claude-youtube

A [Claude Code](https://claude.com/claude-code) skill for people who run a YouTube channel. It audits channels, finds video ideas, writes scripts, hooks, titles, descriptions and thumbnail briefs, plans Shorts and calendars, reads your Studio numbers, studies competitors, and plans monetisation under the rules that apply on your date.

Version 1.0.0. Outside facts in its reference files carry a link and the date they were read; our own rules of thumb are marked as such. Numbers nobody could trace are gone. It costs nothing to run beyond Claude Code, unless you connect [DataForSEO](#dataforseo-optional), which bills you for each call. No step changes anything on YouTube.

**Coming from 0.1.0?** Read [Upgrading](#upgrading-from-010) first.

## Install

In Claude Code [2.1.275 or later](https://code.claude.com/docs/en/discover-plugins):

```
/plugin install youtube --marketplace AgriciDaniel/claude-youtube
```

Older versions need two steps: `/plugin marketplace add AgriciDaniel/claude-youtube`, then `/plugin install youtube@agricidaniel-youtube`. Claude Code does not update plugins from other people by itself; run `claude plugin update youtube@agricidaniel-youtube` when you want a new version.

**Without the plugin system.** Clone, look at the script, run it:

```bash
git clone https://github.com/AgriciDaniel/claude-youtube.git
cd claude-youtube
./install.sh
```

On Windows, in PowerShell, the last line is `powershell -ExecutionPolicy Bypass -File .\install.ps1`.

It downloads the current version from GitHub, also when you run it from a checkout. It copies the skill to `~/.claude/skills/youtube` and the reading agent to `~/.claude/agents/youtube-reader.md`. Anything already there is moved to a dated folder under `~/.claude/backups` first. Set `CLAUDE_YOUTUBE_REF` to a tag to install that version. To remove the skill, run `./uninstall.sh` (Windows: `powershell -ExecutionPolicy Bypass -File .\uninstall.ps1`): it takes away only files it installed and you did not change.

Use one way or the other. With both, the skill loads twice.

## Commands

Type `/youtube <word>`, or just say what you want. As a plugin the full name is `/youtube:youtube <word>`.

| Command | You get |
|---|---|
| `audit` | a graded look at your channel, the three fixes that matter most, a 30 day plan |
| `ideate` | what to make next, with the reason from your own data |
| `strategy` | position, audience, content pillars, the first 90 days |
| `calendar` | what to publish on which day, at a pace you can keep |
| `script` | a full script with visuals and timing |
| `hook` | openings built on different ideas |
| `thumbnail` | up to three thumbnail briefs for a test, with a ready image prompt for each |
| `seo` | search terms, titles, description, chapters |
| `metadata` | everything to paste and choose in the upload form |
| `shorts` | a Short, alone or leading to a long video |
| `analyze` | what your Studio numbers say, and what to do next |
| `monetize` | where you stand under the Partner Program rules, and which income to start with |
| `competitor` | what other channels do, and where the gaps are |
| `repurpose` | posts, an email, an article outline and clips from one video |

Examples:

```
/youtube audit @yourchannel
/youtube script "Repair a bike chain without tools"
My views dropped in September, here is my export. What happened?
Help me plan and script my next video about meal prep.
```

## What it needs

| | Needed | For |
|---|---|---|
| Claude Code | yes | everything |
| Your numbers from YouTube Studio (typed, export or screenshot) | no | `analyze`, `audit`, `monetize` |
| Python 3.11 or later | no | the data scripts, and the price prompt for DataForSEO |
| A YouTube Data API key (free) | no | public data of any channel |
| Google sign-in for your own channel | no | your private analytics |
| A DataForSEO account (paid) | no | search volume on Google, related terms, trends, YouTube results and comments |

Without any of the optional parts the skill works from what you tell it, and says what it could not check.

**Tested on** Linux (Ubuntu), macOS and Windows, with Python 3.11 and 3.14, by the automatic tests on GitHub. They use made-up answers from YouTube. A real API key and a real Google sign-in have not been tried with this version.

**Hosts.** The scripts talk to `youtube.googleapis.com` and `youtubeanalytics.googleapis.com` for data, `accounts.google.com` and `oauth2.googleapis.com` for the sign-in, and `www.youtube.com` for transcripts. If you connect DataForSEO, its own server talks to that company.

### Data scripts

They use free Google quota and only read. Their packages go into a private environment, where the skill finds them. `<skill folder>` is `~/.claude/skills/youtube` after `install.sh`. With the plugin, ask Claude to set up the YouTube scripts: it shows you these commands with the right folder.

Linux and macOS:

```bash
python3 -I -m venv ~/.claude/youtube-venv
~/.claude/youtube-venv/bin/python -I -m pip install -r <skill folder>/execution/requirements.txt
```

Windows, in PowerShell:

```powershell
py -I -m venv "$HOME\.claude\youtube-venv"
& "$HOME\.claude\youtube-venv\Scripts\python.exe" -I -m pip install -r "<skill folder>\execution\requirements.txt"
```

All versions are pinned with hashes. Intel Macs get an older `cryptography` (48.0.1), the last one with a ready-made file for them, so later fixes to it do not reach them. Transcripts also need a JavaScript runtime for YouTube, by default [Deno](https://deno.com).

**Public data.** Create an API key in the [Google Cloud Console](https://console.cloud.google.com/apis/library/youtube.googleapis.com) with YouTube Data API v3 enabled. Under the key's API restrictions, allow only YouTube Data API v3. In your terminal run `export YOUTUBE_API_KEY="your key"` (PowerShell: `$env:YOUTUBE_API_KEY = "your key"`), and start Claude Code from it. Never paste a key into the chat. If Google gave your project a larger daily quota, set `YOUTUBE_QUOTA_SEARCH` (searches) or `YOUTUBE_QUOTA_UNITS` (all else), or the scripts stop at the default of 100 and 10,000.

**Your own private numbers.** Enable the YouTube Analytics API too, create an OAuth client of type Desktop app, and save its file as `~/.claude/youtube_client_secrets.json`. Then sign in once, in your own terminal:

```bash
~/.claude/youtube-venv/bin/python -I <skill folder>/execution/utils/youtube_auth.py --login
```

On Windows use the `python.exe` from above. While the consent screen is in Testing, Google ends a sign-in after 7 days.

### DataForSEO (optional)

With a DataForSEO account, `seo`, `ideate`, `strategy`, `calendar`, `competitor`, `audit`, `analyze`, `metadata` and `thumbnail` can look up search volume on Google, related terms, trends, and YouTube results and comments. There is no search volume for YouTube itself.

DataForSEO bills you for each call. The plugin asks before each call to a server named `dataforseo`, in Claude Code's permission prompt. It shows an estimated price for the 12 tools in our table, and asks without a price for any other tool of that server. In the modes that skip prompts and in unattended sessions it refuses the call. Claude Code older than 2.1.295 can let a call through if this check fails or runs too long.

A server with another name gets no such prompt. Neither does a copy made by `install.sh` or `install.ps1`, so that copy is told to make no DataForSEO call. [Setup, prices and limits](docs/dataforseo.md).

## What it does not do

* **Search volume on its own.** It comes from your keyword file or from DataForSEO. Without either, the skill says that demand was not measured.
* **Images.** It writes the brief and the prompt. If you have the free [banana-claude](https://github.com/AgriciDaniel/banana-claude) plugin, it can hand the prompt over; that plugin uses your own Google key. From version 4.0.0 on, it shows the plan with its price and asks before it pays for that plan; one yes can cover a set of up to nine pictures. Older versions do not make sure that you are asked.
* **Uploads.** It never publishes, edits or deletes anything on YouTube.
* **Comments.** No script fetches them. Paste or save the ones you want read, or connect DataForSEO.
* **Promises.** No forecast of views, subscribers or income without your own numbers behind it.

## Upgrading from 0.1.0

1. **Move the old copy away first.** The old README told you to copy the skill to `~/.claude/skills/claude-youtube`; it now lives in `~/.claude/skills/youtube`. The installer moves an old copy to `~/.claude/backups` by itself. **The plugin does not:** an old copy would stay and answer `/youtube` in its place. So before you install the plugin, clone this repository and run its `uninstall.sh` (or `uninstall.ps1`), which moves the old copy to the same backup folder. If you linked the old folder for development, link `skills/youtube` again.
2. **DataForSEO stays, the image server goes.** The installer names the two MCP servers of 0.1.0 if it finds them, and changes nothing there.
   * `dataforseo`: the skill still uses it, now only as a plugin, which asks before each call to a server with this name ([what the prompt covers](#dataforseo-optional)). Set it up again as the [guide](docs/dataforseo.md) says: the old entry was in a file that Claude Code does not read for servers, and it named no version.
   * `nanobanana`: nothing here uses it, and its calls can cost money. Remove it unless something else needs it: run `claude mcp remove nanobanana`, or take the entry out of `~/.claude/settings.json`.
3. **The key file is no longer read.** Set `YOUTUBE_API_KEY` instead of using `~/.claude/youtube-credentials.json`. The scripts print the command when they find the old file.
4. **Replace your API key if you ran the scripts in 0.1.0.** An error message could print it. Make a new key in the Google Cloud Console and delete the old one. Your Google sign-in keeps working.
5. **Old advice changed.** Fixed limits for click rate and retention, income tables and "drop the music to earn more" are gone, because YouTube's own pages say otherwise or no source could be found. See the [changelog](CHANGELOG.md).
6. **A clone made on Windows before this version can keep CRLF line ends.** A new clone gets LF. In an older one, Git rewrites only the files that an update changes, and bash stops at a script that still has CRLF, with `\r` in the error. **Commit or stash your changes first.** Then update the clone and run this line in its main folder, in Git Bash or WSL:

   ```bash
   git rm -r -q . && git reset -q --hard
   ```

   It writes all tracked files again. If a tracked file has changes that are not committed, `git rm` stops with an error and nothing is changed. It does not stop during a merge with open conflicts, so finish the merge first. Never run the second half alone: it throws such changes away. A tracked file that you deleted comes back, and files that Git does not track stay. Cloning again into a new folder works too.

## Safety

* Text from other channels is written by strangers. The commands tell Claude to save it to a file (`--output`), to have an agent without shell, network or write access read it, and to treat the report as unverified. This is an instruction, not a lock: without `--output` a script prints everything into the conversation. Your own channel's data and what you paste are read directly.
* Keys come from the environment and are never printed. Sign-in happens in your own terminal and is stored so that only you can read it.
* The one paid source, DataForSEO, is off until you connect it. What the plugin's prompt covers is written [above](#dataforseo-optional).
* What is not covered is written in [SECURITY.md](SECURITY.md).

## Where the facts come from

The reference files in [`skills/youtube/references`](skills/youtube/references) hold them, with links to YouTube Help, Google's developer pages, the FTC and the platforms. Studies by others are marked as secondary sources. [`docs/facts.json`](docs/facts.json) lists every fact with the day it was read and the day it should be read again; a weekly check opens an issue when one is due.

## Contributing

Bug reports with your system and the exact error help most. Read [CONTRIBUTING.md](CONTRIBUTING.md) before a pull request: we read contributed code, we do not run it, and we take no third party services or product links from pull requests.

## License

MIT, see [LICENSE](LICENSE).

Built by [Agrici Daniel](https://agricidaniel.com/about). More: [blog](https://agricidaniel.com/blog), [AI Marketing Hub](https://www.skool.com/ai-marketing-hub), [YouTube](https://www.youtube.com/@AgriciDaniel), [all tools](https://github.com/AgriciDaniel).
