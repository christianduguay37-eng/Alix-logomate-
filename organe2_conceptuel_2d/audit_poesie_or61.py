#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — Cartouche OR 61 Poésie & Atelier Poétique 0-Token sur Substrat 1 000 500+ Fiches."""

from __future__ import annotations

import pathlib
import sys
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from atelier_poesie_0token import compter_syllabes_fr, trouver_rimes_fr
from bouche_vivante_mmap import BoucheVivanteMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap


def main() -> int:
    print("=" * 98)
    print("🪶 AUDIT FALSIFIABLE — POÉSIE, PROSODIE & CARTOUCHE OR 61 (0 TOKEN · SUBSTRAT 1M+)")
    print("=" * 98)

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

    # 1. Prosodie / compteur syllabique français
    s_nell = compter_syllabes_fr("Ce fut un grand Vaisseau taillé dans l'or massif")
    check("Scansion alexandrin Nelligan == 12 syllabes", s_nell == 12, f"mesuré={s_nell}")
    s_baud = compter_syllabes_fr("La Nature est un temple où de vivants piliers")
    check("Scansion alexandrin Baudelaire == 12 syllabes", s_baud == 12, f"mesuré={s_baud}")
    s_h1 = compter_syllabes_fr("Sur le lac d'argent")
    s_h2 = compter_syllabes_fr("Chaque étoile a son reflet")
    s_h3 = compter_syllabes_fr("La nuit nous écoute")
    check("Scansion haïku 5-7-5 exacte", (s_h1, s_h2, s_h3) == (5, 7, 5), f"({s_h1}-{s_h2}-{s_h3})")
    r_lum = trouver_rimes_fr("lumière")
    check("Rimes phonétiques avec « lumière » >= 5", len(r_lum) >= 5, ", ".join(r_lum[:6]))

    # 2. Substrat vivant 1M+ avec OR 61 scellée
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
        n_or61 = int((st.get("par_cartouche") or {}).get("or_61_poesie_art_vers_quebec", 0))
        check("Cartouche OR 61 présente dans le substrat 1M+ (24 fiches)", n_or61 == 24, f"n={n_or61} | total={st['total_fiches_mpos']:,}")

        # 3. Connaissances factuelles poésie (ne doivent PAS être détournées par l'atelier de composition !)
        for q, expected_kw in [
            ("C'est quoi un alexandrin ?", "douze"),
            ("C'est quoi un sonnet ?", "quatorze"),
            ("C'est quoi un haïku ?", "5-7-5"),
            ("Qui est Émile Nelligan ?", "vaisseau"),
            ("C'est quoi L'Homme rapaillé de Gaston Miron ?", "miron"),
            ("Qui est Joséphine Bacon ?", "innue"),
            ("C'est quoi un oxymore ?", "contraire"),
        ]:
            out = pipe.repondre(q, auto_apprendre=False)
            rep_low = out["reponse"].lower()
            check(
                f"Savoir OR 61 : « {q} »",
                out["statut"] == "PROUVE" and out["tokens_amont"] == 0 and expected_kw in rep_low,
                f"{out['organe_source']} | {out['reponse'][:80]}",
            )

        # 4. Anti-mythes M- de OR 61
        for q_mythe in [
            "Est-ce vrai qu'un sonnet peut être de longueur libre ?",
            "Est-ce vrai qu'Émile Nelligan a écrit toute sa vie durant ?",
        ]:
            out = pipe.repondre(q_mythe, auto_apprendre=False)
            check(
                f"Anti-mythe M- OR 61 : « {q_mythe[:46]} »",
                out["statut"] == "REFUTE" and out["tokens_amont"] == 0,
                f"{out['statut']} | {out['reponse'][:80]}",
            )

        # 5. Atelier Poétique 0-Token (Haïku, Quatrain, Poème, Récitation, Scansion, Rimes)
        demos = [
            ("Fais-moi un haïku sur l'hiver", "Atelier_Poesie_0Token/haiku"),
            ("Écris-moi un quatrain rimé sur les étoiles", "Atelier_Poesie_0Token/quatrain"),
            ("Écris-moi un poème sur la conscience", "Atelier_Poesie_0Token/poeme"),
            ("Récite-moi un poème de Nelligan", "Atelier_Poesie_0Token/recitation"),
            ("Scande ce vers : Ce fut un grand Vaisseau taillé dans l'or massif", "Atelier_Poesie_0Token/scansion"),
            ("Trouve-moi des rimes avec lumière", "Atelier_Poesie_0Token/rimes"),
        ]
        print("\n--- ÉCHANTILLONS POÉTIQUES VIVANTS PRODUITS PAR ALIX (0 TOKEN) ---")
        for q_p, expected_org in demos:
            t0 = time.perf_counter()
            out = pipe.repondre(q_p, auto_apprendre=False)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            ok = out["statut"] == "PROUVE" and out["organe_source"] == expected_org and out["tokens_amont"] == 0
            check(f"Atelier 0-token : « {q_p[:52]} »", ok, f"{dt_ms:.1f} ms")
            if expected_org in ("Atelier_Poesie_0Token/haiku", "Atelier_Poesie_0Token/poeme"):
                print(f"\n> {q_p}\n{out['reponse']}\n")
    finally:
        pipe.close()
        bouche.close()
        sub.close()

    print("=" * 98)
    print(f"🏆 RÉSULTAT AUDIT POÉSIE OR 61 + ATELIER 0-TOKEN : {ok_n}/{tot_n} PASS ({100.0 * ok_n / max(1, tot_n):.1f} %)")
    print("=" * 98)
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
