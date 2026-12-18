"""Run the corpus on SolidCraft through its command-line tool.

    python adapters/solidcraft.py --cli PATH/solidcraft-cli [--out results/FILE.jsonl]
        [--jobs 4] [--only PREFIX] [--ids FILE] [--merge] [--missing] [--mesh] [--stages]
        [--timeout 120]

An adapter turns the neutral build recipe into one program's commands, runs them, and
writes down what the program did (adapters/README.md). It never reads the expected
values and never decides whether a result is right.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import _run  # noqa: E402

AXES = {"+x": [1, 0, 0], "+y": [0, 1, 0], "+z": [0, 0, 1]}
OPS = {"new": "new", "join": "join", "cut": "cut", "intersect": "intersect"}


class Unsupported(Exception):
    pass


def F(v):
    return float(v)


def V(v):
    return [float(x) for x in v]


def _combine(st, params):
    params["operation"] = OPS[st["mode"]]
    params["name"] = st["name"]
    if st["mode"] == "new":
        params["body_name"] = st["name"]
    else:
        params["targets"] = [st["target"]]
    return params


def _plane(p):
    return {"origin": V(p["point"]), "normal": V(p["normal"])}


def _axis(a):
    return AXES[a] if isinstance(a, str) else V(a)


def _frame(pl):
    """A sketch plane's origin, x, y and normal: y is normal x x."""
    o, x, n = V(pl["point"]), V(pl["x"]), V(pl["normal"])
    return o, x, _cross(n, x), n


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def _sketch(name, pl, flip=False):
    """Open a sketch on the plane; flipped, it is seen from the other side (y reversed)."""
    o, x, y, _ = _frame(pl)
    return "sketch.create", {"plane": {"origin": o, "x_dir": x, "y_dir": [-c for c in y] if flip else y}, "name": name}


def _draw(prof, flip=False):
    s = -1.0 if flip else 1.0
    kind = prof["kind"]
    if kind == "polygon":
        return [("sketch.line", {"points": [[F(u), s * F(v)] for u, v in prof["points"]], "closed": True})]
    if kind == "constrained":
        # the rough polygon, its sides named c0, c1, ... (side i from point i to i + 1), then
        # each constraint with the sketch's own dimension and constraint commands, and a solve
        ids = ["c%d" % i for i in range(len(prof["points"]))]
        cmds = [("sketch.line", {"points": [[F(u), s * F(v)] for u, v in prof["points"]], "closed": True, "ids": ids})]
        for c in prof["constraints"]:
            if c["type"] == "length":
                cmds.append(("sketch.dimension", {"entities": [ids[c["line"]]], "type": "length",
                                                  "value": "%r mm" % F(c["value"])}))
            elif c["type"] in ("equal", "perpendicular", "parallel"):
                a, b = c["lines"]
                cmds.append(("sketch.constraint." + c["type"], {"a": ids[a], "b": ids[b]}))
            else:
                raise Unsupported("a sketch constraint of type %r" % c["type"])
        return cmds + [("sketch.solve", {})]
    if kind == "offset":
        # the polygon as construction lines, then sketch.offset of its chain (corners
        # extended or trimmed to meet), to the side of a point just off the middle of side 0
        poly = prof["of"]
        if poly["kind"] != "polygon":
            raise Unsupported("an offset of a %s profile" % poly["kind"])
        pts = [[F(u), s * F(v)] for u, v in poly["points"]]
        ids = ["o%d" % i for i in range(len(pts))]
        d = F(prof["d"])
        (ax, ay), (bx, by) = pts[0], pts[1]
        ln = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / ln * s, (bx - ax) / ln * s       # toward the inside
        k = -1.0 if d > 0 else 1.0
        side = [(ax + bx) / 2 + k * nx * min(abs(d), 1) / 2, (ay + by) / 2 + k * ny * min(abs(d), 1) / 2]
        return [("sketch.line", {"points": pts, "closed": True, "ids": ids, "construction": True}),
                ("sketch.offset", {"curves": [ids[0]], "distance": "%r mm" % abs(d), "side": side})]
    cu, cv, r = F(prof["center"][0]), s * F(prof["center"][1]), F(prof["r"])
    if kind == "circle":
        return [("sketch.circle.center", {"center": [cu, cv], "radius": r})]
    if kind == "halfdisc":
        return [("sketch.arc.center_point", {"center": [cu, cv], "start": [cu, cv - r], "end": [cu, cv + r]}),
                ("sketch.line", {"points": [[cu, cv + r], [cu, cv - r]]})]
    raise Unsupported("a %s profile" % kind)


def _middle(prof):
    """A point inside the profile, in sketch coordinates."""
    if prof["kind"] == "offset":
        return _middle(prof["of"])
    if prof["kind"] in ("polygon", "constrained"):
        n = len(prof["points"])
        return [sum(F(p[i]) for p in prof["points"]) / n for i in (0, 1)]
    c = [F(prof["center"][0]), F(prof["center"][1])]
    return [c[0] + F(prof["r"]) / 2, c[1]] if prof["kind"] == "halfdisc" else c


def _sketched(name, pl, prof, flip=False):
    return [_sketch(name, pl, flip)] + _draw(prof, flip) + [("sketch.finish", {})]


def _revolve(st, k):
    # SolidCraft turns a profile toward the side its sketch's normal points to. The recipe
    # turns by the right-hand rule about the axis: sketch from the side that agrees.
    o, x, y, n = _frame(st["plane"])
    m = _middle(st["profile"])
    c = [o[i] + m[0] * x[i] + m[1] * y[i] for i in range(3)]
    ap, ad = V(st["axis"]["point"]), V(st["axis"]["dir"])
    v = _cross(ad, [c[i] - ap[i] for i in range(3)])
    flip = sum(v[i] * n[i] for i in range(3)) < 0
    sk = "sk%d" % k
    return _sketched(sk, st["plane"], st["profile"], flip) + [
        ("solid.revolve", _combine(st, {"sketch": sk, "axis": {"origin": ap, "dir": ad}, "angle": "%r deg" % F(st["angle"])}))]


def _helix(st, k):
    """solid.coil of the sketched profile: the sketch's plane is the section's plane, which
    sets the radius and the start; counter-clockwise about the axis (clockwise false), which
    is the recipe's right-hand rule (checked on a quarter turn: the centroid lies at +x, +y)."""
    sk = "sk%d" % k
    return _sketched(sk, st["plane"], st["profile"]) + [
        ("solid.coil", _combine(st, {"sketch": sk, "revolutions": F(st["turns"]), "pitch": F(st["pitch"]),
                                     "axis": V(st["axis"]["dir"]), "base": V(st["axis"]["point"]),
                                     "clockwise": False}))]


def _extrude(st, k):
    sk = "sk%d" % k
    d1, d2 = F(st["d1"]), F(st["d2"])
    p = {"sketch": sk}
    if d1 > 0 and d2 > 0:
        p.update(distance=d1, distance2=d2)
    elif d2 > 0:
        p.update(distance=d2, direction="negative")
    else:
        p.update(distance=d1)
    if "taper" in st:
        p["taper"] = "%r deg" % math.degrees(math.atan(F(st["taper"])))
    return _sketched(sk, st["plane"], st["profile"]) + [("solid.extrude", _combine(st, p))]


def _sweep(st, k):
    path, sec = st["path"], st["section"]
    pa = "pa%d" % k
    cmds, ids = [_sketch(pa, path["plane"])], []
    at = [F(path["start"][0]), F(path["start"][1])]
    first = None
    for j, seg in enumerate(path["segments"]):
        cid = "c%d_%d" % (k, j)
        to = [F(seg["to"][0]), F(seg["to"][1])]
        if seg["kind"] == "line":
            cmds.append(("sketch.line", {"points": [at, to], "ids": [cid]}))
            tangent = [to[0] - at[0], to[1] - at[1]]
        else:
            c = [F(seg["center"][0]), F(seg["center"][1])]
            right = seg["turn"] == "right"
            cmds.append(("sketch.arc.center_point", {"center": c, "start": at, "end": to, "clockwise": right, "id": cid}))
            tangent = [at[1] - c[1], c[0] - at[0]] if right else [c[1] - at[1], at[0] - c[0]]
        first = first or tangent
        ids.append(cid)
        at = to
    cmds.append(("sketch.finish", {}))
    p = {"path_sketch": pa, "path": ids}
    if sec["kind"] in ("disc", "ring"):
        p["diameter"] = 2 * F(sec["r"])
        if sec["kind"] == "ring":
            p["wall"] = F(sec["t"])
        return cmds + [("solid.pipe", _combine(st, p))]
    # a rectangle: sketched on the plane through the start of the path, square to it
    o, x, y, n = _frame(path["plane"])
    s0 = [F(path["start"][0]), F(path["start"][1])]
    ln = math.hypot(*first)
    t = [first[0] / ln, first[1] / ln]
    across = [-t[1] * x[i] + t[0] * y[i] for i in range(3)]         # in the path's plane, left of the path
    start = [o[i] + s0[0] * x[i] + s0[1] * y[i] for i in range(3)]
    w, h = F(sec["w"]) / 2, F(sec["h"]) / 2
    sk = "sk%d" % k
    cmds += [("sketch.create", {"plane": {"origin": start, "x_dir": across, "y_dir": n}, "name": sk}),
             ("sketch.line", {"points": [[-w, -h], [w, -h], [w, h], [-w, h]], "closed": True}), ("sketch.finish", {})]
    p["sketch"] = sk
    return cmds + [("solid.sweep", _combine(st, p))]


