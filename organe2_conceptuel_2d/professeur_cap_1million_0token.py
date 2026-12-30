#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Professeur Cap 1 Million — Moissonneur Massif Multi-Sources 0-Token (`professeur_cap_1million_0token.py`).

100 % ZÉRO TOKEN · 0 LLM · 0 GPU · 100 % STDLIB PYTHON · GRAVURE EN LOT `O(1)` · PROTECTION `OR` ABSOLUE.

Conçu pour faire passer Alix-Logomate jusqu'à `1 000 000+` fiches 2D réelles et diversifiées :
  - 14 producteurs parallèles indépendants (gzip, cursors O(1), backoff poli, robots.txt strict) :
      • HAL Sciences FR (2 flux parallèles sur 12 disciplines, rows=1000, cursorMark)
      • Europe PMC (2 flux parallèles sur 24 thèmes biomédecine/neuro/santé, pageSize=1000, cursorMark)
      • CrossRef Peer-Reviewed (2 flux parallèles sur 30 disciplines STEM & SHS, rows=500, cursor)
      • arXiv (40 catégories STEM complètes, max_results=500)
      • PubMed NIH (2 flux parallèles sur 28 axes cliniques & santé, esearch 500 + efetch XML 250)
      • DOAJ Open Access (28 requêtes FR & EN multidisciplinaires, pageSize=100)
      • Wikipédia FR (bandes alphabétiques A-Z + catégories majeures) & Wikipédia EN (36 catégories)
      • Wiktionnaire FR (définitions & lexique français structuré A-Z)
      • Savoir pratique & encyclopédies (StackExchange 35 sites, Wikibooks/Wikiversité FR, Grokipedia SSR)
  - 1 thread écrivain unique appelant `SubstratConceptuelMmap.graver_lot_rapide_seuil()` par lots de 500 fiches
    avec dédoublonnage compact 8-octets (BLAKE2b) en RAM (< 150 Mo même au million !).
  - Sommeil Circadien automatique de consolidation (`CycleSommeilLogomate`, 1 backup Fail-Closed si > 1 Go).

Usage :
  python professeur_cap_1million_0token.py --cible-totale 1000000
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import queue
import re
import sys
import threading
import time
import urllib.parse
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import FicheConcept2D, norm_ascii
from cycle_circadien_sommeil_0token import CycleSommeilLogomate
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from mmap_conceptuel_2d import SubstratConceptuelMmap
from professeur_moisson_200k_0token import (
    _DISAMBIG_RE,
    _clean_abstract,
    _http_get_json,
    _http_get_raw,
    _is_good_title,
)
from sources_moisson_ouvertes import (
    _charger_slugs_sitemap_grokipedia,
    _clean_prose,
    _construire_fiche_source,
    _parse_grokipedia_html,
    _slug_to_echelle,
)


def _h8(s: str) -> bytes:
    return hashlib.blake2b(s.encode("utf-8", errors="ignore"), digest_size=8).digest()


def _put_safe(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cart: str,
    fiche: FicheConcept2D,
) -> bool:
    while not stop_ev.is_set():
        try:
            out_q.put((cart, fiche), timeout=0.4)
            return True
        except queue.Full:
            continue
    return False


# ===========================================================================
# 1 & 2. HAL SCIENCES FR (rows=1000, cursorMark, 2 flux parallèles = 12 domaines)
# ===========================================================================

HAL_PART_A: List[Tuple[str, str, str]] = [
    ("0.phys", "PHYSIQUE", "Physique (recherche francophone HAL)"),
    ("0.info", "CODE", "Informatique (recherche francophone HAL)"),
    ("0.math", "CODE", "Mathématiques (recherche francophone HAL)"),
    ("0.sdv", "HUMAIN", "Biologie et sciences du vivant (HAL FR)"),
    ("0.spi", "MATERIEL", "Sciences de l'ingénieur (HAL FR)"),
    ("0.chim", "PHYSIQUE", "Chimie (HAL FR)"),
]

HAL_PART_B: List[Tuple[str, str, str]] = [
    ("0.sdu", "PHYSIQUE", "Planète, géosciences et univers (HAL FR)"),
    ("0.scco", "HUMAIN", "Sciences cognitives (HAL FR)"),
    ("0.shs", "MACRO", "Sciences humaines, histoire et société (HAL FR)"),
    ("0.qfin", "MACRO", "Économie et finance (HAL FR)"),
    ("0.sde", "MACRO", "Environnement et écologie (HAL FR)"),
    ("0.stat", "CODE", "Statistiques et modélisation (HAL FR)"),
]


HAL_THESES_FR: List[Tuple[str, str, str]] = [
    ("0.phys", "PHYSIQUE", "Thèses francophones de physique (HAL)"),
    ("0.info", "CODE", "Thèses francophones d'informatique (HAL)"),
    ("0.math", "CODE", "Thèses francophones de mathématiques (HAL)"),
    ("0.sdv", "HUMAIN", "Thèses francophones de biologie et médecine (HAL)"),
    ("0.spi", "MATERIEL", "Thèses francophones de génie et ingénierie (HAL)"),
    ("0.chim", "PHYSIQUE", "Thèses francophones de chimie (HAL)"),
    ("0.sdu", "PHYSIQUE", "Thèses francophones géosciences et univers (HAL)"),
    ("0.shs", "MACRO", "Thèses francophones sciences humaines et droit (HAL)"),
]

EPMC_FRESH_2025: List[Tuple[str, str, str]] = [
    ("proteomics OR mass spectrometry", "PHYSIQUE", "Protéomique et spectrométrie"),
    ("metabolomics OR lipidomics", "PHYSIQUE", "Métabolomique"),
    ("bioinformatics OR sequence alignment", "CODE", "Bio-informatique"),
    ("neuroimaging OR fMRI OR electroencephalography", "HUMAIN", "Neuro-imagerie cérébrale"),
    ("biomaterials OR hydrogel OR scaffold", "MATERIEL", "Biomatériaux"),
    ("synthetic biology OR metabolic engineering", "HUMAIN", "Biologie de synthèse"),
    ("microscopy OR fluorescence imaging", "PHYSIQUE", "Microscopie et imagerie optique"),
    ("wearable sensor OR telemedicine", "MATERIEL", "Capteurs médicaux et télémédecine"),
    ("antibiotic OR antimicrobial peptide", "HUMAIN", "Antimicrobiens et résistance"),
    ("circadian OR chronotherapy OR jet lag", "HUMAIN", "Chronothérapie et rythmes"),
]

CROSSREF_FRESH_2024: List[Tuple[str, str, str]] = [
    ("additive manufacturing 3d printing alloy", "MATERIEL", "Impression 3D et fabrication additive"),
    ("solid state battery lithium sodium cathode", "MATERIEL", "Batteries et électrochimie moderne"),
    ("photovoltaics perovskite solar cell efficiency", "PHYSIQUE", "Photovoltaïque avancé"),
    ("hydrogen electrolysis fuel cell catalyst", "PHYSIQUE", "Hydrogène et piles à combustible"),
    ("drone UAV autonomous flight path planning", "MATERIEL", "Drones et vol autonome"),
    ("quantum error correction qubit superconducting", "PHYSIQUE", "Calcul quantique et qubits"),
    ("paleontology fossil evolution dinosaur mammal", "PHYSIQUE", "Paléontologie et histoire du vivant"),
    ("behavioral economics nudge decision heuristic", "MACRO", "Économie comportementale"),
    ("complex systems network science emergence", "CODE", "Systèmes complexes et émergence"),
    ("smart city urban heat island resilience", "MACRO", "Villes résilientes et écologie urbaine"),
    ("bridge structural health monitoring seismic", "MATERIEL", "Génie parasismique et ouvrages d'art"),
    ("natural language semantics discourse translation", "HUMAIN", "Sémantique et traduction"),
]

