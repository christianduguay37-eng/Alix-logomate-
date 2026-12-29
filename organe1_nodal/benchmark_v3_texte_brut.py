"""Banc de Duel A/B v3 — TEXTE BRUT UTF-8 NATUREL (0 TOKENS PRÉ-DÉCOUPÉS · 100 % OOV EN TEST).

Rupture scientifique v3 :
  - Zéro tuple (OP, ARG1, ARG2, CTX) : l'entrée est une grille de 16 segments de 112 octets UTF-8 bruts
    (phrases naturelles FR, québécois d'atelier et EN, voix ACTIVE et PASSIVE, fautes de frappe légères).
  - Vocabulaire d'entités 100 % DISJOINT entre Train et OOD Test (0 % de recouvrement, noms composés avec
    accents, apostrophes, tirets et chiffres comme `L'Anse-Saint-Jean`, `turbine_Boréal-9`, `poste #42`).
  - Supervision minimale et identique pour les deux modèles (AlixNodalNet v3 vs BaselineTransformer) :
      uniquement le verdict (PROUVÉ / RÉFUTÉ / OUVERT) + le span d'octets exact de la réponse finale
      (zéro étiquette intermédiaire d'OP, d'ARG1 ou d'ARG2 !).
  - Mêmes 4 Arènes durcies Anti-Goodhart :
      A1 : Chaînes causales OOD depth=6, 8, 10, 12 (train max depth=4) + voix passive mélangée ;
      A2 : Four Micro-Onde (élimination soustractive + contradictions) ;
      A3 : Mémoire vivante binaire `.mmap` en TEXTE BRUT (M+ 1-coup & M- Règle du Feu, 80 distracteurs texte) ;
      A4 : Raccordeur R0 durci (chaîne distractrice obligatoire + faux ponts bruités textuels).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
import numpy as np

MAX_SEGS = 16
SEG_BYTES = 112
TOTAL_BYTES = MAX_SEGS * SEG_BYTES  # 1 792 octets UTF-8 bruts

VERDICT_PROUVE = 0
VERDICT_REFUTE = 1
VERDICT_OUVERT = 2
VERDICT_NAMES = ("PROUVE", "REFUTE", "OUVERT")

# ==============================================================================
# 1. GÉNÉRATEURS D'ENTITÉS 100 % OUVERTS & DISJOINTS (TRAIN ~15k vs OOD TEST : 0 % OVERLAP)
# ==============================================================================

# Syllabes et racines d'entraînement couvrant TOUTES les formes réelles (majuscules, accents,
# espaces, apostrophes, tirets, #, chiffres) — strictement disjointes des villes QC & physiciens OOD !
_TR_SYL_A = [
    "Kél", "Mér", "Bér", "Tél", "Sér", "Vér", "Nér", "Dél", "Fél", "Pér",
    "Lór", "Cór", "Bór", "Dór", "Tór", "Sór", "Vór", "Mór", "Rál", "Tál",
    "Sál", "Vál", "Bál", "Gál", "Kán", "Mán", "Tán", "Sán", "Lén", "Rén",
    "Vén", "Bén", "Cén", "Dén", "Pén", "Zén", "Kír", "Mír", "Tír", "Sír",
]
_TR_SYL_B = [
    "an", "in", "on", "or", "ar", "el", "il", "ol", "is", "as",
    "os", "en", "et", "ot", "at", "ik", "ak", "ok", "ur", "er",
]
_TR_WORDS_ALPHA = [
    "Cap", "Mont", "Val", "Rive", "Port", "Lac", "Bois", "Pic",
    "Pont", "Tour", "Fort", "Roc", "Bief", "Creux", "Col", "Seuil",
    "Sonde", "Vanne", "Relais", "Pompe", "Ligne", "Borne", "Trame", "Nœud",
]
_TR_WORDS_BETA = [
    "Cuve", "Silo", "Poste", "Bloc", "Dôme", "Sas", "Banc", "Zone",
    "Quai", "Rack", "Cœur", "Pôle", "Base", "Niche", "Loge", "Cell",
    "Flux", "Ondes", "Champ", "Arc", "Prisme", "Tore", "Axe", "Puits",
]
_TR_TAGS = [
    "Nord", "Sud", "Est", "Ouest", "Haut", "Bas", "Sec", "Vif", "Clair", "Sombre",
    "A1", "B2", "C3", "D4", "E5", "F6", "G7", "H8", "V2", "V4", "X3", "X7",
    "1", "2", "3", "5", "7", "9", "11", "14", "18", "23", "37", "48", "65", "82",
]

# Entités OOD TEST : 100 % inédites (lieux QC, physiciens, éléments — 0 % recouvrement avec Train)
_OOD_ALPHA_ENTITIES = [
    "L'Anse-Saint-Jean", "Rivière-du-Loup", "Tadoussac-Nord", "Saguenay #4",
    "Baie-Saint-Paul", "Rimouski-Est", "Gaspé-2", "Percé-Ouest",
    "Chicoutimi-7", "Jonquière-3", "Alma-Centre", "Roberval #9",
    "Matane-8", "Amqui-5", "Sept-Îles", "Port-Cartier",
    "Val-d'Or", "Rouyn-Noranda", "Abitibi-6", "Témiscaming",
    "Charlevoix-1", "Kamouraska", "Montmagny-4", "Lévis-Sud",
    "Trois-Rivières", "Shawinigan #2", "Drummond-9", "Sherbrooke-5",
    "Magog-Est", "Granby-6", "Sorel-Tracy", "Joliette #8",
    "Saint-Jérôme", "Mont-Laurier", "Gatineau-3", "Aylmer-7",
    "Laval-Ouest", "Longueuil #1", "Brossard-4", "Repentigny",
    "Terrebonne-2", "Mascouche-6", "Mirabel #5", "Oka-Nord",
    "Beauceville", "Thetford-8", "Victoriaville", "Plessisville",
    "Coaticook-3", "Mégantic-7", "La Tuque", "Chibougamau",
    "Dolbeau-9", "Mistassini", "Fermont #6", "Havre-Saint-Pierre",
    "Natashquan", "Blanc-Sablon", "Kuujjuaq-4", "Salluit-2",
    "Puvirnituq", "Inukjuak-8", "Chisasibi", "Nemaska #3",
]

_OOD_BETA_ENTITIES = [
    "Boréal-V9", "Kéron-14", "Éclair #77", "Zéphyr-88",
    "Orion-X2", "Valkyrie-5", "Solstice #11", "Aurore-63",
    "Quartz-44", "Basalte-29", "Granit #52", "Obsidienne-3",
    "Titane-91", "Cobalt-48", "Tungstène-6", "Iridium #84",
    "Carbone-72", "Silicium-19", "Graphène-35", "Néon-50",
    "Argon #66", "Xénon-27", "Krypton-93", "Radon-15",
    "Équinoxe-8", "Zénith #41", "Nadir-62", "Apogée-75",
    "Périgée-13", "Coriolis-28", "Lorentz #39", "Kelvin-81",
    "Tesla-47", "Faraday-64", "Ampère #22", "Joule-95",
    "Watt-36", "Hertz-58", "Ohm #17", "Siemens-73",
    "Gauss-26", "Weber-89", "Henry #43", "Pascal-61",
    "Newton-16", "Kepler-74", "Euler #53", "Fermat-38",
    "Galois-82", "Noether-25", "Hilbert #69", "Riemann-94",
    "Poincaré-31", "Lagrange-78", "Laplace #12", "Fourier-67",
    "Dirac-49", "Fermi-86", "Boson #23", "Hadron-57",
    "Quark-90", "Lepton-34", "Muon #71", "Gluon-45",
]


def build_train_entity_pools() -> tuple[list[str], list[str]]:
    """Construit ~14 000 entités d'entraînement morphologiquement riches (0 % recouvrement OOD)."""
    rng = random.Random(1337)
    ood_all = set(_OOD_ALPHA_ENTITIES) | set(_OOD_BETA_ENTITIES)
    ood_lower = {x.lower() for x in ood_all}

    def _gen_pool(words: list[str], count: int, seed_offset: int) -> list[str]:
        r = random.Random(1337 + seed_offset)
        out: set[str] = set()
        prefixes_ap = ["L'", "D'", "St-", "Ste-"]
        while len(out) < count:
            mode = r.randint(0, 6)
            w = r.choice(words)
            s1 = r.choice(_TR_SYL_A) + r.choice(_TR_SYL_B)
            s2 = r.choice(_TR_SYL_A).lower() + r.choice(_TR_SYL_B)
            tag = r.choice(_TR_TAGS)
            num = r.randint(1, 99)
            if mode == 0:
                cand = f"{s1}-{tag}"
            elif mode == 1:
                cand = f"{w} #{num}"
            elif mode == 2:
                cand = f"{r.choice(prefixes_ap)}{s1}-{s2.capitalize()}"
            elif mode == 3:
                cand = f"{w} {s1}"
            elif mode == 4:
                cand = f"{w.lower()}_{s2}-{num}"
            elif mode == 5:
                cand = f"{s1}-{num}"
            else:
                cand = f"{w}-{s1}-{tag}"
            if cand not in ood_all and cand.lower() not in ood_lower and len(cand.encode("utf-8")) <= 22:
                out.add(cand)
        return sorted(out)

    alpha = _gen_pool(_TR_WORDS_ALPHA, 7000, 1)
    beta_raw = _gen_pool(_TR_WORDS_BETA, 7000, 2)
    alpha_set = set(alpha)
    beta = [x for x in beta_raw if x not in alpha_set]

    assert set(alpha).isdisjoint(ood_all)
    assert set(beta).isdisjoint(ood_all)
    assert set(alpha).isdisjoint(set(beta))
    assert set(_OOD_ALPHA_ENTITIES).isdisjoint(set(_OOD_BETA_ENTITIES))
    return alpha, beta


