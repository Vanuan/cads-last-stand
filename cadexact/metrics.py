"""The reported numbers: one tally, used by the judge, the history and the site.

No single pass rate is reported. A program may decline a request the mathematics lets it
decline, so a rate that counts those as passes rewards declining, and it depends on where
the tolerance is put. The items are reported in three groups instead:

  must build    `regular` and `degenerate` items: a solid exists and the only accepted
                answer is that solid. Each one is built exactly, or is a gap (refused, or
                nothing usable built), or is a defect. These three add up to the group.
  must refuse   `invalid` items: no solid answer exists. Refusing is the only right answer.
  latitude      `subtol`, `nonmanifold` and `empty` items: more than one answer is right
                (build it, merge the sliver away, split the bodies, refuse). What the
                program chose is shown, not scored. Only a defect counts against it.

A defect is a wrong body, a body the program's own check rejects, a right body with a
wrong number reported for it, a crash, or no answer in time. It is never accepted in any
group, and the defect rate is over every scored item the program was asked.

`exact_by_family` is the must-build exact rate with every family weighing the same, so
the figure does not follow how many variants the corpus happens to hold of each family.
`exact_by_subsystem` is the mean of the subsystems' rates, a subsystem's rate being the
mean of its families' rates: every subsystem weighs the same, and inside one every family.

`headline` is what a run is quoted by: the must-build exact rate on the core items (the
item field `set`) with every subsystem weighing the same. The core set holds four items
of a design at most and 48 of a family at most, so no family counts for more because the
corpus builds it in more sizes and placements. Every other figure is over all items.

`designs` scores a design rather than an item. A design is a family and one parameter
set (the item field `design`), across the poses and scales the corpus asks it in: the
same part, moved and scaled. A program gets a design right only when every item of it
it was asked is right: every must-build item exact, every must-refuse item refused, and
no defect among its latitude items. Designs whose asked items are all latitude items are
left out (nothing in them has to be built). The coarser key, the family, would merge
different parts (a hole of another size is another design); the finer one, `orbit`,
keeps the scales apart and so never asks whether a part survives being scaled.

`skipped_by_label` splits the items a program could not attempt (it has no command, or
the adapter none) by the item's label: `kernel` (geometry any modeler's kernel does),
`modeler` (features and history a modeling program offers on top) and `application`
(assemblies, files).
"""

FAILS = ("wrong", "mismeasured", "invalid-body", "crash", "hang")
KINDS = ("wrong", "invalid-body", "mismeasured", "hang", "crash")
MUST_BUILD = ("regular", "degenerate")
MUST_REFUSE = ("invalid",)
LATITUDE = ("subtol", "nonmanifold", "empty")
CHOICES = ("exact", "snapped", "split", "empty", "refused")
LABELS = ("kernel", "modeler", "application")


def group(item):
    """'build', 'refuse', 'latitude', or None for an unscored item."""
    if not item.get("scored"):
        return None
    c = item["class"]
    if c in MUST_BUILD:
        return "build"
    if c in MUST_REFUSE:
        return "refuse"
    return "latitude"


def outcome(item, j):
    """One of: exact, gap, defect (must build); refused, defect (must refuse);
    a CHOICES name, unaccepted or defect (latitude). None when not asked or not scored."""
    g = group(item)
    v = j["verdict"]
    if g is None or v == "skipped":
        return None
    if v in FAILS:
        return "defect"
    if g == "build":
        return "exact" if j["pass"] else "gap"
    if g == "refuse":
        return "refused" if j["pass"] else "defect"
    return v if j["pass"] and v in CHOICES else "unaccepted"


def asked(rows):
    """{id: (item, verdict)} for the scored items the program has a command for."""
    return {i: r for i, r in rows.items() if outcome(r[0], r[1]) is not None}


