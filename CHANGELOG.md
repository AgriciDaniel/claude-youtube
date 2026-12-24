# Changelog

## 1.0.0

The first release with a version you can install as a plugin. Every reference file, command and template was rewritten. Outside facts were read from 2026-12-22 to 2026-12-24 and carry their link; the few that we have only second hand say so.

### Do this when you upgrade

* **Replace your YouTube API key if you ran the scripts in 0.1.0.** An error message could print it. Your Google sign-in keeps working.
* **The folder is now `skills/youtube`**, not `skills/claude-youtube`. The installer moves an old copy to `~/.claude/backups`. The plugin does not, so run the new `uninstall.sh` before you install it. Development links must be made again.
* **The key file `~/.claude/youtube-credentials.json` is no longer read.** Set `YOUTUBE_API_KEY`. The scripts print the one command that takes the key from the old file.
* **Python 3.11 or later** is needed for the scripts and for the price prompt of DataForSEO.
* **DataForSEO stays optional, now with a prompt.** The plugin asks before each call to a server named `dataforseo`, with an estimated price for the 12 tools in its table and without one for any other tool there. It refuses in the modes that skip prompts and in unattended sessions. Claude Code older than 2.1.295 can let a call through if this check fails or runs too long. A server with another name gets no such prompt. A copy made by `install.sh` or `install.ps1` has none either, so it is told to make no DataForSEO call. Set the server up again as the [guide](docs/dataforseo.md) says: it names version 2.8.10, whose tools the skill uses, and keeps your password out of the file.
* **NanoBanana is gone.** The skill writes the image prompt, and the banana-claude plugin can take it over if you have it. Remove the server `nanobanana` from your Claude settings if nothing else uses it; the installer names it if it finds it.
* **A clone made on Windows before this version can keep CRLF line ends**, and bash cannot read such a script. New clones get LF. In an older one, commit or stash your changes, update, and run `git rm -r -q . && git reset -q --hard` in Git Bash or WSL. The [README](README.md#upgrading-from-010) says what this does.

### Corrected

* **Partner Program.** The guide now shows the rules before and after 1 February 2027 side by side: 8,000 hours or 20 million Shorts views for new creators, 10 million Shorts views in 90 days to earn from the Shorts pool, and new terms that partners must accept by 31 January 2027.
* **Music in Shorts** does not lower your own share. It shrinks the shared pool. The real risk is a copyright claim on a Short over one minute, which can block it.
* **Links in Shorts comments and descriptions cannot be clicked.** The way to a long video is the Related video setting.
* **Thumbnail tests** take up to three options. The old command compared its options by predicted click rate, although its own guide said that watch time decides.
* **Shopping affiliate** starts with the early tier at 500 subscribers, not at 10,000. Memberships have up to 6 levels.
* **View counts** changed between 24 and 27 August and on 16 November 2026. `/youtube analyze` checks whether your period crosses one of these days before it says anything about growth.
* **Realistic AI content and paid mentions** have settings in the upload form that the old upload package did not mention.
* **Fixed limits** for click rate and retention, income tables, growth multipliers and best upload days are gone. YouTube says otherwise or no source could be found.
* **Missing data** is reported as missing. The competitor study no longer has to invent an audience section, and the audit gives no grade without data.

### DataForSEO

* The skill no longer tells Claude to call a tool to find out whether the server is there. That call was billed.
* Prices are read from DataForSEO's pages, with links and dates. 0.1.0 named $0.002 to $0.04 per command, but one search volume request alone is about $0.09.
* The country goes into `location_name`. Server 2.8.10 drops the old `location_code` without an error, so the answer can be for another country.
* Volume and difficulty are called what they are: figures for Google, not for YouTube. Price per click is no longer used to guess income.
* The free scripts come first for YouTube search, channels and transcripts, because they can keep text by strangers in a file.
* Not carried over: the tools for websites, page analysis and AI answers that the old reference listed. No command used them.

### New

* You can give the skill a keyword file from any tool, with its source and date.
* `/youtube script` can write for several characters, or for a narrator with characters, when you ask for it. The idea came from saqwild in #1.

### Scripts

* Transcripts prefer the creator's own subtitles and fall back to automatic captions. They understand short time stamps and drop the repeated lines of automatic captions. Reported by [mlubbad](https://github.com/mlubbad) in #6.
* The analytics script asked for two numbers that YouTube does not offer there and failed. It now asks for engaged views and average percentage viewed, ends three days back because of YouTube's delay, and says which report failed. `--start` and `--end` choose a period, and `--channel` gives the totals of the whole channel. `last_day` in the result says whether all reports hold the last day of the range.
* The quota counter follows Google's three daily limits and Pacific Time. A project with a larger quota can set its own limits.
* Channel and search results say how many videos were asked for and how many came back.
* New: `channel_numbers.py` for a channel's own median and outliers, `count_text.py` for titles, descriptions, chapters and posts.
* Signing in is a separate step in your own terminal: `youtube_auth.py --login`.
* `--output FILE` saves a result to a new file and prints only ids, dates and numbers, so that titles by strangers stay out of the conversation.
* `count_text.py` also counts tags, names those that YouTube drops, finds the signs that YouTube refuses in a title, and lists times that may or may not be chapters.
* Saved channel files and transcripts older than 30 days are deleted when a new one is saved. Other files in that folder are left alone.
* No script prints any part of a key. Tokens and saved results are readable only by you.

### Dropped

* `/youtube hook` gives three openings on different ideas instead of five.
* `/youtube ideate` no longer adds a four week plan; `/youtube calendar` makes one.
* The Premiere row of the upload form is now part of Visibility.

### Safety and upkeep

* The commands tell Claude to hand text by strangers to `youtube-reader`, an agent without shell, network or write access. This is an instruction, not a lock. See [SECURITY.md](SECURITY.md) for what this does not cover.
* The installer backs up what it finds, puts everything back if a step fails, and takes a version with `CLAUDE_YOUTUBE_REF`. The uninstaller deletes only unchanged files it installed.
* Tests, checks for new hosts and hidden characters, and a list of all outside facts with the day each must be read again.

## 0.1.0

March 2026. Fourteen commands, reference files, templates and scripts, installed by copying or with `install.sh` and `install.ps1`.
