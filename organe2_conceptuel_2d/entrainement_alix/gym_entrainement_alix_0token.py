#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moteur d'Entraînement & d'Acquisition de Capacités 0-Token pour Alix (`gym_entrainement_alix_0token.py`).

100 % ZÉRO TOKEN · 0 GPU · 0 OUBLI CATASTROPHIQUE · 100 % C: · ZÉRO PAR-CŒUR `(Q, R)`.

Conçu pour entraîner Alix de façon chirurgicale sur de NOUVELLES connaissances ET de NOUVELLES capacités :
  - Tiroir 1 (`SAVOIR_2D`)          : grave un nouveau concept 2D CDDI (+ pièges M- + liens) dans le substrat `.mmap`.
  - Tiroir 2 (`PLAYBOOK_OR`)        : grave un nouveau savoir-faire étape par étape dans `MemoireProceduraleMmap` + `.jsonl`.
  - Tiroir 3 (`CAPACITE_DYNAMIQUE`) : apprend une nouvelle capacité exécutable (`REGLE_DIAGNOSTIC`, `CALCULATEUR_FORMULE`, `GABARIT_PARAMETRE`) sans modifier le code Python !
  - Tiroir 4 (`REGLE_ISA_M6`)       : ajoute une règle structurelle M1/M2/M3 via `BoucleAutoExtension4Tiroirs` (persistant en ledger `.jsonl`).
  - Tiroir 5 (`ANTI_OUBLI`)         : chaque leçon génère un test de non-régression permanent (`tests_non_regression.jsonl`) rejoué pour garantir 0 oubli catastrophique.

Inclut aussi :
  - `diagnostiquer_batterie()` : banc aveugle automatique classant chaque faiblesse dans le bon tiroir.
  - `executer_demande_conversation()` : pilotable en français naturel dans le chat d'Alix !
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import pathlib
import re
import sys
import time
from typing import Any, Dict, List, Optional, Sequence

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal, norm_ascii
from .registre_capacites_dynamiques import (
    CapaciteDynamique,
    RegistreCapacitesDynamiques,
    _make_cid,
)

DEFAULT_TRAIN_DIR = _ORGANE2 / "memoire_entrainement"


@dataclasses.dataclass
class TestNonRegression:
    tid: str
    tiroir: str
    question: str
    attendu_contient: List[str] = dataclasses.field(default_factory=list)
    interdit_contient: List[str] = dataclasses.field(default_factory=list)
    statut_attendu: str = ""          # ex. "PROUVE", "REFUTE", "ABSTENTION" (optionnel)
    organe_attendu: str = ""          # sous-chaîne optionnelle d'organe_source
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "TestNonRegression":
        return cls(
            tid=str(d.get("tid") or ""),
            tiroir=str(d.get("tiroir") or "GENERAL"),
            question=str(d.get("question") or ""),
            attendu_contient=[str(x) for x in (d.get("attendu_contient") or [])],
            interdit_contient=[str(x) for x in (d.get("interdit_contient") or [])],
            statut_attendu=str(d.get("statut_attendu") or ""),
            organe_attendu=str(d.get("organe_attendu") or ""),
            description=str(d.get("description") or ""),
        )


def _make_tid(tiroir: str, question: str) -> str:
    h = hashlib.sha256(f"{tiroir}|{norm_ascii(question)}".encode("utf-8")).hexdigest()[:10]
    return f"NR_{h}"


