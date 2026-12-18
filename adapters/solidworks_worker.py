"""Build corpus recipes in SOLIDWORKS and write down what happened.

Started by adapters/solidworks.py with a Python that has pywin32. It reads one JSON object per
line on its standard input and answers each with one line on its standard output. An item
carries the item's id and build recipe and nothing else (adapters/README.md). Every item is
built in a new part document, which is closed without saving.

The recipe is turned into the commands a SOLIDWORKS user would use, through the COM API:
  box, cylinder                  a sketch on a plane (a principal plane or a plane offset from
                                 one; for an oblique axis, a plane normal to a 3D sketch line)
                                 and Extruded Boss/Base or Extruded Cut
  cone, sphere, torus            a sketched profile and a centerline, Revolved Boss/Base or
                                 Revolved Cut
  join, cut                      Merge result, or the cut, with Feature Scope set to the target
  intersect                      the shape as a body of its own, then Combine (Common) with the
                                 target
  fillet, chamfer, shell, draft  Fillet (constant radius, tangent propagation off), Chamfer
                                 (distance-distance, the distances in the order that puts d1 on
                                 the d1 face by SOLIDWORKS's convention), Shell, Draft (neutral
                                 plane)
  offset_face, move_face         Move Face (Offset, Translate)
  delete_face                    Delete Face (Delete and Patch) of each picked face, whole
  hole                           Hole Wizard (Hole, Counterbore, Countersink; flat bottom or a
                                 90 degree drill angle), placed where its face is picked
  pattern_linear, _circular      Linear Pattern (one or two directions, each the normal of a
                                 principal plane, or for an oblique one of a plane normal to a
                                 3D sketch line), Circular Pattern of the feature
  mirror, split, scale           Mirror (bodies), Split, Scale (about the origin, or about a
                                 coordinate system at the point)
  vertex_chamfer                 Chamfer (vertex)
  extrude, revolve, sweep, loft  Extruded and Revolved Boss/Cut, Swept Boss/Base (the section
                                 on a plane normal to the path at its start), Lofted Boss/Base
                                 (each profile picked at its first point)
  move                           Move/Copy Body: one rotation about the origin, then one
                                 translation (one feature cannot hold both)
  roundtrip                      Save As STEP or IGES (in inches: the part's length unit set to
                                 inches first), close, open the file
  sheet_patch, sheet_extrude,    Planar Surface; Extruded, Revolved, Lofted, Swept and Offset
  _revolve, _loft, _sweep,       Surface; Knit Surface (tolerance 0.00001 mm, a solid when it
  _offset, stitch, thicken       closes); Thicken (both sides: half the thickness each side)
  sheet_extend, sheet_trim       Extend Surface (same surface, by distance); Trim Surface
                                 (standard, one tool at a time: the tool's face copied by Offset
                                 Surface 0 and continued by Extend Surface, the piece kept
                                 selected at the keep point, the copy then deleted)
  helix_sweep                    Helix/Spiral (pitch and revolutions), then Swept Boss/Base or
                                 Swept Cut along it, twist Follow Path
  edit, configurations           the step's own sketch dimensioned (driving dimensions, with the
                                 relations that keep its shape) and its depth, the values set,
                                 rebuilt; Add Configuration per row, its values set in it alone,
                                 then the rows made active in turn
  undo, save_reopen              Edit > Undo, each recipe step recorded as one undo object; Save
                                 As a part, close, open
  std_hole                       Hole Wizard, ISO, no diameter given: Hole, Screw Clearances (fit
                                 Close, Normal, Loose); Straight Tap, Tapped hole, as its dialog
                                 starts (the tap drill's bore, the thread cosmetic)
  resize_hole                    Move Face (Offset) of the wall, whole, by its old radius (its
                                 cylinder's) less r
  chamfer_angle                  Chamfer (angle-distance; Flip direction when SOLIDWORKS's
                                 convention would put d on the other face)
  fillet_variable, full_round    Fillet (variable size, straight transition), Fillet (full round)
  split_face                     Split Line (projection, one direction)
  mesh_solid                     the triangles written to an ASCII STL file, opened with the STL
                                 import set to a solid body
  sheet_base, sheet_flange       Base Flange/Tab (bend radius, K-factor); Edge Flange (Bend from
                                 Virtual Sharp, its length from the Outer Virtual Sharp)
  measure                        Mass Properties (inertia); the volume of the intersection of
                                 temporary copies of the two bodies (interference);
                                 IModelDoc2.ClosestDistance between them, or 0 when that
                                 intersection has volume (clearance); and for corpus 0.6.0:
                                 topology from the bodies' own vertex, edge, face, loop and shell
                                 counts; distance by Measure (arcs and circles at their minimum
                                 distance); section by an Intersection Curve
                                 sketch and Section Properties; edge length by Measure; face area;
                                 curvature from ISurface.EvaluateAtPoint; an STL file of the
                                 part (mesh); the flattened body's face (Flat-Pattern, flat area)
Edges, faces and vertices are picked by the nearest entity within a quarter of the pick's
margin; for an edge, with any other no more than 0.0001 farther (the pieces of an edge split at
the point). A face that a step deletes or moves is taken whole: with the faces it shares an edge
and a surface with (SOLIDWORKS's import keeps a hole's wall as two half cylinders). Volumes, areas and centres of mass are SOLIDWORKS' Mass Properties at its higher
accuracy level, the box comes from IBody2.GetExtremePoint and `valid` from IBody2.Check3. Mass
Properties that raise an error while SOLIDWORKS runs, or give a volume that is not finite, make
the row unmeasured, in SOLIDWORKS's words (adapters/README.md); a stage whose volume they cannot
give is null among the stage volumes.
"""
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
import types

import pythoncom
import pywintypes
import win32com.client
import win32com.client.dynamic
from win32com.client import VARIANT, gencache

# Every object late-bound: a cached makepy wrapper would change how out-parameters are passed.
gencache.GetClassForCLSID = lambda clsid: None

M = 1e-3                       # the recipe is in millimetres, the API in metres
PROBE = 1e-4                   # mm: the pieces of an edge split at the picked point are all taken
NULLDISP = VARIANT(pythoncom.VT_DISPATCH, None)
swDefaultTemplatePart, swDocPART, swSolidBody = 8, 1, 0
swEndCondBlind, swEndCondThroughAll = 0, 1
SWBODYINTERSECT, swBodyOperationNoIntersect = 15901, 1067
swRefPlaneDistance, swRefPlanePerpendicular, swRefPlaneCoincident, swRefPlaneFlip = 8, 2, 4, 256
swFmFillet, swConstRadiusFillet = 1, 0
swChamferDistanceDistance, swChamferVertex = 2, 3
swFeatureChamferFlipDirection = 1
swWzdCounterBore, swWzdCounterSink, swWzdHole = 0, 1, 2
swStandardAnsiMetric = 1
swAnsiMetricSocketHeadCapScrew, swAnsiMetricFlatHead82, swAnsiMetricDrillSizes = 33, 36, 39
swMoveFaceTypeOffset, swMoveFaceTypeTranslate = 0, 1
swScaleAboutOrigin, swScaleAboutCoordinateSystem = 1, 2
swMassPropertyAccuracyLevel_Higher = 2
swSelFACES = 2
swSaveAsOptions_Silent, swSaveAsOptions_Copy = 1, 2
swHelixDefinedByPitchAndRevolution, swTwistControlFollowPath = 0, 0
swSkOffsetNoCaps, swSkOffsetMakeOrigConstruction = 0, 1
swStandardISO, swStandardISOScrewClearances, swStandardISOTappedHole = 8, 144, 147      # Hole Wizard
swWzdTap, swFmHoleWzd = 4, 25
swImportStlVrmlModelType, swImportStlVrmlUnits, swImportStlVrmlModelType_Solid, swMM = 208, 210, 2, 0
swVrmlStlImportAsPSMesh, swVrmlStlImportSegmented = 679, 682
swBendAllowanceKFactor, swSheetMetalReliefTear, swFlangeOffsetBlind = 2, 2, 1
swInsertEdgeFlangeUseDefaultRadius, swInsertEdgeFlangeUseDefaultRelief = 1, 128
swFlangePositionTypeBendSharp, swFlangeDimTypeOuterVirtualSharp = 5, 1
swMeasureArcCircle_MinimumDistance = 1
swChamferAngleDistance, swFullRoundFillet = 1, 3
swFullRoundFilletSet1, swFullRoundFilletCenterSet, swFullRoundFilletSet2 = 3, 4, 5     # swSimpleFilletWhichFaces_e
swFeatureFilletVarRadiusType, swFeatureFilletType_VariableRadius = 4, 1
swScrewClearanceClose, swScrewClearanceNormal, swScrewClearanceLoose = 0, 1, 2
swSetValue_InAllConfigurations, swOpenDocOptions_Silent = 2, 1
swInputDimValOnCreate, swSetValue_InThisConfiguration = 10, 1
swDiameterDimension = 6         # swDimensionType_e
swOverConstrained, swNoSolution, swInvalidSolution = 4, 5, 6       # swConstrainedStatus_e
swUnitsLinear, swINCHES = 47, 3      # swUserPreferenceIntegerValue_e, swLengthUnit_e
swWindowMinimized = 2           # swWindowState_e: Normal 0, Maximized 1, Minimized 2
MARK_SCOPE, MARK_PROFILE, MARK_PATH, MARK_SEED, MARK_DIR, MARK_DIR2 = 8, 1, 4, 4, 1, 2
MARK_REVOLVE_SCOPE = 1          # FeatureRevolve2 takes its feature-scope bodies with mark 1, the extrusions with 8
MARK_MIRROR_PLANE, MARK_MIRROR_BODY = 2, 256
DEAD = {-2147417848, -2147023174, -2147023170, -2147417851, -2147418113}   # RPC: SOLIDWORKS is gone
AXES = {"+x": (1.0, 0.0, 0.0), "+y": (0.0, 1.0, 0.0), "+z": (0.0, 0.0, 1.0)}


class Unsupported(Exception):
    pass


class Refused(Exception):
    pass


# ------------------------------------------------------------------ small things
def F(x):
    return float(x)


def P(p):
    return [float(c) for c in p]


def add(a, b, s=1.0):
    return [a[i] + s * b[i] for i in range(3)]


def dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def unit(a):
    n = math.sqrt(dot(a, a))
    if n == 0:
        raise Refused("a direction of length 0")
    return [c / n for c in a]


def aligned(n):
    """The index of the axis a unit vector lies along, or None."""
    for k in range(3):
        if abs(abs(n[k]) - 1.0) < 1e-12 and all(abs(n[j]) < 1e-12 for j in range(3) if j != k):
            return k
    return None


def gone(ses):
    """SOLIDWORKS has quit. A call to a SOLIDWORKS that has gone can come out of win32com as an AttributeError, its
    RPC error lost, so the process and SOLIDWORKS itself are asked here."""
    if ses is None:
        return False
    import ctypes
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x00100000 | 0x1000, False, ses.pid)    # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return True
    try:
        if k.WaitForSingleObject(h, 0) != 0x102:            # not WAIT_TIMEOUT: the process has ended
            return True
    finally:
        k.CloseHandle(h)
    try:
        ses.sw._oleobj_.GetIDsOfNames(0, "RevisionNumber")
        return False
    except pywintypes.com_error as e:
        return e.hresult in DEAD
    except Exception:
        return False


def g(obj, name, *args):
    """A member of a late-bound object: SOLIDWORKS' methods without arguments come out as properties."""
    v = getattr(obj, name)
    return v(*args) if isinstance(v, types.MethodType) else v


def method(obj, name):
    try:
        obj._FlagAsMethod(name)
    except Exception:
        pass
    return getattr(obj, name)


def safe(f, default=None):
    try:
        return f()
    except Exception:
        return default


def darr(vals):
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(v) for v in vals])


def oarr(objs):
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, list(objs))


BLANK = {pythoncom.VT_I4: 0, pythoncom.VT_BOOL: False, pythoncom.VT_BSTR: "", pythoncom.VT_VARIANT: None,
         pythoncom.VT_R8: 0.0}


def outcall(obj, name, args, kinds):
    """Call a method whose last parameters are out-parameters: (its return value, [their values])."""
    refs = [VARIANT(pythoncom.VT_BYREF | k, BLANK[k]) for k in kinds]
    r = method(obj, name)(*(list(args) + refs))
    return r, [x.value for x in refs]


def is_feature(obj):
    return safe(lambda: g(obj, "GetTypeName2")) is not None


def fmt(p):
    return "(%s)" % ", ".join("%.10g" % c for c in p)


# ------------------------------------------------------------------ the session
class Session:
    """The running SOLIDWORKS (started if asked and none runs), and what this process opened in it."""

    def __init__(self, start=False, progid="SldWorks.Application", own_file=None):
        pythoncom.CoInitialize()
        try:
            o = pythoncom.GetActiveObject("SldWorks.Application")
            self.sw = win32com.client.dynamic.Dispatch(o.QueryInterface(pythoncom.IID_IDispatch))
        except pythoncom.com_error:
            if not start:
                raise RuntimeError("SOLIDWORKS is not running")
            self.sw = win32com.client.dynamic.Dispatch(progid)
            self.sw.Visible = True
            self.sw.UserControl = True
            t0 = time.time()
            while not safe(lambda: g(self.sw, "StartupProcessCompleted"), False) and time.time() - t0 < 300:
                time.sleep(2)
        self.mu = g(self.sw, "GetMathUtility")
        self.pid = int(g(self.sw, "GetProcessID"))
        self.tmp = tempfile.mkdtemp(prefix="cadexact-sw-")
        self.mine = set()
        self.own_file = own_file
        self._enums = {}

    def note(self, title, opened):
        """Keep the titles of the documents this adapter has open, and the SOLIDWORKS they are open in, in a file
        the runner reads if this process dies."""
        (self.mine.add if opened else self.mine.discard)(title)
        if self.own_file:
            with open(self.own_file, "w", encoding="utf-8") as f:
                json.dump({"pid": self.pid, "titles": sorted(self.mine)}, f)

    def version(self):
        """'2027-sp0.0' from ISldWorks.RevisionNumber '35.0.0' (major 35 is 2027)."""
        major, sp, sub = (int(x) for x in str(g(self.sw, "RevisionNumber")).split(".")[:3])
        return "%d-sp%d.%d" % (1992 + major, sp, sub)

    def docs(self):
        return [str(g(d, "GetTitle")) for d in list(g(self.sw, "GetDocuments") or [])]

    def messages(self):
        """ISldWorks.GetErrorMessages: the session's pending messages (cleared once read), without the document
        headers ('Part3 - Rebuild Errors')."""
        try:
            _, (texts, _ids, _types) = outcall(self.sw, "GetErrorMessages", [],
                                               [pythoncom.VT_VARIANT, pythoncom.VT_VARIANT, pythoncom.VT_VARIANT])
        except Exception:
            return []
        texts = [texts] if isinstance(texts, str) else list(texts or [])
        lines = [x.strip() for m in texts for x in str(m or "").replace("\r\n", "\n").split("\n") if x.strip()]
        return [x for x in lines if not re.search(r" - Rebuild (Errors|Warnings)$", x)]

    def enum_name(self, enum, code):
        if enum not in self._enums:
            names = {}
            try:
                tlb = pythoncom.LoadTypeLib(os.path.join(g(self.sw, "GetExecutablePath"), "swconst.tlb"))
                for i in range(tlb.GetTypeInfoCount()):
                    if tlb.GetDocumentation(i)[0] == enum:
                        ti = tlb.GetTypeInfo(i)
                        for j in range(ti.GetTypeAttr().cVars):
                            vd = ti.GetVarDesc(j)
                            names[vd.value] = ti.GetDocumentation(vd.memid)[0]
            except Exception:
                pass
            self._enums[enum] = names
        return self._enums[enum].get(code, "%s %s" % (enum, code))

    def apply(self, xf, p):
        """A point (m) through an IMathTransform."""
        pt = method(self.mu, "CreatePoint")(darr(p))
        return list(method(pt, "MultiplyTransform")(xf).ArrayData)


