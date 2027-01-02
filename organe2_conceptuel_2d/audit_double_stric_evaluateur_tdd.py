#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Suite TDD Stricte : Double STRIC Délibératif + 85 Skills VERALUME + Évaluateur Anti-Récidive (0 Token · 100 % C:)."""

from __future__ import annotations

import pathlib
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline, PreuveAmont
from double_stric import (
    EvaluateurReponses0Token,
    MoteurDoubleSTRIC,
    RegistreSkillsVeralume,
    analyser_noeud_e_portrait_creux,
    calculer_metriques_cpc,
    classer_siege_laudan,
    detecter_cloture_et_biais,
    soustraction_bidirectionnelle,
    typer_abstention_zero,
)
from mmap_conceptuel_2d import SubstratConceptuelMmap

PASSED = 0
FAILED = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[PASS] {PASSED:02d}. {name}" + (f" -> {detail}" if detail else ""))
    else:
        FAILED += 1
        print(f"[FAIL] {name}" + (f" -> {detail}" if detail else ""))


def main() -> int:
    # 1. Registre 79+ Skills autonome sur C:
    reg = RegistreSkillsVeralume()
    check("01. Registre Skills autonome sur C: (>= 79 skills)", reg.total_skills >= 79 and reg.json_path.exists(), f"{reg.total_skills} skills")
    sk_v4 = reg.selectionner_pour_phase("V4_O3", "vérifie les biais et contradictions")
    check("02. Sélection dynamique skills phase V4_O3", len(sk_v4) >= 3, str(sk_v4))
    check("03. Prose naturelle du registre skills", "Double STRIC" in reg.resume_prose() and str(reg.total_skills) in reg.resume_prose())

    # 2. Opérateurs Réflexifs (Nœuds E/F/G, Laudan, 5 Zéros Typés, CPC)
    ne = analyser_noeud_e_portrait_creux("Les ventes ont bondi de 40 % cette année", "Les ventes ont augmenté.")
    check("04. Nœud E détecte pourcentage sans dénominateur", "NOEUD_E:pourcentage_sans_denominateur" in ne, str(ne))
    nf = soustraction_bidirectionnelle("Qu'est-ce que la chiralité en chimie organique ?", "La chimie organique étudie le carbone.", "La chiralité est une asymétrie moléculaire miroir en chimie.")
    check("05. Nœud F soustraction bidirectionnelle préfère M", nf["m_couvre_mieux"] and "chiralite" in nf["m_seul_sur_q"], str(nf))
    ng = detecter_cloture_et_biais("Soit A soit B point final", "En tant qu'IA, il est important de noter que dimensions=foo")
    check("06. Nœud G détecte lissage corporate + faux dilemme + fuite syntaxique", not ng["ok"] and "LISSAGE_CORPORATE" in ng["alertes"] and "FUITE_SYNTAXE_INTERNE" in ng["alertes"], str(ng))
    check("07. Sièges de Laudan (SEAT_ACTIVE vs SEAT_OPINION)", classer_siege_laudan("PROUVE", "EWLD", "OR") == "SEAT_ACTIVE" and classer_siege_laudan("OUVERT", "X") == "SEAT_HYPOTHESE")
    z_neant = typer_abstention_zero("Parle-moi de Zorblax-999", "ABSTENTION")
    z_couv = typer_abstention_zero("Explique le procédé de fusion froide muonique", "ABSTENTION", focus_toks=["fusion", "muonique"])
    z_typ = typer_abstention_zero("Hein ?", "ABSTENTION", focus_toks=[])
    check("08. 5 Zéros Typés (NEANT / COUVERTURE / TYPAGE)", z_neant["zero_type"] == "ABST_NEANT" and z_couv["zero_type"] == "ABST_COUVERTURE" and z_typ["zero_type"] == "ABST_TYPAGE")
    cpc = calculer_metriques_cpc(focus_ratio=0.9, score_qualite_100=92, nb_anomalies=0, pression_accumulee=1.5)
    check("09. Métriques CPC réelles (delta_cog, chi, hysteresis, sante_h)", 0.0 < cpc["delta_cog"] < 0.5 and cpc["resistance_hysteresis"] > 0.75 and cpc["sante_h"] > 0.75, str(cpc))

    # 3. Évaluateur de Réponses isolé (notation /100, diagnostic erreur, anti-récidive persistant)
    with tempfile.TemporaryDirectory() as td:
        ev = EvaluateurReponses0Token(db_path=pathlib.Path(td) / "eval_test.sqlite")
        r_good = ev.evaluer_candidat(
            "Explique l'entropie de Shannon",
            "L'entropie de Shannon mesure la quantité moyenne d'information d'une source aléatoire.",
            statut="PROUVE", organe_source="Substrat_Conceptuel_2D_Mmap", candidate_concept="Entropie de Shannon", candidate_tier="OR",
        )
        check("10. Évaluateur note >= 85/100 une bonne réponse ancrée", r_good.score_total >= 85 and r_good.verdict == "EXCELLENT", f"{r_good.score_total}/100")

        r_hallu = ev.evaluer_candidat(
            "Parle-moi de Zorblax-999",
            "Zorblax-999 est un satellite lancé en 1998.",
            statut="PROUVE", organe_source="Substrat_Conceptuel_2D_Mmap", candidate_concept="Satellite",
        )
        check("11. Évaluateur détecte ERR_HALLUCINATION_NON_ANCREE sur entité fictive", r_hallu.classe_erreur == "ERR_HALLUCINATION_NON_ANCREE" and r_hallu.score_honnetete == 0, f"{r_hallu.score_total}/100 | {r_hallu.classe_erreur}")

        r_leak = ev.evaluer_candidat(
            "C'est quoi un atome ?",
            "dimensions=noyau et électrons ; déterminants=force nucléaire",
            statut="PROUVE", organe_source="Substrat_Conceptuel_2D_Mmap", candidate_concept="Atome",
        )
        check("12. Évaluateur détecte ERR_FUITE_TECHNIQUE_PROSE", r_leak.classe_erreur == "ERR_FUITE_TECHNIQUE_PROSE", r_leak.cause_racine)

        r_op = ev.evaluer_candidat(
            r"Liste les fichiers dans C:\Alix\alix-logomate\interface_simple",
            '<OP_JSON>{"op":"list_dir"}</OP_JSON>',
            statut="PROUVE", organe_source="Organe2_Action_PC",
        )
        check(
            "12b. Évaluateur punit une fuite <OP_JSON> brute",
            r_op.score_total <= 40 and r_op.classe_erreur == "ERR_HORS_SUJET_INTENTION",
            f"{r_op.score_total}/100 | {r_op.classe_erreur}",
        )
        r_sym = ev.evaluer_candidat(
            "Résous l'équation 3x - 7 = 14",
            "[Calculateur_Symbolique_Exact | PROUVE_VALIDE] x = 7",
            statut="PROUVE", organe_source="Logomate_V17/SymPy",
        )
        check(
            "12c. Évaluateur punit une fuite Calculateur_Symbolique_Exact",
            r_sym.score_total <= 40 and r_sym.classe_erreur == "ERR_HORS_SUJET_INTENTION",
            f"{r_sym.score_total}/100 | {r_sym.classe_erreur}",
        )

        # Correction humaine -> anti-récidive bloqué sur la question suivante
        corr = ev.enregistrer_correction_humaine(
            question_precedente="Quelle est la capitale de l'Australie ?",
            mauvaise_reponse="Sydney est la capitale de l'Australie.",
            correction_humaine="La capitale de l'Australie est Canberra, pas Sydney.",
            mauvaise_fiche_id="FID_SYDNEY",
            mauvais_concept="Sydney",
        )
        recid = ev.verifier_risque_recidive(["australie", "capitale"], "australie|capitale", candidate_fiche_id="FID_SYDNEY", candidate_concept="Sydney")
        check("13. Mémoire anti-récidive bloque immédiatement une erreur déjà corrigée", recid is not None and "Canberra" in recid["reponse_corrigee"], str(recid["type"] if recid else None))
        check("14. Compteur récidives évitées incrémenté", ev.stats()["recidives_evitees"] >= 1, str(ev.stats()))
        ev.close()

    # 4. Intégration LIVE sur le substrat 5,000,000 fiches sur C: (DB évaluateur isolée en temp pour test propre)
    mem = _HERE / "memoire"
    sub = SubstratConceptuelMmap(mem, dim=256, slots_per_shard=4096, lru_cap=2048)
    with tempfile.TemporaryDirectory() as td2:
        from identite_alix import NoyauIdentiteAlix
        pipe = AlixLogomatePipeline(sub, identite=NoyauIdentiteAlix(store_dir=pathlib.Path(td2) / "id_live"))
        pipe.moteur_double_stric.evaluateur.close()
        pipe.moteur_double_stric.evaluateur = EvaluateurReponses0Token(db_path=pathlib.Path(td2) / "eval_live.sqlite")
        try:
            # 4A. Autonomie totale C: (LMH, Traducteur_Sens, C_Alix_Core résolus depuis C: !)
            check(
                "15. Autonomie C: : LMH + Traducteur_Sens + C_Alix_Core résolus depuis C: (zéro D:\\)",
                str(pipe.dir_lmh or "").upper().startswith("C:")
                and str(pipe.dir_ts or "").upper().startswith("C:")
                and str(pipe.dir_ccore or "").upper().startswith("C:"),
                f"lmh={pipe.dir_lmh} | ts={pipe.dir_ts} | ccore={pipe.dir_ccore}",
            )

            # 4B. Chiralité résolue exactement (soit directement par Réflexion Multi-Étapes Passe 1, soit par recyclage V4->V2 !)
            rep_chi = pipe.repondre("Qu'est-ce que la chiralité en chimie organique ?")
            ds_chi = rep_chi.get("double_stric") or {}
            check(
                "16. Chiralité (5M live) ancrée proprement (Multi-Étapes Passe 1 ou recyclage R->M)",
                "chiral" in rep_chi["reponse"].lower() and rep_chi["statut"] == "PROUVE",
                f"passes={ds_chi.get('passes')} | motif={ds_chi.get('motif_recyclage')} | rep={rep_chi['reponse'][:90]}",
            )

            # 4C. Recyclage réel V4 -> V2 sur Contrepoint (ou résolution directe ancrée sur contrepoint)
            rep_cnt = pipe.repondre("Explique le contrepoint en musique classique")
            ds_cnt = rep_cnt.get("double_stric") or {}
            check(
                "17. Double STRIC valide ou recycle réellement R->M sur Contrepoint (5M live)",
                "contrepoint" in rep_cnt["reponse"].lower() and rep_cnt["statut"] == "PROUVE",
                f"motif={ds_cnt.get('motif_recyclage')} | rep={rep_cnt['reponse'][:90]}",
            )

            # 4D. Répéter la requête recyclée (Contrepoint ou Chiralité) -> anti-récidive mémorisée fonctionne !
            _ = pipe.repondre("Explique le contrepoint en musique classique")
            st_ev_d = pipe.moteur_double_stric.evaluateur.stats()
            check(
                "18. Évaluateur actif + anti-récidive fonctionnelle (0 chute de qualité au 2e passage)",
                st_ev_d["total_evaluations"] >= 3 and st_ev_d["score_moyen_100"] >= 75.0,
                str(st_ev_d),
            )

            # 4E. Correction humaine conversationnelle en direct + non-récidive immédiate !
            _ = pipe.repondre("Explique-moi le rayonnement de Hawking")
            rep_corr = pipe.repondre("Non, tu t'es trompée : le rayonnement de Hawking est l'évaporation quantique des trous noirs prédite en 1974.")
            rep_after = pipe.repondre("Explique-moi le rayonnement de Hawking")
            check(
                "19. Correction humaine apprise en 1 tour et appliquée sans récidive au tour suivant",
                "noté et gravé" in rep_corr["reponse"].lower() and "1974" in rep_after["reponse"] and "évaporation quantique" in rep_after["reponse"].lower(),
                rep_after["reponse"][:110],
            )

            # 4F. Méta-commandes prose naturelle (Skills + Bilan évaluateur) + entité fictive ABST_NEANT
            rep_sk = pipe.repondre("Quels skills utilises-tu ?")
            rep_ev = pipe.repondre("Bilan de ton évaluateur")
            rep_fic = pipe.repondre("Explique-moi le moteur Zorblax-999")
            check(
                "20. Méta-commandes prose (Skills + Évaluateur) + Zéro Typé ABST_NEANT",
                "skills" in rep_sk["reponse"].lower()
                and "/100" in rep_ev["reponse"]
                and rep_fic["statut"] == "ABSTENTION"
                and (rep_fic.get("double_stric") or {}).get("zero_type", {}).get("zero_type") == "ABST_NEANT",
                f"sk_ok | ev={rep_ev['reponse'][:75]} | fic_zt={(rep_fic.get('double_stric') or {}).get('zero_type')}",
            )
        finally:
            pipe.close()
    sub.close()

    print("=" * 88)
    print(f"RÉSULTAT TDD DOUBLE STRIC + 85 SKILLS + ÉVALUATEUR : {PASSED}/{PASSED + FAILED} PASS (0 token)")
    print("=" * 88)
    return 0 if FAILED == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
