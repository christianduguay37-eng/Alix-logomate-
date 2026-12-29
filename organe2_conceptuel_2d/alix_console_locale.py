"""Console Locale Souveraine d'Alix-Logomate (`alix_console_locale.py`).

100 % Souveraine en local (0 Transformer · 0 attention QKV · 0 KV-cache · 0 llama.cpp · 0 PyTorch · État O(1)) :
  - Organe 2 (CPU) : Substrat Conceptuel 2D `.mmap` persistant (`memoire/`, ~3 ms/req),
  - Organe 3 (GPU Intel Arc OpenCL natif, secours CPU AVX2 6 cœurs) : Hyper-Laser RWKV-7 G1 2.9B (`alix_rwkv7_2.9b_q4h.laser` / `q8.laser`),
  - Source `<CHERCHE>` optionnelle : mode hors-ligne pur (`/web off`) ou recherche Wikipedia FR (`/web on`),
  - Prise de terre humaine : `/trace`, `/mmap`, `/web on|off`, `/valider`, `/bruler <fausse piste>`, `/enseigner <texte>`.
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
for _p in (str(_HERE), str(_ORG3)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_rwkv7_laser_engine import AlixRwkv7LaserEngine, Rwkv7LaserAdapter
from boucle_apprentissage_infinie import AlixBoucleInfinie, LangageBancDeterministe, Rwkv7LocalAdapter
from mmap_conceptuel_2d import SubstratConceptuelMmap
from socle_initial_alix import initialiser_socle_alix


def _pick_default_laser() -> str:
    for base in (_HERE, _ORG3):
        for name in ("alix_rwkv7_2.9b_q4h.laser", "alix_rwkv7_2.9b_q8.laser", "alix_rwkv7_2.9b_q4.laser"):
            p = base / name
            if p.exists():
                return str(p)
    return str(_HERE / "alix_rwkv7_2.9b_q4h.laser")


def cherche_web_fr(sujet: str, timeout_s: float = 8.0) -> str | None:
    """Récupère un résumé factuel propre en français (API Wikipedia FR) pour nourrir Sens C sur `<CHERCHE>`."""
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
    ap = argparse.ArgumentParser(description="Console locale souveraine Alix-Logomate (.mmap 2D CPU × Hyper-Laser GPU OpenCL)")
    ap.add_argument("--store", type=str, default=str(_HERE / "memoire"))
    ap.add_argument("--laser", type=str, default=_pick_default_laser())
    ap.add_argument("--vocab", type=str, default=str(_HERE / "rwkv_vocab_v20230424.txt"))
    ap.add_argument("--backend", type=str, default="auto", choices=["auto", "gpu", "cpu"])
    ap.add_argument("--threads", type=int, default=6, help="Threads CPU max si secours CPU (6 par défaut anti-surchauffe)")
    ap.add_argument("--temp", type=float, default=0.0)
    ap.add_argument("--http-url", type=str, default="", help="Optionnel : serveur RWKV-7 HTTP externe")
    ap.add_argument("--web", action="store_true", help="Active la recherche web automatique sur <CHERCHE>")
    ap.add_argument("--offline-stub", action="store_true", help="Mode inspection .mmap 2D sans poids 2.9B")
    args = ap.parse_args()

    sub = SubstratConceptuelMmap(pathlib.Path(args.store), dim=256, max_slots=8192)
    if len(sub.fiches_by_id) == 0:
        initialiser_socle_alix(sub)

    laser_engine: AlixRwkv7LaserEngine | None = None
    if args.offline_stub:
        lang = LangageBancDeterministe()
        moteur_desc = "STUB INSPECTION (0 poids)"
    elif args.http_url:
        lang = Rwkv7LocalAdapter(base_url=args.http_url)
        moteur_desc = f"HTTP RWKV-7 ({args.http_url})"
    else:
        t0 = time.perf_counter()
        laser_engine = AlixRwkv7LaserEngine(args.laser, args.vocab, n_threads=args.threads, backend=args.backend)
        lang = Rwkv7LaserAdapter(laser_engine, temperature=args.temp)
        moteur_desc = (
            f"HYPER-LASER {laser_engine.backend.upper()} ({laser_engine.device_name} · "
            f"{pathlib.Path(args.laser).name} · init {(time.perf_counter()-t0)*1000:.0f} ms)"
        )

    alix = AlixBoucleInfinie(sub, lang, source_cherche=(cherche_web_fr if args.web else None))

    show_trace = False
    last_fiche_id: str | None = None

    print("=" * 96)
    print("🌿 ALIX-LOGOMATE — CONSOLE LOCALE SOUVERAINE (0 Transformer · 0 llama.cpp · O(1))")
    print(f"   Organe 2 (CPU) : {args.store} ({sub.stats()['total_fiches_mpos']} fiches M+, {sub.stats()['mmap_neg_brules']} brûlures M-)")
    print(f"   Organe 3       : {moteur_desc} | Web <CHERCHE> : {'ON' if args.web else 'OFF (hors-ligne)'}")
    print("   Commandes      : /trace | /mmap | /web on|off | /valider | /bruler <texte> | /enseigner <texte> | /quitter")
    print("=" * 96)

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
                print(f"  [Trace 2D : {'ON' if show_trace else 'OFF'}]")
                continue
            if low == "/mmap":
                st = sub.stats()
                print(f"  [Mémoire .mmap] {st['total_fiches_mpos']} fiches M+ | {st['mmap_neg_brules']} M- | {st['par_echelle']}")
                for fid, f in list(sub.fiches_by_id.items())[-12:]:
                    sl = sub.id_to_slot[fid]
                    print(f"    - [{f.echelle}] {f.concept} (B={sub.mem_pos.strengths[sl]:.2f}, val={f.validations_reelles}, cl={f.champ_lexical[:3]})")
                continue
            if low == "/web on":
                alix.source_cherche = cherche_web_fr
                print("  [Web <CHERCHE> : ACTIVÉ]")
                continue
            if low == "/web off":
                alix.source_cherche = None
                print("  [Web <CHERCHE> : DÉSACTIVÉ (100 % hors-ligne)]")
                continue
            if low == "/valider":
                if not last_fiche_id:
                    print("  [Aucune fiche active à valider]")
                else:
                    print("  [Prise de terre]", sub.confirmer_par_reel(last_fiche_id))
                continue
            if low.startswith("/bruler "):
                if not last_fiche_id:
                    print("  [Aucune fiche active pour la Règle du Feu M-]")
                else:
                    print("  [Règle du Feu M-]", sub.ajouter_brulure_mneg(last_fiche_id, user_in[8:].strip()))
                continue
            if low.startswith("/enseigner "):
                ext = user_in[11:].strip()
                res = alix.apprendre_extrait(ext, provenance="CHRISTIAN_DIRECT", validations_reelles=1)
                print(f"  [Gravure 1-coup : {res['status']}]")
                if res.get("raw_2d"):
                    print(res["raw_2d"])
                continue

            out = alix.interroger(user_in)
            if out["chaine"].fiches_actives:
                last_fiche_id = out["chaine"].fiches_actives[0].fiche_id
            if show_trace:
                print("  ── Trace 2D ──")
                for st_ln in out["chaine"].trace_etapes:
                    print("   ", st_ln)
                if out.get("apprentissage"):
                    print("   [Apprentissage .mmap]", out["apprentissage"]["status"])
                if isinstance(lang, Rwkv7LaserAdapter) and lang.last_stats:
                    print("   [Hyper-Laser]", lang.last_stats)
            print(f"\nAlix > {out['reponse']}")
    finally:
        if laser_engine is not None:
            laser_engine.close()
        sub.close()


if __name__ == "__main__":
    main()
