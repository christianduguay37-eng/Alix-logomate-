#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD — Relances qui réécrivent la dernière sortie (0 token, sans relancer les 5M)."""

from __future__ import annotations

import pathlib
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
    print("=" * 92)
    print("TDD MÉMOIRE DE TRAVAIL — RÉÉCRITURE DE LA DERNIÈRE SORTIE")
    print("=" * 92)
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

    mem = MemoireTravailConversation()
    courriel = (
        "Objet : Demande de report — Réunion prévue mardi\n\n"
        "Bonjour [Nom],\n\n"
        "Serait-il possible de reporter notre réunion prévue mardi à jeudi après-midi ? "
        "Je m'excuse pour ce changement.\n\n"
        "Cordialement,\n[Votre nom]"
    )
    mem.enregistrer_tour(
        "Écris un court courriel poli pour reporter une réunion de mardi à jeudi après-midi.",
        courriel,
        "Competence_Operationnelle/document_courriel_poli",
        "PROUVE",
    )
    sub = mem.traiter_reecriture_sortie("Change jeudi pour vendredi")
    check(
        "Substitution jeudi -> vendredi sur le courriel",
        sub is not None and sub["type"] == "SUIVI_SUBSTITUER" and "vendredi" in sub["reponse"] and "jeudi" not in sub["reponse"].lower(),
        (sub or {}).get("reponse", "")[:80],
    )
    if sub:
        mem.enregistrer_tour("Change jeudi pour vendredi", sub["reponse"], "Memoire_Travail/SUIVI_SUBSTITUER", "PROUVE")
    court = mem.traiter_reecriture_sortie("Fais-le plus court")
    check(
        "Raccourcir le courriel garde l'objet et vendredi",
        court is not None
        and court["type"] == "SUIVI_RACCOURCIR"
        and "Objet" in court["reponse"]
        and "vendredi" in court["reponse"].lower()
        and len(court["reponse"]) < len(mem.derniere_reponse or courriel),
        (court or {}).get("reponse", "")[:90],
    )

    mem2 = MemoireTravailConversation()
    mem2.enregistrer_tour(
        "Mon char ne démarre pas mais les phares fonctionnent, quelle est la cause ?",
        "Puisque phares fonctionnent encore, on écarte la batterie.",
        "EWLD/DIAGNOSTIC_ABDUCTION",
        "PROUVE",
    )
    recon = mem2.reconstruire_contre_fait("Et si les phares s'allumaient pas ?")
    check(
        "Contre-fait phares reconstruit le diagnostic",
        recon is not None and "phares ne fonctionnent pas" in recon.lower() and "démarre pas" in recon.lower(),
        recon or "",
    )
    recon2 = mem2.reconstruire_contre_fait("Et si les phares s allumaient pas ?")
    check("Contre-fait tolère l'apostrophe manquante", recon2 is not None, recon2 or "")

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_reecriture_"))
    ident = None
    pipe = None
    live = None
    try:
        ident = NoyauIdentiteAlix(store_dir=tmp / "id")
        live = SubstratConceptuelMmap(_HERE / "memoire", dim=256, slots_per_shard=4096, lru_cap=2048)
        pipe = AlixLogomatePipeline(
            live,
            identite=ident,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        t1 = pipe.repondre("Écris un court courriel poli pour reporter une réunion de mardi à jeudi après-midi.", auto_apprendre=False)
        t2 = pipe.repondre("Change jeudi pour vendredi", auto_apprendre=False)
        t3 = pipe.repondre("Fais-le plus court", auto_apprendre=False)
        check("Live courriel initial", t1["organe_source"].startswith("Competence_Operationnelle/"), t1["organe_source"])
        check(
            "Live « Change jeudi pour vendredi » réécrit le courriel",
            t2["organe_source"] == "Memoire_Travail/SUIVI_SUBSTITUER"
            and "vendredi" in t2["reponse"].lower()
            and "quatrième jour" not in t2["reponse"].lower(),
            f"{t2['organe_source']} | {t2['reponse'][:90]}",
        )
        check(
            "Live « Fais-le plus court » raccourcit le courriel",
            t3["organe_source"] == "Memoire_Travail/SUIVI_RACCOURCIR"
            and "vendredi" in t3["reponse"].lower()
            and "marge fixe" not in t3["reponse"].lower(),
            f"{t3['organe_source']} | {t3['reponse'][:90]}",
        )

        pipe.memoire_travail = MemoireTravailConversation()
        g1 = pipe.repondre("Explique la gravité simplement.", auto_apprendre=False)
        g2 = pipe.repondre("Fais-le plus court", auto_apprendre=False)
        check(
            "Live gravité puis plus court",
            g2["organe_source"] == "Memoire_Travail/SUIVI_RACCOURCIR"
            and "marge fixe" not in g2["reponse"].lower()
            and len(g2["reponse"]) <= len(g1["reponse"]),
            f"{g2['organe_source']} | {g2['reponse'][:90]}",
        )

        pipe.memoire_travail = MemoireTravailConversation()
        c1 = pipe.repondre("Mon char ne démarre pas mais les phares fonctionnent, quelle est la cause ?", auto_apprendre=False)
        c2 = pipe.repondre("Et si les phares s'allumaient pas ?", auto_apprendre=False)
        check(
            "Live diagnostic initial écarte la batterie",
            "batterie" in c1["reponse"].lower() and "phares marchent" in c1["reponse"].lower(),
            c1["reponse"][:90],
        )
        check(
            "Live contre-fait phares ne tombe plus sur Café des Phares",
            "café des phares" not in c2["reponse"].lower()
            and "cafe des phares" not in c2["reponse"].lower()
            and "batterie" in c2["reponse"].lower()
            and "phares marchent" not in c2["reponse"].lower()
            and "12v sain" not in c2["reponse"].lower(),
            f"{c2['organe_source']} | {c2['reponse'][:120]}",
        )

        pipe.memoire_travail = MemoireTravailConversation()
        s1 = pipe.repondre("C'est quoi un CELI ?", auto_apprendre=False)
        s2 = pipe.repondre("Explique ça plus simplement", auto_apprendre=False)
        check(
            "Relance « plus simplement » reste branchée",
            s2["organe_source"] == "Memoire_Travail/SUIVI_SIMPLIFIER",
            f"{s1['organe_source']} -> {s2['organe_source']}",
        )
    finally:
        if pipe is not None:
            pipe.close()
        if ident is not None:
            ident.close()
        if live is not None:
            live.close()
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 92)
    print(f"RÉSULTAT TDD RÉÉCRITURE : {ok_n}/{tot_n} PASS")
    print("=" * 92)
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
