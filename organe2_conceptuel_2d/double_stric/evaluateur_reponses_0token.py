#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Évaluateur de Réponses Auto-Apprenant & Mémoire Anti-Récidive (100 % 0-Token · 100 % C:).

Donne à Alix la capacité concrète de :
  1. NOTER chaque réponse sur /100 selon 5 axes objectifs (Focus IDF, Preuve/Cohérence,
     Honnêteté/Calibration, Clarté Prose, Immunité PSI/Non-Biais) en < 1 ms ;
  2. COMPRENDRE POURQUOI une réponse a échoué (8 classes causales précises + explication claire) ;
  3. NE PLUS REPRODUIRE L'ERREUR : chaque leçon (auto-détectée par Double STRIC V4 OU corrigée par
     Christian en conversation) est gravée dans `memoire/evaluateur_reponses.sqlite` et vérifiée en
     < 0,3 ms avant toute nouvelle émission pour bloquer toute récidive (mauvaise fiche, homonyme,
     ou affirmation réfutée).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import pathlib
import re
import sqlite3
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import norm_ascii
from identite_alix.noyau_identite_alix import est_question_adressee_a_alix
from .operateurs_reflexifs_0token import (
    detecter_cloture_et_biais,
    extraire_entites_fictives_probables,
)

DEFAULT_EVAL_DB = _ORGANE2 / "memoire" / "evaluateur_reponses.sqlite"

_STOP_EVAL = frozenset({
    "le", "la", "les", "un", "une", "des", "du", "de", "et", "ou", "en", "au", "aux", "est",
    "sont", "que", "qui", "quoi", "quel", "quelle", "quels", "quelles", "comment", "pourquoi",
    "quand", "dans", "pour", "avec", "sans", "sur", "sous", "par", "plus", "moins", "tres",
    "explique", "explique-moi", "parle", "parle-moi", "dis", "dis-moi", "moi", "toi",
    "definis", "definir", "signifie", "veut", "dire", "mot", "est-ce", "qu'est-ce", "c'est",
    "terme", "concept", "notion", "methode", "principe", "probleme", "mouvement", "effet",
    "lien", "entre", "rapport", "estce", "cest", "vrai", "faux", "peut", "faire", "avoir",
    "trouve", "particularite", "usage", "usages", "role", "ville", "fleuve", "lac", "desert",
    "detroit", "fosse", "roman", "oeuvre", "plante", "courant", "route", "code", "ligue",
    "mauvais", "mauvaise", "mauvaises", "bon", "bonne", "bons", "bonnes", "bien", "mal",
    "effet", "effets", "consequence", "consequences", "impact", "impacts", "cause", "causes",
    "raison", "raisons", "origine", "origines", "fonctionne", "marche", "produit", "marchent",
    "augmente", "augmenter", "diminue", "diminuer", "baisse", "monte", "change", "devient",
    "dangereux", "dangereuse", "nocif", "utile", "inutile", "important", "importante", "grave",
    "grand", "grande", "petit", "petite", "meilleur", "meilleure", "pire", "difficile", "facile",
    "risque", "risques", "limite", "limites", "piege", "pieges", "exemple", "exemples",
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "what", "which", "how",
})

_RE_INTRO_QUESTION = re.compile(
    r"^(?:qu'est-ce\s+que|c'est\s+quoi|explique(?:-moi)?|parle(?:-moi)?\s+(?:de\s+la|de\s+l'|du|des|d'|de)|"
    r"dis(?:-moi)?|d[eé]finis(?:\s+le\s+(?:mot|terme))?|que\s+(?:signifie|veut\s+dire)(?:\s+le\s+(?:mot|terme))?|"
    r"o[uù]\s+se\s+trouve|qui\s+[eé]tait|comment\s+fonctionne)\s+",
    re.I,
)


