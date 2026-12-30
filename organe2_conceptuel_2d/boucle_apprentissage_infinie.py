"""Boucle d'Apprentissage Infinie & Interface Plug-in Organe 3 (`RWKV-7 2.9B`).

Ferme la boucle souveraine d'Alix :
  1. Question de Christian -> MoteurRaisonnement2D sonde le `.mmap` vivant.
  2. Si `<OP_JSON>` -> renvoie l'action PC exacte.
  3. Si `PROUVE` ou `REFUTE` -> Organe 3 habille la `ChaineRaisonnement2D` en québécois 50/50.
  4. Si `OUVERT` (concept absent du `.mmap`) :
       a) Si aucun fournisseur de recherche n'est branché -> renvoie `<CHERCHE>sujet</CHERCHE>`.
       b) Si un fournisseur `source_cherche` (web / fichier / Christian) renvoie un extrait :
            -> Organe 3 (`Sens C`) distille l'extrait en fiche `ALIX-2D`,
            -> `parse_alix_2d_text` valide strictement la fiche,
            -> `SubstratConceptuelMmap.graver_1shot` grave en 1 coup (`DURABLE`) ou ignore (`EPHEMERE`),
            -> Organe 3 (`Sens D`) répond proprement depuis la fiche fraîchement distillée !
  5. Au tour suivant, même hors-ligne et reformulé par champ lexical, le concept vit dans `.mmap`.

Inclut :
  - `OrganeLangageBase` : contrat minimal propre entre le Cerveau Conceptuel 2D et tout moteur de langue.
  - `Rwkv7LocalAdapter` : connecteur HTTP local déjà prêt pour `llama-server` GGUF (`RWKV-7 2.9B` 0-Transformer CPU).
  - `LangageBancDeterministe` : adaptateur sans GPU pour valider 100 % de la boucle conceptuelle en tests locaux.
"""

from __future__ import annotations

import abc
import json
import urllib.request
from typing import Callable

from alix_2d_schema import FicheConcept2D, parse_alix_2d_text
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_raisonnement_2d import ChaineRaisonnement2D, MoteurRaisonnement2D

# ==============================================================================
# 1. CONTRAT PROPRE POUR ORGANE 3 (LE MUSCLE LANGAGE O(1) — RWKV-7 2.9B)
# ==============================================================================

PROMPT_SYSTEM_DISTILLER = (
    "Tu es l'extracteur conceptuel ALIX-2D. À partir de l'extrait fourni, produis UNIQUEMENT une fiche ALIX-2D "
    "compacte en français accentué (aucun texte avant ni après), au format exact :\n"
    "ECHELLE: <PHYSIQUE|MATERIEL|CODE|ALIX|HUMAIN|MACRO> | CONTEXTE: <COMPARAISON|DIAGNOSTIC|EXPLICATION|DECISION|IDENTITE|EPHEMERE> | STOCKAGE: <DURABLE|EPHEMERE>\n"
    "CONCEPT: <Nom court> {<3 à 6 synonymes ou termes du champ lexical>}\n"
    "VERTICAL: dimensions=<...> ; déterminants=<...> ; indicateurs=<...>\n"
    "HORIZONTAL: <Sujet> <OPPOSE|CAUSE|RESOUT|IMPLIQUE|ANALOGIE> <Cible> -> <détail court>\n"
    "BRULE: <fausse piste ou erreur à éviter>\n"
    "Règle : si l'extrait parle d'un fait ponctuel du jour (météo, score, trafic, prix du jour), mets CONTEXTE: EPHEMERE et STOCKAGE: EPHEMERE."
)

PROMPT_SYSTEM_HABILLER = (
    "Tu es Alix, partenaire locale de Christian. Tu parles en français clair avec une cadence québécoise naturelle (50/50), "
    "directe, chaleureuse, sans flatterie ni formule corporate. "
    "Tu dois répondre UNIQUEMENT à partir de la Chaîne Conceptuelle 2D fournie : n'invente aucun fait extérieur. "
    "Si VERDICT: REFUTE, commence clairement par réfuter (Non / Faux) en expliquant pourquoi d'après la chaîne. "
    "Si VERDICT: OUVERT, dis honnêtement que tu n'as pas l'info dans ton .mmap et termine par la balise <CHERCHE>...</CHERCHE> exacte."
)


