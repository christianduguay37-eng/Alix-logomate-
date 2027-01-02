#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moteur de Suivi Conversationnel Multi-Tours 0-Token (`moteur_dialogue_multitours.py`).

100 % ZÉRO TOKEN · 0 GPU · 0 HALLUCINATION · ANCRÉ SUR LES PREUVES RÉELLES DE LA SESSION.

Transforme `MemoireTravailConversation` en véritable moteur de fil conversationnel sur 20 tours :
  1. **Pile de sujets restaurable** : chaque sujet discuté conserve sa `FicheConcept2D`, sa dernière
     réponse, ses faits prouvés, son organe source et des curseurs anti-répétition (`idx_exemple`,
     `idx_profondeur`). On peut dire « reviens sur le CELI » 10 tours plus tard.
  2. **Justification transparente & doute** (*« pourquoi tu dis ça ? »*, *« t'es sûre ? »*,
     *« sur quoi tu te bases ? »*) : fonctionne sur N'IMPORTE quel tour (fiche, calcul, diagnostic,
     pont EWLD, audit M5, abstention) en citant les vrais faits prouvés et le niveau de certitude.
  3. **Réécriture riche de la dernière sortie** :
     - Formats : « en une phrase », « en 3 points / en liste », « plus court », « plus détaillé ».
     - Registre / ton : « plus formel / vouvoie », « plus familier / tutoie », « plus direct ».
     - Ajouts sur courriel : « ajoute que je suis disponible lundi matin », « précise que ... ».
  4. **Anaphores étendues (réécriture vers le pipeline 0-token)** :
     - « Et comment empêcher/éviter ça ? » -> EWLD intervention sur le sujet actif.
     - « Et si ça augmente / diminue / s'arrête ? » -> EWLD cascade sur le sujet actif.
     - « Et ça sert à quoi ? » / « Quels sont les risques de ça ? » -> question ancrée sur `<sujet>`.
     - « Et l'autre ? » / « Et le deuxième ? » -> bascule vers l'autre sujet comparé.
     - « C'est pas plutôt X ? » -> vérifie les mythes brûlés `M-` ou compare `<sujet>` et `X`.
     - « Développe <sous-terme> » -> approfondit un terme précis mentionné dans la réponse précédente.
  5. **Exploration progressive anti-répétition** :
     - Demander 2× « un autre exemple » ou « va plus loin » déroule les couches suivantes
       (`indicateurs` -> `liens horizontaux` -> `déterminants` -> graphe causal 3,45M) sans
       jamais répéter la même phrase, puis dit honnêtement quand le tour vérifié est complet.
  6. **Navigation du fil de session** :
     - « Résume notre discussion » / « On est rendu où ? » / « De quoi on parlait ? »
     - « Reviens sur <sujet> » / « Pour revenir à <sujet> »
     - « Changeons de sujet » / « Passons à autre chose »
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from alix_2d_schema import FicheConcept2D, norm_ascii


_NOISY_LINK_RE = re.compile(
    r"wikip|wikimedia|\bhal\b|\bdoaj\b|\barxiv\b|\bpubmed\b|\bopenalex\b|cartouche|\bfiche\b|http",
    re.I,
)

_STOP_RESUMER = {
    "bonjour", "salut", "allo", "merci", "ok", "okay", "cool", "parfait", "super",
    "change", "remplace", "mets", "fais", "plus", "court", "simple", "exemple",
    "pourquoi", "vraiment", "sure", "certain", "resume", "recapitule", "reviens",
}


def _nettoyer_concept_court(concept: str) -> str:
    court = re.sub(r"\s*\([^)]*\)", "", (concept or "")).strip()
    return court or (concept or "").strip()


def _phrases_propres(texte: str) -> List[str]:
    clean = re.sub(r"\s+", " ", (texte or "").strip())
    if not clean:
        return []
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+", clean) if len(p.strip()) >= 8]


def _humaniser_source_preuve(organe: str, statut: str, fiche: Optional[FicheConcept2D] = None) -> str:
    """Traduit l'origine technique d'une preuve en français naturel sans jamais fuiter de jargon interne."""
    org = (organe or "").lower()
    if statut == "ABSTENTION":
        return "une abstention volontaire, parce que je n'avais pas assez d'éléments vérifiés pour affirmer sans inventer"
    if "calcul" in org or "competence_operationnelle" in org or "sympy" in org:
        return "un calcul déterministe exact appliqué directement aux chiffres donnés"
    if "diagnostic" in org:
        return "un raisonnement par élimination causale sur les symptômes présents et absents"
    if "ewld" in org or "pont" in org or "cascade" in org or "intervention" in org:
        return "un chaînage causal vérifié étape par étape entre les notions reliées"
    if "isa_v3" in org or "discours" in org or "audit" in org:
        return "l'analyse logique directe de la structure du texte que tu m'as fourni"
    if "scenarios" in org:
        return "une simulation numérique locale sur les paramètres posés"
    if "procedurale" in org or "pratique" in org:
        return "une procédure pratique structurée étape par étape"
    if "identite" in org or "memoire_propre" in org:
        return "ce que tu m'as confié dans notre mémoire de travail et ma mémoire propre"
    if fiche is not None:
        return f"mes savoirs vérifiés sur « {_nettoyer_concept_court(fiche.concept)} »"
    return "les éléments vérifiés mobilisés au tour précédent"


