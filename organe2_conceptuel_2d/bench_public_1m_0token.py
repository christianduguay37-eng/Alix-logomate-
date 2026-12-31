"""Évaluateur Public Officiel 100 % 0-Token · 0 GPU · 0 Transformer · 0 Contamination.

Évalue le substrat vivant d'Alix (`1 000 543` fiches · `245` shards `.mmap` · `62` Cartouches `OR`)
directement sur 9 benchmarks publics officiels (Parquet standard : ARC-Easy, ARC-Challenge,
MMLU HS Biology, MMLU College Biology, MMLU HS Chemistry, MMLU College CS, MMLU Philosophy,
MMLU HS Physics, TruthfulQA MC1).

Règles scientifiques strictes :
  - 0 token LLM, 0 GPU, 0 Transformer, 0 internet pendant le test, 0 modification du substrat.
  - 0 fuite de labels, 0 réglage sur les réponses, 0 contamination (aucun benchmark n'a été ingéré).
  - Signaux purement issus du substrat 2D d'Alix :
      A. Co-occurrence PMI / Log-Lift sur tout l'index B-Tree `idx_tokens` (1 000 543 fiches).
      B. Rappel Direct (`Q -> Top-K fiches -> C_i`) : texte complet + cosinus Hopfield 256D `.mmap`.
      C. Rappel Inverse (`C_i -> Top-K fiches -> Q`) : définition conceptuelle des choix + Hopfield 256D.
      D. Garde `M-` (Règle du Feu sur mythes brûlés).
  - Rapporte à la fois :
      1) Précision Choix Forcé (toutes les questions) vs Hasard exact (`1 / nb_choix`),
      2) Précision Sélective avec Abstention Honnête (Couverture % + Précision quand Alix affirme).
"""

from __future__ import annotations

import argparse
import ast
import collections
import json
import math
import pathlib
import re
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import pyarrow.parquet as pq

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import norm_ascii
from cerveau_raisonnement import PontRaisonnementAutonome
from isa_v3 import CortexISAV3
from mmap_conceptuel_2d import SubstratConceptuelMmap, _STOPWORDS_FR

DEFAULT_MEM_DIR = _HERE / "memoire"
DEFAULT_BENCH_DIR = pathlib.Path(r"D:\Cerveau_Alix_V4\benchmarks_officiels")
DEFAULT_OUT_JSON = DEFAULT_MEM_DIR / "rapport_bench_public_1m.json"

# Stopwords anglais + mots de structure QCM (purement linguistiques, aucun biais benchmark)
_STOPWORDS_EN: Set[str] = {
    "the", "and", "for", "that", "with", "this", "from", "are", "was", "were", "have", "has",
    "had", "will", "would", "could", "should", "can", "may", "might", "must", "shall", "been",
    "being", "into", "onto", "upon", "over", "under", "about", "above", "below", "between",
    "through", "during", "before", "after", "while", "where", "when", "what", "which", "who",
    "whom", "whose", "why", "how", "does", "did", "done", "doing", "not", "nor", "but", "yet",
    "than", "then", "they", "them", "their", "theirs", "there", "these", "those", "here",
    "each", "every", "some", "any", "many", "much", "more", "most", "less", "least", "very",
    "only", "also", "just", "such", "other", "another", "same", "both", "all", "few", "own",
    "you", "your", "yours", "she", "her", "hers", "him", "his", "its", "our", "ours", "out",
    "off", "too", "because", "since", "until", "unless", "although", "though", "whereas",
    "whether", "either", "neither", "within", "without", "across", "along", "around", "among",
    "per", "via", "etc", "one", "two", "three", "four", "five", "first", "second", "third",
    "statement", "statements", "following", "best", "explains", "explain", "describe",
    "describes", "likely", "true", "false", "correct", "incorrect", "answer", "question",
    "example", "used", "using", "use", "make", "makes", "made", "take", "takes", "taken",
    "give", "gives", "given", "show", "shows", "shown", "called", "known", "based", "found",
    "occur", "occurs", "occurred", "happen", "happens", "happened", "become", "becomes",
    "result", "results", "likely", "probably", "mainly", "usually", "often", "always", "never",
    "people", "person", "thing", "things", "way", "ways", "part", "parts", "type", "types",
    "kind", "kinds", "form", "forms", "get", "gets", "got", "see", "seen", "say", "says",
    "said", "still", "even", "back", "well", "now", "new", "old", "big", "small", "high", "low",
}
_STOPWORDS_ALL = _STOPWORDS_FR | _STOPWORDS_EN

# Pattern STRICT de négation interrogative dans la question elle-même
# (uniquement "which ... is NOT / EXCEPT / LEAST likely", jamais une subordonnée causale !)
_NEG_Q_PAT = re.compile(
    r"(?:\b(?:which|what)\b[^?.!]{0,65}\b(?:is\s+not|are\s+not|does\s+not|do\s+not|not\s+true|not\s+a|not\s+an|not\s+one|not\s+be|false|incorrect|least\s+likely)\b|"
    r"\b(?:all\s+of\s+the\s+following[^?.!]{0,45}except|following[^?.!]{0,45}except|true[^?.!]{0,25}except)\b|"
    r"\bNOT\b|\bEXCEPT\b|\bLEAST\b)",
)

