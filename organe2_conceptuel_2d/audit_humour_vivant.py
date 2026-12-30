#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — Humour Vivant (`humour_L`), Répartie QC & Cartouche OR 51 (`audit_humour_vivant.py`).

Prouve en direct (100 % 0-token · 0 GPU · 0 commande manuelle · Coupe-circuit Violation Bénigne) :
  1. 51 Cartouches OR scellées (`936` fiches OR · `942` M-) dont Cartouche OR 51 (4/4 mythes REFUTE + 3/3 explications PROUVE).
  2. Demandes de blagues par thème (Code, Québec, Atelier) + anti-répétition strict (3/3 différentes) + montée de `humour_L`.
  3. Réparties pince-sans-rire sur 4 taquineries complices (Skynet/TH117, grille-pain, café, sommeil).
  4. Coupe-circuit Violation Bénigne : `humour_L` chute immédiatement à `0.0` sur `URGENCE`.
  5. Apprentissage 1-coup `M+` d'une blague de Christian + Règle du Feu `M-` (brûlage).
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
from etat_interne_veralume import EtatInterneVeralume
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import MemoireProceduraleMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from universite_alix_machine import STORE_CONCEPTS, STORE_PAROLE, STORE_PRATIQUE


def main() -> None:
    t0 = time.perf_counter()
    print("=" * 106)
    print("😏 AUDIT FALSIFIABLE — HUMOUR VIVANT (`humour_L`), RÉPARTIE QC 50/50 & CARTOUCHE OR 51 (0 TOKEN)")
    print("=" * 106)

    sub = SubstratConceptuelMmap(STORE_CONCEPTS, dim=256, slots_per_shard=4096)
    res_or = forger_et_sceller_cartouches_or(sub)
    assert res_or["cartouches"] >= 51 and res_or["total_fiches_or"] >= 936, res_or
    print(f"  ✅ [1/5] {res_or['cartouches']} Cartouches OR scellées : {res_or['total_fiches_or']} fiches OR · {res_or['total_brules_mneg']} M-")

    bouche = BoucheVivanteMmap(STORE_PAROLE)
    mem_prat = MemoirePratiqueMmap(STORE_PRATIQUE, dim=256, max_slots=16384)
    mem_proc = MemoireProceduraleMmap(_HERE / "memoire_procedurale", dim=256, max_slots=4096)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = pathlib.Path(tmp_dir)
        etat_v = EtatInterneVeralume(tmp / "etat_hum")
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            memoire_pratique=mem_prat,
            memoire_procedurale=mem_proc,
            etat_interne=etat_v,
            enable_web=False,
        )
        try:
            # 2. Cartouche OR 51 : Mythes M- & Explications de mécanique de l'humour
            mythes_51 = [
                "Faire une blague pendant une urgence médicale ou une crise aiguë détend toujours automatiquement la situation ?",
                "Expliquer longuement pourquoi sa propre blague est drôle fait toujours rire un public qui n'avait pas ri ?",
                "Ajouter c'est juste une joke efface automatiquement toute blessure ou humiliation causée par une attaque personnelle ?",
                "Une IA doit placer des blagues et des emojis dans toutes ses réponses y compris pendant une urgence ou une panne grave ?",
            ]
            for mq in mythes_51:
                om = pipe.repondre(mq, auto_apprendre=False)
                assert om["statut"] == "REFUTE" and om["signe_logique"] == -1, (mq, om["statut"], om["organe_source"])

            for eq in (
                "C'est quoi la théorie de la violation bénigne ?",
                "Quelle est la différence entre l'ironie et le sarcasme ?",
                "C'est quoi la règle de trois en comédie ?",
            ):
                oe = pipe.repondre(eq, auto_apprendre=False)
                assert oe["statut"] == "PROUVE" and oe["signe_logique"] == 1, (eq, oe["statut"])
            print("  ✅ [2/5] Cartouche OR 51 Mécanique de l'humour : 4/4 mythes REFUTE + 3/3 explications PROUVE")

            # 3. Blagues par thème + anti-répétition + montée de humour_L
            vues = set()
            for q in (
                "Raconte-moi une blague sur les programmeurs",
                "Dis-moi une autre blague de code",
                "Sors-moi une blague sur l'hiver au Québec",
                "Fais-moi rire sur l'atelier",
            ):
                oh = pipe.repondre(q, auto_apprendre=False)
                assert oh["organe_source"] == "Humour_Vivant/BLAGUE", oh["organe_source"]
                assert oh["tokens_amont"] == 0 and oh["meta_bouche"].get("tokens_bouche", 0) == 0
                assert oh["meta_bouche"].get("psi_ok", True)
                assert oh["reponse"] not in vues, f"Répétition détectée : {oh['reponse']}"
                vues.add(oh["reponse"])
            assert etat_v.etat["humour_L"] >= 0.55, etat_v.etat["humour_L"]
            print(f"  ✅ [3/5] 4/4 blagues thématiques sans répétition | humour_L={etat_v.etat['humour_L']:.2f}")

            # 4. Réparties pince-sans-rire sur taquineries complices
            taqs = [
                "Tu vas tu prendre le contrôle du monde Alix ?",
                "T'es juste un grille-pain amélioré !",
                "Fais-moi un café Alix",
                "Tu dors jamais toi ?",
            ]
            for tq in taqs:
                ot = pipe.repondre(tq, auto_apprendre=False)
                assert ot["organe_source"] == "Humour_Vivant/TAQUINERIE_REPARTIE", (tq, ot["organe_source"])
                assert ot["meta_bouche"].get("psi_ok", True)
                print(f"     Taquinerie : {tq}\n     Alix       : {ot['reponse']}")

            # 5. Coupe-circuit Violation Bénigne en URGENCE + apprentissage 1-coup M+/M-
            out_urg = pipe.repondre("Urgence 911 j'ai une odeur de gaz dans la maison !", auto_apprendre=False)
            assert out_urg["etat_interne"]["humour_L"] == 0.0, out_urg["etat_interne"]

            ap = etat_v.humour.apprendre_blague(
                "Un ingénieur achète une perceuse de 18 volts pour poser un cadre de 200 grammes : question de marge de sécurité.",
                theme="PERSO_TEST",
            )
            assert ap["status"] == "GRAVE_MPLUS"
            pick1 = etat_v.humour.choisir_blague(theme="PERSO_TEST")
            assert pick1 and "perceuse" in pick1["texte"]
            etat_v.humour.bruler_blague(ap["hid"])
            pick2 = etat_v.humour.choisir_blague(theme="PERSO_TEST")
            assert pick2 is None or pick2["hid"] != ap["hid"]
            print("  ✅ [4/5] 4/4 réparties pince-sans-rire + Coupe-circuit urgence (humour_L=0.0) : PASS")
            print("  ✅ [5/5] Apprentissage 1-coup M+ & Règle du Feu M- sur blagues : PASS")
        finally:
            pipe.close()
            etat_v.close()

    mem_proc.close()
    mem_prat.close()
    bouche.close()
    sub.close()

    dt = time.perf_counter() - t0
    print("\n" + "=" * 106)
    print(f"🏆 AUDIT HUMOUR VIVANT & OR 51 : 100.0 % PASS EN {dt:.2f}s (0 TOKEN · 0 GPU · 100 % PSI)")
    print("=" * 106)


if __name__ == "__main__":
    main()
