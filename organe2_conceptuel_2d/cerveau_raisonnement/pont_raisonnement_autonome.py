#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pont de Raisonnement & Liaison 100 % Autonome sur C: (0 dépendance D:\\ · 0 token · 0 GPU).

Réunit localement DANS Alix (sans jamais dépendre de la clé USB D:\\) :
  1. `GrapheLiaisonLocal` :
     - `alix_causal_backend_v10.db` (32 202 faits causaux bilingues FR/EN)
     - `cathedrale_conceptnet_mit.db` (3 423 004 arêtes typées : Causes, IsA, PartOf,
       UsedFor, CapableOf, HasPrerequisite, Antonym, DistinctFrom...)
     -> Chaînage causal avant (→ prévoir), arrière (← diagnostiquer), pont bidirectionnel
        multi-sauts (↔ relier A et B en <= 3 sauts), et vérification d'antonymie/incompatibilité (⊥).
  2. `PontRaisonnementAutonome` :
     - Routeur dynamique selon l'énoncé (exactement comme un cerveau qui ne mobilise
       pas tout en même temps, mais active le bon registre : maths, logique, physique,
       chimie, biologie, CS, statistiques, sciences générales ou graphe causal 3,45M arêtes).
     - Intègre localement les solveurs exacts de `cerveau_raisonnement/capacites_forgees/`
       + notre `MoteurRaisonnementSymbolique0Token`.