ARXIV_FRESH_20_CATS: List[Tuple[str, str, str]] = [
    ("hep-ph", "PHYSIQUE", "Phénoménologie des particules"),
    ("hep-ex", "PHYSIQUE", "Physique expérimentale des particules"),
    ("astro-ph.GA", "PHYSIQUE", "Astrophysique des galaxies"),
    ("astro-ph.CO", "PHYSIQUE", "Cosmologie et astronomie extragalactique"),
    ("astro-ph.SR", "PHYSIQUE", "Astrophysique stellaire et solaire"),
    ("cond-mat.mes-hall", "PHYSIQUE", "Physique mésoscopique et nanoélectronique"),
    ("cond-mat.mtrl-sci", "MATERIEL", "Science des matériaux condensés"),
    ("cond-mat.str-el", "PHYSIQUE", "Électrons fortement corrélés"),
    ("cond-mat.soft", "PHYSIQUE", "Matière molle et polymères"),
    ("math.AP", "CODE", "Équations aux dérivées partielles"),
    ("math.DG", "CODE", "Géométrie différentielle"),
    ("math.FA", "CODE", "Analyse fonctionnelle"),
    ("cs.CG", "CODE", "Géométrie algorithmique"),
    ("cs.CC", "CODE", "Complexité algorithmique"),
    ("cs.DM", "CODE", "Mathématiques discrètes"),
    ("cs.FL", "CODE", "Langages formels et automates"),
    ("cs.LO", "CODE", "Logique en informatique"),
    ("cs.MA", "CODE", "Systèmes multi-agents"),
    ("cs.NE", "CODE", "Calcul évolutionnaire et réseaux neuronaux"),
    ("cs.IR", "CODE", "Recherche d'information"),
]


def prod_hal(
    domaines: List[Tuple[str, str, str]],
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    sort_dir: str = "desc",
    extra_fq: Optional[str] = None,
) -> None:
    """sort_dir='desc' part des docids les plus récents -> zéro chevauchement avec l'ancien pass 'asc' !"""
    emitted = 0
    marks = {d[0]: "*" for d in domaines}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(domaines):
        for dom_code, echelle, dom_fr in domaines:
            if stop_ev.is_set() or emitted >= cap:
                return
            if dom_code in exhausted:
                continue
            mark = marks[dom_code]
            params = [
                ("q", "*"),
                ("wt", "json"),
                ("fl", "docid,title_s,abstract_s,domain_s,uri_s,keyword_s,producedDateY_i"),
                ("fq", "language_s:fr"),
                ("fq", "abstract_s:*"),
                ("fq", f"domain_s:{dom_code}"),
                ("sort", f"docid {sort_dir}"),
                ("cursorMark", mark),
                ("rows", "1000"),
            ]
            if extra_fq:
                params.append(("fq", extra_fq))
            data = _http_get_json("https://api.archives-ouvertes.fr/search/?" + urllib.parse.urlencode(params), timeout=30.0)
            docs = ((data or {}).get("response") or {}).get("docs") or []
            if not docs:
                exhausted.add(dom_code)
                continue
            nxt = (data or {}).get("nextCursorMark")
            if not nxt or nxt == mark or len(docs) < 200:
                exhausted.add(dom_code)
            else:
                marks[dom_code] = str(nxt)

            for d in docs:
                if stop_ev.is_set() or emitted >= cap:
                    return
                docid = str(d.get("docid") or "").strip()
                title = (d.get("title_s") or [""])[0] if isinstance(d.get("title_s"), list) else str(d.get("title_s") or "")
                abst = (d.get("abstract_s") or [""])[0] if isinstance(d.get("abstract_s"), list) else str(d.get("abstract_s") or "")
                if not docid or not _is_good_title(title):
                    continue
                abst_c = _clean_abstract(abst)
                if len(abst_c) < 85:
                    continue
                kws = [str(k) for k in (d.get("keyword_s") or [])[:5] if k]
                yr = d.get("producedDateY_i") or ""
                uri = str(d.get("uri_s") or f"https://hal.science/hal-{docid}")
                fiche = _construire_fiche_source(
                    prefix_id="HAL",
                    unique_key=docid,
                    echelle=echelle,
                    concept=title,
                    domaine_fr=dom_fr,
                    resume=abst_c,
                    indicateur=f"HAL Sciences FR ({yr}) · {uri}",
                    provenance=f"HAL_FR:{docid}",
                    extras_lexique=[*kws, dom_fr, "HAL"],
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Recherche francophone HAL ({dom_code})")],
                )
                if fiche is not None and _put_safe(out_q, stop_ev, "web_hal_fr_live", fiche):
                    emitted += 1
            time.sleep(0.25)


# ===========================================================================
# 3 & 4. EUROPE PMC (pageSize=1000, cursorMark, 2 flux parallèles = 24 thèmes)
# ===========================================================================

EPMC_PART_A: List[Tuple[str, str, str]] = [
    ("neuroscience OR synaptic plasticity", "HUMAIN", "Neurosciences et plasticité cérébrale"),
    ("circadian rhythm OR sleep physiology", "HUMAIN", "Sommeil et rythmes circadiens"),
    ("immunology OR T cell OR antibody", "HUMAIN", "Immunologie"),
    ("longevity OR aging OR senescence", "HUMAIN", "Longévité et vieillissement"),
    ("microbiome OR gut microbiota", "HUMAIN", "Microbiote et physiologie"),
    ("CRISPR OR genomics OR epigenetics", "HUMAIN", "Génétique et épigénétique"),
    ("cardiology OR hypertension OR stroke", "HUMAIN", "Cardiologie et santé vasculaire"),
    ("mitochondria OR ATP OR oxidative phosphorylation", "PHYSIQUE", "Bioénergétique et métabolisme"),
    ("pharmacology OR drug delivery OR receptor", "PHYSIQUE", "Pharmacologie"),
    ("cognitive science OR attention OR decision making", "HUMAIN", "Cognition et neuropsychologie"),
    ("cancer biology OR immunotherapy", "HUMAIN", "Oncologie et immunothérapie"),
    ("endocrinology OR insulin OR cortisol", "HUMAIN", "Endocrinologie et hormones"),
]

EPMC_PART_B: List[Tuple[str, str, str]] = [
    ("human nutrition OR dietary fiber OR vitamin", "HUMAIN", "Nutrition et métabolisme"),
    ("biomechanics OR gait OR orthopedic", "MATERIEL", "Biomécanique et motricité"),
    ("evolutionary biology OR natural selection", "HUMAIN", "Biologie évolutive"),
    ("virology OR coronavirus OR influenza", "HUMAIN", "Virologie"),
    ("stem cell OR organoid OR regeneration", "HUMAIN", "Médecine régénérative"),
    ("epidemiology OR global health OR prevention", "MACRO", "Épidémiologie et santé publique"),
    ("botany OR plant physiology OR photosynthesis", "PHYSIQUE", "Botanique et physiologie végétale"),
    ("marine biology OR coral reef OR ecosystem", "HUMAIN", "Biologie marine et écosystèmes"),
    ("biochemistry OR enzyme kinetics OR protein folding", "PHYSIQUE", "Biochimie structurale"),
    ("biomedical engineering OR biosensor OR prosthesis", "MATERIEL", "Génie biomédical"),
    ("psychiatry OR depression OR resilience", "HUMAIN", "Psychiatrie et santé mentale"),
    ("toxicology OR microplastics OR pollutant", "PHYSIQUE", "Toxicologie environnementale"),
]


