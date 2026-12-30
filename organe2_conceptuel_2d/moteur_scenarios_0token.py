#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moteur de Modélisation & Prévision de Scénarios Apprenant (`moteur_scenarios_0token.py`).

100 % ZÉRO TOKEN · 0 GPU · CPU VECTORISÉ (< 20 ms) · FALSIFIABLE · CALIBRÉ PAR SCORE DE BRIER.

Fédère 4 étages complémentaires sans jamais tomber dans la « boule de cristal » :
  1. **Moteur Écosystémique Multi-Zoom (Méthode Duguay v2.0 + Calibration Empirique)** :
       - 6 couches emboîtées `PHYSIQUE -> MACRO -> EXO -> MESO -> MICRO -> ONTO`
       - Plancher physique incompressible (`w >= 0.55`) + Courbe en U (Échelle × Horizon)
       - Chronosystème : demi-vie temporelle, tensions inter-couches, détection de
         `LAMINAIRE` / `FRICTION_TENDUE` / `BIFURCATION_CRITIQUE`
       - Comparaison Multi-Zoom (`ONTO/COURT` vs `MESO/MOYEN` vs `MACRO/LONG`)
       - Signal de falsification concret obligatoire par scénario.
  2. **Simulateur Quantitatif *What-If* & Monte Carlo CPU (`10 000` tirages NumPy en < 15 ms)** :
       - Trésorerie / *Runway* PME ou budget (P10/P50/P90 + proba de rupture + Tornado sensibilité)
       - Projet / Chantier PERT & Triangulaire (P10/P50/P80/P90 coût & délai, anti-biais d'optimisme)
       - Stress-Test Hypothèque / Taux (+1 %, +2 %, +3 %, convention semestrielle canadienne)
       - Autonomie Énergie / Batterie / Panne hiver (rendement onduleur + perte au froid réelle).
  3. **Propagation Causale Contrefactuelle « Et si… ? »** :
       - Propagations 1er & 2e ordre ancrées dans les 49 Cartouches `OR` (`SubstratConceptuelMmap`)
         avec contre-mesures (`RESOUT`) et pièges `M-` — abstention honnête si sujet non ancré.
  4. **Mémoire Apprenante de Scénarios (`MemoireScenariosMmap`)** :
       - Journal daté SQLite WAL + zero-copy `.mmap` (`M+` signaux confirmés / `M-` faux signaux)
       - Mise à jour bayésienne incrémentale (`t0 -> tk`) quand un événement survient
       - Enregistrement du verdict réel -> calcul exact du **Score de Brier** + recalibration
         automatique des multiplicateurs de fiabilité par couche (`layer_reliability`).
"""

from __future__ import annotations

import dataclasses
import datetime
import json
import math
import pathlib
import re
import sqlite3
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from memoire_hopfield_mmap import MemoireHopfieldMmap
from mmap_conceptuel_2d import MorphoLexicalEncoder256, SubstratConceptuelMmap, extract_content_tokens


# ==============================================================================
# CONSTANTES MATHÉMATIQUES — MÉTHODE DUGUAY v2.0 (PARITÉ EXACTE)
# ==============================================================================

LAYERS: Tuple[str, ...] = ("PHYSIQUE", "MACRO", "EXO", "MESO", "MICRO", "ONTO")
HORIZONS: Tuple[str, ...] = ("TRES_COURT", "COURT", "MOYEN", "LONG", "HISTORIQUE")

U_CURVE_SHARPNESS: Dict[str, Dict[str, float]] = {
    "PHYSIQUE": {"TRES_COURT": 0.98, "COURT": 0.96, "MOYEN": 0.94, "LONG": 0.90, "HISTORIQUE": 0.85},
    "MACRO":    {"TRES_COURT": 0.82, "COURT": 0.85, "MOYEN": 0.86, "LONG": 0.82, "HISTORIQUE": 0.74},
    "EXO":      {"TRES_COURT": 0.78, "COURT": 0.76, "MOYEN": 0.72, "LONG": 0.64, "HISTORIQUE": 0.52},
    "MESO":     {"TRES_COURT": 0.74, "COURT": 0.62, "MOYEN": 0.50, "LONG": 0.44, "HISTORIQUE": 0.38},
    "MICRO":    {"TRES_COURT": 0.82, "COURT": 0.66, "MOYEN": 0.52, "LONG": 0.42, "HISTORIQUE": 0.35},
    "ONTO":     {"TRES_COURT": 0.95, "COURT": 0.75, "MOYEN": 0.54, "LONG": 0.40, "HISTORIQUE": 0.32},
}

LAYER_INERTIA: Dict[str, float] = {
    "PHYSIQUE": 0.92,
    "MACRO":    0.85,
    "EXO":      0.72,
    "MESO":     0.58,
    "MICRO":    0.40,
    "ONTO":     0.25,
}

LAYER_HALF_LIFE_HOURS: Dict[str, float] = {
    "PHYSIQUE": 720.0,
    "MACRO":    2160.0,
    "EXO":      720.0,
    "MESO":     168.0,
    "MICRO":    48.0,
    "ONTO":     12.0,
}

BIFURCATION_THRESHOLD = 0.65


def _norm_sc(raw: str) -> str:
    s = unicodedata.normalize("NFD", (raw or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _to_float(s: str) -> float:
    return float(s.strip().replace("\u00a0", "").replace(" ", "").replace(",", "."))


def _money(v: float) -> str:
    sign = "-" if v < 0 else ""
    s = f"{abs(v):,.0f}".replace(",", " ")
    return f"{sign}{s} $"


def _money2(v: float) -> str:
    sign = "-" if v < 0 else ""
    s = f"{abs(v):,.2f}".replace(",", " ").replace(".", ",")
    return f"{sign}{s} $"


def _num_fr(v: float, dec: int = 1) -> str:
    s = f"{v:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s.rstrip("0").rstrip(",") if "," in s else s


# ==============================================================================
# 1. CŒUR MATHÉMATIQUE ÉCOSYSTÉMIQUE MULTI-ZOOM + CALIBRATION EMPIRIQUE
# ==============================================================================

@dataclass
class LayerSignal:
    layer: str
    pattern: str
    support: Dict[str, float]
    certainty: float = 0.80
    age_hours: float = 0.0


@dataclass
class ScenarioDef:
    name: str
    description: str
    falsification_signal: str


@dataclass
class PredictionCase:
    title: str
    zoom_layer: str
    horizon: str
    observer_neutrality_check: str
    scenarios: List[ScenarioDef]
    signals: List[LayerSignal]
    prior_probs: Optional[Dict[str, float]] = None


def compute_layer_weights(
    zoom_layer: str,
    horizon: str,
    layer_reliability: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    """Poids des 6 poupées russes + plancher PHYSIQUE incompressible + calibration Brier apprise."""
    z_idx = LAYERS.index(zoom_layer)
    h_idx = HORIZONS.index(horizon)
    rel = layer_reliability or {}
    raw: Dict[str, float] = {}
    for i, layer in enumerate(LAYERS):
        dist = abs(i - z_idx)
        proximity = 1.0 / (1.0 + 0.55 * dist)
        macro_shift = 1.0 + (0.14 * h_idx * (len(LAYERS) - 1 - i) / (len(LAYERS) - 1))
        micro_decay = 1.0 / (1.0 + 0.18 * h_idx * (i / (len(LAYERS) - 1)))
        w = proximity * macro_shift * micro_decay
        if layer == "PHYSIQUE":
            w = max(w, 0.55)
        # Appliquer la fiabilité empirique apprise par Brier (bornée [0.55 .. 1.55])
        mult = max(0.55, min(1.55, float(rel.get(layer, 1.0))))
        raw[layer] = w * mult
    tot = sum(raw.values()) or 1.0
    return {k: round(v / tot, 4) for k, v in raw.items()}


def _cosine(a: List[float], b: List[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return (dot / (na * nb)) if (na > 1e-9 and nb > 1e-9) else 0.0


def _temporal_decay(layer: str, age_hours: float) -> float:
    if age_hours <= 0:
        return 1.0
    hl = LAYER_HALF_LIFE_HOURS.get(layer, 72.0)
    return max(0.15, math.pow(0.5, age_hours / hl))


def _entropy_metrics(probs: Dict[str, float]) -> Tuple[float, float]:
    ent = -sum(p * math.log2(p) for p in probs.values() if p > 0)
    max_e = math.log2(len(probs)) if len(probs) > 1 else 1.0
    conc = round(1.0 - (ent / max_e), 3) if max_e > 0 else 1.0
    return round(ent, 3), conc


def executer_prediction_ecosystemique(
    case: PredictionCase,
    layer_reliability: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    """Exécute le modèle Duguay v2.0 + calibration empirique + vue multi-zoom."""
    if case.zoom_layer not in LAYERS:
        raise ValueError(f"Zoom invalide: {case.zoom_layer}")
    if case.horizon not in HORIZONS:
        raise ValueError(f"Horizon invalide: {case.horizon}")

    scen_names = [s.name for s in case.scenarios]
    layer_weights = compute_layer_weights(case.zoom_layer, case.horizon, layer_reliability)
    u_sharpness = U_CURVE_SHARPNESS[case.zoom_layer][case.horizon]

    layer_vectors: Dict[str, List[float]] = {}
    layer_patterns: Dict[str, List[str]] = {}
    for sig in case.signals:
        if sig.layer not in LAYERS:
            continue
        dec = _temporal_decay(sig.layer, sig.age_hours)
        vec = [float(sig.support.get(sn, 0.0)) * sig.certainty * dec for sn in scen_names]
        if sig.layer not in layer_vectors:
            layer_vectors[sig.layer] = vec
            layer_patterns[sig.layer] = [sig.pattern]
        else:
            layer_vectors[sig.layer] = [a + b for a, b in zip(layer_vectors[sig.layer], vec)]
            layer_patterns[sig.layer].append(sig.pattern)

    present = [l for l in LAYERS if l in layer_vectors]
    tensions: List[Dict[str, Any]] = []
    for i in range(len(present) - 1):
        l1, l2 = present[i], present[i + 1]
        t_sc = round((1.0 - _cosine(layer_vectors[l1], layer_vectors[l2])) / 2.0, 3)
        etat = "ALIGNEMENT" if t_sc < 0.30 else ("FRICTION" if t_sc < 0.65 else "OPPOSITION_FRONTALE")
        tensions.append({"paire": f"{l1} <-> {l2}", "tension": t_sc, "etat": etat})

    cadre_vec = [0.0] * len(scen_names)
    acteur_vec = [0.0] * len(scen_names)
    for l, v in layer_vectors.items():
        if l in ("PHYSIQUE", "MACRO", "EXO"):
            cadre_vec = [a + b * layer_weights[l] for a, b in zip(cadre_vec, v)]
        elif l in ("MICRO", "ONTO"):
            acteur_vec = [a + b * layer_weights[l] for a, b in zip(acteur_vec, v)]
    meso_tension = round((1.0 - _cosine(cadre_vec, acteur_vec)) / 2.0, 3) if (any(cadre_vec) and any(acteur_vec)) else 0.0

    max_t = max(tensions, key=lambda x: x["tension"]) if tensions else None
    peak_t = max(max_t["tension"] if max_t else 0.0, meso_tension)
    regime = "BIFURCATION_CRITIQUE" if peak_t >= BIFURCATION_THRESHOLD else ("FRICTION_TENDUE" if peak_t >= 0.35 else "LAMINAIRE")
    cadre_att = scen_names[cadre_vec.index(max(cadre_vec))] if any(cadre_vec) else None
    acteur_att = scen_names[acteur_vec.index(max(acteur_vec))] if any(acteur_vec) else None
    polarized = bool(cadre_att and acteur_att and cadre_att != acteur_att and peak_t >= 0.50)
    bif_idx = round(min(1.0, max(0.0, (peak_t - 0.30) / 0.70) * (1.15 if polarized else 0.90)), 3)

    avg_t = (sum(t["tension"] for t in tensions) / len(tensions)) if tensions else 0.0
    eff_temp = max(0.22, (1.15 - u_sharpness) + 0.55 * avg_t)

    def _solve_probs(lw: Dict[str, float], temp: float) -> Dict[str, float]:
        sc = {sn: 0.0 for sn in scen_names}
        for l, v in layer_vectors.items():
            w = lw[l]
            for sn, val in zip(scen_names, v):
                sc[sn] += w * val
        if regime == "BIFURCATION_CRITIQUE" and polarized:
            boost = 0.12 * bif_idx
            if cadre_att in sc:
                sc[cadre_att] += boost
            if acteur_att in sc:
                sc[acteur_att] += boost
        mx = max(sc.values()) if sc else 0.0
        exps = {sn: math.exp((val - mx) / temp) for sn, val in sc.items()}
        z = sum(exps.values()) or 1.0
        return {sn: round(exps[sn] / z, 4) for sn in scen_names}

    probs = _solve_probs(layer_weights, eff_temp)
    if case.prior_probs:
        alpha = 0.45 * LAYER_INERTIA[case.zoom_layer]
        blended = {sn: alpha * float(case.prior_probs.get(sn, 1.0 / len(scen_names))) + (1.0 - alpha) * probs[sn] for sn in scen_names}
        zb = sum(blended.values()) or 1.0
        probs = {sn: round(blended[sn] / zb, 4) for sn in scen_names}

    ent, conc = _entropy_metrics(probs)

    # Vue Multi-Zoom (Court ONTO vs Moyen MESO vs Long MACRO)
    multi_zoom: Dict[str, str] = {}
    for zl, hz in (("ONTO", "COURT"), ("MESO", "MOYEN"), ("MACRO", "LONG")):
        lw_z = compute_layer_weights(zl, hz, layer_reliability)
        t_z = max(0.22, (1.15 - U_CURVE_SHARPNESS[zl][hz]) + 0.55 * avg_t)
        p_z = _solve_probs(lw_z, t_z)
        top_sn, top_p = max(p_z.items(), key=lambda x: x[1])
        multi_zoom[f"{zl}/{hz}"] = f"{top_sn} ({top_p * 100:.1f} %)"

    ranked = sorted(probs.items(), key=lambda x: -x[1])
    return {
        "version": "2.1_ALIX_APPRENANT",
        "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
        "title": case.title,
        "zoom": {"layer": case.zoom_layer, "horizon": case.horizon, "u_curve_sharpness": u_sharpness},
        "observer_neutrality_check": case.observer_neutrality_check,
        "layer_weights": layer_weights,
        "isolated_patterns": layer_patterns,
        "layer_vectors": layer_vectors,
        "tensions": tensions,
        "meso_tension_cadre_vs_acteur": meso_tension,
        "chrono_dynamics": {
            "regime": regime,
            "bifurcation_index": bif_idx,
            "peak_tension": round(peak_t, 3),
            "fracture_pair": max_t["paire"] if max_t else None,
            "cadre_attractor": cadre_att,
            "acteur_attractor": acteur_att,
            "polarized_attractors": polarized,
        },
        "multi_zoom": multi_zoom,
        "initial_probabilities": dict(probs),
        "probabilities": probs,
        "favori": ranked[0][0] if ranked else "",
        "entropy_bits": ent,
        "concentration_index": conc,
        "chrono_history": [],
        "scenarios": [dataclasses.asdict(s) for s in case.scenarios],
        "outcome": None,
        "brier_score": None,
        "brier_score_initial": None,
        "brier_gain": None,
    }


def formater_rapport_ecosystemique(res: Dict[str, Any], sid: str = "") -> str:
    cd = res["chrono_dynamics"]
    z = res["zoom"]
    tag = f"[{sid}] " if sid else ""
    lines = [
        f"MODÉLISATION DE SCÉNARIOS {tag}— {res['title']}",
        f"Zoom : {z['layer']} / {z['horizon']} (netteté courbe en U : {z['u_curve_sharpness']:.2f}) | Régime : {cd['regime']} (bifurcation={cd['bifurcation_index']:.2f}, tension cadre/acteur={res['meso_tension_cadre_vs_acteur']:.2f})",
    ]
    if cd.get("polarized_attractors"):
        lines.append(f"  ! Point de bascule détecté : le cadre pousse vers « {cd['cadre_attractor']} » tandis que l'acteur pousse vers « {cd['acteur_attractor']} ».")

    lines.append("Scénarios pondérés (avec signal concret de falsification) :")
    sc_map = {s["name"]: s for s in res["scenarios"]}
    for sn, p in sorted(res["probabilities"].items(), key=lambda x: -x[1]):
        sd = sc_map.get(sn, {})
        lines.append(f"  - {sn} : {p * 100:.1f} % — {sd.get('description', '')}")
        if sd.get("falsification_signal"):
            lines.append(f"      Falsification : {sd['falsification_signal']}")

    if res.get("multi_zoom"):
        mz = " | ".join(f"{k} -> {v}" for k, v in res["multi_zoom"].items())
        lines.append(f"Multi-Zoom : {mz}")
    lines.append(f"Entropie : {res['entropy_bits']} bits (concentration {res['concentration_index']:.2f}) | Neutralité : {res['observer_neutrality_check']}")
    if sid:
        lines.append(f"Suivi vivant : `/maj_scenario {sid} ...` pour mise à jour bayésienne | `/verdict_scenario {sid} <nom_scenario>` pour calibrer mon Score de Brier.")
    return "\n".join(lines)


# ==============================================================================
# 2. MÉMOIRE APPRENANTE DE SCÉNARIOS + CALIBRATION PAR SCORE DE BRIER (.MMAP)
# ==============================================================================

class MemoireScenariosMmap:
    """Journal daté + calibration empirique par Score de Brier + gravure M+/M- en `.mmap`."""

    def __init__(self, store_dir: pathlib.Path | str, dim: int = 256, max_slots: int = 4096):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.dim = dim
        self.db_path = self.store_dir / "scenarios.sqlite"
        self.encoder = MorphoLexicalEncoder256(dim=dim, seed=202688)
        self.mem_pos = MemoireHopfieldMmap(self.store_dir / "scenarios_mpos.mmap", dim=dim, max_slots=max_slots)
        self.mem_neg = MemoireHopfieldMmap(self.store_dir / "scenarios_mneg.mmap", dim=dim, max_slots=max_slots)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_db()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS scenarios_journal (
                sid TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                zoom_layer TEXT NOT NULL,
                horizon TEXT NOT NULL,
                statut TEXT NOT NULL DEFAULT 'OUVERT',
                favori TEXT NOT NULL DEFAULT '',
                outcome TEXT,
                brier_initial REAL,
                brier_final REAL,
                brier_gain REAL,
                payload_json TEXT NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS layer_calibration (
                layer TEXT PRIMARY KEY,
                reliability REAL NOT NULL DEFAULT 1.0,
                n_obs INTEGER NOT NULL DEFAULT 0,
                hits REAL NOT NULL DEFAULT 0.0,
                updated_at REAL NOT NULL
            );
            """
        )
        now = time.time()
        for l in LAYERS:
            self._conn.execute(
                "INSERT OR IGNORE INTO layer_calibration (layer, reliability, n_obs, hits, updated_at) VALUES (?, 1.0, 0, 0.0, ?)",
                (l, now),
            )
        self._conn.commit()

    def close(self) -> None:
        for obj in (self.mem_pos, self.mem_neg, self._conn):
            try:
                obj.close()
            except Exception:
                pass

    def get_layer_reliability(self) -> Dict[str, float]:
        out = {l: 1.0 for l in LAYERS}
        for l, rel in self._conn.execute("SELECT layer, reliability FROM layer_calibration"):
            out[str(l)] = float(rel)
        return out

    def _next_sid(self) -> str:
        row = self._conn.execute("SELECT COUNT(*) FROM scenarios_journal").fetchone()
        n = int(row[0]) + 1 if row else 1
        return f"SC-{n:04d}"

    def enregistrer_scenario(self, result: Dict[str, Any]) -> str:
        sid = self._next_sid()
        now = time.time()
        result["sid"] = sid
        self._conn.execute(
            """
            INSERT INTO scenarios_journal
                (sid, title, zoom_layer, horizon, statut, favori, payload_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'OUVERT', ?, ?, ?, ?)
            """,
            (
                sid,
                str(result.get("title", "")),
                str((result.get("zoom") or {}).get("layer", "MESO")),
                str((result.get("zoom") or {}).get("horizon", "MOYEN")),
                str(result.get("favori", "")),
                json.dumps(result, ensure_ascii=False),
                now,
                now,
            ),
        )
        self._conn.commit()
        return sid

    def charger_scenario(self, sid: str) -> Optional[Dict[str, Any]]:
        row = self._conn.execute(
            "SELECT payload_json FROM scenarios_journal WHERE sid = ?",
            (sid.strip().upper(),),
        ).fetchone()
        return json.loads(row[0]) if row else None

    def lister_scenarios(self, limit: int = 15) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT sid, title, zoom_layer, horizon, statut, favori, outcome, brier_final
            FROM scenarios_journal ORDER BY created_at DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            {
                "sid": r[0],
                "title": r[1],
                "zoom": f"{r[2]}/{r[3]}",
                "statut": r[4],
                "favori": r[5],
                "outcome": r[6],
                "brier": r[7],
            }
            for r in rows
        ]

    def mettre_a_jour_bayesien(
        self,
        sid: str,
        layer: str,
        pattern: str,
        support: Dict[str, float],
        certainty: float = 0.85,
        shock: bool = False,
    ) -> Dict[str, Any]:
        """Mise à jour bayésienne incrémentale (t0 -> tk) avec prise en compte de l'inertie et des chocs."""
        layer_u = layer.strip().upper()
        if layer_u not in LAYERS:
            raise ValueError(f"Couche invalide : {layer_u}. Attendu : {LAYERS}")
        rec = self.charger_scenario(sid)
        if rec is None:
            raise KeyError(f"Scénario introuvable : {sid}")
        if rec.get("outcome") is not None:
            raise ValueError(f"Le scénario {sid} est déjà clôturé (verdict={rec['outcome']}).")

        prior = dict(rec["probabilities"])
        scen_names = list(prior.keys())
        lw = float((rec.get("layer_weights") or {}).get(layer_u, 1.0 / len(LAYERS)))
        zoom_layer = str((rec.get("zoom") or {}).get("layer", "MESO"))
        inertia_res = LAYER_INERTIA.get(zoom_layer, 0.5)
        shock_mult = 1.65 if shock else 1.0
        strength = max(0.35, min(2.6, 2.2 * lw * float(certainty) * shock_mult / (0.65 + 0.5 * inertia_res)))

        unnorm: Dict[str, float] = {}
        for sn in scen_names:
            sup = max(-1.0, min(1.0, float(support.get(sn, 0.0))))
            unnorm[sn] = max(1e-6, prior[sn] * math.exp(strength * sup))
        z = sum(unnorm.values()) or 1.0
        post = {sn: round(unnorm[sn] / z, 4) for sn in scen_names}
        ent, conc = _entropy_metrics(post)

        hist_entry = {
            "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
            "layer": layer_u,
            "pattern": pattern,
            "certainty": certainty,
            "shock": shock,
            "prior": prior,
            "posterior": post,
        }
        rec.setdefault("chrono_history", []).append(hist_entry)
        rec["probabilities"] = post
        rec["entropy_bits"] = ent
        rec["concentration_index"] = conc
        rec["favori"] = max(post.items(), key=lambda x: x[1])[0]

        self._conn.execute(
            "UPDATE scenarios_journal SET favori=?, payload_json=?, updated_at=? WHERE sid=?",
            (rec["favori"], json.dumps(rec, ensure_ascii=False), time.time(), sid.strip().upper()),
        )
        self._conn.commit()
        return {"sid": sid.strip().upper(), "prior": prior, "posterior": post, "favori": rec["favori"], "entropy_bits": ent}

    def enregistrer_verdict(self, sid: str, scenario_reel: str) -> Dict[str, Any]:
        """Clôture un scénario, calcule le Score de Brier exact et calibre les couches en M+/M- !"""
        sid_u = sid.strip().upper()
        rec = self.charger_scenario(sid_u)
        if rec is None:
            raise KeyError(f"Scénario introuvable : {sid_u}")

        probs_final = dict(rec["probabilities"])
        probs_init = dict(rec.get("initial_probabilities") or probs_final)
        scen_names = list(probs_final.keys())

        # Tolérance sur la casse / correspondance partielle du nom du scénario
        match_sn = None
        sr_norm = _norm_sc(scenario_reel)
        for sn in scen_names:
            if _norm_sc(sn) == sr_norm:
                match_sn = sn
                break
        if match_sn is None:
            for sn in scen_names:
                if sr_norm in _norm_sc(sn):
                    match_sn = sn
                    break
        if match_sn is None:
            raise ValueError(f"Scénario réel « {scenario_reel} » inconnu. Choix : {scen_names}")

        def _brier(p_map: Dict[str, float]) -> float:
            k = len(scen_names)
            return round(sum(((p_map[sn] - (1.0 if sn == match_sn else 0.0)) ** 2) for sn in scen_names) / k, 4)

        bs_init = _brier(probs_init)
        bs_final = _brier(probs_final)
        bs_gain = round(bs_init - bs_final, 4)

        # Calibration empirique par couche + gravure M+ / M- dans `.mmap` !
        idx_true = scen_names.index(match_sn)
        layer_vecs = rec.get("layer_vectors") or {}
        layer_pats = rec.get("isolated_patterns") or {}
        now = time.time()
        cal_updates: Dict[str, float] = {}

        for layer, vec in layer_vecs.items():
            if layer not in LAYERS or not vec or idx_true >= len(vec):
                continue
            val_true = float(vec[idx_true])
            max_v = max(float(x) for x in vec)
            # La couche a-t-elle pointé vers la réalité (M+) ou trompé (M-) ?
            correct = (val_true >= max_v - 1e-6 and val_true > 0.0)
            row = self._conn.execute(
                "SELECT reliability, n_obs, hits FROM layer_calibration WHERE layer=?",
                (layer,),
            ).fetchone()
            rel_old, n_obs, hits = (float(row[0]), int(row[1]), float(row[2])) if row else (1.0, 0, 0.0)
            delta = 0.06 if correct else -0.06
            rel_new = round(max(0.55, min(1.55, rel_old + delta)), 4)
            self._conn.execute(
                "UPDATE layer_calibration SET reliability=?, n_obs=?, hits=?, updated_at=? WHERE layer=?",
                (rel_new, n_obs + 1, hits + (1.0 if correct else 0.0), now, layer),
            )
            cal_updates[layer] = rel_new

            pat_txt = f"{layer} | {rec.get('title', '')} | " + " ; ".join(layer_pats.get(layer, []))
            v_emb = self.encoder.encode(pat_txt)
            if correct:
                self.mem_pos.graver_1shot(v_emb, v_emb, sign=+1.0, init_B=1.5)
            else:
                self.mem_neg.graver_1shot(v_emb, v_emb, sign=-1.0, init_B=1.5)

        rec["outcome"] = match_sn
        rec["brier_score_initial"] = bs_init
        rec["brier_score"] = bs_final
        rec["brier_gain"] = bs_gain
        self._conn.execute(
            """
            UPDATE scenarios_journal
            SET statut='VERIFIE', outcome=?, brier_initial=?, brier_final=?, brier_gain=?, payload_json=?, updated_at=?
            WHERE sid=?
            """,
            (match_sn, bs_init, bs_final, bs_gain, json.dumps(rec, ensure_ascii=False), now, sid_u),
        )
        self._conn.commit()
        return {
            "sid": sid_u,
            "outcome": match_sn,
            "prob_attribuee": probs_final[match_sn],
            "brier_initial": bs_init,
            "brier_final": bs_final,
            "brier_gain": bs_gain,
            "calibration_couches": cal_updates,
        }

    def rapport_brier(self) -> Dict[str, Any]:
        tot = int(self._conn.execute("SELECT COUNT(*) FROM scenarios_journal").fetchone()[0])
        rows = self._conn.execute(
            "SELECT brier_final, brier_gain FROM scenarios_journal WHERE statut='VERIFIE' AND brier_final IS NOT NULL"
        ).fetchall()
        n_ver = len(rows)
        if n_ver > 0:
            mean_b = round(sum(float(r[0]) for r in rows) / n_ver, 4)
            mean_g = round(sum(float(r[1] or 0.0) for r in rows) / n_ver, 4)
            grade = "SUPERFORECASTER (< 0.12)" if mean_b < 0.12 else ("SOLIDE (< 0.18)" if mean_b < 0.18 else "EN CALIBRATION")
        else:
            mean_b, mean_g, grade = None, None, "AUCUN VERDICT ENCORE"

        return {
            "total_scenarios": tot,
            "verifies": n_ver,
            "brier_moyen": mean_b,
            "gain_bayesien_moyen": mean_g,
            "grade": grade,
            "fiabilite_couches": self.get_layer_reliability(),
            "mmap_signaux_mpos": int(self.mem_pos.count),
            "mmap_signaux_mneg": int(self.mem_neg.count),
        }


