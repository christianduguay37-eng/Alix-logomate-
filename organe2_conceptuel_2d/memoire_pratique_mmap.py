#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mémoire Pratique, Dialogue & Sagesse Québécoise `.mmap` (`memoire_pratique_mmap.py`).

100 % ZÉRO TOKEN · 0 BACKPROP · 0 GPU · GRAVURE 1-COUP `M+`/`M-`.

Stocke et rappelle en < 2 ms des milliers de principes pratiques, diagnostics code/système,
recadrages, premiers soins et réponses quotidiennes FR/QC 50/50 (issu des 3 724+ paires
scellées de la flotte + ajouts 1-coup de Christian), avec DOUBLE VERROU ANTI-HALLUCINATION :
  1. Résonance vectorielle Hopfield `.mmap` (`sim_vec >= seuil_sim`)
  2. Recouvrement lexical réel sur racines de contenu (`overlap >= seuil_overlap`,
     empêche toute fausse résonance sur une entité fictive comme `Zorblax-999` !)
  3. Répulsion `M-` (Règle du Feu : toute réponse corrigée/brûlée ne ressort plus jamais).
"""

from __future__ import annotations

import gzip
import hashlib
import json
import pathlib
import re
import sqlite3
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import norm_ascii
from memoire_hopfield_mmap import MemoireHopfieldMmap
from mmap_conceptuel_2d import MorphoLexicalEncoder256, extract_content_tokens


_STOP_PRATIQUE = frozenset({
    "alix", "salut", "bonjour", "allo", "merci", "svp", "stp", "peux", "veux", "dois",
    "vais", "fais", "faire", "avoir", "etre", "suis", "chu", "est", "sont", "etait",
    "avec", "sans", "dans", "pour", "mais", "donc", "alors", "aussi", "comme", "tout",
    "tous", "toute", "toutes", "plus", "moins", "tres", "bien", "mal", "trop", "peu",
    "juste", "encore", "toujours", "jamais", "rien", "quelque", "chose", "truc", "affaire",
    "vrai", "faux", "exact", "correct", "possible", "comment", "pourquoi", "quand", "quoi",
    "quel", "quelle", "quels", "quelles", "estce", "cest", "jai", "tas", "mon", "ton", "son",
    "mes", "tes", "ses", "notre", "votre", "leur", "leurs", "une", "des", "les", "que", "qui",
    "sur", "sous", "par", "chez", "entre", "vers", "depuis", "avant", "apres", "pendant",
    "moi", "toi", "lui", "elle", "nous", "vous", "eux", "elles", "ici", "icitte", "pis",
    "faque", "ben", "pas", "non", "oui", "pense", "crois", "sais", "demande", "dis", "dire",
    "voir", "regarde", "aide", "aider", "idee", "avis", "conseil", "question", "probleme",
})


def _racines_pratique(txt: str) -> set[str]:
    toks = extract_content_tokens(txt)
    out: set[str] = set()
    for t in toks:
        if len(t) < 3 or t in _STOP_PRATIQUE:
            continue
        out.add(t)
        if len(t) >= 6:
            out.add(t[:5])  # racine morphologique 5 car. tolérante conjugaison/fautes
    return out


def _make_pid(user_q: str, cat: str) -> str:
    h = hashlib.blake2b(f"{cat}|{norm_ascii(user_q)}".encode("utf-8"), digest_size=6).hexdigest()
    return f"P_{h}"


class MemoirePratiqueMmap:
    """Banque permanente `.mmap` (`M+`/`M-`) de sagesse pratique, code, recadrage & dialogue QC 50/50."""

    def __init__(self, store_dir: pathlib.Path | str, dim: int = 256, max_slots: int = 16384):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.dim = dim
        self.max_slots = max_slots

        self.mmap_pos_path = self.store_dir / "pratique_mpos.mmap"
        self.mmap_neg_path = self.store_dir / "pratique_mneg.mmap"
        self.db_path = self.store_dir / "pratique_qc.sqlite"

        self.encoder = MorphoLexicalEncoder256(dim=dim, seed=202677)
        self.mem_pos = MemoireHopfieldMmap(self.mmap_pos_path, dim=dim, max_slots=max_slots)
        self.mem_neg = MemoireHopfieldMmap(self.mmap_neg_path, dim=dim, max_slots=max_slots)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_db()

        self.entries: List[Dict[str, Any]] = []
        self.slot_to_entry: Dict[int, Dict[str, Any]] = {}
        self.by_id: Dict[str, Dict[str, Any]] = {}
        self._inv_index: Dict[str, List[int]] = {}  # racine -> liste de slots
        self._reload_ram()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS pratique_entries (
                pid TEXT PRIMARY KEY,
                slot_pos INTEGER NOT NULL,
                cat TEXT NOT NULL,
                verdict TEXT NOT NULL,
                user_text TEXT NOT NULL,
                reply_text TEXT NOT NULL,
                brule_mneg INTEGER NOT NULL DEFAULT 0,
                score_mplus REAL NOT NULL DEFAULT 1.0,
                source TEXT NOT NULL DEFAULT 'QC_FLOTTE',
                updated_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_prat_slot ON pratique_entries(slot_pos, brule_mneg);
            """
        )
        self._conn.commit()

    def _reload_ram(self) -> None:
        self.entries.clear()
        self.slot_to_entry.clear()
        self.by_id.clear()
        self._inv_index.clear()
        for row in self._conn.execute(
            """
            SELECT pid, slot_pos, cat, verdict, user_text, reply_text, brule_mneg, score_mplus, source
            FROM pratique_entries
            WHERE brule_mneg = 0
            ORDER BY slot_pos
            """
        ):
            rec = {
                "pid": row[0],
                "slot_pos": int(row[1]),
                "cat": row[2],
                "verdict": row[3],
                "user": row[4],
                "reply": row[5],
                "brule_mneg": int(row[6]),
                "score_mplus": float(row[7]),
                "source": row[8],
                "racines": _racines_pratique(row[4]),
                "mots_exacts": {w for w in extract_content_tokens(row[4]) if len(w) >= 3 and w not in _STOP_PRATIQUE},
            }
            self.entries.append(rec)
            self.slot_to_entry[rec["slot_pos"]] = rec
            self.by_id[rec["pid"]] = rec
            for r in rec["racines"]:
                self._inv_index.setdefault(r, []).append(rec["slot_pos"])

    def close(self) -> None:
        try:
            self.mem_pos.close()
        except Exception:
            pass
        try:
            self.mem_neg.close()
        except Exception:
            pass
        try:
            self._conn.close()
        except Exception:
            pass

    def stats(self) -> Dict[str, Any]:
        cats: Dict[str, int] = {}
        for e in self.entries:
            cats[e["cat"]] = cats.get(e["cat"], 0) + 1
        return {
            "total_pratique_mpos": len(self.entries),
            "mmap_pos_slots": int(self.mem_pos.count),
            "mmap_neg_brules": int(self.mem_neg.count),
            "racines_indexees": len(self._inv_index),
            "categories": len(cats),
        }

    def graver_1shot(
        self,
        user_text: str,
        reply_text: str,
        cat: str = "CONVERSATION_QUOTIDIENNE",
        verdict: str = "PROUVE",
        source: str = "DIRECT",
        commit: bool = True,
    ) -> Dict[str, Any]:
        u = (user_text or "").strip()
        r = (reply_text or "").strip()
        if len(u) < 4 or len(r) < 8:
            return {"status": "IGNORE"}
        pid = _make_pid(u, cat)
        now = time.time()
        if pid in self.by_id:
            return {"status": "EXISTE", "pid": pid}

        vec = self.encoder.encode(u)
        slot_pos = self.mem_pos.graver_1shot(vec, vec, sign=+1.0, init_B=1.0)
        self._conn.execute(
            """
            INSERT OR REPLACE INTO pratique_entries
                (pid, slot_pos, cat, verdict, user_text, reply_text, brule_mneg, score_mplus, source, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 0, 1.0, ?, ?)
            """,
            (pid, int(slot_pos), cat, verdict, u, r, source, now),
        )
        if commit:
            self._conn.commit()
            self._reload_ram()
        return {"status": "GRAVE", "pid": pid, "slot_pos": int(slot_pos)}

    def bruler_1shot(self, pid: str) -> Dict[str, Any]:
        rec = self.by_id.get(pid)
        if not rec:
            return {"status": "INCONNU"}
        vec = self.encoder.encode(rec["user"])
        slot_neg = self.mem_neg.graver_1shot(vec, vec, sign=-1.0, init_B=2.0)
        self._conn.execute(
            "UPDATE pratique_entries SET brule_mneg = 1, updated_at = ? WHERE pid = ?",
            (time.time(), pid),
        )
        self._conn.commit()
        self._reload_ram()
        return {"status": "BRULE_MNEG", "pid": pid, "slot_neg": int(slot_neg)}

    def ingerer_jsonl_gz(self, paths: Sequence[pathlib.Path]) -> Dict[str, int]:
        """Ingestion haute vitesse (0 token, 0 backprop) de tous les jeux QC 50/50 scellés."""
        added = 0
        skipped = 0
        now = time.time()
        seen_pids = set(self.by_id.keys())
        rows_to_insert = []

        for p in paths:
            if not p.exists():
                continue
            opener = gzip.open if p.suffix == ".gz" else open
            with opener(p, "rt", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        obj = json.loads(line)
                    except Exception:
                        continue
                    u = (obj.get("user") or obj.get("question") or "").strip()
                    r = (obj.get("reply") or obj.get("assistant") or obj.get("reponse") or "").strip()
                    cat = str(obj.get("cat") or "CONVERSATION_QUOTIDIENNE").strip().upper()
                    verdict = str(obj.get("verdict") or "PROUVE").strip().upper()
                    # Ne pas indexer les réponses d'abstention/erreur ni les clones trop courts
                    if len(u) < 6 or len(r) < 12 or "<CHERCHE>" in r:
                        skipped += 1
                        continue
                    pid = _make_pid(u, cat)
                    if pid in seen_pids:
                        skipped += 1
                        continue
                    seen_pids.add(pid)
                    vec = self.encoder.encode(u)
                    slot_pos = self.mem_pos.graver_1shot(vec, vec, sign=+1.0, init_B=1.0)
                    rows_to_insert.append((pid, int(slot_pos), cat, verdict, u, r, p.name, now))
                    added += 1

        if rows_to_insert:
            self._conn.executemany(
                """
                INSERT OR REPLACE INTO pratique_entries
                    (pid, slot_pos, cat, verdict, user_text, reply_text, brule_mneg, score_mplus, source, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, 0, 1.0, ?, ?)
                """,
                rows_to_insert,
            )
            self._conn.commit()
            self._reload_ram()
        return {"added": added, "skipped": skipped, "total": len(self.entries)}

    # ------------------------------------------------------------------
    # RECHERCHE DOUBLE VERROU (HOPFIELD .MMAP + RECOUVREMENT RACINES + M-)
    # ------------------------------------------------------------------

    def chercher(self, question: str) -> Optional[Dict[str, Any]]:
        """Retourne le principe pratique le plus pertinent s'il franchit le double verrou strict."""
        if not self.entries or self.mem_pos.count == 0:
            return None
        q = (question or "").strip()
        q_rac = _racines_pratique(q)
        q_exact = {w for w in extract_content_tokens(q) if len(w) >= 3 and w not in _STOP_PRATIQUE}
        if not q_rac:
            return None

        # 1. Filtrage rapide par index inversé de racines (O(k) au lieu de tout scanner)
        cand_slots: Dict[int, int] = {}
        for r in q_rac:
            for sl in self._inv_index.get(r, ()):
                cand_slots[sl] = cand_slots.get(sl, 0) + 1
        if not cand_slots:
            return None

        # Garder les 64 meilleurs candidats lexicaux puis scorer par cosinus Hopfield .mmap
        top_cands = sorted(cand_slots.items(), key=lambda kv: -kv[1])[:64]
        qv = self.encoder.encode(q)

        # Répulsion M- éventuelle
        neg_pen = 0.0
        if self.mem_neg.count > 0:
            sims_n = self.mem_neg.keys[: self.mem_neg.count] @ qv
            if float(np.max(sims_n)) > 0.86:
                neg_pen = 0.5

        best_score = -1.0
        best_rec: Optional[Dict[str, Any]] = None
        best_meta: Dict[str, Any] = {}

        _NEG_VF = re.compile(
            r"(?:\bne\s+|\bn')[a-z']+\s+(?:pas|point|guere|jamais)\b|\b(?:guerissent|remplace|garde|peut|doit|utilise)\s+pas\b"
        )
        qa_norm = norm_ascii(q)
        has_neg_q = bool(_NEG_VF.search(qa_norm))

        for sl, _ in top_cands:
            rec = self.slot_to_entry.get(sl)
            if rec is None or sl >= self.mem_pos.count:
                continue
            # Garde de polarité sur les paires Vrai/Faux ou REFUTE (éviter de réfuter un énoncé inversé VRAI !)
            if rec["verdict"] == "REFUTE" or "VRAI" in str(rec["cat"]).upper():
                if has_neg_q != bool(_NEG_VF.search(norm_ascii(rec["user"]))):
                    continue
            sim_vec = float(np.dot(self.mem_pos.keys[sl], qv))
            shared_exact = q_exact & rec["mots_exacts"]
            shared_rac = q_rac & rec["racines"]

            # Recouvrement pondéré (exiger une vraie convergence sémantique + lexicale : 0 faux positif sur Zorblax!)
            denom = float(max(1, min(len(q_exact), len(rec["mots_exacts"]))))
            ov_exact = len(shared_exact) / denom
            ov_rac = len(shared_rac) / float(max(1, min(len(q_rac), len(rec["racines"]))))

            # Garde anti-hallucination : si la question contient un terme inconnu alphanumérique type "zorblax-999"
            # absent de l'entrée candidate, rejeter !
            weird_q = [w for w in q_exact if any(ch.isdigit() for ch in w) and any(ch.isalpha() for ch in w) and len(w) >= 5]
            if weird_q and not any(w in rec["mots_exacts"] for w in weird_q):
                continue

            # Double verrou strict (calibré après CRC32 déterministe) :
            passes = (
                (sim_vec >= 0.44 and len(shared_exact) >= 2 and ov_exact >= 0.40)
                or (sim_vec >= 0.56 and len(shared_rac) >= 2 and ov_rac >= 0.45)
                or (sim_vec >= 0.68 and len(shared_exact) >= 1 and ov_exact >= 0.45)
            )
            if not passes:
                continue

            score = 0.55 * sim_vec + 0.30 * ov_exact + 0.15 * ov_rac - neg_pen
            if score > best_score:
                best_score = score
                best_rec = rec
                best_meta = {
                    "sim_vec": round(sim_vec, 3),
                    "ov_exact": round(ov_exact, 3),
                    "shared": sorted(shared_exact)[:5],
                    "score": round(score, 3),
                }

        if best_rec is None or best_score < 0.45:
            return None

        return {
            "pid": best_rec["pid"],
            "cat": best_rec["cat"],
            "verdict": best_rec["verdict"],
            "matched_user": best_rec["user"],
            "reply": best_rec["reply"],
            "meta": best_meta,
        }
