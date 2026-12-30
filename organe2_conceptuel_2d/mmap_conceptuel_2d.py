"""Substrat Vivant `.mmap` 2D + Graphe Conceptuel Persistant d'Alix (`C:\\Alix\\Alix_Souveraine`).

Combine deux couches synchronisées et 100 % locales (0 Cloud · 0 Transformer · 0 backprop) :
  1. Couche vectorielle binaire `.mmap` (`MemoireHopfieldMmap`, `M+` concepts & `M-` Règle du Feu BRULE,
     avec plasticité nodale exacte d'EmergenceNodale.lean : tau_B dB/dt = alpha * rho - beta * B,
     protection x4 après >= 3 validations réelles).
  2. Couche graphe conceptuel 2D persistante (`SQLite WAL` atomique + index RAM instantané) :
       - Index du champ lexical par Échelle (lève les homonymes comme "mémoire" : MATERIEL / ALIX / HUMAIN),
       - Arêtes horizontales orientées entre concepts (permet la traversée 2-sauts CAUSE -> RESOUT et
         le croisement dynamique A <-> B de deux fiches gravées à des moments différents !),
       - Fusion / Enrichissement non destructif quand un concept connu reçoit de nouveaux synonymes, liens ou BRULE,
       - Garde-fou Anti-Goodhart : détection de conflit avant d'écraser une fiche déjà validée par le réel,
       - Garde-fou Anti-Pollution : blocage strict des fiches `STOCKAGE: EPHEMERE`.
"""

from __future__ import annotations

import json
import pathlib
import re
import sqlite3
import sys
import time
import zlib
from typing import Callable

import numpy as np

# Réutiliser notre vrai fichier binaire MemoireHopfieldMmap (portable Windows + Linux/Colab)
for _cand in (
    pathlib.Path(__file__).resolve().parent,
    pathlib.Path(r"C:\Alix\Alix_Nodal_Net"),
    pathlib.Path("/content/drive/MyDrive/Alix_Nodal_Net"),
):
    if _cand.exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

from memoire_hopfield_mmap import MemoireHopfieldMmap
from alix_2d_schema import (
    ECHELLES,
    FicheConcept2D,
    LienHorizontal,
    norm_ascii,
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


class MorphoLexicalEncoder256:
    """Encodeur morpho-lexical déterministe 256D (n-grammes 3..5 + mots -> vecteur unitaire L2).

    Fonctionne en < 0.2 ms sur CPU (0 GPU, 0 modèle externe requis) et résiste aux fautes de frappe
    québécoises ("memoir viv", "diference", "keyeror"). Peut être combiné avec un encodeur Organe A externe.
    """

    def __init__(self, dim: int = 256, seed: int = 202662):
        self.dim = dim
        self._n_buckets = 4096
        rng = np.random.default_rng(seed)
        # Matrice de projection parcimonieuse signée normalisée (Johnson-Lindenstrauss)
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
        # 1. Mots significatifs (poids fort — CRC32 100 % déterministe entre redémarrages !)
        for tok in extract_content_tokens(asc):
            b = zlib.crc32(f"W:{tok}".encode("utf-8")) % self._n_buckets
            vec += 2.0 * self._proj[b]
            # 2. Trigrammes & quadrigrammes de caractères (tolérance fautes de frappe !)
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


_GENERIC_FILLER_CL = frozenset({
    "concept", "mecanisme", "contexte", "fonction", "systeme", "approche", "action",
    "element", "modele", "partie", "forme", "type", "niveau", "processus", "etat",
    "temps", "donnee", "donnees", "valeur", "objet", "structure", "methode", "principe",
    "effet", "cause", "resultat", "probleme", "solution", "base", "point", "ligne",
    "code", "algorithme", "processeur", "science", "theorie", "physique", "matiere",
    "energie", "force", "corps", "monde", "vie", "homme", "femme", "place", "cours",
    "bien", "zero", "mal", "bon", "vrai", "faux", "grand", "petit", "haut", "bas",
})


def _whole_term_in(term: str, text_ascii: str) -> bool:
    if not term:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text_ascii))


