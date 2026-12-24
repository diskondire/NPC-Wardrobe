# NPC Wardrobe

Standalone, experimental tools for inspecting GTA VI 1.0.2.1 single-player wardrobe data with VISE 0.9.7. No NPC creation, equipment changes, or game memory writes. The optional garment pass temporarily streams wardrobe assets. It may cause significant frame hitches.

## Quick start

Use Python 3.11+, Git and your own local installation. No player mod or Kerosene installation is required. These scripts need trusted local checkouts of [Kerosene](https://github.com/ACDevkit/Kerosene) at aabebecc18709a9af2806f5972e1ed8faa83bd23 and [VISE](https://github.com/letilav0/VISE) at 76e5dab6a5d1f429a4323a86f4b5f10b5ce341d9 under refs/kero and refs/vise for classification. Use fresh checkouts at those commits. The classifier imports the pinned Kerosene kit parser and label helpers. Keep generated files in local/.

Generate a local list with `python scope.py refs local/scope.csv`. To select one model append its name, e.g. `a_f_m_aa_corporate_formal_mixed_high_00`. The helper refuses to overwrite an existing file and sets every entry to ListOnly. Review the list before use. To try the component reader, change only the rows for the reviewed human models to Manual. Keep animals, player models and unsupported entries at ListOnly.

Alternatively prepare local/scope.csv with columns model,vise_key,lab_permission. Use the model's name and its uppercase 16-digit VISE hex key with 0x prefix. A blank key stays unresolved. Only explicitly reviewed human models labelled Manual or Batch are selected for component inspection. Any other label means list only. These labels do not authorize spawning.

1. Generate a list reader with `python inventory.py local/scope.csv local S01`. Copy local/scan.luau into the VISE scripts folder during single-player free roam. It runs once on load. Wait for the matching end record in vise.log, remove the script, then run the same command with `--log PATH_TO_VISE_LOG`.
2. Inspect local/inventory.csv. To retrieve components for the reviewed subset run `python collect_garments.py local --prepare G01`. Deploy local/garments.luau the same way. Remove it after the end record. Keep unique alphanumeric tags for each attempt.
3. Run `python collect_garments.py local --runs G01 --log PATH_TO_VISE_LOG`. After interruptions use --partial --prepare G02 and retain completed logs. Supply all tags in order for the final merge. Investigate any native errors before resuming.
4. Run `python classify_garments.py local refs` and `python garment_viewer.py local`. Open local/Clothing-catalogue.html offline.
5. Run `python -B -m unittest` for offline checks.

The model key and outfit ID together identify a look. The second word of the model look record points by hash to a loaded kit. Zero-pack entries reference other kits. Preserve pair order and multiplicity. Use the 16-digit pack-then-item key to join Outfit-clothing.csv with Item-variants.csv. The optional Appearance-evidence.csv input uses key,outfit,pairs,times with space-separated pairs for prior readback comparisons.

See [VISE's wardrobe layout](https://github.com/letilav0/VISE/blob/76e5dab6a5d1f429a4323a86f4b5f10b5ce341d9/docs/re-deep/wardrobe-ped-models-1.0.2.1.md) and [Kerosene's kit research](https://github.com/ACDevkit/Kerosene/blob/aabebecc18709a9af2806f5972e1ed8faa83bd23/research/wardrobe/NOTES.md). The list pass uses checked reads. The component pass assumes human catalogue 0 and one active request. Never infer spawn safety, garment visibility, fit or eligibility from these results. Names and style cues are estimates. Retain unknowns and review mixed evidence.

Private research project. No game assets, personal game logs, upstream catalogues or third-party source trees are distributed.

## Python queries

After generating the CSV reports, use the library from the repository root. Supply the full string key including the 0x prefix.

```python
from wardrobe import Wardrobe
db = Wardrobe("local")
key = next(iter(db.models))
for look in db.looks(key, category="Shoes"):
    parts = list(db.components(key, look["outfit_id"]))
    print(look["outfit_id"], look["style"], parts)
```

Use include_all=True on components to include body parts and unidentified components. The default omits those. An unrecognized component can still be a garment. The focus column makes outfits with one specific cue plus everyday basics easier to filter while retaining all evidence in cues. A focus is not an approval. Exact and alias matches are distinct from inherited holder names and weaker family hints. Nine conflicts in the first study involved variant counts. The collector preserves conflicting values and blocks inheritance through those definitions.

For disjoint completed datasets from the same build use `python combine.py local/combined local/set1 local/set2` then classify and generate the viewer in local/combined. Copy any desired prior readback CSV into the combined directory before classification. Keep raw inputs local, review the scope CSV yourself, and never load scripts supplied by an untrusted source.

## Validation snapshot

On GTA VI 1.0.2.1 with VISE 0.9.7 in offline single-player, a previous 688-model inventory yielded 15,863 looks. The follow-up read added 963 models with 5,600 looks. The combined pass resolved 645,344 component occurrences across 21,463 model/outfit pairs. No new NPCs were created. Another 833 held models returned 8,451 list entries without clothing requests. Forty-six queried keys remained unresolved. Eleven other names lacked a VISE key. Missing lists are not evidence of empty wardrobes.

The classifier found cues for 20,128 outfits including 5,250 with multiple cues. The optional focus filter retained 416 mixed results after setting aside generic casual cues alongside one more specific cue. There were 1,335 unclassified outfits and 11 conflicting definitions. None of the 963 new models were spawn-tested by this procedure. Of 1,104 earlier readback combinations, 1,092 matched all pairs. Seven differed in hair or hair color and five in unnamed components. Do not treat a kit as proof of appearance in gameplay.

This snapshot is a local experiment. Results depend on game and plugin versions. The full-speed reader can cause frame hitches. The code and local exports remain separate.
