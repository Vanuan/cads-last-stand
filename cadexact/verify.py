"""Cross-check the closed forms against the reference solids:
    python -m cadexact.verify [--every N] [--only PREFIX]

For each item with a reference solid:
  1. proven: the expected volume lies inside the subdivision bounds (exact fractions);
  2. numeric: line integration agrees with it to 0.4% (floats, a third opinion). Bodies
     that are all thin wall are marked "numeric": false and skip this: sampling cannot
     resolve them. Their cavity is checked as a part instead.
  3. where the item asks for moments of inertia: line integration of the second moments
     agrees with each of the six to 1% of their sum;
  4. where it asks for a plane section's area or a point's distance from the body: lines
     across the plane, or rays from the point, agree with it to 1%.
Two bodies that overlap have no single solid to check: the part they share is checked as
a part, and the bodies themselves are primitives.
The same two checks run on each named part ("delta") of an item, to 1%.
The checks use the solid before its final placement: a rigid motion does not change volume.

What the sampled check cannot see. Its lines run along Z through a grid over the part's
bounding box, 24 x 24 cells to start, a cell split in four up to six times where the
lengths change: 1536 lines across at the finest. Along a line the length inside is exact,
so a part thin in Z is no trouble; but a part narrower across X or Y than a few of those
spacings, where its box does not shrink with it (an interference 0.001 thick between a pin
and its hole, a thin shell), can fall between the lines and be missed in part or whole.
So when the first count disagrees with the closed form, the part is counted again with
four times the lines across. If that count agrees, the part passes. If it does not, and
the two counts differ from each other by more than the tolerance, or either met nothing at
all, the part is reported as too thin for the sampled check, a failure, rather than as a
wrong closed form: such a part needs "numeric": false and a check of another kind
(tests/independent.py has exact chords along every axis). A ring 0.01 thick in a box 10
across is past what four times the lines resolve; 0.1 is not.

--every N checks every Nth item (CI uses this); --only PREFIX checks the items whose id
starts with it; the default checks all of them.
"""
import json
import os
import sys
from fractions import Fraction as Q
from multiprocessing import Pool

from . import numeric
from . import solid as S

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _unplaced(node):
    while node[0] == "pose":
        node = node[3]
    return node


BASE = 24       # numeric.volume's first grid, cells across


def _one(args):
    name, ref_json, lo, hi, root, tol = args
    node = _unplaced(S.from_json(ref_json))
    lo, hi = Q(lo), Q(hi)
    if root is not None:
        root = (tuple(Q(x) for x in root[0]), tuple(Q(x) for x in root[1]))
    problems = []
    blo, bhi = S.volume_bounds(node, 6000, root)
    if not (blo <= lo and hi <= bhi):
        problems.append("outside the proven bounds [%s, %s]" % (float(blo), float(bhi)))
    if tol is not None:
        try:
            mid = float((lo + hi) / 2)

            def agrees(x):
                # an enclosure that is wide (a value known only between bounds) widens the test
                return float(lo) - tol * abs(mid) <= x <= float(hi) + tol * abs(mid)
            num = numeric.volume(node, base=BASE, root=root)
            if not agrees(num):
                # four times the lines across: a part the first grid could not resolve
                fine = numeric.volume(node, base=4 * BASE, root=root)
                if not agrees(fine):
                    if num == 0 or fine == 0 or abs(fine - num) > tol * max(abs(num), abs(fine)):
                        problems.append("too thin for the sampled check: %.9g with %d lines across to start, "
                                        "%.9g with %d (closed form %.9g); mark it numeric: false and check it "
                                        "another way" % (num, BASE, fine, 4 * BASE, mid))
                    else:
                        problems.append("numeric %.9g vs closed form %.9g (%.3f%%)"
                                        % (fine, mid, 100 * abs(fine - mid) / abs(mid)))
        except ValueError as e:
            problems.append("numeric check not possible: %s" % e)
    width = float((bhi - blo) / ((lo + hi) / 2))
    return name, problems, width


def _inertia(args):
    name, ref_json, turned, want = args
    node = S.from_json(ref_json)
    M = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    if turned:                          # the placement is the outermost motion
        M = [[float(x) for x in row] for row in node[1]]
        node = node[3]
    try:
        _, _, s = numeric.moments(node)
    except ValueError as e:
        return name, ["numeric check of the inertia not possible: %s" % e], 0.0
    s = [[sum(M[i][a] * M[j][b] * s[a][b] for a in range(3) for b in range(3)) for j in range(3)] for i in range(3)]
    got = {"ixx": s[1][1] + s[2][2], "iyy": s[2][2] + s[0][0], "izz": s[0][0] + s[1][1],
           "pxy": s[0][1], "pyz": s[1][2], "pzx": s[2][0]}
    size = sum(abs(want[k]) for k in ("ixx", "iyy", "izz"))
    problems = ["%s: numeric %.9g vs closed form %.9g" % (k, got[k], want[k])
                for k in sorted(got) if abs(got[k] - want[k]) > 0.01 * size]
    return name, problems, 0.0


