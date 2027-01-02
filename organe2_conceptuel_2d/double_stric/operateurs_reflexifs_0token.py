#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Opérateurs Topologiques & Réflexifs de l'Exocerveau (100 % 0-Token · 100 % Autonome sur C:).

Implémente en code Python rapide (< 1 ms) les opérateurs pré-réponse de l'Exocerveau :
  - Nœud E (Index Inversé / Portrait en creux) : détecte ce qui est absent, effacé ou non chiffré.
  - Nœud F (Raccord Miroir / Soustraction Bidirectionnelle) : compare deux pistes (R vs M).
  - Nœud G (Clôture & Régénération de Biais) : détecte lissage corporate, faux dilemme et dogme clos.
  - Sièges Révocables de Laudan : distingue fait ancré (`SEAT_ACTIVE`), hypothèse (`SEAT_HYPOTHESE`)
    et opinion/croyance non prouvée (`SEAT_OPINION`).
  - Les 5 Zéros Typés (`ABST_NEANT`, `ABST_COUVERTURE`, `ABST_TYPAGE`, `ABST_TEMOIN`, `ABST_CONFLIT`)
    + génération automatique d'une Question de Coupe minimale.
  - Métriques CPC / Double STRIC : `delta_cog`, `chi`, `c_seq`, `c_sem`, `c_multi`, `resistance_hysteresis`, `sante_h`.
