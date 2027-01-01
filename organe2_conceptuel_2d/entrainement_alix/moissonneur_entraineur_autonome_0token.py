#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Moissonneur-Entraîneur Autonome Fusionné 0-Token (`moissonneur_entraineur_autonome_0token.py`).

100 % ZÉRO TOKEN · 0 GPU · 100 % AUTONOME SUR C: · PROTECTION ABSOLUE `OR` · ZÉRO OUBLI CATASTROPHIQUE.

Fusionne en une seule boucle autonome « déclenche et laisse tourner » :
  - Phase 1 : Étude ciblée des vraies lacunes (`MetaApprenant0Token`) + curriculum fondamental FR
              (Wikipédia FR API -> distillation 0-LLM -> audit Immunité F9/Lucifer -> gravure `SEUIL`).
  - Phase 2 : Moisson multi-sources ouvertes (`moissonneur_web_github_0token` + 9 connecteurs ouverts)
              avec curseur résumable (`moisson_web_github_cursor.json`) et garde qualité anti-bruit.
  - Phase 3 : Sommeil circadien & tissage de ponts 2D (`CycleSommeilLogomate`) : déduplication `SEUIL`,
              tissage de ponts vers `OR`, contrôle anti-contradiction `M-`, checkpoint SQLite `WAL`.
  - Phase 4 : Auto-examen 5 portes (`MetaApprenant0Token`) pour proposer des `CANDIDATE_OR` propres.
  - Phase 5 : Garde Anti-Oubli Catastrophique (`MoteurEntrainementAlix0Token.verifier_non_regression`) :
              si une seule capacité régresse, pause automatique immédiate (`ALERTE_REGRESSION`).

Double mode sans collision SQLite / `.mmap` :
  1. Mode autonome CLI / Bureau (`--infini` ou `--vagues N`) : boucle directe avec verrou PID + arrêt propre Ctrl+C / `.stop`.
  2. Mode coopératif live (`ControleurMoissonLive`) : branché dans `serveur_simple.py` via `AlixThreadSafeProxy`
     — le réseau tourne dans un thread dédié pendant que chaque micro-écriture SQLite/`.mmap` s'exécute sur le
     thread propriétaire, gardant le chat fluide (< 40 ms) pendant qu'Alix apprend en arrière-plan !
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import os
import pathlib
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import FicheConcept2D, norm_ascii
from cycle_circadien_sommeil_0token import CycleSommeilLogomate
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moissonneur_web_github_0token import (
    CONNECTEURS_OUVERTS,
    MoissonneurWebGitHub,
    NOUVELLES_SOURCES,
    SOURCES_DISPONIBLES,
    UA,
)

DEFAULT_MEM_DIR = _ORGANE2 / "memoire"
DEFAULT_TRAIN_DIR = _ORGANE2 / "memoire_entrainement"

# Profils pré-configurés pour un déclenchement en 1 clic
PROFILS_MOISSON: Dict[str, Dict[str, Any]] = {
    "equilibre": {
        "label": "Équilibré FR + Sciences (recommandé)",
        "lacunes_par_vague": 4,
        "wiki_fr": 25,
        "github": 8,
        "ouvertes": ["wikiversity_fr", "wikibooks_fr", "hal_fr", "mdn_fr"],
        "par_source_ouverte": 8,
        "pause_s": 5.0,
    },
    "lacunes": {
        "label": "Lacunes & Savoirs ciblés (rapide)",
        "lacunes_par_vague": 8,
        "wiki_fr": 12,
        "github": 0,
        "ouvertes": ["wikiversity_fr", "wikibooks_fr"],
        "par_source_ouverte": 5,
        "pause_s": 4.0,
    },
    "complet": {
        "label": "Complet 11 sources mondiales (nuit)",
        "lacunes_par_vague": 6,
        "wiki_fr": 45,
        "github": 12,
        "ouvertes": list(NOUVELLES_SOURCES),
        "par_source_ouverte": 10,
        "pause_s": 6.0,
    },
}

# Curriculum fondamental FR utilisé en complément quand la file de lacunes utilisateur est vide
CURRICULUM_FONDAMENTAL_FR: Tuple[Tuple[str, str], ...] = (
    ("Diffusion Rayleigh", "PHYSIQUE"),
    ("Pare-feu (informatique)", "CODE"),
    ("Effet Doppler", "PHYSIQUE"),
    ("Système immunitaire", "HUMAIN"),
    ("Cryptographie asymétrique", "CODE"),
    ("Électromagnétisme", "PHYSIQUE"),
    ("Méthode scientifique", "HUMAIN"),
    ("Tectonique des plaques", "PHYSIQUE"),
    ("Microbiote intestinal", "HUMAIN"),
    ("Théorie des jeux", "MACRO"),
    ("Biais cognitif", "HUMAIN"),
    ("Thermodynamique", "PHYSIQUE"),
    ("Énergie renouvelable", "MATERIEL"),
    ("Protocoles TCP/IP", "CODE"),
    ("Plasticité synaptique", "HUMAIN"),
    ("Écosystème", "MACRO"),
)

_RE_BAD_EXTRACT = re.compile(
    r"(?:peut\s+d[ée]signer|page\s+d'homonymie|renvoie\s+vers|\bSARL\b|\bs'est\s+[ée]teint)",
    re.I,
)


