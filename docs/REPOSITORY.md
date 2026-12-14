# The repository

## Layout

| | |
|---|---|
| `corpus/items.jsonl` | the corpus: one item per line |
| `corpus/manifest.json` | counts and the SHA-256 of the items file |
| `cadexact/exact.py` | exact real numbers and certified enclosures, integers only |
| `cadexact/solid.py` | reference solids and proven volume brackets |
| `cadexact/numeric.py` | numerical integration, the one module with floats, used only to cross-check |
| `cadexact/fam_*.py` | the families: recipe, reference solid and closed forms side by side |
| `cadexact/shapes.py` | turned bodies and rounded blocks with their exact volumes: what the feature chains are made of |
| `cadexact/depth.py` | how deep each family is built: where the 10,000-item budget goes |
| `cadexact/quad.py` | proven bounds on the integrals that have no closed form |
| `cadexact/gen.py` | the generator |
| `cadexact/verify.py` | closed forms against reference solids |
| `cadexact/judge.py` | verdicts and reports |
| `cadexact/mesh.py` | exact measurement of an exported mesh |
| `cadexact/leangen.py` | writes the Lean theorems |
| `lean/` | Lean 4 + Mathlib: enclosures of every Tier A value, and the laws |
| `adapters/` | the adapter contract and adapters |
| `viewer/` | a web page that draws each item from its reference solid |
| `cadexact/site.py`, `site/` | the static results site and its page |
| `results/` | raw observations, one file per program and version |
| `docs/DERIVATIONS.md` | where each closed form comes from |

## An item

```json
{
  "id": "bool.hole.…", "family": "bool.hole", "subsystem": "boolean",
  "class": "regular", "accept": ["exact"],
  "axes": {"scale": "1", "pose": "origin"},
  "brief": "A 60 x 40 x 25 block with a through hole of radius 5 …",
  "build": [{"op": "box", …}, {"op": "cylinder", "mode": "cut", …}],
  "reference": ["diff", ["box", …], ["pose", …, ["cyl", "5", "25"]]],
  "expected": {
    "bodies": 1,
    "volume": {"exact": "60000 - 625*pi", "lo": "58036.5045915063792259608",
               "hi": "58036.5045915063792259609", "tier": "A", "lean": "CadExact.Values.v_…"},
    "area": {…}, "centroid": […], "bbox": {…},
    "measures": {"ixx": {…}, …}
  },
  "band": {"volume": "…", "area": "…", "measures": {"ixx": "…", …}},
  "stages": […], "traps": {…}, "discrimination": "…", "weak": false
}
```

## What is verified

| | how |
|---|---|
| the corpus is reproducible byte for byte | CI regenerates and compares |
| every published bound encloses its closed form | integer interval arithmetic; for the 7,662 Tier A volumes and every other value of that form (5,610 theorems), Lean 4 with Mathlib |
| every proven enclosure (Tier P) contains the true value | by hand, in docs/DERIVATIONS.md; **not** machine-checked |
| the rules used in the derivations (join, cut, contact, move, turn, scale) | Lean 4 with Mathlib |
| each volume formula matches its reference solid | proven brackets and numerical integration to 0.4% |
| each moment of inertia matches its reference solid | numerical integration of the second moments, in every placement, to 1% of their sum |
| the volume two overlapping bodies share | checked as a solid of its own where it is thick enough to sample |
| area and centre-of-mass formulas | derived by hand; **not** cross-checked here. Most feature chains on blocks give only an upper bound on the area |
| that a formula is the reference solid's volume, formally | **not done**; the ball and the block show the shape of it |

See [DESIGN.md §11](../DESIGN.md#11-what-is-verified-and-what-is-not) for the limits.

## Adding a family

A family is one function in `cadexact/fam_*.py` that returns the recipe, the reference solid
and the closed forms for one parameter set. Then:

```
python -m cadexact.gen        # regenerate the corpus
python -m cadexact.verify     # the closed form must agree with the reference solid
python -m cadexact.leangen    # regenerate the Lean theorems
```

A family is admitted only with a closed form. A shape whose volume is known only
numerically does not belong here.
