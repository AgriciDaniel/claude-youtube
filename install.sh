#!/usr/bin/env bash
# Installs the youtube skill for Claude Code:
#   ~/.claude/skills/youtube               the skill
#   ~/.claude/agents/youtube-reader.md     its helper agent
#
# Anything already there is moved to ~/.claude/backups/youtube-<date>-<time>/ first.
# If a step fails after that, everything is put back.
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
OLD_SERVER="nanobanana"
EXTENSION_SERVER="dataforseo"
DOWNLOAD=""
STAGE=""
BACKUP=""
NEW_BACKUPS=no
HALF_MOVED=no
UNDO=()  # three entries for each change: what was done, the path, the other place
FINISHED=no

fail() {
    printf 'Error: %s\n' "$1" >&2
    exit 1
}

# Undoes the changes in reverse order and says how that went.
put_back() {
    local i=${#UNDO[@]} path other left="$HALF_MOVED"
    while [ "$i" -gt 0 ]; do
        i=$((i - 3))
        path="${UNDO[i + 1]}"
        other="${UNDO[i + 2]}"
        case "${UNDO[i]}" in
            new) mv "$path" "$other" || left=yes ;;
            moved) { [ ! -e "$path" ] && mv "$other" "$path"; } || left=yes ;;
            link)
                { [ ! -e "$path" ] && ln -s "$other" "$path"; } || {
                    left=yes
                    printf 'Make this link again: %s to %s\n' "$path" "$other" >&2
                } ;;
        esac
    done
    if [ -n "$BACKUP" ]; then
        find "$BACKUP" -depth -type d -exec rmdir {} \; 2>/dev/null
        if [ "$NEW_BACKUPS" = yes ]; then rmdir "$CLAUDE_DIR/backups" 2>/dev/null; fi
    fi
    if [ "$left" = yes ]; then
        printf 'The installation did not finish, and not everything could be put back.\n' >&2
        if [ -d "$BACKUP" ]; then
            printf 'Your earlier files are in %s\n' "$BACKUP" >&2
        fi
    elif [ "${#UNDO[@]}" -gt 0 ]; then
        printf 'The installation did not finish. Everything was put back as it was.\n' >&2
    fi
}

clean_up() {
    set +e
    if [ "$FINISHED" = no ]; then put_back; fi
    if [ -n "$DOWNLOAD" ]; then rm -rf "${DOWNLOAD:?}"; fi
    if [ -n "$STAGE" ]; then rm -rf "${STAGE:?}"; fi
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
    local path="$CLAUDE_DIR/$1" base n target place
    if [ -L "$path" ]; then
        target=$(readlink "$path")
        rm -f "$path"
        UNDO+=(link "$path" "$target")
        printf 'Removed the link %s\n  What it pointed to is untouched: %s\n' "$path" "$target"
        REMOVED_LINK=yes
    elif [ -e "$path" ]; then
        if [ -z "$BACKUP" ]; then
            [ -d "$CLAUDE_DIR/backups" ] || NEW_BACKUPS=yes
            base="$CLAUDE_DIR/backups/youtube-$(date +%Y%m%d-%H%M%S)"
            n=2
            BACKUP="$base"
            while [ -e "$BACKUP" ]; do
                BACKUP="$base-$n"
                n=$((n + 1))
            done
        fi
        place="$BACKUP/$1"
        mkdir -p "$(dirname "$place")"
        if ! mv "$path" "$place"; then
            # Between two disks a move is a copy and a delete. If only the delete failed, drop the copy.
            if [ -f "$path" ] && [ -f "$place" ] && cmp -s "$path" "$place"; then rm -f "$place"; fi
            if [ -e "$place" ]; then HALF_MOVED=yes; fi
            fail "$path could not be moved, for the reason above. Close programs that use it, then try again."
        fi
        UNDO+=(moved "$path" "$place")
        printf 'Moved your earlier %s\n  to %s\n' "$path" "$place"
    fi
}

# Moves $1 from the prepared copy to its place in ~/.claude.
put_in_place() {
    mv "$STAGE/$1" "$CLAUDE_DIR/$1" || fail "$CLAUDE_DIR/$1 could not be written."
    UNDO+=(new "$CLAUDE_DIR/$1" "$STAGE/$1")
}

# The scripts know only ~/.claude. Say so to a user who moved the folder.
warn_about_config_dir() {
    if [ -n "${CLAUDE_CONFIG_DIR:-}" ] && [ "${CLAUDE_CONFIG_DIR%/}" != "$HOME/.claude" ]; then
        printf 'Note: CLAUDE_CONFIG_DIR is %s, but this script works in %s.\n' "$CLAUDE_CONFIG_DIR" "$HOME/.claude" >&2
        printf 'Claude Code does not look there while that variable is set. The plugin has no such limit.\n' >&2
    fi
}

names_server() {
    grep -Eiq "\"$2\"[[:space:]]*:[[:space:]]*[{]" "$1" 2>/dev/null
}

# The README of 0.1.0 had people add two paid MCP servers. Only looks for their names and changes nothing.
name_paid_servers() {
    local file old=no extension=no
    for file in "$CLAUDE_DIR/settings.json" "$HOME/.claude.json"; do
        if names_server "$file" "$OLD_SERVER"; then
            printf 'Note: %s still names the MCP server %s.\n' "$file" "$OLD_SERVER"
            old=yes
        fi
        if names_server "$file" "$EXTENSION_SERVER"; then
            printf 'Note: %s names the MCP server %s. It was not changed.\n' "$file" "$EXTENSION_SERVER"
            extension=yes
        fi
    done
    if [ "$old" = yes ]; then
        printf 'This skill no longer uses %s, and its calls can cost money. If nothing else needs it, remove it:\n' "$OLD_SERVER"
        printf 'run "claude mcp remove %s", or take its entry out of that file.\n' "$OLD_SERVER"
    fi
    if [ "$extension" = yes ]; then
        printf 'Calls made through %s cost money. Only the plugin has the prompt that shows the price before each one,\n' "$EXTENSION_SERVER"
        printf 'so this copy of the skill is told to make none. If it is connected (/mcp shows that), other skills and your own requests still can.\n'
        printf 'Setup and limits: %s/blob/HEAD/docs/%s.md\n' "$HOME_REPO" "$EXTENSION_SERVER"
    fi
}

main() {
    local repo="${CLAUDE_YOUTUBE_REPO:-$HOME_REPO}" ref="${CLAUDE_YOUTUBE_REF:-}"
    local source commit file

    [ -n "${HOME:-}" ] || fail "HOME is not set, so there is no place to install to."
    CLAUDE_DIR="$HOME/.claude"
    warn_about_config_dir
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
    put_in_place "skills/youtube"
    if [ -f "$STAGE/agents/youtube-reader.md" ]; then
        set_aside "agents/youtube-reader.md"
        put_in_place "agents/youtube-reader.md"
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
    name_paid_servers
    printf 'Start a new Claude Code session and type: /youtube audit\n'
    printf 'To uninstall: curl -fsSL %s/raw/HEAD/uninstall.sh | bash\n' "$HOME_REPO"
}

main "$@"