# ------------------------------------------------------------------ one part document
class Sketch:
    """A 2D sketch on a plane; points are given in model millimetres."""

    def __init__(self, model, plane):
        self.m, doc, skm = model, model.doc, model.skm
        doc.ClearSelection2(True)
        if not plane.Select2(False, 0):
            raise Refused("Sketch: the plane could not be selected")
        skm.InsertSketch(True)
        self.sk = g(doc, "GetActiveSketch2")
        if self.sk is None:
            raise Refused("Sketch: SOLIDWORKS opened no sketch on the plane")
        self.xf = self.sk.ModelToSketchTransform
        inv = method(self.xf, "Inverse")()
        o, z = model.ses.apply(inv, [0.0, 0.0, 0.0]), model.ses.apply(inv, [0.0, 0.0, 1.0])
        self.normal = unit([z[i] - o[i] for i in range(3)])
        skm.AddToDB = True
        skm.DisplayWhenAdded = False

    def uv(self, p):
        q = self.m.ses.apply(self.xf, [c * M for c in p])
        return q[0], q[1]

    def _made(self, s, what):
        if s is None:
            raise Refused("Sketch: SOLIDWORKS made no %s" % what)
        return s

    def line(self, a, b, construction=False):
        (x1, y1), (x2, y2) = self.uv(a), self.uv(b)
        f = self.m.skm.CreateCenterLine if construction else self.m.skm.CreateLine
        return self._made(f(x1, y1, 0.0, x2, y2, 0.0), "line from %s to %s" % (fmt(a), fmt(b)))

    def polygon(self, pts):
        return [self.line(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]

    def circle(self, c, r):
        x, y = self.uv(c)
        return self._made(self.m.skm.CreateCircleByRadius(x, y, 0.0, r * M), "circle of radius %.10g" % r)

    def arc(self, a, b, mid):
        (x1, y1), (x2, y2), (x3, y3) = self.uv(a), self.uv(b), self.uv(mid)
        return self._made(self.m.skm.Create3PointArc(x1, y1, 0.0, x2, y2, 0.0, x3, y3, 0.0),
                          "arc from %s to %s" % (fmt(a), fmt(b)))

    def point(self, p):
        x, y = self.uv(p)
        return self._made(self.m.skm.CreatePoint(x, y, 0.0), "point at %s" % fmt(p))

    def close(self):
        skm = self.m.skm
        skm.AddToDB = False
        skm.DisplayWhenAdded = True
        skm.InsertSketch(True)
        return self.m.last()


def frame(pl):
    """A recipe plane's origin, x, y and normal: y is normal x x."""
    o, x, n = P(pl["point"]), unit(P(pl["x"])), unit(P(pl["normal"]))
    return o, x, cross(n, x), n


def on(fr, uv):
    return [fr[0][i] + fr[1][i] * F(uv[0]) + fr[2][i] * F(uv[1]) for i in range(3)]


class Model:
    def __init__(self, ses):
        self.ses, self.sw = ses, ses.sw
        tpl = self.sw.GetUserPreferenceStringValue(swDefaultTemplatePart)
        doc = self.sw.NewDocument(tpl, 0, 0.0, 0.0)
        if doc is None or g(doc, "GetType") != swDocPART:
            raise RuntimeError("SOLIDWORKS made no part document")
        self.doc = None
        self.attach(doc)
        self.feats = {}
        self.recipe, self.driven = {}, {}           # the named steps, and the dimensions that drive them (edits)

    def attach(self, doc):
        self.doc = doc
        self.ses.note(str(g(doc, "GetTitle")), True)
        safe(lambda: setattr(doc, "ShowFeatureErrorDialog", False))
        self.ext, self.fm, self.skm = doc.Extension, doc.FeatureManager, doc.SketchManager
        view = safe(lambda: g(doc, "ActiveView"))
        if view is not None:
            safe(lambda: setattr(view, "EnableGraphicsUpdate", False))
        safe(lambda: setattr(self.fm, "EnableFeatureTree", False))
        safe(lambda: setattr(self.fm, "EnableFeatureTreeWindow", False))
        self.planes, self.cache, self.alias = {}, {}, {}
        f = g(doc, "FirstFeature")
        while f is not None and len(self.planes) < 3:
            if g(f, "GetTypeName2") == "RefPlane":
                n = self.plane_normal(f)
                k = max(range(3), key=lambda i: abs(n[i]))
                self.planes[k] = f
            f = g(f, "GetNextFeature")
        if len(self.planes) != 3:
            raise RuntimeError("the part template has no three principal planes")

    def close(self):
        if self.doc is not None:
            title = str(g(self.doc, "GetTitle"))
            self.sw.CloseDoc(title)
            self.ses.note(title, False)
            self.doc = None

    # -- basics
    def last(self):
        return self.doc.FeatureByPositionReverse(0)

    def solids(self):
        return list(self.doc.GetBodies2(swSolidBody, False) or [])

    def names(self):
        return {str(b.Name) for b in self.solids()}

    def sw_name(self, name):
        return self.alias.get(name, name)

    def body(self, name):
        hits = [b for b in self.solids() if str(b.Name) == self.sw_name(name)]
        if not hits:
            raise Refused("there is no body %s" % name)
        return hits[0]

    def bodies_for(self, name):
        """The body named, for picking its entities; every body when it has lost its name."""
        hits = [b for b in self.solids() if str(b.Name) == self.sw_name(name)]
        return hits or self.solids()

    def call_it(self, body, name):
        """Give a body the recipe's name. SOLIDWORKS keeps the body's own name when one earlier in the history holds
        the name (a Combine leaves 'Combine1' while the body it consumed is still 'A'): the recipe's name then
        stands for that one."""
        safe(lambda: setattr(body, "Name", name))
        got = str(body.Name)
        if got == name:
            self.alias.pop(name, None)
        else:
            self.alias[name] = got

    def name_new(self, before, name):
        new = [b for b in self.solids() if str(b.Name) not in before]
        if new:
            self.call_it(new[0], name)
            return new[0]
        return None

    def keep_name(self, others, name):
        """After a feature on the body `name`: what is left of it is every body not named in `others`; if SOLIDWORKS
        gave none of them the name, the first takes it."""
        if self.sw_name(name) in self.names():
            return
        left = [b for b in self.solids() if str(b.Name) not in others]
        if left:
            self.call_it(left[0], name)

    def select(self, objs, mark=0, append=False):
        """Select features (Select2) and entities, bodies or sketch items (MultiSelect2) with a mark."""
        sm = g(self.doc, "SelectionManager")
        if not append:
            self.doc.ClearSelection2(True)
        n0 = g(sm, "GetSelectedObjectCount2", -1) or 0
        ents = []
        for o in objs:
            if is_feature(o):
                o.Select2(True, mark)
            else:
                ents.append(o)
        if ents:
            sd = g(sm, "CreateSelectData")
            sd.Mark = mark
            self.ext.MultiSelect2(oarr(ents), True, sd)
        if (g(sm, "GetSelectedObjectCount2", -1) or 0) != n0 + len(objs):
            raise Refused("the entities for the feature could not be selected")

    def feature(self, call, what):
        """Run the call that makes one feature and return the feature. Refused when SOLIDWORKS makes none (with
        the reasons it gives) or makes it with an error (swFeatureError_e and the message)."""
        before = safe(lambda: self.last().Name)
        self.ses.messages()
        f = call()
        if f is None or not is_feature(f):
            last = self.last()
            f = last if last is not None and last.Name != before else None
        self.doc.ClearSelection2(True)
        msgs = self.ses.messages()
        if f is None:
            why = self.create_errors() + msgs
            raise Refused("%s: %s" % (what, "; ".join(why) if why else "SOLIDWORKS made no feature"))
        code, warning = self.error_code(f)
        if code and not warning:
            raise Refused("%s: %s%s" % (what, self.ses.enum_name("swFeatureError_e", code),
                                        (": " + "; ".join(msgs)) if msgs else ""))
        return f

    def create_errors(self):
        try:
            _, (msgs, _) = outcall(self.fm, "GetCreateFeatureErrors", [], [pythoncom.VT_VARIANT, pythoncom.VT_VARIANT])
        except Exception:
            return []
        return [str(m) for m in ([msgs] if isinstance(msgs, str) else list(msgs or [])) if m]

    def error_code(self, f):
        try:
            code, (warning,) = outcall(f, "GetErrorCode2", [], [pythoncom.VT_BOOL])
            return code or 0, bool(warning)
        except Exception:
            return 0, False

    # -- reference geometry
    def plane_normal(self, f):
        a = list(g(g(f, "GetSpecificFeature2"), "Transform").ArrayData)
        return unit(a[6:9])

    def plane(self, k, offset):
        """The plane normal to axis k at that coordinate: a principal plane, or a plane offset from one."""
        if offset == 0:
            return self.planes[k]
        key = (k, offset)
        if key not in self.cache:
            base = self.planes[k]

            def call():
                self.select([base])
                return self.fm.InsertRefPlane(swRefPlaneDistance | (swRefPlaneFlip if offset < 0 else 0),
                                              abs(offset) * M, 0, 0.0, 0, 0.0)
            self.cache[key] = self.feature(call, "Plane")
        return self.cache[key]

    def line3d(self, a, b):
        """A line of a new 3D sketch (model millimetres)."""
        self.doc.ClearSelection2(True)
        self.skm.Insert3DSketch(True)
        self.skm.AddToDB = True
        seg = self.skm.CreateLine(a[0] * M, a[1] * M, a[2] * M, b[0] * M, b[1] * M, b[2] * M)
        self.skm.AddToDB = False
        self.skm.Insert3DSketch(True)
        if seg is None:
            raise Refused("3D Sketch: SOLIDWORKS made no line from %s to %s" % (fmt(a), fmt(b)))
        return seg

    def plane_through(self, p, n):
        n = unit(n)
        k = aligned(n)
        if k is not None:
            return self.plane(k, p[k])
        key = ("normal", tuple(p), tuple(n))
        if key not in self.cache:
            seg = self.line3d(p, add(p, n))

            def call():
                self.select([seg], 0)
                self.select([g(seg, "GetStartPoint2")], 1, append=True)
                return self.fm.InsertRefPlane(swRefPlanePerpendicular, 0.0, swRefPlaneCoincident, 0.0, 0, 0.0)
            self.cache[key] = self.feature(call, "Plane")
        return self.cache[key]

    def axis(self, p, d):
        seg = self.line3d(p, add(p, unit(d)))

        def call():
            self.select([seg], 0)
            self.doc.InsertAxis2(True)
            return None
        return self.feature(call, "Axis")

    # -- picks
    def _dist(self, ent, pt):
        q = list(ent.GetClosestPointOn(pt[0] * M, pt[1] * M, pt[2] * M))[:3]
        return math.dist([c / M for c in q], pt)

    @staticmethod
    def tol(pick):
        return max(1e-9, F(pick["margin"]) / 4)

    def edges_at(self, bodies, pick):
        """The nearest edge within a quarter of the pick's margin, and any other no more than PROBE farther (the
        pieces of an edge split at the point). Not every edge within the margin: a margin can be wider than the gap
        to a neighbouring edge, and a program that picks the nearest is what the margin is written for."""
        pt, tol = P(pick["point"]), self.tol(pick)
        near = [(self._dist(e, pt), e) for b in bodies for e in list(g(b, "GetEdges") or [])]
        near = sorted([de for de in near if de[0] < tol], key=lambda de: de[0])
        if not near:
            raise Refused("no edge at the picked point %s" % fmt(pt))
        return [e for d, e in near if d <= near[0][0] + PROBE]

    def edges_at_many(self, bodies, picks):
        """edges_at for each pick in turn, in one list: the same edges, found sooner. The bodies' edges are read
        once, and SOLIDWORKS is asked an edge's distance from a pick only when a box round the edge (edge_box) comes
        within the pick's tolerance: two hundred picks on a body of six hundred edges took minutes."""
        index = [(e, safe(lambda: edge_box(e))) for b in bodies for e in list(g(b, "GetEdges") or [])]
        out = []
        for pick in picks:
            pt, tol = P(pick["point"]), self.tol(pick)
            reach = tol + 1e-4 + 1e-6 * max(abs(c) for c in pt)
            near = [(self._dist(e, pt), e) for e, box in index if box is None or box_gap(box, pt) < reach]
            near = sorted([de for de in near if de[0] < tol], key=lambda de: de[0])
            if not near:
                raise Refused("no edge at the picked point %s" % fmt(pt))
            out += [e for d, e in near if d <= near[0][0] + PROBE]
        return out

    def face_at(self, bodies, pick):
        pt, tol = P(pick["point"]), self.tol(pick)
        best = None
        for b in bodies:
            for f in list(g(b, "GetFaces") or []):
                d = self._dist(f, pt)
                if best is None or d < best[0]:
                    best = (d, f)
        if best is None or best[0] > tol:
            raise Refused("no face at the picked point %s" % fmt(pt))
        return best[1]

    def face_whole(self, bodies, pick):
        """The face at the pick, whole: with every face it reaches through shared edges (IEdge.GetTwoAdjacentFaces2)
        that lies on the same plane, cylinder or sphere (README: a face a program keeps in pieces). SOLIDWORKS's
        STEP import keeps a hole's wall as two half cylinders, and Delete Face patches one half back as it was,
        Move Face will not offset one alone. The faces are told apart by face IDs (IFace2.SetFaceId)."""
        f0 = self.face_at(bodies, pick)
        return safe(lambda: self._whole(f0), [f0])

    def _whole(self, f0):
        key = surface_key(f0)
        if key is None:
            return [f0]
        faces = list(g(g(f0, "GetBody"), "GetFaces") or [])
        for k, f in enumerate(faces):
            f.SetFaceId(k + 1)
        k0 = (g(f0, "GetFaceId") or 0) - 1
        if not 0 <= k0 < len(faces):
            return [f0]
        seen, todo = {k0}, [k0]
        while todo:
            for e in list(g(faces[todo.pop()], "GetEdges") or []):
                for o in list(g(e, "GetTwoAdjacentFaces2") or []):
                    j = (g(o, "GetFaceId") or 0) - 1 if o is not None else -1
                    if 0 <= j < len(faces) and j not in seen and same_surface(key, surface_key(faces[j])):
                        seen.add(j)
                        todo.append(j)
        return [faces[k0]] + [faces[k] for k in sorted(seen - {k0})]        # the picked face first

    def vertex_at(self, bodies, pick):
        pt, tol = P(pick["point"]), self.tol(pick)
        best = None
        for b in bodies:
            for v in list(g(b, "GetVertices") or []):
                d = math.dist([c / M for c in list(g(v, "GetPoint"))[:3]], pt)
                if best is None or d < best[0]:
                    best = (d, v)
        if best is None or best[0] > tol:
            raise Refused("no vertex at the picked point %s" % fmt(pt))
        return best[1]

    # -- numbers
    def mass(self, bodies):
        mp = g(self.ext, "CreateMassProperty2")
        mp.UseSystemUnits = True
        mp.SelectedItems = oarr(bodies)
        mp.AccuracyLevel = swMassPropertyAccuracyLevel_Higher
        g(mp, "Recalculate")
        return mp

    def total_volume(self):
        """The volume of every solid, or None where SOLIDWORKS's mass properties cannot give
        it (an error of the call while SOLIDWORKS still runs, or a volume that is not finite)."""
        sols = self.solids()
        if not sols:
            return 0.0
        try:
            v = self.mass(sols).Volume / M ** 3
        except pywintypes.com_error as e:
            if e.hresult in DEAD or gone(self.ses):
                raise
            return None
        return v if math.isfinite(v) else None

    # -- the features every shape is made with
    def extrude(self, skf, snorm, direction, d1, d2, taper, st):
        """Extruded Boss/Base or Extruded Cut of a closed sketch: d1 along `direction`, d2 against it."""
        mode, name = st["mode"], st["name"]
        along = dot(snorm, direction) > 0
        if d1 == 0 and d2 != 0:
            depth1, depth2, sense = d2, 0.0, -1
        else:
            depth1, depth2, sense = d1, d2, 1
        sd = depth2 == 0
        cut = mode == "cut"
        rev = ((sense > 0) == along) if cut else ((sense > 0) != along)   # a cut goes against the sketch normal
        dchk = taper is not None
        ang = math.atan(abs(taper)) if dchk else 0.0
        outward = bool(dchk and taper > 0)              # Ddir: True drafts outward, False inward
        scope = mode in ("join", "cut")
        target = self.body(st["target"]) if scope else None
        before = self.names()

        def call():
            self.select([skf])
            if scope:
                self.select([target], MARK_SCOPE, append=True)
            if cut:
                return self.fm.FeatureCut4(sd, False, rev, swEndCondBlind, swEndCondBlind, depth1 * M, depth2 * M,
                                           dchk, dchk and not sd, outward, outward, ang, ang, False, False, False,
                                           False, False, True, False, False, False, False, 0, 0.0, False, False)
            return self.fm.FeatureExtrusion3(sd, False, rev, swEndCondBlind, swEndCondBlind, depth1 * M, depth2 * M,
                                             dchk, dchk and not sd, outward, outward, ang, ang, False, False, False,
                                             False, mode == "join", scope, not scope, 0, 0.0, False)
        f = self.feature(call, "Extruded Cut" if cut else "Extruded Boss/Base")
        self.finish(f, before, st)

    def revolve(self, skf, angle, st):
        """Revolved Boss/Base or Revolved Cut of a sketch about its centerline. A Revolved Cut must be made with
        Merge result on: without it SOLIDWORKS says the cut does not intersect the model."""
        mode = st["mode"]
        cut = mode == "cut"
        scope = mode in ("join", "cut")
        target = self.body(st["target"]) if scope else None
        before = self.names()

        def call():
            self.select([skf])
            if scope:
                self.select([target], MARK_REVOLVE_SCOPE, append=True)
            return self.fm.FeatureRevolve2(True, True, False, cut, False, False, swEndCondBlind, swEndCondBlind,
                                           angle, 0.0, False, False, 0.0, 0.0, 0, 0.0, 0.0, scope, scope, not scope)
        f = self.feature(call, "Revolved Cut" if cut else "Revolved Boss/Base")
        self.finish(f, before, st)

    def finish(self, f, before, st):
        """Name the body a step made, or keep the target's name; an intersection is a Combine (Common)."""
        mode, name = st["mode"], st["name"]
        self.feats[name] = f
        if mode == "new":
            self.name_new(before, name)
        elif mode == "intersect":
            tool = self.name_new(before, name + "~tool")
            if tool is None:
                raise Refused("the shape to intersect with made no body")
            target = self.body(st["target"])
            others = self.names() - {self.sw_name(st["target"]), str(tool.Name)}
            self.feature(lambda: self.fm.InsertCombineFeature(SWBODYINTERSECT, NULLDISP, oarr([target, tool])),
                         "Combine")
            self.feats.pop(name, None)       # the step is two features: nothing to pattern
            self.keep_name(others, st["target"])
        else:
            self.keep_name(before - {self.sw_name(st["target"])}, st["target"])


# ------------------------------------------------------------------ the steps
def op_box(m, st):
    mn, sz = P(st["min"]), P(st["size"])
    sk = Sketch(m, m.plane(2, mn[2]))
    x0, y0, z0 = mn
    x1, y1 = x0 + sz[0], y0 + sz[1]
    sk.polygon([[x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0]])
    m.extrude(sk.close(), sk.normal, [0.0, 0.0, 1.0], sz[2], 0.0, None, st)


def axis_of(st):
    return list(AXES[st["axis"]]) if isinstance(st["axis"], str) else unit(P(st["axis"]))


def op_cylinder(m, st):
    """A circle of radius r on the plane through the base normal to the axis, extruded h along it. A radius less than
    0 the circle cannot carry (CreateCircleByRadius, and ISketchArc.SetRadius, make the circle of the radius's size),
    so the radius is then also set on the circle as a driving dimension, as for a sphere (op_sphere), and
    SOLIDWORKS's answer to that is the result."""
    a, b, r, h = axis_of(st), P(st["base"]), F(st["r"]), F(st["h"])
    sk = Sketch(m, m.plane_through(b, a))
    circle = sk.circle(b, r)
    if r < 0:
        u = unit(cross(a, [1.0, 0.0, 0.0] if abs(a[0]) < 0.9 else [0.0, 1.0, 0.0]))
        set_radius(m, circle, add(b, u, -2 * r), r)
    m.extrude(sk.close(), sk.normal, a, h, 0.0, None, st)


def side_plane(m, a, p):
    """A principal-direction plane through p that holds the axis a, and the radial direction in it."""
    k = aligned(a)
    if k is None:
        raise Unsupported("a %s on an oblique axis" % "revolved shape")
    j = 1 if k == 2 else 2                     # the sketch plane's normal axis
    n = [0.0, 0.0, 0.0]
    n[j] = 1.0
    return m.plane(j, p[j]), unit(cross(n, a))


def op_cone(m, st):
    a, b, r0, r1, h = axis_of(st), P(st["base"]), F(st["r0"]), F(st["r1"]), F(st["h"])
    pl, u = side_plane(m, a, b)
    top = add(b, a, h)
    pts = [b, add(b, u, r0), add(top, u, r1), top]
    pts = [p for i, p in enumerate(pts) if p != pts[i - 1]]
    sk = Sketch(m, pl)
    sk.polygon(pts)
    sk.line(b, top, construction=True)
    m.revolve(sk.close(), 2 * math.pi, st)


def op_sphere(m, st):
    """A half disc turned about its diameter: SOLIDWORKS has no sphere by radius, and a person draws the half disc and
    gives it its radius. A radius less than 0 the drawing cannot carry (the half disc it gives is the ball of the
    radius's size), so the radius is then also set on the arc as a driving dimension, as a person types it, and
    SOLIDWORKS's answer to that is the result."""
    c, r = P(st["center"]), F(st["r"])
    a = [0.0, 0.0, 1.0]
    pl, u = side_plane(m, a, c)
    lo, hi = add(c, a, -r), add(c, a, r)
    sk = Sketch(m, pl)
    arc = sk.arc(lo, hi, add(c, u, r))
    sk.line(hi, lo)
    sk.line(lo, hi, construction=True)
    if r < 0:
        set_radius(m, arc, add(c, u, -2 * r), r)
    m.revolve(sk.close(), 2 * math.pi, st)


def set_radius(m, arc, at, r):
    """Smart Dimension on the arc, its value set to r, or on a circle, whose Smart Dimension is its diameter, to 2r (no
    Modify box: Input dimension value off while it is made, then put back). A value SOLIDWORKS does not take is its
    refusal, in its words (swSetValueReturnStatus_e)."""
    m.skm.AddToDB = False
    asked = m.sw.GetUserPreferenceToggle(swInputDimValOnCreate)
    try:
        m.sw.SetUserPreferenceToggle(swInputDimValOnCreate, False)
        m.select([arc])
        dd = m.doc.AddDimension2(at[0] * M, at[1] * M, at[2] * M)
        if dd is None:
            raise Refused("Smart Dimension: SOLIDWORKS made no dimension on the arc")
        what, v = ("diameter", 2 * r) if g(dd, "Type2") == swDiameterDimension else ("radius", r)
        res = g(dd, "GetDimension2", 0).SetSystemValue3(v * M, swSetValue_InThisConfiguration, NULLDISP)
        if res:
            raise Refused("Smart Dimension: the %s could not be set to %.10g (%s)" % (
                what, v, m.ses.enum_name("swSetValueReturnStatus_e", res)))
    finally:
        m.doc.ClearSelection2(True)
        m.sw.SetUserPreferenceToggle(swInputDimValOnCreate, asked)
        m.skm.AddToDB = True


def op_torus(m, st):
    a, c, R, r = axis_of(st), P(st["center"]), F(st["R"]), F(st["r"])
    pl, u = side_plane(m, a, c)
    sk = Sketch(m, pl)
    sk.circle(add(c, u, R), r)
    sk.line(c, add(c, a, max(R, r)), construction=True)
    m.revolve(sk.close(), 2 * math.pi, st)


def op_fillet(m, st):
    """Fillet, Constant Size, by its definition (IFeatureManager.CreateDefinition). A radius the definition does not
    take is SOLIDWORKS's refusal: given 0 or less it keeps the radius it holds, SOLIDWORKS's default of 10, without a
    message, so the radius is read back before the fillet is made."""
    bodies = m.bodies_for(st["body"])
    edges = m.edges_at_many(bodies, st["edges"])
    r = F(st["r"])

    def call():
        data = m.fm.CreateDefinition(swFmFillet)
        data.Initialize(swConstRadiusFillet)
        data.DefaultRadius = r * M
        if not math.isclose(data.DefaultRadius, r * M, rel_tol=1e-9, abs_tol=0.0):
            raise Refused("Fillet: the radius could not be set to %.10g (the definition keeps %.10g)" % (
                r, data.DefaultRadius / M))
        data.PropagateToTangentFaces = False
        data.Edges = oarr(edges)
        m.doc.ClearSelection2(True)
        return m.fm.CreateFeature(data)
    m.feature(call, "Fillet")


def chamfer_first(m, st, edges, pick):
    """Whether the face at the pick is the first of the two faces IEdge.GetTwoAdjacentFaces2 gives for each edge:
    SOLIDWORKS puts a chamfer's first distance (InsertFeatureChamfer's Width, and an angle-distance chamfer's
    distance, its angle measured from that face) on the second, the face whose coedge runs against the edge.
    Measured on solids of the adapter's own: every edge of boxes (one far from the origin), cylinders, a cone, a
    cup, and a box with a hole, a pocket or a boss. Worked out before the chamfer is built; the face at the pick is
    told among the edge's two by the pick's point, or by its surface."""
    pt, tol = P(pick["point"]), m.tol(pick)
    key = surface_key(m.face_at(m.bodies_for(st["body"]), pick))
    first = set()
    for e in edges:
        faces = list(g(e, "GetTwoAdjacentFaces2") or [])
        at = [i for i, f in enumerate(faces) if m._dist(f, pt) <= tol]
        if len(at) != 1:
            at = [i for i, f in enumerate(faces) if same_surface(surface_key(f), key)]
        if len(faces) != 2 or len(at) != 1:
            raise Refused("Chamfer: the face picked for the first distance is not one of the edge's two")
        first.add(at[0] == 0)
    if len(first) > 1:
        raise Unsupported("a chamfer whose edges take its first distance on faces each way round")
    return first.pop()


def op_chamfer(m, st):
    """Chamfer, Distance Distance: d1 on the d1 face, d2 on the other. SOLIDWORKS gives its first distance to a face
    by its own convention (chamfer_first), so the two are given in the order that puts d1 on the d1 face; the Flip
    direction option of InsertFeatureChamfer does not move a distance-distance chamfer's distances (measured on the
    same solids)."""
    bodies = m.bodies_for(st["body"])
    edges = m.edges_at_many(bodies, st["edges"])
    d1, d2 = F(st["d1"]), F(st["d2"])
    if d1 != d2 and "d1_face" in st and chamfer_first(m, st, edges, st["d1_face"]):
        d1, d2 = d2, d1

    def call():
        m.select(edges)
        return m.fm.InsertFeatureChamfer(0, swChamferDistanceDistance, d1 * M, 0.0, d2 * M, 0.0, 0.0, 0.0)
    m.feature(call, "Chamfer")


def op_resize_hole(m, st):
    """Move Face, Offset, on the picked face by its old radius less r (its old radius from the face's own
    cylinder, ISurface.CylinderParams): the README's second way. The offset is along the face's outward normal,
    which for a hole's wall points at the axis. The wall is taken whole (Model.face_whole): after SOLIDWORKS's
    STEP round trip it is two half cylinders, and Move Face will not offset one alone."""
    wall = m.face_whole(m.bodies_for(st["body"]), st["face"])
    face = wall[0]
    srf = g(face, "GetSurface")
    if not g(srf, "IsCylinder"):
        raise Refused("the picked face is not a cylinder")
    cp = list(g(srf, "CylinderParams"))
    c, a, r_old = [v / M for v in cp[:3]], unit(cp[3:6]), cp[6] / M
    pt = P(st["face"]["point"])
    rel = [pt[i] - c[i] for i in range(3)]
    radial = add(rel, a, -dot(rel, a))
    hole = dot(face_normal(face, pt), radial) < 0           # the outward normal points at the axis
    d = r_old - F(st["r"]) if hole else F(st["r"]) - r_old

    def call():
        m.select(wall, 1)
        return m.fm.InsertMoveFace3(swMoveFaceTypeOffset, d < 0, 0.0, abs(d) * M, None, None, swEndCondBlind, 0.0)
    m.feature(call, "Move Face")


def op_chamfer_angle(m, st):
    """Chamfer, Angle Distance: the distance d and the angle atan(tan) from the face that takes it, with Flip direction
    when d_face is not the one SOLIDWORKS gives the distance (chamfer_first): Flip direction puts the distance, and
    the angle with it, on the other face."""
    bodies = m.bodies_for(st["body"])
    edges = m.edges_at_many(bodies, st["edges"])
    d, ang = F(st["d"]), math.atan(F(st["tan"]))
    flip = chamfer_first(m, st, edges, st["d_face"])

    def call():
        m.select(edges)
        return m.fm.InsertFeatureChamfer(swFeatureChamferFlipDirection if flip else 0, swChamferAngleDistance, d * M,
                                         ang, 0.0, 0.0, 0.0, 0.0)
    m.feature(call, "Chamfer")


def op_fillet_variable(m, st):
    """Fillet, Variable Size (FeatureFillet3), straight transition (linear in between): its radii in the order of the
    edge's vertices (IEdge.GetStartVertex, GetEndVertex), r0 at the one at start. SOLIDWORKS's order, measured on
    the straight edges of solids of the adapter's own, and set before the fillet is built. The radii are read back
    from the fillet's definition once it is made: given a radius below 0 at one end, SOLIDWORKS makes the fillet
    with another radius there (the other end's, where tried), without a message, and that is its refusal."""
    bodies = m.bodies_for(st["body"])
    edges = m.edges_at(bodies, st["edge"])
    if len(edges) != 1:
        raise Refused("Fillet: %d edges at the pick" % len(edges))
    e = edges[0]
    vs = [g(e, "GetStartVertex"), g(e, "GetEndVertex")]
    if None in vs:
        raise Refused("Fillet: the edge is closed")
    at = [[c / M for c in list(g(v, "GetPoint"))] for v in vs]
    s0 = P(st["start"]["point"])
    r0, r1 = F(st["r0"]), F(st["r1"])
    radii = [r0, r1] if math.dist(at[0], s0) <= math.dist(at[1], s0) else [r1, r0]

    def call():
        m.select([e], 1)
        return m.fm.FeatureFillet3(swFeatureFilletVarRadiusType, r0 * M, 0.0, 0.0, swFeatureFilletType_VariableRadius,
                                   0, 0, darr([r * M for r in radii]), darr([0.0, 0.0]), darr([0.0, 0.0]),
                                   NULLDISP, NULLDISP, NULLDISP, NULLDISP)
    f = m.feature(call, "Fillet")
    data = g(f, "GetDefinition")
    data.AccessSelections(m.doc, NULLDISP)
    try:
        fe = method(data, "GetFilletEdgeAtIndex")(0)
        held = [([c / M for c in list(g(v, "GetPoint"))], method(data, "GetRadius")(v) / M)
                for v in (g(fe, "GetStartVertex"), g(fe, "GetEndVertex"))]
    finally:
        data.ReleaseSelectionAccess()
    held.sort(key=lambda h: math.dist(h[0], s0))
    for (p, got), want in zip(held, (r0, r1)):
        if not math.isclose(got, want, rel_tol=1e-9, abs_tol=0.0):
            raise Refused("Fillet: the radius at %s could not be set to %.10g (the fillet has %.10g there)" % (
                fmt(p), want, got))


def op_full_round(m, st):
    """Fillet, Full Round: side face set 1, the centre face set, side face set 2."""
    bodies = m.bodies_for(st["body"])
    mid = m.face_at(bodies, st["middle"])
    a, b = [m.face_at(bodies, pk) for pk in st["sides"]]

    def call():
        data = m.fm.CreateDefinition(swFmFillet)
        data.Initialize(swFullRoundFillet)
        data.SetFaces(swFullRoundFilletSet1, oarr([a]))
        data.SetFaces(swFullRoundFilletCenterSet, oarr([mid]))
        data.SetFaces(swFullRoundFilletSet2, oarr([b]))
        m.doc.ClearSelection2(True)
        return m.fm.CreateFeature(data)
    m.feature(call, "Fillet")


def op_split_face(m, st):
    """Split Line, Projection (IModelDoc2.InsertSplitLineProject, one direction): the profile sketched in the
    plane and projected along the sketch's normal, the way dir runs, onto the picked face. SOLIDWORKS projects
    along the sketch's normal only."""
    pl = st["plane"]
    fr = frame(pl)
    d = unit(P(st["dir"]))
    if abs(abs(dot(fr[3], d)) - 1.0) > 1e-9:
        raise Unsupported("a projection along a direction other than the sketch plane's normal")
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_profile(sk, pl, st["profile"])
    skf = sk.close()
    face = m.face_at(m.bodies_for(st["body"]), st["face"])

    def call():
        m.select([face], 1)
        m.select([skf], 4, append=True)
        m.doc.InsertSplitLineProject(1, 1 if dot(sk.normal, d) > 0 else 0)
        return None
    m.feature(call, "Split Line")


def op_mesh_solid(m, st):
    """The triangles written to an ASCII STL file (a change of format only), which SOLIDWORKS opens as a part with
    its STL import set to a solid body in millimetres (Tools > Options > Import, STL; the options restored after)."""
    if m.solids():
        raise Unsupported("a mesh brought into a part that has bodies already: SOLIDWORKS opens an STL file as a "
                          "part of its own")
    if st["mode"] != "new":
        raise Unsupported("a %s with no body to %s" % (st["mode"], st["mode"]))
    vs = [P(v) for v in st["vertices"]]
    path = os.path.join(m.ses.tmp, "mesh_solid.stl")
    with open(path, "w", encoding="ascii", newline="\n") as fh:
        fh.write("solid mesh\n")
        for i, j, k in st["triangles"]:
            a, b, c = vs[i], vs[j], vs[k]
            n = unit(cross([b[q] - a[q] for q in range(3)], [c[q] - a[q] for q in range(3)]))
            fh.write("facet normal %.17g %.17g %.17g\nouter loop\n" % tuple(n))
            for v in (a, b, c):
                fh.write("vertex %.17g %.17g %.17g\n" % tuple(v))
            fh.write("endloop\nendfacet\n")
        fh.write("endsolid mesh\n")
    ints = {swImportStlVrmlModelType: swImportStlVrmlModelType_Solid, swImportStlVrmlUnits: swMM}
    toggles = {swVrmlStlImportAsPSMesh: False, swVrmlStlImportSegmented: False}
    was_i = {k: m.sw.GetUserPreferenceIntegerValue(k) for k in ints}
    was_t = {k: m.sw.GetUserPreferenceToggle(k) for k in toggles}
    m.close()
    try:
        for k, v in ints.items():
            m.sw.SetUserPreferenceIntegerValue(k, v)
        for k, v in toggles.items():
            m.sw.SetUserPreferenceToggle(k, v)
        doc, (err,) = outcall(m.sw, "LoadFile4", [path, "r", NULLDISP], [pythoncom.VT_I4])
    finally:
        for k, v in was_i.items():
            m.sw.SetUserPreferenceIntegerValue(k, v)
        for k, v in was_t.items():
            m.sw.SetUserPreferenceToggle(k, v)
    if doc is None:
        raise Refused("Open STL: %s" % m.ses.enum_name("swFileLoadError_e", err))
    m.attach(doc)
    m.feats = {}
    sols = m.solids()
    if len(sols) != 1:
        raise Refused("Open STL: SOLIDWORKS made %d solid bodies of the mesh" % len(sols))
    m.call_it(sols[0], st["name"])


def op_sheet_base(m, st):
    """Base Flange/Tab (IFeatureManager.InsertSheetMetalBaseFlange2) from the profile's sketch while it is open, of
    thickness t and bend radius R, with a custom bend allowance of K-factor k (ICustomBendAllowance); SOLIDWORKS
    thickens a closed profile against the sketch's normal unless the direction is flipped. Its relief (tear, ratio
    0.5) is cut only where a flange runs along part of an edge."""
    pl = st["plane"]
    fr = frame(pl)
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_profile(sk, pl, st["profile"])
    m.skm.AddToDB = False
    m.skm.DisplayWhenAdded = True
    cba = g(m.fm, "CreateCustomBendAllowance")
    cba.Type = swBendAllowanceKFactor
    cba.KFactor = F(st["k"])
    flip = dot(sk.normal, fr[3]) > 0
    before = m.names()

    def call():
        m.doc.ClearSelection2(True)
        return m.fm.InsertSheetMetalBaseFlange2(F(st["t"]) * M, False, F(st["R"]) * M, 0.0, 0.0, flip, 0, 0, 1, cba,
                                                False, swSheetMetalReliefTear, 0.0001, 0.0001, 0.5, True, False,
                                                True, True)
    try:
        f = m.feature(call, "Base Flange")
    finally:
        if g(m.doc, "GetActiveSketch2") is not None:
            m.skm.InsertSketch(True)
    m.feats[st["name"]] = f
    if m.name_new(before, st["name"]) is None:
        raise Refused("Base Flange: no new body")


def op_sheet_flange(m, st):
    """Edge Flange: a sketch for it on the picked edge at the bend angle a = 2 atan(tan_half)
    (IModelDoc2.InsertSketchForEdgeFlange), the profile drawn on the edge H long, the flange made from it with the
    sheet's own bend radius and bend allowance (IFeatureManager.InsertSheetMetalEdgeFlange2), and then its length
    and position set as the README has them (IEdgeFlangeFeatureData): Blind, H, from the Outer Virtual Sharp, and
    Bend from Virtual Sharp. SOLIDWORKS takes the length from the profile until it is set so; Material Inside puts
    the flange's outer face through the picked edge, which is the same only at 90 degrees."""
    edges = m.edges_at(m.bodies_for(st["body"]), st["edge"])
    if len(edges) != 1:
        raise Refused("Edge Flange: %d edges at the pick" % len(edges))
    e = edges[0]
    vs = [g(e, "GetStartVertex"), g(e, "GetEndVertex")]
    if None in vs:
        raise Refused("Edge Flange: the edge is closed")
    a, h = 2 * math.atan(F(st["tan_half"])), F(st["H"])
    skf = m.doc.InsertSketchForEdgeFlange(e, a, False)
    if skf is None:
        raise Refused("Edge Flange: SOLIDWORKS made no sketch for the flange")
    m.doc.ClearSelection2(True)
    skf.Select2(False, 0)
    m.doc.EditSketch()
    try:
        xf = g(g(m.doc, "GetActiveSketch2"), "ModelToSketchTransform")
        (x1, y1, _), (x2, y2, _) = [m.ses.apply(xf, list(g(v, "GetPoint"))) for v in vs]
        y1h, y2h = y1 + h * M, y2 + h * M
        m.skm.AddToDB = True
        for p, q in (((x1, y1), (x2, y2)), ((x2, y2), (x2, y2h)), ((x2, y2h), (x1, y1h)), ((x1, y1h), (x1, y1))):
            if m.skm.CreateLine(p[0], p[1], 0.0, q[0], q[1], 0.0) is None:
                raise Refused("Edge Flange: the flange's profile could not be drawn")
    finally:
        m.skm.AddToDB = False
        m.skm.InsertSketch(True)

    def call():
        m.doc.ClearSelection2(True)
        return m.fm.InsertSheetMetalEdgeFlange2(oarr([e]), oarr([skf]), swInsertEdgeFlangeUseDefaultRadius |
                                                swInsertEdgeFlangeUseDefaultRelief, a, 0.0,
                                                swFlangePositionTypeBendSharp, h * M, 0, 0.0, 0.0, 0.0,
                                                swFlangeDimTypeOuterVirtualSharp, NULLDISP)
    f = m.feature(call, "Edge Flange")
    data = g(f, "GetDefinition")
    data.AccessSelections(m.doc, NULLDISP)
    data.OffsetType = swFlangeOffsetBlind
    data.OffsetDimType = swFlangeDimTypeOuterVirtualSharp
    data.OffsetDistance = h * M
    data.PositionType = swFlangePositionTypeBendSharp
    m.ses.messages()
    if not f.ModifyDefinition(data, m.doc, NULLDISP):
        raise Refused("Edge Flange: %s" % ("; ".join(m.ses.messages()) or "the length from the outer virtual sharp "
                                                                            "was not accepted"))
    code, warning = m.error_code(f)
    if code and not warning:
        raise Refused("Edge Flange: %s%s" % (m.ses.enum_name("swFeatureError_e", code),
                                             "".join(": " + x for x in m.ses.messages())))


def flat_area(m, st):
    """The Flat-Pattern feature unsuppressed (SOLIDWORKS's flat pattern), the area of the flattened body's largest
    planar face (its blank, one side), and the feature suppressed again."""
    flat, f = None, g(m.doc, "FirstFeature")
    while f is not None:
        if g(f, "GetTypeName2") == "FlatPattern":
            flat = f
        f = g(f, "GetNextFeature")
    if flat is None:
        raise Refused("Flat Pattern: the part has no flat pattern (it is not sheet metal)")
    m.select([flat])
    g(m.doc, "EditUnsuppress2")
    try:
        if g(flat, "IsSuppressed"):
            raise Refused("Flat Pattern: SOLIDWORKS could not flatten the part")
        faces = [x for b in m.bodies_for(st.get("body")) for x in list(g(b, "GetFaces") or [])
                 if g(g(x, "GetSurface"), "IsPlane")]
        if not faces:
            raise Refused("Flat Pattern: the flattened body has no planar face")
        return max(g(x, "GetArea") for x in faces) / M ** 2
    finally:
        m.select([flat])
        g(m.doc, "EditSuppress2")
        m.doc.ClearSelection2(True)


def op_shell(m, st):
    bodies = m.bodies_for(st["body"])
    faces = [m.face_at(bodies, pk) for pk in st["open"]]
    t = F(st["t"])

    def call():
        m.select(faces if faces else [m.body(st["body"])], 1)
        m.doc.InsertFeatureShell(t * M, False)
        return None
    m.feature(call, "Shell")


def op_offset_face(m, st):
    face = m.face_at(m.bodies_for(st["body"]), st["face"])
    d = F(st["d"])

    def call():
        m.select([face], 1)
        return m.fm.InsertMoveFace3(swMoveFaceTypeOffset, d < 0, 0.0, abs(d) * M, None, None, swEndCondBlind, 0.0)
    m.feature(call, "Move Face")


def op_move_face(m, st):
    bodies = m.bodies_for(st["body"])
    faces = [m.face_at(bodies, pk) for pk in st["faces"]]
    by = P(st["by"])
    length = math.sqrt(dot(by, by))

    def call():
        m.select(faces, 1)
        return m.fm.InsertMoveFace3(swMoveFaceTypeTranslate, False, 0.0, length * M, darr([c * M for c in by]),
                                    None, swEndCondBlind, 0.0)
    m.feature(call, "Move Face")


def op_delete_face(m, st):
    """Delete Face, Delete and Patch, of each picked face whole (Model.face_whole)."""
    bodies = m.bodies_for(st["body"])
    faces = [f for pk in st["faces"] for f in m.face_whole(bodies, pk)]

    def call():
        m.select(faces)
        m.doc.InsertDeleteFace2(1)        # Delete and Patch
        return None
    m.feature(call, "Delete Face")


def op_draft(m, st):
    bodies = m.bodies_for(st["body"])
    faces = [m.face_at(bodies, pk) for pk in st["faces"]]
    nt = st["neutral"]
    p, n = P(nt["point"]), unit(P(nt["normal"]))
    neutral = m.plane_through(p, n)
    flip = dot(m.plane_normal(neutral), n) < 0      # the pull direction is the neutral plane's normal
    angle = math.atan(F(st["slope"]))

    def call():
        m.select([neutral], 1)
        m.select(faces, 2, append=True)
        return m.fm.InsertMultiFaceDraft(angle, flip, False, 0, False, False)
    m.feature(call, "Draft")


def op_pattern_linear(m, st):
    """Linear Pattern of the feature: Direction 1, and Direction 2 when the step has a second direction (count x
    count2 on a grid). Each direction is the normal of a principal plane, or for an oblique direction of a reference
    plane square to a 3D-sketch line along it (as an oblique cylinder is sketched), Reverse Direction where that
    normal (the plane's Transform) points the other way. Measured on solids of the adapter's own: a hole patterned
    along 13 oblique directions and on a grid goes the way given."""
    seed = m.feats.get(st["feature"])
    if seed is None:
        raise Unsupported("a pattern of a step that is not one feature")

    def direction(v):
        d = unit(P(v))
        k = aligned(d)
        ref = m.planes[k] if k is not None else m.plane_through([0.0, 0.0, 0.0], d)
        return ref, dot(m.plane_normal(ref), d) < 0
    ref, flip = direction(st["dir"])
    count, pitch = int(st["count"]), F(st["pitch"])
    count2 = int(st.get("count2") or 1)
    ref2, flip2, pitch2 = None, False, 0.0
    if count2 > 1:
        ref2, flip2 = direction(st["dir2"])
        pitch2 = F(st["pitch2"])

    def call():
        m.select([ref], MARK_DIR)
        if ref2 is not None:
            m.select([ref2], MARK_DIR2, append=True)
        m.select([seed], MARK_SEED, append=True)
        return m.fm.FeatureLinearPattern5(count, pitch * M, count2, pitch2 * M, flip, flip2, "NULL", "NULL",
                                          False, False, False, False, False, False, False, False, False, False,
                                          0.0, 0.0, False, False)
    m.feature(call, "Linear Pattern")


def op_pattern_circular(m, st):
    seed = m.feats.get(st["feature"])
    if seed is None:
        raise Unsupported("a pattern of a step that is not one feature")
    ax = m.axis(P(st["axis"]["point"]), P(st["axis"]["dir"]))
    count = int(st["count"])

    def call():
        m.select([ax], MARK_DIR)
        m.select([seed], MARK_SEED, append=True)
        return m.fm.FeatureCircularPattern5(count, 2 * math.pi, False, "NULL", False, True, False, False, False,
                                            False, 1, 0.0, "NULL", False)
    m.feature(call, "Circular Pattern")


def op_mirror(m, st):
    pl = m.plane_through(P(st["plane"]["point"]), P(st["plane"]["normal"]))
    body = m.body(st["body"])
    join = bool(st["join"])
    before = m.names()

    def call():
        m.select([pl], MARK_MIRROR_PLANE)
        m.select([body], MARK_MIRROR_BODY, append=True)
        return m.fm.InsertMirrorFeature2(True, False, join, False, 0)
    m.feature(call, "Mirror")
    if join:
        m.keep_name(before - {m.sw_name(st["body"])}, st["body"])
    else:
        m.name_new(before, st["body"] + "_mirror")


def op_split(m, st):
    pl = m.plane_through(P(st["plane"]["point"]), P(st["plane"]["normal"]))

    def call():
        m.select([pl])
        bodies = list(g(m.fm, "PreSplitBody2") or [])
        m.doc.ClearSelection2(True)
        if not bodies:
            return None
        n = len(bodies)
        return m.fm.PostSplitBody2(oarr(bodies), False, VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_DISPATCH, [None] * n),
                                   VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_BSTR, [""] * n), "")
    m.feature(call, "Split")


