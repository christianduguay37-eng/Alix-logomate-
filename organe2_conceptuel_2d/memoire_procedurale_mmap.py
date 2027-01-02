#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Niveau 3 — Mémoire Procédurale `.mmap` & Cartouches de Playbooks `OR` (`memoire_procedurale_mmap.py`).

100 % ZÉRO TOKEN · 0 GPU · APPRENTISSAGE 1-COUP · ZERO-COPY `.MMAP` + SQLITE B-TREE.

Contrairement au substrat déclaratif 2D (qui répond à « qu'est-ce que c'est / vrai ou faux »),
cette couche stocke du **savoir-faire procédural exécutable étape par étape** :
  `PRÉREQUIS -> ÉTAPE 1 -> ÉTAPE 2 -> CONTRÔLES / MESURES -> ARBRE SI... ALORS... -> INTERDITS M-`

Architecture :
  - `MemoireHopfieldMmap` (zero-copy `.mmap`, vecteur morpho-lexical 256-D normalisé)
  - SQLite WAL + index B-Tree `idx_proc_tokens` (recherche O(1) instantanée)
  - Isolation `OR` (scellée SHA-256, verrou `PROTEGE_OR`) vs `SEUIL`
  - Cartouches portables `.jsonl` dans `cartouches_playbooks_or/`
  - Apprentissage 1-coup `apprendre_procedure()` + parseur console `/apprendre_procedure`
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import pathlib
import re
import sqlite3
import sys
import time
from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import norm_ascii
from memoire_hopfield_mmap import MemoireHopfieldMmap
from mmap_conceptuel_2d import MorphoLexicalEncoder256, extract_content_tokens

PLAYBOOKS_OR_DIR = _HERE / "cartouches_playbooks_or"

_STOP_PROC = {
    "avec", "dans", "pour", "faire", "comment", "procedure", "playbook", "etape", "etapes",
    "marche", "suivre", "quoi", "quand", "quel", "quelle", "mais", "plus", "tout", "tous",
    "mon", "ma", "mes", "ton", "ta", "tes", "son", "sa", "ses", "une", "des", "les", "est",
    "sont", "pas", "que", "qui", "sur", "sous", "chez", "moi", "vous", "nous", "cela", "cette",
}


def _proc_tokens(texte: str) -> List[str]:
    return [t for t in extract_content_tokens(texte) if len(t) >= 3 and t not in _STOP_PROC]


def _make_pid(domaine: str, titre: str) -> str:
    h = hashlib.sha256(f"{norm_ascii(domaine)}|{norm_ascii(titre)}".encode("utf-8")).hexdigest()[:12]
    dom_c = re.sub(r"[^A-Z0-9]+", "_", norm_ascii(domaine).upper()).strip("_")[:14] or "PROC"
    return f"PROC_{dom_c}_{h}"


