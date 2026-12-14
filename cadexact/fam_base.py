"""Shared pieces for the item families: the registry, build steps and common formulas.

Lengths are mm. All inputs are exact decimals; nothing here uses a float.
"""
from fractions import Fraction as Q

from .exact import PI, q, sqrt, acos, asin
from .item import P, D, TAU

FAMILIES = []


# What part of a CAD program a family's items load (item metadata, beside `subsystem`):
#   kernel       geometry and topology the modelling kernel provides: primitives, booleans,
#                blends, offsets, sweeps, local face edits, questions asked of a finished body
#   modeler      what a feature history adds on top: features replayed or re-evaluated
#                (patterns, the hole command, helical features, editing an earlier step)
#   application  what the application does around the model: assemblies, file exchange,
#                tables of sizes
# A family is `kernel` unless it says otherwise; the families written before the labels
# existed take theirs from LABELS by the start of their name.
LABELS = {"pattern.": "modeler", "feature.": "modeler", "asm.": "application", "io.": "application"}


def label_of(name):
    for prefix, label in LABELS.items():
        if name.startswith(prefix):
            return label
    return "kernel"


def family(name, subsystem, lengths, cases, why, label=None):
    """Register a family. `lengths` are the parameters a scale multiplies; `cases` are the
    base parameter sets (decimal strings; `_scales` limits the scales of one case, `_poses`
    its placements)."""
    def reg(fn):
        FAMILIES.append({"name": name, "subsystem": subsystem, "lengths": lengths,
                         "cases": cases, "make": fn, "why": why, "label": label or label_of(name)})
        return fn
    return reg


# --- build steps -------------------------------------------------------------------

def _prim(op, name, mode, target, **kw):
    st = {"op": op, "name": name, "mode": mode}
    if mode != "new":
        st["target"] = target
    st.update(kw)
    return st


def box_step(name, mn, size, mode="new", target=None):
    return _prim("box", name, mode, target, min=P(*mn), size=P(*size))


def cyl_step(name, base, r, h, axis="+z", mode="new", target=None):
    # axis: "+x", "+y", "+z", or a unit vector with exact decimal components
    return _prim("cylinder", name, mode, target, base=P(*base),
                 axis=axis if isinstance(axis, str) else P(*axis), r=D(r), h=D(h))


def cone_step(name, base, r0, r1, h, axis="+z", mode="new", target=None):
    return _prim("cone", name, mode, target, base=P(*base), axis=axis, r0=D(r0), r1=D(r1), h=D(h))


def sphere_step(name, c, r, mode="new", target=None):
    return _prim("sphere", name, mode, target, center=P(*c), r=D(r))


def torus_step(name, c, R, r, mode="new", target=None):
    return _prim("torus", name, mode, target, center=P(*c), axis="+z", R=D(R), r=D(r))


def plane(point, normal):
    return {"point": P(*point), "normal": P(*normal)}


# --- shared formulas -----------------------------------------------------------------

def box_area(a, b, c):
    return 2 * (a * b + b * c + c * a)


def segment(r, d):
    """Area of the part of a disc of radius r beyond a line at distance d from its centre
    (d < 0: the centre is beyond the line too, so this is the larger part)."""
    if d >= r:
        return q(0)
    if d <= -r:
        return PI * r * r
    if d < 0:
        return PI * r * r - segment(r, -d)
    if d == 0:
        return PI * r * r / 2
    return acos(d / r) * (r * r) - sqrt(r * r - d * d) * d


def lens2d(r, p):
    """Overlap area of two discs of radius r whose centres are p apart."""
    if p >= 2 * r:
        return q(0)
    return 2 * segment(r, p / 2)


def cap(R, h):
    """Volume of a spherical cap of height h."""
    return PI * h * h * (3 * R - h) / 3


def gap_class(g, at_zero):
    if g == 0:
        return at_zero
    return "subtol" if abs(g) <= TAU else "regular"


def fmt(v):
    return D(v)


SC3 = ["0.01", "1", "1000"]
GAPS = ["-0.01", "-0.0001", "-0.00002", "-0.00001", "-0.000001", "0",
        "0.000001", "0.00001", "0.00002", "0.0001", "0.01"]
KEY_GAPS = {"-0.00002", "-0.00001", "0", "0.00001", "0.00002"}
# More rungs, built only for the families cadexact/depth.py marks as hard: inside the
# tolerance, between two and five tolerances, and a millimetre scale apart from the rest.
MORE_GAPS = ["-0.001", "-0.00005", "-0.000005", "-0.000003", "0.000003", "0.000005", "0.00005", "0.001"]


def ladder(base, name, values=GAPS, **extra):
    """One case per value of the swept parameter: every value at scale 1, and the ones at
    and next to the tolerance at every scale."""
    out = []
    for g in list(values) + (MORE_GAPS if values is GAPS else []):
        c = dict(base)
        c[name] = g
        c.update(extra)
        c["_scales"] = SC3 if g in KEY_GAPS else ["1"]
        c["_deep_scales"] = SC3            # a hard family builds every rung at every size
        if g not in values:
            c["_min_depth"] = 3
        out.append(c)
    return out


BLOCK = dict(a="60", b="40", c="25")


def strip(R, y):
    """Area of the part of a disc of radius R, centred at the origin, with x >= 0 and
    0 <= Y <= y (negative for y < 0): the integral of sqrt(R^2 - Y^2)."""
    return (sqrt(R * R - y * y) * y + asin(y / R) * (R * R)) / 2


def rational_sqrt(v):
    """The square root of a fraction that is a perfect square."""
    from math import isqrt
    v = Q(v)
    n, d = isqrt(v.numerator), isqrt(v.denominator)
    if n * n != v.numerator or d * d != v.denominator:
        raise ValueError("%s is not a perfect square" % v)
    return Q(n, d)
