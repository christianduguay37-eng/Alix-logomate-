#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Couche de Méta-Apprentissage Souverain 0-Token (« Apprendre à Apprendre » — `meta_apprenant_0token.py`).

100 % ZÉRO TOKEN · 0 GPU · 0 BACKPROP OPAQUE · INSPECTABLE · SOUS VERROU HUMAIN TH117.

Quatre mécanismes réels et falsifiables de méta-contrôle cognitif :
  1. **Cartographie de l'Ignorance & des Frictions** (`enregistrer_lacune`, `diagnostiquer_angles_morts`) :
       Journalise automatiquement chaque `ABSTENTION`, correction de parole `/corriger`, procédure
       manquante ou dérive de prévision (Score de Brier > 0,18), puis hiérarchise les angles morts
       prioritaires par fréquence et impact.
  2. **Méta-Routeur d'Étude & Décomposeur Atomique** (`planifier_etude`, `decomposer_concepts`) :
       Identifie le type exact de manque (`LACUNE_CONCEPT`, `LACUNE_PROCEDURE`, `FRICTION_PAROLE`,
       `DERIVE_PREVISION`), découpe les questions composées en concepts atomiques et choisit la
       stratégie d'acquisition classée par taux de survie empirique.
  3. **Auto-Examen & Falsification Interne en 5 Portes avant Promotion `OR`** (`auto_examiner_fiche`) :
       Avant qu'une connaissance acquise en sas `SEUIL` puisse être proposée à la promotion `OR`,
       Alix l'éprouve sur 5 portes :
         - Porte 1 : Complétude 2D CDDI (dimensions, champ lexical, échelle)
         - Porte 2 : Non-contradiction avec les 902 brûlures `M-` des Cartouches `OR`
         - Porte 3 : Audit Immunité (Filtres F1..F9 & Sonde Lucifer Nœud D)
         - Porte 4 : Auto-interrogation par rappel réel sur le substrat `.mmap`
         - Porte 5 : Convergence multi-source -> file `CANDIDATE_OR` / `PRETE_PROMOTION_OR`
       Verrou souverain absolu : Alix PROPOSE, seul l'humain approuve la promotion `SEUIL -> OR` !
  4. **Méta-Mémoire des Stratégies** (`strategies_perf`, `rapport_meta`) :
       Mesure le taux de survie bayésien (Laplace) de chaque source et méthode d'étude dans le temps
       et réordonne automatiquement ses priorités d'acquisition selon ce qui réussit vraiment.
