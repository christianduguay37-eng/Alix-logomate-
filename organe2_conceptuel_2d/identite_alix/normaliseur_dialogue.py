#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Normaliseur de Signal Conversationnel Brut (100 % 0-Token · Français & Québécois rapide).

Corrige les inversions de frappe et homophones fréquents dans le dialogue spontané
AVANT la détection d'intention identitaire/pragmatique, sans jamais toucher aux noms propres
ni aux termes scientifiques rares.
Exemples réels :
  - « ets tu capable de reflechir » -> « es-tu capable de réfléchir »
  - « sa semble etre un film interessant tu a choisi ce film au hasard »
    -> « ça semble être un film intéressant tu as choisi ce film au hasard »
  - « toi de quoi aimerais tu jaser » -> « toi de quoi aimerais-tu jaser »
"""

from __future__ import annotations

import re
from typing import List, Tuple

_PATTERNS_DIALOGUE: List[Tuple[re.Pattern[str], str]] = [
    # Contractions & fautes fréquentes sur 2e personne ("es-tu", "tu es", "tu as")
    (re.compile(r"\b(?:ets|es)\s+tu\b", re.I), "es-tu"),
    (re.compile(r"\bet\s+tu\s+(?=(?:capable|consciente|vivante|prete|prête|s[uû]re|une|un|d'accord|l[aà]))", re.I), "es-tu "),
    (re.compile(r"\b(?:ter|t'es|tes)\s+(?:capable|consciente|vivante|prete|prête|vraiment|une|un|qui|la|là|s[uû]re)\b", re.I), lambda m: "tu es " + m.group(0).split()[-1]),
    (re.compile(r"\btu\s+a\s+(?=(?:choisi|dit|fait|pris|vu|lu|trouv|pens|voulu|eu|mis|sorti|gard|retenu|appris|oubli))", re.I), "tu as "),
    (re.compile(r"\b(?:ta|t'a)\s+(?=(?:choisi|dit|fait|pris|vu|lu|trouv|pens|voulu|eu|mis|sorti|gard|retenu|appris|oubli))", re.I), "tu as "),
    (re.compile(r"\baimerais\s+tu\b", re.I), "aimerais-tu"),
    (re.compile(r"\bveux\s+tu\b", re.I), "veux-tu"),
    (re.compile(r"\bvoudrais\s+tu\b", re.I), "voudrais-tu"),
    (re.compile(r"\bpeux\s+tu\b", re.I), "peux-tu"),
    (re.compile(r"\bpourrais\s+tu\b", re.I), "pourrais-tu"),
    (re.compile(r"\bsais\s+tu\b", re.I), "sais-tu"),
    (re.compile(r"\bpenses\s+tu\b", re.I), "penses-tu"),
    (re.compile(r"\bas\s+tu\b", re.I), "as-tu"),
    (re.compile(r"\bvas\s+tu\b", re.I), "vas-tu"),
    (re.compile(r"\bsouviens\s+tu\b", re.I), "souviens-tu"),
    (re.compile(r"\bqui\s+ets\s+tu\b", re.I), "qui es-tu"),
    # 1re personne québécoise rapide
    (re.compile(r"\bchu\b", re.I), "je suis"),
    (re.compile(r"\bj(?:ai|'ai)\b", re.I), "j'ai"),
    (re.compile(r"\bjveux\b", re.I), "je veux"),
    (re.compile(r"\bjaimerais\b", re.I), "j'aimerais"),
    # Homophones "sa -> ça" et "ces -> c'est" devant verbe/adverbe/déterminant
    (re.compile(r"\bsa\s+(?=(?:semble|marche|va|veut|te|me|nous|fait|donne|sert|vient|peut|doit|reste|parait|paraît|me\s+tente|te\s+tente|depend|dépend|vaut|change|compte|clique|roule|fonctionne|serait|etait|était|a\s+l'air|n'a))", re.I), "ça "),
    (re.compile(r"\bces\s+(?=(?:vrai|faux|bon|bien|clair|fou|cool|super|plate|mieux|pas|un|une|le|la|mon|ma|ton|ta|quoi|qui|pour|parce|de|du|quand|comment|pourquoi|juste|vraiment|toujours|jamais|encore))", re.I), "c'est "),
    # Fautes d'orthographe courantes sur mots clés d'identité / pensée / mémoire
    (re.compile(r"\breflech[iy]r\b", re.I), "réfléchir"),
    (re.compile(r"\breflech[iy]s?\b", re.I), "réfléchis"),
    (re.compile(r"\bpersonalit(?:er|e|é)\b", re.I), "personnalité"),
    (re.compile(r"\bpersonnalit(?:er|e)\b", re.I), "personnalité"),
    (re.compile(r"\bidentit(?:er|e)\b", re.I), "identité"),
    (re.compile(r"\bmemoire\b", re.I), "mémoire"),
    (re.compile(r"\binteressant(e?s?)\b", re.I), r"intéressant\1"),
    (re.compile(r"\bhasar\b", re.I), "hasard"),
    (re.compile(r"\betre\b", re.I), "être"),
    (re.compile(r"\bemotions?\b", re.I), lambda m: "émotion" + ("s" if m.group(0).lower().endswith("s") else "")),
    (re.compile(r"\bsouvien\b", re.I), "souviens"),
    (re.compile(r"\bretien\b", re.I), "retiens"),
    (re.compile(r"\bdiscuter\b", re.I), "discuter"),
    (re.compile(r"\bjas[ée]r?\b", re.I), "jaser"),
    (re.compile(r"\bpropre\s+a\s+toi\b", re.I), "propre à toi"),
]


def normaliser_dialogue_brut(texte: str) -> str:
    """Nettoie les typos conversationnelles courantes pour fiabiliser le routage pragmatique."""
    s = (texte or "").strip()
    if not s:
        return ""
    s = re.sub(r"\s+", " ", s)
    for pat, repl in _PATTERNS_DIALOGUE:
        s = pat.sub(repl, s)
    return s.strip()
