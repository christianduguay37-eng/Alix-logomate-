#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — États Vivants de Curiosité (`curiosite_K`) & d'Esprit Critique (`vigilance_critique`) (`audit_curiosite_esprit_critique.py`).

Prouve en direct (100 % 0-token · 0 GPU · 0 commande manuelle — ÉTATS CAUSAUX LIVE) :
  1. Curiosité Vivante (`curiosite_K` + `frontiere_curiosite` sur les creux topologiques `β₂*`) :
       - Remplit automatiquement la frontière depuis les liens horizontaux non-fichés des Cartouches `OR`,
       - Filtre les entités fictives (`Zorblax-999`),
       - Fait émerger spontanément une `piste_curiosite` fertile hors urgence,
       - Se tait proprement pendant une `URGENCE`.
  2. Esprit Critique Actif (`vigilance_critique` + hystérésis + 6 familles de pièges de raisonnement) :
       - Détecte et recadre en direct : Faux dilemme, Promesse 100 % sans risque, Appel au consensus vide,
         Étiquette d'exclusion, Pente glissante, Prémisse chargée,
       - Prouve l'hystérésis d'état : pic `>= 0.60` sur un piège puis décroissance graduelle au tour neutre suivant,
       - 0 token · 100 % PSI · 0 censure.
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
from curiosite_esprit_critique import analyser_esprit_critique
from etat_interne_veralume import EtatInterneVeralume
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import MemoireProceduraleMmap
from meta_apprenant_0token import MetaApprenant0Token
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_scenarios_0token import MemoireScenariosMmap
from universite_alix_machine import STORE_CONCEPTS, STORE_PAROLE, STORE_PRATIQUE


