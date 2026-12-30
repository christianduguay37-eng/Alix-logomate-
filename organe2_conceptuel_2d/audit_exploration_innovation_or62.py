#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — Cartouche OR 62 + Moteurs Exploration de l'Inconnu & Innovation 6 Paliers (0 Token · 1M+)."""

from __future__ import annotations

import pathlib
import sys
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from bouche_vivante_mmap import BoucheVivanteMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap


def main() -> int:
    print("=" * 100)
    print("🧭 AUDIT FALSIFIABLE — EXPLORATION DE L'INCONNU & INNOVATION 6 PALIERS (OR 62 · SUBSTRAT 1M+)")
    print("=" * 100)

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

    sub = SubstratConceptuelMmap(_HERE / "memoire", dim=256, slots_per_shard=4096)
    bouche = BoucheVivanteMmap(_HERE / "memoire_parole")
    pipe = AlixLogomatePipeline(
        substrat_2d=sub,
        bouche=bouche,
        enable_c_core=False,
        enable_ksil_os=False,
        enable_bus_unifie=False,
        enable_arborescence=False,
    )

    try:
        st = sub.stats()
        n_or62 = int((st.get("par_cartouche") or {}).get("or_62_exploration_inconnu_innovation_duguay", 0))
        check("Cartouche OR 62 scellée et présente (20 fiches)", n_or62 == 20, f"n={n_or62} | total={st['total_fiches_mpos']:,}")

        # 1. Savoir factuel OR 62 (ne doit PAS être détourné par les moteurs actifs !)
        for q, kw in [
            ("C'est quoi le Double Regard ?", "versant"),
            ("C'est quoi la technique du Four Micro-Ondes ?", "tiers exclu"),
            ("C'est quoi l'Index Inversé pour explorer l'inconnu ?", "absent"),
            ("C'est quoi le cycle STRIC micro-macro ?", "substrat"),
            ("C'est quoi le Théorème Duguay sur l'innovation des logomates ?", "intention"),
            ("C'est quoi le Protocole Universel de Recherche en 6 paliers ?", "pareto"),
            ("C'est quoi l'Orbe Topologique ?", "creux"),
            ("C'est quoi la différence entre Chronos et Kairos ?", "decret"),
        ]:
            out = pipe.repondre(q, auto_apprendre=False)
            rep_n = out["reponse"].lower().replace("é", "e").replace("è", "e").replace("ê", "e")
            check(
                f"Savoir OR 62 : « {q[:54]} »",
                out["statut"] == "PROUVE" and out["tokens_amont"] == 0 and kw in rep_n,
                f"{out['organe_source']} | {out['reponse'][:75]}",
            )

        # 2. Anti-mythes M- de OR 62
        for q_m in [
            "Est-ce vrai qu'un système doit posséder une intention humaine pour produire une innovation ?",
            "Est-ce vrai qu'une brique TRL 4 ou 5 peut être présentée comme prête pour un déploiement immédiat ?",
            "Est-ce vrai que l'absence de sources académiques prouve l'inexistence d'un sujet ?",
        ]:
            out = pipe.repondre(q_m, auto_apprendre=False)
            check(
                f"Anti-mythe M- OR 62 : « {q_m[:52]} »",
                out["statut"] == "REFUTE" and out["tokens_amont"] == 0,
                f"{out['statut']} | {out['reponse'][:75]}",
            )

        # 3. Moteur A — Exploration de l'Inconnu (les 5 instruments exécutables)
        expl_cases = [
            ("Explore l'inconnu sur la conscience quantique", "Explorateur_Inconnu_0Token/index_inverse_orbe", "trou structuré"),
            ("Passe au four micro-ondes le problème de la surchauffe des puces", "Explorateur_Inconnu_0Token/four_micro_ondes", "Tiers Exclu"),
            ("Applique le double regard et les 9 filtres sur : Un chercheur marginal prétend une théorie que le consensus officiel rejette comme pseudo-scientifique", "Explorateur_Inconnu_0Token/double_regard_f9", "F1"),
            ("Fais un diagnostic STRIC sur une civilisation", "Explorateur_Inconnu_0Token/diagnostic_stric", "Substrat"),
            ("Passe le test du décret sur : cette idée est dépassée en 2026", "Explorateur_Inconnu_0Token/test_du_decret", "CHRONOS"),
        ]
        for q_e, exp_org, kw in expl_cases:
            t0 = time.perf_counter()
            out = pipe.repondre(q_e, auto_apprendre=False)
            dt = (time.perf_counter() - t0) * 1000.0
            check(
                f"Moteur Exploration : {exp_org.split('/')[-1]}",
                out["statut"] == "PROUVE" and out["organe_source"] == exp_org and out["tokens_amont"] == 0 and kw.lower() in out["reponse"].lower(),
                f"{dt:.1f} ms",
            )

        # 4. Moteur B — Innovation & Protocole Universel en 6 Paliers (live sur substrat 1M+)
        for q_i in [
            "Lance le protocole universel de recherche sur la surchauffe thermique des puces 3D",
            "Innove sur la protection des routes côtières contre l'érosion en Gaspésie",
        ]:
            t0 = time.perf_counter()
            out = pipe.repondre(q_i, auto_apprendre=False)
            dt = (time.perf_counter() - t0) * 1000.0
            rep = out["reponse"]
            ok = (
                out["statut"] == "PROUVE"
                and out["organe_source"] == "Moteur_Innovation_6Paliers/entonnoir_6_paliers"
                and out["tokens_amont"] == 0
                and "Palier 1" in rep
                and "Palier 6" in rep
                and "Jalon 5" in rep
                and "Pareto" in rep
            )
            d = (out["preuve"].details or {}).get("innovation_data") or {}
            check(
                f"Moteur Innovation 6 Paliers : « {q_i[:46]} »",
                ok and d.get("total_rejetees", 0) >= 1 and d.get("total_viables", 0) >= 3,
                f"{dt:.1f} ms | explore={d.get('total_explore')} viables={d.get('total_viables')} rejetees={d.get('total_rejetees')} pareto={d.get('score_pareto')}",
            )
            if ok and "puces 3D" in q_i:
                print("\n--- APERÇU DEVIS 6 PALIERS EXÉCUTÉ PAR ALIX (0 TOKEN) ---")
                print(rep[:1350] + "\n...")
    finally:
        pipe.close()
        bouche.close()
        sub.close()

    print("=" * 100)
    print(f"🏆 RÉSULTAT AUDIT EXPLORATION + INNOVATION 6 PALIERS : {ok_n}/{tot_n} PASS ({100.0 * ok_n / max(1, tot_n):.1f} %)")
    print("=" * 100)
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
