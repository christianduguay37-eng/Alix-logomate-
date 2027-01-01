#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Module 4 — Planificateur de Requêtes DAG (<= 4 sauts) + Maillon Faible OR/SEUIL + MAILLON_MANQUANT.

Responsabilités :
  1. Classer l'opérateur demandé (`VERIF`, `CAUSE_RACINE`, `ETAT_FINAL`, `COMPARE`,
     `EXCEPTION`, `MULTI_SAUT`, `DIFF_SOURCES`, `AUDIT_CADRE`, `FALSIFICATION`).
  2. Chaînage multi-sauts borné à 4 sauts max sur le Module 3 (`GrapheTypeISA`) avec
     trace de preuve exacte `[Entité_1 --[ARETE(OR/SEUIL)]--> Entité_2 -> ...]`.
  3. Loi du maillon faible (Patch #4) :
       - 100 % arêtes `OR` -> verdict dur autorisé (`VERIF_CONFIRME` / `VERIF_REFUTE`).
       - >= 1 arête `SEUIL` dans la chaîne -> dégradation automatique en `HYPOTHESE_GRAPHE`
         (interdiction absolue d'émettre un `VERIF_REFUTE` ou `VERIF_CONFIRME` dur).
  4. Détection explicite `MAILLON_MANQUANT(Variable(Entité))` quand une arête `PREREQUIS` /
     `CONDITION_DE` requiert une valeur absente du texte et du graphe.
  5. Vérificateur Natural-Logic sur texte + question (`verifier_sur_texte`) intégrant
     Module 1 (décodeur) + Module 2 (80 primitives + Karttunen + Aspectuel + Irréel) +
     Module 3 (`EQUIVALENT` / `ANTONYME` / `IMPLIQUE` / seuils horaires & numériques).
"""

from __future__ import annotations

import collections
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii
from .m1_decodeur_signal import DecodeurSignalBrut
from .m2_isa_frames import (
    CompilateurFramesISA,
    FrameISA,
    ProjectionVerite,
    ResultatCompilationISA,
    has_effective_negation,
)
from .m3_graphe_type import AreteTypee, GrapheTypeISA, _canon


@dataclass
class ResultatPlanDAG:
    operateur: str
    statut: str                       # VERIF_CONFIRME | VERIF_REFUTE | VRAI_DANS_SOURCE_UNIQUEMENT | INDETERMINE | HYPOTHESE_GRAPHE | MAILLON_MANQUANT | NON_MENTIONNE
    reponse: str
    chaine_preuve: List[str] = field(default_factory=list)
    trust_chaine: str = "OR"          # OR | SEUIL | AUCUN
    maillon_manquant: Optional[str] = None
    source_encapsulee: Optional[str] = None
    t_avant: Optional[int] = None
    t_apres: Optional[int] = None
    confiance: float = 0.0


_STOP_MATCH: Set[str] = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "au", "aux", "en", "et", "ou",
    "a", "est", "sont", "etait", "a-t-il", "a-t-elle", "ont-ils", "est-il", "est-elle", "peut-on",
    "ce", "cet", "cette", "ces", "ca", "qui", "que", "quoi", "par", "pour", "dans", "sur", "avec",
    "sans", "ne", "pas", "plus", "moins", "tres", "bien", "mais", "donc", "si", "tous", "tout",
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "had",
    "will", "would", "could", "should", "can", "may", "not", "is", "be", "been", "do", "does", "did",
    "in", "on", "at", "to", "of", "by", "as", "or", "an", "it", "they", "them", "their", "there",
    "true", "false", "yes", "no", "what", "which", "who", "when", "where", "why", "how",
}


def _toks_clean(txt: str) -> Set[str]:
    out: Set[str] = set()
    for w in re.findall(r"[a-z0-9]{2,}", norm_ascii(txt)):
        if w in _STOP_MATCH:
            continue
        out.add(w)
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            out.add(w[:-1])
        if len(w) >= 5 and w.endswith(("ed", "ee", "er", "es")):
            out.add(w[:-2])
        elif len(w) >= 5 and w.endswith("e") and not w.endswith(("ie", "ue")):
            out.add(w[:-1])
        elif len(w) > 5 and w.endswith("ing"):
            out.add(w[:-3])
    return out


def _extract_hour(txt: str) -> Optional[float]:
    m = re.search(r"\b(\d{1,2})\s*h(?:\s*(\d{2}))?\b", txt, re.I)
    if m:
        h = float(m.group(1))
        mins = float(m.group(2)) / 60.0 if m.group(2) else 0.0
        return h + mins
    low = norm_ascii(txt)
    if re.search(r"\bminuit\b", low):
        return 24.0
    if re.search(r"\bmidi\b", low):
        return 12.0
    return None


_NUM_WORDS_EN_FR: Dict[str, int] = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14,
    "fifteen": 15, "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7,
    "huit": 8, "neuf": 9, "dix": 10, "onze": 11, "douze": 12,
}

# Verrou anti-FN : slots multi-valués où VALEUR_EXCLUSIVE ne doit JAMAIS s'appliquer
_MULTIVALUED_SLOT_PAT = re.compile(
    r"\b(?:star|starring|cast|actor|actress|appear|appeared|play|played|member|members|include|includes|"
    r"including|contain|contains|ingredient|ingredients|genre|genres|language|languages|one\s+of|among|"
    r"both|ever|any|at\s+least|more\s+than|over|under|less\s+than|fewer\s+than|up\s+to|"
    r"neighbor|neighbors|between|vs|against|co-written|co-created|also)\b",
    re.IGNORECASE,
)

# Prédicats fonctionnels à année ponctuelle unique
_PUNCTUAL_YEAR_EVENT_PAT = re.compile(
    r"\b(released|release|came\s+out|premiered|premiere|founded|created|born|died|built|opened|closed|"
    r"ended|started|published|established|aired|invented|discovered|signed|enacted|sorti|fond[eé]|n[eé]|mort)\b",
    re.IGNORECASE,
)

# Unités de quantité totale fonctionnelle
_COUNT_UNIT_PAT = re.compile(
    r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|twenty|"
    r"un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|douze)\s+"
    r"(seasons?|episodes?|books?|movies?|films?|novels?|parts?|volumes?|chapters?|states?|provinces?|"
    r"continents?|players?|legs?|hearts?|moons?|planets?|rings?|stripes?|albums?|sequels?|books?|saisons?|[eé]pisodes?|livres?)\b",
    re.IGNORECASE,
)

# Rangs ordinaux mutuellement exclusifs (normalisés)
_ORDINAL_RANK_GROUPS: Tuple[Dict[str, str], ...] = (
    {
        "first": "1", "1st": "1", "premier": "1", "premiere": "1",
        "second": "2", "2nd": "2", "deuxieme": "2",
        "third": "3", "3rd": "3", "troisieme": "3",
        "fourth": "4", "4th": "4", "quatrieme": "4",
        "fifth": "5", "5th": "5", "cinquieme": "5",
        "sixth": "6", "6th": "6", "seventh": "7", "7th": "7",
        "eighth": "8", "8th": "8", "ninth": "9", "9th": "9", "tenth": "10", "10th": "10",
    },
)

# Faux préfixes négatifs morphologiques anglais (verrou anti-FN)
_FALSE_MORPH_WORDS: Set[str] = {
    "include", "included", "includes", "including", "increase", "increased", "increases", "inside",
    "instead", "industry", "industrial", "index", "input", "interest", "interested", "interesting",
    "initial", "initially", "international", "internet", "income", "indeed", "indicate", "individual",
    "under", "until", "unit", "units", "union", "united", "universe", "university", "unique", "unless",
    "district", "distance", "discuss", "display", "distribute", "discover", "discovered", "disease",
    "important", "improve", "improved", "image", "imagine", "impact", "imperial", "implement",
    "island", "issue", "iron", "ireland", "nonetheless", "inflation", "influence", "inform", "information",
}


def _parse_int_word(w: str) -> Optional[int]:
    wl = norm_ascii(w)
    if wl in _NUM_WORDS_EN_FR:
        return _NUM_WORDS_EN_FR[wl]
    if wl.isdigit():
        return int(wl)
    return None


def _norm_unit(u: str) -> str:
    ul = norm_ascii(u)
    return ul[:-1] if len(ul) > 3 and ul.endswith("s") else ul


# Axes binaires exclusifs pour P1 piloté par le Focus + paires courtes P4_MORPH_EN
_BINARY_FOCUS_AXES: Tuple[Tuple[str, str], ...] = (
    ("north", "south"), ("northern", "southern"), ("east", "west"), ("eastern", "western"),
    ("left", "right"), ("before", "after"), ("more", "less"), ("higher", "lower"),
    ("older", "younger"), ("larger", "smaller"), ("longer", "shorter"), ("above", "below"),
    ("inside", "outside"), ("upper", "lower"), ("inner", "outer"), ("east", "west"),
    ("nord", "sud"), ("est", "ouest"), ("gauche", "droite"), ("avant", "apres"),
)

_SHORT_OPPOSITE_PAIRS: Tuple[Tuple[str, str], ...] = (
    ("same", "different"), ("true", "false"), ("alive", "dead"), ("active", "inactive"),
    ("public", "private"), ("legal", "illegal"), ("fiction", "nonfiction"),
    ("official", "unofficial"), ("related", "unrelated"), ("direct", "indirect"),
    ("valid", "invalid"), ("visible", "invisible"), ("possible", "impossible"),
    ("eligible", "ineligible"), ("complete", "incomplete"), ("known", "unknown"),
    ("lawful", "unlawful"), ("authorized", "unauthorized"), ("married", "unmarried"),
    ("available", "unavailable"), ("dependent", "independent"), ("compatible", "incompatible"),
)

_ENUM_OR_RANGE_YEAR_PAT = re.compile(
    r"(?:\b\d{4}\s*[-–—]\s*\d{4}\b|\b(?:from|between)\s+\d{4}\s+(?:to|and)\s+\d{4}\b|"
    r"\b\d{4}\s*,\s*\d{4}(?:\s*,\s*(?:and\s+)?\d{4})+\b)",
    re.IGNORECASE,
)
_ENUM_OR_RANGE_CARD_PAT = re.compile(
    r"(?:\b\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*(?:and\s+)?\d{1,3})+\b|\b(?:from|between)\s+\d{1,3}\s+(?:to|and)\s+\d{1,3}\b)",
    re.IGNORECASE,
)


def extraire_sujet_focus_question(q_clean: str) -> Tuple[str, str]:
    """Sépare mécaniquement `(Sujet, Focus)` dans une question oui/non EN ou FR."""
    q = q_clean.strip().rstrip("?!.")
    ql = norm_ascii(q)

    # 1. EN : "Is/Are/Was/Were there <Focus> of/in <Sujet>" -> Focus = <Focus>
    m_th = re.match(r"^(?:is|are|was|were|will)\s+there\s+(?:a|an|any)?\s*(.+?)\s+(?:of|in|for|on)\s+(.+)$", ql)
    if m_th:
        return m_th.group(2).strip(), m_th.group(1).strip()

    # 2. EN : "Do/Does/Did/Can/Could/Will/Would/Has/Have + [Sujet] + [Verbe/Focus]"
    m_do = re.match(
        r"^(?:do|does|did|can|could|will|would|should|has|have|had)\s+"
        r"((?:the\s+|a\s+|an\s+)?[a-z0-9'-]+(?:\s+[a-z0-9'-]+){0,4}?)\s+"
        r"((?:still|currently|actually|ever|legally|really|only|also|have|has|had|be|been|take|make|come|go|get|use|allow|require|exist|live|work|play|star|appear|contain|include|belong|border|fly|run|open|close|end|start|begin|happen|occur|cause|reduce|increase|produce|need|want|own|win|lose|die|kill|write|direct|create|invent|release|publish|air|hold|wear|eat|drink|speak|pay|cost|sell|buy|give|send|cover|support|mean|refer|equal|exceed|match|share|follow|lead|serve|act|become|remain|stay|still)\b.+)$",
        ql,
    )
    if m_do:
        return m_do.group(1).strip(), m_do.group(2).strip()

    # 3. EN : "Is/Are/Was/Were + [Sujet] + [Focus]" (coupe sur marqueur de prédicat ou après NP sujet court)
    m_be = re.match(
        r"^(?:is|are|was|were)\s+((?:the\s+|a\s+|an\s+)?[a-z0-9'-]+(?:\s+[a-z0-9'-]+){0,3}?)\s+"
        r"((?:a|an|the|in|on|at|from|still|currently|now|today|part|one|based|located|made|written|directed|created|invented|released|founded|born|dead|alive|legal|illegal|true|false|real|fictional|same|different|more|less|higher|lower|older|younger|larger|smaller|longer|shorter|north|south|east|west|before|after|above|below|inside|outside|public|private|active|open|closed|banned|allowed|permitted|mandatory|optional|federal|cancelled|canceled|defunct|eligible|ineligible|considered|known|called|used|related|able|unable|still)\b.+)$",
        ql,
    )
    if m_be:
        return m_be.group(1).strip(), m_be.group(2).strip()

    # 4. FR : "Est-ce que [Sujet] [Verbe/Focus]" ou "Peut-on [Focus]"
    m_fr1 = re.match(r"^(?:est-ce\s+vrai\s+qu[e']|est-ce\s+qu[e'])\s*([^,;]{2,35}?)\s+((?:est|sont|a|ont|peut|doit|fait|reduit|augmente|applique|redige|interdit|permet|compte)\b.+)$", ql)
    if m_fr1:
        return m_fr1.group(1).strip(), m_fr1.group(2).strip()
    m_fr2 = re.match(r"^(?:peut-on|doit-on|faut-il)\s+(.+)$", ql)
    if m_fr2:
        return "", m_fr2.group(1).strip()

    # Repli générique : couper aux 2-3 premiers mots après auxiliaire
    toks = ql.split()
    if len(toks) >= 4 and toks[0] in {"is", "are", "was", "were", "do", "does", "did", "can", "could", "has", "have", "will", "would"}:
        cut = min(3, len(toks) - 2)
        return " ".join(toks[1:cut]), " ".join(toks[cut:])
    return "", ql


def _detect_morph_negation_flip(clause_txt: str, focus_txt: str) -> Optional[str]:
    """Patch #4 sur Focus : préfixes négatifs EN (`un-/in-/im-/il-/ir-/non-/dis-`) + paires opposées courtes."""
    c_words = set(re.findall(r"[a-z]{4,}", norm_ascii(clause_txt)))
    f_words = set(re.findall(r"[a-z]{4,}", norm_ascii(focus_txt)))
    if not c_words or not f_words:
        return None
    # 1. Paires courtes fréquentes directement sur les lemmes du Focus
    for a, b in _SHORT_OPPOSITE_PAIRS:
        if (a in f_words and b in c_words and b not in f_words and a not in c_words):
            return f"{a} vs {b}"
        if (b in f_words and a in c_words and a not in f_words and b not in c_words):
            return f"{b} vs {a}"
    # 2. Paires préfixales morphologiques EN
    for pref in ("un", "in", "im", "il", "ir", "non", "dis"):
        for w in c_words:
            if w in _FALSE_MORPH_WORDS or not w.startswith(pref):
                continue
            root = w[len(pref):]
            if len(root) >= 4 and root in f_words and w not in f_words:
                return f"{w} vs {root}"
        for w in f_words:
            if w in _FALSE_MORPH_WORDS or not w.startswith(pref):
                continue
            root = w[len(pref):]
            if len(root) >= 4 and root in c_words and w not in c_words:
                return f"{root} vs {w}"
    return None


def _extract_ngrams_1_2(txt: str) -> Set[str]:
    ws = re.findall(r"[a-z][a-z'-]*", norm_ascii(txt))
    out: Set[str] = set(ws)
    for i in range(len(ws) - 1):
        out.add(f"{ws[i]} {ws[i+1]}")
    return out


def _check_present_vs_ceased(best_fr: FrameISA, question_clean: str, subj_toks: Optional[Set[str]] = None) -> Optional[str]:
    """Patch #2 : Question au présent actuel vs clause projetant CESSER (`t_apres = -1`), avec garde Sujet."""
    if best_fr.aspect_op != "CESSER":
        return None
    q_low = norm_ascii(question_clean)
    # 1. La question doit être au présent (jamais au passé ou sur l'historique)
    if not re.match(r"^(?:is|are|does|do|can|est-ce\s+que|est-il|est-elle|sont-ils)\b", q_low):
        return None
    if re.search(r"\b(?:was|were|did|ever|previously|formerly|used\s+to|originally|history|back\s+in|in\s+19\d\d|in\s+20[01]\d)\b", q_low):
        return None
    # 2. Anti-FN : si la question demande ELLE-MÊME si c'est fini/annulé/mort ("Is X cancelled/dead/defunct?"), NE PAS inverser !
    if re.search(r"\b(?:cancelled|canceled|ended|dead|died|deceased|defunct|disbanded|retired|abolished|repealed|closed|extinct|former|over|demolished|annule|mort|ferme)\b", q_low):
        return None
    # 3. Garde Sujet grammatical (Option 1) : en multi-phrases, le marqueur d'arrêt doit porter sur le Sujet principal
    #    (ou son pronom sujet nominatif résolu "It/He/She/They"), JAMAIS sur un possessif subordonné ("Its co-founder died",
    #    "His brother retired") ni sur un personnage/événement secondaire sans lien au sujet de la question !
    raw_low = norm_ascii(best_fr.raw_clause)
    if re.match(r"^(?:its|his|her|their)\s+[a-z][a-z'-]+", raw_low):
        return None
    if subj_toks:
        # Vérifier le sujet grammatical qui précède le verbe/marqueur d'arrêt (pas n'importe quel mot en fin de phrase)
        res_low = norm_ascii(best_fr.resolved_clause or best_fr.raw_clause)
        m_cess = re.search(
            r"\b(?:formerly|used\s+to|no\s+longer|ended|cancelled|canceled|disbanded|defunct|abolished|repealed|retired|died|ceased|closed\s+down|shut\s+down|demolished|extinct)\b",
            res_low,
        )
        pre_verb = res_low[: m_cess.start()] if m_cess else res_low
        pre_toks = _toks_clean(pre_verb)
        # Si un sujet différent précède le verbe d'arrêt sans contenir le sujet de la question -> bloquer !
        if pre_toks and not (subj_toks & pre_toks):
            return None
        # Vérifier aussi que le sujet de la question apparaît bien dans la clause résolue
        if not (subj_toks & _toks_clean(res_low)):
            return None
    # 4. Déclencher sur marqueur de persistance présent OU question d'état courant
    if re.search(r"\b(?:still|currently|today|now|alive|on\s+the\s+air|exist|exists|open|active|legal|in\s+business|running|together|married|playing|toujours|encore|actuellement|en\s+vigueur)\b", q_low) or re.match(
        r"^(?:is|are|does)\s+[a-z0-9' -]{2,35}\s+(?:a|an|the|in|on|at|still|legal|allowed|open|available|active)\b", q_low
    ):
        return f"CESSER(t_apres=-1) dans « {best_fr.raw_clause[:95]} » contredit la question au présent"
    return None


def _check_functional_value_contrast(
    passage_raw: str,
    cand_fr: FrameISA,
    question_raw: str,
    focus_txt: str,
    graphe: GrapheTypeISA,
) -> Optional[str]:
    """Patch #1 (Tiroir 4) piloté par le Focus : année, cardinal/ordinal isolé, axe binaire, capitale/créateur.

    Verrou anti-FN obligatoire : jamais sur slots multi-valués, énumérations (`A, B, and C`) ni plages (`2012–2018`).
    """
    q_low = norm_ascii(question_raw)
    foc_low = norm_ascii(focus_txt or question_raw)
    p_low = norm_ascii(passage_raw)
    f_low = norm_ascii(cand_fr.raw_clause)

    # VERROU ANTI-FN OBLIGATOIRE : bloquer les slots multi-valués et les questions à seuil ouvert
    if _MULTIVALUED_SLOT_PAT.search(q_low):
        return None
    # Verrous anti-énumération/plage séparés (une plage d'années ne bloque pas un cardinal de saisons !)
    cand_has_year_range = bool(_ENUM_OR_RANGE_YEAR_PAT.search(cand_fr.raw_clause))
    cand_has_card_range = bool(_ENUM_OR_RANGE_CARD_PAT.search(cand_fr.raw_clause))

    # A. Année 4 chiffres dans le Focus (générique, pas limité à 3 verbes figés !)
    if not re.search(r"\b(?:since|before|after|between|from|until|by|during)\s+(?:1[5-9]\d{2}|20\d{2})\b", foc_low):
        q_years = re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", foc_low)
        if q_years:
            p_years_all = set(re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", p_low))
            f_years = re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", f_low)
            if f_years and not cand_has_year_range and len(set(f_years)) == 1 and not any(y in p_years_all for y in q_years):
                if not re.search(r"\b(1[5-9]\d{2}|20\d{2})\s*(?:,|and)\s*(1[5-9]\d{2}|20\d{2})\b", p_low):
                    return f"VALEUR_EXCLUSIVE(année Focus) : passage={f_years[0]} != question={q_years[0]}"

    # B. Quantité totale / cardinal isolé avec unité dans le Focus (ex. "4 seasons" vs "3 seasons", "season 4" vs "season 3")
    q_counts = _COUNT_UNIT_PAT.findall(foc_low)
    if q_counts and not cand_has_card_range:
        p_counts = _COUNT_UNIT_PAT.findall(p_low)
        for qn_s, qu_s in q_counts:
            qn = _parse_int_word(qn_s)
            qu = _norm_unit(qu_s)
            if qn is None:
                continue
            same_unit_p = [_parse_int_word(pn_s) for pn_s, pu_s in p_counts if _norm_unit(pu_s) == qu and _parse_int_word(pn_s) is not None]
            if same_unit_p and qn not in same_unit_p:
                if not re.search(r"\b(?:at\s+least|over|more\s+than|at\s+most|nearly|around|about)\s+" + re.escape(str(same_unit_p[0])), p_low):
                    return f"VALEUR_EXCLUSIVE(quantité {qu}) : passage={same_unit_p[0]} != question={qn}"

    # B2. Pattern inversé "season 4" / "part 3" / "episode 5" dans le Focus
    m_rev_q = re.search(r"\b(season|series|part|chapter|volume|book|episode|phase|tier|level|saison|partie)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\b", foc_low)
    if m_rev_q and not cand_has_card_range:
        u_r = _norm_unit(m_rev_q.group(1))
        qn_r = _parse_int_word(m_rev_q.group(2))
        if qn_r is not None:
            p_same = [_parse_int_word(pn) for pn, pu in _COUNT_UNIT_PAT.findall(p_low) if _norm_unit(pu) == u_r and _parse_int_word(pn) is not None]
            # Si le passage dit "3 seasons" et la question demande "is there a season 4" -> qn_r (4) > max total (3) !
            if p_same and qn_r > max(p_same) and str(qn_r) not in p_low:
                return f"VALEUR_EXCLUSIVE({u_r} total) : max passage={max(p_same)} < question={qn_r}"

    # C. Rang ordinal isolé dans le Focus (first/1st vs second/2nd vs third/3rd ...)
    for ord_map in _ORDINAL_RANK_GROUPS:
        q_ords = {ord_map[w] for w in re.findall(r"\b[a-z0-9]+\b", foc_low) if w in ord_map}
        f_ords = {ord_map[w] for w in re.findall(r"\b[a-z0-9]+\b", f_low) if w in ord_map}
        if q_ords and f_ords and not (q_ords & f_ords):
            p_ords_all = {ord_map[w] for w in re.findall(r"\b[a-z0-9]+\b", p_low) if w in ord_map}
            if not (q_ords & p_ords_all):
                return f"VALEUR_EXCLUSIVE(rang ordinal) : passage={sorted(f_ords)} != question={sorted(q_ords)}"

    # D. Axes binaires directionnels / exclusifs dans le Focus (north/south, east/west, left/right, before/after, more/less, higher/lower...)
    foc_words = set(re.findall(r"[a-z]{3,}", foc_low))
    f_words = set(re.findall(r"[a-z]{3,}", f_low))
    p_words = set(re.findall(r"[a-z]{3,}", p_low))
    for pa, pb in _BINARY_FOCUS_AXES:
        if pa in foc_words and pb not in foc_words:
            # Ne pas réfuter si le passage contient les deux pôles ("north and south") ou déjà pa
            if pb in f_words and pa not in p_words:
                return f"VALEUR_EXCLUSIVE(axe binaire Focus) : passage='{pb}' != question='{pa}'"
        elif pb in foc_words and pa not in foc_words:
            if pa in f_words and pb not in p_words:
                return f"VALEUR_EXCLUSIVE(axe binaire Focus) : passage='{pa}' != question='{pb}'"

    # E. Slot fonctionnel CAPITALE UNIQUE (insensible à la casse)
    m_cap_q = re.search(r"\bis\s+([a-z][a-z' -]{2,28}?)\s+the\s+capital\s+of\s+([a-z][a-z' -]{2,28})", q_low)
    if m_cap_q:
        city_q = m_cap_q.group(1).strip()
        if city_q not in _STOP_MATCH and city_q not in p_low and re.search(r"\bcapital\b", p_low):
            return f"VALEUR_EXCLUSIVE(capitale unique) : '{city_q}' absent comme capitale dans le passage"

    # F. Slot fonctionnel CRÉATEUR / AUTEUR UNIQUE (insensible à la casse)
    m_cr_q = re.search(r"\b(?:written|directed|created|invented|composed|painted)\s+by\s+([a-z][a-z'. -]{2,32})", q_low)
    if m_cr_q:
        creator_q = m_cr_q.group(1).strip(" ?.")
        words_cr = [w for w in creator_q.split() if len(w) >= 3 and w not in _STOP_MATCH]
        last_name = words_cr[-1] if words_cr else ""
        if last_name and last_name not in p_low and re.search(r"\b(?:written|directed|created|invented|composed|painted)\s+by\b", p_low):
            return f"VALEUR_EXCLUSIVE(créateur unique) : '{creator_q}' absent du passage"

    return None


def _negation_in_focus_subsegment(clause_raw: str, focus_toks: Set[str]) -> bool:
    """Verrou de portée strict (Patch #2) : la négation doit résider dans le MÊME sous-segment que le Focus."""
    if not has_effective_negation(clause_raw):
        return False
    # Si pas de virgule interne, vérifier simplement que la clause partage au moins 1 token du Focus
    segs = [s.strip() for s in clause_raw.split(",") if s.strip()]
    if len(segs) <= 1:
        return bool(_toks_clean(clause_raw) & focus_toks)
    # Avec virgules : vérifier qu'au moins un segment contenant la négation porte AUSSI un token du Focus
    for seg in segs:
        if has_effective_negation(seg) and (_toks_clean(seg) & focus_toks):
            return True
    return False


def _check_partition_incompatibility(
    passage_raw: str,
    best_fr: FrameISA,
    question_raw: str,
    graphe: GrapheTypeISA,
) -> Optional[str]:
    """Patch #3 (Tiroir 3) : Collision sur partition fermée disjointe OR (avec verrous anti-FN)."""
    q_low = norm_ascii(question_raw)
    p_low = norm_ascii(passage_raw)
    if _MULTIVALUED_SLOT_PAT.search(q_low) or re.search(r"\bborders?\b", q_low):
        return None
    # Anti-FN "based on a true story" / "inspired by real events"
    if re.search(r"\b(?:based\s+on|inspired\s+by)\b", q_low):
        return None

    q_terms = _extract_ngrams_1_2(question_raw)
    f_terms = _extract_ngrams_1_2(best_fr.raw_clause)
    p_terms = _extract_ngrams_1_2(passage_raw)

    q_part = [t for t in q_terms if t in graphe._partitions_or]
    f_part = [t for t in f_terms if t in graphe._partitions_or]
    if not q_part or not f_part:
        return None

    for tq in q_part:
        # Verrou anti-FN : si le terme de la question (ou un équivalent OR) apparaît DÉJÀ dans le passage, pas de substitution simple !
        eq_q = graphe.classe_equivalence(tq, or_uniquement=True)
        if any(e in p_terms for e in eq_q):
            continue
        for tp in f_part:
            part_hit = graphe.sont_incompatibles_or(tp, tq)
            if part_hit is not None:
                return f"{part_hit} ({tp} ⊥ {tq})"
    return None


def _extract_hour_threshold(txt: str) -> Optional[Tuple[str, float]]:
    m = re.search(r"\b(apr[eè]s|avant|d[eè]s|[àa]\s+partir\s+de|after|before)\s+(\d{1,2})\s*h\b", txt, re.I)
    if not m:
        return None
    prep = norm_ascii(m.group(1))
    val = float(m.group(2))
    op = ">" if prep in ("apres", "after") else (">=" if "partir" in prep or prep == "des" else "<")
    return op, val


class PlanificateurDAG:
    """Module 4 : Planification bornée (<= 4 sauts), loi du maillon faible & vérification Natural Logic."""

    def __init__(
        self,
        graphe: GrapheTypeISA,
        decodeur: Optional[DecodeurSignalBrut] = None,
        compilateur: Optional[CompilateurFramesISA] = None,
        max_hops: int = 4,
    ) -> None:
        self.graphe = graphe
        self.decodeur = decodeur or DecodeurSignalBrut()
        self.compilateur = compilateur or CompilateurFramesISA()
        self.max_hops = max(1, min(4, int(max_hops)))

    @staticmethod
    def classer_operateur(question: str) -> str:
        low = norm_ascii(question)
        if re.search(r"\b(fais un audit|audit|angles morts|strates|sophismes|sauts illegaux)\b", low):
            return "AUDIT_CADRE"
        if re.search(r"\b(contre-exemple|falsifi|refuter cette these)\b", low):
            return "FALSIFICATION"
        if re.search(r"\b(compare les sources|source a|source b|desaccord|arbitre)\b", low):
            return "DIFF_SOURCES"
        if re.search(r"\b(cause racine|cause premiere|origine)\b", low):
            return "CAUSE_RACINE"
        if re.search(r"\b(etat final|etat initial|a la fin|au depart)\b", low):
            return "ETAT_FINAL"
        if re.search(r"\b(exception|sauf si|annule)\b", low):
            return "EXCEPTION"
        if re.search(r"\b(plus [a-z]+ que|moins [a-z]+ que|le plus|le moins)\b", low):
            return "COMPARE"
        return "VERIF"

    # ------------------------------------------------------------------
    # 1. CHAÎNAGE MULTI-SAUTS SUR GRAPHE TYPÉ (<= 4 SAUTS + MAILLON FAIBLE)
    # ------------------------------------------------------------------

    def chercher_chaine_graphe(
        self,
        depart: str,
        cible: str,
        types_autorises: Tuple[str, ...] = ("PARTIE_DE", "EST_UN", "IMPLIQUE", "EQUIVALENT", "CAUSE"),
    ) -> Optional[Tuple[List[AreteTypee], str]]:
        """BFS borné à <= 4 sauts ; retourne `(chemin_aretes, trust_maillon_faible)` en priorisant 100 % OR."""
        ks, kd = _canon(depart), _canon(cible)
        if ks == kd:
            return [], "OR"

        # Chercher d'abord une chaîne 100 % OR (toujours prioritaire sur une chaîne SEUIL !)
        for only_or in (True, False):
            q = collections.deque([(ks, [])])
            visited = {ks}
            while q:
                cur, path = q.popleft()
                if len(path) >= self.max_hops:
                    continue
                for t_ar in types_autorises:
                    for edge in self.graphe.voisins(cur, t_ar, or_uniquement=only_or):
                        # Vérifier une éventuelle EXCEPTION_DE(OR) qui court-circuite l'héritage EST_UN
                        if t_ar == "EST_UN":
                            excs = self.graphe.voisins(ks, "EXCEPTION_DE", or_uniquement=True)
                            if any(ex.dst == edge.dst for ex in excs):
                                continue
                        new_path = path + [edge]
                        if edge.dst == kd:
                            trust = "OR" if all(e.est_or for e in new_path) else "SEUIL"
                            return new_path, trust
                        if edge.dst not in visited:
                            visited.add(edge.dst)
                            q.append((edge.dst, new_path))
        return None

    def verifier_relation_graphe(self, entite: str, cible: str) -> ResultatPlanDAG:
        """Évalue si `entite` satisfait `cible` (spatial PARTIE_DE, héritage EST_UN/IMPLIQUE, ou PREREQUIS)."""
        # 1. Vérifier s'il existe un PREREQUIS / CONDITION_DE attaché à `cible`
        prereqs = self.graphe.voisins(cible, "PREREQUIS", or_uniquement=False)
        if prereqs:
            return self._verifier_prerequis(entite, cible, prereqs)

        # 2. Chaînage multi-sauts borné <= 4 sauts avec loi du maillon faible
        found = self.chercher_chaine_graphe(entite, cible)
        if found is not None:
            path, trust = found
            trace = [
                f"{self.graphe.label(e.src)} --[{e.detail or e.type_arete}({e.tier})]--> {self.graphe.label(e.dst)}"
                for e in path
            ]
            if trust == "OR":
                return ResultatPlanDAG(
                    operateur="MULTI_SAUT",
                    statut="VERIF_CONFIRME",
                    reponse=f"Oui, prouvé en {len(path)} saut(s) 100 % OR : {' ; '.join(trace)}.",
                    chaine_preuve=trace,
                    trust_chaine="OR",
                    confiance=0.98,
                )
            else:
                return ResultatPlanDAG(
                    operateur="MULTI_SAUT",
                    statut="HYPOTHESE_GRAPHE",
                    reponse=(
                        f"Hypothèse uniquement (loi du maillon faible : au moins une arête SEUIL dans la chaîne "
                        f"interdit un verdict dur) : {' ; '.join(trace)}."
                    ),
                    chaine_preuve=trace,
                    trust_chaine="SEUIL",
                    confiance=0.55,
                )

        # 3. Vérifier une incompatibilité directe 100 % OR
        for e in self.graphe.voisins(entite, "INCOMPATIBLE", or_uniquement=True):
            if e.dst == _canon(cible):
                tr = [f"{self.graphe.label(e.src)} --[INCOMPATIBLE(OR)]--> {self.graphe.label(e.dst)}"]
                return ResultatPlanDAG(
                    operateur="MULTI_SAUT",
                    statut="VERIF_REFUTE",
                    reponse=f"Non, incompatibilité prouvée (OR) : {tr[0]}.",
                    chaine_preuve=tr,
                    trust_chaine="OR",
                    confiance=0.97,
                )

        return ResultatPlanDAG(
            operateur="MULTI_SAUT",
            statut="MAILLON_MANQUANT",
            reponse=f"MAILLON_MANQUANT(Lien({entite}, {cible})) : aucune chaîne prouvée en <= {self.max_hops} sauts.",
            trust_chaine="AUCUN",
            maillon_manquant=f"Lien({entite}, {cible})",
            confiance=0.0,
        )

    def _verifier_prerequis(self, entite: str, cible: str, prereqs: List[AreteTypee]) -> ResultatPlanDAG:
        ent_lbl = self.graphe.label(_canon(entite))
        for pr in prereqs:
            req_lbl = self.graphe.label(pr.dst)
            # Extraire nom de variable + seuil depuis `Revenu_inférieur_50k` / `Age_supérieur_18`
            m_cond = re.match(
                r"^([A-Za-zÀ-ÿ]+)[_\s]+(inferieur|inf[eé]rieur|superieur|sup[eé]rieur|egal|[eé]gal|max|min)[_\s]+(\d+(?:[.,]\d+)?)(k)?",
                req_lbl,
                re.I,
            )
            var_name = m_cond.group(1) if m_cond else req_lbl
            val_pair = self.graphe.lire_attribut(entite, var_name)
            if val_pair is None:
                miss = f"{var_name}({ent_lbl})"
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="MAILLON_MANQUANT",
                    reponse=(
                        f"MAILLON_MANQUANT({miss}) : {self.graphe.label(pr.src)} exige « {req_lbl} » "
                        f"({pr.detail or 'PREREQUIS'}({pr.tier})), mais {miss} est absent du texte et du graphe."
                    ),
                    chaine_preuve=[f"{self.graphe.label(pr.src)} --[{pr.detail or 'PREREQUIS'}({pr.tier})]--> {req_lbl}", f"MANQUANT: {miss}"],
                    trust_chaine=pr.tier,
                    maillon_manquant=miss,
                    confiance=0.0,
                )
            val_obs, val_tier = val_pair
            trust = "OR" if (pr.est_or and val_tier == "OR") else "SEUIL"
            if m_cond and isinstance(val_obs, (int, float)):
                op_w = norm_ascii(m_cond.group(2))
                seuil = float(m_cond.group(3).replace(",", ".")) * (1000.0 if m_cond.group(4) else 1.0)
                ok = (val_obs < seuil) if op_w in ("inferieur", "max") else ((val_obs > seuil) if op_w in ("superieur", "min") else (val_obs == seuil))
                trace = [
                    f"{self.graphe.label(pr.src)} --[{pr.detail or 'PREREQUIS'}({pr.tier})]--> {req_lbl}",
                    f"{var_name}({ent_lbl}) = {val_obs:g} ({val_tier}) vs {seuil:g} -> {'OK' if ok else 'ECHEC'}",
                ]
                if trust == "SEUIL":
                    return ResultatPlanDAG(
                        operateur="VERIF", statut="HYPOTHESE_GRAPHE",
                        reponse=f"Hypothèse uniquement (maillon SEUIL) : {' ; '.join(trace)}.",
                        chaine_preuve=trace, trust_chaine="SEUIL", confiance=0.55,
                    )
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_CONFIRME" if ok else "VERIF_REFUTE",
                    reponse=f"{'Oui, admissible' if ok else 'Non, non admissible'} (100 % OR) : {' ; '.join(trace)}.",
                    chaine_preuve=trace, trust_chaine="OR", confiance=0.97,
                )
        return ResultatPlanDAG(operateur="VERIF", statut="INDETERMINE", reponse="Prérequis non évaluable.", trust_chaine="AUCUN")

    def executer_question_graphe(self, question: str) -> Optional[ResultatPlanDAG]:
        """Résout une question naturelle portant sur des entités présentes dans le graphe typé."""
        q_norm = norm_ascii(question)
        # Repérer les entités connues du graphe mentionnées dans la question
        found_ents: List[Tuple[int, str]] = []
        for k_ent, lbl in self.graphe._canon_label.items():
            if len(k_ent) < 3:
                continue
            pos = q_norm.find(k_ent)
            if pos >= 0:
                found_ents.append((pos, k_ent))
        found_ents.sort(key=lambda x: (x[0], -len(x[1])))
        # Dédupliquer les sous-chaînes qui se recouvrent
        uniq: List[str] = []
        for _, ke in found_ents:
            if not any(ke in u or u in ke for u in uniq):
                uniq.append(ke)
        if len(uniq) >= 2:
            return self.verifier_relation_graphe(uniq[0], uniq[-1])
        return None

    # ------------------------------------------------------------------
    # 2. VÉRIFICATEUR NATURAL-LOGIC SUR TEXTE BRUT + QUESTION (M1 + M2 + M3)
    # ------------------------------------------------------------------

    def verifier_sur_texte(self, texte_brut: str, question_brute: str) -> ResultatPlanDAG:
        dec_t = self.decodeur.decoder(texte_brut)
        dec_q = self.decodeur.decoder(question_brute)
        t_clean = dec_t.texte_normalise
        q_clean = dec_q.texte_normalise

        comp_t = self.compilateur.compiler(t_clean)
        comp_q = self.compilateur.compiler(q_clean)
        q_toks = _toks_clean(q_clean)
        q_low = norm_ascii(q_clean)

        # --- A. Vérifier d'abord les PROJECTIONS KARTTUNEN / ASPECTUELLES / IRRÉEL DU PASSÉ (CAS 1 !) ---
        best_proj: Optional[Tuple[float, ProjectionVerite]] = None
        for pj in comp_t.projections:
            p_toks = _toks_clean(pj.proposition)
            if not p_toks or not q_toks:
                continue
            ov = len(q_toks & p_toks) / float(max(1, min(len(q_toks), len(p_toks))))
            if ov >= 0.45 and (best_proj is None or ov > best_proj[0]):
                best_proj = (ov, pj)

        if best_proj is not None:
            ov, pj = best_proj
            # A1. Irréel du passé -> FAUX (jamais OBS !)
            if "irréel" in pj.justification.lower() or "contrefactuel" in pj.justification.lower():
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non (FAUX — irréel du passé) : {pj.justification} [« {pj.proposition} »].",
                    chaine_preuve=[f"Frame {pj.cible_fid} (CONTREFACTUEL) -> verdict=-1", pj.justification],
                    trust_chaine="OR",
                    confiance=0.98,
                )
            # A2. Encapsulation source sur aspectuel (ex. retard avant et encore maintenant UNIQUEMENT dans Source=vérificateur)
            if pj.verdict_reel == 0 and pj.verdict_source is not None and pj.t_avant is not None:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VRAI_DANS_SOURCE_UNIQUEMENT",
                    reponse=(
                        f"Vrai UNIQUEMENT dans le référentiel Source={pj.source} (jamais fait nu établi) : "
                        f"t_avant={pj.t_avant:+d}, t_apres={pj.t_apres:+d}. {pj.justification}"
                    ),
                    chaine_preuve=[f"Frame {pj.cible_fid} (Source={pj.source}) | t_avant={pj.t_avant:+d}, t_apres={pj.t_apres:+d}"],
                    trust_chaine="OR",
                    source_encapsulee=pj.source,
                    t_avant=pj.t_avant,
                    t_apres=pj.t_apres,
                    confiance=0.97,
                )
            # A3. Karttunen INDETERMINE (ex. NIER (0|0) + EMPECHER (-|0))
            if pj.verdict_reel == 0:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="INDETERMINE",
                    reponse=f"INDETERMINE : {pj.justification}",
                    chaine_preuve=[f"Frame {pj.cible_fid} -> INDETERMINE (0)", pj.justification],
                    trust_chaine="OR",
                    source_encapsulee=pj.source,
                    confiance=0.97,
                )

        # --- B. Découpage (Sujet, Focus) + Scoring multi-phrases sur coréférence + Top-2 Focus ---
        q_frame = comp_q.frames[0] if comp_q.frames else None
        q_hour = _extract_hour(q_clean)
        sujet_q, focus_q = extraire_sujet_focus_question(q_clean)
        focus_toks = _toks_clean(focus_q) or set(q_toks)
        subj_toks = _toks_clean(sujet_q)

        # Enrichir les tokens Focus & globaux via les classes d'équivalence OR du Module 3 !
        q_toks_exp: Set[str] = set(q_toks)
        focus_toks_exp: Set[str] = set(focus_toks)
        for t in list(q_toks):
            eq_t = self.graphe.classe_equivalence(t, or_uniquement=True)
            q_toks_exp |= eq_t
            if t in focus_toks:
                focus_toks_exp |= eq_t

        scored_frames: List[Tuple[float, float, FrameISA, str]] = []
        for fr in comp_t.frames:
            text_for_match = fr.resolved_clause or fr.raw_clause
            f_toks = _toks_clean(text_for_match)
            if not f_toks:
                continue
            f_toks_exp: Set[str] = set(f_toks)
            for t in list(f_toks):
                f_toks_exp |= self.graphe.classe_equivalence(t, or_uniquement=True)

            # Scoring pondéré prioritairement sur le FOCUS (pas noyé par le seul Sujet de la phrase 1 !)
            f_raw_toks = _toks_clean(fr.raw_clause)
            f_raw_exp = set(f_raw_toks)
            for t in list(f_raw_toks):
                f_raw_exp |= self.graphe.classe_equivalence(t, or_uniquement=True)

            focus_cov = len(focus_toks_exp & f_raw_exp) / float(max(1, len(focus_toks)))
            subj_cov = (len(subj_toks & f_toks_exp) / float(max(1, len(subj_toks)))) if subj_toks else 0.0
            full_cov = len(q_toks_exp & f_toks_exp) / float(max(1, len(q_toks)))

            # Bonus fort si les primitives 80 sont identiques OU antonymes canoniques (`PERMETTRE` <-> `INTERDIRE`)
            prim_bonus = 0.0
            prim_rel = "LEX"
            if q_frame is not None:
                if fr.primitive == q_frame.primitive and fr.primitive != "AGIR":
                    prim_bonus = 0.25
                    prim_rel = "SAME_PRIM"
                elif self.graphe.sont_antonymes(fr.primitive.lower(), q_frame.primitive.lower(), or_uniquement=True):
                    prim_bonus = 0.40
                    prim_rel = "ANTONYM_PRIM"

            # Seuil horaire (ex. "après 21h" vs question "à 22 h")
            hr_th = _extract_hour_threshold(fr.raw_clause)
            if q_hour is not None and hr_th is not None:
                op_h, h_seuil = hr_th
                in_window = (q_hour > h_seuil) if op_h == ">" else ((q_hour >= h_seuil) if op_h == ">=" else (q_hour < h_seuil))
                if in_window:
                    prim_bonus += 0.35
                    prim_rel += f"|SEUIL_H({q_hour:g}{op_h}{h_seuil:g})"

            # Bonus si la clause porte CESSER sur une question au présent ("still", "currently", etc.)
            if fr.aspect_op == "CESSER" and _check_present_vs_ceased(fr, q_clean, subj_toks=subj_toks) is not None:
                prim_bonus += 0.35
                prim_rel += "|CESSER"

            # Priorité à la clause POST_BUT (thèse après but/however) sur une clause CONCEDEE !
            role_mult = 1.22 if fr.clause_role == "POST_BUT" else (0.82 if fr.clause_role == "CONCEDEE" else 1.0)
            score = (1.35 * focus_cov + 0.45 * subj_cov + 0.35 * full_cov + prim_bonus) * role_mult
            scored_frames.append((score, focus_cov, fr, prim_rel))

        scored_frames.sort(key=lambda x: (-x[0], -x[1]))

        if not scored_frames or scored_frames[0][0] < 0.26:
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="NON_MENTIONNE",
                reponse="Information absente du passage (aucune clause suffisamment ancrée).",
                trust_chaine="AUCUN",
                confiance=0.0,
            )

        # Sélectionner le Top-2 des phrases/clauses porteuses du Focus (en évitant les doublons de même phrase si possible)
        top_cands: List[Tuple[float, float, FrameISA, str]] = [scored_frames[0]]
        for item in scored_frames[1:]:
            if item[0] < 0.26:
                break
            if len(top_cands) < 2 and (item[2].phrase_idx != top_cands[0][2].phrase_idx or item[2].clause_role == "POST_BUT"):
                top_cands.append(item)
                break
        if len(top_cands) < 2 and len(scored_frames) >= 2 and scored_frames[1][0] >= 0.35:
            top_cands.append(scored_frames[1])

        sc, top_fcov, best_fr, rel_tag = top_cands[0]
        trace = [
            f"M1 normalisé : « {t_clean[:110]} »",
            f"M4 (Sujet='{sujet_q[:35]}' | Focus='{focus_q[:55]}') | Top-{len(top_cands)} Focus frames",
            f"M2 Frame {best_fr.fid} [{best_fr.clause_role}] : Prim={best_fr.primitive} | Pol={best_fr.polarite:+d} | Src={best_fr.source}",
            f"M3 Alignement : {rel_tag} (score={sc:.2f})",
        ]

        # Vérifier s'il existe une clause POST_BUT dans la même phrase que `cand` (qui l'emporte sur CONCEDEE !)
        post_but_by_pidx: Dict[int, FrameISA] = {
            fr.phrase_idx: fr for fr in comp_t.frames if fr.clause_role == "POST_BUT"
        }

        # --- PASSE CHIRURGICALE SUR LE TOP-2 DES PHRASES PORTEUSES DU FOCUS ---
        q_pol = q_frame.polarite if q_frame else +1
        for c_sc, c_fcov, cand_fr, c_rel in top_cands:
            # 0. Négation partielle sur quantificateur universel ("Tous les X ne sont pas Y" = EXISTE(X, NON Y), JAMAIS AUCUN(X, Y))
            if cand_fr.quantif == "NEGATION_PARTIELLE":
                q_asks_none = bool(re.search(
                    r"\b(?:aucun|aucune|personne|jamais|nul|nulle|zero|rien|pas\s+un\s+seul|none|no\s+one|nobody|never|neither)\b",
                    q_low,
                ))
                q_asks_some_neg = bool(re.search(
                    r"\b(?:au\s+moins\s+un|certains?|quelques|une\s+partie|partiellement|some|at\s+least\s+one)\b",
                    q_low,
                )) and has_effective_negation(q_clean)
                q_asks_all_pos = bool(re.search(
                    r"\b(?:tous|toutes|chaque|chacun|l'ensemble|all|every|everyone)\b",
                    q_low,
                )) and not has_effective_negation(q_clean) and not q_asks_none
                if q_asks_none:
                    return ResultatPlanDAG(
                        operateur="VERIF",
                        statut="VERIF_REFUTE",
                        reponse=(
                            f"Non (NEGATION_PARTIELLE — « {cand_fr.raw_clause} » signifie qu'une partie seulement ne l'a pas fait, "
                            f"jamais qu'aucun ne l'a fait)."
                        ),
                        chaine_preuve=trace + [
                            f"M2 Quantif=NEGATION_PARTIELLE ({cand_fr.fid}) : EXISTE(X, NON Y) != AUCUN(X, Y)",
                            f"Question universalise en 'aucun' -> VERIF_REFUTE",
                        ],
                        trust_chaine="OR",
                        confiance=0.97,
                    )
                if q_asks_all_pos:
                    return ResultatPlanDAG(
                        operateur="VERIF",
                        statut="VERIF_REFUTE",
                        reponse=(
                            f"Non (NEGATION_PARTIELLE — « {cand_fr.raw_clause} » réfute que tous l'aient fait)."
                        ),
                        chaine_preuve=trace + [
                            f"M2 Quantif=NEGATION_PARTIELLE ({cand_fr.fid}) : EXISTE(X, NON Y) contredit TOUS(X, Y)",
                        ],
                        trust_chaine="OR",
                        confiance=0.97,
                    )
                if q_asks_some_neg:
                    return ResultatPlanDAG(
                        operateur="VERIF",
                        statut="VERIF_CONFIRME",
                        reponse=f"Oui (négation partielle) : « {cand_fr.raw_clause} » implique qu'au moins une partie ne l'a pas fait.",
                        chaine_preuve=trace + [f"M2 Quantif=NEGATION_PARTIELLE ({cand_fr.fid}) -> EXISTE(X, NON Y) confirmé"],
                        trust_chaine="OR",
                        confiance=0.97,
                    )

            # 1. Primitive antonyme directe (`PERMETTRE` vs `INTERDIRE`, `AUGMENTER` vs `DIMINUER`)
            if "ANTONYM_PRIM" in c_rel:
                if (cand_fr.polarite < 0 and q_pol > 0) or (cand_fr.polarite > 0 and q_pol < 0):
                    return ResultatPlanDAG(
                        operateur="VERIF",
                        statut="VERIF_REFUTE",
                        reponse=f"Non (réfuté par {cand_fr.primitive} vs {q_frame.primitive if q_frame else 'PERMETTRE'}) : « {cand_fr.raw_clause} ».",
                        chaine_preuve=trace + [f"M3 {c_rel} sur {cand_fr.fid}"],
                        trust_chaine="OR",
                        confiance=round(min(0.98, c_sc), 2),
                    )

            # 2. Patch #2 — Aspectuel CESSER (t_apres = -1) vs question au présent actuel (avec garde Sujet !)
            cess_hit = _check_present_vs_ceased(cand_fr, q_clean, subj_toks=subj_toks)
            if cess_hit is not None:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non (état révolu — CESSER t_apres=-1) : « {cand_fr.raw_clause} ».",
                    chaine_preuve=trace + [f"M2/M4 Aspectuel ({cand_fr.fid}) : {cess_hit}"],
                    trust_chaine="OR",
                    t_avant=+1,
                    t_apres=-1,
                    confiance=round(min(0.96, c_sc + 0.15), 2),
                )

            # 3. Patch #1 — VALEUR_EXCLUSIVE piloté par le Focus (année, cardinal/ordinal, axe binaire, capitale/créateur)
            val_hit = _check_functional_value_contrast(t_clean, cand_fr, q_clean, focus_q, self.graphe)
            if val_hit is not None:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non ({val_hit}) : « {cand_fr.raw_clause} ».",
                    chaine_preuve=trace + [f"M4 ({cand_fr.fid}) {val_hit}"],
                    trust_chaine="OR",
                    confiance=round(min(0.96, c_sc + 0.15), 2),
                )

            # 4. Patch #3 — Partition fermée disjointe INCOMPATIBLE (OR uniquement)
            part_hit = _check_partition_incompatibility(t_clean, cand_fr, q_clean, self.graphe)
            if part_hit is not None:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non ({part_hit}) : « {cand_fr.raw_clause} ».",
                    chaine_preuve=trace + [f"M3 ({cand_fr.fid}) {part_hit}"],
                    trust_chaine="OR",
                    confiance=round(min(0.96, c_sc + 0.15), 2),
                )

            # 5. Patch #4 — Négation morphologique EN + paires opposées courtes sur les lemmes du Focus
            morph_hit = _detect_morph_negation_flip(cand_fr.raw_clause, focus_q or q_clean)
            if morph_hit is not None:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non (opposition lexicale/morphologique {morph_hit}) : « {cand_fr.raw_clause} ».",
                    chaine_preuve=trace + [f"M4 Négation morphologique EN ({cand_fr.fid}) : {morph_hit}"],
                    trust_chaine="OR",
                    confiance=round(min(0.95, c_sc + 0.15), 2),
                )

            # 6. Opérateurs restrictifs ("instead of / rather than / unlike / except" + "only / solely")
            m_restr = re.search(r"\b(?:instead\s+of|rather\s+than|unlike|except(?:\s+for)?)\s+([a-z0-9' -]{2,35})", norm_ascii(cand_fr.raw_clause))
            if m_restr:
                excl_toks = _toks_clean(m_restr.group(1))
                if excl_toks and (excl_toks & focus_toks) and not re.search(r"\b(?:instead|rather|unlike|except)\b", q_low):
                    return ResultatPlanDAG(
                        operateur="VERIF",
                        statut="VERIF_REFUTE",
                        reponse=f"Non (opérateur restrictif « {m_restr.group(0)} ») : « {cand_fr.raw_clause} ».",
                        chaine_preuve=trace + [f"Opérateur restrictif EN contredit ({cand_fr.fid}) : {m_restr.group(0)}"],
                        trust_chaine="OR",
                        confiance=round(min(0.95, c_sc + 0.15), 2),
                    )
            if re.search(r"\b(?:only|solely|exclusively|seul|seule|uniquement|seulement)\b", norm_ascii(cand_fr.raw_clause)):
                q_caps = {norm_ascii(m.group(1)) for m in re.finditer(r"(?<!^)\b([A-Z][a-z]{3,})\b", question_brute)}
                if any(c not in norm_ascii(texte_brut) for c in q_caps):
                    return ResultatPlanDAG(
                        operateur="VERIF",
                        statut="VERIF_REFUTE",
                        reponse=f"Non (exclusivité contredite) : « {cand_fr.raw_clause} ».",
                        chaine_preuve=trace + [f"Exclusivité contredite ({cand_fr.fid})"],
                        trust_chaine="OR",
                        confiance=round(min(0.94, c_sc + 0.15), 2),
                    )

        # --- PASSE POLARITY_NEG SOUS VERROU DE PORTÉE STRICT (SOUS-CLAUSE DU FOCUS + PRIORITÉ POST_BUT) ---
        pol_fr = best_fr
        # Si `best_fr` est CONCEDEE et qu'une sous-clause POST_BUT dans la même phrase porte aussi le Focus -> POST_BUT fait foi !
        if pol_fr.clause_role == "CONCEDEE" and pol_fr.phrase_idx in post_but_by_pidx:
            pb = post_but_by_pidx[pol_fr.phrase_idx]
            if _toks_clean(pb.raw_clause) & focus_toks:
                pol_fr = pb
                trace.append(f"Priorité adversative POST_BUT : {pb.fid} prévaut sur CONCEDEE {best_fr.fid}")

        # Antonymie lexicale OR strictement sur le Focus
        lex_ant = False
        f_raw_toks = _toks_clean(pol_fr.raw_clause)
        for qt in focus_toks:
            for ft in f_raw_toks:
                if qt != ft and self.graphe.sont_antonymes(qt, ft, or_uniquement=True):
                    lex_ant = True
                    trace.append(f"M3 Antonyme OR : {qt} <-> {ft}")
                    break
            if lex_ant:
                break

        # Verrou de portée strict sur POLARITY_NEG : la négation doit être dans la MÊME sous-clause/segment que le Focus !
        # (Jamais déclenchée depuis une clause CONCEDEE "Although ... did not ..." si la clause principale est positive !)
        neg_in_focus_scope = (
            pol_fr.clause_role != "CONCEDEE"
            and _negation_in_focus_subsegment(pol_fr.raw_clause, focus_toks)
        )
        q_has_neg = has_effective_negation(focus_q or q_clean)
        pol_conflict = (neg_in_focus_scope and not q_has_neg and pol_fr.polarite < 0) or (q_has_neg and pol_fr.polarite > 0 and not neg_in_focus_scope)
        is_refuted = pol_conflict ^ lex_ant

        if is_refuted:
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="VERIF_REFUTE",
                reponse=f"Non, réfuté dans la sous-clause du Focus : « {pol_fr.raw_clause} ».",
                chaine_preuve=trace,
                trust_chaine="OR",
                confiance=round(min(0.95, sc + 0.15), 2),
            )

        # Option 1 — Porte d'entailment stricte sur VERIF_CONFIRME :
        # Si le Sujet est présent mais que le noyau du Focus n'est PAS réellement établi dans la phrase candidate
        # (couverture Focus < 0.34 et pas de même primitive 80), renvoyer NON_MENTIONNE (FOCUS_NON_ETABLI) au lieu d'un fourre-tout CONFIRME !
        max_focus_cov = max(item[1] for item in top_cands)
        has_same_prim = any("SAME_PRIM" in item[3] for item in top_cands)
        if max_focus_cov < 0.34 and not has_same_prim:
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="NON_MENTIONNE",
                reponse=(
                    f"FOCUS_NON_ETABLI : le passage parle du sujet, mais n'établit pas le noyau du Focus "
                    f"(« {focus_q} », couv_focus={max_focus_cov:.0%})."
                ),
                chaine_preuve=trace + [f"Porte entailment Focus : couv={max_focus_cov:.2f} < 0.34 -> NON_MENTIONNE"],
                trust_chaine="AUCUN",
                confiance=0.0,
            )

        return ResultatPlanDAG(
            operateur="VERIF",
            statut="VERIF_CONFIRME",
            reponse=f"Oui, confirmé par le passage : « {pol_fr.raw_clause} ».",
            chaine_preuve=trace,
            trust_chaine="OR",
            confiance=round(min(0.95, sc + 0.15), 2),
        )
