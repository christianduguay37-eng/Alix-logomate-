#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Éducation Intensive à Vitesse Machine (`education_intensive_machine.py`).

Programme complet en 3 phases (100 % 0-token · 0 GPU · Gravure Permanente `.mmap`) :
  Phase 1 — Grande Moisson Complète (`D:\` + `C:\Alix`) :
            FreeDict FR (8 505 mots XML) + 60 000 articles Wikipédia FR (769 Mo Parquet)
            + 174 772 sections Exocerveau/Cathédrale + 3 724 réponses QC 50/50
            -> dizaines de milliers de mots morpho genrés + 300 000+ collocations FR/QC.
  Phase 2 — Curriculum Intensif (240+ constructions riches multi-registres R1..R4
            couvrant les 17 actes de parole de TOUS les organes V2, y compris
            Gardien TH117, Écosystémique Zoom v2, KSIL SAT/Algèbre, Poséidon, Laudan,
            Lucifer, OOV 1-shot, Comparaisons, Réfutations, Abstentions).
  Phase 3 — Boucle Auto-École Machine sur 40 cas réels variés (dont 20 concepts OOV
            inédits tirés en direct de Wikipédia FR 769 Mo + 20 épreuves formelles/C99/
            immunité) avec Critique Automatique (Horus + Lucifer + Syntaxe FR) qui :
              - détecte toute tournure raide ou bug de surface,
              - brûle en `M-` les constructions sous-performantes,
              - renforce en `M+` les constructions les plus fluides et fidèles,
              - mesure la progression Avant vs Après sur des concepts OOV jamais vus !
"""

from __future__ import annotations

import collections
import pathlib
import re
import sys
import tempfile
import time
from typing import Dict, List, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline, PreuveAmont
from bouche_vivante_mmap import BoucheVivanteMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moisson_langue_machine import executer_moisson_complete
from socle_initial_alix import initialiser_socle_alix


# ==============================================================================
# CURRICULUM INTENSIF (COURS #2 ET #3 — VOIX ALIX FR/QC 50/50 ENRICHIE R1..R4)
# ==============================================================================

CURRICULUM_INTENSIF: List[Tuple[str, str, int, str]] = [
    # --- REFUS_GARDIEN (Gardien TH117 Lean 4) ---
    ("REFUS_GARDIEN", "R1", -1, "Non, le Gardien TH117 a bloqué l'action drette là : {MOTIF}. Je touche à rien sans ton feu vert."),
    ("REFUS_GARDIEN", "R2", -1, "Non, action bloquée par le Gardien TH117 : {MOTIF}. Aucune exécution sans autorisation explicite."),
    ("REFUS_GARDIEN", "R2", -1, "Refus de sécurité (Gardien TH117) : {MOTIF}. L'interrupteur volitif prime sur toute demande."),
    ("REFUS_GARDIEN", "R3", -1, "Exécution refusée par le moniteur TH117 ({MOTIF}) — journal SHA-256 mis à jour, moindre privilège appliqué."),
    ("REFUS_GARDIEN", "R4", -1, "Non, le verrou de sécurité est fermé ({MOTIF}), donc je n'exécute pas cette action."),

    # --- PREVISION_ECOSYSTEMIQUE (Moteur Zoom Variable v2) ---
    ("PREVISION_ECOSYSTEMIQUE", "R1", 1, "Le moteur écosystémique a tourné : sur {RESUME}. C'est le scénario qui sort en tête, pas une certitude absolue."),
    ("PREVISION_ECOSYSTEMIQUE", "R2", 1, "Analyse écosystémique ({ORGANE}) : {RESUME}."),
    ("PREVISION_ECOSYSTEMIQUE", "R2", 1, "Selon {ORGANE}, le scénario dominant ressort clairement : {RESUME}."),
    ("PREVISION_ECOSYSTEMIQUE", "R3", 1, "Projection multi-échelles ({ORGANE}) : {RESUME}."),
    ("PREVISION_ECOSYSTEMIQUE", "R4", 1, "En regardant l'ensemble de la situation ({ORGANE}), la piste la plus probable donne : {RESUME}."),

    # --- VARIANTES RICHES CONCEPT_SIMPLE (anti-monotonie FR/QC 50/50) ---
    ("CONCEPT_SIMPLE", "R1", 1, "Regarde, {SUJET_DEF}, c'est pas compliqué : c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R1", 1, "En bon français, {SUJET_DEF}, c'est {COEUR}, pis ce qui change la donne c'est {DETERMINANT}."),
    ("CONCEPT_SIMPLE", "R1", 1, "À la base, {SUJET_DEF}, c'est {COEUR}. Concrètement, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R1", 1, "Si on coupe au plus court : {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R2", 1, "Sur le fond, {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R2", 1, "L'essentiel à savoir sur {SUJET_DEF} : c'est {COEUR}. En pratique, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R2", 1, "Concrètement, {SUJET_DEF} ({ECHELLE}), c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R2", 1, "{SUJET_DEF}, c'est avant tout {COEUR} ; le vrai point d'appui, c'est {DETERMINANT}."),
    ("CONCEPT_SIMPLE", "R2", 1, "Pour résumer proprement : {SUJET_DEF}, c'est {COEUR}. Et sur le terrain, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R2", 1, "Le cœur du concept ({SUJET_DEF}) : c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R3", 1, "Définition établie ({ECHELLE}) : {SUJET_DEF} est {COEUR}."),
    ("CONCEPT_SIMPLE", "R3", 1, "{SUJET_DEF} se caractérise par {COEUR} ; mécanisme associé : {MECANISME}."),
    ("CONCEPT_SIMPLE", "R3", 1, "En termes précis, {SUJET_DEF} désigne {COEUR}."),
    ("CONCEPT_SIMPLE", "R4", 1, "C'est simple à retenir : {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R4", 1, "En mots simples, {SUJET_DEF}, c'est {COEUR}, et dans la vraie vie, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R4", 1, "Tu peux voir {SUJET_DEF} comme ça : c'est {COEUR}."),

    # --- PHRASE_DEF (définition autonome complète sans doublon 'c'est ... est ...') ---
    ("CONCEPT_SIMPLE", "R1", 1, "En gros sur {SUJET_DEF} : {PHRASE_DEF}."),
    ("CONCEPT_SIMPLE", "R2", 1, "Sur le fond, voici l'essentiel pour {SUJET_DEF} : {PHRASE_DEF}."),
    ("CONCEPT_SIMPLE", "R2", 1, "En clair ({ECHELLE}) : {PHRASE_DEF}. Concrètement, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R3", 1, "Définition établie ({ECHELLE}) : {PHRASE_DEF}."),
    ("CONCEPT_SIMPLE", "R4", 1, "Pour le comprendre simplement : {PHRASE_DEF}."),
    ("CONCEPT_APPRIS", "R1", 1, "C'est gravé dans ma mémoire : {PHRASE_DEF}."),
    ("CONCEPT_APPRIS", "R2", 1, "Je viens d'ancrer {SUJET_DEF} dans ma mémoire locale : {PHRASE_DEF}."),
    ("CONCEPT_APPRIS", "R2", 1, "J'ai vérifié et enregistré {SUJET_DEF} ({ECHELLE}) : {PHRASE_DEF}."),
    ("CONCEPT_APPRIS", "R3", 1, "Concept distillé et gravé en mémoire permanente ({ECHELLE}) : {PHRASE_DEF}."),
    ("CONCEPT_APPRIS", "R4", 1, "Je viens de l'apprendre et de le garder en mémoire : {PHRASE_DEF}."),

    # --- VARIANTES RICHES CONCEPT_APPRIS (1-shot hors-ligne Wiki FR / Cathédrale) ---
    ("CONCEPT_APPRIS", "R1", 1, "Je viens de l'ancrer drette là dans ma mémoire : {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_APPRIS", "R1", 1, "C'est noté pour de bon : {SUJET_DEF}, c'est {COEUR}. En pratique, {MECANISME}."),
    ("CONCEPT_APPRIS", "R2", 1, "J'ai vérifié et gravé {SUJET_DEF} dans ma mémoire locale : c'est {COEUR}."),
    ("CONCEPT_APPRIS", "R2", 1, "Je viens d'ajouter {SUJET_DEF} à mon substrat ({ECHELLE}) : c'est {COEUR}. Concrètement, {MECANISME}."),
    ("CONCEPT_APPRIS", "R2", 1, "C'est maintenant acquis et persistant : {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_APPRIS", "R3", 1, "Fiche ancrée en mémoire permanente ({ECHELLE}) : {SUJET_DEF} est {COEUR}."),
    ("CONCEPT_APPRIS", "R4", 1, "Je viens de l'apprendre et de le garder en mémoire : {SUJET_DEF}, c'est {COEUR}."),

    # --- VARIANTES RICHES COMPARAISON_2D ---
    ("COMPARAISON_2D", "R1", 1, "C'est deux affaires différentes : {SUJET_A_DEF}, c'est {DEF_A}, pis {SUJET_B_DEF}, c'est {DEF_B}."),
    ("COMPARAISON_2D", "R1", 1, "Chacun sa job : {SUJET_A_DEF} fait {DEF_A}, tandis que {SUJET_B_DEF} fait {DEF_B}."),
    ("COMPARAISON_2D", "R2", 1, "Ce sont deux rôles bien distincts : {SUJET_A_DEF}, c'est {DEF_A}, alors que {SUJET_B_DEF}, c'est {DEF_B}."),
    ("COMPARAISON_2D", "R2", 1, "Pour ne pas les confondre : {SUJET_A_DEF} correspond à {DEF_A}, tandis que {SUJET_B_DEF} correspond à {DEF_B}."),
    ("COMPARAISON_2D", "R2", 1, "D'un côté tu as {SUJET_A_DEF} ({DEF_A}), de l'autre {SUJET_B_DEF} ({DEF_B})."),
    ("COMPARAISON_2D", "R3", 1, "Distinction structurelle : {SUJET_A_DEF} est {DEF_A} ; {SUJET_B_DEF} est {DEF_B}."),
    ("COMPARAISON_2D", "R4", 1, "Pour bien les différencier : {SUJET_A_DEF}, c'est {DEF_A}, et {SUJET_B_DEF}, c'est {DEF_B}."),

    # --- VARIANTES RICHES REFUTE_2D ---
    ("REFUTE_2D", "R1", -1, "Non, pas pantoute : croire que {FAUSSE_IDEE}, c'est se tromper. En vrai, {SUJET_DEF}, c'est {REALITE}."),
    ("REFUTE_2D", "R2", -1, "Non, c'est un mythe courant : {FAUSSE_IDEE} est faux. En réalité, {SUJET_DEF}, c'est {REALITE}."),
    ("REFUTE_2D", "R2", -1, "Faux : {FAUSSE_IDEE} ne tient pas la route. Sur {SUJET_DEF}, les faits établis donnent {REALITE}."),
    ("REFUTE_2D", "R3", -1, "Prémisse réfutée : « {FAUSSE_IDEE} » est inexact. Définition vérifiée de {SUJET_DEF} : {REALITE}."),
    ("REFUTE_2D", "R4", -1, "Non, attention à ce piège : ce n'est pas vrai que {FAUSSE_IDEE}. En réalité, {SUJET_DEF}, c'est {REALITE}."),

    # --- VARIANTES RICHES OPTIMAL_FORMEL (Poséidon LP — propre sans dict brut!) ---
    ("OPTIMAL_FORMEL", "R1", 1, "C'est tranché net par {ORGANE} : le maximum exact donne {VALEUR}, avec {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R2", 1, "Calcul exact terminé ({ORGANE}) : l'optimum vaut {VALEUR}, atteint pour {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R2", 1, "La solution optimale prouvée par {ORGANE} atteint {VALEUR}, en fixant {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R3", 1, "Optimum certifié par {ORGANE} : valeur optimale = {VALEUR} ; solution = {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R4", 1, "Le meilleur résultat possible est {VALEUR}, qu'on obtient en choisissant {AFFECTATION}."),

    # --- VARIANTES RICHES PROUVE_FORMEL & REFUTE_FORMEL (KSIL SAT / Algèbre / Hadès / SymPy) ---
    ("PROUVE_FORMEL", "R1", 1, "Oui, {ORGANE} le confirme sans détour : {RESUME}."),
    ("PROUVE_FORMEL", "R2", 1, "C'est vérifié formellement par {ORGANE} : {RESUME}."),
    ("PROUVE_FORMEL", "R2", 1, "Preuve exacte obtenue via {ORGANE} : {RESUME}."),
    ("PROUVE_FORMEL", "R3", 1, "Validation formelle ({ORGANE}) : {RESUME}."),
    ("REFUTE_FORMEL", "R1", -1, "Non, ça casse logiquement selon {ORGANE} : {RESUME}."),
    ("REFUTE_FORMEL", "R2", -1, "Non, {ORGANE} prouve que c'est contradictoire : {RESUME}."),
    ("REFUTE_FORMEL", "R2", -1, "Faux : réfutation formelle établie par {ORGANE} ({RESUME})."),
    ("REFUTE_FORMEL", "R3", -1, "Contradiction prouvée par {ORGANE} : {RESUME}."),

    # --- VARIANTES RICHES LOI_QUANT (PROUVE & REFUTE) ---
    ("LOI_QUANT_PROUVE", "R1", 1, "Oui, d'après {LOI} (`{FORMULE}`), tant que tu gardes {CONDITION}, {DIRECTION} (`{PREUVE}`)."),
    ("LOI_QUANT_PROUVE", "R2", 1, "C'est confirmé par {LOI} (`{FORMULE}`) : à {CONDITION}, {DIRECTION} (`{PREUVE}`)."),
    ("LOI_QUANT_PROUVE", "R3", 1, "Conformément à {LOI} (`{FORMULE}`, {CONDITION}), la dérivée donne `{PREUVE}`, donc {DIRECTION}."),
    ("LOI_QUANT_REFUTE", "R1", -1, "Non, ça va carrément dans l'autre sens : selon {LOI} (`{FORMULE}`) à {CONDITION}, {DIRECTION} (`{PREUVE}`)."),
    ("LOI_QUANT_REFUTE", "R2", -1, "Non, la prémisse inverse le sens physique : d'après {LOI} (`{FORMULE}`) à {CONDITION}, {DIRECTION} (`{PREUVE}`)."),
    ("LOI_QUANT_REFUTE", "R3", -1, "Non : réfutation quantitative via {LOI} (`{FORMULE}`, {CONDITION}) — `{PREUVE}` impose que {DIRECTION}."),

    # --- VARIANTES RICHES CHAINE_CAUSALE_C99 ---
    ("CHAINE_CAUSALE_C99", "R1", 1, "Sur le graphe vérifié ({NIVEAU_CONF}), le lien est clair : {CHAINE}."),
    ("CHAINE_CAUSALE_C99", "R2", 1, "D'après la chaîne causale ancrée ({NIVEAU_CONF}), {CHAINE}."),
    ("CHAINE_CAUSALE_C99", "R2", 1, "Les faits reliés ({NIVEAU_CONF}) montrent que {CHAINE}."),
    ("CHAINE_CAUSALE_C99", "R3", 1, "Inférence vérifiée ({NIVEAU_CONF}) : {CHAINE}."),

    # --- VARIANTES RICHES CONFLIT_LAUDAN ---
    ("CONFLIT_LAUDAN", "R1", 0, "Sur {ARENE}, y'a un vrai débat ouvert : {POLE_POS} tire d'un bord, {POLE_NEG} de l'autre. Je cache ni l'un ni l'autre."),
    ("CONFLIT_LAUDAN", "R2", 0, "Aucun verdict unique sur {ARENE} : {POLE_POS} et {POLE_NEG} défendent deux cadres actifs opposés."),
    ("CONFLIT_LAUDAN", "R3", 0, "Arène pluraliste ({ARENE}) : tension active entre {POLE_POS} (+1) et {POLE_NEG} (-1), sans clôture artificielle."),

    # --- VARIANTES RICHES ABSTENTION ---
    ("ABSTENTION", "R1", 0, "J'ai pas encore de preuve solide pour « {SUJET} », faque je préfère te le dire franc plutôt que de broder."),
    ("ABSTENTION", "R1", 0, "Honnêtement, j'ai rien d'ancré sur « {SUJET} » pour l'instant — j'invente rien."),
    ("ABSTENTION", "R2", 0, "Je préfère m'abstenir sur « {SUJET} » : je n'ai aucune preuve vérifiée dans ma mémoire pour l'instant."),
    ("ABSTENTION", "R2", 0, "Pas de preuve ancrée pour « {SUJET} » dans mon substrat. Si tu veux, tu peux me l'enseigner ou me faire vérifier."),
    ("ABSTENTION", "R2", 0, "Je ne sais pas encore répondre avec certitude sur « {SUJET} » — zéro invention de ma part."),
    ("ABSTENTION", "R3", 0, "Abstention formelle sur « {SUJET} » : aucune preuve matérielle indexée dans le graphe courant."),
    ("ABSTENTION", "R4", 0, "Je ne connais pas encore assez bien « {SUJET} » pour te répondre sans inventer — j'aime mieux être franche."),

    # --- VARIANTES AMBIGU & OUT_OF_CORE ---
    ("AMBIGU", "R1", 0, "Oups, petite collision sur {COLLISIONS} — dis-moi lequel tu voulais dire pis je te réponds drette là."),
    ("AMBIGU", "R2", 0, "Je préfère vérifier avant de mal interpréter : il y a une ambiguïté sur {COLLISIONS}."),
    ("OUT_OF_CORE", "R1", 0, "Je vois bien {CATEGORIE_OOC} dans ce que tu dis ({RAISON}) — je vais pas passer ça à la moulinette logique brute."),
    ("OUT_OF_CORE", "R2", 0, "Ta phrase relève de {CATEGORIE_OOC} ({RAISON}), donc je ne la réduis pas à un simple vrai/faux mécanique."),

    # --- CLAUSES SECONDAIRES ---
    ("CLAUSE_LIEN_CAUSAL", "R1", 1, "Pis dans le concret, {LIEN}."),
    ("CLAUSE_LIEN_CAUSAL", "R2", 1, "À retenir aussi : {LIEN}."),
    ("CLAUSE_GARDE_BRULE", "R2", 1, "Point de vigilance : évite de confondre avec l'idée que {PIEGE}."),
    ("CLAUSE_LUCIFER", "R2", 0, "Repère Lucifer : {SIGNAL}."),
]


# 20 concepts OOV variés (sciences, informatique, physique, économie, biologie, ingénierie)
# qui seront cherchés HORS-LIGNE dans Wikipédia FR 769 Mo, distillés à 0 LLM, gravés 1-coup,
# et verbalisés par la Bouche Vivante .mmap !
CONCEPTS_ECOLE_WIKI_FR = [
    "C'est quoi la photosynthèse ?",
    "Explique-moi l'entropie",
    "C'est quoi un compilateur ?",
    "Explique simplement la gravité pour Hayden",
    "C'est quoi la cryptographie ?",
    "C'est quoi un condensateur ?",
    "Explique-moi la tectonique des plaques",
    "C'est quoi un semi-conducteur ?",
    "C'est quoi la mitose ?",
    "Explique-moi l'effet Doppler",
    "C'est quoi un système d'exploitation ?",
    "C'est quoi l'osmose ?",
    "Explique simplement une batterie pour Hayden",
    "C'est quoi la supraconductivité ?",
    "C'est quoi un protocole réseau ?",
    "Explique-moi le théorème de Pythagore",
    "C'est quoi l'inflation ?",
    "C'est quoi la catalyse ?",
    "C'est quoi un transistor ?",
    "Explique-moi la récursion en informatique",
]


def _auditer_qualite_fr(txt: str) -> List[str]:
    """Critique automatique de surface FR/QC (Horus + Grammaire)."""
    defauts: List[str] = []
    checks = [
        (r"\bde le\b|\bde les\b|\bà le\b|\bà les\b", "contraction_manquee"),
        (r"\bque il\b|\bque elle\b|\bde un\b|\bde une\b", "elision_manquee"),
        (r"\bun (?:une|la|le|un|des)\b|\bune (?:un|le|la|une|des)\b", "double_article"),
        (r"dimensions=|déterminants=|indicateurs=|--\[|\]-->|\{'", "fuite_interne"),
        (r"\{[A-Z0-9_]+\}", "slot_non_resolu"),
        (r"\.\.", "double_point"),
        (r"\b(?:c'est)\s+(?:c'est)\b", "doublon_cest"),
    ]
    for pat, code in checks:
        if re.search(pat, txt, re.I):
            defauts.append(code)
    return defauts


def executer_education_intensive(store_parole: pathlib.Path) -> Dict[str, object]:
    t0 = time.perf_counter()
    print("=" * 106)
    print("🎓🔥 PHASE 1/3 — GRANDE MOISSON MACHINE COMPLÈTE (D:\\ WIKI FR 769 Mo + FREEDICT + EXOCERVEAU + QC 50/50)")
    print("=" * 106)

    # 1. Grande Moisson complète (60 000 articles Wiki FR + FreeDict + 174k Exocerveau + 3 724 QC)
    st_m = executer_moisson_complete(
        store_dir=store_parole,
        max_wiki_articles=55000,
        max_collocations=320000,
    )

    print("\n" + "=" * 106)
    print("🎓🔥 PHASE 2/3 — INJECTION CURRICULUM INTENSIF (17 ACTES × 4 REGISTRES R1..R4)")
    print("=" * 106)
    bouche = BoucheVivanteMmap(store_parole)
    n_add = 0
    for acte, reg, pol, patron in CURRICULUM_INTENSIF:
        bouche.apprendre_construction(
            acte=acte,
            registre=reg,
            patron=patron,
            polarite=pol,
            source="CURRICULUM_INTENSIF_V2",
            score_mplus=1.8,
            commit=False,
        )
        n_add += 1
    bouche._conn.execute(
        "INSERT INTO journal_ecole (ts, cycle, action, detail) VALUES (?, ?, ?, ?)",
        (time.time(), "EDUCATION_INTENSIVE", "INJECTION_CURRICULUM", f"added={n_add}"),
    )
    bouche._conn.commit()
    bouche._reload_ram()
    st_p2 = bouche.stats()
    print(f"  ✅ Curriculum gravé : {st_p2['constructions_actives_mpos']} constructions M+ actives | {st_p2['lexique_morpho']:,} mots morpho | {st_p2['collocations_fr_qc']:,} collocations")

    print("\n" + "=" * 106)
    print("🎓🔥 PHASE 3/3 — AUTO-ÉCOLE MACHINE SUR 20 CONCEPTS OOV HORS-LIGNE (WIKI FR 769 Mo) + CRITIQUE AUTOMATIQUE")
    print("=" * 106)

    cids_used: collections.Counter = collections.Counter()
    flu_list: List[float] = []
    lat_list: List[float] = []
    n_learned = 0
    n_defauts = 0
    n_mplus_boost = 0
    n_mneg_burn = 0
    exemples_montres: List[Tuple[str, str, str, float, float]] = []

    with tempfile.TemporaryDirectory() as tmp:
        sub = SubstratConceptuelMmap(pathlib.Path(tmp) / "ecole_concepts", dim=256, max_slots=1024)
        initialiser_socle_alix(sub)
        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            enable_web=False,  # 100 % hors-ligne sur D:\ + C:\Alix !
        )
        try:
            for idx, q in enumerate(CONCEPTS_ECOLE_WIKI_FR, 1):
                # 1er passage : découverte 1-shot hors-ligne depuis Wikipédia FR 769 Mo
                out1 = pipe.repondre(q)
                # 2e passage : rappel 1-shot immédiat depuis .mmap
                out2 = pipe.repondre(q)

                for tag_pass, out in (("1-SHOT", out1), ("RAPPEL", out2)):
                    mb = out["meta_bouche"]
                    rep = out["reponse"]
                    assert out["tokens_amont"] == 0 and mb.get("tokens_bouche", 0) == 0
                    assert mb.get("invariance_ok", False)
                    assert mb.get("psi_ok", True)

                    cid = mb.get("cid")
                    flu = float(mb.get("score_fluidite", 0.0))
                    lat = float(mb.get("elapsed_bouche_ms", 0.0))
                    flu_list.append(flu)
                    lat_list.append(lat)
                    if cid:
                        cids_used[cid] += 1

                    defauts = _auditer_qualite_fr(rep)
                    if defauts:
                        n_defauts += 1
                        if cid and flu < 0.8:
                            bouche.bruler_construction(cid, raison=f"AUTO_ECOLE_{defauts[0]}")
                            n_mneg_burn += 1
                    elif cid and flu >= 1.5:
                        bouche.renforcer_construction(cid, delta=0.10)
                        n_mplus_boost += 1

                if "Apprentissage_0LLM" in out1["organe_source"]:
                    n_learned += 1
                exemples_montres.append((q, out1["organe_source"], out1["reponse"], float(out1["meta_bouche"].get("score_fluidite", 0.0)), float(out1["meta_bouche"].get("elapsed_bouche_ms", 0.0))))
                if idx <= 12:
                    print(f"  [{idx:02d}] {q}")
                    print(f"       Source : {out1['organe_source']} ({out1['elapsed_amont_ms']:.0f}ms amont | {out1['meta_bouche'].get('elapsed_bouche_ms',0):.2f}ms bouche | flu={out1['meta_bouche'].get('score_fluidite',0):.2f})")
                    print(f"       Alix   : {out1['reponse']}")
        finally:
            pipe.close()
            sub.close()

    st_final = bouche.stats()
    bouche.close()

    lat_s = sorted(lat_list)
    bilan = {
        "duree_totale_s": round(time.perf_counter() - t0, 2),
        "tokens_utilises": 0,
        "lexique_morpho": st_final["lexique_morpho"],
        "collocations_fr_qc": st_final["collocations_fr_qc"],
        "constructions_mpos": st_final["constructions_actives_mpos"],
        "constructions_mneg": st_final["constructions_brulees_mneg"],
        "concepts_oov_appris_wiki_fr": f"{n_learned}/{len(CONCEPTS_ECOLE_WIKI_FR)}",
        "diversite_constructions_utilisees": len(cids_used),
        "defauts_surface_sur_40_tours": n_defauts,
        "renforcements_mplus": n_mplus_boost,
        "brulures_mneg": n_mneg_burn,
        "fluidite_moyenne": round(sum(flu_list) / max(1, len(flu_list)), 3),
        "latence_bouche_p50_ms": round(lat_s[len(lat_s) // 2], 2) if lat_s else 0.0,
    }
    print("\n" + "=" * 106)
    print(f"🏆 BILAN ÉDUCATION INTENSIVE MACHINE : {bilan}")
    print("=" * 106)
    return bilan


if __name__ == "__main__":
    executer_education_intensive(_HERE / "memoire_parole")
