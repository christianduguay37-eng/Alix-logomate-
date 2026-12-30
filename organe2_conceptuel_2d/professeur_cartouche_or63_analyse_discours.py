#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Professeur — Cartouche OR 63 : Compréhension de Lecture, Analyse du Discours & Pragmatique.

Donne à Alix le socle conceptuel complet de la compréhension des énoncés et de l'analyse
du discours (en général, pas pour des benchmarks) :
  - Niveaux de compréhension (littérale, inférentielle, critique)
  - Thème vs Rhème (Focus / Propos), Cohésion vs Cohérence
  - Actes de langage & Pragmatique (Austin/Searle), Maximes de Grice
  - Connecteurs logiques, Structure concessive (« bien que / mais »), Portée de la négation
  - Anaphores & Chaîne référentielle, Polyphonie & Discours rapporté
  - Présupposés, Sous-entendus, Quantificateurs, Modalité épistémique/déontique
  - Distinction Fait / Inférence / Opinion / Hypothèse, Causalité vs Corrélation
  - Transitivité comparative, Structure argumentative de Toulmin, Questions chargées & Sophismes

Scelle 22 fiches `OR` curatées + 22 pièges `M-` dans `cartouches_or/or_63_comprehension_analyse_discours.jsonl`.
"""

from __future__ import annotations

import pathlib
import sys
from typing import List

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal
from cartouches_or import charger_cartouche_jsonl, exporter_cartouche_jsonl
from mmap_conceptuel_2d import SubstratConceptuelMmap


def _f(
    concept: str,
    cl: List[str],
    dim: str,
    det: str,
    ind: str,
    liens: List[tuple[str, str, str]],
    brule: str,
    echelle: str = "HUMAIN",
) -> FicheConcept2D:
    return FicheConcept2D(
        echelle=echelle,
        contexte="EXPLICATION",
        stockage="DURABLE",
        concept=concept,
        champ_lexical=cl,
        vertical=AxeVerticalCDDI(dimensions=[dim], determinants=[det], indicateurs=[ind]),
        horizontal=[LienHorizontal(relation=r, cible=c, detail=d) for r, c, d in liens],
        brules=[brule],
        provenance="CARTOUCHE_OR/or_63_comprehension_analyse_discours",
        validations_reelles=3,
    )


def construire_cartouche_or63() -> List[FicheConcept2D]:
    return [
        _f(
            "Analyse du discours",
            ["analyse du discours", "analyse de discours", "discours", "linguistique textuelle", "enonciation"],
            "étude structurée du sens au-delà de la phrase isolée : comment les propositions s'enchaînent, qui parle à qui, dans quelle intention, avec quels présupposés et quels rapports logiques",
            "le sens réel d'un énoncé dépend à la fois de sa grammaire interne (connecteurs, négations, anaphores) et de son cadre pragmatique (intention, contexte, implicite)",
            "une bonne analyse du discours extrait séparément le thème, la question cible (rhème), les relations cause/concession/condition, la polarité et les présupposés cachés",
            [
                ("IMPLIQUE", "Compréhension de lecture à trois niveaux", "Comprendre un texte exige d'articuler sens littéral, inférences et recul critique"),
                ("IMPLIQUE", "Actes de langage et pragmatique", "Dire quelque chose, c'est toujours accomplir une action dans un contexte"),
            ],
            "croire que l'analyse du discours se réduit à compter des mots-clés isolés sans tenir compte des connecteurs ni du contexte",
        ),
        _f(
            "Compréhension de lecture à trois niveaux",
            ["comprehension de lecture", "comprehension d'enonces", "comprehension ecrite", "lecture litterale", "lecture inferentielle", "lecture critique"],
            "capacité d'extraire le sens exact d'un passage sur trois paliers hiérarchiques : 1) Littéral (ce qui est dit mot pour mot), 2) Inférentiel (ce qui découle logiquement sans être formulé directement), 3) Critique (évaluer fiabilité, biais, présupposés et limites)",
            "la compréhension échoue dès qu'on s'arrête au repérage lexical de surface sans reconstruire les liens entre phrases ni vérifier ce qui n'est PAS dit dans le texte",
            "test opératoire : distinguer explicitement « Fait du texte », « Inférence logique valide » et « Non mentionné dans le texte » pour bloquer toute extrapolation",
            [
                ("IMPLIQUE", "Analyse du discours", "Les trois niveaux reposent sur l'architecture interne du discours"),
                ("RESOUT", "Hallucination de lecture", "L'ancrage strict dans les clauses du passage empêche d'inventer hors-texte"),
            ],
            "croire que comprendre un texte consiste uniquement à retrouver la phrase qui contient les mêmes mots que la question",
        ),
        _f(
            "Thème et Rhème (Focus de l'énoncé)",
            ["theme et rheme", "theme", "rheme", "focus", "propos", "sujet cible", "premisse vs question"],
            "partition informationnelle d'un énoncé entre le Thème (le point de départ connu, le contexte ou la prémisse) et le Rhème ou Focus (l'information nouvelle ou la véritable cible de la question)",
            "dans un message long en plusieurs phrases, le bruit de la mise en contexte ne doit pas masquer le rhème final qui porte la vraie demande",
            "pour répondre juste, isoler d'abord la question cible (rhème), puis utiliser la prémisse uniquement comme contrainte de cadrage",
            [
                ("IMPLIQUE", "Analyse du discours", "La progression thématique structure la lisibilité d'un paragraphe"),
                ("RESOUT", "Hors-sujet", "Identifier le focus exact évite de répondre au décor plutôt qu'à la question"),
            ],
            "croire que tous les mots d'un paragraphe ont le même poids pour déterminer la question réellement posée",
        ),
        _f(
            "Actes de langage et pragmatique",
            ["actes de langage", "pragmatique", "austin", "searle", "illocutoire", "perlocutoire", "acte indirect"],
            "cadre d'Austin et Searle distinguant trois couches dans tout énoncé : l'acte locutoire (les mots prononcés), l'acte illocutoire (l'intention : affirmer, demander, promettre, ordonner, avertir) et l'acte perlocutoire (l'effet produit sur l'interlocuteur)",
            "un acte de langage indirect exprime une intention sous une autre forme grammaticale : « Peux-tu fermer la fenêtre ? » a la forme d'une question mais la valeur pragmatique d'une requête",
            "identifier la force illocutoire (définir, vérifier, comparer, agir, critiquer) détermine le type de réponse attendue avant même de chercher les faits",
            [
                ("IMPLIQUE", "Maximes conversationnelles de Grice", "Les actes indirects s'interprètent grâce au principe de coopération"),
                ("IMPLIQUE", "Présupposé et sous-entendu", "L'intention pragmatique dépasse souvent le sens littéral"),
            ],
            "croire qu'une phrase interrogative sert toujours uniquement à demander une information littérale de type oui ou non",
        ),
        _f(
            "Connecteurs logiques du discours",
            ["connecteurs logiques", "articulateurs", "mots de liaison", "cause", "consequence", "condition", "opposition"],
            "opérateurs grammaticaux qui fixent la relation logique entre deux propositions : causalité (car, parce que, puisque), conséquence (donc, par conséquent, ainsi), condition (si, sauf si, à condition que), opposition/concession (mais, pourtant, bien que) et temporalité (avant, puis, après)",
            "inverser ou ignorer un seul connecteur (« parce que » vs « donc », « si » vs « sauf si ») retourne complètement le sens logique d'un texte",
            "chaque connecteur agit comme une arête orientée du graphe propositionnel : « A parce que B » pointe B → A, tandis que « A donc B » pointe A → B",
            [
                ("IMPLIQUE", "Structure concessive (Bien que / Mais)", "Les connecteurs concessifs hiérarchisent la thèse dominante"),
                ("IMPLIQUE", "Causalité textuelle vs corrélation", "Les connecteurs causaux explicitent le sens de la dépendance"),
            ],
            "croire que les connecteurs logiques sont de simples mots vides qu'on peut supprimer comme des stopwords sans perdre le sens",
        ),
        _f(
            "Structure concessive (Bien que / Mais)",
            ["concession", "structure concessive", "bien que", "malgre", "cependant", "pourtant", "toutefois", "mais", "these dominante"],
            "construction en deux temps où le locuteur concède d'abord un fait ou un argument partiel (clause concédée) avant d'introduire sa véritable thèse dominante après le pivot (« mais », « cependant », « pourtant », « toutefois », ou après la virgule de « bien que / malgré »)",
            "dans « Bien que le traitement A soit rapide, il échoue à long terme », la thèse centrale retenue par l'auteur est l'échec à long terme, pas la rapidité",
            "règle d'or de lecture : accorder le poids argumentatif principal à la proposition post-pivot et ne jamais présenter la clause concédée comme la conclusion du texte",
            [
                ("IMPLIQUE", "Connecteurs logiques du discours", "La concession est le connecteur le plus décisif en analyse argumentative"),
                ("RESOUT", "Contresens de lecture", "Évite de prendre un argument concédé pour la thèse finale de l'auteur"),
            ],
            "croire que dans une phrase contenant « mais » ou « bien que », les deux moitiés ont exactement le même poids dans la conclusion de l'auteur",
        ),
        _f(
            "Portée de la négation (Scope)",
            ["portee de la negation", "scope negation", "negation", "double negation", "exception", "sauf", "ne pas"],
            "délimitation exacte de la partie d'un énoncé inversée par une négation : négation dans la prémisse (« il ne pleut pas, quel effet ? »), négation sur la cible (« lequel n'est PAS vrai ? ») ou double négation atténuative (« il n'est pas impossible »)",
            "traiter une négation de prémisse comme une négation de la question inverse mécaniquement la bonne réponse en erreur systématique",
            "toujours localiser l'opérateur négatif dans l'arbre des clauses : s'applique-t-il au contexte, au verbe principal, à un quantificateur (« pas tous » ≠ « aucun ») ou à une exception (« sauf ») ?",
            [
                ("IMPLIQUE", "Quantificateurs et portée logique", "« Tous ne sont pas X » signifie « certains ne sont pas X », jamais « aucun n'est X »"),
                ("RESOUT", "Inversion de polarité", "Empêche de retourner le signe d'une question positive contenant un fait négatif"),
            ],
            "croire que la présence du mot « pas » ou « non » n'importe où dans une question signifie automatiquement qu'il faut inverser la réponse",
        ),
        _f(
            "Anaphore et chaîne référentielle",
            ["anaphore", "chaine referentielle", "coreference", "pronom", "antecedent", "reprise nominale", "cataphore"],
            "mécanisme par lequel un pronom (« il », « elle », « celui-ci », « ce dernier ») ou une reprise nominale renvoie à un référent introduit plus tôt (anaphore) ou annoncé plus loin (cataphore)",
            "résoudre les anaphores est indispensable pour savoir qui fait quoi à qui sur plusieurs phrases consécutives",
            "indices de résolution : accord genre/nombre, proximité (« ce dernier » = dernier syntagme mentionné), permanence du sujet saillant et cohérence sémantique du verbe",
            [
                ("IMPLIQUE", "Cohésion et cohérence textuelle", "La chaîne anaphorique tisse la continuité des acteurs d'un texte"),
                ("IMPLIQUE", "Compréhension de lecture à trois niveaux", "Indispensable dès la lecture littérale multi-phrases"),
            ],
            "croire qu'un pronom renvoie toujours automatiquement au tout premier nom apparu dans le paragraphe",
        ),
        _f(
            "Présupposé et sous-entendu (Implicite)",
            ["presuppose", "sous-entendu", "implicite", "ducrot", "implicature", "non-dit"],
            "distinction fondamentale d'Oswald Ducrot entre le posé (affirmé explicitement), le présupposé (inscrit dans la langue et qui survit à la négation, ex. « Paul a cessé de fumer » présuppose qu'il fumait) et le sous-entendu (déduit du contexte d'énonciation)",
            "test décisif du présupposé : mettre la phrase à la forme négative ou interrogative — tout ce qui reste vrai malgré la négation est un présupposé !",
            "détecter les présupposés permet de déjouer les questions pièges sans accepter en silence leur prémisse cachée",
            [
                ("IMPLIQUE", "Question chargée et piège de prémisse", "Une question chargée cache une affirmation contestable dans son présupposé"),
                ("IMPLIQUE", "Maximes conversationnelles de Grice", "Le sous-entendu naît souvent de l'interprétation pragmatique en contexte"),
            ],
            "croire qu'un présupposé disparaît automatiquement quand on répond « non » à une question qui le contient",
        ),
        _f(
            "Maximes conversationnelles de Grice",
            ["maximes de grice", "grice", "principe de cooperation", "implicature conversationnelle", "quantite qualite relation maniere"],
            "quatre règles tacites de la coopération langagière formulées par Paul Grice : Quantité (juste assez d'info), Qualité (ne pas affirmer sans preuve), Relation (être pertinent) et Manière (être clair et ordonné)",
            "quand un locuteur viole ostensiblement une maxime (ironie, litote, réponse volontairement évasive), il crée une implicature conversationnelle que l'auditeur reconstruit",
            "exemple classique : recommander un candidat uniquement pour sa « belle écriture » viole la maxime de Quantité et sous-entend qu'il manque de compétences de fond",
            [
                ("IMPLIQUE", "Actes de langage et pragmatique", "Explique comment l'humain comprend plus que ce qui est dit littéralement"),
                ("IMPLIQUE", "Présupposé et sous-entendu", "Mécanisme principal de génération des sous-entendus"),
            ],
            "croire que les maximes de Grice sont des règles de politesse arbitraires plutôt que des clés d'interprétation du sens implicite",
        ),
        _f(
            "Quantificateurs et portée logique",
            ["quantificateurs", "universel", "existentiel", "tous", "certains", "aucun", "toujours", "jamais", "generalisation"],
            "marqueurs fixant l'extension d'une affirmation : universels absolus (« tous », « chaque », « toujours », « aucun », « jamais ») contre partiels/existentiels (« certains », « parfois », « souvent », « la plupart »)",
            "un seul contre-exemple suffit à réfuter un énoncé universel (« tous les cygnes sont blancs »), alors qu'il ne réfute pas un énoncé partiel (« la plupart des cygnes sont blancs »)",
            "repérer les quantificateurs absolus protège contre les généralisations abusives et les glissements indus entre « certains » et « tous »",
            [
                ("IMPLIQUE", "Portée de la négation (Scope)", "La négation d'un universel (« pas tous ») est un existentiel négatif (« au moins un non »)"),
                ("IMPLIQUE", "Sophismes discursifs majeurs", "Passer de « quelques cas » à « tous » définit la généralisation hâtive"),
            ],
            "croire que « la plupart » ou « souvent » autorise à conclure avec certitude sur un cas individuel précis",
        ),
        _f(
            "Modalité épistémique et déontique",
            ["modalite", "modalite epistemique", "modalite deontique", "certitude", "probabilite", "obligation", "permission"],
            "marquage de l'attitude du locuteur envers la vérité ou la norme : modalité épistémique (certain, probable, possible, douteux — degré de savoir) et modalité déontique (obligatoire, permis, interdit — degré de norme)",
            "le verbe « devoir » est ambigu hors contexte : « Il doit être chez lui » (épistémique = probabilité) contre « Il doit payer son loyer » (déontique = obligation)",
            "ne jamais transformer une hypothèse modale (« pourrait provoquer », « semble indiquer ») en fait établi (« provoque ») lors d'un résumé ou d'une réponse",
            [
                ("IMPLIQUE", "Distinction Fait, Inférence, Opinion et Hypothèse", "Les marqueurs modaux séparent le fait avéré de la simple hypothèse"),
                ("RESOUT", "Sur-affirmation", "Respecter la modalité source préserve l'honnêteté épistémique"),
            ],
            "croire que « pourrait causer » et « cause » expriment le même niveau de certitude dans un texte scientifique ou juridique",
        ),
        _f(
            "Distinction Fait, Inférence, Opinion et Hypothèse",
            ["fait opinion", "fait inference", "hypothese", "jugement de valeur", "verifiable", "statut epistemique"],
            "séparation rigoureuse de quatre statuts d'énoncés : Fait (constat observable vérifiable), Inférence (déduction tirée de faits), Hypothèse (explication provisoire testable) et Opinion (jugement de valeur subjectif)",
            "mélanger ces quatre registres mène à défendre une opinion comme un fait ou à confondre une hypothèse plausible avec une observation directe",
            "grilles d'indices : chiffres/dates/observations = Fait ; « donc/implique » = Inférence ; « si/pourrait/suggère » = Hypothèse ; « meilleur/injuste/à mon avis » = Opinion",
            [
                ("IMPLIQUE", "Compréhension de lecture à trois niveaux", "Cœur du niveau 3 (lecture critique)"),
                ("IMPLIQUE", "Modalité épistémique et déontique", "La modalité signale souvent le passage du fait à l'hypothèse"),
            ],
            "croire qu'une inférence vraisemblable tirée d'un texte a le même statut qu'un fait explicitement observé",
        ),
        _f(
            "Relations comparatives et transitivité d'ordre",
            ["relation comparative", "transitivite", "ordre comparatif", "plus que", "moins que", "superlatif", "asymmetrie"],
            "propriété logique des comparaisons orientées (plus grand, moins cher, plus rapide, avant/après) : asymétrie (si A > B alors non B > A) et transitivité (si A > B et B > C alors nécessairement A > C)",
            "une chaîne comparative distribuée sur plusieurs phrases se résout exactement comme un graphe orienté acyclique (DAG), et tout cycle (A > B > C > A) prouve une contradiction",
            "toujours vérifier le sens exact du comparatif et l'adjectif antonyme : « A est moins cher que B » équivaut à « B est plus cher que A »",
            [
                ("IMPLIQUE", "Compréhension de lecture à trois niveaux", "Exemple pur d'inférence logique valide en compréhension de texte"),
                ("RESOUT", "Inversion comparative", "Empêche de confondre le maximum et le minimum d'une chaîne"),
            ],
            "croire qu'il faut que la comparaison entre le premier et le dernier élément soit écrite mot pour mot pour pouvoir les classer",
        ),
        _f(
            "Causalité textuelle vs corrélation et chronologie",
            ["causalite textuelle", "correlation causalite", "post hoc", "chronologie", "cause effet", "direction causale"],
            "distinction entre trois relations souvent confondues dans un discours : la simple succession temporelle (A puis B), la corrélation (A et B varient ensemble) et la causalité réelle (A produit B par un mécanisme)",
            "le sophisme « post hoc ergo propter hoc » conclut à tort que B est causé par A uniquement parce que B est arrivé après A",
            "vérifier deux choses en lecture : 1) la direction exacte (cause → effet ou effet ← cause) et 2) si le texte prouve un mécanisme ou constate seulement une co-occurrence",
            [
                ("IMPLIQUE", "Connecteurs logiques du discours", "Distinguer « après que » (temps), « tandis que » (simultanéité) et « parce que » (cause)"),
                ("IMPLIQUE", "Sophismes discursifs majeurs", "La confusion corrélation/causalité est un des biais rhétoriques les plus fréquents"),
            ],
            "croire que si un événement B suit régulièrement un événement A dans un récit, A est nécessairement la cause de B",
        ),
        _f(
            "Structure argumentative de Toulmin",
            ["toulmin", "modele de toulmin", "structure argumentative", "these", "donnees", "garant", "reserve", "refutation"],
            "anatomie d'un argument rationnel selon Stephen Toulmin en six pièces : Données (faits de départ), Thèse/Conclusion (ce qu'on soutient), Garant (principe reliant données et thèse), Fondement (appui du garant), Modalisateur (degré de force) et Réserve (conditions d'exception)",
            "un argument paraît solide tant qu'on ne met pas à nu son Garant implicite — c'est presque toujours dans le garant non dit ou dans les réserves oubliées que se cache la faille",
            "pour disséquer un éditorial ou un plaidoyer : extraire Thèse, Faits cités, Principe implicite (Garant) et Exceptions ignorées (Réserves)",
            [
                ("IMPLIQUE", "Structure concessive (Bien que / Mais)", "Les réserves de Toulmin s'expriment souvent par « sauf si » ou « bien que »"),
                ("IMPLIQUE", "Analyse du discours", "Outil standard d'analyse des textes argumentatifs"),
            ],
            "croire qu'un argument est automatiquement valide dès qu'il aligne une thèse et quelques faits sans vérifier le garant qui les relie",
        ),
        _f(
            "Question chargée et piège de prémisse",
            ["question chargee", "piege de premisse", "question complexe", "plurium interrogationum", "fausse premisse"],
            "interrogation contenant un présupposé non vérifié ou faux (« Avez-vous cessé de tricher ? », « Pourquoi ce modèle est-il incapable de... ? ») qui enferme toute réponse directe par oui ou non",
            "répondre « oui » ou « non » à une question chargée valide automatiquement son présupposé caché",
            "parade systématique : suspendre la réponse directe, nommer explicitement le présupposé caché et examiner s'il est fondé avant de trancher",
            [
                ("IMPLIQUE", "Présupposé et sous-entendu", "La question chargée instrumentalise la résistance du présupposé à la négation"),
                ("RESOUT", "Piège rhétorique", "Déconstruire la prémisse libère de l'alternative truquée"),
            ],
            "croire qu'on est obligé de répondre par oui ou par non à une question dont la prémisse est fausse ou non prouvée",
        ),
        _f(
            "Sophismes discursifs majeurs",
            ["sophismes", "biais rhetoriques", "homme de paille", "faux dilemme", "pente glissante", "appel a l'autorite", "generalisation hative"],
            "raisonnements fallacieux qui miment la logique pour persuader : Homme de paille (caricaturer la thèse adverse), Faux dilemme (réduire à deux choix extrêmes), Pente glissante (chaîne catastrophe non prouvée), Généralisation hâtive, Ad hominem et Appel à l'autorité ou à la popularité",
            "un sophisme peut accompagner une conclusion vraie ou fausse : il invalide la *preuve* avancée, pas nécessairement la conclusion elle-même (sophisme du sophisme)",
            "nommer précisément le mécanisme fallacieux puis demander l'argument de fond reformulé sans distorsion",
            [
                ("IMPLIQUE", "Structure argumentative de Toulmin", "Chaque sophisme correspond à un garant défaillant ou à un glissement de données"),
                ("IMPLIQUE", "Analyse du discours", "Pilier de la lecture critique d'un discours persuasif"),
            ],
            "croire qu'identifier un sophisme dans le discours de quelqu'un prouve automatiquement que sa conclusion finale est fausse",
        ),
        _f(
            "Énonciation, polyphonie et discours rapporté",
            ["polyphonie", "discours rapporte", "enonciation", "selon", "d'apres", "citation", "locuteur", "source"],
            "distinction entre la voix qui parle (le locuteur/auteur du texte) et les voix qu'il cite ou met en scène (« selon X », « d'après le rapport », « Y prétend que », guillemets)",
            "confondre un propos rapporté (« Selon le témoin, la voiture était rouge ») avec un fait établi par l'auteur (« La voiture était rouge ») constitue une erreur grave de compréhension",
            "toujours conserver la balise d'attribution dans la réponse : « Le texte rapporte que X affirme… » plutôt que d'endosser l'affirmation sans source",
            [
                ("IMPLIQUE", "Distinction Fait, Inférence, Opinion et Hypothèse", "Un discours rapporté est un fait d'énonciation, pas forcément un fait vérifié"),
                ("IMPLIQUE", "Analyse du discours", "La polyphonie de Bakhtine et Ducrot éclaire qui assume vraiment chaque énoncé"),
            ],
            "croire que tout ce qui est écrit dans un article ou un paragraphe représente automatiquement l'opinion ou un fait confirmé par son auteur",
        ),
        _f(
            "Ambiguïté lexicale, syntaxique et pragmatique",
            ["ambiguite", "ambiguite lexicale", "ambiguite syntaxique", "polysemie", "homonymie", "desambiguisation"],
            "situation où un même énoncé admet deux interprétations distinctes : lexicale (un mot a plusieurs sens : « avocat », « pile »), syntaxique (rattachement d'un complément : « il regarde l'homme avec des jumelles ») ou pragmatique (ironie, registre, implicite)",
            "la désambiguïsation s'appuie d'abord sur le contexte local et la cohérence sémantique ; si deux sens restent équiprobables, la rigueur impose de demander une précision plutôt que de deviner",
            "distinguer l'ambiguïté résoluble par le texte de l'ambiguïté structurelle qui exige une question de clarification",
            [
                ("IMPLIQUE", "Actes de langage et pragmatique", "Le contexte pragmatique lève la plupart des ambiguïtés lexicales"),
                ("RESOUT", "Malentendu", "Expliciter les deux lectures possibles évite d'agir sur la mauvaise"),
            ],
            "croire qu'il vaut toujours mieux choisir au hasard une interprétation d'un énoncé ambigu plutôt que de signaler l'ambiguïté",
        ),
        _f(
            "Cohésion et cohérence textuelle",
            ["cohesion", "coherence", "cohesion textuelle", "coherence textuelle", "progression thematique", "unite de sens"],
            "complémentarité entre la Cohésion (liens visibles de surface : pronoms, connecteurs, temps verbaux, champs lexicaux) et la Cohérence (logique globale, non-contradiction et progression pertinente du sens)",
            "un texte peut être cohésif en surface (plein de connecteurs) tout en étant incohérent sur le fond (contradictions internes), et inversement une suite sobre peut être très cohérente",
            "vérifier la cohérence globale détecte les contradictions internes entre deux paragraphes ou entre une prémisse et sa conclusion",
            [
                ("IMPLIQUE", "Anaphore et chaîne référentielle", "Les anaphores assurent une grande part de la cohésion locale"),
                ("IMPLIQUE", "Connecteurs logiques du discours", "Les connecteurs relient cohésion de surface et cohérence logique"),
            ],
            "croire que cohésion et cohérence sont de simples synonymes désignant tous deux uniquement la grammaire de phrase",
        ),
        _f(
            "Lecture active et ancrage anti-hallucination",
            ["lecture active", "ancrage textuel", "evidence grounding", "non mentionne", "fidelite au texte", "abstention lecture"],
            "discipline de compréhension consistant à fonder chaque réponse sur une clause identifiable du passage (ou une inférence logique explicite) et à déclarer honnêtement « non mentionné dans le texte » quand l'information est absente",
            "un lecteur rigoureux sépare toujours ce qui vient du texte lu de ses connaissances extérieures, afin de ne jamais projeter un cliché ou une invention sur l'auteur",
            "format vérifiable : 1) réponse ciblée, 2) statut (Fait explicite / Inférence / Discours rapporté / Non mentionné), 3) citation exacte de la clause d'appui",
            [
                ("IMPLIQUE", "Compréhension de lecture à trois niveaux", "Garantit la fiabilité des niveaux littéral et inférentiel"),
                ("RESOUT", "Hallucination extractive", "Bloque toute réponse inventée hors du passage fourni"),
            ],
            "croire qu'en compréhension de lecture il faut toujours fournir une réponse affirmative même quand l'information ne figure pas dans le passage",
        ),
    ]


def main() -> int:
    fiches = construire_cartouche_or63()
    rep = exporter_cartouche_jsonl("or_63_comprehension_analyse_discours", fiches)
    print(f"[OR 63] Cartouche scellée : {rep['cartouche']} | valides={rep['valides']} | rejetees={len(rep['rejetees'])} | M-={rep['brules_mneg']} | sha256={rep['sha256']}")
    if rep["rejetees"]:
        print("Rejetées :", rep["rejetees"])
        return 1

    store = _HERE / "memoire"
    if store.exists():
        sub = SubstratConceptuelMmap(store, dim=256, slots_per_shard=4096)
        try:
            res = charger_cartouche_jsonl(pathlib.Path(str(rep["fichier"])), sub)
            st = sub.stats()
            print(f"[OR 63] Gravée dans memoire/ : new={res['new']} upd={res['updated']} | OR total={st['par_tier'].get('OR', 0)} | total={st['total_fiches_mpos']:,}")
        finally:
            sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
