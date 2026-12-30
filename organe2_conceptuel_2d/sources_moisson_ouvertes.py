#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Connecteurs Multi-Sources Ouvertes 0-Token pour le Moissonneur d'Alix (`sources_moisson_ouvertes.py`).

100 % ZÉRO TOKEN · 0 LLM · 0 GPU · 100 % STDLIB PYTHON · POLI & CONFORME ROBOTS.TXT · PROTECTION OR STRICTE.

Diversifie massivement le savoir vivant d'Alix (`tier="SEUIL"`, provenance explicite par cartouche) avec
9 sources scientifiques, encyclopédiques, philosophiques et techniques vérifiées en direct :
  1. `arxiv`          — Prépublications scientifiques mondiales (Atom XML : IA, quantique, physique, maths, bio, éco)
  2. `grokipedia`     — Encyclopédie SSR publique `grokipedia.com/page/<Slug>` (strictement conforme robots.txt)
  3. `hal_fr`         — Archive ouverte francophone HAL (~900 000 articles scientifiques en français natif + résumés)
  4. `europepmc`      — Littérature biomédicale, neurosciences, génétique & santé libre accès (~7,5 M d'articles)
  5. `wikiversity_fr` — Cours universitaires structurés en français (MediaWiki API)
  6. `wikibooks_fr`   — Manuels & guides pratiques en français (MediaWiki API)
  7. `sep_plato`      — Stanford Encyclopedia of Philosophy (épistémologie, logique, conscience, physique, éthique)
  8. `mdn_fr`         — MDN Web Docs en français (JavaScript, WebGL, HTTP, sécurité web, APIs modernes)
  9. `openalex`       — Graphe scientifique mondial multidisciplinaire (reconstruction `abstract_inverted_index`)

Chaque connecteur :
  - distille 0-LLM en `FicheConcept2D` valide (CDDI + liens horizontaux + champ lexical bilingue FR/EN),
  - grave en `tier="SEUIL"` avec cartouche dédiée (`web_<source>_live`) sans jamais toucher aux Cartouches `OR`,
  - maintient son curseur résumable dans `cursor` (0 doublon sur reprise, progression continue en mode `--infini`).
"""

from __future__ import annotations

import hashlib
import html as _html
import json
import os
import pathlib
import re
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
import sys
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal, norm_ascii
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from mmap_conceptuel_2d import SubstratConceptuelMmap

UA = "AlixLogomate/2.1 (Sovereign 0-token Research Harvester; mailto:christianduguay37@gmail.com)"
_SSL_CTX = ssl.create_default_context()

NOUVELLES_SOURCES: Tuple[str, ...] = (
    "arxiv",
    "grokipedia",
    "hal_fr",
    "europepmc",
    "wikiversity_fr",
    "wikibooks_fr",
    "sep_plato",
    "mdn_fr",
    "openalex",
)

# ---------------------------------------------------------------------------
# Utilitaires HTTP & nettoyage texte 0-LLM
# ---------------------------------------------------------------------------

_STOPWORDS_MIX = frozenset({
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has", "been",
    "into", "their", "which", "these", "those", "such", "also", "more", "than", "over", "under",
    "between", "through", "using", "used", "based", "study", "paper", "results", "method", "methods",
    "model", "models", "approach", "analysis", "system", "systems", "however", "within", "both",
    "les", "des", "une", "dans", "pour", "avec", "par", "sur", "est", "sont", "qui", "que", "aux",
    "cette", "cet", "ces", "plus", "moins", "entre", "vers", "comme", "mais", "donc", "ainsi",
    "nous", "vous", "ils", "elles", "leur", "leurs", "etude", "article", "travail", "analyse",
})

_MD_LINK_RE = re.compile(r"\[([^\[\]]{1,120})\]\((/[^()\r\n]{1,140})\)")
_CITE_BRACKET_RE = re.compile(r"\[\s*\d+(?:\s*[,;\-–]\s*\d+)*\s*\]")
_LATEX_CMD_RE = re.compile(r"\\[a-zA-Z]+\*?\{([^{}]{0,80})\}")
_BAD_WIKI_TITLE_RE = re.compile(
    r"^(?:Liste d[e']|Chronologie |Portail:|Catégorie:|Modèle:|Wikipédia:|Wikiversité:|Wikilivres:|"
    r"Aide:|Fichier:|Discussion:|Faculté:|Département:|Projet:|Annexe:|Index )",
    re.I,
)


def _http_get_text(
    url: str,
    timeout: float = 15.0,
    retries: int = 3,
    accept: str = "*/*",
    max_bytes: int = 2_500_000,
) -> Optional[str]:
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
            with urllib.request.urlopen(req, timeout=timeout, context=_SSL_CTX) as resp:
                raw = resp.read(max_bytes)
                return raw.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                wait_s = min(10.0, float(e.headers.get("Retry-After") or (2.0 * (attempt + 1))))
                time.sleep(wait_s)
            elif e.code == 403:
                return None
            elif e.code >= 500:
                time.sleep(1.5 * (attempt + 1))
            else:
                return None
        except Exception:
            time.sleep(1.0 * (attempt + 1))
    return None


def _http_get_json(url: str, timeout: float = 15.0, retries: int = 3, max_bytes: int = 3_500_000) -> Optional[Any]:
    txt = _http_get_text(url, timeout=timeout, retries=retries, accept="application/json", max_bytes=max_bytes)
    if not txt:
        return None
    try:
        return json.loads(txt)
    except Exception:
        return None


def _clean_prose(txt: str, max_len: int = 560) -> str:
    """Nettoie proprement HTML, entités, renvois [1], LaTeX simple et espaces multiples."""
    if not txt:
        return ""
    s = _html.unescape(str(txt))
    s = re.sub(r"<[^>]+>", " ", s)
    s = _MD_LINK_RE.sub(r"\1", s)
    s = _CITE_BRACKET_RE.sub("", s)
    for _ in range(2):
        s = _LATEX_CMD_RE.sub(r"\1", s)
    s = s.replace("$", "").replace("{", "").replace("}", "")
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        cut = s[:max_len]
        last_dot = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
        s = (cut[: last_dot + 1] if last_dot > max_len // 2 else cut.rstrip() + "…")
    return s


def _extraire_mots_cles(texte: str, extras: Sequence[str] = (), max_terms: int = 12) -> List[str]:
    """Extrait des termes saillants propres pour le champ lexical (dédupliqués ASCII)."""
    seen: set[str] = set()
    out: List[str] = []

    def _add(term: str) -> None:
        t = re.sub(r"\s+", " ", str(term or "")).strip(" .,;:()[]{}\"'")
        tn = norm_ascii(t)
        if not t or len(tn) < 3 or len(t) > 64 or tn in seen or tn in _STOPWORDS_MIX:
            return
        if tn.isdigit():
            return
        seen.add(tn)
        out.append(t)

    for ex in extras:
        _add(ex)
    for tok in re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ0-9\-']{3,32}", texte or ""):
        if len(out) >= max_terms:
            break
        _add(tok)
    return out[:max_terms]


def _split_phrases(texte: str) -> List[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", texte or "") if len(p.strip()) >= 25]
    return parts if parts else ([texte.strip()] if texte and len(texte.strip()) >= 25 else [])


def _construire_fiche_source(
    *,
    prefix_id: str,
    unique_key: str,
    echelle: str,
    concept: str,
    domaine_fr: str,
    resume: str,
    indicateur: str,
    provenance: str,
    extras_lexique: Sequence[str] = (),
    liens_cibles: Sequence[Tuple[str, str, str]] = (),
) -> Optional[FicheConcept2D]:
    """Construit une `FicheConcept2D` dense, propre et 100 % valide (0-LLM)."""
    concept_clean = _clean_prose(concept, max_len=115).strip(" .:-")
    resume_clean = _clean_prose(resume, max_len=560)
    if len(concept_clean) < 3 or len(resume_clean) < 60:
        return None

    phrases = _split_phrases(resume_clean)
    dim_txt = phrases[0][:300]
    det_txt = (" ".join(phrases[1:3])[:300] if len(phrases) > 1 else f"Domaine {domaine_fr} : {resume_clean[:220]}")
    ind_txt = _clean_prose(indicateur, max_len=240) or f"Source ouverte vérifiée : {provenance}"

    fid = f"{prefix_id}_" + hashlib.sha256(f"{echelle}|{norm_ascii(unique_key)}".encode("utf-8")).hexdigest()[:12]
    cl = _extraire_mots_cles(
        f"{concept_clean} {resume_clean}",
        extras=[concept_clean, domaine_fr, *extras_lexique],
        max_terms=12,
    )

    horiz: List[LienHorizontal] = []
    seen_cibles: set[str] = set()
    for rel, cib, det in liens_cibles:
        c = _clean_prose(cib, max_len=64)
        cn = norm_ascii(c)
        if c and cn and cn not in seen_cibles and cn != norm_ascii(concept_clean):
            seen_cibles.add(cn)
            horiz.append(LienHorizontal(relation=rel, cible=c, detail=_clean_prose(det, max_len=140)))
    if not horiz:
        horiz.append(
            LienHorizontal(
                relation="IMPLIQUE",
                cible=domaine_fr,
                detail=f"{concept_clean} s'inscrit dans le champ {domaine_fr}",
            )
        )

    fiche = FicheConcept2D(
        fiche_id=fid,
        echelle=echelle,
        contexte="EXPLICATION",
        stockage="DURABLE",
        concept=concept_clean,
        champ_lexical=cl,
        vertical=AxeVerticalCDDI(
            dimensions=[dim_txt],
            determinants=[det_txt],
            indicateurs=[ind_txt],
        ),
        horizontal=horiz[:4],
        brules=[],
        validations_reelles=1,
        provenance=provenance[:120],
    )
    ok, _ = fiche.validate()
    return fiche if ok else None


def _graver_fiche_seuil(
    sub: SubstratConceptuelMmap,
    fiche: Optional[FicheConcept2D],
    cartouche: str,
    exemples: List[str],
    counters: Dict[str, int],
) -> None:
    if fiche is None:
        counters["ignores"] += 1
        return
    r = sub.graver_1shot(fiche, commit=False, tier="SEUIL", cartouche=cartouche)
    st = r.get("status")
    if st in ("GRAVE_NOUVEAU", "FUSIONNE_ENRICHI"):
        counters["graves"] += 1
        if len(exemples) < 8:
            exemples.append(f"{fiche.concept} ({fiche.echelle})")
    elif st == "PROTEGE_OR":
        counters["proteges_or"] += 1
    else:
        counters["ignores"] += 1


# ---------------------------------------------------------------------------
# 1. arXiv (Atom XML officiel — 14 disciplines scientifiques majeures)
# ---------------------------------------------------------------------------

ARXIV_CATEGORIES: List[Tuple[str, str, str]] = [
    ("quant-ph", "PHYSIQUE", "Physique quantique"),
    ("cs.AI", "CODE", "Intelligence artificielle"),
    ("cs.LG", "CODE", "Apprentissage automatique"),
    ("cs.CR", "CODE", "Cryptographie et sécurité"),
    ("cs.RO", "MATERIEL", "Robotique"),
    ("physics.gen-ph", "PHYSIQUE", "Physique fondamentale"),
    ("astro-ph", "PHYSIQUE", "Astrophysique et cosmologie"),
    ("cond-mat", "PHYSIQUE", "Physique de la matière condensée"),
    ("math.OC", "CODE", "Optimisation et contrôle mathématique"),
    ("math.LO", "CODE", "Logique mathématique"),
    ("q-bio.NC", "HUMAIN", "Neurosciences et cognition"),
    ("q-bio.GN", "HUMAIN", "Génomique et biologie quantitative"),
    ("econ.TH", "MACRO", "Théorie économique"),
    ("stat.ML", "CODE", "Statistiques et modélisation"),
]


def moissonner_arxiv(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 40,
    verbose: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_arx = cursor.setdefault("arxiv", {"seen": [], "cat_idx": 0, "offsets": {}, "total_graves": 0})
    seen = set(c_arx.get("seen") or [])
    offsets: Dict[str, int] = dict(c_arx.get("offsets") or {})
    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": "arxiv", **counters, "exemples": [], "elapsed_s": 0.0}

    start_idx = int(c_arx.get("cat_idx", 0))
    ns = {"a": "http://www.w3.org/2005/Atom"}
    par_cat = max(4, (cible // max(1, min(len(ARXIV_CATEGORIES), cible))) + 2)

    for step in range(len(ARXIV_CATEGORIES)):
        if counters["graves"] >= cible:
            break
        idx = (start_idx + step) % len(ARXIV_CATEGORIES)
        cat, echelle, dom_fr = ARXIV_CATEGORIES[idx]
        start_off = int(offsets.get(cat, 0))
        want = min(25, max(par_cat, cible - counters["graves"] + 4))
        url = (
            "https://export.arxiv.org/api/query?"
            + urllib.parse.urlencode({
                "search_query": f"cat:{cat}",
                "start": start_off,
                "max_results": want,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            })
        )
        xml_txt = _http_get_text(url, timeout=18.0, accept="application/atom+xml")
        if not xml_txt:
            continue

        try:
            root = ET.fromstring(xml_txt)
        except Exception:
            continue

        entries = root.findall("a:entry", ns)
        cat_graves = 0
        for e in entries:
            if counters["graves"] >= cible:
                break
            raw_id = (e.findtext("a:id", "", ns) or "").strip()
            short_id = raw_id.rsplit("/", 1)[-1]
            if not short_id or short_id in seen:
                continue
            seen.add(short_id)

            title = (e.findtext("a:title", "", ns) or "").strip()
            summary = (e.findtext("a:summary", "", ns) or "").strip()
            published = (e.findtext("a:published", "", ns) or "")[:10]
            authors = [a.findtext("a:name", "", ns) or "" for a in e.findall("a:author", ns)][:3]
            cats = [c.attrib.get("term", "") for c in e.findall("a:category", ns) if c.attrib.get("term")][:4]

            fiche = _construire_fiche_source(
                prefix_id="ARX",
                unique_key=short_id,
                echelle=echelle,
                concept=title,
                domaine_fr=dom_fr,
                resume=summary,
                indicateur=f"arXiv {short_id} ({published}) · catégories {', '.join(cats)} · auteurs : {', '.join(authors)}",
                provenance=f"ARXIV:{short_id}",
                extras_lexique=[cat, *cats, "arXiv", dom_fr],
                liens_cibles=[
                    ("IMPLIQUE", dom_fr, f"Prépublication arXiv {cat} portant sur {title[:80]}"),
                ],
            )
            before = counters["graves"]
            _graver_fiche_seuil(sub, fiche, "web_arxiv_live", exemples, counters)
            if counters["graves"] > before:
                cat_graves += 1

        offsets[cat] = start_off + len(entries)
        c_arx["cat_idx"] = (idx + 1) % len(ARXIV_CATEGORIES)
        sub._conn.commit()
        if verbose and cat_graves > 0:
            print(f"  [arXiv · {cat:14s}] +{cat_graves:3d} articles 2D ({dom_fr}) | cumul={counters['graves']}/{cible}")
        time.sleep(0.55)

    c_arx["seen"] = sorted(seen)[-50000:]
    c_arx["offsets"] = offsets
    c_arx["total_graves"] = int(c_arx.get("total_graves", 0)) + counters["graves"]
    return {"source": "arxiv", **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


# ---------------------------------------------------------------------------
# 2. Grokipedia (SSR public `/page/<Slug>` — strictement conforme robots.txt)
# ---------------------------------------------------------------------------

GROKIPEDIA_SEEDS: List[Tuple[str, str, str]] = [
    ("Quantum_mechanics", "PHYSIQUE", "Physique quantique"),
    ("General_relativity", "PHYSIQUE", "Relativité générale"),
    ("Thermodynamics", "PHYSIQUE", "Thermodynamique"),
    ("Electromagnetism", "PHYSIQUE", "Électromagnétisme"),
    ("Entropy", "PHYSIQUE", "Entropie et physique statistique"),
    ("Nuclear_fusion", "PHYSIQUE", "Fusion nucléaire"),
    ("Superconductivity", "PHYSIQUE", "Supraconductivité"),
    ("Dark_matter", "PHYSIQUE", "Cosmologie"),
    ("Black_hole", "PHYSIQUE", "Astrophysique"),
    ("Standard_Model", "PHYSIQUE", "Physique des particules"),
    ("Chaos_theory", "PHYSIQUE", "Systèmes dynamiques"),
    ("Information_theory", "CODE", "Théorie de l'information"),
    ("Algorithm", "CODE", "Algorithmique"),
    ("Cryptography", "CODE", "Cryptographie"),
    ("Compiler", "CODE", "Compilation et langages"),
    ("Operating_system", "CODE", "Systèmes d'exploitation"),
    ("Computer_architecture", "MATERIEL", "Architecture matérielle"),
    ("Semiconductor", "MATERIEL", "Semi-conducteurs"),
    ("Quantum_computing", "CODE", "Calcul quantique"),
    ("Artificial_intelligence", "CODE", "Intelligence artificielle"),
    ("Distributed_computing", "CODE", "Systèmes distribués"),
    ("Graph_theory", "CODE", "Théorie des graphes"),
    ("Game_theory", "MACRO", "Théorie des jeux"),
    ("Cybernetics", "CODE", "Cybernétique et contrôle"),
    ("Robotics", "MATERIEL", "Robotique"),
    ("Neuroscience", "HUMAIN", "Neurosciences"),
    ("Consciousness", "HUMAIN", "Conscience et philosophie de l'esprit"),
    ("Circadian_rhythm", "HUMAIN", "Rythme circadien et biologie"),
    ("Epigenetics", "HUMAIN", "Épigénétique"),
    ("CRISPR", "HUMAIN", "Génétique et biotechnologie"),
    ("Immune_system", "HUMAIN", "Immunologie"),
    ("Evolution", "HUMAIN", "Biologie évolutive"),
    ("Photosynthesis", "PHYSIQUE", "Biochimie"),
    ("Organic_chemistry", "PHYSIQUE", "Chimie organique"),
    ("Materials_science", "MATERIEL", "Science des matériaux"),
    ("Aerospace_engineering", "MATERIEL", "Aérospatiale"),
    ("Renewable_energy", "MATERIEL", "Énergie renouvelable"),
    ("Epistemology", "HUMAIN", "Épistémologie"),
    ("Scientific_method", "HUMAIN", "Méthode scientifique"),
    ("Stoicism", "HUMAIN", "Philosophie"),
    ("Bayesian_inference", "CODE", "Statistiques bayésiennes"),
    ("Calculus", "CODE", "Analyse mathématique"),
    ("Linear_algebra", "CODE", "Algèbre linéaire"),
    ("Topology", "CODE", "Topologie"),
    ("Number_theory", "CODE", "Théorie des nombres"),
    ("Macroeconomics", "MACRO", "Macroéconomie"),
    ("Monetary_policy", "MACRO", "Politique monétaire"),
    ("Geopolitics", "MACRO", "Géopolitique"),
    ("International_law", "MACRO", "Droit international"),
    ("Supply_chain", "MACRO", "Logistique et chaînes d'approvisionnement"),
    ("History_of_science", "MACRO", "Histoire des sciences"),
    ("Renaissance", "MACRO", "Histoire"),
    ("Industrial_Revolution", "MACRO", "Histoire économique"),
    ("Architecture", "MATERIEL", "Architecture"),
    ("Acoustics", "PHYSIQUE", "Acoustique"),
    ("Optics", "PHYSIQUE", "Optique"),
    ("Fluid_dynamics", "PHYSIQUE", "Mécanique des fluides"),
    ("Plate_tectonics", "PHYSIQUE", "Géologie"),
    ("Climate_change", "MACRO", "Climatologie"),
    ("Ecology", "HUMAIN", "Écologie"),
]


def _slug_to_echelle(slug: str, default: str = "HUMAIN") -> Tuple[str, str]:
    low = norm_ascii(slug.replace("_", " "))
    if any(k in low for k in ("quantum", "physic", "relativ", "thermo", "atom", "photon", "laser", "nuclear", "chem", "astro", "planet", "gravity", "optic", "fluid", "energy")):
        return "PHYSIQUE", "Sciences physiques"
    if any(k in low for k in ("algorithm", "comput", "crypt", "program", "software", "math", "logic", "graph", "algebra", "topolog", "calculus", "network", "database", "protocol", "ai", "cyber")):
        return "CODE", "Informatique et mathématiques"
    if any(k in low for k in ("robot", "semiconductor", "engine", "circuit", "material", "hardware", "aerospace", "battery", "reactor", "chip", "sensor")):
        return "MATERIEL", "Ingénierie et matériel"
    if any(k in low for k in ("econom", "politic", "history", "law", "war", "empire", "market", "finance", "geopolit", "society", "climate", "trade")):
        return "MACRO", "Histoire, économie et société"
    return default, "Encyclopédie générale"


def _parse_grokipedia_html(html_txt: str) -> Tuple[str, str, List[str]]:
    """Extrait (titre, synthèse propre, slugs liés organiques) depuis une page `/page/<Slug>` Grokipedia."""
    title = ""
    m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html_txt, re.I | re.S)
    if m_h1:
        title = _clean_prose(m_h1.group(1), max_len=115)
    if not title:
        m_t = re.search(r"<title[^>]*>(.*?)</title>", html_txt, re.I | re.S)
        if m_t:
            title = re.sub(r"\s*[—\-|]\s*Grokipedia.*$", "", _clean_prose(m_t.group(1), 120), flags=re.I).strip()

    # Extraire l'article principal en retirant styles/scripts/exposants de notes
    m_art = re.search(r"<article[^>]*>(.*?)</article>", html_txt, re.I | re.S)
    scope = m_art.group(1) if m_art else html_txt
    scope_clean = re.sub(
        r"<(style|script|sup|svg|button|nav|header|footer)[^>]*>.*?</\1>",
        " ",
        scope,
        flags=re.I | re.S,
    )

    paras: List[str] = []
    organic_slugs: List[str] = []
    seen_s: set[str] = set()

    for raw_span in re.findall(r'<span[^>]*class="[^"]*mb-4[^"]*"[^>]*>(.*?)</span>', scope_clean, re.I | re.S)[:8]:
        # Récolter les liens wiki internes `[Label](/Target)` avant nettoyage
        for _lbl, target in _MD_LINK_RE.findall(raw_span):
            t_clean = urllib.parse.unquote(target.lstrip("/")).strip()
            if t_clean.startswith("page/"):
                t_clean = t_clean[5:]
            slug_cand = re.sub(r"\s+", "_", t_clean)
            if (
                3 <= len(slug_cand) <= 64
                and re.match(r"^[A-Za-z][A-Za-z0-9_\-()]+$", slug_cand)
                and slug_cand not in seen_s
                and not slug_cand.lower().startswith(("api", "http", "file", "category"))
            ):
                seen_s.add(slug_cand)
                organic_slugs.append(slug_cand)
        txt = _clean_prose(raw_span, max_len=360)
        if len(txt) >= 70:
            paras.append(txt)
        if sum(len(p) for p in paras) >= 540:
            break

    # Fallback JSON-LD / meta description si la structure change
    if not paras:
        m_desc = re.search(r'<meta\s+name="description"\s+content="([^"]{60,})"', html_txt, re.I)
        if m_desc:
            paras.append(_clean_prose(m_desc.group(1), max_len=520))

    return title, " ".join(paras)[:580], organic_slugs[:12]


def _charger_slugs_sitemap_grokipedia(sitemap_num: int, limit: int = 80) -> List[str]:
    """Charge un lot propre de slugs depuis le sitemap officiel public (déclaré dans robots.txt)."""
    url = f"https://assets.grokipedia.com/sitemap/sitemap-{sitemap_num:05d}.xml"
    xml_txt = _http_get_text(url, timeout=15.0, max_bytes=350_000)
    if not xml_txt:
        return []
    out: List[str] = []
    for raw_url in re.findall(r"<loc>(https://grokipedia\.com/page/[^<]+)</loc>", xml_txt):
        slug = urllib.parse.unquote(raw_url.rsplit("/page/", 1)[-1]).strip()
        if (
            4 <= len(slug) <= 60
            and re.match(r"^[A-Za-z][A-Za-z0-9_\-]+$", slug)
            and not any(bad in slug.lower() for bad in ("album", "song", "episode", "season", "discography", "list_of"))
        ):
            out.append(slug)
            if len(out) >= limit:
                break
    return out


def moissonner_grokipedia(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 30,
    verbose: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_grk = cursor.setdefault("grokipedia", {"seen": [], "queue": [], "sitemap_idx": 10, "total_graves": 0})
    seen = set(c_grk.get("seen") or [])
    queue: List[List[str]] = list(c_grk.get("queue") or [])

    # Initialiser la file avec les graines encyclopédiques curatées non vues
    existing_q = {item[0] for item in queue if item}
    for slug, ech, dom in GROKIPEDIA_SEEDS:
        if slug not in seen and slug not in existing_q:
            queue.append([slug, ech, dom])
            existing_q.add(slug)

    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": "grokipedia", **counters, "exemples": [], "elapsed_s": 0.0}

    # Si la file est vide (mode infini longue durée), alimenter depuis le sitemap officiel public
    if len(queue) < cible:
        sm_idx = int(c_grk.get("sitemap_idx", 10))
        extra_slugs = _charger_slugs_sitemap_grokipedia(sm_idx, limit=max(40, cible * 2))
        c_grk["sitemap_idx"] = sm_idx + 1
        for sl in extra_slugs:
            if sl not in seen and sl not in existing_q:
                ech, dom = _slug_to_echelle(sl)
                queue.append([sl, ech, dom])
                existing_q.add(sl)

    attempts = 0
    max_attempts = cible * 2 + 10
    while queue and counters["graves"] < cible and attempts < max_attempts:
        slug, echelle, dom_fr = queue.pop(0)
        if slug in seen:
            continue
        seen.add(slug)
        attempts += 1

        # Conformité stricte robots.txt : UNIQUEMENT /page/<Slug> (jamais /api/)
        url = f"https://grokipedia.com/page/{urllib.parse.quote(slug, safe='_()%-')}"
        page_html = _http_get_text(url, timeout=15.0, accept="text/html", max_bytes=900_000)
        if not page_html:
            time.sleep(0.35)
            continue

        title, resume, organic = _parse_grokipedia_html(page_html)
        for next_slug in organic:
            if next_slug not in seen and next_slug not in existing_q and len(queue) < 4000:
                n_ech, n_dom = _slug_to_echelle(next_slug, default=echelle)
                queue.append([next_slug, n_ech, n_dom])
                existing_q.add(next_slug)

        if not title or len(resume) < 80:
            counters["ignores"] += 1
            time.sleep(0.3)
            continue

        liens = [("IMPLIQUE", dom_fr, f"Article Grokipedia dans le domaine {dom_fr}")]
        for rel_slug in organic[:2]:
            liens.append(("ANALOGIE", rel_slug.replace("_", " "), f"Concept relié directement dans Grokipedia à {title}"))

        fiche = _construire_fiche_source(
            prefix_id="GRK",
            unique_key=slug,
            echelle=echelle,
            concept=title,
            domaine_fr=dom_fr,
            resume=resume,
            indicateur=f"Grokipedia SSR ({url}) · {len(organic)} liens conceptuels détectés",
            provenance=f"GROKIPEDIA:{slug}",
            extras_lexique=[title, slug.replace("_", " "), dom_fr, "Grokipedia"],
            liens_cibles=liens,
        )
        _graver_fiche_seuil(sub, fiche, "web_grokipedia_live", exemples, counters)
        if counters["graves"] % 15 == 0:
            sub._conn.commit()
        time.sleep(0.35)

    sub._conn.commit()
    c_grk["seen"] = sorted(seen)[-50000:]
    c_grk["queue"] = queue[:3000]
    c_grk["total_graves"] = int(c_grk.get("total_graves", 0)) + counters["graves"]
    if verbose:
        print(
            f"  [Grokipedia SSR] +{counters['graves']:3d} articles 2D | "
            f"file organique={len(queue)} sujets | OR protégées={counters['proteges_or']}"
        )
    return {"source": "grokipedia", **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


# ---------------------------------------------------------------------------
# 3. HAL Sciences FR (Archive Ouverte Francophone — ~900 000 papiers en français)
# ---------------------------------------------------------------------------

HAL_DOMAINES: List[Tuple[str, str, str]] = [
    ("0.phys", "PHYSIQUE", "Physique (recherche francophone HAL)"),
    ("0.info", "CODE", "Informatique (recherche francophone HAL)"),
    ("0.math", "CODE", "Mathématiques (recherche francophone HAL)"),
    ("0.sdv", "HUMAIN", "Biologie et sciences du vivant"),
    ("0.spi", "MATERIEL", "Sciences de l'ingénieur"),
    ("0.chim", "PHYSIQUE", "Chimie"),
    ("0.sdu", "PHYSIQUE", "Planète, géosciences et univers"),
    ("0.scco", "HUMAIN", "Sciences cognitives"),
    ("0.shs", "MACRO", "Sciences humaines et sociales"),
    ("0.qfin", "MACRO", "Économie et finance quantitative"),
]


def moissonner_hal_fr(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 40,
    verbose: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_hal = cursor.setdefault("hal_fr", {"seen": [], "dom_idx": 0, "offsets": {}, "total_graves": 0})
    seen = set(c_hal.get("seen") or [])
    offsets: Dict[str, int] = dict(c_hal.get("offsets") or {})
    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": "hal_fr", **counters, "exemples": [], "elapsed_s": 0.0}

    start_idx = int(c_hal.get("dom_idx", 0))
    par_dom = max(4, (cible // max(1, min(len(HAL_DOMAINES), cible))) + 2)

    for step in range(len(HAL_DOMAINES)):
        if counters["graves"] >= cible:
            break
        idx = (start_idx + step) % len(HAL_DOMAINES)
        dom_code, echelle, dom_fr = HAL_DOMAINES[idx]
        off = int(offsets.get(dom_code, 0))
        rows = min(25, max(par_dom, cible - counters["graves"] + 4))
        params = [
            ("q", "*"),
            ("wt", "json"),
            ("fl", "docid,title_s,abstract_s,domain_s,uri_s,keyword_s,producedDateY_i"),
            ("fq", "language_s:fr"),
            ("fq", "abstract_s:*"),
            ("fq", f"domain_s:{dom_code}"),
            ("start", str(off)),
            ("rows", str(rows)),
        ]
        url = "https://api.archives-ouvertes.fr/search/?" + urllib.parse.urlencode(params)
        data = _http_get_json(url, timeout=18.0)
        docs = ((data or {}).get("response") or {}).get("docs") or []
        if not docs:
            continue

        dom_graves = 0
        for d in docs:
            if counters["graves"] >= cible:
                break
            docid = str(d.get("docid") or "").strip()
            if not docid or docid in seen:
                continue
            seen.add(docid)
            title = (d.get("title_s") or [""])[0] if isinstance(d.get("title_s"), list) else str(d.get("title_s") or "")
            abst = (d.get("abstract_s") or [""])[0] if isinstance(d.get("abstract_s"), list) else str(d.get("abstract_s") or "")
            kws = [str(k) for k in (d.get("keyword_s") or [])[:6] if k]
            year = d.get("producedDateY_i") or ""
            uri = str(d.get("uri_s") or f"https://hal.science/hal-{docid}")

            fiche = _construire_fiche_source(
                prefix_id="HAL",
                unique_key=docid,
                echelle=echelle,
                concept=title,
                domaine_fr=dom_fr,
                resume=abst,
                indicateur=f"Archive ouverte HAL FR ({year}) · {uri}",
                provenance=f"HAL_FR:{docid}",
                extras_lexique=[*kws, dom_fr, "HAL"],
                liens_cibles=[("IMPLIQUE", dom_fr, f"Publication scientifique francophone HAL ({dom_code})")],
            )
            before = counters["graves"]
            _graver_fiche_seuil(sub, fiche, "web_hal_fr_live", exemples, counters)
            if counters["graves"] > before:
                dom_graves += 1

        offsets[dom_code] = off + len(docs)
        c_hal["dom_idx"] = (idx + 1) % len(HAL_DOMAINES)
        sub._conn.commit()
        if verbose and dom_graves > 0:
            print(f"  [HAL FR · {dom_code:8s}] +{dom_graves:3d} papiers FR 2D ({dom_fr}) | cumul={counters['graves']}/{cible}")
        time.sleep(0.3)

    c_hal["seen"] = sorted(seen)[-50000:]
    c_hal["offsets"] = offsets
    c_hal["total_graves"] = int(c_hal.get("total_graves", 0)) + counters["graves"]
    return {"source": "hal_fr", **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


# ---------------------------------------------------------------------------
# 4. Europe PMC (Biomédecine, neurosciences, longévité, génétique — 7,5 M open access)
# ---------------------------------------------------------------------------

EPMC_THEMES: List[Tuple[str, str, str]] = [
    ("neuroscience OR synaptic plasticity", "HUMAIN", "Neurosciences et plasticité cérébrale"),
    ("circadian rhythm OR sleep architecture", "HUMAIN", "Sommeil et rythmes circadiens"),
    ("immunology OR autoimmune", "HUMAIN", "Immunologie"),
    ("longevity OR cellular senescence", "HUMAIN", "Longévité et biologie du vieillissement"),
    ("gut microbiome OR microbiota", "HUMAIN", "Microbiote et physiologie"),
    ("CRISPR OR gene editing", "HUMAIN", "Génétique et édition génomique"),
    ("cardiovascular OR heart failure", "HUMAIN", "Cardiologie et santé cardiovasculaire"),
    ("metabolism OR mitochondria", "HUMAIN", "Métabolisme et bioénergétique"),
    ("pharmacology OR drug discovery", "PHYSIQUE", "Pharmacologie et biochimie"),
    ("cognitive psychology OR memory consolidation", "HUMAIN", "Psychologie cognitive et mémoire"),
]


def moissonner_europepmc(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 40,
    verbose: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_ep = cursor.setdefault("europepmc", {"seen": [], "theme_idx": 0, "marks": {}, "total_graves": 0})
    seen = set(c_ep.get("seen") or [])
    marks: Dict[str, str] = dict(c_ep.get("marks") or {})
    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": "europepmc", **counters, "exemples": [], "elapsed_s": 0.0}

    start_idx = int(c_ep.get("theme_idx", 0))
    par_theme = max(4, (cible // max(1, min(len(EPMC_THEMES), cible))) + 2)

    for step in range(len(EPMC_THEMES)):
        if counters["graves"] >= cible:
            break
        idx = (start_idx + step) % len(EPMC_THEMES)
        q_term, echelle, dom_fr = EPMC_THEMES[idx]
        mark = marks.get(q_term, "*")
        page_sz = min(25, max(par_theme, cible - counters["graves"] + 4))
        url = (
            "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
            + urllib.parse.urlencode({
                "query": f"OPEN_ACCESS:y AND HAS_ABSTRACT:y AND ({q_term})",
                "format": "json",
                "resultType": "core",
                "pageSize": page_sz,
                "cursorMark": mark,
            })
        )
        data = _http_get_json(url, timeout=18.0)
        results = ((data or {}).get("resultList") or {}).get("result") or []
        if not results:
            continue

        th_graves = 0
        for r in results:
            if counters["graves"] >= cible:
                break
            pid = str(r.get("pmid") or r.get("pmcid") or r.get("id") or "").strip()
            if not pid or pid in seen:
                continue
            seen.add(pid)
            title = str(r.get("title") or "").strip()
            abst = str(r.get("abstractText") or "").strip()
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
                extras_lexique=[dom_fr, journal, "Europe PMC", "biomédecine"],
                liens_cibles=[("IMPLIQUE", dom_fr, f"Étude biomédicale libre accès ({journal}, {year})")],
            )
            before = counters["graves"]
            _graver_fiche_seuil(sub, fiche, "web_europepmc_live", exemples, counters)
            if counters["graves"] > before:
                th_graves += 1

        next_mark = (data or {}).get("nextCursorMark")
        if next_mark:
            marks[q_term] = str(next_mark)
        c_ep["theme_idx"] = (idx + 1) % len(EPMC_THEMES)
        sub._conn.commit()
        if verbose and th_graves > 0:
            print(f"  [Europe PMC · {dom_fr[:24]:24s}] +{th_graves:3d} études 2D | cumul={counters['graves']}/{cible}")
        time.sleep(0.3)

    c_ep["seen"] = sorted(seen)[-50000:]
    c_ep["marks"] = marks
    c_ep["total_graves"] = int(c_ep.get("total_graves", 0)) + counters["graves"]
    return {"source": "europepmc", **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


# ---------------------------------------------------------------------------
# 5 & 6. Wikiversité FR (cours universitaires) & Wikibooks FR (manuels pratiques)
# ---------------------------------------------------------------------------

def _moissonner_mediawiki_fr(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    *,
    source_key: str,
    host: str,
    cartouche: str,
    provenance_prefix: str,
    cible: int,
    verbose: bool,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_mw = cursor.setdefault(source_key, {"seen": [], "apcontinue": "", "total_graves": 0})
    seen = set(c_mw.get("seen") or [])
    apcont = str(c_mw.get("apcontinue") or "")
    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": source_key, **counters, "exemples": [], "elapsed_s": 0.0}

    loops = 0
    max_loops = max(6, (cible // 10) + 5)
    while counters["graves"] < cible and loops < max_loops:
        loops += 1
        params: Dict[str, Any] = {
            "action": "query",
            "list": "allpages",
            "apnamespace": 0,
            "apfilterredir": "nonredirects",
            "aplimit": 50,
            "format": "json",
            "formatversion": "2",
        }
        if apcont:
            params["apcontinue"] = apcont
        data = _http_get_json(f"https://{host}/w/api.php?" + urllib.parse.urlencode(params), timeout=15.0)
        if not data:
            break

        pages = ((data.get("query") or {}).get("allpages") or [])
        apcont = str(((data.get("continue") or {}).get("apcontinue") or ""))
        cand_titles: List[str] = []
        for p in pages:
            t = str(p.get("title") or "").strip()
            tn = norm_ascii(t)
            # Éviter les sous-pages trop fragmentées (garder cours/manuels principaux ou niveau 1)
            if (
                not t
                or tn in seen
                or t.count("/") > 1
                or _BAD_WIKI_TITLE_RE.search(t)
                or len(t) < 4
            ):
                continue
            cand_titles.append(t)

        for i in range(0, len(cand_titles), 20):
            if counters["graves"] >= cible:
                break
            chunk = cand_titles[i : i + 20]
            q_ext = urllib.parse.urlencode({
                "action": "query",
                "prop": "extracts",
                "exintro": 1,
                "explaintext": 1,
                "exsentences": 4,
                "exlimit": len(chunk),
                "redirects": 1,
                "titles": "|".join(chunk),
                "format": "json",
                "formatversion": "2",
            })
            ext_data = _http_get_json(f"https://{host}/w/api.php?{q_ext}", timeout=15.0)
            for t in chunk:
                seen.add(norm_ascii(t))
            for pg in ((ext_data or {}).get("query") or {}).get("pages") or []:
                if counters["graves"] >= cible or pg.get("missing"):
                    continue
                title = str(pg.get("title") or "").strip()
                ext = _clean_prose(str(pg.get("extract") or ""), max_len=620)
                if len(ext) < 110:
                    counters["ignores"] += 1
                    continue
                ech, _ = _slug_to_echelle(title, default="HUMAIN")
                fiche, _, _ = distiller_en_alix_2d_0llm(
                    ext,
                    sujet=title,
                    echelle_hint=ech,
                    provenance=f"{provenance_prefix}:{title[:60]}",
                )
                _graver_fiche_seuil(sub, fiche, cartouche, exemples, counters)
            time.sleep(0.1)

        sub._conn.commit()
        if not apcont:
            break

    c_mw["seen"] = sorted(seen)[-50000:]
    c_mw["apcontinue"] = apcont
    c_mw["total_graves"] = int(c_mw.get("total_graves", 0)) + counters["graves"]
    if verbose:
        print(f"  [{source_key:16s}] +{counters['graves']:3d} cours/manuels FR 2D | OR protégées={counters['proteges_or']}")
    return {"source": source_key, **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


def moissonner_wikiversity_fr(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 35,
    verbose: bool = True,
) -> Dict[str, Any]:
    return _moissonner_mediawiki_fr(
        sub,
        cursor,
        source_key="wikiversity_fr",
        host="fr.wikiversity.org",
        cartouche="web_wikiversity_fr_live",
        provenance_prefix="WIKIVERSITY_FR",
        cible=cible,
        verbose=verbose,
    )


def moissonner_wikibooks_fr(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 35,
    verbose: bool = True,
) -> Dict[str, Any]:
    return _moissonner_mediawiki_fr(
        sub,
        cursor,
        source_key="wikibooks_fr",
        host="fr.wikibooks.org",
        cartouche="web_wikibooks_fr_live",
        provenance_prefix="WIKIBOOKS_FR",
        cible=cible,
        verbose=verbose,
    )


# ---------------------------------------------------------------------------
# 7. Stanford Encyclopedia of Philosophy (SEP — philosophie, logique, sciences)
# ---------------------------------------------------------------------------

SEP_PRIORITY_SLUGS: List[Tuple[str, str]] = [
    ("consciousness", "Consciousness"),
    ("epistemology", "Epistemology"),
    ("scientific-method", "Scientific Method"),
    ("artificial-intelligence", "Artificial Intelligence"),
    ("computation-physicalsystems", "Computation in Physical Systems"),
    ("qm", "Quantum Mechanics"),
    ("spacetime-theories", "Space and Time"),
    ("time", "Time"),
    ("logic-classical", "Classical Logic"),
    ("bayes-theorem", "Bayes' Theorem"),
    ("popper", "Karl Popper"),
    ("decision-theory", "Decision Theory"),
    ("game-theory", "Game Theory"),
    ("freewill", "Free Will"),
    ("mind-identity", "Mind/Brain Identity Theory"),
    ("qualia", "Qualia"),
    ("intentionality", "Intentionality"),
    ("causation-metaphysics", "The Metaphysics of Causation"),
    ("emergent-properties", "Emergent Properties"),
    ("information", "Information"),
    ("stoicism", "Stoicism"),
    ("ethics-virtue", "Virtue Ethics"),
    ("kant", "Immanuel Kant"),
    ("spinoza", "Baruch Spinoza"),
    ("nietzsche", "Friedrich Nietzsche"),
    ("plato", "Plato"),
    ("aristotle", "Aristotle"),
    ("goedel", "Kurt Gödel"),
    ("turing", "Alan Turing"),
    ("scientific-realism", "Scientific Realism"),
]


def moissonner_sep_plato(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 25,
    verbose: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_sep = cursor.setdefault("sep_plato", {"seen": [], "catalog": [], "total_graves": 0})
    seen = set(c_sep.get("seen") or [])
    catalog: List[List[str]] = list(c_sep.get("catalog") or [])
    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": "sep_plato", **counters, "exemples": [], "elapsed_s": 0.0}

    # Peupler avec la liste prioritaire (dans l'ordre exact) puis le catalogue complet SEP si besoin
    known_slugs = {item[0] for item in catalog if item}
    for sl, lbl in reversed(SEP_PRIORITY_SLUGS):
        if sl not in seen and sl not in known_slugs:
            catalog.insert(0, [sl, lbl])
            known_slugs.add(sl)

    if len(catalog) < cible:
        toc_html = _http_get_text("https://plato.stanford.edu/contents.html", timeout=18.0, accept="text/html")
        if toc_html:
            for sl, raw_lbl in re.findall(r'href="entries/([a-z0-9\-]+)/"[^>]*>\s*(?:<strong>)?([^<]{3,100})', toc_html, re.I):
                if sl not in seen and sl not in known_slugs:
                    catalog.append([sl, _clean_prose(raw_lbl, 90)])
                    known_slugs.add(sl)

    attempts = 0
    while catalog and counters["graves"] < cible and attempts < cible * 2 + 6:
        slug, fallback_lbl = catalog.pop(0)
        if slug in seen:
            continue
        seen.add(slug)
        attempts += 1

        url = f"https://plato.stanford.edu/entries/{slug}/"
        page = _http_get_text(url, timeout=15.0, accept="text/html", max_bytes=250_000)
        if not page:
            time.sleep(0.35)
            continue

        m_h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.I | re.S)
        title = _clean_prose(m_h1.group(1), 110) if m_h1 else fallback_lbl
        m_pre = re.search(r'<div\s+id="preamble"[^>]*>(.*?)</div>', page, re.I | re.S)
        preamble = _clean_prose(m_pre.group(1), 560) if m_pre else ""
        if len(preamble) < 90:
            counters["ignores"] += 1
            time.sleep(0.25)
            continue

        ech, _ = _slug_to_echelle(slug, default="HUMAIN")
        fiche = _construire_fiche_source(
            prefix_id="SEP",
            unique_key=slug,
            echelle=ech,
            concept=f"{title} (Stanford Philosophy)",
            domaine_fr="Philosophie, logique et épistémologie",
            resume=preamble,
            indicateur=f"Stanford Encyclopedia of Philosophy ({url})",
            provenance=f"SEP:{slug}",
            extras_lexique=[title, slug.replace("-", " "), "philosophie", "épistémologie", "SEP"],
            liens_cibles=[("IMPLIQUE", "Philosophie et épistémologie", f"Entrée académique SEP sur {title}")],
        )
        _graver_fiche_seuil(sub, fiche, "web_sep_plato_live", exemples, counters)
        time.sleep(0.35)

    sub._conn.commit()
    c_sep["seen"] = sorted(seen)[-50000:]
    c_sep["catalog"] = catalog[:2500]
    c_sep["total_graves"] = int(c_sep.get("total_graves", 0)) + counters["graves"]
    if verbose:
        print(f"  [SEP Stanford    ] +{counters['graves']:3d} entrées philo 2D | reste catalogue={len(catalog)}")
    return {"source": "sep_plato", **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


# ---------------------------------------------------------------------------
# 8. MDN Web Docs FR (Référence ingénierie JS, WebGL, HTTP, sécurité en français)
# ---------------------------------------------------------------------------

MDN_PRIORITY_PREFIXES = (
    "/fr/docs/Web/JavaScript",
    "/fr/docs/Web/API/WebGL",
    "/fr/docs/Web/HTTP",
    "/fr/docs/Web/Security",
    "/fr/docs/Web/HTML",
    "/fr/docs/Web/CSS",
    "/fr/docs/Web/API/",
)


def moissonner_mdn_fr(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 35,
    verbose: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_mdn = cursor.setdefault("mdn_fr", {"seen": [], "queue": [], "total_graves": 0})
    seen = set(c_mdn.get("seen") or [])
    queue: List[List[str]] = list(c_mdn.get("queue") or [])
    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": "mdn_fr", **counters, "exemples": [], "elapsed_s": 0.0}

    if len(queue) < cible:
        idx_data = _http_get_json("https://developer.mozilla.org/fr/search-index.json", timeout=20.0, max_bytes=4_000_000)
        if isinstance(idx_data, list):
            known = {q[0] for q in queue if q}
            # Prioriser les sujets d'ingénierie clés (JS, WebGL, HTTP, Sécurité, APIs)
            prioritized: List[Tuple[int, str, str]] = []
            for item in idx_data:
                u = str(item.get("url") or "")
                t = str(item.get("title") or "").strip()
                if not u.startswith("/fr/docs/") or u in seen or u in known or not t:
                    continue
                prio = 99
                for p_i, pref in enumerate(MDN_PRIORITY_PREFIXES):
                    if u.startswith(pref):
                        prio = p_i
                        break
                prioritized.append((prio, u, t))
            prioritized.sort(key=lambda x: (x[0], len(x[1])))
            for _, u, t in prioritized[:3000]:
                queue.append([u, t])

    attempts = 0
    while queue and counters["graves"] < cible and attempts < cible * 2 + 10:
        u_path, fallback_title = queue.pop(0)
        if u_path in seen:
            continue
        seen.add(u_path)
        attempts += 1

        doc_url = f"https://developer.mozilla.org{u_path}/index.json"
        data = _http_get_json(doc_url, timeout=12.0, max_bytes=800_000)
        doc = (data or {}).get("doc") if isinstance(data, dict) else None
        if not isinstance(doc, dict):
            time.sleep(0.18)
            continue

        title = str(doc.get("title") or fallback_title).strip()
        summary = _clean_prose(str(doc.get("summary") or ""), max_len=520)
        if len(summary) < 70:
            counters["ignores"] += 1
            time.sleep(0.15)
            continue

        section = u_path.split("/")[4] if len(u_path.split("/")) > 4 else "Web"
        fiche = _construire_fiche_source(
            prefix_id="MDN",
            unique_key=u_path,
            echelle="CODE",
            concept=f"{title} (MDN {section})",
            domaine_fr=f"Ingénierie Web et {section}",
            resume=summary,
            indicateur=f"MDN Web Docs FR (https://developer.mozilla.org{u_path})",
            provenance=f"MDN_FR:{u_path}",
            extras_lexique=[title, section, "MDN", "JavaScript", "Web"],
            liens_cibles=[("IMPLIQUE", section, f"Documentation technique française MDN sur {title}")],
        )
        _graver_fiche_seuil(sub, fiche, "web_mdn_fr_live", exemples, counters)
        if counters["graves"] % 15 == 0:
            sub._conn.commit()
        time.sleep(0.2)

    sub._conn.commit()
    c_mdn["seen"] = sorted(seen)[-50000:]
    c_mdn["queue"] = queue[:3000]
    c_mdn["total_graves"] = int(c_mdn.get("total_graves", 0)) + counters["graves"]
    if verbose:
        print(f"  [MDN Web Docs FR ] +{counters['graves']:3d} docs techniques 2D | reste file={len(queue)}")
    return {"source": "mdn_fr", **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


# ---------------------------------------------------------------------------
# 9. OpenAlex (Graphe scientifique mondial — reconstruction abstract_inverted_index)
# ---------------------------------------------------------------------------

OPENALEX_FILTERS: List[Tuple[str, str, str]] = [
    ("has_abstract:true,language:fr", "MACRO", "Recherche scientifique francophone (OpenAlex)"),
    ("has_abstract:true,primary_topic.domain.id:domains/3", "PHYSIQUE", "Sciences physiques et ingénierie (OpenAlex)"),
    ("has_abstract:true,primary_topic.domain.id:domains/1", "HUMAIN", "Sciences de la vie (OpenAlex)"),
    ("has_abstract:true,primary_topic.domain.id:domains/4", "HUMAIN", "Sciences de la santé (OpenAlex)"),
    ("has_abstract:true,primary_topic.domain.id:domains/2", "MACRO", "Sciences sociales et économie (OpenAlex)"),
]


def _reconstruire_abstract_openalex(inv_idx: Any) -> str:
    """Reconstruit fidèlement le texte d'un résumé depuis `abstract_inverted_index` OpenAlex."""
    if not isinstance(inv_idx, dict) or not inv_idx:
        return ""
    pos_words: List[Tuple[int, str]] = []
    for word, positions in inv_idx.items():
        if isinstance(positions, list):
            for p in positions:
                if isinstance(p, int):
                    pos_words.append((p, str(word)))
    pos_words.sort(key=lambda x: x[0])
    return " ".join(w for _, w in pos_words)


def moissonner_openalex(
    sub: SubstratConceptuelMmap,
    cursor: Dict[str, Any],
    cible: int = 25,
    verbose: bool = True,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    c_oa = cursor.setdefault("openalex", {"seen": [], "flt_idx": 0, "pages": {}, "total_graves": 0})
    seen = set(c_oa.get("seen") or [])
    pages: Dict[str, int] = dict(c_oa.get("pages") or {})
    counters = {"graves": 0, "proteges_or": 0, "ignores": 0}
    exemples: List[str] = []

    if cible <= 0:
        return {"source": "openalex", **counters, "exemples": [], "elapsed_s": 0.0}

    api_key = os.environ.get("OPENALEX_API_KEY", "").strip()
    start_idx = int(c_oa.get("flt_idx", 0))
    par_flt = max(5, (cible // max(1, min(len(OPENALEX_FILTERS), cible))) + 2)

    for step in range(len(OPENALEX_FILTERS)):
        if counters["graves"] >= cible:
            break
        idx = (start_idx + step) % len(OPENALEX_FILTERS)
        flt, echelle, dom_fr = OPENALEX_FILTERS[idx]
        page_num = int(pages.get(flt, 1))
        params: Dict[str, Any] = {
            "filter": flt,
            "sort": "cited_by_count:desc",
            "per-page": min(25, max(par_flt, cible - counters["graves"] + 4)),
            "page": page_num,
            "select": "id,title,publication_year,cited_by_count,abstract_inverted_index,primary_topic,concepts",
        }
        if api_key:
            params["api_key"] = api_key
        url = "https://api.openalex.org/works?" + urllib.parse.urlencode(params)
        data = _http_get_json(url, timeout=18.0)
        results = (data or {}).get("results") or []
        if not results:
            if verbose:
                print("  [OpenAlex] quota gratuit temporairement atteint ou réponse vide, passage propre.")
            break

        flt_graves = 0
        for w in results:
            if counters["graves"] >= cible:
                break
            wid = str(w.get("id") or "").rsplit("/", 1)[-1]
            if not wid or wid in seen:
                continue
            seen.add(wid)
            title = str(w.get("title") or "").strip()
            abst = _reconstruire_abstract_openalex(w.get("abstract_inverted_index"))
            if len(abst) < 80:
                counters["ignores"] += 1
                continue
            year = w.get("publication_year") or ""
            cites = int(w.get("cited_by_count") or 0)
            pt = str(((w.get("primary_topic") or {}).get("display_name") or dom_fr))
            concept_names = [str(c.get("display_name")) for c in (w.get("concepts") or [])[:5] if c.get("display_name")]

            fiche = _construire_fiche_source(
                prefix_id="OAX",
                unique_key=wid,
                echelle=echelle,
                concept=title,
                domaine_fr=pt,
                resume=abst,
                indicateur=f"OpenAlex {wid} ({year}) · {cites:,} citations · thème : {pt}".replace(",", " "),
                provenance=f"OPENALEX:{wid}",
                extras_lexique=[*concept_names, pt, "OpenAlex"],
                liens_cibles=[("IMPLIQUE", pt, f"Article scientifique OpenAlex ({year}, {cites} citations)")],
            )
            before = counters["graves"]
            _graver_fiche_seuil(sub, fiche, "web_openalex_live", exemples, counters)
            if counters["graves"] > before:
                flt_graves += 1

        pages[flt] = page_num + 1
        c_oa["flt_idx"] = (idx + 1) % len(OPENALEX_FILTERS)
        sub._conn.commit()
        if verbose and flt_graves > 0:
            print(f"  [OpenAlex · p.{page_num:<3d}] +{flt_graves:3d} articles 2D ({dom_fr[:34]}) | cumul={counters['graves']}/{cible}")
        time.sleep(0.35)

    c_oa["seen"] = sorted(seen)[-50000:]
    c_oa["pages"] = pages
    c_oa["total_graves"] = int(c_oa.get("total_graves", 0)) + counters["graves"]
    return {"source": "openalex", **counters, "exemples": exemples, "elapsed_s": round(time.perf_counter() - t0, 2)}


# ---------------------------------------------------------------------------
# Registre unifié des nouveaux connecteurs
# ---------------------------------------------------------------------------

CONNECTEURS_OUVERTS: Dict[str, Callable[..., Dict[str, Any]]] = {
    "arxiv": moissonner_arxiv,
    "grokipedia": moissonner_grokipedia,
    "hal_fr": moissonner_hal_fr,
    "europepmc": moissonner_europepmc,
    "wikiversity_fr": moissonner_wikiversity_fr,
    "wikibooks_fr": moissonner_wikibooks_fr,
    "sep_plato": moissonner_sep_plato,
    "mdn_fr": moissonner_mdn_fr,
    "openalex": moissonner_openalex,
}

DESCRIPTION_SOURCES: Dict[str, str] = {
    "wikipedia_fr": "Wikipédia FR Articles Vitaux (Niveau 4 & 5 — 11 piliers du savoir humain)",
    "github": "GitHub API — grands projets open-source mondiaux (Python, Rust, C, 3D, sécurité, maths)",
    "arxiv": "arXiv Atom XML — prépublications scientifiques (quantique, IA, physique, maths, bio, éco)",
    "grokipedia": "Grokipedia SSR (/page/<Slug>) — encyclopédie dense + graphe organique (robots.txt strict)",
    "hal_fr": "HAL Sciences FR — ~900 000 articles scientifiques en français natif avec résumés",
    "europepmc": "Europe PMC — ~7,5 M d'articles biomédicaux, neurosciences, génétique & santé en libre accès",
    "wikiversity_fr": "Wikiversité FR — cours universitaires structurés en français",
    "wikibooks_fr": "Wikibooks FR — manuels techniques et guides pratiques en français",
    "sep_plato": "Stanford Encyclopedia of Philosophy — épistémologie, logique, conscience, philosophie des sciences",
    "mdn_fr": "MDN Web Docs FR — référence technique JavaScript, WebGL, HTTP, sécurité web en français",
    "openalex": "OpenAlex — graphe scientifique mondial multidisciplinaire (résumés reconstruits)",
}
