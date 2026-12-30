#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Les 6 Cartouches Fondatrices `OR` Curatées par le Professeur (`professeur_cartouches_or.py`).

Zéro fourre-tout · Zéro bruit · 100 % 2D (Vertical CDDI + Horizontal causal/opposition)
+ Brûlures `M-` (Règle du Feu anti-mythes) + Protection ×4 (`validations_reelles = 3`).

Cartouches scellées :
  1. `or_01_informatique_systemes`  (16 fiches · matériel, OS, mémoire, réseau, SQL)
  2. `or_02_code_ingenierie`        (14 fiches · Python, C99, Git, tests, architecture)
  3. `or_03_physique_energie`       (14 fiches · thermodynamique, électricité, ondes, lois)
  4. `or_04_logique_esprit_critique`(14 fiches · sophismes, biais, falsification, méthode)
  5. `or_05_securite_sante_qc`      (14 fiches · premiers soins, cybersécurité, hiver QC)
  6. `or_06_alix_logomate_canon`    (12 fiches · architecture 0-token, PSI, TH117, TH53-55)
"""

from __future__ import annotations

import pathlib
import sys
from typing import Dict, List, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal
from cartouches_or import CARTOUCHES_DIR, exporter_cartouche_jsonl, installer_toutes_cartouches_or
from mmap_conceptuel_2d import SubstratConceptuelMmap


def _f(
    echelle: str,
    contexte: str,
    concept: str,
    cl: List[str],
    dims: List[str],
    dets: List[str],
    inds: List[str],
    horiz: List[Tuple[str, str, str]],
    brules: List[str],
) -> FicheConcept2D:
    return FicheConcept2D(
        echelle=echelle,
        contexte=contexte,
        stockage="DURABLE",
        concept=concept,
        champ_lexical=cl,
        vertical=AxeVerticalCDDI(dimensions=dims, determinants=dets, indicateurs=inds),
        horizontal=[LienHorizontal(r, c, d) for r, c, d in horiz],
        brules=brules,
        provenance="CARTOUCHE_OR/PROFESSEUR",
        validations_reelles=3,
    )


# ==============================================================================
# CARTOUCHE OR #1 — INFORMATIQUE, MATÉRIEL & SYSTÈMES (16 FICHES)
# ==============================================================================
OR_01_INFORMATIQUE_SYSTEMES: List[FicheConcept2D] = [
    _f(
        "MATERIEL", "COMPARAISON", "RAM",
        ["ram", "memoire vive", "memoire volatile", "barrette ram"],
        ["mémoire de travail rapide et volatile utilisée par les programmes actifs"],
        ["effacement complet des données dès que le courant coupe"],
        ["temps d'accès de l'ordre de dizaines de nanosecondes"],
        [("OPPOSE", "SSD", "la RAM travaille très vite mais oublie à l'arrêt, alors que le SSD conserve les fichiers durablement")],
        ["la RAM garde les fichiers après extinction du PC", "ajouter de la RAM augmente l'espace de stockage de fichiers"],
    ),
    _f(
        "MATERIEL", "COMPARAISON", "SSD",
        ["ssd", "nvme", "disque ssd", "stockage flash", "disque dur"],
        ["stockage persistant à mémoire flash qui conserve les données hors tension"],
        ["accès aléatoires rapides sans pièces mécaniques mobiles"],
        ["débits séquentiels en Go/s sur bus NVMe"],
        [("OPPOSE", "RAM", "le SSD est persistant mais nettement plus lent en accès aléatoire que la RAM vive")],
        ["un SSD remplace la mémoire vive RAM", "le NVMe est aussi rapide que la RAM en latence"],
    ),
    _f(
        "MATERIEL", "DIAGNOSTIC", "RAID",
        ["raid", "grappe raid", "disques en miroir", "redondance disque"],
        ["mécanisme de redondance matérielle répartissant les données sur plusieurs disques"],
        ["continuité de service immédiate si un disque tombe en panne physique"],
        ["reconstruction automatique après remplacement du disque défaillant"],
        [("OPPOSE", "Sauvegarde 3-2-1", "le RAID protège contre une panne disque mais réplique instantanément une suppression par erreur ou un rançongiciel")],
        ["le RAID remplace une vraie sauvegarde", "avec du RAID on ne perd jamais ses fichiers par erreur"],
    ),
    _f(
        "MATERIEL", "EXPLICATION", "Cache CPU",
        ["cache cpu", "cache l1", "cache l2", "cache l3", "memoire cache"],
        ["petite mémoire SRAM ultra-rapide collée aux cœurs du processeur pour éviter d'attendre la RAM"],
        ["hiérarchie stricte où L1 est minuscule et instantané tandis que L3 est plus vaste et un peu plus lent"],
        ["taux de succès cache hit et latence en cycles d'horloge"],
        [("CAUSE", "Performance CPU", "un bon taux de cache hit accélère les boucles critiques d'un facteur dix à cent")],
        ["le cache L3 est plus rapide que le cache L1"],
    ),
    _f(
        "MATERIEL", "COMPARAISON", "CPU vs GPU vs NPU",
        ["cpu", "gpu", "npu", "processeur", "carte graphique", "accelerateur"],
        ["trois puces complémentaires spécialisées pour le séquentiel, le calcul massif parallèle et l'inférence basse consommation"],
        ["le CPU excelle en branchements complexes, le GPU en milliers de calculs parallèles et le NPU en matrices basse puissance"],
        ["latence par opération, débit matriciel en TOPS et enveloppe thermique en watts"],
        [("OPPOSE", "CPU", "multiplier les cœurs GPU n'accélère pas un code purement séquentiel dépendant d'étapes successives")],
        ["un GPU est toujours plus rapide qu'un CPU pour n'importe quelle tâche"],
    ),
    _f(
        "MATERIEL", "EXPLICATION", "mmap",
        ["mmap", "memory map", "zero-copy", "projection memoire"],
        ["mécanisme système qui projette un fichier disque directement dans l'espace d'adressage virtuel du processus"],
        ["l'OS ne charge en RAM que les pages de 4 Ko réellement touchées sans tout copier"],
        ["accès quasi instantané sur de gros fichiers avec empreinte RAM minimale"],
        [("RESOUT", "Saturation RAM", "mmap permet de manipuler des bases ou graphes de plusieurs gigaoctets sans tout charger en mémoire")],
        ["mmap charge obligatoirement tout le fichier en RAM dès l'ouverture"],
    ),
    _f(
        "MATERIEL", "DIAGNOSTIC", "Swap et mémoire virtuelle",
        ["swap", "memoire virtuelle", "pagination", "thrashing"],
        ["extension de la mémoire vive sur le disque utilisée par le système quand la RAM physique déborde"],
        ["déplacement des pages inactives sur SSD pour éviter un plantage OOM immédiat"],
        ["effondrement des performances dès que le système pagine en continu"],
        [("CAUSE", "Ralentissement brutal", "un excès de swap sur disque fige la machine même avec un processeur rapide")],
        ["le swap rend la machine aussi rapide que d'avoir plus de RAM"],
    ),
    _f(
        "CODE", "COMPARAISON", "Processus vs Thread",
        ["processus", "thread", "fil d'execution", "memoire partagee"],
        ["deux unités d'exécution distinctes par l'isolation de leur espace mémoire"],
        ["un processus a sa propre mémoire isolée alors que les threads d'un même processus partagent la mémoire"],
        ["coût de création, isolation des crashs et besoin de synchronisation"],
        [("CAUSE", "Condition de course", "le partage mémoire entre threads impose des verrous ou des structures atomiques")],
        ["les threads sont isolés en mémoire comme des processus séparés"],
    ),
    _f(
        "CODE", "DIAGNOSTIC", "Mutex et Deadlock",
        ["mutex", "verrou", "section critique", "deadlock", "interblocage", "data race"],
        ["verrou d'exclusion mutuelle garantissant qu'un seul thread accède à une ressource partagée à la fois"],
        ["ordre d'acquisition cohérent indispensable pour éviter l'interblocage circulaire entre deux threads"],
        ["absence de corruption mémoire et de blocage figé sous charge concurrente"],
        [("RESOUT", "Data race", "un mutex empêche les écritures concurrentes corrompues mais introduit un risque de deadlock si deux verrous sont pris en ordre inverse")],
        ["un mutex élimine automatiquement tout risque de deadlock", "un mutex accélère le parallélisme sans coût"],
    ),
    _f(
        "MATERIEL", "COMPARAISON", "TCP vs UDP",
        ["tcp", "udp", "protocole reseau", "paquets", "transport reseau"],
        ["deux protocoles de transport réseau arbitrant entre fiabilité garantie et latence minimale"],
        ["TCP garantit l'ordre et la retransmission des paquets perdus tandis qu'UDP envoie sans accusé de réception"],
        ["taux de perte tolérable, latence bout-en-bout et surcharge d'en-tête"],
        [("OPPOSE", "UDP", "TCP convient aux fichiers et pages web alors qu'UDP convient à la voix, à la vidéo en direct et aux jeux")],
        ["UDP garantit que tous les paquets arrivent dans l'ordre"],
    ),
    _f(
        "MATERIEL", "EXPLICATION", "DNS",
        ["dns", "nom de domaine", "resolution dns", "adresse ip"],
        ["annuaire distribué qui traduit un nom de domaine lisible en adresse IP numérique"],
        ["mise en cache hiérarchique régie par une durée de vie TTL"],
        ["temps de résolution en millisecondes et propagation des enregistrements"],
        [("CAUSE", "Panne apparente", "un serveur DNS défaillant rend tout le web inaccessible même quand la connexion IP fonctionne")],
        ["le DNS chiffre tout le trafic internet par défaut"],
    ),
    _f(
        "CODE", "EXPLICATION", "HTTP/2 et TLS",
        ["http/2", "http2", "https", "tls", "ssl", "multiplexage"],
        ["couche web moderne combinant multiplexage de requêtes sur une seule connexion TCP et chiffrement bout-en-bout"],
        ["suppression du blocage en tête de file HTTP et authentification cryptographique du serveur par certificat"],
        ["nombre de flux simultanés et validité du certificat TLS"],
        [("RESOUT", "Écoute réseau", "TLS protège la confidentialité et l'intégrité des échanges sur les réseaux non fiables")],
        ["HTTP/2 ouvre une nouvelle connexion TCP séparée pour chaque requête"],
    ),
    _f(
        "CODE", "EXPLICATION", "Conteneur Docker",
        ["docker", "conteneur", "container", "namespace", "image docker"],
        ["processus isolé par les namespaces et cgroups du noyau hôte embarquant ses dépendances applicatives"],
        ["isolation légère partageant le noyau Linux de l'hôte contrairement à une machine virtuelle complète"],
        ["démarrage en une fraction de seconde et reproductibilité de l'environnement"],
        [("OPPOSE", "Machine virtuelle", "un conteneur est beaucoup plus léger qu'une VM mais partage le noyau de la machine hôte")],
        ["un conteneur Docker embarque un noyau de système d'exploitation complet comme une VM"],
    ),
    _f(
        "CODE", "DIAGNOSTIC", "Index SQL et B-Tree",
        ["index sql", "b-tree", "base de donnees", "requete sql", "cle primaire"],
        ["structure triée auxiliaire permettant à une base de données de trouver une ligne en temps logarithmique sans lire toute la table"],
        ["compromis entre lectures sélectives ultra-rapides et coût supplémentaire à chaque écriture"],
        ["plan d'exécution utilisant Index Seek plutôt que Full Table Scan"],
        [("CAUSE", "Ralentissement écriture", "ajouter des index inutiles alourdit les insertions, les mises à jour et l'espace disque")],
        ["un index SQL accélère toujours toutes les requêtes y compris les écritures", "une clé primaire SQL peut contenir des valeurs NULL"],
    ),
    _f(
        "CODE", "EXPLICATION", "SQLite WAL et ACID",
        ["sqlite", "wal", "acid", "transaction", "journalisation"],
        ["mode de journalisation Write-Ahead Logging garantissant des transactions atomiques durables sans bloquer les lecteurs"],
        ["les écritures s'ajoutent séquentiellement dans le journal WAL pendant que les lectures continuent en parallèle"],
        ["intégrité complète après coupure de courant et zéro verrouillage en lecture"],
        [("RESOUT", "Corruption après crash", "le mode WAL assure la durabilité ACID tout en multipliant le débit concurrent")],
        ["SQLite ne supporte pas les transactions ACID fiables"],
    ),
    _f(
        "MATERIEL", "EXPLICATION", "Loi d'Amdahl",
        ["loi d'amdahl", "amdahl", "parallelisme", "scalabilite", "goulot sequentiel"],
        ["loi mathématique qui borne l'accélération maximale d'un programme par sa fraction strictement séquentielle"],
        ["même avec mille processeurs, une portion séquentielle de dix pour cent plafonne le gain global à dix fois"],
        ["ratio temps séquentiel sur temps total du profil d'exécution"],
        [("CAUSE", "Rendement décroissant", "ajouter des cœurs ne règle jamais un goulot séquentiel non parallélisé")],
        ["doubler le nombre de cœurs CPU double toujours la vitesse de n'importe quel programme"],
    ),
]

# ==============================================================================
# CARTOUCHE OR #2 — CODE, DEBUG & INGÉNIERIE LOGICIELLE (14 FICHES)
# ==============================================================================
OR_02_CODE_INGENIERIE: List[FicheConcept2D] = [
    _f(
        "CODE", "DIAGNOSTIC", "KeyError",
        ["keyerror", "cle manquante", "dictionnaire python", "dict.get"],
        ["exception Python levée à l'exécution lorsqu'on accède à une clé absente d'un dictionnaire"],
        ["accès direct par crochets sans vérification préalable de l'existence de la clé"],
        ["traceback affichant KeyError suivi du nom exact de la clé introuvable"],
        [("RESOUT", "dict.get()", "utiliser dict.get(cle, defaut) ou vérifier 'cle in d' évite le plantage net")],
        ["KeyError est une erreur de syntaxe Python"],
    ),
    _f(
        "CODE", "DIAGNOSTIC", "Aliasing de liste 2D Python",
        ["aliasing", "grille 2d", "copie superficielle", "shallow copy", "liste imbriquee"],
        ["piège Python où `[[0]*w]*h` duplique h fois la référence vers la même sous-liste en mémoire"],
        ["modifier une seule cellule modifie toute la colonne simultanément par référence partagée"],
        ["identifiant `id(g[0]) == id(g[1])` identique entre deux rangées"],
        [("RESOUT", "Compréhension de liste", "écrire `[[0]*w for _ in range(h)]` alloue une rangée indépendante par ligne")],
        ["`[[0]*w]*h` crée des lignes indépendantes en Python"],
    ),
    _f(
        "CODE", "DIAGNOSTIC", "Encodage UTF-8",
        ["utf-8", "utf8", "encodage", "mojibake", "accents corrompus", "latin-1"],
        ["encodage universel à longueur variable représentant tous les caractères Unicode tout en restant compatible ASCII"],
        ["les caractères corrompus apparaissent quand un fichier écrit en UTF-8 est relu en Latin-1 ou CP1252"],
        ["présence de séquences brisées comme `Ã©` à la place de `é`"],
        [("RESOUT", "encoding='utf-8'", "spécifier explicitement `encoding='utf-8'` à l'ouverture évite les écarts entre Windows et Linux")],
        ["UTF-8 utilise toujours exactement un octet par caractère"],
    ),
    _f(
        "CODE", "EXPLICATION", "Idempotence réseau",
        ["idempotence", "reessai reseau", "retry", "doublon paiement", "cle idempotence"],
        ["propriété d'une opération qui produit exactement le même état final qu'elle soit exécutée une fois ou plusieurs fois"],
        ["indispensable dès qu'un client réessaie une requête après un timeout réseau incertain"],
        ["absence de double débit ou de création en double lors d'un retry"],
        [("RESOUT", "Doublons réseau", "attacher une clé d'idempotence unique à chaque commande rend les réessais sans danger")],
        ["une requête HTTP POST est idempotente par défaut"],
    ),
    _f(
        "CODE", "COMPARAISON", "Complexité O(1) vs O(N) vs O(N2)",
        ["complexite", "grand o", "o(1)", "o(n)", "o(n2)", "scalabilite algorithmique"],
        ["mesure de la croissance du temps de calcul ou de la mémoire en fonction de la taille N des données"],
        ["un algorithme O(N²) explose dès quelques dizaines de milliers d'éléments alors qu'O(1) ou O(log N) reste plat"],
        ["doublement de N multipliant le temps par 1 en O(1), par 2 en O(N) et par 4 en O(N²)"],
        [("CAUSE", "Effondrement à l'échelle", "une boucle imbriquée invisible sur un petit test devient un mur à dix mille entrées")],
        ["un algorithme O(N²) est acceptable dès qu'il tourne vite sur cent éléments"],
    ),
    _f(
        "CODE", "DIAGNOSTIC", "Git force push et branches protégées",
        ["git push", "force push", "branche main", "rebase", "protection de branche"],
        ["mécanisme de contrôle de version qui empêche la réécriture destructive de l'historique partagé sur `main`"],
        ["un `git push --force` sur une branche partagée écrase les commits des autres contributeurs"],
        ["rejet serveur `protected branch hook declined` lors d'un push direct"],
        [("RESOUT", "Branche de travail", "créer une branche dédiée puis fusionner par pull request préserve un historique propre")],
        ["git force push est toujours sans danger sur la branche main"],
    ),
    _f(
        "CODE", "COMPARAISON", "Tests unitaires vs Tests d'intégration",
        ["test unitaire", "test d'integration", "suite de tests", "regression"],
        ["deux niveaux complémentaires de vérification couvrant les pièces isolées puis leur assemblage réel"],
        ["les tests unitaires détectent vite un bug local tandis que l'intégration expose les failles d'interface et de config"],
        ["taux de bugs attrapés avant mise en production"],
        [("OPPOSE", "Test d'intégration", "avoir 100 % de tests unitaires verts ne prouve jamais que les modules communiquent correctement ensemble")],
        ["les tests unitaires remplacent complètement les tests d'intégration"],
    ),
    _f(
        "CODE", "DECISION", "Profilage avant optimisation",
        ["profilage", "profiler", "optimisation prematuree", "goulot d'etranglement", "benchmark"],
        ["discipline d'ingénierie exigeant de mesurer où passe réellement le temps CPU ou I/O avant de réécrire du code"],
        ["l'intuition se trompe presque toujours sur le vrai goulot d'étranglement d'un programme"],
        ["flamegraph ou temps cumulé par fonction sur une charge réaliste"],
        [("RESOUT", "Optimisation inutile", "mesurer d'abord concentre l'effort sur les 5 % du code qui consomment 90 % du temps")],
        ["optimiser avant de mesurer fait toujours gagner du temps"],
    ),
    _f(
        "CODE", "DIAGNOSTIC", "Injection SQL",
        ["injection sql", "sql injection", "requete parametree", "securite sql"],
        ["faille critique où une entrée utilisateur concaténée directement dans une requête SQL modifie la commande exécutée"],
        ["mélange entre le code SQL et les données utilisateur non séparées"],
        ["caractères comme `' OR 1=1 --` capables de contourner un filtre"],
        [("RESOUT", "Requête paramétrée", "utiliser des marqueurs `?` ou requêtes préparées sépare strictement données et instructions")],
        ["échapper manuellement les apostrophes suffit toujours contre l'injection SQL"],
    ),
    _f(
        "CODE", "COMPARAISON", "JSON vs Format binaire",
        ["json", "protobuf", "messagepack", "format binaire", "serialisation"],
        ["format d'échange textuel lisible par l'humain opposé aux formats binaires compacts et rapides à parser"],
        ["JSON privilégie la lisibilité et l'interopérabilité web au prix d'une taille et d'un parsing plus lourds"],
        ["octets transmis sur le fil et temps de désérialisation"],
        [("OPPOSE", "Format binaire", "pour les données massives ou la haute fréquence, un format binaire ou mmap bat largement le JSON")],
        ["JSON est un format binaire compact"],
    ),
    _f(
        "CODE", "COMPARAISON", "Monolithe vs Microservices",
        ["monolithe", "microservices", "architecture logicielle", "couplage"],
        ["choix d'architecture entre un déploiement unifié simple et un ensemble de services communiquant par le réseau"],
        ["chaque microservice ajoute latence réseau, pannes partielles, déploiements distribués et observabilité lourde"],
        ["taille réelle de l'équipe et indépendance des cycles de mise en production"],
        [("CAUSE", "Complexité distribuée", "découper en microservices pour une petite équipe ralentit le développement au lieu de l'accélérer")],
        ["les microservices sont toujours meilleurs qu'un monolithe bien découpé"],
    ),
    _f(
        "CODE", "EXPLICATION", "Rust et Borrow Checker",
        ["rust", "borrow checker", "data race", "surete memoire", "ownership"],
        ["système d'analyse statique qui garantit la sûreté mémoire et l'absence de data races dès la compilation sans garbage collector"],
        ["règles strictes de propriété : plusieurs lecteurs immuables ou un seul écrivain exclusif à la fois"],
        ["zéro pointeur pendouillant et zéro pause GC en exécution"],
        [("RESOUT", "Fuites et data races", "le borrow checker déplace les bugs mémoire coûteux de la production vers la compilation")],
        ["Rust utilise un garbage collector en arrière-plan pour gérer la mémoire"],
    ),
    _f(
        "CODE", "COMPARAISON", "Webhook vs Polling",
        ["webhook", "polling", "requete entrante", "evenement http"],
        ["mécanisme événementiel où un service externe pousse une requête HTTP entrante vers ton serveur dès qu'un événement survient"],
        ["évite d'interroger sans cesse une API dans le vide mais exige de vérifier la signature cryptographique reçue"],
        ["latence de notification immédiate et nombre d'appels inutiles évités"],
        [("OPPOSE", "Polling", "un webhook réagit en temps réel sans gaspiller de requêtes, à condition de gérer les réessais idempotents")],
        ["un webhook est une requête sortante que ton serveur envoie pour demander des nouvelles"],
    ),
    _f(
        "CODE", "DIAGNOSTIC", "Off-by-one et bornes de boucle",
        ["off-by-one", "indexerror", "boucle for", "borne", "dernier element"],
        ["erreur de décalage d'une unité aux limites d'un tableau ou d'une boucle, causant un élément sauté ou un débordement"],
        ["confusion entre indexation commençant à zéro, intervalle exclusif `<` et inclusif `<=`"],
        ["dernier élément manquant ou exception `IndexError` sur un cas limite vide ou de taille 1"],
        [("RESOUT", "Tests aux bornes", "tester systématiquement les cas taille 0, taille 1 et dernier élément élimine les décalages de borne")],
        ["si une boucle fonctionne sur une liste de dix éléments, elle fonctionne forcément sur une liste vide"],
    ),
]

# ==============================================================================
# CARTOUCHE OR #3 — PHYSIQUE, THERMODYNAMIQUE & ÉNERGIE (14 FICHES)
# ==============================================================================
OR_03_PHYSIQUE_ENERGIE: List[FicheConcept2D] = [
    _f(
        "PHYSIQUE", "EXPLICATION", "Loi des gaz parfaits",
        ["gaz parfaits", "pv=nrt", "pression", "temperature", "volume constant", "gay-lussac"],
        ["équation d'état `P·V = n·R·T` reliant pression, volume, quantité de matière et température absolue d'un gaz"],
        ["à volume et quantité constants, pression et température absolue varient dans le même sens (`dP/dT > 0`)"],
        ["hausse proportionnelle de la pression quand la température en kelvins augmente en enceinte fermée"],
        [("CAUSE", "Hausse de pression", "chauffer un gaz dans un récipient fermé augmente directement sa pression interne")],
        ["si la température augmente à volume constant, la pression baisse"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Deuxième principe et Entropie",
        ["entropie", "deuxieme principe", "thermodynamique", "irreversibilite", "carnot"],
        ["loi physique stipulant que l'entropie d'un système isolé ne peut jamais diminuer lors d'une transformation réelle"],
        ["toute conversion d'énergie thermique en travail mécanique subit une perte irréversible en chaleur dissipée"],
        ["rendement maximal borné par le rendement de Carnot `1 - T_froid / T_chaud`"],
        [("CAUSE", "Impossibilité du mouvement perpétuel", "aucune machine cyclique ne peut convertir 100 % de chaleur en travail ni créer de l'énergie ex nihilo")],
        ["une machine surunitaire ou à mouvement perpétuel peut produire plus d'énergie qu'elle n'en consomme"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Thermopompe",
        ["thermopompe", "pompe a chaleur", "cop", "fluide frigorigene", "chauffage"],
        ["appareil thermodynamique qui déplace la chaleur d'un milieu froid vers un milieu chaud au lieu de la créer par résistance"],
        ["un cycle compression-détente permet de transférer 2 à 4 fois plus d'énergie thermique que l'électricité consommée (COP > 1)"],
        ["coefficient de performance COP qui baisse quand la température extérieure chute fortement"],
        [("OPPOSE", "Plinthe électrique", "la thermopompe transporte de la chaleur existante alors qu'une plinthe convertit l'électricité avec un COP plafonné à 1")],
        ["une thermopompe viole la conservation de l'énergie parce que son COP dépasse 1", "une thermopompe fabrique de la chaleur à partir de rien"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Loi d'Ohm et Puissance électrique",
        ["loi d'ohm", "u=ri", "resistance", "courant", "tension", "puissance electrique"],
        ["relations fondamentales `U = R·I` et `P = U·I = R·I²` reliant tension, courant, résistance et dissipation thermique"],
        ["doubler le courant dans un câble quadruple les pertes par effet Joule (`R·I²`)"],
        ["chute de tension et échauffement des conducteurs sous fort ampérage"],
        [("CAUSE", "Transport haute tension", "élever la tension réduit le courant nécessaire pour la même puissance et divise drastiquement les pertes en ligne")],
        ["augmenter la résistance à tension constante fait augmenter le courant"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Condensateur",
        ["condensateur", "capacite", "farad", "dielectrique", "filtrage electrique"],
        ["composant électrique passif qui stocke de l'énergie dans un champ électrostatique entre deux armatures séparées par un isolant"],
        ["s'oppose aux variations brusques de tension et laisse passer le courant alternatif tout en bloquant le continu"],
        ["capacité en farads et constante de temps `tau = R·C`"],
        [("RESOUT", "Parasites de tension", "un condensateur de découplage lisse instantanément les appels de courant sur une carte électronique")],
        ["un condensateur laisse passer le courant continu en régime permanent"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Transistor et Semi-conducteur",
        ["transistor", "semi-conducteur", "mosfet", "silicium", "commutation"],
        ["composant à semi-conducteur agissant comme un interrupteur électronique ultra-rapide ou un amplificateur piloté par un faible signal"],
        ["le dopage contrôlé du silicium permet de basculer entre état conducteur et isolant des milliards de fois par seconde"],
        ["finesse de gravure, tension de seuil et chaleur dissipée par commutation"],
        [("CAUSE", "Calcul numérique", "l'assemblage de milliards de transistors en portes logiques forme les CPU, GPU et mémoires modernes")],
        ["un semi-conducteur conduit toujours aussi bien qu'un métal pur à toute température"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Effet Doppler",
        ["effet doppler", "doppler", "frequence", "onde sonore", "decalage spectral"],
        ["décalage apparent de la fréquence d'une onde lorsque la source et l'observateur se rapprochent ou s'éloignent"],
        ["les fronts d'onde se compriment à l'approche (son plus aigu / décalage vers le bleu) et s'étirent à l'éloignement"],
        ["écart de fréquence proportionnel à la vitesse relative entre source et récepteur"],
        [("IMPLIQUE", "Radar et astronomie", "la mesure du décalage Doppler permet de calculer la vitesse d'un véhicule, d'un orage ou d'une galaxie")],
        ["l'effet Doppler change la fréquence réelle émise par la source elle-même"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Inertie et Lois de Newton",
        ["inertie", "lois de newton", "f=ma", "masse", "acceleration"],
        ["tendance d'un corps à conserver son état de repos ou de mouvement rectiligne uniforme en l'absence de force nette"],
        ["la masse mesure directement la résistance d'un objet à toute variation de vitesse (`F = m·a`)"],
        ["distance de freinage proportionnelle au carré de la vitesse"],
        [("CAUSE", "Distance d'arrêt", "doubler la vitesse d'un véhicule quadruple l'énergie cinétique à dissiper au freinage")],
        ["un objet en mouvement dans le vide spatial a besoin d'une force continue pour ne pas ralentir"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Supraconductivité et Effet Meissner",
        ["supraconductivite", "supraconducteur", "effet meissner", "hts", "resistance nulle"],
        ["état quantique macroscopique où un matériau conduit le courant électrique avec une résistance strictement nulle et expulse le champ magnétique"],
        ["exige de rester sous une température critique, un champ magnétique critique et un courant critique"],
        ["courant persistant sans perte Joule et lévitation magnétique par effet Meissner"],
        [("RESOUT", "Pertes magnétiques", "les bobines supraconductrices HTS génèrent des champs magnétiques intenses sans fondre par effet Joule")],
        ["un supraconducteur reste supraconducteur quel que soit le courant ou le champ magnétique qu'on lui impose"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Onduleur photovoltaïque",
        ["onduleur", "onduleur photovoltaique", "courant continu", "courant alternatif", "panneau solaire"],
        ["convertisseur électronique qui transforme le courant continu des panneaux solaires ou batteries en courant alternatif synchronisé au réseau"],
        ["un suivi MPPT optimise en continu le point de puissance maximale selon l'ensoleillement"],
        ["rendement de conversion typique de 95 à 98 % et température interne maîtrisée"],
        [("CAUSE", "Coupure thermique", "une mauvaise ventilation fait surchauffer l'onduleur et déclenche son arrêt de sécurité")],
        ["un panneau solaire produit directement du courant alternatif 120V utilisable dans une prise"],
    ),
    _f(
        "PHYSIQUE", "COMPARAISON", "Conduction, Convection et Rayonnement",
        ["conduction", "convection", "rayonnement", "transfert thermique", "isolation"],
        ["trois modes physiques distincts de transfert de chaleur : par contact direct, par mouvement de fluide ou par ondes électromagnétiques"],
        ["seul le rayonnement infrarouge ou solaire traverse le vide spatial sans aucun support matériel"],
        ["conductivité thermique du matériau, vitesse du fluide et émissivité de surface"],
        [("RESOUT", "Pertes thermiques", "un thermos sous vide coupe conduction et convection tandis que sa paroi argentée réfléchit le rayonnement")],
        ["la chaleur ne peut pas se propager dans le vide spatial"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Loi de Henry",
        ["loi de henry", "solubilite gaz", "co2 dissous", "degazage", "ocean"],
        ["loi physico-chimique indiquant que la quantité de gaz dissous dans un liquide est proportionnelle à sa pression partielle et diminue quand la température monte"],
        ["un liquide plus chaud retient moins de gaz dissous comme le CO2 ou l'oxygène"],
        ["dégazage immédiat d'une boisson gazeuse tiède ou d'un océan qui se réchauffe"],
        [("CAUSE", "Dégazage thermique", "le réchauffement d'un liquide abaisse la solubilité des gaz et libère une fraction du gaz dissous")],
        ["un liquide plus chaud peut dissoudre davantage de gaz qu'un liquide froid"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Conservation de l'énergie",
        ["conservation energie", "premier principe", "energie libre", "rendement"],
        ["principe fondamental selon lequel l'énergie totale d'un système isolé reste constante : elle se transforme sans jamais se créer ni disparaître"],
        ["tout travail fourni par un appareil provient d'un réservoir d'énergie mesurable (chimique, électrique, thermique, nucléaire)"],
        ["bilan énergétique entrée = travail utile + pertes thermiques"],
        [("OPPOSE", "Énergie libre ex nihilo", "tout dispositif prétendant sortir plus de watts qu'il n'en reçoit viole le premier principe")],
        ["on peut créer de l'énergie gratuitement à partir de rien dans un système fermé"],
    ),
    _f(
        "PHYSIQUE", "EXPLICATION", "Photosynthèse",
        ["photosynthese", "chlorophylle", "glucose", "oxygene", "plante"],
        ["processus bioénergétique par lequel les plantes et algues convertissent l'énergie lumineuse, l'eau et le CO2 en matière organique et oxygène"],
        ["captation des photons par la chlorophylle dans les chloroplastes pour fixer le carbone"],
        ["consommation de CO2 le jour et production de biomasse et d'O2"],
        [("CAUSE", "Base des chaînes alimentaires", "la photosynthèse alimente l'essentiel de l'oxygène atmosphérique et de l'énergie biologique sur Terre")],
        ["les plantes tirent l'essentiel de leur masse solide de la terre du pot plutôt que du CO2 de l'air"],
    ),
]

# ==============================================================================
# CARTOUCHE OR #4 — LOGIQUE, MÉTHODE & ESPRIT CRITIQUE (14 FICHES)
# ==============================================================================
OR_04_LOGIQUE_ESPRIT_CRITIQUE: List[FicheConcept2D] = [
    _f(
        "HUMAIN", "DIAGNOSTIC", "Corrélation vs Causalité",
        ["correlation", "causalite", "variable confondante", "cause et effet"],
        ["distinction fondamentale entre deux phénomènes qui varient ensemble et un lien réel où l'un produit l'autre"],
        ["une troisième variable cachée ou une inversion de sens explique souvent une corrélation forte sans causalité directe"],
        ["présence d'un mécanisme physique testable ou d'une intervention contrôlée"],
        [("OPPOSE", "Causalité", "observer deux courbes qui montent ensemble ne prouve jamais que la première cause la seconde")],
        ["si deux phénomènes sont fortement corrélés, l'un cause forcément l'autre"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Falsifiabilité de Popper",
        ["falsifiabilite", "popper", "refutabilite", "methode scientifique", "test falsifiable"],
        ["critère épistémologique selon lequel une hypothèse scientifique doit exposer une prédiction risquée qu'une expérience pourrait réfuter"],
        ["une théorie qui s'accommode de n'importe quel résultat possible n'explique rien et reste infalsifiable"],
        ["énoncé clair du résultat précis qui forcerait à abandonner l'hypothèse"],
        [("RESOUT", "Auto-illusion", "chercher activement ce qui pourrait invalider son modèle protège mieux que de collectionner des confirmations")],
        ["une théorie est plus scientifique quand rien au monde ne peut jamais la contredire"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Loi de Goodhart",
        ["goodhart", "loi de goodhart", "metrique", "optimisation", "triche"],
        ["principe selon lequel lorsqu'une mesure devient un objectif à optimiser, elle cesse d'être une bonne mesure"],
        ["les systèmes optimisent le chiffre mesuré au détriment de la réalité utile derrière ce chiffre"],
        ["score qui grimpe artificiellement pendant que la qualité réelle sur le terrain stagne ou chute"],
        [("CAUSE", "Surapprentissage et triche", "juger un développeur au nombre de lignes de code produit du code gonflé et fragile")],
        ["améliorer un indicateur chiffré garantit toujours que la réalité sous-jacente s'améliore"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Biais du survivant",
        ["biais du survivant", "survivant", "selection", "exemples visibles"],
        ["erreur logique consistant à juger une règle uniquement sur les cas qui ont survécu en oubliant tous ceux qui ont disparu"],
        ["les échecs silencieux sortent du champ de vision et faussent radicalement la probabilité réelle de succès"],
        ["absence de dénominateur comptant le nombre total d'essais initiaux"],
        [("CAUSE", "Surestimation du succès", "copier les habitudes d'un gagnant sans compter ceux qui ont fait pareil et échoué induit en erreur")],
        ["étudier uniquement les entreprises qui ont réussi suffit pour connaître la recette garantie du succès"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Faux dilemme",
        ["faux dilemme", "polarisation binaire", "sophisme", "tiers exclu"],
        ["sophisme qui réduit artificiellement une situation complexe à seulement deux choix extrêmes en cachant les autres voies"],
        ["pression rhétorique forçant un camp alors que des compromis, hybrides ou troisièmes options existent"],
        ["formule fermée du type `soit A, soit B` sans preuve d'exhaustivité"],
        [("RESOUT", "Tiers inclus", "demander quelles troisième et quatrième options ont été retirées démonte instantanément le piège")],
        ["quand quelqu'un présente deux choix opposés, l'un des deux est forcément la seule bonne réponse"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Homme de paille",
        ["homme de paille", "strawman", "caricature", "sophisme"],
        ["sophisme qui consiste à déformer ou caricaturer l'argument de l'adversaire pour l'attaquer plus facilement"],
        ["on réfute une version ridicule que l'interlocuteur n'a jamais défendue"],
        ["impossibilité pour l'interlocuteur de reconnaître sa propre position dans le résumé adverse"],
        [("OPPOSE", "Principe de charité", "reformuler d'abord la version la plus solide de l'argument adverse avant de le tester")],
        ["attaquer une version exagérée d'une idée réfute l'idée originale"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Attaque ad hominem",
        ["ad hominem", "attaque personnelle", "attaque du porteur", "sophisme"],
        ["sophisme qui rejette une proposition en attaquant la personne qui la porte au lieu d'examiner la valeur de ses preuves"],
        ["confondre la crédibilité sociale ou morale d'un messager avec la vérité factuelle d'un énoncé"],
        ["disqualification par étiquette personnelle sans examen du raisonnement ni des données"],
        [("RESOUT", "Séparation fait/porteur", "tester l'argument indépendamment de qui le prononce préserve la rigueur")],
        ["si une personne a mauvaise réputation, tout fait qu'elle présente est automatiquement faux"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Biais de confirmation",
        ["biais de confirmation", "confirmation", "chambre d'echo", "croyance"],
        ["tendance cognitive à chercher, retenir et surpondérer les informations qui confirment nos croyances préalables"],
        ["filtrage inconscient qui balaie les contre-exemples tout en amplifiant le moindre indice favorable"],
        ["incapacité à citer un seul fait qui ferait changer d'avis"],
        [("RESOUT", "Red-teaming", "chercher délibérément les meilleurs arguments contre sa propre hypothèse corrige le biais")],
        ["être intelligent ou instruit immunise automatiquement contre le biais de confirmation"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Équivocation lexicale",
        ["equivocation", "glissement de sens", "homonyme", "double sens"],
        ["sophisme utilisant un même mot sous deux sens différents au cours d'un même raisonnement pour tirer une conclusion absurde"],
        ["changement silencieux de définition entre deux prémisses (comme confondre 'rare' et 'précieux')"],
        ["conclusion absurde qui s'effondre dès qu'on remplace le mot par sa définition précise"],
        [("RESOUT", "Définition explicite", "fixer un seul sens univoque par terme sur toute la chaîne logique ferme l'équivocation")],
        ["un même mot conserve toujours exactement le même sens logique d'une prémisse à l'autre"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Rasoir d'Ockham",
        ["rasoir d'ockham", "ockham", "parcimonie", "hypothese simple"],
        ["principe heuristique privilégiant, à pouvoir explicatif égal, l'hypothèse qui introduit le moins d'entités non prouvées"],
        ["sert à ordonner les pistes à tester en premier, jamais à prouver qu'une hypothèse complexe est impossible"],
        ["nombre de postulats gratuits nécessaires pour faire tenir une explication"],
        [("OPPOSE", "Preuve absolue", "le rasoir d'Ockham est une règle de priorité méthodologique, pas une loi physique infaillible")],
        ["l'explication la plus simple est mathématiquement garantie d'être toujours la vraie"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Guillotine de Hume",
        ["guillotine de hume", "is vs ought", "fait vs valeur", "normatif"],
        ["principe logique montrant qu'on ne peut jamais déduire une obligation morale ('ce qui doit être') uniquement de faits descriptifs ('ce qui est')"],
        ["tout jugement de valeur repose sur au moins une prémisse normative explicite ou implicite"],
        ["saut logique non justifié d'une statistique vers une injonction politique ou morale"],
        [("RESOUT", "Clarté normative", "rendre explicite l'objectif de valeur qu'on choisit clarifie immédiatement le débat")],
        ["une donnée factuelle pure dicte automatiquement ce qu'on doit faire moralement sans choix de valeur"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Paradoxe de Simpson",
        ["paradoxe de simpson", "simpson", "agregation statistique", "sous-groupes"],
        ["phénomène statistique où une tendance présente dans chaque sous-groupe s'inverse lorsqu'on agrège toutes les données ensemble"],
        ["tailles très inégales des sous-groupes ou variable confondante cachée dans la moyenne globale"],
        ["écart de signe entre les pourcentages stratifiés et le total agrégé"],
        [("RESOUT", "Stratification", "toujours contrôler la structure causale et les sous-groupes avant de conclure sur une moyenne globale")],
        ["une moyenne globale reflète toujours fidèlement la tendance à l'intérieur de chaque sous-groupe"],
    ),
    _f(
        "MACRO", "EXPLICATION", "Pluralisme épistémique de Laudan",
        ["laudan", "pluralisme epistemique", "cadre de recherche", "conflit de cadres"],
        ["architecture d'arbitrage qui maintient visibles plusieurs traditions de recherche concurrentes sur les questions ouvertes sans censure ni relativisme plat"],
        ["chaque cadre possède un siège révocable évalué sur sa capacité réelle à résoudre des problèmes empiriques"],
        ["distinction nette entre cadres actifs, cadres en probation et opinions hors preuve"],
        [("OPPOSE", "Consensus dogmatique", "exposer les deux pôles actifs d'un débat ouvert informe mieux qu'imposer une seule voix")],
        ["sur une question de société ouverte, il existe toujours un seul consensus indiscutable qui clôt le débat"],
    ),
    _f(
        "MACRO", "DIAGNOSTIC", "Les 9 Filtres de Clôture F1-F9",
        ["filtres de cloture", "f1-f9", "cloture epistemique", "appareil d'exclusion"],
        ["grille d'analyse de Christian Duguay identifiant neuf mécanismes rhétoriques ou institutionnels servant à clore un débat sans preuve empirique"],
        ["couvre la condamnation par décret, l'attaque du porteur, la pathologisation, le déclassement savant et la classification"],
        ["remplacement systématique de la démonstration factuelle par une étiquette disqualifiante"],
        [("RESOUT", "Censure déguisée", "nommer le mécanisme d'exclusion ramène la discussion sur les faits vérifiables sans valider ni rejeter a priori")],
        ["coller une étiquette comme 'non consensuel' remplace une réfutation empirique"],
    ),
]

# ==============================================================================
# CARTOUCHE OR #5 — SÉCURITÉ, PREMIERS SOINS & VIE QUÉBÉCOISE (14 FICHES)
# ==============================================================================
OR_05_SECURITE_SANTE_QC: List[FicheConcept2D] = [
    _f(
        "HUMAIN", "DIAGNOSTIC", "Brûlure thermique",
        ["brulure", "main brulee", "poele chaud", "premiers soins brulure"],
        ["lésion de la peau par chaleur nécessitant un refroidissement immédiat à l'eau fraîche courante pendant 15 à 20 minutes"],
        ["stopper la diffusion de chaleur dans les tissus profonds sans appliquer ni glace ni corps gras"],
        ["urgence médicale immédiate si étendue, profonde, blanche, noircie ou sur visage/mains/articulations"],
        [("RESOUT", "Aggravation thermique", "l'eau fraîche tempérée calme la douleur et limite la profondeur de la brûlure")],
        ["il faut mettre du beurre, de l'huile ou de la glace directement sur une brûlure"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Saignement de nez",
        ["saignement de nez", "epistaxis", "saigne du nez", "premiers soins nez"],
        ["hémorragie nasale bénigne dans la majorité des cas, arrêtée par compression ferme de la partie molle du nez tête penchée en avant"],
        ["maintenir la pression continue 10 à 15 minutes sans relâcher pour laisser le caillot se former"],
        ["consulter d'urgence si le saignement dépasse 20 minutes ou suit un choc crânien"],
        [("OPPOSE", "Tête en arrière", "pencher la tête en avant évite d'avaler le sang et de déclencher nausées ou suffocation")],
        ["il faut pencher la tête en arrière quand on saigne du nez"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Engelure par grand froid",
        ["engelure", "gelure", "doigts blancs", "engourdis dehors", "froid extreme"],
        ["gel localisé des tissus cutanés exposés au froid extrême nécessitant un réchauffement progressif à l'eau tiède sans frotter"],
        ["frotter la peau gelée ou la coller sur un radiateur brûlant déchire les cellules fragilisées"],
        ["peau blanche, cireuse, dure ou cloques imposant une consultation médicale urgente"],
        [("RESOUT", "Nécrose cutanée", "un bain d'eau tiède douce réchauffe uniformément sans aggraver les lésions cellulaires")],
        ["il faut frotter vigoureusement avec de la neige ou de l'eau très chaude sur une engelure"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Commotion cérébrale",
        ["commotion", "commotion cerebrale", "cogne la tete", "choc tete", "repete les questions"],
        ["traumatisme crânien fonctionnel imposant l'arrêt immédiat de l'activité et une surveillance médicale attentive"],
        ["répétition de questions, confusion, vomissements, somnolence croissante ou pupilles inégales sont des drapeaux rouges urgents"],
        ["symptômes pouvant apparaître immédiatement ou plusieurs heures après le choc"],
        [("CAUSE", "Second impact", "reprendre le jeu après un coup à la tête expose à des lésions cérébrales graves")],
        ["si quelqu'un n'a pas perdu connaissance après un coup à la tête, il ne peut pas avoir de commotion"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Casque de vélo après chute",
        ["casque de velo", "casque chute", "mousse eps", "securite velo"],
        ["équipement de protection à usage unique par choc dont la mousse EPS s'écrase pour absorber l'énergie cinétique"],
        ["la déformation interne de la mousse peut être invisible sous la coque plastique intacte"],
        ["remplacement systématique exigé après tout impact significatif de la tête"],
        [("RESOUT", "Traumatisme crânien", "un casque neuf intact garantit la pleine capacité d'absorption lors d'une chute")],
        ["un casque de vélo qui n'a pas de fissure visible après une chute sur la tête reste sécuritaire"],
    ),
    _f(
        "HUMAIN", "EXPLICATION", "Règle de sauvegarde 3-2-1",
        ["sauvegarde 3-2-1", "regle 3-2-1", "backup", "copie hors site", "photos cell"],
        ["stratégie de résilience exigeant 3 copies de tes données sur 2 supports différents dont 1 copie physiquement hors site"],
        ["protège simultanément contre la panne matérielle, la suppression accidentelle, le vol, l'incendie et les rançongiciels"],
        ["test réel de restauration périodique prouvant que la sauvegarde est lisible"],
        [("RESOUT", "Perte irréversible", "une copie hors ligne débranchée survit même à un chiffrement massif par rançongiciel")],
        ["une copie synchronisée en temps réel sur un seul disque suffit comme sauvegarde complète"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Mots de passe et 2FA",
        ["mot de passe", "gestionnaire de mots de passe", "2fa", "double authentification", "fuite de donnees"],
        ["hygiène d'authentification combinant un mot de passe unique par service et une vérification en deux étapes"],
        ["réutiliser le même mot de passe transforme une seule fuite sur un petit site en compromission de tous tes comptes"],
        ["zéro mot de passe partagé entre comptes critiques et 2FA par application ou clé matérielle"],
        [("RESOUT", "Credential stuffing", "des mots de passe uniques empêchent les pirates de réutiliser une fuite d'un site sur ta banque ou tes courriels")],
        ["utiliser le même bon mot de passe partout est sécuritaire tant qu'il est compliqué"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Hameçonnage et Arnaque urgente",
        ["hameconnage", "phishing", "arnaque", "lien suspect", "compte bloque"],
        ["tentative de vol d'identifiants exploitant la panique et la fausse urgence pour faire cliquer un faux lien"],
        ["une vraie institution attend toujours ; une arnaque presse pour court-circuiter ta vérification"],
        ["fermer le message et passer uniquement par l'application ou le numéro officiel indépendant"],
        [("RESOUT", "Vol de compte", "ne jamais se connecter depuis un lien reçu par texto ou courriel bloque 95 % des hameçonnages")],
        ["un courriel qui affiche l'adresse d'une banque ou son logo est forcément authentique"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Wi-Fi public",
        ["wifi public", "reseau cafe", "partage de connexion", "faux reseau"],
        ["point d'accès ouvert partagé exposant aux faux réseaux jumeaux malveillants et à l'interception de trafic non chiffré"],
        ["privilégier le partage de connexion cellulaire pour toute opération bancaire ou sensible"],
        ["vérification du cadenas HTTPS/TLS et désactivation de la connexion automatique aux réseaux ouverts"],
        [("RESOUT", "Interception locale", "le partage cellulaire ou un tunnel chiffré élimine le risque d'écoute locale au café")],
        ["le Wi-Fi gratuit d'un café protège automatiquement toutes les connexions bancaires"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Conduite sur glace noire",
        ["glace noire", "conduite hiver", "verglas", "pneus hiver", "distance freinage"],
        ["pellicule de glace transparente réduisant drastiquement l'adhérence des pneus sans signal visuel évident"],
        ["abaisser sa vitesse, allonger les distances et éviter tout coup de frein ou de volant brusque"],
        ["zones critiques sur les ponts, viaducs et par températures proches de 0 °C"],
        [("RESOUT", "Perte de contrôle", "regarder loin devant et relâcher doucement l'accélérateur permet de reprendre l'adhérence")],
        ["un véhicule 4x4 freine beaucoup plus court sur la glace qu'une traction avant"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Glace sur lac gelé",
        ["lac gele", "epaisseur glace", "marcher sur la glace", "securite glace"],
        ["surface hivernale dont la portance dépend de l'épaisseur de glace bleue claire et de l'absence de courants sous-jacents"],
        ["les embouchures de rivières, sources et redoux gardent des zones dangereusement minces même par grand froid"],
        ["vérification mesurée d'au moins 10 cm de glace claire pour marcher seul et pistes balisées"],
        [("CAUSE", "Rupture brutale", "une couche de neige lourde isole la glace et cache souvent une épaisseur trompeuse")],
        ["si le lac a l'air gelé depuis une semaine, on peut marcher partout dessus sans vérifier"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Dégât d'eau et Vanne principale",
        ["tuyau brise", "degat d'eau", "vanne principale", "fuite sous-sol"],
        ["urgence domestique où couper immédiatement l'entrée d'eau principale prime sur toute autre démarche"],
        ["arrêter la source stoppe les dommages en secondes avant de déplacer les biens et couper le courant si l'eau approche"],
        ["localisation connue d'avance de la valve principale au sous-sol"],
        [("RESOUT", "Inondation majeure", "fermer la vanne d'abord divise par dix l'ampleur des réparations")],
        ["en cas de tuyau qui cède, il faut d'abord appeler le plombier avant de chercher la vanne d'arrêt"],
    ),
    _f(
        "HUMAIN", "DIAGNOSTIC", "Batterie auto par grand froid",
        ["batterie auto", "batterie morte hiver", "booster", "demarrage froid"],
        ["chute chimique de la puissance disponible d'une batterie plomb-acide par temps glacial doublée d'une huile moteur plus visqueuse"],
        ["un démarrage au survolteur dépanne sur le coup, mais une batterie qui lâche à chaque froid doit être testée sous charge"],
        ["tension au repos et test de capacité en ampères de démarrage à froid (CCA)"],
        [("RESOUT", "Panne matinale", "faire tester la batterie et l'alternateur avant de remplacer évite un achat inutile")],
        ["une batterie déchargée en hiver est toujours définitivement morte dès le premier coup de froid"],
    ),
    _f(
        "HUMAIN", "DECISION", "Randonnée forêt en hiver",
        ["foret hiver", "raquette", "habiller couches", "sortie seul foret"],
        ["sortie hivernale exigeant l'habillement en trois couches respirantes, un itinéraire laissé à un proche et de quoi se réchauffer hors cellulaire"],
        ["transpirer sous un manteau trop chaud refroidit dangereusement dès le premier arrêt"],
        ["couche base évacuant l'humidité, couche isolante et coupe-vent, plus batterie cellulaire au chaud"],
        [("RESOUT", "Hypothermie", "partir légèrement frais et prévenir quelqu'un de son heure de retour sécurise la sortie")],
        ["le coton est une bonne première couche contre la peau pour faire de la raquette l'hiver"],
    ),
]

# ==============================================================================
# CARTOUCHE OR #6 — CANON SOUVERAIN ALIX-LOGOMATE (12 FICHES)
# ==============================================================================
OR_06_ALIX_LOGOMATE_CANON: List[FicheConcept2D] = [
    _f(
        "ALIX", "IDENTITE", "Alix-Logomate",
        ["alix-logomate", "logomate", "architecture alix", "zero token"],
        ["architecture souveraine 100 % sans token qui sépare strictement le cerveau amont déterministe de la bouche vivante aval"],
        ["zéro tokenizer BPE, zéro Transformer, zéro entraînement par rétropropagation, 100 % local sur CPU et SSD NVMe"],
        ["0 token amont et aval, latence de quelques millisecondes et abstention honnête en l'absence de preuve"],
        [("OPPOSE", "LLM classique", "un LLM pense en prédisant des tokens probabilistes alors qu'Alix-Logomate prouve d'abord en amont puis verbalise")],
        ["Alix-Logomate utilise un grand modèle Transformer dans le nuage pour réfléchir"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Flux Amont vers Aval",
        ["flux amont aval", "bouche en aval", "preuveamont", "invariance de signe"],
        ["loi d'architecture absolue imposant que toute compréhension, calcul et preuve s'exécutent en amont avant toute mise en mots"],
        ["la bouche reçoit un contrat verrouillé `PreuveAmont` et subit le garde-fou d'invariance du signe logique"],
        ["`tokens_amont == 0` et rejet automatique si la bouche tente d'inverser une réfutation ou d'inventer sur abstention"],
        [("RESOUT", "Hallucination fluide", "empêcher la bouche de calculer ou d'inventer supprime la cause racine des hallucinations")],
        ["la bouche de langage doit calculer la réponse ou distiller les textes bruts en amont"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Bouche Vivante mmap",
        ["bouche vivante", "parole mmap", "constructions de parole", "m+/m- style"],
        ["organe de parole 100 % 0-token qui apprend le français et le québécois en continu dans sa propre mémoire `.mmap`"],
        ["combine lexique morphologique vivant, collocations FR/QC, constructions paramétrées `M+` et brûlures stylistiques `M-`"],
        ["verbalisation en moins de 2 ms sur CPU avec apprentissage 1-coup par `/corriger`"],
        [("OPPOSE", "Modèle de langue figé", "au lieu de poids gelés, chaque correction améliore sa parole pour toujours sur tous les sujets futurs")],
        ["la Bouche Vivante a besoin d'un GPU ou d'un tokenizer pour parler français"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Sharding 64-bit O(1)",
        ["sharding", "shards mmap", "zero-ram-boot", "simhash lsh", "pointeur 64 bits"],
        ["découpage automatique de la mémoire `.mmap` en shards adressés sur 64 bits couplé à des B-Trees et LSH `O(1)`"],
        ["élimine tout plafond de slots et maintient un boot sous 50 ms et une requête de quelques millisecondes même à très grande échelle"],
        ["expansion transparente `mpos_S0000`, `S0001`, `S0002` sans scan linéaire ni saturation RAM"],
        [("RESOUT", "Plafond de mémoire", "permet à la mémoire permanente de croître à vie sans jamais ralentir ni oublier")],
        ["plus une mémoire shardée O(1) grandit, plus elle doit relire toutes ses fiches une par une"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Cartouches OR vs Sas SEUIL",
        ["cartouches or", "sas seuil", "quarantaine", "curation professeur"],
        ["séparation étanche entre les Cartouches `OR` curatées, vérifiées et protégées ×4, et le Sas `SEUIL` isolant les découvertes brutes"],
        ["empêche le bruit brut du web ou d'un aspirateur aveugle de contaminer le cœur de savoir validé"],
        ["promotion explicite `SEUIL -> OR` uniquement après vérification et ajout des pièges `M-`"],
        [("RESOUT", "Pollution de mémoire", "un savoir brut en quarantaine ne peut jamais écraser une fiche `OR` validée")],
        ["il faut mélanger directement tous les textes bruts du web dans la mémoire principale sans quarantaine"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Théorème TH117 du Gardien",
        ["th117", "gardien", "triptyque du gardien", "loquet volitif", "moindre privilege"],
        ["théorème prouvé en Lean 4 imposant un interrupteur d'arrêt immédiat réservé au gardien humain, le moindre privilège et un journal SHA-256"],
        ["aucun agent ne touche l'interrupteur ; éteint, aucune action PC `<OP_JSON>` ne peut s'exécuter"],
        ["refus journalisé et traçable de toute action non permise ou destructrice"],
        [("RESOUT", "Autonomie incontrôlée", "le loquet volitif garantit que Christian garde toujours le dernier mot matériel sur le PC")],
        ["un agent autonome peut rallumer lui-même l'interrupteur du Gardien TH117"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Théorème TH53-TH55 des Trois Mémoires",
        ["th53", "th55", "trois memoires", "cycle de sommeil", "oubli actif"],
        ["preuve Lean 4 démontrant qu'un organisme perpétuel exige trois mémoires : l'archive, celui qui oublie et celui qui transmet"],
        ["sans élagage du bruit ni protection ×4 des invariants confirmés, une mémoire infinie s'étouffe sous son propre bruit"],
        ["renforcement des pistes vérifiées et refroidissement progressif des pistes jamais confirmées"],
        [("RESOUT", "Saturation par bruit", "la plasticité nodale garde la mémoire propre et vive sur la durée")],
        ["une mémoire perpétuelle doit garder absolument tout avec le même poids pour toujours"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Bouclier PSI 26 Lois",
        ["bouclier psi", "lois psi", "tripwires", "zero corporate"],
        ["sentinelle constitutionnelle vérifiant les 26 lois d'airain contre le verbiage corporate, la pathologisation, le gaslighting et la fausse empathie"],
        ["audit déterministe en moins d'une milliseconde avant chaque émission de parole"],
        ["zéro formule creuse du type 'en tant qu'IA' ou injonction paternaliste en sortie"],
        [("RESOUT", "Lissage corporate", "maintient une voix droite, lucide et ancrée dans les faits")],
        ["le Bouclier PSI sert à censurer les questions de l'utilisateur"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Quatuor VERITAS",
        ["veritas", "horus", "loki", "lucifer", "anubis", "quatuor d'airain"],
        ["quatre sondes complémentaires auditées ensemble : Horus (physique/watts), Loki (sophismes), Lucifer (angles morts/rentes) et Anubis (pesée R0)"],
        ["brise l'illusion et sépare le poids des faits mesurables du poids du récit collectif"],
        ["score de lucidité R0 et exposition claire des anomalies détectées"],
        [("RESOUT", "Consensus artificiel", "confronte chaque discours aux lois physiques, à la logique et aux intérêts sous-jacents")],
        ["VERITAS décide de la vérité par vote majoritaire sur Internet"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Sonde Lucifer et Nœud D",
        ["sonde lucifer", "noeud d", "d1-d9", "attestation discursive", "preuve formelle"],
        ["sonde épistémique distinguant une preuve formelle/physique mesurable d'une simple assertion discursive humaine"],
        ["détecte et rend visibles les 9 appareils d'exclusion D1 à D9 sans jamais censurer aucune thèse"],
        ["étiquetage explicite `PREUVE_FORMELLE` vs `CONFLIT_DISCURSIF_OUVERT`"],
        [("OPPOSE", "Débunking préemptif", "exposer un signal d'exclusion informe l'esprit critique au lieu de décider à sa place")],
        ["une phrase tirée d'un article web disant 'c'est faux' vaut une preuve physique formelle"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Règle du Feu M- BRULE",
        ["regle du feu", "m-", "brule", "memoire negative", "repulseur"],
        ["mémoire associative négative qui grave les fausses pistes, pièges et mythes réfutés comme des répulseurs actifs"],
        ["permet de reconnaître instantanément une erreur déjà brûlée et de réfuter sans jamais retomber dans le même piège"],
        ["déclenchement `REFUTE` immédiat avec signe `-1` et explication de la réalité vérifiée"],
        [("OPPOSE", "Oubli d'erreur", "au lieu d'effacer une erreur, la garder en `M-` vaccine durablement contre sa répétition")],
        ["une mémoire associative n'a besoin que d'exemples positifs et jamais de pistes négatives M-"],
    ),
    _f(
        "ALIX", "EXPLICATION", "Protocole Universel 6 Paliers",
        ["protocole 6 paliers", "entonnoir stochastique", "pareto", "methode christian duguay"],
        ["méthode de recherche et d'innovation en 6 paliers : cartographie, divergence, coupes physiques, arbitrage Pareto, falsification et scellement"],
        ["empêche le saut hâtif vers la première solution de surface en imposant des bornes physiques et des tests destructifs"],
        ["décision traçable, falsifiable et dominée par aucune alternative plus frugale"],
        [("RESOUT", "Biais de surface", "force chaque idée brillante à survivre au réel et aux watts avant d'être scellée")],
        ["le Protocole 6 Paliers sert à valider rapidement la première idée venue sans la falsifier"],
    ),
]


from professeur_cartouches_or_vague2_a import CARTOUCHES_VAGUE_2A
from professeur_cartouches_or_vague2_b import CARTOUCHES_VAGUE_2B
from professeur_cartouches_or_vague3 import CARTOUCHES_VAGUE_3
from professeur_cartouches_or_vague4_a import CARTOUCHES_VAGUE_4A
from professeur_cartouches_or_vague4_b import CARTOUCHES_VAGUE_4B
from professeur_cartouches_or_vague4_c import CARTOUCHES_VAGUE_4C
from professeur_cartouches_or_vague4_d import CARTOUCHES_VAGUE_4D
from professeur_cartouches_or_vague5_a import CARTOUCHES_VAGUE_5A
from professeur_cartouches_or_vague5_b import CARTOUCHES_VAGUE_5B
from professeur_cartouche_or_50_emotions import CARTOUCHE_OR_50
from professeur_cartouche_or_51_humour import CARTOUCHE_OR_51
from professeur_cartouche_or_52_threejs import CARTOUCHE_OR_52
from professeur_cartouches_or_vague6_a import CARTOUCHES_OR_VAGUE6_A
from professeur_cartouches_or_vague6_b import CARTOUCHES_OR_VAGUE6_B

TOUTES_LES_CARTOUCHES_OR: Dict[str, List[FicheConcept2D]] = {
    "or_01_informatique_systemes": OR_01_INFORMATIQUE_SYSTEMES,
    "or_02_code_ingenierie": OR_02_CODE_INGENIERIE,
    "or_03_physique_energie": OR_03_PHYSIQUE_ENERGIE,
    "or_04_logique_esprit_critique": OR_04_LOGIQUE_ESPRIT_CRITIQUE,
    "or_05_securite_sante_qc": OR_05_SECURITE_SANTE_QC,
    "or_06_alix_logomate_canon": OR_06_ALIX_LOGOMATE_CANON,
    **CARTOUCHES_VAGUE_2A,
    **CARTOUCHES_VAGUE_2B,
    **CARTOUCHES_VAGUE_3,
    **CARTOUCHES_VAGUE_4A,
    **CARTOUCHES_VAGUE_4B,
    **CARTOUCHES_VAGUE_4C,
    **CARTOUCHES_VAGUE_4D,
    **CARTOUCHES_VAGUE_5A,
    **CARTOUCHES_VAGUE_5B,
    **CARTOUCHE_OR_50,
    **CARTOUCHE_OR_51,
    **CARTOUCHE_OR_52,
    **CARTOUCHES_OR_VAGUE6_A,
    **CARTOUCHES_OR_VAGUE6_B,
}


def forger_et_sceller_cartouches_or(
    sub: SubstratConceptuelMmap | None = None,
    out_dir: pathlib.Path = CARTOUCHES_DIR,
) -> Dict[str, object]:
    """Exporte toutes les Cartouches Fondatrices OR en `.jsonl` scellés et les grave si `sub` est fourni."""
    rapports_export = []
    tot_fiches = 0
    tot_brules = 0
    for nom, fiches in TOUTES_LES_CARTOUCHES_OR.items():
        r = exporter_cartouche_jsonl(nom, fiches, out_dir=out_dir)
        assert not r["rejetees"], f"Fiches OR rejetées dans {nom} : {r['rejetees']}"
        tot_fiches += int(r["valides"])
        tot_brules += int(r["brules_mneg"])
        rapports_export.append(r)

    rapports_install = []
    if sub is not None:
        rapports_install = installer_toutes_cartouches_or(sub, cartouches_dir=out_dir)

    return {
        "cartouches": len(rapports_export),
        "total_fiches_or": tot_fiches,
        "total_brules_mneg": tot_brules,
        "exports": rapports_export,
        "installs": rapports_install,
    }


if __name__ == "__main__":
    res = forger_et_sceller_cartouches_or()
    print("=" * 98)
    print(f"🏅 {res['cartouches']} CARTOUCHES FONDATRICES OR SCELLÉES : {res['total_fiches_or']} fiches OR | {res['total_brules_mneg']} brûlures M-")
    for e in res["exports"]:
        print(f"   • {e['cartouche']:38s} | {e['valides']:2d} fiches | {e['brules_mneg']:2d} M- | sha256={e['sha256']}")
    print("=" * 98)