def _loft(st, k):
    cmds, secs, last = [], [], None
    for j, sec in enumerate(st["sections"]):
        sk = "sk%d_%d" % (k, j)
        if "apex" in sec:
            o, x, y, _ = _frame(last)
            cmds += [("sketch.create", {"plane": {"origin": V(sec["apex"]["point"]), "x_dir": x, "y_dir": y}, "name": sk}),
                     ("sketch.point", {"point": [0, 0], "id": sk + "p"}), ("sketch.finish", {})]
            secs.append({"sketch": sk, "point": sk + "p"})
        else:
            last = sec["plane"]
            cmds += _sketched(sk, sec["plane"], sec["profile"])
            secs.append({"sketch": sk})
    return cmds + [("solid.loft", _combine(st, {"sections": secs}))]


def _hole(st):
    p = {"position": V(st["at"]["point"]), "direction": V(st["dir"]), "diameter": F(st["d"]), "targets": [st["body"]]}
    if st["depth"] is not None:
        p["depth"] = F(st["depth"])
    if st["kind"] == "counterbore":
        p.update(type="counterbore", cb_diameter=F(st["cb_d"]), cb_depth=F(st["cb_depth"]))
    elif st["kind"] == "countersink":
        p.update(type="countersink", cs_diameter=F(st["cs_d"]), cs_angle="90 deg")
    elif st["tip"] == "cone":
        p.update(type="drilled", tip_angle="90 deg")
    else:
        p["type"] = "simple"
    return "solid.hole", p


# --- sheets ---------------------------------------------------------------------------

SHEET_OPS = ("sheet_extrude", "sheet_revolve", "sheet_loft", "sheet_sweep", "sheet_patch", "sheet_offset")
STITCH_TOL = 1e-5                         # mm: sheets whose edges are this close are joined (README)
SIDED = ("thicken", "sheet_offset")       # steps whose side is told by a point on the sheet and a direction


def _chain(chain, k, flip=False):
    """An open chain of lines and arcs as sketch commands, and the ids of its curves."""
    s = -1.0 if flip else 1.0
    cmds, ids = [], []
    at = [F(chain["start"][0]), s * F(chain["start"][1])]
    for j, seg in enumerate(chain["segments"]):
        cid = "c%d_%d" % (k, j)
        to = [F(seg["to"][0]), s * F(seg["to"][1])]
        if seg["kind"] == "line":
            cmds.append(("sketch.line", {"points": [at, to], "ids": [cid]}))
        else:
            c = [F(seg["center"][0]), s * F(seg["center"][1])]
            cw = (seg["turn"] == "right") != flip
            cmds.append(("sketch.arc.center_point", {"center": c, "start": at, "end": to, "clockwise": cw, "id": cid}))
        ids.append(cid)
        at = to
    return cmds, ids


def _curve(name, pl, curve, k):
    """A sketch holding the curve: (commands, the curve ids to use, or None for the profile)."""
    if curve.get("kind") == "path":
        cmds, ids = _chain(curve, k)
        return [_sketch(name, pl)] + cmds + [("sketch.finish", {})], ids
    return _sketched(name, pl, curve), None


def _named(params, st):
    params["name"] = st["name"]
    params["body_name"] = st["name"]
    return params


def _sheet_extrude(st, k):
    sk = "sk%d" % k
    cmds, ids = _curve(sk, st["plane"], st["curve"], k)
    p = {"sketch": sk}
    if ids:
        p["curves"] = ids
    d1, d2 = F(st["d1"]), F(st["d2"])
    if d1 > 0 and d2 > 0:
        p.update(distance=d1, distance2=d2)
    elif d2 > 0:
        p.update(distance=d2, direction="negative")
    else:
        p.update(distance=d1)
    return cmds + [("surface.extrude", _named(p, st))]


def _sheet_revolve(st, k):
    sk = "sk%d" % k
    cmds, ids = _curve(sk, st["plane"], st["curve"], k)
    if F(st["angle"]) != 360:
        raise Unsupported("a sheet turned through less than a full turn")
    p = {"sketch": sk, "axis": {"origin": V(st["axis"]["point"]), "dir": V(st["axis"]["dir"])}, "angle": "360 deg"}
    if ids:
        p["curves"] = ids
    return cmds + [("surface.revolve", _named(p, st))]


def _sheet_loft(st, k):
    cmds, secs = [], []
    for j, sec in enumerate(st["sections"]):
        if "apex" in sec:
            raise Unsupported("surface.loft takes no point as a section")
        sk = "sk%d_%d" % (k, j)
        c, ids = _curve(sk, sec["plane"], sec["curve"], k * 100 + j)
        cmds += c
        secs.append({"sketch": sk, "curves": ids} if ids else {"sketch": sk})
    return cmds + [("surface.loft", _named({"sections": secs}, st))]


def _sheet_sweep(st, k):
    route, sec = st["path"], st["section"]
    pa = "pa%d" % k
    cmds, ids = _chain(route, k)
    cmds = [_sketch(pa, route["plane"])] + cmds + [("sketch.finish", {})]
    seg0 = route["segments"][0]
    at = [F(route["start"][0]), F(route["start"][1])]
    if seg0["kind"] == "line":
        first = [F(seg0["to"][0]) - at[0], F(seg0["to"][1]) - at[1]]
    else:
        c = [F(seg0["center"][0]), F(seg0["center"][1])]
        first = [at[1] - c[1], c[0] - at[0]] if seg0["turn"] == "right" else [c[1] - at[1], at[0] - c[0]]
    o, x, y, n = _frame(route["plane"])
    ln = math.hypot(*first)
    t = [first[0] / ln, first[1] / ln]
    across = [-t[1] * x[i] + t[0] * y[i] for i in range(3)]
    start = [o[i] + at[0] * x[i] + at[1] * y[i] for i in range(3)]
    sk = "sk%d" % k
    cmds.append(("sketch.create", {"plane": {"origin": start, "x_dir": across, "y_dir": n}, "name": sk}))
    p = {"sketch": sk, "path_sketch": pa, "path": ids}
    if sec["kind"] == "circle":
        cmds.append(("sketch.circle.center", {"center": [0, 0], "radius": F(sec["r"])}))
    elif sec["kind"] == "segment":
        h = F(sec["h"]) / 2
        cmds.append(("sketch.line", {"points": [[0, -h], [0, h]], "ids": ["sec%d" % k]}))
        p["curves"] = ["sec%d" % k]
    else:
        raise Unsupported("a %s section" % sec["kind"])
    cmds.append(("sketch.finish", {}))
    return cmds + [("surface.sweep", _named(p, st))]


def _sheet_patch(st, k):
    sk = "sk%d" % k
    return _sketched(sk, st["plane"], st["profile"]) + [("surface.patch", _named({"sketch": sk}, st))]


def _thicken(st, sign):
    held = st["body"] + "~sheet"
    p = {"bodies": [held], "body_name": st["body"]}
    if st.get("both"):
        p.update(thickness=F(st["t"]), symmetric=True)
    else:
        p["thickness"] = sign * F(st["t"])
    return [("body.rename", {"body": st["body"], "name": held}), ("surface.thicken", p)]


def _sheet_trim(st):
    keep = V(st["keep"]["point"])
    return [("surface.trim", {"body": st["body"], "tool": {"body": tl["body"], "point": V(tl["point"])}, "keep": keep})
            for tl in st["tools"]]


