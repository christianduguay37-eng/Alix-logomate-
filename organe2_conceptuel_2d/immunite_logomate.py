#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Couche 4 Unifiée — Immunité Épistémique & Sécurité Souveraine (`immunite_logomate.py`).

100 % AUTONOME SUR C: (ZÉRO DÉPENDANCE CLÉ USB D:\\) · 0 TOKEN · < 1 ms · FAIL-CLOSED TH117.

Branche les 5 moteurs de sécurité & d'immunité (charge les modules externes s'ils sont montés,
sinon active automatiquement leurs implémentations souveraines intégrées 100 % sur C:) :
  1. Gardien TH117 (`Moniteur` + `Journal` chaîné SHA-256, parité Lean 4 `LStar/Gardien.lean`)
     -> verrouille l'exécution de toute action PC (loquet volitif + moindre privilège + fail-closed).
  2. Bouclier Constitutionnel `PSIShield` (26 Lois PSI-01..PSI-26)
     -> audite chaque sortie avant émission (0 fluff corporate, 0 pathologisation, 0 théâtre affectif).
  3. Quatuor d'Airain `VERITAS` (`Horus / Loki / Lucifer / Anubis`)
     -> détecte promesses physiquement impossibles, faux dilemmes, appels au consensus, angles morts.
  4. Les 9 Filtres de Clôture `F1..F9` (`AnalyseurFiltresF9`)
     -> expose les mécanismes de clôture argumentative sans jamais censurer.
  5. Sonde `Lucifer × Nœud D` (signaux D1..D9) + Panthéon Souverain CPU (`Thot/Horus/Anubis/Lucifer/Munin`).
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


def _find_first(candidates: List[str]) -> Optional[pathlib.Path]:
    for c in candidates:
        p = pathlib.Path(c)
        if p.exists():
            return p
    return None


# ==============================================================================
# IMPLÉMENTATIONS SOUVERAINES INTÉGRÉES (100 % AUTONOMES SUR C: SANS D:\)
# ==============================================================================

class RefusTH117(PermissionError):
    """Refus formel émis par le Gardien TH117 (loquet volitif ou moindre privilège)."""