def prod_europepmc(
    themes: List[Tuple[str, str, str]],
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
) -> None:
    emitted = 0
    marks = {t[0]: "*" for t in themes}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(themes):
        for q_term, echelle, dom_fr in themes:
            if stop_ev.is_set() or emitted >= cap:
                return
            if q_term in exhausted:
                continue
            url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode({
                "query": f"OPEN_ACCESS:y AND HAS_ABSTRACT:y AND ({q_term})",
                "format": "json",
                "resultType": "core",
                "pageSize": 1000,
                "cursorMark": marks[q_term],
            })
            data = _http_get_json(url, timeout=35.0)
            results = ((data or {}).get("resultList") or {}).get("result") or []
            if not results:
                exhausted.add(q_term)
                continue
            nxt = (data or {}).get("nextCursorMark")
            if not nxt or nxt == marks[q_term]:
                exhausted.add(q_term)
            else:
                marks[q_term] = str(nxt)

            for r in results:
                if stop_ev.is_set() or emitted >= cap:
                    return
                pid = str(r.get("pmid") or r.get("pmcid") or r.get("id") or "").strip()
                title = str(r.get("title") or "").strip()
                abst = _clean_abstract(str(r.get("abstractText") or ""))
                if not pid or not _is_good_title(title) or len(abst) < 85:
                    continue
                journal = str(((r.get("journalInfo") or {}).get("journal") or {}).get("title") or "Europe PMC")
                year = str(r.get("pubYear") or "")
                fiche = _construire_fiche_source(
                    prefix_id="EPMC",
                    unique_key=pid,
                    echelle=echelle,
                    concept=title,
                    domaine_fr=dom_fr,
                    resume=abst,
                    indicateur=f"Europe PMC {pid} ({year}) · {journal}",
                    provenance=f"EUROPEPMC:{pid}",
                    extras_lexique=[dom_fr, journal, "biomédecine"],
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Étude libre accès ({journal}, {year})")],
                )
                if fiche is not None and _put_safe(out_q, stop_ev, "web_europepmc_live", fiche):
                    emitted += 1
            time.sleep(0.35)


# ===========================================================================
# 5 & 6. CROSSREF PEER-REVIEWED (rows=500, cursor=*, 2 flux = 30 disciplines)
# ===========================================================================

CROSSREF_PART_A: List[Tuple[str, str, str]] = [
    ("architecture structural engineering concrete steel", "MATERIEL", "Architecture et génie civil"),
    ("renewable energy solar wind battery storage", "MATERIEL", "Énergie renouvelable et stockage"),
    ("climate science meteorology atmospheric physics", "PHYSIQUE", "Climatologie et atmosphère"),
    ("materials science metallurgy alloy semiconductor", "MATERIEL", "Science des matériaux et métallurgie"),
    ("acoustics audio signal processing vibration", "PHYSIQUE", "Acoustique et traitement du signal"),
    ("geology seismology tectonics mineralogy", "PHYSIQUE", "Géologie et géophysique"),
    ("aerospace propulsion aerodynamics satellite", "MATERIEL", "Aérospatiale et aérodynamique"),
    ("robotics autonomous navigation control theory", "MATERIEL", "Robotique et automatique"),
    ("cybersecurity cryptography network protocol", "CODE", "Cybersécurité et cryptographie"),
    ("organic chemistry catalysis electrochemistry", "PHYSIQUE", "Chimie et catalyse"),
    ("fluid mechanics thermodynamics heat transfer", "PHYSIQUE", "Thermodynamique et mécanique des fluides"),
    ("telecommunications wireless antenna optics", "MATERIEL", "Télécommunications et optique"),
    ("computer graphics simulation rendering", "CODE", "Infographie et simulation 3D"),
    ("quantum physics photonics superconductivity", "PHYSIQUE", "Physique quantique et photonique"),
    ("nuclear engineering fusion reactor radiation", "PHYSIQUE", "Génie nucléaire et fusion"),
]

CROSSREF_PART_B: List[Tuple[str, str, str]] = [
    ("constitutional law international governance treaty", "MACRO", "Droit et gouvernance"),
    ("archaeology ancient history historiography", "MACRO", "Histoire et archéologie"),
    ("educational psychology pedagogy cognitive learning", "HUMAIN", "Psychologie et pédagogie"),
    ("macroeconomics monetary policy central banking", "MACRO", "Macroéconomie et finance"),
    ("urban planning sustainable mobility transport", "MACRO", "Urbanisme et mobilité"),
    ("sustainable agriculture agroecology forestry soil", "HUMAIN", "Agriculture et foresterie"),
    ("philosophy ethics epistemology ontology", "HUMAIN", "Philosophie et épistémologie"),
    ("linguistics semantics phonetics sociolinguistics", "HUMAIN", "Linguistique"),
    ("biodiversity conservation wildlife ecology", "HUMAIN", "Écologie et biodiversité"),
    ("sociology demography inequality public policy", "MACRO", "Sociologie et politiques publiques"),
    ("supply chain logistics operations strategy", "MACRO", "Stratégie et logistique"),
    ("ergonomics human factors industrial design", "MATERIEL", "Ergonomie et design"),
    ("musicology cinema literature aesthetics", "HUMAIN", "Arts, musique et narration"),
    ("food science gastronomy fermentation nutrition", "HUMAIN", "Sciences alimentaires et cuisine"),
    ("geopolitics diplomacy international trade", "MACRO", "Géopolitique et commerce mondial"),
]


def prod_crossref(
    fields: List[Tuple[str, str, str]],
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
) -> None:
    emitted = 0
    cursors = {q[0]: "*" for q in fields}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(fields):
        for q_str, echelle, dom_fr in fields:
            if stop_ev.is_set() or emitted >= cap:
                return
            if q_str in exhausted:
                continue
            url = "https://api.crossref.org/works?" + urllib.parse.urlencode({
                "filter": "has-abstract:true,type:journal-article",
                "query": q_str,
                "rows": 500,
                "cursor": cursors[q_str],
                "select": "DOI,title,abstract,container-title,subject",
                "mailto": "christianduguay37@gmail.com",
            })
            data = _http_get_json(url, timeout=35.0)
            msg = (data or {}).get("message") or {}
            items = msg.get("items") or []
            if not items:
                exhausted.add(q_str)
                continue
            nxt = msg.get("next-cursor")
            if not nxt or nxt == cursors[q_str]:
                exhausted.add(q_str)
            else:
                cursors[q_str] = str(nxt)

            for it in items:
                if stop_ev.is_set() or emitted >= cap:
                    return
                doi = str(it.get("DOI") or "").strip()
                title = (it.get("title") or [""])[0] if isinstance(it.get("title"), list) else str(it.get("title") or "")
                abst = _clean_abstract(str(it.get("abstract") or ""))
                if not doi or not _is_good_title(title) or len(abst) < 90:
                    continue
                journ = (it.get("container-title") or ["CrossRef"])[0] if isinstance(it.get("container-title"), list) else "CrossRef"
                subjs = [str(s) for s in (it.get("subject") or [])[:4] if s]
                fiche = _construire_fiche_source(
                    prefix_id="CRF",
                    unique_key=doi,
                    echelle=echelle,
                    concept=title,
                    domaine_fr=dom_fr,
                    resume=abst,
                    indicateur=f"CrossRef DOI {doi} · {journ}",
                    provenance=f"CROSSREF:{doi}",
                    extras_lexique=[*subjs, dom_fr, journ],
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Article revu par les pairs ({journ})")],
                )
                if fiche is not None and _put_safe(out_q, stop_ev, "web_crossref_live", fiche):
                    emitted += 1
            time.sleep(0.35)


# ===========================================================================
# 7. ARXIV (40 catégories STEM complètes, max_results=500, sortBy=relevance/lastUpdated)
# ===========================================================================

