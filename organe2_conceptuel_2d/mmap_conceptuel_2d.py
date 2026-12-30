"""Substrat Vivant `.mmap` 2D Shardé O(1) + Graphe Conceptuel Persistant d'Alix.

Architecture V2 Sans Plafond (inspirée de `KSILSHD4`, 0 token · 0 backprop · 0 GPU) :
  1. Couche vectorielle binaire `.mmap` MULTI-SHARDS 64-bit (`ShardedHopfieldMmap`) :
       - Expansion automatique par tranches (`mpos_S0000.mmap`, `mpos_S0001.mmap`, ...) :
         AUCUN plafond `max_slots`, zéro écrasement de savoirs validés.
       - Double signe `M+` (concepts) & `M-` (Règle du Feu BRULE), plasticité nodale
         d'EmergenceNodale.lean + cycle de sommeil `TH53-TH55` (protection x4 après >= 3 hits).
       - Encodage `MorphoLexicalEncoder256` 100 % déterministe inter-redémarrages (`zlib.crc32`).
  2. Entonnoir d'Adressage O(1) (zéro scan linéaire O(N) !) :
       - Index inversé par concept exact + tokens spécifiques du champ lexical
       - Index LSH SimHash 64-bit (4 bandes × 16 bits, tolérant aux fautes québécoises)
       - Produit scalaire vectorisé `dot_gids()` uniquement sur les K <= 96 candidats retenus
       -> Latence plate (< 2–4 ms) de 10 à 100 000+ fiches !
  3. Couche graphe conceptuel 2D persistante (`SQLite WAL` atomique) :
       - Fusion non destructive, Anti-Goodhart, Anti-Pollution `EPHEMERE`,
         traversée horizontale O(1) via index inversé des cibles.
"""

from __future__ import annotations

import collections
import json
import pathlib
import re
import sqlite3
import sys
import time
import zlib
from typing import Callable, Iterable, List, Sequence

import numpy as np

for _cand in (
    pathlib.Path(__file__).resolve().parent,
    pathlib.Path(r"C:\Alix\Alix_Nodal_Net"),
    pathlib.Path("/content/drive/MyDrive/Alix_Nodal_Net"),
):
    if _cand.exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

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
    if not term:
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
        vec = np.zeros(self.dim, dtype=np.float32)
        for tok in extract_content_tokens(asc):
            b = zlib.crc32(f"W:{tok}".encode("utf-8")) % self._n_buckets
            vec += 2.0 * self._proj[b]
            padded = f"^{tok}$"
            for n in (3, 4):
                for i in range(max(0, len(padded) - n + 1)):
                    ng = padded[i : i + n]
                    bn = zlib.crc32(f"G:{ng}".encode("utf-8")) % self._n_buckets
                    vec += 0.35 * self._proj[bn]
        norm = float(np.linalg.norm(vec))
        if norm < 1e-8:
            vec[0] = 1.0
            return vec
        return (vec / norm).astype(np.float32)


