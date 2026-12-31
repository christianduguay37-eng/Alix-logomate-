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
        elif len(w) > 5 and w.endswith(("ed", "ee", "er")):
            out.add(w[:-2])
        elif len(w) > 5 and w.endswith("ing"):
            out.add(w[:-3])
    return out


def _extract_hour(txt: str) -> Optional[float]:
    m = re.search(r"\b(\d{1,2})\s*h(?:\s*(\d{2}))?\b", txt, re.I)
    if not m:
        return None
    h = float(m.group(1))
    mins = float(m.group(2)) / 60.0 if m.group(2) else 0.0
    return h + mins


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
    r"both|ever|any|at\s+least|more\s+than|over|under|less\s+than|fewer\s+than|up\s+to|border|borders|"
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


def _detect_morph_negation_flip(clause_txt: str, q_txt: str) -> Optional[str]:
    """Détecte une négation morphologique EN (`un-/in-/im-/il-/ir-/non-/dis-` + racine dans Q, ou inverse)."""
    c_words = set(re.findall(r"[a-z]{4,}", norm_ascii(clause_txt)))
    q_words = set(re.findall(r"[a-z]{4,}", norm_ascii(q_txt)))
    for pref in ("un", "in", "im", "il", "ir", "non", "dis"):
        for w in c_words:
            if w in _FALSE_MORPH_WORDS or not w.startswith(pref):
                continue
            root = w[len(pref):]
            if len(root) >= 4 and root in q_words and w not in q_words:
                return f"{w} vs {root}"
        for w in q_words:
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


def _check_present_vs_ceased(best_fr: FrameISA, question_clean: str) -> Optional[str]:
    """Patch #2 : Question au présent actuel vs clause projetant CESSER (`t_apres = -1`)."""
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
    # 3. Déclencher sur marqueur de persistance présent OU question d'état courant ("is X still...", "does X exist...", "is X on the air", "is X alive/open/legal")
    if re.search(r"\b(?:still|currently|today|now|alive|on\s+the\s+air|exist|exists|open|active|legal|in\s+business|running|together|married|playing|toujours|encore|actuellement|en\s+vigueur)\b", q_low) or re.match(
        r"^(?:is|are|does)\s+[a-z0-9' -]{2,35}\s+(?:a|an|the|in|on|at|still|legal|allowed|open|available|active)\b", q_low
    ):
        return f"CESSER(t_apres=-1) dans « {best_fr.raw_clause[:95]} » contredit la question au présent"
    return None


