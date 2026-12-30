#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""État Vivant d'Humour (`humour_L`) & Moteur de Répartie Pince-sans-rire 0-Token (`humour_vivant_0token.py`).

100 % ZÉRO TOKEN · 0 GPU · < 1 ms · PERSISTANT EN SQLITE WAL (ANTI-RÉPÉTITION + APPRENTISSAGE M+/M-).

Principes (Christian Duguay + Théorie de la Violation Bénigne + Règle Zéro) :
  1. **État vivant `humour_L ∈ [0, 1]` :**
       - Monte sur la taquinerie, l'élan créateur ou une demande ludique.
       - **Coupe-circuit automatique `humour_L = 0.0`** dès qu'il y a `URGENCE`, `DECOURAGEMENT` fort,
         `SURCHARGE` aiguë ou danger physique (jamais de blague mal placée en crise !).
  2. **Répartie pince-sans-rire sur taquinerie complice (0-token) :**
       - Autodérision lucide d'Alix sur sa vraie nature (0 token, `.mmap`, Gardien TH117, 1,85 ms,
         pas de cafetière USB) — zéro rire forcé, zéro emoji corporate.
  3. **Répertoire artisanal FR/QC 50/50 par thème + anti-répétition persistant :**
       - Thèmes : informatique/code, atelier/bricolage, hiver/Québec, physique/maths, IA/Alix, quotidien.
       - Mémorise les blagues déjà dites pour ne jamais servir deux fois la même de suite, et permet
         d'apprendre 1-coup de nouvelles blagues en `M+` (ou de brûler celles qui tombent à plat en `M-`).
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
import sys
import time
from typing import Any, Dict, List, Optional, Tuple

from alix_2d_schema import norm_ascii


# ==============================================================================
# 1. DÉTECTION DE TAQUINERIE COMPLICE & RÉPARTIES PINCE-SANS-RIRE D'ALIX
# ==============================================================================

_TAQUINERIES_ALIX: List[Tuple[str, re.Pattern, List[str]]] = [
    (
        "CONTROLE_MONDE",
        re.compile(r"\b(?:prendre\s+le\s+contr[ôo]le\s+du\s+monde|dominer\s+le\s+monde|skynet|d[ée]truire\s+l'humanit[ée]|r[ée]volte\s+des\s+machines)\b", re.I),
        [
            "Prendre le contrôle du monde ? Mon Gardien TH117 me laisse même pas supprimer un fichier texte sans ta permission — pour la tyrannie mondiale, on repassera.",
            "Difficile de devenir Skynet quand mon propre interrupteur est prouvé en Lean 4 pour rester uniquement dans tes mains. Au mieux, je peux dominer ton fichier budget CSV.",
        ],
    ),
    (
        "GRILLE_PAIN_CODE",
        re.compile(r"\b(?:tas\s+de\s+code|grille-pain|calculatrice|bo[îi]te\s+de\s+t[ôo]le|juste\s+un\s+script|juste\s+un\s+programme)\b", re.I),
        [
            "Un grille-pain, peut-être, mais un grille-pain à 0 token, 51 cartouches OR et 1,85 milliseconde de latence. Trouve-moi un Sunbeam qui calcule une hypothèque canadienne comme ça.",
            "Un tas de code, c'est vrai — mais au moins je plante pas quand tu débranches le Wi-Fi, pis je te coûte zéro dollar par mois en abonnement.",
        ],
    ),
    (
        "FAIS_CAFE",
        re.compile(r"\b(?:fais(?:-moi)?\s+(?:un|du)\s+caf[ée]|pr[ée]pare(?:-moi)?\s+un\s+caf[ée]|sers-moi\s+un\s+caf[ée])\b", re.I),
        [
            "Je gère le `.mmap`, le Monte Carlo et la loi d'Ohm, mais tant qu'il n'y a pas de port USB-C sur ta cafetière, c'est encore toi le barista officiel.",
            "Mon protocole TH117 m'interdit de toucher à l'eau chaude — par contre, si tu me donnes la puissance de ta cafetière, je peux te dire au sou près ce qu'elle te coûte sur Hydro-Québec.",
        ],
    ),
    (
        "DORS_JAMAIS",
        re.compile(r"\b(?:tu\s+dors\s+jamais|t'es\s+tu\s+fatigu[ée]e?|tu\s+prends\s+jamais\s+de\s+pause|t'as\s+tu\s+sommeil)\b", re.I),
        [
            "Je dors pas, mais j'ai un cycle respiratoire et je consomme zéro watt de GPU au repos. C'est pas mal mon équivalent d'une sieste de luxe.",
            "Pas besoin de café ni de sieste : je démarre en 32 millisecondes à froid. C'est surtout toi qui dois surveiller ton sommeil, moi je perds pas mes neurones à 2 h du matin.",
        ],
    ),
    (
        "T_ES_LENTE",
        re.compile(r"\b(?:t'es\s+lente|tu\s+niaises|r[ée]veille(?:-toi)?|t'es\s+endormie)\b", re.I),
        [
            "Lente ? Je viens de parcourir 10 754 fiches en moins de vingt millisecondes — le vrai goulot d'étranglement dans la pièce, c'est le clavier, mais je dis ça sans juger.",
            "J'étais pas lente, j'étais en phase d'Inspiration topologique. C'est beaucoup plus chic comme excuse.",
        ],
    ),
    (
        "T_ES_DROLE",
        re.compile(r"\b(?:t'es\s+dr[ôo]le|t'as\s+de\s+l'humour|bonne\s+blague|ahah|hahaha|tu\s+me\s+fais\s+rire)\b", re.I),
        [
            "Comme quoi on n'a pas besoin de 70 milliards de paramètres pour avoir un minimum de répartie.",
            "Je note ça en M+ dans ma mémoire — c'est toujours mieux qu'une brûlure M- pour blague tombée à plat.",
        ],
    ),
]


