#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Suite TDD — Identité, Personnalité Vivante & Mémoire Propre Séparée des 5M Fiches.

Vérifie :
  1. Les 4 tours réels de Christian (0 détournement Wikipédia/film/HAL !).
  2. La normalisation conversationnelle FR/QC (`ets tu`, `sa semble`, `tu a choisi`).
  3. L'isolation stricte Mémoire Propre vs Substrat 5M + persistance inter-sessions + oubli.
  4. Le verrou Évaluateur `ERR_CONTAMINATION_TITRE_CONVERSATIONNEL`.
  5. L'auto-inspection honnête d'un détour encyclopédique + journal de soi.
  6. Zéro régression sur les requêtes factuelles / ponts EWLD / Double STRIC.
"""

from __future__ import annotations

import pathlib
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from double_stric.evaluateur_reponses_0token import EvaluateurReponses0Token
from etat_interne_veralume import EtatInterneVeralume
from identite_alix import MemoirePropreAlix, NoyauIdentiteAlix, normaliser_dialogue_brut
from mmap_conceptuel_2d import SubstratConceptuelMmap


def main() -> int:
    passed = 0
    total = 0

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal passed, total
        total += 1
        if cond:
            passed += 1
            print(f"  [PASS] {name}")
        else:
            print(f"  [FAIL] {name} :: {detail}")

    print("=== AUDIT TDD : IDENTITÉ, PERSONNALITÉ & MÉMOIRE PROPRE D'ALIX ===")

    # 1. Normaliseur de signal conversationnel brut
    n1 = normaliser_dialogue_brut("ets tu capable de reflechir")
    check("Norm1: ets tu -> es-tu réfléchir", "es-tu capable de réfléchir" in n1.lower(), n1)
    n2 = normaliser_dialogue_brut("sa semble etre un film interessant tu a choisi ce film au hasard")
    check("Norm2: sa semble + tu a choisi", "ça semble être" in n2.lower() and "tu as choisi" in n2.lower(), n2)
    n3 = normaliser_dialogue_brut("toi de quoi aimerais tu jaser")
    check("Norm3: aimerais tu -> aimerais-tu", "aimerais-tu jaser" in n3.lower(), n3)

    # 2. Isolation & persistance inter-sessions de MemoirePropreAlix
    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = pathlib.Path(tmp)
        id_dir = tmp_p / "memoire_identite"
        ei_dir = tmp_p / "memoire_etat"
        ev_db = tmp_p / "eval.sqlite"

        mp1 = MemoirePropreAlix(id_dir)
        rep = mp1.retenir_repere("Construire la forme agentique locale d'Alix", categorie="PROJET", source="TEST")
        mp1.enregistrer_episode("bonjour alix", "Salut Christian !", "Presence_Dialogue", "PROUVE", score_eval=98)
        mp1.close()

        # Recharger une 2e session pour vérifier la persistance réelle sur disque
        mp2 = MemoirePropreAlix(id_dir)
        reps = mp2.lister_reperes()
        eps = mp2.derniers_episodes()
        check("MemPropre1: persistance repère inter-sessions", len(reps) == 1 and reps[0]["categorie"] == "PROJET", str(reps))
        check("MemPropre2: persistance épisode inter-sessions", len(eps) == 1 and "bonjour alix" in eps[0]["question"], str(eps))
        check("MemPropre3: compteur sessions >= 2", mp2.stats()["sessions"] >= 2, str(mp2.stats()))
        mp2.supprimer_repere(rep["repere_id"])
        check("MemPropre4: suppression transparente S(t)>0", len(mp2.lister_reperes()) == 0)
        mp2.close()

        # 3. Verrou Évaluateur anti-hijack Wikipédia sur question adressée à Alix
        ev = EvaluateurReponses0Token(db_path=ev_db)
        r_bad = ev.evaluer_candidat(
            question="toi de quoi aimerais tu jaser",
            reponse="J'aimerais pas crever un dimanche est un film dramatique français réalisé en 1998.",
            statut="PROUVE",
            organe_source="Substrat_Conceptuel_2D_Mmap",
            candidate_concept="J'aimerais pas crever un dimanche",
            check_recidive=False,
        )
        check(
            "EvalGuard1: film Wikipédia sur question perso -> ECHEC + ERR_CONTAMINATION_TITRE_CONVERSATIONNEL",
            r_bad.verdict == "ECHEC" and r_bad.score_total < 45 and r_bad.classe_erreur == "ERR_CONTAMINATION_TITRE_CONVERSATIONNEL",
            f"score={r_bad.score_total} verdict={r_bad.verdict} cls={r_bad.classe_erreur}",
        )
        r_bad2 = ev.evaluer_candidat(
            question="ets tu capable de reflechir",
            reponse="Loup y es-tu ? - Pas exactement, c'est pour mieux te faire réfléchir, mon enfant.",
            statut="PROUVE",
            organe_source="Substrat_Conceptuel_2D_Mmap",
            candidate_concept="Loup y es-tu ?",
            check_recidive=False,
        )
        check(
            "EvalGuard2: article HAL sur 'ets tu capable de reflechir' -> ECHEC",
            r_bad2.verdict == "ECHEC" and r_bad2.classe_erreur == "ERR_CONTAMINATION_TITRE_CONVERSATIONNEL",
            f"score={r_bad2.score_total} cls={r_bad2.classe_erreur}",
        )
        ev.close()

        # 4. Crash-test COMPLET sur le vrai substrat 5 000 949 fiches (lecture seule sur 5M, identité isolée dans tmp !)
        sub = SubstratConceptuelMmap(_HERE / "memoire", dim=256, slots_per_shard=4096, lru_cap=512)
        ei = EtatInterneVeralume(ei_dir)
        ident = NoyauIdentiteAlix(store_dir=id_dir)
        pipe = AlixLogomatePipeline(sub, etat_interne=ei, identite=ident)
        try:
            n_fiches_avant = sub.count_fiches()

            # Tour 1 réel : bonjour alix
            t1 = pipe.repondre("bonjour alix")
            check(
                "ReelT1: bonjour alix -> Presence_Dialogue",
                "Presence_Dialogue" in t1["organe_source"] and "Christian" in t1["reponse"],
                f"org={t1['organe_source']} rep={t1['reponse'][:90]}",
            )

            # Tour 2 réel : toi de quoi aimerais tu jaser
            t2 = pipe.repondre("toi de quoi aimerais tu jaser")
            check(
                "ReelT2: toi de quoi aimerais tu jaser -> Noyau_Identite (0 film 1998!)",
                "Noyau_Identite_Alix" in t2["organe_source"] and "morgue" not in t2["reponse"].lower() and "1998" not in t2["reponse"],
                f"org={t2['organe_source']} rep={t2['reponse'][:120]}",
            )

            # Tour 3 réel : sa semble etre un film interessant tu a choisi ce film au hasard
            t3 = pipe.repondre("sa semble etre un film interessant tu a choisi ce film au hasard")
            check(
                "ReelT3: tu a choisi au hasard -> Auto-inspection honnête (0 définition Wiktionnaire!)",
                "Noyau_Identite_Alix" in t3["organe_source"] and "Sana et Amel" not in t3["reponse"],
                f"org={t3['organe_source']} rep={t3['reponse'][:120]}",
            )

            # Tour 3b : simuler un tour précédent venant de Substrat_Conceptuel_2D_Mmap -> aveu franc + journal de soi
            pipe.memoire_travail.enregistrer_tour(
                "test", "Un film quelconque", "Substrat_Conceptuel_2D_Mmap", "PROUVE", None
            )
            t3b = pipe.repondre("tu as choisi ce film au hasard ?")
            check(
                "ReelT3b: aveu franc si tour précédent = Substrat 5M (sans parler de fiches)",
                "AUTO_INSPECTION_FRANCHE" in t3b["organe_source"] and "réflexe de recherche encyclopédique" in t3b["reponse"].lower(),
                f"org={t3b['organe_source']} rep={t3b['reponse'][:120]}",
            )

            # Tour 4 réel : ets tu capable de reflechir
            t4 = pipe.repondre("ets tu capable de reflechir")
            check(
                "ReelT4: ets tu capable de reflechir -> Métacognition honnête (0 'Loup y es-tu'!)",
                "Noyau_Identite_Alix/METACOGNITION_REFLEXION" == t4["organe_source"] and "Loup y es-tu" not in t4["reponse"],
                f"org={t4['organe_source']} rep={t4['reponse'][:120]}",
            )

            # Tour 5 : Retenir / Consulter / Oublier en mémoire propre (0 écriture dans 5M fiches!)
            t5 = pipe.repondre("Retiens que je veux passer à la forme agentique après ton identité")
            check(
                "MemLive1: Retiens que... -> gravé en mémoire propre",
                "MEMOIRE_PROPRE_RETENIR" in t5["organe_source"] and len(ident.memoire_propre.lister_reperes()) == 1,
                f"org={t5['organe_source']}",
            )
            t6 = pipe.repondre("Montre-moi ta mémoire propre")
            check(
                "MemLive2: consultation mémoire propre cite le projet retenu",
                "MEMOIRE_PROPRE_BILAN" in t6["organe_source"] and "forme agentique" in t6["reponse"].lower(),
                f"rep={t6['reponse'][:140]}",
            )
            check(
                "Isolation5M: 0 fiche ajoutée au substrat 5M par la mémoire propre",
                sub.count_fiches() == n_fiches_avant,
                f"avant={n_fiches_avant} apres={sub.count_fiches()}",
            )
            t7 = pipe.repondre("Oublie le repère forme agentique")
            check(
                "MemLive3: oubli explicite fonctionne",
                "MEMOIRE_PROPRE_OUBLIER" in t7["organe_source"] and len(ident.memoire_propre.lister_reperes()) == 0,
                f"rep={t7['reponse']}",
            )

            # Tour 8 & 9 : Zéro régression sur savoir 5M + pont EWLD + méta skills
            t8 = pipe.repondre("Qu'est-ce que l'ADN ?")
            check(
                "NoReg1: Qu'est-ce que l'ADN ? -> Substrat 5M PROUVE",
                "Substrat" in t8["organe_source"] and t8["statut"] == "PROUVE" and "adn" in t8["reponse"].lower(),
                f"org={t8['organe_source']} st={t8['statut']}",
            )
            t9 = pipe.repondre("Quel est le lien entre entropie et information ?")
            check(
                "NoReg2: Pont EWLD entropie <-> information intact",
                "EWLD" in t9["organe_source"] and "shannon" in t9["reponse"].lower(),
                f"org={t9['organe_source']} rep={t9['reponse'][:100]}",
            )
            t10 = pipe.repondre("Quels skills utilises-tu ?")
            check(
                "NoReg3: Méta-commande 85 skills intacte",
                "Registre_Skills" in t10["organe_source"] and "85" in t10["reponse"],
                f"org={t10['organe_source']}",
            )

            # Vérification stricte : AUCUN jargon technique (« fiche », « .mmap », « WIKIMEDIA_ », « Encyclopédie Wikipédia ») dans la prose parlée !
            mots_interdits = ("fiche", ".mmap", "wikimedia_", "encyclopédie wikipédia", "hal sciences", "graphe 2d", "mémoire m-")
            reponses_parlees = [
                ("T1 bonjour", t1["reponse"]),
                ("T2 jaser", t2["reponse"]),
                ("T3 hasard", t3["reponse"]),
                ("T3b aveu", t3b["reponse"]),
                ("T4 reflechir", t4["reponse"]),
                ("T5 retenir", t5["reponse"]),
                ("T6 memoire", t6["reponse"]),
                ("T8 ADN", t8["reponse"]),
                ("T9 entropie", t9["reponse"]),
            ]
            fuites = [
                f"{lbl}:{m}"
                for lbl, txt in reponses_parlees
                for m in mots_interdits
                if m in txt.lower()
            ]
            check(
                "ProsePure1: ZÉRO mention de 'fiche/.mmap/WIKIMEDIA/HAL' dans toute la prose parlée",
                len(fuites) == 0,
                f"fuites={fuites}",
            )
            # Vérification supplémentaire sur la réflexion multi-étapes (gravité -> parle de GRAVITATION, jamais 'Les saisons' !)
            t_wiki = pipe.repondre("Explique la gravite")
            fuites_w = [m for m in mots_interdits if m in t_wiki["reponse"].lower()]
            rm_g = t_wiki.get("reflexion_multietapes") or {}
            check(
                "MultiEtape1: 'Explique la gravite' -> parle de gravitation/gravité (0 'saisons' hors-sujet, 0 tag corpus)",
                len(fuites_w) == 0
                and ("gravit" in t_wiki["reponse"].lower() or "attraction" in t_wiki["reponse"].lower())
                and not t_wiki["reponse"].lower().startswith("les saisons")
                and int(rm_g.get("nb_sources_croisees", 0)) >= 2,
                f"rm={rm_g} rep={t_wiki['reponse'][:160]}",
            )
            t_how = pipe.repondre("Comment fonctionne la photosynthèse ?")
            rm_p = t_how.get("reflexion_multietapes") or {}
            check(
                "MultiEtape2: 'Comment fonctionne la photosynthèse ?' -> angle COMMENT_MECANISME + multi-moteurs + prose pure",
                rm_p.get("angle") == "COMMENT_MECANISME"
                and len(rm_p.get("moteurs_mobilises") or []) >= 2
                and all(m not in t_how["reponse"].lower() for m in mots_interdits),
                f"rm={rm_p} rep={t_how['reponse'][:150]}",
            )
            t_why = pipe.repondre("Pourquoi l'inflation augmente ?")
            rm_w = t_why.get("reflexion_multietapes") or {}
            check(
                "MultiEtape3: 'Pourquoi l'inflation augmente ?' -> angle POURQUOI_CAUSE + prose pure",
                rm_w.get("angle") == "POURQUOI_CAUSE"
                and all(m not in t_why["reponse"].lower() for m in mots_interdits),
                f"rm={rm_w} rep={t_why['reponse'][:150]}",
            )
            t_stress = pipe.repondre("Pourquoi le stress est mauvais ?")
            rm_st = t_stress.get("reflexion_multietapes") or {}
            check(
                "MultiEtape4: 'Pourquoi le stress est mauvais ?' -> focus=stress (0 roman Nancy Drew !)",
                "stress" in str(rm_st.get("focus") or "").lower()
                and "alice" not in t_stress["reponse"].lower()
                and "nancy drew" not in t_stress["reponse"].lower()
                and "cirque" not in t_stress["reponse"].lower()
                and all(m not in t_stress["reponse"].lower() for m in mots_interdits),
                f"rm={rm_st} rep={t_stress['reponse'][:150]}",
            )
            t_som = pipe.repondre("Quels sont les effets du sommeil ?")
            rm_so = t_som.get("reflexion_multietapes") or {}
            check(
                "MultiEtape5: 'Quels sont les effets du sommeil ?' -> angle EFFET_CONSEQUENCE + multi-moteurs",
                rm_so.get("angle") == "EFFET_CONSEQUENCE"
                and len(rm_so.get("moteurs_mobilises") or []) >= 3
                and all(m not in t_som["reponse"].lower() for m in mots_interdits),
                f"rm={rm_so} rep={t_som['reponse'][:150]}",
            )
        finally:
            pipe.close()
            try:
                ei.mem_intentions.close()
            except Exception:
                pass
            try:
                ei._conn.close()
            except Exception:
                pass
            sub.close()

    print(f"\nRÉSULTAT AUDIT IDENTITÉ & MÉMOIRE PROPRE : {passed}/{total} PASS")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
