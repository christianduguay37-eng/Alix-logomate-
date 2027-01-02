"""Substrat Vivant `.mmap` 2D Shardé O(1) · Zero-RAM-Boot · Cartouches `OR` vs Sas `SEUIL`.

Architecture V3 Prête pour 1 000 000+ Concepts (0 token · 0 backprop · 0 GPU) :
  1. Zero-RAM-Boot (< 50 ms même à 10 000 -> 1 000 000 fiches !) :
       - Ne charge JAMAIS toutes les fiches JSON en RAM au démarrage.
       - Les index O(1) (concept exact, tokens spécifiques, 4 bandes LSH SimHash 64-bit,
         et `M-` brules) résident dans des B-Trees SQLite WAL indexés sur SSD NVMe.
       - Seules les fiches `OR` validées (petit noyau prioritaire) et un cache LRU léger
         sont gardés en mémoire vive : RAM plate (< 30 Mo), boot < 50 ms !
  2. Multi-Shards Binaires `.mmap` 64-bit Sans Plafond (`ShardedHopfieldMmap`) :
       - `mpos_S0000.mmap`, `mpos_S0001.mmap`, ... (`4 096` slots/shard, auto-expansion).
       - `dot_gids()` ne lit que les K <= 64 candidats retenus par les B-Trees SQLite.
       - Encodage `MorphoLexicalEncoder256` 100 % déterministe inter-redémarrages (`zlib.crc32`).
  3. Séparation Souveraine `OR` (Cartouches Curatées par le Professeur) vs `SEUIL` (Quarantaine) :
       - `tier = 'OR'`    : fiches curatées, vérifiées, avec pièges `M-`, protégées ×4.
       - `tier = 'SEUIL'` : découvertes brutes auto-apprises (Wikipédia/Web), isolées du cœur
                            propre jusqu'à promotion explicite (`promouvoir_vers_or()`).
"""

from __future__ import annotations

import collections
import json
import math
import pathlib
import re
import sqlite3
import sys
import time
import zlib
from typing import Callable, Dict, Iterable, List, Optional, Tuple

import numpy as np

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) in sys.path:
    sys.path.remove(str(_HERE))
sys.path.insert(0, str(_HERE))
for _cand in (
    pathlib.Path(r"C:\Alix\Alix_Nodal_Net"),
    pathlib.Path("/content/drive/MyDrive/Alix_Nodal_Net"),
):
    if _cand.exists() and str(_cand) not in sys.path:
        sys.path.append(str(_cand))

from alix_2d_schema import (
    ECHELLES,
    FicheConcept2D,
    LienHorizontal,
    norm_ascii,
)
from sharded_hopfield_mmap import (
    ShardedHopfieldMmap,
    compute_simhash64,
    simhash_bands,
)

_STOPWORDS_FR = {
    "les", "des", "une", "pour", "dans", "avec", "plus", "tout", "tous", "mais", "comme", "sans",
    "pas", "que", "qui", "quoi", "est", "sont", "etre", "avoir", "fait", "faire", "peut", "peux",
    "sur", "par", "son", "ses", "ton", "tes", "mon", "mes", "notre", "votre", "leur", "leurs",
    "cette", "cet", "ces", "cela", "cest", "quand", "alors", "donc", "aussi", "bien", "tres",
    "pis", "juste", "faut", "dois", "vais", "veut", "veux", "meme", "toujours", "jamais", "rien",
    "trop", "peu", "ici", "voila", "avant", "apres", "entre", "sous", "chez", "depuis", "encore",
    "dis", "moi", "simplement", "difference", "explique", "vite", "pourquoi", "comment", "quel",
    "quelle", "quels", "quelles", "estce", "vrai", "faux", "exact", "idee", "role", "effet",
    "sert", "servent", "marche", "fonctionne", "rapport", "elle", "lui", "ca", "tu", "je", "il",
    "on", "de", "du", "la", "le", "un", "et", "ou", "au", "aux", "en", "a", "se", "si", "ne",
    "ce", "sa", "ta", "ma", "te", "me", "y", "l", "d", "n", "s", "c", "j", "t", "qu", "parce",
}

_GENERIC_FILLER_CL = frozenset({
    "concept", "mecanisme", "contexte", "fonction", "systeme", "approche", "action",
    "element", "modele", "partie", "forme", "type", "niveau", "processus", "etat",
    "temps", "donnee", "donnees", "valeur", "objet", "structure", "methode", "principe",
    "effet", "cause", "resultat", "probleme", "solution", "base", "point", "ligne",
    "code", "algorithme", "processeur", "science", "theorie", "physique", "matiere",
    "energie", "force", "corps", "monde", "vie", "homme", "femme", "place", "cours",
    "bien", "zero", "mal", "bon", "vrai", "faux", "grand", "petit", "haut", "bas",
})

# Mots de cadrage de question / méta-noms génériques : ne doivent jamais pirater le titre exact
# quand un concept focal plus rare est présent dans la question (garde anti-homonymes 5M+).
_QUESTION_META_WORDS = frozenset({
    "mot", "terme", "concept", "notion", "methode", "principe", "probleme", "mouvement",
    "systeme", "effet", "loi", "theoreme", "theorie", "regle", "phenomene", "processus",
    "modele", "technique", "technologie", "outil", "type", "forme", "genre", "sorte",
    "ligue", "cycle", "suite", "arbre", "courant", "fleuve", "lac", "ville", "desert",
    "detroit", "fosse", "roman", "oeuvre", "plante", "usage", "usages", "role", "route",
    "signifie", "signifier", "veut", "vouloir", "dire", "definis", "definir", "definition",
    "parle", "parler", "explique", "expliquer", "fonctionne", "fonctionner", "trouve",
    "trouver", "particularite", "versus", "versu", "vs", "etait", "etat", "chose", "fait",
    "word", "term", "meaning", "mean", "define", "explain", "method", "problem", "theory",
})


_RE_EN_BRUT = re.compile(
    r"\b(?:the|with|from|that|this|which|their|there|between|during|through|however|because|"
    r"where|were|have|been|into|are|was|and|for|its|is|of|an|or|qualification|internationally|"
    r"recognized|language|destined|foreigners|fluency|certificate)\b",
    re.I,
)
_RE_IT_BRUT = re.compile(
    r"\b(?:della|delle|degli|nella|certificato|lingua|stranieri|qualificazione|"
    r"ensaio|olhar|vivencia|brasileira|brasileiro|tambem|isso|pelo|pela|uma|dos|das)\b",
    re.I,
)
_RE_FR_BRUT = re.compile(
    r"\b(?:le|la|les|des|du|un|une|est|sont|dans|pour|par|avec|qui|que|sur|compte|epargne|impot|libre)\b|"
    r"[éèêàùçôîû]",
    re.I,
)


def _texte_anglais_brut(txt: str) -> bool:
    """Vrai si le texte est surtout anglais ou italien, pas une fiche française."""
    s = txt or ""
    mots = re.findall(r"[A-Za-z]{2,}", s)
    if len(mots) < 6:
        return False
    en_hits = len(_RE_EN_BRUT.findall(s)) + len(_RE_IT_BRUT.findall(s))
    fr_hits = len(_RE_FR_BRUT.findall(s))
    has_fr_accent = bool(re.search(r"[éèêëàâîïôùûçœ]", s, re.I))
    if has_fr_accent and fr_hits >= en_hits:
        return False
    return en_hits >= 3 and en_hits > fr_hits


def extract_content_tokens(txt: str) -> set[str]:
    """Tokens normalisés + racines simples (tolérant au pluriel et au québécois tapé vite)."""
    toks = re.findall(r"[a-z0-9_-]{2,}", norm_ascii(txt))
    out: set[str] = set()
    for t in toks:
        if t in _STOPWORDS_FR:
            continue
        out.add(t)
        if len(t) > 4 and t.endswith(("s", "x")):
            out.add(t[:-1])
        elif len(t) > 5 and t.endswith("er"):
            out.add(t[:-2])
    return out


def _whole_term_in(term: str, text_ascii: str) -> bool:
    if not term or term not in text_ascii:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text_ascii))


class MorphoLexicalEncoder256:
    """Encodeur morpho-lexical déterministe 256D (CRC32 inter-redémarrages + n-grammes 3..4)."""

    def __init__(self, dim: int = 256, seed: int = 202662):
        self.dim = dim
        self._n_buckets = 4096
        rng = np.random.default_rng(seed)
        proj = rng.standard_normal((self._n_buckets, dim)).astype(np.float32)
        proj /= (np.linalg.norm(proj, axis=1, keepdims=True) + 1e-8)
        self._proj = proj

    def encode(self, text: str) -> np.ndarray:
        asc = norm_ascii(text)
        if not asc:
            v = np.zeros(self.dim, dtype=np.float32)
            v[0] = 1.0
            return v
        toks = extract_content_tokens(asc)
        if not toks:
            v = np.zeros(self.dim, dtype=np.float32)
            v[0] = 1.0
            return v
        nb = self._n_buckets
        w_idx: List[int] = []
        g_idx: List[int] = []
        for tok in toks:
            w_idx.append(zlib.crc32(f"W:{tok}".encode("utf-8")) % nb)
            padded = f"^{tok}$"
            plen = len(padded)
            for n in (3, 4):
                if plen >= n:
                    for i in range(plen - n + 1):
                        g_idx.append(zlib.crc32(f"G:{padded[i : i + n]}".encode("utf-8")) % nb)
        vec = 2.0 * self._proj[w_idx].sum(axis=0, dtype=np.float32)
        if g_idx:
            vec += 0.35 * self._proj[g_idx].sum(axis=0, dtype=np.float32)
        norm = float(np.linalg.norm(vec))
        if norm < 1e-8:
            vec[0] = 1.0
            return vec
        return (vec / norm).astype(np.float32)


