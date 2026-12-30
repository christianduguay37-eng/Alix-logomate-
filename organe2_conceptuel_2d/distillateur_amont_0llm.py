#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Distillateur Conceptuel Amont 100 % 0-LLM (`distillateur_amont_0llm.py`).

Remplace définitivement l'erreur architecturale qui consistait à faire distiller
des extraits bruts par la bouche (`RWKV-7` / LLM) avant la gravure `.mmap`.

Loi Alix-Logomate :
  - 0 token, 0 LLM, 0 GPU, 100 % déterministe CPU (< 2 ms).
  - Prend un extrait brut (Cathédrale Parquet, Web ouvert élagué, Wikipedia FR,
    ou enseignement direct de Christian) + un sujet.
  - Produit une `FicheConcept2D` (`ALIX-2D` v1.0) strictement validée :
      * `STOCKAGE: EPHEMERE` si fait ponctuel du jour (météo, score, prix du jour...)
      * `ECHELLE` (`PHYSIQUE|MATERIEL|CODE|ALIX|HUMAIN|MACRO`) & `CONTEXTE`
      * `CONCEPT` + `champ_lexical` (termes significatifs extraits sans bruit)
      * `VERTICAL` (dimensions, déterminants, indicateurs)
      * `HORIZONTAL` (`CAUSE`, `RESOUT`, `OPPOSE`, `IMPLIQUE`, `ANALOGIE`)
      * `BRULE` (`M-`) dès qu'une réfutation ou erreur explicite est détectée.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import List, Optional, Tuple

from alix_2d_schema import (
    AxeVerticalCDDI,
    FicheConcept2D,
    LienHorizontal,
    norm_ascii,
    parse_alix_2d_text,
)

# --- Détection stricte EPHEMERE (ne jamais polluer le .mmap durable) ---
_RE_EPHEMERE = re.compile(
    r"\b(meteo|météo|prevision|prévision|aujourd'hui|aujourdhui|demain|hier|ce soir|ce matin|"
    r"en ce moment|actuellement|score du match|resultat du match|trafic|circulation|"
    r"cours de l'action|prix du jour|taux du jour|temperature actuelle|température actuelle|"
    r"degres aujourd'hui|degrés aujourd'hui)\b",
    re.I,
)

# --- Détection d'échelle déterministe ---
_SCALE_CUES = [
    ("ALIX", re.compile(r"\b(alix|logomate|veralume|kairos|mmap|ksil|stric|simplexe|exocerveau|pantheon|bouclier psi)\b", re.I)),
    ("CODE", re.compile(r"\b(python|rust|c99|javascript|typescript|sql|git|docker|api|json|utf-8|keyerror|exception|bug|script|fonction|algorithme|ast|compilateur|ram|ssd|nvme|http|tcp|ssh|webhook|dataframe|opencl)\b", re.I)),
    ("MATERIEL", re.compile(r"\b(cpu|gpu|npu|ram|ssd|nvme|disque|memoire vive|mémoire vive|processeur|batterie|circuit|capteur|tension|courant|watt|silicium|lunar lake|arc 140v|puce|transistor|serveur|reseau|réseau)\b", re.I)),
    ("PHYSIQUE", re.compile(r"\b(energie|énergie|pression|temperature|température|gravite|gravité|quantique|atome|electron|électron|photon|plasma|fusion|thermodynamique|entropie|force|masse|vitesse|lumiere|lumière|molecule|molécule|photosynthese|photosynthèse|cellule|adn|biologie|chimie|gaz)\b", re.I)),
    ("MACRO", re.compile(r"\b(economie|économie|inflation|marche|marché|etat|état|gouvernement|societe|société|democratie|démocratie|institution|politique|geopolitique|géopolitique|climat|population|fiscalite|fiscalité|inegalite|inégalité)\b", re.I)),
]

