"""The helical sweeps' volumes, integrated over the swept set without the closed form."""
import math
import unittest
from fractions import Fraction as Q

from cadexact import judge

ITEMS = [i for i in judge.load_items().values() if i["family"].startswith("helix.")]


def section(profile, u):
    """The profile's v interval at distance u from the axis (the profiles are convex)."""
    if profile["kind"] == "circle":
        cu, cv = (float(Q(x)) for x in profile["center"])
        r = float(Q(profile["r"]))
        if abs(u - cu) >= r:
            return None
        h = math.sqrt(r * r - (u - cu) ** 2)
        return cv - h, cv + h
    pts = [tuple(float(Q(x)) for x in p) for p in profile["points"]]
    vs = []
    for (u0, v0), (u1, v1) in zip(pts, pts[1:] + pts[:1]):
        if (u0 - u) * (u1 - u) < 0 or (u0 == u1 == u):
            vs += [v0, v1] if u0 == u1 else [v0 + (v1 - v0) * (u - u0) / (u1 - u0)]
        elif u0 == u:
            vs.append(v0)
    return (min(vs), max(vs)) if vs else None


def swept(st, nr=300, nt=360):
    """The volume of the set the profile sweeps: at each (r, t) the union of the profile's
    v interval raised by p (t + 2 pi k) / 2 pi for every k with t + 2 pi k inside the
    sweep, times r dr dt."""
    prof, p, n = st["profile"], float(Q(st["pitch"])), float(Q(st["turns"]))
    if prof["kind"] == "circle":
        c, r = float(Q(prof["center"][0])), float(Q(prof["r"]))
        ulo, uhi = c - r, c + r
    else:
        us = [float(Q(x[0])) for x in prof["points"]]
        ulo, uhi = min(us), max(us)
    dr, dt = (uhi - ulo) / nr, 2 * math.pi / nt
    total = 0.0
    for i in range(nr):
        u = ulo + (i + 0.5) * dr
        s = section(prof, u)
        if s is None:
            continue
        for j in range(nt):
            t = (j + 0.5) * dt
            ivs = []
            k = 0
            while t + 2 * math.pi * k <= 2 * math.pi * n:
                rise = p * (t + 2 * math.pi * k) / (2 * math.pi)
                ivs.append((s[0] + rise, s[1] + rise))
                k += 1
            ivs.sort()
            length, end = 0.0, -math.inf
            for a, b in ivs:
                if b > end:
                    length += b - max(a, end)
                    end = b
            total += u * dr * dt * length
    return total


class Helix(unittest.TestCase):
    def test_every_helical_volume(self):
        self.assertTrue(ITEMS)
        for it in ITEMS:
            st = [s for s in it["build"] if s["op"] == "helix_sweep"][0]
            want = (float(Q(it["expected"]["volume"]["lo"])) + float(Q(it["expected"]["volume"]["hi"]))) / 2
            cyl = [s for s in it["build"] if s["op"] == "cylinder"]
            if cyl:
                c = math.pi * float(Q(cyl[0]["r"])) ** 2 * float(Q(cyl[0]["h"]))
                want = want - c if st["mode"] == "join" else c - want
            got = swept(st)
            self.assertAlmostEqual(got / want, 1.0, delta=2e-3, msg=it["id"])


if __name__ == "__main__":
    unittest.main()