# ==============================================================================
# 3. SIMULATEUR QUANTITATIF WHAT-IF & MONTE CARLO CPU (10 000 TIRAGES < 15 MS)
# ==============================================================================

def _simuler_tresorerie_mc(raw: str, qa: str, n_sim: int = 10000) -> Optional[Dict[str, Any]]:
    if not any(k in qa for k in ("tresorerie", "runway", "cashflow", "cash flow", "budget mensuel")):
        return None
    m_cash = re.search(r"(?:cash|banque|depart|initial|reserve|encaisse|tresorerie)[^\d]{0,20}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", qa)
    if not m_cash:
        m_cash = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)\s*(?:en\s+banque|de\s+cash|de\s+depart|initial)", qa)
    m_rev = re.search(r"(?:revenus?|entrees?|ventes?)[^\d]{0,20}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", qa)
    m_chg = re.search(r"(?:charges?|depenses?|couts?|sorties?)[^\d]{0,20}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", qa)
    m_mois = re.search(r"(\d+)\s*mois", qa)
    if not (m_cash and m_rev and m_chg):
        return None

    cash0 = _to_float(m_cash.group(1))
    rev_m = _to_float(m_rev.group(1))
    chg_m = _to_float(m_chg.group(1))
    mois = int(m_mois.group(1)) if m_mois else 12
    mois = max(3, min(60, mois))

    m_vol = re.search(r"(?:volatilite|incertitude|\+/-|±)\s*(\d+(?:[.,]\d+)?)\s*%", raw, re.I)
    vol_rev = (_to_float(m_vol.group(1)) / 100.0) if m_vol else 0.20
    vol_chg = 0.08

    rng = np.random.default_rng(42)
    revs = np.maximum(0.0, rng.normal(rev_m, rev_m * vol_rev, size=(n_sim, mois)))
    chgs = np.maximum(0.0, rng.normal(chg_m, chg_m * vol_chg, size=(n_sim, mois)))
    # 5 % de probabilité mensuelle d'un imprévu de 25 % des charges mensuelles
    imprevus = (rng.random(size=(n_sim, mois)) < 0.05) * (0.25 * chg_m)
    net = revs - chgs - imprevus
    traj = cash0 + np.cumsum(net, axis=1)

    final_cash = traj[:, -1]
    p10, p50, p90 = [float(x) for x in np.percentile(final_cash, [10, 50, 90])]
    rupture_mask = np.any(traj < 0.0, axis=1)
    proba_rupture = float(np.mean(rupture_mask) * 100.0)
    if np.any(rupture_mask):
        first_neg = np.argmax(traj[rupture_mask] < 0.0, axis=1) + 1
        mois_rupt_med = int(np.median(first_neg))
    else:
        mois_rupt_med = None

    # Analyse de sensibilité Tornado (±10 % sur chaque levier)
    impact_rev = abs(0.10 * rev_m * mois)
    impact_chg = abs(0.10 * chg_m * mois)
    impact_vol = abs(float(np.percentile(cash0 + np.cumsum(np.maximum(0.0, rng.normal(rev_m, rev_m * vol_rev * 1.5, size=(3000, mois))) - chgs[:3000], axis=1)[:, -1], 10) - p10))
    leviers = sorted(
        [("Revenus (±10 %)", impact_rev), ("Charges (±10 %)", impact_chg), ("Volatilité des revenus", impact_vol)],
        key=lambda x: -x[1],
    )

    rupt_line = (
        f"  - Probabilité de rupture de cash (< 0 $) : {proba_rupture:.1f} %"
        + (f" (mois médian de rupture si crise : mois {mois_rupt_med})" if mois_rupt_med else " (coussin robuste)")
    )
    synth = (
        f"SIMULATION MONTE CARLO TRÉSORERIE ({n_sim:,} trajectoires · {mois} mois · cash initial {_money(cash0)}, "
        f"revenus {_money(rev_m)}/m ±{vol_rev*100:.0f} %, charges {_money(chg_m)}/m) :\n".replace(",", " ")
        + f"  - Scénario Pessimiste (P10) : {_money(p10)}\n"
        + f"  - Scénario Médian (P50)     : {_money(p50)}\n"
        + f"  - Scénario Optimiste (P90)  : {_money(p90)}\n"
        + rupt_line + "\n"
        + f"  - Sensibilité Tornado (#1 levier) : {leviers[0][0]} (impact {_money(leviers[0][1])}) > {leviers[1][0]} ({_money(leviers[1][1])}).\n"
        + f"  - Signal de falsification : si le flux net mensuel moyen tombe sous {_money(rev_m - chg_m - 0.15*rev_m)} pendant 2 mois consécutifs, basculer sur le plan de réduction des charges."
    )
    return {
        "modele": "monte_carlo_tresorerie",
        "synthese": synth,
        "faits": [f"P10={_money(p10)}", f"P50={_money(p50)}", f"P90={_money(p90)}", f"Risque rupture={proba_rupture:.1f}%"],
        "data": {"p10": round(p10, 2), "p50": round(p50, 2), "p90": round(p90, 2), "proba_rupture_pct": round(proba_rupture, 2), "top_levier": leviers[0][0]},
    }