@dataclasses.dataclass
class ProcedureOperationnelle:
    pid: str
    titre: str
    domaine: str
    declencheurs: List[str]
    prerequis: List[str]
    etapes: List[str]
    verifications: List[str]
    branches_si_alors: List[str]
    interdits_mneg: List[str]
    tier: str = "OR"
    cartouche: str = "playbook_or"
    source: str = "PROFESSEUR_OR"

    def to_dict(self, canonical: bool = False) -> Dict[str, Any]:
        return {
            "pid": self.pid,
            "titre": self.titre,
            "domaine": self.domaine,
            "declencheurs": list(self.declencheurs),
            "prerequis": list(self.prerequis),
            "etapes": list(self.etapes),
            "verifications": list(self.verifications),
            "branches_si_alors": list(self.branches_si_alors),
            "interdits_mneg": list(self.interdits_mneg),
            "tier": self.tier,
            "cartouche": self.cartouche,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "ProcedureOperationnelle":
        dom = str(d.get("domaine") or "GENERAL").strip().upper()
        titre = str(d.get("titre") or "").strip()
        pid = str(d.get("pid") or _make_pid(dom, titre))
        return cls(
            pid=pid,
            titre=titre,
            domaine=dom,
            declencheurs=[str(x).strip() for x in (d.get("declencheurs") or []) if str(x).strip()],
            prerequis=[str(x).strip() for x in (d.get("prerequis") or []) if str(x).strip()],
            etapes=[str(x).strip() for x in (d.get("etapes") or []) if str(x).strip()],
            verifications=[str(x).strip() for x in (d.get("verifications") or []) if str(x).strip()],
            branches_si_alors=[str(x).strip() for x in (d.get("branches_si_alors") or []) if str(x).strip()],
            interdits_mneg=[str(x).strip() for x in (d.get("interdits_mneg") or []) if str(x).strip()],
            tier=str(d.get("tier") or "OR").upper(),
            cartouche=str(d.get("cartouche") or "playbook_or"),
            source=str(d.get("source") or "PROFESSEUR_OR"),
        )

    def format_execution(self) -> str:
        """Formule la procédure en prose opérationnelle, sans étiquette interne."""
        titre = (self.titre or "cette situation").strip().rstrip(".")
        lines = [f"Voici une marche à suivre : {titre}."]
        if self.prerequis:
            lines.append("Avant de commencer : " + " ; ".join(self.prerequis) + ".")
        if self.etapes:
            lines.append("Ensuite :")
            for i, et in enumerate(self.etapes, 1):
                clean_et = re.sub(r"^\d+[\.)]\s*", "", et).strip()
                lines.append(f"{i}. {clean_et}")
        if self.verifications:
            lines.append("Pour vérifier que c'est réglé :")
            for v in self.verifications:
                lines.append(f"- {v}")
        if self.branches_si_alors:
            lines.append("Selon le cas :")
            for b in self.branches_si_alors:
                lines.append(f"- {b}")
        if self.interdits_mneg:
            lines.append("À ne pas faire :")
            for m in self.interdits_mneg:
                lines.append(f"- {m}")
        return "\n".join(lines)


# Garde d'intention procédurale : ne déclenche JAMAIS sur une pure définition ou un test de mythe M-
_NON_PROC_RE = re.compile(
    r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|est-ce\s+(?:vrai|que)|vrai\s+ou\s+faux|"
    r"quelle?\s+est\s+la\s+difference|explique(?:-moi)?|qui\s+es-tu)\b",
    re.I,
)

_PROC_EXPLICIT_RE = re.compile(
    r"\b(procedure|playbook|checklist|marche\s+a\s+suivre|etapes?\s+pour|protocole|"
    r"comment\s+(?:me\s+|se\s+|te\s+|nous\s+|vous\s+)?(?:faire|reagir|gerer|depanner|degeler|recuperer|sauvegarder|contester|changer|sortir|travailler|mettre|brancher|nettoyer|reparer|verifier|"
    r"activer|acheter|preparer|retirer|migrer|publier|negocier|reecrire|cadrer|batir|isoler|enlever|rembourser|corriger|installer|presenter|bloquer|"
    r"donner|poser|dire|desamorcer|calmer|refuser|resoudre|regler|recadrer|communiquer|reprendre)|"
    r"que\s+faire|quoi\s+faire|plan\s+d'urgence|en\s+cas\s+de|"
    r"degat\s+d'eau|inondation\s+sous-sol|tuyau\s+gele|panne\s+(?:electrique|de\s+courant|wifi)|"
    r"char\s+(?:ne\s+)?part\s+pas|auto\s+(?:ne\s+)?demarre\s+pas|voiture\s+(?:ne\s+)?demarre\s+pas|survolter|booster|"
    r"pneu\s+creve|enlise|disque\s+(?:c\s+)?plein|pc\s+est\s+lent|ordinateur\s+lent|"
    r"odeur\s+de\s+gaz|monoxyde|detecteur\s+co|symptomes?\s+avc|coupure\s+profonde|hemorragie|"
    r"hameconnage|phishing|mot\s+de\s+passe\s+compromis|fraude\s+bancaire|compte\s+pirate|gel\s+de\s+credit|rdprm|"
    r"trousse\s+72|page\s+blanche|moisissure|hivernisation|"
    r"consignation\s+electrique|git\s+reflog|conflit\s+git|bug\s+python|debugger)\b",
    re.I,
)


def est_intention_procedurale(question: str) -> bool:
    qa = norm_ascii(question or "")
    if len(qa) < 6:
        return False
    if _NON_PROC_RE.search(qa):
        return False
    return bool(_PROC_EXPLICIT_RE.search(qa))


class MemoireProceduraleMmap:
    """Banque procédurale permanente 0-token (Zero-Copy `.mmap` + SQLite WAL + B-Tree)."""

    def __init__(self, store_dir: pathlib.Path | str, dim: int = 256, max_slots: int = 4096):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.dim = dim
        self.mmap_path = self.store_dir / "playbooks_mpos.mmap"
        self.db_path = self.store_dir / "playbooks.sqlite"

        self.encoder = MorphoLexicalEncoder256(dim=dim, seed=202677)
        self.mem = MemoireHopfieldMmap(self.mmap_path, dim=dim, max_slots=max_slots)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_db()

        self._procs_by_id: Dict[str, ProcedureOperationnelle] = {}
        self._slot_by_pid: Dict[str, int] = {}
        self._pid_by_slot: Dict[int, str] = {}
        self._load_index()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS procedures (
                pid TEXT PRIMARY KEY,
                titre TEXT NOT NULL,
                domaine TEXT NOT NULL,
                tier TEXT NOT NULL DEFAULT 'OR',
                cartouche TEXT NOT NULL DEFAULT 'playbook_or',
                slot_idx INTEGER NOT NULL DEFAULT -1,
                payload_json TEXT NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS idx_proc_tokens (
                token TEXT NOT NULL,
                pid TEXT NOT NULL,
                PRIMARY KEY (token, pid)
            );
            CREATE INDEX IF NOT EXISTS idx_ptok_token ON idx_proc_tokens(token);
            CREATE INDEX IF NOT EXISTS idx_proc_tier ON procedures(tier);
            """
        )
        self._conn.commit()

    def _load_index(self) -> None:
        self._procs_by_id.clear()
        self._slot_by_pid.clear()
        self._pid_by_slot.clear()
        for pid, slot_idx, payload_json in self._conn.execute(
            "SELECT pid, slot_idx, payload_json FROM procedures"
        ):
            proc = ProcedureOperationnelle.from_dict(json.loads(payload_json))
            self._procs_by_id[pid] = proc
            if int(slot_idx) >= 0:
                self._slot_by_pid[pid] = int(slot_idx)
                self._pid_by_slot[int(slot_idx)] = pid

    def close(self) -> None:
        try:
            self.mem.close()
        except Exception:
            pass
        try:
            self._conn.close()
        except Exception:
            pass

    def stats(self) -> Dict[str, Any]:
        par_dom: Dict[str, int] = {}
        par_tier: Dict[str, int] = {}
        for p in self._procs_by_id.values():
            par_dom[p.domaine] = par_dom.get(p.domaine, 0) + 1
            par_tier[p.tier] = par_tier.get(p.tier, 0) + 1
        return {
            "total_procedures": len(self._procs_by_id),
            "mmap_slots": int(self.mem.count),
            "par_tier": par_tier,
            "par_domaine": par_dom,
        }

    def lister(self) -> List[Dict[str, str]]:
        return sorted(
            [
                {"pid": p.pid, "domaine": p.domaine, "tier": p.tier, "cartouche": p.cartouche, "titre": p.titre}
                for p in self._procs_by_id.values()
            ],
            key=lambda x: (x["domaine"], x["titre"]),
        )

    def _vector_text(self, proc: ProcedureOperationnelle) -> str:
        return " ".join([proc.titre, proc.domaine] + proc.declencheurs + proc.etapes[:3])

    def graver_1shot(self, proc: ProcedureOperationnelle, force_or: bool = False) -> Dict[str, Any]:
        """Grave ou met à jour une procédure en 1 coup dans `.mmap` + SQLite B-Tree (avec verrou OR)."""
        existing = self._procs_by_id.get(proc.pid)
        if existing is not None and existing.tier == "OR" and proc.tier != "OR" and not force_or:
            return {"status": "PROTEGE_OR", "pid": proc.pid}

        vec = self.encoder.encode(self._vector_text(proc))
        now = time.time()

        if proc.pid in self._slot_by_pid:
            slot_idx = self._slot_by_pid[proc.pid]
            if 0 <= slot_idx < self.mem.count:
                self.mem.keys[slot_idx] = vec
                self.mem.vals[slot_idx] = vec
                self.mem.strengths[slot_idx] = min(4.0, float(self.mem.strengths[slot_idx]) + 0.1)
                self.mem._flush_slot(slot_idx)
            status = "MIS_A_JOUR"
        else:
            init_b = 4.0 if proc.tier == "OR" else 1.0
            slot_idx = int(self.mem.graver_1shot(vec, vec, sign=+1.0, init_B=init_b))
            self._slot_by_pid[proc.pid] = slot_idx
            self._pid_by_slot[slot_idx] = proc.pid
            status = "GRAVE_NOUVEAU"

        payload_s = json.dumps(proc.to_dict(), ensure_ascii=False)
        self._conn.execute(
            """
            INSERT INTO procedures (pid, titre, domaine, tier, cartouche, slot_idx, payload_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(pid) DO UPDATE SET
                titre=excluded.titre, domaine=excluded.domaine, tier=excluded.tier,
                cartouche=excluded.cartouche, slot_idx=excluded.slot_idx,
                payload_json=excluded.payload_json, updated_at=excluded.updated_at
            """,
            (proc.pid, proc.titre, proc.domaine, proc.tier, proc.cartouche, slot_idx, payload_s, now, now),
        )
        # Index B-Tree des tokens de titre + déclencheurs
        self._conn.execute("DELETE FROM idx_proc_tokens WHERE pid=?", (proc.pid,))
        toks = set(_proc_tokens(proc.titre + " " + " ".join(proc.declencheurs)))
        self._conn.executemany(
            "INSERT OR IGNORE INTO idx_proc_tokens (token, pid) VALUES (?, ?)",
            [(t, proc.pid) for t in toks],
        )
        self._conn.commit()
        self._procs_by_id[proc.pid] = proc
        return {"status": status, "pid": proc.pid, "slot_idx": slot_idx, "tier": proc.tier}

    def apprendre_procedure(
        self,
        titre: str,
        etapes: List[str],
        declencheurs: Optional[List[str]] = None,
        domaine: str = "CUSTOM_CHRISTIAN",
        prerequis: Optional[List[str]] = None,
        verifications: Optional[List[str]] = None,
        branches_si_alors: Optional[List[str]] = None,
        interdits_mneg: Optional[List[str]] = None,
        tier: str = "OR",
        cartouche: str = "procedures_christian",
        source: str = "CHRISTIAN_DIRECT",
    ) -> Dict[str, Any]:
        """API 1-coup simple pour que Christian enseigne ses propres routines opérationnelles."""
        t_clean = (titre or "").strip()
        et_clean = [e.strip() for e in etapes if e and e.strip()]
        if not t_clean or not et_clean:
            return {"status": "ERREUR", "motif": "Titre et au moins une étape requis."}
        decls = list(declencheurs or [t_clean])
        if t_clean not in decls:
            decls.insert(0, t_clean)
        proc = ProcedureOperationnelle(
            pid=_make_pid(domaine, t_clean),
            titre=t_clean,
            domaine=domaine.strip().upper(),
            declencheurs=decls,
            prerequis=list(prerequis or []),
            etapes=et_clean,
            verifications=list(verifications or []),
            branches_si_alors=list(branches_si_alors or []),
            interdits_mneg=list(interdits_mneg or []),
            tier=tier.upper(),
            cartouche=cartouche,
            source=source,
        )
        return self.graver_1shot(proc, force_or=(tier.upper() == "OR"))

    def chercher(self, question: str, force_mode: bool = False) -> Optional[Dict[str, Any]]:
        """Trouve la procédure opérationnelle exacte pour une situation / demande de marche à suivre."""
        if not self._procs_by_id:
            return None
        if not force_mode and not est_intention_procedurale(question):
            return None

        qa = norm_ascii(question)
        q_toks = _proc_tokens(question)
        q_set = set(q_toks)
        if not q_set:
            return None

        # 1. Candidats B-Tree O(1) + sonde vectorielle `.mmap`
        cand_counts: Dict[str, int] = {}
        placeholders = ",".join("?" for _ in q_set)
        for (pid,) in self._conn.execute(
            f"SELECT pid FROM idx_proc_tokens WHERE token IN ({placeholders})",
            tuple(q_set),
        ):
            cand_counts[pid] = cand_counts.get(pid, 0) + 1

        q_vec = self.encoder.encode(question)
        mmap_scores: Dict[str, float] = {}
        if self.mem.count > 0:
            sims = self.mem.keys[: self.mem.count] @ q_vec
            k_top = min(10, self.mem.count)
            top_idx = np.argsort(-sims)[:k_top]
            for slot_idx in top_idx:
                pid = self._pid_by_slot.get(int(slot_idx))
                if pid:
                    mmap_scores[pid] = float(sims[int(slot_idx)])

        cands = set(cand_counts.keys()) | set(mmap_scores.keys())
        best_score = 0.0
        best_proc: Optional[ProcedureOperationnelle] = None

        for pid in cands:
            proc = self._procs_by_id.get(pid)
            if proc is None:
                continue

            # Bonus exact sur phrase déclencheuse contenue dans la question
            trig_exact = 0.0
            for tr in proc.declencheurs:
                tn = norm_ascii(tr)
                if len(tn) >= 5 and tn in qa:
                    trig_exact = max(trig_exact, 0.72)

            # Chevauchement lexical sur titre + déclencheurs
            p_toks = set(_proc_tokens(proc.titre + " " + " ".join(proc.declencheurs)))
            inter = q_set & p_toks
            # Tolérance préfixe 5 car. (ex. "degeler" / "degel", "surchauffe" / "surchauffer")
            fuzzy = 0
            for qt in (q_set - inter):
                if len(qt) >= 5 and any(pt.startswith(qt[:5]) or qt.startswith(pt[:5]) for pt in p_toks if len(pt) >= 5):
                    fuzzy += 1
            eff_hits = len(inter) + 0.7 * fuzzy
            if eff_hits == 0 and trig_exact == 0.0:
                continue

            prec = eff_hits / max(1.0, len(q_set))
            cov = eff_hits / max(1.0, min(6.0, len(p_toks)))
            v_sim = mmap_scores.get(pid, 0.0)
            or_bonus = 0.08 if proc.tier == "OR" else 0.0

            score = trig_exact + 0.42 * cov + 0.25 * prec + 0.28 * max(0.0, v_sim) + or_bonus
            if score > best_score:
                best_score = score
                best_proc = proc

        # Seuil exigeant pour éviter tout faux positif sur des sujets absents
        if best_proc is None or best_score < 0.48:
            return None

        return {
            "pid": best_proc.pid,
            "score": round(best_score, 3),
            "procedure": best_proc,
            "texte_execution": best_proc.format_execution(),
        }

    # ------------------------------------------------------------------
    # EXPORT / IMPORT CARTOUCHES PORTABLES `.JSONL` SCELLÉES SHA-256
    # ------------------------------------------------------------------

    def exporter_cartouche_jsonl(self, nom_cartouche: str, out_dir: pathlib.Path = PLAYBOOKS_OR_DIR) -> Dict[str, Any]:
        out_dir.mkdir(parents=True, exist_ok=True)
        procs = sorted(
            [p for p in self._procs_by_id.values() if p.cartouche == nom_cartouche],
            key=lambda x: x.pid,
        )
        out_path = out_dir / f"{nom_cartouche}.jsonl"
        lines = [json.dumps(p.to_dict(canonical=True), ensure_ascii=False, sort_keys=True) for p in procs]
        blob = ("\n".join(lines) + "\n") if lines else ""
        out_path.write_text(blob, encoding="utf-8")
        digest = hashlib.sha256(blob.encode("utf-8")).hexdigest()
        return {"cartouche": nom_cartouche, "path": str(out_path), "nb_procedures": len(procs), "sha256": digest}

    def importer_cartouches_dossier(self, in_dir: pathlib.Path = PLAYBOOKS_OR_DIR) -> Dict[str, Any]:
        if not in_dir.exists():
            return {"cartouches": 0, "procedures_installees": 0}
        nb_c = 0
        nb_p = 0
        for p_file in sorted(in_dir.glob("*.jsonl")):
            nb_c += 1
            for line in p_file.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line:
                    continue
                proc = ProcedureOperationnelle.from_dict(json.loads(line))
                self.graver_1shot(proc, force_or=(proc.tier == "OR"))
                nb_p += 1
        return {"cartouches": nb_c, "procedures_installees": nb_p}


def parser_commande_apprendre_procedure(ligne: str) -> Optional[Dict[str, Any]]:
    """Parse `/apprendre_procedure Titre :: Etape 1 | Etape 2 | Etape 3 [:: INTERDIT: ...]`."""
    parts = [p.strip() for p in ligne.split("::")]
    if len(parts) < 2 or not parts[0] or not parts[1]:
        return None
    titre = parts[0]
    etapes = [e.strip() for e in parts[1].split("|") if e.strip()]
    if not etapes:
        return None
    verifs: List[str] = []
    interdits: List[str] = []
    decls: List[str] = [titre]
    for extra in parts[2:]:
        low = norm_ascii(extra)
        if low.startswith(("interdit:", "m-:", "jamais:")):
            val = extra.split(":", 1)[1].strip()
            interdits.extend(x.strip() for x in val.split("|") if x.strip())
        elif low.startswith(("verif:", "controle:", "mesure:")):
            val = extra.split(":", 1)[1].strip()
            verifs.extend(x.strip() for x in val.split("|") if x.strip())
        elif low.startswith(("mots:", "declencheurs:", "tags:")):
            val = extra.split(":", 1)[1].strip()
            decls.extend(x.strip() for x in val.split("|") if x.strip())
        else:
            verifs.append(extra)
    return {
        "titre": titre,
        "etapes": etapes,
        "declencheurs": decls,
        "verifications": verifs,
        "interdits_mneg": interdits,
    }
