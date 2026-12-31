#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Professeur — Cartouche OR 66 : Culture Générale, Fondamentaux Scientifiques & Méthode.

Rééquilibre qualitativement le substrat 1M en scellant 20 fiches `OR` fondamentales + 20 pièges `M-`
couvrant les bases claires qui manquaient face aux articles ultra-spécialisés (méthode expérimentale,
probabilités/statistiques, logique formelle, physique, chimie, biologie cellulaire, informatique,
économie, droit & institutions du Québec/Canada).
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
        provenance="CARTOUCHE_OR/or_66_culture_generale_fondamentaux",
        validations_reelles=3,
    )


def construire_cartouche_or66() -> List[FicheConcept2D]:
    return [
        _f(
            "Méthode scientifique et groupe témoin",
            ["methode scientifique", "groupe temoin", "essai controle", "randomisation", "double aveugle", "placebo"],
            "démarche empirique reposant sur une hypothèse falsifiable, une mesure reproductible et la comparaison entre un groupe exposé et un groupe témoin équivalent (idéalement randomisé et en double aveugle)",
            "le groupe témoin isole l'effet propre de l'intervention par rapport à l'évolution naturelle, à l'effet placebo et aux facteurs saisonniers",
            "une étude observationnelle détecte des corrélations ; seul un protocole contrôlé ou une preuve mécaniste robuste établit solidement la causalité",
            [("IMPLIQUE", "Biais de survie et sélection d'échantillon", "La randomisation et le suivi complet neutralisent les biais de sélection")],
            "croire qu'une simple observation avant/après sans groupe témoin suffit à prouver un lien de cause à effet",
        ),
        _f(
            "Probabilité conditionnelle et théorème de Bayes",
            ["probabilite conditionnelle", "theoreme de bayes", "taux de base", "faux positif", "sensibilite", "specificite"],
            "règle mathématique reliant la probabilité d'une hypothèse sachant un indice P(H|E) à la fréquence de base P(H) et à la vraisemblance de l'indice P(E|H)",
            "lorsqu'une maladie est très rare (ex. 1 sur 10 000), même un test fiable à 99 % produit majoritairement des faux positifs si l'on ignore le taux de base",
            "ne jamais confondre P(A sachant B) avec P(B sachant A) — c'est l'erreur classique d'inversion de conditionnelle",
            [("IMPLIQUE", "Dénominateur manquant et piège des points ou pourcentages", "Intégrer le taux de base évite les fausses alarmes statistiques")],
            "croire qu'un test positif fiable à 99 % signifie toujours qu'on a 99 % de chances d'être malade quelle que soit la rareté de la maladie",
        ),
        _f(
            "Moyenne, médiane et dispersion statistique",
            ["moyenne", "mediane", "ecart type", "valeurs extremes", "asymetrie", "revenu median"],
            "trois descripteurs complémentaires d'une distribution : la moyenne (somme divisée par N, très sensible aux valeurs extrêmes), la médiane (valeur centrale coupant l'échantillon en deux moitiés égales) et l'écart-type (étalement autour de la moyenne)",
            "dans une pièce avec neuf salariés et un milliardaire, le revenu moyen explose alors que le revenu médian reste fidèle au niveau de vie typique",
            "exiger toujours médiane + dispersion dès qu'une distribution est asymétrique (salaires, prix immobiliers, temps d'attente)",
            [("IMPLIQUE", "Erreur écologique et erreur de composition", "Une moyenne seule masque les écarts extrêmes au sein du groupe")],
            "croire que la moyenne arithmétique représente toujours fidèlement le cas typique d'une population",
        ),
        _f(
            "Logique propositionnelle : implication, réciproque et contraposée",
            ["implication logique", "reciproque", "contraposee", "table de verite", "condition necessaire", "condition suffisante"],
            "équivalence exacte en logique formelle : « P → Q » est strictement équivalent à sa contraposée « ¬Q → ¬P », mais n'est PAS équivalent à sa réciproque « Q → P » ni à son inverse « ¬P → ¬Q »",
            "confondre condition suffisante (« s'il pleut, le sol est mouillé ») et condition nécessaire (« seul la pluie mouille le sol ») engendre la majorité des erreurs de raisonnement formel",
            "vérifier une implication en testant l'unique cas qui la rend fausse : P vrai ET Q faux",
            [("IMPLIQUE", "Modus Ponens et Modus Tollens dans un texte", "Base formelle du raisonnement déductif sans erreur")],
            "croire que si « P implique Q » est vrai, alors « Q implique P » est automatiquement vrai aussi",
        ),
        _f(
            "Photosynthèse et respiration cellulaire",
            ["photosynthese", "respiration cellulaire", "chloroplaste", "mitochondrie", "glucose", "dioxyde de carbone", "oxygene", "atp"],
            "deux réactions biologiques complémentaires : la photosynthèse (dans les chloroplastes des plantes) convertit lumière + CO2 + eau en glucose + O2, tandis que la respiration cellulaire (dans les mitochondries) oxyde le glucose pour produire l'énergie utilisable ATP",
            "les plantes effectuent la photosynthèse le jour ET la respiration cellulaire jour et nuit pour alimenter leurs propres cellules",
            "la photosynthèse est la porte d'entrée majeure de l'énergie solaire dans la biosphère et le cycle du carbone",
            [("IMPLIQUE", "Conservation de l'énergie et thermodynamique", "L'énergie lumineuse est convertie en énergie chimique stockée dans les liaisons du glucose")],
            "croire que les plantes ne respirent pas ou qu'elles tirent l'essentiel de leur masse solide de la terre plutôt que du CO2 de l'air",
        ),
        _f(
            "ADN, gènes et synthèse des protéines",
            ["adn", "arn", "gene", "proteine", "chromosome", "transcription", "traduction", "code genetique"],
            "chaîne d'information biologique du vivant : l'ADN stocke les séquences génétiques en double hélice (bases A-T, C-G), transcrites en ARN messager puis traduites par les ribosomes en chaînes d'acides aminés formant les protéines",
            "un gène est un segment d'ADN codant un ARN ou une protéine fonctionnelle ; presque toutes les cellules d'un organisme partagent le même ADN mais expriment des gènes différents selon leur rôle",
            "les mutations modifient la séquence d'ADN : beaucoup sont neutres, certaines nuisibles, et rares sont celles qui confèrent un avantage sélectionné par l'évolution",
            [("IMPLIQUE", "Sélection naturelle et évolution", "Les variations génétiques héritables alimentent l'évolution des populations")],
            "croire que chaque organe du corps humain possède un ADN différent",
        ),
        _f(
            "Sélection naturelle et évolution biologique",
            ["selection naturelle", "evolution", "darwin", "adaptation", "mutation", "derives genetiques", "especes"],
            "mécanisme évolutif par lequel les variations héritables qui augmentent la survie et la reproduction dans un environnement donné deviennent plus fréquentes au fil des générations",
            "l'évolution n'a ni intention ni but final : les mutations apparaissent sans viser un besoin, puis le milieu filtre différentiellement la descendance",
            "l'évolution agit sur la composition génétique des populations au fil des générations, pas sur la volonté d'un individu isolé",
            [("IMPLIQUE", "ADN, gènes et synthèse des protéines", "S'appuie sur la transmission et la variation génétiques")],
            "croire que les organismes développent volontairement de nouveaux organes parce qu'ils en ressentent le besoin",
        ),
        _f(
            "Lois du mouvement de Newton et inertie",
            ["lois de newton", "inertie", "force", "acceleration", "f=ma", "action reaction", "frottement"],
            "trois principes de mécanique classique : 1) sans force nette, un corps conserve sa vitesse constante (inertie), 2) F = m·a (la force nette cause l'accélération), 3) toute force exercée par A sur B s'accompagne d'une force égale et opposée de B sur A",
            "sur Terre, les objets ralentissent non parce que le mouvement s'épuise tout seul, mais à cause des forces de frottement et de résistance de l'air",
            "masse (quantité de matière en kg, constante partout) diffère du poids (force gravitationnelle en newtons, qui varie sur la Lune)",
            [("IMPLIQUE", "Conservation de l'énergie et thermodynamique", "Relie force, travail mécanique et variation d'énergie cinétique")],
            "croire qu'un objet en mouvement dans le vide a besoin d'une force continue pour maintenir une vitesse constante",
        ),
        _f(
            "Conservation de l'énergie et thermodynamique",
            ["thermodynamique", "conservation energie", "entropie", "chaleur", "rendement", "mouvement perpetuel"],
            "premier principe : l'énergie ne se crée ni ne se détruit mais change de forme (cinétique, potentielle, chimique, thermique) ; deuxième principe : dans un système isolé, l'entropie ne diminue pas et toute conversion de chaleur en travail subit une perte irréversible",
            "aucune machine thermique ne peut atteindre un rendement de 100 % ni fonctionner en mouvement perpétuel sans apport externe",
            "la chaleur s'écoule spontanément du corps chaud vers le corps froid (un réfrigérateur consomme de l'électricité pour inverser ce flux)",
            [("IMPLIQUE", "Lois du mouvement de Newton et inertie", "Cadre universel des transformations physiques et chimiques")],
            "croire qu'il existe une machine capable de produire indéfiniment plus d'énergie qu'elle n'en consomme",
        ),
        _f(
            "Atome, liaisons chimiques et pH",
            ["atome", "molecule", "electron", "proton", "liaison chimique", "ph", "acide", "base"],
            "un atome possède un noyau (protons positifs + neutrons neutres) entouré d'électrons négatifs ; les réactions chimiques réarrangent les électrons de valence sans modifier les noyaux, et l'échelle de pH (0 à 14) mesure l'acidité d'une solution aqueuse (neutre = 7)",
            "une réaction chimique conserve toujours exactement la masse totale et le nombre d'atomes de chaque élément (loi de Lavoisier)",
            "un pH inférieur à 7 est acide, égal à 7 est neutre, supérieur à 7 est basique/alcalin — chaque unité de pH représente un facteur 10 en concentration d'ions H+",
            [("IMPLIQUE", "Photosynthèse et respiration cellulaire", "Les échanges biologiques obéissent strictement à la conservation des atomes")],
            "croire que lors d'une combustion la matière disparaît complètement au lieu de se transformer en gaz et cendres de même masse totale",
        ),
        _f(
            "Électricité : tension, courant, résistance et puissance",
            ["electricite", "loi d'ohm", "tension volt", "courant ampere", "resistance ohm", "puissance watt"],
            "relations fondamentales des circuits : loi d'Ohm U = R × I (tension en volts = résistance en ohms × courant en ampères) et puissance P = U × I (en watts), l'énergie consommée étant P × temps (en kWh)",
            "c'est l'intensité du courant qui traverse le corps (aidée par une tension suffisante et une faible résistance de peau humide) qui cause l'électrocution",
            "un disjoncteur protège contre les surintensités et courts-circuits ; un disjoncteur différentiel (DDFT/GFCI) détecte les fuites vers la terre",
            [("IMPLIQUE", "Conservation de l'énergie et thermodynamique", "L'effet Joule convertit I²·R en chaleur dans tout conducteur résistif")],
            "croire que le voltage et l'ampérage désignent exactement la même grandeur physique",
        ),
        _f(
            "Complexité algorithmique et structures de données",
            ["complexite algorithmique", "big o", "table de hachage", "arbre binaire", "index inverse", "mmap"],
            "mesure de la croissance du temps ou de la mémoire d'un algorithme selon la taille des données n : O(1) accès direct/hachage, O(log n) recherche binaire, O(n) parcours linéaire, O(n log n) tri efficace, O(n²) boucles imbriquées",
            "un index inversé ou une table de hachage évite le scan complet d'un milliard de fiches en intersectant des listes triées en quelques millisecondes",
            "choisir la bonne structure de données réduit souvent le temps de calcul par des facteurs de 1 000 à 1 000 000 bien avant d'acheter un matériel plus rapide",
            [("IMPLIQUE", "Architecture mémoire RAM, SSD et mmap", "Les structures adaptées à la pagination disque rendent le stockage massif quasi instantané")],
            "croire qu'un algorithme O(n²) devient toujours viable sur des millions d'éléments en achetant simplement un processeur un peu plus rapide",
        ),
        _f(
            "Architecture ordinateur : CPU, RAM, stockage et mmap",
            ["cpu", "ram", "ssd", "memoire virtuelle", "mmap", "cache", "latence"],
            "hiérarchie matérielle d'un ordinateur : registres et caches CPU (nanosecondes), RAM vive volatile (dizaines de ns), SSD NVMe persistant (dizaines de microsecondes) ; le mappage mémoire (`mmap`) laisse l'OS charger à la demande les pages disque utiles sans copier tout le fichier en RAM",
            "le goulot d'étranglement réel d'un gros corpus est presque toujours la bande passante mémoire/disque et les accès aléatoires plutôt que la fréquence brute du CPU",
            "séparer un index compact rapide et un stockage massif mappé sur disque permet de dépasser largement la capacité de la RAM physique",
            [("IMPLIQUE", "Complexité algorithmique et structures de données", "La localité spatiale des données conditionne les performances réelles sur SSD et cache")],
            "croire qu'un programme ne peut jamais exploiter une base de données plus grande que la mémoire RAM installée",
        ),
        _f(
            "Offre, demande, inflation et coût d'opportunité",
            ["economie", "offre et demande", "inflation", "cout d'opportunite", "pouvoir d'achat", "taux d'interet"],
            "concepts économiques clés : le prix tend à équilibrer offre et demande, l'inflation mesure la hausse générale des prix réduisant le pouvoir d'achat de la monnaie, et le coût d'opportunité désigne la valeur de la meilleure alternative à laquelle on renonce en choisissant une option",
            "distinguer prix nominal (en dollars courants) et prix réel (corrigé de l'inflation) est indispensable pour comparer deux époques",
            "toute décision budgétaire comporte un coût d'opportunité : financer un projet signifie ne pas pouvoir utiliser cette même ressource ailleurs",
            [("IMPLIQUE", "Guillotine de Hume (fait vers obligation)", "Les arbitrages économiques mettent en balance des coûts d'opportunité explicites")],
            "croire que comparer deux salaires à 40 ans d'écart sans corriger l'inflation donne la vraie évolution du pouvoir d'achat",
        ),
        _f(
            "Institutions démocratiques du Québec et du Canada",
            ["quebec", "canada", "assemblee nationale", "parlement federal", "partage des competences", "charte des droits", "municipalite"],
            "système fédéral parlementaire canadien où les compétences sont partagées entre le fédéral (défense, monnaie, droit criminel, postes) et les provinces comme le Québec (éducation, santé, droit civil, municipalités, ressources naturelles)",
            "la séparation des pouvoirs distingue le législatif (qui vote les lois), l'exécutif (qui les applique) et le judiciaire (tribunaux indépendants qui tranchent les litiges)",
            "au Québec, le droit privé repose sur le Code civil du Québec (tradition civiliste), tandis que le droit criminel est fédéral",
            [("IMPLIQUE", "Lecture juridique et contractuelle structurée", "Savoir quel palier de gouvernement a compétence évite de confondre lois fédérales, provinciales et règlements municipaux")],
            "croire que le gouvernement fédéral canadien gère directement les écoles, les cégeps ou le Code civil du Québec",
        ),
        _f(
            "Droit civil vs droit criminel et fardeau de la preuve",
            ["droit civil", "droit criminel", "fardeau de la preuve", "doute raisonnable", "preponderance des probabilites", "presomption d'innocence"],
            "distinction juridique fondamentale : en droit criminel, l'État accuse et doit prouver la culpabilité hors de tout doute raisonnable (présomption d'innocence) ; en droit civil, deux parties s'opposent sur la prépondérance des probabilités (plus probable que le contraire, > 50 %)",
            "un acquittement au criminel signifie que la culpabilité n'a pas été prouvée hors de tout doute raisonnable, ce qui n'empêche pas toujours une responsabilité civile sur la preuve prépondérante",
            "le fardeau de la preuve incombe normalement à celui qui avance une accusation ou une prétention",
            [("IMPLIQUE", "Appel à l'ignorance", "L'absence de preuve ne prouve pas la culpabilité")],
            "croire que le niveau de preuve requis dans un litige civil est identique au « hors de tout doute raisonnable » du droit criminel",
        ),
        _f(
            "Système solaire, gravité et saisons terrestres",
            ["saisons", "inclinaison axe terre", "gravite", "orbite", "systeme solaire", "eclipse"],
            "les saisons sur Terre sont causées par l'inclinaison de 23,5° de l'axe de rotation terrestre (qui modifie l'angle d'incidence des rayons solaires et la durée du jour au fil de l'orbite), et NON par la distance Terre-Soleil",
            "l'hémisphère Nord est en hiver en janvier au moment précis où la Terre est la plus proche du Soleil (périhélie)",
            "la gravité maintient les planètes sur leur orbite ; les phases de la Lune proviennent de son angle d'éclairage par le Soleil vu depuis la Terre, pas de l'ombre de la Terre (qui ne cause que les éclipses lunaires)",
            [("IMPLIQUE", "Lois du mouvement de Newton et inertie", "La gravitation universelle gouverne les orbites planétaires")],
            "croire que l'été fait plus chaud parce que la Terre se rapproche du Soleil en juillet",
        ),
        _f(
            "Météo versus climat et variabilité naturelle",
            ["meteo", "climat", "moyenne 30 ans", "tendance climatique", "variabilite", "atmosphere"],
            "la météo décrit l'état atmosphérique local à court terme (heures à jours : pluie, froid, vent), tandis que le climat désigne la distribution statistique des conditions météorologiques sur des décennies (typiquement 30 ans et plus)",
            "une semaine très froide en hiver est un événement météo local et ne réfute pas une tendance climatique globale sur 50 ans",
            "distinguer événement ponctuel et moyenne statistique longue s'applique en climatologie comme en analyse de données",
            [("IMPLIQUE", "Fenêtre temporelle tronquée (Cherry-picking temporel)", "Juger le climat sur une seule journée froide est une erreur d'échelle temporelle")],
            "croire qu'une tempête de neige exceptionnelle dans une ville prouve l'absence de réchauffement climatique mondial",
        ),
        _f(
            "Sociologie : normes sociales, socialisation et stratification",
            ["sociologie", "normes sociales", "socialisation", "stratification", "institutions", "capital social"],
            "étude scientifique des comportements humains en société : la socialisation transmet normes, valeurs et rôles via famille, école, médias et pairs, tandis que les structures institutionnelles façonnent les inégalités et la mobilité sociale",
            "une corrélation sociologique décrit une tendance probabiliste à l'échelle d'un groupe, jamais un déterminisme absolu sur un individu précis",
            "distinguer norme sociale (attente informelle), valeur (principe jugé souhaitable) et règle juridique (sanctionnée par l'État)",
            [("IMPLIQUE", "Erreur écologique et erreur de composition", "Les régularités sociologiques portent sur des groupes, pas sur le destin figé d'un individu")],
            "croire que la sociologie nie tout libre arbitre individuel ou que les tendances de groupe prédisent avec certitude le comportement d'une personne précise",
        ),
        _f(
            "Épistémologie : connaissance, croyance justifiée et degrés de confiance",
            ["epistemologie", "connaissance", "preuve", "incertitude", "calibration", "humilite epistemique"],
            "branche de la philosophie qui examine comment distinguer une affirmation bien fondée d'une simple opinion : une connaissance solide s'appuie sur des faits vérifiables, une méthode explicite, une cohérence logique et la capacité à reconnaître ses limites",
            "la calibration consiste à ajuster son degré de certitude à la qualité réelle des preuves disponibles — savoir dire « je ne sais pas » est un signe de rigueur, pas de faiblesse",
            "distinguer ce qui est démontré, ce qui est probable et ce qui reste une hypothèse ouverte empêche autant le dogmatisme que le relativisme",
            [("IMPLIQUE", "Écoute critique sans cynisme (Équilibre Niveau 5)", "Socle philosophique de la pensée rigoureuse et honnête")],
            "croire que toutes les opinions ont automatiquement la même valeur factuelle indépendamment des preuves qui les soutiennent",
        ),
    ]


def main() -> int:
    fiches = construire_cartouche_or66()
    rep = exporter_cartouche_jsonl("or_66_culture_generale_fondamentaux", fiches)
    print(f"[OR 66] Cartouche scellée : {rep['cartouche']} | valides={rep['valides']} | rejetees={len(rep['rejetees'])} | M-={rep['brules_mneg']} | sha256={rep['sha256']}")
    if rep["rejetees"]:
        print("Rejetées :", rep["rejetees"])
        return 1

    store = _HERE / "memoire"
    if store.exists():
        sub = SubstratConceptuelMmap(store, dim=256, slots_per_shard=4096)
        try:
            res = charger_cartouche_jsonl(pathlib.Path(str(rep["fichier"])), sub)
            st = sub.stats()
            print(f"[OR 66] Gravée dans memoire/ : new={res['new']} upd={res['updated']} | OR total={st['par_tier'].get('OR', 0)} | total={st['total_fiches_mpos']:,}")
        finally:
            sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
