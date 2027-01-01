#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Module 2 — L'ISA Cognitif Complet (8 Familles · 80 Primitives + Karttunen + Aspectuel + Monotonie).

Verrous formels intégrés dès le Jour 1 :
  1. 80 Primitives Canoniques fermées (8 familles × 10).
  2. Structure fixe `FrameISA` avec pointeur récursif `@FrameID` et champ `perimetre`.
  3. Table de Karttunen à 6 cases `(si_affirmee, si_niee)` :
       (+ | -) réussir/parvenir   | (- | +) échouer/manquer
       (+ | 0) forcer/contraindre | (- | 0) empêcher/interdire/refuser
       (+ | +) savoir/regretter   | (0 | 0) nier/affirmer/croire/selon (encapsulé Source)
  4. Table aspectuelle symétrique en 3 lignes + Irréel du passé :
       CESSER    : t_avant (+|+), t_apres (-|+)
       COMMENCER : t_avant (-|-), t_apres (+|-)
       CONTINUER : t_avant (+|+), t_apres (+|-)
       IRREEL_PASSE ("Si X avait..., Y aurait (été)...") : X = -1, Y = -1 (jamais OBS).
  5. Négation partielle sur quantificateur universel :
       "Tous les X ne sont/n'ont pas Y" -> `EXISTE(X, NON Y)`, jamais `AUCUN(X, Y)`.
  6. Table de monotonie (quantificateurs ascendants vs descendants) + Axe modal à 5 niveaux.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii

# ==============================================================================
# 1. LES 8 FAMILLES · 80 PRIMITIVES CANONIQUES FERMÉES
# ==============================================================================

FAMILLES_80: Dict[str, Tuple[str, ...]] = {
    "EXISTENCE_STRUCTURE": (
        "EXISTE", "EST_UN", "EGAL", "DIFFERENT", "PARTIE_DE",
        "CONTIENT", "APPARTIENT", "PRESENT_DANS", "ABSENT_DE", "ASSOCIE_A",
    ),
    "CHANGEMENT_ETAT": (
        "CREER", "DETRUIRE", "TRANSFORMER", "AUGMENTER", "DIMINUER",
        "STABILISER", "COMMENCER", "CONTINUER", "ARRETER", "INVERSER",
    ),
    "CAUSALITE_DYNAMIQUE": (
        "CAUSER", "EMPECHER", "FACILITER", "FREINER", "DECLENCHER",
        "INHIBER", "DEPENDRE_DE", "NECESSITER", "SUFFIRE_A", "COMPENSER",
    ),
    "NORMES_REGLES": (
        "PERMETTRE", "INTERDIRE", "OBLIGER", "DISPENSER", "EXCEPTION_DE",
        "PRIORITAIRE_SUR", "CONDITION_DE", "SANCTIONNER", "VALIDER", "ABROGER",
    ),
    "ACTION_FLUX_MATERIEL": (
        "AGIR", "SUBIR", "POSSEDER", "TRANSFERER", "ECHANGER",
        "PRODUIRE", "CONSOMMER", "UTILISER", "CONTROLER", "S_OPPOSER",
    ),
    "EPISTEMIQUE_DISCOURS": (
        "AFFIRMER", "NIER", "RAPPORTER", "DEFINIR", "MESURER",
        "PROUVER", "REFUTER", "SUPPOSER", "PREVOIR", "IGNORER",
    ),
    "QUANTITE_COMPARAISON": (
        "SUPERIEUR", "INFERIEUR", "EQUIVALENT", "SEUIL_MIN", "SEUIL_MAX",
        "PROPORTION", "RATIO", "SUFFISANT", "INSUFFISANT", "OPTIMAL",
    ),
    "TEMPS_ESPACE_LIMITE": (
        "AVANT", "APRES", "PENDANT", "SIMULTANE", "DUREE",
        "FREQUENCE", "ORIGINE", "DESTINATION", "TRAJECTOIRE", "FRONTIERE",
    ),
}

PRIMITIVES_80: Set[str] = {p for fam in FAMILLES_80.values() for p in fam}
assert len(PRIMITIVES_80) == 80, f"Attendu 80 primitives exactes, obtenu {len(PRIMITIVES_80)}"

# ==============================================================================
# 2. TABLE DE KARTTUNEN (6 SIGNATURES) & TABLE ASPECTUELLE (3 LIGNES + IRRÉEL)
# ==============================================================================

# Signature : (si_affirmee, si_niee, mode) -> valeurs dans {+1, -1, 0}, mode in {"IMPL", "FACTIF", "SOURCE"}
TABLE_KARTTUNEN: Dict[str, Tuple[int, int, str]] = {
    "REUSSIR":    (+1, -1, "IMPL"),    # (+ | -)
    "ECHOUER":    (-1, +1, "IMPL"),    # (- | +)
    "FORCER":     (+1,  0, "IMPL"),    # (+ | 0)
    "EMPECHER":   (-1,  0, "IMPL"),    # (- | 0)
    "FACTIF":     (+1, +1, "FACTIF"),  # (+ | +) présupposé survit à la négation
    "EPISTEMIQUE": (0,  0, "SOURCE"),  # (0 | 0) encapsulé strictement dans Source
}

# Table aspectuelle symétrique : op -> {"t_avant": (aff, neg), "t_apres": (aff, neg)}
TABLE_ASPECTUELLE: Dict[str, Dict[str, Tuple[int, int]]] = {
    "CESSER":    {"t_avant": (+1, +1), "t_apres": (-1, +1)},
    "COMMENCER": {"t_avant": (-1, -1), "t_apres": (+1, -1)},
    "CONTINUER": {"t_avant": (+1, +1), "t_apres": (+1, -1)},
}

# 5 niveaux modaux stricts (jamais écrasés)
MODALITES_5 = ("CERTAIN", "PROBABLE", "POSSIBLE", "CONTREFACTUEL", "IMPOSSIBLE")


