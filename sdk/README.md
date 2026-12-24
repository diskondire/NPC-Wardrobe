# SDK

[Project home](../README.md) · [Explorer](../explorer/README.md) · [Findings](../docs/findings.md)

Run from the repository root with a [completed export](../research/README.md). The library reads two CSV files and makes no game calls.

```python
from sdk import Wardrobe

db = Wardrobe("local")
key = "0x05FE32FB3876D61D"
for row in db.looks(key, cue="formal", category="Shoes"):
    print(row["outfit_id"], row["style"], row["cues"])

for part in db.components(key, "0x0340C39B"):
    print(part["category"], part["name"] or "unnamed", part["evidence"])
```

- `looks(model_key, *, cue=None, category=None)` yields row copies in table order. Both filters must match when supplied. A formal cue can also appear on a mixed outfit.
- `components(model_key, outfit_id, *, include_all=False)` yields item copies in kit order. Duplicate parts stay intact. Set include_all to True for raw comparisons. The default hides base and unknown slots, which may include unidentified garments.
- Unknown keys raise KeyError. All CSV fields are strings. Always use the model key together with the outfit ID.

## Files

| File | Purpose |
| --- | --- |
| inventory.csv | List status and outfit IDs for every scoped model |
| VISE-outfits.json | Ordered lists selected for component reads |
| VISE-garment-kits.json | Raw kit graph, definitions and conflicts |
| Outfit-clothing.csv | One row per model and outfit, including ordered pairs |
| Item-variants.csv | One row per distinct pair with label, category and evidence |
| Prior-readback-checks.csv | Optional comparisons against earlier observations |
| Clothing-summary.json | Coverage and label counts |
| Clothing-catalogue.html | Self-contained offline viewer |

Split the pairs field on spaces. Each 16-digit key contains eight hex digits of pack followed by eight of item. Join it to the pair column of Item-variants.csv.

## Reading the evidence

An exact label matches item and pack. An alias uses a documented same-pack alternative. A holder match follows zero-record children to the record holder. Item-only and family hints remain separate. Unmapped and ambiguous entries retain their hashes.

The style column preserves mixed cues. The focus column prioritizes a single specific cue paired with casual basics. An unclassified look has insufficient evidence. None of these fields verifies rendering or occupation.

## Optional inputs

To compare historical observations, put Appearance-evidence.csv in the export folder before classification. It needs key, outfit, pairs and times. The comparison preserves duplicate counts.

To combine disjoint completed exports for the same build, run `python -m research.combine local/combined local/set1 local/set2`. Classify and generate the viewer using local/combined as the folder.

## Use the results without Python in the game

Python is a build-time dependency. A mod can use a small generated file instead of importing the reader or running a Python process. From the repository root, after the first export, choose one of these examples.

```powershell
python -m sdk.export local 0x05FE32FB3876D61D local/looks.luau --outfit 0x0340C39B
python -m sdk.export local 0x05FE32FB3876D61D local/looks.json --category Shoes
```

Use --cue formal to include looks containing a formal cue, including mixed looks. The exporter refuses to overwrite existing files. Review the chosen entries and applicable distribution terms before packaging any generated data.

| Consumer | How to use it |
| --- | --- |
| VISE Luau script | Place the generated module in the script's library folder and import it with require. |
| C++ trainer or desktop viewer | Parse the JSON array with the project's own JSON library. Keep model and pair values as strings until conversion to unsigned 64-bit integers. |
| Python catalogue or editor | Import Wardrobe directly as shown above. |

Each record contains model, outfit and an ordered pairs array. The Luau module returns the 32-bit outfit ID as a number. JSON keeps it as a hex string. Both preserve 64-bit keys as strings. Use all pairs for reconstruction, including body parts. Do not remove duplicates silently.

```luau
local looks = require("looks")
local selected = looks[1]
vise.log(string.format("%s has %d parts", selected.model, #selected.pairs))
```

This module contains data only. A trainer still owns asset streaming, character creation, application, readback and cleanup. Applying a rebuilt collection can leave the reported outfit ID empty. Compare the complete item and variant pairs.
