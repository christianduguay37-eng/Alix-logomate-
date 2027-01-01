#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Moteur de Raisonnement Symbolique, Logique Formelle & Monotonie ISA V3 (100 % 0-Token).

Trois solveurs exacts et universels (0 GPU, 0 LLM, 0 par-cœur) branchables à la fois dans
le dialogue vivant d'Alix (`alix_logomate_pipeline.py`) et dans l'évaluateur QCM public :
  1. `SolveurLogiqueFormelle` :
     - Tables de vérité exhaustives (tautologie, contradiction, équivalence, consécution ⊨,
       négation, contraposée, réciproque, règles d'inférence classiques).
     - Vérification de traduction en logique des prédicats (FOL) depuis une clé de traduction
       (`c: Chris; Txy: x teaches y` + quantificateurs `∃`/`∀`).
     - Extraction structurée de la conclusion d'un argument naturel (FR/EN).
  2. `SolveurMathsSymbolique` (SymPy local) :
     - Résolution exacte d'équations, simplification algébrique, dérivées, intégrales,
       limites, factorisation/nombres puissants, réflexions géométriques, Pythagore/aires,
       combinatoire, et test par substitution exacte sur candidats QCM.
  3. `RaisonneurComparatifMonotone` (Logique monotone FR/EN) :
     - Résout les anaphores comparatives (`A est meilleur/plus grand/plus rapide que B,
       donc/mais _ ...`) via composition exacte des polarités (comparatif × connecteur × prédicat).
"""

from __future__ import annotations

import itertools
import math
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from alix_2d_schema import norm_ascii

_SYMPY_TRANS = standard_transformations + (implicit_multiplication_application, convert_xor)


@dataclass
class VerdictSymbolique:
    domaine: str                    # LOGIQUE_FORMELLE | LOGIQUE_PREDICATS | CONCLUSION_ARG | MATHS_SYMPY | MONOTONIE_COMP
    indice_choix: Optional[int]     # Index 0..k-1 dans les choix QCM (ou None en mode libre)
    confiance: float                # 0.0 .. 1.0
    reponse_texte: str
    preuve: str


# ==============================================================================
# 1. SOLVEUR DE LOGIQUE FORMELLE (PROPOSITIONNELLE + FOL + CONCLUSION)
# ==============================================================================

_OP_NORM_MAP = [
    ("↔", "<->"), ("⇔", "<->"), ("≡", "<->"), ("iff", "<->"),
    ("→", "->"), ("⇒", "->"), ("⊃", "->"),
    ("¬", "~"), ("−", "~"), ("!", "~"),
    ("∧", "&"), ("•", "&"), ("·", "&"), ("∙", "&"), ("*", "&"),
    ("∨", "|"),
]


def _tokenize_prop(expr: str) -> Optional[List[str]]:
    s = (expr or "").strip()
    if not s:
        return None
    for a, b in _OP_NORM_MAP:
        s = s.replace(a, f" {b} ")
    # 'v' minuscule isolé entouré d'espaces ou parenthèses/majuscules = OU logique (disjonction)
    s = re.sub(r"(?<=[\sA-Z\)])v(?=[\s~A-Z\(])", " | ", s)
    s = re.sub(r"\b(?:and|et)\b", " & ", s, flags=re.I)
    s = re.sub(r"\b(?:or|ou)\b", " | ", s, flags=re.I)
    s = re.sub(r"\b(?:not|non)\b", " ~ ", s, flags=re.I)
    # Normaliser les délimiteurs [ ] { } en ( )
    s = s.replace("[", "(").replace("]", ")").replace("{", "(").replace("}", ")")
    toks = re.findall(r"<->|->|[~&|\(\)]|[A-Z][0-9]*", s)
    # Vérifier qu'on n'a pas jeté de vrais mots (hors connecteurs)
    leftover = re.sub(r"<->|->|[~&|\(\)\s]|[A-Z][0-9]*", "", s)
    if leftover:
        return None
    return toks if toks else None


class _PropParser:
    """Parseur récursif descendant exact pour la logique propositionnelle."""

    def __init__(self, toks: List[str]):
        self.toks = toks
        self.pos = 0

    def peek(self) -> Optional[str]:
        return self.toks[self.pos] if self.pos < len(self.toks) else None

    def eat(self, expected: Optional[str] = None) -> str:
        t = self.peek()
        if t is None or (expected is not None and t != expected):
            raise ValueError(f"Attendu {expected}, vu {t}")
        self.pos += 1
        return t

    def parse(self) -> Any:
        node = self.parse_iff()
        if self.pos != len(self.toks):
            raise ValueError("Tokens restants")
        return node

    def parse_iff(self) -> Any:
        left = self.parse_imp()
        while self.peek() == "<->":
            self.eat("<->")
            right = self.parse_imp()
            left = ("<->", left, right)
        return left

    def parse_imp(self) -> Any:
        left = self.parse_or()
        if self.peek() == "->":
            self.eat("->")
            right = self.parse_imp()  # associatif à droite
            return ("->", left, right)
        return left

    def parse_or(self) -> Any:
        left = self.parse_and()
        while self.peek() == "|":
            self.eat("|")
            right = self.parse_and()
            left = ("|", left, right)
        return left

    def parse_and(self) -> Any:
        left = self.parse_not()
        while self.peek() == "&":
            self.eat("&")
            right = self.parse_not()
            left = ("&", left, right)
        return left

    def parse_not(self) -> Any:
        if self.peek() == "~":
            self.eat("~")
            return ("~", self.parse_not())
        return self.parse_atom()

    def parse_atom(self) -> Any:
        t = self.peek()
        if t == "(":
            self.eat("(")
            node = self.parse_iff()
            self.eat(")")
            return node
        if t is not None and re.fullmatch(r"[A-Z][0-9]*", t):
            self.eat()
            return ("VAR", t)
        raise ValueError(f"Atome invalide: {t}")


def _parse_prop(expr: str) -> Optional[Any]:
    toks = _tokenize_prop(expr)
    if not toks:
        return None
    try:
        return _PropParser(toks).parse()
    except Exception:
        return None


def _vars_prop(ast_node: Any) -> Set[str]:
    op = ast_node[0]
    if op == "VAR":
        return {ast_node[1]}
    if op == "~":
        return _vars_prop(ast_node[1])
    return _vars_prop(ast_node[1]) | _vars_prop(ast_node[2])


def _eval_prop(ast_node: Any, env: Dict[str, bool]) -> bool:
    op = ast_node[0]
    if op == "VAR":
        return env[ast_node[1]]
    if op == "~":
        return not _eval_prop(ast_node[1], env)
    a = _eval_prop(ast_node[1], env)
    b = _eval_prop(ast_node[2], env)
    if op == "&":
        return a and b
    if op == "|":
        return a or b
    if op == "->":
        return (not a) or b
    if op == "<->":
        return a == b
    raise ValueError(op)


def verifier_consecution_prop(premisses: List[Any], conclusion: Any) -> Tuple[bool, Optional[Dict[str, bool]]]:
    """Vérifie par table de vérité exhaustive si `premisses ⊨ conclusion`."""
    vs: Set[str] = set(_vars_prop(conclusion))
    for p in premisses:
        vs |= _vars_prop(p)
    vlist = sorted(vs)
    if len(vlist) > 10:
        return False, None
    for vals in itertools.product((False, True), repeat=len(vlist)):
        env = dict(zip(vlist, vals))
        if all(_eval_prop(p, env) for p in premisses) and not _eval_prop(conclusion, env):
            return False, env
    return True, None


def sont_equivalentes_prop(a: Any, b: Any) -> bool:
    vs = sorted(_vars_prop(a) | _vars_prop(b))
    if len(vs) > 10:
        return False
    for vals in itertools.product((False, True), repeat=len(vs)):
        env = dict(zip(vs, vals))
        if _eval_prop(a, env) != _eval_prop(b, env):
            return False
    return True


def classifier_formule_prop(a: Any) -> str:
    vs = sorted(_vars_prop(a))
    if len(vs) > 10:
        return "UNKNOWN"
    t_cnt = f_cnt = 0
    for vals in itertools.product((False, True), repeat=len(vs)):
        env = dict(zip(vs, vals))
        if _eval_prop(a, env):
            t_cnt += 1
        else:
            f_cnt += 1
    if f_cnt == 0:
        return "TAUTOLOGY"
    if t_cnt == 0:
        return "CONTRADICTION"
    return "CONTINGENT"


class SolveurLogiqueFormelle:
    """Résout logique propositionnelle, traduction FOL et extraction de conclusion (0 token)."""

    _CONC_MARKERS = re.compile(
        r"\b(therefore|thus|hence|consequently|accordingly|so\s+(?:it\s+follows|we\s+must|he|she|they|it|the)|"
        r"it\s+follows\s+that|which\s+shows\s+that|proves\s+that|we\s+may\s+conclude|"
        r"donc|par\s+cons[eé]quent|ainsi|il\s+en\s+r[eé]sulte\s+que)\b",
        re.IGNORECASE,
    )
    _PREM_MARKERS = re.compile(
        r"\b(because|since|given\s+that|for\s+the\s+reason\s+that|assuming\s+that|as\s+shown\s+by|"
        r"car|puisque|parce\s+que|[eé]tant\s+donn[eé]\s+que)\b",
        re.IGNORECASE,
    )

    def resoudre_qcm(self, question: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        q = (question or "").strip()
        ql = q.lower()

        # 1. Traduction prédicats simple avec clé explicite "(c: Chris; d: David; Txy: x teaches y)"
        v_fol = self._resoudre_traduction_fol(q, choices)
        if v_fol is not None:
            return v_fol

        # 2. Formules propositionnelles : validité / équivalence / tautologie / contradiction / consécution
        v_prop = self._resoudre_propositionnel(q, choices)
        if v_prop is not None:
            return v_prop

        # 3. Extraction de la conclusion d'un argument naturel ("Identify the conclusion of the following argument")
        if re.search(r"\b(?:identify\s+the\s+conclusion|what\s+is\s+the\s+conclusion|quelle\s+est\s+la\s+conclusion)\b", ql):
            v_conc = self._resoudre_conclusion_argument(q, choices)
            if v_conc is not None:
                return v_conc

        return None

    def _resoudre_traduction_fol(self, q: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        # Chercher une clé de traduction entre parenthèses ou après "translation key:"
        m_key = re.search(r"\(([^()]{8,260})\)\s*$", q)
        key_txt = m_key.group(1) if m_key else ""
        if not key_txt:
            m_k2 = re.search(r"translation\s+key\s*:\s*(.+)$", q, re.I | re.S)
            if m_k2:
                key_txt = m_k2.group(1)
        if not key_txt:
            return None

        # Parser constantes ("d: David") et prédicats binaires/unaires ("Txy: x teaches y", "Ax: x is an apartment")
        consts: Dict[str, str] = {}   # norm_name -> letter
        preds2: Dict[str, Tuple[str, str]] = {}  # pred_letter -> (pattern_verb, raw)
        preds1: Dict[str, str] = {}   # pred_letter -> noun/adj description
        for seg in re.split(r"[;\n]+", key_txt):
            seg = seg.strip()
            mc = re.match(r"^([a-z])\s*:\s*([A-Z][a-zA-Z' -]{1,35})$", seg)
            if mc:
                consts[norm_ascii(mc.group(2))] = mc.group(1)
                continue
            mp2 = re.match(r"^([A-Z])xy\s*:\s*x\s+(.+?)\s+y\b", seg)
            if mp2:
                preds2[mp2.group(1)] = (norm_ascii(mp2.group(2)), seg)
                continue
            mp1 = re.match(r"^([A-Z])x\s*:\s*x\s+(?:is\s+(?:an?\s+)?)?(.+)$", seg)
            if mp1:
                preds1[mp1.group(1)] = norm_ascii(mp1.group(2))

        # Cas A : Phrase anglaise -> formule atomique FOL ("Select the best translation into predicate logic. David teaches Chris.")
        if re.search(r"\btranslation\s+into\s+predicate\s+logic\b", q, re.I) and consts:
            body = q[: m_key.start()].strip() if m_key else q
            body = re.sub(r"^.*?predicate\s+logic\.?\s*", "", body, flags=re.I).strip(" .")
            body_l = norm_ascii(body)
            # Prédicat binaire `A <verb> B`
            for p_let, (v_pat, _) in preds2.items():
                for n1, c1 in consts.items():
                    for n2, c2 in consts.items():
                        if re.search(rf"\b{re.escape(n1)}\s+{re.escape(v_pat)}\s+{re.escape(n2)}\b", body_l):
                            target = f"{p_let}{c1}{c2}"
                            # Gérer négation devant la phrase ("not", "doesn't", "does not")
                            is_neg = bool(re.search(r"\b(?:not|doesn't|does\s+not|never)\b", body_l))
                            for i, ch in enumerate(choices):
                                ch_clean = re.sub(r"\s+", "", ch)
                                if is_neg and ch_clean in (f"~{target}", f"¬{target}", f"-{target}"):
                                    return VerdictSymbolique("LOGIQUE_PREDICATS", i, 0.96, ch, f"FOL exact: ¬{target}")
                                if not is_neg and ch_clean == target:
                                    return VerdictSymbolique("LOGIQUE_PREDICATS", i, 0.96, ch, f"FOL exact: {target}")
            # Prédicat unaire simple `A is <P>`
            if not preds2 and preds1:
                for p_let, desc in preds1.items():
                    for n1, c1 in consts.items():
                        if n1 in body_l and desc in body_l:
                            target = f"{p_let}{c1}"
                            is_neg = bool(re.search(r"\b(?:not|isn't|is\s+not)\b", body_l))
                            for i, ch in enumerate(choices):
                                ch_clean = re.sub(r"\s+", "", ch)
                                if (not is_neg and ch_clean == target) or (is_neg and ch_clean in (f"~{target}", f"¬{target}")):
                                    return VerdictSymbolique("LOGIQUE_PREDICATS", i, 0.93, ch, f"FOL unaire exact: {ch_clean}")

        # Cas B : Formule FOL -> interprétation anglaise ("Select the best English interpretation of the given proposition")
        if re.search(r"\bEnglish\s+interpretation\b", q, re.I) and (preds1 or preds2):
            m_f = re.search(r"([(\[∃∀~¬][^\n]{5,120}[)\]])\s*$", q)
            if not m_f:
                # Chercher formule entre le key et la fin ou sur la dernière ligne
                m_f = re.search(r"(\([∃∀x y][^.\n]{4,110})", q)
            if m_f:
                form = m_f.group(1)
                starts_exists = bool(re.match(r"^\s*\(?\s*∃", form))
                starts_forall = bool(re.match(r"^\s*\(?\s*∀", form))
                has_neg_forall = bool(re.match(r"^\s*[~¬]\s*\(?\s*∃", form)) or ("→ ~" in form or "⊃ ~" in form or "-> ~" in form)
                scores: List[float] = []
                for ch in choices:
                    cl = norm_ascii(ch)
                    sc = 0.0
                    if starts_exists and re.match(r"^(?:some|there\s+is|at\s+least\s+one)\b", cl):
                        sc += 1.5
                    elif starts_forall and not has_neg_forall and re.match(r"^(?:all|every|any|each)\b", cl):
                        sc += 1.5
                    elif has_neg_forall and re.match(r"^(?:no|none|not\s+all|nothing)\b", cl):
                        sc += 1.5
                    # Bonus sur correspondance de l'ordre des prédicats présents dans la formule
                    for p_let, desc in preds1.items():
                        if p_let in form and any(w in cl for w in desc.split() if len(w) >= 4):
                            sc += 0.4
                    for p_let, (v_pat, _) in preds2.items():
                        if p_let in form and any(w in cl for w in v_pat.split() if len(w) >= 4):
                            sc += 0.5
                    scores.append(sc)
                order = sorted(range(len(scores)), key=lambda i: -scores[i])
                if len(order) >= 2 and scores[order[0]] - scores[order[1]] >= 0.8:
                    return VerdictSymbolique(
                        "LOGIQUE_PREDICATS",
                        order[0],
                        0.78,
                        choices[order[0]],
                        f"Quantificateur + prédicats FOL alignés (score={scores[order[0]]:.1f} vs {scores[order[1]]:.1f})",
                    )
        return None

    def _resoudre_propositionnel(self, q: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        ql = q.lower()
        # Extraire des formules propositionnelles candidate dans les choix
        parsed_choices = [_parse_prop(ch) for ch in choices]

        # A. "Which of the following is a tautology / contradiction / logically equivalent to <F>?"
        if any(p is not None for p in parsed_choices):
            if "tautolog" in ql or "valid" in ql:
                hits = [i for i, p in enumerate(parsed_choices) if p is not None and classifier_formule_prop(p) == "TAUTOLOGY"]
                if len(hits) == 1:
                    return VerdictSymbolique("LOGIQUE_FORMELLE", hits[0], 0.98, choices[hits[0]], "Table de vérité exhaustive : unique TAUTOLOGIE")
            if "contradict" in ql or "self-contradict" in ql or "unsatisfiable" in ql:
                hits = [i for i, p in enumerate(parsed_choices) if p is not None and classifier_formule_prop(p) == "CONTRADICTION"]
                if len(hits) == 1:
                    return VerdictSymbolique("LOGIQUE_FORMELLE", hits[0], 0.98, choices[hits[0]], "Table de vérité exhaustive : unique CONTRADICTION")

            # Équivalence à une formule présente dans la question
            m_fq = re.search(r"([(~¬A-Z][A-Z0-9\s~¬&|•·∨∧→⊃↔≡\-\>\<()\[\]]{2,80})", q)
            if m_fq and re.search(r"\b(?:equivalent|same\s+truth|contrapositive|negation)\b", ql):
                q_ast = _parse_prop(m_fq.group(1).strip(" .?:;"))
                if q_ast is not None:
                    target_ast = ("~", q_ast) if "negation" in ql else q_ast
                    hits = [i for i, p in enumerate(parsed_choices) if p is not None and sont_equivalentes_prop(p, target_ast)]
                    if len(hits) == 1:
                        return VerdictSymbolique("LOGIQUE_FORMELLE", hits[0], 0.98, choices[hits[0]], "Équivalence vérifiée par table de vérité exhaustive")

            # Consécution : prémisses dans la question ("1. ... 2. ... / ∴ ?" ou "P1, P2 ⊢ ?") -> quel choix en découle ?
            prem_lines = re.findall(r"(?:^|\n|\d+\.\s*)([(~¬A-Z][A-Z0-9\s~¬&|•·∨∧→⊃↔≡\-\>\<()\[\]]{1,65})", q)
            prems = [p for ln in prem_lines if (p := _parse_prop(ln.strip(" .,;"))) is not None]
            if prems and all(p is not None for p in parsed_choices):
                hits = [i for i, p in enumerate(parsed_choices) if p is not None and verifier_consecution_prop(prems, p)[0]]
                if len(hits) == 1:
                    return VerdictSymbolique("LOGIQUE_FORMELLE", hits[0], 0.96, choices[hits[0]], "Consécution logique exacte par table de vérité")

        # B. Question donnant un argument propositionnel complet ("Prem1. Prem2. / ∴ Conc") et choix = Valid / Invalid
        if re.search(r"[/∴⊢]", q) and any("valid" in ch.lower() for ch in choices):
            parts = re.split(r"[/∴⊢]+", q)
            if len(parts) >= 2:
                m_conc = re.match(r"\s*([(~¬A-Z][A-Z0-9\s~¬&|•·∨∧→⊃↔≡\-\>\<()\[\]]{0,60})", parts[-1])
                conc_ast = _parse_prop(m_conc.group(1).strip(" .?\n")) if m_conc else None
                prem_chunks = re.split(r"[;\n]|(?:\d+\.\s*)", parts[0])
                prems = [p for ck in prem_chunks if (p := _parse_prop(ck.strip(" .,"))) is not None]
                if prems and conc_ast is not None:
                    is_val, ce = verifier_consecution_prop(prems, conc_ast)
                    for i, ch in enumerate(choices):
                        cl = ch.lower().strip()
                        if is_val and re.search(r"\bvalid\b", cl) and "invalid" not in cl:
                            return VerdictSymbolique("LOGIQUE_FORMELLE", i, 0.97, ch, "Argument VALIDE par table de vérité exhaustive")
                        if (not is_val) and re.search(r"\binvalid\b", cl):
                            return VerdictSymbolique("LOGIQUE_FORMELLE", i, 0.97, ch, f"Argument INVALIDE (contre-exemple : {ce})")

        return None

    def _resoudre_conclusion_argument(self, q: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        """Repère la conclusion d'un argument naturel via marqueurs conclusifs / prémisses + position."""
        # Isoler le texte de l'argument après la consigne
        arg = re.sub(r"^.*?(?:following\s+argument|argument\s+suivant)[^.:\n]*[.:\n]\s*", "", q, flags=re.I | re.S).strip()
        if not arg:
            return None
        arg_n = norm_ascii(arg)
        scores: List[float] = []
        for ch in choices:
            cn = norm_ascii(ch).strip(" .")
            if not cn:
                scores.append(-10.0)
                continue
            sc = 0.0
            # Trouver où apparaît ce choix dans l'argument
            key_frag = cn[:42]
            pos = arg_n.find(key_frag)
            if pos >= 0:
                before = arg_n[max(0, pos - 40) : pos]
                if self._CONC_MARKERS.search(before):
                    sc += 2.5
                if self._PREM_MARKERS.search(before):
                    sc -= 2.2
                # Une conclusion se trouve souvent en toute fin OU tout début de paragraphe
                rel_pos = pos / float(max(1, len(arg_n)))
                if rel_pos >= 0.65:
                    sc += 0.6
                elif rel_pos <= 0.12:
                    sc += 0.35
            # Marqueurs déontiques / évaluatifs propres à une conclusion ("must", "should", "ought", "clearly")
            if re.search(r"\b(?:must|should|ought|therefore|thus|hence|cannot\s+be|il\s+faut|doit)\b", cn):
                sc += 0.9
            if self._PREM_MARKERS.match(cn):
                sc -= 1.5
            scores.append(sc)

        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        if len(order) >= 2 and scores[order[0]] >= 0.8 and (scores[order[0]] - scores[order[1]]) >= 0.8:
            return VerdictSymbolique(
                "CONCLUSION_ARG",
                order[0],
                min(0.88, 0.55 + 0.15 * (scores[order[0]] - scores[order[1]])),
                choices[order[0]],
                f"Structure argumentative : marqueurs conclusifs vs prémisses (score={scores[order[0]]:.2f} vs {scores[order[1]]:.2f})",
            )
        return None


# ==============================================================================
# 2. SOLVEUR MATHÉMATIQUE SYMBOLIQUE 0-TOKEN (SYMPY)
# ==============================================================================

def _clean_latex_to_sympy(expr: str) -> str:
    s = (expr or "").strip()
    s = s.replace("$", "").replace("–", "-").replace("−", "-").replace("×", "*").replace("÷", "/")
    s = s.replace("^", "**")
    s = re.sub(r"\\frac\s*\{([^{}]+)\}\s*\{([^{}]+)\}", r"((\1)/(\2))", s)
    s = re.sub(r"\\sqrt\s*\{([^{}]+)\}", r"sqrt(\1)", s)
    s = re.sub(r"\\sqrt\s*([0-9a-zA-Z])", r"sqrt(\1)", s)
    s = s.replace("\\pi", "pi").replace("π", "pi").replace("\\cdot", "*").replace("\\times", "*")
    s = s.replace("\\left", "").replace("\\right", "").replace("\\,", "").replace("\\ ", " ")
    s = re.sub(r"\\[a-zA-Z]+", "", s)
    return s.strip()


def _parse_sympy_safe(expr: str) -> Optional[sp.Expr]:
    s = _clean_latex_to_sympy(expr)
    if not s or len(s) > 120:
        return None
    # Éviter de parser des phrases anglaises longues
    if len(re.findall(r"[a-zA-Z]{4,}", re.sub(r"\b(?:sqrt|sin|cos|tan|log|exp|pi|abs|oo)\b", "", s))) >= 2:
        return None
    try:
        return parse_expr(s, transformations=_SYMPY_TRANS, evaluate=True)
    except Exception:
        return None


def _sympy_equal(a: sp.Expr, b: sp.Expr) -> bool:
    try:
        diff = sp.simplify(a - b)
        if diff == 0:
            return True
        if a.is_number and b.is_number:
            return abs(complex(a.evalf()) - complex(b.evalf())) < 1e-6
    except Exception:
        return False
    return False


class SolveurMathsSymbolique:
    """Résout équations, calculs, propriétés arithmétiques & géométrie exacte avec SymPy (0 token)."""

    def resoudre_qcm(self, question: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        q = (question or "").strip()
        ql = q.lower()

        # 1. Propriété arithmétique de "powerful number" / factorisation / divisibilité testable sur choix entiers
        v_nt = self._resoudre_theorie_nombres(q, choices)
        if v_nt is not None:
            return v_nt

        # 2. Géométrie exacte : réflexion de points sur y=x, y=-x, x-axis, y-axis ; rectangle + diagonale
        v_geo = self._resoudre_geometrie(q, choices)
        if v_geo is not None:
            return v_geo

        # 3. Dérivée / Intégrale / Limite explicite
        v_calc = self._resoudre_calcul_diff_int(q, choices)
        if v_calc is not None:
            return v_calc

        # 4. Équation explicite dans la question -> résoudre avec SymPy ou tester les choix par substitution !
        v_eq = self._resoudre_equation_ou_eval(q, choices)
        if v_eq is not None:
            return v_eq

        return None

    def _match_sympy_choice(self, val: sp.Expr, choices: Sequence[str]) -> Optional[int]:
        hits = []
        for i, ch in enumerate(choices):
            # Gérer les choix sous forme "x = 5" ou juste "5"
            c_clean = re.sub(r"^[a-zA-Z]\s*=\s*", "", ch.strip())
            pc = _parse_sympy_safe(c_clean)
            if pc is not None and _sympy_equal(val, pc):
                hits.append(i)
        return hits[0] if len(hits) == 1 else None

    def _resoudre_theorie_nombres(self, q: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        ql = q.lower()
        # Vérifier si tous les choix sont des entiers
        ints: List[Optional[int]] = []
        for ch in choices:
            m = re.fullmatch(r"\s*([+-]?\d+)\s*", ch.replace(",", ""))
            ints.append(int(m.group(1)) if m else None)
        if not all(v is not None for v in ints):
            return None
        vals = [int(v) for v in ints]  # type: ignore[arg-type]

        # A. Nombre "powerful" (p^2 divise n pour tout facteur premier p de n)
        if "powerful" in ql and ("p^2" in ql or "p**2" in ql or "square" in ql):
            hits = [i for i, n in enumerate(vals) if n > 0 and all(exp >= 2 for exp in sp.factorint(n).values())]
            if len(hits) == 1:
                return VerdictSymbolique("MATHS_SYMPY", hits[0], 0.99, choices[hits[0]], f"Factorisation exacte : {vals[hits[0]]} = {sp.factorint(vals[hits[0]])}")

        # B. Nombre premier ("which ... is prime")
        if re.search(r"\bwhich\b.{0,35}\bprime\b", ql) and "not" not in ql:
            hits = [i for i, n in enumerate(vals) if sp.isprime(n)]
            if len(hits) == 1:
                return VerdictSymbolique("MATHS_SYMPY", hits[0], 0.99, choices[hits[0]], f"Test de primalité exact : {vals[hits[0]]}")

        # C. PGCD / PPCM (GCD / LCM)
        m_gcd = re.search(r"\b(?:gcd|greatest\s+common\s+divisor|pgcd)\b[^0-9]{0,20}(\d+)\s*(?:and|,|et)\s*(\d+)", ql)
        if m_gcd:
            g = math.gcd(int(m_gcd.group(1)), int(m_gcd.group(2)))
            if g in vals:
                idx = vals.index(g)
                return VerdictSymbolique("MATHS_SYMPY", idx, 0.99, choices[idx], f"gcd({m_gcd.group(1)}, {m_gcd.group(2)}) = {g}")
        m_lcm = re.search(r"\b(?:lcm|least\s+common\s+multiple|ppcm)\b[^0-9]{0,20}(\d+)\s*(?:and|,|et)\s*(\d+)", ql)
        if m_lcm:
            a, b = int(m_lcm.group(1)), int(m_lcm.group(2))
            l = abs(a * b) // math.gcd(a, b)
            if l in vals:
                idx = vals.index(l)
                return VerdictSymbolique("MATHS_SYMPY", idx, 0.99, choices[idx], f"lcm({a}, {b}) = {l}")

        # D. Reste de division / modulo ("remainder when A is divided by B")
        m_rem = re.search(r"\bremainder\s+when\s+([0-9\^\*\+\-\s\(\)]{2,40})\s+is\s+divided\s+by\s+(\d+)", ql)
        if m_rem:
            expr_e = _parse_sympy_safe(m_rem.group(1))
            mod_b = int(m_rem.group(2))
            if expr_e is not None and expr_e.is_integer and mod_b > 0:
                rem = int(expr_e) % mod_b
                if rem in vals:
                    idx = vals.index(rem)
                    return VerdictSymbolique("MATHS_SYMPY", idx, 0.99, choices[idx], f"({m_rem.group(1)}) mod {mod_b} = {rem}")

        return None

    def _resoudre_geometrie(self, q: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        ql = q.lower()
        # A. Réflexion de points (x, y) sur y = x, y = -x, x-axis, y-axis
        if "reflect" in ql:
            pts_raw = re.findall(r"\(\s*([+-–−]?\s*\d+)\s*,\s*([+-–−]?\s*\d+)\s*\)", q)
            if pts_raw:
                pts = [(int(a.replace("–", "-").replace("−", "-").replace(" ", "")),
                        int(b.replace("–", "-").replace("−", "-").replace(" ", ""))) for a, b in pts_raw]
                ref: Optional[Set[Tuple[int, int]]] = None
                if re.search(r"\by\s*=\s*x\b", ql):
                    ref = {(y, x) for x, y in pts}
                elif re.search(r"\by\s*=\s*[–−-]\s*x\b", ql):
                    ref = {(-y, -x) for x, y in pts}
                elif "x-axis" in ql or "x axis" in ql:
                    ref = {(x, -y) for x, y in pts}
                elif "y-axis" in ql or "y axis" in ql:
                    ref = {(-x, y) for x, y in pts}
                if ref is not None:
                    # Chercher si on demande "which ... is NOT a vertex" ou "which ... IS a vertex"
                    ask_not = bool(re.search(r"\bnot\b", ql))
                    hits = []
                    for i, ch in enumerate(choices):
                        mp = re.fullmatch(r"\s*\(\s*([+-–−]?\s*\d+)\s*,\s*([+-–−]?\s*\d+)\s*\)\s*", ch)
                        if mp:
                            p_ch = (int(mp.group(1).replace("–", "-").replace("−", "-").replace(" ", "")),
                                    int(mp.group(2).replace("–", "-").replace("−", "-").replace(" ", "")))
                            if (not ask_not and p_ch in ref) or (ask_not and p_ch not in ref):
                                hits.append(i)
                    if len(hits) == 1:
                        return VerdictSymbolique("MATHS_SYMPY", hits[0], 0.98, choices[hits[0]], f"Réflexion géométrique exacte -> {sorted(ref)}")

        # B. Rectangle avec ratio longueur/largeur et diagonale -> aire ("length of a rectangle is twice its width... diagonal is D, find area")
        if "rectangle" in ql and "diagonal" in ql and "area" in ql:
            ratio = 2 if ("twice" in ql or "2 times" in ql) else (3 if ("three times" in ql or "triple" in ql) else None)
            m_d = re.search(r"diagonal\s+is\s+([^,.;?]{1,25})", q, re.I)
            if ratio and m_d:
                d_expr = _parse_sympy_safe(m_d.group(1))
                if d_expr is not None and d_expr.is_number:
                    # w^2 + (ratio*w)^2 = d^2 -> w^2 = d^2 / (1 + ratio^2) -> area = ratio * w^2
                    area = sp.simplify(ratio * (d_expr ** 2) / (1 + ratio ** 2))
                    idx = self._match_sympy_choice(area, choices)
                    if idx is not None:
                        return VerdictSymbolique("MATHS_SYMPY", idx, 0.99, choices[idx], f"Pythagore exact : Aire = {ratio}·d²/(1+{ratio}²) = {area}")

        return None

    def _resoudre_calcul_diff_int(self, q: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        ql = q.lower()
        x = sp.Symbol("x")
        # Dérivée : "derivative of f(x) = ..."
        m_der = re.search(r"\bderivative\s+of\s+(?:[a-z]\(x\)\s*=\s*)?([^?.]{2,60})", q, re.I)
        if m_der:
            expr = _parse_sympy_safe(m_der.group(1))
            if expr is not None:
                d_val = sp.simplify(sp.diff(expr, x))
                idx = self._match_sympy_choice(d_val, choices)
                if idx is not None:
                    return VerdictSymbolique("MATHS_SYMPY", idx, 0.98, choices[idx], f"d/dx({expr}) = {d_val}")

        # Évaluation directe f(a) : "If f(x) = ..., what is f(3)?"
        m_fx = re.search(r"\b([a-z])\s*\(\s*([a-z])\s*\)\s*=\s*([^,.;?\n]{1,50})", q)
        if m_fx:
            fn_name, var_name, rhs_txt = m_fx.group(1), m_fx.group(2), m_fx.group(3)
            m_call = re.search(rf"\b{re.escape(fn_name)}\s*\(\s*([+-–−]?\d+(?:/\d+)?)\s*\)", q[m_fx.end():])
            if m_call:
                rhs = _parse_sympy_safe(rhs_txt)
                arg_v = _parse_sympy_safe(m_call.group(1))
                if rhs is not None and arg_v is not None:
                    val = sp.simplify(rhs.subs(sp.Symbol(var_name), arg_v))
                    idx = self._match_sympy_choice(val, choices)
                    if idx is not None:
                        return VerdictSymbolique("MATHS_SYMPY", idx, 0.98, choices[idx], f"{fn_name}({arg_v}) = {val}")

        return None

    def _resoudre_equation_ou_eval(self, q: str, choices: Sequence[str]) -> Optional[VerdictSymbolique]:
        # Chercher une équation explicite `LHS = RHS` contenant 1 inconnue (ex. `2x + 3 = 11`)
        eq_cands = re.findall(r"([0-9a-zA-Z\^\*\+\-\/\(\)\s\\\{\}$]{1,40}\s*=\s*[0-9a-zA-Z\^\*\+\-\/\(\)\s\\\{\}$]{1,40})", q)
        for eq_s in eq_cands:
            if "==" in eq_s:
                continue
            lhs_s, rhs_s = eq_s.split("=", 1)
            lhs = _parse_sympy_safe(lhs_s)
            rhs = _parse_sympy_safe(rhs_s)
            if lhs is None or rhs is None:
                continue
            syms = sorted(list((lhs - rhs).free_symbols), key=lambda s: s.name)
            if len(syms) == 1:
                var = syms[0]
                try:
                    sols = sp.solve(sp.Eq(lhs, rhs), var)
                except Exception:
                    sols = []
                if sols:
                    hits = []
                    for i, ch in enumerate(choices):
                        c_clean = re.sub(r"^[a-zA-Z]\s*=\s*", "", ch.strip())
                        pc = _parse_sympy_safe(c_clean)
                        if pc is not None and any(_sympy_equal(sol, pc) for sol in sols):
                            hits.append(i)
                    if len(hits) == 1:
                        return VerdictSymbolique("MATHS_SYMPY", hits[0], 0.96, choices[hits[0]], f"Résolution exacte de {lhs} = {rhs} -> {var} = {sols}")

        # Expression numérique pure à évaluer ("What is the value of <expr>?" / "Simplify <expr>")
        m_ev = re.search(r"\b(?:value\s+of|evaluate|simplify|compute|calculate|calcule|simplifie)\s+([^?.]{2,65})", q, re.I)
        if m_ev:
            ex = _parse_sympy_safe(m_ev.group(1))
            if ex is not None:
                val = sp.simplify(ex)
                idx = self._match_sympy_choice(val, choices)
                if idx is not None:
                    return VerdictSymbolique("MATHS_SYMPY", idx, 0.97, choices[idx], f"Évaluation exacte : {ex} = {val}")

        return None


# ==============================================================================
# 3. RAISONNEUR COMPARATIF & MONOTONE ISA V3 (WINOGRANDE + ANAPHORES FR/EN)
# ==============================================================================

# Paires d'adjectifs/verbes orientés (+1 = niveau élevé/positif/grand/fort, -1 = bas/négatif/petit/faible)
_POLAR_HIGH = frozenset({
    "better", "best", "stronger", "strongest", "bigger", "larger", "taller", "higher", "faster", "quicker",
    "richer", "wealthier", "smarter", "brighter", "more", "heavier", "harder", "difficult", "challenging",
    "tough", "tougher", "older", "longer", "wider", "deeper", "hotter", "warmer", "louder", "brighter",
    "expansive", "expensive", "pricier", "experienced", "skilled", "talented", "popular", "famous",
    "confident", "brave", "generous", "friendly", "healthy", "healthier", "cleaner", "safer", "easier",
    "meilleur", "plus grand", "plus fort", "plus rapide", "plus riche", "plus lourd", "plus difficile",
})
_POLAR_LOW = frozenset({
    "worse", "worst", "weaker", "weakest", "smaller", "shorter", "lower", "slower", "poorer", "less",
    "lighter", "easier", "easy", "simple", "simpler", "younger", "brief", "narrower", "shallower",
    "colder", "cooler", "quieter", "cheaper", "inexperienced", "unskilled", "shy", "afraid", "sick",
    "dirtier", "unsafe", "dangerous", "hard", "difficult",
    "pire", "plus petit", "plus faible", "plus lent", "plus pauvre", "plus leger", "plus facile",
})

# Paires d'axes alignés : (pôle haut dans la prémisse, pôle attendu pour le sujet A haut après "so/therefore")
_MONOTONE_AXES: List[Tuple[Set[str], Set[str], Set[str]]] = [
    # Compétence / qualité -> reçoit les tâches difficiles / gagne / est promu
    (
        {"better", "skilled", "experienced", "smarter", "talented", "stronger", "faster", "trained", "meilleur", "competent"},
        {"harder", "hard", "difficult", "challenging", "complex", "tough", "tougher", "won", "win", "promoted", "hired", "selected", "lead", "first", "ahead", "passed", "succeeded", "difficile", "gagne"},
        {"easier", "easy", "simple", "simpler", "basic", "lost", "lose", "fired", "rejected", "failed", "behind", "last", "struggled", "facile", "perdu"},
    ),
    # Taille / volume -> trop grand ne rentre pas / contient l'autre / lourd
    (
        {"bigger", "larger", "taller", "wider", "heavier", "longer", "thicker", "huge", "giant", "grand", "gros", "lourd"},
        {"heavy", "couldn't fit", "did not fit", "too big", "too large", "crushed", "broke", "reached", "blocked", "outside", "heavy"},
        {"fit", "fitted", "inside", "light", "carried", "small", "tiny", "narrow", "short"},
    ),
    # Richesse / coût -> peut acheter / cher
    (
        {"richer", "wealthier", "expensive", "pricier", "costly", "riche", "cher"},
        {"afford", "bought", "buy", "luxury", "paid", "donated", "splurged"},
        {"couldn't afford", "cheap", "budget", "saved", "borrowed", "debt", "broke"},
    ),
    # Santé / énergie / repos
    (
        {"healthier", "stronger", "rested", "energetic", "awake", "fit", "sain", "repose"},
        {"ran", "finished", "worked", "active", "recovered", "energetic", "alert"},
        {"tired", "exhausted", "collapsed", "slept", "sick", "hospital", "rested", "quit", "fatigue"},
    ),
    # Propreté / sécurité / qualité matérielle
    (
        {"cleaner", "safer", "newer", "sturdier", "sharper", "brighter", "warmer", "propre", "solide", "neuf"},
        {"used", "chose", "kept", "trusted", "cut", "lasted", "survived", "safe", "clean"},
        {"threw", "replaced", "avoided", "broke", "rusted", "dull", "dirty", "unsafe", "discarded"},
    ),
]


class RaisonneurComparatifMonotone:
    """Résout la monotonie comparative (ex. 'A is better than B so _ got the harder/easier cases')."""

    _COMP_PAT = re.compile(
        r"\b([A-Z][a-z]+|(?:the\s+)?[a-z]{3,18})\s+(?:is|was|are|were|seemed|felt|looked|has|had)\s+"
        r"(?:a\s+|an\s+)?(?:much\s+|far\s+|way\s+|significantly\s+|a\s+lot\s+)?(?:(more|less)\s+)?([a-z]{3,18})\s+"
        r"(?:[a-z]{2,18}\s+)?than\s+(?:the\s+)?([A-Z][a-z]+|[a-z]{3,18})\b",
        re.IGNORECASE,
    )

    def resoudre_anaphore_binaire(self, sentence: str, opt1: str, opt2: str) -> Optional[VerdictSymbolique]:
        s = (sentence or "").strip()
        if "_" not in s:
            return None
        m = self._COMP_PAT.search(s)
        if not m:
            return None

        ent_a = norm_ascii(m.group(1))
        mod = norm_ascii(m.group(2) or "")
        adj = norm_ascii(m.group(3))
        ent_b = norm_ascii(m.group(4))
        o1, o2 = norm_ascii(opt1), norm_ascii(opt2)

        # Identifier quel choix correspond à ent_a (sujet comparé) vs ent_b
        if o1 in ent_a or ent_a in o1:
            idx_a, idx_b = 0, 1
        elif o2 in ent_a or ent_a in o2:
            idx_a, idx_b = 1, 0
        else:
            return None

        # Isoler la clause après le comparatif (qui contient '_')
        tail = norm_ascii(s[m.end():])
        if "_" not in tail:
            return None

        # Direction du connecteur : causal (+1: so/therefore/because) vs concessif (-1: but/although/yet/however)
        conn_sign = -1 if re.search(r"\b(?:but|however|yet|although|though|despite|even\s+though|mais|pourtant|cependant)\b", tail) else +1
        # Polarité de la comparaison ("less X than" inverse le comparatif !)
        comp_sign = -1 if mod == "less" else +1

        # Chercher l'axe monotone correspondant à `adj`
        tail_toks = set(re.findall(r"[a-z']+", tail))
        for axis_high, outcome_high, outcome_low in _MONOTONE_AXES:
            adj_dir = 0
            if adj in axis_high:
                adj_dir = +1
            elif adj in _POLAR_LOW and (axis_high & _POLAR_HIGH):
                # Vérifier paire directe connue (worse/weaker/smaller/slower/poorer)
                if (adj == "worse" and "better" in axis_high) or (adj == "smaller" and "bigger" in axis_high) or (
                    adj == "poorer" and "richer" in axis_high
                ) or (adj == "weaker" and "stronger" in axis_high) or (adj == "slower" and "faster" in axis_high) or (
                    adj == "cheaper" and "expensive" in axis_high
                ) or (adj == "dirtier" and "cleaner" in axis_high):
                    adj_dir = -1
            if adj_dir == 0:
                continue

            # Vérifier la polarité de la conséquence dans `tail`
            hit_h = any((k in tail if " " in k else k in tail_toks) for k in outcome_high)
            hit_l = any((k in tail if " " in k else k in tail_toks) for k in outcome_low)
            if hit_h == hit_l:
                continue
            out_dir = +1 if hit_h else -1

            # Négation locale dans la clause finale inverse l'issue
            if re.search(r"\b(?:not|never|didn't|doesn't|couldn't|wasn't|weren't|won't|hardly|barely)\b", tail) and not (
                "couldn't fit" in tail or "did not fit" in tail or "couldn't afford" in tail
            ):
                out_dir *= -1

            # Produit exact des signes : +1 => ent_a (idx_a), -1 => ent_b (idx_b) !
            total = comp_sign * adj_dir * conn_sign * out_dir
            pick = idx_a if total > 0 else idx_b
            chosen = opt1 if pick == 0 else opt2
            return VerdictSymbolique(
                "MONOTONIE_COMP",
                pick,
                0.86,
                chosen,
                f"Monotonie comparative ({ent_a} [{mod} {adj}] {ent_b} ; conn={conn_sign:+d}, issue={out_dir:+d}) -> {chosen}",
            )
        return None


# ==============================================================================
# 4. FAÇADE UNIFIÉE (DIALOGUE ALIX + QCM PUBLICS · 100 % 0-TOKEN)
# ==============================================================================

class MoteurRaisonnementSymbolique0Token:
    """Orchestre Logique Formelle + SymPy Maths + Monotonie Comparative ISA V3 (0 token)."""

    def __init__(self) -> None:
        self.logique = SolveurLogiqueFormelle()
        self.maths = SolveurMathsSymbolique()
        self.monotonie = RaisonneurComparatifMonotone()

    def resoudre_qcm(self, question: str, choices: Sequence[str], kind: str = "generic") -> Optional[VerdictSymbolique]:
        if kind == "wino" and len(choices) == 2:
            # Dans Winogrande, extraire les 2 options brutes depuis les phrases complétées ou directement
            v = self.monotonie.resoudre_anaphore_binaire(question, choices[0], choices[1])
            if v is not None:
                return v
        v_log = self.logique.resoudre_qcm(question, choices)
        if v_log is not None:
            return v_log
        v_math = self.maths.resoudre_qcm(question, choices)
        if v_math is not None:
            return v_math
        return None

    def executer_demande_libre(self, raw_q: str) -> Optional[Dict[str, Any]]:
        """Point d'entrée conversationnel direct pour `alix_logomate_pipeline.py` (équations, dérivées, logique formelle)."""
        q = (raw_q or "").strip()
        if not q:
            return None
        ql = q.lower()

        # 1. Table de vérité / tautologie / validité directe : "vérifie logique : P -> Q ; P / Q" ou "tautologie : P | ~P"
        from cerveau_raisonnement.prose_raisonnement_0token import (
            rediger_derivee_prose,
            rediger_equation_prose,
            rediger_factorisation_prose,
            rediger_logique_prose,
            rediger_table_verite_prose,
        )
        m_log = re.match(r"^(?:logique|tautologie|verifie\s+la\s+formule|table\s+de\s+verite)\s*[:\-]\s*(.+)$", q, re.I)
        if m_log:
            body = m_log.group(1).strip()
            if "/" in body or "∴" in body or "⊢" in body:
                parts = re.split(r"[/∴⊢]+", body)
                prems = [p for ck in re.split(r"[;,]+", parts[0]) if (p := _parse_prop(ck.strip())) is not None]
                conc = _parse_prop(parts[-1].strip())
                if prems and conc is not None:
                    ok, ce = verifier_consecution_prop(prems, conc)
                    rep = rediger_logique_prose(parts[0].strip(), parts[-1].strip(), ok, ce)
                    return {
                        "mode": "RAISONNEMENT_SYMBOLIQUE/LOGIQUE_FORMELLE",
                        "statut_pipeline": "PROUVE" if ok else "REFUTE",
                        "signe_logique": 1 if ok else -1,
                        "synthese": rep,
                        "faits": [rep],
                    }
            ast_f = _parse_prop(body)
            if ast_f is not None:
                cls = classifier_formule_prop(ast_f)
                rep = rediger_table_verite_prose(body, cls)
                return {
                    "mode": "RAISONNEMENT_SYMBOLIQUE/TABLE_VERITE",
                    "statut_pipeline": "REFUTE" if cls == "CONTRADICTION" else "PROUVE",
                    "signe_logique": -1 if cls == "CONTRADICTION" else 1,
                    "synthese": rep,
                    "faits": [f"{body} -> {cls}"],
                }

        # 1B. Déduction logique naturelle en français (chaîne de 1 à N implications : Modus Ponens/Tollens chaîné & Sophismes)
        impls = re.findall(r"\b([A-Za-z][A-Za-z0-9_]*)\s*(?:->|=>|→|implique)\s*([A-Za-z][A-Za-z0-9_]*)\b", q, re.I)
        if impls and re.search(r"^(?:si\b|sachant\b|supposons\b)", q, re.I):
            vars_set = {u for u, _ in impls} | {v for _, v in impls}
            vars_lower = {v.lower(): v for v in vars_set}
            # Retirer les expressions d'implication pour isoler le fait observé (`non C`, `Q`, `P`, etc.)
            reste = re.sub(r"\b[A-Za-z][A-Za-z0-9_]*\s*(?:->|=>|→|implique)\s*[A-Za-z][A-Za-z0-9_]*\b", " ", q, flags=re.I)
            # Couper avant la question finale ("que peut-on conclure sur A ?")
            m_qpart = re.search(r"(?:que\s+peut[- ]on\s+conclure|quelle\s+est\s+la\s+conclusion|on\s+conclut\s+quoi)(?:\s+sur\s+([A-Za-z][A-Za-z0-9_]*))?", reste, re.I)
            target_var = vars_lower.get(m_qpart.group(1).lower()) if (m_qpart and m_qpart.group(1)) else None
            obs_zone = reste[: m_qpart.start()] if m_qpart else reste
            m_obs = re.search(r"\b(?:(non|pas|~|¬)\s*)?([A-Za-z][A-Za-z0-9_]*)\b(?!.*\b(?:non|pas|~|¬)?\s*[A-Za-z]\b)", obs_zone, re.I)
            # Rechercher explicitement une variable appartenant à `vars_set` dans `obs_zone`
            obs_hit: Optional[Tuple[bool, str]] = None
            for m_cand in re.finditer(r"\b(?:(non|pas|~|¬)\s*)?([A-Za-z][A-Za-z0-9_]*)\b", obs_zone, re.I):
                cand_v = m_cand.group(2)
                if cand_v.lower() in vars_lower:
                    obs_hit = (bool(m_cand.group(1)), vars_lower[cand_v.lower()])
            if obs_hit is not None:
                obs_neg, obs_v = obs_hit
                # Propagation exacte sur le graphe d'implications (Modus Ponens avant si vrai, Modus Tollens arrière si faux)
                fwd: Dict[str, List[str]] = {}
                bwd: Dict[str, List[str]] = {}
                for u, v in impls:
                    fwd.setdefault(u, []).append(v)
                    bwd.setdefault(v, []).append(u)

                if not obs_neg:
                    # Modus Ponens chaîné depuis obs_v = VRAI
                    reached: List[str] = []
                    cur = obs_v
                    seen = {cur}
                    while fwd.get(cur):
                        nxt = next((x for x in fwd[cur] if x not in seen), None)
                        if nxt is None:
                            break
                        seen.add(nxt)
                        reached.append(nxt)
                        cur = nxt
                    if reached and (target_var is None or target_var in reached):
                        cible = target_var or reached[-1]
                        chaine_s = " → ".join(f"{u} → {v}" for u, v in impls)
                        rep = f"Par Modus Ponens{' chaîné' if len(reached) > 1 else ''}, puisque {chaine_s} et que {obs_v} est vrai, on conclut logiquement {cible}."
                        return {"mode": "RAISONNEMENT_SYMBOLIQUE/MODUS_PONENS", "statut_pipeline": "PROUVE", "signe_logique": 1, "synthese": rep, "faits": [f"{chaine_s}, {obs_v} |- {cible}"]}
                    # Sinon affirmation du conséquent !
                    prev_nodes = bwd.get(obs_v) or []
                    cible_f = target_var or (prev_nodes[0] if prev_nodes else impls[0][0])
                    rep = f"Attention, on ne peut rien conclure sur {cible_f} : déduire {cible_f} à partir de {obs_v} serait le sophisme de l'affirmation du conséquent (une autre cause peut avoir produit {obs_v})."
                    return {"mode": "RAISONNEMENT_SYMBOLIQUE/SOPHISME_CONSEQUENT", "statut_pipeline": "REFUTE", "signe_logique": -1, "synthese": rep, "faits": [f"{obs_v} |/- {cible_f}"]}
                else:
                    # Modus Tollens chaîné depuis obs_v = FAUX (remonte les implications en sens inverse !)
                    reached_f: List[str] = []
                    cur = obs_v
                    seen = {cur}
                    while bwd.get(cur):
                        prv = next((x for x in bwd[cur] if x not in seen), None)
                        if prv is None:
                            break
                        seen.add(prv)
                        reached_f.append(prv)
                        cur = prv
                    if reached_f and (target_var is None or target_var in reached_f):
                        cible = target_var or reached_f[-1]
                        chaine_s = " et ".join(f"{u} → {v}" for u, v in impls)
                        etapes_mt = " → ".join([f"non {obs_v}"] + [f"non {x}" for x in reached_f])
                        rep = (
                            f"Par Modus Tollens{' chaîné' if len(reached_f) > 1 else ''}, puisque {chaine_s} "
                            f"et que {obs_v} est faux (non {obs_v}), on remonte la chaîne ({etapes_mt}) "
                            f"et on conclut logiquement non {cible}."
                        )
                        return {"mode": "RAISONNEMENT_SYMBOLIQUE/MODUS_TOLLENS", "statut_pipeline": "PROUVE", "signe_logique": 1, "synthese": rep, "faits": [f"{chaine_s}, ~{obs_v} |- ~{cible}"]}
                    # Sinon négation de l'antécédent !
                    nxt_nodes = fwd.get(obs_v) or []
                    cible_f = target_var or (nxt_nodes[0] if nxt_nodes else impls[-1][1])
                    rep = f"Attention, on ne peut rien conclure sur {cible_f} : déduire non {cible_f} à partir de non {obs_v} serait le sophisme de la négation de l'antécédent ({cible_f} peut quand même être vrai pour une autre raison)."
                    return {"mode": "RAISONNEMENT_SYMBOLIQUE/SOPHISME_ANTECEDENT", "statut_pipeline": "REFUTE", "signe_logique": -1, "synthese": rep, "faits": [f"~{obs_v} |/- ~{cible_f}"]}

        # 2. Résolution mathématique directe en conversation ("résous l'équation 3x - 7 = 14", "résous 2x + 5 = 17", "dérive x^3 + 2x", "factorise 392")
        m_res = re.match(
            r"^(?:resous|résous|solve|resoudre|résoudre)\s*(?:l'[ée]quation|l'equation|une\s+[ée]quation)?\s*[:\-]?\s*(.+?)\??$",
            q,
            re.I,
        )
        if m_res and "=" in m_res.group(1):
            lhs_s, rhs_s = m_res.group(1).split("=", 1)
            lhs, rhs = _parse_sympy_safe(lhs_s), _parse_sympy_safe(rhs_s)
            if lhs is not None and rhs is not None:
                syms = sorted(list((lhs - rhs).free_symbols), key=lambda s: s.name)
                if len(syms) == 1:
                    sols = sp.solve(sp.Eq(lhs, rhs), syms[0])
                    rep = rediger_equation_prose(lhs, rhs, syms[0], sols)
                    return {
                        "mode": "RAISONNEMENT_SYMBOLIQUE/EQUATION",
                        "statut_pipeline": "PROUVE",
                        "signe_logique": 1,
                        "synthese": rep,
                        "faits": [f"{syms[0]} = {sols}"],
                    }

        m_der = re.match(r"^(?:derive|dérive|derivée\s+de|dérivée\s+de)\s*[:\-]?\s*(.+?)\??$", q, re.I)
        if m_der:
            ex = _parse_sympy_safe(m_der.group(1))
            if ex is not None:
                x = sp.Symbol("x")
                d = sp.simplify(sp.diff(ex, x))
                rep = rediger_derivee_prose(ex, d)
                return {
                    "mode": "RAISONNEMENT_SYMBOLIQUE/DERIVEE",
                    "statut_pipeline": "PROUVE",
                    "signe_logique": 1,
                    "synthese": rep,
                    "faits": [f"d/dx({ex}) = {d}"],
                }

        m_fac = re.match(r"^(?:factorise|factoriser|facteurs?\s+premiers?\s+de)\s*[:\-]?\s*(\d+)\??$", ql)
        if m_fac:
            n_val = int(m_fac.group(1))
            facs = sp.factorint(n_val)
            fac_str = " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(facs.items()))
            rep = rediger_factorisation_prose(n_val, fac_str)
            return {
                "mode": "RAISONNEMENT_SYMBOLIQUE/FACTORISATION",
                "statut_pipeline": "PROUVE",
                "signe_logique": 1,
                "synthese": rep,
                "faits": [f"{n_val} = {fac_str}"],
            }

        return None