def projeter_karttunen(signature: str, est_affirme: bool) -> Tuple[int, str]:
    """Projette l'état de vérité d'un @FrameID cible selon la table de Karttunen à 6 cases."""
    aff, neg, mode = TABLE_KARTTUNEN[signature]
    val = aff if est_affirme else neg
    if mode == "SOURCE":
        return 0, "ENCAPSULE_SOURCE"
    if mode == "FACTIF":
        return val, "PRESUPPOSE_FACTIF"
    if val == 0:
        return 0, "INDETERMINE"
    return val, "PROJETE_VRAI" if val > 0 else "PROJETE_FAUX"


def projeter_aspect(operateur: str, est_affirme: bool) -> Dict[str, int]:
    """Projette `(t_avant, t_apres)` selon la table aspectuelle symétrique à 3 lignes."""
    row = TABLE_ASPECTUELLE[operateur]
    idx = 0 if est_affirme else 1
    return {"t_avant": row["t_avant"][idx], "t_apres": row["t_apres"][idx]}


# ==============================================================================
# 3. STRUCTURES DE SORTIE DU COMPILATEUR ISA
# ==============================================================================

@dataclass
class FrameISA:
    fid: str
    agent: str
    primitive: str
    patient: str                        # entité ou pointeur récursif '@F...'
    polarite: int = +1                  # -1 | 0 | +1
    modalite: str = "CERTAIN"           # CERTAIN | PROBABLE | POSSIBLE | CONTREFACTUEL | IMPOSSIBLE
    quantif: str = "SINGULIER"          # UNIVERSEL | EXISTENTIEL | NEGATION_PARTIELLE | DESCENDANT | AUCUN | SINGULIER
    temps: str = ""
    lieu: str = ""
    perimetre: str = ""
    source: str = "AUTEUR"              # AUTEUR ou source citée / imbriquée ("vérificateur", "direction")
    strate: str = "OBS"                 # OBS | DEF | MEC | EXT | NORM
    raw_clause: str = ""
    resolved_clause: str = ""           # clause avec coréférence de sujet résolue (phrases 2..N -> sujet phrase 1)
    clause_role: str = "PRINCIPALE"     # PRINCIPALE | CONCEDEE | POST_BUT
    phrase_idx: int = 0
    karttunen_sig: Optional[str] = None
    aspect_op: Optional[str] = None
    valeurs_numeriques: List[Tuple[float, str]] = field(default_factory=list)


@dataclass
class ProjectionVerite:
    cible_fid: str
    proposition: str
    verdict_reel: int                   # +1 (VRAI), -1 (FAUX), 0 (INDETERMINE)
    verdict_source: Optional[int]       # verdict uniquement dans `source` si encapsulé
    source: str
    t_avant: Optional[int] = None
    t_apres: Optional[int] = None
    justification: str = ""


@dataclass
class ResultatCompilationISA:
    texte: str
    frames: List[FrameISA]
    projections: List[ProjectionVerite]
    negations_partielles: List[Dict[str, str]]
    irreels_du_passe: List[Dict[str, str]]


# ==============================================================================
# 4. TABLES LEXICALES -> 80 PRIMITIVES + POLARITÉ + KARTTUNEN (FR + EN)
# ==============================================================================

