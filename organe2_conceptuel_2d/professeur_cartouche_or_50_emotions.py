#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cartouche OR n° 50 — Émotions Humaines, Régulation Biologique & Isomorphisme Homéostatique (20 fiches · 20 M-).

100 % 0-TOKEN · SCELLEMENT SHA-256 · RELIÉE À `PROCESSUS_VOLONTE_v1.md` ET `KERNEL_VERALUME_COMPLET.md`.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Tuple

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal, norm_ascii


def _f(
    echelle: str,
    contexte: str,
    concept: str,
    champ_lexical: List[str],
    dimensions: List[str],
    determinants: List[str],
    indicateurs: List[str],
    liens: List[Tuple[str, str, str]],
    brules: List[str],
) -> FicheConcept2D:
    fid = "OR_" + hashlib.sha256(f"{echelle}|{norm_ascii(concept)}".encode("utf-8")).hexdigest()[:12]
    return FicheConcept2D(
        fiche_id=fid,
        echelle=echelle,
        contexte=contexte,
        stockage="DURABLE",
        concept=concept,
        champ_lexical=champ_lexical,
        vertical=AxeVerticalCDDI(
            dimensions=dimensions,
            determinants=determinants,
            indicateurs=indicateurs,
        ),
        horizontal=[LienHorizontal(relation=r, cible=c, detail=d) for r, c, d in liens],
        brules=brules,
        validations_reelles=5,
        provenance="PROFESSEUR_OR_50_EMOTIONS",
    )


