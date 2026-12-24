# Validation report

GTA VI 1.0.2.1 · VISE 0.9.7 · Single-player

## Live wardrobe reads

| Population | Models | Model and outfit combinations |
| --- | ---: | ---: |
| Initial component pass | 688 | 15,863 |
| Additional component pass | 963 | 5,600 |
| **Combined component coverage** | **1,651** | **21,463** |
| Additional list-only records | 833 | 8,451 |

The two component passes produced 645,344 component occurrences and 40,443 distinct item and pack combinations. The combined export retained 11 definition conflicts. An additional 46 queried keys were unresolved and 11 records lacked a key. Missing results do not prove that a model has no outfits.

## Offline classification

| Measure | Outfits |
| --- | ---: |
| At least one recognized clothing or accessory category | 21,431 |
| At least one supported garment or accessory name | 21,402 |
| At least one style cue | 20,128 |
| Multiple style cues | 5,250 |
| No style cue | 1,335 |

These counts overlap. The focus filter left 416 mixed results after giving specific cues priority over casual basics. Unnamed parts are retained. Some names are inferred through a parent, and some slots may be hidden in gameplay.

## Separate in-game checks

Of 1,104 earlier readback combinations, 1,092 matched every pair. Seven differed in hair or hair color and five included unnamed differences.

A separate diagnostic reviewed all 963 additional models. It found 629 with at least one look matching an everyday clothing screen. It then restricted live testing to a narrow selection of civilian roles with standard rigs and movement, and required every listed look to pass because the game chose the outfit. Seven models qualified. Another 16 within that role selection had mixed eligibility.

Seven single spawns returned stable short readbacks, matched their respective catalogue pairs and had confirmed removal. This checks seven game-selected looks out of 70 listed across those models. No ride behaviour or visual fit was validated. The separate diagnostic is excluded from this reader repository.

See [the integration notes](trainers.md) for how to use these results without treating a label as a compatibility guarantee.
