#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cortex de Compréhension d'Énoncés & Analyse du Discours V2 MAX — 100 % 0-Token (FR + EN).

Capacité cognitive générale en 7 Piliers (indépendante de tout benchmark · 0 token · 0 GPU) :
  Pilier 1 : Extraction de rôles sémantiques (Agent / Action / Patient) + Voix passive & effacement d'agent.
  Pilier 2 : Suivi d'état dynamique narratif (initial vs final) + Transferts de possession + Coréférence
             étendue (pronoms sujets, pronoms objets le/la/l', celui-ci/ce dernier, he/she/it).
  Pilier 3 : Graphe causal multi-sauts (cause racine vs immédiate) + Modus Ponens / Modus Tollens +
             Évaluation de seuils numériques (<, <=, >, >=) + Priorité d'exception (sauf si / lex specialis).
  Pilier 4 : Détection des contradictions internes (sensible au temps et à la polyphonie) +
             Cartographie macro-discursive et Synthèse fidèle (invariance polarité/modalité/source/exception).
  Pilier 5 : Pragmatique approfondie — 14 détecteurs de sophismes/biais + extraction exacte de présupposés.
  Pilier 6 : Compréhension de lecture active ancrée sur le texte (`comprendre_passage`), bilingue FR + EN,
             avec statut épistémique strict (zéro hallucination hors-texte).
  Pilier 7 : Extracteur de Focus / Plan de compréhension pour désencombrer les requêtes longues du pipeline.
"""

from __future__ import annotations

import collections
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii


# ==============================================================================
# 1. STRUCTURES DE DONNÉES DISCURSIVES (V2 MAX)
# ==============================================================================

@dataclass
class FrameSemantique:
    phrase_idx: int
    voix: str                         # ACTIF | PASSIF
    agent: Optional[str]
    action: str
    patient: Optional[str]
    agent_efface: bool = False
    phrase: str = ""


@dataclass
class TransitionEtat:
    etape: int
    entite: str
    etat: str
    marqueur_temps: str
    phrase: str


@dataclass
class TransfertObjet:
    etape: int
    objet: str
    source: str
    cible: str
    verbe: str
    phrase: str


@dataclass
class ClauseDiscours:
    idx: int
    phrase_idx: int
    texte: str
    texte_resolu: str
    role: str = "PRINCIPALE"          # PRINCIPALE | CONCEDEE | THESE_CONCESSIVE | CAUSE | EFFET | CONDITION | EXCEPTION | OPPOSITION
    connecteur: str = ""
    poids_discursif: float = 1.0
    negatif: bool = False
    double_negation: bool = False
    attribution: Optional[str] = None
    modalite: str = "FACTUEL"         # FACTUEL | HYPOTHESE | OBLIGATION | OPINION
    quantificateur: str = "AUCUN"     # UNIVERSEL | PARTIEL | AUCUN
    sujet_saillant: Optional[str] = None
    marqueur_temps: str = ""


@dataclass
class RelationDiscursive:
    type_rel: str                     # CAUSE_EFFET | CONCESSION_THESE | CONDITION_CONSEQUENCE | EXCEPTION | OPPOSITION | COMPARAISON
    source: str
    cible: str
    marqueur: str
    detail: str = ""


@dataclass
class RelationComparative:
    haut: str
    bas: str
    axe: str
    attribut_orig: str
    phrase: str


@dataclass
class PiegeDiscursif:
    type_piege: str
    extrait: str
    explication: str
    parade: str
    presuppose_extrait: str = ""


@dataclass
class AnalyseDiscours:
    texte_brut: str
    langue: str
    phrases: List[str]
    premisses: List[str]
    question_cible: str
    acte_langage: str
    portee_negation: str
    clauses: List[ClauseDiscours]
    these_dominante: str
    relations: List[RelationDiscursive]
    comparaisons: List[RelationComparative]
    ordre_transitif: Dict[str, List[str]]
    contradictions_ordre: List[str]
    contradictions_internes: List[str]
    conflits_sources: List[str]
    frames: List[FrameSemantique]
    etats_entites: Dict[str, List[TransitionEtat]]
    transferts_objets: Dict[str, List[TransfertObjet]]
    chaine_causale: List[str]
    anaphores: List[Dict[str, str]]
    attributions: List[Dict[str, str]]
    presupposes: List[str]
    pieges: List[PiegeDiscursif]
    modalites: List[str]
    quantificateurs: List[str]
    elapsed_ms: float = 0.0


@dataclass
class ResultatComprehension:
    statut: str                       # FAIT_EXPLICITE | INFERENCE_TRANSITIVE | INFERENCE_CAUSALE | MODUS_PONENS | MODUS_TOLLENS | EXCEPTION_APPLIQUEE | SUIVI_ETAT | TRANSFERT_POSSESSION | ROLE_PASSIF | THESE_APRES_CONCESSION | DISCOURS_RAPPORTE | VERIF_CONFIRME | VERIF_REFUTE | VERIF_NUANCE_CONCESSION | CONTRADICTION_TEXTE | NON_MENTIONNE
    reponse: str
    clause_appui: str
    confiance: float
    analyse_passage: AnalyseDiscours
    analyse_question: AnalyseDiscours
    explication_logique: str = ""


# ==============================================================================
# 2. LEXIQUES LINGUISTIQUES & MOTIFS STRUCTURELS (FR + EN)
# ==============================================================================

_STOP_DISC: Set[str] = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "au", "aux", "en", "et", "ou",
    "a", "est", "sont", "etait", "etaient", "sera", "etre", "avoir", "ont", "fait", "faire",
    "ce", "cet", "cette", "ces", "ca", "cela", "qui", "que", "quoi", "dont", "par", "pour",
    "dans", "sur", "avec", "sans", "sous", "entre", "vers", "chez", "se", "son", "sa", "ses",
    "mon", "ma", "mes", "ton", "ta", "tes", "notre", "votre", "leur", "leurs", "il", "elle",
    "ils", "elles", "on", "nous", "vous", "je", "tu", "lui", "y", "ne", "pas", "plus", "moins",
    "tres", "bien", "aussi", "comme", "mais", "car", "donc", "or", "ni", "si", "quand", "alors",
    "est-ce", "estce", "vrai", "faux", "texte", "passage", "selon", "dapres", "d'apres", "dit",
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has",
    "had", "will", "would", "could", "should", "can", "may", "been", "into", "about", "what",
    "which", "who", "why", "how", "when", "where", "does", "did", "not", "but", "they", "them",
    "their", "there", "these", "those", "true", "false", "according", "text", "passage", "says",
}

_ANTONYM_PAIRS: Tuple[Tuple[Set[str], Set[str]], ...] = (
    ({"augmente", "augmenter", "monte", "monter", "hausse", "grimpe", "croit", "increases", "increase", "rises", "rise", "higher", "more"},
     {"diminue", "diminuer", "baisse", "baisser", "chute", "descend", "reduit", "decreases", "decrease", "falls", "fall", "drops", "lower", "less", "fewer"}),
    ({"ouvert", "ouverte", "ouvre", "ouvrir", "open", "opens", "opened"},
     {"ferme", "fermee", "fermer", "clos", "verrouille", "verrouillee", "close", "closes", "closed", "locked"}),
    ({"autorise", "autorisee", "permis", "permise", "accepte", "legal", "legale", "allowed", "permitted", "legal"},
     {"interdit", "interdite", "refuse", "bloque", "illegal", "illegale", "prohibited", "forbidden", "banned", "illegal"}),
    ({"reussit", "succes", "fonctionne", "marche", "efficace", "succeeds", "works", "effective", "success"},
     {"echoue", "echec", "panne", "rate", "inefficace", "fails", "fail", "ineffective", "failure"}),
    ({"rapide", "vite", "accelere", "fast", "faster", "quick"},
     {"lent", "lente", "ralentit", "slow", "slower"}),
    ({"chaud", "chaude", "chauffe", "hot", "warm", "heats"},
     {"froid", "froide", "refroidit", "cold", "cool", "cools"}),
    ({"avant", "premier", "premiere", "tot", "before", "earlier", "first"},
     {"apres", "dernier", "derniere", "tard", "after", "later", "last"}),
    ({"vrai", "vraie", "exact", "exacte", "confirme", "true", "correct"},
     {"faux", "fausse", "errone", "incorrect", "refute", "false"}),
    ({"gratuit", "gratuite", "free"},
     {"payant", "payante", "cher", "chere", "paid", "expensive"}),
    ({"possible", "faisable", "capable"},
     {"impossible", "infaisable", "incapable"}),
    ({"allume", "allumee", "active", "activee", "marche", "on", "enabled"},
     {"eteint", "eteinte", "desactive", "desactivee", "arrete", "arretees", "off", "disabled"}),
    ({"rempli", "remplie", "plein", "pleine", "full"},
     {"vide", "empty"}),
    ({"inclus", "incluse", "couvert", "couverte", "rembourse", "remboursee", "included", "covered"},
     {"exclu", "exclue", "annule", "annulee", "excluded", "void"}),
)

_COMP_AXES: Dict[str, Tuple[str, int]] = {
    "grand": ("taille", +1), "grande": ("taille", +1), "grands": ("taille", +1), "grandes": ("taille", +1),
    "haut": ("taille", +1), "haute": ("taille", +1), "tall": ("taille", +1), "taller": ("taille", +1),
    "big": ("taille", +1), "bigger": ("taille", +1), "large": ("taille", +1), "larger": ("taille", +1),
    "petit": ("taille", -1), "petite": ("taille", -1), "petits": ("taille", -1), "petites": ("taille", -1),
    "bas": ("taille", -1), "basse": ("taille", -1), "short": ("taille", -1), "shorter": ("taille", -1),
    "small": ("taille", -1), "smaller": ("taille", -1),
    "vieux": ("age", +1), "vieille": ("age", +1), "age": ("age", +1), "agee": ("age", +1),
    "aine": ("age", +1), "ainee": ("age", +1), "old": ("age", +1), "older": ("age", +1),
    "jeune": ("age", -1), "jeunes": ("age", -1), "cadet": ("age", -1), "cadette": ("age", -1),
    "young": ("age", -1), "younger": ("age", -1),
    "rapide": ("vitesse", +1), "rapides": ("vitesse", +1), "vite": ("vitesse", +1),
    "fast": ("vitesse", +1), "faster": ("vitesse", +1), "quick": ("vitesse", +1), "quicker": ("vitesse", +1),
    "lent": ("vitesse", -1), "lente": ("vitesse", -1), "slow": ("vitesse", -1), "slower": ("vitesse", -1),
    "cher": ("prix", +1), "chere": ("prix", +1), "chers": ("prix", +1), "cheres": ("prix", +1),
    "couteux": ("prix", +1), "couteuse": ("prix", +1), "expensive": ("prix", +1), "costlier": ("prix", +1),
    "abordable": ("prix", -1), "economique": ("prix", -1), "cheap": ("prix", -1), "cheaper": ("prix", -1),
    "lourd": ("poids", +1), "lourde": ("poids", +1), "heavy": ("poids", +1), "heavier": ("poids", +1),
    "leger": ("poids", -1), "legere": ("poids", -1), "light": ("poids", -1), "lighter": ("poids", -1),
    "fort": ("force", +1), "forte": ("force", +1), "puissant": ("force", +1), "puissante": ("force", +1),
    "strong": ("force", +1), "stronger": ("force", +1),
    "faible": ("force", -1), "weak": ("force", -1), "weaker": ("force", -1),
    "long": ("longueur", +1), "longue": ("longueur", +1), "longer": ("longueur", +1),
    "court": ("longueur", -1), "courte": ("longueur", -1),
    "riche": ("revenu", +1), "richer": ("revenu", +1),
    "pauvre": ("revenu", -1), "poorer": ("revenu", -1),
    "tot": ("ordre_temps", +1), "premier": ("ordre_temps", +1), "premiere": ("ordre_temps", +1),
    "avant": ("ordre_temps", +1), "before": ("ordre_temps", +1), "earlier": ("ordre_temps", +1), "first": ("ordre_temps", +1),
    "tard": ("ordre_temps", -1), "dernier": ("ordre_temps", -1), "derniere": ("ordre_temps", -1),
    "apres": ("ordre_temps", -1), "after": ("ordre_temps", -1), "later": ("ordre_temps", -1), "last": ("ordre_temps", -1),
}

_NEG_PAT_FR = re.compile(
    r"(?:\bne\s+|\bn')[a-zà-ÿ']+(?:\s+[a-zà-ÿ']+){0,2}\s+(?:pas|point|gu[eè]re|jamais|rien|aucun|aucune|plus)\b|"
    r"\b(?:n'est|est|sont|fait|peut|doit|faut|a|ont|veut|va)\s+pas\b|"
    r"\b(?:jamais|aucun|aucune|sans\s+jamais|nullement|pas\s+du\s+tout|aucun\s+[a-zà-ÿ]+)\b",
    re.IGNORECASE,
)
_NEG_PAT_EN = re.compile(
    r"\b(?:not|never|no\s+longer|no\s+[a-z]+|none|neither|nor|without|cannot|can't|don't|doesn't|didn't|won't|isn't|aren't|wasn't|weren't|hasn't|haven't)\b",
    re.IGNORECASE,
)
_DOUBLE_NEG_PAT = re.compile(
    r"\b(?:n'est\s+pas\s+(?:impossible|faux|sans|rare|exclu|interdit)|ne\s+(?:peut|saurait)\s+pas\s+ne\s+pas|"
    r"not\s+(?:impossible|uncommon|unlikely|untrue|without|unable))\b",
    re.IGNORECASE,
)

_ATTRIBUTION_PATS = (
    re.compile(r"^\s*(?:selon|d'apr[eè]s|aux\s+yeux\s+de|pour)\s+([^,;:.!?]{2,45})[,:]\s*(.+)$", re.IGNORECASE),
    re.compile(r"^\s*([A-ZÀ-Ÿ][a-zà-ÿA-ZÀ-Ÿ0-9' -]{1,35})\s+(?:affirme|pr[eé]tend|soutient|estime|d[eé]clare|assure|croit|pense|rapporte|avance)\s+qu[e']\s*(.+)$"),
    re.compile(r"^\s*(?:according\s+to)\s+([^,;:.!?]{2,45})[,:]\s*(.+)$", re.IGNORECASE),
    re.compile(r"^\s*([A-Z][a-zA-Z0-9' -]{1,35})\s+(?:claims?|alleges?|argues?|states?|believes?|reports?)\s+that\s+(.+)$"),
)

_TIME_MARKERS_INIT = re.compile(r"\b(?:au\s+d[eé]but|d'abord|initialement|au\s+d[eé]part|auparavant|autrefois|initially|at\s+first|originally|previously)\b", re.IGNORECASE)
_TIME_MARKERS_MID = re.compile(r"\b(?:ensuite|puis|apr[eè]s|plus\s+tard|alors|then|later|next|afterwards)\b", re.IGNORECASE)
_TIME_MARKERS_FINAL = re.compile(r"\b(?:finalement|[àa]\s+la\s+fin|enfin|maintenant|d[eé]sormais|actuellement|aujourd'hui|finally|now|currently|at\s+the\s+end|eventually)\b", re.IGNORECASE)

_NUM_WORDS = {
    "zero": 0.0, "un": 1.0, "une": 1.0, "deux": 2.0, "trois": 3.0, "quatre": 4.0, "cinq": 5.0,
    "six": 6.0, "sept": 7.0, "huit": 8.0, "neuf": 9.0, "dix": 10.0, "onze": 11.0, "douze": 12.0,
    "quinze": 15.0, "vingt": 20.0, "trente": 30.0, "quarante": 40.0, "cinquante": 50.0, "cent": 100.0,
    "one": 1.0, "two": 2.0, "three": 3.0, "four": 4.0, "five": 5.0, "seven": 7.0, "eight": 8.0,
    "nine": 9.0, "ten": 10.0, "twelve": 12.0, "fifteen": 15.0, "twenty": 20.0, "thirty": 30.0, "hundred": 100.0,
}

# Mapping verbe d'action -> état résultant (Pilier 2 : Suivi d'état)
_ACTION_TO_STATE: Dict[str, str] = {
    "ouvre": "ouverte", "ouvert": "ouverte", "ouvrir": "ouverte", "opens": "open", "opened": "open",
    "ferme": "fermée", "fermer": "fermée", "closes": "closed", "closed": "closed",
    "verrouille": "verrouillée", "verrouillee": "verrouillée", "verrouiller": "verrouillée", "locks": "locked", "locked": "locked",
    "deverrouille": "déverrouillée", "deverrouiller": "déverrouillée", "unlocks": "unlocked", "unlocked": "unlocked",
    "allume": "allumée", "allumer": "allumée", "active": "activée", "activer": "activée", "enables": "enabled", "enabled": "enabled",
    "eteint": "éteinte", "eteindre": "éteinte", "desactive": "désactivée", "desactiver": "désactivée", "disables": "disabled", "disabled": "disabled",
    "remplit": "remplie", "rempli": "remplie", "fills": "full", "filled": "full",
    "vide": "vide", "vider": "vide", "empties": "empty", "emptied": "empty",
    "casse": "cassée", "brise": "brisée", "breaks": "broken", "broke": "broken",
    "repare": "réparée", "fixes": "fixed", "fixed": "fixed", "repairs": "repaired", "repaired": "repaired",
}


def _content_tokens(txt: str) -> Set[str]:
    out: Set[str] = set()
    for w in re.findall(r"[a-z0-9_-]{2,}", norm_ascii(txt)):
        if w in _STOP_DISC:
            continue
        out.add(w)
        if len(w) > 4 and w.endswith(("s", "x")) and not w.endswith("ss"):
            out.add(w[:-1])
        elif len(w) > 5 and w.endswith(("er", "ee", "ed")):
            out.add(w[:-2])
        elif len(w) > 5 and w.endswith("ing"):
            out.add(w[:-3])
    return out


def _detect_lang(txt: str) -> str:
    ws = set(re.findall(r"[a-z]{2,}", norm_ascii(txt)))
    en = len(ws & {"the", "of", "is", "are", "was", "were", "which", "what", "that", "with", "from", "because", "although", "however", "does", "did"})
    fr = len(ws & {"le", "la", "les", "des", "une", "est", "sont", "dans", "pour", "avec", "parce", "mais", "bien", "que", "qui", "selon"})
    return "en" if en > fr else "fr"


def _has_negation(clause_txt: str) -> Tuple[bool, bool]:
    dbl = bool(_DOUBLE_NEG_PAT.search(clause_txt))
    neg = bool(_NEG_PAT_FR.search(clause_txt) or _NEG_PAT_EN.search(clause_txt))
    if dbl:
        return False, True
    return neg, False


def _detect_modalite(txt: str) -> str:
    low = norm_ascii(txt)
    if re.search(r"\b(?:a mon avis|je pense|je trouve|je crois|selon moi|evidemment|clairement|injuste|meilleur|pire|in my opinion|obviously)\b", low):
        return "OPINION"
    if re.search(r"\b(?:pourrait|pourraient|peut-etre|probablement|semble|semblent|suggere|hypothese|eventuellement|might|may|could|possibly|probably|seems|suggests)\b", low):
        return "HYPOTHESE"
    if re.search(r"\b(?:doit|doivent|faut|obligatoire|interdit|tenu de|must|have to|mandatory|required)\b", low):
        return "OBLIGATION"
    return "FACTUEL"


def _detect_quantificateur(txt: str) -> str:
    low = norm_ascii(txt)
    if re.search(r"\b(?:tous|toutes|tout le monde|chaque|toujours|jamais|aucun|aucune|nul|seul|uniquement|every|everyone|always|never|none|all of)\b", low):
        return "UNIVERSEL"
    if re.search(r"\b(?:certains|certaines|quelques|parfois|souvent|la plupart|plusieurs|minorite|majorite|some|sometimes|often|most|several|many)\b", low):
        return "PARTIEL"
    return "AUCUN"


def _detect_time_tag(txt: str) -> str:
    if _TIME_MARKERS_FINAL.search(txt):
        return "FINAL"
    if _TIME_MARKERS_INIT.search(txt):
        return "INITIAL"
    if _TIME_MARKERS_MID.search(txt):
        return "SUITE"
    return ""


def _split_sentences(text: str) -> List[str]:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ÿ0-9«\"'(])|(?<=[!?])\s+|\n+", clean)
    return [p.strip() for p in parts if p and p.strip()]


def _extract_entities(sentence: str) -> List[Tuple[str, str]]:
    ents: List[Tuple[str, str]] = []
    seen: Set[str] = set()
    skip_caps = {
        "Le", "La", "Les", "Un", "Une", "Des", "Mais", "Cependant", "Pourtant", "Toutefois",
        "Bien", "Malgre", "Malgré", "Parce", "Puisque", "Comme", "Donc", "Alors", "Si", "Selon",
        "Sauf", "Quand", "Pourquoi", "Comment", "Quel", "Quelle", "Qui", "Que", "Est", "Est-ce", "Il",
        "Elle", "Ils", "Elles", "On", "Nous", "Vous", "Au", "En", "Dans", "Sur", "Tout", "Toute",
        "Ensuite", "Puis", "Plus", "Finalement", "Maintenant", "Or", "Texte", "Passage", "Question",
        "Does", "Did", "Is", "Are", "Was", "Were", "Can", "Could", "Has", "Have", "Will", "Would",
        "The", "Although", "However", "Because", "Since", "When", "Why", "Who", "What", "Which",
        "If", "Despite", "According", "He", "She", "It", "They", "Then", "Later", "Finally", "Initially",
    }
    for m in re.finditer(r"\b([A-ZÀ-Ÿ][a-zà-ÿ'-]{2,}(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ'-]{2,})?)\b", sentence):
        cand = m.group(1).strip()
        if cand in skip_caps or cand.split()[0] in skip_caps:
            continue
        cn = norm_ascii(cand)
        if cn not in seen:
            seen.add(cn)
            genre = "F" if cand.lower().endswith(("e", "ie", "ine", "elle", "ette", "a")) and cand.lower() not in {"pierre", "claude", "alexandre", "antoine", "maxime", "guillaume", "baptiste", "jules", "etienne", "stephane", "jerome"} else "M"
            ents.append((cand, genre))
    for m in re.finditer(r"\b(le|la|l'|les|the)\s+([a-zà-ÿ][a-zà-ÿ'-]{2,})", sentence, re.IGNORECASE):
        det = m.group(1).lower()
        nom = m.group(2).lower()
        if nom in _STOP_DISC or nom in {"plus", "moins", "texte", "passage", "cas", "fait", "point", "moment", "temps", "debut", "début", "fin", "depart", "départ"}:
            continue
        full = f"{det} {nom}" if det != "l'" else f"l'{nom}"
        cn = norm_ascii(full)
        if cn not in seen:
            seen.add(cn)
            genre = "F" if det == "la" else ("P" if det == "les" else "M")
            ents.append((full, genre))
    return ents


def _parse_number(tok: str) -> Optional[float]:
    t = norm_ascii(tok).replace(",", ".")
    if t in _NUM_WORDS:
        return _NUM_WORDS[t]
    try:
        return float(t)
    except ValueError:
        return None


def _extract_numbers(txt: str) -> List[float]:
    nums: List[float] = []
    for m in re.finditer(r"\b(\d+(?:[.,]\d+)?)\b", txt):
        v = _parse_number(m.group(1))
        if v is not None:
            nums.append(v)
    return nums


# ==============================================================================
# 3. PILIER 1 : RÔLES SÉMANTIQUES & VOIX PASSIVE (FR + EN)
# ==============================================================================

_FR_PASSIF_AVEC_AGENT = re.compile(
    r"^\s*([^,;:.!?]{2,45}?)\s+(?:a\s+[eé]t[eé]|ont\s+[eé]t[eé]|est|sont|[eé]tait|[eé]taient|fut|furent|sera|seront)\s+"
    r"([a-zà-ÿ]{3,}(?:[eé]e?s?|is?e?s?|ue?s?|te?s?))\s+par\s+([^,;:.!?]{2,45})",
    re.IGNORECASE,
)
_FR_PASSIF_SANS_AGENT = re.compile(
    r"^\s*([^,;:.!?]{2,45}?)\s+(?:a\s+[eé]t[eé]|ont\s+[eé]t[eé]|fut|furent|sera|seront)\s+"
    r"([a-zà-ÿ]{4,}(?:[eé]e?s?|is?e?s?|ue?s?|te?s?))\b(?!\s+par\b)",
    re.IGNORECASE,
)
_EN_PASSIF_AVEC_AGENT = re.compile(
    r"^\s*([^,;:.!?]{2,45}?)\s+(?:was|were|is|are|has\s+been|have\s+been|will\s+be)\s+"
    r"([a-z]{3,}(?:ed|en|t))\s+by\s+([^,;:.!?]{2,45})",
    re.IGNORECASE,
)
_EN_PASSIF_SANS_AGENT = re.compile(
    r"^\s*([^,;:.!?]{2,45}?)\s+(?:was|were|has\s+been|have\s+been|will\s+be)\s+"
    r"([a-z]{4,}(?:ed|en))\b(?!\s+by\b)",
    re.IGNORECASE,
)


def _extract_frames(phrases: List[str]) -> List[FrameSemantique]:
    frames: List[FrameSemantique] = []
    for idx, ph in enumerate(phrases):
        if ph.strip().endswith("?"):
            continue
        s = ph.strip().rstrip(".")
        # Retirer un préfixe temporel ou circonstanciel court avant virgule
        s_clean = re.sub(r"^(?:au\s+d[eé]but|d'abord|ensuite|puis|finalement|hier|vendredi|en\s+\d{4}|selon\s+[^,]+),\s*", "", s, flags=re.IGNORECASE)
        for pat, lang_p in ((_FR_PASSIF_AVEC_AGENT, "fr"), (_EN_PASSIF_AVEC_AGENT, "en")):
            m = pat.match(s_clean)
            if m:
                pat_e, act, ag = m.group(1).strip(), m.group(2).strip(), m.group(3).strip(" .,;")
                frames.append(FrameSemantique(idx, "PASSIF", ag, act, pat_e, agent_efface=False, phrase=ph))
                break
        else:
            for pat in (_FR_PASSIF_SANS_AGENT, _EN_PASSIF_SANS_AGENT):
                m = pat.match(s_clean)
                if m:
                    pat_e, act = m.group(1).strip(), m.group(2).strip()
                    frames.append(FrameSemantique(idx, "PASSIF", None, act, pat_e, agent_efface=True, phrase=ph))
                    break
    return frames


# ==============================================================================
# 4. PILIER 2 : SUIVI D'ÉTAT NARRATIF & TRANSFERTS DE POSSESSION
# ==============================================================================

def _extract_state_and_transfers(
    phrases: List[str],
) -> Tuple[Dict[str, List[TransitionEtat]], Dict[str, List[TransfertObjet]]]:
    states: Dict[str, List[TransitionEtat]] = collections.defaultdict(list)
    transfers: Dict[str, List[TransfertObjet]] = collections.defaultdict(list)
    canon_ent: Dict[str, str] = {}
    last_object: Optional[str] = None
    last_subject: Optional[str] = None

    pat_state_be = re.compile(
        r"\b((?:le\s+|la\s+|l'|the\s+)?[A-Za-zÀ-ÿ0-9'-]{2,24})\s+(?:est|[eé]tait|devient|est\s+devenue?|reste|is|was|becomes|became)\s+"
        r"(ouverte?|ferm[eé]e?|verrouill[eé]e?|d[eé]verrouill[eé]e?|allum[eé]e?|[eé]teinte?|activ[eé]e?|d[eé]sactiv[eé]e?|remplie?|vide|cass[eé]e?|bris[eé]e?|r[eé]par[eé]e?|open|opened|closed|locked|unlocked|on|off|enabled|disabled|full|empty|broken|fixed)\b",
        re.IGNORECASE,
    )
    pat_state_act_obj = re.compile(
        r"\b([A-ZÀ-Ÿ][a-zà-ÿ'-]{1,22}|(?:le|la|l')\s*[a-zà-ÿ'-]{2,20})\s+(?:a\s+|vient\s+d'|va\s+)?(ouvert|ouvre|ferm[eé]|ferme|verrouill[eé]|verrouille|d[eé]verrouill[eé]|d[eé]verrouille|allum[eé]|allume|[eé]teint|activ[eé]|active|d[eé]sactiv[eé]|d[eé]sactive|rempli|remplit|vid[eé]|vide|cass[eé]|casse|r[eé]par[eé]|r[eé]pare|opened|opens|closed|closes|locked|locks|unlocked|unlocks|filled|fills|emptied|broke|fixed|repaired)\s+"
        r"((?:le\s+|la\s+|l'|the\s+)[a-zà-ÿ'-]{2,24})\b",
        re.IGNORECASE,
    )
    pat_state_act_pron = re.compile(
        r"\b([A-ZÀ-Ÿ][a-zà-ÿ'-]{1,22})\s+(?:l'a|la|le|l')\s*(ouvert[e]?|ferm[eé]e?|verrouill[eé]e?|d[eé]verrouill[eé]e?|allum[eé]e?|[eé]teinte?|activ[eé]e?|d[eé]sactiv[eé]e?|remplie?|vid[eé]e?|cass[eé]e?|r[eé]par[eé]e?)\b",
        re.IGNORECASE,
    )
    pat_state_act_en_pron = re.compile(
        r"\b([A-Z][a-z'-]{1,22})\s+(opened|closed|locked|unlocked|filled|emptied|broke|fixed|repaired)\s+it\b",
        re.IGNORECASE,
    )

    pat_xfer_fr = re.compile(
        r"\b([A-ZÀ-Ÿ][a-zà-ÿ'-]{1,22}|il|elle|qui)\s+(?:a\s+)?(donn[eé]|donne|remet|remis|pr[eê]t[eé]|pr[eê]te|vend|vendu|passe|pass[eé]|envoie|envoy[eé]|c[eè]de|c[eé]d[eé]|offre|offert)\s+"
        r"((?:le\s+|la\s+|l'|un\s+|une\s+)[a-zà-ÿ'-]{2,24})\s+[àa]\s+([A-ZÀ-Ÿ][a-zà-ÿ'-]{1,22})\b",
        re.IGNORECASE,
    )
    pat_xfer_fr_pron = re.compile(
        r"\b([A-ZÀ-Ÿ][a-zà-ÿ'-]{1,22}|il|elle|qui)\s+(?:le|la|l')\s*(?:a\s+)?(donn[eé]e?|donne|remet|remise?|pr[eê]t[eé]e?|pr[eê]te|vend|vendue?|passe|pass[eé]e?|envoie|envoy[eé]e?)\s+[àa]\s+([A-ZÀ-Ÿ][a-zà-ÿ'-]{1,22})\b",
        re.IGNORECASE,
    )
    pat_xfer_en = re.compile(
        r"\b([A-Z][a-z'-]{1,22}|he|she|who)\s+(gives?|gave|hands?|handed|lends?|lent|sells?|sold|passes?|passed|sends?|sent)\s+"
        r"((?:the\s+|a\s+|an\s+)[a-z'-]{2,24}|it)\s+to\s+([A-Z][a-z'-]{1,22})\b",
        re.IGNORECASE,
    )

    for step, ph in enumerate(phrases):
        if ph.strip().endswith("?"):
            continue
        t_tag = _detect_time_tag(ph) or f"T{step}"

        # 1. États directs ("la porte était fermée")
        for m in pat_state_be.finditer(ph):
            ent = m.group(1).strip()
            st = m.group(2).strip().lower()
            kn = norm_ascii(ent)
            if kn in _STOP_DISC:
                continue
            canon_ent.setdefault(kn, ent)
            states[canon_ent[kn]].append(TransitionEtat(step, canon_ent[kn], st, t_tag, ph))
            last_object = canon_ent[kn]

        # 2. États par action transitive explicite ("Paul a ouvert la porte")
        for m in pat_state_act_obj.finditer(ph):
            vrb = norm_ascii(m.group(2))
            obj = m.group(3).strip()
            st = _ACTION_TO_STATE.get(vrb) or _ACTION_TO_STATE.get(vrb.rstrip("e"), vrb)
            kn = norm_ascii(obj)
            canon_ent.setdefault(kn, obj)
            states[canon_ent[kn]].append(TransitionEtat(step, canon_ent[kn], st, t_tag, ph))
            last_object = canon_ent[kn]

        # 3. États par action sur pronom objet ("Marie l'a verrouillée" / "Mary locked it")
        if last_object:
            for m in pat_state_act_pron.finditer(ph):
                vrb = norm_ascii(m.group(2)).rstrip("es")
                st = _ACTION_TO_STATE.get(norm_ascii(m.group(2))) or _ACTION_TO_STATE.get(vrb, m.group(2).lower())
                states[last_object].append(TransitionEtat(step, last_object, st, t_tag, ph))
            for m in pat_state_act_en_pron.finditer(ph):
                vrb = norm_ascii(m.group(2))
                st = _ACTION_TO_STATE.get(vrb, vrb)
                states[last_object].append(TransitionEtat(step, last_object, st, t_tag, ph))

        # 4. Transferts de possession FR/EN (avec résolution pronominale sur l'objet et l'acteur)
        for m in pat_xfer_fr.finditer(ph):
            src, vrb, obj, dst = m.group(1).strip(), m.group(2).strip(), m.group(3).strip(), m.group(4).strip()
            if src.lower() in {"il", "elle", "qui"} and last_subject:
                src = last_subject
            kn = norm_ascii(re.sub(r"^(?:le|la|l'|un|une)\s*", "", obj, flags=re.IGNORECASE))
            canon_ent.setdefault(kn, obj)
            transfers[canon_ent[kn]].append(TransfertObjet(step, canon_ent[kn], src, dst, vrb, ph))
            last_object = canon_ent[kn]
            last_subject = dst

        for m in pat_xfer_fr_pron.finditer(ph):
            if not last_object:
                continue
            src, vrb, dst = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
            if src.lower() in {"il", "elle", "qui"} and last_subject:
                src = last_subject
            transfers[last_object].append(TransfertObjet(step, last_object, src, dst, vrb, ph))
            last_subject = dst

        for m in pat_xfer_en.finditer(ph):
            src, vrb, obj, dst = m.group(1).strip(), m.group(2).strip(), m.group(3).strip(), m.group(4).strip()
            if src.lower() in {"he", "she", "who"} and last_subject:
                src = last_subject
            if obj.lower() == "it" and last_object:
                obj_c = last_object
            else:
                kn = norm_ascii(re.sub(r"^(?:the|a|an)\s+", "", obj, flags=re.IGNORECASE))
                canon_ent.setdefault(kn, obj)
                obj_c = canon_ent[kn]
            transfers[obj_c].append(TransfertObjet(step, obj_c, src, dst, vrb, ph))
            last_object = obj_c
            last_subject = dst

    return dict(states), dict(transfers)


# ==============================================================================
# 5. PARSEUR DE CLAUSES, CONNECTEURS, CAUSALITÉ MULTI-SAUTS & DAG COMPARATIF
# ==============================================================================

def _split_sentence_into_clauses(sent: str) -> Tuple[List[Tuple[str, str, str, float]], List[RelationDiscursive]]:
    s = sent.strip().rstrip(".")
    rels: List[RelationDiscursive] = []

    # 1. Concession frontale
    m = re.match(
        r"^(bien\s+que|bien\s+qu'|quoique|quoiqu'|malgr[eé]|m[eê]me\s+si|although|even\s+though|though|despite)\s+(.+?),\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m:
        conn, a, b = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CONCESSION_THESE", a, b, conn, f"Thèse dominante après '{conn}' : {b}"))
        return [(a, "CONCEDEE", conn, 0.55), (b, "THESE_CONCESSIVE", conn, 1.40)], rels

    # 2. Pivot concessif médian
    m = re.search(
        r"^(.+?)[,;]?\s+\b(mais|pourtant|cependant|toutefois|n[eé]anmoins|en\s+revanche|par\s+contre|but|however|nevertheless|yet)\b\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 6 and len(m.group(3).strip()) >= 6:
        a, conn, b = m.group(1).strip(" ,;"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CONCESSION_THESE", a, b, conn, f"Pivot concessif '{conn}' -> thèse : {b}"))
        return [(a, "CONCEDEE", conn, 0.60), (b, "THESE_CONCESSIVE", conn, 1.40)], rels

    # 3. Exception (vérifiée avant ou combinée avec condition)
    m = re.search(
        r"^(.+?)[,]?\s+\b(sauf\s+si|[àa]\s+moins\s+qu[e']|sauf|hormis|unless|except\s+if|except\s+when)\b\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 6 and len(m.group(3).strip()) >= 4:
        a, conn, b = m.group(1).strip(" ,"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("EXCEPTION", b, a, conn, f"Exception '{conn}' ({b}) annule/limite ({a})"))
        return [(a, "PRINCIPALE", "", 1.0), (b, "EXCEPTION", conn, 1.25)], rels

    # 4. Condition frontale
    m = re.match(
        r"^(si|[àa]\s+condition\s+qu[e']|dans\s+le\s+cas\s+o[ùu]|lorsque|quand|if|provided\s+that|whenever)\s+(.+?),\s+(?:alors\s+|then\s+)?(.+)$",
        s,
        re.IGNORECASE,
    )
    if m:
        conn, a, b = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CONDITION_CONSEQUENCE", a, b, conn, f"Si ({a}) -> alors ({b})"))
        return [(a, "CONDITION", conn, 0.95), (b, "EFFET", conn, 1.15)], rels

    # 5. Causalité frontale
    m = re.match(
        r"^(puisque|puisqu'|comme|[àa]\s+cause\s+d[e'u]|en\s+raison\s+d[e'u]|parce\s+qu[e']|because|since|due\s+to)\s+(.+?),\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m:
        conn, cause, effet = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CAUSE_EFFET", cause, effet, conn, f"Cause ({cause}) -> Effet ({effet})"))
        return [(cause, "CAUSE", conn, 1.05), (effet, "EFFET", conn, 1.10)], rels

    # 6. Causalité arrière
    m = re.search(
        r"^(.+?)[,]?\s+\b(parce\s+qu[e']|car|puisqu[e']|[àa]\s+cause\s+d[e'u]|en\s+raison\s+d[e'u]|du\s+fait\s+d[e'u]|because|due\s+to|owing\s+to)\b\s*(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 5 and len(m.group(3).strip()) >= 5:
        effet, conn, cause = m.group(1).strip(" ,"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CAUSE_EFFET", cause, effet, conn, f"Cause ({cause}) -> Effet ({effet})"))
        return [(effet, "EFFET", "", 1.05), (cause, "CAUSE", conn, 1.10)], rels

    # 7. Conséquence directe (connecteur OU verbe causal explicite pour chaînage multi-sauts !)
    m = re.search(
        r"^(.+?)[,;]?\s+\b(donc|par\s+cons[eé]quent|ainsi|c'est\s+pourquoi|ce\s+qui\s+entra[îi]ne|ce\s+qui\s+provoque|ce\s+qui\s+m[eè]ne\s+[àa]|therefore|thus|consequently|which\s+causes?|leading\s+to)\b\s*(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 5 and len(m.group(3).strip()) >= 5:
        cause, conn, effet = m.group(1).strip(" ,;"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CAUSE_EFFET", cause, effet, conn, f"Cause ({cause}) -> Effet ({effet})"))
        return [(cause, "CAUSE", "", 1.05), (effet, "EFFET", conn, 1.15)], rels

    # 7B. Verbe causal direct intra-phrase ("La sécheresse a réduit le niveau du fleuve" / "L'arrêt a provoqué une panne")
    m_vc = re.search(
        r"^(.{4,65}?)\s+(a\s+provoqu[eé]|provoque|a\s+entra[îi]n[eé]|entra[îi]ne|a\s+caus[eé]|cause|a\s+d[eé]clench[eé]|d[eé]clenche|a\s+r[eé]duit|r[eé]duit|a\s+ralenti|ralentit|a\s+bloqu[eé]|bloque|a\s+emp[eê]ch[eé]|causes?|caused|triggers?|triggered|led\s+to|leads\s+to|reduced|slowed)\s+(.{4,80})$",
        s,
        re.IGNORECASE,
    )
    if m_vc and not s.endswith("?"):
        cause, v_c, effet = m_vc.group(1).strip(), m_vc.group(2).strip(), m_vc.group(3).strip()
        rels.append(RelationDiscursive("CAUSE_EFFET", cause, f"{v_c} {effet}", v_c, f"{cause} --[{v_c}]--> {effet}"))
        return [(s, "PRINCIPALE", v_c, 1.05)], rels

    # 8. Opposition parallèle
    m = re.search(
        r"^(.+?)[,]?\s+\b(alors\s+qu[e']|tandis\s+qu[e']|contrairement\s+[àa]|whereas)\b\s*(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 5 and len(m.group(3).strip()) >= 5:
        a, conn, b = m.group(1).strip(" ,"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("OPPOSITION", a, b, conn, f"Contraste ({a}) vs ({b})"))
        return [(a, "PRINCIPALE", "", 1.0), (b, "OPPOSITION", conn, 1.05)], rels

    return [(s, "PRINCIPALE", "", 1.0)], rels


def _build_multihop_causal_chain(relations: List[RelationDiscursive]) -> List[str]:
    """Assemble les maillons causaux successifs `A -> B`, `B' -> C`, `C' -> D` en chaîne ordonnée."""
    c_rels = [r for r in relations if r.type_rel == "CAUSE_EFFET"]
    if len(c_rels) < 2:
        return [f"{c_rels[0].source} -> {c_rels[0].cible}"] if len(c_rels) == 1 else []
    chain: List[str] = [c_rels[0].source, c_rels[0].cible]
    for r in c_rels[1:]:
        prev_toks = _content_tokens(chain[-1])
        src_toks = _content_tokens(r.source)
        if prev_toks & src_toks:
            chain.append(r.cible)
    return chain if len(chain) >= 3 else [f"{r.source} -> {r.cible}" for r in c_rels[:3]]


def _clean_entity_name(raw: str) -> str:
    s = raw.strip(" .,;:!?\"'()").strip()
    s = re.sub(r"^(?:et|mais|alors\s+que|tandis\s+que|puis|or|and|but|while|whereas)\s+", "", s, flags=re.IGNORECASE).strip()
    return s


def _extract_comparatives(phrases: List[str]) -> List[RelationComparative]:
    out: List[RelationComparative] = []
    pat_fr_adj = re.compile(
        r"\b((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24}|[A-Z])\s+(?:est|sont|para[îi]t|demeure|reste|co[ûu]te|p[eè]se|va|court)\s+"
        r"(plus|moins)\s+([a-zà-ÿ]+)\s+qu[e']\s*((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24}|[A-Z])\b",
        re.IGNORECASE,
    )
    pat_fr_verb = re.compile(
        r"\b((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24})\s+(gagne|co[ûu]te|p[eè]se|consomme|dure)\s+"
        r"(plus|moins)\s+qu[e']\s*((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24})\b",
        re.IGNORECASE,
    )
    pat_fr_temps = re.compile(
        r"\b((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24})\s+(?:arrive|part|passe|vient|commence|finit|est\s+arriv[eé]e?|est\s+parti[e]?)\s+"
        r"(avant|apr[eè]s)\s+((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24})\b",
        re.IGNORECASE,
    )
    pat_en_er = re.compile(
        r"\b((?:the\s+)?[A-Za-z0-9'-]{2,24})\s+is\s+(taller|shorter|bigger|smaller|larger|older|younger|faster|slower|cheaper|heavier|lighter|stronger|weaker|longer|richer|poorer|earlier|later)\s+than\s+"
        r"((?:the\s+)?[A-Za-z0-9'-]{2,24})\b",
        re.IGNORECASE,
    )
    pat_en_more = re.compile(
        r"\b((?:the\s+)?[A-Za-z0-9'-]{2,24})\s+is\s+(more|less)\s+([a-z]+)\s+than\s+((?:the\s+)?[A-Za-z0-9'-]{2,24})\b",
        re.IGNORECASE,
    )
    verb_axes = {"gagne": "revenu", "coute": "prix", "pese": "poids", "consomme": "consommation", "dure": "longueur"}

    for ph in phrases:
        if ph.strip().endswith("?"):
            continue
        subs = re.split(r"\s*[,;]\s*|\s+\b(?:et|mais|and|but|while|whereas)\b\s+", ph, flags=re.IGNORECASE)
        for seg in subs:
            for m in pat_fr_adj.finditer(seg):
                a, dir_w, adj, b = _clean_entity_name(m.group(1)), norm_ascii(m.group(2)), norm_ascii(m.group(3)), _clean_entity_name(m.group(4))
                if not a or not b or norm_ascii(a) == norm_ascii(b):
                    continue
                axe, pol = _COMP_AXES.get(adj, (adj, +1))
                sign = (+1 if dir_w == "plus" else -1) * pol
                haut, bas = (a, b) if sign > 0 else (b, a)
                out.append(RelationComparative(haut=haut, bas=bas, axe=axe, attribut_orig=f"{dir_w} {adj}", phrase=ph))
            for m in pat_fr_verb.finditer(seg):
                a, vrb, dir_w, b = _clean_entity_name(m.group(1)), norm_ascii(m.group(2)), norm_ascii(m.group(3)), _clean_entity_name(m.group(4))
                if not a or not b or norm_ascii(a) == norm_ascii(b):
                    continue
                axe = verb_axes.get(vrb, vrb)
                haut, bas = (a, b) if dir_w == "plus" else (b, a)
                out.append(RelationComparative(haut=haut, bas=bas, axe=axe, attribut_orig=f"{vrb} {dir_w}", phrase=ph))
            for m in pat_fr_temps.finditer(seg):
                a, prep, b = _clean_entity_name(m.group(1)), norm_ascii(m.group(2)), _clean_entity_name(m.group(3))
                if not a or not b or norm_ascii(a) == norm_ascii(b):
                    continue
                haut, bas = (a, b) if prep == "avant" else (b, a)
                out.append(RelationComparative(haut=haut, bas=bas, axe="ordre_temps", attribut_orig=prep, phrase=ph))
            for m in pat_en_er.finditer(seg):
                a, adj, b = _clean_entity_name(m.group(1)), norm_ascii(m.group(2)), _clean_entity_name(m.group(3))
                if not a or not b or norm_ascii(a) == norm_ascii(b):
                    continue
                axe, pol = _COMP_AXES.get(adj, (adj, +1))
                haut, bas = (a, b) if pol > 0 else (b, a)
                out.append(RelationComparative(haut=haut, bas=bas, axe=axe, attribut_orig=adj, phrase=ph))
            for m in pat_en_more.finditer(seg):
                a, dir_w, adj, b = _clean_entity_name(m.group(1)), norm_ascii(m.group(2)), norm_ascii(m.group(3)), _clean_entity_name(m.group(4))
                if not a or not b or norm_ascii(a) == norm_ascii(b):
                    continue
                axe, pol = _COMP_AXES.get(adj, (adj, +1))
                sign = (+1 if dir_w == "more" else -1) * pol
                haut, bas = (a, b) if sign > 0 else (b, a)
                out.append(RelationComparative(haut=haut, bas=bas, axe=axe, attribut_orig=f"{dir_w} {adj}", phrase=ph))
    return out


def _solve_comparative_dag(comps: List[RelationComparative]) -> Tuple[Dict[str, List[str]], List[str]]:
    by_axe: Dict[str, List[RelationComparative]] = collections.defaultdict(list)
    for c in comps:
        by_axe[c.axe].append(c)

    rankings: Dict[str, List[str]] = {}
    contradictions: List[str] = []

    for axe, edges in by_axe.items():
        canon: Dict[str, str] = {}
        adj: Dict[str, Set[str]] = collections.defaultdict(set)
        indeg: Dict[str, int] = collections.defaultdict(int)
        nodes: Set[str] = set()
        for e in edges:
            kh, kb = norm_ascii(e.haut), norm_ascii(e.bas)
            canon.setdefault(kh, e.haut)
            canon.setdefault(kb, e.bas)
            nodes.add(kh)
            nodes.add(kb)
            if kb not in adj[kh]:
                adj[kh].add(kb)
                indeg[kb] += 1
                indeg.setdefault(kh, 0)

        q = collections.deque(sorted(n for n in nodes if indeg[n] == 0))
        order: List[str] = []
        while q:
            u = q.popleft()
            order.append(u)
            for v in sorted(adj[u]):
                indeg[v] -= 1
                if indeg[v] == 0:
                    q.append(v)

        if len(order) < len(nodes):
            cycle_nodes = [canon[n] for n in sorted(nodes) if n not in order]
            contradictions.append(f"Contradiction circulaire sur l'axe '{axe}' impliquant : {', '.join(cycle_nodes)}")
        else:
            rankings[axe] = [canon[n] for n in order]
    return rankings, contradictions


# ==============================================================================
# 6. PILIER 4 : DÉTECTION DE CONTRADICTIONS INTERNES (TEMPS + POLYPHONIE)
# ==============================================================================

def _has_antonym_conflict(txt_a: str, txt_b: str) -> bool:
    ta = set(re.findall(r"[a-z0-9_-]{2,}", norm_ascii(txt_a)))
    tb = set(re.findall(r"[a-z0-9_-]{2,}", norm_ascii(txt_b)))
    for pa, pb in _ANTONYM_PAIRS:
        if (ta & pa) and (tb & pb) and not (tb & pa) and not (ta & pb):
            return True
        if (ta & pb) and (tb & pa) and not (tb & pb) and not (ta & pa):
            return True
    return False


def _detect_cross_sentence_contradictions(clauses: List[ClauseDiscours]) -> Tuple[List[str], List[str]]:
    """Sépare vraies contradictions internes vs conflits de sources (polyphonie) vs évolutions temporelles."""
    contradictions: List[str] = []
    conflits_sources: List[str] = []

    fact_clauses = [c for c in clauses if not c.texte.strip().endswith("?") and c.role not in ("CONDITION", "EXCEPTION")]
    for i in range(len(fact_clauses)):
        ci = fact_clauses[i]
        ti = _content_tokens(ci.texte_resolu)
        if len(ti) < 2:
            continue
        for j in range(i + 1, len(fact_clauses)):
            cj = fact_clauses[j]
            if ci.phrase_idx == cj.phrase_idx:
                continue  # concession/opposition dans une même phrase ≠ contradiction
            tj = _content_tokens(cj.texte_resolu)
            shared = ti & tj
            if len(shared) < 1:
                continue
            # Vérifier qu'ils parlent bien du même sujet/objet (au moins 2 mots communs ou sujet identique)
            same_subject = bool(ci.sujet_saillant and cj.sujet_saillant and norm_ascii(ci.sujet_saillant) == norm_ascii(cj.sujet_saillant))
            if len(shared) < 2 and not same_subject:
                continue

            ant = _has_antonym_conflict(ci.texte, cj.texte)
            pol_flip = (ci.negatif != cj.negatif) and (len(shared) >= 2)
            if not (ant or pol_flip):
                continue

            # Exclure les évolutions temporelles explicites ("au début ... finalement / maintenant / ensuite")
            if (ci.marqueur_temps == "INITIAL" and cj.marqueur_temps in ("SUITE", "FINAL")) or (
                ci.marqueur_temps == "SUITE" and cj.marqueur_temps == "FINAL"
            ):
                continue

            # Distinguer conflit de deux sources différentes (polyphonie) vs contradiction de l'auteur
            if ci.attribution and cj.attribution and norm_ascii(ci.attribution) != norm_ascii(cj.attribution):
                conflits_sources.append(
                    f"Désaccord entre {ci.attribution} (« {ci.texte} ») et {cj.attribution} (« {cj.texte} »)"
                )
            else:
                contradictions.append(
                    f"Contradiction interne : « {ci.texte} » vs « {cj.texte} »"
                )
    return contradictions, conflits_sources


# ==============================================================================
# 7. PILIER 5 : 14 SOPHISMES / BIAIS + EXTRACTION EXACTE DE PRÉSUPPOSÉS
# ==============================================================================

def _extraire_presupposes(texte: str) -> List[str]:
    out: List[str] = []
    for pat, tmpl in (
        (re.compile(r"\b(?:avez-vous|as-tu|a-t-il|a-t-elle)\s+cess[eé]\s+d[e']\s*([^?.!]{3,70})", re.I), "Action antérieure présupposée : « {0} » avait lieu auparavant."),
        (re.compile(r"\b(?:a|ont)\s+arr[eê]t[eé]\s+d[e']\s*([^?.!]{3,70})", re.I), "État antérieur présupposé : « {0} » existait avant l'arrêt."),
        (re.compile(r"\b(?:regrettez-vous|regrettes-tu)\s+d'avoir\s+([^?.!]{3,70})", re.I), "Fait passé présupposé : vous avez effectivement « {0} »."),
        (re.compile(r"\bpourquoi\s+([^?.!]{2,40}?)\s+(?:est-il|est-elle|sont-ils|a-t-il)\s+(?:encore|toujours)\s+([^?.!]{3,60})", re.I), "Répétition présupposée : « {0} » était déjà « {1} »."),
        (re.compile(r"\bhave\s+you\s+stopped\s+([^?.!]{3,70})", re.I), "Hidden presupposition: you were previously doing '{0}'."),
    ):
        m = pat.search(texte)
        if m:
            out.append(tmpl.format(*[g.strip() for g in m.groups()]))
    return out


def _detecter_pieges_discursifs(texte: str, frames: List[FrameSemantique]) -> Tuple[List[PiegeDiscursif], List[str]]:
    pieges: List[PiegeDiscursif] = []
    presupposes = _extraire_presupposes(texte)
    low = norm_ascii(texte)

    # 1. Question chargée / présupposé caché
    m = re.search(
        r"\b(avez-vous\s+cesse\s+de|as-tu\s+cesse\s+de|regrettez-vous\s+d'avoir|quand\s+vas-tu\s+enfin|quand\s+allez-vous\s+enfin|"
        r"pourquoi\s+[a-z0-9' -]{2,35}\s+(?:est-il|est-elle|sont-ils)\s+(?:toujours|encore|si|tellement|incapable|nul|corrompu)|"
        r"have\s+you\s+stopped|when\s+will\s+you\s+finally\s+stop)\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="QUESTION_CHARGEE_PRESUPPOSE",
            extrait=m.group(0),
            explication="La question embarque un présupposé non vérifié qui survit à toute réponse par « oui » ou « non ».",
            parade="Suspendre le oui/non et examiner d'abord la validité de la prémisse cachée.",
            presuppose_extrait=presupposes[0] if presupposes else "",
        ))

    # 2. Faux dilemme
    m = re.search(
        r"\b(soit\s+.{3,55}\s+soit\s+.{3,55}|avec\s+nous\s+ou\s+contre\s+nous|il\s+n'y\s+a\s+que\s+deux\s+(?:choix|options|solutions)|"
        r"ou\s+bien\s+.{3,55}\s+ou\s+bien\s+.{3,55}|either\s+.{3,55}\s+or\s+.{3,55}\s+(?:no\s+other|only\s+two))\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="FAUX_DILEMME",
            extrait=m.group(0)[:90],
            explication="Réduit une situation complexe à deux options extrêmes en occultant les voies intermédiaires.",
            parade="Chercher explicitement une troisième option, une nuance ou une combinaison hybride.",
        ))

    # 3. Confusion corrélation / causalité (post hoc)
    m = re.search(
        r"\b((?:depuis\s+que|apres\s+que|chaque\s+fois\s+que).{4,140}(?:donc|prouve\s+que|est\s+la\s+cause|a\s+cause|causent?|provoquent?)|"
        r"(?:ever\s+since|every\s+time).{4,140}(?:therefore|proves?|causes?))\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="CORRELATION_CAUSALITE",
            extrait=m.group(0)[:95],
            explication="Conclut à une causalité directe à partir d'une simple succession temporelle ou co-occurrence (post hoc).",
            parade="Vérifier l'existence d'un mécanisme causal indépendant et écarter une variable confondante.",
        ))

    # 4. Pente glissante
    m = re.search(
        r"\b(si\s+(?:on|nous|tu|vous)\s+(?:laisse|accepte|autorise|permet).{4,85}(?:bientot|ensuite|puis|finira\s+par|la\s+fin\s+de|chaos|catastrophe)|"
        r"if\s+we\s+allow.{4,85}(?:soon|next|eventually|collapse|disaster))\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="PENTE_GLISSANTE",
            extrait=m.group(0)[:95],
            explication="Enchaîne une cascade d'effets catastrophiques supposés inévitables sans prouver chaque maillon.",
            parade="Évaluer la probabilité réelle et les garde-fous de chaque étape intermédiaire séparément.",
        ))

    # 5. Appel à la popularité ou à l'autorité sans preuve
    m = re.search(
        r"\b(tout\s+le\s+monde\s+sait\s+que|la\s+majorite\s+(?:pense|dit|croit).{0,35}donc|"
        r"les\s+experts\s+disent\s+donc|un\s+celebre\s+.{2,30}\s+dit\s+donc|everyone\s+knows\s+that|most\s+people\s+agree\s+so)\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="APPEL_AUTORITE_POPULARITE",
            extrait=m.group(0)[:90],
            explication="Substitue le consensus, le prestige ou le nombre à la preuve ou à la méthode vérifiable.",
            parade="Demander les données, la démonstration ou le mécanisme testable derrière l'affirmation.",
        ))

    # 6. Attaque du porteur (Ad hominem)
    m = re.search(
        r"\b((?:c'est\s+un|venait\s+de|venant\s+de|un\s+type\s+comme).{2,45}(?:donc\s+(?:il\s+a\s+tort|c'est\s+faux|pas\s+ecouter|ne\s+vaut\s+rien)|idiot|vendu|incompetent|corrompu)|"
        r"he\s+is\s+an?\s+(?:idiot|liar|hypocrite).{0,25}(?:so|therefore)\s+(?:wrong|false))\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="AD_HOMINEM",
            extrait=m.group(0)[:90],
            explication="Disqualifie l'argument en attaquant la personne qui le porte plutôt que son contenu logique (Filtre F2).",
            parade="Reformuler l'argument sans le nom du porteur et le tester sur sa seule valeur factuelle.",
        ))

    # 7. Homme de paille
    m = re.search(
        r"\b(donc\s+selon\s+toi\s+on\s+devrait|si\s+je\s+te\s+comprends\s+bien\s+tu\s+veux\s+(?:detruire|supprimer|interdire|tout)|"
        r"tu\s+es\s+en\s+train\s+de\s+dire\s+qu'il\s+faut\s+(?:tout|jamais)|so\s+you're\s+saying\s+we\s+should\s+(?:destroy|ban|never))\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="HOMME_DE_PAILLE",
            extrait=m.group(0)[:90],
            explication="Caricature ou extrémise la position de l'interlocuteur pour l'attaquer plus facilement.",
            parade="Revenir exactement aux termes réellement prononcés (principe de charité interprétative).",
        ))

    # 8. Généralisation hâtive
    if re.search(r"\b(tous\s+les|toutes\s+les|toujours|jamais|aucun|every|always|never)\b", low) and re.search(
        r"\b(une\s+fois|mon\s+voisin|mon\s+frere|mon\s+ami|j'ai\s+vu\s+un|j'ai\s+connu\s+un|la\s+semaine\s+passee|hier|once|my\s+neighbor|one\s+time)\b",
        low,
    ):
        pieges.append(PiegeDiscursif(
            type_piege="GENERALISATION_HATIVE",
            extrait="Quantificateur universel appuyé sur un cas isolé",
            explication="Extrapole une règle absolue (« tous / toujours / jamais ») à partir d'une anecdote individuelle.",
            parade="Remplacer l'absolu par la portée observée (« dans ce cas ») et vérifier la fréquence réelle.",
        ))

    # 9. Appel à l'ignorance (Ad ignorantiam)
    m = re.search(
        r"\b(personne\s+n'a\s+(?:jamais\s+)?prouve\s+que.{3,60}donc|on\s+n'a\s+pas\s+prouve\s+le\s+contraire\s+donc|"
        r"aucune\s+preuve\s+du\s+contraire.{0,25}donc|nobody\s+has\s+disproved.{3,55}(?:so|therefore))\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="APPEL_IGNORANCE",
            extrait=m.group(0)[:90],
            explication="Conclut à la vérité ou la fausseté d'une thèse uniquement par absence de preuve contraire (ad ignorantiam).",
            parade="Rappeler la charge de la preuve : l'absence de réfutation laisse le statut indéterminé.",
        ))

    # 10. Tu quoque / Whataboutism
    m = re.search(
        r"\b(et\s+toi\s+tu\s+fais\s+(?:pareil|la\s+meme\s+chose)|tu\s+n'as\s+pas\s+de\s+lecon\s+a\s+donner|"
        r"vous\s+faites\s+pareil\s+donc|et\s+les\s+autres\s+alors\s*\?|what\s+about\s+when\s+you|you\s+do\s+the\s+same\s+so)\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="WHATABOUTISM_TU_QUOQUE",
            extrait=m.group(0)[:90],
            explication="Détourne le débat en pointant une incohérence personnelle de l'interlocuteur au lieu de répondre au fait.",
            parade="Séparer les deux questions et exiger une réponse directe sur le fond initial.",
        ))

    # 11. Appel à la nature ou à la tradition
    m = re.search(
        r"\b(c'est\s+(?:100\s*%?\s*)?naturel\s+donc(?:\s+c'est)?(?:\s+(?:forcement|necessairement|toujours))?\s+(?:sain|bon|sans\s+danger|meilleur|sur)|"
        r"on\s+a\s+toujours\s+fait\s+(?:comme\s+ca|ainsi)\s+donc|it's\s+natural\s+so\s+it's\s+(?:safe|good|healthy))\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="APPEL_NATURE_TRADITION",
            extrait=m.group(0)[:90],
            explication="Déduit la qualité ou la sécurité d'une origine (« naturel » ou « ancien ») sans évaluer les effets réels.",
            parade="Demander les preuves d'efficacité et de sécurité mesurées, indépendamment de l'origine.",
        ))

    # 12. Pétition de principe / Circularité
    m = re.search(
        r"\b(c'est\s+vrai\s+parce\s+que\s+(?:c'est\s+la\s+verite|le\s+texte\s+dit\s+la\s+verite)|"
        r"est\s+fiable\s+parce\s+qu'il\s+dit\s+qu'il\s+est\s+fiable|it\s+is\s+true\s+because\s+it\s+says\s+so)\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="TAUTOLOGIE_CIRCULAIRE",
            extrait=m.group(0)[:90],
            explication="Raisonnement circulaire (pétition de principe) qui suppose déjà la conclusion dans sa prémisse.",
            parade="Demander une preuve indépendante de l'affirmation elle-même.",
        ))

    # 13. Glissement de quantificateur ("certains ... donc tous" / "tous ne sont pas ... donc aucun")
    m = re.search(
        r"\b(certains?.{3,45}donc\s+tous\s+les|tous\s+.{2,35}\s+ne\s+.{2,25}\s+pas.{0,20}donc\s+aucun|"
        r"quelques\s+.{2,35}\s+donc\s+tous)\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="GLISSEMENT_QUANTIFICATEUR",
            extrait=m.group(0)[:90],
            explication="Glissement logique illégitime entre un quantificateur partiel (« certains / pas tous ») et un absolu (« tous / aucun »).",
            parade="Conserver strictement la portée logique exacte du quantificateur d'origine.",
        ))

    # 14. Effacement d'agent par passif + flou modal (Langue de bois)
    effaces = [f for f in frames if f.agent_efface]
    flou_count = len(re.findall(r"\b(?:semblerait|pourrait|eventuellement|envisager|certains\s+acteurs|dans\s+une\s+certaine\s+mesure|optimisation\s+des\s+effectifs|ajustement\s+structurel)\b", low))
    if effaces and (flou_count >= 1 or re.search(r"\b(?:erreurs?|fautes?|decisions?|licenciements?|coupes?|retards?)\s+(?:ont|a)\s+[eé]t[eé]\b", low)):
        pieges.append(PiegeDiscursif(
            type_piege="EFFACEMENT_AGENT_FLOU_MODAL",
            extrait=effaces[0].phrase[:95],
            explication="Voix passive sans complément d'agent (ou accumulation de flou modal) masquant qui a réellement décidé ou agi.",
            parade="Poser la question directe : Qui précisément a fait quoi, quand, et avec quel critère vérifiable ?",
        ))

    return pieges, presupposes


# ==============================================================================
# 8. PILIER 3 : MODUS PONENS / MODUS TOLLENS / SEUILS NUMÉRIQUES / EXCEPTIONS
# ==============================================================================

def _eval_numeric_threshold(rule_cond: str, fact_clauses: List[ClauseDiscours]) -> Optional[Tuple[bool, str]]:
    """Évalue un seuil numérique dans une condition de règle face aux faits mesurés du passage."""
    rc_low = norm_ascii(rule_cond)
    # Identifier l'opérateur et le seuil dans la règle
    op = None
    thresh = None
    for pat, code in (
        (r"\b(?:depasse|superieur[e]?\s+[àa]|plus\s+de|au-dessus\s+de|exceeds?|above|over|more\s+than|greater\s+than)\s+(\d+(?:[.,]\d+)?)", ">"),
        (r"\b(?:au\s+moins|minimum\s+de|at\s+least)\s+(\d+(?:[.,]\d+)?)", ">="),
        (r"\b(?:moins\s+de|inferieur[e]?\s+[àa]|en\s+dessous\s+de|less\s+than|under|below)\s+(\d+(?:[.,]\d+)?)", "<"),
        (r"\b(?:dans\s+les|au\s+plus|maximum\s+de|within|at\s+most|up\s+to)\s+(\d+(?:[.,]\d+)?)", "<="),
    ):
        m = re.search(pat, rc_low)
        if m:
            op = code
            thresh = _parse_number(m.group(1))
            break
    if op is None or thresh is None:
        return None

    cond_toks = _content_tokens(rule_cond)
    # Chercher une clause factuelle avec une mesure numérique partageant contexte ou unité
    unit_m = re.search(r"\b(°c|c|f|jours?|mois|ans?|heures?|minutes?|secondes?|%|dollars?|\$|euros?|km|kg|mg|v|w|gb|go|mo)\b", rc_low)
    unit = unit_m.group(1) if unit_m else ""

    for fc in fact_clauses:
        if fc.role in ("CONDITION", "EXCEPTION"):
            continue
        f_nums = _extract_numbers(fc.texte)
        if not f_nums:
            continue
        f_low = norm_ascii(fc.texte)
        if (unit and unit in f_low) or (_content_tokens(fc.texte) & cond_toks) or len(fact_clauses) <= 4:
            val = f_nums[0]
            if op == ">":
                ok = val > thresh
            elif op == ">=":
                ok = val >= thresh
            elif op == "<":
                ok = val < thresh
            else:
                ok = val <= thresh
            return ok, f"{val:g} {op} {thresh:g} ({'vrai' if ok else 'faux'}) d'après « {fc.texte} »"
    return None


def _try_logical_rule_inference(
    ap: AnalyseDiscours,
    aq: AnalyseDiscours,
    question: str,
) -> Optional[ResultatComprehension]:
    """Applique Modus Ponens, Modus Tollens, seuils numériques et priorité d'exception sur le passage."""
    cond_rels = [r for r in ap.relations if r.type_rel == "CONDITION_CONSEQUENCE"]
    exc_rels = [r for r in ap.relations if r.type_rel == "EXCEPTION"]
    if not cond_rels and not exc_rels:
        return None

    fact_clauses = [
        c for c in ap.clauses
        if c.role in ("PRINCIPALE", "THESE_CONCESSIVE", "CONCEDEE", "EFFET", "CAUSE")
        and not c.texte.strip().endswith("?")
    ]
    if not fact_clauses:
        return None

    q_toks = _content_tokens(question)

    # A. Priorité d'exception (Règle générale + Sauf si E + Fait vérifiant E -> lex specialis !)
    for er in exc_rels:
        exc_toks = _content_tokens(er.source)
        regle_toks = _content_tokens(er.cible)
        if not exc_toks:
            continue
        # Vérifier si la question porte sur la règle générale ou son application
        if not (q_toks & (regle_toks | exc_toks)) and aq.acte_langage not in ("VERIFICATION_VRAI_FAUX", "EFFET_CONSEQUENCE"):
            continue
        for fc in fact_clauses:
            if fc.texte == er.cible or fc.texte == er.source:
                continue
            ov_exc = len(_content_tokens(fc.texte_resolu) & exc_toks) / float(max(1, len(exc_toks)))
            if ov_exc >= 0.50 and not fc.negatif:
                return ResultatComprehension(
                    statut="EXCEPTION_APPLIQUEE",
                    reponse=(
                        f"Non, la clause d'exception (« {er.marqueur} {er.source} ») l'emporte sur la règle générale : "
                        f"le fait observé (« {fc.texte} ») déclenche l'exclusion."
                    ),
                    clause_appui=f"Exception : {er.source} | Fait : {fc.texte}",
                    confiance=0.95,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Principe lex specialis : une exception vérifiée annule l'application de la règle par défaut.",
                )

    # B. Modus Ponens (seuil numérique ou match factuel de P -> déduit Q) & Modus Tollens (non-Q -> déduit non-P)
    for cr in cond_rels:
        p_txt, q_txt = cr.source, cr.cible
        p_toks, c_q_toks = _content_tokens(p_txt), _content_tokens(q_txt)
        p_neg, _ = _has_negation(p_txt)
        q_rule_neg, _ = _has_negation(q_txt)

        # B1. Évaluation de seuil numérique sur P -> Modus Ponens !
        num_ev = _eval_numeric_threshold(p_txt, [c for c in fact_clauses if c.texte != p_txt and c.texte != q_txt])
        if num_ev is not None:
            ok_num, why_num = num_ev
            if ok_num:
                return ResultatComprehension(
                    statut="MODUS_PONENS",
                    reponse=f"Par Modus Ponens ({why_num}), la conséquence se déclenche : {q_txt}.",
                    clause_appui=f"Règle : Si {p_txt} -> {q_txt} | Mesure : {why_num}",
                    confiance=0.96,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Inférence Modus Ponens sur condition numérique vérifiée.",
                )
            else:
                return ResultatComprehension(
                    statut="MODUS_PONENS",
                    reponse=f"La condition de seuil n'est pas atteinte ({why_num}), donc la règle « {q_txt} » ne se déclenche pas sur cette base.",
                    clause_appui=f"Règle : Si {p_txt} -> {q_txt} | Mesure : {why_num}",
                    confiance=0.90,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Seuil conditionnel non satisfait dans le fait observé.",
                )

        # B2. Modus Tollens : si une clause factuelle contredit Q (polarité inversée ou antonyme) -> déduit non-P !
        for fc in fact_clauses:
            if fc.texte == p_txt or fc.texte == q_txt:
                continue
            f_toks = _content_tokens(fc.texte_resolu)
            ov_q = len(f_toks & c_q_toks) / float(max(1, len(c_q_toks)))
            if ov_q >= 0.45:
                pol_contra = (fc.negatif != q_rule_neg) or _has_antonym_conflict(fc.texte, q_txt)
                if pol_contra:
                    return ResultatComprehension(
                        statut="MODUS_TOLLENS",
                        reponse=(
                            f"Par Modus Tollens : puisque la règle dit « si {p_txt}, alors {q_txt} » "
                            f"et que le texte constate le contraire (« {fc.texte} »), "
                            f"on déduit que la condition « {p_txt} » n'a PAS été remplie."
                        ),
                        clause_appui=f"Règle : Si {p_txt} -> {q_txt} | Fait contraire : {fc.texte}",
                        confiance=0.94,
                        analyse_passage=ap,
                        analyse_question=aq,
                        explication_logique="Règle d'inférence Modus Tollens : (P → Q) et (¬Q) impliquent nécessairement (¬P).",
                    )
            # B3. Modus Ponens lexical : si une clause factuelle confirme P -> déduit Q !
            ov_p = len(f_toks & p_toks) / float(max(1, len(p_toks)))
            if ov_p >= 0.55 and (fc.negatif == p_neg) and not _has_antonym_conflict(fc.texte, p_txt):
                return ResultatComprehension(
                    statut="MODUS_PONENS",
                    reponse=f"Par Modus Ponens : comme « {fc.texte} » satisfait la condition, on en déduit : {q_txt}.",
                    clause_appui=f"Règle : Si {p_txt} -> {q_txt} | Fait : {fc.texte}",
                    confiance=0.92,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Règle d'inférence Modus Ponens : (P → Q) et P impliquent Q.",
                )

    return None


# ==============================================================================
# 9. MOTEUR PRINCIPAL : CORTEX D'ANALYSE DU DISCOURS & LECTURE ACTIVE V2 MAX
# ==============================================================================

class AnalyseurDiscours0Token:
    """Cortex 0-token de compréhension d'énoncés, d'analyse du discours et de lecture active (FR + EN)."""

    def analyser(self, texte: str) -> AnalyseDiscours:
        t0 = time.perf_counter()
        raw = (texte or "").strip()
        lang = _detect_lang(raw)
        phrases = _split_sentences(raw)

        # 1. Partition Thème (prémisse) vs Rhème (question cible)
        premisses: List[str] = []
        question_cible = raw
        if len(phrases) >= 2:
            q_idx = [i for i, p in enumerate(phrases) if p.endswith("?")]
            if q_idx:
                last_q = q_idx[-1]
                question_cible = phrases[last_q]
                premisses = [p for i, p in enumerate(phrases) if i != last_q]
            else:
                question_cible = phrases[-1]
                premisses = phrases[:-1]

        acte = self._detecter_acte_langage(question_cible, len(premisses) > 0)

        # 2. Extraction des frames sémantiques (Pilier 1) et états/transferts (Pilier 2)
        frames = _extract_frames(phrases)
        etats_entites, transferts_objets = _extract_state_and_transfers(phrases)

        # 3. Découpage en clauses + anaphores + polyphonie + relations orientées
        clauses: List[ClauseDiscours] = []
        relations: List[RelationDiscursive] = []
        anaphores: List[Dict[str, str]] = []
        attributions: List[Dict[str, str]] = []
        prev_ents: List[Tuple[str, str]] = []
        c_idx = 0

        for p_idx, ph in enumerate(phrases):
            cur_ents = _extract_entities(ph)
            t_tag = _detect_time_tag(ph)
            attr_who: Optional[str] = None
            ph_core = ph
            for ap_pat in _ATTRIBUTION_PATS:
                ma = ap_pat.match(ph)
                if ma:
                    attr_who = ma.group(1).strip()
                    ph_core = ma.group(2).strip()
                    attributions.append({"source": attr_who, "propos": ph_core, "phrase": ph})
                    break

            sub_clauses, sub_rels = _split_sentence_into_clauses(ph_core)
            relations.extend(sub_rels)

            for c_txt, role, conn, poids in sub_clauses:
                neg, dbl = _has_negation(c_txt)
                mod = _detect_modalite(c_txt)
                quant = _detect_quantificateur(c_txt)
                res_txt = c_txt
                if prev_ents:
                    res_txt, ana_hits = self._resoudre_anaphores_clause(c_txt, prev_ents, ph)
                    anaphores.extend(ana_hits)
                c_ents = _extract_entities(c_txt)
                sujet = c_ents[0][0] if c_ents else (prev_ents[0][0] if prev_ents else None)
                clauses.append(ClauseDiscours(
                    idx=c_idx,
                    phrase_idx=p_idx,
                    texte=c_txt,
                    texte_resolu=res_txt,
                    role=role,
                    connecteur=conn,
                    poids_discursif=poids,
                    negatif=neg,
                    double_negation=dbl,
                    attribution=attr_who,
                    modalite=mod,
                    quantificateur=quant,
                    sujet_saillant=sujet,
                    marqueur_temps=t_tag,
                ))
                c_idx += 1

            if cur_ents:
                prev_ents = cur_ents

        # 4. Portée de la négation
        portee_neg = self._analyser_portee_negation(premisses, question_cible)

        # 5. Thèse dominante
        these_dom = ""
        concess_theses = [c for c in clauses if c.role == "THESE_CONCESSIVE"]
        if concess_theses:
            these_dom = concess_theses[-1].texte
        elif clauses:
            non_q = [c for c in clauses if not c.texte.strip().endswith("?")]
            pool = non_q if non_q else clauses
            best_c = max(pool, key=lambda c: (c.poids_discursif, c.idx))
            these_dom = best_c.texte

        # 6. Comparatifs + DAG transitif + Chaîne causale multi-sauts
        comps = _extract_comparatives(phrases)
        for c in comps:
            relations.append(RelationDiscursive("COMPARAISON", c.haut, c.bas, c.attribut_orig, f"{c.haut} > {c.bas} ({c.axe})"))
        ordre_trans, contra_ordre = _solve_comparative_dag(comps)
        chaine_causale = _build_multihop_causal_chain(relations)

        # 7. Contradictions internes vs conflits de sources (Pilier 4)
        contra_int, conflits_src = _detect_cross_sentence_contradictions(clauses)

        # 8. 14 Pièges / sophismes + présupposés extraits (Pilier 5)
        pieges, presupposes = _detecter_pieges_discursifs(raw, frames)
        modalites = sorted({c.modalite for c in clauses if c.modalite != "FACTUEL"})
        quants = sorted({c.quantificateur for c in clauses if c.quantificateur != "AUCUN"})

        return AnalyseDiscours(
            texte_brut=raw,
            langue=lang,
            phrases=phrases,
            premisses=premisses,
            question_cible=question_cible,
            acte_langage=acte,
            portee_negation=portee_neg,
            clauses=clauses,
            these_dominante=these_dom,
            relations=relations,
            comparaisons=comps,
            ordre_transitif=ordre_trans,
            contradictions_ordre=contra_ordre,
            contradictions_internes=contra_int,
            conflits_sources=conflits_src,
            frames=frames,
            etats_entites=etats_entites,
            transferts_objets=transferts_objets,
            chaine_causale=chaine_causale,
            anaphores=anaphores,
            attributions=attributions,
            presupposes=presupposes,
            pieges=pieges,
            modalites=modalites,
            quantificateurs=quants,
            elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )

    @staticmethod
    def _detecter_acte_langage(q_txt: str, has_premise: bool) -> str:
        low = norm_ascii(q_txt)
        if re.search(r"\b(?:n'est pas|ne sont pas|sauf|excepte|lequel n'est pas|which.*not|except|least likely)\b", low):
            return "SELECTION_EXCEPTION"
        if re.search(r"^(?:pourquoi|quelle? est la cause|cause premiere|cause racine|a cause de quoi|why|what causes|root cause)\b", low):
            return "CAUSALITE_POURQUOI"
        if re.search(r"\b(?:quel est l'effet|quelle? est la consequence|consequence finale|qu'est-ce que .* entraine|provoque|que se passe-t-il|what happens|what is the effect|what is the result)\b", low):
            return "EFFET_CONSEQUENCE"
        if re.search(r"\b(?:qui est le plus|qui est la plus|lequel est le plus|lequel est le moins|plus [a-z]+ que|moins [a-z]+ que|en premier|en dernier|difference entre|compare|who is the (?:tallest|shortest|oldest|youngest|fastest|slowest|first|last)|taller than|older than|faster than)\b", low):
            return "COMPARAISON"
        if re.search(r"^(?:est-ce vrai|c'est vrai|est-ce que|le texte dit-il|selon le texte,?\s+.+\?|is it true|does |do |did |is |are |was |were |can |could |will |has |have )", low) or (
            q_txt.strip().endswith("?") and re.search(r"\b(?:est-il|est-elle|sont-ils|a-t-il|peut-on|s'applique|va-t-il|a-t-elle)\b", low)
        ):
            return "VERIFICATION_VRAI_FAUX"
        if re.search(r"^(?:c'est quoi|qu'est-ce que|definis|definition de|explique|what is)\b", low):
            return "DEFINITION"
        if re.search(r"^(?:comment|par quel mecanisme|how does|how to)\b", low):
            return "MECANISME_COMMENT"
        if re.search(r"^(?:qui\b|who\b)", low):
            return "ACTEUR_QUI"
        if re.search(r"^(?:quand\b|a quel moment|en quelle annee|when\b)", low):
            return "TEMPORALITE_QUAND"
        if re.search(r"^(?:combien|quel montant|quel prix|quelle quantite|how much|how many)\b", low):
            return "QUANTITE_COMBIEN"
        if re.search(r"\b(?:a quelle condition|sous quelle condition|si .+\?|what condition|unless)\b", low):
            return "CONDITION_HYPOTHESE"
        if has_premise and q_txt.strip().endswith("?"):
            return "LECTURE_PASSAGE"
        if q_txt.strip().endswith("?"):
            return "QUESTION_OUVERTE"
        return "ASSERTION"

    @staticmethod
    def _analyser_portee_negation(premisses: List[str], question_cible: str) -> str:
        q_neg, q_dbl = _has_negation(question_cible)
        if q_dbl:
            return "DOUBLE_NEGATION"
        q_low = norm_ascii(question_cible)
        is_target_exc = bool(re.search(
            r"\b(?:n'est pas|ne sont pas|ne fait pas|ne peut pas|sauf|excepte|aucun|jamais|is not|are not|does not|except|least likely)\b",
            q_low,
        ))
        if q_neg and is_target_exc:
            return "NEGATION_CIBLE"
        if any(_has_negation(p)[0] for p in premisses):
            return "NEGATION_PREMISSE"
        if q_neg:
            return "NEGATION_CIBLE"
        return "AFFIRMATIF"

    @staticmethod
    def _resoudre_anaphores_clause(
        clause_txt: str,
        prev_ents: List[Tuple[str, str]],
        phrase_orig: str,
    ) -> Tuple[str, List[Dict[str, str]]]:
        hits: List[Dict[str, str]] = []
        res = clause_txt
        for pat, want_g, pick_last in (
            (r"\b(celui-ci|ce\s+dernier|the\s+latter)\b", "M", True),
            (r"\b(celle-ci|cette\s+derni[eè]re)\b", "F", True),
            (r"\b(celui-l[àa]|le\s+premier|the\s+former)\b", "M", False),
            (r"^\s*(Il)\b", "M", False),
            (r"^\s*(Elle)\b", "F", False),
            (r"^\s*(Ils|Elles|They)\b", "P", False),
            (r"^\s*(He)\b", "M", False),
            (r"^\s*(She)\b", "F", False),
            (r"^\s*(It)\b", "M", False),
        ):
            m = re.search(pat, res)
            if not m:
                continue
            pool = [e for e, g in prev_ents if g == want_g] or [e for e, _ in prev_ents]
            if not pool:
                continue
            ant = pool[-1] if pick_last else pool[0]
            pron = m.group(1)
            res = res[:m.start(1)] + f"{pron} [{ant}]" + res[m.end(1):]
            hits.append({"pronom": pron, "antecedent": ant, "phrase": phrase_orig[:120]})
        return res, hits

    def extraire_question_cible(self, texte: str) -> str:
        ana = self.analyser(texte)
        if len(ana.phrases) >= 2 and ana.question_cible and ana.question_cible != texte.strip():
            return ana.question_cible
        return texte.strip()

    # ------------------------------------------------------------------
    # PILIER 7 : SYNTHÈSE FIDÈLE SANS DÉFORMATION (4 INVARIANTS OR 64)
    # ------------------------------------------------------------------

    def resumer_fidelement(self, texte: str) -> dict:
        ana = self.analyser(texte)
        lines = [f"📝 **Synthèse fidèle (0 token · {ana.elapsed_ms:.1f} ms · 4 invariants respectés)**"]
        if ana.these_dominante:
            lines.append(f"- **Thèse centrale** : {ana.these_dominante}.")
        excs = [r for r in ana.relations if r.type_rel in ("EXCEPTION", "CONDITION_CONSEQUENCE")]
        if excs:
            lines.append("- **Conditions / Exceptions à ne jamais omettre** : " + " ; ".join(r.detail for r in excs[:3]))
        if ana.chaine_causale and len(ana.chaine_causale) >= 2:
            lines.append(f"- **Chaîne causale** : {' → '.join(ana.chaine_causale)}")
        if ana.attributions:
            lines.append("- **Sources citées (non endossées comme faits)** : " + " ; ".join(f"{a['source']} (« {a['propos']} »)" for a in ana.attributions[:3]))
        if ana.modalites:
            lines.append(f"- **Degré de certitude / modalité** : {', '.join(ana.modalites)} (conservé intact).")
        if ana.contradictions_internes or ana.contradictions_ordre:
            lines.append("- **Contradictions détectées** : " + " ; ".join((ana.contradictions_internes + ana.contradictions_ordre)[:2]))
        if ana.conflits_sources:
            lines.append("- **Désaccord entre sources** : " + " ; ".join(ana.conflits_sources[:2]))
        return {
            "mode": "SYNTHESE_FIDELE",
            "synthese": "\n".join(lines),
            "faits": [ana.these_dominante] if ana.these_dominante else [],
            "data": {
                "these_dominante": ana.these_dominante,
                "modalites": ana.modalites,
                "attributions": ana.attributions,
                "contradictions": ana.contradictions_internes + ana.contradictions_ordre,
            },
        }

    # ------------------------------------------------------------------
    # COMPRÉHENSION DE LECTURE ACTIVE (PASSAGE + QUESTION -> ANCRAGE STRICT)
    # ------------------------------------------------------------------

    def comprendre_passage(self, passage: str, question: str) -> ResultatComprehension:
        ap = self.analyser(passage)
        aq = self.analyser(question)
        q_low = norm_ascii(question)
        q_toks = _content_tokens(question)

        # 0. Contradiction comparative cyclique
        if ap.contradictions_ordre and (aq.acte_langage == "COMPARAISON" or ap.comparaisons):
            return ResultatComprehension(
                statut="CONTRADICTION_TEXTE",
                reponse=f"Le passage contient une contradiction logique : {ap.contradictions_ordre[0]}.",
                clause_appui=ap.contradictions_ordre[0],
                confiance=0.98,
                analyse_passage=ap,
                analyse_question=aq,
                explication_logique="Cycle détecté dans le graphe d'ordre comparatif (A > B > ... > A).",
            )

        # 1. Pilier 1 : Rôles sémantiques sur voix passive ("Qui a mangé la souris ?" vs "Qui a été mangé ?")
        if ap.frames and aq.acte_langage == "ACTEUR_QUI":
            for fr in ap.frames:
                if fr.voix != "PASSIF":
                    continue
                act_stem = norm_ascii(fr.action)[:5]
                pat_toks = _content_tokens(fr.patient or "")
                if act_stem and act_stem in q_low:
                    # Question passive ("Qui a été chassé ?") -> Patient ; Question active ("Qui a chassé X ?") -> Agent !
                    q_is_passif = bool(re.search(r"\b(?:a\s+[eé]t[eé]|est|was|were|been)\s+" + re.escape(act_stem), q_low))
                    if q_is_passif and fr.patient:
                        return ResultatComprehension(
                            statut="ROLE_PASSIF",
                            reponse=f"{fr.patient} (patient subissant l'action « {fr.action} »).",
                            clause_appui=fr.phrase,
                            confiance=0.96,
                            analyse_passage=ap,
                            analyse_question=aq,
                            explication_logique="Analyse des rôles sémantiques sur voix passive (Patient = sujet grammatical).",
                        )
                    elif (not q_is_passif) and (not pat_toks or (q_toks & pat_toks)):
                        if fr.agent:
                            return ResultatComprehension(
                                statut="ROLE_PASSIF",
                                reponse=f"{fr.agent} (agent réel de l'action « {fr.action} », formulée au passif dans le texte).",
                                clause_appui=fr.phrase,
                                confiance=0.97,
                                analyse_passage=ap,
                                analyse_question=aq,
                                explication_logique=f"Inversion passive résolue : Agent={fr.agent}, Action={fr.action}, Patient={fr.patient}.",
                            )
                        else:
                            return ResultatComprehension(
                                statut="NON_MENTIONNE",
                                reponse=f"Le texte utilise une voix passive sans complément d'agent (« {fr.phrase} ») : l'auteur de l'action n'est pas nommé.",
                                clause_appui=fr.phrase,
                                confiance=0.90,
                                analyse_passage=ap,
                                analyse_question=aq,
                                explication_logique="Effacement d'agent détecté sur voix passive.",
                            )

        # 2. Pilier 2A : Transferts de possession ("Qui a le livre à la fin / au début ?")
        if ap.transferts_objets and (aq.acte_langage == "ACTEUR_QUI" or re.search(r"\b(qui a|qui detient|qui possede|who has|who owns|qui avait)\b", q_low)):
            for obj, hist in ap.transferts_objets.items():
                if not hist:
                    continue
                if (_content_tokens(obj) & q_toks) or len(ap.transferts_objets) == 1:
                    chaine = " → ".join([hist[0].source] + [h.cible for h in hist])
                    if re.search(r"\b(debut|depart|initial|avant|avait|originally|first|initially|had)\b", q_low):
                        ans_who = hist[0].source
                        pos_lbl = "au départ"
                    else:
                        ans_who = hist[-1].cible
                        pos_lbl = "à la fin"
                    return ResultatComprehension(
                        statut="TRANSFERT_POSSESSION",
                        reponse=f"{ans_who} détient {obj} {pos_lbl} (chaîne de transferts : {chaine}).",
                        clause_appui=hist[-1].phrase,
                        confiance=0.97,
                        analyse_passage=ap,
                        analyse_question=aq,
                        explication_logique=f"Suivi orienté sur {len(hist)} transfert(s) de possession.",
                    )

        # 3. Pilier 2B : Suivi d'état dynamique ("Quel est l'état final / initial de la porte ?" ou vérification d'état)
        if ap.etats_entites and re.search(r"\b(etat|ouvert|ouverte|ferme|fermee|verrouille|verrouillee|allume|eteint|plein|vide|casse|repare|final|actuel|initial|debut|fin|now|finally|initially|open|closed|locked|state)\b", q_low):
            for ent, hist in ap.etats_entites.items():
                if not hist:
                    continue
                if (_content_tokens(ent) & q_toks) or len(ap.etats_entites) == 1:
                    want_init = bool(re.search(r"\b(initial|debut|depart|au debut|etait|initially|first|originally|was)\b", q_low)) and not bool(re.search(r"\b(final|fin|actuel|maintenant|now|finally|end)\b", q_low))
                    target_tr = hist[0] if want_init else hist[-1]
                    traj = " → ".join(h.etat for h in hist)
                    if aq.acte_langage == "VERIFICATION_VRAI_FAUX":
                        q_state_toks = _content_tokens(question)
                        st_match = norm_ascii(target_tr.etat)[:5] in q_low
                        return ResultatComprehension(
                            statut="VERIF_CONFIRME" if st_match else "VERIF_REFUTE",
                            reponse=(
                                f"{'Oui' if st_match else 'Non'}, {'au début' if want_init else 'à la fin'} {ent} est « {target_tr.etat} » "
                                f"(évolution : {traj})."
                            ),
                            clause_appui=target_tr.phrase,
                            confiance=0.96,
                            analyse_passage=ap,
                            analyse_question=aq,
                            explication_logique=f"Suivi d'état chronologique sur {len(hist)} transition(s) ({traj}).",
                        )
                    return ResultatComprehension(
                        statut="SUIVI_ETAT",
                        reponse=f"{'Au début' if want_init else 'À la fin'}, {ent} est « {target_tr.etat} » (évolution : {traj}).",
                        clause_appui=target_tr.phrase,
                        confiance=0.96,
                        analyse_passage=ap,
                        analyse_question=aq,
                        explication_logique=f"Suivi d'état narratif ({traj}).",
                    )

        # 4. Pilier 3A : Modus Ponens / Modus Tollens / Seuils numériques / Priorité d'exception
        rule_inf = _try_logical_rule_inference(ap, aq, question)
        if rule_inf is not None:
            return rule_inf

        # 5. DAG comparatif transitif
        if ap.ordre_transitif:
            comp_res = self._repondre_question_comparative(ap, aq, question)
            if comp_res is not None:
                return comp_res

        # 6. Pilier 3B : Causalité multi-sauts (cause racine vs cause immédiate, conséquence finale vs directe)
        causal_rels = [r for r in ap.relations if r.type_rel == "CAUSE_EFFET"]
        if aq.acte_langage == "CAUSALITE_POURQUOI" and causal_rels:
            if len(ap.chaine_causale) >= 3 and re.search(r"\b(premiere|racine|initiale|origine|root|initial|underlying|origin)\b", q_low):
                return ResultatComprehension(
                    statut="INFERENCE_CAUSALE",
                    reponse=f"Cause racine (multi-sauts) : {ap.chaine_causale[0]} (chaîne : {' → '.join(ap.chaine_causale)}).",
                    clause_appui=" → ".join(ap.chaine_causale),
                    confiance=0.95,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique=f"Remontée complète d'une chaîne causale de {len(ap.chaine_causale)} maillons.",
                )
            best_r = max(causal_rels, key=lambda r: len(q_toks & _content_tokens(r.cible)))
            ov = len(q_toks & _content_tokens(best_r.cible))
            if ov >= 1 or len(causal_rels) == 1:
                return ResultatComprehension(
                    statut="FAIT_EXPLICITE",
                    reponse=f"Cause identifiée dans le texte ({best_r.marqueur}) : {best_r.source}.",
                    clause_appui=f"{best_r.source} --[{best_r.marqueur}]--> {best_r.cible}",
                    confiance=0.92,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Relation causale orientée extraite (Cause -> Effet).",
                )

        eff_rels = [r for r in ap.relations if r.type_rel in ("CAUSE_EFFET", "CONDITION_CONSEQUENCE")]
        if aq.acte_langage == "EFFET_CONSEQUENCE" and eff_rels:
            if len(ap.chaine_causale) >= 3 and re.search(r"\b(finale|final|ultime|au bout|end|ultimate)\b", q_low):
                return ResultatComprehension(
                    statut="INFERENCE_CAUSALE",
                    reponse=f"Conséquence finale (multi-sauts) : {ap.chaine_causale[-1]} (chaîne : {' → '.join(ap.chaine_causale)}).",
                    clause_appui=" → ".join(ap.chaine_causale),
                    confiance=0.95,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique=f"Descente complète d'une chaîne causale de {len(ap.chaine_causale)} maillons.",
                )
            best_r = max(eff_rels, key=lambda r: len(q_toks & _content_tokens(r.source)))
            ov = len(q_toks & _content_tokens(best_r.source))
            if ov >= 1 or len(eff_rels) == 1:
                return ResultatComprehension(
                    statut="FAIT_EXPLICITE",
                    reponse=f"Conséquence identifiée dans le texte ({best_r.marqueur}) : {best_r.cible}.",
                    clause_appui=f"{best_r.source} --[{best_r.marqueur}]--> {best_r.cible}",
                    confiance=0.92,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Relation cause/condition -> conséquence extraite.",
                )

        # 7. Condition / Exception explicite
        cond_rels = [r for r in ap.relations if r.type_rel in ("CONDITION_CONSEQUENCE", "EXCEPTION")]
        if (aq.acte_langage in ("CONDITION_HYPOTHESE", "SELECTION_EXCEPTION") or re.search(r"\b(condition|exception|sauf|annule)\b", q_low)) and cond_rels:
            best_r = max(cond_rels, key=lambda r: len(q_toks & (_content_tokens(r.source) | _content_tokens(r.cible))))
            return ResultatComprehension(
                statut="FAIT_EXPLICITE",
                reponse=f"Condition / exception du texte ({best_r.marqueur}) : {best_r.source}.",
                clause_appui=best_r.detail,
                confiance=0.90,
                analyse_passage=ap,
                analyse_question=aq,
                explication_logique=f"Connecteur {best_r.type_rel} identifié.",
            )

        # 8. Scoring fin des clauses (avec résolution anaphorique + pondération concessive + type de réponse)
        scored_clauses: List[Tuple[float, float, ClauseDiscours]] = []
        for cl in ap.clauses:
            cl_toks = _content_tokens(cl.texte_resolu)
            if not cl_toks or not q_toks:
                continue
            inter = q_toks & cl_toks
            cov_q = len(inter) / float(max(1, len(q_toks)))
            type_bonus = 0.0
            if aq.acte_langage == "TEMPORALITE_QUAND" and re.search(r"\b(?:\d{4}|janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|hier|demain|avant|apres|\d+\s*(?:h|heures?|jours?|mois|ans?))\b", norm_ascii(cl.texte)):
                type_bonus = 0.25
            elif aq.acte_langage == "QUANTITE_COMBIEN" and re.search(r"\b\d+(?:[.,]\d+)?\s*(?:%|dollars?|\$|euros?|km|m|kg|g|heures?|jours?|ans?|personnes?|fois)?\b", norm_ascii(cl.texte)):
                type_bonus = 0.25
            elif aq.acte_langage == "ACTEUR_QUI" and cl.sujet_saillant:
                type_bonus = 0.15
            score = (cov_q + type_bonus) * cl.poids_discursif
            scored_clauses.append((score, cov_q, cl))

        scored_clauses.sort(key=lambda x: (-x[0], -x[1]))

        if not scored_clauses or scored_clauses[0][1] < 0.28:
            return ResultatComprehension(
                statut="NON_MENTIONNE",
                reponse="Cette information n'est pas mentionnée dans le passage fourni (je n'invente rien hors du texte).",
                clause_appui="",
                confiance=0.0,
                analyse_passage=ap,
                analyse_question=aq,
                explication_logique="Recouvrement lexical insuffisant (< 28 %) sur l'ensemble des clauses du passage.",
            )

        best_score, best_cov, best_cl = scored_clauses[0]

        # Garde d'entité propre absente du passage
        q_nums = set(re.findall(r"\b\d{2,}\b", question))
        p_nums = set(re.findall(r"\b\d{2,}\b", passage))
        q_proper = {norm_ascii(e) for e, _ in _extract_entities(question) if e[0].isupper()}
        p_norm_all = norm_ascii(passage)
        missing_proper = [e for e in q_proper if e not in p_norm_all and len(e) >= 4]
        if missing_proper and aq.acte_langage != "VERIFICATION_VRAI_FAUX":
            return ResultatComprehension(
                statut="NON_MENTIONNE",
                reponse=f"Le passage ne mentionne pas « {', '.join(missing_proper)} » — impossible de répondre sans inventer hors du texte.",
                clause_appui="",
                confiance=0.0,
                analyse_passage=ap,
                analyse_question=aq,
                explication_logique="Entité nommée absente du texte source.",
            )

        # 9. Mode Vérification Vrai / Faux sur le texte (exclusivité, entité substituée, concession, nombre, polarité, polyphonie, modalité)
        if aq.acte_langage == "VERIFICATION_VRAI_FAUX":
            # A0. Substitution d'entité propre ou clause d'exclusivité ("Seul X fait Y" vs "Z fait-il Y ?")
            if missing_proper:
                is_excl = bool(re.search(r"\b(?:seul|seule|seuls|seules|uniquement|seulement|exclusivement|only|solely|exclusively)\b", norm_ascii(best_cl.texte)))
                if is_excl or (best_cl.sujet_saillant and best_cov >= 0.40):
                    return ResultatComprehension(
                        statut="VERIF_REFUTE",
                        reponse=(
                            f"Non, le texte ne mentionne pas « {', '.join(missing_proper)} » pour cela — "
                            f"il attribue plutôt ce fait à : « {best_cl.texte} »."
                        ),
                        clause_appui=best_cl.texte,
                        confiance=0.88,
                        analyse_passage=ap,
                        analyse_question=aq,
                        explication_logique="Substitution d'entité propre ou clause d'exclusivité contredite.",
                    )
            if best_cl.role == "CONCEDEE":
                these_pair = [c for c in ap.clauses if c.phrase_idx == best_cl.phrase_idx and c.role == "THESE_CONCESSIVE"]
                if these_pair:
                    return ResultatComprehension(
                        statut="VERIF_NUANCE_CONCESSION",
                        reponse=(
                            f"Nuance importante (structure concessive « {best_cl.connecteur} ») : "
                            f"le texte concède « {best_cl.texte} », MAIS sa thèse principale est : « {these_pair[0].texte} »."
                        ),
                        clause_appui=f"{best_cl.texte} [{best_cl.connecteur}] {these_pair[0].texte}",
                        confiance=round(min(0.95, best_cov + 0.25), 2),
                        analyse_passage=ap,
                        analyse_question=aq,
                        explication_logique="Piège de concession détecté : l'énoncé reprend la clause concédée plutôt que la thèse dominante.",
                    )
            if q_nums and p_nums and not (q_nums & p_nums):
                return ResultatComprehension(
                    statut="VERIF_REFUTE",
                    reponse=f"Non, le texte donne une valeur différente : « {best_cl.texte} ».",
                    clause_appui=best_cl.texte,
                    confiance=0.88,
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique=f"Écart numérique entre la question ({sorted(q_nums)}) et le passage ({sorted(p_nums)}).",
                )
            q_neg, _ = _has_negation(question)
            antonym_flip = _has_antonym_conflict(best_cl.texte, question)
            polarity_flip = (q_neg != best_cl.negatif) ^ antonym_flip
            if polarity_flip:
                return ResultatComprehension(
                    statut="VERIF_REFUTE",
                    reponse=f"Non, le texte affirme l'inverse : « {best_cl.texte} ».",
                    clause_appui=best_cl.texte,
                    confiance=round(min(0.94, best_cov + 0.2), 2),
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Inversion de polarité (négation ou antonyme) entre la question et la clause d'appui.",
                )
            if best_cl.attribution:
                src_attr = best_cl.attribution.strip()
                de_src = f"du {src_attr[3:]}" if src_attr.lower().startswith("le ") else f"de {src_attr}"
                return ResultatComprehension(
                    statut="DISCOURS_RAPPORTE",
                    reponse=(
                        f"Précision d'énonciation : le texte n'établit pas cela comme un fait confirmé, "
                        f"il rapporte seulement l'affirmation {de_src} (« {best_cl.texte} »)."
                    ),
                    clause_appui=f"[{best_cl.attribution}] {best_cl.texte}",
                    confiance=round(min(0.94, best_cov + 0.2), 2),
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Polyphonie / discours rapporté détecté.",
                )
            if best_cl.modalite == "HYPOTHESE" and aq.clauses and aq.clauses[0].modalite == "FACTUEL":
                return ResultatComprehension(
                    statut="VERIF_NUANCE_CONCESSION",
                    reponse=f"Attention à la modalité : le texte ne l'affirme pas comme certain, il formule seulement une hypothèse (« {best_cl.texte} »).",
                    clause_appui=best_cl.texte,
                    confiance=round(min(0.90, best_cov + 0.15), 2),
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Écart de modalité épistémique (hypothèse vs fait certain).",
                )
            return ResultatComprehension(
                statut="VERIF_CONFIRME",
                reponse=f"Oui, d'après le passage : « {best_cl.texte} ».",
                clause_appui=best_cl.texte,
                confiance=round(min(0.95, best_cov + 0.2), 2),
                analyse_passage=ap,
                analyse_question=aq,
                explication_logique="Accord de contenu et de polarité avec la clause source.",
            )

        # 10. Réponse factuelle ciblée
        if best_cl.attribution:
            st = "DISCOURS_RAPPORTE"
            rep = f"Selon {best_cl.attribution} (discours rapporté dans le texte) : {best_cl.texte}."
        elif best_cl.role == "THESE_CONCESSIVE":
            st = "THESE_APRES_CONCESSION"
            rep = f"Thèse retenue dans le texte (après « {best_cl.connecteur} ») : {best_cl.texte}."
        else:
            st = "FAIT_EXPLICITE"
            rep = f"D'après le passage : {best_cl.texte}."
            if best_cl.texte_resolu != best_cl.texte:
                rep += f" (référence résolue : {best_cl.texte_resolu})"

        return ResultatComprehension(
            statut=st,
            reponse=rep,
            clause_appui=best_cl.texte,
            confiance=round(min(0.95, best_score), 2),
            analyse_passage=ap,
            analyse_question=aq,
            explication_logique=f"Clause #{best_cl.idx} ({best_cl.role}, couverture={best_cov:.0%}).",
        )

    def _repondre_question_comparative(
        self,
        ap: AnalyseDiscours,
        aq: AnalyseDiscours,
        question: str,
    ) -> Optional[ResultatComprehension]:
        ql = norm_ascii(question)
        target_axe: Optional[str] = None
        want_dir = 0

        m_sup = re.search(
            r"\b(?:le|la|les)?\s*(plus|moins)\s+([a-z]+)\b|\b(en\s+premier|premier|premiere|en\s+dernier|dernier|derniere|"
            r"tallest|shortest|biggest|smallest|oldest|youngest|fastest|slowest|cheapest|heaviest|lightest|strongest|weakest|first|last)\b",
            ql,
        )
        if m_sup:
            if m_sup.group(1) and m_sup.group(2):
                adj = m_sup.group(2)
                if adj in _COMP_AXES:
                    target_axe, pol = _COMP_AXES[adj]
                    want_dir = (+1 if m_sup.group(1) == "plus" else -1) * pol
                elif adj in ap.ordre_transitif:
                    target_axe = adj
                    want_dir = +1 if m_sup.group(1) == "plus" else -1
            elif m_sup.group(3):
                w = m_sup.group(3).replace("en ", "")
                sup_map = {
                    "premier": ("ordre_temps", +1), "premiere": ("ordre_temps", +1), "first": ("ordre_temps", +1),
                    "dernier": ("ordre_temps", -1), "derniere": ("ordre_temps", -1), "last": ("ordre_temps", -1),
                    "tallest": ("taille", +1), "biggest": ("taille", +1), "shortest": ("taille", -1), "smallest": ("taille", -1),
                    "oldest": ("age", +1), "youngest": ("age", -1), "fastest": ("vitesse", +1), "slowest": ("vitesse", -1),
                    "cheapest": ("prix", -1), "heaviest": ("poids", +1), "lightest": ("poids", -1),
                    "strongest": ("force", +1), "weakest": ("force", -1),
                }
                if w in sup_map:
                    target_axe, want_dir = sup_map[w]

        if target_axe is None and len(ap.ordre_transitif) == 1:
            only_axe = next(iter(ap.ordre_transitif.keys()))
            if re.search(r"\b(plus|moins|premier|dernier|ordre|classement|avant|apres|qui est)\b", ql):
                target_axe = only_axe
                if want_dir == 0:
                    want_dir = -1 if re.search(r"\b(moins|petit|petite|lent|jeune|dernier|derniere|apres|leger|faible|court)\b", ql) else +1

        if target_axe is None or target_axe not in ap.ordre_transitif:
            return None

        ranking = ap.ordre_transitif[target_axe]
        if len(ranking) < 2:
            return None
        chaine_str = " > ".join(ranking)

        present = [(ranking.index(ent), ent) for ent in ranking if re.search(rf"\b{re.escape(norm_ascii(ent))}\b", ql)]
        if len(present) == 2 and re.search(r"\b(que|qu'|avant|apres|than|before|after)\b", ql):
            pos_in_q = sorted(present, key=lambda pair: ql.find(norm_ascii(pair[1])))
            ent_a, ent_b = pos_in_q[0][1], pos_in_q[1][1]
            idx_a, idx_b = pos_in_q[0][0], pos_in_q[1][0]
            if want_dir == 0:
                want_dir = -1 if re.search(r"\b(moins|apres|after|smaller|shorter|slower|younger)\b", ql) else +1
            is_true = (idx_a < idx_b) if want_dir > 0 else (idx_a > idx_b)
            verdict = "Oui" if is_true else "Non, c'est l'inverse"
            return ResultatComprehension(
                statut="INFERENCE_TRANSITIVE" if abs(idx_a - idx_b) >= 2 else ("VERIF_CONFIRME" if is_true else "VERIF_REFUTE"),
                reponse=f"{verdict} (par ordre transitif sur « {target_axe} » : {chaine_str}).",
                clause_appui=f"Chaîne d'ordre déduite ({target_axe}) : {chaine_str}",
                confiance=0.98,
                analyse_passage=ap,
                analyse_question=aq,
                explication_logique=f"Fermeture transitive sur {len(ap.comparaisons)} relations comparatives.",
            )

        if want_dir != 0:
            winner = ranking[0] if want_dir > 0 else ranking[-1]
            label = "sommet (maximum)" if want_dir > 0 else "base (minimum)"
            return ResultatComprehension(
                statut="INFERENCE_TRANSITIVE",
                reponse=f"{winner} ({label} de la chaîne d'ordre sur « {target_axe} » : {chaine_str}).",
                clause_appui=f"Chaîne d'ordre ({target_axe}) : {chaine_str}",
                confiance=0.98,
                analyse_passage=ap,
                analyse_question=aq,
                explication_logique=f"Tri topologique exact sur le DAG comparatif ({len(ranking)} entités).",
            )
        return None

    # ------------------------------------------------------------------
    # INTERFACE PIPELINE : ROUTAGE NATUREL 0-TOKEN (V2 MAX)
    # ------------------------------------------------------------------

    def executer(self, requete: str) -> Optional[dict]:
        raw = (requete or "").strip()
        if not raw:
            return None

        # 1. Compréhension de Lecture explicite : "Texte : <P> Question : <Q>"
        m_pq = re.match(
            r"^(?:lis\s+(?:ce\s+)?(?:texte|passage)\s*[:\-]?\s*|d'apr[eè]s\s+(?:ce\s+)?(?:texte|passage)\s*[:\-]?\s*|selon\s+(?:ce\s+)?(?:texte|passage)\s*[:\-]?\s*|texte\s*[:\-]\s*|passage\s*[:\-]\s*)(.+?)\s+(?:question\s*[:\-]\s*)(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_pq:
            rc = self.comprendre_passage(m_pq.group(1).strip(), m_pq.group(2).strip())
            return self._format_comprehension(rc)

        # 1B. "D'après ce texte : <P1>. <P2>. <Question ?>"
        m_p_auto = re.match(
            r"^(?:d'apr[eè]s\s+ce\s+(?:texte|passage)|selon\s+ce\s+(?:texte|passage)|lis\s+ce\s+(?:texte|passage)|comprends\s+ce\s+(?:texte|passage))\s*[:\-]\s*(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_p_auto:
            corps = m_p_auto.group(1).strip()
            sents = _split_sentences(corps)
            if len(sents) >= 2 and sents[-1].endswith("?"):
                return self._format_comprehension(self.comprendre_passage(" ".join(sents[:-1]), sents[-1]))
            return self._format_analyse(self.analyser(corps), mode="ANALYSE_DISCOURS")

        # 2. Synthèse fidèle ("Résume ce texte : <T>" / "Fais une synthèse fidèle de : <T>")
        m_res = re.match(
            r"^(?:r[eé]sume(?:r)?\s+(?:fid[eè]lement\s+)?(?:ce\s+texte|ce\s+passage|cet\s+article|ce\s+discours)|fais\s+une\s+synth[eè]se\s+fid[eè]le\s+de)\s*[:\-]\s*(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_res:
            return self.resumer_fidelement(m_res.group(1).strip())

        # 3. Audit de Sophismes / Présupposés / Contradictions
        m_soph = re.match(
            r"^(?:quels?\s+(?:sont\s+)?(?:les\s+)?(?:sophismes?|pr[eé]suppos[eé]s?|pi[eè]ges?|biais|contradictions?)|d[eé]tecte\s+(?:les\s+)?(?:sophismes?|pr[eé]suppos[eé]s?|biais|contradictions?)|y\s+a-t-il\s+(?:un|une|des)\s+(?:sophismes?|pr[eé]suppos[eé]s?|pi[eè]ges?|biais|contradictions?))\s*(?:dans|de)?\s*[:\-]?\s*(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_soph:
            return self._format_analyse(self.analyser(m_soph.group(1).strip(" «»\"'")), mode="AUDIT_SOPHISMES")

        # 4. Analyse du Discours explicite
        m_ana = re.match(
            r"^(?:analyse(?:r)?\s+(?:ce\s+|cet\s+|le\s+|l')?(?:discours|[eé]nonc[eé]|texte|argument|message|contrat|clause)|d[eé]compose(?:r)?\s+(?:ce\s+|cet\s+)?(?:discours|[eé]nonc[eé]|texte|question)|comprends\s+(?:cet\s+|ce\s+)?(?:[eé]nonc[eé]|discours))\s*[:\-]\s*(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_ana:
            return self._format_analyse(self.analyser(m_ana.group(1).strip(" «»\"'")), mode="ANALYSE_DISCOURS")

        # 5. Déclenchement automatique sur mini-scénario logique autonome multi-phrases terminé par '?'
        #    (chaîne comparative >= 2, transfert d'objet, suivi d'état >= 2, ou règle conditionnelle + fait concret)
        sents = _split_sentences(raw)
        if len(sents) >= 2 and sents[-1].endswith("?"):
            passage_cand = " ".join(sents[:-1])
            q_cand = sents[-1]
            ap_cand = self.analyser(passage_cand)
            has_structured_puzzle = (
                len(ap_cand.comparaisons) >= 2
                or bool(ap_cand.contradictions_ordre)
                or any(len(v) >= 2 for v in ap_cand.etats_entites.values())
                or bool(ap_cand.transferts_objets)
                or (
                    any(r.type_rel in ("CONDITION_CONSEQUENCE", "EXCEPTION") for r in ap_cand.relations)
                    and len(sents) >= 3
                )
            )
            if has_structured_puzzle:
                rc = self.comprendre_passage(passage_cand, q_cand)
                if rc.statut in (
                    "INFERENCE_TRANSITIVE", "CONTRADICTION_TEXTE", "MODUS_PONENS", "MODUS_TOLLENS",
                    "EXCEPTION_APPLIQUEE", "SUIVI_ETAT", "TRANSFERT_POSSESSION", "ROLE_PASSIF",
                    "INFERENCE_CAUSALE", "VERIF_CONFIRME", "VERIF_REFUTE",
                ):
                    return self._format_comprehension(rc)

        return None

    def _format_comprehension(self, rc: ResultatComprehension) -> dict:
        lines = [
            f"📖 **Compréhension de lecture V2 (0 token · {rc.statut})**",
            f"**Réponse** : {rc.reponse}",
        ]
        if rc.clause_appui:
            lines.append(f"**Ancrage dans le texte** : « {rc.clause_appui} »")
        if rc.explication_logique:
            lines.append(f"**Mécanisme discursif** : {rc.explication_logique}")
        if rc.analyse_passage.anaphores:
            ana_s = ", ".join(f"{a['pronom']} → {a['antecedent']}" for a in rc.analyse_passage.anaphores[:3])
            lines.append(f"**Anaphores résolues** : {ana_s}")
        if rc.analyse_passage.attributions:
            att_s = ", ".join(a["source"] for a in rc.analyse_passage.attributions[:3])
            lines.append(f"**Polyphonie / sources citées** : {att_s}")
        return {
            "mode": f"COMPREHENSION/{rc.statut}",
            "synthese": "\n".join(lines),
            "faits": [rc.reponse, rc.clause_appui] if rc.clause_appui else [rc.reponse],
            "data": {
                "statut": rc.statut,
                "confiance": rc.confiance,
                "clause_appui": rc.clause_appui,
                "ordre_transitif": rc.analyse_passage.ordre_transitif,
                "chaine_causale": rc.analyse_passage.chaine_causale,
                "anaphores": rc.analyse_passage.anaphores,
            },
        }

    def _format_analyse(self, ana: AnalyseDiscours, mode: str) -> dict:
        lines = [
            f"🔎 **Analyse du discours V2 (0 token · {ana.elapsed_ms:.1f} ms · langue={ana.langue.upper()})**",
            f"- **Acte de langage / Intention** : `{ana.acte_langage}` | **Portée négation** : `{ana.portee_negation}`",
        ]
        if ana.premisses:
            lines.append(f"- **Thème (prémisse)** : {' '.join(ana.premisses)[:180]}")
            lines.append(f"- **Rhème (question cible)** : {ana.question_cible}")
        if ana.these_dominante:
            lines.append(f"- **Thèse dominante retenue** : « {ana.these_dominante} »")
        if ana.relations:
            rel_s = " ; ".join(f"[{r.type_rel} / {r.marqueur}] {r.source} → {r.cible}" for r in ana.relations[:4])
            lines.append(f"- **Relations logiques** : {rel_s}")
        if ana.chaine_causale and len(ana.chaine_causale) >= 3:
            lines.append(f"- **Chaîne causale multi-sauts** : {' → '.join(ana.chaine_causale)}")
        if ana.ordre_transitif:
            ord_s = " ; ".join(f"{ax}: {' > '.join(rk)}" for ax, rk in ana.ordre_transitif.items())
            lines.append(f"- **Ordre comparatif déduit** : {ord_s}")
        if ana.frames:
            fr_s = " ; ".join(
                f"{f.voix}(agent={f.agent or 'EFFACÉ'}, action={f.action}, patient={f.patient})"
                for f in ana.frames[:3]
            )
            lines.append(f"- **Rôles sémantiques** : {fr_s}")
        if ana.etats_entites:
            et_s = " ; ".join(f"{e}: {' → '.join(t.etat for t in h)}" for e, h in list(ana.etats_entites.items())[:3])
            lines.append(f"- **Suivi d'état narratif** : {et_s}")
        if ana.transferts_objets:
            tr_s = " ; ".join(f"{o}: {' → '.join([h[0].source] + [x.cible for x in h])}" for o, h in list(ana.transferts_objets.items())[:3])
            lines.append(f"- **Transferts de possession** : {tr_s}")
        if ana.contradictions_ordre or ana.contradictions_internes:
            lines.append("- **Contradictions internes** : " + " ; ".join((ana.contradictions_ordre + ana.contradictions_internes)[:3]))
        if ana.conflits_sources:
            lines.append("- **Conflit entre sources (polyphonie)** : " + " ; ".join(ana.conflits_sources[:3]))
        if ana.attributions:
            att_s = "; ".join(f"{a['source']} → « {a['propos']} »" for a in ana.attributions[:3])
            lines.append(f"- **Discours rapporté (polyphonie)** : {att_s}")
        if ana.anaphores:
            ana_s = ", ".join(f"{a['pronom']} → {a['antecedent']}" for a in ana.anaphores[:3])
            lines.append(f"- **Chaîne anaphorique** : {ana_s}")
        if ana.presupposes:
            lines.append(f"- **Présupposés extraits** : {' ; '.join(ana.presupposes[:3])}")
        if ana.modalites or ana.quantificateurs:
            lines.append(f"- **Modalité / Quantificateurs** : modalité={ana.modalites or ['FACTUEL']} | quantificateurs={ana.quantificateurs or ['AUCUN']}")
        if ana.pieges:
            lines.append(f"- **Pièges / Présupposés / Sophismes détectés ({len(ana.pieges)})** :")
            for pg in ana.pieges:
                extra = f" [Présupposé : {pg.presuppose_extrait}]" if pg.presuppose_extrait else ""
                lines.append(f"  • `{pg.type_piege}` : {pg.explication}{extra} *(Parade : {pg.parade})*")
        elif mode == "AUDIT_SOPHISMES":
            lines.append("- **Pièges / Sophismes** : aucun sophisme rhétorique manifeste détecté dans cet énoncé.")

        faits = [f"Acte={ana.acte_langage}", f"Négation={ana.portee_negation}"]
        if ana.these_dominante:
            faits.append(f"Thèse: {ana.these_dominante}")
        if ana.pieges:
            faits.extend(f"{p.type_piege}: {p.explication}" for p in ana.pieges[:3])
        if ana.contradictions_internes or ana.contradictions_ordre:
            faits.extend((ana.contradictions_internes + ana.contradictions_ordre)[:2])

        return {
            "mode": mode,
            "synthese": "\n".join(lines),
            "faits": faits,
            "data": {
                "acte_langage": ana.acte_langage,
                "portee_negation": ana.portee_negation,
                "these_dominante": ana.these_dominante,
                "nb_clauses": len(ana.clauses),
                "relations": [(r.type_rel, r.marqueur, r.source, r.cible) for r in ana.relations],
                "chaine_causale": ana.chaine_causale,
                "ordre_transitif": ana.ordre_transitif,
                "contradictions": ana.contradictions_ordre + ana.contradictions_internes,
                "conflits_sources": ana.conflits_sources,
                "presupposes": ana.presupposes,
                "pieges": [p.type_piege for p in ana.pieges],
            },
        }
