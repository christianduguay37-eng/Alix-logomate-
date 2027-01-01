#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Registre de Capacités Dynamiques 0-Token (`registre_capacites_dynamiques.py`).

Permet à Alix d'acquérir de NOUVELLES CAPACITÉS EXÉCUTABLES à chaud sur `C:`
sans réécrire son code Python, sans GPU, sans token et sans jamais mémoriser de paires `(Q, R)`.

Trois familles exécutables déterministes (stockées en `.jsonl` portable) :
  1. `REGLE_DIAGNOSTIC`    : arbre abductif (symptôme + indice intact -> causes éliminées, causes probables, vérifications, interdits M-).
  2. `CALCULATEUR_FORMULE` : calculateur math/physique/finance évalué par AST sécurisé (zéro `eval()`).
  3. `GABARIT_PARAMETRE`   : générateur structuré paramétré par extraction regex dynamique.
"""

from __future__ import annotations

import ast
import dataclasses
import hashlib
import json
import math
import operator
import pathlib
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from alix_2d_schema import norm_ascii

TYPES_CAPACITE = ("REGLE_DIAGNOSTIC", "CALCULATEUR_FORMULE", "GABARIT_PARAMETRE")

_SAFE_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_SAFE_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_SAFE_FUNCS = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sqrt": math.sqrt,
    "log": math.log,
    "log10": math.log10,
}


def evaluer_formule_ast_securisee(formule: str, env: Dict[str, float]) -> float:
    """Évalue une expression arithmétique simple par AST strict (zéro `eval()`, zéro appel arbitraire)."""
    tree = ast.parse((formule or "").strip(), mode="eval")

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name):
            if node.id not in env:
                raise ValueError(f"Variable inconnue dans la formule : {node.id}")
            return float(env[node.id])
        if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_BIN_OPS:
            lv = _eval(node.left)
            rv = _eval(node.right)
            if isinstance(node.op, ast.Pow) and abs(rv) > 100:
                raise ValueError("Exposant excessif refusé.")
            return float(_SAFE_BIN_OPS[type(node.op)](lv, rv))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_UNARY_OPS:
            return float(_SAFE_UNARY_OPS[type(node.op)](_eval(node.operand)))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _SAFE_FUNCS:
            args = [_eval(a) for a in node.args]
            return float(_SAFE_FUNCS[node.func.id](*args))
        raise ValueError(f"Nœud AST non autorisé : {type(node).__name__}")

    return _eval(tree)


def _make_cid(type_cap: str, titre: str) -> str:
    h = hashlib.sha256(f"{type_cap}|{norm_ascii(titre)}".encode("utf-8")).hexdigest()[:10]
    pref = {"REGLE_DIAGNOSTIC": "DIAG", "CALCULATEUR_FORMULE": "CALC", "GABARIT_PARAMETRE": "GAB"}.get(type_cap, "CAP")
    return f"CAP_{pref}_{h}"


@dataclasses.dataclass
class CapaciteDynamique:
    cid: str
    type_cap: str                 # REGLE_DIAGNOSTIC | CALCULATEUR_FORMULE | GABARIT_PARAMETRE
    titre: str
    domaine: str
    declencheurs: List[str]
    spec: Dict[str, Any]
    tier: str = "OR"
    source: str = "GYM_ENTRAINEMENT_0TOKEN"
    created_at: float = dataclasses.field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "cid": self.cid,
            "type_cap": self.type_cap,
            "titre": self.titre,
            "domaine": self.domaine,
            "declencheurs": list(self.declencheurs),
            "spec": dict(self.spec),
            "tier": self.tier,
            "source": self.source,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "CapaciteDynamique":
        tc = str(d.get("type_cap") or "").upper()
        titre = str(d.get("titre") or "").strip()
        return cls(
            cid=str(d.get("cid") or _make_cid(tc, titre)),
            type_cap=tc,
            titre=titre,
            domaine=str(d.get("domaine") or "GENERAL").strip().upper(),
            declencheurs=[str(x).strip() for x in (d.get("declencheurs") or []) if str(x).strip()],
            spec=dict(d.get("spec") or {}),
            tier=str(d.get("tier") or "OR").upper(),
            source=str(d.get("source") or "GYM_ENTRAINEMENT_0TOKEN"),
            created_at=float(d.get("created_at") or time.time()),
        )


def _num_fr_fmt(val: float) -> str:
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return f"{val:.2f}".replace(".", ",")


class RegistreCapacitesDynamiques:
    """Charge, persiste et exécute en O(N) (< 1 ms) les capacités apprises par Alix sur `C:`."""

    def __init__(self, store_path: pathlib.Path | str) -> None:
        self.store_path = pathlib.Path(store_path)
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self._caps: Dict[str, CapaciteDynamique] = {}
        self._recharger()

    def _recharger(self) -> None:
        self._caps.clear()
        if not self.store_path.exists():
            return
        for line in self.store_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                cap = CapaciteDynamique.from_dict(json.loads(line))
                if cap.type_cap in TYPES_CAPACITE and cap.titre:
                    self._caps[cap.cid] = cap
            except Exception:
                continue

    def _sauvegarder(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            json.dumps(c.to_dict(), ensure_ascii=False, sort_keys=True)
            for c in sorted(self._caps.values(), key=lambda x: (x.type_cap, x.cid))
        ]
        self.store_path.write_text(("\n".join(lines) + "\n") if lines else "", encoding="utf-8")

    def ajouter_capacite(self, cap: CapaciteDynamique, force_or: bool = False) -> Dict[str, Any]:
        if cap.type_cap not in TYPES_CAPACITE:
            raise ValueError(f"Type de capacité invalide : {cap.type_cap}")
        if not cap.titre or not cap.declencheurs:
            raise ValueError("Une capacité dynamique exige un titre et au moins un déclencheur.")
        # Validation de sécurité préalable pour les calculateurs AST
        if cap.type_cap == "CALCULATEUR_FORMULE":
            formule = str(cap.spec.get("formule_ast") or "").strip()
            vars_spec = cap.spec.get("variables") or []
            if not formule or not vars_spec:
                raise ValueError("CALCULATEUR_FORMULE exige `formule_ast` et `variables`.")
            test_env = {str(v["nom"]): float(v.get("test_val", 10.0)) for v in vars_spec}
            evaluer_formule_ast_securisee(formule, test_env)

        existing = self._caps.get(cap.cid)
        if existing is not None and existing.tier == "OR" and cap.tier != "OR" and not force_or:
            return {"status": "PROTEGE_OR", "cid": cap.cid}

        status = "MIS_A_JOUR" if existing is not None else "APPRIS_NOUVEAU"
        self._caps[cap.cid] = cap
        self._sauvegarder()
        return {"status": status, "cid": cap.cid, "type_cap": cap.type_cap, "titre": cap.titre}

    def lister(self) -> List[Dict[str, Any]]:
        return [
            {
                "cid": c.cid,
                "type_cap": c.type_cap,
                "domaine": c.domaine,
                "titre": c.titre,
                "tier": c.tier,
                "nb_declencheurs": len(c.declencheurs),
            }
            for c in sorted(self._caps.values(), key=lambda x: (x.type_cap, x.titre))
        ]

    def stats(self) -> Dict[str, Any]:
        par_type: Dict[str, int] = {}
        for c in self._caps.values():
            par_type[c.type_cap] = par_type.get(c.type_cap, 0) + 1
        return {"total_capacites": len(self._caps), "par_type": par_type}

    def _score_declencheurs(self, qa: str, q_toks: set, cap: CapaciteDynamique) -> float:
        best = 0.0
        for d in cap.declencheurs:
            dn = norm_ascii(d)
            if not dn:
                continue
            if len(dn) >= 5 and dn in qa:
                best = max(best, 1.0 + min(0.4, len(dn) / 40.0))
            else:
                d_toks = {w for w in re.findall(r"[a-z0-9]{3,}", dn) if w not in {"les", "des", "une", "pour", "avec", "dans", "sur"}}
                if d_toks:
                    ov = len(d_toks & q_toks) / float(len(d_toks))
                    if ov >= 0.70:
                        best = max(best, 0.85 * ov)
        return best

    def _executer_diagnostic(self, raw_q: str, qa: str, cap: CapaciteDynamique) -> Optional[Dict[str, Any]]:
        sp = cap.spec
        symp = [norm_ascii(x) for x in (sp.get("symptome_mots") or [])]
        intact = [norm_ascii(x) for x in (sp.get("indice_intact_mots") or [])]
        symp_hit = [w for w in symp if w and w in qa]
        if symp and not symp_hit:
            return None
        intact_hit = [w for w in intact if w and w in qa]
        # Si la règle exige un indice intact spécifique (ex. "s'allume" / "voyant"), l'utiliser pour l'abduction
        elim = list(sp.get("pistes_eliminees") or [])
        probs = list(sp.get("pistes_probables") or [])
        verifs = list(sp.get("verifications") or [])
        mneg = list(sp.get("interdits_mneg") or [])

        lines: List[str] = []
        if intact_hit and elim:
            lines.append(
                f"Puisqu'un signe de vie est présent ({', '.join(intact_hit[:2])}), on peut d'abord écarter : "
                + " ; ".join(elim) + "."
            )
        elif elim:
            lines.append("Pistes à écarter en priorité : " + " ; ".join(elim) + ".")

        if probs:
            lines.append("\nLes causes les plus probables (du plus simple au plus profond) :")
            for i, p in enumerate(probs, 1):
                lines.append(f"  {i}. {p}")
        if verifs:
            lines.append("\nVérifications rapides dans l'ordre :")
            for v in verifs:
                lines.append(f"  - {v}")
        if mneg:
            lines.append("\nÀ éviter absolument : " + " ; ".join(mneg) + ".")

        return {
            "cid": cap.cid,
            "type_cap": cap.type_cap,
            "titre": cap.titre,
            "domaine": cap.domaine,
            "synthese": "\n".join(lines).strip(),
            "faits": probs[:3],
            "data": {"eliminees": elim, "probables": probs, "symptome_hit": symp_hit, "intact_hit": intact_hit},
        }

    def _executer_calculateur(self, raw_q: str, qa: str, cap: CapaciteDynamique) -> Optional[Dict[str, Any]]:
        sp = cap.spec
        vars_spec = sp.get("variables") or []
        formule = str(sp.get("formule_ast") or "")
        unite = str(sp.get("unite_sortie") or "").strip()
        env: Dict[str, float] = {}
        extractions: List[str] = []

        # Extraire chaque variable par sa regex dédiée, ou par position numérique de repli
        all_nums = [float(x.replace(",", ".")) for x in re.findall(r"-?\d+(?:[.,]\d+)?", raw_q)]
        used_idx = 0
        for vs in vars_spec:
            nom = str(vs["nom"])
            lbl = str(vs.get("label") or nom)
            pat = str(vs.get("regex") or "")
            val: Optional[float] = None
            if pat:
                m = re.search(pat, raw_q, re.I)
                if m:
                    g = m.group(1) if m.lastindex else m.group(0)
                    val = float(g.replace(",", ".").replace(" ", ""))
            if val is None and used_idx < len(all_nums):
                val = all_nums[used_idx]
                used_idx += 1
            if val is None and "defaut" in vs:
                val = float(vs["defaut"])
            if val is None:
                return None
            env[nom] = val
            extractions.append(f"{lbl} = {_num_fr_fmt(val)}")

        try:
            res = evaluer_formule_ast_securisee(formule, env)
        except Exception:
            return None

        res_str = f"{_num_fr_fmt(res)} {unite}".strip()
        expl = str(sp.get("explication_modele") or "").strip()
        if expl:
            try:
                body = expl.format(resultat=res_str, **{k: _num_fr_fmt(v) for k, v in env.items()})
            except Exception:
                body = f"{cap.titre} : {res_str} ({', '.join(extractions)})."
        else:
            body = f"{cap.titre} ({', '.join(extractions)}) -> résultat exact : {res_str}."
        return {
            "cid": cap.cid,
            "type_cap": cap.type_cap,
            "titre": cap.titre,
            "domaine": cap.domaine,
            "synthese": body,
            "faits": [f"{cap.titre} = {res_str}"] + extractions[:3],
            "data": {"env": env, "resultat": round(res, 6), "unite": unite, "formule": formule},
        }

    def _executer_gabarit(self, raw_q: str, qa: str, cap: CapaciteDynamique) -> Optional[Dict[str, Any]]:
        sp = cap.spec
        modele = str(sp.get("modele_texte") or "").strip()
        if not modele:
            return None
        extracteurs = sp.get("extracteurs") or {}
        defauts = dict(sp.get("defauts") or {})
        vals = dict(defauts)
        for k, pat in extracteurs.items():
            try:
                m = re.search(str(pat), raw_q, re.I)
                if m:
                    g = m.group(1) if m.lastindex else m.group(0)
                    vals[k] = g.strip(" .?!,:;")
            except Exception:
                continue
        try:
            texte = modele.format(**vals)
        except Exception:
            texte = modele
        return {
            "cid": cap.cid,
            "type_cap": cap.type_cap,
            "titre": cap.titre,
            "domaine": cap.domaine,
            "synthese": texte,
            "faits": [cap.titre],
            "data": {"valeurs": vals},
        }

    def executer(self, question: str) -> Optional[Dict[str, Any]]:
        if not self._caps:
            return None
        raw = (question or "").strip()
        if len(raw) < 6:
            return None
        qa = norm_ascii(raw)
        # Ne pas déclencher une capacité procédurale/diagnostic sur une pure définition "C'est quoi X ?"
        if re.match(r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|d[ée]finis\b|qui\s+es-tu)\b", qa):
            return None

        q_toks = {w for w in re.findall(r"[a-z0-9]{3,}", qa)}
        scored: List[Tuple[float, CapaciteDynamique]] = []
        for cap in self._caps.values():
            sc = self._score_declencheurs(qa, q_toks, cap)
            if sc >= 0.68:
                scored.append((sc, cap))
        if not scored:
            return None
        scored.sort(key=lambda x: -x[0])

        for _sc, cap in scored[:3]:
            res: Optional[Dict[str, Any]] = None
            if cap.type_cap == "REGLE_DIAGNOSTIC":
                res = self._executer_diagnostic(raw, qa, cap)
            elif cap.type_cap == "CALCULATEUR_FORMULE":
                res = self._executer_calculateur(raw, qa, cap)
            elif cap.type_cap == "GABARIT_PARAMETRE":
                res = self._executer_gabarit(raw, qa, cap)
            if res is not None:
                return res
        return None
