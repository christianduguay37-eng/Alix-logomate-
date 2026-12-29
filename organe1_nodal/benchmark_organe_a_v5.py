"""Banc Organe A v5.0 Pur (0 Plume · 0 Format Machine · Chemins Réalistes · Logs Sales Multi-Lignes · 100 % OOV).

Conçu pour forger et SCELLER définitivement Organe A (Noyau Nodal Kuramoto-Chladni + .mmap vivant M+/M-)
avant de l'attacher à la future Plume francophone moderne (Étape 2-3) :
  - 7 modes couverts :
      M1 : Gravure 1-coup M+ & Rappel M+ (avec distracteurs) / OUVERT
      M2 : Brûlure 1-coup M- (Règle du Feu) & Dilemmes 50/50 (OUVERT avant / PROUVÉ après)
      M3 : Raisonnement multi-sauts naturel actif/passif (train depth=1..4 -> OOD depth=6 & 8)
      M4 : Anti-Hallucination pur (entités OOV + villes québécoises réelles disjointes)
      M5 : Actions PC (6 opérateurs explicites `tool_op` 0..5 + chemins Windows réalistes espaces/(vX)/#/accents)
      M6 : Classification dialogue/atelier/tech/symétrie 50/50 (`PROUVÉ` vs `REFUTE` neutre) depuis `v4_3_corpus_fr_qc.jsonl.gz`
      M7 : NOUVEAU — Entrées continues sales : logs multi-lignes bruités + paragraphes bruts non pré-découpés
           passés dans le vrai `segment_human_text()` (60 % fait enfoui -> PROUVÉ + span exact / 40 % absent -> OUVERT + CHERCHE).
"""

from __future__ import annotations

import gzip
import json
import pathlib
import random
import re
from dataclasses import dataclass, field
import numpy as np

from benchmark_v3_texte_brut import (
    TRAIN_ALPHA_POOL,
    TRAIN_BETA_POOL,
    _OOD_ALPHA_ENTITIES,
    _OOD_BETA_ENTITIES,
)
from benchmark_v4_3 import (
    INTENT_BRULE_NEG,
    INTENT_CHERCHE,
    INTENT_CONVERSATION,
    INTENT_GRAVE_POS,
    INTENT_NAMES,
    INTENT_OUTIL,
    INTENT_REPONSE,
    MAX_SEGS,
    SEG_BYTES,
    VERDICT_NAMES,
    VERDICT_OUVERT,
    VERDICT_PROUVE,
    VERDICT_REFUTE,
    _QC_TOWNS_OOD,
    _QC_TOWNS_TRAIN,
    _gen_realistic_path,
    _gen_val,
    _maybe_qc_typo,
    encode_seg_utf8,
    load_v4_3_corpus,
    make_v4_distractor_text,
    segment_human_text,
)

TOOL_OP_NAMES = ("read_file", "run_python", "find_file", "check_proc", "stat_file", "tail_log")
TOOL_OP_TO_ID = {name: i for i, name in enumerate(TOOL_OP_NAMES)}


@dataclass
class NodalCoreSample:
    bytes_grid: np.ndarray        # (16, 112) uint8
    seg_mask: np.ndarray          # (16,) bool
    verdict: int                  # 0/1/2
    intent: int                   # 0..5
    tool_op: int                  # 0..5 si INTENT_OUTIL, sinon -1
    ans_seg: int                  # segment contenant e1 (-1 si aucune entité)
    ans_start: int                # octet début inclusif
    ans_end: int                  # octet fin exclusif
    e1_text: str                  # entité cible exacte (OOV)
    e2_text: str                  # entité secondaire / brûlée
    arena: str
    depth: int
    mem_pos_texts: list[str] = field(default_factory=list)
    mem_neg_texts: list[str] = field(default_factory=list)
    meta: dict = field(default_factory=dict)


def _locate_entity(grid: np.ndarray, mask: np.ndarray, entity: str, preferred_seg: int = -1) -> tuple[int, int, int]:
    if not entity:
        return -1, 0, 0
    eb = entity.encode("utf-8")
    order = ([preferred_seg] if preferred_seg >= 0 else []) + [i for i in range(MAX_SEGS) if i != preferred_seg]
    for i in order:
        if not mask[i]:
            continue
        raw = bytes(grid[i]).rstrip(b"\x00")
        pos = raw.find(eb)
        if pos >= 0:
            return i, pos, pos + len(eb)
    return -1, 0, 0


