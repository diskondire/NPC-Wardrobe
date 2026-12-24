"""Small fictional dataset for exploring the schema without the game."""
import csv
from pathlib import Path


def generate(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    items, looks = [], []
    for number, (name, category, cue) in enumerate([
        ("Demo sneakers", "Shoes", "casual"),
        ("Demo blazer", "Jackets & Coats", "formal"),
    ], 1):
        pair = f"{number:016X}"
        items.append(dict(pair=pair, category=category, slot="demo", name=name,
                          evidence="example", kind="garment or gear", slot_id="demo",
                          cues=cue, hints=""))
        looks.append(dict(model_key="0x0000000000000001", model="Demo character",
                          kit="0x00000001", index_zero_based=number-1,
                          outfit_id=f"0x{number:08X}", style=cue, focus=cue,
                          cues=cue, weaker_cues="", categories=category,
                          prior_readback="table only", pairs=pair))
    for filename, records in [("Item-variants.csv",items), ("Outfit-clothing.csv",looks)]:
        path = folder / filename
        with path.open("x", newline="", encoding="utf8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
