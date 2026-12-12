// Scenes for the README pictures. Not needed for printing.
// License: CC BY-NC-SA 4.0. AI-generated, see README.md.
//
// render.sh exports every `part` of a scene as its own STL, then
// render_blender.py gives each part a material and renders it in
// Blender with lights and shadows.

include <../../kallax_vinyl_divider.scad>
show_divider = false;

scene = "bed"; // [bed, printing, standing, shelf]
part = "all";  // which material group to output (see show())

bed = size_preset == "large_350" ? [350, 350] : [256, 256];
foot = [plate_depth + flag_reach + flag_face_thickness + letter_depth, plate_height];

function show(name) = part == "all" || part == name;

module bed_plate() {
    if (show("bed"))
        translate([(foot[0] - bed[0]) / 2, (foot[1] - bed[1]) / 2, -1.5])
            cube([bed[0], bed[1], 1.5]);
}

// ---- LP sleeves -----------------------------------------------------------
// Real record shelves are not uniform: most sleeves hold 1 LP (spine about
// 3 mm), some are 2-LP gatefolds (about 5.5 mm), a few hold 3 or 4 LPs,
// some are very thin (2 mm: a single in a paper sleeve), and the odd one is
// a thick box set (18-30 mm). They stand 0-5 mm in from the front, and the
// spine has a 0.5 mm bevel so its edges catch a thin highlight. The small
// lean (a turn around the vertical axis) and the spine text are added in
// render_blender.py: turned sleeves overlap at the back, and OpenSCAD would
// merge overlapping sleeves of one colour into one object.
// All "random" values come from rands() with fixed seeds, so every render
// is the same.
rec_colours = 7;  // material groups prefix0 .. prefix6; prefix6 = saturated

function cumsum(v, i = 0, acc = 0) =
    i == len(v) ? [acc] : concat([acc], cumsum(v, i + 1, acc + v[i]));

// number of discs from a random value in [0, 1)
function discs(r) = r < 0.65 ? 1 : r < 0.90 ? 2 : r < 0.97 ? 3 : 4;

module sleeve(t, h, b = 0.5) {
    // 314 mm deep (x), t thick (y), h high (z); 45 degree bevel of b on the
    // spine edges (front, +x) and along the top of the spine
    hull() {
        cube([314 - b, t, h - b]);
        translate([0, b, 0]) cube([314, max(0.1, t - 2 * b), h - b]);
        translate([0, b, 0]) cube([314 - b, max(0.1, t - 2 * b), h]);
    }
}

module records(n, first = 0, prefix = "rec") {
    // fills a row n * 3.2 mm wide (the old fixed pitch, so the dividers keep
    // their places) with sleeves and small gaps
    width = n * 3.2;
    seed = 7 + first * 131;
    kind = rands(0, 1, 60, seed);
    r = rands(0, 1, 60, seed + 5);
    jit = rands(-0.3, 0.3, 60, seed + 1000);
    // a box set never takes more than 45 % of a row
    t0 = [for (i = [0 : 59])
          kind[i] < 0.07  ? 2.0 :
          kind[i] > 0.965 ? min(18 + 12 * r[i], max(4, width * 0.45)) :
          0.6 + 2.45 * discs(r[i]) + jit[i]];
    c0 = cumsum(t0);
    k = max([for (i = [1 : 60]) if (c0[i] <= width - 0.3 * i) i]);
    // a big leftover becomes one more sleeve (a box set or a gatefold)
    rest = width - c0[k] - 0.3 * (k + 1);
    t = rest >= 2 ? concat([for (i = [0 : k - 1]) t0[i]], [rest])
                  : [for (i = [0 : k - 1]) t0[i]];
    m = len(t);
    c = cumsum(t);
    gap = (width - c[m]) / m;
    dx = rands(-5, 0, m, seed + 2);     // 0-5 mm in from the front
    dh = rands(-3, 0.5, m, seed + 3);   // small height differences
    sat = rands(0, 1, m, seed + 6);     // about 1 in 6: a saturated spine
    col = rands(0, rec_colours - 1, m, seed + 4);
    for (i = [0 : m - 1])
        if (show(str(prefix, sat[i] < 1 / 6 ? rec_colours - 1
                                            : floor(col[i]) % (rec_colours - 1))))
            translate([dx[i], c[i] + i * gap + gap / 2, 0])
                sleeve(t[i], 314 + dh[i]);
}

