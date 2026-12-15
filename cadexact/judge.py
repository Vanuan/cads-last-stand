"""Judge raw results against the corpus: python -m cadexact.judge results/<file>.jsonl [...]

A results file holds what a program did, one JSON line per item, in the form
adapters/README.md describes. Nothing in it is a verdict: verdicts are worked out here,
from today's corpus, every time. With two or more files the report ends with the items
where the programs agree with each other and not with the corpus.

Verdicts for a built result:
  exact         the right number of bodies and a volume inside the item's band; or the
                volume of another right answer the item names among its `alts` with
                "verdict": "exact" (a round by another documented radius law), with a note
                naming it
  snapped       the body a tolerance-sized feature leaves when it is merged away; nothing
                at all, when the whole result is nowhere thicker than the tolerance
  split         the right volume in a different number of bodies (non-manifold contact)
  empty         no body at all
  wrong         a body that is none of the above; the worst outcome, never accepted
  mismeasured   the body is right and a number reported for it is not: the program's own
                mesh of the body has the expected volume and the reported volume is off;
                or the volume is right and a measure the item asks for (a moment of inertia,
                an interference volume, a clearance) is outside its band. Never accepted either
  invalid-body  the program's own check says the body it built is not valid
A result whose status is `unmeasured` (the program built the body and then could not
measure it, adapters/README.md) is invalid-body too, with a note; so is a `built` result
that is not valid and has no volume, the way adapters wrote an unmeasured body before
the status existed.
And otherwise: refused, crash, hang, skipped (the adapter cannot express the item, or
gives none of the measures it asks for).
A verdict is accepted when it is in the item's `accept` list. The report gives no single
pass rate: see cadexact.metrics for the three groups it reports and why.
"""
import json
import os
import sys
from fractions import Fraction as Q
from math import isqrt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAILS = ("wrong", "mismeasured", "invalid-body", "crash", "hang")


def load_items(path=None):
    path = path or os.path.join(ROOT, "corpus", "items.jsonl")
    with open(path, encoding="utf-8") as f:
        return {i["id"]: i for i in (json.loads(l) for l in f)}


def _q(v):
    """An observed number as an exact fraction (a float is read as the binary value it is)."""
    if isinstance(v, bool) or v is None:
        raise TypeError("not a number")
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            raise ValueError("not finite")
        return Q(v)
    return Q(v)


def _within(obs, m, band):
    try:
        x = _q(obs)
    except (TypeError, ValueError):
        return False
    return Q(m["lo"]) - band <= x <= Q(m["hi"]) + band


def _sqrt_up(x):
    n, d = x.numerator, x.denominator
    return Q(isqrt(n * d) + 1, d)


def digits(obs, m):
    """How many decimal digits of the expected value the observed one reproduces."""
    try:
        x = _q(obs)
    except (TypeError, ValueError):
        return None
    lo, hi = Q(m["lo"]), Q(m["hi"])
    err = max(lo - x, x - hi, Q(0))
    ref = max(abs(lo), abs(hi))
    if ref == 0:
        return None
    if err == 0:
        return 16
    rel = err / ref
    d = 0
    while rel < 1 and d < 16:
        rel *= 10
        d += 1
    return d - 1 if d else 0


UNMEASURED = "the program built a body it could not measure"


def unmeasured(obs):
    """A body the program built and then could not measure: the status `unmeasured`, or the
    older spelling of it, `built`, not valid, with no volume (SolidCraft's adapter up to
    0.65.0 and MitCad's up to 0.77.0 wrote it so)."""
    st = obs.get("status")
    if st == "unmeasured":
        return True
    return st == "built" and obs.get("valid") is False and obs.get("volume") is None and obs.get("bodies") != 0