def draw_profile(sk, pl, prof):
    fr = frame(pl)
    kind = prof["kind"]
    if kind in PROFILES_060:
        return PROFILES_060[kind](sk, pl, prof)
    if kind == "polygon":
        sk.polygon([on(fr, p) for p in prof["points"]])
        return on(fr, prof["points"][0])
    c, r = on(fr, prof["center"]), F(prof["r"])
    if kind == "circle":
        sk.circle(c, r)
        return add(c, fr[1], r)
    if kind == "halfdisc":                       # the half on the +u side of its diameter along v
        a, b = add(c, fr[2], -r), add(c, fr[2], r)
        sk.arc(a, b, add(c, fr[1], r))
        sk.line(b, a)
        return a
    raise Unsupported("a %s profile" % kind)


def offset_profile(sk, pl, prof):
    """Offset Entities of the polygon's sides (a chain), the polygon made construction geometry: SOLIDWORKS moves
    each side along its normal and trims or extends its neighbours to meet (positive outward)."""
    of = prof["of"]
    if of["kind"] != "polygon":
        raise Unsupported("an offset of a %s profile" % of["kind"])
    fr = frame(pl)
    pts = [on(fr, p) for p in of["points"]]
    lines = sk.polygon(pts)
    sk.m.select(lines)
    if not sk.m.skm.SketchOffset2(F(prof["d"]) * M, False, True, swSkOffsetNoCaps, swSkOffsetMakeOrigConstruction,
                                  False):
        raise Refused("Offset Entities: SOLIDWORKS made no offset of the polygon by %s" % prof["d"])
    sk.m.doc.ClearSelection2(True)
    return pts[0]


