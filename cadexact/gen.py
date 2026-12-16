"""Generate the corpus: python -m cadexact.gen [--check]

Writes corpus/items.jsonl and corpus/manifest.json. The output depends on nothing but
this repository: no clock, no random numbers, no floats. Run twice, anywhere, and the
files are byte for byte the same. --check regenerates in memory and compares.
"""
import hashlib
import json
import os
import sys
from fractions import Fraction as Q

from . import solid as S
from .exact import q, enclose, decimal, parse
from .families import FAMILIES
from .depth import DEPTH
from .fam_base import SC3
from .item import (ACCEPT, TAU, REL, area_band, band, canonical, expected_block, item_id, measure, P)

VERSION = "0.7.0"
POSES = ["origin", "far", "turned", "turned+far"]
# A rotation with exact decimal entries: about Z by the 3-4-5 angle, then about X by the
# 7-24-25 angle.
TURN = S.matmul(S.rot_axis("z", Q(3, 5), Q(4, 5)), S.rot_axis("x", Q(7, 25), Q(24, 25)))
# A second one for the hardest families, with no axis left in a coordinate plane: about Y
# by the 44-117-125 angle, then about Z by the 7-24-25 angle, then about X by the 3-4-5 angle.
SKEW = S.matmul(S.rot_axis("x", Q(4, 5), Q(3, 5)),
                S.matmul(S.rot_axis("z", Q(24, 25), Q(7, 25)), S.rot_axis("y", Q(44, 125), Q(117, 125))))
DEEP_POSES = POSES + ["skew", "skew+far"]
TURNS = {"turned": TURN, "turned+far": TURN, "skew": SKEW, "skew+far": SKEW}
# The far placement is the same for every size: 100 to 200 m out, which with the largest
# body (100 m across) stays inside the size box below.
FAR = (Q(100000), Q(-200000), Q(50000))
# Every item fits in a cube of 1000 m about the origin, the modelling space the common
# kernels promise to work in at a resolution of 1e-5 mm or finer.
SIZE_BOX = Q(500000)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _num(v):
    if isinstance(v, str):
        try:
            return parse(v)
        except (ValueError, ZeroDivisionError):
            return v
    return v


def _shift(obj, t):
    """Move every point in a build recipe by t."""
    if isinstance(obj, list):
        return [_shift(x, t) for x in obj]
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in ("min", "base", "center", "point") and isinstance(v, list) and len(v) == 3:
                out[k] = P(*[parse(v[i]) + t[i] for i in range(3)])
            else:
                out[k] = _shift(v, t)
        return out
    return obj


def place(core, pose, scale):
    """The build, reference, centroid and bounding box of a core under a pose."""
    far = FAR
    build, ref, cen, bb = core.build, core.ref, core.centroid, core.bbox
    if pose == "origin":
        return build, ref, cen, bb
    if pose == "far":
        build = _shift(build, far)
        if ref is not None:
            ref = S.place(ref, far)
        if cen is not None:
            cen = tuple(c + far[i] for i, c in enumerate(cen))
        if bb is not None:
            bb = (tuple(bb[0][i] + far[i] for i in range(3)), tuple(bb[1][i] + far[i] for i in range(3)))
        return build, ref, cen, bb
    t = far if pose.endswith("+far") else (Q(0), Q(0), Q(0))
    M = TURNS[pose]
    # a body is turned before it is written to a file: the file then holds the placement
    tail = build[-1:] if build and build[-1]["op"] in CLOSING else []
    build = build[:len(build) - len(tail)] + [{"op": "move", "rotation": [P(*row) for row in M], "translation": P(*t)}] + tail
    if ref is not None:
        ref = S.place(ref, t, M)
    if cen is not None:
        cen = tuple(sum((cen[k] * M[i][k] for k in range(3)), q(0)) + t[i] for i in range(3))
    return build, ref, cen, None


def _ratio(x):
    return decimal(x, 4, False)