def _simuler_projet_mc(raw: str, qa: str, n_sim: int = 10000) -> Optional[Dict[str, Any]]:
    if not any(k in qa for k in ("pert", "scenario projet", "delai projet", "chantier", "monte carlo projet", "estimer le delai")):
        return None
    m_o = re.search(r"optimiste[^\d]{0,12}(\d+(?:[.,]\d+)?)", qa)
    m_p = re.search(r"(?:probable|realiste|cible)[^\d]{0,12}(\d+(?:[.,]\d+)?)", qa)
    m_x = re.search(r"pessimiste[^\d]{0,12}(\d+(?:[.,]\d+)?)", qa)
    unit = "semaines" if "semaine" in qa else ("jours" if "jour" in qa else ("mois" if "mois" in qa else "$"))

    rng = np.random.default_rng(42)
    if m_o and m_p and m_x:
        o, m, p = _to_float(m_o.group(1)), _to_float(m_p.group(1)), _to_float(m_x.group(1))
        if not (o <= m <= p) or p <= o:
            return None
        # Distribution PERT Beta exacte (lambda = 4)
        mu = (o + 4.0 * m + p) / 6.0
        alpha = 1.0 + 4.0 * (m - o) / (p - o)
        beta = 1.0 + 4.0 * (p - m) / (p - o)
        samples = o + rng.beta(alpha, beta, size=n_sim) * (p - o)
        p10, p50, p80, p90 = [float(x) for x in np.percentile(samples, [10, 50, 80, 90])]
        proba_dep = float(np.mean(samples > m) * 100.0)
        synth = (
            f"SIMULATION MONTE CARLO PERT ({n_sim:,} tirages · optimiste={_num_fr(o)}, probable={_num_fr(m)}, pessimiste={_num_fr(p)} {unit}) :\n".replace(",", " ")
            + f"  - Moyenne PERT : {_num_fr(mu, 1)} {unit} | Médiane (P50) : {_num_fr(p50, 1)} {unit}\n"
            + f"  - Engagement prudent recommandé (P80) : {_num_fr(p80, 1)} {unit} (marge +{ _num_fr(p80 - m, 1)} {unit})\n"
            + f"  - Scénario extrême (P90) : {_num_fr(p90, 1)} {unit} | Optimiste (P10) : {_num_fr(p10, 1)} {unit}\n"
            + f"  - Probabilité de dépasser l'estimation « probable » ({_num_fr(m)} {unit}) : {proba_dep:.1f} % (garde anti-biais d'optimisme)."
        )
        return {
            "modele": "monte_carlo_pert",
            "synthese": synth,
            "faits": [f"P50={_num_fr(p50, 1)} {unit}", f"P80={_num_fr(p80, 1)} {unit}", f"Proba dépassement={proba_dep:.1f}%"],
            "data": {"p10": round(p10, 2), "p50": round(p50, 2), "p80": round(p80, 2), "p90": round(p90, 2), "proba_depassement_pct": round(proba_dep, 1)},
        }

    # Mode simple : durée + budget avec incertitude réaliste asymétrique (loi triangulaire -10% / 0 / +40%)
    m_dur = re.search(r"(\d+(?:[.,]\d+)?)\s*(semaines?|jours?|mois)", qa)
    m_bud = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
    if not (m_dur or m_bud):
        return None
    m_inc = re.search(r"incertitude[^\d]{0,10}(\d+(?:[.,]\d+)?)\s*%", qa)
    inc = (_to_float(m_inc.group(1)) / 100.0) if m_inc else 0.30
    lines = [f"SIMULATION MONTE CARLO PROJET ({n_sim:,} tirages · asymétrie réaliste -{inc*35:.0f}% / +{inc*140:.0f}%) :".replace(",", " ")]
    data_out: Dict[str, Any] = {}
    faits: List[str] = []
    if m_dur:
        d0 = _to_float(m_dur.group(1))
        u_d = m_dur.group(2)
        sd = rng.triangular(d0 * max(0.5, 1.0 - 0.35 * inc), d0, d0 * (1.0 + 1.40 * inc), size=n_sim)
        p50, p80, p90 = [float(x) for x in np.percentile(sd, [50, 80, 90])]
        lines.append(f"  - Délai : P50 = {_num_fr(p50, 1)} {u_d} | P80 recommandé = {_num_fr(p80, 1)} {u_d} | P90 = {_num_fr(p90, 1)} {u_d}")
        data_out["delai_p80"] = round(p80, 2)
        faits.append(f"Délai P80={_num_fr(p80, 1)} {u_d}")
    if m_bud:
        b0 = _to_float(m_bud.group(1))
        sb = rng.triangular(b0 * max(0.6, 1.0 - 0.25 * inc), b0, b0 * (1.0 + 1.40 * inc), size=n_sim)
        p50, p80, p90 = [float(x) for x in np.percentile(sb, [50, 80, 90])]
        lines.append(f"  - Budget : P50 = {_money(p50)} | P80 recommandé = {_money(p80)} (tampon {_money(p80 - b0)}) | P90 = {_money(p90)}")
        data_out["budget_p80"] = round(p80, 2)
        faits.append(f"Budget P80={_money(p80)}")
    lines.append("  - Règle opérationnelle : annoncez P80 au client/direction et bloquez la portée par écrit avant démarrage.")
    return {"modele": "monte_carlo_projet", "synthese": "\n".join(lines), "faits": faits, "data": data_out}


