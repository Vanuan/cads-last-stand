# cads-last-stand

**CAD's last stand.** A stress corpus for CAD programs in which every answer is known
exactly: 11,469 items in 150 families, each with its volume as a closed form or between
proven bounds. Nothing in it was produced by a CAD program. 4,595 of the items are the core
set: at most four of each design and 48 of each family, chosen by a fixed rule, never by
results.

## Results: **[theironchef.github.io/cads-last-stand](https://theironchef.github.io/cads-last-stand/)**

The site has the programs side by side, every release's history, and a viewer that draws
the expected shape of every item. A program's headline is its must-build exact rate on the
core set, with every subsystem weighing the same and, inside a subsystem, every family; it
needs a run on corpus 0.7.0, which all five programs have. The other columns compare all
five on the same 9,664 scored items, items of corpus 0.5.0 that 0.7.0 keeps, judged with
corpus 0.7.0:

| | run on corpus | headline | built exactly | refused or not built | defects |
|---|---|---|---|---|---|
| SolidCraft 0.66.0 | 0.7.0 | 94.8% | 94.3% | 5.5% | 0.30% |
| MitCad 0.91.0 | 0.7.0 | 96.1% | 94.6% | 3.4% | 1.97% |
| FreeCAD 26.3 | 0.7.0 | 87.6% | 74.4% | 11.1% | 14.16% |
| Fusion 2707.1.23 | 0.7.0 | 97.9% | 91.8% | 0.5% | 7.39% |
| SOLIDWORKS 2027 SP0.0 | 0.7.0 | 95.0% | 94.7% | 1.6% | 4.29% |

Of the last three columns, the first two are over the 7,045 of those items that must
build, and defects (a wrong body, an invalid one, a wrong number, no answer) over all
9,664. The headlines are not over the same items: each is over the core items its program
was asked, and an item its adapter marks unsupported is not asked. Of the 3,336 must-build
items of the core set, Fusion's headline is over 3,013 (its adapter marks 379 items of the
corpus unsupported), SolidCraft's over 3,131, MitCad's over 3,166, FreeCAD's over 3,095
and SOLIDWORKS' over 3,118; the site's side by side counts the five only on the 3,795 core
items all of them were asked. The full breakdown is in
[results/README.md](results/README.md). This is not a ranking: each program runs through
its own adapter, and all five adapters were written by the corpus's author.

## Use

Python 3.10 or later, standard library only.

```
python -m cadexact.gen --check                 # the corpus files are what the generator writes
python -m cadexact.verify                      # closed forms against reference solids
python -m unittest discover -s tests
python -m cadexact.judge results/FILE.jsonl    # judge one program's results
python -m cadexact.site                        # build the site into _site/
```

To run a program, write an adapter: [adapters/README.md](adapters/README.md) is the whole
contract. To add a result, commit `results/<program>-<version>.jsonl`; the site rebuilds on
every push to `main`.

## More

- [DESIGN.md](DESIGN.md): why the corpus is built this way, and what is and is not verified
- [results/README.md](results/README.md): the full breakdown and what each program fails on
- [docs/DERIVATIONS.md](docs/DERIVATIONS.md): where each closed form comes from
- [docs/REPOSITORY.md](docs/REPOSITORY.md): the files, the shape of an item, adding a family

## Licence

Apache-2.0.
