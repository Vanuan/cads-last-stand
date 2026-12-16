"""Build the static site: the newest results, each program's history, and the item viewer.

    python -m cadexact.site [--out _site] [results/*.jsonl ...]

Every results file is judged with today's corpus, so the numbers on the site are what
`python -m cadexact.judge` prints. With no files named, every `results/*.jsonl` is used.

The site is plain files:

    index.html                 the newest version of each program that was run on today's
                               corpus (site/index.html)
    history.html               every program on the earlier corpus version's items (the same
                               page, reading data/summary-<version>.json); only the version
                               just before today's is kept
    program.html?p=<program>   one program's versions over time (site/program.html); with
                               &c=<version>, on the earlier corpus version's items
    data/summary.json          one row per program and version (cadexact.metrics), each with
                               its headline on the core set ("core"), the paired changes
                               between versions, and the programs side by side on the core
                               items all of them were asked (and on all those items, "all")
    data/summary-<version>.json  the same over the earlier corpus version's items, all runs
    data/item-results.json     what each program did on each item, for the viewer
    viewer/index.html          the item viewer (viewer/index.html)
    corpus/items.jsonl         the corpus, which the viewer reads
    corpus/manifest.json

A results file is named `<program>-<version>.jsonl`. `results/runs.json` gives each
program its display name and, where known, each version's release date.
"""
import glob
import json
import os
import re
import shutil
import sys

from . import metrics
from .judge import ROOT, judge, load_items, read_results
CODES = "0123456789abcdefghijklmnopqrstuvwxyz"


def _key(version):
    return tuple((0, int(p)) if p.isdigit() else (1, p) for p in re.split(r"[.\-]", str(version)))


def split_name(path):
    """('solidcraft', '0.55.0') from results/solidcraft-0.55.0.jsonl."""
    base = os.path.basename(path)
    base = base[:-6] if base.endswith(".jsonl") else base
    program, _, version = base.partition("-")
    return program, version


def judge_file(path, items):
    """{id: (item, verdict dict)} for the items of today's corpus the file has."""
    rows = {}
    for obs in read_results(path):
        it = items.get(obs["id"])
        if it is not None:
            rows[obs["id"]] = (it, judge(it, obs))
    return rows


def tally(rows, only=None):
    """One version's numbers: see cadexact.metrics."""
    return metrics.tally(rows, only)


def compare(programs):
    """The newest version of each program, tallied on the core items every one of them was
    asked, so the rates are over the same items and each subsystem weighs the same in the
    big figure. Each row also carries, under "all", its tally over every scored item they
    were all asked: the smaller figure beside the big one, and the designs, which are judged
    over every pose and size; and, there too, how many items of the whole corpus the program
    could not attempt (an item skipped is never asked, so it is in no common set). With one
    program it is that program's own tally, so the page can still draw it; None with no
    program."""
    newest = [(name, version, rows) for name, (version, rows) in programs]
    if not newest:
        return None
    common = None
    for _, _, rows in newest:
        ids = set(metrics.asked(rows))
        common = ids if common is None else common & ids
    first = newest[0][2]
    core = metrics.core_ids({i: first[i] for i in common})
    out = []
    for name, version, rows in newest:
        row = dict({"name": name, "version": version}, **metrics.tally(rows, core))
        every, own = metrics.tally(rows, common), metrics.tally(rows)
        row["all"] = {k: every[k] for k in ("asked", "build", "designs", "defects", "exact_by_family",
                                            "exact_by_subsystem")}
        row["all"].update(skipped=own["skipped"], skipped_by_label=own["skipped_by_label"])
        out.append(row)
    return {"items": len(core), "all_items": len(common), "rows": out}


def core_row(rows):
    """One run's headline (cadexact.metrics.headline) with its core tally by subsystem and
    by family, for the charts and tables drawn on the core set."""
    row = metrics.headline(rows)
    t = metrics.tally(rows, metrics.core_ids(rows))
    row["subsystems"], row["families"] = t["subsystems"], t["families"]
    return row