def judge(item, obs):
    """{"verdict", "pass", "notes", "secondary", "digits"} for one item and one observation."""
    out = {"verdict": None, "pass": None, "notes": [], "secondary": {}, "digits": None}
    st = obs.get("status")
    exp = item.get("expected")
    if st == "unsupported":
        out["verdict"] = "skipped"
        return out
    if st in ("crash", "timeout"):
        out["verdict"] = "crash" if st == "crash" else "hang"
    elif st == "refused":
        out["verdict"] = "refused"
    elif unmeasured(obs):
        out["verdict"] = "invalid-body"
        out["notes"].append(UNMEASURED)
    elif st == "built":
        bodies = obs.get("bodies")
        if obs.get("valid") is False:
            out["verdict"] = "invalid-body"
        elif bodies == 0:
            out["verdict"] = "empty"
            # a result that is nowhere thicker than the tolerance may vanish
            for name, alt in (item.get("alts") or {}).items():
                if alt["bodies"] == 0:
                    out["verdict"] = name
        elif exp is None:
            out["verdict"] = "wrong"
            out["notes"].append("built a body from a request that has no solid answer")
        else:
            band = Q(item["band"]["volume"])
            vol = obs.get("volume")
            if bodies == exp["bodies"] and _within(vol, exp["volume"], band):
                out["verdict"] = "exact"
                out["digits"] = digits(vol, exp["volume"])
            else:
                for name, alt in item.get("alts", {}).items():
                    if bodies == alt["bodies"] and _within(vol, alt.get("volume", exp["volume"]), band):
                        # an alternative is a verdict of its own, or another right answer
                        out["verdict"] = alt.get("verdict", name)
                        if out["verdict"] == "exact":
                            out["digits"] = digits(vol, alt["volume"])
                            out["notes"].append("the %s value" % name)
                        break
                else:
                    out["verdict"] = "wrong"
                    for name, trap in item.get("traps", {}).items():
                        if _within(vol, trap, band):
                            out["notes"].append("the volume is the %s value" % name)
                    if bodies != exp["bodies"] and _within(vol, exp["volume"], band):
                        out["notes"].append("right volume, %s bodies instead of %s" % (bodies, exp["bodies"]))
                    tol = _mesh_tolerance(item, obs)
                    if (bodies == exp["bodies"] and tol is not None
                            and _within(obs["mesh"]["volume"], exp["volume"], tol)
                            and not _within(vol, exp["volume"], tol)):
                        out["verdict"] = "mismeasured"
                        out["notes"].append("the mesh of the body has the expected volume")
            if out["verdict"] in ("exact", "snapped") and "measures" in exp:
                _measures(item, obs, out)
            if out["verdict"] == "exact":
                out["secondary"] = _secondary(item, obs)
                if item.get("weak"):
                    out["notes"].append("weak: the last step changes the volume by less than 4 bands")
    else:
        out["verdict"] = "crash"
        out["notes"].append("unknown status %r" % (st,))
    if item["scored"]:
        out["pass"] = out["verdict"] in item["accept"]
    stage = _first_bad_stage(item, obs)
    if stage is not None:
        out["notes"].append("first wrong volume after step %d" % stage)
    return out


# A point's place, as an adapter reports it, and the number the corpus gives it: a point
# within the tolerance of the boundary has the expected value +-1/2 with a band of 1/2, so
# either "on" or the side it is on is right there.
PLACES = {"inside": 1, "on": 0, "outside": -1}


def answer(v):
    """An observed measure as a number: a point's place is read by its name."""
    return PLACES.get(v, v) if isinstance(v, str) else v


def _measures(item, obs, out):
    """The measures an item asks for beyond the volume: each must be inside its band."""
    got = {k: answer(v) for k, v in (obs.get("measures") or {}).items()}
    want = item["expected"]["measures"]
    if not any(k in got for k in want):
        out["verdict"] = "skipped"
        out["notes"].append("none of the measures the item asks for was reported")
        return
    for k in sorted(want):
        if k not in got or not _within(got[k], want[k], Q(item["band"]["measures"][k])):
            out["verdict"] = "mismeasured"
            out["notes"].append("%s is %s, expected %s" % (k, got.get(k), want[k]["lo"][:14]))


def _mesh_tolerance(item, obs):
    """How far the volume of a mesh may be from the body's: a mesh whose vertices lie on
    the faces and whose triangles stay within `chord` of them is off by at most
    chord x area. None when there is no mesh or no area to bound it with."""
    mesh = obs.get("mesh")
    exp = item.get("expected")
    if not mesh or mesh.get("volume") is None or not exp or "area" not in exp:
        return None
    return Q(item["band"]["volume"]) + Q(str(mesh.get("chord", 0))) * Q(exp["area"]["hi"])


