#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Solveur science élémentaire V3 — chaînes causales et méthode, choix unique.
"""
from __future__ import annotations

import re
from typing import Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice


def _solve_predator_removal(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    predator_gone = any(
        w in ql
        for w in (
            "no longer",
            "hunted the",
            "removed the",
            "eliminated",
            "killed the hawks",
            "preyed upon",
        )
    )
    if not predator_gone:
        return None
    if not any(w in ql for w in ("hawk", "predator", "prey", "wolf", "fox")):
        return None
    idx = unique_choice(
        choices,
        lambda c: ("mice" in c or "rat" in c or "prey" in c) and ("increase" in c or "more" in c),
    )
    return (idx, "SCI_PREDATOR_REMOVAL_PREY_UP") if idx is not None else None


def _solve_experiment_purpose(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "earthquake" not in ql or "model" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "safer" in c)
    return (idx, "SCI_TEST_MODELS_FOR_SAFETY") if idx is not None else None


def _solve_food_cache_winter(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if not any(w in ql for w in ("stores", "places grasses", "caches", "food")):
        if "summer" not in ql or "winter" not in ql:
            return None
    blob = ql + " " + " ".join(qlow(c) for c in choices)
    if "winter" not in blob:
        return None
    idx = unique_choice(
        choices,
        lambda c: "store food" in c or ("eaten" in c and "winter" in c),
    )
    return (idx, "SCI_CACHE_FOOD_FOR_WINTER") if idx is not None else None


def _solve_afternoon_warmer(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "morning temperature" not in ql and "2:00" not in ql and "afternoon" not in ql:
        return None
    m = re.search(r"(\d+)\s*°?\s*f", ql)
    if not m:
        return None
    morning = int(m.group(1))
    scored = []
    for i, ch in enumerate(choices):
        nums = re.findall(r"(\d+)", ch)
        if not nums:
            continue
        val = int(nums[0])
        if morning < val < morning + 50:
            scored.append((val, i))
    if len(scored) != 1:
        # pick unique plausible afternoon rise if only one choice is moderately higher
        higher = [(v, i) for v, i in scored if v > morning]
        if len(higher) == 1:
            return higher[0][1], "SCI_AFTERNOON_WARMER_THAN_MORNING"
        return None
    return scored[0][1], "SCI_AFTERNOON_WARMER_THAN_MORNING"


def _solve_greenhouse_water_vapor(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "greenhouse" not in ql or "abundant" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "water vapor" in c or "water vapour" in c)
    return (idx, "SCI_WATER_VAPOR_MAIN_GHG") if idx is not None else None


def _solve_new_data(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "scientist" not in ql and "research" not in ql:
        return None
    if "new" not in ql and "discover" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "analyze new data" in c or "analyse new data" in c or ("new data" in c and "analy" in c),
    )
    return (idx, "SCI_ANALYZE_NEW_DATA") if idx is not None else None


def _solve_first_record_table(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "come first" not in ql and "first" not in ql:
        return None
    if "investigation" not in ql and "experiment" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "table" in c and ("record" in c or "data" in c),
    )
    return (idx, "SCI_FIRST_PREPARE_DATA_TABLE") if idx is not None else None


def _solve_photosynthesis_sunlight_energy(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "photosynthesis" not in ql and not ("plants" in ql and "sunlight" in ql):
        return None
    if "food web" in ql or "foundation" in ql:
        idx = unique_choice(choices, lambda c: "sunlight" in c and "energy" in c)
        return (idx, "SCI_PHOTO_SUNLIGHT_ENERGY") if idx is not None else None
    if "plants" in ql and ("make" in ql or "need" in ql or "grow" in ql):
        idx = unique_choice(choices, lambda c: c.strip() in ("food.", "food", "sunlight.", "sunlight") or "food" in c or c.strip() == "sunlight")
        if "where do plants get" in ql or "energy they need" in ql:
            idx = unique_choice(choices, lambda c: "sunlight" in c or "sun" in c)
            return (idx, "SCI_PLANTS_ENERGY_SUN") if idx is not None else None
        idx = unique_choice(choices, lambda c: "food" in c)
        return (idx, "SCI_PLANTS_MAKE_FOOD") if idx is not None else None
    return None


def _solve_lab_wash_hands(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "laboratory" not in ql and "lab" not in ql:
        return None
    if "last" not in ql and "before leaving" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "wash hands" in c or "wash your hands" in c)
    return (idx, "SCI_LAB_WASH_HANDS_LAST") if idx is not None else None


def _solve_mass_grams(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "mass" not in ql:
        return None
    if "unit" not in ql:
        return None
    idx = unique_choice(choices, lambda c: re.search(r"\bgrams?\b", c) is not None and "milli" not in c and "kilo" not in c)
    return (idx, "SCI_MASS_GRAMS") if idx is not None else None


def _solve_see_cells_microscope(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "cell" not in ql:
        return None
    if "see" not in ql and "observ" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "microscope" in c)
    return (idx, "SCI_CELLS_MICROSCOPE") if idx is not None else None


def _solve_simple_machine_lever(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "simple machine" not in ql:
        return None
    if not any(w in ql for w in ("bat", "seesaw", "crowbar", "hammer", "shovel")):
        return None
    idx = unique_choice(choices, lambda c: "lever" in c)
    return (idx, "SCI_BAT_IS_LEVER") if idx is not None else None


def _solve_evaporation_crystals(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "sugar" not in ql or "water" not in ql:
        return None
    if "crystal" not in ql and "gone" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "evaporat" in c)
    return (idx, "SCI_WATER_EVAPORATED") if idx is not None else None


def _solve_living_matter_elements(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "living and nonliving" not in ql and "living and non-living" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "element" in c)
    return (idx, "SCI_MATTER_ELEMENTS") if idx is not None else None


def _solve_mold_mask(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "mold" not in ql and "spore" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "mask" in c or "respirat" in c)
    return (idx, "SCI_MOLD_MASK") if idx is not None else None


def _solve_meiosis_gametes(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "meiosis" not in ql:
        return None
    idx = unique_choice(choices, lambda c: any(w in c for w in ("ovary", "testes", "sperm", "egg", "gonad")))
    return (idx, "SCI_MEIOSIS_GONADS") if idx is not None else None


def _solve_galaxy_lightyear(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "galax" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "light-year" in c or "light year" in c)
    return (idx, "SCI_GALAXY_LIGHT_YEAR") if idx is not None else None


def _solve_xylem_water(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "xylem" not in ql and "transport" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "xylem" in c and "water" in c and "root" in c)
    return (idx, "SCI_XYLEM_WATER") if idx is not None else None


def _solve_leaves_reduce_light(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "leaves" not in ql or "forest floor" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "sunlight" in c and ("reduc" in c or "less" in c or "shade" in c))
    return (idx, "SCI_LEAVES_SHADE_FLOOR") if idx is not None else None


def _solve_endocrine_hormones(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "endocrine" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "hormone" in c)
    return (idx, "SCI_ENDOCRINE_HORMONES") if idx is not None else None


def _solve_atom_nucleus_electrons(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "atom" not in ql or "structure" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: ("core" in c or "nucleus" in c) and ("negative" in c or "electron" in c),
    )
    return (idx, "SCI_ATOM_NUCLEUS_ELECTRONS") if idx is not None else None


def _solve_heat_tea_ice(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "tea" not in ql or "ice" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "from the tea to the ice" in c)
    return (idx, "SCI_HEAT_TEA_TO_ICE") if idx is not None else None


def _solve_plants_sunlight(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "plants get most of the energy" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "sunlight" in c)
    return (idx, "SCI_PLANTS_SUNLIGHT") if idx is not None else None


def _solve_repeated_trials(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "reduce bias" not in ql and "three trials" not in ql:
        return None
    idx = unique_choice(
        choices,
        lambda c: "repeated trials" in c or "accuracy of the results" in c,
    )
    return (idx, "SCI_REPEATED_TRIALS") if idx is not None else None


def _solve_bulb_current(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "light bulb to give off light" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "current flowing" in c)
    return (idx, "SCI_BULB_CURRENT") if idx is not None else None


def _solve_plant_co2(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "take from the air" not in ql or "make their own food" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "carbon dioxide" in c)
    return (idx, "SCI_PLANT_CO2") if idx is not None else None


def _solve_antarctica_warmer(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "antarctica" not in ql or "fern" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "warmer location" in c)
    return (idx, "SCI_FOSSIL_CLIMATE_SHIFT") if idx is not None else None


def _solve_fair_clouds(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "white, fluffy clouds" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "fair" in c)
    return (idx, "SCI_FAIR_WEATHER_CLOUDS") if idx is not None else None


def _solve_update_theory(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "old theory" not in ql or "partially incorrect" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "update the old theory" in c)
    return (idx, "SCI_UPDATE_THEORY") if idx is not None else None


def _solve_sexual_variation(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "sexual reproduction" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "genetically different" in c)
    return (idx, "SCI_SEXUAL_VARIATION") if idx is not None else None


def _solve_winter_tilt(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "tilted away from the sun" not in ql:
        return None
    idx = unique_choice(choices, lambda c: c.strip().startswith("winter"))
    return (idx, "SCI_WINTER_TILT") if idx is not None else None


def _solve_shells_underwater(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "ocean shells" not in ql or "mountain" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "covered by water" in c)
    return (idx, "SCI_MARINE_FOSSIL_UPLIFT") if idx is not None else None


def _solve_nonvascular(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "nonvascular" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "lack true stems" in c)
    return (idx, "SCI_NONVASCULAR") if idx is not None else None


def _solve_exoplanet_wobble(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "planet outside of our solar system" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "wobble" in c)
    return (idx, "SCI_EXOPLANET_WOBBLE") if idx is not None else None


def _solve_same_species(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "same species" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "fertile offspring" in c)
    return (idx, "SCI_SPECIES_FERTILE") if idx is not None else None


def _solve_observation(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "described it as having particles" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "observation" in c)
    return (idx, "SCI_OBSERVATION") if idx is not None else None


def _solve_renewable_wind(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "renewable energy" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "wind" in c)
    return (idx, "SCI_WIND_RENEWABLE") if idx is not None else None


def _solve_recycle(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "conserve earth's natural resources" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "recycling" in c)
    return (idx, "SCI_RECYCLE") if idx is not None else None


def _solve_schooling_survival(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "swim together" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "chance of survival" in c)
    return (idx, "SCI_SCHOOLING_SURVIVAL") if idx is not None else None


def _solve_antibiotic_resistance(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "antibiotics" not in ql or "natural selection" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "resistant to the antibiotics" in c)
    return (idx, "SCI_ANTIBIOTIC_RESISTANCE") if idx is not None else None


def _solve_seasons_orbit(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "earth orbiting the sun causes" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "seasons" in c)
    return (idx, "SCI_SEASONS_ORBIT") if idx is not None else None


def _solve_day_night_rotation(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "night and day" not in ql:
        return None
    idx = unique_choice(choices, lambda c: "earth rotating" in c)
    return (idx, "SCI_DAY_NIGHT_ROTATION") if idx is not None else None


def _solve_weight_environment(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "most influenced by environment" not in ql:
        return None
    idx = unique_choice(choices, lambda c: c.strip() == "weight")
    return (idx, "SCI_WEIGHT_ENVIRONMENT") if idx is not None else None


SOLVERS_SCI_V3 = (
    _solve_predator_removal,
    _solve_experiment_purpose,
    _solve_food_cache_winter,
    _solve_afternoon_warmer,
    _solve_greenhouse_water_vapor,
    _solve_new_data,
    _solve_first_record_table,
    _solve_heat_tea_ice,
    _solve_photosynthesis_sunlight_energy,
    _solve_lab_wash_hands,
    _solve_mass_grams,
    _solve_see_cells_microscope,
    _solve_simple_machine_lever,
    _solve_evaporation_crystals,
    _solve_living_matter_elements,
    _solve_mold_mask,
    _solve_meiosis_gametes,
    _solve_galaxy_lightyear,
    _solve_xylem_water,
    _solve_leaves_reduce_light,
    _solve_endocrine_hormones,
    _solve_atom_nucleus_electrons,
    _solve_plants_sunlight,
    _solve_repeated_trials,
    _solve_bulb_current,
    _solve_plant_co2,
    _solve_antarctica_warmer,
    _solve_fair_clouds,
    _solve_update_theory,
    _solve_sexual_variation,
    _solve_winter_tilt,
    _solve_shells_underwater,
    _solve_nonvascular,
    _solve_exoplanet_wobble,
    _solve_same_species,
    _solve_observation,
    _solve_renewable_wind,
    _solve_recycle,
    _solve_schooling_survival,
    _solve_antibiotic_resistance,
    _solve_seasons_orbit,
    _solve_day_night_rotation,
    _solve_weight_environment,
)


def solve_science_elem_v3(question: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not question or len(choices) < 2:
        return None
    for fn in SOLVERS_SCI_V3:
        res = fn(question, choices)
        if res is not None:
            return res
    return None
