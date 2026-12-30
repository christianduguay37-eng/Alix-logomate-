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
from etat_interne_veralume import EtatInterneVeralume
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import (
    PLAYBOOKS_OR_DIR,
    MemoireProceduraleMmap,
    parser_commande_apprendre_procedure,
)
from meta_apprenant_0token import MetaApprenant0Token
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moisson_langue_machine import executer_moisson_complete
from moteur_scenarios_0token import MemoireScenariosMmap, charger_cas_json_et_predire
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from professeur_playbooks_or import forger_et_sceller_playbooks_or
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
    ap.add_argument("--store-procedures", type=str, default=str(_HERE / "memoire_procedurale"))
    ap.add_argument("--store-scenarios", type=str, default=str(_HERE / "memoire_scenarios"))
    ap.add_argument("--store-meta", type=str, default=str(_HERE / "memoire_meta"))
    ap.add_argument("--store-etat", type=str, default=str(_HERE / "memoire_etat_interne"))
    ap.add_argument("--no-exec-pc", action="store_true", help="N'exécute pas automatiquement les outils PC en lecture seule (affiche uniquement <OP_JSON>)")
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
    mem_proc = MemoireProceduraleMmap(pathlib.Path(args.store_procedures), dim=256, max_slots=4096)
    if mem_proc.stats()["total_procedures"] == 0:
        if list(PLAYBOOKS_OR_DIR.glob("*.jsonl")):
            mem_proc.importer_cartouches_dossier(PLAYBOOKS_OR_DIR)
        else:
            forger_et_sceller_playbooks_or(mem_proc)
    mem_scen = MemoireScenariosMmap(pathlib.Path(args.store_scenarios), dim=256, max_slots=4096)
    meta_app = MetaApprenant0Token(pathlib.Path(args.store_meta), dim=256, max_slots=4096)
    etat_v = EtatInterneVeralume(pathlib.Path(args.store_etat), dim=256, max_slots=2048)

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
        memoire_procedurale=mem_proc,
        memoire_scenarios=mem_scen,
        meta_apprenant=meta_app,
        etat_interne=etat_v,
        enable_web=args.web,
    )

    def _confirmer_humain(op: str, spec: dict) -> bool:
        cible = spec.get("target") or spec.get("path") or ""
        rep_c = input(f"\n🛡️ [CONFIRMATION HUMAINE TH117] Autoriser `{op}` sur « {cible} » ? [o/N] > ").strip().lower()
        return rep_c in ("o", "oui", "y", "yes")

    show_trace = False
    print("=" * 98)
    print("🌿 ALIX-LOGOMATE — VRAI FLUX AMONT (0-TOKEN) -> BOUCHE (AVAL UNIQUEMENT)")
    print(f"   Organes Amont : {pipe.organes_actifs()}")
    print(f"   Bouche Aval   : {bouche_desc}")
    print(f"   Playbooks OR  : {mem_proc.stats()['total_procedures']} procédures exécutables (.mmap)")
    print(f"   État Vivant   : {etat_v.resume_compact()}")
    print(f"   Web 0-LLM     : {'ON' if args.web else 'OFF (100 % hors-ligne)'}")
    print("   Commandes     : /trace | /organes | /mmap | /cartouches | /playbooks | /diag | /journal_pc")
    print("                   /scenarios | /scenario_json <fichier> | /maj_scenario | /verdict_scenario | /brier")
    print("                   /meta | /lacunes | /etudier [sujet] | /candidates_or | /approuver_candidate <concept>")
    print("                   /apprendre_procedure <Titre :: Etape 1 | Etape 2 :: INTERDIT: ...> | /save_doc [nom.txt]")
    print("                   /promouvoir <concept> | /enseigner <sujet>::<texte> | /corriger <phrase> | /th117 stop|start | /quitter")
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
                    lac_p = meta_app.enregistrer_lacune("FRICTION_PAROLE", last_out["question"], question_brute=last_out["question"])
                    if lac_p and lac_p.get("lid"):
                        meta_app.marquer_lacune_resolue(lac_p["lid"], "Corrigé 1-coup M+/M- en Bouche Vivante")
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
            if low == "/meta":
                print("  [Méta-Apprenant 0-Token]", json.dumps(meta_app.rapport_meta(), ensure_ascii=False, indent=2))
                continue
            if low == "/lacunes":
                ams = meta_app.diagnostiquer_angles_morts(12)
                print(f"  [Angles morts prioritaires : {len(ams)}]")
                for a in ams:
                    print(f"    - [{a['type_lacune']}] prio={a['priorite']} (x{a['occurrences']}) : {a['sujet']}")
                continue
            if low == "/etudier" or low.startswith("/etudier "):
                suj_ex = user_in[8:].strip()
                res_et = meta_app.session_etude_autonome(
                    sub,
                    pipe._cascade_sources,
                    immunite=pipe.immunite,
                    sujets_explicites=([suj_ex] if suj_ex else None),
                    max_items=4,
                )
                print("  [Session d'étude autonome (SEUIL + Auto-Examen 5 Portes)]", json.dumps(res_et, ensure_ascii=False, indent=2))
                continue
            if low == "/candidates_or":
                cands = meta_app.lister_candidates_or()
                print(f"  [Fiches SEUIL ayant passé l'auto-examen — En attente de validation humaine ({len(cands)})]")
                for c in cands:
                    print(f"    - {c['concept']} ({c['fiche_id']}) | statut={c['statut']} | score={c['score_examen']} | sources={c['nb_sources']}")
                continue
            if low.startswith("/approuver_candidate "):
                cible_c = user_in[21:].strip()
                print("  [Approbation humaine SEUIL -> OR]", json.dumps(meta_app.approuver_candidate_humain(cible_c, sub), ensure_ascii=False))
                continue
            if low == "/scenarios":
                print("  [Journal Scénarios & Calibration Brier]", json.dumps(mem_scen.rapport_brier(), ensure_ascii=False))
                for sc in mem_scen.lister_scenarios(12):
                    print(f"    - {sc['sid']} [{sc['statut']} · {sc['zoom']}] favori={sc['favori']} | verdict={sc['outcome']} | brier={sc['brier']} | {sc['title'][:50]}")
                continue
            if low == "/brier":
                print("  [Calibration Brier & Fiabilité Couches]", json.dumps(mem_scen.rapport_brier(), ensure_ascii=False, indent=2))
                continue
            if low.startswith("/scenario_json "):
                p_json = user_in[15:].strip().strip('"')
                try:
                    r_j = charger_cas_json_et_predire(p_json, memoire_scenarios=mem_scen)
                    print(f"\nAlix > {r_j['texte']}")
                except Exception as exc:
                    print(f"  [Erreur /scenario_json] {exc}")
                continue
            if low.startswith("/maj_scenario "):
                # Format : /maj_scenario SC-0001 PHYSIQUE ScenA=0.8,ScenB=-0.4 :: Nouvel événement observé
                body = user_in[14:].strip()
                head, pat = (body.split("::", 1) if "::" in body else (body, "Mise à jour terrain"))
                toks = head.strip().split()
                if len(toks) < 3:
                    print("  [Format] /maj_scenario SC-0001 <COUCHE> ScenA=0.8,ScenB=-0.3 :: Description événement")
                else:
                    sid_m, lay_m, sup_raw = toks[0], toks[1], toks[2]
                    sup_map = {}
                    for kv in sup_raw.split(","):
                        if "=" in kv:
                            k, v = kv.split("=", 1)
                            sup_map[k.strip()] = float(v.strip().replace(",", "."))
                    try:
                        r_maj = mem_scen.mettre_a_jour_bayesien(sid_m, lay_m, pat.strip(), sup_map)
                        print("  [Mise à jour bayésienne OK]", json.dumps(r_maj, ensure_ascii=False))
                    except Exception as exc:
                        print(f"  [Erreur /maj_scenario] {exc}")
                continue
            if low.startswith("/verdict_scenario "):
                toks = user_in[18:].strip().split(maxsplit=1)
                if len(toks) < 2:
                    print("  [Format] /verdict_scenario SC-0001 <nom_du_scenario_reel>")
                else:
                    try:
                        r_ver = mem_scen.enregistrer_verdict(toks[0], toks[1])
                        if r_ver.get("brier_final", 0.0) > 0.18:
                            meta_app.enregistrer_lacune("DERIVE_PREVISION", f"Calibration Brier {toks[0]} ({r_ver['outcome']})")
                        print("  [Verdict & Calibration Brier M+/M- OK]", json.dumps(r_ver, ensure_ascii=False, indent=2))
                    except Exception as exc:
                        print(f"  [Erreur /verdict_scenario] {exc}")
                continue
            if low == "/playbooks":
                st_pr = mem_proc.stats()
                print(f"  [Mémoire Procédurale .mmap] {st_pr['total_procedures']} procédures | tiers={st_pr['par_tier']} | domaines={st_pr['par_domaine']}")
                for it in mem_proc.lister():
                    print(f"    - [{it['tier']}] ({it['domaine']}) {it['titre']}")
                continue
            if low == "/diag":
                r_diag = pipe.executer_action_pc({"op": "diag_pc", "target": "localhost"})
                print(f"\nAlix [OUTIL PC · {r_diag.statut} · {r_diag.elapsed_ms:.1f} ms] >\n{r_diag.resume}")
                continue
            if low == "/journal_pc":
                print("  [Journal Outils PC SHA-256]", json.dumps(pipe.executeur_pc.verifier_journal_sha256(), ensure_ascii=False))
                continue
            if low in ("/th117 stop", "/th117 off"):
                ok_s = pipe.immunite.arreter_urgence() if pipe.immunite else False
                print(f"  [Gardien TH117] ARRÊT D'URGENCE ACTIVÉ (ok={ok_s}) — toute action PC est bloquée.")
                continue
            if low in ("/th117 start", "/th117 on"):
                ok_r = pipe.immunite.relancer_gardien() if pipe.immunite else False
                print(f"  [Gardien TH117] RÉARMÉ par Christian (ok={ok_r}).")
                continue
            if low == "/save_doc" or low.startswith("/save_doc "):
                if last_out is None or not (last_out["preuve"].details or {}).get("est_document"):
                    print("  [Aucun document opérationnel récent à enregistrer]")
                    continue
                nom_f = user_in[9:].strip() or last_out["preuve"].details.get("nom_fichier_suggere") or "document_alix.txt"
                r_w = pipe.executer_action_pc(
                    {"op": "write_doc", "target": nom_f, "content": last_out["reponse"]},
                    confirm_fn=_confirmer_humain,
                )
                print(f"  [Sauvegarde Document : {r_w.statut}] {r_w.resume}")
                continue
            if low == "/apprendre_procedure" or low.startswith("/apprendre_procedure "):
                body = user_in[20:].strip()
                if body:
                    parsed = parser_commande_apprendre_procedure(body)
                    if parsed is None:
                        print("  [Format] /apprendre_procedure Titre :: Etape 1 | Etape 2 | Etape 3 [:: VERIF: ...] [:: INTERDIT: ...]")
                    else:
                        grav = mem_proc.apprendre_procedure(**parsed)
                        print(f"  [Playbook OR gravé en 1 coup : {grav}]")
                else:
                    print("  [Mode guidé — Enseigner une procédure OR en 1 coup]")
                    t_p = input("    Titre de la procédure       : ").strip()
                    e_p = [x.strip() for x in input("    Étapes (séparées par |)     : ").split("|") if x.strip()]
                    d_p = [x.strip() for x in input("    Mots déclencheurs (|) [opt] : ").split("|") if x.strip()]
                    v_p = [x.strip() for x in input("    Vérifications (|) [opt]     : ").split("|") if x.strip()]
                    m_p = [x.strip() for x in input("    Interdits M- (|) [opt]      : ").split("|") if x.strip()]
                    grav = mem_proc.apprendre_procedure(
                        titre=t_p, etapes=e_p, declencheurs=d_p or None, verifications=v_p or None, interdits_mneg=m_p or None
                    )
                    print(f"  [Playbook OR gravé en 1 coup : {grav}]")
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
                    meta_app.enregistrer_resultat_strategie("ENSEIGNEMENT_DIRECT_CHRISTIAN", succes_examen=True)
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
                if out.get("etat_interne"):
                    print(f"  ── État VERALUME : {out['etat_interne']} ──")
            print(f"\nAlix > {out['reponse']}")
            if out.get("initiative_proposee"):
                init_p = out["initiative_proposee"]
                print(f"\n  💡 [Initiative d'état · {init_p['type']}] {init_p['message']}")
            elif out.get("piste_curiosite"):
                pc = out["piste_curiosite"]
                print(f"\n  🔎 [Curiosité · β₂*] {pc['message']}")
            if out["statut"] == "ACTION_PC" and not args.no_exec_pc:
                op_spec = (out["preuve"].details or {}).get("op_pc")
                if isinstance(op_spec, dict):
                    res_pc = pipe.executer_action_pc(op_spec, confirm_fn=_confirmer_humain)
                    print(f"\n[OUTIL PC · {res_pc.op} · {res_pc.statut} · {res_pc.elapsed_ms:.1f} ms · sha256={res_pc.entry_hash[:12]}]")
                    print(res_pc.resume)
    finally:
        pipe.close()
        if laser_engine is not None:
            laser_engine.close()
        if bouche_vivante is not None:
            bouche_vivante.close()
        etat_v.close()
        meta_app.close()
        mem_scen.close()
        mem_proc.close()
        mem_pratique.close()
        sub.close()


if __name__ == "__main__":
    main()