# (regex_ascii, primitive_80, polarite_intrinseque, karttunen_sig_or_None)
_LEX_PRIMITIVES: List[Tuple[str, str, int, Optional[str]]] = [
    # Normes & Règles (Famille 4)
    (r"\b(?:proscrit|proscrire|interdit|interdire|interdite|defend|prohibe|prohibited|forbidden|banned|outlawed|illegal|illegally)\b", "INTERDIRE", -1, "EMPECHER"),
    (r"\b(?:permet|permettre|(?<!sans\s)permis|autorise|autoriser|autorisee?|legal|legale|legalement|peut-on|puis-je|allowed|permitted|legally|can\s+legally)\b", "PERMETTRE", +1, None),
    (r"\b(?:doit|doivent|faut|oblige|obliger|obligatoire|impose|imposer|imposes?|tenu\s+de|devient\s+(?:donc\s+)?urgent|est\s+urgent|il\s+importe|il\s+convient|il\s+s'impose|must|mandatory|required|have\s+to|urgent\s+to)\b", "OBLIGER", +1, "FORCER"),
    (r"\b(?:dispense|exempter|exonere|exoneree|exempt|waived)\b", "DISPENSER", +1, None),
    (r"\b(?:sauf\s+si|a\s+moins\s+que|exception|hormis|unless|except)\b", "EXCEPTION_DE", -1, None),
    (r"\b(?:condition|admissible|eligible|requis|requise|provided\s+that)\b", "CONDITION_DE", +1, None),
    (r"\b(?:amende|sanction|penalite|punir|pogne|pognes?|fine|penalty|sanction)\b", "SANCTIONNER", +1, None),
    (r"\b(?:valide|valider|approuve|approuver|confirme|confirmer|approved|validated)\b", "VALIDER", +1, None),
    (r"\b(?:abroge|abroger|annule|annuler|repealed|revoked)\b", "ABROGER", -1, None),
    # Causalité & Dynamique (Famille 3)
    (r"\b(?:empeche|empecher|empechee?|bloque|bloquer|evite|eviter|evitee?|refuse|refuser|omet|omettre|s'abstient|prevent|prevented|forbid|refuse|avoid|block)\b", "EMPECHER", -1, "EMPECHER"),
    (r"\b(?:cause|causer|provoque|provoquer|entraine|entrainer|mene\s+a|causes?|caused|leads?\s+to|results?\s+in)\b", "CAUSER", +1, "FORCER"),
    (r"\b(?:declenche|declencher|triggers?|triggered)\b", "DECLENCHER", +1, "FORCER"),
    (r"\b(?:freine|freiner|ralentit|ralentir|retarde|retarder|retarde|delay|delayed|slows?|slowed)\b", "FREINER", -1, None),
    (r"\b(?:facilite|faciliter|favorise|favoriser|garantit|garantir|helps?|enables?)\b", "FACILITER", +1, None),
    (r"\b(?:inhibe|inhiber|supprime|inhibits?)\b", "INHIBER", -1, None),
    (r"\b(?:necessite|necessiter|exige|exiger|requires?|needs?)\b", "NECESSITER", +1, None),
    (r"\b(?:depend|dependre|depends?)\b", "DEPENDRE_DE", +1, None),
    (r"\b(?:suffit|suffire|suffices?)\b", "SUFFIRE_A", +1, None),
    # Changement & État (Famille 2)
    (r"\b(?:augmente|augmenter|bondi|bondir|grimpe|grimper|hausse|croit|increases?|increased|rises?|rose|grew)\b", "AUGMENTER", +1, None),
    (r"\b(?:diminue|diminuer|reduit|reduire|baisse|baisser|chute|chuter|decreases?|decreased|reduces?|reduced|drops?|dropped)\b", "DIMINUER", +1, None),
    (r"\b(?:stabilise|stabiliser|maintient|maintenir|stabilizes?)\b", "STABILISER", +1, None),
    (r"\b(?:cree|creer|construit|publie|publier|deploie|deploiement|creates?|created|published)\b", "CREER", +1, None),
    (r"\b(?:detruit|detruire|casse|brise|destroys?|destroyed|demolished|extinct)\b", "DETRUIRE", -1, None),
    (r"\b(?:transforme|transformer|modifie|ajustements?|ajuste|transforms?|changes?)\b", "TRANSFORMER", +1, None),
    (r"\b(?:cesse|cesser|arrete|arreter|stop|stopped|formerly|used\s+to|no\s+longer|ended\s+in|ended\s+on|cancelled|canceled|disbanded|defunct|abolished|repealed|retired|died|deceased|discontinued|closed\s+permanently)\b", "ARRETER", -1, None),
    (r"\b(?:commence|commencer|debute|begins?|started)\b", "COMMENCER", +1, None),
    (r"\b(?:continue|continuer|poursuit|continues?|keeps?)\b", "CONTINUER", +1, None),
    # Épistémique & Discours (Famille 6)
    (r"\b(?:nie|nier|dement|dementir|conteste|denies?|denied)\b", "NIER", -1, "EPISTEMIQUE"),
    (r"\b(?:affirme|affirmer|declare|soutient|pretend|estime|claims?|states?|alleges?|believes?)\b", "AFFIRMER", +1, "EPISTEMIQUE"),
    (r"\b(?:selon|d'apres|rapporte|according\s+to|reports?)\b", "RAPPORTER", +1, "EPISTEMIQUE"),
    (r"\b(?:prouve|prouver|demontre|proves?|proved)\b", "PROUVER", +1, "REUSSIR"),
    (r"\b(?:refute|refuter|infirme|refutes?|disproves?)\b", "REFUTER", -1, None),
    (r"\b(?:(?<!cette\s)(?<!la\s)(?<!une\s)mesure|mesurer|indique|constate|measures?)\b", "MESURER", +1, None),
    (r"\b(?:definit|definir|designe|signifie|defines?|means?)\b", "DEFINIR", +1, None),
    (r"\b(?:suppose|supposer|presume|assumes?)\b", "SUPPOSER", +1, "EPISTEMIQUE"),
    (r"\b(?:prevoit|prevoir|predit|predicts?|forecasts?)\b", "PREVOIR", +1, None),
    (r"\b(?:ignore|ignorer|meconnait|ignores?)\b", "IGNORER", -1, None),
    # Action & Flux (Famille 5)
    (r"\b(?:reussit|reussir|parvient|parvenir|manages?\s+to|succeeds?)\b", "AGIR", +1, "REUSSIR"),
    (r"\b(?:echoue|echouer|manque\s+de|rate|fails?\s+to|failed)\b", "AGIR", -1, "ECHOUER"),
    (r"\b(?:utilise|utiliser|usage|vole|voler|faire\s+voler|suivi|suivre|acceder|acces|uses?|flies?|fly|access)\b", "UTILISER", +1, None),
    (r"\b(?:donne|donner|prete|preter|remet|vend|envoie|transfere|gives?|gave|hands?|handed|lends?|sends?)\b", "TRANSFERER", +1, None),
    (r"\b(?:possede|detient|detenir|owns?|has\s+the)\b", "POSSEDER", +1, None),
    (r"\b(?:produit|produire|produces?)\b", "PRODUIRE", +1, None),
    (r"\b(?:consomme|consommer|consumes?)\b", "CONSOMMER", +1, None),
    (r"\b(?:controle|controler|controls?)\b", "CONTROLER", +1, None),
    # Quantité & Comparaison (Famille 7)
    (r"\b(?:superieur|depasse|plus\s+grand|plus\s+cher|plus\s+rapide|plus\s+de|greater|higher|more\s+than|exceeds?)\b", "SUPERIEUR", +1, None),
    (r"\b(?:inferieur|moins\s+grand|moins\s+cher|moins\s+de|lower|less\s+than|fewer)\b", "INFERIEUR", +1, None),
    # Existence & Structure (Famille 1)
    (r"\b(?:situee?\s+a|partie\s+de|dans\s+le|au\s+canada|au\s+quebec|located\s+in|part\s+of)\b", "PARTIE_DE", +1, None),
    (r"\b(?:aucun\s+effet|absent|manque|sans\s+effet|no\s+significant\s+effect|no\s+effect|without)\b", "ABSENT_DE", -1, None),
    (r"\b(?:contient|inclut|comprend|contains?|includes?)\b", "CONTIENT", +1, None),
    (r"\b(?:est\s+un|est\s+une|sont\s+des|is\s+a|is\s+an)\b", "EST_UN", +1, None),
]

# Verrou anti-FN obligatoire (Patch #4) : ces tournures n'inversent JAMAIS la polarité de la proposition !
_NON_NEGATING_IDIOM_PAT = re.compile(
    r"\b(?:not\s+only|not\s+just|not\s+merely|not\s+simply|no\s+less\s+than|nothing\s+short\s+of|"
    r"cannot\s+wait|can't\s+wait|not\s+unlike|non\s+seulement|pas\s+seulement|pas\s+uniquement)\b",
    re.IGNORECASE,
)