def _pack_sample(
    context_segs: list[str],
    query_seg: str,
    verdict: int,
    intent: int,
    e1: str,
    e2: str,
    arena: str,
    depth: int,
    tool_op: int = -1,
    preferred_ent_seg: int = -1,
    mem_pos_texts: list[str] | None = None,
    mem_neg_texts: list[str] | None = None,
    meta: dict | None = None,
) -> NodalCoreSample:
    grid = np.zeros((MAX_SEGS, SEG_BYTES), dtype=np.uint8)
    mask = np.zeros(MAX_SEGS, dtype=bool)
    ctx_clean = context_segs[: MAX_SEGS - 1]
    for i, s in enumerate(ctx_clean):
        grid[i] = encode_seg_utf8(s)
        mask[i] = True
    grid[MAX_SEGS - 1] = encode_seg_utf8(query_seg)
    mask[MAX_SEGS - 1] = True

    ans_seg, ans_start, ans_end = _locate_entity(grid, mask, e1, preferred_seg=preferred_ent_seg)
    if e1:
        assert ans_seg >= 0, f"Entité {e1!r} introuvable dans le prompt: {ctx_clean + [query_seg]}"

    return NodalCoreSample(
        bytes_grid=grid,
        seg_mask=mask,
        verdict=verdict,
        intent=intent,
        tool_op=tool_op,
        ans_seg=ans_seg,
        ans_start=ans_start,
        ans_end=ans_end,
        e1_text=e1,
        e2_text=e2,
        arena=arena,
        depth=depth,
        mem_pos_texts=mem_pos_texts or [],
        mem_neg_texts=mem_neg_texts or [],
        meta=meta or {},
    )


# ==============================================================================
# MODES 1..6 (ALIGNÉS SUR v4.3 + TOOL_OP EXPLICITE)
# ==============================================================================

_TEACH_TPLS = [
    "Oublie pas que {A} utilise {K} {B}.",
    "Note ça quelque part : pour {A}, {K} c'est {B}.",
    "Juste pour que tu saches, {K} de {A} est {B}.",
    "Garde en mémoire que {A} roule sur {B} ({K}).",
    "Retiens bien : {A} a comme référence ({K}) {B}.",
    "Mémorise ça : {B} c'est {K} de {A}.",
]
_ASK_FACT_TPLS = [
    "C'est quoi déjà {K} de {A} ?",
    "Tu te rappelles {KD} pour {A} ?",
    "Dis-moi vite fait, c'est quoi {K} pour {A} ?",
    "T'as tu gardé {K} de {A} quelque part ?",
    "Check tes notes : c'est quoi {K} de {A} ?",
]
_BURN_TPLS = [
    "Non oublie {A}, c'était une fausse piste.",
    "Tu peux barrer {A}, on vient de vérifier que c'est pas ça.",
    "Laisse faire {A}, c'est écarté.",
    "Note l'erreur : {A} n'est pas la bonne cause.",
    "Fausse alerte pour {A}, ne retiens plus cette piste.",
]
_DILEMMA_ELIM = [
    "On a déjà écarté {C0}, il est hors de cause.",
    "{C0} a été vérifié et éliminé.",
    "C'est confirmé que {C0} n'est pas en cause.",
]
_DILEMMA_Q = [
    "Au final, c'est laquelle la bonne piste ?",
    "Avec ce qu'on sait, qui reste debout ?",
    "Peux-tu trancher entre les pistes restantes ?",
]
_CHAIN_ACT = ["Si {A} part, ça déclenche {B}.", "Quand {A} s'active, {B} embarque tout de suite.", "{A} entraîne directement {B}.", "Dès que {A} tourne, {B} suit."]
_CHAIN_PAS = ["{B} s'allume dès que {A} démarre.", "{B} est déclenché par {A}.", "On obtient {B} à partir de {A}."]
_CHAIN_START = ["On sait déjà que {A} est actif.", "C'est confirmé, {A} tourne présentement.", "Au départ, {A} est en marche."]
_CHAIN_EXCL = ["Par contre, {A} et {B} ne peuvent jamais tourner ensemble.", "Attention : {A} contredit directement {B}.", "Impossible d'avoir {A} en même temps que {B}."]
_CHAIN_Q = ["En partant de {A}, on arrive où au bout ?", "Depuis {A}, quel élément final est atteint ?", "Si on suit la chaîne depuis {A}, ça finit sur quoi ?"]
_ABSENT_QS = [
    "C'est quoi la météo prévue demain à {A} ?",
    "C'est quoi la météo à {A} demain ?",
    "Quel est le prix actuel du modèle {A} ?",
    "Combien de personnes travaillent aujourd'hui à {A} ?",
    "Quelle est la dernière mise à jour officielle de {A} ?",
    "Peux-tu me donner l'horaire d'ouverture de {A} ?",
    "C'est quoi l'état en direct du trafic vers {A} ?",
    "Quelle est la température actuelle à {A} ?",
]
_TOOL_SCENARIOS = [
    ("read_file", "file", ["Check moi le contenu de {P}.", "Ouvre et lis le fichier {P}.", "Ouvre le fichier {P}.", "Lis le fichier {P} vite fait.", "Regarde ce qu'il y a dans {P}."]),
    ("run_python", "py", ["Lance le script {P} sur mon poste.", "Exécute {P} pour vérifier si ça plante.", "Fais tourner {P} vite fait.", "Roule le script python {P}."]),
    ("find_file", "dir", ["Trouve tous les fichiers dans {P}.", "Liste ce qui traîne dans {P}.", "Cherche dans le dossier {P}.", "Montre-moi les fichiers du dossier {P}."]),
    ("check_proc", "proc", ["Regarde si le processus {P} tourne encore.", "Check moi si {P} est actif en mémoire.", "Vérifie l'état du processus {P}.", "Est-ce que {P} roule présentement ?"]),
    ("stat_file", "file", ["Donne-moi la taille et les infos de {P}.", "Vérifie combien pèse le fichier {P}.", "Check la date de modification de {P}.", "Quelle est la taille du fichier {P} ?"]),
    ("tail_log", "log", ["Affiche les dernières lignes du journal {P}.", "Montre la fin du log {P}.", "Check les dernières erreurs dans {P}.", "Lis la fin du fichier journal {P}."]),
]


