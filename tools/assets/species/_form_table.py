# exec'd by _form_treegen.py: the species table. sp_(id, archetype, name, note, {size: (H, W, params)}).
# H is the height in blocks at size 1, W the crown width; see the docstring of _form_treegen.py for the parameters.
FIR = dict(spabs=1.3, bq=5, bwm=0.28, bwe=0.2, ang=1.57, drag=0.08)
LARCH = dict(sp=0.05, bq=5, bwm=0.3, bwe=0.2, ang=1.57, drag=-0.06)
PINE = dict(sp=0.08, spv=0.03, bq=4, bwm=0.4, bwe=0.2, ang=1.57, angv=0.3, drag=0.08)
OAK = dict(wl=0.07, bs=0.3, bsv=0.05, sp=0.0, spv=0.0, ang=1.32, angv=0.05, bwm=0.1, bwe=1.4, bq=5, bqe=3, sbq=1, ssp=0.01, sang=1.1, sbw=0.5, twig=0.1)
MAPLE = dict(wl=0.06, bs=0.2, bsv=0.15, sp=0.05, spv=0.03, ang=1.0, angv=0.1, bwm=0.2, bwe=1.5, bq=5, bwlmul=0.98, sbs=0.1, ssp=0.1, sang=0.5, sbq=1, sbw=0.6, drag=0.1)

