# DataForSEO, optional

DataForSEO sells search data through an API. With an account there, the skill can look up search volume on Google, related terms and trends for titles and topics, and read YouTube results and comments. **The skill works without it,** from your Studio reports and the free scripts. Search volume comes from a keyword file, if you give it one, or from DataForSEO, if you connect it. Without either, the skill says that demand was not measured.

We read the linked pages on 2026-12-24. We did not make an account or a paid call for this version, so the setup below and the prices are not tested with a real bill.

## What it costs

You pay DataForSEO, not us. The [smallest top-up is $50](https://dataforseo.com/pricing), without a subscription. One request for search volume is about $0.09, for 1 or for 1,000 keywords; most other calls here are between $0.002 and $0.03. The full table, with links and dates, is in [dataforseo-integration.md](../skills/youtube/references/dataforseo-integration.md#tools-and-prices). Prices change, and DataForSEO decides the real charge.

The README of 0.1.0 named $0.002 to $0.04 per command. That was too low: one search volume request alone costs more.

## What asks you before a call

* **The plugin asks before each call to a server named `dataforseo`.** Its hook, [`hooks/dataforseo_guard.py`](../hooks/dataforseo_guard.py), uses Claude Code's permission prompt. The prompt shows an estimated price for the 12 tools in [our table](../skills/youtube/references/dataforseo-integration.md#tools-and-prices). For any other tool of that server it asks without a price. There is no budget and no yes for several calls.
* **It refuses in the modes that skip prompts** (`bypassPermissions` and `dontAsk`) and in a session that Claude Code marks as unattended. In a `claude -p` run without that mark it asks, and Claude Code [denies the call](https://code.claude.com/docs/en/hooks) unless something you set up approves it. It also refuses if no Python starts it.
* **Only the plugin has the hook.** `install.sh` and `install.ps1` copy the skill without it. That copy is told to make no DataForSEO call. To use the data there, give the skill a keyword file.
* **It is on for all your work.** While the plugin is on, it also asks when another skill makes the call.
* **What it is not:** a call to a server with another name, or outside Claude Code, gets no prompt from it, and it does not add up what you spent. So set a daily limit at DataForSEO as well: requests over it [are refused](https://dataforseo.com/help-center/limit-my-payments).

**Your version of Claude Code matters.** From [2.1.295](https://code.claude.com/docs/en/hooks) on, it also refuses the call if the hook fails, is stopped or runs too long. Older versions can let the call through then, without our prompt.

**On Windows,** Claude Code runs the hook in Git Bash, or [in PowerShell if Git Bash is not installed](https://code.claude.com/docs/en/hooks). Its command is written for Git Bash, and our tests do not run that command on Windows. If every call is refused there, install [Git for Windows](https://git-scm.com/downloads/win) and start a new session.

**A second lock.** Do not choose "don't ask again" for these tools. Claude Code's documentation does not say whether the hook's question still appears after that. An ask rule does hold: Claude Code [approves such a call by itself in no mode](https://code.claude.com/docs/en/permission-modes). Add it to `~/.claude/settings.json`, next to what is there, or under Ask in `/permissions`:

```json
{
  "permissions": {
    "ask": ["mcp__dataforseo__*"]
  }
}
```

## Set it up

1. **Install the skill as a plugin**, as the [README](../README.md#install) says. You also need Node.js for the server and Python for the price prompt. The plugin starts Python as `python3`, `python` or `py`; if none of them works in your terminal, it refuses every call.
2. **Make an account** at DataForSEO and set a daily limit in its API settings. The API password is not your account password; [the dashboard shows it](https://app.dataforseo.com/api-access).
3. **Put the two values into your environment**, in the terminal from which you start Claude Code, never into the chat:

   ```bash
   export DATAFORSEO_USERNAME="your login"
   read -rs DATAFORSEO_PASSWORD && export DATAFORSEO_PASSWORD
   ```

   PowerShell: `$env:DATAFORSEO_USERNAME = "your login"`, and the same for the password.
4. **Add the server** to a file `.mcp.json` in the folder where you work on your channel. The file holds the names of the two variables, not their values:

   ```json
   {
     "mcpServers": {
       "dataforseo": {
         "command": "npx",
         "args": ["-y", "dataforseo-mcp-server@2.8.10"],
         "env": {
           "DATAFORSEO_USERNAME": "${DATAFORSEO_USERNAME}",
           "DATAFORSEO_PASSWORD": "${DATAFORSEO_PASSWORD}",
           "ENABLED_MODULES": "SERP,KEYWORDS_DATA,DATAFORSEO_LABS"
         }
       }
     }
   }
   ```

   Keep the name `dataforseo`: the hook goes by it. `npx` downloads the server from npm and runs it on your computer.
5. **Start Claude Code in that folder,** allow the server when it asks, and look at `/mcp`. This makes no paid call.

To disconnect, take the entry out of `.mcp.json`.

**Why 2.8.10.** The skill uses the tools of the 2.x server, as 0.1.0 did, and this is the version our [claude-seo](https://github.com/AgriciDaniel/claude-seo) is written for. DataForSEO calls 2.x [deprecated](https://github.com/dataforseo/mcp-server-typescript-deprecated) and no longer maintains it. The [3.x server](https://github.com/dataforseo/mcp-server-typescript) has other tools, which this skill does not use. If you connect it under the same name, the hook still asks, but without a price.

**If you set it up for 0.1.0.** Its README put the server into `~/.claude/settings.json`. Claude Code reads servers from [`.mcp.json` and `~/.claude.json`](https://code.claude.com/docs/en/mcp), so make the entry above, take the old one out, and take the version `2.8.10` with it: the old entry had none, and without one npm gives you the newest server.

## Without connecting anything

Give the skill a file with keyword, monthly searches, country, language, source and date, from any keyword tool:

```
/youtube seo "Repair a bike chain without tools", my keyword file is keyword-volume.csv
```
