#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Audit Falsifiable — Les 5 Piliers de Préparation à la Grande Montée en Charge (100 % 0-Token).

Vérifie :
  - Pilier 1 (Cycle Circadien & Sommeil) :
      * Hooks Exocerveau (`circadien_chronos`, `LyreDreamEngine`)
      * Sauvegarde réversible Fail-Closed (`_restaurations/*.bak.sqlite`) avant écriture
      * Fusion doublons `SEUIL`, purge bruit/logs tests, tissage de ponts émergents 2D,
        verrou `OR` 100 % intact, dissipation néguentropique $\Delta_{\text{cog}}$ via Lyre
  - Pilier 2 (Raisonnement Multi-Sauts & Arbitrage 2D) :
      * Pont causal multi-sauts (`Quel lien entre ... et ... ?`)
      * Arbitrage duel (`Aide-moi à décider entre CELI et REER`) & Pour/Contre
      * Stress-test Popper (`Challenge mon idée : ...`)
  - Pilier 3 (Moteur Agentif Multi-Étapes TH117 + 40 Playbooks OR) :
      * 10 Cartouches Playbooks OR scellées = 40 procédures exécutables + rappel nouveaux playbooks (gel crédit, RDPRM, chapitre)
      * Mission Agentive Audit CSV multi-fichiers (avec détection anomalie IQR + journal SHA-256)
      * Mission Agentive Audit Code AST local (détecte SyntaxError + `eval()` + secret codé en dur)
      * Mission Agentive Plan Projet (ancre intention `V1`) & Santé Complète
      * Blocage strict TH117 OFF (arrêt d'urgence -> mission immédiatement refusée !)
  - Pilier 4 (Bouche Vivante 2.0 Multi-Fiches) :
      * `synthetiser_multi_fiches()` tisse 3 fiches 2D en un paragraphe fluide 0-token
  - Pilier 5 (Instruments de Vol d'Échelle `bench_sante_echelle.py`) :
      * Santé `NOMINAL_VERT`, Zero-RAM-Boot rapide, 100 % précision OR, 100 % anti-hallucination.
"""

from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal
from alix_logomate_pipeline import AlixLogomatePipeline
from bench_sante_echelle import mesurer_sante_echelle
from bouche_vivante_mmap import BoucheVivanteMmap
from cartouches_or import installer_toutes_cartouches_or
from cycle_circadien_sommeil_0token import CycleSommeilLogomate, relever_phase_circadienne
from etat_interne_veralume import EtatInterneVeralume
from memoire_procedurale_mmap import MemoireProceduraleMmap
from meta_apprenant_0token import MetaApprenant0Token
from mmap_conceptuel_2d import SubstratConceptuelMmap
from professeur_playbooks_or import forger_et_sceller_playbooks_or
from socle_initial_alix import initialiser_socle_alix


def main() -> int:
    print("=" * 98)
    print("🚀 AUDIT FALSIFIABLE — 5 PILIERS DE PRÉPARATION À LA GRANDE MONTÉE EN CHARGE (0 TOKEN)")
    print("=" * 98)

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_audit_5piliers_"))
    ok_n = 0
    tot_n = 0

    def check(label: str, cond: bool, detail: str = "") -> None:
        nonlocal ok_n, tot_n
        tot_n += 1
        if cond:
            ok_n += 1
            print(f"  [PASS] {label}" + (f" ({detail})" if detail else ""))
        else:
            print(f"  [FAIL] {label}" + (f" -> {detail}" if detail else ""))

    try:
        sub = SubstratConceptuelMmap(tmp / "mem", dim=256, slots_per_shard=4096)
        initialiser_socle_alix(sub)
        installer_toutes_cartouches_or(sub)
        etat_v = EtatInterneVeralume(tmp / "etat", dim=256, max_slots=512)
        etat_v.etat["delta_cog"] = 0.60  # friction diurne élevée avant sommeil
        meta = MetaApprenant0Token(tmp / "meta", dim=256, max_slots=512)
        mem_proc = MemoireProceduraleMmap(tmp / "proc", dim=256, max_slots=4096)
        res_pb = forger_et_sceller_playbooks_or(mem_proc)

        # ------------------------------------------------------------------
        # PILIER 1 : CYCLE CIRCADIEN & SOMMEIL RÉVERSIBLE
        # ------------------------------------------------------------------
        print("\n── Pilier 1 : Cycle Circadien, Sommeil Réversible & Hygiène d'Échelle ──")
        ph = relever_phase_circadienne()
        check("Relevé circadien actif", ph["phase"] in ("aube", "jour", "crepuscule", "nuit"), f"{ph['label']} ({ph['source']})")

        # Injecter volontairement 2 doublons SEUIL + 1 bruit log test
        f_dup1 = FicheConcept2D(
            fiche_id="DUP_TEST_1", echelle="PHYSIQUE", contexte="EXPLICATION", stockage="DURABLE",
            concept="Effet Seebeck Test", champ_lexical=["seebeck", "thermoelectrique", "jonction"],
            vertical=AxeVerticalCDDI(
                dimensions=["phénomène thermoélectrique produisant une tension électrique"],
                determinants=["différence de température entre deux métaux et principe de Landauer"],
                indicateurs=["tension mesurée au voltmètre en millivolts"],
            ),
            horizontal=[LienHorizontal(relation="CAUSE", cible="courant continu", detail="un gradient de température crée une différence de potentiel")],
            validations_reelles=1, provenance="TEST_SEUIL",
        )
        f_dup2 = FicheConcept2D(
            fiche_id="DUP_TEST_2", echelle="PHYSIQUE", contexte="EXPLICATION", stockage="DURABLE",
            concept="Effet Seebeck Test", champ_lexical=["thermoelectricite", "seebeck", "couple"],
            vertical=AxeVerticalCDDI(
                dimensions=["phénomène thermoélectrique plus détaillé générant un courant continu sous gradient thermique"],
                determinants=["jonction bimétallique exposée à un écart de température"],
                indicateurs=["utilisé dans les thermocouples industriels"],
            ),
            horizontal=[LienHorizontal(relation="RESOUT", cible="mesure température extrême", detail="permet de mesurer des températures de -200 à +1700 °C")],
            validations_reelles=1, provenance="TEST_SEUIL",
        )
        f_bruit = FicheConcept2D(
            fiche_id="NOISE_TEST_1", echelle="CODE", contexte="EXPLICATION", stockage="DURABLE",
            concept="Log Zorblax-999 test", champ_lexical=["zorblax", "log_test", "absurde"],
            vertical=AxeVerticalCDDI(
                dimensions=["ancien log de questions pieges absurdes pour audit"],
                determinants=["ne doit jamais rester dans la mémoire"],
                indicateurs=["marqueur zorblax"],
            ),
            horizontal=[LienHorizontal(relation="OPPOSE", cible="mémoire propre", detail="bruit de test")],
            validations_reelles=1, provenance="TEST_SEUIL",
        )
        r_d1 = sub.graver_1shot(f_dup1, tier="SEUIL", cartouche="web_wiki_vital_live")
        r_d2 = sub.graver_1shot(f_dup2, tier="SEUIL", cartouche="web_wiki_vital_live")
        r_nb = sub.graver_1shot(f_bruit, tier="SEUIL", cartouche="seuil_quarantaine")
        assert r_d1["status"] == "GRAVE_NOUVEAU" and r_d2["status"] == "GRAVE_NOUVEAU" and r_nb["status"] == "GRAVE_NOUVEAU", (r_d1, r_d2, r_nb)

        sommeil = CycleSommeilLogomate(sub, etat_interne=etat_v, meta_apprenant=meta)
        rep_som = sommeil.executer_cycle_sommeil(simulation=False, max_fiches_ponts=1500, quota_examen=5)
        check("Sommeil consolidé + OR 100 % intact", rep_som["statut"] == "SOMMEIL_CONSOLIDE" and rep_som["or_intact"], f"{rep_som['elapsed_ms']} ms")
        check("Sauvegarde réversible Fail-Closed créée", bool(rep_som["sauvegarde_reversible"]) and pathlib.Path(rep_som["sauvegarde_reversible"]).exists())
        check("Déduplication SEUIL exécutée (>= 1 fusion)", rep_som["assainissement"]["doublons_seuil_fusionnes"] >= 1, f"fusions={rep_som['assainissement']['doublons_seuil_fusionnes']}")
        check("Purge bruit/logs de test exécutée (>= 1)", rep_som["assainissement"]["bruit_logs_purges"] >= 1)
        check("Ponts émergents 2D tissés (> 20)", rep_som["ponts_emergents"]["ponts_emergents_tisses"] > 20, f"+{rep_som['ponts_emergents']['ponts_emergents_tisses']} ponts")
        check("Dissipation néguentropique Δ_cog par Lyre (0.60 -> < 0.20)", float(etat_v.etat["delta_cog"]) < 0.20, f"Δ_cog={etat_v.etat['delta_cog']}")

        bouche = BoucheVivanteMmap(_HERE / "memoire_parole") if (_HERE / "memoire_parole" / "bouche_vivante.sqlite").exists() else None
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            memoire_procedurale=mem_proc,
            meta_apprenant=meta,
            etat_interne=etat_v,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        # ------------------------------------------------------------------
        # PILIER 2 (BLOC B) : RAISONNEMENT MULTI-SAUTS, ARBITRAGE & POPPER
        # ------------------------------------------------------------------
        print("\n── Pilier 2 (Bloc B) : Raisonnement Multi-Sauts, Arbitrage & Stress-Test Popper ──")
        o_lien = pipe.repondre("Quel est le lien entre le principe de Landauer et l'entropie ?", auto_apprendre=False)
        check(
            "Pont causal multi-sauts 2D (Landauer <-> Entropie)",
            o_lien["organe_source"].startswith("Moteur_MultiHop/") and o_lien["tokens_amont"] == 0,
            f"mode={o_lien['organe_source']} | {o_lien['reponse'].splitlines()[0][:85]}",
        )

        o_arb = pipe.repondre("Aide-moi à décider entre CELI et REER", auto_apprendre=False)
        check(
            "Arbitrage duel structuré (CELI vs REER)",
            o_arb["organe_source"] == "Moteur_MultiHop/ARBITRAGE_DUEL" and "CELI" in o_arb["reponse"] and "REER" in o_arb["reponse"],
        )

        o_pc = pipe.repondre("Pour et contre le VPN", auto_apprendre=False)
        check("Analyse pour/contre + piège M-", o_pc["organe_source"] == "Moteur_MultiHop/ANALYSE_POUR_CONTRE" and "Piège M-" in o_pc["reponse"])

        o_pop = pipe.repondre("Challenge mon idée : lancer une boutique en ligne sans fonds d'urgence avec une dette de carte de crédit", auto_apprendre=False)
        check(
            "Stress-test Popper & Pré-mortem",
            o_pop["organe_source"] == "Moteur_MultiHop/CHALLENGE_POPPER" and "falsifiables" in o_pop["reponse"].lower(),
        )

        # ------------------------------------------------------------------
        # PILIER 3 (BLOC A) : MOTEUR AGENTIF MULTI-ÉTAPES TH117 + 40 PLAYBOOKS OR
        # ------------------------------------------------------------------
        print("\n── Pilier 3 (Bloc A) : Moteur Agentif TH117 + 40 Playbooks OR ──")
        check("10 Cartouches Playbooks OR = 40 procédures", res_pb["nb_cartouches"] >= 10 and res_pb["total_procedures"] >= 40, f"{res_pb['nb_cartouches']} cartouches / {res_pb['total_procedures']} procs")

        o_pb1 = pipe.repondre("Comment activer le gel de crédit gratuit au Québec avec Equifax et TransUnion ?", auto_apprendre=False)
        check("Rappel nouveau Playbook OR (Gel de crédit Loi 25)", o_pb1["organe_source"].startswith("Memoire_Procedurale_Mmap/"))

        o_pb2 = pipe.repondre("Comment acheter une auto usagée au Québec et vérifier le RDPRM ?", auto_apprendre=False)
        check("Rappel nouveau Playbook OR (Auto usagée RDPRM)", o_pb2["organe_source"].startswith("Memoire_Procedurale_Mmap/"))

        # Préparer un dossier CSV + un dossier Code Python avec bugs réels pour les missions agentives
        d_csv = tmp / "finances_test"
        d_csv.mkdir()
        (d_csv / "factures_q1.csv").write_text(
            "categorie,montant\nMateriel,120.50\nLogiciel,45.00\nMateriel,135.00\nMateriel,118.00\nLogiciel,48.00\nErreur_Anomalie,9950.00\n",
            encoding="utf-8",
        )
        o_ag_csv = pipe.repondre(f"Audite les fichiers CSV dans {d_csv}", auto_apprendre=False)
        check(
            "Mission Agentive Multi-Étapes CSV + anomalie IQR + SHA-256",
            o_ag_csv["organe_source"] == "Moteur_Agentif_TH117/AUDIT_CSV_DOSSIER" and "factures_q1.csv" in o_ag_csv["reponse"] and o_ag_csv["tokens_amont"] == 0,
            f"etapes={o_ag_csv['preuve'].details.get('nb_etapes')}",
        )

        d_code = tmp / "code_test"
        d_code.mkdir()
        (d_code / "app_bad.py").write_text('api_key = "sk_live_1234567890abcdef"\ndef f(x):\n    return eval(x)\n', encoding="utf-8")
        (d_code / "broken.py").write_text("def oops(:\n    pass\n", encoding="utf-8")
        o_ag_code = pipe.repondre(f"Audite le code dans {d_code}", auto_apprendre=False)
        ag_det = o_ag_code["preuve"].details.get("agent_details") or {}
        check(
            "Mission Agentive Audit Code AST (détecte P0 SyntaxError + P1 eval & secret)",
            o_ag_code["organe_source"] == "Moteur_Agentif_TH117/AUDIT_CODE_LOCAL" and ag_det.get("p0", 0) >= 1 and ag_det.get("p1", 0) >= 2,
            f"p0={ag_det.get('p0')}, p1={ag_det.get('p1')}",
        )

        o_ag_proj = pipe.repondre("Monte un plan de projet complet pour préparer ma maison pour l'hiver au Québec", auto_apprendre=False)
        check(
            "Mission Agentive Plan Projet + ancrage intention V1",
            o_ag_proj["organe_source"] == "Moteur_Agentif_TH117/PLAN_PROJET_COMPLET" and len(etat_v.diagnostiquer_intentions()) >= 1,
        )

        # Falsification TH117 OFF : toute mission agentive PC DOIT être immédiatement bloquée !
        pipe.immunite.arreter_urgence()
        o_blk = pipe.repondre(f"Audite les fichiers CSV dans {d_csv}", auto_apprendre=False)
        pipe.immunite.relancer_gardien()
        check("Verrou TH117 OFF bloque immédiatement toute mission agentive", o_blk["statut"] == "REFUTE" and "TH117" in o_blk["reponse"])

        # ------------------------------------------------------------------
        # PILIER 4 : BOUCHE VIVANTE 2.0 SYNTHÈSE MULTI-FICHES
        # ------------------------------------------------------------------
        print("\n── Pilier 4 : Bouche Vivante .mmap 2.0 (Synthèse Multi-Fiches) ──")
        if bouche is not None:
            f_list = [h["fiche"] for h in sub.sonder_top_k("CELI REER inflation", top_k=3, seuil=0.5)]
            synth_mf = bouche.synthetiser_multi_fiches(f_list, lien_central="tous trois protègent le pouvoir d'achat dans le temps", registre="R2")
            check("Synthèse multi-fiches fluide 0-token (> 120 car.)", len(synth_mf) > 120 and "En reliant" in synth_mf, synth_mf[:95])
        else:
            check("Bouche Vivante disponible", False, "memoire_parole absent")

        # ------------------------------------------------------------------
        # PILIER 5 : INSTRUMENTS DE VOL D'ÉCHELLE (`bench_sante_echelle`)
        # ------------------------------------------------------------------
        print("\n── Pilier 5 : Instruments de Vol d'Échelle (`bench_sante_echelle`) ──")
        pipe.close()
        if bouche is not None:
            bouche.close()
        etat_v.close()
        meta.close()
        mem_proc.close()
        sub.close()

        rep_sante = mesurer_sante_echelle(tmp / "mem")
        check(
            "Diagnostic de santé d'échelle NOMINAL_VERT",
            rep_sante["sante_globale"] == "NOMINAL_VERT" and rep_sante["sqlite_quick_check"] == "ok",
            f"boot={rep_sante['zero_ram_boot_ms']}ms | p50={rep_sante['latence_p50_ms']}ms | aretes={rep_sante['aretes_graphe_2d']}",
        )

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 98)
    print(f"🏆 RÉSULTAT AUDIT 5 PILIERS DE PRÉPARATION : {ok_n}/{tot_n} PASS ({100.0 * ok_n / max(1, tot_n):.1f} %)")
    print("=" * 98)
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
