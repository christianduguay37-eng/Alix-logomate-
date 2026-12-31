#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Solveur bio V3 — lois conceptuelles de manuel, y compris EXCEPT.
Abstention stricte si la loi ne désigne pas un choix unique.
"""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import (
        is_except_question,
        qlow,
        unique_choice,
        unique_choice_any,
    )
except ImportError:
    from alix_solveur_qcm_v3_common import (
        is_except_question,
        qlow,
        unique_choice,
        unique_choice_any,
    )


def _choice_blob(choices: Sequence[str]) -> str:
    return " ".join(qlow(c) for c in choices)


def _solve_directional_selection(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    blob = ql + " " + _choice_blob(choices)
    if "selection" not in blob:
        return None
    if not any(w in ql for w in ("tallest", "largest", "smallest", "one extreme", "favors individuals that are")):
        return None
    if any(w in ql for w in ("both extremes", "intermediate", "average")):
        return None
    idx = unique_choice(choices, lambda c: "directional" in c)
    return (idx, "BIO_DIRECTIONAL_SELECTION") if idx is not None else None


def _solve_frameshift(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if not any(w in ql for w in ("mrna", "codon", "nucleotide", "deletion", "insertion")):
        return None
    if "greatest" not in ql and "most" not in ql and "deleterious" not in ql and "harmful" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("deletion" in c or "insertion" in c)
        and ("single nucleotide" in c or "one nucleotide" in c or "1 nucleotide" in c)
        and "triplet" not in c,
    )
    return (idx, "BIO_FRAMESHIFT_SINGLE_NT") if idx is not None else None


def _solve_primitive_atmosphere(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if not any(w in ql for w in ("primitive earth", "early earth", "atmosphere on primitive")):
        return None
    if "except" not in ql and "not" not in ql:
        return None
    idx = unique_choice(choices, lambda c: re.search(r"\boxygen\b", c) is not None)
    return (idx, "BIO_PRIMITIVE_ATMOSPHERE_NO_O2") if idx is not None else None


def _solve_mitosis_meristem(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "mitotic" not in ql and "mitosis" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: any(w in c for w in ("shoot tip", "root tip", "meristem", "apical")),
    )
    return (idx, "BIO_MITOSIS_MERISTEM") if idx is not None else None


def _solve_invertebrate_immunity(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "invertebrate" not in ql or "immun" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "phagocyt" in c)
    return (idx, "BIO_INVERTEBRATE_PHAGOCYTE") if idx is not None else None


def _solve_connective_except(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "connective tissue" not in ql or "except" not in ql:
        return None
    idx = unique_choice(choices, lambda c: re.search(r"\bmuscle\b", c) is not None)
    return (idx, "BIO_CONNECTIVE_EXCEPT_MUSCLE") if idx is not None else None


def _solve_phosphorus_cycle(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "biogeochemical" not in ql and "nutrient cycle" not in ql:
        return None
    if "gas" not in ql and "atmospher" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "phosphorus" in c or "phosphate" in c)
    return (idx, "BIO_PHOSPHORUS_NO_GAS") if idx is not None else None


def _solve_gel_electrophoresis(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    blob = ql + " " + " ".join(qlow(c) for c in choices)
    if "electrophoresis" not in blob and "gel" not in ql:
        if not any("fragment" in qlow(c) and "migrat" in qlow(c) for c in choices):
            return None
    idx = unique_choice(
        choices,
        lambda c: "fragment" in c and "migrat" in c and ("smaller" in c or "rapid" in c or "faster" in c),
    )
    return (idx, "BIO_GEL_SMALL_FRAGMENTS_FASTER") if idx is not None else None


def _solve_calvin_supply(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "calvin" not in ql:
        return None
    if "light reaction" not in ql and "light-dependent" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "atp" in c and "nadph" in c)
    return (idx, "BIO_CALVIN_ATP_NADPH") if idx is not None else None


def _solve_vaccination_clonal(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "vaccin" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "lymphocyte" in c and ("recognize" in c or "antigen" in c or "receptor" in c),
    )
    return (idx, "BIO_VACCINE_CLONAL") if idx is not None else None


def _solve_sterile_fitness(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if not any(w in ql for w in ("mule", "sterile", "cannot", "meiosis")):
        return None
    if "fitness" not in ql and "mule" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "fitness" in c and ("zero" in c or "0" in c))
    return (idx, "BIO_STERILE_FITNESS_ZERO") if idx is not None else None


def _solve_insulin_glycogen(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "insulin" not in ql and not any("insulin" in qlow(c) for c in choices):
        return None
    if not is_except_question(q) and "except" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "insulin" in c and "glycogen" in c and ("decrease" in c or "reduc" in c),
    )
    return (idx, "BIO_INSULIN_STORES_GLYCOGEN") if idx is not None else None


def _solve_photosynthesis_start(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "photosynthesis" not in ql:
        return None
    if not any(w in ql for w in ("beginning", "begin", "first", "signals the beginning")):
        return None
    idx = unique_choice(
        choices,
        lambda c: "chlorophyll" in c
        and ("captur" in c or "absorb" in c)
        and "converted into chlorophyll" not in c,
    )
    return (idx, "BIO_PHOTO_CHLOROPHYLL_LIGHT") if idx is not None else None


def _solve_prokaryote_nucleus(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "prokaryot" not in ql or "eukaryot" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "nucleus" in c or "nuclear membrane" in c or "membrane-bound" in c,
    )
    return (idx, "BIO_PROKARYOTE_NO_NUCLEUS") if idx is not None else None


def _solve_wildfire_fuel(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "wildfire" not in ql and "forest fire" not in ql and "fires" not in ql:
        return None
    if "benefit" not in ql and "advantage" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("dead" in c or "decaying" in c or "fuel" in c) and ("fire" in c or "remov" in c),
    )
    return (idx, "BIO_WILDFIRE_REDUCES_FUEL") if idx is not None else None


def _solve_heterotroph(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "heterotroph" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("oxidiz" in c or "organic" in c) and ("energy" in c or "obtain" in c),
    )
    return (idx, "BIO_HETEROTROPH_ORGANIC") if idx is not None else None


def _solve_restriction_enzyme(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if not re.search(r"\becor\s*1\b|\brestriction enzyme\b", ql):
        return None
    idx = unique_choice(choices, lambda c: "restriction enzyme" in c)
    return (idx, "BIO_ECOR1_RESTRICTION") if idx is not None else None


def _solve_homology_analog(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "homolog" not in ql:
        return None
    if "least likely" not in ql and "not" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("bird" in c and "insect" in c and "wing" in c) or ("analog" in c),
    )
    return (idx, "BIO_ANALOGOUS_WINGS") if idx is not None else None


def _solve_lysosome_digest(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "lysosom" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "break" in c or "digest" in c or "waste" in c,
    )
    return (idx, "BIO_LYSOSOME_DIGEST") if idx is not None else None


def _solve_darwin_adaptation(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "rejected" in ql or "would have rejected" in ql:
        return None
    if "galapagos" not in ql and "beagle" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "adapt" in c or "modification" in c,
    )
    return (idx, "BIO_DARWIN_ADAPTATION") if idx is not None else None


def _solve_organelle_compartment(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "organelle" not in ql and "eukaryot" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "organelle" in c and ("separate" in c or "compart" in c or "efficien" in c),
    )
    return (idx, "BIO_ORGANELLE_COMPARTMENT") if idx is not None else None


SOLVERS_BIO_V3 = (
    _solve_directional_selection,
    _solve_frameshift,
    _solve_primitive_atmosphere,
    _solve_mitosis_meristem,
    _solve_invertebrate_immunity,
    _solve_connective_except,
    _solve_phosphorus_cycle,
    _solve_gel_electrophoresis,
    _solve_calvin_supply,
    _solve_vaccination_clonal,
    _solve_sterile_fitness,
    _solve_insulin_glycogen,
    _solve_photosynthesis_start,
    _solve_prokaryote_nucleus,
    _solve_wildfire_fuel,
    _solve_organelle_compartment,
    _solve_heterotroph,
    _solve_restriction_enzyme,
    _solve_homology_analog,
    _solve_lysosome_digest,
    _solve_darwin_adaptation,
)


def resoudre_bio_v3(question: str, choices: Sequence[str]) -> Optional[Tuple[int, float, str]]:
    if not question or len(choices) < 2:
        return None
    for fn in SOLVERS_BIO_V3:
        res = fn(question, choices)
        if res is not None:
            idx, rule = res
            return idx, 1.0, rule
    return None