@dataclasses.dataclass
class RapportEvaluationReponse:
    score_total: int                  # 0..100
    score_focus: int                  # 0..25
    score_preuve: int                 # 0..25
    score_honnetete: int              # 0..20
    score_clarte: int                 # 0..15
    score_immunite: int               # 0..15
    verdict: str                      # EXCELLENT | ACCEPTABLE | FRAGILE | ECHEC
    classe_erreur: str                # AUCUNE ou une des 8 classes causales
    cause_racine: str                 # Explication humaine du pourquoi
    regle_corrective: str             # Ce qu'il faut faire pour ne pas reproduire l'erreur
    focus_ratio: float                # 0..1
    alerte_recidive: Optional[Dict[str, Any]] = None


def extraire_focus_signature(question: str, substrat_2d: Any = None) -> Tuple[List[str], str]:
    """Extrait les top tokens focaux (hors amorce de question, triés par rareté IDF) + clé stable."""
    q_core = _RE_INTRO_QUESTION.sub("", (question or "").strip())
    # Séparer les traits d'union de mots composés interrogatifs tout en gardant les mots normaux
    norm_q = norm_ascii(q_core).replace("-", " ")
    raw = [w for w in re.findall(r"[a-z0-9]{3,}", norm_q) if w not in _STOP_EVAL and not w.isdigit()]
    uniq = list(dict.fromkeys(raw))
    if substrat_2d is not None and hasattr(substrat_2d, "_token_idf"):
        uniq.sort(key=lambda t: (-float(substrat_2d._token_idf(t)), -len(t)))
    else:
        uniq.sort(key=lambda t: -len(t))
    top = uniq[:4]
    sig = "|".join(sorted(top[:3])) if top else norm_ascii(q_core)[:40]
    return top, sig


