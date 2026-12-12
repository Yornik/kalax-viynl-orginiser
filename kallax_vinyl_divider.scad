// IKEA KALLAX vinyl record letter divider
// ------------------------------------------------------------
// A thin divider that stands between LP records in an IKEA KALLAX
// cube. A tab with a letter sticks out of the front edge, past the
// record spines. Two styles: a flat "side" tab, and a "bent" tab with
// a face that looks forward so you read the letter head-on.
//
// This code was generated with the help of AI. See README.md for the
// full disclaimer. No warranty, use at your own risk.
//
// License: CC BY-NC-SA 4.0
// https://creativecommons.org/licenses/by-nc-sa/4.0/
//
// Print orientation: the divider lies flat on the bed (and the face of
// the bent tab stands upright on it), so it prints without supports.
//
// Batch export example (one STL per letter):
//   for L in A B C D; do
//     openscad -D "letter=\"$L\"" -o divider_$L.stl kallax_vinyl_divider.scad
//   done
// Full LP size for a 350 mm bed: add  -D 'size_preset="large_350"'
// ------------------------------------------------------------

/* [Letter] */
// Text on the tab. One letter works best, but "0-9" or "XYZ" also fit.
letter = "A";
// Font, as OpenSCAD writes it (Help > Font List)
font = "Liberation Sans:style=Bold";
// Letter height, as a fraction of the flag face height
letter_scale = 0.7; // [0.3:0.05:0.9]
// How far the letter sticks out of the flag face (mm)
letter_depth = 1.0; // [0.4:0.2:3]
// Also engrave the letter on the divider plate (visible from above)
engrave_plate = true;

/* [Printer / size preset] */
// standard: fits normal 220-256 mm beds (Prusa MK4, Bambu Lab P1S/X1C/A1, Ender 3).
// large_350: LP sleeve size (300 deep x 314 high) for 350 mm beds.
// custom: use the custom_* values below.
size_preset = "standard"; // [standard, large_350, custom]
// Front-to-back depth of the plate for "custom" (mm). An LP sleeve is about 314 mm.
custom_plate_depth = 200; // [100:5:330]
// Height of the plate for "custom" (mm). A KALLAX cube is about 330 mm high inside.
custom_plate_height = 200; // [100:5:330]

/* [Divider plate] */
// Plate thickness (mm)
plate_thickness = 2.0; // [1.2:0.2:4]
// Corner radius of the plate (mm)
corner_radius = 8; // [0:1:30]
// 45 degree chamfer on the bottom and top edges of the plate and tab (mm, 0 = none).
// Hides "elephant's foot" from the first layer, and is kinder to record sleeves.
edge_chamfer = 0.4; // [0:0.1:1]
// Cut a window out of the plate to save filament
lightening_window = true;
// Border kept around the window (mm)
window_border = 25; // [15:1:60]

/* [Tab] */
// side: a flat tab that sticks out of the front edge, in the plane of the
//        plate. It covers no spines, you read it from the side, and the letter sits on
//        top of the tab, so you can print it in a second colour with a filament change.
// bent:  an L-shaped tab with a face that looks forward, readable head-on from the
//        front, but the face covers a few spines of the records next to it.
flag_style = "side"; // [side, bent]
// the old names still work: "straight" = "side", "front" = "bent"
style = flag_style == "straight" ? "side" : flag_style == "front" ? "bent" : flag_style;
// How far the arm of the "bent" tab sticks out of the front edge of the plate (mm)
flag_reach = 15; // [0:1:60]
// How far the "side" tab sticks out of the front edge of the plate (mm)
side_reach = 35; // [20:1:80]
// "side" only: also engrave the letter, mirrored, in the bed side of the tab
letter_both_sides = true;
// Flag height (mm, measured upward when the divider stands)
flag_height = 40; // [20:1:80]
// Flag face width (mm, measured sideways when the divider stands)
flag_width = 30; // [15:1:60]
// Thickness of the forward-facing flag face (mm)
flag_face_thickness = 3.0; // [1.6:0.2:5]
// Size of the 45 degree gusset behind the face of the "bent" tab (mm, 0 = none)
flag_gusset = 10; // [0:1:25]
// Gap between the top of the plate and the top of the flag (mm)
flag_top_offset = 10; // [0:1:100]
// Corner radius of the flag face (mm)
flag_radius = 4; // [0:0.5:10]
// Radius of the inside corners where the flag joins the plate (mm)
joint_radius = 4; // [0:0.5:10]

/* [Hidden] */
$fn = 48;
eps = 0.01;