ARXIV_40_CATS: List[Tuple[str, str, str]] = [
    ("cs.DB", "CODE", "Bases de données et stockage"),
    ("cs.OS", "CODE", "Systèmes d'exploitation"),
    ("cs.PL", "CODE", "Langages de programmation et compilateurs"),
    ("cs.AR", "MATERIEL", "Architecture matérielle informatique"),
    ("cs.NI", "CODE", "Réseaux et protocoles"),
    ("cs.GR", "CODE", "Infographie et géométrie 3D"),
    ("cs.HC", "HUMAIN", "Interaction humain-machine"),
    ("cs.GT", "MACRO", "Théorie des jeux algorithmique"),
    ("cs.IT", "CODE", "Théorie de l'information"),
    ("cs.DS", "CODE", "Structures de données et algorithmes"),
    ("eess.SP", "MATERIEL", "Traitement du signal"),
    ("eess.SY", "MATERIEL", "Systèmes de contrôle et asservissement"),
    ("eess.AS", "PHYSIQUE", "Audio et traitement de la parole"),
    ("eess.IV", "CODE", "Traitement d'image et vidéo"),
    ("physics.chem-ph", "PHYSIQUE", "Physique chimique"),
    ("physics.geo-ph", "PHYSIQUE", "Géophysique"),
    ("physics.plasm-ph", "PHYSIQUE", "Physique des plasmas"),
    ("physics.ins-det", "MATERIEL", "Instrumentation et capteurs"),
    ("physics.app-ph", "MATERIEL", "Physique appliquée"),
    ("physics.soc-ph", "MACRO", "Physique des systèmes sociaux et complexes"),
    ("physics.med-ph", "HUMAIN", "Physique médicale"),
    ("physics.ed-ph", "HUMAIN", "Didactique de la physique"),
    ("nucl-th", "PHYSIQUE", "Physique nucléaire théorique"),
    ("nlin.CD", "PHYSIQUE", "Dynamique chaotique et non linéaire"),
    ("math.PR", "CODE", "Probabilités"),
    ("math.CO", "CODE", "Combinatoire et théorie des graphes"),
    ("math.NA", "CODE", "Analyse numérique"),
    ("math.ST", "CODE", "Théorie statistique"),
    ("math.GT", "CODE", "Topologie géométrique"),
    ("math.AG", "CODE", "Géométrie algébrique"),
    ("q-bio.BM", "PHYSIQUE", "Biomolécules"),
    ("q-bio.PE", "HUMAIN", "Populations et évolution"),
    ("q-bio.QM", "HUMAIN", "Méthodes quantitatives en biologie"),
    ("q-fin.RM", "MACRO", "Gestion des risques financiers"),
    ("q-fin.EC", "MACRO", "Économie quantitative"),
    ("econ.GN", "MACRO", "Économie générale"),
    ("econ.EM", "MACRO", "Économétrie"),
    ("stat.ME", "CODE", "Méthodologie statistique"),
    ("stat.AP", "MACRO", "Statistiques appliquées"),
    ("astro-ph.EP", "PHYSIQUE", "Planétologie et exoplanètes"),
]


def prod_arxiv(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    start_offset: int = 0,
    cats_list: Optional[List[Tuple[str, str, str]]] = None,
) -> None:
    cats_use = cats_list or ARXIV_40_CATS
    emitted = 0
    offsets = {c[0]: start_offset for c in cats_use}
    exhausted = set()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(cats_use):
        for cat, echelle, dom_fr in cats_use:
            if stop_ev.is_set() or emitted >= cap:
                return
            if cat in exhausted:
                continue
            off = offsets[cat]
            url = "https://export.arxiv.org/api/query?" + urllib.parse.urlencode({
                "search_query": f"cat:{cat}",
                "start": off,
                "max_results": 500,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            })
            xml_txt = _http_get_raw(url, timeout=30.0, accept="application/atom+xml")
            if not xml_txt:
                time.sleep(2.5)
                continue
            try:
                root = ET.fromstring(xml_txt)
            except Exception:
                time.sleep(1.5)
                continue
            entries = root.findall("a:entry", ns)
            if not entries:
                exhausted.add(cat)
                continue
            offsets[cat] = off + len(entries)
            if len(entries) < 100 or offsets[cat] >= start_offset + 6000:
                exhausted.add(cat)

            for e in entries:
                if stop_ev.is_set() or emitted >= cap:
                    return
                raw_id = (e.findtext("a:id", "", ns) or "").strip()
                short_id = raw_id.rsplit("/", 1)[-1]
                title = (e.findtext("a:title", "", ns) or "").strip()
                summary = _clean_abstract(e.findtext("a:summary", "", ns) or "")
                if not short_id or not _is_good_title(title) or len(summary) < 85:
                    continue
                pub = (e.findtext("a:published", "", ns) or "")[:10]
                cats = [c.attrib.get("term", "") for c in e.findall("a:category", ns) if c.attrib.get("term")][:4]
                fiche = _construire_fiche_source(
                    prefix_id="ARX",
                    unique_key=short_id,
                    echelle=echelle,
                    concept=title,
                    domaine_fr=dom_fr,
                    resume=summary,
                    indicateur=f"arXiv {short_id} ({pub}) · {', '.join(cats)}",
                    provenance=f"ARXIV:{short_id}",
                    extras_lexique=[cat, *cats, dom_fr, "arXiv"],
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Prépublication arXiv ({cat})")],
                )
                if fiche is not None and _put_safe(out_q, stop_ev, "web_arxiv_live", fiche):
                    emitted += 1
            time.sleep(1.6)


# ===========================================================================
# 8 & 9. PUBMED NIH (2 flux parallèles = 28 axes médicaux & santé, efetch 250)
# ===========================================================================

PUBMED_PART_A: List[Tuple[str, str, str]] = [
    ("neurology brain stroke epilepsy", "HUMAIN", "Neurologie clinique"),
    ("cardiology arrhythmia heart valve", "HUMAIN", "Cardiologie clinique"),
    ("orthopedics fracture joint tendon", "MATERIEL", "Orthopédie et biomécanique"),
    ("immunotherapy allergy vaccine", "HUMAIN", "Immunologie clinique"),
    ("infectious disease antibiotic resistance", "HUMAIN", "Maladies infectieuses"),
    ("hematology blood coagulation anemia", "HUMAIN", "Hématologie"),
    ("nephrology kidney electrolyte balance", "HUMAIN", "Néphrologie et homéostasie"),
    ("rheumatology inflammation arthritis", "HUMAIN", "Rhumatologie"),
    ("anesthesiology pain management nociception", "HUMAIN", "Anesthésie et douleur"),
    ("radiology MRI ultrasound imaging", "MATERIEL", "Imagerie médicale"),
    ("surgery minimally invasive robotics", "MATERIEL", "Chirurgie et robotique médicale"),
    ("geriatrics aging frailty cognition", "HUMAIN", "Gériatrie et vieillissement"),
    ("obstetrics pregnancy fetal physiology", "HUMAIN", "Obstétrique et périnatalité"),
    ("audiology hearing cochlea tinnitus", "HUMAIN", "Audiologie et audition"),
]

PUBMED_PART_B: List[Tuple[str, str, str]] = [
    ("behavioral neuroscience dopamine serotonin", "HUMAIN", "Neurobiologie du comportement"),
    ("mindfulness psychotherapy cognitive behavioral", "HUMAIN", "Psychothérapie et santé mentale"),
    ("nutrition micronutrient gut barrier", "HUMAIN", "Nutrition clinique"),
    ("circadian biology light exposure chronobiology", "HUMAIN", "Chronobiologie"),
    ("exercise physiology VO2max muscle hypertrophy", "HUMAIN", "Physiologie de l'exercice"),
    ("genetics rare disease gene sequencing", "HUMAIN", "Génétique médicale"),
    ("public health sanitation water safety", "MACRO", "Santé publique et hygiène"),
    ("occupational health ergonomics burnout", "HUMAIN", "Santé au travail et ergonomie"),
    ("wilderness medicine hypothermia altitude", "HUMAIN", "Médecine de plein air et survie"),
    ("burn care wound healing dermatology", "HUMAIN", "Soins des brûlures et plaies"),
    ("pharmacology pharmacokinetics drug interaction", "PHYSIQUE", "Pharmacocinétique"),
    ("microbiology biofilm probiotic", "HUMAIN", "Microbiologie appliquée"),
    ("veterinary medicine zoonosis one health", "HUMAIN", "Médecine vétérinaire et One Health"),
    ("biostatistics clinical trial meta-analysis", "CODE", "Biostatistiques et essais cliniques"),
]