# ---- conifers: vanilla fir (dense whorls), the crown to the species' width
# (r1 batch 4: old growth a long clear bole under a ragged, flat-topped crown of a few heavy limbs: limbs start at 45 %, three a whorl
# and far apart; a high dieAt with the limb share growing up the stem (the pines' flat-top recipe) rounds the top off)
sp_("douglasfir", "fir", "Douglas-fir", "a tall narrow cone, branches level to a little drooping, foliage from a quarter of the height.", {
    "young": (30, 14, dict(FIR, bs=0.12)),
    "mature": (44, 18, dict(FIR, bs=0.2)),
    "old": (66, 24, dict(FIR, bs=0.45, bq=3, bqv=1.0, spabs=2.4, bwe=0.8, bwm=0.30, angv=0.35, drag=0.12, die=0.2, quad=0.4, quadtop=0.45)),
})
sp_("grandfir", "fir", "Grand fir", "a narrow cone of flat, level tiers with sky between them, foliage low, a rounded top.", {
    "young": (29, 12, dict(FIR, spabs=2.4, bq=6, angv=0.12, drag=0.0, bs=0.08)),
    "mature": (42, 17, dict(FIR, spabs=2.6, bq=6, angv=0.12, drag=0.0, bs=0.12)),
    "old": (62, 22, dict(FIR, spabs=2.8, bq=6, angv=0.12, drag=0.0, bs=0.2, quad=0.4, quadtop=0.2)),
})
sp_("noblefir", "fir", "Noble fir", "a narrow symmetrical spire, level limbs.", {
    "young": (25, 8, dict(FIR, bs=0.08, ang=1.3, tip=-0.25, drag=0.0, bwe=0.05)),
    "mature": (40, 11, dict(FIR, bs=0.15, ang=1.3, tip=-0.25, drag=0.0, bwe=0.05)),
    "old": (68, 15, dict(FIR, bs=0.25, ang=1.3, tip=-0.25, drag=0.0, bwe=0.05, quad=0.4, quadtop=0.25)),
})
sp_("subalpinefir", "fir", "Subalpine fir", "a very narrow spire with foliage to the ground.", {
    "young": (10, 5, dict(FIR, spabs=0.5, bq=5, bwe=-0.15, bwm=0.36, bs=0.0, smax=0.8)),
    "mature": (22, 7, dict(FIR, spabs=0.5, bq=5, bwe=-0.15, bwm=0.36, bs=0.0, smax=0.8)),
    "old": (28, 8, dict(FIR, spabs=0.5, bq=5, bwe=-0.15, bwm=0.36, bs=0.03, smax=0.8)),
})
sp_("engelmannspruce", "fir", "Engelmann spruce", "a stiff narrow spire on a straight leader, short level limbs, foliage low.", {
    "young": (15, 5, dict(FIR, spabs=0.6, bq=5, bwe=-0.1, bwm=0.34, bs=0.05, drag=0.03, smax=0.9)),
    "mature": (25, 8, dict(FIR, spabs=0.6, bq=5, bwe=-0.1, bwm=0.34, bs=0.08, drag=0.03, smax=0.9)),
    "old": (31, 10, dict(FIR, spabs=0.6, bq=5, bwe=-0.1, bwm=0.34, bs=0.1, drag=0.03, smax=0.9)),
})
sp_("sitkaspruce", "fir", "Sitka spruce", "a broad cone of drooping limbs on a long straight bole.", {
    "young": (30, 12, dict(FIR, bs=0.15, drag=0.12)),
    "mature": (42, 17, dict(FIR, bs=0.22, drag=0.12)),
    "old": (72, 26, dict(FIR, bs=0.3, drag=0.12, quad=0.4, quadtop=0.3)),
})
sp_("westernhemlock", "fir", "Western hemlock", "a narrow cone with feathery drooping limbs, foliage low.", {
    "young": (23, 8, dict(FIR, bs=0.05, drag=0.14)),
    "mature": (40, 14, dict(FIR, bs=0.12, drag=0.14)),
    "old": (62, 19, dict(FIR, bs=0.2, drag=0.14, quad=0.4, quadtop=0.2)),
})
# (r1 batch 4: no vanilla nod (it bends the whole upper third into a swan neck); src/Worldgen/DeadWood.cs NodLeader bends
# only the tip after growth. The limb share grows up the stem (bwe 0.5 on the young and mature trees, 0.1 on the old) so the
# top tapers as a cone, not a bare neck on shoulders: r1 game 4, the mature tree read as a bottle). r1 game 5: the cone read as a
# solid obelisk of block faces; dense whorls of eight limbs every 1.3-2 m, drooping harder at the tips (drag, tip), stack as
# tiers with ragged drooping skirts and short gaps between them)
sp_("mountainhemlock", "fir", "Mountain hemlock", "a narrow dense spire of pendulous limbs, the leader tip nodding, foliage to the ground.", {
    "young": (8, 4, dict(FIR, spabs=1.3, bq=8, bwe=0.5, bwm=0.34, bs=0.0, drag=0.3, tip=0.5, smax=0.85)),
    "mature": (18, 6, dict(FIR, spabs=2.0, bq=8, bwe=0.5, bwm=0.36, bs=0.0, drag=0.36, tip=0.6, smax=0.85)),
    "old": (29, 9, dict(FIR, spabs=0.4, bq=6, bwe=0.1, bwm=0.34, bs=0.02, drag=0.26, tip=0.5, smax=0.85)),
})
sp_("redcedar", "fir", "Western redcedar", "a conical crown of drooping, upturned-tipped limbs, foliage to the ground, flared base.", {
    # r1 batch 5 (game b3c: a dense column to the ground): the crown a little higher, four limbs a whorl 2 m apart, sky between
    "young": (19, 11, dict(FIR, bs=0.06, spabs=2.0, bq=4, drag=0.14, tip=-0.2)),
    "mature": (35, 17, dict(FIR, bs=0.1, spabs=2.2, bq=4, drag=0.14, tip=-0.2)),
    "old": (60, 23, dict(FIR, bs=0.14, spabs=2.4, bq=4, drag=0.14, tip=-0.2, quad=0.45)),
})
sp_("incensecedar", "fir", "Incense-cedar", "a narrow column to a cone, short upturned limbs, foliage low.", {
    # r1 batch 5 (game b3c: a dense column to the ground): the crown higher, four limbs a whorl 1.6-2 m apart, sky between
    "young": (16, 9, dict(FIR, spabs=1.6, bq=4, bwe=0.2, bwm=0.32, bs=0.06, drag=0.0)),
    "mature": (27, 13, dict(FIR, spabs=1.8, bq=4, bwe=0.2, bwm=0.32, bs=0.12, drag=0.0)),
    "old": (39, 16, dict(FIR, spabs=2.0, bq=4, bwe=0.2, bwm=0.32, bs=0.18, drag=0.0, quad=0.45)),
})
sp_("portorfordcedar", "fir", "Port Orford cedar", "a narrow cone with drooping sprays, foliage low.", {
    # r1 batch 5 (game b3c: a dense column to the ground): the crown higher, four limbs a whorl 2 m apart, sky between
    "young": (17, 8, dict(FIR, bs=0.06, spabs=1.8, bq=4, drag=0.12)),
    "mature": (27, 12, dict(FIR, bs=0.12, spabs=2.0, bq=4, drag=0.12)),
    "old": (51, 18, dict(FIR, bs=0.2, spabs=2.4, bq=4, drag=0.12, quad=0.4)),
})
sp_("westernlarch", "larch", "Western larch", "a tall open conical crown of short level to upturned limbs on a very long bole.", {
    "young": (26, 10, dict(LARCH, bs=0.2)),
    "mature": (39, 13, dict(LARCH, bs=0.3)),
    "old": (50, 17, dict(LARCH, bs=0.38, quad=0.4, quadtop=0.38)),
})
# ---- pines: vanilla scotspine (layered whorls)
sp_("ponderosapine", "pine", "Ponderosa pine", "a long bare bole, an open rounded crown of upswept limbs in layers.", {
    # r1 batch 5: three limbs a whorl, whorls further apart, sky in the crown
    "young": (20, 8, dict(PINE, bs=0.3, sp=0.12, bq=3, bqv=1)),
    "mature": (28, 14, dict(PINE, bs=0.45, sp=0.12, bq=3, bqv=1)),
    "old": (38, 18, dict(PINE, bs=0.45, sp=0.12, bq=3, bqv=1, ang=1.15, angv=0.35, bwm=0.45, bwe=0.8, die=0.25, drag=0.0,
                          quad=0.4, quadtop=0.45, thv=0.8)),  # graphics r1: flat open top of a few heavy limbs
    # (batch 12b: thv, twigs point back along their limbs, so none floats clear of its limb: 35 floating leaves over 24
    # grows before, 0 after; same crown)
})
sp_("sugarpine", "pine", "Sugar pine", "a long bole, very long level limbs in tiers.", {
    # r1 batch 5: three limbs a whorl, whorls further apart, sky in the crown
    "young": (25, 11, dict(PINE, bs=0.25, sp=0.12, bq=3, bqv=1)),
    "mature": (38, 17, dict(PINE, bs=0.4, sp=0.12, bq=3, bqv=1)),
    "old": (52, 21, dict(PINE, bs=0.5, sp=0.1, bq=2.5, bqv=1, ang=1.5, angv=0.25, bwm=0.4, bwe=0.8, die=0.24, drag=0.05,
                          quad=0.4, quadtop=0.5, thv=0.8)),  # graphics r1: long level limbs in tiers high up
    # (batch 12b: thv, no floating twigs: 4 over 24 grows before, 0 after)
})
sp_("westernwhitepine", "pine", "Western white pine", "a narrow crown of short level whorls, a long bole.", {
    # r1 batch 5: short level whorls of three with sky between (were a whorl every 5 %, four limbs each)
    "young": (26, 9, dict(PINE, bs=0.2, sp=0.09, bq=3, bqv=1)),
    "mature": (45, 14, dict(PINE, bs=0.3, sp=0.09, bq=3, bqv=1)),
    "old": (58, 18, dict(PINE, bs=0.4, sp=0.09, bq=3, bqv=1, quad=0.4, quadtop=0.4)),
})
sp_("lodgepolepine", "pine", "Lodgepole pine", "a very narrow crown high on a straight bole.", {
    # r1 batch 5: whorls of three with sky between (were a whorl every 5 %, four limbs each)
    "young": (13, 6, dict(PINE, bs=0.15, sp=0.09, bq=3, bqv=1)),
    "mature": (25, 8, dict(PINE, bs=0.35, sp=0.09, bq=3, bqv=1)),
    "old": (36, 9, dict(PINE, bs=0.5, sp=0.09, bq=3, bqv=1)),
})
# ---- broadleaves: vanilla oak (dome) and sugar maple / silver birch (oval)
# r3 (full-res 03): a dense mass to the ground with straight arms poking out, the bole hidden; now three spaced, varied
# limbs a tier from a little higher, so the short stout bole shows under a broad, uneven crown
# r3d (coordinator, run d 03): upright leaf fingers poked above the crown and the spaced tiers read as a conifer skirt. Four
# limbs a tier, closer, held out flatter (1.35, spread 0.15) with a slight droop, and the leader ends lower (dieAt 0.03): a
# broad, rounded dome with nothing standing above it; the limb share grows quadratically up the trunk (bwet, as willow), so
# the old crown is a dome, not a pyramid
WHITEOAK = dict(OAK, bq=4, sp=0.04, spv=0.03, angv=0.15, ang=1.35, drag=0.05, die=0.03, bsv=0.06, lean0=0.1,
                bwet="quadratic", bwe=1.3, bwm=0.12)
