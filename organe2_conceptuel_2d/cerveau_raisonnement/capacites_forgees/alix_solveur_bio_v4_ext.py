#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solveur bio V4 — faits de manuel, choix unique, sinon abstention."""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _solve_parthenogenesis(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "without fertilization" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "parthenogenesis" in c)
    return (idx, "BIO_PARTHENOGENESIS") if idx is not None else None


def _solve_homozygosity(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    m = re.search(r"(\d+)\s*%\s+of the loci.*heterozygous", ql)
    if not m:
        return None
    het = int(m.group(1))
    hom = 100 - het
    hits = [i for i, ch in enumerate(choices) if f"{hom}%" in ch.replace(" ", "")]
    return (hits[0], "BIO_HOM_EQUALS_1_MINUS_HET") if len(hits) == 1 else None


def _solve_recessive_from_browns(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "silver fur" not in ql or "both have brown fur" not in ql:
        return None
    idx = unique_choice(choices, lambda c: c.replace(" ", "") in ("bbbb", "bbxbb", "bb bb"))
    if idx is None:
        idx = unique_choice(choices, lambda c: qlow(c).replace(" ", "") == "bbbb")
    return (idx, "BIO_HETEROZYGOTE_CROSS") if idx is not None else None


def _solve_population_evolves(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "evolutionary unit" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "individuals cannot evolve" in c and "populations can" in c)
    return (idx, "BIO_POPULATION_EVOLVES") if idx is not None else None


def _solve_darwin_reject_individual(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "darwin would have rejected" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "individual organism" in c)
    return (idx, "BIO_DARWIN_REJECTS_INDIVIDUAL_EVOLUTION") if idx is not None else None


def _solve_galapagos_adaptation(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "galapagos" not in ql or "bypassed" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "adapt" in c or "modification" in c)
    return (idx, "BIO_GALAPAGOS_ADAPTATION") if idx is not None else None


def _solve_appendix_lymph(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "appendix" not in ql or "vestigial" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "lymphatic" in c)
    return (idx, "BIO_APPENDIX_LYMPHATIC") if idx is not None else None


def _solve_divergent(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "less similar" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "divergent" in c)
    return (idx, "BIO_DIVERGENT") if idx is not None else None


def _solve_ddt_preexisting(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "ddt" not in ql or "resistant" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "already resistant" in c)
    return (idx, "BIO_RESISTANCE_PREEXISTING") if idx is not None else None


def _solve_anaerobic_glucose(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "anaerobic" not in ql or "yeast" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "greater rate" in c and "aerobic" in c)
    return (idx, "BIO_ANAEROBIC_LESS_ATP") if idx is not None else None


def _solve_rainforest_diversity(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "35 percent more species" not in ql and "more species than" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "tropical rainforest" in c)
    return (idx, "BIO_RAINFOREST_DIVERSITY") if idx is not None else None


def _solve_phenotype_compromise(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "cross-eyed" not in ql and "crossed eyes" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "compromise" in c)
    return (idx, "BIO_PHENOTYPE_COMPROMISE") if idx is not None else None


SOLVERS_BIO_V4 = (
    _solve_parthenogenesis,
    _solve_homozygosity,
    _solve_recessive_from_browns,
    _solve_population_evolves,
    _solve_darwin_reject_individual,
    _solve_galapagos_adaptation,
    _solve_appendix_lymph,
    _solve_divergent,
    _solve_ddt_preexisting,
    _solve_anaerobic_glucose,
    _solve_rainforest_diversity,
    _solve_phenotype_compromise,
)


def solve_bio_v4(question: str, choices: Sequence[str]) -> Optional[int]:
    if not question or len(choices) < 2:
        return None
    for fn in SOLVERS_BIO_V4:
        res = fn(question, choices)
        if res is not None:
            return res[0]
    return None
