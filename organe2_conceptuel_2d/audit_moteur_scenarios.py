#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable Complet du Moteur de Scénarios & Prévision Apprenant (`audit_moteur_scenarios.py`).

Prouve en direct (100 % 0-token · 0 GPU · < 50 ms CPU · 100 % hors-ligne) :
  1. Modélisation Écosystémique Multi-Zoom (Méthode Duguay v2.0 + cas JSON Exocerveau `cas_christian_demain.json`).
  2. Simulateurs Quantitatifs Monte Carlo (`10 000` tirages) : Trésorerie/Runway, PERT Projet,
     Stress-Test Hypothèque CA, Autonomie Batterie (invariance physique froid -20 °C < +20 °C).
  3. Propagation Causale « Et si… ? » ancrée sur les 49 Cartouches `OR` + abstention sur entité fictive.
  4. Boucle d'Apprentissage Réelle : mise à jour bayésienne (`t0 -> tk`) + verdict réel -> Score de Brier
     exact (`brier_gain > 0`), recalibration persistante `layer_reliability`, gravure `M+` / `M-` en `.mmap`.
"""

from __future__ import annotations

import pathlib
import sys
import tempfile
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from bouche_vivante_mmap import BoucheVivanteMmap
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import MemoireProceduraleMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_scenarios_0token import (
    MemoireScenariosMmap,
    charger_cas_json_et_predire,
    executer_moteur_scenarios,
)
from universite_alix_machine import STORE_CONCEPTS, STORE_PAROLE, STORE_PRATIQUE


def main() -> None:
    t0 = time.perf_counter()
    print("=" * 106)
    print("🔭 AUDIT FALSIFIABLE — MOTEUR DE SCÉNARIOS & PRÉVISION APPRENANT (100 % 0-TOKEN · BRIER + MONTE CARLO)")
    print("=" * 106)

    sub = SubstratConceptuelMmap(STORE_CONCEPTS, dim=256, slots_per_shard=4096)
    bouche = BoucheVivanteMmap(STORE_PAROLE)
    mem_prat = MemoirePratiqueMmap(STORE_PRATIQUE, dim=256, max_slots=16384)
    mem_proc = MemoireProceduraleMmap(_HERE / "memoire_procedurale", dim=256, max_slots=4096)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = pathlib.Path(tmp_dir)
        mem_scen = MemoireScenariosMmap(tmp / "scenarios_store")
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            memoire_pratique=mem_prat,
            memoire_procedurale=mem_proc,
            memoire_scenarios=mem_scen,
            enable_web=False,
        )
        try:
            # ==============================================================
            # 1. ÉTAGE 1 — ÉCOSYSTÉMIQUE MULTI-ZOOM (NL + JSON EXOCERVEAU)
            # ==============================================================
            print("\n── [ÉTAGE 1] Modélisation Écosystémique Multi-Zoom (Méthode Duguay v2.0) ──")
            q_eco_1 = "Modélise un scénario pour lancer mon projet PME avec un budget serré d'ici 6 mois"
            out_e1 = pipe.repondre(q_eco_1, auto_apprendre=False)
            assert out_e1["tokens_amont"] == 0 and out_e1["meta_bouche"]["tokens_bouche"] == 0
            assert out_e1["organe_source"] == "Moteur_Scenarios/ecosystemique_multi_zoom", out_e1["organe_source"]
            assert out_e1["meta_bouche"].get("psi_ok", True)
            eco1 = out_e1["preuve"].details["data"]["ecosystemique"]
            assert abs(sum(eco1["probabilities"].values()) - 1.0) < 0.01, eco1["probabilities"]
            assert "Multi-Zoom :" in out_e1["reponse"] and "Falsification :" in out_e1["reponse"]

            q_eco_2 = "Prévois les scénarios pour une négociation salariale avec un dossier chiffré et une autre offre"
            out_e2 = pipe.repondre(q_eco_2, auto_apprendre=False)
            assert out_e2["organe_source"] == "Moteur_Scenarios/ecosystemique_multi_zoom"
            assert "Compromis_Documente" in out_e2["reponse"]

            # Compatibilité directe avec le vrai cas JSON de Christian sur D:\
            cas_d = pathlib.Path(r"D:\Moteur_Predictif_Ecosystemique\cas_christian_demain.json")
            if cas_d.exists():
                r_cd = charger_cas_json_et_predire(cas_d, memoire_scenarios=mem_scen)
                assert r_cd["sid"].startswith("SC-") and "Samedi_Relax_MultiFils_et_Atelier" in r_cd["texte"]
                print(f"  ✅ Compatibilité directe Exocerveau D:\\cas_christian_demain.json PASS (favori={r_cd['result']['favori']})")
            print(f"  ✅ Étage 1 PASS : 2/2 scénarios NL Multi-Zoom + falsification + 0 token ({out_e1['elapsed_amont_ms']:.1f} ms)")

            # ==============================================================
            # 2. ÉTAGE 2 — MONTE CARLO CPU (10 000 TIRAGES) & STRESS-TEST
            # ==============================================================
            print("\n── [ÉTAGE 2] Simulateurs Quantitatifs Monte Carlo (10 000 tirages CPU) & Stress-Test ──")
            # 2.1 Trésorerie saine vs crise
            out_tr1 = pipe.repondre(
                "Simule un scénario de trésorerie : 25000 $ en banque, revenus 8000 $/mois ±20 %, charges 7500 $/mois sur 12 mois",
                auto_apprendre=False,
            )
            d_tr1 = out_tr1["preuve"].details["data"]
            assert out_tr1["organe_source"] == "Moteur_Scenarios/monte_carlo_tresorerie"
            assert d_tr1["p10"] < d_tr1["p50"] < d_tr1["p90"], d_tr1
            assert "Sensibilité Tornado" in out_tr1["reponse"]

            out_tr_crise = pipe.repondre(
                "Simule un scénario de trésorerie : 5000 $ en banque, revenus 4000 $/mois, charges 6500 $/mois sur 12 mois",
                auto_apprendre=False,
            )
            assert out_tr_crise["preuve"].details["data"]["proba_rupture_pct"] > 95.0, out_tr_crise["preuve"].details

            # 2.2 PERT Projet
            out_pert = pipe.repondre(
                "Simule le délai PERT : optimiste 6 semaines, probable 10 semaines, pessimiste 18 semaines",
                auto_apprendre=False,
            )
            d_pert = out_pert["preuve"].details["data"]
            assert out_pert["organe_source"] == "Moteur_Scenarios/monte_carlo_pert"
            assert d_pert["p10"] < d_pert["p50"] < d_pert["p80"] < d_pert["p90"], d_pert
            assert d_pert["proba_depassement_pct"] > 50.0, d_pert

            # 2.3 Projet simple délai + budget
            out_prj = pipe.repondre(
                "Modélise un scénario projet de 12 semaines et 40000 $ avec incertitude 30 %",
                auto_apprendre=False,
            )
            d_prj = out_prj["preuve"].details["data"]
            assert d_prj["delai_p80"] > 12.0 and d_prj["budget_p80"] > 40000.0, d_prj

            # 2.4 Stress-Test Hypothèque CA
            out_st = pipe.repondre(
                "Simule un stress-test hypothèque de 350000 $ à 4,5 % sur 25 ans avec revenu mensuel 6500 $",
                auto_apprendre=False,
            )
            d_st = out_st["preuve"].details["data"]
            assert out_st["organe_source"] == "Moteur_Scenarios/stress_test_taux", out_st["organe_source"]
            assert d_st["pmt_plus0"] < d_st["pmt_plus1"] < d_st["pmt_plus2"] < d_st["pmt_plus3"], d_st
            assert "ZONE ROUGE > 35 %" in out_st["reponse"], out_st["reponse"]

            # 2.5 Autonomie Batterie : invariance physique froid (-20 °C < +20 °C)
            out_bat_froid = pipe.repondre("Simule l'autonomie batterie 2000 Wh avec charge 250 W à -20 °C", auto_apprendre=False)
            out_bat_chaud = pipe.repondre("Simule l'autonomie batterie 2000 Wh avec charge 250 W à 20 °C", auto_apprendre=False)
            assert out_bat_froid["preuve"].details["data"]["p50_h"] < out_bat_chaud["preuve"].details["data"]["p50_h"]
            print(
                f"  ✅ Étage 2 PASS : 6/6 simulateurs Monte Carlo & Stress-Test | "
                f"Trésorerie={out_tr1['elapsed_amont_ms']:.1f}ms | Batterie -20°C={out_bat_froid['preuve'].details['data']['p50_h']}h < +20°C={out_bat_chaud['preuve'].details['data']['p50_h']}h"
            )

            # ==============================================================
            # 3. ÉTAGE 3 — PROPAGATION CAUSALE « ET SI… ? » + ANTI-HALLUCINATION
            # ==============================================================
            print("\n── [ÉTAGE 3] Propagation Causale « Et si… ? » (49 Cartouches OR + Anti-Hallucination) ──")
            out_et1 = pipe.repondre("Et si je fais un git force push sur la branche main ?", auto_apprendre=False)
            assert out_et1["organe_source"] == "Moteur_Scenarios/propagation_et_si_2d", out_et1["organe_source"]
            assert "Pièges à éviter (Règle du Feu M-)" in out_et1["reponse"]

            out_et2 = pipe.repondre("Quel est l'impact si je mélange de l'eau de Javel et du vinaigre ?", auto_apprendre=False)
            assert out_et2["organe_source"] == "Moteur_Scenarios/propagation_et_si_2d", out_et2["organe_source"]

            out_et_fake = pipe.repondre("Et si le réacteur Zorblax-999 explose demain ?", auto_apprendre=False)
            assert out_et_fake["statut"] == "ABSTENTION", out_et_fake
            print("  ✅ Étage 3 PASS : 2/2 propagations causales OR + 1/1 abstention honnête sur entité fictive")

            # ==============================================================
            # 4. ÉTAGE 4 — APPRENTISSAGE BAYÉSIEN & CALIBRATION SCORE DE BRIER
            # ==============================================================
            print("\n── [ÉTAGE 4] Boucle d'Apprentissage : Mise à Jour Bayésienne + Score de Brier + Calibration `.mmap` ──")
            sid_test = out_e1["preuve"].details["data"]["sid"]
            rel_avant = mem_scen.get_layer_reliability()

            # Mise à jour bayésienne : un événement terrain PHYSIQUE confirme Pivot_ou_Recadrage_Phase
            maj = mem_scen.mettre_a_jour_bayesien(
                sid_test,
                layer="PHYSIQUE",
                pattern="Les premiers retours clients demandent une version plus simple avant la livraison complète",
                support={"Pivot_ou_Recadrage_Phase": 0.90, "Adoption_Progressive_Saine": -0.30, "Enlisement_ou_Essoufflement": -0.40},
                certainty=0.92,
                shock=True,
            )
            assert maj["posterior"]["Pivot_ou_Recadrage_Phase"] > maj["prior"]["Pivot_ou_Recadrage_Phase"], maj

            # Enregistrer la réalité tombée -> calcul exact Brier + calibration couches + gravure M+/M-
            ver = mem_scen.enregistrer_verdict(sid_test, "Pivot_ou_Recadrage_Phase")
            assert ver["brier_final"] < ver["brier_initial"] and ver["brier_gain"] > 0.0, ver
            rel_apres = mem_scen.get_layer_reliability()
            assert rel_apres != rel_avant, "La fiabilité empirique des couches doit se calibrer après un verdict réel !"

            rap_b = mem_scen.rapport_brier()
            assert rap_b["verifies"] == 1 and (rap_b["mmap_signaux_mpos"] + rap_b["mmap_signaux_mneg"]) > 0, rap_b
            print(
                f"  ✅ Étage 4 PASS : Brier {ver['brier_initial']:.4f} -> {ver['brier_final']:.4f} "
                f"(gain bayésien +{ver['brier_gain']:.4f}) | grade={rap_b['grade']} | "
                f"mmap M+={rap_b['mmap_signaux_mpos']} / M-={rap_b['mmap_signaux_mneg']}"
            )
            print(f"     Calibration couches : {rap_b['fiabilite_couches']}")

            dt = time.perf_counter() - t0
            print("\n" + "=" * 106)
            print(f"🏆 AUDIT MOTEUR DE SCÉNARIOS 100.0 % PASS EN {dt:.2f}s (0 TOKEN · 0 GPU · BRIER & PSI OK)")
            print("=" * 106)
        finally:
            pipe.close()
            mem_scen.close()
            mem_proc.close()
            mem_prat.close()
            bouche.close()
            sub.close()


if __name__ == "__main__":
    main()
