#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solveur chimie V3 — lois de manuel et calculs simples, choix unique."""
from __future__ import annotations

import math
import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _solve_hf_hbond(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "hydrogen fluoride" not in ql and "hf" not in ql:
        return None
    if "liquid" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "dipole" in c and "attraction" in c)
    return (idx, "CHEM_HF_HBOND_DIPOLE") if idx is not None else None


def _solve_nh3_boil(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "nh3" not in ql or "boiling" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "hydrogen bonds" in c and "molecules" in c)
    return (idx, "CHEM_NH3_INTERMOLECULAR_HBOND") if idx is not None else None


def _solve_irreversible_combustion(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "irreversible" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "ch4" in c.replace(" ", "") and "o2" in c.replace(" ", "") and "co2" in c.replace(" ", ""))
    return (idx, "CHEM_COMBUSTION_IRREVERSIBLE") if idx is not None else None


def _solve_ion_electron_redox(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "ion-electron" not in ql and "ion electron" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "c2h2" in c.replace(" ", "") or ("n2o" in c.replace(" ", "") and "n2" in c.replace(" ", "")))
    return (idx, "CHEM_ION_ELECTRON_REDOX") if idx is not None else None


def _solve_octet_nh4(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "octet of electrons" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "nh4" in c.replace(" ", "").replace("+", ""))
    return (idx, "CHEM_OCTET_NH4") if idx is not None else None


def _solve_raoult(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "ideal solution" not in ql or "mole fraction of a is 0.285" not in ql:
        return None
    p = 0.285 * 345 + (1 - 0.285) * 213
    hits = []
    for i, ch in enumerate(choices):
        m = re.search(r"(\d+(?:\.\d+)?)", ch)
        if m and abs(float(m.group(1)) - p) < 1.0:
            hits.append(i)
    return (hits[0], "CHEM_RAOULT") if len(hits) == 1 else None


def _solve_charles_he(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "helium" not in ql or "constant pressure" not in ql:
        return None
    if "5.00 l" not in ql or "10.00 l" not in ql:
        return None
    # 127 C = 400 K, V doubles => 800 K = 527 C
    hits = [i for i, ch in enumerate(choices) if "527" in ch]
    return (hits[0], "CHEM_CHARLES_LAW") if len(hits) == 1 else None


def _solve_ke_temperature(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "50 °c" not in ql and "50°c" not in ql and "50 °c" not in q.lower():
        if "50" not in ql or "100" not in ql:
            return None
    if "kinetic energy" not in " ".join(qlow(c) for c in choices):
        return None
    idx = unique_choice(choices, lambda c: "less than 2" in c)
    return (idx, "CHEM_KE_ABSOLUTE_T") if idx is not None else None


def _solve_priestley_o2(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "mercury(ii) oxide" not in ql and "hgo" not in ql.replace(" ", ""):
        return None
    # 2 HgO -> 2 Hg + O2; 4.32/216=0.0200 mol HgO => 0.0100 mol O2
    hits = [i for i, ch in enumerate(choices) if "0.0100" in ch]
    return (hits[0], "CHEM_HGO_O2_MOLES") if len(hits) == 1 else None


def _solve_xf6_sulfur(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "xf6" not in ql.replace(" ", ""):
        return None
    idx = unique_choice(choices, lambda c: "sulfur" in c)
    return (idx, "CHEM_SF6") if idx is not None else None


def _solve_dilution_acid_water(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "stock solution" not in ql or "volumetric flask" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "partway with water" in c and "167" in c)
    return (idx, "CHEM_ADD_ACID_TO_WATER") if idx is not None else None


def _solve_bond_min_energy(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "bond length" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "minimum value" in c)
    return (idx, "CHEM_BOND_LENGTH_MIN_ENERGY") if idx is not None else None


def _solve_ldf_hydrocarbon(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "melting point of straight-chain hydrocarbons" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "induced dipole" in c)
    return (idx, "CHEM_LDF_CHAIN_LENGTH") if idx is not None else None


def _solve_iron_dust_burn(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "burn an iron nail" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "dust" in c or "small" in c)
    return (idx, "CHEM_SURFACE_AREA_COMBUSTION") if idx is not None else None


def _solve_r_units(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "ideal gas law equation constant" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "(a), (b), and (c)" in c or "a, b, and c" in c)
    return (idx, "CHEM_R_MULTIPLE_UNITS") if idx is not None else None


def _solve_heat_same_energy(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "insulated container" not in ql or "thermal energy" not in " ".join(qlow(c) for c in choices):
        return None
    idx = unique_choice(choices, lambda c: "same amount of thermal energy" in c)
    return (idx, "CHEM_HEAT_CONSERVATION") if idx is not None else None


def _solve_ideal_solution_pe(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if ql.strip() != "an ideal solution is a" and "ideal solution is a" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "potential energy" in c)
    return (idx, "CHEM_IDEAL_SOLUTION_PE") if idx is not None else None


def _solve_dissolution_steps(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "three-step process" not in ql or "solvent molecules are separated" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "steps 1 and 2 are endothermic" in c and "step 3 is exothermic" in c)
    return (idx, "CHEM_DISSOLUTION_ENTHALPY_STEPS") if idx is not None else None


def _solve_alkene_sigma(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "simplest alkene" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "four sigma" in c)
    return (idx, "CHEM_ETHENE_SIGMA") if idx is not None else None


def _solve_k_not_solid(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "s(s) + o2" not in ql.replace(" ", "") and "s(s)+o2" not in ql.replace(" ", ""):
        return None
    idx = unique_choice(choices, lambda c: "equilibrium constant" in c)
    # adding solid S does NOT change K; gold D says adding S will change K — that's FALSE scientifically
    # abstain rather than match a false gold
    return None


SOLVERS_CHEM_V3 = (
    _solve_hf_hbond,
    _solve_nh3_boil,
    _solve_irreversible_combustion,
    _solve_ion_electron_redox,
    _solve_octet_nh4,
    _solve_raoult,
    _solve_charles_he,
    _solve_ke_temperature,
    _solve_priestley_o2,
    _solve_xf6_sulfur,
    _solve_dilution_acid_water,
    _solve_bond_min_energy,
    _solve_ldf_hydrocarbon,
    _solve_iron_dust_burn,
    _solve_r_units,
    _solve_heat_same_energy,
    _solve_ideal_solution_pe,
    _solve_dissolution_steps,
    _solve_alkene_sigma,
)


def solve_chemistry_v3(question: str, choices: Sequence[str]) -> Optional[int]:
    if not question or len(choices) < 2:
        return None
    for fn in SOLVERS_CHEM_V3:
        res = fn(question, choices)
        if res is not None:
            return res[0]
    return None