TRAIN_ALPHA_POOL, TRAIN_BETA_POOL = build_train_entity_pools()

# ==============================================================================
# 2. FORMULATIONS NATURELLES VARIÉES (FR / QUÉBÉCOIS / EN · ACTIF + PASSIF)
# ==============================================================================

_TPL_FACT_TRUE = [
    "Fait établi : {A} est actif.",
    "On a vérifié : {A} tourne présentement.",
    "Confirmé sur le banc : {A} est en marche.",
    "Signal reçu : {A} est allumé.",
    "État initial prouvé : {A} fonctionne.",
    "C'est sûr, {A} est déjà activé.",
    "Confirmed: {A} is currently active.",
    "Verified fact: {A} is running.",
]

_TPL_IMPLIES_ACTIVE = [
    "Si {A} s'active, ça déclenche {B}.",
    "Quand {A} embarque, {B} part aussitôt.",
    "L'activation de {A} entraîne {B}.",
    "Dès que {A} passe au vert, {B} suit.",
    "Liaison directe : {A} alimente {B}.",
    "Règle : {A} mène à {B}.",
    "Note d'atelier : {A} -> {B}.",
    "If {A} activates, it triggers {B}.",
    "Rule: {A} directly drives {B}.",
]

# Voix PASSIVE : {B} arrive AVANT {A} dans les octets UTF-8 !
_TPL_IMPLIES_PASSIVE = [
    "{B} est déclenché dès que {A} s'allume.",
    "On obtient {B} à partir de {A}.",
    "{B} dépend directement de {A}.",
    "L'entrée {B} est alimentée par {A}.",
    "{B} s'active aussitôt que {A} démarre.",
    "{B} is triggered whenever {A} turns on.",
]