sp_("whiteoak", "oak", "Oregon white oak", "a short stout bole and a very broad rounded crown.", {
    "young": (12, 13, dict(WHITEOAK, bs=0.3)),
    "mature": (15, 21, dict(WHITEOAK, bs=0.28)),
    "old": (20, 28, dict(WHITEOAK, bs=0.25, quad=0.45, quadtop=0.5)),
})
sp_("blackoak", "oak", "California black oak", "a clear bole, a broad rounded crown.", {
    "young": (16, 10, dict(OAK, bs=0.3)),
    "mature": (20, 18, dict(OAK, bs=0.3)),
    "old": (22, 25, dict(OAK, bs=0.22, quad=0.45, quadtop=0.22)),
})
sp_("bigleafmaple", "oak", "Bigleaf maple", "a short trunk and huge spreading limbs under a broad crown.", {
    "young": (16, 13, dict(OAK, bs=0.25)),
    "mature": (20, 17, dict(OAK, bs=0.25)),
    "old": (26, 23, dict(OAK, bs=0.2, quad=0.45)),
})
# graphics r2: madrone forks low into two or three leaning red stems under an open crown (fewer limbs), not a solid ball
# madrone: crown from half height, sparse wide-spaced limbs, so the forked red stems show under and through it
# r3 (coordinator, full-res 03): upright leaf fingers stood out of a lumpy crown, and the short stems stepped sideways in
# floating diagonal blocks. Limbs now held out (1.25 rad, little spread) with a slight droop, so none stand up as fingers;
# longer stems lean apart on fixed headings, each with a limbless twin half a block behind (twin), so they read as thick,
# joined, leaning red limbs under the dome
# r3c (coordinator, run c 03): the leaning stems rose from the ground as a cluster of 1x1 pillars ending at staggered
# heights. Now two or three leaders from one short bole: trunk and stems start near-upright (0.15) and bend out as they
# rise (nod: quadratic, so the 2 x 2 bole stays together for its first few blocks), each with its twin; their log ends sit
# inside the crown. Wider leans starve the limbs (the width fit gives the leaders the whole crown). Young: one stem
# r3d (coordinator, run d 03): the bent leaders still stepped sideways every block and read, with their twins, as stacked
# posts. Blocks cannot draw sinuous limbs: one straight bole now (1x1 young, 2 x 2 mature and old, quadtop so the bole has
# no leaf sleeve) up to the crown base, the limbs inside the crown as vanilla oak does it. The orange bark and the broad,
# irregular dome (three limbs a tier, spaced and varied, held out with a slight droop) carry the species
MADRONE = dict(OAK, bq=3, sbq=1, ang=1.25, angv=0.3, sp=0.07, spv=0.05, bsv=0.06, drag=0.05)
sp_("madrone", "oak", "Pacific madrone", "a crooked trunk and a broad, irregular dome.", {
    "young": (12, 12, dict(MADRONE, bs=0.4)),
    "mature": (18, 20, dict(MADRONE, bs=0.38, quad=0.4, quadtop=0.44)),
    "old": (18, 24, dict(MADRONE, bs=0.35, quad=0.4, quadtop=0.41)),
})
# graphics r3: in game the tanoak dome read as one solid box; three limbs a tier, spaced and varied, give it an uneven edge
TANOAK = dict(OAK, bq=3, sp=0.06, spv=0.04, angv=0.3, bsv=0.08)
sp_("tanoak", "oak", "Tanoak", "a single stem and a rounded dense dome.", {
    "young": (16, 10, dict(TANOAK, bs=0.25)),
    "mature": (20, 15, dict(TANOAK, bs=0.22)),
    "old": (27, 22, dict(TANOAK, bs=0.2, quad=0.45)),
})
sp_("chinquapin", "oak", "Golden chinquapin", "an oval crown from low down.", {
    "young": (14, 7, dict(OAK, bs=0.2)),
    "mature": (20, 10, dict(OAK, bs=0.2)),
    "old": (27, 13, dict(OAK, bs=0.25, quad=0.45, quadtop=0.25)),
})
# r3 (full-res 03): a square mass with upright leaf columns on top; three spaced, varied limbs a tier, held out flatter,
# give a lower, uneven dome from low down
# r3d (run d 03): a few leaf tips still stood on top; limb spread 0.2 and a leader that ends lower (dieAt 0.03)
MYRTLE = dict(OAK, bq=3, sp=0.06, spv=0.04, angv=0.2, bsv=0.06, ang=1.4, die=0.03)
sp_("myrtle", "oak", "Oregon myrtle", "a dense round dome from low down.", {
    "young": (12, 11, dict(MYRTLE, bs=0.18)),
    "mature": (16, 20, dict(MYRTLE, bs=0.18)),
    "old": (20, 26, dict(MYRTLE, bs=0.18, quad=0.45, quadtop=0.5)),
})
sp_("oregonash", "maple", "Oregon ash", "a rounded crown of upswept limbs.", {
    "young": (8, 9, dict(MAPLE, bs=0.2)),
    "mature": (18, 16, dict(MAPLE, bs=0.3)),
    "old": (20, 20, dict(MAPLE, bs=0.3, quad=0.45, quadtop=0.3)),
})
# graphics r1: a quadratic limb share puts the longest limbs high in the crown, so the tall maples are ovals and domes, not cones
OVAL = dict(bwet="quadratic", bwm=0.05, bwe=2.2)
sp_("cottonwood", "maple", "Black cottonwood", "a tall straight trunk and a broad open crown.", {
    # r2: crown in the upper 60 percent, narrower, ascending limbs (no lollipop), no leaf sleeve round the old 2 x 2 bole;
    # two limbs a tier, widely spread in angle and spacing, so the crown is ragged and open, not a solid column
    "young": (26, 10, dict(MAPLE, bs=0.3, bsv=0.08, ang=0.65, angv=0.5, bq=2, sp=0.12, spv=0.1, bwet="quadratic", bwm=0.16, bwe=1.3, drag=0.04)),
    "mature": (33, 16, dict(MAPLE, bs=0.3, bsv=0.08, ang=0.65, angv=0.5, bq=2, sp=0.12, spv=0.1, bwet="quadratic", bwm=0.16, bwe=1.3, drag=0.04)),
    "old": (39, 20, dict(MAPLE, bs=0.3, bsv=0.08, ang=0.65, angv=0.5, bq=2, sp=0.12, spv=0.1, bwet="quadratic", bwm=0.16, bwe=1.3, drag=0.04,
                         quad=0.45, quadtop=0.3)),
})
sp_("redalder", "maple", "Red alder", "a straight trunk and a narrow oval crown.", {
    "young": (25, 13, dict(MAPLE, bs=0.3, **OVAL)),
    "mature": (30, 17, dict(MAPLE, bs=0.35, **OVAL)),
    "old": (28, 17, dict(MAPLE, bs=0.35, **OVAL)),
})
# r3 (coordinator, full-res 01): a lollipop, a solid ball on a long bare pole (the quadratic limb share put the longest limbs
# at the top). Now short limbs of one length from about a third of the way up, four a tier with gaps: a narrow, open crown
ASPEN = dict(MAPLE, bq=4, sp=0.06, spv=0.04, ang=0.95, angv=0.3, bwm=0.16, bwe=0)
sp_("aspen", "maple", "Quaking aspen", "a slender white stem and a narrow open crown.", {
    "young": (13, 5, dict(ASPEN, bs=0.2)),
    "mature": (21, 8, dict(ASPEN, bs=0.25)),
    "old": (27, 11, dict(ASPEN, bs=0.3)),
})
# ---- the small ones (style pass 2: they were hand-written; now the same vanilla scheme)
sp_("shorepine", "pine", "Shore pine", "a short, crooked trunk and a wide, dense, irregular crown from low down.", {
    # graphics r1 batch 3: coastal and windswept: a leaning trunk, limbs only on its downwind side (hvar), a flat-ish top (die);
    # batch 3b: those read as broadleaf blobs in game, so a clear bole under layered pine pads (whorls further apart, 4 limbs a
    # whorl, a narrower crown), as vanilla's mountain pine
    # batch 4 (game b3c: the lean stepped the bole into floating offset columns, and the pads still read as a broadleaf dome):
    # an upright bole and a pine's ragged cone, three limbs a whorl with gaps between whorls, lopsided (hvar), the old tree flatter
    # batch 6 (game b4a: still an even leaf dome from low down): crown base a little higher, whorls 18-20 % apart and the limbs
    # flatter and less varied (1.45-1.5 rad), so the crown is separate level pads with sky between them, as vanilla's pine
    # batch 19 (coordinator, game b14: a dark blob on bare limb stubs with open end grain; new design): all three sizes are
    # hand-built pad trees (leaf-only sprays on a 1 x 1 trunk, two pads with sky between; see the files' comments), so
    # hand=True: _form_treegen.py leaves them alone; the rows below are kept for the record
    "young": (5, 4, dict(PINE, hand=True, bs=0.15, sp=0.2, spv=0.05, bq=3, bqv=1, ang=1.5, angv=0.2, hvar=2.6)),
    # batch 10 (coordinator, game b6: the mature tree a bare 5-block bole under a round dome, a broadleaf lollipop, its tufts
    # thin): the old tree's flat, wind-swept recipe from low down: limbs from 20 %, four a whorl 15 % apart, the share growing up
    # the stem (0.9) on a thinner trunk (smax 0.6, so the longer top limbs stay leaves) and a high dieAt: a dense, flat-topped,
    # one-sided crown of dark pads on a 1 x 1 stem
    # batch 12 (game b8: short bare log limb stubs poked out under the crown): limb share 0.4, so every limb starts under 0.3
    # wide and is leaves; only the 1 x 1 stem is log
    # batch 16 (coordinator, game b11: the 1 x 1 stem ended as a post inside the crown, its flat top showing; the lineup trees
    # read as bare posts): three limb stems (lstems, see _form_treegen.py) share the bole and bend out from its top third on
    # face-joined steps, so the stem ends in a fork of short limb logs that taper on into leaves: no log end shows
    # batch 17 (coordinator, game b12: a limb stub jutting out at the crown base with its flat end face showing; the crown one
    # dense dark mass): the limb stems on block-axis headings with a log twin 0.3 behind and leaf twins 0.45 behind and 0.25
    # ahead (lslt, lsld), which leave a leaf on every step's open log top and under every step's log, so no end grain shows;
    # whorls 40 % apart, four limbs a whorl, limb share 0.35: a low pad and the upper crown with a gap of sky between them
    # batch 18 (coordinator, game b13: the leaf twins sheathed the whole tree in game, a dark mushroom with no trunk; keep the
    # skeleton, cover only the tips, 2-3 pads with sky between): no leaf twins. One whorl of four flat limbs at 38 %, on one
    # side (hvar 1.3), is the low pad; the limb stems carry the upper crown (three rising limbs a node from 72 % of their run,
    # lsang 0.7, so each touches its stem; bend held at 0.45 rad) and end in leaves, so no stem tip shows end grain; the
    # crown fitted to 6 m so the pads stay apart. The trunk shows for the lower ~40 %
    "mature": (10, 6, dict(PINE, hand=True, bs=0.38, sp=0.5, spv=0.02, bq=4, bqv=1, ang=1.3, angv=0.15, drag=-0.05, hvar=1.3, die=0.15, bwm=0.35, bwe=0.9, smax=0.6, thv=0.8,
                           lstems=((1.12, 0.0, 1.2), (1.04, 1.5708, 1.25), (1.08, 3.1416, 1.15)), lstw=0.3, lscap=0.45, lsq=3, lsbs=0.72,
                           lssp=0.06, lsang=0.7)),
    # batch 13 (coordinator, game b9: a flat one-block leaf shelf across the trunk at mid height reads as a box): mature and old
    # limbs spread 1.35 +- 0.5 rad and droop (drag 0.15), whorl spacing more varied (0.08), so the pads stagger and slope into
    # irregular clumps
    # batch 14 (coordinator, game b10: the drooping low limbs hung as a rectangular hedge cube beside the trunk, and the lower
    # skirt had a flat top): no droop (drag -0.05), limbs upswept (1.2 +- 0.4 rad) so the pads slope and stagger, three a whorl,
    # and the crown from 35-40 % of the height, so the main crown carries the tree with no low skirt
    # batch 12b (coordinator: floating leaves are a hard fail; 4 single leaves over 24 grows, mature and old): thv, the
    # limbs' twigs point back along them (see _form_treegen.py), so none starts clear of its limb: 0 over 48 grows
    # batch 16: the same limb-stem fork (limbs on it from 60 %), the crown from 30 % so the bole is not a bare post, and the
    # limb share 0.45 so no whorl limb is a lone log step
    # batch 17: the same twins, block-axis headings, the bend held at 0.35 rad (lscap) so a stem steps at most once in 3
    # blocks, whorls 35 % apart, four limbs a whorl, limb share 0.35
    # batch 18: the same pad build, whorls 45 % apart (a low pad and one more under the stem crown), crown fitted to 7 m
    "old": (13, 7, dict(PINE, hand=True, bs=0.38, sp=0.45, spv=0.02, bq=4, bqv=1, ang=1.3, angv=0.15, drag=-0.05, hvar=1.5, die=0.1, bwm=0.35, bwe=0.4, thv=0.8,
                        lstems=((1.1, 0.0, 1.1), (1.03, 4.7124, 1.15), (1.06, 3.1416, 1.05)), lscap=0.35, lstw=0.3, lsq=3, lsbs=0.72,
                        lssp=0.06, lsang=0.7)),
})
sp_("westernjuniper", "oak", "Western juniper", "a short stem and a dense, irregularly rounded crown of ascending-to-level limbs.", {
    # graphics r1 batch 2: a young tree is a ragged cone; older ones an irregular crown on one to three stems (was an 18 m pancake)
    "young": (5, 4, dict(OAK, arch="pine", bs=0.1, sp=0.15, bq=3, ang=1.3, angv=0.3, bwm=0.4, bwe=0.4)),
    # batch 3b: squatter, two stems; batch 4 (game b3c: a green mass to the ground, as pinyon): wl 0.13, the crown from 30 %,
    # stems leaning apart on fixed headings with twins, so a short, thick, crooked trunk shows under the crown
    # batch 6 (game b4b: still a leaf mass to the ground, as pinyon in b4a): the crown from 40 % on fewer, spaced limbs with
    # sparser twigs (pinyon's batch 6 fix), so the short, forked, shaggy red-brown trunk shows
    "mature": (8, 10, dict(OAK, wl=0.13, bs=0.4, bq=1.5, bqe=0, sp=0.15, spv=0.05, ssp=0.1, twig=0.05, ang=1.0, angv=0.45, sang=1.0, twin=0.5, ah0=4.4, ah0v=0, lean0=0.3, stems=((1.5, 0.5, 0.85, 0.45, 0.8), (0.5, 1.5, 0.8, 0.45, 2.4)))),
    "old": (11, 13, dict(OAK, wl=0.13, bs=0.4, bq=2, bqe=0, sp=0.15, spv=0.05, ssp=0.1, twig=0.05, ang=1.0, angv=0.45, sang=1.0, twin=0.5, ah0=4.4, ah0v=0, lean0=0.3, stems=((1.5, 0.5, 0.85, 0.4, 0.8), (0.5, 1.5, 0.8, 0.4, 2.4)))),
})
# graphics r1 batch 8 (game b4b: a dense dark cone to the ground): an understory tree, sprawling and irregular on two leaning
# stems (twins, as pinyon and juniper), the crown from about 40 % on few, spaced, level limbs (two a tier, 22 % apart) with
# sparse drooping sprays (drag 0.15, side shoots 30 % apart), so the flaky red-purple trunk shows through the open layers;
# a low dieAt rounds the top off. Old trees wider than tall; a young tree a single slightly leaning stem
# batch 9 (game b6: two twinned stems made a 3-block-wide red trunk mass, heavy for a small tree, and the old tree's log
# columns stood bare like ruins): one crooked leaning trunk and one smaller stem, both twinned, the logs thinner (wl 0.16)
YEW = dict(OAK, wl=0.16, bs=0.4, bqe=0, sp=0.22, spv=0.05, ang=1.5, angv=0.3, sang=1.55, drag=0.15, ssp=0.3, twig=0.12, die=0.1)
# batch 11 (coordinator, game b7: the twins still stood as parallel red columns of stepped heights, an organ pipe): no twins.
# Two crooked 1 x 1 stems leave the base in a V on opposite axis headings (west and east, so each lean jogs sideways every
# two to four blocks with its steps edge to edge in one plane, as vanilla leans do), 3-4 blocks apart at the crown
YEWSTEMS = dict(twin=0, ah0=3.1416, ah0v=0, lean0=0.3, stems=((1.5, 0.5, 0.8, 0.45, 0.0),))
sp_("pacificyew", "oak", "Pacific yew", "a small, sprawling understory tree on two or three leaning stems, open layers of drooping sprays.", {
    # batch 12b (floating leaves are a hard fail: 2 over 24 young grows): young lean 0.06, so its top limb starts within a block
    "young": (5, 5, dict(YEW, wl=0.12, bs=0.3, bq=1.5, lean=0.06, leanv=0.06)),
    "mature": (10, 11, dict(YEW, bq=1.5, **YEWSTEMS)),
    "old": (12, 14, dict(YEW, bq=2, **YEWSTEMS)),
})
# r3 (full-res 03): a solid leaf dome to the ground, no stems in view. The crown now starts higher on fewer, spaced limbs, and
# the stems lean apart on fixed headings with twins (twin), so the crooked grey stems show under a loose crown
VINE = dict(MAPLE, bs=0.45, ang=1.3, bq=3, sp=0.08, spv=0.05, angv=0.35, twin=0.5, ah0=3.6, ah0v=0, lean0=0.35)
sp_("vinemaple", "maple", "Vine maple", "two or three crooked stems leaning apart from one base, a loose spreading crown.", {
    "young": (7, 9, dict(VINE, stems=[(1.5, 0.5, 0.9, 0.45, 0.3), (0.5, 1.5, 0.85, 0.45, 1.9)])),
    "mature": (8, 11, dict(VINE, stems=[(1.5, 0.5, 0.95, 0.45, 0.3), (0.5, 1.5, 0.9, 0.45, 1.9), (1.5, 1.5, 0.85, 0.5, 5.0)])),
    "old": (9, 11, dict(VINE, stems=[(1.5, 0.5, 0.95, 0.45, 0.3), (0.5, 1.5, 0.9, 0.45, 1.9), (1.5, 1.5, 0.9, 0.5, 5.0)])),
})
DOGWOOD = dict(MAPLE, sp=0.17, spv=0.02, bq=3, ang=1.45, angv=0.06, bwe=1.9, ssp=0.3, sang=1.0, sbw=0.55, drag=-0.03)
sp_("pacificdogwood", "maple", "Pacific dogwood", "a small understory tree: a slender trunk, level limbs in open tiers with sky between them, a rounded crown 4-8 m wide.", {
    # r3 (full-res 03): at 6 m wide the mature crown was one tall box; wider (as wide as tall) so its level tiers and the sky
    # between them show
    "young": (6, 6, dict(DOGWOOD, bs=0.3, angv=0.2)),
    "mature": (9, 9, dict(DOGWOOD, bs=0.3, angv=0.2)),
    "old": (12, 11, dict(DOGWOOD, bs=0.28, angv=0.2)),
})
# graphics r2: stems lean apart into an open vase, each with a rounded top (quadratic limb share), not one flat-topped box
# r3: in game the tall box of streaks read as a rectangle and the crossing stems closed into a ring. Now every stem leans
# outward from a low fork (ah0 points the first stem away from the others, so none cross), and an oak-style rounded crown
# wider than tall with a low dieAt (round top, uneven edges) carries the hanging streaks out on its limbs
# r3 game b: still a low blob, the 9 m crown hid the stems. Taller (12 m mature), the crown from half height on wider-spaced,
# more varied limbs that droop a little, so the leaning stems show under one merged, uneven dome
# r3c (run c 01): a big leaning stem stepped sideways in corner-touching blocks; each stem now has its twin (twin)
WILLOW = dict(OAK, bwet="quadratic", bwm=0.12, bwe=1.3, bsv=0.03, ang=1.4, angv=0.4, die=0.02, bs=0.5, bq=3, sp=0.08, spv=0.06,
              drag=0.12, lean0=0.2, ah0=3.93, ah0v=0.2, twin=0.5, sang=0.3)
