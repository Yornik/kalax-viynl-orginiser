#!/usr/bin/env bash
# Export a ready-to-slice 3MF for every letter, both sizes and both tab styles.
# Needs: openscad. Runs one OpenSCAD per CPU core.
#
# Output: 3mf/<set>/kallax-divider_<set>_<letter>.3mf, where <set> is one of
#   standard-220mm-bed_side-tab   standard-220mm-bed_bent-tab
#   large-350mm-bed_side-tab      large-350mm-bed_bent-tab
# Every file name is unique, so the files can also be put in one flat folder
# or zip (Printables flattens folders in a zip).
#
#   ./export_3mf.sh               # all 108 files into 3mf/
#   OUT=/tmp/x ./export_3mf.sh    # somewhere else
#   LETTERS="W 0-9" ./export_3mf.sh
#
# License: CC BY-NC-SA 4.0. AI-generated, see README.md.
set -euo pipefail
cd "$(dirname "$0")"
OUT=${OUT:-3mf}
LETTERS=${LETTERS:-"A B C D E F G H I J K L M N O P Q R S T U V W X Y Z 0-9"}
JOBS=${JOBS:-$(nproc 2>/dev/null || echo 4)}
SCAD="$PWD/kallax_vinyl_divider.scad"

jobs_list() {
    for preset in standard large_350; do
        size=$([ "$preset" = standard ] && echo standard-220mm-bed || echo large-350mm-bed)
        for style in side bent; do
            set_name="${size}_${style}-tab"
            mkdir -p "$OUT/$set_name"
            for L in $LETTERS; do
                echo "$preset $style $set_name $L"
            done
        done
    done
}

export SCAD OUT
jobs_list | xargs -P "$JOBS" -L 1 sh -c '
    preset=$0 style=$1 set_name=$2 L=$3
    f="$OUT/$set_name/kallax-divider_${set_name}_${L}.3mf"
    openscad -q -D "size_preset=\"$preset\"" -D "flag_style=\"$style\"" -D "letter=\"$L\"" \
        -o "$f" "$SCAD" || { echo "FAILED: $f" >&2; exit 255; }
    echo "$f"
'
echo "done: $(find "$OUT" -name '*.3mf' | wc -l) files in $OUT"
