"""File exchange beyond STEP in millimetres: IGES, STEP written in inches, and a mesh.

An IGES or STEP round trip must give back the body that went in, so the expected values
are the body's own. A STEP file written in inches holds every length divided by 25.4;
read back into a millimetre model it must be the same body again (25.4 is exact in
decimal, so nothing is lost but the file's own digits).

A mesh export is judged on what the file holds: `mesh_volume` (the volume of the
triangles, measured exactly by cadexact.mesh) and `watertight` (every edge shared by two
triangles, 1, or not, 0). The program is asked for a chord c: no point of a facet more
than c from the body's surface. The volume's band is proven from c alone
(docs/DERIVATIONS.md, "File exchange"): 3 (c + 1e-5) times the body's area.
One placement and one size per design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q, enclose
from .fam_base import family, box_step, cyl_step, torus_step, box_area, fmt
from .item import Core, D, TAU

SUB = "exchange"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
HOLED = "A 60 x 40 x 25 block with a corner at the origin and a hole of radius 5 through it along Z at (30, 20)."


def _holed():
    build = [box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), 5, 25, mode="cut", target="A")]
    ref = S.diff(S.box((0, 0, 0), (60, 40, 25)), S.cyl(5, 25, base=(30, 20, 0)))
    return build, ref, q(60000) - PI * 625, q(box_area(60, 40, 25)) + PI * 200


def _torus():
    return ([torus_step("A", (0, 0, 0), 20, 5)], S.torus(20, 5), PI * PI * 1000, PI * PI * 400)


BODIES = {"holed": (_holed, HOLED), "torus": (_torus, "A torus about Z at the origin, 20 to its tube's centre and "
                                               "5 across the tube.")}


# 0.7.0: more bodies of the same steps. A block: (size, cuts), each cut ("z" | "x" | "y", u, v, r)
# a through hole as in topo.holes, ("blind", x, y, r, depth) a hole from the top face, or
# ("box", lo, hi) a box; a cylinder or a tube: ("cyl", r, h, bore); a torus: ("torus", R, r).
ADDED = {
    "plate_five_holes": ((100, 80, 3), [("z", 10, 10, 4), ("z", 90, 10, 4), ("z", 10, 70, 4), ("z", 90, 70, 4),
                                        ("z", 50, 40, 20)]),
    "bar_cross_bore": ((20, 20, 120), [("x", 10, 60, 3)]),
    "cube_three_axes": ((50, 50, 50), [("z", 15, 15, 5), ("x", 35, 15, 5), ("y", 35, 35, 5)]),
    "crossing_holes": ((70, 40, 20), [("z", 35, 20, 6), ("x", 20, 10, 6)]),
    "grid_nine": ((60, 60, 10), [("z", x, y, 3) for y in (10, 30, 50) for x in (10, 30, 50)]),
    "blind_hole": ((30, 30, 30), [("blind", 15, 15, 5, 20)]),
    "step_block": ((80, 40, 20), [("box", (40, 0, 10), (80, 40, 20))]),
    "counterbored": ((40, 40, 20), [("z", 20, 20, 4), ("blind", 20, 20, 9, 5)]),
    "thin_sheet": ((100, 100, "0.5"), []),
    "long_bar": ((500, 2, 2), []),
    "thin_walls": ((10, 10, 10), [("z", 5, 5, "4.5")]),
    "inch_block": (("50.8", "25.4", "12.7"), [("z", "25.4", "12.7", "6.35")]),
    "y_hole": ((30, 60, 20), [("y", 15, 10, 7)]),
    "big_block": ((400, 300, 200), [("z", 200, 150, 50)]),
    "tiny_block": (("0.5", "0.4", "0.3"), [("z", "0.25", "0.2", "0.1")]),
    "rod": ("cyl", 2, 80, None),
    "disc": ("cyl", 40, 3, None),
    "tube": ("cyl", 15, 40, 12),
    "ring": ("cyl", 30, 5, 25),
    "torus_fat": ("torus", 8, 7),
    "torus_ring": ("torus", 30, 10),
    "torus_thin": ("torus", 100, 2),
    "torus_near_horn": ("torus", 50, 49),
}
IGES_ADDED = ["plate_five_holes", "bar_cross_bore", "cube_three_axes", "crossing_holes", "grid_nine", "blind_hole",
              "step_block", "counterbored", "thin_sheet", "thin_walls", "y_hole", "rod", "tube", "big_block",
              "tiny_block", "torus_fat", "torus_ring", "torus_thin"]
INCH_ADDED = ["inch_block", "long_bar", "disc", "ring", "plate_five_holes", "bar_cross_bore", "cube_three_axes",
              "crossing_holes", "grid_nine", "blind_hole", "step_block", "counterbored", "thin_walls", "y_hole",
              "big_block", "tiny_block", "torus_ring", "torus_near_horn"]
# the mesh: (body, chord)
# (each chord keeps the band under the smallest cut, so a missing hole falls outside it)
MESH_ADDED = [("plate_five_holes", "0.002"), ("bar_cross_bore", "0.01"), ("cube_three_axes", "0.02"),
              ("crossing_holes", "0.01"), ("grid_nine", "0.001"), ("blind_hole", "0.01"), ("step_block", "0.1"),
              ("counterbored", "0.01"), ("thin_sheet", "0.001"), ("long_bar", "0.001"), ("thin_walls", "0.001"),
              ("inch_block", "0.01"), ("y_hole", "0.05"), ("rod", "0.001"), ("disc", "0.01"), ("tube", "0.02"),
              ("ring", "0.01"), ("tiny_block", "0.001")]
AXIS = {"x": "+x", "y": "+y", "z": "+z"}


def _added_body(name):
    """(build, reference, volume, area, words, numeric) of a new body."""
    spec = ADDED[name]
    if spec[0] == "torus":
        R, r = Q(spec[1]), Q(spec[2])
        return ([torus_step("A", (0, 0, 0), R, r)], S.torus(R, r), PI * PI * R * r * r * 2, PI * PI * R * r * 4,
                "A torus about Z at the origin, %s to its tube's centre and %s across the tube." % (fmt(R), fmt(r)),
                R < 30 * r)
    if spec[0] == "cyl":
        R, h = Q(spec[1]), Q(spec[2])
        build, ref = [cyl_step("A", (0, 0, 0), R, h)], S.cyl(R, h)
        v, area = PI * R * R * h, PI * (2 * R * R + 2 * R * h)
        words = "A cylinder of radius %s and height %s along +Z on the origin" % (fmt(R), fmt(h))
        if spec[3] is not None:
            r = Q(spec[3])
            build.append(cyl_step("H", (0, 0, 0), r, h, mode="cut", target="A"))
            ref = S.diff(ref, S.cyl(r, h))
            v, area = v - PI * r * r * h, area - PI * 2 * r * r + PI * 2 * r * h
            words += ", bored through on its axis to radius %s" % fmt(r)
        return build, ref, v, area, words + ".", True
    (a, b, c), cuts = [Q(x) for x in spec[0]], spec[1]
    build, ref = [box_step("A", (0, 0, 0), (a, b, c))], S.box((0, 0, 0), (a, b, c))
    v, area, words, parts = q(a * b * c), q(box_area(a, b, c)), [], []
    holes = []
    for k, cut in enumerate(cuts):
        if cut[0] == "box":
            lo, hi = tuple(Q(x) for x in cut[1]), tuple(Q(x) for x in cut[2])
            size = tuple(h - l for l, h in zip(lo, hi))
            build.append(box_step("C%d" % k, lo, size, mode="cut", target="A"))
            parts.append(S.box(lo, hi))
            words.append("the box from (%s) to (%s) cut away" % (", ".join(fmt(x) for x in lo), ", ".join(fmt(x) for x in hi)))
            continue
        if cut[0] == "blind":
            x, y, r, d = (Q(t) for t in cut[1:])
            build.append(cyl_step("H%d" % k, (x, y, c - d), r, d, mode="cut", target="A"))
            parts.append(S.cyl(r, d, base=(x, y, c - d)))
            words.append("a hole of radius %s and depth %s from the top face at (%s, %s)" % (fmt(r), fmt(d), fmt(x), fmt(y)))
            continue
        ax, u, w, r = cut[0], Q(cut[1]), Q(cut[2]), Q(cut[3])
        base, length = {"z": ((u, w, 0), c), "x": ((0, u, w), a), "y": ((u, 0, w), b)}[ax]
        build.append(cyl_step("H%d" % k, base, r, length, axis=AXIS[ax], mode="cut", target="A"))
        parts.append(S.cyl(r, length, base=base, axis=AXIS[ax]))
        holes.append((ax, u, w, r, length))
        at = "(%s, %s)" % (fmt(u), fmt(w)) if ax == "z" else ("y = %s, z = %s" if ax == "x" else "x = %s, z = %s") % (
            fmt(u), fmt(w))
        words.append("a through hole of radius %s along %s at %s" % (fmt(r), ax.upper(), at))
    if parts:
        ref = S.diff(ref, S.union(*parts) if len(parts) > 1 else parts[0])
    v, area = _cut_measures(name, a, b, c, cuts, holes, v, area)
    text = "A %s x %s x %s block with a corner at the origin%s." % (
        fmt(a), fmt(b), fmt(c), (", with " + "; ".join(words)) if words else "")
    thin = min(a, b, c) < 1 and max(a, b, c) > 10 or name in ("thin_walls", "long_bar")
    return build, ref, v, area, text, not thin


def _cut_measures(name, a, b, c, cuts, holes, v, area):
    """The volume and area of a block less its cuts: a through hole takes pi r^2 L and adds
    2 pi r L less its two mouths; a blind hole of depth d takes pi r^2 d and adds its wall
    2 pi r d (its mouth and its floor cancel); a box cut along a whole edge of the block (the
    step, w along X, the block's full depth along Y, h along Z) takes w d h, its two new
    faces equal the parts of the top and the end it removes, and each side face loses a
    w x h rectangle. Two holes that
    cross with equal radii and meeting axes share a Steinmetz solid, 16 r^3 / 3, and each
    wall loses 8 r^2 inside the other. A counterbore on a through hole of radius r: the
    counterbore (radius R, depth d) takes pi (R^2 - r^2) d more and adds its wall and floor
    less the mouth it widens."""
    if name == "crossing_holes":
        (_, _, _, r, L1), (_, _, _, _, L2) = holes
        return (v - PI * r * r * (L1 + L2) + Q(16, 3) * r ** 3,
                area - PI * 4 * r * r + PI * 2 * r * (L1 + L2) - 16 * r * r)
    if name == "step_block":
        (_, lo, hi), = cuts
        w, d, h = (Q(hi[k]) - Q(lo[k]) for k in range(3))
        if d != b or Q(hi[0]) != a or Q(hi[2]) != c:
            raise ValueError("the step must run along a whole edge of the block")
        return v - w * d * h, area - 2 * w * h
    if name == "counterbored":
        (_, _, _, r, L), = holes
        (_, _, _, R, d) = cuts[1]
        R, d = Q(R), Q(d)
        v = v - PI * r * r * L - PI * (R * R - r * r) * d
        area = area - PI * r * r - PI * R * R + PI * 2 * r * (L - d) + PI * 2 * R * d + PI * (R * R - r * r)
        return v, area
    for ax, u, w, r, L in holes:
        v -= PI * r * r * L
        area += PI * (2 * r * L - 2 * r * r)
    for cut in cuts:
        if cut[0] == "blind":
            r, d = Q(cut[3]), Q(cut[4])
            v -= PI * r * r * d
            area += PI * 2 * r * d
    return v, area


@family("io.iges", SUB, [], [dict(ONE, body=b) for b in BODIES] + [dict(ONE, body=b, _since="0.7.0") for b in IGES_ADDED],
        "A holed block and a torus written to one IGES file and read back: the same body.", label=LABEL)
def io_iges(body):
    if body in ADDED:
        build, ref, v, area, text, numeric = _added_body(body)
        return Core("io.iges", SUB, dict(body=body), text, build + [{"op": "roundtrip", "format": "iges"}],
                    ref=ref, volume=v, area=area, numeric=numeric)
    build, ref, v, area = BODIES[body][0]()
    return Core("io.iges", SUB, dict(body=body), BODIES[body][1], build + [{"op": "roundtrip", "format": "iges"}],
                ref=ref, volume=v, area=area)


@family("io.step_inch", SUB, [], [dict(ONE, body=b) for b in BODIES]
        + [dict(ONE, body=b, _since="0.7.0") for b in INCH_ADDED],
        "A holed block and a torus written to a STEP file in inches and read back into "
        "millimetres: the same body.", label=LABEL)
def io_step_inch(body):
    if body in ADDED:
        build, ref, v, area, text, numeric = _added_body(body)
        return Core("io.step_inch", SUB, dict(body=body), text,
                    build + [{"op": "roundtrip", "format": "step", "unit": "inch"}], ref=ref, volume=v, area=area,
                    traps={"read as millimetres": v / Q(254, 10) ** 3}, numeric=numeric)
    build, ref, v, area = BODIES[body][0]()
    return Core("io.step_inch", SUB, dict(body=body), BODIES[body][1],
                build + [{"op": "roundtrip", "format": "step", "unit": "inch"}], ref=ref, volume=v, area=area,
                traps={"read as millimetres": v / Q(254, 10) ** 3})


CHORD = Q(1, 100)


@family("io.mesh", SUB, [], [dict(ONE, body=b) for b in ("holed", "cylinder")]
        + [dict(ONE, body=b, chord=c, _since="0.7.0") for b, c in MESH_ADDED],
        "A holed block and a cylinder exported as an STL mesh with a chord of 0.01: the mesh "
        "must be watertight and its volume within 3 (c + 1e-5) times the area of the body's.",
        label=LABEL)
def io_mesh(body, chord=None):
    if chord is not None:
        return _mesh_added(body, chord)
    if body == "cylinder":
        build, ref = [cyl_step("A", (0, 0, 0), 10, 30)], S.cyl(10, 30)
        v, area = PI * 3000, PI * 800
        text = "A cylinder of radius 10 along Z from the origin, 30 high."
    else:
        build, ref, v, area = _holed()
        text = HOLED
    # every face within c (+ the file's float rounding) of the mesh: the difference lies in
    # a shell of that half-width about the surface (docs/DERIVATIONS.md)
    hi = 3 * (CHORD + TAU) * enclose(area, 200)[1]
    measures = {"mesh_volume": (v, hi), "watertight": (q(1), Q(1, 2))}
    ask = {"op": "measure", "what": ["mesh"], "format": "stl", "chord": D(CHORD)}
    text += (" Export it as an STL mesh no facet of which stands more than 0.01 off the body's faces, and report "
             "the mesh's volume and whether it is watertight.")
    return Core("io.mesh", SUB, dict(body=body), text, build + [ask], ref=ref, volume=v, area=area, measures=measures)


def _mesh_added(body, chord):
    """As io_mesh, at the chord the design names; the band's premise for these bodies, the
    float rounding at their largest coordinate included, is in docs/DERIVATIONS.md."""
    build, ref, v, area, text, numeric = _added_body(body)
    c = Q(chord)
    hi = 3 * (c + TAU) * enclose(area, 200)[1]
    measures = {"mesh_volume": (v, hi), "watertight": (q(1), Q(1, 2))}
    ask = {"op": "measure", "what": ["mesh"], "format": "stl", "chord": D(c)}
    text += (" Export it as an STL mesh no facet of which stands more than %s off the body's faces, and report "
             "the mesh's volume and whether it is watertight." % fmt(c))
    return Core("io.mesh", SUB, dict(body=body, chord=chord), text, build + [ask], ref=ref, volume=v, area=area,
                measures=measures, numeric=numeric)