SKETCH_RELATIONS = {"equal": "sgSAMELENGTH", "perpendicular": "sgPERPENDICULAR", "parallel": "sgPARALLEL"}


def constrained_profile(sk, pl, prof):
    """The rough polygon, then SOLIDWORKS's relations (Equal, Perpendicular, Parallel) and driving length dimensions
    (Smart Dimension, its value set) on its sides: the sketch solver moves the points. A sketch it cannot solve
    (ISketch.GetConstrainedStatus: over defined, no solution, invalid solution) is a refusal."""
    m = sk.m
    fr = frame(pl)
    pts = [on(fr, p) for p in prof["points"]]
    lines = sk.polygon(pts)
    m.skm.AddToDB = False                      # the solver runs on every relation and dimension as it is added
    asked = m.sw.GetUserPreferenceToggle(swInputDimValOnCreate)
    try:
        m.sw.SetUserPreferenceToggle(swInputDimValOnCreate, False)       # no Modify box for a new dimension
        for c in prof["constraints"]:
            if c["type"] == "length":
                i = c["line"]
                a, b = pts[i], pts[(i + 1) % len(pts)]
                at = add([(a[k] + b[k]) / 2 for k in range(3)], unit(cross(fr[3], [b[k] - a[k] for k in range(3)])),
                         -2.0)                  # beside the side, outside a counter-clockwise polygon
                m.select([lines[i]])
                dd = m.doc.AddDimension2(at[0] * M, at[1] * M, at[2] * M)
                if dd is None:
                    raise Refused("Smart Dimension: SOLIDWORKS made no dimension on side %d" % i)
                r = g(dd, "GetDimension2", 0).SetSystemValue3(F(c["value"]) * M, swSetValue_InThisConfiguration,
                                                               NULLDISP)
                if r:
                    raise Refused("Smart Dimension: side %d could not be set to %s (%s)" % (
                        i, c["value"], m.ses.enum_name("swSetValueReturnStatus_e", r)))
            elif c["type"] in SKETCH_RELATIONS:
                m.select([lines[j] for j in c["lines"]])
                m.doc.SketchAddConstraints(SKETCH_RELATIONS[c["type"]])
            else:
                raise Unsupported("a %s constraint" % c["type"])
            m.doc.ClearSelection2(True)
    finally:
        m.sw.SetUserPreferenceToggle(swInputDimValOnCreate, asked)
        m.skm.AddToDB = True
    status = g(sk.sk, "GetConstrainedStatus")
    if status in (swOverConstrained, swNoSolution, swInvalidSolution):
        raise Refused("Sketch: %s" % m.ses.enum_name("swConstrainedStatus_e", status))
    return pts[0]


PROFILES_060 = {"offset": offset_profile, "constrained": constrained_profile}


def op_extrude(m, st):
    pl = st["plane"]
    fr = frame(pl)
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_profile(sk, pl, st["profile"])
    taper = F(st["taper"]) if st.get("taper") is not None else None
    m.extrude(sk.close(), sk.normal, fr[3], F(st["d1"]), F(st["d2"]), taper, st)


def op_revolve(m, st):
    pl = st["plane"]
    fr = frame(pl)
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_profile(sk, pl, st["profile"])
    p, d = P(st["axis"]["point"]), unit(P(st["axis"]["dir"]))
    sk.line(p, add(p, d), construction=True)      # the right-hand rule turns about the centerline's start-to-end
    m.revolve(sk.close(), math.radians(F(st["angle"])), st)


