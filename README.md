# NPC Wardrobe

Inspect predefined GTA VI outfits and export selected clothing records for a mod. This private, standalone research project targets **single-player 1.0.2.1 with VISE 0.9.7**.

| Directory | Purpose |
| --- | --- |
| [Explorer](explorer/) | Build a searchable offline HTML viewer from local CSV files. |
| [SDK](sdk/) | Query looks in Python and export ordered item and variant pairs as Luau or JSON. |
| [Research Tools](research/) | Generate model lists, read outfit kits through VISE and classify clothing. |
| Docs | Read the [research checkpoint](docs/checkpoint.md), [findings](docs/findings.md) and [trainer notes](docs/trainers.md). |
| Tests | Run offline checks with `python -B -m unittest`. |

## Start here

From the repository root with Python 3.11+, run `python -m explorer --demo` and open `local/demo/Clothing-catalogue.html`. The demo uses fictional identifiers.

For real data, follow the [first export guide](research/README.md) and [SDK examples](sdk/README.md). Python is a development dependency. A mod can bundle selected records and supply its own runtime code.

## Limits

The readers use build-specific tables and can cause frame hitches. Clothing labels are estimates. Matching component hashes cannot confirm visible fit or passenger behaviour. The separate experimental spawner, game assets, catalogues and raw logs stay local.

See [VISE and Kerosene credits](research/README.md#dependencies-and-credits).
See the [standalone research handoff](docs/consolidation.md) for offline verification and local laboratory sources.
