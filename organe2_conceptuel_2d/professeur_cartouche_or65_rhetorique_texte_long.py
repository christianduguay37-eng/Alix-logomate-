#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Professeur — Cartouche OR 65 : Rhétorique Critique, Cadrage Implicite & Analyse de Texte Long.

Scelle 20 fiches `OR` curatées + 20 pièges `M-` dans `cartouches_or/or_65_rhetorique_texte_long.jsonl`
et les grave directement dans le substrat 1M (`memoire/`).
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
        provenance="CARTOUCHE_OR/or_65_rhetorique_texte_long",
        validations_reelles=3,
    )


def construire_cartouche_or65() -> List[FicheConcept2D]:
    return [
        _f(
            "Biais de survie et sélection d'échantillon",
            ["biais de survie", "biais de selection", "survivorship bias", "abandons exclus", "ecoles pilotes", "echantillon volontaire"],
            "distorsion statistique majeure survenant lorsqu'on évalue une moyenne ou un succès uniquement sur les éléments qui ont survécu, terminé ou se sont portés volontaires, en excluant les échecs et abandons",
            "si les élèves en difficulté abandonnent en cours de trimestre, la moyenne de ceux qui terminent monte mécaniquement même si aucune pédagogie n'a progressé",
            "toujours vérifier le taux d'attrition et demander ce qu'il est advenu des cas exclus, non-répondants ou sortis avant la fin",
            [("IMPLIQUE", "Méthode scientifique et groupe témoin", "Un groupe complet suivi du début à la fin (intention de traiter) neutralise le biais de survie")],
            "croire qu'une hausse de moyenne mesurée uniquement chez ceux qui ont terminé un programme prouve l'efficacité du programme",
        ),
        _f(
            "Source juge et partie et auto-déclaration",
            ["source juge et partie", "auto-declaration", "conflit d'interets", "evaluation independante", "polyphonie"],
            "situation où l'acteur qui a instauré ou qui vend une mesure est lui-même la source qui certifie son succès ou son acceptation (« les directions affirment qu'aucun élève n'a contesté »)",
            "une autorité hiérarchique a un incitatif direct à minimiser les critiques, et les personnes subordonnées hésitent souvent à contester ouvertement",
            "ne jamais traiter une auto-évaluation comme un fait nu : exiger une enquête anonyme ou un audit externe indépendant",
            [("IMPLIQUE", "Polyphonie et attribution des sources", "Encapsuler systématiquement la déclaration dans son référentiel Source")],
            "croire que l'absence de plainte rapportée par l'autorité qui applique un règlement prouve l'adhésion unanime des personnes visées",
        ),
        _f(
            "Glissement de périmètre et extrapolation abusive",
            ["glissement de perimetre", "extrapolation abusive", "validite externe", "pilote vers general", "souris vers humain"],
            "saut logique illégal consistant à transférer directement un résultat observé sur un périmètre étroit (sites pilotes, adolescents, souris, autre pays) à une population ou un contexte tout différent (cégeps, universités, adultes)",
            "une règle adaptée à des jeunes encadrés dans un projet pilote volontaire peut échouer ou nuire lorsqu'on la généralise de force à des adultes autonomes",
            "vérifier la validité externe : population cible, âge, autonomie, contraintes matérielles et cadre culturel",
            [("IMPLIQUE", "Arbitrage multi-sources par périmètre", "Deux observations sur des périmètres différents ne se contredisent pas et ne se transfèrent pas automatiquement")],
            "croire qu'un résultat positif dans un petit groupe pilote garantit le même effet quand on généralise la mesure à toute la population",
        ),
        _f(
            "Glissement de variable et confusion de mécanisme",
            ["glissement de variable", "confusion de mecanisme", "amalgame causal", "hors sujet subtil", "variable cible"],
            "procédé consistant à coller ensemble deux constats vrais mais portant sur des variables différentes (ex. notes de maths en classe et temps total d'écran influençant le sommeil à la maison) pour justifier une mesure qui n'agit que sur l'une des deux",
            "interdire un téléphone en classe ne prouve pas que le temps d'écran le soir avant de dormir diminue",
            "tracer explicitement la chaîne causale : la mesure proposée agit-elle directement sur la variable problématique invoquée ?",
            [("IMPLIQUE", "Causalité multi-sauts", "Chaque maillon entre l'action et l'effet visé doit être démontré séparément")],
            "croire que juxtaposer deux statistiques liées au même thème général prouve que la mesure proposée résout les deux problèmes",
        ),
        _f(
            "Guillotine de Hume (fait vers obligation)",
            ["guillotine de hume", "est vers doit", "obs vers norm", "jugement de valeur", "premisse normative"],
            "principe épistémologique selon lequel on ne peut jamais déduire logiquement une prescription (« il faut », « il devient donc urgent de ») uniquement à partir de faits observés sans déclarer explicitement une prémisse de valeur et peser les arbitrages",
            "un même fait mesuré peut justifier des politiques opposées selon les priorités choisies (sécurité, liberté, coût, équité)",
            "repérer les connecteurs conclusifs (« donc », « par conséquent ») qui font passer subrepticement d'une observation (`OBS`) à un ordre (`NORM`)",
            [("IMPLIQUE", "Cinq strates épistémiques", "Séparer strictement OBS, DEF, MEC, EXT et NORM rend visible toute guillotine de Hume")],
            "croire qu'une donnée statistique seule dicte automatiquement une seule décision politique ou morale évidente",
        ),
        _f(
            "Faux dilemme et polarisation binaire",
            ["faux dilemme", "polarisation binaire", "soit soit", "tiers exclu abusif", "options occultees"],
            "sophisme rhétorique enfermant le débat dans exactement deux choix extrêmes (« soit vous soutenez cette loi, soit vous voulez le chaos ») alors qu'il existe des solutions graduées, hybrides ou tierces",
            "la polarisation force un choix émotionnel rapide en rendant invisibles les compromis mesurés et les expérimentations ciblées",
            "dès qu'un texte affirme « il n'y a que deux choix », formuler immédiatement au moins une troisième voie concrète",
            [("IMPLIQUE", "Syllogisme disjonctif et élimination d'options", "Une disjonction ne permet l'élimination que si l'ensemble des cas est réellement exhaustif")],
            "croire que rejeter une proposition radicale oblige automatiquement à accepter son extrême opposé",
        ),
        _f(
            "Appel à la peur et catastrophisme non chiffré",
            ["appel a la peur", "catastrophisme", "argumentum ad metum", "scenario extreme", "probabilite absente"],
            "tactique persuasive remplaçant l'analyse des risques par l'évocation d'un scénario apocalyptique (« sinon ce sera l'effondrement / le chaos ») sans jamais chiffrer sa probabilité ni les mécanismes de freinage",
            "la peur court-circuite l'évaluation rationnelle des coûts et bénéfices et pousse à accepter des mesures disproportionnées",
            "ramener le catastrophisme à des grandeurs mesurables : probabilité estimée, délai, intensité et options intermédiaires",
            [("IMPLIQUE", "Pente glissante", "L'appel à la peur s'appuie souvent sur une chaîne de conséquences dramatiques non prouvées")],
            "croire que plus une conséquence évoquée est effrayante, plus elle est probable ou plus la mesure proposée est justifiée",
        ),
        _f(
            "Cadrage émotionnel et lexique chargé",
            ["cadrage emotionnel", "mots charges", "framing", "langage evaluatif", "neutralisation lexicale"],
            "orientation implicite du jugement du lecteur par le choix d'adjectifs ou de verbes fortement connotés (« scandaleux », « miraculeux », « catastrophique », « régime » vs « gouvernement ») au lieu de termes descriptifs neutres",
            "deux articles rapportant exactement les mêmes faits produisent deux conclusions opposées par le seul choix de leur cadrage lexical",
            "test de neutralisation : remplacer les mots chargés par des termes descriptifs neutres et vérifier ce qu'il reste de l'argument factuel",
            [("IMPLIQUE", "Analyse du discours", "Distinguer le contenu propositionnel factuel de la charge affective ajoutée")],
            "croire que les adjectifs émotionnels d'un article font partie des faits objectifs observés",
        ),
        _f(
            "Autorité vague et source anonyme",
            ["autorite vague", "source anonyme", "des etudes montrent", "tout le monde sait", "experts non nommes"],
            "invocation d'un prestige scientifique ou consensuel sans aucune référence vérifiable (« des études montrent », « de nombreux experts s'accordent », « tout le monde sait que »)",
            "sans auteur, date, revue, échantillon ni protocole, le lecteur ne peut ni vérifier l'étude ni repérer ses limites ou conflits d'intérêts",
            "exiger les 4 coordonnées d'une source sérieuse : qui, quand, sur quel échantillon, et avec quelle méthode",
            [("IMPLIQUE", "Traçabilité et provenance", "Une affirmation sans provenance vérifiable ne peut jamais accéder au statut de fait établi")],
            "croire que la formule « des études montrent » garantit à elle seule la solidité scientifique d'une affirmation",
        ),
        _f(
            "Dénominateur manquant et piège des points ou pourcentages",
            ["denominateur manquant", "pourcentage sans n", "ligne de base", "effet absolu vs relatif", "taux"],
            "omission de la taille d'échantillon N, de l'échelle de mesure (points sur 20 ou sur 100 ?) ou du taux de base, permettant de faire paraître spectaculaire une variation minuscule ou bruitée",
            "une hausse relative de +100 % peut simplement signifier passer de 1 cas à 2 cas sur 100 000 personnes",
            "convertir systématiquement tout pourcentage ou écart en points vers le nombre absolu, la base de départ et le dénominateur complet",
            [("IMPLIQUE", "Statistiques de base et taux de base", "Sans dénominateur et sans taux de base, un chiffre relatif est ininterprétable")],
            "croire qu'une hausse de 50 % indique toujours un phénomène massif indépendamment de la base de départ",
        ),
        _f(
            "Fenêtre temporelle tronquée (Cherry-picking temporel)",
            ["fenetre temporelle tronquee", "cherry picking", "point de depart choisi", "tendance historique", "bruit"],
            "sélection opportuniste de la date de début ou de fin d'une courbe (« depuis mars… ») pour donner l'illusion d'une hausse ou d'une baisse alors que la tendance longue raconte l'inverse",
            "en choisissant un creux temporaire comme point de départ, même une simple remontée à la normale ressemble à une croissance explosive",
            "toujours demander la série historique sur plusieurs cycles avant et après l'événement invoqué",
            [("IMPLIQUE", "Corrélation post hoc", "Une variation observée depuis une date choisie peut refléter un retour à la moyenne ou un cycle saisonnier")],
            "croire qu'une évolution mesurée depuis une date arbitraire suffit à prouver un changement de tendance durable",
        ),
        _f(
            "Critère de succès non falsifiable",
            ["critere non falsifiable", "falsifiabilite", "popper", "objectif vague", "seuil d'echec"],
            "formulation d'un objectif ou d'une théorie si vague ou absolue (« garantir la sécurité », « éradiquer l'échec scolaire », « améliorer le bien-être ») qu'aucune mesure concrète ne permettrait de constater son échec",
            "un projet sans critère d'échec défini à l'avance est protégé de toute reddition de comptes",
            "exiger avant toute action un indicateur mesurable, un horizon temporel et le seuil précis qui déclenchera l'arrêt ou la révision",
            [("IMPLIQUE", "Réfutation poppérienne", "Une thèse n'est testable que si l'on sait décrire l'observation qui la casserait")],
            "croire qu'un objectif formulé en grands principes généraux est plus ambitieux et plus rigoureux qu'un seuil mesurable",
        ),
        _f(
            "Architecture d'un texte long multi-paragraphes",
            ["texte long", "fil argumentatif", "structure multi-paragraphes", "these globale", "coherence discursive"],
            "lecture macroscopique d'un article, rapport ou essai en plusieurs paragraphes : repérer le rôle de chaque section (cadrage/problème, constats OBS, mécanisme MEC, objections/concessions, conclusion NORM) et vérifier si la conclusion suit vraiment les prémisses",
            "dans un texte long, le glissement logique se cache souvent entre le paragraphe 2 (constat prudent) et le paragraphe 5 (conclusion catégorique)",
            "résumer chaque paragraphe par sa strate dominante puis comparer directement le début et la fin du document",
            [("IMPLIQUE", "Synthèse fidèle et règles du résumé sans déformation", "La cohérence entre paragraphes se teste en juxtaposant prémisses et conclusion finale")],
            "croire qu'il suffit de lire le titre et la conclusion d'un long article pour en connaître la solidité logique",
        ),
        _f(
            "Variable figée et naturalisation d'un choix",
            ["variable figee", "naturalisation", "inevitable", "indispensable", "degres de liberte"],
            "artifice discursif présentant un choix politique, économique ou technique modifiable comme une loi physique immuable (« des ajustements indispensables », « il n'y a pas d'alternative », « c'est inévitable »)",
            "qualifier un paramètre d'« inévitable » interdit de discuter des autres réglages possibles et masque qui choisit ce paramètre",
            "remplacer mentalement « inévitable » par « choisi selon telle priorité » pour faire réapparaître les leviers d'action",
            [("IMPLIQUE", "Guillotine de Hume (fait vers obligation)", "Camoufle une norme déguisée en nécessité matérielle")],
            "croire que tout ce qu'un texte présente comme indispensable ou inévitable est une contrainte naturelle sans alternative",
        ),
        _f(
            "Erreur écologique et erreur de composition",
            ["erreur ecologique", "erreur de composition", "glissement d'echelle", "macro vers micro", "micro vers macro"],
            "deux fautes symétriques d'échelle : conclure sur un individu à partir d'une moyenne de groupe (erreur écologique : macro → micro), ou conclure sur l'ensemble d'un système à partir d'un seul cas individuel (erreur de composition : micro → macro)",
            "ce qui est avantageux pour un acteur isolé (ex. tout le monde se lève au stade pour mieux voir) peut devenir nul ou nuisible si tout le groupe fait pareil",
            "vérifier que le niveau d'observation (individu, quartier, pays) correspond bien au niveau de la conclusion",
            [("IMPLIQUE", "Glissement de quantificateur et confusion logique", "Empêche de confondre propriété moyenne et propriété individuelle")],
            "croire que la moyenne statistique d'un groupe s'applique automatiquement à chaque membre individuel de ce groupe",
        ),
        _f(
            "Homme de paille subtil et reformulation biaisée",
            ["homme de paille", "caricature argumentative", "principe de charite", "reformulation biaisee", "strawman"],
            "déformation discrète de la thèse adverse lors d'une reformulation (« donc selon toi il faudrait tout interdire / laisser faire n'importe quoi ») afin d'attaquer une version affaiblie plus facile à démolir",
            "plus la caricature est subtile (un seul quantificateur durci : « parfois » changé en « toujours »), plus elle passe inaperçue dans un débat",
            "appliquer le principe de charité : l'auteur critiqué reconnaîtrait-il sa propre position dans la reformulation ?",
            [("IMPLIQUE", "Synthèse fidèle et règles du résumé sans déformation", "L'antidote de l'homme de paille est la fidélité stricte aux 4 invariants")],
            "croire qu'une critique qui commence par « donc si je comprends bien vous dites que… » résume fidèlement la position adverse",
        ),
        _f(
            "Présupposé caché dans une question orientée",
            ["presuppose cache", "question orientee", "question piegee", "loaded question", "implicite"],
            "affirmation non prouvée enfouie dans la formulation même d'une question (« pourquoi cette réforme a-t-elle échoué ? », « avez-vous cessé de manipuler les chiffres ? ») de sorte que répondre « oui » ou « non » valide le présupposé",
            "répondre directement à une question chargée fait accepter implicitement une prémisse qui n'a jamais été établie",
            "déplier d'abord le présupposé (« avant de répondre sur la cause, vérifions si le fait présupposé est réel »)",
            [("IMPLIQUE", "Table de Karttunen et factifs", "Les verbes factifs et aspectuels (cesser, regretter, savoir) injectent des présupposés résistants à la négation")],
            "croire qu'il faut toujours répondre directement par oui ou par non à une question fermée sans vérifier ses présupposés",
        ),
        _f(
            "Arbitrage multi-sources en 4 classes",
            ["arbitrage multi-sources", "equivocation", "decalage de perimetre", "conflit d'objectif", "contradiction factuelle pure"],
            "méthode rigoureuse pour résoudre un désaccord entre deux documents au lieu de crier au conflit : 1) Équivocation (définitions différentes), 2) Décalage de périmètre (lieu/date/espèce différents), 3) Conflit d'objectif (priorités différentes), 4) Contradiction factuelle pure",
            "la majorité des polémiques publiques relèvent des 3 premières catégories plutôt que d'une contradiction factuelle pure",
            "ne conclure qu'une source ment ou se trompe qu'après avoir vérifié l'identité de définition, de périmètre et d'objectif",
            [("IMPLIQUE", "Glissement de périmètre et extrapolation abusive", "Distingue l'incompatibilité vraie du simple changement de cadre")],
            "croire que lorsque deux études donnent deux chiffres différents sur un même thème, l'une des deux est forcément fausse",
        ),
        _f(
            "Principe du contre-exemple minimal (Falsification)",
            ["contre-exemple minimal", "falsification", "refutation", "cas rupteur", "test critique"],
            "construction systématique du plus petit fait observable qui suffirait à invalider une thèse générale (« pour casser TOUT(A) → B, un seul cas vérifié où A=+1 et B=-1 dans le même périmètre suffit »)",
            "chercher uniquement des exemples qui confirment une thèse (biais de confirmation) ne prouve presque rien ; un seul contre-exemple propre force à réviser la règle",
            "formuler le test de rupture avant d'adhérer à une conclusion : quelles données me feraient changer d'avis ?",
            [("IMPLIQUE", "Critère de succès non falsifiable", "Permet de distinguer une hypothèse scientifique d'un slogan invérifiable")],
            "croire qu'accumuler des anecdotes positives prouve une règle universelle sans jamais chercher de contre-exemple",
        ),
        _f(
            "Écoute critique sans cynisme (Équilibre Niveau 5)",
            ["esprit critique equilibre", "charite interpretative", "rigueur sans cynisme", "niveau 5 litteratie", "calibration"],
            "posture intellectuelle mature combinant exigence de preuve et honnêteté envers le texte : relever les biais réels sans rejeter en bloc un texte entier à cause d'une imperfection mineure",
            "le cynisme systématique (« tout est biaisé donc rien n'est vrai ») est aussi aveugle que la crédulité naïve",
            "séparer dans chaque document ce qui est solidement établi, ce qui reste incertain et ce qui est réellement fallacieux",
            [("IMPLIQUE", "Architecture d'un texte long multi-paragraphes", "Finalité réelle de l'analyse de discours : comprendre juste, pas détruire par réflexe")],
            "croire que repérer un biais rhétorique dans un texte prouve automatiquement que sa conclusion factuelle est fausse",
        ),
    ]


def main() -> int:
    fiches = construire_cartouche_or65()
    rep = exporter_cartouche_jsonl("or_65_rhetorique_texte_long", fiches)
    print(f"[OR 65] Cartouche scellée : {rep['cartouche']} | valides={rep['valides']} | rejetees={len(rep['rejetees'])} | M-={rep['brules_mneg']} | sha256={rep['sha256']}")
    if rep["rejetees"]:
        print("Rejetées :", rep["rejetees"])
        return 1

    store = _HERE / "memoire"
    if store.exists():
        sub = SubstratConceptuelMmap(store, dim=256, slots_per_shard=4096)
        try:
            res = charger_cartouche_jsonl(pathlib.Path(str(rep["fichier"])), sub)
            st = sub.stats()
            print(f"[OR 65] Gravée dans memoire/ : new={res['new']} upd={res['updated']} | OR total={st['par_tier'].get('OR', 0)} | total={st['total_fiches_mpos']:,}")
        finally:
            sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
