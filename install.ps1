#!/usr/bin/env pwsh
# Installs the youtube skill for Claude Code on Windows:
#   .claude\skills\youtube               the skill
#   .claude\agents\youtube-reader.md     its helper agent
#
# Anything already there is moved to .claude\backups\youtube-<date>-<time>\ first.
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
    $state = @{ Backup = ""; RemovedLink = $false }

    if (-not $env:USERPROFILE) {
        throw "USERPROFILE is not set. On macOS and Linux use install.sh."
    }
    $claudeDir = Join-Path $env:USERPROFILE ".claude"
    $skillsDir = Join-Path $claudeDir "skills"
    $agentsDir = Join-Path $claudeDir "agents"

    # Moves a path to the backup folder. Of a link, only the link is removed.
    function Move-Aside([string]$Folder, [string]$Name) {
        $path = Join-Path (Join-Path $claudeDir $Folder) $Name
        $item = Get-Item -LiteralPath $path -Force -ErrorAction SilentlyContinue
        if (-not $item) { return }
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            $target = "$($item.Target)"
            # Remove-Item on a folder link can reach into the target in 5.1.
            if ($item.Attributes -band [IO.FileAttributes]::Directory) {
                [IO.Directory]::Delete($path, $false)
            } else {
                [IO.File]::Delete($path)
            }
            Write-Host "Removed the link $path"
            Write-Host "  What it pointed to is untouched: $target"
            $state.RemovedLink = $true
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
        Write-Host "Moved your earlier $path"
        Write-Host "  to $(Join-Path $place $Name)"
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
            $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLower()
            $lines += "$hash  $relative"
        }
        # Same format as install.sh writes: UTF-8 without a mark, line feeds only.
        [IO.File]::WriteAllText((Join-Path $stagedSkill $listName), (($lines -join "`n") + "`n"))

        # Swap. The old claude-youtube folder goes too, or both copies would load.
        Move-Aside "skills" "youtube"
        Move-Aside "skills" "claude-youtube"
        Move-Item -LiteralPath $stagedSkill -Destination (Join-Path $skillsDir "youtube")
        if (Test-Path -LiteralPath $stagedAgent -PathType Leaf) {
            Move-Aside "agents" "youtube-reader.md"
            Move-Item -LiteralPath $stagedAgent -Destination (Join-Path $agentsDir "youtube-reader.md")
        }
        $finished = $true
    } finally {
        $env:GIT_TERMINAL_PROMPT = $oldPrompt
        foreach ($folder in @($download, $stage)) {
            if (Test-Path -LiteralPath $folder) {
                Remove-Item -LiteralPath $folder -Recurse -Force -ErrorAction SilentlyContinue
            }
        }
        if (-not $finished -and $state.Backup) {
            Write-Host "The installation did not finish. Your earlier files are in $($state.Backup)"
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
    Write-Host "Start a new Claude Code session and type: /youtube audit"
    Write-Host "To uninstall: irm $homeRepo/raw/HEAD/uninstall.ps1 | iex"
}

Install-ClaudeYouTube
