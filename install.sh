#!/usr/bin/env bash
# Installs the youtube skill for Claude Code:
#   ~/.claude/skills/youtube               the skill
#   ~/.claude/agents/youtube-reader.md     its helper agent
#
# Anything already there is moved to ~/.claude/backups/youtube-<date>-<time>/ first.
#
# Optional settings:
#   CLAUDE_YOUTUBE_REF   a tag or branch to install; the default branch if unset
#   CLAUDE_YOUTUBE_REPO  another repository to install from
#
# With a pipe, set them for bash and not for curl:
#   curl -fsSL <address of this file> | CLAUDE_YOUTUBE_REF=v1.0.0 bash
set -euo pipefail

HOME_REPO="https://github.com/AgriciDaniel/claude-youtube"
LIST_NAME=".installed-files"
DOWNLOAD=""
STAGE=""
BACKUP=""
FINISHED=no

fail() {
    printf 'Error: %s\n' "$1" >&2
    exit 1
}

clean_up() {
    if [ -n "$DOWNLOAD" ]; then rm -rf "${DOWNLOAD:?}"; fi
    if [ -n "$STAGE" ]; then rm -rf "${STAGE:?}"; fi
    if [ "$FINISHED" = no ] && [ -n "$BACKUP" ]; then
        printf 'The installation did not finish. Your earlier files are in %s\n' "$BACKUP" >&2
    fi
}

sha256() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum <"$1" | cut -c1-64
    else
        shasum -a 256 <"$1" | cut -c1-64
    fi
}

# Moves ~/.claude/$1 to the backup folder. Of a link, only the link is removed.
set_aside() {
    local path="$CLAUDE_DIR/$1" base n target
    if [ -L "$path" ]; then
        target=$(readlink "$path")
        rm -f "$path"
        printf 'Removed the link %s\n  What it pointed to is untouched: %s\n' "$path" "$target"
        REMOVED_LINK=yes
    elif [ -e "$path" ]; then
        if [ -z "$BACKUP" ]; then
            base="$CLAUDE_DIR/backups/youtube-$(date +%Y%m%d-%H%M%S)"
            n=2
            BACKUP="$base"
            while [ -e "$BACKUP" ]; do
                BACKUP="$base-$n"
                n=$((n + 1))
            done
        fi
        mkdir -p "$(dirname "$BACKUP/$1")"
        mv "$path" "$BACKUP/$1"
        printf 'Moved your earlier %s\n  to %s\n' "$path" "$BACKUP/$1"
    fi
}

main() {
    local repo="${CLAUDE_YOUTUBE_REPO:-$HOME_REPO}" ref="${CLAUDE_YOUTUBE_REF:-}"
    local source commit file

    [ -n "${HOME:-}" ] || fail "HOME is not set, so there is no place to install to."
    CLAUDE_DIR="$HOME/.claude"
    REMOVED_LINK=no
    command -v git >/dev/null 2>&1 || fail "git is needed and was not found."
    command -v sha256sum >/dev/null 2>&1 || command -v shasum >/dev/null 2>&1 \
        || fail "sha256sum or shasum is needed and neither was found."

    # Download and check. Nothing in ~/.claude changes before this is done.
    trap clean_up EXIT
    DOWNLOAD=$(mktemp -d)
    source="$DOWNLOAD/source"
    printf 'Downloading claude-youtube%s\n' "${ref:+ at $ref}"
    # git must not read stdin: with a pipe, stdin is this script.
    GIT_TERMINAL_PROMPT=0 git -c advice.detachedHead=false clone --quiet --depth 1 \
        ${ref:+"--branch=$ref"} -- "$repo" "$source" </dev/null \
        || fail "the download failed for the reason git gives above. Nothing was changed."
    [ -f "$source/skills/youtube/SKILL.md" ] \
        || fail "this version has no skills/youtube/SKILL.md; the installer needs 1.0.0 or later. Nothing was changed."
    commit=$(git -C "$source" rev-parse --short HEAD)

    # Build the complete new copy, with its list, next to its final place.
    mkdir -p "$CLAUDE_DIR/skills" "$CLAUDE_DIR/agents"
    STAGE=$(mktemp -d "$CLAUDE_DIR/youtube-install.XXXXXX")
    mkdir "$STAGE/skills" "$STAGE/agents"
    cp -R "$source/skills/youtube" "$STAGE/skills/youtube"
    if [ -f "$source/agents/youtube-reader.md" ]; then
        cp "$source/agents/youtube-reader.md" "$STAGE/agents/youtube-reader.md"
    fi
    (
        cd "$STAGE"
        printf '# Files installed by claude-youtube, commit %s. The uninstaller reads this list.\n' "$commit"
        find skills agents -type f ! -name "$LIST_NAME" -print | LC_ALL=C sort \
            | while IFS= read -r file; do
                printf '%s  %s\n' "$(sha256 "$file")" "$file"
            done
    ) >"$DOWNLOAD/list"
    if grep -Evq '^(# |[0-9a-f]{64}  )' "$DOWNLOAD/list"; then
        fail "the files could not be listed. Nothing was changed."
    fi
    mv "$DOWNLOAD/list" "$STAGE/skills/youtube/$LIST_NAME"

    # Swap. The old claude-youtube folder goes too, or both copies would load.
    set_aside "skills/youtube"
    set_aside "skills/claude-youtube"
    mv "$STAGE/skills/youtube" "$CLAUDE_DIR/skills/youtube"
    if [ -f "$STAGE/agents/youtube-reader.md" ]; then
        set_aside "agents/youtube-reader.md"
        mv "$STAGE/agents/youtube-reader.md" "$CLAUDE_DIR/agents/youtube-reader.md"
    fi
    FINISHED=yes

    printf '\nInstalled in %s (commit %s)\n' "$CLAUDE_DIR/skills/youtube" "$commit"
    if [ -n "$BACKUP" ]; then
        printf 'If you had changed or added files, copy them back from %s\n' "$BACKUP"
    fi
    if [ "$REMOVED_LINK" = yes ]; then
        printf 'To run from your own checkout again, uninstall and then link the new folder names:\n'
        printf '  ln -s <checkout>/skills/youtube ~/.claude/skills/youtube\n'
        printf '  ln -s <checkout>/agents/youtube-reader.md ~/.claude/agents/youtube-reader.md\n'
    fi
    printf 'Start a new Claude Code session and type: /youtube audit\n'
    printf 'To uninstall: curl -fsSL %s/raw/HEAD/uninstall.sh | bash\n' "$HOME_REPO"
}

main "$@"