// ------------------------------------------------------------
// Coordinates (print orientation):
//   X = front-to-back (the front of the shelf is +X)
//   Y = up when the divider stands
//   Z = plate thickness / sideways when the divider stands
// ------------------------------------------------------------

// Footprints on the bed (plate + flag + letter):
//   standard:  bent 199 x 200 mm, side 215 x 200 mm     -> 220 mm beds and up
//   large_350: bent 319 x 314 mm, side 335 x 314 mm     -> 350 mm beds
// The large plate is a bit shallower than a sleeve (300 vs 314 mm) so the
// side tab still fits a 350 mm bed; its front lines up with the sleeves.
plate_depth =
    size_preset == "standard"  ? 180 :
    size_preset == "large_350" ? 300 :
    custom_plate_depth;
plate_height =
    size_preset == "standard"  ? 200 :
    size_preset == "large_350" ? 314 :
    custom_plate_height;

flag_y0 = plate_height - flag_top_offset - flag_height;
face_x0 = plate_depth + flag_reach;

module rounded_rect(size, r) {
    r2 = min(r, size[0] / 2 - eps, size[1] / 2 - eps);
    if (r2 <= 0) square(size);
    else
        translate([r2, r2])
            offset(r = r2) square([size[0] - 2 * r2, size[1] - 2 * r2]);
}

// Rounds the inside corners of a 2D shape. Sharp inside corners are where
// cracks start, so the joint between plate and flag gets a radius.
module round_inside_corners(r) {
    offset(r = -r) offset(delta = r) children();
}

module flag_tab_2d() {
    // the part of the flag that lies in the plane of the plate
    x0 = plate_depth - corner_radius - 1;   // starts inside the plate
    if (style == "side") {
        translate([x0, flag_y0]) {
            rounded_rect([side_reach + corner_radius + 1, flag_height], flag_radius);
            square([corner_radius + 1 + flag_radius, flag_height]);
        }
    } else {
        // runs under the whole thickness of the forward-facing face
        translate([x0, flag_y0])
            square([face_x0 + flag_face_thickness - x0, flag_height]);
    }
}

module plate_2d() {
    difference() {
        round_inside_corners(joint_radius) union() {
            rounded_rect([plate_depth, plate_height], corner_radius);
            flag_tab_2d();
        }
        if (lightening_window) {
            // keep solid material behind the flag and the engraved letter
            win_w = plate_depth - 2 * window_border - flag_height;
            win_h = plate_height - 2 * window_border;
            if (win_w > 20 && win_h > 20)
                translate([window_border, window_border])
                    rounded_rect([win_w, win_h], corner_radius);
        }
    }
}

// ---- text that fits in a box -----------------------------------------------
// OpenSCAD 2021 cannot measure text, so the width is estimated from the
// glyph widths of Liberation Sans Bold at size 10 (measured). Other fonts
// are close enough for most letters; check wide labels in the preview.
_glyphs = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789- #&";
_glyph_w = [9.32, 8.47, 9.08, 8.52, 7.79, 7.05, 9.37, 8.16, 2.00, 6.56,
            8.97, 7.13, 9.71, 8.16, 9.65, 7.86, 9.65, 8.82, 8.32, 8.18,
            8.35, 9.07, 13.08, 9.02, 8.80, 7.67,
            6.7, 6.5, 6.7, 6.7, 6.7, 6.7, 6.7, 6.7, 6.7, 6.7,
            3.53, 2.8, 7.0, 9.0];
_cap_h = 9.83;   // glyph height at size 10, round letters included
_gap = 0.93;     // space between glyphs at size 10

function _char_w(c) = let(i = search(c, _glyphs)) len(i) == 1 ? _glyph_w[i[0]] : 9.8;
function _text_w(t, i = 0) =
    i >= len(t) ? 0 : _char_w(t[i]) + (i > 0 ? _gap : 0) + _text_w(t, i + 1);

// Text centred on the origin, as large as possible but at most wmax wide and
// hmax high (mm). All ordinary single letters get the same height, so a set
// of dividers looks even. A label that is too wide at that height (W, "0-9")
// is first narrowed, by at most max_squeeze, and only then made smaller.
max_squeeze = 0.78;
module fitted_text_2d(txt, wmax, hmax) {
    w = _text_w(txt);
    // the size an ordinary letter gets: as if it were as wide as "M"
    k0 = min(hmax / _cap_h, wmax / (1.05 * _char_w("M")));
    squeeze = max(max_squeeze, min(1, wmax / (1.05 * w * k0)));
    k = min(k0, wmax / (1.05 * w * squeeze));
    scale([squeeze, 1])
        text(txt, size = 10 * k, font = font, halign = "center", valign = "center");
}

