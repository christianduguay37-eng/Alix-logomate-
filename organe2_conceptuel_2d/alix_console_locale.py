"""Console Locale Souveraine d'Alix-Logomate (`alix_console_locale.py`).

Vrai flux Amont -> Aval (0-Token en Amont · Bouche en Aval Uniquement) :
  - AMONT (100 % 0-token, CPU) :
      LMH Normaliseur QC -> Traducteur_Sens -> AlixLogomate V17 (Hadès C99, Poséidon, SymPy)
      -> Substrat Conceptuel 2D `.mmap` (M+/M-) -> 10 Cartouches C99 (`alix_core.dll`)
      -> Distillateur Amont 0-LLM (`distillateur_amont_0llm.py`).
  - AVAL (LA BOUCHE UNIQUEMENT — jamais en amont) :
      * `--bouche zero`  : 0 neurone, 0 token (`alix_synthese.py` + synthèse déterministe)
      * `--bouche rwkv7` : Hyper-Laser GPU OpenCL RWKV-7 2.9B (`Q4H`, état O(1), voix QC 50/50)
                           sous garde d'invariance du signe logique.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time
import urllib.parse
import urllib.request

_HERE = pathlib.Path(__file__).resolve().parent
_ORG3 = _HERE.parent / "organe3_parole_rwkv7"
for _p in (str(_HERE), str(_ORG3), r"C:\Alix\Alix_Souveraine"):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_logomate_pipeline import AlixLogomatePipeline
from alix_rwkv7_laser_engine import AlixRwkv7LaserEngine, Rwkv7LaserAdapter
from bouche_vivante_mmap import BoucheVivanteMmap
from cartouches_or import CARTOUCHES_DIR, installer_toutes_cartouches_or
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from memoire_pratique_mmap import MemoirePratiqueMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moisson_langue_machine import executer_moisson_complete
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from socle_initial_alix import initialiser_socle_alix


def _pick_default_laser() -> str:
    for base in (_HERE, _ORG3, pathlib.Path(r"C:\Alix\Alix_Souveraine")):
        for name in ("alix_rwkv7_2.9b_q4h.laser", "alix_rwkv7_2.9b_q8.laser", "alix_rwkv7_2.9b_q4.laser"):
            p = base / name
            if p.exists():
                return str(p)
    return str(_HERE / "alix_rwkv7_2.9b_q4h.laser")


def _pick_default_vocab() -> str:
    for base in (_HERE, _ORG3, pathlib.Path(r"C:\Alix\Alix_Souveraine")):
        p = base / "rwkv_vocab_v20230424.txt"
        if p.exists():
            return str(p)
    return str(_HERE / "rwkv_vocab_v20230424.txt")


def cherche_web_fr(sujet: str, timeout_s: float = 8.0) -> str | None:
    """Récupère un résumé factuel propre en français (API Wikipedia FR) pour la distillation 0-LLM."""
    try:
        q = urllib.parse.quote(sujet.strip())
        url_search = f"https://fr.wikipedia.org/w/api.php?action=opensearch&search={q}&limit=1&namespace=0&format=json"
        req = urllib.request.Request(url_search, headers={"User-Agent": "AlixLogomate/1.0"})
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            res = json.loads(r.read().decode("utf-8"))
        if not res or len(res) < 2 or not res[1]:
            return None
        title = urllib.parse.quote(res[1][0])
        url_sum = f"https://fr.wikipedia.org/api/rest_v1/page/summary/{title}"
        req2 = urllib.request.Request(url_sum, headers={"User-Agent": "AlixLogomate/1.0"})
        with urllib.request.urlopen(req2, timeout=timeout_s) as r2:
            data = json.loads(r2.read().decode("utf-8"))
        ext = (data.get("extract") or "").strip()
        return ext[:650] if ext else None
    except Exception:
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Console locale souveraine Alix-Logomate (100 % 0-Token Amont -> Bouche Vivante .mmap)")
    ap.add_argument("--store", type=str, default=str(_HERE / "memoire"))
    ap.add_argument("--store-parole", type=str, default=str(_HERE / "memoire_parole"))
    ap.add_argument("--store-pratique", type=str, default=str(_HERE / "memoire_pratique"))
    ap.add_argument("--bouche", type=str, default="vivante", choices=["vivante", "zero", "rwkv7"], help="Bouche aval : vivante (0-token .mmap, défaut), zero (brut), ou rwkv7 (hérité)")
    ap.add_argument("--laser", type=str, default=_pick_default_laser())
    ap.add_argument("--vocab", type=str, default=_pick_default_vocab())
    ap.add_argument("--backend", type=str, default="auto", choices=["auto", "gpu", "cpu"])
    ap.add_argument("--threads", type=int, default=6)
    ap.add_argument("--temp", type=float, default=0.0)
    ap.add_argument("--web", action="store_true", help="Active l'apprentissage 0-LLM via Wikipedia FR sur ABSTENTION")
    args = ap.parse_args()

    sub = SubstratConceptuelMmap(pathlib.Path(args.store), dim=256, slots_per_shard=4096)
    if sub.count_fiches() == 0:
        initialiser_socle_alix(sub)
        if not list(CARTOUCHES_DIR.glob("*.jsonl")):
            forger_et_sceller_cartouches_or(sub)
        else:
            installer_toutes_cartouches_or(sub)

    mem_pratique = MemoirePratiqueMmap(pathlib.Path(args.store_pratique), dim=256, max_slots=16384)

    laser_engine: AlixRwkv7LaserEngine | None = None
    bouche_vivante: BoucheVivanteMmap | None = None
    bouche_adapter = None
    if args.bouche == "vivante":
        p_parole = pathlib.Path(args.store_parole)
        bouche_vivante = BoucheVivanteMmap(p_parole)
        if bouche_vivante.stats()["constructions_actives_mpos"] == 0:
            bouche_vivante.close()
            executer_moisson_complete(p_parole)
            bouche_vivante = BoucheVivanteMmap(p_parole)
        st_p = bouche_vivante.stats()
        bouche_adapter = bouche_vivante
        bouche_desc = (
            f"BOUCHE VIVANTE .MMAP (0 token · 0 GPU · {st_p['lexique_morpho']:,} mots morpho · "
            f"{st_p['collocations_fr_qc']:,} collocations · {st_p['constructions_actives_mpos']} constructions M+)"
        )
    elif args.bouche == "rwkv7":
        t0 = time.perf_counter()
        laser_engine = AlixRwkv7LaserEngine(args.laser, args.vocab, n_threads=args.threads, backend=args.backend)
        bouche_adapter = Rwkv7LaserAdapter(laser_engine, temperature=args.temp)
        bouche_desc = f"HÉRITÉ — HYPER-LASER {laser_engine.backend.upper()} ({laser_engine.device_name} · {pathlib.Path(args.laser).name} · {(time.perf_counter()-t0)*1000:.0f} ms)"
    else:
        bouche_desc = "NIVEAU 0 — BRUT DÉTERMINISTE (0 neurone · 0 token · 0 W GPU)"

    pipe = AlixLogomatePipeline(
        substrat_2d=sub,
        bouche=bouche_adapter,
        memoire_pratique=mem_pratique,
        enable_web=args.web,
    )

    show_trace = False
    print("=" * 98)
    print("🌿 ALIX-LOGOMATE — VRAI FLUX AMONT (0-TOKEN) -> BOUCHE (AVAL UNIQUEMENT)")
    print(f"   Organes Amont : {pipe.organes_actifs()}")
    print(f"   Bouche Aval   : {bouche_desc}")
    print(f"   Web 0-LLM     : {'ON' if args.web else 'OFF (100 % hors-ligne)'}")
    print("   Commandes     : /trace | /organes | /mmap | /cartouches | /promouvoir <concept> | /parole | /corriger <phrase> | /web on|off | /enseigner <sujet>::<texte> | /quitter")
    print("=" * 98)

    last_out = None
    try:
        while True:
            try:
                user_in = input("\nChristian > ").strip()
            except EOFError:
                break
            if not user_in:
                continue
            low = user_in.lower()
            if low in ("/quitter", "/quit", "/exit"):
                break
            if low == "/trace":
                show_trace = not show_trace
                print(f"  [Trace : {'ON' if show_trace else 'OFF'}]")
                continue
            if low == "/organes":
                print(" ", json.dumps(pipe.organes_actifs(), ensure_ascii=False, indent=2))
                continue
            if low == "/mmap":
                st = sub.stats()
                print(f"  [Mémoire Concepts .mmap] {st['total_fiches_mpos']} fiches ({st['mmap_pos_shards']} shards) | {st['mmap_neg_brules']} M- | tiers={st['par_tier']}")
                continue
            if low == "/cartouches":
                st = sub.stats()
                print(f"  [Cartouches OR vs Sas SEUIL] tiers={st['par_tier']} | LRU_RAM={st['lru_ram_fiches']}")
                print(" ", json.dumps(st["par_cartouche"], ensure_ascii=False, indent=2))
                continue
            if low.startswith("/promouvoir "):
                cible = user_in[12:].strip()
                print(f"  [Promotion SEUIL -> OR] {sub.promouvoir_vers_or(cible)}")
                continue
            if low == "/parole":
                if bouche_vivante is None:
                    print("  [Bouche Vivante inactive]")
                else:
                    print(" ", json.dumps(bouche_vivante.stats(), ensure_ascii=False, indent=2))
                continue
            if low.startswith("/corriger "):
                if bouche_vivante is None or last_out is None:
                    print("  [Rien à corriger ou Bouche Vivante inactive]")
                else:
                    bonne = user_in[10:].strip()
                    old_cid = (last_out.get("meta_bouche") or {}).get("cid")
                    res_c = bouche_vivante.enseigner_correction(
                        last_out["preuve"],
                        bonne,
                        mauvaise_cid=old_cid,
                        mauvaise_sortie=last_out["reponse"],
                        cycle="CORRECTION_CHRISTIAN",
                    )
                    print(f"  [École Parole 1-coup] {res_c}")
                continue
            if low == "/web on":
                pipe._cascade_sources.enable_web = True
                print("  [Web Ouvert 0-LLM : ACTIVÉ]")
                continue
            if low == "/web off":
                pipe._cascade_sources.enable_web = False
                print("  [Web Ouvert 0-LLM : DÉSACTIVÉ (Cathédrale + Wiki FR hors-ligne toujours actifs)]")
                continue
            if low.startswith("/enseigner "):
                body = user_in[11:].strip()
                sujet, ext = (body.split("::", 1) if "::" in body else ("", body))
                fiche, raw_2d, errs = distiller_en_alix_2d_0llm(ext.strip(), sujet=sujet.strip(), provenance="CHRISTIAN_DIRECT")
                if fiche is None:
                    print(f"  [Distillation 0-LLM échouée] {errs}")
                else:
                    fiche.validations_reelles = 3
                    grav = sub.graver_1shot(fiche, tier="OR", cartouche="enseigne_christian")
                    print(f"  [Gravure 1-coup OR 0-LLM : {grav['status']}]\n{raw_2d}")
                continue

            out = pipe.repondre(user_in)
            last_out = out
            if show_trace:
                print(
                    f"  ── Amont : organe={out['organe_source']} | statut={out['statut']} | "
                    f"signe={out['signe_logique']} | tokens_amont={out['tokens_amont']} | {out['elapsed_amont_ms']:.2f} ms ──"
                )
                print(f"  ── Bouche : {out['meta_bouche']} ──")
            print(f"\nAlix > {out['reponse']}")
    finally:
        pipe.close()
        if laser_engine is not None:
            laser_engine.close()
        if bouche_vivante is not None:
            bouche_vivante.close()
        mem_pratique.close()
        sub.close()


if __name__ == "__main__":
    main()
