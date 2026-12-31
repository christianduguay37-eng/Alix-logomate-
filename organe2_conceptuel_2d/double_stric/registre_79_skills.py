#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Registre & Exécuteur Composable des 79+ Skills VERALUME × KAIROS (100 % Autonome sur C: · 0 Token).

Charge `skills_veralume_79.json` compilé depuis l'Exocerveau (zéro dépendance `D:\` au runtime),
indexe chaque skill par phase STRIC (`V1`, `V2`, `V3`, `V4_O4`, `V4_O3`, `V4_O2`, `V5`), tier et tags,
et sélectionne dynamiquement la chaîne de skills pertinente pour chaque étape de la boucle Double STRIC.
"""

from __future__ import annotations

import collections
import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Optional, Sequence

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import norm_ascii

DEFAULT_SKILLS_JSON = _HERE / "skills_veralume_79.json"

# Chaînes canoniques par phase Double STRIC (garantit que les opérateurs invariants tournent toujours)
CHAINE_CANONIQUE_PHASE: Dict[str, List[str]] = {
    "V1": ["prise-de-terre", "inaccessibilite-n-cp", "temporal-geometry-classifier"],
    "V2": ["double-stric-o0", "kernel-cp-activator", "adaptive-threshold"],
    "V3": ["convergence-detector", "pattern-extractor", "score-profile-classifier"],
    "V4_O4": ["o4-immunite", "hysteresis-contrainte", "bouclier-psi"],
    "V4_O3": ["o3-epreuve", "honesty-auditor", "coherence-validator", "bias-regeneration-detector"],
    "V4_O2": ["o2-chiralite", "souverainete-st"],
    "V5": ["o1-transport", "density-calibrator", "o5-evolution", "spirale-neguentropique"],
}


class RegistreSkillsVeralume:
    """Registre léger (< 1 ms au boot) et sélecteur dynamique des Skills VERALUME sur C:."""

    def __init__(self, json_path: Optional[pathlib.Path] = None) -> None:
        self.json_path = json_path or DEFAULT_SKILLS_JSON
        self.skills: List[Dict[str, Any]] = []
        self.by_id: Dict[str, Dict[str, Any]] = {}
        self.by_phase: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
        self._tok_index: Dict[str, List[str]] = collections.defaultdict(list)
        self._charger()

    def _charger(self) -> None:
        if not self.json_path.exists():
            return
        try:
            data = json.loads(self.json_path.read_text(encoding="utf-8"))
            items = data.get("skills") or []
        except Exception:
            items = []

        for sk in items:
            sid = str(sk.get("id") or "").strip()
            if not sid:
                continue
            self.skills.append(sk)
            self.by_id[sid] = sk
            ph = str(sk.get("phase_stric") or "V2")
            self.by_phase[ph].append(sk)
            blob = norm_ascii(
                f"{sid} {sk.get('title', '')} {sk.get('category', '')} "
                + " ".join(sk.get("tags") or [])
                + " "
                + str(sk.get("summary", ""))[:160]
            )
            for tok in set(re.findall(r"[a-z0-9]{4,}", blob)):
                self._tok_index[tok].append(sid)

    @property
    def total_skills(self) -> int:
        return len(self.skills)

    def selectionner_pour_phase(
        self,
        phase: str,
        texte: str = "",
        contexte_tags: Optional[Sequence[str]] = None,
        limit: int = 5,
    ) -> List[str]:
        """Retourne les IDs de skills actifs pour une phase STRIC et un énoncé donné (< 0,2 ms)."""
        chosen: List[str] = []
        seen = set()

        # 1. Socle canonique de la phase (si présent dans le registre ou nom d'opérateur invariant)
        for base_id in CHAINE_CANONIQUE_PHASE.get(phase, []):
            matched_id = self._match_canonical(base_id)
            if matched_id and matched_id not in seen:
                seen.add(matched_id)
                chosen.append(matched_id)

        # 2. Skills contextuels déclenchés par les mots/tags de l'énoncé dans la même phase
        query_blob = norm_ascii(f"{texte} {' '.join(contexte_tags or [])}")
        q_toks = set(re.findall(r"[a-z0-9]{4,}", query_blob))
        votes: Dict[str, int] = collections.Counter()
        for t in q_toks:
            for sid in self._tok_index.get(t, ()):
                sk = self.by_id.get(sid)
                if sk and (sk.get("phase_stric") == phase or phase == "V2"):
                    votes[sid] += 1

        for sid, _v in sorted(votes.items(), key=lambda kv: -kv[1]):
            if sid not in seen:
                seen.add(sid)
                chosen.append(sid)
            if len(chosen) >= limit:
                break

        return chosen[:limit]

    def _match_canonical(self, key: str) -> Optional[str]:
        if key in self.by_id:
            return key
        k_n = key.replace("-", "")
        for sid in self.by_id:
            if key in sid or k_n in sid.replace("-", "").replace("_", ""):
                return sid
        return key

    def chercher_skills(self, requete: str, limit: int = 6) -> List[Dict[str, Any]]:
        """Recherche sémantique rapide dans les 79+ skills par mots-clés."""
        q_toks = set(re.findall(r"[a-z0-9]{3,}", norm_ascii(requete)))
        if not q_toks:
            return self.skills[:limit]
        votes: Dict[str, int] = collections.Counter()
        for t in q_toks:
            for sid in self._tok_index.get(t, ()):
                votes[sid] += 1
        ranked = [self.by_id[sid] for sid, _ in sorted(votes.items(), key=lambda kv: -kv[1])[:limit] if sid in self.by_id]
        return ranked or self.skills[:limit]

    def resume_prose(self) -> str:
        """Présente l'arsenal actif des skills en prose naturelle."""
        par_ph = {ph: len(lst) for ph, lst in sorted(self.by_phase.items())}
        details = ", ".join(f"{ph} ({n})" for ph, n in par_ph.items())
        return (
            f"J'ai actuellement {self.total_skills} skills VERALUME × KAIROS autonomes chargés directement sur C: "
            f"et répartis sur les phases de ma boucle Double STRIC : {details}. "
            "À chaque question, les bons skills de chaque phase s'activent avant ma réponse — notamment l'ancrage (V1), "
            "le traitement libre (V2), le registre tri-modal R/M/A (V3), le tribunal d'immunité O4 et d'épreuve O3 (V4), "
            "puis le calibrage de sortie et la méta-évolution O5 (V5)."
        )

    def stats(self) -> Dict[str, Any]:
        return {
            "total_skills": self.total_skills,
            "autonome_c": self.json_path.exists(),
            "par_phase": {k: len(v) for k, v in sorted(self.by_phase.items())},
        }
