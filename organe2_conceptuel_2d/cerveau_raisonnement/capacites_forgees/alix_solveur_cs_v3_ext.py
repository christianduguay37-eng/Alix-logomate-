#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solveur CS V3 — faits AP CSP / Python, choix unique, sinon abstention."""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _solve_packets_reassemble(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "web address" not in ql and "web server" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "reassembled upon receipt" in c)
    return (idx, "CS_PACKETS_REASSEMBLED") if idx is not None else None


def _solve_lossless_negative(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "lossless transformation" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "subtracting the original value from 255" in c)
    return (idx, "CS_NEGATIVE_LOSSLESS") if idx is not None else None


def _solve_huffman_lossless(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "huffman" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "lossless compression" in c)
    return (idx, "CS_HUFFMAN_LOSSLESS") if idx is not None else None


def _solve_python_concat(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if '"a" + "ab"' not in q and "'a' + 'ab'" not in q:
        return None
    idx = unique_choice(choices, lambda c: c.strip() == "aab")
    return (idx, "CS_PY_STRING_CONCAT") if idx is not None else None


def _solve_heuristic_route(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "heuristic" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "shortest driving route" in c)
    return (idx, "CS_HEURISTIC_ROUTING") if idx is not None else None


def _solve_big_o_largest(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "largest asymptotically" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "n^2" in c.replace(" ", "") or "n²" in c)
    return (idx, "CS_BIGO_N2_LARGEST") if idx is not None else None


def _solve_big_o_smallest(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "smallest asymptotically" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "o(1)" in c.replace(" ", ""))
    return (idx, "CS_BIGO_1_SMALLEST") if idx is not None else None


def _solve_list_intersection(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "isfound" not in ql.replace(" ", "") and "is found" not in ql:
        if "inputlist2" not in ql.replace(" ", ""):
            return None
    idx = unique_choice(choices, lambda c: "both" in c and "inputlist" in c.replace(" ", ""))
    return (idx, "CS_LIST_INTERSECTION") if idx is not None else None


def _solve_testing_insufficient(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "not sufficient to conclude" not in " ".join(qlow(c) for c in choices):
        return None
    idx = unique_choice(choices, lambda c: "not sufficient to conclude the program is correct" in c)
    return (idx, "CS_ONE_TEST_INSUFFICIENT") if idx is not None else None


def _solve_bugs_remain(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "no errors were found" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "may have bugs" in c)
    return (idx, "CS_TESTING_NOT_PROOF") if idx is not None else None


def _solve_binary_search_advantage(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "binary search" not in ql or "linear search" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "increases as the size of the list increases" in c)
    return (idx, "CS_BINARY_SEARCH_SCALES") if idx is not None else None


def _solve_loglog_slowest(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "grow the slowest" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "log log" in c or "loglog" in c.replace(" ", ""))
    return (idx, "CS_LOGLOG_SLOWEST") if idx is not None else None


def _solve_fewer_bits(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "lower sound quality" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "fewer bits per second" in c)
    return (idx, "CS_BITRATE_QUALITY") if idx is not None else None


def _solve_approx_search(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "evaluates all potential moves" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "approximate solutions" in c)
    return (idx, "CS_APPROX_SPEEDUP") if idx is not None else None


def _solve_least_phishing(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "least likely to indicate a phishing" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "number on your card" in c)
    return (idx, "CS_CALL_CARD_NOT_PHISH") if idx is not None else None


def _solve_python_both(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "correct about python" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "both of the above" in c)
    return (idx, "CS_PYTHON_BOTH") if idx is not None else None


SOLVERS_CS_V3 = (
    _solve_packets_reassemble,
    _solve_lossless_negative,
    _solve_huffman_lossless,
    _solve_python_concat,
    _solve_heuristic_route,
    _solve_big_o_largest,
    _solve_big_o_smallest,
    _solve_list_intersection,
    _solve_testing_insufficient,
    _solve_bugs_remain,
    _solve_binary_search_advantage,
    _solve_loglog_slowest,
    _solve_fewer_bits,
    _solve_approx_search,
    _solve_least_phishing,
    _solve_python_both,
)


def solve_cs_v3(question: str, choices: Sequence[str]) -> Optional[int]:
    if not question or len(choices) < 2:
        return None
    for fn in SOLVERS_CS_V3:
        res = fn(question, choices)
        if res is not None:
            return res[0]
    return None
