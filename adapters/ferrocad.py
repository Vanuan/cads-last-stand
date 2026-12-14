"""Run the corpus on FerroCAD: python adapters/ferrocad.py --cmd PATH/ferrocadcmd [--out FILE]
    [--jobs 4] [--only PREFIX] [--ids FILE] [--merge] [--missing] [--mesh] [--timeout 120]

One ferrocadcmd process per item, so a crash or a hang costs one item. The process is
given a file with the item's id and build recipe and nothing else (adapters/README.md).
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
WORKER = os.path.join(ROOT, "adapters", "ferrocad_worker.py")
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
            p = subprocess.run([cmd, WORKER], env=env, stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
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
    chord = obs.pop("mesh_chord", None)
    if obs.get("mesh_error"):
        obs["mesh"] = {"error": obs.pop("mesh_error")}
    elif chord is not None and os.path.exists(obj):
        obs["mesh"] = _run.measure_mesh(obj)
        obs["mesh"]["chord"] = chord
    obs.update(adapter="ferrocad", version=version)
    shutil.rmtree(tmp, ignore_errors=True)
    return obs


VERSION_SNIPPET = "import FreeCAD, sys; sys.stdout.write('.'.join(FreeCAD.Version()[:3]))"


def version_of(cmd):
    """The version FerroCAD reports, from its own FreeCAD facade."""
    text = subprocess.run([cmd, "-c", VERSION_SNIPPET], capture_output=True, text=True, timeout=120).stdout
    m = re.search(r"\d+\.\d+(\.\d+)?", text)
    return m.group(0) if m else "unknown"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cmd", required=True, help="the ferrocadcmd program")
    ap.add_argument("--items", default=os.path.join(ROOT, "corpus", "items.jsonl"))
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=4)
    _run.add_arguments(ap)
    ap.add_argument("--mesh", action="store_true", help="also measure the program's own mesh of each body")
    ap.add_argument("--timeout", type=int, default=120)
    opts = ap.parse_args()
    version = version_of(opts.cmd)
    with open(opts.items, encoding="utf-8") as f:
        items = [json.loads(l) for l in f]
    order = [i["id"] for i in items]
    items = _run.select(items, opts)
    out = opts.out or os.path.join(ROOT, "results", "ferrocad-%s.jsonl" % version)
    workdir = tempfile.mkdtemp(prefix="cadexact-ferrocad-")
    try:
        results, ran = _run.run(items, order, out,
                                lambda it: observe(opts.cmd, version, it, opts.timeout, workdir, opts.mesh), opts)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print("ferrocad %s: ran %d, %d items -> %s  %s" % (version, ran, len(results), out, counts))


if __name__ == "__main__":
    sys.exit(main())