# r3f floater sweep: twigs leaving at 0.5 rad sometimes placed one leaf 2 blocks clear of a drooping limb (17 over 72 grows);
# at 0.3 they hang closer to vertical and stay within a block of the limb (0 over 72), the same dome
# r3d (run d 01/03): leaning half a radian, the stems still stacked in offset blocks under the crown; at 0.2-0.25 they step
# rarely (and twin-joined), a short stocky multi-stem base under the one rounded dome
sp_("willow", "maple", "Willow", "several stems leaning apart from a low fork under a rounded crown wider than tall.", {
    "young": (8, 9, dict(WILLOW, stems=[(1.5, 0.5, 0.85, 0.22, -0.4), (0.5, 1.5, 0.75, 0.22, 1.97)])),
    "mature": (12, 14, dict(WILLOW, stems=[(1.5, 0.5, 0.85, 0.22, -0.4), (0.5, 1.5, 0.8, 0.22, 1.97), (1.5, 1.5, 0.7, 0.25, 0.785)])),
    "old": (16, 18, dict(WILLOW, stems=[(1.5, 0.5, 0.8, 0.22, -0.4), (0.5, 1.5, 0.7, 0.22, 1.97), (1.5, 1.5, 0.6, 0.25, 0.785)])),
})
# ---- California invasives
EUC = dict(MAPLE, bs=0.42, bsv=0.08, sp=0.06, spv=0.03, ang=1.05, angv=0.35, bwm=0.05, bwe=1.8, bwet="quadratic", bq=4, ssp=0.12, sang=0.6, sbq=1, sbw=0.55, drag=0.14)  # r3: no trunk lean (it stepped the bole into floating offsets)
sp_("eucalyptus", "maple", "Blue gum", "a tall straight bole and a high, open, irregular crown of long limbs hung with foliage.", {
    "young": (28, 13, dict(EUC, bs=0.5)),
    "mature": (40, 19, dict(EUC, bs=0.42)),
    "old": (52, 24, dict(EUC, bs=0.38)),
})
# ---- California oaks
# graphics r3: in game the crown reached the ground and hid the bole (a dense column); now from a third of the height on
# three spaced, varied limbs a tier, the bole leaning a little: a short crooked trunk under a rounded, more open crown
# r3c (coordinator, run c 4.25): the crown still read as a box with vertical sides. Two limbs a tier, spaced wider and far
# more varied in angle, under a crown wider than tall: a lumpy, flattened dome with gaps that show the limbs
BLUEOAK = dict(OAK, bq=2, sp=0.1, spv=0.06, angv=0.45, bsv=0.06, lean0=0.15)
sp_("blueoak", "oak", "Blue oak", "a short, often crooked bole and a small rounded open crown (foothill savanna).", {
    "young": (6, 8, dict(BLUEOAK, bs=0.4)),
    "mature": (10, 13, dict(BLUEOAK, bs=0.32)),
    "old": (13, 17, dict(BLUEOAK, bs=0.36, quad=0.4, quadtop=0.5)),
})
# graphics r1: crown raised on a clear bole, near-level limbs longest high up, tips drooping: a broad weeping dome, not a haystack
VALLEY = dict(OAK, bwet="quadratic", bwm=0.12, bwe=1.3, bsv=0.03, ang=1.5, die=0.15)
sp_("valleyoak", "oak", "Valley oak", "a massive bole, a huge spreading crown of long limbs weeping at the tips.", {
    "young": (15, 15, dict(VALLEY, bs=0.3, drag=0.08)),
    "mature": (22, 28, dict(VALLEY, bs=0.3, drag=0.1)),
    "old": (28, 36, dict(VALLEY, bs=0.32, drag=0.03, ang=1.4, quad=0.45, quadtop=0.32)),  # r2: no weeping curtains
})
# r3 (full-res 03): one dense mass to the ground, no stems in view. The dome now starts a little higher on spaced limbs, and
# the stems lean apart on fixed headings with twins (twin), so the dark leaning stems show at its foot
# r3d (run d 03): the leaning stems and their twins ran on as leaf blocks round the foot of the trunk. As madrone: one straight
# bole (1x1 young, 2 x 2 with quadtop after) up to the crown base, the broad dense dome on spaced, varied limbs
LIVEOAK = dict(OAK, bq=3, sp=0.06, spv=0.04, angv=0.3, bsv=0.06, sbq=2)
sp_("liveoak", "oak", "Live oak", "two or three leaning stems from one base under a broad dense evergreen dome.", {
    "young": (9, 9, dict(LIVEOAK, bs=0.42)),
    "mature": (13, 17, dict(LIVEOAK, bs=0.4, quad=0.4, quadtop=0.4)),
    "old": (17, 24, dict(LIVEOAK, bs=0.38, quad=0.4, quadtop=0.38)),
})