"""

from __future__ import annotations

import collections
import pathlib
import re
import sqlite3
import sys
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
_CAP_DIR = _HERE / "capacites_forgees"
_SOLV_DIR = _HERE / "solveurs_logomate"

for _p in (str(_ORGANE2), str(_HERE), str(_CAP_DIR), str(_SOLV_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_2d_schema import norm_ascii
from moteur_raisonnement_symbolique_0token import MoteurRaisonnementSymbolique0Token
from .prose_raisonnement_0token import rediger_causes_ou_effets_prose, rediger_pont_prose


def _default_bases_dir() -> pathlib.Path:
    """Résout le dossier local `memoire/bases_raisonnement` sur C: (zéro référence D:\\)."""
    for cand in (
        _ORGANE2 / "memoire" / "bases_raisonnement",
        pathlib.Path(r"C:\Alix\alix-logomate\organe2_conceptuel_2d\memoire\bases_raisonnement"),
        pathlib.Path(r"C:\Alix\Alix_Souveraine\memoire\bases_raisonnement"),
    ):
        if cand.exists():
            return cand
    return _ORGANE2 / "memoire" / "bases_raisonnement"


# Petit lexique pivot FR -> EN pour que les questions en français bénéficient des 3,45M d'arêtes
_FR_TO_EN: Dict[str, List[str]] = {
    "eau": ["water"], "glace": ["ice"], "pluie": ["rain"], "neige": ["snow"],
    "feu": ["fire"], "chaleur": ["heat"], "froid": ["cold"], "gel": ["freezing"],
    "congelateur": ["freezer"], "solide": ["solid"], "liquide": ["liquid"], "gaz": ["gas"],
    "vapeur": ["steam", "vapor"], "soleil": ["sun"], "lumiere": ["light"], "terre": ["earth"],
    "gravite": ["gravity", "gravitation"], "secheresse": ["drought"], "famine": ["famine"],
    "plante": ["plant"], "arbre": ["tree"], "oxygene": ["oxygen"], "photosynthese": ["photosynthesis"],
    "electricite": ["electricity"], "courant": ["current", "electricity"], "batterie": ["battery"],
    "moteur": ["engine", "motor"], "voiture": ["car"], "pont": ["bridge"], "vibration": ["vibration"],
    "fatigue": ["fatigue", "tiredness"], "stress": ["stress"], "sommeil": ["sleep"],
    "maladie": ["disease", "illness"], "virus": ["virus"], "bacterie": ["bacteria"],
    "fievre": ["fever"], "infection": ["infection"], "vaccin": ["vaccine"],
    "inflation": ["inflation"], "prix": ["price"], "argent": ["money"], "chomage": ["unemployment"],
    "ordinateur": ["computer"], "reseau": ["network"], "erreur": ["error"], "bug": ["bug"],
    "chien": ["dog"], "chat": ["cat"], "oiseau": ["bird"], "poisson": ["fish"], "baleine": ["whale"],
    "mammifere": ["mammal"], "animal": ["animal"], "humain": ["human"], "cerveau": ["brain"],
    "refroidissement": ["cooling"], "chauffage": ["heating"], "evaporation": ["evaporation"],
    "condensation": ["condensation"], "nuage": ["cloud"], "orage": ["storm"], "vent": ["wind"],
    "erosion": ["erosion"], "inondation": ["flood"], "incendie": ["fire"], "fumee": ["smoke"],
    # Sciences, économie, informatique, politique & nature (liaisons bilingues 5M)
    "entropie": ["entropy"], "information": ["information"], "thermodynamique": ["thermodynamics"],
    "orbite": ["orbit", "orbital"], "planetaire": ["planetary", "planet"], "planete": ["planet"],
    "biais": ["bias"], "cognitif": ["cognitive"], "decision": ["decision"],
    "algorithme": ["algorithm"], "complexite": ["complexity"], "calcul": ["computation", "calculus"],
    "climat": ["climate"], "ocean": ["ocean", "oceans"], "mer": ["sea"], "atmosphere": ["atmosphere"],
    "adn": ["dna"], "arn": ["rna"], "gene": ["gene"], "genetique": ["genetics", "genetic"],
    "evolution": ["evolution", "evolutionary"], "mutation": ["mutation"], "cellule": ["cell"],
    "interet": ["interest"], "taux": ["rate"], "monnaie": ["currency", "money"], "banque": ["bank"],
    "economie": ["economy", "economics"], "marche": ["market"], "dette": ["debt"],
    "democratie": ["democracy", "democratic"], "pouvoir": ["power", "powers"], "pouvoirs": ["powers", "power"],
    "separation": ["separation"], "constitution": ["constitution"], "loi": ["law"], "justice": ["justice"],
    "biomimetisme": ["biomimicry", "biomimetics"], "aerodynamique": ["aerodynamics", "aerodynamic"],
    "energie": ["energy"], "force": ["force"], "masse": ["mass"], "vitesse": ["velocity", "speed"],
    "atome": ["atom"], "molecule": ["molecule"], "quantique": ["quantum"], "relativite": ["relativity"],
    "abeille": ["bee", "bees"], "pollinisation": ["pollination"], "agriculture": ["agriculture"],
    "volcan": ["volcano", "volcanic"], "avion": ["aircraft", "airplane"], "cendre": ["ash"],
    "solaire": ["solar"], "nucleaire": ["nuclear"], "carbone": ["carbon"], "ecologie": ["ecology"],
    "memoire": ["memory"], "apprentissage": ["learning"], "conscience": ["consciousness"],
    "langage": ["language"], "philosophie": ["philosophy"], "societe": ["society"],
    "cryptographie": ["cryptography"], "securite": ["security"], "logique": ["logic"],
}

_REL_CAUSAL_CN = frozenset({"Causes", "CausesDesire", "HasPrerequisite", "MotivatedByGoal", "HasSubevent", "UsedFor"})
_REL_TAXO_CN = frozenset({"IsA", "PartOf", "CapableOf", "HasProperty", "AtLocation", "HasA"})
_REL_NEG_CN = frozenset({"Antonym", "DistinctFrom", "NotCapableOf", "NotHasProperty", "NotDesires"})


def _norm_node(s: str) -> str:
    txt = norm_ascii(s or "").strip(" ?!.,;:\"'()[]{}")
    txt = re.sub(r"^(?:le|la|les|l'|un|une|des|du|de\s+la|de\s+l'|the|a|an)\s+", "", txt)
    return re.sub(r"\s+", " ", txt).strip()


class GrapheLiaisonLocal:
    """Interroge en < 2 ms les 32k faits causaux + 3,42M arêtes ConceptNet stockés localement sur C:."""

    def __init__(self, bases_dir: Optional[pathlib.Path] = None) -> None:
        self.bases_dir = bases_dir or _default_bases_dir()
        self._conn_causal: Optional[sqlite3.Connection] = None
        self._conn_cn: Optional[sqlite3.Connection] = None
        p_c = self.bases_dir / "alix_causal_backend_v10.db"
        p_cn = self.bases_dir / "cathedrale_conceptnet_mit.db"
        if p_c.exists():
            self._conn_causal = sqlite3.connect(f"file:{p_c}?mode=ro", uri=True, check_same_thread=False)
        if p_cn.exists():
            self._conn_cn = sqlite3.connect(f"file:{p_cn}?mode=ro", uri=True, check_same_thread=False)

    def close(self) -> None:
        for c in (self._conn_causal, self._conn_cn):
            if c is not None:
                try:
                    c.close()
                except Exception:
                    pass

    def actif(self) -> bool:
        return self._conn_causal is not None or self._conn_cn is not None

    def _candidats_noeuds(self, terme: str) -> List[str]:
        base = _norm_node(terme)
        if not base:
            return []
        cands = [base]
        if base in _FR_TO_EN:
            cands.extend(_FR_TO_EN[base])
        # Forme singulière simple
        if len(base) > 4 and base.endswith("s"):
            sing = base[:-1]
            cands.append(sing)
            if sing in _FR_TO_EN:
                cands.extend(_FR_TO_EN[sing])
        # Mots individuels si syntagme
        ws = base.split()
        if len(ws) >= 2:
            for w in ws:
                if len(w) >= 4:
                    cands.append(w)
                    if w in _FR_TO_EN:
                        cands.extend(_FR_TO_EN[w])
        return list(dict.fromkeys(cands))[:6]

    def voisins_sortants(self, noeud: str, limit: int = 24, causal_only: bool = False) -> List[Tuple[str, str, float, str]]:
        """Retourne `[(relation, cible, poids, explication)]` depuis Causal v10 + ConceptNet."""
        out: List[Tuple[str, str, float, str]] = []
        n = _norm_node(noeud)
        if not n:
            return out
        if self._conn_causal is not None:
            rows = self._conn_causal.execute(
                "SELECT relation, objet, poids, explication FROM faits WHERE sujet = ? AND negatif = 0 ORDER BY poids DESC LIMIT ?",
                (n, limit),
            ).fetchall()
            for rel, obj, w, exp in rows:
                if causal_only and rel.lower() not in ("cause", "entraine", "provoque", "augmente", "diminue", "implique", "necessite"):
                    continue
                out.append((str(rel), str(obj), float(w or 0.8), str(exp or "")))
        if self._conn_cn is not None and len(out) < limit:
            rem = limit - len(out)
            rows = self._conn_cn.execute(
                "SELECT rel, dst, weight FROM edges WHERE src = ? AND weight >= 1.5 ORDER BY weight DESC LIMIT ?",
                (n, rem * 2),
            ).fetchall()
            for rel, dst, w in rows:
                r = str(rel)
                if causal_only and r not in _REL_CAUSAL_CN:
                    continue
                if r in _REL_NEG_CN:
                    continue
                out.append((r, str(dst), float(w or 1.0), ""))
                if len(out) >= limit:
                    break
        return out

    def voisins_entrants(self, noeud: str, limit: int = 24, causal_only: bool = False) -> List[Tuple[str, str, float, str]]:
        """Retourne `[(relation, source, poids, explication)]` (mouvement ← Diagnostiquer)."""
        out: List[Tuple[str, str, float, str]] = []
        n = _norm_node(noeud)
        if not n:
            return out
        if self._conn_causal is not None:
            rows = self._conn_causal.execute(
                "SELECT relation, sujet, poids, explication FROM faits WHERE objet = ? AND negatif = 0 ORDER BY poids DESC LIMIT ?",
                (n, limit),
            ).fetchall()
            for rel, suj, w, exp in rows:
                if causal_only and rel.lower() not in ("cause", "entraine", "provoque", "augmente", "diminue", "implique", "necessite"):
                    continue
                out.append((str(rel), str(suj), float(w or 0.8), str(exp or "")))
        if self._conn_cn is not None and len(out) < limit:
            rem = limit - len(out)
            rows = self._conn_cn.execute(
                "SELECT rel, src, weight FROM edges WHERE dst = ? AND weight >= 1.5 ORDER BY weight DESC LIMIT ?",
                (n, rem * 2),
            ).fetchall()
            for rel, src, w in rows:
                r = str(rel)
                if causal_only and r not in _REL_CAUSAL_CN:
                    continue
                if r in _REL_NEG_CN:
                    continue
                out.append((r, str(src), float(w or 1.0), ""))
                if len(out) >= limit:
                    break
        return out

    def sont_opposes(self, a: str, b: str) -> bool:
        """Mouvement ⊥ : vérifie une arête Antonym/DistinctFrom directe dans ConceptNet 3,42M."""
        if self._conn_cn is None:
            return False
        ca = self._candidats_noeuds(a)
        cb = set(self._candidats_noeuds(b))
        for na in ca[:2]:
            rows = self._conn_cn.execute(
                "SELECT dst FROM edges WHERE src = ? AND rel IN ('Antonym', 'DistinctFrom') LIMIT 40",
                (na,),
            ).fetchall()
            if any(str(r[0]) in cb for r in rows):
                return True
        return False

    def trouver_pont(self, concept_a: str, concept_b: str, max_hops: int = 3) -> Optional[List[Tuple[str, str, str, str]]]:
        """Mouvement ↔ : trouve le plus court chemin orienté (<= 3 sauts) entre A et B sur les 3,45M d'arêtes !"""
        starts = self._candidats_noeuds(concept_a)
        goals = set(self._candidats_noeuds(concept_b))
        if not starts or not goals:
            return None

        # BFS borné à 3 sauts (très rapide grâce aux index idx_faits_sujet & idx_cn_src)
        q: collections.deque[Tuple[str, List[Tuple[str, str, str, str]]]] = collections.deque()
        visited: Set[str] = set()
        for st in starts:
            q.append((st, []))
            visited.add(st)

        expansions = 0
        while q and expansions < 140:
            cur, path = q.popleft()
            if len(path) >= max_hops:
                continue
            expansions += 1
            for rel, nxt, _w, exp in self.voisins_sortants(cur, limit=28):
                step = (cur, rel, nxt, exp)
                new_path = path + [step]
                if nxt in goals:
                    return new_path
                if nxt not in visited and len(new_path) < max_hops:
                    visited.add(nxt)
                    q.append((nxt, new_path))
        return None

    def score_liaison_qcm(self, q_toks: Sequence[str], choice_toks: Sequence[str]) -> float:
        """Calcule un score de liaison sémantique/causale directe (1 saut) entre Q et un choix C_i."""
        if not self.actif() or not q_toks or not choice_toks:
            return 0.0
        c_set = {t for t in choice_toks if len(t) >= 3}
        if not c_set:
            return 0.0
        score = 0.0
        for qt in list(dict.fromkeys(q_toks))[:6]:
            if len(qt) < 3:
                continue
            # 1 saut sortant dans Causal v10 (priorité forte) + ConceptNet
            if self._conn_causal is not None:
                for rel, obj, w, _ in self._conn_causal.execute(
                    "SELECT relation, objet, poids, explication FROM faits WHERE sujet = ? LIMIT 30", (qt,)
                ).fetchall():
                    obj_s = str(obj)
                    if obj_s in c_set or any(ct in obj_s.split() for ct in c_set):
                        score += 1.2 * float(w or 0.8)
            if self._conn_cn is not None:
                for rel, dst, w in self._conn_cn.execute(
                    "SELECT rel, dst, weight FROM edges WHERE src = ? LIMIT 45", (qt,)
                ).fetchall():
                    dst_s = str(dst)
                    if dst_s in c_set:
                        r = str(rel)
                        if r in _REL_NEG_CN:
                            score -= 0.75 * min(2.0, float(w or 1.0))
                        elif r in _REL_CAUSAL_CN:
                            score += 0.90 * min(2.0, float(w or 1.0))
                        elif r in _REL_TAXO_CN:
                            score += 0.55 * min(2.0, float(w or 1.0))
                        else:
                            score += 0.25 * min(2.0, float(w or 1.0))
        return score


