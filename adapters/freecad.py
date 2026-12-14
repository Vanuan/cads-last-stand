"""Run the corpus on FreeCAD: python adapters/freecad.py --cmd PATH/freecadcmd [--out FILE]
    [--jobs 4] [--only PREFIX] [--ids FILE] [--merge] [--missing] [--mesh] [--timeout 120]

One freecadcmd process per item, so a crash or a hang costs one item. The process is
given a file with the item's id and build recipe and nothing else (adapters/README.md),
and a user preferences file of its own (freecadcmd -u) that starts empty: every preference
is FreeCAD's default, and the user's own preferences are neither read nor written.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER = os.path.join(ROOT, "adapters", "freecad_worker.py")
sys.path.insert(0, ROOT)
import _run  # noqa: E402


def observe(cmd, version, item, timeout, workdir, want_mesh=False):
    tmp = tempfile.mkdtemp(prefix="item-", dir=workdir)
    job, out = os.path.join(tmp, "build.json"), os.path.join(tmp, "obs.json")
    with open(job, "w", encoding="utf-8") as f:
        json.dump({"id": item["id"], "build": item["build"]}, f)
    env = dict(os.environ, OC_BUILD=job, OC_OUT=out)
    obj = os.path.join(tmp, "mesh.obj")
    if want_mesh:
        env["OC_MESH"] = obj
    t0 = time.perf_counter()
    obs = {"id": item["id"]}
    try:
        with open(os.path.join(tmp, "log.txt"), "w") as log:
            p = subprocess.run([cmd, "-u", os.path.join(tmp, "user.cfg"), WORKER], env=env, stdout=log,
                               stderr=subprocess.STDOUT, timeout=timeout)
        try:
            with open(out, encoding="utf-8") as f:
                obs = json.load(f)
            if "id" not in obs:      # written before the mesh; the program then stopped
                obs["id"] = item["id"]
                obs["mesh_error"] = "the program stopped during the mesh export (exit %s)" % p.returncode
        except (OSError, ValueError):
            with open(os.path.join(tmp, "log.txt"), errors="replace") as log:
                tail = log.read()[-300:]
            obs.update(status="crash", message="exit %s with no observation: %s" % (p.returncode, tail.strip()))
    except subprocess.TimeoutExpired:
        try:                     # the body was built and measured; only its mesh ran out of time
            with open(out, encoding="utf-8") as f:
                obs = json.load(f)
            obs["mesh_error"] = "the mesh did not finish in %d s" % timeout
            obs["id"] = item["id"]
        except (OSError, ValueError):
            obs.update(status="timeout", message="no result in %d s" % timeout)
    obs.setdefault("seconds", round(time.perf_counter() - t0, 3))
    stl = (obs.get("measures") or {}).pop("_stl", None)
    if stl:
        # the mesh a measure step asked for, measured here (cadexact.mesh) before the folder goes
        m = _run.measure_mesh(stl)
        if m.get("volume") is None:
            obs.update(status="refused", message="the measure failed: " + str(m.get("error")))
            obs.pop("measures", None)
        else:
            obs["measures"].update(mesh_volume=m["volume"], watertight=1 if m.get("watertight") else 0)
    chord = obs.pop("mesh_chord", None)
    if obs.get("mesh_error"):
        obs["mesh"] = {"error": obs.pop("mesh_error")}
    elif chord is not None and os.path.exists(obj):
        obs["mesh"] = _run.measure_mesh(obj)
        obs["mesh"]["chord"] = chord
    obs.update(adapter="freecad", version=version)
    shutil.rmtree(tmp, ignore_errors=True)
    return obs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cmd", required=True, help="the freecadcmd program")
    ap.add_argument("--items", default=os.path.join(ROOT, "corpus", "items.jsonl"))
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=4)
    _run.add_arguments(ap)
    ap.add_argument("--mesh", action="store_true", help="also measure the program's own mesh of each body")
    ap.add_argument("--timeout", type=int, default=120)
    opts = ap.parse_args()
    text = subprocess.run([opts.cmd, "--version"], capture_output=True, text=True, timeout=120).stdout
    m = re.search(r"\d+\.\d+(\.\d+)?", text)
    version = m.group(0) if m else "unknown"
    with open(opts.items, encoding="utf-8") as f:
        items = [json.loads(l) for l in f]
    order = [i["id"] for i in items]
    items = _run.select(items, opts)
    out = opts.out or os.path.join(ROOT, "results", "freecad-%s.jsonl" % version)
    workdir = tempfile.mkdtemp(prefix="cadexact-freecad-")
    try:
        results, ran = _run.run(items, order, out,
                                lambda it: observe(opts.cmd, version, it, opts.timeout, workdir, opts.mesh), opts)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print("freecad %s: ran %d, %d items -> %s  %s" % (version, ran, len(results), out, counts))


if __name__ == "__main__":
    sys.exit(main())
