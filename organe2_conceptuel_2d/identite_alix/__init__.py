#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Package `identite_alix` — Identité, Personnalité Vivante & Mémoire Propre Séparée des 5M Fiches.

100 % 0-TOKEN · 100 % AUTONOME SUR C: · STRICTEMENT ISOLÉ DU SUBSTRAT ENCYCLOPÉDIQUE 5M.
"""

from .memoire_propre_0token import MemoirePropreAlix
from .normaliseur_dialogue import normaliser_dialogue_brut
from .noyau_identite_alix import NoyauIdentiteAlix

__all__ = [
    "MemoirePropreAlix",
    "NoyauIdentiteAlix",
    "normaliser_dialogue_brut",
]
