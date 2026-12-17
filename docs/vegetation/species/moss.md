# Moss carpet of the rainforest floor

Not checked against sources: written from general knowledge on 2026-12-12; hex colours are estimates and the habitat notes should be verified (USFS FEIS, Washington Native Plant Society, Burke Herbarium Image Collection, Pacific Northwest Flowers).

Id: `moss`

## Form, leaves, flowers and fruit
Not one species: the thick, bright emerald to yellow-green carpets of mosses (Kindbergia, Hylocomium, Rhytidiadelphus, Isothecium and others) that cover the ground, logs and bases of trees in the Hoh and Quinault rainforests. Low (1-3 cm), flat, fine textured, clumped (#2c5a22 hollows to #9ad05a tips).

## Habitat in Washington
The wettest Olympic and coastal forests, under bigleaf maple, Sitka spruce and western hemlock; elsewhere on west-side forest floors and logs. Rain >= 0.6, forest cover >= 0.4. Vanilla has no moss plant; its `attachingplant-spottymoss` is a dark brown-green decor overlay for walls, so we drew a brighter carpet.

## In the mod
`groundcover-moss`: a flat shape (`shapes/block/plant/moss.json`) of two stacked horizontal carpets (a near-full tile and a patchy one) over four low crossed fringe planes 2.6 units tall; tiles from tileable noise onto a five-step green ramp (`draw_moss`), baked. `BlockPlant`, replaceable, no random draw offset so carpets meet. Patch 0..16 C, rain >= 0.6, forest >= 0.4, under trees, clustered.

## Sources
None opened. Suggested: USFS FEIS species page; Burke Herbarium (burkeherbarium.org/imagecollection); Pacific Northwest Flowers (pnwflowers.com); docs/research/wa-ca/washington-flora.md for the context.

The colours in hex are the targets used by tools/assets/understory/make_textures.py. Heights are for a mature plant.