# Marqueurs aspectuels EN/FR projetant CESSER (t_avant=+1, t_apres=-1) — Patch #2
# Exclut explicitement "formerly known as / called / named" (simple renommage, pas cessation d'existence !)
_CESSATION_EN_FR_PAT = re.compile(
    r"\b(?:formerly(?!\s+(?:known|called|named|titled)\b)|used\s+to|no\s+longer|ended\s+in|ended\s+on|cancelled|canceled|disbanded|defunct|"
    r"abolished|repealed|retired|died\s+in|died\s+on|deceased|ceased\s+to|discontinued|closed\s+permanently|"
    r"demolished|extinct|was\s+a\s+former|is\s+a\s+former|autrefois|jadis|a\s+pris\s+fin|dissous|aboli|abrog[eé]|d[eé]c[eé]d[eé]|ferm[eé]\s+d[eé]finitivement)\b",
    re.IGNORECASE,
)

_NEG_CLAUSAL_PAT = re.compile(
    r"(?:\bne\s+|\bn')[a-zà-ÿ']+(?:\s+[a-zà-ÿ']+){0,2}\s+(?:pas|point|gu[eè]re|jamais|rien|aucun|aucune|plus)\b|"
    r"\b(?:n'est|est|sont|fait|peut|doit|a|ont|empeche|emp[eê]che)\s+pas\b|"
    r"\b(?:aucun|aucune|jamais|nullement|sans\s+(?:effet|permis|preuve)|"
    r"not|never|no\s+significant|no\s+effect|no\s+longer|none|neither|nor|"
    r"cannot|can't|don't|doesn't|didn't|won't|wouldn't|couldn't|shouldn't|isn't|aren't|wasn't|weren't|hasn't|haven't|hadn't|"
    r"unable\s+to|ineligible|incapable|failed\s+to|fails\s+to|lacks?|lacking)\b",
    re.IGNORECASE,
)

def has_effective_negation(clause: str) -> bool:
    """Détecte la négation réelle en neutralisant d'abord 'not only / not just / non seulement' (Verrou anti-FN)."""
    masked = _NON_NEGATING_IDIOM_PAT.sub(" ", clause)
    return bool(_NEG_CLAUSAL_PAT.search(masked))

# Quantificateurs descendants (inversent la monotonie) vs ascendants
_QUANT_DESC_PAT = re.compile(r"\b(?:aucun|aucune|jamais|rarement|[àa]\s+peine|peu\s+de|moins\s+de|au\s+plus|seul|seule|uniquement|none|never|rarely|hardly|few|at\s+most|only|solely)\b", re.IGNORECASE)
_QUANT_ASC_PAT = re.compile(r"\b(?:tous|toutes|chaque|toujours|au\s+moins|plus\s+de|la\s+plupart|all|every|always|at\s+least|most)\b", re.IGNORECASE)
_NEG_PARTIELLE_UNIV_PAT = re.compile(
    r"\b((?:tous|toutes)\s+(?:les\s+)?[a-zà-ÿ'-]{2,30}(?:\s+(?:de|du|des|d'|en|dans|au|aux|[àa])\s+(?:la\s+|le\s+|les\s+|l')?[a-zà-ÿ'-]{2,30}){0,2}|chaque\s+[a-zà-ÿ'-]{2,30})\s+"
    r"(?:ne\s+|n')([a-zà-ÿ']+(?:\s+[a-zà-ÿ']+){0,2})\s+pas\s+([^,.;!?]{2,80})|"
    r"\bnot\s+all\s+([a-z'-]{2,30})\s+([^,.;!?]{2,80})",
    re.IGNORECASE,
)

# Irréel du passé FR/EN (actif ET passif : "Si X avait <pp>..., Y aurait (été) <pp>")
_IRREEL_PASSE_PAT = re.compile(
    r"\bsi\s+(.{3,90}?)\s+(?:avait|avaient|[eé]tait|[eé]taient)\s+(.{3,90}?),\s*(.{3,110}?)\s+(?:aurait|auraient|serait|seraient)\s+(?:[eé]t[eé]\s+)?(.{3,90})|"
    r"\bif\s+(.{3,90}?)\s+had\s+(.{3,90}?),\s*(.{3,110}?)\s+would\s+have\s+(?:been\s+)?(.{3,90})",
    re.IGNORECASE,
)


def _detecter_strate(clause: str, modalite: str, prim: str) -> str:
    low = norm_ascii(clause)
    if modalite == "CONTREFACTUEL":
        return "EXT"
    if prim in ("OBLIGER", "INTERDIRE", "PERMETTRE", "SANCTIONNER") or re.search(
        r"\b(?:doit|doivent|faut|urgent|urgente|indispensable|indispensables|inacceptable|meilleur|devrait|"
        r"il\s+convient|il\s+importe|il\s+s'impose|il\s+est\s+temps|etendre\s+cette\s+mesure|should|must|ought)\b",
        low,
    ):
        return "NORM"
    if prim == "DEFINIR" or re.search(r"\b(?:se\s+definit\s+comme|designe|par\s+definition|on\s+appelle|is\s+defined\s+as)\b", low):
        return "DEF"
    if prim in ("PREVOIR",) or re.search(r"\b(?:va\s+entrainer|provoquera|sera|finira\s+par|pourrait\s+causer|will\s+cause|predicts?)\b", low):
        return "EXT"
    if prim in ("CAUSER", "DECLENCHER", "INHIBER", "EMPECHER") and re.search(r"\b(?:parce\s+que|car|provoque|entraine|cause|mecanisme|because|causes?)\b", low):
        return "MEC"
    return "OBS"