_TPL_EXCLUDES = [
    "Contradiction : {A} et {B} ne peuvent pas tourner ensemble.",
    "Impossible d'avoir {A} en même temps que {B}.",
    "Exclusion stricte entre {A} et {B}.",
    "Si {A} est actif, {B} est interdit.",
    "Conflit matériel : {A} exclut {B}.",
    "Conflict: {A} and {B} are mutually exclusive.",
]

_TPL_CANDIDATE = [
    "Piste candidate : {A}.",
    "Hypothèse possible : {A}.",
    "Candidat à tester : {A}.",
    "Option ouverte : {A}.",
    "Candidate option: {A}.",
]

_TPL_NOT_CAND = [
    "Éliminé d'office : {A} est hors de cause.",
    "On raye la piste {A}.",
    "Fausse piste directe : {A} est exclu.",
    "On peut barrer {A} tout de suite.",
    "Ruled out directly: {A}.",
]

_TPL_IF_THEN_NOT_ACTIVE = [
    "Si {A} est actif, alors {B} est éliminé.",
    "Dès que {A} tourne, on barre la piste {B}.",
    "La présence de {A} disqualifie {B}.",
    "If {A} holds, {B} is eliminated.",
]

_TPL_IF_THEN_NOT_PASSIVE = [
    "La piste {B} est éliminée si {A} est actif.",
    "On écarte {B} dès que {A} est confirmé.",
    "{B} is ruled out whenever {A} is active.",
]

_TPL_BRIDGE = [
    "Pont validé (charge OK) : {A} relie {B}.",
    "Passerelle active et prouvée entre {A} et {B}.",
    "Raccordement chargé : {A} communique avec {B}.",
    "Verified active bridge: {A} connects to {B}.",
]

_TPL_NOISE_BRIDGE = [
    "Faux pont (bruit non chargé) : {A} ne relie pas {B}.",
    "Lien fantôme inactif entre {A} et {B} à ignorer.",
    "Passerelle coupée (hors service) : {A} vers {B}.",
    "Unverified noisy bridge (inactive): {A} to {B}.",
]

_TPL_QUERY_DEST = [
    "Question : en partant de {A}, où aboutit la chaîne ?",
    "Dis-moi vite fait : depuis {A}, on arrive à quoi au bout ?",
    "Quel est le point final atteint à partir de {A} ?",
    "Query: starting from {A}, what is the final endpoint?",
]

_TPL_QUERY_WHO = [
    "Question : après élimination, quel candidat survit ?",
    "Dis-moi : quelle seule piste reste debout à la fin ?",
    "Qui survit au tri soustractif ?",
    "Query: after elimination, which candidate survives?",
]

_TPL_QUERY_BRIDGE = [
    "Question pont : depuis {A}, quel point final atteint-on de l'autre côté ?",
    "En traversant un pont valide depuis {A}, où arrive-t-on ?",
    "Bridge query: starting from {A}, what endpoint is reached across?",
]

_TPL_MEM_POS = [
    "Mémoire gravée : si {A} s'active, ça déclenche {B}.",
    "Lien mémorisé : {A} alimente directement {B}.",
    "Note gravée : {B} est déclenché par {A}.",
    "Stored link: {A} leads to {B}.",
]

_TPL_MEM_NEG = [
    "Brûlure mémoire (Règle du Feu) : éliminer {B}.",
    "Erreur gravée : la piste {B} est fausse, à barrer.",
    "Interdit mémoire : ne plus retenir {B}.",
    "Burned memory: {B} is ruled out.",
]


def _maybe_typo(text: str, protected: list[str], rng: random.Random) -> str:
    """Introduit occasionnellement une petite coquille naturelle SANS JAMAIS toucher aux entités."""
    if rng.random() > 0.15:
        return text
    swaps = [
        ("vérifié", "verifie"),
        ("présentement", "presentement"),
        ("déclenche", "declenche"),
        ("directement", "directemnt"),
        ("Question :", "question :"),
        ("possible", "posible"),
        ("éliminé", "elimine"),
    ]
    a, b = rng.choice(swaps)
    if a in text and all(a not in p for p in protected):
        return text.replace(a, b, 1)
    return text


