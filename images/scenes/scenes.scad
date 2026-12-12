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

module records(n, first = 0) {
    // LP sleeves: about 314 mm square and 3 mm thick each
    for (i = [0 : n - 1])
        if (show(str("rec", (first + i) % 3)))
            translate([0, i * 3.2, 0]) cube([314, 3, 314]);
}

if (scene == "bed") {
    bed_plate();
    if (show("orange")) divider("A");
}

if (scene == "printing") {
    // print "in progress": layers up to cut_z, as alternating 0.2 mm bands.
    // "straight" style: everything above the plate is the letter, shown in a
    // second colour (galaxy black) as after a filament change.
    straight = flag_style == "straight";
    layer = 0.2;
    cut_z = straight ? plate_thickness + letter_depth * 0.6 : 18;
    nozzle = straight
        ? [plate_depth + straight_reach / 2 + 3, flag_y0 + flag_height / 2 + 2]
        : [face_x0 + 1, flag_y0 + flag_height * 0.55];
    bed_plate();
    for (i = [0 : round(cut_z / layer) - 1])
        if (show(straight && i * layer >= plate_thickness - eps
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
    if (show("orange")) rotate([90, 0, 0]) divider("B");
}

if (scene == "shelf") {
    // one IKEA KALLAX style cube: about 335 x 335 inside, 390 deep, 15 mm boards
    w = 335; d = 390; t = 15;
    if (show("white")) {
        translate([0, -t, -t]) cube([d, w + 2 * t, t]);   // bottom
        translate([0, -t, w]) cube([d, w + 2 * t, t]);    // top
        translate([0, -t, 0]) cube([d, t, w]);            // left
        translate([0, w, 0]) cube([d, t, w]);             // right
        translate([-3, -t, -t]) cube([3, w + 2 * t, w + 2 * t]); // back
    }
    off = d - 314 - 20;          // sleeves 20 mm back from the front edge
    dx = off + 314 - plate_depth; // divider front lines up with the sleeves
    translate([off, 5, 0]) records(30, 0);
    translate([dx, 5 + 30 * 3.2 + 2.2, 0]) if (show("orange")) rotate([90, 0, 0]) divider("A");
    translate([off, 5 + 30 * 3.2 + 3, 0]) records(25, 1);
    translate([dx, 5 + 55 * 3.2 + 5.2, 0]) if (show("black")) rotate([90, 0, 0]) divider("B");
    translate([off, 5 + 55 * 3.2 + 6, 0]) records(40, 2);
}
