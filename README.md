# cads-last-stand

**CAD's last stand.** A stress corpus for CAD programs in which every answer is known
exactly: 10,413 items in 150 families, each with its volume as a closed form or between
proven bounds. Nothing in it was produced by a CAD program.

## Results: **[theironchef.github.io/cads-last-stand](https://theironchef.github.io/cads-last-stand/)**

The site has the programs side by side, every release's history, and a viewer that draws
the expected shape of every item. The newest release of each program, on the 9,696 scored
items all five were asked:

| | built exactly | valid requests refused | defects |
|---|---|---|---|
| SolidCraft 0.64.0 | 92.1% | 7.7% | 0.29% |
| FreeCAD 26.3 | 75.6% | 9.1% | 15.05% |
| MitCad 0.85.0 | 93.8% | 4.2% | 2.00% |
| Fusion 2707.1.23 | 91.8% | 0.5% | 7.36% |
| SOLIDWORKS 2027 SP0.0 | 94.7% | 1.6% | 4.32% |

The first two columns are over the 7,077 items that must build; defects (a wrong body, an
invalid one, a wrong number, no answer) are over all 9,696. All of them are items of
corpus 0.5.0: SolidCraft, MitCad, FreeCAD and Fusion have also been run on the 421 items
that 0.6.0 added, but SOLIDWORKS has not ([results/README.md](results/README.md)). This is
not a ranking: each program runs through its own adapter, and all five adapters were
written by the corpus's author.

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
