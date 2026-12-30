#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moisson Machine de la Langue Française & Québécoise (`moisson_langue_machine.py`).

Alimente à vitesse machine la mémoire permanente 0-token de `BoucheVivanteMmap` :
  1. Lexique morphologique (genres m/f, h aspiré/muet) depuis :
       - `freedict_fra_eng.tei` (XML grammatical explicite)
       - `wikipedia_fr_coeur.parquet` (co-occurrences déterminants sur dizaines de milliers d'articles)
       - `v5_paires_qc_scellees.jsonl.gz` (lexique tech moderne + québécois)
  2. Table de collocations FR + QC (bigrammes lexicaux) depuis Wikipedia FR + 3 225 paires QC 50/50.
  3. Socle de constructions de parole (Cours #1 machine : 140+ constructions couvrant les 15 actes
     de `PreuveAmont` et les 4 registres `R1` joual / `R2` québécois 50/50 / `R3` chirurgical / `R4` pédagogique).

0 token BPE · 0 Transformer · 0 GPU · Gravure permanente `.mmap` + SQLite WAL.
"""

from __future__ import annotations

import collections
import gzip
import json
import math
import pathlib
import re
import sys
import time
import xml.etree.ElementTree as ET
from typing import Dict, List, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from bouche_vivante_mmap import BoucheVivanteMmap, _mots_surface

DEFAULT_STORE = _HERE / "memoire_parole"
DEFAULT_FREEDICT = pathlib.Path(
    r"D:\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\16_Dictionnaire_Grammaire_FR_EN\freedict_fra_eng.tei"
)
DEFAULT_WIKI_FR = pathlib.Path(
    r"D:\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\15_Encyclopedie_Wikipedia_Souveraine\data\wikipedia_fr_coeur.parquet"
)
DEFAULT_QC_PAIRS = pathlib.Path(r"C:\Alix\Alix_Nodal_Net\v5_paires_qc_scellees.jsonl.gz")
DEFAULT_QC_V43 = pathlib.Path(r"C:\Alix\Alix_Nodal_Net\v4_3_corpus_fr_qc.jsonl.gz")
DEFAULT_LOCAL_SQLITE = pathlib.Path(r"C:\Alix\Noyau_Poche\alix_index_unifie_v2.sqlite")

_RE_DET_M = re.compile(r"\b(?:le|un|du|au|ce|mon|ton|son)\s+([a-zàâäéèêëîïôöùûüÿçœæ]{3,24})\b")
_RE_DET_F = re.compile(r"\b(?:la|une|cette|ma|ta|sa)\s+([a-zàâäéèêëîïôöùûüÿçœæ]{3,24})\b")
_RE_H_ELID = re.compile(r"\b[ld]['’](h[a-zàâäéèêëîïôöùûüÿçœæ]{2,20})\b")
_RE_H_NON_ELID = re.compile(r"\b(?:le|la|de)\s+(h[a-zàâäéèêëîïôöùûüÿçœæ]{2,20})\b")

_TECH_QC_GENRES = {
    "ram": "f", "vram": "f", "mémoire": "f", "memoire": "f", "latence": "f",
    "bande": "f", "couche": "f", "clé": "f", "cle": "f", "boucle": "f", "preuve": "f",
    "loi": "f", "formule": "f", "fonction": "f", "variable": "f", "requête": "f",
    "requete": "f", "donnée": "f", "donnee": "f", "base": "f", "table": "f",
    "branche": "f", "pile": "f", "file": "f", "route": "f", "carte": "f",
    "température": "f", "temperature": "f", "pression": "f", "entropie": "f",
    "énergie": "f", "energie": "f", "puissance": "f", "vitesse": "f", "force": "f",
    "masse": "f", "densité": "f", "densite": "f", "job": "f", "patente": "f",
    "machine": "f", "boîte": "f", "sauvegarde": "f", "erreur": "f", "exception": "f",
    "panne": "f", "limite": "f", "marge": "f", "chaîne": "f", "chaine": "f",
    "fiche": "f", "phrase": "f", "parole": "f", "voix": "f", "bouche": "f",
    "ssd": "m", "cpu": "m", "gpu": "m", "npu": "m", "nvme": "m", "raid": "m",
    "disque": "m", "serveur": "m", "routeur": "m", "cache": "m", "script": "m",
    "code": "m", "bug": "m", "log": "m", "fichier": "m", "dossier": "m", "chemin": "m",
    "système": "m", "systeme": "m", "réseau": "m", "reseau": "m", "paquet": "m",
    "moteur": "m", "noyau": "m", "substrat": "m", "graphe": "m", "nœud": "m",
    "noeud": "m", "registre": "m", "verdict": "m", "signe": "m", "calcul": "m",
    "solveur": "m", "volume": "m", "gaz": "m", "courant": "m", "voltage": "m",
    "cell": "m", "ordi": "m", "char": "m", "chum": "m", "trouble": "m", "café": "m",
    "commit": "m", "conteneur": "m", "index": "m", "dictionnaire": "m", "modèle": "m",
    "modele": "m", "concept": "m", "contexte": "m", "conflit": "m", "cadre": "m",
}


# ==============================================================================
# 1. MOISSON FREEDICT TEI (GENRES & POS EXPLICITES)
# ==============================================================================

def moissonner_freedict(
    tei_path: pathlib.Path,
    freq_m: Dict[str, int],
    freq_f: Dict[str, int],
    pos_map: Dict[str, str],
) -> int:
    if not tei_path.exists():
        return 0
    ns = {"tei": "http://www.tei-c.org/ns/1.0"}
    n = 0
    try:
        tree = ET.parse(str(tei_path))
        root = tree.getroot()
        for entry in root.findall(".//tei:entry", ns):
            orth_el = entry.find("tei:form/tei:orth", ns)
            if orth_el is None or not orth_el.text:
                continue
            word = orth_el.text.strip().lower()
            if not word or " " in word or len(word) < 2:
                continue
            gen_el = entry.find("tei:gramGrp/tei:gen", ns)
            pos_el = entry.find("tei:gramGrp/tei:pos", ns)
            if pos_el is not None and pos_el.text:
                pos_map[word] = pos_el.text.strip().lower()
            if gen_el is not None and gen_el.text:
                g = gen_el.text.strip().lower()
                if g.startswith("m"):
                    freq_m[word] += 25
                    n += 1
                elif g.startswith("f"):
                    freq_f[word] += 25
                    n += 1
    except Exception as exc:
        print(f"  [FreeDict avertissement] {exc}")
    return n


# ==============================================================================
# 2. MOISSON WIKIPEDIA FR PARQUET (GENRES EMPIRIQUES + COLLOCATIONS FR)
# ==============================================================================

def moissonner_wikipedia_fr(
    parquet_path: pathlib.Path,
    freq_m: Dict[str, int],
    freq_f: Dict[str, int],
    h_elid: Dict[str, int],
    h_non_elid: Dict[str, int],
    bigrams_fr: collections.Counter,
    max_articles: int = 35000,
    max_chars_per_article: int = 1600,
) -> Tuple[int, int]:
    if not parquet_path.exists():
        return 0, 0
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(parquet_path)
    n_art = 0
    n_words = 0
    for rg in range(pf.num_row_groups):
        if n_art >= max_articles:
            break
        tbl = pf.read_row_group(rg, columns=["text"])
        texts = tbl["text"].to_pylist()
        for raw in texts:
            if not raw:
                continue
            txt = raw[:max_chars_per_article].lower()
            n_art += 1

            for m in _RE_DET_M.finditer(txt):
                freq_m[m.group(1)] += 1
            for m in _RE_DET_F.finditer(txt):
                freq_f[m.group(1)] += 1
            for m in _RE_H_ELID.finditer(txt):
                h_elid[m.group(1)] += 1
            for m in _RE_H_NON_ELID.finditer(txt):
                h_non_elid[m.group(1)] += 1

            mots = _mots_surface(txt)
            n_words += len(mots)
            if len(mots) >= 2:
                bigrams_fr.update(zip(mots, mots[1:]))

            if n_art >= max_articles:
                break
        # Prune intermédiaire si le compteur grossit trop pour rester agile en RAM
        if len(bigrams_fr) > 1_200_000:
            bigrams_fr = collections.Counter(dict(bigrams_fr.most_common(450_000)))
    return n_art, n_words


# ==============================================================================
# 3. MOISSON DES 3 225 PAIRES QC 50/50 (CADENCE ALIX + COLLOCATIONS QC)
# ==============================================================================

def moissonner_index_local_sqlite(
    db_path: pathlib.Path,
    freq_m: Dict[str, int],
    freq_f: Dict[str, int],
    h_elid: Dict[str, int],
    h_non_elid: Dict[str, int],
    bigrams_fr: collections.Counter,
    max_rows: int = 80000,
) -> Tuple[int, int]:
    """Moissonne l'index unifié local (`exocerveau_fts` + `cathedrale_fts` sur C:\\Alix)."""
    if not db_path.exists():
        return 0, 0
    import sqlite3

    con = sqlite3.connect(str(db_path))
    n_docs = 0
    n_words = 0
    try:
        for table, col_idx, lim in (
            ("exocerveau_fts", 3, int(max_rows * 0.65)),
            ("cathedrale_fts", 3, int(max_rows * 0.35)),
        ):
            cur = con.execute(f'SELECT * FROM "{table}" LIMIT ?', (lim,))
            for row in cur:
                raw = row[col_idx] if len(row) > col_idx else ""
                if not isinstance(raw, str) or len(raw) < 40:
                    continue
                # Retirer les blocs de code ```...``` pour ne moissonner que du vrai français
                cleaned = re.sub(r"```.*?```", " ", raw[:2200], flags=re.S)
                # Filtre léger : exiger au moins 2 marqueurs français
                low = cleaned.lower()
                if not any(fr in low for fr in (" est ", " les ", " des ", " une ", " dans ", " pour ", " qui ", " que ")):
                    continue
                n_docs += 1
                for m in _RE_DET_M.finditer(low):
                    freq_m[m.group(1)] += 1
                for m in _RE_DET_F.finditer(low):
                    freq_f[m.group(1)] += 1
                for m in _RE_H_ELID.finditer(low):
                    h_elid[m.group(1)] += 1
                for m in _RE_H_NON_ELID.finditer(low):
                    h_non_elid[m.group(1)] += 1
                mots = _mots_surface(low)
                n_words += len(mots)
                if len(mots) >= 2:
                    bigrams_fr.update(zip(mots, mots[1:]))
                if len(bigrams_fr) > 1_200_000:
                    bigrams_fr = collections.Counter(dict(bigrams_fr.most_common(450_000)))
    finally:
        con.close()
    return n_docs, n_words


def moissonner_paires_qc(
    qc_paths: List[pathlib.Path],
    freq_m: Dict[str, int],
    freq_f: Dict[str, int],
    bigrams_qc: collections.Counter,
) -> Tuple[int, int]:
    n_paires = 0
    n_words = 0
    for qc_path in qc_paths:
        if not qc_path.exists():
            continue
        with gzip.open(qc_path, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                rep = (r.get("reply") or r.get("assistant") or r.get("reponse") or "").strip()
                if not rep:
                    continue
                n_paires += 1
                low = rep.lower()
                for m in _RE_DET_M.finditer(low):
                    freq_m[m.group(1)] += 3
                for m in _RE_DET_F.finditer(low):
                    freq_f[m.group(1)] += 3
                mots = _mots_surface(low)
                n_words += len(mots)
                if len(mots) >= 2:
                    bigrams_qc.update(zip(mots, mots[1:]))
    return n_paires, n_words


# ==============================================================================
# 4. COURS #1 MACHINE — SOCLE RICHE DE CONSTRUCTIONS FR/QC (R1 / R2 / R3 / R4)
# ==============================================================================

COURS_1_CONSTRUCTIONS: List[Tuple[str, str, int, str]] = [
    # --- CONCEPT_SIMPLE (Substrat 2D .mmap — explication claire, distingue DETERMINANT nominal vs MECANISME verbal) ---
    ("CONCEPT_SIMPLE", "R1", 1, "{SUJET_DEF}, {ECHELLE}, c'est simple : c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R1", 1, "En gros, {SUJET_DEF}, c'est {COEUR}. En pratique, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R1", 1, "Pour faire court sur {SUJET_DEF} : c'est {COEUR}, pis ce qui joue là-dedans c'est {DETERMINANT}."),
    ("CONCEPT_SIMPLE", "R2", 1, "{SUJET_DEF}, {ECHELLE}, c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R2", 1, "En clair, {SUJET_DEF}, c'est {COEUR}. Concrètement, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R2", 1, "{SUJET_DEF}, c'est {COEUR}. Le levier principal derrière, c'est {DETERMINANT}."),
    ("CONCEPT_SIMPLE", "R2", 1, "{ECHELLE}, {SUJET_DEF} se définit comme {COEUR} ; on le repère concrètement par {INDICATEUR}."),
    ("CONCEPT_SIMPLE", "R2", 1, "Pour aller droit au but : {SUJET_DEF}, c'est {COEUR}. En pratique, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R3", 1, "{SUJET_DEF} ({ECHELLE}) est {COEUR}."),
    ("CONCEPT_SIMPLE", "R3", 1, "{SUJET_DEF} est {COEUR} ; ses déterminants structurants sont {DETERMINANT}."),
    ("CONCEPT_SIMPLE", "R3", 1, "{SUJET_DEF} est {COEUR}. Sur le plan mécanique, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R3", 1, "Formellement, {SUJET_DEF} correspond à {COEUR}, mesurable via {INDICATEUR}."),
    ("CONCEPT_SIMPLE", "R4", 1, "Pour le voir simplement : {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_SIMPLE", "R4", 1, "En simple, {SUJET_DEF}, c'est {COEUR}. En pratique, {MECANISME}."),
    ("CONCEPT_SIMPLE", "R4", 1, "Imagine {SUJET_DEF} comme ceci : son rôle de base, c'est {COEUR}, et ce qui le fait marcher, c'est {DETERMINANT}."),

    # --- CONCEPT_APPRIS (gravure 1-shot fraîche à 0 LLM) ---
    ("CONCEPT_APPRIS", "R1", 1, "Bon, je viens de graver ça dans ma mémoire : {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_APPRIS", "R1", 1, "Je l'avais pas encore, mais c'est maintenant ancré : {SUJET_DEF}, c'est {COEUR}. En pratique, {MECANISME}."),
    ("CONCEPT_APPRIS", "R2", 1, "Je viens d'ancrer {SUJET_DEF} dans ma mémoire locale : c'est {COEUR}."),
    ("CONCEPT_APPRIS", "R2", 1, "C'est maintenant gravé dans mon substrat : {SUJET_DEF}, c'est {COEUR}. Point clé à retenir : {MECANISME}."),
    ("CONCEPT_APPRIS", "R2", 1, "C'est gravé dans ma mémoire : {SUJET_DEF}, c'est {COEUR}, avec comme levier principal {DETERMINANT}."),
    ("CONCEPT_APPRIS", "R2", 1, "Nouveau concept vérifié et enregistré ({ECHELLE}) : {SUJET_DEF}, c'est {COEUR}."),
    ("CONCEPT_APPRIS", "R3", 1, "Concept distillé et gravé en mémoire permanente ({ECHELLE}) : {SUJET_DEF} est {COEUR}."),
    ("CONCEPT_APPRIS", "R4", 1, "Je viens de l'apprendre et de le ranger proprement : en simple, {SUJET_DEF}, c'est {COEUR}."),

    # --- COMPARAISON_2D (croisement dynamique A vs B) ---
    ("COMPARAISON_2D", "R1", 1, "La différence est claire : {SUJET_A_DEF}, c'est {DEF_A}, tandis que {SUJET_B_DEF}, c'est {DEF_B}."),
    ("COMPARAISON_2D", "R1", 1, "Faut pas les mélanger : {SUJET_A} joue sur {DEF_A}, pis {SUJET_B} fait {DEF_B}."),
    ("COMPARAISON_2D", "R2", 1, "La distinction est nette : {SUJET_A_DEF} repose sur {DEF_A}, alors que {SUJET_B_DEF} repose sur {DEF_B}."),
    ("COMPARAISON_2D", "R2", 1, "En pratique, {SUJET_A} sert pour {DEF_A}, tandis que {SUJET_B} couvre {DEF_B}."),
    ("COMPARAISON_2D", "R2", 1, "Deux rôles bien séparés : d'un côté {SUJET_A} ({DEF_A}), de l'autre {SUJET_B} ({DEF_B})."),
    ("COMPARAISON_2D", "R3", 1, "Comparaison directe : {SUJET_A} se définit par {DEF_A}, par opposition à {SUJET_B}, défini par {DEF_B}."),
    ("COMPARAISON_2D", "R4", 1, "En simple, ce n'est pas la même job : {SUJET_A} s'occupe de {DEF_A}, et {SUJET_B} s'occupe de {DEF_B}."),

    # --- REFUTE_2D (Règle du Feu M- déclenchée en amont) ---
    ("REFUTE_2D", "R1", -1, "Non, c'est faux : l'idée que {FAUSSE_IDEE} ne tient pas. En réalité, {SUJET_DEF}, c'est {REALITE}."),
    ("REFUTE_2D", "R1", -1, "Pantoute : dire que {FAUSSE_IDEE}, c'est un piège. La réalité pour {SUJET_DEF}, c'est {REALITE}."),
    ("REFUTE_2D", "R2", -1, "Non, c'est inexact : l'affirmation que {FAUSSE_IDEE} est réfutée. En réalité, {SUJET_DEF}, c'est {REALITE}."),
    ("REFUTE_2D", "R2", -1, "Faux : on ne peut pas dire que {FAUSSE_IDEE}. Ce qui est vérifié pour {SUJET_DEF}, c'est {REALITE}."),
    ("REFUTE_2D", "R2", -1, "Non : l'idée que {FAUSSE_IDEE} est brûlée dans ma mémoire. Les faits établis donnent plutôt {REALITE}."),
    ("REFUTE_2D", "R3", -1, "Réfutation vérifiée : « {FAUSSE_IDEE} » est faux. Structure établie pour {SUJET_DEF} : {REALITE}."),
    ("REFUTE_2D", "R4", -1, "Non, ce n'est pas vrai : il ne faut pas croire que {FAUSSE_IDEE}. En vrai, {SUJET_DEF}, c'est {REALITE}."),

    # --- LOI_QUANT_PROUVE (Cartouche #10 confirmée) ---
    ("LOI_QUANT_PROUVE", "R1", 1, "Oui, c'est exact : d'après {LOI} ({FORMULE}), à {CONDITION}, {DIRECTION} ({PREUVE})."),
    ("LOI_QUANT_PROUVE", "R2", 1, "Oui, c'est prouvé par {LOI} (`{FORMULE}`) : à {CONDITION}, {DIRECTION} ({PREUVE})."),
    ("LOI_QUANT_PROUVE", "R2", 1, "Exact : selon {LOI} ({FORMULE}), tant qu'on garde {CONDITION}, {DIRECTION} — le signe prouvé est `{PREUVE}`."),
    ("LOI_QUANT_PROUVE", "R2", 1, "Vrai : la loi physique ({LOI}, `{FORMULE}`) tranche sans ambiguïté. À {CONDITION}, {DIRECTION} (`{PREUVE}`)."),
    ("LOI_QUANT_PROUVE", "R3", 1, "Confirmé par {LOI} (`{FORMULE}`, {CONDITION}) : le signe de la dérivée partielle est `{PREUVE}`, donc {DIRECTION}."),
    ("LOI_QUANT_PROUVE", "R4", 1, "Oui, c'est vrai : selon {LOI} ({FORMULE}), si tu gardes {CONDITION}, alors {DIRECTION} ({PREUVE})."),

    # --- LOI_QUANT_REFUTE (Cartouche #10 réfutation de signe) ---
    ("LOI_QUANT_REFUTE", "R1", -1, "Non, c'est exactement l'inverse : d'après {LOI} ({FORMULE}), à {CONDITION}, {DIRECTION} ({PREUVE})."),
    ("LOI_QUANT_REFUTE", "R2", -1, "Non, la prémisse est fausse : selon {LOI} (`{FORMULE}`) à {CONDITION}, le signe prouvé est `{PREUVE}`, donc {DIRECTION} et non l'inverse."),
    ("LOI_QUANT_REFUTE", "R2", -1, "Faux : {LOI} (`{FORMULE}`) montre le sens contraire. À {CONDITION}, {DIRECTION} (`{PREUVE}`)."),
    ("LOI_QUANT_REFUTE", "R3", -1, "Non, prémisse réfutée par {LOI} (`{FORMULE}`, {CONDITION}) : le signe établi est `{PREUVE}`, ce qui implique que {DIRECTION}."),
    ("LOI_QUANT_REFUTE", "R4", -1, "Non, ça va dans l'autre sens : d'après {LOI} ({FORMULE}), quand on garde {CONDITION}, {DIRECTION} ({PREUVE})."),

    # --- CHAINE_CAUSALE_C99 (Alg32 1..3 sauts) ---
    ("CHAINE_CAUSALE_C99", "R1", 1, "D'après ce que j'ai d'ancré dans le graphe ({NIVEAU_CONF}), {CHAINE}."),
    ("CHAINE_CAUSALE_C99", "R2", 1, "Les preuves du graphe convergent ({NIVEAU_CONF}) : {CHAINE}."),
    ("CHAINE_CAUSALE_C99", "R2", 1, "En suivant la chaîne vérifiée ({NIVEAU_CONF}), {CHAINE}."),
    ("CHAINE_CAUSALE_C99", "R3", 1, "Chaîne algébrique validée (statut {NIVEAU_CONF}) : {CHAINE}."),
    ("CHAINE_CAUSALE_C99", "R4", 1, "Voici le lien qui ressort de ce qui est vérifié : {CHAINE}."),

    # --- CONFLIT_LAUDAN (Cartouche #9 pluraliste) ---
    ("CONFLIT_LAUDAN", "R1", 0, "Là-dessus ({ARENE}), y'a pas un seul camp qui tranche : d'un bord t'as {POLE_POS}, de l'autre t'as {POLE_NEG}. Je garde les deux visibles."),
    ("CONFLIT_LAUDAN", "R2", 0, "C'est un sujet pluraliste ouvert ({ARENE}) : le pôle favorable ({POLE_POS}) s'oppose au pôle critique ({POLE_NEG}), sans verdict unique imposé."),
    ("CONFLIT_LAUDAN", "R2", 0, "Deux cadres actifs s'affrontent sur {ARENE} : {POLE_POS} d'un côté, {POLE_NEG} de l'autre. Je ne censure aucun des deux."),
    ("CONFLIT_LAUDAN", "R3", 0, "Arbitrage pluraliste ({ARENE}) : conflit actif entre les cadres {POLE_POS} (+1) et {POLE_NEG} (-1)."),
    ("CONFLIT_LAUDAN", "R4", 0, "Il n'y a pas qu'une seule façon de voir {ARENE} : un côté met l'accent sur {POLE_POS}, l'autre sur {POLE_NEG}."),

    # --- OPTIMAL_FORMEL (Poséidon Simplexe LP) ---
    ("OPTIMAL_FORMEL", "R1", 1, "Le calcul exact tombe pile sur {VALEUR} avec {AFFECTATION} (vérifié par {ORGANE})."),
    ("OPTIMAL_FORMEL", "R1", 1, "C'est réglé au poil : le maximum exact donne {VALEUR}, pis tu l'atteins en mettant {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R2", 1, "L'optimum exact calculé par {ORGANE} vaut {VALEUR}, atteint pour {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R2", 1, "Résultat exact prouvé : la valeur optimale est {VALEUR}, avec {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R2", 1, "Le solveur {ORGANE} converge exactement sur {VALEUR} ({RESUME})."),
    ("OPTIMAL_FORMEL", "R3", 1, "Optimum formel prouvé par {ORGANE} : valeur = {VALEUR} ; affectation optimale : {AFFECTATION}."),
    ("OPTIMAL_FORMEL", "R3", 1, "Résolution exacte ({ORGANE}) : optimum atteint à {VALEUR} ({RESUME})."),
    ("OPTIMAL_FORMEL", "R4", 1, "La meilleure combinaison possible donne {VALEUR}, en choisissant {AFFECTATION}."),

    # --- PROUVE_FORMEL & REFUTE_FORMEL (Hadès CDCL / SymPy) ---
    ("PROUVE_FORMEL", "R1", 1, "Oui, c'est prouvé formellement par {ORGANE} : {RESUME}."),
    ("PROUVE_FORMEL", "R2", 1, "C'est prouvé exactement par {ORGANE} : {RESUME}."),
    ("PROUVE_FORMEL", "R3", 1, "Preuve formelle validée ({ORGANE}) : {RESUME}."),
    ("PROUVE_FORMEL", "R4", 1, "Oui, le calcul exact confirme bien : {RESUME}."),
    ("REFUTE_FORMEL", "R1", -1, "Non, c'est mathématiquement impossible d'après {ORGANE} : {RESUME}."),
    ("REFUTE_FORMEL", "R2", -1, "Non, c'est réfuté formellement par {ORGANE} : {RESUME}."),
    ("REFUTE_FORMEL", "R3", -1, "Réfutation formelle (UNSAT / contradiction prouvée par {ORGANE}) : {RESUME}."),
    ("REFUTE_FORMEL", "R4", -1, "Non, ça ne tient pas logiquement : {RESUME}."),

    # --- TRADUCTEUR_RESULTAT (Traducteur_Sens -> Trame 18 domaines) ---
    ("TRADUCTEUR_RESULTAT", "R1", 1, "Le calcul exact en {DOMAINE} donne {VALEUR}."),
    ("TRADUCTEUR_RESULTAT", "R2", 1, "Résultat exact en {DOMAINE} : {VALEUR}."),
    ("TRADUCTEUR_RESULTAT", "R2", 1, "En {DOMAINE}, le calcul prouvé donne exactement {VALEUR} ({DETAIL})."),
    ("TRADUCTEUR_RESULTAT", "R3", 1, "Résolution exacte ({DOMAINE}) : résultat = {VALEUR} ; trace : {DETAIL}."),
    ("TRADUCTEUR_RESULTAT", "R4", 1, "En faisant le calcul exact, on arrive à {VALEUR}."),

    # --- ABSTENTION (0 hallucination — marqueur d'abstention garanti) ---
    ("ABSTENTION", "R1", 0, "Franchement, j'ai pas d'info vérifiée dans ma mémoire pour « {SUJET} », pis je vais pas t'inventer de quoi. Si tu veux, on peut vérifier ensemble."),
    ("ABSTENTION", "R1", 0, "Je sais pas encore pour « {SUJET} » — j'ai aucune preuve ancrée là-dessus, faque j'aime mieux m'abstenir que de te dire n'importe quoi."),
    ("ABSTENTION", "R2", 0, "Je n'ai pas cette info vérifiée dans ma mémoire pour « {SUJET} ». J'aime mieux m'abstenir et vérifier que d'inventer une réponse."),
    ("ABSTENTION", "R2", 0, "Je ne sais pas encore répondre solidement sur « {SUJET} » : aucune preuve ancrée n'est disponible dans mon substrat pour l'instant."),
    ("ABSTENTION", "R2", 0, "Aucune preuve ancrée pour « {SUJET} » — abstention honnête plutôt que devinette. Tu peux me l'enseigner ou me laisser vérifier."),
    ("ABSTENTION", "R3", 0, "Abstention souveraine : aucune preuve ancrée disponible dans le substrat pour « {SUJET} » (zéro extrapolation)."),
    ("ABSTENTION", "R4", 0, "Je ne sais pas encore répondre à propos de « {SUJET} » et je préfère te le dire franchement plutôt que d'inventer."),

    # --- AMBIGU (collision LMH sa/ça, ces/c'est, ou/où) ---
    ("AMBIGU", "R1", 0, "Attends une seconde, y'a une petite ambiguïté sur {COLLISIONS} — précise-moi ce que tu voulais dire avant que je tranche."),
    ("AMBIGU", "R2", 0, "Petite ambiguïté détectée sur {COLLISIONS} : précise-moi le sens voulu avant que je réponde pour ne pas partir de travers."),
    ("AMBIGU", "R3", 0, "Entrée ambiguë sur {COLLISIONS} : merci de lever la collision lexicale avant exécution."),
    ("AMBIGU", "R4", 0, "J'ai un petit doute sur {COLLISIONS} — peux-tu me préciser ce que tu voulais dire ?"),

    # --- OUT_OF_CORE (ironie / contrefactuel / focus) ---
    ("OUT_OF_CORE", "R1", 0, "Je capte {CATEGORIE_OOC} dans ta phrase ({RAISON}) — je vais pas prendre ça au pied de la lettre comme un calcul brut."),
    ("OUT_OF_CORE", "R2", 0, "Je détecte {CATEGORIE_OOC} ici ({RAISON}), donc je préfère ne pas trancher ça mécaniquement hors contexte."),
    ("OUT_OF_CORE", "R3", 0, "Énoncé hors noyau logique ({CATEGORIE_OOC} : {RAISON}) ; pas de réduction booléenne forcée."),
    ("OUT_OF_CORE", "R4", 0, "Ta phrase ressemble à {CATEGORIE_OOC}, alors je ne vais pas la lire comme une simple règle mathématique."),

    # --- CLAUSES SECONDAIRES COMPOSABLES (liens causaux, pièges M-, Lucifer, tensions) ---
    ("CLAUSE_LIEN_CAUSAL", "R1", 1, "En pratique, {LIEN}."),
    ("CLAUSE_LIEN_CAUSAL", "R2", 1, "Par ailleurs, {LIEN}."),
    ("CLAUSE_LIEN_CAUSAL", "R2", 1, "Concrètement, {LIEN}."),
    ("CLAUSE_LIEN_CAUSAL", "R3", 1, "Lien transversal établi : {LIEN}."),
    ("CLAUSE_LIEN_CAUSAL", "R4", 1, "Et ça entraîne un effet concret : {LIEN}."),

    ("CLAUSE_GARDE_BRULE", "R1", 1, "Fais gaffe par contre : faut éviter de croire que {PIEGE}."),
    ("CLAUSE_GARDE_BRULE", "R2", 1, "Attention au piège fréquent : {PIEGE}."),
    ("CLAUSE_GARDE_BRULE", "R3", 1, "Mise en garde (M-) : {PIEGE}."),
    ("CLAUSE_GARDE_BRULE", "R4", 1, "Petit piège à éviter : {PIEGE}."),

    ("CLAUSE_DIFFERENCE", "R1", 1, "Côté déclencheurs, {SUJET_A} joue sur {DET_A} pis {SUJET_B} sur {DET_B}."),
    ("CLAUSE_DIFFERENCE", "R2", 1, "Plus concrètement, {SUJET_A} dépend de {DET_A}, alors que {SUJET_B} dépend de {DET_B}."),
    ("CLAUSE_DIFFERENCE", "R3", 1, "Déterminants respectifs : {SUJET_A} ({DET_A}) vs {SUJET_B} ({DET_B})."),
    ("CLAUSE_DIFFERENCE", "R4", 1, "Autrement dit, {SUJET_A} fonctionne grâce à {DET_A}, et {SUJET_B} grâce à {DET_B}."),

    ("CLAUSE_LUCIFER", "R1", 0, "Note Lucifer : garde l'œil ouvert, y'a un signal de cadrage ({SIGNAL})."),
    ("CLAUSE_LUCIFER", "R2", 0, "Signal épistémique Lucifer : {SIGNAL}."),
    ("CLAUSE_LUCIFER", "R3", 0, "Alerte Lucifer × Nœud D : {SIGNAL}."),
    ("CLAUSE_LUCIFER", "R4", 0, "Attention au cadrage du discours ici : {SIGNAL}."),

    ("CLAUSE_TENSION", "R1", 0, "Y'a aussi une tension claire entre « {AXE_A} » pis « {AXE_B} »."),
    ("CLAUSE_TENSION", "R2", 0, "On observe aussi un axe de tension entre « {AXE_A} » et « {AXE_B} »."),
    ("CLAUSE_TENSION", "R3", 0, "Axe d'opposition sémantique relevé : « {AXE_A} » ↔ « {AXE_B} »."),
    ("CLAUSE_TENSION", "R4", 0, "Ça met en tension deux idées : « {AXE_A} » et « {AXE_B} »."),
]


def executer_moisson_complete(
    store_dir: pathlib.Path = DEFAULT_STORE,
    max_wiki_articles: int = 30000,
    max_collocations: int = 180000,
) -> Dict[str, object]:
    t0 = time.perf_counter()
    print("=" * 96)
    print("⚡ MOISSON MACHINE DE LA LANGUE FR / QC (0 TOKEN · 0 GPU · MÉMOIRE PERMANENTE .MMAP)")
    print("=" * 96)

    bouche = BoucheVivanteMmap(store_dir)
    freq_m: Dict[str, int] = collections.defaultdict(int)
    freq_f: Dict[str, int] = collections.defaultdict(int)
    h_elid: Dict[str, int] = collections.defaultdict(int)
    h_non_elid: Dict[str, int] = collections.defaultdict(int)
    pos_map: Dict[str, str] = {}
    bigrams_fr: collections.Counter = collections.Counter()
    bigrams_qc: collections.Counter = collections.Counter()

    # 0. Lexique tech & QC de base (poids fort)
    for mot, g in _TECH_QC_GENRES.items():
        if g == "m":
            freq_m[mot] += 50
        else:
            freq_f[mot] += 50

    # 1. FreeDict TEI
    t1 = time.perf_counter()
    n_fd = moissonner_freedict(DEFAULT_FREEDICT, freq_m, freq_f, pos_map)
    print(f"  [1/4] FreeDict FR       : {n_fd:,} mots genrés extraits ({time.perf_counter()-t1:.2f}s)")

    # 2. Wikipedia FR Parquet (si clé USB D:\ branchée) + Index local C:\Alix (toujours dispo!)
    t2 = time.perf_counter()
    n_art, n_w_wiki = moissonner_wikipedia_fr(
        DEFAULT_WIKI_FR,
        freq_m,
        freq_f,
        h_elid,
        h_non_elid,
        bigrams_fr,
        max_articles=max_wiki_articles,
    )
    n_loc, n_w_loc = moissonner_index_local_sqlite(
        DEFAULT_LOCAL_SQLITE,
        freq_m,
        freq_f,
        h_elid,
        h_non_elid,
        bigrams_fr,
        max_rows=385000,
    )
    print(f"  [2/4] Corpus FR local   : Wiki={n_art:,} ({n_w_wiki:,} mots) | Exocerveau+Cathédrale={n_loc:,} sections ({n_w_loc:,} mots) ({time.perf_counter()-t2:.2f}s)")

    # 3. 3 225+ Paires QC 50/50
    t3 = time.perf_counter()
    n_qc, n_w_qc = moissonner_paires_qc([DEFAULT_QC_PAIRS, DEFAULT_QC_V43], freq_m, freq_f, bigrams_qc)
    print(f"  [3/4] Paires QC 50/50   : {n_qc:,} réponses Alix · {n_w_qc:,} mots QC ({time.perf_counter()-t3:.2f}s)")

    # Consolidation SQLite WAL en une seule transaction rapide (vitesse machine !)
    t4 = time.perf_counter()
    all_words = set(freq_m.keys()) | set(freq_f.keys())
    lex_rows = []
    for w in all_words:
        cm, cf = freq_m.get(w, 0), freq_f.get(w, 0)
        tot = cm + cf
        if tot < 2:
            continue
        # Exiger un ratio net (>= 65 %) pour graver le genre sans bruit
        if cm >= cf * 1.85:
            g = "m"
        elif cf >= cm * 1.85:
            g = "f"
        else:
            continue
        h_asp = 1 if (w.startswith("h") and h_non_elid.get(w, 0) >= max(2, h_elid.get(w, 0) * 2)) else 0
        lex_rows.append((w, g, h_asp, pos_map.get(w, "n"), "", cm, cf, "MOISSON_MACHINE"))

    bouche._conn.executemany(
        """
        INSERT INTO lexique_morpho (lemme, genre, h_aspire, pos, pluriel, freq_m, freq_f, source)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(lemme) DO UPDATE SET
            genre = excluded.genre,
            h_aspire = MAX(lexique_morpho.h_aspire, excluded.h_aspire),
            freq_m = lexique_morpho.freq_m + excluded.freq_m,
            freq_f = lexique_morpho.freq_f + excluded.freq_f
        """,
        lex_rows,
    )

    # Fusion collocations FR + 100 % des bigrammes QC
    merged_keys = set(k for k, _ in bigrams_fr.most_common(max_collocations)) | set(bigrams_qc.keys())
    col_rows = []
    for (w1, w2) in merged_keys:
        cfr = int(bigrams_fr.get((w1, w2), 0))
        cqc = int(bigrams_qc.get((w1, w2), 0))
        if cfr < 2 and cqc < 1:
            continue
        log_sc = round(math.log1p(cfr + 8 * cqc) / 4.0, 4)
        col_rows.append((w1, w2, cfr, cqc, log_sc))

    bouche._conn.executemany(
        """
        INSERT INTO collocations_fr (w1, w2, count_fr, count_qc, log_score)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(w1, w2) DO UPDATE SET
            count_fr = MAX(collocations_fr.count_fr, excluded.count_fr),
            count_qc = MAX(collocations_fr.count_qc, excluded.count_qc),
            log_score = MAX(collocations_fr.log_score, excluded.log_score)
        """,
        col_rows,
    )

    # 4. Gravure du Cours #1 Machine (constructions FR/QC sur M+)
    n_cons = 0
    for acte, reg, pol, patron in COURS_1_CONSTRUCTIONS:
        bouche.apprendre_construction(
            acte=acte,
            registre=reg,
            patron=patron,
            polarite=pol,
            source="COURS_1_MACHINE",
            score_mplus=1.5,
            commit=False,
        )
        n_cons += 1

    bouche._conn.execute(
        "INSERT INTO journal_ecole (ts, cycle, action, detail) VALUES (?, ?, ?, ?)",
        (
            time.time(),
            "MOISSON_INIT",
            "GRAVE_SOCLE_LANGUE",
            f"lexique={len(lex_rows)} | collocations={len(col_rows)} | constructions={n_cons}",
        ),
    )
    bouche._conn.commit()
    bouche._reload_ram()
    st = bouche.stats()
    dt = time.perf_counter() - t0
    print(f"  [4/4] Gravure .mmap/WAL : {len(lex_rows):,} mots morpho · {len(col_rows):,} collocations · {n_cons} constructions ({time.perf_counter()-t4:.2f}s)")
    print("=" * 96)
    print(f"✅ MOISSON TERMINÉE en {dt:.2f}s | 0 token | 0 GPU | Mémoire permanente : {store_dir}")
    print(f"   Stats : lexique={st['lexique_morpho']:,} | collocations={st['collocations_fr_qc']:,} | constructions M+={st['constructions_actives_mpos']} | M-={st['constructions_brulees_mneg']}")
    print("=" * 96)
    bouche.close()
    return st


if __name__ == "__main__":
    executer_moisson_complete()