def tally(rows, only=None):
    """The numbers for one program and version. `rows` is {id: (item, verdict dict)};
    `only`, when given, restricts the tally to those ids (a common set of two programs)."""
    a = asked(rows)
    if only is not None:
        a = {i: r for i, r in a.items() if i in only}
    build = {"n": 0, "exact": 0, "gaps": 0, "refused": 0, "defects": 0}
    refuse = {"n": 0, "refused": 0, "defects": 0}
    lat = {c: dict({"n": 0, "defects": 0, "unaccepted": 0}, **{k: 0 for k in CHOICES}) for c in LATITUDE}
    kinds = {k: 0 for k in KINDS}
    fam, sub, sub_fams = {}, {}, {}
    designs = {}                        # design -> [all right so far, has a scored item]
    defects = 0
    for it, j in a.values():
        o = outcome(it, j)
        g = group(it)
        d = designs.setdefault(it.get("design") or it["id"], [True, False])
        if g in ("build", "refuse"):
            d[1] = True
            d[0] = d[0] and o in ("exact", "refused")
        elif o == "defect":
            d[0] = False
        if j["verdict"] in FAILS:
            kinds[j["verdict"]] += 1
            defects += 1
        elif o == "defect":            # a body built from a request with no solid answer
            kinds["wrong"] += 1
            defects += 1
        if g == "build":
            build["n"] += 1
            key = {"exact": "exact", "gap": "gaps", "defect": "defects"}[o]
            build[key] += 1
            build["refused"] += j["verdict"] == "refused"
            t = fam.setdefault(it["family"], [0, 0])
            t[0] += o == "exact"
            t[1] += 1
            t = sub.setdefault(it["subsystem"], [0, 0])
            t[0] += o == "exact"
            t[1] += 1
            sub_fams.setdefault(it["subsystem"], set()).add(it["family"])
        elif g == "refuse":
            refuse["n"] += 1
            refuse["refused" if o == "refused" else "defects"] += 1
        else:
            t = lat[it["class"]]
            t["n"] += 1
            t["defects" if o == "defect" else o] += 1
    by_family = sum(float(e) / n for e, n in fam.values()) / len(fam) if fam else 0.0
    rate = {f: float(e) / n for f, (e, n) in fam.items()}
    by_subsystem = sum(sum(rate[f] for f in fs) / len(fs) for fs in sub_fams.values()) / len(sub_fams) if sub_fams else 0.0
    scored = [ok for ok, has in designs.values() if has]
    skipped = [it for i, (it, j) in rows.items()
               if j["verdict"] == "skipped" and it.get("scored") and (only is None or i in only)]
    by_label = {k: 0 for k in LABELS}
    for it in skipped:
        by_label[it.get("label", "kernel")] += 1
    return {
        "asked": len(a),
        "skipped": len(skipped),
        "skipped_by_label": by_label,
        "designs": {"n": len(scored), "exact": sum(scored)},
        "build": build,
        "exact_by_family": round(100.0 * by_family, 2),
        "exact_by_subsystem": round(100.0 * by_subsystem, 2),
        "refuse": refuse,
        "latitude": lat,
        "defects": defects,
        "kinds": kinds,
        "subsystems": {k: sub[k] for k in sorted(sub)},
        "families": {k: fam[k] for k in sorted(fam)},
    }


def core_ids(rows):
    """The ids of the core items among `rows` ({id: (item, verdict dict)}): the set the
    headline is computed on. An item with no mark (a corpus before 0.7.0) counts as core."""
    return {i for i, (it, _) in rows.items() if it.get("set", "core") == "core"}


def headline(rows):
    """The headline of one run: the must-build exact rate on the core items with every
    subsystem weighing the same, and beside it the rate over the core items one by one."""
    t = tally(rows, core_ids(rows))
    b = t["build"]
    return {"n": b["n"], "exact": b["exact"], "defects": b["defects"], "gaps": b["gaps"],
            "by_subsystem": t["exact_by_subsystem"], "by_family": t["exact_by_family"],
            "by_item": round(pct(b["exact"], b["n"]), 2)}


def changes(rows0, rows1):
    """Paired changes between two runs, on the items both were asked:
    {"both", "exact_gained", "exact_lost", "defects_fixed", "defects_new"}, each a sorted id list
    except "both", a count. Exact changes are over must-build items, defects over all."""
    a0, a1 = asked(rows0), asked(rows1)
    both = set(a0) & set(a1)
    o0 = {i: outcome(*a0[i]) for i in both}
    o1 = {i: outcome(*a1[i]) for i in both}
    mb = [i for i in both if group(a0[i][0]) == "build"]
    return {
        "both": len(both),
        "exact_gained": sorted(i for i in mb if o0[i] != "exact" and o1[i] == "exact"),
        "exact_lost": sorted(i for i in mb if o0[i] == "exact" and o1[i] != "exact"),
        "defects_fixed": sorted(i for i in both if o0[i] == "defect" and o1[i] != "defect"),
        "defects_new": sorted(i for i in both if o0[i] != "defect" and o1[i] == "defect"),
    }


def pct(p, n):
    return 100.0 * p / n if n else 0.0
