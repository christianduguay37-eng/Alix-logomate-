#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Façade unifiée du Cortex ISA V3 (Modules 1 à 6) pour `alix_logomate_pipeline.py` (100 % 0-token).

Branché en direct dans la conversation naturelle d'Alix :
  - M1 nettoie le signal brut français/québécois (fautes, homophones, mots collés) sans commande spéciale.
  - M5 s'active automatiquement quand on colle un vrai texte (ou qu'on demande un avis critique naturel)
    et garde ce texte en mémoire (`texte_actif`) pour plusieurs questions de suivi !
  - M4 répond aux questions posées avec un texte collé OU en suivi multi-tours sur `texte_actif`
    (Karttunen, CESSER, irréel du passé, portée négation, MAILLON_MANQUANT — 0 invention).
"""

from __future__ import annotations

import pathlib
import re
from typing import Any, Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii
from .m1_decodeur_signal import DecodeurSignalBrut
from .m2_isa_frames import CompilateurFramesISA
from .m3_graphe_type import GrapheTypeISA
from .m4_planificateur_dag import PlanificateurDAG, ResultatPlanDAG
from .m5_audit_methodologique import AuditMethodologique, CortexAuditMethodologique, SourceEnonce
from .m6_auto_extension import BoucleAutoExtension4Tiroirs


_STOP_FOLLOWUP = frozenset({
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou", "mais", "donc",
    "que", "qui", "quoi", "dont", "est", "sont", "etait", "ont", "avec", "sans", "pour", "par",
    "dans", "sur", "sous", "ce", "cet", "cette", "ces", "son", "sa", "ses", "leur", "leurs",
    "il", "elle", "ils", "elles", "on", "nous", "vous", "je", "tu", "se", "ne", "pas", "plus",
    "estce", "peut", "peuvent", "peuton", "faut", "fautil", "doit", "doivent", "faire", "etre",
    "avoir", "rendre", "tout", "tous", "bien", "mal", "ainsi", "comme", "aussi", "tres", "vraiment",
    "texte", "passage", "article", "extrait", "discours", "selon", "fichier", "dossier", "liste",
    "dapres", "apres", "vrai", "faux", "oui", "non", "the", "is", "are", "was", "were", "does",
    "did", "can", "has", "have", "that", "this", "from", "with", "about", "what", "when", "where",
})

_RE_DEMANDE_FICHIER_OU_PC = re.compile(
    r"(?:[A-Za-z]:\\|\b[\w.-]+\.(?:md|txt|py|js|json|csv|tsv|xlsx|html|css|log|bat|xml|yaml|yml)\b|"
    r"\b(?:le\s+fichier|les\s+fichiers|ce\s+fichier|le\s+dossier|dans\s+le\s+dossier|liste\s+les\s+fichiers|"
    r"lis\s+le\s+fichier|diagnostic\s+(?:de\s+mon\s+|du\s+)?pc)\b)",
    re.I,
)

_NON_TEXTE_LIBRE_PAT = re.compile(
    r"^(?:eco:|lean:|github:|smt:|stoich:|lmh:|def\s+|class\s+|import\s+|"
    r"analyse\s+le\s+csv|audite?\s+le\s+code|verifie?\s+le\s+fichier|plan\s+projet|"
    r"ecris\s+un\s+poeme|fais\s+un\s+poeme|simule\s+un\s+scenario|explore\s+l'inconnu|"
    r"protocole\s+universel|etat\s+interne|sommeil\s+circadien|raconte\s+une\s+blague)",
    re.IGNORECASE,
)


def _content_toks(txt: str) -> Set[str]:
    return {
        w for w in re.findall(r"[a-z0-9]{3,}", norm_ascii(txt))
        if w not in _STOP_FOLLOWUP
    }


def _split_sents_simple(txt: str) -> List[str]:
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", (txt or "").strip()) if s.strip()]
    return parts


def _split_passage_et_question(raw: str) -> Optional[Tuple[str, str]]:
    """Sépare un texte collé + une question posée dessus (même sans préfixe rigide)."""
    txt = (raw or "").strip()
    if not txt:
        return None

    # Forme explicite : "... Question : ..." ou "Texte : ... Question : ..."
    m_exp = re.search(r"\bquestion\s*[:\-]\s*(.+)$", txt, re.I | re.S)
    if m_exp:
        before = txt[: m_exp.start()].strip()
        before = re.sub(r"^(?:texte|passage|extrait|article|contexte)\s*[:\-]\s*", "", before, flags=re.I).strip(" «»\"'")
        q_part = m_exp.group(1).strip(" «»\"'")
        if len(before) >= 25 and len(q_part) >= 5:
            return before, q_part

    # Forme naturelle : citation entre guillemets « ... » suivie d'une question
    m_guil = re.match(r"^[«\"](.{30,}?)[»\"]\s*[,:\-–—]?\s*(.+\?)\s*$", txt, re.S)
    if m_guil:
        return m_guil.group(1).strip(), m_guil.group(2).strip()

    # Forme naturelle multi-phrases terminée par '?' (passage >= 1 phrase longue + question finale)
    sents = _split_sents_simple(txt)
    if len(sents) >= 2 and sents[-1].endswith("?"):
        passage = " ".join(sents[:-1]).strip(" «»\"'")
        q_part = sents[-1].strip()
        # Vérifier que la première partie est bien un passage déclaratif (pas juste "Bonjour ! Comment vas-tu ?")
        if len(passage) >= 45 and not passage.endswith("?"):
            return passage, q_part
    return None


def _formater_verdict_m4(res: ResultatPlanDAG, prefix_memoire: bool = False) -> Dict[str, Any]:
    """Convertit un ResultatPlanDAG (M4) en réponse conversationnelle en prose fluide + statut pipeline."""
    from cerveau_raisonnement.prose_raisonnement_0token import rediger_verdict_m4_prose

    st_map = {
        "VERIF_CONFIRME": ("PROUVE", 1),
        "VRAI_DANS_SOURCE_UNIQUEMENT": ("PROUVE", 1),
        "HYPOTHESE_GRAPHE": ("PROUVE", 1),
        "VERIF_REFUTE": ("REFUTE", -1),
        "INDETERMINE": ("ABSTENTION", 0),
        "MAILLON_MANQUANT": ("ABSTENTION", 0),
        "NON_MENTIONNE": ("ABSTENTION", 0),
    }
    st_pipe, signe = st_map.get(res.statut, ("PROUVE", 1))
    prose = rediger_verdict_m4_prose(res, prefix_memoire=prefix_memoire)
    return {
        "mode": f"ISA_V3/VERIF/{res.statut}",
        "statut_pipeline": st_pipe,
        "signe_logique": signe,
        "synthese": prose,
        "faits": [res.reponse] + res.chaine_preuve[:2],
        "data": {
            "statut_isa": res.statut,
            "trust_chaine": res.trust_chaine,
            "confiance": res.confiance,
            "source_encapsulee": res.source_encapsulee,
            "maillon_manquant": res.maillon_manquant,
            "t_avant": res.t_avant,
            "t_apres": res.t_apres,
        },
    }


class CortexISAV3:
    """Orchestre M1 (Signal) -> M2 (ISA 80 + Karttunen) -> M3 (Graphe Typé) -> M4 (DAG) -> M5 (Audit N5-N6) -> M6."""

    def __init__(self, ledger_path: Optional[pathlib.Path] = None) -> None:
        self.m1 = DecodeurSignalBrut()
        self.m2 = CompilateurFramesISA()
        self.m3 = GrapheTypeISA(charger_socle_or=True)
        self.m4 = PlanificateurDAG(graphe=self.m3, decodeur=self.m1, compilateur=self.m2, max_hops=4)
        self.m5 = CortexAuditMethodologique(decodeur=self.m1, compilateur=self.m2)
        self.m6 = BoucleAutoExtension4Tiroirs(
            ledger_path=ledger_path, decodeur=self.m1, compilateur=self.m2, graphe=self.m3
        )
        # Mémoire conversationnelle multi-tours du texte actif (collé ou audité)
        self.texte_actif: Optional[str] = None
        self.audit_actif: Optional[AuditMethodologique] = None

    def definir_texte_actif(self, texte: str) -> AuditMethodologique:
        """Mémorise un texte pour les tours de conversation suivants et calcule son audit M5."""
        self.texte_actif = (texte or "").strip()
        self.audit_actif = self.m5.auditer(self.texte_actif)
        return self.audit_actif

    def effacer_texte_actif(self) -> None:
        self.texte_actif = None
        self.audit_actif = None

    def _reponse_audit(self, texte: str, auto_detecte: bool = False) -> dict:
        from cerveau_raisonnement.prose_raisonnement_0token import rediger_audit_m5_prose

        aud = self.definir_texte_actif(texte)
        corps = rediger_audit_m5_prose(aud)
        pied = (
            "\n\nJ'ai gardé ce texte en mémoire : tu peux maintenant me poser des questions dessus, "
            "me demander un résumé, ses sources ou un contre-exemple (dis « oublie le texte » quand tu veux changer de sujet)."
        )
        return {
            "mode": "ISA_V3/AUDIT_METHODOLOGIQUE_AUTO" if auto_detecte else "ISA_V3/AUDIT_METHODOLOGIQUE",
            "statut_pipeline": "PROUVE",
            "signe_logique": 1,
            "synthese": corps + pied,
            "faits": [
                f"Strates={len(aud.strates_par_phrase)}",
                f"Sources={len(aud.sources_citees)}",
                f"Sauts={len(aud.sauts_illegaux)}",
                f"AnglesMorts={len(aud.angles_morts)}",
            ],
            "data": {
                "strates": aud.strates_par_phrase,
                "sources_citees": aud.sources_citees,
                "sauts_illegaux": [s.code for s in aud.sauts_illegaux],
                "angles_morts": [a.code for a in aud.angles_morts],
                "contre_exemples": aud.contre_exemples_minimaux,
                "texte_memorise": True,
            },
        }

    def executer_demande(self, raw_q: str, analyseur_v2: Any = None) -> Optional[dict]:
        """Passe 1 : commandes explicites (audit naturel, arbitrage multi-sources, oubli) + suivi multi-tours sur texte actif."""
        q = (raw_q or "").strip()
        if not q:
            return None
        q_low = norm_ascii(q)

        # 0. Oublier / fermer le texte en mémoire
        if re.match(
            r"^(?:oublie|efface|ferme|vide|lache|laisse\s+tomber)\s+(?:le\s+|ce\s+)?(?:texte|passage|article|extrait|document)|"
            r"^(?:nouveau\s+sujet|on\s+change\s+de\s+sujet|change\s+de\s+sujet)\s*[.!?]*$",
            q_low,
        ):
            etait_actif = self.texte_actif is not None
            self.effacer_texte_actif()
            msg = (
                "C'est fait : j'ai libéré le texte en mémoire. On repart sur une ardoise propre !"
                if etait_actif
                else "Je n'avais aucun texte en mémoire en ce moment — tu peux m'en coller un ou me parler normalement."
            )
            return {
                "mode": "ISA_V3/MEMOIRE_TEXTE_EFFACEE",
                "statut_pipeline": "PROUVE",
                "signe_logique": 1,
                "synthese": msg,
                "faits": ["texte_actif=None"],
                "data": {"texte_memorise": False},
            }

        # 1. Audit méthodologique Niveau 5 -> 6 (préfixes techniques OU formulations naturelles FR !)
        m_aud = re.match(
            r"^(?:audit\s+m[eé]thodologique|audit\s+niveau\s+[56]|audit\s+cadre|angles?\s+morts?\s+(?:dans|de)|"
            r"falsifie\s+ce\s+texte|d[eé]monte\s+(?:cet\s+argument|ce\s+texte|ce\s+discours|[çc]a)|"
            r"tu\s+penses?\s+quoi\s+de\s+(?:ce\s+texte|cet\s+extrait|cet\s+article|[çc]a)|"
            r"que\s+penses[- ]tu\s+de\s+(?:ce\s+texte|cet\s+extrait|cet\s+article)|"
            r"analyse\s+critique(?:\s+de)?|v[eé]rifie\s+(?:ce\s+texte|cet\s+article)|lis\s+(?:ce\s+texte|[çc]a))\s*[:\-\n]\s*(.+)$",
            q,
            re.I | re.S,
        )
        if m_aud:
            cible = m_aud.group(1).strip(" «»\"'")
            if len(cible) >= 20:
                return self._reponse_audit(cible, auto_detecte=False)

        # 2. Arbitrage Multi-Sources explicite ("Source A (...) : ... Source B (...) : ...")
        srcs = list(re.finditer(
            r"source\s+([A-Za-z0-9_-]+)\s*(?:\(([^)]*)\))?\s*[:\-]\s*[«\"]?([^»\"\n]+)[»\"]?",
            q,
            re.I,
        ))
        if len(srcs) >= 2:
            parsed = []
            for m in srcs:
                nom = f"Source {m.group(1)}"
                meta = (m.group(2) or "").strip()
                yr_m = re.search(r"\b(19\d{2}|20\d{2})\b", meta)
                yr = yr_m.group(1) if yr_m else ""
                parsed.append(SourceEnonce(nom=nom, date=yr, perimetre=meta, texte=m.group(3).strip()))
            lines = ["Voici ce que donne la comparaison de ces sources :"]
            verdicts = []
            for i in range(len(parsed)):
                for j in range(i + 1, len(parsed)):
                    arb = self.m5.arbitrer_sources(parsed[i], parsed[j])
                    verdicts.append({"a": arb.source_a, "b": arb.source_b, "verdict": arb.verdict})
                    lines.append(f"Entre {arb.source_a} et {arb.source_b} : {arb.explication}")
            return {
                "mode": "ISA_V3/ARBITRAGE_MULTI_SOURCES",
                "statut_pipeline": "PROUVE",
                "signe_logique": 1,
                "synthese": "\n\n".join(lines),
                "faits": [f"{v['a']} vs {v['b']}: {v['verdict']}" for v in verdicts],
                "data": {"arbitrages": verdicts},
            }

        # 3. Suivi conversationnel multi-tours sur le texte déjà gardé en mémoire (`self.texte_actif`)
        if self.texte_actif:
            follow = self._traiter_suivi_texte_actif(q, analyseur_v2=analyseur_v2)
            if follow is not None:
                return follow

        return None

    def _traiter_suivi_texte_actif(self, q: str, analyseur_v2: Any = None) -> Optional[dict]:
        """Répond naturellement aux questions de suivi portant sur `self.texte_actif` (sans capturer les sujets sans lien !)."""
        if not self.texte_actif:
            return None
        # Ne JAMAIS capturer une commande fichier/PC ("Lis le fichier README.md et résume-le...") ni un dilemme philosophique ouvert !
        if _RE_DEMANDE_FICHIER_OU_PC.search(q):
            return None
        dec_q = self.m1.decoder(q)
        q_clean = dec_q.texte_normalise
        q_low = norm_ascii(q_clean)
        aud = self.audit_actif or self.m5.auditer(self.texte_actif)

        # 3A. Commandes courtes de suivi sur le texte en mémoire (résumé, angles morts, sources, sauts, contre-exemples)
        q_raw_low = norm_ascii(q)
        if len(q_clean) <= 130:
            if re.search(
                r"\b(?:resume[- ]le|resume[- ]moi|resume\s+(?:ca|ce\s+texte|l'article)|fais(?:\s*[- ]\s*moi)?\s+un\s+resume|"
                r"un\s+resume|synthetise(?:[- ]le)?|synthese(?:\s+du\s+texte)?|en\s+bref|en\s+resume)\b",
                q_raw_low,
            ) or re.search(
                r"\b(?:resume[- ]le|resume[- ]moi|fais(?:\s*[- ]\s*moi)?\s+un\s+resume|synthetise|en\s+bref)\b",
                q_low,
            ):
                obs_l = [sp["phrase"] for sp in aud.strates_par_phrase if sp["strate"] in ("OBS", "DEF", "MEC")]
                norm_l = [sp["phrase"] for sp in aud.strates_par_phrase if sp["strate"] in ("NORM", "EXT")]
                p_res: List[str] = []
                if obs_l:
                    p_res.append("En résumé, le texte s'appuie d'abord sur ces constats : " + " ".join(obs_l))
                if norm_l:
                    p_res.append("Il en conclut ensuite cette prescription : " + " ".join(norm_l))
                if aud.sources_citees:
                    s_txt = ", ".join(
                        f"{s['source']} (juge et partie)" if "JUGE_ET_PARTIE" in s.get("statut", "") else s["source"]
                        for s in aud.sources_citees[:4]
                    )
                    p_res.append(f"Ces éléments s'appuient sur {s_txt}, qu'il faut distinguer des faits établis indépendamment.")
                return {
                    "mode": "ISA_V3/SUIVI_RESUME",
                    "statut_pipeline": "PROUVE",
                    "signe_logique": 1,
                    "synthese": "\n\n".join(p_res) or "Je garde ce texte en mémoire, mais il est trop court pour être résumé davantage.",
                    "faits": [f"OBS={len(obs_l)}", f"NORM={len(norm_l)}", f"Sources={len(aud.sources_citees)}"],
                    "data": {"texte_memorise": True},
                }

            if re.search(r"\b(?:angles?\s+morts?|biais|pieges?|failles?|sauts?\s+(?:logiques?|illegaux)|demonte[- ]le|audite[- ]le)\b", q_low):
                from cerveau_raisonnement.prose_raisonnement_0token import rediger_audit_m5_prose
                return {
                    "mode": "ISA_V3/SUIVI_AUDIT",
                    "statut_pipeline": "PROUVE",
                    "signe_logique": 1,
                    "synthese": rediger_audit_m5_prose(aud),
                    "faits": [f"Sauts={len(aud.sauts_illegaux)}", f"AnglesMorts={len(aud.angles_morts)}"],
                    "data": {"sauts_illegaux": [s.code for s in aud.sauts_illegaux], "angles_morts": [a.code for a in aud.angles_morts]},
                }

            if re.search(r"\b(?:contre[- ]exemples?|comment\s+(?:le\s+)?falsifier|comment\s+prouver\s+le\s+contraire)\b", q_low):
                ce_clean = [re.sub(r"^Contre-exemple\s+minimal\s+OBS\s*(?:\([^)]+\))?\s*:\s*", "", c).strip().rstrip(".") for c in aud.contre_exemples_minimaux]
                return {
                    "mode": "ISA_V3/SUIVI_POPPER",
                    "statut_pipeline": "PROUVE",
                    "signe_logique": 1,
                    "synthese": "Pour falsifier ou mettre à l'épreuve ce texte, voici les vérifications minimales à faire : " + " ; ou encore ".join(ce_clean) + ".",
                    "faits": aud.contre_exemples_minimaux[:2],
                    "data": {"contre_exemples": aud.contre_exemples_minimaux},
                }

            if re.search(r"\b(?:quelles?\s+sont\s+les\s+sources?|qui\s+parle|qui\s+affirme|sources?\s+citees?)\b", q_low):
                if aud.sources_citees:
                    src_l = []
                    for s in aud.sources_citees:
                        role = "qui est ici juge et partie" if "JUGE_ET_PARTIE" in s.get("statut", "") else "citée comme source externe"
                        src_l.append(f"{s['source']} ({role}), à propos de « {s['enonce']} »")
                    prose_src = "Dans ce texte, on retrouve " + " ; ainsi que ".join(src_l) + "."
                else:
                    prose_src = "Aucune source externe n'est citée dans ce passage : tout y est affirmé directement par l'auteur."
                return {
                    "mode": "ISA_V3/SUIVI_SOURCES",
                    "statut_pipeline": "PROUVE",
                    "signe_logique": 1,
                    "synthese": prose_src,
                    "faits": [s["source"] for s in aud.sources_citees],
                    "data": {"sources_citees": aud.sources_citees},
                }

        # 3B. Question naturelle portant sur le texte en mémoire (référence explicite OU recoupement lexical réel)
        ref_explicite = bool(re.search(
            r"\b(?:d'apres\s+le\s+texte|selon\s+le\s+texte|dans\s+(?:le|ce)\s+texte|selon\s+l'article|dans\s+cet\s+extrait|"
            r"le\s+texte\s+dit[- ]il|est-ce\s+que\s+le\s+texte)\b",
            q_low,
        ))
        est_question = q_clean.endswith("?") or bool(re.match(
            r"^(?:est-ce\s+que|peut-on|pouvons-nous|a-t-il|a-t-elle|ont-ils|ont-elles|y\s+a-t-il|"
            r"qui\s+|quoi\s+|quand\s+|ou\s+|combien\s+|pourquoi\s+|is\s+|are\s+|was\s+|were\s+|does\s+|did\s+|can\s+)",
            q_low,
        ))
        if not (ref_explicite or est_question):
            return None

        # Vérifier qu'on ne capture PAS un nouveau texte long collé au tour suivant !
        if len(_split_sents_simple(q_clean)) >= 2 and len(q_clean) >= 130:
            return None

        q_toks = _content_toks(q_clean)
        t_toks = _content_toks(self.texte_actif)
        # Enrichir via classes d'équivalence OR du Module 3 pour reconnaître les paraphrases canoniques
        q_toks_exp = set(q_toks)
        for tok in list(q_toks):
            q_toks_exp |= self.m3.classe_equivalence(tok, or_uniquement=True)
        overlap = q_toks_exp & t_toks
        # Exiger soit une référence explicite au texte, soit un vrai recouvrement lexical (au moins 1 mot >= 5 car. ou >= 2 mots)
        overlap_significatif = [w for w in overlap if len(w) >= 5]
        if not ref_explicite and not (len(overlap) >= 2 or len(overlap_significatif) >= 1):
            # Question sans vrai lien avec le texte en mémoire -> laisser passer au reste d'Alix !
            return None

        # Si V2 a un puzzle structuré exact (comparaison, suivi d'état, transfert), en profiter
        if analyseur_v2 is not None and hasattr(analyseur_v2, "comprendre_passage"):
            rc = analyseur_v2.comprendre_passage(self.texte_actif, q_clean)
            if rc.statut in (
                "INFERENCE_TRANSITIVE", "CONTRADICTION_TEXTE", "MODUS_PONENS", "MODUS_TOLLENS",
                "EXCEPTION_APPLIQUEE", "SUIVI_ETAT", "TRANSFERT_POSSESSION", "ROLE_PASSIF", "INFERENCE_CAUSALE",
            ):
                fmt = analyseur_v2._format_comprehension(rc)
                fmt["statut_pipeline"] = "REFUTE" if "CONTRADICTION" in rc.statut else "PROUVE"
                fmt["signe_logique"] = -1 if fmt["statut_pipeline"] == "REFUTE" else 1
                return fmt

        res_m4 = self.m4.verifier_sur_texte(self.texte_actif, q_clean)
        return _formater_verdict_m4(res_m4, prefix_memoire=True)

    def auto_analyser_texte_libre(self, raw_q: str) -> Optional[dict]:
        """Passe 2 (après `analyseur_discours` V2) : capture naturelle SANS PRÉFIXE d'un texte collé (seul ou + question)."""
        q = (raw_q or "").strip()
        if not q or _NON_TEXTE_LIBRE_PAT.match(q):
            return None

        # Cas A : Passage collé + question posée dans le même message (sans mot-clé secret !)
        split_pq = _split_passage_et_question(q)
        if split_pq is not None:
            passage, q_part = split_pq
            # Mémoriser aussi le passage pour que Christian puisse enchaîner d'autres questions juste après !
            self.definir_texte_actif(passage)
            res_m4 = self.m4.verifier_sur_texte(passage, q_part)
            out = _formater_verdict_m4(res_m4, prefix_memoire=False)
            out["synthese"] += (
                "\n\n💬 *J'ai gardé ce passage en mémoire : tu peux poser d'autres questions dessus ou demander ses angles morts.*"
            )
            return out

        # Cas B : Texte déclaratif collé tout seul (>= 2 phrases & >= 160 car., OU >= 3 phrases & >= 110 car., sans '?')
        sents = _split_sents_simple(q)
        if not q.endswith("?") and ((len(sents) >= 2 and len(q) >= 160) or (len(sents) >= 3 and len(q) >= 110)):
            return self._reponse_audit(q, auto_detecte=True)
        # Argument court avec saut conclusif (« donc il faut imposer... »)
        if (
            not q.endswith("?")
            and len(sents) >= 2
            and len(q) >= 70
            and re.search(r"\b(?:donc|il\s+faut\s+donc|par\s+consequent)\b", q, re.I)
        ):
            return self._reponse_audit(q, auto_detecte=True)

        return None