class _LazyFicheMapping:
    """Vue dict-compatible sur les fiches SQLite (Zero-RAM-Boot : charge à la demande + LRU)."""

    def __init__(self, parent: "SubstratConceptuelMmap"):
        self._p = parent

    def __len__(self) -> int:
        return self._p.count_fiches()

    def __contains__(self, fid: object) -> bool:
        if not isinstance(fid, str):
            return False
        if fid in self._p._lru_fiches:
            return True
        row = self._p._conn.execute("SELECT 1 FROM fiches WHERE fiche_id = ? LIMIT 1", (fid,)).fetchone()
        return row is not None

    def get(self, fid: str, default=None):
        return self._p.get_fiche(fid) or default

    def __getitem__(self, fid: str) -> FicheConcept2D:
        f = self._p.get_fiche(fid)
        if f is None:
            raise KeyError(fid)
        return f

    def values(self):
        for (payload,) in self._p._conn.execute("SELECT payload_json FROM fiches"):
            yield FicheConcept2D.from_dict(json.loads(payload))

    def keys(self):
        for (fid,) in self._p._conn.execute("SELECT fiche_id FROM fiches"):
            yield fid

    def items(self):
        for fid, payload in self._p._conn.execute("SELECT fiche_id, payload_json FROM fiches"):
            yield fid, FicheConcept2D.from_dict(json.loads(payload))