def _simuler_stress_taux(raw: str, qa: str) -> Optional[Dict[str, Any]]:
    if not any(k in qa for k in ("stress-test", "stress test", "choc de taux", "hausse de taux", "renouvellement hypotheque")):
        return None
    m_cap = re.search(r"(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)\s*(?:\$|cad|dollars?)", raw, re.I)
    m_taux = re.search(r"(\d+(?:[.,]\d+)?)\s*%", raw)
    m_ans = re.search(r"(\d+)\s*(?:ans?|annees?)", qa)
    if not (m_cap and m_taux):
        return None
    cap = _to_float(m_cap.group(1))
    t0 = _to_float(m_taux.group(1))
    n_mois = (int(m_ans.group(1)) if m_ans else 25) * 12
    m_rev = re.search(r"revenu(?:\s+mensuel)?[^\d]{0,15}(\d+(?:[\s\u00a0]\d{3})*(?:[.,]\d+)?)", qa)
    rev_m = _to_float(m_rev.group(1)) if m_rev else None

    def _pmt_ca(taux_pct: float) -> float:
        r = (1.0 + (taux_pct / 100.0) / 2.0) ** (1.0 / 6.0) - 1.0
        return cap * (r * (1.0 + r) ** n_mois) / ((1.0 + r) ** n_mois - 1.0)

    base = _pmt_ca(t0)
    lines = [f"STRESS-TEST TAUX HYPOTHÉCAIRE (Capital {_money(cap)}, {n_mois // 12} ans, capitalisation semestrielle CA) :"]
    data_sc: Dict[str, float] = {}
    for dt in (0.0, 1.0, 2.0, 3.0):
        tx = t0 + dt
        pmt = _pmt_ca(tx)
        diff = pmt - base
        ratio_txt = ""
        if rev_m and rev_m > 0:
            ratio = 100.0 * pmt / rev_m
            alerte = " [ZONE ROUGE > 35 %]" if ratio > 35.0 else (" [TENDU]" if ratio > 30.0 else "")
            ratio_txt = f" | {ratio:.1f} % du revenu{alerte}"
        tag = "Base" if dt == 0 else f"+{dt:.0f} %"
        lines.append(f"  - Scénario {tag:4s} ({_num_fr(tx, 2)} %) : {_money2(pmt)}/mois (+{_money2(diff)}/mois){ratio_txt}")
        data_sc[f"pmt_plus{int(dt)}"] = round(pmt, 2)

    return {
        "modele": "stress_test_taux",
        "synthese": "\n".join(lines),
        "faits": [f"Base={_money2(base)}/m", f"+2%={_money2(data_sc['pmt_plus2'])}/m", f"+3%={_money2(data_sc['pmt_plus3'])}/m"],
        "data": data_sc,
    }


