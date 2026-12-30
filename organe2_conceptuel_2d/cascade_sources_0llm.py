#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cascade Souveraine de Sources 0-LLM (`cascade_sources_0llm.py`).

Alimente l'auto-apprentissage continu d'Alix en amont (0 token, 0 LLM) par ordre de souveraineté :
  1. Cathédrale Locale SQLite (`C:\\Alix\\Noyau_Poche\\alix_index_unifie_v2.sqlite` :
     `cathedrale_fts` + `exocerveau_fts`) -> < 10 ms, 100 % hors-ligne.
  2. Shards Cathédrale V4 (`D:\\Modele_KSIL_Sans_Tokens\\shards_cathedrale_v4\\cathedrale_wikipedia_souveraine.db`
     + `cathedrale_manuels_logique.db`) -> 100 % hors-ligne.
  3. Wikipédia FR Parquet (`D:\\SAUVEGARDE_ALIX\\...\\wikipedia_fr_coeur.parquet`, 150 862 articles)
     -> recherche par titre PyArrow C++, 100 % hors-ligne.
  4. Web Public Ouvert (`alix_web_ouvert.py` : consensus multi-domaines >= 2 + priorité négation + Lucifer)
     + repli Wikipedia FR API (uniquement si `enable_web=True`).
"""

from __future__ import annotations

import json
import pathlib
import re
import sqlite3
import sys
import unicodedata
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple


def _norm_ascii(s: str) -> str:
    n = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in n if unicodedata.category(c) != "Mn")


def _mots_cles_requete(sujet: str) -> List[str]:
    stop = {
        "quoi", "comment", "pourquoi", "quel", "quelle", "quels", "quelles", "est", "sont",
        "une", "des", "les", "pour", "dans", "avec", "sans", "sur", "sous", "entre", "vers",
        "explique", "expliquer", "simplement", "simple", "difference", "definit", "definition",
        "cest", "quest", "parle", "moi", "dis", "peux", "fonctionne", "marche", "sert",
        "hayden", "enfant", "vulgarise", "debutant", "informatique",
    }
    toks = re.findall(r"[a-z0-9_-]{3,}", _norm_ascii(sujet))
    return [t for t in dict.fromkeys(toks) if t not in stop]


def _nettoyer_extrait_prose(raw: str, sujet: str, max_chars: int = 580, is_wikipedia: bool = False) -> Optional[str]:
    if not raw or len(raw) < 40:
        return None
    # Filtrer les guides UI / notes internes markdown brutes / formules LaTeX brutes
    if any(bad in raw[:300] for bad in ("Dites à la voix", "🗣️", "⚖️", "« Alix,", "Commandes :", "USAGE:", "$R_0$", "* Son rôle")):
        return None
    # Retirer frontmatter YAML, blocs code, markdown lourd et liens cassés
    txt = re.sub(r"^---.*?---", " ", raw, flags=re.S)
    txt = re.sub(r"```.*?```", " ", txt, flags=re.S)
    txt = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", txt)
    txt = re.sub(r"[#*>`|_]{2,}", " ", txt)
    # Sur Wikipédia, garder surtout l'introduction avant les titres de sections ("\n\nHistoire\n", etc.)
    if is_wikipedia:
        intro = re.split(r"\n\s*\n(?:[A-ZÀ-Ÿ][^\n]{1,45}\n)", txt, maxsplit=1)[0]
        if len(intro.strip()) >= 80:
            txt = intro
    txt = re.sub(r"\s+", " ", txt).strip()

    kws = _mots_cles_requete(sujet)
    if not kws:
        return None
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", txt) if 25 <= len(s.strip()) <= 340]
    if not sents:
        return None

    # Sur Wikipédia, les 2 premières phrases de l'intro SONT la définition canonique !
    if is_wikipedia:
        lead = [s for s in sents[:3] if not re.match(r"^(?:Histoire|Étymologie|Définition|Notes|Voir aussi)\b", s)]
        if lead:
            return " ".join(lead[:2])[:max_chars]

    scored: List[Tuple[int, int, str]] = []
    for idx, s in enumerate(sents[:35]):
        sn = _norm_ascii(s)
        hits = sum(1 for k in kws if k in sn or (len(k) >= 5 and k[:5] in sn))
        if hits > 0:
            lead_bonus = 5 if idx == 0 else (2 if idx == 1 else 0)
            def_bonus = 2 if re.search(r"\b(est un|est une|désigne|designe|permet de|correspond|consiste|transforme|achemine|capte)\b", s, re.I) else 0
            scored.append((hits * 3 + def_bonus + lead_bonus, -idx, s))
    if not scored:
        return None
    scored.sort(reverse=True)
    chosen = [s for _, _, s in scored[:3]]
    return " ".join(chosen)[:max_chars]


class CascadeSources0LLM:
    """Source unifiée hors-ligne (Cathédrale + Wiki FR) puis web ouvert (0 LLM)."""

    def __init__(self, enable_web: bool = False):
        self.enable_web = enable_web
        self.last_source_name: str = ""

        self.local_index_db = self._first_existing([
            r"C:\Alix\Noyau_Poche\alix_index_unifie_v2.sqlite",
            r"D:\SAUVEGARDE_ALIX\Cerveau Alix\alix_index_unifie_v2.sqlite",
        ])
        self.cathedrale_wiki_db = self._first_existing([
            r"D:\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_wikipedia_souveraine.db",
            r"C:\Alix\Modele_KSIL_Sans_Tokens\shards_cathedrale_v4\cathedrale_wikipedia_souveraine.db",
        ])
        self.wiki_fr_parquet = self._first_existing([
            r"D:\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\15_Encyclopedie_Wikipedia_Souveraine\data\wikipedia_fr_coeur.parquet",
            r"C:\Alix\SAUVEGARDE_ALIX\Cerveau Alix\Cathedrale_du_Savoir_Universel\15_Encyclopedie_Wikipedia_Souveraine\data\wikipedia_fr_coeur.parquet",
        ])
        self._web_ouvert_fn = None
        cc = self._first_existing([
            r"D:\Cerveau_Alix_V4\c_alix_core",
            r"C:\Alix\Cerveau_Alix_V4\c_alix_core",
        ])
        if cc is not None:
            if str(cc) not in sys.path:
                sys.path.insert(0, str(cc))
            try:
                from alix_web_ouvert import fetch_open_web_docs
                self._web_ouvert_fn = fetch_open_web_docs
            except Exception:
                pass

    @staticmethod
    def _first_existing(cands: List[str]) -> Optional[pathlib.Path]:
        for c in cands:
            p = pathlib.Path(c)
            if p.exists():
                return p
        return None

    def organes_actifs(self) -> Dict[str, bool]:
        return {
            "cathedrale_index_local_sqlite": self.local_index_db is not None,
            "cathedrale_wiki_db_v4": self.cathedrale_wiki_db is not None,
            "wikipedia_fr_parquet_769mo": self.wiki_fr_parquet is not None,
            "alix_web_ouvert_canari": self._web_ouvert_fn is not None and self.enable_web,
        }

    # 1. Recherche FTS5 rapide dans la Cathédrale locale SQLite (< 10 ms)
    def _chercher_index_local(self, sujet: str) -> Optional[str]:
        if self.local_index_db is None:
            return None
        kws = _mots_cles_requete(sujet)
        if not kws:
            return None
        fts_q = " AND ".join(f'"{k}"' for k in kws[:3])
        con = sqlite3.connect(str(self.local_index_db))
        try:
            for tab, col in (("cathedrale_fts", "contenu"), ("exocerveau_fts", "texte")):
                try:
                    rows = con.execute(
                        f'SELECT * FROM "{tab}" WHERE "{tab}" MATCH ? LIMIT 4',
                        (fts_q,),
                    ).fetchall()
                except Exception:
                    rows = []
                for row in rows:
                    txt = next((x for x in row if isinstance(x, str) and len(x) >= 60), "")
                    ext = _nettoyer_extrait_prose(txt, sujet)
                    if ext:
                        self.last_source_name = f"CATHEDRALE_LOCALE/{tab}"
                        return ext
        finally:
            con.close()
        return None

    # 2. Recherche titre exact PRIORITAIRE dans Wikipedia FR Parquet (769 Mo, PyArrow C++)
    def _chercher_wiki_parquet_fr(self, sujet: str) -> Optional[str]:
        if self.wiki_fr_parquet is None:
            return None
        kws = _mots_cles_requete(sujet)
        if not kws:
            return None
        # Synonymes de titre Wikipédia courants (gravité -> gravitation, batterie -> accumulateur électrique...)
        _SYN_TITLES = {
            "gravite": "gravitation",
            "batterie": "batterie d'accumulateurs",
            "recursion": "recursivite",
        }
        try:
            import pyarrow.parquet as pq

            pf = pq.ParquetFile(self.wiki_fr_parquet)
            target_low = " ".join(kws[:3])
            key_main = max(kws, key=len)
            alt_target = _SYN_TITLES.get(target_low) or _SYN_TITLES.get(key_main)

            exact_hit: Optional[Tuple[int, int, str]] = None
            partial_hit: Optional[Tuple[int, int, str]] = None

            # Passe ultra-rapide sur la seule colonne `title` pour privilégier un titre EXACT (évite "Dopage (semi-conducteur)" avant "Semi-conducteur"!)
            for rg in range(pf.num_row_groups):
                titles = pf.read_row_group(rg, columns=["title"])["title"].to_pylist()
                for i, t in enumerate(titles):
                    if not t:
                        continue
                    tn = _norm_ascii(t)
                    if tn == target_low or (alt_target and tn == alt_target) or (len(kws) == 1 and tn == key_main):
                        exact_hit = (rg, i, t)
                        break
                    if partial_hit is None and "(" not in t and all(k in tn for k in kws[:2]) and len(tn) <= len(target_low) + 18:
                        partial_hit = (rg, i, t)
                if exact_hit is not None:
                    break

            chosen = exact_hit or partial_hit
            if chosen is not None:
                rg, i, t_found = chosen
                raw = pf.read_row_group(rg, columns=["text"])["text"][i].as_py()
                ext = _nettoyer_extrait_prose(raw or "", sujet, is_wikipedia=True)
                if ext:
                    self.last_source_name = f"WIKIPEDIA_FR_PARQUET/{t_found}"
                    return ext
            return None
        except Exception:
            return None

    # 3. Web Public Ouvert (`alix_web_ouvert.py`) + repli Wikipedia FR API (si enable_web=True)
    def _chercher_web(self, sujet: str) -> Optional[str]:
        if not self.enable_web:
            return None
        if self._web_ouvert_fn is not None:
            try:
                docs = self._web_ouvert_fn(sujet, is_fr=True, max_html_fetch=3)
                for d in docs or []:
                    body = " ".join(d.get("paragraphs") or [])
                    ext = _nettoyer_extrait_prose(body, sujet)
                    if ext:
                        self.last_source_name = f"WEB_OUVERT/{d.get('domain', 'web')}"
                        return ext
            except Exception:
                pass
        # Repli Wikipedia FR REST
        try:
            q = urllib.parse.quote(sujet.strip())
            url_s = f"https://fr.wikipedia.org/w/api.php?action=opensearch&search={q}&limit=1&namespace=0&format=json"
            req = urllib.request.Request(url_s, headers={"User-Agent": "AlixLogomate/2.0"})
            with urllib.request.urlopen(req, timeout=6.0) as r:
                res = json.loads(r.read().decode("utf-8"))
            if res and len(res) >= 2 and res[1]:
                title = urllib.parse.quote(res[1][0])
                url_sum = f"https://fr.wikipedia.org/api/rest_v1/page/summary/{title}"
                req2 = urllib.request.Request(url_sum, headers={"User-Agent": "AlixLogomate/2.0"})
                with urllib.request.urlopen(req2, timeout=6.0) as r2:
                    data = json.loads(r2.read().decode("utf-8"))
                ext = (data.get("extract") or "").strip()
                if ext:
                    self.last_source_name = f"WIKIPEDIA_FR_WEB/{res[1][0]}"
                    return ext[:620]
        except Exception:
            pass
        return None

    def __call__(self, sujet: str) -> Optional[str]:
        self.last_source_name = ""
        # 1. D'abord Wikipédia FR hors-ligne 769 Mo (définitions encyclopédiques ultra-propres!)
        ext = self._chercher_wiki_parquet_fr(sujet)
        if ext:
            return ext
        # 2. Ensuite Cathédrale + Exocerveau SQLite local FTS5
        ext = self._chercher_index_local(sujet)
        if ext:
            return ext
        # 3. Enfin Web ouvert si explicitement activé
        return self._chercher_web(sujet)
