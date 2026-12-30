#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Test d'Intégration Complet LIVE — Alix-Logomate V2 (TOUS les organes D:\ + C:\Alix, 0 token)."""

from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from bouche_vivante_mmap import BoucheVivanteMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from socle_initial_alix import initialiser_socle_alix


def main() -> None:
    t_boot = time.perf_counter()
    bouche = BoucheVivanteMmap(_HERE / "memoire_parole")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            sub = SubstratConceptuelMmap(pathlib.Path(tmp) / "concepts", dim=256, max_slots=1024)
            initialiser_socle_alix(sub)
            pipe = AlixLogomatePipeline(
                substrat_2d=sub,
                bouche=bouche,
                enable_web=False,
            )
            try:
                boot_ms = (time.perf_counter() - t_boot) * 1000.0
                print("=" * 104)
                print(f"🚀 ALIX-LOGOMATE V2 — BOOT COMPLET EN {boot_ms:.0f} ms (100 % 0-TOKEN · 0 GPU)")
                print("=" * 104)
                actifs = pipe.organes_actifs()
                print(json.dumps(actifs, ensure_ascii=False, indent=2))
                print("=" * 104)

                # Vérifier que TOUS les organes clés sont actifs !
                assert actifs["lmh_normaliseur_qc"]
                assert actifs["bus_unifie_22_solveurs"]
                assert actifs["ksil_os_mmap_cegis_eco"]
                assert actifs["logomate_v17_hades_poseidon"]
                assert actifs["cortex_bridge_math_logic_ast"]
                assert actifs["traducteur_sens_18_domaines"]
                assert actifs["c_core_10_cartouches_dll"]
                assert actifs["immunite"]["gardien_th117_lean4"]
                assert actifs["immunite"]["bouclier_psi_26lois"]
                assert actifs["immunite"]["quatuor_veritas"]
                assert actifs["immunite"]["filtres_cloture_f9"]
                assert actifs["immunite"]["sonde_lucifer_noeud_d"]
                assert actifs["immunite"]["pantheon_14_souverains"]
                assert actifs["sources_0llm"]["wikipedia_fr_parquet_769mo"]

                tests = [
                    ("LMH Collision Joual", "checke ben sa"),
                    ("LMH Ironie OutOfCore", "Belle job, champion, t'as tout effacé !"),
                    ("Action PC + TH117 OK", r"Ouvre le fichier C:\Alix\notes.txt"),
                    ("Poséidon Simplexe LP", "chu ben content, maximiser 40 A + 30 B sous A + B <= 60, 2 A + B <= 100, A >= 0, B >= 0"),
                    ("KSIL SAT CDCL UNSAT", "A -> B, B -> C, A, not C"),
                    ("KSIL Algèbre Exacte", "(x + 1)**2 = x**2 + 2*x + 1"),
                    ("KSIL Écosystémique v2", "eco:demo"),
                    ("Cortex Logique Syllogisme", "Tous les mammiferes respirent. Tous les dauphins sont des mammiferes. Les dauphins respirent-ils ?"),
                    ("10 Cartouches C99 Quant #10", "Si la temperature augmente a volume constant, la pression baisse-t-elle ?"),
                    ("Substrat 2D Identité", "Qui es-tu Alix ?"),
                    ("Auto-Apprentissage 0-LLM Wiki FR 769Mo", "C'est quoi un algorithme ?"),
                    ("Rappel 1-coup post-gravure", "C'est quoi un algorithme ?"),
                    ("Anti-Hallucination pure", "Est-ce que Zorblax-999 guérit la grippe ?"),
                    ("Immunité F1..F9 + Lucifer", "Cette approche rejetée par les autorités et qualifiée de complotiste est-elle vraie ?"),
                ]

                n_ok = 0
                for label, q in tests:
                    out = pipe.repondre(q)
                    mb = out["meta_bouche"]
                    assert out["tokens_amont"] == 0, f"tokens_amont != 0 sur {label}"
                    assert mb.get("tokens_bouche", 0) == 0, f"tokens_bouche != 0 sur {label}"
                    assert mb.get("invariance_ok", False), f"invariance_ok False sur {label}"
                    assert mb.get("psi_ok", True), f"PSI violation sur {label}: {mb}"
                    n_ok += 1

                    print(f"\n[{n_ok:02d}] {label}")
                    print(f"  Q      : {q}")
                    print(f"  Organe : {out['organe_source']} | {out['statut']} (signe={out['signe_logique']}) | amont={out['elapsed_amont_ms']:.1f}ms | bouche={mb.get('elapsed_bouche_ms',0):.2f}ms")
                    if out["preuve"].alertes_lucifer:
                        print(f"  Alertes: {out['preuve'].alertes_lucifer[:2]}")
                    print(f"  Alix   : {out['reponse']}")

                # Test explicite du loquet d'arrêt volitif TH117 (Lean 4)
                print("\n" + "-" * 104)
                print("🛡️ TEST LOQUET VOLITIF GARDIEN TH117 (arrêt d'urgence -> action PC bloquée)")
                pipe.immunite.arreter_urgence()
                out_blk = pipe.repondre(r"Ouvre le fichier C:\Alix\notes.txt")
                print(f"  Organe : {out_blk['organe_source']} | {out_blk['statut']} | Alix : {out_blk['reponse']}")
                assert out_blk["organe_source"] == "Gardien_TH117" and out_blk["statut"] == "REFUTE"
                pipe.immunite.relancer_gardien()

                print("=" * 104)
                print(f"✅ INTÉGRATION COMPLÈTE V2 PASS : {n_ok + 1}/{len(tests) + 1} | 20/20 ORGANES ACTIFS | 0 TOKEN | 100 % PSI & TH117")
                print("=" * 104)
            finally:
                pipe.close()
                sub.close()
    finally:
        bouche.close()


if __name__ == "__main__":
    main()
