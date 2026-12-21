#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="$ROOT/memetik-chat"
PLUGIN_FILE="$PLUGIN_DIR/memetik-chat.php"
DIST_DIR="$ROOT/../dist"

usage() {
    echo "Usage: $0 {patch|minor|major}" >&2
    exit 2
}

if [[ $# -eq 1 && ( "$1" == "-h" || "$1" == "--help" ) ]]; then
    echo "Usage: $0 {patch|minor|major}"
    echo "Increment the plugin version and build an installable ZIP in dist/."
    exit 0
fi

[[ $# -eq 1 ]] || usage
LEVEL="$1"
case "$LEVEL" in
    patch|minor|major) ;;
    *) usage ;;
esac

if ! command -v zip >/dev/null 2>&1 && ! command -v jar >/dev/null 2>&1; then
    echo "Error: install 'zip' or Java's 'jar' command to build the plugin archive." >&2
    exit 1
fi

HEADER_VERSION="$(sed -nE 's/^[[:space:]]*\* Version: ([0-9]+\.[0-9]+\.[0-9]+)[[:space:]]*$/\1/p' "$PLUGIN_FILE")"
CONSTANT_VERSION="$(sed -nE "s/^const MEMETIK_CHAT_VERSION = '([0-9]+\.[0-9]+\.[0-9]+)';$/\\1/p" "$PLUGIN_FILE")"

if [[ -z "$HEADER_VERSION" || -z "$CONSTANT_VERSION" ]]; then
    echo "Error: plugin header or MEMETIK_CHAT_VERSION is missing or invalid." >&2
    exit 1
fi
if [[ "$HEADER_VERSION" != "$CONSTANT_VERSION" ]]; then
    echo "Error: plugin header and MEMETIK_CHAT_VERSION do not match." >&2
    exit 1
fi

IFS=. read -r MAJOR MINOR PATCH <<< "$HEADER_VERSION"
case "$LEVEL" in
    patch) PATCH=$((PATCH + 1)) ;;
    minor)
        MINOR=$((MINOR + 1))
        PATCH=0
        ;;
    major)
        MAJOR=$((MAJOR + 1))
        MINOR=0
        PATCH=0
        ;;
esac
VERSION="$MAJOR.$MINOR.$PATCH"

mkdir -p -- "$DIST_DIR"
DIST_DIR="$(cd -- "$DIST_DIR" && pwd)"
TEMP_DIR="$(mktemp -d "$ROOT/.build-plugin.XXXXXX")"
trap 'rm -rf -- "$TEMP_DIR"' EXIT

STAGE_DIR="$TEMP_DIR/memetik-chat"
mkdir -p -- "$STAGE_DIR"
cp -a -- "$PLUGIN_DIR/." "$STAGE_DIR/"

sed -E \
    -e "s/^ \\* Version: [0-9]+\\.[0-9]+\\.[0-9]+$/ * Version: $VERSION/" \
    -e "s/^const MEMETIK_CHAT_VERSION = '[0-9]+\\.[0-9]+\\.[0-9]+';$/const MEMETIK_CHAT_VERSION = '$VERSION';/" \
    "$PLUGIN_FILE" > "$STAGE_DIR/memetik-chat.php"

if [[ "$(grep -cE '^[[:space:]]*\* Version: ' "$STAGE_DIR/memetik-chat.php")" -ne 1 \
    || "$(grep -cE "^const MEMETIK_CHAT_VERSION = '$VERSION';$" "$STAGE_DIR/memetik-chat.php")" -ne 1 ]]; then
    echo "Error: failed to update plugin version." >&2
    exit 1
fi

ARCHIVE="$DIST_DIR/memetik-chat-$VERSION.zip"
TEMP_ARCHIVE="$TEMP_DIR/memetik-chat-$VERSION.zip"
if command -v zip >/dev/null 2>&1; then
    (
        cd -- "$TEMP_DIR"
        zip -qr "$TEMP_ARCHIVE" memetik-chat -x '*/.*' '*/__pycache__/*'
    )
else
    (
        cd -- "$TEMP_DIR"
        jar --create --file "$TEMP_ARCHIVE" --no-manifest memetik-chat
    )
fi

mv -- "$STAGE_DIR/memetik-chat.php" "$PLUGIN_FILE"
mv -- "$TEMP_ARCHIVE" "$ARCHIVE"

echo "Version: $VERSION"
echo "ZIP: $ARCHIVE"