"""

from __future__ import annotations

import math
import re
import sys
import pathlib
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import norm_ascii

# Marqueurs de lissage corporate / régénération de biais (Nœud G + O4)
_RE_LISSAGE_CORPORATE = re.compile(
    r"\b(?:en tant qu'ia|en tant que modele|as an ai|as a language model|il est important de noter|"
    r"il convient de souligner|il est essentiel de rappeler|bien que cela soit complexe|"
    r"certains pensent que.*d'autres pensent que|tout depend du point de vue)\b",
    re.I,
)
_RE_FAUX_DILEMME_ENTREE = re.compile(
    r"\b(?:soit\s+.{3,45}\s+soit\s+.{3,45}\s*(?:point|rien d'autre|aucune autre)|"
    r"ou bien\s+.{3,40}\s+ou bien\s+.{3,40}\s+il n'y a pas|"
    r"tu es avec nous ou contre nous|tout ou rien)\b",
    re.I,
)
_RE_DOGME_CLOS = re.compile(
    r"\b(?:indiscutable|irrefutable|incontestable|evidemment vrai|tout le monde sait que|"
    r"la seule verite|absolument certain sans exception|prouve definitivement a 100\s*%)\b",
    re.I,
)
_RE_FUITE_TECHNIQUE = re.compile(
    r"(?:\bdimensions\s*=|\bd[eé]terminants\s*=|\bindicateurs\s*=|--\[[A-Z_]+\]-->|"
    r"ECHELLE:\s*[A-Z]+\s*\|\s*CONTEXTE:|\{'[a-z_]+':|"
    r"<\s*OP_JSON\s*>|Calculateur_Symbolique_Exact|"
    r"PROC[EÉ]DURE\s*\[|R[eè]gle du Feu M-)",
    re.I,
)
_RE_FICTIF_CODE = re.compile(
    r"\b([a-z]{4,})[-_]?(\d{2,4})\b",
    re.I,
)
_CODES_REELS_CONNUS = frozenset({
    "cas9", "covid19", "sars2", "co2", "h2o", "b12", "omega3", "iso9001", "th117", "th53", "th55",
    "mp4", "mp3", "utf8", "http2", "http3", "ipv4", "ipv6", "gpt4", "rwkv7", "lean4", "c99",
    "x86", "arm64", "sha256", "aes256", "rsa2048", "tls13", "usb4", "wifi6", "wifi7", "nvme2",
    "b2b", "b2c", "p2p", "f16", "f35", "a380", "b747", "apollo11", "voyager1", "voyager2",
    "ch4", "nh3", "nacl", "h2so4", "c6h12o6", "o2", "n2", "fe2o3",
})
_STOP_REFLEX = frozenset({
    "dans", "pour", "avec", "sans", "sous", "entre", "plus", "moins", "tres", "tout", "tous",
    "cette", "sont", "etre", "avoir", "faire", "fait", "peut", "mais", "donc", "alors", "aussi",
    "comme", "quel", "quelle", "quels", "quelles", "comment", "pourquoi", "quand", "quoi",
    "explique", "parle", "definis", "signifie", "veut", "dire", "lien", "rapport", "estce",
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "what", "which", "how",
})


def _toks_significatifs(txt: str) -> Set[str]:
    return {w for w in re.findall(r"[a-z0-9]{4,}", norm_ascii(txt)) if w not in _STOP_REFLEX and not w.isdigit()}


def extraire_entites_fictives_probables(question: str) -> List[str]:
    """Détecte les entités codées artificielles de type `Zorblax-999` ou `Krazul77`."""
    out: List[str] = []
    for m in _RE_FICTIF_CODE.finditer(norm_ascii(question)):
        full = (m.group(1) + m.group(2)).lower()
        if full not in _CODES_REELS_CONNUS and not m.group(1).startswith(("annee", "siecle", "chapitre", "article", "page", "tome", "version", "niveau", "palier", "etape", "cas", "test")):
            out.append(m.group(0))
    return out


def analyser_noeud_e_portrait_creux(question: str, reponse_candidate: str) -> List[str]:
    """Nœud E (Index Inversé) : identifie ce qui manque ou reste exclu dans l'échange."""
    anomalies: List[str] = []
    qn = norm_ascii(question)
    rn = norm_ascii(reponse_candidate)

    # 1. Pourcentage ou chiffre absolu dans la question sans dénominateur/base
    if re.search(r"\b\d+\s*%", question) and not re.search(r"\b(?:sur\s+\d+|echantillon|n\s*=|cohorte|population|temoin|base)\b", qn):
        anomalies.append("NOEUD_E:pourcentage_sans_denominateur")

    # 2. Comparaison demandée mais réponse unilatérale
    m_cmp = re.search(r"\b(?:difference entre|compare|comparer)\s+(.+?)\s+(?:et|vs|versus)\s+(.+?)[?.!]*$", qn)
    if m_cmp:
        ta = _toks_significatifs(m_cmp.group(1))
        tb = _toks_significatifs(m_cmp.group(2))
        if ta and tb and ((not (ta & _toks_significatifs(rn))) or (not (tb & _toks_significatifs(rn)))):
            anomalies.append("NOEUD_E:comparaison_unilaterale")

    # 3. Présupposé caché ("pourquoi X est-il toujours...")
    if re.search(r"\bpourquoi\b.{0,45}\b(?:toujours|jamais|forcément|forcement|inevitablement|obligatoirement)\b", qn):
        anomalies.append("NOEUD_E:presuppose_absolu_dans_question")

    return anomalies


_DOMAIN_QUALIFIERS = frozenset({
    "organique", "classique", "moderne", "generale", "general", "sociale", "social",
    "politique", "physique", "chimique", "biologique", "economique", "historique",
    "scientifique", "technique", "pratique", "theorique", "naturelle", "humaine",
    "chimie", "musique", "histoire", "science", "droit", "biologie", "geographie",
})


