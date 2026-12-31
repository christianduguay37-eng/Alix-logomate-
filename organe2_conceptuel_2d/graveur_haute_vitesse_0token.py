#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Graveur Haute Vitesse Souverain d'Alix (100 % 0-Token · 0 GPU · 100 % C: · Reprise Automatique).

Deux modes réutilisables sans dépendance externe :
  1. `--mode local` (Palier B : 1M -> ~2,7M–3,5M fiches équilibrées 100 % autonomes sur C:)
     Ingère en streaming à faible RAM (lots SQLite WAL de 8 000 fiches via
     `SubstratConceptuelMmap.graver_lot_rapide_seuil`) tous les corpus locaux sains :
       • Wikipédia FR Cœur (`150k`) & Wikipédia Simple EN (`241k`)
       • Philosophie OpenPhi, MIT OCW, ScienceQA, Botanique/Survie PFAF, Classiques Gutenberg & SF
       • Manuels universitaires OpenStax (Parquet + paragraphes `manuels_logique` : SciQ, QASC, OpenBookQA)
       • Savoirs structurés non-médicaux (Anthropologie D-PLACE, Ethnobotanique NAEB, Mythologies
         Thompson/Berezkin/Panthéon, Brevets USPTO, Biomimétisme & TRIZ Altshuller, Bushcraft,
         WikiHow, UNESCO, FrameNet, Biais cognitifs, Seshat/COW géopolitique, Technovelgy, Lean4)
       • Imaginaire littéraire & Temporia
       • Sens commun fusionné par concept (GenericsKB groupé par terme + ATOMIC causalité quotidienne)
     Avec validation stricte `FicheConcept2D.validate()`, liens horizontaux 2D canoniques
     (`OPPOSE | CAUSE | RESOUT | IMPLIQUE | ANALOGIE`), déduplication 64-bit Blake2b O(1),
     protection absolue des fiches `OR`, et checkpoint JSON de reprise automatique.

  2. `--mode web` (Moisson web continue RÉÉQUILIBRÉE 1-clic vers 5M -> 10M+ sans spam médical)
     10 producteurs parallèles diversifiés (Wikipédia FR & EN A-Z, Wiktionnaire FR, HAL FR
     Sciences & SHS & Thèses, DOAJ FR/EN, CrossRef SHS/STEM, arXiv STEM, StackExchange,
     Grokipedia SSR) avec protection `OR` absolue et sauvegarde de rapport live.

Usage :
  python graveur_haute_vitesse_0token.py --mode local --cible-totale 3500000
  python graveur_haute_vitesse_0token.py --mode web --cible-totale 5000000
  python graveur_haute_vitesse_0token.py --smoke-test
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import pathlib
import queue
import re
import sqlite3
import sys
import threading
import time
import urllib.request
from typing import Callable, Dict, Iterator, List, Optional, Sequence, Set, Tuple

import pyarrow.parquet as pq

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import (
    AxeVerticalCDDI,
    FicheConcept2D,
    LienHorizontal,
    RELATIONS_HORIZONTALES,
    norm_ascii,
)
from mmap_conceptuel_2d import SubstratConceptuelMmap

DEFAULT_STORE = _HERE / "memoire"
CATHEDRALE_ROOT = pathlib.Path(r"D:\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel")
SHARDS_D = pathlib.Path(r"D:\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4")
BASES_C = DEFAULT_STORE / "bases_raisonnement"

_STOP_KW = frozenset({
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has",
    "had", "not", "but", "into", "about", "more", "than", "also", "been", "they", "their",
    "there", "which", "when", "where", "what", "will", "can", "may", "such", "other", "some",
    "only", "each", "most", "very", "used", "using", "many", "often", "between", "through",
    "les", "des", "une", "dans", "pour", "avec", "sur", "par", "plus", "est", "sont", "qui",
    "que", "aux", "son", "ses", "ces", "cette", "comme", "mais", "entre", "tout", "tous",
    "aussi", "etre", "avoir", "fait", "peut", "sans", "sous", "chez", "dont", "vers", "tres",
})

_EC_RULES: List[Tuple[str, re.Pattern[str]]] = [
    ("CODE", re.compile(r"\b(?:algorithm|software|python|computer|programming|logic|theorem|equation|matrix|calculus|probability|statistics|proof|lean4|informatique|algorithme|mathematique|logique|code)\b", re.I)),
    ("MATERIEL", re.compile(r"\b(?:patent|engine|circuit|sensor|machine|mechanical|bridge|steel|battery|solar|device|apparatus|invention|triz|ingenierie|mecanique|brevet|materiau)\b", re.I)),
    ("PHYSIQUE", re.compile(r"\b(?:physics|chemistry|atom|molecule|quantum|energy|gravity|planet|star|galaxy|optics|thermodynamics|geology|climate|astronomy|physique|chimie|atome|energie|planete|astronomie|climat)\b", re.I)),
    ("MACRO", re.compile(r"\b(?:economy|economics|politics|law|society|sociology|country|city|government|demography|geopolitics|history|civilization|anthropology|unesco|economie|politique|droit|societe|sociologie|pays|ville|etat|histoire|geopolitique)\b", re.I)),
    ("HUMAIN", re.compile(r"\b(?:biology|cell|dna|gene|brain|plant|botany|psychology|philosophy|ethics|literature|myth|folklore|ethnobotany|survival|bushcraft|biologie|cellule|cerveau|plante|philosophie|litterature|psychologie|mythe|survie)\b", re.I)),
]

_CAUSE_CUE = re.compile(r"\b(?:causes?|leads?\s+to|results?\s+in|produces?|triggers?|provoque|entraine|cause)\b", re.I)
_RESOUT_CUE = re.compile(r"\b(?:solves?|prevents?|treats?|reduces?|used\s+(?:to|for)|helps?\s+to|resout|empeche|permet\s+de|soigne|reduit)\b", re.I)
_OPPOSE_CUE = re.compile(r"\b(?:unlike|contrary\s+to|opposed\s+to|in\s+contrast|contrairement|oppose\s+a)\b", re.I)


def _h8(txt: str) -> bytes:
    return hashlib.blake2b(txt.encode("utf-8", errors="ignore"), digest_size=8).digest()


def _clean_space(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\x00", " ")).strip()


def _strip_md(s: str) -> str:
    s = re.sub(r"[#*`>]+", " ", s or "")
    s = re.sub(r"\[\[([^\]|]+)(?:\|([^\]]+))?\]\]", lambda m: m.group(2) or m.group(1), s)
    return _clean_space(s)


def _infer_echelle(concept: str, body: str, default: str = "HUMAIN") -> str:
    sample = f"{concept} {body[:260]}"
    for ech, pat in _EC_RULES:
        if pat.search(sample):
            return ech
    return default


def _extract_keywords(concept: str, body: str, limit: int = 6) -> List[str]:
    ws = re.findall(r"[a-z0-9]{3,}", norm_ascii(f"{concept} {body[:280]}"))
    out: List[str] = []
    seen: Set[str] = set()
    for w in ws:
        if w in _STOP_KW or w.isdigit() or w in seen:
            continue
        seen.add(w)
        out.append(w)
        if len(out) >= limit:
            break
    return out or [norm_ascii(concept)[:24] or "concept"]


def _split_cddi(body: str) -> Tuple[List[str], List[str], List[str]]:
    """Découpe proprement un texte en (dimensions, determinants, indicateurs) concis."""
    txt = _clean_space(body)
    if not txt:
        return [], [], []
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if len(s.strip()) >= 16]
    if not sents:
        return [txt[:280]], [], []
    dims = [sents[0][:280]]
    dets = [sents[1][:260]] if len(sents) >= 2 else []
    inds = [sents[2][:220]] if len(sents) >= 3 else []
    return dims, dets, inds


def _normalize_rel(rel: str, body: str) -> str:
    r = (rel or "").strip().upper()
    if r in RELATIONS_HORIZONTALES:
        return r
    if _RESOUT_CUE.search(body[:240]):
        return "RESOUT"
    if _CAUSE_CUE.search(body[:240]):
        return "CAUSE"
    if _OPPOSE_CUE.search(body[:240]):
        return "OPPOSE"
    return "IMPLIQUE"


def _make_fiche(
    concept: str,
    body: str,
    provenance: str,
    echelle_defaut: str = "HUMAIN",
    domaine_lien: str = "Culture générale",
    lien_cible: str = "",
    lien_rel: str = "IMPLIQUE",
    lien_detail: str = "",
    extra_kw: Optional[Sequence[str]] = None,
    dims_override: Optional[List[str]] = None,
    dets_override: Optional[List[str]] = None,
    inds_override: Optional[List[str]] = None,
) -> Optional[FicheConcept2D]:
    c_clean = _clean_space(concept).strip(" :;-–—\"'*#|")[:128]
    if c_clean.count("(") > c_clean.count(")"):
        c_clean = c_clean.rstrip(" (") + ")" if len(c_clean) < 127 else c_clean[:126].rstrip() + ")"
    b_clean = _clean_space(body)
    if len(c_clean) < 2 or (len(b_clean) < 20 and not dims_override):
        return None
    if dims_override is not None:
        dims = [x[:280] for x in dims_override if x.strip()]
        dets = [x[:260] for x in (dets_override or []) if x.strip()]
        inds = [x[:220] for x in (inds_override or []) if x.strip()]
    else:
        dims, dets, inds = _split_cddi(b_clean)
    if not dims:
        return None

    ech = _infer_echelle(c_clean, b_clean, default=echelle_defaut)
    kws = _extract_keywords(c_clean, b_clean, limit=5)
    if extra_kw:
        for ek in extra_kw:
            ek_n = norm_ascii(str(ek))
            if 3 <= len(ek_n) <= 28 and ek_n not in kws:
                kws.append(ek_n)

    # Garantir au moins 1 lien horizontal valide dans RELATIONS_HORIZONTALES (exigé par FicheConcept2D.validate())
    cible = _clean_space(lien_cible).strip(" :;-–—\"'[]()*#|")[:88]
    if len(cible) < 2 or norm_ascii(cible) == norm_ascii(c_clean):
        cible = _clean_space(domaine_lien)[:88] or "Savoir général"
    rel = _normalize_rel(lien_rel, b_clean)
    detail = _clean_space(lien_detail or f"{domaine_lien} ({provenance})")[:160]
    horiz = [LienHorizontal(relation=rel, cible=cible, detail=detail)]

    fiche = FicheConcept2D(
        echelle=ech,
        contexte="EXPLICATION",
        stockage="DURABLE",
        concept=c_clean,
        champ_lexical=kws[:6],
        vertical=AxeVerticalCDDI(dimensions=dims, determinants=dets, indicateurs=inds),
        horizontal=horiz,
        brules=[],
        provenance=provenance,
        validations_reelles=0,
    )
    ok, _ = fiche.validate()
    return fiche if ok else None


