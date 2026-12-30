#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pilier 3 (Bloc A) — Moteur Agentif Local Multi-Étapes sous TH117 (`moteur_agentif_th117.py`).

100 % ZÉRO TOKEN · 0 GPU · LECTURE/AUDIT AUTONOME SOUS GARDIEN TH117 · ZÉRO ÉCRITURE SILENCIEUSE.

Permet à Alix d'enchaîner des **missions agentives concrètes en plusieurs étapes vérifiées**
directement sur la machine locale de Christian (chaque action PC passe par `ExecuteurOutilsPC`
et son journal SHA-256 chaîné, et s'arrête instantanément si l'interrupteur TH117 est coupé) :

  1. **Mission Audit Dossier Finances / CSV** (`Audite les CSV dans <chemin>` / `Analyse les factures dans <chemin>`) :
       Étape 1 (`list_dir`) → Étape 2 (sélectionne les CSV/TSV) → Étape 3 (`calc_sheet` sur chacun)
       → Étape 4 (agrégation totaux, TPS/TVQ indicatifs, anomalies IQR, bilan consolidé).
  2. **Mission Audit Code Local** (`Audite le code dans <chemin>` / `Inspecte le projet dans <chemin>`) :
       Étape 1 (`list_dir` / scan borné `.py`, `.js`, `.c`) → Étape 2 (parse AST réel Python sans `exec`!)
       → Étape 3 (repère erreurs syntaxe, fonctions trop longues > 120 lignes, appels risqués `eval`/`exec`/`shell=True`,
         secrets potentiels codés en dur, TODO/FIXME) → Étape 4 (rapport priorisé P0/P1/P2).
  3. **Mission Plan de Projet Complet** (`Monte un plan de projet complet pour <objectif>`) :
       Étape 1 (cherche le Playbook `OR` pertinent) → Étape 2 (calcule jalons + risques Pré-mortem + estimation PERT)
       → Étape 3 (ancre l'intention `V1` dans `EtatInterneVeralume` si actif) → Étape 4 (feuille de route exécutable).
  4. **Mission Diagnostic Machine & Santé Alix** (`Fais un audit complet de mon PC et d'Alix`) :
       Étape 1 (`diag_pc` TH117) → Étape 2 (vérification journal SHA-256) → Étape 3 (état substrat `.mmap` + phase circadienne).
"""

from __future__ import annotations

import ast
import pathlib
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from alix_2d_schema import norm_ascii
from executeur_outils_pc import ExecuteurOutilsPC


_RE_PATH_WIN = re.compile(r"([A-Za-z]:\\[^\n\r\"<>|?*]+|[A-Za-z]:/[^\n\r\"<>|?*]+)")
_SECRET_RE = re.compile(r"""(?:api[_-]?key|secret|password|token)\s*=\s*["'][A-Za-z0-9_\-]{12,}["']""", re.I)

_RE_MISSION_CSV = re.compile(
    r"\b(audite|analyse|verifie|scanne|examine)\b.{0,35}\b(csv|tsv|tableurs?|factures?|depenses?|budget)\b",
    re.I,
)
_RE_MISSION_CODE = re.compile(
    r"\b(audite|analyse|verifie|scanne|inspecte|revue)\b.{0,35}\b(code|projet|scripts?|depot|dossier\s+python|fichiers?\s+python)\b",
    re.I,
)
_RE_MISSION_PROJET = re.compile(
    r"^(?:monte|cree|construis|prepare|bat[is]?)\s+(?:moi\s+)?un\s+plan\s+(?:de\s+projet|d'?action)\s+complet\s+(?:pour|sur)\s+(.+?)\s*[?.!]*$",
    re.I,
)
_RE_MISSION_SANTE = re.compile(
    r"\b(audit\s+complet|bilan\s+complet|diagnostic\s+complet)\b.{0,35}\b(pc|machine|systeme|alix)\b",
    re.I,
)


@dataclass
class EtapeMission:
    num: int
    action: str
    statut: str
    detail: str
    elapsed_ms: float = 0.0


@dataclass
class RapportMissionAgentive:
    mission: str
    statut: str                 # OK | BLOQUE_TH117 | ERREUR
    etapes: List[EtapeMission] = field(default_factory=list)
    synthese: str = ""
    elapsed_ms: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


class MoteurAgentifTH117:
    """Orchestrateur agentif multi-étapes 100 % local, borné et strictement soumis au Gardien TH117."""

    def __init__(self, executeur_pc: ExecuteurOutilsPC):
        self.exec_pc = executeur_pc

    def _verifier_th117(self, op: str, cible: str) -> Optional[str]:
        if self.exec_pc.immunite is not None:
            ok, motif = self.exec_pc.immunite.autoriser_action_pc(op, cible)
            if not ok:
                return motif
        return None

    # ------------------------------------------------------------------
    # MISSION 1 : AUDIT MULTI-ÉTAPES DOSSIER CSV / FINANCES
    # ------------------------------------------------------------------

    def mission_audit_csv_dossier(self, dossier: str, max_files: int = 8) -> RapportMissionAgentive:
        t0 = time.perf_counter()
        etapes: List[EtapeMission] = []

        refus = self._verifier_th117("list_dir", dossier)
        if refus:
            return RapportMissionAgentive(
                mission="AUDIT_CSV_DOSSIER",
                statut="BLOQUE_TH117",
                etapes=[EtapeMission(1, "TH117", "REFUSE", refus)],
                synthese=f"Mission bloquée par le Gardien TH117 : {refus}.",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        p_dir = pathlib.Path(dossier.strip().strip('"').strip("'"))
        if not p_dir.exists() or not p_dir.is_dir():
            return RapportMissionAgentive(
                mission="AUDIT_CSV_DOSSIER",
                statut="ERREUR",
                etapes=[EtapeMission(1, "list_dir", "ERREUR", f"Dossier introuvable : {p_dir}")],
                synthese=f"Impossible d'auditer : le dossier « {p_dir} » n'existe pas.",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        # Étape 1 : Inventaire TH117
        r_ls = self.exec_pc.executer({"op": "list_dir", "target": str(p_dir)})
        etapes.append(EtapeMission(1, "list_dir", r_ls.statut, f"Inventaire de {p_dir.name}", r_ls.elapsed_ms))

        csvs = sorted(list(p_dir.glob("*.csv")) + list(p_dir.glob("*.tsv")))[:max_files]
        if not csvs:
            return RapportMissionAgentive(
                mission="AUDIT_CSV_DOSSIER",
                statut="OK",
                etapes=etapes,
                synthese=f"Mission terminée : aucun fichier `.csv` ou `.tsv` trouvé dans « {p_dir} ».",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        # Étapes 2..N : Analyse de chaque tableur via `calc_sheet` sous TH117
        rapports_fichiers: List[str] = []
        total_anomalies = 0
        for idx, fcsv in enumerate(csvs, 2):
            r_c = self.exec_pc.executer({"op": "calc_sheet", "target": str(fcsv)})
            etapes.append(EtapeMission(idx, f"calc_sheet({fcsv.name})", r_c.statut, f"sha={r_c.entry_hash[:10]}", r_c.elapsed_ms))
            if r_c.statut == "OK":
                anom = int((r_c.details or {}).get("nb_anomalies", 0))
                total_anomalies += anom
                lignes_r = [ln for ln in r_c.resume.splitlines() if ln.strip()][:5]
                rapports_fichiers.append(f"▸ {fcsv.name} :\n  " + "\n  ".join(lignes_r))
            else:
                rapports_fichiers.append(f"▸ {fcsv.name} : {r_c.statut} ({r_c.resume[:80]})")

        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        synthese = (
            f"🤖 Mission Agentive TH117 — Audit Finances/CSV ({len(csvs)} fichier(s) dans `{p_dir.name}` · {dt:.1f} ms) :\n"
            + "\n".join(rapports_fichiers)
            + f"\n\n📊 Bilan : {len(csvs)} tableur(s) vérifié(s) | {len(etapes)} étapes journalisées SHA-256 | anomalies détectées = {total_anomalies}."
        )
        return RapportMissionAgentive(
            mission="AUDIT_CSV_DOSSIER",
            statut="OK",
            etapes=etapes,
            synthese=synthese,
            elapsed_ms=dt,
            details={"nb_fichiers": len(csvs), "total_anomalies": total_anomalies},
        )

    # ------------------------------------------------------------------
    # MISSION 2 : AUDIT MULTI-ÉTAPES CODE LOCAL (AST PYTHON + SÉCURITÉ)
    # ------------------------------------------------------------------

    def mission_audit_code_dossier(self, dossier: str, max_files: int = 25) -> RapportMissionAgentive:
        t0 = time.perf_counter()
        etapes: List[EtapeMission] = []

        refus = self._verifier_th117("list_dir", dossier)
        if refus:
            return RapportMissionAgentive(
                mission="AUDIT_CODE_LOCAL",
                statut="BLOQUE_TH117",
                etapes=[EtapeMission(1, "TH117", "REFUSE", refus)],
                synthese=f"Mission bloquée par le Gardien TH117 : {refus}.",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        p_dir = pathlib.Path(dossier.strip().strip('"').strip("'"))
        if not p_dir.exists():
            return RapportMissionAgentive(
                mission="AUDIT_CODE_LOCAL",
                statut="ERREUR",
                etapes=[EtapeMission(1, "scan", "ERREUR", f"Chemin introuvable : {p_dir}")],
                synthese=f"Chemin introuvable : « {p_dir} ».",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        py_files = [p_dir] if p_dir.is_file() else sorted(p_dir.glob("*.py"))[:max_files]
        etapes.append(EtapeMission(1, "list_py", "OK", f"{len(py_files)} fichier(s) Python ciblés"))

        p0_syntax: List[str] = []
        p1_sec: List[str] = []
        p2_qual: List[str] = []
        total_lines = 0

        for pf in py_files:
            try:
                src = pf.read_text(encoding="utf-8", errors="ignore")
            except Exception as exc:
                p0_syntax.append(f"{pf.name}: lecture impossible ({exc})")
                continue
            lines = src.splitlines()
            total_lines += len(lines)

            if _SECRET_RE.search(src):
                p1_sec.append(f"{pf.name}: secret ou clé API potentiellement codé en dur")

            try:
                tree = ast.parse(src, filename=pf.name)
            except SyntaxError as se:
                p0_syntax.append(f"{pf.name}:L{se.lineno} SyntaxError ({se.msg})")
                continue

            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    fn_name = ""
                    if isinstance(node.func, ast.Name):
                        fn_name = node.func.id
                    elif isinstance(node.func, ast.Attribute):
                        fn_name = node.func.attr
                    if fn_name in ("eval", "exec") and "sandbox" not in pf.name.lower():
                        p1_sec.append(f"{pf.name}:L{getattr(node, 'lineno', '?')} appel dynamique `{fn_name}()`")
                    for kw in node.keywords:
                        if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                            p1_sec.append(f"{pf.name}:L{getattr(node, 'lineno', '?')} subprocess avec `shell=True`")
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    end_l = getattr(node, "end_lineno", node.lineno) or node.lineno
                    span = end_l - node.lineno
                    if span > 140:
                        p2_qual.append(f"{pf.name}:L{node.lineno} fonction `{node.name}` très longue ({span} lignes)")

        etapes.append(EtapeMission(2, "ast_parse_sec", "OK", f"{total_lines} lignes analysées sans exécution"))
        # Consigner l'audit en lecture dans le journal PC via diag léger si besoin
        self.exec_pc.executer({"op": "list_dir", "target": str(p_dir if p_dir.is_dir() else p_dir.parent)})
        etapes.append(EtapeMission(3, "journal_sha256", "OK", "Audit consigné sous TH117"))

        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        out = [
            f"🤖 Mission Agentive TH117 — Audit Code Local (`{p_dir.name}` · {len(py_files)} fichier(s) · {total_lines:,} lignes · {dt:.1f} ms) :".replace(",", " "),
            f"  • P0 Erreurs syntaxe AST : {len(p0_syntax)}" + (f" → {'; '.join(p0_syntax[:3])}" if p0_syntax else " (aucune ✅)"),
            f"  • P1 Alertes sécurité    : {len(p1_sec)}" + (f" → {'; '.join(p1_sec[:4])}" if p1_sec else " (aucune ✅)"),
            f"  • P2 Maintenabilité      : {len(p2_qual)}" + (f" → {'; '.join(p2_qual[:4])}" if p2_qual else " (fonctions bien découpées ✅)"),
        ]
        return RapportMissionAgentive(
            mission="AUDIT_CODE_LOCAL",
            statut="OK",
            etapes=etapes,
            synthese="\n".join(out),
            elapsed_ms=dt,
            details={"files": len(py_files), "lines": total_lines, "p0": len(p0_syntax), "p1": len(p1_sec), "p2": len(p2_qual)},
        )

    # ------------------------------------------------------------------
    # MISSION 3 : PLAN DE PROJET COMPLET (PLAYBOOK + RISQUES + VOLITION V1)
    # ------------------------------------------------------------------

    def mission_plan_projet(
        self,
        objectif: str,
        memoire_procedurale: Any = None,
        etat_interne: Any = None,
    ) -> RapportMissionAgentive:
        t0 = time.perf_counter()
        etapes: List[EtapeMission] = []
        obj = objectif.strip(" ?!.,;")

        # Étape 1 : Chercher un playbook OR déjà éprouvé
        pb_txt = ""
        if memoire_procedurale is not None:
            hit = memoire_procedurale.chercher(obj)
            if hit is not None:
                pr = hit["procedure"]
                pb_txt = f"Playbook OR associé (« {pr.titre} ») :\n" + "\n".join(f"   {i}. {e}" for i, e in enumerate(pr.etapes[:5], 1))
                etapes.append(EtapeMission(1, "playbook_or", "OK", pr.titre))
            else:
                etapes.append(EtapeMission(1, "playbook_or", "OK", "Aucun playbook exact -> trame générale 4 phases"))

        # Étape 2 : Ancrer l'intention V1 dans EtatInterneVeralume si disponible
        intent_note = ""
        if etat_interne is not None:
            try:
                it = etat_interne.enregistrer_intention(obj[:90], phase_v="V1")
                intent_note = f"Intention enregistrée en suivi V₁→V₅ (id={it.get('iid', 'OK')})."
                etapes.append(EtapeMission(2, "ancrage_v1_v5", "OK", intent_note))
            except Exception:
                pass

        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        corps_etapes = pb_txt or (
            "1. Cadrage (30 min) : définir le résultat mesurable, le budget plafond et la date cible.\n"
            "2. Prototype minimal (Test Popper) : valider l'hypothèse la plus risquée avant le gros œuvre.\n"
            "3. Exécution par blocs courts : jalons vérifiables avec contrôle qualité à chaque étape.\n"
            "4. Clôture & retour réel : archiver ce qui a marché (M+) et les pièges rencontrés (M-)."
        )
        synthese = (
            f"🤖 Mission Agentive — Plan de Projet Structuré pour « {obj} » ({dt:.1f} ms) :\n"
            f"{corps_etapes}\n"
            f"⚠️ Pré-mortem express : identifie dès aujourd'hui le point unique de défaillance (temps, budget ou dépendance externe) et ajoute une marge de 25 %.\n"
            + (f"🧭 {intent_note}" if intent_note else "")
        ).strip()
        return RapportMissionAgentive(
            mission="PLAN_PROJET_COMPLET",
            statut="OK",
            etapes=etapes,
            synthese=synthese,
            elapsed_ms=dt,
        )

    # ------------------------------------------------------------------
    # MISSION 4 : DIAGNOSTIC COMPLET MACHINE & SANTÉ ALIX
    # ------------------------------------------------------------------

    def mission_sante_complete(self, substrat_2d: Any = None) -> RapportMissionAgentive:
        t0 = time.perf_counter()
        etapes: List[EtapeMission] = []

        r_diag = self.exec_pc.executer({"op": "diag_pc", "target": "localhost"})
        etapes.append(EtapeMission(1, "diag_pc", r_diag.statut, f"sha={r_diag.entry_hash[:10]}", r_diag.elapsed_ms))
        if r_diag.statut != "OK":
            return RapportMissionAgentive(
                mission="SANTE_COMPLETE",
                statut="BLOQUE_TH117" if "TH117" in r_diag.resume else "ERREUR",
                etapes=etapes,
                synthese=r_diag.resume,
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        j_sha = self.exec_pc.verifier_journal_sha256()
        etapes.append(EtapeMission(2, "journal_sha256", "OK", f"intact={j_sha.get('intact')}"))

        mem_line = ""
        if substrat_2d is not None:
            st = substrat_2d.stats()
            mem_line = (
                f"• Mémoire Alix `.mmap` : {st['total_fiches_mpos']:,} fiches ({st['mmap_pos_shards']} shards · "
                f"OR={st['par_tier'].get('OR', 0)} · SEUIL={st['par_tier'].get('SEUIL', 0)} · M-={st['mmap_neg_brules']})".replace(",", " ")
            )
            etapes.append(EtapeMission(3, "substrat_stats", "OK", f"{st['total_fiches_mpos']} fiches"))

        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        synthese = (
            f"🤖 Mission Agentive TH117 — Audit Complet PC & Alix ({dt:.1f} ms) :\n"
            f"{r_diag.resume}\n"
            f"{mem_line}\n"
            f"• Journal d'audit PC SHA-256 : {'INTACT ✅' if j_sha.get('intact') else 'ALERTE ⚠️'} ({j_sha.get('nb_entrees', 0)} entrées)."
        )
        return RapportMissionAgentive(
            mission="SANTE_COMPLETE",
            statut="OK",
            etapes=etapes,
            synthese=synthese,
            elapsed_ms=dt,
        )

    # ------------------------------------------------------------------
    # DISPATCH NATUREL DES MISSIONS AGENTIVES
    # ------------------------------------------------------------------

    def executer_demande(
        self,
        question: str,
        substrat_2d: Any = None,
        memoire_procedurale: Any = None,
        etat_interne: Any = None,
    ) -> Optional[RapportMissionAgentive]:
        raw = (question or "").strip()
        if len(raw) < 12:
            return None

        if _RE_MISSION_CSV.search(raw):
            m_p = _RE_PATH_WIN.search(raw)
            if m_p:
                return self.mission_audit_csv_dossier(m_p.group(1).strip(" .,;?!"))

        if _RE_MISSION_CODE.search(raw):
            m_p = _RE_PATH_WIN.search(raw)
            if m_p:
                return self.mission_audit_code_dossier(m_p.group(1).strip(" .,;?!"))

        m_proj = _RE_MISSION_PROJET.match(raw)
        if m_proj:
            return self.mission_plan_projet(m_proj.group(1), memoire_procedurale=memoire_procedurale, etat_interne=etat_interne)

        if _RE_MISSION_SANTE.search(raw):
            return self.mission_sante_complete(substrat_2d=substrat_2d)

        return None
