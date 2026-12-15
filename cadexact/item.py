"""Items: the neutral build recipe, the reference solid and the exact expected values."""
import hashlib
from math import isqrt
import json
from fractions import Fraction as Q

from . import solid as S
from .exact import X, q, qpi, show, enclose, decimal, dec, parse, bounded

# The reference modelling tolerance, in mm. A wall, gap or overlap at or under it is
# "sub-tolerance": a kernel may build it, merge it away, or refuse.
TAU = Q("0.00001")
# Relative allowance for a kernel's own mass-property integration.
REL = Q(1, 10 ** 9)
DIGITS = 24

# class -> the verdicts that pass
ACCEPT = {
    "regular": ["exact"],
    "degenerate": ["exact"],
    "subtol": ["exact", "snapped", "refused"],
    "nonmanifold": ["exact", "split", "refused"],
    "empty": ["empty", "refused"],
    "invalid": ["refused"],
    "convention": None,     # recorded, not scored
}


def P(*v):
    """A point or vector as exact decimal strings."""
    return [dec(parse(x)) for x in v]


def D(v):
    return dec(parse(v))


def pick(point, margin):
    """A point exactly on the entity to select, and how far every other entity of that
    kind is from the point (rounded down)."""
    m = parse(margin)
    return {"point": P(*point), "margin": decimal(m, 6, False)}


def measure(x):
    """An exact value with its certified decimal bounds."""
    x = q(x)
    lo, hi = enclose(x, 200)
    p = qpi(x)
    if p is not None and all(k == 0 or c == 0 for k, c in p.items()):
        lo = hi = Q(p.get(0, 0))        # a rational value needs no interval arithmetic
    out = {"exact": show(x), "lo": decimal(lo, DIGITS, False), "hi": decimal(hi, DIGITS, True)}
    if p is not None:
        out["tier"] = "A"
        out["qpi"] = {str(k): str(c) for k, c in sorted(p.items())}
        # the machine-checked enclosure of this value: lean/CadExact/Values
        c = [str(Q(out["qpi"].get(str(k), "0"))) for k in range(3)]
        out["lean"] = "CadExact.Values.v_" + hashlib.sha256("|".join(c).encode()).hexdigest()[:12]
    else:
        why = bounded(x)
        if why:
            # no closed form: a proven enclosure, with the argument that gives it
            out["tier"] = "P"
            out["why"] = sorted(set(why))
        else:
            out["tier"] = "B"
    return out


def mid(m):
    return (Q(m["lo"]) + Q(m["hi"])) / 2


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def item_id(family, params):
    h = hashlib.sha256(canonical([family, params]).encode()).hexdigest()[:10]
    return "%s.%s" % (family, h)


def band(volume, area):
    """How far a reported volume may be from the exact one: every face moved by TAU,
    plus the relative allowance."""
    return TAU * area + REL * volume


def area_band(area):
    """How far a reported area may be from the exact one. Moving every face by TAU changes
    the area by about TAU times the length of the body's edges, taken here as 16 times the
    square root of the area; the relative part is one part in a million, because programs
    integrate the area of curved faces numerically. Area is a secondary measure: it never
    decides a verdict."""
    n, d = area.numerator, area.denominator
    root = Q(isqrt(n * d) + 1, d)
    return 16 * TAU * root + area / 10 ** 6


class Core:
    """What a family returns for one parameter set, before placement."""

    def __init__(self, family, subsystem, params, brief, build, klass="regular", *,
                 ref=None, volume=None, area=None, centroid=None, bbox=None, bodies=1,
                 stages=None, alts=None, traps=None, deltas=None, numeric=True, root=None,
                 area_hi=None, inertia=None, reach2=None, measures=None, overlap=False):
        if klass not in ACCEPT:
            raise ValueError(klass)
        self.family = family
        self.subsystem = subsystem
        self.params = {k: (D(v) if isinstance(v, (Q, int)) and not isinstance(v, bool) else v)
                       for k, v in params.items()}
        self.brief = brief
        self.build = build
        self.klass = klass
        self.ref = ref
        self.volume = None if volume is None else q(volume)
        self.area = None if area is None else q(area)
        self.centroid = None if centroid is None else tuple(q(c) for c in centroid)
        self.bbox = None if bbox is None else (tuple(Q(v) for v in bbox[0]), tuple(Q(v) for v in bbox[1]))
        self.bodies = bodies
        self.stages = stages            # volume after each build step, or None
        # name -> {"volume": X, "bodies": n}, an answer the judge accepts in place of the expected
        # one; with "verdict": "exact", another right answer (a round by another documented law),
        # judged exact
        self.alts = alts or {}
        self.traps = traps or {}        # name -> X: volumes a known wrong outcome would give
        self.deltas = deltas or []      # (name, reference solid, exact volume[, root box])
        self.numeric = numeric          # False: too thin for the sampling cross-check
        self.root = root                # a tighter box than the reference's own, for the cross-checks
        # an upper bound on the area, for the volume band, when the area itself is not given
        self.area_hi = None if area_hi is None else q(area_hi)
        # the second moments of volume about the centre of mass (a 3 x 3 matrix: the integrals
        # of x_i x_j), with reach2, the square of a radius about the centre of mass that holds
        # the body; and other measures the item asks for: name -> (exact value, band)
        self.inertia = inertia
        self.reach2 = None if reach2 is None else Q(reach2)
        self.measures = measures or {}
        # two bodies that overlap: the reference solid is their union, a picture of them, and
        # the expected volume is the sum of the bodies' volumes
        self.overlap = overlap
        if self.volume is not None and self.area is None and self.area_hi is None:
            raise ValueError("%s: a volume needs an area, or an upper bound on it" % family)


def expected_block(volume, area, centroid, bbox, bodies):
    e = {"bodies": bodies, "volume": measure(volume)}
    if area is not None:
        e["area"] = measure(area)
    if centroid is not None:
        e["centroid"] = [measure(c) for c in centroid]
    if bbox is not None:
        e["bbox"] = {"min": [str(v) for v in bbox[0]], "max": [str(v) for v in bbox[1]]}
    return e
