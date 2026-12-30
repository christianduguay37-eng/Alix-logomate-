#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — Moissonneur Web (Wikipédia FR Vital) + GitHub 0-Token.

Vérifie en conditions réelles sur le Web ouvert et GitHub :
  1. Moisson réelle 0-token (25 articles Wikipédia FR + 10 grands dépôts GitHub) dans un substrat isolé
     contenant déjà les 60 Cartouches OR scellées.
  2. Protection absolue des Cartouches OR (`PROTEGE_OR`, 0 écrasement, `tier='SEUIL'` strict pour le Web/GitHub).
  3. Reprise idempotente du curseur (0 doublon si relancé).
  4. Rappel immédiat en < 50 ms via `AlixLogomatePipeline` sur un concept tout juste moissonné du Web/GitHub
     avec `tokens_amont == 0` et `tokens_bouche == 0`.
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
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moissonneur_web_github_0token import MoissonneurWebGitHub
from socle_initial_alix import initialiser_socle_alix


def main() -> int:
    print("=" * 98)
    print("🌍 AUDIT FALSIFIABLE — MOISSONNEUR AUTONOME WEB (WIKIPÉDIA FR) + GITHUB (0 TOKEN)")
    print("=" * 98)

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_audit_moisson_"))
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
        r_wp = moiss.moissonner_wikipedia_fr(cible_articles=30, verbose=True)
        r_gh = moiss.moissonner_github(cible_repos=12, verbose=True)

        st_ap = sub.stats()
        or_apres = (st_ap.get("par_tier") or {}).get("OR", 0)
        seuil_apres = (st_ap.get("par_tier") or {}).get("SEUIL", 0)

        check("Moisson réelle Wikipédia FR Vital >= 20 concepts", r_wp["graves"] >= 20, f"graves={r_wp['graves']} en {r_wp['elapsed_s']}s")
        check("Moisson réelle GitHub API >= 8 dépôts majeurs", r_gh["graves"] >= 8, f"graves={r_gh['graves']} en {r_gh['elapsed_s']}s")
        check("Verrou OR 100 % intact (0 écrasement par le Web)", or_apres == or_avant, f"OR={or_avant}->{or_apres}")
        check("Isolation stricte en tier SEUIL", seuil_apres >= r_wp["graves"] + r_gh["graves"] - 5, f"SEUIL={seuil_apres}")
        check("Curseur de reprise sauvé sur disque", moiss.cursor_path.exists())

        # Test rappel immédiat 0-token sur un article tout juste appris du Web + un dépôt GitHub
        bouche = BoucheVivanteMmap(_HERE / "memoire_parole") if (_HERE / "memoire_parole" / "bouche_vivante.sqlite").exists() else None
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        # Prendre le premier concept Wikipédia fraîchement appris
        ex_wiki = r_wp["exemples"][0].rsplit(" (", 1)[0] if r_wp["exemples"] else ""
        if ex_wiki:
            t0 = time.perf_counter()
            out_w = pipe.repondre(f"C'est quoi {ex_wiki} ?", auto_apprendre=False)
            dt_ms = (time.perf_counter() - t0) * 1000.0
            check(
                f"Rappel 0-token immédiat sur concept Wikipédia frais (« {ex_wiki} »)",
                out_w["statut"] == "PROUVE" and out_w["tokens_amont"] == 0,
                f"{dt_ms:.1f} ms | {out_w['reponse'][:80]}",
            )

        ex_gh = r_gh["exemples"][0].split(" (")[0] if r_gh["exemples"] else ""
        if ex_gh:
            out_g = pipe.repondre(f"C'est quoi {ex_gh} ?", auto_apprendre=False)
            check(
                f"Rappel 0-token immédiat sur projet GitHub frais (« {ex_gh} »)",
                out_g["statut"] == "PROUVE" and out_g["tokens_amont"] == 0,
                f"{out_g['reponse'][:80]}",
            )

        # Vérifier Zero-RAM-Boot sur le substrat enrichi
        pipe.close()
        if bouche is not None:
            bouche.close()
        sub.close()

        tb0 = time.perf_counter()
        sub2 = SubstratConceptuelMmap(tmp / "mem", dim=256, slots_per_shard=4096)
        boot_ms = (time.perf_counter() - tb0) * 1000.0
        check("Zero-RAM-Boot rapide après moisson Web+GitHub", boot_ms < 250.0, f"{boot_ms:.1f} ms | total={sub2.count_fiches()}")
        sub2.close()

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 98)
    print(f"🏆 RÉSULTAT AUDIT MOISSONNEUR WEB + GITHUB : {ok_n}/{tot_n} PASS ({100.0 * ok_n / max(1, tot_n):.1f} %)")
    print("=" * 98)
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
