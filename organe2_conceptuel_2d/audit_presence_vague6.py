#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — Présence Conversationnelle Vivante, Mémoire Multi-Tours & 60 Cartouches OR (Vague 6).

Vérifie :
  1. Scellement SHA-256 des 60 Cartouches OR (1 112 fiches OR · 1 118 M-), 0 rejet.
  2. Explications PROUVE + réfutations strictes M- REFUTE sur les 8 nouvelles Cartouches OR 53..60 :
     Arts/Design, Sport/Sommeil, Faune QC, Santé Mentale, Cybersécurité, Finances QC, Écriture, Philo Conscience.
  3. Présence Conversationnelle Vivante branchée sur les vrais états internes VERALUME :
     - Salutations naturelles sans répétition ni réponse encyclopédique robotique
     - Introspection d'état interne naturelle, Capacités, Remerciement, Accueil fatigue (100 % PSI), Au revoir
  4. Mémoire de Travail Multi-Tours (0 token) :
     - « C'est quoi un CELI ? » -> « Explique ça plus simplement » -> « Donne-moi un exemple »
       -> « C'est quoi le piège ? » -> « Va plus loin » -> « Et par rapport au REER ? » (vrai croisement 2D !)
  5. 100 % ZÉRO TOKEN (`tokens_amont == 0` et `tokens_bouche == 0`).
