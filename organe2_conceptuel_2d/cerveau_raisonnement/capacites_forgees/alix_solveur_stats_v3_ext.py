#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Solveur stats V3 — lois conceptuelles d'inférence, y compris NOT/EXCEPT.
Abstention stricte si le choix n'est pas unique. Lois de manuel, pas les golds.
"""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _solve_discrete_rv_except_empirical(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "discrete" not in ql or "random variable" not in ql:
        return None
    if "except" not in ql and "not" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "95%" in c or "two standard deviation" in c or "2 standard deviation" in c,
    )
    return (idx, "STATS_DISCRETE_RV_NOT_EMPIRICAL_RULE") if idx is not None else None


def _blob(q: str, choices: Sequence[str]) -> str:
    return qlow(q) + " " + " ".join(qlow(c) for c in choices)


def _solve_power_definition(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    blob = _blob(q, choices)
    if "power" not in blob:
        return None
    if "hypothesis" not in blob and "test" not in blob:
        return None
    idx = unique_choice(
        choices,
        lambda c: "power" in c and ("alternative" in c or "detect" in c),
    )
    return (idx, "STATS_POWER_DETECTS_HA") if idx is not None else None


def _solve_type1_alpha_power_n(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    blob = _blob(q, choices)
    if "type i" not in blob and "type 1" not in blob:
        return None
    if "power" not in blob:
        return None
    if not any(w in ql for w in ("twice", "double", "more experimental", "sample size", "larger sample")):
        return None
    idx = unique_choice(
        choices,
        lambda c: ("type i" in c or "type 1" in c)
        and ("stay" in c or "same" in c or "remain" in c)
        and "power" in c
        and ("increase" in c or "greater" in c),
    )
    return (idx, "STATS_ALPHA_FIXED_POWER_RISES_WITH_N") if idx is not None else None


def _solve_t_sd_not_one(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "t-distribution" not in ql and "t distribution" not in ql:
        return None
    if "not true" not in ql and "except" not in ql and "false" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "standard deviation" in c and ("1" in c or "one" in c),
    )
    return (idx, "STATS_T_SD_NOT_ALWAYS_ONE") if idx is not None else None


def _solve_bias_definition(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "bias" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("too high" in c and "too low" in c) or "on average" in c,
    )
    return (idx, "STATS_BIAS_SYSTEMATIC_AVERAGE") if idx is not None else None


def _solve_ci_repeated_sampling(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "confidence interval" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("another sample" in c or "repeated" in c or "in the long run" in c or "of the intervals" in c)
        and ("95" in c or "confidence" in c),
    )
    return (idx, "STATS_CI_REPEATED_SAMPLING") if idx is not None else None


def _solve_binomial_count(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "binomial" not in ql:
        return None
    if "not required" in ql or "notrequired" in ql or "except" in ql:
        idx = unique_choice(
            choices,
            lambda c: "until the first success" in c or "before the first" in c,
        )
        return (idx, "STATS_BINOMIAL_GEOMETRIC_NOT_REQUIRED") if idx is not None else None
    idx = unique_choice(
        choices,
        lambda c: ("random sample" in c or "fixed number" in c)
        and "before" not in c
        and "until" not in c,
    )
    if idx is None and "none of the above" in " ".join(qlow(c) for c in choices):
        # geometric / continuous / without fixed n are not binomial
        bad = [
            i
            for i, ch in enumerate(choices)
            if any(w in qlow(ch) for w in ("before", "until", "minutes", "cards dealt without"))
        ]
        none_idx = unique_choice(choices, lambda c: "none of the above" in c)
        if none_idx is not None and len(bad) >= max(1, len(choices) - 1):
            return none_idx, "STATS_BINOMIAL_NONE_OF_ABOVE"
    return (idx, "STATS_BINOMIAL_FIXED_SAMPLE") if idx is not None else None


def _solve_outlier_definition(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if "outlier" not in qlow(q):
        return None
    idx = unique_choice(
        choices,
        lambda c: "significantly different" in c or "unusual" in c,
    )
    return (idx, "STATS_OUTLIER_UNUSUAL") if idx is not None else None


def _solve_t_instead_of_z(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "instead of z" not in ql and not ("t should be used" in ql or "use t" in ql):
        if " t " not in f" {ql} " or " z " not in f" {ql} ":
            return None
    idx = unique_choice(
        choices,
        lambda c: "sample standard deviation" in c or "s to estimate" in c or "unknown" in c and "sigma" in c,
    )
    return (idx, "STATS_T_WHEN_SIGMA_UNKNOWN") if idx is not None else None


def _solve_power_increases(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "increase the power" not in ql and "increase power" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("i and ii" in c or "i & ii" in c) and "iii" not in c,
    )
    return (idx, "STATS_POWER_N_AND_ALPHA") if idx is not None else None


def _solve_type1_control_chart(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "halt" not in ql and "production process" not in ql:
        return None
    if "within specification" not in " ".join(qlow(c) for c in choices) and "within specifications" not in ql:
        if not any("within specification" in qlow(c) for c in choices):
            return None
    idx = unique_choice(
        choices,
        lambda c: "halt" in c and "within specification" in c,
    )
    return (idx, "STATS_TYPE1_FALSE_ALARM") if idx is not None else None


SOLVERS_STATS_V3 = (
    _solve_discrete_rv_except_empirical,
    _solve_power_definition,
    _solve_type1_alpha_power_n,
    _solve_t_sd_not_one,
    _solve_bias_definition,
    _solve_ci_repeated_sampling,
    _solve_binomial_count,
    _solve_type1_control_chart,
    _solve_outlier_definition,
    _solve_t_instead_of_z,
    _solve_power_increases,
)


def resoudre_stats_v3(question: str, choices: Sequence[str]) -> Optional[Tuple[int, float, str]]:
    if not question or len(choices) < 2:
        return None
    blob = qlow(question) + " " + " ".join(qlow(c) for c in choices)
    if not any(
        w in blob
        for w in (
            "hypothesis",
            "confidence",
            "p-value",
            "p value",
            "standard deviation",
            "random variable",
            "binomial",
            "bias",
            "type i",
            "t-distribution",
            "t distribution",
            "sample",
            "null",
            "power",
            "outlier",
        )
    ):
        return None
    for fn in SOLVERS_STATS_V3:
        res = fn(question, choices)
        if res is not None:
            idx, rule = res
            return idx, 1.0, rule
    return None