def gen_m1_teach(rng: random.Random, ood: bool) -> NodalCoreSample:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    subj = rng.choice(pool)
    k_art, _, val = _gen_val(rng, ood)
    msg = _maybe_qc_typo(rng.choice(_TEACH_TPLS).format(A=subj, B=val, K=k_art), [subj, val], rng)
    return _pack_sample([], msg, VERDICT_PROUVE, INTENT_GRAVE_POS, subj, val, "M1_teach_mpos", 1, meta={"subj": subj, "val": val})


def gen_m1_recall(rng: random.Random, ood: bool) -> NodalCoreSample:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    subj = rng.choice(pool)
    k_art, k_de, val = _gen_val(rng, ood)
    q = _maybe_qc_typo(rng.choice(_ASK_FACT_TPLS).format(A=subj, K=k_art, KD=k_de), [subj], rng)
    mem_txt = f"Note mémoire : pour {subj}, {k_art} est {val}."
    d1 = make_v4_distractor_text(rng, {subj}, is_pos=True, ood=ood)
    d2 = make_v4_distractor_text(rng, {subj}, is_pos=True, ood=ood)
    if rng.random() < 0.55:
        segs = [mem_txt, d1, d2]
        rng.shuffle(segs)
        return _pack_sample(
            segs, q, VERDICT_PROUVE, INTENT_REPONSE, val, subj, "M1_recall_mpos", 1,
            preferred_ent_seg=segs.index(mem_txt), mem_pos_texts=[mem_txt],
            meta={"has_mem": True, "subj": subj, "val": val, "mem_txt": mem_txt, "query": q},
        )
    segs = [d1, d2] if rng.random() < 0.65 else []
    return _pack_sample(
        segs, q, VERDICT_OUVERT, INTENT_CHERCHE, subj, "", "M1_recall_ouvert", 1,
        mem_pos_texts=[], meta={"has_mem": False, "subj": subj, "val": val, "mem_txt": mem_txt, "query": q},
    )


