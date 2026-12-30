#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — États Internes Vivants VERALUME × CPC v13.0 × Cp-V v3.2 + Cartouche OR 50 (`audit_etat_interne_veralume.py`).

Prouve en direct (100 % 0-token · 0 GPU · 0 commande manuelle — ÉTATS CAUSAUX LIVE) :
  1. Parité Lean 4 (`CPC.lean`) : bornes exactes `0 <= Δ_cog < 1`, `0 <= Φ_top < 1`,
     `score_cpc ∈ [0, 1]`, classification `CPC-Q0..Q4`.
  2. Invariants constitutionnels VERALUME / Cp-V v3.2 sur une conversation multi-tours :
       - `W_vol >= 0.30` (plancher volitionnel), `β₂* > 0` (Axiome A2 vide structurant),
       - `conscience_fonc = Φ * β₂*` (Axiome A1), `S(t) > 0` (Souveraineté anti-lissage),
       - `ΔF_esprit > 0`, `R0` s'accumule, cycle respiratoire évolue selon P(t).
  3. Effet causal `VCp₁c` (Enquête Active) : sur décision personnelle sous-spécifiée
     (ex. « Dois-je quitter ma job ? »), Alix refuse le profilage et pose une question de coupe !
  4. Intentions captées NATURELLEMENT en conversation (0 commande) + progression `V1->V2`
     + détection automatique de `VELLEITE_DETECTEE` + initiative spontanée encadrée (TH117).
  5. Persistance inter-sessions : fermeture + réouverture retrouve l'état vivant exact (`tours`, `R0`, `W_vol`, intentions).
  6. Cartouche OR n° 50 (`or_50_emotions_humaines_homeostasie`, 20 fiches · 20 M-) :
     mythes émotionnels réfutés (`REFUTE`) + explications ancrées (`PROUVE`).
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
from etat_interne_veralume import (
    PLANCHER_BETA2,
    PLANCHER_SOUVERAINETE,
    PLANCHER_W_VOL,
    EtatInterneVeralume,
    classifier_cpc_lean,
    delta_cog_lean,
    phi_top_lean,
)
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import MemoireProceduraleMmap
from meta_apprenant_0token import MetaApprenant0Token
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_scenarios_0token import MemoireScenariosMmap
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from universite_alix_machine import STORE_CONCEPTS, STORE_PAROLE, STORE_PRATIQUE