def prod_pubmed(
    themes: List[Tuple[str, str, str]],
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    start_retstart: int = 0,
) -> None:
    emitted = 0
    retstarts = {t[0]: start_retstart for t in themes}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(themes):
        for term, echelle, dom_fr in themes:
            if stop_ev.is_set() or emitted >= cap:
                return
            if term in exhausted:
                continue
            rstart = retstarts[term]
            s_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + urllib.parse.urlencode({
                "db": "pubmed",
                "term": f"({term}) AND hasabstract[text]",
                "retstart": rstart,
                "retmax": 500,
                "retmode": "json",
                "email": "christianduguay37@gmail.com",
            })
            s_data = _http_get_json(s_url, timeout=22.0)
            idlist = ((s_data or {}).get("esearchresult") or {}).get("idlist") or []
            if not idlist:
                exhausted.add(term)
                continue
            retstarts[term] = rstart + len(idlist)
            if len(idlist) < 200 or retstarts[term] >= start_retstart + 5000:
                exhausted.add(term)

            for i in range(0, len(idlist), 250):
                if stop_ev.is_set() or emitted >= cap:
                    return
                chunk = idlist[i : i + 250]
                f_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?" + urllib.parse.urlencode({
                    "db": "pubmed",
                    "id": ",".join(chunk),
                    "retmode": "xml",
                    "email": "christianduguay37@gmail.com",
                })
                xml_txt = _http_get_raw(f_url, timeout=30.0, accept="application/xml")
                if not xml_txt:
                    time.sleep(1.0)
                    continue
                try:
                    root = ET.fromstring(xml_txt)
                except Exception:
                    continue
                for art in root.findall(".//PubmedArticle"):
                    if stop_ev.is_set() or emitted >= cap:
                        return
                    pmid = (art.findtext(".//MedlineCitation/PMID") or "").strip()
                    t_el = art.find(".//ArticleTitle")
                    title = "".join(t_el.itertext()).strip(" []") if t_el is not None else ""
                    abst = _clean_abstract(" ".join("".join(x.itertext()) for x in art.findall(".//AbstractText")))
                    if not pmid or not _is_good_title(title) or len(abst) < 90:
                        continue
                    journ = (art.findtext(".//Journal/Title") or "PubMed NIH").strip()
                    yr = (art.findtext(".//JournalIssue/PubDate/Year") or "").strip()
                    fiche = _construire_fiche_source(
                        prefix_id="PMD",
                        unique_key=pmid,
                        echelle=echelle,
                        concept=title,
                        domaine_fr=dom_fr,
                        resume=abst,
                        indicateur=f"PubMed PMID {pmid} ({yr}) · {journ}",
                        provenance=f"PUBMED:{pmid}",
                        extras_lexique=[dom_fr, journ, "médecine", "PubMed"],
                        liens_cibles=[("IMPLIQUE", dom_fr, f"Publication médicale PubMed ({journ})")],
                    )
                    if fiche is not None and _put_safe(out_q, stop_ev, "web_pubmed_live", fiche):
                        emitted += 1
                time.sleep(0.55)


# ===========================================================================
# 10. DOAJ OPEN ACCESS (24 requêtes FR + EN diversifiées)
# ===========================================================================

DOAJ_24_QUERIES: List[Tuple[str, str, str]] = [
    ("quebec OR canada OR francophonie", "MACRO", "Études québécoises et francophones (DOAJ)"),
    ("mathematiques OR geometrie OR probabilite", "CODE", "Mathématiques (DOAJ FR)"),
    ("medecine OR sante OR neurosciences", "HUMAIN", "Médecine et santé (DOAJ FR)"),
    ("chimie OR materiaux OR environnement", "PHYSIQUE", "Chimie et environnement (DOAJ FR)"),
    ("urbanisme OR transport OR territoire", "MACRO", "Urbanisme et territoire (DOAJ FR)"),
    ("sociologie OR anthropologie OR politique", "MACRO", "Sociologie et anthropologie (DOAJ FR)"),
    ("litterature OR cinema OR musique", "HUMAIN", "Arts et littérature (DOAJ FR)"),
    ("gestion OR entreprise OR innovation", "MACRO", "Gestion et innovation (DOAJ FR)"),
    ("astronomy astrophysics space", "PHYSIQUE", "Astronomie et espace (DOAJ)"),
    ("geology hydrology meteorology", "PHYSIQUE", "Géosciences (DOAJ)"),
    ("agriculture forestry soil biodiversity", "HUMAIN", "Agriculture et biodiversité (DOAJ)"),
    ("electrical engineering electronics sensors", "MATERIEL", "Génie électrique et capteurs (DOAJ)"),
    ("mechanical engineering aerospace acoustics", "MATERIEL", "Génie mécanique et aérospatial (DOAJ)"),
    ("artificial intelligence machine learning data", "CODE", "IA et science des données (DOAJ)"),
    ("psychology cognition emotion behavior", "HUMAIN", "Psychologie et comportement (DOAJ)"),
    ("history archaeology heritage", "MACRO", "Histoire et patrimoine (DOAJ)"),
    ("philosophy ethics logic epistemology", "HUMAIN", "Philosophie et éthique (DOAJ)"),
    ("climate energy sustainability ecology", "MACRO", "Climat et transition énergétique (DOAJ)"),
    ("linguistics translation communication", "HUMAIN", "Linguistique et communication (DOAJ)"),
    ("sports science physiology rehabilitation", "HUMAIN", "Sciences du sport (DOAJ)"),
    ("food science gastronomy nutrition", "HUMAIN", "Sciences alimentaires (DOAJ)"),
    ("cybersecurity cryptography blockchain", "CODE", "Cybersécurité (DOAJ)"),
    ("marine biology oceanography fisheries", "HUMAIN", "Océanographie (DOAJ)"),
    ("urban design architecture heritage", "MATERIEL", "Architecture et design (DOAJ)"),
]


def prod_doaj(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
) -> None:
    emitted = 0
    pages = {q[0]: 1 for q in DOAJ_24_QUERIES}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(DOAJ_24_QUERIES):
        for q_str, echelle, dom_fr in DOAJ_24_QUERIES:
            if stop_ev.is_set() or emitted >= cap:
                return
            if q_str in exhausted:
                continue
            pg = pages[q_str]
            url = f"https://doaj.org/api/search/articles/{urllib.parse.quote(q_str)}?pageSize=100&page={pg}"
            data = _http_get_json(url, timeout=22.0)
            results = (data or {}).get("results") or []
            if not results:
                exhausted.add(q_str)
                continue
            pages[q_str] = pg + 1
            if len(results) < 40 or pg >= 25:
                exhausted.add(q_str)

            for item in results:
                if stop_ev.is_set() or emitted >= cap:
                    return
                did = str(item.get("id") or "").strip()
                bib = item.get("bibjson") or {}
                title = str(bib.get("title") or "").strip()
                abst = _clean_abstract(str(bib.get("abstract") or ""))
                if not did or not _is_good_title(title) or len(abst) < 90:
                    continue
                journ = str((bib.get("journal") or {}).get("title") or "DOAJ")
                yr = str(bib.get("year") or "")
                kws = [str(k) for k in (bib.get("keywords") or [])[:5] if k]
                fiche = _construire_fiche_source(
                    prefix_id="DOAJ",
                    unique_key=did,
                    echelle=echelle,
                    concept=title,
                    domaine_fr=dom_fr,
                    resume=abst,
                    indicateur=f"DOAJ Open Access ({yr}) · {journ}",
                    provenance=f"DOAJ:{did}",
                    extras_lexique=[*kws, dom_fr, journ],
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Revue libre accès DOAJ ({journ})")],
                )
                if fiche is not None and _put_safe(out_q, stop_ev, "web_doaj_live", fiche):
                    emitted += 1
            time.sleep(0.35)


# ===========================================================================
# 11 & 12. WIKIPÉDIA FR & EN (exploration alphabétique A-Z propre & dense)
# ===========================================================================

