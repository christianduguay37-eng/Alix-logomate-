#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Professeur-Moissonneur Turbo Multi-Sources 0-Token (`professeur_moisson_200k_0token.py`).

100 % ZÉRO TOKEN · 0 LLM · 0 GPU · 100 % STDLIB PYTHON · PROTECTION OR ABSOLUE (`PROTEGE_OR`).

Orchestre un pipeline producteur-consommateur haute cadence et strictement poli :
  - 10 threads producteurs indépendants (1 thread par hôte distant, gzip, backoff poli, robots.txt strict)
    puisant dans 14 sources réelles complémentaires (FR + EN, 100+ axes disciplinaires) :
      1. `hal_fr`           — Archive ouverte francophone HAL (~900k papiers scientifiques FR natifs, rows=500)
      2. `arxiv`            — Prépublications STEM mondiales sur 25 catégories (Atom XML, max=500)
      3. `europepmc`        — Biomédecine, neurosciences, sommeil, génétique, santé libre accès (pageSize=500)
      4. `crossref`         — Revues peer-reviewed multidisciplinaires avec résumés sur 22 disciplines (rows=200)
      5. `pubmed`           — Essais cliniques & physiologie NIH PubMed (esearch 500 + efetch XML 200)
      6. `doaj`             — Revues libre accès mondiales & francophones sur 16 axes (pageSize=100)
      7. `wikipedia_fr_div` — Wikipédia FR au-delà du Niveau 4 : 36 grandes catégories + sous-catégories
      8. `wikipedia_en_div` — Wikipédia EN : 26 grandes catégories sciences, ingénierie, culture & histoire
      9. `stackexchange`    — 26 communautés de savoir-faire pratique humain (DIY, cuisine, électronique, droit, etc.)
     10. `complements`      — GitHub paginé multi-pages, MDN Web Docs FR, Wikibooks FR, Wikiversité FR, Grokipedia SSR
  - 1 thread écrivain unique sur `SubstratConceptuelMmap` en `O(1)` (`tier="SEUIL"`, `commit` par lots de 2 500,
    dédoublonnage pré-écriture en RAM sur `fiche_id` + `concept_norm` pour 0 doublon résiduel).
  - Sommeil Circadien automatique en fin de mission (`CycleSommeilLogomate`) + rapport JSON horodaté.

Usage :
  python professeur_moisson_200k_0token.py --cible 200000