def _secondary(item, obs):
    """Measures that do not decide the verdict: area, centre of mass, bounding box, mesh."""
    exp = item["expected"]
    res = {}
    # Within tolerance the area is not compared: a hole that overlaps its neighbour by 1e-5 mm
    # and one that touches it differ by nothing in volume and by a slot's worth of wall in area.
    if "area" in exp and obs.get("area") is not None and item["class"] != "subtol":
        res["area"] = _within(obs["area"], exp["area"], Q(item["band"]["area"]))
    scale = _sqrt_up(Q(exp["area"]["hi"])) if "area" in exp else Q(1)
    if "centroid" in exp and obs.get("centroid") is not None:
        ok = True
        for o, m in zip(obs["centroid"], exp["centroid"]):
            tol = scale / 10 ** 6 + max(abs(Q(m["lo"])), abs(Q(m["hi"]))) / 10 ** 9
            ok = ok and _within(o, m, tol)
        res["centroid"] = ok
    if "bbox" in exp and obs.get("bbox") is not None:
        ok = True
        for key in ("min", "max"):
            for o, e in zip(obs["bbox"][key], exp["bbox"][key]):
                e = Q(e)
                tol = scale / 10 ** 6 + abs(e) / 10 ** 9
                try:
                    ok = ok and abs(_q(o) - e) <= tol
                except (TypeError, ValueError):
                    ok = False
        res["bbox"] = ok
    mesh = obs.get("mesh")
    if mesh and mesh.get("volume") is not None:
        # a mesh inscribed within `chord` of the faces is off by at most chord x area
        tol = _mesh_tolerance(item, obs)
        if tol is not None:
            res["mesh_volume"] = _within(mesh["volume"], exp["volume"], tol)
        # a zero-thickness wall or a touching contact has no watertight mesh to give
        if mesh.get("watertight") is not None and item["class"] not in ("subtol", "nonmanifold"):
            res["mesh_watertight"] = bool(mesh["watertight"])
    return res


def _first_bad_stage(item, obs):
    sv = obs.get("stage_volumes")
    if not sv or not item.get("stages") or not item.get("band"):
        return None
    band = Q(item["band"]["volume"])
    for k, (o, m) in enumerate(zip(sv, item["stages"])):
        if o is None or m is None:
            continue
        if not _within(o, m, band * 4):
            return k + 1
    return None


