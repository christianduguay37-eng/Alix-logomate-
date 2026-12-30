#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Professeur — Cartouche OR 64 : Raisonnement Textuel, Logique Naturelle & Lecture Critique Avancée.

Complète la Cartouche OR 63 pour porter la compréhension d'énoncés et l'analyse du discours
d'Alix au niveau maximal (100 % 0-token) :
  - Voix passive & effacement d'agent (« des erreurs ont été commises »)
  - Suivi d'état dynamique & chronologie narrative (état initial vs état final)
  - Transferts de possession & acteurs (qui a quoi à la fin ?)
  - Inférence textuelle : Modus Ponens, Modus Tollens, Syllogisme disjonctif
  - Règle générale vs exception contractuelle / juridique & seuils numériques
  - Causalité multi-sauts (cause racine vs cause immédiate)
  - Coréférence avancée (anaphore fidèle, infidèle, associative, le premier / le dernier)
  - Contradiction interne vs évolution temporelle vs désaccord de sources
  - Sophismes avancés (tu quoque, appel à l'ignorance, appel à la nature, pétition de principe, glissement de quantificateur)
  - Sens littéral vs figuré (métaphore, hyperbole, litote, ironie), lecture contractuelle et synthèse fidèle

Scelle 20 fiches `OR` curatées + 20 pièges `M-` dans `cartouches_or/or_64_raisonnement_textuel_logique_naturelle.jsonl`.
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
        provenance="CARTOUCHE_OR/or_64_raisonnement_textuel_logique_naturelle",
        validations_reelles=3,
    )