def path_sketch(m, path):
    """The sweep path as a sketch: (the sketch feature, its first segment, the start point, its tangent)."""
    fr = frame(path["plane"])
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    at = P(path["start"])
    first = tangent = None
    for seg in path["segments"]:
        to = P(seg["to"])
        if seg["kind"] == "line":
            s = sk.line(on(fr, at), on(fr, to))
            t = [to[0] - at[0], to[1] - at[1]]
        else:
            c = P(seg["center"])
            right = seg["turn"] == "right"
            r = math.hypot(at[0] - c[0], at[1] - c[1])
            a0 = math.atan2(at[1] - c[1], at[0] - c[0])
            a1 = math.atan2(to[1] - c[1], to[0] - c[0])
            if right and a1 >= a0:
                a1 -= 2 * math.pi
            if not right and a1 <= a0:
                a1 += 2 * math.pi
            if abs(to[0] - at[0]) + abs(to[1] - at[1]) < 1e-12 * max(r, 1e-300):
                raise Unsupported("a sweep path that is a whole circle")
            am = (a0 + a1) / 2
            s = sk.arc(on(fr, at), on(fr, to), on(fr, [c[0] + r * math.cos(am), c[1] + r * math.sin(am)]))
            t = [at[1] - c[1], c[0] - at[0]] if right else [c[1] - at[1], at[0] - c[0]]
        if first is None:
            first, tangent = s, t
        at = to
    ln = math.hypot(*tangent)
    t3 = unit([fr[1][i] * tangent[0] / ln + fr[2][i] * tangent[1] / ln for i in range(3)])
    start = on(fr, path["start"])
    return sk.close(), first, start, t3, fr[3]


def op_sweep(m, st):
    path, sec = st["path"], st["section"]
    pathf, first, start, t, n = path_sketch(m, path)
    k = aligned(t)
    if k is not None:
        pl = m.plane(k, start[k])
    else:
        def call():
            m.select([first], 0)
            m.select([g(first, "GetStartPoint2")], 1, append=True)
            return m.fm.InsertRefPlane(swRefPlanePerpendicular, 0.0, swRefPlaneCoincident, 0.0, 0, 0.0)
        pl = m.feature(call, "Plane")
    sk = Sketch(m, pl)
    kind = sec["kind"]
    if kind == "disc":
        sk.circle(start, F(sec["r"]))
    elif kind == "ring":
        sk.circle(start, F(sec["r"]))
        sk.circle(start, F(sec["r"]) - F(sec["t"]))
    elif kind == "rect":
        across = cross(n, t)                        # in the path's plane, left of the path
        w, h = F(sec["w"]) / 2, F(sec["h"]) / 2
        sk.polygon([add(add(start, across, a), n, b) for a, b in ((-w, -h), (w, -h), (w, h), (-w, h))])
    else:
        raise Unsupported("a %s section" % kind)
    prof = sk.close()
    mode = st["mode"]
    if mode != "new":
        raise Unsupported("a sweep that joins or cuts")
    before = m.names()

    def call():
        m.select([prof], MARK_PROFILE)
        m.select([pathf], MARK_PATH, append=True)
        return m.fm.InsertProtrusionSwept4(False, True, 0, False, False, 0, 0, False, 0.0, 0.0, 0, 0, False, False,
                                           True, 0.0, True, False, 0.0, 0)
    f = m.feature(call, "Swept Boss/Base")
    m.finish(f, before, st)


def op_loft(m, st):
    secs = st["sections"]
    made = []
    for i, s in enumerate(secs):
        if "apex" in s:
            p = P(s["apex"]["point"])
            near = secs[i - 1] if i else secs[i + 1]
            n = unit(P(near["plane"]["normal"])) if "plane" in near else [0.0, 0.0, 1.0]
            sk = Sketch(m, m.plane_through(p, n))
            pt = sk.point(p)
            made.append((sk.close(), p, pt))
        else:
            fr = frame(s["plane"])
            sk = Sketch(m, m.plane_through(fr[0], fr[3]))
            q = draw_profile(sk, s["plane"], s["profile"])
            made.append((sk.close(), q, None))
    if st["mode"] != "new":
        raise Unsupported("a loft that joins or cuts")
    before = m.names()

    def call():
        m.doc.ClearSelection2(True)
        for i, (skf, q, pt) in enumerate(made):
            if pt is not None:
                # an apex is selected as the sketch point itself: a pick by position finds nothing in a window
                # that is not drawn
                m.select([pt], MARK_PROFILE, append=True)
            elif not m.ext.SelectByID2(skf.Name, "SKETCH", q[0] * M, q[1] * M, q[2] * M, i > 0, MARK_PROFILE,
                                       NULLDISP, 0):
                raise Refused("Loft: the profile %d could not be picked at %s" % (i + 1, fmt(q)))
        return m.fm.InsertProtrusionBlend2(False, False, False, 1.0, 0, 0, 1.0, 1.0, False, False, False, 0.0,
                                           0.0, 0, False, False, True, 0)
    f = m.feature(call, "Lofted Boss/Base")
    m.finish(f, before, st)


def op_hole(m, st):
    """Hole Wizard: the face is picked by a ray fired along the hole's direction onto the point, which is where
    SOLIDWORKS places the hole. The sizes are custom: the standard size only names a row of the table."""
    dia = F(st["d"])
    blind = st["depth"] is not None
    depth = F(st["depth"]) if blind else 0.0
    drill = math.pi / 2 if st.get("tip") == "cone" else math.pi       # a 90 degree point, or a flat bottom
    kind = st["kind"]
    vals = [0.0] * 12
    if kind == "simple":
        args = (swWzdHole, swStandardAnsiMetric, swAnsiMetricDrillSizes, "Ø10.0")
        vals[1] = drill
    elif kind == "counterbore":
        args = (swWzdCounterBore, swStandardAnsiMetric, swAnsiMetricSocketHeadCapScrew, "M5")
        vals[0], vals[1], vals[4] = F(st["cb_d"]) * M, F(st["cb_depth"]) * M, drill
    elif kind == "countersink":
        args = (swWzdCounterSink, swStandardAnsiMetric, swAnsiMetricFlatHead82, "M5")
        vals[0], vals[1], vals[4] = F(st["cs_d"]) * M, math.pi / 2, drill
    else:
        raise Unsupported("a %s hole" % kind)
    wizard_hole(m, st, lambda: m.fm.HoleWizard5(args[0], args[1], args[2], args[3],
                                                swEndCondBlind if blind else swEndCondThroughAll, dia * M, depth * M,
                                                0.0, *vals, "", False, False, False, False, False, False))


def wizard_hole(m, st, make):
    """The hole that make() cuts with the face at the step's point selected, then placed at the point."""
    p, d = P(st["at"]["point"]), unit(P(st["dir"]))
    bodies = m.bodies_for(st["body"])
    size = max(1e-6, max(math.dist(b0, b1) for b0, b1 in [body_box(b) for b in bodies]))
    eps = size * 1e-3
    s0 = add(p, d, -eps)

    def call():
        m.doc.ClearSelection2(True)
        if not m.ext.SelectByRay(s0[0] * M, s0[1] * M, s0[2] * M, d[0], d[1], d[2], eps * M / 10, swSelFACES,
                                 False, 0, 0):
            raise Refused("Hole Wizard: no face at %s along %s" % (fmt(p), fmt(d)))
        return make()
    f = m.feature(call, "Hole Wizard")
    # the position: where the face was picked; checked, and set if SOLIDWORKS put it elsewhere
    data = g(f, "GetDefinition")
    pts = list(g(data, "GetSketchPoints") or [])
    if len(pts) != 1:
        raise Refused("Hole Wizard: %d hole positions" % len(pts))
    sk = g(pts[0], "GetSketch")
    want = m.ses.apply(sk.ModelToSketchTransform, [c * M for c in p])
    have = [pts[0].X, pts[0].Y, pts[0].Z]
    if math.dist(want, have) > 1e-12:
        pts[0].SetCoords(want[0], want[1], want[2])
        m.doc.EditRebuild3()
        code, warning = m.error_code(f)
        if code and not warning:
            raise Refused("Hole Wizard: %s" % m.ses.enum_name("swFeatureError_e", code))


FITS = {"fine": swScrewClearanceClose, "medium": swScrewClearanceNormal, "coarse": swScrewClearanceLoose}


def op_std_hole(m, st):
    """Hole Wizard, standard ISO, at the size named, with no diameter given, so that SOLIDWORKS takes it from its
    table. ISO 273: a Hole of the Screw Clearances type, the fit fine, medium, coarse SOLIDWORKS's Close, Normal,
    Loose. ISO 2306: a Straight Tap of the Tapped hole type, set up as its dialog starts for that type and size
    (IWizardHoleFeatureData2.InitializeHole): its bore the tap drill of SOLIDWORKS's thread table, its thread
    cosmetic, not modelled; through only. Placed as for a hole."""
    blind = st["depth"] is not None
    tip = math.pi / 2 if st.get("tip") == "cone" else math.pi
    if st["standard"] == "ISO 2306":
        if blind:   # a blind Straight Tap made so cuts away most of a block, its tap drill's depth set or not
            raise Unsupported("a blind ISO 2306 hole")

        def make():
            data = m.fm.CreateDefinition(swFmHoleWzd)
            data.InitializeHole(swWzdTap, swStandardISO, swStandardISOTappedHole, st["size"], swEndCondThroughAll)
            return m.fm.CreateFeature(data)
    elif st["standard"] == "ISO 273":
        vals = [0.0] * 12                # as for a hole: SOLIDWORKS makes no feature with the unused ones -1
        vals[0], vals[1] = FITS[st["fit"]], tip

        def make():
            return m.fm.HoleWizard5(swWzdHole, swStandardISO, swStandardISOScrewClearances, st["size"],
                                    swEndCondBlind if blind else swEndCondThroughAll, 0.0,
                                    F(st["depth"]) * M if blind else 0.0, 0.0, *vals, "", False, False, False, False,
                                    False, False)
    else:
        raise Unsupported("a %s hole" % st["standard"])
    wizard_hole(m, st, make)


def body_box(b):
    v = list(g(b, "GetBodyBox"))
    return [c / M for c in v[:3]], [c / M for c in v[3:6]]


def op_scale(m, st):
    f = P(st["factors"])
    about = P(st["about"]["point"])
    uniform = f[0] == f[1] == f[2]
    if any(about):
        # a coordinate system whose origin is the start of a 3D-sketch line at the point: InsertCoordinateSystem
        # takes its origin with mark 1, and with no origin selected puts it at the part's origin
        pt = m.line3d(about, add(about, [1.0, 0.0, 0.0]))

        def make_cs():
            m.select([g(pt, "GetStartPoint2")], 1)
            return m.fm.InsertCoordinateSystem(False, False, False)
        cs = m.feature(make_cs, "Coordinate System")
        at = [c / M for c in list(g(m.ext.GetCoordinateSystemTransformByName(cs.Name), "ArrayData"))[9:12]]
        if math.dist(at, about) > 1e-9 * max(1.0, max(abs(c) for c in about)):
            raise RuntimeError("the coordinate system for the scale is at %s, not at %s" % (fmt(at), fmt(about)))
        typ, refs = swScaleAboutCoordinateSystem, [cs]
    else:
        typ, refs = swScaleAboutOrigin, []
    bodies = [m.body(n) for n in st["bodies"]]

    def call():
        m.doc.ClearSelection2(True)
        if refs:
            m.select(refs, 0, append=True)
        if len(bodies) != len(m.solids()):
            m.select(bodies, 1, append=True)
        return m.fm.InsertScale(typ, uniform, f[0], f[1], f[2])
    sf = m.feature(call, "Scale")
    if refs:
        used = g(g(sf, "GetDefinition"), "CoordinateSystem")
        if used is None or str(used.Name) != str(cs.Name):
            raise RuntimeError("the scale is not about the coordinate system made for it")


def op_vertex_chamfer(m, st):
    v = m.vertex_at(m.bodies_for(st["body"]), st["vertex"])
    d = P(st["d"])
    # SOLIDWORKS takes the three distances in the order of the vertex's edges (IVertex.GetEdges; checked on a box
    # corner), and the recipe gives them by axis: each edge's axis says which goes where
    order = []
    for e in list(g(v, "GetEdges") or []):
        a, b = [list(g(x, "GetPoint"))[:3] for x in (g(e, "GetStartVertex"), g(e, "GetEndVertex"))]
        k = max(range(3), key=lambda i: abs(a[i] - b[i]))
        order.append(k)
    if sorted(order) != [0, 1, 2]:
        raise Unsupported("a vertex chamfer of a corner that is not three axis edges")
    dist = [d[k] for k in order]

    def call():
        m.select([v])
        return m.fm.InsertFeatureChamfer(0, swChamferVertex, 0.0, 0.0, 0.0, dist[0] * M, dist[1] * M, dist[2] * M)
    m.feature(call, "Chamfer")


def op_move(m, st):
    R = [[F(x) for x in row] for row in st["rotation"]]
    t = P(st["translation"])
    sols = m.solids()
    if not sols:
        return
    if any(abs(R[i][j] - (1.0 if i == j else 0.0)) > 0 for i in range(3) for j in range(3)):
        # R = Rx(ax) Ry(ay) Rz(az). Move/Copy Body turns about Z first, then Y, then X (fixed axes), and takes
        # those angles in its RotAngleX, RotAngleY and RotAngleZ arguments in that order.
        ay = math.atan2(R[0][2], math.hypot(R[0][0], R[0][1]))
        az = math.atan2(-R[0][1], R[0][0])
        ax = math.atan2(-R[1][2], R[2][2])

        def rot():
            m.select(m.solids(), 1)
            return m.fm.InsertMoveCopyBody2(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, az, ay, ax, False, 1)
        m.feature(rot, "Move/Copy Body")
    if any(t):
        def move():
            m.select(m.solids(), 1)
            return m.fm.InsertMoveCopyBody2(t[0] * M, t[1] * M, t[2] * M, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, False, 1)
        m.feature(move, "Move/Copy Body")


def op_roundtrip(m, st):
    """Save As STEP (AP214, SOLIDWORKS's default) or IGES; in inches by setting the part's length unit to inches
    first (SOLIDWORKS writes the file in the document's unit); then the file opened as a new part."""
    if st["format"] not in ("step", "iges"):
        raise Unsupported("a %s file" % st["format"])
    path = os.path.join(m.ses.tmp, "roundtrip.step" if st["format"] == "step" else "roundtrip.igs")
    if os.path.exists(path):
        os.remove(path)
    if st.get("unit", "mm") == "inch":
        if not m.ext.SetUserPreferenceInteger(swUnitsLinear, 0, swINCHES):
            raise Refused("Document Properties: the part's length unit could not be set to inches")
    elif st.get("unit", "mm") != "mm":
        raise Unsupported("lengths in %s" % st["unit"])
    ok, (err, warn) = outcall(m.ext, "SaveAs3", [path, 0, swSaveAsOptions_Silent | swSaveAsOptions_Copy, NULLDISP,
                                                 NULLDISP], [pythoncom.VT_I4, pythoncom.VT_I4])
    if not ok or err or not os.path.exists(path):
        raise Refused("Save As %s: %s" % (st["format"].upper(), m.ses.enum_name("swFileSaveError_e", err)))
    m.close()
    imp = safe(lambda: m.sw.GetImportFileData(path))
    doc, (err,) = outcall(m.sw, "LoadFile4", [path, "r", imp if imp is not None else NULLDISP], [pythoncom.VT_I4])
    if doc is None:
        raise Refused("Open %s: %s" % (st["format"].upper(), m.ses.enum_name("swFileLoadError_e", err)))
    m.attach(doc)
    m.feats = {}


def op_measure(m, st, asked):
    sols = m.solids()
    shared = []                     # the volume the two bodies share, once it is worked out

    def common_volume():
        if not shared:
            a, b = sols
            r, (err,) = outcall(g(a, "Copy"), "Operations2", [SWBODYINTERSECT, g(b, "Copy")], [pythoncom.VT_I4])
            common = list(r or [])
            if err and err != swBodyOperationNoIntersect and not common:
                raise Refused("Intersect: %s" % m.ses.enum_name("swBodyOperationError_e", err))
            shared.append(m.mass(common).Volume / M ** 3 if common else 0.0)
        return shared[0]
    for what in st["what"]:
        if what == "inertia":
            hits = [b for b in sols if str(b.Name) == m.sw_name(st.get("body"))]
            if not hits and len(sols) == 1:
                hits = sols
            if len(hits) != 1:
                raise Refused("Mass Properties: no body %s among %d bodies" % (st.get("body"), len(sols)))
            mp = m.mass(hits)
            k = mp.Volume / mp.Mass / M ** 5            # kg m^2 at SOLIDWORKS' density -> mm^5 at density 1
            i = list(mp.GetMomentOfInertia(0))           # about the centre of mass, along the model axes
            asked.update(ixx=i[0] * k, iyy=i[4] * k, izz=i[8] * k, pxy=i[1] * k, pyz=i[5] * k, pzx=i[6] * k)
        elif what in ("interference", "clearance"):
            if len(sols) != 2:
                raise Refused("%s between %d bodies" % (what, len(sols)))
            if what == "interference":
                asked[what] = common_volume()
            elif common_volume() > 0:
                # bodies that overlap are 0 apart; ClosestDistance measures between their faces, and those need not
                # meet (a ball inside a void it overfills)
                asked[what] = 0.0
            else:
                d, _ = outcall(m.doc, "ClosestDistance", sols, [pythoncom.VT_VARIANT, pythoncom.VT_VARIANT])
                if d is None or d < 0:
                    raise Refused("Measure: no distance between the bodies")
                asked[what] = d / M
        else:
            measure_060(m, st, what, asked)