def read_results(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def summary_lines(t):
    """The reported numbers of one tally (cadexact.metrics), as text lines."""
    from .metrics import LATITUDE, KINDS, pct
    b, r = t["build"], t["refuse"]
    lines = [
        "must build (regular and degenerate items; the only right answer is the solid): %d asked" % b["n"],
        "  built exactly      %5d  %5.1f%%   (%.1f%% with every family weighing the same)" % (
            b["exact"], pct(b["exact"], b["n"]), t["exact_by_family"]),
        "  gaps               %5d  %5.1f%%   a valid request refused (%d) or nothing usable built" % (
            b["gaps"], pct(b["gaps"], b["n"]), b["refused"]),
        "  defects            %5d  %5.1f%%" % (b["defects"], pct(b["defects"], b["n"])),
        "must refuse (no solid answer exists): %d of %d refused, %d built something" % (
            r["refused"], r["n"], r["defects"]),
        "defects, over all %d scored items asked: %d (%.2f%%): %s" % (
            t["asked"], t["defects"], pct(t["defects"], t["asked"]),
            ", ".join("%s %d" % (k, t["kinds"][k]) for k in KINDS)),
        "more than one right answer (shown, not scored; only a defect counts):",
    ]
    for c in LATITUDE:
        x = t["latitude"][c]
        if x["n"]:
            lines.append("  %-12s %4d asked: exact %d, snapped %d, split %d, empty %d, refused %d, "
                         "not an accepted answer %d, defects %d" % (
                             c, x["n"], x["exact"], x["snapped"], x["split"], x["empty"], x["refused"],
                             x["unaccepted"], x["defects"]))
    dz = t["designs"]
    lines.append("designs right in every pose and scale asked: %d of %d (%.1f%%)" % (
        dz["exact"], dz["n"], pct(dz["exact"], dz["n"])))
    lines.append("skipped (the adapter has no command for the item): %d (%s)" % (
        t["skipped"], ", ".join("%s %d" % kv for kv in t["skipped_by_label"].items())))
    return lines


def report(items, results, out=sys.stdout):
    from . import metrics
    rows = []
    for obs in results:
        it = items.get(obs["id"])
        if it is None:
            continue
        rows.append((it, obs, judge(it, obs)))
    w = out.write
    name = results[0].get("adapter", "?") + " " + str(results[0].get("version", "")) if results else "?"
    by_id = {it["id"]: (it, j) for it, _, j in rows}
    t = metrics.tally(by_id)
    w("%s\n" % name)
    h = metrics.headline(by_id)
    w("headline (core set, %d must-build items asked): %.1f%% exact with every subsystem weighing "
      "the same (%.1f%% by family, %.1f%% item by item)\n" % (h["n"], h["by_subsystem"], h["by_family"], h["by_item"]))
    w("all items:\n")
    for line in summary_lines(t):
        w(line + "\n")
    scored = [r for r in rows if r[2]["pass"] is not None and r[2]["verdict"] != "skipped"]
    verdicts = {}
    for _, _, j in rows:
        verdicts[j["verdict"]] = verdicts.get(j["verdict"], 0) + 1
    w("verdicts: %s\n" % ", ".join("%s %d" % kv for kv in sorted(verdicts.items())))
    w("\nmust-build items by subsystem\n")
    tab = {}
    for it, _, j in scored:
        if metrics.group(it) != "build":
            continue
        x = tab.setdefault(it["subsystem"], [0, 0, 0])
        x[0] += 1
        x[1] += bool(j["pass"])
        x[2] += j["verdict"] in FAILS
    for k in sorted(tab):
        n, p, bad = tab[k]
        w("  %-14s %4d of %4d exact   %3d defects   %3d gaps\n" % (k, p, n, bad, n - p - bad))
    sec = {}
    for _, _, j in rows:
        for k, v in j["secondary"].items():
            t = sec.setdefault(k, [0, 0])
            t[0] += 1
            t[1] += bool(v)
    if sec:
        w("\nsecondary measures on exact results\n")
        for k in sorted(sec):
            w("  %-16s %4d of %4d agree\n" % (k, sec[k][1], sec[k][0]))
    dig = sorted(j["digits"] for _, _, j in rows if j["digits"] is not None)
    if dig:
        w("\nvolume digits on exact results: median %d, lowest %d\n" % (dig[len(dig) // 2], dig[0]))
    fails = [r for r in scored if not r[2]["pass"]]
    if fails:
        w("\ngaps, defects and answers not accepted\n")
        for it, obs, j in fails:
            msg = (obs.get("message") or "").replace("\n", " ")[:110]
            w("  %-34s %-11s %-12s %s %s\n" % (it["id"], it["class"], j["verdict"], "; ".join(j["notes"]), msg))
    return rows


def common_report(items, named_results, out=sys.stdout):
    """The same numbers on the scored items every program was asked: the only figures
    of two programs that are over the same items."""
    from . import metrics
    tabs = []
    for name, results in named_results:
        tabs.append((name, {o["id"]: (items[o["id"]], judge(items[o["id"]], o)) for o in results if o["id"] in items}))
    common = None
    for _, rows in tabs:
        ids = set(metrics.asked(rows))
        common = ids if common is None else common & ids
    out.write("on the %d scored items every program was asked\n" % len(common))
    for name, rows in tabs:
        out.write("\n%s\n" % name)
        for line in summary_lines(metrics.tally(rows, common)):
            out.write(line + "\n")
    return common


def disputes(items, named_results, out=sys.stdout):
    """Items where two or more programs give the same volume, to 9 digits, and the corpus
    calls it wrong: either they share a defect or the corpus is mistaken. Each one needs
    a person to re-derive the expected value."""
    per = {}
    for name, results in named_results:
        for obs in results:
            it = items.get(obs["id"])
            if it is None or obs.get("status") != "built" or obs.get("volume") is None:
                continue
            if not it.get("scored") or not (it.get("expected") or {}).get("volume"):
                continue            # nothing to dispute: the corpus gives no volume for it
            if judge(it, obs)["verdict"] in ("wrong", "mismeasured"):
                per.setdefault(obs["id"], []).append((name, obs["volume"], obs.get("bodies")))
    found = []
    for iid, lst in sorted(per.items()):
        for i in range(len(lst)):
            for k in range(i + 1, len(lst)):
                a, b = _q(lst[i][1]), _q(lst[k][1])
                if lst[i][2] == lst[k][2] and abs(a - b) <= max(abs(a), abs(b)) / 10 ** 9:
                    found.append((iid, lst[i][0], lst[k][0], lst[i][1]))
    out.write("\ncorpus disputes (programs agree with each other, not with the corpus): %d\n" % len(found))
    for iid, a, b, v in found:
        out.write("  %s: %s and %s both report %r; expected %s\n" % (
            iid, a, b, v, items[iid]["expected"]["volume"]["exact"]))
    return found


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    items = load_items()
    named = []
    for path in argv:
        results = read_results(path)
        report(items, results)
        print()
        named.append((os.path.basename(path), results))
    if len(named) > 1:
        common_report(items, named)
        disputes(items, named)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
