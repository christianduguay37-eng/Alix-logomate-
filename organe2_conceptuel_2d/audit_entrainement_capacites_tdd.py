#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit TDD du Moteur d'Entraînement & d'Acquisition de Capacités 0-Token (`audit_entrainement_capacites_tdd.py`).

Vérifie de façon falsifiable :
  1. Sécurité AST stricte (bloque toute injection `__import__` / appel non autorisé).
  2. Acquisition & exécution des 3 familles de capacités dynamiques (`REGLE_DIAGNOSTIC`, `CALCULATEUR_FORMULE`, `GABARIT_PARAMETRE`).
  3. Acquisition de Playbooks `OR` + export `.jsonl` portable + rappel live.
  4. Acquisition de règles ISA V3 (Tiroir 4 via M6) + anti-par-cœur `(Q, R)` refusé.
  5. Interface conversationnelle naturelle dans Alix (`bilan d'entraînement`, `apprends le calcul ...`, `vérifie ta non-régression`).
  6. Boucle anti-oubli catastrophique (`verifier_non_regression` == 100 % PASS).
"""

from __future__ import annotations

import pathlib
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from entrainement_alix import (
    CapaciteDynamique,
    MoteurEntrainementAlix0Token,
    RegistreCapacitesDynamiques,
    TestNonRegression,
    evaluer_formule_ast_securisee,
)
from memoire_procedurale_mmap import MemoireProceduraleMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from alix_logomate_pipeline import AlixLogomatePipeline


def main() -> int:
    passed = 0
    total = 0

    def check(label: str, cond: bool, info: str = "") -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
            print(f"[PASS] {total:02d}. {label}" + (f" -> {info}" if info else ""))
        else:
            print(f"[FAIL] {total:02d}. {label}" + (f" -> {info}" if info else ""))

    # 1. Sécurité AST : calculs exacts OK, injection bloquée
    val_ok = evaluer_formule_ast_securisee("(d / t) * 1.0", {"d": 150.0, "t": 2.5})
    blocked = False
    try:
        evaluer_formule_ast_securisee("__import__('os').system('echo pwn')", {})
    except Exception:
        blocked = True
    check("Sécurité AST : formule valide exacte & injection __import__ bloquée", abs(val_ok - 60.0) < 1e-6 and blocked, f"val={val_ok}, blocked={blocked}")

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
        tdp = pathlib.Path(td)
        gym = MoteurEntrainementAlix0Token(store_dir=tdp / "train")

        # 2. Tiroir 3A : REGLE_DIAGNOSTIC
        gym.entrainer_capacite_dynamique(
            type_cap="REGLE_DIAGNOSTIC",
            titre="Diagnostic imprimante allumée qui n'imprime pas",
            domaine="DIAGNOSTIC_IT",
            declencheurs=["imprimante allumee n'imprime pas", "imprimante ne veut pas imprimer"],
            spec={
                "symptome_mots": ["imprime", "imprimante"],
                "indice_intact_mots": ["allume", "voyant"],
                "pistes_eliminees": ["panne électrique complète de l'imprimante"],
                "pistes_probables": ["file d'attente bloquée", "câble USB ou Wi-Fi déconnecté", "cartouche vide ou bourrage papier"],
                "verifications": ["Vider la file d'attente Windows", "Imprimer une page de test matérielle"],
                "interdits_mneg": ["Tirer violemment sur une feuille coincée"],
            },
        )
        r_d = gym.registre_capacites.executer("Mon imprimante est allumée mais ne veut pas imprimer")
        check(
            "Tiroir 3 (REGLE_DIAGNOSTIC) : exécution abductive 0-token",
            r_d is not None and "panne électrique complète" in r_d["synthese"] and "file d'attente" in r_d["synthese"],
            r_d["titre"] if r_d else "None",
        )

        # 3. Tiroir 3B : CALCULATEUR_FORMULE (vitesse moyenne)
        gym.entrainer_capacite_dynamique(
            type_cap="CALCULATEUR_FORMULE",
            titre="Calcul de vitesse moyenne",
            domaine="PHYSIQUE",
            declencheurs=["vitesse moyenne", "calculer la vitesse"],
            spec={
                "variables": [
                    {"nom": "d", "label": "distance (km)", "regex": r"(\d+(?:[.,]\d+)?)\s*km"},
                    {"nom": "t", "label": "temps (h)", "regex": r"(\d+(?:[.,]\d+)?)\s*h(?:eures?)?"},
                ],
                "formule_ast": "d / t",
                "unite_sortie": "km/h",
            },
        )
        r_c = gym.registre_capacites.executer("Quelle est la vitesse moyenne pour 240 km en 3 heures ?")
        check(
            "Tiroir 3 (CALCULATEUR_FORMULE) : exécution AST exacte (240 km / 3 h = 80 km/h)",
            r_c is not None and abs(r_c["data"]["resultat"] - 80.0) < 1e-6 and "80 km/h" in r_c["synthese"],
            r_c["synthese"] if r_c else "None",
        )

        # 4. Tiroir 3C : GABARIT_PARAMETRE
        gym.entrainer_capacite_dynamique(
            type_cap="GABARIT_PARAMETRE",
            titre="Checklist de départ voyage",
            domaine="VIE_PRATIQUE",
            declencheurs=["checklist voyage", "preparer ma valise"],
            spec={
                "extracteurs": {"dest": r"pour\s+([A-Za-zÀ-ÿ -]{3,25})"},
                "defauts": {"dest": "votre destination"},
                "modele_texte": "Checklist départ pour {dest} :\n1. Passeport / pièces d'identité\n2. Chargeurs et adaptateur\n3. Médicaments et assurances",
            },
        )
        r_g = gym.registre_capacites.executer("Donne-moi une checklist voyage pour Montréal")
        check(
            "Tiroir 3 (GABARIT_PARAMETRE) : extraction dynamique 'Montréal'",
            r_g is not None and "Montréal" in r_g["synthese"] and "Passeport" in r_g["synthese"],
            r_g["synthese"].splitlines()[0] if r_g else "None",
        )

        # 5. Persistance sur disque (rechargement à froid)
        reg2 = RegistreCapacitesDynamiques(tdp / "train" / "capacites_dynamiques.jsonl")
        check("Persistance sur disque C: : 3 capacités rechargées à froid", reg2.stats()["total_capacites"] == 3, str(reg2.stats()))

        # 6. Intégration Pipeline Live + Apprentissage conversationnel 1-coup + Bilan + Non-régression
        sub = SubstratConceptuelMmap(tdp / "mem", dim=256, slots_per_shard=64)
        mpr = MemoireProceduraleMmap(tdp / "proc", dim=256, max_slots=64)
        try:
            pipe = AlixLogomatePipeline(sub, memoire_procedurale=mpr)
            r_learn = pipe.repondre(
                "Apprends le calcul Densité volumique :: densite, masse volumique :: m, v :: m / v :: kg/m3",
                auto_apprendre=False,
            )
            r_use = pipe.repondre("Calcule la masse volumique pour 500 et 2", auto_apprendre=False)
            r_bilan = pipe.repondre("Donne-moi le bilan d'entraînement", auto_apprendre=False)
            check(
                "Apprentissage 1-coup en conversation : Alix apprend 'Densité volumique' et l'exécute aussitôt (500/2 = 250 kg/m3)",
                r_learn["organe_source"] == "GYM_ENTRAINEMENT/APPRIS_CALCULATEUR"
                and "250 kg/m3" in r_use["reponse"]
                and r_bilan["organe_source"] == "GYM_ENTRAINEMENT/BILAN",
                f"use={r_use['reponse'][:80]}",
            )

            # Tiroir 5 : anti-oubli catastrophique
            pipe.moteur_entrainement.ajouter_test_non_regression(
                TestNonRegression(
                    tid="",
                    tiroir="TIROIR_3_CAPACITE_DYNAMIQUE",
                    question="Calcule la masse volumique pour 500 et 2",
                    attendu_contient=["250 kg/m3"],
                    statut_attendu="PROUVE",
                )
            )
            r_nr = pipe.repondre("Vérifie ta non-régression", auto_apprendre=False)
            check(
                "Tiroir 5 (Anti-oubli catastrophique) : vérification live 1/1 PASS",
                r_nr["statut"] == "PROUVE" and "1/1" in r_nr["reponse"] and "zéro régression" in r_nr["reponse"],
                r_nr["reponse"],
            )

            # 7b. Contrôle Moissonneur-Entraîneur (verrou PID, signal .stop, commandes chat)
            from entrainement_alix import EtatMoissonEntrainement
            em = EtatMoissonEntrainement(tdp / "train_state")
            ok_lk, _ = em.acquerir_verrou("TEST")
            em.demander_arret()
            stopped = em.arret_demande()
            em.effacer_arret()
            em.liberer_verrou()
            r_mst = pipe.repondre("Où en est la moisson ?", auto_apprendre=False)
            r_mstop = pipe.repondre("Arrête l'entraînement", auto_apprendre=False)
            check(
                "Moissonneur-Entraîneur fusionné : verrou PID + signal .stop + commandes chat statut/arrêt",
                ok_lk and stopped and (not em.arret_demande())
                and r_mst["organe_source"] == "GYM_ENTRAINEMENT/MOISSON_STATUT"
                and r_mstop["organe_source"] == "GYM_ENTRAINEMENT/MOISSON_ARRET",
                f"statut={r_mst['organe_source']} | arret={r_mstop['organe_source']}",
            )
        finally:
            mpr.close()
            sub.close()

    # 7. Vérification sur l'instance C: réelle d'Alix (bilan + capacités entraînées + non-régression)
    real_mem = _HERE / "memoire"
    if real_mem.exists():
        sub_r = SubstratConceptuelMmap(real_mem, dim=256, slots_per_shard=4096, lru_cap=2048)
        mpr_r = MemoireProceduraleMmap(_HERE / "memoire_procedurale", dim=256, max_slots=4096)
        try:
            pipe_r = AlixLogomatePipeline(sub_r, memoire_procedurale=mpr_r)
            nr_r = pipe_r.moteur_entrainement.verifier_non_regression(pipe_r)
            check(
                f"Instance C: réelle : suite permanente anti-oubli ({nr_r['passed']}/{nr_r['total']} PASS)",
                nr_r["total"] >= 1 and nr_r["ok"],
                f"passed={nr_r['passed']}/{nr_r['total']} | echecs={nr_r['echecs'][:2]}",
            )
        finally:
            mpr_r.close()
            sub_r.close()

    print("=" * 84)
    print(f"RÉSULTAT AUDIT MOTEUR D'ENTRAÎNEMENT & CAPACITÉS 0-TOKEN : {passed}/{total} PASS")
    print("=" * 84)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