# ------------------------------------------------------------------ sheets (corpus 0.6.0)
swSheetBody = 1
swThickenSideOne, swThickenSideTwo, swThickenSideBoth = 0, 1, 2
MARK_KNIT = MARK_THICKEN = 1
KNIT_TOLERANCE = 0.00001        # mm: the recipe's (SOLIDWORKS' help gives 0.0001 as the least; its API takes this)


def sheets(m):
    return list(m.doc.GetBodies2(swSheetBody, False) or [])


def sheet_names(m):
    return {str(b.Name) for b in sheets(m)}


def sheet(m, name):
    hits = [b for b in sheets(m) if str(b.Name) == m.sw_name(name)]
    if not hits:
        raise Refused("there is no surface body %s" % name)
    return hits[0]


def name_new_sheet(m, before, name, what):
    new = [b for b in sheets(m) if str(b.Name) not in before]
    if not new:
        raise Refused("%s: SOLIDWORKS made no surface body" % what)
    m.call_it(new[0], name)
    return new[0]


def draw_curve(sk, pl, curve):
    """A sheet's curve: a closed profile, or an open chain of lines and tangent arcs written as a sweep path."""
    if curve["kind"] != "path":
        return draw_profile(sk, pl, curve)
    fr = frame(pl)
    at = P(curve["start"])
    first = on(fr, at)
    for seg in curve["segments"]:
        to = P(seg["to"])
        if seg["kind"] == "line":
            sk.line(on(fr, at), on(fr, to))
        else:
            c = P(seg["center"])
            right = seg["turn"] == "right"
            r = math.hypot(at[0] - c[0], at[1] - c[1])
            a0 = math.atan2(at[1] - c[1], at[0] - c[0])
            a1 = math.atan2(to[1] - c[1], to[0] - c[0])
            if right and a1 >= a0:
                a1 -= 2 * math.pi
            if not right and a1 <= a0:
                a1 += 2 * math.pi
            am = (a0 + a1) / 2
            sk.arc(on(fr, at), on(fr, to), on(fr, [c[0] + r * math.cos(am), c[1] + r * math.sin(am)]))
        at = to
    return first


def edge_box(e):
    """A box (low corner, high corner) in millimetres that holds the edge: its end points' for a line, its circle's
    centre and radius for an arc or circle (ICurve.IsLine, IsCircle, CircleParams); None for any other curve."""
    c = g(e, "GetCurve")
    if c is None:
        return None
    if g(c, "IsLine"):
        a, b = g(e, "GetStartVertex"), g(e, "GetEndVertex")
        if a is None or b is None:
            return None
        p = [x / M for x in list(g(a, "GetPoint"))[:3]]
        q = [x / M for x in list(g(b, "GetPoint"))[:3]]
        return [min(p[i], q[i]) for i in range(3)], [max(p[i], q[i]) for i in range(3)]
    if g(c, "IsCircle"):
        v = list(g(c, "CircleParams"))
        ctr, r = [x / M for x in v[:3]], v[6] / M
        return [ctr[i] - r for i in range(3)], [ctr[i] + r for i in range(3)]
    return None


def box_gap(box, p):
    lo, hi = box
    return math.sqrt(sum(max(lo[i] - p[i], 0.0, p[i] - hi[i]) ** 2 for i in range(3)))


def surface_key(face):
    """("plane", normal, point), ("cylinder", point, axis, radius) or ("sphere", centre, radius) of the face's
    surface in millimetres (ISurface.PlaneParams, CylinderParams, SphereParams); None for any other surface."""
    srf = g(face, "GetSurface")
    if g(srf, "IsPlane"):
        v = list(g(srf, "PlaneParams"))
        return ("plane", unit(v[:3]), [c / M for c in v[3:6]])
    if g(srf, "IsCylinder"):
        v = list(g(srf, "CylinderParams"))
        return ("cylinder", [c / M for c in v[:3]], unit(v[3:6]), v[6] / M)
    if g(srf, "IsSphere"):
        v = list(g(srf, "SphereParams"))
        return ("sphere", [c / M for c in v[:3]], v[3] / M)
    return None


def same_surface(a, b):
    """Whether two surface_key values are one surface: to 1e-9 of its size in place, 1e-12 in direction."""
    if a is None or b is None or a[0] != b[0]:
        return False
    size = 1.0 + max(abs(c) for c in a[1] + (a[2] if a[0] == "plane" else []))

    def near(x, y):
        return abs(x - y) <= 1e-9 * size
    if a[0] == "plane":
        return abs(abs(dot(a[1], b[1])) - 1) <= 1e-12 and near(dot(add(b[2], a[2], -1), a[1]), 0)
    if a[0] == "cylinder":
        if abs(abs(dot(a[2], b[2])) - 1) > 1e-12 or not near(a[3], b[3]):
            return False
        rel = add(b[1], a[1], -1)
        return near(math.dist(rel, [dot(rel, a[2]) * c for c in a[2]]), 0)
    return near(math.dist(a[1], b[1]), 0) and near(a[2], b[2])


def nearest_face(bodies, pt):
    best = None
    for b in bodies:
        for f in list(g(b, "GetFaces") or []):
            q = list(f.GetClosestPointOn(pt[0] * M, pt[1] * M, pt[2] * M))[:3]
            d = math.dist([c / M for c in q], pt)
            if best is None or d < best[0]:
                best = (d, f, [c / M for c in q])
    if best is None:
        raise Refused("no face near %s" % fmt(pt))
    return best


def face_normal(face, pt):
    """The face's outward normal at the point, as SOLIDWORKS evaluates its surface there (ISurface.EvaluateAtPoint,
    turned when the face runs against its surface)."""
    ev = list(method(g(face, "GetSurface"), "EvaluateAtPoint")(pt[0] * M, pt[1] * M, pt[2] * M))
    n = unit(ev[:3])
    return [-c for c in n] if g(face, "FaceInSurfaceSense") else n


def side_at(m, body, toward):
    """Whether `toward`'s direction runs along the sheet's own normal at its point."""
    pt, d = P(toward["point"]), P(toward["dir"])
    dist, face, q = nearest_face([body], pt)
    size = max(1.0, max(abs(c) for c in pt))
    if dist > 1e-6 * size:
        raise Refused("the point %s is %.3g from the sheet" % (fmt(pt), dist))
    return dot(face_normal(face, q), d) > 0


def op_sheet_patch(m, st):
    pl = st["plane"]
    fr = frame(pl)
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_profile(sk, pl, st["profile"])
    skf = sk.close()
    before = sheet_names(m)

    def call():
        m.select([skf])
        g(m.doc, "InsertPlanarRefSurface")
        return None
    m.feature(call, "Planar Surface")
    name_new_sheet(m, before, st["name"], "Planar Surface")


def op_sheet_extrude(m, st):
    pl = st["plane"]
    fr = frame(pl)
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_curve(sk, pl, st["curve"])
    skf = sk.close()
    d1, d2 = F(st["d1"]), F(st["d2"])
    if d1 == 0 and d2 != 0:
        depth1, depth2, sense = d2, 0.0, -1
    else:
        depth1, depth2, sense = d1, d2, 1
    rev = (sense > 0) != (dot(sk.normal, fr[3]) > 0)
    before = sheet_names(m)

    def call():
        m.select([skf])
        return m.fm.FeatureExtruRefSurface3(depth2 == 0, rev, 0, 0.0, swEndCondBlind, swEndCondBlind, depth1 * M,
                                            depth2 * M, False, False, False, False, 0.0, 0.0, False, False, False,
                                            False, False, False, False, False)
    m.feature(call, "Extruded Surface")
    name_new_sheet(m, before, st["name"], "Extruded Surface")


def op_sheet_revolve(m, st):
    pl = st["plane"]
    fr = frame(pl)
    sk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_curve(sk, pl, st["curve"])
    p, d = P(st["axis"]["point"]), unit(P(st["axis"]["dir"]))
    sk.line(p, add(p, d), construction=True)
    skf = sk.close()
    before = sheet_names(m)

    def call():
        m.select([skf])
        return m.fm.InsertRevolvedRefSurface(math.radians(F(st["angle"])), False, 0.0, 0)
    m.feature(call, "Revolved Surface")
    name_new_sheet(m, before, st["name"], "Revolved Surface")


def op_sheet_loft(m, st):
    secs = st["sections"]
    made = []
    for i, s in enumerate(secs):
        if "apex" in s:
            p = P(s["apex"]["point"])
            near = secs[i - 1] if i else secs[i + 1]
            n = unit(P(near["plane"]["normal"])) if "plane" in near else [0.0, 0.0, 1.0]
            sk = Sketch(m, m.plane_through(p, n))
            pt = sk.point(p)
            made.append((sk.close(), p, pt))
        else:
            fr = frame(s["plane"])
            sk = Sketch(m, m.plane_through(fr[0], fr[3]))
            q = draw_curve(sk, s["plane"], s["curve"])
            made.append((sk.close(), q, None))
    before = sheet_names(m)

    def call():
        m.doc.ClearSelection2(True)
        for i, (skf, q, pt) in enumerate(made):
            if pt is not None:
                m.select([pt], MARK_PROFILE, append=True)
            elif not m.ext.SelectByID2(skf.Name, "SKETCH", q[0] * M, q[1] * M, q[2] * M, i > 0, MARK_PROFILE,
                                       NULLDISP, 0):
                raise Refused("Lofted Surface: the profile %d could not be picked at %s" % (i + 1, fmt(q)))
        m.doc.InsertLoftRefSurface2(False, False, False, 1.0, 0, 0)
        return None
    m.feature(call, "Lofted Surface")
    name_new_sheet(m, before, st["name"], "Lofted Surface")


def op_sheet_sweep(m, st):
    path, sec = st["path"], st["section"]
    pathf, first, start, t, n = path_sketch(m, path)
    k = aligned(t)
    if k is not None:
        pl = m.plane(k, start[k])
    else:
        def call():
            m.select([first], 0)
            m.select([g(first, "GetStartPoint2")], 1, append=True)
            return m.fm.InsertRefPlane(swRefPlanePerpendicular, 0.0, swRefPlaneCoincident, 0.0, 0, 0.0)
        pl = m.feature(call, "Plane")
    sk = Sketch(m, pl)
    if sec["kind"] == "circle":
        sk.circle(start, F(sec["r"]))
    elif sec["kind"] == "segment":
        h = F(sec["h"]) / 2
        sk.line(add(start, n, -h), add(start, n, h))
    else:
        raise Unsupported("a sheet swept from a %s section" % sec["kind"])
    prof = sk.close()
    before = sheet_names(m)

    def call():
        m.select([prof], MARK_PROFILE)
        m.select([pathf], MARK_PATH, append=True)
        m.doc.InsertSweepRefSurface2(False, 0, False, False, 0, 0)
        return None
    m.feature(call, "Swept Surface")
    name_new_sheet(m, before, st["name"], "Swept Surface")


def op_sheet_offset(m, st):
    src = sheet(m, st["body"])
    along = side_at(m, src, st["toward"])
    faces = list(g(src, "GetFaces") or [])
    before = sheet_names(m)

    def call():
        m.select(faces)
        m.doc.InsertOffsetSurface(F(st["d"]) * M, not along)
        return None
    m.feature(call, "Offset Surface")
    name_new_sheet(m, before, st["name"], "Offset Surface")


def op_thicken(m, st):
    """Thicken: one side, or Thicken Both Sides, which puts the thickness it is given on each side (so t/2)."""
    src = sheet(m, st["body"])
    t = F(st["t"])
    if st.get("both"):
        side, t = swThickenSideBoth, t / 2
    else:
        side = swThickenSideOne if side_at(m, src, st["toward"]) else swThickenSideTwo
    before = m.names()

    def call():
        m.select([src], MARK_THICKEN)
        return m.fm.FeatureBossThicken(t * M, side, 0, False, False, False, True)
    m.feature(call, "Thicken")
    if m.name_new(before, st["body"]) is None:
        raise Refused("Thicken: SOLIDWORKS made no solid body")


def op_stitch(m, st):
    srcs = [sheet(m, n) for n in st["bodies"]]
    before, sbefore = m.names(), sheet_names(m) - {str(b.Name) for b in srcs}

    def call():
        m.select(srcs, MARK_KNIT)
        return m.fm.InsertSewRefSurface(True, True, True, KNIT_TOLERANCE * M, KNIT_TOLERANCE * M)
    m.feature(call, "Knit Surface")
    if m.name_new(before, st["name"]) is None:
        new = [b for b in sheets(m) if str(b.Name) not in sbefore]
        if new:
            m.call_it(new[0], st["name"])


def op_sheet_extend(m, st):
    src = sheet(m, st["body"])
    edges = m.edges_at([src], st["edge"])
    before = sheet_names(m)

    def call():
        m.select(edges)
        m.doc.InsertExtendSurface(False, 0, F(st["d"]) * M)
        return None
    m.feature(call, "Extend Surface")
    if m.sw_name(st["body"]) not in sheet_names(m):
        name_new_sheet(m, before, st["body"], "Extend Surface")


def body_box_diagonal(bodies):
    """The diagonal (mm) of the box round the bodies (IBody2.GetBodyBox)."""
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for b in bodies:
        bx = [c / M for c in list(b.GetBodyBox())[:6]]
        lo = [min(lo[i], bx[i]) for i in range(3)]
        hi = [max(hi[i], bx[i + 3]) for i in range(3)]
    return math.dist(lo, hi)


def trim_tool(m, tool, target):
    """The trim tool the contract asks for, the surface of the tool's face at its point continued as itself as far
    as needed: Offset Surface at a distance of 0 copies that face to a sheet of its own, and Extend Surface (Same
    surface: a plane stays a plane, a cylinder a cylinder) carries every edge of the copy as far as the diagonal of
    the box round the target and the tool. Returns the copy's name."""
    tb = sheet(m, tool["body"])
    pt = P(tool["point"])
    dist, face, _ = nearest_face([tb], pt)
    if dist > 1e-6 * max(1.0, max(abs(c) for c in pt)):
        raise Refused("the point %s is %.3g from the trim tool %s" % (fmt(pt), dist, tool["body"]))
    reach = body_box_diagonal([target, tb])
    before = sheet_names(m)

    def copy():
        m.select([face])
        m.doc.InsertOffsetSurface(0.0, False)
        return None
    m.feature(copy, "Offset Surface")
    new = [b for b in sheets(m) if str(b.Name) not in before]
    if len(new) != 1:
        raise Refused("Offset Surface: SOLIDWORKS made %d copies of the trim tool's face" % len(new))
    edges = [e for f in list(g(new[0], "GetFaces") or []) for e in list(g(f, "GetEdges") or [])]

    def extend():
        m.select(edges)
        m.doc.InsertExtendSurface(False, 0, reach * M)
        return None
    m.feature(extend, "Extend Surface")
    new = [b for b in sheets(m) if str(b.Name) not in before]
    if len(new) != 1:
        raise Refused("Extend Surface: SOLIDWORKS left %d copies of the trim tool's face" % len(new))
    return str(new[0].Name)


def op_sheet_trim(m, st):
    """Trim Surface (Standard), one trim tool at a time: the tool's face continued (trim_tool) selected, then the
    piece to keep selected at the keep point (one of the pieces IFeatureManager.GetPreTrimmedBodies gives, with the
    keep point as its selection point); then the continued copy is deleted (Delete/Keep Body)."""
    keep = P(st["keep"]["point"])
    for tool in st["tools"]:
        cname = trim_tool(m, tool, sheet(m, st["body"]))
        target = sheet(m, st["body"])
        tb = [b for b in sheets(m) if str(b.Name) == cname][0]
        before = sheet_names(m) - {str(target.Name)}

        def call():
            m.select([tb])
            if not m.fm.PreTrimSurface(False, True, False, False):
                raise Refused("Trim Surface: SOLIDWORKS did not take the trim tool")
            pieces = list(method(m.fm, "GetPreTrimmedBodies")(target) or [])
            if not pieces:
                raise Refused("Trim Surface: the trim tool does not cut the surface")
            piece = min(pieces, key=lambda p: nearest_face([p], keep)[0])
            sd = g(g(m.doc, "SelectionManager"), "CreateSelectData")
            sd.Mark = 0
            # SOLIDWORKS keeps the piece that holds the selection's point, whichever piece is passed: without a
            # point that is the origin
            sd.X, sd.Y, sd.Z = keep[0] * M, keep[1] * M, keep[2] * M
            if not piece.Select2(True, sd):
                raise Refused("Trim Surface: the piece at %s could not be selected" % fmt(keep))
            return m.fm.PostTrimSurface(False)
        m.feature(call, "Trim Surface")
        new = [b for b in sheets(m) if str(b.Name) not in before]
        if new and m.sw_name(st["body"]) not in sheet_names(m):
            m.call_it(new[0], st["body"])
        copy = [b for b in sheets(m) if str(b.Name) == cname]

        def delete():
            m.select(copy)
            return m.fm.InsertDeleteBody2(False)
        m.feature(delete, "Delete/Keep Body")
        if cname in sheet_names(m):
            raise Refused("Delete/Keep Body: the continued copy of the trim tool %s is still there" % tool["body"])


