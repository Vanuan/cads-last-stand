"""Run the corpus on Autodesk Fusion through Fusion's local MCP server.

    python adapters/fusion.py [--exe PATH/Fusion360.exe] [--out results/FILE.jsonl]
        [--only PREFIX] [--ids FILE] [--merge] [--missing] [--timeout 120] [--workdir DIR]
        [--mesh] [--torus-revolve]

An adapter turns the neutral build recipe into one program's commands, runs them, and
writes down what the program did (adapters/README.md). It never reads the expected
values and never decides whether a result is right.

How Fusion is driven. Fusion has no command-line mode. With its MCP server turned on, it
listens on 127.0.0.1:27182 and runs a Python script sent to its `fusion_mcp_execute` tool
inside the running program, with Fusion's own API. This file loads
`adapters/fusion_worker.py` into Fusion's Python once each time Fusion starts, then sends
one short script per item with the item's id and recipe (and nothing else); the worker
builds it in a new document, measures it, closes the document without saving, and writes
the observation, one JSON object, to a file in the work folder, which this file reads.
Nothing is saved to Fusion's cloud, and nothing is sent anywhere but to that local server.
One Fusion process runs the items one at a time. If an item gets no answer in --timeout
seconds, or Fusion's process ends, this file stops Fusion (and the error-report window
of a Fusion that died, without sending a report), records the item as `timeout` or
`crash`, starts Fusion again and goes on. By default it also starts Fusion again every
1,000 items, and waits while the machine has less than 4 GB of memory free. Run it with
no other Fusion work open.

Notes on what the rows test:
- Direct modelling: each item's design is set to direct modelling (no timeline); a
  parametric design gives the same bodies more slowly.
- Primitives are the API's primitive bodies (TemporaryBRepManager: box, cylinder or cone,
  sphere, torus) added to the design; join, cut and intersect are Fusion's Combine.
  Fusion's own Box, Cylinder, Sphere and Torus features cannot be made from its API
  (their collections have no add). The API's torus is made about the world origin
  whatever centre it is given, so the adapter makes it there, about +z, and moves it
  into place with the same manager's transform. --torus-revolve makes each torus instead
  as Fusion's Revolve of a circle a full turn: a comparison, not used for the published
  file.
- Extrude, revolve, sweep and loft are Fusion's features on sketches drawn on a
  construction plane in the recipe's plane; a sketched step that joins, cuts or
  intersects uses the feature's own operation with the target as the body it acts on.
  A sweep's section is sketched square to the path at its start, a ring as two circles
  (the region between them); the sweep keeps it square to the path. A sketch in which
  Fusion finds other than one region is refused in the adapter's words.
- Fillet, chamfer, shell, draft, offset face (Fusion's Press Pull of a face), delete face
  and hole are Fusion's features, with tangent chains off. A chamfer with two distances
  is built unflipped and, if its edge on the `d1_face` is not `d1` from the picked edge,
  built again flipped from the body as it was. A draft is about a construction plane in
  the neutral plane, unflipped, with a positive angle (Fusion then leans the faces inward
  along the plane's normal). A hole sits on the flat face at the point if that face looks
  back along the hole, otherwise on a construction plane through the point; a through
  hole is Fusion's "All" extent; a flat bottom is a tip angle of 180 degrees.
- Composed: `pattern_linear` and `pattern_circular` are Fusion's Rectangular or Circular
  Pattern of a copy of the patterned step's tool body, then Combine of the copies with
  the target (the original tool's own combine was done by its step).
- Picks: an edge or a face is picked by Fusion's search for entities near the recipe's
  point (findBRepUsingPoint) on the named body, and Measure's minimum distance from each
  to the point: the nearest within a quarter of the pick's margin (for an edge, with any
  other within 0.0001 more, the pieces of an edge split at the point). A point that finds
  none is refused in the adapter's words ("no edge at the picked point").
- `move_face` is unsupported: Fusion's Move takes faces in its API, but it fails with
  "InternalValidationError : featVec.size() > 0" in a parametric design and ends the Fusion
  process in direct modelling, on a plain box face as well. `vertex_chamfer` is
  unsupported: no Fusion feature cuts a corner off by a plane.
- Sheets: Fusion's surface features (Extrude, Revolve, Loft and Sweep with `isSolid`
  false, Patch, Thicken, Stitch at 1e-5 mm, Trim, Extend, Offset); the side of a thicken or
  an offset is the face's normal at the recipe's point. Surface bodies are not counted,
  measured nor checked. This part was written from the API reference and has not been run.
- Round trip: Fusion's STEP export of the root component, the document closed, and the
  file imported into a new document; what comes back is measured.
- Measures: the physical properties at Fusion's very high accuracy. Inertia: Fusion gives
  the moments about the world origin, in kg cm^2 for the body's material, with the
  products as tensor entries (the negatives of the integrals); they are moved to the
  centre of mass with Fusion's own mass and centre, and converted to density 1 in mm^5
  with the body's volume over its mass. Interference: the volume of the bodies Fusion's
  Interference finds, coincident faces left out. Clearance: Measure's minimum distance.
- `bodies` counts the lumps of the solid bodies (Fusion puts pieces that do not touch in
  bodies of their own, so this is also Fusion's body count). `valid` says every body is
  closed (`isSolid`): Fusion's API has no check of a body beyond that. Volume, area,
  centre of mass and box are Fusion's physical properties and tight box, in mm.
- Errors: a feature Fusion cannot make raises an error from the API call, recorded as
  refused with Fusion's words; an "UnexpectedError" (an exception inside Fusion) is
  recorded as a crash, as is Fusion's process ending.
- --mesh also writes Fusion's own triangulation of the bodies (each body's mesh
  calculator, asked for a surface tolerance of 1e-5 of the part's size, which is the
  chord recorded) as an OBJ file and measures it with cadexact.mesh, so that the judge
  can tell a wrong body from a wrong volume.
"""
import argparse
import ctypes
import glob
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import _run  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://127.0.0.1:27182/mcp"
PORT = 27182
MODULE = "cadexact_fusion_worker"
# Fusion's MCP server wraps sys.stdout and sys.stderr in a new writer on every call and
# never takes it off again: after some 400 calls a print goes through 400 wrappers and
# overflows the stack, and the script's output is lost without an error. Each script
# first points the newest wrapper at the stream underneath, so the chain stays one deep.
UNWRAP = '''import sys
def _unwrap():
    for name in ("stdout", "stderr"):
        w = getattr(sys, name)
        if type(w).__name__ != "_NsSanitizedWriter":
            continue
        inner = vars(w).get("_original")
        while type(inner).__name__ == "_NsSanitizedWriter":
            inner = vars(inner).get("_original")
        vars(w)["_original"] = inner
'''
INSTALL = UNWRAP + '''import types
def run(_):
    _unwrap()
    m = types.ModuleType(%(module)r)
    exec(compile(%(src)r, "fusion_worker.py", "exec"), m.__dict__)
    m.STAMP = %(stamp)r
    sys.modules[%(module)r] = m
    print("INSTALLED " + m.APP.version)
'''
# The observation is written to a file as well as printed: the file is what is read.
ITEM = UNWRAP + '''def run(_):
    _unwrap()
    w = sys.modules.get(%(module)r)
    if w is None or getattr(w, "STAMP", None) != %(stamp)r:
        print("NEED-WORKER")
        return
    text = w.observe_json(%(job)r)
    with open(%(obs)r, "w", encoding="utf-8") as f:
        f.write(text)
    print("OBS " + text)
'''


