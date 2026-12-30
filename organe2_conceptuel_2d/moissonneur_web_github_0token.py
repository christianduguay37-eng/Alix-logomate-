#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moissonneur Autonome Web (Wikipédia FR Vital) + GitHub 0-Token (`moissonneur_web_github_0token.py`).

100 % ZÉRO TOKEN · 0 LLM · 0 GPU · RÉSUMABLE · PROTECTION ABSOLUE DES CARTOUCHES `OR` (`PROTEGE_OR`).

Permet à Alix d'apprendre en continu directement depuis Internet ouvert et GitHub :
  1. **Wikipédia FR — Articles Vitaux Niveau 4** (les ~10 000 articles fondateurs du savoir humain
     répartis sur 11 grands axes : Science, Technologie, Mathématiques, Santé & médecine,
     Philosophie & religion, Histoire, Géographie, Société & sciences sociales, Arts & culture,
     Vie quotidienne, Personnalités) + extension automatique vers **Niveau 5** (50 000 articles)
     et **Catégories majeures** en mode continu !
  2. **GitHub API Publique** : grands projets open-source mondiaux (langages, systèmes, 3D/WebGL,
     bases de données, cryptographie, robotique, mathématiques, compilateurs, sécurité) distillés
     en fiches 2D `CODE` (`cartouche="web_github_live"`).
  3. **Hygiène & Garde-fous stricts** :
       - Filtrage anti-bruit (rejette homonymies, ébauches < 110 car., listes pures).
       - Distillation 100 % 0-LLM (`distillateur_amont_0llm.py`) en fiches 2D CDDI nettes.
       - Gravure par lots en `tier="SEUIL"` dans `SubstratConceptuelMmap` (shards `.mmap` 64-bit
         auto-extensibles, Zero-RAM-Boot < 50 ms) : **aucune Cartouche `OR` n'est jamais écrasée**.
       - Curseur persistant (`moisson_web_github_cursor.json`) : reprenable exactement où on s'est arrêté !

Usage :
  python moissonneur_web_github_0token.py --cible 2500 --github 120
  python moissonneur_web_github_0token.py --cible 10000 --github 250
  python moissonneur_web_github_0token.py --infini
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Sequence, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal, norm_ascii
from cycle_circadien_sommeil_0token import CycleSommeilLogomate
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from mmap_conceptuel_2d import SubstratConceptuelMmap
from sources_moisson_ouvertes import (
    CONNECTEURS_OUVERTS,
    DESCRIPTION_SOURCES,
    NOUVELLES_SOURCES,
)

SOURCES_DISPONIBLES: Tuple[str, ...] = ("wikipedia_fr", "github") + NOUVELLES_SOURCES

UA = "AlixLogomate/2.0 (https://github.com/christianduguay37-eng/Alix-logomate-; sovereign local knowledge harvester)"

# Les 11 piliers officiels Wikipédia FR « Articles vitaux / Niveau 4 » (tout le socle du savoir humain)
VITAL_L4_PAGES: List[Tuple[str, str]] = [
    ("Wikipédia:Articles vitaux/Niveau/4/Science", "PHYSIQUE"),
    ("Wikipédia:Articles vitaux/Niveau/4/Technologie", "MATERIEL"),
    ("Wikipédia:Articles vitaux/Niveau/4/Mathématiques", "CODE"),
    ("Wikipédia:Articles vitaux/Niveau/4/Santé et médecine", "HUMAIN"),
    ("Wikipédia:Articles vitaux/Niveau/4/Philosophie et religion", "HUMAIN"),
    ("Wikipédia:Articles vitaux/Niveau/4/Histoire", "MACRO"),
    ("Wikipédia:Articles vitaux/Niveau/4/Géographie", "MACRO"),
    ("Wikipédia:Articles vitaux/Niveau/4/Société et sciences sociales", "MACRO"),
    ("Wikipédia:Articles vitaux/Niveau/4/Arts et culture", "HUMAIN"),
    ("Wikipédia:Articles vitaux/Niveau/4/Vie quotidienne", "HUMAIN"),
    ("Wikipédia:Articles vitaux/Niveau/4/Personnalités", "MACRO"),
]

