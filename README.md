# NPC Wardrobe

Browse predefined GTA VI outfits, look up the components behind a character’s appearance, and export selected looks for a mod.

| Choose a starting point | What you get | Needs a running game? |
| --- | --- | --- |
| [Explorer](explorer/) | Searchable HTML catalogue you can open offline | No |
| [SDK](sdk/) | Python queries, Luau data modules and JSON exports | No |
| [Research Tools](research/) | VISE readers and scripts to generate your own catalogue | Only for live reads |

## Try it without the game

From the repository root with Python 3.11 or newer, run the following commands. The demo uses fictional identifiers and needs no additional packages.

```sh
python -m explorer --demo
python -m sdk.export local/demo 0x0000000000000001 local/demo/shoes.json --category Shoes
```

Open **local/demo/Clothing-catalogue.html** to see the two sample outfits. Inspect **shoes.json** to see the export format. The exporter refuses to overwrite an existing file.

## Use real data

Start with [one model in Research Tools](research/README.md). The live readers target single-player GTA VI 1.0.2.1 with VISE 0.9.7. The component pass temporarily streams clothing and may cause frame hitches. The readers do not spawn or dress NPCs.

Use [the SDK export guide](sdk/README.md#use-the-results-without-python-in-the-game) to generate just the records your mod needs. Your mod supplies its own runtime code. Players do not need this repository or Python to use a bundled data module.

## For developers

- [Trainer integration](docs/trainers.md) covers model keys, outfit IDs and component matching.
- [Validation findings](docs/findings.md) separate catalogue coverage from in-game evidence.
- Run `python -B -m unittest` to test the tools offline.
- Updating an older checkout? Use `python -m explorer`, `python -m sdk.export` and `python -m research.scope` from the root. Import `Wardrobe` from `sdk`. Existing export folders still work.

Private research preview. Game assets and local exports stay outside Git. Built with [VISE and Kerosene research](research/README.md#dependencies-and-credits).
