#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Module 6 — La Boucle d'Auto-Extension Propre en 4 Tiroirs (Zéro Par-Cœur `(Q, R)`).

Règle d'hygiène anti-pourrissement pour passer du million au milliard :
  - INTERDICTION ABSOLUE de stocker une paire `(question, réponse)`.
  - Tout échec sur un texte réel ou un test aveugle est classé dans EXACTEMENT 1 des 4 tiroirs :
      1. `TIROIR_1_SURFACE`     -> patch phonétique / lemme dans le Module 1.
      2. `TIROIR_2_PRIMITIVE`   -> patch (expression -> Primitive 80 + Polarité + Karttunen) dans le Module 2.
      3. `TIROIR_3_ARETE_TYPEE` -> insertion d'une arête typée (`EST_UN`, `PARTIE_DE`, `IMPLIQUE`, etc.) dans le Module 3.
      4. `TIROIR_4_OPERATEUR`   -> ticket d'opérateur + test unitaire de non-régression pour Module 4/5.
"""

from __future__ import annotations

import json
import pathlib
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional

from .m1_decodeur_signal import DecodeurSignalBrut
from .m2_isa_frames import CompilateurFramesISA, PRIMITIVES_80
from .m3_graphe_type import GrapheTypeISA, TYPES_ARETES_10

TIROIRS_4 = (
    "TIROIR_1_SURFACE",
    "TIROIR_2_PRIMITIVE",
    "TIROIR_3_ARETE_TYPEE",
    "TIROIR_4_OPERATEUR",
)


@dataclass
class PatchStructurel:
    tiroir: str
    payload: Dict[str, Any]
    motif_echec: str
    ts: float


class BoucleAutoExtension4Tiroirs:
    """Enregistre, valide et applique les patches structurels M1..M5 sans jamais mémoriser de `(Q, R)`."""

    def __init__(
        self,
        ledger_path: Optional[pathlib.Path] = None,
        decodeur: Optional[DecodeurSignalBrut] = None,
        compilateur: Optional[CompilateurFramesISA] = None,
        graphe: Optional[GrapheTypeISA] = None,
    ) -> None:
        self.ledger_path = ledger_path
        self.decodeur = decodeur
        self.compilateur = compilateur
        self.graphe = graphe
        self.patches: List[PatchStructurel] = []
        if self.ledger_path is not None and self.ledger_path.exists():
            self._recharger_ledger()

    def enregistrer_patch(self, tiroir: str, payload: Dict[str, Any], motif_echec: str) -> PatchStructurel:
        if tiroir not in TIROIRS_4:
            raise ValueError(f"Tiroir invalide (doit être dans {TIROIRS_4}) : {tiroir}")
        # VERROU ANTI-PAR-COEUR : interdit toute clé `question`/`reponse`/`answer`/`gold` !
        forbidden = {"question", "reponse", "réponse", "answer", "gold", "qa_pair"}
        if forbidden & {k.lower() for k in payload.keys()}:
            raise ValueError("INTERDIT (Module 6) : stockage d'une paire (question, réponse) refusé. Seul un patch structurel est autorisé.")

        # Validation stricte par tiroir
        if tiroir == "TIROIR_1_SURFACE":
            if "forme_sale" not in payload or "forme_propre" not in payload:
                raise ValueError("TIROIR_1_SURFACE exige {forme_sale, forme_propre}")
        elif tiroir == "TIROIR_2_PRIMITIVE":
            if "motif_regex" not in payload or payload.get("primitive") not in PRIMITIVES_80:
                raise ValueError("TIROIR_2_PRIMITIVE exige {motif_regex, primitive in PRIMITIVES_80}")
        elif tiroir == "TIROIR_3_ARETE_TYPEE":
            t_ar = str(payload.get("type_arete", "")).upper()
            if t_ar not in TYPES_ARETES_10 or "src" not in payload or "dst" not in payload:
                raise ValueError("TIROIR_3_ARETE_TYPEE exige {src, type_arete in TYPES_ARETES_10, dst, tier}")
        elif tiroir == "TIROIR_4_OPERATEUR":
            if "operateur" not in payload or "test_non_regression" not in payload:
                raise ValueError("TIROIR_4_OPERATEUR exige {operateur, test_non_regression}")

        patch = PatchStructurel(tiroir=tiroir, payload=dict(payload), motif_echec=motif_echec, ts=time.time())
        self._appliquer_patch(patch)
        self.patches.append(patch)

        if self.ledger_path is not None:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with self.ledger_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(asdict(patch), ensure_ascii=False) + "\n")
        return patch

    def _appliquer_patch(self, p: PatchStructurel) -> None:
        if p.tiroir == "TIROIR_1_SURFACE" and self.decodeur is not None:
            self.decodeur.ajouter_patch_surface(p.payload["forme_sale"], p.payload["forme_propre"])
        elif p.tiroir == "TIROIR_2_PRIMITIVE" and self.compilateur is not None:
            self.compilateur.ajouter_patch_primitive(
                p.payload["motif_regex"],
                p.payload["primitive"],
                int(p.payload.get("polarite", +1)),
                p.payload.get("karttunen"),
            )
        elif p.tiroir == "TIROIR_3_ARETE_TYPEE" and self.graphe is not None:
            self.graphe.ajouter_arete(
                p.payload["src"],
                p.payload["type_arete"],
                p.payload["dst"],
                tier=str(p.payload.get("tier", "OR")),
                source_orig="PATCH_M6",
            )

    def _recharger_ledger(self) -> None:
        assert self.ledger_path is not None
        for line in self.ledger_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            p = PatchStructurel(
                tiroir=row["tiroir"],
                payload=row["payload"],
                motif_echec=row.get("motif_echec", ""),
                ts=float(row.get("ts", 0.0)),
            )
            self._appliquer_patch(p)
            self.patches.append(p)