def prod_wiki_allpages(
    host: str,
    starts: List[str],
    cartouche: str,
    prov_prefix: str,
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
) -> None:
    """Parcourt Wikipédia par bandes alphabétiques équilibrées (A..Z) avec exlimit=20 en 1 seule requête !"""
    emitted = 0
    cont_map = {s: s for s in starts}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(starts):
        for s_key in starts:
            if stop_ev.is_set() or emitted >= cap:
                return
            if s_key in exhausted:
                continue
            url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({
                "action": "query",
                "generator": "allpages",
                "gapnamespace": 0,
                "gapfilterredir": "nonredirects",
                "gaplimit": 20,
                "gapfrom": cont_map[s_key],
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "exsentences": 3,
                "exlimit": 20,
                "format": "json",
                "formatversion": "2",
            })
            data = _http_get_json(url, timeout=18.0)
            pages = ((data or {}).get("query") or {}).get("pages") or []
            nxt = str(((data or {}).get("continue") or {}).get("gapcontinue") or "")
            if not pages or not nxt or nxt == cont_map[s_key]:
                exhausted.add(s_key)
                continue
            cont_map[s_key] = nxt

            for pg in pages:
                if stop_ev.is_set() or emitted >= cap:
                    return
                title = str(pg.get("title") or "").strip()
                ext = _clean_prose(str(pg.get("extract") or ""), max_len=560)
                if not _is_good_title(title) or len(ext) < 120 or _DISAMBIG_RE.search(ext[:220]):
                    continue
                ech, dom_lbl = _slug_to_echelle(title, default="MACRO")
                if host.startswith("fr."):
                    fiche, _, _ = distiller_en_alix_2d_0llm(ext, sujet=title, echelle_hint=ech, provenance=f"{prov_prefix}:{s_key}")
                else:
                    fiche = _construire_fiche_source(
                        prefix_id="WEN",
                        unique_key=title,
                        echelle=ech,
                        concept=title,
                        domaine_fr=dom_lbl,
                        resume=ext,
                        indicateur=f"Wikipedia EN ({s_key})",
                        provenance=f"{prov_prefix}:{s_key}",
                        extras_lexique=[title, dom_lbl, "Wikipedia"],
                        liens_cibles=[("IMPLIQUE", dom_lbl, f"Article encyclopédique ({title[:60]})")],
                    )
                if fiche is not None and _put_safe(out_q, stop_ev, cartouche, fiche):
                    emitted += 1
            time.sleep(0.08)


# ===========================================================================
# 13. WIKTIONNAIRE FR (lexique & définitions françaises structurées A-Z)
# ===========================================================================

def prod_wiktionary_fr(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
) -> None:
    emitted = 0
    starts = ["ab", "ca", "de", "en", "fa", "ga", "hy", "in", "la", "ma", "ne", "op", "pa", "qu", "ra", "sa", "te", "va"]
    cont_map = {s: s for s in starts}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(starts):
        for s_key in starts:
            if stop_ev.is_set() or emitted >= cap:
                return
            if s_key in exhausted:
                continue
            url = "https://fr.wiktionary.org/w/api.php?" + urllib.parse.urlencode({
                "action": "query",
                "generator": "allpages",
                "gapnamespace": 0,
                "gapfilterredir": "nonredirects",
                "gaplimit": 20,
                "gapfrom": cont_map[s_key],
                "prop": "extracts",
                "explaintext": 1,
                "exchars": 380,
                "exlimit": 20,
                "format": "json",
                "formatversion": "2",
            })
            data = _http_get_json(url, timeout=16.0)
            pages = ((data or {}).get("query") or {}).get("pages") or []
            nxt = str(((data or {}).get("continue") or {}).get("gapcontinue") or "")
            if not pages or not nxt or nxt == cont_map[s_key]:
                exhausted.add(s_key)
                continue
            cont_map[s_key] = nxt

            for pg in pages:
                if stop_ev.is_set() or emitted >= cap:
                    return
                title = str(pg.get("title") or "").strip()
                raw_ext = str(pg.get("extract") or "")
                # Garder uniquement les entrées françaises réelles (contenant '== Français ==' ou définitions riches)
                if "== Français ==" not in raw_ext or len(title) < 4 or " " in title:
                    continue
                fr_part = raw_ext.split("== Français ==", 1)[1].split("==", 4)[-1]
                def_clean = _clean_prose(fr_part, max_len=420)
                if len(def_clean) < 75:
                    continue
                fiche = _construire_fiche_source(
                    prefix_id="WKT",
                    unique_key=title,
                    echelle="HUMAIN",
                    concept=f"{title} (lexique français)",
                    domaine_fr="Langue française et sémantique",
                    resume=def_clean,
                    indicateur=f"Wiktionnaire FR ({title})",
                    provenance=f"WIKTIONARY_FR:{title}",
                    extras_lexique=[title, "français", "définition", "lexique"],
                    liens_cibles=[("IMPLIQUE", "Langue française", f"Définition lexicale Wiktionnaire de « {title} »")],
                )
                if fiche is not None and _put_safe(out_q, stop_ev, "web_wiktionary_fr_live", fiche):
                    emitted += 1
            time.sleep(0.1)


# ===========================================================================
# 14. SAVOIR PRATIQUE & ENCYCLOPÉDIES (StackExchange 30+ sites + Grokipedia SSR)
# ===========================================================================

SE_EXTRA_SITES: List[Tuple[str, str, str]] = [
    ("aviation", "MATERIEL", "Aviation et aéronautique"),
    ("space", "PHYSIQUE", "Exploration spatiale"),
    ("engineering", "MATERIEL", "Ingénierie générale"),
    ("bicycles", "MATERIEL", "Mécanique vélo et cyclisme"),
    ("photo", "HUMAIN", "Photographie et optique"),
    ("sound", "PHYSIQUE", "Ingénierie sonore et acoustique"),
    ("video", "CODE", "Production vidéo et montage"),
    ("graphicdesign", "HUMAIN", "Design graphique"),
    ("ux", "HUMAIN", "Expérience utilisateur et ergonomie"),
    ("gamedev", "CODE", "Développement de jeux et 3D"),
    ("cg", "CODE", "Infographie et shaders"),
    ("dsp", "CODE", "Traitement numérique du signal"),
    ("quant", "MACRO", "Finance quantitative"),
    ("stats", "CODE", "Statistiques et science des données"),
    ("datascience", "CODE", "Science des données"),
    ("ai", "CODE", "Intelligence artificielle"),
    ("scicomp", "CODE", "Calcul scientifique"),
    ("earthscience", "PHYSIQUE", "Sciences de la Terre"),
    ("sustainability", "MACRO", "Développement durable"),
    ("coffee", "HUMAIN", "Café et extraction"),
    ("homebrew", "HUMAIN", "Fermentation et brassage"),
    ("pets", "HUMAIN", "Soins des animaux"),
    ("parenting", "HUMAIN", "Parentalité et éducation"),
    ("academia", "MACRO", "Méthodologie académique"),
    ("writing", "HUMAIN", "Écriture et narration"),
    ("worldbuilding", "HUMAIN", "Création d'univers et science-fiction"),
    ("boardgames", "HUMAIN", "Stratégie et jeux de société"),
    ("chess", "HUMAIN", "Échecs et tactique"),
    ("french", "HUMAIN", "Langue française et grammaire"),
    ("linguistics", "HUMAIN", "Linguistique"),
]


