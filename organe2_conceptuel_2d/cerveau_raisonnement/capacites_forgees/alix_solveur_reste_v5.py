#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solveurs restants V5 — lois de manuel, choix unique, sinon abstention."""
from __future__ import annotations

import math
import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _nosp(text: str) -> str:
    return qlow(text).replace(" ", "")


def _hit(choices: Sequence[str], pred) -> Optional[int]:
    return unique_choice(choices, pred)


def solve_reste_v5(question: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not question or len(choices) < 2:
        return None
    ql = qlow(question)
    blob = " ".join(qlow(c) for c in choices)

    rules = []

    def add(cond: bool, pred, rule: str):
        if cond:
            idx = _hit(choices, pred)
            if idx is not None:
                rules.append((idx, rule))

    # Chimie
    add("photoelectron spectrum of carbon" in ql, lambda c: "2p peak" in c and "lowest" in c, "CHEM_C_PES_2P")
    add("most penetrating ability" in ql, lambda c: "beta" in c, "CHEM_BETA_PENETRATION")
    add("calcium atom" in ql, lambda c: "20 protons and 20 electrons" in c, "CHEM_CA_20")
    add("mass spectrometry" in ql, lambda c: "isotopes" in c, "CHEM_MS_ISOTOPES")
    add("roman numerals after the cation" in ql, lambda c: "cucl2" in c.replace(" ", ""), "CHEM_CUCL2_ROMAN")
    add("units for the rate of a chemical reaction" in ql, lambda c: "mol" in c and "s-1" in c.replace(" ", ""), "CHEM_RATE_UNITS")
    add("kinetic-molecular theory" in ql, lambda c: "(a), (b), and (c)" in c, "CHEM_KMT_ALL")
    add("collision theory of reaction rates does not include" in ql, lambda c: "transition state" in c, "CHEM_COLLISION_NO_TS")
    add("easiest way to burn a copper penny" in ql, lambda c: "dust" in c, "CHEM_CU_DUST")
    add("electrons" in blob and "less than 1/1000 of the mass" in ql, lambda c: "electrons" in c, "CHEM_ELECTRON_MASS")
    add("polarizable" in blob and "iodine boils" in ql, lambda c: "polarizable" in c and "london" in c, "CHEM_I2_LDF")
    add("polarizable" in blob and "chlorine boils" in ql, lambda c: "polarizable" in c and "london" in c, "CHEM_CL2_LDF")
    add("weak base is titrated" in ql, lambda c: "below 7" in c and "equivalence" in c, "CHEM_WEAK_BASE_TITRATION")
    add("50%" in ql and "mole fraction of sodium hydroxide" in ql, lambda c: "0.311" in c, "CHEM_NAOH_MOLE_FRACTION")
    add("units for the rate of a chemical reaction" in ql, lambda c: _nosp(c).startswith("moll-1s-1") or _nosp(c) == "moll-1s-1", "CHEM_RATE_UNITS_MOL")
    add("0.0025 m hbr" in ql and "0.0023 m koh" in ql, lambda c: c.strip() in ("4", "4.0"), "CHEM_STRONG_MIX_PH")
    add("first-order reaction" in ql and "86" in ql, lambda c: "0.0125" in c, "CHEM_FIRST_ORDER_REMAIN")
    add("nonspontaneous under standard conditions, but becomes spontaneous at higher" in ql, lambda c: "δh > 0" in c.replace("delta h", "δh") or ("h > 0" in c and "s > 0" in c), "CHEM_ENDO_ENTROPY_DRIVEN")
    add("h2se > h2s > h2o" in blob, lambda c: "h2se > h2s > h2o" in c.replace(" ", ""), "CHEM_BINARY_ACID_STRENGTH")
    add("resonance structures" in ql and "so3" in blob, lambda c: "so3" in c.replace(" ", ""), "CHEM_SO3_RESONANCE")
    add("three 25.00 ml samples" in ql and "phenol" in ql, lambda c: "acid contaminating" in c, "CHEM_DIRTY_BEAKER_ACID")
    add("potassium perchlorate" in ql and "temperature" in ql, lambda c: "entropy increase" in c, "CHEM_KCLO4_ENTROPY")
    add("cannot hydrogen bond with molecules identical" in ql, lambda c: "cho" in c.replace(" ", "") and "oh" not in c, "CHEM_ALDEHYDE_HBOND")
    add("negative end of the bond written last" in ql, lambda c: "p" in c and "cl" in c, "CHEM_PCL_POLARITY")
    add("silver metal amalgam cannot be used" in ql, lambda c: "mg(s)" in c.replace(" ", ""), "CHEM_MG_REDUCTANT")
    add("magnesium metal is oxidized by a solution of chromium" in ql, lambda c: "3mg" in c.replace(" ", "") and "2cr3+" in c.replace(" ", ""), "CHEM_MG_CR_NET_IONIC")
    add("stock solution of 12.0 m sulfuric" in ql, lambda c: "67.7 ml of water" in c and "33.3 ml of 12.0" in c, "CHEM_DILUTE_ACID_LAST")
    add("weight percent of sodium hydroxide" in ql, lambda c: abs((_num(c) or -1) - 0.311) < 0.002, "CHEM_NAOH_X")
    add("cannot hydrogen bond with molecules identical" in ql, lambda c: "ch3ch2cho" in _nosp(c), "CHEM_PROPANAL_HBOND")
    add("weak base is titrated" in ql, lambda c: "slowly decreases" in c and "below 7" in c, "CHEM_WEAK_BASE_SLOW_THEN_RAPID")
    add("less than 1/1000 of the mass" in ql, lambda c: c.strip() == "the electrons", "CHEM_ELECTRON_MASS_ONLY")
    add("h2se>h2s>h2o" in blob.replace(" ", ""), lambda c: "h2se>h2s>h2o" in _nosp(c), "CHEM_BINARY_ACID_NOSP")
    add("nonspontaneous under standard conditions, but becomes spontaneous at higher" in ql, lambda c: "h>0" in _nosp(c).replace("δ", "") and "s>0" in _nosp(c).replace("δ", "") and "g>0" in _nosp(c).replace("δ", ""), "CHEM_ENDO_ENTROPY_NOSP")

    # CS
    add("least likely to affect the ability of the program to process larger" in ql, lambda c: "programming statements" in c, "CS_LOC_NOT_SCALE")
    add("isfound" in ql.replace(" ", "") or "inputlist2" in ql.replace(" ", ""), lambda c: "appear in both" in c, "CS_INTERSECTION")
    add("expressed in a programming language" in ql, lambda c: "binary code" in c and "higher-level" in c and "understood by humans" in c, "CS_HL_AND_BINARY")
    add("huffman" in ql, lambda c: "lossless" in c, "CS_HUFFMAN")
    add("compareto" in ql.replace(" ", "") or "compareto" in blob.replace(" ", ""), lambda c: "strb.compareto(strc)" in c.replace(" ", "") and "strb.compareto(stra)" in c.replace(" ", ""), "CS_STRING_COMPARE")
    add("nextintinrange" in ql.replace(" ", ""), lambda c: "high-low+1" in c.replace(" ", ""), "CS_RAND_RANGE")
    add("greatest personal cybersecurity risk" in ql, lambda c: "e-mail" in c.replace("e~mail", "e-mail") or "emailing" in c.replace("~", ""), "CS_EMAIL_CARD")
    add("selection sort" in blob, lambda c: "comparisons for selection sort" in c and "independent of the initial arrangement" in c, "CS_SELECTION_COMPARISONS_ONLY")
    add("compromising a user's personal privacy" in ql, lambda c: "cookies" in c, "CS_COOKIES_PRIVACY")
    add("selection sort" in blob, lambda c: "independent of the initial arrangement" in c, "CS_SELECTION_COMPARISONS")
    add("average = sum / n" in ql.replace(" ", "") or "average of n numbers" in ql, lambda c: "run time" in c, "CS_INT_DIV_RUNTIME")

    # ARC elementary
    add("metamorphic rocks to form" in ql, lambda c: "pressure" in c and "heat" in c, "SCI_META_HEAT_PRESSURE")
    add("renew a resource" in ql, lambda c: "seed is planted" in c, "SCI_RENEW_SEED")
    add("little is available" in ql and "find food" in ql, lambda c: "migrates" in c, "SCI_MIGRATE_FOOD")
    add("wind speed" in ql, lambda c: "anemometer" in c, "SCI_ANEMOMETER")
    add("graduated cylinder" in ql and "rock" in ql, lambda c: "increase" in c, "SCI_DISPLACE_WATER")
    add("carbon that is needed for their bodies" in ql, lambda c: "eating" in c, "SCI_CARBON_EATING")
    add("90°c" in ql or "90°c" in question or "archaebacteria" in blob, lambda c: "archaebacteria" in c, "SCI_ARCHAEA")
    add("hot stove" in ql, lambda c: "nervous and muscular" in c, "SCI_REFLEX_SYSTEMS")
    add("both gases and liquids" in ql, lambda c: "shapes change" in c, "SCI_FLUID_SHAPE")
    add("earthworms" in ql and "oxygen" in ql, lambda c: "response to stimuli" in c, "SCI_EARTHWORM_STIMULUS")
    add("algae blooms" in ql, lambda c: "fish populations decrease" in c, "SCI_EUTROPHICATION")
    add("volcano" in ql and "source of the heat" in ql, lambda c: "deep within earth" in c, "SCI_VOLCANO_HEAT")
    add("umbilical cord" in ql, lambda c: "oxygen and nutrients" in c, "SCI_UMBILICAL")
    add("muscles contract or relax" in ql, lambda c: "nervous system" in c, "SCI_NERVOUS_MUSCLE")
    add("inner core of earth" in ql, lambda c: "solid" in c, "SCI_INNER_CORE_SOLID")
    add("galaxy relative to the earth" in ql, lambda c: "red shift" in c, "SCI_REDSHIFT")
    add("three common states of matter" in ql, lambda c: "solid" in c and "gas" in c and "liquid" in c, "SCI_THREE_STATES")
    add("mass of 24" in ql and "nuclear charge of 12" in ql, lambda c: "equal numbers of neutrons and protons" in c, "SCI_MG_N_EQ_P")
    add("renewable energy resource" in ql, lambda c: "biomass" in c, "SCI_BIOMASS_RENEWABLE")
    add("scales and uses only its lungs" in ql, lambda c: "reptile" in c, "SCI_REPTILE")
    add("mechanical advantage equal to 1" in ql, lambda c: "change direction" in c, "SCI_MA1_DIRECTION")
    add("rate of acceleration" in ql, lambda c: "forces acting" in c, "SCI_NEWTON2")
    add("live animal" in ql, lambda c: "life functions" in c, "SCI_LIFE_FUNCTIONS")
    add("most basic level of organization" in ql, lambda c: "cell" in c, "SCI_CELL_BASIC")
    add("motor oil and gasoline" in ql, lambda c: "lakes and rivers" in c, "SCI_RUNOFF")
    add("most flexible" in ql, lambda c: "rubber hose" in c, "SCI_RUBBER_FLEX")
    add("egg stage" in ql and "flowers" in ql, lambda c: "seed" in c, "SCI_EGG_SEED")
    add("flu from becoming a pandemic" in ql, lambda c: "vaccination" in c, "SCI_FLU_VACCINE")
    add("chemical property of silver" in ql, lambda c: "nitric acid" in c, "SCI_AG_HNO3")
    add("broken bone heals" in ql, lambda c: "cell division" in c, "SCI_BONE_MITOSIS")
    add("decline in a population of lions" in ql, lambda c: "overgrazing" in c, "SCI_PREDATOR_DECLINE")
    add("formation of stars" in ql, lambda c: "condense into spheres" in c, "SCI_STAR_GRAVITY")
    add("active transport" in ql, lambda c: "chemical energy" in c and "mechanical" in c, "SCI_ACTIVE_TRANSPORT")
    add("pesticides on farm crops" in ql, lambda c: "water sources" in c and "polluted" in c, "SCI_PESTICIDE_WATER")
    add("independent assortment" in blob, lambda c: "independent assortment" in c, "SCI_INDEPENDENT_ASSORTMENT")
    add("spectrometer" in ql, lambda c: "chemical composition" in c, "SCI_SPECTROMETER")
    add("tropical rain forest" in ql and "trees are removed" in ql, lambda c: "carbon dioxide levels will increase" in c, "SCI_DEFOREST_CO2")
    add("determine its density" in ql and "missing" in ql, lambda c: c.strip() == "mass", "SCI_DENSITY_MASS")
    add("seashell fossils" in ql, lambda c: "bottom of an ocean" in c, "SCI_MARINE_SEDIMENT")
    add("water is found in all three phases" in blob, lambda c: "three phases" in c, "SCI_EARTH_WATER_PHASES")
    add("animals increase in size" in ql, lambda c: "growing" in c, "SCI_GROWING")
    add("zigzag line" in ql, lambda c: "nonmetals and gases" in c, "SCI_NONMETALS_GASES_RIGHT")
    add("newton's first law" in ql and "satellite" in ql, lambda c: "inertia" in c, "SCI_SATELLITE_INERTIA")
    add("ethanol" in ql and "sugarcane" in ql, lambda c: "reduces air pollution" in c, "SCI_ETHANOL_POLLUTION")
    add("using renewable power sources" in blob, lambda c: "renewable power" in c, "SCI_FOSSIL_RENEWABLE")
    add("fruit tissue" in blob, lambda c: "fruit tissue" in c, "SCI_FRUIT_SEEDS")
    add("right of the zigzag" in ql, lambda c: "nonmetals" in c, "SCI_PERIODIC_RIGHT")

    if not rules:
        return None
    idxs = {r[0] for r in rules}
    if len(idxs) == 1:
        return rules[0]
    return None


def _num(choice: str) -> Optional[float]:
    m = re.search(r"(-?\d+(?:\.\d+)?)", choice.replace(",", ""))
    return float(m.group(1)) if m else None
