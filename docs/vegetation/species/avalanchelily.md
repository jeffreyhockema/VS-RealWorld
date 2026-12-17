# Avalanche lily and glacier lily (*Erythronium montanum* and *E. grandiflorum*)

Not checked against sources: written from general knowledge on 2026-12-12; hex colours are estimates and the habitat notes should be verified (USFS FEIS, Washington Native Plant Society, Burke Herbarium Image Collection, Pacific Northwest Flowers).

Id: `avalanchelily`

## Form, leaves, flowers and fruit
Two sister species under one id. Both are 15-30 cm, from a deep corm: two broad, glossy, lance-shaped basal leaves (#5a9a3c) and a bare stem carrying one to a few nodding flowers whose six tepals curl back. Avalanche lily (*montanum*) is white (#f6f2e4) with a yellow throat (#e8c030) and orange-brown anthers; glacier lily (*grandiflorum*) is entirely bright yellow (#f6d424) with brown-red anthers. They flower the week the snow melts.

## Habitat in Washington
Subalpine and alpine meadows and open parkland, 1200-2200 m: *montanum* in the Cascades and Olympics (Mount Rainier's Paradise and Sunrise meadows), *grandiflorum* in the drier east Cascades and Blue Mountains. Forms carpets at snowmelt. About -8 to 8 C.

## In the mod
`wildflower-avalanchelily`, on vanilla's lupine shapes (one to five plants per block, scale 0.8). One baked 32x48 tile per plane: plane a is the white avalanche lily, plane b the yellow glacier lily, so each plant is a mix (drawn by `draw_lily`: two glossy basal leaves, thin hooked stems, nodding flowers with curled-back tips). The leaf tile is empty (the leaves are baked into the flower tile, like paintbrush). Classes: alpine meadow, subalpine parkland. Patch -8..8 C, rain >= 0.4, forest <= 0.4.

## Sources
None opened. Suggested: USFS FEIS species page; Burke Herbarium (burkeherbarium.org/imagecollection); Pacific Northwest Flowers (pnwflowers.com); docs/research/wa-ca/washington-flora.md for the context.

The colours in hex are the targets used by tools/assets/understory/make_textures.py. Heights are for a mature plant.
