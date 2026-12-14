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
from .fam_base import family, box_step, cyl_step, torus_step, box_area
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


@family("io.iges", SUB, [], [dict(ONE, body=b) for b in BODIES],
        "A holed block and a torus written to one IGES file and read back: the same body.", label=LABEL)
def io_iges(body):
    build, ref, v, area = BODIES[body][0]()
    return Core("io.iges", SUB, dict(body=body), BODIES[body][1], build + [{"op": "roundtrip", "format": "iges"}],
                ref=ref, volume=v, area=area)


@family("io.step_inch", SUB, [], [dict(ONE, body=b) for b in BODIES],
        "A holed block and a torus written to a STEP file in inches and read back into "
        "millimetres: the same body.", label=LABEL)
def io_step_inch(body):
    build, ref, v, area = BODIES[body][0]()
    return Core("io.step_inch", SUB, dict(body=body), BODIES[body][1],
                build + [{"op": "roundtrip", "format": "step", "unit": "inch"}], ref=ref, volume=v, area=area,
                traps={"read as millimetres": v / Q(254, 10) ** 3})


CHORD = Q(1, 100)


@family("io.mesh", SUB, [], [dict(ONE, body=b) for b in ("holed", "cylinder")],
        "A holed block and a cylinder exported as an STL mesh with a chord of 0.01: the mesh "
        "must be watertight and its volume within 3 (c + 1e-5) times the area of the body's.",
        label=LABEL)
def io_mesh(body):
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