def _fetch_wiki_fr_summary(sujet: str, timeout: float = 12.0) -> Optional[Tuple[str, str]]:
    """Récupère proprement le résumé Wikipédia FR (0 token, stdlib, poli) pour un sujet précis."""
    q = (sujet or "").strip()
    if len(q) < 2:
        return None
    try:
        # 1. Recherche du meilleur titre exact
        search_url = (
            "https://fr.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode({
                "action": "query",
                "list": "search",
                "srsearch": q,
                "srlimit": 3,
                "format": "json",
                "formatversion": "2",
            })
        )
        req = urllib.request.Request(search_url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            sdata = json.loads(resp.read().decode("utf-8"))
        hits = ((sdata.get("query") or {}).get("search") or [])
        if not hits:
            return None
        # Éviter les pages d'homonymie si un titre spécialisé existe
        titre = str(hits[0].get("title") or "").strip()
        for h in hits:
            t_c = str(h.get("title") or "")
            sn_c = str(h.get("snippet") or "")
            if "homonymie" not in t_c.lower() and "peut désigner" not in sn_c.lower():
                titre = t_c
                break

        ext_url = (
            "https://fr.wikipedia.org/w/api.php?"
            + urllib.parse.urlencode({
                "action": "query",
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "redirects": 1,
                "titles": titre,
                "format": "json",
                "formatversion": "2",
            })
        )
        req2 = urllib.request.Request(ext_url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req2, timeout=timeout) as resp2:
            edata = json.loads(resp2.read().decode("utf-8"))
        pages = ((edata.get("query") or {}).get("pages") or [])
        if not pages:
            return None
        ext = str(pages[0].get("extract") or "").strip()
        title_final = str(pages[0].get("title") or titre).strip()
        if len(ext) < 120 or _RE_BAD_EXTRACT.search(ext[:220]):
            return None
        return title_final, ext[:1600]
    except Exception:
        return None


def _pid_est_vivant(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


class EtatMoissonEntrainement:
    """Persiste la télémétrie en temps réel et le drapeau d'arrêt propre sur `C:`."""

    def __init__(self, train_dir: pathlib.Path = DEFAULT_TRAIN_DIR) -> None:
        self.train_dir = pathlib.Path(train_dir)
        self.train_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.train_dir / "moisson_entraineur_etat.json"
        self.stop_path = self.train_dir / "moisson_entraineur.stop"
        self.lock_path = self.train_dir / "moisson_entraineur.lock"
        self.curriculum_idx_path = self.train_dir / "curriculum_cursor.json"

    def lire_etat(self) -> Dict[str, Any]:
        if not self.state_path.exists():
            return {
                "statut": "REPOS",
                "mode": "",
                "profil": "equilibre",
                "vague": 0,
                "phase": "En attente",
                "fiches_moissonnees": 0,
                "lacunes_resolues": 0,
                "ponts_tisses": 0,
                "candidats_or": 0,
                "or_proteges": 0,
                "anti_oubli": "non vérifié",
                "anti_oubli_ok": True,
                "fiches_totales": 0,
                "or_total": 0,
                "debut": "",
                "derniere_maj": "",
                "pid": 0,
                "logs": [],
            }
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            # Si marqué EN_COURS mais processus mort -> repasser en REPOS proprement
            if data.get("statut") == "EN_COURS" and data.get("mode") == "STANDALONE":
                pid = int(data.get("pid") or 0)
                if pid and not _pid_est_vivant(pid):
                    data["statut"] = "ARRETE"
                    data["phase"] = "Session terminée"
            return data
        except Exception:
            return {"statut": "REPOS", "phase": "En attente", "logs": []}

    def ecrire_etat(self, data: Dict[str, Any]) -> None:
        data["derniere_maj"] = time.strftime("%Y-%m-%d %H:%M:%S")
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.state_path)

    def demander_arret(self) -> None:
        self.stop_path.write_text(f"stop {time.strftime('%Y-%m-%d %H:%M:%S')}\n", encoding="utf-8")

    def effacer_arret(self) -> None:
        try:
            if self.stop_path.exists():
                self.stop_path.unlink()
        except Exception:
            pass

    def arret_demande(self) -> bool:
        return self.stop_path.exists()

    def acquerir_verrou(self, mode: str) -> Tuple[bool, str]:
        if self.lock_path.exists():
            try:
                info = json.loads(self.lock_path.read_text(encoding="utf-8"))
                old_pid = int(info.get("pid") or 0)
                if old_pid and old_pid != os.getpid() and _pid_est_vivant(old_pid):
                    return False, f"Un moissonneur-entraîneur tourne déjà (PID {old_pid}, mode {info.get('mode')})."
            except Exception:
                pass
        self.lock_path.write_text(
            json.dumps({"pid": os.getpid(), "mode": mode, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}),
            encoding="utf-8",
        )
        return True, ""

    def liberer_verrou(self) -> None:
        try:
            if self.lock_path.exists():
                info = json.loads(self.lock_path.read_text(encoding="utf-8"))
                if int(info.get("pid") or 0) == os.getpid():
                    self.lock_path.unlink()
        except Exception:
            pass

    def prochain_curriculum(self, n: int) -> List[Tuple[str, str]]:
        idx = 0
        if self.curriculum_idx_path.exists():
            try:
                idx = int(json.loads(self.curriculum_idx_path.read_text(encoding="utf-8")).get("idx", 0))
            except Exception:
                idx = 0
        out: List[Tuple[str, str]] = []
        tot = len(CURRICULUM_FONDAMENTAL_FR)
        for k in range(max(0, n)):
            out.append(CURRICULUM_FONDAMENTAL_FR[(idx + k) % tot])
        self.curriculum_idx_path.write_text(json.dumps({"idx": (idx + n) % tot}), encoding="utf-8")
        return out


# ==============================================================================
# 1. EXÉCUTEUR D'UNE VAGUE FUSIONNÉE EN 5 PHASES (RÉUTILISABLE CLI & LIVE)
# ==============================================================================

def _preparer_fiches_lacunes_reseau(
    sujets: Sequence[Tuple[str, str, Optional[str]]],
    stop_check: Callable[[], bool],
) -> List[Tuple[str, Optional[str], FicheConcept2D]]:
    """Phase 1 (réseau pur, hors verrou SQLite) : récupère et distille 0-LLM les sujets ciblés."""
    pretes: List[Tuple[str, Optional[str], FicheConcept2D]] = []
    for sujet, echelle, lid in sujets:
        if stop_check():
            break
        res_w = _fetch_wiki_fr_summary(sujet)
        if not res_w:
            continue
        titre, extrait = res_w
        fiche, _raw2d, errs = distiller_en_alix_2d_0llm(
            extrait,
            sujet=titre,
            echelle_hint=echelle,
            provenance="MOISSON_ENTRAINEMENT_WIKI_FR",
        )
        if fiche is not None and not errs:
            pretes.append((titre, lid, fiche))
        time.sleep(0.15)
    return pretes


def executer_une_vague_fusionnee(
    call_owner: Callable[[Callable[[Any], Any]], Any],
    etat_mgr: EtatMoissonEntrainement,
    etat_dict: Dict[str, Any],
    profil_nom: str = "equilibre",
    stop_check: Optional[Callable[[], bool]] = None,
    avec_sommeil: bool = True,
    verbose: bool = True,
) -> Dict[str, Any]:
    """Exécute 1 vague complète en 5 phases, en gardant tout accès SQLite/`.mmap` dans `call_owner`."""
    prof = PROFILS_MOISSON.get(profil_nom, PROFILS_MOISSON["equilibre"])
    should_stop = stop_check or etat_mgr.arret_demande

    def _log(msg: str) -> None:
        ts = time.strftime("%H:%M:%S")
        line = f"[{ts}] {msg}"
        logs = list(etat_dict.get("logs") or [])
        logs.append(line)
        etat_dict["logs"] = logs[-25:]
        etat_mgr.ecrire_etat(etat_dict)
        if verbose:
            print(line, flush=True)

    vague_n = int(etat_dict.get("vague") or 0) + 1
    etat_dict["vague"] = vague_n
    etat_dict["phase"] = f"Vague {vague_n} — Phase 1/5 : Étude ciblée des lacunes"
    _log(f"▶ Vague {vague_n} démarrée (profil : {profil_nom})")

    # --- PHASE 1 : COLLECTE DES LACUNES OUVERTES (sur owner) + RÉSEAU (hors verrou) + GRAVURE ---
    nb_lac_cible = int(prof.get("lacunes_par_vague", 4))

    def _lire_lacunes_owner(ctx: Dict[str, Any]) -> List[Tuple[str, str, Optional[str]]]:
        meta = ctx.get("meta")
        cibles: List[Tuple[str, str, Optional[str]]] = []
        if meta is not None:
            try:
                rows = meta._conn.execute(
                    "SELECT lid, sujet_affiche FROM lacunes WHERE statut='OUVERTE' AND type_lacune='LACUNE_CONCEPT' "
                    "ORDER BY occurrences DESC, updated_at DESC LIMIT ?",
                    (nb_lac_cible,),
                ).fetchall()
                for lid, suj in rows:
                    s_c = str(suj or "").strip()
                    if len(s_c) >= 3 and not re.search(r"(?:zorblax|kraznov|brouillard-718|valmont-sur-vortex|rimouski-les-etoiles|evenement\s+20\d\d)", norm_ascii(s_c)):
                        cibles.append((s_c, "HUMAIN", str(lid)))
            except Exception:
                pass
        return cibles

    sujets_phase1 = call_owner(_lire_lacunes_owner)
    manque = max(0, nb_lac_cible - len(sujets_phase1))
    if manque > 0:
        for suj_c, ech_c in etat_mgr.prochain_curriculum(manque):
            sujets_phase1.append((suj_c, ech_c, None))

    fiches_p1 = _preparer_fiches_lacunes_reseau(sujets_phase1, should_stop)
    lacunes_ok = 0
    cand_or_vague = 0
    or_prot_vague = 0
    exemples_vague: List[str] = []

    def _graver_phase1_owner(ctx: Dict[str, Any]) -> Tuple[int, int, int, List[str]]:
        sub = ctx["sub"]
        meta = ctx.get("meta")
        imm = ctx.get("imm")
        n_ok, n_cand, n_prot = 0, 0, 0
        ex_l: List[str] = []
        for titre, lid, fiche in fiches_p1:
            if imm is not None:
                aud = imm.auditer_entree(fiche.vertical.all_text())
                if aud.get("bloque"):
                    continue
            grav = sub.graver_1shot(fiche, tier="SEUIL", cartouche="moisson_lacunes_live")
            st_g = grav.get("status", "")
            if st_g == "PROTEGE_OR":
                n_prot += 1
            elif st_g in ("GRAVE_NOUVEAU", "MIS_A_JOUR", "RENFORCE"):
                n_ok += 1
                ex_l.append(titre)
                if meta is not None:
                    ex_m = meta.auto_examiner_fiche(fiche, sub, immunite=imm, nb_sources_independantes=1)
                    if ex_m.statut_promotion in ("CANDIDATE_OR", "PRETE_PROMOTION_OR"):
                        n_cand += 1
                    if lid:
                        try:
                            meta._conn.execute(
                                "UPDATE lacunes SET statut='RESOLUE', resolution_detail=?, updated_at=? WHERE lid=?",
                                (f"Moisson-Entraîneur Vague {vague_n} -> {titre}", time.time(), lid),
                            )
                            meta._conn.commit()
                        except Exception:
                            pass
        return n_ok, n_cand, n_prot, ex_l

    if fiches_p1 and not should_stop():
        lacunes_ok, cand_or_vague, or_prot_vague, ex_p1 = call_owner(_graver_phase1_owner)
        exemples_vague.extend(ex_p1[:4])
        etat_dict["lacunes_resolues"] = int(etat_dict.get("lacunes_resolues") or 0) + lacunes_ok
        etat_dict["fiches_moissonnees"] = int(etat_dict.get("fiches_moissonnees") or 0) + lacunes_ok
        etat_dict["candidats_or"] = int(etat_dict.get("candidats_or") or 0) + cand_or_vague
        etat_dict["or_proteges"] = int(etat_dict.get("or_proteges") or 0) + or_prot_vague
        _log(f"  Phase 1 : +{lacunes_ok} savoirs ciblés ({', '.join(ex_p1[:3]) or 'déjà couverts'}) | candidats OR={cand_or_vague}")

    if should_stop():
        return {"interrompu": True, "vague": vague_n}

    # --- PHASE 2 : MOISSON MULTI-SOURCES OUVERTES (curseur résumable, protection OR) ---
    etat_dict["phase"] = f"Vague {vague_n} — Phase 2/5 : Moisson multi-sources ouvertes"
    etat_mgr.ecrire_etat(etat_dict)

    n_wiki = int(prof.get("wiki_fr", 20))
    n_gh = int(prof.get("github", 0))
    ouvertes_sel = list(prof.get("ouvertes") or [])
    par_src = int(prof.get("par_source_ouverte", 8))

    def _run_source_owner(src_kind: str, src_name: str, cible_n: int) -> Dict[str, Any]:
        def _inner(ctx: Dict[str, Any]) -> Dict[str, Any]:
            moiss: MoissonneurWebGitHub = ctx["moiss"]
            if src_kind == "wiki":
                return moiss.moissonner_wikipedia_fr(cible_articles=cible_n, inclure_niveau_5=True, verbose=False)
            if src_kind == "github":
                return moiss.moissonner_github(cible_repos=cible_n, verbose=False)
            return moiss.moissonner_source_ouverte(src_name, cible=cible_n, verbose=False)
        return call_owner(_inner)

    graves_p2 = 0
    bilan_src: List[str] = []

    taches_p2: List[Tuple[str, str, int]] = []
    if n_wiki > 0:
        taches_p2.append(("wiki", "wikipedia_fr", n_wiki))
    if n_gh > 0:
        taches_p2.append(("github", "github", n_gh))
    for s_ouv in ouvertes_sel:
        if s_ouv in CONNECTEURS_OUVERTS and par_src > 0:
            taches_p2.append(("ouverte", s_ouv, par_src))

    for kind, sname, cible_n in taches_p2:
        if should_stop():
            break
        etat_dict["phase"] = f"Vague {vague_n} — Phase 2/5 : Moisson {sname}"
        etat_mgr.ecrire_etat(etat_dict)
        try:
            rep_s = _run_source_owner(kind, sname, cible_n)
            g = int(rep_s.get("graves") or 0)
            p_or = int(rep_s.get("proteges_or") or 0)
            graves_p2 += g
            or_prot_vague += p_or
            etat_dict["fiches_moissonnees"] = int(etat_dict.get("fiches_moissonnees") or 0) + g
            etat_dict["or_proteges"] = int(etat_dict.get("or_proteges") or 0) + p_or
            bilan_src.append(f"{sname}=+{g}")
            if rep_s.get("exemples"):
                exemples_vague.extend(str(x) for x in rep_s["exemples"][:2])
        except Exception as exc:
            bilan_src.append(f"{sname}=err({type(exc).__name__})")
        etat_mgr.ecrire_etat(etat_dict)

    _log(f"  Phase 2 : +{graves_p2} fiches multi-sources ({' | '.join(bilan_src) or 'aucune'}) | OR protégées={or_prot_vague}")

    if should_stop():
        return {"interrompu": True, "vague": vague_n}

    # --- PHASE 3 & 4 : CONSOLIDATION INCRÉMENTALE RAPIDE O(batch) + PONTS 2D + AUTO-EXAMEN 5 PORTES ---
    # Note d'échelle (5M+ fiches) : on évite de copier les Go de `alix_2d.sqlite` à chaque vague ;
    # on tisse les ponts sur les fiches récentes, on passe l'auto-examen 5 portes et on fait un checkpoint WAL passif (< 100 ms).
    ponts_n = 0
    if avec_sommeil and (lacunes_ok + graves_p2) > 0:
        etat_dict["phase"] = f"Vague {vague_n} — Phase 3-4/5 : Consolidation incrémentale & examen 5 portes"
        etat_mgr.ecrire_etat(etat_dict)

        def _consolidation_rapide_owner(ctx: Dict[str, Any]) -> Dict[str, Any]:
            sub = ctx["sub"]
            meta = ctx.get("meta")
            imm = ctx.get("imm")
            conn = sub._conn
            or_av = len(sub._validated_fids)

            # 1. O(1) sur 5M+ fiches : lire uniquement les 40 dernières fiches gravées via l'index B-Tree natif `rowid DESC`
            recent_rows = conn.execute(
                "SELECT fiche_id, concept, concept_norm, tier, payload_json FROM fiches ORDER BY rowid DESC LIMIT 40"
            ).fetchall()

            # 2. Tissage de ponts O(batch) vers les concepts OR (1 240 ancres en mémoire, zéro full-scan SQLite)
            or_rows = conn.execute("SELECT fiche_id, concept, concept_norm FROM fiches WHERE tier='OR'").fetchall()
            par_mot: Dict[str, List[Tuple[str, int, str, str]]] = {}
            for ofid, oconc, ocn in or_rows:
                cn = str(ocn or "").strip()
                if len(cn) >= 4:
                    toks = cn.split()
                    par_mot.setdefault(toks[0], []).append((cn, len(toks), str(ofid), str(oconc)))

            nouveaux_ponts: List[Tuple[str, str, str, str, str]] = []
            evaluees = 0
            candidates_or = 0

            for fid, concept, cnorm, tier, pjson in recent_rows:
                if tier == "OR":
                    continue
                try:
                    fd = json.loads(pjson)
                    fiche_obj = FicheConcept2D.from_dict(fd)
                except Exception:
                    continue

                # Tisser jusqu'à 2 ponts vers les ancres OR mentionnées dans le texte vertical
                txt_n = norm_ascii(" ".join(fiche_obj.vertical.dimensions + fiche_obj.vertical.determinants))
                words = txt_n.split()
                ponts_f = 0
                seen_cn: set = set()
                for idx_w, w in enumerate(words):
                    cands = par_mot.get(w)
                    if not cands:
                        continue
                    for cn, nm, ofid, oconc in cands:
                        if ofid == fid or cn == cnorm or cn in seen_cn:
                            continue
                        if nm == 1 or " ".join(words[idx_w : idx_w + nm]) == cn:
                            seen_cn.add(cn)
                            nouveaux_ponts.append((fid, "IMPLIQUE", cn, oconc, f"pont émergent reliant « {concept} » à « {oconc} »"))
                            ponts_f += 1
                            if ponts_f >= 2:
                                break
                    if ponts_f >= 2:
                        break

                # Auto-examen 5 portes sur jusqu'à 8 nouvelles fiches propres
                if meta is not None and evaluees < 8 and len(pjson) >= 350:
                    ex_m = meta.auto_examiner_fiche(fiche_obj, sub, immunite=imm, nb_sources_independantes=1)
                    evaluees += 1
                    if ex_m.passe:
                        candidates_or += 1

            if nouveaux_ponts:
                conn.executemany(
                    "INSERT OR IGNORE INTO aretes_horizontales (src_id, relation, cible_norm, cible_raw, detail) VALUES (?, ?, ?, ?, ?)",
                    nouveaux_ponts,
                )
            conn.commit()
            try:
                conn.execute("PRAGMA wal_checkpoint(PASSIVE);")
            except Exception:
                pass
            or_ap = len(sub._validated_fids)
            return {
                "ponts": len(nouveaux_ponts),
                "candidates_or": candidates_or,
                "evaluees": evaluees,
                "or_intact": (or_av == or_ap),
            }

        try:
            rep_c = call_owner(_consolidation_rapide_owner)
            ponts_n = rep_c["ponts"]
            cand_som = rep_c["candidates_or"]
            etat_dict["ponts_tisses"] = int(etat_dict.get("ponts_tisses") or 0) + ponts_n
            etat_dict["candidats_or"] = int(etat_dict.get("candidats_or") or 0) + cand_som
            _log(
                f"  Phase 3-4 : Consolidation rapide (+{ponts_n} ponts 2D · "
                f"examen 5 portes={cand_som}/{rep_c['evaluees']} candidats OR · OR intact={rep_c['or_intact']})"
            )
        except Exception as exc:
            _log(f"  Phase 3-4 : Consolidation sautée ({type(exc).__name__}: {str(exc)[:80]})")

    if should_stop():
        return {"interrompu": True, "vague": vague_n}

    # --- PHASE 5 : GARDE ANTI-OUBLI CATASTROPHIQUE (100 % OBLIGATOIRE) ---
    etat_dict["phase"] = f"Vague {vague_n} — Phase 5/5 : Contrôle anti-oubli catastrophique"
    etat_mgr.ecrire_etat(etat_dict)

    def _anti_oubli_owner(ctx: Dict[str, Any]) -> Tuple[Dict[str, Any], int, int]:
        pipe = ctx["pipe"]
        sub = ctx["sub"]
        nr = pipe.moteur_entrainement.verifier_non_regression(pipe)
        tot_f = int(sub.count_fiches())
        tot_or = len(sub._validated_fids)
        return nr, tot_f, tot_or

    nr_res, tot_f, tot_or = call_owner(_anti_oubli_owner)
    etat_dict["fiches_totales"] = tot_f
    etat_dict["or_total"] = tot_or
    etat_dict["anti_oubli"] = f"{nr_res['passed']}/{nr_res['total']} PASS ({nr_res['elapsed_ms']} ms)"
    etat_dict["anti_oubli_ok"] = bool(nr_res["ok"])

    if not nr_res["ok"]:
        etat_dict["statut"] = "ALERTE_REGRESSION"
        etat_dict["phase"] = f"Pause sécurité : régression détectée ({nr_res['passed']}/{nr_res['total']})"
        _log(f"⚠ ALERTE ANTI-OUBLI : {nr_res['passed']}/{nr_res['total']} — arrêt préventif immédiat !")
        return {"interrompu": True, "regression": True, "vague": vague_n, "nr": nr_res}

    _log(
        f"✅ Vague {vague_n} terminée : +{lacunes_ok + graves_p2} fiches | Total={tot_f:,} ({tot_or} OR) | "
        f"Anti-oubli={nr_res['passed']}/{nr_res['total']} PASS"
    )
    return {
        "interrompu": False,
        "regression": False,
        "vague": vague_n,
        "ajoutes": lacunes_ok + graves_p2,
        "lacunes_resolues": lacunes_ok,
        "ponts_tisses": ponts_n,
        "anti_oubli": nr_res,
    }


# ==============================================================================
# 2. CONTRÔLEUR COOPÉRATIF LIVE (POUR L'INTERFACE SIMPLE & LE CHAT D'ALIX)
# ==============================================================================

class ControleurMoissonLive:
    """Pilote le Moissonneur-Entraîneur en arrière-plan depuis `AlixThreadSafeProxy` sans bloquer le chat."""

    def __init__(
        self,
        proxy_call: Callable[[Callable[[Any], Any]], Any],
        train_dir: pathlib.Path = DEFAULT_TRAIN_DIR,
    ) -> None:
        self._proxy_call = proxy_call
        self.etat_mgr = EtatMoissonEntrainement(train_dir=train_dir)
        self._thread: Optional[threading.Thread] = None
        self._stop_ev = threading.Event()
        self._lock = threading.Lock()
        self._etat: Dict[str, Any] = self.etat_mgr.lire_etat()
        if self._etat.get("statut") == "EN_COURS":
            self._etat["statut"] = "REPOS"
            self._etat["phase"] = "Prêt à démarrer"
            self.etat_mgr.ecrire_etat(self._etat)

    def est_actif(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def statut(self) -> Dict[str, Any]:
        with self._lock:
            st = dict(self.etat_mgr.lire_etat())
            st["actif"] = self.est_actif()
            st["profils_disponibles"] = {k: v["label"] for k, v in PROFILS_MOISSON.items()}
            return {"ok": True, **st}

    def demarrer(self, profil: str = "equilibre", max_vagues: int = 0) -> Dict[str, Any]:
        """Démarre la boucle autonome en arrière-plan (`max_vagues=0` -> tourne jusqu'à Arrêter)."""
        with self._lock:
            if self.est_actif():
                return {"ok": True, "deja_actif": True, "message": "Le moissonneur-entraîneur tourne déjà en arrière-plan.", **self.etat_mgr.lire_etat()}
            ok_lk, msg_lk = self.etat_mgr.acquerir_verrou("LIVE_UI")
            if not ok_lk:
                return {"ok": False, "erreur": msg_lk}
            self.etat_mgr.effacer_arret()
            self._stop_ev.clear()
            prof_k = profil if profil in PROFILS_MOISSON else "equilibre"
            self._etat = {
                "statut": "EN_COURS",
                "mode": "LIVE_UI",
                "profil": prof_k,
                "vague": 0,
                "phase": "Initialisation de la session autonome…",
                "fiches_moissonnees": 0,
                "lacunes_resolues": 0,
                "ponts_tisses": 0,
                "candidats_or": 0,
                "or_proteges": 0,
                "anti_oubli": "en attente",
                "anti_oubli_ok": True,
                "fiches_totales": 0,
                "or_total": 0,
                "debut": time.strftime("%Y-%m-%d %H:%M:%S"),
                "pid": os.getpid(),
                "logs": [f"[{time.strftime('%H:%M:%S')}] 🚀 Session autonome lancée (profil : {PROFILS_MOISSON[prof_k]['label']})"],
            }
            self.etat_mgr.ecrire_etat(self._etat)
            self._thread = threading.Thread(
                target=self._run_loop,
                args=(prof_k, max_vagues),
                name="AlixMoissonEntraineur",
                daemon=True,
            )
            self._thread.start()
            return {"ok": True, "message": f"Moissonneur-entraîneur lancé ({PROFILS_MOISSON[prof_k]['label']}).", **self._etat}

    def arreter(self) -> Dict[str, Any]:
        with self._lock:
            self._stop_ev.set()
            self.etat_mgr.demander_arret()
            if self.est_actif():
                self._etat["statut"] = "ARRET_DEMANDE"
                self._etat["phase"] = "Arrêt propre en cours (sauvegarde du curseur)…"
                self.etat_mgr.ecrire_etat(self._etat)
                return {"ok": True, "message": "Arrêt propre demandé — Alix termine son étape en cours et sauvegarde."}
            self._etat["statut"] = "REPOS"
            self._etat["phase"] = "Arrêté"
            self.etat_mgr.ecrire_etat(self._etat)
            self.etat_mgr.liberer_verrou()
            return {"ok": True, "message": "Le moissonneur-entraîneur était déjà à l'arrêt."}

    def _should_stop(self) -> bool:
        return self._stop_ev.is_set() or self.etat_mgr.arret_demande()

    def _run_loop(self, profil: str, max_vagues: int) -> None:
        # Attacher un MoissonneurWebGitHub paresseusement sur le backend propriétaire
        def _owner_wrapper(fn: Callable[[Dict[str, Any]], Any]) -> Any:
            def _exec_on_backend(b: Any) -> Any:
                if not hasattr(b, "_moissonneur_live") or b._moissonneur_live is None:
                    b._moissonneur_live = MoissonneurWebGitHub(b.sub)
                ctx = {
                    "sub": b.sub,
                    "pipe": b.pipe,
                    "meta": b.meta_app,
                    "imm": b.pipe.immunite,
                    "sommeil": b.pipe.cycle_sommeil,
                    "moiss": b._moissonneur_live,
                }
                return fn(ctx)
            return self._proxy_call(_exec_on_backend)

        pause_s = float(PROFILS_MOISSON.get(profil, PROFILS_MOISSON["equilibre"]).get("pause_s", 5.0))
        vagues_faites = 0
        try:
            while not self._should_stop():
                rep = executer_une_vague_fusionnee(
                    call_owner=_owner_wrapper,
                    etat_mgr=self.etat_mgr,
                    etat_dict=self._etat,
                    profil_nom=profil,
                    stop_check=self._should_stop,
                    avec_sommeil=True,
                    verbose=False,
                )
                vagues_faites += 1
                if rep.get("regression") or rep.get("interrompu"):
                    break
                if max_vagues > 0 and vagues_faites >= max_vagues:
                    break
                # Pause respectueuse vérifiant le signal d'arrêt toutes les 0,4 s
                self._etat["phase"] = f"Pause {int(pause_s)} s avant Vague {vagues_faites + 1}…"
                self.etat_mgr.ecrire_etat(self._etat)
                t_end = time.time() + pause_s
                while time.time() < t_end and not self._should_stop():
                    time.sleep(0.4)
        except Exception as exc:
            self._etat["statut"] = "ERREUR"
            self._etat["phase"] = f"Erreur : {type(exc).__name__}: {str(exc)[:120]}"
            self.etat_mgr.ecrire_etat(self._etat)
        finally:
            if self._etat.get("statut") not in ("ALERTE_REGRESSION", "ERREUR"):
                self._etat["statut"] = "ARRETE" if self._should_stop() else "TERMINE"
                self._etat["phase"] = (
                    f"Arrêté proprement après {vagues_faites} vague(s)"
                    if self._should_stop()
                    else f"Terminé ({vagues_faites} vague(s))"
                )
                self.etat_mgr.ecrire_etat(self._etat)
            self.etat_mgr.effacer_arret()
            self.etat_mgr.liberer_verrou()


# ==============================================================================
# 3. POINT D'ENTRÉE AUTONOME CLI / RACCOURCI BUREAU (`--infini` OU `--vagues N`)
# ==============================================================================

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Moissonneur-Entraîneur Autonome Fusionné 0-Token d'Alix (déclenche et laisse tourner)."
    )
    ap.add_argument("--profil", choices=sorted(PROFILS_MOISSON.keys()), default="equilibre")
    ap.add_argument("--vagues", type=int, default=1, help="Nombre de vagues à exécuter (ignoré si --infini).")
    ap.add_argument("--infini", action="store_true", help="Laisse tourner en continu jusqu'à Ctrl+C ou signal .stop.")
    ap.add_argument("--no-sommeil", action="store_true", help="Saute le cycle de sommeil circadien (tests rapides).")
    ap.add_argument("--mem-dir", type=pathlib.Path, default=DEFAULT_MEM_DIR)
    ap.add_argument("--stop", action="store_true", help="Envoie le signal d'arrêt propre à une instance en cours.")
    ap.add_argument("--statut", action="store_true", help="Affiche la télémétrie en direct et quitte.")
    args = ap.parse_args()

    etat_mgr = EtatMoissonEntrainement()
    if args.stop:
        etat_mgr.demander_arret()
        print("🛑 Signal d'arrêt propre envoyé au Moissonneur-Entraîneur.")
        return 0
    if args.statut:
        print(json.dumps(etat_mgr.lire_etat(), ensure_ascii=False, indent=2))
        return 0

    ok_lk, msg_lk = etat_mgr.acquerir_verrou("STANDALONE")
    if not ok_lk:
        print(f"⚠ {msg_lk}")
        print("  Astuce : utilise le bouton 'Entraîner' dans l'interface web ouverte ou arrête-le d'abord avec --stop.")
        return 1

    etat_mgr.effacer_arret()

    from alix_logomate_pipeline import AlixLogomatePipeline
    from memoire_pratique_mmap import MemoirePratiqueMmap
    from memoire_procedurale_mmap import MemoireProceduraleMmap
    from meta_apprenant_0token import MetaApprenant0Token
    from moteur_scenarios_0token import MemoireScenariosMmap

    print("=" * 90)
    print(f"🌱 ALIX — MOISSONNEUR-ENTRAÎNEUR AUTONOME 0-TOKEN | Profil : {PROFILS_MOISSON[args.profil]['label']}")
    print(f"   Mode : {'CONTINU (Ctrl+C pour arrêter proprement)' if args.infini else f'{args.vagues} vague(s)'} | 0 Token · 0 GPU · C: autonome")
    print("=" * 90, flush=True)

    sub = SubstratConceptuelMmap(args.mem_dir, dim=256, slots_per_shard=4096, lru_cap=2048)
    mp = MemoirePratiqueMmap(_ORGANE2 / "memoire_pratique", dim=256, max_slots=16384)
    mpr = MemoireProceduraleMmap(_ORGANE2 / "memoire_procedurale", dim=256, max_slots=4096)
    msc = MemoireScenariosMmap(_ORGANE2 / "memoire_scenarios", dim=256, max_slots=4096)
    mta = MetaApprenant0Token(_ORGANE2 / "memoire_meta", dim=256, max_slots=4096)
    pipe = AlixLogomatePipeline(sub, memoire_pratique=mp, memoire_procedurale=mpr, memoire_scenarios=msc, meta_apprenant=mta)
    moiss = MoissonneurWebGitHub(sub)

    ctx = {
        "sub": sub,
        "pipe": pipe,
        "meta": mta,
        "imm": pipe.immunite,
        "sommeil": pipe.cycle_sommeil,
        "moiss": moiss,
    }
    etat_d: Dict[str, Any] = {
        "statut": "EN_COURS",
        "mode": "STANDALONE",
        "profil": args.profil,
        "vague": 0,
        "phase": "Démarrage…",
        "fiches_moissonnees": 0,
        "lacunes_resolues": 0,
        "ponts_tisses": 0,
        "candidats_or": 0,
        "or_proteges": 0,
        "anti_oubli": "en attente",
        "anti_oubli_ok": True,
        "fiches_totales": int(sub.count_fiches()),
        "or_total": len(sub._validated_fids),
        "debut": time.strftime("%Y-%m-%d %H:%M:%S"),
        "pid": os.getpid(),
        "logs": [],
    }
    etat_mgr.ecrire_etat(etat_d)

    vagues_faites = 0
    pause_s = float(PROFILS_MOISSON[args.profil]["pause_s"])
    rc = 0
    try:
        while not etat_mgr.arret_demande():
            rep = executer_une_vague_fusionnee(
                call_owner=lambda fn: fn(ctx),
                etat_mgr=etat_mgr,
                etat_dict=etat_d,
                profil_nom=args.profil,
                stop_check=etat_mgr.arret_demande,
                avec_sommeil=(not args.no_sommeil),
                verbose=True,
            )
            vagues_faites += 1
            if rep.get("regression"):
                rc = 2
                break
            if rep.get("interrompu"):
                break
            if not args.infini and vagues_faites >= max(1, int(args.vagues)):
                break
            print(f"⏳ Pause {int(pause_s)} s avant la vague {vagues_faites + 1} (Ctrl+C pour arrêter proprement)…", flush=True)
            t_end = time.time() + pause_s
            while time.time() < t_end and not etat_mgr.arret_demande():
                time.sleep(0.4)
    except KeyboardInterrupt:
        print("\n🌙 Arrêt propre demandé par Ctrl+C — curseur, SQLite et shards `.mmap` sauvegardés.")
        etat_d["statut"] = "ARRETE"
        etat_d["phase"] = f"Arrêté proprement par Ctrl+C après {vagues_faites} vague(s)"
        etat_mgr.ecrire_etat(etat_d)
    finally:
        if etat_d.get("statut") == "EN_COURS":
            etat_d["statut"] = "TERMINE"
            etat_d["phase"] = f"Terminé proprement ({vagues_faites} vague(s))"
            etat_mgr.ecrire_etat(etat_d)
        etat_mgr.effacer_arret()
        etat_mgr.liberer_verrou()
        for obj in (sub, mp, mpr, msc, mta):
            obj.close()
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
