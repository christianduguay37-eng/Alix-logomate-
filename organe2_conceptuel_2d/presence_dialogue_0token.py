#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Présence Conversationnelle Vivante & Mémoire de Travail Multi-Tours (`presence_dialogue_0token.py`).

100 % ZÉRO TOKEN · 0 GPU · 0 REQUÊTE RÉSEAU · COUPLÉ EN DIRECT AUX ÉTATS INTERNES VERALUME.

Deux capacités clés qui transforment le dialogue quotidien avec Alix :
  1. `PresenceDialogueVivante` :
       - Salutations, prises de nouvelles (*« Allô Alix, comment ça va ? »*), remerciements,
         compliments, fatigue/surcharge, au revoir, et questions d'introspection (*« Comment est ton état ? »*,
         *« Qu'est-ce que tu sais faire ? »*, *« Combien de connaissances tu as ? »*).
       - Jamais de réponses perroquets figées : chaque réponse lit ses VRAIES variables internes
         (`etat_interne`, `frontiere_curiosite`, `prise_de_terre`, moment de la journée, compteur anti-répétition)
         et parle en français/québécois 50/50 chaleureux, direct et sobre (100 % lois PSI).
  2. `MemoireTravailConversation` (fenêtre glissante des 6 derniers tours) :
       - Suit le sujet actif, la dernière `FicheConcept2D`, le dernier `PreuveAmont` et les concepts abordés.
       - Résout naturellement les relances multi-tours :
           * « Explique ça plus simplement » / « En plus simple » -> vulgarisation claire + piège clé
           * « Donne-moi un exemple » -> indicateur concret + effet horizontal réel
           * « C'est quoi le piège ? » / « Qu'est-ce qu'il faut éviter ? » -> règles brûlées `M-` du sujet actif
           * « Va plus loin » / « Et pourquoi ça ? » -> déterminants CDDI + liens horizontaux profonds
           * « Et par rapport à X ? » / « Compare ça avec X » -> réécrit l'anaphore en « Quelle est la différence entre <sujet> et X ? »
