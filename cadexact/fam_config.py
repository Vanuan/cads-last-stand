"""Configurations: one model and a table of sizes, each row a part of its own.

A block with a through hole and one rounded edge is built once; a `configurations` step
then gives it a table whose rows set the block's size and the hole's radius, and makes
rows active one after the other. The part left is the one built directly at the last
active row's sizes, with every feature on what it was attached to when first built (as
for a history edit). Every row gives a value to every field the table sets. A row
made active and then left for another must leave nothing of itself behind.

The expected values are those of the part at the last row, so they need nothing but the
closed form of a rounded, holed block. One placement and one size per design.
"""
from .exact import PI, q
from . import solid as S
from .fam_base import family, box_step, cyl_step, box_area
from .item import Core, D, pick

SUB = "configuration"
LABEL = "application"
ONE = {"_scales": ["1"], "_poses": ["origin"]}
ROWS = {"S": {"A": {"size": [40, 30, 20]}, "H": {"r": 5}},
        "L": {"A": {"size": [100, 40, 25]}, "H": {"r": 8}}}
SIZES = {"S": (40, 30, 20, 5), "L": (100, 40, 25, 8), "base": (60, 40, 25, 5)}


def _part(a, b, c, r):
    """(reference, volume, area) of an a x b x c block with its edge along x at y = 0,
    z = c rounded with radius 5 and a hole of radius r through it along Z at (30, 20)."""
    strip = S.diff(S.box((0, 0, c - 5), (a, 5, c)), S.cyl(5, a, base=(0, 5, c - 5), axis="+x"))
    ref = S.diff(S.diff(S.box((0, 0, 0), (a, b, c)), strip), S.cyl(r, c, base=(30, 20, 0)))
    v = q(a * b * c - 25 * a) + PI * (q(25 * a) / 4 - r * r * c)
    area = q(box_area(a, b, c) - 10 * a - 50) + PI * (q(5 * a + 25) / 2 - 2 * r * r + 2 * r * c)
    return ref, v, area


def _table():
    rows = []
    for name in ("S", "L"):
        rows.append({"name": name, "set": {st: {f: ([D(x) for x in v] if isinstance(v, list) else D(v))
                                                for f, v in fields.items()} for st, fields in ROWS[name].items()}})
    return rows


# 0.7.0: other tables, each row (a, b, c, r[, h]): the block's size, H's radius and, where
# the block is taller than H, H's height. Every row keeps the hole clear of the round and
# of the block's faces: a >= 30 + r + 1, b >= 20 + r + 1, 20 - r > 5, 5 < c <= H's height.
TABLES = {
    "T1": {"P": (50, 30, 10, 3), "Q": (80, 60, 25, 12)},
    "T2": {"A1": (35, 25, 6, 1), "B1": (120, 50, 20, 14), "C1": (60, 40, 25, 5)},
    "T3": {"D": (70, 50, 40, 6, 40), "E": (45, 35, 15, 4, 15)},
    "T4": {"F": (100, 100, 25, 10), "G": (40, 27, 12, 6), "K": (200, 30, 8, 2)},
}
ADDED = [("T1", "P"), ("T1", "Q"), ("T1", "Q,P"), ("T1", "P,Q"), ("T1", "Q,P,Q"),
         ("T2", "A1"), ("T2", "B1"), ("T2", "B1,A1"), ("T2", "C1,A1"), ("T2", "A1,C1,B1"),
         ("T3", "D"), ("T3", "E,D"), ("T3", "D,E"), ("T3", "E"),
         ("T4", "F,G,K"), ("T4", "K,F"), ("T4", "G")]


def _row_set(row):
    a, b, c, r = row[:4]
    out = {"A": {"size": [D(a), D(b), D(c)]}, "H": {"r": D(r)}}
    if len(row) > 4:
        out["H"]["h"] = D(row[4])
    return out


def _row_words(name, row):
    a, b, c, r = row[:4]
    w = "%s, the block %s x %s x %s and H's radius %s" % (name, a, b, c, r)
    return w + (" and height %s" % row[4] if len(row) > 4 else "")


def _added(table, rows):
    order = rows.split(",")
    tab = TABLES[table]
    for row in tab.values():
        a, b, c, r = row[:4]
        if not (a >= 31 + r and b >= 21 + r and 20 - r > 5 and 5 < c <= (row[4] if len(row) > 4 else 25)):
            raise ValueError("row %s: the hole is not clear of the round and the faces" % (row,))
    build = [box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), 5, 25, mode="cut", target="A"),
             {"op": "fillet", "body": "A", "r": D(5), "edges": [pick((30, 0, 25), 5)]},
             {"op": "configurations", "rows": [{"name": n, "set": _row_set(tab[n])} for n in tab], "activate": order}]
    ref, v, area = _part(*tab[order[-1]][:4])
    traps = {"table ignored": _part(*SIZES["base"])[1]}
    if order[0] != order[-1] and tab[order[0]][:4] != tab[order[-1]][:4]:
        traps["first row kept"] = _part(*tab[order[0]][:4])[1]
    text = ("A 60 x 40 x 25 block with a corner at the origin, a hole of radius 5 through it along Z at (30, 20) (the "
            "cylinder H, 25 high, cut from the bottom face) and its edge from (0, 0, 25) to (60, 0, 25) rounded with "
            "radius 5. Then a configuration table with %d rows: %s. Make %s active."
            % (len(tab), "; ".join(_row_words(n, tab[n]) for n in tab), " and then ".join("row " + o for o in order)))
    return Core("config.table", SUB, dict(table=table, rows=rows), text, build, ref=ref, volume=v, area=area,
                traps=traps)


@family("config.table", SUB, [], [dict(ONE, rows=r) for r in ("S", "L", "L,S")]
        + [dict(ONE, table=t, rows=r, _since="0.7.0") for t, r in ADDED],
        "A rounded, holed block with a table of two size rows: a small block, and a long one "
        "with a wider hole. Each row made active (and the long row then left for the small "
        "one) must give the part built directly at that row's sizes.", label=LABEL)
def config_table(rows, table=None):
    if table is not None:
        return _added(table, rows)
    order = rows.split(",")
    build = [box_step("A", (0, 0, 0), (60, 40, 25)), cyl_step("H", (30, 20, 0), 5, 25, mode="cut", target="A"),
             {"op": "fillet", "body": "A", "r": D(5), "edges": [pick((30, 0, 25), 5)]},
             {"op": "configurations", "rows": _table(), "activate": order}]
    ref, v, area = _part(*SIZES[order[-1]])
    traps = {"table ignored": _part(*SIZES["base"])[1]}
    if len(order) > 1:
        traps["first row kept"] = _part(*SIZES[order[0]])[1]
    text = ("A 60 x 40 x 25 block with a corner at the origin, a hole of radius 5 through it along Z at (30, 20) (the "
            "cylinder H, 25 high, cut from the bottom face) and its edge from (0, 0, 25) to (60, 0, 25) rounded with "
            "radius 5. Then a configuration table with two rows: S, the block 40 x 30 x 20 and H's radius 5; "
            "L, the block 100 x 40 x 25 and H's radius 8. Make %s active." % " and then ".join("row " + o for o in order))
    return Core("config.table", SUB, dict(rows=rows), text, build, ref=ref, volume=v, area=area, traps=traps)