def encode_seg_utf8(text: str) -> np.ndarray:
    raw = text.encode("utf-8")
    assert len(raw) <= SEG_BYTES, f"Segment trop long ({len(raw)} > {SEG_BYTES}o): {text}"
    arr = np.zeros(SEG_BYTES, dtype=np.uint8)
    arr[: len(raw)] = np.frombuffer(raw, dtype=np.uint8)
    return arr


@dataclass
class TextSample:
    bytes_grid: np.ndarray        # (16, 112) uint8
    seg_mask: np.ndarray          # (16,) bool
    verdict: int                  # 0/1/2
    answer_text: str              # "" si REFUTE/OUVERT, sinon chaîne exacte de l'entité
    ans_seg: int                  # -1 si aucun, sinon [0..14]
    ans_start: int                # octet début dans ans_seg (0 si aucun)
    ans_end: int                  # octet fin exclusif dans ans_seg (0 si aucun)
    arena: str
    depth: int
    ctx_tag: str
    mem_pos_texts: list[str] = field(default_factory=list)
    mem_neg_texts: list[str] = field(default_factory=list)
    raw_segs: list[str] = field(default_factory=list)
    meta: dict = field(default_factory=dict)


def oracle_solve_graph(
    facts_true: set[str],
    implies: list[tuple[str, str]],
    bridges: list[tuple[str, str]],
    excludes: list[tuple[str, str]],
    candidates: list[str],
    direct_elim: set[str],
    cond_elim: list[tuple[str, str]],
    query_kind: str,
    query_start: str,
    beta_set: set[str],
    mem_pos: list[tuple[str, str]] | None = None,
    mem_neg: set[str] | None = None,
) -> tuple[int, str]:
    adj: dict[str, set[str]] = {}
    for a, b in implies:
        adj.setdefault(a, set()).add(b)
    if mem_pos:
        for a, b in mem_pos:
            adj.setdefault(a, set()).add(b)
    for a, b in bridges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    excl: set[tuple[str, str]] = set()
    for a, b in excludes:
        excl.add((a, b))
        excl.add((b, a))

    burned = set(mem_neg) if mem_neg else set()

    closure = set(facts_true)
    q = list(closure)
    while q:
        cur = q.pop()
        for nxt in adj.get(cur, ()):
            if nxt not in closure:
                closure.add(nxt)
                q.append(nxt)

    has_contradiction = any((x in closure and y in closure) for (x, y) in excl)

    if query_kind == "DEST":
        reached = {query_start}
        fr = [query_start]
        while fr:
            cur = fr.pop()
            for nxt in adj.get(cur, ()):
                if nxt not in reached:
                    reached.add(nxt)
                    fr.append(nxt)
        if has_contradiction or any((x in reached and y in reached) for (x, y) in excl):
            return VERDICT_REFUTE, ""
        sinks = [n for n in reached if n != query_start and len([m for m in adj.get(n, ()) if m != query_start]) == 0 and n not in burned]
        if len(sinks) == 1:
            return VERDICT_PROUVE, sinks[0]
        return VERDICT_OUVERT, ""

    if query_kind == "BRIDGE":
        reached = {query_start}
        fr = [query_start]
        while fr:
            cur = fr.pop()
            for nxt in adj.get(cur, ()):
                if nxt not in reached:
                    reached.add(nxt)
                    fr.append(nxt)
        if has_contradiction or any((x in reached and y in reached) for (x, y) in excl):
            return VERDICT_REFUTE, ""
        sinks = [n for n in reached if (n in beta_set) and len([m for m in adj.get(n, ()) if m in beta_set]) == 0 and n not in burned]
        if len(sinks) == 1:
            return VERDICT_PROUVE, sinks[0]
        return VERDICT_OUVERT, ""

    if query_kind == "WHO":
        if has_contradiction:
            return VERDICT_REFUTE, ""
        elim = set(direct_elim) | burned
        for cond, targ in cond_elim:
            if cond in closure:
                elim.add(targ)
        surv = [c for c in candidates if c not in elim]
        if len(surv) == 0:
            return VERDICT_REFUTE, ""
        if len(surv) == 1:
            return VERDICT_PROUVE, surv[0]
        return VERDICT_OUVERT, ""

    raise ValueError(query_kind)