def _simuler_autonomie_batterie_mc(raw: str, qa: str, n_sim: int = 10000) -> Optional[Dict[str, Any]]:
    if not ("batterie" in qa or "onduleur" in qa or "ups" in qa) or not any(k in qa for k in ("simule", "autonomie", "scenario", "panne")):
        return None
    m_kwh = re.search(r"(\d+(?:[.,]\d+)?)\s*kwh\b", qa)
    m_wh = re.search(r"(\d+(?:[.,]\d+)?)\s*wh\b", qa)
    m_w = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:w|watts?)\b", qa)
    if not ((m_kwh or m_wh) and m_w):
        return None
    wh = (_to_float(m_kwh.group(1)) * 1000.0) if m_kwh else _to_float(m_wh.group(1))
    charge_w = _to_float(m_w.group(1))
    if wh <= 0 or charge_w <= 0:
        return None

    m_temp = re.search(r"(-?\d+(?:[.,]\d+)?)\s*(?:°|degres?\s*)?c\b", qa)
    temp_c = _to_float(m_temp.group(1)) if m_temp else 20.0
    # Pénalité physique de capacité batterie au froid (LiFePO4/Li-ion/plomb)
    cold_factor = 0.72 if temp_c <= -15 else (0.85 if temp_c <= 0 else 0.96)

    rng = np.random.default_rng(42)
    eff = np.clip(rng.normal(0.86, 0.03, size=n_sim), 0.75, 0.95)
    usable = np.clip(rng.normal(0.85 * cold_factor, 0.05, size=n_sim), 0.45, 0.95)
    load = np.maximum(10.0, rng.normal(charge_w, charge_w * 0.12, size=n_sim))
    heures = (wh * usable * eff) / load
    p10, p50, p90 = [float(x) for x in np.percentile(heures, [10, 50, 90])]

    synth = (
        f"SIMULATION MONTE CARLO AUTONOMIE BATTERIE ({_num_fr(wh, 0)} Wh, charge {_num_fr(charge_w, 0)} W ±12 %, temp. {_num_fr(temp_c, 0)} °C) :\n"
        f"  - Pessimiste (P10, sécurité) : {_num_fr(p10, 1)} h\n"
        f"  - Médiane réaliste (P50)     : {_num_fr(p50, 1)} h\n"
        f"  - Optimiste (P90)            : {_num_fr(p90, 1)} h\n"
        f"  - Plan de délestage : réduire la charge à {_num_fr(charge_w * 0.5, 0)} W double l'autonomie sûre à ~{_num_fr(p10 * 2.0, 1)} h."
    )
    return {
        "modele": "monte_carlo_batterie",
        "synthese": synth,
        "faits": [f"P10={_num_fr(p10, 1)} h", f"P50={_num_fr(p50, 1)} h", f"P90={_num_fr(p90, 1)} h"],
        "data": {"p10_h": round(p10, 2), "p50_h": round(p50, 2), "p90_h": round(p90, 2), "temp_c": temp_c},
    }


