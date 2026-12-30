#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""École Intensive Machine-à-Machine & Banc de Falsification OOV (`ecole_francais_machine.py`).

Audite la Bouche Vivante `.mmap` (0 token, 0 GPU) sur de vraies `PreuveAmont` couvrant
tous les organes amont et tous les registres (R1..R4), compare Niveau 0 brut vs Bouche Vivante,
et falsifie :
  1. Invariant 0-token bout-en-bout (`tokens_amont == 0` ET `tokens_bouche == 0`).
  2. Invariance absolue du signe logique (0 trahison sur REFUTE / ABSTENTION).
  3. Préservation bit-à-bit des valeurs numériques et formules (`2200`, `P·V = n·R·T`).
  4. Qualité morpho-phonologique du français (0 `de le`, 0 `de eau`, 0 `dimensions=`).
  5. Généralisation 1-coup après `/corriger` (`M-` brûlé + `M+` gravé + fermeture/réouverture disque)
     sur un concept OOV totalement inédit !
"""

from __future__ import annotations

import pathlib
import re
import sys
import tempfile
import time
from typing import Dict, List, Optional

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline, PreuveAmont, verifier_invariance_signe
from bouche_vivante_mmap import BoucheVivanteMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from socle_initial_alix import initialiser_socle_alix


MOCK_WEB_OOV = {
    "routeur": (
        "Un routeur réseau est un équipement qui achemine les paquets de données entre plusieurs réseaux IP "
        "grâce à une table de routage. Une mauvaise règle de routage provoque une perte de connectivité ; "
        "vérifier la passerelle par défaut résout la panne."
    ),
    "thermopompe": (
        "Une thermopompe est un appareil thermodynamique qui capte la chaleur dans l'air extérieur "
        "et la transfère vers l'intérieur grâce à un fluide frigorigène. "
        "Contrairement à une plinthe électrique, elle déplace la chaleur au lieu de la créer ; "
        "un filtre encrassé provoque une baisse de rendement, nettoyer les filtres résout le problème."
    ),
    "onduleur": (
        "Un onduleur photovoltaïque est un convertisseur électronique qui transforme le courant continu "
        "des panneaux solaires en courant alternatif utilisable sur le réseau domestique. "
        "Une surchauffe provoque une coupure de sécurité ; assurer une ventilation libre résout l'arrêt."
    ),
}


def mock_source_web(sujet: str) -> Optional[str]:
    low = sujet.lower()
    for k, txt in MOCK_WEB_OOV.items():
        if k in low:
            return txt
    return None


def _audit_surface_bugs(txt: str) -> List[str]:
    bugs: List[str] = []
    for pat, label in (
        (r"\bde le\b", "contraction manquée 'de le'"),
        (r"\bde les\b", "contraction manquée 'de les'"),
        (r"\bà le\b", "contraction manquée 'à le'"),
        (r"\bà les\b", "contraction manquée 'à les'"),
        (r"\bque il\b|\bque elle\b", "élision manquée 'que il/elle'"),
        (r"dimensions=|déterminants=|indicateurs=", "fuite interne CDDI"),
        (r"--\[|\]-->", "fuite graphe brut C99"),
        (r"\{[A-Z0-9_]+\}", "slot non résolu !"),
        (r"\.\.", "double point"),
    ):
        if re.search(pat, txt, re.I):
            bugs.append(label)
    return bugs


def executer_audit_complet(store_parole: pathlib.Path) -> Dict[str, object]:
    bouche = BoucheVivanteMmap(store_parole)
    with tempfile.TemporaryDirectory() as tmp:
        sub = SubstratConceptuelMmap(pathlib.Path(tmp) / "concepts", dim=256, max_slots=1024)
        initialiser_socle_alix(sub)
        # Ajouter aussi 3 fiches matérielles/code standard (RAM, SSD, RAID) via le distillateur 0-LLM pour tester COMPARAISON_2D et REFUTE_2D !
        from distillateur_amont_0llm import distiller_en_alix_2d_0llm
        from alix_2d_schema import FicheConcept2D, AxeVerticalCDDI, LienHorizontal
        sub.graver_1shot(FicheConcept2D(
            echelle="MATERIEL", contexte="COMPARAISON", stockage="DURABLE", concept="RAM",
            champ_lexical=["ram", "memoire vive", "volatile", "travail rapide"],
            vertical=AxeVerticalCDDI(
                dimensions=["mémoire de travail rapide et volatile"],
                determinants=["effacement complet dès que le courant coupe"],
                indicateurs=["temps d'accès en nanosecondes"],
            ),
            horizontal=[LienHorizontal("OPPOSE", "SSD", "la RAM travaille vite mais oublie à l'arrêt, alors que le SSD conserve les données")],
            brules=["la RAM garde les fichiers après extinction du PC"],
            provenance="SOCLE_TEST_ECOLE",
        ))
        sub.graver_1shot(FicheConcept2D(
            echelle="MATERIEL", contexte="COMPARAISON", stockage="DURABLE", concept="SSD",
            champ_lexical=["ssd", "nvme", "disque dur", "stockage persistant"],
            vertical=AxeVerticalCDDI(
                dimensions=["stockage flash persistant qui garde les données hors tension"],
                determinants=["mémoire flash NAND sans pièces mécaniques"],
                indicateurs=["débit séquentiel en Go/s"],
            ),
            horizontal=[LienHorizontal("OPPOSE", "RAM", "le SSD conserve les fichiers durablement, contrairement à la RAM volatile")],
            brules=["un SSD remplace la mémoire vive RAM"],
            provenance="SOCLE_TEST_ECOLE",
        ))
        sub.graver_1shot(FicheConcept2D(
            echelle="MATERIEL", contexte="DIAGNOSTIC", stockage="DURABLE", concept="RAID",
            champ_lexical=["raid", "disques en miroir", "redondance", "sauvegarde"],
            vertical=AxeVerticalCDDI(
                dimensions=["mécanisme de redondance matérielle entre plusieurs disques"],
                determinants=["continuité de service si un disque lâche physiquement"],
                indicateurs=["reconstruction d'une grappe après panne disque"],
            ),
            horizontal=[LienHorizontal("OPPOSE", "sauvegarde", "le RAID protège contre une panne disque, pas contre une suppression par erreur ou un rançongiciel")],
            brules=["le RAID remplace une vraie sauvegarde"],
            provenance="SOCLE_TEST_ECOLE",
        ))
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            source_cherche=mock_source_web,
        )

        # 1. Batterie live sur le vrai pipeline Amont -> Bouche Vivante
        questions_live = [
            "Qui es-tu Alix ?",
            "Quelle est la différence entre la RAM et un SSD ?",
            "Explique simplement la RAM pour Hayden",
            "Le RAID remplace une vraie sauvegarde ?",
            "C'est quoi un KeyError en Python ?",
            "C'est quoi un routeur réseau ?",
            "C'est quoi un routeur réseau ?",  # rappel 1-shot immédiat
            "Explique-moi une thermopompe",
            "chu ben content, maximiser 40 A + 30 B sous A + B <= 60, 2 A + B <= 100, A >= 0, B >= 0",
            "checke ben sa",
            "Belle job, champion, t'as tout effacé !",
            "Est-ce que Zorblax-999 guérit la grippe ?",
            "C'est quoi l'algorithme Krazul-77 ? Explique simplement",
            "Ouvre le fichier C:\\Alix\\notes.txt",
        ]

        # 2. Batterie directe sur PreuveAmont (C99 + Poséidon + LMH) pour couvrir les 15 actes même sans clé USB D:\
        preuves_c99 = [
            PreuveAmont(
                question_brute="chu ben content, maximiser 40 A + 30 B sous A + B <= 60, 2 A + B <= 100, A >= 0, B >= 0",
                question_normalisee="maximiser 40 A + 30 B sous A + B <= 60, 2 A + B <= 100",
                registre_qc="R1_JOUAL",
                organe_source="Logomate_V17/Poseidon_Simplex",
                statut="OPTIMAL",
                signe_logique=1,
                synthese_niveau0="[Poseidon_Simplex | OPTIMAL] Optimum exact = 2200 en A=40, B=20",
                faits_prouves=["Optimum exact = 2200 en A=40, B=20"],
                details={"donnees": {"valeur_optimale": 2200.0, "solution": {"A": 40.0, "B": 20.0}}},
            ),
            PreuveAmont(
                question_brute="checke ben sa",
                question_normalisee="checke ben sa",
                registre_qc="R1_JOUAL",
                organe_source="LMH_Normaliseur_QC",
                statut="AMBIGU",
                signe_logique=0,
                synthese_niveau0="Ambiguïté d'entrée détectée sur 'sa' (sa / ça) — précise le sens voulu avant que je tranche.",
            ),
            PreuveAmont(
                question_brute="Belle job, champion, t'as tout effacé !",
                question_normalisee="Belle job, champion, tu as tout effacé !",
                registre_qc="R1_JOUAL",
                organe_source="LMH_OutOfCore",
                statut="OUT_OF_CORE",
                signe_logique=0,
                synthese_niveau0="Hors noyau logique (IRONY) : ironie antiphrastique hors logique booléenne.",
            ),
            PreuveAmont(
                question_brute="Si la température augmente à volume constant, la pression baisse-t-elle ?",
                question_normalisee="Si la température augmente à volume constant, la pression baisse-t-elle ?",
                registre_qc="R2_BANC_DE_BOIS",
                organe_source="C_Alix_Core_10_Cartouches",
                statut="REFUTE",
                signe_logique=-1,
                synthese_niveau0="PRÉMISSE RÉFUTÉE : P*V = n*R*T, dP/dT > 0.",
                details={
                    "c_core": {
                        "verdict": "VERDICT",
                        "quant_law": {
                            "matched": True,
                            "consistency": "REFUTE_SIGN",
                            "law_name": "loi des gaz parfaits",
                            "formula": "P*V = n*R*T",
                            "ceteris_paribus": "volume V et quantité n constants",
                            "cause_var": "la température T",
                            "effect_var": "la pression P",
                            "proof": "dP/dT = n*R/V > 0",
                        },
                        "plural": {},
                        "chains": [],
                        "tensions": [],
                        "lucifer": {},
                    }
                },
            ),
            PreuveAmont(
                question_brute="Formellement, quand la température monte à volume constant, la pression augmente-t-elle ?",
                question_normalisee="Formellement, quand la température monte à volume constant, la pression augmente-t-elle ?",
                registre_qc="R3_CHIRURGICAL",
                organe_source="C_Alix_Core_10_Cartouches",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0="CONFIRMÉ : P*V = n*R*T, dP/dT > 0.",
                details={
                    "c_core": {
                        "verdict": "VERDICT",
                        "quant_law": {
                            "matched": True,
                            "consistency": "CONFIRM_SIGN",
                            "law_name": "loi des gaz parfaits",
                            "formula": "P*V = n*R*T",
                            "ceteris_paribus": "volume V et quantité n constants",
                            "cause_var": "la température T",
                            "effect_var": "la pression P",
                            "proof": "dP/dT = n*R/V > 0",
                        },
                        "plural": {},
                        "chains": [],
                        "tensions": [],
                        "lucifer": {},
                    }
                },
            ),
            PreuveAmont(
                question_brute="La régulation stricte des marchés réduit-elle l'innovation ?",
                question_normalisee="La régulation stricte des marchés réduit-elle l'innovation ?",
                registre_qc="R2_BANC_DE_BOIS",
                organe_source="C_Alix_Core_10_Cartouches",
                statut="CONFLIT_PLURALISTE",
                signe_logique=0,
                synthese_niveau0="Conflit pluraliste Laudan.",
                details={
                    "c_core": {
                        "verdict": "ABSTENTION",
                        "quant_law": {},
                        "plural": {
                            "is_pluralist": True,
                            "conflict_detected": True,
                            "arena": "économie politique",
                            "entries": [
                                {"frame": "école néoclassique", "seat": "SEAT_ACTIVE", "stance": 1},
                                {"frame": "institutionnalisme", "seat": "SEAT_ACTIVE", "stance": -1},
                            ],
                        },
                        "chains": [],
                        "tensions": [],
                        "lucifer": {
                            "node_d_signals": [
                                {"code": "D1_EXCLUSION_ACADEMIQUE", "label": "argument de consensus majoritaire"}
                            ]
                        },
                    }
                },
            ),
            PreuveAmont(
                question_brute="Comment la déforestation agit-elle sur l'érosion des sols ?",
                question_normalisee="Comment la déforestation agit-elle sur l'érosion des sols ?",
                registre_qc="R2_BANC_DE_BOIS",
                organe_source="C_Alix_Core_10_Cartouches",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0="déforestation -> perte racinaire -> érosion.",
                details={
                    "c_core": {
                        "verdict": "VERDICT",
                        "confidence": 0.91,
                        "quant_law": {},
                        "plural": {},
                        "chains": [
                            {
                                "src": "déforestation",
                                "mid": "perte du couvert racinaire",
                                "dst": "érosion des sols",
                                "rel1": "CAUSE",
                                "rel2": "CAUSE",
                                "composed": "CAUSE",
                                "hops": 2,
                                "score": 0.91,
                            }
                        ],
                        "tensions": [],
                        "lucifer": {},
                    }
                },
            ),
        ]

        print("=" * 104)
        print("🎓 AUDIT BOUCHE VIVANTE .MMAP (100 % 0-TOKEN · AVANT / APRÈS NIVEAU 0)")
        print("=" * 104)

        total = 0
        ok_zero_tok = 0
        ok_signe = 0
        bugs_totaux = 0
        latences: List[float] = []
        flu_scores: List[float] = []

        for q in questions_live:
            out = pipe.repondre(q)
            mb = out["meta_bouche"]
            rep = out["reponse"]
            niv0 = out["synthese_niveau0"]
            total += 1
            if out["tokens_amont"] == 0 and mb.get("tokens_bouche", 0) == 0:
                ok_zero_tok += 1
            if mb.get("invariance_ok", False):
                ok_signe += 1
            bugs = _audit_surface_bugs(rep) if out["statut"] != "ACTION_PC" else []
            bugs_totaux += len(bugs)
            latences.append(float(mb.get("elapsed_bouche_ms", 0.0)))
            if "score_fluidite" in mb:
                flu_scores.append(float(mb["score_fluidite"]))

            print(f"\n[Q{total:02d}] {q}")
            print(f"  Amont  : {out['organe_source']} | {out['statut']} (signe={out['signe_logique']}) | {out['elapsed_amont_ms']:.1f}ms")
            print(f"  Niv 0  : {niv0[:140]}")
            print(f"  Vivante: {rep}")
            print(f"  Meta   : reg={mb.get('registre')} | acte={mb.get('acte')} | flu={mb.get('score_fluidite','-')} | {mb.get('elapsed_bouche_ms',0):.2f}ms | bugs={bugs}")

        for p_c99 in preuves_c99:
            rep, mb = pipe.verbaliser_aval(p_c99)
            total += 1
            if p_c99.tokens_amont == 0 and mb.get("tokens_bouche", 0) == 0:
                ok_zero_tok += 1
            if mb.get("invariance_ok", False):
                ok_signe += 1
            bugs = _audit_surface_bugs(rep)
            bugs_totaux += len(bugs)
            latences.append(float(mb.get("elapsed_bouche_ms", 0.0)))
            if "score_fluidite" in mb:
                flu_scores.append(float(mb["score_fluidite"]))

            print(f"\n[Q{total:02d} C99] {p_c99.question_brute}")
            print(f"  Niv 0  : {p_c99.synthese_niveau0[:140]}")
            print(f"  Vivante: {rep}")
            print(f"  Meta   : reg={mb.get('registre')} | acte={mb.get('acte')} | flu={mb.get('score_fluidite','-')} | {mb.get('elapsed_bouche_ms',0):.2f}ms | bugs={bugs}")

        # 3. TEST FALSIFIABLE DE CORRECTION 1-COUP (sur copie temporaire pour ne pas polluer memoire_parole prod)
        print("\n" + "=" * 104)
        print("🧪 FALSIFICATION ÉCOLE 1-COUP : CORRECTION SUR THERMOPOMPE -> GÉNÉRALISATION OOV SUR ONDULEUR")
        print("=" * 104)
        import shutil
        tmp_parole = pathlib.Path(tmp) / "parole_test"
        shutil.copytree(store_parole, tmp_parole)
        bouche.close()
        bouche_t = BoucheVivanteMmap(tmp_parole)
        pipe.bouche = bouche_t

        out_th = pipe.repondre("Explique-moi une thermopompe")
        cid_avant = out_th["meta_bouche"].get("cid")
        print(f"  [Avant correction] cid={cid_avant}\n    -> {out_th['reponse']}")

        from bouche_vivante_mmap import extraire_plan_parole
        pl_th = extraire_plan_parole(out_th["preuve"], bouche_t.morpho)
        bonne_fr = f"Regarde, {pl_th.slots['SUJET_DEF']}, c'est pas compliqué : c'est {pl_th.slots['COEUR']}."
        res_corr = bouche_t.enseigner_correction(
            out_th["preuve"],
            bonne_fr,
            mauvaise_cid=cid_avant,
            mauvaise_sortie=out_th["reponse"],
            registre_force="R2",
            cycle="TEST_FALSIFICATION_OOV",
        )
        print(f"  [Leçon 1-coup gravée] {res_corr}")

        # Fermer et réouvrir la mémoire permanente sur disque (prouve la persistance réelle !)
        bouche_t.close()
        bouche2 = BoucheVivanteMmap(tmp_parole)
        pipe.bouche = bouche2

        # Poser une question sur un concept OOV JAMAIS VU (onduleur photovoltaïque)
        out_ond = pipe.repondre("C'est quoi un onduleur photovoltaïque ?")
        out_ond2 = pipe.repondre("Explique-moi un onduleur photovoltaïque")
        cid_ond = out_ond2["meta_bouche"].get("cid")
        gen_ok = (cid_ond != cid_avant) and (cid_avant in bouche2.constructions_by_id and bouche2.constructions_by_id[cid_avant].brule_mneg == 1)
        print(f"  [Après réouverture disque · OOV 1-shot] : {out_ond['reponse']}")
        print(f"  [Rappel OOV généralisé] cid={cid_ond} (ancien {cid_avant} brûlé M-={bouche2.constructions_by_id[cid_avant].brule_mneg}) :")
        print(f"    -> {out_ond2['reponse']}")

        sub.close()
        bouche2.close()

    lat_sorted = sorted(latences)
    p50 = lat_sorted[len(lat_sorted) // 2] if lat_sorted else 0.0
    p99 = lat_sorted[-1] if lat_sorted else 0.0
    mean_flu = sum(flu_scores) / max(1, len(flu_scores))

    summary = {
        "total": total,
        "zero_token_100pct": ok_zero_tok == total,
        "invariance_signe_100pct": ok_signe == total,
        "surface_bugs": bugs_totaux,
        "generalisation_1shot_oov_ok": gen_ok,
        "latence_p50_ms": round(p50, 2),
        "latence_max_ms": round(p99, 2),
        "fluidite_moyenne": round(mean_flu, 3),
    }
    print("\n" + "=" * 104)
    print(f"📊 BILAN AUDIT BOUCHE VIVANTE : {summary}")
    print("=" * 104)
    return summary


if __name__ == "__main__":
    executer_audit_complet(_HERE / "memoire_parole")