def prod_practical_and_grokipedia(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
) -> None:
    emitted = 0
    # A. StackExchange 30 sites pratiques additionnels
    for site, echelle, dom_fr in SE_EXTRA_SITES:
        if stop_ev.is_set() or emitted >= cap:
            return
        url = "https://api.stackexchange.com/2.3/questions?" + urllib.parse.urlencode({
            "order": "desc",
            "sort": "votes",
            "site": site,
            "pagesize": 100,
            "page": 1,
            "filter": "withbody",
        })
        data = _http_get_json(url, timeout=18.0)
        items = (data or {}).get("items") or []
        for q in items:
            if stop_ev.is_set() or emitted >= cap:
                return
            qid = str(q.get("question_id") or "").strip()
            title = _clean_prose(str(q.get("title") or ""), max_len=115)
            body = _clean_prose(str(q.get("body") or ""), max_len=480)
            if not qid or len(title) < 10 or len(body) < 80:
                continue
            tags = [str(t) for t in (q.get("tags") or [])[:5]]
            fiche = _construire_fiche_source(
                prefix_id="STX",
                unique_key=f"{site}_{qid}",
                echelle=echelle,
                concept=f"{title} ({site})",
                domaine_fr=dom_fr,
                resume=body,
                indicateur=f"StackExchange {site} #{qid} · {', '.join(tags)}",
                provenance=f"STACKEXCHANGE:{site}:{qid}",
                extras_lexique=[*tags, site, dom_fr],
                liens_cibles=[("RESOUT", dom_fr, f"Question pratique votée sur {site}")],
            )
            if fiche is not None and _put_safe(out_q, stop_ev, "web_stackexchange_live", fiche):
                emitted += 1
        if int((data or {}).get("quota_remaining") or 0) <= 5:
            break
        time.sleep(0.3)

    # B. Grokipedia SSR (/page/<Slug>, robots.txt strict) sur sitemaps 120..300
    seen_s: set[str] = set()
    for sm_num in range(120, 320):
        if stop_ev.is_set() or emitted >= cap:
            return
        slugs = _charger_slugs_sitemap_grokipedia(sm_num, limit=120)
        for slug in slugs:
            if stop_ev.is_set() or emitted >= cap:
                return
            if slug in seen_s:
                continue
            seen_s.add(slug)
            url = f"https://grokipedia.com/page/{urllib.parse.quote(slug, safe='_()%-')}"
            page_html = _http_get_raw(url, timeout=14.0, retries=2, accept="text/html", max_bytes=800_000)
            if not page_html:
                time.sleep(0.25)
                continue
            title, resume, organic = _parse_grokipedia_html(page_html)
            if not title or len(resume) < 85 or not _is_good_title(title):
                continue
            ech, dom_fr = _slug_to_echelle(slug, default="HUMAIN")
            liens = [("IMPLIQUE", dom_fr, f"Article Grokipedia ({dom_fr})")]
            for rel_s in organic[:2]:
                liens.append(("ANALOGIE", rel_s.replace("_", " "), f"Concept relié Grokipedia depuis {title}"))
            fiche = _construire_fiche_source(
                prefix_id="GRK",
                unique_key=slug,
                echelle=ech,
                concept=title,
                domaine_fr=dom_fr,
                resume=resume,
                indicateur=f"Grokipedia SSR ({url})",
                provenance=f"GROKIPEDIA:{slug}",
                extras_lexique=[title, slug.replace("_", " "), dom_fr, "Grokipedia"],
                liens_cibles=liens,
            )
            if fiche is not None and _put_safe(out_q, stop_ev, "web_grokipedia_live", fiche):
                emitted += 1
            time.sleep(0.25)


# ===========================================================================
# ORCHESTRATEUR PRINCIPAL CAP 1 MILLION (`graver_lot_rapide_seuil` O(1))
# ===========================================================================

