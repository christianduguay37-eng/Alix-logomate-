#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mémoire Propre d'Alix — Épisodique, Relationnelle & Journal de Soi (100 % isolée des 5M fiches).

100 % 0-TOKEN · 100 % LOCALE SUR C: (SQLite WAL dans `memoire_identite/memoire_propre.sqlite`).

Loi d'isolation stricte :
  - La bibliothèque encyclopédique (`memoire/`, 5 000 949 fiches `.mmap`) contient ce qu'Alix sait
    sur le MONDE (faits objectifs, sciences, histoire, définitions).
  - Cette mémoire propre (`memoire_identite/memoire_propre.sqlite`) contient UNIQUEMENT ce qui
    appartient à l'IDENTITÉ et à l'HISTOIRE vécue d'Alix avec Christian :
      1. `souvenirs_episodiques` : journal des discussions passées (persistant entre redémarrages).
      2. `reperes_personnels`    : projets, préférences, règles et repères confiés volontairement
                                   par Christian (100 % transparents, éditables et supprimables).
      3. `journal_de_soi`        : réflexions propres d'Alix, constats, angles morts reconnus,
                                   questions qui l'intriguent.
      4. `sessions_log`          : suivi des sessions pour la continuité dans le temps.
"""

from __future__ import annotations

import datetime
import hashlib
import pathlib
import re
import sqlite3
import sys
import time
from typing import Any, Dict, List, Optional

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import norm_ascii

DEFAULT_IDENTITE_DIR = _ORGANE2 / "memoire_identite"

_STOP_MEM = frozenset({
    "le", "la", "les", "un", "une", "des", "du", "de", "et", "ou", "en", "au", "aux", "est",
    "sont", "que", "qui", "quoi", "quel", "quelle", "dans", "pour", "avec", "sans", "sur",
    "par", "plus", "moins", "pas", "tout", "tous", "toi", "moi", "mon", "ton", "son", "mes",
    "tes", "ses", "notre", "votre", "nous", "vous", "ils", "elles", "mais", "donc", "alors",
    "comme", "aussi", "tres", "bien", "fait", "faire", "etre", "avoir", "dire", "parler",
    "jaser", "discuter", "alix", "christian", "hier", "tantot", "avant", "recent", "recemment",
})


def _extraire_mots_cles(texte: str, limit: int = 8) -> str:
    toks = [w for w in re.findall(r"[a-z0-9]{3,}", norm_ascii(texte or "")) if w not in _STOP_MEM]
    uniq = list(dict.fromkeys(toks))
    return " ".join(uniq[:limit])


def _fmt_date_courte(ts: float) -> str:
    dt = datetime.datetime.fromtimestamp(ts)
    now = datetime.datetime.now()
    if dt.date() == now.date():
        return f"aujourd'hui à {dt.strftime('%H:%M')}"
    if (now.date() - dt.date()).days == 1:
        return f"hier à {dt.strftime('%H:%M')}"
    return dt.strftime("%Y-%m-%d %H:%M")


class MemoirePropreAlix:
    """Mémoire autobiographique, épisodique et relationnelle d'Alix, totalement séparée des 5M fiches."""

    def __init__(self, store_dir: Optional[pathlib.Path | str] = None) -> None:
        self.store_dir = pathlib.Path(store_dir) if store_dir is not None else DEFAULT_IDENTITE_DIR
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.store_dir / "memoire_propre.sqlite"
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_schema()
        self.session_id = self._demarrer_session()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions_log (
                session_id TEXT PRIMARY KEY,
                started_at REAL NOT NULL,
                nb_tours INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS souvenirs_episodiques (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                session_id TEXT NOT NULL,
                question TEXT NOT NULL,
                reponse_resume TEXT NOT NULL,
                organe TEXT NOT NULL,
                statut TEXT NOT NULL,
                theme TEXT NOT NULL DEFAULT '',
                concept TEXT NOT NULL DEFAULT '',
                score_eval INTEGER NOT NULL DEFAULT -1,
                mots_cles TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS reperes_personnels (
                repere_id TEXT PRIMARY KEY,
                ts REAL NOT NULL,
                categorie TEXT NOT NULL DEFAULT 'REPERE',
                contenu TEXT NOT NULL,
                mots_cles TEXT NOT NULL DEFAULT '',
                source TEXT NOT NULL DEFAULT 'DIALOGUE',
                actif INTEGER NOT NULL DEFAULT 1
            );
            CREATE TABLE IF NOT EXISTS journal_de_soi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                categorie TEXT NOT NULL DEFAULT 'REFLEXION',
                contenu TEXT NOT NULL,
                mots_cles TEXT NOT NULL DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_ep_ts ON souvenirs_episodiques(ts DESC);
            CREATE INDEX IF NOT EXISTS idx_rep_actif ON reperes_personnels(actif, ts DESC);
            CREATE INDEX IF NOT EXISTS idx_jds_ts ON journal_de_soi(ts DESC);
            """
        )
        self._conn.commit()

    def _demarrer_session(self) -> str:
        now = time.time()
        sid = "S_" + datetime.datetime.fromtimestamp(now).strftime("%Y%m%d_%H%M%S") + "_" + hashlib.sha1(str(now).encode()).hexdigest()[:4]
        self._conn.execute("INSERT OR IGNORE INTO sessions_log(session_id, started_at, nb_tours) VALUES (?, ?, 0)", (sid, now))
        self._conn.commit()
        return sid

    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # 1. MÉMOIRE ÉPISODIQUE (CONTINUITÉ DES CONVERSATIONS)
    # ------------------------------------------------------------------

    def enregistrer_episode(
        self,
        question: str,
        reponse: str,
        organe: str,
        statut: str,
        concept: str = "",
        score_eval: int = -1,
        theme: str = "",
    ) -> int:
        q = (question or "").strip()
        r = (reponse or "").strip()
        if not q:
            return -1
        resume = r[:260] + ("…" if len(r) > 260 else "")
        mk = _extraire_mots_cles(f"{q} {concept} {theme}")
        th = theme or concept or (organe.split("/")[0] if organe else "conversation")
        now = time.time()
        cur = self._conn.execute(
            """
            INSERT INTO souvenirs_episodiques
                (ts, session_id, question, reponse_resume, organe, statut, theme, concept, score_eval, mots_cles)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (now, self.session_id, q[:400], resume, organe[:120], statut[:40], th[:120], (concept or "")[:120], int(score_eval), mk),
        )
        self._conn.execute("UPDATE sessions_log SET nb_tours = nb_tours + 1 WHERE session_id = ?", (self.session_id,))
        self._conn.commit()
        return int(cur.lastrowid or 0)

    def derniers_episodes(self, limit: int = 8) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT id, ts, session_id, question, reponse_resume, organe, statut, theme, concept, score_eval
            FROM souvenirs_episodiques
            ORDER BY id DESC LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        out: List[Dict[str, Any]] = []
        for row in rows:
            out.append({
                "id": row[0],
                "ts": row[1],
                "date_lisible": _fmt_date_courte(row[1]),
                "session_id": row[2],
                "question": row[3],
                "reponse_resume": row[4],
                "organe": row[5],
                "statut": row[6],
                "theme": row[7],
                "concept": row[8],
                "score_eval": row[9],
            })
        return out

    def dernier_episode(self) -> Optional[Dict[str, Any]]:
        eps = self.derniers_episodes(1)
        return eps[0] if eps else None

    # ------------------------------------------------------------------
    # 2. REPÈRES PERSONNELS & PROJETS (TRANSPARENTS · S(t) > 0)
    # ------------------------------------------------------------------

    def retenir_repere(
        self,
        contenu: str,
        categorie: str = "REPERE",
        source: str = "DIALOGUE",
    ) -> Dict[str, Any]:
        txt = re.sub(r"\s+", " ", (contenu or "").strip()).strip(" .")
        if len(txt) < 3:
            raise ValueError("Contenu de repère trop court.")
        cat = (categorie or "REPERE").strip().upper()
        if cat not in ("PROJET", "PREFERENCE", "REPERE", "REGLE"):
            cat = "REPERE"
        norm_key = norm_ascii(txt)
        rid = "REP_" + hashlib.sha1(f"{cat}|{norm_key}".encode("utf-8")).hexdigest()[:10].upper()
        now = time.time()
        mk = _extraire_mots_cles(txt, limit=10)
        self._conn.execute(
            """
            INSERT INTO reperes_personnels (repere_id, ts, categorie, contenu, mots_cles, source, actif)
            VALUES (?, ?, ?, ?, ?, ?, 1)
            ON CONFLICT(repere_id) DO UPDATE SET
                ts = excluded.ts,
                contenu = excluded.contenu,
                mots_cles = excluded.mots_cles,
                source = excluded.source,
                actif = 1
            """,
            (rid, now, cat, txt[:400], mk, source),
        )
        self._conn.commit()
        return {
            "repere_id": rid,
            "categorie": cat,
            "contenu": txt[:400],
            "date_lisible": _fmt_date_courte(now),
            "source": source,
        }

    def lister_reperes(self, limit: int = 30) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT repere_id, ts, categorie, contenu, source
            FROM reperes_personnels
            WHERE actif = 1
            ORDER BY ts DESC LIMIT ?
            """,
            (int(limit),),
        ).fetchall()
        return [
            {
                "repere_id": r[0],
                "ts": r[1],
                "date_lisible": _fmt_date_courte(r[1]),
                "categorie": r[2],
                "contenu": r[3],
                "source": r[4],
            }
            for r in rows
        ]

    def supprimer_repere(self, repere_id: str) -> bool:
        cur = self._conn.execute("UPDATE reperes_personnels SET actif = 0 WHERE repere_id = ?", (repere_id,))
        self._conn.commit()
        return cur.rowcount > 0

    def oublier_repere_par_texte(self, motif: str) -> List[Dict[str, Any]]:
        m_norm = norm_ascii(motif)
        m_toks = [w for w in re.findall(r"[a-z0-9]{3,}", m_norm) if w not in _STOP_MEM]
        supprimes: List[Dict[str, Any]] = []
        for rep in self.lister_reperes(100):
            cn = norm_ascii(rep["contenu"])
            if (m_norm and m_norm in cn) or (m_toks and all(t in cn for t in m_toks[:2])):
                if self.supprimer_repere(rep["repere_id"]):
                    supprimes.append(rep)
        return supprimes

    # ------------------------------------------------------------------
    # 3. JOURNAL DE SOI D'ALIX (RÉFLEXIONS & QUESTIONS OUVERTES)
    # ------------------------------------------------------------------

    def noter_reflexion_soi(self, contenu: str, categorie: str = "REFLEXION") -> int:
        txt = re.sub(r"\s+", " ", (contenu or "").strip())
        if len(txt) < 6:
            return -1
        cat = (categorie or "REFLEXION").strip().upper()
        # Éviter les doublons exacts récents
        last = self._conn.execute(
            "SELECT contenu FROM journal_de_soi ORDER BY id DESC LIMIT 5"
        ).fetchall()
        if any(norm_ascii(r[0]) == norm_ascii(txt) for r in last):
            return 0
        cur = self._conn.execute(
            "INSERT INTO journal_de_soi (ts, categorie, contenu, mots_cles) VALUES (?, ?, ?, ?)",
            (time.time(), cat[:32], txt[:400], _extraire_mots_cles(txt)),
        )
        self._conn.commit()
        return int(cur.lastrowid or 0)

    def lister_journal_soi(self, limit: int = 12) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, ts, categorie, contenu FROM journal_de_soi ORDER BY id DESC LIMIT ?",
            (int(limit),),
        ).fetchall()
        return [
            {
                "id": r[0],
                "ts": r[1],
                "date_lisible": _fmt_date_courte(r[1]),
                "categorie": r[2],
                "contenu": r[3],
            }
            for r in rows
        ]

    # ------------------------------------------------------------------
    # 4. RECHERCHE DANS LA MÉMOIRE PROPRE (JAMAIS MÉLANGÉE AUX 5M FICHES)
    # ------------------------------------------------------------------

    def chercher_souvenirs(self, requete: str, limit: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        toks = [w for w in re.findall(r"[a-z0-9]{3,}", norm_ascii(requete or "")) if w not in _STOP_MEM]
        reperes_hits: List[Dict[str, Any]] = []
        ep_hits: List[Dict[str, Any]] = []
        soi_hits: List[Dict[str, Any]] = []

        if not toks:
            return {
                "reperes": self.lister_reperes(limit),
                "episodes": self.derniers_episodes(limit),
                "journal_soi": self.lister_journal_soi(limit),
            }

        for rep in self.lister_reperes(80):
            hay = norm_ascii(rep["contenu"] + " " + rep["categorie"])
            sc = sum(1 for t in toks if t in hay)
            if sc > 0:
                reperes_hits.append({**rep, "_score": sc})
        reperes_hits.sort(key=lambda x: (-x["_score"], -x["ts"]))

        for ep in self.derniers_episodes(80):
            hay = norm_ascii(ep["question"] + " " + ep["reponse_resume"] + " " + ep["concept"])
            sc = sum(1 for t in toks if t in hay)
            if sc > 0:
                ep_hits.append({**ep, "_score": sc})
        ep_hits.sort(key=lambda x: (-x["_score"], -x["ts"]))

        for js in self.lister_journal_soi(40):
            hay = norm_ascii(js["contenu"] + " " + js["categorie"])
            sc = sum(1 for t in toks if t in hay)
            if sc > 0:
                soi_hits.append({**js, "_score": sc})
        soi_hits.sort(key=lambda x: (-x["_score"], -x["ts"]))

        return {
            "reperes": reperes_hits[:limit],
            "episodes": ep_hits[:limit],
            "journal_soi": soi_hits[:limit],
        }

    def stats(self) -> Dict[str, int]:
        n_ep = int(self._conn.execute("SELECT COUNT(*) FROM souvenirs_episodiques").fetchone()[0])
        n_rep = int(self._conn.execute("SELECT COUNT(*) FROM reperes_personnels WHERE actif = 1").fetchone()[0])
        n_soi = int(self._conn.execute("SELECT COUNT(*) FROM journal_de_soi").fetchone()[0])
        n_sess = int(self._conn.execute("SELECT COUNT(*) FROM sessions_log").fetchone()[0])
        return {
            "episodes": n_ep,
            "reperes_actifs": n_rep,
            "reflexions_soi": n_soi,
            "sessions": n_sess,
        }