# Requêtes curatées GitHub (grands socles logiciels, scientifiques & ingénierie open-source)
GITHUB_QUERIES: List[Tuple[str, str]] = [
    ("topic:python stars:>15000", "Python & écosystème"),
    ("topic:rust stars:>10000", "Rust & systèmes"),
    ("topic:c stars:>12000", "C bas niveau & noyaux"),
    ("topic:threejs stars:>3000", "Three.js & 3D WebGL"),
    ("topic:database stars:>15000", "Bases de données"),
    ("topic:linux stars:>15000", "Linux & OS"),
    ("topic:cryptography stars:>4000", "Cryptographie"),
    ("topic:security stars:>15000", "Sécurité informatique"),
    ("topic:robotics stars:>3000", "Robotique"),
    ("topic:compiler stars:>6000", "Compilateurs"),
    ("topic:mathematics stars:>3000", "Mathématiques formelles"),
    ("topic:algorithms stars:>15000", "Algorithmique"),
]

_BAD_TITLE_RE = re.compile(
    r"^(?:Liste d[e']|Chronologie |Portail:|Catégorie:|Modèle:|Wikipédia:|Aide:|Fichier:|Discussion:|\d{3,4}\s+en\s+)",
    re.I,
)
_DISAMBIG_RE = re.compile(r"\b(peut désigner|fait référence à|renvoie vers|homonymie|est un patronyme)\b", re.I)


def _http_json(url: str, timeout: float = 15.0, retries: int = 3) -> Optional[Dict[str, Any]]:
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                wait_s = min(10.0, float(e.headers.get("Retry-After") or (2.0 * (attempt + 1))))
                time.sleep(wait_s)
            elif e.code >= 500:
                time.sleep(1.5 * (attempt + 1))
            else:
                return None
        except Exception:
            time.sleep(1.0 * (attempt + 1))
    return None