class SubstratConceptuelMmap:
    """Mémoire conceptuelle 2D vivante et persistante d'Alix (`.mmap` binaire + SQLite WAL).

    Garanties architecturales :
      - Gravure 1-coup (`0` backprop, `+0.00 pt` d'oubli)
      - Rejet automatique des données `STOCKAGE: EPHEMERE`
      - Fusion intelligente & enrichissement d'un concept déjà connu
      - Alerte `CONFLIT_DETECTE` si un ajout contredit une fiche déjà validée par le réel (`validations_reelles >= 1`)
      - Persistance totale sur disque (fermer & rouvrir le PC restaure 100 % du graphe et des forces `B` !)
    """

    def __init__(
        self,
        store_dir: pathlib.Path,
        dim: int = 256,
        max_slots: int = 8192,
        external_encoder: Callable[[str], np.ndarray] | None = None,
    ):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.dim = dim
        self.max_slots = max_slots

        self.mmap_pos_path = self.store_dir / "alix_concepts_mpos.mmap"
        self.mmap_neg_path = self.store_dir / "alix_brules_mneg.mmap"
        self.db_path = self.store_dir / "alix_graphe_2d.sqlite"

        self.encoder = MorphoLexicalEncoder256(dim=dim)
        self.external_encoder = external_encoder

        self.mem_pos = MemoireHopfieldMmap(self.mmap_pos_path, dim=dim, max_slots=max_slots)
        self.mem_neg = MemoireHopfieldMmap(self.mmap_neg_path, dim=dim, max_slots=max_slots)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_db()

        # Caches RAM rapides synchronisés avec SQLite + `.mmap`
        self.fiches_by_id: dict[str, FicheConcept2D] = {}
        self.slot_to_id: dict[int, str] = {}
        self.id_to_slot: dict[str, int] = {}
        self._lex_cache: dict[str, dict] = {}
        self.neg_slots: list[dict] = []  # liste alignée sur mem_neg : {"fiche_id", "echelle", "brule", "tokens"}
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
        cl_norm = [norm_ascii(t) for t in f.champ_lexical if len(norm_ascii(t)) >= 2]
        cl_tokens: set[str] = set()
        for t in cl_norm:
            cl_tokens |= extract_content_tokens(t)
        body_tokens = extract_content_tokens(
            f.vertical.all_text() + " " + " ".join(f"{h.cible} {h.detail}" for h in f.horizontal)
        )
        brule_tokens = extract_content_tokens(" ".join(f.brules))
        return {
            "cl_norm": cl_norm,
            "cl_tokens": cl_tokens,
            "body_tokens": body_tokens,
            "brule_tokens": brule_tokens,
        }

    def _reload_caches(self) -> None:
        self.fiches_by_id.clear()
        self.slot_to_id.clear()
        self.id_to_slot.clear()
        self._lex_cache.clear()
        self.neg_slots.clear()

        for row in self._conn.execute("SELECT fiche_id, slot_pos, payload_json FROM fiches ORDER BY slot_pos"):
            fid, slot_pos, payload = row
            fiche = FicheConcept2D.from_dict(json.loads(payload))
            self.fiches_by_id[fid] = fiche
            self.slot_to_id[int(slot_pos)] = fid
            self.id_to_slot[fid] = int(slot_pos)
            self._lex_cache[fid] = self._build_lex_entry(fiche)

        for row in self._conn.execute("SELECT slot_neg, fiche_id, echelle, brule_text FROM brules_mneg ORDER BY slot_neg"):
            sneg, fid, ech, btxt = row
            while len(self.neg_slots) <= int(sneg):
                self.neg_slots.append({})
            self.neg_slots[int(sneg)] = {
                "slot_neg": int(sneg),
                "fiche_id": fid,
                "echelle": ech,
                "brule": btxt,
                "tokens": extract_content_tokens(btxt),
            }

    def clear_all(self) -> None:
        """Remise à zéro complète (pour tests propres uniquement)."""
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
        """Garde-fou Anti-Goodhart : détecte si une fiche entrante contredit un BRULE M- d'une fiche validée."""
        if existing.validations_reelles <= 0 or not existing.brules:
            return None
        inc_toks = extract_content_tokens(
            incoming.vertical.all_text() + " " + " ".join(f"{h.cible} {h.detail}" for h in incoming.horizontal)
        )
        for br in existing.brules:
            br_toks = extract_content_tokens(br)
            # Retirer les mots-cadres "croire", "penser", "confondre" pour isoler le contenu réfuté
            core_br = br_toks - {"croire", "penser", "confondre", "supposer", "imaginer", "oublier", "ignorer"}
            if len(core_br) >= 3:
                ov = len(inc_toks & core_br) / len(core_br)
                if ov >= 0.65:
                    return f"Contradiction avec piste BRULE validée : {br!r} (overlap={ov:.2f})"
        return None

    def _merge_fiches(self, existing: FicheConcept2D, incoming: FicheConcept2D) -> FicheConcept2D:
        """Fusionne non destructivement une fiche existante avec de nouvelles infos (champ lexical, axes, BRULE)."""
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
    ) -> dict:
        """Grave en 1 coup (`0` backprop) une `FicheConcept2D` dans `.mmap` + SQLite WAL.

        Retourne un statut explicite :
          - `INVALID`          : fiche mal formée
          - `SKIPPED_EPHEMERE` : donnée volatile non gravée en mémoire durable (anti-pollution)
          - `CONFLIT_DETECTE`  : contredit une fiche déjà validée par le réel (Anti-Goodhart)
          - `GRAVE_NOUVEAU`    : nouvelle fiche gravée en 1 coup dans `.mmap`
          - `FUSIONNE_ENRICHI` : fiche existante enrichie (nouveaux synonymes / liens / BRULE)
        """
        ok, errs = fiche.validate()
        if not ok:
            return {"status": "INVALID", "errors": errs}

        if fiche.stockage == "EPHEMERE" or fiche.contexte == "EPHEMERE":
            self._log_event("SKIPPED_EPHEMERE", fiche.fiche_id, fiche.concept)
            self._conn.commit()
            return {"status": "SKIPPED_EPHEMERE", "fiche_id": fiche.fiche_id}

        # Chercher une fiche existante sur le même (Échelle, Concept normalisé)
        existing = self.fiches_by_id.get(fiche.fiche_id)
        action = "GRAVE_NOUVEAU"
        if existing is not None:
            if not force_override:
                conflict = self._detect_conflict(existing, fiche)
                if conflict is not None:
                    self._log_event("CONFLIT_DETECTE", fiche.fiche_id, conflict)
                    self._conn.commit()
                    return {"status": "CONFLIT_DETECTE", "fiche_id": fiche.fiche_id, "reason": conflict}
            fiche = self._merge_fiches(existing, fiche)
            action = "FUSIONNE_ENRICHI"

        # Encodage vectoriel clé (Échelle + Concept + Champ lexical) & valeur (Vertical + Horizontal)
        k_vec = self._encode(f"{fiche.echelle} {fiche.concept} {' '.join(fiche.champ_lexical)}")
        v_vec = self._encode(
            f"{fiche.vertical.all_text()} " + " ".join(f"{h.relation} {h.cible} {h.detail}" for h in fiche.horizontal)
        )

        if fiche.fiche_id in self.id_to_slot:
            slot_pos = self.id_to_slot[fiche.fiche_id]
            self.mem_pos.keys[slot_pos] = k_vec
            self.mem_pos.vals[slot_pos] = v_vec
            self.mem_pos.hits[slot_pos] += 1
            self.mem_pos.strengths[slot_pos] = min(4.0, float(self.mem_pos.strengths[slot_pos]) + 0.30)
            self.mem_pos._flush_slot(slot_pos)
        else:
            init_b = 1.6 if fiche.validations_reelles >= 1 else 1.15
            slot_pos = self.mem_pos.graver_1shot(k_vec, v_vec, sign=+1.0, init_B=init_b)
            if fiche.validations_reelles >= 3:
                self.mem_pos.hits[slot_pos] = max(3, int(self.mem_pos.hits[slot_pos]))
                self.mem_pos._flush_slot(slot_pos)

        # Persister la fiche et ses arêtes horizontales dans SQLite WAL
        self._conn.execute(
            """
            INSERT OR REPLACE INTO fiches
            (fiche_id, slot_pos, echelle, contexte, concept, concept_norm, payload_json, validations_reelles, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fiche.fiche_id,
                int(slot_pos),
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

        # Graver chaque piste BRULE en M- (Règle du Feu !) dans `mem_neg`
        existing_brules = {
            row[0] for row in self._conn.execute("SELECT brule_text FROM brules_mneg WHERE fiche_id = ?", (fiche.fiche_id,))
        }
        for br in fiche.brules:
            if br in existing_brules:
                continue
            kb = self._encode(f"{fiche.echelle} {fiche.concept} {br}")
            vb = self._encode(br)
            sneg = self.mem_neg.graver_1shot(kb, vb, sign=-1.0, init_B=1.5)
            self._conn.execute(
                "INSERT OR REPLACE INTO brules_mneg (slot_neg, fiche_id, echelle, brule_text) VALUES (?, ?, ?, ?)",
                (int(sneg), fiche.fiche_id, fiche.echelle, br),
            )
            while len(self.neg_slots) <= int(sneg):
                self.neg_slots.append({})
            self.neg_slots[int(sneg)] = {
                "slot_neg": int(sneg),
                "fiche_id": fiche.fiche_id,
                "echelle": fiche.echelle,
                "brule": br,
                "tokens": extract_content_tokens(br),
            }

        self._log_event(action, fiche.fiche_id, f"{fiche.echelle}:{fiche.concept} (slot={slot_pos})")
        self._conn.commit()

        self.fiches_by_id[fiche.fiche_id] = fiche
        self.slot_to_id[int(slot_pos)] = fiche.fiche_id
        self.id_to_slot[fiche.fiche_id] = int(slot_pos)
        self._lex_cache[fiche.fiche_id] = self._build_lex_entry(fiche)

        return {
            "status": action,
            "fiche_id": fiche.fiche_id,
            "slot_pos": int(slot_pos),
            "strength_B": float(self.mem_pos.strengths[slot_pos]),
        }

    def ajouter_brulure_mneg(self, fiche_id: str, fausse_piste: str, valide_par_reel: bool = True) -> dict:
        """Grave directement une nouvelle erreur/impasse en Règle du Feu (M-) sur une fiche existante."""
        fiche = self.fiches_by_id.get(fiche_id)
        if fiche is None:
            return {"status": "NOT_FOUND"}
        if fausse_piste.strip() not in fiche.brules:
            fiche.brules.append(fausse_piste.strip())
        if valide_par_reel:
            fiche.validations_reelles += 1
        return self.graver_1shot(fiche, force_override=True)

    def confirmer_par_reel(self, fiche_id: str, delta_B: float = 0.35) -> dict:
        """Validation exogène (Christian / test exécuté) -> renforce B + active protection x4 après 3 preuves."""
        fiche = self.fiches_by_id.get(fiche_id)
        if fiche is None or fiche_id not in self.id_to_slot:
            return {"status": "NOT_FOUND"}
        slot = self.id_to_slot[fiche_id]
        fiche.validations_reelles += 1
        fiche.updated_at = time.time()
        self.mem_pos.hits[slot] = max(int(self.mem_pos.hits[slot]) + 1, fiche.validations_reelles)
        self.mem_pos.strengths[slot] = min(4.0, float(self.mem_pos.strengths[slot]) + delta_B)
        self.mem_pos._flush_slot(slot)
        self._conn.execute(
            "UPDATE fiches SET payload_json = ?, validations_reelles = ?, updated_at = ? WHERE fiche_id = ?",
            (json.dumps(fiche.to_dict(), ensure_ascii=False), fiche.validations_reelles, fiche.updated_at, fiche_id),
        )
        self._log_event("VALIDE_REEL", fiche_id, f"validations={fiche.validations_reelles} B={self.mem_pos.strengths[slot]:.2f}")
        self._conn.commit()
        return {
            "status": "CONFIRME",
            "validations_reelles": fiche.validations_reelles,
            "strength_B": float(self.mem_pos.strengths[slot]),
            "protege_x4": bool(self.mem_pos.hits[slot] >= 3),
        }

    def cycle_plasticite_nodale(self, active_fiche_ids: list[str], alpha: float = 0.25, beta: float = 0.04) -> None:
        """Applique la loi exacte d'EmergenceNodale.lean sur tous les slots `.mmap` actifs."""
        cnt = self.mem_pos.count
        if cnt == 0:
            return
        rho = np.zeros(cnt, dtype=np.float32)
        for fid in active_fiche_ids:
            sl = self.id_to_slot.get(fid)
            if sl is not None and sl < cnt:
                rho[sl] = 1.0
        self.mem_pos.plasticite_nodale(rho, alpha=alpha, beta=beta, dt=1.0)

    def voisins_horizontaux(self, fiche_id: str, max_hops: int = 2) -> list[tuple[LienHorizontal, FicheConcept2D]]:
        """Traversée horizontale 1 à 2 sauts dans le graphe vivant (ex. A --CAUSE--> B --RESOUT--> C)."""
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
                    cib_toks = extract_content_tokens(lh.cible)
                    if not cib_n:
                        continue
                    # Chercher une fiche cible dont le concept ou champ lexical correspond à `lh.cible`
                    for cand_id, cand in self.fiches_by_id.items():
                        if cand_id in visited:
                            continue
                        lc = self._lex_cache[cand_id]
                        matched = any(cib_n == t or (len(t) >= 3 and t in cib_n) or (len(cib_n) >= 3 and cib_n in t) for t in lc["cl_norm"])
                        if not matched and cib_toks and len(cib_toks & lc["cl_tokens"]) >= max(1, min(2, len(cib_toks))):
                            matched = True
                        if matched:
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
        """Sonde 2D invariante à l'échelle (10 -> 100 000+ fiches) : ancrage concept strict + anti-faux-positifs."""
        cnt = self.mem_pos.count
        if cnt == 0:
            return []

        qa = norm_ascii(question)
        q_toks = extract_content_tokens(question)
        # Détecter d'éventuels codes/identifiants inconnus (ex. "zorblax-999", "krazul-77", "glorgon-42")
        weird_ids = [
            w for w in re.findall(r"[a-z0-9_-]{4,}", qa)
            if any(c.isdigit() for c in w) and any(c.isalpha() for c in w)
            and w not in {"nvme", "http2", "utf8", "utf-8", "x86", "l1", "l2", "l3", "c99", "2d", "3d", "v4", "v5", "v17", "2f", "mp4", "h2o", "co2"}
        ]

        q_vec = self._encode(f"{echelle_hint or ''} {question}")
        v_sims = self.mem_pos.keys[:cnt] @ q_vec
        strengths = self.mem_pos.strengths[:cnt]

        scored: list[tuple[float, dict]] = []
        for slot_idx, fid in self.slot_to_id.items():
            if slot_idx >= cnt:
                continue
            f = self.fiches_by_id[fid]
            lc = self._lex_cache[fid]
            c_norm = norm_ascii(f.concept)
            c_toks = extract_content_tokens(f.concept)

            # GARDE #1 (Anti-Hallucination sur identifiants inconnus) :
            # Si la question porte sur un nom de code comme "krazul-77" absent de la fiche, interdiction de capturer !
            if weird_ids and not any(wid in c_norm or any(wid in t for t in lc["cl_norm"]) for wid in weird_ids):
                continue

            # 1. Ancrage DIRECT sur le nom du concept (condition reine à grande échelle !)
            # Un titre générique mono-mot ("bien", "zero", "fonction") ne matche QUE si la question est définitionnelle ("c'est quoi ...").
            is_def_q = bool(re.match(r"^(?:c'est quoi|cest quoi|qu'est-ce que|explique|definition|difference)\b", qa))
            if c_norm in _GENERIC_FILLER_CL and not is_def_q:
                continue
            concept_exact = _whole_term_in(c_norm, qa) if len(c_norm) >= 2 else False
            c_toks_spec = c_toks - _GENERIC_FILLER_CL
            c_tok_hits = len(q_toks & c_toks)
            c_spec_hits = len(q_toks & c_toks_spec)
            concept_ratio = c_tok_hits / float(max(1, len(c_toks)))

            # 2. Accroche Champ Lexical (frontières de mots STRICTES, jamais de sous-chaîne accidentelle !)
            phrase_hits = 0.0
            matched_terms: list[str] = []
            spec_cl_hits = 0
            for term in lc["cl_norm"]:
                if len(term) < 2:
                    continue
                if _whole_term_in(term, qa):
                    is_gen = term in _GENERIC_FILLER_CL
                    if is_gen and not concept_exact:
                        continue  # Un mot générique seul ("algorithme", "code") ne suffit PAS à capturer une autre fiche !
                    phrase_hits += 1.45 if " " in term else (1.15 if term == c_norm else 0.90)
                    matched_terms.append(term)
                    if not is_gen:
                        spec_cl_hits += 1

            # GARDE #2 (Invariance d'échelle 1 000+ fiches) :
            # Exiger soit le titre exact du concept, soit >= 60% des mots du titre (avec >= 1 mot spécifique),
            # soit (pour les fiches socle validées par le réel) un match spécifique du champ lexical !
            v_sim = max(0.0, float(v_sims[slot_idx]))
            anchored = (
                concept_exact
                or (len(c_toks) >= 2 and concept_ratio >= 0.60 and c_spec_hits >= 1)
                or (f.validations_reelles >= 1 and spec_cl_hits >= 1 and (phrase_hits >= 0.90 or v_sim >= 0.42))
                or (spec_cl_hits >= 2 and v_sim >= 0.50)
            )
            if not anchored:
                continue

            # 3. Score composite calibré
            cl_ov = len((q_toks - _GENERIC_FILLER_CL) & (lc["cl_tokens"] - _GENERIC_FILLER_CL))
            body_ov = len((q_toks - _GENERIC_FILLER_CL) & (lc["body_tokens"] - _GENERIC_FILLER_CL))
            lex_score = (1.60 if concept_exact else 0.0) + min(1.8, phrase_hits) + 0.35 * min(3, cl_ov) + 0.08 * min(4, body_ov)

            # 4. Bonus / Filtre d'Échelle (lève les homonymes sans jamais inventer un match tout seul !)
            scale_bonus = 0.0
            if echelle_hint is not None:
                scale_bonus = +0.25 if f.echelle == echelle_hint else -0.45

            b_factor = min(1.30, max(0.90, float(strengths[slot_idx]) / 1.2))
            vec_bonus = 0.65 * v_sim * b_factor
            tot = lex_score + scale_bonus + vec_bonus
            if tot >= seuil:
                scored.append((
                    tot,
                    {
                        "fiche": f,
                        "fiche_id": fid,
                        "slot_pos": slot_idx,
                        "score": round(tot, 3),
                        "lex_score": round(lex_score, 3),
                        "vec_sim": round(v_sim, 3),
                        "strength_B": round(float(strengths[slot_idx]), 2),
                        "matched_terms": matched_terms,
                    },
                ))

        scored.sort(key=lambda x: -x[0])
        return [item for _, item in scored[:top_k]]

    def verifier_brulure_mneg(self, question: str, fiche: FicheConcept2D) -> tuple[bool, str]:
        """Vérifie si une affirmation dans `question` heurte une piste `BRULE` (M-) de la fiche."""
        if not fiche.brules:
            return False, ""
        q_toks = extract_content_tokens(question)
        q_vec = self._encode(f"{fiche.echelle} {fiche.concept} {question}")

        best_score = 0.0
        best_brule = ""
        for entry in self.neg_slots:
            if not entry or entry.get("fiche_id") != fiche.fiche_id:
                continue
            sneg = entry["slot_neg"]
            v_sim = max(0.0, float(self.mem_neg.keys[sneg] @ q_vec))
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
            "mmap_pos_slots": int(self.mem_pos.count),
            "mmap_neg_brules": int(self.mem_neg.count),
            "par_echelle": by_scale,
            "db_kb": round(self.db_path.stat().st_size / 1024.0, 1) if self.db_path.exists() else 0.0,
        }