def sheet_commands(st, k, signs):
    op = st["op"]
    if op == "sheet_extrude":
        return _sheet_extrude(st, k)
    if op == "sheet_revolve":
        return _sheet_revolve(st, k)
    if op == "sheet_loft":
        return _sheet_loft(st, k)
    if op == "sheet_sweep":
        return _sheet_sweep(st, k)
    if op == "sheet_patch":
        return _sheet_patch(st, k)
    if op == "thicken":
        return _thicken(st, signs.get(k, 1))
    if op == "stitch":
        # the recipe's tolerance, not the command's default ("tight")
        return [("surface.stitch", _named({"bodies": list(st["bodies"]), "tolerance": STITCH_TOL}, st))]
    if op == "sheet_trim":
        return _sheet_trim(st)
    if op == "sheet_extend":
        return [("surface.extend", {"body": st["body"], "edges": [V(st["edge"]["point"])], "distance": F(st["d"]),
                                    "mode": "natural"})]
    if op == "sheet_offset":
        return [("surface.offset", _named({"faces": [V(st["toward"]["point"])], "body": st["body"],
                                          "distance": signs.get(k, 1) * F(st["d"])}, st))]
    return None


def probe_mates(cli, tmp, steps, timeout):
    """The mate rules' picks are points on the parts where they were built. A rule moves its
    second part at once, so a later rule's pick on a part an earlier rule moved is mapped
    by that part's placement as the program reports it (occurrence.properties, world
    matrix; every part is built in a component placed at the identity). Returns
    ({"mate": [(a point, b point), ...]}, "") or (None, the program's message)."""
    k = next(i for i, st in enumerate(steps) if st["op"] == "mate")
    rules = steps[k]["rules"]
    cmds = script(steps[:k] + [dict(steps[k], rules=[])])["commands"]
    fixed, moved, at = set(steps[k]["fixed"]), set(), []
    for n, r in enumerate(rules):
        ask = [x for x in (r["a"]["body"], r["b"]["body"]) if x in moved and x not in fixed]
        where = {}
        if ask:
            path = os.path.join(tmp, "mate%d.json" % n)
            out = os.path.join(tmp, "mate%d.out.json" % n)
            q = [{"command": "occurrence.properties", "params": {"occurrence": x, "descendants": False}} for x in ask]
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"commands": cmds + q}, f)
            p = subprocess.run([cli, "run", path, "--results", "--json-out", out, "--quiet"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=timeout)
            try:
                with open(out, encoding="utf-8") as f:
                    replies = json.load(f)
                replies = replies.get("results", replies) if isinstance(replies, dict) else replies
                for x, rep in zip(ask, replies[-len(ask):]):
                    where[x] = rep["placement"]["world"]["matrix"]
            except (OSError, ValueError, KeyError, TypeError):
                return None, first_error(p.stderr + p.stdout) or "no placement reported for %s" % ask
        pts = []
        for side in ("a", "b"):
            v = V(r[side]["face"]["point"])
            m = where.get(r[side]["body"])
            pts.append([sum(m[i][j] * v[j] for j in range(3)) + m[i][3] for i in range(3)] if m else v)
        at.append(tuple(pts))
        cmds.append({"command": _mate(r, tuple(pts))[0], "params": _mate(r, tuple(pts))[1]})
        moved.update(x for x in (r["a"]["body"], r["b"]["body"]))
    return {"mate": at}, ""


def probe_sides(cli, tmp, steps, timeout):
    """{step index: +1 or -1}: which way each thicken or offset goes along the sheet's own
    normal, asked of the program at the step's point (inspect.classify_points) with the
    steps before it built. (None, message) when the program says the point is not on it."""
    signs = {}
    for k, st in enumerate(steps):
        if st["op"] not in SIDED or st.get("both"):
            continue
        body = st["body"]
        scr = script(steps[:k], (), signs)
        scr["commands"].append({"command": "inspect.classify_points",
                                "params": {"body": body, "points": [V(st["toward"]["point"])]}})
        path = os.path.join(tmp, "side%d.json" % k)
        out = os.path.join(tmp, "side%d.out.json" % k)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scr, f)
        try:
            subprocess.run([cli, "run", path, "--results", "--json-out", out, "--quiet"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
            with open(out, encoding="utf-8") as f:
                data = json.load(f)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            continue                    # the build itself will say what went wrong
        replies = data.get("results", data) if isinstance(data, dict) else data
        if not isinstance(replies, list) or len(replies) != len(scr["commands"]):
            continue
        got = (replies[-1].get("results") or [{}])[0]
        if got.get("class") != "on" or not got.get("normal"):
            return None, "the sheet's normal at the picked point: the program classes the point %r" % got.get("class")
        d = V(st["toward"]["dir"])
        signs[k] = 1 if sum(a * b for a, b in zip(got["normal"], d)) > 0 else -1
    return signs, ""


# form.prototype.create's one-segment box: its six faces as outward cycles of its own vertex
# numbers, and its twelve edges. A recipe cage is driven only when it is this box moved.
BOX_FACES = ((0, 1, 2, 3), (3, 2, 4, 5), (6, 4, 2, 1), (7, 5, 4, 6), (7, 6, 1, 0), (7, 0, 3, 5))
BOX_EDGES = ((0, 1), (1, 2), (2, 3), (3, 0), (7, 6), (6, 4), (4, 5), (5, 7), (0, 7), (1, 6), (2, 4), (3, 5))


def _cycle(face):
    """A face as a cycle: the same whichever vertex it is written from."""
    i = face.index(min(face))
    return tuple(face[i:] + face[:i])


def _box_cage(faces):
    """The recipe vertex at each of the box's eight vertices, or None when the cage is not
    a box of six quads with the box's own handedness."""
    faces = [list(f) for f in faces]
    if len(faces) != 6 or any(len(f) != 4 for f in faces):
        return None
    want = {_cycle(f) for f in faces}
    for first in faces:
        for turn in range(4):
            at = dict(zip(BOX_FACES[0], first[turn:] + first[:turn]))
            grown = True
            while grown and len(at) < 8:
                grown = False
                for box in BOX_FACES[1:]:
                    known = [v for v in box if v in at]
                    if len(known) != 2 or len(known) == 4:
                        continue
                    for f in faces:
                        for r in range(4):
                            g = f[r:] + f[:r]
                            if all(at.get(b, g[j]) == g[j] for j, b in enumerate(box)) and \
                                    sum(1 for j, b in enumerate(box) if b in at) == 2 and \
                                    not any(g[j] in at.values() for j, b in enumerate(box) if b not in at):
                                at.update(zip(box, g))
                                grown = True
                                break
                        if grown:
                            break
                    if grown:
                        break
            if len(at) == 8 and len(set(at.values())) == 8 and \
                    {_cycle([at[v] for v in box]) for box in BOX_FACES} == want:
                return [at[v] for v in range(8)]
    return None


def _subdiv(st):
    """A fully creased box cage: SolidCraft's own one-segment box form, its eight vertices
    put where the recipe has them, every edge and corner creased sharp, converted with
    form.prototype.commit. Any other cage has no primitive here that makes it."""
    why = "a subdivision cage given by its vertices (form.prototype builds a cage from its own primitives; " \
          "this adapter drives only a fully creased eight-vertex box cage built as a new body)"
    if st.get("crease") != "all" or st.get("mode", "new") != "new" or len(st["vertices"]) != 8:
        raise Unsupported(why)
    at = _box_cage(st["faces"])
    if at is None:
        raise Unsupported(why)
    pts = [V(st["vertices"][i]) for i in at]
    # six times the signed volume, by the faces' fans from the first point: an inside-out
    # cage matches the box's faces as cycles only after a mirror, which this refuses
    six = 0.0
    for box in BOX_FACES:
        a = pts[box[0]]
        for b, c in ((pts[box[1]], pts[box[2]]), (pts[box[2]], pts[box[3]])):
            n = _cross(b, c)
            six += a[0] * n[0] + a[1] * n[1] + a[2] * n[2]
    if not six > 0:
        raise Unsupported(why)
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    return [("form.prototype.create", {"primitive": "box", "dimensions": [hi[i] - lo[i] for i in range(3)],
                                       "segments": [1, 1, 1], "levels": 0}),
            ("form.prototype.set_vertices", {"vertices": list(range(8)), "positions": pts}),
            ("form.prototype.topology", {"tool": "crease", "edges": [list(e) for e in BOX_EDGES],
                                         "vertices": list(range(8)), "distance": 10}),
            ("form.prototype.commit", {"name": st["name"]})]


def commands(st, bodies, k, signs=None):
    """One build step as SolidCraft commands: a sketched feature takes several."""
    op = st["op"]
    sheet = sheet_commands(st, k, signs or {})
    if sheet is not None:
        return sheet
    if op == "subdiv":
        return _subdiv(st)
    if op == "extrude":
        return _extrude(st, k)
    if op == "revolve":
        return _revolve(st, k)
    if op == "sweep":
        return _sweep(st, k)
    if op == "loft":
        return _loft(st, k)
    if op == "helix_sweep":
        return _helix(st, k)
    if op in ("undo", "redo"):
        # edit.undo / edit.redo, once per recipe step (each step here is one command)
        return [("edit." + op, {})] * int(st["count"])
    if op == "save_reopen":
        raise Unsupported("a save and reopen before the last step")
    if op == "mesh_solid":
        # the recipe's triangles in an STL file named after the body (written by the adapter:
        # a change of format only), read with file.insert_mesh and made a solid with mesh.convert
        return [("file.insert_mesh", {"path": st["_path"], "name": st["name"] + "_mesh"}),
                ("mesh.convert", {"body": st["name"], "name": st["name"]})]
    if op == "pipe":
        # the runs as sketch lines l0, l1, ..., each corner rounded by sketch.fillet at the bend
        # radius (the arcs it makes are a1, a2, ... in turn), then solid.pipe along the chain
        sec = st["section"]
        if sec["kind"] != "ring":
            raise Unsupported("a pipe of a %s section" % sec["kind"])
        sk = "sk%d" % k
        n = len(st["points"]) - 1
        ids = ["l%d" % i for i in range(n)]
        cmds = [_sketch(sk, st["plane"]),
                ("sketch.line", {"points": [[F(u), F(v)] for u, v in st["points"]], "ids": ids})]
        path = [ids[0]]
        for i in range(1, n):
            cmds.append(("sketch.fillet", {"point": "%s.end" % ids[i - 1], "radius": "%r mm" % F(st["bend_radius"])}))
            path += ["a%d" % i, ids[i]]
        cmds.append(("sketch.finish", {}))
        cmds.append(("solid.pipe", _combine(st, {"path_sketch": sk, "path": path, "diameter": 2 * F(sec["r"]),
                                                 "wall": F(sec["t"])})))
        return cmds
    if op == "frame":
        # the polygon in a sketch, then frame.member on its lines: the section centred on each
        # line (anchor center), the corners cut as the recipe asks
        sec = st["section"]
        if sec["kind"] == "rect":
            prof = {"kind": "bar", "width": F(sec["w"]), "height": F(sec["h"])}
        elif sec["kind"] == "ring":
            prof = {"kind": "round_tube", "diameter": 2 * F(sec["r"]), "wall": F(sec["t"])}
        else:
            raise Unsupported("a frame member of a %s section" % sec["kind"])
        if not st.get("closed", True):
            raise Unsupported("an open frame")
        sk = "sk%d" % k
        params = {"sketch": sk, "profile": prof, "anchor": "center", "corner": st["corner"]}
        if st["corner"] == "butt":
            # frame.member runs the members along the first and third lines through by
            # default (checked on a rectangle); flip runs the others through
            if sorted(st.get("through") or []) != [0, 2] or len(st["points"]) != 4:
                raise Unsupported("butted members other than a rectangle's first and third sides running through")
        return [_sketch(sk, st["plane"]),
                ("sketch.line", {"points": [[F(u), F(v)] for u, v in st["points"]], "closed": True}),
                ("sketch.finish", {}), ("frame.member", params)]
    if op == "split_face":
        # the profile sketched in its plane, then solid.split_face with that sketch swept
        # along the recipe's direction onto the picked face. A cylinder's round side is two
        # faces in SolidCraft (its halves meet at 0.6131 rad from the frame's x axis), and one
        # point splits only the face it is on: `faces` gives a pick on each piece, every one
        # passed, so the whole face is split.
        sk = "sk%d" % k
        picks = st.get("faces") or [st["face"]]
        return _sketched(sk, st["plane"], st["profile"]) + [
            ("solid.split_face", {"faces": [V(f["point"]) for f in picks], "body": st["body"], "sketch": sk,
                                  "loops": True, "direction": V(st["dir"])})]
    if op == "mate":
        at = (signs or {}).get("mate") or [None] * len(st["rules"])
        return [("component.activate.parent", {})] + [_mate(r, p) for r, p in zip(st["rules"], at)]
    if op == "sheet_base":
        # the sheet's rule (thickness, K-factor, inner bend radius), then a base flange of the profile
        rule = "corpus_%s" % st["name"]
        sk = "sk%d" % k
        return [("sheet.manage_rules", {"name": rule, "thickness": "%r mm" % F(st["t"]), "k_factor": repr(F(st["k"])),
                                        "bend_radius": "%r mm" % F(st["R"]), "active": True})] + \
            _sketched(sk, st["plane"], st["profile"]) + \
            [("sheet.flange", {"sketch": sk, "rule": rule, "name": st["name"], "body_name": st["name"]})]
    return [command(st, bodies)]


def command(st, bodies):
    """One build step as a SolidCraft command."""
    op = st["op"]
    if op == "hole":
        return _hole(st)
    if op == "std_hole":
        # solid.hole's own tables: clearance (ISO 273, its fits close, normal, loose for the
        # standard's fine, medium, coarse) and thread (a tapped hole drilled at the ISO 2306
        # table drill for ISO metric)
        p = {"position": V(st["at"]["point"]), "direction": V(st["dir"]), "targets": [st["body"]], "type": "simple"}
        if st["depth"] is not None:
            p["depth"] = F(st["depth"])
        if st["standard"] == "ISO 273":
            p.update(clearance=st["size"], fit={"fine": "close", "medium": "normal", "coarse": "loose"}[st["fit"]])
        elif st["standard"] == "ISO 2306":
            p["thread"] = st["size"]
        else:
            raise Unsupported("a hole of the standard %s" % st["standard"])
        return "solid.hole", p
    if op == "scale":
        return "solid.scale", {"bodies": list(st["bodies"]), "factors": V(st["factors"]), "origin": V(st["about"]["point"])}
    if op == "vertex_chamfer":
        d = V(st["d"])
        return "solid.vertex_chamfer", {"vertices": [V(st["vertex"]["point"])], "distance": d[0], "distance2": d[1],
                                        "distance3": d[2], "body": st["body"]}
    if op == "delete_face":
        return "face.delete", {"faces": [V(f["point"]) for f in st["faces"]], "body": st["body"]}
    if op == "move_face":
        if len(st["faces"]) != 1:
            raise Unsupported("moving several faces at once")
        return "solid.transform_face", {"face": V(st["faces"][0]["point"]), "body": st["body"], "translate": V(st["by"])}
    if op == "box":
        s = V(st["size"])
        return "solid.box", _combine(st, {"length": s[0], "width": s[1], "height": s[2], "corner": V(st["min"])})
    if op == "cylinder":
        return "solid.cylinder", _combine(st, {"radius": F(st["r"]), "height": F(st["h"]), "base": V(st["base"]),
                                                "axis": _axis(st["axis"])})
    if op == "cone":
        return "solid.cone", _combine(st, {"radius": F(st["r0"]), "top_radius": F(st["r1"]), "height": F(st["h"]),
                                            "base": V(st["base"]), "axis": AXES[st["axis"]]})
    if op == "sphere":
        return "solid.sphere", _combine(st, {"center": V(st["center"]), "radius": F(st["r"])})
    if op == "torus":
        if st["axis"] != "+z":
            raise Unsupported("a torus about an axis other than Z")
        return "solid.torus", _combine(st, {"center": V(st["center"]), "major": F(st["R"]), "minor": F(st["r"])})
    if op == "fillet":
        return "solid.fillet", {"edges": [V(e["point"]) for e in st["edges"]], "radius": F(st["r"]), "body": st["body"]}
    if op == "chamfer":
        p = {"edges": [V(e["point"]) for e in st["edges"]], "distance": F(st["d1"]), "body": st["body"]}
        if st["d1"] != st["d2"]:
            p["distance2"] = F(st["d2"])
            # SolidCraft measures `distance` on the face that faces up most. Both faces at a
            # vertical edge face sideways; measured on 0.55.0, it then takes the face the
            # corpus calls the d1 face when flip is false (see adapters/README.md).
            p["flip"] = False
        return "solid.chamfer", p
    if op == "edit":
        # timeline.edit merges the fields into the named feature's definition and rebuilds
        # every feature after it; the later features keep the faces and edges they were given
        fields = {}
        for k, v in st["set"].items():
            if k == "size":
                fields.update(zip(("length", "width", "height"), [repr(F(x)) for x in v]))
            elif k in ("r", "h"):
                fields[{"r": "radius", "h": "height"}[k]] = repr(F(v))
            else:
                raise Unsupported("an edit of %r" % k)
        return "timeline.edit", {"feature": st["step"], "set": fields}
    if op == "fillet_variable":
        return "solid.fillet", {"edges": [V(st["edge"]["point"])], "type": "variable", "radius": F(st["r0"]),
                                "radius2": F(st["r1"]), "start": V(st["start"]["point"]), "tangent_chain": False,
                                "body": st["body"]}
    if op == "chamfer_angle":
        # the angle is measured from the first face, by default the one facing up most: the
        # recipe's d_face is the top face in every item that asks this
        return "solid.chamfer", {"edges": [V(e["point"]) for e in st["edges"]], "distance": F(st["d"]),
                                 "angle": "%r deg" % math.degrees(math.atan(F(st["tan"]))), "tangent_chain": False,
                                 "body": st["body"]}
    if op == "sheet_flange":
        # an edge flange whose outer virtual sharp is on the edge (position inside), its height
        # from that sharp (height_from outer), bent through twice the angle whose tangent is tan_half
        deg = math.degrees(2 * math.atan(F(st["tan_half"])))
        return "sheet.flange", {"edges": [V(st["edge"]["point"])], "height": F(st["H"]), "angle": "%r deg" % deg,
                                "position": "inside", "height_from": "outer", "body": st["body"]}
    if op == "full_round":
        raise Unsupported("solid.fillet has no full round (its radius is always given)")
    if op == "shell":
        return "solid.shell", {"faces": [V(f["point"]) for f in st["open"]], "thickness": F(st["t"]), "body": st["body"]}
    if op == "offset_face":
        return "solid.offset_face", {"faces": [V(st["face"]["point"])], "distance": F(st["d"]), "body": st["body"]}
    if op == "draft":
        deg = math.degrees(math.atan(F(st["slope"])))
        return "solid.draft", {"faces": [V(f["point"]) for f in st["faces"]], "angle": "%r deg" % deg,
                               "neutral": _plane(st["neutral"]), "pull": V(st["neutral"]["normal"]), "body": st["body"]}
    if op == "pattern_linear":
        p = {"features": [st["feature"]], "dir1": V(st["dir"]), "count1": st["count"], "spacing1": F(st["pitch"])}
        if "dir2" in st:
            p.update(dir2=V(st["dir2"]), count2=st["count2"], spacing2=F(st["pitch2"]))
        return "solid.pattern.rectangular", p
    if op == "pattern_circular":
        return "solid.pattern.circular", {"features": [st["feature"]], "count": st["count"],
                                          "axis": {"origin": V(st["axis"]["point"]), "dir": V(st["axis"]["dir"])}}
    if op == "mirror":
        return "solid.mirror", {"bodies": [st["body"]], "plane": _plane(st["plane"]), "combine": bool(st["join"])}
    if op == "split":
        return "solid.split_body", {"body": st["body"], "plane": _plane(st["plane"])}
    if op == "move":
        r, t = st["rotation"], V(st["translation"])
        return "solid.move", {"bodies": list(bodies), "matrix": [V(r[i]) + [t[i]] for i in range(3)]}
    if op in ("link", "combine"):
        raise Unsupported("a linked copy of a body (SolidCraft links whole designs, component.insert_design and "
                          "component.update_links, across documents; this adapter does not drive them)")
    if op == "subdiv":
        raise Unsupported("a subdivision cage as one command (a box cage takes several: commands)")
    if op == "lattice":
        raise Unsupported("no strut lattice command (solid.cell_grid cuts a 2D grid of cells through a face)")
    if op == "mold_split":
        raise Unsupported("no core and cavity command (the plastic.* features shape a part, they make no mold)")
    raise Unsupported("no command for %r" % op)


# A configuration table drives sizes through user parameters: each (step, field) a row sets
# becomes a parameter named after the step and SolidCraft's own field, and the step is
# built with the parameter's name in place of its number.
CONFIG_FIELDS = {("box", "size"): ("length", "width", "height"), ("cylinder", "r"): ("radius",),
                 ("cylinder", "h"): ("height",)}


def _configured(build):
    """{step name: {SolidCraft field: (parameter, first value)}} for the steps a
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
                    for key, v in zip(keys, first):
                        out.setdefault(step, {})[key] = ("%s_%s" % (step, key), v)
    return out


def _config_commands(st, configured):
    """config.configure with a column per parameter, a row per recipe row, then
    config.activate of each row named, in order, refusing a row whose features fail."""
    cols = [p for fields in configured.values() for p, _ in fields.values()]
    cmds = [("config.configure", {"params": cols})]
    for row in st["rows"]:
        values = {}
        for step, fields in row["set"].items():
            for f, v in fields.items():
                vals = [F(x) for x in v] if isinstance(v, list) else [F(v)]
                keys = {"size": ("length", "width", "height"), "r": ("radius",), "h": ("height",)}[f]
                values.update({configured[step][k][0]: "%r mm" % x for k, x in zip(keys, vals)})
        cmds.append(("config.row", {"name": row["name"], "values": values, "reply": "short"}))
    for name in st["activate"]:
        cmds.append(("config.activate", {"row": name, "refuse_failures": True, "reply": "short"}))
    return cmds


# a mate rule as assembly.constraint.create's rule; each body of an assembled recipe is the one
# body of a component of its own name (the occurrence the rules name)
MATES = {"coincident": "mate", "flush": "flush", "concentric": "concentric", "angle": "angle"}


def _mate(r, at=None):
    """`at`: the picks' points where the parts are now (probe_mates), else as built."""
    pa, pb = at or (V(r["a"]["face"]["point"]), V(r["b"]["face"]["point"]))
    params = {"type": MATES[r["type"]], "a": {"occurrence": r["a"]["body"], "face": pa},
              "b": {"occurrence": r["b"]["body"], "face": pb}}
    if r["type"] == "flush":
        params["offset"] = F(r["offset"])
    if r["type"] == "angle":
        # the turn of b's normal from a's; assembly.constraint.create's angle is the tilt from
        # mated (the normals opposed), so it is 180 degrees less that turn. Which way it turns
        # is the solver's, from where the part starts
        params["angle"] = 180 - math.degrees(math.atan2(F(r["sin"]), F(r["cos"])))
    return ("assembly.constraint.create", params)


def _components(build):
    """Before each new body of a recipe with a mate step: a component of the body's name
    (the fixed ones grounded), active while the steps on that body run."""
    mate = next((st for st in build if st["op"] == "mate"), None)
    if mate is None:
        return {}
    out, first = {}, True
    for k, st in enumerate(build):
        if st.get("mode") == "new" and st["op"] not in ("mate",):
            pre = [] if first else [{"command": "component.activate.parent", "params": {}}]
            pre.append({"command": "component.create", "params": {"name": st["name"],
                                                                   "grounded": st["name"] in mate["fixed"]}})
            out[k] = pre
            first = False
    return out


def script(build, bodies=(), signs=None):
    configured = _configured(build)
    comps = _components(build)
    cmds = [{"command": "parameters.add", "params": {"name": p, "expression": "%r mm" % v}}
            for fields in configured.values() for p, v in fields.values()]
    for k, st in enumerate(build):
        cmds += comps.get(k, [])
        if st["op"] == "configurations":
            cmds += [{"command": n, "params": p} for n, p in _config_commands(st, configured)]
            continue
        for name, params in commands(st, bodies, k, signs):
            for key, (p, _) in configured.get(st.get("name"), {}).items():
                params[key] = p
            cmds.append({"command": name, "params": params})
    return {"commands": cmds}


def first_error(text):
    for line in text.splitlines():
        if "error" in line.lower() or "panick" in line.lower():
            return line.strip()[:400]
    return text.strip()[:400]


# The tool's own report that every step ran and then a body it built could not be measured:
# "error: 1 body(s) could not be measured, so eval exits with status 1 (...)". A step's own
# error can say that something could not be measured too ("error: step 3 (solid.shell): ...
# its length across the side could not be measured to the kernel's stop ..."): that step
# refused, so only the report itself counts.
UNMEASURED = re.compile(r"^\s*error: \d+ body\(s\) could not be measured", re.M)


def classify(code, text):
    """(status, message) of an `eval` that exited with code `code` (not 0) and wrote `text`."""
    if UNMEASURED.search(text):
        # every step succeeded and the tool then failed to measure the body it built: the
        # status unmeasured (adapters/README.md), not a refusal
        return "unmeasured", first_error(text)
    if "panick" in text.lower() or code not in (1, 2):
        return "crash", first_error(text) or "exit %d" % code
    return "refused", first_error(text)


def run(cli, tmp, name, scr, timeout, extra=()):
    """(status, message, measurement, seconds) of one script, or of a file whose path is
    given in place of a script."""
    out = os.path.join(tmp, name + ".eval.json")
    if isinstance(scr, str):
        path = scr
    else:
        path = os.path.join(tmp, name + ".json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scr, f)
    t0 = time.perf_counter()
    try:
        p = subprocess.run([cli, "eval", path, "--json-out", out, "--quiet", *extra], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return "timeout", "no result in %d s" % timeout, None, time.perf_counter() - t0
    secs = time.perf_counter() - t0
    text = p.stderr + p.stdout
    if p.returncode != 0:
        status, msg = classify(p.returncode, text)
        return status, msg, None, secs
    try:
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return "crash", "exit 0 but no measurement", None, secs
    return "built", "", data, secs


def summarise(data, sheets=False):
    """The neutral measures from SolidCraft's measurement. With sheets in the recipe, only
    the closed bodies are solids: an open one is a sheet, and is neither counted nor checked."""
    bodies = data.get("bodies") or []
    tot = data.get("total") or {}
    names = [b.get("name") for b in bodies]
    if sheets:
        bodies = [b for b in bodies if b.get("closed")]
        vols = [b.get("volume_mm3") for b in bodies]
        tot = {"volume_mm3": sum(v for v in vols if v is not None) if bodies else 0.0,
               "area_mm2": sum(b.get("area_mm2") or 0.0 for b in bodies)}
        data = dict(data, body_count=len(bodies))
    obs = {"bodies": data.get("body_count", len(bodies)), "volume": tot.get("volume_mm3"), "area": tot.get("area_mm2")}
    vols = [b.get("volume_mm3") for b in bodies]
    if bodies and all(v for v in vols) and all(b.get("center_of_mass") for b in bodies):
        s = sum(vols)
        obs["centroid"] = [sum(v * b["center_of_mass"][i] for v, b in zip(vols, bodies)) / s for i in range(3)]
    if bodies and all(b.get("bbox") for b in bodies):
        obs["bbox"] = {"min": [min(b["bbox"]["min"][i] for b in bodies) for i in range(3)],
                       "max": [max(b["bbox"]["max"][i] for b in bodies) for i in range(3)]}
    obs["valid"] = all(b.get("closed", True) for b in bodies) and not tot.get("open_bodies_skipped")
    obs["names"] = names
    return obs


def write_step(cli, tmp, scr, timeout):
    """Run the script and write its bodies to a STEP file: (path or None, message, seconds)."""
    path = os.path.join(tmp, "filed.json")
    out = os.path.join(tmp, "filed.step")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scr, f)
    t0 = time.perf_counter()
    try:
        p = subprocess.run([cli, "run", path, "--out", out, "--quiet"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "no file in %d s" % timeout, time.perf_counter() - t0
    if p.returncode != 0 or not os.path.exists(out):
        return None, "the STEP file was not written: " + first_error(p.stderr + p.stdout), time.perf_counter() - t0
    return out, "", time.perf_counter() - t0


def _renamed(st, names):
    """A step on an imported body, with the recipe's body name replaced by the name the
    import gave it. resize_hole is checked as the face offset it becomes."""
    st = dict(st)
    if "body" in st:
        st["body"] = names.get(st["body"], st["body"])
    if st["op"] == "resize_hole":
        return {"op": "offset_face", "body": st["body"], "face": st["face"], "d": "0"}
    return st


def _results(cli, tmp, name, scr, timeout):
    """(replies, message, seconds) of a script run with --results."""
    path = os.path.join(tmp, name + ".json")
    out = os.path.join(tmp, name + ".out.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scr, f)
    t0 = time.perf_counter()
    try:
        p = subprocess.run([cli, "run", path, "--results", "--json-out", out, "--quiet"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, "no answer in %d s" % timeout, time.perf_counter() - t0
    secs = time.perf_counter() - t0
    try:
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        data = None
    replies = data.get("results", data) if isinstance(data, dict) else data
    if p.returncode != 0 or not isinstance(replies, list):
        return None, first_error(p.stderr + p.stdout) or "exit %d" % p.returncode, secs
    return replies, "", secs


def edit_imported(cli, tmp, step_file, after, timeout):
    """Read the STEP file into a new design (file.insert_step, every solid a body of its
    own) and run the steps that follow the round trip on what came back: (status,
    message, measurement, seconds, script). The bodies keep the recipe's names where the
    file gave them back; a single body takes the recipe's single name. A hole's new
    radius is a face offset of its wall by the old radius (inspect.measure of the face)
    less the new one."""
    cmds = [{"command": "file.insert_step", "params": {"path": step_file.replace(os.sep, "/"), "flatten": True}}]
    replies, msg, secs = _results(cli, tmp, "names", {"commands": cmds}, timeout)
    if replies is None:
        return "refused", msg, None, secs, None
    got = replies[0].get("bodies") or []
    wanted = {st["body"] for st in after if "body" in st}
    if wanted <= set(got):
        names = {}
    elif len(got) == 1 and len(wanted) == 1:
        names = {wanted.pop(): got[0]}
    else:
        return "refused", "the file came back as bodies %s" % got, None, secs, None
    for st in after:
        new = _renamed(st, names)
        if st["op"] == "resize_hole":
            ask = {"commands": cmds + [{"command": "inspect.measure", "params": {"items": [
                {"type": "face", "body": new["body"], "point": V(st["face"]["point"])}]}}]}
            replies, msg, s = _results(cli, tmp, "radius", ask, timeout)
            secs += s
            r0 = (replies or [{}])[-1].get("radius")
            if r0 is None:
                return "refused", msg or "the picked face has no radius", None, secs, None
            cmds.append({"command": "solid.offset_face", "params": {"faces": [V(st["face"]["point"])],
                                                                    "distance": r0 - F(st["r"]), "body": new["body"]}})
        else:
            name, params = command(new, ())
            cmds.append({"command": name, "params": params})
    scr = {"commands": cmds}
    status, msg, data, s = run(cli, tmp, "edited", scr, timeout)
    return status, msg, data, secs + s, scr


ASKS = {"inertia": ("assembly.mass_properties", {}), "interference": ("inspect.interference", {}),
        "clearance": ("inspect.clearance", {"clearance": 1000000})}


# questions asked of a finished body that this tool has no command for
NO_COMMAND = {"distance": "no command measures from a point in space to a body (inspect.measure takes "
                          "selections of the model only)",
              "section": "no command gives the area of a plane section (inspect.section only shows one)",
              "draft_angle": "no command reads a face's draft angle (inspect.draft only colours the faces)",
              "undercut": "no command counts undercut faces (inspect.draft only colours the faces)",
              "cut_length": "no command gives a frame's cut list (assembly.bom lists components, not members)"}


def mesh_measure(cli, tmp, scr, step, timeout):
    """The STL the program writes at the chord asked (run --out x.stl --chord c), measured
    by cadexact.mesh: ({mesh_volume, watertight}, message, seconds)."""
    path = os.path.join(tmp, "asked.json")
    out = os.path.join(tmp, "asked.stl")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scr, f)
    t0 = time.perf_counter()
    try:
        p = subprocess.run([cli, "run", path, "--out", out, "--chord", repr(F(step["chord"])), "--quiet"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {}, "no mesh in %d s" % timeout, time.perf_counter() - t0
    secs = time.perf_counter() - t0
    if p.returncode != 0 or not os.path.exists(out):
        return {}, first_error(p.stderr + p.stdout), secs
    m = _run.measure_mesh(out)
    if m.get("volume") is None:
        return {}, str(m.get("error")), secs
    return {"mesh_volume": m["volume"], "watertight": 1 if m.get("watertight") else 0}, "", secs


def _ask_commands(step, names=None):
    """The inspection commands for the measures a closing step asks for."""
    cmds = []
    if step["what"] == ["mesh"]:
        if step.get("format") != "stl":
            raise Unsupported("a %s mesh" % step.get("format"))
        return cmds
    for w in step["what"]:
        if w in NO_COMMAND:
            raise Unsupported(NO_COMMAND[w])
        if w in ASKS and step.get("bodies") and w in ("interference", "clearance"):
            a, b = step["bodies"]
            pair = {"bodies": [a], "against": [b]} if w == "interference" else {"pairs": [[a, b]]}
            cmds.append({"command": ASKS[w][0], "params": dict(ASKS[w][1], **pair)})
        elif w in ASKS:
            cmds.append({"command": ASKS[w][0], "params": ASKS[w][1]})
        elif w == "contains":
            cmds.append({"command": "inspect.classify_points", "params": {"body": step["body"],
                                                                         "points": [V(p) for p in step["points"]]}})
        elif w == "edge_length":
            cmds.append({"command": "inspect.measure", "params": {"items": [
                {"type": "edge", "body": step["body"], "point": V(step["edge"]["point"])}]}})
        elif w == "compare":
            a, b = step["bodies"]
            cmds.append({"command": "inspect.compare", "params": {"a": a, "b": b}})
        elif w == "min_thickness":
            cmds.append({"command": "inspect.thickness", "params": {"min": "1 mm"}})
        elif w == "curvature":
            cmds.append({"command": "inspect.minimum_radius", "params": {"faces": [V(step["face"]["point"])]}})
        elif w == "face_area":
            for f in step["faces"]:
                cmds.append({"command": "inspect.measure", "params": {"items": [
                    {"type": "face", "body": step["body"], "point": V(f["point"])}]}})
        elif w == "flat_area":
            cmds.append({"command": "sheet.flat_pattern", "params": {"body": step["body"]}})
        elif w == "topology":
            # the bodies' own topology counts (inspect.measure's kernel block), then each face's
            # loops (inspect.face_kernel_info): Euler-Poincare gives the genus (adapters/README.md)
            cmds.append({"command": "inspect.measure", "params": {}})
            for name, faces in (names or {}).items():
                for f in range(faces):
                    cmds.append({"command": "inspect.face_kernel_info", "params": {"body": name, "face": f}})
        else:
            raise Unsupported("no command for the measure %r" % w)
    return cmds


def _outline_area(flat):
    """The area of a flat pattern's outline (sheet.flat_pattern's `outline`: one loop of
    points here, with no cut-outs), by the shoelace formula on the program's own points."""
    loops = flat.get("outline") or []
    if len(loops) != 1 or flat.get("cutout_shapes") or len(loops[0]) < 3:
        return None
    pts = loops[0]
    return abs(sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))) / 2


def _topology(replies):
    """solids, voids and genus from the kernel's counts: per body V - E + F - (L - F) = 2 (S - G)."""
    m = replies[0]
    loops = [r.get("loops") for r in replies[1:]]
    if any(not isinstance(l, int) for l in loops):
        return None
    bodies = m.get("bodies") or []
    voids = genus2 = 0
    k = 0
    for b in bodies:
        kn = b["kernel"]
        L = sum(loops[k:k + kn["faces"]])
        k += kn["faces"]
        chi = kn["vertices"] - kn["edges"] + kn["faces"] - (L - kn["faces"])
        voids += kn["shells"] - 1
        genus2 += 2 * kn["shells"] - chi
    if genus2 % 2:
        return None
    return {"solids": len(bodies), "voids": voids, "genus": genus2 // 2}


def measures(cli, tmp, scr, step, timeout):
    """The measures a closing step asks for: ({name: value}, message, seconds). The script is
    run once more with one inspection command per measure, and their replies are read."""
    what = step["what"]
    if what == ["mesh"]:
        return mesh_measure(cli, tmp, scr, step, timeout)
    names = None
    secs0 = 0.0
    if "topology" in what:
        st, msg, data, secs0 = run(cli, tmp, "count", scr, timeout)
        if st != "built":
            return {}, msg, secs0
        names = {b["name"]: b["kernel"]["faces"] for b in data.get("bodies") or []}
    cmds = _ask_commands(step, names)
    path = os.path.join(tmp, "ask.json")
    out = os.path.join(tmp, "ask.out.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"commands": scr["commands"] + cmds}, f)
    t0 = time.perf_counter()
    try:
        p = subprocess.run([cli, "run", path, "--results", "--json-out", out, "--quiet"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {}, "no measure in %d s" % timeout, time.perf_counter() - t0
    secs = time.perf_counter() - t0 + secs0
    try:
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return {}, first_error(p.stderr + p.stdout), secs
    replies = data.get("results", data) if isinstance(data, dict) else data
    if p.returncode != 0 or not isinstance(replies, list) or len(replies) < len(cmds):
        return {}, first_error(p.stderr + p.stdout) or "the measure was not reported", secs
    if "topology" in what:
        t = _topology(replies[-len(cmds):])
        if t is None:
            return {}, "the face loops were not reported", secs
        return t, "", secs
    if "contains" in what:
        rows = replies[-1].get("results") or []
        return {"contains.%d" % k: r.get("class") for k, r in enumerate(rows)}, "", secs
    if "flat_area" in what:
        a = _outline_area(replies[-1])
        if a is None:
            return {}, "the flat pattern's outline is not one loop", secs
        return {"flat_area": a}, "", secs
    if "compare" in what:
        # the regions inspect.compare finds, each measured by an exact cut (measured_by
        # "boolean"): their volumes summed by side; no region on a side is nothing there
        r = replies[-1]
        got = {"only_a": 0.0, "only_b": 0.0}
        for reg in r.get("regions") or []:
            if reg.get("measured_by") != "boolean" or reg.get("volume_mm3") is None:
                return {}, "a region not measured exactly (%s)" % reg.get("measured_by"), secs
            got["only_a" if reg.get("side") == "only_in_a" else "only_b"] += reg["volume_mm3"]
        return got, "", secs
    if "min_thickness" in what:
        r = replies[-1]
        rows = [b for b in r.get("bodies") or [] if b.get("body") == step["body"]]
        if len(rows) != 1 or rows[0].get("unmeasured") or not (rows[0].get("thinnest") or {}).get("thickness"):
            return {}, "no thinnest wall reported for %s" % step["body"], secs
        return {"min_thickness": rows[0]["thinnest"]["thickness"]}, "", secs
    if "curvature" in what:
        r = replies[-1]
        items = r.get("items") or []
        if len(items) != 1 or not items[0].get("min_radius"):
            return {}, "no radius of curvature reported for the picked face", secs
        return {"curvature": 1.0 / items[0]["min_radius"]}, "", secs
    if "face_area" in what:
        got = {}
        for k, r in enumerate(replies[-len(cmds):]):
            items = r.get("items") or []
            if len(items) != 1 or items[0].get("area_mm2") is None:
                return {}, "no area for the face picked at %s" % step["faces"][k]["point"], secs
            got["face_area.%d" % k] = items[0]["area_mm2"]
        return got, "", secs
    if "edge_length" in what:
        items = replies[-1].get("items") or []
        if len(items) != 1 or items[0].get("length_mm") is None:
            return {}, "no length for the picked edge", secs
        return {"edge_length": items[0]["length_mm"]}, "", secs
    got, note = {}, ""
    for w, r in zip(what, replies[-len(cmds):]):
        if w == "inertia":
            groups = r.get("groups") or []
            parts = [b for o in r.get("occurrences") or [] for b in o.get("bodies") or []]
            if len(groups) != 1 or len(parts) != 1:
                return {}, "mass properties of %d groups and %d bodies" % (len(groups), len(parts)), secs
            t = groups[0]["mass"]["inertia_world_kg_mm2"]         # about the centre of mass, for the body's density
            rho = parts[0]["density_g_cm3"] * 1e-6                  # kg per mm^3
            got.update(ixx=t[0][0] / rho, iyy=t[1][1] / rho, izz=t[2][2] / rho,
                       pxy=-t[0][1] / rho, pyz=-t[1][2] / rho, pzx=-t[2][0] / rho)
        elif w == "interference":
            if r.get("unchecked") or r.get("budget_exceeded") or r.get("truncated"):
                why = "; ".join(str(u.get("reason")) for u in r.get("unchecked") or [])
                return {}, "the interference check left the pair unchecked: " + (why or "out of time"), secs
            got["interference"] = sum(i["volume_mm3"] for i in r.get("interferences") or [])
        elif w == "clearance":
            # a pair whose overlap could not be worked out may still come with a distance
            rows = (r.get("near") or []) + [u for u in r.get("unchecked") or [] if u.get("distance_mm") is not None]
            if r.get("overlaps"):
                got["clearance"] = 0.0
            elif rows:
                got["clearance"] = min(n["distance_mm"] for n in rows)
                if any(n.get("exact") is False for n in rows):
                    note = "the distance was measured on the meshes"
            else:
                why = "; ".join(str(u.get("reason")) for u in r.get("unchecked") or [])
                return {}, "no distance between the bodies was reported" + (": " + why if why else ""), secs
    return got, note, secs


def scrub(msg, workdir):
    """The message without the adapter's own working folder: `<workdir>/item-xxxx/` is cut
    out, so a file the program names is left as its bare name."""
    seps = ("/", chr(92))
    while workdir and workdir in msg:
        i = msg.index(workdir)
        j = i + len(workdir)
        while j < len(msg) and msg[j] in seps:
            j += 1
        if msg.startswith("item-", j):
            ends = [msg.find(c, j) for c in seps if msg.find(c, j) != -1]
            j = (min(ends) + 1) if ends else len(msg)
        msg = msg[:i] + msg[j:]
    return msg


def observe(cli, version, item, opts, workdir):
    obs = _observe(cli, version, item, opts, workdir)
    if isinstance(obs.get("message"), str):
        obs["message"] = scrub(obs["message"], workdir)
        if obs.get("status") == "refused" and "unknown command" in obs["message"]:
            obs["status"] = "unsupported"       # this version has no such command: not a refusal
    return obs


def write_stl(path, st):
    """The recipe's mesh as an ASCII STL file (each triangle as given, counter-clockwise
    seen from outside)."""
    v = [V(p) for p in st["vertices"]]
    with open(path, "w", encoding="ascii") as f:
        f.write("solid %s\n" % st["name"])
        for tri in st["triangles"]:
            f.write(" facet normal 0 0 0\n  outer loop\n")
            for i in tri:
                f.write("   vertex %r %r %r\n" % tuple(v[int(i)]))
            f.write("  endloop\n endfacet\n")
        f.write("endsolid %s\n" % st["name"])


def _meshes(build, tmp):
    """The recipe with each mesh_solid step's triangles written to a file in tmp."""
    out = []
    for st in build:
        if st["op"] == "mesh_solid":
            path = os.path.join(tmp, st["name"] + ".stl")
            write_stl(path, st)
            st = dict(st, _path=path.replace(chr(92), "/"))
        out.append(st)
    return out


def _observe(cli, version, item, opts, workdir):
    tmp = tempfile.mkdtemp(prefix="item-", dir=workdir)
    obs = {"id": item["id"], "adapter": "solidcraft", "version": version}
    try:
        build = _meshes(item["build"], tmp)
        asked = build[-1] if build and build[-1]["op"] == "measure" else None
        steps = build[:-1] if asked else build
        # a save in the native format and a reopen, as the last step: run --save, then eval the file
        saved = bool(steps) and steps[-1]["op"] == "save_reopen"
        if saved:
            steps = steps[:-1]
        # a round trip may be followed by steps that act on what came back
        rt = next((k for k, st in enumerate(steps) if st["op"] == "roundtrip"), None)
        filed = rt is not None
        after = steps[rt + 1:] if filed else []
        if filed:
            fmt = steps[rt].get("format", "step")
            if fmt != "step":
                obs.update(status="unsupported", message="SolidCraft writes no %s file (file.export has no such "
                                                         "format)" % fmt.upper())
                return obs
            if steps[rt].get("unit", "mm") != "mm":
                obs.update(status="unsupported", message="file.export_step takes no length unit")
                return obs
            steps = steps[:rt]
            try:
                for st in after:
                    command(_renamed(st, {}), ())     # a step this tool has no command for: unsupported
            except Unsupported as e:
                obs.update(status="unsupported", message=str(e))
                return obs
        moved = steps and steps[-1]["op"] == "move"
        sheets = any(st["op"] in SHEET_OPS for st in steps)
        signs = {}
        try:
            head = script(steps[:-1] if moved else steps)
            if asked:
                _ask_commands(asked, {})            # a question this tool cannot ask: unsupported
            if any(st["op"] == "mate" for st in steps):
                signs, why = probe_mates(cli, tmp, steps, opts.timeout)
                if signs is None:
                    obs.update(status="refused", message=why)
                    return obs
                head = script(steps[:-1] if moved else steps, (), signs)
            if any(st["op"] in SIDED for st in steps):
                signs, why = probe_sides(cli, tmp, steps, opts.timeout)
                if signs is None:
                    obs.update(status="refused", message=why)
                    return obs
                head = script(steps[:-1] if moved else steps, (), signs)
        except Unsupported as e:
            obs.update(status="unsupported", message=str(e))
            return obs
        scr = head
        status, msg, data, secs = run(cli, tmp, "head", head, opts.timeout)
        total = secs
        if status == "built" and moved:
            # the move needs the names of the bodies the steps before it made
            names = summarise(data, sheets)["names"]
            if names:
                scr = script(steps, names, signs)
                status, msg, data, secs = run(cli, tmp, "full", scr, opts.timeout)
                total += secs
        if status == "built" and saved:
            design = os.path.join(tmp, "saved.sc")
            path = os.path.join(tmp, "saved.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(scr, f)
            t0 = time.perf_counter()
            p = subprocess.run([cli, "run", path, "--save", design, "--quiet"], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=opts.timeout)
            total += time.perf_counter() - t0
            if p.returncode != 0 or not os.path.exists(design):
                status, msg = "refused", "the design was not saved: " + first_error(p.stderr + p.stdout)
            else:
                status, msg, data, secs = run(cli, tmp, "reopened", design, opts.timeout)
                total += secs
        before = (data.get("total") or {}).get("volume_mm3") if status == "built" else None
        step_file = None
        if status == "built" and filed:
            # written to a STEP file by one process, read back and measured by another
            step_file, msg, secs = write_step(cli, tmp, scr, opts.timeout)
            total += secs
            if step_file is None:
                status = "refused"
            elif after:
                status, msg, data, secs, scr = edit_imported(cli, tmp, step_file, after, opts.timeout)
                total += secs
                step_file = None
            else:
                status, msg, data, secs = run(cli, tmp, "back", step_file, opts.timeout)
                total += secs
        obs.update(status=status, message=msg, seconds=round(total, 3))
        if status != "built":
            return obs
        s = summarise(data, sheets)
        s.pop("names")
        obs.update(s)
        if asked:
            got, msg, secs = measures(cli, tmp, scr, asked, opts.timeout)
            obs["seconds"] = round(total + secs, 3)
            if got:
                obs["measures"] = got
                obs["message"] = msg
            else:
                # the bodies are built and the program gives no answer to the question asked
                obs.update(status="refused", message="the measure failed: " + msg)
                return obs
        if opts.stages and len(steps) > 1:
            stages = []
            for k in range(1, len(steps)):
                if steps[k - 1]["op"] == "move":
                    break
                st, _, d, _ = run(cli, tmp, "stage%d" % k, script(steps[:k], (), signs), opts.timeout)
                stages.append((d.get("total") or {}).get("volume_mm3") if st == "built" else None)
            obs["stage_volumes"] = stages + ([before] if filed else []) + [obs.get("volume")]
        if opts.mesh and obs["bodies"]:
            obs["mesh"] = export_mesh(cli, tmp, scr, obs, opts, step_file)
        return obs
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def export_mesh(cli, tmp, scr, obs, opts, step_file=None):
    """The program's own mesh of what the script builds, or of the bodies in a STEP file."""
    path = step_file or os.path.join(tmp, "mesh.json")
    out = os.path.join(tmp, "mesh.obj")
    if not step_file:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scr, f)
    # a chord of 1e-4 of the body's size, never under the 0.001 mm the tool allows
    size = 1.0
    if obs.get("bbox"):
        size = max(obs["bbox"]["max"][i] - obs["bbox"]["min"][i] for i in range(3))
    chord = min(1000.0, max(0.001, size * 1e-4))
    try:
        p = subprocess.run([cli, "run", path, "--out", out, "--chord", repr(chord), "--quiet"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=opts.timeout)
    except subprocess.TimeoutExpired:
        return {"error": "no mesh in %d s" % opts.timeout}
    if p.returncode != 0 or not os.path.exists(out):
        return {"error": first_error(p.stderr + p.stdout)}
    m = _run.measure_mesh(out)
    m["chord"] = chord
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cli", required=True)
    ap.add_argument("--items", default=os.path.join(ROOT, "corpus", "items.jsonl"))
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=4)
    _run.add_arguments(ap)
    ap.add_argument("--mesh", action="store_true", help="also export a mesh of each body and measure it")
    ap.add_argument("--stages", action="store_true", help="also measure the volume after every step")
    ap.add_argument("--timeout", type=int, default=120)
    opts = ap.parse_args()
    version = subprocess.run([opts.cli, "--version"], capture_output=True, text=True).stdout.strip() or "unknown"
    with open(opts.items, encoding="utf-8") as f:
        items = [json.loads(l) for l in f]
    order = [i["id"] for i in items]
    items = _run.select(items, opts)
    out = opts.out or os.path.join(ROOT, "results", "solidcraft-%s.jsonl" % version.split()[-1])
    workdir = tempfile.mkdtemp(prefix="cadexact-solidcraft-")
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
