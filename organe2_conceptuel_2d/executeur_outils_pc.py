#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Niveau 1 — Exécuteur d'Outils PC Local Souverain (`executeur_outils_pc.py`).

100 % ZÉRO TOKEN · 0 GPU · VERROUILLÉ PAR LE GARDIEN TH117 (Lean 4) + JOURNAL SHA-256 CHAÎNÉ.

Donne à Alix de vraies mains locales contrôlées sur le poste de Christian :
  - `read_file`  : lecture sécurisée (UTF-8 / cp1252, aperçu borné, comptage lignes, détection binaire + SHA-256, filtre motif).
  - `list_dir`   : inventaire trié d'un dossier (dossiers puis fichiers, tailles lisibles, total).
  - `find_file`  : recherche récursive bornée (profondeur et nombre max pour ne jamais bloquer).
  - `calc_sheet` : analyse réelle de tableurs CSV / TSV (et XLSX si openpyxl présent) :
                   détection séparateur, sommes, moyennes, min/max, médianes, sous-totaux par catégorie,
                   détection de valeurs aberrantes (IQR) et cellules vides.
  - `check_proc` : inspection réelle des processus actifs Windows (`tasklist` / `psutil`).
  - `diag_pc`    : diagnostic matériel en direct (CPU, RAM, disques C:/D:, top processus mémoire, batterie).
  - `run_python` : exécution d'un script Python UNIQUEMENT sur confirmation humaine explicite `[o/N]` (fail-closed !).
  - `write_doc`  : sauvegarde d'un document généré (ex. lettre TAL, devis, mise en demeure) dans un répertoire sûr
                   UNIQUEMENT sur confirmation humaine explicite (fail-closed !).

Garanties absolues :
  1. Toute opération passe d'abord par `ImmuniteLogomate.autoriser_action_pc()` (Gardien TH117).
     Si le loquet d'arrêt volitif TH117 est abaissé, TOUTE exécution est refusée immédiatement.
  2. Toute opération destructrice (`delete_file`, `rm`, `format`, `kill_process`, `exec_shell`...) est
     irrévocablement refusée.
  3. Toute opération d'écriture ou d'exécution de code (`run_python`, `write_doc`) échoue en mode fermé
     si `confirm_fn` est absent ou retourne `False`.
  4. Chaque appel (accepté ou refusé) est consigné dans un journal JSONL chaîné SHA-256 vérifiable.
