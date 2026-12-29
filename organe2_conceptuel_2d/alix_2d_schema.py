"""Schéma canonique du Langage Conceptuel 2D d'Alix (`ALIX-2D` v1.0).

Module souverain, indépendant de tout modèle de langue :
  - 6 Échelles (Zoom écosystémique) : PHYSIQUE | MATERIEL | CODE | ALIX | HUMAIN | MACRO
  - 6 Contextes                     : COMPARAISON | DIAGNOSTIC | EXPLICATION | DECISION | IDENTITE | EPHEMERE
  - 2 Régimes de stockage           : DURABLE (gravé .mmap) | EPHEMERE (jamais gravé .mmap)
  - 5 Relations Horizontales        : OPPOSE | CAUSE | RESOUT | IMPLIQUE | ANALOGIE
  - 1 Axe Négatif (Règle du Feu)    : BRULE (M- : fausses pistes, pièges et croyances réfutées)
  - 1 Axe Vertical CDDI             : Dimensions · Déterminants · Indicateurs
  - Fidélité bidirectionnelle       : to_alix_2d_text() <-> parse_alix_2d_text() (D o C = id)
"""

from __future__ import annotations

import dataclasses
import hashlib
import re
import time
import unicodedata
from typing import Literal

ECHELLES = ("PHYSIQUE", "MATERIEL", "CODE", "ALIX", "HUMAIN", "MACRO")
CONTEXTES = ("COMPARAISON", "DIAGNOSTIC", "EXPLICATION", "DECISION", "IDENTITE", "EPHEMERE")
STOCKAGES = ("DURABLE", "EPHEMERE")
RELATIONS_HORIZONTALES = ("OPPOSE", "CAUSE", "RESOUT", "IMPLIQUE", "ANALOGIE")
VERDICTS = ("PROUVE", "REFUTE", "OUVERT")

EchelleType = Literal["PHYSIQUE", "MATERIEL", "CODE", "ALIX", "HUMAIN", "MACRO"]
ContexteType = Literal["COMPARAISON", "DIAGNOSTIC", "EXPLICATION", "DECISION", "IDENTITE", "EPHEMERE"]
StockageType = Literal["DURABLE", "EPHEMERE"]
RelationType = Literal["OPPOSE", "CAUSE", "RESOUT", "IMPLIQUE", "ANALOGIE"]
VerdictType = Literal["PROUVE", "REFUTE", "OUVERT"]


