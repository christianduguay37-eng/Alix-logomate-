#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Espace de Travail de Liaison Dynamique (EWLD · 100 % sur C: · 0 token · 0 GPU).

Implémente exactement la mécanique humaine de réflexion :
  On ne mobilise JAMAIS un million de fiches en même temps.
  Selon l'énoncé, Alix assemble un MINI-MONDE ACTIF (~15-40 arêtes) dans `MoteurDeductifCausal v10`
  en tissant ensemble :
    1) Les faits/contraintes de l'énoncé lui-même (positifs, négatifs, règles "si A alors B"),
    2) Les liens horizontaux des top-fiches du substrat 1M (`SubstratConceptuelMmap`),
    3) Le voisinage ciblé (1-2 sauts) des 3,45M d'arêtes locales (`alix_causal_backend_v10.db` + ConceptNet),
    4) Les lois générales courtes de `cathedrale_generics_atomic.db` (1,30M propositions FTS5).

Puis elle exécute le mouvement demandé par l'énoncé sur ce mini-monde tissé :
  - `DIAGNOSTIC_ABDUCTION` (← + ⊥) : remonte aux causes d'une panne/symptôme et ÉLIMINE celles contredites par ce qui fonctionne encore.
  - `SIMULATION_IMPACT` (→) : forke un monde hypothétique et propage une variation (+/-) en cascade multi-sauts.
  - `INTERVENTION_LEVIER` (¬) : trouve les meilleurs leviers de coupure/action en amont d'une cible + effets secondaires.
  - `PONT_HYBRIDE` (↔) : trouve un chemin liant A et B en croisant fiches OR 1M + graphe causal 3,45M (via Dijkstra).
  - `COHERENCE` (⊥) : vérifie les contradictions internes/croisées dans le mini-monde mobilisé.
