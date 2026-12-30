#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Organe de Compréhension d'Énoncés & Analyse du Discours — 100 % 0-Token (FR + EN).

Capacité générale (indépendante de tout benchmark) :
  1. Segmentation en phrases et clauses discursives (connecteurs orientés cause, effet,
     concession/thèse dominante, condition, exception, temporalité, opposition).
  2. Partition Thème (prémisse/contexte) vs Rhème (question cible / focus).
  3. Détection de l'Acte de Langage / Intention pragmatique (définir, expliquer cause,
     mécanisme, vérifier, comparer, sélectionner par exception, lire un passage, critiquer).
  4. Portée exacte de la négation (AFFIRMATIF | NEGATION_PREMISSE | NEGATION_CIBLE | DOUBLE_NEGATION).
  5. Polyphonie & Discours rapporté (« selon X », « d'après Y », « Z prétend que »).
  6. Modalité épistémique/déontique & Quantificateurs (universel vs partiel).
  7. Graphe comparatif orienté (DAG) & déduction transitive exacte (A > B, B > C => A > C)
     + détection automatique des contradictions cycliques (A > B > C > A).
  8. Résolution légère d'anaphores (il/elle/celui-ci/ce dernier/he/she/it) entre phrases.
  9. Détecteur de présupposés cachés, questions chargées et sophismes discursifs.
 10. Compréhension de lecture active ancrée sur le texte (`comprendre_passage`), avec statut
     épistémique explicite (FAIT_EXPLICITE, INFERENCE_TRANSITIVE, THESE_APRES_CONCESSION,
     DISCOURS_RAPPORTE, NON_MENTIONNE -> zéro hallucination hors-texte).
"""

from __future__ import annotations

import collections
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii


# ==============================================================================
# 1. STRUCTURES DE DONNÉES DISCURSIVES
# ==============================================================================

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
    anaphores: List[Dict[str, str]]
    attributions: List[Dict[str, str]]
    pieges: List[PiegeDiscursif]
    modalites: List[str]
    quantificateurs: List[str]
    elapsed_ms: float = 0.0


@dataclass
class ResultatComprehension:
    statut: str                       # FAIT_EXPLICITE | INFERENCE_TRANSITIVE | THESE_APRES_CONCESSION | DISCOURS_RAPPORTE | VERIF_CONFIRME | VERIF_REFUTE | VERIF_NUANCE_CONCESSION | CONTRADICTION_TEXTE | NON_MENTIONNE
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
    "ce", "cet", "cette", "ces", "ca", "cela", "qui", "que", "quoi", "dont", "ou", "par", "pour",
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
    ({"augmente", "augmenter", "monte", "monter", "hausse", "grimpe", "croit", "increases", "rises", "higher"},
     {"diminue", "diminuer", "baisse", "baisser", "chute", "descend", "reduit", "decreases", "falls", "drops", "lower"}),
    ({"ouvert", "ouverte", "ouvre", "ouvrir", "open", "opens"},
     {"ferme", "fermee", "fermer", "clos", "close", "closes", "closed"}),
    ({"autorise", "autorisee", "permis", "permise", "accepte", "allowed", "permitted"},
     {"interdit", "interdite", "refuse", "bloque", "prohibited", "forbidden", "banned"}),
    ({"reussit", "succes", "fonctionne", "marche", "efficace", "succeeds", "works", "effective"},
     {"echoue", "echec", "panne", "rate", "inefficace", "fails", "ineffective"}),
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
    ({"possible", "faisable"},
     {"impossible", "infaisable"}),
)

# Axes comparatifs unifiés (synonymes + antonymes pliés sur le même axe orienté `haut > bas`)
_COMP_AXES: Dict[str, Tuple[str, int]] = {
    # Taille / hauteur (+1 = plus grand/haut)
    "grand": ("taille", +1), "grande": ("taille", +1), "grands": ("taille", +1), "grandes": ("taille", +1),
    "haut": ("taille", +1), "haute": ("taille", +1), "tall": ("taille", +1), "taller": ("taille", +1),
    "big": ("taille", +1), "bigger": ("taille", +1), "large": ("taille", +1), "larger": ("taille", +1),
    "petit": ("taille", -1), "petite": ("taille", -1), "petits": ("taille", -1), "petites": ("taille", -1),
    "bas": ("taille", -1), "basse": ("taille", -1), "short": ("taille", -1), "shorter": ("taille", -1),
    "small": ("taille", -1), "smaller": ("taille", -1),
    # Âge (+1 = plus vieux / âgé)
    "vieux": ("age", +1), "vieille": ("age", +1), "age": ("age", +1), "agee": ("age", +1),
    "aine": ("age", +1), "ainee": ("age", +1), "old": ("age", +1), "older": ("age", +1),
    "jeune": ("age", -1), "jeunes": ("age", -1), "cadet": ("age", -1), "cadette": ("age", -1),
    "young": ("age", -1), "younger": ("age", -1),
    # Vitesse (+1 = plus rapide)
    "rapide": ("vitesse", +1), "rapides": ("vitesse", +1), "vite": ("vitesse", +1),
    "fast": ("vitesse", +1), "faster": ("vitesse", +1), "quick": ("vitesse", +1), "quicker": ("vitesse", +1),
    "lent": ("vitesse", -1), "lente": ("vitesse", -1), "slow": ("vitesse", -1), "slower": ("vitesse", -1),
    # Prix / coût (+1 = plus cher)
    "cher": ("prix", +1), "chere": ("prix", +1), "chers": ("prix", +1), "cheres": ("prix", +1),
    "couteux": ("prix", +1), "couteuse": ("prix", +1), "expensive": ("prix", +1), "costlier": ("prix", +1),
    "abordable": ("prix", -1), "economique": ("prix", -1), "cheap": ("prix", -1), "cheaper": ("prix", -1),
    # Poids (+1 = plus lourd)
    "lourd": ("poids", +1), "lourde": ("poids", +1), "heavy": ("poids", +1), "heavier": ("poids", +1),
    "leger": ("poids", -1), "legere": ("poids", -1), "light": ("poids", -1), "lighter": ("poids", -1),
    # Force / puissance (+1 = plus fort)
    "fort": ("force", +1), "forte": ("force", +1), "puissant": ("force", +1), "puissante": ("force", +1),
    "strong": ("force", +1), "stronger": ("force", +1),
    "faible": ("force", -1), "weak": ("force", -1), "weaker": ("force", -1),
    # Longueur (+1 = plus long)
    "long": ("longueur", +1), "longue": ("longueur", +1), "longer": ("longueur", +1),
    "court": ("longueur", -1), "courte": ("longueur", -1),
    # Richesse / salaire (+1 = plus riche / gagne plus)
    "riche": ("revenu", +1), "richer": ("revenu", +1),
    "pauvre": ("revenu", -1), "poorer": ("revenu", -1),
    # Ordre temporel (+1 = plus tôt / premier)
    "tot": ("ordre_temps", +1), "premier": ("ordre_temps", +1), "premiere": ("ordre_temps", +1),
    "avant": ("ordre_temps", +1), "before": ("ordre_temps", +1), "earlier": ("ordre_temps", +1), "first": ("ordre_temps", +1),
    "tard": ("ordre_temps", -1), "dernier": ("ordre_temps", -1), "derniere": ("ordre_temps", -1),
    "apres": ("ordre_temps", -1), "after": ("ordre_temps", -1), "later": ("ordre_temps", -1), "last": ("ordre_temps", -1),
}

_NEG_PAT_FR = re.compile(
    r"(?:\bne\s+|\bn')[a-zà-ÿ']+(?:\s+[a-zà-ÿ']+){0,2}\s+(?:pas|point|gu[eè]re|jamais|rien|aucun|aucune|plus)\b|"
    r"\b(?:n'est|est|sont|fait|peut|doit|faut|a|ont|veut|va)\s+pas\b|"
    r"\b(?:jamais|aucun|aucune|sans\s+jamais|nullement|pas\s+du\s+tout)\b",
    re.IGNORECASE,
)
_NEG_PAT_EN = re.compile(
    r"\b(?:not|never|no\s+longer|none|neither|cannot|can't|don't|doesn't|didn't|won't|isn't|aren't|wasn't|weren't)\b",
    re.IGNORECASE,
)
_DOUBLE_NEG_PAT = re.compile(
    r"\b(?:n'est\s+pas\s+(?:impossible|faux|sans|rare|exclu|interdit)|ne\s+(?:peut|saurait)\s+pas\s+ne\s+pas|"
    r"not\s+(?:impossible|uncommon|unlikely|untrue|without))\b",
    re.IGNORECASE,
)

_ATTRIBUTION_PATS = (
    re.compile(r"^\s*(?:selon|d'apr[eè]s|aux\s+yeux\s+de|pour)\s+([^,;:.!?]{2,45})[,:]\s*(.+)$", re.IGNORECASE),
    re.compile(r"^\s*([A-ZÀ-Ÿ][a-zà-ÿA-ZÀ-Ÿ0-9' -]{1,35})\s+(?:affirme|pr[eé]tend|soutient|estime|d[eé]clare|assure|croit|pense|rapporte|avance)\s+qu[e']\s*(.+)$"),
    re.compile(r"^\s*(?:according\s+to)\s+([^,;:.!?]{2,45})[,:]\s*(.+)$", re.IGNORECASE),
    re.compile(r"^\s*([A-Z][a-zA-Z0-9' -]{1,35})\s+(?:claims?|alleges?|argues?|states?|believes?|reports?)\s+that\s+(.+)$"),
)


def _content_tokens(txt: str) -> Set[str]:
    out: Set[str] = set()
    for w in re.findall(r"[a-z0-9_-]{2,}", norm_ascii(txt)):
        if w in _STOP_DISC:
            continue
        out.add(w)
        if len(w) > 4 and w.endswith(("s", "x")) and not w.endswith("ss"):
            out.add(w[:-1])
        elif len(w) > 5 and w.endswith("er"):
            out.add(w[:-2])
    return out


def _detect_lang(txt: str) -> str:
    ws = set(re.findall(r"[a-z]{2,}", norm_ascii(txt)))
    en = len(ws & {"the", "of", "is", "are", "which", "what", "that", "with", "from", "because", "although", "however", "does"})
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


def _split_sentences(text: str) -> List[str]:
    clean = re.sub(r"\s+", " ", (text or "").strip())
    if not clean:
        return []
    # Respecte les abréviations courantes (M., Dr., etc.) et les nombres décimaux (3.14)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ÿ0-9«\"'(])|(?<=[!?])\s+|\n+", clean)
    return [p.strip() for p in parts if p and p.strip()]


def _extract_entities(sentence: str) -> List[Tuple[str, str]]:
    """Extrait les acteurs / syntagmes nominaux saillants (nom propre ou 'le/la <nom>') avec indice de genre."""
    ents: List[Tuple[str, str]] = []
    seen: Set[str] = set()
    skip_caps = {
        "Le", "La", "Les", "Un", "Une", "Des", "Mais", "Cependant", "Pourtant", "Toutefois",
        "Bien", "Malgre", "Malgré", "Parce", "Puisque", "Comme", "Donc", "Alors", "Si", "Selon",
        "Sauf", "Quand", "Pourquoi", "Comment", "Quel", "Quelle", "Qui", "Que", "Est", "Il",
        "Elle", "Ils", "Elles", "On", "Nous", "Vous", "The", "Although", "However", "Because",
        "Since", "When", "Why", "Who", "What", "Which", "If", "Despite", "According", "He", "She", "It", "They",
    }
    # 1. Noms propres (majuscule, incluant le 1er mot s'il n'est pas un mot-outil)
    for m in re.finditer(r"\b([A-ZÀ-Ÿ][a-zà-ÿ'-]{2,}(?:\s+[A-ZÀ-Ÿ][a-zà-ÿ'-]{2,})?)\b", sentence):
        cand = m.group(1).strip()
        if cand in skip_caps or cand.split()[0] in skip_caps:
            continue
        cn = norm_ascii(cand)
        if cn not in seen:
            seen.add(cn)
            genre = "F" if cand.lower().endswith(("e", "ie", "ine", "elle", "ette", "a")) and cand.lower() not in {"pierre", "claude", "alexandre", "antoine", "maxime", "guillaume", "baptiste", "jules", "etienne", "stephane", "jerome"} else "M"
            ents.append((cand, genre))
    # 2. Syntagmes nominaux définis FR ("le serveur", "la batterie", "l'entreprise")
    for m in re.finditer(r"\b(le|la|l'|les)\s+([a-zà-ÿ][a-zà-ÿ'-]{2,})", sentence, re.IGNORECASE):
        det = m.group(1).lower()
        nom = m.group(2).lower()
        if nom in _STOP_DISC or nom in {"plus", "moins", "texte", "passage", "cas", "fait", "point", "moment", "temps"}:
            continue
        full = f"{det} {nom}" if det != "l'" else f"l'{nom}"
        cn = norm_ascii(full)
        if cn not in seen:
            seen.add(cn)
            genre = "F" if det == "la" else ("P" if det == "les" else "M")
            ents.append((full, genre))
    return ents


# ==============================================================================
# 3. PARSEUR DE CLAUSES, CONNECTEURS & CHAÎNES COMPARATIVES (DAG TRANSITIF)
# ==============================================================================

def _split_sentence_into_clauses(sent: str) -> Tuple[List[Tuple[str, str, str, float]], List[RelationDiscursive]]:
    """Découpe une phrase en clauses typées `(texte, role, connecteur, poids)` + relations orientées."""
    s = sent.strip().rstrip(".")
    rels: List[RelationDiscursive] = []

    # 1. Concession frontale : "Bien que / Quoique / Malgré / Même si / Although / Despite <A>, <B>"
    m = re.match(
        r"^(bien\s+que|bien\s+qu'|quoique|quoiqu'|malgr[eé]|m[eê]me\s+si|although|even\s+though|though|despite)\s+(.+?),\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m:
        conn, a, b = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CONCESSION_THESE", a, b, conn, f"Thèse dominante après '{conn}' : {b}"))
        return [(a, "CONCEDEE", conn, 0.55), (b, "THESE_CONCESSIVE", conn, 1.40)], rels

    # 2. Pivot concessif médian : "<A>, mais / pourtant / cependant / toutefois / néanmoins / en revanche / but / however <B>"
    m = re.search(
        r"^(.+?)[,;]?\s+\b(mais|pourtant|cependant|toutefois|n[eé]anmoins|en\s+revanche|par\s+contre|but|however|nevertheless|yet)\b\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 6 and len(m.group(3).strip()) >= 6:
        a, conn, b = m.group(1).strip(" ,;"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CONCESSION_THESE", a, b, conn, f"Pivot concessif '{conn}' -> thèse : {b}"))
        return [(a, "CONCEDEE", conn, 0.60), (b, "THESE_CONCESSIVE", conn, 1.40)], rels

    # 3. Condition frontale : "Si / À condition que / If <A>, (alors/then) <B>"
    m = re.match(
        r"^(si|[àa]\s+condition\s+qu[e']|dans\s+le\s+cas\s+o[ùu]|if|provided\s+that)\s+(.+?),\s+(?:alors\s+|then\s+)?(.+)$",
        s,
        re.IGNORECASE,
    )
    if m:
        conn, a, b = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CONDITION_CONSEQUENCE", a, b, conn, f"Si ({a}) -> alors ({b})"))
        return [(a, "CONDITION", conn, 0.95), (b, "EFFET", conn, 1.15)], rels

    # 4. Exception : "<A> sauf si / à moins que / unless <B>"
    m = re.search(
        r"^(.+?)[,]?\s+\b(sauf\s+si|[àa]\s+moins\s+qu[e']|sauf|hormis|unless|except\s+if)\b\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 6 and len(m.group(3).strip()) >= 4:
        a, conn, b = m.group(1).strip(" ,"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("EXCEPTION", b, a, conn, f"Exception '{conn}' ({b}) modifie ({a})"))
        return [(a, "PRINCIPALE", "", 1.0), (b, "EXCEPTION", conn, 1.25)], rels

    # 5. Causalité frontale : "Puisque / Comme / À cause de / En raison de / Because / Since <A>, <B>"
    m = re.match(
        r"^(puisque|puisqu'|comme|[àa]\s+cause\s+d[e'u]|en\s+raison\s+d[e'u]|parce\s+qu[e']|because|since|due\s+to)\s+(.+?),\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m:
        conn, cause, effet = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CAUSE_EFFET", cause, effet, conn, f"Cause ({cause}) -> Effet ({effet})"))
        return [(cause, "CAUSE", conn, 1.05), (effet, "EFFET", conn, 1.10)], rels

    # 6. Causalité arrière : "<Effet> parce que / car / puisque / à cause de / en raison de / because / due to <Cause>"
    m = re.search(
        r"^(.+?)[,]?\s+\b(parce\s+qu[e']|car|puisqu[e']|[àa]\s+cause\s+d[e'u]|en\s+raison\s+d[e'u]|du\s+fait\s+d[e'u]|because|due\s+to|owing\s+to)\b\s*(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 5 and len(m.group(3).strip()) >= 5:
        effet, conn, cause = m.group(1).strip(" ,"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CAUSE_EFFET", cause, effet, conn, f"Cause ({cause}) -> Effet ({effet})"))
        return [(effet, "EFFET", "", 1.05), (cause, "CAUSE", conn, 1.10)], rels

    # 7. Conséquence directe : "<Cause>, donc / par conséquent / ainsi / c'est pourquoi / ce qui entraîne / provoque / therefore / thus <Effet>"
    m = re.search(
        r"^(.+?)[,;]?\s+\b(donc|par\s+cons[eé]quent|ainsi|c'est\s+pourquoi|ce\s+qui\s+entra[îi]ne|ce\s+qui\s+provoque|ce\s+qui\s+m[eè]ne\s+[àa]|therefore|thus|consequently|which\s+causes?|leading\s+to)\b\s*(.+)$",
        s,
        re.IGNORECASE,
    )
    if m and len(m.group(1).strip()) >= 5 and len(m.group(3).strip()) >= 5:
        cause, conn, effet = m.group(1).strip(" ,;"), m.group(2).strip(), m.group(3).strip()
        rels.append(RelationDiscursive("CAUSE_EFFET", cause, effet, conn, f"Cause ({cause}) -> Effet ({effet})"))
        return [(cause, "CAUSE", "", 1.05), (effet, "EFFET", conn, 1.15)], rels

    # 8. Opposition parallèle : "<A> alors que / tandis que / contrairement à / whereas / while <B>"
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


def _clean_entity_name(raw: str) -> str:
    s = raw.strip(" .,;:!?\"'()").strip()
    # Retirer les préfixes de coordination ("et Paul" -> "Paul", "mais Luc" -> "Luc")
    s = re.sub(r"^(?:et|mais|alors\s+que|tandis\s+que|puis|or|and|but|while|whereas)\s+", "", s, flags=re.IGNORECASE).strip()
    return s


def _extract_comparatives(phrases: List[str]) -> List[RelationComparative]:
    """Extrait les comparaisons orientées (FR + EN) et les normalise sur des axes canoniques."""
    out: List[RelationComparative] = []
    # Patterns déclaratifs (exclut les phrases interrogatives se terminant par '?')
    pat_fr_adj = re.compile(
        r"\b((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24})\s+(?:est|sont|para[îi]t|demeure|reste|co[ûu]te|p[eè]se|va|court)\s+"
        r"(plus|moins)\s+([a-zà-ÿ]+)\s+qu[e']\s*((?:le\s+|la\s+|l')?[A-ZÀ-Ÿa-zà-ÿ0-9'-]{2,24})\b",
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
        # Découper les propositions coordonnées par ", " ou " et " / " and "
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
    """Tri topologique (Kahn) par axe comparatif -> ordre complet `[max, ..., min]` + détection de cycles."""
    by_axe: Dict[str, List[RelationComparative]] = collections.defaultdict(list)
    for c in comps:
        by_axe[c.axe].append(c)

    rankings: Dict[str, List[str]] = {}
    contradictions: List[str] = []

    for axe, edges in by_axe.items():
        # Normaliser les noms d'entités (conserver la première graphie propre)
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
# 4. DÉTECTEUR DE PRÉSUPPOSÉS, QUESTIONS CHARGÉES & SOPHISMES DISCURSIFS
# ==============================================================================

def _detecter_pieges_discursifs(texte: str) -> List[PiegeDiscursif]:
    pieges: List[PiegeDiscursif] = []
    low = norm_ascii(texte)

    # 1. Question chargée / présupposé caché
    m = re.search(
        r"\b(avez-vous\s+cesse\s+de|as-tu\s+cesse\s+de|quand\s+vas-tu\s+enfin|quand\s+allez-vous\s+enfin|"
        r"pourquoi\s+[a-z0-9' -]{2,35}\s+(?:est-il|est-elle|sont-ils)\s+(?:toujours|si|tellement|incapable|nul|corrompu)|"
        r"have\s+you\s+stopped|when\s+will\s+you\s+finally\s+stop)\b",
        low,
    )
    if m:
        pieges.append(PiegeDiscursif(
            type_piege="QUESTION_CHARGEE_PRESUPPOSE",
            extrait=m.group(0),
            explication="La question embarque un présupposé non vérifié qui survit à toute réponse par « oui » ou « non ».",
            parade="Suspendre le oui/non et examiner d'abord la validité de la prémisse cachée.",
        ))

    # 2. Faux dilemme
    m = re.search(
        r"\b(soit\s+.{3,45}\s+soit\s+.{3,45}|avec\s+nous\s+ou\s+contre\s+nous|il\s+n'y\s+a\s+que\s+deux\s+(?:choix|options|solutions)|"
        r"ou\s+bien\s+.{3,45}\s+ou\s+bien\s+.{3,45}|either\s+.{3,45}\s+or\s+.{3,45}\s+(?:no\s+other|only\s+two))\b",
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
        r"\b(si\s+(?:on|nous|tu|vous)\s+(?:laisse|accepte|autorise|permet).{4,55}(?:bientot|ensuite|puis|finira\s+par|la\s+fin\s+de|chaos|catastrophe)|"
        r"if\s+we\s+allow.{4,55}(?:soon|next|eventually|collapse|disaster))\b",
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
        r"\b(tout\s+le\s+monde\s+sait\s+que|la\s+majorite\s+(?:pense|dit|croit).{0,25}donc|"
        r"les\s+experts\s+disent\s+donc|un\s+celebre\s+.{2,25}\s+dit\s+donc|everyone\s+knows\s+that|most\s+people\s+agree\s+so)\b",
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
        r"\b((?:c'est\s+un|venait\s+de|venant\s+de|un\s+type\s+comme).{2,40}(?:donc\s+(?:il\s+a\s+tort|c'est\s+faux|pas\s+ecouter|ne\s+vaut\s+rien)|idiot|vendu|incompetent|corrompu)|"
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

    # 8. Généralisation hâtive (anecdote unique + quantificateur universel)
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

    return pieges


# ==============================================================================
# 5. MOTEUR PRINCIPAL : ANALYSE DU DISCOURS & COMPRÉHENSION DE LECTURE (0 TOKEN)
# ==============================================================================

class AnalyseurDiscours0Token:
    """Organe 0-token de compréhension d'énoncés, d'analyse du discours et de lecture active."""

    def analyser(self, texte: str) -> AnalyseDiscours:
        t0 = time.perf_counter()
        raw = (texte or "").strip()
        lang = _detect_lang(raw)
        phrases = _split_sentences(raw)

        # 1. Séparer Prémisse(s) / Contexte (Thème) vs Question cible (Rhème)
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

        # 2. Acte de langage & intention sur la question cible
        acte = self._detecter_acte_langage(question_cible, len(premisses) > 0)

        # 3. Découpage en clauses + résolution d'anaphores + polyphonie + relations
        clauses: List[ClauseDiscours] = []
        relations: List[RelationDiscursive] = []
        anaphores: List[Dict[str, str]] = []
        attributions: List[Dict[str, str]] = []
        prev_ents: List[Tuple[str, str]] = []
        c_idx = 0

        for p_idx, ph in enumerate(phrases):
            cur_ents = _extract_entities(ph)
            # Vérifier attribution / discours rapporté au niveau de la phrase
            attr_who: Optional[str] = None
            ph_core = ph
            for ap in _ATTRIBUTION_PATS:
                ma = ap.match(ph)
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
                # Résolution anaphorique légère vers les entités de la phrase précédente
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
                ))
                c_idx += 1

            if cur_ents:
                prev_ents = cur_ents

        # 4. Portée de la négation (Prémisse vs Cible vs Double négation)
        portee_neg = self._analyser_portee_negation(premisses, question_cible)

        # 5. Thèse dominante (privilégie la dernière clause THESE_CONCESSIVE, sinon la clause de poids maximal)
        these_dom = ""
        concess_theses = [c for c in clauses if c.role == "THESE_CONCESSIVE"]
        if concess_theses:
            these_dom = concess_theses[-1].texte
        elif clauses:
            non_q = [c for c in clauses if not c.texte.strip().endswith("?")]
            pool = non_q if non_q else clauses
            best_c = max(pool, key=lambda c: (c.poids_discursif, c.idx))
            these_dom = best_c.texte

        # 6. Chaînes comparatives & ordre transitif DAG
        comps = _extract_comparatives(phrases)
        for c in comps:
            relations.append(RelationDiscursive("COMPARAISON", c.haut, c.bas, c.attribut_orig, f"{c.haut} > {c.bas} ({c.axe})"))
        ordre_trans, contra_ordre = _solve_comparative_dag(comps)

        # 7. Pièges / présupposés / sophismes
        pieges = _detecter_pieges_discursifs(raw)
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
            anaphores=anaphores,
            attributions=attributions,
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
        if re.search(r"^(?:pourquoi|quelle? est la cause|a cause de quoi|why|what causes)\b", low):
            return "CAUSALITE_POURQUOI"
        if re.search(r"\b(?:quel est l'effet|quelle? est la consequence|qu'est-ce que .* entraine|provoque|what happens if|what is the effect)\b", low):
            return "EFFET_CONSEQUENCE"
        if re.search(r"\b(?:qui est le plus|qui est la plus|lequel est le plus|lequel est le moins|plus [a-z]+ que|moins [a-z]+ que|en premier|en dernier|difference entre|compare|who is the (?:tallest|shortest|oldest|youngest|fastest|slowest|first|last)|taller than|older than|faster than)\b", low):
            return "COMPARAISON"
        if re.search(r"^(?:est-ce vrai|c'est vrai|est-ce que|le texte dit-il|selon le texte,?\s+.+\?|is it true|does the text|is [a-z]+ )\b", low) or (
            q_txt.strip().endswith("?") and re.search(r"\b(?:est-il|est-elle|sont-ils|a-t-il|peut-on|s'applique)\b", low)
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
        # Vérifier si la négation porte explicitement sur la cible / exception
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
        # "ce dernier / celui-ci" -> dernier référent ; "cette dernière / celle-ci" -> dernier référent féminin (ou dernier)
        for pat, want_g, pick_last in (
            (r"\b(celui-ci|ce\s+dernier)\b", "M", True),
            (r"\b(celle-ci|cette\s+derni[eè]re)\b", "F", True),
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
        """Extrait le focus / rhème exploitable d'un message multi-phrases (pour désencombrer la sonde 2D)."""
        ana = self.analyser(texte)
        if len(ana.phrases) >= 2 and ana.question_cible and ana.question_cible != texte.strip():
            return ana.question_cible
        return texte.strip()

    # ------------------------------------------------------------------
    # COMPRÉHENSION DE LECTURE ACTIVE (PASSAGE + QUESTION -> ANCRAGE STRICT)
    # ------------------------------------------------------------------

    def comprendre_passage(self, passage: str, question: str) -> ResultatComprehension:
        ap = self.analyser(passage)
        aq = self.analyser(question)
        q_low = norm_ascii(question)
        q_toks = _content_tokens(question)

        # 0. Contradiction détectée directement dans le passage sur une relation comparative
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

        # 1. Résolution exacte par DAG comparatif transitif (si le passage contient des comparaisons pertinentes)
        if ap.ordre_transitif:
            comp_res = self._repondre_question_comparative(ap, aq, question)
            if comp_res is not None:
                return comp_res

        # 2. Question de Causalité ("Pourquoi ... ?" / "Quelle est la cause de ... ?")
        causal_rels = [r for r in ap.relations if r.type_rel == "CAUSE_EFFET"]
        if aq.acte_langage == "CAUSALITE_POURQUOI" and causal_rels:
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

        # 3. Question d'Effet / Conséquence ("Quel est l'effet / la conséquence de ... ?")
        eff_rels = [r for r in ap.relations if r.type_rel in ("CAUSE_EFFET", "CONDITION_CONSEQUENCE")]
        if aq.acte_langage == "EFFET_CONSEQUENCE" and eff_rels:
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

        # 4. Question sur une Condition ou une Exception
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

        # 5. Scoring des clauses du passage (avec résolution anaphorique + pondération concessive)
        scored_clauses: List[Tuple[float, float, ClauseDiscours]] = []
        for cl in ap.clauses:
            cl_toks = _content_tokens(cl.texte_resolu)
            if not cl_toks or not q_toks:
                continue
            inter = q_toks & cl_toks
            cov_q = len(inter) / float(max(1, len(q_toks)))
            # Bonus de type de réponse (Quand -> date/chiffre, Combien -> nombre/unité, Qui -> entité)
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

        # Garde anti-hallucination : si aucune clause ne couvre assez la question -> NON MENTIONNÉ !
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

        # Garde d'entité propre / nombre précis absent du passage (bloque les substitutions silencieuses !)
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

        # 6. Mode Vérification Vrai / Faux sur le texte
        if aq.acte_langage == "VERIFICATION_VRAI_FAUX":
            # A. Vérifier si la question porte sur une clause CONCÉDÉE contredite par une THESE_CONCESSIVE !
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
                        explication_logique="Détection d'un piège de concession : l'énoncé reprend la clause concédée plutôt que la thèse dominante.",
                    )
            # B. Vérifier un nombre contredit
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
            # C. Vérifier inversion de polarité ou d'antonymes
            q_neg, _ = _has_negation(question)
            cl_toks_all = set(re.findall(r"[a-z0-9_-]{2,}", norm_ascii(best_cl.texte)))
            q_toks_all = set(re.findall(r"[a-z0-9_-]{2,}", q_low))
            antonym_flip = False
            for pa, pb in _ANTONYM_PAIRS:
                if (cl_toks_all & pa) and (q_toks_all & pb) and not (q_toks_all & pa):
                    antonym_flip = True
                    break
                if (cl_toks_all & pb) and (q_toks_all & pa) and not (q_toks_all & pb):
                    antonym_flip = True
                    break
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
            # D. Vérifier si c'est un discours rapporté (polyphonie)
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
                    explication_logique="Polyphonie / discours rapporté détecté : l'auteur ne prend pas l'affirmation à son compte.",
                )
            # E. Vérifier si c'est une simple hypothèse modale présentée comme fait
            if best_cl.modalite == "HYPOTHESE" and aq.clauses and aq.clauses[0].modalite == "FACTUEL":
                return ResultatComprehension(
                    statut="VERIF_NUANCE_CONCESSION",
                    reponse=f"Attention à la modalité : le texte ne l'affirme pas comme certain, il formule seulement une hypothèse (« {best_cl.texte} »).",
                    clause_appui=best_cl.texte,
                    confiance=round(min(0.90, best_cov + 0.15), 2),
                    analyse_passage=ap,
                    analyse_question=aq,
                    explication_logique="Écart de modalité épistémique (hypothèse dans le texte vs affirmation factuelle dans la question).",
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

        # 7. Réponse factuelle ciblée (avec étiquette épistémique exacte)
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
        # Identifier l'axe ciblé et la direction (max = +1, min = -1)
        target_axe: Optional[str] = None
        want_dir = 0

        # Superlatif : "le plus <adj>" / "le moins <adj>" / "en premier" / "en dernier" / "tallest" / "shortest"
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

        # Repli si un seul axe dans le passage et la question demande un comparatif/superlatif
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

        # Cas A : Question binaire entre deux entités précises ("Marie est-elle plus grande que Luc ?")
        present = [(ranking.index(ent), ent) for ent in ranking if re.search(rf"\b{re.escape(norm_ascii(ent))}\b", ql)]
        if len(present) == 2 and re.search(r"\b(que|qu'|avant|apres|than|before|after)\b", ql):
            # Repérer l'ordre d'apparition dans la question (sujet en premier)
            pos_in_q = sorted(present, key=lambda pair: ql.find(norm_ascii(pair[1])))
            ent_a, ent_b = pos_in_q[0][1], pos_in_q[1][1]
            idx_a, idx_b = pos_in_q[0][0], pos_in_q[1][0]
            # Si want_dir > 0 : la question demande si A > B (donc idx_a < idx_b)
            # Si want_dir < 0 : la question demande si A < B (donc idx_a > idx_b)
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

        # Cas B : Question superlative ("Qui est le plus grand / le plus petit / en premier ?")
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
    # INTERFACE PIPELINE : ROUTAGE NATUREL 0-TOKEN
    # ------------------------------------------------------------------

    def executer(self, requete: str) -> Optional[dict]:
        """Détecte et traite une demande d'analyse du discours, de lecture de passage ou de déduction comparative."""
        raw = (requete or "").strip()
        if not raw:
            return None
        low = norm_ascii(raw)

        # 1. Mode Compréhension de Lecture explicite : "Texte : <P> Question : <Q>" / "Passage : <P> Question : <Q>"
        m_pq = re.match(
            r"^(?:lis\s+(?:ce\s+)?(?:texte|passage)\s*[:\-]?\s*|d'apr[eè]s\s+(?:ce\s+)?(?:texte|passage)\s*[:\-]?\s*|selon\s+(?:ce\s+)?(?:texte|passage)\s*[:\-]?\s*|texte\s*[:\-]\s*|passage\s*[:\-]\s*)(.+?)\s+(?:question\s*[:\-]\s*)(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_pq:
            passage, question = m_pq.group(1).strip(), m_pq.group(2).strip()
            rc = self.comprendre_passage(passage, question)
            return self._format_comprehension(rc)

        # 1B. "D'après ce texte : <P1>. <P2>. <Question ?>" ou "Lis ce passage : <P1>. <Question ?>"
        m_p_auto = re.match(
            r"^(?:d'apr[eè]s\s+ce\s+(?:texte|passage)|selon\s+ce\s+(?:texte|passage)|lis\s+ce\s+(?:texte|passage)|comprends\s+ce\s+(?:texte|passage))\s*[:\-]\s*(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_p_auto:
            corps = m_p_auto.group(1).strip()
            sents = _split_sentences(corps)
            if len(sents) >= 2 and sents[-1].endswith("?"):
                passage = " ".join(sents[:-1])
                question = sents[-1]
                rc = self.comprendre_passage(passage, question)
                return self._format_comprehension(rc)
            ana = self.analyser(corps)
            return self._format_analyse(ana, mode="ANALYSE_DISCOURS")

        # 2. Mode Audit de Sophismes / Présupposés / Pièges rhétoriques
        m_soph = re.match(
            r"^(?:quels?\s+(?:sont\s+)?(?:les\s+)?(?:sophismes?|pr[eé]suppos[eé]s?|pi[eè]ges?|biais)|d[eé]tecte\s+(?:les\s+)?(?:sophismes?|pr[eé]suppos[eé]s?|biais)|y\s+a-t-il\s+un\s+(?:sophisme|pr[eé]suppos[eé]|pi[eè]ge|biais))\s*(?:dans|de)?\s*[:\-]?\s*(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_soph:
            cible = m_soph.group(1).strip(" «»\"'")
            ana = self.analyser(cible)
            return self._format_analyse(ana, mode="AUDIT_SOPHISMES")

        # 3. Mode Analyse du Discours / Décomposition d'énoncé explicite
        m_ana = re.match(
            r"^(?:analyse(?:r)?\s+(?:ce\s+|cet\s+|le\s+|l')?(?:discours|[eé]nonc[eé]|texte|argument|message)|d[eé]compose(?:r)?\s+(?:ce\s+|cet\s+)?(?:discours|[eé]nonc[eé]|texte|question)|comprends\s+(?:cet\s+|ce\s+)?(?:[eé]nonc[eé]|discours))\s*[:\-]\s*(.+)$",
            raw,
            re.IGNORECASE | re.DOTALL,
        )
        if m_ana:
            cible = m_ana.group(1).strip(" «»\"'")
            ana = self.analyser(cible)
            return self._format_analyse(ana, mode="ANALYSE_DISCOURS")

        # 4. Déclenchement automatique sur chaîne comparative multi-relations + question (ex. "A > B et B > C. Qui est le plus grand ?")
        sents = _split_sentences(raw)
        if len(sents) >= 2 and sents[-1].endswith("?"):
            passage_cand = " ".join(sents[:-1])
            q_cand = sents[-1]
            ap_cand = self.analyser(passage_cand)
            if len(ap_cand.comparaisons) >= 2 or ap_cand.contradictions_ordre:
                rc = self.comprendre_passage(passage_cand, q_cand)
                if rc.statut in ("INFERENCE_TRANSITIVE", "CONTRADICTION_TEXTE", "VERIF_CONFIRME", "VERIF_REFUTE"):
                    return self._format_comprehension(rc)

        return None

    def _format_comprehension(self, rc: ResultatComprehension) -> dict:
        lines = [
            f"📖 **Compréhension de lecture (0 token · {rc.statut})**",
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
                "anaphores": rc.analyse_passage.anaphores,
            },
        }

    def _format_analyse(self, ana: AnalyseDiscours, mode: str) -> dict:
        lines = [
            f"🔎 **Analyse du discours (0 token · {ana.elapsed_ms:.1f} ms · langue={ana.langue.upper()})**",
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
        if ana.ordre_transitif:
            ord_s = " ; ".join(f"{ax}: {' > '.join(rk)}" for ax, rk in ana.ordre_transitif.items())
            lines.append(f"- **Ordre comparatif déduit** : {ord_s}")
        if ana.contradictions_ordre:
            lines.append(f"- **Contradiction interne** : {'; '.join(ana.contradictions_ordre)}")
        if ana.attributions:
            att_s = "; ".join(f"{a['source']} → « {a['propos']} »" for a in ana.attributions[:3])
            lines.append(f"- **Discours rapporté (polyphonie)** : {att_s}")
        if ana.anaphores:
            ana_s = ", ".join(f"{a['pronom']} → {a['antecedent']}" for a in ana.anaphores[:3])
            lines.append(f"- **Chaîne anaphorique** : {ana_s}")
        if ana.modalites or ana.quantificateurs:
            lines.append(f"- **Modalité / Quantificateurs** : modalité={ana.modalites or ['FACTUEL']} | quantificateurs={ana.quantificateurs or ['AUCUN']}")
        if ana.pieges:
            lines.append(f"- **Pièges / Présupposés / Sophismes détectés ({len(ana.pieges)})** :")
            for pg in ana.pieges:
                lines.append(f"  • `{pg.type_piege}` : {pg.explication} *(Parade : {pg.parade})*")
        elif mode == "AUDIT_SOPHISMES":
            lines.append("- **Pièges / Sophismes** : aucun sophisme rhétorique manifeste détecté dans cet énoncé.")

        faits = [f"Acte={ana.acte_langage}", f"Négation={ana.portee_negation}"]
        if ana.these_dominante:
            faits.append(f"Thèse: {ana.these_dominante}")
        if ana.pieges:
            faits.extend(f"{p.type_piege}: {p.explication}" for p in ana.pieges[:3])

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
                "ordre_transitif": ana.ordre_transitif,
                "pieges": [p.type_piege for p in ana.pieges],
            },
        }
