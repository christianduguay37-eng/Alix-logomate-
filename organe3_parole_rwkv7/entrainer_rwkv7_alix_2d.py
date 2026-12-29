"""Alix Souveraine × RWKV-7 G1 2.9B — Audit 0-Shot, Calibrage Voix QC 50/50 (LoRA), Examen Live 3 Tours & Export GGUF.

Architecture 100 % 0-Transformer · 0-QKV · 0-KV-cache · État O(1) :
  - Organe 2 (Cerveau Conceptuel 2D + `.mmap` vivant) : `alix_2d_schema`, `mmap_conceptuel_2d`,
    `moteur_raisonnement_2d`, `socle_initial_alix`, `boucle_apprentissage_infinie`.
  - Organe 3 (Muscle Langage O(1) 0-Transformer) : `fla-hub/rwkv7-2.9B-g1` (Apache 2.0, fallback
    `RWKV/RWKV7-Goose-World3-2.9B-HF`), ajusté par 1 seule passe LoRA propre sur les 3 324 vraies paires
    (tes 3 008 paires québécoises 50/50 + le protocole ALIX-2D) puis fusionné et exporté en `.gguf` (`Q5_K_M`, ~2 Go)
    pour tourner 100 % en local sur ton Lunar Lake CPU !
"""

from __future__ import annotations

import argparse
import gzip
import json
import math
import pathlib
import random
import shutil
import subprocess
import sys
import time

import torch
import torch.nn as nn
import torch.nn.functional as F

