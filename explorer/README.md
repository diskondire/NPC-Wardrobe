# Explorer

Turn local wardrobe records into a searchable, self-contained HTML file. Run commands from the repository root.

| Input | Command |
| --- | --- |
| Fictional demo | `python -m explorer --demo` |
| [First live export](../research/README.md) | `python -m explorer local` |
| Another export folder | `python -m explorer path/to/export` |

Open **Clothing-catalogue.html** in the selected folder. Demo files go in **local/demo**. The viewer uses **Outfit-clothing.csv** and **Item-variants.csv**. It needs no web server, Python process or game session once generated.

1. Search for a character, outfit ID, item key or garment.
2. Filter by style or prior readback status. Select a model and expand an outfit.
3. Include base and unknown components to inspect every pair. Unidentified slots can still contain garments.

A match indicates agreement with a prior item readback. It does not verify visible fit. Use the [SDK](../sdk/README.md) to export a selected look. Never use demo identifiers in the game.
