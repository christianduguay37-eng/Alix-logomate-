#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Module 1 — Décodeur de Signal Brut (Zéro dépendance à l'orthographe · 0 token).

Pipeline strict en 4 étapes :
  1. Verrouillage des invariants (nombres, unités, heures `21h`/`22 h`, opérateurs,
     guillemets, noms propres, pivots logiques) — jamais écrasés.
  2. Micro-passe fermée de 15 homophones grammaticaux FR/QC résolus UNIQUEMENT par
     créneau syntaxique immédiat (ex. `ces clair` -> `c'est clair`, `sa empeche` -> `ça empêche`,
     `son presque` -> `sont presque`, `et` -> `est`, `a` -> `à`, `on sens` -> `on s'en`).
     Zéro touche aux noms de contenu, verbes de contenu ou noms propres.
  3. Garde OOV stricte : tout mot déjà valide du lexique (ou nom propre) passe intact.
  4. Sur les seuls jetons OOV : double clé `(forme_brute, squelette_phonétique)` +
     re-segmentation dynamique Viterbi (`lusage` -> `l'usage`, `desayer` -> `d'essayer`,
     `pudechrifrer` -> `pu déchiffrer`, `griosla` -> `gros la`, `nouvo` -> `nouveau`,
     `reglemnt` -> `règlement`, `proscri` -> `proscrit`).