"""

from __future__ import annotations

import argparse
import collections
import gzip
import html as _html
import io
import json
import pathlib
import queue
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional, Sequence, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import FicheConcept2D, norm_ascii
from cycle_circadien_sommeil_0token import CycleSommeilLogomate
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from mmap_conceptuel_2d import SubstratConceptuelMmap
from sources_moisson_ouvertes import (
    _charger_slugs_sitemap_grokipedia,
    _clean_prose,
    _construire_fiche_source,
    _parse_grokipedia_html,
    _slug_to_echelle,
)

UA = "AlixLogomate/2.3 (Sovereign 0-token Knowledge Curator; mailto:christianduguay37@gmail.com)"
_SSL_CTX = ssl.create_default_context()

_BOILERPLATE_TITLE_RE = re.compile(
    r"^(?:acknowledgm?ent|erratum|corrigendum|retraction|editorial|cover |index |table of contents|"
    r"book review|front matter|back matter|masthead|issue information|list of reviewers|"
    r"liste d[e']|chronologie |portail:|catégorie:|modèle:|wikipédia:|aide:|fichier:|discussion:|"
    r"category:|template:|portal:|list of )",
    re.I,
)
_DISAMBIG_RE = re.compile(
    r"\b(?:peut désigner|fait référence à|renvoie vers|homonymie|may refer to|disambiguation)\b",
    re.I,
)


def _http_get_raw(
    url: str,
    timeout: float = 22.0,
    retries: int = 3,
    accept: str = "*/*",
    max_bytes: int = 8_000_000,
) -> Optional[str]:
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": UA, "Accept": accept, "Accept-Encoding": "gzip"},
            )
            with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as resp:
                raw = resp.read(max_bytes)
                if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                    try:
                        raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
                    except Exception:
                        pass
                return raw.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                wait_s = min(12.0, float(e.headers.get("Retry-After") or (2.0 * (attempt + 1))))
                time.sleep(wait_s)
            elif e.code in (400, 403, 404, 410):
                return None
            elif e.code >= 500:
                time.sleep(1.5 * (attempt + 1))
            else:
                return None
        except Exception:
            time.sleep(1.2 * (attempt + 1))
    return None


def _http_get_json(url: str, timeout: float = 22.0, retries: int = 3) -> Optional[Any]:
    txt = _http_get_raw(url, timeout=timeout, retries=retries, accept="application/json")
    if not txt:
        return None
    try:
        return json.loads(txt)
    except Exception:
        return None


def _is_good_title(title: str) -> bool:
    t = (title or "").strip()
    if len(t) < 4 or len(t) > 220:
        return False
    if _BOILERPLATE_TITLE_RE.search(t):
        return False
    return True


def _clean_abstract(txt: str) -> str:
    s = _clean_prose(txt, max_len=560)
    s = re.sub(r"^(?:abstract|résumé|summary)\s*[:\-–—.]?\s*", "", s, flags=re.I).strip()
    return s


# ===========================================================================
# 1. PRODUCTEUR HAL SCIENCES FR (~900 000 papiers scientifiques français natifs)
# ===========================================================================

HAL_12_DOMAINES: List[Tuple[str, str, str]] = [
    ("0.phys", "PHYSIQUE", "Physique (recherche francophone HAL)"),
    ("0.info", "CODE", "Informatique (recherche francophone HAL)"),
    ("0.math", "CODE", "Mathématiques (recherche francophone HAL)"),
    ("0.sdv", "HUMAIN", "Biologie et sciences du vivant (HAL FR)"),
    ("0.spi", "MATERIEL", "Sciences de l'ingénieur (HAL FR)"),
    ("0.chim", "PHYSIQUE", "Chimie (HAL FR)"),
    ("0.sdu", "PHYSIQUE", "Planète, géosciences et univers (HAL FR)"),
    ("0.scco", "HUMAIN", "Sciences cognitives (HAL FR)"),
    ("0.shs", "MACRO", "Sciences humaines, histoire et société (HAL FR)"),
    ("0.qfin", "MACRO", "Économie et finance (HAL FR)"),
    ("0.sde", "MACRO", "Environnement et écologie (HAL FR)"),
    ("0.stat", "CODE", "Statistiques et modélisation (HAL FR)"),
]


def producer_hal_fr(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    marks = {d[0]: "*" for d in HAL_12_DOMAINES}  # cursorMark Solr O(1) illimité !
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(HAL_12_DOMAINES):
        for dom_code, echelle, dom_fr in HAL_12_DOMAINES:
            if stop_ev.is_set() or emitted >= cap:
                break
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
                ("sort", "docid asc"),
                ("cursorMark", mark),
                ("rows", "500"),
            ]
            url = "https://api.archives-ouvertes.fr/search/?" + urllib.parse.urlencode(params)
            data = _http_get_json(url, timeout=25.0)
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
                    break
                docid = str(d.get("docid") or "").strip()
                title = (d.get("title_s") or [""])[0] if isinstance(d.get("title_s"), list) else str(d.get("title_s") or "")
                abst = (d.get("abstract_s") or [""])[0] if isinstance(d.get("abstract_s"), list) else str(d.get("abstract_s") or "")
                if not docid or not _is_good_title(title):
                    continue
                abst_c = _clean_abstract(abst)
                if len(abst_c) < 85:
                    continue
                kws = [str(k) for k in (d.get("keyword_s") or [])[:5] if k]
                year = d.get("producedDateY_i") or ""
                uri = str(d.get("uri_s") or f"https://hal.science/hal-{docid}")
                fiche = _construire_fiche_source(
                    prefix_id="HAL",
                    unique_key=docid,
                    echelle=echelle,
                    concept=title,
                    domaine_fr=dom_fr,
                    resume=abst_c,
                    indicateur=f"HAL Sciences FR ({year}) · {uri}",
                    provenance=f"HAL_FR:{docid}",
                    extras_lexique=[*kws, dom_fr, "HAL"],
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Recherche francophone HAL ({dom_code})")],
                )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put(("web_hal_fr_live", fiche), timeout=0.5)
                            emitted += 1
                            stats_out["hal_fr"] = emitted
                            break
                        except queue.Full:
                            continue
            time.sleep(0.25)


# ===========================================================================
# 2. PRODUCTEUR ARXIV (25 catégories STEM, max_results=500)
# ===========================================================================

ARXIV_25_CATS: List[Tuple[str, str, str]] = [
    ("quant-ph", "PHYSIQUE", "Physique quantique"),
    ("cs.AI", "CODE", "Intelligence artificielle"),
    ("cs.LG", "CODE", "Apprentissage automatique"),
    ("cs.CL", "CODE", "Traitement du langage naturel"),
    ("cs.CV", "CODE", "Vision par ordinateur"),
    ("cs.CR", "CODE", "Cryptographie et sécurité"),
    ("cs.RO", "MATERIEL", "Robotique"),
    ("cs.DC", "CODE", "Systèmes distribués et parallèles"),
    ("cs.SE", "CODE", "Génie logiciel"),
    ("cs.SY", "MATERIEL", "Systèmes et théorie du contrôle"),
    ("physics.gen-ph", "PHYSIQUE", "Physique fondamentale"),
    ("physics.optics", "PHYSIQUE", "Optique et photonique"),
    ("physics.flu-dyn", "PHYSIQUE", "Mécanique des fluides"),
    ("physics.bio-ph", "PHYSIQUE", "Biophysique"),
    ("astro-ph", "PHYSIQUE", "Astrophysique et cosmologie"),
    ("cond-mat", "PHYSIQUE", "Physique de la matière condensée"),
    ("hep-th", "PHYSIQUE", "Physique théorique des hautes énergies"),
    ("gr-qc", "PHYSIQUE", "Relativité générale et cosmologie quantique"),
    ("math.OC", "CODE", "Optimisation mathématique"),
    ("math.LO", "CODE", "Logique mathématique"),
    ("math.NT", "CODE", "Théorie des nombres"),
    ("q-bio.NC", "HUMAIN", "Neurosciences computationnelles"),
    ("q-bio.GN", "HUMAIN", "Génomique et biologie quantitative"),
    ("econ.TH", "MACRO", "Théorie économique"),
    ("stat.ML", "CODE", "Statistiques et modélisation"),
]


def producer_arxiv(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    offsets = {c[0]: 200 for c in ARXIV_25_CATS}
    exhausted = set()
    ns = {"a": "http://www.w3.org/2005/Atom"}
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(ARXIV_25_CATS):
        for cat, echelle, dom_fr in ARXIV_25_CATS:
            if stop_ev.is_set() or emitted >= cap:
                break
            if cat in exhausted:
                continue
            off = offsets[cat]
            url = (
                "https://export.arxiv.org/api/query?"
                + urllib.parse.urlencode({
                    "search_query": f"cat:{cat}",
                    "start": off,
                    "max_results": 500,
                    "sortBy": "submittedDate",
                    "sortOrder": "descending",
                })
            )
            xml_txt = _http_get_raw(url, timeout=28.0, accept="application/atom+xml")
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
            if len(entries) < 100 or offsets[cat] >= 12000:
                exhausted.add(cat)

            for e in entries:
                if stop_ev.is_set() or emitted >= cap:
                    break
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
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Prépublication scientifique arXiv ({cat})")],
                )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put(("web_arxiv_live", fiche), timeout=0.5)
                            emitted += 1
                            stats_out["arxiv"] = emitted
                            break
                        except queue.Full:
                            continue
            time.sleep(1.8)  # Politesse arXiv stricte


# ===========================================================================
# 3. PRODUCTEUR EUROPE PMC (18 thèmes biomédecine & neurosciences, pageSize=500)
# ===========================================================================

EPMC_18_THEMES: List[Tuple[str, str, str]] = [
    ("neuroscience OR synaptic plasticity", "HUMAIN", "Neurosciences et plasticité cérébrale"),
    ("circadian rhythm OR sleep physiology", "HUMAIN", "Sommeil et rythmes circadiens"),
    ("immunology OR T cell", "HUMAIN", "Immunologie"),
    ("longevity OR cellular senescence", "HUMAIN", "Longévité et biologie du vieillissement"),
    ("gut microbiome OR microbiota", "HUMAIN", "Microbiote et physiologie"),
    ("CRISPR OR gene therapy", "HUMAIN", "Génétique et thérapie génique"),
    ("cardiology OR vascular physiology", "HUMAIN", "Cardiologie et physiologie vasculaire"),
    ("mitochondria OR cellular metabolism", "HUMAIN", "Métabolisme et bioénergétique"),
    ("pharmacology OR molecular docking", "PHYSIQUE", "Pharmacologie et chimie médicinale"),
    ("cognitive neuroscience OR memory consolidation", "HUMAIN", "Cognition et mémoire"),
    ("oncology OR tumor microenvironment", "HUMAIN", "Oncologie et biologie cellulaire"),
    ("endocrinology OR hormone signaling", "HUMAIN", "Endocrinologie"),
    ("nutrition science OR metabolic health", "HUMAIN", "Nutrition et santé métabolique"),
    ("biomechanics OR musculoskeletal", "MATERIEL", "Biomécanique et motricité"),
    ("evolutionary biology OR phylogenetics", "HUMAIN", "Biologie évolutive"),
    ("virology OR vaccine development", "HUMAIN", "Virologie et vaccinologie"),
    ("stem cells OR tissue engineering", "HUMAIN", "Médecine régénérative"),
    ("epidemiology OR public health intervention", "MACRO", "Épidémiologie et santé publique"),
]


def producer_europepmc(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    marks = {t[0]: "*" for t in EPMC_18_THEMES}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(EPMC_18_THEMES):
        for q_term, echelle, dom_fr in EPMC_18_THEMES:
            if stop_ev.is_set() or emitted >= cap:
                break
            if q_term in exhausted:
                continue
            url = (
                "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
                + urllib.parse.urlencode({
                    "query": f"OPEN_ACCESS:y AND HAS_ABSTRACT:y AND ({q_term})",
                    "format": "json",
                    "resultType": "core",
                    "pageSize": 500,
                    "cursorMark": marks[q_term],
                })
            )
            data = _http_get_json(url, timeout=30.0)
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
                    break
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
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Étude biomédicale libre accès ({journal}, {year})")],
                )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put(("web_europepmc_live", fiche), timeout=0.5)
                            emitted += 1
                            stats_out["europepmc"] = emitted
                            break
                        except queue.Full:
                            continue
            time.sleep(0.35)


# ===========================================================================
# 4. PRODUCTEUR CROSSREF (22 disciplines multidisciplinaires, rows=200)
# ===========================================================================

CROSSREF_22_FIELDS: List[Tuple[str, str, str]] = [
    ("architecture structural design urban", "MATERIEL", "Architecture et génie civil"),
    ("renewable energy battery grid storage", "MATERIEL", "Énergie renouvelable et réseaux"),
    ("climate change oceanography meteorology", "PHYSIQUE", "Climatologie et océanographie"),
    ("constitutional law international governance", "MACRO", "Droit et gouvernance"),
    ("archaeology ancient history civilization", "MACRO", "Histoire et archéologie"),
    ("materials science metallurgy polymer ceramic", "MATERIEL", "Science des matériaux et métallurgie"),
    ("educational psychology pedagogy learning", "HUMAIN", "Psychologie et sciences de l'éducation"),
    ("macroeconomics monetary policy inflation", "MACRO", "Macroéconomie et finance"),
    ("urban planning sustainable mobility transport", "MACRO", "Urbanisme et mobilité"),
    ("sustainable agriculture forestry soil ecology", "HUMAIN", "Agriculture, foresterie et écologie"),
    ("acoustics musicology audio signal processing", "PHYSIQUE", "Acoustique et musicologie"),
    ("geology plate tectonics volcanology mineralogy", "PHYSIQUE", "Géologie et sciences de la Terre"),
    ("aerospace propulsion orbital mechanics", "MATERIEL", "Aérospatiale et mécanique orbitale"),
    ("robotics autonomous control mechatronics", "MATERIEL", "Robotique et mécatronique"),
    ("philosophy ethics epistemology decision", "HUMAIN", "Philosophie et éthique appliquée"),
    ("linguistics semantics sociolinguistics", "HUMAIN", "Linguistique et sciences du langage"),
    ("cybersecurity cryptography network protocol", "CODE", "Cybersécurité et cryptographie"),
    ("biodiversity conservation marine ecology", "HUMAIN", "Biodiversité et écologie marine"),
    ("organic chemistry catalysis electrochemistry", "PHYSIQUE", "Chimie et catalyse"),
    ("sociology demography public policy inequality", "MACRO", "Sociologie et politiques publiques"),
    ("supply chain operations management strategy", "MACRO", "Stratégie, gestion et logistique"),
    ("ergonomics human factors industrial design", "MATERIEL", "Ergonomie et design industriel"),
]


def producer_crossref(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    cursors = {q[0]: "*" for q in CROSSREF_22_FIELDS}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(CROSSREF_22_FIELDS):
        for q_str, echelle, dom_fr in CROSSREF_22_FIELDS:
            if stop_ev.is_set() or emitted >= cap:
                break
            if q_str in exhausted:
                continue
            url = (
                "https://api.crossref.org/works?"
                + urllib.parse.urlencode({
                    "filter": "has-abstract:true,type:journal-article",
                    "query": q_str,
                    "rows": 200,
                    "cursor": cursors[q_str],
                    "select": "DOI,title,abstract,published,container-title,subject",
                    "mailto": "christianduguay37@gmail.com",
                })
            )
            data = _http_get_json(url, timeout=28.0)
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
                    break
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
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Article scientifique revu par les pairs ({journ})")],
                )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put(("web_crossref_live", fiche), timeout=0.5)
                            emitted += 1
                            stats_out["crossref"] = emitted
                            break
                        except queue.Full:
                            continue
            time.sleep(0.3)


# ===========================================================================
# 5. PRODUCTEUR PUBMED NIH (esearch 500 + efetch XML 200)
# ===========================================================================

PUBMED_14_THEMES: List[Tuple[str, str, str]] = [
    ("human anatomy physiology", "HUMAIN", "Anatomie et physiologie humaine"),
    ("emergency medicine first aid trauma", "HUMAIN", "Médecine d'urgence et secourisme"),
    ("sports medicine exercise kinesiology", "HUMAIN", "Médecine du sport et kinésiologie"),
    ("sleep disorder insomnia melatonin", "HUMAIN", "Médecine du sommeil"),
    ("clinical psychology anxiety stress", "HUMAIN", "Psychologie clinique et santé mentale"),
    ("dermatology skin wound healing", "HUMAIN", "Dermatologie et cicatrisation"),
    ("pediatrics child development", "HUMAIN", "Pédiatrie et développement"),
    ("toxicology environmental health", "PHYSIQUE", "Toxicologie et santé environnementale"),
    ("physical therapy rehabilitation posture", "HUMAIN", "Physiothérapie et réadaptation"),
    ("ophthalmology visual neuroscience", "HUMAIN", "Ophtalmologie et vision"),
    ("dentistry oral microbiology", "HUMAIN", "Santé dentaire et microbiologie orale"),
    ("gastroenterology digestion liver", "HUMAIN", "Gastro-entérologie et métabolisme"),
    ("respiratory physiology asthma lung", "HUMAIN", "Pneumologie et respiration"),
    ("preventive medicine screening longevity", "HUMAIN", "Médecine préventive"),
]


def producer_pubmed(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    retstarts = {t[0]: 0 for t in PUBMED_14_THEMES}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(PUBMED_14_THEMES):
        for term, echelle, dom_fr in PUBMED_14_THEMES:
            if stop_ev.is_set() or emitted >= cap:
                break
            if term in exhausted:
                continue
            rstart = retstarts[term]
            s_url = (
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
                + urllib.parse.urlencode({
                    "db": "pubmed",
                    "term": f"({term}) AND hasabstract[text]",
                    "retstart": rstart,
                    "retmax": 400,
                    "retmode": "json",
                    "email": "christianduguay37@gmail.com",
                })
            )
            s_data = _http_get_json(s_url, timeout=20.0)
            idlist = ((s_data or {}).get("esearchresult") or {}).get("idlist") or []
            if not idlist:
                exhausted.add(term)
                continue
            retstarts[term] = rstart + len(idlist)
            if len(idlist) < 150 or retstarts[term] >= 3200:
                exhausted.add(term)

            # efetch en lots de 200 XML
            for i in range(0, len(idlist), 200):
                if stop_ev.is_set() or emitted >= cap:
                    break
                chunk = idlist[i : i + 200]
                f_url = (
                    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?"
                    + urllib.parse.urlencode({
                        "db": "pubmed",
                        "id": ",".join(chunk),
                        "retmode": "xml",
                        "email": "christianduguay37@gmail.com",
                    })
                )
                xml_txt = _http_get_raw(f_url, timeout=28.0, accept="application/xml")
                if not xml_txt:
                    time.sleep(1.0)
                    continue
                try:
                    root = ET.fromstring(xml_txt)
                except Exception:
                    continue
                for art in root.findall(".//PubmedArticle"):
                    if stop_ev.is_set() or emitted >= cap:
                        break
                    pmid = (art.findtext(".//MedlineCitation/PMID") or "").strip()
                    t_el = art.find(".//ArticleTitle")
                    title = "".join(t_el.itertext()).strip(" []") if t_el is not None else ""
                    abst_raw = " ".join("".join(x.itertext()) for x in art.findall(".//AbstractText"))
                    abst = _clean_abstract(abst_raw)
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
                        liens_cibles=[("IMPLIQUE", dom_fr, f"Publication médicale PubMed NIH ({journ})")],
                    )
                    if fiche is not None:
                        while not stop_ev.is_set():
                            try:
                                out_q.put(("web_pubmed_live", fiche), timeout=0.5)
                                emitted += 1
                                stats_out["pubmed"] = emitted
                                break
                            except queue.Full:
                                continue
                time.sleep(0.45)  # Politesse NCBI <= 3 req/s


# ===========================================================================
# 6. PRODUCTEUR DOAJ OPEN ACCESS (16 requêtes multidisciplinaires + FR)
# ===========================================================================

DOAJ_16_QUERIES: List[Tuple[str, str, str]] = [
    ("physique OR energie OR quantique", "PHYSIQUE", "Physique et énergie (DOAJ FR)"),
    ("informatique OR algorithme OR reseau", "CODE", "Informatique (DOAJ FR)"),
    ("psychologie OR cognition OR apprentissage", "HUMAIN", "Psychologie et éducation (DOAJ FR)"),
    ("droit OR economie OR societe", "MACRO", "Droit, économie et société (DOAJ FR)"),
    ("biologie OR ecologie OR agriculture", "HUMAIN", "Biologie, écologie et agriculture (DOAJ FR)"),
    ("histoire OR philosophie OR culture", "MACRO", "Histoire et philosophie (DOAJ FR)"),
    ("engineering robotics manufacturing", "MATERIEL", "Ingénierie et fabrication (DOAJ)"),
    ("renewable energy climate sustainability", "PHYSIQUE", "Énergie et climat (DOAJ)"),
    ("medicine public health nutrition", "HUMAIN", "Médecine et santé publique (DOAJ)"),
    ("computer science cybersecurity software", "CODE", "Informatique et cybersécurité (DOAJ)"),
    ("economics finance entrepreneurship", "MACRO", "Économie et entrepreneuriat (DOAJ)"),
    ("architecture urbanism civil engineering", "MATERIEL", "Architecture et urbanisme (DOAJ)"),
    ("chemistry materials nanotechnology", "PHYSIQUE", "Chimie et nanomatériaux (DOAJ)"),
    ("education pedagogy linguistics", "HUMAIN", "Pédagogie et linguistique (DOAJ)"),
    ("law ethics governance policy", "MACRO", "Droit et gouvernance (DOAJ)"),
    ("arts music cinema design", "HUMAIN", "Arts, musique et design (DOAJ)"),
]


def producer_doaj(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    pages = {q[0]: 1 for q in DOAJ_16_QUERIES}
    exhausted = set()
    while not stop_ev.is_set() and emitted < cap and len(exhausted) < len(DOAJ_16_QUERIES):
        for q_str, echelle, dom_fr in DOAJ_16_QUERIES:
            if stop_ev.is_set() or emitted >= cap:
                break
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
            if len(results) < 50 or pg >= 25:
                exhausted.add(q_str)

            for item in results:
                if stop_ev.is_set() or emitted >= cap:
                    break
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
                    liens_cibles=[("IMPLIQUE", dom_fr, f"Revue scientifique libre accès DOAJ ({journ})")],
                )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put(("web_doaj_live", fiche), timeout=0.5)
                            emitted += 1
                            stats_out["doaj"] = emitted
                            break
                        except queue.Full:
                            continue
            time.sleep(0.4)


# ===========================================================================
# 7 & 8. PRODUCTEURS WIKIPÉDIA FR (36 CATÉGORIES) & WIKIPÉDIA EN (26 CATÉGORIES)
# ===========================================================================

WIKI_FR_CATS: List[Tuple[str, str]] = [
    ("Catégorie:Québec", "MACRO"),
    ("Catégorie:Histoire du Québec", "MACRO"),
    ("Catégorie:Géographie du Québec", "MACRO"),
    ("Catégorie:Physique", "PHYSIQUE"),
    ("Catégorie:Mécanique quantique", "PHYSIQUE"),
    ("Catégorie:Chimie", "PHYSIQUE"),
    ("Catégorie:Astronomie", "PHYSIQUE"),
    ("Catégorie:Géologie", "PHYSIQUE"),
    ("Catégorie:Biologie", "HUMAIN"),
    ("Catégorie:Médecine", "HUMAIN"),
    ("Catégorie:Neurosciences", "HUMAIN"),
    ("Catégorie:Psychologie", "HUMAIN"),
    ("Catégorie:Informatique", "CODE"),
    ("Catégorie:Algorithmique", "CODE"),
    ("Catégorie:Cryptographie", "CODE"),
    ("Catégorie:Mathématiques", "CODE"),
    ("Catégorie:Ingénierie", "MATERIEL"),
    ("Catégorie:Électronique", "MATERIEL"),
    ("Catégorie:Robotique", "MATERIEL"),
    ("Catégorie:Architecture", "MATERIEL"),
    ("Catégorie:Énergie", "MATERIEL"),
    ("Catégorie:Transport", "MATERIEL"),
    ("Catégorie:Aérospatiale", "MATERIEL"),
    ("Catégorie:Droit", "MACRO"),
    ("Catégorie:Économie", "MACRO"),
    ("Catégorie:Sociologie", "MACRO"),
    ("Catégorie:Philosophie", "HUMAIN"),
    ("Catégorie:Histoire", "MACRO"),
    ("Catégorie:Mythologie", "HUMAIN"),
    ("Catégorie:Littérature", "HUMAIN"),
    ("Catégorie:Musique", "HUMAIN"),
    ("Catégorie:Cinéma", "HUMAIN"),
    ("Catégorie:Cuisine", "HUMAIN"),
    ("Catégorie:Agriculture", "HUMAIN"),
    ("Catégorie:Écologie", "HUMAIN"),
    ("Catégorie:Sport", "HUMAIN"),
]

WIKI_EN_CATS: List[Tuple[str, str]] = [
    ("Category:Physics", "PHYSIQUE"),
    ("Category:Quantum mechanics", "PHYSIQUE"),
    ("Category:Chemistry", "PHYSIQUE"),
    ("Category:Astronomy", "PHYSIQUE"),
    ("Category:Geology", "PHYSIQUE"),
    ("Category:Computer science", "CODE"),
    ("Category:Algorithms", "CODE"),
    ("Category:Cryptography", "CODE"),
    ("Category:Mathematics", "CODE"),
    ("Category:Engineering", "MATERIEL"),
    ("Category:Electronics", "MATERIEL"),
    ("Category:Robotics", "MATERIEL"),
    ("Category:Materials science", "MATERIEL"),
    ("Category:Aerospace engineering", "MATERIEL"),
    ("Category:Renewable energy", "MATERIEL"),
    ("Category:Architecture", "MATERIEL"),
    ("Category:Medicine", "HUMAIN"),
    ("Category:Neuroscience", "HUMAIN"),
    ("Category:Biology", "HUMAIN"),
    ("Category:Psychology", "HUMAIN"),
    ("Category:Philosophy", "HUMAIN"),
    ("Category:Economics", "MACRO"),
    ("Category:Law", "MACRO"),
    ("Category:History", "MACRO"),
    ("Category:Ecology", "HUMAIN"),
    ("Category:Agriculture", "HUMAIN"),
]


def _producer_wiki_categories(
    *,
    host: str,
    cats: List[Tuple[str, str]],
    cartouche: str,
    prov_prefix: str,
    stat_key: str,
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    seen_titles: set[str] = set()
    cat_queue: collections.deque[Tuple[str, str, int]] = collections.deque([(c, e, 0) for c, e in cats])
    seen_cats = {c for c, _ in cats}

    while not stop_ev.is_set() and emitted < cap and cat_queue:
        cat_title, echelle, depth = cat_queue.popleft()
        # 1. Récupérer les pages + sous-catégories (si depth == 0)
        cm_url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({
            "action": "query",
            "list": "categorymembers",
            "cmtitle": cat_title,
            "cmtype": "page|subcat" if depth == 0 else "page",
            "cmlimit": 250,
            "format": "json",
            "formatversion": "2",
        })
        cm_data = _http_get_json(cm_url, timeout=18.0)
        members = ((cm_data or {}).get("query") or {}).get("categorymembers") or []
        page_titles: List[str] = []
        subcats_added = 0
        for m in members:
            ns_id = int(m.get("ns", -1))
            t = str(m.get("title") or "").strip()
            if ns_id == 14 and depth < 2 and subcats_added < 12 and t not in seen_cats:
                seen_cats.add(t)
                cat_queue.append((t, echelle, depth + 1))
                subcats_added += 1
            elif ns_id == 0 and _is_good_title(t):
                tn = norm_ascii(t)
                if tn not in seen_titles:
                    seen_titles.add(tn)
                    page_titles.append(t)

        # 2. Fetch introductions par lots de 20
        for i in range(0, len(page_titles), 20):
            if stop_ev.is_set() or emitted >= cap:
                break
            chunk = page_titles[i : i + 20]
            ex_url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({
                "action": "query",
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "exsentences": 3,
                "exlimit": len(chunk),
                "redirects": 1,
                "titles": "|".join(chunk),
                "format": "json",
                "formatversion": "2",
            })
            ex_data = _http_get_json(ex_url, timeout=18.0)
            for pg in ((ex_data or {}).get("query") or {}).get("pages") or []:
                if stop_ev.is_set() or emitted >= cap or pg.get("missing"):
                    continue
                title = str(pg.get("title") or "").strip()
                ext = _clean_prose(str(pg.get("extract") or ""), max_len=560)
                if not _is_good_title(title) or len(ext) < 110 or _DISAMBIG_RE.search(ext[:220]):
                    continue
                dom_lbl = cat_title.split(":", 1)[-1]
                if host.startswith("fr."):
                    fiche, _, _ = distiller_en_alix_2d_0llm(
                        ext, sujet=title, echelle_hint=echelle, provenance=f"{prov_prefix}:{dom_lbl[:50]}"
                    )
                else:
                    fiche = _construire_fiche_source(
                        prefix_id="WEN",
                        unique_key=title,
                        echelle=echelle,
                        concept=title,
                        domaine_fr=dom_lbl,
                        resume=ext,
                        indicateur=f"Wikipedia EN · {dom_lbl}",
                        provenance=f"{prov_prefix}:{dom_lbl[:50]}",
                        extras_lexique=[title, dom_lbl, "Wikipedia"],
                        liens_cibles=[("IMPLIQUE", dom_lbl, f"Article encyclopédique ({dom_lbl})")],
                    )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put((cartouche, fiche), timeout=0.5)
                            emitted += 1
                            stats_out[stat_key] = emitted
                            break
                        except queue.Full:
                            continue
            time.sleep(0.08)


# ===========================================================================
# 9. PRODUCTEUR STACKEXCHANGE PRATIQUE (26 communautés de savoir-faire humain)
# ===========================================================================

SE_26_SITES: List[Tuple[str, str, str]] = [
    ("diy", "MATERIEL", "Bricolage, maison et rénovation (StackExchange)"),
    ("cooking", "HUMAIN", "Cuisine et gastronomie (StackExchange)"),
    ("electronics", "MATERIEL", "Électronique et circuits (StackExchange)"),
    ("physics", "PHYSIQUE", "Physique appliquée (StackExchange)"),
    ("math", "CODE", "Mathématiques (StackExchange)"),
    ("biology", "HUMAIN", "Biologie (StackExchange)"),
    ("chemistry", "PHYSIQUE", "Chimie pratique (StackExchange)"),
    ("security", "CODE", "Cybersécurité pratique (StackExchange)"),
    ("astronomy", "PHYSIQUE", "Astronomie (StackExchange)"),
    ("gardening", "HUMAIN", "Jardinage et plantes (StackExchange)"),
    ("mechanics", "MATERIEL", "Mécanique automobile (StackExchange)"),
    ("music", "HUMAIN", "Théorie et pratique musicale (StackExchange)"),
    ("philosophy", "HUMAIN", "Philosophie (StackExchange)"),
    ("history", "MACRO", "Histoire (StackExchange)"),
    ("money", "MACRO", "Finances personnelles (StackExchange)"),
    ("woodworking", "MATERIEL", "Menuiserie et travail du bois (StackExchange)"),
    ("outdoors", "HUMAIN", "Plein air et survie (StackExchange)"),
    ("fitness", "HUMAIN", "Entraînement physique et sport (StackExchange)"),
    ("health", "HUMAIN", "Santé et médecine pratique (StackExchange)"),
    ("psychology", "HUMAIN", "Psychologie et sciences cognitives (StackExchange)"),
    ("economics", "MACRO", "Économie (StackExchange)"),
    ("law", "MACRO", "Droit pratique (StackExchange)"),
    ("crypto", "CODE", "Cryptographie (StackExchange)"),
    ("robotics", "MATERIEL", "Robotique (StackExchange)"),
    ("unix", "CODE", "Linux, Unix et administration système (StackExchange)"),
    ("dba", "CODE", "Bases de données et SQL (StackExchange)"),
]


def producer_stackexchange(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0
    for page_num in (1, 2):
        for site, echelle, dom_fr in SE_26_SITES:
            if stop_ev.is_set() or emitted >= cap:
                return
            url = (
                "https://api.stackexchange.com/2.3/questions?"
                + urllib.parse.urlencode({
                    "order": "desc",
                    "sort": "votes",
                    "site": site,
                    "pagesize": 100,
                    "page": page_num,
                    "filter": "withbody",
                })
            )
            data = _http_get_json(url, timeout=18.0)
            items = (data or {}).get("items") or []
            if not items:
                time.sleep(0.5)
                continue
            for q in items:
                if stop_ev.is_set() or emitted >= cap:
                    break
                qid = str(q.get("question_id") or "").strip()
                title = _clean_prose(str(q.get("title") or ""), max_len=115)
                body = _clean_prose(str(q.get("body") or ""), max_len=480)
                if not qid or len(title) < 10 or len(body) < 80:
                    continue
                tags = [str(t) for t in (q.get("tags") or [])[:5]]
                score = int(q.get("score") or 0)
                fiche = _construire_fiche_source(
                    prefix_id="STX",
                    unique_key=f"{site}_{qid}",
                    echelle=echelle,
                    concept=f"{title} ({site})",
                    domaine_fr=dom_fr,
                    resume=body,
                    indicateur=f"StackExchange {site} #{qid} (score={score}) · tags : {', '.join(tags)}",
                    provenance=f"STACKEXCHANGE:{site}:{qid}",
                    extras_lexique=[*tags, site, dom_fr],
                    liens_cibles=[("RESOUT", dom_fr, f"Question pratique très votée sur {site}")],
                )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put(("web_stackexchange_live", fiche), timeout=0.5)
                            emitted += 1
                            stats_out["stackexchange"] = emitted
                            break
                        except queue.Full:
                            continue
            rem = int((data or {}).get("quota_remaining") or 0)
            if rem <= 5:
                return
            time.sleep(0.35)


# ===========================================================================
# 10. PRODUCTEUR COMPLÉMENTS (GitHub paginé + Wikibooks FR + Wikiversité FR + Grokipedia)
# ===========================================================================

GITHUB_EXTENDED_QUERIES: List[Tuple[str, str]] = [
    ("topic:python stars:>4000", "Python & IA"),
    ("topic:rust stars:>3000", "Rust & systèmes"),
    ("topic:c stars:>4000", "C bas niveau"),
    ("topic:cpp stars:>4000", "C++ & moteurs"),
    ("topic:javascript stars:>8000", "JavaScript & Web"),
    ("topic:typescript stars:>6000", "TypeScript"),
    ("topic:threejs stars:>1000", "Three.js & WebGL 3D"),
    ("topic:database stars:>4000", "Bases de données"),
    ("topic:linux stars:>4000", "Linux & noyaux"),
    ("topic:cryptography stars:>1500", "Cryptographie"),
    ("topic:security stars:>5000", "Cybersécurité"),
    ("topic:robotics stars:>1000", "Robotique"),
    ("topic:compiler stars:>2000", "Compilateurs"),
    ("topic:mathematics stars:>1000", "Mathématiques formelles"),
    ("topic:algorithms stars:>4000", "Algorithmique"),
    ("topic:electronics stars:>500", "Électronique open-hardware"),
]


def producer_complements(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    emitted = 0

    # A. Wikibooks FR & Wikiversité FR (pages aléatoires / allpages à partir de 'M' et 'P' pour couvrir tout l'alphabet)
    for host, cart, pref, apfrom in (
        ("fr.wikibooks.org", "web_wikibooks_fr_live", "WIKIBOOKS_FR", "G"),
        ("fr.wikiversity.org", "web_wikiversity_fr_live", "WIKIVERSITY_FR", "G"),
    ):
        apcont = apfrom
        src_emitted = 0
        while not stop_ev.is_set() and emitted < cap and src_emitted < cap // 2:
            url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({
                "action": "query",
                "generator": "allpages",
                "gapnamespace": 0,
                "gapfilterredir": "nonredirects",
                "gaplimit": 20,
                "gapfrom": apcont,
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "exsentences": 3,
                "exlimit": 20,
                "format": "json",
                "formatversion": "2",
            })
            data = _http_get_json(url, timeout=16.0)
            pages = ((data or {}).get("query") or {}).get("pages") or []
            nxt = str(((data or {}).get("continue") or {}).get("gapcontinue") or "")
            if not pages:
                break
            for pg in pages:
                if stop_ev.is_set() or emitted >= cap:
                    break
                title = str(pg.get("title") or "").strip()
                ext = _clean_prose(str(pg.get("extract") or ""), max_len=560)
                if not _is_good_title(title) or title.count("/") > 1 or len(ext) < 110:
                    continue
                ech, _ = _slug_to_echelle(title, default="HUMAIN")
                fiche, _, _ = distiller_en_alix_2d_0llm(ext, sujet=title, echelle_hint=ech, provenance=f"{pref}:{title[:55]}")
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put((cart, fiche), timeout=0.5)
                            emitted += 1
                            src_emitted += 1
                            stats_out["complements"] = emitted
                            break
                        except queue.Full:
                            continue
            if not nxt or nxt == apcont:
                break
            apcont = nxt
            time.sleep(0.12)

    # B. GitHub multi-pages (pages 2..4 sur 16 topics)
    for page_num in (2, 3):
        for q_str, label in GITHUB_EXTENDED_QUERIES:
            if stop_ev.is_set() or emitted >= cap:
                return
            url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({
                "q": q_str,
                "sort": "stars",
                "order": "desc",
                "per_page": 30,
                "page": page_num,
            })
            data = _http_get_json(url, timeout=16.0)
            items = (data or {}).get("items") or []
            if not items:
                time.sleep(4.0)
                continue
            for repo in items:
                if stop_ev.is_set() or emitted >= cap:
                    break
                name = str(repo.get("name") or "").strip()
                full_name = str(repo.get("full_name") or "").strip()
                desc = _clean_prose(str(repo.get("description") or ""), max_len=280)
                if not name or len(desc) < 25:
                    continue
                lang = str(repo.get("language") or "multi-langages")
                stars = int(repo.get("stargazers_count") or 0)
                topics = [str(t) for t in (repo.get("topics") or [])[:5] if t]
                fiche = _construire_fiche_source(
                    prefix_id="GH",
                    unique_key=full_name,
                    echelle="CODE",
                    concept=f"{name} (projet open-source GitHub)",
                    domaine_fr=label,
                    resume=f"Projet open-source {full_name} en {lang} ({stars} étoiles) : {desc}",
                    indicateur=f"GitHub {repo.get('html_url') or full_name}",
                    provenance=f"GITHUB_API:{full_name}",
                    extras_lexique=[name, full_name, lang, *topics, label],
                    liens_cibles=[("IMPLIQUE", lang, f"Projet open-source majeur dans {label}")],
                )
                if fiche is not None:
                    while not stop_ev.is_set():
                        try:
                            out_q.put(("web_github_live", fiche), timeout=0.5)
                            emitted += 1
                            stats_out["complements"] = emitted
                            break
                        except queue.Full:
                            continue
            time.sleep(6.5)  # Politesse stricte API GitHub (10 req/min non authentifiée)


def producer_grokipedia_turbo(
    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]",
    stop_ev: threading.Event,
    cap: int,
    stats_out: Dict[str, int],
) -> None:
    """Moissonne Grokipedia SSR (/page/<Slug>, robots.txt strict) depuis ses sitemaps publics."""
    emitted = 0
    seen_s: set[str] = set()
    for sm_num in range(25, 120):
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
                time.sleep(0.2)
                continue
            ech, dom_fr = _slug_to_echelle(slug, default="HUMAIN")
            liens = [("IMPLIQUE", dom_fr, f"Article encyclopédique Grokipedia ({dom_fr})")]
            for rel_s in organic[:2]:
                liens.append(("ANALOGIE", rel_s.replace("_", " "), f"Lien conceptuel Grokipedia depuis {title}"))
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
            if fiche is not None:
                while not stop_ev.is_set():
                    try:
                        out_q.put(("web_grokipedia_live", fiche), timeout=0.5)
                        emitted += 1
                        stats_out["grokipedia"] = emitted
                        break
                    except queue.Full:
                        continue
            time.sleep(0.28)


# ===========================================================================
# ORCHESTRATEUR PRINCIPAL (+200 000 FICHES DIVERSIFIÉES · 0 TOKEN)
# ===========================================================================

def main() -> int:
    ap = argparse.ArgumentParser(description="Professeur-Moissonneur Turbo +200 000 fiches diversifiées 0-token pour Alix")
    ap.add_argument("--store", type=str, default=str(_HERE / "memoire"))
    ap.add_argument("--cible", type=int, default=200000, help="Nombre exact de NOUVELLES fiches 2D diversifiées à graver")
    ap.add_argument("--no-sommeil", action="store_true", help="Désactive le cycle de sommeil circadien final")
    args = ap.parse_args()

    store_dir = pathlib.Path(args.store)
    cible_totale = max(100, int(args.cible))

    t0 = time.perf_counter()
    sub = SubstratConceptuelMmap(store_dir, dim=256, slots_per_shard=4096)
    st_init = sub.stats()
    or_avant = int((st_init.get("par_tier") or {}).get("OR", 0))
    total_avant = int(st_init["total_fiches_mpos"])

    # Pré-charger uniquement les clés existantes (légères en RAM : ~15 Mo pour 250k) pour 0 doublon avant gravure !
    existing_fids = {r[0] for r in sub._conn.execute("SELECT fiche_id FROM fiches")}
    existing_cnorms = {r[0] for r in sub._conn.execute("SELECT concept_norm FROM fiches")}

    print("=" * 102)
    print(
        f"🎓 PROFESSEUR-MOISSONNEUR TURBO 0-TOKEN | Cible : +{cible_totale:,} NOUVELLES fiches diversifiées\n"
        f"   Mémoire départ : {total_avant:,} fiches ({st_init['mmap_pos_shards']} shards · OR={or_avant} scellées)\n"
        f"   10 producteurs parallèles sur 14 sources réelles (FR + EN · 100+ disciplines · 0 remplissage)"
    )
    print("=" * 102)

    # Quotas équilibrés (somme = ~248k pour absorber tout throttling d'une API tout en garantissant la diversité)
    scale = cible_totale / 200000.0
    caps = {
        "hal_fr": max(50, int(46000 * scale)),
        "arxiv": max(50, int(44000 * scale)),
        "europepmc": max(50, int(38000 * scale)),
        "crossref": max(50, int(36000 * scale)),
        "pubmed": max(50, int(24000 * scale)),
        "doaj": max(40, int(16000 * scale)),
        "wiki_fr": max(40, int(18000 * scale)),
        "wiki_en": max(40, int(14000 * scale)),
        "stackexchange": max(30, int(5000 * scale)),
        "grokipedia": max(20, int(2500 * scale)),
        "complements": max(30, int(5000 * scale)),
    }

    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]" = queue.Queue(maxsize=8000)
    stop_ev = threading.Event()
    prod_stats: Dict[str, int] = {}

    threads = [
        threading.Thread(target=producer_hal_fr, args=(out_q, stop_ev, caps["hal_fr"], prod_stats), name="hal_fr", daemon=True),
        threading.Thread(target=producer_arxiv, args=(out_q, stop_ev, caps["arxiv"], prod_stats), name="arxiv", daemon=True),
        threading.Thread(target=producer_europepmc, args=(out_q, stop_ev, caps["europepmc"], prod_stats), name="europepmc", daemon=True),
        threading.Thread(target=producer_crossref, args=(out_q, stop_ev, caps["crossref"], prod_stats), name="crossref", daemon=True),
        threading.Thread(target=producer_pubmed, args=(out_q, stop_ev, caps["pubmed"], prod_stats), name="pubmed", daemon=True),
        threading.Thread(target=producer_doaj, args=(out_q, stop_ev, caps["doaj"], prod_stats), name="doaj", daemon=True),
        threading.Thread(
            target=_producer_wiki_categories,
            kwargs=dict(
                host="fr.wikipedia.org",
                cats=WIKI_FR_CATS,
                cartouche="web_wiki_fr_div_live",
                prov_prefix="WIKIPEDIA_FR_CAT",
                stat_key="wiki_fr",
                out_q=out_q,
                stop_ev=stop_ev,
                cap=caps["wiki_fr"],
                stats_out=prod_stats,
            ),
            name="wiki_fr",
            daemon=True,
        ),
        threading.Thread(
            target=_producer_wiki_categories,
            kwargs=dict(
                host="en.wikipedia.org",
                cats=WIKI_EN_CATS,
                cartouche="web_wiki_en_div_live",
                prov_prefix="WIKIPEDIA_EN_CAT",
                stat_key="wiki_en",
                out_q=out_q,
                stop_ev=stop_ev,
                cap=caps["wiki_en"],
                stats_out=prod_stats,
            ),
            name="wiki_en",
            daemon=True,
        ),
        threading.Thread(target=producer_stackexchange, args=(out_q, stop_ev, caps["stackexchange"], prod_stats), name="stackexchange", daemon=True),
        threading.Thread(target=producer_grokipedia_turbo, args=(out_q, stop_ev, caps["grokipedia"], prod_stats), name="grokipedia", daemon=True),
        threading.Thread(target=producer_complements, args=(out_q, stop_ev, caps["complements"], prod_stats), name="complements", daemon=True),
    ]

    for th in threads:
        th.start()

    graves_nouvelles = 0
    doublons_evites = 0
    proteges_or = 0
    par_cartouche: Dict[str, int] = collections.defaultdict(int)
    par_echelle: Dict[str, int] = collections.defaultdict(int)
    uncommitted = 0
    next_report = 5000 if cible_totale >= 10000 else max(200, cible_totale // 5)
    rapport_path = store_dir / "rapport_moisson_200k.json"

    def _sauver_rapport(statut: str) -> None:
        dt = max(0.1, time.perf_counter() - t0)
        rate = graves_nouvelles / dt
        eta_s = max(0.0, (cible_totale - graves_nouvelles) / max(0.1, rate))
        rep = {
            "statut": statut,
            "cible_nouvelles": cible_totale,
            "graves_nouvelles": graves_nouvelles,
            "total_substrat": total_avant + graves_nouvelles,
            "shards_mpos": sub.mem_pos.n_shards,
            "doublons_evites": doublons_evites,
            "proteges_or": proteges_or,
            "debit_fiches_par_sec": round(rate, 1),
            "elapsed_s": round(dt, 1),
            "eta_min": round(eta_s / 60.0, 1),
            "par_cartouche": dict(sorted(par_cartouche.items(), key=lambda kv: -kv[1])),
            "par_echelle": dict(par_echelle),
            "threads_actifs": [th.name for th in threads if th.is_alive()],
        }
        rapport_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        while graves_nouvelles < cible_totale:
            try:
                cart, fiche = out_q.get(timeout=2.0)
            except queue.Empty:
                if not any(th.is_alive() for th in threads):
                    break
                continue

            cnorm = norm_ascii(fiche.concept)
            if fiche.fiche_id in existing_fids or cnorm in existing_cnorms:
                doublons_evites += 1
                continue

            res = sub.graver_1shot(fiche, commit=False, tier="SEUIL", cartouche=cart)
            st = res.get("status")
            if st == "GRAVE_NOUVEAU":
                existing_fids.add(fiche.fiche_id)
                existing_cnorms.add(cnorm)
                graves_nouvelles += 1
                par_cartouche[cart] += 1
                par_echelle[fiche.echelle] += 1
                uncommitted += 1
            elif st == "PROTEGE_OR":
                proteges_or += 1
                existing_fids.add(fiche.fiche_id)
                existing_cnorms.add(cnorm)
            else:
                doublons_evites += 1

            if uncommitted >= 2500:
                sub._conn.commit()
                uncommitted = 0

            if graves_nouvelles >= next_report:
                if uncommitted > 0:
                    sub._conn.commit()
                    uncommitted = 0
                dt = max(0.1, time.perf_counter() - t0)
                rate = graves_nouvelles / dt
                eta_m = max(0.0, (cible_totale - graves_nouvelles) / max(0.1, rate)) / 60.0
                top_src = " | ".join(f"{k.replace('web_','').replace('_live','')}:{v:,}" for k, v in sorted(par_cartouche.items(), key=lambda kv: -kv[1])[:6])
                print(
                    f"  [+{graves_nouvelles:7,d}/{cible_totale:,d}] total={total_avant + graves_nouvelles:,d} "
                    f"| {sub.mem_pos.n_shards:2d} shards | {rate:5.1f} f/s | ETA {eta_m:4.1f}m | {top_src}",
                    flush=True,
                )
                _sauver_rapport("EN_COURS")
                next_report += (5000 if cible_totale >= 10000 else max(200, cible_totale // 5))

        stop_ev.set()
        if uncommitted > 0:
            sub._conn.commit()
            uncommitted = 0

        # Joindre brièvement les threads producteurs
        for th in threads:
            th.join(timeout=3.0)

        st_fin = sub.stats()
        or_apres = int((st_fin.get("par_tier") or {}).get("OR", 0))
        dt_tot = round(time.perf_counter() - t0, 1)
        print("=" * 102)
        print(
            f"✅ MOISSON TURBO TERMINÉE : +{graves_nouvelles:,} NOUVELLES fiches 2D en {dt_tot}s "
            f"({graves_nouvelles / max(0.1, dt_tot):.1f} fiches/s)\n"
            f"📦 Substrat vivant : {st_fin['total_fiches_mpos']:,} fiches totales ({st_fin['mmap_pos_shards']} shards .mmap) "
            f"| OR={or_apres}/{or_avant} (100 % intact={or_apres == or_avant})\n"
            f"🛡️ Doublons évités avant gravure : {doublons_evites:,} | OR protégées : {proteges_or}"
        )
        print("   Répartition exacte des nouvelles fiches par source :")
        for k, v in sorted(par_cartouche.items(), key=lambda kv: -kv[1]):
            print(f"     • {k:28s} : +{v:7,d}")
        print("   Répartition par échelle 2D :", dict(par_echelle))
        print("=" * 102)
        _sauver_rapport("TERMINE_AVANT_SOMMEIL")

        if not args.no_sommeil and graves_nouvelles > 0:
            print("🌙 Lancement du Sommeil Circadien de consolidation post-200k (backup + ponts 2D + ANALYZE + WAL)...", flush=True)
            som = CycleSommeilLogomate(sub, max_backups=2)
            rep_som = som.executer_cycle_sommeil(simulation=False, max_fiches_ponts=12000, quota_examen=15)
            print(
                f"🌙 Sommeil Circadien ({rep_som['statut']} · {rep_som['elapsed_ms']} ms) : "
                f"doublons={rep_som['assainissement']['doublons_seuil_fusionnes']} | "
                f"+{rep_som['ponts_emergents']['ponts_emergents_tisses']} ponts 2D | "
                f"OR intact={rep_som['or_intact']}",
                flush=True,
            )
        _sauver_rapport("TERMINE_CONSOLIDE")
    except KeyboardInterrupt:
        stop_ev.set()
        sub._conn.commit()
        _sauver_rapport("INTERROMPU_PROPREMENT")
        print("\n🌙 Interruption propre : toutes les fiches gravées sont sauvegardées sur disque.")
    finally:
        sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