class Gone(Exception):
    """Fusion's process ended, or its server closed the connection."""


class Late(Exception):
    pass


class Client:
    """Fusion's MCP server: JSON-RPC over HTTP, answers as JSON or as an event stream."""

    def __init__(self):
        self.sid, self.n = None, 0
        self._post({"jsonrpc": "2.0", "id": self._id(), "method": "initialize",
                    "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "cadexact", "version": "1"}}}, 60)
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"}, 60)

    def _id(self):
        self.n += 1
        return self.n

    def _post(self, body, timeout):
        req = urllib.request.Request(URL, data=json.dumps(body).encode(), method="POST", headers={
            "Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
        if self.sid:
            req.add_header("Mcp-Session-Id", self.sid)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            self.sid = r.headers.get("Mcp-Session-Id") or self.sid
            if "event-stream" not in (r.headers.get("Content-Type") or ""):
                text = r.read().decode("utf-8", "replace")
                return json.loads(text) if "id" in body else None
            for raw in r:
                line = raw.decode("utf-8", "replace").rstrip("\r\n")
                if line.startswith("data:"):
                    try:
                        msg = json.loads(line[5:])
                    except ValueError:
                        continue
                    if "id" in body and msg.get("id") == body["id"] and ("result" in msg or "error" in msg):
                        return msg
            if "id" not in body:
                return None
        raise Gone("the server closed the stream without an answer")

    def script(self, source, timeout):
        msg = self._post({"jsonrpc": "2.0", "id": self._id(), "method": "tools/call",
                          "params": {"name": "fusion_mcp_execute",
                                     "arguments": {"featureType": "script", "object": {"script": source}}}}, timeout)
        if "error" in msg:
            raise RuntimeError(json.dumps(msg["error"])[:2000])
        res = msg["result"]
        text = "\n".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
        try:
            wrapped = json.loads(text)
        except ValueError:
            wrapped = None
        if isinstance(wrapped, dict) and "message" in wrapped:
            if wrapped.get("success") is False or res.get("isError"):
                raise RuntimeError(str(wrapped.get("error") or wrapped["message"])[:4000])
            return str(wrapped["message"])
        if res.get("isError"):
            raise RuntimeError(text[:4000])
        return text


def _pids(image):
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq %s" % image, "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    pids = []
    for line in out.splitlines():
        cells = [c.strip('"') for c in line.split('","')]
        if len(cells) > 1 and cells[0].strip('"').lower() == image.lower():
            pids.append(int(cells[1]))
    return pids


def _memory_mb(pid):
    out = subprocess.run(["tasklist", "/FI", "PID eq %d" % pid, "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        cells = [c.strip('"') for c in line.split('","')]
        if len(cells) >= 5:
            try:
                return int(cells[4].replace("K", "").replace(",", "").replace(".", "").strip().strip('"')) // 1024
            except ValueError:
                return None
    return None


class _MemoryStatus(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def free_memory_mb():
    st = _MemoryStatus()
    st.dwLength = ctypes.sizeof(_MemoryStatus)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return st.ullAvailPhys // (1024 * 1024)


def _port_open():
    s = socket.socket()
    s.settimeout(1)
    try:
        s.connect(("127.0.0.1", PORT))
        return True
    except OSError:
        return False
    finally:
        s.close()


def find_exe():
    base = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Autodesk", "webdeploy", "production")
    found = glob.glob(os.path.join(base, "*", "Fusion360.exe"))
    if not found:
        raise SystemExit("Fusion360.exe not found under %s: give --exe" % base)
    return max(found, key=os.path.getmtime)


class Fusion:
    """The one Fusion process the items run in."""

    def __init__(self, exe, log):
        self.exe, self.log = exe, log
        self.client, self.version, self.stamp = None, None, None
        self.ran = 0                    # items since Fusion was started
        with open(os.path.join(HERE, "fusion_worker.py"), encoding="utf-8") as f:
            self.src = f.read()

    def up(self):
        if self.client is not None:
            return
        if not _port_open():
            self.stop()
            subprocess.Popen([self.exe], creationflags=0x00000008 | 0x00000200, close_fds=True)
            t0 = time.time()
            while not _port_open():
                if time.time() - t0 > 600:
                    raise SystemExit("Fusion's MCP server did not open port %d in 600 s" % PORT)
                time.sleep(2)
            self.log("Fusion started (%d s)" % (time.time() - t0))
        for _ in range(90):
            try:
                self.client = Client()
                break
            except Exception:  # noqa: BLE001  still starting
                time.sleep(2)
        else:
            raise SystemExit("Fusion's MCP server does not answer")
        self.stamp = "%s-%d" % (time.time(), os.getpid())
        out = self.call(INSTALL % {"module": MODULE, "src": self.src, "stamp": self.stamp}, 300)
        if "INSTALLED" not in out:
            raise SystemExit("the worker did not load into Fusion: %s" % out[:1000])
        self.version = out.split("INSTALLED", 1)[1].strip().split()[0]
        self.ran = 0

    def call(self, source, timeout):
        """A script's output, or Late after `timeout` seconds, or Gone if Fusion died."""
        box = {}

        def go():
            try:
                box["out"] = self.client.script(source, timeout + 60)
            except BaseException as e:  # noqa: BLE001
                box["err"] = e

        th = threading.Thread(target=go, daemon=True)
        th.start()
        th.join(timeout)
        if th.is_alive():
            raise Late()
        if "err" in box:
            e = box["err"]
            if isinstance(e, (ConnectionError, urllib.error.URLError, socket.timeout, Gone, OSError)) \
                    or not _pids("Fusion360.exe"):
                raise Gone(str(e))
            raise e
        return box["out"]

    def stop(self):
        """Stop Fusion and the error-report window of a Fusion that died (no report is sent)."""
        for pid in _pids("Fusion360.exe"):
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
        for pid in _pids("cer_dialog.exe"):
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
        t0 = time.time()
        while (_pids("Fusion360.exe") or _port_open()) and time.time() - t0 < 60:
            time.sleep(1)
        self.client = None

    def memory_mb(self):
        pids = _pids("Fusion360.exe")
        return sum(_memory_mb(p) or 0 for p in pids)


def scrub(msg, workdir):
    for w in (workdir, workdir.replace("\\", "/"), workdir.replace("/", "\\")):
        msg = msg.replace(w + "\\", "").replace(w + "/", "").replace(w, "")
    return msg


def observe(fusion, item, opts, workdir, log):
    while free_memory_mb() < opts.pause_below:
        log("free memory %d MB: waiting" % free_memory_mb())
        time.sleep(30)
    if fusion.client is not None and (fusion.ran >= opts.restart_every or fusion.memory_mb() > opts.restart_above):
        log("restarting Fusion after %d items (%d MB)" % (fusion.ran, fusion.memory_mb()))
        fusion.stop()
    fusion.up()
    head = {"id": item["id"], "adapter": "fusion", "version": fusion.version}
    mesh_path = os.path.join(workdir, "mesh.obj")
    task = {"id": item["id"], "build": item["build"], "tmp": workdir}
    if opts.torus_revolve:
        task["torus"] = "revolve"
    if opts.mesh:
        task["mesh"] = mesh_path
        if os.path.exists(mesh_path):
            os.remove(mesh_path)
    job = json.dumps(task)
    obs_path = os.path.join(workdir, "observation.json")

    def script():
        return ITEM % {"module": MODULE, "stamp": fusion.stamp, "job": job, "obs": obs_path}

    src = script()
    t0 = time.perf_counter()
    for attempt in range(2):
        if os.path.exists(obs_path):
            os.remove(obs_path)
        try:
            out = fusion.call(src, opts.timeout)
        except Late:
            obs = dict(head, status="timeout", message="no answer in %d s" % opts.timeout)
            log("%s: no answer in %d s, stopping Fusion" % (item["id"], opts.timeout))
            fusion.stop()
            break
        except Gone as e:
            obs = dict(head, status="crash", message="the Fusion process ended during the item")
            log("%s: Fusion ended (%s)" % (item["id"], str(e)[:200]))
            fusion.stop()
            break
        except RuntimeError as e:
            # the server could not run the script at all: say so, and do not guess
            obs = dict(head, status="crash", message=("the MCP server: %s" % e)[:600])
            break
        if os.path.exists(obs_path):
            with open(obs_path, encoding="utf-8") as f:
                obs = dict(json.loads(f.read()), **head)
            break
        if "NEED-WORKER" in out and attempt == 0:
            fusion.client = None
            fusion.up()
            src = script()
            continue
        obs = dict(head, status="crash", message=("no observation came back: %s" % out[-400:])[:600])
        break
    fusion.ran += 1
    obs["seconds"] = round(time.perf_counter() - t0, 3)
    chord = obs.pop("mesh_chord", None)
    if obs.get("mesh_error"):
        obs["mesh"] = {"error": obs.pop("mesh_error")}
    elif chord is not None and os.path.exists(mesh_path):
        obs["mesh"] = _run.measure_mesh(mesh_path)
        obs["mesh"]["chord"] = chord
    if isinstance(obs.get("message"), str):
        obs["message"] = scrub(obs["message"], workdir)
    return obs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--exe", help="Fusion360.exe (default: the newest under %%LOCALAPPDATA%%\\Autodesk\\webdeploy)")
    ap.add_argument("--items", default=os.path.join(ROOT, "corpus", "items.jsonl"))
    ap.add_argument("--out")
    _run.add_arguments(ap)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--mesh", action="store_true", help="also measure Fusion's own mesh of each body")
    ap.add_argument("--torus-revolve", action="store_true",
                    help="make each torus by Revolve of a circle, not as the API's torus body: a comparison "
                         "(results/README.md gives it); the published file does not use it")
    ap.add_argument("--workdir", help="where the STEP files of round trips are written (default: a new temporary folder)")
    ap.add_argument("--pause-below", type=int, default=4096, help="MiB of free memory below which items wait")
    ap.add_argument("--restart-every", type=int, default=1000, help="items after which Fusion is started again")
    ap.add_argument("--restart-above", type=int, default=12000, help="MiB of Fusion's memory above which it is started again")
    opts = ap.parse_args()
    opts.jobs = 1                       # one Fusion, one item at a time
    exe = opts.exe or find_exe()

    def log(msg):
        print(time.strftime("%H:%M:%S"), msg, flush=True)

    fusion = Fusion(exe, log)
    fusion.up()
    version = fusion.version
    with open(opts.items, encoding="utf-8") as f:
        items = [json.loads(l) for l in f]
    order = [i["id"] for i in items]
    items = [{"id": i["id"], "build": i["build"]} for i in _run.select(items, opts)]
    out = opts.out or os.path.join(ROOT, "results", "fusion-%s.jsonl" % version)
    own = opts.workdir is None
    workdir = os.path.abspath(opts.workdir or tempfile.mkdtemp(prefix="cadexact-fusion-"))
    os.makedirs(workdir, exist_ok=True)
    counts, n = {}, [0]

    def one(it):
        obs = observe(fusion, it, opts, workdir, log)
        n[0] += 1
        counts[obs["status"]] = counts.get(obs["status"], 0) + 1
        if n[0] % 50 == 0:
            log("%d done: %s" % (n[0], counts))
        return obs

    try:
        results, ran = _run.run(items, order, out, one, opts)
    finally:
        if own:
            shutil.rmtree(workdir, ignore_errors=True)
    tally = {}
    for r in results:
        tally[r["status"]] = tally.get(r["status"], 0) + 1
    print("%s: ran %d, %d items -> %s  %s" % (version, ran, len(results), out, tally))


if __name__ == "__main__":
    main()