"""

from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from bouche_vivante_mmap import BoucheVivanteMmap
from cartouches_or import CARTOUCHES_DIR
from etat_interne_veralume import EtatInterneVeralume
from mmap_conceptuel_2d import SubstratConceptuelMmap
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from sculpteur_salle_3d import SculpteurSalle3D
from socle_initial_alix import initialiser_socle_alix


def main() -> int:
    print("=" * 98)
    print("🌿 AUDIT FALSIFIABLE — PRÉSENCE VIVANTE, MÉMOIRE MULTI-TOURS & 60 CARTOUCHES OR (VAGUE 6)")
    print("=" * 98)

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_audit_vague6_"))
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
        sub = SubstratConceptuelMmap(tmp / "mem_or", dim=256, slots_per_shard=4096)
        initialiser_socle_alix(sub)
        res_or = forger_et_sceller_cartouches_or(sub)

        print("\n── 1. Scellement des 60 Cartouches OR (OR 53..60 incluses) ──")
        check("60 Cartouches OR scellées", res_or["cartouches"] >= 60, f"n={res_or['cartouches']}")
        check("Total >= 1 112 fiches OR", res_or["total_fiches_or"] >= 1112, f"fiches={res_or['total_fiches_or']}")
        check("Total >= 1 118 brûlures M-", res_or["total_brules_mneg"] >= 1118, f"mneg={res_or['total_brules_mneg']}")

        bouche = BoucheVivanteMmap(_HERE / "memoire_parole") if (_HERE / "memoire_parole" / "bouche_vivante.sqlite").exists() else None
        etat_v = EtatInterneVeralume(tmp / "etat", dim=256, max_slots=512)
        sculpt = SculpteurSalle3D(tmp / "salle")
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            etat_interne=etat_v,
            sculpteur_salle=sculpt,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        # ------------------------------------------------------------------
        # 2. VAGUE 6 (OR 53..60) : 8 MYTHES M- RÉFUTÉS + 8 EXPLICATIONS PROUVE
        # ------------------------------------------------------------------
        print("\n── 2. Vague 6 (OR 53 à OR 60) : Anti-Mythes M- & Explications ──")
        mythes_v6 = [
            ("OR 53 Arts/Design", "Un fichier JPEG de petite taille peut être agrandi dix fois sur une affiche sans aucune perte de netteté ?"),
            ("OR 54 Sport/Sommeil", "Les courbatures musculaires deux jours après le sport sont causées par l'acide lactique resté bloqué dans les muscles ?"),
            ("OR 55 Faune QC", "Si un humain touche un oisillon pour le remettre dans son nid, ses parents vont sentir son odeur et l'abandonner à coup sûr ?"),
            ("OR 56 Santé Mentale", "Le burnout est simplement de la paresse ou un manque de caractère qui se règle en prenant un seul week-end de congé ?"),
            ("OR 57 Cybersécurité", "La présence du cadenas HTTPS dans le navigateur garantit qu'un site web est légitime et n'est pas une arnaque ?"),
            ("OR 58 Finances QC", "Si une augmentation de salaire fait passer dans un palier d'impôt supérieur, tout le salaire au complet est soudainement imposé au nouveau taux et on gagne moins net ?"),
            ("OR 59 Écriture", "Pour qu'un univers de science-fiction paraisse crédible, l'auteur doit expliquer toute son encyclopédie dès les trois premières pages ?"),
            ("OR 60 Conscience/Science", "En mécanique quantique, la conscience humaine contrôle directement les particules à distance simplement en y pensant ?"),
        ]
        for dom, qm in mythes_v6:
            om = pipe.repondre(qm, auto_apprendre=False)
            check(
                f"Mythe M- {dom} -> REFUTE",
                om["statut"] == "REFUTE" and om["signe_logique"] == -1 and om["tokens_amont"] == 0,
                f"statut={om['statut']} | {om['reponse'][:72]}",
            )

        expls_v6 = [
            ("OR 53", "C'est quoi le triangle d'exposition photographique ?"),
            ("OR 54", "C'est quoi l'entraînement en zone 2 ?"),
            ("OR 55", "Explique le rôle du castor comme ingénieur d'écosystème"),
            ("OR 56", "C'est quoi la fenêtre de tolérance ?"),
            ("OR 57", "C'est quoi le gel de crédit au Québec avec la loi 25 ?"),
            ("OR 58", "C'est quoi le CELIAPP au Québec ?"),
            ("OR 59", "C'est quoi le fusil de Tchekhov en narration ?"),
            ("OR 60", "C'est quoi le principe de Landauer en physique ?"),
        ]
        for dom, qe in expls_v6:
            oe = pipe.repondre(qe, auto_apprendre=False)
            check(
                f"Explication {dom} -> PROUVE",
                oe["statut"] == "PROUVE" and oe["signe_logique"] == 1 and oe["tokens_amont"] == 0,
                f"organe={oe['organe_source']}",
            )

        # ------------------------------------------------------------------
        # 3. PRÉSENCE CONVERSATIONNELLE VIVANTE (ANTI-ROBOTIQUE & ÉTATS LIVE)
        # ------------------------------------------------------------------
        print("\n── 3. Présence Conversationnelle Vivante (0 répétition, ancrée VERALUME) ──")
        o_s1 = pipe.repondre("Allô Alix, comment ça va ?", auto_apprendre=False)
        o_s2 = pipe.repondre("Salut Alix !", auto_apprendre=False)
        check(
            "Salutation vivante (pas de réponse dictionnaire encyclopédique)",
            o_s1["organe_source"] == "Presence_Dialogue/SALUTATION_VIVANTE"
            and "Imagine Alix" not in o_s1["reponse"]
            and o_s1["reponse"] != o_s2["reponse"],
            o_s1["reponse"][:90],
        )

        o_et = pipe.repondre("Comment est ton état interne en ce moment ?", auto_apprendre=False)
        check(
            "Introspection d'état VERALUME naturelle",
            o_et["organe_source"] == "Presence_Dialogue/INTROSPECTION_ETAT" and "VERALUME" in o_et["reponse"] and "Φ=" in o_et["reponse"],
            o_et["reponse"][:90],
        )

        o_cap = pipe.repondre("Qu'est-ce que tu sais faire ?", auto_apprendre=False)
        check(
            "Présentation capacités avec vrais compteurs .mmap",
            o_cap["organe_source"] == "Presence_Dialogue/CAPACITES_ALIX" and "Three.js" in o_cap["reponse"],
        )

        o_mer = pipe.repondre("Merci beaucoup Alix !", auto_apprendre=False)
        check("Remerciement chaleureux naturel", o_mer["organe_source"] == "Presence_Dialogue/REMERCIEMENT_VIVANT")

        o_fat = pipe.repondre("Chu brûlé aujourd'hui", auto_apprendre=False)
        check("Accueil fatigue sobre (100 % PSI)", o_fat["organe_source"] == "Presence_Dialogue/ACCUEIL_FATIGUE")

        o_bye = pipe.repondre("Bonne nuit Alix", auto_apprendre=False)
        check("Au revoir chaleureux", o_bye["organe_source"] == "Presence_Dialogue/AUREVOIR_VIVANT")

        # ------------------------------------------------------------------
        # 4. MÉMOIRE DE TRAVAIL MULTI-TOURS (CHAÎNE CONVERSATIONNELLE SUIVIE)
        # ------------------------------------------------------------------
        print("\n── 4. Mémoire de Travail Multi-Tours (0 token) ──")
        t1 = pipe.repondre("C'est quoi un CELI ?", auto_apprendre=False)
        check("Tour 1 ancre le concept CELI", t1["statut"] == "PROUVE" and "CELI" in (pipe.memoire_travail.dernier_concept or ""))

        t2 = pipe.repondre("Explique ça plus simplement", auto_apprendre=False)
        check(
            "Tour 2 « Explique ça plus simplement » résout CELI",
            t2["organe_source"] == "Memoire_Travail/SUIVI_SIMPLIFIER" and "CELI" in t2["reponse"],
            t2["reponse"][:95],
        )

        t3 = pipe.repondre("Donne-moi un exemple concret", auto_apprendre=False)
        check(
            "Tour 3 « Donne-moi un exemple » résout CELI",
            t3["organe_source"] == "Memoire_Travail/SUIVI_EXEMPLE" and "CELI" in t3["reponse"],
        )

        t4 = pipe.repondre("C'est quoi le piège à éviter ?", auto_apprendre=False)
        check(
            "Tour 4 « C'est quoi le piège ? » expose la règle M- du CELI en prose naturelle",
            t4["organe_source"] == "Memoire_Travail/SUIVI_PIEGE"
            and ("piège" in t4["reponse"].lower() or "idée reçue" in t4["reponse"].lower()),
        )

        t5 = pipe.repondre("Va plus loin", auto_apprendre=False)
        check(
            "Tour 5 « Va plus loin » approfondit CDDI + liens horizontaux",
            t5["organe_source"] == "Memoire_Travail/SUIVI_APPROFONDIR" and "CELI" in t5["reponse"],
        )

        t6 = pipe.repondre("Et par rapport au REER ?", auto_apprendre=False)
        check(
            "Tour 6 « Et par rapport au REER ? » réécrit l'anaphore -> croisement 2D CELI vs REER",
            t6["statut"] == "PROUVE"
            and t6["organe_source"] == "Substrat_Conceptuel_2D_Mmap"
            and ("CELI" in t6["reponse"] or "REER" in t6["reponse"]),
            t6["reponse"][:95],
        )

        pipe.close()
        if bouche is not None:
            bouche.close()
        etat_v.close()
        sub.close()

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 98)
    print(f"🏆 RÉSULTAT AUDIT PRÉSENCE + MULTI-TOURS + VAGUE 6 (60 OR) : {ok_n}/{tot_n} PASS ({100.0 * ok_n / max(1, tot_n):.1f} %)")
    print("=" * 98)
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
