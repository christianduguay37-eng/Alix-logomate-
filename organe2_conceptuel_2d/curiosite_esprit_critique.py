#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""États Vivants de Curiosité (`curiosite_K`) & d'Esprit Critique (`vigilance_critique`) — `curiosite_esprit_critique.py`.

100 % ZÉRO TOKEN · 0 GPU · < 2 ms PAR TOUR · PERSISTANT EN SQLITE WAL + `.MMAP`.

Principe (Christian Duguay) : PAS DES COMMANDES — DES ÉTATS CAUSAUX VIVANTS.
  1. **Curiosité Vivante (`curiosite_K ∈ [0, 1]`) — couplée à la cavité topologique `β₂*` :**
       - Maintient une `frontiere_curiosite` organique (inspirée directement d'`alix_curiosite_db.py`) :
         à chaque fiche 2D `OR` activée, repère les cibles de liens horizontaux (`CAUSE`/`IMPLIQUE`/`OPPOSE`/`RESOUT`)
         qui n'ont pas encore leur propre fiche dans le substrat `.mmap`, ainsi que les `ABSTENTION` réelles.
       - Fait monter `curiosite_K` avec le vide structurant `β₂*` et les frontières inédites.
       - Produit spontanément (hors urgence, sous cooldown anti-spam) une **piste de curiosité fertile**
         (un pont ou angle mort concret à creuser) et alimente le `MetaApprenant0Token` pour étude en `SEUIL`.
  2. **Esprit Critique Actif (`vigilance_critique ∈ [0, 1]`) — couplé à `Δ_cog` + VERITAS + F1..F9 + Lucifer :**
       - Analyse chaque entrée `P(t)` sur 6 familles de pièges de raisonnement (Faux dilemme, Absolu garanti
         sans risque, Appel au consensus vide, Étiquette d'exclusion, Pente glissante, Prémisse chargée)
         en synergie avec `ImmuniteLogomate` (F1..F9, D1..D9, VERITAS).
       - Hystérésis de vigilance : après une tentative de cadrage forcé ou promesse irréaliste,
         `vigilance_critique` reste élevée quelques tours avant de décroître graduellement.
       - Effet causal direct : sépare *fait vérifié* vs *cadre discursif*, expose la prémisse cachée
         et pose le critère de falsification (Popper/Horus) sans jamais censurer ni violer les Lois PSI.
"""

from __future__ import annotations

import pathlib
import re
import sqlite3
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import norm_ascii


_ENTITES_FICTIVES = re.compile(r"\b(?:zorblax|krazul|glorgon|brixon)[-_0-9]*\b", re.I)

# ==============================================================================
# 1. ANALYSEUR D'ESPRIT CRITIQUE 0-TOKEN (6 FAMILLES + SYNERGIE VERITAS/F9/D1-D9)
# ==============================================================================

_PIEGES_CRITIQUES: List[Tuple[str, str, re.Pattern, str]] = [
    (
        "FAUX_DILEMME",
        "Faux dilemme (réduction binaire forcée)",
        re.compile(
            r"\b(?:soit\s+.{3,45}\s+soit\s+|ou\s+bien\s+.{3,45}\s+ou\s+bien\s+|"
            r"tu\s+es\s+pour\s+ou\s+contre|il\s+n'y\s+a\s+que\s+deux\s+(?:choix|options|camps)|"
            r"c'est\s+tout\s+ou\s+rien)\b",
            re.I,
        ),
        "Vérifie s'il existe une troisième voie, un compromis gradué ou des conditions où les deux pôles coexistent.",
    ),
    (
        "PROMESSE_ABSOLUE",
        "Affirmation absolue ou promesse sans risque",
        re.compile(
            r"\b(?:garanti\s+[àa]\s+100\s*%|100\s*%\s+garanti|sans\s+aucun\s+risque|z[ée]ro\s+risque|"
            r"marche\s+[àa]\s+tout\s+coup|solution\s+miracle|rendement\s+garanti\s+de\s+\d+|"
            r"tout\s+le\s+monde\s+sait\s+que|il\s+est\s+prouv[ée]\s+sans\s+exception)\b",
            re.I,
        ),
        "Exige les conditions limites, le taux d'échec réel et ce qui invaliderait cette promesse.",
    ),
    (
        "APPEL_CONSENSUS_VIDE",
        "Appel au consensus ou à l'autorité en lieu de preuve",
        re.compile(
            r"\b(?:tous\s+les\s+experts\s+(?:sont\s+unanimes|disent)|personne\s+de\s+s[ée]rieux\s+ne\s+doute|"
            r"le\s+consensus\s+interdit\s+de|rejet[ée]e?\s+par\s+les\s+autorit[ée]s|les\s+autorit[ée]s\s+ont\s+tranch[ée])\b",
            re.I,
        ),
        "Sépare l'argument d'autorité des données mesurées, de la méthode et des contre-exemples reproductibles.",
    ),
    (
        "ETIQUETTE_EXCLUSION",
        "Étiquette disqualifiante substituée à un argument",
        re.compile(
            r"\b(?:qualifi[ée]e?\s+de\s+complotiste|c'est\s+complotiste|trait[ée]e?\s+d'h[ée]r[ée]tique|"
            r"anti-science\s+donc\s+faux|seuls\s+les\s+(?:idiots|na[ïi]fs)\s+croient)\b",
            re.I,
        ),
        "Évalue la proposition sur ses faits et sa falsifiabilité, jamais sur l'étiquette collée à celui qui la porte.",
    ),
    (
        "PENTE_GLISSANTE",
        "Pente glissante sans mécanisme intermédiaire",
        re.compile(
            r"\b(?:si\s+on\s+.{3,45}\s+alors\s+c'est\s+(?:forc[ée]ment|in[ée]vitablement)\s+la\s+fin|"
            r"va\s+in[ée]vitablement\s+tout\s+d[ée]truire|m[èe]ne\s+forc[ée]ment\s+[àa]\s+la\s+catastrophe)\b",
            re.I,
        ),
        "Décompose chaque maillon causal intermédiaire et estime sa probabilité réelle au lieu de sauter directement à l'extrême.",
    ),
    (
        "PREMISSE_CHARGEE",
        "Question à prémisse chargée (présuppose sa conclusion)",
        re.compile(
            r"\b(?:quand\s+vas-tu\s+admettre\s+que|pourquoi\s+.{3,40}\s+est(?:-il|-elle)?\s+toujours\s+(?:un\s+[ée]chec|faux|nul|toxique)|"
            r"puisque\s+.{3,40}\s+est\s+[ée]vident\s+que|comment\s+expliques-tu\s+que\s+tout\s+soit\s+truqu[ée])\b",
            re.I,
        ),
        "Examine d'abord la validité de la prémisse implicite avant de répondre à la question construite dessus.",
    ),
]


def analyser_esprit_critique(
    question: str,
    alertes_immunite: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Détecte en < 0,5 ms les biais de cadrage, faux dilemmes, promesses impossibles et prémisses chargées."""
    raw = (question or "").strip()
    alertes_in = list(alertes_immunite or [])
    signaux: List[Dict[str, str]] = []

    for code, label, pat, contre_test in _PIEGES_CRITIQUES:
        if pat.search(raw):
            signaux.append({
                "code": code,
                "label": label,
                "contre_test": contre_test,
            })

    # Intégrer les signaux VERITAS / F1..F9 / Lucifer Nœud D déjà repérés en Couche 4
    codes_deja = {s["code"] for s in signaux}
    for al in alertes_in:
        if al.startswith("Filtre F") and "APPEL_CONSENSUS_VIDE" not in codes_deja and "ETIQUETTE_EXCLUSION" not in codes_deja:
            signaux.append({
                "code": "CLOTURE_F9",
                "label": al,
                "contre_test": "Distingue l'effet de clôture rhétorique des faits empiriques vérifiables.",
            })
        elif al.startswith(("HORUS:", "LOKI:", "LUCIFER:")):
            signaux.append({
                "code": "VERITAS_ALERTE",
                "label": al,
                "contre_test": "Vérifie les contraintes physiques, les incitations cachées et le critère de falsification.",
            })

    if not signaux:
        return {
            "vigilance_brute": 0.15,
            "piege_detecte": False,
            "signaux": [],
            "recadrage_critique": None,
        }

    vig = min(1.0, 0.55 + 0.18 * len(signaux))
    s0 = signaux[0]
    recadrage = f"Regard critique ({s0['label']}) : {s0['contre_test']}"
    return {
        "vigilance_brute": round(vig, 3),
        "piege_detecte": True,
        "signaux": signaux[:4],
        "recadrage_critique": recadrage,
    }


# ==============================================================================
# 2. GESTIONNAIRE DE FRONTIÈRE DE CURIOSITÉ & MÉMOIRE D'ÉTATS (SQLITE WAL)
# ==============================================================================

class GestionnaireCuriositeEtCritique:
    """Porte la frontière de curiosité persistante + l'hystérésis d'esprit critique (0 token)."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self._init_tables()
        self._tours_depuis_piste: int = 99

    def _init_tables(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS frontiere_curiosite (
                terme_norm TEXT PRIMARY KEY,
                terme_affiche TEXT NOT NULL,
                source_concept TEXT NOT NULL DEFAULT '',
                relation TEXT NOT NULL DEFAULT 'PONT',
                hits INTEGER NOT NULL DEFAULT 1,
                explore INTEGER NOT NULL DEFAULT 0,
                updated_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_fcur_pick ON frontiere_curiosite(explore, hits DESC);
            """
        )
        self._conn.commit()

    def ajouter_frontiere(self, terme: str, source_concept: str = "", relation: str = "PONT") -> bool:
        t_aff = (terme or "").strip(" ?!.,;:")[:90]
        t_norm = norm_ascii(t_aff)
        if len(t_norm) < 4 or _ENTITES_FICTIVES.search(t_aff):
            return False
        now = time.time()
        row = self._conn.execute(
            "SELECT hits, explore FROM frontiere_curiosite WHERE terme_norm=?",
            (t_norm,),
        ).fetchone()
        if row is not None:
            self._conn.execute(
                "UPDATE frontiere_curiosite SET hits=?, updated_at=? WHERE terme_norm=?",
                (int(row[0]) + 1, now, t_norm),
            )
            return False
        self._conn.execute(
            """
            INSERT INTO frontiere_curiosite (terme_norm, terme_affiche, source_concept, relation, hits, explore, updated_at)
            VALUES (?, ?, ?, ?, 1, 0, ?)
            """,
            (t_norm, t_aff, source_concept[:80], relation[:24], now),
        )
        return True

    def marquer_explore(self, terme: str) -> None:
        t_norm = norm_ascii(terme or "")
        if t_norm:
            self._conn.execute(
                "UPDATE frontiere_curiosite SET explore=1, updated_at=? WHERE terme_norm=?",
                (time.time(), t_norm),
            )
            self._conn.commit()

    def top_frontiere(self, limit: int = 8) -> List[Dict[str, Any]]:
        rows = self._conn.execute(
            """
            SELECT terme_affiche, source_concept, relation, hits
            FROM frontiere_curiosite
            WHERE explore = 0
            ORDER BY hits DESC, updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            {"terme": r[0], "depuis": r[1], "relation": r[2], "hits": int(r[3])}
            for r in rows
        ]

    def compter_frontiere_ouverte(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) FROM frontiere_curiosite WHERE explore = 0").fetchone()
        return int(row[0]) if row else 0

    def pulser_curiosite_et_critique(
        self,
        question: str,
        statut_amont: str,
        beta2_vide: float,
        delta_cog: float,
        signal_humain: str,
        prev_curiosite: float,
        prev_vigilance: float,
        alertes_immunite: Optional[List[str]] = None,
        preuve_details: Optional[Dict[str, Any]] = None,
        substrat_2d: Any = None,
    ) -> Dict[str, Any]:
        """Met à jour en direct les 2 états causaux (`curiosite_K` & `vigilance_critique`) à chaque tour."""
        self._tours_depuis_piste += 1
        nouvelles_frontieres: List[str] = []

        # --- A. CURIOSITÉ VIVANTE (alimentée par les creux réels β₂* du graphe 2D) ---
        det = preuve_details or {}
        chaine = det.get("chaine_2d")
        if chaine is not None and getattr(chaine, "fiches_actives", None) and substrat_2d is not None:
            for f in chaine.fiches_actives[:2]:
                for h in (f.horizontal or [])[:3]:
                    cible = (h.cible or "").strip()
                    if len(cible) >= 4:
                        # Vérifier si la cible a DÉJÀ sa propre fiche distincte dans le substrat `.mmap`
                        c_hits = substrat_2d.sonder_top_k(cible, top_k=2, seuil=1.45)
                        cn = norm_ascii(cible)
                        deja_fiche = any(
                            h["fiche_id"] != f.fiche_id
                            and (cn in norm_ascii(h["fiche"].concept) or norm_ascii(h["fiche"].concept) in cn)
                            for h in c_hits
                        )
                        if not deja_fiche:
                            if self.ajouter_frontiere(cible, source_concept=f.concept, relation=h.relation):
                                nouvelles_frontieres.append(cible)
        elif statut_amont == "ABSTENTION":
            suj = (det.get("requete_cherche") or question or "").strip()
            suj_clean = re.sub(
                r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|explique(?:-moi)?)\s+",
                "",
                suj,
                flags=re.I,
            ).strip(" ?!.,;")
            if 4 <= len(suj_clean) <= 70 and not _ENTITES_FICTIVES.search(suj_clean):
                if self.ajouter_frontiere(suj_clean, source_concept="ABSTENTION", relation="INCONNU"):
                    nouvelles_frontieres.append(suj_clean)

        self._conn.commit()
        n_front = self.compter_frontiere_ouverte()

        # Dynamique d'état curiosite_K ∈ [0.15, 0.98] couplée à β₂* + découvertes
        impulsion_cur = (
            0.35 * beta2_vide
            + 0.35 * min(1.0, len(nouvelles_frontieres) * 0.65)
            + 0.22 * min(1.0, n_front / 8.0)
            + (0.22 if statut_amont == "ABSTENTION" else 0.0)
            + (0.18 if signal_humain == "ELAN_CREATEUR" else 0.0)
        )
        curiosite_k = round(max(0.15, min(0.98, 0.50 * float(prev_curiosite) + 0.50 * min(1.0, 0.30 + impulsion_cur))), 4)

        # Piste de curiosité spontanée (hors urgence, anti-spam)
        piste_curiosite: Optional[Dict[str, Any]] = None
        if signal_humain != "URGENCE" and curiosite_k >= 0.45 and self._tours_depuis_piste >= 3:
            top_f = self.top_frontiere(3)
            if top_f:
                f0 = top_f[0]
                self._tours_depuis_piste = 0
                if f0["depuis"] and f0["depuis"] != "ABSTENTION":
                    msg = f"Piste ouverte ({f0['depuis']} --{f0['relation']}--> {f0['terme']}) : ce lien n'a pas encore sa propre fiche 2D — on pourrait l'explorer si ça t'intéresse."
                else:
                    msg = f"Angle ouvert sur ma frontière de curiosité : « {f0['terme']} » (revenu {f0['hits']}x) — à creuser quand tu veux."
                piste_curiosite = {"terme": f0["terme"], "depuis": f0["depuis"], "relation": f0["relation"], "message": msg}

        # --- B. ESPRIT CRITIQUE ACTIF (vigilance_critique ∈ [0.20, 0.99] avec hystérésis) ---
        crit = analyser_esprit_critique(question, alertes_immunite=alertes_immunite)
        vig_brute = float(crit["vigilance_brute"])
        # Hystérésis asymétrique : monte vite face à un piège (0.75 neuf), redescend doucement (0.65 mémoire)
        if vig_brute > prev_vigilance:
            vigilance = round(min(0.99, 0.25 * float(prev_vigilance) + 0.75 * vig_brute + 0.10 * delta_cog), 4)
        else:
            vigilance = round(max(0.20, 0.65 * float(prev_vigilance) + 0.35 * (vig_brute + 0.15 * delta_cog)), 4)

        return {
            "curiosite_K": curiosite_k,
            "frontiere_ouverte": n_front,
            "nouvelles_frontieres": nouvelles_frontieres,
            "piste_curiosite": piste_curiosite,
            "vigilance_critique": vigilance,
            "piege_critique_detecte": bool(crit["piege_detecte"]),
            "signaux_critiques": crit["signaux"],
            "recadrage_critique": crit["recadrage_critique"],
        }