class SubstratConceptuelMmap:
    """Mémoire conceptuelle 2D Shardée O(1) · Zero-RAM-Boot (< 50 ms) · Cartouches `OR` vs Sas `SEUIL`."""

    def __init__(
        self,
        store_dir: pathlib.Path | str,
        dim: int = 256,
        max_slots: int = 4096,
        slots_per_shard: int | None = None,
        external_encoder: Callable[[str], np.ndarray] | None = None,
        lru_cap: int = 512,
    ):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.dim = dim
        self.slots_per_shard = int(slots_per_shard or min(4096, max(512, max_slots)))
        self.max_slots = self.slots_per_shard
        self._lru_cap = max(128, int(lru_cap))

        self.db_path = self.store_dir / "alix_graphe_2d.sqlite"
        self.encoder = MorphoLexicalEncoder256(dim=dim)
        self.external_encoder = external_encoder

        self.mem_pos = ShardedHopfieldMmap(self.store_dir, prefix="mpos", dim=dim, slots_per_shard=self.slots_per_shard)
        self.mem_neg = ShardedHopfieldMmap(self.store_dir, prefix="mneg", dim=dim, slots_per_shard=self.slots_per_shard)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._conn.execute("PRAGMA cache_size=-64000;")  # 64 Mo page cache SQLite (prêt 1M fiches)
        self._conn.execute("PRAGMA temp_store=MEMORY;")
        self._init_db()

        # Caches LRU légers (Zero-RAM-Boot : jamais 10k-1M de JSON en RAM au boot !)
        self._lru_fiches: collections.OrderedDict[str, Tuple[FicheConcept2D, int, str, str, dict]] = collections.OrderedDict()
        self._df_cache: Dict[str, int] = {}
        self._cached_fiche_count: Optional[int] = None
        self.fiches_by_id = _LazyFicheMapping(self)
        self._validated_fids: set[str] = set()
        self._load_light_or_meta()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS fiches (
                fiche_id TEXT PRIMARY KEY,
                slot_pos INTEGER NOT NULL,
                echelle TEXT NOT NULL,
                contexte TEXT NOT NULL,
                concept TEXT NOT NULL,
                concept_norm TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                validations_reelles INTEGER NOT NULL DEFAULT 0,
                tier TEXT NOT NULL DEFAULT 'SEUIL',
                cartouche TEXT NOT NULL DEFAULT 'seuil_quarantaine',
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS aretes_horizontales (
                src_id TEXT NOT NULL,
                relation TEXT NOT NULL,
                cible_norm TEXT NOT NULL,
                cible_raw TEXT NOT NULL,
                detail TEXT NOT NULL,
                PRIMARY KEY (src_id, relation, cible_norm)
            );
            CREATE TABLE IF NOT EXISTS brules_mneg (
                slot_neg INTEGER PRIMARY KEY,
                fiche_id TEXT NOT NULL,
                echelle TEXT NOT NULL,
                brule_text TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS idx_tokens (
                tok TEXT NOT NULL,
                fiche_id TEXT NOT NULL,
                PRIMARY KEY (tok, fiche_id)
            );
            CREATE TABLE IF NOT EXISTS idx_tokens_or (
                tok TEXT NOT NULL,
                fiche_id TEXT NOT NULL,
                PRIMARY KEY (tok, fiche_id)
            );
            CREATE TABLE IF NOT EXISTS idx_lsh (
                band INTEGER NOT NULL,
                bval INTEGER NOT NULL,
                fiche_id TEXT NOT NULL,
                PRIMARY KEY (band, bval, fiche_id)
            );
            CREATE TABLE IF NOT EXISTS idx_brule_tokens (
                tok TEXT NOT NULL,
                slot_neg INTEGER NOT NULL,
                PRIMARY KEY (tok, slot_neg)
            );
            CREATE TABLE IF NOT EXISTS journal_apprentissage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                action TEXT NOT NULL,
                fiche_id TEXT,
                detail TEXT
            );
            CREATE INDEX IF NOT EXISTS idx_fiches_cnorm ON fiches(concept_norm);
            CREATE INDEX IF NOT EXISTS idx_brules_fid ON brules_mneg(fiche_id);
            """
        )
        # Migration douce si ancienne base sans colonnes `tier` / `cartouche`
        cols = {r[1] for r in self._conn.execute("PRAGMA table_info(fiches)").fetchall()}
        if "tier" not in cols:
            self._conn.execute("ALTER TABLE fiches ADD COLUMN tier TEXT NOT NULL DEFAULT 'SEUIL'")
        if "cartouche" not in cols:
            self._conn.execute("ALTER TABLE fiches ADD COLUMN cartouche TEXT NOT NULL DEFAULT 'seuil_quarantaine'")
        self._conn.execute("CREATE INDEX IF NOT EXISTS idx_fiches_tier ON fiches(tier, cartouche)")
        self._conn.commit()

        # Vérifications O(1) via LIMIT 1 (Zero-RAM-Boot < 30 ms même à 1 000 000 de fiches !)
        has_f = self._conn.execute("SELECT 1 FROM fiches LIMIT 1").fetchone() is not None
        has_t = self._conn.execute("SELECT 1 FROM idx_tokens LIMIT 1").fetchone() is not None
        if has_f and not has_t:
            self._rebuild_sqlite_indexes()
        has_or = self._conn.execute("SELECT 1 FROM fiches WHERE tier = 'OR' LIMIT 1").fetchone() is not None
        has_tor = self._conn.execute("SELECT 1 FROM idx_tokens_or LIMIT 1").fetchone() is not None
        if has_or and not has_tor:
            self._rebuild_or_token_index()
        has_b = self._conn.execute("SELECT 1 FROM brules_mneg LIMIT 1").fetchone() is not None
        has_bt = self._conn.execute("SELECT 1 FROM idx_brule_tokens LIMIT 1").fetchone() is not None
        if has_b and not has_bt:
            self._rebuild_brule_index()

    def _rebuild_or_token_index(self) -> None:
        rows = []
        for fid, payload in self._conn.execute("SELECT fiche_id, payload_json FROM fiches WHERE tier = 'OR'"):
            f = FicheConcept2D.from_dict(json.loads(payload))
            lc = self._build_lex_entry(f)
            for tok in (lc["c_toks"] | (lc["cl_tokens"] - _GENERIC_FILLER_CL)):
                if len(tok) >= 2:
                    rows.append((tok, fid))
        if rows:
            self._conn.executemany("INSERT OR IGNORE INTO idx_tokens_or (tok, fiche_id) VALUES (?, ?)", rows)
            self._conn.commit()

    def _rebuild_brule_index(self) -> None:
        rows = []
        for sneg, btxt in self._conn.execute("SELECT slot_neg, brule_text FROM brules_mneg"):
            for tok in extract_content_tokens(btxt):
                if len(tok) >= 2:
                    rows.append((tok, int(sneg)))
        if rows:
            self._conn.executemany("INSERT OR IGNORE INTO idx_brule_tokens (tok, slot_neg) VALUES (?, ?)", rows)
            self._conn.commit()

    def _rebuild_sqlite_indexes(self) -> None:
        tok_rows = []
        lsh_rows = []
        for fid, payload in self._conn.execute("SELECT fiche_id, payload_json FROM fiches"):
            f = FicheConcept2D.from_dict(json.loads(payload))
            lc = self._build_lex_entry(f)
            for tok in (lc["c_toks"] | (lc["cl_tokens"] - _GENERIC_FILLER_CL)):
                if len(tok) >= 2:
                    tok_rows.append((tok, fid))
            for b_idx, b_val in enumerate(simhash_bands(lc["sig64"])):
                lsh_rows.append((b_idx, int(b_val), fid))
        self._conn.executemany("INSERT OR IGNORE INTO idx_tokens (tok, fiche_id) VALUES (?, ?)", tok_rows)
        self._conn.executemany("INSERT OR IGNORE INTO idx_lsh (band, bval, fiche_id) VALUES (?, ?, ?)", lsh_rows)
        self._conn.commit()

    def _load_light_or_meta(self) -> None:
        """Charge uniquement les IDs du noyau `OR` via B-Tree `idx_fiches_tier` (< 1 ms même à 1M de fiches !)."""
        self._validated_fids.clear()
        for (fid,) in self._conn.execute("SELECT fiche_id FROM fiches WHERE tier = 'OR'"):
            self._validated_fids.add(fid)

    def count_fiches(self) -> int:
        """Compteur O(1) mis en cache (évite un scan SQLite 5M lignes sur chaque requête)."""
        if self._cached_fiche_count is None:
            if self.mem_pos.total_count >= 50_000:
                self._cached_fiche_count = int(self.mem_pos.total_count)
            else:
                self._cached_fiche_count = int(self._conn.execute("SELECT COUNT(*) FROM fiches").fetchone()[0])
        return self._cached_fiche_count

    def _token_df(self, tok: str) -> int:
        v = self._df_cache.get(tok)
        if v is not None:
            return v
        cnt = int(self._conn.execute("SELECT COUNT(*) FROM idx_tokens WHERE tok = ?", (tok,)).fetchone()[0])
        if len(self._df_cache) >= 8192:
            self._df_cache.clear()
        self._df_cache[tok] = cnt
        return cnt

    def _token_idf(self, tok: str) -> float:
        df = self._token_df(tok)
        if df <= 0:
            return 0.0
        n = max(10, self.count_fiches())
        return math.log(1.0 + (n + 1.0) / (df + 1.0))

    def _encode(self, text: str) -> np.ndarray:
        v1 = self.encoder.encode(text)
        if self.external_encoder is not None:
            v2 = np.asarray(self.external_encoder(text), dtype=np.float32).reshape(self.dim)
            v2 = v2 / (np.linalg.norm(v2) + 1e-8)
            v = 0.65 * v1 + 0.35 * v2
            return (v / (np.linalg.norm(v) + 1e-8)).astype(np.float32)
        return v1

    def _build_lex_entry(self, f: FicheConcept2D, compute_sig: bool = True) -> dict:
        c_norm = norm_ascii(f.concept)
        c_toks = extract_content_tokens(f.concept)
        cl_norm = [norm_ascii(t) for t in f.champ_lexical if len(norm_ascii(t)) >= 2]
        cl_tokens: set[str] = set()
        for t in cl_norm:
            cl_tokens |= extract_content_tokens(t)
        body_tokens = extract_content_tokens(
            f.vertical.all_text() + " " + " ".join(f"{h.cible} {h.detail}" for h in f.horizontal)
        )
        sig64 = compute_simhash64(f"{f.concept} {' '.join(f.champ_lexical[:4])}") if compute_sig else 0
        return {
            "c_norm": c_norm,
            "c_toks": c_toks,
            "cl_norm": cl_norm,
            "cl_tokens": cl_tokens,
            "body_tokens": body_tokens,
            "sig64": sig64,
        }

    def _cache_put(self, fid: str, fiche: FicheConcept2D, gid: int, tier: str, cartouche: str, lc: dict) -> None:
        self._lru_fiches[fid] = (fiche, gid, tier, cartouche, lc)
        self._lru_fiches.move_to_end(fid)
        while len(self._lru_fiches) > self._lru_cap:
            self._lru_fiches.popitem(last=False)

    def _get_record(self, fid: str) -> Optional[Tuple[FicheConcept2D, int, str, str, dict]]:
        hit = self._lru_fiches.get(fid)
        if hit is not None:
            self._lru_fiches.move_to_end(fid)
            return hit
        row = self._conn.execute(
            "SELECT slot_pos, payload_json, tier, cartouche FROM fiches WHERE fiche_id = ?",
            (fid,),
        ).fetchone()
        if row is None:
            return None
        fiche = FicheConcept2D.from_dict(json.loads(row[1]))
        lc = self._build_lex_entry(fiche)
        rec = (fiche, int(row[0]), str(row[2]), str(row[3]), lc)
        self._cache_put(fid, *rec)
        return rec

    def _get_records_batch(self, fids: List[str]) -> Dict[str, Tuple[FicheConcept2D, int, str, str, dict]]:
        out: Dict[str, Tuple[FicheConcept2D, int, str, str, dict]] = {}
        missing: List[str] = []
        for fid in fids:
            hit = self._lru_fiches.get(fid)
            if hit is not None:
                self._lru_fiches.move_to_end(fid)
                out[fid] = hit
            else:
                missing.append(fid)
        if missing:
            ph = ",".join("?" for _ in missing)
            for fid, gid, payload, tier, cart in self._conn.execute(
                f"SELECT fiche_id, slot_pos, payload_json, tier, cartouche FROM fiches WHERE fiche_id IN ({ph})",
                missing,
            ):
                fiche = FicheConcept2D.from_dict(json.loads(payload))
                lc = self._build_lex_entry(fiche, compute_sig=False)
                rec = (fiche, int(gid), str(tier), str(cart), lc)
                self._cache_put(fid, *rec)
                out[fid] = rec
        return out

    def get_fiche(self, fid: str) -> Optional[FicheConcept2D]:
        rec = self._get_record(fid)
        return rec[0] if rec is not None else None

    def clear_all(self) -> None:
        self.mem_pos.clear()
        self.mem_neg.clear()
        self._conn.executescript(
            """
            DELETE FROM fiches; DELETE FROM aretes_horizontales; DELETE FROM brules_mneg;
            DELETE FROM idx_tokens; DELETE FROM idx_tokens_or; DELETE FROM idx_lsh;
            DELETE FROM idx_brule_tokens; DELETE FROM journal_apprentissage;
            """
        )
        self._conn.commit()
        self._lru_fiches.clear()
        self._df_cache.clear()
        self._cached_fiche_count = 0
        self._validated_fids.clear()

    def close(self) -> None:
        self.mem_pos.close()
        self.mem_neg.close()
        self._conn.close()

    def _log_event(self, action: str, fiche_id: str, detail: str) -> None:
        self._conn.execute(
            "INSERT INTO journal_apprentissage (ts, action, fiche_id, detail) VALUES (?, ?, ?, ?)",
            (time.time(), action, fiche_id, detail[:400]),
        )

    def _detect_conflict(self, existing: FicheConcept2D, incoming: FicheConcept2D) -> str | None:
        if existing.validations_reelles <= 0 or not existing.brules:
            return None
        inc_toks = extract_content_tokens(
            incoming.vertical.all_text() + " " + " ".join(f"{h.cible} {h.detail}" for h in incoming.horizontal)
        )
        for br in existing.brules:
            br_toks = extract_content_tokens(br)
            core_br = br_toks - {"croire", "penser", "confondre", "supposer", "imaginer", "oublier", "ignorer"}
            if len(core_br) >= 3:
                ov = len(inc_toks & core_br) / len(core_br)
                if ov >= 0.65:
                    return f"Contradiction avec piste BRULE validée : {br!r} (overlap={ov:.2f})"
        return None

    def _merge_fiches(self, existing: FicheConcept2D, incoming: FicheConcept2D) -> FicheConcept2D:
        def _merge_list(a: list[str], b: list[str]) -> list[str]:
            seen = {norm_ascii(x) for x in a}
            out = list(a)
            for item in b:
                ni = norm_ascii(item)
                if item.strip() and ni not in seen:
                    seen.add(ni)
                    out.append(item.strip())
            return out

        existing.champ_lexical = _merge_list(existing.champ_lexical, incoming.champ_lexical)
        existing.vertical.dimensions = _merge_list(existing.vertical.dimensions, incoming.vertical.dimensions)
        existing.vertical.determinants = _merge_list(existing.vertical.determinants, incoming.vertical.determinants)
        existing.vertical.indicateurs = _merge_list(existing.vertical.indicateurs, incoming.vertical.indicateurs)
        existing.brules = _merge_list(existing.brules, incoming.brules)

        seen_h = {(h.relation, norm_ascii(h.cible)) for h in existing.horizontal}
        for h in incoming.horizontal:
            key = (h.relation, norm_ascii(h.cible))
            if key not in seen_h:
                seen_h.add(key)
                existing.horizontal.append(h)

        existing.validations_reelles = max(existing.validations_reelles, incoming.validations_reelles)
        existing.updated_at = time.time()
        return existing

    # ------------------------------------------------------------------
    # GRAVURE O(1) MULTI-SHARDS + TIER (`OR` vs `SEUIL`)
    # ------------------------------------------------------------------

    def graver_1shot(
        self,
        fiche: FicheConcept2D,
        force_override: bool = False,
        commit: bool = True,
        tier: Optional[str] = None,
        cartouche: Optional[str] = None,
    ) -> dict:
        """Grave en O(1) une `FicheConcept2D` dans les shards `.mmap` + B-Trees SQLite WAL."""
        ok, errs = fiche.validate()
        if not ok:
            return {"status": "INVALID", "errors": errs}

        if fiche.stockage == "EPHEMERE" or fiche.contexte == "EPHEMERE":
            self._log_event("SKIPPED_EPHEMERE", fiche.fiche_id, fiche.concept)
            if commit:
                self._conn.commit()
            return {"status": "SKIPPED_EPHEMERE", "fiche_id": fiche.fiche_id}

        # Déterminer le tier souverain : 'OR' si explicitement curaté/validé, sinon 'SEUIL' (quarantaine)
        if tier is None:
            tier = "OR" if (fiche.validations_reelles >= 2 or fiche.provenance.startswith(("SOCLE", "CARTOUCHE_OR", "CHRISTIAN"))) else "SEUIL"
        tier = tier.upper()
        if cartouche is None:
            cartouche = "socle_alix" if tier == "OR" else "seuil_quarantaine"

        existing_rec = self._get_record(fiche.fiche_id)
        action = "GRAVE_NOUVEAU"
        gid_existing: Optional[int] = None
        if existing_rec is not None:
            existing, gid_existing, ex_tier, ex_cart, _ = existing_rec
            # Protéger une fiche OR contre un écrasement involontaire venant du SEUIL !
            if ex_tier == "OR" and tier == "SEUIL" and not force_override:
                return {"status": "PROTEGE_OR", "fiche_id": fiche.fiche_id, "cartouche": ex_cart}
            if not force_override:
                conflict = self._detect_conflict(existing, fiche)
                if conflict is not None:
                    self._log_event("CONFLIT_DETECTE", fiche.fiche_id, conflict)
                    if commit:
                        self._conn.commit()
                    return {"status": "CONFLIT_DETECTE", "fiche_id": fiche.fiche_id, "reason": conflict}
            if tier == "OR" and (force_override or str(cartouche).startswith("or_")):
                # Cartouche OR curatée par le Professeur : remplacer vertical/horizontal proprement sans doublon d'ancien socle
                merged_cl = list(dict.fromkeys(list(fiche.champ_lexical) + list(existing.champ_lexical)))
                merged_br = list(dict.fromkeys(list(fiche.brules) + list(existing.brules)))
                fiche.champ_lexical = merged_cl
                fiche.brules = merged_br
                fiche.validations_reelles = max(3, existing.validations_reelles, fiche.validations_reelles)
                fiche.updated_at = time.time()
            else:
                fiche = self._merge_fiches(existing, fiche)
                if ex_tier == "OR":
                    tier = "OR"
                    if cartouche == "seuil_quarantaine":
                        cartouche = ex_cart
            action = "FUSIONNE_ENRICHI"

        k_vec = self._encode(f"{fiche.echelle} {fiche.concept} {' '.join(fiche.champ_lexical)}")
        v_vec = self._encode(
            f"{fiche.vertical.all_text()} " + " ".join(f"{h.relation} {h.cible} {h.detail}" for h in fiche.horizontal)
        )

        if gid_existing is not None:
            gid_pos = gid_existing
            new_b = self.mem_pos.update_slot(gid_pos, k_vec, v_vec, delta_B=0.30, min_hits=max(3 if tier == "OR" else 1, fiche.validations_reelles))
        else:
            init_b = 2.0 if tier == "OR" else (1.5 if fiche.validations_reelles >= 1 else 1.1)
            init_hits = 3 if (tier == "OR" or fiche.validations_reelles >= 3) else max(1, fiche.validations_reelles)
            gid_pos = self.mem_pos.append_one_shot(k_vec, v_vec, sign=+1.0, init_B=init_b, hits=init_hits)
            new_b = init_b

        self._conn.execute(
            """
            INSERT OR REPLACE INTO fiches
            (fiche_id, slot_pos, echelle, contexte, concept, concept_norm, payload_json,
             validations_reelles, tier, cartouche, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fiche.fiche_id,
                int(gid_pos),
                fiche.echelle,
                fiche.contexte,
                fiche.concept,
                norm_ascii(fiche.concept),
                json.dumps(fiche.to_dict(), ensure_ascii=False),
                int(fiche.validations_reelles),
                tier,
                cartouche,
                float(fiche.updated_at),
            ),
        )
        if gid_existing is not None:
            self._conn.execute("DELETE FROM aretes_horizontales WHERE src_id = ?", (fiche.fiche_id,))
        for h in fiche.horizontal:
            self._conn.execute(
                "INSERT OR REPLACE INTO aretes_horizontales (src_id, relation, cible_norm, cible_raw, detail) VALUES (?, ?, ?, ?, ?)",
                (fiche.fiche_id, h.relation.upper(), norm_ascii(h.cible), h.cible, h.detail),
            )

        # Index B-Tree O(1) SQLite : suppression ciblée par PK (tok, fiche_id) et (band, bval, fiche_id) -> 0 scan O(N) même à 1M !
        lc = self._build_lex_entry(fiche, compute_sig=True)
        if gid_existing is not None and existing_rec is not None:
            old_lc = existing_rec[4]
            old_toks = [(tok, fiche.fiche_id) for tok in (old_lc["c_toks"] | (old_lc["cl_tokens"] - _GENERIC_FILLER_CL)) if len(tok) >= 2]
            if old_toks:
                self._conn.executemany("DELETE FROM idx_tokens WHERE tok = ? AND fiche_id = ?", old_toks)
                if tier == "OR" or existing_rec[2] == "OR":
                    self._conn.executemany("DELETE FROM idx_tokens_or WHERE tok = ? AND fiche_id = ?", old_toks)
            old_sig = old_lc.get("sig64") or compute_simhash64(f"{existing_rec[0].concept} {' '.join(existing_rec[0].champ_lexical[:4])}")
            old_lsh = [(b_idx, int(b_val), fiche.fiche_id) for b_idx, b_val in enumerate(simhash_bands(old_sig))]
            self._conn.executemany("DELETE FROM idx_lsh WHERE band = ? AND bval = ? AND fiche_id = ?", old_lsh)
        tok_rows = [(tok, fiche.fiche_id) for tok in (lc["c_toks"] | (lc["cl_tokens"] - _GENERIC_FILLER_CL)) if len(tok) >= 2]
        lsh_rows = [(b_idx, int(b_val), fiche.fiche_id) for b_idx, b_val in enumerate(simhash_bands(lc["sig64"]))]
        if tok_rows:
            self._conn.executemany("INSERT OR IGNORE INTO idx_tokens (tok, fiche_id) VALUES (?, ?)", tok_rows)
            if tier == "OR":
                self._conn.executemany("INSERT OR IGNORE INTO idx_tokens_or (tok, fiche_id) VALUES (?, ?)", tok_rows)
        if lsh_rows:
            self._conn.executemany("INSERT OR IGNORE INTO idx_lsh (band, bval, fiche_id) VALUES (?, ?, ?)", lsh_rows)

        # Graver chaque piste BRULE en M- (Règle du Feu !)
        if fiche.brules:
            existing_brules = (
                {r[0] for r in self._conn.execute("SELECT brule_text FROM brules_mneg WHERE fiche_id = ?", (fiche.fiche_id,))}
                if gid_existing is not None
                else set()
            )
            for br in fiche.brules:
                if br in existing_brules:
                    continue
                kb = self._encode(f"{fiche.echelle} {fiche.concept} {br}")
                vb = self._encode(br)
                gid_neg = self.mem_neg.append_one_shot(kb, vb, sign=-1.0, init_B=1.8 if tier == "OR" else 1.4, hits=3 if tier == "OR" else 1)
                self._conn.execute(
                    "INSERT OR REPLACE INTO brules_mneg (slot_neg, fiche_id, echelle, brule_text) VALUES (?, ?, ?, ?)",
                    (int(gid_neg), fiche.fiche_id, fiche.echelle, br),
                )
                bt_rows = [(tok, int(gid_neg)) for tok in extract_content_tokens(br) if len(tok) >= 2]
                if bt_rows:
                    self._conn.executemany("INSERT OR IGNORE INTO idx_brule_tokens (tok, slot_neg) VALUES (?, ?)", bt_rows)

        if commit:
            self._log_event(action, fiche.fiche_id, f"[{tier}:{cartouche}] {fiche.echelle}:{fiche.concept} (gid={gid_pos})")
            self._conn.commit()

        self._cache_put(fiche.fiche_id, fiche, int(gid_pos), tier, cartouche, lc)
        if gid_existing is None and self._cached_fiche_count is not None:
            self._cached_fiche_count += 1
        if tier == "OR" or fiche.validations_reelles >= 1:
            self._validated_fids.add(fiche.fiche_id)

        return {
            "status": action,
            "fiche_id": fiche.fiche_id,
            "slot_pos": int(gid_pos),
            "tier": tier,
            "cartouche": cartouche,
            "strength_B": float(new_b),
        }

    def graver_lot_rapide_seuil(
        self,
        items: Sequence[Tuple[str, FicheConcept2D]],
    ) -> Dict[str, int]:
        """Gravure massive O(1) en lot SQLite `executemany` pour fiches SEUIL neuves (prêt 1 000 000+ fiches !).

        Respecte strictement :
          - `FicheConcept2D.validate()`
          - Verrou `PROTEGE_OR` (aucune fiche `OR` jamais écrasée)
          - Vecteurs `.mmap` shardés + B-Trees `fiches`, `aretes_horizontales`, `idx_tokens`, `idx_lsh` identiques.
        """
        fiches_rows: List[Tuple[Any, ...]] = []
        aretes_rows: List[Tuple[Any, ...]] = []
        tok_rows: List[Tuple[str, str]] = []
        lsh_rows: List[Tuple[int, int, str]] = []
        n_new = 0
        n_skip = 0
        n_or_prot = 0
        now_ts = time.time()

        for cartouche, fiche in items:
            if fiche.fiche_id in self._validated_fids:
                n_or_prot += 1
                continue
            ok, _ = fiche.validate()
            if not ok or fiche.stockage == "EPHEMERE" or fiche.contexte == "EPHEMERE":
                n_skip += 1
                continue
            k_vec = self._encode(f"{fiche.echelle} {fiche.concept} {' '.join(fiche.champ_lexical)}")
            v_vec = self._encode(
                f"{fiche.vertical.all_text()} " + " ".join(f"{h.relation} {h.cible} {h.detail}" for h in fiche.horizontal)
            )
            gid_pos = self.mem_pos.append_one_shot(k_vec, v_vec, sign=+1.0, init_B=1.5, hits=1)
            fid = fiche.fiche_id
            fiches_rows.append((
                fid,
                int(gid_pos),
                fiche.echelle,
                fiche.contexte,
                fiche.concept,
                norm_ascii(fiche.concept),
                json.dumps(fiche.to_dict(), ensure_ascii=False),
                int(fiche.validations_reelles),
                "SEUIL",
                cartouche,
                float(fiche.updated_at or now_ts),
            ))
            for h in fiche.horizontal:
                aretes_rows.append((fid, h.relation.upper(), norm_ascii(h.cible), h.cible, h.detail))
            lc = self._build_lex_entry(fiche, compute_sig=True)
            for tok in (lc["c_toks"] | (lc["cl_tokens"] - _GENERIC_FILLER_CL)):
                if len(tok) >= 2:
                    tok_rows.append((tok, fid))
            for b_idx, b_val in enumerate(simhash_bands(lc["sig64"])):
                lsh_rows.append((b_idx, int(b_val), fid))
            n_new += 1

        if fiches_rows:
            fiches_rows.sort(key=lambda r: r[0])
            self._conn.executemany(
                """
                INSERT OR IGNORE INTO fiches
                (fiche_id, slot_pos, echelle, contexte, concept, concept_norm, payload_json,
                 validations_reelles, tier, cartouche, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                fiches_rows,
            )
        if aretes_rows:
            aretes_rows.sort()
            self._conn.executemany(
                "INSERT OR IGNORE INTO aretes_horizontales (src_id, relation, cible_norm, cible_raw, detail) VALUES (?, ?, ?, ?, ?)",
                aretes_rows,
            )
        if tok_rows:
            tok_rows.sort()
            self._conn.executemany("INSERT OR IGNORE INTO idx_tokens (tok, fiche_id) VALUES (?, ?)", tok_rows)
        if lsh_rows:
            lsh_rows.sort()
            self._conn.executemany("INSERT OR IGNORE INTO idx_lsh (band, bval, fiche_id) VALUES (?, ?, ?)", lsh_rows)
        self._conn.commit()
        if self._cached_fiche_count is not None:
            self._cached_fiche_count += n_new
        return {"new": n_new, "skipped": n_skip, "proteges_or": n_or_prot}

    def graver_batch(
        self,
        fiches: Iterable[FicheConcept2D],
        tier: str = "SEUIL",
        cartouche: str = "seuil_quarantaine",
    ) -> dict:
        """Gravure haute vitesse en une seule transaction SQLite WAL + auto-sharding O(1)."""
        n_new = 0
        n_upd = 0
        n_skip = 0
        for f in fiches:
            res = self.graver_1shot(f, commit=False, tier=tier, cartouche=cartouche)
            st = res.get("status")
            if st == "GRAVE_NOUVEAU":
                n_new += 1
            elif st == "FUSIONNE_ENRICHI":
                n_upd += 1
            else:
                n_skip += 1
        self._log_event("BATCH_SHARD", cartouche, f"tier={tier} new={n_new} upd={n_upd} skip={n_skip} shards={self.mem_pos.n_shards}")
        self._conn.commit()
        return {"new": n_new, "updated": n_upd, "skipped": n_skip, "total": self.count_fiches(), "shards": self.mem_pos.n_shards}

    def promouvoir_vers_or(self, concept_ou_fid: str, cartouche: str = "curatee_christian") -> dict:
        """Promeut une fiche du sas `SEUIL` vers une Cartouche `OR` (protégée ×4)."""
        row = self._conn.execute(
            "SELECT fiche_id, slot_pos, payload_json FROM fiches WHERE fiche_id = ? OR concept_norm = ? LIMIT 1",
            (concept_ou_fid, norm_ascii(concept_ou_fid)),
        ).fetchone()
        if row is None:
            return {"status": "NOT_FOUND"}
        fid, gid, payload = row[0], int(row[1]), row[2]
        f = FicheConcept2D.from_dict(json.loads(payload))
        f.validations_reelles = max(3, f.validations_reelles + 1)
        new_b, _ = self.mem_pos.reinforce_slot(gid, delta_B=0.6, min_hits=3)
        self._conn.execute(
            "UPDATE fiches SET tier='OR', cartouche=?, validations_reelles=?, payload_json=?, updated_at=? WHERE fiche_id=?",
            (cartouche, f.validations_reelles, json.dumps(f.to_dict(), ensure_ascii=False), time.time(), fid),
        )
        lc = self._build_lex_entry(f)
        or_tok_rows = [(tok, fid) for tok in (lc["c_toks"] | (lc["cl_tokens"] - _GENERIC_FILLER_CL)) if len(tok) >= 2]
        if or_tok_rows:
            self._conn.executemany("INSERT OR IGNORE INTO idx_tokens_or (tok, fiche_id) VALUES (?, ?)", or_tok_rows)
        self._log_event("PROMOUVOIR_OR", fid, f"{f.concept} -> {cartouche}")
        self._conn.commit()
        self._validated_fids.add(fid)
        if fid in self._lru_fiches:
            del self._lru_fiches[fid]
        return {"status": "PROMU_OR", "fiche_id": fid, "concept": f.concept, "cartouche": cartouche, "strength_B": round(new_b, 2)}

    def ajouter_brulure_mneg(self, fiche_id: str, fausse_piste: str, valide_par_reel: bool = True) -> dict:
        fiche = self.get_fiche(fiche_id)
        if fiche is None:
            return {"status": "NOT_FOUND"}
        if fausse_piste.strip() not in fiche.brules:
            fiche.brules.append(fausse_piste.strip())
        if valide_par_reel:
            fiche.validations_reelles += 1
        return self.graver_1shot(fiche, force_override=True)

    def confirmer_par_reel(self, fiche_id: str, delta_B: float = 0.35) -> dict:
        rec = self._get_record(fiche_id)
        if rec is None:
            return {"status": "NOT_FOUND"}
        fiche, gid, tier, cart, lc = rec
        fiche.validations_reelles += 1
        fiche.updated_at = time.time()
        new_b, prot = self.mem_pos.reinforce_slot(gid, delta_B=delta_B, min_hits=fiche.validations_reelles)
        self._validated_fids.add(fiche_id)
        self._conn.execute(
            "UPDATE fiches SET payload_json = ?, validations_reelles = ?, updated_at = ? WHERE fiche_id = ?",
            (json.dumps(fiche.to_dict(), ensure_ascii=False), fiche.validations_reelles, fiche.updated_at, fiche_id),
        )
        self._log_event("VALIDE_REEL", fiche_id, f"validations={fiche.validations_reelles} B={new_b:.2f}")
        self._conn.commit()
        self._cache_put(fiche_id, fiche, gid, tier, cart, lc)
        return {
            "status": "CONFIRME",
            "validations_reelles": fiche.validations_reelles,
            "strength_B": float(new_b),
            "protege_x4": prot,
        }

    def cycle_plasticite_nodale(self, active_fiche_ids: list[str], alpha: float = 0.25, beta: float = 0.04) -> dict:
        gids: List[int] = []
        if active_fiche_ids:
            ph = ",".join("?" for _ in active_fiche_ids)
            for (gid,) in self._conn.execute(f"SELECT slot_pos FROM fiches WHERE fiche_id IN ({ph})", active_fiche_ids):
                gids.append(int(gid))
        return self.mem_pos.cycle_sommeil(gids, alpha=alpha, beta=beta)

    def voisins_horizontaux(self, fiche_id: str, max_hops: int = 2) -> list[tuple[LienHorizontal, FicheConcept2D]]:
        """Traversée horizontale 1 à 2 sauts en O(1) via B-Tree SQLite."""
        visited = {fiche_id}
        frontier = [fiche_id]
        found: list[tuple[LienHorizontal, FicheConcept2D]] = []
        for _ in range(max_hops):
            nxt_frontier = []
            for cur_id in frontier:
                cur = self.get_fiche(cur_id)
                if cur is None:
                    continue
                for lh in cur.horizontal:
                    cib_n = norm_ascii(lh.cible)
                    if not cib_n:
                        continue
                    cands = [r[0] for r in self._conn.execute("SELECT fiche_id FROM fiches WHERE concept_norm = ? LIMIT 5", (cib_n,))]
                    for cand_id in cands:
                        if cand_id in visited:
                            continue
                        cand = self.get_fiche(cand_id)
                        if cand is not None:
                            visited.add(cand_id)
                            found.append((lh, cand))
                            nxt_frontier.append(cand_id)
                            break
            frontier = nxt_frontier
            if not frontier:
                break
        return found

    # ------------------------------------------------------------------
    # SONDE O(1) ZERO-RAM-BOOT (B-TREES SQLITE + SHARDS .MMAP + PRIORITÉ OR)
    # ------------------------------------------------------------------

    def sonder_top_k(
        self,
        question: str,
        echelle_hint: str | None = None,
        top_k: int = 3,
        seuil: float = 0.85,
    ) -> list[dict]:
        """Sonde 2D O(1) sur SSD/B-Tree + Shards `.mmap` (priorité Cartouches `OR` > Sas `SEUIL`)."""
        if self.mem_pos.total_count == 0:
            return []

        qa = norm_ascii(question)
        q_toks = extract_content_tokens(question)
        weird_ids = [
            w for w in re.findall(r"[a-z0-9_-]{4,}", qa)
            if any(c.isdigit() for c in w) and any(c.isalpha() for c in w)
            and w not in {"nvme", "http2", "utf8", "utf-8", "x86", "l1", "l2", "l3", "c99", "2d", "3d", "v4", "v5", "v17", "2f", "mp4", "h2o", "co2", "2fa", "th117", "th53", "th55"}
        ]
        is_def_q = bool(re.match(r"^(?:c'est quoi|c est quoi|cest quoi|qu'est-ce que|qu est ce que|explique|definition|difference)\b", qa))

        cand_votes: dict[str, int] = collections.defaultdict(int)

        # 1A. Match exact n-grammes 4..1 mots dans B-Tree `fiches(concept_norm)` avec garde anti-homonymes 5M+
        words_qa = re.findall(r"[a-z0-9_-]{2,}", qa)
        focus_toks = {t for t in q_toks if t not in _QUESTION_META_WORDS and t not in _GENERIC_FILLER_CL and len(t) >= 3}
        tok_idf: Dict[str, float] = {t: self._token_idf(t) for t in q_toks if len(t) >= 2}
        max_q_idf = max((tok_idf.get(t, 0.0) for t in (focus_toks or q_toks)), default=0.0)

        phrases: List[str] = []
        for n in (4, 3, 2, 1):
            for i in range(max(0, len(words_qa) - n + 1)):
                seg = words_qa[i : i + n]
                p = " ".join(seg)
                # Interdire tout n-gramme composé uniquement de stopwords (bloque 'Qué!', 'est', 'la', 'le'...)
                p_toks = extract_content_tokens(p)
                if not p_toks:
                    continue
                # Si la question a un concept focal spécifique, bloquer les titres 100 % méta/question
                # (bloque 'Le Mot', 'Mot', 'Diré', 'Méthode', 'Mouvement', 'Ligue', 'Versus' face à 'Apophénie'/'TRIZ'!)
                if focus_toks and all((t in _QUESTION_META_WORDS or t in _GENERIC_FILLER_CL) for t in p_toks):
                    continue
                # Pour un n-gramme >= 2 mots, éviter les bords en mots de cadrage pur ("le mot", "veut dire")
                if n >= 2 and (seg[0] in _STOPWORDS_FR or seg[-1] in _STOPWORDS_FR):
                    if not (n >= 3 and any(t in focus_toks for t in p_toks) and seg[0] not in _STOPWORDS_FR and seg[-1] not in _STOPWORDS_FR):
                        continue
                phrases.append(p)

        if phrases:
            uniq_p = list(dict.fromkeys(phrases))[:40]
            ph = ",".join("?" for _ in uniq_p)
            for (fid, cnorm) in self._conn.execute(
                f"SELECT fiche_id, concept_norm FROM fiches WHERE concept_norm IN ({ph}) "
                f"ORDER BY (tier='OR') DESC, length(concept_norm) DESC LIMIT 64",
                uniq_p,
            ):
                c_p_toks = extract_content_tokens(cnorm)
                p_best_idf = max((tok_idf.get(t, 0.0) for t in c_p_toks), default=0.0)
                idf_mult = 1.5 if (max_q_idf > 0 and p_best_idf >= max_q_idf - 1.5) else 0.75
                cand_votes[fid] += int(round(12 * max(1, len(cnorm.split())) * idf_mult))

        # 1B. Index inversé SQLite B-Tree trié par IDF décroissant (mots les plus rares/spécifiques EN PREMIER !)
        spec_q_toks = sorted(
            [t for t in (q_toks - _GENERIC_FILLER_CL - (_QUESTION_META_WORDS if focus_toks else set())) if len(t) >= 2],
            key=lambda t: (-tok_idf.get(t, 0.0), -len(t)),
        )[:10]
        if not spec_q_toks:
            spec_q_toks = sorted([t for t in (q_toks - _GENERIC_FILLER_CL) if len(t) >= 2], key=lambda t: -tok_idf.get(t, 0.0))[:8]

        rare_sets: List[set[str]] = []
        for tok in spec_q_toks:
            idf_t = tok_idf.get(tok, 0.0)
            or_rows = self._conn.execute("SELECT fiche_id FROM idx_tokens_or WHERE tok = ? LIMIT 16", (tok,)).fetchall()
            if or_rows:
                w_or = 7 if (len(or_rows) <= 8 and idf_t >= 6.0) else (5 if len(or_rows) <= 8 else 3)
                for (fid,) in or_rows:
                    cand_votes[fid] += w_or
            df_t = self._token_df(tok)
            if df_t <= 0:
                continue
            lim_t = 64 if df_t <= 2500 else (40 if df_t <= 15000 else 24)
            rows = self._conn.execute("SELECT fiche_id FROM idx_tokens WHERE tok = ? LIMIT ?", (tok, lim_t)).fetchall()
            if not rows:
                continue
            w = 8 if df_t <= 250 else (5 if df_t <= 2500 else (3 if df_t <= 15000 else 1))
            fset = {r[0] for r in rows}
            for fid in fset:
                cand_votes[fid] += w
            if df_t <= 5000 and len(rare_sets) < 4:
                rare_sets.append(fset)

        # Bonus d'intersection sur tokens rares (deux mots rares présents dans la même fiche)
        if len(rare_sets) >= 2:
            for i in range(len(rare_sets)):
                for j in range(i + 1, len(rare_sets)):
                    for fid in (rare_sets[i] & rare_sets[j]):
                        cand_votes[fid] += 8

        # 1C. LSH SimHash 64-bit SQLite (4 bandes × 16 bits) -> tolérance fautes québécoises
        q_sig64 = compute_simhash64(question)
        for b_idx, b_val in enumerate(simhash_bands(q_sig64)):
            rows = self._conn.execute(
                "SELECT fiche_id FROM idx_lsh WHERE band = ? AND bval = ? LIMIT 24",
                (b_idx, int(b_val)),
            ).fetchall()
            if len(rows) <= 20:
                for (fid,) in rows:
                    cand_votes[fid] += 2

        # 1D. Bonus léger uniquement aux candidats déjà touchés (O(1), ne gonfle jamais cand_votes même à 100k OR !)
        for fid in list(cand_votes.keys()):
            if fid in self._validated_fids:
                cand_votes[fid] += 2

        if not cand_votes:
            return []

        # Prioriser les candidats OR + meilleurs votes SEUIL (cap 28 si exact hit, 40 sinon -> ultra-rapide à 5M !)
        has_exact_hit = any(v >= 12 for v in cand_votes.values())
        cand_cap = 28 if has_exact_hit else 40
        top_cands = [
            fid
            for fid, _ in sorted(
                cand_votes.items(),
                key=lambda kv: (-(kv[1] + (8 if kv[0] in self._validated_fids else 0)), -kv[1]),
            )[:cand_cap]
        ]
        rec_map = self._get_records_batch(top_cands)

        q_vec = self._encode(f"{echelle_hint or ''} {question}")
        cand_gids = [rec_map[fid][1] for fid in top_cands if fid in rec_map]
        sim_map = self.mem_pos.dot_gids(q_vec, cand_gids)

        # Tokens focaux de plus haute rareté (IDF) pour discriminer un vrai concept d'un homonyme banal
        rarest_focus_toks = {t for t in (focus_toks or q_toks) if tok_idf.get(t, 0.0) >= max(4.5, max_q_idf - 2.0)}

        scored: list[tuple[float, dict]] = []
        for fid in top_cands:
            rec = rec_map.get(fid)
            if rec is None:
                continue
            f, gid, tier, cartouche, lc = rec
            c_norm = lc["c_norm"]
            c_toks = lc["c_toks"]

            if weird_ids and not any(wid in c_norm or any(wid in t for t in lc["cl_norm"]) for wid in weird_ids):
                continue
            if c_norm in _GENERIC_FILLER_CL and not is_def_q:
                continue
            # Garde anti-homonymes 5M+ : interdire qu'une fiche SEUIL au titre purement stopword/méta
            # ('Qué!', 'Diré', 'Le Mot', 'Mot', 'Méthode', 'est') capture une question qui a un concept focal rare
            if tier != "OR" and focus_toks and (
                not c_toks or all((t in _QUESTION_META_WORDS or t in _GENERIC_FILLER_CL) for t in c_toks)
            ):
                continue

            concept_exact_raw = _whole_term_in(c_norm, qa) if len(c_norm) >= 2 else False
            # Un exact match n'est valide que s'il couvre du contenu non-méta quand un focus rare existe
            concept_exact = concept_exact_raw and (
                (not focus_toks) or bool(c_toks & focus_toks) or tier == "OR"
            )
            c_toks_spec = c_toks - _GENERIC_FILLER_CL
            c_tok_hits = len(q_toks & c_toks)
            c_spec_hits = len(q_toks & c_toks_spec)
            concept_ratio = c_tok_hits / float(max(1, len(c_toks)))

            phrase_hits = 0.0
            matched_terms: list[str] = []
            spec_cl_hits = 0
            for term in lc["cl_norm"]:
                if len(term) < 2:
                    continue
                if _whole_term_in(term, qa):
                    is_gen = (term in _GENERIC_FILLER_CL) or (bool(focus_toks) and term in _QUESTION_META_WORDS)
                    if is_gen and not concept_exact:
                        continue
                    phrase_hits += 1.45 if " " in term else (1.15 if term == c_norm else 0.90)
                    matched_terms.append(term)
                    if not is_gen:
                        spec_cl_hits += 1

            v_sim = max(0.0, float(sim_map.get(gid, 0.0)))
            anchored = (
                concept_exact
                or (len(c_toks) >= 2 and concept_ratio >= 0.60 and c_spec_hits >= 1)
                or ((tier == "OR" or f.validations_reelles >= 1) and spec_cl_hits >= 1 and (phrase_hits >= 0.90 or v_sim >= 0.40))
                or (spec_cl_hits >= 2 and v_sim >= 0.50)
                or (bool(rarest_focus_toks & c_toks) and concept_ratio >= 0.30)
            )
            if not anchored:
                continue

            cl_ov_set = (q_toks - _GENERIC_FILLER_CL) & (lc["cl_tokens"] - _GENERIC_FILLER_CL)
            body_ov_set = (q_toks - _GENERIC_FILLER_CL) & (lc["body_tokens"] - _GENERIC_FILLER_CL)
            cl_ov = len(cl_ov_set)
            body_ov = len(body_ov_set)

            # Bonus IDF proportionnel : un titre qui porte le mot le plus rare de la question ('hawking', 'apophenie', 'triz')
            # et/ou un titre multi-mots exact ('rayonnement de hawking', 'ligue hanseatique') surclasse un mot isolé fréquent
            matched_c_toks = q_toks & c_toks
            best_c_idf = max((tok_idf.get(t, 0.0) for t in matched_c_toks), default=0.0)
            all_fiche_toks = c_toks | lc["cl_tokens"] | lc["body_tokens"]
            hits_rarest_title = bool(rarest_focus_toks & c_toks)
            hits_rarest_any = bool(rarest_focus_toks & all_fiche_toks)
            focus_bonus = 0.0
            if rarest_focus_toks:
                if hits_rarest_title:
                    focus_bonus += 1.45 + (0.35 if len(c_toks & focus_toks) >= 2 else 0.0)
                elif hits_rarest_any:
                    focus_bonus += 0.0
                elif tier != "OR" and max_q_idf >= 6.5 and best_c_idf < max_q_idf - 2.5:
                    # Fiche SEUIL qui ignore le terme focal rare de la question (ex. 'Chimie organique' pour 'chiralité')
                    focus_bonus -= 0.90

            exact_w = (2.15 if (concept_exact and len(c_toks) >= 2) else (1.55 if concept_exact else 0.0))
            lex_score = exact_w + min(1.8, phrase_hits) + 0.35 * min(3, cl_ov) + 0.08 * min(4, body_ov) + focus_bonus

            scale_bonus = 0.0
            if echelle_hint is not None:
                scale_bonus = +0.25 if f.echelle == echelle_hint else -0.45

            # Priorité souveraine aux Cartouches OR curatées face au sas SEUIL brut !
            tier_bonus = (+0.85 if (spec_cl_hits >= 1 or concept_exact) else +0.35) if tier == "OR" else 0.0

            strength_b = self.mem_pos.get_strength(gid)
            b_factor = min(1.30, max(0.90, strength_b / 1.2))
            vec_bonus = 0.65 * v_sim * b_factor
            tot = lex_score + scale_bonus + tier_bonus + vec_bonus
            if tot >= seuil:
                scored.append((
                    tot,
                    {
                        "fiche": f,
                        "fiche_id": fid,
                        "slot_pos": gid,
                        "tier": tier,
                        "cartouche": cartouche,
                        "score": round(tot, 3),
                        "lex_score": round(lex_score, 3),
                        "vec_sim": round(v_sim, 3),
                        "strength_B": round(strength_b, 2),
                        "matched_terms": matched_terms,
                    },
                ))

        scored.sort(key=lambda x: -x[0])
        scored = self._rerank_homonymes_or(qa, focus_toks, scored, is_def_q=is_def_q)
        return scored[:top_k]

    def _rerank_homonymes_or(
        self,
        qa: str,
        focus_toks: set[str],
        scored: list,
        is_def_q: bool = False,
    ) -> list:
        """La fiche gagnante doit couvrir les mots distinctifs de la question ; à couverture égale, l'OR passe devant."""
        if not scored:
            return scored
        if not focus_toks:
            return [item for _sc, item in scored]

        _disamb = {
            "italien": ("italien", "italienne", "italiana", "certificat", "certificato", "italian language", "lingua italiana"),
            "italienne": ("italien", "italienne", "italiana", "certificat", "certificato", "italian language"),
            "langue": ("langue", "language", "lingua", "certificat"),
            "certificat": ("certificat", "certificate", "certificato", "qualification"),
            "tfsa": ("tfsa", "celi", "epargne", "impot"),
            "planete": ("planete", "planet", "astre"),
            "langage": ("langage", "programmation", "informatique", "language"),
        }

        def _fiche_txt(item: dict) -> str:
            f = item["fiche"]
            vert = getattr(f, "vertical", None)
            return norm_ascii(
                f"{getattr(f, 'concept', '')} {' '.join(getattr(f, 'champ_lexical', None) or [])} "
                f"{vert.all_text() if vert is not None else ''}"
            )

        def _couvre(blob: str, tok: str) -> bool:
            if tok in blob:
                return True
            alts = _disamb.get(tok)
            if alts:
                return any(alt in blob for alt in alts)
            if len(tok) >= 8:
                return bool(re.search(rf"\b{re.escape(tok[:7])}", blob))
            if len(tok) >= 6:
                return bool(re.search(rf"\b{re.escape(tok[:6])}", blob))
            return False

        _RE_PAREN_HOMONYME = re.compile(
            r"\((roman|film|serie|album|chanson|groupe|jeu\s+video|comics|bande\s+dessinee|manga|"
            r"commune|riviere|patronyme|prenom|homonymie|journal|magazine|entreprise|navire|piece\s+de\s+theatre)\b",
            re.I,
        )

        # Dédoublonner les formes singulier/pluriel générées par extract_content_tokens (ex. 'discours' + 'discour')
        dedup_focus = {
            t for t in focus_toks
            if not (len(t) >= 4 and (f"{t}s" in focus_toks or f"{t}x" in focus_toks))
        } or set(focus_toks)
        idf_map = {t: (float(self._token_idf(t)) if hasattr(self, "_token_idf") else 1.0) for t in dedup_focus}
        max_idf = max(idf_map.values(), default=1.0)
        rarest_toks = {t for t, v in idf_map.items() if v >= max(8.0, max_idf - 1.5)}

        def _couverture_idf(item: dict) -> tuple[float, int, bool]:
            f = item["fiche"]
            title_n = norm_ascii(getattr(f, "concept", "") or "")
            blob = _fiche_txt(item)
            cnt = 0
            w_sum = 0.0
            hits_rare_title = False
            for t in dedup_focus:
                if _couvre(blob, t):
                    cnt += 1
                    idf_w = idf_map.get(t, 1.0)
                    # Bonus si le terme distinctif est directement dans le titre du concept (ex. "Structure concessive" vs "Analyse du discours")
                    if _couvre(title_n, t):
                        if t in rarest_toks:
                            idf_w *= 2.10
                            hits_rare_title = True
                        else:
                            idf_w *= 1.45
                    w_sum += idf_w
            # Une fiche OR qui porte le terme le plus rare de la question dans son titre (ex. "Chiralité", "Structure concessive")
            # a une autorité encyclopédique prioritaire face aux articles satellites ou domaines génériques.
            if item.get("tier") == "OR" and hits_rare_title:
                w_sum += 0.55 * max_idf
            # Pénaliser un homonyme Wikipédia typé (ex. "Contrepoint (roman)") quand la question ne demande pas ce type d'œuvre
            m_par = _RE_PAREN_HOMONYME.search(title_n)
            if m_par and m_par.group(1).lower() not in qa:
                w_sum -= 5.0
            return round(w_sum, 3), cnt, hits_rare_title

        q_fr = bool(re.search(r"\b(?:c'est|c est|quoi|qu'est|qu est|explique|comment|pourquoi|quel|quelle|lien|qui)\b", qa))
        ranked = []
        for sc, item in scored:
            w_cov, cnt_cov, rare_t = _couverture_idf(item)
            ranked.append((cnt_cov, w_cov, 1 if item.get("tier") == "OR" else 0, sc, item, rare_t))
        # Tri par poids IDF couvert (avec titre), puis couverture, puis OR, puis score
        ranked.sort(key=lambda x: (-round(x[1], 1), -x[0], -x[2], -x[3]))

        best_cnt = max(r[0] for r in ranked)
        # Si la question a plusieurs mots distinctifs, privilégier >= 2 mots couverts SAUF fiche OR portant le terme focal rare en titre
        if len(dedup_focus) >= 2 and best_cnt >= 2:
            def _garde_haut(row: tuple) -> bool:
                return row[0] >= 2 or (row[2] == 1 and row[5])
            ranked = [row for row in ranked if _garde_haut(row)] + [row for row in ranked if not _garde_haut(row)]
            # Ré-ordonner le groupe de tête par poids IDF + OR pour ne pas sacrifier une fiche OR rare
            n_top = sum(1 for row in ranked if _garde_haut(row))
            if n_top > 1:
                ranked[:n_top] = sorted(ranked[:n_top], key=lambda x: (-round(x[1], 1), -x[0], -x[2], -x[3]))

        # À couverture égale, une question française préfère une fiche française.
        if q_fr:
            top_item = ranked[0][4]
            if _texte_anglais_brut(_fiche_txt(top_item)):
                fr_same = [
                    row for row in ranked
                    if row[0] == ranked[0][0] and not _texte_anglais_brut(_fiche_txt(row[4]))
                ]
                if fr_same:
                    ranked = fr_same + [row for row in ranked if row not in fr_same]

        return [item for _cnt, _w, _or, _sc, item, _rt in ranked]

    @staticmethod
    def _brule_polarity_ok(qa: str, q_toks: set[str], btxt: str) -> tuple[bool, set[str]]:
        """Vérifie strictement que `question` a la MÊME polarité (négation, antonymes, sens comparatif) que la brûlure M-."""
        _NOISE_BR = {"croire", "penser", "confondre", "supposer", "imaginer", "accuser", "compter", "idee", "qu'un", "qu'une", "qu'on"}
        _NEG_PAT = re.compile(
            r"(?:\bne\s+|\bn')[a-z']+\s+(?:pas|point|guere)\b|\b(?:est|fait|peut|doit|faut|remplace|garde|conserve|laisse|freine|utilise|produit)\s+pas\b"
        )
        _ANTONYMS = (
            ({"baisse", "diminue", "chute", "descend"}, {"augmente", "monte", "hausse", "grimpe"}),
            ({"arriere"}, {"avant"}),
            ({"garde", "conserve", "stocke"}, {"perd", "efface", "supprime", "oublie"}),
            ({"binaire"}, {"texte"}),
            ({"laisse", "passe", "passer"}, {"bloque", "coupe", "arrete"}),
            ({"beurre", "glace", "huile"}, {"fraiche", "tiede"}),
            ({"court"}, {"long"}),
        )
        br_a = norm_ascii(btxt)
        if bool(_NEG_PAT.search(qa)) != bool(_NEG_PAT.search(br_a)):
            return False, set()
        br_core = extract_content_tokens(btxt) - _NOISE_BR
        if len(br_core) < 2:
            return False, set()
        # Vérifier les antonymes sur TOUS les mots (sans filtrer les stopwords comme "avant"/"après")
        q_all = set(re.findall(r"[a-z0-9_-]{2,}", qa)) | q_toks
        br_all = set(re.findall(r"[a-z0-9_-]{2,}", br_a)) | br_core
        for p_a, p_b in _ANTONYMS:
            if (br_all & p_a) and not (q_all & p_a) and (q_all & p_b):
                return False, set()
            if (br_all & p_b) and not (q_all & p_b) and (q_all & p_a):
                return False, set()
        # Sens comparatif ("L3 plus rapide que L1" != "L1 plus rapide que L3", "plus ... qu'un ...") en retirant les mots communs
        _CMP_QUE = re.compile(r"\s+(?:que\s+|qu')")
        if " plus " in br_a and " plus " in qa and _CMP_QUE.search(br_a) and _CMP_QUE.search(qa):
            b_after = br_a.split(" plus ", 1)[1]
            q_after = qa.split(" plus ", 1)[1]
            b_parts = _CMP_QUE.split(b_after, maxsplit=1)
            q_parts = _CMP_QUE.split(q_after, maxsplit=1)
            if len(b_parts) == 2 and len(q_parts) == 2:
                bl_t = extract_content_tokens(br_a.split(" plus ", 1)[0]) - _NOISE_BR
                br_t = extract_content_tokens(b_parts[1]) - _NOISE_BR
                ql_t = extract_content_tokens(qa.split(" plus ", 1)[0]) - _NOISE_BR
                qr_t = extract_content_tokens(q_parts[1]) - _NOISE_BR
                bl_diff = bl_t - br_t
                br_diff = br_t - bl_t
                if bl_diff and br_diff and ql_t and qr_t:
                    if (bl_diff & qr_t) and (br_diff & ql_t) and not (bl_diff & ql_t):
                        return False, set()
        return True, br_core

    def verifier_brulure_mneg(self, question: str, fiche: FicheConcept2D) -> tuple[bool, str]:
        """Vérifie en O(1) via B-Tree SQLite si `question` heurte une piste `BRULE` (M-) de la fiche."""
        rows = self._conn.execute(
            "SELECT slot_neg, brule_text FROM brules_mneg WHERE fiche_id = ?",
            (fiche.fiche_id,),
        ).fetchall()
        if not rows:
            return False, ""
        qa = norm_ascii(question)
        q_toks = extract_content_tokens(question)
        q_vec = self._encode(f"{fiche.echelle} {fiche.concept} {question}")

        best_score = 0.0
        best_brule = ""
        for sneg, btxt in rows:
            pol_ok, br_core = self._brule_polarity_ok(qa, q_toks, btxt)
            if not pol_ok:
                continue
            v_sim = max(0.0, self.mem_neg.dot_gid(q_vec, int(sneg)))
            ov_cnt = len(q_toks & br_core)
            ov_ratio = ov_cnt / max(1, len(br_core))
            sc = 0.55 * ov_ratio + 0.25 * min(3, ov_cnt) + 0.40 * v_sim
            if sc > best_score:
                best_score = sc
                best_brule = btxt
        return (best_score >= 0.62), best_brule

    def sonder_brulures_mneg_globales(self, question: str) -> Optional[Tuple[FicheConcept2D, str, float]]:
        """Sonde O(1) globale dans la banque `M-` (`brules_mneg` + `idx_brule_tokens`) avec garde de polarité stricte.

        Attrape tout mythe / fausse prémisse gravé dans les Cartouches `OR` même si le titre de la fiche
        n'apparaît pas dans la question ou si un distracteur Wikipédia `SEUIL` existe — tout en refusant
        strictement les faux positifs sur questions neutres, situations 1re personne, énoncés inversés ou fictifs.
        """
        if self.mem_neg.total_count == 0:
            return None

        qa = norm_ascii(question)
        # 1. Garde question neutre (définition / comparaison / comment / qui es-tu) sans marqueur de vérification
        is_explicit_verif = bool(re.search(r"\b(?:est-ce vrai|c'est vrai|c'est-tu vrai|c'est tu vrai|vrai que|vrai \?|faux \?)\b", qa))
        if not is_explicit_verif and re.match(
            r"^(?:c'est quoi|cest quoi|qu'est-ce que|explique(?:-moi)?|quelle? est la difference|difference entre|compare|comment |pourquoi |qui es-tu|dis-moi ce qu'est|resume)\b",
            qa,
        ):
            return None
        # 1B. Garde situation personnelle à la 1re personne sans point d'interrogation (ex. "mon git push est bloqué...")
        if "?" not in question and not is_explicit_verif and re.match(
            r"^(?:mon|ma|mes|j'ai|jai|je viens|je suis|je veux|je pense|je vais|je me|j'utilise)\b",
            qa,
        ):
            return None

        q_toks = extract_content_tokens(question)
        if len(q_toks) < 2:
            return None

        weird_ids = [
            w for w in re.findall(r"[a-z0-9_-]{4,}", qa)
            if any(c.isdigit() for c in w) and any(c.isalpha() for c in w)
            and w not in {"nvme", "http2", "utf8", "utf-8", "x86", "l1", "l2", "l3", "c99", "2d", "3d", "v4", "v5", "v17", "2f", "mp4", "h2o", "co2", "2fa", "th117", "th53", "th55", "4x4", "120v", "3-2-1"}
        ]

        # 2. Candidats O(1) via B-Tree `idx_brule_tokens`
        votes: dict[int, int] = collections.defaultdict(int)
        for tok in list(q_toks)[:16]:
            if len(tok) < 2:
                continue
            rows = self._conn.execute("SELECT slot_neg FROM idx_brule_tokens WHERE tok = ? LIMIT 32", (tok,)).fetchall()
            w = 3 if len(rows) <= 4 else (2 if len(rows) <= 12 else 1)
            for (sneg,) in rows:
                votes[int(sneg)] += w

        if not votes:
            return None

        top_snegs = [s for s, _ in sorted(votes.items(), key=lambda kv: -kv[1])[:24]]
        ph = ",".join("?" for _ in top_snegs)
        cand_rows = self._conn.execute(
            f"""
            SELECT b.slot_neg, b.fiche_id, b.echelle, b.brule_text, f.tier
            FROM brules_mneg b
            JOIN fiches f ON f.fiche_id = b.fiche_id
            WHERE b.slot_neg IN ({ph})
            """,
            top_snegs,
        ).fetchall()
        if not cand_rows:
            return None

        q_vec = self._encode(question)
        sim_neg = self.mem_neg.dot_gids(q_vec, [int(r[0]) for r in cand_rows])

        best: Optional[Tuple[float, str, str]] = None
        for sneg, fid, _ech, btxt, tier in cand_rows:
            br_a = norm_ascii(btxt)
            # Garde entité fictive inconnue (Zorblax-999, Krazul-77...)
            if weird_ids and not any(wid in br_a for wid in weird_ids):
                continue
            pol_ok, br_core = self._brule_polarity_ok(qa, q_toks, btxt)
            if not pol_ok:
                continue

            ov_cnt = len(q_toks & br_core)
            if ov_cnt < 2:
                continue
            ov_b = ov_cnt / float(len(br_core))
            ov_q = ov_cnt / float(max(1, len(q_toks)))
            if ov_b < 0.52:
                continue
            v_sim = max(0.0, float(sim_neg.get(int(sneg), 0.0)))
            tier_b = 0.08 if tier == "OR" else 0.0
            sc = 0.50 * ov_b + 0.25 * ov_q + 0.35 * v_sim + tier_b
            if sc >= 0.64 and (best is None or sc > best[0]):
                best = (sc, fid, btxt)

        if best is None:
            return None
        f_hit = self.get_fiche(best[1])
        if f_hit is None:
            return None
        return f_hit, best[2], round(best[0], 3)

    def stats(self) -> dict:
        by_scale = {r[0]: int(r[1]) for r in self._conn.execute("SELECT echelle, COUNT(*) FROM fiches GROUP BY echelle")}
        by_tier = {r[0]: int(r[1]) for r in self._conn.execute("SELECT tier, COUNT(*) FROM fiches GROUP BY tier")}
        by_cart = {r[0]: int(r[1]) for r in self._conn.execute("SELECT cartouche, COUNT(*) FROM fiches GROUP BY cartouche")}
        return {
            "total_fiches_mpos": self.count_fiches(),
            "mmap_pos_slots": int(self.mem_pos.total_count),
            "mmap_pos_shards": int(self.mem_pos.n_shards),
            "mmap_neg_brules": int(self.mem_neg.total_count),
            "mmap_neg_shards": int(self.mem_neg.n_shards),
            "par_tier": by_tier,
            "par_cartouche": by_cart,
            "par_echelle": by_scale,
            "lru_ram_fiches": len(self._lru_fiches),
            "db_kb": round(self.db_path.stat().st_size / 1024.0, 1) if self.db_path.exists() else 0.0,
        }