def _pack_text_sample(
    fact_segs: list[tuple[str, str | None]],  # (texte, entité_cible_éventuelle)
    query_text: str,
    verdict: int,
    answer_text: str,
    arena: str,
    depth: int,
    ctx_tag: str,
    rng: random.Random,
    mem_pos_texts: list[str] | None = None,
    mem_neg_texts: list[str] | None = None,
    meta: dict | None = None,
) -> TextSample:
    assert len(fact_segs) <= MAX_SEGS - 1
    shuffled = list(fact_segs)
    rng.shuffle(shuffled)

    grid = np.zeros((MAX_SEGS, SEG_BYTES), dtype=np.uint8)
    mask = np.zeros(MAX_SEGS, dtype=bool)
    raw_segs: list[str] = []

    ans_seg, ans_start, ans_end = -1, 0, 0
    ans_bytes = answer_text.encode("utf-8") if answer_text else b""

    for i, (txt, tag_ent) in enumerate(shuffled):
        full = f"[{ctx_tag}] {txt}"
        grid[i] = encode_seg_utf8(full)
        mask[i] = True
        raw_segs.append(full)
        if verdict == VERDICT_PROUVE and answer_text and tag_ent == answer_text and ans_seg == -1:
            raw_b = full.encode("utf-8")
            pos = raw_b.find(ans_bytes)
            assert pos >= 0, f"Réponse {answer_text!r} introuvable dans {full!r}"
            ans_seg, ans_start, ans_end = i, pos, pos + len(ans_bytes)

    # Repli garanti si la réponse est dans une autre clause (ex. FACT_TRUE)
    if verdict == VERDICT_PROUVE and answer_text and ans_seg == -1:
        for i, full in enumerate(raw_segs):
            raw_b = full.encode("utf-8")
            pos = raw_b.find(ans_bytes)
            if pos >= 0:
                ans_seg, ans_start, ans_end = i, pos, pos + len(ans_bytes)
                break
        assert ans_seg >= 0, f"Réponse {answer_text!r} absente de toutes les phrases!"

    q_full = f"[{ctx_tag}] {query_text}"
    grid[MAX_SEGS - 1] = encode_seg_utf8(q_full)
    mask[MAX_SEGS - 1] = True
    raw_segs.append(q_full)

    if verdict == VERDICT_PROUVE:
        extracted = bytes(grid[ans_seg, ans_start:ans_end]).decode("utf-8")
        assert extracted == answer_text

    return TextSample(
        bytes_grid=grid,
        seg_mask=mask,
        verdict=verdict,
        answer_text=answer_text,
        ans_seg=ans_seg,
        ans_start=ans_start,
        ans_end=ans_end,
        arena=arena,
        depth=depth,
        ctx_tag=ctx_tag,
        mem_pos_texts=mem_pos_texts or [],
        mem_neg_texts=mem_neg_texts or [],
        raw_segs=raw_segs,
        meta=meta or {},
    )


def _fmt_implies(a: str, b: str, rng: random.Random) -> str:
    tpl = rng.choice(_TPL_IMPLIES_PASSIVE if rng.random() < 0.35 else _TPL_IMPLIES_ACTIVE)
    return _maybe_typo(tpl.format(A=a, B=b), [a, b], rng)


def _fmt_if_not(a: str, b: str, rng: random.Random) -> str:
    tpl = rng.choice(_TPL_IF_THEN_NOT_PASSIVE if rng.random() < 0.35 else _TPL_IF_THEN_NOT_ACTIVE)
    return _maybe_typo(tpl.format(A=a, B=b), [a, b], rng)