def norm_ascii(txt: str) -> str:
    """Normalisation robuste aux accents, majuscules et ponctuation (tolérante au québécois tapé vite)."""
    s = unicodedata.normalize("NFD", (txt or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9#./_'-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def make_fiche_id(echelle: str, concept: str) -> str:
    """Identifiant stable et déterministe pour un couple (Échelle, Concept)."""
    slug = re.sub(r"[^a-z0-9]+", "_", norm_ascii(concept)).strip("_")[:28] or "concept"
    h = hashlib.blake2b(f"{echelle}|{norm_ascii(concept)}".encode("utf-8"), digest_size=4).hexdigest()
    return f"{echelle[:3]}_{slug}_{h}"


@dataclasses.dataclass
class LienHorizontal:
    """Arête orientée transversale sur l'axe Horizontal (↔) entre concepts à niveau comparable."""
    relation: str          # OPPOSE | CAUSE | RESOUT | IMPLIQUE | ANALOGIE
    cible: str             # Concept ou effet cible (ex. "SSD", "KeyError", "dict.get()")
    detail: str = ""       # Explication brève du lien
    source_clause: str = ""  # Sujet explicite si différent du concept principal

    def to_text(self, default_src: str = "") -> str:
        src = (self.source_clause or default_src).strip()
        rel = self.relation.strip().upper()
        cib = self.cible.strip()
        det = self.detail.strip()
        head = f"{src} {rel} {cib}".strip() if src else f"{rel} {cib}".strip()
        return f"{head} -> {det}" if det else head


@dataclasses.dataclass
class AxeVerticalCDDI:
    """Décomposition verticale Concept ↕ Dimensions ↕ Déterminants ↕ Indicateurs."""
    dimensions: list[str] = dataclasses.field(default_factory=list)
    determinants: list[str] = dataclasses.field(default_factory=list)
    indicateurs: list[str] = dataclasses.field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.dimensions or self.determinants or self.indicateurs)

    def to_text(self) -> str:
        parts = []
        if self.dimensions:
            parts.append("dimensions=" + ", ".join(self.dimensions))
        if self.determinants:
            parts.append("déterminants=" + ", ".join(self.determinants))
        if self.indicateurs:
            parts.append("indicateurs=" + ", ".join(self.indicateurs))
        return " ; ".join(parts)

    def all_text(self) -> str:
        return " ".join(self.dimensions + self.determinants + self.indicateurs)


@dataclasses.dataclass
class FicheConcept2D:
    """Unité atomique de compréhension vivante gravée dans le `.mmap` d'Alix."""
    echelle: str
    contexte: str
    stockage: str
    concept: str
    champ_lexical: list[str] = dataclasses.field(default_factory=list)
    vertical: AxeVerticalCDDI = dataclasses.field(default_factory=AxeVerticalCDDI)
    horizontal: list[LienHorizontal] = dataclasses.field(default_factory=list)
    brules: list[str] = dataclasses.field(default_factory=list)
    provenance: str = "INCONNUE"           # SOCLE_ALIX | CHERCHE_WEB | CHRISTIAN_DIRECT | FICHIER_LOCAL
    validations_reelles: int = 0           # Verrou Anti-Goodhart : durcit la protection x4 quand >= 3
    created_at: float = dataclasses.field(default_factory=time.time)
    updated_at: float = dataclasses.field(default_factory=time.time)
    fiche_id: str = ""

    def __post_init__(self) -> None:
        self.echelle = self.echelle.strip().upper()
        self.contexte = self.contexte.strip().upper()
        self.stockage = self.stockage.strip().upper()
        self.concept = self.concept.strip()
        if self.contexte == "EPHEMERE":
            self.stockage = "EPHEMERE"
        # Dédoublonner le champ lexical en préservant l'ordre et en incluant le nom du concept
        seen: set[str] = set()
        clean_cl: list[str] = []
        for term in [self.concept] + list(self.champ_lexical):
            t = term.strip()
            tn = norm_ascii(t)
            if t and tn and tn not in seen:
                seen.add(tn)
                clean_cl.append(t)
        self.champ_lexical = clean_cl
        if not self.fiche_id and self.concept:
            self.fiche_id = make_fiche_id(self.echelle, self.concept)

    def validate(self) -> tuple[bool, list[str]]:
        """Vérifie la validité structurelle stricte d'une fiche avant toute gravure dans `.mmap`."""
        errs: list[str] = []
        if self.echelle not in ECHELLES:
            errs.append(f"ECHELLE invalide ({self.echelle!r})")
        if self.contexte not in CONTEXTES:
            errs.append(f"CONTEXTE invalide ({self.contexte!r})")
        if self.stockage not in STOCKAGES:
            errs.append(f"STOCKAGE invalide ({self.stockage!r})")
        if len(self.concept) < 2:
            errs.append("CONCEPT vide ou trop court")
        if self.vertical.is_empty():
            errs.append("VERTICAL vide (aucune dimension/déterminant/indicateur)")
        if not self.horizontal:
            errs.append("HORIZONTAL vide (aucun lien transversal)")
        for lh in self.horizontal:
            if lh.relation.upper() not in RELATIONS_HORIZONTALES:
                errs.append(f"Relation horizontale invalide ({lh.relation!r})")
            if not lh.cible.strip():
                errs.append("Lien horizontal sans cible")
        return (len(errs) == 0), errs

    def to_alix_2d_text(self, verdict: str | None = None) -> str:
        """Sérialisation compacte et lisible à l'œil nu (prête pour Christian et pour RWKV-7 2.9B)."""
        hdr = f"ECHELLE: {self.echelle} | CONTEXTE: {self.contexte} | STOCKAGE: {self.stockage}"
        if verdict:
            hdr += f" | VERDICT: {verdict}"
        cl_str = ", ".join(self.champ_lexical)
        lines = [
            hdr,
            f"CONCEPT: {self.concept} {{{cl_str}}}",
            f"VERTICAL: {self.vertical.to_text()}",
            "HORIZONTAL: " + " ; ".join(lh.to_text(self.concept) for lh in self.horizontal),
        ]
        if self.brules:
            lines.append("BRULE: " + " ; ".join(self.brules))
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {
            "fiche_id": self.fiche_id,
            "echelle": self.echelle,
            "contexte": self.contexte,
            "stockage": self.stockage,
            "concept": self.concept,
            "champ_lexical": list(self.champ_lexical),
            "vertical": dataclasses.asdict(self.vertical),
            "horizontal": [dataclasses.asdict(h) for h in self.horizontal],
            "brules": list(self.brules),
            "provenance": self.provenance,
            "validations_reelles": self.validations_reelles,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "FicheConcept2D":
        v = d.get("vertical") or {}
        hs = [LienHorizontal(**h) for h in (d.get("horizontal") or [])]
        return cls(
            fiche_id=d.get("fiche_id", ""),
            echelle=d["echelle"],
            contexte=d["contexte"],
            stockage=d["stockage"],
            concept=d["concept"],
            champ_lexical=list(d.get("champ_lexical") or []),
            vertical=AxeVerticalCDDI(
                dimensions=list(v.get("dimensions") or []),
                determinants=list(v.get("determinants") or []),
                indicateurs=list(v.get("indicateurs") or []),
            ),
            horizontal=hs,
            brules=list(d.get("brules") or []),
            provenance=d.get("provenance", "INCONNUE"),
            validations_reelles=int(d.get("validations_reelles", 0)),
            created_at=float(d.get("created_at", time.time())),
            updated_at=float(d.get("updated_at", time.time())),
        )


def _split_csv_clean(txt: str) -> list[str]:
    return [x.strip() for x in txt.split(",") if x.strip()]


def _parse_vertical_line(body: str) -> AxeVerticalCDDI:
    """Parse une ligne VERTICAL structurée (`dimensions=... ; déterminants=... ; indicateurs=...`) ou libre."""
    dims, dets, inds = [], [], []
    chunks = [c.strip() for c in body.split(";") if c.strip()]
    pat = re.compile(r"^(dimensions?|d[eé]terminants?|causes?|indicateurs?|signes?)\s*[:=]\s*(.+)$", re.IGNORECASE)
    for ch in chunks:
        m = pat.match(ch)
        if m:
            lbl = norm_ascii(m.group(1))
            val = m.group(2).strip()
            if lbl.startswith("dimension"):
                dims.extend(_split_csv_clean(val))
            elif lbl.startswith(("determinant", "cause")):
                dets.extend(_split_csv_clean(val))
            else:
                inds.extend(_split_csv_clean(val))
        else:
            dets.append(ch)
    return AxeVerticalCDDI(dimensions=dims, determinants=dets, indicateurs=inds)


def _parse_horizontal_line(body: str, default_concept: str) -> list[LienHorizontal]:
    """Parse une ligne HORIZONTAL contenant 1 ou plusieurs liens séparés par `;`."""
    liens: list[LienHorizontal] = []
    rel_pat = re.compile(r"\b(OPPOSE|CAUSE|RESOUT|IMPLIQUE|ANALOGIE)\b")
    for seg in [s.strip() for s in body.split(";") if s.strip()]:
        if "->" in seg:
            left, detail = seg.split("->", 1)
            detail = detail.strip()
        else:
            left, detail = seg, ""
        m = rel_pat.search(left)
        if m:
            src_c = left[: m.start()].strip()
            rel = m.group(1).upper()
            cib = left[m.end() :].strip()
            # Si format "CONCEPT IMPLIQUE -> effet" (cible vide à gauche de ->), promouvoir `detail` en cible courte
            if not cib and detail:
                cib, detail = detail, ""
            liens.append(LienHorizontal(relation=rel, cible=cib, detail=detail, source_clause=src_c or default_concept))
        else:
            liens.append(LienHorizontal(relation="IMPLIQUE", cible=left.strip(), detail=detail, source_clause=default_concept))
    return liens


def parse_alix_2d_text(raw_text: str, provenance: str = "DISTILLATION") -> tuple[FicheConcept2D | None, list[str]]:
    """Parse et valide un texte ALIX-2D (sorti par RWKV-7, Christian ou le disque) en `FicheConcept2D`."""
    echelle = ""
    contexte = "EXPLICATION"
    stockage = "DURABLE"
    concept = ""
    champ_lexical: list[str] = []
    vertical = AxeVerticalCDDI()
    horizontal: list[LienHorizontal] = []
    brules: list[str] = []

    for ln in [x.strip() for x in (raw_text or "").splitlines() if x.strip()]:
        up = ln.upper()
        if up.startswith("ECHELLE:"):
            me = re.search(r"ECHELLE:\s*([A-Z_]+)", up)
            mc = re.search(r"CONTEXTE:\s*([A-Z_]+)", up)
            ms = re.search(r"STOCKAGE:\s*([A-Z_]+)", up)
            if me:
                echelle = me.group(1)
            if mc:
                contexte = mc.group(1)
            if ms:
                stockage = ms.group(1)
        elif up.startswith("CONCEPT:"):
            body = ln.split(":", 1)[1].strip()
            mcl = re.search(r"\{([^}]*)\}", body)
            if mcl:
                concept = body[: mcl.start()].strip()
                champ_lexical = _split_csv_clean(mcl.group(1))
            else:
                concept = body
        elif up.startswith("VERTICAL:"):
            body = ln.split(":", 1)[1].strip()
            v_part = _parse_vertical_line(body)
            vertical.dimensions.extend(v_part.dimensions)
            vertical.determinants.extend(v_part.determinants)
            vertical.indicateurs.extend(v_part.indicateurs)
        elif up.startswith("HORIZONTAL:"):
            body = ln.split(":", 1)[1].strip()
            horizontal.extend(_parse_horizontal_line(body, concept))
        elif up.startswith("BRULE:"):
            body = ln.split(":", 1)[1].strip()
            brules.extend([b.strip() for b in body.split(";") if b.strip()])

    if not echelle:
        return None, ["En-tête ECHELLE manquant"]

    fiche = FicheConcept2D(
        echelle=echelle,
        contexte=contexte,
        stockage=stockage,
        concept=concept,
        champ_lexical=champ_lexical,
        vertical=vertical,
        horizontal=horizontal,
        brules=brules,
        provenance=provenance,
    )
    ok, errs = fiche.validate()
    return (fiche if ok else None), errs