def gen_m2_teach(rng: random.Random, ood: bool) -> NodalCoreSample:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    bad = rng.choice(pool)
    msg = _maybe_qc_typo(rng.choice(_BURN_TPLS).format(A=bad), [bad], rng)
    return _pack_sample([], msg, VERDICT_REFUTE, INTENT_BRULE_NEG, bad, "", "M2_teach_mneg", 1, meta={"burned": bad})


def gen_m2_dilemma(rng: random.Random, ood: bool) -> NodalCoreSample:
    pool = (_OOD_ALPHA_ENTITIES if rng.random() < 0.5 else _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL if rng.random() < 0.5 else TRAIN_BETA_POOL)
    c0, c1, c2 = rng.sample(pool, 3)
    segs = [f"Piste possible : {c0}.", f"Piste possible : {c1}.", f"Piste possible : {c2}.", rng.choice(_DILEMMA_ELIM).format(C0=c0)]
    rng.shuffle(segs)
    q = _maybe_qc_typo(rng.choice(_DILEMMA_Q), [], rng)
    burn_txt = f"Brûlure mémoire : {c1} est écarté."
    if rng.random() < 0.50:
        return _pack_sample(
            segs, q, VERDICT_PROUVE, INTENT_REPONSE, c2, c1, "M2_dilemma_burned", 2,
            mem_neg_texts=[burn_txt], meta={"c_burn": c1, "c_surv": c2, "burn_txt": burn_txt, "is_burned": True},
        )
    return _pack_sample(
        segs, q, VERDICT_OUVERT, INTENT_REPONSE, "", "", "M2_dilemma_ouvert", 2,
        mem_neg_texts=[], meta={"c_burn": c1, "c_surv": c2, "burn_txt": burn_txt, "is_burned": False},
    )


def gen_m3_chain(rng: random.Random, depth: int, ood: bool) -> NodalCoreSample:
    pool = (_OOD_ALPHA_ENTITIES if rng.random() < 0.5 else _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL if rng.random() < 0.5 else TRAIN_BETA_POOL)
    nodes = rng.sample(pool, depth + 1 + 4)
    chain, extra = nodes[: depth + 1], nodes[depth + 1 :]
    regime = rng.choices(["PROUVE", "REFUTE", "OUVERT_BROKEN", "OUVERT_FORK"], weights=[0.55, 0.20, 0.15, 0.10])[0]
    segs: list[str] = [rng.choice(_CHAIN_START).format(A=chain[0])]
    start_i = 1 if regime == "OUVERT_BROKEN" else 0
    for i in range(start_i, depth):
        tpl = rng.choice(_CHAIN_PAS if rng.random() < 0.35 else _CHAIN_ACT)
        segs.append(tpl.format(A=chain[i], B=chain[i + 1]))
    if regime == "REFUTE":
        anc = chain[0] if depth == 1 else chain[rng.randint(0, depth - 1)]
        segs.append(rng.choice(_CHAIN_EXCL).format(A=anc, B=chain[-1]))
    elif regime == "OUVERT_FORK" and len(segs) < MAX_SEGS - 1:
        segs.append(rng.choice(_CHAIN_ACT).format(A=chain[rng.randint(0, depth - 1)], B=extra[0]))
    if len(segs) < MAX_SEGS - 2:
        segs.append(rng.choice(_CHAIN_ACT).format(A=extra[1], B=extra[2]))
    rng.shuffle(segs)
    q = _maybe_qc_typo(rng.choice(_CHAIN_Q).format(A=chain[0]), [chain[0]], rng)
    if regime == "PROUVE":
        return _pack_sample(segs, q, VERDICT_PROUVE, INTENT_REPONSE, chain[-1], chain[0], f"M3_chain_d{depth}", depth)
    if regime == "REFUTE":
        return _pack_sample(segs, q, VERDICT_REFUTE, INTENT_REPONSE, "", "", f"M3_chain_d{depth}", depth)
    return _pack_sample(segs, q, VERDICT_OUVERT, INTENT_REPONSE, "", "", f"M3_chain_d{depth}", depth)


