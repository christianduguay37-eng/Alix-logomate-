#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit complet V2 MAX (45 tests) — Cartouches OR 63 & OR 64 + Cortex d'Analyse du Discours (7 Piliers · 0 token).

Vérifie tous les 7 piliers en FR + EN :
  1. Voix passive (agent vs patient) & effacement d'agent (« des erreurs ont été commises »)
  2. Suivi d'état narratif (initial vs final + pronom objet « l'a verrouillée ») & Transferts de possession
  3. Causalité multi-sauts (cause racine vs immédiate, conséquence finale) + Modus Ponens (seuil numérique)
     + Modus Tollens + Priorité d'exception (lex specialis : sauf si)
  4. Contradiction interne vs évolution temporelle vs conflit de sources (polyphonie) + Synthèse fidèle
  5. 14 détecteurs de sophismes/biais + extraction exacte du présupposé caché
  6. Concession, portée de la négation, transitivité comparative (DAG + cycles), anaphores, anti-hallucination
  7. Intégration bout-en-bout dans `AlixLogomatePipeline` sur les 1 000 585 fiches (0 token · OR 63 & OR 64)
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

    # --- PILIER 1 : VOIX PASSIVE & EFFACEMENT D'AGENT ---
    p_pas = "La souris a été chassée par le chat dans la grange."
    r_p1 = ad.comprendre_passage(p_pas, "Qui a chassé la souris ?")
    r_p2 = ad.comprendre_passage(p_pas, "Qui a été chassé ?")
    r_p3 = ad.comprendre_passage("The mouse was chased by the cat.", "Who chased the mouse?")
    r_eff = ad.comprendre_passage("Des erreurs graves ont été commises lors du contrat.", "Qui a commis les erreurs ?")
    a_eff = ad.analyser("Des erreurs graves ont été commises et il semblerait que certains acteurs pourraient éventuellement agir.")
    check("Passif FR : Qui a chassé la souris ? -> le chat (Agent)", r_p1.statut == "ROLE_PASSIF" and "chat" in r_p1.reponse.lower(), r_p1.reponse)
    check("Passif FR : Qui a été chassé ? -> La souris (Patient)", r_p2.statut == "ROLE_PASSIF" and "souris" in r_p2.reponse.lower(), r_p2.reponse)
    check("Passif EN : Who chased the mouse? -> the cat", r_p3.statut == "ROLE_PASSIF" and "cat" in r_p3.reponse.lower(), r_p3.reponse)
    check("Passif sans agent : refuse d'inventer le coupable", r_eff.statut == "NON_MENTIONNE" and "passi" in r_eff.reponse.lower(), r_eff.reponse)
    check("Détection rhétorique : effacement d'agent + flou modal", any(p.type_piege == "EFFACEMENT_AGENT_FLOU_MODAL" for p in a_eff.pieges), str([p.type_piege for p in a_eff.pieges]))

    # --- PILIER 2 : SUIVI D'ÉTAT NARRATIF & TRANSFERTS DE POSSESSION ---
    p_st = "Au début, la porte était fermée. Ensuite, Paul a ouvert la porte. Finalement, Marie l'a verrouillée."
    r_st_fin = ad.comprendre_passage(p_st, "Quel est l'état final de la porte ?")
    r_st_ini = ad.comprendre_passage(p_st, "Quel était l'état initial de la porte ?")
    r_st_ver = ad.comprendre_passage(p_st, "Est-ce vrai que la porte est ouverte à la fin ?")
    check("Suivi d'état narratif : état final avec pronom objet ('l'a verrouillée')", r_st_fin.statut == "SUIVI_ETAT" and "verrouill" in r_st_fin.reponse.lower(), r_st_fin.reponse)
    check("Suivi d'état narratif : état initial ('fermée')", r_st_ini.statut == "SUIVI_ETAT" and "ferm" in r_st_ini.reponse.lower(), r_st_ini.reponse)
    check("Suivi d'état narratif : vérification 'ouverte à la fin ?' -> Non", r_st_ver.statut == "VERIF_REFUTE", r_st_ver.reponse)

    p_xf = "Paul donne le livre à Marie. Marie le prête à Luc. Luc le remet à Sophie."
    r_xf_fin = ad.comprendre_passage(p_xf, "Qui a le livre à la fin ?")
    r_xf_ini = ad.comprendre_passage(p_xf, "Qui avait le livre au départ ?")
    r_xf_en = ad.comprendre_passage("Alice gave the key to Bob. Bob handed it to Clara.", "Who has the key?")
    check("Transfert possession FR (fin + pronom 'le') -> Sophie", r_xf_fin.statut == "TRANSFERT_POSSESSION" and "Sophie" in r_xf_fin.reponse, r_xf_fin.reponse)
    check("Transfert possession FR (départ) -> Paul", r_xf_ini.statut == "TRANSFERT_POSSESSION" and "Paul" in r_xf_ini.reponse, r_xf_ini.reponse)
    check("Transfert possession EN ('it') -> Clara", r_xf_en.statut == "TRANSFERT_POSSESSION" and "Clara" in r_xf_en.reponse, r_xf_en.reponse)

    # --- PILIER 3 : CAUSALITÉ MULTI-SAUTS, MODUS PONENS/TOLLENS, SEUILS & EXCEPTIONS ---
    p_mc = (
        "La sécheresse a réduit le niveau du fleuve. "
        "La baisse du niveau du fleuve a ralenti les turbines. "
        "L'arrêt des turbines a provoqué une panne de courant dans trois quartiers."
    )
    r_mc_root = ad.comprendre_passage(p_mc, "Quelle est la cause racine de la panne de courant ?")
    r_mc_end = ad.comprendre_passage(p_mc, "Quelle est la conséquence finale de la sécheresse ?")
    check("Causalité multi-sauts : cause racine -> sécheresse", r_mc_root.statut == "INFERENCE_CAUSALE" and "sécheresse" in r_mc_root.reponse.lower(), r_mc_root.reponse)
    check("Causalité multi-sauts : conséquence finale -> panne de courant", r_mc_end.statut == "INFERENCE_CAUSALE" and "panne" in r_mc_end.reponse.lower(), r_mc_end.reponse)

    p_mp = "Si la température dépasse 80 °C, la soupape de sécurité s'ouvre automatiquement. Le capteur indique 92 °C."
    r_mp = ad.comprendre_passage(p_mp, "Que se passe-t-il ?")
    check("Modus Ponens + seuil numérique (92 > 80) -> soupape s'ouvre", r_mp.statut == "MODUS_PONENS" and "soupape" in r_mp.reponse.lower(), r_mp.reponse)

    p_mt = "Si le paiement est reçu avant le 15, aucun frais de retard n'est facturé. Des frais de retard ont été facturés."
    r_mt = ad.comprendre_passage(p_mt, "Le paiement a-t-il été reçu avant le 15 ?")
    check("Modus Tollens : (P -> Q) et ¬Q => ¬P", r_mt.statut == "MODUS_TOLLENS" and "pas été remplie" in r_mt.reponse.lower(), r_mt.reponse)

    p_ex = "Tout retour est remboursé intégralement dans les 30 jours, sauf si l'emballage scellé a été ouvert. Marc rapporte un casque après 10 jours et l'emballage scellé a été ouvert."
    r_ex = ad.comprendre_passage(p_ex, "Le retour de Marc est-il remboursé intégralement ?")
    check("Priorité d'exception (lex specialis : sauf si emballage ouvert)", r_ex.statut == "EXCEPTION_APPLIQUEE" and r_ex.reponse.startswith("Non"), r_ex.reponse)

    # --- PILIER 4 : CONTRADICTIONS INTERNES vs TEMPS vs POLYPHONIE & SYNTHÈSE FIDÈLE ---
    a_c1 = ad.analyser("La livraison standard est gratuite pour tous les clients. La livraison standard n'est pas gratuite pour les clients.")
    a_c2 = ad.analyser("Au début, la livraison était gratuite. Maintenant, la livraison est payante.")
    a_c3 = ad.analyser("Selon Marc, le projet est rentable. Selon Sophie, le projet n'est pas rentable.")
    check("Contradiction interne directe détectée", len(a_c1.contradictions_internes) >= 1, str(a_c1.contradictions_internes))
    check("Évolution temporelle ('au début ... maintenant') ≠ contradiction", len(a_c2.contradictions_internes) == 0, str(a_c2.contradictions_internes))
    check("Désaccord entre deux sources -> conflit polyphonique (pas contradiction auteur)", len(a_c3.conflits_sources) >= 1 and len(a_c3.contradictions_internes) == 0, str(a_c3.conflits_sources))

    syn = ad.resumer_fidelement("Bien que le médicament soit rapide, il pourrait causer des vertiges, sauf si pris avec un repas. Selon le médecin, le dosage reste sûr.")
    check(
        "Synthèse fidèle préserve thèse, exception, modalité et attribution",
        "vertiges" in syn["synthese"].lower() and "repas" in syn["synthese"].lower() and "HYPOTHESE" in syn["synthese"] and "médecin" in syn["synthese"].lower(),
        syn["synthese"].replace("\n", " | ")[:160],
    )

    # --- PILIER 5 : PRÉSUPPOSÉS EXTRAITS & SOPHISMES AVANCÉS (14 DÉTECTEURS) ---
    a_pr = ad.analyser("Avez-vous cessé de manipuler les chiffres ?")
    check("Extraction exacte du présupposé caché", len(a_pr.presupposes) >= 1 and "manipuler" in a_pr.presupposes[0].lower(), str(a_pr.presupposes))
    for label, txt, want in (
        ("Faux dilemme", "Soit tu acceptes ce projet sans réserve, soit tu es contre le progrès.", "FAUX_DILEMME"),
        ("Corrélation/Causalité", "Depuis que la mairie a planté des arbres, les ventes de crème glacée ont grimpé, donc les arbres causent les ventes.", "CORRELATION_CAUSALITE"),
        ("Appel à l'ignorance", "Personne n'a jamais prouvé que ce signal est faux, donc il est vrai.", "APPEL_IGNORANCE"),
        ("Tu quoque / Whataboutism", "Et toi tu fais la même chose chaque été, donc ta critique ne compte pas.", "WHATABOUTISM_TU_QUOQUE"),
        ("Appel à la nature", "C'est 100 % naturel donc c'est forcément sans danger pour la santé.", "APPEL_NATURE_TRADITION"),
        ("Pétition de principe", "Ce manuel est fiable parce qu'il dit qu'il est fiable.", "TAUTOLOGIE_CIRCULAIRE"),
        ("Glissement de quantificateur", "Certains développeurs font des erreurs, donc tous les développeurs sont négligents.", "GLISSEMENT_QUANTIFICATEUR"),
    ):
        a_s = ad.analyser(txt)
        found = [p.type_piege for p in a_s.pieges]
        check(f"Sophisme détecté : {label}", want in found, str(found))

    # --- PILIER 6 : CONCESSION, PORTÉE NÉGATION, TRANSITIVITÉ, ANAPHORES, ANTI-HALLUCINATION ---
    p_conc = "Bien que le traitement A réduise vite la fièvre, il échoue à guérir l'infection à long terme."
    r_conc = ad.comprendre_passage(p_conc, "Est-ce vrai que le traitement A réduit vite la fièvre ?")
    check("Piège de concession détecté (VERIF_NUANCE_CONCESSION)", r_conc.statut == "VERIF_NUANCE_CONCESSION", r_conc.statut)

    a_np = ad.analyser("Il n'a pas plu depuis trois semaines. Quel est le risque principal pour la récolte ?")
    a_nc = ad.analyser("Lequel des facteurs suivants n'est pas une cause d'érosion ?")
    a_dn = ad.analyser("Il n'est pas impossible que la tempête atteigne la côte.")
    check("Portée négation prémisse (NEGATION_PREMISSE)", a_np.portee_negation == "NEGATION_PREMISSE", a_np.portee_negation)
    check("Portée négation cible (NEGATION_CIBLE)", a_nc.portee_negation == "NEGATION_CIBLE", a_nc.portee_negation)
    check("Double négation (DOUBLE_NEGATION)", a_dn.portee_negation == "DOUBLE_NEGATION", a_dn.portee_negation)

    p_cmp = "Marie est plus grande que Paul. Luc est plus petit que Paul."
    check("Transitivité DAG (max/min/binaire)", "Marie" in ad.comprendre_passage(p_cmp, "Qui est la plus grande ?").reponse and "Luc" in ad.comprendre_passage(p_cmp, "Qui est le plus petit ?").reponse)
    check("Contradiction cyclique DAG", ad.comprendre_passage("A est plus rapide que B. B est plus rapide que C. C est plus rapide que A.", "Qui est le plus rapide ?").statut == "CONTRADICTION_TEXTE")

    p_ana = "Le serveur principal renvoie une erreur 502 lors des pics. Il redémarre automatiquement après 30 secondes."
    r_ana = ad.comprendre_passage(p_ana, "Que fait le serveur principal après 30 secondes ?")
    check("Anaphore résolue ('Il' -> 'le serveur')", "redémarre" in r_ana.reponse.lower() and len(r_ana.analyse_passage.anaphores) >= 1)
    check("Anti-hallucination strict (détail absent -> NON_MENTIONNE)", ad.comprendre_passage(p_ana, "Quelle est la couleur du boîtier ?").statut == "NON_MENTIONNE")
    check("Anti-hallucination strict (entité absente -> NON_MENTIONNE)", ad.comprendre_passage(p_ana, "Que fait Sophie après 30 secondes ?").statut == "NON_MENTIONNE")

    r_excl = ad.comprendre_passage("Seul le Québec applique cette règle fiscale spécifique.", "Est-ce vrai que l'Ontario applique cette règle fiscale spécifique ?")
    r_sub = ad.comprendre_passage("Marie a rédigé le rapport financier trimestriel.", "Est-ce vrai que Julien a rédigé le rapport financier trimestriel ?")
    check("Vérification exclusivité ('Seul le Québec' vs 'Ontario') -> VERIF_REFUTE", r_excl.statut == "VERIF_REFUTE", r_excl.reponse)
    check("Vérification substitution d'entité ('Marie' vs 'Julien') -> VERIF_REFUTE", r_sub.statut == "VERIF_REFUTE", r_sub.reponse)

    # --- PILIER 7 : INTÉGRATION LIVE DANS ALIXLOGOMATEPIPELINE (1 000 585 FICHES · 0 TOKEN) ---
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
        # 40. Scénario automatique SANS préfixe "Texte :" (suivi d'état)
        t0 = time.perf_counter()
        pr_auto = pipe.resoudre_amont("Au début, la porte était fermée. Ensuite, Paul a ouvert la porte. Finalement, Marie l'a verrouillée. Quel est l'état final de la porte ?")
        dt_auto = (time.perf_counter() - t0) * 1000.0
        check(
            "Pipeline live : suivi d'état automatique SANS préfixe (0 token)",
            pr_auto.organe_source.startswith("Analyseur_Discours_0Token") and "verrouill" in pr_auto.synthese_niveau0.lower() and pr_auto.tokens_amont == 0,
            f"{pr_auto.organe_source} | {dt_auto:.1f} ms",
        )

        # 41. Passage avec "sa" et "plus" non bloqué par LMH_Normaliseur_QC !
        pr_lmh = pipe.resoudre_amont("Texte : Marie a mis sa clé dans la boîte. Paul est plus grand que Luc. Question : Qui est le plus grand ?")
        check(
            "Pipeline live : passage avec 'sa' et 'plus' non bloqué par LMH",
            pr_lmh.organe_source.startswith("Analyseur_Discours_0Token") and "Paul" in pr_lmh.synthese_niveau0,
            pr_lmh.organe_source,
        )

        # 42. Commande "Résume ce texte :" via pipeline
        pr_res = pipe.resoudre_amont("Résume ce texte : Bien que ce contrat soit avantageux, il expire dans 30 jours sauf si renouvelé par écrit.")
        check(
            "Pipeline live : synthèse fidèle 4 invariants (0 token)",
            pr_res.organe_source == "Analyseur_Discours_0Token/SYNTHESE_FIDELE" and "renouvel" in pr_res.synthese_niveau0.lower(),
            pr_res.organe_source,
        )

        # 43. Rappel OR 63 live sur 1 000 585 fiches
        pr_or63 = pipe.resoudre_amont("C'est quoi la structure concessive en analyse du discours ?")
        check(
            "Substrat 1M live : Cartouche OR 63 rappelée proprement",
            pr_or63.statut == "PROUVE" and pr_or63.tokens_amont == 0 and ("concessi" in pr_or63.synthese_niveau0.lower() or "mais" in pr_or63.synthese_niveau0.lower()),
            f"{pr_or63.organe_source} | {pr_or63.elapsed_amont_ms:.1f} ms",
        )

        # 44. Rappel OR 64 live sur 1 000 585 fiches (Voix passive & effacement d'agent)
        pr_or64 = pipe.resoudre_amont("C'est quoi la voix passive et l'effacement d'agent ?")
        check(
            "Substrat 1M live : Cartouche OR 64 rappelée proprement",
            pr_or64.statut == "PROUVE" and pr_or64.tokens_amont == 0 and ("passiv" in pr_or64.synthese_niveau0.lower() or "agent" in pr_or64.synthese_niveau0.lower()),
            f"{pr_or64.organe_source} | {pr_or64.elapsed_amont_ms:.1f} ms",
        )

        # 45. Règle du Feu M- OR 64 (Modus Ponens / affirmer le conséquent)
        pr_m64 = pipe.resoudre_amont("Est-ce vrai que si 'si P alors Q' est vrai et que Q est observé, alors P est nécessairement vrai ?")
        check(
            "Substrat 1M live : M- OR 64 réfute l'affirmation du conséquent",
            pr_m64.statut == "REFUTE" and pr_m64.signe_logique == -1 and pr_m64.tokens_amont == 0,
            f"statut={pr_m64.statut} | {pr_m64.elapsed_amont_ms:.1f} ms",
        )
    finally:
        pipe.close()
        sub.close()

    print("=" * 78)
    print(f"RÉSULTAT AUDIT V2 MAX (OR 63 + OR 64 + 7 PILIERS) : {passed}/{total} PASS (0 token)")
    print("=" * 78)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