def _query(args):
    """A plane section's area by lines across the plane, or a point's distance from the
    body by rays sent out from it (the nearest entry over many directions): each to 1%."""
    name, ref_json, ask, want = args
    import math
    c = numeric.compile_node(S.from_json(ref_json))
    lo, hi = S.bbox(S.from_json(ref_json))
    reach = math.sqrt(sum(float(hi[i] - lo[i]) ** 2 for i in range(3)))
    if "plane" in ask:
        p = [float(Q(x)) for x in ask["plane"]["point"]]
        n = [float(Q(x)) for x in ask["plane"]["normal"]]
        if abs(n[2]) < 1e-12:                   # lines along Z, the one way a torus is integrated
            e2 = [0.0, 0.0, 1.0]
        else:
            a = [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0]
            e2 = [a[1] * n[2] - a[2] * n[1], a[2] * n[0] - a[0] * n[2], a[0] * n[1] - a[1] * n[0]]
            k = math.sqrt(sum(x * x for x in e2))
            e2 = [x / k for x in e2]
        e1 = [e2[1] * n[2] - e2[2] * n[1], e2[2] * n[0] - e2[0] * n[2], e2[0] * n[1] - e2[1] * n[0]]
        steps, got = 4000, 0.0
        du = 2 * reach / steps
        for i in range(steps):
            u = -reach + (i + 0.5) * du
            o = tuple(p[j] + u * e1[j] for j in range(3))
            got += sum(b - a for a, b in numeric.chord(c, o, tuple(e2))) * du
    elif ref_json[0] == "torus":
        return name, [], -1.0                   # rays off its axis: not checked here
    else:
        p = tuple(float(Q(x)) for x in ask["point"])
        got, m = math.inf, 40000
        for i in range(m):                      # directions spread evenly over the sphere
            z = 1 - (2 * i + 1) / m
            r = math.sqrt(1 - z * z)
            t = i * math.pi * (3 - math.sqrt(5))
            for a, b in numeric.chord(c, p, (r * math.cos(t), r * math.sin(t), z)):
                if b > 0:
                    got = min(got, max(a, 0.0))
                    break
    problems = [] if abs(got - want) <= 0.01 * abs(want) else ["numeric %.9g vs closed form %.9g" % (got, want)]
    return name, problems, 0.0


def _ends(v):
    """The certified ends of a measure; both are the value itself when it is rational."""
    p = v.get("qpi")
    if p is not None and set(p) <= {"0"}:
        x = p.get("0", "0")
        return x, x
    return v["lo"], v["hi"]


def jobs(items, every):
    """One job per distinct solid and expected value: the placements of an item share both."""
    seen = set()

    def once(name, ref, lo, hi, root, tol):
        key = json.dumps([S.to_json(_unplaced(S.from_json(ref))), lo, hi, root, tol], sort_keys=True)
        if key not in seen:
            seen.add(key)
            yield (name, ref, lo, hi, root, tol)

    for k, it in enumerate(items):
        if k % every:
            continue
        if it.get("reference") is not None and it.get("expected") and not it.get("overlap"):
            lo, hi = _ends(it["expected"]["volume"])
            yield from once(it["id"], it["reference"], lo, hi, it.get("root"),
                            0.004 if it.get("numeric", True) else None)
        for d in it.get("deltas") or []:
            lo, hi = _ends(d["volume"])
            yield from once(it["id"] + " / " + d["name"], d["reference"], lo, hi, d.get("root"), 0.01)


def main(argv):
    every = int(argv[argv.index("--every") + 1]) if "--every" in argv else 1
    with open(os.path.join(ROOT, "corpus", "items.jsonl"), encoding="utf-8") as f:
        items = [json.loads(l) for l in f]
    if "--only" in argv:
        prefix = argv[argv.index("--only") + 1]
        items = [i for i in items if i["id"].startswith(prefix)]
    work = list(jobs(items, every))
    spins, asks = [], []
    for k, it in enumerate(items):
        m = (it.get("expected") or {}).get("measures") or {}
        if k % every == 0 and "ixx" in m and it.get("reference") is not None:
            want = {n: (float(Q(v["lo"])) + float(Q(v["hi"]))) / 2 for n, v in m.items()}
            spins.append((it["id"] + " / inertia", it["reference"], it["axes"]["pose"] != "origin", want))
        if k % every == 0 and ("section" in m or "distance" in m) and it.get("reference") is not None:
            key = "section" if "section" in m else "distance"
            want = (float(Q(m[key]["lo"])) + float(Q(m[key]["hi"]))) / 2
            asks.append((it["id"] + " / " + key, it["reference"], it["build"][-1], want))
    with Pool() as pool:
        results = (pool.map(_one, work, chunksize=4) + pool.map(_inertia, spins, chunksize=2)
                   + pool.map(_query, asks, chunksize=1))
    bad = [(n, p) for n, p, _ in results if p]
    widths = sorted(w for n, _, w in results if not n.endswith((" / inertia", " / section", " / distance")) and w >= 0)
    widths = widths or [0.0]
    print("%d distinct solids checked; the enclosures computed from the reference solids are %.0f%% wide "
          "at the median, %.0f%% at worst"
          % (len(work), 100 * widths[len(widths) // 2], 100 * widths[-1]))
    if spins:
        print("%d inertia tensors checked by line integration" % len(spins))
    if asks:
        print("%d plane sections and point distances checked by lines and rays (%d on a torus by hand only)"
              % (len(asks), sum(1 for n, _, w in results if w < 0)))
    for n, p in bad:
        print("FAIL %s: %s" % (n, "; ".join(p)))
    print("all agree" if not bad else "%d disagree" % len(bad))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