class OrganeLangageBase(abc.ABC):
    """Interface abstraite pour brancher n'importe quel Organe 3 (`RWKV-7 2.9B`, etc.) sans toucher au .mmap."""

    @abc.abstractmethod
    def distiller_en_alix_2d(self, extrait_brut: str, sujet: str = "", echelle_hint: str | None = None) -> str:
        """Sens C : Extrait brut -> Texte de fiche ALIX-2D."""

    @abc.abstractmethod
    def habiller_chaine(self, question: str, chaine: ChaineRaisonnement2D) -> str:
        """Sens D : Question + Chaîne 2D vérifiée -> Réponse naturelle en québécois 50/50."""


class Rwkv7LocalAdapter(OrganeLangageBase):
    """Connecteur HTTP local vers `llama-server` exécutant `RWKV-7 2.9B` GGUF en CPU local (0 Cloud · 0 Transformer)."""

    def __init__(self, base_url: str = "http://127.0.0.1:8080", timeout_s: float = 60.0):
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    def _chat(self, system_prompt: str, user_prompt: str, max_tokens: int = 260, temperature: float = 0.2) -> str:
        payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "top_p": 0.9,
            "stop": ["\u0000", "\ufffd", "\n\nUser:", "\nUser:", "Question de Christian :", "Sujet :"],
        }
        req = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw = data["choices"][0]["message"]["content"].strip()
        for tok in ("\u0000", "\ufffd", "Question de Christian :", "Sujet :", "\n\nUser:"):
            if tok in raw:
                raw = raw.split(tok, 1)[0].strip()
        return raw

    def distiller_en_alix_2d(self, extrait_brut: str, sujet: str = "", echelle_hint: str | None = None) -> str:
        hint = f" (échelle pressentie : {echelle_hint})" if echelle_hint else ""
        u = f"Sujet : {sujet}{hint}\nExtrait :\n{extrait_brut}\n\nProduis la fiche ALIX-2D :"
        return self._chat(PROMPT_SYSTEM_DISTILLER, u, max_tokens=280, temperature=0.0)

    def habiller_chaine(self, question: str, chaine: ChaineRaisonnement2D) -> str:
        if chaine.action_outil_pc:
            return chaine.to_op_json()
        u = f"Question de Christian : {question}\n\nChaîne Conceptuelle 2D :\n{chaine.to_prompt_block()}\n\nRéponse d'Alix :"
        return self._chat(PROMPT_SYSTEM_HABILLER, u, max_tokens=220, temperature=0.25)


class LangageBancDeterministe(OrganeLangageBase):
    """Adaptateur déterministe 0-GPU pour tester et auditer 100 % du Cerveau Conceptuel 2D en local."""

    def __init__(self, oracle_distillation: dict[str, str] | None = None):
        self.oracle_distillation = oracle_distillation or {}

    def distiller_en_alix_2d(self, extrait_brut: str, sujet: str = "", echelle_hint: str | None = None) -> str:
        if extrait_brut in self.oracle_distillation:
            return self.oracle_distillation[extrait_brut]
        if sujet in self.oracle_distillation:
            return self.oracle_distillation[sujet]
        # Si l'extrait est déjà au format ALIX-2D, le passer tel quel
        if extrait_brut.strip().upper().startswith("ECHELLE:"):
            return extrait_brut.strip()
        raise ValueError(f"Aucune distillation de banc enregistrée pour le sujet {sujet!r}")

    def habiller_chaine(self, question: str, chaine: ChaineRaisonnement2D) -> str:
        if chaine.action_outil_pc:
            return chaine.to_op_json()
        if chaine.verdict == "OUVERT":
            return f"Je n'ai pas cette info dans mon .mmap pour {chaine.requete_cherche}, je vais vérifier ça. <CHERCHE>{chaine.requete_cherche}</CHERCHE>"
        if chaine.verdict == "REFUTE":
            f = chaine.fiches_actives[0]
            return f"Non, c'est faux ({f.concept}) : {chaine.brule_declenche}. En réalité : {f.vertical.to_text()}."
        if chaine.mode_croisement and len(chaine.fiches_actives) >= 2:
            fa, fb = chaine.fiches_actives[0], chaine.fiches_actives[1]
            return f"Comparaison {fa.concept} vs {fb.concept} — {fa.concept} ({fa.vertical.to_text()}) s'oppose à {fb.concept} ({fb.vertical.to_text()})."
        f = chaine.fiches_actives[0]
        base = f"{f.concept} : {f.vertical.to_text()}."
        if f.horizontal:
            base += " " + " ; ".join(h.to_text(f.concept) for h in f.horizontal[:2]) + "."
        if chaine.voisins_propagues:
            v_txt = ", ".join(f"{lh.relation} -> {vf.concept}" for lh, vf in chaine.voisins_propagues[:2])
            base += f" Liens graphes : {v_txt}."
        return base


