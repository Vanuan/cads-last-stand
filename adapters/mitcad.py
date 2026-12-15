"""Run the corpus on MitCad through its headless MCP server.

    python adapters/mitcad.py --cli PATH/mitcad-cli [--out results/FILE.jsonl] [--jobs 3]
        [--only PREFIX] [--ids FILE] [--merge] [--missing] [--timeout 120] [--memory 8192]

An adapter turns the neutral build recipe into one program's commands, runs them, and
writes down what the program did (adapters/README.md). It never reads the expected
values and never decides whether a result is right.

How MitCad is driven. `mitcad-cli run` replays a script but cannot answer the queries a
pick by point needs, so each item gets its own `mitcad-cli mcp --workspace DIR` process
(no UI), and its tools `model_command` and `model_query` take MitCad's native JSON
feature definitions and queries, one feature per step, as a user's commands would add
them. The process is ended after the item; a crash or a hang loses only that item.

- Picks. An edge or a face is picked by a point on it: the `edges` or `faces` query gives
  every item's name and box; for the items whose box holds the point, the `measure` query
  gives the distance from the item to a cube 0.0002 wide at the point (added as a body for
  the purpose and undone at once). The nearest edge within a quarter of the pick's margin
  is taken, with any other edge no more than 0.0001 farther from the cube (the pieces of
  an edge split at the point), and the nearest face within it. Where nothing is that
  near, the item is refused with the adapter's words "no edge (face) at the picked
  point": the steps before did not leave the entity the recipe picks.
- Sketched features (extrude, revolve, loft, the path of a sweep) are drawn in a sketch
  whose frame is the recipe's plane; the region comes from the `profiles` query. A sketch
  in which MitCad finds no region is refused with the adapter's words "the sketch of the
  profile has 0 regions". An offset profile is the polygon drawn as construction lines
  and MitCad's own `sketch.offset` of their closed chain, corners `sharp`; the sign of the
  distance picks the side (positive to the right of the chain, so outward for a
  counter-clockwise polygon).
- A sweep of a disc or a ring is MitCad's Pipe (a circular section, `thickness` the wall
  of a ring); a sweep of a rectangle is MitCad's Sweep of a rectangle sketched square to
  the path at its start.
- A hole is MitCad's Hole placed on a plane through the picked point square to the hole,
  cutting the body named.
- Fillets, chamfers, shells and drafts act on the picked edges and faces only
  (`tangent_chain` false), as the recipe asks.
- fillet_variable: MitCad's variable Fillet, law `natural` (straight from the start to
  the end radius when no mid radius is given: the recipe's linear radius; the default
  `level` law is level at both ends). Its start vertex is named as MitCad names
  vertices, by the faces meeting there: V{a|b|f} for the picked edge E{a|b} and each
  other face f, the names the `measure` query finds being the edge's ends, the one at
  the recipe's point taken.
- helix_sweep: MitCad's Helix (a screw motion of the profile sketched in the plane
  through the axis; overlapping turns are their union), not its Coil.
- vertex_chamfer has no MitCad feature: unsupported.
- Sheet metal: Sheet Rules (thickness, bend radius, K-factor, material on the normal's
  side; the reliefs the rules require, which the recipe does not give, as the
  reference's example has them) and a base Face of the sketched profile. A flange is
  MitCad's Flange on the boundary the `sheet_reference` query names for the picked
  edge, position `inside` and length mode `outer` (both from the outer virtual sharp).
  flat_area: `set_flat_pattern` with its defaults, then the `flat_pattern` query's
  `area`.
- Sheets are MitCad's surface features: extrude, revolve, sweep and loft with
  `surface: true` (a closed profile by its region, an open chain by its curves; a loft of
  chains of curves, so a loft to a point is unsupported), Patch of a sketch region,
  Thicken (`new_body`; half to each side with `symmetric`), Stitch at the recipe's 1e-5 mm,
  Trim Surface by the picked face of the tool (extended), Extend Surface (`natural`) of the
  opening of the face beside the picked edge at the edge nearest the point, each opening of
  the face tried until the edge at the point has moved, and Offset Surface. Which side a
  thicken or an offset goes is asked of MitCad: a construction axis normal to the face at
  the recipe's point (`normal_to_face_at_point`, undone at once), whose direction the
  `datum` query gives, against the recipe's direction. With sheets in the recipe, surface
  bodies are neither counted, measured nor checked.
- roundtrip: the bodies are written to a STEP file (`model_export`), the model is closed,
  and another process reads the file back (`mitcad-cli import --structure base --save`);
  the design it writes is opened and measured. Where the measure names bodies, each is
  renamed after its recipe name first (`rename_body`) and found again by that name.
- mate: each part is renamed after its recipe name and made a component of its own
  (`components_from_bodies`), the fixed ones grounded (`ground_occurrence`), and the
  rules are one `add_constraint_set` of rows between the faces picked where the parts
  start (MitCad's a is the recipe's b): coincident is Align at offset 0, flush Align with
  `flip` at the recipe's offset, concentric Align of the two round faces, and angle
  MitCad's Angle between the normals (0 to 180 degrees: atan2(|sin|, cos)). A set MitCad
  does not solve is refused.
- split_face: MitCad's Split Face of the picked face by the profile sketched on the
  recipe's plane, along `dir`.
- mesh_solid: the triangles written to an STL file (a change of format only) and read
  into the design by `mitcad-cli import --open` (the design saved, closed and opened
  again around it), then MitCad's Convert Mesh as a faceted solid at its panel's first
  values (0.01 mm, 0.5 degrees). The hidden mesh body is neither counted, measured nor
  checked.
- subdiv: MitCad's Form of the cage given, every edge creased (no `sharpness`: sharp for
  good). link: MitCad's Derive of the source body (a body that follows it); combine:
  MitCad's Combine, the tool not kept.
- std_hole: an ISO 273 clearance hole's diameter is the `hole_sizes` query's for the size
  and fit (the recipe's medium is MitCad's normal), cut as a hole whose `clearance`
  names it, as the Hole panel does. ISO 2306: MitCad's own tapped hole for the size's
  ISO metric coarse thread (the first designation `thread_sizes` lists for the size, its
  default internal class, the thread cosmetic). MitCad bores a tapped hole at the
  thread's basic minor diameter D1, not at the ISO 2306 tap drill, and no table of it
  gives the tap drill: the row records what it builds.
- pipe: the polyline sketched, each inner corner rounded by `sketch.fillet` at the bend
  radius (MitCad's way to bend a pipe: its reference says a bend of a radius at a corner
  is a fillet at that corner of the path's sketch), then Pipe (circular, `thickness` the
  wall) along the chain.
- frame, mold_split, lattice, and the measures draft_angle, undercut and cut_length:
  unsupported (NO_COMMAND and NO_ASK say why).
- Measures: the `properties` query at density 1 (its inertia is in kg mm^2 about the
  centre of mass, its products of inertia negated; both converted, and divided by the
  mass over the volume); `interference` with no smallest volume left out; and
  `minimum_distance` between the two bodies for the clearance (the two the measure
  names, where it names them). face_area: the `measure` query of each picked face;
  volume_at: the body the `measure` query puts the point inside, then the `properties`
  query of that body; min_thickness: `thickness_analysis` (its defaults) `thinnest`;
  curvature: 1 over `min_radius_analysis` `smallest` of the picked face; short_edges:
  `check_geometry` with `small` at the length, its `small_edge` count; compare: body b
  written to a STEP file (`model_export`, a change of format only) and `mitcad-cli
  compare-step` of body a against it (the MCP server does not answer `compare_step`),
  `volume_only_mitcad` and `volume_only_step`.
- `valid` is MitCad's own check (`check_geometry`, the kernel's checker, without the
  slow face-crossing test) and every body a solid. A body that is built and that the
  check then cannot read is `built` and not valid; one that the `properties` query cannot
  measure (an error, or no finite volume) is `unmeasured`, its bodies counted, and no
  asked measure is tried.
- Each MitCad process may use `--memory` MiB (default 8192): MitCad stops a command that
  would pass 85 % of it, with an error that says so, and the item is refused.

A version that lacks a feature type, a value or a field the adapter uses answers that it
does not know it: that item is `unsupported` for that version, not refused. Fields that only
shorten an answer (`hints`, `timeline`) or that a query can do without (`density`, whose
units the conversion cancels; `intersections`; `min_volume`; `geometry`) are left out
where a version does not know them.
"""
import argparse
import json
import math
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import _run  # noqa: E402

AXES = {"+x": [1.0, 0.0, 0.0], "+y": [0.0, 1.0, 0.0], "+z": [0.0, 0.0, 1.0]}
PROBE = 0.0001          # half the side of the cube a pick is measured against
NO_COMMAND = {"vertex_chamfer": "MitCad has no feature that cuts a corner off by three distances",
              "frame": "MitCad's frame members (BUILD's build_place along lines) are profiles placed from a parts "
                       "library, none of which ships with mitcad-cli; it makes no member of a section drawn in the "
                       "design",
              "mold_split": "MitCad has no core and cavity (mold split) command; its draft analysis only classes "
                            "faces by their draft",
              "lattice": "MitCad has no strut lattice command (its cell_grid cuts a grid of 2D cells through a "
                         "sketch region)"}
# measures MitCad has no query for
NO_ASK = {"draft_angle": "MitCad's draft analysis classes a body's triangles by a threshold angle and reports "
                         "areas; no query gives a face's draft angle",
          "undercut": "MitCad's draft analysis does not look for undercuts (its reference says so) and no query "
                      "counts undercut faces",
          "cut_length": "MitCad's cut list (build_cut_list) is of the library members BUILD places; the adapter "
                        "makes no frame"}
# what a version says about a type, a value, a field, a command or a query it does not know
UNKNOWN = ("unknown variant `", "unknown field `", "unknown command ", "unknown query ", "unknown argument ")


class Unsupported(Exception):
    pass


class Refused(Exception):
    pass


class Died(Exception):
    pass


class Late(Exception):
    pass


class MCPError(Exception):
    pass


def F(v):
    return float(v)


def V(v):
    return [float(x) for x in v]


def _axis(a):
    return list(AXES[a]) if isinstance(a, str) else V(a)


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _frame(pl):
    """A sketch plane's origin, x, y and normal: y is normal x x."""
    o, x, n = V(pl["point"]), V(pl["x"]), V(pl["normal"])
    return o, x, _cross(n, x), n


def _perp(n):
    """A unit vector square to n."""
    a = [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0]
    d = sum(p * q for p, q in zip(a, n)) / sum(q * q for q in n)
    v = [a[i] - d * n[i] for i in range(3)]
    s = math.sqrt(sum(c * c for c in v))
    return [c / s for c in v]


def _fixed_plane(origin, normal, x_axis=None):
    n = list(normal)
    return {"origin": list(origin), "normal": n, "x_axis": list(x_axis) if x_axis else _perp(n)}