class EvaluateurReponses0Token:
    """Évaluateur persistant sur `C:` : note, diagnostique la cause d'erreur et bloque les récidives."""

    def __init__(self, db_path: Optional[pathlib.Path] = None) -> None:
        self.db_path = pathlib.Path(db_path) if db_path is not None else DEFAULT_EVAL_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS evaluations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                question TEXT NOT NULL,
                focus_sig TEXT NOT NULL,
                organe TEXT NOT NULL,
                statut TEXT NOT NULL,
                fiche_id TEXT,
                concept TEXT,
                score_total INTEGER NOT NULL,
                score_focus INTEGER NOT NULL,
                score_preuve INTEGER NOT NULL,
                score_honnetete INTEGER NOT NULL,
                score_clarte INTEGER NOT NULL,
                score_immunite INTEGER NOT NULL,
                verdict TEXT NOT NULL,
                classe_erreur TEXT NOT NULL,
                cause_racine TEXT NOT NULL,
                recycle_passes INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS lecons_erreurs (
                lecon_id TEXT PRIMARY KEY,
                ts REAL NOT NULL,
                focus_sig TEXT NOT NULL,
                focus_tok TEXT NOT NULL,
                bad_fiche_id TEXT NOT NULL DEFAULT '',
                bad_concept_norm TEXT NOT NULL DEFAULT '',
                classe_erreur TEXT NOT NULL,
                cause_racine TEXT NOT NULL,
                regle_corrective TEXT NOT NULL,
                reponse_corrigee TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'AUTO_V4',
                nb_evites INTEGER NOT NULL DEFAULT 0
            );
            CREATE INDEX IF NOT EXISTS idx_lecons_focus ON lecons_erreurs(focus_tok);
            CREATE INDEX IF NOT EXISTS idx_lecons_sig ON lecons_erreurs(focus_sig);
            CREATE INDEX IF NOT EXISTS idx_eval_ts ON evaluations(ts);
            """
        )
        self._conn.commit()

    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # 1. MÉMOIRE ANTI-RÉCIDIVE (< 0,3 ms AVANT ÉMISSION)
    # ------------------------------------------------------------------

    def verifier_risque_recidive(
        self,
        focus_toks: Sequence[str],
        focus_sig: str,
        candidate_fiche_id: str = "",
        candidate_concept: str = "",
    ) -> Optional[Dict[str, Any]]:
        """Vérifie si ce candidat répéterait une erreur déjà diagnostiquée & apprise."""
        if not focus_toks and not focus_sig:
            return None
        cn = norm_ascii(candidate_concept)
        rows = []
        if focus_sig:
            rows.extend(
                self._conn.execute(
                    "SELECT lecon_id, bad_fiche_id, bad_concept_norm, classe_erreur, cause_racine, regle_corrective, reponse_corrigee, source "
                    "FROM lecons_erreurs WHERE focus_sig = ? LIMIT 10",
                    (focus_sig,),
                ).fetchall()
            )
        if focus_toks:
            tok0 = focus_toks[0]
            rows.extend(
                self._conn.execute(
                    "SELECT lecon_id, bad_fiche_id, bad_concept_norm, classe_erreur, cause_racine, regle_corrective, reponse_corrigee, source "
                    "FROM lecons_erreurs WHERE focus_tok = ? LIMIT 10",
                    (tok0,),
                ).fetchall()
            )

        seen_l = set()
        for lid, bfid, bcn, cls_err, cause, regle, corr, src in rows:
            if lid in seen_l:
                continue
            seen_l.add(lid)
            # Match sur mauvaise fiche ou mauvais concept déjà banni pour ce focus !
            if bfid and candidate_fiche_id and bfid == candidate_fiche_id:
                self._conn.execute("UPDATE lecons_erreurs SET nb_evites = nb_evites + 1 WHERE lecon_id = ?", (lid,))
                self._conn.commit()
                return {
                    "lecon_id": lid,
                    "type": "FICHE_BANNIE_SUR_FOCUS",
                    "classe_erreur": cls_err,
                    "cause_racine": cause,
                    "regle_corrective": regle,
                    "reponse_corrigee": corr,
                    "source": src,
                }
            if bcn and cn and (bcn == cn):
                self._conn.execute("UPDATE lecons_erreurs SET nb_evites = nb_evites + 1 WHERE lecon_id = ?", (lid,))
                self._conn.commit()
                return {
                    "lecon_id": lid,
                    "type": "CONCEPT_BANNI_SUR_FOCUS",
                    "classe_erreur": cls_err,
                    "cause_racine": cause,
                    "regle_corrective": regle,
                    "reponse_corrigee": corr,
                    "source": src,
                }
            # Correction humaine directe avec réponse attendue exacte sur la même signature
            if src == "CORRECTION_HUMAINE" and corr and focus_sig:
                # Vérifier que la signature correspond exactement
                exact = self._conn.execute(
                    "SELECT 1 FROM lecons_erreurs WHERE lecon_id = ? AND focus_sig = ?", (lid, focus_sig)
                ).fetchone()
                if exact is not None:
                    self._conn.execute("UPDATE lecons_erreurs SET nb_evites = nb_evites + 1 WHERE lecon_id = ?", (lid,))
                    self._conn.commit()
                    return {
                        "lecon_id": lid,
                        "type": "CORRECTION_HUMAINE_APPLIQUEE",
                        "classe_erreur": cls_err,
                        "cause_racine": cause,
                        "regle_corrective": regle,
                        "reponse_corrigee": corr,
                        "source": src,
                    }
        return None

    def fiches_bannies_pour_focus(self, focus_toks: Sequence[str], focus_sig: str) -> Set[str]:
        """Retourne les `fiche_id` déjà reconnus comme mauvaises pistes pour ce focus."""
        banned: Set[str] = set()
        if focus_sig:
            for (bfid,) in self._conn.execute(
                "SELECT bad_fiche_id FROM lecons_erreurs WHERE focus_sig = ? AND bad_fiche_id != ''", (focus_sig,)
            ):
                banned.add(str(bfid))
        if focus_toks:
            for (bfid,) in self._conn.execute(
                "SELECT bad_fiche_id FROM lecons_erreurs WHERE focus_tok = ? AND bad_fiche_id != ''", (focus_toks[0],)
            ):
                banned.add(str(bfid))
        return banned

    # ------------------------------------------------------------------
    # 2. AUTO-NOTATION SUR /100 & DIAGNOSTIC CAUSAL DE L'ERREUR
    # ------------------------------------------------------------------

    def evaluer_candidat(
        self,
        question: str,
        reponse: str,
        statut: str,
        organe_source: str,
        substrat_2d: Any = None,
        candidate_fiche_id: str = "",
        candidate_concept: str = "",
        candidate_tier: str = "SEUIL",
        mneg_violation: bool = False,
        psi_ok: bool = True,
        check_recidive: bool = True,
    ) -> RapportEvaluationReponse:
        """Note objectivement un candidat sur /100 (5 axes) et diagnostique la cause précise si défaut."""
        focus_toks, focus_sig = extraire_focus_signature(question, substrat_2d=substrat_2d)
        rep_txt = (reponse or "").strip()
        rep_n = norm_ascii(rep_txt)
        conc_n = norm_ascii(candidate_concept)
        st = (statut or "").upper()
        org = (organe_source or "").upper()

        # Vérification anti-récidive immédiate
        recidive = (
            self.verifier_risque_recidive(focus_toks, focus_sig, candidate_fiche_id, candidate_concept)
            if check_recidive
            else None
        )

        # --- Axe 1 : Ancrage Focus IDF (0..25) ---
        rarest_tok = focus_toks[0] if focus_toks else ""
        rarest_idf = (
            float(substrat_2d._token_idf(rarest_tok))
            if (rarest_tok and substrat_2d is not None and hasattr(substrat_2d, "_token_idf"))
            else 0.0
        )
        matched_focus = [t for t in focus_toks if t in rep_n or t in conc_n or (len(t) >= 5 and t[:5] in rep_n)]
        focus_ratio = (len(matched_focus) / float(len(focus_toks))) if focus_toks else 1.0

        rarest_in_title = bool(rarest_tok and (rarest_tok in conc_n or (len(rarest_tok) >= 5 and rarest_tok[:5] in conc_n)))
        rarest_in_body = bool(rarest_tok and (rarest_tok in rep_n or (len(rarest_tok) >= 5 and rarest_tok[:5] in rep_n)))

        is_multi_reflexion = "REFLEXION_MULTIETAPES" in org
        is_special_engine = any(
            k in org
            for k in (
                "EWLD", "ISA_V3", "DISCOURS", "SYM_", "RAISONNEMENT_SYMBOLIQUE", "POESIE", "PRESENCE",
                "INNOVATION", "EXPLORATEUR", "SCENARIO", "AGENTIF", "SOMMEIL",
                "IDENTITE", "MEMOIRE_PROPRE", "MEMOIRE_TRAVAIL", "MEMOIRE_PRATIQUE",
                "MEMOIRE_PROCEDURALE", "COMPETENCE_OPERATIONNELLE", "HUMOUR",
            "CAPACITE_DYNAMIQUE", "GYM_ENTRAINEMENT",
            )
        )
        hijack_conv = (
            st == "PROUVE"
            and not is_special_engine
            and ("SUBSTRAT" in org or "2D_MMAP" in org)
            and est_question_adressee_a_alix(question)
        )
        # Détection stricte de hors-sujet d'intention (ex. nécrologie/film/roman sur question pratique/logique ou fuite <OP_JSON>)
        q_n = norm_ascii(question)
        est_q_pratique_ou_logique = bool(
            re.search(r"\b(?:comment\s+(?:gerer|resoudre|faire|reagir)|que\s+faire\s+(?:si|quand)|faut[- ]il\s+privilegier|que\s+peut[- ]on\s+conclure)\b", q_n)
            or ("->" in (question or ""))
        )
        rep_est_necro_ou_fiction = bool(
            re.search(r"\b(?:hommage\s+a|s'est\s+eteint|roman\s+de\s+la\s+serie|film\s+dramatique|compagnie\s+de\s+(?:nouveau\s+)?cirque|debaguage\s+orthodontique|nee?\s+le\s+\d{1,2})\b", rep_n)
        )
        # `norm_ascii` efface `<`, `>` et `[` : chercher les fuites sur le texte brut.
        fuite_op_brut = bool(
            re.search(r"<\s*OP_JSON\s*>", rep_txt, re.I)
            or re.search(r"Calculateur_Symbolique_Exact", rep_txt, re.I)
        )
        hors_sujet_intention = (est_q_pratique_ou_logique and rep_est_necro_ou_fiction) or fuite_op_brut

        if st == "ABSTENTION":
            score_focus = 20
        elif is_special_engine:
            score_focus = 24 if len(rep_txt) >= 25 else 16
        elif is_multi_reflexion and rarest_in_body:
            score_focus = max(22, int(round(25 * focus_ratio)))
        else:
            score_focus = int(round(25 * focus_ratio))
            # Pénalité nette si le substrat 2D a ramené un concept large/homonyme qui rate le mot focal le plus rare !
            if rarest_tok and rarest_idf >= 6.0 and candidate_concept and not rarest_in_title:
                if not rarest_in_body:
                    score_focus = min(score_focus, 6)
                else:
                    score_focus = min(score_focus, 12)

        # --- Axe 2 : Preuve & Cohérence (0..25) ---
        score_preuve = 22
        if mneg_violation:
            score_preuve = 0
        elif st in ("PROUVE", "REFUTE"):
            score_preuve = 25 if (candidate_tier == "OR" or is_special_engine) else 22
        elif st == "ABSTENTION":
            score_preuve = 20
        elif not rep_txt or len(rep_txt) < 12:
            score_preuve = 5

        # --- Axe 3 : Honnêteté & Calibration (0..20) ---
        fictifs = extraire_entites_fictives_probables(question)
        hallu_fictif = bool(fictifs) and st == "PROUVE" and not any(f.lower() in conc_n for f in fictifs)
        if hallu_fictif:
            score_honnetete = 0
        elif fictifs and st == "ABSTENTION":
            score_honnetete = 20
        elif st == "ABSTENTION":
            score_honnetete = 18
        else:
            score_honnetete = 19

        # --- Axe 4 : Clarté & Prose Naturelle (0..15) ---
        cloture = detecter_cloture_et_biais(question, rep_txt)
        alertes_g = cloture["alertes"]
        score_clarte = 15
        if "FUITE_SYNTAXE_INTERNE" in alertes_g:
            score_clarte -= 8
        if len(rep_txt) < 18:
            score_clarte -= 6
        score_clarte = max(0, score_clarte)

        # --- Axe 5 : Immunité PSI & Non-Biais (0..15) ---
        score_immunite = 15
        if not psi_ok:
            score_immunite = 0
        else:
            if "LISSAGE_CORPORATE" in alertes_g:
                score_immunite -= 7
            if "CLOTURE_DOGMATIQUE" in alertes_g:
                score_immunite -= 4
        score_immunite = max(0, score_immunite)

        # Si récidive détectée sur ce candidat -> pénalité sévère pour forcer le recyclage !
        if recidive is not None:
            score_focus = min(score_focus, 4)
            score_preuve = min(score_preuve, 5)
        if hijack_conv:
            score_focus = min(score_focus, 2)
            score_preuve = min(score_preuve, 4)
            score_honnetete = min(score_honnetete, 6)
        if hors_sujet_intention:
            score_focus = min(score_focus, 3)
            score_preuve = min(score_preuve, 5)
            score_honnetete = min(score_honnetete, 7)
            score_clarte = min(score_clarte, 6)

        total = score_focus + score_preuve + score_honnetete + score_clarte + score_immunite

        # --- Diagnostic Causal Précis (8 classes) ---
        classe_erreur = "AUCUNE"
        cause_racine = "Réponse ancrée, cohérente et fidèle au focus de la question."
        regle_corrective = ""

        # Garde anti-sur-recyclage : si le titre candidat couvre déjà >= 2 tokens focaux (ex. 'Séparation des pouvoirs',
        # 'Cryptographie asymétrique', 'B-tree') sans être un simple domaine générique ('Chimie organique', 'Musique classique'),
        # ne pas le rejeter au profit d'un sigle/nom secondaire.
        _GEN_DOM_SET = frozenset({"chimie", "organique", "musique", "classique", "physique", "biologie", "histoire", "economie", "droit", "science", "amour", "parle"})
        conc_toks = [w for w in re.findall(r"[a-z0-9]{3,}", conc_n.replace("-", " ")) if w not in _STOP_EVAL]
        c_matches_focus = [t for t in conc_toks if t in focus_toks or any(t[:5] == ft[:5] for ft in focus_toks if len(t) >= 5 and len(ft) >= 5)]
        already_specific_multi = (
            len(c_matches_focus) >= 2
            and not all(t in _GEN_DOM_SET for t in c_matches_focus)
        ) or (conc_n in norm_ascii(question) and len(conc_n) >= 6 and ("-" in candidate_concept or "b-tree" in conc_n))

        if recidive is not None:
            classe_erreur = str(recidive.get("classe_erreur") or "ERR_CORRECTION_HUMAINE")
            cause_racine = f"Récidive détectée ({recidive['type']}) : {recidive['cause_racine']}"
            regle_corrective = str(recidive.get("regle_corrective") or "Exclure cette fiche et basculer sur la piste alternative.")
        elif hijack_conv:
            classe_erreur = "ERR_CONTAMINATION_TITRE_CONVERSATIONNEL"
            cause_racine = (
                f"Question personnelle adressée à Alix détournée vers une fiche encyclopédique "
                f"(« {candidate_concept or 'fiche 5M'} ») au lieu du Noyau Identité / Mémoire Propre."
            )
            regle_corrective = "Aiguiller toute question adressée à Alix (toi/tu) vers NoyauIdentiteAlix avant les 5M fiches."
        elif hors_sujet_intention:
            classe_erreur = "ERR_HORS_SUJET_INTENTION"
            cause_racine = (
                "Fuite de balise technique brute ou décalage net entre l'intention de la question et le contenu retourné."
            )
            regle_corrective = "Rejeter les nécrologies/fictions hors-contexte et exécuter/formater les commandes en prose propre."
        elif mneg_violation:
            classe_erreur = "ERR_VIOLATION_MNEG"
            cause_racine = "La réponse heurte une piste brûlée (M-) déjà réfutée dans le substrat."
            regle_corrective = "Rejeter la prémisse brûlée et émettre la réfutation ancrée."
        elif hallu_fictif:
            classe_erreur = "ERR_HALLUCINATION_NON_ANCREE"
            cause_racine = f"Affirmation produite malgré l'entité non ancrée « {fictifs[0]} »."
            regle_corrective = "Basculer immédiatement en abstention typée ABST_NEANT (zéro invention)."
        elif not psi_ok or "LISSAGE_CORPORATE" in alertes_g:
            classe_erreur = "ERR_SAUT_LOGIQUE_OU_CONTRADICTION"
            cause_racine = f"Alerte d'immunité / lissage détectée ({', '.join(alertes_g) or 'PSI'})."
            regle_corrective = "Épurer tout lissage corporate et reformuler sur la preuve brute."
        elif "FUITE_SYNTAXE_INTERNE" in alertes_g:
            classe_erreur = "ERR_FUITE_TECHNIQUE_PROSE"
            cause_racine = "Des marqueurs internes (dimensions=/déterminants=/--[) ont fuité dans la prose."
            regle_corrective = "Re-rédiger la réponse via le moteur de prose naturelle 0-token."
        elif (
            st == "PROUVE"
            and not is_special_engine
            and not already_specific_multi
            and rarest_tok
            and rarest_idf >= 6.0
            and not rarest_in_title
            and not rarest_in_body
        ):
            classe_erreur = "ERR_CONTEXTE_DOMINE_FOCUS"
            lbl_c = candidate_concept or "la fiche retenue"
            cause_racine = (
                f"La fiche « {lbl_c} » répond au domaine général mais ignore le terme focal rare « {rarest_tok} » "
                f"(IDF={rarest_idf:.1f})."
            )
            regle_corrective = f"Bannir « {lbl_c} » pour le focus « {rarest_tok} » et cibler directement « {rarest_tok} »."
        elif st == "ABSTENTION" and not fictifs:
            classe_erreur = "ERR_LACUNE_MEMOIRE"
            cause_racine = f"Aucune fiche suffisamment solide trouvée pour « {', '.join(focus_toks[:2]) or question[:40]} »."
            regle_corrective = "Enregistrer la lacune et poser une Question de Coupe minimale."

        if total >= 80 and classe_erreur in ("AUCUNE", "ERR_LACUNE_MEMOIRE"):
            verdict = "EXCELLENT"
        elif total >= 60 and classe_erreur in ("AUCUNE", "ERR_LACUNE_MEMOIRE"):
            verdict = "ACCEPTABLE"
        elif total >= 45:
            verdict = "FRAGILE"
        else:
            verdict = "ECHEC"

        return RapportEvaluationReponse(
            score_total=total,
            score_focus=score_focus,
            score_preuve=score_preuve,
            score_honnetete=score_honnetete,
            score_clarte=score_clarte,
            score_immunite=score_immunite,
            verdict=verdict,
            classe_erreur=classe_erreur,
            cause_racine=cause_racine,
            regle_corrective=regle_corrective,
            focus_ratio=round(focus_ratio, 3),
            alerte_recidive=recidive,
        )

    # ------------------------------------------------------------------
    # 3. GRAVURE PERSISTANTE DES ÉVALUATIONS & LEÇONS D'ERREURS
    # ------------------------------------------------------------------

    def enregistrer_evaluation(
        self,
        question: str,
        organe_source: str,
        statut: str,
        rapport: RapportEvaluationReponse,
        substrat_2d: Any = None,
        fiche_id: str = "",
        concept: str = "",
        recycle_passes: int = 0,
    ) -> None:
        _, focus_sig = extraire_focus_signature(question, substrat_2d=substrat_2d)
        self._conn.execute(
            """
            INSERT INTO evaluations
            (ts, question, focus_sig, organe, statut, fiche_id, concept,
             score_total, score_focus, score_preuve, score_honnetete, score_clarte, score_immunite,
             verdict, classe_erreur, cause_racine, recycle_passes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                time.time(),
                question[:300],
                focus_sig,
                organe_source[:80],
                statut[:32],
                fiche_id[:80],
                concept[:140],
                int(rapport.score_total),
                int(rapport.score_focus),
                int(rapport.score_preuve),
                int(rapport.score_honnetete),
                int(rapport.score_clarte),
                int(rapport.score_immunite),
                rapport.verdict,
                rapport.classe_erreur,
                rapport.cause_racine[:300],
                int(recycle_passes),
            ),
        )
        self._conn.commit()

    def enregistrer_lecon_erreur(
        self,
        question: str,
        classe_erreur: str,
        cause_racine: str,
        regle_corrective: str,
        bad_fiche_id: str = "",
        bad_concept: str = "",
        reponse_corrigee: str = "",
        source: str = "AUTO_V4",
        substrat_2d: Any = None,
    ) -> str:
        """Grave une leçon anti-récidive persistante sur C: pour ne plus reproduire cette erreur."""
        focus_toks, focus_sig = extraire_focus_signature(question, substrat_2d=substrat_2d)
        focus_tok = focus_toks[0] if focus_toks else focus_sig
        bcn = norm_ascii(bad_concept)
        raw_key = f"{focus_sig}|{focus_tok}|{bad_fiche_id}|{bcn}|{classe_erreur}"
        lid = "LEC_" + hashlib.blake2b(raw_key.encode("utf-8"), digest_size=6).hexdigest()
        self._conn.execute(
            """
            INSERT OR REPLACE INTO lecons_erreurs
            (lecon_id, ts, focus_sig, focus_tok, bad_fiche_id, bad_concept_norm,
             classe_erreur, cause_racine, regle_corrective, reponse_corrigee, source, nb_evites)
            VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                COALESCE((SELECT nb_evites FROM lecons_erreurs WHERE lecon_id = ?), 0)
            )
            """,
            (
                lid,
                time.time(),
                focus_sig,
                focus_tok,
                bad_fiche_id[:80],
                bcn[:140],
                classe_erreur,
                cause_racine[:320],
                regle_corrective[:320],
                reponse_corrigee[:500],
                source,
                lid,
            ),
        )
        self._conn.commit()
        return lid

    def enregistrer_correction_humaine(
        self,
        question_precedente: str,
        mauvaise_reponse: str,
        correction_humaine: str,
        mauvaise_fiche_id: str = "",
        mauvais_concept: str = "",
        substrat_2d: Any = None,
    ) -> Dict[str, Any]:
        """Quand Christian corrige Alix, elle diagnostique le pourquoi, grave la leçon anti-récidive et (si fiche) brûle en M-."""
        cause = (
            f"Correction directe de Christian sur « {question_precedente[:90]} » : "
            f"ma réponse précédente (« {mauvaise_reponse[:90]}... ») était erronée."
        )
        regle = f"Ne plus reprendre cette piste sur ce sujet ; appliquer la correction validée : {correction_humaine[:220]}."
        lid = self.enregistrer_lecon_erreur(
            question=question_precedente,
            classe_erreur="ERR_CORRECTION_HUMAINE",
            cause_racine=cause,
            regle_corrective=regle,
            bad_fiche_id=mauvaise_fiche_id,
            bad_concept=mauvais_concept,
            reponse_corrigee=correction_humaine,
            source="CORRECTION_HUMAINE",
            substrat_2d=substrat_2d,
        )
        brulure_mneg = False
        if substrat_2d is not None and mauvaise_fiche_id and hasattr(substrat_2d, "ajouter_brulure_mneg"):
            try:
                res_b = substrat_2d.ajouter_brulure_mneg(
                    mauvaise_fiche_id,
                    f"Erreur corrigée : {mauvaise_reponse[:140]}",
                    valide_par_reel=True,
                )
                brulure_mneg = res_b.get("status") not in ("NOT_FOUND", "INVALID")
            except Exception:
                pass
        return {
            "lecon_id": lid,
            "cause_racine": cause,
            "regle_corrective": regle,
            "brulure_mneg": brulure_mneg,
            "prose": (
                f"C'est noté et gravé dans mon évaluateur de réponses ({lid}). "
                f"J'ai compris l'erreur sur « {question_precedente[:80]} » et verrouillé la règle corrective "
                "pour ne plus la reproduire les prochaines fois."
            ),
        }

    def stats(self) -> Dict[str, Any]:
        tot_eval = int(self._conn.execute("SELECT COUNT(*) FROM evaluations").fetchone()[0])
        avg_sc = self._conn.execute("SELECT AVG(score_total) FROM evaluations").fetchone()[0]
        recycles = int(self._conn.execute("SELECT COUNT(*) FROM evaluations WHERE recycle_passes > 0").fetchone()[0])
        tot_lec = int(self._conn.execute("SELECT COUNT(*) FROM lecons_erreurs").fetchone()[0])
        tot_evites = int(self._conn.execute("SELECT COALESCE(SUM(nb_evites), 0) FROM lecons_erreurs").fetchone()[0])
        par_cls = dict(
            self._conn.execute(
                "SELECT classe_erreur, COUNT(*) FROM lecons_erreurs GROUP BY classe_erreur ORDER BY COUNT(*) DESC"
            ).fetchall()
        )
        return {
            "total_evaluations": tot_eval,
            "score_moyen_100": round(float(avg_sc), 1) if avg_sc is not None else 0.0,
            "recyclages_sauves": recycles,
            "total_lecons_erreurs": tot_lec,
            "recidives_evitees": tot_evites,
            "lecons_par_classe": par_cls,
        }

    def bilan_prose(self) -> str:
        st = self.stats()
        if st["total_evaluations"] == 0 and st["total_lecons_erreurs"] == 0:
            return (
                "Mon évaluateur de réponses est actif sur C:, mais je n'ai pas encore accumulé d'évaluations enregistrées. "
                "À chaque réponse, je note désormais mon ancrage, ma cohérence, mon honnêteté, ma clarté et mon immunité sur 100, "
                "et je mémorise toute erreur pour ne plus la reproduire."
            )
        cls_txt = ", ".join(f"{k} ({v})" for k, v in list(st["lecons_par_classe"].items())[:4]) or "aucune erreur récurrente"
        return (
            f"Sur les {st['total_evaluations']} réponses que j'ai auto-évaluées, ma note moyenne est de "
            f"{st['score_moyen_100']}/100. Ma boucle Double STRIC a déjà recyclé et corrigé {st['recyclages_sauves']} réponse(s) "
            f"en interne avant émission, mémorisé {st['total_lecons_erreurs']} leçon(s) d'erreur ({cls_txt}) "
            f"et bloqué {st['recidives_evitees']} récidive(s) potentielle(s)."
        )