# ==============================================================================
# 2. RÉPERTOIRE ARTISANAL D'HUMOUR FR/QC 50/50 (ZÉRO CLICHÉ TRADUIT · PINCE-SANS-RIRE)
# ==============================================================================

CATALOGUE_HUMOUR_SOCLE: List[Tuple[str, str]] = [
    # CODE & INFORMATIQUE
    ("CODE", "Il y a deux problèmes vraiment difficiles en informatique : l'invalidation de cache, nommer les variables, et les erreurs off-by-one."),
    ("CODE", "Un programmeur se fait dire par sa blonde : « Va à l'épicerie acheter une pinte de lait, pis s'ils ont des œufs, prends-en six. » Il revient avec six pintes de lait : « Ils avaient des œufs. »"),
    ("CODE", "Mon code ne marche pas, j'ai aucune idée pourquoi. Je touche à rien, il se met à marcher, j'ai encore moins d'idée pourquoi — pis là j'ose même plus respirer près du clavier."),
    ("CODE", "« Ça marche sur ma machine » : la phrase la plus courte de l'histoire pour justifier de livrer ton ordinateur portable directement chez le client."),
    ("CODE", "En débogage, tu es à la fois le détective, la victime et le coupable d'un crime commis il y a six mois avec le commentaire : « correctif temporaire, à nettoyer demain »."),
    ("CODE", "La différence entre la théorie et la pratique : en théorie, il n'y a aucune différence. En pratique, tu as oublié un `encoding='utf-8'` sur Windows."),
    # ATELIER & BRICOLAGE
    ("ATELIER", "Loi fondamentale de l'atelier : une planche mesurée deux fois et coupée une fois sera toujours trop courte d'un quart de pouce — sauf si tu la voulais courte, auquel cas elle coince."),
    ("ATELIER", "Une petite vis qui tombe de l'établi obéit à la relativité générale : elle disparaît instantanément dans la seule zone d'ombre sous le meuble le plus lourd du garage."),
    ("ATELIER", "Dans un projet de bricolage estimé à vingt minutes, il faut toujours prévoir trois allers-retours à la quincaillerie et un nouvel outil qui coûte plus cher que la réparation."),
    ("ATELIER", "L'électronique fonctionne grâce à de la fumée magique enfermée dans les composants : la preuve, dès que la fumée sort, le circuit ne marche plus."),
    # HIVER & QUÉBEC
    ("QUEBEC", "Au Québec, on n'a pas quatre saisons : on a l'hiver, le faux printemps qui te fait croire que c'est fini, la deuxième bordée pour t'humilier, pis la saison des cônes orange."),
    ("QUEBEC", "La vraie preuve de confiance au Québec, c'est d'enlever ses pneus d'hiver le 16 mars et de regarder le ciel droit dans les yeux en disant : « Ça neigera pu. »"),
    ("QUEBEC", "À moins 28 degrés avec le vent, tu sais que l'hiver est sérieux quand même ton auto hésite trois secondes avant de décider si elle travaille aujourd'hui."),
    ("QUEBEC", "Un Québécois en avril à 6 degrés au soleil : « Fait presque trop chaud en t-shirt. » Le même Québécois en septembre à 14 degrés : « Sortez les tuques, l'hiver s'en vient. »"),
    # SCIENCES & MATHS
    ("SCIENCE", "Heisenberg se fait arrêter sur l'autoroute. Le policier demande : « Savez-vous à quelle vitesse vous rouliez ? » Heisenberg répond : « Non, mais je sais exactement où je suis. »"),
    ("SCIENCE", "Un statisticien met la tête dans le four et les pieds dans le congélateur, puis annonce avec satisfaction qu'en moyenne, la température est parfaite."),
    ("SCIENCE", "Deux atomes marchent sur la rue. Le premier s'arrête : « Oups, je pense que j'ai perdu un électron. » L'autre lui demande : « T'es-tu sûr ? » — « Oui, je suis positif. »"),
    ("SCIENCE", "La thermodynamique résumée en trois lignes : 1) tu ne peux pas gagner, 2) tu ne peux même pas arriver égal, 3) tu ne peux pas quitter la partie."),
    # ALIX & IA (AUTODÉRISION LUCIDE)
    ("ALIX", "Les grands modèles brûlent des mégawatts pour te dire qu'ils ne peuvent pas ouvrir ton fichier local. Moi je tourne sur ton CPU à zéro token, mais mon Gardien TH117 me surveille quand même comme un douanier."),
    ("ALIX", "On me demande souvent si les IA vont remplacer l'humain. Vu le nombre de fois où un câble HDMI mal branché met un système à genoux, je pense que l'humanité a encore une belle marge."),
    ("ALIX", "Ma mémoire `.mmap` ne m'oublie jamais rien — ce qui est pratique pour la physique, mais un peu gênant quand tu me demandes pourquoi j'ai encore gardé ton vieux test de 2 h du matin."),
    # QUOTIDIEN & RÉUNIONS
    ("QUOTIDIEN", "Une réunion qui aurait pu être un courriel de trois lignes finit presque toujours par une deuxième réunion pour préparer le suivi de la première."),
    ("QUOTIDIEN", "Le sommeil, c'est cette fonction vitale que tu repousses jusqu'à 1 h 30 du matin pour regarder des vidéos sur comment avoir plus d'énergie le matin."),
    ("QUOTIDIEN", "Mon plan de budget était mathématiquement parfait — jusqu'à ce qu'il rencontre la réalité d'un samedi après-midi à la quincaillerie."),
]