# ------------------------------------------------------------------ the MCP server, one per item
class Server:
    """`mitcad-cli mcp`: newline-delimited JSON-RPC 2.0 over stdin and stdout."""

    def __init__(self, cli, workspace, errfile, memory_mb=None):
        args = [cli, "mcp", "--workspace", os.path.abspath(workspace)]
        if memory_mb:
            args += ["--memory-limit", str(memory_mb)]
        self.err = open(errfile, "wb")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.err,
                                  cwd=os.path.abspath(workspace), creationflags=flags)
        self.q, self.n = queue.Queue(), 0
        threading.Thread(target=self._read, daemon=True).start()
        self.errfile = errfile

    def start(self, deadline):
        self.rpc("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                "clientInfo": {"name": "cadexact", "version": "1"}}, deadline)
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _read(self):
        for line in self.p.stdout:
            line = line.strip()
            if line:
                try:
                    self.q.put(json.loads(line))
                except ValueError:
                    pass
        self.q.put(None)

    def _send(self, obj):
        try:
            self.p.stdin.write((json.dumps(obj) + "\n").encode("utf-8"))
            self.p.stdin.flush()
        except OSError:
            raise Died(self.died())

    def died(self):
        code = self.p.poll()
        tail = ""
        try:
            self.err.flush()
            with open(self.errfile, "rb") as f:
                tail = f.read()[-1500:].decode("utf-8", "replace").strip()
        except OSError:
            pass
        lines = [l for l in tail.splitlines() if l.strip()]
        return "the MitCad process ended (exit code %s)%s" % (code, (": " + " | ".join(lines[-4:]))[:600] if lines else "")

    def rpc(self, method, params, deadline):
        self.n += 1
        rid = self.n
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        while True:
            left = deadline - time.perf_counter()
            if left <= 0:
                raise Late()
            try:
                msg = self.q.get(timeout=left)
            except queue.Empty:
                raise Late()
            if msg is None:
                raise Died(self.died())
            if msg.get("id") == rid:
                if "error" in msg:
                    raise MCPError(msg["error"].get("message", json.dumps(msg["error"])))
                return msg["result"]

    def tool(self, name, deadline, **args):
        res = self.rpc("tools/call", {"name": name, "arguments": args}, deadline)
        sc = res.get("structuredContent")
        if sc is None:
            txt = "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")
            try:
                sc = json.loads(txt)
            except ValueError:
                sc = {"text": txt}
        if res.get("isError"):
            raise MCPError(_error_text(sc))
        return sc

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=20)
        except Exception:  # noqa: BLE001
            self.kill()
        self.err.close()

    def kill(self):
        try:
            self.p.kill()
            self.p.wait(timeout=20)
        except Exception:  # noqa: BLE001
            pass
        try:
            self.err.close()
        except Exception:  # noqa: BLE001
            pass


def _error_text(sc):
    """The program's own words for a refused command or a failed feature."""
    if not isinstance(sc, dict):
        return str(sc)[:600]
    for f in sc.get("failed_features") or []:
        if isinstance(f, dict) and f.get("error"):
            return str(f["error"])
    res = sc.get("result")
    if isinstance(res, dict) and res.get("error"):
        return str(res["error"])
    for key in ("error_detail", "error", "message", "text"):
        if sc.get(key):
            return str(sc[key])
    return json.dumps(sc)[:600]


def _unknown(msg):
    m = msg.lower()
    return any(u in m for u in UNKNOWN)


def _unknown_name(msg):
    """The field or argument a version says it does not know, if that is what it says."""
    m = msg.lower()
    for mark in ("unknown field `", "unknown argument arguments."):
        if mark in m:
            rest = msg[m.index(mark) + len(mark):]
            return rest.split("`")[0].split()[0].rstrip(".,;")
    return None


# ------------------------------------------------------------------ one document
class Doc:
    # arguments of model_command that only make its answer shorter: left out where a version
    # does not know them
    ARGS = {"timeline": "none", "hints": False}

    def __init__(self, srv, deadline, doc=None):
        self.srv, self.deadline = srv, deadline
        self.args = dict(self.ARGS)
        self.D = doc or self.srv.tool("document_create", deadline)["document"]

    def cmd(self, c):
        while True:
            try:
                r = self.srv.tool("model_command", self.deadline, document=self.D, command=c, **self.args)
                break
            except MCPError as e:
                msg = str(e)
                name = _unknown_name(msg)
                if name in self.args:
                    del self.args[name]
                    continue
                if _unknown(msg):
                    raise Unsupported("this version does not take it: " + msg)
                raise Refused(msg)
        res = r.get("result")
        failed = r.get("failed_features") or []
        err = res.get("error") if isinstance(res, dict) else None
        if failed or err:
            raise Refused(_error_text(r))
        return r

    def add(self, d):
        r = self.cmd({"cmd": "add_feature", "def": d})
        res = r.get("result")
        if isinstance(res, list):
            res = res[-1]
        self.defs = getattr(self, "defs", {})
        self.defs[res["uid"]] = d
        return res["uid"]

    def q(self, query, optional=()):
        """A query's result; fields in `optional` are left out where the version does not know them."""
        while True:
            try:
                return self.srv.tool("model_query", self.deadline, document=self.D, query=query)["result"]
            except MCPError as e:
                msg = str(e)
                name = _unknown_name(msg)
                if name in optional and name in query:
                    query = {k: v for k, v in query.items() if k != name}
                    continue
                if _unknown(msg):
                    raise Unsupported("this version does not take it: " + msg)
                raise Refused("the %s query: %s" % (query.get("query"), msg))

    def bodies(self):
        return self.q({"query": "bodies", "properties": True})

    def uids(self):
        return [b["uid"] for b in self.q({"query": "bodies"})]

    def new_body(self, uid):
        """The body a new-body feature made."""
        mine = [u for u in self.uids() if u.split(".")[0] == uid]
        if not mine:
            raise Refused("%s made no body" % uid)
        return uid + ".b0" if uid + ".b0" in mine else mine[0]

    # ---- picks by a point on the edge or face
    def _probe_def(self, p):
        h = PROBE
        return {"type": "box", "plane": {"origin": [p[0], p[1], p[2] - h], "normal": [0, 0, 1], "x_axis": [1, 0, 0]},
                "corner": [-h, -h], "length": 2 * h, "width": 2 * h, "height": 2 * h, "operation": "new_body"}

    def _distances(self, kind, body, cands):
        """[(distance, item)] for each (point, items) in cands, measured against a cube at the point."""
        cmds = [{"cmd": "add_feature", "def": self._probe_def(p)} for p, _ in cands]
        r = self.cmd(cmds)
        rows = r.get("results") if isinstance(r.get("results"), list) else [r.get("result")]
        probes = []
        for row in rows:
            if isinstance(row, dict) and "uid" not in row and isinstance(row.get("result"), dict):
                row = row["result"]
            probes.append(row["uid"] + ".b0")
        if len(probes) != len(cands):
            self.cmd({"cmd": "undo"})
            raise Refused("the picks' probes were not all made")
        out = []
        try:
            for (p, items), probe in zip(cands, probes):
                got = []
                for it in items:
                    sel = {"body": body, "edge": it["name"]} if kind == "edge" else {"body": body, "face": it["names"][0]}
                    m = self.q({"query": "measure", "a": sel, "b": {"body": probe}})
                    got.append((m["between"]["distance"], it))
                out.append(got)
        finally:
            self.cmd({"cmd": "undo"})
        return out

    def picks(self, kind, body, picks):
        """The names of the edges or faces the points pick: for each point the nearest one
        within a quarter of its margin, and for an edge also any other no more than PROBE
        farther from the cube (the pieces of an edge split at the point). Not every edge
        within the margin: a margin can be wider than the gap to a neighbouring edge, and
        a program that picks the nearest entity is what the margin is written for."""
        items = self.q({"query": kind + "s", "body": body, "geometry": True}, optional=("geometry",))
        boxed = all(it.get("bbox") for it in items)
        cands = []
        for pk in picks:
            p, tol = V(pk["point"]), max(1e-9, F(pk["margin"]) / 4)
            grow = tol + 1e-9 * max(1.0, max(abs(c) for c in p))
            near = [it for it in items if not boxed or
                    all(it["bbox"]["min"][k] - grow <= p[k] <= it["bbox"]["max"][k] + grow for k in range(3))]
            cands.append((p, near))
        if not all(near for _, near in cands):
            p = [p for p, near in cands if not near][0]
            raise Refused("no %s at the picked point %r" % (kind, p))
        names = []
        for (p, _), (pk, got) in zip(cands, zip(picks, self._distances(kind, body, cands))):
            tol = max(1e-9, F(pk["margin"]) / 4)
            hit = sorted([g for g in got if g[0] <= tol], key=lambda g: g[0])
            if not hit:
                raise Refused("no %s at the picked point %r" % (kind, p))
            if kind == "edge":
                chosen = [it["name"] for d, it in hit if d <= hit[0][0] + PROBE]
            else:
                chosen = [hit[0][1]["names"][0]]
            for n in chosen:
                if n not in names:
                    names.append(n)
        return names


# ------------------------------------------------------------------ the steps
def _ref(st, names):
    return names[st["body"]]


def _operation(st, names, d):
    if st["mode"] == "new":
        d["operation"] = "new_body"
    else:
        d["operation"] = st["mode"]
        d["participants"] = [names[st["target"]]]
    return d


def _sketch(doc, pl, prof):
    """A sketch of one profile on the recipe's plane; returns (sketch uid, region)."""
    o, x, y, _ = _frame(pl)
    return _sketch_frame(doc, o, x, y, prof)


