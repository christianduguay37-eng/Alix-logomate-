#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moteur Délibératif Double STRIC (STRIC_i -> STRIC_e) · 100 % 0-Token · 100 % Autonome sur C:.

Implémente la vraie clôture délibérative de Christian Duguay avant la moindre émission :
  - V1 (Substrat) : Ancrage, entités fictives, consultation des leçons anti-récidive + skills V1.
  - V2 (Traitement) : Résolution amont libre + collecte de pistes alternatives (M).
  - V3 (Registre Tri-Modal R, M, A) : R (Nominal), M (Marginal/Alternatif), A (Anomalies Nœud E/G).
  - V4 (Tribunal O4 ≻ O3 ≻ O2 + Contre-lecture Horus + Évaluateur de Réponses) :
      * O4 (Immunité) : Bouclier PSI, anti-lissage, anti-hallucination fictive, Règle du Feu M-.
      * O3 (Épreuve)  : Cohérence, anti-récidive, focus IDF (soustraction bidirectionnelle Nœud F
                        entre R et M), zéro fuite syntaxique.
      * O2 (Chiralité): Zéros Typés (ABST_NEANT/COUVERTURE/TYPAGE/TEMOIN) + Question de Coupe.
      * RECYCLAGE RÉEL V4 -> V2 (max 2 passes) si O4 ou O3 rejette R (bascule sur M, sonde ciblée
        sur le mot focal rare en excluant la fiche rejetée, ou abstention souveraine typée) !
  - V5 -> O1 -> O5 (STRIC_e) : Émission prose calibrée + gravure de la note et des leçons apprises
    dans `evaluateur_reponses.sqlite` pour ne plus jamais reproduire l'erreur.
