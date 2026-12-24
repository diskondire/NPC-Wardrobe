# Research Tools

[Project home](../README.md) · [Explorer](../explorer/README.md) · [Findings](../docs/findings.md)

Start with one model in single-player free roam. Use the exact supported build. The scripts rely on build-specific memory layouts. They start automatically when VISE loads them.

## Dependencies and credits

Install Git and Python 3.11 or newer. Use VISE 0.9.7 with GTA VI 1.0.2.1 for the two live passes. Kerosene does not need to be installed in the game. From the repository root, prepare fresh local source checkouts.

```powershell
git clone https://github.com/letilav0/VISE.git refs/vise
git -C refs/vise checkout --detach 76e5dab6a5d1f429a4323a86f4b5f10b5ce341d9
git clone https://github.com/ACDevkit/Kerosene.git refs/kero
git -C refs/kero checkout --detach aabebecc18709a9af2806f5972e1ed8faa83bd23
```

[VISE](https://github.com/letilav0/VISE/blob/76e5dab6a5d1f429a4323a86f4b5f10b5ce341d9/docs/re-deep/wardrobe-ped-models-1.0.2.1.md) supplies the model catalogue, read interface and wardrobe layout. [Kerosene](https://github.com/ACDevkit/Kerosene/blob/aabebecc18709a9af2806f5972e1ed8faa83bd23/research/wardrobe/NOTES.md) supplies kit research and garment naming. The classifier imports Python helpers from the pinned Kerosene checkout. Use trusted, unmodified sources. Respect upstream terms when redistributing your own work.

## 1. Select a model

```powershell
python -m research.scope refs local/scope.csv a_f_m_aa_corporate_formal_mixed_high_00
```

Omit the model name to generate all 2,530 VISE entries. The generator refuses to overwrite an existing scope. Keep all output under the ignored local directory.

| Column | Meaning |
| --- | --- |
| model | Upstream name |
| vise_key | 0x followed by 16 uppercase hex digits |
| lab_permission | ListOnly by default. Manual or Batch enables the component pass |

For this one-model example, change ListOnly to Manual in the CSV before continuing. Keep unsupported models, animals and player characters at ListOnly. Neither permission launches a spawn test.

## 2. Read outfit IDs

```powershell
$game = Read-Host "Game directory containing vise.log"
$log = Join-Path $game "vise.log"
python -m research.inventory local/scope.csv local S01
```

Copy local/scan.luau into the game's scripts directory. Wait for `[NPCLooks S01] end` in vise.log, then remove that script. Use unique uppercase letters and digits for each new run tag, up to eight characters.

```powershell
python -m research.inventory local/scope.csv local S01 --log $log
```

Inspect local/inventory.csv. The example model had 40 IDs in our run. If you need only IDs, stop here. If no models qualify for clothing retrieval, review the scope and inventory before proceeding.

## 3. Read clothing components

```powershell
python -m research.collect_garments local --prepare G01
```

Copy local/garments.luau into scripts. Wait for `[Cloth G01] end` then remove it. This pass temporarily streams one model’s outfit at a time. Frame hitches are possible.

```powershell
python -m research.collect_garments local --runs G01 --log $log
python -m research.classify_garments local refs
python -m explorer local
```

Open local/Clothing-catalogue.html. Select an outfit to see clothing names and evidence. Check the box to include base appearance and unknown components.

## Recover an interrupted pass

Remove the active reader and investigate any error. Before restarting the game, archive completed records and prepare the remaining work.

```powershell
python -m research.collect_garments local --runs G01 --log $log --partial --prepare G02
```

Run the new script as in step 3. If both runs are in the same log, collect with `--runs G01 G02 --log $log`. If the log was replaced, save just the tagged G02 lines to local/G02.log and run `python -m research.collect_garments local --runs G01 G02` using the archived logs. The final merge checks completed blocks and rejects incomplete coverage.

## Offline tests

```powershell
python -B -m unittest
```

The unit tests use synthetic data and need neither game access nor upstream checkouts. See the [API guide](../sdk/README.md) for further examples.