def _est_courriel(texte: str) -> bool:
    low = (texte or "").lower()
    return low.startswith("objet :") or "\nbonjour" in low or "\ncher " in low or "\nchère " in low


# ==============================================================================
# 1. TRANSFORMATIONS DE FORMAT & DE TON SUR LA DERNIÈRE SORTIE
# ==============================================================================

def _en_une_phrase(texte: str) -> str:
    if _est_courriel(texte):
        lignes = [ln.strip() for ln in texte.splitlines() if ln.strip()]
        corps = [
            ln for ln in lignes
            if not re.match(r"^(?:objet\s*:|bonjour|salut|all[oô]|cordialement|merci\s+beaucoup|salutations|\[)", ln, re.I)
        ]
        if corps:
            ph = _phrases_propres(" ".join(corps))
            s = ph[0] if ph else corps[0]
            return s
    ph = _phrases_propres(texte)
    s = ph[0] if ph else texte.strip()
    if len(s) > 220:
        s_clean = re.sub(r"\s*\([^)]{18,}\)", "", s)
        s_clean = re.sub(r"\s+", " ", s_clean).strip()
        if len(s_clean) <= 240:
            return s_clean
        m_cut = re.search(r"[;—]", s_clean[70:230])
        if m_cut:
            return s_clean[: 70 + m_cut.start()].rstrip(" ,;:-") + "."
        return s_clean[:220].rsplit(" ", 1)[0].rstrip(" ,;:-") + "."
    return s


def _en_points_cles(texte: str, max_points: int = 4) -> str:
    if _est_courriel(texte):
        lignes = [ln.strip() for ln in texte.splitlines() if ln.strip()]
        objet = next((ln for ln in lignes if ln.lower().startswith("objet :")), "")
        corps = [
            ln for ln in lignes
            if not re.match(r"^(?:objet\s*:|bonjour|salut|all[oô]|cordialement|merci\s+beaucoup|salutations|\[)", ln, re.I)
        ]
        pts = _phrases_propres(" ".join(corps))[:max_points]
        if objet:
            pts = [objet] + pts[: max(1, max_points - 1)]
        return "\n".join(f"- {p}" for p in pts) if pts else texte

    # Découper en phrases ou clauses propres
    ph = _phrases_propres(texte)
    if len(ph) <= 1 and len(texte) > 100:
        clauses = [c.strip(" ;,.") for c in re.split(r"[;:]\s+|\s+—\s+", texte.strip()) if len(c.strip()) >= 15]
        if len(clauses) >= 2:
            ph = [c[0].upper() + c[1:] + ("." if not c.endswith((".", "!", "?")) else "") for c in clauses]
    pts = ph[:max_points]
    if not pts:
        return texte.strip()
    return "\n".join(f"- {p}" for p in pts)


def _changer_ton_sortie(texte: str, cible: str) -> str:
    """Ajuste le registre (formel / familier / direct) d'un courriel ou d'une réponse sans altérer les faits."""
    out = texte.strip()
    if cible == "FORMEL":
        out = re.sub(r"(?im)^(?:salut|all[oô]|hey)\s+([^,\n]+),?", r"Bonjour \1,", out)
        out = re.sub(r"(?im)^bonjour\s+\[pr[ée]nom\],?", "Bonjour Madame, Monsieur,", out)
        out = re.sub(r"\best[- ]ce que tu pourrais\b", "seriez-vous en mesure de", out, flags=re.I)
        out = re.sub(r"\btu peux\b", "vous pouvez", out, flags=re.I)
        out = re.sub(r"\btu veux\b", "vous souhaitez", out, flags=re.I)
        out = re.sub(r"\bje m'excuse\b", "je vous prie d'accepter mes excuses", out, flags=re.I)
        out = re.sub(r"\bmerci beaucoup\b", "Je vous remercie par avance", out, flags=re.I)
        out = re.sub(r"(?im)^(?:a plus|à plus|merci|salut),?\s*$", "Veuillez agréer mes salutations distinguées,", out)
        out = re.sub(r"\[Ton nom\]", "[Votre nom]", out)
        if _est_courriel(out) and not re.search(r"cordialement|salutations distingu", out, re.I):
            out = out.rstrip() + "\n\nCordialement,\n[Votre nom]"
        return out

    if cible == "FAMILIER":
        out = re.sub(r"(?im)^bonjour\s+(?:madame,\s*monsieur|\[nom\]),?", "Salut [Prénom],", out)
        out = re.sub(r"(?im)^bonjour\s+([^,\n]+),?", r"Salut \1,", out)
        out = re.sub(r"\bSerait-il possible de\b", "Est-ce que ça t'irait qu'on puisse", out)
        out = re.sub(r"\bserait-il possible de\b", "est-ce que ça t'irait qu'on puisse", out, flags=re.I)
        out = re.sub(r"\bje vous prie d'accepter mes excuses\b", "désolé", out, flags=re.I)
        out = re.sub(r"\bje m'excuse pour ce changement\b", "désolé pour le changement", out, flags=re.I)
        out = re.sub(r"\bveuillez agr[ée]er mes salutations distingu[ée]es,?", "Merci beaucoup,", out, flags=re.I)
        out = re.sub(r"(?im)^cordialement,?", "Merci beaucoup,", out)
        out = re.sub(r"\[Votre nom\]", "[Ton nom]", out)
        return out

    if cible == "DIRECT":
        if _est_courriel(out):
            out = re.sub(r"(?i)je (?:m'excuse|vous prie d'accepter mes excuses)[^.!?\n]*[.!?]\s*", "", out)
            out = re.sub(r"(?i)merci d'avance pour votre compr[ée]hension[.!?]?\s*", "", out)
            out = re.sub(r"\n{3,}", "\n\n", out)
            return out.strip()
        return _en_une_phrase(out)

    return out