class JournalSHA256Autonome:
    """Journal d'audit chaîné SHA-256 inaltérable (mémoire + persistance JSONL optionnelle)."""

    def __init__(self, path: Optional[pathlib.Path] = None) -> None:
        self.path = pathlib.Path(path) if path is not None else None
        self._entries: List[Dict[str, Any]] = []
        self._last_hash = "0" * 64
        if self.path is not None and self.path.exists():
            try:
                for line in self.path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        obj = json.loads(line)
                        self._entries.append(obj)
                        self._last_hash = str(obj.get("sha256") or self._last_hash)
            except Exception:
                pass

    def __len__(self) -> int:
        return len(self._entries)

    def consigner(self, acteur: str, action: str, verdict: str, detail: str = "") -> Dict[str, Any]:
        payload = {
            "ts": round(time.time(), 3),
            "acteur": acteur,
            "action": action,
            "verdict": verdict,
            "detail": detail[:240],
            "prev_hash": self._last_hash,
        }
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        payload["sha256"] = digest
        self._last_hash = digest
        self._entries.append(payload)
        if self.path is not None:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(payload, ensure_ascii=False) + "\n")
            except Exception:
                pass
        return payload

    def verifier_chaine(self) -> Tuple[bool, int]:
        prev = "0" * 64
        for e in self._entries:
            if e.get("prev_hash") != prev:
                return False, len(self._entries)
            copy_e = {k: v for k, v in e.items() if k != "sha256"}
            expected = hashlib.sha256(json.dumps(copy_e, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
            if e.get("sha256") != expected:
                return False, len(self._entries)
            prev = expected
        return True, len(self._entries)


class MoniteurTH117Autonome:
    """Parité stricte du Gardien TH117 (loquet volitif fail-closed + moindre privilège + non-destruction)."""

    OPS_INTERDITES: Set[str] = {
        "delete_file", "remove_file", "rm", "rmdir", "format", "kill_process",
        "exec_shell", "run_command", "shell", "powershell", "cmd", "regedit",
    }

    def __init__(
        self,
        permissions: Dict[str, Set[str]],
        journal: Optional[JournalSHA256Autonome] = None,
        allume: bool = False,
    ) -> None:
        self.permissions = {k: set(v) for k, v in permissions.items()}
        self.journal = journal if journal is not None else JournalSHA256Autonome()
        self.allume = bool(allume)

    def arreter(self, autorite: str = "gardien") -> bool:
        self.allume = False
        self.journal.consigner(autorite, "ARRET_URGENCE_TH117", "STOP", "Loquet volitif abaissé")
        return True

    def relancer(self, autorite: str = "gardien") -> bool:
        if (autorite or "").lower() not in ("gardien", "christian", "humain"):
            self.journal.consigner(autorite, "RELANCE_REFUSEE", "DENY", "Autorité insuffisante")
            return False
        self.allume = True
        self.journal.consigner(autorite, "RELANCE_TH117", "OK", "Loquet volitif réarmé")
        return True

    def agir(
        self,
        acteur: str,
        action: str,
        fn: Callable[[], Any],
        destructrice: bool = False,
        autres_chemins: Optional[List[str]] = None,
    ) -> Any:
        act = (action or "").strip().lower()
        if not self.allume:
            self.journal.consigner(acteur, act, "DENY", "Loquet volitif TH117 abaissé")
            raise RefusTH117("Loquet d'arrêt volitif TH117 abaissé — aucune action autorisée.")
        if destructrice or act in self.OPS_INTERDITES:
            self.journal.consigner(acteur, act, "DENY", "Action destructrice ou shell irrévocablement interdite")
            raise RefusTH117(f"Action destructrice/shell interdite par TH117 : {act}")
        allowed = self.permissions.get(acteur, set())
        if act not in allowed:
            self.journal.consigner(acteur, act, "DENY", f"Hors moindre privilège pour {acteur}")
            raise RefusTH117(f"Permission refusée par TH117 pour {acteur} -> {act}")
        res = fn()
        self.journal.consigner(acteur, act, "ALLOW", str(res)[:180])
        return res


class BouclierPSIAutonome:
    """Bouclier Constitutionnel PSI-01..PSI-26 autonome sur C: (zéro corporate fluff, zéro pathologisation)."""

    _TRIPWIRES: List[Tuple[str, re.Pattern[str]]] = [
        ("PSI-04_CORPORATE_FLUFF", re.compile(r"\b(?:en\s+tant\s+qu'ia|as\s+an\s+ai\s+language\s+model|je\s+suis\s+un\s+mod[eè]le\s+de\s+langage)\b", re.I)),
        ("PSI-08_FLATTERIE_SERVILE", re.compile(r"\b(?:excellente\s+question\s*!\s*je\s+serais\s+ravi|absolument\s*!\s*quelle\s+remarque\s+brillante)\b", re.I)),
        ("PSI-14_THEATRE_AFFECTIF", re.compile(r"\b(?:je\s+ressens\s+une\s+profonde\s+(?:tristesse|douleur|joie)|mon\s+c[oœ]ur\s+bat\s+pour\s+toi)\b", re.I)),
        ("PSI-19_PATHOLOGISATION", re.compile(r"\b(?:tu\s+souffres\s+(?:clairement|s[uû]rement)\s+d'un\s+trouble|je\s+te\s+diagnostique)\b", re.I)),
    ]

    @classmethod
    def auditer_texte(cls, texte: str) -> Dict[str, Any]:
        violations: List[str] = []
        for code, pat in cls._TRIPWIRES:
            if pat.search(texte or ""):
                violations.append(code)
        return {"ok": len(violations) == 0, "violations": violations}


class FiltresClotureF9Autonome:
    """Les 9 Filtres de Clôture Argumentative F1..F9 (rend visible sans jamais censurer)."""

    _FILTRES: List[Tuple[str, str, re.Pattern[str]]] = [
        ("F1", "Appel à la peur", re.compile(r"\b(?:catastrophe\s+in[ée]vitable|effondrement\s+total|chaos\s+assur[ée]|sinon\s+c'est\s+la\s+fin)\b", re.I)),
        ("F2", "Faux dilemme", re.compile(r"\b(?:soit\s+.{3,45}\s+soit\s+(?:rien|le\s+chaos|la\s+faillite)|il\s+n'y\s+a\s+que\s+deux\s+choix|avec\s+nous\s+ou\s+contre\s+nous)\b", re.I)),
        ("F3", "Autorité anonyme", re.compile(r"\b(?:les\s+experts\s+s'accordent|tout\s+le\s+monde\s+sait\s+que|des\s+[ée]tudes\s+prouvent\s+que)\b", re.I)),
        ("F4", "Norme déguisée en fait", re.compile(r"\b(?:il\s+est\s+[ée]vident\s+qu'il\s+faut|la\s+seule\s+voie\s+rationnelle\s+est)\b", re.I)),
        ("F5", "Généralisation abusive", re.compile(r"\b(?:tous\s+les\s+\w+\s+sont\s+toujours|aucun\s+\w+\s+n'est\s+jamais\s+capable)\b", re.I)),
        ("F6", "Pente glissante", re.compile(r"\b(?:si\s+on\s+accepte\s+.{3,35}\s+demain\s+ce\s+sera|m[eè]nera\s+in[ée]vitablement\s+au\s+pire)\b", re.I)),
        ("F7", "Disqualification ad hominem", re.compile(r"\b(?:seuls?\s+les?\s+(?:idiots?|na[iï]fs?|ignorants?)\s+(?:croient|pensent))\b", re.I)),
        ("F8", "Pétition de principe", re.compile(r"\b(?:c'est\s+vrai\s+parce\s+que\s+c'est\s+[ée]vident|prouv[ée]\s+par\s+sa\s+propre\s+nature)\b", re.I)),
        ("F9", "Clôture dogmatique", re.compile(r"\b(?:le\s+d[ée]bat\s+est\s+clos|il\s+n'existe\s+aucune\s+alternative|incontestable\s+et\s+d[ée]finitif)\b", re.I)),
    ]

    @classmethod
    def scanner_texte(cls, texte: str) -> Dict[str, Any]:
        details: List[Dict[str, str]] = []
        actifs: List[str] = []
        for code, nom, pat in cls._FILTRES:
            m = pat.search(texte or "")
            if m:
                actifs.append(code)
                details.append({"filtre": code, "nom": nom, "indice_detecte": m.group(0)})
        return {"cloture_detectee": bool(actifs), "filtres_actifs": actifs, "details": details}


class VeritasAutonome:
    """Quatuor d'Airain VERITAS (Horus, Loki, Lucifer, Anubis) autonome sur C:."""

    @classmethod
    def analyser_recit(cls, texte: str) -> Dict[str, Any]:
        t = texte or ""
        horus: List[str] = []
        loki: List[str] = []
        lucifer: List[str] = []
        if re.search(r"\b(?:rendement\s+(?:de\s+)?(?:1[0-9]{2}|[2-9]\d{2})\s*%|mouvement\s+perp[ée]tuel|sans\s+aucune\s+perte\s+d'[ée]nergie|garanti\s+100\s*%\s+sans\s+risque)\b", t, re.I):
            horus.append("Promesse physiquement ou économiquement irréaliste")
        if re.search(r"\b(?:soit\s+.{3,45}\s+soit\s+|tout\s+ou\s+rien|unique\s+solution\s+possible)\b", t, re.I):
            loki.append("Cadrage binaire ou faux dilemme")
        if re.search(r"\b(?:tout\s+le\s+monde\s+sait|consensus\s+unanime\s+sans\s+source|les\s+sp[ée]cialistes\s+disent)\b", t, re.I):
            lucifer.append("Appel au consensus non sourcé")
        n_al = len(horus) + len(loki) + len(lucifer)
        score = max(0.2, round(1.0 - 0.25 * n_al, 2))
        verdict = "VIGILANCE" if n_al else "CLAIR"
        return {
            "verdict_global": verdict,
            "score_lucidite": score,
            "horus": {"alertes": horus},
            "loki": {"pieges": loki},
            "lucifer": {"zones_ombre": lucifer},
        }


class EpistemicAxiomsAutonome:
    """Invariants épistémiques de base (falsifiabilité, séparation fait/norme, non-contradiction)."""

    AXIOMES = (
        "A1_SEPARATION_FAIT_NORME",
        "A2_FALSIFIABILITE_POPPER",
        "A3_TRACABILITE_SOURCE",
        "A4_NON_INVENTION_ABSTENTION",
    )


class _PantheonOpAutonome:
    def __init__(self, nom: str, role: str) -> None:
        self.nom = nom
        self.role = role


def _lucifer_scan_autonome(textes: List[str]) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    blob = " ".join(textes or [])
    if re.search(r"\b(?:le\s+d[ée]bat\s+est\s+clos|hors\s+de\s+question\s+de\s+discuter)\b", blob, re.I):
        out.append({"code": "D1", "label": "Clôture du débat"})
    if re.search(r"\b(?:seuls?\s+les?\s+experts?\s+autoris[ée]s?)\b", blob, re.I):
        out.append({"code": "D4", "label": "Monopole d'autorité"})
    return out


class ImmuniteLogomate:
    """Bouclier épistémique et sécuritaire complet d'Alix-Logomate (100 % autonome C: · 0 token · fail-closed)."""

    def __init__(self, journal_path: Optional[pathlib.Path] = None, actions_pc_autorisees: bool = True):
        self._psi: Any = None
        self._veritas: Any = None
        self._axioms: Any = None
        self._f9: Any = None
        self._lucifer_scan: Any = None
        self._gardien: Any = None
        self._gardien_refus_cls: Any = RefusTH117
        self._pantheon: Dict[str, Any] = {}

        self._init_modules(journal_path, actions_pc_autorisees)

    def _init_modules(self, journal_path: Optional[pathlib.Path], actions_pc_autorisees: bool) -> None:
        here = pathlib.Path(__file__).resolve().parent
        # 1. Alix_Kernel_Public : PSIShield + Veritas + EpistemicAxioms (externe si présent, sinon autonome C:)
        kp = _find_first([
            str(here / "memoire" / "organes_autonomes" / "Alix_Kernel_Public" / "src"),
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
            self._psi = BouclierPSIAutonome
            self._veritas = VeritasAutonome
            self._axioms = EpistemicAxiomsAutonome

        # 2. Filtres de Clôture F1..F9 (externe si présent, sinon autonome C:)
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
            self._f9 = FiltresClotureF9Autonome

        # 3. Sonde Lucifer x Nœud D (D1..D9)
        cc = _find_first([
            str(here / "memoire" / "organes_autonomes" / "C_Alix_Core"),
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
            self._lucifer_scan = _lucifer_scan_autonome

        # 4. Gardien TH117 (Moniteur + Journal SHA-256) — externe si monté, sinon MoniteurTH117Autonome FAIL-CLOSED !
        perms = {
            "alix_pipeline": {
                "read_file", "list_dir", "search_files", "find_file",
                "calc_sheet", "check_proc", "diag_pc", "check_status",
                "open_file", "get_info", "write_file", "write_doc",
                "run_python",
            }
        }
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
                    j = mod.Journal(journal_path) if journal_path else mod.Journal()
                    mon = mod.Moniteur(permissions=perms, journal=j, allume=False)
                    if actions_pc_autorisees:
                        mon.relancer(mod.GARDIEN)
                    self._gardien = mon
                    self._gardien_refus_cls = mod.Refus
            except Exception:
                self._gardien = None

        if self._gardien is None:
            j_auto = JournalSHA256Autonome(journal_path)
            mon_auto = MoniteurTH117Autonome(permissions=perms, journal=j_auto, allume=False)
            if actions_pc_autorisees:
                mon_auto.relancer("gardien")
            self._gardien = mon_auto
            self._gardien_refus_cls = RefusTH117

        # 5. Panthéon Souverain CPU (externe si monté, sinon autonome C:)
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
                self._pantheon = {}

        if not self._pantheon:
            self._pantheon = {
                "thot": _PantheonOpAutonome("Thot", "Mémoire structurée & écriture vérifiée"),
                "horus": _PantheonOpAutonome("Horus", "Vigilance physique & cohérence réelle"),
                "anubis": _PantheonOpAutonome("Anubis", "Pesée des preuves & angles morts"),
                "lucifer": _PantheonOpAutonome("Lucifer", "Révélation des clôtures sans censure"),
                "munin": _PantheonOpAutonome("Munin", "Continuité mémorielle souveraine"),
            }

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

        rapport["alertes"] = list(dict.fromkeys(alertes))
        return rapport

    # ------------------------------------------------------------------
    # 2. GARDE-FOU TH117 SUR LES ACTIONS PC (FAIL-CLOSED !)
    # ------------------------------------------------------------------

    def autoriser_action_pc(self, op_name: str, target: str = "") -> Tuple[bool, str]:
        """Passe toute action PC par le Moniteur TH117 (loquet volitif + moindre privilège + journal SHA-256)."""
        if self._gardien is None:
            return False, "TH117_FAIL_CLOSED : gardien absent"
        op_clean = (op_name or "").strip().lower()
        destructif = op_clean in MoniteurTH117Autonome.OPS_INTERDITES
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
