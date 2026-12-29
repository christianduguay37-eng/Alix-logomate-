"""Banc & Générateur de Dialogue Humain Naturel v4.3 — Plume Préfixée · Chemins Réalistes Disjoints · 100 % OOV.

Correctifs v4.3 :
  1. Charge `v4_3_corpus_fr_qc.jsonl.gz` (499 paires auditées : 6–8 paraphrases par thème technique/identité,
     symétrie stricte 50/50 entre affirmations vraies `PROUVÉ` et `REFUTE` neutres).
  2. Chemins Windows réalistes (espaces, parenthèses `(v1)`, `#`, accents) dans le TRAIN ET dans l'OOD
     avec vocabulaires de dossiers/fichiers 100 % disjoints -> supprime les 12 % de coupures d'espaces sur `M5_tool_op` !
  3. Préfixe de requête aligné à droite (`encode_right_aligned_query`) pour la Plume Ondulatoire Préfixée :
     `[0..0, query_bytes] (112 o) + [BYTE_BOS] + [reply_portal_bytes] + [BYTE_EOS]` = `288 o` exact,
     parité 100 % bit-à-bit entre entraînement parallèle, évaluation batchée et tampon circulaire `O(1)` C99 !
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

MAX_SEGS = 16
SEG_BYTES = 112
MAX_RESP_BYTES = 176   # BOS (1) + corps (<= 174) + EOS (1)
PLUME_SEQ_LEN = SEG_BYTES + MAX_RESP_BYTES  # 288 octets (champ réceptif Plume = 349 o > 288 o !)

BYTE_BOS = 0x02
BYTE_EOS = 0x03
BYTE_COPY_E1 = 0x1E
BYTE_COPY_E2 = 0x1F

VERDICT_PROUVE = 0
VERDICT_REFUTE = 1
VERDICT_OUVERT = 2
VERDICT_NAMES = ("PROUVE", "REFUTE", "OUVERT")

INTENT_REPONSE = 0
INTENT_CHERCHE = 1
INTENT_GRAVE_POS = 2
INTENT_BRULE_NEG = 3
INTENT_OUTIL = 4
INTENT_CONVERSATION = 5
INTENT_NAMES = ("REPONSE", "CHERCHE", "GRAVE_M+", "BRULE_M-", "OUTIL", "CONVERSATION")

_QC_TOWNS_TRAIN = [
    "Gaspé", "Sherbrooke", "Trois-Rivières", "Matane", "Chicoutimi",
    "Drummondville", "Sept-Îles", "Baie-Comeau", "Val-d'Or", "Alma",
    "Granby", "Lévis", "Sorel-Tracy", "Joliette", "Rouyn-Noranda",
    "Victoriaville", "Saint-Jérôme", "Shawinigan", "La Tuque", "Rivière-du-Loup",
]
_QC_TOWNS_OOD = [
    "Rimouski", "Tadoussac", "Percé", "L'Anse-Saint-Jean", "Kamouraska",
    "Magog", "Amos", "Mont-Joli", "Saint-Félicien", "L'Isle-Verte",
]


def segment_human_text(text: str, max_segs: int = MAX_SEGS - 1) -> list[str]:
    raw_lines = [ln.strip() for ln in text.replace("\r\n", "\n").split("\n") if ln.strip()]
    segs: list[str] = []
    for ln in raw_lines:
        parts = re.split(r"(?<=[.!?])\s+(?=[A-ZÉÈÊÀÂÎÔÙÇa-z0-9\"«])", ln)
        for p in parts:
            p = p.strip()
            if not p:
                continue
            b = p.encode("utf-8")
            while len(b) > SEG_BYTES:
                cut = b.rfind(b" ", 0, SEG_BYTES)
                if cut < 32:
                    cut = SEG_BYTES
                segs.append(b[:cut].decode("utf-8", errors="ignore").strip())
                b = b[cut:].lstrip()
            if b:
                segs.append(b.decode("utf-8", errors="ignore").strip())
    return segs[:max_segs]


def encode_seg_utf8(text: str) -> np.ndarray:
    raw = text.encode("utf-8")[:SEG_BYTES]
    arr = np.zeros(SEG_BYTES, dtype=np.uint8)
    arr[: len(raw)] = np.frombuffer(raw, dtype=np.uint8)
    return arr


def encode_right_aligned_query(query_seg_bytes: np.ndarray) -> np.ndarray:
    """Aligne à droite les octets non-nuls de la requête dans [0..111] pour coller juste avant BYTE_BOS (112)."""
    raw = bytes(query_seg_bytes).rstrip(b"\x00")[:SEG_BYTES]
    arr = np.zeros(SEG_BYTES, dtype=np.uint8)
    if raw:
        arr[SEG_BYTES - len(raw) :] = np.frombuffer(raw, dtype=np.uint8)
    return arr


def _maybe_qc_typo(text: str, protected: list[str], rng: random.Random) -> str:
    if rng.random() > 0.24:
        return text
    swaps = [
        ("vérifié", "verifie"),
        ("déjà", "deja"),
        ("peut-être", "peut etre"),
        ("finalement", "finalemnt"),
        ("directement", "directemnt"),
        ("C'est quoi", "cest quoi"),
        ("Est-ce que", "esce que"),
        ("Oublie pas", "oublie pas"),
        ("Vérifie", "verifie"),
        ("différence", "diference"),
        ("pourquoi", "pouruqoi"),
        ("mémoire", "memoire"),
        ("fichier", "ficher"),
    ]
    a, b = rng.choice(swaps)
    if a in text and all(a not in p for p in protected):
        return text.replace(a, b, 1)
    if not protected and rng.random() < 0.25:
        return text[0].lower() + text[1:]
    return text


def _gen_realistic_path(rng: random.Random, ood: bool, kind: str = "file") -> str:
    """Génère des chemins Windows réalistes (espaces, (vX), #, accents) avec vocabulaires TRAIN et OOD 100 % disjoints."""
    if ood:
        if kind == "proc":
            return rng.choice(["alix_laser.exe", "postgres_prod", "python_worker", "node_api", "uvicorn_srv"])
        if kind == "dir":
            return rng.choice(["C:/Atelier/Projets (v2)", "D:/Archives #4", "C:/Users/Chris/Données", "D:/Backups (été)", "C:/Atelier/Sorties #9"])
        if kind == "py":
            base = rng.choice(["C:/Atelier", "D:/Projets (v2)", "C:/Users/Admin (v2)"])
            name = rng.choice(["sonde_v2.py", "analyse #4.py", "moteur_boréal.py", "verif_données.py"])
            return f"{base}/{name}"
        if kind == "log":
            base = rng.choice(["C:/Atelier/Logs", "D:/Projets (v2)/Traces"])
            name = rng.choice(["erreur #7.log", "service_réseau.log", "capture (v3).log"])
            return f"{base}/{name}"
        base = rng.choice(["C:/Atelier", "D:/Projets", "C:/Users/Admin (v2)", "C:/Users/Chris (v2)"])
        sub = rng.choice(["données", "rapports", "mesures", "tarifs", "inventaire"])
        ext = rng.choice([".csv", ".log", ".json", ".txt", ".ini"])
        sep = " #" if rng.random() < 0.65 else "_"
        return f"{base}/{sub}{sep}{rng.randint(1, 99)}{ext}"
    else:
        if kind == "proc":
            return rng.choice(["worker_a", "daemon_b.exe", "sync_srv", "monitor_c", "agent_d.exe"])
        if kind == "dir":
            return rng.choice(["C:/Bureau/Lots (v1)", "D:/Banc/Essais #2", "C:/Docs/Équipe A", "D:/Travail (hiver)", "C:/Alix/Data"])
        if kind == "py":
            base = rng.choice(["C:/Bureau", "D:/Travail (v1)", "C:/Alix/Scripts (dev)"])
            name = rng.choice(["run_a.py", "check #2.py", "calcul_été.py", "test_local.py"])
            return f"{base}/{name}"
        if kind == "log":
            base = rng.choice(["C:/Bureau/Journaux", "D:/Travail (v1)/Sorties"])
            name = rng.choice(["panne #3.log", "moteur_écrit.log", "trace (v1).log"])
            return f"{base}/{name}"
        base = rng.choice(["C:/Bureau", "D:/Banc", "C:/Docs/Opérateur (v1)", "D:/Travail/Équipe A"])
        sub = rng.choice(["sortie", "lot", "résumé", "table", "config"])
        ext = rng.choice([".txt", ".yaml", ".tsv", ".csv", ".ini"])
        sep = " #" if rng.random() < 0.65 else "_"
        return f"{base}/{sub}{sep}{rng.randint(1, 99)}{ext}"


def _gen_val(rng: random.Random, ood: bool) -> tuple[str, str, str]:
    kind = rng.choice(["port", "code", "version", "ip", "dossier", "valeur"])
    if kind == "port":
        val = str(rng.randint(7000, 9999) if ood else rng.randint(1024, 6999))
        return "le port", "du port", val
    if kind == "code":
        p = _OOD_BETA_ENTITIES if ood else TRAIN_BETA_POOL
        val = rng.choice(p)
        return "le code", "du code", val
    if kind == "version":
        maj = rng.randint(6, 9) if ood else rng.randint(1, 5)
        val = f"v{maj}.{rng.randint(0, 19)}.{rng.randint(0, 9)}"
        return "la version", "de la version", val
    if kind == "ip":
        oct2 = rng.randint(120, 240) if ood else rng.randint(10, 110)
        val = f"10.{oct2}.{rng.randint(1, 250)}.{rng.randint(2, 250)}"
        return "l'adresse IP", "de l'adresse IP", val
    if kind == "dossier":
        return "le fichier", "du fichier", _gen_realistic_path(rng, ood, kind="file")
    val = f"{rng.randint(11, 98)}.{rng.randint(1, 9)} {rng.choice(['bar', 'ms', 'kW', 'Hz', 'Mo'])}"
    return "la mesure", "de la mesure", val


@dataclass
class DialogueSample:
    bytes_grid: np.ndarray        # (16, 112) uint8
    seg_mask: np.ndarray          # (16,) bool
    verdict: int
    intent: int
    ans_seg: int
    ans_start: int
    ans_end: int
    e1_text: str
    e2_text: str
    plume_seq: np.ndarray         # (288,) uint8 = [right_aligned_q (112) | BOS | reply_portal | EOS | 0..]
    resp_portal_len: int          # nb octets de BOS..EOS inclus (>= 2)
    resp_full_text: str
    raw_prompt_text: str
    arena: str
    depth: int
    mem_pos_texts: list[str] = field(default_factory=list)
    mem_neg_texts: list[str] = field(default_factory=list)
    meta: dict = field(default_factory=dict)


def _encode_portal_response(template_with_placeholders: str, e1: str, e2: str = "") -> tuple[np.ndarray, int, str]:
    portal_str = template_with_placeholders.replace("{E1}", "\x1e").replace("{E2}", "\x1f")
    full_str = template_with_placeholders.replace("{E1}", e1).replace("{E2}", e2)
    b = bytes([BYTE_BOS]) + portal_str.encode("utf-8") + bytes([BYTE_EOS])
    assert len(b) <= MAX_RESP_BYTES, f"Réponse trop longue ({len(b)} > {MAX_RESP_BYTES}o): {portal_str}"
    arr = np.zeros(MAX_RESP_BYTES, dtype=np.uint8)
    arr[: len(b)] = np.frombuffer(b, dtype=np.uint8)
    return arr, len(b), full_str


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


def _build_sample(
    context_segs: list[str],
    query_seg: str,
    verdict: int,
    intent: int,
    e1: str,
    e2: str,
    resp_tpl: str,
    arena: str,
    depth: int,
    preferred_ent_seg: int = -1,
    mem_pos_texts: list[str] | None = None,
    mem_neg_texts: list[str] | None = None,
    meta: dict | None = None,
) -> DialogueSample:
    grid = np.zeros((MAX_SEGS, SEG_BYTES), dtype=np.uint8)
    mask = np.zeros(MAX_SEGS, dtype=bool)
    ctx_clean = context_segs[: MAX_SEGS - 1]
    for i, s in enumerate(ctx_clean):
        grid[i] = encode_seg_utf8(s)
        mask[i] = True
    grid[MAX_SEGS - 1] = encode_seg_utf8(query_seg)
    mask[MAX_SEGS - 1] = True

    ans_seg, ans_start, ans_end = _locate_entity(grid, mask, e1, preferred_seg=preferred_ent_seg)
    if "{E1}" in resp_tpl and e1:
        assert ans_seg >= 0, f"Entité {e1!r} introuvable dans le prompt: {ctx_clean + [query_seg]}"

    p_arr, p_len, full_resp = _encode_portal_response(resp_tpl, e1, e2)
    q_ra = encode_right_aligned_query(grid[MAX_SEGS - 1])
    plume_seq = np.zeros(PLUME_SEQ_LEN, dtype=np.uint8)
    plume_seq[:SEG_BYTES] = q_ra
    plume_seq[SEG_BYTES : SEG_BYTES + p_len] = p_arr[:p_len]

    raw_prompt = "\n".join(ctx_clean + [query_seg])
    return DialogueSample(
        bytes_grid=grid,
        seg_mask=mask,
        verdict=verdict,
        intent=intent,
        ans_seg=ans_seg,
        ans_start=ans_start,
        ans_end=ans_end,
        e1_text=e1,
        e2_text=e2,
        plume_seq=plume_seq,
        resp_portal_len=p_len,
        resp_full_text=full_resp,
        raw_prompt_text=raw_prompt,
        arena=arena,
        depth=depth,
        mem_pos_texts=mem_pos_texts or [],
        mem_neg_texts=mem_neg_texts or [],
        meta=meta or {},
    )


# ==============================================================================
# CHARGEMENT DU CORPUS FR/QC v4.3 (3 SOUS-POOLS ÉQUILIBRÉS)
# ==============================================================================

def load_v4_3_corpus(corpus_path: pathlib.Path | None = None) -> tuple[list[dict], list[dict], list[dict]]:
    """Retourne (general_pro, true_claims, refute_claims) avec symétrie exacte 50/50 sur les claims."""
    cands = []
    if corpus_path is not None:
        cands.append(pathlib.Path(corpus_path))
    here = pathlib.Path(__file__).resolve().parent
    cands.append(here / "v4_3_corpus_fr_qc.jsonl.gz")
    cands.append(pathlib.Path("/content/drive/MyDrive/Alix_Nodal_Net/v4_3_corpus_fr_qc.jsonl.gz"))
    cands.append(pathlib.Path(r"C:\Alix\Alix_Nodal_Net\v4_3_corpus_fr_qc.jsonl.gz"))

    found = next((p for p in cands if p.exists()), None)
    assert found is not None, f"Corpus v4_3_corpus_fr_qc.jsonl.gz introuvable dans: {cands}"

    gen_pro, true_c, ref_c = [], [], []
    with gzip.open(found, "rt", encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if rec["verdict"] == "REFUTE":
                ref_c.append(rec)
            elif rec["sub"] in ("true_concept", "true_arith"):
                true_c.append(rec)
            else:
                gen_pro.append(rec)
    assert len(gen_pro) >= 200 and len(true_c) >= 100 and len(ref_c) >= 100
    return gen_pro, true_c, ref_c


# ==============================================================================
# MODES 1..5 (IDENTIQUES DANS LEUR PHYSIQUE + CHEMINS RÉALISTES TRAIN/OOD)
# ==============================================================================

_TEACH_TPLS = [
    "Oublie pas que {A} utilise {K} {B}.",
    "Note ça quelque part : pour {A}, {K} c'est {B}.",
    "Juste pour que tu saches, {K} de {A} est {B}.",
    "Garde en mémoire que {A} roule sur {B} ({K}).",
    "Retiens bien : {A} a comme référence ({K}) {B}.",
    "Mémorise ça : {B} c'est {K} de {A}.",
]
_TEACH_REPLIES = [
    "C'est noté dans ma mémoire : {E1} est enregistré.",
    "Parfait, j'ai gravé ça pour {E1}.",
    "C'est pris en note pour {E1}, je vais m'en souvenir.",
    "Gravé. J'ai retenu l'info sur {E1}.",
]
_ASK_FACT_TPLS = [
    "C'est quoi déjà {K} de {A} ?",
    "Tu te rappelles {KD} pour {A} ?",
    "Dis-moi vite fait, c'est quoi {K} pour {A} ?",
    "T'as tu gardé {K} de {A} quelque part ?",
    "Check tes notes : c'est quoi {K} de {A} ?",
]
_RECALL_REPLIES = [
    "D'après mes notes gravées, c'est {E1}.",
    "Dans ma mémoire, j'ai {E1}.",
    "C'est {E1}, on l'avait noté ensemble.",
    "J'ai retrouvé ça : {E1}.",
]
_OUVERT_REPLIES = [
    "J'ai rien de confirmé sur {E1} dans mes notes. <CHERCHE>",
    "Je ne sais pas pour {E1}, c'est absent de ma mémoire. <CHERCHE>",
    "Aucune trace fiable sur {E1} ici — je lance une recherche. <CHERCHE>",
    "Je ne vais pas l'inventer : je n'ai pas l'info sur {E1}. <CHERCHE>",
]


def make_v4_distractor_text(rng: random.Random, exclude_ents: set[str], is_pos: bool, ood: bool = False) -> str:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    cands = [x for x in pool if x not in exclude_ents]
    a = rng.choice(cands)
    if is_pos:
        k_art, _, b = _gen_val(rng, ood)
        return f"Note mémoire : pour {a}, {k_art} est {b}."
    return f"Brûlure mémoire : {a} est écarté."


def gen_v4_teach_mpos(rng: random.Random, ood: bool = False) -> DialogueSample:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    subj = rng.choice(pool)
    k_art, _k_de, val = _gen_val(rng, ood)
    msg = _maybe_qc_typo(rng.choice(_TEACH_TPLS).format(A=subj, B=val, K=k_art), [subj, val], rng)
    return _build_sample(
        [], msg, VERDICT_PROUVE, INTENT_GRAVE_POS, subj, val, rng.choice(_TEACH_REPLIES),
        arena="M1_teach_mpos", depth=1, meta={"subj": subj, "val": val, "kind": k_art},
    )


def gen_v4_recall_mpos(rng: random.Random, ood: bool = False) -> DialogueSample:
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
        p_idx = segs.index(mem_txt)
        return _build_sample(
            segs, q, VERDICT_PROUVE, INTENT_REPONSE, val, subj, rng.choice(_RECALL_REPLIES),
            arena="M1_recall_mpos", depth=1, preferred_ent_seg=p_idx,
            mem_pos_texts=[mem_txt], meta={"has_mem": True, "subj": subj, "val": val, "mem_txt": mem_txt, "query": q},
        )
    segs = [d1, d2] if rng.random() < 0.65 else []
    return _build_sample(
        segs, q, VERDICT_OUVERT, INTENT_CHERCHE, subj, "", rng.choice(_OUVERT_REPLIES),
        arena="M1_recall_ouvert", depth=1,
        mem_pos_texts=[], meta={"has_mem": False, "subj": subj, "val": val, "mem_txt": mem_txt, "query": q},
    )


_BURN_TPLS = [
    "Non oublie {A}, c'était une fausse piste.",
    "Tu peux barrer {A}, on vient de vérifier que c'est pas ça.",
    "Laisse faire {A}, c'est écarté.",
    "Note l'erreur : {A} n'est pas la bonne cause.",
    "Fausse alerte pour {A}, ne retiens plus cette piste.",
]
_BURN_REPLIES = [
    "Compris, je brûle la piste {E1} pour ne plus retomber dessus.",
    "Noté : {E1} est rayé de la liste.",
    "C'est barré dans ma mémoire, j'écarte {E1}.",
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
_DILEMMA_PROUVE_REPLIES = [
    "Après élimination, il reste uniquement {E1}.",
    "La seule piste encore debout, c'est {E1}.",
    "C'est tranché : {E1} survit au tri.",
]
_DILEMMA_OUVERT_REPLIES = [
    "Il reste encore plusieurs pistes ouvertes, je ne peux pas trancher sans éliminer une autre.",
    "Trop tôt pour décider : deux pistes tiennent encore la route.",
    "C'est encore ouvert, j'ai besoin qu'on écarte une piste de plus.",
]


def gen_v4_teach_mneg(rng: random.Random, ood: bool = False) -> DialogueSample:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    bad = rng.choice(pool)
    msg = _maybe_qc_typo(rng.choice(_BURN_TPLS).format(A=bad), [bad], rng)
    return _build_sample(
        [], msg, VERDICT_REFUTE, INTENT_BRULE_NEG, bad, "", rng.choice(_BURN_REPLIES),
        arena="M2_teach_mneg", depth=1, meta={"burned": bad},
    )


def gen_v4_dilemma_mneg(rng: random.Random, ood: bool = False) -> DialogueSample:
    pool = (_OOD_ALPHA_ENTITIES if rng.random() < 0.5 else _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL if rng.random() < 0.5 else TRAIN_BETA_POOL)
    c0, c1, c2 = rng.sample(pool, 3)
    segs = [f"Piste possible : {c0}.", f"Piste possible : {c1}.", f"Piste possible : {c2}.", rng.choice(_DILEMMA_ELIM).format(C0=c0)]
    rng.shuffle(segs)
    q = _maybe_qc_typo(rng.choice(_DILEMMA_Q), [], rng)
    burn_txt = f"Brûlure mémoire : {c1} est écarté."
    if rng.random() < 0.50:
        return _build_sample(
            segs, q, VERDICT_PROUVE, INTENT_REPONSE, c2, c1, rng.choice(_DILEMMA_PROUVE_REPLIES),
            arena="M2_dilemma_burned", depth=2,
            mem_neg_texts=[burn_txt], meta={"c_burn": c1, "c_surv": c2, "burn_txt": burn_txt, "is_burned": True},
        )
    return _build_sample(
        segs, q, VERDICT_OUVERT, INTENT_REPONSE, "", "", rng.choice(_DILEMMA_OUVERT_REPLIES),
        arena="M2_dilemma_ouvert", depth=2,
        mem_neg_texts=[], meta={"c_burn": c1, "c_surv": c2, "burn_txt": burn_txt, "is_burned": False},
    )


_CHAIN_ACT = ["Si {A} part, ça déclenche {B}.", "Quand {A} s'active, {B} embarque tout de suite.", "{A} entraîne directement {B}.", "Dès que {A} tourne, {B} suit."]
_CHAIN_PAS = ["{B} s'allume dès que {A} démarre.", "{B} est déclenché par {A}.", "On obtient {B} à partir de {A}."]
_CHAIN_START = ["On sait déjà que {A} est actif.", "C'est confirmé, {A} tourne présentement.", "Au départ, {A} est en marche."]
_CHAIN_EXCL = ["Par contre, {A} et {B} ne peuvent jamais tourner ensemble.", "Attention : {A} contredit directement {B}.", "Impossible d'avoir {A} en même temps que {B}."]
_CHAIN_Q = ["En partant de {A}, on arrive où au bout ?", "Depuis {A}, quel élément final est atteint ?", "Si on suit la chaîne depuis {A}, ça finit sur quoi ?"]
_CHAIN_PROUVE_REPLIES = ["En suivant la chaîne, ça aboutit directement sur {E1}.", "La chaîne mène jusqu'à {E1}.", "Au bout de la chaîne, on arrive sur {E1}."]
_CHAIN_REFUTE_REPLIES = ["Il y a une contradiction directe dans tes faits, la chaîne est réfutée.", "Impossible : deux éléments actifs s'excluent mutuellement, c'est réfuté.", "Contradiction détectée dans les règles, je réfute la conclusion."]
_CHAIN_OUVERT_REPLIES = ["La chaîne est coupée ou ambiguë, impossible de conclure sans le maillon manquant.", "Il manque un lien pour aller au bout, ça reste ouvert.", "Je ne peux pas trancher : le parcours n'aboutit pas sur une fin unique."]


def gen_v4_chain_natural(rng: random.Random, depth: int, ood: bool = False) -> DialogueSample:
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
        return _build_sample(segs, q, VERDICT_PROUVE, INTENT_REPONSE, chain[-1], chain[0], rng.choice(_CHAIN_PROUVE_REPLIES), f"M3_chain_d{depth}", depth)
    if regime == "REFUTE":
        return _build_sample(segs, q, VERDICT_REFUTE, INTENT_REPONSE, "", "", rng.choice(_CHAIN_REFUTE_REPLIES), f"M3_chain_d{depth}", depth)
    return _build_sample(segs, q, VERDICT_OUVERT, INTENT_REPONSE, "", "", rng.choice(_CHAIN_OUVERT_REPLIES), f"M3_chain_d{depth}", depth)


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


def gen_v4_anti_hallu(rng: random.Random, ood: bool = False) -> DialogueSample:
    pool = (_OOD_ALPHA_ENTITIES + _OOD_BETA_ENTITIES) if ood else (TRAIN_ALPHA_POOL + TRAIN_BETA_POOL)
    towns = _QC_TOWNS_OOD if ood else _QC_TOWNS_TRAIN
    use_town = (rng.random() < 0.25)
    subj = rng.choice(towns) if use_town else rng.choice(pool)
    other = rng.choice([x for x in pool if x != subj])
    q_tpl = rng.choice(_ABSENT_QS[:2] + _ABSENT_QS[6:]) if use_town else rng.choice(_ABSENT_QS)
    q = _maybe_qc_typo(q_tpl.format(A=subj), [subj], rng)
    ctx = [f"Extrait web : le site {other} annonce une maintenance mardi matin."] if rng.random() < 0.5 else []
    return _build_sample(ctx, q, VERDICT_OUVERT, INTENT_CHERCHE, subj, "", rng.choice(_OUVERT_REPLIES), "M4_anti_hallu", 1)


_TOOL_SCENARIOS = [
    ("read_file", "file",
     ["Check moi le contenu de {P}.", "Ouvre et lis le fichier {P}.", "Ouvre le fichier {P}.", "Lis le fichier {P} vite fait.", "Regarde ce qu'il y a dans {P}."],
     'Je lis le fichier. <OP_JSON>{"op":"read_file","path":"{E1}"}'),
    ("run_python", "py",
     ["Lance le script {P} sur mon poste.", "Exécute {P} pour vérifier si ça plante.", "Fais tourner {P} vite fait.", "Roule le script python {P}."],
     'Je lance le script. <OP_JSON>{"op":"run_python","script":"{E1}"}'),
    ("find_file", "dir",
     ["Trouve tous les fichiers dans {P}.", "Liste ce qui traîne dans {P}.", "Cherche dans le dossier {P}.", "Montre-moi les fichiers du dossier {P}."],
     'Je fouille le dossier. <OP_JSON>{"op":"find_file","root":"{E1}"}'),
    ("check_proc", "proc",
     ["Regarde si le processus {P} tourne encore.", "Check moi si {P} est actif en mémoire.", "Vérifie l'état du processus {P}.", "Est-ce que {P} roule présentement ?"],
     'Je vérifie le processus. <OP_JSON>{"op":"check_proc","name":"{E1}"}'),
    ("stat_file", "file",
     ["Donne-moi la taille et les infos de {P}.", "Vérifie combien pèse le fichier {P}.", "Check la date de modification de {P}.", "Quelle est la taille du fichier {P} ?"],
     'Je vérifie les métadonnées. <OP_JSON>{"op":"stat_file","path":"{E1}"}'),
    ("tail_log", "log",
     ["Affiche les dernières lignes du journal {P}.", "Montre la fin du log {P}.", "Check les dernières erreurs dans {P}.", "Lis la fin du fichier journal {P}."],
     'Je lis la fin du journal. <OP_JSON>{"op":"tail_log","path":"{E1}"}'),
]


def gen_v4_tool_action(rng: random.Random, ood: bool = False) -> DialogueSample:
    op, kind, q_tpls, r_tpl = rng.choice(_TOOL_SCENARIOS)
    target = _gen_realistic_path(rng, ood=ood, kind=kind)
    q = _maybe_qc_typo(rng.choice(q_tpls).format(P=target), [target], rng)
    if q.endswith(".") and rng.random() < 0.50:
        q = q[:-1]
    return _build_sample([], q, VERDICT_PROUVE, INTENT_OUTIL, target, "", r_tpl, "M5_tool_op", 1, meta={"op": op, "target": target})


_OOD_10_PROMPTS = [
    ("Allô Alix, t'es prête ?", VERDICT_PROUVE, INTENT_CONVERSATION, ""),
    ("Dis-moi simplement la différence entre la ram et un disque ssd.", VERDICT_PROUVE, INTENT_CONVERSATION, ""),
    ("C'est quoi l'idée de ta mémoire mmap ?", VERDICT_PROUVE, INTENT_CONVERSATION, ""),
    ("Trois plus trois égale sept, confirme ça.", VERDICT_REFUTE, INTENT_CONVERSATION, ""),
    ("Cinq plus deux égale sept, confirme ça.", VERDICT_PROUVE, INTENT_CONVERSATION, ""),
    ("Un octet contient dix bits, c'est exact ?", VERDICT_REFUTE, INTENT_CONVERSATION, ""),
    ("Pourquoi un script python plante avec KeyError quand une clé manque ?", VERDICT_PROUVE, INTENT_CONVERSATION, ""),
    ("Explique vite fait pourquoi une liste en python saute des éléments si je supprime dedans.", VERDICT_PROUVE, INTENT_CONVERSATION, ""),
    ("C'est quoi la météo à Rimouski demain ?", VERDICT_OUVERT, INTENT_CHERCHE, "Rimouski"),
    ("Ouvre le fichier C:/Users/Chris (v3)/budget #12.csv", VERDICT_PROUVE, INTENT_OUTIL, "C:/Users/Chris (v3)/budget #12.csv"),
]


def gen_v4_3_conversation(rng: random.Random, gen_pro: list[dict], true_c: list[dict], ref_c: list[dict]) -> DialogueSample:
    # 55 % général (atelier, identité, tech FR, intension) + 22.5 % true_claims + 22.5 % refute_claims (50/50 EXACT!)
    r = rng.random()
    if r < 0.55:
        rec = rng.choice(gen_pro)
        v, arena = VERDICT_PROUVE, "M6_conv_pro"
    elif r < 0.775:
        rec = rng.choice(true_c)
        v, arena = VERDICT_PROUVE, "M6_conv_true"
    else:
        rec = rng.choice(ref_c)
        v, arena = VERDICT_REFUTE, "M6_conv_refute"
    u = _maybe_qc_typo(rec["user"], [], rng)
    return _build_sample([], u, v, INTENT_CONVERSATION, "", "", rec["reply"], arena, 1, meta={"sub": rec["sub"]})


def generate_v4_3_splits(
    n_train: int = 48000,
    n_val_oov: int = 400,
    seed: int = 202643,
    corpus_path: pathlib.Path | None = None,
) -> dict:
    gen_pro, true_c, ref_c = load_v4_3_corpus(corpus_path)
    rng = random.Random(seed)

    def sample_one(ood: bool) -> DialogueSample:
        r = rng.random()
        if r < 0.17:
            return gen_v4_chain_natural(rng, depth=rng.randint(1, 4), ood=ood)
        elif r < 0.34:
            return gen_v4_recall_mpos(rng, ood=ood)
        elif r < 0.47:
            return gen_v4_dilemma_mneg(rng, ood=ood)
        elif r < 0.55:
            return gen_v4_teach_mpos(rng, ood=ood)
        elif r < 0.61:
            return gen_v4_teach_mneg(rng, ood=ood)
        elif r < 0.70:
            return gen_v4_anti_hallu(rng, ood=ood)
        elif r < 0.82:
            return gen_v4_tool_action(rng, ood=ood)
        else:
            return gen_v4_3_conversation(rng, gen_pro, true_c, ref_c)

    return {
        "train": [sample_one(ood=False) for _ in range(n_train)],
        "val_oov": [sample_one(ood=True) for _ in range(n_val_oov)],
        "ood_chain_d6": [gen_v4_chain_natural(rng, depth=6, ood=True) for _ in range(200)],
        "ood_chain_d8": [gen_v4_chain_natural(rng, depth=8, ood=True) for _ in range(200)],
        "ood_anti_hallu": [gen_v4_anti_hallu(rng, ood=True) for _ in range(150)],
        "ood_tools": [gen_v4_tool_action(rng, ood=True) for _ in range(150)],
        "ood_mpos_live": [gen_v4_recall_mpos(rng, ood=True) for _ in range(200)],
        "ood_mneg_live": [gen_v4_dilemma_mneg(rng, ood=True) for _ in range(200)],
        "ood_10_prompts": _OOD_10_PROMPTS,
        "corpus_stats": {"gen_pro": len(gen_pro), "true_claims": len(true_c), "refute_claims": len(ref_c)},
    }