// Extrudes a 2D shape to height h with a 45 degree chamfer of size c on the
// bottom and top edges (inside edges, such as the window, get one as well).
// The chamfer is built from 0.1 mm steps: finer than any print layer.
module chamfered_slab(h, c) {
    n = c > 0 ? ceil(c / 0.1) : 0;
    cc = n > 0 ? min(c, h / 2 - 0.1) : 0;
    if (n == 0 || cc <= 0) {
        linear_extrude(h) children();
    } else {
        s = cc / n;
        translate([0, 0, cc - eps]) linear_extrude(h - 2 * cc + 2 * eps) children();
        for (i = [0 : n - 1]) {
            inset = cc - (i + 0.5) * s;
            translate([0, 0, i * s - (i > 0 ? eps : 0)])
                linear_extrude(s + eps) offset(delta = -inset) children();
            translate([0, 0, h - (i + 1) * s])
                linear_extrude(s + (i > 0 ? eps : 0)) offset(delta = -inset) children();
        }
    }
}

module plate(txt = letter) {
    difference() {
        chamfered_slab(plate_thickness, edge_chamfer) plate_2d();
        if (style == "side" && letter_both_sides)
            // bed side of the tab, mirrored so it reads right from that side
            translate([0, 0, -eps])
                linear_extrude(min(0.6, plate_thickness / 3) + eps)
                    translate([2 * (plate_depth + side_reach / 2), 0]) mirror([1, 0])
                        side_letter_2d(txt);
        if (engrave_plate)
            translate([plate_depth - window_border - flag_height / 2,
                       flag_y0 + flag_height / 2,
                       plate_thickness - min(0.6, plate_thickness / 2)])
                linear_extrude(plate_thickness)
                    // stays inside the solid strip between window and flag
                    fitted_text_2d(txt, flag_height - 6, flag_height * 0.6);
    }
}

module flag_face() {
    // A wall standing up from the bed (along Z) that faces +X (the viewer).
    // Its bed-side corners stay square so the whole foot sits on the arm.
    translate([face_x0, 0, 0])
        rotate([0, -90, 0]) mirror([0, 0, 1])
            linear_extrude(flag_face_thickness)
                translate([0, flag_y0]) {
                    rounded_rect([flag_width, flag_height], flag_radius);
                    square([flag_radius + 1, flag_height]);
                }
    // 45 degree gusset behind the face. The face joins the arm at a 90 degree
    // corner, and the layer lines of the face run across the bending load,
    // so without this the flag snaps off at the first knock. 45 degrees
    // prints without supports.
    g = max(0, min(flag_gusset, flag_reach + corner_radius,
                   flag_width - plate_thickness - 2));
    if (g > 0)
        translate([face_x0 + eps, flag_y0 + flag_height, plate_thickness - eps])
            rotate([90, 0, 0])
                linear_extrude(flag_height)
                    polygon([[0, 0], [-g, 0], [0, g]]);
}

module flag_letter(txt = letter) {
    // Viewer stands at +X, looks toward -X, Y is up, so "right" is -Z.
    translate([face_x0 + flag_face_thickness - eps,
               flag_y0 + flag_height / 2,
               flag_width / 2])
        rotate([0, 90, 0])
            linear_extrude(letter_depth + eps)
                // 2 mm margin to each side edge of the face
                fitted_text_2d(txt, flag_width - 4, flag_height * letter_scale);
}

// ---- "side" tab: a flat tab in the plane of the plate ---------------

module side_letter_2d(txt) {
    translate([plate_depth + side_reach / 2, flag_y0 + flag_height / 2])
        // 3 mm margin to the front and back of the tab
        fitted_text_2d(txt, side_reach - 6, min(flag_height, side_reach) * letter_scale);
}

module side_tab(txt) {
    // the tab itself is part of plate_2d(); the bed-side engraving is cut in plate()
    // top side: raised letter. It starts at z = plate_thickness, so a filament
    // change at that layer prints it in a second colour.
    translate([0, 0, plate_thickness - eps])
        linear_extrude(letter_depth + eps) side_letter_2d(txt);
}

module divider(txt = letter) {
    union() {
        plate(txt);
        if (style == "side") {
            side_tab(txt);
        } else {
            flag_face();
            flag_letter(txt);
        }
    }
}

// set to false when this file is included from another file
show_divider = true;
if (show_divider) divider();