# ---- Washington and California P2 trees
sp_("pacificsilverfir", "fir", "Pacific silver fir", "a narrow spire of short, level limbs, foliage low.", {
    "young": (22, 9, dict(FIR, bs=0.05, drag=0.24, tip=0.35)),
    "mature": (38, 13, dict(FIR, bs=0.1, drag=0.24, tip=0.35)),
    "old": (58, 17, dict(FIR, bs=0.16, drag=0.24, tip=0.35, quad=0.4, quadtop=0.16)),
})
sp_("alaskacedar", "fir", "Alaska yellow-cedar", "a narrow cone of limp, drooping sprays hanging straight down, foliage low.", {
    # r1 batch 5: the crown a little higher, four limbs a whorl about 1.8 m apart, so the drooping sprays hang with sky between
    "young": (12, 6, dict(FIR, bs=0.04, spabs=1.6, bq=4, drag=0.2, tip=-0.1)),
    "mature": (24, 10, dict(FIR, bs=0.08, spabs=1.8, bq=4, drag=0.2, tip=-0.1)),
    "old": (38, 14, dict(FIR, bs=0.12, spabs=2.0, bq=4, drag=0.2, tip=-0.1, quad=0.45)),
})
# (r1 batch 6: vanilla larch's leaf density (four limbs a whorl, a whorl every 1-1.7 m), but a narrow, ragged, irregular cone
# beside vanilla's broad round one: narrower crowns, limb angles scattered (angv), the crown a little one-sided (hvar), the limb
# share growing up the stem so the top tapers. A thicker stem (smin) so the lower limbs start as wood inside the crown; almost
# no lean (r1 game 5: a lean of 0.12 stepped the old trunk into a staircase of offset blocks); limbs from 15 % of the height and
# thin enough at the trunk to be branchy wood, not logs (r1 game 6: a low thick limb beside the mature trunk read as a
# second, tilted trunk); src/Worldgen/DeadWood.cs
# DeadSpike gives most old trees a bare grey spike top)
# (r1 batch 7: limbs from 22 % on mature and old, so the foot stands clear of foliage: a low limb's leaves beside the trunk
# made the foot read 2x2 in r1 game 8; three limbs a whorl, whorls 2 m apart, so the crown is open and the trunk shows through it
# (coordinator: sparse and open, not a dense column)
# (r1 batch 7c, old only: in game 10 a bare bole with the whole crown behind and to one side, half a tree: limbs all round
# (no hvar), whorls 2.4 m apart, longer low limbs (bwm 0.5) from 30 %, so the crown wraps the trunk from about a third up)
sp_("subalpinelarch", "larch", "Subalpine larch", "a short, gnarled, wind-shaped tree, limbs wide and crooked from low down.", {
    "young": (7, 3, dict(LARCH, spabs=1.0, spv=0.03, bq=4, bqv=0.8, bwe=0.45, bwm=0.4, bs=0.1, angv=0.8, drag=-0.1, lean=0.01, leanv=0.01, smax=0.8)),
    "mature": (13, 6, dict(LARCH, spabs=2.0, spv=0.03, bq=3, bqv=0.9, bwe=0.45, bwm=0.36, bs=0.22, angv=0.8, drag=-0.1, lean=0.01, leanv=0.01, hvar=2.6, smin=0.8, smax=1.2)),
    "old": (16, 7, dict(LARCH, spabs=2.4, spv=0.03, bq=3, bqv=0.9, bwe=0.45, bwm=0.5, bs=0.3, angv=0.9, drag=-0.12, lean=0.02, leanv=0.01, smin=0.9, smax=1.3)),
})
sp_("jeffreypine", "pine", "Jeffrey pine", "a long bole and a short, open, rounded crown of stout upswept limbs.", {
    # r1 batch 5: three limbs a whorl, whorls further apart, sky in the crown
    "young": (18, 7, dict(PINE, bs=0.3, sp=0.12, bq=3, bqv=1)),
    "mature": (30, 11, dict(PINE, bs=0.45, sp=0.12, bq=3, bqv=1)),
    "old": (44, 15, dict(PINE, bs=0.52, sp=0.11, bq=3, bqv=1, ang=1.2, angv=0.35, bwm=0.45, bwe=0.8, die=0.24, drag=0.0,
                          quad=0.4, quadtop=0.52, thv=0.8)),  # graphics r1: short rounded open crown
    # (batch 12b: thv, no floating twigs: 33 over 24 grows before, 0 after)
})
sp_("whitefir", "fir", "White fir", "a narrow cone of level whorls, foliage low, a spire top.", {
    "young": (26, 10, dict(FIR, bs=0.08)),
    "mature": (40, 14, dict(FIR, bs=0.12)),
    "old": (58, 18, dict(FIR, bs=0.2, quad=0.4, quadtop=0.2)),
})
sp_("redfir", "fir", "Red fir", "a very symmetrical narrow spire of short level tiers on a long straight bole.", {
    "young": (22, 8, dict(FIR, bs=0.1)),
    "mature": (38, 12, dict(FIR, bs=0.15)),
    "old": (54, 16, dict(FIR, bs=0.22, quad=0.4, quadtop=0.22)),
})
sp_("pinyon", "oak", "Singleleaf pinyon", "a short stem and a dense, rounded or flat-topped crown of stout limbs.", {
    # graphics r1 batch 2: few limbs, sparse twigs and low leaning stems, an irregular, slightly open crown (not one dense dome)
    # batch 3b: squat and wide on three low leaning stems (the coordinator: squat, multi-stem, irregular)
    # batch 4 (game b3c: a leaf box to the ground, no stem in view: at oak's wl 0.07 a 6 m tree is so thin, 0.42, that its stems
    # are leaves from the ground up): wl 0.14 (the stems are logs for their lower half), the crown from 30 %, the stems leaning
    # apart on fixed headings with twins (joined steps): a squat crown of clumps on two or three short, crooked stems
    # batch 6 (game b4a: still one leaf mass to the ground, the stems hidden): the crown from 40 %, fewer limbs spaced up the
    # stems (1.3 a tier, 2 when old, 0.15 apart) with sparser twigs, so a short, thick, forked trunk shows under a lumpy crown
    "young": (4, 5, dict(OAK, wl=0.14, bs=0.4, bq=1.3, bqe=0, sp=0.15, spv=0.05, ssp=0.1, twig=0.05, ang=1.15, angv=0.5, sang=1.1, twin=0.5, ah0=4.0, ah0v=0, lean0=0.3, stems=((1.5, 0.5, 0.85, 0.5, 0.8),))),
    # batch 12b (floating leaves are a hard fail: 4 over 24 mature grows): mature limb angle spread 0.3 (was 0.5), 0 over 48
    "mature": (6, 9, dict(OAK, wl=0.14, bs=0.4, bq=1.3, bqe=0, sp=0.15, spv=0.05, ssp=0.1, twig=0.05, ang=1.15, angv=0.3, sang=1.1, twin=0.5, ah0=5.2, ah0v=0, lean0=0.3, stems=((1.5, 0.5, 0.85, 0.55, 0.8), (0.5, 1.5, 0.8, 0.5, 2.6)))),
    "old": (8, 12, dict(OAK, wl=0.14, bs=0.4, bq=2, bqe=0, sp=0.15, spv=0.05, ssp=0.1, twig=0.05, ang=1.15, angv=0.5, sang=1.1, twin=0.5, ah0=5.2, ah0v=0, lean0=0.3, stems=((1.5, 0.5, 0.85, 0.55, 0.8), (0.5, 1.5, 0.8, 0.5, 2.6)))),
})
sp_("sycamore", "maple", "California sycamore", "a leaning, forking trunk and a broad, open, irregular crown of crooked limbs.", {
    # r3: two limbs a tier, wide spacing and angles, thicker limbs, more lean: an open crown where the pale limbs show
    "young": (10, 9, dict(MAPLE, bs=0.3, lean=0.12, leanv=0.12, bwet="quadratic", bwm=0.16, bwe=1.6, ang=1.2, angv=0.5, bq=2, sp=0.14, spv=0.1)),
    "mature": (17, 16, dict(MAPLE, bs=0.3, lean=0.12, leanv=0.12, bwet="quadratic", bwm=0.16, bwe=1.6, ang=1.2, angv=0.5, bq=2, sp=0.14, spv=0.1)),
    "old": (24, 22, dict(MAPLE, bs=0.3, lean=0.12, leanv=0.12, quad=0.4, quadtop=0.5, bwet="quadratic", bwm=0.16, bwe=1.6, ang=1.2, angv=0.5, bq=2, sp=0.14, spv=0.1)),
})