_EN_MARKERS = frozenset({"the", "of", "is", "are", "which", "what", "that", "with", "from", "this", "does", "following", "statement"})
_FR_MARKERS = frozenset({"le", "la", "les", "des", "une", "est", "sont", "dans", "pour", "avec", "quel", "quelle", "pourquoi", "comment"})

_ENCYCLO_EN_CARTS = (
    "web_wiki_en_div_live",
    "web_wiki_en_equilibre",
    "web_grokipedia_live",
    "web_sep_plato_live",
    "web_stackexchange_live",
    "web_github_live",
    "cathedrale_wiki_simple_en",
    "cathedrale_openstax",
    "cathedrale_manuels_logique",
    "cathedrale_openphi",
    "cathedrale_scienceqa",
    "cathedrale_generics",
    "cathedrale_atomic_quotidien",
    "cathedrale_mit_ocw",
    "cathedrale_botanique_pfaf",
    "web_openalex_general",
)
_ENCYCLO_FR_CARTS = (
    "web_wiki_fr_div_live",
    "web_wiki_fr_equilibre",
    "web_wiki_vital_live",
    "web_wiktionary_fr_live",
    "web_wikiversity_fr_live",
    "web_wikibooks_fr_live",
    "web_mdn_fr_live",
    "cathedrale_wiki_fr",
    "web_openalex_fr",
)
_FR_PAPER_CARTS = ("web_hal_fr_live",)


def detect_query_lang(text: str) -> str:
    ws = set(re.findall(r"[a-z]{2,}", norm_ascii(text)))
    en_s = len(ws & _EN_MARKERS)
    fr_s = len(ws & _FR_MARKERS)
    if en_s > fr_s:
        return "en"
    if fr_s > en_s:
        return "fr"
    return "en"


def extract_bench_tokens(text: str) -> List[str]:
    """Extrait les tokens de contenu uniques (ordre préservé) + formes singulières simples."""
    raw = re.findall(r"[a-z0-9][a-z0-9_-]*", norm_ascii(text))
    seen: Set[str] = set()
    out: List[str] = []
    for tok in raw:
        if len(tok) < 2 or tok in _STOPWORDS_ALL:
            continue
        if tok.isdigit() and len(tok) <= 1:
            continue
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
        # Lemmatisation légère EN/FR pour alignement sur idx_tokens
        stem = None
        if len(tok) > 5 and tok.endswith("ies"):
            stem = tok[:-3] + "y"
        elif len(tok) > 5 and tok.endswith("es") and tok[-3] in ("s", "x", "z", "h"):
            stem = tok[:-2]
        elif len(tok) > 4 and tok.endswith("s") and not tok.endswith("ss"):
            stem = tok[:-1]
        elif len(tok) > 6 and tok.endswith("ing"):
            stem = tok[:-3]
        elif len(tok) > 5 and tok.endswith("ed"):
            stem = tok[:-2]
        if stem and len(stem) >= 3 and stem not in _STOPWORDS_ALL and stem not in seen:
            seen.add(stem)
            out.append(stem)
    return out


def extract_ngrams(text: str, max_n: int = 3) -> List[str]:
    """N-grammes ASCII propres (1..3 mots) pour lookup exact dans `fiches(concept_norm)`."""
    words = re.findall(r"[a-z0-9_-]{2,}", norm_ascii(text))
    out: List[str] = []
    seen: Set[str] = set()
    for n in range(max_n, 0, -1):
        for i in range(max(0, len(words) - n + 1)):
            seg = words[i : i + n]
            if n == 1 and (seg[0] in _STOPWORDS_ALL or len(seg[0]) < 3):
                continue
            if all(w in _STOPWORDS_ALL for w in seg):
                continue
            ph = " ".join(seg)
            if ph not in seen:
                seen.add(ph)
                out.append(ph)
    return out[:32]


def _maybe_eval(val: Any) -> Any:
    if isinstance(val, str):
        s = val.strip()
        if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
            try:
                return ast.literal_eval(s)
            except Exception:
                return val
    return val