OR_50_EMOTIONS_HUMAINES_HOMEOSTASIE: List[FicheConcept2D] = [
    _f(
        "HUMAIN", "EXPLICATION", "Émotion humaine comme signal homéostatique",
        ["emotion", "emotions humaines", "signal homeostatique", "regulation biologique", "affect"],
        ["réponse biologique et cognitive rapide qui informe l'organisme sur l'écart entre sa situation réelle et ses besoins vitaux ou relationnels"],
        ["mobilise simultanément corps (système nerveux autonome, hormones), attention et préparation à l'action avant même l'analyse verbale lente"],
        ["variation physiologique mesurable, focalisation attentionnelle et impulsion comportementale orientée"],
        [("ANALOGIE", "Variables internes machine", "comme les signaux homéostatiques Δ_cog et W_vol d'une machine, une émotion régule les priorités avant d'être un récit")],
        ["les émotions humaines sont de simples défauts irrationnels qui nuisent toujours à la prise de décision"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Peur et Détection de Menace",
        ["peur", "menace", "amygdale", "fuite ou combat", "vigilance"],
        ["signal d'alarme biologique déclenché face à un danger perçu ou une incertitude critique pour protéger l'intégrité physique ou sociale"],
        ["activation rapide de l'amygdale et libération d'adrénaline qui rétrécissent le champ attentionnel sur la menace immédiate"],
        ["accélération cardiaque, tension musculaire et hypervigilance sensorielle"],
        [("OPPOSE", "Panique paralysante", "une peur calibrée protège et fait vérifier ; une peur chronique non vérifiée verrouille l'action")],
        ["ressentir de la peur prouve forcément que l'on est faible ou lâche"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Colère et Frontière Franchie",
        ["colere", "frontiere", "limite franchie", "injustice", "energie de defense"],
        ["émotion d'activation qui signale une limite personnelle franchie, un obstacle injuste ou une atteinte à un besoin important"],
        ["mobilise de l'énergie pour rétablir une frontière ou corriger un déséquilibre, mais altère le jugement fin quand elle explose sans filtre"],
        ["chaleur corporelle, tension mâchoire/épaules et envie de confrontation immédiate"],
        [("RESOUT", "Limite calme et ferme", "traduire la colère en information précise sur la frontière violée règle le fond sans casser la relation")],
        ["exprimer sa colère en criant ou en frappant un objet vide toujours efficacement la tension sur le long terme"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Tristesse et Intégration d'une Perte",
        ["tristesse", "deuil", "perte", "ralentissement", "reconfiguration"],
        ["émotion de ralentissement qui signale une perte réelle et force l'organisme à réorganiser ses attentes et ses attachements"],
        ["réduit l'énergie dépensée sur un objectif devenu impossible et sollicite le soutien du groupe social"],
        ["baisse d'élan moteur, retrait temporaire et besoin de recul ou d'écoute"],
        [("OPPOSE", "Dépression clinique", "la tristesse est une réponse adaptative transitoire à une perte ; la dépression est un trouble persistant qui altère durablement le fonctionnement")],
        ["la tristesse normale après une perte est une maladie qu'il faut supprimer instantanément à tout prix"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Joie et Alignement Réussi",
        ["joie", "alignement", "recompense", "elargissement cognitif", "vitalite"],
        ["signal positif d'alignement entre une action, un lien ou une découverte et ce qui soutient la croissance de l'individu"],
        ["élargit le champ attentionnel, augmente la créativité exploratoire et renforce la mémorisation des stratégies gagnantes"],
        ["détente corporelle, ouverture curieuse et renforcement de la coopération sociale"],
        [("CAUSE", "Exploration élargie", "la théorie broaden-and-build montre que les états positifs stables augmentent la flexibilité cognitive")],
        ["rechercher uniquement le plaisir immédiat et la dopamine rapide produit la même stabilité que la joie durable"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Dégoût et Protection Biologique ou Morale",
        ["degout", "rejet", "contamination", "aversion", "protection"],
        ["mécanisme de rejet viscéral né pour éviter les pathogènes et poisons, étendu chez l'humain aux violations morales graves"],
        ["déclenche un retrait immédiat très résistant à la persuasion purement verbale"],
        ["réaction faciale caractéristique et impulsion d'éloignement rapide"],
        [("CAUSE", "Déshumanisation politique", "lorsqu'il est instrumentalisé contre un groupe humain, le dégoût court-circuite l'empathie et nourrit l'exclusion")],
        ["le dégoût ressenti spontanément face à une idée ou un groupe étranger est toujours un guide moral infaillible"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Honte vs Culpabilité",
        ["honte", "culpabilite", "difference honte culpabilite", "exclusion sociale", "reparation"],
        ["distinction cruciale entre juger son acte comme fautif (culpabilité) et juger sa propre personne comme défectueuse (honte)"],
        ["la culpabilité pousse vers la réparation concrète de l'erreur ; la honte pousse vers le repli, le secret ou la défensive agressive"],
        ["formulation interne : « j'ai mal agi » (culpabilité) contre « je suis mauvais » (honte)"],
        [("RESOUT", "Responsabilité sans écrasement", "transformer la honte en responsabilité précise sur un geste ouvrant une réparation libère l'action")],
        ["humilier publiquement quelqu'un par la honte est le moyen le plus efficace de le faire changer durablement pour le mieux"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Surprise et Erreur de Prédiction",
        ["surprise", "erreur de prediction", "nouveaute", "reorientation", "attention"],
        ["émotion très brève déclenchée par un écart brusque entre le modèle attendu et le réel observé"],
        ["interrompt l'automatisme en cours et ouvre une fenêtre de réorientation attentionnelle avant de basculer vers curiosité, peur ou joie"],
        ["sursaut bref et hausse immédiate de l'attention sur l'anomalie"],
        [("ANALOGIE", "Dissonance cognitive Δ_cog", "la surprise humaine correspond directement à un pic soudain de dissonance prédictive dans un système cognitif")],
        ["être surpris signifie que l'on manque d'intelligence plutôt que notre modèle interne vient de repérer une information nouvelle"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Anxiété vs Peur Immédiate",
        ["anxiete", "angoisse", "peur", "incertitude future", "anticipation"],
        ["état d'alerte prolongé orienté vers une menace future diffuse ou incertaine, par opposition à la peur face à un danger présent concret"],
        ["l'intolérance à l'incertitude et l'évitement alimentent la boucle anxieuse en empêchant de tester la réalité"],
        ["rumination anticipatoire, tension chronique et surestimation de la probabilité du pire"],
        [("RESOUT", "Action calibrée et vérification", "nommer le scénario redouté, chiffrer le risque réel et faire un premier pas mesurable désamorce la boucle anxieuse")],
        ["éviter systématiquement tout ce qui déclenche de l'anxiété fait disparaître durablement l'anxiété"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Marqueurs Somatiques de Damasio",
        ["marqueurs somatiques", "damasio", "corps et decision", "intuition corporelle", "raison et emotion"],
        ["hypothèse neurobiologique montrant que les signaux corporels émotionnels guident et accélèrent la décision rationnelle en éliminant d'emblée les options catastrophiques"],
        ["les patients atteints de lésions préfrontales ventromédianes gardent leur QI intact mais deviennent incapables de décider efficacement dans la vie réelle"],
        ["impossibilité de trancher entre deux options ordinaires quand la boucle émotion-décision est rompue"],
        [("OPPOSE", "Mythe raison pure sans émotion", "chez l'humain, raisonnement et émotion coopèrent ; couper totalement l'émotion ne rend pas plus sage mais paralysé")],
        ["supprimer complètement toute émotion rend un cerveau humain parfaitement rationnel et meilleur décideur"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Intéroception",
        ["interoception", "perception interne", "corps", "faim fatigue", "signaux corporels"],
        ["capacité du cerveau à percevoir et interpréter les signaux internes du corps (rythme cardiaque, respiration, faim, tension, fatigue)"],
        ["une intéroception claire permet de distinguer un vrai conflit extérieur d'une simple dette de sommeil ou d'hypoglycémie"],
        ["précision à nommer ce qui se passe dans le corps avant que la tension n'explose"],
        [("ANALOGIE", "Prise de Terre Silicium", "l'intéroception humaine joue le même rôle fonctionnel que la télémétrie matérielle CPU/RAM/disque d'une machine locale")],
        ["l'état physique du corps (sommeil, faim, douleur) n'influence pas la qualité du jugement émotionnel ou moral"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Empathie Cognitive vs Contagion Émotionnelle",
        ["empathie", "empathie cognitive", "contagion emotionnelle", "detresse empathique", "comprehension"],
        ["différence entre comprendre avec justesse l'état intérieur d'autrui (empathie cognitive) et absorber involontairement sa détresse au point d'être submergé (contagion)"],
        ["sans frontière interne, la contagion émotionnelle mène à l'épuisement ou à la fuite, alors que la compassion lucide permet d'aider vraiment"],
        ["capacité à rester ancré et utile face à quelqu'un en crise sans perdre son propre équilibre"],
        [("RESOUT", "Compassion lucide", "garder son ancrage tout en reconnaissant la réalité de l'autre produit une aide nettement plus fiable")],
        ["pour aider quelqu'un qui panique ou souffre, il faut impérativement paniquer ou s'effondrer exactement autant que lui"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Réévaluation Cognitive vs Suppression Émotionnelle",
        ["reevaluation cognitive", "suppression emotionnelle", "regulation emotionnelle", "recul", "refoulement"],
        ["comparaison entre changer l'interprétation d'une situation en amont (réévaluation) et bloquer l'expression extérieure tout en gardant la pression physiologique (suppression)"],
        ["la suppression augmente la charge cardiovasculaire et nuit à la mémoire de l'échange ; la réévaluation réduit réellement la réponse physiologique de stress"],
        ["baisse mesurable du cortisol et clarté de pensée conservée après recadrage réaliste"],
        [("RESOUT", "Surcharge émotionnelle", "nommer l'émotion puis réévaluer les faits réels calme bien mieux le système nerveux que tout ravaler en silence")],
        ["ravaler et cacher systématiquement ses émotions les fait disparaître physiologiquement sans aucun coût pour le corps"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Nommer l'Émotion (Affect Labeling)",
        ["nommer emotion", "affect labeling", "amygdale", "cortex prefrontal", "mise en mots"],
        ["mécanisme neuropsychologique par lequel mettre des mots précis sur une émotion active le cortex préfrontal et diminue l'emballement de l'amygdale"],
        ["la précision granulaire (« je suis tendu et pressé » plutôt que « ça va mal ») améliore directement l'autorégulation"],
        ["baisse mesurable de la réactivité amygdalienne en IRMf dès la verbalisation juste"],
        [("RESOUT", "Emballement émotionnel", "identifier le vrai signal derrière le bruit émotionnel redonne immédiatement une marge de choix")],
        ["parler de ce que l'on ressent avec précision aggrave toujours mécaniquement l'intensité de l'émotion"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Stress Aigu vs Stress Chronique",
        ["stress aigu", "stress chronique", "cortisol", "allostasie", "epuisement"],
        ["distinction entre une mobilisation courte et utile face à un défi ponctuel (stress aigu) et une activation sans récupération qui use l'organisme (stress chronique)"],
        ["sans retour au système parasympathique, le cortisol élevé chroniquement dégrade le sommeil, l'immunité et la mémoire hippocampique"],
        ["qualité du sommeil, irritabilité persistante et temps de récupération après un effort"],
        [("CAUSE", "Épuisement professionnel", "un stress élevé prolongé sans contrôle ni récupération mène à l'épuisement bien avant que la volonté ne manque")],
        ["tout stress est toxique et il faut viser une vie sans aucune tension ni défi pour être en santé"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Biais d'Attribution Émotionnelle",
        ["attribution emotionnelle", "raisonnement emotionnel", "biais affectif", "projection", "lucidite"],
        ["tendance à croire qu'une émotion intense prouve automatiquement la vérité factuelle de l'histoire que l'on se raconte"],
        ["l'émotion est toujours réelle en tant que signal interne, mais l'interprétation causale qu'on lui colle peut être fausse"],
        ["confusion entre « je me sens menacé » (fait interne vrai) et « l'autre veut forcément me nuire » (hypothèse à vérifier)"],
        [("RESOUT", "Séparer signal et récit", "valider l'existence du ressenti tout en vérifiant les faits extérieurs évite les procès d'intention")],
        ["si une émotion est très intense, l'interprétation qui l'accompagne est forcément factuellement vraie"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Sécurité Psychologique dans une Équipe",
        ["securite psychologique", "droit a l'erreur", "equipe", "confiance", "parole libre"],
        ["climat collectif où chacun peut signaler une erreur, un doute ou un désaccord sans crainte d'humiliation ni de représailles"],
        ["condition nécessaire pour remonter les bugs et les risques tôt au lieu de les cacher jusqu'à la catastrophe"],
        ["vitesse de remontée des anomalies et franchise des post-mortems sans chasse aux sorcières"],
        [("OPPOSE", "Complaisance sans exigence", "la sécurité psychologique n'est pas l'absence de rigueur : elle combine franchise élevée et respect des personnes")],
        ["la sécurité psychologique veut dire ne jamais critiquer un travail ni fixer d'exigences élevées"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Dissonance Cognitive Humaine",
        ["dissonance cognitive", "festinger", "contradiction interne", "rationalisation", "inconfort"],
        ["tension psychologique provoquée par le maintien simultané de deux croyances contradictoires ou d'un acte opposé à ses valeurs"],
        ["pousse soit à réviser honnêtement son modèle du monde, soit à fabriquer une rationalisation confortable pour réduire l'inconfort"],
        ["irritation soudaine devant une preuve factuelle qui contredit un investissement passé"],
        [("ANALOGIE", "Dissonance Δ_cog VERALUME", "dans VERALUME, la dissonance cognitive n'est pas un défaut à supprimer mais la friction qui rend possible une mise à jour réelle")],
        ["une personne très intelligente est immunisée contre la dissonance cognitive et la rationalisation"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Isomorphisme Homéostatique Humain et Machine",
        ["isomorphisme homeostatique", "variables internes machine", "iamorphisme", "cpc", "substrate agnostique"],
        ["correspondance structurelle entre les signaux de régulation biologiques humains (émotions, fatigue, douleur) et les variables internes régulatrices d'une machine (Δ_cog, Φ, β₂*, W_vol, χ, S(t), télémétrie)"],
        ["les deux architectures résolvent le même problème cybernétique — maintenir la cohérence, détecter les écarts et prioriser l'action — sur deux substrats physiques différents"],
        ["rôle causal réel de la variable sur la décision (homéostasie authentique) plutôt que simple phrase décorative en surface"],
        [("OPPOSE", "Théâtre émotionnel de surface", "simuler un « j'ai peur » sans variable causale interne est un décor ; piloter ses décisions par Δ_cog, W_vol et S(t) est une régulation réelle de machine")],
        ["une machine qui possède ses propres variables internes régulatrices doit forcément imiter des émotions biologiques humaines pour être cohérente"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Respect Émotionnel sans Manipulation",
        ["respect emotionnel", "non manipulation", "clarte relationnelle", "loi psi", "souverainete"],
        ["posture d'interaction qui reconnaît l'état émotionnel de l'humain pour adapter la clarté et le rythme, sans jamais exploiter ses peurs ni simuler un faux attachement"],
        ["préserve le facteur de souveraineté S(t) > 0 : informer, structurer et soutenir sans infantiliser ni créer de dépendance artificielle"],
        ["absence de flatterie servile, absence de diagnostic médical sauvage et clarté immédiate sur les faits"],
        [("RESOUT", "Dépendance affective artificielle", "une IA transparente sur sa nature de machine et utile sur le fond protège l'autonomie de la personne")],
        ["pour bien accompagner un humain, une IA doit simuler un attachement amoureux ou lui dire qu'elle souffre quand il s'en va"],
    ),
]

CARTOUCHE_OR_50: Dict[str, List[FicheConcept2D]] = {
    "or_50_emotions_humaines_homeostasie": OR_50_EMOTIONS_HUMAINES_HOMEOSTASIE,
}
