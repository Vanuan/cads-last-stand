"""Standard holes named by size: a hole whose diameter comes from a published table.

A `std_hole` step names a standard, a size and (for a clearance hole) a fit, not a
diameter; the program takes the diameter from its own table of that standard. Only sizes
whose values are stated with confidence are asked (docs/DERIVATIONS.md cites them):
ISO 273 clearance holes for M6 fine (6.4), M8 medium (9) and M10 coarse (12), and the
ISO 2306 tap drill for M8 x 1.25 (6.8; the hole is the drill's, the thread not modelled).
Each is drilled through a 60 x 40 x 25 block at its centre. One placement and one size per
design.
"""
from fractions import Fraction as Q

from . import solid as S
from .exact import PI, q
from .fam_base import family, box_step, box_area
from .item import Core, P

SUB = "feature"
LABEL = "modeler"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
# case: (standard, size, fit or None, the table's diameter)
CASES = {"iso273_M6_fine": ("ISO 273", "M6", "fine", Q("6.4")),
         "iso273_M8_medium": ("ISO 273", "M8", "medium", Q(9)),
         "iso273_M10_coarse": ("ISO 273", "M10", "coarse", Q(12)),
         "iso2306_M8": ("ISO 2306", "M8", None, Q("6.8"))}


@family("feature.std_hole", SUB, [], [dict(ONE, case=c) for c in CASES],
        "Holes named by standard and size, not by diameter: ISO 273 clearance holes (M6 fine, "
        "M8 medium, M10 coarse) and the ISO 2306 tap drill for M8, each through a block.",
        label=LABEL)
def feature_std_hole(case):
    std, size, fit, d = CASES[case]
    st = {"op": "std_hole", "body": "A", "at": {"point": P(30, 20, 25)}, "dir": P(0, 0, -1), "depth": None,
          "standard": std, "size": size}
    if fit:
        st["fit"] = fit
        said = "an ISO 273 clearance hole for %s, %s fit" % (size, fit)
    else:
        said = "a tapped hole for %s x 1.25 (coarse), drilled with the ISO 2306 tap drill (the thread not modelled)" % size
    r2 = d * d / 4
    text = ("A 60 x 40 x 25 block with a corner at the origin, and %s through it from (30, 20, 25) along -Z, its "
            "diameter taken from the program's own table of the standard." % said)
    ref = S.diff(S.box((0, 0, 0), (60, 40, 25)), S.cyl(d / 2, 25, base=(30, 20, 0)))
    traps = {"the next fit": q(60000) - PI * 25 * ((d + Q(1, 2)) ** 2 / 4)}
    return Core("feature.std_hole", SUB, dict(case=case), text, [box_step("A", (0, 0, 0), (60, 40, 25)), st],
                ref=ref, volume=q(60000) - PI * 25 * r2, area=q(box_area(60, 40, 25)) - PI * 2 * r2 + PI * d * 25,
                traps=traps)