class MoteurEntrainementAlix0Token:
    """Gym d'entraînement souverain 5-Tiroirs + boucle anti-oubli catastrophique."""

    def __init__(self, store_dir: pathlib.Path | str = DEFAULT_TRAIN_DIR) -> None:
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.registre_capacites = RegistreCapacitesDynamiques(self.store_dir / "capacites_dynamiques.jsonl")
        self.m6_ledger_path = self.store_dir / "m6_ledger.jsonl"
        self.tests_path = self.store_dir / "tests_non_regression.jsonl"
        self.journal_path = self.store_dir / "journal_sessions.jsonl"
        self._tests: Dict[str, TestNonRegression] = {}
        self._controleur_moisson: Any = None
        self._charger_tests()

    def attacher_controleur_moisson(self, controleur: Any) -> None:
        """Branche le contrôleur coopératif live (depuis `serveur_simple.py`) pour piloter la moisson depuis le chat."""
        self._controleur_moisson = controleur

    # ------------------------------------------------------------------
    # PERSISTANCE DES TESTS ANTI-OUBLI & JOURNAL D'ENTRAÎNEMENT
    # ------------------------------------------------------------------

    def _charger_tests(self) -> None:
        self._tests.clear()
        if not self.tests_path.exists():
            return
        for line in self.tests_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                t = TestNonRegression.from_dict(json.loads(line))
                if t.tid and t.question:
                    self._tests[t.tid] = t
            except Exception:
                continue

    def _sauvegarder_tests(self) -> None:
        lines = [json.dumps(t.to_dict(), ensure_ascii=False, sort_keys=True) for t in sorted(self._tests.values(), key=lambda x: x.tid)]
        self.tests_path.write_text(("\n".join(lines) + "\n") if lines else "", encoding="utf-8")

    def _log_event(self, tiroir: str, titre: str, detail: Dict[str, Any]) -> None:
        ev = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "tiroir": tiroir, "titre": titre, "detail": detail}
        with self.journal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")

    def ajouter_test_non_regression(self, test: TestNonRegression) -> TestNonRegression:
        if not test.tid:
            test.tid = _make_tid(test.tiroir, test.question)
        self._tests[test.tid] = test
        self._sauvegarder_tests()
        return test

    # ------------------------------------------------------------------
    # TIROIR 1 — SAVOIR DÉCLARATIF 2D (.MMAP)
    # ------------------------------------------------------------------

    def entrainer_savoir_2d(
        self,
        substrat_2d: Any,
        concept: str,
        dimensions: List[str],
        determinants: Optional[List[str]] = None,
        indicateurs: Optional[List[str]] = None,
        champ_lexical: Optional[List[str]] = None,
        brules_mneg: Optional[List[str]] = None,
        liens_horizontaux: Optional[List[Tuple[str, str, str]]] = None,
        echelle: str = "HUMAIN",
        tier: str = "OR",
        cartouche: str = "entrainement_gym_or",
        meta_apprenant: Any = None,
        test_nr: Optional[TestNonRegression] = None,
    ) -> Dict[str, Any]:
        """Grave une nouvelle connaissance 2D CDDI propre (avec pièges M- et liens) dans `.mmap`."""
        hor = [LienHorizontal(rel, cib, det) for (rel, cib, det) in (liens_horizontaux or [])]
        fiche = FicheConcept2D(
            echelle=echelle,
            contexte="EXPLICATION",
            stockage="DURABLE",
            concept=concept.strip(),
            champ_lexical=list(champ_lexical or [norm_ascii(concept)]),
            vertical=AxeVerticalCDDI(
                dimensions=list(dimensions),
                determinants=list(determinants or []),
                indicateurs=list(indicateurs or []),
            ),
            horizontal=hor,
            brules=list(brules_mneg or []),
        )
        res = substrat_2d.graver_1shot(fiche, tier=tier, cartouche=cartouche)
        exam_st = None
        if meta_apprenant is not None:
            ex = meta_apprenant.auto_examiner_fiche(fiche, substrat_2d, nb_sources_independantes=2)
            exam_st = ex.statut_promotion
        if test_nr is not None:
            self.ajouter_test_non_regression(test_nr)
        self._log_event("TIROIR_1_SAVOIR_2D", concept, {"gravure": res, "examen": exam_st})
        return {"ok": True, "tiroir": "TIROIR_1_SAVOIR_2D", "gravure": res, "examen": exam_st}

    # ------------------------------------------------------------------
    # TIROIR 2 — SAVOIR-FAIRE PROCÉDURAL (PLAYBOOKS OR .MMAP)
    # ------------------------------------------------------------------

    def entrainer_playbook(
        self,
        memoire_procedurale: Any,
        titre: str,
        domaine: str,
        declencheurs: List[str],
        etapes: List[str],
        prerequis: Optional[List[str]] = None,
        verifications: Optional[List[str]] = None,
        branches_si_alors: Optional[List[str]] = None,
        interdits_mneg: Optional[List[str]] = None,
        cartouche: str = "playbook_or_12_gym_entrainement",
        exporter_jsonl: bool = True,
        test_nr: Optional[TestNonRegression] = None,
    ) -> Dict[str, Any]:
        """Enseigne un nouveau Playbook OR structuré et l'exporte en cartouche `.jsonl` portable."""
        res = memoire_procedurale.apprendre_procedure(
            titre=titre,
            etapes=etapes,
            declencheurs=declencheurs,
            domaine=domaine,
            prerequis=prerequis,
            verifications=verifications,
            branches_si_alors=branches_si_alors,
            interdits_mneg=interdits_mneg,
            tier="OR",
            cartouche=cartouche,
            source="GYM_ENTRAINEMENT_0TOKEN",
        )
        exp = None
        if exporter_jsonl and res.get("status") != "ERREUR":
            exp = memoire_procedurale.exporter_cartouche_jsonl(cartouche)
        if test_nr is not None:
            self.ajouter_test_non_regression(test_nr)
        self._log_event("TIROIR_2_PLAYBOOK_OR", titre, {"gravure": res, "export": exp})
        return {"ok": res.get("status") != "ERREUR", "tiroir": "TIROIR_2_PLAYBOOK_OR", "gravure": res, "export": exp}

    # ------------------------------------------------------------------
    # TIROIR 3 — NOUVELLE CAPACITÉ DYNAMIQUE EXÉCUTABLE (0 TOKEN)
    # ------------------------------------------------------------------

    def entrainer_capacite_dynamique(
        self,
        type_cap: str,
        titre: str,
        domaine: str,
        declencheurs: List[str],
        spec: Dict[str, Any],
        tier: str = "OR",
        test_nr: Optional[TestNonRegression] = None,
    ) -> Dict[str, Any]:
        """Ajoute une nouvelle capacité exécutable (`REGLE_DIAGNOSTIC` / `CALCULATEUR_FORMULE` / `GABARIT_PARAMETRE`)."""
        cap = CapaciteDynamique(
            cid=_make_cid(type_cap, titre),
            type_cap=type_cap.upper(),
            titre=titre.strip(),
            domaine=domaine.strip().upper(),
            declencheurs=list(declencheurs),
            spec=dict(spec),
            tier=tier.upper(),
        )
        res = self.registre_capacites.ajouter_capacite(cap, force_or=(tier.upper() == "OR"))
        if test_nr is not None:
            self.ajouter_test_non_regression(test_nr)
        self._log_event("TIROIR_3_CAPACITE_DYNAMIQUE", titre, res)
        return {"ok": True, "tiroir": "TIROIR_3_CAPACITE_DYNAMIQUE", "capacite": res}

    # ------------------------------------------------------------------
    # TIROIR 4 — PATCH STRUCTUREL ISA V3 / M6 (SURFACE, PRIMITIVE, ARÊTE)
    # ------------------------------------------------------------------

    def entrainer_regle_isa_m6(
        self,
        cortex_isa_v3: Any,
        tiroir_m6: str,
        payload: Dict[str, Any],
        motif_echec: str,
        test_nr: Optional[TestNonRegression] = None,
    ) -> Dict[str, Any]:
        """Injecte une règle structurelle propre dans M1/M2/M3 via M6 (zéro stockage Q/R)."""
        # S'assurer que le ledger persistant du gym est branché sur M6
        if cortex_isa_v3.m6.ledger_path is None:
            cortex_isa_v3.m6.ledger_path = self.m6_ledger_path
        patch = cortex_isa_v3.m6.enregistrer_patch(tiroir_m6, payload, motif_echec=motif_echec)
        if test_nr is not None:
            self.ajouter_test_non_regression(test_nr)
        self._log_event("TIROIR_4_ISA_M6", tiroir_m6, {"payload": payload, "motif": motif_echec})
        return {"ok": True, "tiroir": "TIROIR_4_ISA_M6", "patch": dataclasses.asdict(patch)}

    # ------------------------------------------------------------------
    # TIROIR 5 — BOUCLE ANTI-OUBLI CATASTROPHIQUE & DIAGNOSTIC AVEUGLE
    # ------------------------------------------------------------------

    def verifier_non_regression(self, pipe: Any) -> Dict[str, Any]:
        """Rejoue TOUS les tests permanents sur `pipe` pour garantir 0 oubli catastrophique."""
        t0 = time.perf_counter()
        self._charger_tests()
        total = len(self._tests)
        passed = 0
        echecs: List[Dict[str, Any]] = []

        for t in sorted(self._tests.values(), key=lambda x: x.tid):
            if hasattr(pipe, "cortex_isa_v3"):
                pipe.cortex_isa_v3.effacer_texte_actif()
            r = pipe.repondre(t.question, auto_apprendre=False)
            rep_low = norm_ascii(str(r.get("reponse") or ""))
            st = str(r.get("statut") or "")
            org = str(r.get("organe_source") or "")

            ok = True
            raisons: List[str] = []
            if t.statut_attendu and st != t.statut_attendu:
                ok = False
                raisons.append(f"statut={st} != {t.statut_attendu}")
            if t.organe_attendu and norm_ascii(t.organe_attendu) not in norm_ascii(org):
                ok = False
                raisons.append(f"organe={org} ne contient pas {t.organe_attendu}")
            for req in t.attendu_contient:
                if norm_ascii(req) not in rep_low:
                    ok = False
                    raisons.append(f"manque '{req}'")
            for bad in t.interdit_contient:
                if norm_ascii(bad) in rep_low:
                    ok = False
                    raisons.append(f"interdit '{bad}' present")

            if ok:
                passed += 1
            else:
                echecs.append({
                    "tid": t.tid,
                    "tiroir": t.tiroir,
                    "question": t.question,
                    "raisons": raisons,
                    "organe": org,
                    "extrait": str(r.get("reponse") or "")[:140],
                })

        dt_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        return {
            "ok": passed == total,
            "passed": passed,
            "total": total,
            "elapsed_ms": dt_ms,
            "echecs": echecs,
        }

    def diagnostiquer_batterie(self, pipe: Any, items: Sequence[Dict[str, str]]) -> Dict[str, Any]:
        """Passe une batterie aveugle sur Alix et classe chaque faiblesse dans son tiroir d'entraînement."""
        t0 = time.perf_counter()
        resultats: List[Dict[str, Any]] = []
        plan_tiroirs: Dict[str, List[Dict[str, str]]] = {
            "TIROIR_1_SAVOIR_2D": [],
            "TIROIR_2_PLAYBOOK_OR": [],
            "TIROIR_3_CAPACITE_DYNAMIQUE": [],
            "TIROIR_4_ISA_M6": [],
            "VERROU_PIPELINE": [],
        }

        for it in items:
            if hasattr(pipe, "cortex_isa_v3"):
                pipe.cortex_isa_v3.effacer_texte_actif()
            q = str(it.get("q") or it.get("question") or "").strip()
            qid = str(it.get("id") or f"Q{len(resultats)+1}")
            t_q = time.perf_counter()
            r = pipe.repondre(q, auto_apprendre=False)
            dt = round((time.perf_counter() - t_q) * 1000.0, 1)
            rep = str(r.get("reponse") or "")
            st = str(r.get("statut") or "")
            org = str(r.get("organe_source") or "")
            ev_s = int((r.get("evaluation_reponse") or {}).get("score_total", 0))

            # Classification heuristique automatique d'une faiblesse probable
            tiroir_sugg: Optional[str] = None
            symptome = ""
            ql = norm_ascii(q)
            if st == "AMBIGU":
                tiroir_sugg, symptome = "TIROIR_4_ISA_M6", "Blocage AMBIGU sur homophone / signal sale"
            elif ev_s < 80:
                if re.match(r"^comment\s+", ql):
                    tiroir_sugg, symptome = "TIROIR_2_PLAYBOOK_OR", f"Note faible ({ev_s}/100) sur question pratique"
                else:
                    tiroir_sugg, symptome = "TIROIR_1_SAVOIR_2D", f"Note faible ({ev_s}/100) sur réponse déclarative"
            elif org == "Memoire_Pratique_QC_Mmap" and len(rep) < 140 and re.search(r"\b(?:causes?|comment\s+(?:comparer|preparer|gerer)|ecran\s+noir)\b", ql):
                tiroir_sugg, symptome = "TIROIR_3_CAPACITE_DYNAMIQUE", "Maxime courte au lieu d'un diagnostic ou d'une méthode structurée"
            elif "ISA_V3/VERIF/NON_MENTIONNE" in org and "question" in ql:
                tiroir_sugg, symptome = "TIROIR_4_ISA_M6", "NON_MENTIONNE sur règle explicite (règle M1/M3 manquante)"

            if tiroir_sugg:
                plan_tiroirs[tiroir_sugg].append({"id": qid, "q": q, "symptome": symptome, "organe": org})

            resultats.append({
                "id": qid,
                "q": q,
                "ms": dt,
                "statut": st,
                "organe": org,
                "eval": ev_s,
                "tiroir_suggere": tiroir_sugg,
                "symptome": symptome,
                "reponse": rep,
            })

        nb_alertes = sum(len(v) for v in plan_tiroirs.values())
        return {
            "total": len(resultats),
            "alertes_detectees": nb_alertes,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "plan_par_tiroir": {k: v for k, v in plan_tiroirs.items() if v},
            "resultats": resultats,
        }

    # ------------------------------------------------------------------
    # INTERFACE CONVERSATIONNELLE NATURELLE DANS ALIX (0 TOKEN)
    # ------------------------------------------------------------------

    def bilan_stats(self, memoire_procedurale: Any = None, cortex_isa_v3: Any = None) -> Dict[str, Any]:
        c_st = self.registre_capacites.stats()
        n_proc = int(memoire_procedurale.stats().get("total_procedures", 0)) if memoire_procedurale is not None else 0
        n_m6 = len(cortex_isa_v3.m6.patches) if cortex_isa_v3 is not None else 0
        return {
            "capacites_dynamiques": c_st["total_capacites"],
            "par_type": c_st["par_type"],
            "playbooks_or": n_proc,
            "patches_isa_m6": n_m6,
            "tests_non_regression": len(self._tests),
        }

    def executer_demande_conversation(
        self,
        question: str,
        pipe: Any,
    ) -> Optional[Dict[str, Any]]:
        """Pilote le moteur d'entraînement en français naturel depuis le chat d'Alix."""
        raw = (question or "").strip()
        ql = norm_ascii(raw)
        if len(ql) < 8:
            return None

        # 0. Piloter le Moissonneur-Entraîneur Autonome en français naturel (démarrer / statut / arrêter)
        if re.search(
            r"\b(?:lance|demarre|active|commence)\s+(?:le\s+|la\s+|l')?(?:moissonneur|moisson|entrainement\s+autonome|entrainement\s+continu|entrainement)\b",
            ql,
        ):
            prof = "complet" if any(k in ql for k in ("complet", "11 sources", "nuit", "tout")) else (
                "lacunes" if "lacune" in ql else "equilibre"
            )
            if self._controleur_moisson is not None:
                res_m = self._controleur_moisson.demarrer(profil=prof, max_vagues=0)
                if res_m.get("ok"):
                    msg = (
                        f"C'est parti ! Le moissonneur-entraîneur autonome tourne en arrière-plan (profil : {prof}, 0 token, 0 GPU). "
                        f"Tu peux continuer à discuter normalement ou ouvrir le panneau « Entraîner » pour suivre les vagues — "
                        f"dis « arrête l'entraînement » quand tu veux l'arrêter proprement."
                    )
                else:
                    msg = f"Impossible de démarrer : {res_m.get('erreur', 'une autre instance tourne déjà')}."
                return {
                    "mode": "GYM_ENTRAINEMENT/MOISSON_DEMARREE",
                    "statut": "PROUVE" if res_m.get("ok") else "REFUTE",
                    "synthese": msg,
                    "faits": [f"Profil={prof}", f"Actif={res_m.get('ok')}"],
                    "data": res_m,
                }
            return {
                "mode": "GYM_ENTRAINEMENT/MOISSON_INFO",
                "statut": "PROUVE",
                "synthese": (
                    "Pour laisser tourner le moissonneur-entraîneur en continu, clique sur « Entraîner » dans ton interface Alix, "
                    "ou double-clique sur « Alix - Entraînement » sur ton Bureau."
                ),
                "faits": ["Mode autonome disponible via UI ou raccourci Bureau"],
            }

        if re.search(
            r"\b(?:arrete|stoppe|stop|coupe|mets\s+en\s+pause)\s+(?:le\s+|la\s+|l')?(?:moissonneur|moisson|entrainement)\b",
            ql,
        ):
            from .moissonneur_entraineur_autonome_0token import EtatMoissonEntrainement
            if self._controleur_moisson is not None:
                res_s = self._controleur_moisson.arreter()
                msg = str(res_s.get("message") or "Arrêt propre demandé.")
            else:
                EtatMoissonEntrainement(self.store_dir).demander_arret()
                msg = "Signal d'arrêt propre envoyé au moissonneur-entraîneur — il va sauvegarder son curseur et s'arrêter dès la fin de son étape."
            return {
                "mode": "GYM_ENTRAINEMENT/MOISSON_ARRET",
                "statut": "PROUVE",
                "synthese": msg,
                "faits": ["Arrêt propre demandé"],
            }

        if re.search(
            r"\b(?:ou\s+en\s+est\s+(?:la\s+moisson|le\s+moissonneur|l'entrainement)|statut\s+(?:de\s+la\s+moisson|du\s+moissonneur|de\s+l'entrainement))\b",
            ql,
        ):
            from .moissonneur_entraineur_autonome_0token import EtatMoissonEntrainement
            st_m = (
                self._controleur_moisson.statut()
                if self._controleur_moisson is not None
                else EtatMoissonEntrainement(self.store_dir).lire_etat()
            )
            msg = (
                f"Moissonneur-Entraîneur : {st_m.get('statut', 'REPOS')} — {st_m.get('phase', 'En attente')}.\n"
                f"Vagues : {st_m.get('vague', 0)} | +{st_m.get('fiches_moissonnees', 0)} fiches récoltées | "
                f"Lacunes résolues : {st_m.get('lacunes_resolues', 0)} | Ponts 2D : +{st_m.get('ponts_tisses', 0)} | "
                f"Anti-oubli : {st_m.get('anti_oubli', 'non vérifié')}."
            )
            return {
                "mode": "GYM_ENTRAINEMENT/MOISSON_STATUT",
                "statut": "PROUVE",
                "synthese": msg,
                "faits": [f"Statut={st_m.get('statut')}", f"Vague={st_m.get('vague', 0)}"],
                "data": st_m,
            }

        # 1. Consulter le bilan d'entraînement et les capacités dynamiques apprises
        if re.search(
            r"\b(?:bilan\s+d'entrainement|etat\s+de\s+ton\s+entrainement|quelles?\s+capacites?\s+(?:as-tu\s+apprises?|dynamiques?)|"
            r"moteur\s+d'entrainement|capacites?\s+apprises?)\b",
            ql,
        ):
            st = self.bilan_stats(memoire_procedurale=pipe.memoire_procedurale, cortex_isa_v3=pipe.cortex_isa_v3)
            caps = self.registre_capacites.lister()
            lignes = [
                f"Mon moteur d'entraînement 0-token tourne en autonomie sur ton poste :",
                f"- Capacités dynamiques exécutables apprises : {st['capacites_dynamiques']} "
                + (f"({', '.join(f'{k}: {v}' for k, v in st['par_type'].items())})" if st["par_type"] else "(aucune encore)"),
                f"- Playbooks opérationnels OR : {st['playbooks_or']}",
                f"- Règles structurelles ISA V3 (M6) : {st['patches_isa_m6']}",
                f"- Tests permanents anti-oubli : {st['tests_non_regression']}",
            ]
            if caps:
                lignes.append("\nCapacités dynamiques actives :")
                for c in caps[:8]:
                    lignes.append(f"  • [{c['type_cap']}] {c['titre']}")
            lignes.append(
                "\nTu peux m'apprendre de nouvelles capacités en direct (ex. « apprends le calcul ... :: ... :: ... » "
                "ou « vérifie ta non-régression ») sans jamais toucher à un GPU ni perdre ce que je sais déjà."
            )
            return {
                "mode": "GYM_ENTRAINEMENT/BILAN",
                "statut": "PROUVE",
                "synthese": "\n".join(lignes),
                "faits": [f"Capacités dynamiques={st['capacites_dynamiques']}", f"Tests anti-oubli={st['tests_non_regression']}"],
                "data": st,
            }

        # 2. Lancer la vérification anti-oubli en direct
        if re.search(r"\b(?:verifie\s+(?:ta\s+)?non[- ]regression|lance\s+les?\s+tests?\s+d'entrainement|test\s+anti[- ]oubli)\b", ql):
            res_nr = self.verifier_non_regression(pipe)
            if res_nr["ok"]:
                msg = (
                    f"Vérification anti-oubli terminée en {res_nr['elapsed_ms']} ms : "
                    f"{res_nr['passed']}/{res_nr['total']} capacités et règles vérifiées — zéro régression détectée."
                )
            else:
                ko = "; ".join(f"{e['tid']} ({', '.join(e['raisons'])})" for e in res_nr["echecs"][:3])
                msg = f"Attention : {res_nr['passed']}/{res_nr['total']} tests passent. Échecs : {ko}."
            return {
                "mode": "GYM_ENTRAINEMENT/NON_REGRESSION",
                "statut": "PROUVE" if res_nr["ok"] else "REFUTE",
                "synthese": msg,
                "faits": [f"{res_nr['passed']}/{res_nr['total']} PASS"],
                "data": res_nr,
            }

        # 3. Enseigner un nouveau calculateur exact en 1 phrase :
        # "apprends le calcul <Titre> :: <declencheurs séparés par ,> :: <var1,var2> :: <formule> :: <unite>"
        m_calc = re.match(r"^(?:apprends|ajoute)\s+(?:le\s+)?calcul(?:ateur)?\s+(.+)$", raw, re.I)
        if m_calc and "::" in m_calc.group(1):
            parts = [p.strip() for p in m_calc.group(1).split("::")]
            if len(parts) >= 4:
                titre = parts[0]
                decls = [x.strip() for x in parts[1].split(",") if x.strip()]
                var_names = [x.strip() for x in parts[2].split(",") if x.strip()]
                formule = parts[3]
                unite = parts[4] if len(parts) >= 5 else ""
                vars_spec = [{"nom": v, "label": v} for v in var_names]
                res_c = self.entrainer_capacite_dynamique(
                    type_cap="CALCULATEUR_FORMULE",
                    titre=titre,
                    domaine="CALCUL_APPRIS",
                    declencheurs=decls or [titre],
                    spec={"variables": vars_spec, "formule_ast": formule, "unite_sortie": unite},
                )
                return {
                    "mode": "GYM_ENTRAINEMENT/APPRIS_CALCULATEUR",
                    "statut": "PROUVE",
                    "synthese": (
                        f"C'est appris et enregistré sur ton disque : je sais maintenant exécuter « {titre} » "
                        f"avec la formule `{formule}` ({', '.join(var_names)}) à 0 token."
                    ),
                    "faits": [f"{titre} : {formule}"],
                    "data": res_c,
                }

        return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Moteur d'Entraînement & d'Acquisition de Capacités 0-Token d'Alix.")
    ap.add_argument("--bilan", action="store_true", help="Affiche l'état du Gym d'entraînement.")
    ap.add_argument("--verifier", action="store_true", help="Lance toute la suite anti-oubli catastrophique.")
    ap.add_argument("--diag", type=pathlib.Path, help="Passe un fichier JSON de questions aveugles au diagnostic.")
    args = ap.parse_args()

    gym = MoteurEntrainementAlix0Token()
    if args.bilan and not args.verifier and not args.diag:
        print(json.dumps(gym.bilan_stats(), ensure_ascii=False, indent=2))
        return 0

    from alix_logomate_pipeline import AlixLogomatePipeline
    from memoire_pratique_mmap import MemoirePratiqueMmap
    from memoire_procedurale_mmap import MemoireProceduraleMmap
    from meta_apprenant_0token import MetaApprenant0Token
    from mmap_conceptuel_2d import SubstratConceptuelMmap
    from moteur_scenarios_0token import MemoireScenariosMmap

    sub = SubstratConceptuelMmap(_ORGANE2 / "memoire", dim=256, slots_per_shard=4096, lru_cap=2048)
    mp = MemoirePratiqueMmap(_ORGANE2 / "memoire_pratique", dim=256, max_slots=16384)
    mpr = MemoireProceduraleMmap(_ORGANE2 / "memoire_procedurale", dim=256, max_slots=4096)
    msc = MemoireScenariosMmap(_ORGANE2 / "memoire_scenarios", dim=256, max_slots=4096)
    mta = MetaApprenant0Token(_ORGANE2 / "memoire_meta", dim=256, max_slots=4096)
    try:
        pipe = AlixLogomatePipeline(sub, memoire_pratique=mp, memoire_procedurale=mpr, memoire_scenarios=msc, meta_apprenant=mta)
        if args.diag and args.diag.exists():
            items = json.loads(args.diag.read_text(encoding="utf-8"))
            rep = gym.diagnostiquer_batterie(pipe, items)
            print(json.dumps({k: v for k, v in rep.items() if k != "resultats"}, ensure_ascii=False, indent=2))
        if args.verifier or args.bilan:
            nr = gym.verifier_non_regression(pipe)
            print(json.dumps(nr, ensure_ascii=False, indent=2))
            return 0 if nr["ok"] else 1
    finally:
        for obj in (sub, mp, mpr, msc, mta):
            obj.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