// A finished divider. Side tabs are shown printed in two colours: the
// raised letter on top of the tab (everything above the plate) is a second
// part, as after a filament change at z = plate_thickness.
module divider_parts(txt, body, letter_part = "letter_black") {
    cut = plate_thickness + 0.001;
    if (style == "side") {
        if (show(body))
            intersection() {
                divider(txt);
                translate([-10, -10, -10]) cube([500, 500, 10 + cut]);
            }
        if (show(letter_part))
            intersection() {
                divider(txt);
                translate([-10, -10, cut]) cube([500, 500, 50]);
            }
    } else if (show(body)) {
        divider(txt);
    }
}

// one IKEA KALLAX style cube: about 335 x 335 inside, 390 deep, 15 mm boards
kx_w = 335; kx_d = 390; kx_t = 15;

module kallax_cube() {
    w = kx_w; d = kx_d; t = kx_t;
    if (show("white")) {
        translate([0, -t, -t]) cube([d, w + 2 * t, t]);   // bottom
        translate([0, -t, w]) cube([d, w + 2 * t, t]);    // top
        translate([0, -t, 0]) cube([d, t, w]);            // left
        translate([0, w, 0]) cube([d, t, w]);             // right
        translate([-3, -t, -t]) cube([3, w + 2 * t, w + 2 * t]); // back
    }
}

if (scene == "bed") {
    bed_plate();
    if (show("orange")) divider("A");
}

if (scene == "printing") {
    // print "in progress": layers up to cut_z, as alternating 0.2 mm bands.
    // side tab: everything above the plate is the letter, shown in a
    // second colour (galaxy black) as after a filament change.
    side_style = style == "side";
    layer = 0.2;
    cut_z = side_style ? plate_thickness + letter_depth * 0.6 : 18;
    nozzle = side_style
        ? [plate_depth + side_reach / 2 + 3, flag_y0 + flag_height / 2 + 2]
        : [face_x0 + 1, flag_y0 + flag_height * 0.55];
    bed_plate();
    for (i = [0 : round(cut_z / layer) - 1])
        if (show(side_style && i * layer >= plate_thickness - eps
                 ? (i % 2 == 0 ? "black" : "black_dark")
                 : (i % 2 == 0 ? "orange" : "orange_dark")))
            intersection() {
                divider("A");
                // start each slice a hair above the layer line: a slice that
                // starts exactly on a top face (z = plate_thickness) keeps a
                // zero-thickness sheet of it, which renders as a black film
                translate([-10, -10, i * layer + 0.001]) cube([400, 400, layer - 0.001]);
            }
    translate([nozzle[0], nozzle[1], cut_z + 0.2]) {
        if (show("brass")) cylinder(h = 6, r1 = 0.4, r2 = 4, $fn = 96);
        if (show("steel")) translate([0, 0, 6]) cylinder(h = 14, r = 8, $fn = 96);
        if (show("dark")) translate([-20, -20, 20]) cube([40, 40, 30]);
    }
}

if (scene == "standing") {
    rotate([90, 0, 0]) divider_parts("B", "orange");
}

if (scene == "shelf") {
    d = kx_d;
    kallax_cube();
    off = d - 314 - 20;          // sleeves 20 mm back from the front edge
    dx = off + 314 - plate_depth; // divider front lines up with the sleeves
    translate([off, 5, 0]) records(30, 0);
    translate([dx, 5 + 30 * 3.2 + 2.2, 0]) rotate([90, 0, 0]) divider_parts("A", "orange");
    translate([off, 5 + 30 * 3.2 + 3, 0]) records(25, 1);
    translate([dx, 5 + 55 * 3.2 + 5.2, 0]) rotate([90, 0, 0]) divider_parts("B", "black", "letter_orange");
    translate([off, 5 + 55 * 3.2 + 6, 0]) records(40, 2);
}

if (scene == "cover") {
    // Printables cover: the cube with 6 groups of dark sleeves and 5 dividers
    // A to E in between, each divider its own colour (its own part). The
    // face of a bent tab reaches 30 mm sideways (flag_width), so the groups
    // are wider than that and no flag hides another.
    d = kx_d;
    kallax_cube();
    n = 15;                       // sleeves per group
    pitch = n * 3.2 + 3;          // group + one divider slot
    off = d - 314 - 20;           // sleeves 20 mm back from the front edge
    dx = off + 314 - plate_depth; // divider front lines up with the sleeves
    y0 = 6;
    colours = ["orange", "blue", "green", "yellow", "red"];
    letters = ["A", "B", "C", "D", "E"];
    for (g = [0 : 5])
        translate([off, y0 + g * pitch, 0]) records(n, g, "drec");
    for (i = [0 : 4])
        translate([dx, y0 + i * pitch + n * 3.2 + 2.2, 0])
            rotate([90, 0, 0]) divider_parts(letters[i], colours[i]);
}