def make_item(fam, core, scale, pose, orbit, design=None):
    build, ref, cen, bb = place(core, pose, scale)
    last = _closing(build)
    axes = {"scale": str(scale) if scale.denominator == 1 else decimal(scale, 6, False), "pose": pose}
    it = {
        "id": item_id(core.family, [core.params, axes]),
        "family": core.family,
        "subsystem": core.subsystem,
        "label": fam.get("label", "kernel"),
        "class": core.klass,
        "accept": ACCEPT[core.klass],
        "scored": ACCEPT[core.klass] is not None,
        "axes": axes,
        "params": core.params,
        "brief": core.brief + _pose_text(pose, scale, bool(last)) + last,
        "build": build,
        "reference": None if ref is None else S.to_json(ref),
        "expected": None,
    }
    if orbit:
        it["orbit"] = item_id(core.family, [core.params, {"scale": axes["scale"]}])
    if design is not None:
        # one design: the family and its parameter set before scaling, over every size
        # and placement it is built in
        it["design"] = design
    stages = list(core.stages or [])
    if pose in TURNS and stages:
        stages.append(stages[-1])
    it["stages"] = [None if s is None else measure(s) for s in stages]
    if core.volume is not None:
        it["expected"] = expected_block(core.volume, core.area, cen, bb, core.bodies)
        vlo, vhi = enclose(core.volume, 200)
        alo, ahi = enclose(core.area if core.area is not None else core.area_hi, 200)
        bnd = band(vhi, ahi)
        it["band"] = {"volume": decimal(bnd, 6, True), "area": decimal(area_band(ahi), 6, True)}
        it["alts"] = {}
        for name, alt in sorted(core.alts.items()):
            a = {"bodies": alt["bodies"]}
            if "volume" in alt:
                a["volume"] = measure(alt["volume"])
            if "verdict" in alt:
                a["verdict"] = alt["verdict"]
            it["alts"][name] = a
        # how far, in bands, the nearest known wrong volume is from the right one
        wrong = [v for v in core.traps.values()]
        wrong += [s for s in (core.stages or [])[:-1] if s is not None]
        gaps = []
        for w in wrong:
            lo, hi = enclose(q(w) - core.volume, 200)
            gaps.append(min(abs(lo), abs(hi)) if lo * hi > 0 else Q(0))
        it["traps"] = {k: measure(v) for k, v in sorted(core.traps.items())}
        if gaps:
            ratio = min(gaps) / bnd
            it["discrimination"] = _ratio(ratio) if ratio > 0 else "0"
            it["weak"] = ratio < 4
        else:
            it["weak"] = False
        it["tier"] = it["expected"]["volume"]["tier"]
        meas, mband = {}, {}
        if core.inertia is not None:
            sm = [[q(x) for x in row] for row in core.inertia]
            if pose in TURNS:
                M = TURNS[pose]
                sm = [[sum((sm[a][b] * (M[i][a] * M[j][b]) for a in range(3) for b in range(3)), q(0))
                       for j in range(3)] for i in range(3)]
            tr = sm[0][0] + sm[1][1] + sm[2][2]
            # every face moved by TAU moves at most TAU x area of volume, no farther than the
            # reach from the centre of mass; and a part in a million for the integration
            b = TAU * ahi * core.reach2 + enclose(tr, 200)[1] * 2 / 10 ** 6
            for k, v in (("ixx", sm[1][1] + sm[2][2]), ("iyy", sm[2][2] + sm[0][0]), ("izz", sm[0][0] + sm[1][1]),
                         ("pxy", sm[0][1]), ("pyz", sm[1][2]), ("pzx", sm[2][0])):
                meas[k], mband[k] = v, b
        for k, (v, b) in core.measures.items():
            meas[k], mband[k] = v, b
        if meas:
            it["expected"]["measures"] = {k: measure(meas[k]) for k in sorted(meas)}
            it["band"]["measures"] = {k: decimal(mband[k], 6, True) for k in sorted(meas)}
        if core.overlap:
            it["overlap"] = True
        # parts of the body with their own closed form, checked on their own (in the
        # build frame, before any placement)
        it["deltas"] = []
        for d in core.deltas:
            e = {"name": d[0], "reference": S.to_json(d[1]), "volume": measure(d[2])}
            if len(d) > 3:
                e["root"] = [[str(Q(x)) for x in d[3][0]], [str(Q(x)) for x in d[3][1]]]
            it["deltas"].append(e)
        if not core.numeric:
            it["numeric"] = False
        if core.root is not None:
            it["root"] = [[str(Q(x)) for x in core.root[0]], [str(Q(x)) for x in core.root[1]]]
    else:
        it["traps"] = {k: measure(v) for k, v in sorted(core.traps.items())}
    return it


