#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pilier 2 (Bloc B) — Raisonnement Multi-Sauts, Arbitrage Pareto & Stress-Test Popper (`moteur_graphe_multihop_0token.py`).

100 % ZÉRO TOKEN · 0 GPU · < 20 MS · SUR TOUT LE GRAPHE CAUSAL 2D (`aretes_horizontales` + `OR` + Ponts du Sommeil).

Trois capacités de raisonnement d'étage supérieur :
  1. **Pont Causal Multi-Sauts (`Quel lien entre X et Y ?` / `Relie X et Y`)** :
       Traverse le graphe conceptuel 2D pondéré (priorité absolue aux arêtes `OR`, jusqu'à 4 sauts,
       avec liaison bidirectionnelle et transitions d'échelles `PHYSIQUE ↔ MATERIEL ↔ CODE ↔ HUMAIN ↔ MACRO ↔ ALIX`)
       et expose la chaîne causale exacte + les pièges `M-` éventuels sur le chemin.
  2. **Arbitrage Structuré & Compromis (`Aide-moi à décider entre X et Y` / `Pour et contre X`)** :
       Rassemble pour chaque option : définition CDDI, leviers (`RESOUT`), risques (`CAUSE`),
       oppositions (`OPPOSE`) et pièges brûlés `M-` pour éclairer la décision humaine sans décider à sa place.
  3. **Challenge / Stress-Test Popper (`Challenge mon idée : ...` / `Passe au crible : ...`)** :
       Sonde les concepts clés du graphe 2D associés à l'idée, sort les pièges `M-` pertinents,
       formule un **pré-mortem** concret (comment l'idée peut échouer), et propose **2 critères
       falsifiables de Popper** pour la tester dans le réel avant d'investir temps ou argent.
"""

from __future__ import annotations

import collections
import json
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from alix_2d_schema import FicheConcept2D, norm_ascii
from mmap_conceptuel_2d import SubstratConceptuelMmap, extract_content_tokens


_RE_LIEN_XY = re.compile(
    r"^(?:quel\s+est\s+le\s+lien|quel\s+lien|quel\s+rapport|comment\s+sont\s+li[ée]s?|relie(?:r)?|fais\s+le\s+lien)\s+(?:entre\s+)?(.+?)\s+(?:et|avec)\s+(.+?)\s*[?.!]*$",
    re.I,
)
_RE_DECIDER_XY = re.compile(
    r"^(?:aide[- ]moi\s+[àa]\s+(?:d[ée]cider|choisir)|arbitre|arbitrage|faut[- ]il\s+choisir)\s+(?:entre\s+)?(.+?)\s+(?:et|ou)\s+(.+?)\s*[?.!]*$",
    re.I,
)
_RE_POUR_CONTRE = re.compile(
    r"^(?:(?:quels?\s+sont\s+les?\s+)?pour\s+et\s+(?:les?\s+)?contre|avantages?\s+et\s+(?:inconv[ée]nients?|risques?)|analyse\s+compl[èe]te)\s+(?:de\s+l'|de\s+la\s+|du\s+|des\s+|d'|de\s+|sur\s+)?(.+?)\s*[?.!]*$",
    re.I,
)
_RE_CHALLENGE = re.compile(
    r"^(?:challenge(?:r)?|stress[- ]?test(?:e|er)?|passe\s+au\s+crible|critique\s+mon\s+id[ée]e|teste\s+mon\s+id[ée]e|fais\s+un\s+pr[ée][- ]?mortem\s+(?:de|sur|pour))\s*[:\-]?\s*(.+)$",
    re.I,
)


def _clean_entity(s: str) -> str:
    s = re.sub(r"^(?:le|la|les|l'|un|une|des|du|de\s+la|de\s+l'|d')\s+", "", (s or "").strip(), flags=re.I)
    return s.strip(" ?!.,;:'\"")


class MoteurGrapheMultiHop:
    """Construit à la demande un index d'adjacence léger sur le graphe 2D `.mmap` et raisonne en multi-sauts."""

    def __init__(self, substrat: SubstratConceptuelMmap):
        self.sub = substrat
        self._built_count: int = -1
        self._adj: Dict[str, List[Tuple[str, str, str, float]]] = {}  # src_fid -> [(dst_fid, rel, detail, weight)]
        self._norm_to_fid: Dict[str, str] = {}
        self._fid_meta: Dict[str, Tuple[str, str, str]] = {}          # fid -> (concept, echelle, tier)

    def _ensure_graph(self) -> None:
        cur_or = len(self.sub._validated_fids)
        if cur_or == self._built_count and self._adj:
            return
        self._adj.clear()
        self._norm_to_fid.clear()
        self._fid_meta.clear()

        conn = self.sub._conn
        # 1. Indexer le noyau OR en O(|OR|) (< 15 ms même à 5M+ fiches, évite tout scan 5M lignes !)
        rows_f = conn.execute(
            "SELECT fiche_id, concept, concept_norm, echelle, tier FROM fiches WHERE tier = 'OR'"
        ).fetchall()
        for fid, concept, cnorm, ech, tier in rows_f:
            self._fid_meta[fid] = (concept, ech, tier)
            self._norm_to_fid.setdefault(cnorm, fid)
            short = norm_ascii(re.sub(r"\s*\([^)]*\)", "", concept).strip())
            if len(short) >= 3:
                self._norm_to_fid.setdefault(short, fid)

        # Lookup secondaire sur tokens clés des fiches OR pour relier les cibles textuelles riches
        or_token_index: Dict[str, List[Tuple[str, set]]] = {}
        for fid, (concept, _ech, tier) in self._fid_meta.items():
            toks = extract_content_tokens(concept)
            for t in toks:
                if len(t) >= 4:
                    or_token_index.setdefault(t, []).append((fid, toks))

        # 2. Charger les arêtes horizontales du noyau OR uniquement (O(|OR|))
        edges = conn.execute(
            """
            SELECT a.src_id, a.relation, a.cible_norm, a.cible_raw, a.detail
            FROM aretes_horizontales a
            JOIN fiches f ON f.fiche_id = a.src_id
            WHERE f.tier = 'OR'
            """
        ).fetchall()

        def _add(u: str, v: str, rel: str, det: str, w: float) -> None:
            if u == v:
                return
            self._adj.setdefault(u, []).append((v, rel, det, w))
            # Arête inverse légèrement pondérée pour permettre la découverte de ponts croisés
            inv_rel = f"LIÉ_PAR_{rel}"
            self._adj.setdefault(v, []).append((u, inv_rel, det, w * 0.85))

        for src_id, rel, cible_norm, cible_raw, detail in edges:
            if src_id not in self._fid_meta:
                continue
            src_tier = self._fid_meta[src_id][2]
            w_base = 1.0 if src_tier == "OR" else 0.72
            dst_fid = self._norm_to_fid.get(cible_norm)

            # Si la cible exacte n'est pas un titre exact, relier à la meilleure fiche OR partageant >= 2 tokens ou le radical fort
            if dst_fid is None:
                ctoks = extract_content_tokens(f"{cible_raw} {detail[:90]}")
                best_fid, best_sc = None, 0.0
                scored: Dict[str, int] = {}
                for t in ctoks:
                    if len(t) >= 4 and t in or_token_index:
                        for cand_fid, cand_toks in or_token_index[t]:
                            if cand_fid == src_id:
                                continue
                            scored[cand_fid] = scored.get(cand_fid, 0) + 1
                for cand_fid, hits in scored.items():
                    c_conc_toks = extract_content_tokens(self._fid_meta[cand_fid][0])
                    if hits >= 2 or (hits == 1 and len(c_conc_toks) <= 2):
                        sc = hits / max(1, len(c_conc_toks))
                        if sc > best_sc:
                            best_sc = sc
                            best_fid = cand_fid
                dst_fid = best_fid

            if dst_fid is not None:
                _add(src_id, dst_fid, rel, detail, w_base)

        # 3. Ponts lexicaux inter-OR (si deux fiches OR partagent un champ lexical fort, ex. sommeil <-> cortisol / burnout)
        cl_map: Dict[str, List[str]] = {}
        for fid, pjson in conn.execute("SELECT fiche_id, payload_json FROM fiches WHERE tier='OR'").fetchall():
            try:
                fd = json.loads(pjson)
                cl = fd.get("champ_lexical") or []
            except Exception:
                continue
            for term in cl:
                tn = norm_ascii(term)
                if len(tn) >= 5:
                    cl_map.setdefault(tn, []).append(fid)
        for tn, fids in cl_map.items():
            if 2 <= len(fids) <= 6:
                for i in range(len(fids)):
                    for j in range(i + 1, len(fids)):
                        _add(fids[i], fids[j], "PONT_LEXICAL", f"partagent le levier « {tn} »", 0.65)

        self._built_count = cur_or

    def _inject_seuil_node(self, fid: str) -> None:
        """Injecte à la volée en O(1) une fiche SEUIL + ses arêtes dans le graphe sans jamais scanner 5M lignes."""
        if fid in self._fid_meta:
            return
        row = self.sub._conn.execute(
            "SELECT concept, concept_norm, echelle, tier FROM fiches WHERE fiche_id = ?", (fid,)
        ).fetchone()
        if row is None:
            return
        concept, cnorm, ech, tier = row
        self._fid_meta[fid] = (concept, ech, tier)
        self._norm_to_fid.setdefault(cnorm, fid)
        for rel, cible_norm, _cible_raw, detail in self.sub._conn.execute(
            "SELECT relation, cible_norm, cible_raw, detail FROM aretes_horizontales WHERE src_id = ? LIMIT 12",
            (fid,),
        ).fetchall():
            dst_fid = self._norm_to_fid.get(cible_norm)
            if dst_fid and dst_fid != fid:
                self._adj.setdefault(fid, []).append((dst_fid, rel, detail, 0.72))
                self._adj.setdefault(dst_fid, []).append((fid, f"LIÉ_PAR_{rel}", detail, 0.61))

    def _resoudre_noeud(self, texte: str) -> Optional[str]:
        self._ensure_graph()
        clean = _clean_entity(texte)
        cn = norm_ascii(clean)
        if cn in self._norm_to_fid:
            return self._norm_to_fid[cn]
        hits = self.sub.sonder_top_k(clean, top_k=3, seuil=1.25)
        if hits:
            fid = hits[0]["fiche_id"]
            self._inject_seuil_node(fid)
            return fid
        return None

    def trouver_pont_multihop(self, sujet_a: str, sujet_b: str, max_hops: int = 4) -> Optional[Dict[str, Any]]:
        """BFS pondéré (priorité OR) trouvant le chemin causal/conceptuel le plus clair entre X et Y."""
        self._ensure_graph()
        fid_a = self._resoudre_noeud(sujet_a)
        fid_b = self._resoudre_noeud(sujet_b)
        if not fid_a or not fid_b or fid_a == fid_b:
            return None

        # BFS multi-sauts privilégiant les arêtes de poids élevé
        queue: collections.deque = collections.deque([(fid_a, [])])
        visited = {fid_a}
        best_path: Optional[List[Tuple[str, str, str, str]]] = None

        while queue:
            curr, path = queue.popleft()
            if len(path) >= max_hops:
                continue
            neighbors = sorted(self._adj.get(curr, []), key=lambda x: x[3], reverse=True)
            for nxt, rel, detail, _w in neighbors[:18]:
                if nxt in visited:
                    continue
                new_path = path + [(curr, rel, detail, nxt)]
                if nxt == fid_b:
                    best_path = new_path
                    break
                visited.add(nxt)
                queue.append((nxt, new_path))
            if best_path is not None:
                break

        fa = self.sub.get_fiche(fid_a)
        fb = self.sub.get_fiche(fid_b)
        if fa is None or fb is None:
            return None

        if best_path is None:
            # Aucun pont direct trouvé en <= 4 sauts : transparence honnête + synthèse croisée des deux fiches !
            echelles = f"{fa.echelle} ↔ {fb.echelle}"
            rep = (
                f"Dans mon graphe 2D actuel, je n'ai pas encore de chaîne causale directe en ≤ {max_hops} sauts entre "
                f"« {fa.concept} » et « {fb.concept} » ({echelles}). Voici ce que j'ai d'ancré sur chacun :\n"
                f"• {fa.concept} ({fa.echelle}) : {fa.vertical.dimensions[0] if fa.vertical.dimensions else fa.vertical.to_text()}\n"
                f"• {fb.concept} ({fb.echelle}) : {fb.vertical.dimensions[0] if fb.vertical.dimensions else fb.vertical.to_text()}"
            )
            return {
                "mode": "PONT_INDIRECT_OUVERT",
                "hops": 0,
                "concepts": [fa.concept, fb.concept],
                "synthese": rep,
            }

        # Construire le récit clair saut par saut + transitions d'échelles + pièges M- rencontrés
        echelles_seq = [self._fid_meta[fid_a][1]] + [self._fid_meta[step[3]][1] for step in best_path]
        echelles_uniques = list(dict.fromkeys(echelles_seq))
        lignes = [
            f"Pont conceptuel en {len(best_path)} saut(s) ({' → '.join(echelles_uniques)}) entre « {fa.concept} » et « {fb.concept} » :"
        ]
        pieges: List[str] = []
        for idx_s, (u, rel, detail, v) in enumerate(best_path, 1):
            cu, eu, _ = self._fid_meta[u]
            cv, ev, _ = self._fid_meta[v]
            rel_hum = rel.replace("LIÉ_PAR_", "relié via ").replace("_", " ").lower()
            lignes.append(f"  {idx_s}. [{eu}] {cu} —({rel_hum})→ [{ev}] {cv} : {detail.rstrip('.')}.")
            fu = self.sub.get_fiche(u)
            if fu and fu.brules:
                pieges.append(f"{cu} : {fu.brules[0]}")
        if fb.brules:
            pieges.append(f"{fb.concept} : {fb.brules[0]}")
        if pieges:
            lignes.append(f"⚠️ Piège M- à éviter sur ce lien : {pieges[0]}.")

        return {
            "mode": "PONT_MULTIHOP",
            "hops": len(best_path),
            "echelles": echelles_uniques,
            "concepts": [fa.concept, fb.concept],
            "synthese": "\n".join(lignes),
        }

    def arbitrer_options(self, opt_a: str, opt_b: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Produit un arbitrage structuré (faits CDDI, leviers, risques, pièges M-) sur 1 ou 2 options."""
        fid_a = self._resoudre_noeud(opt_a)
        fa = self.sub.get_fiche(fid_a) if fid_a else None
        if fa is None:
            return None

        def _bloc(f: FicheConcept2D) -> List[str]:
            out = [f"▸ {f.concept} ({f.echelle})"]
            if f.vertical.dimensions:
                out.append(f"   • Cœur : {f.vertical.dimensions[0].rstrip('.')}.")
            if f.vertical.determinants:
                out.append(f"   • Mécanisme clé : {f.vertical.determinants[0].rstrip('.')}.")
            for h in f.horizontal[:2]:
                tag = "Atout / règle" if h.relation == "RESOUT" else ("Risque / effet" if h.relation == "CAUSE" else h.relation.capitalize())
                out.append(f"   • {tag} ({h.cible}) : {h.detail.rstrip('.')}.")
            if f.brules:
                out.append(f"   • Piège M- à éviter : {f.brules[0].rstrip('.')}.")
            return out

        if opt_b:
            fid_b = self._resoudre_noeud(opt_b)
            fb = self.sub.get_fiche(fid_b) if fid_b else None
            if fb is None:
                return None
            lignes = [f"Arbitrage structuré — « {fa.concept} » vs « {fb.concept} » :"]
            lignes.extend(_bloc(fa))
            lignes.extend(_bloc(fb))
            lignes.append("🧭 Critère de décision : tranche selon ta contrainte dominante du moment (horizon de temps, marge d'erreur tolérable, réversibilité du choix).")
            return {
                "mode": "ARBITRAGE_DUEL",
                "concepts": [fa.concept, fb.concept],
                "synthese": "\n".join(lignes),
            }

        lignes = [f"Analyse pour / contre et risques — « {fa.concept} » :"]
        lignes.extend(_bloc(fa))
        if fa.vertical.indicateurs:
            lignes.append(f"   • Repère concret pour juger : {fa.vertical.indicateurs[0].rstrip('.')}.")
        return {
            "mode": "ANALYSE_POUR_CONTRE",
            "concepts": [fa.concept],
            "synthese": "\n".join(lignes),
        }

    def challenger_idee_popper(self, idee: str) -> Dict[str, Any]:
        """Passe une idée au crible : concepts OR touchés, pièges M-, pré-mortem et 2 tests falsifiables de Popper."""
        clean = (idee or "").strip()
        hits = self.sub.sonder_top_k(clean, top_k=3, seuil=1.15)
        lignes = [f"🔬 Stress-test Popper & Pré-mortem sur ton idée (« {clean[:110]} ») :"]

        pieges_trouves: List[str] = []
        concepts_lies: List[str] = []
        for h in hits[:3]:
            f: FicheConcept2D = h["fiche"]
            concepts_lies.append(f.concept)
            if f.brules:
                pieges_trouves.append(f"• [{f.concept}] Ne pas présumer que « {f.brules[0].rstrip('.')} ».")
            elif f.horizontal:
                h0 = f.horizontal[0]
                if h0.relation in ("CAUSE", "OPPOSE"):
                    pieges_trouves.append(f"• [{f.concept}] Point de friction connu ({h0.cible}) : {h0.detail.rstrip('.')}.")

        if pieges_trouves:
            lignes.append("1) Pièges & frictions déjà ancrés dans mon substrat :")
            lignes.extend(f"   {p}" for p in pieges_trouves[:3])
        else:
            lignes.append("1) Terrain peu balisé dans ma mémoire locale : garde une marge de sécurité avant d'engager du lourd.")

        lignes.append(
            "2) Pré-mortem (supposons que ça échoue dans 6 mois — les 3 causes les plus probables) :\n"
            "   • Hypothèse cachée non testée sur le terrain avant de construire trop gros.\n"
            "   • Goulot caché (temps, coût, maintenance ou adoption humaine réelle).\n"
            "   • Absence de signal d'arrêt clair (on s'obstine alors que les chiffres ne suivent pas)."
        )
        lignes.append(
            "3) Critères falsifiables (Popper) avant d'aller plus loin :\n"
            "   • Définis un test minimal en < 48 h qui peut prouver que l'idée NE marche PAS.\n"
            "   • Fixe dès maintenant un seuil chiffré clair : en dessous de quoi on pivote ou on coupe ?"
        )
        return {
            "mode": "CHALLENGE_POPPER",
            "concepts": concepts_lies,
            "synthese": "\n".join(lignes),
        }

    def executer_demande(self, question: str) -> Optional[Dict[str, Any]]:
        raw = (question or "").strip()
        if len(raw) < 10:
            return None

        m_ch = _RE_CHALLENGE.match(raw)
        if m_ch:
            return self.challenger_idee_popper(m_ch.group(1))

        m_lien = _RE_LIEN_XY.match(raw)
        if m_lien:
            return self.trouver_pont_multihop(m_lien.group(1), m_lien.group(2))

        m_dec = _RE_DECIDER_XY.match(raw)
        if m_dec:
            return self.arbitrer_options(m_dec.group(1), m_dec.group(2))

        m_pc = _RE_POUR_CONTRE.match(raw)
        if m_pc:
            return self.arbitrer_options(m_pc.group(1), None)

        return None
