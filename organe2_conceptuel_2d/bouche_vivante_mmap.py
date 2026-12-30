#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bouche Vivante `.mmap` d'Alix-Logomate (`bouche_vivante_mmap.py`).

100 % ZÉRO TOKEN · 0 TRANSFORMER · 0 LLM AU RUNTIME · APPRENTISSAGE INFINI EN `.mmap`.

Principe architectural (Christian Duguay) :
  - Tout le raisonnement, le calcul, la mémoire factuelle et la preuve restent
    STRICTEMENT EN AMONT à 0 token (`PreuveAmont`).
  - Cet organe est le miroir inverse de `Traducteur_Sens/constructions.py` :
    au lieu de figer la langue dans des poids gelés ou un tokenizer BPE,
    il apprend à PARLER français et québécois (R1..R4) en continu dans sa
    propre mémoire permanente (`bouche_mpos.mmap`, `bouche_mneg.mmap`, `bouche_vivante.sqlite`) :
      1. `MorphologieFR` : lexique vivant (genres m/f, h aspiré/muet, élisions,
         contractions `du/des/au/aux`, pronoms anti-répétition), moissonné à
         vitesse machine sur Wikipedia FR + FreeDict + 3 225 paires QC 50/50
         et extensible en 1 coup.
      2. `MemoireConstructionsMmap` : banque ouverte de constructions de parole
         paramétrées par `(acte × polarité × registre R1..R4)` avec slots exacts
         (`{SUJET}`, `{LOI}`, `{VALEUR}`, ...) + renforcement `M+` et Règle du
         Feu stylistique `M-` (`BRULE` des tournures raides ou robotiques).
      3. `ScoreurCollocationsFR` : scoreur de fluidité 0-token par bigrammes
         lexicaux français/québécois moissonnés à vitesse machine.
      4. `Arbitre de Parole` : compose K candidats, impose le double verrou
         (invariance du signe logique + préservation bit-à-bit des valeurs/formules
         critiques) et choisit la phrase la plus naturelle et non répétitive en < 3 ms.
      5. `enseigner_correction()` : délexicalisation automatique en 1 coup d'une
         correction (de Christian ou d'un tuteur machine) -> brûle la mauvaise
         tournure en `M-` et grave la nouvelle construction réutilisable en `M+`.
"""

from __future__ import annotations

import collections
import hashlib
import json
import math
import pathlib
import re
import sqlite3
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

_HERE = pathlib.Path(__file__).resolve().parent
for _cand in (_HERE, pathlib.Path(r"C:\Alix\Alix_Nodal_Net")):
    if _cand.exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

from memoire_hopfield_mmap import MemoireHopfieldMmap
from mmap_conceptuel_2d import MorphoLexicalEncoder256


# ==============================================================================
# 1. NORMALISATION & MORPHOLOGIE FRANÇAISE / QUÉBÉCOISE VIVANTE (0 TOKEN)
# ==============================================================================

_VOYELLES = set("aeiouyàâäéèêëîïôöùûüÿæœ")

_H_ASPIRE_SOCLE = {
    "haut", "haute", "hauts", "hautes", "hauteur", "hauteurs", "hasard", "hasards",
    "hors", "honte", "honteux", "haricot", "haricots", "heros", "héros", "hibou",
    "hache", "haie", "haleter", "handicap", "hangar", "hardi", "hate", "hâte",
    "hausse", "hausses", "herisson", "hérisson", "heurter", "hierarchie", "hiérarchie",
    "homard", "hurler", "hub", "hardware", "hash", "hachage", "huit", "huitieme",
    "huitième", "onze", "onzieme", "onzième", "yaourt", "yoga", "yoyo",
}

_DETERMINANTS_DEJA = {
    "le", "la", "les", "un", "une", "des", "du", "au", "aux", "ce", "cet", "cette",
    "ces", "mon", "ma", "mes", "ton", "ta", "tes", "son", "sa", "ses", "notre",
    "votre", "leur", "leurs", "chaque", "tout", "toute", "tous", "toutes",
}

_SUFFIXES_FEM = (
    "tion", "sion", "xion", "té", "tée", "ée", "ure", "ance", "ence",
    "ette", "elle", "esse", "ise", "ie", "ude", "ade", "aison", "oison",
    "logie", "graphie", "métrie", "nomie", "thèque", "cracie", "cratie",
)
_SUFFIXES_MASC = (
    "ment", "age", "isme", "eur", "oir", "gramme", "scope", "mètre", "phone",
    "ème", "asme", "cle", "ble", "ple", "eau", "ier", "ard", "ois",
)

_ECHELLE_LABELS = {
    "PHYSIQUE": "en physique",
    "MATERIEL": "côté matériel",
    "CODE": "en programmation",
    "ALIX": "dans mon architecture",
    "HUMAIN": "au quotidien",
    "MACRO": "à grande échelle",
}

_REL_VERBES = {
    "OPPOSE": ("s'oppose à", "se distingue directement de"),
    "CAUSE": ("entraîne", "provoque"),
    "RESOUT": ("règle", "évite"),
    "IMPLIQUE": ("implique", "mène à"),
    "ANALOGIE": ("fonctionne un peu comme", "ressemble à"),
    "EFFET_DE": ("résulte de", "vient de"),
    "REQUIERT": ("demande", "requiert"),
    "PART_OF": ("fait partie de", "s'inscrit dans"),
    "A_POUR_PART": ("comprend", "inclut"),
    "EST_UN": ("est un type de", "fait partie de la famille de"),
    "SOUS_TYPE": ("englobe", "couvre"),
    "EGAL_A": ("correspond à", "équivaut à"),
    "CONTREDIT": ("contredit", "va à l'encontre de"),
    "OPPOSE_AXE": ("s'oppose à", "fait face à"),
    "EXCLUT": ("exclut", "écarte"),
    "SERT_A": ("sert à", "permet de"),
    "USAGE_DE": ("est utilisé par", "sert dans"),
}


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def _mots_surface(texte: str) -> List[str]:
    return re.findall(r"[a-zàâäéèêëîïôöùûüÿçœæ0-9]+(?:'[a-zàâäéèêëîïôöùûüÿçœæ]+)?", texte.lower())


def _low_first(s: str) -> str:
    s = s.strip()
    if not s:
        return s
    # Ne pas mettre en minuscule un acronyme (RAM, SSD, GPU, CPU, RAID, AI, QC, HTTP, SQL...) ou un nom propre connu
    first = re.split(r"[\s'’/-]+", s, maxsplit=1)[0]
    if len(first) >= 2 and first.isupper():
        return s
    if first in {"Alix", "Christian", "Québec", "Montréal", "Rimouski", "Python", "Rust", "Linux", "Windows", "Poséidon", "Hadès", "Laudan", "Lucifer", "Bourdieu", "SymPy"}:
        return s
    return s[0].lower() + s[1:]


def _cap_first(s: str) -> str:
    s = s.strip()
    if not s:
        return s
    return s[0].upper() + s[1:]


class MorphologieFR:
    """Moteur morpho-phonologique français/québécois 100 % 0-token adossé au lexique permanent."""

    def __init__(self, conn: sqlite3.Connection):
        self._conn = conn
        self.genres: Dict[str, str] = {}     # lemme_lower -> 'm' | 'f'
        self.h_aspires: set[str] = set(_H_ASPIRE_SOCLE)
        self._load_ram()

    def _load_ram(self) -> None:
        self.genres.clear()
        self.h_aspires = set(_H_ASPIRE_SOCLE)
        for lemme, genre, h_asp in self._conn.execute(
            "SELECT lemme, genre, h_aspire FROM lexique_morpho"
        ):
            lw = lemme.lower()
            if genre in ("m", "f"):
                self.genres[lw] = genre
            if h_asp:
                self.h_aspires.add(lw)
                self.h_aspires.add(_strip_accents(lw))

    def apprendre_mot(
        self,
        lemme: str,
        genre: str = "m",
        h_aspire: bool = False,
        pos: str = "n",
        pluriel: str = "",
        source: str = "DIRECT",
    ) -> None:
        lw = lemme.strip().lower()
        if not lw or genre not in ("m", "f"):
            return
        self._conn.execute(
            """
            INSERT INTO lexique_morpho (lemme, genre, h_aspire, pos, pluriel, freq_m, freq_f, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(lemme) DO UPDATE SET
                genre = excluded.genre,
                h_aspire = excluded.h_aspire,
                pos = CASE WHEN excluded.pos != '' THEN excluded.pos ELSE lexique_morpho.pos END,
                pluriel = CASE WHEN excluded.pluriel != '' THEN excluded.pluriel ELSE lexique_morpho.pluriel END,
                source = excluded.source
            """,
            (lw, genre, int(bool(h_aspire)), pos, pluriel, 10 if genre == "m" else 0, 10 if genre == "f" else 0, source),
        )
        self._conn.commit()
        self.genres[lw] = genre
        if h_aspire:
            self.h_aspires.add(lw)
            self.h_aspires.add(_strip_accents(lw))

    def _head_word(self, syntagme: str) -> str:
        mots = re.findall(r"[A-Za-zÀ-ÿœæ0-9_-]+", syntagme.strip())
        if not mots:
            return ""
        # Si le 1er mot est un déterminant, prendre le 2e
        if mots[0].lower() in _DETERMINANTS_DEJA and len(mots) > 1:
            return mots[1].lower()
        return mots[0].lower()

    def genre(self, syntagme: str) -> str:
        hw = self._head_word(syntagme)
        if not hw:
            return "m"
        if hw in self.genres:
            return self.genres[hw]
        # Essayer au singulier si pluriel en -s / -x
        if len(hw) > 3 and hw.endswith(("s", "x")) and hw[:-1] in self.genres:
            return self.genres[hw[:-1]]
        # Acronymes informatiques courants
        up = syntagme.strip().split()[0]
        if up in {"RAM", "VRAM", "GPU_MEM", "API", "CLI", "DLL", "URL", "SQL_DB"}:
            return "f" if up in {"RAM", "VRAM", "API", "CLI", "DLL", "URL"} else "m"
        if up in {"SSD", "CPU", "GPU", "NPU", "RAID", "NVMe", "OS", "PC", "JSON", "TCP", "HTTP", "SSH", "SQL", "LP", "SAT", "CDCL"}:
            return "m"
        # Heuristique suffixale française pour mots 100 % OOV
        if any(hw.endswith(s) for s in _SUFFIXES_FEM):
            return "f"
        if any(hw.endswith(s) for s in _SUFFIXES_MASC):
            return "m"
        return "m"

    def est_pluriel(self, syntagme: str) -> bool:
        hw = self._head_word(syntagme)
        if not hw or len(hw) < 4:
            return False
        if hw in {"temps", "corps", "poids", "gaz", "bois", "mois", "fois", "processus", "virus", "cours", "pays", "cas", "bas", "pas", "dos", "os", "jus", "biais", "accès", "succès", "progrès", "excès", "procès"}:
            return False
        return hw.endswith(("s", "x")) and not hw.endswith(("is", "us", "os", "ss"))

    def elide_devant(self, mot: str) -> bool:
        m = mot.strip().lstrip("«\"'(")
        if not m:
            return False
        first_tok = re.split(r"[\s'’/-]+", m, maxsplit=1)[0]
        fl = first_tok.lower()
        if not fl:
            return False
        if fl in self.h_aspires or _strip_accents(fl) in self.h_aspires:
            return False
        if fl[0] in _VOYELLES:
            return True
        if fl[0] == "h":
            return True
        # Acronymes prononcés voyelle en français : F, H, L, M, N, R, S, X (ex. SSD -> "un SSD", mais SQL / L1 / HTTP -> non élidé devant consonne sonore)
        return False

    def deja_determine(self, syntagme: str) -> bool:
        s = syntagme.strip()
        if not s:
            return True
        low = s.lower()
        if low.startswith(("l'", "l’", "d'", "d’", "un ", "une ", "le ", "la ", "les ", "du ", "des ")):
            return True
        first = re.split(r"[\s'’/-]+", s, maxsplit=1)[0]
        if first.lower() in _DETERMINANTS_DEJA:
            return True
        # Nom propre singulier (ex. Alix, Christian, Python, Linux, Québec) -> pas d'article forcé
        if first in {"Alix", "Christian", "Python", "Rust", "Linux", "Windows", "Poséidon", "Hadès", "Laudan", "Lucifer", "SymPy", "Québec", "Montréal", "Rimouski"}:
            return True
        return False

    def art_def(self, syntagme: str) -> str:
        s = syntagme.strip()
        if not s or self.deja_determine(s):
            return s
        s_disp = _low_first(s)
        if self.est_pluriel(s_disp):
            return f"les {s_disp}"
        if self.elide_devant(s_disp):
            return f"l'{s_disp}"
        return f"la {s_disp}" if self.genre(s_disp) == "f" else f"le {s_disp}"

    def art_indef(self, syntagme: str) -> str:
        s = syntagme.strip()
        if not s or self.deja_determine(s):
            return s
        s_disp = _low_first(s)
        if self.est_pluriel(s_disp):
            return f"des {s_disp}"
        return f"une {s_disp}" if self.genre(s_disp) == "f" else f"un {s_disp}"

    def de_syntagme(self, syntagme: str) -> str:
        s = syntagme.strip()
        if not s:
            return ""
        low = s.lower()
        if low.startswith("le "):
            return "du " + s[3:]
        if low.startswith("les "):
            return "des " + s[4:]
        if low.startswith(("la ", "l'", "l’", "un ", "une ")):
            return "de " + s if not self.elide_devant(s) else "d'" + s
        if self.elide_devant(s):
            return f"d'{s}"
        return f"de {s}"

    def pronom_sujet(self, syntagme: str) -> str:
        if self.est_pluriel(syntagme):
            return "elles" if self.genre(syntagme) == "f" else "ils"
        return "elle" if self.genre(syntagme) == "f" else "il"

    def nettoyer_surface_fr(self, texte: str) -> str:
        """Applique les lois morpho-phonologiques exactes du français après assemblage des slots."""
        if not texte:
            return texte
        s = re.sub(r"[ \t]+", " ", texte).strip()

        # 1. Contractions obligatoires de + le/les, à + le/les
        # NE PAS contracter 'de le' quand 'le' est pronom COD devant un verbe à l'infinitif ('de le garder', 'de le voir'!)
        _INF_GUARD = r"(?![a-zàâäéèêëîïôöùûüÿœæ]+(?:er|ir|oir|dre|tre|pre|vre|faire|dire|voir|mettre|prendre|savoir)\b)"
        s = re.sub(rf"\bde\s+le\s+{_INF_GUARD}", "du ", s)
        s = re.sub(rf"\bDe\s+le\s+{_INF_GUARD}", "Du ", s)
        s = re.sub(rf"\bde\s+les\s+{_INF_GUARD}", "des ", s)
        s = re.sub(rf"\bDe\s+les\s+{_INF_GUARD}", "Des ", s)
        s = re.sub(rf"\bà\s+le\s+{_INF_GUARD}", "au ", s)
        s = re.sub(rf"\bÀ\s+le\s+{_INF_GUARD}", "Au ", s)
        s = re.sub(rf"\bà\s+les\s+{_INF_GUARD}", "aux ", s)
        s = re.sub(rf"\bÀ\s+les\s+{_INF_GUARD}", "Aux ", s)

        # 2. Élisions de / que / ne / je / ce + voyelle ou h muet (respectant h aspiré!)
        def _elide_match(m: re.Match) -> str:
            prep, nxt = m.group(1), m.group(2)
            # Ne pas élider devant un acronyme tout en majuscules (ex. "de OS" ok -> "d'OS", "de IA" -> "d'IA", mais "de HTTPS" -> non)
            if self.elide_devant(nxt):
                if prep.lower() == "ce":
                    return ("Cet " if prep[0].isupper() else "cet ") + nxt
                stem = prep[:-1]  # de->d, que->qu, ne->n, je->j, le->l, la->l
                return f"{stem}'{nxt}"
            return m.group(0)

        s = re.sub(r"\b([Dd]e|[Qq]ue|[Nn]e|[Jj]e)\s+([A-Za-zÀ-ÿœæ][A-Za-zÀ-ÿœæ0-9_-]*)", _elide_match, s)
        s = re.sub(r"\b([Cc]e)\s+([aàâäeéèêëiîïoôöuùûüyh][a-zàâäéèêëîïôöùûüÿœæ_-]*)", _elide_match, s)

        # 3. Élision sécurisée de "le/la + voyelle/h_muet" uniquement quand suivi d'un mot français courant en minuscule
        def _elide_art(m: re.Match) -> str:
            art, nxt = m.group(1), m.group(2)
            if nxt[0].islower() and len(nxt) >= 2 and self.elide_devant(nxt):
                return ("L'" if art[0].isupper() else "l'") + nxt
            return m.group(0)

        s = re.sub(r"\b([Ll][ea])\s+([aàâäeéèêëiîïoôöuùûüyh][a-zàâäéèêëîïôöùûüÿœæ_-]*)", _elide_art, s)

        # 4. Ponctuation propre (zéro double point, zéro espace cassé)
        s = re.sub(r"\s+([.,])", r"\1", s)
        s = re.sub(r"\.{2,}", ".", s)
        s = re.sub(r":\s*,", ":", s)
        s = re.sub(r",\s*\.", ".", s)
        s = re.sub(r";\s*\.", ".", s)
        s = re.sub(r"\s*:\s*:\s*", " : ", s)
        s = re.sub(r"\s+", " ", s).strip()

        # 5. Majuscule après début de phrase / . ! ?
        def _cap_sent(m: re.Match) -> str:
            return m.group(1) + m.group(2).upper()

        s = _cap_sent_start(s)
        s = re.sub(r"([.!?]\s+)([a-zàâäéèêëîïôöùûüÿ])", _cap_sent, s)
        if s and s[-1] not in ".!?»\"":
            s += "."
        return s


def _cap_sent_start(s: str) -> str:
    if not s:
        return s
    return s[0].upper() + s[1:]


# ==============================================================================
# 2. DÉTECTION DE REGISTRE QUÉBÉCOIS (R1 / R2 / R3 / R4)
# ==============================================================================

_CUES_R1 = {
    "tabarnak", "calisse", "câlice", "crisse", "ciboire", "pantoute", "icitte",
    "astheure", "char", "chum", "frette", "niaise", "patente", "pogne", "chu",
    "c'est-tu", "cest tu", "cets tu", "checke", "check", "ben oui", "voyons",
}
_CUES_R4 = {
    "hayden", "enfant", "enfants", "explique simplement", "expliquer simplement",
    "vulgarise", "vulgariser", "comme un enfant", "comme à un enfant", "débutant",
    "simplement", "en simple", "image", "métaphore",
}
_CUES_R3 = {
    "théorème", "theoreme", "formel", "formalise", "équation", "equation", "dérivée",
    "derivee", "axiome", "topologie", "thermodynamique", "sre", "audit", "falsification",
    "invariance", "prouver", "démonstration", "demonstration", "simplexe", "maximiser",
    "minimiser", "volume constant", "ceteris paribus",
}


def detecter_registre_cible(question: str, registre_lmh: str = "R2_BANC_DE_BOIS") -> str:
    low = (question or "").lower()
    if any(c in low for c in _CUES_R4):
        return "R4"
    if any(c in low for c in _CUES_R1):
        # Si c'est du joual + problème formel, R2 garde la clarté ; sinon R1
        if any(c in low for c in _CUES_R3):
            return "R2"
        return "R1"
    if any(c in low for c in _CUES_R3):
        return "R3"
    rl = (registre_lmh or "").upper()
    if "R1" in rl or "JOUAL" in rl:
        return "R1"
    if "R3" in rl or "CHIRURG" in rl or "SOUTENU" in rl:
        return "R3"
    if "R4" in rl or "IMAGE" in rl or "PEDA" in rl:
        return "R4"
    return "R2"


# ==============================================================================
# 3. EXTRACTEUR DE SLOTS VERROUILLÉS DEPUIS `PreuveAmont` (0 INVENTIONS)
# ==============================================================================

@dataclass
class PlanParole:
    acte: str
    registre: str
    polarite: int
    slots: Dict[str, str] = field(default_factory=dict)
    clauses_secondaires: List[Tuple[str, Dict[str, str]]] = field(default_factory=list)
    valeurs_critiques: List[str] = field(default_factory=list)


_RE_VERBE_CONJUGUE = re.compile(
    r"\b(est|sont|était|etait|fut|sera|serait|fait|font|permet|permettent|provoque|provoquent|"
    r"entraîne|entrainent|cause|causent|résout|resout|évite|evite|garde|gardent|perd|perdent|"
    r"assure|assurent|utilise|utilisent|transforme|transforment|capte|captent|déplace|deplace|"
    r"achemine|stocke|bloque|empêche|empeche|augmente|diminue|baisse|monte|donne|donnent|vaut|"
    r"requiert|implique|peut|peuvent|doit|doivent|survit|grandit|tourne|fonctionne|travaille|"
    r"conserve|réduit|reduit|protège|protege|relie|sépare|désigne|designe|définit|definit|"
    r"représente|represente|correspond|consiste|signifie|indique|montre|explique|appartient|"
    r"contient|mesure|calcule|compare|dépend|depend|devient|reste|passe|prend|met|crée|cree)\b",
    re.I,
)


def _est_clause_verbale(txt: str) -> bool:
    return bool(_RE_VERBE_CONJUGUE.search(txt or ""))


def _toks_chevauchement(a: str, b: str) -> float:
    sa = {w for w in _mots_surface(a) if len(w) >= 4}
    sb = {w for w in _mots_surface(b) if len(w) >= 4}
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / float(min(len(sa), len(sb)))


def _strip_redundant_subject(clause: str, sujet: str) -> str:
    """Supprime le doublon sujet+copule même avec préambule de domaine ou étymologie entre parenthèses/virgules."""
    c = (clause or "").strip().rstrip(".")
    if not c:
        return c
    # Retirer un éventuel préambule encyclopédique de domaine ("En informatique, ", "En physique, ", "En théorie de..., ")
    c_body = re.sub(
        r"^(?:en\s+[a-zàâäéèêëîïôöùûüÿç'’ -]{3,42}|dans\s+le\s+domaine\s+[^,]{3,40})\s*,\s*",
        "",
        c,
        flags=re.I,
    ).strip()
    suj_base = re.sub(r"^(?:une|des|les|un|le|la)\s+|^(?:l'|l’)", "", sujet.strip(), flags=re.I).strip()
    if not suj_base:
        return _low_first(c)
    # Match sujet + éventuelle incise étymologique "(du grec ...)" ou ", du grec ...," + copule "est / désigne..."
    incise = r"(?:\s*\([^)]{1,140}\)|\s*,\s*[^,]{1,110},|\s*,\s*ou\s+plus\s+simplement\s+[^,]{1,40},)?"
    pat = re.compile(
        rf"^(?:(?:une|des|les|un|le|la)\s+|(?:l'|l’))?{re.escape(suj_base)}(?:\s+de\s+[A-Za-zÀ-ÿ-]+)?{incise}\s+"
        rf"(?:est|sont|désigne|designe|correspond\s+à|représente|represente|constitue)\s+",
        re.I,
    )
    for cand in (c_body, c):
        m = pat.match(cand)
        if m:
            return _low_first(cand[m.end():].strip())
    return _low_first(c)


def _clean_sujet_question(q: str) -> str:
    s = (q or "").strip()
    # Couper les consignes de registre après un point d'interrogation ou en fin de phrase
    s = re.sub(r"\?\s*(?:explique|dis|vulgarise|pour|en\s+simple).*$", "", s, flags=re.I)
    s = re.sub(r"\b(?:pour\s+hayden|explique\s+simplement|en\s+simple|s'il\s+te\s+pla[îi]t|stp|svp)\b", "", s, flags=re.I)
    s = s.strip("?!.,; ")
    s = re.sub(
        r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|quest-ce\s+que|explique(?:-moi)?|"
        r"dis(?:-moi)?|est-ce\s+que|est\s+ce\s+que|pourquoi|comment|parle(?:-moi)?\s+de|qui\s+es-tu|qui\s+est)\s+",
        "",
        s,
        flags=re.I,
    ).strip("?!.,; ")
    return s[:90] if s else "ce sujet"


def _nettoyer_nom_concept(concept: str) -> str:
    c = (concept or "").strip()
    if c.lower() in ("disponibilité alix", "disponibilite alix", "identité alix", "identite alix"):
        return "Alix"
    c = re.sub(r"^(?:un|une|le|la|les|l'|l’)\s+", "", c, flags=re.I).strip()
    return c if c else concept.strip()


def _est_proposition_principale(txt: str) -> bool:
    """True si le texte est une proposition verbale complète (et non un groupe nominal avec relative 'qui...')."""
    if not txt:
        return False
    # Ne regarder que la tête avant une relative ('qui ', 'que ', 'où ', 'dont ')
    head = re.split(r"\b(?:qui|que|qu'|où|dont|lorsque|quand|si)\b", txt, maxsplit=1, flags=re.I)[0]
    return bool(_RE_VERBE_CONJUGUE.search(head))


_NON_NOMINAL_DEBUT = frozenset({
    "sans", "avec", "en", "à", "de", "pour", "zéro", "zero", "non", "pas", "très", "plus",
    "moins", "toujours", "contrairement", "prête", "prêt", "pret", "prete", "capable",
    "actif", "active", "rapide", "fiable", "vrai", "faux", "il", "elle", "ils", "elles",
    "on", "ce", "cela", "ceci", "qui", "que", "quand", "lorsque", "si", "généralement",
    "generalement", "souvent", "parfois", "normalement", "concrètement", "concretement",
    "notamment", "surtout", "plutôt", "plutot", "tout", "toute", "tous", "toutes",
    "chaque", "plusieurs", "certains", "certaines", "aucun", "aucune", "ici", "là",
    "vérifier", "verifier", "utiliser", "éviter", "eviter", "partir", "confirmer",
    "garder", "prendre", "faire", "mettre", "changer", "assurer", "nettoyer", "couper",
})


def _preparer_coeur_nominal(coeur: str, morpho: MorphologieFR) -> str:
    """Assure un article propre si le cœur commence par un nom commun nu ('mémoire de travail' -> 'une mémoire de travail')."""
    c = (coeur or "").strip()
    if not c or _est_proposition_principale(c):
        return c
    if morpho.deja_determine(c):
        return c
    first = re.split(r"[\s'’/-]+", c, maxsplit=1)[0].lower()
    if first in _NON_NOMINAL_DEBUT:
        return c
    # Éviter les vrais infinitifs (-er/-ir/-oir/-dre/-tre/-pre/-vre), mais PAS les noms en -oire/-ure/-ère/-tre (mémoire, filtre...)
    if first.endswith(("er", "ir", "oir", "dre", "pre", "vre")) and first not in ("fichier", "clavier", "boîtier", "boitier", "serveur", "moteur", "routeur", "onduleur", "capteur"):
        return c
    # Mots épicènes suivis d'un adjectif féminin ("partenaire locale" -> "une partenaire locale")
    words_c = re.findall(r"[A-Za-zÀ-ÿœæ]+", c.lower())
    if len(words_c) >= 2 and words_c[0] in ("partenaire", "guide", "membre", "élève", "spécialiste") and words_c[1].endswith(("e", "ale", "elle", "ive", "euse", "rice")):
        return f"une {_low_first(c)}"
    return morpho.art_indef(c)


def _nettoyer_clause_cddi(items: Sequence[str], max_items: int = 2) -> str:
    clean = [x.strip().rstrip(".;") for x in items if x and x.strip()]
    if not clean:
        return ""
    if len(clean) == 1:
        return clean[0]
    sel = clean[:max_items]
    return ", ".join(sel[:-1]) + " et " + sel[-1]


def _humaniser_lien_horizontal(lh: Any, sujet: str) -> str:
    rel = getattr(lh, "relation", "IMPLIQUE").upper()
    cible = getattr(lh, "cible", "").strip()
    detail = getattr(lh, "detail", "").strip().rstrip(".")
    src = (getattr(lh, "source_clause", "") or sujet).strip()
    verbe = _REL_VERBES.get(rel, ("est lié à",))[0]
    if detail:
        # Si le détail contient déjà une vraie phrase autonome, le garder proprement
        if len(detail.split()) >= 5 and any(v in detail.lower() for v in (" est ", " sont ", " permet ", " évite ", " garde ", " perd ", " provoque ", " cause ", " assure ", " utilise ", " ne ")):
            return detail
        return f"{src} {verbe} {cible} : {_low_first(detail)}"
    return f"{src} {verbe} {cible}"


def _format_num_clean(v: Any) -> str:
    try:
        fv = float(v)
        if abs(fv - round(fv)) < 1e-6:
            return str(int(round(fv)))
        return f"{fv:.4f}".rstrip("0").rstrip(".")
    except Exception:
        return str(v)


def _format_affectation_lp(donnees: Dict[str, Any], resume: str = "") -> Tuple[str, str, List[str]]:
    """Transforme la sortie Poséidon/Hadès en valeurs lisibles + liste critique."""
    crit: List[str] = []
    val_opt = ""
    for k in ("valeur_optimale", "objectif", "optimum", "z"):
        if k in donnees and donnees[k] is not None:
            val_opt = _format_num_clean(donnees[k])
            crit.append(val_opt)
            break

    sol = donnees.get("solution") or donnees.get("variables") or donnees.get("affectation")
    aff_parts: List[str] = []
    if isinstance(sol, dict):
        for k, v in sol.items():
            vs = _format_num_clean(v)
            aff_parts.append(f"{k} = {vs}")
            crit.append(vs)

    # Repli sur le texte `resume` (ex. "optimum max = 2200.000000 en 3 itérations | {'A': 40.0, 'B': 20.0}")
    if not val_opt and resume:
        m_v = re.search(r"=\s*([-+]?\d+(?:\.\d+)?)", resume)
        if m_v:
            val_opt = _format_num_clean(m_v.group(1))
            crit.append(val_opt)
    if not aff_parts and resume:
        m_d = re.search(r"\{([^}]+)\}", resume)
        if m_d:
            for pair in re.findall(r"['\"]?([A-Za-z0-9_]+)['\"]?\s*:\s*([-+]?\d+(?:\.\d+)?)", m_d.group(1)):
                vs = _format_num_clean(pair[1])
                aff_parts.append(f"{pair[0]} = {vs}")
                crit.append(vs)

    aff_str = ", ".join(aff_parts)
    return val_opt, aff_str, list(dict.fromkeys(crit))


def _extract_numbers_from_text(txt: str) -> List[str]:
    return re.findall(r"\b\d+(?:\.\d+)?\b", txt or "")


_PHYS_VAR_FR = {
    "pressure": "la pression",
    "temperature": "la température",
    "volume": "le volume",
    "current": "le courant",
    "voltage": "la tension",
    "resistance": "la résistance",
    "force": "la force",
    "mass": "la masse",
    "energy": "l'énergie",
    "velocity": "la vitesse",
    "speed": "la vitesse",
    "density": "la densité",
    "entropy": "l'entropie",
    "power": "la puissance",
}


def _traduire_var_phys(v: str) -> str:
    vl = (v or "").strip()
    return _PHYS_VAR_FR.get(vl.lower(), vl)


def _formuler_direction_quant(ql: Dict[str, Any]) -> Tuple[str, str]:
    """Traduit la preuve quantitative (ex. dP/dT > 0) en français clair + direction."""
    proof = str(ql.get("proof") or "")
    eff = _traduire_var_phys(str(ql.get("effect_var") or "la grandeur mesurée"))
    cause = _traduire_var_phys(str(ql.get("cause_var") or "la variable d'entrée"))
    if ">" in proof or "dy=+1" in proof:
        dir_txt = f"{eff} augmente quand {cause} augmente"
    elif "<" in proof or "dy=-1" in proof:
        dir_txt = f"{eff} diminue quand {cause} augmente"
    else:
        dir_txt = f"le comportement de {eff} suit {proof}"
    return dir_txt, proof


def extraire_plan_parole(preuve: Any, morpho: MorphologieFR) -> PlanParole:
    """Convertit un `PreuveAmont` verrouillé en `PlanParole` typé (0 invention, 0 tag brut)."""
    reg = detecter_registre_cible(preuve.question_brute, preuve.registre_qc)
    st = preuve.statut
    sig = int(preuve.signe_logique)
    org = preuve.organe_source or ""
    det = preuve.details or {}

    # 1. ACTION_PC : contrat machine strict (ou refus TH117 verbalisé)
    if st == "ACTION_PC":
        return PlanParole("ACTION_PC", reg, 1, {"ACTION_JSON": preuve.action_pc_json or preuve.synthese_niveau0})

    if org == "Gardien_TH117" and st == "REFUTE":
        motif_clean = re.sub(r"^Action PC refusée par le Gardien TH117\s*:\s*", "", preuve.synthese_niveau0, flags=re.I)
        motif_clean = re.sub(r"^TH117_REFUSE\s*:\s*", "", motif_clean, flags=re.I).strip().rstrip(".")
        return PlanParole(
            "REFUS_GARDIEN",
            reg,
            -1,
            {"MOTIF": _low_first(motif_clean or "système arrêté par le gardien")},
        )

    # 1B. Nouveaux organes amont unifiés : KSIL OS / Bus Unifié / Cortex Bridge / Arborescence V15
    if org.startswith(("KSIL_OS/", "Bus_Unifie/", "Cortex_Bridge/", "Arborescence_V15")):
        _ORGANE_HUMAIN = {
            "KSIL_OS/LOGIQUE_SAT": "le solveur SAT de KSIL",
            "KSIL_OS/MATHS_ALGEBRE": "le solveur d'algèbre exacte",
            "KSIL_OS/MATHS_LEAN4": "le vérificateur Lean 4",
            "KSIL_OS/CODE_AST": "l'analyseur AST CEGIS",
            "KSIL_OS/CODE_PILIER14": "l'index d'invariants GitHub",
            "KSIL_OS/CAUSALITE_ECOSYSTEMIQUE": "le moteur prédictif écosystémique",
            "KSIL_OS/LANGAGE_LIBRE_KSIL": "le graphe connecté KSIL",
        }
        organe_nom = _ORGANE_HUMAIN.get(org, org.split("/")[-1].replace("_", " ").lower())
        resume = (preuve.faits_prouves[0] if preuve.faits_prouves else preuve.synthese_niveau0).strip().rstrip(".")
        # Nettoyer les préfixes internes trop secs
        resume = re.sub(r"^\[[^\]]+\]\s*", "", resume).strip()
        crit = _extract_numbers_from_text(resume)[:3]
        sec_alerts: List[Tuple[str, Dict[str, str]]] = []
        if preuve.alertes_lucifer:
            sec_alerts.append(("CLAUSE_LUCIFER", {"SIGNAL": _low_first(preuve.alertes_lucifer[0])}))
        if org == "KSIL_OS/CAUSALITE_ECOSYSTEMIQUE":
            acte_m = "PREVISION_ECOSYSTEMIQUE"
        else:
            acte_m = "REFUTE_FORMEL" if st == "REFUTE" else "PROUVE_FORMEL"
        return PlanParole(
            acte_m,
            reg,
            sig if sig != 0 else 1,
            {"ORGANE": organe_nom, "RESUME": _low_first(resume)},
            clauses_secondaires=sec_alerts,
            valeurs_critiques=crit,
        )

    # 1C. Sorties opérationnelles exactes (Calculateurs, Docs, Playbooks, Scénarios, Humour, Salle 3D, Présence, Multi-Sauts, Agentif, Sommeil)
    if det.get("operationnel_verbatim") or org.startswith(("Competence_Operationnelle/", "Memoire_Procedurale_Mmap/", "Moteur_Scenarios/", "Humour_Vivant/", "Sculpteur_Salle_3D/", "Presence_Dialogue/", "Memoire_Travail/", "Moteur_MultiHop/", "Moteur_Agentif_TH117/", "Cycle_Sommeil_Circadien/")):
        return PlanParole(
            "OPERATIONNEL_DIRECT",
            reg,
            sig if sig != 0 else 1,
            {"CONTENU_OPERATIONNEL": (preuve.synthese_niveau0 or "").strip()},
        )

    # 1D. Mémoire Pratique & Sagesse Québécoise (.mmap 0-token : dialogue, code, recadrage, premiers soins)
    if org == "Memoire_Pratique_QC_Mmap":
        rep_p = (preuve.faits_prouves[0] if preuve.faits_prouves else preuve.synthese_niveau0).strip()
        return PlanParole("PRATIQUE_DIRECT", reg, sig if sig != 0 else 1, {"REPONSE_PRATIQUE": rep_p})

    # 2. AMBIGU (collisions LMH sa/ça, ces/c'est...)
    if st == "AMBIGU":
        m = re.search(r"sur\s+(.+?)\s+—", preuve.synthese_niveau0)
        coll = m.group(1).strip() if m else "un mot ambigu"
        return PlanParole("AMBIGU", reg, 0, {"COLLISIONS": coll})

    # 3. OUT_OF_CORE (ironie / contrefactuel / focus)
    if st == "OUT_OF_CORE":
        m = re.search(r"\(([^)]+)\)\s*:\s*(.+?)\.?$", preuve.synthese_niveau0)
        cat_ooc = m.group(1) if m else "hors noyau"
        raison = m.group(2) if m else preuve.synthese_niveau0
        cat_fr = {
            "IRONY": "de l'ironie",
            "COUNTERFACTUAL": "un scénario contrefactuel",
            "INFO_FOCUS": "un contraste d'emphase",
        }.get(cat_ooc, cat_ooc.lower())
        return PlanParole("OUT_OF_CORE", reg, 0, {"CATEGORIE_OOC": cat_fr, "RAISON": _low_first(raison)})

    # 4. Solveurs Formels V17 (Poséidon / Hadès / SymPy)
    if org.startswith("Logomate_V17/"):
        _V17_NOMS = {
            "Poseidon_Simplex": "le solveur Poséidon",
            "Hades_CDCL_T": "le solveur Hadès",
            "SymPy_Exact": "le calcul symbolique exact",
        }
        raw_org = org.split("/", 1)[1]
        organe_nom = _V17_NOMS.get(raw_org, raw_org.replace("_", " "))
        donnees = det.get("donnees") or {}
        resume = (preuve.faits_prouves[0] if preuve.faits_prouves else preuve.synthese_niveau0).strip().rstrip(".")
        val_opt, aff_str, crit = _format_affectation_lp(donnees, resume=resume)
        # Nettoyer les zéros superflus et dicts Python bruts dans RESUME
        resume_clean = re.sub(r"(\d+)\.000000\b", r"\1", resume)
        resume_clean = re.sub(r"\|\s*\{[^}]+\}", f"avec {aff_str}" if aff_str else "", resume_clean).strip()
        if not crit:
            crit = _extract_numbers_from_text(resume_clean)[:3]

        slots = {"ORGANE": organe_nom, "RESUME": _low_first(resume_clean)}
        if val_opt:
            slots["VALEUR"] = val_opt
        if aff_str:
            slots["AFFECTATION"] = aff_str
        acte = "OPTIMAL_FORMEL" if st == "OPTIMAL" else ("REFUTE_FORMEL" if st == "REFUTE" else "PROUVE_FORMEL")
        return PlanParole(acte, reg, sig, slots, valeurs_critiques=crit)

    # 5. Traducteur_Sens -> Trame Unifiée (18 domaines)
    if org.startswith("Traducteur_Sens/"):
        dom = org.split("/", 1)[1].lower().replace("_", " ")
        ex = det.get("exec") or {}
        res_str = str(ex.get("result") or "")
        proofs = [str(p) for p in (ex.get("proof") or []) if p]
        slots = {"DOMAINE": dom, "VALEUR": res_str}
        if proofs:
            slots["DETAIL"] = _low_first(proofs[0].rstrip("."))
        return PlanParole("TRADUCTEUR_RESULTAT", reg, 1, slots, valeurs_critiques=[res_str] if res_str else [])

    # 6. Substrat Conceptuel 2D (.mmap M+/M-) ou Apprentissage 1-shot 0-LLM
    if org == "Substrat_Conceptuel_2D_Mmap" or org.startswith("Apprentissage_0LLM/"):
        chaine = det.get("chaine_2d")
        est_nouveau = org.startswith("Apprentissage_0LLM/")
        if chaine is not None and getattr(chaine, "fiches_actives", None):
            if chaine.verdict == "REFUTE":
                f0 = chaine.fiches_actives[0]
                suj = _nettoyer_nom_concept(f0.concept)
                realite = _nettoyer_clause_cddi(f0.vertical.dimensions + f0.vertical.determinants, max_items=2)
                realite = _strip_redundant_subject(realite, suj)
                slots = {
                    "SUJET": suj,
                    "SUJET_DEF": morpho.art_def(suj),
                    "FAUSSE_IDEE": _low_first(chaine.brule_declenche.rstrip(".")),
                    "REALITE": _preparer_coeur_nominal(realite, morpho),
                }
                return PlanParole("REFUTE_2D", reg, -1, slots)

            if chaine.mode_croisement and len(chaine.fiches_actives) >= 2:
                fa, fb = chaine.fiches_actives[0], chaine.fiches_actives[1]
                suj_a, suj_b = _nettoyer_nom_concept(fa.concept), _nettoyer_nom_concept(fb.concept)
                def_a = _nettoyer_clause_cddi(fa.vertical.dimensions, max_items=2) or _nettoyer_clause_cddi(fa.vertical.determinants, max_items=2)
                def_b = _nettoyer_clause_cddi(fb.vertical.dimensions, max_items=2) or _nettoyer_clause_cddi(fb.vertical.determinants, max_items=2)
                def_a = _preparer_coeur_nominal(_strip_redundant_subject(def_a, suj_a), morpho)
                def_b = _preparer_coeur_nominal(_strip_redundant_subject(def_b, suj_b), morpho)
                det_a = _nettoyer_clause_cddi(fa.vertical.determinants, max_items=2)
                det_b = _nettoyer_clause_cddi(fb.vertical.determinants, max_items=2)
                slots = {
                    "SUJET_A": suj_a,
                    "SUJET_A_DEF": morpho.art_def(suj_a),
                    "SUJET_B": suj_b,
                    "SUJET_B_DEF": morpho.art_def(suj_b),
                    "DEF_A": def_a,
                    "DEF_B": def_b,
                }
                sec: List[Tuple[str, Dict[str, str]]] = []
                if det_a and det_b and _toks_chevauchement(det_a, def_a) < 0.55 and not _est_proposition_principale(det_a):
                    sec.append((
                        "CLAUSE_DIFFERENCE",
                        {
                            "SUJET_A": morpho.art_def(suj_a),
                            "DET_A": _preparer_coeur_nominal(_low_first(det_a), morpho),
                            "SUJET_B": morpho.art_def(suj_b),
                            "DET_B": _preparer_coeur_nominal(_low_first(det_b), morpho),
                        },
                    ))
                return PlanParole("COMPARAISON_2D", reg, 1, slots, clauses_secondaires=sec)

            f0 = chaine.fiches_actives[0]
            suj = _nettoyer_nom_concept(f0.concept)
            dims_raw = _nettoyer_clause_cddi(f0.vertical.dimensions, max_items=2)
            dets_raw = _nettoyer_clause_cddi(f0.vertical.determinants, max_items=2)
            inds_raw = _nettoyer_clause_cddi(f0.vertical.indicateurs, max_items=2)
            coeur_raw = _strip_redundant_subject(dims_raw or dets_raw or inds_raw, suj)
            slots = {
                "SUJET": suj,
                "SUJET_DEF": morpho.art_def(suj),
                "PRONOM": morpho.pronom_sujet(suj),
                "ECHELLE": _ECHELLE_LABELS.get(f0.echelle, f0.echelle.lower()),
            }
            if _est_proposition_principale(coeur_raw):
                slots["PHRASE_DEF"] = _cap_first(coeur_raw)
            else:
                slots["COEUR"] = _preparer_coeur_nominal(coeur_raw, morpho)
            coeur_clean = slots.get("COEUR") or slots.get("PHRASE_DEF", "")
            sec = []
            if dets_raw and _toks_chevauchement(dets_raw, coeur_clean) < 0.55:
                if _est_proposition_principale(dets_raw):
                    slots["MECANISME"] = _low_first(dets_raw)
                else:
                    slots["DETERMINANT"] = _preparer_coeur_nominal(_low_first(dets_raw), morpho)
            if inds_raw and _toks_chevauchement(inds_raw, coeur_clean) < 0.55 and _toks_chevauchement(inds_raw, dets_raw) < 0.55:
                if _est_proposition_principale(inds_raw):
                    sec.append(("CLAUSE_LIEN_CAUSAL", {"LIEN": _low_first(inds_raw)}))
                else:
                    slots["INDICATEUR"] = _preparer_coeur_nominal(_low_first(inds_raw), morpho)
            base_blob = f"{coeur_clean} {dets_raw} {inds_raw}"
            if f0.horizontal:
                h_txt = _humaniser_lien_horizontal(f0.horizontal[0], suj)
                if _toks_chevauchement(h_txt, base_blob) < 0.50:
                    sec.append(("CLAUSE_LIEN_CAUSAL", {"LIEN": _low_first(h_txt)}))
            if f0.brules:
                b_txt = f0.brules[0].rstrip(".")
                if _toks_chevauchement(b_txt, base_blob) < 0.55:
                    sec.append(("CLAUSE_GARDE_BRULE", {"PIEGE": _low_first(b_txt)}))
            return PlanParole("CONCEPT_SIMPLE", reg, 1, slots, clauses_secondaires=sec)

        # Cas Apprentissage_0LLM (raw_2d / synthese_niveau0)
        raw_s = preuve.synthese_niveau0
        m_c = re.match(r"^([^(]+?)\s*\(([A-Z]+)\)\s*:\s*(.+)$", raw_s)
        sujet_n = _nettoyer_nom_concept(m_c.group(1).strip() if m_c else _clean_sujet_question(preuve.question_brute))
        ech_n = m_c.group(2).strip() if m_c else "MATERIEL"
        corps_n = m_c.group(3).strip().rstrip(".") if m_c else raw_s
        dims_m = re.search(r"dimensions=([^;]+)", corps_n)
        dets_m = re.search(r"déterminants=([^;]+)", corps_n)
        coeur_n = (dims_m.group(1).strip() if dims_m else corps_n).rstrip(".")
        coeur_raw_n = _strip_redundant_subject(coeur_n, sujet_n)
        slots = {
            "SUJET": sujet_n,
            "SUJET_DEF": morpho.art_def(sujet_n),
            "PRONOM": morpho.pronom_sujet(sujet_n),
            "ECHELLE": _ECHELLE_LABELS.get(ech_n, ech_n.lower()),
        }
        if _est_proposition_principale(coeur_raw_n):
            slots["PHRASE_DEF"] = _cap_first(coeur_raw_n)
        else:
            slots["COEUR"] = _preparer_coeur_nominal(coeur_raw_n, morpho)
        coeur_n = slots.get("COEUR") or slots.get("PHRASE_DEF", "")
        if dets_m:
            det_s = dets_m.group(1).strip().rstrip(".")
            if _toks_chevauchement(det_s, coeur_n) < 0.55:
                if _est_proposition_principale(det_s):
                    slots["MECANISME"] = _low_first(det_s)
                else:
                    slots["DETERMINANT"] = _preparer_coeur_nominal(_low_first(det_s), morpho)
        return PlanParole("CONCEPT_APPRIS" if est_nouveau else "CONCEPT_SIMPLE", reg, 1, slots)

    # 7. 10 Cartouches C99 (`alix_core.dll` : Quant #10, Alg32, Laudan #9, Lucifer)
    if org == "C_Alix_Core_10_Cartouches":
        rc = det.get("c_core") or {}
        ql = rc.get("quant_law") or {}
        pl = rc.get("plural") or {}
        chains = rc.get("chains") or []
        tensions = rc.get("tensions") or []
        luc = rc.get("lucifer") or {}
        sec = []

        # Alerte Lucifer Nœud D éventuelle
        sigs_d = luc.get("node_d_signals") or []
        if sigs_d:
            sec.append(("CLAUSE_LUCIFER", {"SIGNAL": _low_first(sigs_d[0].get("label", "cadre discursif détecté"))}))

        # 7A. Loi Quantitative (#10)
        if ql.get("matched"):
            dir_txt, proof_str = _formuler_direction_quant(ql)
            formula = str(ql.get("formula") or "").strip()
            loi_raw = str(ql.get("law_name") or "loi physique").strip()
            slots = {
                "LOI": morpho.art_def(loi_raw),
                "FORMULE": formula,
                "CONDITION": _low_first(str(ql.get("ceteris_paribus") or "conditions constantes").strip()),
                "PREUVE": proof_str,
                "DIRECTION": _low_first(dir_txt),
                "EFFET": str(ql.get("effect_var") or "la grandeur").strip(),
            }
            crit = [x for x in (formula, proof_str) if x]
            acte = "LOI_QUANT_REFUTE" if ql.get("consistency") == "REFUTE_SIGN" else "LOI_QUANT_PROUVE"
            return PlanParole(acte, reg, -1 if acte == "LOI_QUANT_REFUTE" else 1, slots, clauses_secondaires=sec, valeurs_critiques=crit)

        # 7B. Conflit Pluraliste Laudan (#9)
        if pl.get("is_pluralist") and pl.get("conflict_detected"):
            pos_a = [morpho.art_def(e["frame"]) for e in pl.get("entries", []) if e.get("seat") in ("SEAT_ACTIVE", "SEAT_PROBATION") and e.get("stance", 0) > 0]
            neg_a = [morpho.art_def(e["frame"]) for e in pl.get("entries", []) if e.get("seat") in ("SEAT_ACTIVE", "SEAT_PROBATION") and e.get("stance", 0) < 0]
            arene_raw = str(pl.get("arena") or "ce domaine").strip()
            slots = {
                "ARENE": morpho.art_def(arene_raw),
                "POLE_POS": ", ".join(pos_a[:3]) or "le pôle favorable",
                "POLE_NEG": ", ".join(neg_a[:3]) or "le pôle critique",
            }
            return PlanParole("CONFLIT_LAUDAN", reg, 0, slots, clauses_secondaires=sec)

        # 7C. Chaînes causales Alg32 (#2 / #8)
        if chains:
            c0 = chains[0]
            v1 = _REL_VERBES.get(c0.get("rel1", ""), ("est relié à",))[0]
            if c0.get("hops", 1) == 1:
                ch_txt = f"{morpho.art_def(c0['src'])} {v1} {morpho.art_def(c0['dst'])}"
            else:
                v2 = _REL_VERBES.get(c0.get("rel2", ""), ("mène à",))[0]
                ch_txt = f"{morpho.art_def(c0['src'])} {v1} {morpho.art_def(c0['mid'])}, qui à son tour {v2} {morpho.art_def(c0['dst'])}"
            if tensions:
                sec.append(("CLAUSE_TENSION", {"AXE_A": tensions[0]["a"], "AXE_B": tensions[0]["b"]}))
            conf = float(rc.get("confidence", 0.5))
            niveau_conf = "solide" if conf >= 0.75 else "plausible"
            slots = {"CHAINE": _low_first(ch_txt), "NIVEAU_CONF": niveau_conf}
            return PlanParole("CHAINE_CAUSALE_C99", reg, 1, slots, clauses_secondaires=sec)

    # 8. ABSTENTION souveraine (zéro invention — avec signalement Lucifer/F9 si détecté!)
    sujet_abst = _clean_sujet_question(preuve.requete_cherche or preuve.question_normalisee or preuve.question_brute)
    sec_abst: List[Tuple[str, Dict[str, str]]] = []
    if preuve.alertes_lucifer:
        sec_abst.append(("CLAUSE_LUCIFER", {"SIGNAL": _low_first(preuve.alertes_lucifer[0])}))
    return PlanParole("ABSTENTION", reg, 0, {"SUJET": sujet_abst}, clauses_secondaires=sec_abst)


# ==============================================================================
# 4. BOUCHE VIVANTE `.MMAP` — MÉMOIRE PERMANENTE + COLLOCATIONS + ÉCOLE 1-SHOT
# ==============================================================================

@dataclass
class ConstructionParole:
    cid: str
    acte: str
    registre: str
    patron: str
    slots_requis: List[str]
    polarite: int
    score_mplus: float = 1.0
    brule_mneg: int = 0
    slot_pos: int = -1
    source: str = "ECOLE"
    utilisations: int = 0


def _make_cid(acte: str, registre: str, patron: str) -> str:
    h = hashlib.blake2b(f"{acte}|{registre}|{patron.strip()}".encode("utf-8"), digest_size=6).hexdigest()
    return f"C_{acte[:8]}_{registre}_{h}"


def _extract_slot_names(patron: str) -> List[str]:
    return list(dict.fromkeys(re.findall(r"\{([A-Z0-9_]+)\}", patron)))


class BoucheVivanteMmap:
    """Organe de parole vivant 100 % 0-token adossé à `.mmap` (`M+`/`M-`) et SQLite WAL."""

    def __init__(
        self,
        store_dir: pathlib.Path | str,
        dim: int = 256,
        max_slots: int = 16384,
    ):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.dim = dim
        self.max_slots = max_slots

        self.mmap_pos_path = self.store_dir / "bouche_mpos.mmap"
        self.mmap_neg_path = self.store_dir / "bouche_mneg.mmap"
        self.db_path = self.store_dir / "bouche_vivante.sqlite"

        self.encoder = MorphoLexicalEncoder256(dim=dim, seed=202699)
        self.mem_pos = MemoireHopfieldMmap(self.mmap_pos_path, dim=dim, max_slots=max_slots)
        self.mem_neg = MemoireHopfieldMmap(self.mmap_neg_path, dim=dim, max_slots=max_slots)

        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._init_db()

        self.morpho = MorphologieFR(self._conn)
        self.constructions_by_acte: Dict[str, List[ConstructionParole]] = collections.defaultdict(list)
        self.constructions_by_id: Dict[str, ConstructionParole] = {}
        self.collocations: Dict[Tuple[str, str], Tuple[float, int]] = {}  # (w1, w2) -> (log_score, count_qc)
        self._recent_cids: collections.deque[str] = collections.deque(maxlen=10)
        self.last_trace: Dict[str, Any] = {}

        self._reload_ram()

    def _init_db(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS lexique_morpho (
                lemme TEXT PRIMARY KEY,
                genre TEXT NOT NULL,
                h_aspire INTEGER NOT NULL DEFAULT 0,
                pos TEXT NOT NULL DEFAULT 'n',
                pluriel TEXT NOT NULL DEFAULT '',
                freq_m INTEGER NOT NULL DEFAULT 0,
                freq_f INTEGER NOT NULL DEFAULT 0,
                source TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS collocations_fr (
                w1 TEXT NOT NULL,
                w2 TEXT NOT NULL,
                count_fr INTEGER NOT NULL DEFAULT 0,
                count_qc INTEGER NOT NULL DEFAULT 0,
                log_score REAL NOT NULL DEFAULT 0.0,
                PRIMARY KEY (w1, w2)
            );
            CREATE TABLE IF NOT EXISTS constructions_parole (
                cid TEXT PRIMARY KEY,
                acte TEXT NOT NULL,
                registre TEXT NOT NULL,
                patron TEXT NOT NULL,
                slots_requis TEXT NOT NULL,
                polarite INTEGER NOT NULL DEFAULT 0,
                score_mplus REAL NOT NULL DEFAULT 1.0,
                brule_mneg INTEGER NOT NULL DEFAULT 0,
                slot_pos INTEGER NOT NULL DEFAULT -1,
                source TEXT NOT NULL DEFAULT 'ECOLE',
                utilisations INTEGER NOT NULL DEFAULT 0,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS journal_ecole (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts REAL NOT NULL,
                cycle TEXT NOT NULL,
                action TEXT NOT NULL,
                detail TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_cons_acte ON constructions_parole(acte, brule_mneg);
            """
        )
        self._conn.commit()

    def _reload_ram(self) -> None:
        self.constructions_by_acte.clear()
        self.constructions_by_id.clear()
        for row in self._conn.execute(
            """
            SELECT cid, acte, registre, patron, slots_requis, polarite,
                   score_mplus, brule_mneg, slot_pos, source, utilisations
            FROM constructions_parole
            """
        ):
            cp = ConstructionParole(
                cid=row[0],
                acte=row[1],
                registre=row[2],
                patron=row[3],
                slots_requis=json.loads(row[4]),
                polarite=int(row[5]),
                score_mplus=float(row[6]),
                brule_mneg=int(row[7]),
                slot_pos=int(row[8]),
                source=row[9],
                utilisations=int(row[10]),
            )
            self.constructions_by_id[cp.cid] = cp
            self.constructions_by_acte[cp.acte].append(cp)

        self.collocations.clear()
        for w1, w2, log_sc, c_qc in self._conn.execute(
            "SELECT w1, w2, log_score, count_qc FROM collocations_fr"
        ):
            self.collocations[(w1, w2)] = (float(log_sc), int(c_qc))
        self.morpho._load_ram()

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
        actives = sum(1 for c in self.constructions_by_id.values() if not c.brule_mneg)
        brulees = sum(1 for c in self.constructions_by_id.values() if c.brule_mneg)
        par_acte = collections.Counter(c.acte for c in self.constructions_by_id.values() if not c.brule_mneg)
        par_reg = collections.Counter(c.registre for c in self.constructions_by_id.values() if not c.brule_mneg)
        return {
            "tokens_vocab": 0,
            "lexique_morpho": len(self.morpho.genres),
            "collocations_fr_qc": len(self.collocations),
            "constructions_actives_mpos": actives,
            "constructions_brulees_mneg": brulees,
            "mmap_pos_slots": int(self.mem_pos.count),
            "mmap_neg_slots": int(self.mem_neg.count),
            "par_registre": dict(par_reg),
            "par_acte": dict(par_acte),
        }

    # ------------------------------------------------------------------
    # APPRENTISSAGE 1-COUP & ÉCOLE CONTINUE (M+ / M-)
    # ------------------------------------------------------------------

    def apprendre_construction(
        self,
        acte: str,
        registre: str,
        patron: str,
        polarite: int = 0,
        slots_requis: Optional[List[str]] = None,
        source: str = "ECOLE_MACHINE",
        score_mplus: float = 1.0,
        commit: bool = True,
    ) -> ConstructionParole:
        acte = acte.strip().upper()
        registre = registre.strip().upper()
        patron = patron.strip()
        slots = list(slots_requis) if slots_requis is not None else _extract_slot_names(patron)
        cid = _make_cid(acte, registre, patron)
        now = time.time()

        if cid in self.constructions_by_id:
            cp = self.constructions_by_id[cid]
            cp.score_mplus = min(5.0, max(cp.score_mplus, score_mplus) + 0.15)
            cp.brule_mneg = 0
            self._conn.execute(
                "UPDATE constructions_parole SET score_mplus=?, brule_mneg=0, updated_at=? WHERE cid=?",
                (cp.score_mplus, now, cid),
            )
            if commit:
                self._conn.commit()
            return cp

        vec = self.encoder.encode(f"{acte} {registre} {patron}")
        slot_pos = self.mem_pos.graver_1shot(vec, vec, sign=+1.0, init_B=float(score_mplus))
        cp = ConstructionParole(
            cid=cid,
            acte=acte,
            registre=registre,
            patron=patron,
            slots_requis=slots,
            polarite=int(polarite),
            score_mplus=float(score_mplus),
            brule_mneg=0,
            slot_pos=int(slot_pos),
            source=source,
            utilisations=0,
        )
        self._conn.execute(
            """
            INSERT INTO constructions_parole
                (cid, acte, registre, patron, slots_requis, polarite, score_mplus,
                 brule_mneg, slot_pos, source, utilisations, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0, ?, ?, 0, ?, ?)
            """,
            (cid, acte, registre, patron, json.dumps(slots), int(polarite), float(score_mplus), int(slot_pos), source, now, now),
        )
        if commit:
            self._conn.commit()
        self.constructions_by_id[cid] = cp
        self.constructions_by_acte[acte].append(cp)
        return cp

    def bruler_construction(self, cid_ou_texte: str, raison: str = "STYLE_REJETE") -> Dict[str, Any]:
        """Règle du Feu stylistique (`M-`) : brûle une tournure raide/robotique définitivement."""
        now = time.time()
        burned_cid = None
        if cid_ou_texte in self.constructions_by_id:
            cp = self.constructions_by_id[cid_ou_texte]
            cp.brule_mneg = 1
            burned_cid = cp.cid
            self._conn.execute(
                "UPDATE constructions_parole SET brule_mneg=1, updated_at=? WHERE cid=?",
                (now, cp.cid),
            )
            vec = self.encoder.encode(f"{cp.acte} {cp.registre} {cp.patron}")
        else:
            vec = self.encoder.encode(cid_ou_texte)

        slot_neg = self.mem_neg.graver_1shot(vec, vec, sign=-1.0, init_B=2.0)
        self._conn.execute(
            "INSERT INTO journal_ecole (ts, cycle, action, detail) VALUES (?, ?, ?, ?)",
            (now, "M_NEG", "BRULE_STYLE", f"{burned_cid or cid_ou_texte[:80]} | {raison}"),
        )
        self._conn.commit()
        return {"status": "BRULE_MNEG", "cid": burned_cid, "slot_neg": int(slot_neg)}

    def renforcer_construction(self, cid: str, delta: float = 0.25) -> None:
        cp = self.constructions_by_id.get(cid)
        if cp is None:
            return
        cp.score_mplus = min(5.0, cp.score_mplus + delta)
        self._conn.execute(
            "UPDATE constructions_parole SET score_mplus=?, updated_at=? WHERE cid=?",
            (cp.score_mplus, time.time(), cid),
        )
        self._conn.commit()

    def _enregistrer_collocations_texte(self, texte: str, is_qc: bool = True) -> None:
        mots = _mots_surface(texte)
        if len(mots) < 2:
            return
        for a, b in zip(mots, mots[1:]):
            old_sc, old_qc = self.collocations.get((a, b), (0.0, 0))
            new_qc = old_qc + (1 if is_qc else 0)
            new_sc = max(old_sc, math.log1p(new_qc + 2))
            self.collocations[(a, b)] = (new_sc, new_qc)
            self._conn.execute(
                """
                INSERT INTO collocations_fr (w1, w2, count_fr, count_qc, log_score)
                VALUES (?, ?, 1, ?, ?)
                ON CONFLICT(w1, w2) DO UPDATE SET
                    count_fr = collocations_fr.count_fr + 1,
                    count_qc = collocations_fr.count_qc + ?,
                    log_score = MAX(collocations_fr.log_score, ?)
                """,
                (a, b, 1 if is_qc else 0, new_sc, 1 if is_qc else 0, new_sc),
            )

    def enseigner_correction(
        self,
        preuve: Any,
        bonne_formulation: str,
        mauvaise_cid: Optional[str] = None,
        mauvaise_sortie: Optional[str] = None,
        registre_force: Optional[str] = None,
        cycle: str = "CORRECTION_1SHOT",
    ) -> Dict[str, Any]:
        """Délexicalise en 1 coup une bonne formulation en construction réutilisable (0 token) !

        Remplace chaque valeur concrète de `preuve` présente dans `bonne_formulation`
        par son slot typé `{SLOT}`, brûle la mauvaise tournure en `M-`, grave la nouvelle
        en `M+`, et enrichit les collocations FR/QC permanentes.
        """
        plan = extraire_plan_parole(preuve, self.morpho)
        reg = (registre_force or plan.registre).upper()
        patron = bonne_formulation.strip()

        # Remplacer les valeurs concrètes des slots les plus longues d'abord pour éviter les collisions partielles
        # Ignorer les slots trop courts (< 2 car) sauf VALEUR
        items = sorted(
            ((k, v) for k, v in plan.slots.items() if v and (len(v) >= 2 or k == "VALEUR")),
            key=lambda kv: -len(kv[1]),
        )
        used_slots: List[str] = []
        for k, v in items:
            if k in ("PRONOM",):
                continue
            # Match insensible à la casse initiale
            pat_re = re.compile(re.escape(v), re.IGNORECASE)
            if pat_re.search(patron):
                patron = pat_re.sub(f"{{{k}}}", patron, count=1)
                used_slots.append(k)

        if not used_slots:
            return {
                "status": "NON_DELEXICALISE",
                "raison": "Aucun slot ancré de PreuveAmont retrouvé dans la formulation (risque de perroquetage).",
                "slots_disponibles": plan.slots,
            }

        # Brûler l'ancienne si fournie
        brule_info = None
        if mauvaise_cid:
            brule_info = self.bruler_construction(mauvaise_cid, raison=f"REMPLACE_PAR_{cycle}")
        elif mauvaise_sortie:
            brule_info = self.bruler_construction(mauvaise_sortie, raison=f"REMPLACE_PAR_{cycle}")

        # Graver la nouvelle construction abstraite en M+ (bonus fort car enseignée explicitement!)
        cp = self.apprendre_construction(
            acte=plan.acte,
            registre=reg,
            patron=patron,
            polarite=plan.polarite,
            slots_requis=used_slots,
            source=cycle,
            score_mplus=2.4,
            commit=False,
        )
        self._enregistrer_collocations_texte(bonne_formulation, is_qc=(reg in ("R1", "R2")))
        self._conn.execute(
            "INSERT INTO journal_ecole (ts, cycle, action, detail) VALUES (?, ?, ?, ?)",
            (time.time(), cycle, "GRAVE_CORRECTION", f"{cp.cid} | {cp.acte} ({reg}) -> {cp.patron}"),
        )
        self._conn.commit()
        return {
            "status": "GRAVE_1SHOT",
            "cid": cp.cid,
            "acte": cp.acte,
            "registre": reg,
            "patron": cp.patron,
            "slots_requis": cp.slots_requis,
            "brule": brule_info,
        }

    # ------------------------------------------------------------------
    # SCOREUR DE FLUIDITÉ 0-TOKEN (COLLOCATIONS + M+ / M- + ANTI-RÉPÉTITION)
    # ------------------------------------------------------------------

    def score_fluidite(self, texte: str, registre: str) -> float:
        mots = _mots_surface(texte)
        if len(mots) < 3:
            return -5.0
        total = 0.0
        hits = 0
        qc_hits = 0
        for a, b in zip(mots, mots[1:]):
            entry = self.collocations.get((a, b))
            if entry is not None:
                sc, c_qc = entry
                total += sc
                hits += 1
                if c_qc > 0:
                    qc_hits += 1
            else:
                total -= 0.15  # légère pénalité sur bigrammes totalement inconnus

        n_bi = max(1, len(mots) - 1)
        mean_col = total / n_bi
        cov = hits / n_bi

        # Bonus cadence QC si R1/R2
        qc_bonus = (0.35 * (qc_hits / n_bi)) if registre in ("R1", "R2") else 0.0

        # Pénalité jonctions moches ou répétitions immédiates de mots
        pen = 0.0
        for a, b in zip(mots, mots[1:]):
            if a == b and a not in ("ben", "très"):
                pen += 1.5
        if re.search(r"\b(de le|de les|à le|à les|que il|que elle|de un|de une)\b", texte, re.I):
            pen += 2.0
        if "dimensions=" in texte or "déterminants=" in texte or "--[" in texte or "{'" in texte:
            pen += 5.0

        # Longueur harmonieuse (idéal : 12 à 55 mots)
        nm = len(mots)
        if nm < 6:
            pen += 0.6
        elif nm > 75:
            pen += 0.03 * (nm - 75)

        return round(mean_col + 1.2 * cov + qc_bonus - pen, 4)

    def _repulsion_mneg(self, texte: str) -> float:
        if self.mem_neg.count == 0:
            return 0.0
        v = self.encoder.encode(texte)
        sims = self.mem_neg.keys[: self.mem_neg.count] @ v
        sim = float(np.max(sims)) if len(sims) > 0 else 0.0
        return 3.0 * sim if sim > 0.82 else 0.0

    # ------------------------------------------------------------------
    # RÉALISATION AVAL MULTI-CANDIDATS (`habiller_preuve_amont`)
    # ------------------------------------------------------------------

    def _render_patron(self, patron: str, slots: Dict[str, str]) -> Optional[str]:
        needed = _extract_slot_names(patron)
        if any(k not in slots or not str(slots[k]).strip() for k in needed):
            return None
        txt = patron
        for k in needed:
            txt = txt.replace(f"{{{k}}}", str(slots[k]).strip())
        return txt

    def verbaliser_preuve(self, preuve: Any, verifier_signe_fn: Any = None) -> Tuple[str, Dict[str, Any]]:
        """Produit une réponse naturelle en français/québécois (0 token, < 3 ms) pour `PreuveAmont`."""
        t0 = time.perf_counter()
        plan = extraire_plan_parole(preuve, self.morpho)

        # Contrat machine strict pour ACTION_PC
        if plan.acte == "ACTION_PC":
            return plan.slots["ACTION_JSON"], {
                "niveau_bouche": "VIVANTE_MMAP_0TOKEN",
                "tokens_bouche": 0,
                "acte": "ACTION_PC",
                "registre": plan.registre,
                "elapsed_bouche_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "invariance_ok": True,
            }

        # Contrat strict pour sorties opérationnelles exactes (calculateurs, documents QC, playbooks)
        if plan.acte == "OPERATIONNEL_DIRECT":
            cand = plan.slots["CONTENU_OPERATIONNEL"]
            ok_s = True
            if verifier_signe_fn is not None:
                ok_s, _ = verifier_signe_fn(preuve, cand)
            return cand, {
                "niveau_bouche": "VIVANTE_MMAP_0TOKEN",
                "tokens_bouche": 0,
                "acte": "OPERATIONNEL_DIRECT",
                "registre": plan.registre,
                "elapsed_bouche_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "invariance_ok": ok_s,
            }

        # Réponse pratique ancrée dans MemoirePratiqueMmap (déjà en voix Alix FR/QC 50/50, vérifiée signe + fluidité)
        if plan.acte == "PRATIQUE_DIRECT":
            cand = self.morpho.nettoyer_surface_fr(plan.slots["REPONSE_PRATIQUE"])
            ok_s = True
            if verifier_signe_fn is not None:
                ok_s, _ = verifier_signe_fn(preuve, cand)
            flu = self.score_fluidite(cand, plan.registre)
            return cand, {
                "niveau_bouche": "VIVANTE_MMAP_0TOKEN",
                "tokens_bouche": 0,
                "acte": "PRATIQUE_DIRECT",
                "registre": plan.registre,
                "score_fluidite": round(flu, 3),
                "elapsed_bouche_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "invariance_ok": ok_s,
            }

        # Récupérer toutes les constructions actives compatibles pour cet acte
        pool = [c for c in self.constructions_by_acte.get(plan.acte, []) if not c.brule_mneg]
        # Si aucune sur CONCEPT_APPRIS, repli propre sur CONCEPT_SIMPLE
        if not pool and plan.acte == "CONCEPT_APPRIS":
            pool = [c for c in self.constructions_by_acte.get("CONCEPT_SIMPLE", []) if not c.brule_mneg]

        # Trier par compatibilité registre + score M+
        exact_reg = [c for c in pool if c.registre == plan.registre]
        fallback_r2 = [c for c in pool if c.registre == "R2" and c.registre != plan.registre]
        other_reg = [c for c in pool if c.registre not in (plan.registre, "R2")]
        ordered_pool = exact_reg + fallback_r2 + other_reg

        # Préparer les clauses secondaires disponibles (lien causal, alerte Lucifer, mise en garde BRULE...)
        sec_renders: List[str] = []
        for sec_acte, sec_slots in plan.clauses_secondaires[:2]:
            sec_pool = [c for c in self.constructions_by_acte.get(sec_acte, []) if not c.brule_mneg]
            sec_pool.sort(key=lambda c: (c.registre == plan.registre, c.score_mplus), reverse=True)
            for sc in sec_pool:
                r_sec = self._render_patron(sc.patron, sec_slots)
                if r_sec:
                    sec_renders.append(r_sec)
                    break

        candidats: List[Tuple[float, str, ConstructionParole, float]] = []
        for cp in ordered_pool[:24]:
            # Filtre polarité strict
            if plan.polarite != 0 and cp.polarite != 0 and cp.polarite != plan.polarite:
                continue
            base = self._render_patron(cp.patron, plan.slots)
            if not base:
                continue

            # Composer variante pure + variante enrichie des clauses secondaires si pertinent
            variantes = [base]
            if sec_renders:
                variantes.append(base.rstrip(". ") + ". " + " ".join(sec_renders))

            for idx_v, raw_cand in enumerate(variantes):
                cand = self.morpho.nettoyer_surface_fr(raw_cand)

                # VERROU #1 : Invariance du signe logique
                if verifier_signe_fn is not None:
                    ok_s, _ = verifier_signe_fn(preuve, cand)
                    if not ok_s:
                        continue

                # VERROU #2 : Préservation bit-à-bit des valeurs/formules critiques
                if plan.valeurs_critiques:
                    if not all(vc in cand for vc in plan.valeurs_critiques):
                        continue

                flu = self.score_fluidite(cand, plan.registre)
                rep_mneg = self._repulsion_mneg(cand)
                reg_bonus = 0.85 if cp.registre == plan.registre else (0.25 if cp.registre == "R2" else 0.0)
                hist_pen = 1.1 if cp.cid in self._recent_cids else 0.0
                # Bonus pour richesse explicative quand on inclut un lien causal/Lucifer
                rich_bonus = 0.35 if (idx_v == 1 and sec_renders) else 0.0
                # Bonus spécial si tous les slots riches (ex. AFFECTATION, DETERMINANT) sont exploités
                slot_bonus = 0.22 * len(cp.slots_requis)

                score_total = flu + 0.45 * cp.score_mplus + reg_bonus + rich_bonus + slot_bonus - hist_pen - rep_mneg
                candidats.append((score_total, cand, cp, flu))

        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if not candidats:
            return preuve.synthese_niveau0, {
                "niveau_bouche": "REPLI_NIVEAU_0",
                "tokens_bouche": 0,
                "acte": plan.acte,
                "registre": plan.registre,
                "candidates_evaluated": 0,
                "elapsed_bouche_ms": dt_ms,
                "invariance_ok": True,
            }

        candidats.sort(key=lambda x: x[0], reverse=True)
        best_score, best_txt, best_cp, best_flu = candidats[0]
        self._recent_cids.append(best_cp.cid)
        best_cp.utilisations += 1
        self._conn.execute(
            "UPDATE constructions_parole SET utilisations = utilisations + 1 WHERE cid = ?",
            (best_cp.cid,),
        )
        self._conn.commit()

        meta = {
            "niveau_bouche": "VIVANTE_MMAP_0TOKEN",
            "tokens_bouche": 0,
            "acte": plan.acte,
            "registre": plan.registre,
            "cid": best_cp.cid,
            "source_construction": best_cp.source,
            "score_total": round(best_score, 3),
            "score_fluidite": round(best_flu, 3),
            "candidates_evaluated": len(candidats),
            "elapsed_bouche_ms": dt_ms,
            "invariance_ok": True,
        }
        self.last_trace = meta
        return best_txt, meta

    def synthetiser_multi_fiches(
        self,
        fiches: Sequence[Any],
        lien_central: str = "",
        registre: str = "R2",
    ) -> str:
        """Pilier 4 — Tisse 2 à 4 fiches conceptuelles 2D en un paragraphe fluide FR/QC 50/50 (0 token)."""
        valides = [f for f in fiches if f is not None and getattr(f, "concept", None)][:4]
        if not valides:
            return ""
        amorce = {
            "R1": "Si on met les morceaux ensemble : ",
            "R2": "En reliant ces notions entre elles : ",
            "R3": "Synthèse transversale : ",
            "R4": "Pour voir comment tout ça se tient : ",
        }.get(registre.upper(), "En reliant ces notions entre elles : ")
        phrases: List[str] = []
        connecteurs = ["D'abord,", "Ensuite,", "De son côté,", "Enfin,"]
        for idx, f in enumerate(valides):
            suj = self.morpho.art_def(re.sub(r"\s*\([^)]*\)", "", f.concept).strip() or f.concept)
            coeur = (f.vertical.dimensions[0] if getattr(f.vertical, "dimensions", None) else f.vertical.to_text()).strip().rstrip(".")
            if idx == 0:
                phrases.append(f"{amorce}{suj}, c'est {_low_first(coeur)}.")
            else:
                conn = connecteurs[min(idx, len(connecteurs) - 1)]
                phrases.append(f"{conn} {suj} touche à {_low_first(coeur)}.")
        if lien_central:
            phrases.append(f"Le fil conducteur entre eux : {_low_first(lien_central.rstrip('.'))}.")
        return self.morpho.nettoyer_surface_fr(" ".join(phrases))
