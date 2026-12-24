# NPC Wardrobe

Find a GTA VI character’s predefined outfits and inspect their clothing before spawning the character. Use the offline viewer to browse a local export, or query it from Python.

**Research preview** · Single-player GTA VI 1.0.2.1 · VISE 0.9.7 · Python 3.11+

| I want to… | Start here |
| --- | --- |
| Try one character in my own game | [First export](docs/quickstart.md) |
| Search by garment or style | [Python examples and CSV fields](docs/api.md) |
| Use the data in a Luau or C++ mod | [Export a small module or JSON file](docs/api.md#use-the-results-without-python-in-the-game) |
| Add outfit browsing to a trainer | [Trainer integration notes](docs/trainers.md) |
| Check how reliable the results are | [Findings and limitations](docs/findings.md) |

## Try a query

After the [first export](docs/quickstart.md), run this from the repository root.

```python
from wardrobe import Wardrobe

db = Wardrobe("local")
model = next(iter(db.models))
for look in db.looks(model, category="Shoes"):
    print(look["outfit_id"], look["categories"])
```

The reader never creates a character or equips clothing. The optional second pass temporarily requests wardrobe assets and can cause frame hitches. The viewer and Python queries run offline.

## What’s included

- A list reader and an optional clothing reader for VISE
- A local catalogue generator and searchable HTML viewer
- Python queries, [offline tests](docs/quickstart.md#offline-tests) and a [validation report](docs/findings.md)

Generate the data locally. The repository excludes game assets and private logs. No RydeME installation is required.

Built using research from [VISE](https://github.com/letilav0/VISE) and [Kerosene](https://github.com/ACDevkit/Kerosene). See [dependencies and credits](docs/quickstart.md#dependencies-and-credits) for exact versions.