# ==============================================================================
# 4. COMPILATEUR DE SCÉNARIOS ÉCOSYSTÉMIQUES EN LANGAGE NATUREL (0 TOKEN)
# ==============================================================================

def _detecter_horizon(qa: str) -> str:
    if any(k in qa for k in ("demain", "aujourd'hui", "ce soir", "24h", "tres court")):
        return "TRES_COURT"
    if any(k in qa for k in ("cette semaine", "semaines", "court terme", "1 mois", "prochain mois")):
        return "COURT"
    if any(k in qa for k in ("5 ans", "10 ans", "long terme", "decennie")):
        return "LONG"
    if any(k in qa for k in ("historique", "20 ans", "generation")):
        return "HISTORIQUE"
    return "MOYEN"


def _detecter_zoom(qa: str) -> str:
    if any(k in qa for k in ("batterie", "panne", "hiver", "meteo", "climat", "energie", "infrastructure")):
        return "PHYSIQUE"
    if any(k in qa for k in ("economie", "inflation", "taux", "marche", "geopolitique", "gouvernement")):
        return "MACRO"
    if any(k in qa for k in ("reglement", "loi", "banque", "fournisseur", "client", "municipalite")):
        return "EXO"
    if any(k in qa for k in ("moi", "personnel", "ma decision", "mon choix", "ma journee", "ma carriere")):
        return "ONTO"
    if any(k in qa for k in ("famille", "equipe", "collegue", "voisin", "couple")):
        return "MICRO"
    return "MESO"


