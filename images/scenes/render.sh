#!/usr/bin/env bash
# Rebuild the README pictures: OpenSCAD -> one STL per material -> Blender.
# Needs: openscad, blender (4.x). Run from anywhere. SAMPLES=24 for a quick draft.
# License: CC BY-NC-SA 4.0. AI-generated, see README.md.
set -euo pipefail
cd "$(dirname "$0")"
BUILD=build
OUT=..
mkdir -p "$BUILD"
SAMPLES=${SAMPLES:-96}
SIZE=${SIZE:-"1600 1200"}
# ONLY=<regex> renders just the matching picture names
ONLY=${ONLY:-.}

PARTS="orange orange_dark blue bed rec0 rec1 rec2 white white_dark brass steel dark"

# render <name> <preset> <style> <scene> <blender camera args...>
render() {
    local name=$1 preset=$2 style=$3 scn=$4; shift 4
    [[ $name =~ $ONLY ]] || return 0
    local stls=()
    for p in $PARTS; do
        local f="$BUILD/${name}__${p}.stl"
        if openscad -q -D "size_preset=\"$preset\"" -D "flag_style=\"$style\"" \
                -D "scene=\"$scn\"" -D "part=\"$p\"" \
                -o "$f" scenes.scad 2>/dev/null && [ -s "$f" ]; then
            stls+=("$f")
        else
            rm -f "$f"
        fi
    done
    echo "rendering $name (${#stls[@]} parts)"
    blender -b -P render_blender.py -- --samples "$SAMPLES" --size $SIZE --out "$OUT/$name.png" "$@" "${stls[@]}" >/dev/null
}

for preset in standard large_350; do
    # flag centres, from kallax_vinyl_divider.scad:
    #   front:    x = plate_depth + flag_reach      y = plate_height - 10 - 20
    #   straight: x = plate_depth + straight_reach/2
    if [ "$preset" = standard ]; then
        fx=195; sx=197.5; fy=170
    else
        fx=315; sx=317.5; fy=284
    fi
    render "$preset-print-bed"         "$preset" front    bed      --dir 0.55 -0.75 0.9
    render "$preset-printing-2colour"  "$preset" straight printing --dir 0.9 -0.5 0.6 --center $sx $fy 2 --dist 170 --lens 60
    render "$preset-front-flag"        "$preset" front    standing --dir 1 -0.55 0.35 --center $fx -15 $fy --dist 260 --lens 50
    render "$preset-straight-flag"     "$preset" straight standing --dir 0.8 -0.9 0.35 --center $sx -1 $fy --dist 260 --lens 50
    render "$preset-in-kallax-front"   "$preset" front    shelf    --dir 1 -0.45 0.4 --lens 40
    render "$preset-in-kallax-straight" "$preset" straight shelf   --dir 1 -0.45 0.4 --lens 40
done
