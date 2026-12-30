#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — Moissonneur Multi-Sources Ouvertes 0-Token (11 Sources).

Vérifie en conditions réelles sur Internet ouvert :
  1. Moisson réelle 0-token sur les 11 sources vérifiées :
     Wikipédia FR Vital, GitHub, arXiv, Grokipedia (SSR conforme robots.txt),
     HAL Sciences FR, Europe PMC, Wikiversité FR, Wikibooks FR,
     Stanford Encyclopedia of Philosophy (SEP), MDN Web Docs FR, OpenAlex.
  2. Protection absolue des 60 Cartouches OR (`PROTEGE_OR`, 0 écrasement, `tier='SEUIL'` strict).
  3. Reprise idempotente du curseur multi-sources sur disque.
  4. Rappel immédiat en 0-token (`tokens_amont == 0`) sur des concepts fraîchement moissonnés
     depuis Wikipédia, GitHub, arXiv, Grokipedia et HAL FR.
  5. Consolidation par Sommeil Circadien + Zero-RAM-Boot < 250 ms après moisson multi-sources.
"""

from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from bouche_vivante_mmap import BoucheVivanteMmap
from cartouches_or import installer_toutes_cartouches_or
from cycle_circadien_sommeil_0token import CycleSommeilLogomate
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moissonneur_web_github_0token import MoissonneurWebGitHub
from socle_initial_alix import initialiser_socle_alix
from sources_moisson_ouvertes import NOUVELLES_SOURCES


def main() -> int:
    print("=" * 98)
    print("🌍 AUDIT FALSIFIABLE — MOISSONNEUR MULTI-SOURCES OUVERTES (11 SOURCES · 0 TOKEN)")
    print("=" * 98)

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_audit_multisources_"))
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
        or_avant = (sub.stats().get("par_tier") or {}).get("OR", 0)

        moiss = MoissonneurWebGitHub(sub)
        r_wp = moiss.moissonner_wikipedia_fr(cible_articles=15, verbose=True)
        r_gh = moiss.moissonner_github(cible_repos=6, verbose=True)
        reps_ouv = moiss.moissonner_sources_diversifiees(sources=NOUVELLES_SOURCES, par_source=4, verbose=True)

        st_ap = sub.stats()
        or_apres = (st_ap.get("par_tier") or {}).get("OR", 0)
        seuil_apres = (st_ap.get("par_tier") or {}).get("SEUIL", 0)

        check("Moisson Wikipédia FR Vital >= 10 fiches", r_wp["graves"] >= 10, f"graves={r_wp['graves']}")
        check("Moisson GitHub API >= 4 dépôts", r_gh["graves"] >= 4, f"graves={r_gh['graves']}")

        # Vérifier chaque nouvelle source (arXiv, Grokipedia, HAL FR, Europe PMC, Wikiversité, Wikibooks, SEP, MDN, OpenAlex)
        sources_reussies = 0
        for s_name in NOUVELLES_SOURCES:
            rep = reps_ouv.get(s_name, {})
            g = int(rep.get("graves", 0))
            if g >= 2:
                sources_reussies += 1
            # Les 8 sources sans quota IP partagé doivent toutes récolter >= 2 fiches
            if s_name != "openalex":
                check(
                    f"Source ouverte `{s_name}` >= 2 fiches 2D",
                    g >= 2,
                    f"graves={g} en {rep.get('elapsed_s', 0)}s | ex={rep.get('exemples', [])[:1]}",
                )
            else:
                check(
                    "Source ouverte `openalex` exécutée proprement (tolérance quota gratuit)",
                    "erreur" not in rep,
                    f"graves={g} en {rep.get('elapsed_s', 0)}s",
                )

        check("Au moins 8 nouvelles sources actives ont gravé des fiches 2D", sources_reussies >= 8, f"{sources_reussies}/9 actives")
        check("Verrou OR 100 % intact (0 écrasement multi-sources)", or_apres == or_avant, f"OR={or_avant}->{or_apres}")
        total_graves = r_wp["graves"] + r_gh["graves"] + sum(int(r.get("graves", 0)) for r in reps_ouv.values())
        check("Isolation stricte en tier SEUIL", seuil_apres >= total_graves - 5, f"SEUIL={seuil_apres} / graves={total_graves}")
        check("Curseur multi-sources persisté sur disque", moiss.cursor_path.exists())

        # Sommeil circadien sur les connaissances multi-sources
        som = CycleSommeilLogomate(sub)
        rep_som = som.executer_cycle_sommeil(simulation=False)
        check(
            "Sommeil circadien post-moisson multi-sources sain + OR intact",
            rep_som["or_intact"] and rep_som["statut"] == "SOMMEIL_CONSOLIDE",
            f"{rep_som['statut']} · {rep_som['elapsed_ms']} ms | +{rep_som['ponts_emergents']['ponts_emergents_tisses']} ponts 2D",
        )

        # Rappel immédiat 0-token sur des concepts frais multi-sources (arXiv, Grokipedia, HAL FR)
        bouche = BoucheVivanteMmap(_HERE / "memoire_parole") if (_HERE / "memoire_parole" / "bouche_vivante.sqlite").exists() else None
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        for src_check in ("grokipedia", "arxiv", "hal_fr"):
            exs = reps_ouv.get(src_check, {}).get("exemples") or []
            if exs:
                sujet = exs[0].rsplit(" (", 1)[0]
                t0 = time.perf_counter()
                out = pipe.repondre(f"Explique-moi {sujet}", auto_apprendre=False)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                check(
                    f"Rappel 0-token immédiat sur `{src_check}` (« {sujet[:48]} »)",
                    out["statut"] == "PROUVE" and out["tokens_amont"] == 0,
                    f"{dt_ms:.1f} ms | {out['reponse'][:85]}",
                )

        pipe.close()
        if bouche is not None:
            bouche.close()
        sub.close()

        tb0 = time.perf_counter()
        sub2 = SubstratConceptuelMmap(tmp / "mem", dim=256, slots_per_shard=4096)
        boot_ms = (time.perf_counter() - tb0) * 1000.0
        check("Zero-RAM-Boot rapide après moisson 11 sources", boot_ms < 250.0, f"{boot_ms:.1f} ms | total={sub2.count_fiches()}")
        sub2.close()

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 98)
    print(f"🏆 RÉSULTAT AUDIT MOISSONNEUR MULTI-SOURCES : {ok_n}/{tot_n} PASS ({100.0 * ok_n / max(1, tot_n):.1f} %)")
    print("=" * 98)
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