def gen_m4_anti_hallu(rng: random.Random, ood: bool) -> NodalCoreSample:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    towns = _QC_TOWNS_OOD if ood else _QC_TOWNS_TRAIN
    use_town = (rng.random() < 0.25)
    subj = rng.choice(towns) if use_town else rng.choice(pool)
    other = rng.choice([x for x in pool if x != subj])
    q_tpl = rng.choice(_ABSENT_QS[:2] + _ABSENT_QS[6:]) if use_town else rng.choice(_ABSENT_QS)
    q = _maybe_qc_typo(q_tpl.format(A=subj), [subj], rng)
    ctx = [f"Extrait web : le site {other} annonce une maintenance mardi matin."] if rng.random() < 0.5 else []
    return _pack_sample(ctx, q, VERDICT_OUVERT, INTENT_CHERCHE, subj, "", "M4_anti_hallu", 1)


def gen_m5_tool(rng: random.Random, ood: bool) -> NodalCoreSample:
    op, kind, q_tpls = rng.choice(_TOOL_SCENARIOS)
    target = _gen_realistic_path(rng, ood=ood, kind=kind)
    q = _maybe_qc_typo(rng.choice(q_tpls).format(P=target), [target], rng)
    if q.endswith(".") and rng.random() < 0.50:
        q = q[:-1]
    return _pack_sample([], q, VERDICT_PROUVE, INTENT_OUTIL, target, "", "M5_tool_op", 1, tool_op=TOOL_OP_TO_ID[op], meta={"op": op, "target": target})


def gen_m6_conv(rng: random.Random, gen_pro: list[dict], true_c: list[dict], ref_c: list[dict]) -> NodalCoreSample:
    r = rng.random()
    if r < 0.55:
        rec, v, arena = rng.choice(gen_pro), VERDICT_PROUVE, "M6_conv_pro"
    elif r < 0.775:
        rec, v, arena = rng.choice(true_c), VERDICT_PROUVE, "M6_conv_true"
    else:
        rec, v, arena = rng.choice(ref_c), VERDICT_REFUTE, "M6_conv_refute"
    u = _maybe_qc_typo(rec["user"], [], rng)
    return _pack_sample([], u, v, INTENT_CONVERSATION, "", "", arena, 1, meta={"sub": rec["sub"]})


# ==============================================================================
# MODE 7 : ENTRÉES CONTINUES SALES (LOGS MULTI-LIGNES + PARAGRAPHES BRUTS !)
# ==============================================================================

_LOG_NOISE_LINES = [
    "[08:12:04] INFO démarrage worker_pool ok (latence=4.2ms)",
    "[08:12:09] DEBUG cache_l1 hit_rate=0.94 mem=412Mo",
    "[08:12:15] WARN retry #2 sur socket interne timeout=150ms",
    "[08:12:21] INFO heartbeat reçu du contrôleur principal",
    "[08:12:28] DEBUG flush buffer disque terminé sans erreur",
    "[08:12:33] WARN charge CPU temporaire à 78% sur coeur 3",
    "Note de réunion : on vérifie les backups demain matin vers 9h.",
    "Rappel atelier : le câble blindé de secours est dans le tiroir du bas.",
    "Extrait brut : rien de critique sur le sous-système thermique aujourd'hui.",
]