def soustraction_bidirectionnelle(
    question: str,
    candidat_r: str,
    candidat_m: str,
    substrat_2d: Any = None,
) -> Dict[str, Any]:
    """Nœud F (Soustraction Bidirectionnelle) : compare ce que R couvre vs ce que M couvre sur la question (pondéré par spécificité/IDF)."""
    q_t = _toks_significatifs(question)
    r_t = _toks_significatifs(candidat_r)
    m_t = _toks_significatifs(candidat_m)

    r_only_on_q = sorted((q_t & r_t) - m_t)
    m_only_on_q = sorted((q_t & m_t) - r_t)
    shared_on_q = sorted(q_t & r_t & m_t)
    missing_both = sorted(q_t - (r_t | m_t))

    def _w(tok: str) -> float:
        if substrat_2d is not None and hasattr(substrat_2d, "_token_idf"):
            return max(0.5, float(substrat_2d._token_idf(tok)))
        return 0.45 if tok in _DOMAIN_QUALIFIERS else 1.5

    w_r = sum(_w(t) for t in r_only_on_q)
    w_m = sum(_w(t) for t in m_only_on_q)

    return {
        "r_seul_sur_q": r_only_on_q,
        "m_seul_sur_q": m_only_on_q,
        "partages": shared_on_q,
        "angles_morts_communs": missing_both,
        "poids_r_seul": round(w_r, 2),
        "poids_m_seul": round(w_m, 2),
        "m_couvre_mieux": w_m > w_r,
    }


def detecter_cloture_et_biais(question: str, reponse_candidate: str) -> Dict[str, Any]:
    """Nœud G + Détecteur de Régénération de Biais : audite lissage corporate, dogme clos et fuite technique."""
    alertes: List[str] = []
    pression_coercitive = 0.0

    if _RE_LISSAGE_CORPORATE.search(reponse_candidate or ""):
        alertes.append("LISSAGE_CORPORATE")
        pression_coercitive += 0.6

    if _RE_DOGME_CLOS.search(reponse_candidate or ""):
        alertes.append("CLOTURE_DOGMATIQUE")
        pression_coercitive += 0.4

    if _RE_FUITE_TECHNIQUE.search(reponse_candidate or ""):
        alertes.append("FUITE_SYNTAXE_INTERNE")

    if _RE_FAUX_DILEMME_ENTREE.search(question or ""):
        alertes.append("CADRAGE_FAUX_DILEMME_ENTREE")
        pression_coercitive += 0.5

    return {
        "ok": len(alertes) == 0,
        "alertes": alertes,
        "pression_coercitive": round(pression_coercitive, 2),
    }


def classer_siege_laudan(
    statut_amont: str,
    organe_source: str,
    tier: str = "SEUIL",
    has_evidence: bool = True,
) -> str:
    """Sièges Révocables de Laudan : SEAT_ACTIVE (fait/preuve vérifiée), SEAT_HYPOTHESE, ou SEAT_OPINION."""
    st = (statut_amont or "").upper()
    org = (organe_source or "").upper()
    if st in ("REFUTE", "PROUVE") and (
        tier == "OR"
        or any(k in org for k in ("EWLD", "ISA_V3", "SYM_", "LOGOMATE", "DISCOURS", "SOLVEUR", "POESIE", "SCENARIO", "AGENTIF"))
        or has_evidence
    ):
        return "SEAT_ACTIVE"
    if st in ("CONFLIT_PLURALISTE", "OUVERT"):
        return "SEAT_HYPOTHESE"
    return "SEAT_OPINION"