def _detecter_modalite_5(clause: str) -> str:
    low = norm_ascii(clause)
    if _IRREEL_PASSE_PAT.search(clause) or re.search(r"\b(?:aurait\s+ete|aurait\s+[a-z]+|would\s+have)\b", low):
        return "CONTREFACTUEL"
    if re.search(r"\b(?:impossible|ne\s+peut\s+en\s+aucun\s+cas|cannot\s+possibly)\b", low):
        return "IMPOSSIBLE"
    if re.search(r"\b(?:probablement|vraisemblablement|selon\s+toute\s+vraisemblance|probably|likely)\b", low):
        return "PROBABLE"
    if re.search(r"\b(?:pourrait|pourraient|peut-etre|eventuellement|semble|semblent|suggere|might|may|could|possibly)\b", low):
        return "POSSIBLE"
    return "CERTAIN"


def _extract_nums_with_units(txt: str) -> List[Tuple[float, str]]:
    out: List[Tuple[float, str]] = []
    for m in re.finditer(r"\b(\d+(?:[.,]\d+)?)\s*(%|h\b|heures?|°c|km/h|\$|k\$|euros?|jours?|semaines?|mois|ans?)?", txt, re.I):
        try:
            v = float(m.group(1).replace(",", "."))
        except ValueError:
            continue
        unit = (m.group(2) or "").strip().lower()
        out.append((v, unit))
    return out


def _extract_temps(txt: str) -> str:
    hits = re.findall(
        r"\b(?:apr[eè]s\s+\d+\s*h|avant\s+\d+\s*h|[àa]\s+\d+\s*h|\d+\s*h\b|en\s+(?:janvier|f[eé]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[eé]cembre|\d{4})|depuis\s+[^,.;!?]{3,45}|12\s+semaines|20\d{2}|en\s+hiver|en\s+[eé]t[eé])\b",
        txt,
        re.I,
    )
    return "; ".join(dict.fromkeys(h.strip() for h in hits))


def _extract_perimetre(txt: str) -> str:
    hits = re.findall(
        r"\b(?:souris|essai\s+humain(?:\s+\d+\s+semaines)?|humains?|cohorte\s+[A-Za-z0-9_-]+|dans\s+le\s+secteur|au\s+qu[eé]bec|au\s+canada|pme\s*<?\s*\d+|en\s+hiver|chez\s+[^,.;!?]{3,30})\b",
        txt,
        re.I,
    )
    return " | ".join(dict.fromkeys(h.strip() for h in hits))


_TOPIC_HEAD_PAT = re.compile(
    r"^(?:the\s+|a\s+|an\s+|le\s+|la\s+|l'|les\s+)?([^,;:.!?]{2,55}?)\s+"
    r"(?:is|was|are|were|has|have|had|refers?\s+to|consists?|became|aired|premiered|stars?|est|[eé]tait|sont|a\s+[eé]t[eé]|d[eé]signe)\b",
    re.IGNORECASE,
)
_ANAPH_SUBJ_PAT = re.compile(
    r"\b(it|its|he|his|she|her|they|their|this|the\s+(?:show|series|film|movie|company|country|state|city|law|act|rule|song|book|novel|album|band|group|game|team|character|network|channel|organization|building|bridge|park|island|river|planet|species|animal|plant|drug|compound)|"
    r"il|elle|ils|elles|la\s+s[eé]rie|le\s+film|l'entreprise|le\s+projet|le\s+r[eè]glement|la\s+loi)\b",
    re.IGNORECASE,
)


def _extract_main_topic_entity(first_sentence: str) -> str:
    """Extrait l'entité sujet saillante de la phrase 1 d'un paragraphe (EN/FR)."""
    m = _TOPIC_HEAD_PAT.match(first_sentence.strip())
    if m:
        cand = m.group(1).strip(" ,;:\"'()")
        if 2 <= len(cand) <= 55 and norm_ascii(cand) not in {"it", "he", "she", "they", "there", "this", "il", "elle", "on"}:
            return cand
    # Repli : premier syntagme capitalisé
    mc = re.search(r"\b([A-ZÀ-Ÿ][a-zà-ÿA-ZÀ-Ÿ0-9' -]{2,35})\b", first_sentence)
    return mc.group(1).strip() if mc else ""


def _split_subclauses_with_roles(core: str) -> List[Tuple[str, str]]:
    """Découpe une phrase en sous-clauses typées `(texte, role)` : PRINCIPALE | CONCEDEE | POST_BUT.

    Respecte les frontières concessives (`although/though/while/whereas/despite/even though/bien que/malgré`)
    et adversatives (`but/however/yet/mais/cependant/pourtant/toutefois`), ainsi que `;` et `, ` quand suivi d'une clause.
    """
    s = core.strip(" .")
    if not s:
        return []

    # 1. Concession frontale : "Although/Though/Even though/Despite/While/Whereas/Bien que <A>, <B>"
    m_front = re.match(
        r"^(?:although|even\s+though|though|despite|while|whereas|bien\s+qu[e']|m[eê]me\s+si|malgr[eé])\s+(.+?),\s+(.+)$",
        s,
        re.IGNORECASE,
    )
    if m_front and len(m_front.group(1).strip()) >= 4 and len(m_front.group(2).strip()) >= 4:
        left_part = m_front.group(1).strip(" ,;")
        right_rest = m_front.group(2).strip(" ,;")
        # Re-découper éventuellement la partie droite si elle contient un pivot adversatif
        return [(left_part, "CONCEDEE")] + _split_subclauses_with_roles(right_rest)

    # 2. Pivot adversatif médian : "<A>, but/however/yet/mais/cependant/pourtant/toutefois <B>"
    #    (Attention : ne JAMAIS couper sur "not only ... but also" !)
    if not _NON_NEGATING_IDIOM_PAT.search(s):
        m_adv = re.search(
            r"^(.{5,}?)[,;]?\s+\b(?:but|however|yet|nevertheless|mais|cependant|pourtant|toutefois|n[eé]anmoins)\b[,]?\s+(.{5,})$",
            s,
            re.IGNORECASE,
        )
        if m_adv:
            a_part = m_adv.group(1).strip(" ,;")
            b_part = m_adv.group(2).strip(" ,;")
            # Découper aussi `a_part` s'il contient une clause indépendante avant ", ça / , il / , elle"
            m_acs = re.search(r"^(.{8,}?),\s+((?:ça|ca|il|elle|ils|elles)\s+.{6,})$", a_part, re.I)
            if m_acs:
                return [
                    (m_acs.group(1).strip(" ,;"), "PRINCIPALE"),
                    (m_acs.group(2).strip(" ,;"), "CONCEDEE"),
                    (b_part, "POST_BUT"),
                ]
            return [(a_part, "CONCEDEE"), (b_part, "POST_BUT")]

    # 3. Concession médiane : "<A>, although/though/while/whereas/même si/bien que <B>"
    m_med = re.search(
        r"^(.{5,}?)[,;]?\s+\b(?:although|even\s+though|though|while|whereas|m[eê]me\s+si|bien\s+qu[e'])\b\s+(.{5,})$",
        s,
        re.IGNORECASE,
    )
    if m_med:
        return [(m_med.group(1).strip(" ,;"), "PRINCIPALE"), (m_med.group(2).strip(" ,;"), "CONCEDEE")]

    # 4. Point-virgule ou virgule suivie d'un pronom sujet indépendant (", ça ", ", il ", ", elle ") -> deux clauses distinctes
    if ";" in s:
        segs = [p.strip(" ,;") for p in s.split(";") if len(p.strip()) >= 4]
        if len(segs) >= 2:
            return [(seg, "PRINCIPALE") for seg in segs]
    m_cs = re.search(r"^(.{8,}?),\s+((?:ça|ca|il|elle|ils|elles)\s+.{6,})$", s, re.I)
    if m_cs:
        return [(m_cs.group(1).strip(" ,;"), "PRINCIPALE"), (m_cs.group(2).strip(" ,;"), "PRINCIPALE")]

    return [(s, "PRINCIPALE")]


