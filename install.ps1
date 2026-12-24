#!/usr/bin/env pwsh
# Installs the youtube skill for Claude Code on Windows:
#   .claude\skills\youtube               the skill
#   .claude\agents\youtube-reader.md     its helper agent
#
# Anything already there is moved to .claude\backups\youtube-<date>-<time>\ first.
# If a step fails after that, everything is put back.
#
# Optional settings:
#   $env:CLAUDE_YOUTUBE_REF   a tag or branch to install; the default branch if unset
#   $env:CLAUDE_YOUTUBE_REPO  another repository to install from
#
# Works in Windows PowerShell 5.1 and later, as a file or through Invoke-Expression.
# It throws and does not exit, because exit would close the user's window.

function Install-ClaudeYouTube {
    $ErrorActionPreference = "Stop"
    $homeRepo = "https://github.com/AgriciDaniel/claude-youtube"
    $listName = ".installed-files"
    $oldServer = "nanobanana"
    $extensionServer = "dataforseo"
    $state = @{ Backup = ""; NewBackups = $false; HalfMoved = $false; RemovedLink = $false }
    $undo = New-Object System.Collections.ArrayList  # what was done, the path, the other place

    if (-not $env:USERPROFILE) {
        throw "USERPROFILE is not set. On macOS and Linux use install.sh."
    }
    $claudeDir = Join-Path $env:USERPROFILE ".claude"
    if ($env:CLAUDE_CONFIG_DIR -and $env:CLAUDE_CONFIG_DIR.TrimEnd("\", "/") -ne $claudeDir) {
        Write-Host "Note: CLAUDE_CONFIG_DIR is $($env:CLAUDE_CONFIG_DIR), but this script works in $claudeDir."
        Write-Host "Claude Code does not look there while that variable is set. The plugin has no such limit."
    }
    $skillsDir = Join-Path $claudeDir "skills"
    $agentsDir = Join-Path $claudeDir "agents"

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

    # Moves a path to the backup folder. Of a link, only the link is removed.
    function Move-Aside([string]$Folder, [string]$Name) {
        $path = Join-Path (Join-Path $claudeDir $Folder) $Name
        $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
        if (-not $item) { return }
        # Not by the reparse mark alone: OneDrive sets that on real files too.
        if ($item.LinkType -in @("SymbolicLink", "Junction")) {
            $target = "$($item.Target)"
            # Remove-Item on a folder link can reach into the target in 5.1.
            if ($item.Attributes -band [IO.FileAttributes]::Directory) {
                [IO.Directory]::Delete($path, $false)
            } else {
                [IO.File]::Delete($path)
            }
            [void]$undo.Add(@("link", $path, $target, "$($item.LinkType)"))
            Write-Host "Removed the link $path"
            Write-Host "  What it pointed to is untouched: $target"
            $state.RemovedLink = $true
            return
        }
        if (-not $state.Backup) {
            $state.NewBackups = -not (Test-Path -LiteralPath (Join-Path $claudeDir "backups"))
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
        $place = Join-Path $place $Name
        try {
            Move-Item -LiteralPath $path -Destination $place
        } catch {
            # A move can be a copy and a delete. If only the delete failed, drop the copy.
            if ((Test-Path -LiteralPath $path -PathType Leaf) -and (Test-Path -LiteralPath $place -PathType Leaf) -and
                (Get-Sha256 $path) -eq (Get-Sha256 $place)) {
                Remove-Item -LiteralPath $place -Force
            }
            $state.HalfMoved = Test-Path -LiteralPath $place
            throw "$path could not be moved: $($_.Exception.Message) Close programs that use it, then try again."
        }
        [void]$undo.Add(@("moved", $path, $place, ""))
        Write-Host "Moved your earlier $path"
        Write-Host "  to $place"
    }

    # Undoes the changes in reverse order and says how that went.
    function Restore-Earlier {
        $left = $state.HalfMoved
        for ($i = $undo.Count - 1; $i -ge 0; $i--) {
            $kind, $path, $other, $linkType = $undo[$i]
            try {
                if ($kind -eq "new") {
                    Move-Item -LiteralPath $path -Destination $other
                } elseif (Test-Path -LiteralPath $path) {
                    throw "There is something else at $path"
                } elseif ($kind -eq "moved") {
                    Move-Item -LiteralPath $other -Destination $path
                } else {
                    if (-not $linkType) { $linkType = "SymbolicLink" }
                    [void](New-Item -ItemType $linkType -Path $path -Value $other)
                }
            } catch {
                $left = $true
                if ($kind -eq "link") { Write-Host "Make this link again: $path to $other" }
            }
        }
        if ($state.Backup -and (Test-Path -LiteralPath $state.Backup)) {
            $folders = @(Get-ChildItem -LiteralPath $state.Backup -Recurse -Force -Directory | ForEach-Object { $_.FullName })
            [array]::Reverse($folders)
            $folders += $state.Backup
            if ($state.NewBackups) { $folders += (Join-Path $claudeDir "backups") }
            foreach ($folder in $folders) {
                # Deletes a folder only if it is empty.
                try { [IO.Directory]::Delete($folder, $false) } catch { continue }
            }
        }
        if ($left) {
            Write-Host "The installation did not finish, and not everything could be put back."
            if ($state.Backup -and (Test-Path -LiteralPath $state.Backup)) {
                Write-Host "Your earlier files are in $($state.Backup)"
            }
        } elseif ($undo.Count) {
            Write-Host "The installation did not finish. Everything was put back as it was."
        }
    }

    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw "git is needed and was not found."
    }
    $repo = $homeRepo
    if ($env:CLAUDE_YOUTUBE_REPO) { $repo = $env:CLAUDE_YOUTUBE_REPO }
    $ref = $env:CLAUDE_YOUTUBE_REF

    $id = [Guid]::NewGuid().ToString("N")
    $download = Join-Path ([IO.Path]::GetTempPath()) "claude-youtube-$id"
    $stage = Join-Path $claudeDir "youtube-install-$id"
    $finished = $false
    $oldPrompt = $env:GIT_TERMINAL_PROMPT

    try {
        # Download and check. Nothing in .claude changes before this is done.
        Write-Host "Downloading claude-youtube $ref"
        $gitArgs = @("-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1")
        if ($ref) { $gitArgs += "--branch=$ref" }
        $gitArgs += @("--", $repo, $download)
        # 5.1 can turn anything git writes to its error stream into an exception.
        $ErrorActionPreference = "Continue"
        $env:GIT_TERMINAL_PROMPT = "0"
        & git $gitArgs
        $gitExit = $LASTEXITCODE
        $ErrorActionPreference = "Stop"
        if ($gitExit -ne 0) {
            throw "The download failed for the reason git gives above. Nothing was changed."
        }
        $newSkill = Join-Path (Join-Path $download "skills") "youtube"
        if (-not (Test-Path -LiteralPath (Join-Path $newSkill "SKILL.md") -PathType Leaf)) {
            throw "This version has no skills/youtube/SKILL.md; the installer needs 1.0.0 or later. Nothing was changed."
        }
        $commit = & git -C $download rev-parse --short HEAD

        # Build the complete new copy, with its list, next to its final place.
        $stageSkills = Join-Path $stage "skills"
        $stageAgents = Join-Path $stage "agents"
        foreach ($folder in @($skillsDir, $agentsDir, $stageSkills, $stageAgents)) {
            [void][IO.Directory]::CreateDirectory($folder)
        }
        $stagedSkill = Join-Path $stageSkills "youtube"
        $stagedAgent = Join-Path $stageAgents "youtube-reader.md"
        Copy-Item -LiteralPath $newSkill -Destination $stagedSkill -Recurse -Force
        $newAgent = Join-Path (Join-Path $download "agents") "youtube-reader.md"
        if (Test-Path -LiteralPath $newAgent -PathType Leaf) {
            Copy-Item -LiteralPath $newAgent -Destination $stagedAgent
        }
        $root = (Get-Item -LiteralPath $stage -Force).FullName
        $lines = @("# Files installed by claude-youtube, commit $commit. The uninstaller reads this list.")
        foreach ($file in @(Get-ChildItem -LiteralPath $root -Recurse -Force | Where-Object { -not $_.PSIsContainer })) {
            $relative = $file.FullName.Substring($root.Length + 1).Replace("\", "/")
            $hash = Get-Sha256 $file.FullName
            $lines += "$hash  $relative"
        }
        # Same format as install.sh writes: UTF-8 without a mark, line feeds only.
        [IO.File]::WriteAllText((Join-Path $stagedSkill $listName), (($lines -join "`n") + "`n"))

        # Swap. The old claude-youtube folder goes too, or both copies would load.
        Move-Aside "skills" "youtube"
        Move-Aside "skills" "claude-youtube"
        $place = Join-Path $skillsDir "youtube"
        Move-Item -LiteralPath $stagedSkill -Destination $place
        [void]$undo.Add(@("new", $place, $stagedSkill, ""))
        if (Test-Path -LiteralPath $stagedAgent -PathType Leaf) {
            Move-Aside "agents" "youtube-reader.md"
            $place = Join-Path $agentsDir "youtube-reader.md"
            Move-Item -LiteralPath $stagedAgent -Destination $place
            [void]$undo.Add(@("new", $place, $stagedAgent, ""))
        }
        $finished = $true
    } finally {
        $env:GIT_TERMINAL_PROMPT = $oldPrompt
        if (-not $finished) { Restore-Earlier }
        foreach ($folder in @($download, $stage)) {
            if (Test-Path -LiteralPath $folder) {
                Remove-Item -LiteralPath $folder -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
    }

    Write-Host ""
    Write-Host "Installed in $(Join-Path $skillsDir 'youtube') (commit $commit)"
    if ($state.Backup) {
        Write-Host "If you had changed or added files, copy them back from $($state.Backup)"
    }
    if ($state.RemovedLink) {
        Write-Host "To run from your own checkout again, uninstall and then link the new folder names:"
        Write-Host "  <checkout>\skills\youtube  and  <checkout>\agents\youtube-reader.md"
    }
    # The README of 0.1.0 had people add two paid MCP servers. Only looks for their names and changes nothing.
    $found = @()
    foreach ($file in @((Join-Path $claudeDir "settings.json"), (Join-Path $env:USERPROFILE ".claude.json"))) {
        foreach ($server in @($oldServer, $extensionServer)) {
            try {
                $named = Select-String -LiteralPath $file -Pattern "`"$server`"\s*:\s*\{" -Quiet -ErrorAction Stop
            } catch { $named = $false }  # no such file, or it cannot be read
            if ($named) {
                $found += $server
                if ($server -eq $oldServer) {
                    Write-Host "Note: $file still names the MCP server $server."
                } else {
                    Write-Host "Note: $file names the MCP server $server. It was not changed."
                }
            }
        }
    }
    if ($found -contains $oldServer) {
        Write-Host "This skill no longer uses $oldServer, and its calls can cost money. If nothing else needs it, remove it:"
        Write-Host "run `"claude mcp remove $oldServer`", or take its entry out of that file."
    }
    if ($found -contains $extensionServer) {
        Write-Host "Calls made through $extensionServer cost money. Only the plugin has the prompt that shows the price before each one,"
        Write-Host "so this copy of the skill is told to make none. If it is connected (/mcp shows that), other skills and your own requests still can."
        Write-Host "Setup and limits: $homeRepo/blob/HEAD/docs/$extensionServer.md"
    }
    Write-Host "Start a new Claude Code session and type: /youtube audit"
    Write-Host "To uninstall: irm $homeRepo/raw/HEAD/uninstall.ps1 | iex"
}

Install-ClaudeYouTube