# ==============================================================================
# 2. LA BOUCLE D'APPRENTISSAGE INFINIE SOUVERAINE
# ==============================================================================

class AlixBoucleInfinie:
    """Boucle fermée complète : Question -> Sonde 2D -> (<CHERCHE> -> Distiller -> Graver .mmap) -> Réponse."""

    def __init__(
        self,
        substrat: SubstratConceptuelMmap,
        langage: OrganeLangageBase,
        source_cherche: Callable[[str], str | None] | None = None,
    ):
        self.substrat = substrat
        self.moteur = MoteurRaisonnement2D(substrat)
        self.langage = langage
        self.source_cherche = source_cherche

    def apprendre_extrait(
        self,
        extrait_brut: str,
        sujet: str = "",
        echelle_hint: str | None = None,
        provenance: str = "CHERCHE_WEB",
        validations_reelles: int = 0,
    ) -> dict:
        """Exécute la distillation 100 % EN AMONT (0 LLM, 0 bouche) -> Validation stricte -> Gravure 1-coup `.mmap`.

        Note : Seul `LangageBancDeterministe` avec un `oracle_distillation` explicite (tests unitaires)
        peut injecter une fiche de banc ; aucun modèle de bouche (RWKV-7 / LLM) n'est jamais appelé en amont.
        """
        raw_2d: str
        fiche: FicheConcept2D | None
        errs: list[str]
        if (
            isinstance(self.langage, LangageBancDeterministe)
            and self.langage.oracle_distillation
            and (extrait_brut in self.langage.oracle_distillation or sujet in self.langage.oracle_distillation)
        ):
            raw_2d = self.langage.distiller_en_alix_2d(extrait_brut, sujet=sujet, echelle_hint=echelle_hint)
            fiche, errs = parse_alix_2d_text(raw_2d, provenance=provenance)
        else:
            fiche, raw_2d, errs = distiller_en_alix_2d_0llm(
                extrait_brut,
                sujet=sujet,
                echelle_hint=echelle_hint,
                provenance=provenance,
            )
        if fiche is None:
            return {"status": "DISTILLATION_INVALIDE", "errors": errs, "raw_2d": raw_2d}
        fiche.validations_reelles = validations_reelles
        grav = self.substrat.graver_1shot(fiche)
        return {"status": grav["status"], "fiche": fiche, "gravure": grav, "raw_2d": raw_2d}

    def interroger(self, question: str, auto_apprendre: bool = True) -> dict:
        """Exécute un tour complet (avec apprentissage automatique si `source_cherche` est branchée)."""
        chaine = self.moteur.raisonner(question)
        apprentissage = None

        # Si trou honnête dans `.mmap` ET qu'une source `<CHERCHE>` est branchée -> boucle auto-évolutive !
        if chaine.verdict == "OUVERT" and auto_apprendre and self.source_cherche is not None:
            extrait = self.source_cherche(chaine.requete_cherche)
            if extrait:
                apprentissage = self.apprendre_extrait(
                    extrait,
                    sujet=chaine.requete_cherche,
                    echelle_hint=chaine.echelle,
                    provenance="CHERCHE_WEB",
                )
                fiche_neuve: FicheConcept2D | None = apprentissage.get("fiche")
                if fiche_neuve is not None:
                    if apprentissage["status"] in ("GRAVE_NOUVEAU", "FUSIONNE_ENRICHI"):
                        # Re-sonder le `.mmap` fraîchement enrichi (prouve le rappel immédiat !)
                        chaine = self.moteur.raisonner(question)
                    elif apprentissage["status"] == "SKIPPED_EPHEMERE":
                        # Répondre sur le coup sans avoir pollué le `.mmap` durable !
                        chaine = ChaineRaisonnement2D(
                            question=question,
                            echelle=fiche_neuve.echelle,
                            contexte="EPHEMERE",
                            verdict="PROUVE",
                            fiches_actives=[fiche_neuve],
                            trace_etapes=chaine.trace_etapes + [f"6. Donnée EPHEMERE utilisée sur le coup (0 gravure .mmap)"],
                        )

        reponse = self.langage.habiller_chaine(question, chaine)
        return {
            "question": question,
            "verdict": chaine.verdict,
            "echelle": chaine.echelle,
            "contexte": chaine.contexte,
            "reponse": reponse,
            "chaine": chaine,
            "apprentissage": apprentissage,
        }
