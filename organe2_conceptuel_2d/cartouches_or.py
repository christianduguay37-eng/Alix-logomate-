#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gestionnaire de Cartouches de Savoir Curatées `OR` (`cartouches_or.py`).

Chaque Cartouche `OR` est :
  - Un fichier `.jsonl` lisible à l'œil nu, versionnable sur GitHub et scellé par SHA-256
  - Strictement validé par `FicheConcept2D.validate()` avant gravure
  - Gravé dans `SubstratConceptuelMmap` avec `tier='OR'`, `validations_reelles >= 3`
    (protection ×4 contre l'oubli) et ses pistes `M-` (`BRULE` anti-mythes) dans `mneg`.
  - Totalement étanche par rapport au Sas de Quarantaine `SEUIL` (découvertes brutes).
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import sys
import time
from typing import Dict, Iterable, List, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import FicheConcept2D
from mmap_conceptuel_2d import SubstratConceptuelMmap

CARTOUCHES_DIR = _HERE / "cartouches_or"


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def exporter_cartouche_jsonl(
    nom_cartouche: str,
    fiches: Iterable[FicheConcept2D],
    out_dir: pathlib.Path = CARTOUCHES_DIR,
) -> Dict[str, object]:
    """Valide et scelle une Cartouche OR en fichier `.jsonl` portable avec empreinte SHA-256."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{nom_cartouche}.jsonl"
    valides: List[FicheConcept2D] = []
    rejetees: List[Tuple[str, List[str]]] = []

    for f in fiches:
        f.validations_reelles = max(3, int(f.validations_reelles))
        if not f.provenance.startswith("CARTOUCHE_OR"):
            f.provenance = f"CARTOUCHE_OR/{nom_cartouche}"
        ok, errs = f.validate()
        if ok:
            valides.append(f)
        else:
            rejetees.append((f.concept, errs))

    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for f in valides:
            d = f.to_dict()
            d["created_at"] = 0.0
            d["updated_at"] = 0.0  # Horodatage canonique -> empreinte SHA-256 100 % reproductible
            fh.write(json.dumps(d, ensure_ascii=False) + "\n")

    digest = sha256_file(path)
    return {
        "cartouche": nom_cartouche,
        "fichier": str(path),
        "valides": len(valides),
        "rejetees": rejetees,
        "brules_mneg": sum(len(f.brules) for f in valides),
        "sha256": digest[:16],
    }


def charger_cartouche_jsonl(
    path: pathlib.Path,
    sub: SubstratConceptuelMmap,
) -> Dict[str, object]:
    """Charge une Cartouche `.jsonl` scellée directement en `tier='OR'` dans `SubstratConceptuelMmap`."""
    nom = path.stem
    fiches: List[FicheConcept2D] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            f = FicheConcept2D.from_dict(json.loads(line))
            f.validations_reelles = max(3, f.validations_reelles)
            fiches.append(f)
    res = sub.graver_batch(fiches, tier="OR", cartouche=nom)
    res["cartouche"] = nom
    res["sha256"] = sha256_file(path)[:16]
    return res


def installer_toutes_cartouches_or(
    sub: SubstratConceptuelMmap,
    cartouches_dir: pathlib.Path = CARTOUCHES_DIR,
) -> List[Dict[str, object]]:
    """Installe toutes les Cartouches `OR` présentes dans `cartouches_or/*.jsonl`."""
    if not cartouches_dir.exists():
        return []
    rapports = []
    for p in sorted(cartouches_dir.glob("*.jsonl")):
        rapports.append(charger_cartouche_jsonl(p, sub))
    return rapports
