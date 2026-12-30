#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Vague 2 des Playbooks Opérationnels `OR` (`professeur_playbooks_or_vague2.py`) — +20 procédures (total 40).

4 Nouvelles Cartouches de Playbooks OR (scellées SHA-256) :
  7. `playbook_or_07_finances_impots_qc` (5) : impôts travailleur autonome, gel de crédit Loi 25, plan sortie dettes, fonds urgence, budget 15 min.
  8. `playbook_or_08_code_sysadmin_securite` (5) : diagnostic Wi-Fi/réseau, sécuriser compte piraté, déployer dépôt Git propre, isoler bug C/Python, migrer vers gestionnaire mots de passe.
  9. `playbook_or_09_ecriture_creation_projets` (5) : débloquer page blanche, réécrire un chapitre, cadrer un projet 1 page, négocier contrat/tarif, préparer une présentation claire.
 10. `playbook_or_10_vie_pratique_maison_sante` (5) : préparer maison hiver QC, retirer tique Lyme, nettoyer panne/moisissure, achat auto usagée QC, checklist voyage/urgence 72 h.
"""

from __future__ import annotations

from typing import List

from memoire_procedurale_mmap import ProcedureOperationnelle, _make_pid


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
        source="PROFESSEUR_PLAYBOOKS_OR_V2",
    )


PLAYBOOKS_OR_VAGUE2: List[ProcedureOperationnelle] = [
    # ------------------------------------------------------------------
    # 7. FINANCES & IMPÔTS QUÉBEC (5)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_07_finances_impots_qc", "FINANCES_QC",
        "Activer le gel de crédit gratuit au Québec (Loi 25 — Equifax & TransUnion)",
        ["gel de credit", "activer gel credit", "bloquer dossier credit", "vol identite equifax transunion"],
        ["Pièce d'identité et adresse à jour", "Connexion sécurisée personnelle (pas Wi-Fi public)"],
        [
            "Créer ou ouvrir son compte gratuit sur le portail Québec d'Equifax Canada et activer le verrouillage/gel de sécurité.",
            "Répéter exactement la même opération sur le portail Québec de TransUnion Canada (les deux bureaux sont indépendants !).",
            "Enregistrer les identifiants et codes de déverrouillage temporaire dans son gestionnaire de mots de passe.",
            "Télécharger une copie PDF gratuite des deux dossiers pour repérer tout compte inconnu.",
        ],
        ["Statut « Gelé / Verrouillé » confirmé chez Equifax ET chez TransUnion.", "Aucun compte ni enquête de crédit inconnue au dossier."],
        ["SI un compte frauduleux apparaît -> ouvrir une contestation officielle auprès du bureau et signaler au Centre antifraude du Canada."],
        ["Payer un abonnement mensuel inutile alors que le gel de crédit est légalement gratuit au Québec.", "Geler un seul des deux bureaux de crédit en oubliant l'autre."],
    ),
    _mk(
        "playbook_or_07_finances_impots_qc", "FINANCES_QC",
        "Routine trimestrielle de travailleur autonome au Québec (TPS/TVQ & impôts)",
        ["impots travailleur autonome", "tps tvq trimestre", "comptabilite autonome", "acomptes provisionnels"],
        ["Sous-compte bancaire fiscal séparé", "Relevés bancaires et factures du trimestre"],
        [
            "À chaque facture encaissée, virer immédiatement 100 % de la TPS/TVQ perçue + 25–35 % du revenu net vers le sous-compte fiscal.",
            "Classer tous les reçus de dépenses admissibles (bureau, matériel, logiciels, kilométrage) dans un dossier daté `AAAA-T#`.",
            "Vérifier le cumul des ventes taxables sur 4 trimestres glissants (seuil d'inscription obligatoire TPS/TVQ : 30 000 $).",
            "Déclarer et remettre TPS/TVQ et acomptes provisionnels avant l'échéance via Mon dossier Revenu Québec / ARC.",
        ],
        ["Le solde du sous-compte fiscal couvre 100 % des remises dues sans toucher au compte courant."],
        ["SI les ventes franchissent 30 000 $ sur 4 trimestres -> s'inscrire aux fichiers TPS/TVQ dès le mois suivant."],
        ["Dépenser l'argent de la TPS/TVQ perçu sur les factures comme un revenu personnel."],
    ),
    _mk(
        "playbook_or_07_finances_impots_qc", "FINANCES_QC",
        "Plan de sortie de dettes (Méthode Avalanche ou Boule de Neige)",
        ["sortir de mes dettes", "rembourser dettes", "plan remboursement cartes credit", "trop de dettes"],
        ["Relevés récents de chaque dette (solde, taux d'intérêt, paiement minimum)"],
        [
            "Lister toutes les dettes sur une seule page : nom, solde exact, taux annuel (%), paiement minimum.",
            "Automatiser le paiement minimum sur TOUTES les dettes pour zéro frais de retard ni bris de cote.",
            "Choisir une seule dette cible : taux le plus élevé d'abord (Avalanche = coût minimal) ou plus petit solde (Boule de neige = élan rapide).",
            "Diriger 100 % de l'excédent mensuel sur cette cible unique jusqu'à zéro, puis reporter son paiement sur la dette suivante.",
        ],
        ["Chaque mois, le solde total baisse mesurablement et aucune nouvelle dépense n'est ajoutée sur les cartes en remboursement."],
        ["SI les paiements minimums dépassent la capacité mensuelle -> contacter un syndic autorisé ou une ACEF (conseil gratuit au Québec) avant de contracter un prêt à 30 %+."],
        ["Contracter un prêt rapide ou une avance sur salaire à taux abusif pour payer une carte de crédit."],
    ),
    _mk(
        "playbook_or_07_finances_impots_qc", "FINANCES_QC",
        "Bâtir un fonds d'urgence solide en 3 paliers",
        ["batir fonds urgence", "creer coussin financier", "epargne urgence", "mettre argent de cote"],
        ["Budget mensuel de ses dépenses essentielles (loyer/hypothèque, nourriture, énergie, transport)"],
        [
            "Ouvrir un compte épargne à intérêt élevé séparé de son compte courant (accessible en 24–48 h, sans risque de baisse boursière).",
            "Atteindre d'abord le Palier 1 (1 500 $ à 2 000 $) en automatisant un virement dès le jour de paie.",
            "Monter ensuite au Palier 2 (3 mois de dépenses essentielles), puis Palier 3 (6 mois si travailleur autonome).",
            "Définir par écrit ce qui compte comme vraie urgence (panne, santé, perte de revenu) et reconstituer dès qu'on y pige.",
        ],
        ["Le montant cible est liquide, garanti et séparé des dépenses courantes."],
        ["SI le fonds d'urgence est utilisé -> suspendre temporairement les placements non urgents jusqu'à reconstitution."],
        ["Placer son fonds d'urgence dans des actifs volatils qui peuvent chuter de 40 % le jour où on en a besoin."],
    ),
    _mk(
        "playbook_or_07_finances_impots_qc", "FINANCES_QC",
        "Audit budget express en 15 minutes (Méthode 3 gros postes + fuites)",
        ["faire mon budget", "audit budget", "couper depenses", "ou passe mon argent"],
        ["Relevés bancaires et carte de crédit des 60 derniers jours"],
        [
            "Additionner le revenu net mensuel réel entré dans le compte.",
            "Calculer les 3 gros postes (logement, transport, épicerie) : ils représentent souvent 65–75 % du total.",
            "Repérer tous les abonnements récurrents oubliés et résilier immédiatement ceux non utilisés depuis 30 jours.",
            "Automatiser un virement fixe vers l'épargne le lendemain de chaque paie et vivre librement avec le reste.",
        ],
        ["Revenu net − dépenses fixes − épargne automatique >= 0 sans découvert bancaire."],
        ["SI le logement + transport dépasse 55 % du revenu net -> c'est là que réside le seul vrai levier structurel."],
        ["Croire que suivre chaque café au sou près suffit quand le coût fixe auto/logement mange déjà tout le salaire."],
    ),

    # ------------------------------------------------------------------
    # 8. CODE, SYSADMIN & SÉCURITÉ PRATIQUE (5)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_08_code_sysadmin_securite", "CODE_SECU",
        "Diagnostic méthodique d'une panne Wi-Fi ou Internet maison",
        ["panne wifi", "internet marche pas", "reparer reseau", "pas de connexion wifi"],
        ["Accès physique au modem et au routeur"],
        [
            "Vérifier si la coupure touche un seul appareil ou tous les appareils (isole PC vs réseau maison).",
            "Tester un `ping 1.1.1.1` puis `ping wikipedia.org` : si l'IP répond mais pas le nom -> problème DNS pur.",
            "Redémarrer dans l'ordre exact : débrancher modem + routeur 30 secondes, rebrancher le modem d'abord (attendre voyants stables 2 min), puis le routeur.",
            "Vérifier les câbles Ethernet/coaxial et l'état des pannes de son fournisseur via données cellulaires.",
        ],
        ["Connexion rétablie avec latence stable et résolution DNS fonctionnelle."],
        ["SI un seul PC échoue -> exécuter `ipconfig /flushdns` et tester en câble Ethernet direct."],
        ["Réinitialiser le routeur aux paramètres d'usine avant d'avoir testé un simple redémarrage ordonné."],
    ),
    _mk(
        "playbook_or_08_code_sysadmin_securite", "CODE_SECU",
        "Procédure d'urgence si un compte ou courriel est piraté",
        ["compte pirate", "courriel hacke", "quelqu un dans mon compte", "recuperer compte pirate"],
        ["Un appareil sain non compromis"],
        [
            "Changer IMMÉDIATEMENT le mot de passe du compte compromis (et de son courriel principal) par un mot de passe unique de 16+ caractères.",
            "Cliquer sur « Déconnecter tous les appareils / sessions actives » et révoquer toute application tierce ou règle de transfert automatique de courriels suspecte !",
            "Activer une double authentification 2FA par application TOTP ou clé matérielle (pas uniquement SMS).",
            "Changer le mot de passe de tout autre site où l'ancien mot de passe avait été réutilisé.",
        ],
        ["Aucune session inconnue active, aucune règle de transfert caché dans la boîte courriel, 2FA TOTP active."],
        ["SI le compte bancaire est touché -> appeler immédiatement le numéro AU DOS de la carte bancaire et geler le crédit."],
        ["Changer le mot de passe sans révoquer les sessions actives ni vérifier les règles cachées de transfert de courriels."],
    ),
    _mk(
        "playbook_or_08_code_sysadmin_securite", "CODE_SECU",
        "Migrer proprement vers un gestionnaire de mots de passe (Zéro casse)",
        ["installer gestionnaire mots de passe", "migrer bitwarden keepass", "securiser mots de passe"],
        ["Choisir KeePassXC (100 % local) ou Bitwarden (chiffré)", "Feuille papier pour copie de secours de la phrase maîtresse"],
        [
            "Créer une phrase maîtresse unique de 5 à 6 mots aléatoires faciles à retenir pour soi (et l'écrire en lieu physique sûr à la maison).",
            "Sécuriser d'abord les 5 comptes critiques (courriel principal, banque, gouvernement, gestionnaire, nuage) avec des mots de passe uniques générés aléatoirement.",
            "Activer le 2FA TOTP sur ces 5 comptes critiques et sauvegarder les codes de récupération hors-ligne.",
            "Remplacer progressivement les anciens mots de passe réutilisés des autres sites au fil des connexions.",
        ],
        ["Tous les comptes critiques ont un mot de passe unique long + 2FA actif + sauvegarde locale du coffre."],
        ["SI on utilise KeePassXC -> copier le fichier `.kdbx` chiffré sur une clé USB de secours."],
        ["Utiliser sa date de naissance ou un mot court comme mot de passe maître, ou oublier de sauvegarder ses codes de secours."],
    ),
    _mk(
        "playbook_or_08_code_sysadmin_securite", "CODE_SECU",
        "Publier un dépôt GitHub propre et sûr (Zéro fuite de secret)",
        ["publier sur github", "creer repo propre", "pousser projet git propre", "eviter fuite secret git"],
        ["Git installé", "Dossier projet local"],
        [
            "Créer un `.gitignore` solide AVANT le premier commit (exclure `.env`, clés, `.sqlite`, `.mmap`, gros binaires, `__pycache__`).",
            "Scanner les fichiers suivis pour vérifier qu'aucune clé API, mot de passe ou chemin privé sensible n'est codé en dur.",
            "Vérifier `git status` et `git diff --staged`, lancer la suite de tests automatisés, puis faire des commits atomiques au message clair.",
            "Inclure un `README.md` clair (objectif, installation, preuve de test) et une licence explicite (MIT, Apache-2.0, etc.).",
        ],
        ["`git status` propre, 0 secret dans l'historique, tests 100 % PASS."],
        ["SI un secret a déjà été poussé sur un dépôt public -> le révoquer/régénérer IMMÉDIATEMENT chez le fournisseur (un simple nouveau commit ne l'efface pas de l'historique !)."],
        ["Faire `git add .` aveuglément sans `.gitignore` ni relecture de `git status`."],
    ),
    _mk(
        "playbook_or_08_code_sysadmin_securite", "CODE_SECU",
        "Isoler et corriger un bug complexe par dichotomie (Méthode scientifique)",
        ["isoler un bug", "debug complexe", "programme plante aleatoirement", "trouver cause bug"],
        ["Un moyen de reproduire le bug"],
        [
            "Reproduire le bug de façon minimale et déterministe dans un petit cas test de moins de 20 lignes.",
            "Formuler une seule hypothèse testable et placer une mesure ou assertion exactement au milieu du flux (dichotomie : coupe l'espace suspect en deux à chaque essai).",
            "Utiliser `git bisect` si le bug est une régression introduite dans un commit récent.",
            "Corriger la cause racine (pas le symptôme) et ajouter le cas test minimal dans la suite d'audit pour qu'il ne revienne jamais.",
        ],
        ["Le test de régression échoue avant le correctif et passe à 100 % après le correctif."],
        ["SI on modifie trois choses en même temps -> on ne sait plus laquelle a résolu ou cassé quoi : toujours une variable à la fois."],
        ["Modifier du code au hasard par essais-erreurs sans reproduire ni mesurer la cause racine."],
    ),

    # ------------------------------------------------------------------
    # 9. ÉCRITURE, CRÉATION & PROJETS (5)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_09_ecriture_creation_projets", "CREATION_PROJET",
        "Réécrire et polir un chapitre de livre (Passe chirurgicale en 4 étapes)",
        ["reecrire un chapitre", "corriger mon roman", "ameliorer mon texte", "editing chapitre"],
        ["Premier jet complet du chapitre", "Pause de 24 h minimum après la rédaction"],
        [
            "Passe 1 (Structure) : vérifier que la scène entre tard, sort tôt et fait basculer un état concret entre le début et la fin.",
            "Passe 2 (Rythme & Voix) : lire le chapitre ENTIER à voix haute — marquer chaque phrase où le souffle accroche ou où un dialogue sonne faux.",
            "Passe 3 (Coupe du gras) : viser -10 à -15 % de mots superflus (adverbes redondants, explications déjà montrées par un geste, répétitions).",
            "Passe 4 (Micro-clarté) : vérifier la cohérence du point de vue focal (zéro saut de tête involontaire) et la justesse des détails sensoriels.",
        ],
        ["Le chapitre se lit d'une traite à voix haute sans temps mort ni explication lourde."],
        ["SI un passage paraît mou au milieu -> couper l'introduction lente ou monter la tension de la question dramatique."],
        ["Polir la ponctuation et les virgules avant d'avoir vérifié si la structure même de la scène tient debout."],
    ),
    _mk(
        "playbook_or_09_ecriture_creation_projets", "CREATION_PROJET",
        "Briser le syndrome de la page blanche en 15 minutes",
        ["page blanche", "bloque ecriture", "j arrive pas a ecrire", "demarrer un texte"],
        ["Minuteur 15 minutes", "Aucun onglet de distraction ouvert"],
        [
            "Se fixer une contrainte minuscule : écrire 200 mots volontairement imparfaits en 15 minutes sans jamais appuyer sur Retour arrière.",
            "Si le début bloque, commencer directement au milieu d'une action ou d'un dialogue — on écrira l'ouverture plus tard.",
            "Raconter d'abord la scène à voix haute comme à un ami, puis transcrire les 3 phrases les plus vivantes.",
            "Arrêter le minuteur avec une phrase amorcée pour demain afin de rendre la reprise instantanée.",
        ],
        ["Au moins un paragraphe brut existe sur la page — la matière réelle est créée."],
        ["SI l'autocritique coupe chaque phrase -> passer la police en gris pâle ou écrire à la main sur papier libre."],
        ["Attendre passivement que l'inspiration parfaite tombe du ciel avant d'écrire la première ligne."],
    ),
    _mk(
        "playbook_or_09_ecriture_creation_projets", "CREATION_PROJET",
        "Cadrer un projet sur 1 page (Anti-dérive & Pré-mortem)",
        ["cadrer un projet", "planifier projet 1 page", "eviter derive projet", "lancer un projet"],
        ["Objectif brut en 1 phrase"],
        [
            "Écrire sur une seule page : (1) le résultat mesurable « Fini », (2) ce qui est HORS périmètre pour ne pas s'éparpiller.",
            "Découper en 3 à 5 jalons courts livrables chacun en moins d'une semaine.",
            "Faire un pré-mortem de 5 minutes : « Dans 3 mois ça a échoué — quelles sont les 2 causes les plus probables ? » et ajouter un garde-fou pour chacune.",
            "Définir le premier test terrain minimal (< 48 h) avant d'engager de grosses dépenses.",
        ],
        ["Toute personne lisant la page comprend exactement l'objectif, le hors-périmètre et la prochaine étape concrète."],
        ["SI une nouvelle idée géniale surgit en cours de route -> la noter dans un parking « Phase 2 » sans casser la Phase 1."],
        ["Démarrer un gros chantier sans définir ce qui est HORS périmètre ni ce que veut dire « terminé »."],
    ),
    _mk(
        "playbook_or_09_ecriture_creation_projets", "CREATION_PROJET",
        "Négocier un contrat, un tarif ou une entente sans céder sous pression",
        ["negocier contrat", "negocier tarif", "negociation client", "preparer negociation"],
        ["Connaître son prix plancher et sa meilleure alternative (BATNA)"],
        [
            "Définir AVANT la rencontre 3 chiffres clairs : cible idéale, plancher non négociable et alternative de repli (BATNA).",
            "Poser des questions ouvertes pour comprendre les vraies contraintes de l'autre (délai, risque, paiement) plutôt que de parler seulement de prix.",
            "Ne jamais faire une concession unilatérale : chaque baisse de prix s'accompagne d'un ajustement de périmètre, de délai ou de volume.",
            "Toujours demander 24 heures avant de signer un document complexe et relire chaque clause à froid.",
        ],
        ["Entente écrite claire couvrant livrables, échéancier, paiements et conditions de sortie."],
        ["SI l'interlocuteur met une pression artificielle « offre valide 10 minutes » -> c'est un signal rouge : refuser ou différer calmement."],
        ["Révéler son prix plancher dès le départ ou signer un contrat sur place sous pression sans le relire."],
    ),
    _mk(
        "playbook_or_09_ecriture_creation_projets", "CREATION_PROJET",
        "Construire un exposé ou une démonstration claire en 5 minutes",
        ["preparer presentation", "faire un pitch clair", "presenter un projet", "demontrer mon projet"],
        ["Public cible identifié", "1 message central unique"],
        [
            "Commencer par le problème concret en 20 secondes (pourquoi l'auditoire devrait s'y intéresser maintenant).",
            "Montrer la preuve ou démo réelle tôt (pas 12 diapositives de théorie avant de voir la chose tourner).",
            "Structurer en 3 points maximum : (1) ce qui marche et ses chiffres mesurés, (2) les limites honnêtes connues, (3) la prochaine étape demandée.",
            "Répéter une fois chronométré à voix haute et couper 20 % du texte pour garder de l'air.",
        ],
        ["Le public retient l'idée clé et peut la résumer en une seule phrase."],
        ["SI c'est une démo technique en direct -> toujours avoir une capture ou un plan B local prêt en cas de pépin réseau."],
        ["Lire un mur de texte mot à mot sur des diapositives surchargées."],
    ),

    # ------------------------------------------------------------------
    # 10. VIE PRATIQUE, MAISON & SANTÉ QUÉBEC (5)
    # ------------------------------------------------------------------
    _mk(
        "playbook_or_10_vie_pratique_maison_sante", "VIE_PRATIQUE_QC",
        "Préparer sa maison pour l'hiver au Québec (Checklist Octobre-Novembre)",
        ["preparer maison hiver", "hivernisation maison", "checklist automne quebec", "eviter gel tuyaux"],
        ["Avant le premier gel sérieux (-5 °C)"],
        [
            "Fermer les vannes intérieures des robinets extérieurs d'arrosage, débrancher les boyaux et ouvrir le robinet extérieur pour purger toute l'eau résiduelle !",
            "Nettoyer les gouttières après la chute des feuilles et vérifier que les descentes évacuent l'eau à >= 1,5 m de la fondation.",
            "Inspecter coupe-froid des portes/fenêtres, changer ou nettoyer le filtre d'échangeur d'air/thermopompe et tester détecteurs de fumée et CO.",
            "Sortir pelle, abrasif, balai à neige et vérifier le dégagement des sorties de sécheuse et d'échangeur d'air.",
        ],
        ["Robinets extérieurs purgés, détecteurs CO/fumée testés, gouttières libres."],
        ["SI un tuyau passe dans un mur extérieur mal isolé -> laisser les portes d'armoires entrouvertes lors des nuits sous -25 °C."],
        ["Oublier un boyau d'arrosage vissé au robinet extérieur pendant le gel (cause classique d'éclatement au printemps)."],
    ),
    _mk(
        "playbook_or_10_vie_pratique_maison_sante", "VIE_PRATIQUE_QC",
        "Retirer une tique accrochée à la peau (Prévention maladie de Lyme QC)",
        ["retirer une tique", "piqure de tique", "tique sur la peau", "maladie de lyme tique"],
        ["Pince fine (pince à sourcils ou tire-tique)", "Eau savonneuse ou antiseptique", "Contenant hermétique"],
        [
            "Saisir la tique le plus près possible de la peau avec une pince fine (sans écraser son abdomen gonflé).",
            "Tirer doucement et fermement droit vers le haut sans tordre ni brusquer.",
            "Laver la peau et les mains à l'eau et au savon (ou antiseptique) et noter la date, le lieu exact de la sortie et la durée estimée d'accrochage.",
            "Conserver la tique dans un petit contenant avec la date (utile pour identification) et appeler le 811 ou un pharmacien si elle est restée >= 24 h en zone à risque.",
        ],
        ["Tique retirée proprement, zone surveillée pendant 30 jours (rougeur en cible, fièvre ou fatigue inhabituelle -> médecin)."],
        ["SI une minuscule partie noire du rostre reste dans la peau -> désinfecter simplement, le corps l'expulsera sans augmenter le risque de Lyme."],
        ["Appliquer de la vaseline, de l'huile, de l'alcool ou une source de chaleur sur la tique avant de la retirer (ça la fait régurgiter dans la plaie !)."],
    ),
    _mk(
        "playbook_or_10_vie_pratique_maison_sante", "VIE_PRATIQUE_QC",
        "Inspecter et acheter une voiture usagée au Québec sans se faire avoir",
        ["acheter auto usagee", "verifier voiture occasion", "inspection auto quebec", "rdprm"],
        ["Numéro d'identification du véhicule (NIV / VIN)", "Budget incluant TVQ SAAQ + pneus + entretien"],
        [
            "Vérifier le RDPRM (Registre des droits personnels et réels mobiliers) avec le NIV : s'il reste un lien financier dessus, la banque peut saisir l'auto même après ton paiement !",
            "Commander le rapport d'historique (Carfax / dossier SAAQ) pour vérifier accidents, statut « reconstruit / gravement accidenté » et cohérence de l'odomètre.",
            "Exiger une inspection mécanique indépendante sur pont élévateur (rouille structurelle/sous-châssis au Québec, freins, suspension, fuites, scan OBD2).",
            "Essayer l'auto à froid (moteur non préchauffé par le vendeur !) sur route et autoroute avant toute négociation.",
        ],
        ["RDPRM libre de toute dette, inspection indépendante propre, contrat écrit clair."],
        ["SI le vendeur refuse une inspection indépendante ou presse pour un dépôt comptant immédiat -> partir sans regret."],
        ["Acheter une voiture usagée au Québec sans consulter le RDPRM ni faire inspecter le dessous du châssis contre la rouille."],
    ),
    _mk(
        "playbook_or_10_vie_pratique_maison_sante", "VIE_PRATIQUE_QC",
        "Trousse d'autonomie résidentielle 72 heures (Panne / Verglas Québec)",
        ["trousse 72 heures", "kit urgence maison", "preparer tempete verglas", "autonomie 72h"],
        ["Bac étanche accessible dans la maison"],
        [
            "Eau potable : stocker au moins 2 litres par personne et par jour pour 3 jours (6 L/personne) + nourriture non périssable + ouvre-boîte manuel.",
            "Énergie & lumière : lampe frontale/de poche + piles de rechange, batterie externe chargée pour cellulaires, radio à manivelle ou piles.",
            "Chaleur & sécurité : couvertures chaudes, trousse de premiers soins, médicaments essentiels pour 7 jours, détecteur de CO à piles.",
            "Administratif : un peu d'argent comptant en petites coupures (terminaux hors service en panne) et copies des documents essentiels.",
        ],
        ["Contenu vérifié une fois par an (à l'automne) : piles, eau et médicaments non expirés."],
        ["SI panne prolongée l'hiver -> regrouper la famille dans une seule pièce isolée et couper l'eau si la maison risque de geler."],
        ["Utiliser un barbecue, une génératrice ou un réchaud de camping à l'intérieur ou dans un garage fermé (intoxication mortelle au CO)."],
    ),
    _mk(
        "playbook_or_10_vie_pratique_maison_sante", "VIE_PRATIQUE_QC",
        "Traiter une tache de moisissure domestique et couper sa cause",
        ["enlever moisissure", "tache moisissure mur", "humidite moisissure", "nettoyer moisissure"],
        ["Gants, masque N95, lunettes, ventilation vers l'extérieur", "Détergent doux ou vinaigre blanc"],
        [
            "Identifier et couper d'abord la source d'eau ou d'humidité (fuite, condensation, ventilation salle de bain défaillante) — nettoyer sans couper l'eau ne règle rien.",
            "Pour une petite surface (< 1 m²) non poreuse : ventiler la pièce, porter masque N95 + gants, frotter au détergent doux ou vinaigre blanc, rincer et sécher à fond.",
            "Les matériaux très poreux saturés (gypse mou, tapis trempé, isolant contaminé) doivent être retirés en sacs scellés plutôt que masqués sous de la peinture.",
            "Maintenir l'hygrométrie de la maison entre 30 % et 50 % avec un hygromètre simple.",
        ],
        ["Source d'humidité réparée, surface sèche, taux d'humidité stable sous 50 %."],
        ["SI la zone dépasse 1 m² ou revient malgré séchage -> faire évaluer par un spécialiste en qualité d'air / décontamination."],
        ["Mélanger eau de Javel et vinaigre ou ammoniac (dégage du chlore gazeux très toxique !).", "Repeindre directement par-dessus une moisissure active."],
    ),
]