# steps that come after the placement: they act on the bodies where they finally are
CLOSING = ("roundtrip", "measure")
ASK = {
    "roundtrip": " Last, write every body to one STEP file, discard the model and read the file back.",
    "inertia": " Last, report the body's moments and products of inertia about its centre of mass, along the "
               "world axes, for a density of 1: ixx, iyy, izz (the integrals of y^2 + z^2, z^2 + x^2 and "
               "x^2 + y^2 over the body) and pxy, pyz, pzx (the integrals of xy, yz and zx).",
    "interference": " Last, report the volume the two bodies share (interference) and the shortest distance "
                    "between them (clearance: 0 when they touch or overlap).",
}
# questions asked of a finished body: the question itself is in the brief
for _k in ("contains", "distance", "section", "edge_length", "topology", "flat_area", "mesh", "face_area", "draft_angle", "volume_at", "min_thickness", "curvature", "undercut", "cut_length", "compare", "short_edges"):
    ASK[_k] = ""


def _closing(build):
    if not build or build[-1]["op"] not in CLOSING:
        return ""
    st = build[-1]
    if st["op"] == "roundtrip" and (st.get("format", "step"), st.get("unit", "mm")) != ("step", "mm"):
        return (" Last, write every body to one %s file%s, discard the model and read the file back."
                % (st["format"].upper(), " in inches" if st.get("unit", "mm") == "inch" else ""))
    if st["op"] == "measure" and st.get("bodies") and st["what"][0] == "interference":
        return (" Last, report the volume %s and %s share (interference) and the shortest distance between them "
                "(clearance: 0 when they touch or overlap)." % tuple(st["bodies"]))
    return ASK["roundtrip" if st["op"] == "roundtrip" else st["what"][0]]


def _pose_text(pose, scale, filed=False):
    if pose == "origin":
        return ""
    far = "(%s)" % ", ".join(P(*FAR))
    if pose == "far":
        return " Build all of it shifted by %s." % far
    turn = " Then turn everything about the origin by the rotation matrix in the %s step" % ("move" if filed else "last")
    return turn + (" and move it by %s." % far if pose.endswith("+far") else ".")


def cores():
    """(family, core, scale, pose, orbit) for every item, in a fixed order."""
    for fam in FAMILIES:
        n = 0
        depth = DEPTH.get(fam["name"], 0)
        for ci, case in enumerate(fam["cases"]):
            if case.get("_min_depth", 0) > depth:
                continue
            usual = case.get("_scales", SC3)
            scales = case.get("_deep_scales", usual) if depth >= 2 else usual
            base = {k: v for k, v in case.items() if not k.startswith("_")}
            design = item_id(fam["name"], [base])
            for s in scales:
                sc = Q(s)
                kw = {}
                for k, v in base.items():
                    v = _num(v)
                    kw[k] = v * sc if (k in fam["lengths"] and isinstance(v, Q)) else v
                try:
                    core = fam["make"](**kw)
                except ValueError:
                    if s in usual:
                        raise
                    continue                   # a rung that does not fit at this size
                if "_poses" in case:
                    poses = case["_poses"]     # a family whose point is not the placement
                elif core.volume is None:
                    poses = ["origin"]
                elif depth >= 3:
                    poses = DEEP_POSES
                elif depth >= 1 or (ci == 0 and s == "1"):
                    poses = POSES              # the first case is built in every pose
                else:
                    poses = [POSES[n % 4]]
                for pose in poses:
                    yield fam, core, sc, pose, len(poses) > 1, design
                n += 1


# The core set: the items the headline is computed on. A design built in many sizes and
# placements keeps four of them, chosen by this fixed list and never by any program's
# results: the part as drawn; turned, far away and small; turned and large; far away and
# not turned. Together they hold all three sizes and all four placements.
CORE_AXES = (("origin", "1"), ("turned+far", "0.01"), ("turned", "1000"), ("far", "1"))
CORE_KEEP = len(CORE_AXES)   # a design of this many items or fewer keeps them all
CORE_CAP = 48                # core items of one family, at most


