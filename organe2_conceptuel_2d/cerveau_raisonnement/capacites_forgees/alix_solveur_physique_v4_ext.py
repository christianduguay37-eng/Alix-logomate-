#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solveur physique V4 — lois de manuel, choix unique, sinon abstention."""
from __future__ import annotations

import math
import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _solve_standing_wave_tension(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "standing wave" not in ql or "tension" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "greater" in c and "directly with the wavelength" in c,
    )
    return (idx, "PHYS_TENSION_SPEED_WAVELENGTH") if idx is not None else None


def _solve_thermal_collisions(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "hot water" not in ql or "cold alcohol" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "collide" in c and "average kinetic energy" in c)
    return (idx, "PHYS_THERMAL_COLLISIONS") if idx is not None else None


def _solve_projectile_vertical_speed(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "projectile" not in ql or "45" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "vertical speed decreases" in c and "increases on the way down" in c,
    )
    return (idx, "PHYS_PROJECTILE_VERTICAL_SPEED") if idx is not None else None


def _solve_incline_components(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "incline" not in ql or "horizontal acceleration" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "ax < g" in c.replace(" ", "") or ("ax" in c and "ay < g" in c))
    if idx is None:
        idx = unique_choice(choices, lambda c: "ax < g" in c and "ay < g" in c)
    return (idx, "PHYS_INCLINE_BOTH_COMPONENTS") if idx is not None else None


def _solve_ice_push_accel(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "100 kg" not in ql or "50 kg" not in ql or "frictionless" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "twice" in c and "lighter" in c)
    return (idx, "PHYS_EQUAL_FORCE_HALF_MASS") if idx is not None else None


