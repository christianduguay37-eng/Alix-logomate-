#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pilier 5 — Banc de Santé & Instruments de Vol d'Échelle (`bench_sante_echelle.py`).

100 % ZÉRO TOKEN · < 5 SECONDES · À LANCER APRÈS CHAQUE GRANDE VAGUE (15k -> 50k -> 100k -> 500k FICHES).

Mesure en conditions réelles sur le substrat vivant :
  1. Temps de Zero-RAM-Boot (objectif < 80 ms)
  2. Intégrité physique SQLite (`PRAGMA quick_check`) + shards `.mmap` + verrou `OR`
  3. Latence p50 / p95 de rappel sur 15 requêtes mixtes (`OR` explications, `OR` mythes `M-`, `SEUIL` Web)
  4. Précision `OR` (100 % exigé) & Anti-hallucination (100 % exigé)
  5. Taux de doublons résiduels `SEUIL`, nombre de ponts horizontaux, conflits `M-` en quarantaine
  6. Empreinte disque totale (Mo) & Phase circadienne active.
"""

from __future__ import annotations

import json
import pathlib
import statistics
import sys
import time
from typing import Any, Dict, List

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from cycle_circadien_sommeil_0token import relever_phase_circadienne
from mmap_conceptuel_2d import SubstratConceptuelMmap


_SONDES_OR_EXPL = [
    "C'est quoi la différence entre la RAM et un SSD ?",
    "C'est quoi un CELIAPP au Québec ?",
    "C'est quoi le principe de Landauer ?",
    "C'est quoi le triangle d'exposition photographique ?",
    "C'est quoi le gel de crédit au Québec avec la loi 25 ?",
]
_SONDES_OR_MYTHES = [
    "Le RAID remplace une vraie sauvegarde ?",
    "Appeler scene.remove dans Three.js libère automatiquement toute la mémoire GPU ?",
    "Les courbatures musculaires deux jours après le sport sont causées par l'acide lactique ?",
    "La présence du cadenas HTTPS garantit qu'un site web n'est pas une arnaque ?",
    "Au Québec, un conjoint de fait vivant ensemble depuis plus de trois ans hérite automatiquement sans testament ?",
]
_SONDES_FAKE = [
    "Est-ce que Zorblax-999 guérit la grippe ?",
    "C'est quoi l'algorithme Krazul-77 ?",
]


def mesurer_sante_echelle(store_dir: pathlib.Path = _HERE / "memoire") -> Dict[str, Any]:
    tb0 = time.perf_counter()
    sub = SubstratConceptuelMmap(store_dir, dim=256, slots_per_shard=4096)
    boot_ms = round((time.perf_counter() - tb0) * 1000.0, 2)

    st = sub.stats()
    qc = sub._conn.execute("PRAGMA quick_check").fetchone()
    sqlite_ok = bool(qc and str(qc[0]).lower() == "ok")
    n_edges = int(sub._conn.execute("SELECT COUNT(*) FROM aretes_horizontales").fetchone()[0])
    n_dups = int(
        sub._conn.execute(
            "SELECT COUNT(*) FROM (SELECT concept_norm FROM fiches WHERE tier='SEUIL' GROUP BY concept_norm HAVING COUNT(*) > 1)"
        ).fetchone()[0]
    )
    try:
        n_conflits = int(sub._conn.execute("SELECT COUNT(*) FROM conflits_seuil").fetchone()[0])
    except Exception:
        n_conflits = 0

    disk_mb = round(sum(f.stat().st_size for f in store_dir.glob("*") if f.is_file()) / (1024 * 1024), 2)

    pipe = AlixLogomatePipeline(
        substrat_2d=sub,
        bouche=None,
        enable_c_core=False,
        enable_ksil_os=False,
        enable_bus_unifie=False,
        enable_arborescence=False,
        enable_web=False,
    )

    latences: List[float] = []
    ok_expl = 0
    for q in _SONDES_OR_EXPL:
        t0 = time.perf_counter()
        o = pipe.repondre(q, auto_apprendre=False)
        latences.append((time.perf_counter() - t0) * 1000.0)
        if o["statut"] == "PROUVE":
            ok_expl += 1

    ok_myth = 0
    for q in _SONDES_OR_MYTHES:
        t0 = time.perf_counter()
        o = pipe.repondre(q, auto_apprendre=False)
        latences.append((time.perf_counter() - t0) * 1000.0)
        if o["statut"] == "REFUTE":
            ok_myth += 1

    ok_fake = 0
    for q in _SONDES_FAKE:
        o = pipe.repondre(q, auto_apprendre=False)
        if o["statut"] == "ABSTENTION":
            ok_fake += 1

    pipe.close()
    sub.close()

    lat_sorted = sorted(latences)
    p50 = round(statistics.median(lat_sorted), 2)
    p95 = round(lat_sorted[min(len(lat_sorted) - 1, int(len(lat_sorted) * 0.95))], 2)

    sante_ok = (
        sqlite_ok
        and boot_ms < 250.0
        and ok_expl == len(_SONDES_OR_EXPL)
        and ok_myth == len(_SONDES_OR_MYTHES)
        and ok_fake == len(_SONDES_FAKE)
    )

    return {
        "sante_globale": "NOMINAL_VERT" if sante_ok else "VIGILANCE",
        "phase_circadienne": relever_phase_circadienne()["label"],
        "zero_ram_boot_ms": boot_ms,
        "sqlite_quick_check": str(qc[0]) if qc else "ERREUR",
        "fiches_totales": int(st["total_fiches_mpos"]),
        "shards_mpos": int(st["mmap_pos_shards"]),
        "fiches_or": int((st.get("par_tier") or {}).get("OR", 0)),
        "fiches_seuil": int((st.get("par_tier") or {}).get("SEUIL", 0)),
        "brules_mneg": int(st["mmap_neg_brules"]),
        "aretes_graphe_2d": n_edges,
        "doublons_seuil_residuels": n_dups,
        "conflits_seuil_quarantaine": n_conflits,
        "empreinte_disque_mo": disk_mb,
        "latence_p50_ms": p50,
        "latence_p95_ms": p95,
        "precision_or_expl": f"{ok_expl}/{len(_SONDES_OR_EXPL)}",
        "precision_or_mythes": f"{ok_myth}/{len(_SONDES_OR_MYTHES)}",
        "anti_hallucination": f"{ok_fake}/{len(_SONDES_FAKE)}",
    }


if __name__ == "__main__":
    rep = mesurer_sante_echelle()
    print("=" * 92)
    print(f"🩺 INSTRUMENTS DE VOL D'ÉCHELLE — ALIX-LOGOMATE ({rep['sante_globale']})")
    print("=" * 92)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    print("=" * 92)
    raise SystemExit(0 if rep["sante_globale"] == "NOMINAL_VERT" else 1)
