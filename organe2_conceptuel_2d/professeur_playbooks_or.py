#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Forge des 6 Cartouches de Playbooks Opérationnels `OR` (20 procédures exécutables étape par étape).

100 % ZÉRO TOKEN · SCELLÉ SHA-256 DANS `cartouches_playbooks_or/*.jsonl` · 0 HALLUCINATION.

Couvre 6 domaines opérationnels critiques au quotidien au Québec :
  1. `playbook_or_01_maison_urgences` (4 procédures) : dégât d'eau, panne électrique hiver, tuyau gelé, odeur de gaz / CO.
  2. `playbook_or_02_auto_hiver`      (3 procédures) : auto qui ne démarre pas à -25 °C + survoltage, pneu crevé, enlisement.
  3. `playbook_or_03_pc_dev`          (5 procédures) : PC lent/surchauffe, disque C:\ plein, sauvegarde 3-2-1, debug Python, récupération Git.
  4. `playbook_or_04_premiers_soins`  (4 procédures) : brûlure thermique, hémorragie/coupure profonde, AVC (VITE), hypothermie/gelure.
  5. `playbook_or_05_atelier_electro` (2 procédures) : consignation électrique maison (LOTO/VAT), mise sous tension montage DC.
  6. `playbook_or_06_cyber_droits_qc` (2 procédures) : réaction 15 min hameçonnage/fraude, contester une hausse de loyer au TAL.
