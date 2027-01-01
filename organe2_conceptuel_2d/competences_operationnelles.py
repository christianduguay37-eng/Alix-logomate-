#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Niveau 2 — Boîte à Outils de Savoir-Faire Calculatoire & Générateurs Opérationnels (`competences_operationnelles.py`).

100 % ZÉRO TOKEN · 0 GPU · DÉTERMINISTE · EXACT AU SOU ET AU MILLIMÈTRE PRÈS.

Deux familles de compétences pratiques exécutables en amont (jamais d'approximation neurale) :
  A. Calculateurs exacts (Finances QC + Atelier / Maison / Électronique / Énergie / Cuisine / Route) :
     1. Taxes Québec exactes : TPS (5 %) + TVQ (9,975 %) — sens direct (HT -> TTC) et inverse (TTC -> HT).
     2. Prêt & Hypothèque : mensualité exacte, coût total des intérêts, convention canadienne semi-annuelle
        pour hypothèque vs mensuelle pour prêt ordinaire, + simulation accélération +10 %.
     3. Remboursement Carte de Crédit : mois exacts, intérêts cumulés, détection d'amortissement négatif,
        et économie réelle avec +50 $/mois.
     4. Intérêts Composés & Épargne : capital initial + cotisations mensuelles + règle de 72.
     5. Point Mort & Marge PME : marge unitaire, taux de marge, seuil de rentabilité en unités et en $.
     6. Conversions d'unités exactes (NIST/SI) : longueur, température (°C/°F/K), masse, pression, volume, puissance.
     7. Équerrage 3-4-5 & Diagonale : diagonale exacte √(a² + b²), périmètre, surface, tolérance d'équerrage.
     8. Loi d'Ohm (V/I/R/P) & Résistance de LED : calcul exact + valeur normalisée E12 + puissance dissipée.
     9. Coût Électrique Hydro-Québec (Tarif D) : kWh et coût jour / mois / an aux paliers 1 et 2.
    10. Mise à l'échelle exacte de recette (de X à Y personnes, ou facteur ×N).
    11. Distance d'arrêt routière (temps de réaction 1,5 s + freinage v²/(2μg) sur sec / mouillé / neige / glace).

  B. Générateurs de Documents Pratiques QC Prêts à Copier / Enregistrer (zéro donnée inventée) :
    12. Lettre de refus d'augmentation de loyer au Québec (TAL — avec maintien dans les lieux).
    13. Mise en demeure structurée (Québec — Petites créances / TAL).
    14. Devis / Soumission PME Québec (avec calcul automatique TPS/TVQ si montant fourni).
    15. Compte rendu de réunion & Plan d'action.
    16. Fiche Pré-Mortem & Matrice de risques projet.
"""

from __future__ import annotations

import datetime
import math
import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple


def _norm_calc(raw: str) -> str:
    """Normalise accents + casse tout en préservant chiffres, virgules décimales, signes et symboles."""
    s = unicodedata.normalize("NFD", (raw or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


# ==============================================================================
# UTILITAIRES EXACTS
# ==============================================================================

TPS_QC = Decimal("0.05")
TVQ_QC = Decimal("0.09975")
MULT_TAXES_QC = Decimal("1") + TPS_QC + TVQ_QC  # 1.14975

# Repères Hydro-Québec Tarif D domestique (tarifs 2024-2025, taxes en sus)
HYDRO_QC_PALIER1 = 0.06704  # $/kWh (premiers 40 kWh/jour)
HYDRO_QC_PALIER2 = 0.10342  # $/kWh (au-delà de 40 kWh/jour)

_E12_BASE = (1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2)


def _money(val: Decimal | float) -> str:
    d = Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    s = f"{d:,.2f}".replace(",", " ").replace(".", ",")
    return f"{s} $"


def _num_fr(val: float, dec: int = 2) -> str:
    if abs(val - round(val)) < 1e-9 and dec <= 2:
        return f"{int(round(val)):,}".replace(",", " ")
    s = f"{val:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s.rstrip("0").rstrip(",") if "," in s else s


def _to_float(s: str) -> float:
    t = s.strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
    return float(t)


def _next_e12(r_ohms: float) -> float:
    if r_ohms <= 0:
        return 1.0
    exp = math.floor(math.log10(r_ohms))
    for e in (exp, exp + 1):
        scale = 10.0**e
        for base in _E12_BASE:
            cand = round(base * scale, 4)
            if cand >= r_ohms - 1e-9:
                return cand
    return round(10.0 ** (exp + 1), 4)


@dataclass
class ResultatCompetence:
    competence: str
    categorie: str          # CALCUL_FINANCE | CALCUL_TECHNIQUE | DOCUMENT_PRATIQUE
    synthese: str
    faits_prouves: List[str] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)
    est_document: bool = False
    nom_fichier_suggere: str = ""


# Garde stricte : ne jamais déclencher un outil opérationnel sur un mythe déclaratif M- ou une pure définition
_MYTH_OR_DEF_RE = re.compile(
    r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|est-ce\s+(?:vrai|que)|vrai\s+ou\s+faux|"
    r"au\s+quebec,\s+refuser|si\s+un\s+placement\s+perd|payer\s+seulement\s+le\s+paiement\s+minimum|"
    r"changer\s+de\s+palier|un\s+train\s+de\s+marchandises|quelle?\s+est\s+la\s+difference)\b",
    re.I,
)


# ==============================================================================
# A. CALCULATEURS FINANCES & GESTION QUÉBEC
# ==============================================================================

def _calc_taxes_qc(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("tps", "tvq", "taxes qc", "taxe qc", "taxes quebec", "avec taxes", "avant taxes", "taxes incluses", "hors taxes")):
        return None
    if re.search(r"\b(devis|soumission|modele|redige|genere)\b", qa):
        return None
    m = re.search(r"(-?\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?|piasses?)", raw, re.I)
    if not m:
        m = re.search(r"(-?\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", raw)
    if not m:
        return None
    montant = Decimal(str(_to_float(m.group(1))))
    if montant <= 0:
        return None

    asks_direct_ttc = bool(
        re.search(
            r"\b(?:combien.{0,35}avec\s+(?:tps|tvq|taxes)|ajouter\s+les\s+taxes|calculer?\s+(?:les\s+)?taxes\s+sur|"
            r"avec\s+(?:tps\s+et\s+tvq|les\s+taxes)|total\s+(?:avec\s+taxes|ttc)|prix\s+ttc)\b",
            qa,
        )
    )
    inverse = (not asks_direct_ttc) and any(
        k in qa for k in ("avant taxes", "hors taxes", "taxes incluses", "extraire les taxes", "enlever les taxes", "sans les taxes", "retrouver le montant")
    )
    if inverse:
        ht = (montant / MULT_TAXES_QC).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tps = (ht * TPS_QC).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tvq = (montant - ht - tps).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tot_taxes = tps + tvq
        synth = (
            f"Calcul inversé taxes Québec (TTC -> HT) sur {_money(montant)} :\n"
            f"  - Montant avant taxes (HT) : {_money(ht)}\n"
            f"  - TPS (5 %) : {_money(tps)}\n"
            f"  - TVQ (9,975 %) : {_money(tvq)}\n"
            f"  - Total des taxes (14,975 %) : {_money(tot_taxes)}\n"
            f"  - Vérification TTC : {_money(ht + tps + tvq)}"
        )
        return ResultatCompetence(
            "taxes_qc_inverse",
            "CALCUL_FINANCE",
            synth,
            [f"HT = {_money(ht)}", f"TPS = {_money(tps)}", f"TVQ = {_money(tvq)}", f"TTC = {_money(montant)}"],
            {"ht": float(ht), "tps": float(tps), "tvq": float(tvq), "ttc": float(montant)},
        )

    tps = (montant * TPS_QC).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    tvq = (montant * TVQ_QC).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    tot_taxes = tps + tvq
    ttc = montant + tot_taxes
    synth = (
        f"Calcul exact taxes Québec sur {_money(montant)} :\n"
        f"  - Sous-total (HT) : {_money(montant)}\n"
        f"  - TPS (5 %) : {_money(tps)}\n"
        f"  - TVQ (9,975 %) : {_money(tvq)}\n"
        f"  - Total des taxes (14,975 %) : {_money(tot_taxes)}\n"
        f"  - Total avec taxes (TTC) : {_money(ttc)}"
    )
    return ResultatCompetence(
        "taxes_qc",
        "CALCUL_FINANCE",
        synth,
        [f"HT = {_money(montant)}", f"TPS = {_money(tps)}", f"TVQ = {_money(tvq)}", f"TTC = {_money(ttc)}"],
        {"ht": float(montant), "tps": float(tps), "tvq": float(tvq), "ttc": float(ttc)},
    )


def _calc_carte_credit(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("carte de credit", "solde carte", "visa", "mastercard")):
        return None
    m_solde = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
    m_taux = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
    m_pmt = re.search(r"(?:paie|payer|paiement|versement|mensualite|par\s+mois)[^\d]{0,20}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)?", raw, re.I)
    if not m_pmt:
        # Chercher un 2e montant en $ (ex. "4000 $ à 19,99 % avec 150 $/mois")
        all_dollars = re.findall(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
        if len(all_dollars) >= 2:
            pmt_val = _to_float(all_dollars[1])
        else:
            return None
    else:
        pmt_val = _to_float(m_pmt.group(1))
    if not (m_solde and m_taux):
        return None

    solde = _to_float(m_solde.group(1))
    taux = _to_float(m_taux.group(1))
    if solde <= 0 or taux < 0 or pmt_val <= 0:
        return None

    r_m = (taux / 100.0) / 12.0
    interet_m1 = solde * r_m
    if pmt_val <= interet_m1 + 0.01:
        synth = (
            f"Alerte amortissement négatif — Carte de crédit ({_money(solde)} à {_num_fr(taux)} %) :\n"
            f"  - Intérêts du premier mois seuls : {_money(interet_m1)}\n"
            f"  - Votre paiement de {_money(pmt_val)}/mois ne couvre même pas les intérêts : la dette ne sera jamais remboursée.\n"
            f"  - Paiement minimal pour commencer à réduire le capital : au moins {_money(interet_m1 + 25)}/mois."
        )
        return ResultatCompetence(
            "carte_credit_alerte",
            "CALCUL_FINANCE",
            synth,
            [f"Intérêts mois 1 = {_money(interet_m1)}", "Amortissement négatif"],
            {"solde": solde, "taux": taux, "paiement": pmt_val, "amortissement_negatif": True},
        )

    def _simuler(b: float, pmt: float) -> Tuple[int, float]:
        mois = 0
        tot_int = 0.0
        bal = b
        while bal > 0.005 and mois < 600:
            inter = bal * r_m
            tot_int += inter
            bal = bal + inter - pmt
            mois += 1
            if bal < 0:
                bal = 0.0
        return mois, tot_int

    m_base, int_base = _simuler(solde, pmt_val)
    m_plus, int_plus = _simuler(solde, pmt_val + 50.0)
    eco = max(0.0, int_base - int_plus)
    synth = (
        f"Simulation remboursement carte de crédit ({_money(solde)} à {_num_fr(taux)} % avec {_money(pmt_val)}/mois) :\n"
        f"  - Durée exacte : {m_base} mois ({m_base // 12} an(s) et {m_base % 12} mois)\n"
        f"  - Total des intérêts payés : {_money(int_base)}\n"
        f"  - Coût total déboursé : {_money(solde + int_base)}\n"
        f"  - Levier +50 $/mois ({_money(pmt_val + 50)}/mois) : réglé en {m_plus} mois -> tu sauves {_money(eco)} d'intérêts et {m_base - m_plus} mois."
    )
    return ResultatCompetence(
        "carte_credit",
        "CALCUL_FINANCE",
        synth,
        [f"Durée = {m_base} mois", f"Intérêts = {_money(int_base)}", f"Économie +50$/mois = {_money(eco)}"],
        {"mois": m_base, "interets": round(int_base, 2), "mois_plus50": m_plus, "economie_plus50": round(eco, 2)},
    )


def _calc_pret_hypotheque(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("pret", "hypotheque", "mensualite", "financement", "emprunt", "amortissement")):
        return None
    if any(k in qa for k in ("carte de credit", "visa", "mastercard", "stress-test", "stress test", "choc de taux")):
        return None

    m_cap = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
    if not m_cap:
        m_cap = re.search(r"(?:pret|prêt|hypotheque|hypothèque|emprunt|financement)\s+(?:de\s+)?(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", raw, re.I)
    m_taux = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
    m_ans = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:ans?|annees?|années?)", raw, re.I)
    m_mois = re.search(r"(\d+)\s*mois", raw, re.I)
    if not (m_cap and m_taux and (m_ans or m_mois)):
        return None

    cap = _to_float(m_cap.group(1))
    taux = _to_float(m_taux.group(1))
    n_mois = int(round(_to_float(m_ans.group(1)) * 12)) if m_ans else int(m_mois.group(1))
    if cap <= 0 or taux < 0 or n_mois <= 0:
        return None

    est_hypo = "hypotheque" in qa
    if taux == 0:
        r_m = 0.0
        mensualite = cap / n_mois
    else:
        # Au Canada, les hypothèques à taux fixe sont capitalisées semestriellement par la loi
        r_m = ((1.0 + (taux / 100.0) / 2.0) ** (1.0 / 6.0) - 1.0) if est_hypo else ((taux / 100.0) / 12.0)
        mensualite = cap * (r_m * (1.0 + r_m) ** n_mois) / ((1.0 + r_m) ** n_mois - 1.0)

    total_paye = mensualite * n_mois
    total_int = total_paye - cap
    pct_int = (100.0 * total_int / cap) if cap > 0 else 0.0

    # Comparaison accélération +10 % / mois
    pmt_acc = mensualite * 1.10
    bal = cap
    m_acc = 0
    int_acc = 0.0
    while bal > 0.01 and m_acc < n_mois * 2:
        inter = bal * r_m
        int_acc += inter
        bal = max(0.0, bal + inter - pmt_acc)
        m_acc += 1
    eco_acc = max(0.0, total_int - int_acc)

    conv_txt = "capitalisation semestrielle canadienne" if est_hypo else "capitalisation mensuelle"
    label = "Hypothèque" if est_hypo else "Prêt"
    synth = (
        f"Calcul exact — {label} de {_money(cap)} à {_num_fr(taux)} % sur {n_mois} mois ({conv_txt}) :\n"
        f"  - Mensualité exacte : {_money(mensualite)} / mois\n"
        f"  - Total des intérêts : {_money(total_int)} ({_num_fr(pct_int, 1)} % du capital)\n"
        f"  - Coût total remboursé : {_money(total_paye)}\n"
        f"  - Option +10 %/mois ({_money(pmt_acc)}) : remboursé en {m_acc} mois -> économie de {_money(eco_acc)} et {n_mois - m_acc} mois."
    )
    return ResultatCompetence(
        "pret_hypotheque",
        "CALCUL_FINANCE",
        synth,
        [f"Mensualité = {_money(mensualite)}", f"Intérêts totaux = {_money(total_int)}", f"Total = {_money(total_paye)}"],
        {
            "capital": cap,
            "taux_pct": taux,
            "n_mois": n_mois,
            "convention": conv_txt,
            "mensualite": round(mensualite, 2),
            "total_interets": round(total_int, 2),
            "total_paye": round(total_paye, 2),
            "economie_plus10pct": round(eco_acc, 2),
        },
    )


def _calc_interets_composes(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("interets composes", "interet compose", "placer ", "epargne", "placement", "investir")):
        return None
    m_taux = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
    m_ans = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:ans?|annees?|années?)", raw, re.I)
    if not (m_taux and m_ans):
        return None

    taux = _to_float(m_taux.group(1))
    ans = _to_float(m_ans.group(1))
    n_mois = int(round(ans * 12))
    if ans <= 0 or taux < 0:
        return None

    m_pmt = re.search(r"(?:plus|\+|et|avec)\s+(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)?\s*(?:par\s+mois|/\s*mois)", raw, re.I)
    pmt = _to_float(m_pmt.group(1)) if m_pmt else 0.0

    # Capital initial = premier montant en $ qui n'est pas le versement mensuel
    dollars = re.findall(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
    if not dollars:
        return None
    cap = _to_float(dollars[0])
    if m_pmt and len(dollars) == 1 and ("par mois" in qa or "/mois" in qa):
        cap = 0.0

    r_m = (taux / 100.0) / 12.0
    if r_m == 0:
        fv = cap + pmt * n_mois
    else:
        fv_cap = cap * ((1.0 + r_m) ** n_mois)
        fv_pmt = pmt * (((1.0 + r_m) ** n_mois - 1.0) / r_m) if pmt > 0 else 0.0
        fv = fv_cap + fv_pmt

    verse = cap + pmt * n_mois
    gain = fv - verse
    r72 = f" (~{_num_fr(72.0 / taux, 1)} ans pour doubler selon la règle de 72)" if taux > 0 else ""

    synth = (
        f"Projection d'intérêts composés ({_money(cap)} initial"
        + (f" + {_money(pmt)}/mois" if pmt > 0 else "")
        + f", {_num_fr(taux)} %/an sur {_num_fr(ans, 1)} ans) :\n"
        f"  - Total versé de votre poche : {_money(verse)}\n"
        f"  - Intérêts composés gagnés : {_money(gain)}\n"
        f"  - Valeur finale brute : {_money(fv)}{r72}"
    )
    return ResultatCompetence(
        "interets_composes",
        "CALCUL_FINANCE",
        synth,
        [f"Versé = {_money(verse)}", f"Gains = {_money(gain)}", f"Valeur finale = {_money(fv)}"],
        {"capital_initial": cap, "cotisation_mensuelle": pmt, "taux_pct": taux, "ans": ans, "total_verse": round(verse, 2), "interets": round(gain, 2), "valeur_finale": round(fv, 2)},
    )


def _calc_point_mort(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("point mort", "seuil de rentabilite", "break-even", "breakeven")):
        return None
    m_cf = re.search(r"couts?\s+fixes?[^\d]{0,15}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", qa)
    m_pv = re.search(r"prix(?:\s+de\s+vente)?[^\d]{0,15}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", qa)
    m_cv = re.search(r"couts?\s+variables?[^\d]{0,15}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", qa)
    if not (m_cf and m_pv and m_cv):
        return None
    cf, pv, cv = _to_float(m_cf.group(1)), _to_float(m_pv.group(1)), _to_float(m_cv.group(1))
    marge_u = pv - cv
    if marge_u <= 0:
        synth = (
            f"Alerte rentabilité — Point mort impossible : le prix de vente ({_money(pv)}) "
            f"ne dépasse pas le coût variable unitaire ({_money(cv)}). Chaque vente génère une perte de {_money(abs(marge_u))}."
        )
        return ResultatCompetence("point_mort_impossible", "CALCUL_FINANCE", synth, ["Marge unitaire <= 0"], {"vente_a_perte": True})

    taux_marge = 100.0 * marge_u / pv
    unites = math.ceil(cf / marge_u)
    ca = unites * pv
    unites_s = f"{unites:,}".replace(",", " ")
    synth = (
        f"Seuil de rentabilité (Point mort PME) :\n"
        f"  - Marge sur coût variable : {_money(marge_u)} / unité ({_num_fr(taux_marge, 1)} %)\n"
        f"  - Point mort en volume : {unites_s} unités\n"
        f"  - Point mort en chiffre d'affaires : {_money(ca)} (pour couvrir {_money(cf)} de coûts fixes)"
    )
    return ResultatCompetence(
        "point_mort_pme",
        "CALCUL_FINANCE",
        synth,
        [f"Marge unitaire = {_money(marge_u)}", f"Seuil = {unites} unités", f"CA seuil = {_money(ca)}"],
        {"marge_unitaire": round(marge_u, 2), "taux_marge_pct": round(taux_marge, 2), "seuil_unites": unites, "seuil_ca": round(ca, 2)},
    )


# ==============================================================================
# B. CALCULATEURS ATELIER, MAISON, ÉLECTRONIQUE, ÉNERGIE, CUISINE & ROUTE
# ==============================================================================

_UNIT_GROUPS: Dict[str, Tuple[str, float, str]] = {
    # Longueur -> base mètre
    "mm": ("len", 0.001, "mm"), "millimetre": ("len", 0.001, "mm"), "millimetres": ("len", 0.001, "mm"),
    "cm": ("len", 0.01, "cm"), "centimetre": ("len", 0.01, "cm"), "centimetres": ("len", 0.01, "cm"),
    "m": ("len", 1.0, "m"), "metre": ("len", 1.0, "m"), "metres": ("len", 1.0, "m"),
    "km": ("len", 1000.0, "km"), "kilometre": ("len", 1000.0, "km"), "kilometres": ("len", 1000.0, "km"),
    "po": ("len", 0.0254, "po"), "pouce": ("len", 0.0254, "po"), "pouces": ("len", 0.0254, "po"), "in": ("len", 0.0254, "po"), "inch": ("len", 0.0254, "po"), "inches": ("len", 0.0254, "po"),
    "pi": ("len", 0.3048, "pi"), "pied": ("len", 0.3048, "pi"), "pieds": ("len", 0.3048, "pi"), "ft": ("len", 0.3048, "pi"), "feet": ("len", 0.3048, "pi"),
    "mi": ("len", 1609.344, "mi"), "mile": ("len", 1609.344, "mi"), "miles": ("len", 1609.344, "mi"),
    # Masse -> base kg
    "mg": ("mass", 1e-6, "mg"), "g": ("mass", 0.001, "g"), "gramme": ("mass", 0.001, "g"), "grammes": ("mass", 0.001, "g"),
    "kg": ("mass", 1.0, "kg"), "kilogramme": ("mass", 1.0, "kg"), "kilogrammes": ("mass", 1.0, "kg"),
    "lb": ("mass", 0.45359237, "lb"), "lbs": ("mass", 0.45359237, "lb"), "livre": ("mass", 0.45359237, "lb"), "livres": ("mass", 0.45359237, "lb"),
    "oz": ("mass", 0.028349523125, "oz"), "once": ("mass", 0.028349523125, "oz"), "onces": ("mass", 0.028349523125, "oz"),
    # Pression -> base kPa
    "kpa": ("press", 1.0, "kPa"), "bar": ("press", 100.0, "bar"), "bars": ("press", 100.0, "bar"),
    "psi": ("press", 6.894757293168, "PSI"),
    # Volume -> base litre
    "ml": ("vol", 0.001, "mL"), "l": ("vol", 1.0, "L"), "litre": ("vol", 1.0, "L"), "litres": ("vol", 1.0, "L"),
    "tasse": ("vol", 0.25, "tasse (250 mL)"), "tasses": ("vol", 0.25, "tasses (250 mL)"), "cup": ("vol", 0.2365882365, "cup US"),
    "gal": ("vol", 3.785411784, "gal US"), "gallon": ("vol", 3.785411784, "gal US"), "gallons": ("vol", 3.785411784, "gal US"),
    # Puissance -> base watt
    "w": ("pow", 1.0, "W"), "watt": ("pow", 1.0, "W"), "watts": ("pow", 1.0, "W"),
    "kw": ("pow", 1000.0, "kW"), "kilowatt": ("pow", 1000.0, "kW"),
    "hp": ("pow", 745.6998715822702, "HP"), "cv": ("pow", 735.49875, "ch"),
    # Vitesse -> base km/h
    "km/h": ("spd", 1.0, "km/h"), "kmh": ("spd", 1.0, "km/h"),
    "m/s": ("spd", 3.6, "m/s"), "mph": ("spd", 1.609344, "mph"), "noeuds": ("spd", 1.852, "nœuds"),
}

_TEMP_ALIASES = {
    "c": "C", "degc": "C", "celsius": "C", "celcius": "C",
    "f": "F", "degf": "F", "fahrenheit": "F",
    "k": "K", "kelvin": "K",
}


def _calc_conversion_unites(raw: str, qa: str) -> Optional[ResultatCompetence]:
    # Exiger un signal explicite de conversion ou pattern "<val> <u1> en <u2>"
    q_clean = qa.replace("°", " ").replace("degres", " ").replace("degre", " ")
    m = re.search(
        r"(-?\d+(?:[.,]\d+)?)\s*([a-z/]+)\s+(?:en|vers|to|=)\s+([a-z/]+)\b",
        q_clean,
    )
    if not m:
        return None
    val = _to_float(m.group(1))
    u1, u2 = m.group(2).strip(), m.group(3).strip()

    # Températures
    if u1 in _TEMP_ALIASES and u2 in _TEMP_ALIASES:
        t1, t2 = _TEMP_ALIASES[u1], _TEMP_ALIASES[u2]
        c_val = val if t1 == "C" else ((val - 32.0) * 5.0 / 9.0 if t1 == "F" else val - 273.15)
        res = c_val if t2 == "C" else (c_val * 9.0 / 5.0 + 32.0 if t2 == "F" else c_val + 273.15)
        u1_lbl = f"°{t1}" if t1 in ("C", "F") else "K"
        u2_lbl = f"°{t2}" if t2 in ("C", "F") else "K"
        synth = f"Conversion exacte : {_num_fr(val, 2)} {u1_lbl} = {_num_fr(res, 2)} {u2_lbl}."
        return ResultatCompetence("conversion_temperature", "CALCUL_TECHNIQUE", synth, [synth], {"in": val, "u1": u1_lbl, "out": round(res, 4), "u2": u2_lbl})

    if u1 in _UNIT_GROUPS and u2 in _UNIT_GROUPS:
        g1, f1, l1 = _UNIT_GROUPS[u1]
        g2, f2, l2 = _UNIT_GROUPS[u2]
        if g1 != g2:
            return None
        res = val * f1 / f2
        dec = 4 if abs(res) < 1 else (2 if abs(res) < 1000 else 1)
        synth = f"Conversion exacte (SI/NIST) : {_num_fr(val, 3)} {l1} = {_num_fr(res, dec)} {l2}."
        return ResultatCompetence("conversion_unites", "CALCUL_TECHNIQUE", synth, [synth], {"in": val, "u1": l1, "out": round(res, 6), "u2": l2})

    return None


def _calc_equerrage_diagonale(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("diagonale", "equerrage", "equerre", "3-4-5", "pythagore patio")):
        return None
    m = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(mm|cm|m|po|pouces?|pi|pieds?|ft|in)?\s*(?:par|sur|x|×)\s*(\d+(?:[.,]\d+)?)\s*(mm|cm|m|po|pouces?|pi|pieds?|ft|in)?",
        qa,
    )
    if not m:
        return None
    a, b = _to_float(m.group(1)), _to_float(m.group(3))
    unit = (m.group(2) or m.group(4) or "unités").strip()
    if a <= 0 or b <= 0:
        return None
    diag = math.hypot(a, b)
    perim = 2.0 * (a + b)
    aire = a * b
    synth = (
        f"Équerrage & diagonale exacte ({_num_fr(a)} {unit} × {_num_fr(b)} {unit}) :\n"
        f"  - Diagonale exacte : {_num_fr(diag, 3)} {unit}\n"
        f"  - Contrôle terrain : mesure les deux diagonales — ton cadre est d'équerre quand elles sont identiques (écart <= 2 mm).\n"
        f"  - Périmètre : {_num_fr(perim, 2)} {unit} | Surface : {_num_fr(aire, 2)} {unit}²"
    )
    return ResultatCompetence(
        "equerrage_diagonale",
        "CALCUL_TECHNIQUE",
        synth,
        [f"Diagonale = {_num_fr(diag, 3)} {unit}", f"Surface = {_num_fr(aire, 2)} {unit}²"],
        {"a": a, "b": b, "unit": unit, "diagonale": round(diag, 4), "surface": round(aire, 4)},
    )


def _calc_ohm_et_led(raw: str, qa: str) -> Optional[ResultatCompetence]:
    # 1. Résistance pour LED
    if "led" in qa and any(k in qa for k in ("resistance", "ohm", "calcul", "brancher", "alimenter")):
        volts = [float(_to_float(x)) for x in re.findall(r"(\d+(?:[.,]\d+)?)\s*(?:v|volts?)\b", qa)]
        m_ma = re.search(r"(\d+(?:[.,]\d+)?)\s*ma\b", qa)
        m_a = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:a|amperes?)\b", qa)
        if len(volts) >= 2 and (m_ma or m_a):
            v_alim = max(volts)
            v_led = min(volts)
            i_amp = (_to_float(m_ma.group(1)) / 1000.0) if m_ma else _to_float(m_a.group(1))
            if v_alim <= v_led or i_amp <= 0:
                return None
            r_exact = (v_alim - v_led) / i_amp
            r_e12 = _next_e12(r_exact)
            i_reel_ma = 1000.0 * (v_alim - v_led) / r_e12
            p_mw = (v_alim - v_led) * (i_reel_ma / 1000.0) * 1000.0
            watt_rec = "1/4 W (0,25 W)" if p_mw <= 125.0 else ("1/2 W (0,5 W)" if p_mw <= 250.0 else "1 W ou plus")
            synth = (
                f"Calcul exact — Résistance de limitation pour LED ({_num_fr(v_led)} V, {_num_fr(i_amp*1000, 1)} mA sur {_num_fr(v_alim)} V) :\n"
                f"  - Résistance théorique R = ({_num_fr(v_alim)} - {_num_fr(v_led)}) / {_num_fr(i_amp, 4)} = {_num_fr(r_exact, 1)} Ω\n"
                f"  - Valeur normalisée E12 recommandée (au-dessus) : {_num_fr(r_e12, 1)} Ω\n"
                f"  - Courant réel résultant : {_num_fr(i_reel_ma, 1)} mA | Puissance dissipée : {_num_fr(p_mw, 1)} mW -> résistance {watt_rec}"
            )
            return ResultatCompetence(
                "resistance_led",
                "CALCUL_TECHNIQUE",
                synth,
                [f"R exacte = {_num_fr(r_exact, 1)} Ω", f"E12 = {_num_fr(r_e12, 1)} Ω", f"P = {_num_fr(p_mw, 1)} mW"],
                {"v_alim": v_alim, "v_led": v_led, "r_exact": round(r_exact, 2), "r_e12": r_e12, "p_mw": round(p_mw, 2)},
            )

    # 2. Loi d'Ohm générale (V, I, R, P)
    if not any(k in qa for k in ("loi d'ohm", "loi ohm", "calcul ohm", "en amperes", "en watts", "en ohms")):
        return None
    m_v = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:v|volts?)\b", qa)
    m_ma = re.search(r"(\d+(?:[.,]\d+)?)\s*ma\b", qa)
    m_a = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:a|amperes?)\b", qa)
    m_kr = re.search(r"(\d+(?:[.,]\d+)?)\s*k(?:ohm|ohms)\b", qa)
    m_r = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:ohms?)\b", qa) or re.search(r"(\d+(?:[.,]\d+)?)\s*Ω", raw)
    m_w = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:w|watts?)\b", qa)

    V = _to_float(m_v.group(1)) if m_v else None
    I = (_to_float(m_ma.group(1)) / 1000.0) if m_ma else (_to_float(m_a.group(1)) if m_a else None)
    R = (_to_float(m_kr.group(1)) * 1000.0) if m_kr else (_to_float(m_r.group(1)) if m_r else None)
    P = _to_float(m_w.group(1)) if m_w else None

    known = sum(x is not None for x in (V, I, R, P))
    if known < 2:
        return None
    if V is not None and I is not None and I > 0:
        R = V / I
        P = V * I
    elif V is not None and R is not None and R > 0:
        I = V / R
        P = (V * V) / R
    elif I is not None and R is not None:
        V = I * R
        P = I * I * R
    elif P is not None and V is not None and V > 0:
        I = P / V
        R = (V * V) / P if P > 0 else 0.0
    elif P is not None and I is not None and I > 0:
        V = P / I
        R = P / (I * I)
    elif P is not None and R is not None and R > 0 and P >= 0:
        V = math.sqrt(P * R)
        I = math.sqrt(P / R)
    else:
        return None

    synth = (
        f"Loi d'Ohm exacte (U = R·I, P = U·I) :\n"
        f"  - Tension (U) : {_num_fr(V, 3)} V\n"
        f"  - Courant (I) : {_num_fr(I, 4)} A ({_num_fr(I * 1000, 1)} mA)\n"
        f"  - Résistance (R) : {_num_fr(R, 3)} Ω\n"
        f"  - Puissance (P) : {_num_fr(P, 3)} W"
    )
    return ResultatCompetence(
        "loi_ohm",
        "CALCUL_TECHNIQUE",
        synth,
        [f"U = {_num_fr(V, 2)} V", f"I = {_num_fr(I, 3)} A", f"R = {_num_fr(R, 2)} Ω", f"P = {_num_fr(P, 2)} W"],
        {"V": round(V, 4), "I": round(I, 4), "R": round(R, 4), "P": round(P, 4)},
    )


def _calc_cout_hydro_qc(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("hydro", "hydro-quebec", "cout electrique", "electricite", "kwh")):
        return None
    m_kw = re.search(r"(\d+(?:[.,]\d+)?)\s*kw\b", qa)
    m_w = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:w|watts?)\b", qa)
    m_h = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:h|heures?)\s*(?:par\s+jour|/\s*jour|/j)?", qa)
    if not ((m_kw or m_w) and m_h):
        return None

    kw = _to_float(m_kw.group(1)) if m_kw else (_to_float(m_w.group(1)) / 1000.0)
    h_jour = _to_float(m_h.group(1))
    if kw <= 0 or h_jour <= 0 or h_jour > 24:
        return None

    kwh_j = kw * h_jour
    kwh_m = kwh_j * 30.0
    kwh_a = kwh_j * 365.0
    c1_m, c2_m = kwh_m * HYDRO_QC_PALIER1, kwh_m * HYDRO_QC_PALIER2
    c1_a, c2_a = kwh_a * HYDRO_QC_PALIER1, kwh_a * HYDRO_QC_PALIER2

    synth = (
        f"Coût électrique Hydro-Québec (Tarif D) — Appareil de {_num_fr(kw * 1000, 0)} W ({_num_fr(kw, 2)} kW) × {_num_fr(h_jour, 1)} h/jour :\n"
        f"  - Consommation : {_num_fr(kwh_j, 2)} kWh/jour | {_num_fr(kwh_m, 1)} kWh/mois | {_num_fr(kwh_a, 1)} kWh/an\n"
        f"  - Palier 1 ({HYDRO_QC_PALIER1:.5f} $/kWh) : {_money(c1_m)}/mois | {_money(c1_a)}/an (avant taxes)\n"
        f"  - Palier 2 ({HYDRO_QC_PALIER2:.5f} $/kWh, au-delà de 40 kWh/j) : {_money(c2_m)}/mois | {_money(c2_a)}/an (avant taxes)"
    )
    return ResultatCompetence(
        "cout_hydro_quebec",
        "CALCUL_TECHNIQUE",
        synth,
        [f"{_num_fr(kwh_m, 1)} kWh/mois", f"Palier 1 = {_money(c1_m)}/mois", f"Palier 2 = {_money(c2_m)}/mois"],
        {"kw": kw, "h_jour": h_jour, "kwh_mois": round(kwh_m, 2), "cout_p1_mois": round(c1_m, 2), "cout_p2_mois": round(c2_m, 2)},
    )


def _calc_echelle_recette(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("recette", "portions", "personnes")):
        return None
    m_ratio = re.search(r"de\s+(\d+(?:[.,]\d+)?)\s+(?:a|à)\s+(\d+(?:[.,]\d+)?)\s+(?:personnes?|portions?)", raw, re.I)
    if not m_ratio or ":" not in raw:
        return None
    n_from, n_to = _to_float(m_ratio.group(1)), _to_float(m_ratio.group(2))
    if n_from <= 0 or n_to <= 0:
        return None
    facteur = n_to / n_from
    ing_blob = raw.split(":", 1)[1].strip()
    items = [it.strip() for it in re.split(r"[,;\n]+", ing_blob) if it.strip()]
    if not items:
        return None

    scaled_lines: List[str] = []
    scaled_data: List[Dict[str, Any]] = []
    for it in items:
        mi = re.match(r"^(\d+(?:[.,]\d+)?)\s*(.*)$", it)
        if mi:
            q_orig = _to_float(mi.group(1))
            q_new = q_orig * facteur
            rest = mi.group(2).strip()
            scaled_lines.append(f"  - {_num_fr(q_new, 1)} {rest} (initial : {_num_fr(q_orig, 1)})")
            scaled_data.append({"item": rest, "orig": q_orig, "scaled": round(q_new, 2)})
        else:
            scaled_lines.append(f"  - {it}")

    synth = (
        f"Mise à l'échelle de recette — de {_num_fr(n_from, 0)} à {_num_fr(n_to, 0)} portions (facteur ×{_num_fr(facteur, 2)}) :\n"
        + "\n".join(scaled_lines)
    )
    return ResultatCompetence(
        "echelle_recette",
        "CALCUL_TECHNIQUE",
        synth,
        [f"Facteur = ×{_num_fr(facteur, 2)}", f"{len(scaled_data)} ingrédients ajustés"],
        {"de": n_from, "a": n_to, "facteur": round(facteur, 4), "ingredients": scaled_data},
    )


def _calc_distance_arret(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not any(k in qa for k in ("distance d'arret", "distance arret", "distance de freinage", "freinage a ")):
        return None
    m_v = re.search(r"(\d+(?:[.,]\d+)?)\s*km\s*/?\s*h", qa)
    if not m_v:
        return None
    v_kmh = _to_float(m_v.group(1))
    if v_kmh <= 0 or v_kmh > 300:
        return None

    v_ms = v_kmh / 3.6
    d_reac = v_ms * 1.5  # temps de réaction réaliste 1,5 s
    g = 9.81
    surfaces = [
        ("Asphalte sec (μ=0,75)", 0.75, "sec"),
        ("Route mouillée (μ=0,45)", 0.45, "mouill"),
        ("Neige tassée (μ=0,25)", 0.25, "neige"),
        ("Glace vive (μ=0,10)", 0.10, "glace"),
    ]
    lines = [
        f"Distance d'arrêt exacte à {_num_fr(v_kmh, 0)} km/h ({_num_fr(v_ms, 1)} m/s) :",
        f"  - Distance parcourue pendant le temps de réaction (1,5 s) : {_num_fr(d_reac, 1)} m",
    ]
    det: Dict[str, float] = {"v_kmh": v_kmh, "reaction_m": round(d_reac, 1)}
    for lbl, mu, key in surfaces:
        d_fr = (v_ms * v_ms) / (2.0 * mu * g)
        d_tot = d_reac + d_fr
        mark = " <-- demandé" if key in qa else ""
        lines.append(f"  - {lbl} : freinage {_num_fr(d_fr, 1)} m -> TOTAL {_num_fr(d_tot, 1)} m{mark}")
        det[f"total_{key}_m"] = round(d_tot, 1)

    return ResultatCompetence(
        "distance_arret",
        "CALCUL_TECHNIQUE",
        "\n".join(lines),
        [f"Réaction = {_num_fr(d_reac, 1)} m", f"Sec = {det['total_sec_m']} m", f"Glace = {det['total_glace_m']} m"],
        det,
    )


# ==============================================================================
# C. GÉNÉRATEURS DE DOCUMENTS PRATIQUES QC (ZÉRO DONNÉE INVENTÉE)
# ==============================================================================

_GEN_VERB_RE = re.compile(
    r"\b(redige|rediger|genere|generer|prepare|preparer|ecris|ecrire|modele\s+de|cree\s+un|creer\s+un|gabarit|lettre\s+de)\b",
    re.I,
)


def _gen_documents_qc(raw: str, qa: str) -> Optional[ResultatCompetence]:
    if not _GEN_VERB_RE.search(qa):
        return None
    today = datetime.date.today().strftime("%Y-%m-%d")

    # 0. Courriel / Message professionnel ou poli paramétré EN PRIORITÉ (avant Devis/Loyer/Compte rendu !)
    # Évite qu'un courriel mentionnant "soumission", "réunion" ou "loyer" ne déclenche un gabarit de devis ou de compte rendu.
    if re.search(r"\b(?:courriel|e-?mail|mail|message\s+(?:poli|professionnel|court|pour)|mot\s+poli)\b", qa) and not any(
        k in qa for k in ("mise en demeure", "refus de loyer", "augmentation de loyer", "hausse de loyer")
    ):
        tutoiement = bool(re.search(r"\b(?:tutoie|amical|informel|ami|proche)\b", qa))
        m_dest = re.search(
            r"\b(?:[àa]|pour)\s+([A-ZÀ-Ý][a-zà-ÿ]{2,})\b",
            raw,
        )
        dest_raw = m_dest.group(1) if m_dest else ""
        if dest_raw and norm_ascii(dest_raw) not in {"client", "cliente", "patron", "directeur", "directrice", "collegue", "fournisseur", "professeur", "lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"}:
            salut = f"Bonjour {dest_raw},"
        else:
            salut = "Bonjour [Nom],"
        formule_fin = "Merci beaucoup,\n[Ton nom]" if tutoiement else "Cordialement,\n[Votre nom]"

        m_evt = re.search(
            r"\b(r[eé]union|rencontre|rendez-vous|appel|entretien|pr[eé]sentation|d[eé]monstration|formation|atelier|d[eé]jeuner|souper|d[iî]ner)\b",
            raw,
            re.I,
        )
        evt = m_evt.group(1).lower() if m_evt else "notre rencontre"
        art_evt = "notre " + evt if not evt.startswith("notre ") else evt

        # A. Report / déplacement de date ou d'heure
        if re.search(r"\b(?:reporter|decaler|deplacer|remettre|repousser|changer\s+(?:la\s+date|l'heure))\b", qa):
            m_de_a = re.search(
                r"\bde\s+([a-zà-ÿ0-9' -]{2,32}?)\s+[àa]\s+([a-zà-ÿ0-9' -]{2,35}?)(?:[.!?,;]|$)",
                raw,
                re.I,
            )
            m_vers = re.search(
                r"\b(?:[àa]|pour|vers)\s+((?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|demain|la\s+semaine\s+prochaine|\d{1,2}\s+[a-zà-ÿ]+)(?:\s+(?:matin|midi|apr[eè]s-midi|soir|[àa]\s*\d{1,2}\s*h(?:\d{2})?))?)",
                raw,
                re.I,
            )
            orig_d = m_de_a.group(1).strip() if m_de_a else ""
            new_d = (m_de_a.group(2).strip() if m_de_a else (m_vers.group(1).strip() if m_vers else "[nouvelle date / heure]"))
            ref_orig = f" prévue {orig_d}" if orig_d else ""
            if tutoiement:
                corps = (
                    f"Objet : Report de {art_evt}\n\n"
                    f"{salut}\n\n"
                    f"Est-ce qu'il serait possible de reporter {art_evt}{ref_orig} à {new_d} ? "
                    f"Dis-moi si ce nouveau créneau te convient ou propose-moi un autre moment.\n\n"
                    f"{formule_fin}"
                )
            else:
                corps = (
                    f"Objet : Demande de report — {evt.capitalize()}{ref_orig}\n\n"
                    f"{salut}\n\n"
                    f"Serait-il possible de reporter {art_evt}{ref_orig} à {new_d} ? "
                    f"Je m'excuse pour ce changement et m'adapterai volontiers à l'heure qui vous conviendra le mieux. "
                    f"Merci de me confirmer si ce nouveau créneau vous convient.\n\n"
                    f"{formule_fin}"
                )
            return ResultatCompetence(
                "document_courriel_poli",
                "DOCUMENT_PRATIQUE",
                corps,
                [f"Objet : report {evt}", f"De : {orig_d or 'date initiale'} -> {new_d}", "Ton poli et concis"],
                {"type": "courriel_report", "objet": evt, "origine": orig_d, "cible": new_d},
                est_document=True,
                nom_fichier_suggere=f"courriel_report_{today}.txt",
            )

        # B. Annulation polie
        if re.search(r"\b(?:annuler|decommander|ne\s+pourrai\s+pas\s+assister)\b", qa):
            corps = (
                f"Objet : Annulation — {evt.capitalize()}\n\n"
                f"{salut}\n\n"
                f"Je suis malheureusement dans l'obligation d'annuler {art_evt}. "
                f"Je m'excuse sincèrement pour ce contretemps et reste disponible pour fixer une nouvelle date si vous le souhaitez.\n\n"
                f"{formule_fin}"
            )
            return ResultatCompetence(
                "document_courriel_poli",
                "DOCUMENT_PRATIQUE",
                corps,
                [f"Annulation polie : {evt}"],
                {"type": "courriel_annulation", "objet": evt},
                est_document=True,
                nom_fichier_suggere=f"courriel_annulation_{today}.txt",
            )

        # C. Remerciement (avec intégration dynamique d'un contexte "après ..." et d'une confirmation "et confirmer que ...")
        if re.search(r"\b(?:remercier|remerciement|merci)\b", qa):
            m_conf = re.search(r"\b(?:et\s+)?confirmer\s+qu[e']\s*(.+?)(?:[.!?]|$)", raw, re.I)
            suite_conf = ""
            if m_conf:
                cl_c = m_conf.group(1).strip()
                # Passer de la 3e personne ("on lui envoie...") à la 1re/2e personne polie ("nous vous enverrons..." / "je vous envoie...")
                cl_c = re.sub(r"^on\s+lui\s+envoie\b", "nous vous enverrons", cl_c, flags=re.I)
                cl_c = re.sub(r"^on\s+leur\s+envoie\b", "nous vous enverrons", cl_c, flags=re.I)
                cl_c = re.sub(r"^je\s+lui\s+envoie\b", "je vous enverrai", cl_c, flags=re.I)
                cl_c = re.sub(r"\blui\b", "vous", cl_c, flags=re.I)
                suite_conf = f" Comme convenu, je vous confirme que {cl_c}."
            ref_rencontre = f" pour {art_evt}" if m_evt else " pour votre temps et votre collaboration"
            obj_m = f"Objet : Merci pour {art_evt} — suivi" if suite_conf else "Objet : Remerciements"
            corps = (
                f"{obj_m}\n\n"
                f"{salut}\n\n"
                f"Je tiens à vous remercier sincèrement{ref_rencontre}.{suite_conf} "
                f"N'hésitez pas à me revenir si vous avez des questions d'ici là.\n\n"
                f"{formule_fin}"
            )
            return ResultatCompetence(
                "document_courriel_poli",
                "DOCUMENT_PRATIQUE",
                corps,
                ["Courriel de remerciement poli", suite_conf.strip() or "Formule courte prête à envoyer"],
                {"type": "courriel_remerciement", "confirmation": suite_conf.strip()},
                est_document=True,
                nom_fichier_suggere=f"courriel_merci_{today}.txt",
            )

        # D. Relance / suivi ou courriel professionnel générique
        m_pour = re.search(r"\bpour\s+(.+?)(?:[.!?]|$)", raw, re.I)
        sujet_libre = m_pour.group(1).strip() if m_pour else "faire le point"
        corps = (
            f"Objet : Suivi — {sujet_libre[:60].capitalize()}\n\n"
            f"{salut}\n\n"
            f"Je vous écris pour {sujet_libre}. "
            f"Pourriez-vous me faire signe lorsque vous aurez un moment afin que nous puissions confirmer la suite ?\n\n"
            f"{formule_fin}"
        )
        return ResultatCompetence(
            "document_courriel_poli",
            "DOCUMENT_PRATIQUE",
            corps,
            [f"Courriel poli : {sujet_libre[:50]}"],
            {"type": "courriel_suivi", "sujet": sujet_libre},
            est_document=True,
            nom_fichier_suggere=f"courriel_{today}.txt",
        )

    # 1. Lettre de refus d'augmentation de loyer (TAL Québec)
    if any(k in qa for k in ("hausse de loyer", "augmentation de loyer", "refus de loyer", "lettre tal", "loyer")):
        m_pct = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
        m_amt = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
        ref_hausse = (
            f"l'augmentation proposée de {m_pct.group(1)} %" if m_pct
            else (f"le loyer proposé de {m_amt.group(1)} $" if m_amt else "la modification proposée dans votre avis")
        )
        doc = (
            f"OBJET : Réponse à l'avis de modification de bail — Refus de l'augmentation et maintien dans les lieux\n"
            f"Date : {today}\n\n"
            f"De : [VOTRE PRÉNOM ET NOM], locataire\n"
            f"Logement : [ADRESSE COMPLÈTE ET APP.]\n"
            f"À : [NOM DU LOCATEUR / PROPRIÉTAIRE]\n\n"
            f"Madame, Monsieur,\n\n"
            f"J'accuse réception de votre avis d'augmentation de loyer reçu le [DATE DE RÉCEPTION].\n\n"
            f"Conformément à l'article 1945 du Code civil du Québec, je vous informe par la présente que :\n"
            f"  1. Je REFUSE {ref_hausse} ;\n"
            f"  2. Je RENOUVELLE mon bail et je reste dans le logement.\n\n"
            f"Je demeure ouvert(e) à discuter d'un ajustement raisonnable basé sur la grille de calcul du Tribunal administratif du logement (TAL) si vous souhaitez me transmettre les chiffres pertinents.\n\n"
            f"Veuillez agréer mes salutations distinguées.\n\n"
            f"Signature : ________________________   Date : {today}\n\n"
            f"[RAPPEL OPÉRATIONNEL : Envoie cette réponse dans le mois suivant la réception de l'avis, AVEC PREUVE DE RÉCEPTION — courrier recommandé, remise en main propre signée/datée, ou courriel avec accusé clair. Ne quitte pas ton logement.]"
        )
        return ResultatCompetence(
            "document_refus_loyer_tal",
            "DOCUMENT_PRATIQUE",
            doc,
            ["Article 1945 C.c.Q.", "Refus avec maintien dans les lieux", "Preuve de réception obligatoire"],
            {"type": "lettre_refus_loyer_tal"},
            est_document=True,
            nom_fichier_suggere=f"refus_loyer_tal_{today}.txt",
        )

    # 2. Mise en demeure structurée (Québec)
    if "mise en demeure" in qa:
        m_amt = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
        montant_s = _money(_to_float(m_amt.group(1))) if m_amt else "[MONTANT EXACT EN $]"
        doc = (
            f"SOUS TOUTES RÉSERVES — MISE EN DEMEURE\n"
            f"Date : {today}\n"
            f"Mode d'envoi : [Courrier recommandé / Huissier / Courriel avec preuve]\n\n"
            f"De : [VOTRE NOM COMPLET], [VOTRE ADRESSE]\n"
            f"À : [NOM DE LA PERSONNE OU ENTREPRISE], [ADRESSE]\n\n"
            f"OBJET : Mise en demeure — [RÉSUMÉ PRÉCIS DU LITIGE]\n\n"
            f"Madame, Monsieur,\n\n"
            f"1. FAITS :\n"
            f"   Le [DATE], [DÉCRIRE LES FAITS OBJECTIFS ET VÉRIFIABLES, SANS INSULTE NI SUPPOSITION : contrat, facture #..., défaut constaté].\n\n"
            f"2. DEMANDE PRÉCISE :\n"
            f"   Par la présente, je vous mets formellement en demeure de [CORRIGER LE DÉFAUT / REMBOURSER LA SOMME DE {montant_s}] dans un délai ferme de dix (10) jours ouvrables suivant la réception de la présente.\n\n"
            f"3. À DÉFAUT :\n"
            f"   Sans exécution complète ni entente écrite dans ce délai, j'entreprendrai sans autre avis ni délai les recours prévus par la loi (notamment devant la Division des petites créances de la Cour du Québec ou le tribunal compétent), avec réclamation des frais judiciaires et intérêts légaux.\n\n"
            f"Veuillez agir en conséquence.\n\n"
            f"Signature : ________________________   [VOTRE NOM COMPLET]\n\n"
            f"[RAPPEL OPÉRATIONNEL : Garde une copie datée, tes preuves (factures, photos, courriels) et la preuve d'envoi/réception.]"
        )
        return ResultatCompetence(
            "document_mise_en_demeure_qc",
            "DOCUMENT_PRATIQUE",
            doc,
            ["Mention SOUS TOUTES RÉSERVES", "Délai ferme 10 jours ouvrables", "Preuve d'envoi obligatoire"],
            {"type": "mise_en_demeure_qc"},
            est_document=True,
            nom_fichier_suggere=f"mise_en_demeure_{today}.txt",
        )

    # 3. Devis / Soumission PME Québec (avec taxes exactes si sous-total fourni)
    if any(k in qa for k in ("devis", "soumission")):
        m_amt = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
        if m_amt:
            ht = Decimal(str(_to_float(m_amt.group(1))))
            tps = (ht * TPS_QC).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            tvq = (ht * TVQ_QC).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            ttc = ht + tps + tvq
            bloc_prix = (
                f"  Sous-total HT    : {_money(ht)}\n"
                f"  TPS (5 %)        : {_money(tps)}\n"
                f"  TVQ (9,975 %)    : {_money(tvq)}\n"
                f"  TOTAL TTC        : {_money(ttc)}"
            )
        else:
            bloc_prix = (
                "  Sous-total HT    : [MONTANT HT]\n"
                "  TPS (5 %)        : [HT × 0,05]\n"
                "  TVQ (9,975 %)    : [HT × 0,09975]\n"
                "  TOTAL TTC        : [TOTAL]"
            )
        doc = (
            f"SOUMISSION / DEVIS PROFESSIONNEL — #{today.replace('-', '')}-01\n"
            f"Date : {today} | Validité : 30 jours\n"
            f"Fournisseur : [NOM DE L'ENTREPRISE] | NEQ : [NEQ] | TPS : [NO TPS] | TVQ : [NO TVQ]\n"
            f"Client : [NOM DU CLIENT] | Projet : [TITRE DU MANDAT]\n\n"
            f"1. PORTÉE DES TRAVAUX INCLUS :\n"
            f"   - Poste 1 : [DESCRIPTION PRÉCISE + LIVRABLE] ........ [PRIX]\n"
            f"   - Poste 2 : [DESCRIPTION PRÉCISE + LIVRABLE] ........ [PRIX]\n\n"
            f"2. EXCLUSIONS EXPLICITES :\n"
            f"   - Tout travail hors portée ci-dessus fera l'objet d'un avenant écrit approuvé avant exécution.\n\n"
            f"3. SOMMAIRE FINANCIER :\n{bloc_prix}\n\n"
            f"4. CONDITIONS & ÉCHÉANCIER :\n"
            f"   - Dépôt à la signature : 30 % | Livraison / acceptation : 70 % (net 15 jours).\n"
            f"   - Début prévu : [DATE] | Livraison estimée : [DATE].\n\n"
            f"Bon pour accord (Client) : ________________________   Date : ____________"
        )
        return ResultatCompetence(
            "document_devis_pme_qc",
            "DOCUMENT_PRATIQUE",
            doc,
            ["Structure complète PME QC", "Clause d'ajouts écrits", "TPS/TVQ intégrés"],
            {"type": "devis_pme_qc"},
            est_document=True,
            nom_fichier_suggere=f"devis_pme_{today}.txt",
        )

    # 4. Compte rendu de réunion & Plan d'action (jamais déclenché sur une demande de courriel/report/annulation)
    if any(k in qa for k in ("compte rendu", "plan d'action", "plan action", "proces-verbal")) or (
        "reunion" in qa and not re.search(r"\b(?:courriel|e-?mail|mail|message|reporter|decaler|annuler|inviter)\b", qa)
    ):
        doc = (
            f"COMPTE RENDU & PLAN D'ACTION — {today}\n"
            f"Sujet : [OBJET DE LA RÉUNION] | Participants : [NOMS]\n\n"
            f"1. DÉCISIONS ACTÉES (fermes) :\n"
            f"   - [DÉCISION 1 — pourquoi et impact]\n"
            f"   - [DÉCISION 2]\n\n"
            f"2. PLAN D'ACTION (1 responsable unique par ligne) :\n"
            f"   | # | Action concrète | Responsable | Échéance | Critère de « fait » |\n"
            f"   | 1 | [VERBE D'ACTION + LIVRABLE] | [NOM] | [DATE] | [PREUVE VÉRIFIABLE] |\n"
            f"   | 2 | [VERBE D'ACTION + LIVRABLE] | [NOM] | [DATE] | [PREUVE VÉRIFIABLE] |\n\n"
            f"3. BLOCAGES & POINTS EN SUSPENS :\n"
            f"   - [RISQUE / DÉPENDANCE] -> Qui débloque : [NOM] avant le [DATE].\n\n"
            f"Prochain point de suivi : [DATE ET HEURE]"
        )
        return ResultatCompetence(
            "document_plan_action",
            "DOCUMENT_PRATIQUE",
            doc,
            ["Décisions fermes", "1 responsable unique par action", "Critère de fait vérifiable"],
            {"type": "compte_rendu_plan_action"},
            est_document=True,
            nom_fichier_suggere=f"plan_action_{today}.txt",
        )

    # 5. Pré-mortem de projet
    if any(k in qa for k in ("pre-mortem", "premortem", "matrice de risques", "analyse de risques")):
        doc = (
            f"FICHE PRÉ-MORTEM & CONTRÔLE DES RISQUES — {today}\n"
            f"Projet : [NOM DU PROJET] | Horizon : [6 MOIS / DATE CIBLE]\n\n"
            f"HYPOTHÈSE DE TRAVAIL : « Nous sommes dans 6 mois et le projet a échoué. Pourquoi ? »\n\n"
            f"1. TOP 4 CAUSES D'ÉCHEC LES PLUS PROBABLES :\n"
            f"   - Cause 1 (Technique / Terrain) : [EX. DÉPENDANCE UNIQUE / PERFORMANCE]\n"
            f"   - Cause 2 (Budget / Temps)      : [EX. DÉRIVE DE PORTÉE SANS AVENANT]\n"
            f"   - Cause 3 (Humain / Adoption)   : [EX. TROP COMPLEXE POUR L'UTILISATEUR]\n"
            f"   - Cause 4 (Externe / Sécurité)  : [EX. PANNE / FOURNISSEUR / CONFORMITÉ]\n\n"
            f"2. SIGNAUX D'ALERTE PRÉCOCES (mesurables dès le mois 1) :\n"
            f"   - [SIGNAL MESURABLE 1] -> Action corrective immédiate : [PLAN B]\n"
            f"   - [SIGNAL MESURABLE 2] -> Action corrective immédiate : [PLAN B]\n\n"
            f"3. CRITÈRE D'ARRÊT OU DE PIVOT (pour éviter le piège des coûts irrécupérables) :\n"
            f"   - Si [CONDITION OBJECTIVE] n'est pas atteinte au [DATE], on coupe ou on pivote vers [ALTERNATIVE]."
        )
        return ResultatCompetence(
            "document_premortem",
            "DOCUMENT_PRATIQUE",
            doc,
            ["Scénario d'échec anticipé", "Signaux précoces mesurables", "Critère d'arrêt objectif"],
            {"type": "fiche_premortem"},
            est_document=True,
            nom_fichier_suggere=f"premortem_{today}.txt",
        )

    return None


# ==============================================================================
# POINT D'ENTRÉE UNIFIÉ NIVEAU 2
# ==============================================================================

def executer_competence_operationnelle(question: str) -> Optional[ResultatCompetence]:
    """Détecte et exécute exactement une compétence calculatoire ou génératrice 0-token."""
    raw = (question or "").strip()
    if len(raw) < 6:
        return None
    qa = _norm_calc(raw)

    # Garde absolue : ne jamais intercepter les mythes M- ni les définitions conceptuelles pures
    if _MYTH_OR_DEF_RE.search(qa):
        return None

    for fn in (
        _gen_documents_qc,
        _calc_taxes_qc,
        _calc_carte_credit,
        _calc_pret_hypotheque,
        _calc_interets_composes,
        _calc_point_mort,
        _calc_ohm_et_led,
        _calc_cout_hydro_qc,
        _calc_echelle_recette,
        _calc_distance_arret,
        _calc_equerrage_diagonale,
        _calc_conversion_unites,
    ):
        res = fn(raw, qa)
        if res is not None:
            return res
    return None