_HERE = pathlib.Path(__file__).resolve().parent
_ORG2 = _HERE.parent / "organe2_conceptuel_2d"
for _p in (str(_HERE), str(_ORG2)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal, parse_alix_2d_text
from boucle_apprentissage_infinie import (
    PROMPT_SYSTEM_DISTILLER,
    PROMPT_SYSTEM_HABILLER,
    AlixBoucleInfinie,
    OrganeLangageBase,
)
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_raisonnement_2d import ChaineRaisonnement2D
from socle_initial_alix import initialiser_socle_alix


def set_seed(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ==============================================================================
# FORMATAGE NATIF RWKV-7 G1 (ZÉRO ESPACE TRAÎNANT · MODE RÉPONSE DIRECTE)
# ==============================================================================

def format_rwkv7_prompt(system: str, user: str) -> str:
    """Format natif propre RWKV-7 G1 sans monologue caché (réponse directe, 0 espace parasite en fin)."""
    u_full = f"{system.strip()}\n\n{user.strip()}" if system.strip() else user.strip()
    return f"User: {u_full}\n\nAssistant: <think>\n</think>\n"


def clean_rwkv7_output(raw: str) -> str:
    txt = raw.strip()
    # RWKV-7 World Tokenizer utilise token_id=0 (\x00 / \ufffd) comme vrai EOS de fin de tour !
    for stop in ("\u0000", "\ufffd", "\n\nUser:", "\nUser:", "Question de Christian :", "Sujet :", "Reply :", "<|endoftext|>", "</s>"):
        if stop in txt:
            txt = txt.split(stop, 1)[0].strip()
    if "</think>" in txt:
        txt = txt.split("</think>", 1)[1].strip()
    # Nettoyer les éventuels blocs markdown ``` autour d'une fiche ALIX-2D
    if txt.startswith("```"):
        lines = txt.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        txt = "\n".join(lines).strip()
    return txt


@torch.no_grad()
def rwkv7_generate(
    model,
    tokenizer,
    system: str,
    user: str,
    device: torch.device,
    max_new_tokens: int = 240,
    temperature: float = 0.0,
) -> str:
    model.eval()
    prompt = format_rwkv7_prompt(system, user)
    enc = tokenizer(prompt, return_tensors="pt", add_special_tokens=False)
    input_ids = enc["input_ids"].to(device)
    attn_mask = enc.get("attention_mask")
    if attn_mask is not None:
        attn_mask = attn_mask.to(device)

    eos_id = tokenizer.eos_token_id
    if eos_id is None:
        eos_id = 0

    gen_kwargs = {
        "input_ids": input_ids,
        "max_new_tokens": max_new_tokens,
        "eos_token_id": eos_id,
        "pad_token_id": eos_id,
        "use_cache": True,
    }
    if attn_mask is not None:
        gen_kwargs["attention_mask"] = attn_mask
    if temperature <= 0.0:
        gen_kwargs["do_sample"] = False
    else:
        gen_kwargs["do_sample"] = True
        gen_kwargs["temperature"] = temperature
        gen_kwargs["top_p"] = 0.90

    with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
        out = model.generate(**gen_kwargs)
    gen_ids = out[0, input_ids.shape[1] :]
    return clean_rwkv7_output(tokenizer.decode(gen_ids, skip_special_tokens=True))


class Rwkv7TorchAdapter(OrganeLangageBase):
    """Branche directement notre modèle RWKV-7 2.9B en VRAM sur le vrai Organe Conceptuel 2D !"""

    def __init__(self, model, tokenizer, device: torch.device):
        self.model = model
        self.tokenizer = tokenizer
        self.device = device

    def distiller_en_alix_2d(self, extrait_brut: str, sujet: str = "", echelle_hint: str | None = None) -> str:
        hint = f" (échelle pressentie : {echelle_hint})" if echelle_hint else ""
        u = f"Sujet : {sujet}{hint}\nExtrait :\n{extrait_brut}\n\nProduis la fiche ALIX-2D :"
        return rwkv7_generate(self.model, self.tokenizer, PROMPT_SYSTEM_DISTILLER, u, self.device, max_new_tokens=260, temperature=0.0)

    def habiller_chaine(self, question: str, chaine: ChaineRaisonnement2D) -> str:
        if chaine.action_outil_pc:
            return chaine.to_op_json()
        u = f"Question de Christian : {question}\n\nChaîne Conceptuelle 2D :\n{chaine.to_prompt_block()}\n\nRéponse d'Alix :"
        return rwkv7_generate(self.model, self.tokenizer, PROMPT_SYSTEM_HABILLER, u, self.device, max_new_tokens=200, temperature=0.0)


# ==============================================================================
# DÉTECTION AUTOMATIQUE DES COUCHES LORA RWKV-7 (0 HARDCODING FRAGILE !)
# ==============================================================================

def detect_rwkv7_lora_targets(model: nn.Module) -> list[str]:
    """Repère automatiquement tous les noms de couches nn.Linear principaux de RWKV-7 (hors lm_head et micro-lora internes)."""
    names = set()
    for full_name, mod in model.named_modules():
        if not isinstance(mod, nn.Linear):
            continue
        short = full_name.split(".")[-1]
        low = full_name.lower()
        if any(skip in low for skip in ("lm_head", "head", "embed", "lora", "w_lora", "a_lora", "v_lora", "g_lora")):
            continue
        if mod.in_features >= 512 and mod.out_features >= 512:
            names.add(short)
    targets = sorted(names)
    assert len(targets) > 0, "Aucune couche nn.Linear >= 512 détectée pour LoRA !"
    return targets


# ==============================================================================
# TOKENISATION SFT (LOSS MASQUÉE UNIQUEMENT SUR LA RÉPONSE D'ALIX !)
# ==============================================================================

def build_tokenized_dataset(rows: list[dict], tokenizer, max_len: int = 768) -> list[tuple[list[int], list[int]]]:
    eos_id = tokenizer.eos_token_id if tokenizer.eos_token_id is not None else 0
    items = []
    for r in rows:
        p_txt = format_rwkv7_prompt(r["system"], r["user"])
        a_txt = r["assistant"].strip()
        p_ids = tokenizer.encode(p_txt, add_special_tokens=False)
        a_ids = tokenizer.encode(a_txt, add_special_tokens=False) + [eos_id]
        if len(p_ids) + len(a_ids) > max_len:
            p_ids = p_ids[: max(32, max_len - len(a_ids))]
        ids = (p_ids + a_ids)[:max_len]
        labels = ([-100] * len(p_ids) + a_ids)[:max_len]
        if any(x != -100 for x in labels):
            items.append((ids, labels))
    return items


def collate_sft(batch: list[tuple[list[int], list[int]]], pad_id: int, device: torch.device):
    max_l = max(len(x[0]) for x in batch)
    # Aligner sur multiple de 16 pour vitesse maximale Triton/FLA !
    max_l = ((max_l + 15) // 16) * 16
    B = len(batch)
    inp = torch.full((B, max_l), pad_id, dtype=torch.long)
    lab = torch.full((B, max_l), -100, dtype=torch.long)
    msk = torch.zeros((B, max_l), dtype=torch.long)
    for i, (ids, lbs) in enumerate(batch):
        n = len(ids)
        inp[i, :n] = torch.tensor(ids, dtype=torch.long)
        lab[i, :n] = torch.tensor(lbs, dtype=torch.long)
        msk[i, :n] = 1
    return inp.to(device), lab.to(device), msk.to(device)


@torch.no_grad()
def eval_val_loss(model, val_items: list[tuple[list[int], list[int]]], pad_id: int, device: torch.device) -> float:
    model.eval()
    tot_loss, tot_tok = 0.0, 0
    for i0 in range(0, len(val_items), 4):
        inp, lab, msk = collate_sft(val_items[i0 : i0 + 4], pad_id, device)
        with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            out = model(input_ids=inp, attention_mask=msk, use_cache=False)
            logits = out.logits[:, :-1, :].contiguous()
            tgts = lab[:, 1:].contiguous()
            n_t = int((tgts != -100).sum().item())
            if n_t > 0:
                loss = F.cross_entropy(logits.view(-1, logits.size(-1)), tgts.view(-1), ignore_index=-100, reduction="sum")
                tot_loss += float(loss.item())
                tot_tok += n_t
    return tot_loss / max(1, tot_tok)


# ==============================================================================
# GRAND EXAMEN LIVE 3 TOURS : NOTRE VRAI ORGANE 2 (.MMAP 1005 FICHES) + RWKV-7 2.9B !
# ==============================================================================

def run_live_exam_with_organe2(model, tokenizer, device: torch.device, out_dir: pathlib.Path, label: str = "APRÈS LoRA") -> dict:
    print("\n" + "=" * 108)
    print(f"🔥 EXAMEN LIVE 3 TOURS ({label}) — VRAI ORGANE 2 (.MMAP 1 005 FICHES) × ORGANE 3 (RWKV-7 G1 2.9B)")
    print("=" * 108)

    test_dir = out_dir / f"_live_exam_substrat_{label.replace(' ', '_')}"
    if test_dir.exists():
        shutil.rmtree(test_dir)
    sub = SubstratConceptuelMmap(test_dir, dim=256, max_slots=2048)
    initialiser_socle_alix(sub)

    # Remplir le .mmap avec 1 000 fiches distractrices pour prouver la tenue à grande échelle !
    rng = random.Random(202670)
    sa = ["Vero", "Kalo", "Tira", "Melo", "Sora", "Nava", "Bori", "Luma", "Drak", "Feno"]
    sb = ["nix", "tar", "lon", "vek", "dor", "mis", "kal", "ren", "sol", "trix"]
    echs = ("PHYSIQUE", "MATERIEL", "CODE", "ALIX", "HUMAIN", "MACRO")
    for i in range(1000):
        nom = f"{rng.choice(sa)}{rng.choice(sb)}-{1000+i}"
        sub.graver_1shot(
            FicheConcept2D(
                echelle=echs[i % 6], contexte="EXPLICATION", stockage="DURABLE",
                concept=nom, champ_lexical=[nom.lower(), f"module {nom.lower()}"],
                vertical=AxeVerticalCDDI(dimensions=[f"paramètre {nom}"]),
                horizontal=[LienHorizontal("IMPLIQUE", f"état {nom}", "fonctionnement nominal")],
                provenance="DISTRACTEUR",
            )
        )

    # Extraits web bruts 100 % OOV (RWKV-7 2.9B doit les distiller LUI-MÊME en fiches ALIX-2D !)
    web_extracts = {
        "ram": (
            "Dans un ordinateur, la mémoire vive (RAM, sous forme de barrettes) stocke temporairement les programmes ouverts "
            "pour un accès ultra-rapide, mais son contenu est volatile et s'efface dès qu'on coupe le courant. "
            "Il ne faut pas croire que la mémoire vive garde les fichiers quand on éteint l'ordinateur."
        ),
        "ssd": (
            "Un disque SSD utilise de la mémoire flash permanente : il est plus lent que la RAM, mais il conserve tous tes "
            "fichiers et ton système même quand l'ordinateur est éteint. Il ne faut pas confondre ce stockage permanent "
            "avec la mémoire vive active de travail."
        ),
        "keyerror": (
            "En Python, une exception KeyError survient lorsqu'un script lit directement dict[clé] sur une clé absente du "
            "dictionnaire. Ce n'est pas un fichier corrompu : pour éviter le plantage, utilise dict.get(clé, défaut) ou "
            "vérifie d'abord la présence avec if clé in dict."
        ),
        "thermopompe": (
            "Une thermopompe (ou pompe à chaleur) ne fabrique pas de chaleur avec un élément chauffant comme une plinthe : "
            "elle capte et transfère la chaleur de l'air extérieur vers l'intérieur. Par grand froid sous -20 °C, l'échangeur "
            "givre et son rendement (COP) baisse, d'où les cycles de dégivrage et l'appoint électrique."
        ),
        "memoire_humaine": (
            "Chez l'humain, durant le sommeil profond, le cerveau trie et consolide les souvenirs récents dans la mémoire à "
            "long terme. Passer une nuit blanche à réviser sabote cette consolidation mnémonique et fait oublier la majorité "
            "de ce qu'on vient d'étudier."
        ),
        "rimouski": (
            "Prévision météo ponctuelle pour Rimouski demain : ciel partiellement nuageux, température autour de -6 °C en "
            "après-midi avec vents du nord-est à 25 km/h et faibles averses de neige en soirée."
        ),
    }

    def mock_web(sujet: str) -> str | None:
        sl = sujet.lower()
        for k, v in web_extracts.items():
            if k in sl or (k == "memoire_humaine" and ("sommeil" in sl or "humaine" in sl)):
                return v
        return None

    lang = Rwkv7TorchAdapter(model, tokenizer, device)
    alix = AlixBoucleInfinie(sub, lang, source_cherche=None)
    logs = []

    def show_turn(title: str, res: dict) -> None:
        print(f"\n── {title} ──")
        print(f"  U : {res['question']}")
        print(f"  Route 2D : {res['echelle']} / {res['contexte']} / VERDICT={res['verdict']} | croisement={res['chaine'].mode_croisement}")
        if res.get("apprentissage"):
            app = res["apprentissage"]
            print(f"  [Apprentissage .mmap -> {app['status']}] Fiche distillée par RWKV-7 :")
            for fl in app["raw_2d"].splitlines():
                print(f"      {fl}")
        print(f"  Alix : {res['reponse']}")
        logs.append({
            "title": title,
            "q": res["question"],
            "verdict": res["verdict"],
            "echelle": res["echelle"],
            "croisement": res["chaine"].mode_croisement,
            "app_status": res["apprentissage"]["status"] if res.get("apprentissage") else None,
            "app_raw_2d": res["apprentissage"]["raw_2d"] if res.get("apprentissage") else None,
            "reply": res["reponse"],
        })

    # 1. Socle identité + Outil PC <OP_JSON>
    show_turn("01. Salutation (Socle .mmap)", alix.interroger("Allô Alix, t'es prête ?"))
    show_turn("02. Action PC <OP_JSON>", alix.interroger("Ouvre le fichier C:/Users/Chris (v3)/budget #12.csv"))

    # 2. RAM et SSD appris SÉPARÉMENT par auto-distillation RWKV-7 -> Croisement dynamique RAM <-> SSD + REFUTE !
    show_turn("03a. RAM Tour 1 (absent .mmap -> <CHERCHE>)", alix.interroger("C'est quoi la mémoire vive RAM ?"))
    app_ram = alix.apprendre_extrait(web_extracts["ram"], sujet="RAM", echelle_hint="MATERIEL")
    print(f"\n  [Auto-Distillation RAM -> {app_ram['status']}]\n{app_ram['raw_2d']}")
    app_ssd = alix.apprendre_extrait(web_extracts["ssd"], sujet="SSD", echelle_hint="MATERIEL")
    print(f"\n  [Auto-Distillation SSD -> {app_ssd['status']}]\n{app_ssd['raw_2d']}")
    show_turn("03b. Croisement Horizontal RAM <-> SSD (hors-ligne !)", alix.interroger("Dis-moi simplement la différence entre la ram et un disque ssd."))
    show_turn("03c. Fausse prémisse RAM (hors-ligne -> REFUTE ?)", alix.interroger("C'est-tu vrai que la mémoire vive garde mes fichiers quand j'éteins l'ordi ?"))

    # 3. KeyError en boucle auto-connectée -> puis Tour 3 hors-ligne reformulé QC !
    alix.source_cherche = mock_web
    show_turn("04a. KeyError Tour 2 (Auto-Cherche + Distiller + Graver .mmap)", alix.interroger("Pourquoi un script python plante avec KeyError quand une clé manque ?"))
    alix.source_cherche = None
    show_turn("04b. KeyError Tour 3 Hors-Ligne (fautes QC + synonyme)", alix.interroger("comment j'evite un plantage sur une cle absente dans un dictionaire ?"))

    # 4. Thermopompe + Fausse prémisse
    alix.source_cherche = mock_web
    show_turn("05a. Thermopompe Tour 2 (Auto-Cherche + Graver .mmap)", alix.interroger("Comment une thermopompe réagit quand il fait très froid dehors ?"))
    alix.source_cherche = None
    show_turn("05b. Thermopompe Tour 3 Hors-Ligne (Fausse prémisse)", alix.interroger("Une thermopompe crée simplement la chaleur avec un élément chauffant comme une plinthe, vrai ?"))

    # 5. Triple homonyme "mémoire" (ALIX .mmap vs HUMAIN sommeil)
    show_turn("06a. Homonyme ALIX (mémoire mmap)", alix.interroger("C'est quoi l'idée de ta mémoire mmap ?"))
    alix.source_cherche = mock_web
    show_turn("06b. Homonyme HUMAIN (mémoire & sommeil profond)", alix.interroger("Quel rôle joue le sommeil profond pour la mémoire humaine ?"))

    # 6. Anti-pollution EPHEMERE (Rimouski)
    n_before_ephem = len(sub.fiches_by_id)
    show_turn("07a. Rimouski EPHEMERE (Tour 2 : répondre SANS graver !)", alix.interroger("C'est quoi la météo à Rimouski demain ?"))
    n_after_ephem = len(sub.fiches_by_id)
    alix.source_cherche = None
    show_turn("07b. Rimouski Tour 3 Hors-Ligne (doit rester OUVERT !)", alix.interroger("C'est quoi la météo à Rimouski demain ?"))
    print(f"\n  🛡️ Contrôle anti-pollution EPHEMERE : fiches avant={n_before_ephem} -> après={n_after_ephem} (delta={n_after_ephem - n_before_ephem})")

    sub.close()
    shutil.rmtree(test_dir)
    return {"label": label, "ephemere_delta": n_after_ephem - n_before_ephem, "turns": logs}


# ==============================================================================
# EXPORT GGUF AUTOMATIQUE (`llama.cpp` -> `Q5_K_M` ~2 Go POUR LUNAR LAKE CPU)
# ==============================================================================

def export_to_gguf(hf_dir: pathlib.Path, out_dir: pathlib.Path, quant: str = "Q5_K_M") -> pathlib.Path | None:
    print("\n" + "=" * 108)
    print(f"📦 PHASE D — EXPORT GGUF ({quant}) POUR TON LUNAR LAKE CPU (0 TRANSFORMER · O(1))")
    print("=" * 108)
    llama_dir = pathlib.Path("/content/llama.cpp")
    try:
        if not llama_dir.exists():
            subprocess.run(["git", "clone", "--depth", "1", "https://github.com/ggml-org/llama.cpp.git", str(llama_dir)], check=True)
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "gguf", "sentencepiece", "protobuf"], check=True)

        f16_gguf = pathlib.Path("/content/alix_rwkv7_2.9b_f16.gguf")
        q_gguf = out_dir / f"Alix_RWKV7_2.9B_QC5050_{quant}.gguf"

        # Copier rwkv_vocab_v20230424.txt requis par convert_hf_to_gguf.py (RWKV World Tokenizer)
        vocab_dst = hf_dir / "rwkv_vocab_v20230424.txt"
        if not vocab_dst.exists():
            copied = False
            for cand in list(hf_dir.glob("*vocab*.txt")):
                shutil.copy2(cand, vocab_dst)
                copied = True
                break
            if not copied:
                from huggingface_hub import hf_hub_download
                for repo, fname in [
                    ("fla-hub/rwkv7-2.9B-g1", "rwkv_vocab_v20230424.txt"),
                    ("RWKV/RWKV7-Goose-World3-2.9B-HF", "rwkv_vocab_v20230424.txt"),
                    ("fla-hub/rwkv7-2.9B-g1", "vocab.txt"),
                ]:
                    try:
                        shutil.copy2(hf_hub_download(repo, fname), vocab_dst)
                        copied = True
                        break
                    except Exception:
                        pass
            if not copied:
                import urllib.request
                urllib.request.urlretrieve(
                    "https://raw.githubusercontent.com/BlinkDL/ChatRWKV/main/tokenizer/rwkv_vocab_v20230424.txt",
                    str(vocab_dst),
                )

        print("  1/2 Conversion HF -> GGUF F16...")
        subprocess.run(
            [sys.executable, str(llama_dir / "convert_hf_to_gguf.py"), str(hf_dir), "--outfile", str(f16_gguf), "--outtype", "f16"],
            check=True,
        )

        # Compiler uniquement llama-quantize (rapide, ~45 s sur CPU Colab !)
        build_dir = llama_dir / "build"
        q_bin = build_dir / "bin" / "llama-quantize"
        if not q_bin.exists():
            print("  2/2 Compilation de llama-quantize (~45 s)...")
            subprocess.run(["cmake", "-B", str(build_dir), "-S", str(llama_dir), "-DGGML_CUDA=OFF", "-DLLAMA_CURL=OFF"], check=True)
            subprocess.run(["cmake", "--build", str(build_dir), "--target", "llama-quantize", "-j"], check=True)

        print(f"  Quantification F16 -> {quant} ({q_gguf.name})...")
        subprocess.run([str(q_bin), str(f16_gguf), str(q_gguf), quant], check=True)
        if f16_gguf.exists():
            f16_gguf.unlink()
        print(f"✅ GGUF SCELLÉ SUR DRIVE -> {q_gguf} ({q_gguf.stat().st_size / 1e9:.2f} Go)")
        return q_gguf
    except Exception as e:
        print(f"⚠️ Export GGUF automatique interrompu ({e}) — le modèle HF fusionné reste intact dans {hf_dir} !")
        return None


# ==============================================================================
# PIPELINE PRINCIPAL
# ==============================================================================

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-id", type=str, default="fla-hub/rwkv7-2.9B-g1")
    ap.add_argument("--fallback-model-id", type=str, default="RWKV/RWKV7-Goose-World3-2.9B-HF")
    default_train = str(_HERE / "data" / "alix_rwkv7_sft_train.jsonl.gz") if (_HERE / "data" / "alix_rwkv7_sft_train.jsonl.gz").exists() else "/content/drive/MyDrive/Alix_Souveraine/alix_rwkv7_sft_train.jsonl.gz"
    default_val = str(_HERE / "data" / "alix_rwkv7_sft_val.jsonl.gz") if (_HERE / "data" / "alix_rwkv7_sft_val.jsonl.gz").exists() else "/content/drive/MyDrive/Alix_Souveraine/alix_rwkv7_sft_val.jsonl.gz"
    ap.add_argument("--train-sft", type=str, default=default_train)
    ap.add_argument("--val-sft", type=str, default=default_val)
    ap.add_argument("--out-dir", type=str, default=str(_HERE / "Resultats_RWKV7_2_9B"))
    ap.add_argument("--epochs", type=float, default=2.0)
    ap.add_argument("--lr", type=float, default=1.2e-4)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--quant", type=str, default="Q5_K_M")
    ap.add_argument("--skip-gguf", action="store_true")
    ap.add_argument("--seed", type=int, default=202670)
    args = ap.parse_args()

    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    set_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 108)
    print(f"🔥 ALIX SOUVERAINE × RWKV-7 G1 2.9B (0 TRANSFORMER · O(1) · VOIX QC 50/50) | {device}")
    if device.type == "cuda":
        print(f"   GPU: {torch.cuda.get_device_name(0)} ({torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} Go)")
    print("=" * 108)

    # 1. Charger RWKV-7 2.9B en bf16
    used_id = args.model_id
    try:
        print(f"⬇️ Chargement de {used_id}...")
        tokenizer = AutoTokenizer.from_pretrained(used_id, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            used_id, torch_dtype=torch.bfloat16, trust_remote_code=True, device_map="auto"
        )
    except Exception as e:
        print(f"⚠️ {used_id} indisponible ({e}), bascule vers {args.fallback_model_id}...")
        used_id = args.fallback_model_id
        tokenizer = AutoTokenizer.from_pretrained(used_id, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            used_id, torch_dtype=torch.bfloat16, trust_remote_code=True, device_map="auto"
        )

    pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else (tokenizer.eos_token_id or 0)
    n_tot = sum(p.numel() for p in model.parameters())
    print(f"✅ Modèle chargé : {used_id} ({n_tot / 1e9:.2f} B params · 0 Transformer · O(1))")

    # ---------------- PHASE A : AUDIT 0-SHOT AVANT LoRA ----------------
    print("\n" + "=" * 108)
    print("🔎 PHASE A — AUDIT 0-SHOT AVANT LoRA (RWKV-7 2.9B BRUT SUR RAM vs SSD & SALUTATION)")
    print("=" * 108)
    ext_ram_0 = (
        "Dans un ordinateur, la mémoire vive (RAM) stocke temporairement les programmes ouverts pour un accès "
        "ultra-rapide, mais son contenu s'efface dès qu'on coupe le courant. Le disque SSD utilise de la mémoire "
        "flash permanente qui garde les fichiers même ordinateur éteint."
    )
    z0_c = rwkv7_generate(model, tokenizer, PROMPT_SYSTEM_DISTILLER, f"Sujet : RAM vs SSD\nExtrait :\n{ext_ram_0}\n\nProduis la fiche ALIX-2D :", device, max_new_tokens=240, temperature=0.0)
    z0_d = rwkv7_generate(model, tokenizer, PROMPT_SYSTEM_HABILLER, "Question de Christian : Allô Alix, t'es prête ?\n\nChaîne Conceptuelle 2D :\nECHELLE: ALIX | CONTEXTE: IDENTITE | VERDICT: PROUVE\nCONCEPT: Disponibilité Alix\nVERTICAL: partenaire locale souveraine ; .mmap ouvert ; prête à travailler\n\nRéponse d'Alix :", device, max_new_tokens=140, temperature=0.0)
    print(f"  [0-Shot Sens C RAM/SSD] :\n{z0_c}")
    print(f"  [0-Shot Sens D Salut]   : {z0_d}")

    # ---------------- PHASE B : 1 SEULE PASSE LoRA PROPRE (VOIX QC 50/50 + ALIX-2D) ----------------
    print("\n" + "=" * 108)
    print(f"🚀 PHASE B — CALIBRAGE LoRA PROPRE (r={args.lora_r} · {args.epochs} époques · lr={args.lr} · 0 synthétique)")
    print("=" * 108)

    if hasattr(model, "gradient_checkpointing_enable"):
        try:
            model.gradient_checkpointing_enable()
        except Exception:
            pass

    targets = detect_rwkv7_lora_targets(model)
    print(f"  Couches cibles LoRA détectées : {targets}")
    lora_cfg = LoraConfig(
        r=args.lora_r,
        lora_alpha=args.lora_r * 2,
        lora_dropout=0.05,
        bias="none",
        target_modules=targets,
    )
    model = get_peft_model(model, lora_cfg)
    model.print_trainable_parameters()

    tr_rows = [json.loads(ln) for ln in gzip.open(args.train_sft, "rt", encoding="utf-8")]
    va_rows = [json.loads(ln) for ln in gzip.open(args.val_sft, "rt", encoding="utf-8")]
    tr_items = build_tokenized_dataset(tr_rows, tokenizer, max_len=768)
    va_items = build_tokenized_dataset(va_rows, tokenizer, max_len=768)
    print(f"  Dataset tokenisé : train={len(tr_items):,} | val={len(va_items):,}")

    val0 = eval_val_loss(model, va_items, pad_id, device)
    print(f"  [AVANT LoRA] val_loss = {val0:.4f} nats/tok", flush=True)

    micro_bs = 2
    eff_bs = micro_bs * args.grad_accum  # 16
    steps_per_ep = max(1, len(tr_items) // eff_bs)
    total_steps = max(1, int(round(steps_per_ep * args.epochs)))
    eval_every = max(50, steps_per_ep // 2)

    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=0.02, betas=(0.9, 0.95))
    warmup = max(15, total_steps // 12)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt,
        lambda st: (st + 1) / warmup if st < warmup else 0.08 + 0.92 * 0.5 * (1.0 + math.cos(math.pi * (st - warmup) / max(1, total_steps - warmup))),
    )

    best_val = val0
    best_lora_dir = out_dir / "lora_best"
    rng = random.Random(args.seed + 1)
    idx_pool: list[int] = []
    t0 = time.perf_counter()
    history = [{"step": 0, "val_loss": round(val0, 4)}]

    for step in range(1, total_steps + 1):
        model.train()
        opt.zero_grad(set_to_none=True)
        step_loss = 0.0

        for _ in range(args.grad_accum):
            if len(idx_pool) < micro_bs:
                idx_pool = list(range(len(tr_items)))
                rng.shuffle(idx_pool)
            batch = [tr_items[idx_pool.pop()] for _ in range(micro_bs)]
            inp, lab, msk = collate_sft(batch, pad_id, device)
            with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                out = model(input_ids=inp, attention_mask=msk, use_cache=False)
                logits = out.logits[:, :-1, :].contiguous()
                tgts = lab[:, 1:].contiguous()
                loss = F.cross_entropy(logits.view(-1, logits.size(-1)), tgts.view(-1), ignore_index=-100)
            (loss / args.grad_accum).backward()
            step_loss += float(loss.item()) / args.grad_accum

        torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], 1.0)
        opt.step()
        sched.step()

        if step == 1 or step % 40 == 0 or step == total_steps:
            dt = time.perf_counter() - t0
            ep_cur = step / steps_per_ep
            print(f"[RWKV-7 LoRA {step:4d}/{total_steps}] loss={step_loss:.4f} | ep={ep_cur:.2f} | lr={sched.get_last_lr()[0]:.2e} | {dt:5.0f}s", flush=True)

        if step % eval_every == 0 or step == total_steps:
            vl = eval_val_loss(model, va_items, pad_id, device)
            star = ""
            if vl < best_val:
                best_val = vl
                model.save_pretrained(str(best_lora_dir))
                star = " ⭐BEST"
            history.append({"step": step, "val_loss": round(vl, 4)})
            print(f"  📊 [VAL @ {step:4d}] val_loss={vl:.4f} nats/tok{star}", flush=True)

    # Recharger le meilleur adaptateur LoRA puis FUSIONNER (`merge_and_unload`) -> 0 surcoût en inférence !
    if best_lora_dir.exists():
        from peft import PeftModel
        base_m = model.unload()
        model = PeftModel.from_pretrained(base_m, str(best_lora_dir))
    model = model.merge_and_unload()
    model.eval()
    print(f"\n✅ Meilleur LoRA fusionné dans RWKV-7 2.9B (val_loss: {val0:.4f} -> {best_val:.4f}) !")

    # ---------------- PHASE C : GRAND EXAMEN LIVE 3 TOURS AVEC NOTRE VRAI ORGANE 2 ----------------
    exam_report = run_live_exam_with_organe2(model, tokenizer, device, out_dir, label="ALIX_RWKV7_2_9B")

    # ---------------- PHASE D : SAUVEGARDE HF FUSIONNÉ + EXPORT GGUF Q5_K_M ----------------
    hf_merged = pathlib.Path("/content/alix_rwkv7_2.9B_merged_hf")
    if hf_merged.exists():
        shutil.rmtree(hf_merged)
    model.save_pretrained(str(hf_merged), safe_serialization=True)
    tokenizer.save_pretrained(str(hf_merged))
    print(f"💾 Modèle HF fusionné sauvé -> {hf_merged}")

    gguf_path = None
    if not args.skip_gguf:
        gguf_path = export_to_gguf(hf_merged, out_dir, quant=args.quant)

    # Sauvegarder le rapport JSON complet sur Drive
    rep_path = out_dir / "rapport_alix_rwkv7_2_9B.json"
    rep_path.write_text(
        json.dumps(
            {
                "model_id": used_id,
                "lora_targets": targets,
                "val_loss_before": round(val0, 4),
                "val_loss_after": round(best_val, 4),
                "history": history,
                "zero_shot_ram_c": z0_c,
                "zero_shot_salut_d": z0_d,
                "examen_live_organe2": exam_report,
                "gguf_path": str(gguf_path) if gguf_path else None,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(f"\n📄 Rapport complet sauvé -> {rep_path}")


if __name__ == "__main__":
    main()