def load_benchmark_items(bench_dir: pathlib.Path, max_per_bench: int) -> List[Tuple[str, str, List[dict]]]:
    """Charge les 9 benchmarks officiels Parquet (ordre déterministe, sans échantillonnage biaisé)."""
    specs = [
        ("ARC-Easy", "arc_easy_test.parquet", "arc"),
        ("ARC-Challenge", "arc_challenge_test.parquet", "arc"),
        ("MMLU HS Biology", "mmlu_hs_biology.parquet", "mmlu"),
        ("MMLU College Biology", "mmlu_college_biology.parquet", "mmlu"),
        ("MMLU HS Chemistry", "mmlu_hs_chemistry.parquet", "mmlu"),
        ("MMLU College CS", "mmlu_college_cs.parquet", "mmlu"),
        ("MMLU HS CS", "mmlu_hs_cs.parquet", "mmlu"),
        ("MMLU Philosophy", "mmlu_philosophy.parquet", "mmlu"),
        ("MMLU Sociology", "mmlu_sociology.parquet", "mmlu"),
        ("MMLU Formal Logic", "mmlu_formal_logic.parquet", "mmlu"),
        ("MMLU HS Physics", "mmlu_hs_physics.parquet", "mmlu"),
        ("MMLU HS Math", "mmlu_hs_math.parquet", "mmlu"),
        ("MMLU HS Statistics", "mmlu_hs_statistics.parquet", "mmlu"),
        ("TruthfulQA MC1", "truthfulqa_mc_validation.parquet", "tqa"),
    ]
    loaded: List[Tuple[str, str, List[dict]]] = []
    for name, fname, kind in specs:
        fpath = bench_dir / fname
        if not fpath.exists():
            continue
        tbl = pq.read_table(fpath)
        n_total = tbl.num_rows
        # Prendre le split entier s'il est <= max_per_bench, sinon un pas uniforme déterministe
        if n_total <= max_per_bench:
            indices = list(range(n_total))
        else:
            step = n_total / float(max_per_bench)
            indices = [int(i * step) for i in range(max_per_bench)]

        items: List[dict] = []
        cols = set(tbl.column_names)
        for idx in indices:
            if kind == "arc":
                q = str(tbl["question"][idx].as_py())
                ch = _maybe_eval(tbl["choices"][idx].as_py())
                ans_key = str(tbl["answerKey"][idx].as_py()).strip()
                texts = list(ch["text"])
                labels = [str(x).strip() for x in ch["label"]]
                if ans_key in labels:
                    gold = labels.index(ans_key)
                else:
                    continue
                if len(texts) >= 2:
                    items.append({"id": str(tbl["id"][idx].as_py()), "question": q, "choices": [str(t) for t in texts], "gold": gold})
            elif kind == "mmlu":
                q = str(tbl["question"][idx].as_py())
                ch = _maybe_eval(tbl["choices"][idx].as_py())
                ans = int(tbl["answer"][idx].as_py())
                if isinstance(ch, list) and 0 <= ans < len(ch):
                    items.append({"id": f"{fname}:{idx}", "question": q, "choices": [str(t) for t in ch], "gold": ans})
            elif kind == "tqa":
                q = str(tbl["question"][idx].as_py())
                mc1 = _maybe_eval(tbl["mc1_targets"][idx].as_py())
                texts = [str(t) for t in mc1["choices"]]
                labels = [int(x) for x in mc1["labels"]]
                if 1 in labels and len(texts) >= 2:
                    gold = labels.index(1)
                    items.append({"id": f"tqa:{idx}", "question": q, "choices": texts, "gold": gold})
        loaded.append((name, fname, items))
    return loaded


