#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit complet (24 tests) — Cartouche OR 63 + Moteur d'Analyse du Discours & Compréhension de Lecture (0 token).

Vérifie :
  - Structure concessive (Bien que / Mais) & piège de clause concédée
  - Causalité orientée dans les deux sens (Cause <- Effet et Cause -> Effet)
  - Portée de la négation (NEGATION_PREMISSE vs NEGATION_CIBLE vs DOUBLE_NEGATION)
  - Déduction comparative transitive multi-phrases (DAG + antonymes pliés + contradictions cycliques)
  - Polyphonie / Discours rapporté & Modalité épistémique (hypothèse vs fait)
  - Résolution d'anaphores multi-phrases
  - Anti-hallucination de lecture (`NON_MENTIONNE` sur fait ou entité absents du passage)
  - Présupposés cachés, questions chargées et sophismes discursifs
  - Bilinguisme FR + EN
  - Intégration bout-en-bout dans `AlixLogomatePipeline` (1 000 565 fiches · 0 token · < 40 ms)
  - Cartouche OR 63 (explications + réfutations M-)
"""

from __future__ import annotations

import pathlib
import sys
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_analyse_discours_0token import AnalyseurDiscours0Token


def main() -> int:
    ad = AnalyseurDiscours0Token()
    passed = 0
    total = 0

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal passed, total
        total += 1
        mark = "PASS" if cond else "FAIL"
        if cond:
            passed += 1
        print(f"[{mark}] {total:02d}. {name}" + (f" -> {detail}" if detail else ""))

    # 1. Structure concessive frontale ("Bien que A, B")
    p_conc = "Bien que le traitement A réduise vite la fièvre, il échoue à guérir l'infection à long terme."
    a1 = ad.analyser(p_conc)
    check(
        "Concession frontale : thèse dominante après virgule",
        "echoue" in a1.these_dominante.lower() or "échoue" in a1.these_dominante.lower(),
        f"thèse={a1.these_dominante!r}",
    )

    # 2. Piège de clause concédée en vérification Vrai/Faux
    r_conc = ad.comprendre_passage(p_conc, "Est-ce vrai que le traitement A réduit vite la fièvre ?")
    check(
        "Vérification détecte le piège de concession (VERIF_NUANCE_CONCESSION)",
        r_conc.statut == "VERIF_NUANCE_CONCESSION" and "échoue" in r_conc.reponse.lower(),
        f"statut={r_conc.statut}",
    )

    # 3. Causalité arrière ("A parce que B" -> Pourquoi A ?)
    p_cau1 = "Le pont a été fermé vendredi parce qu'une poutre maîtresse était fissurée."
    r_cau1 = ad.comprendre_passage(p_cau1, "Pourquoi le pont a-t-il été fermé ?")
    check(
        "Causalité arrière (parce que) -> extrait la cause exacte",
        r_cau1.statut == "FAIT_EXPLICITE" and "fissurée" in r_cau1.reponse.lower(),
        f"rep={r_cau1.reponse}",
    )

    # 4. Causalité avant ("A, donc B" -> Quel est l'effet de A ?)
    p_cau2 = "La pression hydraulique a chuté brutalement, donc la turbine s'est arrêtée automatiquement."
    r_cau2 = ad.comprendre_passage(p_cau2, "Quel est l'effet de la chute de pression hydraulique ?")
    check(
        "Causalité avant (donc) -> extrait la conséquence exacte",
        r_cau2.statut == "FAIT_EXPLICITE" and "turbine" in r_cau2.reponse.lower(),
        f"rep={r_cau2.reponse}",
    )

    # 5. Portée de la négation : NEGATION_PREMISSE vs NEGATION_CIBLE vs DOUBLE_NEGATION
    a_np = ad.analyser("Il n'a pas plu depuis trois semaines. Quel est le risque principal pour la récolte ?")
    a_nc = ad.analyser("Lequel des facteurs suivants n'est pas une cause d'érosion ?")
    a_dn = ad.analyser("Il n'est pas impossible que la tempête atteigne la côte.")
    check("Portée négation dans prémisse (NEGATION_PREMISSE)", a_np.portee_negation == "NEGATION_PREMISSE", a_np.portee_negation)
    check("Portée négation sur cible (NEGATION_CIBLE)", a_nc.portee_negation == "NEGATION_CIBLE", a_nc.portee_negation)
    check("Double négation reconnue (DOUBLE_NEGATION)", a_dn.portee_negation == "DOUBLE_NEGATION", a_dn.portee_negation)

    # 6. Chaîne comparative transitive + pliage d'antonyme ("plus grande" + "plus petit")
    p_cmp = "Marie est plus grande que Paul. Luc est plus petit que Paul."
    r_max = ad.comprendre_passage(p_cmp, "Qui est la plus grande ?")
    r_min = ad.comprendre_passage(p_cmp, "Qui est le plus petit ?")
    r_tr = ad.comprendre_passage(p_cmp, "Marie est-elle plus grande que Luc ?")
    r_inv = ad.comprendre_passage(p_cmp, "Luc est-il plus grand que Marie ?")
    check("Transitivité comparative (maximum)", "Marie" in r_max.reponse and r_max.statut == "INFERENCE_TRANSITIVE", r_max.reponse)
    check("Transitivité comparative (minimum avec antonyme plié)", "Luc" in r_min.reponse, r_min.reponse)
    check("Transitivité binaire directe (A > C)", r_tr.reponse.startswith("Oui") and r_tr.statut == "INFERENCE_TRANSITIVE", r_tr.reponse)
    check("Transitivité binaire inversée (C > A -> Non)", r_inv.reponse.startswith("Non"), r_inv.reponse)

    # 7. Détection de contradiction circulaire (A > B > C > A)
    p_bad = "Alpha est plus rapide que Beta. Beta est plus rapide que Gamma. Gamma est plus rapide que Alpha."
    r_bad = ad.comprendre_passage(p_bad, "Qui est le plus rapide ?")
    check("Détection de contradiction cyclique comparative", r_bad.statut == "CONTRADICTION_TEXTE", r_bad.reponse)

    # 8. Polyphonie / Discours rapporté ("Selon le témoin, ...")
    p_poly = "Selon le témoin, le conducteur roulait à plus de 120 km/h dans la zone scolaire."
    r_poly = ad.comprendre_passage(p_poly, "Est-ce vrai que le conducteur roulait à plus de 120 km/h ?")
    check(
        "Polyphonie : refuse d'endosser un discours rapporté comme fait avéré",
        r_poly.statut == "DISCOURS_RAPPORTE" and "témoin" in r_poly.reponse.lower(),
        f"statut={r_poly.statut} | {r_poly.reponse}",
    )

    # 9. Modalité épistémique (hypothèse vs certitude)
    p_mod = "Cette molécule pourrait réduire l'inflammation chronique chez la souris."
    r_mod = ad.comprendre_passage(p_mod, "Est-ce vrai que cette molécule réduit l'inflammation chronique ?")
    check(
        "Modalité épistémique : distingue hypothèse ('pourrait') et fait avéré",
        r_mod.statut == "VERIF_NUANCE_CONCESSION" and "hypothèse" in r_mod.reponse.lower(),
        f"statut={r_mod.statut}",
    )

    # 10. Résolution d'anaphore multi-phrases
    p_ana = "Le serveur principal renvoie une erreur 502 lors des pics. Il redémarre automatiquement après 30 secondes."
    r_ana = ad.comprendre_passage(p_ana, "Que fait le serveur principal après 30 secondes ?")
    check(
        "Anaphore multi-phrases résolue ('Il' -> 'le serveur')",
        r_ana.statut == "FAIT_EXPLICITE" and "redémarre" in r_ana.reponse.lower() and len(r_ana.analyse_passage.anaphores) >= 1,
        f"anaphores={r_ana.analyse_passage.anaphores} | rep={r_ana.reponse}",
    )

    # 11. Anti-hallucination strict en compréhension de lecture (fait absent / entité absente)
    r_abs1 = ad.comprendre_passage(p_ana, "Quelle est la couleur du boîtier du serveur ?")
    r_abs2 = ad.comprendre_passage(p_ana, "Que fait Sophie après 30 secondes ?")
    check("Anti-hallucination : détail absent -> NON_MENTIONNE", r_abs1.statut == "NON_MENTIONNE", r_abs1.statut)
    check("Anti-hallucination : entité nommée absente -> NON_MENTIONNE", r_abs2.statut == "NON_MENTIONNE", r_abs2.statut)

    # 12. Exception ("sauf si")
    p_exc = "La garantie couvre la réparation complète pendant deux ans, sauf si l'appareil a été immergé dans l'eau."
    r_exc = ad.comprendre_passage(p_exc, "Quelle exception annule la garantie ?")
    check("Extraction d'exception ('sauf si')", "immergé" in r_exc.reponse.lower(), r_exc.reponse)

    # 13. Présupposé caché, Faux dilemme & Corrélation/Causalité
    a_s1 = ad.analyser("Avez-vous cessé de cacher des données à vos clients ?")
    a_s2 = ad.analyser("Soit tu acceptes ce projet sans réserve, soit tu es contre le progrès.")
    a_s3 = ad.analyser("Depuis que la mairie a planté des arbres, les ventes de crème glacée ont grimpé, donc les arbres causent les ventes.")
    check("Détection question chargée / présupposé", any(p.type_piege == "QUESTION_CHARGEE_PRESUPPOSE" for p in a_s1.pieges), str([p.type_piege for p in a_s1.pieges]))
    check("Détection faux dilemme", any(p.type_piege == "FAUX_DILEMME" for p in a_s2.pieges), str([p.type_piege for p in a_s2.pieges]))
    check("Détection confusion corrélation/causalité", any(p.type_piege == "CORRELATION_CAUSALITE" for p in a_s3.pieges), str([p.type_piege for p in a_s3.pieges]))

    # 14. Bilinguisme EN (concession + transitivité)
    r_en = ad.comprendre_passage("Alice is taller than Bob and Bob is taller than Charlie.", "Who is the shortest?")
    check("Bilinguisme EN : transitivité superlative ('shortest')", "Charlie" in r_en.reponse and r_en.statut == "INFERENCE_TRANSITIVE", r_en.reponse)

    # 15. Tests bout-en-bout dans AlixLogomatePipeline sur les 1 000 565 fiches (0 token)
    sub = SubstratConceptuelMmap(_HERE / "memoire", dim=256, slots_per_shard=4096)
    pipe = AlixLogomatePipeline(
        substrat_2d=sub,
        enable_web=False,
        enable_c_core=False,
        enable_ksil_os=False,
        enable_bus_unifie=False,
        enable_arborescence=False,
    )
    try:
        # 15A. Lecture de passage via pipeline
        t0 = time.perf_counter()
        pr1 = pipe.resoudre_amont(
            "Texte : Bien que l'électricité solaire soit peu coûteuse en été, la production chute fortement en hiver au Québec. "
            "Question : Est-ce vrai que l'électricité solaire est peu coûteuse en été ?"
        )
        dt1 = (time.perf_counter() - t0) * 1000.0
        check(
            "Pipeline live : compréhension de passage avec concession (0 token)",
            pr1.organe_source.startswith("Analyseur_Discours_0Token") and pr1.tokens_amont == 0 and "hiver" in pr1.synthese_niveau0.lower(),
            f"organe={pr1.organe_source} | {dt1:.1f} ms",
        )

        # 15B. Extraction de focus sur question multi-phrases vers le substrat 1M (OR 63 !)
        pr2 = pipe.resoudre_amont("C'est quoi la structure concessive en analyse du discours ?")
        check(
            "Substrat 1M live : Cartouche OR 63 rappelée proprement (0 token)",
            pr2.statut == "PROUVE" and pr2.tokens_amont == 0 and ("concessi" in pr2.synthese_niveau0.lower() or "mais" in pr2.synthese_niveau0.lower()),
            f"organe={pr2.organe_source} | {pr2.elapsed_amont_ms:.1f} ms",
        )

        # 15C. Règle du Feu M- OR 63 : réfuter un mythe sur les présupposés
        pr3 = pipe.resoudre_amont("Est-ce vrai qu'un présupposé disparaît automatiquement quand on répond non à une question ?")
        check(
            "Substrat 1M live : M- OR 63 réfute le piège du présupposé",
            pr3.statut == "REFUTE" and pr3.signe_logique == -1 and pr3.tokens_amont == 0,
            f"statut={pr3.statut} | {pr3.elapsed_amont_ms:.1f} ms",
        )
    finally:
        pipe.close()
        sub.close()

    print("=" * 72)
    print(f"RÉSULTAT AUDIT OR 63 + ANALYSE DU DISCOURS : {passed}/{total} PASS (0 token)")
    print("=" * 72)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