def item_label(item, j):
    """What the viewer shows for one program on one item."""
    v = j["verdict"]
    if j["pass"] is None:
        return "not scored"
    if j["pass"] and v != "exact" and metrics.group(item) == "latitude":
        return v + " (allowed)"
    return v


def previous_corpus(items, version):
    """(earlier version, ids of today's items it had, its step), from corpus/history.json,
    or (None, None, None).

    For each corpus version the file names what it added, as families ("new_families", as
    0.6.0 did) or as items ("new_items", as 0.7.0 did, which added items to families that
    were already there), the items it removed ("removed_items"), and says in a few lines
    what changed ("changes"). An item of today's corpus belongs to the earlier version
    when neither its family nor its id is one this version added."""
    path = os.path.join(ROOT, "corpus", "history.json")
    if not os.path.exists(path):
        return None, None, None
    with open(path, encoding="utf-8") as f:
        step = json.load(f).get(version)
    if not step:
        return None, None, None
    families, added = set(step.get("new_families", ())), set(step.get("new_items", ()))
    return step["after"], {iid for iid, it in items.items() if it["family"] not in families and iid not in added}, step


def summarize(programs, items, version, meta):
    """The summary of some runs over some items: ({...}, labels, columns)."""
    summary = {
        "corpus": {
            "version": version,
            "items": len(items),
            "scored": sum(1 for i in items.values() if i.get("scored")),
            "core": len(metrics.core_ids({iid: (it, None) for iid, it in items.items()})),
            "families": len({i["family"] for i in items.values()}),
            "subsystems": sorted({i["subsystem"] for i in items.values()}),
            "family_subsystem": {i["family"]: i["subsystem"] for i in items.values()},
            "subsystem_items": {name: sum(1 for i in items.values() if i["subsystem"] == name)
                                for name in sorted({i["subsystem"] for i in items.values()})},
        },
        "programs": [],
    }
    labels, columns, newest = [], [], []
    for program in sorted(programs):
        info = meta.get(program, {})
        runs = sorted(programs[program], key=lambda r: _key(r[0]))
        entry = {"key": program, "name": info.get("name", program), "url": info.get("url"), "runs": []}
        for version_, rows in runs:
            row = {"version": version_}
            row.update(info.get("versions", {}).get(version_, {}))
            row.update(tally(rows))
            row["core"] = core_row(rows)
            if entry["runs"]:
                ch = metrics.changes(runs[len(entry["runs"]) - 1][1], rows)
                row["changes"] = {k: (v if k == "both" else len(v)) for k, v in ch.items()}
            entry["runs"].append(row)
            labels.append("%s %s" % (entry["name"], version_))
            columns.append(rows)
        summary["programs"].append(entry)
        newest.append((entry["name"], runs[-1]))
    summary["compare"] = compare(newest)
    return summary, labels, columns


