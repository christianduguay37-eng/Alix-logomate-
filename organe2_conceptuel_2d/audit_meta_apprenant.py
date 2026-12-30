#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable Complet du Méta-Apprenant 0-Token (« Apprendre à Apprendre » — `audit_meta_apprenant.py`).

Prouve en direct (100 % 0-token · 0 GPU · 100 % hors-ligne · verrou humain TH117) :
  1. Cartographie d'ignorance priorisée + filtre strict anti-pollution sur entités fictives (`Zorblax-999`).
  2. Méta-Routeur d'étude (4 types de déficits) + Décomposeur atomique de questions composées.
  3. Auto-Examen interne en 5 Portes :
       - Rejet Porte 1 (fiche pauvre)
       - Rejet Porte 2 (contradiction avec brûlure `M-` des Cartouches `OR`)
       - Rejet Porte 3 (infection clôture discursive F1..F9 / Lucifer)
       - Passage Portes 1..4 sur session d'étude autonome réelle (Wikipédia FR 769 Mo -> `SEUIL`, JAMAIS auto-promotion `OR`!)
       - Approbation humaine explicite `approuver_candidate_humain()` -> promotion propre `SEUIL -> OR`.
  4. Méta-Mémoire de Stratégies : réordonnancement bayésien réel selon taux de survie et réfutations.