"""

from __future__ import annotations

import dataclasses
import pathlib
import re
import sys
import time
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import norm_ascii
from cerveau_raisonnement.prose_raisonnement_0token import rediger_fiche_2d_prose
from .evaluateur_reponses_0token import (
    EvaluateurReponses0Token,
    RapportEvaluationReponse,
    extraire_focus_signature,
)
from .operateurs_reflexifs_0token import (
    analyser_noeud_e_portrait_creux,
    calculer_metriques_cpc,
    classer_siege_laudan,
    detecter_cloture_et_biais,
    extraire_entites_fictives_probables,
    soustraction_bidirectionnelle,
    typer_abstention_zero,
)
from .registre_79_skills import RegistreSkillsVeralume

_RE_DEMANDE_SKILLS = re.compile(
    r"^(?:quels?\s+skills?|liste\s+(?:tes|les)\s+skills?|combien\s+de\s+skills?|montre\s+(?:tes|les)\s+skills?|"
    r"comment\s+fonctionne\s+(?:ta|la)\s+boucle\s+(?:double\s+)?stric)\b",
    re.I,
)
_RE_DEMANDE_EVAL = re.compile(
    r"^(?:bilan\s+(?:de\s+ton\s+|de\s+l')?evaluateur|quelles?\s+erreurs?\s+(?:as-tu|tu\s+as)\s+(?:faites?|apprises?)|"
    r"statistiques?\s+(?:de\s+ton\s+|d')?evaluateur|note\s+de\s+tes\s+reponses)\b",
    re.I,
)
_RE_CORRECTION_USER = re.compile(
    r"^(?:non\s*,?\s*(?:c'est\s+faux|tu\s+t'es\s+tromp[eé]e?|erreur|pas\s+du\s+tout)|"
    r"tu\s+t'es\s+tromp[eé]e?\s*[:,]?|correction\s*:)\s*(.+)$",
    re.I,
)


@dataclasses.dataclass
class ResultatDoubleSTRIC:
    statut_final: str
    organe_final: str
    signe_final: int
    reponse_finale: str
    passes_effectuees: int
    recycle_declenche: bool
    motif_recyclage: str
    verdict_o4: bool
    verdict_o3: bool
    siege_laudan: str
    zero_type: Optional[Dict[str, str]]
    evaluation: RapportEvaluationReponse
    metriques_cpc: Dict[str, float]
    skills_actives: Dict[str, List[str]]
    anomalies_a: List[str]
    soustraction_f: Optional[Dict[str, Any]]
    elapsed_stric_ms: float

    def to_trace_dict(self) -> Dict[str, Any]:
        return {
            "passes": self.passes_effectuees,
            "recycle": self.recycle_declenche,
            "motif_recyclage": self.motif_recyclage,
            "hierarchie": "O4 > O3 > O2 > O1 > O5",
            "o4_immunite_ok": self.verdict_o4,
            "o3_epreuve_ok": self.verdict_o3,
            "siege_laudan": self.siege_laudan,
            "zero_type": self.zero_type,
            "evaluation_100": {
                "score_total": self.evaluation.score_total,
                "verdict": self.evaluation.verdict,
                "classe_erreur": self.evaluation.classe_erreur,
                "cause_racine": self.evaluation.cause_racine,
                "axes": {
                    "focus": self.evaluation.score_focus,
                    "preuve": self.evaluation.score_preuve,
                    "honnetete": self.evaluation.score_honnetete,
                    "clarte": self.evaluation.score_clarte,
                    "immunite": self.evaluation.score_immunite,
                },
            },
            "cpc": self.metriques_cpc,
            "skills_actives": self.skills_actives,
            "anomalies_A": self.anomalies_a,
            "elapsed_stric_ms": self.elapsed_stric_ms,
        }


class MoteurDoubleSTRIC:
    """Orchestrateur délibératif Double STRIC (V1..V5 + O4≻O3≻O2≻O1≻O5 + 85 Skills + Évaluateur)."""

    def __init__(
        self,
        substrat_2d: Any,
        immunite: Any = None,
        eval_db_path: Optional[pathlib.Path] = None,
        persist_eval: bool = True,
    ) -> None:
        self.substrat_2d = substrat_2d
        self.immunite = immunite
        self.registre_skills = RegistreSkillsVeralume()
        self.evaluateur = EvaluateurReponses0Token(db_path=eval_db_path)
        self.persist_eval = persist_eval
        self.pression_coercitive_cumulee: float = 0.0
        self._dernier_tour: Optional[Dict[str, Any]] = None

    def close(self) -> None:
        self.evaluateur.close()

    def traiter_meta_commande(self, question: str) -> Optional[Dict[str, Any]]:
        """Répond en prose naturelle aux demandes sur les skills, Double STRIC, bilan évaluateur ou correction humaine."""
        q = (question or "").strip()
        qn = norm_ascii(q)
        if not q:
            return None

        if _RE_DEMANDE_SKILLS.search(qn):
            return {
                "organe": "Double_STRIC/Registre_Skills",
                "statut": "PROUVE",
                "signe": 1,
                "reponse": self.registre_skills.resume_prose(),
            }

        if _RE_DEMANDE_EVAL.search(qn):
            return {
                "organe": "Double_STRIC/Evaluateur_Reponses",
                "statut": "PROUVE",
                "signe": 1,
                "reponse": self.evaluateur.bilan_prose(),
            }

        m_corr = _RE_CORRECTION_USER.match(q)
        if m_corr and self._dernier_tour is not None:
            corr_txt = m_corr.group(1).strip().lstrip(" :;-–—").strip()
            if len(corr_txt) >= 8:
                res_c = self.evaluateur.enregistrer_correction_humaine(
                    question_precedente=self._dernier_tour["question"],
                    mauvaise_reponse=self._dernier_tour["reponse"],
                    correction_humaine=corr_txt,
                    mauvaise_fiche_id=self._dernier_tour.get("fiche_id", ""),
                    mauvais_concept=self._dernier_tour.get("concept", ""),
                    substrat_2d=self.substrat_2d,
                )
                return {
                    "organe": "Double_STRIC/Correction_Apprise",
                    "statut": "PROUVE",
                    "signe": 1,
                    "reponse": res_c["prose"],
                    "lecon": res_c,
                }
        return None

    def _extraire_meta_fiche(self, preuve: Any) -> Tuple[str, str, str]:
        """Extrait (fiche_id, concept, tier) si la preuve vient du substrat 2D."""
        det = getattr(preuve, "details", None) or {}
        if isinstance(det, dict):
            ch = det.get("chaine_2d")
            fp = None
            if ch is not None:
                fa = getattr(ch, "fiches_actives", None)
                if fa and len(fa) > 0:
                    fp = fa[0]
                elif getattr(ch, "fiche_principale", None) is not None:
                    fp = ch.fiche_principale
            if fp is not None:
                fid = str(getattr(fp, "fiche_id", "") or "")
                conc = str(getattr(fp, "concept", "") or "")
                tier = "OR" if (self.substrat_2d is not None and fid in getattr(self.substrat_2d, "_validated_fids", ())) else "SEUIL"
                return fid, conc, tier
        return "", "", "SEUIL"

    def _chercher_candidat_alternatif_m(
        self,
        question: str,
        focus_toks: List[str],
        excluded_fids: Set[str],
        excluded_concepts: Set[str],
    ) -> Optional[Tuple[Any, str, str, str, str]]:
        """Piste M (Marginale / Secours) : sonde 5M ciblée sur le mot focal rare en excluant la piste R rejetée."""
        if self.substrat_2d is None or not hasattr(self.substrat_2d, "sonder_top_k"):
            return None

        rarest = focus_toks[0] if focus_toks else ""
        ctx_toks = focus_toks[1:]
        queries_try = []
        if rarest:
            queries_try.append(rarest)
        if len(focus_toks) >= 2:
            queries_try.append(" ".join(focus_toks[:2]))
        queries_try.append(question)

        best_cand: Optional[Tuple[float, Any, str, str, str, str]] = None
        seen_try: Set[str] = set()
        for qt in queries_try:
            try:
                hits = self.substrat_2d.sonder_top_k(qt, top_k=8, seuil=0.25)
            except Exception:
                hits = []
            for h in hits:
                f = h.get("fiche")
                fid = str(h.get("fiche_id") or getattr(f, "fiche_id", "") or "")
                if f is None or (fid and (fid in excluded_fids or fid in seen_try)):
                    continue
                if fid:
                    seen_try.add(fid)
                cn = norm_ascii(f.concept)
                if cn in excluded_concepts:
                    continue
                body_n = norm_ascii(f.vertical.all_text())
                if re.search(
                    r"(?:may refer to|peut designer|homonymie|disambiguation|roman de la serie|compagnie de nouveau cirque|est un film|est un roman|hommage a|s'est eteint|in memoriam|necrologie)",
                    body_n[:240],
                ) or "homonymie" in cn or "hommage a" in cn:
                    continue
                in_title = bool(rarest and (rarest in cn or (len(rarest) >= 5 and rarest[:5] in cn)))
                in_body = bool(rarest and (rarest in body_n or (len(rarest) >= 5 and rarest[:5] in body_n)))
                if rarest and not (in_title or in_body):
                    continue
                prose_m = rediger_fiche_2d_prose(f)
                if len(prose_m) < 22:
                    continue
                # Score de pertinence : titre encyclopédique exact > titre court + contexte > thèse académique longue
                cart_m = str(h.get("cartouche") or "")
                is_encyclo_m = cart_m in ("cathedrale_wiki_fr", "web_wiki_fr_equilibre", "web_wiki_fr_div_live", "web_wiki_en_equilibre", "cathedrale_wiki_simple_en")
                sc_m = (4.5 if in_title else 1.5) + (3.0 if norm_ascii(f.concept) == rarest else 0.0)
                if is_encyclo_m:
                    sc_m += 2.0
                if len(f.concept) > 48:
                    sc_m -= 2.2
                sc_m += 1.6 * sum(1 for ct in ctx_toks if ct in body_n or ct in cn or (len(ct) >= 5 and ct[:5] in body_n))
                if "(" in f.concept and not any(ct in cn for ct in ctx_toks):
                    sc_m -= 1.8
                if str(h.get("tier") or "") == "OR":
                    sc_m += 2.5
                if best_cand is None or sc_m > best_cand[0]:
                    best_cand = (sc_m, f, fid, f.concept, str(h.get("tier") or "SEUIL"), prose_m)
            if best_cand is not None and best_cand[0] >= 5.5:
                break
        if best_cand is not None:
            return best_cand[1], best_cand[2], best_cand[3], best_cand[4], best_cand[5]
        return None

    def deliberer_et_cloturer(
        self,
        question: str,
        preuve: Any,
        reponse_initiale: str,
    ) -> ResultatDoubleSTRIC:
        """Exécute la clôture interne STRIC_i (V1..V4 + recyclage réel V4->V2) puis STRIC_e (V5/O1/O5)."""
        t0 = time.perf_counter()

        # --- V1 : Substrat, Ancrage, Focus IDF & Leçons anti-récidive ---
        focus_toks, focus_sig = extraire_focus_signature(question, substrat_2d=self.substrat_2d)
        banned_fids = self.evaluateur.fiches_bannies_pour_focus(focus_toks, focus_sig)
        skills_actives: Dict[str, List[str]] = {
            "V1": self.registre_skills.selectionner_pour_phase("V1", question, limit=3),
            "V2": self.registre_skills.selectionner_pour_phase("V2", question, limit=3),
            "V3": self.registre_skills.selectionner_pour_phase("V3", question, limit=3),
            "V4_O4": self.registre_skills.selectionner_pour_phase("V4_O4", question, limit=3),
            "V4_O3": self.registre_skills.selectionner_pour_phase("V4_O3", question, limit=4),
            "V4_O2": self.registre_skills.selectionner_pour_phase("V4_O2", question, limit=2),
            "V5": self.registre_skills.selectionner_pour_phase("V5", question, limit=3),
        }

        statut_cur = str(getattr(preuve, "statut", "PROUVE"))
        organe_cur = str(getattr(preuve, "organe_source", "Alix"))
        signe_cur = int(getattr(preuve, "signe_logique", 1))
        rep_cur = (reponse_initiale or "").strip()
        fid_cur, conc_cur, tier_cur = self._extraire_meta_fiche(preuve)

        # --- V3 : Registre Tri-Modal (R = courant, A = Anomalies Nœud E + Nœud G) ---
        anomalies_a = analyser_noeud_e_portrait_creux(question, rep_cur)
        cloture_g = detecter_cloture_et_biais(question, rep_cur)
        anomalies_a.extend(cloture_g["alertes"])
        self.pression_coercitive_cumulee += float(cloture_g["pression_coercitive"])

        psi_ok = True
        if self.immunite is not None:
            try:
                psi_ok, _ = self.immunite.auditer_sortie_psi(rep_cur)
            except Exception:
                psi_ok = True

        # --- V4 Passe 1 : Évaluation + Tribunal O4 ≻ O3 ≻ O2 ---
        eval_1 = self.evaluateur.evaluer_candidat(
            question=question,
            reponse=rep_cur,
            statut=statut_cur,
            organe_source=organe_cur,
            substrat_2d=self.substrat_2d,
            candidate_fiche_id=fid_cur,
            candidate_concept=conc_cur,
            candidate_tier=tier_cur,
            mneg_violation=False,
            psi_ok=psi_ok,
            check_recidive=True,
        )

        verdict_o4 = psi_ok and (eval_1.classe_erreur not in ("ERR_HALLUCINATION_NON_ANCREE", "ERR_VIOLATION_MNEG"))
        verdict_o3 = (
            eval_1.alerte_recidive is None
            and eval_1.classe_erreur not in ("ERR_CONTEXTE_DOMINE_FOCUS", "ERR_HOMONYME_STOPWORD", "ERR_FUITE_TECHNIQUE_PROSE")
            and (fid_cur not in banned_fids)
        )
        verbatim = bool(
            isinstance(getattr(preuve, "details", None), dict)
            and preuve.details.get("operationnel_verbatim")
        )
        if verbatim:
            verdict_o3 = True
            verdict_o4 = True

        passes = 1
        recycle_declenche = False
        motif_recyclage = ""
        soustraction_f: Optional[Dict[str, Any]] = None
        eval_fin = eval_1

        # --- RECYCLAGE RÉEL V4 -> V2 SI O4 OU O3 REJETTE R ! ---
        if not verdict_o4 or not verdict_o3:
            recycle_declenche = True
            passes = 2

            # Cas A : Correction humaine explicite déjà enregistrée sur ce sujet -> appliquer immédiatement !
            if eval_1.alerte_recidive and eval_1.alerte_recidive.get("reponse_corrigee"):
                motif_recyclage = "O3_ANTI_RECIDIVE_CORRECTION_HUMAINE"
                rep_cur = str(eval_1.alerte_recidive["reponse_corrigee"])
                organe_cur = "Double_STRIC/Anti_Recidive"
                statut_cur = "PROUVE"
                verdict_o3 = True
                verdict_o4 = True

            # Cas B : Rejet O4 sur entité fictive non ancrée -> Abstention Souveraine ABST_NEANT
            elif eval_1.classe_erreur == "ERR_HALLUCINATION_NON_ANCREE":
                motif_recyclage = "O4_IMMUNITE_ENTITE_FICTIVE"
                zt = typer_abstention_zero(question, "ABSTENTION", organe_cur, focus_toks)
                rep_cur = zt["diagnostic"] if zt else "Je n'ai aucune source vérifiée là-dessus — je préfère ne pas inventer."
                statut_cur = "ABSTENTION"
                signe_cur = 0
                organe_cur = "Double_STRIC/O4_Abstention"
                verdict_o4 = True
                verdict_o3 = True

            # Cas C : Rejet O3 (focus rare raté par R, ou fiche bannie par l'évaluateur) -> bascule sur piste M !
            elif eval_1.classe_erreur in ("ERR_CONTEXTE_DOMINE_FOCUS", "ERR_HOMONYME_STOPWORD") or (fid_cur in banned_fids) or (eval_1.alerte_recidive is not None):
                excl_fids = set(banned_fids)
                if fid_cur:
                    excl_fids.add(fid_cur)
                excl_c = {norm_ascii(conc_cur)} if conc_cur else set()
                alt = self._chercher_candidat_alternatif_m(question, focus_toks, excl_fids, excl_c)
                if alt is not None:
                    f_m, fid_m, conc_m, tier_m, prose_m = alt
                    # Soustraction bidirectionnelle Nœud F entre R et M pour confirmer que M couvre mieux la question !
                    soustraction_f = soustraction_bidirectionnelle(question, f"{conc_cur} {rep_cur}", f"{conc_m} {prose_m}")
                    # Enregistrer la leçon anti-récidive sur l'erreur de Passe 1 pour ne plus la refaire !
                    if self.persist_eval and conc_cur:
                        self.evaluateur.enregistrer_lecon_erreur(
                            question=question,
                            classe_erreur=eval_1.classe_erreur if eval_1.classe_erreur != "AUCUNE" else "ERR_CONTEXTE_DOMINE_FOCUS",
                            cause_racine=eval_1.cause_racine,
                            regle_corrective=eval_1.regle_corrective or f"Privilégier « {conc_m} » plutôt que « {conc_cur} ».",
                            bad_fiche_id=fid_cur,
                            bad_concept=conc_cur,
                            source="AUTO_V4",
                            substrat_2d=self.substrat_2d,
                        )
                    motif_recyclage = f"O3_RECYCLAGE_R_VERS_M ({conc_cur or 'R'} -> {conc_m})"
                    rep_cur = prose_m
                    fid_cur, conc_cur, tier_cur = fid_m, conc_m, tier_m
                    organe_cur = f"{organe_cur}+DoubleSTRIC_M"
                    # Mettre à jour preuve.details['chaine_2d'] si présent pour cohérence aval
                    det = getattr(preuve, "details", None)
                    if isinstance(det, dict) and det.get("chaine_2d") is not None:
                        try:
                            ch_upd = det["chaine_2d"]
                            if getattr(ch_upd, "fiches_actives", None):
                                ch_upd.fiches_actives[0] = f_m
                            else:
                                ch_upd.fiches_actives = [f_m]
                        except Exception:
                            pass
                    verdict_o3 = True
                    verdict_o4 = True
                else:
                    motif_recyclage = "O3_CONSERVE_R_Faute_M"

            # Cas D : Fuite de syntaxe interne -> nettoyage prose propre
            elif eval_1.classe_erreur == "ERR_FUITE_TECHNIQUE_PROSE":
                motif_recyclage = "O3_NETTOYAGE_PROSE"
                rep_cur = re.sub(r"\b(?:dimensions|d[eé]terminants|indicateurs)\s*=\s*", "", rep_cur)
                rep_cur = re.sub(r"\s*--\[[A-Z_]+\]-->\s*", " entraîne ", rep_cur)
                verdict_o3 = True

            # Re-évaluer la sortie recyclée après Passe 2
            eval_fin = self.evaluateur.evaluer_candidat(
                question=question,
                reponse=rep_cur,
                statut=statut_cur,
                organe_source=organe_cur,
                substrat_2d=self.substrat_2d,
                candidate_fiche_id=fid_cur,
                candidate_concept=conc_cur,
                candidate_tier=tier_cur,
                mneg_violation=False,
                psi_ok=True,
                check_recidive=False,
            )

        # --- O2 (Chiralité) : Zéro Typé + Question de Coupe si Abstention réelle ---
        zero_type = typer_abstention_zero(
            question=question,
            statut_amont=statut_cur,
            organe_source=organe_cur,
            focus_toks=focus_toks,
            has_conflict=(statut_cur == "CONFLIT_PLURALISTE"),
        )
        if (not verbatim) and zero_type and zero_type.get("question_coupe") and statut_cur == "ABSTENTION":
            qc = zero_type["question_coupe"]
            if qc not in rep_cur and zero_type["zero_type"] != "ABST_NEANT":
                rep_cur = rep_cur.rstrip() + " " + qc

        # --- V5 / O5 : Siège Laudan, Métriques CPC, Persistance Évaluateur ---
        siege = classer_siege_laudan(statut_cur, organe_cur, tier=tier_cur, has_evidence=(len(rep_cur) >= 24))
        cpc = calculer_metriques_cpc(
            focus_ratio=eval_fin.focus_ratio,
            score_qualite_100=eval_fin.score_total,
            nb_anomalies=len(anomalies_a),
            pression_accumulee=self.pression_coercitive_cumulee,
        )

        if self.persist_eval:
            try:
                self.evaluateur.enregistrer_evaluation(
                    question=question,
                    organe_source=organe_cur,
                    statut=statut_cur,
                    rapport=eval_fin,
                    substrat_2d=self.substrat_2d,
                    fiche_id=fid_cur,
                    concept=conc_cur,
                    recycle_passes=passes - 1,
                )
            except Exception:
                pass

        self._dernier_tour = {
            "question": question,
            "reponse": rep_cur,
            "fiche_id": fid_cur,
            "concept": conc_cur,
            "statut": statut_cur,
        }

        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        return ResultatDoubleSTRIC(
            statut_final=statut_cur,
            organe_final=organe_cur,
            signe_final=signe_cur,
            reponse_finale=rep_cur,
            passes_effectuees=passes,
            recycle_declenche=recycle_declenche,
            motif_recyclage=motif_recyclage,
            verdict_o4=verdict_o4,
            verdict_o3=verdict_o3,
            siege_laudan=siege,
            zero_type=zero_type,
            evaluation=eval_fin,
            metriques_cpc=cpc,
            skills_actives=skills_actives,
            anomalies_a=anomalies_a,
            soustraction_f=soustraction_f,
            elapsed_stric_ms=dt_ms,
        )