def _ajouter_precision_sortie(texte: str, ajout: str) -> str:
    """Insère proprement une précision demandée dans un courriel ou à la fin d'une sortie."""
    a = ajout.strip().rstrip(".")
    if not a:
        return texte
    phrase = a[0].upper() + a[1:] + "."
    if _est_courriel(texte):
        m_fin = re.search(r"\n\s*(?:cordialement|merci beaucoup|salutations|veuillez agr[ée]er)", texte, re.I)
        if m_fin:
            avant = texte[: m_fin.start()].rstrip()
            apres = texte[m_fin.start() :]
            return f"{avant}\n\n{phrase}{apres}"
    return f"{texte.rstrip()} {phrase}"


# ==============================================================================
# 2. MOTEUR PRINCIPAL DE SUIVI CONVERSATIONNEL MULTI-TOURS
# ==============================================================================

class MoteurDialogueMultiTours:
    """Orchestre le suivi multi-tours 0-token (anaphores, justifications, navigation, anti-répétition)."""

    # ------------------------------------------------------------------
    # A. RÉSOLUTION D'ANAPHORES ÉTENDUES (réécriture avant pipeline)
    # ------------------------------------------------------------------

    @staticmethod
    def resoudre_anaphore_etendue(mem: Any, question: str) -> Optional[str]:
        """Résout les relances anaphoriques naturelles vers une question autonome propre."""
        raw = (question or "").strip()
        qa = norm_ascii(raw)
        if not qa or len(qa) > 120:
            return None

        sujet = _nettoyer_concept_court(mem.dernier_concept or "")

        # 1. « Compare avec ce qu'on vient de dire / les deux derniers sujets »
        if re.match(
            r"^(?:et\s+)?(?:compare(?:r)?|quelle?\s+(?:est\s+la\s+)?diff[ée]rence)\s+"
            r"(?:entre\s+)?(?:les\s+deux(?:\s+derniers?(?:\s+sujets?)?)?|avec\s+ce\s+qu'on\s+(?:vient\s+de\s+dire|disait(?:\s+tant[oô]t)?)|ca\s+avec\s+avant)[\s?!.]*$",
            qa,
        ):
            if len(mem.concepts_recents) >= 2:
                a, b = mem.concepts_recents[-2], mem.concepts_recents[-1]
                return f"Quelle est la différence entre {a} et {b} ?"

        # 2. « Quel rapport avec <sujet antérieur> ? » ou « Quel lien avec ce qu'on disait tantôt ? »
        m_rap_prev = re.match(
            r"^(?:et\s+)?(?:quel\s+(?:est\s+le\s+)?)?(?:lien|rapport)\s+avec\s+"
            r"(?:ce\s+qu'on\s+(?:vient\s+de\s+dire|disait(?:\s+tant[oô]t)?|a\s+vu(?:\s+tant[oô]t|\s+avant)?)|le\s+sujet\s+d'avant|avant)[\s?!.]*$",
            qa,
        )
        if m_rap_prev and len(mem.concepts_recents) >= 2:
            a, b = mem.concepts_recents[-2], mem.concepts_recents[-1]
            return f"Quel est le lien entre {a} et {b} ?"

        m_rap_x = re.match(
            r"^(?:et\s+)?(?:quel\s+(?:est\s+le\s+)?)?(?:lien|rapport)\s+avec\s+(?:le\s+|la\s+|l'|les\s+)?(.+?)\s*[?.!]*$",
            raw,
            re.I,
        )
        if m_rap_x and sujet:
            cible = m_rap_x.group(1).strip(" ?!.,;")
            if len(cible) >= 2 and norm_ascii(cible) != norm_ascii(sujet):
                return f"Quel est le lien entre {sujet} et {cible} ?"

        # 3. « Et l'autre ? » / « Et le deuxième ? » (après 2 concepts récents)
        if re.match(
            r"^(?:et\s+)?(?:l'autre|le\s+deuxieme|la\s+deuxieme|le\s+second|la\s+seconde|parle[- ]moi\s+de\s+l'autre)[\s?!.]*$",
            qa,
        ):
            if len(mem.concepts_recents) >= 2:
                autre = mem.concepts_recents[-2]
                return f"Explique {autre}."

        if not sujet:
            return None

        # 4. Relance intervention EWLD : « Comment empêcher / éviter / réduire ça ? »
        m_emp = re.match(
            r"^(?:et\s+)?(?:comment|que\s+faire\s+pour)\s+(empecher|eviter|reduire|limiter|stopper|freiner|favoriser|augmenter)\s+(?:ca|cela|ce\s+phenomene|ce\s+probleme)[\s?!.]*$",
            qa,
        )
        if m_emp:
            verbe = m_emp.group(1)
            return f"Comment {verbe} {sujet} ?"

        # 5. Relance simulation cascade EWLD : « Et si ça augmente / diminue / s'arrête ? »
        m_sim = re.match(
            r"^(?:et\s+)?(?:si|que\s+se\s+passe-t-il\s+si|qu'arrive-t-il\s+si)\s+(?:ca|cela|il|elle)\s+"
            r"(augmente|monte|grimpe|double|diminue|baisse|chute|s'arrete|disparait|cesse|manque)[\s?!.]*$",
            qa,
        )
        if m_sim:
            verbe = m_sim.group(1)
            return f"Et si {sujet} {verbe} ?"

        # 6. « Et ça sert à quoi ? » / « À quoi ça sert ? » / « Quels sont les risques / effets / causes de ça ? »
        if re.match(
            r"^(?:et\s+)?(?:(?:a|à)\s+quoi\s+(?:ca|cela)\s+sert|(?:ca|cela)\s+sert\s+(?:a|à)\s+quoi)[\s?!.]*$",
            qa,
        ):
            return f"À quoi sert {sujet} ?"

        m_asp = re.match(
            r"^(?:et\s+)?(?:quels?\s+sont\s+les?\s+|c'est\s+quoi\s+les?\s+)?(risques?|effets?|causes?|consequences?|avantages?|limites?)\s+(?:de\s+(?:ca|cela)|associes?|principaux?)?[\s?!.]*$",
            qa,
        )
        if m_asp:
            aspect = m_asp.group(1)
            return f"Quels sont les {aspect} de {sujet} ?"

        # 7. « Et <X> ? » ultra-court juste après un sujet comparable (ex. « C'est quoi un CELI ? » -> « Et le REER ? »)
        m_et_x = re.match(
            r"^et\s+(?:pour\s+)?(?:le\s+|la\s+|l'|les\s+|un\s+|une\s+)?([A-Za-zÀ-ÿ0-9' -]{2,36})\s*\?+$",
            raw,
            re.I,
        )
        if m_et_x:
            cand = m_et_x.group(1).strip(" ?!.,;")
            cn = norm_ascii(cand)
            if (
                cn
                and cn not in {"ca", "cela", "toi", "moi", "vous", "nous", "maintenant", "ensuite", "apres", "puis", "alors", "donc", "pourquoi", "comment", "combien", "ou", "quand", "si"}
                and not re.match(r"^(?:si|pourquoi|comment|par rapport|l'autre|le deuxieme|la deuxieme)\b", cn)
                and not re.match(r"^(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)\b", cn)
                and len(cn.split()) <= 4
            ):
                return f"C'est quoi {cand} ?"

        # 8. « Développe <sous-terme> » / « C'est quoi <sous-terme> que tu viens de mentionner ? »
        m_dev = re.match(
            r"^(?:developpe|explique(?:[- ]moi)?\s+(?:plus|mieux)?|parle[- ]moi\s+(?:plus\s+)?de|c'est\s+quoi\s+(?:ce\s+|cette\s+|le\s+|la\s+|l')?)\s+"
            r"([A-Za-zÀ-ÿ0-9' -]{3,42}?)(?:\s+(?:que\s+tu\s+viens\s+de\s+(?:dire|citer|mentionner)|dont\s+tu\s+parles|dans\s+ta\s+reponse))?[\s?!.]*$",
            raw,
            re.I,
        )
        if m_dev and re.search(r"que\s+tu\s+viens\s+de|dont\s+tu\s+parles|dans\s+ta\s+reponse|^developpe\b", qa):
            terme = m_dev.group(1).strip(" ?!.,;")
            tn = norm_ascii(terme)
            if tn and tn not in {"ca", "cela", "ce point", "ce point-la", "plus", "un peu"} and len(tn.split()) <= 4:
                return f"Explique {terme}."

        # 9. « C'est pas plutôt X ? » / « C'est pas X plutôt ? »
        m_plutot = re.match(
            r"^(?:mais\s+)?(?:ce\s+n'est|c'est|c est|cest)\s+pas\s+(?:plutot\s+)?(?:le\s+|la\s+|l'|un\s+|une\s+)?(.+?)(?:\s+plutot)?[\s?!.]*$",
            raw,
            re.I,
        )
        if m_plutot and "plutot" in qa:
            cand = re.sub(r"\bplut[oô]t\b", "", m_plutot.group(1), flags=re.I).strip(" ?!.,;")
            if cand and len(cand) >= 2 and norm_ascii(cand) != norm_ascii(sujet):
                # Vérifier si cand correspond à un mythe brûlé M- de la fiche active
                f = mem.derniere_fiche
                if f is not None and getattr(f, "brules", None):
                    cn = norm_ascii(cand)
                    for b in f.brules:
                        if cn in norm_ascii(b):
                            return (
                                f"DIRECT_SUIVI: Non, justement : confondre {sujet} avec « {cand} » fait partie "
                                f"des pièges classiques ({b.rstrip('.')})."
                            )
                return f"Quelle est la différence entre {sujet} et {cand} ?"

        return None

    # ------------------------------------------------------------------
    # B. RÉÉCRITURE ÉTENDUE DE LA DERNIÈRE SORTIE (format, ton, ajout)
    # ------------------------------------------------------------------

    @staticmethod
    def traiter_reecriture_etendue(mem: Any, question: str) -> Optional[Dict[str, Any]]:
        """Transforme la dernière sortie (en une phrase, en points, ton formel/familier/direct, ajout)."""
        last = (mem.derniere_reponse or "").strip()
        if not last:
            return None
        raw = (question or "").strip()
        qa = norm_ascii(raw)
        if not qa or len(qa) > 140:
            return None

        suj = mem.dernier_concept or "derniere_sortie"

        # 1. « En une phrase » / « Résume en une phrase »
        if re.match(
            r"^(?:(?:resume(?:[- ]moi)?|fais(?:[- ]le)?|dis(?:[- ]le)?|mets?(?:[- ]le)?)\s+)?(?:ca\s+)?en\s+(?:une|1)\s+(?:seule\s+)?phrase[\s?!.]*$",
            qa,
        ):
            return {"type": "SUIVI_UNE_PHRASE", "concept": suj, "reponse": _en_une_phrase(last)}

        # 2. « En points » / « Résume en 3 points » / « Mets ça en liste »
        m_pts = re.match(
            r"^(?:(?:resume(?:[- ]moi)?|mets?(?:[- ]le)?|fais(?:[- ]le)?|structure)\s+)?(?:ca\s+)?en\s+(?:(\d)\s+)?(?:points?(?:\s+cles?)?|puces?|liste(?:\s+a\s+puces)?)[\s?!.]*$",
            qa,
        )
        if m_pts:
            n_pts = int(m_pts.group(1)) if m_pts.group(1) else 4
            n_pts = max(2, min(6, n_pts))
            return {"type": "SUIVI_EN_POINTS", "concept": suj, "reponse": _en_points_cles(last, max_points=n_pts)}

        # 3. Changement de ton / registre (formel / familier / direct)
        if re.match(
            r"^(?:(?:reformule|reecris|fais|mets?|rends?)(?:[- ](?:le|la|ca))?\s+)?(?:en\s+)?(?:plus\s+)?(?:formel(?:le)?|professionnel(?:le)?|soutenu|avec\s+vouvoiement|en\s+vouvoyant|vouvoie(?:[- ](?:le|la))?)[\s?!.]*$",
            qa,
        ):
            return {"type": "SUIVI_TON_FORMEL", "concept": suj, "reponse": _changer_ton_sortie(last, "FORMEL")}

        if re.match(
            r"^(?:(?:reformule|reecris|fais|mets?|rends?)(?:[- ](?:le|la|ca))?\s+)?(?:en\s+)?(?:plus\s+)?(?:familier|decontracte|chaleureux|amical|en\s+tutoyant|tutoie(?:[- ](?:le|la))?)[\s?!.]*$",
            qa,
        ):
            return {"type": "SUIVI_TON_FAMILIER", "concept": suj, "reponse": _changer_ton_sortie(last, "FAMILIER")}

        if re.match(
            r"^(?:(?:reformule|reecris|fais|mets?|rends?)(?:[- ](?:le|la|ca))?\s+)?(?:en\s+)?plus\s+(?:direct(?:e)?|sec|concis(?:e)?)[\s?!.]*$",
            qa,
        ):
            return {"type": "SUIVI_TON_DIRECT", "concept": suj, "reponse": _changer_ton_sortie(last, "DIRECT")}

        # 4. « Ajoute que ... » / « Précise que ... » (sur courriel ou texte produit)
        m_add = re.match(
            r"^(?:ajoute|rajoute|precise|mentionne|indique)\s+(?:que\s+|qu'|aussi\s+que\s+|aussi\s+qu')(.{4,110})$",
            raw,
            re.I,
        )
        if m_add and (_est_courriel(last) or (mem.dernier_organe or "").startswith(("Competence_Operationnelle/", "Memoire_Travail/SUIVI_"))):
            ajout = m_add.group(1).strip()
            return {"type": "SUIVI_AJOUTER", "concept": suj, "reponse": _ajouter_precision_sortie(last, ajout)}

        return None

    # ------------------------------------------------------------------
    # C. NAVIGATION DU FIL, JUSTIFICATION & EXPLORATION PROGRESSIVE
    # ------------------------------------------------------------------

    @staticmethod
    def traiter_suivi_fil_dialogue(
        mem: Any,
        question: str,
        pont_raisonnement: Any = None,
    ) -> Optional[Dict[str, Any]]:
        """Traite navigation de fil, justification de preuve, retour sur sujet antérieur et exploration anti-répétition."""
        raw = (question or "").strip()
        qa = norm_ascii(raw)
        if not qa or len(qa) > 110:
            return None

        # 1. Récapitulatif de la conversation (« Résume notre discussion », « On est rendu où ? », « De quoi on parlait ? »)
        if re.match(
            r"^(?:(?:resume|recapitule|fais(?:-moi)?\s+(?:un\s+)?(?:resume|recap|point|bilan))\s+(?:de\s+)?(?:notre\s+)?(?:discussion|conversation|echange|fil)|"
            r"(?:de\s+quoi\s+on\s+(?:parlait|vient\s+de\s+parler|a\s+parle))|"
            r"(?:on\s+(?:en\s+)?est\s+rendu\s+ou|ou\s+on\s+en\s+est|qu'est[- ]ce\s+qu'on\s+(?:vient\s+de\s+voir|a\s+vu)))[\s?!.]*$",
            qa,
        ):
            if not mem.tours:
                return {
                    "type": "FIL_RESUME",
                    "concept": "fil_session",
                    "reponse": "On vient tout juste de commencer la discussion : aucun sujet n'a encore été ouvert dans ce fil.",
                }
            sujets_uniques: List[str] = []
            for t in mem.tours:
                c = _nettoyer_concept_court(str(t.get("concept") or ""))
                if c and norm_ascii(c) not in _STOP_RESUMER and not any(norm_ascii(x) == norm_ascii(c) for x in sujets_uniques):
                    sujets_uniques.append(c)
            n_t = len(mem.tours)
            dernier = mem.tours[-1]
            dernier_resume = _en_une_phrase(str(dernier.get("reponse") or ""))
            if sujets_uniques:
                liste = ", ".join(sujets_uniques[-6:])
                rep = (
                    f"Depuis le début de cet échange ({n_t} tour{'s' if n_t > 1 else ''}), "
                    f"on a abordé : {liste}. "
                    f"Au dernier point, on en était à ceci : {dernier_resume}"
                )
            else:
                rep = f"On en est au tour {n_t} de notre échange. Dernier point retenu : {dernier_resume}"
            return {"type": "FIL_RESUME", "concept": mem.dernier_concept or "fil_session", "reponse": rep}

        # 2. Changement explicite de sujet (« On change de sujet », « Passons à autre chose »)
        if re.match(
            r"^(?:on\s+change\s+de\s+sujet|changeons\s+de\s+sujet|passons\s+a\s+autre\s+chose|autre\s+sujet|nouveau\s+sujet)[\s?!.]*$",
            qa,
        ):
            ancien = _nettoyer_concept_court(mem.dernier_concept or "")
            mem.dernier_concept = None
            mem.derniere_fiche = None
            msg = (
                f"Parfait, je mets « {ancien} » de côté (tout reste accessible si tu veux y revenir plus tard). "
                "De quoi veux-tu parler maintenant ?"
                if ancien
                else "Parfait, page blanche pour la suite. De quoi veux-tu parler ?"
            )
            return {"type": "FIL_CHANGER_SUJET", "concept": "nouveau_sujet", "reponse": msg}

        # 3. Retour sur un sujet antérieur de la session (« Reviens sur le CELI », « Pour revenir à la photosynthèse »)
        m_rev = re.match(
            r"^(?:reviens|revenons|pour\s+revenir|retourne|retournons)\s+(?:sur|a|à|au|aux)\s+(?:le\s+|la\s+|l'|les\s+|notre\s+)?(.+?)\s*[?.!]*$",
            raw,
            re.I,
        )
        if m_rev and getattr(mem, "historique_sujets", None):
            cible_n = norm_ascii(m_rev.group(1).strip(" ?!.,;"))
            trouve = None
            for k_norm, entry in reversed(list(mem.historique_sujets.items())):
                if cible_n == k_norm or (len(cible_n) >= 3 and (cible_n in k_norm or k_norm in cible_n)):
                    trouve = entry
                    break
            if trouve is not None:
                mem.dernier_concept = trouve.get("concept")
                if trouve.get("fiche") is not None:
                    mem.derniere_fiche = trouve["fiche"]
                mem.dernier_organe = trouve.get("organe")
                mem.dernier_statut = trouve.get("statut")
                mem.derniere_reponse = trouve.get("reponse")
                mem.derniere_question = trouve.get("question")
                mem.derniers_faits = list(trouve.get("faits") or [])
                court = _nettoyer_concept_court(str(trouve.get("concept") or ""))
                extrait = _en_une_phrase(str(trouve.get("reponse") or ""))
                return {
                    "type": "FIL_RETOUR_SUJET",
                    "concept": court,
                    "reponse": (
                        f"On revient sur « {court} ». On avait retenu ceci : {extrait} "
                        "Tu veux creuser un point précis, voir un exemple ou comparer avec autre chose ?"
                    ),
                }

        # 4. Justification transparente & doute (« Pourquoi tu dis ça ? », « T'es sûre ? », « Sur quoi tu te bases ? »)
        if mem.tours and re.match(
            r"^(?:(?:et\s+)?pourquoi\s+(?:tu\s+(?:dis|affirmes|penses|reponds)|dis[- ]tu)\s+(?:ca|cela)|"
            r"(?:sur|a\s+partir\s+de)\s+quoi\s+(?:tu\s+te\s+bases|tu\s+t'appuies)|"
            r"comment\s+(?:tu\s+sais|sais[- ]tu)\s+(?:ca|cela)|"
            r"(?:t'?es|tu\s+es|es[- ]tu)\s+(?:vraiment\s+)?(?:sure?|certaine?)(?:\s+de\s+(?:ca|cela))?|"
            r"explique(?:[- ]moi)?\s+ton\s+raisonnement|d'ou\s+(?:tu\s+sors|vient)\s+(?:ca|cela)|"
            r"vraiment|tu\s+me\s+niaises|je\s+suis\s+pas\s+(?:convaincu|sur(?:e)?)(?:\s+de\s+(?:ca|cela))?)[\s?!.]*$",
            qa,
        ):
            dernier = mem.tours[-1]
            # Remonter au dernier tour substantiel si le tour précédent était déjà une méta-relance
            for t in reversed(mem.tours):
                if not str(t.get("organe") or "").startswith(("Memoire_Travail/FIL_", "Presence_Dialogue/")):
                    dernier = t
                    break
            org = str(dernier.get("organe") or "")
            st = str(dernier.get("statut") or "PROUVE")
            faits = [str(x).strip() for x in (dernier.get("faits") or []) if str(x).strip()]
            fiche_t = dernier.get("fiche")
            src_humaine = _humaniser_source_preuve(org, st, fiche=fiche_t)
            faits_propres = [
                x for x in faits
                if not _NOISY_LINK_RE.search(x) and len(x) >= 12
            ]
            if st == "ABSTENTION":
                rep = (
                    "Je préfère justement ne pas m'avancer : je m'appuie sur "
                    f"{src_humaine}. Si tu me donnes un repère de plus ou un extrait, je peux trancher proprement."
                )
            elif faits_propres and norm_ascii(faits_propres[0]) != norm_ascii(str(dernier.get("reponse") or "")):
                p0 = faits_propres[0].rstrip(".")
                if len(p0) > 220:
                    p0 = p0[:217].rstrip() + "..."
                rep = (
                    f"Je m'appuie sur {src_humaine}. "
                    f"L'élément clé qui fonde ma réponse est celui-ci : {p0}."
                )
            elif fiche_t is not None:
                dets = [d.strip().rstrip(".") for d in (fiche_t.vertical.determinants or []) if d.strip()]
                inds = [i.strip().rstrip(".") for i in (fiche_t.vertical.indicateurs or []) if i.strip()]
                appui = dets[0] if dets else (inds[0] if inds else _en_une_phrase(str(dernier.get("reponse") or "")))
                rep = (
                    f"Je m'appuie sur {src_humaine}. "
                    f"Plus précisément, le point vérifié qui tient la route ici : {appui}."
                )
            else:
                base = _en_une_phrase(str(dernier.get("reponse") or ""))
                rep = (
                    f"Je m'appuie sur {src_humaine}. "
                    f"En clair, ce qui justifie ce point : {base}"
                )
            return {
                "type": "SUIVI_JUSTIFIER",
                "concept": str(dernier.get("concept") or mem.dernier_concept or "justification"),
                "reponse": rep,
            }

        # 5. Exploration progressive ANTI-RÉPÉTITION (« un autre exemple », « encore », « va plus loin », « développe ce point »)
        f = mem.derniere_fiche
        suj = _nettoyer_concept_court(mem.dernier_concept or "")
        if f is not None and suj:
            curseur = mem.curseurs_sujet.setdefault(norm_ascii(suj), {"exemple": 0, "profondeur": 0})
            dims = [d.strip().rstrip(".") for d in (f.vertical.dimensions or []) if d.strip()]
            dets = [d.strip().rstrip(".") for d in (f.vertical.determinants or []) if d.strip()]
            inds = [i.strip().rstrip(".") for i in (f.vertical.indicateurs or []) if i.strip()]
            liens_propres = [
                h for h in (f.horizontal or [])
                if not _NOISY_LINK_RE.search(str(h.cible or "") + " " + str(h.detail or ""))
                and len(str(h.detail or "").strip()) >= 12
            ]

            # 5A. « Donne un exemple » / « Un autre exemple » / « En pratique ça donne quoi ? »
            if re.match(
                r"^(?:(?:et\s+)?(?:donne(?:[- ]moi)?\s+)?(?:un\s+(?:autre\s+)?)?exemples?(?:\s+concrets?)?(?:\s+(?:de\s+ca|en\s+pratique|dans\s+la\s+vraie\s+vie|stp|svp))?|en\s+pratique(?:\s+ca\s+donne\s+quoi)?|concretement(?:\s+ca\s+donne\s+quoi)?)[\s?!.]*$",
                qa,
            ):
                pistes_ex: List[str] = []
                for ind in inds:
                    pistes_ex.append(f"En pratique pour {suj}, regarde ce repère concret : {ind}.")
                for h in liens_propres:
                    pistes_ex.append(f"Sur le terrain, {suj} se relie à « {h.cible} » : {h.detail.rstrip('.')}.")
                if not pistes_ex and dets:
                    pistes_ex.append(f"Dans les faits, pour {suj} : {dets[0]}.")
                idx = curseur["exemple"]
                if pistes_ex and idx < len(pistes_ex):
                    curseur["exemple"] = idx + 1
                    return {"type": "SUIVI_EXEMPLE", "concept": suj, "reponse": pistes_ex[idx]}
                if pistes_ex:
                    return {
                        "type": "SUIVI_EXEMPLE_EPUISE",
                        "concept": suj,
                        "reponse": (
                            f"J'ai fait le tour des exemples vérifiés que j'ai sous la main pour {suj}. "
                            "Si tu veux, donne-moi un cas précis de ton côté et on l'analyse ensemble."
                        ),
                    }

            # 5B. « Va plus loin » / « Développe » / « Continue » / « Et ensuite ? » (couches successives + graphe causal!)
            if re.match(
                r"^(?:et\s+pourquoi(?:\s+ca)?|pourquoi\s+ca|va\s+plus\s+loin|plus\s+loin|approfondis?(?:\s+ca)?|dis[- ]m'?en\s+plus|continue|detaille(?:\s+ca)?|developpe(?:\s+(?:ca|ce\s+point(?:-la)?))?|encore|et\s+ensuite|comment\s+ca\s+marche(?:\s+exactement)?)[\s?!.]*$",
                qa,
            ):
                couches: List[str] = []
                for d in dets:
                    couches.append(f"Pour creuser {suj} : le mécanisme déterminant, c'est que {d[0].lower() + d[1:]}.")
                for i_txt in inds:
                    couches.append(f"Ce qui permet de repérer ou mesurer {suj} concrètement : {i_txt}.")
                for h in liens_propres:
                    couches.append(f"En élargissant un cran, {suj} rejoint « {h.cible} » : {h.detail.rstrip('.')}.")
                # Couche additionnelle depuis le graphe causal 3,45M si disponible
                if pont_raisonnement is not None and getattr(pont_raisonnement, "graphe", None) is not None:
                    try:
                        g = pont_raisonnement.graphe
                        cands = g._candidats_noeuds(suj)[:1]
                        if cands:
                            vois = g.voisins_sortants(cands[0], limit=3, causal_only=True)
                            if vois:
                                effets = ", ".join(str(dst) for _r, dst, _w, _e in vois[:3] if dst)
                                if effets:
                                    couches.append(f"En aval sur le plan causal, {suj} entraîne ou favorise notamment : {effets}.")
                    except Exception:
                        pass

                idx = curseur["profondeur"]
                if couches and idx < len(couches):
                    curseur["profondeur"] = idx + 1
                    return {"type": "SUIVI_APPROFONDIR", "concept": suj, "reponse": couches[idx]}
                if couches:
                    return {
                        "type": "SUIVI_APPROFONDIR_EPUISE",
                        "concept": suj,
                        "reponse": (
                            f"J'ai partagé tout ce que j'ai de vérifié en profondeur sur {suj}. "
                            "On peut soit comparer ça avec un autre sujet, soit tester un cas concret."
                        ),
                    }

        # 6. « Et concrètement, je fais quoi ? » / « Quelle est la prochaine étape ? » (même hors fiche 2D)
        if mem.tours and re.match(
            r"^(?:et\s+)?(?:concretement[\s,]+)?(?:je\s+fais\s+quoi|qu'est[- ]ce\s+que\s+je\s+fais|quelle\s+est\s+la\s+prochaine\s+etape|prochaine\s+etape|par\s+ou\s+(?:je\s+)?commence(?:r)?)[\s?!.]*$",
            qa,
        ):
            if f is not None and f.vertical.indicateurs:
                ind0 = f.vertical.indicateurs[0].strip().rstrip(".")
                return {
                    "type": "SUIVI_ACTION_CONCRETE",
                    "concept": suj or "action",
                    "reponse": f"Première étape concrète sur {suj} : commence par vérifier ce point — {ind0}.",
                }
            dernier = mem.tours[-1]
            for t in reversed(mem.tours):
                if not str(t.get("organe") or "").startswith(("Memoire_Travail/FIL_", "Memoire_Travail/SUIVI_JUSTIFIER", "Presence_Dialogue/")):
                    dernier = t
                    break
            org = str(dernier.get("organe") or "")
            if "DIAGNOSTIC" in org.upper():
                return {
                    "type": "SUIVI_ACTION_CONCRETE",
                    "concept": suj or "diagnostic",
                    "reponse": (
                        "Pour trancher entre les pistes encore ouvertes du diagnostic, teste en premier la cause "
                        "la plus simple à vérifier sans tout démonter (fusible, relais ou alimentation locale), "
                        "puis dis-moi ce que tu observes."
                    ),
                }
            if _est_courriel(str(dernier.get("reponse") or "")):
                return {
                    "type": "SUIVI_ACTION_CONCRETE",
                    "concept": suj or "courriel",
                    "reponse": (
                        "Il ne te reste qu'à remplacer les crochets ([Nom], [Votre nom]) et relire la date "
                        "avant d'envoyer — ou dis-moi si tu veux encore ajuster le ton ou la longueur."
                    ),
                }

        return None
