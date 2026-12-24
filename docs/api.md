# Python and export reference

Run from the repository root with a [completed export](quickstart.md). The library reads two CSV files and makes no game calls.

```python
from wardrobe import Wardrobe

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

To combine disjoint completed exports for the same build, run `python combine.py local/combined local/set1 local/set2`. Classify and generate the viewer using local/combined as the folder.
