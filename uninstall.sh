#!/usr/bin/env bash
# Removes the youtube skill for Claude Code from ~/.claude.
#
# Only files that the installer put there and that are unchanged since are deleted.
# Changed files and files of your own stay, and are named. An install without a
# list of its files (0.1.0 or a copy by hand) is moved to ~/.claude/backups/.
set -euo pipefail

LIST_NAME=".installed-files"
BACKUP=""
FOUND=no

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
        FOUND=yes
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
        printf 'Moved %s\n  to %s\n  It has no list of installed files, so nothing in it was deleted.\n' \
            "$path" "$BACKUP/$1"
        FOUND=yes
    fi
}

# Deletes ~/.claude/$1 if the list has it with the same hash, else names it.
remove_if_ours() {
    local path="$CLAUDE_DIR/$1"
    if [ -f "$path" ] && [ ! -L "$path" ] \
        && grep -Fxq -- "$(sha256 "$path")  $1" "$LIST"; then
        rm -f "$path"
    elif cut -c67- "$LIST" | grep -Fxq -- "$1"; then
        printf '  Kept, changed since the installation: %s\n' "$path"
    else
        printf '  Kept, not from the installer: %s\n' "$path"
    fi
}

remove_listed() {
    local path files
    FOUND=yes
    printf 'Removing the files that the installer put in %s\n' "$SKILL_DIR"
    files=()
    # find does not follow links, so nothing outside the folder is reached.
    while IFS= read -r -d '' path; do
        files+=("$path")
    done < <(find "$SKILL_DIR" ! -type d ! -path "$LIST" -print0)
    if [ "${#files[@]}" -gt 0 ]; then
        for path in "${files[@]}"; do
            remove_if_ours "${path#"$CLAUDE_DIR"/}"
        done
    fi
    path="$CLAUDE_DIR/agents/youtube-reader.md"
    if [ -e "$path" ] || [ -L "$path" ]; then
        remove_if_ours "agents/youtube-reader.md"
    fi

    # The list goes last, and only when nothing was kept: a second run needs it.
    if [ -z "$(find "$SKILL_DIR" ! -type d ! -path "$LIST" -print)" ]; then
        rm -f "$LIST"
    fi
    find "$SKILL_DIR" -depth -type d -exec rmdir {} \; 2>/dev/null || true
    if [ -e "$SKILL_DIR" ]; then
        printf 'The kept files are yours to move or delete.\n'
        if [ -e "$SKILL_DIR/SKILL.md" ]; then
            printf 'Claude Code still loads the skill while %s is there.\n' "$SKILL_DIR/SKILL.md"
        fi
    else
        printf 'Removed %s\n' "$SKILL_DIR"
    fi
}

# Names what the scripts saved. The user decides about it, so nothing is deleted.
# Where access is ended: https://support.google.com/accounts/answer/13533235 (read 2026-12-22)
name_saved_data() {
    local data="$CLAUDE_DIR/.tmp" path shown=no
    for path in "$data"/youtube_oauth_token.json "$data"/youtube_quota_*.json \
        "$data"/channel_*.json "$data"/transcript_*.json \
        "$CLAUDE_DIR"/youtube_client_secrets.json "$CLAUDE_DIR"/youtube-credentials.json; do
        [ -f "$path" ] || continue
        if [ "$shown" = no ]; then
            printf '\nThese files hold sign-in data and saved results of the skill. They were not touched.\n'
            printf 'To delete one, run its line:\n'
            shown=yes
        fi
        printf '  rm %q\n' "$path"
    done
    if [ -d "$CLAUDE_DIR/youtube-venv" ]; then
        printf '\nThe Python packages of the scripts are still in their own folder. To delete it, run:\n'
        printf '  rm -r %q\n' "$CLAUDE_DIR/youtube-venv"
    fi
    if [ -f "$data/youtube_oauth_token.json" ]; then
        printf '\nyoutube_oauth_token.json gives access to your YouTube channel data. Deleting it does not\n'
        printf 'end that access. End it in your Google Account, under the app you signed in with:\n'
        printf '  https://myaccount.google.com/linkedapps\n'
    fi
}

# The scripts know only ~/.claude. Say so to a user who moved the folder.
warn_about_config_dir() {
    if [ -n "${CLAUDE_CONFIG_DIR:-}" ] && [ "${CLAUDE_CONFIG_DIR%/}" != "$HOME/.claude" ]; then
        printf 'Note: CLAUDE_CONFIG_DIR is %s, but this script works in %s.\n' "$CLAUDE_CONFIG_DIR" "$HOME/.claude" >&2
        printf 'Claude Code does not look there while that variable is set. The plugin has no such limit.\n' >&2
    fi
}

main() {
    if [ -z "${HOME:-}" ]; then
        printf 'Error: HOME is not set, so there is no place to look in.\n' >&2
        exit 1
    fi
    CLAUDE_DIR="$HOME/.claude"
    warn_about_config_dir
    SKILL_DIR="$CLAUDE_DIR/skills/youtube"
    LIST="$SKILL_DIR/$LIST_NAME"

    if [ ! -L "$SKILL_DIR" ] && [ -f "$LIST" ]; then
        command -v sha256sum >/dev/null 2>&1 || command -v shasum >/dev/null 2>&1 || {
            printf 'Error: sha256sum or shasum is needed and neither was found. Nothing was changed.\n' >&2
            exit 1
        }
        remove_listed
    else
        set_aside "skills/youtube"
        # Without a list there is no way to know whose agent file this is.
        if [ -L "$CLAUDE_DIR/agents/youtube-reader.md" ]; then
            set_aside "agents/youtube-reader.md"
        elif [ -e "$CLAUDE_DIR/agents/youtube-reader.md" ]; then
            printf 'Kept, not from the installer: %s\n' "$CLAUDE_DIR/agents/youtube-reader.md"
        fi
    fi
    set_aside "skills/claude-youtube"

    if [ "$FOUND" = no ]; then
        printf 'The skill is not installed in %s\n' "$CLAUDE_DIR/skills"
    fi
    name_saved_data
    if [ "$FOUND" = yes ]; then
        printf '\nStart a new Claude Code session to finish.\n'
    fi
}

main "$@"