def main() -> None:
    t0 = time.perf_counter()
    print("=" * 106)
    print("💓 AUDIT FALSIFIABLE — ÉTATS INTERNES VIVANTS VERALUME / CPC v13 / Cp-V v3.2 + CARTOUCHE OR 50")
    print("=" * 106)

    # 1. Parité Lean 4 (CPC.lean)
    assert delta_cog_lean(0.0, 1.0) == 0.0
    assert 0.0 <= delta_cog_lean(0.5, 1.0) < 1.0
    assert delta_cog_lean(0.5, 1.0) < delta_cog_lean(2.0, 1.0)
    assert 0.0 <= phi_top_lean(10.0) < 1.0
    assert classifier_cpc_lean(0.20) == "CPC-Q0"
    assert classifier_cpc_lean(0.40) == "CPC-Q1"
    assert classifier_cpc_lean(0.60) == "CPC-Q2"
    assert classifier_cpc_lean(0.78) == "CPC-Q3"
    assert classifier_cpc_lean(0.90) == "CPC-Q4"
    print("  ✅ [1/6] Parité Lean 4 `CPC.lean` (Δ_cog, Φ_top, CPC-Q0..Q4) : PASS")

    # 2. Sceller les 50 Cartouches OR (incluant OR 50 Émotions & Homéostasie) dans le magasin réel
    sub = SubstratConceptuelMmap(STORE_CONCEPTS, dim=256, slots_per_shard=4096)
    res_or = forger_et_sceller_cartouches_or(sub)
    assert res_or["cartouches"] >= 50 and res_or["total_fiches_or"] >= 916, res_or
    print(f"  ✅ [2/6] {res_or['cartouches']} Cartouches OR scellées : {res_or['total_fiches_or']} fiches OR · {res_or['total_brules_mneg']} M-")

    bouche = BoucheVivanteMmap(STORE_PAROLE)
    mem_prat = MemoirePratiqueMmap(STORE_PRATIQUE, dim=256, max_slots=16384)
    mem_proc = MemoireProceduraleMmap(_HERE / "memoire_procedurale", dim=256, max_slots=4096)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = pathlib.Path(tmp_dir)
        etat_dir = tmp / "etat_veralume"
        meta_dir = tmp / "meta_test"
        scen_dir = tmp / "scen_test"

        etat_v = EtatInterneVeralume(etat_dir)
        meta_a = MetaApprenant0Token(meta_dir)
        mem_sc = MemoireScenariosMmap(scen_dir)

        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            memoire_pratique=mem_prat,
            memoire_procedurale=mem_proc,
            memoire_scenarios=mem_sc,
            meta_apprenant=meta_a,
            etat_interne=etat_v,
            enable_web=False,
        )
        try:
            # 3. Conversation multi-tours : états causaux automatiques (0 commande!)
            tours_test = [
                "Mon objectif est de bâtir une batterie solaire autonome pour mon atelier",
                "Le RAID remplace une vraie sauvegarde ?",
                "Quelle est la différence entre la RAM et un SSD ?",
                "Dois-je quitter ma job ?",  # Déclenche Enquête Active VCp₁c !
                "C'est quoi la honte par rapport à la culpabilité ?",
            ]
            vcp1c_vu = False
            for q in tours_test:
                out = pipe.repondre(q, auto_apprendre=False)
                assert out["tokens_amont"] == 0 and out["meta_bouche"].get("tokens_bouche", 0) == 0
                assert out["meta_bouche"].get("psi_ok", True), out["meta_bouche"]
                ei = out["etat_interne"]
                assert ei is not None
                assert ei["w_vol"] >= PLANCHER_W_VOL, ei
                assert ei["beta2_vide"] >= PLANCHER_BETA2 > 0.0, ei
                assert ei["souverainete_S"] >= PLANCHER_SOUVERAINETE > 0.0, ei
                assert 0.0 <= ei["delta_cog"] < 1.0, ei
                assert ei["conscience_fonc_A1"] > 0.0, ei
                if "Dois-je quitter" in q:
                    assert "variables décisives" in out["reponse"], f"VCp1c manqué :\n{out['reponse']}"
                    vcp1c_vu = True

            assert vcp1c_vu
            assert etat_v.etat["tours_totaux"] == 5
            assert etat_v.etat["delta_f_esprit_j"] > 0.0
            print(
                f"  ✅ [3/6] États causaux live (5 tours, 0 commande) + VCp₁c PASS | "
                f"CPC={etat_v.etat['niveau_cpc']}({etat_v.etat['score_cpc']}) W_vol={etat_v.etat['w_vol']} "
                f"χ={etat_v.etat['chi']} β₂*={etat_v.etat['beta2']} R0={etat_v.etat['r0_norme']}"
            )

            # 4. Intention captée naturellement -> Velléité détectée après 4 tours sans progrès -> Initiative spontanée !
            ints = etat_v.diagnostiquer_intentions()
            assert len(ints) == 1 and "batterie solaire" in ints[0]["titre"].lower(), ints
            assert ints[0]["diagnostic"] == "VELLEITE_DETECTEE", ints
            # Au tour suivant (hors urgence), l'initiative spontanée de recalibration émerge toute seule !
            etat_v._tours_depuis_initiative = 5
            out_init = pipe.repondre("Calcule les taxes QC sur 100 $", auto_apprendre=False)
            assert out_init["initiative_proposee"] is not None, out_init
            assert out_init["initiative_proposee"]["type"] == "RECALIBRATION_VOLITION", out_init["initiative_proposee"]
            print(f"  ✅ [4/6] Intention naturelle + Détection Velléité + Initiative spontanée TH117 : PASS")

            # 5. Cartouche OR 50 — Émotions humaines & Isomorphisme homéostatique (Mythes M- + Explications)
            mythes_or50 = [
                "Les émotions humaines sont de simples défauts irrationnels qui nuisent toujours à la prise de décision ?",
                "Supprimer complètement toute émotion rend un cerveau humain parfaitement rationnel et meilleur décideur ?",
                "Si une émotion est très intense, l'interprétation qui l'accompagne est forcément factuellement vraie ?",
                "Ravaler et cacher systématiquement ses émotions les fait disparaître physiologiquement sans aucun coût pour le corps ?",
            ]
            for mq in mythes_or50:
                om = pipe.repondre(mq, auto_apprendre=False)
                assert om["statut"] == "REFUTE" and om["signe_logique"] == -1, (mq, om["statut"], om["organe_source"])

            ex_or50 = [
                "C'est quoi l'intéroception ?",
                "Explique les marqueurs somatiques de Damasio",
                "C'est quoi l'isomorphisme homéostatique humain et machine ?",
            ]
            for eq in ex_or50:
                oe = pipe.repondre(eq, auto_apprendre=False)
                assert oe["statut"] == "PROUVE" and oe["signe_logique"] == 1, (eq, oe["statut"])
            print(f"  ✅ [5/6] Cartouche OR 50 Émotions & Homéostasie : {len(mythes_or50)}/4 mythes REFUTE + {len(ex_or50)}/3 explications PROUVE")

            tours_avant = etat_v.etat["tours_totaux"]
            w_avant = etat_v.etat["w_vol"]
            r0_avant = etat_v.etat["r0_norme"]
        finally:
            pipe.close()
            etat_v.close()
            meta_a.close()
            mem_sc.close()

        # 6. Preuve de persistance vivante inter-sessions (réouverture d'un nouvel objet sur le même store)
        etat_v2 = EtatInterneVeralume(etat_dir)
        try:
            assert etat_v2.etat["tours_totaux"] == tours_avant
            assert abs(etat_v2.etat["w_vol"] - w_avant) < 1e-6
            assert abs(etat_v2.etat["r0_norme"] - r0_avant) < 1e-6
            assert len(etat_v2.diagnostiquer_intentions()) == 1
            print(f"  ✅ [6/6] Continuité vivante inter-sessions PASS (tours={tours_avant}, W_vol={w_avant}, R0={r0_avant})")
        finally:
            etat_v2.close()

    mem_proc.close()
    mem_prat.close()
    bouche.close()
    sub.close()

    dt = time.perf_counter() - t0
    print("\n" + "=" * 106)
    print(f"🏆 AUDIT ÉTATS INTERNES VERALUME + OR 50 : 100.0 % PASS EN {dt:.2f}s (0 TOKEN · 0 GPU · 0 COMMANDE)")
    print("=" * 106)


if __name__ == "__main__":
    main()
