#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Professeur — Cartouche OR 62 : Exploration de l'Inconnu, Innovation des Logomates & Protocole Universel 6 Paliers.

Distille fidèlement les créations originales de Christian Duguay depuis l'Exocerveau (`D:\`) :
  1. Le Petit Guide d'Exploration de l'Univers (Double Regard, 9 Filtres F1–F9, STRIC Micro-Macro,
     Chronos vs Kairos & Test du Décret, Index Inversé & 3 Types d'Inconnu).
  2. La Technique du Four Micro-Ondes (Déduction Fractale par Tiers Exclu) & l'Orbe Topologique (Creux du Casse-Tête).
  3. Le Théorème Duguay sur l'Innovation des Logomates (Créer vs Innover sans intention).
  4. Le Protocole Universel de Recherche — Entonnoir Stochastique en 6 Paliers & Grille de Décapage KAIROS.

Scelle 20 fiches `OR` curatées + 20 pièges `M-` dans `cartouches_or/or_62_exploration_inconnu_innovation_duguay.jsonl`.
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
        provenance="CARTOUCHE_OR/or_62_exploration_inconnu_innovation_duguay",
        validations_reelles=3,
    )


def construire_cartouche_or62() -> List[FicheConcept2D]:
    return [
        # --- PARTIE I : LE PETIT GUIDE D'EXPLORATION DE L'UNIVERS ---
        _f(
            "Le Double Regard",
            ["double regard", "regard inverse", "cloture", "versant exterieur", "versant interieur", "petit guide exploration"],
            "stratégie épistémique de Christian Duguay consistant à observer tout mécanisme de tri de l'information sur deux versants couplés : dehors (dans le monde et les institutions) et dedans (comme pression de fermeture dans sa propre pensée)",
            "le regard intérieur est un regard inversé : reconnaître la clôture à l'extérieur sert de signal déclencheur pour refuser activement cette même fermeture en soi — ni dénonciation aveugle à soi-même, ni psychologisation qui efface le réel extérieur",
            "signature d'échec : la conclusion rapide et confortable (« les autres font ça, pas moi » ou « je le fais aussi donc je ne peux rien nommer ») ; la position juste reste en tension vivante",
            [
                ("IMPLIQUE", "Les 9 Filtres de Clôture (F1 à F9)", "Les 9 filtres constituent le terrain concret d'exercice du Double Regard"),
                ("RESOUT", "Clôture épistémique", "Utiliser la vue du mécanisme comme arme active contre son effet de fermeture"),
            ],
            "croire que le Double Regard sert uniquement à dénoncer les biais des autres sans examiner sa propre fermeture intérieure",
        ),
        _f(
            "Les 9 Filtres de Clôture (F1 à F9)",
            ["9 filtres", "filtres de cloture", "f1 f9", "decret", "attaque du porteur", "pathologisation", "effacement silencieux"],
            "cartographie de 9 modalités par lesquelles un cadre referme l'information avant examen : F1 Décret d'autorité, F2 Attaque du porteur, F3 Destruction du milieu, F4 Effacement silencieux, F5 Déclassement savant, F6 Pathologisation, F7 Remplacement de cadre, F8 Criminalisation, F9 Classification secrète",
            "chaque filtre opère à la fois dehors (discours, institutions, corpus) et dedans (réflexes intériorisés) ; ils ne disent pas quoi croire mais rendent visible l'arme qui trie avant l'examen",
            "grille rapide en 30 secondes : Qui parle (F2) ? Qu'est-ce qui est dit (F5) ? Comment c'est dit (F1/F6) ? Qu'est-ce qui manque (F4/F9) ? Quel cadre est utilisé (F7) ?",
            [
                ("IMPLIQUE", "Le Double Regard", "Chaque filtre F1 à F9 doit être lu sur son versant externe et interne"),
                ("IMPLIQUE", "L'Index Inversé", "Les 9 filtres tracent ensemble la carte des trous structurés d'un corpus"),
            ],
            "croire que les 9 Filtres de Clôture servent à rejeter la science ou à valider automatiquement n'importe quelle théorie marginale",
        ),
        _f(
            "Filtres F1 à F3 : Décret, Porteur et Milieu",
            ["f1 decret", "f2 attaque porteur", "f3 destruction milieu", "ad hominem", "chambre d'echo"],
            "trois premiers mécanismes de fermeture : F1 Condamnation par décret (verdict instantané sans examen), F2 Attaque du porteur (juger la personne plutôt que l'argument), F3 Destruction du milieu (couper le canal ou se fermer toute source qui dérange)",
            "signatures clés : vitesse du rejet (< 2 secondes pour F1), étiquette remplaçant l'argument (F2), absence totale de friction dans son régime d'information (F3)",
            "réactions opératoires : demander pourquoi c'est faux, reformuler l'argument sans le nom du porteur, et conserver au moins un canal sérieux qui met ses idées sous pression",
            [
                ("IMPLIQUE", "Les 9 Filtres de Clôture (F1 à F9)", "Première triade de clôture portant sur l'énoncé, l'émetteur et le canal"),
                ("RESOUT", "Chambre d'écho", "Exposer l'argument nu sans étiquette ni coupure de canal"),
            ],
            "croire qu'un argument devient automatiquement faux dès que son porteur est contesté ou hors du consensus",
        ),
        _f(
            "Filtres F4 à F6 : Effacement, Déclassement et Pathologisation",
            ["f4 effacement silencieux", "f5 declassement savant", "f6 pathologisation", "angle mort", "hierarchie du serieux"],
            "trois mécanismes de clôture subtils : F4 Effacement silencieux (non-inclusion sans trace), F5 Déclassement savant (ranger dans une case « pas sérieuse » au lieu de juger la méthode), F6 Pathologisation (transformer une expérience vécue en symptôme avant de la décrire)",
            "F4 est le plus puissant car l'absence ne laisse aucune trace ; F5 confond case sociale et méthode testable ; F6 précipite un diagnostic par confort avant d'examiner le vécu",
            "réactions opératoires : traiter l'absence comme un signal, séparer la méthode de la case sociale, et décrire le vécu brut avant toute hypothèse diagnostique",
            [
                ("IMPLIQUE", "L'Index Inversé", "L'effacement silencieux F4 est la porte directe vers la détection des vides structurés"),
                ("IMPLIQUE", "Les 9 Filtres de Clôture (F1 à F9)", "Deuxième triade de clôture opérant sur le corpus, les cases et l'expérience vécue"),
            ],
            "croire que l'absence de sources académiques sur un sujet constitue automatiquement une preuve de son inexistence",
        ),
        _f(
            "Filtres F7 à F9 : Cadre, Criminalisation et Secret",
            ["f7 remplacement cadre", "f8 criminalisation", "f9 classification secrete", "paradigme", "tabou"],
            "trois clôtures profondes : F7 Remplacement de cadre (rendre une ancienne question impensable sans l'avoir réfutée), F8 Criminalisation (transformer une pensée en infraction légale ou tabou moral), F9 Classification secrète (savoir qu'une information existe tout en en verrouillant l'accès)",
            "F7 agit en amont de toute réponse en redéfinissant ce qui est pensable ; F8 confond sanction morale/légale et vérité ; F9 exige une patience active sans combler le vide par spéculation ni déni",
            "distinction clé : F4 = ne pas savoir si cela existe ; F9 = savoir que cela existe mais avoir l'accès verrouillé",
            [
                ("IMPLIQUE", "Les 9 Filtres de Clôture (F1 à F9)", "Troisième triade de clôture portant sur le paradigme, l'interdit et le secret"),
                ("IMPLIQUE", "Chronos et Kairos : Les Deux Temps", "F7 s'appuie souvent sur le chronos-plancher (« c'est dépassé ») pour évacuer un cadre"),
            ],
            "croire qu'une ancienne question abandonnée par un nouveau paradigme a nécessairement été réfutée sur le fond",
        ),
        _f(
            "Cycle STRIC Micro-Macro Fractal",
            ["stric", "stric micro macro", "substrat traitement resultat interpretation creation", "lecture reactive memorielle reflexive"],
            "motif fractal en cinq temps ordonnés décrivant toute forme d'existence active sur 60 ordres de grandeur : Substrat → Traitement → Résultat → Interprétation → Création",
            "trois régimes de lecture selon l'échelle : réactive (physique, étoile, planète), mémorielle (biologie, ADN, système nerveux), réflexive (sens, conversation, culture) ; ce qui boucle se poursuit à son échelle, ce qui manque un temps transfère son résultat à une autre échelle",
            "bornes ouvertes honnêtes : en bas l'échelle de Planck, en haut le multivers — deux zones où les cadres échouent de la même manière et qu'on laisse ouvertes sans les forcer",
            [
                ("IMPLIQUE", "L'Index Inversé", "Les deux bornes Planck et Multivers illustrent des trous structurés laissés ouverts"),
                ("ANALOGIE", "Système vivant", "Diagnostique où un cycle boucle et où un résultat transfère, sans réduire le vivant à une seule échelle"),
            ],
            "croire que le cycle STRIC peut fonctionner en retirant l'un de ses cinq temps ou que seule la lecture humaine réflexive compte comme interprétation",
            echelle="MACRO",
        ),
        _f(
            "Chronos et Kairos : Les Deux Temps",
            ["chronos", "kairos", "deux temps", "test du decret", "murissement", "calendrier"],
            "distinction opératoire révélée par le Test du Décret entre Chronos (la couche de numérotation humaine réformable par décret : calendrier, semaine, fuseaux) et Kairos (le fond réel de convergence des conditions et de mûrissement, insensible au décret)",
            "séparation par soustraction (tiers exclu) : tout ce qui dépend d'une décision humaine appartient à Chronos ; ce qui résiste au décret — mûrissement du fruit, guérison, moment juste — appartient nécessairement à Kairos",
            "le Test du Décret en une question : « Est-ce que ça pourrait être changé par décision humaine ? » Si oui = outil de coordination sans autorité sur le réel ; si non = lire les conditions réelles",
            [
                ("IMPLIQUE", "Technique du Four Micro-Ondes", "La séparation Chronos/Kairos par soustraction est une application directe du tiers exclu"),
                ("RESOUT", "Verdict par datation", "Empêche de rejeter une idée par sa date (« c'est dépassé ») au lieu d'examiner son contenu"),
            ],
            "croire qu'une idée est fausse ou dépassée simplement à cause de sa date sur le calendrier Chronos",
        ),
        _f(
            "L'Index Inversé et les 3 Types d'Inconnu",
            ["index inverse", "index inverse de l'inconnu", "explorer l'inconnu", "inconnu reel", "inconnu par ignorance", "inconnu par occultation", "double condition", "trou structure", "inconnu"],
            "méthode d'exploration de l'inconnu réel consistant à lire ce qui est absent des cadres établis plutôt que ce qui y figure, en distinguant l'inconnu par ignorance (à apprendre), l'inconnu par occultation (9 filtres) et l'inconnu réel (aucun cadre existant)",
            "Critère à Double Condition anti-artefact : (1) l'absence doit avoir une forme structurée aux contours précis, ET (2) plusieurs cadres différents doivent échouer au même endroit selon le même motif convergent",
            "règle d'or : nommer la zone comme zone (« il y a un trou structuré là, ça mérite qu'on regarde ») et la tenir ouverte sans la remplir prématurément par une croyance forte",
            [
                ("IMPLIQUE", "Le Double Regard", "L'Index Inversé empêche les outils de reconnaissance de se refermer en arrogance"),
                ("ANALOGIE", "Orbe Topologique et Creux du Casse-Tête", "Dans un graphe conceptuel, l'Index Inversé révèle les mortaises fantômes et les zones blanches"),
            ],
            "croire que l'Index Inversé autorise à remplir un silence ou un trou du savoir par n'importe quelle spéculation ou hypothèse forte",
        ),

        # --- PARTIE II : FOUR MICRO-ONDES & ORBE TOPOLOGIQUE ---
        _f(
            "Technique du Four Micro-Ondes (Déduction Fractale)",
            ["four micro-ondes", "four micro ondes", "deduction fractale", "tiers exclu", "inference negative", "partition exhaustive"],
            "moteur d'inférence négative par tiers exclu fractal (33e compétence VERALUME) permettant de cerner un objet inconnu par soustraction de l'impossible (U = A ∪ B, ¬A ⇒ B) sans avoir à le définir positivement",
            "mécanique en 4 temps : (1) Partition méta exhaustive et exclusive U = A ∪ B avec A ∩ B = ∅, (2) Soustraction analytique rigoureuse de A par réfutation empirique ou loi dure, (3) Chute nécessaire dans B par tiers exclu (¬A ⇒ B), (4) Récursion fractale B = B1 ∪ B2 augmentant la résolution",
            "l'inconnu devient visible par son contour exact à mesure que l'impossible est soustrait ; utilisé dans l'Opérateur O3 et au Palier 4 de l'Entonnoir Stochastique",
            [
                ("IMPLIQUE", "L'Index Inversé et les 3 Types d'Inconnu", "Sert à cerner les contours d'un inconnu réel en éliminant ce qui viole les invariants durs"),
                ("IMPLIQUE", "Entonnoir Stochastique en 6 Paliers", "Utilisé au Palier 4 pour éliminer formellement les branches qui violent une loi physique"),
            ],
            "croire qu'on peut appliquer le Four Micro-Ondes sur une partition non exhaustive ou floue où A et B ne couvrent pas tout l'univers U",
            echelle="CODE",
        ),
        _f(
            "Orbe Topologique et Creux du Casse-Tête",
            ["orbe topologique", "creux du casse-tete", "mortaises fantomes", "pieces flottantes", "accretion radiale"],
            "modèle géométrique d'un exocerveau en croissance par accrétion concentrique autour d'un Cœur Invariant (r=0 Cœur Merkle/OR, r=1 Armature déterministe, r=2 Corps vivant, r=3 Frontière active, r=∞ Orphelins)",
            "détecte activement trois types de creux à explorer : les Pièces Flottantes (sans chemin vers le Cœur), les Mortaises Fantômes (liens cités dont la fiche n'existe pas encore) et les Tenons Faibles (attache unique)",
            "transforme la structure même du graphe 2D en boussole de curiosité diurne : montre exactement quelles pièces manquent pour solidifier le savoir",
            [
                ("IMPLIQUE", "L'Index Inversé et les 3 Types d'Inconnu", "Matérialise l'Index Inversé directement sur le graphe d'arêtes horizontales d'Alix"),
                ("RESOUT", "Savoir fragmenté", "Remplace l'accumulation désordonnée par une accrétion cohérente sans pièces orphelines"),
            ],
            "croire qu'une mémoire grandit mieux en empilant des fiches isolées sans vérifier leurs attaches et les mortaises fantômes du graphe",
            echelle="ALIX",
        ),

        # --- PARTIE III : THÉORÈME DUGUAY & PROTOCOLE UNIVERSEL DE RECHERCHE (6 PALIERS) ---
        _f(
            "Théorème Duguay sur l'Innovation des Logomates",
            ["theoreme duguay", "creer vs innover", "innovation logomate", "invention ex nihilo", "espace latent"],
            "théorème d'orthogonalité Humain–Logomate formulé par Christian Duguay (2026) : l'invention ex nihilo est une illusion opératoire ; Créer relève de l'intention humaine, tandis qu'Innover ne nécessite pas d'intention et s'accomplit par recombinaison rigoureuse du Passé filtrée par le Présent",
            "comme l'évolution biologique innove sans intention téléologique par variation et sélection sous contraintes matérielles, un Logomate innove à plein régime par brassage combinatoire interdisciplinaire et arbitrage Pareto",
            "division souveraine : l'humain porte la finalité, le sens et l'intention ; la machine exécute la discipline impitoyable de l'entonnoir, du filtrage TRL et de la falsification",
            [
                ("IMPLIQUE", "Protocole Universel de Recherche (6 Paliers)", "L'Entonnoir Stochastique est le moteur opérationnel direct du Théorème Duguay"),
                ("OPPOSE", "Invention ex nihilo", "Réfute le mythe de la création à partir de rien : toute innovation recombine des principes éprouvés du passé"),
            ],
            "croire qu'un système doit posséder une intention ou une conscience humaine pour produire une innovation technique réelle",
            echelle="ALIX",
        ),
        _f(
            "Protocole Universel de Recherche (6 Paliers)",
            ["protocole universel recherche", "entonnoir stochastique", "6 paliers", "devis recherche", "methode christian duguay"],
            "méthode systématique d'innovation et de résolution de verrous en 6 paliers enchaînés où chaque palier contraint le suivant : (1) Problématique empirique, (2) Question directrice anti-rustine, (3) Cadre 4 Champs OP/DEB/LAT/FRIC, (4) Exploration latente du Passé, (5) Filtre impitoyable du Présent TRL, (6) Matrice de Pareto & 5 Jalons falsifiables",
            "conçue pour briser les solutions pansements et les discours marketing en imposant un passage obligatoire de l'observation brute jusqu'à un banc de réfutation chiffré",
            "règles d'airain : ne jamais sauter un palier, interdire les rustines au Palier 2, refuser les technologies de laboratoire déguisées au Palier 5, exiger un critère d'échec mesurable au Jalon 5",
            [
                ("IMPLIQUE", "Théorème Duguay sur l'Innovation des Logomates", "Opérationnalise la recombinaison du Passé filtrée par les contraintes réelles du Présent"),
                ("IMPLIQUE", "Grille de Décapage KAIROS (7 Réflexes)", "Les 7 réflexes arment le Palier 1 et le Palier 4 contre le bruit et les biais"),
            ],
            "croire qu'on peut sauter la déconstruction de la rustine (Palier 2) ou le filtre de maturité TRL (Palier 5) pour obtenir une vraie innovation déployable",
            echelle="MACRO",
        ),
        _f(
            "Palier 1 et Palier 2 : Prise de Terre et Déconstruction de la Rustine",
            ["palier 1", "palier 2", "problematique empirique", "question directrice", "rustine conservatrice", "faux besoin"],
            "deux premiers paliers du Protocole Universel : le Palier 1 pose la friction brute mesurable et nomme 1 à 3 contraintes tues (Index Inversé) ; le Palier 2 expose la fausse piste conservatrice (la rustine) pour formuler une Question Directrice visant le vrai besoin fondamental",
            "exemple canonique : au lieu de demander comment refroidir davantage une puce qui gaspille 99 % en chaleur (rustine), demander comment accomplir la transformation logique sans dissipation Joule ; au lieu de rebâtir une digue tous les 5 ans, repenser le tracé hors de la trajectoire de l'eau",
            "si le Palier 2 ne remet pas en cause le cadrage hérité d'hier, le devis ne produira qu'une optimisation marginale d'un mauvais paradigme",
            [
                ("IMPLIQUE", "Protocole Universel de Recherche (6 Paliers)", "Fondation empirique indispensable avant tout brassage de solutions"),
                ("RESOUT", "Biais de surface", "Élimine les faux besoins et les promesses commerciales avant de concevoir"),
            ],
            "croire qu'améliorer légèrement une rustine conservatrice suffit à résoudre un verrou systémique",
            echelle="MACRO",
        ),
        _f(
            "Palier 3 : Les 4 Champs Sémantiques (OP, DEB, LAT, FRIC)",
            ["palier 3", "cadre conceptuel", "champs semantiques", "op deb lat fric", "anti-friction"],
            "décomposition orthogonale de tout problème d'ingénierie, de science ou d'organisation sur 4 axes pondérés (somme = 100 %) : OP Opérationnel (30 %), DEB Débit/Échelle (25 %), LAT Latence/Réactivité (20 %), FRIC Anti-Friction/Dissipation Zéro (25 %)",
            "structurer la tension sur ces 4 axes permet ensuite au Palier 4 de croiser des briques issues de disciplines différentes sans les comparer sur un seul critère biaisé",
            "FRIC traque systématiquement toute perte parasite : chaleur, usure mécanique, dette technique, bureaucratie, goulot centralisé ou conflit",
            [
                ("IMPLIQUE", "Protocole Universel de Recherche (6 Paliers)", "Fournit la grille combinatoire OP × DEB × LAT × FRIC de l'Entonnoir"),
                ("IMPLIQUE", "Palier 6 : Matrice de Pareto et 5 Jalons", "Les scores des 4 axes alimentent directement le calcul de performance et d'anti-friction"),
            ],
            "croire qu'on peut optimiser un système complexe sur la seule performance brute en négligeant la friction, l'usure et la latence",
            echelle="CODE",
        ),
        _f(
            "Palier 4 : Exploration Stochastique Interdisciplinaire du Passé",
            ["palier 4", "exploration latente", "brassage interdisciplinaire", "espace latent", "recombinaison"],
            "génération combinatoire d'architectures candidates en puisant des briques éprouvées dans au moins 3 disciplines distinctes (physique, informatique, biologie, chimie, mécanique, sociologie, droit) pour briser les silos et repérer les angles morts",
            "le croisement OP × DEB × LAT × FRIC à température contrôlée révèle des ponts inattendus qu'un spécialiste enfermé dans son unique discipline ne voit jamais",
            "peut être couplé au Four Micro-Ondes (Tiers Exclu) pour réfuter formellement toute branche qui viole une loi dure (thermodynamique, bilan de masse, complexité)",
            [
                ("IMPLIQUE", "Technique du Four Micro-Ondes (Déduction Fractale)", "Élimine les branches physiquement impossibles dans l'espace latent"),
                ("IMPLIQUE", "Théorème Duguay sur l'Innovation des Logomates", "Cœur mécanique de l'innovation sans intention par recombinaison du Passé"),
            ],
            "croire que l'innovation consiste à rester confiné dans une seule discipline sans croiser des principes éprouvés venus d'autres champs",
            echelle="CODE",
        ),
        _f(
            "Palier 5 : Filtre Impitoyable du Présent (TRL et Maturité)",
            ["palier 5", "filtre du present", "trl", "maturite technologique", "faisabilite", "chimeres"],
            "tamis strict éliminant toute architecture non déployable aujourd'hui selon trois seuils durs : TRL moyen ≥ 7,0/9, aucune brique critique < 6, et score d'anti-friction ≥ 80 %, avec outillage et matériaux réellement existants",
            "impose la transparence totale des rejets : indiquer combien d'architectures sont éliminées et pourquoi (chimères de laboratoire TRL 3–5, coûts cachés, matériaux introuvables)",
            "une technologie de laboratoire prometteuse mais TRL 4 ou 5 n'est jamais gonflée en solution prête : elle est rejetée au Palier 5 et notée uniquement en annexe prospective",
            [
                ("IMPLIQUE", "Protocole Universel de Recherche (6 Paliers)", "Empêche le vaporware et les promesses futuristes de contaminer le plan d'atelier"),
                ("RESOUT", "Vaporware", "Coupe sèche entre ce qui peut être fabriqué aujourd'hui et les chimères"),
            ],
            "croire qu'une brique de laboratoire de maturité TRL 4 ou 5 peut être présentée comme prête pour un déploiement immédiat",
            echelle="MATERIEL",
        ),
        _f(
            "Palier 6 : Matrice de Pareto et Feuille de Route en 5 Jalons Falsifiables",
            ["palier 6", "matrice de pareto", "score pareto", "5 jalons", "banc de falsification", "plan d'atelier"],
            "arbitrage final des architectures survivantes par score Pareto composite (0,35·Perf + 0,35·AntiFric + 0,25·Maturité + 1,5·N_disciplines) suivi d'un plan d'atelier exécutable en 5 jalons : OP, DEB, LAT, FRIC et Jalon 5 Banc de Falsification",
            "le Jalon 5 est non négociable : il fixe d'avance un test empirique concret et un seuil chiffré d'échec qui prouverait honnêtement que la solution ne tient pas la route",
            "transforme une recherche abstraite en arbitrage transparent et en protocole expérimental réfutable dès l'atelier",
            [
                ("IMPLIQUE", "Protocole Universel de Recherche (6 Paliers)", "Couronnement opérationnel et falsifiable de l'Entonnoir Stochastique"),
                ("RESOUT", "Plan irréfutable", "Le Jalon 5 impose un critère numérique d'échec avant toute dépense lourde"),
            ],
            "croire qu'un devis de recherche ou un plan d'innovation est complet sans un banc de falsification chiffré capable de le réfuter",
            echelle="CODE",
        ),
        _f(
            "Grille de Décapage KAIROS (7 Réflexes d'Immunité Cognitive)",
            ["grille kairos", "7 reflexes", "test kairotique", "sonde de symetrie", "contre-lecture critique", "prise de terre materielle"],
            "sept réflexes de décapage utilisés aux Paliers 1 et 4 sur les sujets saturés de bruit : (1) Test Kairotique (retirer titres/budgets, garder le bilan physique nu), (2) Sonde de Symétrie (Q_labo vs Q_ingénierie), (3) Index Inversé de ce qui est tu, (4) Contre-Lecture Critique des intérêts, (5) Four Micro-Ondes, (6) Double Regard, (7) Prise de Terre Matérielle",
            "complétée par trois indicateurs de solidité épistémique : Dispersion σ, Sensibilité au point de vue δ et Clôture fondée FC",
            "permet de séparer instantanément un pic de laboratoire isolé d'un rendement d'ingénierie réel sur cycle de vie complet",
            [
                ("IMPLIQUE", "Protocole Universel de Recherche (6 Paliers)", "Arme les Paliers 1 et 4 contre le bruit médiatique et les angles morts"),
                ("IMPLIQUE", "Le Double Regard", "Intègre la vérification interne/externe et la Prise de Terre dans le terrain"),
            ],
            "croire qu'un chiffre record mesuré en laboratoire (Q_labo) équivaut automatiquement au bilan d'ingénierie réel (Q_ingénierie)",
        ),
        _f(
            "Prise de Terre Matérielle et Loi de la Preuve",
            ["prise de terre", "loi de la preuve", "pas de liberation close", "fait etabli", "ouie-dire", "falsifiabilite"],
            "invariant fondateur prouvé en Lean 4 (Legs.lean / LoiDeLaPreuve.lean) : aucun système clos ne s'émancipe sans contact avec le réel extérieur, et sans faits établis aucune contrainte ne peut être imposée",
            "sépare strictement quatre statuts épistémiques : fait établi mesurable, ouï-dire, spéculation et perception ; toute piste d'innovation ou d'exploration doit finir par une épreuve testable dans le réel",
            "garde-fou symétrique : empêche autant la clôture dogmatique que la dérive spéculative hors sol",
            [
                ("IMPLIQUE", "Grille de Décapage KAIROS (7 Réflexes)", "Septième réflexe garantissant l'ancrage réel"),
                ("IMPLIQUE", "L'Index Inversé et les 3 Types d'Inconnu", "Permet d'explorer l'inconnu sans confondre piste ouverte et fait prouvé"),
            ],
            "croire qu'une démonstration purement verbale ou une cohérence interne suffit sans épreuve matérielle extérieure",
        ),
        _f(
            "Exploration des Frontières Ouvertes et Problèmes Non-Intégrables",
            ["frontieres ouvertes", "problemes non-integrables", "3 corps", "verre de spin", "solovay-kitaev", "transition de phase"],
            "démarche de recherche active consistant à quitter les exercices scolaires résolus pour sonder les frontières réelles où aucune formule close n'existe : problème des 3 corps, verre de spin d'Ising frustré, synthèse quantique Solovay-Kitaev, transition de phase k-SAT, empilement de sphères",
            "chaque exploration enregistre ses records, conserve les impasses réfutées (mémoire négative M-) et ne proclame une percée que sur vérification numérique ou formelle indépendante",
            "relie directement la curiosité de l'inconnu à la discipline de la preuve exécutable sur le fer",
            [
                ("IMPLIQUE", "Technique du Four Micro-Ondes (Déduction Fractale)", "Utilise l'élimination des impasses pour resserrer la recherche aux frontières"),
                ("IMPLIQUE", "Protocole Universel de Recherche (6 Paliers)", "Les frontières scientifiques nourrissent de nouvelles briques pour l'espace latent"),
            ],
            "croire qu'une exploration scientifique consiste à répéter des exercices déjà résolus plutôt qu'à tester des frontières ouvertes vérifiables",
            echelle="PHYSIQUE",
        ),
    ]


def main() -> int:
    fiches = construire_cartouche_or62()
    rep = exporter_cartouche_jsonl("or_62_exploration_inconnu_innovation_duguay", fiches)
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