def _extract_paragraph_title(raw_text: str) -> str:
    """Extrait un titre de concept distinct et lisible d'un paragraphe de manuel/cours."""
    s = (raw_text or "").strip()
    # 0. Prompt OpenStax de type "Write a comprehensive ... textbook on 'Topic'"
    m0 = re.search(r"textbook\s+(?:chapter|unit|section)?\s*(?:on|about)\s+['\"]([^'\"]{4,105})['\"]", s, re.I)
    if m0:
        return _clean_space(m0.group(1))[:115]
    # 1. En-tête Markdown **Titre** ou ### Titre ou *Titre*:
    m1 = re.match(r"^(?:#{1,4}\s*([^\n#:]{4,105})|\*{1,2}([^\n*]{4,95}?)\*{1,2}(?:\s*:|\s+|$))", s)
    if m1:
        cand = _strip_md(m1.group(1) or m1.group(2) or "").strip(" :-–—")
        cand = re.sub(r"^(?:Unit|Chapter|Section|Summary|Introduction)\s*:\s*", "", cand, flags=re.I).strip()
        if len(cand) >= 4 and len(cand.split()) <= 16:
            return cand[:115]
    # 2. Première proposition déclarative propre
    clean = _strip_md(s)
    clean = re.sub(r"^(?:Summary|Introduction|Welcome back to our exciting world of)\s*", "", clean, flags=re.I).strip()
    first = re.split(r"[.!?;]\s+|\n", clean)[0].strip()
    if len(first) > 115:
        cut = first[:115].rsplit(" ", 1)[0]
        first = cut if len(cut) >= 24 else first[:115]
    return first


# ==============================================================================
# PRODUCTEURS STREAMING HAUTE VITESSE (FAIBLE RAM · REPRISE PAR OFFSET)
# ==============================================================================

_DISAMBIG_WIKI = re.compile(
    r"(?:may refer to\s*:|can refer to\s*:|peut d[eé]signer\s*:|page d['’]homonymie|renvoie vers plusieurs|is a disambiguation page)",
    re.I,
)


