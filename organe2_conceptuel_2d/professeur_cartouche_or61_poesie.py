#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Professeur — Cartouche OR 61 : Poésie, Prosodie, Figures de Style & Poètes du Québec et du Monde.

Scelle 24 fiches `OR` curatées + 24 pièges `M-` dans `cartouches_or/or_61_poesie_art_vers_quebec.jsonl`
et les grave directement en `tier="OR"` dans le substrat vivant d'Alix (0 token · 0 GPU).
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
        provenance="CARTOUCHE_OR/or_61_poesie_art_vers_quebec",
        validations_reelles=3,
    )


def construire_cartouche_or61_poesie() -> List[FicheConcept2D]:
    return [
        # --- 1. FORMES, MÉTRIQUE & PROSODIE FRANÇAISE ---
        _f(
            "Alexandrin et hémistiche",
            ["alexandrin", "hemistiche", "cesure", "12 syllabes", "vers classique", "metrique"],
            "vers français canonique de douze syllabes divisé en deux moitiés égales de six syllabes (les hémistiches) par une coupe centrale appelée césure",
            "le rythme repose sur les accents toniques (6e et 12e syllabes) et sur le décompte précis du « e » muet (élidé devant voyelle ou en fin de vers, prononcé devant consonne)",
            "exemple célèbre d'Émile Nelligan : « Ce fut un grand Vaisseau // taillé dans l'or massif » (6 + 6 = 12 syllabes)",
            [
                ("IMPLIQUE", "Prosodie et e muet", "La scansion exacte d'un alexandrin dépend de la règle du e caduc"),
                ("OPPOSE", "Vers libre", "L'alexandrin impose une cadence fixe de 12 temps alors que le vers libre suit le souffle"),
            ],
            "croire qu'un alexandrin se compte en comptant simplement les lettres ou tous les « e » finaux sans règle d'élision",
        ),
        _f(
            "Sonnet poétique",
            ["sonnet", "quatrain", "tercet", "chute", "14 vers", "forme fixe"],
            "forme poétique fixe de quatorze vers composée de deux quatrains (2×4 vers) suivis de deux tercets (2×3 vers), culminant souvent sur une chute saisissante au dernier vers",
            "né en Italie (Pétrarque) et perfectionné en français par Ronsard, Du Bellay, Baudelaire et Nelligan, il crée une tension dramatique entre l'exposition (quatrains) et le retournement (tercets)",
            "schéma français classique : rimes embrassées ABBA ABBA dans les quatrains puis CCD EDE ou CCD EED dans les tercets",
            [
                ("IMPLIQUE", "Alexandrin et hémistiche", "Le sonnet français classique utilise le plus souvent l'alexandrin ou le décasyllabe"),
                ("ANALOGIE", "Architecture", "Le sonnet agit comme une chambre de résonance compacte où chaque vers porte la voûte finale"),
            ],
            "croire qu'un sonnet est un poème de longueur libre",
        ),
        _f(
            "Haïku",
            ["haiku", "haïku", "haiku japonais", "5-7-5", "kigo", "kireji", "poeme bref", "basho"],
            "poème bref d'origine japonaise en trois vers suivant la cadence 5-7-5 syllabes, qui saisit un instant présent concret de la nature sans expliquer ni moraliser",
            "un haïku authentique réunit deux éléments clés : un mot de saison (kigo : givre, cerisier, cigale, neige) et une césure de bascule (kireji) qui met deux images en résonance",
            "en français, on privilégie la sobriété sensorielle (un son, une lumière, un geste) plutôt que la rime ou les adjectifs lourds",
            [
                ("IMPLIQUE", "Matsuo Bashō", "Bashō a élevé le haïku du jeu d'esprit à l'art contemplatif au XVIIe siècle"),
                ("OPPOSE", "Alexandrin et hémistiche", "Le haïku cherche la nudité d'un éclair (17 temps) sans rime obligatoire"),
            ],
            "croire qu'un haïku n'est qu'une phrase coupée au hasard en 5-7-5 syllabes sans image concrète ni ancrage dans l'instant",
        ),
        _f(
            "Vers libre et prose poétique",
            ["vers libre", "poeme en prose", "prose poetique", "cadence", "souffle"],
            "écriture poétique affranchie du mètre fixe et de la rime obligatoire, qui tire sa musique du souffle, des coupes blanches, des répétitions et de la densité des images",
            "popularisé par Rimbaud, Baudelaire (Le Spleen de Paris), Apollinaire et les poètes modernes du Québec, il remplace la régularité mécanique par un rythme organique adapté au sens",
            "un vrai vers libre se reconnaît à la nécessité de chaque retour à la ligne : si on peut le recoller en paragraphe ordinaire sans rien perdre, le vers est faible",
            [
                ("OPPOSE", "Alexandrin et hémistiche", "Le vers libre quitte le compte fixe de 12 syllabes pour épouser le rythme intérieur"),
                ("IMPLIQUE", "Allitération et assonance", "Sans rime finale, les échos internes de sons portent toute la musicalité"),
            ],
            "croire que le vers libre consiste simplement à couper n'importe quelle prose banale avec la touche Entrée sans travail du rythme ni des images",
        ),
        _f(
            "Rimes françaises : richesse et disposition",
            ["rime", "rimes riches", "rimes croisees", "rimes embrassees", "rimes plates", "homophonie"],
            "retour d'un même son vocalique accentué (et des sons qui suivent) à la fin de deux vers ou plus, classé selon sa richesse (pauvre = 1 son, suffisante = 2, riche = 3+) et sa disposition",
            "la rime s'entend à l'oreille et non à l'œil : « temps » et « vent » riment parfaitement ; les trois dispositions majeures sont plates (AABB), croisées (ABAB) et embrassées (ABBA)",
            "en versification classique, on alterne aussi rimes féminines (terminées par un e muet : lune/brune) et masculines (jour/retour)",
            [
                ("IMPLIQUE", "Sonnet poétique", "Les quatrains du sonnet utilisent typiquement des rimes embrassées ABBA"),
                ("ANALOGIE", "Musique", "La rime fonctionne comme une cadence harmonique qui répond à l'attente de l'oreille"),
            ],
            "croire que deux mots riment uniquement parce qu'ils se terminent par les mêmes lettres écrites même si leur prononciation diffère (comme « fils » et « tapis »)",
        ),
        _f(
            "Allitération et assonance",
            ["alliteration", "assonance", "sonorite", "musicalite", "harmonie imitative"],
            "répétition volontaire de sons consonnes (allitération : « Pour qui sont ces serpents qui sifflent sur vos têtes ? ») ou de sons voyelles (assonance : « Les sanglots longs des violons ») dans un vers",
            "ces échos phonétiques créent une musique souterraine et une harmonie imitative qui font ressentir physiquement la douceur, le froid, la colère ou le souffle du vent",
            "l'allitération en s/ch évoque le glissement ou le vent ; en p/t/k/r le choc ou la colère ; l'assonance en o/ou/on la gravité et la mélancolie",
            [
                ("IMPLIQUE", "Paul Verlaine et la musicalité", "Verlaine privilégie les voyelles fluides et les échos doux plutôt que la rhétorique lourde"),
                ("ANALOGIE", "Acoustique", "Les phonèmes répétés agissent comme un motif rythmique ou un timbre d'instrument"),
            ],
            "confondre allitération (répétition de sons consonnes) et assonance (répétition de sons voyelles)",
        ),
        _f(
            "Enjambement, rejet et contre-rejet",
            ["enjambement", "rejet", "contre-rejet", "syntaxe poetique", "coupe"],
            "débordement d'une phrase au-delà de la fin d'un vers sur le vers suivant, créant un élan, un suspens ou une mise en relief brutale d'un mot isolé",
            "le rejet place un mot court et fort au tout début du vers suivant après la coupure ; le contre-rejet amorce l'idée à la toute fin d'un vers avant de la déployer dans le suivant",
            "outil redoutable pour briser la monotonie d'un mètre régulier et faire ressentir une chute, un vertige ou un mouvement qui ne s'arrête pas",
            [
                ("IMPLIQUE", "Alexandrin et hémistiche", "Victor Hugo et Baudelaire ont libéré l'alexandrin grâce à des enjambements audacieux"),
                ("CAUSE", "Rythme poétique", "La tension entre la coupe du vers et le souffle de la phrase crée le mouvement poétique"),
            ],
            "croire qu'en poésie chaque vers doit obligatoirement se terminer par un point ou une pause grammaticale complète",
        ),
        _f(
            "Prosodie et règle du e muet",
            ["prosodie", "scansion", "e muet", "e caduc", "dierese", "synerese"],
            "ensemble des lois sonores qui gouvernent le compte des syllabes, les accents toniques et la mélodie d'un vers français à voix haute",
            "règle d'or du « e » caduc : il compte pour 1 syllabe devant une consonne ou un h aspiré à l'intérieur du vers, mais vaut 0 syllabe devant une voyelle (élision) et toujours 0 en toute fin de vers",
            "la diérèse sépare deux voyelles en deux temps (« li-on », « pas-si-on ») pour étirer l'émotion, tandis que la synérèse les fond en un seul temps",
            [
                ("IMPLIQUE", "Alexandrin et hémistiche", "Impossible de scander correctement un alexandrin ou un haïku sans maîtriser le e caduc"),
                ("RESOUT", "Vers boiteux", "Appliquer la règle du e muet permet de corriger immédiatement un vers qui cloche à l'oreille"),
            ],
            "croire que le « e » final en bout de vers compte pour une syllabe supplémentaire en versification française",
        ),

        # --- 2. FIGURES DE STYLE VIVANTES ---
        _f(
            "Métaphore et métaphore filée",
            ["metaphore", "metaphore filee", "image poetique", "figure de style", "sens figure"],
            "figure d'analogie directe qui fusionne deux réalités sans outil de comparaison (« comme », « tel ») pour créer une image neuve (« la neige est un silence blanc »)",
            "la métaphore filée prolonge cette même image sur plusieurs vers ou tout un poème en déployant son champ lexical (comme le vaisseau, la mer, les écueils et le naufrage chez Nelligan)",
            "une métaphore puissante rapproche deux mondes éloignés mais soudain évidents, en évitant les clichés usés (« océan de larmes »)",
            [
                ("OPPOSE", "Comparaison poétique", "La métaphore supprime le mot « comme » pour affirmer une identité poétique directe"),
                ("ANALOGIE", "Graphe 2D", "La métaphore agit comme un pont transversal inattendu entre deux domaines éloignés"),
            ],
            "confondre métaphore (sans outil de comparaison) et comparaison explicite (qui utilise « comme », « pareil à » ou « semblable à »)",
        ),
        _f(
            "Comparaison poétique",
            ["comparaison", "comparant", "compare", "outil de comparaison", "figure analogie"],
            "rapprochement explicite entre un comparé et un comparant au moyen d'un outil grammatical (« comme », « tel », « pareil à », « on dirait »)",
            "elle maintient une frontière claire entre les deux réalités tout en éclairant l'une par l'autre (« La terre est bleue comme une orange », Éluard)",
            "plus la distance initiale entre comparé et comparant est surprenante mais juste, plus l'image marque durablement la mémoire",
            [
                ("OPPOSE", "Métaphore et métaphore filée", "La comparaison garde un lien explicite là où la métaphore fusionne les deux termes"),
                ("IMPLIQUE", "Image poétique", "Outil accessible pour ancrer une abstraction dans une sensation concrète"),
            ],
            "croire qu'une comparaison est moins poétique qu'une métaphore alors que des vers majeurs de Baudelaire, Éluard et Miron reposent dessus",
        ),
        _f(
            "Oxymore et antithèse",
            ["oxymore", "antithese", "contraste", "paradoxe poetique", "obscure clarte"],
            "figures d'opposition qui font jaillir une étincelle de sens en heurtant deux contraires : collés dans un même groupe pour l'oxymore (« cette obscure clarté », « soleil noir »), ou opposés dans une phrase pour l'antithèse",
            "le choc logique force le lecteur à dépasser le sens littéral pour saisir une émotion ambivalente (douleur douce, silence assourdissant, feu glacé)",
            "l'oxymore compresse le paradoxe en deux mots voisins ; l'antithèse déploie deux pôles sur tout un vers ou une strophe",
            [
                ("CAUSE", "Tension poétique", "La friction entre deux contraires réveille l'attention et grave l'image"),
                ("ANALOGIE", "Polarité", "Comme deux pôles opposés produisent un arc électrique, deux antonymes créent une lueur de sens"),
            ],
            "confondre oxymore (deux contraires collés dans le même syntagme) et simple contradiction involontaire ou erreur logique",
        ),
        _f(
            "Personnification et allégorie",
            ["personnification", "allegorie", "animer objet", "figure style", "symbole"],
            "attribution de traits, de gestes ou de sentiments humains à un objet, un paysage ou un élément naturel (personnification : « le fleuve retient son souffle »), ou incarnation d'une idée abstraite en figure concrète (allégorie : le Temps, la Justice)",
            "elle transforme un décor inerte en interlocuteur vivant, donnant au poème une présence dramatique immédiate",
            "une allégorie se reconnaît souvent à la majuscule et au portrait suivi sur plusieurs vers (ex. l'Automne ou le Naufrage de l'âme)",
            [
                ("IMPLIQUE", "Métaphore et métaphore filée", "L'allégorie s'appuie souvent sur une métaphore filée soutenue"),
                ("ANALOGIE", "Mythe", "La personnification prolonge le geste millénaire qui donne un visage aux forces du monde"),
            ],
            "croire que la personnification est réservée aux fables pour enfants alors qu'elle traverse toute la grande poésie lyrique et moderne",
        ),
        _f(
            "Anaphore et litanie poétique",
            ["anaphore", "repetition", "litanie", "incantation", "rythme"],
            "répétition intentionnelle d'un même mot ou groupe de mots au début de plusieurs vers ou phrases successives pour créer un martèlement, une montée dramatique ou une incantation",
            "utilisée autant dans les chants anciens que chez Gaston Miron, Paul Éluard (« Liberté ») ou le slam contemporain, elle ancre un battement de cœur dans le poème",
            "une anaphore efficace fait monter l'intensité à chaque reprise au lieu de répéter mollement la même idée",
            [
                ("CAUSE", "Musicalité orale", "Le retour du motif initial prépare l'oreille et amplifie la chute finale"),
                ("IMPLIQUE", "Slam et poésie orale", "Figure reine de la déclamation à voix haute"),
            ],
            "confondre anaphore (répétition volontaire et rythmique en tête de vers) avec une répétition maladroite due à un manque de vocabulaire",
        ),
        _f(
            "Synesthésie poétique",
            ["synesthesie", "correspondances", "sens meles", "baudelaire", "couleurs sons"],
            "croisement poétique entre deux sens différents — voir un son, goûter une lumière, entendre une couleur (« Les parfums, les couleurs et les sons se répondent »)",
            "théorisée en poésie par Charles Baudelaire (*Correspondances*) et Arthur Rimbaud (*Voyelles*), elle élargit la perception sensorielle au-delà des catégories habituelles",
            "exemples concrets : « une voix d'ambre tiède », « le bleu coupant du gel », « un silence de neige »",
            [
                ("IMPLIQUE", "Charles Baudelaire", "Le sonnet Correspondances est l'acte de naissance moderne de la synesthésie poétique"),
                ("ANALOGIE", "Perception", "La synesthésie relie plusieurs canaux sensoriels en une seule impression globale"),
            ],
            "croire que la synesthésie poétique est une erreur de sens alors qu'elle vise délibérément la fusion sensorielle",
        ),
        _f(
            "Métonymie, synecdoque et litote",
            ["metonymie", "synecdoque", "litote", "ellipse", "suggestion", "sobriete"],
            "figures de condensation qui disent beaucoup en peu de mots : désigner une chose par un élément contigu (métonymie : « boire un verre »), la partie pour le tout (synecdoque : « cent voiles » pour cent navires) ou dire moins pour suggérer plus (litote : « Va, je ne te hais point »)",
            "la poésie gagne en force par ce qu'elle retranche : l'ellipse et la litote laissent au lecteur l'espace d'imaginer et de compléter l'émotion",
            "un détail précis (une main tremblante, un seuil givré) frappe bien plus fort qu'un grand discours abstrait sur la tristesse",
            [
                ("RESOUT", "Emphase lourde", "La retenue de la litote et de l'ellipse évite le mélodrame et densifie le vers"),
                ("IMPLIQUE", "Haïku japonais", "La suggestion elliptique est au cœur de l'esthétique du haïku"),
            ],
            "croire qu'un bon poème doit accumuler un maximum d'adjectifs grandiloquents alors que la condensation et la litote produisent souvent les vers les plus puissants",
        ),

        # --- 3. GRANDE POÉSIE DU QUÉBEC & DE LA FRANCOPHONIE ---
        _f(
            "Émile Nelligan et Le Vaisseau d'Or",
            ["emile nelligan", "nelligan", "vaisseau d'or", "poesie quebecoise", "romance du vin"],
            "poète québécois majeur de la fin du XIXe siècle (1879-1941), prodige fulgurant dont l'œuvre écrite avant ses vingt ans — dont le sonnet « Le Vaisseau d'Or » — fonde la poésie moderne du Québec",
            "héritier de Baudelaire, Verlaine et Rodenbach, Nelligan transforme l'hiver montréalais, la musique, la mère et l'abîme intérieur en images symbolistes d'une musicalité inoubliable",
            "dans « Le Vaisseau d'Or », le navire somptueux qui sombre dans l'abîme du Rêve est l'allégorie tragique de l'idéal brisé par la vie",
            [
                ("IMPLIQUE", "Sonnet poétique", "Le Vaisseau d'Or est l'un des sonnets en alexandrins les plus célèbres de toute la francophonie"),
                ("ANALOGIE", "Arthur Rimbaud", "Comme Rimbaud, Nelligan a écrit une œuvre décisive en pleine adolescence avant un long silence"),
            ],
            "croire qu'Émile Nelligan a écrit toute sa vie durant alors que l'essentiel de son œuvre a été composé entre 16 et 19 ans avant son internement en 1899",
        ),
        _f(
            "Gaston Miron et L'Homme rapaillé",
            ["gaston miron", "miron", "homme rapaille", "poesie quebecoise", "pays", "hexagone"],
            "figure phare de la poésie québécoise contemporaine (1928-1996) et cofondateur des Éditions de l'Hexagone, auteur de « L'Homme rapaillé » (1970), chant d'amour, d'exil intérieur et de dignité collective",
            "Miron refuse la poésie de salon coupée du réel : sa langue mêle le souffle oral du Québec, la rugosité du quotidien, l'hiver, la tendresse et l'urgence d'exister debout",
            "le mot « rapaillé » (ramassé, rassemblé en québécois) exprime le geste même de réunir les fragments épars d'une identité et d'une parole",
            [
                ("IMPLIQUE", "Anaphore et litanie poétique", "Miron utilise le souffle scandé et les reprises pour faire vibrer la parole à voix haute"),
                ("ANALOGIE", "Langue québécoise", "Son œuvre prouve que le français du Québec porte une puissance littéraire universelle"),
            ],
            "croire que L'Homme rapaillé est un simple tract politique alors qu'il s'agit d'abord d'une grande œuvre lyrique sur l'amour, la langue, l'aliénation et l'appartenance",
        ),
        _f(
            "Anne Hébert et Le Tombeau des rois",
            ["anne hebert", "tombeau des rois", "poesie quebecoise", "solitude", "eau", "mains"],
            "grande poète et romancière québécoise (1916-2000), auteure du « Tombeau des rois » (1953), dont la poésie dépouillée, minérale et incantatoire explore la chambre fermée, l'enfance, le silence et la délivrance",
            "son vers court, sobre et tranchant comme une lame de verre privilégie les mots élémentaires — l'eau, l'os, le pain, la main, la nuit — pour descendre dans les profondeurs de la conscience",
            "en 1960, son texte « Poésie, solitude rompue » définit le poème comme une manière d'habiter le monde et de briser l'isolement",
            [
                ("IMPLIQUE", "Vers libre et prose poétique", "Anne Hébert porte le vers libre court à une pureté sculpturale rare"),
                ("ANALOGIE", "Hector de Saint-Denys Garneau", "Cousine de Saint-Denys Garneau, elle partage avec lui la quête d'une parole nue et exigeante"),
            ],
            "réduire Anne Hébert à ses seuls romans (Kamouraska) en oubliant que Le Tombeau des rois est l'un des sommets de la poésie francophone du XXe siècle",
        ),
        _f(
            "Hector de Saint-Denys Garneau",
            ["saint-denys garneau", "regards et jeux dans l'espace", "poesie quebecoise", "cage d'oiseau"],
            "poète québécois novateur (1912-1943), auteur de « Regards et Jeux dans l'espace » (1937), considéré comme l'introducteur décisif du vers libre et de la modernité poétique au Québec",
            "son poème célèbre « Cage d'oiseau » transforme la poitrine humaine en cage d'os habitée par un oiseau prisonnier, image d'une tension radicale entre élan vital et enfermement",
            "sa langue transparente, presque enfantine en apparence, cache une lucidité vertigineuse sur la solitude et la présence au monde",
            [
                ("IMPLIQUE", "Vers libre et prose poétique", "Il brise le moule académique québécois des années 1930 par la liberté du rythme"),
                ("IMPLIQUE", "Anne Hébert et Le Tombeau des rois", "Son esthétique du dépouillement ouvre la voie à Anne Hébert et à toute la génération suivante"),
            ],
            "croire que la poésie moderne en vers libre au Québec n'a commencé qu'après 1960 alors que Saint-Denys Garneau l'inaugure dès 1937",
        ),
        _f(
            "Joséphine Bacon et la poésie innue",
            ["josephine bacon", "batons a message", "poesie innue", "nutshimit", "toundra", "quebec autochtone"],
            "poète innue originaire de Pessamit au Québec (née en 1947), auteure de « Bâtons à message / Tshissinuatshitakana » et « Uiesh / Quelque part », qui tisse en français et en innu-aimun la mémoire du territoire (Nutshimit)",
            "sa poésie d'une sobriété lumineuse fait dialoguer la marche en forêt boréale, les aînés, le caribou, le froid et la transmission orale des peuples premiers",
            "chaque poème agit comme un bâton à message planté dans la neige : quelques mots justes pour indiquer le chemin à ceux qui suivent",
            [
                ("IMPLIQUE", "Slam et poésie orale", "Sa voix s'enracine dans la tradition vivante de l'oralité et du chant des aînés"),
                ("ANALOGIE", "Haïku japonais", "Même économie de mots et même écoute profonde des saisons et du territoire"),
            ],
            "croire que la poésie québécoise contemporaine se limite à la seule tradition européenne alors que les voix autochtones comme Joséphine Bacon en sont un pilier majeur",
        ),
        _f(
            "Charles Baudelaire et Les Fleurs du mal",
            ["baudelaire", "fleurs du mal", "spleen", "ideal", "albatros", "correspondances"],
            "poète français fondateur de la modernité (1821-1867), auteur des « Fleurs du mal » (1857) et du « Spleen de Paris », qui extrait la beauté même de la mélancolie, de la ville et de la contradiction humaine",
            "son œuvre oscille entre deux pôles constants : le Spleen (l'écrasement du temps et de l'ennui) et l'Idéal (l'élévation par l'art, l'amour et les correspondances sensorielles)",
            "condamné pour outrage à la morale en 1857 puis réhabilité, il démontre que la forme classique (alexandrin, sonnet) peut porter la vision la plus neuve et la plus lucide",
            [
                ("IMPLIQUE", "Synesthésie poétique", "Son poème Correspondances fonde la poétique moderne des sens croisés"),
                ("IMPLIQUE", "Émile Nelligan et Le Vaisseau d'Or", "Baudelaire a profondément inspiré Nelligan et toute la poésie symboliste"),
            ],
            "croire que Les Fleurs du mal font l'apologie du mal alors que le titre désigne l'alchimie poétique capable d'extraire une fleur de beauté de la souffrance et de la lucidité",
        ),
        _f(
            "Arthur Rimbaud et la poésie voyante",
            ["rimbaud", "bateau ivre", "illuminations", "saison en enfer", "voyant", "poesie moderne"],
            "poète français fulgurant (1854-1891) qui a bouleversé toute la poésie occidentale entre 15 et 20 ans avec « Le Bateau ivre », « Une saison en enfer » et les « Illuminations »",
            "dans ses « Lettres du voyant » (1871), il lance la formule célèbre « Je est un autre » et propose d'inventer une langue nouvelle capable de toucher l'inconnu par le « dérèglement de tous les sens »",
            "il passe en quatre ans de l'alexandrin le plus virtuose au poème en prose pur, ouvrant directement la porte au surréalisme et au XXe siècle",
            [
                ("IMPLIQUE", "Vers libre et prose poétique", "Les Illuminations inventent une prose poétique électrique et visionnaire"),
                ("IMPLIQUE", "Synesthésie poétique", "Son sonnet Voyelles associe chaque voyelle à une couleur et un monde sensoriel"),
            ],
            "croire que Rimbaud a continué à publier de la poésie toute sa vie alors qu'il a cessé d'écrire des vers vers 20 ans pour voyager en Europe, à Java et en Abyssinie",
        ),
        _f(
            "Paul Verlaine et la musicalité du vers",
            ["verlaine", "art poetique", "chanson d'automne", "musicalite", "vers impair", "nuance"],
            "poète français (1844-1896) maître de la demi-teinte, de la mélancolie légère et du chant intérieur, auteur de « Poèmes saturniens », « Fêtes galantes » et « Romances sans paroles »",
            "dans son « Art poétique », il résume son esthétique par deux préceptes célèbres : « De la musique avant toute chose » et « Pas la Couleur, rien que la nuance ! », préférant les vers impairs (7, 9 syllabes) plus aériens",
            "ses vers célèbres (« Les sanglots longs / Des violons / De l'automne ») montrent comment quelques syllabes simples suffisent à créer un paysage sonore inoubliable",
            [
                ("IMPLIQUE", "Allitération et assonance", "La douceur de Verlaine naît de ses assonances liquides et de ses coupes subtiles"),
                ("OPPOSE", "Emphase rhétorique", "Verlaine demande de « tordre le cou » à l'éloquence pompeuse au profit de la nuance"),
            ],
            "croire que la grandeur poétique exige toujours des phrases longues et solennelles alors que Verlaine prouve la puissance de la simplicité musicale",
        ),
        _f(
            "Matsuo Bashō, Rûmî, Neruda et le slam oral",
            ["basho", "rumi", "neruda", "slam", "poesie orale", "poesie du monde"],
            "quatre sommets complémentaires de la poésie mondiale : la simplicité contemplative de Matsuo Bashō (haïku japonais), l'élan mystique et amoureux de Rûmî (Perse), les odes du quotidien concret de Pablo Neruda (Chili) et la parole rythmée du slam contemporain",
            "au-delà des langues et des siècles, tous rappellent que la poésie naît d'abord de la voix humaine, de l'attention au monde concret et du lien direct entre un souffle et une écoute",
            "du vieil étang de Bashō aux oignons célébrés par Neruda jusqu'aux scènes de slam montréalaises, aucun sujet n'est trop humble pour devenir poème",
            [
                ("IMPLIQUE", "Haïku japonais", "Bashō reste la référence indépassable du haïku classique"),
                ("IMPLIQUE", "Anaphore et litanie poétique", "Rûmî, Neruda et le slam partagent la puissance incantatoire de la voix scandée"),
            ],
            "croire que la poésie est réservée aux sujets grandioses, tristes ou poussiéreux alors qu'elle célèbre aussi bien la vie ordinaire, l'humour, la nature et la parole vivante",
        ),
    ]


def main() -> int:
    fiches = construire_cartouche_or61_poesie()
    rep = exporter_cartouche_jsonl("or_61_poesie_art_vers_quebec", fiches)
    print(f"✅ Cartouche scellée : {rep['cartouche']} | valides={rep['valides']} | rejetees={len(rep['rejetees'])} | M-={rep['brules_mneg']} | sha256={rep['sha256']}")
    if rep["rejetees"]:
        print("   ❌ Rejetées :", rep["rejetees"])
        return 1

    store = _HERE / "memoire"
    if store.exists():
        sub = SubstratConceptuelMmap(store, dim=256, slots_per_shard=4096)
        res = charger_cartouche_jsonl(pathlib.Path(str(rep["fichier"])), sub)
        st = sub.stats()
        print(f"📦 Gravée dans memoire/ : new={res['new']} upd={res['updated']} | OR total={st['par_tier'].get('OR', 0)} | total={st['total_fiches_mpos']:,}")
        sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