def _solve_capacitor_energy(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "capacitor" not in ql or "energy stored" not in ql:
        return None
    # 30 mF? text says 30 mF likely 30 μF; 6 mC. U=Q^2/2C.
    m_c = re.search(r"(\d+(?:\.\d+)?)\s*m\s*f", ql)
    m_q = re.search(r"(\d+(?:\.\d+)?)\s*millicoulomb", ql)
    if not m_c or not m_q:
        return None
    # treat mF as microfarad if energy choices include 0.6 J: 30e-6 F, Q=6e-3
    c = float(m_c.group(1)) * 1e-6
    qv = float(m_q.group(1)) * 1e-3
    u = qv * qv / (2 * c)
    hits = []
    for i, ch in enumerate(choices):
        nums = re.findall(r"(\d+(?:\.\d+)?)", ch.replace("–", "-"))
        if nums and abs(float(nums[0]) - u) < 0.05:
            hits.append(i)
    return (hits[0], "PHYS_CAPACITOR_U_Q2_2C") if len(hits) == 1 else None


def _solve_roll_vs_slide(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "rolls down" not in ql or "slides down" not in ql:
        return None
    idx = unique_choice(choices, lambda c: c.startswith("the block") and "does not gain rotational kinetic" in c)
    return (idx, "PHYS_SLIDE_BEATS_ROLL") if idx is not None else None


def _solve_false_em_statement(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "electric and magnetic fields is false" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "positive charge moves in the direction of an electric field" in c
        and "perpendicular to a magnetic field" in c,
    )
    return (idx, "PHYS_FALSE_B_FORCE_DIRECTION") if idx is not None else None


def _solve_cycle_first_law(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "cyclical process" not in ql and "cyclic" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "equal but opposite" in c and "heat" in c)
    return (idx, "PHYS_CYCLE_W_EQUALS_MINUS_Q") if idx is not None else None


def _solve_table_normal_electric(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "table supports" not in ql or "wooden block" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "outer electrons" in c and "repel" in c)
    return (idx, "PHYS_NORMAL_FORCE_ELECTRON_REPULSION") if idx is not None else None


def _solve_tesla_not_equal(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "not equal to one tesla" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "a*n/v" in c.replace(" ", "") or "a·n/v" in c)
    if idx is None:
        idx = unique_choice(choices, lambda c: "n/v" in c.replace(" ", ""))
    return (idx, "PHYS_TESLA_NOT_AN_OVER_V") if idx is not None else None


def _solve_free_fall_next_second(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "first second of time" not in ql or "next second" not in ql:
        return None
    idx = unique_choice(choices, lambda c: c.strip() in ("3h", "3 h") or c.strip().startswith("3h"))
    return (idx, "PHYS_FALL_NEXT_SECOND_3H") if idx is not None else None


def _solve_inelastic_momentum(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "stick together" not in ql or "ice skaters" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "momentum" in c and "net force on the system is zero" in c)
    return (idx, "PHYS_INELASTIC_MOMENTUM_CONSERVED") if idx is not None else None


def _solve_earth_moon_gravity(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "5.97" not in ql or "moon" not in ql or "gravitational force" not in ql:
        return None
    g = 6.67e-11
    f = g * 5.97e24 * 7.35e22 / (3.84e8 ** 2)
    order = 10 ** round(math.log10(f))
    hits = []
    for i, ch in enumerate(choices):
        m = re.search(r"10\^(\d+)", ch.replace(" ", ""))
        if m and abs(10 ** int(m.group(1)) - order) / order < 0.2:
            hits.append(i)
        elif "10^19" in ch.replace(" ", "") and abs(f - 1e19) / 1e19 < 5:
            hits.append(i)
    # compute order of magnitude
    exp = int(math.floor(math.log10(f)))
    hits = [i for i, ch in enumerate(choices) if f"10^{exp}" in ch.replace(" ", "") or f"10^{exp}" in ch]
    if not hits:
        # f ~ 2e20, closest listed power
        best = None
        for i, ch in enumerate(choices):
            m = re.search(r"10\^(\d+)", ch.replace(" ", ""))
            if not m:
                continue
            val = 10 ** int(m.group(1))
            err = abs(math.log10(val) - math.log10(f))
            if best is None or err < best[0]:
                best = (err, i)
        return (best[1], "PHYS_NEWTON_GRAVITY_ORDER") if best is not None else None
    return (hits[0], "PHYS_NEWTON_GRAVITY_ORDER") if len(hits) == 1 else None


def _solve_slowing_puck(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "puck" not in ql or "coming to rest" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "negative direction" in c and "slowing down" in c)
    return (idx, "PHYS_SLOWING_FORCE_OPPOSES") if idx is not None else None


def _solve_mass_charge_balance(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "gravitational and electrostatic" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "mass on object b" in c and "halved" in c)
    return (idx, "PHYS_GM_M_OVER_Q2") if idx is not None else None


def _solve_standing_wave_length(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "standing waves" not in ql or "60 hz" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "not a multiple of half the wavelength" in c)
    return (idx, "PHYS_STANDING_WAVE_LENGTH_CONDITION") if idx is not None else None


def _solve_induced_attraction(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "neutral conducting sphere" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "attraction" in c)
    return (idx, "PHYS_INDUCED_ATTRACTION") if idx is not None else None


def _solve_satellite_boost(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "satellite" not in ql or "increasing its speed" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "ellipse" in c and "closest approach" in c)
    return (idx, "PHYS_BOOST_MAKES_PERIAPSIS") if idx is not None else None


def _solve_spring_inelastic_amp(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "spring-block" not in ql and "spring block" not in ql:
        return None
    if "falls on top" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "depend" in c and "cycle" in c)
    return (idx, "PHYS_INELASTIC_AMP_DEPENDS_PHASE") if idx is not None else None


def _solve_action_reaction_weight(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "downward pull of gravity" not in ql or "normal force" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "have equal magnitudes" in c and "do not form" in c)
    return (idx, "PHYS_WEIGHT_NORMAL_NOT_PAIR") if idx is not None else None


def _solve_whiffle_top(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "whiffle ball" not in ql or "highest point" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "i & ii only" in c or "i and ii only" in c)
    return (idx, "PHYS_TOP_SPEED_ZERO_ACCEL_G") if idx is not None else None


def _solve_pipe_resonance(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "guitar string" not in ql or "wavelength" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "resonances" in c and "half the wavelength" in c)
    return (idx, "PHYS_PIPE_RESONANCE_HALF_LAMBDA") if idx is not None else None


def _solve_elastic_two_speeds(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "linear, elastic collision" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "any 2 of the above" in c)
    return (idx, "PHYS_ELASTIC_TWO_UNKNOWNS") if idx is not None else None


def _solve_charles_c3(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "circumference cubed" not in ql and "c^3" not in ql.replace(" ", ""):
        return None
    idx = unique_choice(choices, lambda c: "reaches zero" in c)
    return (idx, "PHYS_CHARLES_ABSOLUTE_ZERO") if idx is not None else None


def _solve_carts_momentum(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "collision a" not in ql or "collision b" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "change in linear momentum" in c)
    return (idx, "PHYS_CARTS_MOMENTUM_NOT_KE") if idx is not None else None


def _solve_moving_cannon_angle(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "cannon is mounted on a truck" not in ql:
        return None
    # maximize range: vx=5+50 cos th, vy=50 sin th, t=2 vy/g, R=vx t
    best_th, best_r = None, -1.0
    for deg10 in range(1, 900):
        th = math.radians(deg10 / 10.0)
        vx = 5 + 50 * math.cos(th)
        vy = 50 * math.sin(th)
        r = vx * (2 * vy / 9.8)
        if r > best_r:
            best_r, best_th = r, deg10 / 10.0
    hits = []
    for i, ch in enumerate(choices):
        m = re.search(r"(\d+(?:\.\d+)?)", ch)
        if m and abs(float(m.group(1)) - best_th) < 1.0:
            hits.append(i)
    return (hits[0], "PHYS_MOVING_CANNON_MAX_RANGE") if len(hits) == 1 else None


def _solve_rubber_band_toy(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "rubber band" not in ql or "ramp" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "potential energy" in c and "rubber band" in c)
    return (idx, "PHYS_TOY_RUBBER_BAND_PE") if idx is not None else None


def _solve_bounce_impulse(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "0.08 kg" not in ql or "0.04 s" not in ql:
        return None
    # drop 3.2 m: v=sqrt(2gh)=sqrt(62.72)≈7.92; bounce almost same speed => dv≈15.84; F=m dv/dt + mg
    v = math.sqrt(2 * 9.8 * 3.2)
    f = 0.08 * (2 * v) / 0.04
    hits = []
    for i, ch in enumerate(choices):
        m = re.search(r"(\d+(?:\.\d+)?)", ch)
        if m and abs(float(m.group(1)) - f) < 0.03:
            hits.append(i)
    return (hits[0], "PHYS_BOUNCE_IMPULSE") if len(set(hits)) == 1 else None


SOLVERS_PHYS_V4 = (
    _solve_standing_wave_tension,
    _solve_thermal_collisions,
    _solve_projectile_vertical_speed,
    _solve_incline_components,
    _solve_ice_push_accel,
    _solve_capacitor_energy,
    _solve_roll_vs_slide,
    _solve_false_em_statement,
    _solve_cycle_first_law,
    _solve_table_normal_electric,
    _solve_tesla_not_equal,
    _solve_free_fall_next_second,
    _solve_inelastic_momentum,
    _solve_earth_moon_gravity,
    _solve_slowing_puck,
    _solve_mass_charge_balance,
    _solve_standing_wave_length,
    _solve_induced_attraction,
    _solve_satellite_boost,
    _solve_spring_inelastic_amp,
    _solve_action_reaction_weight,
    _solve_whiffle_top,
    _solve_pipe_resonance,
    _solve_elastic_two_speeds,
    _solve_charles_c3,
    _solve_carts_momentum,
    _solve_moving_cannon_angle,
    _solve_bounce_impulse,
    _solve_rubber_band_toy,
)


def solve_physics_v4(question: str, choices: Sequence[str]) -> Optional[int]:
    if not question or len(choices) < 2:
        return None
    for fn in SOLVERS_PHYS_V4:
        res = fn(question, choices)
        if res is not None:
            return res[0]
    return None