def iter_wikipedia_parquet(path: pathlib.Path, cartouche: str, prov: str, dom_fr: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    pf = pq.ParquetFile(path)
    idx = 0
    for rg in range(pf.num_row_groups):
        n_rg = pf.metadata.row_group(rg).num_rows
        if idx + n_rg <= start_row:
            idx += n_rg
            continue
        tbl = pf.read_row_group(rg, columns=["title", "text"])
        for t, body in zip(tbl["title"].to_pylist(), tbl["text"].to_pylist()):
            cur = idx
            idx += 1
            if cur < start_row:
                continue
            title = str(t or "").strip()
            txt = str(body or "").strip()
            if len(title) < 2 or len(txt) < 80:
                continue
            if _DISAMBIG_WIKI.search(txt[:260]):
                continue
            if ":" in title[:24] and re.match(
                r"^(?:Cat[eé]gorie|Mod[eè]le|Fichier|Wikip[eé]dia|Portail|Aide|Projet|Annexe|Liste|Category|Template|File|Wikipedia|Portal|Help|List of):",
                title,
                re.I,
            ):
                continue
            f = _make_fiche(
                title,
                txt[:850],
                provenance=prov,
                echelle_defaut="MACRO",
                domaine_lien=dom_fr,
                lien_cible=dom_fr,
                lien_rel="IMPLIQUE",
            )
            if f is not None:
                yield cartouche, f, cur + 1


def iter_openphi_parquet(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    pf = pq.ParquetFile(path)
    idx = 0
    for rg in range(pf.num_row_groups):
        n_rg = pf.metadata.row_group(rg).num_rows
        if idx + n_rg <= start_row:
            idx += n_rg
            continue
        tbl = pf.read_row_group(rg, columns=["topic", "field", "subfield", "markdown"])
        for tp, fl, sf, md in zip(
            tbl["topic"].to_pylist(),
            tbl["field"].to_pylist(),
            tbl["subfield"].to_pylist(),
            tbl["markdown"].to_pylist(),
        ):
            cur = idx
            idx += 1
            if cur < start_row:
                continue
            title = _clean_space(str(tp or ""))
            body = _strip_md(str(md or ""))
            dom = _clean_space(str(fl or sf or "Philosophie"))
            f = _make_fiche(
                title,
                body[:900],
                provenance="CATHEDRALE/openphi",
                echelle_defaut="HUMAIN",
                domaine_lien=f"Philosophie · {dom}",
                lien_cible=dom,
                lien_rel="IMPLIQUE",
                extra_kw=["philosophie", dom],
            )
            if f is not None:
                yield cartouche, f, cur + 1


def iter_mit_ocw_parquet(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    pf = pq.ParquetFile(path)
    idx = 0
    for rg in range(pf.num_row_groups):
        n_rg = pf.metadata.row_group(rg).num_rows
        if idx + n_rg <= start_row:
            idx += n_rg
            continue
        tbl = pf.read_row_group(rg, columns=["course", "topic", "text"])
        for crs, tp, tx in zip(tbl["course"].to_pylist(), tbl["topic"].to_pylist(), tbl["text"].to_pylist()):
            cur = idx
            idx += 1
            if cur < start_row:
                continue
            crs_s = _clean_space(str(crs or ""))
            tp_s = _clean_space(str(tp or ""))
            tx_s = _clean_space(str(tx or ""))
            tx_s = re.sub(r"^The following content is provided under a Creative Commons license\.[^.]*\.(?:\s*For more information[^.]*\.)?\s*", "", tx_s, flags=re.I)
            lead = _extract_paragraph_title(tx_s)[:58]
            crs_short = re.sub(r"-(?:spring|fall|summer|january)-\d{4}$", "", crs_s, flags=re.I).replace("-", " ")[:48]
            title = f"MIT {crs_short} — {lead}" if lead else f"MIT {crs_short} ({tp_s})"
            f = _make_fiche(
                title[:124],
                tx_s[:900],
                provenance="CATHEDRALE/mit_ocw",
                echelle_defaut="CODE",
                domaine_lien="Cours MIT OpenCourseWare",
                lien_cible=crs_short or "MIT OpenCourseWare",
                lien_rel="IMPLIQUE",
                extra_kw=["mit", "cours", tp_s],
            )
            if f is not None:
                yield cartouche, f, cur + 1


def iter_scienceqa_parquet(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    pf = pq.ParquetFile(path)
    idx = 0
    for rg in range(pf.num_row_groups):
        n_rg = pf.metadata.row_group(rg).num_rows
        if idx + n_rg <= start_row:
            idx += n_rg
            continue
        tbl = pf.read_row_group(rg, columns=["question", "subject", "topic", "category", "skill", "lecture", "solution"])
        for q, subj, top, cat, sk, lec, sol in zip(
            tbl["question"].to_pylist(),
            tbl["subject"].to_pylist(),
            tbl["topic"].to_pylist(),
            tbl["category"].to_pylist(),
            tbl["skill"].to_pylist(),
            tbl["lecture"].to_pylist(),
            tbl["solution"].to_pylist(),
        ):
            cur = idx
            idx += 1
            if cur < start_row:
                continue
            lec_s = _clean_space(str(lec or ""))
            sol_s = _clean_space(str(sol or ""))
            q_s = _clean_space(str(q or ""))
            body = " ".join(p for p in (lec_s, sol_s) if p)
            if len(body) < 35:
                continue
            sk_s = _clean_space(str(sk or cat or top or ""))
            title = f"{sk_s} : {q_s[:70]}" if sk_s else q_s[:110]
            dom = _clean_space(str(top or subj or "Sciences scolaires"))
            f = _make_fiche(
                title,
                body[:900],
                provenance="CATHEDRALE/scienceqa",
                echelle_defaut="PHYSIQUE",
                domaine_lien=dom,
                lien_cible=dom,
                lien_rel="IMPLIQUE",
                extra_kw=[str(subj or ""), str(top or "")],
            )
            if f is not None:
                yield cartouche, f, cur + 1


def iter_pfaf_sqlite(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        cur_sql = con.execute(
            "SELECT latin_name, common_name, family, summary, edible_uses, medicinal_uses, known_hazards, habitats "
            "FROM plants LIMIT -1 OFFSET ?",
            (start_row,),
        )
        idx = start_row
        for lat, com, fam, summ, edib, med, haz, hab in cur_sql:
            idx += 1
            lat_s, com_s, fam_s = _clean_space(str(lat or "")), _clean_space(str(com or "")), _clean_space(str(fam or ""))
            name = f"{com_s} ({lat_s})" if (com_s and lat_s) else (com_s or lat_s)
            parts = [
                p
                for p in (
                    _clean_space(str(summ or "")),
                    f"Usages comestibles : {_clean_space(str(edib))}" if edib else "",
                    f"Usages médicinaux : {_clean_space(str(med))}" if med else "",
                    f"Précautions : {_clean_space(str(haz))}" if haz else "",
                    f"Habitat : {_clean_space(str(hab))}" if hab else "",
                )
                if p
            ]
            body = " ".join(parts)
            f = _make_fiche(
                name,
                body[:900],
                provenance="CATHEDRALE/pfaf_botanique",
                echelle_defaut="HUMAIN",
                domaine_lien=f"Botanique · {fam_s or 'Plantes utiles'}",
                lien_cible=fam_s or "Botanique et plantes utiles",
                lien_rel="RESOUT" if (edib or med) else "IMPLIQUE",
                extra_kw=["plante", "botanique", "survie", fam_s],
            )
            if f is not None:
                yield cartouche, f, idx
    finally:
        con.close()


def iter_gutenberg_sqlite(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        cur_sql = con.execute(
            "SELECT c1, c2, c3, c4, c5 FROM gutenberg_fts_content LIMIT -1 OFFSET ?",
            (start_row,),
        )
        idx = start_row
        for c1, c2, c3, c4, c5 in cur_sql:
            idx += 1
            title = _clean_space(str(c1 or ""))
            author = _clean_space(str(c2 or ""))
            subj = _clean_space(str(c3 or ""))
            excerpt = _clean_space(str(c5 or c4 or ""))
            full_t = f"{title} ({author})" if (title and author) else title
            body = f"Auteur : {author}. Sujets : {subj}. {excerpt[:650]}" if subj else excerpt[:850]
            f = _make_fiche(
                full_t[:125],
                body[:900],
                provenance="CATHEDRALE/gutenberg",
                echelle_defaut="HUMAIN",
                domaine_lien="Littérature classique Gutenberg",
                lien_cible=author[:80] or "Littérature classique",
                lien_rel="IMPLIQUE",
                extra_kw=["litterature", "classique", author[:24]],
            )
            if f is not None:
                yield cartouche, f, idx
    finally:
        con.close()


def iter_scifi_parquet(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    pf = pq.ParquetFile(path)
    idx = 0
    for rg in range(pf.num_row_groups):
        n_rg = pf.metadata.row_group(rg).num_rows
        if idx + n_rg <= start_row:
            idx += n_rg
            continue
        tbl = pf.read_row_group(rg, columns=["title", "author", "text"])
        for t, a, tx in zip(tbl["title"].to_pylist(), tbl["author"].to_pylist(), tbl["text"].to_pylist()):
            cur = idx
            idx += 1
            if cur < start_row:
                continue
            t_s = _clean_space(str(t or "")).strip("'\" ")
            a_s = _clean_space(str(a or "")).strip("'\" ")
            title = f"{t_s} ({a_s})" if (t_s and a_s) else t_s
            f = _make_fiche(
                title[:125],
                str(tx or "")[:850],
                provenance="CATHEDRALE/scifi_classiques",
                echelle_defaut="HUMAIN",
                domaine_lien="Science-fiction classique",
                lien_cible=a_s[:80] or "Science-fiction",
                lien_rel="ANALOGIE",
                extra_kw=["science-fiction", "litterature"],
            )
            if f is not None:
                yield cartouche, f, cur + 1


def iter_openstax_parquet(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    if not path.exists():
        return
    pf = pq.ParquetFile(path)
    idx = 0
    for rg in range(pf.num_row_groups):
        n_rg = pf.metadata.row_group(rg).num_rows
        if idx + n_rg <= start_row:
            idx += n_rg
            continue
        tbl = pf.read_row_group(rg, columns=["prompt", "text"])
        for pr, tx in zip(tbl["prompt"].to_pylist(), tbl["text"].to_pylist()):
            cur = idx
            idx += 1
            if cur < start_row:
                continue
            raw_tx = str(tx or "").strip()
            txt = _strip_md(raw_tx)
            if len(txt) < 55:
                continue
            title = _extract_paragraph_title(raw_tx)
            if len(title) < 5:
                title = _extract_paragraph_title(str(pr or ""))
            f = _make_fiche(
                title,
                txt[:900],
                provenance="CATHEDRALE/openstax",
                echelle_defaut="PHYSIQUE",
                domaine_lien="Manuels universitaires OpenStax",
                lien_cible="Manuels universitaires OpenStax",
                lien_rel="IMPLIQUE",
            )
            if f is not None:
                yield cartouche, f, cur + 1


def iter_manuels_logique_sqlite(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    """Ingère les paragraphes de manuels scientifiques/philosophiques (hors énigmes synthétiques BigBench)."""
    if not path.exists():
        return
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        cur_sql = con.execute(
            "SELECT source, kind, text FROM facts WHERE source != 'BigBench_Logique' LIMIT -1 OFFSET ?",
            (start_row,),
        )
        idx = start_row
        for src, kind, raw_tx in cur_sql:
            idx += 1
            raw_s = str(raw_tx or "").strip()
            body = _strip_md(raw_s)
            if len(body) < 35:
                continue
            title = _extract_paragraph_title(raw_s)
            if len(title) < 6:
                continue
            src_s = _clean_space(str(src or "Manuel"))
            dom = {
                "Manuel_openstax": "Manuel universitaire OpenStax",
                "Manuel_openphi": "Manuel de philosophie OpenPhi",
                "SciQ_Textbook": "Manuel de sciences SciQ",
                "QASC_Science": "Principes scientifiques QASC",
                "OpenBookQA_Principes": "Lois fondamentales des sciences",
            }.get(src_s, src_s.replace("_", " "))
            ech = "HUMAIN" if "phi" in src_s.lower() or "social" in src_s.lower() else "PHYSIQUE"
            f = _make_fiche(
                title,
                body[:850],
                provenance=f"CATHEDRALE/{src_s}",
                echelle_defaut=ech,
                domaine_lien=dom,
                lien_cible=dom,
                lien_rel="IMPLIQUE",
            )
            if f is not None:
                yield cartouche, f, idx
    finally:
        con.close()


def _parse_savoir_structure(pilier: str, source: str, contenu: str) -> Optional[Tuple[str, str, str, str, str, str, List[str]]]:
    """Retourne (concept, body, echelle, domaine, cible, rel, extra_kw) selon le schéma propre de chaque source."""
    raw = _clean_space(contenu)
    if len(raw) < 25:
        return None
    parts = [p.strip() for p in raw.split(" | ")]

    if source == "dplace_anthropologie_societes_mondiales" and len(parts) >= 5:
        soc, yr, dom, var, val = parts[0], parts[1], parts[2], parts[3], " ".join(parts[4:])
        title = f"{soc} — {var}"
        body = f"Anthropologie mondiale ({soc}, {yr}, {dom}) : {var} — {val}."
        return title, body, "MACRO", f"Anthropologie · {dom}", dom or "Anthropologie", "IMPLIQUE", ["anthropologie", soc]

    if source == "naeb_ethnobotanique_autochtone_moerman" and len(parts) >= 6:
        lat, com, fam, tribe, use = parts[1], parts[2], parts[3], parts[4], " ".join(parts[5:])
        plant = f"{com} ({lat.split('(')[0].strip()})" if com else lat[:65]
        title = f"{plant} — usage {tribe}"
        body = f"Ethnobotanique autochtone ({tribe}) : la plante {plant} (famille {fam}) est utilisée comme {use}."
        return title, body, "HUMAIN", f"Ethnobotanique · {fam}", fam or "Ethnobotanique", "RESOUT", ["ethnobotanique", tribe, fam]

    if source == "thompson_motif_index_universel" and len(parts) >= 5:
        code, sec, desc = parts[0], parts[3], " ".join(parts[4:])
        title = f"Motif {code} : {desc}"
        body = f"Index universel des motifs mythologiques et folkloriques de Stith Thompson ({sec}) : motif {code} — {desc}."
        return title, body, "HUMAIN", "Mythologie comparée (Thompson)", sec or "Mythologie comparée", "ANALOGIE", ["mythologie", "folklore"]

    if source == "berezkin_catalogue_universel" and len(parts) >= 3:
        code, mtitle, desc = parts[0], parts[1], parts[2]
        body = f"Catalogue mondial des mythes de Berezkin ({code}) : {desc}."
        return mtitle, body, "HUMAIN", "Mythologie comparée (Berezkin)", "Mythologie comparée", "ANALOGIE", ["mythe", "folklore"]

    if source == "mythes_mondiaux_massifs" and len(parts) >= 3:
        mtitle, orig, desc = parts[0], parts[1], " ".join(parts[2:])
        body = f"Récit mythologique ({orig}) : {desc}"
        return mtitle, body, "HUMAIN", f"Mythologie · {orig}", orig or "Mythologie mondiale", "ANALOGIE", ["mythe", orig]

    if source == "cathedrale_pantheon_4_tomes" and len(parts) >= 5:
        sec_t = parts[2].replace("_", " ")
        txt = _strip_md(" ".join(parts[4:]))
        title = _extract_paragraph_title(txt) or sec_t
        return title, txt, "HUMAIN", "Panthéon & traditions", sec_t[:80] or "Traditions", "IMPLIQUE", ["pantheon", "tradition"]

    if source == "wikihow_procedures_pratiques_humaines" and len(parts) >= 3:
        htitle, steps = parts[1], " ".join(parts[2:])
        return htitle, steps, "HUMAIN", "Savoir-faire pratique WikiHow", "Savoir-faire pratique", "RESOUT", ["pratique", "methode"]

    if source == "bushcraft_survie_autonomie_distillee" and len(parts) >= 2:
        q, ans = parts[0], " ".join(parts[1:])
        return q[:115], ans, "HUMAIN", "Survie et autonomie", "Survie et autonomie", "RESOUT", ["survie", "bushcraft"]

    if source == "biomimetisme_strategies_vivant_ingenierie" and len(parts) >= 4:
        org, q, ans = parts[1], parts[2], " ".join(parts[3:])
        title = f"Biomimétisme ({org}) : {q[:70]}"
        return title, ans, "MATERIEL", "Biomimétisme et ingénierie", org or "Biomimétisme", "ANALOGIE", ["biomimetisme", org]

    if source == "triz_matrice_contradictions_altshuller" and len(parts) >= 6:
        p1, p2, princ = parts[2], parts[4], parts[5]
        title = f"TRIZ : améliorer {p1} sans dégrader {p2}"
        body = f"Matrice des contradictions TRIZ d'Altshuller : résoudre la tension entre « {p1} » et « {p2} » grâce aux principes inventifs {princ}."
        return title, body, "MATERIEL", "Innovation TRIZ Altshuller", p1[:80], "RESOUT", ["triz", "innovation"]

    if source == "framenet_cadres_semantiques_cognitifs" and len(parts) >= 3:
        fname, fdef = parts[1], " ".join(parts[2:])
        return f"Cadre sémantique {fname}", fdef, "HUMAIN", "Sémantique cognitive FrameNet", "Sémantique cognitive", "IMPLIQUE", ["semantique", "framenet"]

    if source == "codex_biais_cognitifs_evolutionnaires" and len(parts) >= 5:
        bias, prob, desc = parts[1], parts[2], " ".join(parts[4:])
        return bias, f"Biais cognitif ({prob}) : {desc}", "HUMAIN", "Biais cognitifs", prob or "Cognition", "CAUSE", ["biais", "cognition"]

    if source == "unesco_patrimoine_immateriel_mondial" and len(parts) >= 4:
        tfr, ten, yr, ctry = parts[0], parts[1], parts[2], parts[3]
        title = tfr or ten
        body = f"Patrimoine culturel immatériel de l'UNESCO ({yr}, {ctry}) : {tfr} — {ten}."
        return title, body, "MACRO", "Patrimoine mondial UNESCO", ctry or "Patrimoine UNESCO", "IMPLIQUE", ["unesco", "patrimoine"]

    if source == "agriculture_regeneratrice_souveraine" and len(parts) >= 4:
        prob, acts, res = parts[1], parts[2], parts[3]
        return prob[:115], f"Problème agronomique : {prob}. Pratiques : {acts}. Résultat attendu : {res}.", "HUMAIN", "Agriculture régénératrice", "Agriculture régénératrice", "RESOUT", ["agriculture", "sol"]

    if source == "technovelgy_inventions_scifi_brevets" and len(parts) >= 5:
        desc, book, auth, yr = parts[1], parts[2], parts[3], parts[4]
        return desc[:105], f"Concept prospectif SF ({book}, {auth}, {yr}) : {desc}", "MATERIEL", "Inventions prospectives SF", book or "Science-fiction", "ANALOGIE", ["prospective", "invention"]

    if source == "seshat_cliodynamique_civilisations_turchin" and len(parts) >= 5:
        reg, pol, yr, val = parts[1], parts[2], parts[3], parts[4]
        title = f"Cliodynamique Seshat : {reg} ({pol}, an {yr})"
        body = f"Base historique Seshat : région {reg}, entité politique {pol}, époque {yr}, indice de complexité sociale {val}."
        return title, body, "MACRO", "Histoire quantitative Seshat", reg or "Histoire", "IMPLIQUE", ["histoire", "civilisation"]

    if source == "geopolitique_conflits_regimes_cow_ucdp" and len(parts) >= 4:
        # Ne garder que les entrées géopolitiques porteuses d'événements significatifs (éviter bruit cow_warCount: 0 pur)
        det = " ".join(parts[3:])
        if "cow_warCount: 0" in det and "cow_IsInitiator: 0" in det:
            return None
        yr = parts[1]
        m_c = re.search(r"country:\s*([^,|]+)", det)
        ctry = m_c.group(1).strip() if m_c else parts[2]
        title = f"Géopolitique {ctry} ({yr})"
        return title, f"Données historiques de conflits COW/UCDP ({ctry}, {yr}) : {det[:650]}", "MACRO", "Géopolitique et conflits", ctry, "CAUSE", ["geopolitique", "histoire"]

    if pilier == "04_Ingenierie_Brevets_USPTO":
        title = _extract_paragraph_title(raw)
        if len(title) < 8:
            return None
        return title, raw, "MATERIEL", "Ingénierie et brevets USPTO", "Ingénierie et brevets", "RESOUT", ["brevet", "ingenierie"]

    if pilier == "05_Preuves_Formelles_Lean4":
        title = _extract_paragraph_title(raw)
        return title, raw, "CODE", "Preuves formelles Lean 4", "Logique formelle", "IMPLIQUE", ["lean4", "preuve"]

    # Fallback propre pour autres sous-sources textuelles saines (Theoi, Épopées, etc.)
    clean = _strip_md(raw)
    title = _extract_paragraph_title(clean)
    if len(title) < 5:
        return None
    dom = pilier.replace("_", " ")
    return title, clean, "HUMAIN", dom, dom, "IMPLIQUE", [source[:24]]


def iter_savoirs_structures_sqlite(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    """Ingère les piliers non-médicaux à haute valeur humaine de `cathedrale_savoirs_structures.db`."""
    if not path.exists():
        return
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        # Exclure redondances médicales, tables brutes de fonctions GitHub, PFAF déjà ingéré en full, et JSON brut bushcraft_cot
        cur_sql = con.execute(
            "SELECT pilier, source, contenu FROM savoirs "
            "WHERE pilier NOT IN ('03_Vivant_PubMed_BioRxiv', '14_Invariants_Architecturaux_GitHub') "
            "  AND source NOT IN ('pfaf_plantes_utiles_resilience', 'mit_ocw_transcripts_massive', 'bushcraft_cot_raisonnement_survie') "
            "LIMIT -1 OFFSET ?",
            (start_row,),
        )
        idx = start_row
        for pilier, source, contenu in cur_sql:
            idx += 1
            parsed = _parse_savoir_structure(str(pilier or ""), str(source or ""), str(contenu or ""))
            if parsed is None:
                continue
            title, body, ech, dom, cible, rel, extra_kw = parsed
            f = _make_fiche(
                title,
                body[:850],
                provenance=f"CATHEDRALE/{source}",
                echelle_defaut=ech,
                domaine_lien=dom,
                lien_cible=cible,
                lien_rel=rel,
                extra_kw=extra_kw,
            )
            if f is not None:
                yield cartouche, f, idx
    finally:
        con.close()


def iter_imaginaire_sqlite(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    """Ingère littérature classique, science-fiction, songes et Temporia (sans redondance mythes)."""
    if not path.exists():
        return
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        cur_sql = con.execute(
            "SELECT registre, source, extrait FROM imaginaire WHERE registre != 'MYTHES_ARCHETYPES' LIMIT -1 OFFSET ?",
            (start_row,),
        )
        idx = start_row
        for reg, src, ext in cur_sql:
            idx += 1
            reg_s = _clean_space(str(reg or ""))
            src_s = _clean_space(str(src or "")).replace("_", " ")
            body = _strip_md(str(ext or ""))
            if len(body) < 40:
                continue
            lead = _extract_paragraph_title(body)
            title = f"{src_s[:55]} — {lead[:62]}" if (src_s and lead) else (lead or src_s)
            f = _make_fiche(
                title,
                body[:850],
                provenance=f"CATHEDRALE/imaginaire:{reg_s}",
                echelle_defaut="HUMAIN",
                domaine_lien=f"Imaginaire · {reg_s}",
                lien_cible=src_s[:80] or reg_s,
                lien_rel="ANALOGIE",
                extra_kw=[reg_s.lower()],
            )
            if f is not None:
                yield cartouche, f, idx
    finally:
        con.close()


def iter_generics_grouped_sqlite(path: pathlib.Path, cartouche: str, start_row: int = 0) -> Iterator[Tuple[str, FicheConcept2D, int]]:
    """Fusionne les propositions de sens commun (GenericsKB + ATOMIC) en fiches CDDI denses et causales.

    - GKB:* (savoir général sur les concepts du monde) : groupé par `term` -> jusqu'à 6 faits fusionnés
      en 1 fiche encyclopédique ultra-dense par concept (~135 000 concepts).
    - ATOMIC:* (causalité quotidienne & usages d'objets) : groupé par `(term, source)` -> relations
      CAUSE / RESOUT / IMPLIQUE riches sur le quotidien humain (~200 000+ fiches).
    """
    if not path.exists():
        return
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        # Phase 1 : GenericsKB groupé par terme (via ORDER BY term, score DESC en SQLite)
        # Note : pour éviter un gros tri temporaire sur 1,3M lignes, on agrège en streaming Python
        # dans un dict léger (~154k termes, < 180 Mo RAM) avec top-6 phrases par groupe.
        gkb_groups: Dict[str, List[Tuple[float, str]]] = collections.defaultdict(list)
        atomic_groups: Dict[Tuple[str, str], List[Tuple[float, str]]] = collections.defaultdict(list)

        for term, src, score, sent in con.execute("SELECT term, source, score, sentence FROM props"):
            t = _clean_space(str(term or ""))
            s = _clean_space(str(sent or ""))
            if len(t) < 2 or len(s) < 16:
                continue
            sc = float(score or 0.0)
            src_s = str(src or "")
            if src_s.startswith("ATOMIC:"):
                key = (t, src_s)
                bucket = atomic_groups[key]
                if len(bucket) < 4:
                    bucket.append((sc, s))
            else:
                bucket = gkb_groups[t]
                if len(bucket) < 6:
                    bucket.append((sc, s))
                elif sc > bucket[-1][0]:
                    bucket[-1] = (sc, s)
                    bucket.sort(key=lambda x: -x[0])

        idx = 0
        for term, items in gkb_groups.items():
            idx += 1
            if idx <= start_row:
                continue
            items.sort(key=lambda x: -x[0])
            sents: List[str] = []
            seen_s: Set[str] = set()
            for _sc, sent in items:
                ns = norm_ascii(sent)
                if ns not in seen_s:
                    seen_s.add(ns)
                    sents.append(sent)
            if not sents:
                continue
            dims = sents[:2]
            dets = sents[2:4]
            inds = sents[4:6]
            body = " ".join(sents)
            f = _make_fiche(
                term,
                body,
                provenance="CATHEDRALE/generics_kb",
                echelle_defaut="HUMAIN",
                domaine_lien="Sens commun & connaissances générales",
                lien_cible="Sens commun",
                lien_rel="IMPLIQUE",
                dims_override=dims,
                dets_override=dets,
                inds_override=inds,
            )
            if f is not None:
                yield cartouche, f, idx

        _atomic_rel_map = {
            "ATOMIC:ObjectUse": ("Usage pratique", "RESOUT"),
            "ATOMIC:xEffect": ("Effet sur l'acteur", "CAUSE"),
            "ATOMIC:oEffect": ("Effet sur autrui", "CAUSE"),
            "ATOMIC:Causes": ("Causalité quotidienne", "CAUSE"),
            "ATOMIC:AtLocation": ("Lieu typique", "IMPLIQUE"),
            "ATOMIC:HasSubEvent": ("Étape associée", "IMPLIQUE"),
            "ATOMIC:CapableOf": ("Capacité", "IMPLIQUE"),
            "ATOMIC:HasProperty": ("Propriété", "IMPLIQUE"),
            "ATOMIC:MadeUpOf": ("Composition", "IMPLIQUE"),
        }
        for (term, src_s), items in atomic_groups.items():
            idx += 1
            if idx <= start_row:
                continue
            rel_label, rel_2d = _atomic_rel_map.get(src_s, ("Sens commun", "IMPLIQUE"))
            sents = list(dict.fromkeys(s for _sc, s in items))
            if not sents:
                continue
            title = f"{term} — {rel_label}"
            body = " ".join(sents)
            f = _make_fiche(
                title,
                body,
                provenance=f"CATHEDRALE/{src_s}",
                echelle_defaut="HUMAIN",
                domaine_lien=f"Vie quotidienne · {rel_label}",
                lien_cible=term[:80],
                lien_rel=rel_2d,
                dims_override=sents[:2],
                dets_override=sents[2:4],
                inds_override=[],
            )
            if f is not None:
                yield "cathedrale_atomic_quotidien", f, idx
    finally:
        con.close()


# ==============================================================================
# PLAN DES SOURCES LOCALES SAINES (100 % OFFLINE -> GRAVÉ PERMANENT SUR C:)
# ==============================================================================

def build_local_sources_plan() -> List[Tuple[str, Callable[[int], Iterator[Tuple[str, FicheConcept2D, int]]]]]:
    wiki_dir = CATHEDRALE_ROOT / "15_Encyclopedie_Wikipedia_Souveraine" / "data"
    man_dir = CATHEDRALE_ROOT / "17_Manuels_Sciences_et_Logique" / "data"
    mit_dir = CATHEDRALE_ROOT / "07_MIT_Science_et_Cybernetique" / "data"
    pfaf_p = CATHEDRALE_ROOT / "09_Savoirs_Pratiques_et_Traditions" / "sources" / "pfaf_data.sqlite"
    gut_p = CATHEDRALE_ROOT / "06_Temps_Profond_Gutenberg" / "gutenberg_souverain.db"

    return [
        ("wiki_fr", lambda st: iter_wikipedia_parquet(wiki_dir / "wikipedia_fr_coeur.parquet", "cathedrale_wiki_fr", "CATHEDRALE/wikipedia_fr", "Encyclopédie Wikipédia FR", st)),
        ("wiki_simple_en", lambda st: iter_wikipedia_parquet(wiki_dir / "wikipedia_simple_en.parquet", "cathedrale_wiki_simple_en", "CATHEDRALE/wikipedia_simple_en", "Encyclopédie Wikipédia EN", st)),
        ("openphi", lambda st: iter_openphi_parquet(man_dir / "openphi_0.parquet", "cathedrale_openphi", st)),
        ("mit_ocw", lambda st: iter_mit_ocw_parquet(mit_dir / "mit_ocw_transcripts_massive.parquet", "cathedrale_mit_ocw", st)),
        ("scienceqa", lambda st: iter_scienceqa_parquet(man_dir / "scienceqa_0.parquet", "cathedrale_scienceqa", st)),
        ("pfaf_botanique", lambda st: iter_pfaf_sqlite(pfaf_p, "cathedrale_botanique_pfaf", st)),
        ("gutenberg_classiques", lambda st: iter_gutenberg_sqlite(gut_p, "cathedrale_gutenberg", st)),
        ("scifi_classiques", lambda st: iter_scifi_parquet(mit_dir / "scifi_classiques_massifs.parquet", "cathedrale_scifi", st)),
        ("openstax_0", lambda st: iter_openstax_parquet(man_dir / "openstax_0.parquet", "cathedrale_openstax", st)),
        ("openstax_1", lambda st: iter_openstax_parquet(man_dir / "openstax_1.parquet", "cathedrale_openstax", st)),
        ("manuels_logique", lambda st: iter_manuels_logique_sqlite(SHARDS_D / "cathedrale_manuels_logique.db", "cathedrale_manuels_logique", st)),
        ("savoirs_structures", lambda st: iter_savoirs_structures_sqlite(BASES_C / "cathedrale_savoirs_structures.db", "cathedrale_savoirs", st)),
        ("imaginaire", lambda st: iter_imaginaire_sqlite(SHARDS_D / "cathedrale_imaginaire_litteraire.db", "cathedrale_imaginaire", st)),
        ("generics_atomic", lambda st: iter_generics_grouped_sqlite(BASES_C / "cathedrale_generics_atomic.db", "cathedrale_generics", st)),
    ]


# ==============================================================================
# SMOKE-TEST RAPIDE EN MÉMOIRE (ZÉRO ÉCRITURE DISQUE)
# ==============================================================================

def run_smoke_test(n_per_source: int = 200) -> int:
    print("=" * 96)
    print(f"🧪 SMOKE-TEST GRAVEUR HAUTE VITESSE ({n_per_source} échantillons/source, 0 écriture disque)")
    print("=" * 96)
    plan = build_local_sources_plan()
    all_ok = True
    for src_name, factory in plan:
        t0 = time.perf_counter()
        valid = 0
        uniq_c: Set[bytes] = set()
        samples: List[str] = []
        for _cart, fiche, _off in factory(0):
            ok, errs = fiche.validate()
            if not ok:
                print(f"  ❌ {src_name}: INVALID fiche {fiche.concept!r} -> {errs}")
                all_ok = False
                break
            valid += 1
            uniq_c.add(_h8(norm_ascii(fiche.concept)))
            if len(samples) < 2:
                samples.append(f"{fiche.concept[:55]} [{fiche.horizontal[0].relation}->{fiche.horizontal[0].cible[:28]}]")
            if valid >= n_per_source:
                break
        dt = time.perf_counter() - t0
        ratio = (100.0 * len(uniq_c) / max(1, valid))
        flag = "✅" if (valid > 0 and ratio >= 70.0) else "⚠️"
        if valid == 0 or ratio < 50.0:
            all_ok = False
        print(f"  {flag} {src_name:22s} : {valid:4d} valides | unicité={ratio:5.1f}% | {dt:4.2f}s | ex: {' ; '.join(samples)}")
    print("=" * 96)
    print("RÉSULTAT SMOKE-TEST :", "PASS 100 %" if all_ok else "ATTENTION — vérifie les alertes ci-dessus")
    return 0 if all_ok else 1


# ==============================================================================
# MODE 1 : GRAVURE LOCALE HAUTE VITESSE (PALIER B -> 100 % AUTONOME SUR C:)
# ==============================================================================

def run_local_high_speed(
    store_dir: pathlib.Path,
    cible_totale: int,
    batch_size: int = 16000,
    reset_checkpoint: bool = False,
) -> int:
    t0 = time.perf_counter()
    ckpt_path = store_dir / "checkpoint_graveur_hv.json"
    rapport_path = store_dir / "rapport_graveur_hv.json"

    ckpt: Dict[str, int] = {}
    if ckpt_path.exists() and not reset_checkpoint:
        try:
            ckpt = json.loads(ckpt_path.read_text(encoding="utf-8"))
        except Exception:
            ckpt = {}

    sub = SubstratConceptuelMmap(store_dir, dim=256, slots_per_shard=4096, lru_cap=2048)
    # Optimisations SQLite WAL sûres pour l'ingestion haute vitesse (512 Mo cache + mmap 4 Go)
    for pragma in (
        "PRAGMA synchronous = NORMAL",
        "PRAGMA cache_size = -524288",
        "PRAGMA mmap_size = 4294967296",
        "PRAGMA temp_store = MEMORY",
        "PRAGMA journal_size_limit = 134217728",
    ):
        try:
            sub._conn.execute(pragma)
        except Exception:
            pass

    st_av = sub.stats()
    total_avant = int(st_av["total_fiches_mpos"])
    or_avant = int((st_av.get("par_tier") or {}).get("OR", 0))
    cible_nouvelles = max(0, cible_totale - total_avant)

    print("=" * 98)
    print(
        f"⚡ GRAVEUR HAUTE VITESSE ALIX (0 TOKEN · 100 % C:) | Départ: {total_avant:,} fiches ({or_avant} OR) "
        f"-> Cible: {cible_totale:,} (+{cible_nouvelles:,}) | batch={batch_size:,}"
    )
    print("=" * 98, flush=True)
    if cible_nouvelles <= 0:
        print("Cible déjà atteinte ! Rien à graver.")
        sub.close()
        return 0

    t_ded = time.perf_counter()
    existing_fids: Set[bytes] = set()
    existing_cnorms: Set[bytes] = set()
    for fid, cnorm in sub._conn.execute("SELECT fiche_id, concept_norm FROM fiches"):
        existing_fids.add(_h8(fid))
        existing_cnorms.add(_h8(cnorm))
    print(f"🔎 Index déduplication chargé ({len(existing_fids):,} clés en {time.perf_counter() - t_ded:.1f}s)", flush=True)

    sources_plan = build_local_sources_plan()
    graves = 0
    doublons = 0
    proteges_or = 0
    par_cart: Dict[str, int] = collections.defaultdict(int)
    batch: List[Tuple[str, FicheConcept2D]] = []
    next_log = 50000

    def _flush() -> None:
        nonlocal graves, proteges_or
        if not batch:
            return
        res = sub.graver_lot_rapide_seuil(batch)
        graves += int(res["new"])
        proteges_or += int(res["proteges_or"])
        for cart, _f in batch:
            par_cart[cart] += 1
        batch.clear()

    def _save_state(statut: str, src_courante: str) -> None:
        dt = max(0.1, time.perf_counter() - t0)
        rate = graves / dt
        ckpt_path.write_text(json.dumps(ckpt, indent=2), encoding="utf-8")
        rep = {
            "statut": statut,
            "mode": "local",
            "source_courante": src_courante,
            "total_avant": total_avant,
            "total_actuel": total_avant + graves,
            "graves_nouvelles": graves,
            "cible_totale": cible_totale,
            "doublons_evites": doublons,
            "proteges_or": proteges_or,
            "shards_mpos": sub.mem_pos.n_shards,
            "debit_fiches_par_sec": round(rate, 1),
            "elapsed_s": round(dt, 1),
            "par_cartouche": dict(sorted(par_cart.items(), key=lambda kv: -kv[1])),
        }
        rapport_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        for src_name, factory in sources_plan:
            if graves >= cible_nouvelles:
                break
            start_off = int(ckpt.get(src_name, 0))
            if start_off == -1:
                print(f"⏭️ Source `{src_name}` déjà terminée (checkpoint).", flush=True)
                continue
            t_src = time.perf_counter()
            print(f"▶ Source `{src_name}` (reprise offset={start_off:,})...", flush=True)
            src_added = 0
            src_dup = 0
            last_off = start_off
            for cart, fiche, new_off in factory(start_off):
                last_off = new_off
                hfid = _h8(fiche.fiche_id)
                hcn = _h8(norm_ascii(fiche.concept))
                if hfid in existing_fids or hcn in existing_cnorms:
                    doublons += 1
                    src_dup += 1
                    continue
                existing_fids.add(hfid)
                existing_cnorms.add(hcn)
                batch.append((cart, fiche))
                src_added += 1

                if len(batch) >= batch_size or (graves + len(batch) >= cible_nouvelles):
                    _flush()
                    ckpt[src_name] = last_off

                if graves >= next_log:
                    dt = max(0.1, time.perf_counter() - t0)
                    rate = graves / dt
                    eta_m = max(0.0, (cible_nouvelles - graves) / max(1.0, rate)) / 60.0
                    print(
                        f"  [+{graves:8,d}/{cible_nouvelles:,d}] TOTAL={total_avant + graves:9,d} "
                        f"| {sub.mem_pos.n_shards:4d} shards | {rate:6.0f} f/s | ETA {eta_m:4.1f}m | src={src_name}",
                        flush=True,
                    )
                    _save_state("EN_COURS", src_name)
                    next_log += 50000

                if graves >= cible_nouvelles:
                    break

            _flush()
            ckpt[src_name] = last_off if graves >= cible_nouvelles else -1
            _save_state("EN_COURS", src_name)
            dt_src = max(0.1, time.perf_counter() - t_src)
            print(
                f"  ✓ `{src_name}` : +{src_added:,} gravées ({src_dup:,} doublons) en {dt_src:.1f}s "
                f"({src_added/dt_src:.0f} f/s) | TOTAL={total_avant + graves:,}",
                flush=True,
            )

        _flush()
        print("🧹 Consolidation SQLite (ANALYZE + checkpoint WAL)...", flush=True)
        try:
            sub._conn.execute("ANALYZE")
            sub._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass

        st_fin = sub.stats()
        or_apres = int((st_fin.get("par_tier") or {}).get("OR", 0))
        dt_tot = time.perf_counter() - t0
        _save_state("TERMINE", "FIN")
        print("=" * 98)
        print(
            f"🏆 GRAVURE LOCALE HAUTE VITESSE TERMINÉE : +{graves:,} nouvelles fiches en {dt_tot:.1f}s ({graves/max(0.1,dt_tot):.0f} f/s)\n"
            f"📦 Substrat C: vivant : {st_fin['total_fiches_mpos']:,} fiches ({st_fin['mmap_pos_shards']} shards .mmap) "
            f"| OR={or_apres}/{or_avant} (intact={or_apres == or_avant}) | doublons évités={doublons:,}"
        )
        for k, v in sorted(par_cart.items(), key=lambda kv: -kv[1]):
            print(f"     • {k:30s} : +{v:8,d}")
        print("=" * 98, flush=True)
        return 0
    except KeyboardInterrupt:
        _flush()
        _save_state("INTERROMPU_PROPREMENT", "CTRL_C")
        print("\n🌙 Interruption propre : checkpoint sauvegardé, zéro corruption.")
        return 0
    finally:
        sub.close()


# ==============================================================================
# MODE 2 : MOISSON WEB RÉÉQUILIBRÉE EN CONTINU (ZÉRO SPAM MÉDICAL · VERS 5M–10M+)
# ==============================================================================

def run_web_equilibre(store_dir: pathlib.Path, cible_totale: int, passe: int = 1) -> int:
    """Moisson web diversifiée 100 % 0-token priorisant culture générale, encyclopédies, SHS et STEM.

    Exclut volontairement PubMed/Europe PMC pour garder le substrat équilibré au fil des millions.
    """
    import professeur_cap_1million_0token as p1m

    t0 = time.perf_counter()
    sub = SubstratConceptuelMmap(store_dir, dim=256, slots_per_shard=4096, lru_cap=2048)
    for pragma in ("PRAGMA synchronous = NORMAL", "PRAGMA cache_size = -262144", "PRAGMA temp_store = MEMORY"):
        try:
            sub._conn.execute(pragma)
        except Exception:
            pass

    st_av = sub.stats()
    total_avant = int(st_av["total_fiches_mpos"])
    or_avant = int((st_av.get("par_tier") or {}).get("OR", 0))
    cible_nouvelles = max(0, cible_totale - total_avant)
    if cible_nouvelles <= 0:
        print(f"✅ Cap web déjà atteint : {total_avant:,} >= {cible_totale:,}.")
        sub.close()
        return 0

    print(f"🔎 Chargement index déduplication web ({total_avant:,} fiches)...", flush=True)
    existing_fids = {_h8(r[0]) for r in sub._conn.execute("SELECT fiche_id FROM fiches")}
    existing_cnorms = {_h8(r[0]) for r in sub._conn.execute("SELECT concept_norm FROM fiches")}

    all_letters = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    shift = (max(1, passe) - 1) * 5
    wiki_fr_starts = [all_letters[(i + shift) % 26] for i in range(0, 26, 2)]
    wiki_en_starts = [all_letters[(i + shift + 1) % 26] for i in range(0, 26, 2)]
    hal_dir = "asc" if (passe % 2 == 0) else "desc"

    out_q: "queue.Queue[Tuple[str, FicheConcept2D]]" = queue.Queue(maxsize=12000)
    stop_ev = threading.Event()
    per_cap = max(50000, cible_nouvelles // 4)

    threads = [
        threading.Thread(target=p1m.prod_wiki_allpages, args=("fr.wikipedia.org", wiki_fr_starts, "web_wiki_fr_equilibre", "WIKIPEDIA_FR_EQ", out_q, stop_ev, per_cap), name="wiki_fr_eq", daemon=True),
        threading.Thread(target=p1m.prod_wiki_allpages, args=("en.wikipedia.org", wiki_en_starts, "web_wiki_en_equilibre", "WIKIPEDIA_EN_EQ", out_q, stop_ev, per_cap), name="wiki_en_eq", daemon=True),
        threading.Thread(target=p1m.prod_wiktionary_fr, args=(out_q, stop_ev, per_cap), name="wiktionary_fr_eq", daemon=True),
        threading.Thread(target=p1m.prod_hal, args=(p1m.HAL_PART_B, out_q, stop_ev, per_cap, hal_dir), name="hal_shs_fr", daemon=True),
        threading.Thread(target=p1m.prod_hal, args=(p1m.HAL_THESES_FR, out_q, stop_ev, per_cap, "desc", "docType_s:THESE"), name="hal_theses_fr", daemon=True),
        threading.Thread(target=p1m.prod_doaj, args=(out_q, stop_ev, per_cap), name="doaj_eq", daemon=True),
        threading.Thread(target=p1m.prod_crossref, args=(p1m.CROSSREF_PART_B, out_q, stop_ev, per_cap), name="crossref_shs", daemon=True),
        threading.Thread(target=p1m.prod_arxiv, args=(out_q, stop_ev, per_cap, (passe - 1) * 2000), name="arxiv_stem", daemon=True),
        threading.Thread(target=p1m.prod_practical_and_grokipedia, args=(out_q, stop_ev, per_cap), name="practical_grok", daemon=True),
    ]

    print("=" * 98)
    print(
        f"🌐 GRAVEUR WEB RÉÉQUILIBRÉ (0 TOKEN · ZÉRO SPAM MÉDICAL) | Passe {passe}\n"
        f"   Départ : {total_avant:,} fiches ({or_avant} OR) -> Cible : {cible_totale:,} (+{cible_nouvelles:,})\n"
        f"   9 flux culturels/encyclopédiques/STEM : Wikipédia FR & EN, Wiktionnaire FR, HAL SHS & Thèses, DOAJ, CrossRef, arXiv, StackExchange/Grokipedia"
    )
    print("=" * 98, flush=True)

    for th in threads:
        th.start()

    graves = 0
    doublons = 0
    proteges_or = 0
    par_cart: Dict[str, int] = collections.defaultdict(int)
    batch: List[Tuple[str, FicheConcept2D]] = []
    batch_size = 2000
    next_log = 10000
    rapport_path = store_dir / "rapport_graveur_web.json"

    def _flush() -> None:
        nonlocal graves, proteges_or
        if not batch:
            return
        res = sub.graver_lot_rapide_seuil(batch)
        graves += int(res["new"])
        proteges_or += int(res["proteges_or"])
        for cart, _f in batch:
            par_cart[cart] += 1
        batch.clear()

    def _save(statut: str) -> None:
        dt = max(0.1, time.perf_counter() - t0)
        rep = {
            "statut": statut,
            "mode": "web_equilibre",
            "passe": passe,
            "total_actuel": total_avant + graves,
            "graves_nouvelles": graves,
            "cible_totale": cible_totale,
            "doublons_evites": doublons,
            "proteges_or": proteges_or,
            "shards_mpos": sub.mem_pos.n_shards,
            "debit_fiches_par_sec": round(graves / dt, 1),
            "elapsed_s": round(dt, 1),
            "par_cartouche": dict(sorted(par_cart.items(), key=lambda kv: -kv[1])),
            "threads_actifs": [th.name for th in threads if th.is_alive()],
        }
        rapport_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        while graves + len(batch) < cible_nouvelles:
            try:
                cart, fiche = out_q.get(timeout=2.0)
            except queue.Empty:
                if batch:
                    _flush()
                if not any(th.is_alive() for th in threads):
                    break
                continue
            hfid = _h8(fiche.fiche_id)
            hcn = _h8(norm_ascii(fiche.concept))
            if hfid in existing_fids or hcn in existing_cnorms:
                doublons += 1
                continue
            existing_fids.add(hfid)
            existing_cnorms.add(hcn)
            batch.append((cart, fiche))
            if len(batch) >= batch_size or (graves + len(batch) >= cible_nouvelles):
                _flush()
            if graves >= next_log:
                dt = max(0.1, time.perf_counter() - t0)
                rate = graves / dt
                print(
                    f"  [+{graves:7,d}/{cible_nouvelles:,d}] TOTAL={total_avant + graves:9,d} "
                    f"| {sub.mem_pos.n_shards:4d} shards | {rate:5.1f} f/s",
                    flush=True,
                )
                _save("EN_COURS")
                next_log += 10000

        _flush()
        stop_ev.set()
        for th in threads:
            th.join(timeout=3.0)
        try:
            sub._conn.execute("ANALYZE")
            sub._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass
        _save("TERMINE")
        st_fin = sub.stats()
        or_apres = int((st_fin.get("par_tier") or {}).get("OR", 0))
        print(
            f"🏆 MOISSON WEB TERMINÉE : +{graves:,} fiches | TOTAL={st_fin['total_fiches_mpos']:,} "
            f"| OR={or_apres}/{or_avant} (intact={or_apres == or_avant})",
            flush=True,
        )
        return 0
    except KeyboardInterrupt:
        _flush()
        stop_ev.set()
        _save("INTERROMPU_PROPREMENT")
        print("\n🌙 Moisson web interrompue proprement : tout est sauvegardé.")
        return 0
    finally:
        sub.close()


# ==============================================================================
# MODE 3 : WIKIMÉDIA PARQUET HAUTE VITESSE (FR + EN ENTRELACÉ -> 5M à 10M+ FICHES)
# ==============================================================================

def _download_parquet_resilient(url: str, dest: pathlib.Path, retries: int = 3) -> bool:
    """Télécharge un shard Parquet officiel Wikimedia avec reprise/validation atomique."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".parquet.part")
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AlixLogomate/2.0 (Sovereign Encyclopedia Engraver)"})
            with urllib.request.urlopen(req, timeout=180) as resp:
                expected = int(resp.headers.get("Content-Length") or "0")
                got = 0
                with tmp.open("wb") as fout:
                    while True:
                        chunk = resp.read(1024 * 1024)
                        if not chunk:
                            break
                        fout.write(chunk)
                        got += len(chunk)
            if expected > 0 and got < expected:
                raise IOError(f"Téléchargement incomplet ({got}/{expected} octets)")
            # Validation rapide du pied de fichier Parquet
            pq.ParquetFile(tmp)
            if dest.exists():
                dest.unlink()
            tmp.rename(dest)
            return True
        except Exception as exc:
            print(f"  ⚠️ Essai {attempt}/{retries} échoué pour {dest.name}: {exc}", flush=True)
            if tmp.exists():
                try:
                    tmp.unlink()
                except Exception:
                    pass
            time.sleep(2.0 * attempt)
    return False


def run_wiki_stream_high_speed(
    store_dir: pathlib.Path,
    cible_totale: int,
    batch_size: int = 20000,
    reset_checkpoint: bool = False,
) -> int:
    """Grave les shards Parquet officiels Wikimedia (FR + EN entrelacés, page_id fondateurs en premier).

    Couvre jusqu'à ~8,9 millions d'articles encyclopédiques (17 shards FR + 41 shards EN)
    à ~300–600 fiches/s, sans aucune limite d'API ni spam médical, et supprime chaque shard
    temporaire immédiatement après gravure pour garder le disque C: propre.
    """
    t0 = time.perf_counter()
    ckpt_path = store_dir / "checkpoint_graveur_wiki_hv.json"
    rapport_path = store_dir / "rapport_graveur_wiki_hv.json"
    cache_dir = store_dir / "_cache_wiki_parquet"
    cache_dir.mkdir(parents=True, exist_ok=True)

    ckpt: Dict[str, int] = {}
    if ckpt_path.exists() and not reset_checkpoint:
        try:
            ckpt = json.loads(ckpt_path.read_text(encoding="utf-8"))
        except Exception:
            ckpt = {}

    # Récupérer les listes officielles de shards Parquet (17 FR + 41 EN)
    def _fetch_urls(cfg: str) -> List[str]:
        u = f"https://huggingface.co/api/datasets/wikimedia/wikipedia/parquet/{cfg}/train"
        req = urllib.request.Request(u, headers={"User-Agent": "AlixLogomate/2.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))

    fr_urls = _fetch_urls("20231101.fr")
    en_urls = _fetch_urls("20231101.en")

    # Plan entrelacé 50/50 EN + FR (skip FR shard 0 déjà 100 % gravé dans wikipedia_fr_coeur.parquet)
    shard_plan: List[Tuple[str, str, str, str, str]] = []
    max_len = max(len(en_urls), max(0, len(fr_urls) - 1))
    for i in range(max_len):
        if i < len(en_urls):
            shard_plan.append((f"en_{i:02d}", en_urls[i], "web_wiki_en_equilibre", f"WIKIMEDIA_EN_S{i:02d}", "Encyclopédie Wikipédia EN"))
        fr_idx = i + 1  # shard 0 FR déjà dans Palier B
        if fr_idx < len(fr_urls):
            shard_plan.append((f"fr_{fr_idx:02d}", fr_urls[fr_idx], "web_wiki_fr_equilibre", f"WIKIMEDIA_FR_S{fr_idx:02d}", "Encyclopédie Wikipédia FR"))

    sub = SubstratConceptuelMmap(store_dir, dim=256, slots_per_shard=4096, lru_cap=2048)
    for pragma in (
        "PRAGMA synchronous = NORMAL",
        "PRAGMA cache_size = -1048576",
        "PRAGMA mmap_size = 8589934592",
        "PRAGMA temp_store = MEMORY",
        "PRAGMA journal_size_limit = 268435456",
    ):
        try:
            sub._conn.execute(pragma)
        except Exception:
            pass

    st_av = sub.stats()
    total_avant = int(st_av["total_fiches_mpos"])
    or_avant = int((st_av.get("par_tier") or {}).get("OR", 0))
    cible_nouvelles = max(0, cible_totale - total_avant)

    print("=" * 98)
    print(
        f"⚡ GRAVEUR WIKIMÉDIA PARQUET 0-TOKEN (FR + EN ENTRELACÉ · 100 % C:)\n"
        f"   Départ : {total_avant:,} fiches ({or_avant} OR) -> Cible : {cible_totale:,} (+{cible_nouvelles:,}) | batch={batch_size:,}"
    )
    print("=" * 98, flush=True)
    if cible_nouvelles <= 0:
        print("Cible déjà atteinte ! Rien à graver.")
        sub.close()
        return 0

    t_ded = time.perf_counter()
    existing_fids: Set[bytes] = set()
    existing_cnorms: Set[bytes] = set()
    for fid, cnorm in sub._conn.execute("SELECT fiche_id, concept_norm FROM fiches"):
        existing_fids.add(_h8(fid))
        existing_cnorms.add(_h8(cnorm))
    print(f"🔎 Index déduplication chargé ({len(existing_fids):,} clés en {time.perf_counter() - t_ded:.1f}s)", flush=True)

    graves = 0
    doublons = 0
    proteges_or = 0
    par_cart: Dict[str, int] = collections.defaultdict(int)
    batch: List[Tuple[str, FicheConcept2D]] = []
    next_log = 60000

    def _flush() -> None:
        nonlocal graves, proteges_or
        if not batch:
            return
        res = sub.graver_lot_rapide_seuil(batch)
        graves += int(res["new"])
        proteges_or += int(res["proteges_or"])
        for cart, _f in batch:
            par_cart[cart] += 1
        batch.clear()

    def _save_state(statut: str, shard_courant: str) -> None:
        dt = max(0.1, time.perf_counter() - t0)
        rate = graves / dt
        ckpt_path.write_text(json.dumps(ckpt, indent=2), encoding="utf-8")
        rep = {
            "statut": statut,
            "mode": "wiki-stream",
            "shard_courant": shard_courant,
            "total_avant": total_avant,
            "total_actuel": total_avant + graves,
            "graves_nouvelles": graves,
            "cible_totale": cible_totale,
            "doublons_evites": doublons,
            "proteges_or": proteges_or,
            "shards_mpos": sub.mem_pos.n_shards,
            "debit_fiches_par_sec": round(rate, 1),
            "elapsed_s": round(dt, 1),
            "par_cartouche": dict(sorted(par_cart.items(), key=lambda kv: -kv[1])),
        }
        rapport_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")

    # Préchargement asynchrone du shard suivant pendant la gravure du shard courant
    pending_shards = [item for item in shard_plan if int(ckpt.get(item[0], 0)) != -1]
    prefetch_threads: Dict[str, threading.Thread] = {}

    def _start_prefetch(idx_in_pending: int) -> None:
        if idx_in_pending >= len(pending_shards):
            return
        s_key, s_url, *_ = pending_shards[idx_in_pending]
        dest = cache_dir / f"{s_key}.parquet"
        if dest.exists() or s_key in prefetch_threads:
            return
        th = threading.Thread(target=_download_parquet_resilient, args=(s_url, dest), name=f"dl_{s_key}", daemon=True)
        prefetch_threads[s_key] = th
        th.start()

    try:
        for p_idx, (s_key, s_url, cart, prov, dom_fr) in enumerate(pending_shards):
            if graves >= cible_nouvelles:
                break
            start_off = int(ckpt.get(s_key, 0))
            local_pq = cache_dir / f"{s_key}.parquet"
            # S'assurer que le shard courant est prêt et lancer le préchargement du suivant
            if s_key in prefetch_threads:
                prefetch_threads[s_key].join()
            if not local_pq.exists():
                print(f"⬇️ Téléchargement shard `{s_key}`...", flush=True)
                t_dl = time.perf_counter()
                ok_dl = _download_parquet_resilient(s_url, local_pq)
                if not ok_dl:
                    print(f"  ⚠️ Shard `{s_key}` ignoré après échec téléchargement.", flush=True)
                    continue
                print(f"  ✓ `{s_key}` téléchargé ({local_pq.stat().st_size/1e6:.1f} Mo en {time.perf_counter() - t_dl:.1f}s)", flush=True)

            # Précharger le prochain shard en parallèle pendant la gravure !
            _start_prefetch(p_idx + 1)

            t_src = time.perf_counter()
            print(f"▶ Gravure shard `{s_key}` ({cart}, offset={start_off:,})...", flush=True)
            src_added = 0
            src_dup = 0
            last_off = start_off
            for c_name, fiche, new_off in iter_wikipedia_parquet(local_pq, cart, prov, dom_fr, start_off):
                last_off = new_off
                hfid = _h8(fiche.fiche_id)
                hcn = _h8(norm_ascii(fiche.concept))
                if hfid in existing_fids or hcn in existing_cnorms:
                    doublons += 1
                    src_dup += 1
                    continue
                existing_fids.add(hfid)
                existing_cnorms.add(hcn)
                batch.append((c_name, fiche))
                src_added += 1

                if len(batch) >= batch_size or (graves + len(batch) >= cible_nouvelles):
                    _flush()
                    ckpt[s_key] = last_off

                if graves >= next_log:
                    dt = max(0.1, time.perf_counter() - t0)
                    rate = graves / dt
                    eta_m = max(0.0, (cible_nouvelles - graves) / max(1.0, rate)) / 60.0
                    print(
                        f"  [+{graves:8,d}/{cible_nouvelles:,d}] TOTAL={total_avant + graves:9,d} "
                        f"| {sub.mem_pos.n_shards:4d} shards | {rate:5.0f} f/s | ETA {eta_m:5.1f}m | shard={s_key}",
                        flush=True,
                    )
                    _save_state("EN_COURS", s_key)
                    next_log += 60000

                if graves >= cible_nouvelles:
                    break

            _flush()
            finished_shard = graves < cible_nouvelles
            ckpt[s_key] = -1 if finished_shard else last_off
            _save_state("EN_COURS", s_key)
            dt_src = max(0.1, time.perf_counter() - t_src)
            print(
                f"  ✓ `{s_key}` : +{src_added:,} gravées ({src_dup:,} doublons) en {dt_src:.1f}s "
                f"({src_added/dt_src:.0f} f/s) | TOTAL={total_avant + graves:,}",
                flush=True,
            )
            # Nettoyer le shard temporaire une fois entièrement gravé (garde C: propre !)
            if finished_shard and local_pq.exists():
                try:
                    local_pq.unlink()
                except Exception:
                    pass

        _flush()
        # Nettoyer tout fichier temporaire résiduel dans _cache_wiki_parquet si cible atteinte
        if graves >= cible_nouvelles:
            for th in prefetch_threads.values():
                th.join(timeout=5.0)
            for p_tmp in cache_dir.glob("*.parquet*"):
                try:
                    p_tmp.unlink()
                except Exception:
                    pass

        print("🧹 Consolidation SQLite (ANALYZE + checkpoint WAL)...", flush=True)
        try:
            sub._conn.execute("ANALYZE")
            sub._conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        except Exception:
            pass

        st_fin = sub.stats()
        or_apres = int((st_fin.get("par_tier") or {}).get("OR", 0))
        dt_tot = time.perf_counter() - t0
        _save_state("TERMINE", "FIN")
        print("=" * 98)
        print(
            f"🏆 GRAVURE WIKIMÉDIA HAUTE VITESSE TERMINÉE : +{graves:,} nouvelles fiches en {dt_tot:.1f}s ({graves/max(0.1,dt_tot):.0f} f/s)\n"
            f"📦 Substrat C: vivant : {st_fin['total_fiches_mpos']:,} fiches ({st_fin['mmap_pos_shards']} shards .mmap) "
            f"| OR={or_apres}/{or_avant} (intact={or_apres == or_avant}) | doublons évités={doublons:,}"
        )
        for k, v in sorted(par_cart.items(), key=lambda kv: -kv[1]):
            print(f"     • {k:30s} : +{v:8,d}")
        print("=" * 98, flush=True)
        return 0
    except KeyboardInterrupt:
        _flush()
        _save_state("INTERROMPU_PROPREMENT", "CTRL_C")
        print("\n🌙 Interruption propre : checkpoint sauvegardé, zéro corruption.")
        return 0
    finally:
        sub.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Graveur Haute Vitesse 0-Token d'Alix (Local Palier B + Wiki-Stream 5M–10M + Web API).")
    ap.add_argument("--mode", choices=("local", "wiki-stream", "web"), default="local")
    ap.add_argument("--store-dir", type=pathlib.Path, default=DEFAULT_STORE)
    ap.add_argument("--cible-totale", type=int, default=3500000)
    ap.add_argument("--batch-size", type=int, default=16000)
    ap.add_argument("--passe", type=int, default=1, help="Numéro de passe pour --mode web (décale les lettres/curseurs)")
    ap.add_argument("--reset-checkpoint", action="store_true")
    ap.add_argument("--smoke-test", action="store_true", help="Teste les 14 producteurs en mémoire (0 écriture disque)")
    args = ap.parse_args()

    if args.smoke_test:
        return run_smoke_test(n_per_source=200)
    if args.mode == "local":
        return run_local_high_speed(args.store_dir, args.cible_totale, args.batch_size, args.reset_checkpoint)
    if args.mode == "wiki-stream":
        return run_wiki_stream_high_speed(args.store_dir, args.cible_totale, max(16000, args.batch_size), args.reset_checkpoint)
    return run_web_equilibre(args.store_dir, args.cible_totale, passe=args.passe)


if __name__ == "__main__":
    raise SystemExit(main())
