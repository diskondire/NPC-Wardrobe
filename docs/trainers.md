# Using wardrobe data in a trainer

A practical first feature is a searchable outfit picker for a selected model. The reader can populate it before any NPC is created.

1. Identify the selected model by its full 64-bit key.
2. Enumerate its outfit IDs in table order. Keep the zero-based index for display.
3. Display categories, supported labels and uncertainty beside each outfit.
4. Let the trainer’s existing equipment code handle selection and application. Refresh after a game update.

## Example

For model `0x05FE32FB3876D61D`, index 26 resolved to outfit `0x0340C39B` and root kit `0x96E5BCF5`. Three nested groups expanded to 30 component pairs matching a prior readback. The recognized categories included pants, jackets, shoes, glasses, necklaces and rings. A blazer label was a family hint.

## For VISE contributors

A model-scoped list helper could return ordered outfit IDs and distinguish an unknown model from unavailable data. A second helper could copy the expanded pairs while an outfit request is resident. A caller could release the request immediately after the copy. This would let trainers avoid maintaining build-specific offsets.

## For Kerosene contributors

A reverse lookup from a wardrobe item to models and outfit indices could help users find an existing look containing a selected piece. Index exact pack and item pairs first. Present aliases and inherited labels separately, with a toggle for weaker matches.

## Implementation details

In the tested build, the first word of a 32-byte look entry gave the outfit ID. The second word identified a root in the loaded kit catalogue. A single temporary request made other looks for that model accessible. Zero-pack entries referenced nested kits. Expand in order, preserve duplicates and reject cycles. The current component reader assumes human catalogue 0.

Do not reuse an outfit ID across models without verifying its owner. Release each accepted request, stop on native errors and distinguish unresolved data from an empty outfit. See [observed coverage](findings.md) and [field definitions](../sdk/README.md).