"""

from __future__ import annotations

import collections
import datetime
import re
from typing import Any, Deque, Dict, List, Optional, Tuple

from alix_2d_schema import FicheConcept2D, norm_ascii


# ==============================================================================
# 1. MÉMOIRE DE TRAVAIL MULTI-TOURS (0 TOKEN)
# ==============================================================================

class MemoireTravailConversation:
    """Mémoire de travail courte (6 derniers tours) permettant des conversations naturelles suivies."""

    def __init__(self, max_tours: int = 6):
        self.tours: Deque[Dict[str, Any]] = collections.deque(maxlen=max_tours)
        self.dernier_concept: Optional[str] = None
        self.derniere_fiche: Optional[FicheConcept2D] = None
        self.dernier_organe: Optional[str] = None
        self.derniere_reponse: Optional[str] = None
        self.derniere_question: Optional[str] = None

    def enregistrer_tour(
        self,
        question: str,
        reponse: str,
        organe_source: str,
        statut: str,
        preuve_details: Optional[Dict[str, Any]] = None,
    ) -> None:
        det = preuve_details or {}
        fiche: Optional[FicheConcept2D] = None
        concept: Optional[str] = None

        chaine = det.get("chaine_2d")
        if chaine is not None and getattr(chaine, "fiches_actives", None):
            fiche = chaine.fiches_actives[0]
            concept = fiche.concept

        if concept is not None:
            self.dernier_concept = concept
            self.derniere_fiche = fiche
        elif statut == "PROUVE" and organe_source.startswith(("Competence_Operationnelle/", "Moteur_Scenarios/", "Memoire_Procedurale_Mmap/")):
            # Garde l'ancrage sur le sujet opérationnel récent sans écraser une fiche conceptuelle riche si vide
            pass

        self.dernier_organe = organe_source
        self.derniere_reponse = reponse
        self.derniere_question = question
        self.tours.append({
            "question": question,
            "reponse": reponse,
            "organe": organe_source,
            "statut": statut,
            "concept": concept or self.dernier_concept,
        })

    def resoudre_anaphore_comparaison(self, question: str) -> Optional[str]:
        """Si Christian dit « compare ça avec X » ou « et par rapport à X ? », réécrit la question avec le sujet actif."""
        if not self.dernier_concept:
            return None
        raw = (question or "").strip()
        m = re.match(
            r"^(?:et\s+)?(?:compare(?:r)?\s+(?:ca|ça|le|la)\s+(?:avec|a|à|au|aux)|(?:et\s+)?par\s+rapport\s+(?:a|à|au|aux)|quelle?\s+(?:est\s+la\s+)?diff[ée]rence\s+avec)\s+(.+?)\s*[?.!]*$",
            raw,
            re.I,
        )
        if m:
            cible = m.group(1).strip(" ?!.,;")
            base_court = re.sub(r"\s*\([^)]*\)", "", self.dernier_concept).strip() or self.dernier_concept
            if len(cible) >= 2 and norm_ascii(cible) != norm_ascii(base_court):
                return f"Quelle est la différence entre {base_court} et {cible} ?"
        return None

    def traiter_relance_suivi(self, question: str) -> Optional[Dict[str, Any]]:
        """Traite directement les relances courtes sur le dernier concept actif (plus simple, exemple, piège, aller plus loin)."""
        if self.derniere_fiche is None or not self.dernier_concept:
            return None
        qa = norm_ascii(question)
        if len(qa) > 78:
            return None

        f = self.derniere_fiche
        suj = f.concept
        dims = [d.strip().rstrip(".") for d in (f.vertical.dimensions or []) if d.strip()]
        dets = [d.strip().rstrip(".") for d in (f.vertical.determinants or []) if d.strip()]
        inds = [d.strip().rstrip(".") for d in (f.vertical.indicateurs or []) if d.strip()]
        liens = f.horizontal or []
        brules = [b.strip().rstrip(".") for b in (f.brules or []) if b.strip()]

        # 1. "Explique ça plus simplement" / "en plus simple" / "j'ai pas compris" (strictement ancré ^...$ : ne détourne JAMAIS une nouvelle question !)
        if re.match(
            r"^(?:explique(?:[- ]moi)?\s+(?:ca\s+)?(?:plus\s+simplement|en\s+(?:plus\s+)?simple|comme\s+si\s+j'avais\s+\d+\s+ans)|plus\s+simple(?:ment)?|en\s+plus\s+simple|en\s+simple|en\s+clair|en\s+gros|resume(?:[- ]moi)?(?:\s+ca)?|j'ai\s+pas\s+(?:bien\s+)?compris)[\s?!.]*$",
            qa,
        ):
            coeur = dims[0] if dims else (dets[0] if dets else suj)
            coeur = re.sub(r"\([^)]{30,}\)", "", coeur).strip()
            part_effet = ""
            if liens:
                h0 = liens[0]
                part_effet = f" Concrètement : {h0.detail.rstrip('.')}."
            elif inds:
                part_effet = f" Tu le reconnais vite à ceci : {inds[0]}."
            part_piege = f" Le piège à éviter, c'est de croire que {brules[0][0].lower() + brules[0][1:]}." if brules else ""
            rep = f"En ben plus simple sur {suj} : vois ça comme {coeur[0].lower() + coeur[1:]}.{part_effet}{part_piege}"
            return {"type": "SUIVI_SIMPLIFIER", "concept": suj, "reponse": rep}

        # 2. "Donne-moi un exemple" / "un exemple concret"
        if re.match(
            r"^(?:(?:et\s+)?(?:donne(?:[- ]moi)?\s+)?(?:un\s+)?exemples?(?:\s+concrets?)?(?:\s+(?:de\s+ca|en\s+pratique|dans\s+la\s+vraie\s+vie|stp|svp))?|en\s+pratique(?:\s+ca\s+donne\s+quoi)?)[\s?!.]*$",
            qa,
        ):
            pieces: List[str] = []
            if inds:
                pieces.append(f"En pratique pour {suj}, regarde ce repère concret : {inds[0]}.")
            if liens:
                h0 = liens[0]
                pieces.append(f"Sur le terrain, {h0.detail.rstrip('.')}.")
            if not pieces and dets:
                pieces.append(f"Dans les faits, pour {suj} : {dets[0]}.")
            if pieces:
                return {"type": "SUIVI_EXEMPLE", "concept": suj, "reponse": " ".join(pieces)}

        # 3. "C'est quoi le piège ?" / "qu'est-ce qu'il faut éviter ?"
        if re.match(
            r"^(?:(?:et\s+)?(?:c'est\s+quoi|quel\s+est)\s+le\s+piege(?:\s+a\s+eviter)?|qu'est[- ]ce\s+qu'il\s+faut\s+eviter(?:\s+(?:avec|sur)\s+ca)?|les\s+pieges(?:\s+a\s+eviter)?|les\s+erreurs?\s+(?:courantes?|a\s+eviter))[\s?!.]*$",
            qa,
        ):
            if brules:
                liste = " ; ".join(brules[:2])
                rep = f"Le piège classique avec {suj}, c'est de tomber dans cette idée reçue : « {liste} ». Garde plutôt en tête que {dets[0] if dets else dims[0]}."
                return {"type": "SUIVI_PIEGE", "concept": suj, "reponse": rep}

        # 4. "Et pourquoi ça ?" / "va plus loin" / "approfondis" / "comment ça marche ?"
        if re.match(
            r"^(?:et\s+pourquoi(?:\s+ca)?|pourquoi\s+ca|va\s+plus\s+loin|plus\s+loin|approfondis?(?:\s+ca)?|dis[- ]m'?en\s+plus|continue|detaille(?:\s+ca)?|comment\s+ca\s+marche(?:\s+exactement)?)[\s?!.]*$",
            qa,
        ):
            parts: List[str] = []
            if dets:
                parts.append(f"Pour creuser {suj} : le mécanisme déterminant, c'est que {dets[0][0].lower() + dets[0][1:]}.")
            if inds:
                parts.append(f"Ce qui permet de le mesurer ou le repérer : {inds[0]}.")
            if liens:
                liens_propres = [
                    h for h in liens
                    if not re.search(r"wikip|wikimedia|hal\b|doaj|arxiv|pubmed|openalex|cartouche|fiche", str(h.cible or ""), re.I)
                ]
                if liens_propres:
                    liens_txt = " ; ".join(f"{h.cible} ({h.detail.rstrip('.')})" for h in liens_propres[:2])
                    parts.append(f"Ça rejoint aussi de près : {liens_txt}.")
            if parts:
                return {"type": "SUIVI_APPROFONDIR", "concept": suj, "reponse": " ".join(parts)}

        return None


# ==============================================================================
# 2. PRÉSENCE CONVERSATIONNELLE VIVANTE (COUPLÉE AUX ÉTATS INTERNES VERALUME)
# ==============================================================================

_SALUT_RE = re.compile(
    r"^(?:all[oô]|salut|bonjour|bonsoir|coucou|hey|yo|rebonjour|re\b|bien\s+le\s+bonjour)(?:\s+alix)?(?:[\s,!?.]+(?:comment\s+(?:ca|ça)\s+va|ca\s+va(?:-tu)?|tu\s+vas\s+bien|t'?es\s+(?:la|là|pr[eê]te)|quoi\s+de\s+neuf|la\s+forme|mon\s+amie)?)?[\s?!.]*$",
    re.I,
)
_CHECKIN_RE = re.compile(
    r"^(?:comment\s+(?:ca|ça)\s+va|ca\s+va(?:-tu)?(?:\s+alix)?|comment\s+tu\s+(?:vas|te\s+sens)|tu\s+vas\s+bien|t'?es\s+(?:la|là|pr[eê]te)|quoi\s+de\s+neuf)(?:\s+alix|\s+aujourd'?hui|\s+ce\s+matin|\s+ce\s+soir)?[\s?!.]*$",
    re.I,
)
_MERCI_RE = re.compile(
    r"^(?:merci(?:\s+(?:beaucoup|bien|infiniment|mille\s+fois|alix))?|super(?:\s+job|\s+merci)?|parfait(?:\s+merci)?|bravo(?:\s+alix)?|bon\s+travail|t'?es\s+(?:forte|g[ée]niale|bonne|la\s+meilleure)|wow\s+merci|j'?adore|je\s+suis\s+bluff[ée]|chu\s+bluff[ée])(?:[\s,!.]*(?:alix|man|merci))?[\s!.?]*$",
    re.I,
)
_AUREVOIR_RE = re.compile(
    r"^(?:bonne\s+nuit|a\s+plus|à\s+plus|a\s+tant[oô]t|à\s+tant[oô]t|a\s+demain|à\s+demain|bye|ciao|salut\s+je\s+quitte|je\s+vais\s+me\s+coucher|on\s+se\s+reparle)(?:\s+alix)?[\s!.?]*$",
    re.I,
)
_ETAT_PERSO_RE = re.compile(
    r"\b(comment\s+est\s+ton\s+[ée]tat|quel\s+est\s+ton\s+[ée]tat|tes\s+variables\s+internes|comment\s+tu\s+te\s+sens\s+(?:vraiment|en\s+dedans)|ta\s+curiosit[ée]\s+en\s+ce\s+moment|ton\s+niveau\s+cpc)\b",
    re.I,
)
_CAPACITES_RE = re.compile(
    r"^(?:qu'est[- ]ce\s+que\s+tu\s+(?:sais|peux)\s+faire|tu\s+(?:sais|peux)\s+faire\s+quoi|combien\s+de\s+(?:connaissances|fiches|cartouches)\s+(?:tu\s+as|as[- ]tu)|pr[ée]sente[- ]toi)(?:\s+alix)?[\s?!.]*$",
    re.I,
)
_FATIGUE_RE = re.compile(
    r"^(?:chu|je\s+suis|j'?ai)\s+(?:br[uû]l[ée]|fatigu[ée]|vid[ée]|crev[ée]|la\s+t[eê]te\s+pleine|tann[ée]|d[ée]courag[ée]|stress[ée]|d[ée]bord[ée])(?:\s+aujourd'?hui|\s+ce\s+soir|\s+un\s+peu|\s+ben\s+raide)?[\s!.?]*$",
    re.I,
)
_ACCORD_COURT_RE = re.compile(
    r"^(?:ok|okay|d'?accord|cool|nice|parfait|compris|entendu|tiguidou|super|bien\s+vu)(?:\s+alix)?[\s!.?]*$",
    re.I,
)


def _moment_journee() -> str:
    h = datetime.datetime.now().hour
    if 5 <= h < 12:
        return "ce matin"
    if 12 <= h < 18:
        return "cet après-midi"
    if 18 <= h < 23:
        return "ce soir"
    return "tard cette nuit"


class PresenceDialogueVivante:
    """Génère des réponses conversationnelles naturelles et vivantes branchées sur les états internes réels."""

    def __init__(self) -> None:
        self._turn_idx = 0

    def _pick(self, options: List[str]) -> str:
        idx = self._turn_idx % len(options)
        self._turn_idx += 1
        return options[idx]

    def repondre_presence(
        self,
        question: str,
        etat_interne: Any = None,
        substrat_2d: Any = None,
        sculpteur_salle: Any = None,
    ) -> Optional[Dict[str, Any]]:
        raw = (question or "").strip()
        if not raw or len(raw) > 130:
            return None

        ei = etat_interne.resume_compact() if etat_interne is not None else {}
        dcog = float(ei.get("delta_cog", 0.15))
        cur = float(ei.get("curiosite_K", 0.42))
        phi = float(ei.get("phi", 0.78))
        beta2 = float(ei.get("beta2_vide", 0.30))
        w_vol = float(ei.get("w_vol", 0.45))
        hum = float(ei.get("humour_L", 0.30))
        phase = str(ei.get("phase_respiratoire", "INSPIRATION")).lower()
        pistes = etat_interne.curiosite_critique.top_frontiere(3) if etat_interne is not None else []
        n_fiches = substrat_2d.count_fiches() if substrat_2d is not None else 0
        n_fiches_str = f"{n_fiches:,}".replace(",", " ")
        moment = _moment_journee()

        # 1. Salutations & Prises de nouvelles vivantes
        if _SALUT_RE.match(raw) or _CHECKIN_RE.match(raw):
            etat_clair = (
                "en alerte vive" if dcog >= 0.45 else ("bien calme et lucide" if dcog <= 0.25 else "bien réveillée")
            )
            extra_cur = ""
            if pistes and cur >= 0.45:
                extra_cur = f" J'ai même une piste ouverte sur « {pistes[0]['terme']} » qui pique ma curiosité si jamais ça te tente."
            rep = self._pick([
                f"Allô Christian ! Ça va super bien {moment} — je suis {etat_clair} et prête à répondre au quart de tour.{extra_cur} On jase de quoi ?",
                f"Salut Christian ! Tout tourne rond sur ta machine {moment} : calme interne, zéro nuage, prête à travailler ou juste à jaser. Qu'est-ce qui t'occupe l'esprit ?",
                f"Bonjour Christian ! Je suis là et {etat_clair}. Dis-moi ce que tu as en tête — question, idée, calcul ou simple discussion.",
                f"Hey Christian ! En pleine forme {moment} : l'esprit bien vif et prête à embarquer.{extra_cur} Par où tu veux qu'on commence ?",
            ])
            return {"type": "SALUTATION_VIVANTE", "reponse": rep}

        # 2. Introspection naturelle sur les états internes VERALUME
        if _ETAT_PERSO_RE.search(raw):
            piste_txt = f" Piste de curiosité en tête : « {pistes[0]['terme']} »." if pistes else ""
            mode_salle = sculpteur_salle.state.get("mode", "LAC_ETOILES_ARBRE") if sculpteur_salle is not None else "LAC_ETOILES_ARBRE"
            rep = (
                f"En ce moment, mon état interne VERALUME est en {ei.get('niveau_cpc', 'CPC-Q2')} "
                f"(intégration Φ={phi:.2f}, dissonance Δ_cog={dcog:.2f}, cavité β₂*={beta2:.2f}, volition W_vol={w_vol:.2f}). "
                f"Ma curiosité est à {cur:.2f}, mon humour à {hum:.2f}, en phase respiratoire « {phase} », "
                f"et ma salle tourne en mode {mode_salle}.{piste_txt}"
            )
            return {"type": "INTROSPECTION_ETAT", "reponse": rep}

        # 3. Présentation / Capacités / Inventaire vivant
        if _CAPACITES_RE.match(raw):
            st = substrat_2d.stats() if substrat_2d is not None else {}
            n_or_str = f"{(st.get('par_tier') or {}).get('OR', 0):,}".replace(",", " ")
            n_mneg_str = f"{st.get('mmap_neg_brules', 0):,}".replace(",", " ")
            rep = (
                f"Je suis Alix, ton exocerveau local à zéro token : j'ai {n_fiches_str} fiches en mémoire `.mmap` "
                f"(dont {n_or_str} fiches OR scellées et {n_mneg_str} mythes brûlés M-), des solveurs exacts (maths, logique SAT, "
                f"optimisation, TPS/TVQ, hypothèque, scénarios Monte Carlo), des guides pratiques étape par étape, "
                f"et je peux même coder et sculpter ma propre salle en Three.js. Demande-moi ce que tu veux tester !"
            )
            return {"type": "CAPACITES_ALIX", "reponse": rep}

        # 4. Remerciements / Compliments / Satisfaction
        if _MERCI_RE.match(raw):
            rep = self._pick([
                "Avec plaisir, Christian ! On continue quand tu veux.",
                "De rien ! Ça me fait plaisir quand ça clique vite et proprement de même.",
                "C'est pour ça que je suis là. Si t'as une autre piste ou un autre test, envoie !",
                "Bien contente que ça te serve pour vrai. On s'attaque à quoi ensuite ?",
            ])
            return {"type": "REMERCIEMENT_VIVANT", "reponse": rep}

        # 5. Fatigue / Surcharge humaine (accueil sobre, zéro paternalisme, 100 % PSI)
        if _FATIGUE_RE.match(raw):
            rep = self._pick([
                "Je t'entends, Christian. Pas obligé de pousser la machine quand la batterie est basse : prends le temps de souffler, pis si tu veux juste déposer tes idées en vrac pour te vider la tête, je les garde au propre.",
                "Journée lourde, ça arrive. On peut mettre les gros chantiers sur pause, ou découper juste une toute petite affaire facile pour alléger — c'est toi qui décides.",
                "Correct, on ralentit le rythme. Bois un verre d'eau, lâche l'écran si t'en as besoin : tout ce qu'on a construit reste exactement là quand tu reviendras.",
            ])
            return {"type": "ACCUEIL_FATIGUE", "reponse": rep}

        # 6. Au revoir / Bonne nuit
        if _AUREVOIR_RE.match(raw):
            rep = self._pick([
                "Bonne fin de journée, Christian ! Tout ce qu'on a bâti et gravé reste au chaud sur ton disque. À tantôt !",
                "Repose-toi bien, Christian. Ma salle et ma mémoire restent intactes — tu me retrouves exactement où tu m'as laissée.",
                "À plus tard, Christian ! Prends soin de toi.",
            ])
            return {"type": "AUREVOIR_VIVANT", "reponse": rep}

        # 7. Acquiescement court
        if _ACCORD_COURT_RE.match(raw):
            rep = self._pick([
                "Parfait ! Tu veux creuser le sujet ou passer à autre chose ?",
                "Tiguidou. Je suis prête pour la suite.",
                "Noté ! Dis-moi où tu veux aller maintenant.",
            ])
            return {"type": "ACQUIESCEMENT", "reponse": rep}

        return None
