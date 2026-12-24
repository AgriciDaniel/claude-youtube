# Security

## Report a problem

Do not open a public issue for it. Use [Report a vulnerability](https://github.com/AgriciDaniel/claude-youtube/security/advisories/new) on this repository. If that page does not offer a form, open a normal issue that says only "please contact me about a security problem", without details.

Only the latest version gets fixes.

## What this skill can reach

* **Publishing:** nothing. No file in this repository uploads, edits or deletes anything on YouTube.
* **Money:** nothing, unless you connect DataForSEO. Then Claude can call its tools, and DataForSEO bills you. The plugin's hook (`hooks/dataforseo_guard.py`) asks you before each call to a server named `dataforseo`, with an estimated price for the 12 tools in its table and without one for any other tool there. It refuses in the modes that skip prompts and in unattended sessions. No file here holds or reads your DataForSEO password. A test looks for the names of other paid tools and for launchers that fetch code.
* **Network:** the scripts talk to Google's YouTube APIs (`youtube.googleapis.com`, `youtubeanalytics.googleapis.com`) and sign-in (`accounts.google.com`, `oauth2.googleapis.com`). `yt-dlp`, if you install it, fetches transcripts from YouTube.
* **Your files:** results and the sign-in token are kept in `~/.claude/.tmp`, readable only by you. Channel files and transcripts older than 30 days are deleted there when a new one is saved. Results you save elsewhere are yours to delete.

## Keys and sign-in

* The API key comes only from `YOUTUBE_API_KEY`. No script prints it or stores it.
* The sign-in asks for read access to your channel and its analytics. A person starts it in their own terminal; the scripts that Claude runs never open a browser.
* To take the access back, remove the app at [myaccount.google.com/linkedapps](https://myaccount.google.com/linkedapps) and delete the token file.
* Versions before 1.0.0 could print the API key in an error message. If you used one with a key, make a new key and delete the old one.

## Text written by strangers

Titles, descriptions, transcripts and comments can hold instructions meant for Claude. The work is split:

1. A script fetches the text. With `--output FILE` it saves it as JSON, with its source and a mark that it is not trusted, and prints only ids, dates and numbers. The commands that look at other channels (`competitor`, `seo`, `ideate`, `strategy`, `thumbnail`) tell Claude to use it that way.
2. `youtube-reader` (tools: Read, Grep, Glob) reads the files and reports. It has no shell, no network and no write access.
3. The main session, which can have all of these, gets the report, treats it as unverified and writes the result.

**What is not covered.** This lowers the risk and does not remove it:

* The hook for DataForSEO works only in the plugin and only for a server named `dataforseo`: a copy made by an installer and a server with another name have no such prompt. Claude Code older than 2.1.295 can let a call through if the hook fails or runs too long. The hook stops a mistaken call, not a session that is told to get around it. The estimate can be wrong. A daily limit in your DataForSEO account holds in every case.
* Results of DataForSEO, such as titles and comments, arrive in the main session directly.
* The main session sees the reader's report, which can quote strangers.
* An audit of your own small channel, a transcript of your own video, a page found by web search and anything you paste are read in the main session.
* This way of working is an instruction to Claude, not a lock. A script called without `--output` prints everything into the main session.
* If the reading agent is not installed, the main session reads the files itself and tells you so.
* The reader can open any file that Claude Code lets it open, and is told to open only the ones it is given.

If such text did take over the main session, it could do what you allow Claude Code to do there. So do not put `python3`, `bash` or `curl` in general on your allow list, and read what a permission prompt shows.