def mark_sets(items):
    """Write `set` on every item: "core" or "extended". Every item stays in the corpus and
    is run and judged; the mark only says which table it is counted in."""
    designs = {}
    for i in items:
        designs.setdefault(i.get("design") or i["id"], []).append(i)
    kept = {}
    for d, xs in designs.items():
        if len(xs) <= CORE_KEEP:
            kept[d] = xs
        else:
            k = [x for x in xs if (x["axes"]["pose"], x["axes"]["scale"]) in CORE_AXES]
            kept[d] = k if k else xs[:CORE_KEEP]
    families = {}
    for d, xs in kept.items():
        families.setdefault(xs[0]["family"], []).append(d)
    core = set()
    for fam in sorted(families):
        # the designs of a family in turn from each class, so a capped family keeps its
        # mix of regular, degenerate and sub-tolerance designs
        by_class = {}
        for d in sorted(families[fam]):
            by_class.setdefault(kept[d][0]["class"], []).append(d)
        queues = [by_class[c] for c in sorted(by_class)]
        n, rank = 0, 0
        while any(rank < len(q) for q in queues):
            for q in queues:
                if rank < len(q):
                    xs = kept[q[rank]]
                    if n and n + len(xs) > CORE_CAP:
                        continue
                    n += len(xs)
                    core.update(x["id"] for x in xs)
            rank += 1
    for i in items:
        i["set"] = "core" if i["id"] in core else "extended"


def build_items():
    items = [make_item(*c) for c in cores()]
    for i in items:
        if i["reference"] is not None:
            lo, hi = S.bbox(S.from_json(i["reference"]))
            if max(max(abs(x) for x in lo), max(abs(x) for x in hi)) > SIZE_BOX:
                raise SystemExit("%s leaves the size box" % i["id"])
    mark_sets(items)
    ids = [i["id"] for i in items]
    if len(set(ids)) != len(ids):
        dup = sorted({i for i in ids if ids.count(i) > 1})
        raise SystemExit("duplicate ids: %s" % dup[:5])
    return items


def render(items):
    lines = "".join(canonical(i) + "\n" for i in items)
    counts = {}
    for i in items:
        for key in ("subsystem", "class", "family", "label"):
            counts.setdefault(key, {}).setdefault(i[key], 0)
            counts[key][i[key]] += 1
    manifest = {
        "version": VERSION,
        "items": len(items),
        "scored": sum(1 for i in items if i["scored"]),
        "tolerance_mm": decimal(TAU, 6, False),
        "size_box_mm": str(SIZE_BOX),
        "relative_allowance": decimal(REL, 6, False),
        "tier_A": sum(1 for i in items if i.get("tier") == "A"),
        "tier_B": sum(1 for i in items if i.get("tier") == "B"),
        "tier_P": sum(1 for i in items if i.get("tier") == "P"),
        "weak": sum(1 for i in items if i.get("weak")),
        "core": sum(1 for i in items if i.get("set") == "core"),
        "counts": {k: dict(sorted(v.items())) for k, v in sorted(counts.items())},
        "sha256": hashlib.sha256(lines.encode()).hexdigest(),
    }
    return lines, json.dumps(manifest, indent=2, sort_keys=True) + "\n"


def main(argv):
    items = build_items()
    lines, manifest = render(items)
    p_items = os.path.join(ROOT, "corpus", "items.jsonl")
    p_man = os.path.join(ROOT, "corpus", "manifest.json")
    if "--check" in argv:
        ok = True
        for path, text in ((p_items, lines), (p_man, manifest)):
            with open(path, encoding="utf-8", newline="") as f:
                if f.read() != text:
                    print("stale: %s" % os.path.relpath(path, ROOT))
                    ok = False
        print("corpus is up to date" if ok else "run python -m cadexact.gen")
        return 0 if ok else 1
    os.makedirs(os.path.dirname(p_items), exist_ok=True)
    for path, text in ((p_items, lines), (p_man, manifest)):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print(manifest)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