"""

from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import re
import sqlite3
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import FicheConcept2D, norm_ascii
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from memoire_hopfield_mmap import MemoireHopfieldMmap
from mmap_conceptuel_2d import MorphoLexicalEncoder256, SubstratConceptuelMmap


TYPES_LACUNE = ("LACUNE_CONCEPT", "LACUNE_PROCEDURE", "FRICTION_PAROLE", "DERIVE_PREVISION")

STRATEGIES_INITIALES = (
    "ENSEIGNEMENT_DIRECT_CHRISTIAN",
    "WIKIPEDIA_FR_PARQUET",
    "CATHEDRALE_LOCALE",
    "DECOMPOSITION_ATOMIQUE",
    "WEB_OUVERT",
)

_POIDS_LACUNE = {
    "DERIVE_PREVISION": 1.6,
    "LACUNE_PROCEDURE": 1.4,
    "FRICTION_PAROLE": 1.3,
    "LACUNE_CONCEPT": 1.0,
}

_ENTITES_FICTIVES_CONNUES = re.compile(r"\b(?:zorblax|krazul|glorgon|brixon)[-_0-9]*\b", re.I)

_STOP_SUJET = {
    "c'est", "cest", "quoi", "qu'est-ce", "que", "qui", "comment", "pourquoi", "explique",
    "explique-moi", "fonctionne", "fonctionnent", "marche", "marchent", "difference", "entre",
    "est-ce", "vrai", "faux", "peux-tu", "donner", "parler", "moi", "sur", "dans", "pour",
    "avec", "sans", "une", "des", "les", "aux", "du", "de", "la", "le", "un", "l", "d",
}


def _clean_sujet_lacune(texte: str) -> str:
    s = re.sub(r"[?!.,;:«»\"()]+", " ", (texte or "").strip())
    s = re.sub(
        r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|explique(?:-moi)?|comment\s+(?:marche|fonctionne|faire)|quelle?\s+est\s+la\s+diff[ée]rence\s+entre)\s+",
        "",
        s,
        flags=re.I,
    ).strip()
    s = re.sub(r"^(?:le|la|les|l'|un|une|des)\s+", "", s, flags=re.I).strip()
    return s[:120]


def decomposer_concepts(question_ou_sujet: str) -> List[str]:
    """Décompose une question composée en concepts atomiques étudiables séparément (0 token)."""
    base = _clean_sujet_lacune(question_ou_sujet)
    if not base:
        return []
    # Couper sur " et ", " vs ", " ou ", " par rapport à " uniquement si les deux morceaux ont du sens
    parts = re.split(r"\s+(?:et|vs\.?|versus|par\s+rapport\s+[àa]|ainsi\s+que|puis)\s+", base, flags=re.I)
    atoms: List[str] = []
    for p in parts:
        p_clean = re.sub(r"^(?:le|la|les|l'|un|une|des|du|de\s+la|de\s+l')\s+", "", p.strip(), flags=re.I).strip()
        toks = [t for t in re.findall(r"[a-zA-ZÀ-ÿ0-9_-]{3,}", p_clean) if norm_ascii(t) not in _STOP_SUJET]
        if toks and p_clean not in atoms:
            atoms.append(p_clean)
    return atoms[:4] if atoms else [base]


def _est_pertinent_extrait(extrait: str, sujet: str) -> bool:
    stop = {"est", "une", "des", "les", "pour", "dans", "avec", "sur", "par", "plus", "sont"}
    ts = {t for t in re.findall(r"[a-z0-9]{4,}", norm_ascii(sujet)) if t not in stop}
    te = {t for t in re.findall(r"[a-z0-9]{4,}", norm_ascii(extrait)) if t not in stop}
    if not ts:
        return False
    if ts & te:
        return True
    return any(a[:5] == b[:5] for a in ts for b in te if len(a) >= 5 and len(b) >= 5)


@dataclass
class ResultatAutoExamen:
    fiche_id: str
    concept: str
    passe: bool
    statut_promotion: str          # REJETE_SEUIL | CANDIDATE_OR | PRETE_PROMOTION_OR
    score_examen: float            # [0.0 .. 1.0]
    portes: Dict[str, bool] = field(default_factory=dict)
    details: List[str] = field(default_factory=list)


class MetaApprenant0Token:
    """Organe de méta-apprentissage 100 % 0-token : sait ce qu'il ignore, comment étudier et s'auto-falsifier."""

    def __init__(self, store_dir: pathlib.Path | str, dim: int = 256, max_slots: int = 4096):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.store_dir / "meta_apprenant.sqlite"
        self.encoder = MorphoLexicalEncoder256(dim=dim, seed=202655)
        self.mem_lacunes = MemoireHopfieldMmap(self.store_dir / "meta_lacunes.mmap", dim=dim, max_slots=max_slots)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_db()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS lacunes (
                lid TEXT PRIMARY KEY,
                type_lacune TEXT NOT NULL,
                sujet_norm TEXT NOT NULL,
                sujet_affiche TEXT NOT NULL,
                exemple_question TEXT NOT NULL,
                occurrences INTEGER NOT NULL DEFAULT 1,
                statut TEXT NOT NULL DEFAULT 'OUVERTE',
                resolution_detail TEXT NOT NULL DEFAULT '',
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS strategies_perf (
                strategie TEXT PRIMARY KEY,
                essais INTEGER NOT NULL DEFAULT 0,
                succes_examen INTEGER NOT NULL DEFAULT 0,
                refutations INTEGER NOT NULL DEFAULT 0,
                taux_survie REAL NOT NULL DEFAULT 0.5,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS candidates_or (
                fiche_id TEXT PRIMARY KEY,
                concept TEXT NOT NULL,
                statut TEXT NOT NULL,
                score_examen REAL NOT NULL,
                portes_json TEXT NOT NULL,
                details_json TEXT NOT NULL,
                nb_sources INTEGER NOT NULL DEFAULT 1,
                approuvee_humain INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS journal_meta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                action TEXT NOT NULL,
                detail TEXT NOT NULL
            );
            """
        )
        now = time.time()
        # Priors initiaux honnêtes (s'ajustent ensuite purement par survie réelle !)
        priors = {
            "ENSEIGNEMENT_DIRECT_CHRISTIAN": (2, 2),
            "WIKIPEDIA_FR_PARQUET": (1, 1),
            "CATHEDRALE_LOCALE": (1, 1),
            "DECOMPOSITION_ATOMIQUE": (1, 1),
            "WEB_OUVERT": (0, 0),
        }
        for st in STRATEGIES_INITIALES:
            s0, e0 = priors.get(st, (0, 0))
            rate = round((s0 + 1.0) / (e0 + 2.0), 4)
            self._conn.execute(
                """
                INSERT OR IGNORE INTO strategies_perf
                    (strategie, essais, succes_examen, refutations, taux_survie, updated_at)
                VALUES (?, ?, ?, 0, ?, ?)
                """,
                (st, e0, s0, rate, now),
            )
        self._conn.commit()

    def close(self) -> None:
        for obj in (self.mem_lacunes, self._conn):
            try:
                obj.close()
            except Exception:
                pass

    def _log(self, action: str, detail: str) -> None:
        self._conn.execute(
            "INSERT INTO journal_meta (ts, action, detail) VALUES (?, ?, ?)",
            (time.time(), action, detail[:300]),
        )

    # ------------------------------------------------------------------
    # 1. CARTOGRAPHIE DE L'IGNORANCE & DES FRICTIONS
    # ------------------------------------------------------------------

    def enregistrer_lacune(
        self,
        type_lacune: str,
        sujet: str,
        question_brute: str = "",
    ) -> Optional[Dict[str, Any]]:
        """Enregistre un angle mort réel (en filtrant les entités fictives de test pour garder la carte propre)."""
        t_u = type_lacune.strip().upper()
        if t_u not in TYPES_LACUNE:
            t_u = "LACUNE_CONCEPT"
        suj_aff = _clean_sujet_lacune(sujet or question_brute)
        suj_norm = norm_ascii(suj_aff)
        if len(suj_norm) < 3:
            return None
        # Ne pas polluer le programme d'étude avec des entités volontairement fictives (Zorblax-999...)
        if _ENTITES_FICTIVES_CONNUES.search(suj_aff) or _ENTITES_FICTIVES_CONNUES.search(question_brute):
            return {"status": "IGNORE_ENTITE_FICTIVE", "sujet": suj_aff}

        lid = hashlib.sha256(f"{t_u}|{suj_norm}".encode("utf-8")).hexdigest()[:14]
        now = time.time()
        row = self._conn.execute(
            "SELECT occurrences, statut FROM lacunes WHERE lid = ?",
            (lid,),
        ).fetchone()
        if row is not None:
            occ = int(row[0]) + 1
            self._conn.execute(
                "UPDATE lacunes SET occurrences=?, exemple_question=?, statut='OUVERTE', updated_at=? WHERE lid=?",
                (occ, (question_brute or suj_aff)[:220], now, lid),
            )
            status = "INCREMENTE"
        else:
            occ = 1
            self._conn.execute(
                """
                INSERT INTO lacunes
                    (lid, type_lacune, sujet_norm, sujet_affiche, exemple_question, occurrences, statut, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 1, 'OUVERTE', ?, ?)
                """,
                (lid, t_u, suj_norm, suj_aff, (question_brute or suj_aff)[:220], now, now),
            )
            vec = self.encoder.encode(f"{t_u} {suj_aff}")
            self.mem_lacunes.graver_1shot(vec, vec, sign=+1.0, init_B=1.0)
            status = "NOUVELLE_LACUNE"

        self._conn.commit()
        return {"status": status, "lid": lid, "type_lacune": t_u, "sujet": suj_aff, "occurrences": occ}

    def marquer_lacune_resolue(self, lid: str, detail: str) -> None:
        self._conn.execute(
            "UPDATE lacunes SET statut='RESOLUE', resolution_detail=?, updated_at=? WHERE lid=?",
            (detail[:220], time.time(), lid),
        )
        self._conn.commit()

    def diagnostiquer_angles_morts(self, top_k: int = 10) -> List[Dict[str, Any]]:
        """Classe les angles morts ouverts par priorité (fréquence × poids de criticité)."""
        rows = self._conn.execute(
            """
            SELECT lid, type_lacune, sujet_affiche, exemple_question, occurrences, updated_at
            FROM lacunes WHERE statut='OUVERTE'
            """
        ).fetchall()
        items: List[Dict[str, Any]] = []
        for lid, tl, suj, ex, occ, upd in rows:
            prio = round(int(occ) * _POIDS_LACUNE.get(tl, 1.0), 2)
            items.append({
                "lid": lid,
                "type_lacune": tl,
                "sujet": suj,
                "exemple": ex,
                "occurrences": int(occ),
                "priorite": prio,
            })
        items.sort(key=lambda x: (-x["priorite"], -x["occurrences"], x["sujet"]))
        return items[:top_k]

    # ------------------------------------------------------------------
    # 2. MÉTA-MÉMOIRE DE STRATÉGIES & MÉTA-ROUTEUR D'ÉTUDE
    # ------------------------------------------------------------------

    def enregistrer_resultat_strategie(
        self,
        strategie: str,
        succes_examen: bool,
        refutation_ulterieure: bool = False,
    ) -> Dict[str, Any]:
        """Met à jour le taux de survie bayésien (Laplace) d'une stratégie d'apprentissage."""
        st = strategie.strip().upper()
        now = time.time()
        row = self._conn.execute(
            "SELECT essais, succes_examen, refutations FROM strategies_perf WHERE strategie=?",
            (st,),
        ).fetchone()
        if row is None:
            essais, suc, ref = 0, 0, 0
        else:
            essais, suc, ref = int(row[0]), int(row[1]), int(row[2])

        if refutation_ulterieure:
            ref += 1
            suc = max(0, suc - 1)
        else:
            essais += 1
            if succes_examen:
                suc += 1

        # Taux de survie empirique lissé Laplace pénalisant les réfutations ultérieures
        taux = round(max(0.05, min(0.99, (suc + 1.0) / (essais + ref + 2.0))), 4)
        self._conn.execute(
            """
            INSERT INTO strategies_perf (strategie, essais, succes_examen, refutations, taux_survie, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(strategie) DO UPDATE SET
                essais=excluded.essais, succes_examen=excluded.succes_examen,
                refutations=excluded.refutations, taux_survie=excluded.taux_survie,
                updated_at=excluded.updated_at
            """,
            (st, essais, suc, ref, taux, now),
        )
        self._log("MAJ_STRATEGIE", f"{st}: succes={suc}/{essais}, refut={ref}, survie={taux}")
        self._conn.commit()
        return {"strategie": st, "essais": essais, "succes_examen": suc, "refutations": ref, "taux_survie": taux}

    def classer_strategies(self) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT strategie, essais, succes_examen, refutations, taux_survie FROM strategies_perf ORDER BY taux_survie DESC, succes_examen DESC"
        ).fetchall()
        return [
            {"strategie": r[0], "essais": int(r[1]), "succes_examen": int(r[2]), "refutations": int(r[3]), "taux_survie": float(r[4])}
            for r in rows
        ]

    def planifier_etude(self, demande: str) -> Dict[str, Any]:
        """Choisit automatiquement la bonne méthode d'apprentissage selon la nature du manque."""
        qa = norm_ascii(demande)
        if any(k in qa for k in ("procedure", "playbook", "etapes", "comment faire", "depanner", "marche a suivre")):
            t_lac = "LACUNE_PROCEDURE"
            methode = "Structurer en Playbook opérationnel (Prérequis -> Étapes -> Contrôles -> Interdits M-) via `/apprendre_procedure`."
        elif any(k in qa for k in ("brier", "prevision", "scenario", "calibr")):
            t_lac = "DERIVE_PREVISION"
            methode = "Collecter le verdict réel via `/verdict_scenario` pour recalibrer les couches écosystémiques par Score de Brier."
        elif any(k in qa for k in ("formulation", "mal dit", "style", "phrase", "corriger")):
            t_lac = "FRICTION_PAROLE"
            methode = "Brûler la formulation raide en `M-` et délexicaliser la correction en `M+` via `/corriger`."
        else:
            t_lac = "LACUNE_CONCEPT"
            methode = "Décomposer en concepts atomiques, distiller en 2D (`Vertical × Horizontal × M-`) dans `SEUIL`, puis passer l'auto-examen en 5 portes."

        atomes = decomposer_concepts(demande)
        strats = self.classer_strategies()
        return {
            "type_manque": t_lac,
            "concepts_atomiques": atomes,
            "methode_recommandee": methode,
            "ordre_strategies": [s["strategie"] for s in strats],
        }

    # ------------------------------------------------------------------
    # 3. AUTO-EXAMEN & FALSIFICATION INTERNE EN 5 PORTES AVANT `OR`
    # ------------------------------------------------------------------

    def auto_examiner_fiche(
        self,
        fiche: FicheConcept2D,
        substrat_2d: SubstratConceptuelMmap,
        immunite: Any = None,
        nb_sources_independantes: int = 1,
    ) -> ResultatAutoExamen:
        """Éprouve une fiche `SEUIL` sur 5 portes objectives avant de la proposer en `CANDIDATE_OR`."""
        portes: Dict[str, bool] = {}
        details: List[str] = []

        # PORTE 1 : Complétude structurelle 2D CDDI
        dims_txt = " ".join(fiche.vertical.dimensions).strip()
        p1 = bool(
            len(fiche.concept.strip()) >= 2
            and len(dims_txt) >= 25
            and len(fiche.champ_lexical) >= 2
            and fiche.echelle in ("PHYSIQUE", "MATERIEL", "CODE", "ALIX", "HUMAIN", "MACRO")
        )
        portes["P1_completude_2d"] = p1
        if not p1:
            details.append("P1 échec : définition 2D ou champ lexical trop pauvre.")

        # PORTE 2 : Non-contradiction avec les brûlures `M-` existantes des Cartouches OR
        texte_complet = f"{fiche.concept}. {fiche.vertical.to_text()}"
        hit_mneg = substrat_2d.sonder_brulures_mneg_globales(texte_complet)
        p2 = True
        if hit_mneg is not None:
            f_conflit, br_txt, sc_br = hit_mneg
            # Ignorer si c'est une brûlure portée par la fiche elle-même
            if f_conflit.fiche_id != fiche.fiche_id and sc_br >= 0.62:
                p2 = False
                details.append(f"P2 échec : contradiction M- avec `{f_conflit.concept}` ({br_txt[:90]}).")
        portes["P2_non_contradiction_mneg_or"] = p2

        # PORTE 3 : Audit Immunité (Filtres F1..F9 & Lucifer Nœud D)
        p3 = True
        if immunite is not None:
            aud = immunite.auditer_entree(texte_complet)
            alertes = aud.get("alertes") or []
            # Bloquer uniquement si un filtre de clôture F1..F9 fort ou signal D critique infecte la définition
            forts = [a for a in alertes if a.startswith(("Filtre F", "D1:", "D2:", "D3:"))]
            if forts:
                p3 = False
                details.append(f"P3 échec : marqueur discursif/clôture détecté ({forts[0]}).")
        portes["P3_immunite_lucifer_f9"] = p3

        # PORTE 4 : Auto-interrogation réelle sur le substrat `.mmap`
        p4 = False
        q_auto = f"C'est quoi {fiche.concept} ?"
        hits = substrat_2d.sonder_top_k(q_auto, top_k=3, seuil=0.75)
        for h in hits:
            if h["fiche_id"] == fiche.fiche_id or norm_ascii(h["fiche"].concept) == norm_ascii(fiche.concept):
                p4 = True
                break
        portes["P4_auto_rappel_mmap"] = p4
        if not p4:
            details.append("P4 échec : le substrat ne rappelle pas la fiche sur sa propre question de contrôle.")

        # PORTE 5 : Consolidation multi-sources / liens transversaux
        nb_src = max(int(nb_sources_independantes), int(fiche.validations_reelles))
        has_richness = bool(fiche.horizontal or fiche.brules or fiche.vertical.determinants)
        p5 = bool(nb_src >= 2 and has_richness)
        portes["P5_convergence_multisource"] = p5

        core_ok = p1 and p2 and p3 and p4
        score = round(sum(1.0 for v in portes.values() if v) / len(portes), 2)
        if not core_ok:
            statut = "REJETE_SEUIL"
        elif p5:
            statut = "PRETE_PROMOTION_OR"
        else:
            statut = "CANDIDATE_OR"
            details.append("P5 en attente : 1 seule source pour l'instant (reste en file d'approbation humaine).")

        # Enregistrer dans la file de révision humaine si core_ok
        now = time.time()
        if core_ok:
            self._conn.execute(
                """
                INSERT INTO candidates_or
                    (fiche_id, concept, statut, score_examen, portes_json, details_json, nb_sources, approuvee_humain, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                ON CONFLICT(fiche_id) DO UPDATE SET
                    statut=excluded.statut, score_examen=excluded.score_examen,
                    portes_json=excluded.portes_json, details_json=excluded.details_json,
                    nb_sources=MAX(candidates_or.nb_sources, excluded.nb_sources),
                    updated_at=excluded.updated_at
                """,
                (
                    fiche.fiche_id,
                    fiche.concept,
                    statut,
                    score,
                    json.dumps(portes, ensure_ascii=False),
                    json.dumps(details, ensure_ascii=False),
                    nb_src,
                    now,
                    now,
                ),
            )
            self._log("AUTO_EXAMEN_OK", f"{fiche.concept} -> {statut} ({score:.2f})")
            self._conn.commit()
        else:
            self._log("AUTO_EXAMEN_REJET", f"{fiche.concept} -> REJETE_SEUIL | {details}")
            self._conn.commit()

        return ResultatAutoExamen(
            fiche_id=fiche.fiche_id,
            concept=fiche.concept,
            passe=core_ok,
            statut_promotion=statut,
            score_examen=score,
            portes=portes,
            details=details,
        )

    def lister_candidates_or(self, non_approuvees_seulement: bool = True) -> List[Dict[str, Any]]:
        sql = "SELECT fiche_id, concept, statut, score_examen, nb_sources, approuvee_humain FROM candidates_or"
        if non_approuvees_seulement:
            sql += " WHERE approuvee_humain = 0"
        sql += " ORDER BY score_examen DESC, nb_sources DESC"
        return [
            {
                "fiche_id": r[0],
                "concept": r[1],
                "statut": r[2],
                "score_examen": float(r[3]),
                "nb_sources": int(r[4]),
                "approuvee_humain": bool(r[5]),
            }
            for r in self._conn.execute(sql).fetchall()
        ]

    def approuver_candidate_humain(
        self,
        concept_ou_fid: str,
        substrat_2d: SubstratConceptuelMmap,
        cartouche: str = "promu_meta_apprenant",
    ) -> Dict[str, Any]:
        """Seul l'humain peut déclencher la promotion finale `SEUIL -> OR` après auto-examen."""
        cible = (concept_ou_fid or "").strip()
        row = self._conn.execute(
            "SELECT fiche_id, concept, statut FROM candidates_or WHERE fiche_id = ? OR LOWER(concept) = LOWER(?)",
            (cible, cible),
        ).fetchone()
        if row is None:
            return {"status": "INTROUVABLE", "cible": cible}
        fid, concept, st = row[0], row[1], row[2]
        promo = substrat_2d.promouvoir_vers_or(fid, cartouche=cartouche)
        if promo.get("status") in ("PROMU_OR", "DEJA_OR"):
            self._conn.execute(
                "UPDATE candidates_or SET approuvee_humain=1, statut='PROMUE_OR', updated_at=? WHERE fiche_id=?",
                (time.time(), fid),
            )
            self._log("PROMOTION_HUMAINE_OR", f"{concept} ({fid}) -> OR")
            self._conn.commit()
        return {"status": promo.get("status"), "fiche_id": fid, "concept": concept, "cartouche": cartouche}

    # ------------------------------------------------------------------
    # 4. SESSION D'ÉTUDE AUTONOME ENCADRÉE (SANS AUTO-PROMOTION OR !)
    # ------------------------------------------------------------------

    def session_etude_autonome(
        self,
        substrat_2d: SubstratConceptuelMmap,
        source_fn: Callable[[str], Optional[str]],
        immunite: Any = None,
        sujets_explicites: Optional[List[str]] = None,
        max_items: int = 4,
    ) -> Dict[str, Any]:
        """Étudie les angles morts prioritaires (ou des sujets demandés), distille en SEUIL, auto-examine et met à jour les stratégies."""
        t0 = time.perf_counter()
        cibles: List[Tuple[Optional[str], str]] = []
        if sujets_explicites:
            for s in sujets_explicites:
                for at in decomposer_concepts(s):
                    cibles.append((None, at))
        else:
            for am in self.diagnostiquer_angles_morts(top_k=max_items * 2):
                if am["type_lacune"] == "LACUNE_CONCEPT":
                    for at in decomposer_concepts(am["sujet"]):
                        cibles.append((am["lid"], at))

        cibles = cibles[:max_items]
        resultats: List[Dict[str, Any]] = []
        n_ok = 0

        for lid, sujet in cibles:
            extrait = source_fn(sujet)
            src_name = (getattr(source_fn, "last_source_name", "") or "WIKIPEDIA_FR_PARQUET").upper()
            if "WIKI" in src_name:
                strat_key = "WIKIPEDIA_FR_PARQUET"
            elif "CATHEDRALE" in src_name:
                strat_key = "CATHEDRALE_LOCALE"
            elif "WEB" in src_name:
                strat_key = "WEB_OUVERT"
            else:
                strat_key = "DECOMPOSITION_ATOMIQUE"

            if not extrait or not _est_pertinent_extrait(extrait, sujet):
                self.enregistrer_resultat_strategie(strat_key, succes_examen=False)
                resultats.append({"sujet": sujet, "statut": "AUCUNE_SOURCE_FIABLE", "strategie": strat_key})
                continue

            fiche, _, errs = distiller_en_alix_2d_0llm(extrait, sujet=sujet, provenance=f"META_ETUDE/{src_name}")
            if fiche is None or errs:
                self.enregistrer_resultat_strategie(strat_key, succes_examen=False)
                resultats.append({"sujet": sujet, "statut": "ECHEC_DISTILLATION", "strategie": strat_key, "erreurs": errs})
                continue

            # Gravure STRICTEMENT en sas de quarantaine SEUIL (jamais OR directement !)
            grav = substrat_2d.graver_1shot(fiche, tier="SEUIL", cartouche="seuil_meta_etude")
            # Auto-examen interne en 5 portes
            exam = self.auto_examiner_fiche(fiche, substrat_2d, immunite=immunite, nb_sources_independantes=1)
            self.enregistrer_resultat_strategie(strat_key, succes_examen=exam.passe)

            if exam.passe:
                n_ok += 1
                if lid:
                    self.marquer_lacune_resolue(lid, f"Étudié via {strat_key} -> {exam.statut_promotion} ({exam.score_examen})")

            resultats.append({
                "sujet": sujet,
                "concept": fiche.concept,
                "strategie": strat_key,
                "gravure": grav["status"],
                "auto_examen": exam.statut_promotion,
                "score_examen": exam.score_examen,
                "portes": exam.portes,
            })

        return {
            "etudies": len(cibles),
            "reussis_auto_examen": n_ok,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "resultats": resultats,
        }

    def rapport_meta(self) -> Dict[str, Any]:
        n_ouv = int(self._conn.execute("SELECT COUNT(*) FROM lacunes WHERE statut='OUVERTE'").fetchone()[0])
        n_res = int(self._conn.execute("SELECT COUNT(*) FROM lacunes WHERE statut='RESOLUE'").fetchone()[0])
        n_cand = int(self._conn.execute("SELECT COUNT(*) FROM candidates_or WHERE approuvee_humain=0").fetchone()[0])
        n_app = int(self._conn.execute("SELECT COUNT(*) FROM candidates_or WHERE approuvee_humain=1").fetchone()[0])
        return {
            "lacunes_ouvertes": n_ouv,
            "lacunes_resolues": n_res,
            "candidates_or_en_attente": n_cand,
            "candidates_promues_humain": n_app,
            "top_angles_morts": self.diagnostiquer_angles_morts(5),
            "strategies_classees": self.classer_strategies(),
        }