# --- Marqueurs relationnels horizontaux (alignés sur alix_boucle_zeros.py & alix_web_ouvert.py) ---
_RE_REFUTE = re.compile(
    r"\b(ne cause pas|ne provoque pas|n'entraine pas|n'entraîne pas|ne guerit pas|ne guérit pas|"
    r"ne remplace pas|n'est pas|ne doit pas|ne jamais|faux|mythe|erreur|piege|piège|contredit|"
    r"refute|réfute|impossible|viole|eviter|éviter|sans preuve|aucune preuve|inefficace)\b",
    re.I,
)
_RE_CAUSE = re.compile(
    r"\b(cause|provoque|entraine|entraîne|induit|declenche|déclenche|produit|genere|génère|"
    r"engendre|augmente|diminue|reduit|réduit|provoquant|conduit a|conduit à|mène à|mene a)\b",
    re.I,
)
_RE_RESOUT = re.compile(
    r"\b(resout|résout|corrige|evite|évite|empeche|empêche|protege|protège|permet de|solution|"
    r"repare|répare|stabilise|reduit le risque|réduit le risque)\b",
    re.I,
)
_RE_OPPOSE = re.compile(
    r"\b(contrairement a|contrairement à|a l'inverse|à l'inverse|oppose|opposé|versus|\bvs\b|"
    r"alors que|tandis que|difference entre|différence entre|plutot que|plutôt que)\b",
    re.I,
)
_RE_IMPLIQUE = re.compile(
    r"\b(implique|requiert|necessite|nécessite|depend de|dépend de|suppose|signifie que|est un|est une)\b",
    re.I,
)

_STOPWORDS_FR = frozenset({
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou", "mais", "donc", "or", "ni", "car",
    "que", "qui", "quoi", "dont", "ou", "ce", "cet", "cette", "ces", "ca", "ça", "cela", "ceci",
    "dans", "sur", "sous", "avec", "sans", "pour", "par", "vers", "chez", "entre", "contre", "avant", "apres",
    "est", "sont", "etait", "etre", "avoir", "ont", "fait", "font", "peut", "peuvent", "doit", "doivent",
    "plus", "moins", "tres", "bien", "tout", "tous", "toute", "toutes", "autre", "autres", "meme", "aussi",
    "comme", "quand", "si", "alors", "ainsi", "pas", "ne", "non", "oui", "leur", "leurs", "son", "sa", "ses",
    "mon", "ma", "mes", "ton", "ta", "tes", "notre", "votre", "nous", "vous", "ils", "elles", "elle", "il", "on",
    "estce", "quil", "quelle", "quel", "quels", "quelles", "comment", "pourquoi", "the", "and", "for", "that",
    "this", "with", "from", "are", "was", "were", "have", "has", "not", "but", "can",
})