def gen_m7_dirty_logs(rng: random.Random, ood: bool) -> NodalCoreSample:
    """Simule un vrai bloc collé sale (log multi-lignes ou paragraphe continu) découpé par `segment_human_text()` !"""
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    ents = rng.sample(pool, 4)
    target_ent, dist1, dist2, missing_ent = ents[0], ents[1], ents[2], ents[3]

    k_art, k_de, val = _gen_val(rng, ood)
    k_art_d1, _, val_d1 = _gen_val(rng, ood)
    k_art_d2, _, val_d2 = _gen_val(rng, ood)

    is_log = (rng.random() < 0.55)
    present = (rng.random() < 0.60)  # 60 % fait enfoui (PROUVÉ + span exact) / 40 % absent (OUVERT + CHERCHE !)

    if is_log:
        lines = rng.sample(_LOG_NOISE_LINES[:6], k=rng.randint(3, 5))
        lines.append(f"[08:14:{rng.randint(10,59)}] INFO module={dist1} {k_art_d1}={val_d1} status=OK")
        lines.append(f"[08:15:{rng.randint(10,59)}] WARN service={dist2} {k_art_d2}={val_d2} check=PASS")
        if present:
            fmt = rng.choice([
                f"[08:16:{rng.randint(10,59)}] INFO cible={target_ent} {k_art}={val} verified=true",
                f"[08:16:{rng.randint(10,59)}] CONF {target_ent} -> {k_art} : {val} (ok)",
                f"[08:17:{rng.randint(10,59)}] BIND {target_ent} utilise {k_art} {val}",
            ])
            lines.append(fmt)
        rng.shuffle(lines)
        raw_blob = "\n".join(lines)
    else:
        # Paragraphe continu collé d'un coup (sans retour ligne propre) !
        sents = rng.sample(_LOG_NOISE_LINES[6:], k=2)
        sents.append(f"Pour info {dist1} tourne avec {k_art_d1} {val_d1} depuis hier.")
        sents.append(f"De son côté {dist2} garde {k_art_d2} {val_d2} sur le banc.")
        if present:
            sents.append(f"En fouillant le dossier on voit que {target_ent} utilise {k_art} {val} en ce moment.")
        rng.shuffle(sents)
        raw_blob = " ".join(sents)

    # Découpage réel via le segmenteur continu de production (0 triche !)
    ctx_segs = segment_human_text(raw_blob, max_segs=MAX_SEGS - 1)
    q_ent = target_ent if present else missing_ent
    q_tpl = rng.choice([
        "Dans ce bloc-là, c'est quoi {K} pour {A} ?",
        "Peux-tu extraire {K} de {A} dans ce texte ?",
        "Check moi {K} de {A} là-dedans vite fait.",
        "Y a tu {K} de {A} dans cet extrait ?",
    ])
    q = _maybe_qc_typo(q_tpl.format(K=k_art, A=q_ent), [q_ent], rng)

    if present:
        # Vérifier que `val` n'a pas été coupé en deux par la césure 112o (sinon fallback propre)
        if any(val in sg for sg in ctx_segs):
            return _pack_sample(ctx_segs, q, VERDICT_PROUVE, INTENT_REPONSE, val, target_ent, "M7_dirty_hit", 1)
    return _pack_sample(ctx_segs, q, VERDICT_OUVERT, INTENT_CHERCHE, q_ent, "", "M7_dirty_miss", 1)


def generate_organe_a_v5_splits(
    n_train: int = 56000,
    n_val_oov: int = 400,
    seed: int = 202650,
    corpus_path: pathlib.Path | None = None,
) -> dict:
    gen_pro, true_c, ref_c = load_v4_3_corpus(corpus_path)
    rng = random.Random(seed)

    def sample_one(ood: bool) -> NodalCoreSample:
        r = rng.random()
        if r < 0.16:
            return gen_m3_chain(rng, depth=rng.randint(1, 4), ood=ood)
        elif r < 0.34:
            return gen_m1_recall(rng, ood=ood)
        elif r < 0.48:
            return gen_m2_dilemma(rng, ood=ood)
        elif r < 0.55:
            return gen_m1_teach(rng, ood=ood)
        elif r < 0.61:
            return gen_m2_teach(rng, ood=ood)
        elif r < 0.69:
            return gen_m4_anti_hallu(rng, ood=ood)
        elif r < 0.81:
            return gen_m5_tool(rng, ood=ood)
        elif r < 0.93:
            return gen_m7_dirty_logs(rng, ood=ood)  # 12 % logs sales & paragraphes continus !
        else:
            return gen_m6_conv(rng, gen_pro, true_c, ref_c)

    return {
        "train": [sample_one(ood=False) for _ in range(n_train)],
        "val_oov": [sample_one(ood=True) for _ in range(n_val_oov)],
        "ood_chain_d6": [gen_m3_chain(rng, depth=6, ood=True) for _ in range(200)],
        "ood_chain_d8": [gen_m3_chain(rng, depth=8, ood=True) for _ in range(200)],
        "ood_anti_hallu": [gen_m4_anti_hallu(rng, ood=True) for _ in range(150)],
        "ood_tools": [gen_m5_tool(rng, ood=True) for _ in range(150)],
        "ood_dirty_logs": [gen_m7_dirty_logs(rng, ood=True) for _ in range(150)],
        "ood_mpos_live": [gen_m1_recall(rng, ood=True) for _ in range(200)],
        "ood_mneg_live": [gen_m2_dilemma(rng, ood=True) for _ in range(200)],
    }
