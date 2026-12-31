#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Module 4 — Planificateur de Requêtes DAG (<= 4 sauts) + Maillon Faible OR/SEUIL + MAILLON_MANQUANT.

Responsabilités :
  1. Classer l'opérateur demandé (`VERIF`, `CAUSE_RACINE`, `ETAT_FINAL`, `COMPARE`,
     `EXCEPTION`, `MULTI_SAUT`, `DIFF_SOURCES`, `AUDIT_CADRE`, `FALSIFICATION`).
  2. Chaînage multi-sauts borné à 4 sauts max sur le Module 3 (`GrapheTypeISA`) avec
     trace de preuve exacte `[Entité_1 --[ARETE(OR/SEUIL)]--> Entité_2 -> ...]`.
  3. Loi du maillon faible (Patch #4) :
       - 100 % arêtes `OR` -> verdict dur autorisé (`VERIF_CONFIRME` / `VERIF_REFUTE`).
       - >= 1 arête `SEUIL` dans la chaîne -> dégradation automatique en `HYPOTHESE_GRAPHE`
         (interdiction absolue d'émettre un `VERIF_REFUTE` ou `VERIF_CONFIRME` dur).
  4. Détection explicite `MAILLON_MANQUANT(Variable(Entité))` quand une arête `PREREQUIS` /
     `CONDITION_DE` requiert une valeur absente du texte et du graphe.
  5. Vérificateur Natural-Logic sur texte + question (`verifier_sur_texte`) intégrant
     Module 1 (décodeur) + Module 2 (80 primitives + Karttunen + Aspectuel + Irréel) +
     Module 3 (`EQUIVALENT` / `ANTONYME` / `IMPLIQUE` / seuils horaires & numériques).
"""

from __future__ import annotations

import collections
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii
from .m1_decodeur_signal import DecodeurSignalBrut
from .m2_isa_frames import (
    CompilateurFramesISA,
    FrameISA,
    ProjectionVerite,
    ResultatCompilationISA,
)
from .m3_graphe_type import AreteTypee, GrapheTypeISA, _canon


@dataclass
class ResultatPlanDAG:
    operateur: str
    statut: str                       # VERIF_CONFIRME | VERIF_REFUTE | VRAI_DANS_SOURCE_UNIQUEMENT | INDETERMINE | HYPOTHESE_GRAPHE | MAILLON_MANQUANT | NON_MENTIONNE
    reponse: str
    chaine_preuve: List[str] = field(default_factory=list)
    trust_chaine: str = "OR"          # OR | SEUIL | AUCUN
    maillon_manquant: Optional[str] = None
    source_encapsulee: Optional[str] = None
    t_avant: Optional[int] = None
    t_apres: Optional[int] = None
    confiance: float = 0.0


_STOP_MATCH: Set[str] = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "au", "aux", "en", "et", "ou",
    "a", "est", "sont", "etait", "a-t-il", "a-t-elle", "ont-ils", "est-il", "est-elle", "peut-on",
    "ce", "cet", "cette", "ces", "ca", "qui", "que", "quoi", "par", "pour", "dans", "sur", "avec",
    "sans", "ne", "pas", "plus", "moins", "tres", "bien", "mais", "donc", "si", "tous", "tout",
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "had",
    "will", "would", "could", "should", "can", "may", "not", "is", "be", "been", "do", "does", "did",
    "in", "on", "at", "to", "of", "by", "as", "or", "an", "it", "they", "them", "their", "there",
    "true", "false", "yes", "no", "what", "which", "who", "when", "where", "why", "how",
}


def _toks_clean(txt: str) -> Set[str]:
    out: Set[str] = set()
    for w in re.findall(r"[a-z0-9]{2,}", norm_ascii(txt)):
        if w in _STOP_MATCH:
            continue
        out.add(w)
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            out.add(w[:-1])
        elif len(w) > 5 and w.endswith(("ed", "ee", "er")):
            out.add(w[:-2])
        elif len(w) > 5 and w.endswith("ing"):
            out.add(w[:-3])
    return out


def _extract_hour(txt: str) -> Optional[float]:
    m = re.search(r"\b(\d{1,2})\s*h(?:\s*(\d{2}))?\b", txt, re.I)
    if not m:
        return None
    h = float(m.group(1))
    mins = float(m.group(2)) / 60.0 if m.group(2) else 0.0
    return h + mins


def _extract_hour_threshold(txt: str) -> Optional[Tuple[str, float]]:
    m = re.search(r"\b(apr[eè]s|avant|d[eè]s|[àa]\s+partir\s+de|after|before)\s+(\d{1,2})\s*h\b", txt, re.I)
    if not m:
        return None
    prep = norm_ascii(m.group(1))
    val = float(m.group(2))
    op = ">" if prep in ("apres", "after") else (">=" if "partir" in prep or prep == "des" else "<")
    return op, val


class PlanificateurDAG:
    """Module 4 : Planification bornée (<= 4 sauts), loi du maillon faible & vérification Natural Logic."""

    def __init__(
        self,
        graphe: GrapheTypeISA,
        decodeur: Optional[DecodeurSignalBrut] = None,
        compilateur: Optional[CompilateurFramesISA] = None,
        max_hops: int = 4,
    ) -> None:
        self.graphe = graphe
        self.decodeur = decodeur or DecodeurSignalBrut()
        self.compilateur = compilateur or CompilateurFramesISA()
        self.max_hops = max(1, min(4, int(max_hops)))

    @staticmethod
    def classer_operateur(question: str) -> str:
        low = norm_ascii(question)
        if re.search(r"\b(fais un audit|audit|angles morts|strates|sophismes|sauts illegaux)\b", low):
            return "AUDIT_CADRE"
        if re.search(r"\b(contre-exemple|falsifi|refuter cette these)\b", low):
            return "FALSIFICATION"
        if re.search(r"\b(compare les sources|source a|source b|desaccord|arbitre)\b", low):
            return "DIFF_SOURCES"
        if re.search(r"\b(cause racine|cause premiere|origine)\b", low):
            return "CAUSE_RACINE"
        if re.search(r"\b(etat final|etat initial|a la fin|au depart)\b", low):
            return "ETAT_FINAL"
        if re.search(r"\b(exception|sauf si|annule)\b", low):
            return "EXCEPTION"
        if re.search(r"\b(plus [a-z]+ que|moins [a-z]+ que|le plus|le moins)\b", low):
            return "COMPARE"
        return "VERIF"

    # ------------------------------------------------------------------
    # 1. CHAÎNAGE MULTI-SAUTS SUR GRAPHE TYPÉ (<= 4 SAUTS + MAILLON FAIBLE)
    # ------------------------------------------------------------------

    def chercher_chaine_graphe(
        self,
        depart: str,
        cible: str,
        types_autorises: Tuple[str, ...] = ("PARTIE_DE", "EST_UN", "IMPLIQUE", "EQUIVALENT", "CAUSE"),
    ) -> Optional[Tuple[List[AreteTypee], str]]:
        """BFS borné à <= 4 sauts ; retourne `(chemin_aretes, trust_maillon_faible)` en priorisant 100 % OR."""
        ks, kd = _canon(depart), _canon(cible)
        if ks == kd:
            return [], "OR"

        # Chercher d'abord une chaîne 100 % OR (toujours prioritaire sur une chaîne SEUIL !)
        for only_or in (True, False):
            q = collections.deque([(ks, [])])
            visited = {ks}
            while q:
                cur, path = q.popleft()
                if len(path) >= self.max_hops:
                    continue
                for t_ar in types_autorises:
                    for edge in self.graphe.voisins(cur, t_ar, or_uniquement=only_or):
                        # Vérifier une éventuelle EXCEPTION_DE(OR) qui court-circuite l'héritage EST_UN
                        if t_ar == "EST_UN":
                            excs = self.graphe.voisins(ks, "EXCEPTION_DE", or_uniquement=True)
                            if any(ex.dst == edge.dst for ex in excs):
                                continue
                        new_path = path + [edge]
                        if edge.dst == kd:
                            trust = "OR" if all(e.est_or for e in new_path) else "SEUIL"
                            return new_path, trust
                        if edge.dst not in visited:
                            visited.add(edge.dst)
                            q.append((edge.dst, new_path))
        return None

    def verifier_relation_graphe(self, entite: str, cible: str) -> ResultatPlanDAG:
        """Évalue si `entite` satisfait `cible` (spatial PARTIE_DE, héritage EST_UN/IMPLIQUE, ou PREREQUIS)."""
        # 1. Vérifier s'il existe un PREREQUIS / CONDITION_DE attaché à `cible`
        prereqs = self.graphe.voisins(cible, "PREREQUIS", or_uniquement=False)
        if prereqs:
            return self._verifier_prerequis(entite, cible, prereqs)

        # 2. Chaînage multi-sauts borné <= 4 sauts avec loi du maillon faible
        found = self.chercher_chaine_graphe(entite, cible)
        if found is not None:
            path, trust = found
            trace = [
                f"{self.graphe.label(e.src)} --[{e.detail or e.type_arete}({e.tier})]--> {self.graphe.label(e.dst)}"
                for e in path
            ]
            if trust == "OR":
                return ResultatPlanDAG(
                    operateur="MULTI_SAUT",
                    statut="VERIF_CONFIRME",
                    reponse=f"Oui, prouvé en {len(path)} saut(s) 100 % OR : {' ; '.join(trace)}.",
                    chaine_preuve=trace,
                    trust_chaine="OR",
                    confiance=0.98,
                )
            else:
                return ResultatPlanDAG(
                    operateur="MULTI_SAUT",
                    statut="HYPOTHESE_GRAPHE",
                    reponse=(
                        f"Hypothèse uniquement (loi du maillon faible : au moins une arête SEUIL dans la chaîne "
                        f"interdit un verdict dur) : {' ; '.join(trace)}."
                    ),
                    chaine_preuve=trace,
                    trust_chaine="SEUIL",
                    confiance=0.55,
                )

        # 3. Vérifier une incompatibilité directe 100 % OR
        for e in self.graphe.voisins(entite, "INCOMPATIBLE", or_uniquement=True):
            if e.dst == _canon(cible):
                tr = [f"{self.graphe.label(e.src)} --[INCOMPATIBLE(OR)]--> {self.graphe.label(e.dst)}"]
                return ResultatPlanDAG(
                    operateur="MULTI_SAUT",
                    statut="VERIF_REFUTE",
                    reponse=f"Non, incompatibilité prouvée (OR) : {tr[0]}.",
                    chaine_preuve=tr,
                    trust_chaine="OR",
                    confiance=0.97,
                )

        return ResultatPlanDAG(
            operateur="MULTI_SAUT",
            statut="MAILLON_MANQUANT",
            reponse=f"MAILLON_MANQUANT(Lien({entite}, {cible})) : aucune chaîne prouvée en <= {self.max_hops} sauts.",
            trust_chaine="AUCUN",
            maillon_manquant=f"Lien({entite}, {cible})",
            confiance=0.0,
        )

    def _verifier_prerequis(self, entite: str, cible: str, prereqs: List[AreteTypee]) -> ResultatPlanDAG:
        ent_lbl = self.graphe.label(_canon(entite))
        for pr in prereqs:
            req_lbl = self.graphe.label(pr.dst)
            # Extraire nom de variable + seuil depuis `Revenu_inférieur_50k` / `Age_supérieur_18`
            m_cond = re.match(
                r"^([A-Za-zÀ-ÿ]+)[_\s]+(inferieur|inf[eé]rieur|superieur|sup[eé]rieur|egal|[eé]gal|max|min)[_\s]+(\d+(?:[.,]\d+)?)(k)?",
                req_lbl,
                re.I,
            )
            var_name = m_cond.group(1) if m_cond else req_lbl
            val_pair = self.graphe.lire_attribut(entite, var_name)
            if val_pair is None:
                miss = f"{var_name}({ent_lbl})"
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="MAILLON_MANQUANT",
                    reponse=(
                        f"MAILLON_MANQUANT({miss}) : {self.graphe.label(pr.src)} exige « {req_lbl} » "
                        f"({pr.detail or 'PREREQUIS'}({pr.tier})), mais {miss} est absent du texte et du graphe."
                    ),
                    chaine_preuve=[f"{self.graphe.label(pr.src)} --[{pr.detail or 'PREREQUIS'}({pr.tier})]--> {req_lbl}", f"MANQUANT: {miss}"],
                    trust_chaine=pr.tier,
                    maillon_manquant=miss,
                    confiance=0.0,
                )
            val_obs, val_tier = val_pair
            trust = "OR" if (pr.est_or and val_tier == "OR") else "SEUIL"
            if m_cond and isinstance(val_obs, (int, float)):
                op_w = norm_ascii(m_cond.group(2))
                seuil = float(m_cond.group(3).replace(",", ".")) * (1000.0 if m_cond.group(4) else 1.0)
                ok = (val_obs < seuil) if op_w in ("inferieur", "max") else ((val_obs > seuil) if op_w in ("superieur", "min") else (val_obs == seuil))
                trace = [
                    f"{self.graphe.label(pr.src)} --[{pr.detail or 'PREREQUIS'}({pr.tier})]--> {req_lbl}",
                    f"{var_name}({ent_lbl}) = {val_obs:g} ({val_tier}) vs {seuil:g} -> {'OK' if ok else 'ECHEC'}",
                ]
                if trust == "SEUIL":
                    return ResultatPlanDAG(
                        operateur="VERIF", statut="HYPOTHESE_GRAPHE",
                        reponse=f"Hypothèse uniquement (maillon SEUIL) : {' ; '.join(trace)}.",
                        chaine_preuve=trace, trust_chaine="SEUIL", confiance=0.55,
                    )
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_CONFIRME" if ok else "VERIF_REFUTE",
                    reponse=f"{'Oui, admissible' if ok else 'Non, non admissible'} (100 % OR) : {' ; '.join(trace)}.",
                    chaine_preuve=trace, trust_chaine="OR", confiance=0.97,
                )
        return ResultatPlanDAG(operateur="VERIF", statut="INDETERMINE", reponse="Prérequis non évaluable.", trust_chaine="AUCUN")

    def executer_question_graphe(self, question: str) -> Optional[ResultatPlanDAG]:
        """Résout une question naturelle portant sur des entités présentes dans le graphe typé."""
        q_norm = norm_ascii(question)
        # Repérer les entités connues du graphe mentionnées dans la question
        found_ents: List[Tuple[int, str]] = []
        for k_ent, lbl in self.graphe._canon_label.items():
            if len(k_ent) < 3:
                continue
            pos = q_norm.find(k_ent)
            if pos >= 0:
                found_ents.append((pos, k_ent))
        found_ents.sort(key=lambda x: (x[0], -len(x[1])))
        # Dédupliquer les sous-chaînes qui se recouvrent
        uniq: List[str] = []
        for _, ke in found_ents:
            if not any(ke in u or u in ke for u in uniq):
                uniq.append(ke)
        if len(uniq) >= 2:
            return self.verifier_relation_graphe(uniq[0], uniq[-1])
        return None

    # ------------------------------------------------------------------
    # 2. VÉRIFICATEUR NATURAL-LOGIC SUR TEXTE BRUT + QUESTION (M1 + M2 + M3)
    # ------------------------------------------------------------------

    def verifier_sur_texte(self, texte_brut: str, question_brute: str) -> ResultatPlanDAG:
        dec_t = self.decodeur.decoder(texte_brut)
        dec_q = self.decodeur.decoder(question_brute)
        t_clean = dec_t.texte_normalise
        q_clean = dec_q.texte_normalise

        comp_t = self.compilateur.compiler(t_clean)
        comp_q = self.compilateur.compiler(q_clean)
        q_toks = _toks_clean(q_clean)
        q_low = norm_ascii(q_clean)

        # --- A. Vérifier d'abord les PROJECTIONS KARTTUNEN / ASPECTUELLES / IRRÉEL DU PASSÉ (CAS 1 !) ---
        best_proj: Optional[Tuple[float, ProjectionVerite]] = None
        for pj in comp_t.projections:
            p_toks = _toks_clean(pj.proposition)
            if not p_toks or not q_toks:
                continue
            ov = len(q_toks & p_toks) / float(max(1, min(len(q_toks), len(p_toks))))
            if ov >= 0.45 and (best_proj is None or ov > best_proj[0]):
                best_proj = (ov, pj)

        if best_proj is not None:
            ov, pj = best_proj
            # A1. Irréel du passé -> FAUX (jamais OBS !)
            if "irréel" in pj.justification.lower() or "contrefactuel" in pj.justification.lower():
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non (FAUX — irréel du passé) : {pj.justification} [« {pj.proposition} »].",
                    chaine_preuve=[f"Frame {pj.cible_fid} (CONTREFACTUEL) -> verdict=-1", pj.justification],
                    trust_chaine="OR",
                    confiance=0.98,
                )
            # A2. Encapsulation source sur aspectuel (ex. retard avant et encore maintenant UNIQUEMENT dans Source=vérificateur)
            if pj.verdict_reel == 0 and pj.verdict_source is not None and pj.t_avant is not None:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VRAI_DANS_SOURCE_UNIQUEMENT",
                    reponse=(
                        f"Vrai UNIQUEMENT dans le référentiel Source={pj.source} (jamais fait nu établi) : "
                        f"t_avant={pj.t_avant:+d}, t_apres={pj.t_apres:+d}. {pj.justification}"
                    ),
                    chaine_preuve=[f"Frame {pj.cible_fid} (Source={pj.source}) | t_avant={pj.t_avant:+d}, t_apres={pj.t_apres:+d}"],
                    trust_chaine="OR",
                    source_encapsulee=pj.source,
                    t_avant=pj.t_avant,
                    t_apres=pj.t_apres,
                    confiance=0.97,
                )
            # A3. Karttunen INDETERMINE (ex. NIER (0|0) + EMPECHER (-|0))
            if pj.verdict_reel == 0:
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="INDETERMINE",
                    reponse=f"INDETERMINE : {pj.justification}",
                    chaine_preuve=[f"Frame {pj.cible_fid} -> INDETERMINE (0)", pj.justification],
                    trust_chaine="OR",
                    source_encapsulee=pj.source,
                    confiance=0.97,
                )

        # --- B. Vérification par Primitives 80 + Antonymie/Équivalence M3 + Seuils horaires/numériques (CAS 2 + BoolQ !) ---
        q_frame = comp_q.frames[0] if comp_q.frames else None
        q_hour = _extract_hour(q_clean)
        best_match: Optional[Tuple[float, FrameISA, str]] = None

        # Enrichir les tokens de la question via les classes d'équivalence OR du Module 3 !
        q_toks_exp: Set[str] = set(q_toks)
        for t in list(q_toks):
            q_toks_exp |= self.graphe.classe_equivalence(t, or_uniquement=True)

        for fr in comp_t.frames:
            f_toks = _toks_clean(fr.raw_clause)
            if not f_toks:
                continue
            f_toks_exp: Set[str] = set(f_toks)
            for t in list(f_toks):
                f_toks_exp |= self.graphe.classe_equivalence(t, or_uniquement=True)

            inter = q_toks_exp & f_toks_exp
            cov = len(inter) / float(max(1, len(q_toks)))

            # Bonus fort si les primitives 80 sont identiques OU antonymes canoniques (`PERMETTRE` <-> `INTERDIRE`) !
            prim_bonus = 0.0
            prim_rel = "LEX"
            if q_frame is not None:
                if fr.primitive == q_frame.primitive and fr.primitive != "AGIR":
                    prim_bonus = 0.30
                    prim_rel = "SAME_PRIM"
                elif self.graphe.sont_antonymes(fr.primitive.lower(), q_frame.primitive.lower(), or_uniquement=True):
                    prim_bonus = 0.40
                    prim_rel = "ANTONYM_PRIM"

            # Vérifier seuil horaire (ex. "après 21h" vs question "à 22 h")
            hr_th = _extract_hour_threshold(fr.raw_clause)
            if q_hour is not None and hr_th is not None:
                op_h, h_seuil = hr_th
                in_window = (q_hour > h_seuil) if op_h == ">" else ((q_hour >= h_seuil) if op_h == ">=" else (q_hour < h_seuil))
                if in_window:
                    prim_bonus += 0.35
                    prim_rel += f"|SEUIL_H({q_hour:g}{op_h}{h_seuil:g})"

            score = cov + prim_bonus
            if best_match is None or score > best_match[0]:
                best_match = (score, fr, prim_rel)

        if best_match is None or best_match[0] < 0.22:
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="NON_MENTIONNE",
                reponse="Information absente du passage (aucune clause suffisamment ancrée).",
                trust_chaine="AUCUN",
                confiance=0.0,
            )

        sc, best_fr, rel_tag = best_match
        trace = [
            f"M1 normalisé : « {t_clean[:120]} »",
            f"M2 Frame {best_fr.fid} : Prim={best_fr.primitive} | Pol={best_fr.polarite:+d} | Mod={best_fr.modalite} | Src={best_fr.source}",
            f"M3 Alignement : {rel_tag} (score={sc:.2f})",
        ]

        # 1. Contradiction directe par primitive antonyme (`PERMETTRE` vs `INTERDIRE`, `AUGMENTER` vs `DIMINUER`)
        if "ANTONYM_PRIM" in rel_tag:
            # Si la question demande PERMETTRE (+1) et le texte pose INTERDIRE (-1) -> REFUTE !
            q_pol = q_frame.polarite if q_frame else +1
            if (best_fr.polarite < 0 and q_pol > 0) or (best_fr.polarite > 0 and q_pol < 0):
                return ResultatPlanDAG(
                    operateur="VERIF",
                    statut="VERIF_REFUTE",
                    reponse=f"Non (réfuté par {best_fr.primitive} vs {q_frame.primitive if q_frame else 'PERMETTRE'}) : « {best_fr.raw_clause} ».",
                    chaine_preuve=trace,
                    trust_chaine="OR",
                    confiance=round(min(0.98, sc), 2),
                )

        # 2. Détection fine de polarité / négation / quantificateur descendant / antonymie lexicale (FR + EN)
        q_pol = q_frame.polarite if q_frame else +1
        q_desc = bool(q_frame and q_frame.quantif == "DESCENDANT")
        f_desc = (best_fr.quantif == "DESCENDANT")

        # Vérifier antonymie lexicale OR entre les mots de contenu du frame et de la question
        lex_ant = False
        f_raw_toks = _toks_clean(best_fr.raw_clause)
        for qt in q_toks:
            for ft in f_raw_toks:
                if qt != ft and self.graphe.sont_antonymes(qt, ft, or_uniquement=True):
                    lex_ant = True
                    trace.append(f"M3 Antonyme OR : {qt} <-> {ft}")
                    break
            if lex_ant:
                break

        # Exclusivité ("only / solely / seul / uniquement") : si la question mentionne une entité hors du frame exclusif -> REFUTE
        excl_flip = False
        if re.search(r"\b(?:only|solely|exclusively|seul|seule|uniquement|seulement)\b", norm_ascii(best_fr.raw_clause)):
            # Repérer un nom propre / chiffre de la question absent du passage
            q_caps = {norm_ascii(m.group(1)) for m in re.finditer(r"(?<!^)\b([A-Z][a-z]{3,})\b", question_brute)}
            if any(c not in norm_ascii(texte_brut) for c in q_caps):
                excl_flip = True
                trace.append("Exclusivité contredite (entité absente du périmètre exclusif)")

        # Négation / incompatibilité de polarité
        pol_conflict = (best_fr.polarite < 0 and q_pol > 0) or (best_fr.polarite > 0 and q_pol < 0)
        monotone_flip = (f_desc != q_desc) and bool(re.search(r"\b(?:no|not|never|aucun|jamais|rarely|rarement|none)\b", norm_ascii(best_fr.raw_clause)))
        is_refuted = pol_conflict ^ lex_ant or excl_flip or monotone_flip

        if is_refuted:
            return ResultatPlanDAG(
                operateur="VERIF",
                statut="VERIF_REFUTE",
                reponse=f"Non, réfuté par le passage : « {best_fr.raw_clause} ».",
                chaine_preuve=trace,
                trust_chaine="OR",
                confiance=round(min(0.95, sc + 0.15), 2),
            )

        return ResultatPlanDAG(
            operateur="VERIF",
            statut="VERIF_CONFIRME",
            reponse=f"Oui, confirmé par le passage : « {best_fr.raw_clause} ».",
            chaine_preuve=trace,
            trust_chaine="OR",
            confiance=round(min(0.95, sc + 0.15), 2),
        )
