#!/bin/sh
# Install the beautiful-readme skill where a coding agent will find it.
#
#   ./install.sh                  Claude Code and ~/.agents (Cursor, Codex, and others)
#   ./install.sh --claude         ~/.claude/skills/beautiful-readme only
#   ./install.sh --agents         ~/.agents/skills/beautiful-readme only
#   ./install.sh --project [DIR]  DIR/.agents/skills/beautiful-readme (default: current directory)
#   ./install.sh --dir PATH       PATH/beautiful-readme, for any other skills directory
#   ./install.sh --link ...       Symlink this checkout instead of copying (for development)
#   ./install.sh --uninstall ...  Remove the skill from the chosen locations
#
# Only the files the skill needs at run time are copied: SKILL.md, references/,
# scripts/, the two banner templates, and the license. No network, no sudo.

set -eu

NAME="beautiful-readme"
SOURCE="$(cd "$(dirname "$0")" && pwd)"
MODE="copy"
ACTION="install"
TARGETS=""

usage() {
  sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'
}

add_target() {
  TARGETS="${TARGETS}${TARGETS:+
}$1"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --claude) add_target "$HOME/.claude/skills" ;;
    --agents) add_target "$HOME/.agents/skills" ;;
    --project)
      if [ $# -gt 1 ] && [ "${2#--}" = "$2" ]; then
        add_target "$2/.agents/skills"
        shift
      else
        add_target "$PWD/.agents/skills"
      fi
      ;;
    --dir)
      [ $# -gt 1 ] || { echo "install.sh: --dir needs a path" >&2; exit 2; }
      add_target "$2"
      shift
      ;;
    --link) MODE="link" ;;
    --uninstall) ACTION="uninstall" ;;
    -h|--help) usage; exit 0 ;;
    *) echo "install.sh: unknown option: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done

if [ -z "$TARGETS" ]; then
  add_target "$HOME/.claude/skills"
  add_target "$HOME/.agents/skills"
fi

[ -f "$SOURCE/SKILL.md" ] || { echo "install.sh: SKILL.md not found next to this script" >&2; exit 1; }

install_into() {
  dest="$1/$NAME"
  mkdir -p "$1"
  # A checkout cloned straight into a skills directory is already installed.
  # Compare physical paths, so a symlinked home directory cannot hide that.
  if [ -d "$dest" ] && [ ! -L "$dest" ] && [ "$(cd "$dest" && pwd -P)" = "$(cd "$SOURCE" && pwd -P)" ]; then
    echo "skipped    $dest (this checkout is already there)"
    return
  fi
  # Replace a previous install, so files removed upstream do not linger.
  if [ -L "$dest" ]; then
    rm "$dest"
  elif [ -d "$dest" ]; then
    if [ -f "$dest/SKILL.md" ]; then
      rm -rf "$dest"
    elif ! rmdir "$dest" 2>/dev/null; then
      # Not empty, and not a skill: somebody else's files.
      echo "install.sh: $dest exists and is not a skill. Not touching it." >&2
      exit 1
    fi
  fi
  if [ "$MODE" = "link" ]; then
    ln -s "$SOURCE" "$dest"
    echo "linked     $dest -> $SOURCE"
    return
  fi
  mkdir -p "$dest/assets" "$dest/scripts" "$dest/references"
  cp "$SOURCE/SKILL.md" "$SOURCE/LICENSE" "$dest/"
  cp "$SOURCE"/references/*.md "$dest/references/"
  cp "$SOURCE"/scripts/*.py "$dest/scripts/"
  cp "$SOURCE/assets/banner-template.svg" "$SOURCE/assets/banner-template-dark.svg" "$dest/assets/"
  echo "installed  $dest"
}

uninstall_from() {
  dest="$1/$NAME"
  if [ -L "$dest" ]; then
    rm "$dest"
    echo "removed    $dest"
  elif [ -f "$dest/SKILL.md" ]; then
    rm -rf "$dest"
    echo "removed    $dest"
  else
    echo "not found  $dest"
  fi
}

printf '%s\n' "$TARGETS" | while IFS= read -r target; do
  if [ "$ACTION" = "install" ]; then
    install_into "$target"
  else
    uninstall_from "$target"
  fi
done

if [ "$ACTION" = "install" ]; then
  echo
  echo "Open a repository in your agent and ask: \"Make a beautiful README for this repo.\""
  command -v python3 >/dev/null 2>&1 || echo "Note: python3 was not found. The helper scripts need Python 3.11 or newer."
fi