def _check_functional_value_contrast(
    passage_raw: str,
    best_fr: FrameISA,
    question_raw: str,
    graphe: GrapheTypeISA,
) -> Optional[str]:
    """Patch #1 (Tiroir 4) : Contraste de valeur sur slots FONCTIONNELS uniquement (jamais sur slots multi-valués !)."""
    q_low = norm_ascii(question_raw)
    p_low = norm_ascii(passage_raw)
    f_low = norm_ascii(best_fr.raw_clause)

    # VERROU ANTI-FN OBLIGATOIRE : bloquer les slots multi-valués et les questions à seuil ouvert ("at least", "more than")
    if _MULTIVALUED_SLOT_PAT.search(q_low):
        return None

    # A. Slot fonctionnel ANNÉE PONCTUELLE (ex. "Was X released in 2018?" vs "released in 2016")
    q_years = re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", q_low)
    if q_years and _PUNCTUAL_YEAR_EVENT_PAT.search(q_low):
        p_years_all = set(re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", p_low))
        if p_years_all and not any(y in p_years_all for y in q_years):
            # Confirmer que le passage mentionne bien une année différente sur une clause proche
            f_years = re.findall(r"\b(1[5-9]\d{2}|20\d{2})\b", f_low)
            p_y = f_years[0] if f_years else sorted(p_years_all)[0]
            return f"VALEUR_EXCLUSIVE(année) : passage={p_y} != question={q_years[0]}"

    # B. Slot fonctionnel QUANTITÉ TOTALE (ex. "Does X have 4 seasons?" vs "3 seasons")
    q_counts = _COUNT_UNIT_PAT.findall(q_low)
    if q_counts:
        p_counts = _COUNT_UNIT_PAT.findall(p_low)
        for qn_s, qu_s in q_counts:
            qn = _parse_int_word(qn_s)
            qu = _norm_unit(qu_s)
            if qn is None:
                continue
            same_unit_p = [_parse_int_word(pn_s) for pn_s, pu_s in p_counts if _norm_unit(pu_s) == qu and _parse_int_word(pn_s) is not None]
            if same_unit_p and qn not in same_unit_p:
                # Vérifier que le texte ne dit pas "at least / over / more than" avant cette quantité
                if not re.search(r"\b(?:at\s+least|over|more\s+than|at\s+most|nearly|around|about)\s+" + re.escape(str(same_unit_p[0])), p_low):
                    return f"VALEUR_EXCLUSIVE(quantité {qu}) : passage={same_unit_p[0]} != question={qn}"

    # C. Slot fonctionnel RANG ORDINAL UNIQUE (ex. "Is X the first/largest?" vs "X is the second largest / third")
    for ord_map in _ORDINAL_RANK_GROUPS:
        q_ords = {ord_map[w] for w in re.findall(r"\b[a-z0-9]+\b", q_low) if w in ord_map}
        f_ords = {ord_map[w] for w in re.findall(r"\b[a-z0-9]+\b", f_low) if w in ord_map}
        if q_ords and f_ords and not (q_ords & f_ords):
            # Anti-FN : ne pas réfuter si le rang demandé apparaît ailleurs dans le passage (ex. "first ... second ...")
            p_ords_all = {ord_map[w] for w in re.findall(r"\b[a-z0-9]+\b", p_low) if w in ord_map}
            if not (q_ords & p_ords_all):
                return f"VALEUR_EXCLUSIVE(rang ordinal) : passage={sorted(f_ords)} != question={sorted(q_ords)}"

    # D. Slot fonctionnel CAPITALE UNIQUE ("is <X> the capital of <Y>?" — insensible à la casse pour questions minuscules !)
    m_cap_q = re.search(r"\bis\s+([a-z][a-z' -]{2,28}?)\s+the\s+capital\s+of\s+([a-z][a-z' -]{2,28})", q_low)
    if m_cap_q:
        city_q = m_cap_q.group(1).strip()
        if city_q not in _STOP_MATCH and city_q not in p_low and re.search(r"\bcapital\b", p_low):
            return f"VALEUR_EXCLUSIVE(capitale unique) : '{city_q}' absent comme capitale dans le passage"

    # E. Slot fonctionnel CRÉATEUR / AUTEUR UNIQUE ("was X written/directed/created/invented by Y?" — insensible à la casse)
    m_cr_q = re.search(r"\b(?:written|directed|created|invented|composed|painted)\s+by\s+([a-z][a-z'. -]{2,32})", q_low)
    if m_cr_q:
        creator_q = m_cr_q.group(1).strip(" ?.")
        words_cr = [w for w in creator_q.split() if len(w) >= 3 and w not in _STOP_MATCH]
        last_name = words_cr[-1] if words_cr else ""
        if last_name and last_name not in p_low and re.search(r"\b(?:written|directed|created|invented|composed|painted)\s+by\b", p_low):
            return f"VALEUR_EXCLUSIVE(créateur unique) : '{creator_q}' absent du passage"

    return None


def _check_partition_incompatibility(
    passage_raw: str,
    best_fr: FrameISA,
    question_raw: str,
    graphe: GrapheTypeISA,
) -> Optional[str]:
    """Patch #3 (Tiroir 3) : Collision sur partition fermée disjointe OR (avec verrous anti-FN)."""
    q_low = norm_ascii(question_raw)
    p_low = norm_ascii(passage_raw)
    if _MULTIVALUED_SLOT_PAT.search(q_low):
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

        # --- B. Vérification par Primitives 80 + Antonymie/Équivalence M3 + Seuils horaires/numériques (CAS 2 + BoolQ !) ---
        q_frame = comp_q.frames[0] if comp_q.frames else None
        q_hour = _extract_hour(q_clean)
        best_match: Optional[Tuple[float, FrameISA, str]] = None

        # Enrichir les tokens de la question via les classes d'équivalence OR du Module 3 !
        q_toks_exp: Set[str] = set(q_toks)
        for t in list(q_toks):
            q_toks_exp |= self.graphe.classe_equivalence(t, or_uniquement=True)

        for fr in comp_t.frames:
            f_toks = _toks_clean(fr.raw_clause)
            if not f_toks:
                continue
            f_toks_exp: Set[str] = set(f_toks)
            for t in list(f_toks):
                f_toks_exp |= self.graphe.classe_equivalence(t, or_uniquement=True)

            inter = q_toks_exp & f_toks_exp
            cov = len(inter) / float(max(1, len(q_toks)))

            # Bonus fort si les primitives 80 sont identiques OU antonymes canoniques (`PERMETTRE` <-> `INTERDIRE`) !
            prim_bonus = 0.0
            prim_rel = "LEX"
            if q_frame is not None:
                if fr.primitive == q_frame.primitive and fr.primitive != "AGIR":
                    prim_bonus = 0.30
                    prim_rel = "SAME_PRIM"
                elif self.graphe.sont_antonymes(fr.primitive.lower(), q_frame.primitive.lower(), or_uniquement=True):
                    prim_bonus = 0.40
                    prim_rel = "ANTONYM_PRIM"

            # Vérifier seuil horaire (ex. "après 21h" vs question "à 22 h")
            hr_th = _extract_hour_threshold(fr.raw_clause)
            if q_hour is not None and hr_th is not None:
                op_h, h_seuil = hr_th
                in_window = (q_hour > h_seuil) if op_h == ">" else ((q_hour >= h_seuil) if op_h == ">=" else (q_hour < h_seuil))
                if in_window:
                    prim_bonus += 0.35
                    prim_rel += f"|SEUIL_H({q_hour:g}{op_h}{h_seuil:g})"

            score = cov + prim_bonus
            if best_match is None or score > best_match[0]:
                best_match = (score, fr, prim_rel)

        if best_match is None or best_match[0] < 0.22:
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="NON_MENTIONNE",
                reponse="Information absente du passage (aucune clause suffisamment ancrée).",
                trust_chaine="AUCUN",
                confiance=0.0,
            )

        sc, best_fr, rel_tag = best_match
        trace = [
            f"M1 normalisé : « {t_clean[:120]} »",
            f"M2 Frame {best_fr.fid} : Prim={best_fr.primitive} | Pol={best_fr.polarite:+d} | Mod={best_fr.modalite} | Src={best_fr.source}",
            f"M3 Alignement : {rel_tag} (score={sc:.2f})",
        ]

        # 1. Contradiction directe par primitive antonyme (`PERMETTRE` vs `INTERDIRE`, `AUGMENTER` vs `DIMINUER`)
        if "ANTONYM_PRIM" in rel_tag:
            # Si la question demande PERMETTRE (+1) et le texte pose INTERDIRE (-1) -> REFUTE !
            q_pol = q_frame.polarite if q_frame else +1
            if (best_fr.polarite < 0 and q_pol > 0) or (best_fr.polarite > 0 and q_pol < 0):
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non (réfuté par {best_fr.primitive} vs {q_frame.primitive if q_frame else 'PERMETTRE'}) : « {best_fr.raw_clause} ».",
                    chaine_preuve=trace,
                    trust_chaine="OR",
                    confiance=round(min(0.98, sc), 2),
                )

        # 2. Patch #2 — Aspectuel CESSER (t_apres = -1) vs question au présent actuel
        cess_hit = _check_present_vs_ceased(best_fr, q_clean)
        if cess_hit is not None:
            trace.append(f"M2/M4 Aspectuel : {cess_hit}")
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="VERIF_REFUTE",
                reponse=f"Non (état révolu — CESSER t_apres=-1) : « {best_fr.raw_clause} ».",
                chaine_preuve=trace,
                trust_chaine="OR",
                t_avant=+1,
                t_apres=-1,
                confiance=round(min(0.96, sc + 0.15), 2),
            )

        # 3. Patch #1 — Contraste de valeur sur slots FONCTIONNELS uniquement (VALEUR_EXCLUSIVE + anti-FN multi-valué)
        val_hit = _check_functional_value_contrast(t_clean, best_fr, q_clean, self.graphe)
        if val_hit is not None:
            trace.append(f"M4 {val_hit}")
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="VERIF_REFUTE",
                reponse=f"Non ({val_hit}) : « {best_fr.raw_clause} ».",
                chaine_preuve=trace,
                trust_chaine="OR",
                confiance=round(min(0.96, sc + 0.15), 2),
            )

        # 4. Patch #3 — Collision sur partition fermée disjointe INCOMPATIBLE (OR uniquement)
        part_hit = _check_partition_incompatibility(t_clean, best_fr, q_clean, self.graphe)
        if part_hit is not None:
            trace.append(f"M3 {part_hit}")
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="VERIF_REFUTE",
                reponse=f"Non ({part_hit}) : « {best_fr.raw_clause} ».",
                chaine_preuve=trace,
                trust_chaine="OR",
                confiance=round(min(0.96, sc + 0.15), 2),
            )

        # 5. Détection fine de polarité / négation (masquée 'not only / not just') / morphologie EN / antonymie OR
        q_pol = q_frame.polarite if q_frame else +1
        q_desc = bool(q_frame and q_frame.quantif == "DESCENDANT")
        f_desc = (best_fr.quantif == "DESCENDANT")

        # Négation morphologique EN (`un-/in-/im-/il-/ir-/non-/dis-` quand la racine est dans la question)
        morph_hit = _detect_morph_negation_flip(best_fr.raw_clause, q_clean)
        if morph_hit is not None:
            trace.append(f"M4 Négation morphologique EN : {morph_hit}")

        # Vérifier antonymie lexicale OR entre les mots de contenu du frame et de la question
        lex_ant = False
        f_raw_toks = _toks_clean(best_fr.raw_clause)
        for qt in q_toks:
            for ft in f_raw_toks:
                if qt != ft and self.graphe.sont_antonymes(qt, ft, or_uniquement=True):
                    lex_ant = True
                    trace.append(f"M3 Antonyme OR : {qt} <-> {ft}")
                    break
            if lex_ant:
                break

        # Exclusivité ("only / solely / seul / uniquement") : si la question mentionne une entité hors du frame exclusif -> REFUTE
        excl_flip = False
        if re.search(r"\b(?:only|solely|exclusively|seul|seule|uniquement|seulement)\b", norm_ascii(best_fr.raw_clause)):
            q_caps = {norm_ascii(m.group(1)) for m in re.finditer(r"(?<!^)\b([A-Z][a-z]{3,})\b", question_brute)}
            if any(c not in norm_ascii(texte_brut) for c in q_caps):
                excl_flip = True
                trace.append("Exclusivité contredite (entité absente du périmètre exclusif)")

        # Restrictifs "instead of <X>" / "rather than <X>" / "unlike <X>" / "except <X>" / "without <X>"
        restr_flip = False
        m_restr = re.search(r"\b(?:instead\s+of|rather\s+than|unlike|except(?:\s+for)?)\s+([a-z0-9' -]{2,35})", norm_ascii(best_fr.raw_clause))
        if m_restr:
            excl_toks = _toks_clean(m_restr.group(1))
            if excl_toks and (excl_toks & q_toks) and not re.search(r"\b(?:instead|rather|unlike|except)\b", q_low):
                restr_flip = True
                trace.append(f"Opérateur restrictif EN contredit : {m_restr.group(0)}")

        # Négation / incompatibilité de polarité (respecte le verrou anti-FN 'not only / not just' déjà dans M2)
        pol_conflict = (best_fr.polarite < 0 and q_pol > 0) or (best_fr.polarite > 0 and q_pol < 0)
        monotone_flip = (f_desc != q_desc) and has_effective_negation(best_fr.raw_clause)
        is_refuted = (pol_conflict ^ lex_ant) or (morph_hit is not None) or excl_flip or restr_flip or monotone_flip

        if is_refuted:
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="VERIF_REFUTE",
                reponse=f"Non, réfuté par le passage : « {best_fr.raw_clause} ».",
                chaine_preuve=trace,
                trust_chaine="OR",
                confiance=round(min(0.95, sc + 0.15), 2),
            )

        return ResultatPlanDAG(
            operateur="VERIF",
            statut="VERIF_CONFIRME",
            reponse=f"Oui, confirmé par le passage : « {best_fr.raw_clause} ».",
            chaine_preuve=trace,
            trust_chaine="OR",
            confiance=round(min(0.95, sc + 0.15), 2),
        )
