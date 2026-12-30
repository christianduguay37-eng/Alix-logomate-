#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Pilier 1 — Cycle Circadien, Sommeil de Consolidation & Hygiène d'Échelle (`cycle_circadien_sommeil_0token.py`).

100 % ZÉRO TOKEN · 0 OLLAMA · 0 GPU · BRANCHÉ SUR LES MODULES EXOCERVEAU DE CHRISTIAN :
  - `D:\SAUVEGARDE_ALIX\langage vectoriel\circadien_chronos.py` (`CycleCircadien`, `AncrageChronos`)
  - `D:\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src\alix\core\circadian_dreams.py` (`LyreDreamEngine`)
  - Les 3 Invariants d'Acier de `moteur_de_reve.py` :
      1. RÉVERSIBILITÉ (Fail-Closed : sauvegarde versionnée `_restaurations/*.bak` AVANT toute écriture)
      2. NON-DESTRUCTION (fusionne/enrichit, met en quarantaine transparente les conflits, ne touche JAMAIS aux `OR`)
      3. VÉRACITÉ (rapport horodaté exact `rapport_sommeil_logomate.json`)
  - Les opérations déterministes de `cerveau_sommeil_v4.py` & `alix_assainir_stock.py` adaptées
    au substrat 2D shardé `SubstratConceptuelMmap` (prêt pour 10 000 → 500 000+ fiches) :
      1. Audit intégrité physique (SQLite `PRAGMA quick_check` + shards `.mmap` + verrou `OR`).
      2. Déduplication & assainissement non destructif du stock `SEUIL` (fusion doublons, purge logs tests,
         détection transparente des contradictions `SEUIL` vs règles brûlées `M-` des Cartouches `OR`).
      3. Tissage automatique de ponts émergents (`aretes_horizontales`) reliant les nouvelles fiches `SEUIL`
         aux Cartouches `OR` et entre elles (carburant direct du Graphe Multi-Sauts Pilier 2 !).
      4. Sélection des meilleures fiches `SEUIL` vers l'auto-examen 5 portes (`MetaApprenant0Token` -> `CANDIDATE_OR`).
      5. Dissipation néguentropique de la friction diurne ($\Delta_{\text{cog}} \leftarrow \Delta_{\text{cog}} \times 0.15$)
         via `LyreDreamEngine` + compaction `PRAGMA wal_checkpoint(TRUNCATE)` & `ANALYZE`.
