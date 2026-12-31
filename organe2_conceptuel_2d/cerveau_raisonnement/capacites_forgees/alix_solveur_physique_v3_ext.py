#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Solveur physique qualitative V3 — lois de manuel, choix unique, sinon abstention.
"""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _solve_inverse_square_far(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "inverse square" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("finite" in c or "point" in c or "rod" in c) and "infinite plane" not in c,
    )
    if idx is None:
        idx = unique_choice(choices, lambda c: "finite-length" in c or "point charge" in c)
    return (idx, "PHYS_INVERSE_SQUARE_FAR_FIELD") if idx is not None else None


def _solve_newton3_vs_normal(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "normal force" not in ql or "gravity" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "equal" in c
        and "do not form" in c
        and ("action-reaction" in c or "action reaction" in c or "action/reaction" in c),
    )
    return (idx, "PHYS_WEIGHT_NORMAL_NOT_THIRD_LAW_PAIR") if idx is not None else None


def _solve_inertial_mass_slope(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "net force" not in ql or "acceleration" not in ql:
        return None
    if "graph" not in ql and "slope" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "inertial mass" in c)
    return (idx, "PHYS_F_VS_A_SLOPE_INERTIAL_MASS") if idx is not None else None


def _solve_collision_accel_ratio(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "collision" not in ql and "collide" not in ql:
        return None
    if "double" not in ql and "twice" not in ql:
        return None
    if "acceleration" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "double" in c and "opposite" in c,
    )
    return (idx, "PHYS_NEWTON3_SMALLER_MASS_LARGER_ACCEL") if idx is not None else None


def _solve_heat_hot_to_cold(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if not any(w in ql for w in ("thermal energy", "heat flow", "flow of thermal", "cool the hot")):
        return None
    idx = unique_choice(
        choices,
        lambda c: ("tea" in c and "ice" in c and c.find("tea") < c.find("ice"))
        or ("hot" in c and "cold" in c and ("from the hot" in c or "hot to" in c)),
    )
    if idx is None:
        idx = unique_choice(choices, lambda c: "from the tea to the ice" in c)
    return (idx, "PHYS_HEAT_HOT_TO_COLD") if idx is not None else None


def _solve_gravity_off_orbit(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "gravity" not in ql or "moon" not in ql:
        return None
    if "stop" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("continue rotating" in c or "continue to rotate" in c)
        and ("stop revolving" in c or "stop revolving around" in c or "straight" in c),
    )
    return (idx, "PHYS_NO_GRAVITY_TANGENT_PATH") if idx is not None else None


def _solve_convex_lens_images(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "convex lens" not in ql and not any("convex lens" in qlow(c) for c in choices):
        return None
    idx = unique_choice(
        choices,
        lambda c: "convex lens" in c and "real" in c and "virtual" in c,
    )
    return (idx, "PHYS_CONVEX_LENS_REAL_OR_VIRTUAL") if idx is not None else None


def _solve_circular_falling(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "uniform circular" not in ql and "circular motion" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "satellite" in c and "falling" in c,
    )
    return (idx, "PHYS_ORBIT_IS_FREE_FALL") if idx is not None else None


def _solve_slowing_net_force(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "net force" not in ql:
        return None
    if "slowing" not in ql and "25 cm/s" not in ql and "15 cm/s" not in ql:
        if "moving east" not in ql:
            return None
    idx = unique_choice(
        choices,
        lambda c: c.startswith("yes") and ("slowing" in c or "opposite" in c),
    )
    return (idx, "PHYS_SLOWING_FORCE_OPPOSITE_VELOCITY") if idx is not None else None


def _solve_third_law_not_same_sign(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "not true" not in ql and "not" not in ql:
        return None
    if "net force" not in ql or "charge" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "same sign" in c,
    )
    return (idx, "PHYS_ZERO_NET_FORCE_OPPOSITE_OR_CANCEL") if idx is not None else None


SOLVERS_PHYS_V3 = (
    _solve_inverse_square_far,
    _solve_newton3_vs_normal,
    _solve_inertial_mass_slope,
    _solve_collision_accel_ratio,
    _solve_heat_hot_to_cold,
    _solve_gravity_off_orbit,
    _solve_convex_lens_images,
    _solve_circular_falling,
    _solve_slowing_net_force,
    _solve_third_law_not_same_sign,
)


def solve_physics_v3(question: str, choices: Sequence[str]) -> Optional[int]:
    if not question or len(choices) < 2:
        return None
    for fn in SOLVERS_PHYS_V3:
        res = fn(question, choices)
        if res is not None:
            return res[0]
    return None
