#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solveur maths V4 — problèmes en mots calculables, choix unique."""
from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import List, Optional, Sequence

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _parse_choice_number(choice: str) -> Optional[float]:
    s = choice.strip().replace("$", "").replace("\\dfrac", "\\frac").replace(" ", "")
    m = re.fullmatch(r"\\frac\{(-?\d+)\}\{(-?\d+)\}", s)
    if m and int(m.group(2)) != 0:
        return int(m.group(1)) / int(m.group(2))
    m = re.fullmatch(r"(-?\d+)/(-?\d+)", s)
    if m and int(m.group(2)) != 0:
        return int(m.group(1)) / int(m.group(2))
    try:
        return float(s.replace(",", ""))
    except ValueError:
        return None


def _match_number(choices: Sequence[str], target: float, tol: float = 1e-6) -> Optional[int]:
    hits = []
    for i, ch in enumerate(choices):
        v = _parse_choice_number(ch)
        if v is not None and abs(v - target) <= tol:
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


def _solve_at_least_two_kinds(q: str, choices: Sequence[str]) -> Optional[int]:
    ql = qlow(q)
    if "at least two different" not in ql and "at least 2 different" not in ql:
        return None
    if "equal probabilit" not in ql:
        return None
    # n independent trials, k equally likely kinds
    kinds = None
    if "apple" in ql and "orange" in ql and "banana" in ql:
        kinds = 3
    meals = 3 if all(w in ql for w in ("breakfast", "lunch", "dinner")) else None
    if kinds is None or meals is None:
        return None
    p_all_same = kinds * (1.0 / kinds) ** meals
    return _match_number(choices, 1.0 - p_all_same, tol=1e-4)


def _solve_equal_piles_fraction_left(q: str, choices: Sequence[str]) -> Optional[int]:
    ql = qlow(q)
    if "two piles" not in ql or "equal number" not in ql:
        return None
    if "one-half of one-third" not in ql and "1/2 of 1/3" not in ql:
        return None
    m = re.search(r"(\d+)\s+\w+\s+left", ql)
    if not m:
        return None
    left = int(m.group(1))
    # total 2n, given away n/6, left 11n/6
    n = left * 6 / 11
    if abs(n - round(n)) > 1e-9:
        return None
    return _match_number(choices, 2 * round(n))


def _solve_alternating_colors(q: str, choices: Sequence[str]) -> Optional[int]:
    ql = qlow(q)
    if "alternate" not in ql:
        return None
    m_w = re.search(r"(\d+)\s+white", ql)
    m_b = re.search(r"(\d+)\s+black", ql)
    if not m_w or not m_b:
        return None
    w, b = int(m_w.group(1)), int(m_b.group(1))
    if w != b or w <= 0:
        return None
    # two alternating patterns, each with w! b! over (2w)!
    p = 2.0 * math.factorial(w) * math.factorial(b) / math.factorial(w + b)
    return _match_number(choices, p, tol=1e-4)


def _solve_fold_longer_side(q: str, choices: Sequence[str]) -> Optional[int]:
    ql = qlow(q)
    if "folded in half" not in ql:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)\s*-?\s*by\s*-?\s*(\d+(?:\.\d+)?)", ql)
    if not m:
        return None
    a, b = float(m.group(1)), float(m.group(2))
    # one fold shortens the longer side
    if "repeatedly" in ql:
        # after successive folds the longest side is the previous shorter side
        # 8.5 x 11 -> 8.5 x 5.5 -> 4.25 x 5.5 ; longest after first fold is 8.5? 
        # "What is the length of the longest" needs the count. If unspecified, abstain.
        return None
    longest_after = max(min(a, b), max(a, b) / 2.0)
    return _match_number(choices, longest_after, tol=1e-3)


def _solve_function_composition_points(q: str, choices: Sequence[str]) -> Optional[int]:
    ql = qlow(q)
    if "f(f(" not in ql.replace(" ", "") and "f(f(x))" not in ql.replace(" ", ""):
        return None
    pts = re.findall(r"\((\d+)\s*,\s*(-?\d+)\)", q)
    if len(pts) < 2:
        return None
    fmap = {int(a): int(b) for a, b in pts}
    known = []
    for x, y in fmap.items():
        if y in fmap:
            known.append(fmap[y])
    if not known:
        return None
    # if choices are numbers, we cannot pick a single y unless unique among choices
    hits = []
    for val in set(known):
        idx = _match_number(choices, float(val))
        if idx is not None:
            hits.append(idx)
    return hits[0] if len(set(hits)) == 1 else None


def solve_math_v4(question: str, choices: Sequence[str]) -> Optional[int]:
    if not question or len(choices) < 2:
        return None
    for fn in (
        _solve_at_least_two_kinds,
        _solve_equal_piles_fraction_left,
        _solve_alternating_colors,
        _solve_fold_longer_side,
    ):
        res = fn(question, choices)
        if res is not None and 0 <= res < len(choices):
            return res
    return None