class CompilateurFramesISA:
    """Module 2 : Compile n'importe quel texte en `FrameISA` + projections Karttunen / Aspect / Irréel."""

    def __init__(self) -> None:
        self.lex_primitives: List[Tuple[str, str, int, Optional[str]]] = list(_LEX_PRIMITIVES)

    def ajouter_patch_primitive(self, motif_regex: str, primitive: str, polarite: int = +1, karttunen: Optional[str] = None) -> None:
        """Point d'extension Module 6 (Tiroir 2 : Primitive)."""
        if primitive not in PRIMITIVES_80:
            raise ValueError(f"Primitive hors ISA-80 : {primitive}")
        self.lex_primitives.insert(0, (motif_regex, primitive, polarite, karttunen))

    def _detecter_primitive(self, txt: str) -> Tuple[str, int, Optional[str]]:
        low = norm_ascii(txt)
        for pat, prim, pol, ksig in self.lex_primitives:
            if re.search(pat, low):
                return prim, pol, ksig
        return "AGIR", +1, None

    def compiler(self, texte: str, source_defaut: str = "AUTEUR", perimetre_defaut: str = "") -> ResultatCompilationISA:
        raw = (texte or "").strip()
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", raw) if s.strip()]
        frames: List[FrameISA] = []
        projections: List[ProjectionVerite] = []
        neg_partielles: List[Dict[str, str]] = []
        irreels: List[Dict[str, str]] = []
        fid_num = 0

        def _next_fid() -> str:
            nonlocal fid_num
            fid_num += 1
            return f"F{fid_num}"

        main_topic = _extract_main_topic_entity(sents[0]) if sents else ""

        for p_idx, sent in enumerate(sents):
            # --- 1. Détection de l'IRRÉEL DU PASSÉ ("Si X avait..., Y aurait (été)...") ---
            m_irr = _IRREEL_PASSE_PAT.search(sent)
            if m_irr:
                if m_irr.group(1):
                    ag_ant, act_ant, suj_cons, act_cons = m_irr.group(1).strip(), m_irr.group(2).strip(), m_irr.group(3).strip(), m_irr.group(4).strip(" .!?")
                else:
                    ag_ant, act_ant, suj_cons, act_cons = m_irr.group(5).strip(), m_irr.group(6).strip(), m_irr.group(7).strip(), m_irr.group(8).strip(" .!?")
                ant_txt = f"{ag_ant} {act_ant}"
                cons_txt = f"{suj_cons} {act_cons}"
                p_ant, _, _ = self._detecter_primitive(ant_txt)
                p_cons, _, _ = self._detecter_primitive(cons_txt)

                fid_a = _next_fid()
                fid_c = _next_fid()
                frames.append(FrameISA(
                    fid=fid_a, agent=ag_ant, primitive=p_ant, patient=act_ant,
                    polarite=-1, modalite="CONTREFACTUEL", temps=_extract_temps(ant_txt),
                    perimetre=perimetre_defaut or _extract_perimetre(sent),
                    source=source_defaut, strate="EXT", raw_clause=ant_txt, resolved_clause=ant_txt, phrase_idx=p_idx,
                ))
                frames.append(FrameISA(
                    fid=fid_c, agent=suj_cons, primitive=p_cons, patient=act_cons,
                    polarite=-1, modalite="CONTREFACTUEL", temps=_extract_temps(cons_txt),
                    perimetre=perimetre_defaut or _extract_perimetre(sent),
                    source=source_defaut, strate="EXT", raw_clause=cons_txt, resolved_clause=cons_txt, phrase_idx=p_idx,
                ))
                irreels.append({
                    "antecedent": ant_txt,
                    "consequent": cons_txt,
                    "ant_fid": fid_a,
                    "cons_fid": fid_c,
                })
                projections.append(ProjectionVerite(
                    cible_fid=fid_a, proposition=ant_txt, verdict_reel=-1, verdict_source=None,
                    source=source_defaut, justification="Irréel du passé : antécédent non réalisé (FAUX).",
                ))
                projections.append(ProjectionVerite(
                    cible_fid=fid_c, proposition=cons_txt, verdict_reel=-1, verdict_source=None,
                    source=source_defaut, justification="Irréel du passé : conséquent contrefactuel non réalisé (jamais OBS).",
                ))
                continue

            # --- 2. Détection de la source externe / polyphonie ("Selon X, ...") ---
            cur_source = source_defaut
            core = sent
            m_src = re.match(r"^\s*(?:selon|d'apr[eè]s|according\s+to)\s+([^,;:.!?]{2,45})[,:]\s*(.+)$", core, re.I)
            if m_src:
                cur_source = m_src.group(1).strip()
                core = m_src.group(2).strip()

            # Découper en sous-clauses typées (`PRINCIPALE | CONCEDEE | POST_BUT`) pour portée stricte de négation !
            sub_clauses = _split_subclauses_with_roles(core)
            last_agent = ""
            for cl, cl_role in sub_clauses:
                cl = cl.strip(" ,;.")
                if not cl:
                    continue
                # Résolution de coréférence simple sur phrases 2..N (it/he/she/they/the series -> sujet phrase 1)
                res_cl = cl
                if p_idx >= 1 and main_topic and norm_ascii(main_topic) not in norm_ascii(cl):
                    if _ANAPH_SUBJ_PAT.search(cl):
                        res_cl = f"{main_topic} : {cl}"
                low_cl = norm_ascii(cl)

                # --- 3. Détection de NÉGATION PARTIELLE SUR QUANTIFICATEUR UNIVERSEL ---
                m_np = _NEG_PARTIELLE_UNIV_PAT.search(cl)
                if m_np:
                    suj_u = (m_np.group(1) or m_np.group(4) or "").strip()
                    pred_u = (f"{m_np.group(2)} {m_np.group(3)}" if m_np.group(2) else (m_np.group(5) or "")).strip()
                    prim_u, _, _ = self._detecter_primitive(cl)
                    fid_u = _next_fid()
                    frames.append(FrameISA(
                        fid=fid_u, agent=suj_u, primitive=prim_u, patient=pred_u,
                        polarite=0, modalite="CERTAIN", quantif="NEGATION_PARTIELLE",
                        temps=_extract_temps(cl), perimetre=perimetre_defaut or _extract_perimetre(cl),
                        source=cur_source, strate="OBS", raw_clause=cl,
                    ))
                    neg_partielles.append({
                        "fid": fid_u,
                        "formule": f"EXISTE({suj_u}, NON {pred_u})",
                        "interdit": f"JAMAIS AUCUN({suj_u}, {pred_u})",
                        "clause": cl,
                    })
                    continue

                # --- 4. Détection des OPÉRATEURS ASPECTUELS EN 2 TEMPS (CESSER / COMMENCER / CONTINUER) ---
                m_asp = re.search(
                    r"^(.{2,45}?)\s+(n'a\s+pas\s+|ne\s+[a-zà-ÿ']+\s+pas\s+|a\s+|est\s+en\s+train\s+de\s+)?(cess[eé]|arr[eê]t[eé]|commenc[eé]|continu[eé])\s+(?:de\s+|d'|[àa]\s+)(.+)$",
                    cl,
                    re.I,
                )
                if m_asp:
                    ag_a = m_asp.group(1).strip()
                    last_agent = ag_a
                    neg_a = bool(m_asp.group(2) and "pas" in m_asp.group(2).lower())
                    v_asp = norm_ascii(m_asp.group(3))
                    cible_txt = m_asp.group(4).strip()
                    op_name = "CESSER" if v_asp.startswith(("cess", "arret")) else ("COMMENCER" if v_asp.startswith("commenc") else "CONTINUER")
                    proj_t = projeter_aspect(op_name, est_affirme=(not neg_a))
                    p_inner, _, _ = self._detecter_primitive(cible_txt)

                    fid_in = _next_fid()
                    fid_op = _next_fid()
                    frames.append(FrameISA(
                        fid=fid_in, agent=ag_a, primitive=p_inner, patient=cible_txt,
                        polarite=proj_t["t_apres"], modalite="CERTAIN", temps=_extract_temps(cible_txt),
                        perimetre=perimetre_defaut or _extract_perimetre(cl),
                        source=cur_source, strate="OBS", raw_clause=cible_txt,
                    ))
                    frames.append(FrameISA(
                        fid=fid_op, agent=ag_a, primitive="ARRETER" if op_name == "CESSER" else op_name,
                        patient=f"@{fid_in}", polarite=(-1 if neg_a else +1), modalite="CERTAIN",
                        source=cur_source, strate="OBS", raw_clause=cl, aspect_op=op_name,
                    ))
                    is_ext_src = (cur_source != "AUTEUR")
                    projections.append(ProjectionVerite(
                        cible_fid=fid_in,
                        proposition=f"{ag_a} : {cible_txt}",
                        verdict_reel=(0 if is_ext_src else proj_t["t_apres"]),
                        verdict_source=(proj_t["t_apres"] if is_ext_src else None),
                        source=cur_source,
                        t_avant=proj_t["t_avant"],
                        t_apres=proj_t["t_apres"],
                        justification=(
                            f"Aspect {op_name} ({'nié' if neg_a else 'affirmé'}) -> t_avant={proj_t['t_avant']:+d}, "
                            f"t_apres={proj_t['t_apres']:+d}"
                            + (f" — encapsulé uniquement dans Source={cur_source} (jamais fait nu)." if is_ext_src else ".")
                        ),
                    ))
                    continue

                # --- 5. Emboîtement Karttunen (Épistémique -> Implicatif -> Proposition cible) ---
                # Ex: "elle nie avoir empêché les inspecteurs d'accéder aux serveurs"
                m_nest = re.search(
                    r"^(.{2,35}?)\s+(n'a\s+pas\s+|ne\s+)?(nie|affirme|pr[eé]tend|croit|soutient|denies?|claims?)\s+(?:pas\s+)?"
                    r"(?:qu[e']\s*|avoir\s+)?(.+?)\s*\b(emp[eê]ch[eé]e?|interdit[e]?|refus[eé]e?|forc[eé]e?|r[eé]ussi|[eé]chou[eé]|prevented|failed|managed|forced)\s+"
                    r"(?:de\s+|d'|[àa]\s+)?(.+)$",
                    cl,
                    re.I,
                )
                if m_nest:
                    ag_outer = m_nest.group(1).strip()
                    if norm_ascii(ag_outer) in ("elle", "il", "ils", "elles") and last_agent:
                        ag_outer = last_agent
                    v_outer = norm_ascii(m_nest.group(3))
                    v_mid = norm_ascii(m_nest.group(5))
                    inner_txt = m_nest.group(6).strip()
                    # Identifier signature Karttunen du verbe intermédiaire
                    if v_mid.startswith(("empech", "interd", "refus", "prevent")):
                        mid_sig, mid_prim = "EMPECHER", "EMPECHER"
                    elif v_mid.startswith(("forc",)):
                        mid_sig, mid_prim = "FORCER", "OBLIGER"
                    elif v_mid.startswith(("reuss", "manag")):
                        mid_sig, mid_prim = "REUSSIR", "AGIR"
                    else:
                        mid_sig, mid_prim = "ECHOUER", "AGIR"

                    p_in, _, _ = self._detecter_primitive(inner_txt)
                    # L'agent externe (`ag_outer`) nie (pol=-1) ou affirme (pol=+1) le frame intermédiaire
                    outer_is_neg = v_outer.startswith(("nie", "deni")) or bool(m_nest.group(2))
                    # Projection Karttunen dans le référentiel de `ag_outer` : si outer nie EMPECHER -> si_niee de (-|0) = 0 (INDETERMINE) !
                    val_in_src, reason_k = projeter_karttunen(mid_sig, est_affirme=(not outer_is_neg))

                    fid_in = _next_fid()
                    fid_mid = _next_fid()
                    fid_out = _next_fid()
                    nested_src = f"{cur_source}->{ag_outer}" if cur_source != "AUTEUR" else ag_outer

                    frames.append(FrameISA(
                        fid=fid_in, agent="", primitive=p_in, patient=inner_txt,
                        polarite=0, modalite="POSSIBLE", source=nested_src, strate="OBS", raw_clause=inner_txt,
                    ))
                    frames.append(FrameISA(
                        fid=fid_mid, agent=ag_outer, primitive=mid_prim, patient=f"@{fid_in}",
                        polarite=(-1 if outer_is_neg else +1), modalite="CERTAIN",
                        source=nested_src, strate="OBS", raw_clause=f"{v_mid} {inner_txt}", karttunen_sig=mid_sig,
                    ))
                    frames.append(FrameISA(
                        fid=fid_out, agent=ag_outer, primitive=("NIER" if outer_is_neg else "AFFIRMER"),
                        patient=f"@{fid_mid}", polarite=+1, modalite="CERTAIN",
                        source=cur_source, strate="OBS", raw_clause=cl, karttunen_sig="EPISTEMIQUE",
                    ))
                    ag_inner = re.sub(r"\b(?:a|ont|avait|avaient|avoir|est|sont|n'a|ne|pas)\b", "", m_nest.group(4) or "", flags=re.I).strip(" ,;:")
                    prop_full = f"{ag_inner} {inner_txt}".strip() if ag_inner else inner_txt
                    verbe_stat = "nié" if outer_is_neg else "affirmé"
                    projections.append(ProjectionVerite(
                        cible_fid=fid_in,
                        proposition=prop_full,
                        verdict_reel=0,  # NIER/AFFIRMER est (0|0) => TOUJOURS encapsulé dans Source, jamais fait nu !
                        verdict_source=val_in_src,
                        source=ag_outer,
                        justification=(
                            f"Karttunen : NIER/AFFIRMER (0|0) encapsule uniquement dans Source={ag_outer}, "
                            f"et {mid_prim} ({TABLE_KARTTUNEN[mid_sig][:2]}) {verbe_stat} ne suffit pas à établir un fait indépendant ({reason_k})."
                        ),
                    ))
                    continue

                # --- 6. Clause standard compilée en FrameISA ---
                prim, pol_prim, ksig = self._detecter_primitive(cl)
                has_neg = has_effective_negation(cl)
                has_cess = bool(_CESSATION_EN_FR_PAT.search(cl))
                # Polarité effective : si négation syntaxique sur une primitive positive -> -1 ;
                # si double négation implicative (ex. "empêche pas") -> projection Karttunen (0) !
                if ksig == "EMPECHER" and has_neg and prim == "EMPECHER":
                    pol = 0
                elif has_neg:
                    pol = -pol_prim
                else:
                    pol = pol_prim

                mod = _detecter_modalite_5(cl)
                quant = "DESCENDANT" if _QUANT_DESC_PAT.search(cl) else ("UNIVERSEL" if _QUANT_ASC_PAT.search(cl) else "SINGULIER")
                strate = _detecter_strate(cl, mod, prim)
                nums = _extract_nums_with_units(cl)

                # Agent simple (tête avant verbe)
                m_ag = re.match(r"^(?:c'est\s+clair\s+que\s+)?([^,;]{2,45}?)\s+(?:proscrit|interdit|permet|autorise|r[eé]duit|augmente|bondi|doit|doivent|n'a|a\s+|est\s+|sont\s+)", cl, re.I)
                ag = m_ag.group(1).strip() if m_ag else ""
                if ag:
                    last_agent = ag

                fid = _next_fid()
                frames.append(FrameISA(
                    fid=fid,
                    agent=ag,
                    primitive=prim,
                    patient=cl,
                    polarite=pol,
                    modalite=mod,
                    quantif=quant,
                    temps=_extract_temps(cl),
                    perimetre=perimetre_defaut or _extract_perimetre(cl),
                    source=cur_source,
                    strate=strate,
                    raw_clause=cl,
                    resolved_clause=res_cl,
                    clause_role=cl_role,
                    phrase_idx=p_idx,
                    karttunen_sig=ksig,
                    aspect_op=("CESSER" if has_cess else None),
                    valeurs_numeriques=nums,
                ))

        return ResultatCompilationISA(
            texte=raw,
            frames=frames,
            projections=projections,
            negations_partielles=neg_partielles,
            irreels_du_passe=irreels,
        )
