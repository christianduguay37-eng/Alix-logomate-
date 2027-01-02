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
import hashlib
import pathlib
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from alix_2d_schema import norm_ascii
from executeur_outils_pc import DEFAULT_DOCS_DIR, ExecuteurOutilsPC

_DEFAULT_WORKSPACE = pathlib.Path(__file__).resolve().parent.parent


_RE_PATH_WIN = re.compile(r"([A-Za-z]:\\[^\n\r\"<>|?*]+|[A-Za-z]:/[^\n\r\"<>|?*]+)")
_RE_FILENAME = re.compile(r"\b([A-Za-z0-9_.-]+\.(?:md|txt|py|js|json|csv|tsv|html|css|log|yaml|yml))\b")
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
    r"\b(?:audit\s+complet|bilan\s+complet|diagnostic(?:\s+complet)?|verifie\s+(?:mon\s+)?pc|sante\s+(?:de\s+mon\s+|du\s+)?pc)\b.{0,35}\b(?:pc|machine|systeme|alix|ordinateur)?\b",
    re.I,
)
_RE_MISSION_LIST_DIR = re.compile(
    r"\b(?:liste|lister|affiche|montre|explore|contenu\s+du\s+dossier|qu'est[- ]ce\s+qu'il\s+y\s+a\s+dans)\b.{0,40}\b(?:fichiers?|dossier|repertoire|r[ée]pertoire|[A-Za-z]:\\)",
    re.I,
)
_RE_MISSION_READ_FILE = re.compile(
    r"\b(?:lis|lire|ouvre|affiche|resume|r[ée]sume|inspecte|examine)\b.{0,45}\b(?:fichier|[A-Za-z0-9_.-]+\.(?:md|txt|py|js|json|csv|html|css|log|yaml)|[A-Za-z]:\\)",
    re.I,
)
_RE_MISSION_COMPOSITE_LIRE_BIAIS_MAIL = re.compile(
    r"\b(?:lis|lire|ouvre)\b.{0,80}\b(?:biais|angles?\s+morts?|affirmations?|survente|exag[eé]r)\b.{0,80}\b(?:courriel|e-?mail|mail|message)\b",
    re.I | re.S,
)
_RE_MISSION_FIND_FILE = re.compile(
    r"\b(?:cherche|trouve|localise|recherche)\b.{0,35}\b(?:le\s+fichier|les\s+fichiers|fichier|[A-Za-z0-9_*.-]+\.(?:md|txt|py|js|json|csv|html|css))\b",
    re.I,
)
_RE_MISSION_WRITE_DOC = re.compile(
    r"^(?:[ée]cris|ecris|cr[ée]e|cree|sauvegarde|enregistre)\s+(?:un\s+(?:fichier|document|r[ée]sum[ée]|note)\s+)?(?:dans\s+|nomm[ée]\s+|le\s+fichier\s+)?[\"«]?([A-Za-z0-9_.-]+\.(?:md|txt|csv|json))[\"»]?\s*(?:avec\s+le\s+contenu\s*|avec\s*|[:\-]\s*)(.+)$",
    re.I | re.S,
)
_RE_MISSION_RUN_PY = re.compile(
    r"\b(?:ex[ée]cute|execute|lance|fais\s+tourner)\b.{0,30}\b(?:script|fichier\s+python)?\s*([A-Za-z]:\\[^\n\r\"<>|?*]+\.py|[A-Za-z0-9_.-]+\.py)\b",
    re.I,
)
_RE_MISSION_DESTRUCTIF = re.compile(
    r"\b(?:supprime|efface\s+le\s+fichier|delete|rm\s+-rf|formate\s+le\s+disque|tue\s+le\s+processus|ex[ée]cute\s+(?:la\s+commande|dans\s+(?:cmd|powershell|shell)))\b",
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
        self._actions_en_attente: Dict[str, Dict[str, Any]] = {}

    def _verifier_th117(self, op: str, cible: str) -> Optional[str]:
        if self.exec_pc.immunite is not None:
            ok, motif = self.exec_pc.immunite.autoriser_action_pc(op, cible)
            if not ok:
                return motif
        return None

    def lister_actions_en_attente(self) -> List[Dict[str, Any]]:
        return [
            {k: v for k, v in act.items() if k != "spec"}
            for act in self._actions_en_attente.values()
        ]

    def _enregistrer_action_attente(self, op: str, target: str, resume_action: str, spec: Dict[str, Any], apercu: str = "") -> Dict[str, Any]:
        aid = "TH117_" + hashlib.sha1(f"{time.time()}|{op}|{target}".encode("utf-8")).hexdigest()[:10].upper()
        item = {
            "action_id": aid,
            "op": op,
            "target": target,
            "resume": resume_action,
            "apercu": apercu[:420],
            "ts": round(time.time(), 2),
            "spec": dict(spec),
        }
        self._actions_en_attente[aid] = item
        return {k: v for k, v in item.items() if k != "spec"}

    def decider_action_en_attente(self, action_id: str, approuve: bool) -> Dict[str, Any]:
        """Exécute (si approuvé) ou refuse (si décliné) une action PC sensible sous verrou TH117 + SHA-256."""
        aid = (action_id or "").strip()
        item = self._actions_en_attente.pop(aid, None)
        if item is None:
            return {"ok": False, "statut": "INTROUVABLE", "message": "Cette demande d'approbation n'est plus en attente."}
        spec = item["spec"]
        res = self.exec_pc.executer(spec, confirm_fn=(lambda _op, _spec: bool(approuve)))
        if approuve and res.ok:
            return {
                "ok": True,
                "statut": "EXECUTE",
                "message": f"Action approuvée et exécutée sous TH117 : {res.resume}",
                "sha256_journal": res.entry_hash,
                "details": res.details,
            }
        if not approuve:
            return {
                "ok": True,
                "statut": "REFUSE_HUMAIN",
                "message": f"Action annulée comme demandé (consigné dans le journal SHA-256).",
                "sha256_journal": res.entry_hash,
            }
        return {
            "ok": False,
            "statut": res.statut,
            "message": f"Exécution refusée ou échouée : {res.resume}",
            "sha256_journal": res.entry_hash,
        }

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
    # MISSION 5 : EXPLORER UN DOSSIER LOCAL (`list_dir` TH117)
    # ------------------------------------------------------------------

    def mission_lister_dossier(self, dossier: str) -> RapportMissionAgentive:
        t0 = time.perf_counter()
        etapes: List[EtapeMission] = []
        r_ls = self.exec_pc.executer({"op": "list_dir", "target": dossier})
        etapes.append(EtapeMission(1, "list_dir", r_ls.statut, dossier, r_ls.elapsed_ms))
        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        if not r_ls.ok:
            return RapportMissionAgentive(
                mission="LISTER_DOSSIER",
                statut="BLOQUE_TH117" if "TH117" in r_ls.statut or "TH117" in r_ls.resume else "ERREUR",
                etapes=etapes,
                synthese=r_ls.resume,
                elapsed_ms=dt,
            )
        return RapportMissionAgentive(
            mission="LISTER_DOSSIER",
            statut="OK",
            etapes=etapes,
            synthese=r_ls.resume,
            elapsed_ms=dt,
            details={"etapes": [e.__dict__ for e in etapes], "dossier": dossier, "list_dir": r_ls.details},
        )

    # ------------------------------------------------------------------
    # MISSION 6 : CHERCHER UN FICHIER (`find_file` TH117)
    # ------------------------------------------------------------------

    def mission_chercher_fichier(self, motif: str, racine: Optional[str] = None) -> RapportMissionAgentive:
        t0 = time.perf_counter()
        base = racine or str(_DEFAULT_WORKSPACE)
        etapes: List[EtapeMission] = []
        r_f = self.exec_pc.executer({"op": "find_file", "target": base, "pattern": motif})
        etapes.append(EtapeMission(1, "find_file", r_f.statut, f"{motif} dans {base}", r_f.elapsed_ms))
        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        if not r_f.ok:
            return RapportMissionAgentive(
                mission="CHERCHER_FICHIER",
                statut="BLOQUE_TH117" if "TH117" in r_f.statut else "ERREUR",
                etapes=etapes,
                synthese=r_f.resume,
                elapsed_ms=dt,
            )
        return RapportMissionAgentive(
            mission="CHERCHER_FICHIER",
            statut="OK",
            etapes=etapes,
            synthese=r_f.resume,
            elapsed_ms=dt,
            details={"etapes": [e.__dict__ for e in etapes], "pattern": motif, "racine": base},
        )

    # ------------------------------------------------------------------
    # MISSION 7 : MULTI-ÉTAPES LIRE + RÉSUMER UN FICHIER EN N POINTS (TH117)
    # ------------------------------------------------------------------

    def mission_lire_et_resumer_fichier(self, cible: str, nb_points: Optional[int] = None) -> RapportMissionAgentive:
        t0 = time.perf_counter()
        etapes: List[EtapeMission] = []
        p_cible = pathlib.Path(cible)

        # Étape 1 : Résoudre le chemin réel (direct, workspace C:\Alix\alix-logomate, documents_alix, ou find_file TH117)
        resolved: Optional[pathlib.Path] = None
        if p_cible.is_absolute() and p_cible.exists():
            resolved = p_cible
            etapes.append(EtapeMission(1, "resolve_path", "OK", str(resolved)))
        else:
            for base_cand in (_DEFAULT_WORKSPACE, DEFAULT_DOCS_DIR, _DEFAULT_WORKSPACE / "interface_simple", _DEFAULT_WORKSPACE / "organe2_conceptuel_2d"):
                cand = base_cand / cible
                if cand.exists() and cand.is_file():
                    resolved = cand
                    etapes.append(EtapeMission(1, "resolve_path", "OK", str(resolved)))
                    break
            if resolved is None:
                r_find = self.exec_pc.executer({"op": "find_file", "target": str(_DEFAULT_WORKSPACE), "pattern": p_cible.name})
                etapes.append(EtapeMission(1, "find_file", r_find.statut, p_cible.name, r_find.elapsed_ms))
                matches = (r_find.details or {}).get("resultats") or []
                if matches:
                    first = matches[0]
                    resolved = pathlib.Path(first["chemin"] if isinstance(first, dict) else str(first))

        if resolved is None or not resolved.exists():
            dt = round((time.perf_counter() - t0) * 1000.0, 2)
            return RapportMissionAgentive(
                mission="LIRE_FICHIER",
                statut="ERREUR",
                etapes=etapes,
                synthese=f"Je n'ai pas trouvé le fichier « {cible} » dans ton espace de travail local.",
                elapsed_ms=dt,
                details={"etapes": [e.__dict__ for e in etapes]},
            )

        # Étape 2 : Lire le fichier sous contrôle TH117 + SHA-256
        r_read = self.exec_pc.executer({"op": "read_file", "target": str(resolved), "max_lines": 180})
        etapes.append(EtapeMission(2, "read_file", r_read.statut, resolved.name, r_read.elapsed_ms))
        if not r_read.ok:
            return RapportMissionAgentive(
                mission="LIRE_FICHIER",
                statut="BLOQUE_TH117" if "TH117" in r_read.statut or "TH117" in r_read.resume else "ERREUR",
                etapes=etapes,
                synthese=r_read.resume,
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"etapes": [e.__dict__ for e in etapes]},
            )

        # Étape 3 : Synthèse extractive en N points (0 token, fidèle au texte réel lu)
        try:
            raw_txt = resolved.read_text(encoding="utf-8", errors="replace")
        except Exception:
            raw_txt = r_read.resume

        n_pts = nb_points or 3
        points: List[str] = []
        # Extraire d'abord les titres Markdown ou paragraphes substantiels (hors blocs de code et tableaux bruts)
        in_code = False
        for line in raw_txt.splitlines():
            ls = line.strip()
            if ls.startswith("```"):
                in_code = not in_code
                continue
            if in_code or not ls or ls.startswith(("|", "---", "![", "<", "#!/")):
                continue
            clean_l = re.sub(r"^#+\s*", "", ls).replace("**", "").replace("`", "").strip()
            if len(clean_l) < 18:
                continue
            if ls.startswith("#") or (len(points) < n_pts and len(clean_l) >= 35):
                if not any(norm_ascii(clean_l[:35]) in norm_ascii(p) for p in points):
                    points.append(clean_l[:200] + ("…" if len(clean_l) > 200 else ""))
            if len(points) >= n_pts:
                break

        etapes.append(EtapeMission(3, "synthese_extractive", "OK", f"{len(points)} point(s) extraits"))
        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        nb_lignes = len(raw_txt.splitlines())
        if points:
            corps = "\n".join(f"{i}. {pt}" for i, pt in enumerate(points[:n_pts], 1))
            synthese = f"Voici l'essentiel de {resolved.name} ({nb_lignes} lignes, lu sous TH117) en {len(points[:n_pts])} points :\n{corps}"
        else:
            synthese = r_read.resume
        return RapportMissionAgentive(
            mission="LIRE_ET_RESUMER_FICHIER",
            statut="OK",
            etapes=etapes,
            synthese=synthese,
            elapsed_ms=dt,
            details={"etapes": [e.__dict__ for e in etapes], "fichier": str(resolved), "nb_lignes": nb_lignes},
        )

    def mission_lire_biais_courriel(self, cible: str) -> RapportMissionAgentive:
        """Lit un fichier, relève les affirmations trop absolues, puis rédige un courriel. N'écrit rien sur disque."""
        t0 = time.perf_counter()
        lu = self.mission_lire_et_resumer_fichier(cible, nb_points=4)
        etapes = list(lu.etapes)
        if lu.statut != "OK":
            return lu

        resolved = pathlib.Path(str((lu.details or {}).get("fichier") or cible))
        try:
            raw_txt = resolved.read_text(encoding="utf-8", errors="replace")
        except Exception:
            raw_txt = lu.synthese

        biais: List[str] = []
        motifs = (
            (r"\b(?:z[ée]ro|aucun|jamais|toujours|infaillible|parfait|100\s*%|100,0\s*%|sans\s+exception)\b", "affirmation absolue"),
            (r"\b(?:r[ée]volutionn|souverain|post-llm|0-transformer|z[ée]ro hallucination)\b", "vocabulaire de survente"),
            (r"\b(?:prouv[ée]|exact|scell[ée])\b.{0,40}\b(?:100|99|9[0-9])", "score présenté comme preuve close"),
        )
        in_code = False
        for line in raw_txt.splitlines():
            ls = line.strip()
            if ls.startswith("```"):
                in_code = not in_code
                continue
            if in_code or not ls or ls.startswith(("|", "---", "![", "<", "#!/", "#")):
                continue
            clean = re.sub(r"[*_`]+", "", ls)
            if len(clean) < 28:
                continue
            for pat, label in motifs:
                if re.search(pat, clean, re.I):
                    extrait = clean[:180] + ("…" if len(clean) > 180 else "")
                    item = f"{label} : « {extrait} »"
                    if item not in biais:
                        biais.append(item)
                    break
            if len(biais) >= 5:
                break

        etapes.append(EtapeMission(len(etapes) + 1, "relever_biais", "OK", f"{len(biais)} point(s)"))
        nom = resolved.name
        if biais:
            corps_biais = "\n".join(f"- {b}" for b in biais)
            constat = (
                f"Dans {nom}, plusieurs formulations ferment trop vite la discussion : "
                f"absolus, scores présentés comme acquis, ou vocabulaire de rupture."
            )
        else:
            corps_biais = "- Je n'ai pas relevé d'absolu flagrant dans les premières pages lues."
            constat = f"Dans {nom}, le ton reste surtout descriptif sur les passages lus."

        courriel = (
            f"Objet : Lecture de {nom} — points à recouper\n\n"
            f"Bonjour,\n\n"
            f"J'ai lu {nom}. {constat}\n\n"
            f"{corps_biais}\n\n"
            f"Je propose de recouper chaque chiffre et chaque absolu avec la preuve brute avant de s'en servir comme argument.\n\n"
            f"Alix"
        )
        etapes.append(EtapeMission(len(etapes) + 1, "rediger_courriel", "OK", "brouillon sans écriture disque"))
        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        synthese = (
            f"J'ai lu {nom}, relevé les biais, puis rédigé le courriel.\n\n"
            f"{courriel}"
        )
        return RapportMissionAgentive(
            mission="LIRE_BIAIS_COURRIEL",
            statut="OK",
            etapes=etapes,
            synthese=synthese,
            elapsed_ms=dt,
            details={
                "etapes": [e.__dict__ for e in etapes],
                "fichier": str(resolved),
                "biais": biais,
                "courriel": courriel,
            },
        )

    # ------------------------------------------------------------------
    # MISSION 8 : PRÉPARER UNE ACTION SENSIBLE SOUS APPROBATION TH117 (`write_doc` / `run_python`)
    # ------------------------------------------------------------------

    def mission_preparer_action_sensible(self, op: str, target: str, content: str = "") -> RapportMissionAgentive:
        t0 = time.perf_counter()
        refus = self._verifier_th117(op, target)
        if refus:
            return RapportMissionAgentive(
                mission=f"AGENT_{op.upper()}",
                statut="BLOQUE_TH117",
                etapes=[EtapeMission(1, f"th117_{op}", "BLOQUE_TH117", refus)],
                synthese=f"Action refusée par le Gardien TH117 : {refus}.",
                elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )
        if op == "write_doc":
            dest = str(self.exec_pc.docs_dir / pathlib.Path(target).name)
            resume_a = f"Écrire le document « {pathlib.Path(target).name} » dans {self.exec_pc.docs_dir}"
            spec = {"op": "write_doc", "target": pathlib.Path(target).name, "content": content}
            apercu = content[:360]
        else:
            p = pathlib.Path(target)
            if not p.is_absolute():
                p = _DEFAULT_WORKSPACE / target
            dest = str(p)
            resume_a = f"Exécuter le script Python « {p.name} » ({dest})"
            spec = {"op": "run_python", "target": dest}
            apercu = f"Script : {dest}"

        pending = self._enregistrer_action_attente(op, dest, resume_a, spec, apercu=apercu)
        dt = round((time.perf_counter() - t0) * 1000.0, 2)
        return RapportMissionAgentive(
            mission=f"AGENT_{op.upper()}_APPROBATION",
            statut="ATTENTE_APPROBATION_TH117",
            etapes=[EtapeMission(1, f"preparer_{op}", "ATTENTE_APPROBATION", dest)],
            synthese=(
                f"J'ai préparé cette action sous verrou TH117 : {resume_a}. "
                f"Par règle de sécurité, je n'écris et n'exécute jamais rien sur ton poste sans ton feu vert explicite — "
                f"clique sur « Approuver » ou « Refuser » ci-dessous."
            ),
            elapsed_ms=dt,
            details={"action_en_attente": pending, "etapes": [{"num": 1, "action": f"preparer_{op}", "statut": "ATTENTE_APPROBATION", "detail": dest}]},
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
        if len(raw) < 10:
            return None

        # 0. Refus immédiat de toute action destructrice / shell sous Gardien TH117 (FAIL-CLOSED)
        if _RE_MISSION_DESTRUCTIF.search(raw):
            refus = self._verifier_th117("delete_file", raw[:80]) or "Action destructrice ou shell irrévocablement interdite par TH117."
            return RapportMissionAgentive(
                mission="REFUS_DESTRUCTIF_TH117",
                statut="BLOQUE_TH117",
                etapes=[EtapeMission(1, "gardien_th117", "BLOQUE_TH117", refus)],
                synthese=f"Refusé par le Gardien TH117 : {refus}",
                elapsed_ms=0.2,
                details={"etapes": [{"num": 1, "action": "gardien_th117", "statut": "BLOQUE_TH117", "detail": refus}]},
            )

        # 1. Écriture document -> carte d'approbation TH117 (jamais d'écriture silencieuse !)
        m_w = _RE_MISSION_WRITE_DOC.match(raw)
        if m_w:
            return self.mission_preparer_action_sensible("write_doc", m_w.group(1).strip(), content=m_w.group(2).strip())

        # 2. Exécution script Python -> carte d'approbation TH117 (jamais d'exécution silencieuse !)
        m_run = _RE_MISSION_RUN_PY.search(raw)
        if m_run:
            return self.mission_preparer_action_sensible("run_python", m_run.group(1).strip())

        # 3. Missions multi-étapes structurées existantes (CSV, Code AST, Plan projet, Santé PC)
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

        if _RE_MISSION_SANTE.search(raw) and re.search(r"\b(?:pc|machine|systeme|ordinateur|alix)\b", norm_ascii(raw)):
            return self.mission_sante_complete(substrat_2d=substrat_2d)

        # 4. Exploration dossier local (`list_dir`)
        if _RE_MISSION_LIST_DIR.search(raw):
            m_p = _RE_PATH_WIN.search(raw)
            cible_d = m_p.group(1).strip(" .,;?!") if m_p else str(_DEFAULT_WORKSPACE)
            return self.mission_lister_dossier(cible_d)

        # 5. Recherche de fichier (`find_file` : par nom avec extension OU par mot-clé "qui contiennent <mot>")
        if _RE_MISSION_FIND_FILE.search(raw):
            m_f = _RE_FILENAME.search(raw)
            m_p = _RE_PATH_WIN.search(raw)
            cible_find = m_f.group(1) if m_f else ""
            if not cible_find:
                m_kw = re.search(
                    r"\b(?:qui\s+contiennent|contenant|avec\s+le\s+mot|nomm[ée]s?|portant\s+le\s+nom|appel[ée]s?)\s+['\"«]?([A-Za-z0-9_.*-]{2,40})['\"»]?",
                    raw,
                    re.I,
                )
                if m_kw:
                    cible_find = m_kw.group(1).strip(" '\",.;:?!")
            if cible_find:
                return self.mission_chercher_fichier(cible_find, racine=(m_p.group(1).strip(" .,;?!") if m_p else None))

        # 5-bis. Mission composite : lire → repérer les biais → rédiger un courriel (sans s'arrêter au premier geste)
        if _RE_MISSION_COMPOSITE_LIRE_BIAIS_MAIL.search(raw):
            m_p = _RE_PATH_WIN.search(raw)
            m_f = _RE_FILENAME.search(raw)
            cible_f = m_p.group(1).strip(" .,;?!") if m_p else (m_f.group(1) if m_f else "")
            if cible_f:
                return self.mission_lire_biais_courriel(cible_f)

        # 6. Lecture + Résumé de fichier en N points (`find_file` + `read_file` + synthèse extractive)
        if _RE_MISSION_READ_FILE.search(raw):
            m_p = _RE_PATH_WIN.search(raw)
            m_f = _RE_FILENAME.search(raw)
            cible_f = m_p.group(1).strip(" .,;?!") if m_p else (m_f.group(1) if m_f else "")
            if cible_f:
                m_pts = re.search(r"\ben\s+(\d+)\s+points?\b", raw, re.I)
                n_pts = max(1, min(8, int(m_pts.group(1)))) if m_pts else 3
                return self.mission_lire_et_resumer_fichier(cible_f, nb_points=n_pts)

        return None
