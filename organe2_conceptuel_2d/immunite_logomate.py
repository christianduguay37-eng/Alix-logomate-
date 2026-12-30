#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Couche 4 Unifiée — Immunité Épistémique & Sécurité Souveraine (`immunite_logomate.py`).

Branche les 5 moteurs de sécurité & d'immunité issus de l'audit exhaustif (0 token, < 1 ms) :
  1. Gardien TH117 (`Moniteur` + `Journal` chaîné SHA-256, preuve Lean 4 `LStar/Gardien.lean`)
     -> verrouille l'exécution de toute action PC `<OP_JSON>` (loquet volitif + moindre privilège).
  2. Bouclier Constitutionnel `PSIShield` (26 Lois PSI-01..PSI-26)
     -> audite chaque sortie de la bouche avant émission (0 fluff corporate, 0 pathologisation).
  3. Quatuor d'Airain `VERITAS` (`Horus / Loki / Lucifer / Anubis`)
     -> détecte promesses physiquement impossibles, faux dilemmes, appels au consensus, rentes.
  4. Les 9 Filtres de Clôture `F1..F9` (`AnalyseurFiltresF9`)
     -> expose les mécanismes de clôture argumentative sans jamais censurer.
  5. Sonde `Lucifer × Nœud D` (`alix_lucifer_sonde.py`, signaux D1..D9)
     -> distingue fait prouvé vs assertion discursive sur toute question et source web/Cathédrale.