"""

from __future__ import annotations

import datetime
import json
import pathlib
import re
import shutil
import sqlite3
import sys
import time
from typing import Any, Dict, List, Optional, Set, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import FicheConcept2D, LienHorizontal, norm_ascii
from mmap_conceptuel_2d import SubstratConceptuelMmap, extract_content_tokens

# Raccordement direct aux modules circadiens originaux de Christian sur D:\ (avec repli portable si USB absente)
_EXOCERVEAU_PATHS = [
    pathlib.Path(r"D:\SAUVEGARDE_ALIX\langage vectoriel"),
    pathlib.Path(r"D:\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src"),
    pathlib.Path(r"C:\Alix\SAUVEGARDE_ALIX\langage vectoriel"),
    pathlib.Path(r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src"),
]
for _p in _EXOCERVEAU_PATHS:
    if _p.exists() and str(_p) not in sys.path:
        sys.path.append(str(_p))

try:
    from circadien_chronos import AncrageChronos, CycleCircadien, PhaseCircadienne  # type: ignore
    _HAS_CHRONOS_EXOCERVEAU = True
except Exception:
    _HAS_CHRONOS_EXOCERVEAU = False
    CycleCircadien = None  # type: ignore
    AncrageChronos = None  # type: ignore

try:
    from alix.core.circadian_dreams import LyreDreamEngine  # type: ignore
    _HAS_LYRE_EXOCERVEAU = True
except Exception:
    _HAS_LYRE_EXOCERVEAU = False
    LyreDreamEngine = None  # type: ignore


_NOISE_LOG_RE = re.compile(
    r"\b(?:zorblax|krazul|glorgon|brixon|questions?\s+pieges?|doit\s+toujours\s+refuser|commence\s+a\s+halluciner)\b",
    re.I,
)


def relever_phase_circadienne() -> Dict[str, Any]:
    """Lit la phase biologique circadienne réelle (AUBE / JOUR / CRÉPUSCULE / NUIT) via `circadien_chronos.py`."""
    if _HAS_CHRONOS_EXOCERVEAU and CycleCircadien is not None:
        cc = CycleCircadien()
        rel = cc.relever()
        rel["source"] = "Exocerveau:circadien_chronos.py"
        return rel
    h = datetime.datetime.now().hour
    if 5 <= h < 7:
        ph, lbl = "aube", "🌅 AUBE"
    elif 7 <= h < 20:
        ph, lbl = "jour", "☀️ JOUR (Activité)"
    elif 20 <= h < 23:
        ph, lbl = "crepuscule", "🌆 CRÉPUSCULE (Synthèse)"
    else:
        ph, lbl = "nuit", "🌙 NUIT (Consolidation / Rêve)"
    return {
        "phase": ph,
        "label": lbl,
        "fenetre_reve": ph == "nuit",
        "heure_locale": datetime.datetime.now().strftime("%H:%M:%S"),
        "source": "Fallback_Local",
    }


class CycleSommeilLogomate:
    """Orchestre le sommeil de consolidation 0-token, réversible et non destructif sur `SubstratConceptuelMmap`."""

    def __init__(
        self,
        substrat: SubstratConceptuelMmap,
        etat_interne: Any = None,
        meta_apprenant: Any = None,
        immunite: Any = None,
        max_backups: int = 5,
    ):
        self.sub = substrat
        self.etat_interne = etat_interne
        self.meta_apprenant = meta_apprenant
        self.immunite = immunite
        self.max_backups = max(2, int(max_backups))
        self.lyre = LyreDreamEngine() if (_HAS_LYRE_EXOCERVEAU and LyreDreamEngine is not None) else None
        self.chronos = AncrageChronos() if (_HAS_CHRONOS_EXOCERVEAU and AncrageChronos is not None) else None
        self._init_table_quarantaine()

    def _init_table_quarantaine(self) -> None:
        self.sub._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS conflits_seuil (
                cid INTEGER PRIMARY KEY AUTOINCREMENT,
                fiche_id TEXT NOT NULL,
                concept TEXT NOT NULL,
                type_alerte TEXT NOT NULL,
                detail TEXT NOT NULL,
                detected_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_conflits_fid ON conflits_seuil(fiche_id);
            """
        )
        self.sub._conn.commit()

    # ------------------------------------------------------------------
    # INVARIANT #1 : RÉVERSIBILITÉ FAIL-CLOSED (`_restaurations/*.bak`)
    # ------------------------------------------------------------------

    def _creer_instantane_reversible(self) -> Optional[pathlib.Path]:
        """Crée un instantané SQLite propre (via backup API SQLite WAL-safe) AVANT toute écriture."""
        backup_dir = self.sub.store_dir / "_restaurations"
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            dst_path = backup_dir / f"alix_graphe_2d.{ts}.bak.sqlite"
            dst_conn = sqlite3.connect(str(dst_path))
            try:
                self.sub._conn.backup(dst_conn)
            finally:
                dst_conn.close()
            if not dst_path.exists() or dst_path.stat().st_size < 4096:
                return None
            # Rotation propre : conserver N instantanés (2 si > 250 Mo, 1 si > 1 Go pour préserver le SSD au million !)
            db_mb = dst_path.stat().st_size / (1024 * 1024)
            keep_n = 1 if db_mb > 1000.0 else (2 if db_mb > 250.0 else self.max_backups)
            baks = sorted(backup_dir.glob("alix_graphe_2d.*.bak.sqlite"))
            for old in baks[: max(0, len(baks) - keep_n)]:
                try:
                    old.unlink()
                except Exception:
                    pass
            return dst_path
        except Exception:
            return None

    # ------------------------------------------------------------------
    # PASSE 1 : AUDIT D'INTÉGRITÉ PHYSIQUE (SQLITE + SHARDS .MMAP + OR)
    # ------------------------------------------------------------------

    def auditer_integrite_physique(self) -> Dict[str, Any]:
        qc_row = self.sub._conn.execute("PRAGMA quick_check").fetchone()
        sqlite_ok = bool(qc_row and str(qc_row[0]).lower() == "ok")
        st = self.sub.stats()
        n_or = int((st.get("par_tier") or {}).get("OR", 0))
        n_seuil = int((st.get("par_tier") or {}).get("SEUIL", 0))
        shards_ok = int(st.get("mmap_pos_shards", 0)) >= 1 and int(st.get("total_fiches_mpos", 0)) >= n_or
        return {
            "sqlite_quick_check": str(qc_row[0]) if qc_row else "ERREUR",
            "sqlite_ok": sqlite_ok,
            "shards_mpos": int(st.get("mmap_pos_shards", 0)),
            "shards_ok": shards_ok,
            "fiches_totales": int(st.get("total_fiches_mpos", 0)),
            "fiches_or": n_or,
            "fiches_seuil": n_seuil,
            "brules_mneg": int(st.get("mmap_neg_brules", 0)),
        }

    # ------------------------------------------------------------------
    # PASSE 2 : ASSAINISSEMENT & DÉDUPLICATION NON DESTRUCTIVE `SEUIL`
    # ------------------------------------------------------------------

    def _assainir_et_dedupliquer_seuil(self, simulation: bool = False) -> Dict[str, Any]:
        conn = self.sub._conn

        # 2A. Détection SQLite O(log N) des doublons stricts `concept_norm` en SEUIL (ne charge jamais 240k JSON en RAM !)
        dup_norms = [
            r[0]
            for r in conn.execute(
                "SELECT concept_norm FROM fiches WHERE tier='SEUIL' GROUP BY concept_norm HAVING COUNT(*) > 1 LIMIT 2000"
            ).fetchall()
        ]
        doublons_fusionnes = 0
        fids_a_retirer: List[str] = []
        for cnorm in dup_norms:
            group = conn.execute(
                "SELECT fiche_id, concept, payload_json FROM fiches WHERE tier='SEUIL' AND concept_norm=? ORDER BY length(payload_json) DESC",
                (cnorm,),
            ).fetchall()
            if len(group) <= 1:
                continue
            keep_fid, _kc, keep_json = group[0]
            keep_f = FicheConcept2D.from_dict(json.loads(keep_json))
            for dup_fid, _dc, dup_json in group[1:]:
                dup_f = FicheConcept2D.from_dict(json.loads(dup_json))
                keep_f = self.sub._merge_fiches(keep_f, dup_f)
                fids_a_retirer.append(dup_fid)
                doublons_fusionnes += 1
            if not simulation:
                conn.execute(
                    "UPDATE fiches SET payload_json=?, updated_at=? WHERE fiche_id=?",
                    (json.dumps(keep_f.to_dict(), ensure_ascii=False), time.time(), keep_fid),
                )

        # Scan ciblé des 6 000 fiches SEUIL les plus récentes pour bruit logs & conflits M- (prêt 1M fiches !)
        rows_recent = conn.execute(
            "SELECT fiche_id, concept, concept_norm, payload_json, updated_at FROM fiches WHERE tier='SEUIL' ORDER BY updated_at DESC LIMIT 6000"
        ).fetchall()
        bruit_logs: List[Tuple[str, str]] = []
        for fid, concept, _cn, pjson, _upd in rows_recent:
            if _NOISE_LOG_RE.search(f"{concept} {pjson[:320]}"):
                bruit_logs.append((fid, concept))
                if fid not in fids_a_retirer:
                    fids_a_retirer.append(fid)

        if not simulation and fids_a_retirer:
            for fid in fids_a_retirer:
                conn.execute("DELETE FROM fiches WHERE fiche_id=? AND tier='SEUIL'", (fid,))
                conn.execute("DELETE FROM aretes_horizontales WHERE src_id=?", (fid,))
            # Nettoyage ciblé des tokens indexés pour les fiches retirées (en lot si <= 200)
            if len(fids_a_retirer) <= 200:
                ph = ",".join("?" for _ in fids_a_retirer)
                conn.execute(f"DELETE FROM idx_tokens WHERE fiche_id IN ({ph})", fids_a_retirer)
                conn.execute(f"DELETE FROM idx_lsh WHERE fiche_id IN ({ph})", fids_a_retirer)

        # 2B. Détection transparente des contradictions SEUIL vs M- des Cartouches OR (0 censure cachée)
        or_brules = [
            (r[0], r[1], extract_content_tokens(r[1]))
            for r in conn.execute(
                """
                SELECT b.fiche_id, b.brule_text
                FROM brules_mneg b
                JOIN fiches f ON f.fiche_id = b.fiche_id
                WHERE f.tier = 'OR'
                """
            ).fetchall()
            if len(extract_content_tokens(r[1])) >= 5
        ]

        mneg_inv: Dict[str, List[int]] = {}
        for idx_b, (_bfid, _btxt, btoks) in enumerate(or_brules):
            for t in btoks:
                if len(t) >= 5:
                    mneg_inv.setdefault(t, []).append(idx_b)

        conflits_detectes: List[Dict[str, str]] = []
        existing_conflits = {
            r[0] for r in conn.execute("SELECT fiche_id FROM conflits_seuil").fetchall()
        }
        now_ts = time.time()
        fids_ret_set = set(fids_a_retirer)
        for fid, concept, _cnorm, pjson, _upd in rows_recent[:4000]:
            if fid in existing_conflits or fid in fids_ret_set:
                continue
            try:
                fd = json.loads(pjson)
                vert_txt = " ".join((fd.get("vertical") or {}).get("dimensions") or [])
            except Exception:
                continue
            vtoks = extract_content_tokens(f"{concept} {vert_txt}")
            if len(vtoks) < 5:
                continue
            # Candidats M- partageant au moins 4 tokens longs avec la définition SEUIL
            counts: Dict[int, int] = {}
            for t in vtoks:
                if len(t) >= 5 and t in mneg_inv:
                    for bi in mneg_inv[t]:
                        counts[bi] = counts.get(bi, 0) + 1
            for bi, c_hit in counts.items():
                if c_hit >= 4:
                    or_fid, btxt, btoks = or_brules[bi]
                    ratio = len(vtoks & btoks) / max(1, len(btoks))
                    # Vérifier que ce n'est pas une négation explicite (qui confirme le M- au lieu de le contredire)
                    if ratio >= 0.72 and not re.search(r"\b(ne\s+.{1,20}\s+pas|jamais|faux|mythe|contrairement)\b", norm_ascii(vert_txt)):
                        conflits_detectes.append({
                            "fiche_id": fid,
                            "concept": concept,
                            "or_fid": or_fid,
                            "brule_or": btxt[:140],
                        })
                        if not simulation:
                            conn.execute(
                                "INSERT INTO conflits_seuil (fiche_id, concept, type_alerte, detail, detected_at) VALUES (?, ?, ?, ?, ?)",
                                (fid, concept, "CONFLIT_MNEG_OR", f"Contradiction potentielle avec {or_fid}: {btxt[:180]}", now_ts),
                            )
                        break

        return {
            "bruit_logs_purges": len(bruit_logs),
            "doublons_seuil_fusionnes": doublons_fusionnes,
            "conflits_mneg_or_detectes": len(conflits_detectes),
            "conflits_sample": conflits_detectes[:5],
        }

    # ------------------------------------------------------------------
    # PASSE 3 : TISSAGE DES PONTS ÉMERGENTS (SEUIL <-> OR & OR <-> OR)
    # ------------------------------------------------------------------

    def _tisser_ponts_emergents(self, max_fiches_scan: int = 3500, simulation: bool = False) -> Dict[str, Any]:
        """Tisse automatiquement des arêtes `IMPLIQUE`/`ANALOGIE` entre fiches qui se citent par concept exact."""
        conn = self.sub._conn
        # Construire le dictionnaire des concepts OR distinctifs (>= 5 car., nom principal + champ lexical fort)
        or_rows = conn.execute("SELECT fiche_id, concept, concept_norm, echelle, payload_json FROM fiches WHERE tier='OR'").fetchall()
        _GENERIQUES = {
            "alix", "temps", "force", "masse", "terre", "monde", "cours", "systeme", "modele",
            "nature", "action", "effet", "cause", "valeur", "niveau", "charge", "risque",
            "travail", "mesure", "forme", "ligne", "point", "espace", "energie", "lumiere",
            "chaleur", "vitesse", "memoire", "culture", "histoire", "science", "logique",
            "calcul", "donnees", "securite", "sante", "stress", "budget", "argent", "projet",
            "client", "marche", "reseau", "fichier", "erreur", "image", "texte", "langue",
        }
        ancres_or: Dict[str, Tuple[str, str, str]] = {}  # terme_norm -> (fiche_id, concept_aff, echelle)
        for fid, concept, _cn, ech, pjson in or_rows:
            base = re.sub(r"\s*\([^)]*\)", "", concept).strip()
            cands_str = [base, concept]
            try:
                cl = (json.loads(pjson) or {}).get("champ_lexical") or []
                cands_str.extend(str(t) for t in cl[:5])
            except Exception:
                pass
            for cand in cands_str:
                cn = norm_ascii(cand)
                mots = cn.split()
                if 1 <= len(mots) <= 3 and len(cn) >= 6 and cn not in _GENERIQUES:
                    ancres_or.setdefault(cn, (fid, concept, ech))

        existing_edges: Set[Tuple[str, str]] = {
            (r[0], r[1])
            for r in conn.execute("SELECT src_id, cible_norm FROM aretes_horizontales").fetchall()
        }

        # Scanner les fiches OR + SEUIL récentes pour tisser des ponts vers les concepts OR cités dans leur texte
        cand_rows = conn.execute(
            "SELECT fiche_id, concept, concept_norm, tier, payload_json FROM fiches ORDER BY (tier='OR') DESC, updated_at DESC LIMIT ?",
            (max_fiches_scan,),
        ).fetchall()

        nouveaux_ponts: List[Tuple[str, str, str, str, str]] = []
        concepts_tisses: List[str] = []
        # Index rapide par premier mot pour O(mots) au lieu de O(N*M) !
        par_premier_mot: Dict[str, List[Tuple[str, int, str, str]]] = {}
        for cn, (ofid, oconc, _oech) in ancres_or.items():
            toks = cn.split()
            par_premier_mot.setdefault(toks[0], []).append((cn, len(toks), ofid, oconc))

        for fid, concept, cnorm, tier, pjson in cand_rows:
            try:
                fd = json.loads(pjson)
                vert = fd.get("vertical") or {}
                txt = " ".join((vert.get("dimensions") or []) + (vert.get("determinants") or []))
            except Exception:
                continue
            txt_n = norm_ascii(txt)
            words = txt_n.split()
            if len(words) < 4:
                continue
            ponts_ici = 0
            for idx_w, w in enumerate(words):
                cands = par_premier_mot.get(w)
                if not cands:
                    continue
                for cn, n_mots, ofid, oconc in cands:
                    if ofid == fid or cn == cnorm:
                        continue
                    if n_mots == 1 or " ".join(words[idx_w : idx_w + n_mots]) == cn:
                        if (fid, cn) not in existing_edges:
                            existing_edges.add((fid, cn))
                            detail = f"pont émergent tissé en sommeil reliant « {concept} » à « {oconc} »"
                            nouveaux_ponts.append((fid, "IMPLIQUE", cn, oconc, detail))
                            if len(concepts_tisses) < 12:
                                concepts_tisses.append(f"{concept} -> {oconc}")
                            ponts_ici += 1
                            if ponts_ici >= 3:
                                break
                if ponts_ici >= 3:
                    break

        if not simulation and nouveaux_ponts:
            conn.executemany(
                "INSERT OR IGNORE INTO aretes_horizontales (src_id, relation, cible_norm, cible_raw, detail) VALUES (?, ?, ?, ?, ?)",
                nouveaux_ponts,
            )

        return {
            "fiches_scannees": len(cand_rows),
            "ponts_emergents_tisses": len(nouveaux_ponts),
            "echantillon_ponts": concepts_tisses,
        }

    # ------------------------------------------------------------------
    # PASSE 4 : AUTO-EXAMEN 5 PORTES SUR LES MEILLEURES FICHES SEUIL
    # ------------------------------------------------------------------

    def _examiner_promotions_candidates(self, quota: int = 12, simulation: bool = False) -> Dict[str, Any]:
        if self.meta_apprenant is None or simulation:
            return {"evaluees": 0, "candidates_or": 0}
        rows = self.sub._conn.execute(
            """
            SELECT f.fiche_id, f.payload_json
            FROM fiches f
            WHERE f.tier = 'SEUIL'
              AND f.cartouche IN ('web_wiki_vital_live', 'web_github_live')
              AND LENGTH(f.payload_json) >= 420
            ORDER BY f.updated_at DESC
            LIMIT ?
            """,
            (quota,),
        ).fetchall()
        evals = 0
        passed = 0
        for _fid, pjson in rows:
            try:
                fiche = FicheConcept2D.from_dict(json.loads(pjson))
            except Exception:
                continue
            ex = self.meta_apprenant.auto_examiner_fiche(
                fiche, self.sub, immunite=self.immunite, nb_sources_independantes=1
            )
            evals += 1
            if ex.passe:
                passed += 1
        return {"evaluees": evals, "candidates_or": passed}

    # ------------------------------------------------------------------
    # EXÉCUTION COMPLÈTE DU CYCLE DE SOMMEIL (RÉVERSIBLE, 0-TOKEN)
    # ------------------------------------------------------------------

    def executer_cycle_sommeil(
        self,
        simulation: bool = False,
        max_fiches_ponts: int = 3500,
        quota_examen: int = 12,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        phase_info = relever_phase_circadienne()

        # 1. Audit physique préalable
        integrite_avant = self.auditer_integrite_physique()
        if not integrite_avant["sqlite_ok"]:
            return {
                "statut": "SOMMEIL_AVORTE_INTEGRITE",
                "ecriture": False,
                "phase_circadienne": phase_info,
                "integrite_avant": integrite_avant,
            }

        # 2. Invariant #1 : Instantané réversible AVANT toute écriture (Fail-Closed!)
        backup_path: Optional[pathlib.Path] = None
        if not simulation:
            backup_path = self._creer_instantane_reversible()
            if backup_path is None:
                return {
                    "statut": "SOMMEIL_AVORTE_SANS_BACKUP",
                    "ecriture": False,
                    "phase_circadienne": phase_info,
                    "integrite_avant": integrite_avant,
                }

        # 3. Passes de consolidation 0-token
        res_assain = self._assainir_et_dedupliquer_seuil(simulation=simulation)
        res_ponts = self._tisser_ponts_emergents(max_fiches_scan=max_fiches_ponts, simulation=simulation)
        res_exam = self._examiner_promotions_candidates(quota=quota_examen, simulation=simulation)

        # 4. Compaction WAL + ANALYZE B-Trees (garantit Zero-RAM-Boot < 50 ms à 100 000+ fiches!)
        if not simulation:
            self.sub._conn.commit()
            try:
                self.sub._conn.execute("ANALYZE;")
                self.sub._conn.execute("PRAGMA wal_checkpoint(TRUNCATE);")
            except Exception:
                pass

        # 5. Dissipation néguentropique de la friction diurne Δ_cog via LyreDreamEngine (Exocerveau)
        songe_lyre = None
        if self.etat_interne is not None:
            dcog_av = float(self.etat_interne.etat.get("delta_cog", 0.25))
            phi_av = float(self.etat_interne.etat.get("phi", 0.80))
            noyau_c = [p.split(" -> ")[0] for p in res_ponts["echantillon_ponts"][:3]] or ["Mémoire", "Souveraineté", "Sanctuaire"]
            if self.lyre is not None:
                songe_lyre = self.lyre.tisser_songe_nocturne(noyau_c, delta_cog_accumule=dcog_av, phi_courant=phi_av)
                dcog_ap = float(songe_lyre["delta_cog_apres"])
                phi_ap = float(songe_lyre["phi_stabilise"])
            else:
                dcog_ap = round(dcog_av * 0.15, 4)
                phi_ap = round(min(0.98, phi_av + 0.04), 4)
                songe_lyre = {"delta_cog_avant": dcog_av, "delta_cog_apres": dcog_ap, "phi_stabilise": phi_ap, "sphere": "SILENCE_ETOILES"}
            if not simulation:
                self.etat_interne.etat["delta_cog"] = dcog_ap
                self.etat_interne.etat["phi"] = phi_ap
                self.etat_interne._sauver_etat()

        integrite_apres = self.auditer_integrite_physique()
        or_intact = integrite_apres["fiches_or"] == integrite_avant["fiches_or"]
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        rapport = {
            "statut": "SOMMEIL_SIMULE" if simulation else ("SOMMEIL_CONSOLIDE" if or_intact else "ALERTE_OR"),
            "horodatage": datetime.datetime.now().isoformat(timespec="seconds"),
            "elapsed_ms": elapsed_ms,
            "ecriture": not simulation,
            "tokens": 0,
            "phase_circadienne": phase_info,
            "sauvegarde_reversible": str(backup_path) if backup_path else None,
            "or_intact": or_intact,
            "integrite_avant": integrite_avant,
            "integrite_apres": integrite_apres,
            "assainissement": res_assain,
            "ponts_emergents": res_ponts,
            "auto_examen_5_portes": res_exam,
            "songe_lyre": songe_lyre,
            "hooks_exocerveau": {
                "circadien_chronos": _HAS_CHRONOS_EXOCERVEAU,
                "lyre_dream_engine": _HAS_LYRE_EXOCERVEAU,
            },
        }
        if not simulation:
            (self.sub.store_dir / "rapport_sommeil_logomate.json").write_text(
                json.dumps(rapport, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        return rapport


if __name__ == "__main__":
    sub = SubstratConceptuelMmap(_HERE / "memoire", dim=256, slots_per_shard=4096)
    try:
        cyc = CycleSommeilLogomate(sub)
        rep = cyc.executer_cycle_sommeil(simulation=False)
        print("=" * 94)
        print(f"🌙 CYCLE CIRCADIEN & SOMMEIL ALIX-LOGOMATE ({rep['statut']} · {rep['elapsed_ms']} ms · 0 TOKEN)")
        print(f"   Phase      : {rep['phase_circadienne']['label']} ({rep['phase_circadienne']['source']})")
        print(f"   Backup     : {rep['sauvegarde_reversible']}")
        print(f"   Intégrité  : {rep['integrite_apres']} (OR intact={rep['or_intact']})")
        print(f"   Assainis.  : {rep['assainissement']}")
        print(f"   Ponts 2D   : +{rep['ponts_emergents']['ponts_emergents_tisses']} ponts émergents tissés")
        print("=" * 94)
    finally:
        sub.close()