class SubstratConceptuelMmap:
    """Mémoire conceptuelle 2D vivante, SHARDÉE sans plafond, et indexée en O(1)."""

    def __init__(
        self,
        store_dir: pathlib.Path | str,
        dim: int = 256,
        max_slots: int = 4096,
        slots_per_shard: int | None = None,
        external_encoder: Callable[[str], np.ndarray] | None = None,
    ):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.dim = dim
        # Par défaut 4 096 slots par shard (~8,4 Mo/shard), expansion automatique infinie sur SSD !
        self.slots_per_shard = int(slots_per_shard or min(4096, max(512, max_slots)))
        self.max_slots = self.slots_per_shard

        self.db_path = self.store_dir / "alix_graphe_2d.sqlite"
        self.encoder = MorphoLexicalEncoder256(dim=dim)
        self.external_encoder = external_encoder

        self.mem_pos = ShardedHopfieldMmap(self.store_dir, prefix="mpos", dim=dim, slots_per_shard=self.slots_per_shard)
        self.mem_neg = ShardedHopfieldMmap(self.store_dir, prefix="mneg", dim=dim, slots_per_shard=self.slots_per_shard)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_db()

        # Caches & Index O(1) synchronisés avec SQLite + shards `.mmap`
        self.fiches_by_id: dict[str, FicheConcept2D] = {}
        self.slot_to_id: dict[int, str] = {}   # gid 64-bit -> fiche_id
        self.id_to_slot: dict[str, int] = {}   # fiche_id -> gid 64-bit
        self._lex_cache: dict[str, dict] = {}
        self._neg_by_fid: dict[str, list[dict]] = collections.defaultdict(list)
        self._validated_fids: set[str] = set()

        # Entonnoir O(1) : exact concept + inverted token index + 4-band SimHash64 LSH
        self._inv_concept_exact: dict[str, set[str]] = collections.defaultdict(set)
        self._inv_tok: dict[str, set[str]] = collections.defaultdict(set)
        self._lsh_bands: tuple[dict[int, set[str]], ...] = (
            collections.defaultdict(set),
            collections.defaultdict(set),
            collections.defaultdict(set),
            collections.defaultdict(set),
        )
        self._reload_caches()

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
            CREATE TABLE IF NOT EXISTS journal_apprentissage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                action TEXT NOT NULL,
                fiche_id TEXT,
                detail TEXT
            );
            """
        )
        self._conn.commit()

    def _encode(self, text: str) -> np.ndarray:
        v1 = self.encoder.encode(text)
        if self.external_encoder is not None:
            v2 = np.asarray(self.external_encoder(text), dtype=np.float32).reshape(self.dim)
            v2 = v2 / (np.linalg.norm(v2) + 1e-8)
            v = 0.65 * v1 + 0.35 * v2
            return (v / (np.linalg.norm(v) + 1e-8)).astype(np.float32)
        return v1

    def _build_lex_entry(self, f: FicheConcept2D) -> dict:
        c_norm = norm_ascii(f.concept)
        c_toks = extract_content_tokens(f.concept)
        cl_norm = [norm_ascii(t) for t in f.champ_lexical if len(norm_ascii(t)) >= 2]
        cl_tokens: set[str] = set()
        for t in cl_norm:
            cl_tokens |= extract_content_tokens(t)
        body_tokens = extract_content_tokens(
            f.vertical.all_text() + " " + " ".join(f"{h.cible} {h.detail}" for h in f.horizontal)
        )
        brule_tokens = extract_content_tokens(" ".join(f.brules))
        sig64 = compute_simhash64(f"{f.concept} {' '.join(f.champ_lexical[:4])}")
        return {
            "c_norm": c_norm,
            "c_toks": c_toks,
            "cl_norm": cl_norm,
            "cl_tokens": cl_tokens,
            "body_tokens": body_tokens,
            "brule_tokens": brule_tokens,
            "sig64": sig64,
        }

    def _index_fiche_o1(self, fid: str, fiche: FicheConcept2D, lc: dict) -> None:
        """Insère la fiche dans les 3 index O(1) (exact, tokens spécifiques, LSH 4×16 bits)."""
        if lc["c_norm"]:
            self._inv_concept_exact[lc["c_norm"]].add(fid)
        for tok in (lc["c_toks"] | (lc["cl_tokens"] - _GENERIC_FILLER_CL)):
            if len(tok) >= 2:
                self._inv_tok[tok].add(fid)
        for b_idx, b_val in enumerate(simhash_bands(lc["sig64"])):
            self._lsh_bands[b_idx][b_val].add(fid)
        if fiche.validations_reelles >= 1:
            self._validated_fids.add(fid)

    def _reload_caches(self) -> None:
        self.fiches_by_id.clear()
        self.slot_to_id.clear()
        self.id_to_slot.clear()
        self._lex_cache.clear()
        self._neg_by_fid.clear()
        self._validated_fids.clear()
        self._inv_concept_exact.clear()
        self._inv_tok.clear()
        for b in self._lsh_bands:
            b.clear()

        for row in self._conn.execute("SELECT fiche_id, slot_pos, payload_json FROM fiches"):
            fid, gid, payload = row
            fiche = FicheConcept2D.from_dict(json.loads(payload))
            gid_i = int(gid)
            self.fiches_by_id[fid] = fiche
            self.slot_to_id[gid_i] = fid
            self.id_to_slot[fid] = gid_i
            lc = self._build_lex_entry(fiche)
            self._lex_cache[fid] = lc
            self._index_fiche_o1(fid, fiche, lc)

        for row in self._conn.execute("SELECT slot_neg, fiche_id, echelle, brule_text FROM brules_mneg"):
            sneg, fid, ech, btxt = row
            self._neg_by_fid[fid].append({
                "slot_neg": int(sneg),
                "fiche_id": fid,
                "echelle": ech,
                "brule": btxt,
                "tokens": extract_content_tokens(btxt),
            })

    def clear_all(self) -> None:
        self.mem_pos.clear()
        self.mem_neg.clear()
        self._conn.executescript(
            "DELETE FROM fiches; DELETE FROM aretes_horizontales; DELETE FROM brules_mneg; DELETE FROM journal_apprentissage;"
        )
        self._conn.commit()
        self._reload_caches()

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

    def graver_1shot(
        self,
        fiche: FicheConcept2D,
        force_override: bool = False,
        commit: bool = True,
    ) -> dict:
        """Grave en O(1) (`0` backprop, auto-sharding) une `FicheConcept2D` dans `.mmap` + SQLite WAL."""
        ok, errs = fiche.validate()
        if not ok:
            return {"status": "INVALID", "errors": errs}

        if fiche.stockage == "EPHEMERE" or fiche.contexte == "EPHEMERE":
            self._log_event("SKIPPED_EPHEMERE", fiche.fiche_id, fiche.concept)
            if commit:
                self._conn.commit()
            return {"status": "SKIPPED_EPHEMERE", "fiche_id": fiche.fiche_id}

        existing = self.fiches_by_id.get(fiche.fiche_id)
        action = "GRAVE_NOUVEAU"
        if existing is not None:
            if not force_override:
                conflict = self._detect_conflict(existing, fiche)
                if conflict is not None:
                    self._log_event("CONFLIT_DETECTE", fiche.fiche_id, conflict)
                    if commit:
                        self._conn.commit()
                    return {"status": "CONFLIT_DETECTE", "fiche_id": fiche.fiche_id, "reason": conflict}
            fiche = self._merge_fiches(existing, fiche)
            action = "FUSIONNE_ENRICHI"

        k_vec = self._encode(f"{fiche.echelle} {fiche.concept} {' '.join(fiche.champ_lexical)}")
        v_vec = self._encode(
            f"{fiche.vertical.all_text()} " + " ".join(f"{h.relation} {h.cible} {h.detail}" for h in fiche.horizontal)
        )

        if fiche.fiche_id in self.id_to_slot:
            gid_pos = self.id_to_slot[fiche.fiche_id]
            new_b = self.mem_pos.update_slot(gid_pos, k_vec, v_vec, delta_B=0.30, min_hits=fiche.validations_reelles)
        else:
            init_b = 1.6 if fiche.validations_reelles >= 1 else 1.15
            init_hits = max(1, 3 if fiche.validations_reelles >= 3 else fiche.validations_reelles)
            gid_pos = self.mem_pos.append_one_shot(k_vec, v_vec, sign=+1.0, init_B=init_b, hits=init_hits)
            new_b = init_b

        self._conn.execute(
            """
            INSERT OR REPLACE INTO fiches
            (fiche_id, slot_pos, echelle, contexte, concept, concept_norm, payload_json, validations_reelles, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                float(fiche.updated_at),
            ),
        )
        self._conn.execute("DELETE FROM aretes_horizontales WHERE src_id = ?", (fiche.fiche_id,))
        for h in fiche.horizontal:
            self._conn.execute(
                """
                INSERT OR REPLACE INTO aretes_horizontales (src_id, relation, cible_norm, cible_raw, detail)
                VALUES (?, ?, ?, ?, ?)
                """,
                (fiche.fiche_id, h.relation.upper(), norm_ascii(h.cible), h.cible, h.detail),
            )

        existing_brules = {e["brule"] for e in self._neg_by_fid.get(fiche.fiche_id, ())}
        for br in fiche.brules:
            if br in existing_brules:
                continue
            kb = self._encode(f"{fiche.echelle} {fiche.concept} {br}")
            vb = self._encode(br)
            gid_neg = self.mem_neg.append_one_shot(kb, vb, sign=-1.0, init_B=1.5, hits=1)
            self._conn.execute(
                "INSERT OR REPLACE INTO brules_mneg (slot_neg, fiche_id, echelle, brule_text) VALUES (?, ?, ?, ?)",
                (int(gid_neg), fiche.fiche_id, fiche.echelle, br),
            )
            self._neg_by_fid[fiche.fiche_id].append({
                "slot_neg": int(gid_neg),
                "fiche_id": fiche.fiche_id,
                "echelle": fiche.echelle,
                "brule": br,
                "tokens": extract_content_tokens(br),
            })

        if commit:
            self._log_event(action, fiche.fiche_id, f"{fiche.echelle}:{fiche.concept} (gid={gid_pos})")
            self._conn.commit()

        self.fiches_by_id[fiche.fiche_id] = fiche
        self.slot_to_id[int(gid_pos)] = fiche.fiche_id
        self.id_to_slot[fiche.fiche_id] = int(gid_pos)
        lc = self._build_lex_entry(fiche)
        self._lex_cache[fiche.fiche_id] = lc
        self._index_fiche_o1(fiche.fiche_id, fiche, lc)

        return {
            "status": action,
            "fiche_id": fiche.fiche_id,
            "slot_pos": int(gid_pos),
            "strength_B": float(new_b),
        }

    def graver_batch(self, fiches: Iterable[FicheConcept2D]) -> dict:
        """Gravure haute vitesse en une seule transaction SQLite WAL + auto-sharding O(1)."""
        n_new = 0
        n_upd = 0
        n_skip = 0
        for f in fiches:
            res = self.graver_1shot(f, commit=False)
            st = res.get("status")
            if st == "GRAVE_NOUVEAU":
                n_new += 1
            elif st == "FUSIONNE_ENRICHI":
                n_upd += 1
            else:
                n_skip += 1
        self._log_event("BATCH_SHARD", "BATCH", f"new={n_new} upd={n_upd} skip={n_skip} shards={self.mem_pos.n_shards}")
        self._conn.commit()
        return {"new": n_new, "updated": n_upd, "skipped": n_skip, "total": len(self.fiches_by_id), "shards": self.mem_pos.n_shards}

    def ajouter_brulure_mneg(self, fiche_id: str, fausse_piste: str, valide_par_reel: bool = True) -> dict:
        fiche = self.fiches_by_id.get(fiche_id)
        if fiche is None:
            return {"status": "NOT_FOUND"}
        if fausse_piste.strip() not in fiche.brules:
            fiche.brules.append(fausse_piste.strip())
        if valide_par_reel:
            fiche.validations_reelles += 1
        return self.graver_1shot(fiche, force_override=True)

    def confirmer_par_reel(self, fiche_id: str, delta_B: float = 0.35) -> dict:
        fiche = self.fiches_by_id.get(fiche_id)
        if fiche is None or fiche_id not in self.id_to_slot:
            return {"status": "NOT_FOUND"}
        gid = self.id_to_slot[fiche_id]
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
        return {
            "status": "CONFIRME",
            "validations_reelles": fiche.validations_reelles,
            "strength_B": float(new_b),
            "protege_x4": prot,
        }

    def cycle_plasticite_nodale(self, active_fiche_ids: list[str], alpha: float = 0.25, beta: float = 0.04) -> dict:
        """Applique EmergenceNodale.lean + TH53-TH55 sur tous les shards actifs."""
        gids = [self.id_to_slot[fid] for fid in active_fiche_ids if fid in self.id_to_slot]
        return self.mem_pos.cycle_sommeil(gids, alpha=alpha, beta=beta)

    def voisins_horizontaux(self, fiche_id: str, max_hops: int = 2) -> list[tuple[LienHorizontal, FicheConcept2D]]:
        """Traversée horizontale 1 à 2 sauts en O(1) via l'index inversé (0 scan sur N fiches !)."""
        visited = {fiche_id}
        frontier = [fiche_id]
        found: list[tuple[LienHorizontal, FicheConcept2D]] = []
        for _ in range(max_hops):
            nxt_frontier = []
            for cur_id in frontier:
                cur = self.fiches_by_id.get(cur_id)
                if cur is None:
                    continue
                for lh in cur.horizontal:
                    cib_n = norm_ascii(lh.cible)
                    if not cib_n:
                        continue
                    cand_ids: set[str] = set(self._inv_concept_exact.get(cib_n, ()))
                    cib_toks = extract_content_tokens(lh.cible) - _GENERIC_FILLER_CL
                    for t in cib_toks:
                        bucket = self._inv_tok.get(t)
                        if bucket and len(bucket) <= 40:
                            cand_ids |= bucket
                    for cand_id in cand_ids:
                        if cand_id in visited:
                            continue
                        cand = self.fiches_by_id[cand_id]
                        lc = self._lex_cache[cand_id]
                        if cib_n == lc["c_norm"] or (cib_toks and len(cib_toks & lc["c_toks"]) >= max(1, len(cib_toks))):
                            visited.add(cand_id)
                            found.append((lh, cand))
                            nxt_frontier.append(cand_id)
                            break
            frontier = nxt_frontier
            if not frontier:
                break
        return found

    def sonder_top_k(
        self,
        question: str,
        echelle_hint: str | None = None,
        top_k: int = 3,
        seuil: float = 0.85,
    ) -> list[dict]:
        """Sonde 2D O(1) multi-shards : Entonnoir Exact + Index Inversé + SimHash LSH 64-bit -> dot_gids(K)."""
        if self.mem_pos.total_count == 0:
            return []

        qa = norm_ascii(question)
        q_toks = extract_content_tokens(question)
        weird_ids = [
            w for w in re.findall(r"[a-z0-9_-]{4,}", qa)
            if any(c.isdigit() for c in w) and any(c.isalpha() for c in w)
            and w not in {"nvme", "http2", "utf8", "utf-8", "x86", "l1", "l2", "l3", "c99", "2d", "3d", "v4", "v5", "v17", "2f", "mp4", "h2o", "co2"}
        ]
        is_def_q = bool(re.match(r"^(?:c'est quoi|cest quoi|qu'est-ce que|explique|definition|difference)\b", qa))

        # --- ÉTAPE 1 : ENTONNOIR DE CANDIDATS EN O(1) (ZÉRO BOUCLE SUR N FICHES !) ---
        cand_votes: dict[str, int] = collections.defaultdict(int)

        # 1A. Match exact de n-grammes 1..4 mots sur les titres de concepts
        words_qa = re.findall(r"[a-z0-9_-]{2,}", qa)
        for n in (1, 2, 3, 4):
            for i in range(max(0, len(words_qa) - n + 1)):
                phrase = " ".join(words_qa[i : i + n])
                fids_ex = self._inv_concept_exact.get(phrase)
                if fids_ex:
                    for fid in fids_ex:
                        cand_votes[fid] += 10 * n

        # 1B. Index inversé sur tokens spécifiques de la question
        for tok in (q_toks - _GENERIC_FILLER_CL):
            bucket = self._inv_tok.get(tok)
            if not bucket:
                continue
            # Éviter d'exploser si un mot ultra-fréquent apparaît dans 500 fiches : garder priorité aux mots rares (IDF!)
            weight = 3 if len(bucket) <= 25 else (2 if len(bucket) <= 120 else 1)
            if len(bucket) <= 400:
                for fid in bucket:
                    cand_votes[fid] += weight

        # 1C. LSH SimHash 64-bit (4 bandes × 16 bits) -> rattrape fautes de frappe en O(1) !
        q_sig64 = compute_simhash64(question)
        for b_idx, b_val in enumerate(simhash_bands(q_sig64)):
            bucket = self._lsh_bands[b_idx].get(b_val)
            if bucket and len(bucket) <= 48:
                for fid in bucket:
                    cand_votes[fid] += 2

        # 1D. Toujours inclure les fiches validées du socle (petit noyau prioritaire)
        for fid in self._validated_fids:
            cand_votes[fid] += 1

        if not cand_votes:
            return []

        # Retenir au maximum les 96 meilleurs candidats de l'entonnoir O(1)
        top_cands = [fid for fid, _ in sorted(cand_votes.items(), key=lambda kv: -kv[1])[:96]]

        # --- ÉTAPE 2 : PRODUIT SCALAIRE SHARDÉ O(K) UNIQUEMENT SUR LES CANDIDATS ---
        q_vec = self._encode(f"{echelle_hint or ''} {question}")
        cand_gids = [self.id_to_slot[fid] for fid in top_cands if fid in self.id_to_slot]
        sim_map = self.mem_pos.dot_gids(q_vec, cand_gids)

        # --- ÉTAPE 3 : SCORING FIN + LOI D'ANCRAGE INVARIANTE À L'ÉCHELLE ---
        scored: list[tuple[float, dict]] = []
        for fid in top_cands:
            gid = self.id_to_slot.get(fid)
            if gid is None:
                continue
            f = self.fiches_by_id[fid]
            lc = self._lex_cache[fid]
            c_norm = lc["c_norm"]
            c_toks = lc["c_toks"]

            # GARDE #1 : identifiants inconnus (Zorblax-999, Krazul-77...)
            if weird_ids and not any(wid in c_norm or any(wid in t for t in lc["cl_norm"]) for wid in weird_ids):
                continue

            if c_norm in _GENERIC_FILLER_CL and not is_def_q:
                continue

            concept_exact = _whole_term_in(c_norm, qa) if len(c_norm) >= 2 else False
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
                    is_gen = term in _GENERIC_FILLER_CL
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
                or (f.validations_reelles >= 1 and spec_cl_hits >= 1 and (phrase_hits >= 0.90 or v_sim >= 0.42))
                or (spec_cl_hits >= 2 and v_sim >= 0.50)
            )
            if not anchored:
                continue

            cl_ov = len((q_toks - _GENERIC_FILLER_CL) & (lc["cl_tokens"] - _GENERIC_FILLER_CL))
            body_ov = len((q_toks - _GENERIC_FILLER_CL) & (lc["body_tokens"] - _GENERIC_FILLER_CL))
            lex_score = (1.60 if concept_exact else 0.0) + min(1.8, phrase_hits) + 0.35 * min(3, cl_ov) + 0.08 * min(4, body_ov)

            scale_bonus = 0.0
            if echelle_hint is not None:
                scale_bonus = +0.25 if f.echelle == echelle_hint else -0.45

            strength_b = self.mem_pos.get_strength(gid)
            b_factor = min(1.30, max(0.90, strength_b / 1.2))
            vec_bonus = 0.65 * v_sim * b_factor
            tot = lex_score + scale_bonus + vec_bonus
            if tot >= seuil:
                scored.append((
                    tot,
                    {
                        "fiche": f,
                        "fiche_id": fid,
                        "slot_pos": gid,
                        "score": round(tot, 3),
                        "lex_score": round(lex_score, 3),
                        "vec_sim": round(v_sim, 3),
                        "strength_B": round(strength_b, 2),
                        "matched_terms": matched_terms,
                    },
                ))

        scored.sort(key=lambda x: -x[0])
        return [item for _, item in scored[:top_k]]

    def verifier_brulure_mneg(self, question: str, fiche: FicheConcept2D) -> tuple[bool, str]:
        """Vérifie en O(1) si `question` heurte une piste `BRULE` (M-) de la fiche."""
        entries = self._neg_by_fid.get(fiche.fiche_id)
        if not entries:
            return False, ""
        q_toks = extract_content_tokens(question)
        q_vec = self._encode(f"{fiche.echelle} {fiche.concept} {question}")

        best_score = 0.0
        best_brule = ""
        for entry in entries:
            gid_neg = entry["slot_neg"]
            v_sim = max(0.0, self.mem_neg.dot_gid(q_vec, gid_neg))
            br_core = entry["tokens"] - {"croire", "penser", "confondre", "supposer", "imaginer", "accuser", "compter"}
            ov_cnt = len(q_toks & br_core)
            ov_ratio = ov_cnt / max(1, len(br_core))
            sc = 0.55 * ov_ratio + 0.25 * min(3, ov_cnt) + 0.40 * v_sim
            if sc > best_score:
                best_score = sc
                best_brule = entry["brule"]
        return (best_score >= 0.62), best_brule

    def stats(self) -> dict:
        by_scale = {}
        for f in self.fiches_by_id.values():
            by_scale[f.echelle] = by_scale.get(f.echelle, 0) + 1
        return {
            "total_fiches_mpos": len(self.fiches_by_id),
            "mmap_pos_slots": int(self.mem_pos.total_count),
            "mmap_pos_shards": int(self.mem_pos.n_shards),
            "mmap_neg_brules": int(self.mem_neg.total_count),
            "mmap_neg_shards": int(self.mem_neg.n_shards),
            "index_o1_concepts": len(self._inv_concept_exact),
            "index_o1_tokens": len(self._inv_tok),
            "par_echelle": by_scale,
            "db_kb": round(self.db_path.stat().st_size / 1024.0, 1) if self.db_path.exists() else 0.0,
        }
