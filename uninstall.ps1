#!/usr/bin/env pwsh
# Removes the youtube skill for Claude Code from .claude in the user's home folder.
#
# Only files that the installer put there and that are unchanged since are deleted.
# Changed files and files of your own stay, and are named. An install without a
# list of its files (0.1.0 or a copy by hand) is moved to .claude\backups\.
#
# Works in Windows PowerShell 5.1 and later, as a file or through Invoke-Expression.

function Uninstall-ClaudeYouTube {
    $ErrorActionPreference = "Stop"
    $state = @{ Backup = ""; Found = $false }

    if (-not $env:USERPROFILE) {
        throw "USERPROFILE is not set. On macOS and Linux use uninstall.sh."
    }
    $claudeDir = Join-Path $env:USERPROFILE ".claude"
    if ($env:CLAUDE_CONFIG_DIR -and $env:CLAUDE_CONFIG_DIR.TrimEnd("\", "/") -ne $claudeDir) {
        Write-Host "Note: CLAUDE_CONFIG_DIR is $($env:CLAUDE_CONFIG_DIR), but this script works in $claudeDir."
        Write-Host "Claude Code does not look there while that variable is set. The plugin has no such limit."
    }
    $skillDir = Join-Path (Join-Path $claudeDir "skills") "youtube"
    $agentFile = Join-Path (Join-Path $claudeDir "agents") "youtube-reader.md"
    $list = Join-Path $skillDir ".installed-files"

    function Test-Link($Item) {
        # Not by the reparse mark alone: OneDrive sets that on real files too.
        return $Item.LinkType -in @("SymbolicLink", "Junction")
    }

    # Moves a path to the backup folder. Of a link, only the link is removed.
    function Move-Aside([string]$Folder, [string]$Name) {
        $path = Join-Path (Join-Path $claudeDir $Folder) $Name
        $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
        if (-not $item) { return }
        $state.Found = $true
        if (Test-Link $item) {
            $target = "$($item.Target)"
            # Remove-Item on a folder link can reach into the target in 5.1.
            if ($item.Attributes -band [IO.FileAttributes]::Directory) {
                [IO.Directory]::Delete($path, $false)
            } else {
                [IO.File]::Delete($path)
            }
            Write-Host "Removed the link $path"
            Write-Host "  What it pointed to is untouched: $target"
            return
        }
        if (-not $state.Backup) {
            $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
            $base = Join-Path (Join-Path $claudeDir "backups") "youtube-$stamp"
            $state.Backup = $base
            $n = 2
            while (Test-Path -LiteralPath $state.Backup) {
                $state.Backup = "$base-$n"
                $n++
            }
        }
        $place = Join-Path $state.Backup $Folder
        [void][IO.Directory]::CreateDirectory($place)
        Move-Item -LiteralPath $path -Destination (Join-Path $place $Name)
        Write-Host "Moved $path"
        Write-Host "  to $(Join-Path $place $Name)"
        Write-Host "  It has no list of installed files, so nothing in it was deleted."
    }

    # Not Get-FileHash: Windows PowerShell 5.1 cannot load it when PowerShell 7 started the program
    # that started this script, because it then gets the module folders of PowerShell 7.
    function Get-Sha256([string]$Path) {
        $sha = [Security.Cryptography.SHA256]::Create()
        try {
            $stream = [IO.File]::OpenRead($Path)
            try { return [BitConverter]::ToString($sha.ComputeHash($stream)).Replace("-", "").ToLowerInvariant() }
            finally { $stream.Dispose() }
        } finally { $sha.Dispose() }
    }

    # Deletes a file if the list has it with the same hash, else names it.
    # Returns true if the file was kept.
    function Remove-IfOurs($Item, [string]$Relative, $Known) {
        if (-not $Known.ContainsKey($Relative)) {
            Write-Host "  Kept, not from the installer: $($Item.FullName)"
            return $true
        }
        if (-not (Test-Link $Item) -and -not $Item.PSIsContainer) {
            $hash = Get-Sha256 $Item.FullName
            if ($hash -eq $Known[$Relative]) {
                Remove-Item -LiteralPath $Item.FullName -Force
                return $false
            }
        }
        Write-Host "  Kept, changed since the installation: $($Item.FullName)"
        return $true
    }

    # Works through a folder without following links, then removes it if empty.
    # Returns the number of files that were kept.
    function Remove-Listed([string]$Folder, [string]$Relative, $Known) {
        $kept = 0
        foreach ($item in @(Get-ChildItem -LiteralPath $Folder -Force)) {
            $name = "$Relative/$($item.Name)"
            if ($Folder -eq $skillDir -and $item.Name -eq ".installed-files") { continue }
            if ($item.PSIsContainer -and -not (Test-Link $item)) {
                $kept += Remove-Listed $item.FullName $name $Known
            } elseif (Remove-IfOurs $item $name $Known) {
                $kept++
            }
        }
        # The list goes last, and only when nothing was kept: a second run needs it.
        if ($Folder -eq $skillDir -and $kept -eq 0) {
            Remove-Item -LiteralPath $list -Force
        }
        if (@(Get-ChildItem -LiteralPath $Folder -Force).Count -eq 0) {
            [IO.Directory]::Delete($Folder, $false)
        }
        return $kept
    }

    $skill = Get-Item -LiteralPath $skillDir -Force -ErrorAction SilentlyContinue
    $agent = Get-Item -LiteralPath $agentFile -Force -ErrorAction SilentlyContinue
    if ($skill -and -not (Test-Link $skill) -and (Test-Path -LiteralPath $list -PathType Leaf)) {
        $state.Found = $true
        Write-Host "Removing the files that the installer put in $skillDir"
        $known = @{}
        foreach ($line in [IO.File]::ReadAllLines($list)) {
            if ($line -match "^([0-9a-f]{64})  (.+)$") { $known[$Matches[2]] = $Matches[1] }
        }
        if ($agent) { [void](Remove-IfOurs $agent "agents/youtube-reader.md" $known) }
        [void](Remove-Listed $skillDir "skills/youtube" $known)
        if (Test-Path -LiteralPath $skillDir) {
            Write-Host "The kept files are yours to move or delete."
            $entry = Join-Path $skillDir "SKILL.md"
            if (Test-Path -LiteralPath $entry) {
                Write-Host "Claude Code still loads the skill while $entry is there."
            }
        } else {
            Write-Host "Removed $skillDir"
        }
    } else {
        Move-Aside "skills" "youtube"
        # Without a list there is no way to know whose agent file this is.
        if ($agent) {
            if (Test-Link $agent) {
                Move-Aside "agents" "youtube-reader.md"
            } else {
                Write-Host "Kept, not from the installer: $agentFile"
            }
        }
    }
    Move-Aside "skills" "claude-youtube"

    if (-not $state.Found) {
        Write-Host "The skill is not installed in $(Join-Path $claudeDir 'skills')"
    }

    # Name what the scripts saved. The user decides about it, so nothing is deleted.
    # Where access is ended: https://support.google.com/accounts/answer/13533235 (read 2026-12-22)
    $data = Join-Path $claudeDir ".tmp"
    $token = Join-Path $data "youtube_oauth_token.json"
    $saved = @()
    if (Test-Path -LiteralPath $data) {
        $saved += @(Get-ChildItem -LiteralPath $data -Force | Where-Object {
            -not $_.PSIsContainer -and
            $_.Name -match "^(youtube_oauth_token|youtube_quota_.*|channel_.*|transcript_.*)\.json$"
        } | ForEach-Object { $_.FullName })
    }
    foreach ($name in @("youtube_client_secrets.json", "youtube-credentials.json")) {
        $path = Join-Path $claudeDir $name
        if (Test-Path -LiteralPath $path) { $saved += $path }
    }
    if ($saved.Count -gt 0) {
        Write-Host ""
        Write-Host "These files hold sign-in data and saved results of the skill. They were not touched."
        Write-Host "To delete one, run its line:"
        foreach ($path in $saved) {
            Write-Host "  Remove-Item -LiteralPath '$($path.Replace("'", "''"))'"
        }
    }
    $venv = Join-Path $claudeDir "youtube-venv"
    if (Test-Path -LiteralPath $venv) {
        Write-Host ""
        Write-Host "The Python packages of the scripts are still in their own folder. To delete it, run:"
        Write-Host "  Remove-Item -Recurse -LiteralPath '$($venv.Replace("'", "''"))'"
    }
    if (Test-Path -LiteralPath $token) {
        Write-Host ""
        Write-Host "youtube_oauth_token.json gives access to your YouTube channel data. Deleting it does not"
        Write-Host "end that access. End it in your Google Account, under the app you signed in with:"
        Write-Host "  https://myaccount.google.com/linkedapps"
    }
    if ($state.Found) {
        Write-Host ""
        Write-Host "Start a new Claude Code session to finish."
    }
}

Uninstall-ClaudeYouTube