def _clean_space(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\r", " ").replace("\n", " ")).strip()


def _split_sentences(text: str) -> List[str]:
    parts = re.split(r"(?<=[\.\!\?\;\:])\s+|\n+", text.strip())
    return [_clean_space(p) for p in parts if len(_clean_space(p)) >= 14]


def _extract_keywords(text: str, sujet: str = "", limit: int = 6) -> List[str]:
    sujet_toks = set(re.findall(r"[a-z0-9_-]{3,}", norm_ascii(sujet)))
    words = re.findall(r"[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9'_-]{2,}", text)
    counts: Counter[str] = Counter()
    display: dict[str, str] = {}
    for w in words:
        w_clean = w.strip("'-_")
        nw = norm_ascii(w_clean)
        if len(nw) < 3 or nw in _STOPWORDS_FR or nw.isdigit():
            continue
        if nw in sujet_toks:
            continue
        counts[nw] += 1
        if nw not in display or (w_clean[0].isupper() and not display[nw][0].isupper()):
            display[nw] = w_clean.lower()
    top = [display[k] for k, _ in counts.most_common(limit)]
    if len(top) < 3:
        for fallback in ("concept", "mecanisme", "contexte"):
            if fallback not in top:
                top.append(fallback)
            if len(top) >= 3:
                break
    return top[:limit]


def _infer_scale(text: str, sujet: str, echelle_hint: Optional[str] = None) -> str:
    valid = {"PHYSIQUE", "MATERIEL", "CODE", "ALIX", "HUMAIN", "MACRO"}
    if echelle_hint and echelle_hint.upper() in valid:
        # On vérifie quand même si un marqueur fort contredit le hint générique HUMAIN
        if echelle_hint.upper() != "HUMAIN":
            return echelle_hint.upper()
    blob = f"{sujet} {text}"
    best_scale = "HUMAIN"
    best_hits = 0
    for sc, pat in _SCALE_CUES:
        hits = len(pat.findall(blob))
        if hits > best_hits:
            best_hits = hits
            best_scale = sc
    return best_scale


_DANGLING_TAIL = frozenset({
    "de", "du", "des", "d", "a", "au", "aux", "en", "le", "la", "les", "l",
    "un", "une", "et", "ou", "ni", "mais", "pour", "dans", "sur", "sous",
    "par", "avec", "sans", "vers", "chez", "entre", "qui", "que", "qu", "dont",
    "son", "sa", "ses", "leur", "leurs", "ce", "cet", "cette", "ces",
})


def _truncate_clean(s: str, max_len: int = 210) -> str:
    """Tronque proprement sur une frontière de mot, sans jamais couper un mot ni laisser une préposition pendante."""
    s = _clean_space(s)
    if len(s) <= max_len:
        return s.rstrip(" ,;:-")
    cut = s[:max_len]
    # Reculer jusqu'au dernier espace si on coupe au milieu d'un mot
    if len(s) > max_len and s[max_len] not in " .,;:!?":
        sp = cut.rfind(" ")
        if sp > max_len // 2:
            cut = cut[:sp]
    cut = cut.rstrip(" ,;:-")
    # Retirer d'éventuelles prépositions/articles pendants en fin de tronçon
    words = cut.split()
    while len(words) > 4 and norm_ascii(words[-1].strip("',.")) in _DANGLING_TAIL:
        words.pop()
    return " ".join(words).rstrip(" ,;:-")


def _infer_concept_name(sujet: str, text: str) -> str:
    s = _clean_space(sujet).strip(" ?!.,:;\"'«»")
    # Retirer les articles initiaux (formes longues d'abord + espace obligatoire!)
    s = re.sub(r"^(?:une|des|les|un|le|la)\s+|^(?:l'|l’)", "", s, flags=re.I).strip()
    if s and 2 <= len(s) <= 52:
        return s[0].upper() + s[1:] if s[0].islower() else s
    first = _split_sentences(text)[0] if _split_sentences(text) else text[:80]
    m = re.match(r"^(?:Le|La|Les|L'|Un|Une)?\s*([A-Za-zÀ-ÿ0-9\- ]{3,42}?)\s+(?:est|sont|designe|désigne|correspond|permet)", first)
    if m:
        res = _clean_space(m.group(1))
        return res[0].upper() + res[1:] if res else "Concept"
    kws = _extract_keywords(text, limit=2)
    return " ".join(kws[:2]).title() if kws else "Concept"


def _extract_horizontal_and_brulures(
    concept: str, sentences: List[str], keywords: List[str]
) -> Tuple[List[LienHorizontal], List[str]]:
    liens: List[LienHorizontal] = []
    brulures: List[str] = []

    for sent in sentences:
        low = sent.lower()
        if _RE_REFUTE.search(low) and len(brulures) < 2:
            brulures.append(_truncate_clean(sent, 180))

        rel = None
        if _RE_OPPOSE.search(low):
            rel = "OPPOSE"
        elif _RE_RESOUT.search(low):
            rel = "RESOUT"
        elif _RE_CAUSE.search(low):
            rel = "CAUSE"
        elif _RE_IMPLIQUE.search(low):
            rel = "IMPLIQUE"

        if rel and len(liens) < 3:
            # Cible = mot-clé saillant présent dans la phrase (différent du concept)
            s_norm = norm_ascii(sent)
            cible = None
            for kw in keywords:
                if norm_ascii(kw) in s_norm and norm_ascii(kw) not in norm_ascii(concept):
                    cible = kw
                    break
            if not cible:
                cible = keywords[0] if keywords else "effet"
            liens.append(LienHorizontal(relation=rel, cible=cible, detail=_truncate_clean(sent, 180)))

    if not liens:
        cible = keywords[0] if keywords else "propriete"
        detail = _truncate_clean(sentences[0], 180) if sentences else "relation structurelle attestee"
        liens.append(LienHorizontal(relation="IMPLIQUE", cible=cible, detail=detail))

    return liens, brulures


def distiller_en_alix_2d_0llm(
    extrait_brut: str,
    sujet: str = "",
    echelle_hint: Optional[str] = None,
    provenance: str = "DISTILLATEUR_AMONT_0LLM",
) -> Tuple[Optional[FicheConcept2D], str, List[str]]:
    """
    Distille un extrait brut en `FicheConcept2D` + texte `ALIX-2D` canonique à **0 LLM / 0 token**.

    Si `extrait_brut` est déjà une fiche `ALIX-2D` (commence par `ECHELLE:`), la valide directement.
    """
    raw = (extrait_brut or "").strip()
    if not raw:
        return None, "", ["Extrait vide"]

    if raw.upper().startswith("ECHELLE:"):
        fiche, errs = parse_alix_2d_text(raw, provenance=provenance)
        return fiche, raw, errs

    sentences = _split_sentences(raw)
    if not sentences:
        sentences = [_clean_space(raw)]

    is_ephemere = bool(_RE_EPHEMERE.search(f"{sujet} {raw}"))
    stockage = "EPHEMERE" if is_ephemere else "DURABLE"
    echelle = _infer_scale(raw, sujet, echelle_hint=echelle_hint)
    concept = _infer_concept_name(sujet, raw)
    keywords = _extract_keywords(raw, sujet=concept, limit=6)
    liens, brulures = _extract_horizontal_and_brulures(concept, sentences, keywords)

    if is_ephemere:
        contexte = "EPHEMERE"
    elif any(l.relation == "OPPOSE" for l in liens):
        contexte = "COMPARAISON"
    elif any(l.relation == "RESOUT" for l in liens) or brulures:
        contexte = "DIAGNOSTIC"
    else:
        contexte = "EXPLICATION"

    # Axe vertical CDDI (dimensions / déterminants / indicateurs) extrait sans invention et sans troncature en plein mot
    dim_txt = _truncate_clean(sentences[0], 210)
    det_txt = _truncate_clean(sentences[1], 190) if len(sentences) >= 2 else ", ".join(keywords[:3])
    ind_txt = _truncate_clean(sentences[2], 170) if len(sentences) >= 3 else ", ".join(keywords[2:5] or keywords[:2])

    # Formatage canonique ALIX-2D garanti conforme à `parse_alix_2d_text`
    def _safe_field(s: str) -> str:
        return _clean_space(s).replace("|", "/").replace(";", ",").replace("->", ":")

    lines = [
        f"ECHELLE: {echelle} | CONTEXTE: {contexte} | STOCKAGE: {stockage}",
        f"CONCEPT: {_safe_field(concept)} {{{', '.join(keywords)}}}",
        f"VERTICAL: dimensions={_safe_field(dim_txt)} ; déterminants={_safe_field(det_txt)} ; indicateurs={_safe_field(ind_txt)}",
    ]
    for l in liens[:2]:
        lines.append(
            f"HORIZONTAL: {_safe_field(concept)} {l.relation} {_safe_field(l.cible)} -> {_safe_field(l.detail)}"
        )
    if brulures:
        lines.append(f"BRULE: {_safe_field(brulures[0])}")

    alix_2d_text = "\n".join(lines)
    fiche, errs = parse_alix_2d_text(alix_2d_text, provenance=provenance)
    return fiche, alix_2d_text, errs


if __name__ == "__main__":
    sample = (
        "La mémoire vive RAM est rapide mais volatile : elle perd ses données sans courant. "
        "Contrairement à la RAM, un disque SSD NVMe stocke durablement les données même hors tension. "
        "Ne jamais confondre la capacité de stockage SSD avec la RAM disponible."
    )
    f, txt, errs = distiller_en_alix_2d_0llm(sample, sujet="RAM vs SSD")
    print("ERRS:", errs)
    print(txt)