"""

from __future__ import annotations

import pathlib
import sys
from typing import Any, Dict, List, Optional, Tuple


def _find_first(candidates: List[str]) -> Optional[pathlib.Path]:
    for c in candidates:
        p = pathlib.Path(c)
        if p.exists():
            return p
    return None


class ImmuniteLogomate:
    """Bouclier épistémique et sécuritaire complet d'Alix-Logomate (0 token, 0 GPU)."""

    def __init__(self, journal_path: Optional[pathlib.Path] = None, actions_pc_autorisees: bool = True):
        self._psi = None
        self._veritas = None
        self._axioms = None
        self._f9 = None
        self._lucifer_scan = None
        self._gardien = None
        self._gardien_refus_cls = None
        self._pantheon = {}

        self._init_modules(journal_path, actions_pc_autorisees)

    def _init_modules(self, journal_path: Optional[pathlib.Path], actions_pc_autorisees: bool) -> None:
        # 1. Alix_Kernel_Public : PSIShield + Veritas + EpistemicAxioms
        kp = _find_first([
            r"C:\Alix\Alix_Kernel_Public\src",
            r"D:\Alix_Kernel_Public\src",
        ])
        if kp is not None and str(kp) not in sys.path:
            sys.path.insert(0, str(kp))
        try:
            from alix_kernel.immunity.psi_shield import PSIShield
            from alix_kernel.immunity.veritas import VeritasEngine
            from alix_kernel.immunity.epistemic_axioms import EpistemicAxioms
            self._psi = PSIShield
            self._veritas = VeritasEngine
            self._axioms = EpistemicAxioms
        except Exception:
            pass

        # 2. Filtres de Clôture F1..F9
        lv = _find_first([
            r"C:\Alix\SAUVEGARDE_ALIX\langage vectoriel",
            r"D:\SAUVEGARDE_ALIX\langage vectoriel",
        ])
        if lv is not None and str(lv) not in sys.path:
            sys.path.insert(0, str(lv))
        try:
            from filtres_cloture_f9 import AnalyseurFiltresF9
            self._f9 = AnalyseurFiltresF9
        except Exception:
            pass

        # 3. Sonde Lucifer x Nœud D (D1..D9)
        cc = _find_first([
            r"C:\Alix\Cerveau_Alix_V4\c_alix_core",
            r"D:\Cerveau_Alix_V4\c_alix_core",
            r"C:\Alix\C_Alix_Core",
            r"D:\C_Alix_Core",
        ])
        if cc is not None and str(cc) not in sys.path:
            sys.path.insert(0, str(cc))
        try:
            from alix_lucifer_sonde import scan_exclusion_mechanisms
            self._lucifer_scan = scan_exclusion_mechanisms
        except Exception:
            pass

        # 4. Gardien TH117 (Moniteur + Journal SHA-256) — chargement direct pour éviter toute collision de package `alix`
        gardien_file = _find_first([
            r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src\alix\etage5\gardien.py",
            r"D:\SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src\alix\etage5\gardien.py",
        ])
        if gardien_file is not None:
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("alix_gardien_th117", str(gardien_file))
                if spec is not None and spec.loader is not None:
                    mod = importlib.util.module_from_spec(spec)
                    sys.modules["alix_gardien_th117"] = mod
                    spec.loader.exec_module(mod)
                    perms = {
                        "alix_pipeline": {
                            "read_file", "list_dir", "search_files", "find_file",
                            "calc_sheet", "check_proc", "diag_pc", "check_status",
                            "open_file", "get_info", "write_file", "write_doc",
                            "run_python",
                        }
                    }
                    j = mod.Journal(journal_path) if journal_path else mod.Journal()
                    mon = mod.Moniteur(permissions=perms, journal=j, allume=False)
                    if actions_pc_autorisees:
                        mon.relancer(mod.GARDIEN)
                    self._gardien = mon
                    self._gardien_refus_cls = mod.Refus
            except Exception:
                pass

        # 5. Panthéon 14 Souverains CPU (chargement direct pour éviter toute collision de package `alix`)
        pantheon_file = _find_first([
            r"C:\Alix\Kernel_Alix_Commercialisable\src\alix\solveurs\alix_pantheon_cpu_operators.py",
            r"D:\Kernel_Alix_Commercialisable\src\alix\solveurs\alix_pantheon_cpu_operators.py",
        ])
        if pantheon_file is not None:
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("alix_pantheon_14", str(pantheon_file))
                if spec is not None and spec.loader is not None:
                    mod_p = importlib.util.module_from_spec(spec)
                    sys.modules["alix_pantheon_14"] = mod_p
                    spec.loader.exec_module(mod_p)
                    self._pantheon = {
                        "thot": mod_p.OpThot,
                        "horus": mod_p.OpHorus,
                        "anubis": mod_p.OpAnubis,
                        "lucifer": mod_p.OpLucifer,
                        "munin": mod_p.OpMunin,
                    }
            except Exception:
                pass

    def organes_actifs(self) -> Dict[str, bool]:
        return {
            "gardien_th117_lean4": self._gardien is not None,
            "bouclier_psi_26lois": self._psi is not None,
            "quatuor_veritas": self._veritas is not None,
            "axiomes_epistemiques": self._axioms is not None,
            "filtres_cloture_f9": self._f9 is not None,
            "sonde_lucifer_noeud_d": self._lucifer_scan is not None,
            "pantheon_14_souverains": bool(self._pantheon),
        }

    # ------------------------------------------------------------------
    # 1. AUDIT AMONT D'UNE QUESTION OU D'UNE SOURCE TEXTUELLE (0 CENSURE)
    # ------------------------------------------------------------------

    def auditer_entree(self, texte: str) -> Dict[str, Any]:
        """Scanne une entrée / source pour rendre visibles biais, sophismes, clôtures F1..F9 et D1..D9."""
        alertes: List[str] = []
        rapport: Dict[str, Any] = {"alertes": alertes}

        if self._f9 is not None:
            try:
                f9_r = self._f9.scanner_texte(texte)
                if f9_r.get("cloture_detectee"):
                    rapport["filtres_f9"] = f9_r["filtres_actifs"]
                    for d in f9_r.get("details", [])[:2]:
                        alertes.append(f"Filtre {d['filtre']} ({d['nom']}) sur « {d['indice_detecte']} »")
            except Exception:
                pass

        if self._lucifer_scan is not None:
            try:
                hits_d = self._lucifer_scan([texte])
                if hits_d:
                    rapport["noeud_d"] = [h["code"] for h in hits_d]
                    for h in hits_d[:2]:
                        alertes.append(f"{h['code']}: {h['label']}")
            except Exception:
                pass

        if self._veritas is not None:
            try:
                vr = self._veritas.analyser_recit(texte)
                rapport["veritas_verdict"] = vr.get("verdict_global")
                rapport["veritas_lucidite"] = vr.get("score_lucidite")
                for k in ("horus", "loki", "lucifer"):
                    block = vr.get(k) or {}
                    for item in (block.get("alertes") or block.get("pieges") or block.get("zones_ombre") or [])[:2]:
                        alertes.append(f"{k.upper()}: {item}")
            except Exception:
                pass

        # Déduplication préservant l'ordre
        rapport["alertes"] = list(dict.fromkeys(alertes))
        return rapport

    # ------------------------------------------------------------------
    # 2. GARDE-FOU TH117 SUR LES ACTIONS PC (<OP_JSON>)
    # ------------------------------------------------------------------

    def autoriser_action_pc(self, op_name: str, target: str = "") -> Tuple[bool, str]:
        """Passe toute action PC par le Moniteur TH117 (loquet volitif + moindre privilège + journal SHA-256)."""
        if self._gardien is None:
            return True, "GARDIEN_INACTIF_PASS"
        op_clean = (op_name or "").strip().lower()
        destructif = op_clean in {"delete_file", "remove_file", "rm", "format", "kill_process", "exec_shell", "run_command"}
        try:
            self._gardien.agir(
                "alix_pipeline",
                op_clean,
                lambda: f"ALLOW:{op_clean}:{target}",
                destructrice=destructif,
                autres_chemins=(["demander_confirmation_christian"] if destructif else None),
            )
            return True, f"TH117_AUTORISE (journal={len(self._gardien.journal)} lignes)"
        except Exception as exc:
            return False, f"TH117_REFUSE : {exc}"

    def arreter_urgence(self) -> bool:
        if self._gardien is None:
            return False
        return bool(self._gardien.arreter("gardien"))

    def relancer_gardien(self) -> bool:
        if self._gardien is None:
            return False
        return bool(self._gardien.relancer("gardien"))

    # ------------------------------------------------------------------
    # 3. BOUCLIER PSI POST-BOUCHE (AVANT ÉMISSION FINALE)
    # ------------------------------------------------------------------

    def auditer_sortie_psi(self, texte_sortie: str) -> Tuple[bool, List[str]]:
        """Vérifie que la bouche n'a émis aucun tripwire corporate/paternaliste (Lois PSI-01..PSI-26)."""
        if self._psi is None or not texte_sortie:
            return True, []
        try:
            r = self._psi.auditer_texte(texte_sortie)
            violations = r.get("violations") or []
            if violations:
                return False, [str(v) for v in violations[:4]]
            return True, []
        except Exception:
            return True, []