def _wiki_api(params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    q = urllib.parse.urlencode({**params, "format": "json", "formatversion": "2"})
    return _http_json(f"https://fr.wikipedia.org/w/api.php?{q}")


def lister_liens_page_wiki(page_title: str, max_links: int = 2500) -> List[str]:
    """Récupère tous les liens encyclopédiques (namespace 0) d'une page Wikipédia FR (ex. Vital L4/L5)."""
    titles: List[str] = []
    plcontinue: Optional[str] = None
    while len(titles) < max_links:
        params: Dict[str, Any] = {
            "action": "query",
            "prop": "links",
            "titles": page_title,
            "plnamespace": 0,
            "pllimit": "max",
        }
        if plcontinue:
            params["plcontinue"] = plcontinue
        data = _wiki_api(params)
        if not data:
            break
        pages = (data.get("query") or {}).get("pages") or []
        for pg in pages:
            for lk in pg.get("links") or []:
                t = str(lk.get("title") or "").strip()
                if t and not _BAD_TITLE_RE.search(t):
                    titles.append(t)
        cont = data.get("continue") or {}
        plcontinue = cont.get("plcontinue")
        if not plcontinue:
            break
        time.sleep(0.06)
    return list(dict.fromkeys(titles))[:max_links]


def decouvrir_sous_pages_vital_l5() -> List[Tuple[str, str]]:
    """Découvre dynamiquement les sous-pages Wikipédia FR Niveau 5 (~50 000 articles) pour le mode continu."""
    data = _wiki_api({
        "action": "query",
        "list": "prefixsearch",
        "pssearch": "Wikipédia:Articles vitaux/Niveau/5/",
        "pslimit": 50,
    })
    out: List[Tuple[str, str]] = []
    for item in (data or {}).get("query", {}).get("prefixsearch", []) or []:
        t = str(item.get("title") or "")
        low = norm_ascii(t)
        if any(k in low for k in ("physique", "chimie", "biologie", "astronomie", "terre", "science")):
            ech = "PHYSIQUE"
        elif any(k in low for k in ("technologie", "informatique", "ingenierie", "mathematique")):
            ech = "CODE"
        elif any(k in low for k in ("histoire", "geographie", "societe", "politique", "economie", "personnalite")):
            ech = "MACRO"
        else:
            ech = "HUMAIN"
        if t:
            out.append((t, ech))
    return out


def fetch_extraits_wiki_batch(titles: Sequence[str]) -> List[Tuple[str, str]]:
    """Récupère jusqu'à 20 introductions encyclopédiques propres en 1 seule requête Wikipédia FR."""
    if not titles:
        return []
    data = _wiki_api({
        "action": "query",
        "prop": "extracts",
        "exintro": 1,
        "explaintext": 1,
        "exsentences": 4,
        "exlimit": len(titles),
        "redirects": 1,
        "titles": "|".join(titles[:20]),
    })
    if not data:
        return []
    out: List[Tuple[str, str]] = []
    for pg in (data.get("query") or {}).get("pages") or []:
        if pg.get("missing"):
            continue
        title = str(pg.get("title") or "").strip()
        ext = re.sub(r"\s+", " ", str(pg.get("extract") or "")).strip()
        if not title or len(ext) < 110 or _BAD_TITLE_RE.search(title) or _DISAMBIG_RE.search(ext[:220]):
            continue
        out.append((title, ext[:680]))
    return out


def distiller_repo_github(repo: Dict[str, Any], theme_label: str) -> Optional[FicheConcept2D]:
    """Distille 0-LLM un dépôt GitHub open-source majeur en FicheConcept2D `CODE` propre."""
    name = str(repo.get("name") or "").strip()
    full_name = str(repo.get("full_name") or "").strip()
    desc = re.sub(r"\s+", " ", str(repo.get("description") or "")).strip()
    if not name or len(desc) < 25:
        return None
    lang = str(repo.get("language") or "multi-langages").strip()
    stars = int(repo.get("stargazers_count") or 0)
    topics = [str(t).strip() for t in (repo.get("topics") or [])[:6] if t]
    lic = str((repo.get("license") or {}).get("spdx_id") or "open-source")
    html_url = str(repo.get("html_url") or "")

    concept = f"{name} (projet open-source GitHub)"
    fid = "GH_" + hashlib.sha256(f"CODE|{norm_ascii(full_name)}".encode("utf-8")).hexdigest()[:12]
    cl = list(dict.fromkeys([name, full_name, lang] + topics + [theme_label]))[:12]

    return FicheConcept2D(
        fiche_id=fid,
        echelle="CODE",
        contexte="EXPLICATION",
        stockage="DURABLE",
        concept=concept,
        champ_lexical=cl,
        vertical=AxeVerticalCDDI(
            dimensions=[f"projet open-source majeur ({full_name}, {lang}, licence {lic}) : {desc[:240]}"],
            determinants=[f"écosystème {theme_label} soutenu par une large communauté ({stars:,} étoiles GitHub)".replace(",", " ")],
            indicateurs=[f"dépôt vérifié {html_url} ; sujets : {', '.join(topics[:5]) or lang}"],
        ),
        horizontal=[
            LienHorizontal(
                relation="IMPLIQUE",
                cible=lang,
                detail=f"{name} s'appuie sur {lang} dans le domaine {theme_label}",
            )
        ],
        brules=[],
        validations_reelles=1,
        provenance=f"GITHUB_API:{full_name}",
    )


class MoissonneurWebGitHub:
    """Orchestre une moisson résumable et propre (Wikipédia FR + GitHub) vers `SubstratConceptuelMmap` (SEUIL)."""

    def __init__(self, substrat: SubstratConceptuelMmap, cursor_path: Optional[pathlib.Path] = None):
        self.sub = substrat
        self.cursor_path = cursor_path or (self.sub.store_dir / "moisson_web_github_cursor.json")
        self.cursor = self._load_cursor()

    def _load_cursor(self) -> Dict[str, Any]:
        if self.cursor_path.exists():
            try:
                data = json.loads(self.cursor_path.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    return data
            except Exception:
                pass
        return {
            "seen_wiki": [],
            "seen_github": [],
            "wiki_page_idx": 0,
            "github_query_idx": 0,
            "total_graves_wiki": 0,
            "total_graves_github": 0,
        }

    def _save_cursor(self) -> None:
        self.cursor_path.write_text(json.dumps(self.cursor, ensure_ascii=False, indent=2), encoding="utf-8")

    def moissonner_github(self, cible_repos: int = 80, verbose: bool = True) -> Dict[str, Any]:
        t0 = time.perf_counter()
        seen = set(self.cursor.get("seen_github") or [])
        graves = 0
        proteges_or = 0
        exemples: List[str] = []

        if cible_repos <= 0:
            return {"graves": 0, "proteges_or": 0, "exemples": [], "elapsed_s": 0.0}

        start_idx = int(self.cursor.get("github_query_idx", 0))
        for offset in range(len(GITHUB_QUERIES)):
            if graves >= cible_repos:
                break
            q_idx = (start_idx + offset) % len(GITHUB_QUERIES)
            q_str, label = GITHUB_QUERIES[q_idx]
            per_page = min(30, max(10, cible_repos - graves + 8))
            url = (
                "https://api.github.com/search/repositories?"
                + urllib.parse.urlencode({"q": q_str, "sort": "stars", "order": "desc", "per_page": per_page})
            )
            data = _http_json(url, timeout=15.0)
            if not data or "items" not in data:
                if verbose:
                    print(f"  [GitHub] limite API atteinte ou réponse vide sur `{q_str}`, passage propre.")
                break

            batch_count = 0
            for repo in data["items"]:
                if graves >= cible_repos:
                    break
                full_name = str(repo.get("full_name") or "")
                if not full_name or full_name in seen:
                    continue
                fiche = distiller_repo_github(repo, label)
                if fiche is None:
                    seen.add(full_name)
                    continue
                r = self.sub.graver_1shot(fiche, commit=False, tier="SEUIL", cartouche="web_github_live")
                seen.add(full_name)
                st = r.get("status")
                if st in ("GRAVE_NOUVEAU", "FUSIONNE_ENRICHI"):
                    graves += 1
                    batch_count += 1
                    if len(exemples) < 8:
                        exemples.append(fiche.concept)
                elif st == "PROTEGE_OR":
                    proteges_or += 1

            self.sub._conn.commit()
            self.cursor["github_query_idx"] = (q_idx + 1) % len(GITHUB_QUERIES)
            if verbose and batch_count > 0:
                print(f"  [GitHub · {label}] +{batch_count} dépôts distillés en 2D (total GitHub={graves}/{cible_repos})")
            time.sleep(0.75)  # Politesse stricte API GitHub non authentifiée (10 req/min)

        self.cursor["seen_github"] = sorted(seen)
        self.cursor["total_graves_github"] = int(self.cursor.get("total_graves_github", 0)) + graves
        self._save_cursor()
        return {
            "graves": graves,
            "proteges_or": proteges_or,
            "exemples": exemples,
            "elapsed_s": round(time.perf_counter() - t0, 2),
        }

    def moissonner_wikipedia_fr(
        self,
        cible_articles: int = 1200,
        inclure_niveau_5: bool = False,
        verbose: bool = True,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        seen = set(self.cursor.get("seen_wiki") or [])
        pages_plan = list(VITAL_L4_PAGES)
        if inclure_niveau_5:
            pages_plan.extend(decouvrir_sous_pages_vital_l5())

        graves = 0
        proteges_or = 0
        ignores = 0
        exemples: List[str] = []

        # Tourner équitablement sur TOUTES les grandes disciplines humaines (round-robin équilibré !)
        # Pour qu'Alix couvre sciences, médecine, techno, histoire, philo, géo, arts dès la première session !
        par_domaine_cible = max(25, (cible_articles // max(1, len(VITAL_L4_PAGES))) + 20)
        start_p = int(self.cursor.get("wiki_page_idx", 0))

        for offset in range(len(pages_plan)):
            if graves >= cible_articles:
                break
            p_idx = (start_p + offset) % len(pages_plan)
            page_title, echelle_hint = pages_plan[p_idx]
            all_links = lister_liens_page_wiki(page_title, max_links=2500)
            nouveaux = [t for t in all_links if norm_ascii(t) not in seen]
            if not nouveaux:
                continue

            # Quota équilibré par pilier sur cette passe (sauf si cible très large > 8000)
            quota_ici = min(len(nouveaux), par_domaine_cible if cible_articles < 8000 else len(nouveaux))
            quota_ici = min(quota_ici, (cible_articles - graves) + 40)
            to_fetch = nouveaux[:quota_ici]

            dom_graves = 0
            for i in range(0, len(to_fetch), 20):
                if graves >= cible_articles:
                    break
                chunk = to_fetch[i : i + 20]
                extraits = fetch_extraits_wiki_batch(chunk)
                for title in chunk:
                    seen.add(norm_ascii(title))
                for title, ext in extraits:
                    if graves >= cible_articles:
                        break
                    seen.add(norm_ascii(title))
                    fiche, _, errs = distiller_en_alix_2d_0llm(
                        ext,
                        sujet=title,
                        echelle_hint=echelle_hint,
                        provenance=f"WIKIPEDIA_FR_VITAL:{page_title.split('/')[-1]}",
                    )
                    if fiche is None:
                        ignores += 1
                        continue
                    r = self.sub.graver_1shot(fiche, commit=False, tier="SEUIL", cartouche="web_wiki_vital_live")
                    st = r.get("status")
                    if st in ("GRAVE_NOUVEAU", "FUSIONNE_ENRICHI"):
                        graves += 1
                        dom_graves += 1
                        if len(exemples) < 12:
                            exemples.append(f"{fiche.concept} ({fiche.echelle})")
                    elif st == "PROTEGE_OR":
                        proteges_or += 1
                    else:
                        ignores += 1

                if graves % 100 < 20:
                    self.sub._conn.commit()
                time.sleep(0.06)

            self.sub._conn.commit()
            self.cursor["wiki_page_idx"] = (p_idx + 1) % len(pages_plan)
            self.cursor["seen_wiki"] = sorted(seen)
            self.cursor["total_graves_wiki"] = int(self.cursor.get("total_graves_wiki", 0)) + dom_graves
            self._save_cursor()
            if verbose:
                dt = time.perf_counter() - t0
                dom_short = page_title.split("/")[-1]
                print(
                    f"  [Wiki FR · {dom_short:28s}] +{dom_graves:4d} fiches 2D | "
                    f"OR protégées={proteges_or} | cumul={graves}/{cible_articles} ({dt:.1f}s)"
                )

        self.sub._conn.commit()
        return {
            "graves": graves,
            "proteges_or": proteges_or,
            "ignores": ignores,
            "exemples": exemples,
            "elapsed_s": round(time.perf_counter() - t0, 2),
        }

    def moissonner_source_ouverte(
        self,
        source: str,
        cible: int = 40,
        verbose: bool = True,
    ) -> Dict[str, Any]:
        """Exécute un connecteur ouvert nommé (`arxiv`, `grokipedia`, `hal_fr`, `europepmc`, etc.)."""
        key = source.strip().lower()
        fn = CONNECTEURS_OUVERTS.get(key)
        if fn is None:
            raise ValueError(f"Source ouverte inconnue : {source!r} (disponibles : {', '.join(NOUVELLES_SOURCES)})")
        rep = fn(self.sub, self.cursor, cible=cible, verbose=verbose)
        self._save_cursor()
        return rep

    def moissonner_sources_diversifiees(
        self,
        sources: Sequence[str] = NOUVELLES_SOURCES,
        par_source: int = 40,
        verbose: bool = True,
    ) -> Dict[str, Dict[str, Any]]:
        """Moissonne une sélection de sources ouvertes diversifiées en sauvegardant le curseur après chaque source."""
        rapports: Dict[str, Dict[str, Any]] = {}
        for src in sources:
            key = src.strip().lower()
            if key not in CONNECTEURS_OUVERTS:
                continue
            try:
                rapports[key] = self.moissonner_source_ouverte(key, cible=par_source, verbose=verbose)
            except Exception as e:
                if verbose:
                    print(f"  [{key}] erreur réseau/parsing non bloquante : {type(e).__name__}: {str(e)[:100]}")
                rapports[key] = {
                    "source": key,
                    "graves": 0,
                    "proteges_or": 0,
                    "ignores": 0,
                    "exemples": [],
                    "elapsed_s": 0.0,
                    "erreur": f"{type(e).__name__}: {e}",
                }
        return rapports


def _parser_liste_sources(raw: str) -> List[str]:
    val = (raw or "all").strip().lower()
    if val in ("all", "toutes", "*"):
        return list(SOURCES_DISPONIBLES)
    if val in ("ouvertes", "nouvelles", "divers"):
        return list(NOUVELLES_SOURCES)
    out: List[str] = []
    aliases = {
        "wiki": "wikipedia_fr",
        "wikipedia": "wikipedia_fr",
        "gh": "github",
        "hal": "hal_fr",
        "epmc": "europepmc",
        "wikiversity": "wikiversity_fr",
        "wikiversite": "wikiversity_fr",
        "wikibooks": "wikibooks_fr",
        "wikilivres": "wikibooks_fr",
        "sep": "sep_plato",
        "plato": "sep_plato",
        "mdn": "mdn_fr",
        "grok": "grokipedia",
    }
    for tok in val.split(","):
        k = aliases.get(tok.strip(), tok.strip())
        if k in SOURCES_DISPONIBLES and k not in out:
            out.append(k)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Moissonneur Autonome Multi-Sources 0-Token pour Alix (11 sources ouvertes : Wiki, GitHub, arXiv, Grokipedia, HAL FR, Europe PMC, Wikiversité, Wikibooks, SEP, MDN, OpenAlex)"
    )
    ap.add_argument("--store", type=str, default=str(_HERE / "memoire"))
    ap.add_argument(
        "--sources",
        type=str,
        default="all",
        help="Sources à moissonner : `all`, `ouvertes`, ou liste CSV (ex. `arxiv,grokipedia,hal_fr,europepmc,sep_plato`)",
    )
    ap.add_argument("--lister-sources", action="store_true", help="Affiche les 11 sources ouvertes supportées et quitte")
    ap.add_argument("--cible", type=int, default=1200, help="Nombre cible d'articles Wikipédia FR par vague")
    ap.add_argument("--github", type=int, default=60, help="Nombre cible de grands dépôts GitHub open-source par vague")
    ap.add_argument("--par-source", type=int, default=40, help="Nombre cible de fiches 2D par vague pour chaque source ouverte (arXiv, Grokipedia, HAL, Europe PMC, etc.)")
    ap.add_argument("--niveau5", action="store_true", help="Étendre Wikipédia FR vers les ~50 000 articles Vitaux Niveau 5")
    ap.add_argument("--infini", action="store_true", help="Tourne par vagues successives jusqu'à Ctrl+C (reprise auto)")
    ap.add_argument("--no-sommeil", action="store_true", help="Désactive le cycle de sommeil circadien automatique après chaque vague")
    args = ap.parse_args()

    if args.lister_sources:
        print("Sources ouvertes 0-token disponibles (11) :")
        for k in SOURCES_DISPONIBLES:
            print(f"  - {k:15s} : {DESCRIPTION_SOURCES.get(k, '')}")
        return 0

    selected = _parser_liste_sources(args.sources)
    if not selected:
        print("Aucune source valide sélectionnée. Utilise `--lister-sources` pour voir les options.")
        return 1

    sub = SubstratConceptuelMmap(pathlib.Path(args.store), dim=256, slots_per_shard=4096)
    moiss = MoissonneurWebGitHub(sub)
    sommeil = CycleSommeilLogomate(sub)

    try:
        vague = 0
        while True:
            vague += 1
            st_av = sub.stats()
            print("=" * 98)
            print(
                f"🌍 MOISSONNEUR MULTI-SOURCES 0-TOKEN (Vague {vague} · {len(selected)} sources) | "
                f"Mémoire avant : {st_av['total_fiches_mpos']:,} fiches ({st_av['mmap_pos_shards']} shards) | "
                f"OR={st_av['par_tier'].get('OR', 0)}"
            )
            print(f"   Sources actives : {', '.join(selected)}")
            print("=" * 98)

            total_vague = 0
            total_or_prot = 0
            bilan_parts: List[str] = []

            if "github" in selected and args.github > 0:
                r_gh = moiss.moissonner_github(cible_repos=args.github, verbose=True)
                total_vague += r_gh["graves"]
                total_or_prot += r_gh["proteges_or"]
                bilan_parts.append(f"GitHub=+{r_gh['graves']}")

            ouvertes_sel = [s for s in selected if s in CONNECTEURS_OUVERTS]
            if ouvertes_sel and args.par_source > 0:
                reps_ouv = moiss.moissonner_sources_diversifiees(
                    sources=ouvertes_sel,
                    par_source=args.par_source,
                    verbose=True,
                )
                for s_name, rep in reps_ouv.items():
                    total_vague += int(rep.get("graves", 0))
                    total_or_prot += int(rep.get("proteges_or", 0))
                    bilan_parts.append(f"{s_name}=+{rep.get('graves', 0)}")

            if "wikipedia_fr" in selected and args.cible > 0:
                r_wp = moiss.moissonner_wikipedia_fr(
                    cible_articles=args.cible,
                    inclure_niveau_5=(args.niveau5 or args.infini),
                    verbose=True,
                )
                total_vague += r_wp["graves"]
                total_or_prot += r_wp["proteges_or"]
                bilan_parts.append(f"WikiFR=+{r_wp['graves']}")

            st_ap = sub.stats()
            print("-" * 98)
            print(
                f"✅ Bilan Vague {vague} (+{total_vague} fiches 2D · OR protégées intactes={total_or_prot}) : "
                + " | ".join(bilan_parts)
            )
            print(
                f"📦 Substrat .mmap vivant : {st_ap['total_fiches_mpos']:,} fiches totales "
                f"({st_ap['mmap_pos_shards']} shards · OR={st_ap['par_tier'].get('OR', 0)} · "
                f"SEUIL={st_ap['par_tier'].get('SEUIL', 0)})"
            )
            print("=" * 98)

            if not args.no_sommeil and total_vague > 0:
                rep_som = sommeil.executer_cycle_sommeil(simulation=False)
                print(
                    f"🌙 Sommeil circadien auto ({rep_som['statut']} · {rep_som['elapsed_ms']} ms) : "
                    f"doublons={rep_som['assainissement']['doublons_seuil_fusionnes']} | "
                    f"+{rep_som['ponts_emergents']['ponts_emergents_tisses']} ponts 2D | "
                    f"OR intact={rep_som['or_intact']}"
                )

            if not args.infini or total_vague == 0:
                break
    except KeyboardInterrupt:
        print("\n🌙 Moisson interrompue proprement — curseur et shards `.mmap` sauvegardés.")
    finally:
        sub.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
