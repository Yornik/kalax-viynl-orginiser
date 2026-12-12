#!/usr/bin/env bash
# Export a ready-to-slice 3MF for every letter, both sizes and both flag styles.
# Needs: openscad. Output: 3mf/<size>/<flag style>/kallax_vinyl_divider_<letter>.3mf
# License: CC BY-NC-SA 4.0. AI-generated, see README.md.
set -euo pipefail
cd "$(dirname "$0")"
LETTERS=${LETTERS:-"A B C D E F G H I J K L M N O P Q R S T U V W X Y Z 0-9"}
for preset in standard large_350; do
    for style in front straight; do
        dir="3mf/$preset/$style"
        mkdir -p "$dir"
        for L in $LETTERS; do
            openscad -q -D "size_preset=\"$preset\"" -D "flag_style=\"$style\"" -D "letter=\"$L\"" \
                -o "$dir/kallax_vinyl_divider_${L}.3mf" kallax_vinyl_divider.scad
        done
        echo "$dir: $(ls "$dir" | wc -l) files"
    done
done
