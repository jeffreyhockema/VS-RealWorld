"""Offline test of the OGDC-7 (DOGAMI) lithology classification in geology.py.

    python tools/baker/test_geology_ogdc.py

Checks that typical Oregon map units land on the right VS rock: flood basalts, silicic ash-flow and welded tuff (the same
rock SGMC's tuff gets), John Day tuffaceous claystone, Tyee sandstone, serpentinite, loose cover (alluvium, landslide,
Quaternary valley sediments), mixed units by name or terrane group, plutons. No network, no data files.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geology as g


def unit(label, name, lith, rt, group=""):
    return {"MapUnit": label, "MapUnitName": name, "ThematicLithology": lith, "ThematicRockType": rt,
            "ThematicTerraneGroup": group}


CASES = [
    (unit("Tcgn2", "N2 Grande Ronde Basalt", "basalt", "volcanic rocks", "Columbia River Basalt Group"), "basalt"),
    (unit("Tcu1", "Columbia River Group, undivided", "mixed lithologies", "volcanic rocks", "Neogene volcanic rocks"), "basalt"),
    (unit("Tsb", "Steens Basalt", "basalt", "volcanic rocks"), "basalt"),
    (unit("Tba", "Basaltic andesite", "basaltic andesite", "volcanic rocks"), "basalt"),
    (unit("Tdo", "Welded tuff of Double O Ranch", "ashflow tuff", "volcaniclastic rocks"), "chalk"),
    (unit("Tmtr", "Rattlesnake ash-flow tuff", "ashflow tuff", "volcaniclastic rocks"), "chalk"),
    (unit("Qpf", "Pumice-fall deposits", "airfall deposits", "volcaniclastic rocks"), "chalk"),
    (unit("Ts", "Strawberry Volcanics", "mixed lithologies", "volcanic rocks", "Strawberry Volcanics"), "basalt"),
    (unit("Tc", "Clarno Formation", "mixed lithologies", "volcanic rocks", "John Day/Clarno Group"), "andesite"),
    (unit("Tjd", "John Day Formation", "mixed lithologies", "volcaniclastic rocks", "John Day/Clarno Group"), "claystone"),
    (unit("Tst", "Tuffaceous sedimentary rocks", "fine grained sediments", "terrestrial sedimentary rocks"), "claystone"),
    (unit("Tt", "Tyee Formation", "turbidite", "marine sedimentary rocks", "Tyee Group"), "sandstone"),
    (unit("Ty", "Yamhill Formation", "slope mudstone", "marine sedimentary rocks"), "claystone"),
    (unit("Tr", "Rattlesnake Formation", "coarse grained sediments", "terrestrial sedimentary rocks"), "conglomerate"),
    (unit("Jsp", "Serpentinite", "serpentinite", "melange rocks"), "peridotite"),
    (unit("Kg", "Granodiorite", "intermediate composition lithologies", "batholith rocks"), "granite"),
    (unit("Tr", "Rhyolite flows", "rhyolite", "volcanic rocks"), "granite"),
    (unit("Pm", "Marble", "marble", "metamorphic rocks"), "limestone"),
    (unit("Qal", "Alluvium", "mixed grained sediments", "sediments", "Quaternary surficial deposits"), None),
    (unit("Qls", "Landslide deposits", "mixed grained sediments", "sediments"), None),
    (unit("Qvs", "Quaternary valley sediment deposits", "mixed grained sediments", "terrestrial sedimentary rocks"), None),
    (unit("QTt", "Troutdale Formation", "mixed grained sediments", "terrestrial sedimentary rocks"), "sandstone"),
    (unit("Qb", "Basalt flows", "basalt", "volcanic rocks", "Quaternary Volcanics"), "basalt"),
    # 2026-12-15 review: mafic vents, ophiolites, plutons by name and age, tuffaceous units inside volcanic groups
    (unit("Qc", "Cinder-cone and fissure-vent deposits", "mixed lithologies", "vent and pyroclastic rocks", "Quaternary Volcanics"), "basalt"),
    (unit("QTmv1", "Rocks of mafic vents", "mixed lithologies", "vent and pyroclastic rocks", "Neogene volcanic rocks"), "basalt"),
    (unit("QTv", "Rocks of strato-volcanoes and domes", "mixed lithologies", "vent and pyroclastic rocks", "Neogene volcanic rocks"), "andesite"),
    (unit("Jrg", "Rogue Formation", "mixed lithologies", "volcanic rocks", "Snow Camp Terrane"), "basalt"),
    (unit("Jpf", "Porphyritic andesitic and dacitic flows", "mixed lithologies", "volcanic rocks", "Western Klamath Terrane"), "andesite"),
    (unit("Tts", "Tuffs, tuffaceous sedimentary rocks, and minor interbedded flows", "mixed lithologies", "volcanic rocks", "John Day/Clarno Group"), "claystone"),
    (unit("Tvc", "Volcanic conglomerate", "mixed lithologies", "volcanic rocks", "John Day/Clarno Group"), "conglomerate"),
    (unit("Ta", "Andesite flows, breccias, and sedimentary rocks", "mixed lithologies", "volcaniclastic rocks", "John Day/Clarno Group"), "andesite"),
    (unit("Td", "Dalles Formation", "mixed lithologies", "volcaniclastic rocks", "Dalles Group"), "sandstone"),
    (unit("Jjcr", "Josephine Ophiolite, rocks of the crustal sequence", "mixed lithologies", "intrusive rocks", "Western Klamath Terrane"), "basalt"),
    (unit("Jjcd", "Josephine Ophiolite, undivided", "mixed lithologies", "intrusive rocks", "Western Klamath Terrane"), "peridotite"),
    (unit("Jcd", "Cumulate dunite and peridotite", "mixed lithologies", "intrusive rocks", "Snow Camp Terrane"), "peridotite"),
    (unit("Ki2", "Dioritic intrusive rocks", "mixed lithologies", "intrusive rocks", "Nevadan Intrusives"), "andesite"),
    (unit("KJi", "Intrusive rocks", "mixed lithologies", "intrusive rocks", "Nevadan Intrusives"), "granite"),
    (unit("Ti", "Tertiary Intrusive rocks", "mixed lithologies", "intrusive rocks", "Late Western Cascade Volcanics"), "andesite"),
    (unit("Dike", "Dike", "mixed lithologies", "intrusive rocks", "Little Butte Volcanics"), "andesite"),
    (unit("Ji", "Granodiorite and related intrusions", "intermediate composition lithologies", "intrusive rocks"), "granite"),
    (unit("Jj", "Jacksonville Pluton", "intermediate composition lithologies", "intrusive rocks"), "granite"),
    (unit("Teot", "Intermediate intrusions", "intermediate composition lithologies", "intrusive rocks"), "andesite"),
    (unit("Jqd", "Quartz diorite", "mafic composition lithologies", "intrusive rocks"), "granite"),
    (unit("Jd", "Diorite", "mafic composition lithologies", "intrusive rocks"), "andesite"),
    (unit("Jirgb", "Illinois River plutonic complex, hornblende gabbro-diorite", "mafic composition lithologies", "intrusive rocks"), "basalt"),
    (unit("Tdg", "Diorite and gabbro", "intermediate composition lithologies", "intrusive rocks"), "basalt"),
    (unit("KJhd", "Hornblende diorite", "intermediate composition lithologies", "intrusive rocks"), "andesite"),
    (unit("TRPZhd", "Hornblende diorite", "greenstone", "metamorphic rocks"), "andesite"),
    (unit("TRPa", "Amphibolite, metagabbro, and metadiorite", "amphibolite", "metamorphic rocks"), "basalt"),
    (unit("Tad", "Andesite and dacite intrusion", "felsic composition lithologies", "intrusive rocks"), "andesite"),
    (unit("KJg2", "Granitic Plutonic Rocks", "mafic composition lithologies", "intrusive rocks"), "granite"),
    (unit("gb", "Gabbro", "mafic composition lithologies", "intrusive rocks"), "basalt"),
]


def main():
    ok = True
    for u, want in CASES:
        got, why = g.classify_ogdc(u)
        good = got == want
        ok &= good
        print(f"{'ok  ' if good else 'FAIL'} {u['MapUnit']:<7}{u['MapUnitName'][:38]:<40}-> {got} ({why})"
              + ("" if good else f"   expected {want}"))
    # every rock a classification can return is a game rock
    codes = {r for r in g.OGDC_LITH_ROCK.values()} | set(g.OGDC_NAME_STEMS.values()) | set(g.OGDC_GROUP_ROCK.values())
    bad = codes - set(g.ROCKS)
    ok &= not bad
    print("ok  " if not bad else f"FAIL unknown rocks {bad}", "all table rocks are game rocks")
    print("all passed" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
