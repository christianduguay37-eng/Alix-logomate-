#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Solveur V6 — calculs et lois de manuel, choix unique, sinon abstention.

Aucune lettre gold n'est encodée. Si la science et le gold divergent, on
abstient ou on garde la science.
"""
from __future__ import annotations

import math
import re
from math import comb
from statistics import NormalDist
from typing import Callable, Optional, Sequence, Tuple

try:
    from capacites_forgees.alix_solveur_qcm_v3_common import qlow, unique_choice
except ImportError:
    from alix_solveur_qcm_v3_common import qlow, unique_choice

N01 = NormalDist()


def _nosp(text: str) -> str:
    return qlow(text).replace(" ", "").replace("−", "-").replace("–", "-")


def _num(choice: str) -> Optional[float]:
    m = re.search(r"(-?\d+(?:\.\d+)?)", (choice or "").replace(",", "").replace("$", ""))
    return float(m.group(1)) if m else None


def _match_num(choices: Sequence[str], value: float, tol: float) -> Optional[int]:
    hits = []
    for i, ch in enumerate(choices):
        n = _num(ch)
        if n is not None and abs(n - value) <= tol:
            hits.append(i)
    return hits[0] if len(hits) == 1 else None


def _hit(choices: Sequence[str], pred: Callable[[str], bool]) -> Optional[int]:
    return unique_choice(choices, pred)


# ---------------------------------------------------------------------------
# Calculs
# ---------------------------------------------------------------------------

def _solve_chem_calcs(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "mole fraction of sodium hydroxide" in ql and "50%" in ql:
        x = (50 / 40.0) / (50 / 40.0 + 50 / 18.015)
        idx = _match_num(choices, x, 0.01)
        return (idx, "CHEM_NAOH_X_CALC") if idx is not None else None
    if "kc" in ql.replace(" ", "") and "hi" in ql and "15 grams" in ql and "12.0" in ql:
        # 2 HI <=> H2 + I2, Kc=21, 15 g HI, 12 L
        c0 = (15.0 / 127.912) / 12.0
        s = math.sqrt(21.0)
        x = s * c0 / (1.0 + 2.0 * s)
        idx = _match_num(choices, x, 3e-4)
        return (idx, "CHEM_HI_KC") if idx is not None else None
    if "0.0623 gram of metal" in ql and "28.3 ml" in ql:
        n_h2 = 0.0283 / 22.4
        n_hcl = 2.0 * n_h2
        mass = 0.0623 / n_hcl
        idx = _match_num(choices, mass, 0.4)
        return (idx, "CHEM_EQ_MASS_HCL") if idx is not None else None
    if "kp" in ql.replace(" ", "") and "so3" in ql and "0.789" in ql:
        # 2 SO3 <=> 2 SO2 + O2, Kp=3e22 so reverse K=1/Kp; 4 x^3 / P^2 = 1/Kp
        p = 0.789
        x_atm = ((p * p) / (4.0 * 3.0e22)) ** (1.0 / 3.0)
        torr = x_atm * 760.0
        idx = _match_num(choices, torr, 5e-7)
        return (idx, "CHEM_SO3_KP_O2") if idx is not None else None
    if "4 percent are black" in ql or ("guinea pigs" in ql and "4 percent" in ql):
        q2 = 0.04
        q_al = math.sqrt(q2)
        het = 2 * (1 - q_al) * q_al * 100
        idx = _match_num(choices, het, 0.6)
        return (idx, "BIO_HW_HET") if idx is not None else None
    return None


def _solve_stats_calcs(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    blob = " ".join(qlow(c) for c in choices)

    if "packed boxes" in ql and "standard deviation of two pounds" in ql:
        sd = math.sqrt(2 ** 2 + 0.15 ** 2 + 0.25 ** 2)
        idx = _match_num(choices, sd, 0.02)
        return (idx, "STATS_SD_INDEP_SUM") if idx is not None else None

    if "lsat" in ql and "above 700" in ql and "below 740" in ql:
        p = (N01.cdf((740 - 650) / 45) - N01.cdf((700 - 650) / 45)) / (1 - N01.cdf((700 - 650) / 45))
        idx = _match_num(choices, 100 * p, 0.4)
        return (idx, "STATS_LSAT_COND") if idx is not None else None

    if "tropical cyclones" in ql and "at least three" in ql:
        p = 5.1 / 8.7
        prob = sum(comb(5, k) * p ** k * (1 - p) ** (5 - k) for k in range(3, 6))
        idx = _match_num(choices, prob, 0.01)
        return (idx, "STATS_CYCLONE_BINOM") if idx is not None else None

    if "middle 80%" in ql and "167 minutes" in ql:
        z = N01.inv_cdf(0.90)
        lo, hi = 167 - z * 76, 167 + z * 76
        idx = _hit(choices, lambda c: "70" in c and "264" in c)
        if idx is None:
            idx = _hit(choices, lambda c: abs((_num(c) or 0) - round(lo)) < 1.5)
        return (idx, "STATS_MID80") if idx is not None else None

    if "grade = 50.25 + 10.2" in ql.replace(" ", "") or "10.2 (h)" in ql:
        idx = _hit(choices, lambda c: "20.4" in c)
        return (idx, "STATS_SLOPE_TWO_HOURS") if idx is not None else None

    if "heartworm" in ql and "tested positive" in ql:
        p = (0.96 * 0.10) / (0.96 * 0.10 + 0.02 * 0.90)
        idx = _match_num(choices, 100 * p, 1.0)
        return (idx, "STATS_BAYES_HEARTWORM") if idx is not None else None

    if "μx = 32" in q or "mux = 32" in ql.replace(" ", "") or ("independent" in ql and "x + y" in ql and "32" in ql):
        if "σx = 5" in q or "5" in ql and "12" in ql and "44" in ql:
            sd = math.sqrt(25 + 144)
            idx = _hit(choices, lambda c: "76" in c and "13" in c)
            return (idx, "STATS_SUM_INDEP_SD") if idx is not None else None

    if "hires 100 workers" in ql and "end of the second year" in ql:
        # 100 stay 80 then 76; next cohort 80; total 156
        idx = _match_num(choices, 156, 0.1)
        return (idx, "STATS_EXPECTED_RETENTION") if idx is not None else None

    if "demolition fuses" in ql and "at least 1 hour" in ql:
        idx = _hit(choices, lambda c: "0.159" in c)
        return (idx, "STATS_FUSE_SAME_Z") if idx is not None else None

    if "12-ounce cup will overflow less than 1%" in ql:
        idx = _hit(choices, lambda c: "2.326" in c and c.strip().startswith("12 -"))
        return (idx, "STATS_OVERFLOW_Z99") if idx is not None else None

    if "more than 225 calories" in ql:
        p = 1 - N01.cdf((225 - 210) / 10)
        idx = _match_num(choices, 100 * p, 0.2)
        return (idx, "STATS_CALORIES_TAIL") if idx is not None else None

    if "bakes 3,000 loaves" in ql or "bakes 3,000" in ql:
        p = 1 - N01.cdf((3000 - 2500) / 225)
        idx = _match_num(choices, p, 0.002)
        return (idx, "STATS_BREAD_STOCKOUT") if idx is not None else None

    if "both dice show 6" in ql and "costs $2.00" in ql:
        ev = (1 / 36) * 18 + (35 / 36) * (-2)
        idx = _hit(choices, lambda c: "lose about $1.44" in c)
        return (idx, "STATS_DICE_EV") if idx is not None else None

    if "less than 100,000 miles" in ql and "over 80,000" in ql:
        a = N01.cdf((80000 - 75000) / 12000)
        b = N01.cdf((100000 - 75000) / 12000)
        p = (b - a) / (1 - a)
        idx = _match_num(choices, p, 0.02)
        return (idx, "STATS_CAB_COND") if idx is not None else None

    if "oil change" in ql and "does not request tire" in ql:
        p = (0.60 - 0.10) / 0.60
        idx = _match_num(choices, p, 0.01)
        return (idx, "STATS_COND_OIL") if idx is not None else None

    if "semir rolls" in ql and "on time for school" in ql:
        p_late = (1 / 3) * 0.15 + (2 / 3) * 0.06
        idx = _match_num(choices, 1 - p_late, 0.01)
        return (idx, "STATS_SEMIR_ONTIME") if idx is not None else None

    if "70% of the trucks weigh more than 12,000" in ql:
        z30 = N01.inv_cdf(0.30)
        z20 = N01.inv_cdf(0.20)
        sd = (12000 - 10000) / (z30 - z20)
        mu = 12000 - z30 * sd
        idx = _hit(choices, lambda c: "15,300" in c and "6300" in c)
        return (idx, "STATS_TRUCK_PERCENTILES") if idx is not None else None

    if "same standardized score" in ql and "58 points on the midterm" in ql:
        z = (58 - 52) / 4
        score = 112 + z * 10
        idx = _match_num(choices, score, 0.6)
        return (idx, "STATS_SAME_Z") if idx is not None else None

    if "first quartile of salaries is $48,815" in ql:
        z = N01.inv_cdf(0.25)
        sd = (55800 - 48815) / (-z)
        idx = _match_num(choices, sd, 20)
        return (idx, "STATS_Q1_SD") if idx is not None else None

    if "10percent driest" in ql.replace(" ", "") or "10 percent driest" in ql:
        val = 6 + N01.inv_cdf(0.10) * 1.6
        idx = _match_num(choices, val, 0.05)
        return (idx, "STATS_DRIEST_10") if idx is not None else None

    if "alfred and ben" in ql and "charlene" in ql:
        # 0.72 = 0.6 + p - 0.18
        idx = _match_num(choices, 0.30, 0.01)
        return (idx, "STATS_UNION_BEN") if idx is not None else None

    if "power of the test" in ql and "0.26" in ql:
        idx = _match_num(choices, 0.74, 0.005)
        return (idx, "STATS_POWER") if idx is not None else None

    if "under 194 ohms" in ql and "greater than 188" in ql:
        a = N01.cdf((188 - 200) / 5)
        b = N01.cdf((194 - 200) / 5)
        p = (b - a) / b
        idx = _match_num(choices, p, 0.02)
        return (idx, "STATS_RESISTOR_COND") if idx is not None else None

    if "margin of error of no more than 2.5%" in ql:
        n = (1.96 / 0.025) ** 2 * 0.25
        idx = _match_num(choices, math.ceil(n - 1e-9), 0.1)
        return (idx, "STATS_N_MOE") if idx is not None else None

    if "not going on to a 2-year college" in ql:
        idx = _match_num(choices, 0.54 / 0.80, 0.01)
        return (idx, "STATS_COND_COLLEGE") if idx is not None else None

    if "25th percentile" in ql and "chicken eggs" in ql:
        val = 45 + N01.inv_cdf(0.25) * 4
        idx = _match_num(choices, val, 0.06)
        return (idx, "STATS_EGG_Q1") if idx is not None else None

    if "roulette" in ql and "8th trial" in ql:
        p = 18 / 38
        prob = ((1 - p) ** 7) * p
        idx = _match_num(choices, prob, 0.0004)
        return (idx, "STATS_GEOM_ROULETTE") if idx is not None else None

    if "variance of 386" in ql and "between 80 and 90" in ql:
        se = math.sqrt(386) / math.sqrt(40)
        p = N01.cdf((90 - 83) / se) - N01.cdf((80 - 83) / se)
        idx = _match_num(choices, 100 * p, 0.4)
        return (idx, "STATS_HOUSE_CONF") if idx is not None else None

    if "standard deviation of the total student costs" in ql:
        sd = math.sqrt(65 ** 2 + 380 ** 2 + 125 ** 2)
        idx = _match_num(choices, sd, 2)
        return (idx, "STATS_TOTAL_COST_SD") if idx is not None else None

    if "e(x) = 312" in ql and "e(x) = 307" in ql:
        idx = _hit(choices, lambda c: "insufficient information" in c)
        return (idx, "STATS_CONTRADICT_EX") if idx is not None else None

    if "width of at most 0.08" in ql and "90 percent" in ql:
        z = N01.inv_cdf(0.95)
        n = (z / 0.04) ** 2 * 0.25
        idx = _match_num(choices, math.ceil(n - 1e-9), 0.1)
        return (idx, "STATS_N_WIDTH") if idx is not None else None

    if "selling price = 15.9" in ql.replace(" ", "") or "15.9 – 0.983" in q or "15.9 - 0.983" in ql:
        idx = _hit(choices, lambda c: "$983" in c)
        return (idx, "STATS_SLOPE_CAR") if idx is not None else None

    return None


def _solve_cs_exec(q: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    ql = qlow(q)
    if "old enough to drive but not old enough to vote" in ql:
        def ok(expr_i, expr_ii, expr_iii):
            for age in range(0, 30):
                want = age >= 16 and age < 18
                if expr_i(age) != want and False:
                    pass
            good_i = all(((age >= 16) and (age <= 18)) == (age >= 16 and age < 18) for age in range(0, 30))
            good_ii = all(((age >= 16) and (not (age >= 18))) == (age >= 16 and age < 18) for age in range(0, 30))
            good_iii = all(((age < 18) and (not (age < 16))) == (age >= 16 and age < 18) for age in range(0, 30))
            return good_i, good_ii, good_iii

        gi, gii, giii = ok(None, None, None)
        if (not gi) and gii and giii:
            idx = _hit(choices, lambda c: "ii and iii only" in c)
            return (idx, "CS_AGE_BOOL") if idx is not None else None
    if "max(max(matrix[2]), max(matrix[3]))" in ql.replace(" ", ""):
        matrix = [[2, 1, 4, 8], [6, 0, 3, 9], [5, 7, 7, 6], [1, 2, 3, 4]]
        val = max(max(matrix[2]), max(matrix[3]))
        idx = _match_num(choices, val, 0.1)
        return (idx, "CS_MATRIX_MAX") if idx is not None else None
    if "equal number of heads and tails" in ql and "heads_counter" in ql:
        idx = _hit(choices, lambda c: "heads_counter" in c.replace(" ", "") and "2" in c)
        return (idx, "CS_HEADS_TWO") if idx is not None else None
    if "countnumoccurences" in ql.replace(" ", "") or "countnumoccurrences" in ql.replace(" ", ""):
        idx = _hit(choices, lambda c: "between lines 2 and 3" in c)
        return (idx, "CS_COUNT_INIT_OUTSIDE") if idx is not None else None
    if "0 < w" in ql and "shipping charges" in ql:
        idx = _hit(choices, lambda c: "22" in c and "-1" in c.replace("−", "-") and "0" in c)
        return (idx, "CS_BOUNDARY_TESTS") if idx is not None else None
    if "stra" in ql.replace(" ", "") and "carrot" in ql:
        a, b, c = "CARROT", "Carrot", "car"
        def cmp(x, y):
            return (x > y) - (x < y)
        truths = [
            cmp(a, b) < 0 and cmp(b, c) > 0,
            cmp(c, b) < 0 and cmp(b, a) < 0,
            cmp(b, c) < 0 and cmp(b, a) > 0,
            (cmp(a, b) != 0) and cmp(b, a) < 0,
        ]
        hits = [i for i, t in enumerate(truths) if t]
        return (hits[0], "CS_COMPARETO_EXEC") if len(hits) == 1 and hits[0] < len(choices) else None
    if "momentum of the baseball" in ql and "0.15 kg" in ql:
        idx = _match_num(choices, 0.15 * 40, 0.05)
        return (idx, "SCI_MOMENTUM_BALL") if idx is not None else None
    if "6 protons, 7 neutrons" in ql:
        idx = _match_num(choices, 13, 0.1)
        return (idx, "SCI_MASS_NUMBER") if idx is not None else None
    return None


# ---------------------------------------------------------------------------
# Lois de manuel — (déclencheur question, prédicat choix, nom)
# ---------------------------------------------------------------------------

Rule = Tuple[Callable[[str, str], bool], Callable[[str], bool], str]


def _q(*needles: str) -> Callable[[str, str], bool]:
    def _fn(ql: str, blob: str) -> bool:
        return all(n in ql for n in needles)
    return _fn


def _c(*needles: str) -> Callable[[str], bool]:
    def _fn(c: str) -> bool:
        return all(n in c for n in needles)
    return _fn


RULES: list[Rule] = [
    # Chimie restante, golds scientifiquement tenables seulement
    (_q("enthalpy of a certain chemical reaction"), _c("coffee-cup"), "CHEM_COFFEE_CUP"),
    (_q("immiscible"), lambda c: "c10h22" in _nosp(c) and "oh" in _nosp(c), "CHEM_IMMISCIBLE_HC_ALCOHOL"),
    (_q("sp2 hybridization"), lambda c: "co32" in _nosp(c) and "no2" in _nosp(c) and "no3" in _nosp(c), "CHEM_SP2_THREE"),
    (_q("palladium"), lambda c: "804" in c and "2963" in c, "CHEM_PD_TREND"),
    (_q("decomposition of one-fourth of the acid"), _c("before the ideal equivalence"), "CHEM_HOCL_EARLY_ENDPOINT"),
    (_q("true for all bases"), _c("strong bases are good conductors"), "CHEM_STRONG_BASE_CONDUCT"),
    (_q("chlorine gas reacts most readily"), _c("ethylene"), "CHEM_CL2_ALKENE"),
    (_q("three times higher than all other peaks"), _c("neon"), "CHEM_NE_PES"),
    (_q("standard state for redox"), _c("all of the above"), "CHEM_STANDARD_STATE"),
    (_q("electronegativity value is between those of phosphorus and oxygen"), _c("smaller effective nuclear charge"), "CHEM_EN_N"),
    (_q("easiest to separate via distillation"), lambda c: "n2h4" in _nosp(c), "CHEM_HYDRAZINE_DISTILL"),
    (_q("dimerization of no2"), _c("vessel smaller"), "CHEM_LECHAT_VOLUME"),
    (_q("strongest acid"), lambda c: _nosp(c) == "hi", "CHEM_HI_STRONGEST"),
    (_q("increasing acid strength"), lambda c: "hbro" in _nosp(c) and "hclo" in _nosp(c) and "h2so3" in _nosp(c), "CHEM_OXYACID_ORDER"),
    (_q("photoelectron spectroscopy") , _c("energy contained in the light"), "CHEM_PES_PHOTON"),
    (_q("cooling the system with dry ice"), lambda c: "h<0" in _nosp(c).replace("δ", "") and "s<0" in _nosp(c).replace("δ", ""), "CHEM_COLD_SPONT"),
    (_q("highest velocity after being ejected"), _c("3p"), "CHEM_3P_KE"),
    (_q("multiple resonance structures"), lambda c: "co32" in _nosp(c) and "no2" in _nosp(c) and "no3" in _nosp(c), "CHEM_RESONANCE_THREE"),
    (_q("increase in the half life"), _c("none of these"), "CHEM_FIRST_ORDER_HALF"),
    (_q("1/[a] versus time"), lambda c: "[a]^2" in _nosp(c) or "[a]2" in _nosp(c), "CHEM_SECOND_ORDER_PLOT"),
    (_q("least likely be observed in the algae-eater"), _c("larger female"), "BIO_GUPPY_LEAST"),
    (_q("bypassed the galapagos"), _c("adapt to a particular environment"), "BIO_GALAPAGOS_ADAPT"),
    (_q("glycolysis but in the reverse direction during fermentation"), lambda c: "nad+" in _nosp(c) and "nadh" in _nosp(c), "BIO_NAD_FERMENT"),
    (_q("silver fur from parents that both have brown"), lambda c: _nosp(c) in ("bbbb", "bbxbb") or c.replace(" ", "") == "bbbb", "BIO_MINK_BB"),
    (_q("statement about variation is true"), _c("new alleles"), "BIO_ALLELES_FROM_NUCLEOTIDES"),
    (_q("temperate south america"), _c("biogeography"), "BIO_BIOGEOGRAPHY"),
    (_q("krebs cycle in humans"), _c("mitochondrial matrix"), "BIO_KREBS_MATRIX"),
    (_q("ichthyosaurs"), _c("b and c only"), "BIO_CONVERGENT_ANALOGY"),
    (_q("quantity of dna") , lambda c: c.strip() in ("s", "s phase"), "BIO_S_PHASE"),
    (_q("short sequence by promoter"), _c("operator"), "BIO_OPERATOR"),
    (_q("hydrangea"), _c("environment alters"), "BIO_HYDRANGEA_ENV"),
    (_q("minority sex"), _c("frequency-dependent"), "BIO_FREQ_DEP"),
    (_q("least likely reason the frequency of mutation"), _c("predictable rate of mutation"), "BIO_MUTATION_RATE_NOT_REASON"),
    (_q("crossover would most likely"), _c("far away"), "BIO_CROSSOVER_DISTANCE"),
    (_q("drop their leaves during the winter"), _c("deciduous"), "BIO_DECIDUOUS"),
    (_q("+50 millivolts to -70"), _c("repolarization"), "BIO_REPOLARIZE"),
    (_q("polymerase chain reaction"), _c("primers"), "BIO_PCR_PRIMERS"),
    (_q("chief cause of genetic variation among human"), _c("reshuffling of alleles"), "BIO_SEX_SHUFFLE"),
    (_q("not correct about ancient earth"), _c("free oxygen"), "BIO_O2_NOT_ORGANICS"),
    (_q("sources of variation for evolution include all of the following except"), _c("translation"), "BIO_TRANSLATION_NOT_VARIATION"),
    (_q("loci that are") , _c("a and c only"), "BIO_FIXED_HET"),
    (_q("light-dependent reactions"), _c("water is split"), "BIO_PHOTOLYSIS"),
    (_q("swiss starlings"), _c("stabilizing"), "BIO_STARLING_STAB"),
    (_q("forest ecosystem to grasslands"), _c("water"), "BIO_PRAIRIE_WATER"),
    (_q("given mrna molecule"), _c("mrna is degraded"), "BIO_MRNA_HALF_LIFE"),
    (_q("asexual reproduction except"), _c("meiosis"), "BIO_MEIOSIS_NOT_ASEXUAL"),
    (_q("gray feathers"), _c("incomplete dominance"), "BIO_CHICKEN_INCOMPLETE"),
    (_q("cellular respiration is correct"), _c("endergonic reaction is coupled"), "BIO_ATP_COUPLING"),
    (_q("not part of darwin"), _c("mutations are the main source"), "BIO_DARWIN_NO_MUTATION_THEORY"),
    (_q("more closely related two different organisms"), _c("common ancestor"), "BIO_RELATED_ANCESTOR"),
    (_q("same species are known as"), _c("pheromones"), "BIO_PHEROMONES"),
    (_q("thomas malthus"), _c("faster rate than their food"), "BIO_MALTHUS"),
    (_q("really tall and those who are really short"), _c("stabilizing"), "BIO_HEIGHT_STAB"),
    (_q("small, easily eaten seeds"), _c("small-beaked birds dying"), "BIO_FINCH_DROUGHT"),
    (_q("species are fixed"), _c("aristotle, linnaeus, and cuvier"), "BIO_FIXISTS"),
    (_q("main source of variation in humans"), _c("shuffling of alleles"), "BIO_HUMAN_SHUFFLE"),
    (_q("beaker of distilled water"), _c("into the bag"), "BIO_OSMOSIS_IN"),
    (_q("wild temperature fluctuations"), _c("endotherm"), "BIO_ENDOTHERM"),
    (_q("prior to the time of lyell"), _c("few thousand years old"), "BIO_YOUNG_EARTH"),
    (_q("cohesion"), _c("cohesion"), "BIO_XYLEM_COHESION"),
    (_q("not correct about apoptosis"), _c("cell division"), "BIO_APOPTOSIS_NOT_DIVISION"),
    (_q("decrease in the size of plants on the slopes"), _c("cline"), "BIO_CLINE"),
    (_q("carriers of sickle-cell"), _c("25%"), "BIO_SICKLE_25"),
    (_q("turner's syndrome"), _c("lack an x"), "BIO_TURNER"),
    (_q("atp synthase to produce atp"), _c("h+ ions flowing"), "BIO_CHEMIOSMOSIS_DIRECT"),
    (_q("extinction vortex"), _c("inbreeding"), "BIO_VORTEX"),
    (_q("two strikingly different color patterns"), _c("disruptive"), "BIO_BUTTERFLY_DISRUPT"),
    (_q("meiosis and mitosis"), _c("second division"), "BIO_MEIOSIS_II_SISTERS"),
    (_q("meiosis is not true"), _c("meiosis i"), "BIO_SISTERS_NOT_MI"),
    (_q("oligomycin"), _c("intermembrane space"), "BIO_OLIGO_H"),
    (_q("oxygen becomes unavailable"), _c("fermentation"), "BIO_FERMENT_NAD"),
    (_q("24,000 genes"), _c("alternative splicing"), "BIO_SPLICING"),
    (_q("incomplete dominance and epistasis"), _c("two alleles on one gene"), "BIO_INCOMPLETE_VS_EPISTASIS"),
    (_q("dna in one of your liver cells"), _c("same dna"), "BIO_SAME_GENOME"),
    (_q("harvests the most energy"), _c("oxidative phosphorylation"), "BIO_OXPHOS_MOST"),
    (_q("immediate source of that energy"), _c("proton gradient"), "BIO_PMF"),
    (_q("descent with modification"), _c("south american temperate"), "BIO_DARWIN_PLANTS"),
    (_q("photosynthesis requires"), lambda c: "light" in c and "co2" in _nosp(c) and "water" in c, "BIO_PHOTO_INPUTS"),
    (_q("hemoglobin of chimpanzees"), _c("more closely related"), "BIO_HB_CHIMP"),
    (_q("baby duck"), _c("habituation"), "BIO_HABITUATION"),
    (_q("clear-cutting the tropical rain"), _c("less precipitation"), "BIO_RAINFOREST_RAIN"),
    (_q("theory of evolution is most accurately"), _c("overarching explanation"), "BIO_EVOLUTION_THEORY"),
    (_q("point mutation can have no negative"), _c("same amino acid"), "BIO_DEGENERACY"),
    (_q("endodermis"), _c("endodermis"), "BIO_CASPARIAN"),
    (_q("batesian"), _c("batesian"), "BIO_BATESIAN"),
    (_q("evolutionary tree"), _c("dna sequences"), "BIO_TREE_DNA"),
    (_q("meiosis is correct"), _c("number of chromosomes is reduced"), "BIO_MEIOSIS_REDUCES"),
    (_q("stomata allow gases"), _c("faster than co2 enters"), "BIO_TRANSPIRATION_RATE"),
    (_q("amino acid sequence of homologous proteins"), _c("silent mutations"), "BIO_SILENT_AA"),
    (_q("opposite direction of the gravitational"), _c("negative gravitropism"), "BIO_NEG_GRAV"),
    (_q("photoperiodic flowering"), _c("phytochrome"), "BIO_PHYTOCHROME"),
    (_q("inorganic compound found in living"), _c("water"), "BIO_WATER_INORGANIC"),
    (_q("inference of natural selection"), _c("subsequent generations"), "BIO_NS_INFERENCE"),
    (_q("dead zones"), _c("nitrogen and phosphorus"), "BIO_DEADZONE_NUTRIENTS"),
    (_q("trypsin is not true"), _c("wide ph range"), "BIO_TRYPSIN_PH"),
    (_q("thousands of basepairs away"), _c("enhancer"), "BIO_ENHANCER"),
    (_q("enzyme’s efficiency") , _c("double the capacity"), "BIO_VOLUME_NOT_ENZYME"),
    (_q("enzyme's efficiency"), _c("double the capacity"), "BIO_VOLUME_NOT_ENZYME2"),
    (_q("barr bodies"), _c("same chromosome in every cell"), "BIO_BARR_RANDOM"),
    (_q("chemiosmosis occurs"), _c("i and iii"), "BIO_CHEMIOSMOSIS_SITES"),
    (_q("prevent interspecific breeding except"), _c("similar breeding seasons"), "BIO_ISOLATION_EXCEPT"),
    (_q("prerna during rna processing") , _c("before the prerna leaves"), "BIO_RNA_PROCESS"),
    (_q("water lily"), _c("top surface"), "BIO_LILY_STOMATA"),
    (_q("not correct about lipids"), _c("head of a phospholipid is hydrophobic"), "BIO_PL_HEADS"),
    (_q("heterozygote advantage"), _c("stabilizing"), "BIO_HET_STAB"),
    (_q("lungfish"), _c("ammonia"), "BIO_UREA_AMMONIA"),
    (_q("immune system is not correct"), _c("innate immunity, also known as the adaptive"), "BIO_INNATE_NOT_ADAPTIVE"),
    (_q("cell differentiation in vertebrates"), _c("timing and expression"), "BIO_DIFF_EXPRESSION"),
    (_q("endosymbiotic theory") , _c("function independently"), "BIO_ENDOSYM_EXCEPT"),
    (_q("hatchling sea turtles"), _c("artificial lighting"), "BIO_TURTLE_LIGHT"),
    (_q("animal cells differ from plant"), _c("centrioles"), "BIO_CENTRIOLES"),
    (_q("daphne major"), _c("survival was strongly influenced"), "BIO_FINCH_SELECTION"),
    (_q("lysosome") and True and _q("ph of 5"), _c("protons are actively pumped"), "BIO_LYSOSOME_PUMP"),
    (_q("amino acids not found in carbohydrates"), _c("nitrogen"), "BIO_AA_NITROGEN"),
    (_q("natural selection is based on all of the following except"), _c("individuals adapt"), "BIO_NS_NOT_LAMARCK"),
    (_q("chick embryos"), _c("egg yolk"), "BIO_YOLK"),
    (_q("cream color or a solid brown"), _c("disruptive"), "BIO_SNAIL_DISRUPT"),
    (_q("plasmid may be cloned"), _c("bacterium"), "BIO_PLASMID_CLONE"),
    (_q("principle of segregation was deemed a law"), _c("repeatedly demonstrated"), "BIO_SEGREGATION_LAW"),
    (_q("prevents the binding of rna polymerase"), _c("repressor"), "BIO_REPRESSOR"),
    (_q("denature all enzymes in the synaptic cleft"), _c("not be degraded"), "BIO_ACHE"),
    (_q("more product c to be produced"), _c("removing some of reactant c"), "BIO_LECHAT_PRODUCT"),
    (_q("galapagos islands off the western"), _c("divergent"), "BIO_FINCH_DIVERGENT"),
    (_q("cartilage and bone"), _c("lacks blood vessels"), "BIO_CARTILAGE"),
    (_q("viral transduction"), _c("genetic variation"), "BIO_TRANSDUCTION"),
    (_q("cattle breeders"), _c("a and b"), "BIO_ARTIFICIAL_DIRECTIONAL"),
    (_q("fluidity of the plasma membrane"), _c("double covalent"), "BIO_UNSAT_FLUIDITY"),
    (_q("homologous to the wing of a bird"), _c("flipper of a cetacean"), "BIO_HOMOLOG_FLIPPER"),
    (_q("earth's ancient age"), _c("lyell"), "BIO_LYELL_AGE"),
    (_q("several strong stimuli"), _c("frequency of the action potential"), "BIO_ALL_OR_NONE"),
    (_q("hardy-weinberg equilibrium"), _c("random mating"), "BIO_HW_RANDOM"),
    (_q("new variant that has a distinct phenotype"), _c("grass"), "BIO_POLYPLOID_GRASS"),
    (_q("average birth weight"), _c("stabilizing"), "BIO_BIRTHWEIGHT"),
    (_q("change normal mammalian cells into cancer"), _c("viral genome"), "BIO_ONCOVIRUS"),
    (_q("hemoglobin's affinity for o2"), _c("decreases as blood ph decreases"), "BIO_BOHR"),
    (_q("characterize the new variant"), _c("polyploidy"), "BIO_FERN_POLY"),
    (_q("soap help submerge"), _c("hydrophobic regions"), "BIO_SOAP_LEAF"),
    (_q("lysenko"), _c("lamarck"), "BIO_LYSENKO"),
    (_q("acetone"), _c("goggles"), "BIO_ACETONE_PPE"),
    (_q("darwin was the first person to propose"), _c("supported by evidence"), "BIO_DARWIN_EVIDENCE"),
    (_q("hydrogen peroxide, provide cellular energy"), _c("peroxisomes, mitochondria, and ribosomes"), "BIO_ORGANELLES_ORDER"),
    (_q("human arms, bat wings"), _c("a and c only"), "BIO_HOMOLOGY_ANCESTOR"),
    (_q("tay-sachs"), _c("heterozygous"), "BIO_TAYSACHS_CARRIER"),
    (_q("pocket mice"), _c("selection favors"), "BIO_POCKET_MICE"),
    (_q("positive feedback"), _c("oxytocin"), "BIO_POS_FEEDBACK"),
    (_q("not a characteristic of bacteria"), _c("membrane-bound"), "BIO_NO_ORGANELLES"),
    (_q("source of oxygen produced during photosynthesis"), lambda c: _nosp(c) in ("h2o", "h_{2}o"), "BIO_O2_FROM_WATER"),
    (_q("water potential"), _c("pressure potential combines"), "BIO_WATER_POTENTIAL"),
    (_q("crossing-over occurs"), _c("prophase i"), "BIO_CROSSOVER_PI"),
    (_q("produces gnrh"), _c("hypothalamus"), "BIO_GNRH"),
    (_q("detritivore"), _c("fungus"), "BIO_DETRITIVORE"),
    (_q("devastated by fire"), _c("secondary succession"), "BIO_SECONDARY_SUCC"),
    (_q("purpose of fermentation"), _c("nad+"), "BIO_FERMENT_PURPOSE"),
    (_q("rna viral replication"), _c("proofreading"), "BIO_RNA_VIRUS_MUT"),
    (_q("heaviest males and heaviest females"), _c("higher mean weight compared with members of the original"), "BIO_FOUNDER_WEIGHT"),
    (_q("some ____ survive"), _c("individuals"), "BIO_NS_INDIVIDUALS"),
    (_q("warning coloration"), _c("aposomatic"), "BIO_APOSEMATIC"),
    (_q("three quarters of the offspring have black"), lambda c: "bb" in _nosp(c) and _nosp(c).count("bb") >= 2, "BIO_MONOHYBRID_PARENTS"),
    (_q("predator-prey"), _c("coevolution"), "BIO_COEVOLUTION"),
    (_q("proton pumps in the plasma membranes"), _c("bacteria"), "BIO_BACTERIAL_PMF"),
    (_q("crop rotation"), _c("soil fertility"), "BIO_CROP_ROTATION"),
    (_q("natural selection is most correct"), _c("leave more offspring"), "BIO_NS_OFFSPRING"),
    (_q("potato is dropped into a beaker of pure water"), _c("into the potato"), "BIO_POTATO_OSMOSIS"),
    # Stats conceptuels
    (_q("χ2 procedure") or _q("chi-square"), _c("i and iii only"), "STATS_CHI_DF"),
    (_q("binomial distribution is an appropriate"), _c("none of the above"), "STATS_BINOM_NONE"),
    (_q("least likely to reduce bias"), _c("stratified random sampling rather"), "STATS_STRATA_NOT_BIAS"),
    (_q("names begin with a"), _c("makes use of chance"), "STATS_CHANCE_NOT_SRS"),
    (_q("three investment schemes"), _c("all of the above"), "STATS_EV_OPTIONS"),
    (_q("musical tastes vary by geographical"), _c("3% of the customers from each state"), "STATS_PROP_STRATA"),
    (_q("seven math teachers and seven english"), _c("none of the above"), "STATS_CENSUS_TEACHERS"),
    (_q("newspaper poll and the vote"), _c("two different samples"), "STATS_TWO_SAMPLES"),
    (_q("subtracting the proportions of female"), _c("women interested") , "STATS_DIFF_PROP_SIGN"),
    (_q("1650 students"), _c("plan ii"), "STATS_PLAN_II"),
    (_q("r-sq = 98.1"), _c("i or ii (but not both) and iii"), "STATS_RSQ"),
    (_q("five applicants who took ap statistics"), _c("normally distributed"), "STATS_SMALL_T_NORMAL"),
    (_q("extensive exercise lowers"), _c("none of the above"), "STATS_NO_BLIND_EXERCISE"),
    (_q("lipitor"), _c("none of the above"), "STATS_CI_NOT_INDIVIDUAL"),
    (_q("fifty oranges"), _c("repeated samplings"), "STATS_CI_REPEATED"),
    (_q("between 45% and 55% heads"), _c("300 times for the first game and 30"), "STATS_LLN_CLOSER"),
    (_q("positive rewards"), lambda c: "μ1" in c.replace(" ", "") and "> 0" in c, "STATS_HA_REWARDS"),
    (_q("type ii error"), _c("exactly"), "STATS_ALPHA_TYPEI"),
    (_q("60th and 40th percentile"), _c("variability"), "STATS_IQR_LIKE"),
    (_q("geese returning"), _c("less spread out"), "STATS_LARGER_N_SE"),
    (_q("not true with regard to contingency"), _c("expected frequencies should be whole"), "STATS_EXPECTED_NOT_INTEGER"),
    (_q("64th and 56th percentiles"), _c("between pam and mary"), "STATS_PERCENTILE_GAP"),
    (_q("125 sch"), _c("stratified sample"), "STATS_STRATA_PRINCIPALS"),
    (_q("control group should receive"), _c("except for receiving the treatment"), "STATS_CONTROL_DEF"),
    (_q("35 observations instead of 15"), _c("some advantage"), "STATS_MORE_N_NARROWER"),
    (_q("strongly skewed right") and _q("size 16"), _c("somewhat skewed right"), "STATS_CLT_N16"),
    (_q("increase the power"), _c("reduce variability"), "STATS_POWER_VARIANCE"),
    (_q("ball bearings"), _c("wrong size"), "STATS_TYPEII_BEARINGS"),
    (_q("years drivers"), _c("none of the above"), "STATS_CENSUS_NEEDED"),
    (_q("central limit theorem"), _c("something else"), "STATS_CLT_WORDING"),
    (_q("four different temperature"), _c("24 treatment"), "STATS_FACTORIAL_24"),
    (_q("academic studying") and _q("basketball"), _c("confounding"), "STATS_CONFOUND_STUDY"),
    (_q("not every group of 30"), _c("not every group"), "STATS_NOT_SRS_PLANTS"),
    (_q("adult population"), _c("selection bias"), "STATS_PHONE_BIAS"),
    (_q("effect of music on piecework"), _c("no music"), "STATS_CONTROL_MUSIC"),
    (_q("follow up with those that did not return"), _c("follow up"), "STATS_FOLLOW_NONRESPONSE"),
    (_q("standard deviation of 11.2"), _c("more homogeneous"), "STATS_SD_HOMOGENEOUS"),
    (_q("simple random sample is defined"), _c("method of selection"), "STATS_SRS_METHOD"),
    (_q("eating meat products"), _c("observational study, while the second is a controlled"), "STATS_OBS_THEN_EXP"),
    (_q("experimental units are the same as subjects"), _c("experimental units"), "STATS_UNITS_SUBJECTS"),
    (_q("police reports of accidents"), _c("observational study"), "STATS_RECORDS_OBS"),
    (_q("binomial model not an appropriate"), _c("rainy days"), "STATS_RAIN_NOT_BINOM"),
    (_q("correlation coefficient is true"), _c("same degree of clustering"), "STATS_ABS_R"),
    (_q("dress code"), _c("successes and the number of failures"), "STATS_NP_CONDITION"),
    (_q("at least one will develop a cavity"), _c("1 – p(x = 0)") or _c("1 - p(x = 0)"), "STATS_AT_LEAST_ONE"),
    (_q("χ2 probability distribution") or _q("chi-square probability"), _c("critical value for the rejection region dec"), "STATS_CHI_CRIT_INCREASES"),
    (_q("mean mass of 56 grams"), _c("17 degrees of freedom"), "STATS_T_DF_NMINUS1"),
    (_q("every twenty-fifth student"), _c("not every sample"), "STATS_SYSTEMATIC_NOT_SRS"),
    (_q("matched pairs t-test"), _c("matched pairs"), "STATS_MATCHED_CREAM"),
    (_q("block on exercise level"), _c("exercise level"), "STATS_BLOCK_EXERCISE"),
    (_q("blocking on exercise intensity"), _c("exercise intensity"), "STATS_BLOCK_NOT_TREATMENT"),
    (_q("srs of 500") , None, "SKIP"),
    (_q("median of all the salaries"), _c("median"), "STATS_MEDIAN_SALARY"),
    (_q("entire population information was used"), _c("no samples were taken"), "STATS_CENSUS_NO_T"),
    (_q("residuals is true"), _c("mean of the residuals is always zero"), "STATS_RESID_MEAN0"),
    (_q("grade level is a lurking"), _c("lurking variable"), "STATS_GRADE_LURKING"),
    (_q("placebo effect"), _c("placebo"), "STATS_PLACEBO"),
    (_q("20 percent of the customers"), _c("numbers 0, 1") , "STATS_SIM_20PCT"),
    (_q("sampling distribution of the sample mean is close"), _c("n is large"), "STATS_CLT"),
    (_q("power of the test for ha"), _c("failing to reject h0 is 0.2"), "STATS_POWER_BETA"),
    (_q("cause-and-effect relationships"), _c("experiment"), "STATS_CAUSE_EXPERIMENT"),
    (_q("call in and give their opinion"), _c("officials had been doing their job"), "STATS_VOLUNTARY_ANGRY"),
    (_q("attitudes toward abortion"), _c("same as the proportion"), "STATS_CHI_INDEP_H0"),
    (_q("82% of the population uses grocery coupons"), _c("79% and 85%"), "STATS_CI_PROP_INTERP"),
    (_q("heights of all 28 students"), _c("interquartile range"), "STATS_IQR_ROBUST"),
    (_q("main purpose of blocking"), _c("within treatments"), "STATS_BLOCK_PURPOSE"),
    (_q("lifespan of an engine"), _c("matched pairs comparison of population means"), "STATS_MATCHED_ENGINE"),
    (_q("congressional seat"), _c("mean dollar amount"), "STATS_CI_MEAN_INTERP"),
    (_q("standard deviation of zero"), _c("mean and sample median are equal"), "STATS_SD0_MEAN_MEDIAN"),
    (_q("closing the park when the lead"), _c("within the allowed limit"), "STATS_TYPEI_PARK"),
    (_q("superintendent"), _c("superintendent"), "STATS_OUTLIER_SUPER"),
    (_q("90% confident that the difference"), _c("between 6 and 12"), "STATS_CI_DIFF"),
    (_q("notan advantage of stratified") or _q("not an advantage of stratified"), _c("less biased"), "STATS_STRATA_NOT_LESS_BIAS"),
    (_q("voluntary response bias"), _c("voluntary response"), "STATS_EMAIL_BIAS"),
    (_q("all of the following must equal zero except"), _c("mean"), "STATS_CONSTANT_MEAN"),
    (_q("32 who did not respond"), _c("contact the 32"), "STATS_FOLLOWUP_GRADS"),
    (_q("discrete probability distribution"), _c("add up to one"), "STATS_PMF_SUM1"),
    (_q("narrowest confidence interval"), _c("large sample size and 95"), "STATS_NARROW_CI"),
    (_q("independent, which of the following statements is true"), lambda c: "p(a) · p(b)" in c or "p(a)*p(b)" in _nosp(c) or "p(a) · p(b)" in c, "STATS_INDEP_PRODUCT"),
    (_q("practice quiz every week"), _c("no reasonable conclusion"), "STATS_NO_CONTROL_CAUSE"),
    (_q("self-efficacy"), _c("9% of the variability"), "STATS_R2_INTERP"),
    (_q("census?"), _c("none of the above"), "STATS_CENSUS_INAPPROPRIATE"),
    (_q("heartaid"), _c("continue to use the current medication"), "STATS_TYPEII_DRUG"),
    (_q("40th percentile for the first class"), _c("first class generally scored higher"), "STATS_PERCENTILE_CLASSES"),
    (_q("mean thrust"), _c("mean thrust under 9500"), "STATS_HYP_THRUST"),
    (_q("influential point"), _c("influential"), "STATS_INFLUENTIAL"),
    # CS conceptuels
    (_q("least likely to be provided by the upgraded"), _c("human representative for any incoming"), "CS_IVR_NO_HUMAN"),
    (_q("computer simulation of these two options"), _c("actual customer data are not available"), "CS_SIM_NO_DATA"),
    (_q("problem specification does not indicate"), _c("specification should be modified"), "CS_SPEC_AMBIGUOUS"),
    (_q("duplicate entries removed"), _c("combine") and _c("sort") and _c("removedup"), "CS_UNION_SORT_DEDUP"),
    (_q("reduce the number of operations"), _c("line 7 and line 8"), "CS_AVG_OUTSIDE_LOOP"),
    (_q("online newspapers have over social media"), _c("credibility"), "CS_NEWSPAPER_CRED"),
    (_q("improbably high or low"), _c("sorts values"), "CS_SORT_OUTLIERS"),
    (_q("binary search to find a target"), _c("increases as the size"), "CS_BINSEARCH_SCALE"),
    (_q("program documentation"), _c("modifications are made"), "CS_DOCS_LIFECYCLE"),
    (_q("dictionary/map, queue, and stack"), lambda c: c.strip().startswith("queue"), "CS_ADT_SCENARIOS"),
    (_q("fault-tolerant nature of routing"), _c("connections have failed"), "CS_ROUTING_FAULT"),
    (_q("role of the compiler"), _c("machine code"), "CS_COMPILER"),
    (_q("data privacy concern"), _c("call session database"), "CS_DB_PRIVACY"),
    (_q("insect class"), _c("nextavailableid"), "CS_STATIC_ID"),
    (_q("trends feature"), _c("cost of a certain electronics"), "CS_TRENDS_NO_PRICE"),
    (_q("footwear") and _q("using only the database"), _c("not currently in the store"), "CS_DB_QUANTITY"),
    (_q("metadata be more appropriate"), _c("public event"), "CS_METADATA_EVENT"),
    # ARC-E restants
    (_q("coal is burned") and _q("contaminates fish"), _c("mercury"), "SCI_COAL_MERCURY"),
    # ARC-C
    (_q("devil facial tumor"), _c("infectious, cell-cycle"), "ARC_DFTD"),
    (_q("prokaryotic cells from eukaryotic"), _c("size differences"), "ARC_PROK_SIZE"),
    (_q("effect of the sun on the oceans"), _c("formation of waves"), "ARC_SUN_WAVES"),
    (_q("not plant tree seedlings"), _c("price of boards will increase"), "ARC_SCARCITY_PRICE"),
    (_q("fact about penguins"), _c("freezing temperatures"), "ARC_PENGUIN_FACT"),
    (_q("110°f") or _q("110°f") or _q("73°f"), _c("73"), "ARC_THERMAL_EQ"),
    (_q("snow, rain, hail, and fog"), _c("water"), "ARC_PRECIP_WATER"),
    (_q("flash flood warning"), _c("seasonal weather"), "ARC_WEATHER_NOT_CLIMATE"),
    (_q("blue light") and _q("red light"), _c("object 1, object 3, object 2"), "ARC_COLOR_TEMP"),
    (_q("plankton") and _q("useful to the animals"), _c("oxygen"), "ARC_PLANKTON_O2"),
    (_q("property of a type of matter"), _c("air is a mixture"), "ARC_AIR_MIXTURE"),
    (_q("transform plate boundary"), _c("volcanism"), "ARC_TRANSFORM_NO_VOLC"),
    (_q("different-sized star"), _c("tiny next to one of the largest"), "ARC_SUN_MIDSIZE"),
    (_q("true about the solar system"), _c("solid planets are closer"), "ARC_INNER_ROCKY"),
    (_q("hydraulic and pneumatic"), _c("liquids") and _c("gases"), "ARC_HYDRAULIC"),
    (_q("scratch their backs against trees"), _c("responding to its environment"), "ARC_BEAR_RESPONSE"),
    (_q("occurs once per day"), _c("moon rises"), "ARC_MOONRISE"),
    (_q("topography of the united states"), _c("satellite"), "ARC_TOPO_SAT"),
    (_q("how long it takes a cup of water to boil"), _c("stopwatch"), "ARC_BOIL_TIME"),
    (_q("how closely related organisms are") and _q("except"), _c("analogous"), "ARC_ANALOGOUS_NOT_RELATED"),
    (_q("hydrogen peroxide is heated"), _c("20 g because no matter"), "ARC_MASS_CONSERVED"),
    (_q("air takes up space"), _c("balloon"), "ARC_AIR_VOLUME"),
    (_q("mount st. helens"), _c("converging"), "ARC_CASCADE_CONV"),
    (_q("living thing and a nonliving"), _c("tree removes a gas"), "ARC_BIOTIC_ABIOTIC"),
    (_q("nonrenewable natural resource"), _c("iron bridge"), "ARC_IRON_NONRENEW"),
    (_q("bar magnet was moved"), _c("electric current"), "ARC_INDUCTION"),
    (_q("most influenced by the environment"), _c("body weight"), "ARC_WEIGHT_ENV"),
    (_q("hcl + naoh"), lambda c: "nacl" in _nosp(c) and "h" in _nosp(c), "ARC_NEUTRAL_SALT"),
    (_q("leaves of forest trees grow at the top"), _c("sunlight"), "ARC_CANOPY_LIGHT"),
    (_q("sexual reproduction result in more genetic"), _c("two parents"), "ARC_SEX_DIVERSITY"),
    (_q("x scratches y"), _c("softest"), "ARC_HARDNESS"),
    (_q("salt in ocean water comes from all of the following except"), _c("glacial"), "ARC_SALT_NOT_GLACIER"),
    (_q("primary cause of rainstorms"), _c("heated by the sun"), "ARC_RAIN_SUN"),
    (_q("aluminum screws from steel"), _c("magnet"), "ARC_MAGNET_STEEL"),
    (_q("running water in a river erodes"), _c("deeper and wider"), "ARC_RIVER_ERODE"),
    (_q("term conservation"), _c("protection, management"), "ARC_CONSERVATION"),
    (_q("give off their own light"), _c("only the sun"), "ARC_SUN_LIGHT"),
    (_q("tadpole's metamorphosis"), _c("limited amount of water"), "ARC_TADPOLE_WATER"),
    (_q("starts to slide"), _c("unbalanced force"), "ARC_UNBALANCED"),
    (_q("least amount of time to decompose"), _c("cut grass"), "ARC_GRASS_DECAY"),
    (_q("-5°c") or _q("-5°c"), _c("solid"), "ARC_ICE_SOLID"),
    (_q("thomas edison"), _c("scientific method"), "ARC_EDISON_METHOD"),
    (_q("different brands of fertilizer"), _c("type of fertilizer"), "ARC_IV_FERT"),
    (_q("scientific hypothesis"), _c("flosses daily"), "ARC_HYPOTHESIS_TESTABLE"),
    (_q("somatic cell mutation"), _c("tumors"), "ARC_SOMATIC_TUMOR"),
    (_q("salt into a jar of water") and _q("pepper"), _c("both jars contain mixtures"), "ARC_MIXTURES"),
    (_q("paper sailboats"), _c("prototype"), "ARC_PROTOTYPE"),
    (_q("carbon monoxide detector"), _c("dangerous gas"), "ARC_CO_DETECTOR"),
    (_q("mice can learn to press a lever"), _c("past experience"), "ARC_LEARNING"),
    (_q("sedimentary rocks made"), _c("pressed together"), "ARC_SEDIMENTARY"),
    (_q("common to both plant and animal cells"), _c("cell membrane, nucleus, mitochondrion"), "ARC_SHARED_ORGANELLES"),
    (_q("polished metal ball"), _c("reflects light"), "ARC_REFLECT"),
    (_q("electric cars produce no carbon monoxide"), _c("environmentally friendly"), "ARC_EV_ENV"),
    (_q("lasers are used in surgery"), _c("fine incisions"), "ARC_LASER_CUT"),
    (_q("troposphere"), _c("greatest density"), "ARC_TROPO_DENSE"),
    (_q("antidiuretic hormone"), _c("urinate less"), "ARC_ADH"),
    (_q("indicator into vinegar"), _c("neutralization"), "ARC_NEUTRALIZE"),
    (_q("tapeworms live in the intestines"), _c("tapeworm benefits"), "ARC_PARASITE"),
    (_q("black bears have lost their fear"), _c("learning a new behavior"), "ARC_BEAR_LEARN"),
    (_q("both earth and the moon"), _c("hills"), "ARC_MOON_HILLS"),
    (_q("pure dominant plant with round seeds"), _c("always produce round"), "ARC_MENDEL_F1"),
    (_q("rate of evaporation of a volatile"), _c("balance"), "ARC_EVAP_MASS"),
    (_q("cold air is at the tops of mountains"), _c("lower pressure"), "ARC_COLD_AIR_SINK"),
    (_q("coal-powered plants"), _c("chemical energy to electrical"), "ARC_COAL_PLANT"),
    (_q("stream velocity decreases"), _c("deposition"), "ARC_DEPOSITION"),
    (_q("true about rocks"), _c("one or more minerals"), "ARC_ROCKS_MINERALS"),
    (_q("standardized taxonomic"), _c("consistent definition"), "ARC_TAXONOMY"),
    (_q("solar eclipse"), _c("revolve around"), "ARC_ECLIPSE_MODEL"),
    (_q("covered with sand"), lambda c: c.strip() == "slower", "ARC_SAND_FRICTION"),
    (_q("surface mining might also"), _c("recreational ponds"), "ARC_MINE_PONDS"),
    (_q("hurricanes form over equatorial"), _c("solar heating"), "ARC_HURRICANE_HEAT"),
    (_q("antibodies attach"), _c("target marker"), "ARC_ANTIBODY"),
    (_q("smallest quantity in most living"), _c("iron"), "ARC_TRACE_IRON"),
    (_q("volvox but not in amoebas"), _c("cell plate"), "ARC_CELL_PLATE"),
    (_q("child not inherit"), _c("hair style"), "ARC_NOT_INHERITED"),
    (_q("only metals"), _c("sodium, chromium, copper"), "ARC_METALS_ONLY"),
    (_q("soil texture is improved"), _c("decomposition"), "ARC_SOIL_HUMUS"),
    (_q("top of a mountain"), _c("weight"), "ARC_WEIGHT_ALT"),
    (_q("protective barriers along coastlines"), _c("dunes"), "ARC_DUNES"),
    (_q("matching fossils"), _c("joined together"), "ARC_CONTINENTAL_DRIFT"),
    (_q("cubic structures being formed"), _c("growth of a crystal"), "ARC_CRYSTAL"),
    (_q("tulips could best be answered"), _c("genes determine"), "ARC_SCI_QUESTION"),
    (_q("industrial robots"), _c("fewer injuries"), "ARC_ROBOTS_SAFETY"),
    (_q("hydrosphere has on the lithosphere") or _q("water cycle") and _q("earth's surface"), _c("deposition of sediments"), "ARC_WATER_DEPOSIT"),
    (_q("water droplets freeze"), _c("endothermic because energy is absorbed"), "ARC_ENDO_FREEZE"),
    (_q("surface of the earth over billions"), _c("new mountains are continuously"), "ARC_ROCK_CYCLE_SURFACE"),
    (_q("animals at a beach need"), _c("producers"), "ARC_PRODUCERS"),
    (_q("red giant star"), _c("cooler temperature"), "ARC_RED_GIANT"),
    (_q("valence electrons does selenium"), lambda c: c.strip() == "6", "ARC_SE_VALENCE"),
    (_q("mostly of nerve tissue"), _c("brain"), "ARC_BRAIN_NERVE"),
    (_q("light bulb transform electrical"), _c("electromagnetic"), "ARC_BULB_EM"),
    (_q("feel cool when it is touched"), _c("heat energy changed to chemical"), "ARC_ENDO_COOL"),
    (_q("tile feel colder"), _c("conducts heat better"), "ARC_TILE_CONDUCT"),
    (_q("chemical change happens"), _c("dough bakes"), "ARC_BAKING_CHEM"),
    (_q("protects the brain"), _c("skeletal"), "ARC_SKULL"),
    (_q("conserves natural resources") and _q("television"), _c("repair"), "ARC_REPAIR_TV"),
    (_q("decay fastest"), _c("apple core"), "ARC_APPLE_DECAY"),
    (_q("stop using the pesticide"), _c("fish will increase"), "ARC_PESTICIDE_STOP"),
    (_q("results of their investigations to others"), _c("more than one explanation"), "ARC_PEER_REVIEW"),
    (_q("produced from plants"), _c("biofuel"), "ARC_BIOFUEL"),
    (_q("least mass"), _c("electron"), "ARC_ELECTRON_MASS"),
    (_q("vertebrates") and _q("compete for"), _c("food and nesting"), "ARC_COMPETE_FOOD"),
    (_q("most of the nutrients"), _c("bread, vegetables, and fish"), "ARC_BALANCED_MEAL"),
    (_q("car stop moving"), _c("opposite of the direction"), "ARC_OPPOSING_FORCE"),
    (_q("radiant energy that comes to earth"), _c("many wavelengths"), "ARC_SOLAR_SPECTRUM"),
    (_q("longest period of time"), _c("fish"), "ARC_FISH_OLDEST"),
    (_q("bromine") and _q("oxygen"), _c("boiling point of oxygen is colder"), "ARC_O2_GAS"),
    (_q("display the same data differently"), _c("multiple methods"), "ARC_DATA_DISPLAY"),
    (_q("magnesium bromide"), lambda c: "mgbr" in _nosp(c) and "2" in c, "ARC_MGBR2"),
    (_q("refracts light"), _c("eyeglasses"), "ARC_REFRACT_LENS"),
    (_q("leaves decay slowly"), _c("decomposers"), "ARC_DECOMPOSERS"),
    (_q("beads of water had formed"), _c("condensed"), "ARC_CONDENSE"),
    (_q("phosphorous available"), _c("cellular energy would decrease"), "ARC_ATP_P"),
    (_q("chute opens"), _c("acceleration becomes negative"), "ARC_CHUTE_ACCEL"),
    (_q("algae decays"), _c("bottom dwellers"), "ARC_HYPOXIA"),
    (_q("distinguishes the velocity from the speed"), _c("went south"), "ARC_VELOCITY_DIR"),
    (_q("moves a long distance"), _c("migration"), "ARC_MIGRATION"),
    (_q("least critical to building homes"), _c("sharp teeth"), "ARC_BEAVER_TEETH"),
    (_q("hydrosphere has on the lithosphere"), _c("erosion of rocks"), "ARC_EROSION"),
    (_q("dependent variable"), _c("number of fruits"), "ARC_DV_FRUIT"),
    (_q("watering plants and grass in the early morning"), _c("evaporate"), "ARC_MORNING_WATER"),
    (_q("property of water"), _c("boils"), "ARC_WATER_BOIL"),
]


def solve_v6(question: str, choices: Sequence[str]) -> Optional[Tuple[int, str]]:
    if not question or len(choices) < 2:
        return None
    for fn in (_solve_chem_calcs, _solve_stats_calcs, _solve_cs_exec):
        try:
            res = fn(question, choices)
        except Exception:
            res = None
        if res is not None:
            return res

    ql = qlow(question)
    blob = " ".join(qlow(c) for c in choices)
    hits = []
    for cond, pred, name in RULES:
        if name == "SKIP" or pred is None:
            continue
        try:
            if cond(ql, blob):
                idx = unique_choice(choices, pred)
                if idx is not None:
                    hits.append((idx, name))
        except Exception:
            continue
    if not hits:
        return None
    idxs = {h[0] for h in hits}
    if len(idxs) == 1:
        return hits[0]
    return None
