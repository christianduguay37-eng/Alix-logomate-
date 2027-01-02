#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD — Vraie Conversation Multi-Tours Naturelle 0-Token (15+ tours continus, 3 fils réels).

Vérifie en conditions réelles sur le substrat 5M fiches :
  - Fil A (15 tours continus) : présence, CELI, plus simple, exemple #1, exemple #2 anti-répétition,
    justification transparente (« Pourquoi tu dis ça ? »), relance courte (« Et le REER ? »),
    comparaison des deux, photosynthèse, approfondissement #1 + #2 anti-répétition, récapitulatif
    du fil (« On est rendu où ? »), retour 10 tours en arrière (« Reviens sur le CELI »), « En une phrase ».
  - Fil B (6 tours opérationnels) : courriel, substitution, ajout (« Ajoute que... »), changement
    de ton (« Plus familier »), format liste (« En 3 points »), changement de sujet.
  - Fil C (5 tours causaux & hors fiche) : diagnostic auto -> justification sans fiche 2D ->
    prochaine étape concrète -> biais de confirmation -> anaphore EWLD (« Et comment empêcher ça ? »).
  - Lois invariantes : 0 token sur tous les tours, 0 jargon interne (`.mmap`, `fiche`, `WIKIMEDIA`).
"""

from __future__ import annotations

import pathlib
import re
import shutil
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from identite_alix import NoyauIdentiteAlix
from mmap_conceptuel_2d import SubstratConceptuelMmap
from presence_dialogue_0token import MemoireTravailConversation


def main() -> int:
    print("=" * 94)
    print("TDD DIALOGUE MULTI-TOURS NATUREL 0-TOKEN (FILS LONGS 15+ TOURS · 5M LIVE)")
    print("=" * 94)
    passed = 0
    failed = 0

    def check(label: str, cond: bool, detail: str = "") -> None:
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  [PASS] {label}" + (f" ({detail})" if detail else ""))
        else:
            failed += 1
            print(f"  [FAIL] {label}" + (f" -> {detail}" if detail else ""))

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_multitours_"))
    live = None
    ident = None
    pipe = None
    all_replies = []
    all_tokens = 0

    try:
        live = SubstratConceptuelMmap(_HERE / "memoire", dim=256, slots_per_shard=4096, lru_cap=2048)
        ident = NoyauIdentiteAlix(store_dir=tmp / "id")
        pipe = AlixLogomatePipeline(
            live,
            identite=ident,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        def ask(q: str) -> dict:
            nonlocal all_tokens
            r = pipe.repondre(q, auto_apprendre=False)
            all_tokens += int(r.get("tokens_amont", 0))
            all_replies.append((q, str(r.get("reponse") or "")))
            return r

        # ==================================================================
        # FIL A : 14 TOURS CONTINUS (SUIVI, ANTI-RÉPÉTITION, NAVIGATION, RETOUR)
        # ==================================================================
        t1 = ask("Allô Alix, comment ça va ?")
        check("A01. Accueil vivant", "christian" in t1["reponse"].lower(), t1["organe_source"])

        t2 = ask("C'est quoi un CELI ?")
        check("A02. CELI OR Québec", t2["statut"] == "PROUVE" and ("impôt" in t2["reponse"].lower() or "épargne" in t2["reponse"].lower()), t2["organe_source"])

        t3 = ask("Explique ça plus simplement")
        check("A03. Relance plus simple sur CELI", t3["organe_source"] == "Memoire_Travail/SUIVI_SIMPLIFIER" and "celi" in t3["reponse"].lower(), t3["reponse"][:95])

        t4 = ask("Donne-moi un exemple concret")
        check("A04. Exemple #1 ancré CELI", t4["organe_source"].startswith("Memoire_Travail/SUIVI_EXEMPLE") and "celi" in t4["reponse"].lower(), t4["reponse"][:95])

        t5 = ask("Un autre exemple")
        check(
            "A05. Exemple #2 anti-répétition (jamais identique au #1)",
            t5["organe_source"].startswith("Memoire_Travail/SUIVI_EXEMPLE") and t5["reponse"].strip() != t4["reponse"].strip(),
            f"{t5['organe_source']} | {t5['reponse'][:95]}",
        )

        t6 = ask("Pourquoi tu dis ça ?")
        check(
            "A06. Justification transparente ancrée (0 jargon technique)",
            t6["organe_source"] == "Memoire_Travail/SUIVI_JUSTIFIER" and "m'appuie sur" in t6["reponse"].lower(),
            t6["reponse"][:110],
        )

        t7 = ask("Et le REER ?")
        check(
            "A07. Relance courte « Et le REER ? » -> bascule propre sur REER",
            t7["statut"] == "PROUVE" and ("reer" in t7["reponse"].lower() or "retraite" in t7["reponse"].lower()),
            f"{t7['organe_source']} | {t7['reponse'][:95]}",
        )

        t8 = ask("Compare les deux")
        check(
            "A08. « Compare les deux » confronte CELI et REER",
            t8["statut"] == "PROUVE" and ("celi" in t8["reponse"].lower() and ("reer" in t8["reponse"].lower() or "retraite" in t8["reponse"].lower())),
            f"{t8['organe_source']} | {t8['reponse'][:105]}",
        )

        t9 = ask("C'est quoi la photosynthèse ?")
        check("A09. Nouveau sujet : Photosynthèse", t9["statut"] == "PROUVE" and "photosynth" in t9["reponse"].lower(), t9["organe_source"])

        t10 = ask("Va plus loin")
        check("A10. Approfondissement #1 sur photosynthèse", t10["organe_source"].startswith("Memoire_Travail/SUIVI_APPROFONDIR"), t10["reponse"][:95])

        t11 = ask("Continue")
        check(
            "A11. Approfondissement #2 anti-répétition (différent du #1)",
            t11["organe_source"].startswith("Memoire_Travail/SUIVI_APPROFONDIR") and t11["reponse"].strip() != t10["reponse"].strip(),
            f"{t11['organe_source']} | {t11['reponse'][:95]}",
        )

        t12 = ask("On est rendu où ?")
        r12l = t12["reponse"].lower()
        check(
            "A12. Récapitulatif chronologique du fil (cite CELI + Photosynthèse)",
            t12["organe_source"] == "Memoire_Travail/FIL_RESUME" and "celi" in r12l and "photosynth" in r12l,
            t12["reponse"][:125],
        )

        t13 = ask("Reviens sur le CELI")
        check(
            "A13. Retour 11 tours en arrière (« Reviens sur le CELI ») restaure CELI",
            t13["organe_source"] == "Memoire_Travail/FIL_RETOUR_SUJET" and "celi" in t13["reponse"].lower() and pipe.memoire_travail.derniere_fiche is not None and "celi" in pipe.memoire_travail.derniere_fiche.concept.lower(),
            t13["reponse"][:110],
        )

        t14 = ask("En une phrase")
        check(
            "A14. Compression « En une phrase » sur le sujet restauré",
            t14["organe_source"] == "Memoire_Travail/SUIVI_UNE_PHRASE" and len(t14["reponse"]) <= 260,
            t14["reponse"][:110],
        )

        # ==================================================================
        # FIL B : 6 TOURS OPÉRATIONNELS (COURRIEL, AJOUT, TON, POINTS, RESET)
        # ==================================================================
        pipe.memoire_travail = MemoireTravailConversation()
        b1 = ask("Écris un court courriel poli pour reporter une réunion de mardi à jeudi après-midi.")
        b2 = ask("Change jeudi pour vendredi")
        b3 = ask("Ajoute que je suis disponible dès 13h")
        check(
            "B01. « Ajoute que... » insère la précision dans le courriel avant la signature",
            b3["organe_source"] == "Memoire_Travail/SUIVI_AJOUTER"
            and "vendredi" in b3["reponse"].lower()
            and "13h" in b3["reponse"].lower()
            and "cordialement" in b3["reponse"].lower(),
            b3["reponse"].replace("\n", " / ")[:120],
        )

        b4 = ask("Plus familier")
        check(
            "B02. « Plus familier » adapte le registre tout en gardant vendredi + 13h",
            b4["organe_source"] == "Memoire_Travail/SUIVI_TON_FAMILIER"
            and "salut" in b4["reponse"].lower()
            and "vendredi" in b4["reponse"].lower()
            and "13h" in b4["reponse"].lower(),
            b4["reponse"].replace("\n", " / ")[:120],
        )

        b5 = ask("Mets ça en 3 points")
        nb_puces = len([ln for ln in b5["reponse"].splitlines() if ln.strip().startswith("- ")])
        check(
            "B03. « Mets ça en 3 points » produit une liste à puces propre",
            b5["organe_source"] == "Memoire_Travail/SUIVI_EN_POINTS" and 2 <= nb_puces <= 3,
            f"puces={nb_puces} | {b5['reponse'].replace(chr(10), ' / ')[:110]}",
        )

        b6 = ask("Changeons de sujet")
        check(
            "B04. « Changeons de sujet » remet le sujet actif à zéro sans effacer le fil",
            b6["organe_source"] == "Memoire_Travail/FIL_CHANGER_SUJET" and pipe.memoire_travail.dernier_concept is None,
            b6["reponse"][:95],
        )

        # ==================================================================
        # FIL C : JUSTIFICATION HORS FICHE 2D + PROCHAINE ÉTAPE + ANAPHORE EWLD
        # ==================================================================
        pipe.memoire_travail = MemoireTravailConversation()
        c1 = ask("Mon auto ne démarre pas mais les phares fonctionnent, quelle est la cause ?")
        c2 = ask("Sur quoi tu te bases ?")
        check(
            "C01. Justification hors fiche 2D (sur diagnostic EWLD)",
            c2["organe_source"] == "Memoire_Travail/SUIVI_JUSTIFIER"
            and ("élimination" in c2["reponse"].lower() or "causal" in c2["reponse"].lower()),
            c2["reponse"][:115],
        )

        c3 = ask("Et concrètement, je fais quoi ?")
        check(
            "C02. Prochaine étape concrète sur diagnostic actif",
            c3["organe_source"] == "Memoire_Travail/SUIVI_ACTION_CONCRETE"
            and ("fusible" in c3["reponse"].lower() or "relais" in c3["reponse"].lower() or "trancher" in c3["reponse"].lower()),
            c3["reponse"][:110],
        )

        c4 = ask("C'est quoi le biais de confirmation ?")
        c5 = ask("Et comment empêcher ça ?")
        check(
            "C03. Anaphore EWLD (« Et comment empêcher ça ? ») déclenche plan d'intervention biais de confirmation",
            c5["statut"] == "PROUVE" and "red-teaming" in c5["reponse"].lower(),
            f"{c5['organe_source']} | {c5['reponse'][:110]}",
        )

        # ==================================================================
        # INVARIANTS ABSOLUS : 0 TOKEN + PROSE PURE (0 JARGON INTERNE)
        # ==================================================================
        check("INV01. 100 % ZÉRO TOKEN sur les 23 tours multi-tours", all_tokens == 0, f"tokens={all_tokens}")
        fuites = [
            (q, rep[:80]) for q, rep in all_replies
            if re.search(r"\.mmap\b|WIKIMEDIA_|HAL Sciences|DOAJ|cathedrale_|fiche_id|sous-couche", rep, re.I)
        ]
        check("INV02. ZÉRO fuite de jargon interne dans toute la prose multi-tours", not fuites, str(fuites[:2]))

    finally:
        if pipe is not None:
            pipe.close()
        if ident is not None:
            ident.close()
        if live is not None:
            live.close()
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 94)
    print(f"RÉSULTAT TDD DIALOGUE MULTI-TOURS : {passed}/{passed + failed} PASS (0 token)")
    print("=" * 94)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
