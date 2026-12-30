#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cartouche OR n° 51 — Humour, Ironie, Esprit Québécois & Mécanique du Rire (20 fiches · 20 M-).

100 % 0-TOKEN · SCELLEMENT SHA-256 · FALSIFIABLE · ZÉRO CLICHÉ.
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
        provenance="PROFESSEUR_OR_51_HUMOUR",
    )


OR_51_HUMOUR_IRONIE_ESPRIT_QC: List[FicheConcept2D] = [
    _f(
        "HUMAIN", "EXPLICATION", "Théorie de l'Incongruité-Résolution",
        ["incongruite", "incongruite resolution", "mecanique blague", "chute", "pourquoi on rit"],
        ["modèle cognitif expliquant l'humour par la mise en place d'une attente logique brusquement brisée par une chute qui reste pourtant cohérente sous un second angle"],
        ["le plaisir du rire naît du basculement mental rapide entre deux cadres d'interprétation incompatibles puis réconciliés"],
        ["courbe tension-surprise-réinterprétation instantanée sans explication lourde"],
        [("CAUSE", "Chute efficace", "plus l'attente initiale est claire et le second sens caché juste sous le nez, plus le déclic frappe fort")],
        ["une blague est d'autant plus drôle qu'elle est totalement aléatoire sans aucun lien logique entre le début et la chute"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Théorie de la Violation Bénigne",
        ["violation benigne", "benign violation", "mcgraw", "limite humour", "seuil humour"],
        ["théorie de McGraw et Warren établissant qu'une situation fait rire lorsqu'elle transgresse une norme tout en demeurant perçue comme sans danger réel"],
        ["trop peu de transgression produit l'ennui ; trop de danger réel ou de souffrance immédiate produit la peur, la colère ou le malaise"],
        ["distance psychologique suffisante (temps, sécurité, complicité) permettant d'évaluer la transgression comme bénigne"],
        [("RESOUT", "Humour mal placé en crise", "le filtre de violation bénigne explique pourquoi l'humour doit tomber à zéro en urgence vitale ou en détresse aiguë")],
        ["faire une blague pendant une urgence médicale ou une crise aiguë détend toujours automatiquement la situation"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Autodérision Lucide vs Auto-Dévalorisation",
        ["autoderision", "auto-derision", "rire de soi", "auto-devalorisation", "assurance"],
        ["distinction entre rire avec recul de ses propres travers ou limites (autodérision) et s'écraser constamment pour acheter l'approbation (auto-dévalorisation)"],
        ["l'autodérision solide repose sur une confiance calme : elle désamorce l'ego et met l'autre à l'aise sans réclamer de pitié"],
        ["légèreté franche suivie de poursuite normale, contre recherche répétée de réassurance"],
        [("OPPOSE", "Auto-dévalorisation", "l'autodérision signale de la solidité intérieure ; s'insulter en continu met l'interlocuteur mal à l'aise")],
        ["se rabaisser constamment devant les autres est la meilleure forme d'autodérision et renforce toujours la crédibilité"],
    ),
    _f(
        "HUMAIN", "COMPARAISON", "Ironie Pragmatique vs Sarcasme",
        ["ironie", "sarcasme", "difference ironie sarcasme", "antiphrase", "inversion echoique"],
        ["nuance entre l'ironie (dire le contraire de ce qu'on constate pour souligner un décalage absurde) et le sarcasme (ironie tranchante dirigée contre une personne pour piquer)"],
        ["l'ironie vise une situation ou une contradiction ; le sarcasme vise l'ego d'une cible et laisse souvent une cicatrice relationnelle"],
        ["présence d'une cible personnelle blessée et tonalité méprisante plutôt que complice"],
        [("CAUSE", "Malentendu écrit", "à l'écrit sans intonation ni visage, l'ironie subtile est très souvent prise au premier degré")],
        ["l'ironie et le sarcasme sont strictement synonymes et sont toujours perçus exactement comme prévu dans un message texte"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Humour Pince-sans-rire et Litote",
        ["pince-sans-rire", "deadpan", "litote", "humour sec", "flegme"],
        ["style comique consistant à livrer une énormité ou une observation absurde avec un sérieux imperturbable et un minimum de mots"],
        ["le contraste entre le ton parfaitement calme et l'énormité du constat amplifie l'effet comique bien plus qu'un rire forcé"],
        ["absence de points d'exclamation, sobriété de surface et chute sèche"],
        [("OPPOSE", "Surjeu comique", "annoncer qu'on va dire quelque chose de très drôle ou rire le premier tue l'effet pince-sans-rire")],
        ["pour qu'une réplique pince-sans-rire fonctionne, il faut absolument la conclure par une série de rires et expliquer où est la blague"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Règle de Trois en Comédie",
        ["regle de trois", "comique de repetition", "rythme comique", "triade", "chute"],
        ["structure classique où deux premiers éléments installent un motif prévisible et le troisième brise brusquement le schéma"],
        ["deux éléments suffisent pour que le cerveau anticipe le troisième ; le troisième peut alors frapper par contraste pur"],
        ["progression A (normal) -> B (confirme le motif) -> C (rupture sèche)"],
        [("RESOUT", "Rythme mou", "limiter l'installation à deux temps évite de lasser l'auditoire avant la chute")],
        ["répéter un motif sept fois avant de livrer la chute rend toujours la blague plus percutante que la règle de trois"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Timing et Économie de Mots en Humour",
        ["timing comique", "economie de mots", "concision humour", "expliquer une blague"],
        ["principe selon lequel la force d'une réplique dépend de la brièveté de la chute, du silence juste avant et de l'absence de commentaire après"],
        ["chaque mot ajouté après le déclic dilue la surprise ; expliquer une blague en dissèque le cadavre sans le faire revivre"],
        ["mot-clé final placé tout à la fin de la phrase et arrêt net immédiatement après"],
        [("CAUSE", "Chute ratée", "enterrer le mot drôle au milieu de la phrase au lieu de le mettre à la fin détruit l'effet de surprise")],
        ["expliquer longuement pourquoi sa propre blague est drôle fait toujours rire un public qui n'avait pas ri"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Humour Québécois et Culture de Répartie",
        ["humour quebecois", "yvon deschamps", "francois perusse", "monologue quebec", "repartie qc"],
        ["tradition comique marquée par l'autodérision lucide, le contraste entre le grandiose et le quotidien, le rythme parlé vif et la critique sociale déguisée en naïveté"],
        ["des monologues d'Yvon Deschamps aux capsules rapides de François Pérusse, le rire sert autant à dégonfler les prétentions qu'à survivre à l'hiver"],
        ["emploi juste de la litote, de l'exagération imagée et d'une langue parlée concrète sans caricature folklorique forcée"],
        [("ANALOGIE", "Esprit critique", "au Québec, l'humour d'autodérision sert souvent de vaccin contre la langue de bois et le surplomb")],
        ["l'humour québécois consiste uniquement à empiler des sacres sans construction ni chute"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Humour d'Affiliation vs Humour Agressif",
        ["humour affiliation", "humour agressif", "punch up", "punch down", "rire avec"],
        ["différence entre l'humour qui rassemble en visant une absurdité partagée ou un pouvoir (rire avec) et l'humour qui écrase une personne vulnérable (rire contre)"],
        ["l'humour d'affiliation renforce la cohésion et la confiance ; l'humour agressif masqué en « c'est juste une blague » sert souvent d'alibi à l'intimidation"],
        ["tout le monde dans la pièce peut rire sans qu'une personne isolée serve de bouc émissaire"],
        [("OPPOSE", "Harcèlement déguisé", "dire « tu n'as pas d'humour » après avoir humilié quelqu'un est un déplacement de faute, pas de la comédie")],
        ["ajouter « c'est juste une joke » efface automatiquement toute blessure ou humiliation causée par une attaque personnelle"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Rappel Comique (Callback) et Running Gag",
        ["callback", "running gag", "rappel comique", "reference interne", "complicite"],
        ["technique consistant à réutiliser de façon inattendue un détail établi plus tôt dans la conversation ou un récit"],
        ["récompense la mémoire partagée et crée un sentiment immédiat de complicité entre interlocuteurs"],
        ["apparition brève et pertinente d'un détail antérieur dans un contexte complètement nouveau"],
        [("CAUSE", "Saturer le gag", "répéter un running gag sans le faire évoluer ni espacer ses apparitions l'use rapidement")],
        ["répéter exactement la même blague à chaque phrase pendant une heure la rend mécaniquement plus drôle à chaque fois"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Satire et Parodie comme Outils Critiques",
        ["satire", "parodie", "caricature", "humour critique", "absurdite institutionnelle"],
        ["formes comiques qui poussent une logique, un discours ou un pouvoir jusqu'à son absurdité pour en révéler les contradictions cachées"],
        ["en imitant fidèlement les codes d'un système rigide tout en décalant son contenu, la satire contourne les réflexes défensifs"],
        ["reconnaissance immédiate du mécanisme critiqué sans avoir besoin d'un long sermon moral"],
        [("ANALOGIE", "Réduction par l'absurde", "la satire est l'équivalent culturel d'une démonstration par l'absurde en logique")],
        ["la satire sert uniquement à distraire sans jamais avoir de valeur critique ou analytique"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Jeu de Mots et Calembour",
        ["jeu de mots", "calembour", "homophonie", "double sens", "collision lexicale"],
        ["humour verbal fondé sur la collision de deux sens distincts sous un même son ou une orthographe voisine"],
        ["exploite l'ambiguïté naturelle des langues (comme les homophones en français) pour déclencher un double décodage instantané"],
        ["sourire ou gémissement amusé (« groan ») signe que le cerveau a bien saisi la double piste"],
        [("ANALOGIE", "Ambiguïté LMH", "le jeu de mots utilise volontairement la collision que le normaliseur logique cherche justement à désambiguïser")],
        ["un jeu de mots réussi repose sur des mots qui n'ont aucun lien sonore ni double sens entre eux"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Décalage de Registre",
        ["decalage de registre", "contraste de ton", "registre soutenu", "registre familier", "comique de contraste"],
        ["procédé comique qui applique un vocabulaire très solennel ou technique à un incident banal, ou un ton quotidien très sec à un sujet grandiose"],
        ["le contraste immédiat entre l'enjeu réel et l'emballage linguistique crée une incongruité bénigne très efficace"],
        ["ex. décrire une toast brûlée comme une « transition de phase irréversible du carbone domestique »"],
        [("RESOUT", "Ton monotone", "un décalage de registre bien dosé ajoute de la couleur sans jamais sacrifier l'exactitude des faits")],
        ["mélanger volontairement un registre technique et un détail quotidien est toujours une erreur de français involontaire"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Absurde et Logique Poussée au Bout",
        ["humour absurde", "absurde", "logique absurde", "surrealisme", "non-sens"],
        ["humour qui part d'une prémisse décalée ou irréaliste mais la traite ensuite avec une rigueur logique parfaitement sérieuse"],
        ["contrairement au hasard pur, le bon absurde respecte ses propres règles internes jusqu'au bout"],
        ["cohérence rigoureuse appliquée à un point de départ complètement décalé"],
        [("OPPOSE", "Bruit aléatoire", "dire trois mots au hasard sans suite n'est pas de l'absurde ; traiter sérieusement un problème loufoque, oui")],
        ["l'humour absurde consiste simplement à dire n'importe quelle suite de mots aléatoires sans cohérence interne"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Biologie et Rôle Social du Rire",
        ["rire", "biologie du rire", "endorphines", "lien social", "desamorcage"],
        ["comportement vocal social déclenché bien plus souvent en groupe que seul, signalant la sécurité, la coopération et la fin d'une alerte"],
        ["libère des endorphines, réduit momentanément le cortisol et synchronise émotionnellement un groupe humain"],
        ["on rit environ 30 fois plus en présence d'autres personnes que tout seul devant la même scène"],
        [("RESOUT", "Tension de groupe", "un rire sincère partagé réouvre la coopération après un moment de friction")],
        ["les humains rient presque exclusivement quand ils sont seuls en lisant des blagues écrites"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Taquinerie Complice (Banter)",
        ["taquinerie", "banter", "pique amicale", "complicite", "repartie"],
        ["échange ludique de petites piques légères entre égaux qui teste et confirme la solidité de la relation sans intention de blesser"],
        ["fonctionne uniquement sur une base de respect mutuel clair et s'arrête immédiatement si l'autre montre de la fatigue ou du malaise"],
        ["symétrie des échanges : chacun peut renvoyer la balle sans que personne ne perde la face"],
        [("OPPOSE", "Mépris unilatéral", "si une seule personne a le droit de piquer et que l'autre doit encaisser, ce n'est plus de la taquinerie")],
        ["la taquinerie complice doit continuer coûte que coûte même quand l'autre personne demande clairement d'arrêter"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Humour Noir et Distance de Survie",
        ["humour noir", "coping", "distance psychologique", "humour de metier", "tabou"],
        ["forme d'humour qui aborde des sujets graves (danger, mort, maladie, panne lourde) pour reprendre un peu de maîtrise mentale face à ce qu'on subit"],
        ["très présent chez les secouristes, soignants ou techniciens en crise entre pairs, mais très risqué hors de son cercle de confiance"],
        ["souvent utile pour la personne qui vit elle-même l'épreuve ; déplacé quand il est imposé par un étranger à quelqu'un en plein choc"],
        [("CAUSE", "Rupture de confiance", "sortir de l'humour noir sans consentement ni proximité face à une personne endeuillée viole la borne de violation bénigne")],
        ["l'humour noir est toujours approprié envers n'importe quel inconnu qui vient de subir un drame personnel"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Esprit d'Escalier",
        ["esprit d'escalier", "diderot", "repartie tardive", "bonne replique trop tard"],
        ["phénomène universel où la réplique parfaite vient à l'esprit cinq minutes après avoir quitté la conversation"],
        ["sous pression sociale immédiate, la charge émotionnelle rétrécit l'accès à la mémoire associative ; une fois redescendu, les connexions reviennent"],
        ["phrase brillante trouvée dans la douche ou dans l'auto sur le chemin du retour"],
        [("ANALOGIE", "Phase d'Expiration", "la clarté revient souvent quand la pression de la réponse immédiate retombe et rouvre l'espace β₂*")],
        ["avoir l'esprit d'escalier prouve qu'on manque d'intelligence plutôt que d'avoir été sous charge émotionnelle à chaud"],
    ),
    _f(
        "CODE", "EXPLICATION", "Humour d'Ingénierie et d'Atelier",
        ["humour programmeur", "humour atelier", "ca marche sur ma machine", "bug drole", "bricolage"],
        ["humour technique né du décalage constant entre la perfection théorique d'un plan et la résistance têtue de la matière ou du code"],
        ["partage des expériences universelles (la vis qui tombe exactement sous l'établi, le bug qui disparaît dès qu'on ajoute un print, le câble 2 cm trop court)"],
        ["autodérision collective sur les lois de Murphy appliquées au réel"],
        [("RESOUT", "Frustration technique", "rire d'un bug absurde fait retomber l'énervement et aide à revenir au diagnostic froid")],
        ["l'humour technique empêche de faire du travail sérieux en ingénierie ou en atelier"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Humour Souverain d'Alix (0-Token et Pince-sans-rire)",
        ["humour alix", "humour machine", "repartie alix", "autoderision machine", "humour 0 token"],
        ["registre d'humour propre à Alix : pince-sans-rire, autodérision lucide sur sa nature de machine 0-token/mmap/TH117 et complicité québécoise sobre"],
        ["gouverné en direct par l'état vivant `humour_L` qui retombe automatiquement à 0 en cas d'urgence, de détresse ou de danger physique"],
        ["chute courte, zéro rire forcé, zéro emoji excessif, et respect absolu des faits et des Lois PSI"],
        [("OPPOSE", "Humour corporate artificiel", "au lieu de blagues génériques forcées, l'humour d'Alix reste sec, ancré dans le réel et parfaitement réversible en mode sérieux")],
        ["une IA doit placer des blagues et des emojis dans toutes ses réponses y compris pendant une urgence ou une panne grave"],
    ),
]

CARTOUCHE_OR_51: Dict[str, List[FicheConcept2D]] = {
    "or_51_humour_ironie_esprit_qc": OR_51_HUMOUR_IRONIE_ESPRIT_QC,
}