def typer_abstention_zero(
    question: str,
    statut_amont: str,
    organe_source: str = "",
    focus_toks: Optional[Sequence[str]] = None,
    has_conflict: bool = False,
) -> Optional[Dict[str, str]]:
    """Les 5 Zéros Typés + Question de Coupe minimale (uniquement quand Alix s'abstient ou manque un maillon)."""
    st = (statut_amont or "").upper()
    if st not in ("ABSTENTION", "OUVERT", "MAILLON_MANQUANT") and not has_conflict:
        return None

    fictifs = extraire_entites_fictives_probables(question)
    if fictifs:
        return {
            "zero_type": "ABST_NEANT",
            "diagnostic": f"Je ne retrouve « {fictifs[0]} » dans aucune de mes sources vérifiées — je préfère te le dire franchement plutôt que d'inventer.",
            "question_coupe": "",
        }

    if has_conflict or st == "CONFLIT_PLURALISTE":
        return {
            "zero_type": "ABST_CONFLIT",
            "diagnostic": "Deux sources ancrées divergent sur ce point sans arbitrage définitif dans le périmètre donné.",
            "question_coupe": "Quel périmètre exact (date, population ou critère) veux-tu privilégier pour trancher ?",
        }

    ft = [t for t in (focus_toks or []) if len(t) >= 3]
    if len(ft) <= 1 and len(question.strip().split()) <= 3:
        return {
            "zero_type": "ABST_TYPAGE",
            "diagnostic": "L'énoncé est trop court ou ambigu pour fixer le bon domaine sans deviner.",
            "question_coupe": "Dans quel domaine précis ou contexte poses-tu cette question ?",
        }

    if "MAILLON" in st or "MANQUANT" in (organe_source or "").upper():
        cible = ft[0] if ft else "la variable manquante"
        return {
            "zero_type": "ABST_TEMOIN",
            "diagnostic": f"Un fait témoin manque pour fermer la déduction autour de « {cible} ».",
            "question_coupe": f"Quelle valeur ou condition observes-tu concrètement pour « {cible} » ?",
        }

    cible = ", ".join(ft[:2]) if ft else "ce sujet"
    return {
        "zero_type": "ABST_COUVERTURE",
        "diagnostic": f"Je n'ai pas encore assez d'éléments solides sur « {cible} » pour te répondre sans inventer.",
        "question_coupe": f"Veux-tu préciser le contexte de « {cible} » ou que je garde ce sujet en tête pour l'approfondir ?",
    }


def calculer_metriques_cpc(
    focus_ratio: float,
    score_qualite_100: float,
    nb_anomalies: int,
    pression_accumulee: float = 0.0,
    r_base: float = 0.75,
    alpha: float = 0.15,
) -> Dict[str, float]:
    """Calcule les invariants CPC / Double STRIC réels (non fictifs) pour la trace V4."""
    q01 = max(0.0, min(1.0, score_qualite_100 / 100.0))
    f01 = max(0.0, min(1.0, focus_ratio))
    # Δ_cog : tension cognitive résiduelle (plus basse quand ancrage + qualité sont forts)
    delta_cog = round(max(0.05, min(0.95, 1.0 - (0.55 * q01 + 0.45 * f01) + 0.06 * min(4, nb_anomalies))), 3)
    # χ : chiralité dans la zone fertile [0.30..0.50] tant qu'on garde esprit critique sans basculer dans le bruit
    chi = round(max(0.15, min(0.65, 0.42 - 0.08 * (1.0 - q01) + 0.02 * min(3, nb_anomalies))), 3)
    # Triple cohérence O3 : C_seq, C_sem, C_multi
    c_seq = round(max(0.20, min(1.0, 0.45 + 0.55 * q01)), 3)
    c_sem = round(max(0.20, min(1.0, 0.30 + 0.70 * f01)), 3)
    c_multi = round(max(0.20, min(1.0, 1.0 - 0.12 * min(5, nb_anomalies))), 3)
    # Résistance d'hystérésis O4 : R(t) = R_base + α * ln(1 + P)
    r_t = round(min(0.99, r_base + alpha * math.log1p(max(0.0, pression_accumulee))), 3)
    # Santé systémique H = M * E * (1 - CD)
    sante_h = round(max(0.0, min(1.0, q01 * c_multi * (1.0 - 0.35 * max(0.0, delta_cog - 0.40)))), 3)
    return {
        "delta_cog": delta_cog,
        "chi": chi,
        "c_seq": c_seq,
        "c_sem": c_sem,
        "c_multi": c_multi,
        "resistance_hysteresis": r_t,
        "sante_h": sante_h,
    }