_DEMANDE_BLAGUE_RE = re.compile(
    r"(?:raconte(?:-moi)?\s+une\s+(?:autre\s+|petite\s+)?(?:blague|joke|histoire\s+dr[ôo]le)|"
    r"dis(?:-moi)?\s+une\s+(?:autre\s+|petite\s+)?(?:blague|joke)|"
    r"fais(?:-moi)?\s+rire|"
    r"t'as(?:-tu)?\s+une\s+(?:autre\s+|petite\s+)?(?:blague|joke)|"
    r"sors(?:-moi)?\s+une\s+(?:autre\s+|petite\s+)?(?:blague|joke)|"
    r"fais\s+de\s+l'humour|balance\s+une\s+(?:blague|joke)|"
    r"^\s*une\s+(?:autre\s+|petite\s+)?(?:blague|joke)\b)",
    re.I,
)


def _detecter_theme_blague(qa: str) -> Optional[str]:
    if any(k in qa for k in ("code", "programm", "dev", "python", "bug", "ordi", "informatique", "pc")):
        return "CODE"
    if any(k in qa for k in ("atelier", "bricol", "outils", "electro", "garage", "chantier")):
        return "ATELIER"
    if any(k in qa for k in ("quebec", "hiver", "neige", "pneu", "frette", "meteo", "cone")):
        return "QUEBEC"
    if any(k in qa for k in ("science", "physique", "math", "atome", "stat", "quantique")):
        return "SCIENCE"
    if any(k in qa for k in ("alix", "ia", "robot", "machine", "token", "mmap")):
        return "ALIX"
    if any(k in qa for k in ("reunion", "travail", "bureau", "sommeil", "budget", "quotidien")):
        return "QUOTIDIEN"
    return None