def build(paths, out_dir):
    """Write the site. The front page and data/summary.json hold only the runs of today's
    corpus: a run counts when it has a row for an item this corpus version added. Every
    run with a row on the earlier version's items, counted on those items only, goes to
    history.html and data/summary-<earlier version>.json. Only that one earlier version
    is written. Returns the front page's summary."""
    items = load_items()
    with open(os.path.join(ROOT, "corpus", "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    meta = {}
    meta_path = os.path.join(ROOT, "results", "runs.json")
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)

    programs = {}
    for path in paths:
        program, version = split_name(path)
        rows = judge_file(path, items)
        if rows:
            programs.setdefault(program, []).append((version, rows))

    earlier, old_ids, step = previous_corpus(items, manifest.get("version"))
    if earlier is None:
        current = programs
    else:
        current = {}
        for program, runs in programs.items():
            kept = [(v, rows) for v, rows in runs if any(i not in old_ids for i in rows)]
            if kept:
                current[program] = kept
    summary, _, _ = summarize(current, items, manifest.get("version"), meta)
    _, labels, columns = summarize(programs, items, manifest.get("version"), meta)
    history = None
    if earlier is not None:
        old_items = {i: it for i, it in items.items() if i in old_ids}
        old_programs = {}
        for p, runs in programs.items():
            kept = [(v, {i: r for i, r in rows.items() if i in old_ids}) for v, rows in runs]
            kept = [(v, rows) for v, rows in kept if rows]
            if kept:
                old_programs[p] = kept
        history, _, _ = summarize(old_programs, old_items, earlier, meta)
        removed = len(step.get("removed_items", ()))
        history["corpus"]["current"] = manifest.get("version")
        history["corpus"]["removed"] = removed
        old_families = {it["family"] for it in old_items.values()}
        summary["corpus"]["previous"] = earlier
        summary["corpus"]["since_previous"] = {
            "items": history["corpus"]["items"], "families": history["corpus"]["families"],
            "subsystems": len(history["corpus"]["subsystems"]), "removed": removed,
            "grown": len({it["family"] for i, it in items.items() if i not in old_ids} & old_families),
            "changes": step.get("changes", [])}
        summary["not_run"] = [meta.get(p, {}).get("name", p) for p in sorted(programs) if p not in current]

    verdicts = ["exact"]
    per_item = {}
    for iid in sorted(items):
        cells = []
        for rows in columns:
            r = rows.get(iid)
            if r is None or r[1]["verdict"] == "skipped":
                cells.append("-")
                continue
            v = item_label(r[0], r[1])
            if v not in verdicts:
                verdicts.append(v)
            cells.append(CODES[verdicts.index(v)])
        per_item[iid] = "".join(cells)

    os.makedirs(os.path.join(out_dir, "data"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "viewer"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "corpus"), exist_ok=True)
    _dump(os.path.join(out_dir, "data", "summary.json"), summary)
    _dump(os.path.join(out_dir, "data", "item-results.json"), {"runs": labels, "verdicts": verdicts, "items": per_item})
    for name in ("index.html", "program.html"):
        shutil.copyfile(os.path.join(ROOT, "site", name), os.path.join(out_dir, name))
    if history is not None:
        _dump(os.path.join(out_dir, "data", "summary-%s.json" % earlier), history)
        with open(os.path.join(ROOT, "site", "index.html"), encoding="utf-8") as f:
            page = f.read()
        marker = "const HISTORY = null;"
        if marker not in page:
            raise RuntimeError("site/index.html has no '%s' line" % marker)
        with open(os.path.join(out_dir, "history.html"), "w", encoding="utf-8", newline="\n") as f:
            f.write(page.replace(marker, "const HISTORY = %s;" % json.dumps(earlier)))
    shutil.copyfile(os.path.join(ROOT, "viewer", "index.html"), os.path.join(out_dir, "viewer", "index.html"))
    for name in ("items.jsonl", "manifest.json"):
        shutil.copyfile(os.path.join(ROOT, "corpus", name), os.path.join(out_dir, "corpus", name))
    with open(os.path.join(out_dir, ".nojekyll"), "w", encoding="utf-8"):
        pass
    return summary


def _dump(path, data):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, separators=(",", ":"), sort_keys=True)
        f.write("\n")


def main(argv):
    out_dir = os.path.join(ROOT, "_site")
    if argv and argv[0] == "--out":
        out_dir, argv = argv[1], argv[2:]
    paths = argv or sorted(glob.glob(os.path.join(ROOT, "results", "*.jsonl")))
    if not paths:
        print("no results files")
        return 2
    summary = build(paths, out_dir)
    print("on corpus %s:" % summary["corpus"]["version"])
    for p in summary["programs"]:
        for r in p["runs"]:
            b, c = r["build"], r["core"]
            print("%-12s %-8s headline %.1f%% (core, %d must-build); all items: %5d of %5d exact (%.1f%%), "
                  "%4d gaps; defects %4d of %5d asked" % (
                      p["name"], r["version"], c["by_subsystem"], c["n"], b["exact"], b["n"],
                      metrics.pct(b["exact"], b["n"]), b["gaps"], r["defects"], r["asked"]))
    print("site written to " + out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