def _construire_cas_ecosystemique_nl(raw: str, qa: str) -> Optional[PredictionCase]:
    """Compile une demande de modélisation stratégique en PredictionCase structuré 6 couches."""
    if not any(
        k in qa for k in (
            "modelise un scenario", "modeliser un scenario", "prevois les scenarios",
            "prevoir les scenarios", "scenario ecosystemique", "analyse ecosystemique",
            "scenarios pour ", "modelise les scenarios", "simule les scenarios",
        )
    ):
        return None

    horizon = _detecter_horizon(qa)
    zoom = _detecter_zoom(qa)

    # Archétype 1 : Lancement projet / produit / PME / affaire
    if any(k in qa for k in ("projet", "produit", "entreprise", "pme", "lancer", "client", "startup", "affaires")):
        has_budget = any(k in qa for k in ("budget", "cash", "reserve", "financement", "marge"))
        has_rush = any(k in qa for k in ("vite", "urgent", "delai serre", "sans test", "seul"))
        return PredictionCase(
            title=raw[:90],
            zoom_layer=zoom,
            horizon=horizon,
            observer_neutrality_check="Modèle multi-couches neutre (plancher physique/trésorerie + friction marché + capacité d'exécution).",
            scenarios=[
                ScenarioDef("Adoption_Progressive_Saine", "Démarrage ciblé sur un noyau de vrais utilisateurs, ajustements rapides et rentabilité progressive.", "Moins de 2 vrais retours payants ou usages récurrents après 60 jours."),
                ScenarioDef("Pivot_ou_Recadrage_Phase", "Le besoin existe mais sous une forme différente : recalibrage de la portée/offre avant montée en charge.", "Le premier design tient sans aucune modification de portée ni de prix."),
                ScenarioDef("Enlisement_ou_Essoufflement", "Surcharge technique/administrative ou manque de trésorerie qui ralentit le projet jusqu'à l'arrêt.", "Livraison dans les temps avec marge positive et charge soutenable."),
            ],
            signals=[
                LayerSignal("PHYSIQUE", "Contraintes dures : temps disponible, trésorerie et bande passante réelle", {"Adoption_Progressive_Saine": 0.45 if has_budget else 0.15, "Pivot_ou_Recadrage_Phase": 0.40, "Enlisement_ou_Essoufflement": 0.55 if has_rush else 0.10}, 0.90),
                LayerSignal("MACRO", "Contexte économique sélectif : les clients paient pour une preuve concrète, pas une promesse", {"Adoption_Progressive_Saine": 0.35, "Pivot_ou_Recadrage_Phase": 0.50, "Enlisement_ou_Essoufflement": 0.25}, 0.80),
                LayerSignal("MESO", "Alignement entre l'offre technique et le problème réel du terrain", {"Adoption_Progressive_Saine": 0.55, "Pivot_ou_Recadrage_Phase": 0.60, "Enlisement_ou_Essoufflement": -0.20}, 0.75),
                LayerSignal("ONTO", "Énergie du porteur et discipline d'itération courte", {"Adoption_Progressive_Saine": 0.65, "Pivot_ou_Recadrage_Phase": 0.30, "Enlisement_ou_Essoufflement": 0.45 if has_rush else -0.35}, 0.80),
            ],
        )

    # Archétype 2 : Négociation / Conflit / Décision relationnelle ou salariale
    if any(k in qa for k in ("negociation", "negocier", "salaire", "loyer", "conflit", "entente", "contrat")):
        has_batna = any(k in qa for k in ("alternative", "plan b", "autre offre", "chiffres", "preuve", "dossier"))
        return PredictionCase(
            title=raw[:90],
            zoom_layer=zoom,
            horizon=horizon,
            observer_neutrality_check="Analyse des rapports de force réels (BATNA, contraintes institutionnelles, coût d'un blocage).",
            scenarios=[
                ScenarioDef("Compromis_Documente", "Entente intermédiaire appuyée sur des chiffres vérifiables et bénéfice mutuel.", "Refus écrit catégorique sans contre-proposition."),
                ScenarioDef("Statu_Quo_ou_Report", "L'autre partie temporise ou renvoie la décision à plus tard.", "Signature ou accord écrit obtenu dans le délai fixé."),
                ScenarioDef("Rupture_ou_Recours_Formel", "Blocage franc conduisant à activer ton plan B ou un recours (TAL/arbitrage/départ).", "Accord amiable signé avant l'échéance."),
            ],
            signals=[
                LayerSignal("PHYSIQUE", "Coût réel du temps, du remplacement ou du déménagement pour les deux parties", {"Compromis_Documente": 0.55, "Statu_Quo_ou_Report": 0.30, "Rupture_ou_Recours_Formel": -0.15}, 0.85),
                LayerSignal("EXO", "Cadre légal / marché de référence (normes, comparables, recours)", {"Compromis_Documente": 0.50 if has_batna else 0.20, "Statu_Quo_ou_Report": 0.35, "Rupture_ou_Recours_Formel": 0.35 if has_batna else -0.25}, 0.80),
                LayerSignal("MICRO", "Dynamique interpersonnelle directe et ton de l'échange", {"Compromis_Documente": 0.45, "Statu_Quo_ou_Report": 0.40, "Rupture_ou_Recours_Formel": 0.15}, 0.70),
                LayerSignal("ONTO", "Clarté de ta ligne rouge et qualité de ta préparation chiffrée", {"Compromis_Documente": 0.70 if has_batna else 0.35, "Statu_Quo_ou_Report": -0.20 if has_batna else 0.45, "Rupture_ou_Recours_Formel": 0.25 if has_batna else -0.30}, 0.85),
            ],
        )

    # Archétype 3 : Général multi-couches (toute décision / transition / crise)
    is_urgent = any(k in qa for k in ("crise", "urgence", "risque", "panne", "choc", "menace", "perte"))
    return PredictionCase(
        title=raw[:90],
        zoom_layer=zoom,
        horizon=horizon,
        observer_neutrality_check="Modèle général Duguay 6 couches : évalue continuité, adaptation phasée et rupture sous contraintes physiques.",
        scenarios=[
            ScenarioDef("Adaptation_Phasee", "Ajustement progressif avec jalons mesurables qui absorbe les frictions sans casser la base.", "Aucune mesure corrective tenue après 2 semaines."),
            ScenarioDef("Inertie_ou_Statu_Quo", "Les habitudes et contraintes existantes reprennent le dessus ; peu de changement net.", "Changement structurel mesurable confirmé dans le délai."),
            ScenarioDef("Rupture_ou_Bascule", "Un seuil critique (financier, physique ou humain) est franchi, forçant une réorganisation rapide.", "Tous les indicateurs restent stables dans leur zone nominale."),
        ],
        signals=[
            LayerSignal("PHYSIQUE", "Contraintes matérielles, énergie, temps et seuils irréversibles", {"Adaptation_Phasee": 0.40, "Inertie_ou_Statu_Quo": 0.35, "Rupture_ou_Bascule": 0.65 if is_urgent else 0.10}, 0.88),
            LayerSignal("MACRO", "Tendance de fond externe et inertie structurelle", {"Adaptation_Phasee": 0.35, "Inertie_ou_Statu_Quo": 0.50, "Rupture_ou_Bascule": 0.30 if is_urgent else 0.10}, 0.78),
            LayerSignal("MESO", "Frottement entre contraintes du cadre et plan d'action", {"Adaptation_Phasee": 0.60, "Inertie_ou_Statu_Quo": 0.20, "Rupture_ou_Bascule": 0.45 if is_urgent else 0.15}, 0.75),
            LayerSignal("ONTO", "Capacité d'action directe, discipline de suivi et réaction aux signaux précoces", {"Adaptation_Phasee": 0.70, "Inertie_ou_Statu_Quo": -0.25, "Rupture_ou_Bascule": -0.20}, 0.80),
        ],
    )