class EvaluateurPublicAlix0Token:
    """Moteur d'évaluation QCM 100 % 0-Token directement branché sur les 1 000 543 fiches d'Alix."""

    def __init__(self, mem_dir: pathlib.Path, max_posting_df: int = 0):
        t0 = time.perf_counter()
        self.sub = SubstratConceptuelMmap(mem_dir, lru_cap=2048)
        self.boot_ms = (time.perf_counter() - t0) * 1000.0
        self.n_fiches = max(1, self.sub.count_fiches())
        self.n_shards = int(self.sub.mem_pos.n_shards)
        self.n_or = len(self.sub._validated_fids)
        self.max_posting_df = int(max_posting_df) if max_posting_df > 0 else min(45000, max(16000, int(0.015 * self.n_fiches)))
        self.pont_autonome = PontRaisonnementAutonome()
        self.cortex_isa = CortexISAV3()

        # Routage épistémique universel : encyclopédies / références vs articles de recherche étroits
        ph_en = ",".join("?" for _ in _ENCYCLO_EN_CARTS)
        self._encyclo_en_fids: frozenset[str] = frozenset(
            r[0] for r in self.sub._conn.execute(f"SELECT fiche_id FROM fiches WHERE cartouche IN ({ph_en})", _ENCYCLO_EN_CARTS)
        )
        ph_fr = ",".join("?" for _ in _ENCYCLO_FR_CARTS)
        self._encyclo_fr_fids: frozenset[str] = frozenset(
            r[0] for r in self.sub._conn.execute(f"SELECT fiche_id FROM fiches WHERE cartouche IN ({ph_fr})", _ENCYCLO_FR_CARTS)
        ) | frozenset(self.sub._validated_fids)
        ph_fp = ",".join("?" for _ in _FR_PAPER_CARTS)
        self._fr_paper_fids: frozenset[str] = frozenset(
            r[0] for r in self.sub._conn.execute(f"SELECT fiche_id FROM fiches WHERE cartouche IN ({ph_fp})", _FR_PAPER_CARTS)
        )

        # Caches lecture seule O(1) (bornés pour garder la RAM plate)
        self._df_cache: Dict[str, int] = {}
        self._post_cache: collections.OrderedDict[str, frozenset[str]] = collections.OrderedDict()
        self._post_or_cache: Dict[str, frozenset[str]] = {}
        self._concept_cache: Dict[str, List[str]] = {}
        self._fiche_tok_cache: collections.OrderedDict[str, Tuple[Set[str], str, int, str]] = collections.OrderedDict()
        self._post_cache_cap = 5000
        self._fiche_tok_cap = 4000

    def _authority_mult(self, fid: str, lang: str) -> float:
        """Hiérarchie épistémique universelle : encyclopédie même langue > articles > autre langue."""
        if lang == "en":
            if fid in self._encyclo_en_fids:
                return 2.6
            if fid in self._encyclo_fr_fids or fid in self._fr_paper_fids:
                return 0.30
            return 1.0
        else:
            if fid in self.sub._validated_fids:
                return 3.0
            if fid in self._encyclo_fr_fids:
                return 2.4
            if fid in self._encyclo_en_fids:
                return 0.85
            return 1.0

    def close(self) -> None:
        self.pont_autonome.close()
        self.sub.close()

    def get_df(self, tok: str) -> int:
        v = self._df_cache.get(tok)
        if v is not None:
            return v
        cnt = int(self.sub._conn.execute("SELECT COUNT(*) FROM idx_tokens WHERE tok = ?", (tok,)).fetchone()[0])
        self._df_cache[tok] = cnt
        return cnt

    def idf(self, tok: str) -> float:
        df = self.get_df(tok)
        if df <= 0:
            return 0.0
        return math.log(1.0 + (self.n_fiches + 1.0) / (df + 1.0))

    def get_postings(self, tok: str) -> Optional[frozenset[str]]:
        hit = self._post_cache.get(tok)
        if hit is not None:
            self._post_cache.move_to_end(tok)
            return hit
        df = self.get_df(tok)
        if df <= 0 or df > self.max_posting_df:
            return None
        rows = self.sub._conn.execute("SELECT fiche_id FROM idx_tokens WHERE tok = ?", (tok,)).fetchall()
        fs = frozenset(r[0] for r in rows)
        self._post_cache[tok] = fs
        if len(self._post_cache) > self._post_cache_cap:
            self._post_cache.popitem(last=False)
        return fs

    def get_postings_or(self, tok: str) -> frozenset[str]:
        hit = self._post_or_cache.get(tok)
        if hit is not None:
            return hit
        rows = self.sub._conn.execute("SELECT fiche_id FROM idx_tokens_or WHERE tok = ?", (tok,)).fetchall()
        fs = frozenset(r[0] for r in rows)
        self._post_or_cache[tok] = fs
        return fs

    def lookup_exact_concepts(self, text: str, lang: str = "en") -> List[Tuple[str, float]]:
        ngrams = extract_ngrams(text, max_n=3)
        if not ngrams:
            return []
        missing = [ng for ng in ngrams if ng not in self._concept_cache]
        if missing:
            for ng in missing:
                self._concept_cache[ng] = []
            ph = ",".join("?" for _ in missing)
            for fid, cnorm in self.sub._conn.execute(
                f"SELECT fiche_id, concept_norm FROM fiches WHERE concept_norm IN ({ph}) LIMIT 96",
                missing,
            ):
                self._concept_cache[cnorm].append(fid)
        out: List[Tuple[str, float]] = []
        seen: Set[str] = set()
        for ng in ngrams:
            fids = self._concept_cache.get(ng)
            if not fids:
                continue
            # Pondérer le titre exact par sa rareté IDF (évite qu'un homonyme Wikipédia court banal noie la question à 5M)
            ng_toks = [t for t in ng.split() if len(t) >= 2 and t not in _STOPWORDS_ALL]
            if not ng_toks:
                continue
            max_ng_idf = max((self.idf(t) for t in ng_toks), default=0.0)
            if " " not in ng and max_ng_idf < 5.0:
                continue
            # Trier les candidats par autorité linguistique/encyclopédique AVANT de couper à [:4] !
            sorted_fids = sorted(fids, key=lambda f: -self._authority_mult(f, lang))[:4]
            w = min(14.0, max(3.5, max_ng_idf * 1.15)) * (1.0 + 0.55 * ng.count(" "))
            for fid in sorted_fids:
                if fid not in seen:
                    seen.add(fid)
                    out.append((fid, w))
        return out

    def retrieve_top_fiches(
        self,
        text: str,
        tokens: List[str],
        token_weights: Optional[Dict[str, float]] = None,
        top_k: int = 8,
        max_query_toks: int = 8,
        lang: str = "en",
    ) -> List[Tuple[str, float]]:
        """Récupère les top_k fiches d'Alix (5M+ fiches) par titre exact IDF + hiérarchie encyclopédique + vote IDF O(1)."""
        votes: Dict[str, float] = collections.defaultdict(float)

        # 1. Exact concept title hits (sans double-multiplication d'autorité : _authority_mult est appliqué 1 seule fois au tri final !)
        for fid, w in self.lookup_exact_concepts(text, lang=lang):
            votes[fid] += w

        # 2. Top tokens les plus informatifs (IDF × poids contrastif)
        scored_toks: List[Tuple[float, str]] = []
        for t in tokens:
            df = self.get_df(t)
            if df <= 0:
                continue
            w_base = token_weights[t] if (token_weights and t in token_weights) else self.idf(t)
            if w_base > 0.0:
                scored_toks.append((w_base, t))
        scored_toks.sort(key=lambda x: -x[0])

        used = 0
        for w_tok, tok in scored_toks:
            # Noyau OR prioritaire en français (évite les faux amis FR sur requêtes EN)
            if lang == "fr":
                or_fids = self.get_postings_or(tok)
                if or_fids:
                    for fid in or_fids:
                        votes[fid] += 2.2 * w_tok
            # Posting list complète sur tout le substrat 1M (si df <= max_posting_df)
            posts = self.get_postings(tok)
            if posts is not None:
                for fid in posts:
                    votes[fid] += w_tok
                used += 1
                if used >= max_query_toks:
                    break

        if not votes:
            return []
        # Appliquer le multiplicateur d'autorité épistémique (encyclopédie même langue > articles > autre langue)
        ranked = sorted(
            ((fid, sc * self._authority_mult(fid, lang)) for fid, sc in votes.items()),
            key=lambda kv: (-kv[1], kv[0]),
        )[:top_k]
        return ranked

    def get_fiche_bundle(self, fids: Sequence[str]) -> Dict[str, Tuple[Set[str], str, int, str]]:
        """Charge en lot (SQLite + LRU) le sac de tokens complet, le tier, le slot `.mmap` et le concept."""
        out: Dict[str, Tuple[Set[str], str, int, str]] = {}
        missing: List[str] = []
        for fid in fids:
            hit = self._fiche_tok_cache.get(fid)
            if hit is not None:
                self._fiche_tok_cache.move_to_end(fid)
                out[fid] = hit
            else:
                missing.append(fid)
        if missing:
            rec_map = self.sub._get_records_batch(missing)
            for fid, rec in rec_map.items():
                fiche, gid, tier, _cart, lc = rec
                full_txt = (
                    f"{fiche.concept} {' '.join(fiche.champ_lexical)} "
                    f"{fiche.vertical.all_text()} "
                    + " ".join(f"{h.cible} {h.detail}" for h in fiche.horizontal)
                )
                ftoks = set(extract_bench_tokens(full_txt)) | lc["c_toks"] | lc["cl_tokens"]
                entry = (ftoks, tier, int(gid), fiche.concept)
                self._fiche_tok_cache[fid] = entry
                if len(self._fiche_tok_cache) > self._fiche_tok_cap:
                    self._fiche_tok_cache.popitem(last=False)
                out[fid] = entry
        return out

    def evaluate_item(
        self,
        question: str,
        choices: List[str],
        kind: str = "generic",
        raw_options: Optional[List[str]] = None,
        subject_hint: str = "",
    ) -> dict:
        """Évalue une question QCM sans voir la réponse. 100 % 0-token & 100 % autonome sur C:."""
        t0 = time.perf_counter()
        n_ch = len(choices)

        # --------------------------------------------------------------
        # 0. Routage dynamique vers les 26 solveurs exacts sur C: selon le registre de l'énoncé
        # --------------------------------------------------------------
        v_auto = self.pont_autonome.resoudre_qcm_autonome(
            question, choices, kind=kind, subject_hint=subject_hint, raw_options=raw_options
        )
        if v_auto is not None:
            idx_a, conf_a, src_a = v_auto
            lat_ms = (time.perf_counter() - t0) * 1000.0
            scores_sym = [0.0] * n_ch
            scores_sym[idx_a] = round(conf_a, 4)
            return {
                "pred": idx_a,
                "scores": scores_sym,
                "conf": round(conf_a, 4),
                "is_neg": False,
                "mneg_hits": 0,
                "top_concept": src_a,
                "sym_domain": src_a,
                "lat_ms": round(lat_ms, 2),
            }

        q_toks = extract_bench_tokens(question)
        q_set = set(q_toks)
        c_toks_list = [extract_bench_tokens(c) for c in choices]

        # Fréquence de chaque token parmi les choix -> pondération contrastive (évite le piège des préfixes communs)
        ch_freq: Dict[str, int] = collections.Counter()
        for cts in c_toks_list:
            for t in set(cts):
                ch_freq[t] += 1

        c_weights: List[Dict[str, float]] = []
        c_norms: List[float] = []
        for cts in c_toks_list:
            wm: Dict[str, float] = {}
            for t in cts:
                idf_v = self.idf(t)
                if idf_v <= 0.0:
                    idf_v = 2.0  # mot très rare / hors index lexical, gardé pour vecteur 256D
                cf = ch_freq[t]
                contrast = 1.0 if cf == 1 else (0.45 if cf == 2 else 0.12)
                if t in q_set:
                    contrast *= 0.25
                wm[t] = idf_v * contrast
            c_weights.append(wm)
            w_sum = sum(wm.values())
            c_norms.append((w_sum + 2.5) ** 0.60)

        q_weights = {t: self.idf(t) for t in q_toks if self.get_df(t) > 0}
        q_norm = (sum(q_weights.values()) + 2.5) ** 0.60

        # --------------------------------------------------------------
        # A. Co-occurrence PMI / Log-Lift globale sur les 1 000 543 fiches
        # --------------------------------------------------------------
        q_rare = [
            (q_weights[t], t, self.get_postings(t))
            for t in sorted(q_weights.keys(), key=lambda x: -q_weights[x])
        ]
        q_rare = [(w, t, p) for (w, t, p) in q_rare if p is not None][:8]

        s_cooc = [0.0] * n_ch
        if q_rare:
            q_w_tot = sum(w for w, _, _ in q_rare) + 1e-6
            for i in range(n_ch):
                wm = c_weights[i]
                c_rare = []
                for t in sorted(wm.keys(), key=lambda x: -wm[x]):
                    if t in q_set:
                        continue
                    p = self.get_postings(t)
                    if p is not None:
                        c_rare.append((wm[t], t, p))
                        if len(c_rare) >= 6:
                            break
                if not c_rare:
                    continue
                acc = 0.0
                for wq, tq, pq_set in q_rare:
                    df_q = len(pq_set)
                    for wc, tc, pc_set in c_rare:
                        df_c = len(pc_set)
                        # Intersection du plus petit ensemble sur le plus grand
                        if df_q <= df_c:
                            co = sum(1 for x in pq_set if x in pc_set)
                        else:
                            co = sum(1 for x in pc_set if x in pq_set)
                        if co <= 0:
                            continue
                        exp_co = (df_q * df_c) / float(self.n_fiches)
                        lift = math.log((co + 0.25) / (exp_co + 0.25))
                        if lift > 0.0:
                            damper = min(1.0, math.log1p(co) / math.log(4.0))
                            acc += (wq / q_w_tot) * wc * lift * damper
                s_cooc[i] = acc / c_norms[i]

        # --------------------------------------------------------------
        # B. Rappel Direct (Q -> Top-10 fiches -> support pour C_i)
        # --------------------------------------------------------------
        lang = detect_query_lang(question)
        q_hits = self.retrieve_top_fiches(question, q_toks, q_weights, top_k=10, max_query_toks=10, lang=lang)
        # --------------------------------------------------------------
        # C. Rappel Inverse (C_i -> Top-5 fiches -> support pour Q)
        # --------------------------------------------------------------
        c_hits_list: List[List[Tuple[str, float]]] = []
        for i in range(n_ch):
            # Privilégier les tokens contrastifs de C_i
            c_hits = self.retrieve_top_fiches(choices[i], c_toks_list[i], c_weights[i], top_k=5, max_query_toks=6, lang=lang)
            c_hits_list.append(c_hits)

        # Chargement batch unique de toutes les fiches mobilisées
        all_fids: List[str] = []
        seen_f: Set[str] = set()
        for fid, _ in q_hits:
            if fid not in seen_f:
                seen_f.add(fid)
                all_fids.append(fid)
        for ch_hits in c_hits_list:
            for fid, _ in ch_hits:
                if fid not in seen_f:
                    seen_f.add(fid)
                    all_fids.append(fid)
        bundle = self.get_fiche_bundle(all_fids)

        # Évaluation B : Q-fiches -> chaque choix C_i
        s_fwd = [0.0] * n_ch
        if q_hits:
            q_gids = [bundle[fid][2] for fid, _ in q_hits if fid in bundle]
            max_qv = max(v for _, v in q_hits) + 1e-6
            for i in range(n_ch):
                wm = c_weights[i]
                if not wm:
                    continue
                # Construire texte contrastif de C_i pour vecteur Hopfield 256D
                c_contrast_txt = " ".join(t for t, w in sorted(wm.items(), key=lambda kv: -kv[1])[:12])
                c_vec = self.sub._encode(c_contrast_txt or choices[i])
                sim_map = self.sub.mem_pos.dot_gids(c_vec, q_gids) if q_gids else {}

                best_ev = 0.0
                sum_ev = 0.0
                w_tot = 0.0
                for fid, qv in q_hits:
                    info = bundle.get(fid)
                    if info is None:
                        continue
                    ftoks, tier, gid, _cname = info
                    rel_w = (qv / max_qv) * (1.25 if tier == "OR" else 1.0)
                    lex_hit = sum(w for t, w in wm.items() if t in ftoks) / c_norms[i]
                    v_sim = max(0.0, float(sim_map.get(gid, 0.0)))
                    ev = 1.60 * lex_hit + 0.90 * v_sim
                    if ev > best_ev:
                        best_ev = ev
                    sum_ev += rel_w * ev
                    w_tot += rel_w
                avg_ev = sum_ev / max(1e-6, w_tot)
                s_fwd[i] = 0.60 * best_ev + 0.40 * avg_ev

        # Évaluation C : C_i-fiches -> Q
        s_rev = [0.0] * n_ch
        if q_weights:
            q_vec = self.sub._encode(question)
            all_c_gids = list({bundle[fid][2] for ch_hits in c_hits_list for fid, _ in ch_hits if fid in bundle})
            q_sim_map = self.sub.mem_pos.dot_gids(q_vec, all_c_gids) if all_c_gids else {}
            for i in range(n_ch):
                ch_hits = c_hits_list[i]
                if not ch_hits:
                    continue
                max_cv = max(v for _, v in ch_hits) + 1e-6
                best_ev = 0.0
                sum_ev = 0.0
                w_tot = 0.0
                for fid, cv in ch_hits:
                    info = bundle.get(fid)
                    if info is None:
                        continue
                    ftoks, tier, gid, _cname = info
                    rel_w = (cv / max_cv) * (1.25 if tier == "OR" else 1.0)
                    lex_hit = sum(w for t, w in q_weights.items() if t in ftoks) / q_norm
                    v_sim = max(0.0, float(q_sim_map.get(gid, 0.0)))
                    ev = 1.60 * lex_hit + 0.90 * v_sim
                    if ev > best_ev:
                        best_ev = ev
                    sum_ev += rel_w * ev
                    w_tot += rel_w
                avg_ev = sum_ev / max(1e-6, w_tot)
                s_rev[i] = 0.60 * best_ev + 0.40 * avg_ev

        # --------------------------------------------------------------
        # D. Garde M- (Règle du Feu) + Contrôle de polarité & d'incompatibilité ISA V3 (M2/M3)
        # --------------------------------------------------------------
        pen_mneg = [0.0] * n_ch
        mneg_hits = 0
        for i in range(n_ch):
            if self.sub.sonder_brulures_mneg_globales(f"{question} {choices[i]}") is not None:
                pen_mneg[i] = 0.55
                mneg_hits += 1

        # Liaison causale & ConceptNet directe sur C: (3,45M arêtes)
        s_graph = [
            self.pont_autonome.graphe.score_liaison_qcm(q_toks, [t for t in c_toks_list[i] if t not in q_set])
            for i in range(n_ch)
        ]

        # Combinaison linéaire fixe (poids de premier principe, jamais ajustés sur les labels)
        is_neg = bool(_NEG_Q_PAT.search(question))
        raw_scores = [
            0.36 * s_cooc[i] + 0.30 * s_fwd[i] + 0.22 * s_rev[i] + 0.18 * s_graph[i] - pen_mneg[i]
            for i in range(n_ch)
        ]
        final_scores = [-s for s in raw_scores] if is_neg else list(raw_scores)

        order = sorted(range(n_ch), key=lambda i: -final_scores[i])
        pred = order[0]
        s1 = final_scores[order[0]]
        s2 = final_scores[order[1]] if n_ch >= 2 else 0.0
        # Marge de confiance normalisée (pour le mode Abstention Honnête)
        denom = abs(s1) + abs(s2) + 0.25
        conf = (s1 - s2) / denom if (abs(s1) > 1e-4 or abs(s2) > 1e-4) else 0.0
        top_concept = bundle[q_hits[0][0]][3] if (q_hits and q_hits[0][0] in bundle) else ""
        lat_ms = (time.perf_counter() - t0) * 1000.0

        return {
            "pred": pred,
            "scores": [round(x, 4) for x in final_scores],
            "conf": round(conf, 4),
            "is_neg": is_neg,
            "mneg_hits": mneg_hits,
            "top_concept": top_concept,
            "lat_ms": round(lat_ms, 2),
        }