"""

from __future__ import annotations

import pathlib
import sys
from typing import Any, Dict, List

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from memoire_procedurale_mmap import (
    PLAYBOOKS_OR_DIR,
    MemoireProceduraleMmap,
    ProcedureOperationnelle,
    _make_pid,
)


def _mk(
    cartouche: str,
    domaine: str,
    titre: str,
    declencheurs: List[str],
    prerequis: List[str],
    etapes: List[str],
    verifications: List[str],
    branches: List[str],
    interdits: List[str],
) -> ProcedureOperationnelle:
    return ProcedureOperationnelle(
        pid=_make_pid(domaine, titre),
        titre=titre,
        domaine=domaine,
        declencheurs=declencheurs,
        prerequis=prerequis,
        etapes=etapes,
        verifications=verifications,
        branches_si_alors=branches,
        interdits_mneg=interdits,
        tier="OR",
        cartouche=cartouche,
        source="PROFESSEUR_PLAYBOOKS_OR",
    )


CATALOGUE_PLAYBOOKS_OR: List[ProcedureOperationnelle] = [
    # ------------------------------------------------------------------
    # 1. MAISON & URGENCES QUÉBEC (4)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_01_maison_urgences",
        "MAISON_URGENCE",
        "Dégât d'eau au sous-sol — Intervention d'urgence",
        ["degat d'eau", "inondation sous-sol", "fuite d'eau", "tuyau perce", "eau dans le sous-sol"],
        ["Repérer la vanne d'arrêt principale d'eau", "Chaussures sèches à semelle isolante", "Lampe de poche"],
        [
            "Évaluer d'abord le risque électrique avant de mettre le pied dans l'eau.",
            "Fermer la vanne d'arrêt d'eau principale de la maison (ou la vanne locale du chauffe-eau / appareil en cause).",
            "Ouvrir un robinet au point le plus bas pour dépressuriser la conduite et vider la colonne d'eau.",
            "Prendre des photos et vidéos datées AVANT de tout déplacer pour l'assurance.",
            "Éponger/pomper l'eau stagnante, sortir les tapis/cartons mouillés et démarrer un déshumidificateur + ventilateurs.",
            "Appeler l'assureur dans les 24 heures et conserver les pièces endommagées pour l'expert.",
        ],
        [
            "Le compteur d'eau ou le tuyau principal ne coule plus après fermeture de la vanne.",
            "L'humidité relative redescend sous 50 % en 24-48 h pour bloquer la moisissure.",
        ],
        [
            "SI l'eau approche des prises basses, d'une rallonge ou du panneau électrique -> couper le disjoncteur principal depuis un endroit sec (ou appeler Hydro-Québec / 911).",
            "SI l'eau est grise ou noire (refoulement d'égout) -> porter gants/bottes, isoler la zone et faire appel à une firme d'après-sinistre.",
        ],
        [
            "Ne jamais marcher dans l'eau si un appareil électrique branché ou le panneau est touché.",
            "Ne jamais jeter les preuves matérielles avant l'accord écrit de l'assureur.",
        ],
    ),
    _mk(
        "playbook_or_01_maison_urgences",
        "MAISON_URGENCE",
        "Panne électrique prolongée en plein hiver (-20 °C)",
        ["panne electrique hiver", "panne de courant hiver", "plus d'electricite froid", "coupure courant hiver"],
        ["Lampe frontale/piles", "Couvertures", "Eau potable", "Thermomètre intérieur"],
        [
            "Vérifier sur la carte Info-pannes (cellulaire) la durée estimée et économiser la batterie du téléphone (mode avion/économie).",
            "Fermer les rideaux et portes des pièces inutilisées pour concentrer la chaleur dans une seule pièce de vie.",
            "Débrancher les appareils sensibles et laisser une seule lampe allumée comme témoin du retour du courant.",
            "Garder le réfrigérateur et le congélateur fermés (un congélateur plein reste froid 24 à 48 h fermé).",
            "Surveiller la température intérieure près des murs extérieurs et de la plomberie.",
            "Au retour du courant, remettre les chauffages progressivement pièce par pièce pour éviter de surcharger le circuit.",
        ],
        [
            "La température près des tuyaux sur mur extérieur reste au-dessus de 5 °C.",
            "Le détecteur de CO à piles fonctionne si un chauffage d'appoint homologué est utilisé.",
        ],
        [
            "SI la maison descend sous 8 °C et que la panne dure > 12 h -> fermer l'entrée d'eau principale, ouvrir les robinets (du haut vers le bas) et vider les toilettes pour éviter l'éclatement des tuyaux.",
            "SI une génératrice est utilisée -> la placer à au moins 6 mètres dehors, loin des fenêtres et prises d'air.",
        ],
        [
            "Ne jamais utiliser de BBQ au charbon/propane, de chaufferette de camping non homologuée ou de génératrice à l'intérieur ni dans un garage attaché (intoxication mortelle au monoxyde de carbone / CO).",
            "Ne jamais chauffer la maison avec la porte du four ouverte.",
        ],
    ),
    _mk(
        "playbook_or_01_maison_urgences",
        "MAISON_URGENCE",
        "Tuyau d'eau gelé — Dégel sécuritaire sans éclatement",
        ["tuyau gele", "conduite gelee", "plus d'eau froid", "degeler un tuyau"],
        ["Savoir où est la vanne d'arrêt principale", "Séchoir à cheveux ou serviettes chaudes", "Seau et serpillères"],
        [
            "Ouvrir immédiatement le robinet alimenté par le tuyau gelé pour créer une voie d'échappement à l'eau et à la vapeur.",
            "Localiser la zone gelée (mur extérieur, vide sanitaire, sous-sol non chauffé) et inspecter s'il y a déjà une fissure ou un renflement.",
            "Réchauffer progressivement EN PARTANT DU ROBINET OUVERT vers la zone gelée avec un séchoir à cheveux, un coussin chauffant ou des serviettes d'eau chaude.",
            "Maintenir la chaleur douce jusqu'à ce que le débit d'eau redevienne complet et régulier.",
            "Vérifier tous les autres robinets de la maison et isoler le passage d'air froid responsable du gel.",
        ],
        [
            "L'eau coule à plein débit sans baisse de pression et aucune goutte n'apparaît le long du tuyau.",
        ],
        [
            "SI une fissure apparaît ou de l'eau gicle pendant le dégel -> fermer immédiatement la vanne principale et appeler un plombier.",
            "SI le tuyau est inaccessible dans un mur -> chauffer la pièce, ouvrir les armoires et faire appel à un professionnel.",
        ],
        [
            "Ne jamais utiliser de chalumeau au propane, de décapeur thermique trop près ou de flamme nue (risque d'incendie et d'explosion de vapeur dans le tuyau).",
            "Ne jamais chauffer le milieu d'un tuyau gelé en laissant le robinet fermé.",
        ],
    ),
    _mk(
        "playbook_or_01_maison_urgences",
        "MAISON_URGENCE",
        "Odeur de gaz ou alarme de monoxyde de carbone (CO)",
        ["odeur de gaz", "fuite de gaz", "alarme monoxyde", "detecteur co sonne", "monoxyde de carbone"],
        ["Aucune — priorité absolue à l'évacuation immédiate"],
        [
            "Évacuer immédiatement toutes les personnes et animaux à l'extérieur, à l'air frais.",
            "Laisser la porte ouverte derrière vous si vous sortez d'urgence, sans chercher l'origine de la fuite.",
            "Une fois à distance sécuritaire dehors, appeler le 911 (et le distributeur de gaz en cas d'odeur d'œuf pourri).",
            "Vérifier si quelqu'un présente maux de tête, nausées, vertiges ou confusion et le signaler au 911.",
            "Ne rentrer dans le bâtiment qu'après l'autorisation formelle des pompiers / techniciens.",
        ],
        [
            "Tous les occupants sont comptés dehors et les secours sont avisés.",
        ],
        [
            "SI quelqu'un est inconscient à l'intérieur -> ne pas rentrer sans protection respiratoire, alerter le 911 immédiatement.",
        ],
        [
            "En cas d'odeur de gaz, ne jamais actionner d'interrupteur électrique, d'allumette, de sonnette ni de téléphone à l'intérieur (une étincelle suffit à enflammer le gaz).",
            "Ne jamais ignorer une alarme CO en enlevant simplement la pile pour dormir.",
        ],
    ),

    # ------------------------------------------------------------------
    # 2. AUTO & HIVER QUÉBEC (3)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_02_auto_hiver",
        "AUTO_HIVER",
        "Auto qui ne démarre pas à -25 °C — Diagnostic et survoltage sécuritaire",
        ["auto ne demarre pas", "char part pas", "voiture demarre pas froid", "survolter batterie", "booster batterie", "demarrer par grand froid"],
        ["Câbles de survoltage propres ou bloc booster chargé", "Véhicule dépanneur moteur éteint au branchement", "Gants et lunettes si possible"],
        [
            "Observer le symptôme au tour de clé : clic rapide ou lumières faibles = batterie faible ; rien du tout = cosses/démarreur/clé ; le moteur tourne vite sans partir = carburant/allumage.",
            "Couper le contact, le chauffage, la radio et les phares sur les deux véhicules (frein à main serré, mode P ou neutre).",
            "Brancher dans l'ordre exact : (1) pince ROUGE sur borne + de la batterie à plat, (2) pince ROUGE sur borne + de la batterie donneuse.",
            "Brancher ensuite : (3) pince NOIRE sur borne - de la batterie donneuse, (4) pince NOIRE sur une pièce métallique nue du bloc moteur du véhicule en panne (LOIN de la batterie).",
            "Démarrer le véhicule donneur 2 à 3 minutes, puis lancer le véhicule en panne par tentatives de 5 secondes max (30 s de pause entre essais).",
            "Retirer les pinces dans l'ORDRE INVERSE exact (4 -> 3 -> 2 -> 1) sans laisser les pinces se toucher, puis rouler 20-30 minutes pour recharger.",
        ],
        [
            "Tension moteur tournant mesurée au multimètre entre 13,8 V et 14,5 V (sinon l'alternateur est suspect).",
            "Aucune étincelle près des évents de la batterie lors du dernier branchement.",
        ],
        [
            "SI le boîtier de la batterie est bombé, fissuré ou gelé dur -> ARRÊTER immédiatement (risque d'explosion d'hydrogène au survoltage).",
            "SI la voiture retombe à plat le lendemain -> faire tester batterie + alternateur au garage.",
        ],
        [
            "Ne jamais brancher la dernière pince noire directement sur la borne négative de la batterie morte (étincelle près du gaz hydrogène).",
            "Ne jamais survolter une batterie visiblement gelée ou fissurée, ni inverser polarité rouge/noir.",
        ],
    ),
    _mk(
        "playbook_or_02_auto_hiver",
        "AUTO_HIVER",
        "Changement de pneu crevé en bord de route — Procédure sécuritaire",
        ["pneu creve", "changer un pneu", "crevaison route", "roue de secours"],
        ["Surface plane et ferme", "Feux de détresse", "Cric, clé en croix/manivelle, cale de roue, roue de secours gonflée"],
        [
            "S'éloigner le plus possible de la circulation sur un sol plat et dur, allumer les feux de détresse, serrer le frein à main et mettre en P (ou 1re vitesse).",
            "Caler la roue diagonalement opposée à la roue crevée (brique, morceau de bois ou cale).",
            "Desserrer les écrous d'un quart de tour PENDANT QUE LA ROUE TOUCHE ENCORE LE SOL.",
            "Placer le cric UNIQUEMENT sur le point de levage renforcé du châssis (jamais sur le bas de caisse mince) et lever jusqu'à dégager le pneu de 3 à 5 cm.",
            "Retirer les écrous, monter la roue de secours et serrer les écrous à la main en croix (en étoile).",
            "Redescendre la voiture au sol, bloquer les écrous fermement en étoile, puis faire vérifier le couple à la clé dynamométrique après 50-100 km.",
        ],
        [
            "La roue est parfaitement plaquée contre le moyeu et aucun écrou ne tourne librement.",
            "Vitesse limitée à 80 km/h max si c'est une petite roue de secours temporaire (« beigne »).",
        ],
        [
            "SI vous êtes sur un accotement étroit d'autoroute ou côté circulation -> rester derrière la glissière de sécurité et appeler la remorqueuse.",
        ],
        [
            "Ne jamais passer une partie du corps ou la tête sous un véhicule soutenu uniquement par un cric de secours.",
            "Ne jamais desserrer les écrous à fond une fois la voiture déjà levée (risque de faire basculer le cric).",
        ],
    ),
    _mk(
        "playbook_or_02_auto_hiver",
        "AUTO_HIVER",
        "Véhicule enlisé dans la neige ou la glace — Se dégager sans bris",
        ["enlise dans la neige", "voiture prise neige", "char pris dans la neige", "sortir de la neige"],
        ["Pelle compacte", "Sable/gravier/tapis d'auto", "Dégagement du pot d'échappement"],
        [
            "Vérifier et dégager immédiatement le tuyau d'échappement si le moteur tourne (éviter toute accumulation de CO dans l'habitacle).",
            "Pelleter devant ET derrière les roues motrices ainsi que sous le châssis si la voiture est « assise » sur la neige.",
            "Mettre les roues droites (un pneu braqué crée une résistance énorme) et glisser sable, gravier ou tapis de traction sous les roues motrices.",
            "Désactiver temporairement l'antipatinage (TCS/ESP) seulement si le système coupe toute puissance aux roues, puis appuyer doucement sur l'accélérateur.",
            "Si nécessaire, effectuer un léger balancement avant/arrière en marquant un ARRÊT COMPLET des roues avant de passer de D à R.",
            "Une fois dégagé, réactiver l'antipatinage (TCS/ESP).",
        ],
        [
            "Le pot d'échappement est libre et l'air circule clairement à l'arrière.",
            "La transmission ne subit aucun changement D <-> R pendant que les roues tournent.",
        ],
        [
            "SI le véhicule ne bouge plus après 3 tentatives douces -> arrêter de creuser la glace et demander une poussée ou un remorquage.",
        ],
        [
            "Ne jamais faire patiner les roues à haut régime (ça polit la neige en glace pure et surchauffe la transmission automatique).",
            "Ne jamais basculer entre Drive et Reverse tant que les roues tournent encore.",
        ],
    ),

    # ------------------------------------------------------------------
    # 3. INFORMATIQUE, PC & DÉVELOPPEMENT (5)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_03_pc_dev",
        "INFORMATIQUE_DIAG",
        "Diagnostic PC lent ou qui surchauffe — Méthode en 5 étapes",
        ["pc lent", "ordinateur lent", "mon pc est lent", "pc surchauffe", "ventilo a fond", "ralentissement pc"],
        ["Accès au Gestionnaire des tâches (Ctrl+Maj+Échap)", "Ne pas installer de « nettoyeur miracle »"],
        [
            "Mesurer le vrai goulot d'étranglement dans le Gestionnaire des tâches (onglet Performance + Processus) : CPU à 100 %, RAM saturée (> 90 %), ou Disque à 100 %.",
            "Vérifier l'espace libre sur C:\\ (sous 10-15 Go libres, Windows et les caches s'effondrent).",
            "Vérifier la température CPU/GPU et la fréquence réelle : si le CPU chute sous 1,5 GHz en charge -> étranglement thermique (poussière dans les ventilateurs ou pâte thermique sèche).",
            "Désactiver les programmes inutiles au démarrage (onglet Applications de démarrage) et fermer les onglets/services gourmands identifiés.",
            "Vérifier la santé du SSD (SMART) et les mises à jour Windows/pilotes en attente avant tout redémarrage propre.",
        ],
        [
            "Le goulot exact (CPU, RAM, Disque ou Température) est identifié par un chiffre mesuré avant toute action.",
            "Après correction, l'utilisation au repos retombe sous 10 % CPU et < 70 % RAM.",
        ],
        [
            "SI le disque C:\\ est saturé à > 90 % -> lancer d'abord la procédure « Disque C:\\ plein ».",
            "SI les températures dépassent 95 °C dès 2 minutes de charge -> dépoussiérer les aérations à l'air sec (ventilateur bloqué) et prévoir le remplacement de la pâte thermique.",
        ],
        [
            "Ne jamais installer d'utilitaires douteux de « boost RAM » ou « nettoyeur de registre » (inutiles ou malveillants).",
            "Ne jamais reformater Windows avant d'avoir vérifié si c'est un simple disque plein ou une surchauffe matérielle.",
        ],
    ),
    _mk(
        "playbook_or_03_pc_dev",
        "INFORMATIQUE_DIAG",
        "Disque C:\\ plein sur Windows — Nettoyage chirurgical sécuritaire",
        ["disque plein", "disque c plein", "plus de place sur c", "liberer espace disque", "espace disque faible"],
        ["Sauvegarde récente des fichiers personnels importants"],
        [
            "Mesurer d'abord où sont vraiment les gigaoctets (Paramètres -> Système -> Stockage, ou analyser les dossiers les plus lourds) avant de supprimer au hasard.",
            "Vider la Corbeille et les fichiers temporaires via l'outil intégré de Windows (`Nettoyage de disque` -> nettoyer aussi les anciens fichiers Windows Update).",
            "Inspecter le dossier Téléchargements (anciens installateurs `.exe`, `.iso`, archives `.zip` déjà extraites).",
            "Nettoyer les caches de développement connus s'ils explosent (`pip cache purge`, caches Docker/npm/HuggingFace inutilisés).",
            "Déplacer les gros médias (vidéos, archives, datasets bruts) sur un second disque ou support externe.",
        ],
        [
            "Au moins 15 à 20 % (ou > 30 Go) d'espace libre retrouvé sur C:\\ pour la santé du SSD et la mémoire virtuelle.",
        ],
        [
            "SI `hiberfil.sys` prend 12+ Go sur un poste de bureau qui n'utilise jamais la mise en veille prolongée -> envisager `powercfg /h off` en mode administrateur.",
        ],
        [
            "Ne jamais supprimer manuellement des dossiers dans `C:\\Windows`, `WinSxS` ou `AppData` sans savoir exactement quel logiciel les utilise.",
            "Ne jamais déplacer des fichiers critiques sans vérifier que la copie sur le disque cible est complète et lisible.",
        ],
    ),
    _mk(
        "playbook_or_03_pc_dev",
        "INFORMATIQUE_DIAG",
        "Sauvegarde 3-2-1 et test de restauration réelle",
        ["sauvegarde 3-2-1", "faire une sauvegarde", "proteger mes fichiers", "plan de sauvegarde", "backup pc"],
        ["Un support externe local (disque USB / NAS)", "Un emplacement hors site (cloud chiffré ou disque chez un proche)"],
        [
            "Inventorier les données irremplaçables (photos, documents fiscaux/légaux, code, clés, bases `.mmap`/SQLite).",
            "Appliquer la règle 3-2-1 : 3 copies au total, sur 2 supports différents (ex. SSD interne + disque externe), dont 1 copie hors site.",
            "Automatiser ou planifier la copie incrémentale (ex. `robocopy` / `restic` / `borg`) avec chiffrement pour toute copie hors site.",
            "Débrancher physiquement le disque externe de sauvegarde une fois la copie terminée (protection contre les rançongiciels et surtensions).",
            "Tester une VRAIE restauration d'un fichier tiré au hasard tous les 3 mois pour prouver que l'archive est lisible.",
        ],
        [
            "Le fichier restauré lors du test s'ouvre proprement et son empreinte SHA-256 correspond à l'original.",
        ],
        [
            "SI la seule sauvegarde reste branchée 24/7 ou synchronisée en temps réel (OneDrive/Dropbox seul) -> ajouter une copie hors-ligne versionnée.",
        ],
        [
            "Ne jamais considérer un RAID ou une simple synchronisation cloud sans historique comme une vraie sauvegarde (une suppression ou un rançongiciel se propage instantanément).",
            "Une sauvegarde jamais testée en restauration est une hypothèse, pas une sauvegarde.",
        ],
    ),
    _mk(
        "playbook_or_03_pc_dev",
        "DEV_DEBUG",
        "Débogage systématique d'un bug Python — Boucle scientifique",
        ["debugger un bug python", "bug python", "script python plante", "comment debugger", "resoudre un crash python"],
        ["Message d'erreur complet (traceback exact)", "Environnement reproductible"],
        [
            "Lire le traceback EN ENTIER de bas en haut : noter la dernière ligne dans VOTRE code, le type exact d'exception et la valeur en cause.",
            "Construire une reproduction minimale déterministe (même entrée, même seed, < 20 lignes si possible) qui déclenche le bug à 100 %.",
            "Formuler UNE hypothèse testable sur la cause racine, puis observer l'état réel (variables, types, dimensions, encodage) au point exact de rupture.",
            "Corriger la cause racine (pas seulement masquer l'erreur par un `except: pass`).",
            "Écrire un test de non-régression automatisé qui échoue sans le correctif et passe avec le correctif, puis relancer toute la suite de tests.",
        ],
        [
            "Le test de non-régression reproduisait l'erreur avant le fix et passe à 100 % après.",
            "Aucune régression sur les tests existants.",
        ],
        [
            "SI le bug passe en local mais échoue ailleurs -> comparer version Python, variables d'environnement, chemins Windows/Linux et encodage UTF-8.",
        ],
        [
            "Ne jamais empiler 4 modifications au hasard en même temps avant de re-tester (on perd toute causalité).",
            "Ne jamais étouffer une exception avec `try: ... except Exception: pass` pour faire disparaître un symptôme.",
        ],
    ),
    _mk(
        "playbook_or_03_pc_dev",
        "DEV_DEBUG",
        "Récupération Git sécuritaire (erreur de branche, conflit ou commit perdu)",
        ["recuperation git", "conflit git", "git reflog", "annuler un commit", "reparer git", "commit mauvaise branche"],
        ["Ne lancer AUCUNE commande destructive avant d'avoir vérifié `git status`"],
        [
            "Inspecter l'état exact sans rien modifier : `git status` et `git log --oneline -n 10`.",
            "Créer immédiatement une branche de filet de sécurité avant toute manipulation : `git branch backup-secours`.",
            "Si un commit ou une branche a été « perdu » après un reset/rebase : lancer `git reflog` pour retrouver son hash exact et le restaurer avec `git checkout -b recup <hash>`.",
            "Si un commit est sur la mauvaise branche : créer/aller sur la bonne branche, appliquer `git cherry-pick <hash>`, puis nettoyer l'ancienne branche proprement (ou `git revert` si déjà partagé).",
            "En cas de conflit de merge : ouvrir chaque fichier marqué `<<<<<<<`, choisir la logique valide, tester le code, puis `git add` et `git commit`.",
        ],
        [
            "`git status` est propre, les tests passent et aucun fichier attendu n'a disparu.",
        ],
        [
            "SI le mauvais commit a déjà été poussé sur une branche partagée (`main`) -> utiliser `git revert <hash>` (crée un commit inverse propre) au lieu de réécrire l'historique.",
        ],
        [
            "Ne jamais faire `git push --force` sur `main` ni `git reset --hard` sans branche de secours préalable.",
            "Ne jamais effacer le dossier `.git` pour « repartir à zéro » tant que `git reflog` peut tout sauver.",
        ],
    ),

    # ------------------------------------------------------------------
    # 4. PREMIERS SOINS CRITIQUES (4)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_04_premiers_soins",
        "PREMIERS_SOINS",
        "Premiers soins — Brûlure thermique",
        ["procedure brulure", "marche a suivre brulure", "que faire brulure", "soigner une brulure"],
        ["Eau courante fraîche (15-20 °C, non glacée)", "Linge propre non pelucheux ou pellicule plastique propre"],
        [
            "Éloigner immédiatement la source de chaleur et refroidir la zone sous l'eau courante FRAÎCHE (non glacée) pendant 15 à 20 minutes continues.",
            "Retirer doucement bagues, montres et vêtements non collés à la peau pendant le refroidissement (avant que ça n'enfle).",
            "Évaluer la gravité : surface supérieure à la paume, visage/mains/pieds/articulations/organes génitaux, peau blanche/noircie ou brûlure électrique/chimique.",
            "Couvrir sans serrer avec une compresse stérile ou un linge propre humide (ne pas percer les cloques).",
            "Surveiller signes de choc ou d'infection et consulter un médecin / appeler Info-Santé 811 ou 911 selon la gravité.",
        ],
        [
            "Refroidissement tenu au moins 15 minutes et critères d'urgence évalués.",
        ],
        [
            "SI brûlure étendue, profonde (blanche/cartonnée/noire), au visage/mains/voies respiratoires, électrique ou sur un jeune enfant -> appeler le 911 immédiatement.",
            "SI le vêtement est collé à la peau -> le laisser en place et refroidir par-dessus.",
        ],
        [
            "Ne jamais mettre de glace directe, de beurre, d'huile, de dentifrice ni de farine sur une brûlure (aggrave la nécrose et l'infection).",
            "Ne jamais percer les cloques ni arracher un tissu collé à la peau.",
        ],
    ),
    _mk(
        "playbook_or_04_premiers_soins",
        "PREMIERS_SOINS",
        "Premiers soins — Hémorragie ou coupure profonde",
        ["procedure hemorragie", "coupure profonde", "saignement abondant", "arreter un saignement"],
        ["Compresse ou linge propre", "Gants jetables si disponibles"],
        [
            "Asseoir ou allonger la personne pour éviter une chute si elle fait un malaise.",
            "Appliquer immédiatement une COMPRESSION DIRECTE ferme et continue sur la plaie avec un linge propre ou une compresse pendant au moins 10 minutes sans relâcher.",
            "Si le premier linge est traversé de sang, en rajouter un second PAR-DESSUS sans retirer le premier (ne pas briser le caillot en formation).",
            "Une fois le saignement contrôlé, fixer le pansement sans couper la circulation et surveiller pâleur, sueurs froides ou vertiges.",
            "Consulter l'urgence si la plaie est béante, profonde, souillée, touche un tendon/nerf ou continue de saigner après 10 minutes.",
        ],
        [
            "Pression maintenue sans interruption et état de conscience vérifié.",
        ],
        [
            "SI le sang gicle en jet, ne s'arrête pas malgré pression ferme, ou la personne devient pâle/confuse -> appeler le 911 immédiatement et maintenir la pression.",
            "SI un objet étranger (verre, couteau) est planté dans la plaie -> NE PAS LE RETIRER, comprimer autour et appeler le 911.",
        ],
        [
            "Ne jamais retirer un objet profondément planté dans une plaie (il peut faire bouchon sur un vaisseau).",
            "Ne jamais lever le pansement toutes les 30 secondes pour « vérifier » (ça relance le saignement).",
        ],
    ),
    _mk(
        "playbook_or_04_premiers_soins",
        "PREMIERS_SOINS",
        "Urgence — Suspicion d'AVC (Protocole VITE)",
        ["procedure avc", "symptomes avc", "suspicion avc", "protocole vite", "signes avc"],
        ["Montre/téléphone pour noter l'heure exacte du début des symptômes"],
        [
            "Appliquer le test VITE en 15 secondes : Visage (un côté affaissé ?), Incapacité (un bras tombe quand on lève les deux ?), Trouble de la parole (mots brouillés ou incompréhensibles ?).",
            "Au MOINDRE signe positif (même bref ou qui semble disparaître), appeler le 911 IMMÉDIATEMENT (Extrême urgence — chaque minute détruit des millions de neurones).",
            "Noter l'HEURE EXACTE où la personne a été vue normale pour la dernière fois (critique pour les traitements à l'hôpital).",
            "Allonger la personne calmement, tête légèrement surélevée (ou en position latérale de sécurité si nausées/somnolence), et ne rien lui donner à boire ni à manger.",
            "Préparer la liste de ses médicaments et attendre les ambulanciers (ne pas conduire soi-même).",
        ],
        [
            "Le 911 est appelé immédiatement et l'heure exacte d'apparition des signes est notée.",
        ],
        [
            "SI la personne perd connaissance et ne respire plus normalement -> démarrer les compressions thoraciques (RCR) en suivant le répartiteur 911.",
        ],
        [
            "Ne jamais « attendre une heure pour voir si ça passe » ni envoyer la personne se coucher.",
            "Ne jamais donner d'aspirine, d'eau ou de nourriture avant évaluation médicale (risque d'AVC hémorragique ou d'étouffement).",
        ],
    ),
    _mk(
        "playbook_or_04_premiers_soins",
        "PREMIERS_SOINS",
        "Premiers soins — Hypothermie ou gelure en plein air",
        ["procedure hypothermie", "gelure doigts", "hypothermie que faire", "engelure procedure"],
        ["Abri hors du vent", "Vêtements secs et couvertures", "Eau tiède (37-39 °C) pour gelures locales"],
        [
            "Mettre la personne à l'abri du vent et du froid, isolée du sol (matelas, manteau, carton).",
            "Retirer délicatement les vêtements mouillés et couvrir la tête, le cou et le tronc avec des couches sèches.",
            "Pour une hypothermie légère (consciente, frissonne) : donner une boisson tiède sucrée par petites gorgées et réchauffer le TRONC en premier (aisselles, cou, poitrine).",
            "Pour une gelure locale (doigts/orteils blancs, cireux) : tremper doucement dans de l'eau TIÈDE (37-39 °C, confortable au coude) pendant 20-30 min, UNIQUEMENT s'il n'y a aucun risque de regel ensuite.",
            "Consulter d'urgence si la peau reste dure/bleutée, si des cloques apparaissent ou si les frissons s'arrêtent (signe d'hypothermie sévère -> 911).",
        ],
        [
            "État de vigilance surveillé en continu et réchauffement centré sur le tronc.",
        ],
        [
            "SI confusion, somnolence sévère, parole pâteuse ou arrêt des frissons -> manipuler TRÈS doucement (risque d'arythmie cardiaque) et appeler le 911.",
        ],
        [
            "Ne jamais frotter ni masser une peau gelée (les cristaux de glace déchirent les tissus) ni utiliser d'eau brûlante ou de feu direct.",
            "Ne jamais donner d'alcool pour « réchauffer » (l'alcool dilate les vaisseaux et accélère la perte de chaleur interne).",
        ],
    ),

    # ------------------------------------------------------------------
    # 5. ATELIER, ÉLECTRICITÉ & ÉLECTRONIQUE (2)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_05_atelier_electro",
        "ATELIER_SECURITE",
        "Travail électrique résidentiel sécuritaire — Consignation (VAT)",
        ["consignation electrique", "couper disjoncteur securite", "travailler sur une prise", "changer un interrupteur securite", "loto electrique"],
        ["Testeur de tension sans contact + multimètre/VAT vérifié", "Ruban/étiquette sur le panneau"],
        [
            "Identifier le circuit exact à couper (brancher une lampe témoin ou radio sur la prise), puis déclencher le disjoncteur correspondant au panneau.",
            "Verrouiller ou étiqueter clairement le disjoncteur (« NE PAS RÉARMER — TRAVAUX EN COURS ») et aviser les occupants.",
            "Appliquer la règle VAT (Vérification d'Absence de Tension) en 3 temps : tester le testeur sur une source LIVE connue -> tester TOUS les fils du boîtier -> re-tester le testeur sur la source live.",
            "Vérifier aussi s'il y a un second circuit dans la même boîte (fréquent sur prises partagées cuisine ou boîtes d'interrupteurs multiples).",
            "Effectuer le raccordement proprement (fils bien serrés, polarité neutre blanc / phase noir-rouge / mise à la terre vert-nu) avant de réarmer.",
        ],
        [
            "0 V confirmé entre phase-neutre, phase-terre et neutre-terre juste avant de toucher un conducteur.",
        ],
        [
            "SI un fil indique encore une tension malgré le disjoncteur coupé -> couper le disjoncteur principal ou faire appel à un maître électricien.",
        ],
        [
            "Ne jamais se fier uniquement à l'étiquette manuscrite du panneau électrique sans mesurer réellement l'absence de tension.",
            "Ne jamais travailler sous tension ou avec un testeur dont la pile n'a pas été vérifiée sur une source vivante.",
        ],
    ),
    _mk(
        "playbook_or_05_atelier_electro",
        "ATELIER_SECURITE",
        "Mise sous tension sécuritaire d'un montage électronique DC (Test sans fumée)",
        ["mettre sous tension montage", "test fumee electronique", "alimenter un circuit", "verifier circuit avant branchement"],
        ["Multimètre en mode continuité/ohmmètre", "Alimentation DC réglable avec limite de courant"],
        [
            "Inspection visuelle complète HORS TENSION : polarité des condensateurs électrolytiques, sens des diodes/LED/CI, ponts de soudure indésirables.",
            "Mesurer la résistance entre V+ et GND à l'ohmmètre HORS TENSION pour confirmer l'absence de court-circuit franc (< quelques ohms).",
            "Régler l'alimentation de laboratoire à la tension nominale ET fixer une limite de courant prudente (ex. 50 à 150 mA pour un montage logique).",
            "Mettre sous tension en surveillant immédiatement le courant consommé (mode CV vs CC) et la température des régulateurs/puces au toucher prudent.",
            "Mesurer les rails d'alimentation (5 V, 3,3 V) au multimètre avant de raccorder des capteurs ou microcontrôleurs coûteux.",
        ],
        [
            "Aucune chute en mode courant-limité (CC) inattendue et rails de tension dans ±5 % de la valeur cible.",
        ],
        [
            "SI l'alimentation bascule immédiatement en limitation de courant (CC) -> couper tout de suite et chercher un court-circuit ou composant monté à l'envers.",
        ],
        [
            "Ne jamais alimenter un prototype neuf directement sur une grosse batterie LiPo ou alimentation 10 A sans fusible ni limitation de courant.",
        ],
    ),

    # ------------------------------------------------------------------
    # 6. CYBERSÉCURITÉ & DROITS QUÉBEC (2)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_06_cyber_droits_qc",
        "CYBER_SECURITE",
        "Réaction 15 minutes après hameçonnage, mot de passe compromis ou fraude",
        ["hameconnage que faire", "phishing clique", "mot de passe compromis", "fraude bancaire", "compte pirate"],
        ["Un appareil sain et le numéro officiel inscrit AU DOS de votre carte bancaire"],
        [
            "Changer IMMÉDIATEMENT le mot de passe du compte touché ET de tout autre compte utilisant le même mot de passe (commencer par le courriel principal et la banque).",
            "Activer la double authentification (2FA par application d'authentification) et révoquer toutes les sessions actives ouvertes.",
            "Si une carte bancaire ou NIP a été saisi : appeler le numéro officiel au dos de la carte pour geler/remplacer la carte immédiatement.",
            "Vérifier dans votre boîte courriel qu'aucune règle de transfert automatique ou filtre caché n'a été ajouté par l'attaquant.",
            "Conserver captures d'écran/courriels et signaler si nécessaire (banque, Equifax/TransUnion pour alerte de fraude si NAS/identité exposés, Centre antifraude du Canada).",
        ],
        [
            "Mot de passe unique actif, 2FA activée, sessions étrangères déconnectées et aucune règle de transfert suspecte.",
        ],
        [
            "SI un logiciel inconnu a été téléchargé et exécuté -> déconnecter le PC d'Internet (Wi-Fi/Ethernet) et changer les mots de passe depuis un AUTRE appareil sain.",
        ],
        [
            "Ne jamais rappeler un numéro affiché dans un texto/courriel suspect ni payer une rançon/menace par urgence.",
            "Ne jamais réutiliser une variante proche de l'ancien mot de passe compromis.",
        ],
    ),
    _mk(
        "playbook_or_06_cyber_droits_qc",
        "DROITS_QC",
        "Contester une hausse de loyer au Québec (Procédure TAL)",
        ["contester hausse de loyer", "refuser augmentation loyer", "procedure tal loyer", "hausse loyer quebec"],
        ["Votre bail actuel", "L'avis écrit d'augmentation du locateur", "Outil de calcul officiel du TAL"],
        [
            "Vérifier la validité et le délai de l'avis reçu (pour un bail de 12 mois, le locateur doit l'envoyer entre 3 et 6 mois avant la fin du bail).",
            "Calculer la hausse raisonnable estimée avec la grille du TAL et vos charges réelles (chauffage inclus ou non, taxes, travaux majeurs documentés).",
            "Envoyer votre réponse écrite DANS LE MOIS suivant la réception de l'avis en cochant clairement : « Je refuse la modification ET je renouvelle mon bail ».",
            "Conserver une PREUVE DE RÉCEPTION irréfutable (courrier recommandé, remise en main propre signée/datée, ou accusé écrit du locateur).",
            "Attendre la suite : vous restez dans le logement ; si le locateur veut imposer la hausse, c'est à LUI de déposer une demande de fixation au TAL dans le mois suivant votre refus.",
        ],
        [
            "Réponse envoyée dans le délai strict de 1 mois avec preuve de réception archivée.",
        ],
        [
            "SI vous ne répondez pas dans le mois suivant l'avis -> la loi considère automatiquement que vous avez accepté la hausse.",
            "SI le locateur ouvre un dossier au TAL -> demander ses factures justificatives et présenter vos chiffres calmement à l'audience.",
        ],
        [
            "Ne jamais croire que refuser une hausse vous oblige à déménager (l'article 1945 C.c.Q. garantit votre droit au maintien dans les lieux).",
            "Ne jamais se contenter d'un refus verbal par téléphone sans trace écrite datée.",
        ],
    ),
]


from professeur_playbooks_or_vague2 import PLAYBOOKS_OR_VAGUE2

CATALOGUE_PLAYBOOKS_OR.extend(PLAYBOOKS_OR_VAGUE2)


def forger_et_sceller_playbooks_or(
    mem_proc: MemoireProceduraleMmap,
    out_dir: pathlib.Path = PLAYBOOKS_OR_DIR,
) -> Dict[str, Any]:
    """Grave les 40 Playbooks OR et exporte les 10 cartouches `.jsonl` scellées SHA-256."""
    cartouches_noms: List[str] = []
    for proc in CATALOGUE_PLAYBOOKS_OR:
        mem_proc.graver_1shot(proc, force_or=True)
        if proc.cartouche not in cartouches_noms:
            cartouches_noms.append(proc.cartouche)

    exports = [mem_proc.exporter_cartouche_jsonl(c, out_dir=out_dir) for c in cartouches_noms]
    return {
        "nb_cartouches": len(exports),
        "total_procedures": sum(e["nb_procedures"] for e in exports),
        "exports": exports,
    }


if __name__ == "__main__":
    store = _HERE / "memoire_procedurale"
    mp = MemoireProceduraleMmap(store)
    try:
        res = forger_et_sceller_playbooks_or(mp)
        print("=" * 96)
        print(f"📋 PLAYBOOKS OPÉRATIONNELS OR SCELLÉS : {res['nb_cartouches']} cartouches · {res['total_procedures']} procédures")
        print("=" * 96)
        for e in res["exports"]:
            print(f"  - {e['cartouche']:32s} | {e['nb_procedures']:2d} procédures | SHA-256={e['sha256'][:16]}")
    finally:
        mp.close()