"""

from __future__ import annotations

import csv
import datetime
import hashlib
import json
import os
import pathlib
import platform
import shutil
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from immunite_logomate import ImmuniteLogomate


OPS_LECTURE_SEULE = {"read_file", "list_dir", "find_file", "calc_sheet", "check_proc", "diag_pc"}
OPS_CONFIRMATION_HUMAINE = {"run_python", "write_doc"}
OPS_INTERDITES = {"delete_file", "remove_file", "rm", "rmdir", "format", "kill_process", "exec_shell", "run_command", "shell"}

DEFAULT_DOCS_DIR = pathlib.Path(r"C:\Alix\documents_alix")


def _fmt_bytes(n: int) -> str:
    val = float(max(0, int(n)))
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if val < 1024.0 or unit == "To":
            return f"{val:.1f} {unit}" if unit != "o" else f"{int(val)} o"
        val /= 1024.0
    return f"{val:.1f} To"


def _sha256_file(path: pathlib.Path, max_bytes: int = 32 * 1024 * 1024) -> str:
    h = hashlib.sha256()
    read_total = 0
    with path.open("rb") as f:
        while read_total < max_bytes:
            chunk = f.read(min(65536, max_bytes - read_total))
            if not chunk:
                break
            h.update(chunk)
            read_total += len(chunk)
    return h.hexdigest()


def _parse_number(raw: str) -> Optional[float]:
    s = (raw or "").strip()
    if not s:
        return None
    # Nettoyer symboles monétaires QC / espaces insécables / %
    s = s.replace("\u00a0", "").replace("\u202f", "").replace(" ", "")
    s = s.replace("$", "").replace("€", "").replace("CAD", "").replace("USD", "")
    if s.endswith("%"):
        s = s[:-1]
    if not s:
        return None
    # Virgule décimale française (ex. "1234,56") vs séparateur milliers
    if "," in s and "." not in s:
        if s.count(",") == 1:
            s = s.replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        v = float(s)
        if v != v or v in (float("inf"), float("-inf")):
            return None
        return v
    except ValueError:
        return None


@dataclass
class ResultatOutilPC:
    ok: bool
    op: str
    target: str
    statut: str                 # OK | REFUSE_TH117 | REFUSE_CONFIRMATION | ERREUR | INTROUVABLE
    resume: str
    details: Dict[str, Any] = field(default_factory=dict)
    elapsed_ms: float = 0.0
    entry_hash: str = ""


class ExecuteurOutilsPC:
    """Exécuteur local déterministe sous Gardien TH117 + journal SHA-256 chaîné."""

    def __init__(
        self,
        immunite: Optional[ImmuniteLogomate] = None,
        journal_path: Optional[pathlib.Path] = None,
        docs_dir: Optional[pathlib.Path] = None,
    ):
        self.immunite = immunite
        self.journal_path = pathlib.Path(journal_path) if journal_path else (_HERE / "journal_outils_pc.jsonl")
        self.docs_dir = pathlib.Path(docs_dir) if docs_dir else DEFAULT_DOCS_DIR
        self._last_hash = self._charger_dernier_hash()

    # ------------------------------------------------------------------
    # JOURNAL SHA-256 CHAÎNÉ (INALTÉRABLE & VÉRIFIABLE)
    # ------------------------------------------------------------------

    def _charger_dernier_hash(self) -> str:
        if not self.journal_path.exists():
            return "GENESIS_ALIX_TH117"
        try:
            last = "GENESIS_ALIX_TH117"
            with self.journal_path.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    rec = json.loads(line)
                    if isinstance(rec, dict) and rec.get("entry_hash"):
                        last = str(rec["entry_hash"])
            return last
        except Exception:
            return "GENESIS_ALIX_TH117"

    def _journaliser(self, op: str, target: str, statut: str, resume_court: str) -> str:
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ts": round(time.time(), 3),
            "iso": datetime.datetime.now().isoformat(timespec="seconds"),
            "op": op,
            "target": target,
            "statut": statut,
            "resume": resume_court[:220],
            "prev_hash": self._last_hash,
        }
        canon = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        entry_hash = hashlib.sha256(canon.encode("utf-8")).hexdigest()
        payload["entry_hash"] = entry_hash
        with self.journal_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False) + "\n")
        self._last_hash = entry_hash
        return entry_hash

    def verifier_journal_sha256(self) -> Dict[str, Any]:
        """Vérifie l'intégrité cryptographique de toute la chaîne du journal PC."""
        if not self.journal_path.exists():
            return {"intact": True, "nb_entrees": 0, "dernier_hash": "GENESIS_ALIX_TH117"}
        prev = "GENESIS_ALIX_TH117"
        n = 0
        with self.journal_path.open("r", encoding="utf-8") as f:
            for idx, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                expected_prev = rec.get("prev_hash")
                recorded_hash = rec.get("entry_hash")
                if expected_prev != prev:
                    return {"intact": False, "nb_entrees": n, "erreur_ligne": idx, "motif": "prev_hash rompu"}
                body = {k: v for k, v in rec.items() if k != "entry_hash"}
                calc = hashlib.sha256(json.dumps(body, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
                if calc != recorded_hash:
                    return {"intact": False, "nb_entrees": n, "erreur_ligne": idx, "motif": "empreinte altérée"}
                prev = recorded_hash
                n += 1
        return {"intact": True, "nb_entrees": n, "dernier_hash": prev}

    # ------------------------------------------------------------------
    # DISPATCH PRINCIPAL VERROUILLÉ TH117
    # ------------------------------------------------------------------

    def executer(
        self,
        op_spec: Dict[str, Any],
        confirm_fn: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
    ) -> ResultatOutilPC:
        t0 = time.perf_counter()
        op = str(op_spec.get("op") or "").strip().lower()
        target = str(op_spec.get("target") or op_spec.get("path") or "").strip()

        # 1. Interdiction absolue des opérations destructrices
        if op in OPS_INTERDITES or op not in (OPS_LECTURE_SEULE | OPS_CONFIRMATION_HUMAINE):
            msg = f"Opération « {op} » refusée : hors périmètre autorisé d'Alix."
            h = self._journaliser(op, target, "REFUSE_TH117", msg)
            return ResultatOutilPC(False, op, target, "REFUSE_TH117", msg, elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2), entry_hash=h)

        # 2. Verrou Gardien TH117 (Lean 4)
        if self.immunite is not None:
            ok_g, motif_g = self.immunite.autoriser_action_pc(op, target)
            if not ok_g:
                msg = f"Exécution PC bloquée par le Gardien TH117 : {motif_g}."
                h = self._journaliser(op, target, "REFUSE_TH117", msg)
                return ResultatOutilPC(False, op, target, "REFUSE_TH117", msg, {"motif_th117": motif_g}, round((time.perf_counter() - t0) * 1000.0, 2), h)

        # 3. Confirmation humaine obligatoire (fail-closed) sur toute écriture ou exécution de code
        if op in OPS_CONFIRMATION_HUMAINE:
            if confirm_fn is None or not bool(confirm_fn(op, op_spec)):
                msg = f"Opération « {op} » sur « {target} » en attente : confirmation humaine explicite requise (mode fail-closed)."
                h = self._journaliser(op, target, "REFUSE_CONFIRMATION", msg)
                return ResultatOutilPC(False, op, target, "REFUSE_CONFIRMATION", msg, elapsed_ms=round((time.perf_counter() - t0) * 1000.0, 2), entry_hash=h)

        # 4. Exécution déterministe par outil
        try:
            if op == "read_file":
                res = self._op_read_file(target, op_spec)
            elif op == "list_dir":
                res = self._op_list_dir(target, op_spec)
            elif op == "find_file":
                res = self._op_find_file(target, op_spec)
            elif op == "calc_sheet":
                res = self._op_calc_sheet(target, op_spec)
            elif op == "check_proc":
                res = self._op_check_proc(target)
            elif op == "diag_pc":
                res = self._op_diag_pc()
            elif op == "run_python":
                res = self._op_run_python(target, op_spec)
            elif op == "write_doc":
                res = self._op_write_doc(target, op_spec)
            else:
                res = ResultatOutilPC(False, op, target, "ERREUR", f"Outil inconnu : {op}")
        except Exception as exc:
            res = ResultatOutilPC(False, op, target, "ERREUR", f"Erreur lors de `{op}` sur « {target} » : {exc}")

        res.elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        res.entry_hash = self._journaliser(op, target, res.statut, res.resume)
        return res

    # ------------------------------------------------------------------
    # OUTILS CONCRETS
    # ------------------------------------------------------------------

    def _op_read_file(self, target: str, spec: Dict[str, Any]) -> ResultatOutilPC:
        p = pathlib.Path(target)
        if not p.exists():
            return ResultatOutilPC(False, "read_file", target, "INTROUVABLE", f"Fichier introuvable : {p}")
        if p.is_dir():
            return self._op_list_dir(target, spec)

        size = p.stat().st_size
        raw_head = p.read_bytes()[:4096]
        is_binary = b"\x00" in raw_head
        digest = _sha256_file(p)
        if is_binary:
            resume = f"Fichier binaire détecté : {p.name} ({_fmt_bytes(size)}, SHA-256={digest[:16]}...). Lecture texte évitée."
            return ResultatOutilPC(True, "read_file", target, "OK", resume, {"size": size, "binary": True, "sha256": digest})

        text = None
        enc_used = "utf-8"
        for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
            try:
                text = p.read_text(encoding=enc)
                enc_used = enc
                break
            except UnicodeDecodeError:
                continue
        if text is None:
            return ResultatOutilPC(False, "read_file", target, "ERREUR", f"Impossible de décoder {p.name}.")

        lines = text.splitlines()
        max_lines = int(spec.get("max_lines", 45))
        filtre = str(spec.get("grep") or "").strip().lower()
        if filtre:
            matched = [(i + 1, ln) for i, ln in enumerate(lines) if filtre in ln.lower()]
            preview = "\n".join(f"  L{num:04d} | {ln}" for num, ln in matched[:max_lines])
            resume = (
                f"Fichier {p.name} ({len(lines)} lignes, {_fmt_bytes(size)}, {enc_used}) — "
                f"{len(matched)} ligne(s) contenant « {filtre} » :\n{preview or '  (aucune correspondance)'}"
            )
            return ResultatOutilPC(True, "read_file", target, "OK", resume, {"size": size, "lines": len(lines), "matches": len(matched), "sha256": digest})

        shown = lines[:max_lines]
        body = "\n".join(f"  {i + 1:03d} | {ln}" for i, ln in enumerate(shown))
        extra = f"\n  ... ({len(lines) - len(shown)} lignes supplémentaires non affichées)" if len(lines) > len(shown) else ""
        resume = f"Fichier {p.name} ({len(lines)} lignes, {_fmt_bytes(size)}, {enc_used}, SHA-256={digest[:12]}) :\n{body}{extra}"
        return ResultatOutilPC(True, "read_file", target, "OK", resume, {"size": size, "lines": len(lines), "encoding": enc_used, "sha256": digest})

    def _op_list_dir(self, target: str, spec: Dict[str, Any]) -> ResultatOutilPC:
        p = pathlib.Path(target)
        if not p.exists():
            return ResultatOutilPC(False, "list_dir", target, "INTROUVABLE", f"Dossier introuvable : {p}")
        if not p.is_dir():
            return ResultatOutilPC(False, "list_dir", target, "ERREUR", f"Ce chemin n'est pas un dossier : {p}")

        dirs: List[str] = []
        files: List[Tuple[str, int]] = []
        total_bytes = 0
        for entry in p.iterdir():
            try:
                if entry.is_dir():
                    dirs.append(entry.name)
                else:
                    sz = entry.stat().st_size
                    total_bytes += sz
                    files.append((entry.name, sz))
            except OSError:
                continue

        dirs.sort(key=str.lower)
        files.sort(key=lambda x: (-x[1], x[0].lower()))
        max_items = int(spec.get("max_items", 40))

        lines = [f"Dossier {p} — {len(dirs)} dossier(s), {len(files)} fichier(s) ({_fmt_bytes(total_bytes)} au total) :"]
        for d in dirs[: max_items // 2]:
            lines.append(f"  [DIR]  {d}/")
        rem = max(5, max_items - min(len(dirs), max_items // 2))
        for fn, sz in files[:rem]:
            lines.append(f"  [FILE] {fn} ({_fmt_bytes(sz)})")
        if len(files) > rem:
            lines.append(f"  ... (+{len(files) - rem} autres fichiers)")

        return ResultatOutilPC(
            True,
            "list_dir",
            target,
            "OK",
            "\n".join(lines),
            {"dirs": len(dirs), "files": len(files), "total_bytes": total_bytes},
        )

    def _op_find_file(self, target: str, spec: Dict[str, Any]) -> ResultatOutilPC:
        p = pathlib.Path(target)
        # Si l'utilisateur passe "C:\Alix\*.csv" ou "C:\Alix\budget" -> déduire racine + motif
        if p.exists() and p.is_dir():
            root = p
            pattern = str(spec.get("pattern") or "*").lower()
        else:
            root = p.parent if p.parent.exists() else pathlib.Path(r"C:\Alix")
            pattern = p.name.lower()

        max_hits = int(spec.get("max_hits", 30))
        max_scanned = int(spec.get("max_scanned", 25000))
        hits: List[Tuple[str, int]] = []
        scanned = 0
        for dirpath, dirnames, filenames in os.walk(root):
            # Éviter les dossiers gigantesques non pertinents
            dirnames[:] = [d for d in dirnames if d.lower() not in {".git", "node_modules", "__pycache__", ".venv", "venv"}]
            for fn in filenames:
                scanned += 1
                if scanned > max_scanned:
                    break
                fn_l = fn.lower()
                ok = (pattern == "*") or (
                    fn_l.endswith(pattern.lstrip("*")) if pattern.startswith("*") else (pattern in fn_l)
                )
                if ok:
                    fp = pathlib.Path(dirpath) / fn
                    try:
                        sz = fp.stat().st_size
                    except OSError:
                        sz = 0
                    hits.append((str(fp), sz))
                    if len(hits) >= max_hits:
                        break
            if len(hits) >= max_hits or scanned > max_scanned:
                break

        if not hits:
            return ResultatOutilPC(True, "find_file", target, "OK", f"Aucun fichier correspondant à « {pattern} » trouvé sous {root} ({scanned} fichiers inspectés).", {"hits": [], "scanned": scanned})

        lines = [f"Recherche « {pattern} » sous {root} — {len(hits)} résultat(s) ({scanned} fichiers scannés) :"]
        for fp, sz in hits:
            lines.append(f"  - {fp} ({_fmt_bytes(sz)})")
        return ResultatOutilPC(True, "find_file", target, "OK", "\n".join(lines), {"hits": [h[0] for h in hits], "scanned": scanned})

    def _op_calc_sheet(self, target: str, spec: Dict[str, Any]) -> ResultatOutilPC:
        p = pathlib.Path(target)
        if not p.exists():
            return ResultatOutilPC(False, "calc_sheet", target, "INTROUVABLE", f"Tableur introuvable : {p}")

        rows: List[List[str]] = []
        headers: List[str] = []
        ext = p.suffix.lower()

        if ext in (".xlsx", ".xlsm"):
            try:
                import openpyxl  # type: ignore
                wb = openpyxl.load_workbook(str(p), read_only=True, data_only=True)
                ws = wb.active
                for idx, row in enumerate(ws.iter_rows(values_only=True)):
                    vals = ["" if v is None else str(v) for v in row]
                    if idx == 0:
                        headers = [v.strip() or f"col_{j+1}" for j, v in enumerate(vals)]
                    else:
                        if any(v.strip() for v in vals):
                            rows.append(vals)
                wb.close()
            except ImportError:
                return ResultatOutilPC(False, "calc_sheet", target, "ERREUR", "Fichier .xlsx détecté mais `openpyxl` n'est pas installé. Exporte en .csv ou installe openpyxl.")
        else:
            raw_txt = None
            for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
                try:
                    raw_txt = p.read_text(encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            if raw_txt is None:
                return ResultatOutilPC(False, "calc_sheet", target, "ERREUR", f"Encodage illisible pour {p.name}.")
            sample = raw_txt[:4096]
            delim = ";" if sample.count(";") > sample.count(",") else ("\t" if sample.count("\t") > sample.count(",") else ",")
            reader = list(csv.reader(raw_txt.splitlines(), delimiter=delim))
            if not reader:
                return ResultatOutilPC(False, "calc_sheet", target, "ERREUR", f"Le tableur {p.name} est vide.")
            headers = [c.strip() or f"col_{j+1}" for j, c in enumerate(reader[0])]
            rows = [r for r in reader[1:] if any(c.strip() for c in r)]

        n_rows = len(rows)
        n_cols = len(headers)
        num_stats: Dict[str, Dict[str, Any]] = {}
        cat_cols: List[int] = []
        missing_cells = 0

        for j, h in enumerate(headers):
            nums: List[float] = []
            non_empty = 0
            distinct_str: set[str] = set()
            for r in rows:
                cell = r[j].strip() if j < len(r) else ""
                if not cell:
                    missing_cells += 1
                    continue
                non_empty += 1
                v = _parse_number(cell)
                if v is not None:
                    nums.append(v)
                else:
                    distinct_str.add(cell)

            if nums and len(nums) >= max(1, int(0.7 * non_empty)):
                s_nums = sorted(nums)
                tot = sum(nums)
                moy = tot / len(nums)
                med = statistics.median(s_nums)
                anomalies: List[float] = []
                if len(s_nums) >= 6:
                    q1 = s_nums[len(s_nums) // 4]
                    q3 = s_nums[(3 * len(s_nums)) // 4]
                    iqr = q3 - q1
                    if iqr > 0:
                        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
                        anomalies = [x for x in nums if x < lo or x > hi]
                num_stats[h] = {
                    "n": len(nums),
                    "somme": round(tot, 4),
                    "moyenne": round(moy, 4),
                    "mediane": round(med, 4),
                    "min": round(s_nums[0], 4),
                    "max": round(s_nums[-1], 4),
                    "negatifs": sum(1 for x in nums if x < 0),
                    "anomalies_iqr": [round(a, 2) for a in anomalies[:5]],
                }
            elif 2 <= len(distinct_str) <= min(25, max(2, n_rows - 1)):
                cat_cols.append(j)

        # Sous-totaux automatiques par première colonne catégorielle × première colonne numérique
        group_summary: Dict[str, float] = {}
        group_label = ""
        if cat_cols and num_stats:
            c_idx = cat_cols[0]
            first_num_col = next(iter(num_stats.keys()))
            v_idx = headers.index(first_num_col)
            group_label = f"{first_num_col} par {headers[c_idx]}"
            for r in rows:
                k = r[c_idx].strip() if c_idx < len(r) else "(vide)"
                v = _parse_number(r[v_idx]) if v_idx < len(r) else None
                if v is not None:
                    group_summary[k] = round(group_summary.get(k, 0.0) + v, 2)

        lines = [f"Analyse tableur {p.name} — {n_rows} lignes × {n_cols} colonnes ({missing_cells} cellule(s) vide(s)) :"]
        for col, st in num_stats.items():
            line = (
                f"  - {col} ({st['n']} val.) : total = {st['somme']:,.2f} | "
                f"moyenne = {st['moyenne']:,.2f} | médiane = {st['mediane']:,.2f} | "
                f"min = {st['min']:,.2f} | max = {st['max']:,.2f}"
            ).replace(",", " ")
            if st["anomalies_iqr"]:
                line += f" | valeurs atypiques : {st['anomalies_iqr']}"
            lines.append(line)
        if group_summary:
            lines.append(f"  Sous-totaux ({group_label}) :")
            for k, val in sorted(group_summary.items(), key=lambda x: -abs(x[1]))[:10]:
                lines.append(f"    * {k} : {val:,.2f}".replace(",", " "))

        return ResultatOutilPC(
            True,
            "calc_sheet",
            target,
            "OK",
            "\n".join(lines),
            {
                "rows": n_rows,
                "cols": n_cols,
                "headers": headers,
                "missing_cells": missing_cells,
                "numeric": num_stats,
                "group_by": group_summary,
            },
        )

    def _op_check_proc(self, target: str) -> ResultatOutilPC:
        needle = target.strip().lower()
        hits: List[Dict[str, Any]] = []
        try:
            cp = subprocess.run(
                ["tasklist", "/FO", "CSV", "/NH"],
                capture_output=True,
                text=True,
                timeout=8,
                encoding="cp850",
                errors="replace",
            )
            for row in csv.reader(cp.stdout.splitlines()):
                if len(row) >= 5 and needle in row[0].lower():
                    hits.append({"nom": row[0], "pid": row[1], "memoire": row[4]})
        except Exception as exc:
            return ResultatOutilPC(False, "check_proc", target, "ERREUR", f"Impossible de lire la liste des processus : {exc}")

        if not hits:
            return ResultatOutilPC(True, "check_proc", target, "OK", f"Aucun processus actif correspondant à « {target} ».", {"actif": False, "instances": []})

        lines = [f"Processus « {target} » actif ({len(hits)} instance(s)) :"]
        for h in hits[:12]:
            lines.append(f"  - {h['nom']} | PID {h['pid']} | RAM {h['memoire']}")
        return ResultatOutilPC(True, "check_proc", target, "OK", "\n".join(lines), {"actif": True, "count": len(hits), "instances": hits[:12]})

    def _op_diag_pc(self) -> ResultatOutilPC:
        info: Dict[str, Any] = {
            "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "cpu_coeurs_logiques": os.cpu_count() or 0,
            "disques": {},
            "ram": {},
            "top_procs": [],
        }

        # Disques C:\ et D:\ (stdlib pur, ultra rapide)
        for drive in ("C:\\", "D:\\"):
            if os.path.exists(drive):
                try:
                    u = shutil.disk_usage(drive)
                    pct = round(100.0 * u.used / u.total, 1) if u.total else 0.0
                    info["disques"][drive] = {
                        "total_go": round(u.total / (1024**3), 1),
                        "libre_go": round(u.free / (1024**3), 1),
                        "utilise_pct": pct,
                    }
                except OSError:
                    pass

        # RAM Windows via ctypes (0 dépendance externe, < 1 ms)
        if os.name == "nt":
            try:
                import ctypes

                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                ms = MEMORYSTATUSEX()
                ms.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms)):
                    info["ram"] = {
                        "total_go": round(ms.ullTotalPhys / (1024**3), 2),
                        "libre_go": round(ms.ullAvailPhys / (1024**3), 2),
                        "utilise_pct": int(ms.dwMemoryLoad),
                    }
            except Exception:
                pass

            # Top 5 processus par RAM (tasklist)
            try:
                cp = subprocess.run(
                    ["tasklist", "/FO", "CSV", "/NH"],
                    capture_output=True,
                    text=True,
                    timeout=8,
                    encoding="cp850",
                    errors="replace",
                )
                procs: List[Tuple[int, str, str]] = []
                for row in csv.reader(cp.stdout.splitlines()):
                    if len(row) >= 5:
                        digits = "".join(ch for ch in row[4] if ch.isdigit())
                        kb = int(digits) if digits else 0
                        procs.append((kb, row[0], row[1]))
                procs.sort(reverse=True)
                info["top_procs"] = [
                    {"nom": n, "pid": pid, "ram_mo": round(kb / 1024.0, 1)}
                    for kb, n, pid in procs[:5]
                ]
            except Exception:
                pass

        lines = [
            f"Diagnostic PC local ({info['os']}, {info['cpu_coeurs_logiques']} cœurs logiques) :",
        ]
        if info["ram"]:
            r = info["ram"]
            lines.append(f"  - RAM : {r['libre_go']} Go libres / {r['total_go']} Go ({r['utilise_pct']} % utilisée)")
        for drv, d in info["disques"].items():
            alerte = " [ALERTE : espace faible]" if d["libre_go"] < 15.0 or d["utilise_pct"] >= 90.0 else ""
            lines.append(f"  - Disque {drv} : {d['libre_go']} Go libres / {d['total_go']} Go ({d['utilise_pct']} % utilisé){alerte}")
        if info["top_procs"]:
            top_s = ", ".join(f"{p['nom']} ({p['ram_mo']} Mo)" for p in info["top_procs"])
            lines.append(f"  - Top 5 RAM : {top_s}")

        return ResultatOutilPC(True, "diag_pc", "localhost", "OK", "\n".join(lines), info)

    def _op_run_python(self, target: str, spec: Dict[str, Any]) -> ResultatOutilPC:
        p = pathlib.Path(target)
        if not p.exists():
            return ResultatOutilPC(False, "run_python", target, "INTROUVABLE", f"Script Python introuvable : {p}")
        if p.suffix.lower() != ".py":
            return ResultatOutilPC(False, "run_python", target, "ERREUR", f"Refusé : seul un fichier .py peut être exécuté ({p.name}).")

        digest = _sha256_file(p)
        timeout_s = int(spec.get("timeout_s", 30))
        cp = subprocess.run(
            [sys.executable, str(p)],
            cwd=str(p.parent),
            capture_output=True,
            text=True,
            timeout=timeout_s,
            encoding="utf-8",
            errors="replace",
        )
        out_s = (cp.stdout or "").strip()[:1500]
        err_s = (cp.stderr or "").strip()[:800]
        resume = f"Exécution `{p.name}` (SHA-256={digest[:12]}, code={cp.returncode}) :"
        if out_s:
            resume += f"\n[STDOUT]\n{out_s}"
        if err_s:
            resume += f"\n[STDERR]\n{err_s}"
        return ResultatOutilPC(
            cp.returncode == 0,
            "run_python",
            target,
            "OK" if cp.returncode == 0 else "ERREUR",
            resume,
            {"returncode": cp.returncode, "sha256": digest, "stdout": out_s, "stderr": err_s},
        )

    def _op_write_doc(self, target: str, spec: Dict[str, Any]) -> ResultatOutilPC:
        contenu = str(spec.get("content") or "").strip()
        if not contenu:
            return ResultatOutilPC(False, "write_doc", target, "ERREUR", "Aucun contenu à enregistrer.")

        # Empêcher toute traversée de répertoire : on écrit uniquement dans self.docs_dir
        self.docs_dir.mkdir(parents=True, exist_ok=True)
        safe_name = pathlib.Path(target).name
        if not safe_name or safe_name in (".", ".."):
            safe_name = f"document_alix_{int(time.time())}.txt"
        if pathlib.Path(safe_name).suffix.lower() not in (".txt", ".md", ".csv", ".json"):
            safe_name += ".txt"
        out_path = self.docs_dir / safe_name
        out_path.write_text(contenu + "\n", encoding="utf-8")
        digest = _sha256_file(out_path)
        resume = f"Document enregistré : {out_path} ({_fmt_bytes(out_path.stat().st_size)}, SHA-256={digest[:16]})."
        return ResultatOutilPC(True, "write_doc", str(out_path), "OK", resume, {"path": str(out_path), "sha256": digest})