def _sketch_frame(doc, o, x, y, prof, curves=None):
    """A sketch of one profile whose (u, v) are the point o + u x + v y; the ids of its
    curves are added to `curves` when given."""
    ents, n = [], [0]

    def nid(c):
        n[0] += 1
        return "%s%d" % (c, n[0])

    def point(u, v):
        i = nid("p")
        ents.append({"id": i, "type": "point", "at": [u, v]})
        return i

    kind = prof["kind"]
    sides = []
    if kind in ("polygon", "constrained"):
        pts = [point(F(u), F(v)) for u, v in prof["points"]]
        for k in range(len(pts)):
            sides.append(nid("c"))
            ents.append({"id": sides[-1], "type": "line", "start": pts[k], "end": pts[(k + 1) % len(pts)]})
    elif kind == "circle":
        c = point(F(prof["center"][0]), F(prof["center"][1]))
        ents.append({"id": nid("c"), "type": "circle", "center": c, "radius": F(prof["r"])})
    elif kind == "halfdisc":
        cu, cv, r = F(prof["center"][0]), F(prof["center"][1]), F(prof["r"])
        c, a, b = point(cu, cv), point(cu, cv - r), point(cu, cv + r)
        ents.append({"id": nid("c"), "type": "arc", "center": c, "start": a, "end": b})
        ents.append({"id": nid("c"), "type": "line", "start": b, "end": a})
    elif kind == "offset":
        # the polygon as construction lines (not in profiles), offset below by MitCad's own
        # sketch.offset of their closed chain
        poly = prof["of"]
        if poly["kind"] != "polygon":
            raise Unsupported("an offset of a %s profile" % poly["kind"])
        if curves is not None:
            raise Unsupported("an offset profile as a path (the adapter does not list the curves the offset makes)")
        uv = [(F(u), F(v)) for u, v in poly["points"]]
        pts = [point(u, v) for u, v in uv]
        for k in range(len(pts)):
            sides.append(nid("c"))
            ents.append({"id": sides[-1], "type": "line", "start": pts[k], "end": pts[(k + 1) % len(pts)],
                         "construction": True})
    else:
        raise Unsupported("a %s profile" % kind)
    uid = doc.add({"type": "sketch", "plane": "xy", "frame": {"origin": o, "x_axis": x, "y_axis": y},
                   "entities": ents})
    if kind == "constrained":
        # each constraint with the sketch's own commands, as a user adds them: the rough
        # polygon is solved after each, and one that conflicts is refused
        for c in prof["constraints"]:
            if c["type"] == "length":
                doc.cmd({"cmd": "sketch.add_dimension", "sketch": uid, "dimension": {"type": "length", "line": sides[c["line"]]},
                         "value": "%r mm" % F(c["value"])})
            elif c["type"] in ("equal", "perpendicular", "parallel"):
                a, b = c["lines"]
                doc.cmd({"cmd": "sketch.add_constraint", "sketch": uid,
                         "constraint": {"type": c["type"], "a": sides[a], "b": sides[b]}})
            else:
                raise Unsupported("a sketch constraint of type %r" % c["type"])
    if kind == "offset":
        # sharp corners (each side moved along its normal, neighbours extended or trimmed to
        # meet: MitCad's default, given anyway); the distance's sign picks the side, positive
        # to the right of the chain's direction, which is outward for a counter-clockwise chain
        ccw = sum(uv[k][0] * uv[(k + 1) % len(uv)][1] - uv[(k + 1) % len(uv)][0] * uv[k][1]
                  for k in range(len(uv))) > 0
        doc.cmd({"cmd": "sketch.offset", "sketch": uid, "curves": sides, "corners": "sharp",
                 "distance": F(prof["d"]) * (1 if ccw else -1)})
    if curves is not None:
        curves.extend(e["id"] for e in ents if e["type"] != "point" and not e.get("construction"))
    regs = doc.q({"query": "profiles", "sketch": uid})
    if len(regs) != 1:
        raise Refused("the sketch of the profile has %d regions" % len(regs))
    return uid, regs[0]["region"]


def _extrude(doc, st, names):
    sk, reg = _sketch(doc, st["plane"], st["profile"])
    d1, d2 = F(st["d1"]), F(st["d2"])

    def side(d):
        s = {"type": "distance", "distance": d}
        if "taper" in st:
            s["taper"] = math.atan(F(st["taper"]))
        return s

    d = {"type": "extrude", "profiles": [{"sketch": sk, "region": reg}]}
    if d1 > 0 and d2 > 0:
        d["extent"] = {"type": "two_sides", "side1": side(d1), "side2": side(d2)}
    elif d2 > 0:
        d.update(extent=side(d2), flip=True)
    else:
        d["extent"] = side(d1)
    return doc.add(_operation(st, names, d))


def _revolve(doc, st, names):
    sk, reg = _sketch(doc, st["plane"], st["profile"])
    ax = {"origin": V(st["axis"]["point"]), "direction": V(st["axis"]["dir"])}
    ext = {"type": "full"} if F(st["angle"]) == 360 else {"type": "angle", "angle": math.radians(F(st["angle"]))}
    return doc.add(_operation(st, names, {"type": "revolve", "profiles": [{"sketch": sk, "region": reg}],
                                          "axis": ax, "extent": ext}))


def _sweep(doc, st, names):
    path, sec = st["path"], st["section"]
    o, x, y, _ = _frame(path["plane"])
    ents, nid, point = _ids()
    curves, tangent = _chain_entities(path, point, nid, ents)
    s0 = [F(path["start"][0]), F(path["start"][1])]
    pa = doc.add({"type": "sketch", "plane": "xy", "frame": {"origin": o, "x_axis": x, "y_axis": y}, "entities": ents})
    pref = {"sketch": pa, "curves": curves}
    if sec["kind"] in ("disc", "ring"):
        d = {"type": "pipe", "path": pref, "section": "circular", "size": 2 * F(sec["r"])}
        if sec["kind"] == "ring":
            d["thickness"] = F(sec["t"])
        return doc.add(_operation(st, names, d))
    if sec["kind"] != "rect":
        raise Unsupported("a sweep of a %s section" % sec["kind"])
    # a rectangle sketched on the plane through the start of the path, square to it:
    # w across the path in its plane, h along the plane's normal
    ln = math.hypot(*tangent)
    t = [tangent[0] / ln, tangent[1] / ln]
    across = [-t[1] * x[i] + t[0] * y[i] for i in range(3)]
    start = [o[i] + s0[0] * x[i] + s0[1] * y[i] for i in range(3)]
    w, h = F(sec["w"]) / 2, F(sec["h"]) / 2
    sk, reg = _sketch_frame(doc, start, across, list(_frame(path["plane"])[3]),
                            {"kind": "polygon", "points": [[-w, -h], [w, -h], [w, h], [-w, h]]})
    return doc.add(_operation(st, names, {"type": "sweep", "profiles": [{"sketch": sk, "region": reg}], "path": pref,
                                          "orientation": "perpendicular"}))


def _loft(doc, st, names):
    secs = []
    for sec in st["sections"]:
        if "apex" in sec:
            secs.append({"type": "point", "point": {"point": V(sec["apex"]["point"])}})
        else:
            sk, reg = _sketch(doc, sec["plane"], sec["profile"])
            secs.append({"type": "profile", "sketch": sk, "region": reg})
    return doc.add(_operation(st, names, {"type": "loft", "sections": secs, "ruled": True}))


def _primitive(doc, st, names):
    op = st["op"]
    if op == "box":
        s = V(st["size"])
        d = {"type": "box", "plane": _fixed_plane(V(st["min"]), [0, 0, 1], [1, 0, 0]), "corner": [0, 0],
             "length": s[0], "width": s[1], "height": s[2]}
    elif op == "cylinder":
        d = {"type": "cylinder", "plane": _fixed_plane(V(st["base"]), _axis(st["axis"])), "center": [0, 0],
             "diameter": 2 * F(st["r"]), "height": F(st["h"])}
    elif op == "cone":
        d = {"type": "cone", "plane": _fixed_plane(V(st["base"]), _axis(st["axis"])), "center": [0, 0],
             "radius": F(st["r0"]), "top_radius": F(st["r1"]), "height": F(st["h"])}
    elif op == "sphere":
        d = {"type": "sphere", "plane": _fixed_plane(V(st["center"]), [0, 0, 1], [1, 0, 0]), "center": [0, 0],
             "diameter": 2 * F(st["r"])}
    else:
        d = {"type": "torus", "plane": _fixed_plane(V(st["center"]), _axis(st["axis"])), "center": [0, 0],
             "diameter": 2 * F(st["R"]), "section_diameter": 2 * F(st["r"]), "position": "on_center"}
    for key, (p, _) in getattr(doc, "configured", {}).get(st["name"], {}).items():
        d[key] = p                      # a size a configuration table sets: the parameter's name
    return doc.add(_operation(st, names, d))


# A configuration table drives sizes through user parameters: each (step, field) a row sets
# becomes a parameter named after the step and MitCad's own field (a radius is set as the
# diameter MitCad takes), and the step is built with the parameter's name in place of its number.
CONFIG_FIELDS = {("box", "size"): (("length", 1), ("width", 1), ("height", 1)), ("cylinder", "r"): (("diameter", 2),),
                 ("cylinder", "h"): (("height", 1),)}


def configured(build):
    """{step name: {MitCad field: (parameter, first value)}} for the steps a
    `configurations` step's rows set."""
    ops = {st.get("name"): st for st in build if st.get("name")}
    out = {}
    for st in build:
        if st["op"] != "configurations":
            continue
        for row in st["rows"]:
            for step, fields in row["set"].items():
                src = ops.get(step)
                for f in fields:
                    keys = CONFIG_FIELDS.get((src and src["op"], f))
                    if keys is None:
                        raise Unsupported("a configuration of %r of a %s" % (f, src and src["op"]))
                    first = V(src[f]) if f == "size" else [F(src[f])]
                    for (key, k), v in zip(keys, first):
                        out.setdefault(step, {})[key] = ("%s_%s" % (step, key), k * v)
    return out


def _configurations(doc, st, names):
    """set_configurations with an option per parameter and a row per recipe row, then
    apply_configuration of each row named, in order."""
    conf = doc.configured
    ops = {}
    rows = []
    for row in st["rows"]:
        values = {}
        for step, fields in row["set"].items():
            for f, v in fields.items():
                vals = V(v) if isinstance(v, list) else [F(v)]
                keys = {"size": (("length", 1), ("width", 1), ("height", 1)), "r": (("diameter", 2),),
                        "h": (("height", 1),)}[f]
                values.update({conf[step][key][0]: "%r mm" % (k * x) for (key, k), x in zip(keys, vals)})
        rows.append({"name": row["name"], "values": values})
    opts = [p for fields in conf.values() for p, _ in fields.values()]
    doc.cmd({"cmd": "set_configurations", "configurations": {"options": opts, "rows": rows}})
    for name in st["activate"]:
        doc.cmd({"cmd": "apply_configuration", "name": name})


def _helix(doc, st, names):
    """MitCad's Helix: the profile sketched in the recipe's plane (which holds the axis)
    turns about the axis while it moves along it, `revolutions` turns rising `pitch` each,
    right-handed about the direction of travel. Every section of the result in a plane
    through the axis is the profile turned there (a screw motion), and where the turns
    overlap the tool is their union (its reference says both). Any profile is taken; the
    Coil, which takes only a circle, a square or an equilateral triangle and refuses
    turns that overlap, is not used."""
    sk, reg = _sketch(doc, st["plane"], st["profile"])
    d = {"type": "helix", "profiles": [{"sketch": sk, "region": reg}],
         "axis": {"origin": V(st["axis"]["point"]), "direction": V(st["axis"]["dir"])},
         "pitch": F(st["pitch"]), "revolutions": F(st["turns"]), "left_handed": False, "flip": False}
    return doc.add(_operation(st, names, d))


def _hole(doc, st, names, extra=None):
    at, dr = V(st["at"]["point"]), V(st["dir"])
    s = math.sqrt(sum(c * c for c in dr))
    up = [-c / s for c in dr]
    d = {"type": "hole", "placement": {"type": "plane", "plane": _fixed_plane(at, up), "points": [at]},
         "diameter": F(st["d"]), "participants": [names[st["body"]]]}
    if extra:
        d.update(extra)
    if st["depth"] is None:
        d["extent"] = {"type": "through_all"}
    else:
        d["extent"] = {"type": "distance", "depth": F(st["depth"])}
        if st.get("tip") == "cone":
            d["tip_angle"] = math.pi / 2
        else:
            d["flat"] = True
    if st["kind"] == "counterbore":
        d["kind"] = {"type": "counterbore", "diameter": F(st["cb_d"]), "depth": F(st["cb_depth"])}
    elif st["kind"] == "countersink":
        d["kind"] = {"type": "countersink", "diameter": F(st["cs_d"]), "angle": math.pi / 2}
    return doc.add(d)