def main() -> int:
    ap = argparse.ArgumentParser(description="Professeur Cap 1 Million 0-Token pour Alix-Logomate")
    ap.add_argument("--store", type=str, default=str(_HERE / "memoire"))
    ap.add_argument("--cible-totale", type=int, default=1_000_000, help="Nombre TOTAL de fiches 2D visé dans le substrat")
    ap.add_argument("--passe", type=int, default=1, help="Numéro de passe (2 = décale les curseurs/lettres/tri pour reprise 0 chevauchement)")
    ap.add_argument("--no-sommeil", action="store_true", help="Désactive le sommeil circadien final")
    args = ap.parse_args()

    store_dir = pathlib.Path(args.store)
    t0 = time.perf_counter()
    sub = SubstratConceptuelMmap(store_dir, dim=256, slots_per_shard=4096)
    st_init = sub.stats()
    total_avant = int(st_init["total_fiches_mpos"])
    or_avant = int((st_init.get("par_tier") or {}).get("OR", 0))
    cible_nouvelles = max(0, int(args.cible_totale) - total_avant)

    if cible_nouvelles == 0:
        print(f"✅ Cap déjà atteint : {total_avant:,} fiches >= {args.cible_totale:,}.")
        sub.close()
        return 0

    # Dédoublonnage compact 8-octets BLAKE2b en RAM (~60 Mo pour 1M de clés)
    print(f"🔎 Chargement des empreintes existantes ({total_avant:,} fiches)...", flush=True)
    existing_fids = {_h8(r[0]) for r in sub._conn.execute("SELECT fiche_id FROM fiches")}
    existing_cnorms = {_h8(r[0]) for r in sub._conn.execute("SELECT concept_norm FROM fiches")}

    print("=" * 106)
    print(
        f"🚀 PROFESSEUR CAP 1 MILLION (0 TOKEN · 0 GPU · GRAVURE EN LOT O(1))\n"
        f"   Départ : {total_avant:,} fiches ({st_init['mmap_pos_shards']} shards · OR={or_avant}) "
        f"→ Cible : {args.cible_totale:,} (+{cible_nouvelles:,} nouvelles fiches diversifiées)\n"
        f"   14 producteurs parallèles (HAL FR ×2, Europe PMC ×2, CrossRef ×2, arXiv 40 cats, PubMed ×2,\n"
        f"   DOAJ 24 axes, Wikipédia FR & EN A-Z, Wiktionnaire FR, StackExchange 30+ sites, Grokipedia SSR)"
    )
    print("=" * 106, flush=True)

    # Quotas généreux et diversifiés (~1.4x cible_nouvelles pour absorber tout throttling API)
    sc = max(0.05, cible_nouvelles / 761000.0)
    hal_dir = "asc" if args.passe >= 2 else "desc"
    arx_off = 3500 if args.passe >= 2 else 0
    pmd_off = 3500 if args.passe >= 2 else 0
    wiki_letters = (
        ["B", "D", "F", "H", "J", "K", "N", "Q", "U", "W", "X", "Y", "Z"]
        if args.passe >= 2
        else ["A", "C", "E", "G", "I", "L", "M", "O", "P", "R", "S", "T", "V"]
    )
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]" = queue.Queue(maxsize=12000)
    stop_ev = threading.Event()

    if args.passe >= 3:
        # Passe 3 : 100 % flux inédits zéro chevauchement (Thèses FR HAL, arXiv 20 nouvelles cats, Europe PMC 2025, CrossRef 2024+)
        threads = [
            threading.Thread(target=prod_hal, args=(HAL_THESES_FR[:4], out_q, stop_ev, max(15000, cible_nouvelles // 3), "desc", "docType_s:THESE"), name="hal_theses_A", daemon=True),
            threading.Thread(target=prod_hal, args=(HAL_THESES_FR[4:], out_q, stop_ev, max(15000, cible_nouvelles // 3), "desc", "docType_s:THESE"), name="hal_theses_B", daemon=True),
            threading.Thread(target=prod_arxiv, args=(out_q, stop_ev, max(15000, cible_nouvelles // 3), 0, ARXIV_FRESH_20_CATS), name="arxiv_fresh20", daemon=True),
            threading.Thread(target=prod_europepmc, args=(EPMC_FRESH_2025[:5], out_q, stop_ev, max(12000, cible_nouvelles // 4)), name="epmc_fresh_A", daemon=True),
            threading.Thread(target=prod_europepmc, args=(EPMC_FRESH_2025[5:], out_q, stop_ev, max(12000, cible_nouvelles // 4)), name="epmc_fresh_B", daemon=True),
            threading.Thread(target=prod_crossref, args=(CROSSREF_FRESH_2024[:6], out_q, stop_ev, max(12000, cible_nouvelles // 4)), name="crossref_fresh_A", daemon=True),
            threading.Thread(target=prod_crossref, args=(CROSSREF_FRESH_2024[6:], out_q, stop_ev, max(12000, cible_nouvelles // 4)), name="crossref_fresh_B", daemon=True),
            threading.Thread(
                target=prod_wiki_allpages,
                args=("fr.wikipedia.org", ["B", "D", "F", "H", "J", "N", "Q", "U", "W", "Z"], "web_wiki_fr_div_live", "WIKIPEDIA_FR_AZ3", out_q, stop_ev, 10000),
                name="wiki_fr_fresh",
                daemon=True,
            ),
        ]
    else:
        threads = [
            threading.Thread(target=prod_hal, args=(HAL_PART_A, out_q, stop_ev, max(8000, int(130000 * sc)), hal_dir), name="hal_fr_A", daemon=True),
            threading.Thread(target=prod_hal, args=(HAL_PART_B, out_q, stop_ev, max(8000, int(130000 * sc)), hal_dir), name="hal_fr_B", daemon=True),
            threading.Thread(target=prod_europepmc, args=(EPMC_PART_A, out_q, stop_ev, max(8000, int(125000 * sc))), name="epmc_A", daemon=True),
            threading.Thread(target=prod_europepmc, args=(EPMC_PART_B, out_q, stop_ev, max(8000, int(125000 * sc))), name="epmc_B", daemon=True),
            threading.Thread(target=prod_crossref, args=(CROSSREF_PART_A, out_q, stop_ev, max(8000, int(115000 * sc))), name="crossref_A", daemon=True),
            threading.Thread(target=prod_crossref, args=(CROSSREF_PART_B, out_q, stop_ev, max(8000, int(115000 * sc))), name="crossref_B", daemon=True),
            threading.Thread(target=prod_arxiv, args=(out_q, stop_ev, max(8000, int(125000 * sc)), arx_off), name="arxiv_40", daemon=True),
            threading.Thread(target=prod_pubmed, args=(PUBMED_PART_A, out_q, stop_ev, max(6000, int(75000 * sc)), pmd_off), name="pubmed_A", daemon=True),
            threading.Thread(target=prod_pubmed, args=(PUBMED_PART_B, out_q, stop_ev, max(6000, int(75000 * sc)), pmd_off), name="pubmed_B", daemon=True),
            threading.Thread(target=prod_doaj, args=(out_q, stop_ev, max(4000, int(50000 * sc))), name="doaj", daemon=True),
            threading.Thread(
                target=prod_wiki_allpages,
                args=("fr.wikipedia.org", wiki_letters, "web_wiki_fr_div_live", "WIKIPEDIA_FR_AZ", out_q, stop_ev, max(5000, int(50000 * sc))),
                name="wiki_fr_az",
                daemon=True,
            ),
            threading.Thread(
                target=prod_wiki_allpages,
                args=("en.wikipedia.org", wiki_letters, "web_wiki_en_div_live", "WIKIPEDIA_EN_AZ", out_q, stop_ev, max(4000, int(40000 * sc))),
                name="wiki_en_az",
                daemon=True,
            ),
            threading.Thread(target=prod_wiktionary_fr, args=(out_q, stop_ev, max(3000, int(25000 * sc))), name="wiktionary_fr", daemon=True),
            threading.Thread(target=prod_practical_and_grokipedia, args=(out_q, stop_ev, max(3000, int(25000 * sc))), name="practical_grok", daemon=True),
        ]
    for th in threads:
        th.start()

    graves_nouvelles = 0
    doublons_evites = 0
    proteges_or = 0
    par_cartouche: Dict[str, int] = collections.defaultdict(int)
    par_echelle: Dict[str, int] = collections.defaultdict(int)
    batch: List[Tuple[str, FicheConcept2D]] = []
    batch_size = 2000
    step_report = 25000 if cible_nouvelles >= 50000 else max(500, cible_nouvelles // 4)
    next_report = step_report
    rapport_path = store_dir / "rapport_cap_1m.json"

    def _flush_batch() -> None:
        nonlocal graves_nouvelles, proteges_or
        if not batch:
            return
        res = sub.graver_lot_rapide_seuil(batch)
        graves_nouvelles += int(res["new"])
        proteges_or += int(res["proteges_or"])
        for cart, f in batch:
            par_cartouche[cart] += 1
            par_echelle[f.echelle] += 1
        batch.clear()

    def _sauver_rapport(statut: str) -> None:
        dt = max(0.1, time.perf_counter() - t0)
        rate = graves_nouvelles / dt
        eta_m = max(0.0, (cible_nouvelles - graves_nouvelles) / max(0.1, rate)) / 60.0
        rep = {
            "statut": statut,
            "cible_totale": args.cible_totale,
            "total_actuel": total_avant + graves_nouvelles,
            "graves_nouvelles": graves_nouvelles,
            "cible_nouvelles": cible_nouvelles,
            "shards_mpos": sub.mem_pos.n_shards,
            "doublons_evites": doublons_evites,
            "proteges_or": proteges_or,
            "debit_fiches_par_sec": round(rate, 1),
            "elapsed_s": round(dt, 1),
            "eta_min": round(eta_m, 1),
            "par_cartouche": dict(sorted(par_cartouche.items(), key=lambda kv: -kv[1])),
            "par_echelle": dict(par_echelle),
            "threads_actifs": [th.name for th in threads if th.is_alive()],
        }
        rapport_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        while graves_nouvelles + len(batch) < cible_nouvelles:
            try:
                cart, fiche = out_q.get(timeout=2.0)
            except queue.Empty:
                if batch:
                    _flush_batch()
                if not any(th.is_alive() for th in threads):
                    break
                continue

            hfid = _h8(fiche.fiche_id)
            hcn = _h8(norm_ascii(fiche.concept))
            if hfid in existing_fids or hcn in existing_cnorms:
                doublons_evites += 1
                continue

            existing_fids.add(hfid)
            existing_cnorms.add(hcn)
            batch.append((cart, fiche))

            if len(batch) >= batch_size or (graves_nouvelles + len(batch) >= cible_nouvelles):
                _flush_batch()

            if graves_nouvelles >= next_report:
                dt = max(0.1, time.perf_counter() - t0)
                rate = graves_nouvelles / dt
                eta_m = max(0.0, (cible_nouvelles - graves_nouvelles) / max(0.1, rate)) / 60.0
                top_src = " | ".join(
                    f"{k.replace('web_', '').replace('_live', '')}:{v:,}"
                    for k, v in sorted(par_cartouche.items(), key=lambda kv: -kv[1])[:6]
                )
                print(
                    f"  [+{graves_nouvelles:7,d}/{cible_nouvelles:,d}] TOTAL={total_avant + graves_nouvelles:9,d} "
                    f"| {sub.mem_pos.n_shards:3d} shards | {rate:6.1f} f/s | ETA {eta_m:4.1f}m | {top_src}",
                    flush=True,
                )
                _sauver_rapport("EN_COURS")
                next_report += step_report

        _flush_batch()
        stop_ev.set()
        for th in threads:
            th.join(timeout=3.0)

        st_fin = sub.stats()
        or_apres = int((st_fin.get("par_tier") or {}).get("OR", 0))
        dt_tot = round(time.perf_counter() - t0, 1)
        print("=" * 106)
        print(
            f"🏆 CAP 1 MILLION ATTEINT : +{graves_nouvelles:,} NOUVELLES fiches 2D en {dt_tot}s ({graves_nouvelles / max(0.1, dt_tot):.1f} f/s)\n"
            f"📦 Substrat vivant : {st_fin['total_fiches_mpos']:,} fiches totales ({st_fin['mmap_pos_shards']} shards .mmap) "
            f"| OR={or_apres}/{or_avant} (intact={or_apres == or_avant})\n"
            f"🛡️ Doublons évités : {doublons_evites:,} | OR protégées : {proteges_or}"
        )
        for k, v in sorted(par_cartouche.items(), key=lambda kv: -kv[1]):
            print(f"     • {k:28s} : +{v:7,d}")
        print("   Échelles 2D :", dict(par_echelle))
        print("=" * 106, flush=True)
        _sauver_rapport("TERMINE_AVANT_SOMMEIL")

        if not args.no_sommeil and graves_nouvelles > 0:
            print("🌙 Lancement du Sommeil Circadien post-1M (backup réversible + ponts 2D + ANALYZE + WAL)...", flush=True)
            som = CycleSommeilLogomate(sub, max_backups=1)
            rep_som = som.executer_cycle_sommeil(simulation=False, max_fiches_ponts=15000, quota_examen=15)
            print(
                f"🌙 Sommeil Circadien ({rep_som['statut']} · {rep_som['elapsed_ms']} ms) : "
                f"doublons={rep_som['assainissement']['doublons_seuil_fusionnes']} | "
                f"+{rep_som['ponts_emergents']['ponts_emergents_tisses']} ponts 2D | "
                f"OR intact={rep_som['or_intact']}",
                flush=True,
            )
        _sauver_rapport("TERMINE_CONSOLIDE_1M")
    except KeyboardInterrupt:
        _flush_batch()
        stop_ev.set()
        _sauver_rapport("INTERROMPU_PROPREMENT")
        print("\n🌙 Interruption propre : toutes les fiches gravées sont sauvegardées sur disque.")
    finally:
        sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