def construire_cartouche_or64() -> List[FicheConcept2D]:
    return [
        _f(
            "Voix passive et effacement d'agent",
            ["voix passive", "effacement d'agent", "agent patient", "complement d'agent", "qui fait l'action"],
            "inversion grammaticale où le patient (qui subit l'action) occupe la place du sujet, tandis que l'agent réel est relégué après « par » ou carrément effacé (« des erreurs ont été commises »)",
            "en compréhension de lecture, confondre sujet grammatical et agent réel renverse complètement qui a agi sur qui (« la souris a été chassée par le chat » → agent = le chat)",
            "en analyse critique de discours, un passif sans complément d'agent sert souvent à diluer ou masquer une responsabilité humaine précise",
            [
                ("IMPLIQUE", "Analyse du discours", "Reconstruire les rôles sémantiques (Agent, Action, Patient) prime sur l'ordre des mots"),
                ("RESOUT", "Inversion agent-patient", "Restitue qui agit réellement même dans les phrases passives"),
            ],
            "croire que le premier nom d'une phrase est toujours l'agent qui accomplit l'action",
        ),
        _f(
            "Suivi d'état narratif et chronologie",
            ["suivi d'etat", "chronologie narrative", "etat initial", "etat final", "evolution temporelle", "mise a jour d'etat"],
            "mise à jour séquentielle de l'état d'un objet ou d'un acteur au fil d'un récit (« d'abord fermée, puis ouverte, enfin verrouillée ») afin de distinguer son état passé de son état final",
            "une propriété vraie au début d'un texte peut être annulée ou remplacée par une action ultérieure sans qu'il y ait contradiction",
            "toujours ancrer chaque fait sur son repère temporel (initial, intermédiaire, actuel/final) avant de répondre sur un état",
            [
                ("IMPLIQUE", "Contradiction interne vs évolution temporelle", "Un changement daté dans le temps est une transition d'état, pas une contradiction"),
                ("IMPLIQUE", "Transfert de possession et traçabilité d'objets", "Applique le suivi d'état aux échanges entre acteurs"),
            ],
            "croire que toutes les propriétés décrites dans un récit restent simultanément vraies du début à la fin",
        ),
        _f(
            "Transfert de possession et traçabilité d'objets",
            ["transfert de possession", "qui a l'objet", "donner preter vendre recevoir", "tracabilite narrative"],
            "suivi orienté des déplacements d'un objet entre acteurs dans un texte à travers les verbes de transfert (donner, remettre, prêter, vendre, envoyer vs recevoir, prendre, acheter)",
            "après une chaîne de transferts (« Paul donne le livre à Marie, qui le prête à Luc »), seul le dernier destinataire détient physiquement l'objet à la fin",
            "distinguer la détention physique temporaire (prêt) du transfert de propriété définitif (vente, don)",
            [
                ("IMPLIQUE", "Suivi d'état narratif et chronologie", "Chaque verbe de transfert met à jour l'état détenteur(objet)"),
            ],
            "croire que le premier propriétaire mentionné dans un récit possède encore l'objet après une chaîne de transferts",
        ),
        _f(
            "Modus Ponens et Modus Tollens dans un texte",
            ["modus ponens", "modus tollens", "inference conditionnelle", "si p alors q", "contraposee", "logique naturelle"],
            "deux règles d'inférence valides appliquées aux règles textuelles « si P alors Q » : Modus Ponens (P est vérifié → conclure Q) et Modus Tollens (Q est faux → conclure non-P)",
            "attention aux deux sophismes jumeaux inverses : affirmer le conséquent (Q vrai ne prouve pas P) et nier l'antécédent (non-P ne prouve pas non-Q si d'autres causes existent)",
            "en lecture de règlements, contrats ou notices techniques, combiner la règle conditionnelle avec les faits observés du cas permet une déduction exacte",
            [
                ("IMPLIQUE", "Règle générale et clause d'exception", "Une règle « si P alors Q » peut être suspendue par une clause « sauf si E »"),
                ("IMPLIQUE", "Compréhension de lecture à trois niveaux", "Pilier du raisonnement inférentiel exact"),
            ],
            "croire que si « si P alors Q » est vrai et que Q est observé, alors P est nécessairement vrai",
        ),
        _f(
            "Syllogisme disjonctif et élimination d'options",
            ["syllogisme disjonctif", "elimination d'options", "ou exclusif", "soit a soit b", "deduction par elimination"],
            "règle de déduction naturelle stipulant que si un texte pose « A ou B » (et exclut toute autre possibilité) et établit « non-A », alors B découle nécessairement",
            "toujours vérifier si la disjonction du texte est réellement exhaustive (liste fermée) ou s'il s'agit d'un faux dilemme qui oublie une troisième possibilité C",
            "distinguer « ou inclusif » (A, B, ou les deux) de « ou exclusif » (exactement un des deux)",
            [
                ("IMPLIQUE", "Modus Ponens et Modus Tollens dans un texte", "Complète l'inférence conditionnelle par l'élimination"),
                ("IMPLIQUE", "Sophismes discursifs majeurs", "Contrôler l'exhaustivité évite de tomber dans le faux dilemme"),
            ],
            "croire qu'éliminer une option suffit toujours à prouver l'autre même quand la liste des possibilités n'est pas fermée",
        ),
        _f(
            "Règle générale et clause d'exception",
            ["regle generale exception", "clause d'exclusion", "sauf si", "a moins que", "derogation", "priorite exception"],
            "architecture logique des textes normatifs, contrats et procédures où une règle par défaut s'applique automatiquement, sauf déclenchement d'une condition d'exception prioritaire (« sauf si », « à moins que », « ne s'applique pas lorsque »)",
            "en présence d'un conflit entre une règle générale et une exception vérifiée dans le cas concret, l'exception l'emporte toujours (principe *lex specialis*)",
            "vérifier dans l'ordre : 1) les conditions d'entrée de la règle, 2) chaque clause d'exclusion, 3) seulement ensuite la conclusion",
            [
                ("IMPLIQUE", "Lecture juridique et contractuelle", "Mécanisme central de lecture de garanties, baux et assurances"),
                ("RESOUT", "Lecture partielle d'une clause", "Empêche de conclure trop vite avant d'avoir lu les exclusions"),
            ],
            "croire qu'il suffit qu'un cas remplisse la règle générale pour conclure sans vérifier les clauses d'exception du texte",
        ),
        _f(
            "Seuils numériques et bornes dans un énoncé",
            ["seuils numeriques", "bornes", "au moins", "au plus", "strictement superieur", "depasse", "delai"],
            "interprétation exacte des opérateurs quantitatifs du langage naturel : « au moins N » (≥ N), « au plus N » (≤ N), « plus de N / dépasse N » (> N), « moins de N » (< N), « entre A et B »",
            "l'écart d'une seule unité à la borne (ex. exactement 30 jours pour « dans les 30 jours » vs « moins de 30 jours ») inverse complètement la conclusion",
            "convertir mentalement chaque expression quantitative en inégalité stricte ou large avant de comparer aux valeurs mesurées",
            [
                ("IMPLIQUE", "Modus Ponens et Modus Tollens dans un texte", "Déclenche automatiquement les règles à seuil (température, délai, budget)"),
            ],
            "croire que « au moins 10 » et « plus de 10 » désignent exactement le même seuil numérique",
        ),
        _f(
            "Causalité multi-sauts : cause racine vs cause immédiate",
            ["causalite multi-sauts", "chaine causale", "cause racine", "cause immediate", "cause premiere", "cascade"],
            "reconstruction d'une chaîne orientée sur plusieurs phrases (A → B → C → D) afin de distinguer la cause immédiate/prochaine (C pour D) de la cause racine/première (A pour D)",
            "répondre par la cause immédiate à une question demandant la cause racine (ou l'inverse) révèle une lecture myope qui ne relie pas les phrases entre elles",
            "suivre les connecteurs causaux sur tout le paragraphe pour tracer le graphe complet de l'événement déclencheur jusqu'à l'effet final",
            [
                ("IMPLIQUE", "Causalité textuelle vs corrélation et chronologie", "Étend l'analyse causale d'une seule phrase à un paragraphe entier"),
            ],
            "croire que la cause d'un événement se trouve toujours uniquement dans la même phrase que cet événement",
        ),
        _f(
            "Coréférence avancée : fidèle, infidèle et associative",
            ["coreference avancee", "anaphore fidele", "anaphore infidele", "anaphore associative", "le premier le dernier", "celui-ci celui-la"],
            "quatre grandes familles de reprise dans un texte : fidèle (répétition du nom), infidèle (synonyme ou catégorie : « le chien… l'animal »), associative (partie/tout : « la voiture… le moteur ») et ordinale (« le premier / le dernier », « celui-ci / celui-là »)",
            "en français, « celui-ci / ce dernier » désigne le référent le plus proche (le second cité) tandis que « celui-là / le premier » renvoie au plus éloigné",
            "relier les reprises nominales infidèles évite de croire que le texte parle de deux entités différentes alors qu'il s'agit du même acteur",
            [
                ("IMPLIQUE", "Anaphore et chaîne référentielle", "Approfondit la résolution de coréférence au-delà des simples pronoms"),
            ],
            "croire que deux noms différents dans un même paragraphe désignent toujours deux objets ou deux personnes distinctes",
        ),
        _f(
            "Contradiction interne vs évolution temporelle vs conflit de sources",
            ["contradiction interne", "desaccord de sources", "coherence globale", "incompatibilite logique", "evolution temporelle"],
            "tri rigoureux entre trois apparences d'opposition dans un texte : 1) vraie contradiction interne (A et non-A au même moment par la même voix), 2) évolution temporelle (A avant, non-A après), 3) conflit polyphonique (source X dit A, source Y dit non-A)",
            "seul le premier cas prouve une incohérence logique du document ; les deux autres sont cohérents et riches d'information",
            "avant de conclure à une contradiction, vérifier toujours deux variables : l'instant temporel et l'identité de l'énonciateur",
            [
                ("IMPLIQUE", "Suivi d'état narratif et chronologie", "Permet d'écarter les fausses contradictions dues au temps"),
                ("IMPLIQUE", "Énonciation, polyphonie et discours rapporté", "Permet d'écarter les fausses contradictions dues à deux témoins différents"),
            ],
            "croire que deux phrases opposées dans un même texte forment toujours une contradiction logique de l'auteur",
        ),
        _f(
            "Appel à l'ignorance (Ad ignorantiam)",
            ["appel a l'ignorance", "ad ignorantiam", "absence de preuve", "preuve d'absence", "renversement charge preuve"],
            "sophisme consistant à conclure qu'une proposition est vraie parce que personne n'a prouvé qu'elle est fausse, ou inversement qu'elle est fausse uniquement parce qu'on n'a pas encore de preuve",
            "l'absence de preuve n'est pas automatiquement une preuve d'absence (sauf si une recherche rigoureuse aurait dû produire une trace observable)",
            "parade : rappeler la charge de la preuve et assumer l'état honnête « non établi / indéterminé » tant que la preuve manque",
            [
                ("IMPLIQUE", "Sophismes discursifs majeurs", "Clôt artificiellement l'incertitude légitime"),
            ],
            "croire que tant qu'une affirmation n'a pas été réfutée, elle peut être tenue pour vraie",
        ),
        _f(
            "Pétition de principe et raisonnement circulaire",
            ["petition de principe", "raisonnement circulaire", "tautologie", "cercle vicieux logique", "petitio principii"],
            "sophisme qui suppose déjà vraie dans ses prémisses la conclusion qu'il prétend démontrer (« ce règlement est juste parce qu'il respecte les règles de justice qu'il définit »)",
            "le raisonnement circulaire est souvent dissimulé derrière un changement de vocabulaire (synonymes savants qui répètent exactement la thèse)",
            "test rapide : demander quelle preuve indépendante de la conclusion permettrait de la vérifier ou de la réfuter",
            [
                ("IMPLIQUE", "Structure argumentative de Toulmin", "Un garant circulaire n'apporte aucune donnée indépendante"),
            ],
            "croire qu'une conclusion reformulée en termes plus savants constitue une preuve d'elle-même",
        ),
        _f(
            "Tu quoque et Whataboutism (Détournement)",
            ["tu quoque", "whataboutism", "et toi", "hypocrisie", "detournement d'argument", "hors sujet rhetorique"],
            "stratégie rhétorique qui répond à une critique en accusant l'interlocuteur ou un tiers de faire pareil ou pire (« et toi aussi ! ») afin de détourner le sujet sans répondre au fond",
            "l'hypocrisie éventuelle de celui qui parle ne rend pas son argument logique vrai ou faux : ce sont deux questions indépendantes",
            "parade : séparer les deux dossiers (« on pourra examiner l'autre cas ensuite, mais sur ce point précis, que réponds-tu au fait ? »)",
            [
                ("IMPLIQUE", "Sophismes discursifs majeurs", "Variante ciblée de l'attaque ad hominem"),
            ],
            "croire que démontrer l'incohérence personnelle d'un critique réfute l'exactitude de sa critique",
        ),
        _f(
            "Appel à la nature et appel à la tradition",
            ["appel a la nature", "appel a la tradition", "naturel donc bon", "toujours fait comme ca", "sophisme naturaliste"],
            "deux raccourcis normatifs qui déduisent automatiquement le bien ou le vrai de l'origine : « c'est naturel donc sans danger » (appel à la nature) ou « on a toujours fait ainsi donc c'est meilleur » (appel à la tradition)",
            "l'arsenic et la ciguë sont 100 % naturels mais mortels ; une coutume ancienne peut avoir été utile jadis tout en étant dépassée ou nuisible aujourd'hui",
            "évaluer une pratique ou une substance sur ses effets mesurables réels plutôt que sur son étiquette « naturel » ou « ancien »",
            [
                ("IMPLIQUE", "Sophismes discursifs majeurs", "Confond origine descriptive et valeur normative"),
            ],
            "croire que tout ce qui est d'origine naturelle est nécessairement sain et supérieur à ce qui est synthétique",
        ),
        _f(
            "Glissement de quantificateur et confusion logique",
            ["glissement de quantificateur", "tous ne sont pas", "certains donc tous", "composition division", "sophisme de composition"],
            "erreur logique consistant à déplacer abusivement un quantificateur : confondre « tous ne sont pas X » avec « aucun n'est X », ou transférer une propriété des parties au tout (composition) ou du tout à chaque partie (division)",
            "dire « tous les oiseaux ne volent pas » signifie seulement « au moins un oiseau ne vole pas » (ex. autruche), jamais « aucun oiseau ne vole »",
            "vérifier la portée exacte de chaque quantificateur et ne jamais supposer qu'une moyenne de groupe s'applique à chaque individu",
            [
                ("IMPLIQUE", "Quantificateurs et portée logique", "Application directe aux pièges de lecture courants"),
                ("IMPLIQUE", "Portée de la négation (Scope)", "Crucial pour l'interaction négation + quantificateur"),
            ],
            "croire que la phrase « tous les étudiants n'ont pas réussi » signifie qu'aucun étudiant n'a réussi",
        ),
        _f(
            "Sens littéral, figuré, litote, hyperbole et ironie",
            ["sens figure", "ironie", "litote", "hyperbole", "metaphore", "sarcasme", "sens litteral"],
            "écart volontaire entre la signification littérale des mots et l'intention réelle : métaphore (analogie implicite), hyperbole (exagération expressive), litote (dire moins pour signifier plus : « ce n'est pas mauvais » = très bon) et ironie (dire l'opposé de ce qu'on pense)",
            "lire une ironie ou une hyperbole au pied de la lettre renverse le sens pragmatique entier d'une phrase",
            "repérer les indices d'écart : exagération physiquement impossible, contradiction flagrante avec le contexte immédiat ou formule atténuative classique",
            [
                ("IMPLIQUE", "Maximes conversationnelles de Grice", "L'ironie et l'hyperbole exploitent la violation manifeste de la maxime de Qualité"),
                ("IMPLIQUE", "Actes de langage et pragmatique", "Le sens visé relève du niveau pragmatique et non du dictionnaire brut"),
            ],
            "croire qu'une phrase ironique ou hyperbolique doit toujours être interprétée selon la valeur de vérité littérale de ses mots",
        ),
        _f(
            "Lecture juridique et contractuelle structurée",
            ["lecture juridique", "lecture contractuelle", "clause", "obligation", "delai", "exclusion", "charge de la preuve"],
            "méthode systématique de lecture d'un contrat, bail, règlement ou politique : décomposer chaque article en 5 cases — Parties concernées, Obligations (« doit »), Droits/Permissions (« peut »), Délais/Seuils, et Clauses d'exclusion/résiliation",
            "dans un contrat, les définitions en début de document et les clauses d'exception en fin de paragraphe modifient silencieusement le sens des mots usuels",
            "ne jamais lire un alinéa isolé sans vérifier les renvois (« sous réserve de l'article X », « nonobstant ce qui précède »)",
            [
                ("IMPLIQUE", "Règle générale et clause d'exception", "Les clauses d'exclusion définissent les vraies limites d'une garantie"),
                ("IMPLIQUE", "Modalité épistémique et déontique", "Distinguer impérativement « doit » (obligation) de « peut » (faculté)"),
            ],
            "croire qu'en lecture contractuelle un titre d'article résume de façon suffisante toutes les obligations et exclusions qu'il contient",
        ),
        _f(
            "Langue de bois, flou modal et pseudo-précision",
            ["langue de bois", "flou modal", "euphemisme", "pseudo-precision", "evasion discursive", "responsabilite diluee"],
            "procédés discursifs donnant l'apparence d'un propos sérieux tout en évitant tout engagement falsifiable : empilement de modaux (« il semblerait qu'on pourrait éventuellement »), euphémismes opaques, nominalisations sans acteur (« une optimisation des effectifs ») et passifs sans agent",
            "le test acide consiste à demander : Qui fait quoi, à qui, quand, avec quel critère mesurable d'échec ?",
            "si aucune de ces quatre questions ne trouve de réponse dans un paragraphe, le texte relève de l'évasion discursive plutôt que de l'information",
            [
                ("IMPLIQUE", "Voix passive et effacement d'agent", "L'effacement d'agent est la marque favorite de la langue de bois"),
                ("IMPLIQUE", "Analyse du discours", "Outil de décapage critique d'un communiqué ou discours officiel"),
            ],
            "croire qu'un texte riche en jargon institutionnel et en tournures prudentes est nécessairement plus rigoureux ou plus informatif",
        ),
        _f(
            "Synthèse fidèle et règles du résumé sans déformation",
            ["synthese fidele", "resume fidele", "reformulation", "distortion", "fidelite semantique"],
            "art de condenser un texte en gardant quatre invariants intacts : 1) la thèse dominante (après concession), 2) la polarité et les exceptions clés, 3) le degré de modalité (ne pas changer « pourrait » en « prouve »), 4) l'attribution des sources citées",
            "la plupart des résumés fautifs naissent de la suppression d'un mot-clé court (« sauf », « selon X », « parfois », « pourrait », « mais »)",
            "vérifier tout résumé par contrôle d'invariance : chaque phrase du résumé est-elle impliquée par le texte source sans rien sur-affirmer ?",
            [
                ("IMPLIQUE", "Lecture active et ancrage anti-hallucination", "Applique la discipline d'ancrage à la condensation de texte"),
                ("IMPLIQUE", "Structure concessive (Bien que / Mais)", "Préserve la hiérarchie argumentative lors de la coupe"),
            ],
            "croire que résumer un texte autorise à supprimer les réserves, les exceptions ou les marqueurs d'incertitude pour faire plus court",
        ),
        _f(
            "Questions de clarification face à une ambiguïté réelle",
            ["clarification", "desambiguisation", "sous-specification", "demande de precision", "pragmatique dialogue"],
            "compétence conversationnelle consistant à reconnaître qu'un énoncé est réellement sous-spécifié ou ambigu (référent incertain, contrainte manquante, double sens) et à poser une question ciblée minimale pour lever l'ambiguïté",
            "deviner silencieusement quand deux interprétations mènent à des actions opposées produit des erreurs coûteuses ; nommer l'ambiguïté et proposer les deux lectures est bien plus fiable",
            "si un détail secondaire manque, formuler l'hypothèse explicitement ; si l'ambiguïté touche le cœur de l'intention, clarifier avant d'exécuter",
            [
                ("IMPLIQUE", "Ambiguïté lexicale, syntaxique et pragmatique", "Traduit la détection d'ambiguïté en comportement coopératif"),
            ],
            "croire qu'une bonne intelligence doit toujours répondre définitivement même face à une consigne contradictoire ou fondamentalement ambiguë",
        ),
    ]


def main() -> int:
    fiches = construire_cartouche_or64()
    rep = exporter_cartouche_jsonl("or_64_raisonnement_textuel_logique_naturelle", fiches)
    print(f"[OR 64] Cartouche scellée : {rep['cartouche']} | valides={rep['valides']} | rejetees={len(rep['rejetees'])} | M-={rep['brules_mneg']} | sha256={rep['sha256']}")
    if rep["rejetees"]:
        print("Rejetées :", rep["rejetees"])
        return 1

    store = _HERE / "memoire"
    if store.exists():
        sub = SubstratConceptuelMmap(store, dim=256, slots_per_shard=4096)
        try:
            res = charger_cartouche_jsonl(pathlib.Path(str(rep["fichier"])), sub)
            st = sub.stats()
            print(f"[OR 64] Gravée dans memoire/ : new={res['new']} upd={res['updated']} | OR total={st['par_tier'].get('OR', 0)} | total={st['total_fiches_mpos']:,}")
        finally:
            sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