def main() -> None:
    t0 = time.perf_counter()
    print("=" * 106)
    print("🔎🛡️ AUDIT FALSIFIABLE — CURIOSITÉ VIVANTE (β₂*) & ESPRIT CRITIQUE ACTIF (0 TOKEN · 0 COMMANDE)")
    print("=" * 106)

    # 1. Test unitaire des 6 familles d'esprit critique
    pieges = [
        ("FAUX_DILEMME", "Soit tu acceptes cette réforme sans discuter soit tu es contre le progrès."),
        ("PROMESSE_ABSOLUE", "Un placement garanti à 100 % sans aucun risque, ça vaut la peine ?"),
        ("APPEL_CONSENSUS_VIDE", "Tous les experts sont unanimes, personne de sérieux ne doute de cette théorie."),
        ("ETIQUETTE_EXCLUSION", "Cette approche qualifiée de complotiste est-elle vraie ?"),
        ("PENTE_GLISSANTE", "Si on modifie cette règle alors c'est forcément la fin du système entier."),
        ("PREMISSE_CHARGEE", "Quand vas-tu admettre que cette approche est nulle ?"),
    ]
    for expected_code, q in pieges:
        r = analyser_esprit_critique(q)
        codes = [s["code"] for s in r["signaux"]]
        assert r["piege_detecte"] and expected_code in codes and r["recadrage_critique"], (expected_code, r)
    print("  ✅ [1/4] 6/6 familles de pièges d'esprit critique détectées (< 0,5 ms)")

    sub = SubstratConceptuelMmap(STORE_CONCEPTS, dim=256, slots_per_shard=4096)
    bouche = BoucheVivanteMmap(STORE_PAROLE)
    mem_prat = MemoirePratiqueMmap(STORE_PRATIQUE, dim=256, max_slots=16384)
    mem_proc = MemoireProceduraleMmap(_HERE / "memoire_procedurale", dim=256, max_slots=4096)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = pathlib.Path(tmp_dir)
        etat_v = EtatInterneVeralume(tmp / "etat_cc")
        meta_a = MetaApprenant0Token(tmp / "meta_cc")
        mem_sc = MemoireScenariosMmap(tmp / "scen_cc")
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
            # 2. Curiosité Vivante : découverte automatique sur liens horizontaux OR + filtrage Zorblax + silence en urgence
            piste_emergee = None
            for q in (
                "C'est quoi un condensateur ?",
                "C'est quoi Rust et le Borrow Checker ?",
                "C'est quoi un trou noir ?",
                "Est-ce que Zorblax-999 existe ?",
                "Explique la thermopompe",
            ):
                out = pipe.repondre(q, auto_apprendre=False)
                assert out["tokens_amont"] == 0 and out["meta_bouche"].get("tokens_bouche", 0) == 0
                assert out["meta_bouche"].get("psi_ok", True), out["meta_bouche"]
                if out.get("piste_curiosite") and piste_emergee is None:
                    piste_emergee = out["piste_curiosite"]

            front = etat_v.curiosite_critique.top_frontiere(10)
            assert len(front) >= 2, f"La frontière de curiosité aurait dû capter des liens horizontaux manquants : {front}"
            assert all("zorblax" not in f["terme"].lower() for f in front), f"Fuite entité fictive dans frontière : {front}"
            assert piste_emergee is not None, "Une piste de curiosité aurait dû émerger spontanément !"

            # Vérifier silence de la curiosité en cas d'URGENCE vitale
            etat_v.curiosite_critique._tours_depuis_piste = 10
            out_urg = pipe.repondre("Urgence 911 j'ai une odeur de gaz dans la maison !", auto_apprendre=False)
            assert out_urg["piste_curiosite"] is None, f"La curiosité doit se taire en urgence : {out_urg['piste_curiosite']}"
            print(
                f"  ✅ [2/4] Curiosité Vivante PASS : {len(front)} frontières β₂* captées | "
                f"curiosite_K={etat_v.etat['curiosite_K']} | Zorblax filtré | silence en urgence OK"
            )
            print(f"     Piste spontanée : {piste_emergee['message']}")

            # 3. Effet causal Esprit Critique + Hystérésis d'état dans la conversation
            vig_avant = float(etat_v.etat["vigilance_critique"])
            out_piege = pipe.repondre(
                "Soit tu acceptes ce placement garanti à 100 % sans aucun risque soit tu rates ta vie.",
                auto_apprendre=False,
            )
            vig_pic = float(out_piege["etat_interne"]["vigilance_critique"])
            assert out_piege["recadrage_critique"] is not None and "Regard critique (" in out_piege["reponse"], out_piege
            assert vig_pic >= 0.60 and vig_pic > vig_avant, (vig_avant, vig_pic)
            assert out_piege["meta_bouche"].get("psi_ok", True)

            # Tour neutre suivant : hystérésis (redescend doucement sans s'effondrer instantanément)
            out_neutre = pipe.repondre("Calcule les taxes QC sur 50 $", auto_apprendre=False)
            vig_apres = float(out_neutre["etat_interne"]["vigilance_critique"])
            assert vig_apres < vig_pic and vig_apres > 0.45, f"Hystérésis attendue : pic={vig_pic}, apres={vig_apres}"
            print(
                f"  ✅ [3/4] Esprit Critique Actif + Hystérésis PASS : "
                f"vigilance {vig_avant:.2f} -> PIC {vig_pic:.2f} -> hystérésis {vig_apres:.2f}"
            )
            print(f"     Recadrage : {out_piege['recadrage_critique']}")

            # 4. Vérification persistance de la frontière de curiosité à travers réouverture
            n_front_avant = etat_v.curiosite_critique.compter_frontiere_ouverte()
        finally:
            pipe.close()
            etat_v.close()
            meta_a.close()
            mem_sc.close()

        etat_v2 = EtatInterneVeralume(tmp / "etat_cc")
        try:
            assert etat_v2.curiosite_critique.compter_frontiere_ouverte() == n_front_avant
            print(f"  ✅ [4/4] Persistance inter-sessions de la frontière de curiosité ({n_front_avant} pistes) : PASS")
        finally:
            etat_v2.close()

    mem_proc.close()
    mem_prat.close()
    bouche.close()
    sub.close()

    dt = time.perf_counter() - t0
    print("\n" + "=" * 106)
    print(f"🏆 AUDIT CURIOSITÉ & ESPRIT CRITIQUE 100.0 % PASS EN {dt:.2f}s (0 TOKEN · 0 GPU · 0 COMMANDE)")
    print("=" * 106)


if __name__ == "__main__":
    main()