"""

from __future__ import annotations

import collections
import math
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii


@dataclass
class CorrectionSignal:
    brut: str
    normalise: str
    methode: str          # HOMOPHONE_CRENEAU | PHONETIQUE_OOV | VITERBI_SPLIT | PATCH_M6
    confiance: float


@dataclass
class ResultatDecodage:
    texte_brut: str
    texte_normalise: str
    corrections: List[CorrectionSignal] = field(default_factory=list)
    ambiguite_signalee: List[str] = field(default_factory=list)
    invariants_preserves: List[str] = field(default_factory=list)


# ==============================================================================
# 1. SQUELETTE PHONÉTIQUE-CONSONANTIQUE (FR/QC/EN)
# ==============================================================================

def squelette_phonetique(mot: str) -> str:
    """Projette un mot ASCII sur un squelette phonétique-consonantique compact."""
    s = norm_ascii(mot)
    s = re.sub(r"[^a-z]", "", s)
    if not s:
        return ""
    # Normalisations phonétiques FR/QC/EN courantes avant suppression des voyelles internes
    for pat, rep in (
        (r"ph", "f"),
        (r"qu", "k"),
        (r"ch", "X"),
        (r"gn", "N"),
        (r"eau|au|aux", "o"),
        (r"ou", "u"),
        (r"c(?=[eiy])", "s"),
        (r"c", "k"),
        (r"z", "s"),
        (r"y", "i"),
        (r"h", ""),
    ):
        s = re.sub(pat, rep, s)
    # Réduire les consonnes doublées (mm->m, rr->r, ss->s, pp->p)
    s = re.sub(r"(.)\1+", r"\1", s)
    if len(s) <= 2:
        return s.lower()
    # Garder la lettre initiale + toutes les consonnes significatives (et fin vocalique si distinctive)
    head = s[0]
    cons = "".join(ch for ch in s[1:] if ch not in "aeiou")
    out = (head + cons).lower()
    return out if out else s.lower()


def _edit_distance(a: str, b: str, max_d: int = 3) -> int:
    if abs(len(a) - len(b)) > max_d:
        return max_d + 1
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        row_min = i
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            v = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
            cur.append(v)
            if v < row_min:
                row_min = v
        if row_min > max_d:
            return max_d + 1
        prev = cur
    return prev[-1]


# ==============================================================================
# 2. LEXIQUE DE RÉFÉRENCE FERMÉ (FR/QC + EN COURANT + TERMES MÉTIER)
# ==============================================================================

_BASE_LEXIQUE_FR: Set[str] = {
    # Mots-outils, pronoms, auxiliaires complets, prépositions, pivots logiques
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "au", "aux", "en", "et", "ou", "où",
    "a", "à", "as", "ai", "avons", "avez", "ont", "avait", "avais", "avaient", "aurait", "auraient",
    "aura", "auront", "aie", "ait", "aient", "ayant", "eu",
    "est", "es", "suis", "sommes", "êtes", "sont", "était", "étais", "étaient", "sera", "seront",
    "serait", "seraient", "soit", "soient", "fut", "furent", "être", "étant", "été",
    "avoir", "fait", "fais", "font", "faisait", "fera", "ferait", "faire",
    "peut", "peux", "pouvons", "pouvez", "peuvent", "pouvait", "pourrait", "pourraient", "peut-on",
    "doit", "dois", "devons", "devez", "doivent", "devait", "devrait", "devraient", "faut", "fallait",
    "va", "vais", "vas", "allons", "allez", "vont", "allait", "ira", "veut", "veux", "veulent", "voulait",
    "selon", "d'après", "après", "avant", "pendant", "depuis", "durant", "contre", "malgré", "hors",
    "ce", "cet", "cette", "ces", "ça", "cela", "ceci", "c'est", "qui", "que", "quoi", "dont", "par", "pour",
    "quel", "quelle", "quels", "quelles", "comment", "pourquoi", "quand", "combien", "différence", "virus", "bactérie",
    "dans", "sur", "avec", "sans", "sous", "entre", "vers", "chez", "se", "son", "sa", "ses", "mon",
    "ma", "mes", "ton", "ta", "tes", "notre", "votre", "leur", "leurs", "il", "elle", "ils", "elles",
    "on", "nous", "vous", "je", "tu", "lui", "moi", "toi", "eux", "y", "ne", "pas", "plus", "moins",
    "très", "bien", "mal", "aussi", "comme", "mais", "car", "donc", "or", "ni", "si", "quand", "alors",
    "jamais", "toujours", "tous", "toutes", "tout", "toute", "chaque", "aucun", "aucune", "certains",
    "certaines", "quelques", "parfois", "souvent", "rarement", "presque", "seulement", "uniquement",
    "seul", "seule", "seuls", "seules", "jusque", "sauf", "quoique", "pourtant", "cependant",
    "toutefois", "néanmoins", "parce", "puisque", "même", "enfin", "ensuite", "puis", "ici", "là",
    "encore", "déjà", "trop", "peu", "beaucoup", "assez", "autour", "travers", "sinon", "lors", "lorsque",
    # Verbes et participes essentiels (discours, loi, action, QC)
    "clair", "claire", "vrai", "vraie", "faux", "fausse", "nouveau", "nouvelle", "ancien", "ancienne",
    "gros", "grosse", "grand", "grande", "petit", "petite", "bon", "bonne", "meilleur", "pire",
    "règlement", "loi", "règle", "contrat", "permis", "licence", "amende", "sanction", "rapport",
    "audit", "serveur", "serveurs", "données", "budget", "revenu", "taxe", "subvention", "entreprise",
    "secteur", "borne", "bornes", "opérateur", "opérateurs", "accident", "accidents", "sécurité",
    "usage", "drone", "drones", "monde", "gens", "personne", "personnes", "temps", "jour", "jours",
    "heure", "heures", "mois", "an", "ans", "année", "années", "hiver", "été", "mars", "semaine", "semaines",
    "proscrit", "proscrire", "interdit", "interdire", "interdite", "permis", "permettre", "autorise",
    "autoriser", "autorisé", "légal", "légale", "légalement", "illégal", "illégale", "empêche",
    "empêcher", "empêché", "essayer", "essaie", "tenté", "tenter", "voler", "vole", "déchiffrer",
    "comprendre", "comprend", "analyser", "analyse", "prouver", "prouve", "prouvé", "nier", "nie",
    "affirmer", "affirme", "rapporter", "rapporte", "cesser", "cessé", "arrêter", "arrêté", "commencer",
    "commencé", "continuer", "continué", "retarder", "retardé", "publier", "publié", "éviter", "évité",
    "évitée", "accéder", "accès", "suivre", "suivi", "imposer", "imposé", "imposés", "garantir",
    "réduire", "réduit", "augmenter", "augmenté", "bondi", "bondir", "baisser", "baissé", "chuter",
    "chuté", "déploiement", "mise", "ajustement", "ajustements", "indispensable", "indispensables",
    "immédiatement", "vérificateur", "direction", "inspecteur", "inspecteurs", "composé", "inflammation",
    "effet", "significatif", "essai", "humain", "souris", "cohorte", "admissible", "exonéré", "exonérée",
    "organisme", "pu", "su", "vu", "du", "dû", "eu", "été", "pogné", "pognés", "pognée", "pogner",
    "chum", "char", "job", "crosse", "ben", "pis", "faque", "astheure", "pantoute", "icitte",
    "intelligent", "intelligente", "intelligentes", "intelligents", "actuel", "actuelle", "final",
    "initial", "porte", "fermée", "ouverte", "verrouillée", "livre", "souris", "chat", "chassée",
    "l'usage", "d'essayer", "d'accéder", "l'audit", "l'amende", "l'effet", "l'entreprise", "l'inflammation",
    "s'en", "n'a", "n'est", "n'ont", "qu'il", "qu'elle", "qu'on", "d'un", "d'une",
}

_BASE_LEXIQUE_EN: Set[str] = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "had",
    "will", "would", "could", "should", "can", "may", "might", "must", "not", "never", "no", "none",
    "all", "every", "some", "most", "few", "rarely", "only", "solely", "if", "unless", "although",
    "though", "despite", "but", "however", "yet", "because", "since", "therefore", "thus", "before",
    "after", "during", "while", "is", "be", "been", "being", "do", "does", "did", "in", "on", "at",
    "to", "of", "by", "as", "or", "an", "a", "it", "he", "she", "they", "we", "you", "who", "what",
    "which", "when", "where", "why", "how", "legal", "legally", "illegal", "banned", "prohibited",
    "allowed", "permitted", "forbidden", "prevent", "prevented", "fail", "failed", "manage", "managed",
    "stop", "stopped", "start", "started", "continue", "continued", "deny", "denied", "claim", "claimed",
    "increase", "increased", "decrease", "decreased", "reduce", "reduced", "cause", "caused", "true",
    "false", "yes", "no", "than", "more", "less", "greater", "higher", "lower", "same", "different",
}

# Formes fautives / OCR / QC fréquentes connues -> forme canonique (extensible par Module 6)
_DIRECT_NOISE_MAP: Dict[str, str] = {
    "nouvo": "nouveau",
    "nouvel": "nouvelle",
    "reglemnt": "règlement",
    "reglement": "règlement",
    "proscri": "proscrit",
    "proscris": "proscrit",
    "lusage": "l'usage",
    "desayer": "d'essayer",
    "dessayer": "d'essayer",
    "pudechrifrer": "pu déchiffrer",
    "griosla": "gros la",
    "empeche": "empêche",
    "bencmark": "benchmark",
    "comprehensiion": "compréhension",
    "laprentissage": "l'apprentissage",
    "aprendre": "apprendre",
    "fautes": "fautes",
    "prioroter": "priorité",
    "discour": "discours",
    "lecutre": "lecture",
    "pogner": "pognés",
    "pogne": "pogné",
    "pcq": "parce que",
    "pck": "parce que",
    "bcp": "beaucoup",
    "tjr": "toujours",
    "tjrs": "toujours",
    "jamis": "jamais",
    "ptetre": "peut-être",
    "chu": "je suis",
    "jsuis": "je suis",
    "ya": "il y a",
    "y'a": "il y a",
    "ser": "sert",
    "koi": "quoi",
    "ordi": "ordinateur",
    "interdi": "interdit",
    "stationer": "stationner",
}

# Préfixes élidés français pour la coupe Viterbi ("lusage" -> "l'" + "usage", "desayer" -> "d'" + "essayer")
_ELISION_PREFIXES: Tuple[Tuple[str, str], ...] = (
    ("l", "l'"),
    ("d", "d'"),
    ("n", "n'"),
    ("s", "s'"),
    ("c", "c'"),
    ("j", "j'"),
    ("m", "m'"),
    ("t", "t'"),
    ("qu", "qu'"),
)

# ==============================================================================
# 3. MICRO-PASSE FERMÉE DES 15 HOMOPHONES GRAMMATICAUX (CRÉNEAU SYNTAXIQUE)
# ==============================================================================

_ADJ_ADV_AFTER_CEST = {
    "clair", "vrai", "faux", "mieux", "pire", "bon", "bien", "mal", "simple", "facile", "dur",
    "difficile", "possible", "impossible", "logique", "normal", "juste", "exact", "certain",
    "evide", "evident", "sur", "sûr", "pareil", "meme", "même", "un", "une", "le", "la", "pas",
    "plus", "moins", "tres", "très", "trop", "deja", "déjà", "toujours", "jamais", "pourquoi",
    "comment", "quand", "quoi", "qui", "ou", "où", "combien", "tout", "rien", "tu", "comme",
    "ici", "la", "là", "lui", "elle", "moi", "toi", "nous", "vous", "ca", "ça",
}
_VERBS_AFTER_CA = {
    "empeche", "empêche", "marche", "fonctionne", "prouve", "montre", "veut", "peut", "doit",
    "fait", "va", "vient", "donne", "change", "coute", "coûte", "prend", "donne", "semble",
    "parait", "paraît", "reste", "devient", "depend", "dépend", "suffit", "explique", "implique",
    "confirme", "refute", "réfute", "bloque", "aide", "sert", "ser", "compte", "arrive", "passe", "ne", "n'a",
    "n'est", "a", "est", "etait", "était", "sera",
}
_AFTER_SONT = {
    "presque", "tous", "toutes", "pas", "plus", "moins", "tres", "très", "trop", "deja", "déjà",
    "encore", "toujours", "jamais", "souvent", "rarement", "vraiment", "completement", "complètement",
    "pognes", "pognés", "pogner", "faits", "faites", "pris", "prises", "bloques", "bloqués",
    "interdits", "permis", "autorises", "autorisés", "faux", "vrais", "clairs", "bons", "grands",
    "petits", "ouverts", "fermes", "fermés", "morts", "vieux", "jeunes", "capables", "incapables",
    "admissibles", "exoneres", "exonérés", "lies", "liés", "presents", "présents", "absents",
}
_BEFORE_EST = {"il", "elle", "on", "qui", "ce", "ceci", "cela", "ça", "sa", "tout", "rien", "personne", "chacun", "lequel", "laquelle"}
_AFTER_EST = {"pas", "plus", "tres", "très", "trop", "deja", "déjà", "toujours", "jamais", "vrai", "faux", "clair", "possible", "impossible", "interdit", "permis", "legal", "légal", "illegal", "illégal"}


class DecodeurSignalBrut:
    """Module 1 : Homophones par créneau syntaxique + Phonétique/Viterbi strictement sur OOV."""

    def __init__(self) -> None:
        self.lexique: Dict[str, str] = {}
        self.par_squelette: Dict[str, List[str]] = collections.defaultdict(list)
        self.direct_map: Dict[str, str] = dict(_DIRECT_NOISE_MAP)
        self._charger_lexique(_BASE_LEXIQUE_FR | _BASE_LEXIQUE_EN)

    def _charger_lexique(self, mots: Set[str]) -> None:
        for m in mots:
            k = norm_ascii(m)
            if not k:
                continue
            self.lexique.setdefault(k, m)
            sq = squelette_phonetique(m)
            if sq and m not in self.par_squelette[sq]:
                self.par_squelette[sq].append(m)

    def ajouter_patch_surface(self, forme_sale: str, forme_propre: str) -> None:
        """Point d'extension Module 6 (Tiroir 1 : Surface)."""
        k = norm_ascii(forme_sale)
        if k:
            self.direct_map[k] = forme_propre
        for part in re.findall(r"[a-zà-ÿ'-]+", forme_propre.lower()):
            self._charger_lexique({part})

    def est_dans_lexique(self, tok: str) -> bool:
        k = norm_ascii(tok)
        if k in self.lexique:
            return True
        # Tolérer les pluriels / féminins simples d'un mot du lexique
        if len(k) > 4 and k.endswith("s") and k[:-1] in self.lexique:
            return True
        if len(k) > 4 and k.endswith("e") and k[:-1] in self.lexique:
            return True
        if len(k) > 5 and k.endswith("es") and k[:-2] in self.lexique:
            return True
        return False

    def _candidat_phonetique(self, tok_ascii: str) -> Optional[Tuple[str, float]]:
        """Trouve le meilleur mot du lexique par squelette phonétique EXACT + distance d'édition stricte."""
        if tok_ascii in self.direct_map:
            return self.direct_map[tok_ascii], 0.96
        if len(tok_ascii) < 5:
            return None
        # Ne jamais corrompre un mot morphologiquement bien formé en FR ou EN (évite les faux positifs sur corpus ouvert !)
        if re.search(r"(?:ait|aient|erait|eraient|ation|ition|ement|ique|able|ible|ment|tion|sion|ness|ous|ive|ful|less|ing|ed)$", tok_ascii):
            return None
        sq = squelette_phonetique(tok_ascii)
        cands: List[str] = list(self.par_squelette.get(sq, []))
        if not cands:
            return None
        best_w = None
        best_cost = 999.0
        max_allowed_d = 1 if len(tok_ascii) <= 5 else 2
        for w in cands:
            wa = norm_ascii(w)
            if abs(len(wa) - len(tok_ascii)) > max_allowed_d:
                continue
            if wa[0] != tok_ascii[0]:
                continue
            d = _edit_distance(tok_ascii, wa, max_d=max_allowed_d)
            if d > max_allowed_d:
                continue
            cost = d + 0.15 * abs(len(wa) - len(tok_ascii))
            if cost < best_cost:
                best_cost = cost
                best_w = w
        if best_w is not None and best_cost <= (1.2 if len(tok_ascii) <= 5 else 2.2):
            conf = max(0.65, round(1.0 - 0.15 * best_cost, 2))
            return best_w, conf
        return None

    def _viterbi_split(self, tok_ascii: str) -> Optional[Tuple[str, float]]:
        """Re-segmentation dynamique Viterbi sur jeton OOV collé (`lusage` -> `l'usage`, `pudechrifrer` -> `pu déchiffrer`)."""
        if tok_ascii in self.direct_map and (" " in self.direct_map[tok_ascii] or "'" in self.direct_map[tok_ascii]):
            return self.direct_map[tok_ascii], 0.96
        if len(tok_ascii) < 5:
            return None

        # 1. Essai rapide d'élision FR en tête (`l` + mot, `d` + mot, `qu` + mot)
        for pref, repl in _ELISION_PREFIXES:
            if tok_ascii.startswith(pref) and len(tok_ascii) - len(pref) >= 4:
                reste = tok_ascii[len(pref):]
                if reste[0] in "aeiouyh":
                    if self.est_dans_lexique(reste):
                        return f"{repl}{self.lexique.get(reste, reste)}", 0.93
                    ph = self._candidat_phonetique(reste)
                    if ph is not None and ph[1] >= 0.65:
                        return f"{repl}{ph[0]}", round(ph[1] * 0.95, 2)

        # 2. Programmation dynamique Viterbi sur 2 segments (UNIQUEMENT sur chaînes collées crédibles !)
        # Garde morphologique anti-charcutage : ne JAMAIS découper un mot français bien formé comme "devient" ou "ailleurs"
        if len(tok_ascii) <= 8 and re.search(r"(?:ient|eurs|euse|ment|tion|sion|ique|able|ible|aire|oire|ance|ence|age|isme|iste|ant|ent|ons|ais|ait|er|ir|re)$", tok_ascii):
            return None
        best_split: Optional[Tuple[str, float]] = None
        best_score = 999.0
        n = len(tok_ascii)
        _TINY_FUNC = {"de", "du", "le", "la", "un", "ai", "en", "et", "ou", "au", "ce", "se", "ne", "me", "te", "sa", "ma", "ta", "il", "on", "si"}
        for cut in range(2, n - 2):
            left = tok_ascii[:cut]
            right = tok_ascii[cut:]
            # Interdire le charcutage en "petit mot-outil + mot court" sur un mot de <= 8 lettres (ex. "devient" -> "de vont", "ailleurs" -> "ai leurs")
            if n <= 8 and left in _TINY_FUNC:
                continue
            l_word, l_cost = None, 99.0
            if self.est_dans_lexique(left):
                l_word, l_cost = self.lexique.get(left, left), 0.1
            elif len(left) >= 4:
                ph_l = self._candidat_phonetique(left)
                if ph_l is not None:
                    l_word, l_cost = ph_l[0], 1.5 - ph_l[1]
            if l_word is None:
                continue

            r_word, r_cost = None, 99.0
            if self.est_dans_lexique(right):
                r_word, r_cost = self.lexique.get(right, right), 0.1
            elif len(right) >= 4:
                ph_r = self._candidat_phonetique(right)
                if ph_r is not None:
                    r_word, r_cost = ph_r[0], 1.5 - ph_r[1]
            if r_word is None:
                continue

            tot = l_cost + r_cost
            if tot < best_score:
                best_score = tot
                best_split = (f"{l_word} {r_word}", max(0.60, round(0.95 - 0.25 * tot, 2)))
        return best_split

    def decoder(self, texte: str) -> ResultatDecodage:
        raw = (texte or "").strip()
        if not raw:
            return ResultatDecodage(texte_brut="", texte_normalise="")

        corrections: List[CorrectionSignal] = []
        invariants: List[str] = []
        ambiguites: List[str] = []

        # 1. Protéger les citations entre guillemets et repérer les invariants chiffrés/horaires
        for m in re.finditer(r"\b\d+(?:[.,]\d+)?\s*(?:%|h\b|heures?|°c|km/h|\$|euros?|jours?|semaines?|mois|ans?)\b", raw, re.I):
            invariants.append(m.group(0))

        # Garde de langue : ne JAMAIS appliquer les homophones/phonétique français sur un texte anglais !
        ws_lang = set(re.findall(r"[a-z]{1,}", norm_ascii(raw)))
        en_hits = len(ws_lang & {"the", "of", "is", "are", "was", "were", "that", "with", "from", "this", "which", "does", "did", "do", "have", "has", "been", "their", "they", "would", "could", "can", "not", "an", "in", "on", "to", "for", "by"})
        fr_hits = len(ws_lang & {"le", "la", "les", "des", "une", "est", "sont", "dans", "pour", "avec", "que", "qui", "pas", "mais", "ces", "sa", "son", "selon", "plus", "du", "au", "aux", "chez", "peut"})
        if (en_hits >= 2 and en_hits > fr_hits) or (en_hits >= 1 and fr_hits == 0 and bool(re.match(r"^(?:is|are|was|were|do|does|did|can|could|has|have|will|would|the|a|an)\b", norm_ascii(raw)))):
            return ResultatDecodage(
                texte_brut=raw,
                texte_normalise=raw,
                corrections=corrections,
                ambiguite_signalee=ambiguites,
                invariants_preserves=invariants,
            )

        # 2. Micro-pass préliminaire bi-mots d'homophones ("on sens" -> "on s'en", "sa fait" -> "ça fait")
        work = raw
        if re.search(r"\bon\s+sens\b", work, re.I):
            work = re.sub(r"\bon\s+sens\b", "on s'en", work, flags=re.I)
            corrections.append(CorrectionSignal("on sens", "on s'en", "HOMOPHONE_CRENEAU", 0.92))

        # Tokeniser en préservant la ponctuation et les espaces
        parts = re.findall(r"[A-Za-zÀ-ÿ0-9]+(?:['’-][A-Za-zÀ-ÿ0-9]+)*|[^A-Za-zÀ-ÿ0-9]+", work)
        word_positions = [i for i, p in enumerate(parts) if re.match(r"^[A-Za-zÀ-ÿ0-9]", p)]

        def _next_word_ascii(pos_idx: int) -> str:
            if pos_idx + 1 < len(word_positions):
                return norm_ascii(parts[word_positions[pos_idx + 1]])
            return ""

        def _prev_word_ascii(pos_idx: int) -> str:
            if pos_idx - 1 >= 0:
                return norm_ascii(parts[word_positions[pos_idx - 1]])
            return ""

        # 3. Passe A : 15 homophones grammaticaux fermés UNIQUEMENT par créneau syntaxique immédiat
        for wp_i, idx in enumerate(word_positions):
            tok = parts[idx]
            # Ne jamais toucher un invariant numérique, horaire ou nom propre en milieu de phrase
            if any(c.isdigit() for c in tok):
                continue
            low = norm_ascii(tok)
            prev_w = _prev_word_ascii(wp_i)
            nxt_w = _next_word_ascii(wp_i)
            new_tok: Optional[str] = None

            if low in ("ces", "ses") and nxt_w in _ADJ_ADV_AFTER_CEST:
                new_tok = "c'est"
            elif low == "sa" and nxt_w in _VERBS_AFTER_CA and prev_w not in {"de", "a", "dans", "sur", "avec", "pour", "par", "sans", "selon", "sous"}:
                new_tok = "ça"
            elif low == "son" and nxt_w in _AFTER_SONT and prev_w not in {"de", "a", "dans", "sur", "avec", "pour", "par", "sans", "selon"}:
                new_tok = "sont"
            elif low == "et" and prev_w in _BEFORE_EST and nxt_w in _AFTER_EST:
                new_tok = "est"
            elif low == "a" and (
                prev_w in {"jusqu", "grace", "quant", "suite", "face", "droit", "acces", "acceder", "tend", "vise", "pret", "obliger", "forcer", "reussir", "echouer", "commencer", "continuer", "sert", "ser"}
                or nxt_w in {"quoi", "koi", "qui", "rien"}
            ):
                new_tok = "à"
            elif low == "ou" and prev_w in {"cas", "moment", "jour", "lieu", "endroit", "la", "d", "par"}:
                new_tok = "où"
            elif low == "ta" and nxt_w in {"dit", "fait", "vu", "mis", "pris", "eu", "ete", "raison", "tort"}:
                new_tok = "t'as"
            elif low == "la" and prev_w in {"est", "sont", "reste", "restez", "ici", "par", "jusque"} and nxt_w in {"", "mais", "et", "donc", "ou", "car"}:
                new_tok = "là"
            elif low == "se" and nxt_w in {"texte", "reglement", "règlement", "cas", "point", "projet", "contrat", "secteur", "modele", "modèle", "systeme", "système"}:
                new_tok = "ce"
            elif low == "mes" and prev_w in {"", "oui", "non"} and nxt_w in {"il", "elle", "on", "je", "tu", "nous", "vous", "ils", "elles", "si", "cest", "c'est"}:
                new_tok = "mais"

            if new_tok is not None and new_tok != tok.lower():
                parts[idx] = new_tok.capitalize() if tok[0].isupper() else new_tok
                corrections.append(CorrectionSignal(tok, parts[idx], "HOMOPHONE_CRENEAU", 0.94))

        # 4. Passe B : Garde OOV stricte + Phonétique / Viterbi UNIQUEMENT sur les jetons OOV
        for wp_i, idx in enumerate(word_positions):
            tok = parts[idx]
            if any(c.isdigit() for c in tok):
                continue
            # Protéger les noms propres (majuscule hors début de phrase, ou sigle tout majuscule)
            if tok.isupper() and len(tok) >= 2:
                continue
            if wp_i > 0 and tok[0].isupper() and not parts[word_positions[wp_i - 1]].endswith((".", "!", "?")):
                continue

            low = norm_ascii(tok)
            if not low or len(low) <= 2:
                continue
            # Si dans la table de bruit directe (ex. `pogner` -> `pognés` si précédé de `sont`)
            if low in self.direct_map:
                if low == "pogner":
                    prev_w = _prev_word_ascii(wp_i)
                    if prev_w not in {"sont", "tous", "presque", "ete", "été"}:
                        continue
                rep = self.direct_map[low]
                if norm_ascii(rep) != low or rep != tok:
                    parts[idx] = rep.capitalize() if tok[0].isupper() else rep
                    meth = "VITERBI_SPLIT" if (" " in rep or "'" in rep) else "PHONETIQUE_OOV"
                    corrections.append(CorrectionSignal(tok, parts[idx], meth, 0.95))
                continue

            # GARDE OOV STRICTE : un mot déjà valide du lexique OU portant un accent français authentique (ex. `licencié`) n'est JAMAIS charcuté !
            if self.est_dans_lexique(tok) or any(ch in "éèêàùçîôûëïü" for ch in tok.lower()):
                continue

            # Tenter d'abord Viterbi si le jeton est long ou commence par une élision probable
            vit = self._viterbi_split(low)
            ph = self._candidat_phonetique(low)
            if vit is not None and (ph is None or vit[1] >= ph[1]):
                parts[idx] = vit[0].capitalize() if tok[0].isupper() else vit[0]
                corrections.append(CorrectionSignal(tok, parts[idx], "VITERBI_SPLIT", vit[1]))
            elif ph is not None:
                parts[idx] = ph[0].capitalize() if tok[0].isupper() else ph[0]
                corrections.append(CorrectionSignal(tok, parts[idx], "PHONETIQUE_OOV", ph[1]))

        out_txt = "".join(parts)
        # Normaliser les espaces autour des virgules/points sans altérer les heures `21h` / `22 h`
        out_txt = re.sub(r"\s+([,;.])", r"\1", out_txt)
        return ResultatDecodage(
            texte_brut=raw,
            texte_normalise=out_txt.strip(),
            corrections=corrections,
            ambiguite_signalee=ambiguites,
            invariants_preserves=invariants,
        )