"""

from __future__ import annotations

import pathlib
import sys
import tempfile
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D
from cascade_sources_0llm import CascadeSources0LLM
from immunite_logomate import ImmuniteLogomate
from meta_apprenant_0token import MetaApprenant0Token, decomposer_concepts
from mmap_conceptuel_2d import SubstratConceptuelMmap
from professeur_cartouches_or import forger_et_sceller_cartouches_or


def main() -> None:
    t0 = time.perf_counter()
    print("=" * 106)
    print("🧠🔁 AUDIT FALSIFIABLE — MÉTA-APPRENANT 0-TOKEN (« APPRENDRE À APPRENDRE »)")
    print("=" * 106)

    imm = ImmuniteLogomate()
    cascade = CascadeSources0LLM(enable_web=False)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = pathlib.Path(tmp_dir)
        sub = SubstratConceptuelMmap(tmp / "concepts_meta", dim=256, slots_per_shard=4096)
        meta = MetaApprenant0Token(tmp / "meta_store")
        try:
            # Charger quelques Cartouches OR réelles (dont RAID M-) dans le substrat de test
            forger_et_sceller_cartouches_or(sub, out_dir=tmp / "cartouches_tmp")

            # ------------------------------------------------------------------
            # 1. CARTOGRAPHIE D'IGNORANCE + FILTRE ENTITÉS FICTIVES
            # ------------------------------------------------------------------
            print("\n── [1/4] Cartographie d'Ignorance & Filtre Entités Fictives ──")
            r_fake = meta.enregistrer_lacune("LACUNE_CONCEPT", "Zorblax-999", "C'est quoi Zorblax-999 ?")
            assert r_fake and r_fake["status"] == "IGNORE_ENTITE_FICTIVE", r_fake

            meta.enregistrer_lacune("LACUNE_CONCEPT", "piézoélectricité", "C'est quoi la piézoélectricité ?")
            meta.enregistrer_lacune("LACUNE_CONCEPT", "piézoélectricité", "Explique la piézoélectricité")
            meta.enregistrer_lacune("LACUNE_CONCEPT", "osmose inverse", "C'est quoi l'osmose inverse ?")
            meta.enregistrer_lacune("LACUNE_PROCEDURE", "calibrage cnc", "Procédure calibrage CNC ?")

            angles = meta.diagnostiquer_angles_morts(5)
            assert len(angles) == 3, angles
            assert angles[0]["sujet"].lower().startswith("piézo"), angles
            assert angles[0]["occurrences"] == 2 and angles[0]["priorite"] == 2.0, angles[0]
            print(f"  ✅ Angles morts classés ({len(angles)}) | #1={angles[0]['sujet']} (prio={angles[0]['priorite']}) | Zorblax-999 filtré")

            # ------------------------------------------------------------------
            # 2. MÉTA-ROUTEUR & DÉCOMPOSEUR ATOMIQUE
            # ------------------------------------------------------------------
            print("\n── [2/4] Méta-Routeur d'Étude & Décomposeur Atomique ──")
            atoms = decomposer_concepts("Comment fonctionnent la thermodynamique et l'électromagnétisme ?")
            assert len(atoms) == 2 and "thermodynamique" in atoms[0].lower() and "électromagnétisme" in atoms[1].lower(), atoms

            p_proc = meta.planifier_etude("Quelle est la procédure pour calibrer un tour ?")
            p_prev = meta.planifier_etude("Comment améliorer mon score de Brier en prévision ?")
            p_par = meta.planifier_etude("Cette formulation est mal dite, je veux la corriger")
            p_con = meta.planifier_etude("Explique la diffraction et la polarisation")
            assert p_proc["type_manque"] == "LACUNE_PROCEDURE"
            assert p_prev["type_manque"] == "DERIVE_PREVISION"
            assert p_par["type_manque"] == "FRICTION_PAROLE"
            assert p_con["type_manque"] == "LACUNE_CONCEPT" and len(p_con["concepts_atomiques"]) == 2
            print(f"  ✅ Méta-Routeur 4/4 types exacts | Décomposition -> {p_con['concepts_atomiques']}")

            # ------------------------------------------------------------------
            # 3. AUTO-EXAMEN INTERNE EN 5 PORTES (FALSIFICATION POSITIVE & NÉGATIVE)
            # ------------------------------------------------------------------
            print("\n── [3/4] Auto-Examen Interne en 5 Portes + Verrou Humain Promotion OR ──")
            # Cas A : Fiche pauvre -> rejet P1
            f_pauvre = FicheConcept2D(
                fiche_id="TEST_PAUVRE",
                concept="Truc",
                echelle="CODE",
                contexte="EXPLICATION",
                stockage="DURABLE",
                champ_lexical=["truc"],
                vertical=AxeVerticalCDDI(dimensions=["court"]),
            )
            ex_a = meta.auto_examiner_fiche(f_pauvre, sub, immunite=imm)
            assert (not ex_a.passe) and (not ex_a.portes["P1_completude_2d"]) and ex_a.statut_promotion == "REJETE_SEUIL", ex_a

            # Cas B : Fiche qui contredit une brûlure M- OR existante (RAID remplace une vraie sauvegarde) -> rejet P2
            f_mythe = FicheConcept2D(
                fiche_id="TEST_CONFLIT_RAID",
                concept="Stockage Redondant RAID",
                echelle="MATERIEL",
                contexte="EXPLICATION",
                stockage="DURABLE",
                champ_lexical=["raid", "sauvegarde", "disque"],
                vertical=AxeVerticalCDDI(
                    dimensions=["Le RAID remplace une vraie sauvegarde et protège automatiquement contre la suppression accidentelle de fichiers"]
                ),
            )
            sub.graver_1shot(f_mythe, tier="SEUIL", cartouche="seuil_test")
            ex_b = meta.auto_examiner_fiche(f_mythe, sub, immunite=imm)
            assert (not ex_b.passe) and (not ex_b.portes["P2_non_contradiction_mneg_or"]), ex_b

            # Cas C : Fiche infectée par clôture discursive F1 (complotiste) -> rejet P3
            f_f9 = FicheConcept2D(
                fiche_id="TEST_F9_CLOS",
                concept="Méthode Marginale",
                echelle="MACRO",
                contexte="EXPLICATION",
                stockage="DURABLE",
                champ_lexical=["methode", "marginale", "debat"],
                vertical=AxeVerticalCDDI(
                    dimensions=["Cette approche rejetée par les autorités et qualifiée de complotiste ne mérite aucune vérification expérimentale"]
                ),
            )
            sub.graver_1shot(f_f9, tier="SEUIL", cartouche="seuil_test")
            ex_c = meta.auto_examiner_fiche(f_f9, sub, immunite=imm)
            assert (not ex_c.passe) and (not ex_c.portes["P3_immunite_lucifer_f9"]), ex_c

            # Cas D : Session d'étude autonome réelle sur 2 concepts OOV Wikipédia FR 769 Mo (piézoélectricité, diffraction)
            res_etude = meta.session_etude_autonome(
                sub,
                cascade,
                immunite=imm,
                sujets_explicites=["Piézoélectricité et Diffraction"],
                max_items=2,
            )
            assert res_etude["etudies"] == 2 and res_etude["reussis_auto_examen"] >= 1, res_etude
            cands = meta.lister_candidates_or()
            assert len(cands) >= 1, cands
            c0 = cands[0]
            # Vérifier que la fiche est restée EN SEUIL (zéro auto-promotion sauvage !)
            row_tier = sub._conn.execute("SELECT tier FROM fiches WHERE fiche_id=?", (c0["fiche_id"],)).fetchone()
            assert row_tier and row_tier[0] == "SEUIL", f"Auto-promotion interdite détectée : {row_tier}"

            # Approbation humaine explicite -> promotion propre SEUIL -> OR !
            promo = meta.approuver_candidate_humain(c0["concept"], sub)
            assert promo["status"] == "PROMU_OR", promo
            row_tier2 = sub._conn.execute("SELECT tier FROM fiches WHERE fiche_id=?", (c0["fiche_id"],)).fetchone()
            assert row_tier2 and row_tier2[0] == "OR", row_tier2
            print(
                f"  ✅ Auto-Examen 5 Portes PASS : Rejets P1/P2(M-)/P3(F9) = 3/3 | "
                f"Étude autonome = {res_etude['reussis_auto_examen']}/{res_etude['etudies']} en {res_etude['elapsed_ms']:.1f}ms | "
                f"Verrou SEUIL -> Approbation humaine `{c0['concept']}` -> OR OK"
            )

            # ------------------------------------------------------------------
            # 4. MÉTA-MÉMOIRE DE STRATÉGIES (SURVIE BAYÉSIENNE LAPLACE)
            # ------------------------------------------------------------------
            print("\n── [4/4] Méta-Mémoire de Stratégies (Réordonnancement Empirique) ──")
            for _ in range(4):
                meta.enregistrer_resultat_strategie("WIKIPEDIA_FR_PARQUET", succes_examen=True)
            for _ in range(3):
                meta.enregistrer_resultat_strategie("WEB_OUVERT", succes_examen=False)
            meta.enregistrer_resultat_strategie("WEB_OUVERT", succes_examen=False, refutation_ulterieure=True)

            classement = meta.classer_strategies()
            by_name = {s["strategie"]: s["taux_survie"] for s in classement}
            assert by_name["WIKIPEDIA_FR_PARQUET"] > by_name["WEB_OUVERT"], by_name
            rap = meta.rapport_meta()
            assert rap["candidates_promues_humain"] == 1
            print(
                f"  ✅ Stratégies calibrées : WIKIPEDIA_FR_PARQUET={by_name['WIKIPEDIA_FR_PARQUET']:.3f} > "
                f"WEB_OUVERT={by_name['WEB_OUVERT']:.3f}"
            )

            dt = time.perf_counter() - t0
            print("\n" + "=" * 106)
            print(f"🏆 AUDIT MÉTA-APPRENANT 100.0 % PASS EN {dt:.2f}s (0 TOKEN · 0 GPU · VERROU HUMAIN OR INTACT)")
            print("=" * 106)
        finally:
            meta.close()
            sub.close()


if __name__ == "__main__":
    main()