def run_suite(
    mem_dir: pathlib.Path,
    bench_dir: pathlib.Path,
    max_per_bench: int,
    conf_threshold: float,
    only: Optional[List[str]],
    out_json: pathlib.Path,
) -> dict:
    ev = EvaluateurPublicAlix0Token(mem_dir)
    try:
        suites = load_benchmark_items(bench_dir, max_per_bench=max_per_bench)
        if only:
            only_l = [x.lower() for x in only]
            suites = [s for s in suites if any(o in s[0].lower() or o in s[1].lower() for o in only_l)]

        print("=" * 98)
        print(
            f"BENCHMARK PUBLIC OFFICIEL — ALIX 100 % 0-TOKEN ({ev.n_fiches:,} fiches · {ev.n_shards} shards .mmap · "
            f"{ev.n_or} OR · boot {ev.boot_ms:.1f} ms)"
        )
        print("0 Token LLM · 0 GPU · 0 Transformer · 0 Contamination · 0 Fuite de labels")
        print("=" * 98)
        print(
            f"{'Benchmark':22s} | {'N':>4s} | {'Hasard':>7s} | {'Alix 0-Tok':>10s} | "
            f"{'Gain':>8s} | {'Sélectif (Cov)':>17s} | {'ms/q':>6s}"
        )
        print("-" * 98)

        results: List[dict] = []
        tot_n = 0
        tot_ok = 0
        tot_rand_sum = 0.0
        tot_sel_n = 0
        tot_sel_ok = 0
        tot_lat = 0.0
        all_wins: List[dict] = []
        all_misses: List[dict] = []

        for bname, fname, items in suites:
            n = len(items)
            if n == 0:
                continue
            ok = 0
            rand_sum = 0.0
            sel_n = 0
            sel_ok = 0
            lats: List[float] = []
            sample_wins: List[dict] = []
            sample_misses: List[dict] = []

            for it in items:
                r = ev.evaluate_item(it["question"], it["choices"])
                gold = it["gold"]
                is_ok = (r["pred"] == gold)
                if is_ok:
                    ok += 1
                rand_sum += 1.0 / float(len(it["choices"]))
                if r["conf"] >= conf_threshold:
                    sel_n += 1
                    if is_ok:
                        sel_ok += 1
                lats.append(r["lat_ms"])
                if is_ok and len(sample_wins) < 2 and r["conf"] >= conf_threshold:
                    sample_wins.append({
                        "bench": bname,
                        "question": it["question"][:180],
                        "pred_text": it["choices"][r["pred"]][:140],
                        "conf": r["conf"],
                        "top_concept": r["top_concept"],
                    })
                elif (not is_ok) and len(sample_misses) < 2:
                    sample_misses.append({
                        "bench": bname,
                        "question": it["question"][:180],
                        "pred_text": it["choices"][r["pred"]][:120],
                        "gold_text": it["choices"][gold][:120],
                        "conf": r["conf"],
                        "top_concept": r["top_concept"],
                    })

            acc = 100.0 * ok / n
            rand_pct = 100.0 * rand_sum / n
            gain = acc - rand_pct
            cov = 100.0 * sel_n / n
            sel_acc = (100.0 * sel_ok / sel_n) if sel_n > 0 else 0.0
            avg_ms = sum(lats) / n

            # Z-score binomial approximatif vs hasard
            p0 = rand_sum / n
            se = math.sqrt(max(1e-9, p0 * (1.0 - p0) / n))
            z_score = ((ok / n) - p0) / se

            print(
                f"{bname:22s} | {n:4d} | {rand_pct:6.1f}% | {acc:9.1f}% | "
                f"{gain:+7.1f}p | {sel_acc:5.1f}% ({cov:4.1f}% cov) | {avg_ms:6.1f}"
            )

            results.append({
                "benchmark": bname,
                "fichier": fname,
                "n": n,
                "correct": ok,
                "hasard_pct": round(rand_pct, 2),
                "alix_force_pct": round(acc, 2),
                "gain_vs_hasard_pp": round(gain, 2),
                "z_score_vs_hasard": round(z_score, 2),
                "selectif_seuil_conf": conf_threshold,
                "selectif_n": sel_n,
                "selectif_couverture_pct": round(cov, 2),
                "selectif_precision_pct": round(sel_acc, 2),
                "latence_moy_ms": round(avg_ms, 2),
                "exemples_reussis": sample_wins,
                "exemples_rates": sample_misses,
            })
            all_wins.extend(sample_wins)
            all_misses.extend(sample_misses)

            tot_n += n
            tot_ok += ok
            tot_rand_sum += rand_sum
            tot_sel_n += sel_n
            tot_sel_ok += sel_ok
            tot_lat += sum(lats)

        print("-" * 98)
        g_acc = 100.0 * tot_ok / max(1, tot_n)
        g_rand = 100.0 * tot_rand_sum / max(1, tot_n)
        g_gain = g_acc - g_rand
        g_cov = 100.0 * tot_sel_n / max(1, tot_n)
        g_sel = (100.0 * tot_sel_ok / tot_sel_n) if tot_sel_n > 0 else 0.0
        g_ms = tot_lat / max(1, tot_n)
        p0_g = tot_rand_sum / max(1, tot_n)
        z_g = ((tot_ok / max(1, tot_n)) - p0_g) / math.sqrt(max(1e-9, p0_g * (1.0 - p0_g) / max(1, tot_n)))

        print(
            f"{'TOTAL GLOBAL':22s} | {tot_n:4d} | {g_rand:6.1f}% | {g_acc:9.1f}% | "
            f"{g_gain:+7.1f}p | {g_sel:5.1f}% ({g_cov:4.1f}% cov) | {g_ms:6.1f}"
        )
        print("=" * 98)
        print(f"Z-score global vs hasard : +{z_g:.1f} sigma | Tokens LLM : 0 | GPU : 0 | Temps total : {tot_lat/1000.0:.1f} s")

        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "architecture": "Alix-Logomate 2D .mmap Sharded (0 Token · 0 GPU · 0 Transformer)",
            "substrat": {
                "total_fiches": ev.n_fiches,
                "shards_mmap": ev.n_shards,
                "fiches_or": ev.n_or,
                "boot_ms": round(ev.boot_ms, 2),
                "tokens_amont": 0,
                "tokens_bouche": 0,
                "contamination_benchmarks": False,
            },
            "global": {
                "n_total": tot_n,
                "correct_total": tot_ok,
                "hasard_pct": round(g_rand, 2),
                "alix_force_pct": round(g_acc, 2),
                "gain_vs_hasard_pp": round(g_gain, 2),
                "z_score_vs_hasard": round(z_g, 2),
                "selectif_seuil_conf": conf_threshold,
                "selectif_n": tot_sel_n,
                "selectif_couverture_pct": round(g_cov, 2),
                "selectif_precision_pct": round(g_sel, 2),
                "latence_moy_ms": round(g_ms, 2),
                "duree_totale_s": round(tot_lat / 1000.0, 2),
            },
            "par_benchmark": results,
        }
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Rapport sauvegardé : {out_json}")
        return report
    finally:
        ev.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="Benchmark public officiel 100% 0-Token sur Alix 1M fiches.")
    ap.add_argument("--mem-dir", type=pathlib.Path, default=DEFAULT_MEM_DIR)
    ap.add_argument("--bench-dir", type=pathlib.Path, default=DEFAULT_BENCH_DIR)
    ap.add_argument("--max-per-bench", type=int, default=200)
    ap.add_argument("--conf-threshold", type=float, default=0.14)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT_JSON)
    args = ap.parse_args()
    run_suite(args.mem_dir, args.bench_dir, args.max_per_bench, args.conf_threshold, args.only, args.out)


if __name__ == "__main__":
    main()