def _extract_choice_index(raw_res: Any, n_choices: int) -> Optional[int]:
    """Normalise les formats de retour des 26 solveurs STEM (int, tuple(int, ...), dict)."""
    if raw_res is None:
        return None
    if isinstance(raw_res, bool):
        return None
    if isinstance(raw_res, int):
        return raw_res if 0 <= raw_res < n_choices else None
    if isinstance(raw_res, (tuple, list)) and raw_res:
        first = raw_res[0]
        if isinstance(first, int) and not isinstance(first, bool) and 0 <= first < n_choices:
            return first
    if isinstance(raw_res, dict):
        for k in ("pred", "idx", "index", "choice_idx", "answer_idx"):
            v = raw_res.get(k)
            if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < n_choices:
                return v
    return None


class PontRaisonnementAutonome:
    """Dispatcheur souverain 100 % sur C: mobilisant le bon registre selon l'énoncé (0 token)."""

    def __init__(self, bases_dir: Optional[pathlib.Path] = None, substrat_2d: Any = None) -> None:
        self.graphe = GrapheLiaisonLocal(bases_dir=bases_dir)
        self.sym = MoteurRaisonnementSymbolique0Token()
        self.ewld = None
        try:
            from .espace_travail_liaison import EspaceTravailLiaison
            self.ewld = EspaceTravailLiaison(self.graphe, substrat_2d=substrat_2d)
        except Exception:
            self.ewld = None
        self._solvers: Dict[str, List[Tuple[str, Callable[..., Any]]]] = collections.defaultdict(list)
        self._charger_solveurs_locaux()

    def close(self) -> None:
        if self.ewld is not None:
            self.ewld.close()
        self.graphe.close()

    def _register(self, domaine: str, mod_name: str, fn_name: str) -> None:
        try:
            mod = __import__(mod_name)
            fn = getattr(mod, fn_name, None)
            if callable(fn):
                self._solvers[domaine].append((f"{mod_name}.{fn_name}", fn))
        except Exception:
            pass

    def _charger_solveurs_locaux(self) -> None:
        # Logique formelle & prédicats
        self._register("logic", "alix_solveur_logique_formelle", "solve_formal_logic_qcm")
        # Mathématiques exactes (SymPy + théorie des nombres + géométrie + algèbre)
        self._register("math", "alix_solveur_maths_exact", "solve_math_qcm")
        self._register("math", "alix_solveur_maths_v4_ext", "solve_math_v4")
        self._register("math", "alix_solveur_maths_v5_ext", "solve_math_v5")
        # Physique exacte & qualitative
        self._register("physics", "alix_solveur_physique_exact", "solve_physics_qcm")
        self._register("physics", "alix_solveur_physique_v3_ext", "solve_physics_v3")
        self._register("physics", "alix_solveur_physique_v4_ext", "solve_physics_v4")
        # Chimie exacte & stœchiométrie
        self._register("chemistry", "alix_solveur_chimie_exact", "solve_chemistry_qcm")
        self._register("chemistry", "alix_solveur_chimie_v3_ext", "solve_chemistry_v3")
        # Biologie & génétique
        self._register("biology", "alix_solveur_bio_exact", "resoudre_bio_exact")
        self._register("biology", "alix_solveur_bio_v3_ext", "resoudre_bio_v3")
        self._register("biology", "alix_solveur_bio_v4_ext", "solve_bio_v4")
        # Informatique & CS
        self._register("cs", "alix_solveur_cs_exact", "resoudre_cs_exact")
        self._register("cs", "alix_solveur_cs_v3_ext", "solve_cs_v3")
        # Statistiques & probabilités
        self._register("stats", "alix_solveur_stats_exact", "resoudre_stats_exact")
        self._register("stats", "alix_solveur_stats_v3_ext", "resoudre_stats_v3")
        self._register("stats", "alix_solveur_stats_v4_ext", "solve_stats_v4")
        # Sciences élémentaires & domaines généraux
        self._register("science", "alix_solveur_science_elem_v3", "solve_science_elem_v3")
        self._register("general", "alix_solveur_v6_domaines", "solve_v6")
        self._register("general", "alix_solveur_v7_reste", "solve_v7")
        self._register("general", "alix_solveur_reste_v5", "solve_reste_v5")

    def stats(self) -> Dict[str, Any]:
        return {
            "autonome_C_sans_D": True,
            "graphe_liaison_actif": self.graphe.actif(),
            "bases_dir": str(self.graphe.bases_dir),
            "domaines_solveurs": {k: len(v) for k, v in self._solvers.items()},
            "total_solveurs_charges": sum(len(v) for v in self._solvers.values()),
        }

    def _detecter_domaines_enonce(self, question: str, choices: Sequence[str], subject_hint: str = "") -> List[str]:
        """Sélectionne dynamiquement les seuls registres pertinents selon l'énoncé (jamais tout en bloc !)."""
        sh = (subject_hint or "").lower()
        if "logic" in sh:
            return ["logic"]
        if "math" in sh:
            return ["math", "stats"]
        if "stat" in sh:
            return ["stats", "math"]
        if "phys" in sh:
            return ["physics", "math"]
        if "chem" in sh:
            return ["chemistry", "physics"]
        if "bio" in sh:
            return ["biology"]
        if "cs" in sh or "computer" in sh:
            return ["cs", "math"]
        if "arc" in sh:
            return ["science", "physics", "chemistry", "biology", "general"]
        if "socio" in sh or "philo" in sh:
            return ["general", "logic"]

        blob = f"{question} {' '.join(choices)}".lower()
        order: List[str] = []
        if re.search(r"(?:predicate\s+logic|tautolog|contradict|conclusion\s+of\s+the\s+following|[∃∀⊃↔≡∴⊢~¬])", blob):
            order.append("logic")
        if re.search(r"(?:solve|equation|derivative|integral|polygon|triangle|circle|prime|factor|matrix|polynomial|[\^=\\$]|f\(x\))", blob):
            order.append("math")
        if re.search(r"(?:probability|mean|median|variance|standard\s+deviation|p-value|confidence\s+interval|chi-square|binomial|normal\s+distribution|z-score|sample)", blob):
            order.append("stats")
        if re.search(r"(?:velocity|acceleration|force|newton|joule|watt|volt|ampere|ohm|circuit|momentum|kinetic|wavelength|frequency|gravity|friction|magnetic|lens|thermodynamic)", blob):
            order.append("physics")
        if re.search(r"(?:mole|molar|ph\b|acid|base|oxidation|reduction|electron|isotope|orbital|enthalpy|catalyst|titration|bond|h2o|co2|nacl|periodic\s+table)", blob):
            order.append("chemistry")
        if re.search(r"(?:cell|dna|rna|gene|protein|mitochondri|chloroplast|enzyme|mitosis|meiosis|allele|chromosome|photosynthesis|neuron|ecosystem|evolution|species)", blob):
            order.append("biology")
        if re.search(r"(?:algorithm|binary|big-o|o\(n|pointer|stack|queue|recursion|compiler|tcp|http|sql|hash\s+table|turing|boolean|hexadecimal|python|java|loop)", blob):
            order.append("cs")
        if not order:
            order = ["science", "general"]
        else:
            if "general" not in order:
                order.append("general")
        return order

    def resoudre_qcm_autonome(
        self,
        question: str,
        choices: Sequence[str],
        kind: str = "generic",
        subject_hint: str = "",
        raw_options: Optional[Sequence[str]] = None,
    ) -> Optional[Tuple[int, float, str]]:
        """Route dynamiquement vers le bon solveur local sur C:. Retourne `(idx, confiance, source)` ou `None`."""
        n_ch = len(choices)
        if n_ch < 2:
            return None
        chs_list = list(choices)

        # 1. Winogrande : monotonie comparative ISA V3
        if kind == "wino" and raw_options and len(raw_options) == 2:
            v = self.sym.resoudre_qcm(question, list(raw_options), kind="wino")
            if v is not None and v.indice_choix is not None:
                return v.indice_choix, v.confiance, f"AUTONOME/{v.domaine}"

        # 2. Mobiliser UNIQUEMENT les solveurs du registre pertinent de l'énoncé !
        domaines = self._detecter_domaines_enonce(question, chs_list, subject_hint=subject_hint)
        for dom in domaines:
            for tag, fn in self._solvers.get(dom, []):
                try:
                    raw = fn(question, chs_list)
                except Exception:
                    continue
                idx = _extract_choice_index(raw, n_ch)
                if idx is not None:
                    return idx, 0.94, f"SOLVEUR_C/{tag}"

        # 3. Filet de secours : notre solveur symbolique SymPy + Logique
        v_sym = self.sym.resoudre_qcm(question, chs_list, kind=kind)
        if v_sym is not None and v_sym.indice_choix is not None:
            return v_sym.indice_choix, v_sym.confiance, f"SYM_C/{v_sym.domaine}"

        return None

    def executer_demande_conversation(self, raw_q: str) -> Optional[Dict[str, Any]]:
        """Point d'entrée conversationnel dans Alix : 5 mouvements sur les 3,45M d'arêtes + calculs/logique (0 token, 100 % C:)."""
        q = (raw_q or "").strip()
        if not q:
            return None

        # 1. Calcul symbolique / logique formelle directe ("résous ...", "dérive ...", "factorise ...", "logique : ...")
        res_sym = self.sym.executer_demande_libre(q)
        if res_sym is not None:
            return res_sym

        # 1B. Espace de Travail de Liaison Dynamique (EWLD : diagnostic par élimination, simulation cascade, intervention, pont hybride)
        if self.ewld is not None:
            res_ewld = self.ewld.executer_demande(q)
            if res_ewld is not None:
                return res_ewld

        if not self.graphe.actif():
            return None

        ql = norm_ascii(q)

        # 2. Mouvement ↔ (RELIER A et B sur les 3,45M d'arêtes causales & ConceptNet !)
        m_rel = re.match(
            r"^(?:quel\s+est\s+le\s+lien\s+entre|relie|comment\s+sont\s+lies?|pont\s+entre|lien\s+entre)\s+"
            r"([^?]{2,45}?)\s+(?:et|avec|and)\s+([^?]{2,45})\??$",
            ql,
        )
        if m_rel:
            a, b = m_rel.group(1).strip(), m_rel.group(2).strip()
            path = self.graphe.trouver_pont(a, b, max_hops=3)
            if path:
                faits_p = [f"{s} --[{r}]--> {o}" for s, r, o, _ in path]
                blob_p = norm_ascii(" ".join(faits_p))
                toks_a = [t for t in re.findall(r"[a-z0-9]{4,}", norm_ascii(a).replace("-", " "))]
                toks_b = [t for t in re.findall(r"[a-z0-9]{4,}", norm_ascii(b).replace("-", " "))]
                ok_a = (not toks_a) or any(t in blob_p for t in toks_a)
                ok_b = (not toks_b) or any(t in blob_p for t in toks_b)
                # Un concept composé (thermo-économie) exige son token distinctif, pas seulement le préfixe
                if len(toks_a) >= 2:
                    ok_a = all(t in blob_p for t in toks_a) or any(len(t) >= 7 and t in blob_p for t in toks_a)
                if len(toks_b) >= 2:
                    ok_b = all(t in blob_p for t in toks_b) or any(len(t) >= 7 and t in blob_p for t in toks_b)
                if ok_a and ok_b:
                    return {
                        "mode": "CERVEAU_AUTONOME/PONT_MULTISAUT",
                        "statut_pipeline": "PROUVE",
                        "signe_logique": 1,
                        "synthese": rediger_pont_prose(a, b, path),
                        "faits": faits_p,
                    }

        # 3. Mouvement → (AVANCER / PRÉVOIR : "que cause X ?", "quels sont les effets de X ?")
        m_fwd = re.match(
            r"^(?:que\s+cause|qu'entraine|quels?\s+sont\s+les?\s+effets?\s+de|consequences?\s+de|si\s+il\s+y\s+a\s+(?:un|une|du|de\s+la)?)\s+([^?]{2,45})\??$",
            ql,
        )
        if m_fwd:
            cible = m_fwd.group(1).strip()
            cands = self.graphe._candidats_noeuds(cible)
            effets: List[Tuple[str, str, float, str]] = []
            for cd in cands:
                effets.extend(self.graphe.voisins_sortants(cd, limit=8, causal_only=True))
                if len(effets) >= 6:
                    break
            if effets:
                items_p = [(rel, obj, exp) for rel, obj, _w, exp in effets]
                return {
                    "mode": "CERVEAU_AUTONOME/PROJECTION_CAUSALE",
                    "statut_pipeline": "PROUVE",
                    "signe_logique": 1,
                    "synthese": rediger_causes_ou_effets_prose(cible, "forward", items_p),
                    "faits": [f"{cible} --[{rel}]--> {obj}" for rel, obj, _w, _e in effets[:5]],
                }

        # 4. Mouvement ← (RECULER / DIAGNOSTIQUER : "qu'est-ce qui cause X ?", "quelles sont les causes de X ?")
        m_bwd = re.match(
            r"^(?:qu'est-ce\s+qui\s+cause|quelles?\s+sont\s+les?\s+causes?\s+de|causes?\s+de|pourquoi\s+y\s+a-t-il\s+(?:un|une|du|de\s+la)?)\s+([^?]{2,45})\??$",
            ql,
        )
        if m_bwd:
            cible = m_bwd.group(1).strip()
            cands = self.graphe._candidats_noeuds(cible)
            causes: List[Tuple[str, str, float, str]] = []
            for cd in cands:
                causes.extend(self.graphe.voisins_entrants(cd, limit=8, causal_only=True))
                if len(causes) >= 6:
                    break
            if causes:
                items_p = [(rel, src, exp) for rel, src, _w, exp in causes]
                return {
                    "mode": "CERVEAU_AUTONOME/DIAGNOSTIC_CAUSAL",
                    "statut_pipeline": "PROUVE",
                    "signe_logique": 1,
                    "synthese": rediger_causes_ou_effets_prose(cible, "backward", items_p),
                    "faits": [f"{src} --[{rel}]--> {cible}" for rel, src, _w, _e in causes[:5]],
                }

        return None