def sketch_x(sk):
    """The sketch's x axis in model space."""
    inv = method(sk.xf, "Inverse")()
    o, x = sk.m.ses.apply(inv, [0.0, 0.0, 0.0]), sk.m.ses.apply(inv, [1.0, 0.0, 0.0])
    return unit([x[i] - o[i] for i in range(3)])


def op_helix_sweep(m, st):
    """Helix/Spiral (pitch and revolutions) on a circle about the axis through the profile, then Swept Boss/Base of
    the profile along it, twist Follow Path (the profile keeps its place to the helix's own frame, which turns with
    it about the axis: it stays in the half plane through the axis). The helix starts in the profile's plane, at
    the profile's centre (a polygon: the mean of its corners), and runs by the right-hand rule along the axis."""
    ax, pl, prof = st["axis"], st["plane"], st["profile"]
    a0, d = P(ax["point"]), unit(P(ax["dir"]))
    pitch, turns = F(st["pitch"]), F(st["turns"])
    fr = frame(pl)
    psk = Sketch(m, m.plane_through(fr[0], fr[3]))
    draw_profile(psk, pl, prof)
    if prof["kind"] == "polygon":
        pts = [on(fr, q) for q in prof["points"]]
        q = [sum(x[i] for x in pts) / len(pts) for i in range(3)]
    else:
        q = on(fr, prof["center"])
    profile = psk.close()
    h0 = dot([q[i] - a0[i] for i in range(3)], d)
    c = add(a0, d, h0)
    rho = math.dist(q, c)
    hsk = Sketch(m, m.plane_through(c, d))
    hsk.circle(c, rho)
    n, xs = hsk.normal, sketch_x(hsk)
    u = unit([q[i] - c[i] for i in range(3)])
    start = math.atan2(dot(u, cross(n, xs)), dot(u, xs))      # from the sketch's x axis, about its normal
    back = dot(n, d) < 0                    # the helix rises along the sketch normal unless reversed; its turn is
    circle = hsk.close()                    # counter-clockwise about that normal unless clockwise

    def helix():
        m.select([circle])
        m.doc.InsertHelix(back, back, False, False, swHelixDefinedByPitchAndRevolution, pitch * turns * M,
                          pitch * M, turns, 0.0, start)
        return None
    path = m.feature(helix, "Helix/Spiral")
    mode = st["mode"]
    if mode not in ("new", "join", "cut"):
        raise Unsupported("a helical sweep that %ss" % mode)
    scope = mode != "new"
    target = m.body(st["target"]) if scope else None
    before = m.names()

    def call():
        m.select([profile], MARK_PROFILE)
        m.select([path], MARK_PATH, append=True)
        if scope:
            m.select([target], MARK_SCOPE, append=True)
        if mode == "cut":
            return m.fm.InsertCutSwept5(False, True, swTwistControlFollowPath, False, False, 0, 0, False, 0.0, 0.0, 0,
                                        0, True, False, 0.0, True, False, False, False, False, 0.0, 0)
        return m.fm.InsertProtrusionSwept4(False, True, swTwistControlFollowPath, False, False, 0, 0, False, 0.0, 0.0,
                                           0, 0, scope, scope, False, 0.0, True, False, 0.0, 0)
    f = m.feature(call, "Swept Cut" if mode == "cut" else "Swept Boss/Base")
    m.finish(f, before, st)


def sketch_points_model(m, sk, pts):
    inv = method(g(sk, "ModelToSketchTransform"), "Inverse")()
    return [[c / M for c in m.ses.apply(inv, [g(p, "X"), g(p, "Y"), g(p, "Z")])] for p in pts]


def drive(m, name):
    """Driving dimensions for a box's or a cylinder's fields, added to the step's own sketch (with the relations
    that keep it the shape it is: a box's sides horizontal and vertical, its least corner fixed; a cylinder's
    centre fixed) and its extrusion's depth: {field: [(dimension, factor)]}."""
    if name in m.driven:
        return m.driven[name]
    st, f = m.recipe.get(name), m.feats.get(name)
    if st is None or f is None or st["op"] not in ("box", "cylinder"):
        raise Unsupported("an edit of a %s step" % (st or {}).get("op", "missing"))
    skf = g(f, "GetFirstSubFeature")
    if skf is None or g(skf, "GetTypeName2") != "ProfileFeature":
        raise Refused("the %s step's feature has no sketch" % name)
    sk = g(skf, "GetSpecificFeature2")
    segs = list(g(sk, "GetSketchSegments") or [])
    depth = method(m.doc, "Parameter")("D1@%s" % g(f, "Name"))
    if depth is None:
        raise Refused("the %s step's extrusion has no depth dimension" % name)
    asked = m.sw.GetUserPreferenceToggle(swInputDimValOnCreate)
    m.select([skf])
    m.doc.EditSketch()
    try:
        m.sw.SetUserPreferenceToggle(swInputDimValOnCreate, False)
        m.doc.ClearSelection2(True)
        if st["op"] == "box":
            lines = [s for s in segs if g(s, "GetType") == 0]
            if len(lines) != 4:
                raise Refused("the box's sketch has %d lines" % len(lines))
            ends = [sketch_points_model(m, sk, [g(s, "GetStartPoint2"), g(s, "GetEndPoint2")]) for s in lines]
            along = [max(range(3), key=lambda k: abs(b[k] - a[k])) for a, b in ends]
            for s in lines:
                a, b = g(s, "GetStartPoint2"), g(s, "GetEndPoint2")
                m.select([s])
                m.doc.SketchAddConstraints("sgHORIZONTAL2D" if abs(g(b, "Y") - g(a, "Y")) < abs(g(b, "X") - g(a, "X"))
                                           else "sgVERTICAL2D")
            mn = P(st["min"])
            pts = list(g(sk, "GetSketchPoints2") or [])
            where = sketch_points_model(m, sk, pts)
            corner = min(range(len(pts)), key=lambda i: math.dist(where[i], mn))
            m.select([pts[corner]])
            m.doc.SketchAddConstraints("sgFIXED")
            dims = []
            for k in (0, 1):
                i = along.index(k)
                a, b = ends[i]
                mid = [(a[j] + b[j]) / 2 for j in range(3)]
                out = [0.0, 0.0, 0.0]
                out[1 - k] = -1.0 if mid[1 - k] <= mn[1 - k] + 1e-9 else 1.0
                at = add(mid, out, 3.0)
                m.select([lines[i]])
                dd = m.doc.AddDimension2(at[0] * M, at[1] * M, at[2] * M)
                if dd is None:
                    raise Refused("Smart Dimension: no dimension on the box's side")
                dims.append((g(dd, "GetDimension2", 0), 1.0))
            out = {"size": dims + [(depth, 1.0)]}
        else:
            arcs = [s for s in segs if g(s, "GetType") == 1]
            if len(arcs) != 1:
                raise Refused("the cylinder's sketch has %d circles" % len(arcs))
            c = arcs[0]
            m.select([g(c, "GetCenterPoint2")])
            m.doc.SketchAddConstraints("sgFIXED")
            ctr = sketch_points_model(m, sk, [g(c, "GetCenterPoint2")])[0]
            r = F(st["r"])
            ax = axis_of(st)
            side = unit(cross(ax, [1.0, 0.0, 0.0] if abs(ax[0]) < 0.9 else [0.0, 1.0, 0.0]))
            at = add(ctr, side, 1.5 * r)
            m.select([c])
            dd = m.doc.AddDimension2(at[0] * M, at[1] * M, at[2] * M)
            if dd is None:
                raise Refused("Smart Dimension: no dimension on the cylinder's circle")
            out = {"r": [(g(dd, "GetDimension2", 0), 2.0)], "h": [(depth, 1.0)]}
        m.doc.ClearSelection2(True)
    finally:
        m.sw.SetUserPreferenceToggle(swInputDimValOnCreate, asked)
        m.skm.InsertSketch(True)
    status = g(sk, "GetConstrainedStatus")
    if status in (swOverConstrained, swNoSolution, swInvalidSolution):
        raise Refused("Sketch: %s" % m.ses.enum_name("swConstrainedStatus_e", status))
    # by name: an IDimension reads and writes the configuration it was got in (its "this configuration")
    out = {k: [(str(g(dim, "FullName")).rsplit("@", 1)[0], f) for dim, f in v] for k, v in out.items()}
    m.driven[name] = out
    return out


def set_fields(m, name, fields, how):
    d = drive(m, name)
    for field, value in fields.items():
        if field not in d:
            raise Unsupported("an edit of a %s's %s" % (m.recipe[name]["op"], field))
        vals = [F(v) for v in value] if isinstance(value, list) else [F(value)]
        for (pname, k), v in zip(d[field], vals):
            dim = method(m.doc, "Parameter")(pname)
            if dim is None:
                raise Refused("%s: no dimension %s" % (name, pname))
            r = dim.SetSystemValue3(v * k * M, how, NULLDISP)
            if r:
                raise Refused("%s: %s could not be set to %s (%s)" % (name, field, value,
                                                                      m.ses.enum_name("swSetValueReturnStatus_e", r)))


def rebuilt(m, what):
    """ForceRebuild3; a feature left with an error is a refusal."""
    m.ses.messages()
    m.doc.ForceRebuild3(False)
    bad = []
    f = g(m.doc, "FirstFeature")
    while f is not None:
        code, warning = m.error_code(f)
        if code and not warning:
            bad.append("%s: %s" % (g(f, "Name"), m.ses.enum_name("swFeatureError_e", code)))
        f = g(f, "GetNextFeature")
    if bad:
        raise Refused("%s: %s" % (what, "; ".join(bad + m.ses.messages())))


def op_edit(m, st):
    """The step's driving dimensions set in every configuration, then a rebuild (SOLIDWORKS carries every later
    feature's references through it)."""
    set_fields(m, st["step"], st["set"], swSetValue_InAllConfigurations)
    rebuilt(m, "Rebuild after the edit")


def activate(m, name):
    """ShowConfiguration2, unless it is the active one already (SOLIDWORKS then answers False)."""
    cur = g(g(m.doc, "ConfigurationManager"), "ActiveConfiguration")
    if cur is not None and str(g(cur, "Name")) == name:
        return
    if not m.doc.ShowConfiguration2(name):
        raise Refused("the configuration %s could not be made active" % name)


def op_configurations(m, st):
    """A configuration per row (ConfigurationManager.AddConfiguration2), the row's values set in it alone (the
    step's driving dimensions, read in that configuration), then the rows asked made active in turn, each rebuilt.
    Not a Design Table: that is an Excel sheet."""
    cm = g(m.doc, "ConfigurationManager")
    for row in st["rows"]:
        for name in row["set"]:
            drive(m, name)
    for row in st["rows"]:
        cfg = cm.AddConfiguration2(row["name"], "", "", 0, "", "", True)
        if cfg is None:
            raise Refused("Add Configuration: SOLIDWORKS made no configuration %s" % row["name"])
        activate(m, row["name"])
        for name, fields in row["set"].items():
            set_fields(m, name, fields, swSetValue_InThisConfiguration)
        rebuilt(m, "Rebuild of configuration %s" % row["name"])
    for name in st["activate"]:
        activate(m, name)
        rebuilt(m, "Rebuild of configuration %s" % name)

def op_undo(m, st):
    """Edit > Undo (IModelDoc2.EditUndo2), each recipe step having been recorded as one undo object
    (IModelDocExtension.StartRecordingUndoObject, FinishRecordingUndoObject2). It answers nothing to check."""
    m.doc.EditUndo2(int(st["count"]))



def op_save_reopen(m, st):
    """Save As a SOLIDWORKS part, close it, open the file."""
    path = os.path.join(m.ses.tmp, "saved.sldprt")
    if os.path.exists(path):
        os.remove(path)
    ok, (err, warn) = outcall(m.ext, "SaveAs3", [path, 0, swSaveAsOptions_Silent, NULLDISP, NULLDISP],
                              [pythoncom.VT_I4, pythoncom.VT_I4])
    if not ok or err or not os.path.exists(path):
        raise Refused("Save As: %s" % m.ses.enum_name("swFileSaveError_e", err))
    m.close()
    doc, (err, warn) = outcall(m.sw, "OpenDoc6", [path, swDocPART, swOpenDocOptions_Silent, ""],
                               [pythoncom.VT_I4, pythoncom.VT_I4])
    if doc is None:
        raise Refused("Open: %s" % m.ses.enum_name("swFileLoadError_e", err))
    m.attach(doc)
    m.feats = {}


OPS_060 = {"sheet_patch": op_sheet_patch, "sheet_extrude": op_sheet_extrude, "sheet_revolve": op_sheet_revolve,
           "sheet_loft": op_sheet_loft, "sheet_sweep": op_sheet_sweep, "sheet_offset": op_sheet_offset,
           "thicken": op_thicken, "stitch": op_stitch, "sheet_extend": op_sheet_extend, "sheet_trim": op_sheet_trim,
           "helix_sweep": op_helix_sweep, "edit": op_edit, "configurations": op_configurations, "undo": op_undo,
           "save_reopen": op_save_reopen, "std_hole": op_std_hole, "resize_hole": op_resize_hole,
           "chamfer_angle": op_chamfer_angle, "fillet_variable": op_fillet_variable, "full_round": op_full_round,
           "split_face": op_split_face, "mesh_solid": op_mesh_solid, "sheet_base": op_sheet_base,
           "sheet_flange": op_sheet_flange}


# ------------------------------------------------------------------ measures (corpus 0.6.0)
# measures SOLIDWORKS Design Standard 2027 has no command for, through its API
NO_MEASURE = {
    "contains": "a point's place in a body (inside, on, outside): SOLIDWORKS's API has no point classification",
    "volume_at": "the body that holds a point: SOLIDWORKS's API has no point classification",
    "min_thickness": "a least wall thickness: Thickness Analysis is part of SOLIDWORKS Utilities, which SOLIDWORKS "
                     "Design Standard does not have",
    "compare": "the volumes two bodies do not share: Compare Geometry is part of SOLIDWORKS Utilities, which "
               "SOLIDWORKS Design Standard does not have",
    "undercut": "a count of undercut faces: Undercut Analysis colours faces and gives the API no count",
    "draft_angle": "a face's draft angle: Draft Analysis colours faces and gives the API no angle",
    "short_edges": "a count of short edges: the Check tool's short-edge search has no API",
    "cut_length": "a member's cut length: the worker does not drive weldment cut lists",
}
MEASURES_060 = {"topology", "distance", "section", "edge_length", "face_area", "curvature", "mesh", "flat_area"}
swSTLQuality, swSTLDeviation, swSTLAngleTolerance = 78, 2, 3              # user preferences (integer, double)
swExportStlUnits, swSTLBinaryFormat, swSTLDontTranslateToPositive = 211, 69, 71
swSTLShowInfoOnSave, swSTLPreview, swSTLComponentsIntoOneFile = 70, 191, 72
swSTLQuality_Custom, swLengthUnitMM = 3, 0


def shells(m, body):
    """(shells, inner shells) of a solid as SOLIDWORKS keeps them: its faces joined through their shared edges
    (IEdge.GetTwoAdjacentFaces2), the faces told apart by face IDs (IFace2.SetFaceId) set for this count; a shell is
    inner when its faces are (IFace2.GetShellType 1, a cavity)."""
    faces = list(g(body, "GetFaces") or [])
    for k, f in enumerate(faces):
        f.SetFaceId(k + 1)
    up = list(range(len(faces)))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for k, f in enumerate(faces):
        for e in list(g(f, "GetEdges") or []):
            for o in list(g(e, "GetTwoAdjacentFaces2") or []):
                j = (g(o, "GetFaceId") or 0) - 1 if o is not None else -1
                if 0 <= j < len(faces):
                    up[root(j)] = root(k)
    groups = {root(i) for i in range(len(faces))}
    inner = {root(i) for i, f in enumerate(faces) if g(f, "GetShellType") == 1}
    return len(groups), len(inner)


def topology(m, asked):
    """solids, voids (inner shells) and genus. SOLIDWORKS reports no genus: it is worked out per solid by
    Euler-Poincare, V - E + F - (L - F) = 2 (S - G), from SOLIDWORKS's own counts (IBody2 vertex and edge counts,
    each face's IFace2.GetLoopCount, the shells above). Two Parasolid forms the formula's counts need read right: a
    closed edge with no vertex (a circle) counts one vertex, and a face with no loops counts as the closed surface
    it is, a sphere (2) or, when SOLIDWORKS gives its surface as a torus (ISurface.IsTorus), a torus (0)."""
    sols = m.solids()
    voids = genus2 = 0
    for b in sols:
        s, inner = shells(m, b)
        edges = list(g(b, "GetEdges") or [])
        chi = g(b, "GetVertexCount") + sum(1 for e in edges if g(e, "GetStartVertex") is None) - len(edges)
        for f in list(g(b, "GetFaces") or []):
            loops = g(f, "GetLoopCount")
            chi += 2 - loops if loops else (0 if g(g(f, "GetSurface"), "IsTorus") else 2)
        voids += inner
        genus2 += 2 * s - chi                       # 2 G, an integer: kept whole until the end
    asked.update(solids=len(sols), voids=voids, genus=genus2 / 2)


