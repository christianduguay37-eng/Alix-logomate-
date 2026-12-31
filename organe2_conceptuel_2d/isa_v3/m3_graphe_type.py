#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Module 3 — Le Graphe Typé à 10 Types d'Arêtes (`OR` vs `SEUIL` + Bitmasks + Coréférence 3 Verrous).

10 types stricts d'arêtes inférentielles :
  EST_UN · PARTIE_DE · IMPLIQUE · INCOMPATIBLE · PREREQUIS ·
  CAUSE · ANTONYME · EQUIVALENT · EXCEPTION_DE · SOURCE_DE

Verrous intégrés :
  - Bitmask compact par arête : bits polarité / modalité / tier (`OR` = 1, `SEUIL` = 0).
  - Index inversé `(entite_canon, type_arete)` pour intersection en O(min(n, m)).
  - Couplage coréférence M2 <-> M3 sous 3 verrous stricts :
      1) Arêtes `OR` uniquement (jamais `SEUIL`),
      2) Plafond strict à 2 sauts max sur `EST_UN`,
      3) Liste noire de sommets génériques (`entité, objet, chose, concept, élément`) + récence.
"""

from __future__ import annotations

import collections
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii

TYPES_ARETES_10: Tuple[str, ...] = (
    "EST_UN",
    "PARTIE_DE",
    "IMPLIQUE",
    "INCOMPATIBLE",
    "PREREQUIS",
    "CAUSE",
    "ANTONYME",
    "EQUIVALENT",
    "EXCEPTION_DE",
    "SOURCE_DE",
)
_TYPES_SET: Set[str] = set(TYPES_ARETES_10)

# Alias naturels -> l'un des 10 types stricts (conserve le label lisible dans `detail`)
_TYPE_ALIASES: Dict[str, str] = {
    "SITUEE_A": "PARTIE_DE",
    "SITUE_A": "PARTIE_DE",
    "LOCATED_IN": "PARTIE_DE",
    "PRESENT_DANS": "PARTIE_DE",
    "CONDITION_DE": "PREREQUIS",
    "NECESSITE": "PREREQUIS",
    "REQUIRES": "PREREQUIS",
    "SYNONYME": "EQUIVALENT",
}

# Liste noire de sommets trop génériques pour la coréférence infidèle (Patch #3)
_GENERIC_COREF_BLACKLIST: Set[str] = {
    "entite", "objet", "chose", "concept", "element", "truc", "machin", "etre", "etre vivant",
    "systeme", "facteur", "aspect", "entity", "object", "thing", "item", "concept", "element",
}

# Encodage bitmask (polarité + modalité + tier)
BIT_TIER_OR = 1 << 0
BIT_POL_POS = 1 << 1
BIT_POL_NEG = 1 << 2
BIT_MOD_CERTAIN = 1 << 3


def pack_bitmask(tier: str = "OR", polarite: int = +1, modalite: str = "CERTAIN") -> int:
    m = 0
    if tier.upper() == "OR":
        m |= BIT_TIER_OR
    if polarite > 0:
        m |= BIT_POL_POS
    elif polarite < 0:
        m |= BIT_POL_NEG
    if modalite == "CERTAIN":
        m |= BIT_MOD_CERTAIN
    return m


def _canon(ent: str) -> str:
    s = norm_ascii(ent).strip()
    s = re.sub(r"^(?:l'|le\s+|la\s+|les\s+|un\s+|une\s+|des\s+|the\s+|a\s+|an\s+)", "", s)
    s = s.replace("_", " ").strip()
    return s


import re


@dataclass(frozen=True)
class AreteTypee:
    src: str
    type_arete: str             # dans TYPES_ARETES_10
    dst: str
    tier: str = "OR"            # OR | SEUIL
    bitmask: int = BIT_TIER_OR | BIT_POL_POS | BIT_MOD_CERTAIN
    source_orig: str = "SOCLE_OR"
    detail: str = ""

    @property
    def est_or(self) -> bool:
        return bool(self.bitmask & BIT_TIER_OR) and self.tier == "OR"


class GrapheTypeISA:
    """Module 3 : Graphe typé O(1) par clé inversée `(entite_canon, type_arete)` + socle OR FR/EN."""

    def __init__(self, charger_socle_or: bool = True) -> None:
        self._out: Dict[Tuple[str, str], List[AreteTypee]] = collections.defaultdict(list)
        self._in: Dict[Tuple[str, str], List[AreteTypee]] = collections.defaultdict(list)
        self._all_out: Dict[str, List[AreteTypee]] = collections.defaultdict(list)
        self._canon_label: Dict[str, str] = {}
        self._attributs: Dict[str, Dict[str, Tuple[object, str]]] = collections.defaultdict(dict)
        self._seen: Set[Tuple[str, str, str, str]] = set()
        # Partitions fermées disjointes OR (Tiroir 3) : membre_canon -> {nom_partition: classe_id}
        self._partitions_or: Dict[str, Dict[str, str]] = collections.defaultdict(dict)
        if charger_socle_or:
            self._charger_socle_semantique_or()
            self._charger_partitions_incompatibles_or()

    def ajouter_partition_disjointe(self, nom_partition: str, classes: Dict[str, Tuple[str, ...]]) -> None:
        """Enregistre une partition fermée OR : deux membres de classes distinctes sont INCOMPATIBLE (OR)."""
        for cls_id, aliases in classes.items():
            anchor = _canon(aliases[0])
            for al in aliases:
                ka = _canon(al)
                if not ka:
                    continue
                self._partitions_or[ka][nom_partition] = cls_id
                self._canon_label.setdefault(ka, al)
                if ka != anchor:
                    self.ajouter_arete(anchor, "EQUIVALENT", ka, tier="OR")

    def ont_lien_partie_de(self, a: str, b: str, or_uniquement: bool = True) -> bool:
        """Vérifie en <= 3 sauts si A PARTIE_DE B ou B PARTIE_DE A (évite les faux conflits géographiques)."""
        ka, kb = _canon(a), _canon(b)
        if ka == kb:
            return True
        for start, target in ((ka, kb), (kb, ka)):
            frontier = [start]
            visited = {start}
            for _ in range(3):
                nxt = []
                for cur in frontier:
                    for e in self.voisins(cur, "PARTIE_DE", or_uniquement=or_uniquement):
                        if e.dst == target:
                            return True
                        if e.dst not in visited:
                            visited.add(e.dst)
                            nxt.append(e.dst)
                frontier = nxt
                if not frontier:
                    break
        return False

    def sont_incompatibles_or(self, a: str, b: str) -> Optional[str]:
        """Retourne le nom de la partition OR (ou 'INCOMPATIBLE_OR') si A != B sont mutuellement exclusifs."""
        ka, kb = _canon(a), _canon(b)
        if not ka or not kb or ka == kb:
            return None
        if self.sont_equivalents(ka, kb, or_uniquement=True) or self.ont_lien_partie_de(ka, kb, or_uniquement=True):
            return None
        # 1. Arête INCOMPATIBLE(OR) explicite
        for e in self.voisins(ka, "INCOMPATIBLE", or_uniquement=True):
            if e.dst == kb:
                return "INCOMPATIBLE_DIRECT_OR"
        # 2. Partitions disjointes fermées OR (O(1))
        pa = self._partitions_or.get(ka)
        pb = self._partitions_or.get(kb)
        if pa and pb:
            for part_name in (pa.keys() & pb.keys()):
                if pa[part_name] != pb[part_name]:
                    return f"PARTITION_{part_name}"
        return None

    def ajouter_arete(
        self,
        src: str,
        type_arete: str,
        dst: str,
        tier: str = "OR",
        polarite: int = +1,
        modalite: str = "CERTAIN",
        source_orig: str = "SOCLE_OR",
        detail: str = "",
        symetrique: Optional[bool] = None,
    ) -> AreteTypee:
        raw_t = type_arete.upper().strip()
        t_canon = _TYPE_ALIASES.get(raw_t, raw_t)
        if t_canon not in _TYPES_SET:
            raise ValueError(f"Type d'arête hors ISA-10 : {type_arete}")
        tier_u = "OR" if tier.upper() == "OR" else "SEUIL"
        ks, kd = _canon(src), _canon(dst)
        self._canon_label.setdefault(ks, src.strip())
        self._canon_label.setdefault(kd, dst.strip())

        bm = pack_bitmask(tier_u, polarite, modalite)
        det = detail or (raw_t if raw_t != t_canon else "")
        edge = AreteTypee(src=ks, type_arete=t_canon, dst=kd, tier=tier_u, bitmask=bm, source_orig=source_orig, detail=det)

        key = (ks, t_canon, kd, tier_u)
        if key not in self._seen:
            self._seen.add(key)
            self._out[(ks, t_canon)].append(edge)
            self._in[(kd, t_canon)].append(edge)
            self._all_out[ks].append(edge)

        # Symétrie automatique pour EQUIVALENT, ANTONYME et INCOMPATIBLE
        is_sym = symetrique if symetrique is not None else (t_canon in ("EQUIVALENT", "ANTONYME", "INCOMPATIBLE"))
        if is_sym and ks != kd:
            rev_key = (kd, t_canon, ks, tier_u)
            if rev_key not in self._seen:
                self._seen.add(rev_key)
                rev_e = AreteTypee(src=kd, type_arete=t_canon, dst=ks, tier=tier_u, bitmask=bm, source_orig=source_orig, detail=det)
                self._out[(kd, t_canon)].append(rev_e)
                self._in[(ks, t_canon)].append(rev_e)
                self._all_out[kd].append(rev_e)
        return edge

    def definir_attribut(self, entite: str, attribut: str, valeur: object, tier: str = "OR") -> None:
        self._attributs[_canon(entite)][_canon(attribut)] = (valeur, "OR" if tier.upper() == "OR" else "SEUIL")

    def lire_attribut(self, entite: str, attribut: str) -> Optional[Tuple[object, str]]:
        return self._attributs.get(_canon(entite), {}).get(_canon(attribut))

    def label(self, ent_canon: str) -> str:
        return self._canon_label.get(ent_canon, ent_canon)

    def voisins(self, entite: str, type_arete: str, or_uniquement: bool = False) -> List[AreteTypee]:
        t_canon = _TYPE_ALIASES.get(type_arete.upper(), type_arete.upper())
        edges = self._out.get((_canon(entite), t_canon), [])
        return [e for e in edges if e.est_or] if or_uniquement else list(edges)

    def entrants(self, entite: str, type_arete: str, or_uniquement: bool = False) -> List[AreteTypee]:
        t_canon = _TYPE_ALIASES.get(type_arete.upper(), type_arete.upper())
        edges = self._in.get((_canon(entite), t_canon), [])
        return [e for e in edges if e.est_or] if or_uniquement else list(edges)

    def sont_equivalents(self, a: str, b: str, or_uniquement: bool = True) -> bool:
        ka, kb = _canon(a), _canon(b)
        if ka == kb:
            return True
        for e in self.voisins(ka, "EQUIVALENT", or_uniquement=or_uniquement):
            if e.dst == kb:
                return True
        return False

    def sont_antonymes(self, a: str, b: str, or_uniquement: bool = True) -> bool:
        ka, kb = _canon(a), _canon(b)
        # Expansion 1 saut via EQUIVALENT(OR) puis test ANTONYME(OR)
        eq_a = {ka} | {e.dst for e in self.voisins(ka, "EQUIVALENT", or_uniquement=or_uniquement)}
        eq_b = {kb} | {e.dst for e in self.voisins(kb, "EQUIVALENT", or_uniquement=or_uniquement)}
        for x in eq_a:
            for e in self.voisins(x, "ANTONYME", or_uniquement=or_uniquement):
                if e.dst in eq_b:
                    return True
        return False

    def classe_equivalence(self, terme: str, or_uniquement: bool = True) -> Set[str]:
        k = _canon(terme)
        out = {k}
        for e in self.voisins(k, "EQUIVALENT", or_uniquement=or_uniquement):
            out.add(e.dst)
        return out

    # ------------------------------------------------------------------
    # COUPLAGE CORÉFÉRENCE M2 <-> M3 SOUS 3 VERROUS STRICTS (PATCH #3)
    # ------------------------------------------------------------------

    def resoudre_coreference_infidele(
        self,
        antecedents_recents: List[str],
        reprise_nominale: str,
        max_hops_est_un: int = 2,
    ) -> Optional[Tuple[str, List[str]]]:
        """Résout une anaphore infidèle ('Le chien... L'animal', 'La loi... Ce texte') sous 3 verrous :
          1) Arêtes OR uniquement (jamais SEUIL),
          2) Plafond strict à 2 sauts max sur EST_UN,
          3) Liste noire de sommets génériques + priorité à l'antécédent le plus récent.
        """
        cible = _canon(reprise_nominale)
        if not cible or cible in _GENERIC_COREF_BLACKLIST:
            return None

        # Parcourir les antécédents du plus récent au plus ancien
        for ant in reversed(antecedents_recents):
            ka = _canon(ant)
            if not ka or ka in _GENERIC_COREF_BLACKLIST:
                continue
            if ka == cible:
                return ant, [f"{ant} == {reprise_nominale}"]
            # 1 saut EQUIVALENT(OR)
            for e in self.voisins(ka, "EQUIVALENT", or_uniquement=True):
                if e.dst == cible:
                    return ant, [f"{ant} --[EQUIVALENT(OR)]--> {reprise_nominale}"]
            # BFS borné strictement à max_hops_est_un <= 2 sur EST_UN(OR) uniquement
            frontier: List[Tuple[str, List[str]]] = [(ka, [ant])]
            visited = {ka}
            for _hop in range(min(2, max_hops_est_un)):
                nxt: List[Tuple[str, List[str]]] = []
                for cur, path in frontier:
                    for e in self.voisins(cur, "EST_UN", or_uniquement=True):
                        if e.dst in _GENERIC_COREF_BLACKLIST or e.dst in visited:
                            continue
                        new_path = path + [f"--[EST_UN(OR)]--> {self.label(e.dst)}"]
                        if e.dst == cible:
                            return ant, new_path
                        visited.add(e.dst)
                        nxt.append((e.dst, new_path))
                frontier = nxt
                if not frontier:
                    break
        return None

    # ------------------------------------------------------------------
    # SOCLE SÉMANTIQUE CURATÉ `OR` (FR + EN)
    # ------------------------------------------------------------------

    def _charger_socle_semantique_or(self) -> None:
        # 1. Équivalences canoniques cross-lingues FR/EN (OR)
        equiv_groups = [
            ("interdire", "proscrire", "proscrit", "interdit", "illegal", "prohibited", "forbidden", "banned", "outlawed"),
            ("permettre", "autoriser", "permis", "autorise", "legal", "legalement", "allowed", "permitted", "legally"),
            ("utiliser", "usage", "employer", "faire voler", "voler", "use", "fly"),
            ("augmenter", "bondir", "grimper", "hausser", "croitre", "increase", "rise", "grow"),
            ("diminuer", "reduire", "baisser", "chuter", "decrease", "reduce", "drop", "fall"),
            ("empecher", "bloquer", "interdire", "prevent", "block", "stop"),
            ("causer", "provoquer", "entrainer", "declencher", "cause", "trigger", "lead"),
            ("gratuit", "sans frais", "free", "no cost"),
            ("payant", "couteux", "cher", "paid", "expensive"),
            ("ouvert", "open", "opened"),
            ("ferme", "clos", "verrouille", "closed", "locked"),
            ("vrai", "exact", "confirme", "true", "correct"),
            ("faux", "errone", "incorrect", "false"),
            ("mort", "decede", "dead", "killed"),
        ]
        for grp in equiv_groups:
            anchor = grp[0]
            for term in grp[1:]:
                self.ajouter_arete(anchor, "EQUIVALENT", term, tier="OR")
            # Relier aussi les paires directes clés entre elles (1 saut garanti)
            for i in range(len(grp)):
                for j in range(i + 1, len(grp)):
                    self.ajouter_arete(grp[i], "EQUIVALENT", grp[j], tier="OR")

        # 2. Antonymes stricts (OR)
        for a, b in (
            ("interdire", "permettre"),
            ("proscrit", "permis"),
            ("illegal", "legal"),
            ("banned", "allowed"),
            ("prohibited", "permitted"),
            ("augmenter", "diminuer"),
            ("increase", "decrease"),
            ("ouvert", "ferme"),
            ("open", "closed"),
            ("gratuit", "payant"),
            ("free", "paid"),
            ("vrai", "faux"),
            ("true", "false"),
            ("possible", "impossible"),
            ("obligatoire", "facultatif"),
            ("aucun effet", "reduit"),
            ("no effect", "reduces"),
            ("avant", "apres"),
            ("before", "after"),
        ):
            self.ajouter_arete(a, "ANTONYME", b, tier="OR")

        # 3. Implications sémantiques directes (OR)
        for a, b in (
            ("assassiner", "mort"),
            ("tuer", "mort"),
            ("kill", "dead"),
            ("murder", "dead"),
            ("proscrit", "illegal"),
            ("interdit", "illegal"),
            ("banned", "illegal"),
            ("exonere", "dispense"),
        ):
            self.ajouter_arete(a, "IMPLIQUE", b, tier="OR")

        # 4. Taxonomie EST_UN (OR) pour coréférence infidèle & héritage
        for child, parent in (
            ("chien", "mammifere"),
            ("mammifere", "animal"),
            ("chat", "mammifere"),
            ("souris", "animal"),
            ("loi", "texte"),
            ("reglement", "texte"),
            ("contrat", "document"),
            ("rapport", "document"),
            ("drone", "appareil"),
            ("serveur", "machine"),
            ("animal", "etre vivant"),   # volontairement au-dessus pour tester la liste noire / plafond 2 sauts !
            ("etre vivant", "entite"),
        ):
            self.ajouter_arete(child, "EST_UN", parent, tier="OR")

        # 5. Géographie PARTIE_DE (OR)
        for sub, sup in (
            ("rimouski", "quebec"),
            ("montreal", "quebec"),
            ("quebec", "canada"),
            ("ontario", "canada"),
            ("paris", "france"),
            ("england", "united kingdom"),
            ("scotland", "united kingdom"),
            ("wales", "united kingdom"),
            ("northern ireland", "united kingdom"),
            ("london", "united kingdom"),
            ("new york", "united states"),
            ("california", "united states"),
            ("texas", "united states"),
            ("florida", "united states"),
            ("alaska", "united states"),
            ("hawaii", "united states"),
            ("washington", "united states"),
            ("toronto", "canada"),
            ("tokyo", "japan"),
            ("berlin", "germany"),
            ("rome", "italy"),
            ("madrid", "spain"),
            ("beijing", "china"),
            ("moscow", "russia"),
            ("sydney", "australia"),
            ("united states", "north america"),
            ("canada", "north america"),
            ("mexico", "north america"),
            ("france", "europe"),
            ("germany", "europe"),
            ("italy", "europe"),
            ("spain", "europe"),
            ("united kingdom", "europe"),
            ("china", "asia"),
            ("japan", "asia"),
            ("india", "asia"),
            ("brazil", "south america"),
            ("argentina", "south america"),
            ("egypt", "africa"),
            ("nigeria", "africa"),
            ("south africa", "africa"),
            ("australia", "oceania"),
            ("new zealand", "oceania"),
        ):
            self.ajouter_arete(sub, "PARTIE_DE", sup, tier="OR")

    def _charger_partitions_incompatibles_or(self) -> None:
        """Tiroir 3 : 4 familles de partitions fermées disjointes OR (A != B => INCOMPATIBLE)."""
        # 1A. Pays souverains disjoints (FR/EN unifiés par classe)
        pays = {
            "US": ("united states", "usa", "etats-unis", "america"),
            "CA": ("canada",),
            "MX": ("mexico", "mexique"),
            "UK": ("united kingdom", "britain", "royaume-uni"),
            "FR": ("france",),
            "DE": ("germany", "allemagne"),
            "IT": ("italy", "italie"),
            "ES": ("spain", "espagne"),
            "PT": ("portugal",),
            "NL": ("netherlands", "holland", "pays-bas"),
            "BE": ("belgium", "belgique"),
            "CH": ("switzerland", "suisse"),
            "AT": ("austria", "autriche"),
            "SE": ("sweden", "suede"),
            "NO": ("norway", "norvege"),
            "DK": ("denmark", "danemark"),
            "FI": ("finland", "finlande"),
            "IE": ("ireland", "irlande"),
            "PL": ("poland", "pologne"),
            "GR": ("greece", "grece"),
            "RU": ("russia", "russie"),
            "UA": ("ukraine",),
            "TR": ("turkey", "turquie"),
            "CN": ("china", "chine"),
            "JP": ("japan", "japon"),
            "KR": ("south korea", "coree du sud"),
            "KP": ("north korea", "coree du nord"),
            "IN": ("india", "inde"),
            "PK": ("pakistan",),
            "VN": ("vietnam",),
            "TH": ("thailand", "thailande"),
            "ID": ("indonesia", "indonesie"),
            "PH": ("philippines",),
            "AU": ("australia", "australie"),
            "NZ": ("new zealand", "nouvelle-zelande"),
            "BR": ("brazil", "bresil"),
            "AR": ("argentina", "argentine"),
            "CL": ("chile", "chili"),
            "CO": ("colombia", "colombie"),
            "PE": ("peru", "perou"),
            "CU": ("cuba",),
            "EG": ("egypt", "egypte"),
            "ZA": ("south africa", "afrique du sud"),
            "NG": ("nigeria",),
            "KE": ("kenya",),
            "IL": ("israel",),
            "IR": ("iran",),
            "SA": ("saudi arabia", "arabie saoudite"),
            "IS": ("iceland", "islande"),
        }
        self.ajouter_partition_disjointe("PAYS", pays)

        # 1B. États US disjoints (tous PARTIE_DE united states)
        us_states = [
            "alabama", "alaska", "arizona", "arkansas", "california", "colorado", "connecticut",
            "delaware", "florida", "georgia", "hawaii", "idaho", "illinois", "indiana", "iowa",
            "kansas", "kentucky", "louisiana", "maine", "maryland", "massachusetts", "michigan",
            "minnesota", "mississippi", "missouri", "montana", "nebraska", "nevada", "new hampshire",
            "new jersey", "new mexico", "new york", "north carolina", "north dakota", "ohio",
            "oklahoma", "oregon", "pennsylvania", "rhode island", "south carolina", "south dakota",
            "tennessee", "texas", "utah", "vermont", "virginia", "washington", "west virginia",
            "wisconsin", "wyoming",
        ]
        self.ajouter_partition_disjointe("ETATS_US", {s.upper(): (s,) for s in us_states})
        for st in us_states:
            self.ajouter_arete(st, "PARTIE_DE", "united states", tier="OR")

        # 1C. Continents disjoints
        self.ajouter_partition_disjointe("CONTINENTS", {
            "AF": ("africa", "afrique"),
            "AN": ("antarctica", "antarctique"),
            "AS": ("asia", "asie"),
            "EU": ("europe",),
            "NA": ("north america", "amerique du nord"),
            "SA": ("south america", "amerique du sud"),
            "OC": ("oceania", "oceanie"),
        })

        # 2. Statuts ontologiques / réalité
        self.ajouter_partition_disjointe("ONTOLOGIE_STATUT", {
            "IRREEL_ANNULE": (
                "fictional", "mythical", "myth", "hoax", "legend", "rumored", "planned",
                "unreleased", "cancelled", "canceled", "scrapped", "imaginary", "fake",
                "fictif", "fictive", "mythique", "canular", "annule", "annulee",
            ),
            "REEL_PUBLIE": (
                "real", "true", "historical", "built", "released", "actually happened",
                "factual", "authentic", "nonfiction", "reel", "reelle", "historique", "publie",
            ),
        })

        # 3. Statuts juridiques & modaux (3 partitions propres)
        self.ajouter_partition_disjointe("LEGALITE", {
            "LEGAL": ("legal", "allowed", "permitted", "lawful", "authorized", "permis", "autorise"),
            "ILLEGAL": ("illegal", "banned", "prohibited", "outlawed", "unlawful", "forbidden", "proscribed", "interdit", "proscrit"),
        })
        self.ajouter_partition_disjointe("OBLIGATION", {
            "OBLIGATOIRE": ("mandatory", "required", "compulsory", "obligatory", "obligatoire"),
            "FACULTATIF": ("optional", "voluntary", "exempt", "discretionary", "elective", "facultatif", "optionnel"),
        })
        self.ajouter_partition_disjointe("JURIDICTION", {
            "FEDERAL": ("federal", "federale"),
            "LOCAL_ETAT": ("state-only", "local-only", "municipal", "provincial"),
        })

        # 4. Taxonomie biologique & relations média
        self.ajouter_partition_disjointe("TAXONOMIE_BIO", {
            "MAMMAL": ("mammal", "mammals", "mammifere", "mammiferes"),
            "BIRD": ("bird", "birds", "oiseau", "oiseaux"),
            "REPTILE": ("reptile", "reptiles"),
            "AMPHIBIAN": ("amphibian", "amphibians", "amphibien"),
            "FISH": ("fish", "fishes", "poisson", "poissons"),
            "INSECT": ("insect", "insects", "insecte", "insectes"),
            "ARACHNID": ("arachnid", "spider", "spiders", "araignee"),
            "PLANT": ("plant", "plants", "plante", "plantes"),
            "FUNGUS": ("fungus", "fungi", "mushroom", "champignon"),
        })
        self.ajouter_partition_disjointe("MEDIA_RELATION", {
            "SEQUEL": ("sequel", "suite"),
            "PREQUEL": ("prequel", "prequelle"),
            "SPINOFF": ("spin-off", "spinoff"),
            "REMAKE": ("remake",),
            "REBOOT": ("reboot",),
        })

    def stats(self) -> Dict[str, int]:
        n_or = sum(1 for edges in self._out.values() for e in edges if e.est_or)
        n_seuil = sum(1 for edges in self._out.values() for e in edges if not e.est_or)
        return {"aretes_or": n_or, "aretes_seuil": n_seuil, "entites": len(self._canon_label)}
