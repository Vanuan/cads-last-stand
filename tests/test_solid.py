import unittest
from fractions import Fraction as Q
from cadexact import solid as S
from cadexact import numeric
from cadexact.exact import PI, enclose


def inside(bounds, x):
    lo, hi = enclose(x, 120)
    return bounds[0] <= lo and hi <= bounds[1]


class Solid(unittest.TestCase):
    def check(self, node, exact, rel=None, budget=6000):
        lo, hi = S.volume_bounds(node, budget)
        self.assertTrue(inside((lo, hi), exact), (lo, hi, exact))
        mid = enclose(exact, 120)[0]
        self.assertLess(hi - lo, mid, "bounds too wide to mean anything")
        n = numeric.volume(node, 160)
        self.assertLess(abs(n - float(mid)), float(mid) * 0.004, "numeric check off by over 0.4%")
        # round trip through JSON
        self.assertEqual(S.from_json(S.to_json(node)), node)

    def test_primitives(self):
        self.check(S.box((0, 0, 0), (3, 4, 5)), 60, Q(1, 1000))
        self.check(S.cyl(2, 5), PI * 20)
        self.check(S.sphere(3), PI * 36)
        self.check(S.cone(3, 1, 4), PI * 4 * 13 / 3)
        self.check(S.torus(5, 2), 2 * PI * PI * 5 * 4, Q(1, 2))
        self.check(S.rbox((0, 0, 0), (2, 3, 4), 1),
                   24 + 2 * (6 + 8 + 12) + PI * 9 + PI * Q(4, 3), Q(1, 2))

    def test_axes_and_pose(self):
        self.check(S.cyl(2, 5, base=(1, 2, 3), axis="+x"), PI * 20)
        self.check(S.cyl(2, 5, base=(1, 2, 3), axis="+y"), PI * 20)
        M = S.matmul(S.rot_axis("z", Q(3, 5), Q(4, 5)), S.rot_axis("x", Q(5, 13), Q(12, 13)))
        self.assertTrue(S.is_rotation(M))
        self.check(S.place(S.box((0, 0, 0), (3, 4, 5)), (100, -50, 7), M), 60, Q(1, 2))
        # the +x cylinder really lies along x
        c = S.cyl(1, 10, axis="+x")
        self.assertTrue(S.contains(c, (9, 0, 0)))
        self.assertFalse(S.contains(c, (0, 0, 9)))
        self.assertFalse(S.contains(c, (-1, 0, 0)))
        c = S.cyl(1, 10, axis="+y")
        self.assertTrue(S.contains(c, (0, 9, 0)))
        self.assertFalse(S.contains(c, (0, -1, 0)))

    def test_booleans(self):
        b = S.box((0, 0, 0), (10, 10, 4))
        h = S.cyl(2, 4, base=(5, 5, 0))
        self.check(S.diff(b, h), 400 - PI * 16)
        self.check(S.union(b, S.cyl(2, 3, base=(5, 5, 4))), 400 + PI * 12)
        self.check(S.inter(S.cyl(2, 8, base=(-4, 0, 0), axis="+x"),
                           S.cyl(2, 8, base=(0, -4, 0), axis="+y")), Q(16 * 8, 3), Q(1, 2))
        self.check(S.inter(S.sphere(5), S.half((0, 0, -1), -3)), PI * 4 * (15 - 2) / 3, budget=40000)

    def test_a_part_too_thin_to_sample_fails_by_name(self):
        """The interference of a pin 0.0001 too big for its hole: a ring the lines along Z
        miss. verify says so, and does not call the closed form wrong."""
        from cadexact import verify
        r = Q(49999, 10000)
        ring = S.diff(S.cyl(5, 25), S.cyl(r, 25))
        lo, hi = enclose(PI * (25 - r * r) * 25, 30)
        _, problems, _ = verify._one(("ring", S.to_json(ring), str(lo), str(hi), None, 0.01))
        self.assertTrue(any(p.startswith("too thin for the sampled check") for p in problems), problems)
        # a ring 0.1 thick, which the first grid misses in part and four times the lines
        # resolve, and one 1 thick, which the first grid resolves, agree
        for r in (Q(49, 10), Q(4)):
            lo, hi = enclose(PI * (25 - r * r) * 25, 30)
            ring = S.diff(S.cyl(5, 25), S.cyl(r, 25))
            _, problems, _ = verify._one(("ring", S.to_json(ring), str(lo), str(hi), None, 0.01))
            self.assertEqual(problems, [], r)


if __name__ == "__main__":
    unittest.main()