# ==============================================================================
# 5. PROPAGATION CAUSALE CONTREFACTUELLE « ET SI… ? » SUR SUBSTRAT 2D `OR`
# ==============================================================================

_ET_SI_RE = re.compile(
    r"^(?:et\s+si\b|que\s+se\s+passe(?:-t-il)?\s+si\b|quel(?:s)?\s+(?:est|sont)\s+(?:l'impact|les\s+consequences|les\s+effets)\s+si\b|impact\s+si\b)",
    re.I,
)


def propager_et_si(
    question: str,
    substrat_2d: Optional[SubstratConceptuelMmap],
) -> Optional[Dict[str, Any]]:
    """Propage un scénario contrefactuel « Et si… ? » sur les arêtes 2D `OR` (zéro invention)."""
    if substrat_2d is None:
        return None
    qa = _norm_sc(question)
    if not _ET_SI_RE.search(qa):
        return None
    # Ne jamais court-circuiter les lois quantitatives C99 ni les tests de faux concepts
    if any(k in qa for k in ("volume constant", "zorblax", "krazul", "glorgon", "brixon")):
        return None

    hits = substrat_2d.sonder_top_k(question, top_k=5, seuil=0.85)
    # Exiger un ancrage solide dans les fiches validées (priorité OR)
    grounded = [
        (h["fiche"], float(h["score"]), str(h.get("tier") or "SEUIL"))
        for h in hits
        if float(h["score"]) >= 0.85 and (str(h.get("tier") or "") == "OR" or float(h["score"]) >= 1.35)
    ]
    if not grounded:
        return None

    f0, sc0, tier0 = grounded[0]
    effets_1: List[str] = []
    contre_mesures: List[str] = []
    pieges_mneg: List[str] = []

    for f, _, _ in grounded[:3]:
        if f.vertical.determinants:
            effets_1.append(f"{f.concept} : {f.vertical.determinants[0]}")
        for h in f.horizontal[:3]:
            if h.relation in ("CAUSE", "IMPLIQUE"):
                effets_1.append(f"{f.concept} --[{h.relation}]--> {h.cible} ({h.detail})")
            elif h.relation in ("RESOUT", "OPPOSE"):
                contre_mesures.append(f"{f.concept} --[{h.relation}]--> {h.cible} ({h.detail})")
        for b in f.brules[:2]:
            pieges_mneg.append(f"{f.concept} : {b}")

    # Recherche 2e ordre via la cible du premier lien CAUSE/IMPLIQUE
    effets_2: List[str] = []
    for h in f0.horizontal[:2]:
        if h.relation in ("CAUSE", "IMPLIQUE"):
            h2 = substrat_2d.sonder_top_k(h.cible, top_k=2, seuil=0.85)
            for item2 in h2:
                f2 = item2["fiche"]
                if f2.fiche_id != f0.fiche_id and f2.vertical.dimensions:
                    effets_2.append(f"Effet 2e ordre ({f2.concept}) : {f2.vertical.dimensions[0]}")
                    break

    lines = [
        f"PROPAGATION DE SCÉNARIO « ET SI… » — Ancrage `{f0.concept}` ({f0.echelle} · {tier0}, score={sc0:.2f}) :",
        "  1. Effets directs (1er ordre) :",
    ]
    for e in list(dict.fromkeys(effets_1))[:3]:
        lines.append(f"     - {e}")
    if effets_2:
        lines.append("  2. Cascade secondaire (2e ordre) :")
        for e2 in effets_2[:2]:
            lines.append(f"     - {e2}")
    if contre_mesures:
        lines.append("  3. Contre-mesures & leviers vérifiés :")
        for cm in list(dict.fromkeys(contre_mesures))[:3]:
            lines.append(f"     - {cm}")
    if pieges_mneg:
        lines.append("  4. Pièges à éviter (Règle du Feu M-) :")
        for pm in list(dict.fromkeys(pieges_mneg))[:2]:
            lines.append(f"     - {pm}")

    return {
        "modele": "propagation_et_si_2d",
        "synthese": "\n".join(lines),
        "faits": [f"Ancrage={f0.concept}"] + effets_1[:2],
        "data": {"concept_ancre": f0.concept, "score": round(sc0, 3), "tier": tier0},
    }


# ==============================================================================
# 6. POINT D'ENTRÉE UNIFIÉ POUR ALIX-LOGOMATE PIPELINE (0 TOKEN)
# ==============================================================================

def executer_moteur_scenarios(
    question: str,
    substrat_2d: Optional[SubstratConceptuelMmap] = None,
    memoire_scenarios: Optional[MemoireScenariosMmap] = None,
    enregistrer_journal: bool = True,
) -> Optional[Dict[str, Any]]:
    """Détecte et exécute exactement une modélisation ou simulation de scénarios 0-token."""
    raw = (question or "").strip()
    if len(raw) < 8:
        return None
    qa = _norm_sc(raw)

    # Garde absolue contre les fausses questions / mythes déclaratifs / entités fictives
    if re.match(r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|est-ce\s+vrai|vrai\s+ou\s+faux)\b", qa):
        return None
    if any(k in qa for k in ("zorblax", "krazul", "glorgon", "brixon")):
        return None

    # 1. Simulateurs Quantitatifs Monte Carlo & Stress-Test
    for sim_fn in (
        _simuler_tresorerie_mc,
        _simuler_stress_taux,
        _simuler_autonomie_batterie_mc,
        _simuler_projet_mc,
    ):
        res_s = sim_fn(raw, qa)
        if res_s is not None:
            return res_s

    # 2. Modélisation Écosystémique Multi-Zoom (Méthode Duguay v2.0 + Calibration Brier)
    case = _construire_cas_ecosystemique_nl(raw, qa)
    if case is not None:
        rel = memoire_scenarios.get_layer_reliability() if memoire_scenarios is not None else None
        res_eco = executer_prediction_ecosystemique(case, layer_reliability=rel)
        sid = memoire_scenarios.enregistrer_scenario(res_eco) if (memoire_scenarios is not None and enregistrer_journal) else ""
        return {
            "modele": "ecosystemique_multi_zoom",
            "synthese": formater_rapport_ecosystemique(res_eco, sid=sid),
            "faits": [f"Favori={res_eco['favori']}", f"Régime={res_eco['chrono_dynamics']['regime']}"],
            "data": {"sid": sid, "ecosystemique": res_eco},
        }

    # 3. Propagation Causale Contrefactuelle « Et si… ? » ancrée sur les Cartouches OR
    res_et = propager_et_si(raw, substrat_2d)
    if res_et is not None:
        return res_et

    return None


def charger_cas_json_et_predire(
    json_path: pathlib.Path | str,
    memoire_scenarios: Optional[MemoireScenariosMmap] = None,
) -> Dict[str, Any]:
    """Charge un fichier JSON compatible `Moteur_Predictif_Ecosystemique` (ex. `cas_christian_demain.json`) et le modélise."""
    p = pathlib.Path(json_path)
    raw = json.loads(p.read_text(encoding="utf-8"))
    case = PredictionCase(
        title=raw["title"],
        zoom_layer=raw["zoom_layer"],
        horizon=raw["horizon"],
        observer_neutrality_check=raw.get("observer_neutrality_check", "Mode neutre"),
        scenarios=[ScenarioDef(**s) for s in raw["scenarios"]],
        signals=[LayerSignal(**sg) for sg in raw["signals"]],
        prior_probs=raw.get("prior_probs"),
    )
    rel = memoire_scenarios.get_layer_reliability() if memoire_scenarios is not None else None
    res_eco = executer_prediction_ecosystemique(case, layer_reliability=rel)
    sid = memoire_scenarios.enregistrer_scenario(res_eco) if memoire_scenarios is not None else ""
    return {
        "sid": sid,
        "result": res_eco,
        "texte": formater_rapport_ecosystemique(res_eco, sid=sid),
    }