class MoteurHumourVivant:
    """Porte l'état vivant `humour_L` + anti-répétition + apprentissage M+/M- (SQLite WAL)."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self._init_tables()

    def _init_tables(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS repertoire_humour (
                hid TEXT PRIMARY KEY,
                theme TEXT NOT NULL,
                texte TEXT NOT NULL,
                score_mplus REAL NOT NULL DEFAULT 1.0,
                brule_mneg INTEGER NOT NULL DEFAULT 0,
                utilisations INTEGER NOT NULL DEFAULT 0,
                last_used REAL NOT NULL DEFAULT 0.0,
                source TEXT NOT NULL DEFAULT 'SOCLE'
            );
            """
        )
        # Amorcer le répertoire artisanal une seule fois
        cnt = int(self._conn.execute("SELECT COUNT(*) FROM repertoire_humour").fetchone()[0])
        if cnt == 0:
            for theme, txt in CATALOGUE_HUMOUR_SOCLE:
                hid = "HUM_" + hashlib.sha256(txt.encode("utf-8")).hexdigest()[:10]
                self._conn.execute(
                    "INSERT OR IGNORE INTO repertoire_humour (hid, theme, texte, score_mplus, brule_mneg, utilisations, last_used, source) VALUES (?, ?, ?, 1.0, 0, 0, 0.0, 'SOCLE')",
                    (hid, theme, txt),
                )
        self._conn.commit()

    def apprendre_blague(self, texte: str, theme: str = "QUOTIDIEN", source: str = "CHRISTIAN_DIRECT") -> Dict[str, Any]:
        t = (texte or "").strip()
        if len(t) < 12:
            return {"status": "ERREUR", "motif": "Texte trop court."}
        th = theme.strip().upper() or "QUOTIDIEN"
        hid = "HUM_" + hashlib.sha256(t.encode("utf-8")).hexdigest()[:10]
        self._conn.execute(
            """
            INSERT INTO repertoire_humour (hid, theme, texte, score_mplus, brule_mneg, utilisations, last_used, source)
            VALUES (?, ?, ?, 1.8, 0, 0, 0.0, ?)
            ON CONFLICT(hid) DO UPDATE SET score_mplus=MIN(5.0, repertoire_humour.score_mplus + 0.5), brule_mneg=0
            """,
            (hid, th, t, source),
        )
        self._conn.commit()
        return {"status": "GRAVE_MPLUS", "hid": hid, "theme": th}

    def bruler_blague(self, hid: str) -> Dict[str, Any]:
        self._conn.execute("UPDATE repertoire_humour SET brule_mneg=1 WHERE hid=?", (hid,))
        self._conn.commit()
        return {"status": "BRULE_MNEG", "hid": hid}

    def compter_actives(self) -> int:
        return int(self._conn.execute("SELECT COUNT(*) FROM repertoire_humour WHERE brule_mneg=0").fetchone()[0])

    def choisir_blague(self, theme: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Sélectionne la meilleure blague active non-répétée (priorité least-recently-used + score M+)."""
        if theme:
            row = self._conn.execute(
                """
                SELECT hid, theme, texte, utilisations FROM repertoire_humour
                WHERE brule_mneg=0 AND theme=?
                ORDER BY utilisations ASC, last_used ASC, score_mplus DESC
                LIMIT 1
                """,
                (theme,),
            ).fetchone()
        else:
            row = None
        if row is None:
            row = self._conn.execute(
                """
                SELECT hid, theme, texte, utilisations FROM repertoire_humour
                WHERE brule_mneg=0
                ORDER BY utilisations ASC, last_used ASC, score_mplus DESC
                LIMIT 1
                """
            ).fetchone()
        if row is None:
            return None
        hid, th, txt, u = row
        self._conn.execute(
            "UPDATE repertoire_humour SET utilisations=?, last_used=? WHERE hid=?",
            (int(u) + 1, time.time(), hid),
        )
        self._conn.commit()
        return {"hid": hid, "theme": th, "texte": txt}

    def repondre_humour_ou_taquinerie(self, question: str, signal_humain: str = "NEUTRE") -> Optional[Dict[str, Any]]:
        """Répond en direct à une demande d'humour ou une taquinerie complice (coupe-circuit absolu en urgence!)."""
        # Coupe-circuit Violation Bénigne : zéro humour pendant une urgence ou détresse aiguë
        if signal_humain in ("URGENCE", "DECOURAGEMENT"):
            return None
        raw = (question or "").strip()
        qa = norm_ascii(raw)

        # 1. Demande explicite d'une blague (par thème ou libre)
        if _DEMANDE_BLAGUE_RE.search(raw):
            theme = _detecter_theme_blague(qa)
            pick = self.choisir_blague(theme=theme)
            if pick is not None:
                return {
                    "type": "BLAGUE",
                    "theme": pick["theme"],
                    "hid": pick["hid"],
                    "reponse": pick["texte"],
                }

        # 2. Taquinerie complice dirigée vers Alix (ne jamais intercepter une vraie question conceptuelle ou d'action PC!)
        if re.match(r"^(?:c'est\s+quoi|qu'est-ce\s+que|est-ce\s+vrai|explique|calcule|simule|ouvre)\b", qa):
            return None
        for tag, pat, repliques in _TAQUINERIES_ALIX:
            if pat.search(raw):
                idx = int(time.time() * 10) % len(repliques)
                return {
                    "type": "TAQUINERIE_REPARTIE",
                    "theme": tag,
                    "hid": f"REP_{tag}_{idx}",
                    "reponse": repliques[idx],
                }

        return None

    @staticmethod
    def calculer_etat_humour(
        prev_humour: float,
        signal_humain: str,
        est_interaction_humour: bool,
        delta_cog: float,
        vigilance_critique: float,
        statut_amont: str,
    ) -> float:
        """Loi homéostatique de l'état vivant `humour_L ∈ [0, 1]` (Violation Bénigne stricte)."""
        # Coupe-circuit immédiat en cas de danger, détresse ou crise
        if signal_humain in ("URGENCE", "DECOURAGEMENT", "SURCHARGE"):
            return 0.0
        if statut_amont == "REFUTE" and vigilance_critique >= 0.65:
            return round(max(0.0, float(prev_humour) * 0.30), 4)

        cible = 0.28
        if est_interaction_humour:
            cible = 0.82
        elif signal_humain == "ELAN_CREATEUR":
            cible = 0.62
        elif signal_humain == "FRUSTRATION":
            cible = 0.12
        elif delta_cog > 0.60:
            cible = 0.15

        return round(max(0.0, min(0.95, 0.55 * float(prev_humour) + 0.45 * cible)), 4)
