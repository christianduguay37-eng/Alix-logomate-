"""Console Locale Souveraine d'Alix (`C:\\Alix\\Alix_Souveraine\\alix_console_locale.py`).

Branche en local sur ton Lunar Lake (0 Cloud obligatoire · 0 Transformer · État O(1)) :
  - Organe 2 : Ton Substrat Conceptuel 2D `.mmap` persistant (`C:\\Alix\\Alix_Souveraine\\memoire\\`),
  - Organe 3 : `RWKV-7 G1 2.9B` Alix QC 50/50 (`Alix_RWKV7_2.9B_QC5050_Q5_K_M.gguf`) via `llama-server`,
  - Source `<CHERCHE>` optionnelle : mode hors-ligne pur (`/web off`) ou recherche Wikipedia/DuckDuckGo (`/web on`),
  - Prise de terre humaine : `/trace`, `/mmap`, `/valider`, `/bruler <fausse piste>`, `/enseigner <texte>`.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import urllib.parse
import urllib.request

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from boucle_apprentissage_infinie import AlixBoucleInfinie, LangageBancDeterministe, Rwkv7LocalAdapter
from mmap_conceptuel_2d import SubstratConceptuelMmap
from socle_initial_alix import initialiser_socle_alix


def cherche_web_fr(sujet: str, timeout_s: float = 8.0) -> str | None:
    """Récupère un résumé factuel propre en français (API Wikipedia FR) pour nourrir Sens C sur `<CHERCHE>`."""
    try:
        q = urllib.parse.quote(sujet.strip())
        url_search = f"https://fr.wikipedia.org/w/api.php?action=opensearch&search={q}&limit=1&namespace=0&format=json"
        req = urllib.request.Request(url_search, headers={"User-Agent": "AlixSouveraine/1.0"})
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            res = json.loads(r.read().decode("utf-8"))
        if not res or len(res) < 2 or not res[1]:
            return None
        title = urllib.parse.quote(res[1][0])
        url_sum = f"https://fr.wikipedia.org/api/rest_v1/page/summary/{title}"
        req2 = urllib.request.Request(url_sum, headers={"User-Agent": "AlixSouveraine/1.0"})
        with urllib.request.urlopen(req2, timeout=timeout_s) as r2:
            data = json.loads(r2.read().decode("utf-8"))
        ext = (data.get("extract") or "").strip()
        return ext[:650] if ext else None
    except Exception:
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description="Console locale souveraine Alix (.mmap 2D + RWKV-7 2.9B)")
    ap.add_argument("--store", type=str, default=str(_HERE / "memoire"))
    ap.add_argument("--rwkv-url", type=str, default="http://127.0.0.1:8080")
    ap.add_argument("--web", action="store_true", help="Active la recherche web automatique sur <CHERCHE>")
    ap.add_argument("--offline-stub", action="store_true", help="Mode test sans llama-server (inspection .mmap 2D)")
    args = ap.parse_args()

    sub = SubstratConceptuelMmap(pathlib.Path(args.store), dim=256, max_slots=8192)
    if len(sub.fiches_by_id) == 0:
        initialiser_socle_alix(sub)

    lang = LangageBancDeterministe() if args.offline_stub else Rwkv7LocalAdapter(base_url=args.rwkv_url)
    alix = AlixBoucleInfinie(sub, lang, source_cherche=(cherche_web_fr if args.web else None))

    show_trace = False
    last_fiche_id: str | None = None

    print("=" * 84)
    print("🌿 ALIX SOUVERAINE — CONSOLE LOCALE (.mmap 2D Vivant × RWKV-7 2.9B · 0 Transformer)")
    print(f"   Mémoire : {args.store} ({sub.stats()['total_fiches_mpos']} fiches M+, {sub.stats()['mmap_neg_brules']} brûlures M-)")
    print(f"   Moteur  : {'STUB INSPECTION' if args.offline_stub else args.rwkv_url} | Web <CHERCHE> : {'ON' if args.web else 'OFF (hors-ligne)'}")
    print("   Commandes : /trace | /mmap | /web on|off | /valider | /bruler <texte> | /enseigner <texte> | /quitter")
    print("=" * 84)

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
            print(f"\nAlix > {out['reponse']}")
    finally:
        sub.close()


if __name__ == "__main__":
    main()