def point_distance(m, sols, p):
    """The Measure tool's minimum distance from a sketch point at p to each face of the bodies (IMeasure, as the
    Measure dialog gives it, with Arc/Circle Measurements set to Minimum Distance: the default, Center to Center,
    measures to a cylinder's axis), the least of them."""
    m.doc.ClearSelection2(True)
    m.skm.Insert3DSketch(True)
    m.skm.AddToDB = True
    pt = m.skm.CreatePoint(p[0] * M, p[1] * M, p[2] * M)
    m.skm.AddToDB = False
    m.skm.Insert3DSketch(True)
    if pt is None:
        raise Refused("3D Sketch: SOLIDWORKS made no point at %s" % fmt(p))
    best = None
    for b in sols:
        for f in list(g(b, "GetFaces") or []):
            mt = g(m.ext, "CreateMeasure")
            mt.ArcOption = swMeasureArcCircle_MinimumDistance
            m.select([pt])
            m.select([f], append=True)
            ok = g(mt, "Calculate", NULLDISP)
            d = g(mt, "Distance") if ok else -1
            m.doc.ClearSelection2(True)
            if d is not None and d >= 0 and (best is None or d < best):
                best = d
    if best is None:
        raise Refused("Measure: no distance from %s to the body" % fmt(p))
    return best / M


def section_area(m, pl):
    """The section of the solids by the plane as SOLIDWORKS's Intersection Curve draws it (IModelDoc2.
    Sketch3DIntersections, the solids selected, in a sketch on a reference plane through the point, square to the
    normal), and the area of that sketch's regions from Section Properties (IModelDocExtension.
    GetSectionProperties2). Section Properties gives nothing for a plane through a solid (status 3), and nothing is
    cut: the sketch is only curves."""
    plane = m.plane_through(P(pl["point"]), P(pl["normal"]))
    m.doc.ClearSelection2(True)
    m.select([plane])
    m.skm.InsertSketch(True)
    try:
        m.doc.ClearSelection2(True)
        m.select(m.solids())
        m.doc.Sketch3DIntersections()
    finally:
        m.skm.InsertSketch(True)
    sk = m.last()
    segs = list(g(g(sk, "GetSpecificFeature2"), "GetSketchSegments") or []) \
        if g(sk, "GetTypeName2") == "ProfileFeature" else []
    if not segs:
        raise Refused("Intersection Curve: no curves where the plane meets the solids")
    m.doc.ClearSelection2(True)
    r = list(method(m.ext, "GetSectionProperties2")(oarr([sk])) or [])
    if not r or int(r[0]) != 0:
        raise Refused("Section Properties of the intersection sketch: %s" % {
            1: "invalid input", 2: "the sections are not in one plane", 3: "unable to compute section properties"}.get(
                int(r[0]) if r else -1, "no answer"))
    return r[1] / M ** 2


def mesh_out(m, chord):
    """Save As STL at the chord deviation asked (quality Custom), SOLIDWORKS's own export with its other settings as
    its dialog starts: binary, millimetres, the output moved to positive space (Do not translate STL output data to
    positive space off; the mesh's volume and closure do not depend on where it lies, but the file does: written in
    place, a cylinder's seam point can come out twice, with different low bits). The system options it needs are put
    back after. The file is measured by cadexact.mesh."""
    sw = m.sw
    ints = {swSTLQuality: swSTLQuality_Custom, swExportStlUnits: swLengthUnitMM}
    dbls = {swSTLDeviation: chord * M}
    togs = {swSTLBinaryFormat: True, swSTLDontTranslateToPositive: False, swSTLShowInfoOnSave: False,
            swSTLPreview: False, swSTLComponentsIntoOneFile: True}
    old = ({k: sw.GetUserPreferenceIntegerValue(k) for k in ints},
           {k: sw.GetUserPreferenceDoubleValue(k) for k in dbls},
           {k: sw.GetUserPreferenceToggle(k) for k in togs})
    path = os.path.join(m.ses.tmp, "mesh.stl")
    if os.path.exists(path):
        os.remove(path)
    try:
        for k, v in ints.items():
            sw.SetUserPreferenceIntegerValue(k, v)
        for k, v in dbls.items():
            sw.SetUserPreferenceDoubleValue(k, v)
        for k, v in togs.items():
            sw.SetUserPreferenceToggle(k, v)
        got = sw.GetUserPreferenceDoubleValue(swSTLDeviation) / M
        m.doc.ClearSelection2(True)             # with bodies selected (Mass Properties leaves them so) the file is empty
        ok, (err, warn) = outcall(m.ext, "SaveAs3", [path, 0, swSaveAsOptions_Silent | swSaveAsOptions_Copy,
                                                     NULLDISP, NULLDISP], [pythoncom.VT_I4, pythoncom.VT_I4])
    finally:
        for k, v in old[0].items():
            sw.SetUserPreferenceIntegerValue(k, v)
        for k, v in old[1].items():
            sw.SetUserPreferenceDoubleValue(k, v)
        for k, v in old[2].items():
            sw.SetUserPreferenceToggle(k, v)
    if not ok or err or not os.path.exists(path):
        raise Refused("Save As STL: %s" % m.ses.enum_name("swFileSaveError_e", err))
    return path, got


def measure_060(m, st, what, asked):
    if what == "topology":
        topology(m, asked)
    elif what == "distance":
        asked["distance"] = point_distance(m, m.bodies_for(st.get("body")), P(st["point"]))
    elif what == "section":
        asked["section"] = section_area(m, st["plane"])
    elif what == "edge_length":
        edges = m.edges_at(m.bodies_for(st.get("body")), st["edge"])
        mt = g(m.ext, "CreateMeasure")
        m.select(edges[:1])
        ok = g(mt, "Calculate", NULLDISP)
        n = g(mt, "Length") if ok else -1
        m.doc.ClearSelection2(True)
        if n is None or n < 0:
            raise Refused("Measure: no length for the edge at %s" % fmt(P(st["edge"]["point"])))
        asked["edge_length"] = n / M
    elif what == "face_area":
        for k, pick in enumerate(st["faces"]):
            asked["face_area.%d" % k] = g(m.face_at(m.bodies_for(st.get("body")), pick), "GetArea") / M ** 2
    elif what == "curvature":
        face = m.face_at(m.bodies_for(st.get("body")), st["face"])
        p = P(st["face"]["point"])
        r = list(g(face, "GetSurface").EvaluateAtPoint(p[0] * M, p[1] * M, p[2] * M) or [])
        if len(r) < 11:
            raise Refused("the face's surface gave no curvature at %s" % fmt(p))
        asked["curvature"] = max(abs(r[9]), abs(r[10])) * M        # 1/m -> 1/mm
    elif what == "flat_area":
        asked["flat_area"] = flat_area(m, st)
    elif what == "mesh":
        path, got = mesh_out(m, F(st["chord"]))
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from cadexact.mesh import measure as mesh_measure
        r = mesh_measure(path)
        asked.update(mesh_volume=r["volume"], watertight=1 if r.get("watertight") else 0)
    else:
        raise Unsupported(NO_MEASURE.get(what, "a measure of %r" % what))


OPS = {"box": op_box, "cylinder": op_cylinder, "cone": op_cone, "sphere": op_sphere, "torus": op_torus,
       "fillet": op_fillet, "chamfer": op_chamfer, "shell": op_shell, "offset_face": op_offset_face,
       "move_face": op_move_face, "delete_face": op_delete_face, "draft": op_draft,
       "pattern_linear": op_pattern_linear, "pattern_circular": op_pattern_circular, "mirror": op_mirror,
       "split": op_split, "extrude": op_extrude, "revolve": op_revolve, "sweep": op_sweep, "loft": op_loft,
       "hole": op_hole, "scale": op_scale, "vertex_chamfer": op_vertex_chamfer, "move": op_move,
       "roundtrip": op_roundtrip}
OPS.update(OPS_060)
# steps the worker does not drive: SOLIDWORKS has no such command (in Design Standard), or the worker does not drive it
NOT_OURS = {
    "lattice": "SOLIDWORKS has no lattice command",
    "subdiv": "SOLIDWORKS has no subdivision modelling",
    "pipe": "a routed pipe: Routing is part of SOLIDWORKS Premium, which SOLIDWORKS Design Standard is not",
    "frame": "the worker does not drive weldments (Structural Member) for 'frame'",
    "mold_split": "the worker does not drive the mold tools (Parting Line, Shut-off Surfaces, Tooling Split) for "
                  "'mold_split'",
    "mate": "the worker does not drive assemblies and mates for 'mate'",
    "link": "the worker does not drive derived parts (Insert Part) for 'link'",
    "combine": "the worker does not drive Combine across linked parts for 'combine'",
    "redo": "a redo of whole recipe steps: the worker records each step as one undo object (IModelDocExtension."
            "StartRecordingUndoObject) so that Undo takes a step at a time, and SOLIDWORKS's Redo (EditRedo2, or the "
            "Redo command) does not redo such an object",
}




def precheck(steps):
    """An item the worker cannot express in full is unsupported before anything is built."""
    for st in steps:
        op = st["op"]
        if op == "measure":
            for w in st["what"]:
                if w not in ("inertia", "interference", "clearance") and w not in MEASURES_060:
                    raise Unsupported(NO_MEASURE.get(w, "a measure of %r" % w))
        elif op not in OPS:
            raise Unsupported(NOT_OURS.get(op, "no SOLIDWORKS command for %r" % op))
        elif op == "roundtrip" and st["format"] not in ("step", "iges"):
            raise Unsupported("a %s file" % st["format"])


def build(m, steps, stages):
    precheck(steps)
    asked, vols = {}, []
    undoing = any(st["op"] == "undo" for st in steps)               # each step then one undo object
    for st in steps:
        op = st["op"]
        if "name" in st:
            m.recipe[st["name"]] = st
        record = undoing and op not in ("undo", "measure")
        if record:
            m.ext.StartRecordingUndoObject()
        if op == "measure":
            op_measure(m, st, asked)
        elif op in OPS:
            OPS[op](m, st)
        else:
            raise Unsupported("no SOLIDWORKS command for %r" % op)
        if record:
            m.ext.FinishRecordingUndoObject2(op, False)
        if stages:
            vols.append(m.total_volume())
    return asked, vols


def observe(m):
    sols = m.solids()
    obs = {"status": "built", "bodies": len(sols)}
    if not sols:
        obs["volume"] = 0.0
        return obs
    # every step built and SOLIDWORKS's mass properties then cannot measure the bodies (an
    # error of the call while SOLIDWORKS still runs, or a volume that is not finite): the
    # status unmeasured, in SOLIDWORKS's words (adapters/README.md)
    try:
        mp = m.mass(sols)
        vol = mp.Volume / M ** 3
    except pywintypes.com_error as e:
        if e.hresult in DEAD or gone(m.ses):
            raise
        return {"status": "unmeasured", "bodies": len(sols), "message": "mass properties: COM error %s: %s" % (
            e.hresult, e.excepinfo[2] if e.excepinfo and e.excepinfo[2] else e.strerror)}
    if not math.isfinite(vol):
        return {"status": "unmeasured", "bodies": len(sols), "message": "mass properties give the volume %r" % vol}
    obs["volume"] = vol
    obs["area"] = mp.SurfaceArea / M ** 2
    obs["centroid"] = [c / M for c in list(mp.CenterOfMass)[:3]]
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for b in sols:
        for k in range(3):
            for s in (-1.0, 1.0):
                v = [0.0, 0.0, 0.0]
                v[k] = s
                ok, q = outcall(b, "GetExtremePoint", v, [pythoncom.VT_R8] * 3)
                if not ok:
                    lo = None
                    break
                lo[k], hi[k] = min(lo[k], q[k] / M), max(hi[k], q[k] / M)
            if lo is None:
                break
        if lo is None:
            break
    if lo is not None:
        obs["bbox"] = {"min": lo, "max": hi}
    obs["valid"] = all((g(g(b, "Check3"), "Count") or 0) == 0 for b in sols)
    return obs


def item(ses, job):
    m = None
    step = "making the item's part"
    try:
        m = Model(ses)
        step = "building the item"
        asked, vols = build(m, job["build"], job.get("stages"))
        step = "measuring the result"
        obs = observe(m)
        if job.get("stages"):
            obs["stage_volumes"] = vols
        if asked and obs["status"] != "unmeasured":
            obs["measures"] = asked
    except Unsupported as e:
        obs = {"status": "unsupported", "message": str(e)}
    except Refused as e:
        obs = {"status": "refused", "message": str(e)}
    except pywintypes.com_error as e:
        obs = {"status": "crash", "message": "COM error %s: %s" % (e.hresult, e.excepinfo[2] if e.excepinfo and
                                                                   e.excepinfo[2] else e.strerror)}
        if e.hresult in DEAD or gone(ses):
            obs["sw_dead"] = True
    except Exception:
        if gone(ses):
            obs = {"status": "crash", "message": "SOLIDWORKS quit while %s" % step, "sw_dead": True}
        else:
            obs = {"status": "crash", "message": "adapter error: " + traceback.format_exc()[-600:]}
    finally:
        if m is not None:
            try:
                m.close()
            except Exception:
                pass
    # anything left open by this item (a document the STEP import opened, say) is closed too
    for title in list(ses.mine):
        safe(lambda: ses.sw.CloseDoc(title))
        ses.note(title, False)
    obs["id"] = job["id"]               # messages are made fit to publish by the runner
    return obs


def list_docs():
    """For the runner, from a process of its own: the titles of the documents open in the running SOLIDWORKS."""
    try:
        o = pythoncom.GetActiveObject("SldWorks.Application")
        sw = win32com.client.dynamic.Dispatch(o.QueryInterface(pythoncom.IID_IDispatch))
        print(json.dumps([str(g(d, "GetTitle")) for d in list(g(sw, "GetDocuments") or [])]))
    except pythoncom.com_error:
        print(json.dumps(None))


def main():
    if sys.argv[1:] == ["--docs"]:
        return list_docs()
    out = sys.stdout
    sys.stdout = sys.stderr                  # nothing but answers on the real standard output
    ses = None
    for line in sys.stdin:
        if not line.strip():
            continue
        job = json.loads(line)
        cmd = job.get("cmd", "item")
        try:
            if cmd == "hello":
                ses = Session(bool(job.get("start")), job.get("progid") or "SldWorks.Application", job.get("own_file"))
                left = job.get("adopt") or {}
                if left.get("pid") == ses.pid:       # left open in this SOLIDWORKS by a worker that died: closed
                    for title in left.get("titles") or []:
                        if title in ses.docs():
                            safe(lambda: ses.sw.CloseDoc(title))
                major = int(str(g(ses.sw, "RevisionNumber")).split(".")[0])
                ans = {"ok": True, "version": ses.version(), "pid": ses.pid, "docs": ses.docs(),
                       "progid": "SldWorks.Application.%d" % major}
            elif cmd == "docs":
                ans = {"ok": True, "docs": ses.docs(), "mine": sorted(ses.mine)}
            elif cmd == "setup":
                sw = ses.sw
                # CommandInProgress answers True whenever a program asks: it goes back to False, its state when no
                # program drives SOLIDWORKS
                ans = {"ok": True, "saved": {"FrameState": int(g(sw, "FrameState")), "CommandInProgress": False}}
                sw.FrameState = swWindowMinimized
                sw.CommandInProgress = True
            elif cmd == "restore":
                saved = job["saved"]
                ses.sw.CommandInProgress = bool(saved["CommandInProgress"])
                ses.sw.FrameState = int(saved["FrameState"])
                ans = {"ok": True}
            elif cmd == "exit_sw":
                if [d for d in ses.docs() if d not in ses.mine]:
                    ans = {"ok": False, "error": "SOLIDWORKS holds documents this adapter did not open"}
                else:
                    for d in ses.docs():
                        safe(lambda: ses.sw.CloseDoc(d))
                    ses.sw.ExitApp()
                    ans = {"ok": True}
            elif cmd == "quit":
                break
            else:
                others = [d for d in ses.docs() if d not in ses.mine]
                if others:
                    ans = {"stop": "SOLIDWORKS holds %d documents this adapter did not open" % len(others)}
                else:
                    ans = item(ses, job)
        except pywintypes.com_error as e:
            ans = {"ok": False, "error": "COM error %s" % e.hresult, "sw_dead": e.hresult in DEAD or gone(ses)}
        except Exception as e:
            ans = {"ok": False, "error": "%s: %s" % (type(e).__name__, e), "sw_dead": gone(ses)}
        out.write(json.dumps(ans) + "\n")
        out.flush()
    if ses is not None:
        shutil.rmtree(ses.tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