def _std_hole(doc, st, names):
    """An ISO 273 clearance hole: the diameter the hole_sizes query gives for the size and
    fit, cut as a plain hole whose `clearance` names where it came from (the Hole panel's
    way). An ISO 2306 hole: MitCad's own tapped hole for the size's ISO metric coarse
    thread (the first designation the thread_sizes query lists for the size, its default
    internal class), the thread cosmetic. MitCad bores a tapped hole at the thread's basic
    minor diameter D1, not at the ISO 2306 tap drill (its reference says so): what it
    builds is recorded."""
    if st["standard"] == "ISO 2306":
        return _tapped_hole(doc, st, names)
    if st["standard"] != "ISO 273":
        raise Unsupported("a hole of the standard %s" % st["standard"])
    fit = {"fine": "fine", "medium": "normal", "coarse": "coarse"}[st["fit"]]
    r = doc.q({"query": "hole_sizes", "size": st["size"]})
    rows = [s for s in r.get("sizes") or [] if s.get("size") == st["size"]]
    if len(rows) != 1 or not (rows[0].get("clearance") or {}).get(fit):
        raise Refused("the hole_sizes query gives no %s clearance hole for %s" % (fit, st["size"]))
    h = dict(st, kind="simple", d=rows[0]["clearance"][fit])
    return _hole(doc, h, names, {"clearance": {"size": st["size"], "fit": fit}})


def _sheet_base(doc, st, names, feats):
    """MitCad's sheet metal: Sheet Rules of the recipe's thickness, inner bend radius and
    K-factor, the material on the sketch normal's side (`front`), and a base Face of the
    profile sketched on the recipe's plane: a new sheet-metal body. The rules require a
    bend relief and a corner relief, which the recipe does not give: those of the
    reference's example (a relief is cut only where a flange ends inside the sheet or two
    bends meet at a corner)."""
    rules = doc.add({"type": "sheet_rules", "thickness": F(st["t"]), "bend_radius": F(st["R"]),
                     "allowance": {"type": "k_factor", "k": F(st["k"])}, "reference_side": "front",
                     "bend_relief": {"type": "round", "width": 1, "depth": 3},
                     "corner_relief": {"type": "rectangular", "width": 1, "depth": 3}})
    sk, reg = _sketch(doc, st["plane"], st["profile"])
    uid = doc.add({"type": "sheet_face", "rules": rules, "profiles": [{"sketch": sk, "region": reg}]})
    names[st["name"]] = doc.new_body(uid)
    feats[st["name"]] = uid


def _sheet_flange(doc, st, names):
    """MitCad's Flange on the boundary the picked edge stands for: the `sheet_reference`
    query of the edge (at the picked point) answers it in the Flange's own form. Position
    `inside` (the stationary tangent at minus the outer setback: the outer virtual sharp
    on the edge), length mode `outer` (the straight length is the entered length less
    (r + t) tan(a/2): measured from the outer virtual sharp), the angle 2 atan(tan_half),
    positive: towards the side the base Face's material lies on."""
    b = _ref(st, names)
    edge = doc.picks("edge", b, [st["edge"]])
    if len(edge) != 1:
        raise Refused("%d edges at the flange's pick" % len(edge))
    r = doc.q({"query": "sheet_reference", "body": b, "edge": edge[0], "at": V(st["edge"]["point"])})
    if not r.get("boundary"):
        raise Refused("the picked edge is no panel's boundary: %s" % json.dumps(r)[:300])
    doc.add({"type": "sheet_flange", "body": b, "boundary": r["boundary"], "angle": 2 * math.atan(F(st["tan_half"])),
             "length": {"mode": "outer", "value": F(st["H"])}, "position": "inside"})


def _fillet_variable(doc, st, names):
    """MitCad's variable Fillet of the picked edge from `r0` at its start vertex to `r1`
    at the other end, law `natural` (the natural cubic spline of the radii by arc length,
    straight from the start to the end radius where there are no mid radii: the recipe's
    linear radius; the default `level` law is level at both ends). MitCad names a vertex
    by the faces that meet there, V{a|b|f}: of the picked edge E{a|b} with each other face
    f of the body, the names the `measure` query finds are the edge's ends, and the start
    vertex is the one at the recipe's point."""
    b = _ref(st, names)
    edge = doc.picks("edge", b, [st["edge"]])
    pair = edge[0][2:-1].split("|") if len(edge) == 1 and edge[0][:2] == "E{" and edge[0][-1:] == "}" else []
    if len(pair) != 2:
        raise Refused("the picked edge %r is not named by two faces" % edge)
    p, ends = V(st["start"]["point"]), []
    for f in doc.q({"query": "faces", "body": b}):
        if f["names"][0] in pair:
            continue
        v = "V{%s|%s|%s}" % (pair[0], pair[1], f["names"][0])
        try:
            at = doc.q({"query": "measure", "a": {"body": b, "vertex": v}})["a"]["point"]
        except Refused:
            continue
        ends.append((math.sqrt(sum((at[k] - p[k]) ** 2 for k in range(3))), v))
    ends.sort()
    if not ends or ends[0][0] > PROBE:
        raise Refused("no vertex of the picked edge at the start point %r" % (p,))
    doc.add({"type": "fillet", "body": b, "sets": [{"edges": edge, "tangent_chain": False, "size": {
        "type": "variable", "start": F(st["r0"]), "end": F(st["r1"]), "start_vertex": ends[0][1], "law": "natural"}}]})


def _tapped_hole(doc, st, names):
    size = st["size"].strip()
    num = size[1:] if size[:1] in ("M", "m") else size
    r = doc.q({"query": "thread_sizes", "standard": "iso_metric"})
    std = [s for s in r.get("standards") or [] if s.get("standard") == "iso_metric"]
    rows = [z for s in std for z in s.get("sizes") or [] if z.get("size") == num]
    if len(rows) != 1 or not rows[0].get("designations"):
        raise Refused("the thread_sizes query lists no ISO metric thread of size %s" % size)
    thread = {"standard": "iso_metric", "designation": rows[0]["designations"][0], "modeled": False}
    if std[0].get("default_class_internal"):
        thread["class"] = std[0]["default_class_internal"]
    # the bore the hole_sizes query gives for the thread (a hole with a thread ignores `diameter`)
    r = doc.q({"query": "hole_sizes", "size": size,
               "thread": {"standard": "iso_metric", "size": num, "designation": thread["designation"]}})
    if not r.get("thread_bore"):
        raise Refused("the hole_sizes query gives no bore for the thread %s" % thread["designation"])
    return _hole(doc, dict(st, kind="simple", d=r["thread_bore"]), names, {"thread": thread})


def _pipe(doc, st, names):
    """MitCad's Pipe along the polyline sketched, each inner corner rounded by its own
    sketch.fillet at the bend radius (the lines keep their ids; `chain` follows them and
    the arcs from the first)."""
    sec = st["section"]
    if sec["kind"] not in ("disc", "ring"):
        raise Unsupported("a pipe of a %s section" % sec["kind"])
    o, x, y, _ = _frame(st["plane"])
    ents, nid, point = _ids()
    pts = [point(F(u), F(v)) for u, v in st["points"]]
    curves = []
    for k in range(len(pts) - 1):
        curves.append(nid("c"))
        ents.append({"id": curves[-1], "type": "line", "start": pts[k], "end": pts[k + 1]})
    sk = doc.add({"type": "sketch", "plane": "xy", "frame": {"origin": o, "x_axis": x, "y_axis": y}, "entities": ents})
    if len(pts) > 2:
        doc.cmd({"cmd": "sketch.fillet", "sketch": sk, "points": pts[1:-1], "radius": F(st["bend_radius"])})
    d = {"type": "pipe", "path": {"sketch": sk, "curves": [curves[0]], "chain": True}, "section": "circular",
         "size": 2 * F(sec["r"])}
    if sec["kind"] == "ring":
        d["thickness"] = F(sec["t"])
    return doc.add(_operation(st, names, d))


def _subdiv(doc, st, names):
    """MitCad's Form of the cage, every edge creased without a sharpness (sharp for good)."""
    if st.get("crease") != "all":
        raise Unsupported("a cage creased at some edges only")
    edges = []
    for f in st["faces"]:
        for k in range(len(f)):
            e = sorted((f[k] + 1, f[(k + 1) % len(f)] + 1))
            if e not in edges:
                edges.append(e)
    cage = {"vertices": [{"id": k + 1, "at": V(v)} for k, v in enumerate(st["vertices"])],
            "faces": [{"id": k + 1, "vertices": [i + 1 for i in f]} for k, f in enumerate(st["faces"])],
            "creases": [{"edge": e} for e in edges]}
    return doc.add(_operation(st, names, {"type": "form", "cage": cage}))


