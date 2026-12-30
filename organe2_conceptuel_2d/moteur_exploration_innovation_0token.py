#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moteurs Actifs 0-Token d'Exploration de l'Inconnu & d'Innovation en 6 Paliers (`moteur_exploration_innovation_0token.py`).

100 % ZÉRO TOKEN · 0 LLM · 0 GPU · 100 % STDLIB PYTHON · BRANCHÉ SUR LE SUBSTRAT 1 000 000+ FICHES D'ALIX.

Implémente directement dans le pipeline vivant d'Alix les deux créations souveraines de Christian Duguay :

  1. **Moteur A — Exploration de l'Inconnu (`ExplorateurInconnu0Token`)** :
     - **Four Micro-Ondes (Déduction Fractale par Tiers Exclu)** : partition exhaustive `U = A ∪ B` (`A ∩ B = ∅`),
       soustraction analytique de `A` appuyée sur les invariants/règles `M-` du substrat, chute dans `B`,
       puis 2e réduction fractale `B = B1 ∪ B2`.
     - **Index Inversé + Orbe Topologique (Live sur le graphe 1M+ fiches !)** : sonde les fiches et arêtes
       horizontales sur le sujet demandé, classe le type d'inconnu (*ignorance / occultation / inconnu réel*),
       applique le **Critère à Double Condition** (forme structurée de l'absence + motif convergent d'échecs),
       repère les **mortaises fantômes** (concepts cités en arêtes mais encore sans fiche propre !) et tient
       la zone ouverte sans remplissage spéculatif.
     - **Double Regard & 9 Filtres de Clôture (`F1..F9`)** : analyse un énoncé/sujet sur ses 2 versants
       couplés (Dehors + Dedans) + les 3 Questions Finales.
     - **Diagnostic STRIC Micro-Macro & Test du Décret (`Chronos` vs `Kairos`)** : vérifie les 5 temps
       (Substrat → Traitement → Résultat → Interprétation → Création) ou soumet un verdict temporel au Test du Décret.

  2. **Moteur B — Innovation & Protocole Universel de Recherche en 6 Paliers (`MoteurInnovation6Paliers0Token`)** :
     - Exécute l'algorithme complet de **l'Entonnoir Stochastique en 6 Paliers** (`devis_recherche.py` natif
       + briques dynamiques puisées en direct dans le substrat 2D d'Alix à 1 000 000+ fiches !) :
       Palier 1 (Problématique + 7 Réflexes KAIROS / Index Inversé de ce qui est tu) →
       Palier 2 (Déconstruction de la rustine + Question Directrice) →
       Palier 3 (4 Champs Sémantiques `OP 30 % / DEB 25 % / LAT 20 % / FRIC 25 %`) →
       Palier 4 (Brassage combinatoire de 150 architectures interdisciplinaires + pont substrat 1M) →
       Palier 5 (Filtre Impitoyable du Présent : `TRL moyen >= 7.0`, `min brique >= 6`, `anti-friction >= 80 %`,
       transparence exacte des chimères rejetées) →
       Palier 6 (Matrice de Pareto Top 3 + Architecture Championne + Feuille de route en 5 Jalons Falsifiables).
"""

from __future__ import annotations

import hashlib
import itertools
import random
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from alix_2d_schema import norm_ascii

# ==============================================================================
# 1. STRUCTURES & CORPUS MULTIDISCIPLINAIRE DU PROTOCOLE UNIVERSEL (6 PALIERS)
# ==============================================================================

@dataclass
class HypotheseComposant:
    nom: str
    champ_id: str                # 'OP' | 'DEB' | 'LAT' | 'FRIC'
    domaine: str
    principe_fondateur: str
    score_performance: float
    score_anti_friction: float
    trl_maturite: int
    fabricabilite_score: float
    explication: str


@dataclass
class PropositionRecherche:
    id_prop: str
    nom: str
    composants: Dict[str, HypotheseComposant]
    hybridation_interdisciplinaire: List[str]
    score_performance: float = 0.0
    score_anti_friction: float = 0.0
    score_maturite_presente: float = 0.0
    score_pareto_global: float = 0.0
    est_constructible: bool = False
    feuille_de_route_atelier: List[str] = field(default_factory=list)


_CORPUS_6PALIERS: List[HypotheseComposant] = [
    # OP (30 %)
    HypotheseComposant("Commutation Optique Cohérente (MZI)", "OP", "physique", "Interférométrie sans dissipation de charge", 98.0, 98.0, 8, 8.5, "Calcul/routage à vitesse lumineuse."),
    HypotheseComposant("Bascule de Spin (SOT)", "OP", "physique", "Orientation magnétique pure sans courant de conduction", 88.0, 92.0, 8, 8.0, "Zéro effet Joule parasite."),
    HypotheseComposant("Aménagement Radial (Épine + Antennes)", "OP", "sociologie", "Découplage spatial entre axe vital et zones exposées", 95.0, 92.0, 9, 10.0, "Soustrait le cœur aux aléas récurrents."),
    HypotheseComposant("Consensus Décentralisé sans Verrou (Gossip/CRDT)", "OP", "informatique", "Convergence épidémique tolérante aux pannes sans verrou central", 92.0, 89.0, 9, 9.5, "Élimine la contention d'écriture."),
    HypotheseComposant("Catalyse Bio-Inspirée Basse Énergie (Fe-N-C)", "OP", "chimie", "Coordination biomimétique à température ambiante", 89.0, 94.0, 7, 7.5, "Réduit drastiquement l'énergie d'activation."),
    HypotheseComposant("Homéostasie Auto-Stabilisante", "OP", "biologie", "Rétroaction négative locale proportionnelle à l'écart", 90.0, 91.0, 9, 9.0, "Stabilité sans contrôleur centralisé."),
    # DEB (25 %)
    HypotheseComposant("Multiplexage WDM Passif (Si3N4)", "DEB", "physique", "N canaux simultanés dans un même guide d'onde passif", 98.0, 96.0, 8, 8.5, "Débit massif sans gonfler l'empreinte."),
    HypotheseComposant("Streaming Zéro-Copie mmap/Shards", "DEB", "informatique", "Accès direct aux pages disque sans sérialisation ni copie RAM", 97.0, 95.0, 9, 10.0, "Bande passante saturée à empreinte plate."),
    HypotheseComposant("Écoulement Gravitaire Passif", "DEB", "mecanique", "Gradient naturel sans pompe active", 92.0, 98.0, 9, 10.0, "Flux continu sans énergie motrice."),
    HypotheseComposant("Microfluidique Diphasique", "DEB", "mecanique", "Chaleur latente liquide-vapeur maximale", 91.0, 85.0, 8, 8.0, "Extraction thermique extrême."),
    HypotheseComposant("Maillage Polycentrique Interconnecté", "DEB", "sociologie", "Nœuds secondaires multiples sans goulot unique", 88.0, 90.0, 9, 9.5, "Routage alternatif résilient."),
    # LAT (20 %)
    HypotheseComposant("Propagation Photonique Guidée (0,68c)", "LAT", "physique", "Signal sans constante capacitive RC", 99.0, 99.0, 8, 8.5, "Transit quasi instantané."),
    HypotheseComposant("Index B-Tree / Interruption O(1)", "LAT", "informatique", "Accès direct en temps constant sans scan linéaire", 96.0, 95.0, 9, 10.0, "Latence bornée même au million d'entrées."),
    HypotheseComposant("Transport Balistique (Graphène)", "LAT", "chimie", "Libre parcours moyen supérieur au canal", 94.0, 93.0, 7, 7.5, "Traversée sans diffusion inélastique."),
    HypotheseComposant("Zone Tampon Déportée en Amont", "LAT", "sociologie", "Absorption préalable avant le cœur critique", 88.0, 92.0, 9, 9.5, "Désamorce l'onde de choc avant impact."),
    HypotheseComposant("Diffusion Passive par Gradient", "LAT", "biologie", "Équilibrage spontané régi par loi de Fick", 80.0, 95.0, 9, 9.0, "Réaction locale sans dépense active."),
    # FRIC (25 %)
    HypotheseComposant("Plancher Thermique Graphène / Diamant CVD", "FRIC", "physique", "Conductivité phononique > 2000 W/mK", 96.0, 97.0, 8, 8.0, "Drainage thermique immédiat."),
    HypotheseComposant("Retrait Stratégique & Dissipation Libre", "FRIC", "sociologie", "Supprimer l'obstacle inutile : laisser la force se dissiper", 99.0, 99.0, 9, 10.0, "Zéro coût d'usure ni reconstruction."),
    HypotheseComposant("Immutabilité MVCC / Copy-on-Write", "FRIC", "informatique", "Lectures/écritures sans blocage mutuel", 94.0, 95.0, 9, 10.0, "Zéro interblocage."),
    HypotheseComposant("Calcul Réversible Adiabatique", "FRIC", "physique", "Recyclage de charge par bascule oscillante", 90.0, 94.0, 7, 8.0, "Réduit ~90 % la dissipation."),
    HypotheseComposant("Canaux Topologiques Chiraux (Labo)", "FRIC", "physique", "Conduction de bord sans rétro-diffusion", 95.0, 98.0, 5, 4.0, "TRL 5 de laboratoire — rejeté au Palier 5 !"),
]


# ==============================================================================
# 2. DÉTECTEURS EXPLICITES (NE DÉTOURNENT JAMAIS LES QUESTIONS FACTUELLES OR !)
# ==============================================================================

_TRIG_INNOV_6P_RE = re.compile(
    r"(?:"
    r"\b(?:innove|innover|devis de recherche|protocole universel(?: de recherche)?|entonnoir stochastique|6 paliers|six paliers)\b"
    r"|\b(?:lance|fais|execute|exécute|applique)(?:-moi|\s+moi)?\s+(?:un\s+|le\s+)?(?:devis|protocole|entonnoir|moteur d'innovation)\b"
    r"|\b(?:resous|résous|debloque|débloque|casse)\s+(?:le\s+|un\s+)?verrou\s+syst"
    r")",
    re.I,
)

_TRIG_EXPLOR_RE = re.compile(
    r"(?:"
    r"\b(?:explore|explorer|sonde|cartographie)\s+(?:l['’]?\s*inconnu|les\s+creux|les\s+trous|la\s+frontiere|la\s+frontière)\b"
    r"|\b(?:passe|soumets|applique)\b.{0,40}\b(?:four\s+micro[- ]?ondes|tiers\s+exclu\s+fractal|deduction\s+fractale|déduction\s+fractale)\b"
    r"|\b(?:four\s+micro[- ]?ondes|deduction\s+fractale|déduction\s+fractale)\s+(?:sur|pour|:)\b"
    r"|\b(?:applique|passe|fais)\b.{0,35}\b(?:double\s+regard|9\s+filtres|neuf\s+filtres|index\s+invers[eé]|test\s+du\s+d[eé]cret|diagnostic\s+stric|orbe\s+topologique)\b"
    r"|\b(?:index\s+invers[eé]|double\s+regard|test\s+du\s+d[eé]cret|diagnostic\s+stric|orbe\s+topologique)\s+(?:sur|pour|de|:)\b"
    r")",
    re.I,
)

_IS_FACTUAL_DEF_RE = re.compile(
    r"^(?:c'est quoi|cest quoi|qu'est-ce que|explique(?:-moi)?|definis|définis|qui est|est-ce vrai|vrai que)\b",
    re.I,
)


def _extraire_cible_sujet(question: str) -> str:
    for pat in (
        r"(?::|\b(?:sur|pour|concernant|a propos de|à propos de|autour de)\s+)(.+?)(?:[?!.]|$)",
        r"\b(?:de|d')\s+(.+?)(?:[?!.]|$)",
    ):
        m = re.search(pat, question, re.I)
        if m:
            s = m.group(1).strip(" .,?!\"'«»")
            s = re.sub(r"^(?:l'\s*|(?:le|la|les|un|une|des)\s+)", "", s, flags=re.I)
            if len(s) >= 3:
                return s
    clean = re.sub(
        r"^(?:alix[,\s]+)?(?:lance|fais|applique|passe|explore|innove|execute|exécute|soumets)(?:-moi|\s+moi)?\s+",
        "",
        question.strip(),
        flags=re.I,
    )
    return clean.strip(" .,?!\"'")


# ==============================================================================
# 3. MOTEUR A : EXPLORATION DE L'INCONNU (0 TOKEN · LIVE SUR SUBSTRAT 1M+)
# ==============================================================================

_FILTRES_SIGNAUX: List[Tuple[str, str, re.Pattern, str]] = [
    ("F1", "Condamnation par décret", re.compile(r"\b(complotist|pseudo[- ]?scientif|derive|dérive|ridicule|absurde|tout le monde sait|consensus rejette|officiel(?:le)? rejette)\b", re.I), "Demander *pourquoi* c'est faux, pas *qui* le décrète."),
    ("F2", "Attaque du porteur", re.compile(r"\b(marginal|illumin[eé]|charlatan|pas de dipl[oô]me|agenda cach[eé]|boomer|woke|na[iï]f|incomp[eé]tent)\b", re.I), "Reformuler l'argument sans nommer qui le porte."),
    ("F3", "Destruction du milieu", re.compile(r"\b(interdi|banni|censur|d[eé]plateform|bloqu[eé]|couper le financement|fermer la revue)\b", re.I), "Demander pourquoi on attaque le canal plutôt que le contenu."),
    ("F4", "Effacement silencieux", re.compile(r"\b(introuvable|aucune source|n'en parlent pas|ignor[eé]|absent des manuels|personne n'en parle)\b", re.I), "Traiter l'absence comme un signal à vérifier, jamais comme preuve d'inexistence."),
    ("F5", "Déclassement savant", re.compile(r"\b(anecdotique|new age|esot[eé]rique|[eé]sot[eé]rique|folklorique|parapsycholog|th[eé]orie marginale|pas s[eé]rieux)\b", re.I), "Juger la méthode et la testabilité, pas l'étiquette de case."),
    ("F6", "Pathologisation", re.compile(r"\b(psychose|fou|folle|d[eé]lire|trouble|sympt[oô]me|devrais consulter|hallucin|stress|fatigue)\b", re.I), "Décrire le vécu brut avant toute grille diagnostique."),
    ("F7", "Remplacement de cadre", re.compile(r"\b(d[eé]pass[eé]|moyen[aâ]geux|d'un autre si[eè]cle|on est en 202\d|avant on croyait|ne se pose plus)\b", re.I), "Vérifier si l'ancien cadre a été réfuté ou simplement rendu invisible."),
    ("F8", "Criminalisation", re.compile(r"\b(dangereux d'y penser|ill[eé]gal|poursuites|interdit de penser|tabou|immoral|infraction)\b", re.I), "Séparer la question morale/légale de la question de vérité."),
    ("F9", "Classification secrète", re.compile(r"\b(classifi[eé]|confidentiel|secret d'[eé]tat|s[eé]curit[eé] nationale|non consultable|sous scell[eé]s)\b", re.I), "Reconnaître le verrouillage sans remplir le vide par spéculation ni déni."),
]


class ExplorateurInconnu0Token:
    """Exécute les 4 instruments d'exploration de l'inconnu de Christian Duguay en 0-token."""

    def executer(self, question: str, substrat_2d: Any = None) -> Optional[Dict[str, Any]]:
        q = (question or "").strip()
        if not q or _IS_FACTUAL_DEF_RE.match(q) or not _TRIG_EXPLOR_RE.search(q):
            return None

        low = norm_ascii(q)
        sujet = _extraire_cible_sujet(q)

        # MODE 1 : TEST DU DÉCRET (CHRONOS vs KAIROS)
        if "test du decret" in low or "chronos" in low or "kairos" in low:
            est_couche = bool(re.search(r"\b(date|calendrier|heure|semaine|fuseau|age|âge|202\d|si[eè]cle|d[eé]pass[eé]|trop tard|d[eé]lai|horaire|retraite|l[eé]gal)\b", low))
            verdict_temps = (
                "**CHRONOS (couche humaine de numérotation)** — sensible au décret : peut être réformé par décision humaine. "
                "Utile pour se coordonner, mais sans autorité de verdict sur la valeur réelle du sujet."
                if est_couche
                else "**KAIROS (fond de mûrissement réel)** — insensible au décret : aucune décision ni calendrier ne force la convergence des conditions. "
                "Lire les conditions présentes (ce qui est réuni / ce qui manque) plutôt que l'horloge."
            )
            synthese = (
                f"**Test du Décret (Chronos vs Kairos)** sur : *« {sujet} »*\n"
                f"• Question-lame : *« Est-ce que ça pourrait être changé par décision humaine ? »*\n"
                f"• Verdict : {verdict_temps}\n"
                f"• Application Double Regard : reformule ton jugement sans mentionner de date, d'âge ni de position sur la ligne — si rien ne reste, il n'y avait pas d'examen."
            )
            return {"mode": "test_du_decret", "synthese": synthese, "faits": ["Test du Décret appliqué", sujet], "data": {"sujet": sujet, "chronos": est_couche}}

        # MODE 2 : DOUBLE REGARD & 9 FILTRES DE CLÔTURE (F1..F9)
        if "double regard" in low or "9 filtres" in low or "neuf filtres" in low:
            actifs = [(code, nom, act) for code, nom, pat, act in _FILTRES_SIGNAUX if pat.search(q)]
            lines = [f"**Analyse en Double Regard & 9 Filtres (F1–F9)** sur : *« {sujet} »*"]
            if actifs:
                lines.append(f"• **Filtres détectés dehors ({len(actifs)}) :**")
                for code, nom, act in actifs:
                    lines.append(f"  - **{code} — {nom}** → {act}")
            else:
                lines.append("• **Dehors** : aucun marqueur lexical brutal F1–F9 dans la formulation ; vérifier **F4 (effacement silencieux)** et **F7 (cadre implicite non questionné)**.")
            lines.append("• **Versant Intérieur (Regard Inversé)** : repère la pression de fermeture que ce sujet déclenche en toi (envie de conclure vite, de ranger dans une case ou d'éviter la question) et maintiens l'examen ouvert.")
            lines.append("• **Les 3 Questions Finales** : (1) Ai-je examiné le contenu ou accepté un verdict ? (2) Puis-je formuler l'argument adverse sans caricature ? (3) Est-ce que je maintiens l'incertitude ou je force une conclusion ?")
            return {"mode": "double_regard_f9", "synthese": "\n".join(lines), "faits": [f"Filtres actifs : {[a[0] for a in actifs]}"], "data": {"sujet": sujet, "filtres": [a[0] for a in actifs]}}

        # MODE 3 : DIAGNOSTIC STRIC MICRO-MACRO (5 TEMPS)
        if "diagnostic stric" in low or ("stric" in low and "sur" in low):
            echo_sub = self._sonder_contexte(sujet, substrat_2d)
            synthese = (
                f"**Diagnostic STRIC Micro-Macro (5 temps)** sur : *« {sujet} »*\n"
                f"1. **Substrat** (donné de départ) : matière, contexte ou ressources initiales de « {sujet} ».\n"
                f"2. **Traitement** (transformation active) : opération réelle qui transforme ce substrat.\n"
                f"3. **Résultat** (état atteint) : aboutissement stabilisé observable à cette échelle.\n"
                f"4. **Interprétation** (lecture dans sa géométrie propre — réactive, mémorielle ou réflexive) : comment l'état atteint oriente le cycle suivant.\n"
                f"5. **Création** (débordement fécond) : ce qui sort du cycle pour devenir substrat d'un autre cycle.\n"
                f"• **Règle de transfert** : si un temps manque, rien ne s'annule — le résultat transfère à une autre échelle. Vérifie en Double Regard quel temps manque ici."
                + (f"\n• **Ancrage substrat 2D** : {echo_sub}" if echo_sub else "")
            )
            return {"mode": "diagnostic_stric", "synthese": synthese, "faits": ["Diagnostic STRIC 5 temps"], "data": {"sujet": sujet}}

        # MODE 4 : FOUR MICRO-ONDES (DÉDUCTION FRACTALE PAR TIERS EXCLU)
        if "four micro" in low or "tiers exclu" in low or "deduction fractale" in low:
            hits, brules, fantomes = self._inspecter_graphe_2d(sujet, substrat_2d)
            preuves_a = brules[:2] if brules else [
                "Toute piste violant un bilan de conservation, la reproductibilité empirique ou une loi dure M- est réfutée (¬A)."
            ]
            # Niveau 1 : Partition exhaustive U = A ∪ B
            b1_label = "Sous-espace cohérent avec les invariants mesurables et reproductibles (B)"
            # Niveau 2 (Fractal) : B = B1 ∪ B2
            if hits:
                echelles = sorted({h["fiche"].echelle for h in hits})
                b2_label = f"Noyau opératoire aux échelles {', '.join(echelles)} relié à {hits[0]['fiche'].concept}"
            else:
                b2_label = f"Zone d'inconnu structurée autour de « {sujet} » exigeant une épreuve empirique ciblée (B2)"
            synthese = (
                f"**Four Micro-Ondes — Déduction Fractale par Tiers Exclu** sur : *« {sujet} »*\n"
                f"*(On ne définit pas l'inconnu positivement : on soustrait l'impossible pour faire émerger le contour nécessaire.)*\n\n"
                f"• **Niveau 1 (Partition exhaustive `U = A ∪ B`, `A ∩ B = ∅`) :**\n"
                f"  - ❌ Branche `A` soustraite : hypothèses ad hoc / rustines violant les invariants durs ({preuves_a[0][:140]}).\n"
                f"  - ✅ Chute par Tiers Exclu (`¬A ⇒ B`) : **{b1_label}**.\n"
                f"• **Niveau 2 (Récursion fractale `B = B1 ∪ B2`) :**\n"
                f"  - ❌ Sous-branche `B1` éliminée : effets de surface non reproductibles / bruit non ancré.\n"
                f"  - 🎯 Résidu fractal `B2` isolé : **{b2_label}**.\n"
                + (f"• **Mortaises fantômes repérées à tester au Niveau 3** : {', '.join(fantomes[:4])}." if fantomes else "• **Suite (Niveau 3)** : proposer une partition mesurable qui coupe `B2` en deux issues empiriquement exclusives.")
            )
            return {
                "mode": "four_micro_ondes",
                "synthese": synthese,
                "faits": ["Partition U=A∪B + Tiers Exclu", f"Résidu B2 : {b2_label}"],
                "data": {"sujet": sujet, "hits": len(hits), "fantomes": fantomes[:6]},
            }

        # MODE 5 (PAR DÉFAUT) : INDEX INVERSÉ + ORBE TOPOLOGIQUE SUR LE SUBSTRAT 1M+
        hits, brules, fantomes = self._inspecter_graphe_2d(sujet, substrat_2d)
        n_hits = len(hits)
        or_hits = [h for h in hits if h.get("tier") == "OR"]
        echelles_vues = sorted({h["fiche"].echelle for h in hits})
        echelles_absentes = [e for e in ("PHYSIQUE", "MATERIEL", "CODE", "HUMAIN", "MACRO") if e not in echelles_vues]

        if n_hits == 0:
            type_inconnu = "**Inconnu réel ou ignorance non indexée** (0 fiche ancrée dans mon million de fiches)"
            cond1 = f"Contour net : aucun nœud dans le substrat 2D pour « {sujet} »."
        elif not or_hits:
            type_inconnu = "**Zone périphérique `SEUIL` non consolidée en `OR`** (savoir brut présent, mais aucun invariant `OR` ni piège `M-` scellé)"
            cond1 = f"{n_hits} fiches `SEUIL` trouvées ({', '.join(echelles_vues)}), mais absence totale aux échelles {', '.join(echelles_absentes[:3]) or 'aucune'}."
        else:
            type_inconnu = "**Frontière connue avec trous périphériques** (noyau `OR` présent, mais creux détectés sur ses bordures)"
            cond1 = f"Ancrage `OR` sur « {or_hits[0]['fiche'].concept} », mais angles morts aux échelles {', '.join(echelles_absentes[:3]) or 'transversales'}."

        lines = [
            f"**Index Inversé & Orbe Topologique (Exploration de l'Inconnu)** — *« {sujet} »*",
            f"• **Qualification de l'inconnu** : {type_inconnu}.",
            f"• **Condition 1 (Forme structurée de l'absence)** : {cond1}",
            f"• **Condition 2 (Convergence des cadres)** : comparer les échelles présentes ({', '.join(echelles_vues) or 'aucune'}) avec les échelles muettes ({', '.join(echelles_absentes) or 'toutes couvertes'}) pour voir si plusieurs disciplines butent au même point.",
        ]
        if fantomes:
            lines.append(f"• **Mortaises fantômes détectées dans mon graphe 1M+ (creux du casse-tête)** : {', '.join(fantomes[:5])} — cités par des arêtes horizontales mais encore sans fiche dédiée.")
        if hits:
            ancres = ", ".join(f"{h['fiche'].concept} [{h['tier']}]" for h in hits[:3])
            lines.append(f"• **Points d'appui connus au bord du trou** : {ancres}.")
        lines.append("• **Posture Index Inversé** : *« Il y a un trou structuré là, ça mérite qu'on regarde. »* Zone gardée ouverte sans la remplir par spéculation.")
        return {
            "mode": "index_inverse_orbe",
            "synthese": "\n".join(lines),
            "faits": [f"Index Inversé : {n_hits} appuis, {len(fantomes)} mortaises fantômes"],
            "data": {"sujet": sujet, "hits": n_hits, "or_hits": len(or_hits), "echelles_absentes": echelles_absentes, "fantomes": fantomes[:6]},
        }

    def _sonder_contexte(self, sujet: str, substrat_2d: Any) -> str:
        if substrat_2d is None or not sujet:
            return ""
        try:
            hits = substrat_2d.sonder_top_k(sujet, top_k=2, seuil=0.80)
            if hits:
                f = hits[0]["fiche"]
                return f"« {f.concept} » ({f.echelle}, {hits[0]['tier']})"
        except Exception:
            pass
        return ""

    def _inspecter_graphe_2d(self, sujet: str, substrat_2d: Any) -> Tuple[List[Dict[str, Any]], List[str], List[str]]:
        if substrat_2d is None or not sujet:
            return [], [], []
        hits: List[Dict[str, Any]] = []
        brules: List[str] = []
        fantomes: List[str] = []
        try:
            hits = substrat_2d.sonder_top_k(sujet, top_k=5, seuil=0.75)
            seen_f = set()
            for h in hits:
                f = h["fiche"]
                brules.extend(f.brules[:2])
                for lh in f.horizontal[:4]:
                    cn = norm_ascii(lh.cible)
                    if not cn or cn in seen_f:
                        continue
                    seen_f.add(cn)
                    row = substrat_2d._conn.execute(
                        "SELECT 1 FROM fiches WHERE concept_norm = ? LIMIT 1", (cn,)
                    ).fetchone()
                    if row is None:
                        fantomes.append(lh.cible)
        except Exception:
            pass
        return hits, brules, fantomes


# ==============================================================================
# 4. MOTEUR B : INNOVATION & PROTOCOLE UNIVERSEL EN 6 PALIERS (0 TOKEN)
# ==============================================================================

class MoteurInnovation6Paliers0Token:
    """Exécute l'Entonnoir Stochastique en 6 Paliers de Christian Duguay couplé au substrat 1M+ d'Alix."""

    def executer(self, question: str, substrat_2d: Any = None) -> Optional[Dict[str, Any]]:
        q = (question or "").strip()
        if not q or _IS_FACTUAL_DEF_RE.match(q) or not _TRIG_INNOV_6P_RE.search(q):
            return None

        sujet = _extraire_cible_sujet(q)
        if len(sujet) < 3:
            sujet = q
        t_low = norm_ascii(sujet)

        # Palier 1 : Problématique empirique + Index Inversé (ce qui est tu)
        contraintes_tues = self._identifier_contraintes_tues(t_low)

        # Palier 2 : Déconstruction de la rustine + Question Directrice
        fausse_piste, question_dir = self._palier2_deconstruction(sujet, t_low)

        # Palier 4 : Enrichir le corpus canonique avec des briques vivantes puisées dans le substrat 1M+ d'Alix !
        corpus = list(_CORPUS_6PALIERS)
        briques_substrat = self._puiser_briques_substrat_1m(sujet, substrat_2d)
        corpus.extend(briques_substrat)

        briques_par_champ: Dict[str, List[HypotheseComposant]] = {
            cid: [b for b in corpus if b.champ_id == cid] for cid in ("OP", "DEB", "LAT", "FRIC")
        }
        toutes = list(itertools.product(
            briques_par_champ["OP"],
            briques_par_champ["DEB"],
            briques_par_champ["LAT"],
            briques_par_champ["FRIC"],
        ))

        seed = int(hashlib.blake2b(t_low.encode("utf-8"), digest_size=4).hexdigest(), 16)
        rng = random.Random(seed)
        echantillon = rng.sample(toutes, min(150, len(toutes)))

        temp = 0.75
        propositions: List[PropositionRecherche] = []
        for idx, (b_op, b_deb, b_lat, b_fric) in enumerate(echantillon, 1):
            domaines = sorted({b_op.domaine, b_deb.domaine, b_lat.domaine, b_fric.domaine})
            comp = {"OP": b_op, "DEB": b_deb, "LAT": b_lat, "FRIC": b_fric}
            perf = round(b_op.score_performance * 0.30 + b_deb.score_performance * 0.25 + b_lat.score_performance * 0.20 + b_fric.score_performance * 0.25, 1)
            antifric = round(b_op.score_anti_friction * 0.25 + b_deb.score_anti_friction * 0.20 + b_lat.score_anti_friction * 0.15 + b_fric.score_anti_friction * 0.40, 1)
            trl_moy = sum(x.trl_maturite for x in comp.values()) / 4.0
            fab_moy = sum(x.fabricabilite_score for x in comp.values()) / 4.0
            mat = round((trl_moy * 10.0 + fab_moy * 10.0) / 2.0, 1)
            min_trl = min(x.trl_maturite for x in comp.values())
            constructible = (trl_moy >= 7.0 and min_trl >= 6)
            pareto = round(perf * 0.35 + antifric * 0.35 + mat * 0.25 + len(domaines) * 1.5 * temp, 2)
            propositions.append(PropositionRecherche(
                id_prop=f"DEV_{idx:03d}",
                nom=f"Archi-{idx:03d} [{b_op.nom.split()[0]} × {b_deb.nom.split()[0]} × {b_fric.nom.split()[0]}]",
                composants=comp,
                hybridation_interdisciplinaire=domaines,
                score_performance=perf,
                score_anti_friction=antifric,
                score_maturite_presente=mat,
                score_pareto_global=pareto,
                est_constructible=constructible,
            ))

        # Palier 5 : Filtre impitoyable du Présent (TRL >= 7.0, brique >= 6, Anti-Friction >= 80 %)
        viables = [p for p in propositions if p.est_constructible and p.score_anti_friction >= 80.0]
        viables.sort(key=lambda x: x.score_pareto_global, reverse=True)
        rejetees = len(propositions) - len(viables)
        champ = viables[0]
        c = champ.composants

        # Palier 6 : Feuille de route en 5 Jalons Falsifiables
        jalons = [
            f"Jalon 1 (Substrat OP) : Implanter « {c['OP'].nom} » [{c['OP'].domaine}] — {c['OP'].principe_fondateur}.",
            f"Jalon 2 (Canal DEB) : Déployer « {c['DEB'].nom} » [{c['DEB'].domaine}] — {c['DEB'].principe_fondateur}.",
            f"Jalon 3 (Latence LAT) : Verrouiller « {c['LAT'].nom} » [{c['LAT'].domaine}] — {c['LAT'].principe_fondateur}.",
            f"Jalon 4 (Blindage FRIC) : Activer « {c['FRIC'].nom} » [{c['FRIC'].domaine}] — {c['FRIC'].principe_fondateur}.",
            f"Jalon 5 (Banc de Falsification) : Mesurer sous charge réelle ; échec acté si l'anti-friction tombe sous {champ.score_anti_friction:.1f} % ou si le rendement terrain (Q_ingénierie) diverge du bilan théorique.",
        ]
        champ.feuille_de_route_atelier = jalons

        top3_lines = [
            f"  #{i} {p.nom} | Perf={p.score_performance}% · Anti-Fric={p.score_anti_friction}% · Maturité={p.score_maturite_presente}% · **Pareto={p.score_pareto_global}** ({', '.join(p.hybridation_interdisciplinaire)})"
            for i, p in enumerate(viables[:3], 1)
        ]

        ancrage_1m = (
            f" (+ {len(briques_substrat)} briques extraites en direct de mon substrat 1M+ fiches : "
            + ", ".join(b.nom for b in briques_substrat[:3]) + ")"
            if briques_substrat
            else ""
        )

        synthese = (
            f"**Protocole Universel de Recherche & d'Innovation — Entonnoir Stochastique en 6 Paliers**\n"
            f"*(Théorème Duguay · 0 token · 0 chimère)*\n\n"
            f"**[Palier 1 — Problématique Empirique & Index Inversé KAIROS]**\n"
            f"• Friction brute : « {sujet} ».\n"
            f"• Ce qui est tu (Index Inversé) : {contraintes_tues}\n\n"
            f"**[Palier 2 — Déconstruction de la Rustine & Question Directrice]**\n"
            f"• ❌ Fausse piste conservatrice (rustine) : {fausse_piste}\n"
            f"• 🎯 Question Directrice : {question_dir}\n\n"
            f"**[Palier 3 — Cadre Conceptuel]**\n"
            f"• 4 Champs pondérés : `OP` Opérationnel (30 %) · `DEB` Débit/Échelle (25 %) · `LAT` Latence (20 %) · `FRIC` Anti-Friction (25 %).\n\n"
            f"**[Palier 4 & 5 — Exploration Latente & Filtre du Présent (TRL ≥ 7,0 · brique ≥ 6 · Anti-Fric ≥ 80 %)]**\n"
            f"• **{len(propositions)}** architectures combinatoires générées{ancrage_1m} → **{len(viables)} qualifiées** | **{rejetees} chimères rejetées** (ex. briques TRL < 6).\n\n"
            f"**[Palier 6 — Matrice de Pareto (Top 3) & Plan d'Atelier en 5 Jalons Falsifiables]**\n"
            + "\n".join(top3_lines)
            + f"\n\n• **Championne retenue** : **{champ.nom}** (Pareto `{champ.score_pareto_global}` · pont `{', '.join(champ.hybridation_interdisciplinaire)}`)\n"
            + "\n".join(f"  - {j}" for j in jalons)
        )

        return {
            "mode": "entonnoir_6_paliers",
            "synthese": synthese,
            "faits": [
                f"6 Paliers exécutés : {len(propositions)} explorées, {len(viables)} qualifiées, {rejetees} rejetées",
                f"Championne Pareto={champ.score_pareto_global} ({champ.nom})",
            ],
            "data": {
                "sujet": sujet,
                "total_explore": len(propositions),
                "total_viables": len(viables),
                "total_rejetees": rejetees,
                "championne": champ.nom,
                "score_pareto": champ.score_pareto_global,
                "briques_substrat_1m": [b.nom for b in briques_substrat],
            },
        }

    def _identifier_contraintes_tues(self, t_low: str) -> str:
        if any(k in t_low for k in ("energie", "batterie", "chaleur", "thermique", "puce", "calcul", "ia", "gpu")):
            return "coût énergétique complet réseau (Q_ingénierie vs Q_labo), dissipation thermique parasite, dépendance aux terres rares et usure matérielle."
        if any(k in t_low for k in ("route", "ville", "logement", "transport", "cote", "inondation", "territoire", "agriculture")):
            return "coût caché de maintenance récurrente, vulnérabilité aux aléas climatiques extrêmes et verrou réglementaire/foncier."
        if any(k in t_low for k in ("logiciel", "base", "reseau", "memoire", "latence", "code", "securite")):
            return "dette technique cachée, contention d'écriture centralisée, coût d'E/S mémoire et surface d'attaque."
        return "coûts cachés de maintenance sur cycle de vie, externalités matérielles et effets rebond du paradigme hérité."

    def _palier2_deconstruction(self, sujet: str, t_low: str) -> Tuple[str, str]:
        if any(k in t_low for k in ("chaleur", "chaud", "thermique", "surchauffe", "refroidir", "puce", "w/cm")):
            return (
                "Vouloir refroidir davantage un composant dont le principe de base dissipe son énergie en chaleur.",
                "Comment accomplir la transformation logique à haut débit en supprimant la cause première de la résistance thermique ?",
            )
        if any(k in t_low for k in ("route", "inondation", "cote", "berge", "erosion", "littoral", "gaspesie")):
            return (
                "Reconstruire sans cesse des digues pour défendre un tracé placé dans la trajectoire naturelle de l'eau.",
                "Comment garantir des liaisons territoriales durables en sortant du conflit frontal contre la dynamique côtière ?",
            )
        if any(k in t_low for k in ("verrou", "base", "latence", "serveur", "memoire", "ia", "token", "gpu")):
            return (
                "Empiler toujours plus de RAM/GPU sur un goulot centralisé au lieu de changer la géométrie d'accès.",
                f"Comment restructurer l'architecture derrière « {sujet} » pour passer à l'échelle en O(1) avec friction minimale ?",
            )
        if any(k in t_low for k in ("dechet", "plastique", "pollution", "recyclage", "eau")):
            return (
                "Déplacer la pollution par enfouissement ou incinération sans casser le mécanisme de dégradation à la source.",
                "Comment décomposer et régénérer sélectivement les flux matériels à basse énergie ?",
            )
        return (
            "Optimiser à la marge l'outil hérité d'hier (rustine) au lieu de réinterroger le besoin fondamental.",
            f"Comment réorganiser les flux de matière, d'énergie ou d'information de « {sujet} » pour éliminer la friction structurelle ?",
        )

    def _puiser_briques_substrat_1m(self, sujet: str, substrat_2d: Any) -> List[HypotheseComposant]:
        """Injecte jusqu'à 4 briques réelles issues du substrat 1M+ d'Alix (1 par axe OP/DEB/LAT/FRIC)."""
        if substrat_2d is None or not sujet:
            return []
        try:
            hits = substrat_2d.sonder_top_k(sujet, top_k=4, seuil=0.78)
        except Exception:
            return []
        champs = ("OP", "DEB", "LAT", "FRIC")
        scale_to_dom = {"PHYSIQUE": "physique", "MATERIEL": "mecanique", "CODE": "informatique", "HUMAIN": "biologie", "MACRO": "sociologie", "ALIX": "informatique"}
        out: List[HypotheseComposant] = []
        for idx, h in enumerate(hits[:4]):
            f = h["fiche"]
            dim = (f.vertical.dimensions[0] if f.vertical.dimensions else f.concept)[:120]
            trl = 8 if h.get("tier") == "OR" else 7
            out.append(HypotheseComposant(
                nom=f"{f.concept[:42]} (substrat 2D)",
                champ_id=champs[idx % 4],
                domaine=scale_to_dom.get(f.echelle, "physique"),
                principe_fondateur=dim,
                score_performance=91.0 if h.get("tier") == "OR" else 87.0,
                score_anti_friction=90.0 if h.get("tier") == "OR" else 85.0,
                trl_maturite=trl,
                fabricabilite_score=8.5,
                explication=f"Principe extrait du substrat vivant Alix ({h.get('cartouche', '2D')}).",
            ))
        return out