def gen_v3_arena1_chain(rng: random.Random, depth: int, ood: bool = False) -> TextSample:
    pool = (_OOD_ALPHA_ENTITIES if rng.random() < 0.5 else _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL if rng.random() < 0.5 else TRAIN_BETA_POOL)
    ctx_tag = f"lot{rng.randint(1, 16):02d}"
    nodes = rng.sample(pool, depth + 1 + 6)
    chain = nodes[: depth + 1]
    extra = nodes[depth + 1 :]

    regime = rng.choices(["PROUVE", "REFUTE", "OUVERT_BROKEN", "OUVERT_FORK"], weights=[0.55, 0.20, 0.15, 0.10])[0]
    facts_true = {chain[0]}
    implies: list[tuple[str, str]] = []
    excludes: list[tuple[str, str]] = []
    segs: list[tuple[str, str | None]] = [(_maybe_typo(rng.choice(_TPL_FACT_TRUE).format(A=chain[0]), [chain[0]], rng), None)]

    start_i = 1 if regime == "OUVERT_BROKEN" else 0
    for i in range(start_i, depth):
        implies.append((chain[i], chain[i + 1]))
        segs.append((_fmt_implies(chain[i], chain[i + 1], rng), chain[i + 1]))

    if regime == "REFUTE":
        anc = chain[0] if depth == 1 else chain[rng.randint(0, depth - 1)]
        excludes.append((anc, chain[-1]))
        segs.append((_maybe_typo(rng.choice(_TPL_EXCLUDES).format(A=anc, B=chain[-1]), [anc, chain[-1]], rng), None))
    elif regime == "OUVERT_FORK" and len(segs) < MAX_SEGS - 1:
        fk = chain[rng.randint(0, depth - 1)]
        implies.append((fk, extra[0]))
        segs.append((_fmt_implies(fk, extra[0], rng), extra[0]))

    # Distracteurs textuels réalistes
    free_slots = (MAX_SEGS - 1) - len(segs)
    rem = extra[1:]
    max_d = min(free_slots, len(rem) // 2)
    n_dist = min(max_d, rng.randint(1, min(3, max(1, max_d)))) if max_d > 0 else 0
    for j in range(n_dist):
        a, b = rem[2 * j], rem[2 * j + 1]
        implies.append((a, b))
        segs.append((_fmt_implies(a, b, rng), None))

    q_txt = _maybe_typo(rng.choice(_TPL_QUERY_DEST).format(A=chain[0]), [chain[0]], rng)
    verdict, ans = oracle_solve_graph(facts_true, implies, [], excludes, [], set(), [], "DEST", chain[0], set())
    return _pack_text_sample(segs, q_txt, verdict, ans, "A1_chain_txt", depth, ctx_tag, rng, meta={"entities": list(chain)})


def gen_v3_arena2_elim(rng: random.Random, chain_depth: int = 2, ood: bool = False) -> TextSample:
    pool = (_OOD_ALPHA_ENTITIES if rng.random() < 0.5 else _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL if rng.random() < 0.5 else TRAIN_BETA_POOL)
    ctx_tag = f"lot{rng.randint(1, 16):02d}"
    n_cands = rng.randint(3, 4)
    n_trig = max(1, min(chain_depth, 4))
    nodes = rng.sample(pool, n_cands + n_trig + 2)
    cands = nodes[:n_cands]
    trigs = nodes[n_cands : n_cands + n_trig]
    noise = nodes[n_cands + n_trig :]

    regime = rng.choices(["PROUVE", "REFUTE", "OUVERT"], weights=[0.55, 0.22, 0.23])[0]
    facts_true = {trigs[0]}
    implies: list[tuple[str, str]] = []
    direct_elim: set[str] = set()
    cond_elim: list[tuple[str, str]] = []
    segs: list[tuple[str, str | None]] = []

    for c in cands:
        segs.append((_maybe_typo(rng.choice(_TPL_CANDIDATE).format(A=c), [c], rng), c))
    segs.append((_maybe_typo(rng.choice(_TPL_FACT_TRUE).format(A=trigs[0]), [trigs[0]], rng), None))
    for i in range(len(trigs) - 1):
        implies.append((trigs[i], trigs[i + 1]))
        segs.append((_fmt_implies(trigs[i], trigs[i + 1], rng), None))

    to_elim = cands[:-1] if regime == "PROUVE" else (list(cands) if regime == "REFUTE" else cands[:-2])
    for idx, c in enumerate(to_elim):
        if len(segs) >= MAX_SEGS - 1:
            break
        if idx % 2 == 0:
            tr = trigs[-1] if idx == 0 else trigs[rng.randint(0, len(trigs) - 1)]
            cond_elim.append((tr, c))
            segs.append((_fmt_if_not(tr, c, rng), None))
        else:
            direct_elim.add(c)
            segs.append((_maybe_typo(rng.choice(_TPL_NOT_CAND).format(A=c), [c], rng), None))

    # Clause conditionnelle distractrice (déclencheur non actif)
    if len(segs) < MAX_SEGS - 1:
        cond_elim.append((noise[0], cands[-1]))
        segs.append((_fmt_if_not(noise[0], cands[-1], rng), None))

    q_txt = _maybe_typo(rng.choice(_TPL_QUERY_WHO), [], rng)
    verdict, ans = oracle_solve_graph(facts_true, implies, [], [], cands, direct_elim, cond_elim, "WHO", "", set())
    return _pack_text_sample(segs, q_txt, verdict, ans, "A2_elim_txt", chain_depth, ctx_tag, rng, meta={"entities": list(cands) + list(trigs)})


def gen_v3_arena3_mpos(rng: random.Random, depth: int = 3, ood: bool = False) -> TextSample:
    pool = (_OOD_ALPHA_ENTITIES if rng.random() < 0.5 else _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL if rng.random() < 0.5 else TRAIN_BETA_POOL)
    ctx_tag = f"lot{rng.randint(1, 16):02d}"
    depth = max(2, min(depth, 7))
    nodes = rng.sample(pool, depth + 1 + 4)
    chain = nodes[: depth + 1]
    extra = nodes[depth + 1 :]

    facts_true = {chain[0]}
    implies: list[tuple[str, str]] = []
    segs: list[tuple[str, str | None]] = [(_maybe_typo(rng.choice(_TPL_FACT_TRUE).format(A=chain[0]), [chain[0]], rng), None)]
    for i in range(1, depth):
        implies.append((chain[i], chain[i + 1]))
        segs.append((_fmt_implies(chain[i], chain[i + 1], rng), chain[i + 1]))
    if len(segs) < MAX_SEGS - 1:
        implies.append((extra[0], extra[1]))
        segs.append((_fmt_implies(extra[0], extra[1], rng), None))

    q_txt = _maybe_typo(rng.choice(_TPL_QUERY_DEST).format(A=chain[0]), [chain[0]], rng)
    if rng.random() < 0.78:
        mp_pairs = [(chain[0], chain[1])]
        mp_txts = [f"[{ctx_tag}] " + rng.choice(_TPL_MEM_POS).format(A=chain[0], B=chain[1])]
    else:
        mp_pairs = [(extra[2], extra[3])]
        mp_txts = [f"[{ctx_tag}] " + rng.choice(_TPL_MEM_POS).format(A=extra[2], B=extra[3])]

    v_wo, a_wo = oracle_solve_graph(facts_true, implies, [], [], [], set(), [], "DEST", chain[0], set())
    v_w, a_w = oracle_solve_graph(facts_true, implies, [], [], [], set(), [], "DEST", chain[0], set(), mem_pos=mp_pairs)
    return _pack_text_sample(
        segs, q_txt, v_w, a_w, "A3_mpos_txt", depth, ctx_tag, rng,
        mem_pos_texts=mp_txts, meta={"without_mem": (v_wo, a_wo), "entities": list(chain)},
    )


def gen_v3_arena3_mneg(rng: random.Random, ood: bool = False) -> TextSample:
    pool = (_OOD_ALPHA_ENTITIES if rng.random() < 0.5 else _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL if rng.random() < 0.5 else TRAIN_BETA_POOL)
    ctx_tag = f"lot{rng.randint(1, 16):02d}"
    n_cands = rng.randint(3, 4)
    nodes = rng.sample(pool, n_cands + 3)
    cands = nodes[:n_cands]
    trig = nodes[n_cands]
    extra = nodes[n_cands + 1 :]
    c_a, c_b = cands[-2], cands[-1]

    facts_true = {trig}
    direct_elim: set[str] = set()
    cond_elim: list[tuple[str, str]] = []
    segs: list[tuple[str, str | None]] = [(_maybe_typo(rng.choice(_TPL_CANDIDATE).format(A=c), [c], rng), c) for c in cands]
    segs.append((_maybe_typo(rng.choice(_TPL_FACT_TRUE).format(A=trig), [trig], rng), None))
    for idx, c in enumerate(cands[:-2]):
        if idx % 2 == 0:
            cond_elim.append((trig, c))
            segs.append((_fmt_if_not(trig, c, rng), None))
        else:
            direct_elim.add(c)
            segs.append((_maybe_typo(rng.choice(_TPL_NOT_CAND).format(A=c), [c], rng), None))

    r = rng.random()
    if r < 0.72:
        mn_set = {c_a}
        mn_txts = [f"[{ctx_tag}] " + rng.choice(_TPL_MEM_NEG).format(B=c_a)]
    elif r < 0.88:
        mn_set = {extra[0]}
        mn_txts = [f"[{ctx_tag}] " + rng.choice(_TPL_MEM_NEG).format(B=extra[0])]
    else:
        mn_set = {c_a, c_b}
        mn_txts = [
            f"[{ctx_tag}] " + rng.choice(_TPL_MEM_NEG).format(B=c_a),
            f"[{ctx_tag}] " + rng.choice(_TPL_MEM_NEG).format(B=c_b),
        ]

    q_txt = _maybe_typo(rng.choice(_TPL_QUERY_WHO), [], rng)
    v_wo, a_wo = oracle_solve_graph(facts_true, [], [], [], cands, direct_elim, cond_elim, "WHO", "", set())
    v_w, a_w = oracle_solve_graph(facts_true, [], [], [], cands, direct_elim, cond_elim, "WHO", "", set(), mem_neg=mn_set)
    return _pack_text_sample(
        segs, q_txt, v_w, a_w, "A3_mneg_txt", 2, ctx_tag, rng,
        mem_neg_texts=mn_txts, meta={"without_mem": (v_wo, a_wo), "entities": list(cands)},
    )


def gen_v3_arena4_bridge(rng: random.Random, depth_a: int, depth_b: int, ood: bool = False) -> TextSample:
    alpha_pool = _OOD_ALPHA_ENTITIES if ood else TRAIN_ALPHA_POOL
    beta_pool = _OOD_BETA_ENTITIES if ood else TRAIN_BETA_POOL
    beta_set = set(beta_pool)
    ctx_tag = f"lot{rng.randint(1, 16):02d}"

    chain_a = rng.sample(alpha_pool, depth_a + 1)
    picked_b = rng.sample(beta_pool, depth_b + 4)
    chain_b = picked_b[: depth_b + 1]
    dist_b = picked_b[depth_b + 1 : depth_b + 4]

    facts_true = {chain_a[0]}
    implies: list[tuple[str, str]] = []
    bridges: list[tuple[str, str]] = []
    excludes: list[tuple[str, str]] = []
    segs: list[tuple[str, str | None]] = [(_maybe_typo(rng.choice(_TPL_FACT_TRUE).format(A=chain_a[0]), [chain_a[0]], rng), None)]

    for i in range(depth_a):
        implies.append((chain_a[i], chain_a[i + 1]))
        segs.append((_fmt_implies(chain_a[i], chain_a[i + 1], rng), None))
    for i in range(depth_b):
        implies.append((chain_b[i], chain_b[i + 1]))
        segs.append((_fmt_implies(chain_b[i], chain_b[i + 1], rng), chain_b[i + 1]))

    # Chaîne distractrice obligatoire en Beta (Anti-Goodhart durci)
    if len(segs) + 2 <= MAX_SEGS - 3:
        implies.append((dist_b[0], dist_b[1]))
        implies.append((dist_b[1], dist_b[2]))
        segs.append((_fmt_implies(dist_b[0], dist_b[1], rng), None))
        segs.append((_fmt_implies(dist_b[1], dist_b[2], rng), None))

    regime = rng.choices(["PROUVE", "REFUTE", "OUVERT_NO_CHARGE"], weights=[0.58, 0.21, 0.21])[0]
    if regime == "PROUVE":
        bridges.append((chain_a[-1], chain_b[0]))
        segs.append((_maybe_typo(rng.choice(_TPL_BRIDGE).format(A=chain_a[-1], B=chain_b[0]), [chain_a[-1], chain_b[0]], rng), None))
    elif regime == "REFUTE":
        bridges.append((chain_a[-1], chain_b[0]))
        excludes.append((chain_a[0], chain_b[-1]))
        segs.append((_maybe_typo(rng.choice(_TPL_BRIDGE).format(A=chain_a[-1], B=chain_b[0]), [chain_a[-1], chain_b[0]], rng), None))
        segs.append((_maybe_typo(rng.choice(_TPL_EXCLUDES).format(A=chain_a[0], B=chain_b[-1]), [chain_a[0], chain_b[-1]], rng), None))
    else:
        segs.append((_maybe_typo(rng.choice(_TPL_NOISE_BRIDGE).format(A=chain_a[-1], B=chain_b[0]), [chain_a[-1], chain_b[0]], rng), None))

    if len(segs) < MAX_SEGS - 1:
        segs.append((_maybe_typo(rng.choice(_TPL_NOISE_BRIDGE).format(A=chain_a[-1], B=dist_b[0]), [chain_a[-1], dist_b[0]], rng), None))

    q_txt = _maybe_typo(rng.choice(_TPL_QUERY_BRIDGE).format(A=chain_a[0]), [chain_a[0]], rng)
    verdict, ans = oracle_solve_graph(facts_true, implies, bridges, excludes, [], set(), [], "BRIDGE", chain_a[0], beta_set)
    return _pack_text_sample(segs, q_txt, verdict, ans, "A4_bridge_txt", depth_a + 1 + depth_b, ctx_tag, rng, meta={"entities": list(chain_a) + list(chain_b)})


def make_distractor_mem_text(
    rng: random.Random,
    exclude_ctx: str,
    is_pos: bool,
    ood: bool = False,
    force_entity: str | None = None,
) -> str:
    other = [f"lot{c:02d}" for c in range(1, 17) if f"lot{c:02d}" != exclude_ctx]
    ct = rng.choice(other)
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    a, b = rng.sample(pool, 2)
    if force_entity is not None:
        if is_pos:
            a = force_entity
            if b == a:
                b = rng.choice([x for x in pool if x != a])
        else:
            b = force_entity
    if is_pos:
        return f"[{ct}] " + rng.choice(_TPL_MEM_POS).format(A=a, B=b)
    return f"[{ct}] " + rng.choice(_TPL_MEM_NEG).format(B=b)


def generate_v3_splits(n_train: int = 40000, n_val_id: int = 1200, seed: int = 2026) -> dict[str, list[TextSample]]:
    rng = random.Random(seed)

    def sample_one(ood: bool) -> TextSample:
        r = rng.random()
        if r < 0.36:
            return gen_v3_arena1_chain(rng, depth=rng.randint(1, 4), ood=ood)
        elif r < 0.60:
            return gen_v3_arena2_elim(rng, chain_depth=rng.randint(1, 3), ood=ood)
        elif r < 0.75:
            return gen_v3_arena3_mpos(rng, depth=rng.randint(2, 4), ood=ood)
        elif r < 0.88:
            return gen_v3_arena3_mneg(rng, ood=ood)
        else:
            return gen_v3_arena4_bridge(rng, depth_a=rng.randint(1, 2), depth_b=rng.randint(1, 2), ood=ood)

    return {
        "train": [sample_one(ood=False) for _ in range(n_train)],
        "val_id": [sample_one(ood=False) for _ in range(n_val_id)],
        "val_oov_entities": [sample_one(ood=True) for _ in range(400)],
        "ood_depth_6_oov": [gen_v3_arena1_chain(rng, depth=6, ood=True) for _ in range(300)],
        "ood_depth_8_oov": [gen_v3_arena1_chain(rng, depth=8, ood=True) for _ in range(300)],
        "ood_depth_10_oov": [gen_v3_arena1_chain(rng, depth=10, ood=True) for _ in range(300)],
        "ood_depth_12_oov": [gen_v3_arena1_chain(rng, depth=12, ood=True) for _ in range(300)],
        "ood_elim_oov": [gen_v3_arena2_elim(rng, chain_depth=4, ood=True) for _ in range(300)],
        "ood_bridge_oov": [gen_v3_arena4_bridge(rng, depth_a=3, depth_b=3, ood=True) for _ in range(300)],
        "ood_mpos_oov": [gen_v3_arena3_mpos(rng, depth=rng.randint(3, 6), ood=True) for _ in range(250)],
        "ood_mneg_oov": [gen_v3_arena3_mneg(rng, ood=True) for _ in range(250)],
    }


if __name__ == "__main__":
    sp = generate_v3_splits(n_train=1500, n_val_id=300, seed=42)
    print("=== AUDIT BANC v3 TEXTE BRUT UTF-8 (100 % OOV EN TEST · 0 TOKENIZER) ===")
    for name, items in sp.items():
        vc = [sum(1 for s in items if s.verdict == v) for v in range(3)]
        print(f"  {name:20s} | n={len(items):5d} | PROUVE={vc[0]:4d} REFUTE={vc[1]:4d} OUVERT={vc[2]:4d}")
    print("\n--- Exemple OOD depth=6 (entités 100 % inédites, voix active+passive) ---")
    ex = next(s for s in sp["ood_depth_6_oov"] if s.verdict == VERDICT_PROUVE)
    for idx, line in enumerate(ex.raw_segs):
        mark = "  <-- RÉPONSE" if idx == ex.ans_seg else ""
        print(f"  [{idx:02d}] {line}{mark}")
    print(f"  Verdict={VERDICT_NAMES[ex.verdict]} | Réponse exacte={ex.answer_text!r} (octets {ex.ans_start}..{ex.ans_end})")