def _mesh_solid(doc, st, names):
    """The triangles as an ASCII STL file (a change of format only), read into the design
    by mitcad-cli import --open (the design saved, closed and opened again around it), then
    MitCad's Convert Mesh to a faceted solid at its panel's first values."""
    if st["mode"] != "new":
        raise Unsupported("a mesh made a solid in another body (MitCad's faceted Convert Mesh makes a new body)")
    verts = [V(v) for v in st["vertices"]]
    stl = os.path.join(doc.ws, "mesh.stl")
    with open(stl, "w", encoding="ascii", newline="\n") as f:
        f.write("solid mesh\n")
        for t in st["triangles"]:
            p = [verts[i] for i in t]
            n = _cross([p[1][k] - p[0][k] for k in range(3)], [p[2][k] - p[0][k] for k in range(3)])
            s = math.sqrt(sum(c * c for c in n)) or 1.0
            f.write("facet normal %r %r %r\n outer loop\n" % tuple(c / s for c in n))
            for q in p:
                f.write("  vertex %r %r %r\n" % tuple(q))
            f.write(" endloop\nendfacet\n")
        f.write("endsolid mesh\n")
    before = set(doc.uids())
    try:
        doc.srv.tool("document_save", doc.deadline, document=doc.D, path="saved.mitcad", overwrite=True)
        doc.srv.tool("document_close", doc.deadline, document=doc.D, discard=True)
    except MCPError as e:
        raise Refused("the design was not saved for the mesh import: %s" % e)
    left = doc.deadline - time.perf_counter()
    if left <= 0:
        raise Late()
    out = os.path.join(doc.ws, "meshed.mitcad")
    try:
        p = subprocess.run([doc.cli, "import", stl, "--open", os.path.join(doc.ws, "saved.mitcad"), "--save", out],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=left,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise Late()
    if p.returncode != 0 or not os.path.exists(out):
        text = (p.stderr + p.stdout).strip()
        lines = [l for l in text.splitlines() if "error" in l.lower()] or text.splitlines() or ["exit %d" % p.returncode]
        raise Refused("the STL file was not imported: " + lines[0].strip()[:400])
    try:
        doc.D = doc.srv.tool("document_open", doc.deadline, path="meshed.mitcad")["document"]
    except MCPError as e:
        raise Refused("the design with the mesh did not open: %s" % e)
    mesh = [u for u in doc.uids() if u not in before]
    if len(mesh) != 1:
        raise Refused("the STL file came in as %d bodies" % len(mesh))
    return doc.add({"type": "mesh_convert", "body": mesh[0], "mode": "faceted", "tolerance": 0.01, "angle": "0.5 deg"})


def _mate(doc, st, names):
    """The parts made components (each renamed after its recipe name), the fixed ones
    grounded, and the rules one constraint set between the faces picked where the parts
    start."""
    picks = [(doc.picks("face", names[r["a"]["body"]], [r["a"]["face"]])[0],
              doc.picks("face", names[r["b"]["body"]], [r["b"]["face"]])[0]) for r in st["rules"]]
    parts = []
    for n in list(st["fixed"]) + [x for r in st["rules"] for x in (r["a"]["body"], r["b"]["body"])]:
        if n not in parts:
            parts.append(n)
    for n in parts:
        doc.cmd({"cmd": "rename_body", "uid": names[n], "name": n})
    doc.cmd({"cmd": "components_from_bodies", "bodies": [names[n] for n in parts]})
    for n in st["fixed"]:
        doc.cmd({"cmd": "ground_occurrence", "occurrence": n + ":1"})
    rows = []
    for r, (fa, fb) in zip(st["rules"], picks):
        t = r["type"]
        if t == "coincident":
            row = {"type": "align", "offset": 0}
        elif t == "flush":
            row = {"type": "align", "flip": True, "offset": F(r["offset"])}
        elif t == "concentric":
            row = {"type": "align"}
        elif t == "angle":
            row = {"type": "angle", "angle": math.atan2(abs(F(r["sin"])), F(r["cos"]))}
        else:
            raise Unsupported("a mate of type %r" % t)
        # MitCad's a is the recipe's b
        row["a"] = {"occurrence": r["b"]["body"] + ":1", "geometry": {"body": names[r["b"]["body"]], "face": fb}}
        row["b"] = {"occurrence": r["a"]["body"] + ":1", "geometry": {"body": names[r["a"]["body"]], "face": fa}}
        rows.append(row)
    res = doc.cmd({"cmd": "add_constraint_set", "rows": rows}).get("result")
    if isinstance(res, dict) and res.get("solved") is False:
        raise Refused("MitCad did not solve the constraints (%s)" % (res.get("state") or res.get("error")))

# ------------------------------------------------------------------ sheets
SHEET_OPS = ("sheet_extrude", "sheet_revolve", "sheet_loft", "sheet_sweep", "sheet_patch", "sheet_offset")
STITCH_TOL = 1e-5           # mm: sheets whose edges are this close are joined (README)


def _chain_entities(chain, point, nid, ents):
    """An open chain of lines and arcs as sketch entities: (curve ids, tangent at the start)."""
    s0 = [F(chain["start"][0]), F(chain["start"][1])]
    first = point(*s0)
    cur, at, curves, tangent = first, s0, [], None
    for j, seg in enumerate(chain["segments"]):
        to = [F(seg["to"][0]), F(seg["to"][1])]
        nxt = first if (j > 0 and to == s0) else point(*to)
        cid = nid("c")
        if seg["kind"] == "line":
            ents.append({"id": cid, "type": "line", "start": cur, "end": nxt})
            t = [to[0] - at[0], to[1] - at[1]]
        else:
            cc = [F(seg["center"][0]), F(seg["center"][1])]
            c = point(*cc)
            if seg["turn"] == "left":
                ents.append({"id": cid, "type": "arc", "center": c, "start": cur, "end": nxt})
                t = [cc[1] - at[1], at[0] - cc[0]]
            else:
                # a sketch arc runs counter-clockwise: the same arc from its far end
                ents.append({"id": cid, "type": "arc", "center": c, "start": nxt, "end": cur})
                t = [at[1] - cc[1], cc[0] - at[0]]
        tangent = tangent or t
        curves.append(cid)
        cur, at = nxt, to
    return curves, tangent


def _ids():
    ents, n = [], [0]

    def nid(c):
        n[0] += 1
        return "%s%d" % (c, n[0])

    def point(u, v):
        i = nid("p")
        ents.append({"id": i, "type": "point", "at": [u, v]})
        return i
    return ents, nid, point


def _curve_sketch(doc, pl, curve):
    """A sketch of a sheet's curve: (sketch uid, its curve ids, the region or None for an open chain)."""
    o, x, y, _ = _frame(pl)
    if curve.get("kind") == "path":
        ents, nid, point = _ids()
        curves, _ = _chain_entities(curve, point, nid, ents)
        uid = doc.add({"type": "sketch", "plane": "xy", "frame": {"origin": o, "x_axis": x, "y_axis": y},
                       "entities": ents})
        return uid, curves, None
    curves = []
    uid, reg = _sketch_frame(doc, o, x, y, curve, curves)
    return uid, curves, reg


def _sheet_walls(doc, st, names, d, pl, curve):
    """A surface extrusion or revolution of the curve: a closed profile by its region, an
    open chain by its curves."""
    sk, curves, reg = _curve_sketch(doc, pl, curve)
    if reg is not None:
        d["profiles"] = [{"sketch": sk, "region": reg}]
    else:
        d["curves"] = {"sketch": sk, "curves": curves}
    d.update(surface=True, operation="new_body")
    uid = doc.add(d)
    names[st["name"]] = doc.new_body(uid)
    return uid


def _sheet_extrude(doc, st, names):
    d1, d2 = F(st["d1"]), F(st["d2"])
    d = {"type": "extrude"}
    if d1 > 0 and d2 > 0:
        d["extent"] = {"type": "two_sides", "side1": {"type": "distance", "distance": d1},
                       "side2": {"type": "distance", "distance": d2}}
    elif d2 > 0:
        d.update(extent={"type": "distance", "distance": d2}, flip=True)
    else:
        d["extent"] = {"type": "distance", "distance": d1}
    return _sheet_walls(doc, st, names, d, st["plane"], st["curve"])


def _sheet_revolve(doc, st, names):
    ax = {"origin": V(st["axis"]["point"]), "direction": V(st["axis"]["dir"])}
    ext = {"type": "full"} if F(st["angle"]) == 360 else {"type": "angle", "angle": math.radians(F(st["angle"]))}
    return _sheet_walls(doc, st, names, {"type": "revolve", "axis": ax, "extent": ext}, st["plane"], st["curve"])


def _sheet_loft(doc, st, names):
    secs = []
    for sec in st["sections"]:
        if "apex" in sec:
            raise Unsupported("a surface loft takes chains of curves only, not a point")
        sk, curves, _ = _curve_sketch(doc, sec["plane"], sec["curve"])
        secs.append({"type": "curves", "sketch": sk, "curves": curves})
    uid = doc.add({"type": "loft", "surface": True, "operation": "new_body", "ruled": True, "sections": secs})
    names[st["name"]] = doc.new_body(uid)
    return uid


def _sheet_sweep(doc, st, names):
    route, sec = st["path"], st["section"]
    o, x, y, n = _frame(route["plane"])
    ents, nid, point = _ids()
    curves, tangent = _chain_entities(route, point, nid, ents)
    pa = doc.add({"type": "sketch", "plane": "xy", "frame": {"origin": o, "x_axis": x, "y_axis": y}, "entities": ents})
    # the section sketched on the plane through the start of the path, square to it:
    # u across the path in its plane, v along the plane's normal
    ln = math.hypot(*tangent)
    t = [tangent[0] / ln, tangent[1] / ln]
    across = [-t[1] * x[i] + t[0] * y[i] for i in range(3)]
    s0 = [F(route["start"][0]), F(route["start"][1])]
    start = [o[i] + s0[0] * x[i] + s0[1] * y[i] for i in range(3)]
    sents, snid, spoint = _ids()
    if sec["kind"] == "circle":
        c = spoint(0.0, 0.0)
        sents.append({"id": snid("c"), "type": "circle", "center": c, "radius": F(sec["r"])})
    elif sec["kind"] == "segment":
        h = F(sec["h"]) / 2
        a, b = spoint(0.0, -h), spoint(0.0, h)
        sents.append({"id": snid("c"), "type": "line", "start": a, "end": b})
    else:
        raise Unsupported("a sheet swept from a %s section" % sec["kind"])
    sk = doc.add({"type": "sketch", "plane": "xy", "frame": {"origin": start, "x_axis": across, "y_axis": list(n)},
                  "entities": sents})
    scurves = [e["id"] for e in sents if e["type"] != "point"]
    uid = doc.add({"type": "sweep", "surface": True, "operation": "new_body", "curves": {"sketch": sk, "curves": scurves},
                   "path": {"sketch": pa, "curves": curves}, "orientation": "perpendicular"})
    names[st["name"]] = doc.new_body(uid)
    return uid


def _sheet_patch(doc, st, names):
    sk, reg = _sketch(doc, st["plane"], st["profile"])
    uid = doc.add({"type": "patch", "profiles": [{"sketch": sk, "region": reg}]})
    names[st["name"]] = doc.new_body(uid)
    return uid


def _on_pick(p):
    """A pick of the face a side's point lies on: the point is exactly on it."""
    return {"point": p, "margin": max(1e-3, 1e-6 * max(abs(F(c)) for c in p)) * 4}


def _side(doc, b, side):
    """+1 when the direction points the way the face's normal does at the point (the
    normal MitCad's thicken and offset go along), asked of MitCad: a construction axis
    normal to the face at the point, whose direction the datum query gives."""
    face = doc.picks("face", b, [_on_pick(side["point"])])[0]
    ax = doc.add({"type": "construction_axis", "definition": {
        "type": "normal_to_face_at_point", "face": {"body": b, "face": face}, "point": {"point": V(side["point"])}}})
    try:
        n = doc.q({"query": "datum", "uid": ax})["direction"]
    finally:
        doc.cmd({"cmd": "undo"})
    return 1 if sum(a * c for a, c in zip(n, V(side["dir"]))) > 0 else -1


def _thicken(doc, st, names):
    b = _ref(st, names)
    d = {"type": "thicken", "bodies": [b], "operation": "new_body"}
    if st.get("both"):
        d.update(thickness=F(st["t"]), symmetric=True)
    else:
        d.update(thickness=_side(doc, b, st["toward"]) * F(st["t"]), symmetric=False)
    names[st["body"]] = doc.new_body(doc.add(d))


def _sheet_offset(doc, st, names):
    b = _ref(st, names)
    uid = doc.add({"type": "offset_surface", "body": b, "distance": _side(doc, b, st["toward"]) * F(st["d"])})
    names[st["name"]] = doc.new_body(uid)


def _sheet_trim(doc, st, names):
    b = _ref(st, names)
    for tl in st["tools"]:
        tb = names[tl["body"]]
        face = doc.picks("face", tb, [_on_pick(tl["point"])])[0]
        doc.add({"type": "trim_surface", "body": b, "tool": {"body": tb, "face": face}, "extend": True,
                 "keep": [V(st["keep"]["point"])]})


def _sheet_extend(doc, st, names):
    """The free edge at the point: an opening of the face beside it, the edge nearest the
    point. A face with more than one opening (a cylinder's wall) is tried at each index in
    turn until the edge at the point has moved."""
    b = _ref(st, names)
    pk = st["edge"]
    face = doc.picks("face", b, [pk])[0]
    for index in range(4):
        d = {"type": "extend_surface", "body": b, "distance": F(st["d"]), "mode": "natural",
             "openings": [{"opening": {"faces": [face], "index": index}, "at": [V(pk["point"])]}]}
        try:
            doc.add(d)
        except Refused as e:
            if "has no opening" in str(e) or "openings along the faces" in str(e):
                break
            raise
        try:
            doc.picks("edge", b, [{"point": pk["point"], "margin": st["d"]}])    # within d/4
        except Refused:
            return                      # no edge left at the point: that one was extended
        doc.cmd({"cmd": "undo"})
    raise Refused("no opening of the face has the picked edge")


def _stitch(doc, st, names):
    bodies = [names[n] for n in st["bodies"]]
    doc.add({"type": "stitch", "bodies": bodies, "tolerance": STITCH_TOL})
    names[st["name"]] = bodies[0]       # the first body becomes the sewn one


SHEET_STEPS = {"sheet_extrude": _sheet_extrude, "sheet_revolve": _sheet_revolve, "sheet_loft": _sheet_loft,
               "sheet_sweep": _sheet_sweep, "sheet_patch": _sheet_patch, "thicken": _thicken,
               "sheet_offset": _sheet_offset, "sheet_trim": _sheet_trim, "sheet_extend": _sheet_extend,
               "stitch": _stitch}


def step(doc, st, names, feats):
    if st["op"] == "edit":
        # edit_feature replaces the feature's definition by one of the same type and the
        # model rebuilds; the later features keep the names they were given (picks)
        uid = feats[st["step"]]
        d = json.loads(json.dumps(doc.defs[uid]))
        for k, v in st["set"].items():
            if k == "size" and d["type"] == "box":
                d["length"], d["width"], d["height"] = V(v)
            elif k == "r" and d["type"] == "cylinder":
                d["diameter"] = 2 * F(v)
            elif k == "h" and d["type"] in ("cylinder", "cone"):
                d["height"] = F(v)
            else:
                raise Unsupported("an edit of %r of a %s" % (k, d["type"]))
        doc.cmd({"cmd": "edit_feature", "uid": uid, "def": d})
        return
    """One recipe step as one MitCad feature (a sketched one also adds its sketch)."""
    op = st["op"]
    if op == "configurations":
        _configurations(doc, st, names)
        return
    if op in ("undo", "redo"):
        # MitCad's undo and redo, once per recipe step (each step here is one feature)
        for _ in range(int(st["count"])):
            doc.cmd({"cmd": op})
        return
    if op == "save_reopen":
        # saved in MitCad's own format, closed, and opened again; bodies keep their uids
        try:
            doc.srv.tool("document_save", doc.deadline, document=doc.D, path="saved.mitcad", overwrite=True)
            doc.srv.tool("document_close", doc.deadline, document=doc.D, discard=True)
            doc.D = doc.srv.tool("document_open", doc.deadline, path="saved.mitcad")["document"]
        except MCPError as e:
            raise Refused("the design was not saved and opened again: %s" % e)
        return
    if op in NO_COMMAND:
        raise Unsupported(NO_COMMAND[op])
    if op in SHEET_STEPS:
        SHEET_STEPS[op](doc, st, names)
        return
    if op in ("box", "cylinder", "cone", "sphere", "torus", "extrude", "revolve", "sweep", "loft", "helix_sweep",
              "pipe", "subdiv", "mesh_solid"):
        uid = {"extrude": _extrude, "revolve": _revolve, "sweep": _sweep, "loft": _loft,
               "helix_sweep": _helix, "pipe": _pipe, "subdiv": _subdiv,
               "mesh_solid": _mesh_solid}.get(op, _primitive)(doc, st, names)
        if st["mode"] == "new":
            names[st["name"]] = doc.new_body(uid)
        feats[st["name"]] = uid
        return
    if op == "hole":
        _hole(doc, st, names)
        return
    if op == "std_hole":
        _std_hole(doc, st, names)
        return
    if op == "sheet_base":
        _sheet_base(doc, st, names, feats)
        return
    if op == "sheet_flange":
        _sheet_flange(doc, st, names)
        return
    if op == "fillet_variable":
        _fillet_variable(doc, st, names)
        return
    if op == "mate":
        _mate(doc, st, names)
        return
    if op == "split_face":
        b = _ref(st, names)
        face = doc.picks("face", b, [st["face"]])
        sk, _ = _sketch(doc, st["plane"], st["profile"])
        doc.add({"type": "split_face", "body": b, "faces": face, "tool": {"sketch": sk}, "direction": V(st["dir"])})
        return
    if op == "link":
        # MitCad's Derive: a body that follows its source
        uid = doc.add({"type": "derive", "bodies": [names[st["source"]]]})
        names[st["name"]] = doc.new_body(uid)
        feats[st["name"]] = uid
        return
    if op == "combine":
        doc.add({"type": "combine", "target": names[st["target"]], "tools": [names[st["tool"]]],
                 "operation": st["mode"], "keep_tools": False})
        return
    if op == "fillet":
        b = _ref(st, names)
        edges = doc.picks("edge", b, st["edges"])
        doc.add({"type": "fillet", "body": b, "sets": [{"edges": edges, "size": {"type": "constant", "radius": F(st["r"])},
                                                        "tangent_chain": False}]})
        return
    if op == "chamfer":
        b = _ref(st, names)
        edges = doc.picks("edge", b, st["edges"])
        s = {"edges": edges, "tangent_chain": False}
        if F(st["d1"]) == F(st["d2"]):
            s["size"] = {"type": "equal_distance", "distance": F(st["d1"])}
        else:
            s["size"] = {"type": "two_distances", "distance1": F(st["d1"]), "distance2": F(st["d2"])}
            s["reference_face"] = doc.picks("face", b, [st["d1_face"]])[0]
        doc.add({"type": "chamfer", "body": b, "sets": [s]})
        return
    if op == "chamfer_angle":
        b = _ref(st, names)
        edges = doc.picks("edge", b, st["edges"])
        doc.add({"type": "chamfer", "body": b, "sets": [{
            "edges": edges, "tangent_chain": False, "reference_face": doc.picks("face", b, [st["d_face"]])[0],
            "size": {"type": "distance_angle", "distance": F(st["d"]), "angle": math.atan(F(st["tan"]))}}]})
        return
    if op == "full_round":
        # MitCad's full round takes the middle face's two edges: those whose names hold the
        # middle face and a side face
        b = _ref(st, names)
        mid = doc.picks("face", b, [st["middle"]])[0]
        sides = doc.picks("face", b, st["sides"])
        found = []
        for e in doc.q({"query": "edges", "body": b}):
            n = e["name"]
            if mid in n and any(sd in n for sd in sides):
                found.append(n)
        if len(found) != 2:
            raise Refused("%d edges between the middle face and the side faces" % len(found))
        doc.add({"type": "fillet", "body": b, "sets": [{"edges": found, "size": {"type": "full_round"},
                                                        "tangent_chain": False}]})
        return
    if op == "shell":
        b = _ref(st, names)
        faces = doc.picks("face", b, st["open"]) if st["open"] else []
        doc.add({"type": "shell", "body": b, "faces": faces, "inside": F(st["t"]), "outside": 0, "tangent_chain": False})
        return
    if op == "offset_face":
        b = _ref(st, names)
        doc.add({"type": "offset_face", "body": b, "faces": doc.picks("face", b, [st["face"]]), "distance": F(st["d"])})
        return
    if op == "draft":
        b = _ref(st, names)
        faces = doc.picks("face", b, st["faces"])
        nu = st["neutral"]
        doc.add({"type": "draft", "body": b, "faces": faces, "plane": _fixed_plane(V(nu["point"]), V(nu["normal"])),
                 "angle": math.atan(F(st["slope"])), "tangent_chain": False})
        return
    if op == "resize_hole":
        # a hole's wall offset by its radius (the faces query) less the new one
        b = _ref(st, names)
        f = doc.picks("face", b, [st["face"]])[0]
        rows = [x for x in doc.q({"query": "faces", "body": b, "geometry": True}) if f in x.get("names", [])]
        if not rows or rows[0].get("radius") is None:
            raise Refused("the picked face has no radius")
        doc.add({"type": "offset_face", "body": b, "faces": [f], "distance": rows[0]["radius"] - F(st["r"])})
        return
    if op == "delete_face":
        b = _ref(st, names)
        doc.add({"type": "delete_face", "body": b, "faces": doc.picks("face", b, st["faces"])})
        return
    if op == "move_face":
        b = _ref(st, names)
        by = V(st["by"])
        doc.add({"type": "move_face", "body": b, "faces": doc.picks("face", b, st["faces"]),
                 "transform": {"type": "translate_xyz", "x": by[0], "y": by[1], "z": by[2]}})
        return
    if op == "pattern_linear":
        f = {"type": "rectangular_pattern", "objects": {"type": "features", "features": [feats[st["feature"]]]},
             "direction1": {"axis": {"origin": [0, 0, 0], "direction": V(st["dir"])}, "quantity": int(st["count"]),
                            "distance": F(st["pitch"])}, "distance_type": "spacing"}
        if "dir2" in st:
            f["direction2"] = {"axis": {"origin": [0, 0, 0], "direction": V(st["dir2"])},
                               "quantity": int(st["count2"]), "distance": F(st["pitch2"])}
        doc.add(f)
        return
    if op == "pattern_circular":
        doc.add({"type": "circular_pattern", "objects": {"type": "features", "features": [feats[st["feature"]]]},
                 "axis": {"origin": V(st["axis"]["point"]), "direction": V(st["axis"]["dir"])},
                 "quantity": int(st["count"]), "angle": 2 * math.pi})
        return
    if op == "mirror":
        pl = st["plane"]
        doc.add({"type": "mirror", "objects": {"type": "bodies", "bodies": [_ref(st, names)]},
                 "plane": _fixed_plane(V(pl["point"]), V(pl["normal"])), "combine": bool(st["join"])})
        return
    if op == "split":
        pl = st["plane"]
        doc.add({"type": "split_body", "bodies": [_ref(st, names)], "tool": _fixed_plane(V(pl["point"]), V(pl["normal"]))})
        return
    if op == "scale":
        f = V(st["factors"])
        sc = {"type": "uniform", "factor": f[0]} if f[0] == f[1] == f[2] else \
            {"type": "non_uniform", "x": f[0], "y": f[1], "z": f[2]}
        doc.add({"type": "scale", "bodies": [names[b] for b in st["bodies"]], "point": {"point": V(st["about"]["point"])},
                 "scale": sc})
        return
    if op == "move":
        r, t = st["rotation"], V(st["translation"])
        doc.add({"type": "move", "bodies": doc.uids(), "copy": False,
                 "transform": {"type": "free", "matrix": [V(r[i]) + [t[i]] for i in range(3)]}})
        return
    raise Unsupported("no command for %r" % op)


# ------------------------------------------------------------------ what was built
def measure(doc, sheets=False, meshes=False):
    """The neutral measures of every body in the document. With sheets in the recipe, a
    surface body is a sheet: neither counted, measured nor checked. With a mesh in the
    recipe, likewise the mesh body a conversion leaves hidden."""
    bodies = doc.bodies()
    if sheets:
        bodies = [b for b in bodies if b.get("kind") != "sheet"]
    if meshes:
        bodies = [b for b in bodies if b.get("kind") != "mesh"]
    obs = {"bodies": sum(1 for b in bodies if b.get("kind") == "solid")}
    if not bodies:
        obs.update(volume=0.0, area=0.0, valid=True)
        return obs
    try:
        pq = {"query": "properties", "density": 1}
        if sheets or meshes:
            pq["bodies"] = [b["uid"] for b in bodies]
        props = doc.q(pq, optional=("density",))
    except Refused as e:
        # every step succeeded and the program then failed to measure what it built: the
        # status unmeasured (adapters/README.md), not a refusal
        obs.update(status="unmeasured", message=str(e)[:600])
        return obs
    tot = props.get("total") or {}
    vol = tot.get("volume")
    if not isinstance(vol, (int, float)) or isinstance(vol, bool) or not math.isfinite(vol):
        obs.update(status="unmeasured", message="the properties query gives the volume %r" % (vol,))
        return obs
    obs["volume"] = vol
    obs["area"] = tot.get("area")
    if tot.get("center_of_mass") is not None:
        obs["centroid"] = tot["center_of_mass"]
    if tot.get("bbox"):
        obs["bbox"] = {"min": tot["bbox"]["min"], "max": tot["bbox"]["max"]}
    solid = all(b.get("kind") == "solid" for b in bodies)
    try:
        chk = doc.q({"query": "check_geometry", "bodies": [b["uid"] for b in bodies], "intersections": False},
                    optional=("intersections",))
    except Unsupported:
        obs["valid"] = solid              # a version without the check: its own word that each body is a solid
        if not solid:
            obs["message"] = _not_valid({}, bodies)
        return obs
    except Refused as e:
        obs.update(valid=False, message=str(e)[:600])
        return obs
    rows = chk.get("bodies") or []
    ok = len(rows) == len(bodies) and all(b.get("valid") for b in rows)
    obs["valid"] = bool(ok and solid)
    if not obs["valid"]:
        obs["message"] = _not_valid(chk, bodies)
    return obs


def _not_valid(chk, bodies):
    """MitCad's own words on why what it built is not a valid solid."""
    said = ["%s is a %s, not a solid" % (b.get("name") or b["uid"], b.get("kind"))
            for b in bodies if b.get("kind") != "solid"]
    for f in chk.get("findings") or []:
        if f.get("severity") == "invalid":
            where = ", ".join(p.get("name", "") for p in f.get("places") or [])
            said.append("%s, %s %s: %s" % (f.get("name") or f.get("body"), f.get("part", ""), where, f.get("detail", "")))
    if not said:
        return "MitCad's check says a body is not valid"
    return ("MitCad's check: " + "; ".join(said))[:600]


def inertia(doc, uid):
    p = doc.q({"query": "properties", "bodies": [uid], "density": 1}, optional=("density",))
    rows = p.get("bodies") or []
    if len(rows) != 1:
        raise Refused("the properties of %d bodies" % len(rows))
    b = rows[0]
    t, k = b["inertia"], b["volume"] / b["mass"]          # kg mm^2, about the centre of mass; mm^3 per kg
    return {"ixx": t[0][0] * k, "iyy": t[1][1] * k, "izz": t[2][2] * k,
            "pxy": -t[0][1] * k, "pyz": -t[1][2] * k, "pzx": -t[2][0] * k}


def two_bodies(doc, pair=None):
    if pair is None:
        uids = doc.uids()
        if len(uids) != 2:
            raise Refused("the measure is of two bodies; there are %d" % len(uids))
        a, b = uids
    else:
        a, b = pair
    r = doc.q({"query": "interference", "bodies": [a, b], "min_volume": 0}, optional=("min_volume",))
    got = {"interference": sum(p.get("volume", 0.0) for p in r.get("pairs") or [])}
    m = doc.q({"query": "minimum_distance", "first": [{"body": a}], "second": [{"body": b}]})
    if m.get("error") or m.get("distance") is None:
        raise Refused("no distance between the bodies was reported" + (": " + str(m["error"]) if m.get("error") else ""))
    got["clearance"] = m["distance"]
    return got


def _point_measure(doc, body, p):
    """The `measure` query between the body and a construction point fixed at p (made for
    the purpose and undone at once)."""
    uid = doc.add({"type": "construction_point", "definition": {"type": "fixed", "point": V(p)}})
    try:
        return doc.q({"query": "measure", "a": {"body": body}, "b": {"datum": uid}})["between"]
    finally:
        doc.cmd({"cmd": "undo"})


# the questions query_body asks of one body
BODY_QUERIES = ("contains", "distance", "section", "edge_length")


def query_body(doc, body, st, what):
    """A question asked of the finished body: where points are (the `measure` query's
    `inside`, and a distance under MitCad's touching distance, 1e-6 mm, for a point on the
    boundary: composed, MitCad has no command that classifies a point), how far one is (its
    `distance`), a plane section's area (the `section` query) and an edge's length (the
    `measure` query of the edge picked)."""
    if what == "contains":
        got = {}
        for k, p in enumerate(st["points"]):
            m = _point_measure(doc, body, p)
            # "on": closer than MitCad's own touching distance, 1e-6 mm (minimum_distance's `touching`)
            got["contains.%d" % k] = "inside" if m.get("inside") else "on" if m.get("distance") < 1e-6 else "outside"
        return got
    if what == "distance":
        m = _point_measure(doc, body, st["point"])
        if m.get("inside"):
            return {"distance": 0.0}
        return {"distance": m["distance"]}
    if what == "section":
        r = doc.q({"query": "section", "bodies": [body], "plane": {"origin": V(st["plane"]["point"]),
                                                                   "normal": V(st["plane"]["normal"])}})
        return {"section": r["area"]}
    if what == "edge_length":
        names = doc.picks("edge", body, [st["edge"]])
        if len(names) != 1:
            raise Refused("%d edges at the picked point" % len(names))
        return {"edge_length": doc.q({"query": "measure", "a": {"body": body, "edge": names[0]}})["a"]["length"]}
    raise Unsupported("MitCad has no query for %r" % what)


# the questions ask_more answers
MORE_QUERIES = ("face_area", "volume_at", "min_thickness", "curvature", "short_edges", "compare", "flat_area")


def ask_more(cli, doc, ws, names, st, what):
    """The measures of the 0.6.0 families, each from MitCad's own query (see the header)."""
    if what == "face_area":
        body, got = names[st["body"]], {}
        for k, pk in enumerate(st["faces"]):
            face = doc.picks("face", body, [pk])[0]
            got["face_area.%d" % k] = doc.q({"query": "measure", "a": {"body": body, "face": face}})["a"]["area"]
        return got
    if what == "volume_at":
        bodies = [b["uid"] for b in doc.bodies() if b.get("kind") == "solid"]
        got = {}
        for k, p in enumerate(st["points"]):
            holds = [b for b in bodies if _point_measure(doc, b, p).get("inside")]
            if len(holds) != 1:
                raise Refused("%d bodies hold the point %r" % (len(holds), p))
            rows = doc.q({"query": "properties", "bodies": holds, "density": 1}, optional=("density",)).get("bodies") or []
            if len(rows) != 1 or rows[0].get("volume") is None:
                raise Refused("no volume reported for the body holding the point %r" % (p,))
            got["volume_at.%d" % k] = rows[0]["volume"]
        return got
    if what == "min_thickness":
        body = names[st["body"]]
        r = doc.q({"query": "thickness_analysis", "bodies": [body], "triangles": False}, optional=("triangles",))
        rows = [b for b in r.get("bodies") or [] if b.get("body") == body]
        if len(rows) != 1 or rows[0].get("thinnest") is None:
            raise Refused("no thinnest wall reported for the body")
        return {"min_thickness": rows[0]["thinnest"]}
    if what == "curvature":
        body = names[st["body"]]
        face = doc.picks("face", body, [st["face"]])[0]
        r = doc.q({"query": "min_radius_analysis", "faces": [{"body": body, "face": face}], "triangles": False},
                  optional=("triangles",))
        if not r.get("smallest"):
            raise Refused("no radius of curvature reported for the picked face")
        return {"curvature": 1.0 / r["smallest"]}
    if what == "short_edges":
        body = names[st["body"]]
        r = doc.q({"query": "check_geometry", "bodies": [body], "small": F(st["length"]), "intersections": False},
                  optional=("intersections",))
        rows = r.get("bodies") or []
        if len(rows) != 1 or "small_edge" not in (rows[0].get("counts") or {}):
            raise Refused("the check gave no count of small edges")
        return {"short_edges": rows[0]["counts"]["small_edge"]}
    if what == "compare":
        a, b = [names[n] for n in st["bodies"]]
        try:
            doc.srv.tool("model_export", doc.deadline, document=doc.D, path="compare-b.step", format="step",
                         overwrite=True, bodies=[b])
            doc.srv.tool("document_save", doc.deadline, document=doc.D, path="saved.mitcad", overwrite=True)
        except MCPError as e:
            raise Refused("body b was not written for the comparison: %s" % e)
        left = doc.deadline - time.perf_counter()
        if left <= 0:
            raise Late()
        try:
            p = subprocess.run([cli, "compare-step", os.path.join(ws, "saved.mitcad"), os.path.join(ws, "compare-b.step"),
                                "--body", a, "--json"], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=left, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.TimeoutExpired:
            raise Late()
        try:
            r = json.JSONDecoder().raw_decode(p.stdout[p.stdout.index("{"):])[0]
        except ValueError:
            text = (p.stderr + p.stdout).strip().splitlines() or ["exit %d" % p.returncode]
            raise Refused("compare-step: " + text[0][:400])
        if r.get("volume_only_mitcad") is None or r.get("volume_only_step") is None:
            raise Refused("compare-step gave no volume only one side has")
        return {"only_a": r["volume_only_mitcad"], "only_b": r["volume_only_step"]}
    if what == "flat_area":
        # the developed area of the sheet's Flat Pattern, made with set_flat_pattern's
        # defaults (the body's first panel fixed, its own x axis, the front side)
        doc.cmd({"cmd": "set_flat_pattern", "body": names[st["body"]]})
        r = doc.q({"query": "flat_pattern", "body": names[st["body"]]})
        if r.get("status") != "valid" or r.get("area") is None:
            raise Refused("no flat pattern of the sheet (%s): %s" % (r.get("status"), json.dumps(r.get("diagnostics"))[:300]))
        return {"flat_area": r["area"]}
    raise Unsupported("MitCad has no query for %r" % what)


def cli_export(cli, srv, doc, ws, out, extra):
    """Save the design and write it to `out` (in the workspace) with mitcad-cli export."""
    try:
        srv.tool("document_save", doc.deadline, document=doc.D, path="saved.mitcad", overwrite=True)
    except MCPError as e:
        raise Refused("the design was not saved: %s" % e)
    left = doc.deadline - time.perf_counter()
    if left <= 0:
        raise Late()
    try:
        p = subprocess.run([cli, "export", os.path.join(ws, "saved.mitcad"), os.path.join(ws, out)] + extra,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=left,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise Late()
    if p.returncode != 0 or not os.path.exists(os.path.join(ws, out)):
        text = (p.stderr + p.stdout).strip().splitlines() or ["exit %d" % p.returncode]
        raise Refused("%s was not written: %s" % (out, text[0][:400]))


def read_back(cli, tmp, step_path, deadline):
    """Another process reads the STEP file and saves what came back as a design."""
    out = os.path.join(os.path.dirname(step_path), "back.mitcad")
    left = deadline - time.perf_counter()
    if left <= 0:
        raise Late()
    try:
        p = subprocess.run([cli, "import", step_path, "--structure", "base", "--save", out], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=left,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise Late()
    if p.returncode != 0 or not os.path.exists(out):
        text = (p.stderr + p.stdout).strip()
        lines = [l for l in text.splitlines() if "error" in l.lower()] or text.splitlines() or ["exit %d" % p.returncode]
        raise Refused("the STEP file was not read back: " + lines[0].strip()[:400])
    return os.path.basename(out)


# ------------------------------------------------------------------ one item
def observe(cli, version, item, opts, workdir):
    obs = _observe(cli, version, item, opts, workdir)
    if isinstance(obs.get("message"), str):
        obs["message"] = scrub(obs["message"], workdir)
    return obs


def scrub(msg, workdir):
    """The message without the adapter's own working folder."""
    for w in (workdir, workdir.replace("\\", "/"), workdir.replace("/", "\\")):
        while w and w in msg:
            i = msg.index(w)
            j = i + len(w)
            while j < len(msg) and msg[j] in "/\\":
                j += 1
            if msg.startswith("item-", j):
                ends = [msg.find(c, j) for c in "/\\" if msg.find(c, j) != -1]
                j = (min(ends) + 1) if ends else len(msg)
                if msg.startswith("ws", j) and msg[j + 2:j + 3] in ("/", "\\"):
                    j += 3
            msg = msg[:i] + msg[j:]
    return msg


def _observe(cli, version, item, opts, workdir):
    obs = {"id": item["id"], "adapter": "mitcad", "version": version}
    build = item["build"]
    if isinstance(build, str):
        build = json.loads(build)
    asked = build[-1] if build and build[-1]["op"] == "measure" else None
    steps = build[:-1] if asked else build
    # a round trip may be followed by steps that act on what came back
    rt = next((k for k, st in enumerate(steps) if st["op"] == "roundtrip"), None)
    filed = rt is not None
    after = steps[rt + 1:] if filed else []
    if filed:
        fmt, unit = steps[rt].get("format", "step"), steps[rt].get("unit", "mm")
        if fmt not in ("step", "iges") or unit not in ("mm", "inch"):
            obs.update(status="unsupported", message="a round trip through %s in %s" % (fmt, unit))
            return obs
        steps = steps[:rt]
    for st in after:
        if st["op"] in NO_COMMAND:
            obs.update(status="unsupported", message=NO_COMMAND[st["op"]])
            return obs
    for st in steps:
        if st["op"] in NO_COMMAND:
            obs.update(status="unsupported", message=NO_COMMAND[st["op"]])
            return obs
    if asked and "topology" in asked["what"]:
        obs.update(status="unsupported", message="MitCad reports no shells, vertices or face loops of a body "
                                                 "(the bodies query counts faces and edges only)")
        return obs
    for w in asked["what"] if asked else ():
        if w in NO_ASK:
            obs.update(status="unsupported", message=NO_ASK[w])
            return obs
    tmp = tempfile.mkdtemp(prefix="item-", dir=workdir)
    ws = os.path.join(tmp, "ws")
    os.makedirs(ws)
    t0 = time.perf_counter()
    srv, stage, got = None, "start", {}
    head = {k: obs[k] for k in ("id", "adapter", "version")}
    try:
        srv = Server(cli, ws, os.path.join(tmp, "stderr.txt"), opts.memory)
        deadline = t0 + opts.timeout
        srv.start(deadline)
        doc = Doc(srv, deadline)
        doc.cli, doc.ws = cli, ws
        doc.configured = configured(steps)
        for fields in doc.configured.values():
            for p, v in fields.values():
                doc.cmd({"cmd": "add_parameter", "name": p, "value": "%r mm" % v})
        names, feats = {}, {}
        stage = "build"
        for st in steps:
            step(doc, st, names, feats)
        if filed:
            # the file is written by this process and read back by another
            stage = "file"
            doc.deadline = time.perf_counter() + opts.timeout
            ext = {"step": "step", "iges": "igs"}[fmt]
            if asked and asked.get("bodies") and not after:
                # the bodies the measure names carry their recipe names through the file
                for n in asked["bodies"]:
                    doc.cmd({"cmd": "rename_body", "uid": names[n], "name": n})
            if unit == "mm":
                try:
                    srv.tool("model_export", doc.deadline, document=doc.D, path="filed." + ext, format=fmt,
                             overwrite=True)
                except MCPError as e:
                    raise Refused("the %s file was not written: %s" % (fmt.upper(), e))
            else:
                # the design saved, then written in inches by mitcad-cli export --unit in
                cli_export(cli, srv, doc, ws, "filed." + ext, ["--unit", "in"])
            srv.tool("document_close", doc.deadline, document=doc.D, discard=True)
            back = read_back(cli, tmp, os.path.join(ws, "filed." + ext), doc.deadline)
            try:
                opened = srv.tool("document_open", doc.deadline, path=back)["document"]
            except MCPError as e:
                raise Refused("the design read back from the STEP file did not open: %s" % e)
            doc = Doc(srv, doc.deadline, opened)
            doc.cli, doc.ws = cli, ws
            if asked and asked.get("bodies") and not after:
                # the bodies read back by the names they went out with
                back = {}
                for b in doc.q({"query": "bodies"}):
                    back.setdefault(b.get("name"), []).append(b["uid"])
                for n in asked["bodies"]:
                    if len(back.get(n, [])) != 1:
                        raise Refused("the file came back with %d bodies named %s" % (len(back.get(n, [])), n))
                    names[n] = back[n][0]
            if after:
                # the bodies read back: a single body takes the recipe's single name
                stage = "edit"
                back_uids = doc.uids()
                wanted = {st["body"] for st in after if "body" in st}
                if len(back_uids) != 1 or len(wanted) != 1:
                    raise Refused("the file came back as %d bodies" % len(back_uids))
                names = {wanted.pop(): back_uids[0]}
                feats = {}
                for st in after:
                    step(doc, st, names, feats)
        stage = "measure"
        obs.update(measure(doc, any(st["op"] in SHEET_OPS for st in steps), any(st["op"] == "mesh_solid" for st in steps)))
        if asked and obs.get("status") != "unmeasured":
            stage = "ask"
            doc.deadline = time.perf_counter() + opts.timeout
            for w in asked["what"]:
                if w == "mesh":
                    # the design saved, then written as STL by mitcad-cli export with the chord
                    # asked as its deviation (and 45 degrees as its angle), measured by cadexact.mesh
                    if asked.get("format") != "stl":
                        raise Unsupported("a %s mesh" % asked.get("format"))
                    cli_export(cli, srv, doc, ws, "asked.stl", ["--deviation", repr(F(asked["chord"])), "--angle", "45"])
                    m = _run.measure_mesh(os.path.join(ws, "asked.stl"))
                    if m.get("volume") is None:
                        raise Refused(str(m.get("error")))
                    got.update(mesh_volume=m["volume"], watertight=1 if m.get("watertight") else 0)
                    continue
                if w == "inertia":
                    got.update(inertia(doc, names[asked["body"]]))
                elif w in ("interference", "clearance"):
                    # one call answers both
                    if "interference" not in got:
                        got.update(two_bodies(doc, [names[n] for n in asked["bodies"]] if asked.get("bodies") else None))
                elif w in MORE_QUERIES:
                    got.update(ask_more(cli, doc, ws, names, asked, w))
                elif "body" not in asked or w not in BODY_QUERIES:
                    raise Unsupported("MitCad has no query for %r" % w)
                else:
                    got.update(query_body(doc, names[asked["body"]], asked, w))
            obs["measures"] = got
        obs.setdefault("status", "built")
        obs.setdefault("message", "")
    except Unsupported as e:
        obs = dict(head, status="unsupported", message=str(e)[:600])
    except Refused as e:
        msg = str(e)
        if stage == "ask":
            msg = "the measure failed: " + msg
        obs = dict(head, status="refused", message=msg[:600])
    except Late:
        obs = dict(head, status="timeout", message="no result in %d s" % opts.timeout)
        if srv:
            srv.kill()
            srv = None
    except Died as e:
        obs = dict(head, status="crash", message=str(e)[:600])
    except MCPError as e:
        # a tool other than a model command or query failed (a document could not be made)
        obs = dict(head, status="crash", message=("%s: %s" % (stage, e))[:600])
    finally:
        obs["seconds"] = round(time.perf_counter() - t0, 3)
        if srv:
            srv.close()
        shutil.rmtree(tmp, ignore_errors=True)
    return obs


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cli", required=True)
    ap.add_argument("--items", default=os.path.join(ROOT, "corpus", "items.jsonl"))
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=3)
    _run.add_arguments(ap)
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--memory", type=int, default=8192, help="MiB of memory each MitCad process may use")
    opts = ap.parse_args()
    version = subprocess.run([opts.cli, "--version"], capture_output=True, text=True).stdout.strip() or "unknown"
    with open(opts.items, encoding="utf-8") as f:
        items = [json.loads(l) for l in f]
    order = [i["id"] for i in items]
    items = _run.select(items, opts)
    out = opts.out or os.path.join(ROOT, "results", "mitcad-%s.jsonl" % version.split()[-1])
    workdir = tempfile.mkdtemp(prefix="cadexact-mitcad-")
    try:
        results, ran = _run.run(items, order, out, lambda it: observe(opts.cli, version, it, opts, workdir), opts)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print("%s: ran %d, %d items -> %s  %s" % (version, ran, len(results), out, counts))


if __name__ == "__main__":
    main()
