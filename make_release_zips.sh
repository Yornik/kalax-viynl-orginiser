#!/usr/bin/env bash
# Build the flat release zips (for GitHub Releases and Printables) from a
# folder of exported 3MF files. No subfolders inside the zips: Printables
# flattens them, and every 3MF file name is unique anyway.
#
#   ./make_release_zips.sh [3MF folder] [output folder]
#   ./make_release_zips.sh 3mf dist          # the defaults
#
# Output:
#   standard-220mm-bed_side-tab.zip   standard-220mm-bed_bent-tab.zip
#   large-350mm-bed_side-tab.zip      large-350mm-bed_bent-tab.zip
#   openscad-source.zip               everything.zip
#
# License: CC BY-NC-SA 4.0. AI-generated, see README.md.
set -euo pipefail
cd "$(dirname "$0")"
SRC=${1:-3mf}
DIST=${2:-dist}
SETS="standard-220mm-bed_side-tab standard-220mm-bed_bent-tab large-350mm-bed_side-tab large-350mm-bed_bent-tab"
SOURCE_FILES="kallax_vinyl_divider.scad export_3mf.sh make_release_zips.sh LICENSE README.md"

rm -rf "$DIST"
mkdir -p "$DIST"
for set in $SETS; do
    n=$(find "$SRC/$set" -name '*.3mf' | wc -l)
    [ "$n" -eq 27 ] || { echo "$SRC/$set: expected 27 3MF files, found $n" >&2; exit 1; }
    zip -q -j -9 "$DIST/$set.zip" "$SRC/$set"/*.3mf LICENSE
done
# shellcheck disable=SC2086
zip -q -j -9 "$DIST/openscad-source.zip" $SOURCE_FILES
# shellcheck disable=SC2086
zip -q -j -9 "$DIST/everything.zip" "$SRC"/*/*.3mf $SOURCE_FILES

# a flat zip must not have two files with the same name
for z in "$DIST"/*.zip; do
    dup=$(unzip -Z1 "$z" | sort | uniq -d)
    [ -z "$dup" ] || { echo "$z: duplicate names: $dup" >&2; exit 1; }
    echo "$z: $(unzip -Z1 "$z" | wc -l) files"
done