"""

from __future__ import annotations

import collections
import pathlib
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
for _p in (str(_ORGANE2), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_2d_schema import norm_ascii
from moteur_deductif_causal import MoteurDeductifCausal
from .pont_raisonnement_autonome import GrapheLiaisonLocal, _FR_TO_EN, _norm_node
from .prose_raisonnement_0token import (
    rediger_cascade_prose,
    rediger_diagnostic_prose,
    rediger_intervention_prose,
    rediger_pont_5m_prose,
    rediger_pont_prose,
)


_STOP_CONCEPTS = frozenset({
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou", "mais", "donc",
    "car", "que", "qui", "quoi", "est", "sont", "pas", "plus", "moins", "avec", "sans", "pour",
    "par", "dans", "sur", "sous", "entre", "quel", "quelle", "quels", "quelles", "comment",
    "pourquoi", "quand", "si", "on", "nous", "vous", "je", "tu", "il", "elle", "mon", "ma", "mes",
    "ton", "ta", "tes", "son", "sa", "ses", "ce", "cet", "cette", "ces", "ne", "se", "au", "aux",
    "fait", "faire", "peut", "doit", "etre", "avoir", "marche", "fonctionne", "demarre", "repond",
    "cause", "effet", "lien", "entre", "empecher", "eviter", "obtenir", "augmenter", "diminuer",
    "change", "arrive", "passe", "encore", "toujours", "jamais", "tres", "bien", "mal",
})

_REL_SIGN: Dict[str, int] = {
    "cause": +1, "causes": +1, "entraine": +1, "provoque": +1, "augmente": +1,
    "favorise": +1, "implique": +1, "necessite": +1, "hasprerequisite": +1,
    "diminue": -1, "reduit": -1, "empeche": -1, "inhibe": -1, "bloque": -1,
    "resout": -1, "freine": -1, "oppose_a": -1, "antonym": -1,
}


@dataclass
class MiniMondeTisse:
    """Espace de travail temporaire mobilisé pour UN énoncé (15..45 faits reliés)."""
    moteur: MoteurDeductifCausal
    concepts_cles: List[str]
    nb_fiches_1m: int = 0
    nb_aretes_locales: int = 0
    nb_faits_enonce: int = 0
    fiches_mobilisees: List[str] = field(default_factory=list)
    lois_generiques: List[str] = field(default_factory=list)
    aretes_signees: List[Tuple[str, str, str, int, str]] = field(default_factory=list)


def _extraire_concepts_enonce(texte: str) -> List[str]:
    low = norm_ascii(texte)
    toks = [w for w in re.findall(r"[a-z][a-z0-9_-]{2,}", low) if w not in _STOP_CONCEPTS]
    return list(dict.fromkeys(toks))[:10]


def _extraire_faits_utilisateur(texte: str) -> Tuple[List[Tuple[str, str, str, int]], List[str], List[str]]:
    """Extrait d'un énoncé utilisateur :
       - des liens causaux explicites `(src, rel, dst, signe)`,
       - des états observés EN PANNE / ABSENTS (`neg_obs`),
       - des états observés INTACTS / ACTIFS (`pos_obs`).
    """
    liens: List[Tuple[str, str, str, int]] = []
    neg_obs: List[str] = []
    pos_obs: List[str] = []

    clauses = [c.strip() for c in re.split(r"[.;!?\n]+|\b(?:mais|pourtant|cependant|par\s+contre|alors\s+que|tandis\s+que)\b", texte, flags=re.I) if c.strip()]
    for cl in clauses:
        cl_low = norm_ascii(cl)
        # 1. Lien explicite "A cause/augmente/diminue/empêche/nécessite B (et C)"
        m_rel = re.search(
            r"\b([a-z0-9' -]{2,34}?)\s+(cause|provoque|entraine|augmente|diminue|reduit|empeche|bloque|necessite|implique)\s+([^,.;!?]{2,70})",
            cl_low,
        )
        if m_rel:
            s = _norm_node(m_rel.group(1))
            r = m_rel.group(2)
            # Supporter les objets coordonnés : "panne électrique cause arrêt pompe et arrêt ventilateur"
            objs = [_norm_node(part) for part in re.split(r"\s+(?:et|and)\s+", m_rel.group(3))]
            added_any = False
            for o in objs:
                if s and o and s != o:
                    liens.append((s, r, o, _REL_SIGN.get(r, +1)))
                    added_any = True
            if added_any:
                continue

        # 2. Observation négative ("le char ne démarre pas", "le réseau ne répond pas")
        hits_neg = list(re.finditer(
            r"\b(?:(?:et|ou)\s+)?(?:(?:mes|mon|ma|les|la|le)\s+|l')?([a-z][a-z0-9 -]{2,26}?)\s+(?:ne\s+|n')?(?:demarre(?:nt)?|marche(?:nt)?|fonctionne(?:nt)?|repond(?:ent)?|allume(?:nt)?|charge(?:nt)?|tourne(?:nt)?|passe(?:nt)?)\s+pas\b",
            cl_low,
        ))
        if hits_neg:
            for m_neg in hits_neg:
                ent = _norm_node(m_neg.group(1))
                if ent:
                    neg_obs.append(ent)
            continue

        # 3. Observation positive intacte ("les phares fonctionnent", "le ping passe", "le ventilateur fonctionne")
        m_pos = re.search(
            r"\b(?:(?:et|ou)\s+)?(?:(?:mes|mon|ma|les|la|le)\s+|l')?([a-z][a-z0-9 -]{2,26}?)\s+(?:marche(?:nt)?|fonctionne(?:nt)?|allume(?:nt)?|passe(?:nt)?|repond(?:ent)?|tourne(?:nt)?|sont\s+(?:ok|bons?|allumes?|actifs?))\b",
            cl_low,
        )
        if m_pos and not re.search(r"\b(?:pas|jamais|aucun|rien)\b", cl_low):
            ent = _norm_node(m_pos.group(1))
            if ent:
                pos_obs.append(ent)

    return liens, list(dict.fromkeys(neg_obs)), list(dict.fromkeys(pos_obs))


class EspaceTravailLiaison:
    """Assemble et raisonne sur un mini-monde dynamique tissé à la demande (100 % sur C: · 0 token)."""

    def __init__(self, graphe: GrapheLiaisonLocal, substrat_2d: Any = None) -> None:
        self.graphe = graphe
        self.substrat_2d = substrat_2d
        self._conn_gen: Optional[sqlite3.Connection] = None
        p_gen = self.graphe.bases_dir / "cathedrale_generics_atomic.db"
        if p_gen.exists():
            self._conn_gen = sqlite3.connect(f"file:{p_gen}?mode=ro", uri=True, check_same_thread=False)

    def close(self) -> None:
        if self._conn_gen is not None:
            try:
                self._conn_gen.close()
            except Exception:
                pass

    def chercher_lois_generiques(self, termes: Sequence[str], limit: int = 5) -> List[str]:
        """Interroge les 1,30M propositions générales FTS5 (`cathedrale_generics_atomic.db` sur C:)."""
        if self._conn_gen is None or not termes:
            return []
        cands = []
        for t in termes[:4]:
            nt = _norm_node(t)
            if not nt:
                continue
            cands.append(nt)
            if nt in _FR_TO_EN:
                cands.extend(_FR_TO_EN[nt])
        cands = [re.sub(r"[^a-z0-9 ]", "", c).strip() for c in dict.fromkeys(cands) if len(c) >= 3]
        if not cands:
            return []
        fts_q = " OR ".join(f'"{c}"' for c in cands[:4])
        try:
            rows = self._conn_gen.execute(
                "SELECT sentence FROM props_fts WHERE props_fts MATCH ? LIMIT ?",
                (fts_q, limit),
            ).fetchall()
            return [str(r[0]) for r in rows if r and r[0]]
        except Exception:
            return []

    def mobiliser_mini_monde(self, enonce: str, concepts_supplementaires: Optional[Sequence[str]] = None) -> MiniMondeTisse:
        """Tisse un mini-monde de 15..45 faits pertinents pour CET énoncé dans `MoteurDeductifCausal v10`."""
        m = MoteurDeductifCausal(auto_saturer=False)
        concepts = _extraire_concepts_enonce(enonce)
        if concepts_supplementaires:
            for c in concepts_supplementaires:
                nc = _norm_node(c)
                if nc and nc not in concepts:
                    concepts.insert(0, nc)

        mm = MiniMondeTisse(moteur=m, concepts_cles=concepts[:10])
        seen_edges: Set[Tuple[str, str, str]] = set()

        def _add(src: str, rel: str, dst: str, exp: str = "", poids: float = 0.9, neg: bool = False) -> None:
            s_n, d_n = _norm_node(src), _norm_node(dst)
            r_n = norm_ascii(rel).replace(" ", "_") or "lie_a"
            if not s_n or not d_n or s_n == d_n:
                return
            k = (s_n, r_n, d_n)
            if k in seen_edges:
                return
            seen_edges.add(k)
            m.ajouter_fait(s_n, r_n, d_n, explication=exp, poids=poids, negatif=neg)
            sgn = -1 if neg else _REL_SIGN.get(r_n, +1)
            mm.aretes_signees.append((s_n, r_n, d_n, sgn, exp))

        # 1. Prémisses fournies par l'énoncé lui-même
        u_liens, _, _ = _extraire_faits_utilisateur(enonce)
        for s, r, o, sgn in u_liens:
            _add(s, r, o, exp="prémisse de l'énoncé", poids=1.0, neg=(sgn < 0))
            mm.nb_faits_enonce += 1

        # 2. Mobilisation RÉELLE des top-fiches du million (`sonder_top_k`) + expansion 2e saut sur les liens OR !
        _NOISY_CIBLES = re.compile(r"\((?:HAL|DOAJ|arXiv|PubMed|Wiki|OpenAlex|Crossref)|^(?:souvent|parfois|toujours|generalement)$", re.I)
        if self.substrat_2d is not None and concepts and hasattr(self.substrat_2d, "sonder_top_k"):
            seen_fids: Set[str] = set()
            frontier_queries = [" ".join(concepts[:6])] + [c for c in concepts[:3]]
            second_hop_targets: List[str] = []

            def _ingerer_hits(hits_list: List[dict], allow_expand: bool) -> None:
                for item in hits_list:
                    if not isinstance(item, dict):
                        continue
                    fiche = item.get("fiche")
                    fid = str(item.get("fiche_id") or "")
                    if fiche is None or (fid and fid in seen_fids):
                        continue
                    if fid:
                        seen_fids.add(fid)
                    cname = str(getattr(fiche, "concept", "") or "").strip()
                    tier = str(item.get("tier") or getattr(fiche, "tier", "SEUIL"))
                    if not cname:
                        continue
                    mm.nb_fiches_1m += 1
                    mm.fiches_mobilisees.append(f"{cname} [{tier}]")

                    # 2A. Liens horizontaux structurés de la fiche (en filtrant les tags de source bruités)
                    horiz = getattr(fiche, "horizontal", None) or []
                    for lh in horiz[:6]:
                        rel = str(getattr(lh, "relation", "IMPLIQUE") or "IMPLIQUE")
                        cib = str(getattr(lh, "cible", "") or "").strip()
                        det = str(getattr(lh, "detail", "") or "").strip()
                        if not cib or _NOISY_CIBLES.search(cib):
                            continue
                        _add(cname, rel, cib, exp=det or f"fiche {tier} « {cname} »", poids=0.95 if tier == "OR" else 0.72)
                        mm.nb_aretes_locales += 1
                        if allow_expand and tier == "OR" and len(second_hop_targets) < 4:
                            second_hop_targets.append(cib)

                    # 2B. Extraction causale à la volée depuis le texte vertical (dimensions + determinants)
                    vert = getattr(fiche, "vertical", None)
                    if vert is not None:
                        v_txt = " ".join((getattr(vert, "dimensions", None) or [])[:1] + (getattr(vert, "determinants", None) or [])[:1])
                        f_liens, _, _ = _extraire_faits_utilisateur(v_txt)
                        for fs, fr, fo, fsgn in f_liens[:3]:
                            _add(fs, fr, fo, exp=f"extrait de la fiche {tier} « {cname[:55]} »", poids=0.80, neg=(fsgn < 0))
                            mm.nb_aretes_locales += 1

            for q_sub in frontier_queries[:3]:
                try:
                    hits = self.substrat_2d.sonder_top_k(q_sub, top_k=4, seuil=0.25)
                    _ingerer_hits(hits, allow_expand=True)
                except Exception:
                    pass
                if mm.nb_fiches_1m >= 8:
                    break

            # 2e saut dans les fiches OR du million (relie Fiche OR A -> Fiche OR B -> Fiche OR C !)
            for tgt in second_hop_targets[:3]:
                try:
                    hits2 = self.substrat_2d.sonder_top_k(tgt, top_k=2, seuil=0.45)
                    _ingerer_hits(hits2, allow_expand=False)
                except Exception:
                    pass

        # 3. Voisinage causal ciblé (1 saut sortant + entrant) dans Causal v10 + ConceptNet 3,42M sur C:
        for c in concepts[:5]:
            for cand in self.graphe._candidats_noeuds(c)[:2]:
                for rel, dst, w, exp in self.graphe.voisins_sortants(cand, limit=7, causal_only=True):
                    _add(cand, rel, dst, exp=exp, poids=min(1.0, max(0.35, w / 2.0)))
                    mm.nb_aretes_locales += 1
                for rel, src, w, exp in self.graphe.voisins_entrants(cand, limit=6, causal_only=True):
                    _add(src, rel, cand, exp=exp, poids=min(1.0, max(0.35, w / 2.0)))
                    mm.nb_aretes_locales += 1

        # 4. Lois génériques courtes (FTS5 1,30M)
        mm.lois_generiques = self.chercher_lois_generiques(concepts[:3], limit=3)
        return mm

    # ------------------------------------------------------------------
    # MOUVEMENT 1 : DIAGNOSTIC / ABDUCTION PAR ÉLIMINATION (← + ⊥)
    # ------------------------------------------------------------------

    def diagnostiquer_par_elimination(self, enonce: str) -> Optional[Dict[str, Any]]:
        """Ex. 'Mon auto ne démarre pas mais les phares fonctionnent' -> causes retenues vs éliminées !"""
        u_liens, neg_obs, pos_obs = _extraire_faits_utilisateur(enonce)
        if not neg_obs:
            return None

        # Base de dépendances physiques/techniques universelles si le mini-graphe manque d'un chaînon courant
        _DEPS_SYSTEMES: Dict[str, List[Tuple[str, Set[str], str]]] = {
            # composant_panne -> [(cause_possible, autres_organes_qui_tomberaient_aussi, explication)]
            "auto": [
                ("batterie morte / déchargée", {"phares", "lumiere", "lumieres", "radio", "tableau de bord", "klaxon"}, "Sans tension 12V, les accessoires électriques ne s'allument pas non plus."),
                ("démarreur ou relais de démarrage défectueux", set(), "Le démarreur tire un fort courant séparé ; les phares restent alimentés par la batterie."),
                ("alternateur / fusible d'allumage / carburant", set(), "N'empêche pas les phares d'être alimentés par la batterie au repos."),
            ],
            "voiture": [
                ("batterie morte / déchargée", {"phares", "lumiere", "lumieres", "radio", "tableau de bord"}, "Sans tension 12V, les phares ne peuvent pas fonctionner normalement."),
                ("démarreur ou relais de démarrage", set(), "Circuit indépendant de l'éclairage : les phares fonctionnent encore."),
                ("arrivée de carburant / allumage", set(), "Le moteur ne part pas mais le circuit électrique 12V reste vivant."),
            ],
            "char": [
                ("batterie morte / déchargée", {"phares", "lumiere", "lumieres", "radio", "dash"}, "Si la batterie était morte, les phares ne s'allumeraient pas."),
                ("démarreur ou solénoïde / relais", set(), "Les phares marchent → la batterie a du jus ; la panne est en aval sur le démarrage."),
                ("pompe à essence / allumage", set(), "Compatible avec un circuit électrique 12V sain."),
            ],
            "serveur": [
                ("panne réseau / câble débranché / machine éteinte", {"ping", "reseau", "ssh"}, "Si la machine ou le lien IP était coupé, le ping ne passerait pas."),
                ("service applicatif planté / port bloqué par pare-feu", set(), "La couche réseau répond au ping, mais le démon applicatif ne répond plus."),
                ("saturation CPU / pool de connexions plein", set(), "L'ICMP (ping) passe encore au noyau pendant que l'application bloque."),
            ],
            "site": [
                ("coupure internet locale", {"ping", "reseau", "autre site", "wifi"}, "Si ton accès internet était coupé, rien ne passerait."),
                ("DNS ou serveur web distant en panne", set(), "Le réseau local fonctionne, le blocage est côté résolution DNS ou serveur cible."),
            ],
            "ordinateur": [
                ("alimentation secteur / bloc d'alimentation mort", {"ventilateur", "ventilateurs", "voyant", "led", "lumiere"}, "Sans courant du tout, aucun voyant ni ventilateur ne tournerait."),
                ("RAM / carte graphique / écran / BIOS", set(), "L'alimentation arrive, la panne est au POST ou à l'affichage."),
            ],
        }

        symptome = neg_obs[0]
        mm = self.mobiliser_mini_monde(enonce, concepts_supplementaires=[symptome] + pos_obs)
        eliminees: List[Tuple[str, str]] = []
        retenues: List[Tuple[str, str]] = []

        # 1. Vérifier d'abord les liens fournis explicitement dans l'énoncé + le mini-monde tissé
        #    Si l'énoncé dit "A cause X. A cause Y. X ne marche pas, mais Y marche." -> A est éliminé par Modus Tollens !
        causes_by_node: Dict[str, Set[str]] = collections.defaultdict(set)
        for s, _r, o, sgn, _e in mm.aretes_signees:
            if sgn > 0:
                causes_by_node[s].add(o)

        for cand_cause, effets_cand in causes_by_node.items():
            if cand_cause == symptome:
                continue
            if any(symptome in ef or ef in symptome for ef in effets_cand):
                # Vérifier si un fait positif contredit cette cause (ex. cause casserait aussi un organe intact)
                conflit = [p for p in pos_obs if any(p in ef or ef in p for ef in effets_cand)]
                if conflit:
                    eliminees.append((cand_cause, f"aurait aussi affecté « {', '.join(conflit)} » qui fonctionne pourtant (Modus Tollens)."))
                else:
                    retenues.append((cand_cause, "reliée au symptôme dans le mini-monde causal mobilisé."))

        # 2. Enrichir par dépendances de systèmes courants si symptôme reconnu (char/auto/serveur/ordinateur/site)
        for key, rules in _DEPS_SYSTEMES.items():
            if key in symptome:
                for cname, impacted, reason in rules:
                    hit_intact = [p for p in pos_obs if any(imp in p or p in imp for imp in impacted)]
                    if hit_intact:
                        eliminees.append((cname, f"ÉLIMINÉE car « {', '.join(hit_intact)} » fonctionne encore — {reason}"))
                    else:
                        reason_live = reason
                        failed_related = [n for n in neg_obs if n != symptome and any(imp in n or n in imp for imp in impacted)]
                        if failed_related:
                            reason_live = (
                                f"« {', '.join(failed_related)} » ne fonctionne plus non plus, "
                                f"donc cette cause redevient crédible"
                            )
                        elif (
                            impacted == set()
                            and not pos_obs
                            and re.search(
                                r"phares marchent|phares fonctionnent|batterie a du jus|12V sain|circuit électrique 12V",
                                reason,
                                re.I,
                            )
                        ):
                            reason_live = "Reste possible, mais aucun signe intact ne l'écarte ni ne la confirme"
                        retenues.append((cname, reason_live))

        # 3. Compléter par causes amont du graphe 3,45M si rien encore
        if not retenues and not eliminees:
            for cd in self.graphe._candidats_noeuds(symptome)[:2]:
                for rel, src, _w, exp in self.graphe.voisins_entrants(cd, limit=5, causal_only=True):
                    retenues.append((src, exp or f"arête causale `{src} --[{rel}]--> {cd}`"))

        if not retenues and not eliminees:
            return None

        prose_diag = rediger_diagnostic_prose(symptome, pos_obs, eliminees, retenues)
        return {
            "mode": "EWLD/DIAGNOSTIC_ABDUCTION",
            "statut_pipeline": "PROUVE",
            "signe_logique": 1,
            "synthese": prose_diag,
            "faits": [f"Elimine:{c}" for c, _ in eliminees[:3]] + [f"Retenu:{c}" for c, _ in retenues[:3]],
            "data": {
                "symptome": symptome,
                "intacts": pos_obs,
                "eliminees": [c for c, _ in eliminees],
                "retenues": [c for c, _ in retenues],
                "nb_fiches_1m": mm.nb_fiches_1m,
            },
        }

    # ------------------------------------------------------------------
    # MOUVEMENT 2 : SIMULATION D'IMPACT / MONDE HYPOTHÉTIQUE (→)
    # ------------------------------------------------------------------

    def simuler_cascade(self, cible: str, signe_init: int, enonce: str) -> Optional[Dict[str, Any]]:
        """Propage une variation (+/-) sur 3 sauts dans le mini-monde tissé (détecte aussi les boucles !)."""
        mm = self.mobiliser_mini_monde(enonce, concepts_supplementaires=[cible])
        starts = self.graphe._candidats_noeuds(cible) or [_norm_node(cible)]

        # Construire graphe orienté signé à partir du mini-monde + voisinage causal 2 sauts
        adj: Dict[str, List[Tuple[str, str, int, str]]] = collections.defaultdict(list)
        for s, r, o, sgn, exp in mm.aretes_signees:
            adj[s].append((r, o, sgn, exp))

        # Propager par BFS jusqu'à 3 sauts en multipliant les signes !
        impacts: List[Tuple[int, str, int, List[str]]] = []
        boucles: List[str] = []
        q: collections.deque[Tuple[str, int, int, List[str]]] = collections.deque()
        visited_dir: Dict[str, int] = {}

        for st in starts[:2]:
            q.append((st, signe_init, 0, [st]))
            visited_dir[st] = signe_init

        while q and len(impacts) < 12:
            cur, cur_sgn, depth, path = q.popleft()
            if depth >= 3:
                continue
            voisins = list(adj.get(cur, []))
            if not voisins and depth < 2:
                for rel, nxt, _w, exp in self.graphe.voisins_sortants(cur, limit=5, causal_only=True):
                    voisins.append((rel, nxt, _REL_SIGN.get(norm_ascii(rel), +1), exp))
            for rel, nxt, e_sgn, _exp in voisins[:6]:
                nxt_sgn = cur_sgn * e_sgn
                if nxt in path:
                    kind_b = "EMBALLEMENT (rétroaction positive +)" if nxt_sgn == visited_dir.get(nxt, cur_sgn) else "RÉGULATION (rétroaction négative -)"
                    boucles.append(f"{' → '.join(path)} → {nxt} [{kind_b}]")
                    continue
                if nxt not in visited_dir:
                    visited_dir[nxt] = nxt_sgn
                    new_p = path + [nxt]
                    impacts.append((depth + 1, nxt, nxt_sgn, new_p))
                    q.append((nxt, nxt_sgn, depth + 1, new_p))

        if not impacts:
            return None

        prose_sim = rediger_cascade_prose(cible, signe_init, impacts, boucles, mm.lois_generiques)
        return {
            "mode": "EWLD/SIMULATION_CASCADE",
            "statut_pipeline": "PROUVE",
            "signe_logique": 1,
            "synthese": prose_sim,
            "faits": [f"{n} ({'+' if sg > 0 else '-'})" for _, n, sg, _ in impacts[:4]],
            "data": {"cible": cible, "signe_init": signe_init, "impacts": [(d, n, sg) for d, n, sg, _ in impacts[:7]], "boucles": boucles, "nb_fiches_1m": mm.nb_fiches_1m},
        }

    # ------------------------------------------------------------------
    # MOUVEMENT 3 : INTERVENTION / LEVIER STRUCTUREL (¬)
    # ------------------------------------------------------------------

    def planifier_intervention(self, cible: str, bloquer: bool, enonce: str) -> Optional[Dict[str, Any]]:
        """Identifie les meilleurs leviers en amont pour empêcher (bloquer=True) ou favoriser (bloquer=False) `cible`."""
        mm = self.mobiliser_mini_monde(enonce, concepts_supplementaires=[cible])
        cands = self.graphe._candidats_noeuds(cible) or [_norm_node(cible)]

        # Remonter jusqu'à 2 sauts les causes amont et compter quels nœuds contrôlent le plus de chemins
        leviers: Dict[str, Tuple[int, str]] = {}
        for cd in cands[:2]:
            for rel, src, _w, exp in self.graphe.voisins_entrants(cd, limit=8, causal_only=True):
                prev_c, prev_e = leviers.get(src, (0, exp or f"agit directement sur {cd} via {rel}"))
                leviers[src] = (prev_c + 2, prev_e)
                # 2e saut amont (cause racine)
                for rel2, src2, _w2, exp2 in self.graphe.voisins_entrants(src, limit=4, causal_only=True):
                    if src2 == cd:
                        continue
                    pc2, pe2 = leviers.get(src2, (0, exp2 or f"cause amont via `{src}` ({rel2})"))
                    leviers[src2] = (pc2 + 1, pe2)

        # Aussi inclure les liens explicites trouvés dans le mini-monde (fiches OR + énoncé !)
        # Attention au sens de `RESOUT` dans les fiches OR : `Biais de confirmation --[RESOUT]--> Red-teaming`
        # (ou `Red-teaming --[RESOUT]--> Biais de confirmation`) : la cible ou la source est un remède actif !
        cible_norm = _norm_node(cible)
        remedes_actifs: Set[str] = set()
        for s, r, o, sgn, exp in mm.aretes_signees:
            match_o = (cible_norm and (cible_norm in o or o in cible_norm)) or any(c == o for c in cands)
            match_s = (cible_norm and (cible_norm in s or s in cible_norm)) or any(c == s for c in cands)
            if bloquer and r == "resout" and match_s and not match_o:
                leviers[o] = (leviers.get(o, (0, ""))[0] + 6, exp or f"remède direct `OR` contre « {s} »")
                remedes_actifs.add(o)
            elif match_o and not match_s:
                if bloquer and sgn < 0:
                    leviers[s] = (leviers.get(s, (0, ""))[0] + 5, exp or f"opérateur direct `{r}` contre `{o}`")
                    remedes_actifs.add(s)
                elif sgn > 0:
                    leviers[s] = (leviers.get(s, (0, ""))[0] + 2, exp or f"maillon causal amont (`{s} --[{r}]--> {o}`)")

        # Filtrer les micro-fragments bruités du backend v10 (ex. "crucial as it")
        leviers = {k: v for k, v in leviers.items() if not re.search(r"\b(?:as it|it is|there is|this is|that is)\b", k)}
        if not leviers:
            return None

        ranked = sorted(leviers.items(), key=lambda kv: -kv[1][0])[:5]
        lev_prose: List[Tuple[str, str, bool, Optional[str]]] = []
        for lev, (_sc, exp) in ranked:
            collat = [obj for _r, obj, _w, _e in self.graphe.voisins_sortants(lev, limit=4, causal_only=True) if obj not in cands]
            lev_prose.append((lev, exp, (lev in remedes_actifs), collat[0] if collat else None))

        prose_int = rediger_intervention_prose(cible, bloquer, lev_prose)
        return {
            "mode": "EWLD/PLAN_INTERVENTION",
            "statut_pipeline": "PROUVE",
            "signe_logique": 1,
            "synthese": prose_int,
            "faits": [f"{'Activer' if (lev in remedes_actifs or not bloquer) else 'Couper'} {lev}" for lev, _ in ranked[:3]],
            "data": {"cible": cible, "bloquer": bloquer, "leviers": [lev for lev, _ in ranked], "nb_fiches_1m": mm.nb_fiches_1m},
        }

    # ------------------------------------------------------------------
    # MOUVEMENT 4 : PONT HYBRIDE 5 PALIERS (OR + INTERSECTION 5M + CITATION + 3,45M ARÊTES + PIVOT 2 SAUTS)
    # ------------------------------------------------------------------

    _NOISY_BRIDGE_TITLE = re.compile(
        r"\b(?:par pays|liste des?|list of|homonymie|disambiguation|album|chanson|episode|saison|film\b|serie\b|dribbles?|"
        r"foreward|foreword|preface|table of contents|comprehensive guide to|welcome to the)\b",
        re.I,
    )
    _NOISY_BRIDGE_EXCERPT = re.compile(
        r"\b(?:foreward|foreword|welcome\s+to\s+the\s+comprehensive|table\s+of\s+contents|isbn\b|copyright\s+\d{4}|all\s+rights\s+reserved)\b",
        re.I,
    )
    _EN_BRIDGE_MARKERS = re.compile(
        r"\b(?:the|with|from|that|this|which|their|there|between|during|through|however|because|although|"
        r"where|were|have|been|into|are|was|and|for|its|it's|important\s+to\s+note|measured\s+in|welcome\s+to|"
        r"guide\s+to|of\s+the|in\s+the|is\s+a|is\s+the)\b",
        re.I,
    )
    _FR_BRIDGE_MARKERS = re.compile(
        r"\b(?:le|la|les|des|du|un|une|est|sont|dans|pour|par|avec|qui|que|sur|aux|entre|mais|donc|"
        r"tandis|puisque|comme|cette|ces|leur|leurs|plus|moins|sans|sous|vers|chez)\b|[éèêàùçôîû]",
        re.I,
    )
    _FR_ENCYCLO_CARTS = frozenset({"cathedrale_wiki_fr", "web_wiki_fr_equilibre", "web_wiki_fr_div_live", "web_wiki_vital_live", "web_wikibooks_fr_live", "web_wikiversity_fr_live"})
    _EN_ENCYCLO_CARTS = frozenset({"web_wiki_en_equilibre", "web_wiki_en_div_live", "cathedrale_wiki_simple_en", "cathedrale_openstax", "cathedrale_manuels_logique", "cathedrale_savoirs", "cathedrale_openphi", "cathedrale_generics"})

    @classmethod
    def _est_texte_anglais_brut(cls, txt: str) -> bool:
        s = (txt or "").strip()
        if not s:
            return False
        en_hits = len(cls._EN_BRIDGE_MARKERS.findall(s))
        fr_hits = len(cls._FR_BRIDGE_MARKERS.findall(s))
        return en_hits >= 2 and en_hits > fr_hits * 1.4

    def _expand_bridge_tokens(self, expr: str) -> List[str]:
        """Extrait les tokens focaux spécifiques d'un côté du pont + équivalents bilingues FR<->EN."""
        raw_toks = [w for w in re.findall(r"[a-z0-9_-]{3,}", norm_ascii(expr)) if w not in _STOP_CONCEPTS]
        out: List[str] = []
        seen: Set[str] = set()

        def _push(t: str) -> None:
            tn = norm_ascii(t).strip()
            if len(tn) >= 3 and tn not in _STOP_CONCEPTS and tn not in seen:
                seen.add(tn)
                out.append(tn)

        for w in raw_toks:
            _push(w)
            if "-" in w:
                for part in w.split("-"):
                    _push(part)
            if len(w) > 4 and w.endswith(("s", "x")):
                _push(w[:-1])
            if w in _FR_TO_EN:
                for en in _FR_TO_EN[w]:
                    _push(en)
            elif len(w) > 4 and w.endswith("s") and w[:-1] in _FR_TO_EN:
                for en in _FR_TO_EN[w[:-1]]:
                    _push(en)
        # Trier par rareté IDF si le substrat 5M est disponible (mots les plus distinctifs en premier)
        if self.substrat_2d is not None and hasattr(self.substrat_2d, "_token_idf"):
            out.sort(key=lambda t: (-self.substrat_2d._token_idf(t), -len(t)))
        return out[:8]

    @staticmethod
    def _best_connecting_excerpt(fiche: Any, toks_a: Sequence[str], toks_b: Sequence[str]) -> Tuple[str, bool]:
        """Extrait la meilleure phrase CDDI de la fiche qui relie A et B (ou sa dimension principale)."""
        vert = getattr(fiche, "vertical", None)
        sents: List[str] = []
        if vert is not None:
            for grp in (getattr(vert, "dimensions", None) or [], getattr(vert, "determinants", None) or [], getattr(vert, "indicateurs", None) or []):
                for seg in grp:
                    for s in re.split(r"(?<=[.!?])\s+", str(seg or "").strip()):
                        if len(s) >= 20:
                            sents.append(s)
        for lh in (getattr(fiche, "horizontal", None) or [])[:3]:
            det = str(getattr(lh, "detail", "") or "").strip()
            if len(det) >= 20:
                sents.append(det)

        ta = [t for t in toks_a if len(t) >= 3]
        tb = [t for t in toks_b if len(t) >= 3]
        for s in sents:
            sn = norm_ascii(s)
            if any(t in sn for t in ta) and any(t in sn for t in tb):
                return s[:280], True
        # Sinon combiner jusqu'à 2 phrases qui couvrent ensemble A et B
        sa_hit = next((s for s in sents if any(t in norm_ascii(s) for t in ta)), "")
        sb_hit = next((s for s in sents if any(t in norm_ascii(s) for t in tb) and s != sa_hit), "")
        if sa_hit and sb_hit:
            return f"{sa_hit[:180].rstrip('.')}. {sb_hit[:180]}", True
        if sents:
            return sents[0][:260], False
        return "", False

    def _chercher_pont_intersection_5m(self, a: str, b: str, toks_a: List[str], toks_b: List[str]) -> Optional[Dict[str, Any]]:
        """Palier 2 : Intersection directe O(min(df_A, df_B)) sur `idx_tokens` des 5 000 000 de fiches."""
        if self.substrat_2d is None or not toks_a or not toks_b:
            return None
        conn = getattr(self.substrat_2d, "_conn", None)
        if conn is None:
            return None

        # Limiter aux top-5 tokens distinctifs de chaque côté pour garder SQLite < 10 ms
        qa_t = [t for t in toks_a if t not in set(toks_b)][:5] or toks_a[:4]
        qb_t = [t for t in toks_b if t not in set(toks_a)][:5] or toks_b[:4]
        if not qa_t or not qb_t:
            return None

        ph_a = ",".join("?" for _ in qa_t)
        ph_b = ",".join("?" for _ in qb_t)
        try:
            rows = conn.execute(
                f"""
                SELECT DISTINCT f.fiche_id, f.tier, f.cartouche, f.concept
                FROM idx_tokens t1
                JOIN idx_tokens t2 ON t1.fiche_id = t2.fiche_id
                JOIN fiches f ON f.fiche_id = t1.fiche_id
                WHERE t1.tok IN ({ph_a}) AND t2.tok IN ({ph_b})
                ORDER BY (f.tier='OR') DESC,
                         (f.cartouche IN ('cathedrale_wiki_fr','web_wiki_fr_equilibre','web_wiki_fr_div_live','web_wikibooks_fr_live','web_wikiversity_fr_live')) DESC,
                         (f.cartouche IN ('web_wiki_en_equilibre','cathedrale_wiki_simple_en','cathedrale_openstax','cathedrale_manuels_logique','cathedrale_savoirs','cathedrale_openphi','cathedrale_generics')) DESC
                LIMIT 32
                """,
                qa_t + qb_t,
            ).fetchall()
        except Exception:
            return None

        if not rows:
            return None

        scored: List[Tuple[float, bool, str, str, str]] = []
        for fid, tier, cart, concept in rows:
            if self._NOISY_BRIDGE_TITLE.search(str(concept or "")):
                continue
            fiche = self.substrat_2d.get_fiche(fid)
            if fiche is None:
                continue
            full_n = norm_ascii(f"{fiche.concept} {' '.join(fiche.champ_lexical)} {fiche.vertical.all_text()}")
            has_a = any(t in full_n for t in toks_a)
            has_b = any(t in full_n for t in toks_b)
            if not (has_a and has_b):
                continue

            excerpt, both_in_vert = self._best_connecting_excerpt(fiche, toks_a, toks_b)
            if len(excerpt) < 20 or self._NOISY_BRIDGE_EXCERPT.search(excerpt):
                continue
            # Écarter les extraits tautologiques qui répètent simplement leur propre titre mot pour mot
            if norm_ascii(excerpt).strip(" .:") == norm_ascii(fiche.concept).strip(" .:") and tier != "OR":
                continue

            is_en = (cart in self._EN_ENCYCLO_CARTS) or self._est_texte_anglais_brut(f"{fiche.concept} {excerpt}")
            c_n = norm_ascii(fiche.concept)
            t_a = any(t in c_n for t in toks_a)
            t_b = any(t in c_n for t in toks_b)

            sc = 0.0
            if tier == "OR":
                sc += 6.0
            if t_a and t_b:
                sc += 4.5
            elif t_a or t_b:
                sc += 2.0
            if both_in_vert:
                sc += 3.5
            if cart in self._FR_ENCYCLO_CARTS and not is_en:
                sc += 3.5
            elif not is_en:
                sc += 2.0
            elif cart in self._EN_ENCYCLO_CARTS:
                sc += 0.5
            else:
                sc -= 1.0
            # Pénaliser les titres très longs d'articles académiques étroits ou phrases-titres brutes
            if len(fiche.concept) > 75 and tier != "OR":
                sc -= 1.5
            scored.append((sc, is_en, fiche.concept, excerpt, tier))

        if not scored:
            return None
        scored.sort(key=lambda x: (x[1], -x[0]))  # Priorité absolue aux ponts propres en français (is_en=False) !
        fr_bridges = [x for x in scored if not x[1]]
        if fr_bridges:
            # Si au moins un pont français propre existe, ne JAMAIS polluer la 2e phrase avec un fragment anglais brut !
            chosen = fr_bridges[:2]
        else:
            chosen = scored[:1]
        top_bridges = [(c, ex, tr) for _sc, _en, c, ex, tr in chosen]
        prose = rediger_pont_5m_prose(a, b, "INTERSECTION_5M", top_bridges)
        return {
            "mode": "EWLD/PONT_INTERSECTION_5M",
            "statut_pipeline": "PROUVE",
            "signe_logique": 1,
            "synthese": prose,
            "faits": [f"{a} <--[{c}]--> {b}" for c, _ex, _tr in top_bridges],
            "data": {
                "nb_fiches_1m": len(top_bridges),
                "fiches": [f"{c} [{tr}]" for c, _ex, tr in top_bridges],
                "extraits": [ex for _c, ex, _tr in top_bridges],
            },
        }

    def _chercher_pont_citation_ou_pivot(self, a: str, b: str, toks_a: List[str], toks_b: List[str]) -> Optional[Dict[str, Any]]:
        """Palier 3 & 5 : Citation croisée directe dans Fiche A / Fiche B, sinon pivot conceptuel rare (2 sauts)."""
        if self.substrat_2d is None or not hasattr(self.substrat_2d, "sonder_top_k"):
            return None

        hits_a = self._hits_concept_alignes(a)
        hits_b = self._hits_concept_alignes(b)
        if not hits_a or not hits_b:
            return None

        # Palier 3 : Fiche A mentionne directement B (ou Fiche B mentionne directement A) dans son corps CDDI !
        for h_list, other_toks in ((hits_a, toks_b), (hits_b, toks_a)):
            for h in h_list:
                f = h["fiche"]
                v_txt = f.vertical.all_text() + " " + " ".join(f"{lh.cible} {lh.detail}" for lh in f.horizontal)
                vn = norm_ascii(v_txt)
                if any(t in vn for t in other_toks):
                    excerpt, _ = self._best_connecting_excerpt(f, toks_a, toks_b)
                    if len(excerpt) >= 22:
                        prose = rediger_pont_5m_prose(a, b, "CITATION_DIRECTE", [(f.concept, excerpt, h.get("tier", "SEUIL"))])
                        return {
                            "mode": "EWLD/PONT_CITATION_5M",
                            "statut_pipeline": "PROUVE",
                            "signe_logique": 1,
                            "synthese": prose,
                            "faits": [f"{f.concept} relie {a} et {b}"],
                            "data": {
                                "nb_fiches_1m": 1,
                                "fiches": [f"{f.concept} [{h.get('tier', 'SEUIL')}]"],
                                "extraits": [excerpt],
                            },
                        }

        # Palier 5 : Pivot conceptuel rare partagé (A -> Pivot M -> B, df(M) <= 4000 pour zéro coïncidence banale !)
        fa, fb = hits_a[0]["fiche"], hits_b[0]["fiche"]
        ta_body = {w for w in re.findall(r"[a-z]{5,}", norm_ascii(fa.vertical.all_text())) if w not in _STOP_CONCEPTS}
        tb_body = {w for w in re.findall(r"[a-z]{5,}", norm_ascii(fb.vertical.all_text())) if w not in _STOP_CONCEPTS}
        shared = (ta_body & tb_body) - set(toks_a) - set(toks_b)
        if shared and hasattr(self.substrat_2d, "_token_df"):
            rare_pivots: List[Tuple[int, str]] = []
            for tok in shared:
                df = self.substrat_2d._token_df(tok)
                if 5 <= df <= 4000:
                    rare_pivots.append((df, tok))
            if rare_pivots:
                rare_pivots.sort(key=lambda x: x[0])
                piv_tok = rare_pivots[0][1]
                ex_a, _ = self._best_connecting_excerpt(fa, [piv_tok], toks_a)
                ex_b, _ = self._best_connecting_excerpt(fb, [piv_tok], toks_b)
                if ex_a and ex_b:
                    prose = rediger_pont_5m_prose(
                        a, b, "PIVOT_2_SAUTS",
                        [(fa.concept, ex_a, hits_a[0].get("tier", "SEUIL")), (fb.concept, ex_b, hits_b[0].get("tier", "SEUIL"))],
                        pivot=piv_tok,
                    )
                    return {
                        "mode": "EWLD/PONT_PIVOT_2SAUTS",
                        "statut_pipeline": "PROUVE",
                        "signe_logique": 1,
                        "synthese": prose,
                        "faits": [f"{fa.concept} -> {piv_tok} -> {fb.concept}"],
                        "data": {
                            "nb_fiches_1m": 2,
                            "pivot": piv_tok,
                            "fiches": [fa.concept, fb.concept],
                            "extraits": [ex_a, ex_b],
                        },
                    }
        return None

    def relier_hybride(self, a: str, b: str, enonce: str) -> Optional[Dict[str, Any]]:
        """Relie A et B en croisant : (1) fiches OR 1-2 sauts, (2) intersection directe 5M `idx_tokens`,
        (3) citation croisée 5M, (4) graphe causal/ConceptNet 3,45M bilingue, (5) pivot conceptuel rare 2 sauts."""
        toks_a = self._expand_bridge_tokens(a)
        toks_b = self._expand_bridge_tokens(b)

        # Palier 1 : Mini-monde OR (chaîne horizontale curatée 1 saut direct prioritaire ; 2-4 sauts en secours)
        mm = self.mobiliser_mini_monde(enonce, concepts_supplementaires=[a, b])
        cands_a = self.graphe._candidats_noeuds(a) or [_norm_node(a)]
        cands_b = self.graphe._candidats_noeuds(b) or [_norm_node(b)]

        all_nodes: Set[str] = set()
        adj_mm: Dict[str, List[Tuple[str, str, str]]] = collections.defaultdict(list)
        for s, r, o, _sg, exp in mm.aretes_signees:
            all_nodes.add(s)
            all_nodes.add(o)
            adj_mm[s].append((r, o, exp))
            adj_mm[o].append((f"INV_{r}", s, exp))

        def _match_nodes(cands: List[str]) -> Set[str]:
            out_n: Set[str] = set()
            for n in all_nodes:
                for c in cands:
                    if c == n or (len(c) >= 4 and c in n):
                        out_n.add(n)
            return out_n

        start_nodes = _match_nodes(cands_a)
        goal_nodes = _match_nodes(cands_b)
        mm_fallback_res: Optional[Dict[str, Any]] = None
        if start_nodes and goal_nodes:
            q_bfs: collections.deque[Tuple[str, List[Tuple[str, str, str, str]]]] = collections.deque()
            vis: Set[str] = set()
            for sn in start_nodes:
                q_bfs.append((sn, []))
                vis.add(sn)
            while q_bfs:
                cur, pth = q_bfs.popleft()
                if cur in goal_nodes and pth:
                    prose_1m = rediger_pont_prose(a, b, pth)
                    cand_res = {
                        "mode": "EWLD/PONT_FICHES_1M",
                        "statut_pipeline": "PROUVE",
                        "signe_logique": 1,
                        "synthese": prose_1m,
                        "faits": [f"{s} --[{r}]--> {o}" for s, r, o, _ in pth],
                        "data": {"nb_fiches_1m": mm.nb_fiches_1m, "fiches": mm.fiches_mobilisees},
                    }
                    # Un lien direct 1 saut sortant (non INV_) gagne immédiatement ; les chaînes >= 2 sauts attendent Palier 2
                    if len(pth) == 1 and not pth[0][1].startswith("INV_"):
                        return cand_res
                    mm_fallback_res = cand_res
                    break
                if len(pth) >= 4:
                    continue
                for r, nxt, exp in adj_mm.get(cur, []):
                    if nxt not in vis:
                        vis.add(nxt)
                        q_bfs.append((nxt, pth + [(cur, r, nxt, exp)]))

        # Palier 2 : Intersection directe O(min(df)) sur les 5 000 000 de fiches (`idx_tokens`)
        r_5m = self._chercher_pont_intersection_5m(a, b, toks_a, toks_b)
        if r_5m is not None:
            return r_5m

        # Secours Palier 1B (chaîne 2-4 sauts dans le mini-monde)
        if mm_fallback_res is not None:
            return mm_fallback_res

        # Palier 3 : Citation croisée directe dans Fiche A / Fiche B (ou Palier 5 pivot rare si Palier 4 vide)
        r_cit_or_piv = self._chercher_pont_citation_ou_pivot(a, b, toks_a, toks_b)
        if r_cit_or_piv is not None and r_cit_or_piv["mode"] == "EWLD/PONT_CITATION_5M":
            return r_cit_or_piv

        # Palier 4 : BFS rapide sur les 3,45M d'arêtes locales Causal v10 + ConceptNet (enrichi FR<->EN)
        path_cn = self.graphe.trouver_pont(a, b, max_hops=3)
        if path_cn:
            prose_p = rediger_pont_prose(a, b, path_cn)
            return {
                "mode": "EWLD/PONT_HYBRIDE",
                "statut_pipeline": "PROUVE",
                "signe_logique": 1,
                "synthese": prose_p,
                "faits": [f"{s} --[{r}]--> {o}" for s, r, o, _ in path_cn],
            }

        # Palier 5 : Pivot conceptuel rare 2 sauts (si trouvé)
        if r_cit_or_piv is not None:
            return r_cit_or_piv

        return None

    # ------------------------------------------------------------------
    # DISPATCH CONVERSATIONNEL UNIFIÉ DES 5 MOUVEMENTS
    # ------------------------------------------------------------------

    def executer_demande(self, raw_q: str) -> Optional[Dict[str, Any]]:
        q = (raw_q or "").strip()
        if not q:
            return None
        ql = norm_ascii(q)

        # 1. Diagnostic par élimination ("... ne démarre pas mais les phares fonctionnent", "panne ... mais ...")
        if re.search(r"\b(?:ne\s+|n')?(?:demarre|marche|fonctionne|repond|allume|charge)\s+pas\b", ql) and re.search(
            r"\b(?:mais|pourtant|cependant|par\s+contre|alors\s+que|quelle\s+est\s+la\s+cause|pourquoi|d'ou\s+vient)\b", ql
        ):
            r_diag = self.diagnostiquer_par_elimination(q)
            if r_diag is not None:
                return r_diag

        # 2. Simulation de cascade / monde hypothétique ("Et si X augmente / diminue / s'arrête ?", "Que se passe-t-il si...")
        m_sim = re.search(
            r"\b(?:et\s+si|que\s+se\s+passe-t-il\s+si|qu'arrive-t-il\s+si|simule\s+si)\s+"
            r"(?:le|la|les|l'|un|une)?\s*([a-z0-9' -]{2,35}?)\s+"
            r"(augmente|monte|grimpe|double|s'intensifie|diminue|baisse|chute|s'arrete|disparait|cesse|manque)\b",
            ql,
        )
        if m_sim:
            cible = m_sim.group(1).strip()
            verb = m_sim.group(2)
            sgn = +1 if verb in ("augmente", "monte", "grimpe", "double", "s'intensifie") else -1
            r_sim = self.simuler_cascade(cible, sgn, q)
            if r_sim is not None:
                return r_sim

        # 3. Intervention / levier ("Comment empêcher / éviter / réduire X ?", "Sur quel levier agir pour...")
        m_int = re.match(
            r"^(?:comment|sur\s+quel\s+levier\s+agir\s+pour|que\s+faire\s+pour)\s+"
            r"(empecher|eviter|reduire|stopper|freiner|limiter|favoriser|augmenter|obtenir)\s+"
            r"(?:le|la|les|l'|un|une|du|de\s+la)?\s*([^?]{2,42})\??$",
            ql,
        )
        if m_int:
            bloquer = m_int.group(1) in ("empecher", "eviter", "reduire", "stopper", "freiner", "limiter")
            cible = m_int.group(2).strip()
            r_int = self.planifier_intervention(cible, bloquer, q)
            if r_int is not None:
                return r_int

        # 4. Pont hybride ("Quel est le lien entre A et B ?", "Relie A et B", "Quel rapport entre A et B ?")
        m_rel = re.match(
            r"^(?:quel\s+est\s+le\s+lien\s+entre|quel\s+(?:est\s+le\s+)?rapport\s+entre|explique(?:-moi)?\s+le\s+lien\s+entre|relie|comment\s+sont\s+li[eé]s?|pont\s+entre|lien\s+entre)\s+"
            r"([^?]{2,60}?)\s+(?:et|avec|and)\s+([^?]{2,60})\??$",
            q.strip(),
            re.I,
        )
        if m_rel:
            a_rel, b_rel = m_rel.group(1).strip(), m_rel.group(2).strip()
            r_pont = self.relier_hybride(a_rel, b_rel, q)
            if r_pont is not None and self._pont_ancre(a_rel, b_rel, r_pont):
                return r_pont
            return None

        return None

    def _toks_concept(self, expr: str) -> List[str]:
        en = norm_ascii(expr or "").replace("-", " ")
        return [t for t in re.findall(r"[a-z0-9]{4,}", en) if t not in _STOP_CONCEPTS]

    def _hits_concept_alignes(self, expr: str) -> List[Dict[str, Any]]:
        if self.substrat_2d is None or not hasattr(self.substrat_2d, "sonder_top_k"):
            return []
        hits = self.substrat_2d.sonder_top_k(expr, top_k=6, seuil=0.40) or []
        toks = self._toks_concept(expr)
        if not toks:
            return hits
        alignes = []
        for h in hits:
            f = h.get("fiche")
            if f is None:
                continue
            vert = getattr(f, "vertical", None)
            txt = vert.all_text() if vert is not None and hasattr(vert, "all_text") else ""
            blob = norm_ascii(f"{getattr(f, 'concept', '')} {txt}")
            if len(toks) >= 2:
                if all(t in blob for t in toks):
                    alignes.append(h)
            elif toks[0] in blob:
                alignes.append(h)
        return alignes

    def _pont_ancre(self, a: str, b: str, res: Dict[str, Any]) -> bool:
        """Un pont n'est retenu que si les fiches sources portent vraiment A et B, pas seulement le gabarit de phrase."""
        mode = str(res.get("mode") or "")
        # Les ponts causaux BFS directs (graphe causal / hybride / fiches 1M) relient déjà explicitement A -> ... -> B
        if mode in ("EWLD/PONT_CAUSAL", "EWLD/PONT_FICHES_1M", "EWLD/PONT_HYBRIDE"):
            return bool(res.get("faits") or res.get("synthese"))
        fiches = [str(x) for x in ((res.get("data") or {}).get("fiches") or [])]
        extraits = [str(x) for x in ((res.get("data") or {}).get("extraits") or [])]
        pivot = str((res.get("data") or {}).get("pivot") or "")
        synth = str(res.get("synthese") or "")
        for label in (a, b):
            if label:
                synth = re.sub(re.escape(label), " ", synth, flags=re.I)
        blob = norm_ascii(" ".join(fiches + extraits) + " " + pivot + " " + synth)
        if not blob.strip():
            blob = norm_ascii(" ".join(str(x) for x in (res.get("faits") or [])))
        ta, tb = self._toks_concept(a), self._toks_concept(b)
        if not ta or not tb:
            return False

        def _hit(toks: List[str]) -> bool:
            joined = "".join(toks)
            blob_j = blob.replace(" ", "").replace("-", "")
            if joined and joined in blob_j:
                return True
            if len(toks) >= 2:
                return all(t in blob for t in toks) or any(t in blob for t in toks if len(t) >= 7)
            return toks[0] in blob

        return _hit(ta) and _hit(tb)
