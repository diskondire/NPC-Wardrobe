# Research checkpoint

[Project home](../README.md) · [Catalogue methodology](findings.md) · [SDK](../sdk/README.md)

## Native exception S45 · 25 December 2026

[Pair-level evidence](../research/native-readback-S45.json) for GTA VI 1.0.2.1 and VISE 0.9.10. Keep the original kit, shortlist and offline results intact. For exact passenger readback, exclude only the recorded model and outfit together. Match the canonical ASCII model/outfit string with a slash between the two 0x-prefixed uppercase keys to reproduce the SHA-256 reference.

Group 3 rider 2 failed the first check. The original ride recorded no component delta. Three subsequent isolated hidden subjects in the same process each rebuilt all 41 pairs before application. Keep the model, original request and collection loaded and copy a fresh snapshot on the first tick at or after 250, 500, 750 and 1,000 ms from application. All 12 terminated copies returned the same 40 ordered pairs. Item 15 was absent while item 17 survived in their shared unnamed slot. Deletion was confirmed and releases completed after each trial.

In 1,104 older comparisons, eight other looks had 11 slot overlaps. Each lost the earlier entry. A conflict during application or readback is plausible. The test does not establish a visual defect or justify filtering other looks by slot. Recheck this exact pair on changed builds with the same retained protocol before reconsidering it.

## RydeME handoff

- Use the existing 1,651-model, 21,463-outfit catalogue as an offline source. Select records by model key **and** outfit ID. These counts describe wardrobe coverage only.
- Reuse the SDK to export a reviewed subset as Luau or JSON. Preserve ordered pairs, duplicate counts and 64-bit identifiers. A bundled export needs no Python, GitHub access or separate wardrobe install at runtime.
- The local spawner demonstrates how to hold an outfit request, build the collection, apply it to an owned NPC and compare complete item pairs twice. The reported outfit ID can be empty after application. Keep ownership checks, release temporary resources and confirm cleanup before another trial.
- Treat exact model/outfit matches as integration candidates only. Preserve mission and location checks in production. The diagnostic allowed an active mission. It did not test vehicle entry, riding, behaviour, longer-term persistence or visual fit.

## Evidence boundaries

The live results below come from a separate standalone diagnostic. The repository readers do not spawn characters. Ultra Fast checks targeted about 250 and 500 ms after application. Each comparison includes pack and item with multiplicity. A stable difference is a failed match. Count the latest completed result per model, keeping previous attempts in the audit trail.

The local evidence is kept under the ignored local directory. The combined folder holds the catalogue. The assessment, forced plan, per-attempt log, per-model results and tagged runs remain separate from production. The spawner and generated trial scripts stay local to avoid accidental execution.

## Ultra Fast native results through F21

GTA VI 1.0.2.1 with VISE 0.9.7. The 629 candidates came from the 963 additional models. Each had at least one look that passed the clothing screen.

| Latest outcome per model | Models |
| --- | ---: |
| Exact after starting with different components | 219 |
| Exact with the target already present | 370 |
| Stable but different components | 28 |
| Target load timed out | 1 |
| Unstable or missing readback | 1 |
| Collection insertion refused | 1 |
| Technical hold, untested | 9 |
| **Total** | **629** |

**589 exact matches among 620 attempted models.** Only the 219 changed appearances directly demonstrate a transition to the requested components. None of the 28 mismatches count as passes. The final F21 trial matched all 66 components for cs_dj_pretzel.

Across 622 attempts including retries, the logs confirmed 619 removals and three attempts with no spawn. The F02 and F03 timeouts concerned the same model. F17 refused a truncated readback and the F18 retry matched. F20 stopped on a refused insertion before creation. The historical seven-model random-outfit check in the findings is separate and is not added to these totals.

For local review, use `local/forced-results.csv` for one outcome per candidate and `local/forced-attempts.csv` for retries and pair differences. The target column on an untested row records the proposed outfit only.
