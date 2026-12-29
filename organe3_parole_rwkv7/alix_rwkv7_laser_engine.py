"""Alix-Logomate — Moteur Python ctypes Souverain (GPU OpenCL Intel Arc 140V + Secours CPU AVX2 6 cœurs).

100 % Souverain · 0 Transformer · 0 attention QKV · 0 KV-cache · 0 llama.cpp · 0 PyTorch · 0 serveur HTTP.
Branche directement Organe 3 (`alix_rwkv7_2.9b_q4h.laser` / `q8.laser`, RWKV-7 G1 2.9B · O(1)) sur Organe 2
(`AlixBoucleInfinie` + `.mmap` Conceptuel 2D CPU) :
  - Backend `gpu` (par défaut si `alix_rwkv7_laser_gpu.dll` + OpenCL GPU présents) : ~46 tok/s décodage, ~227 tok/s préfill,
    cache d'état O(1) GPU→GPU `< 0.25 ms`, CPU quasiment au repos (0 surchauffe).
  - Backend `cpu` (secours automatique `alix_rwkv7_laser.dll`, 6 threads par défaut pour discipline thermique).
"""

from __future__ import annotations

import argparse
import ctypes
import json
import pathlib
import subprocess
import sys
import time

import numpy as np

_HERE = pathlib.Path(__file__).resolve().parent
_ORG2 = _HERE.parent / "organe2_conceptuel_2d"
for _p in (str(_HERE), str(_ORG2)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from boucle_apprentissage_infinie import (
    PROMPT_SYSTEM_DISTILLER,
    PROMPT_SYSTEM_HABILLER,
    OrganeLangageBase,
)
from moteur_raisonnement_2d import ChaineRaisonnement2D
from rwkv7_tokenizer import RwkvWorldTokenizer

_STOP_MARKERS = (
    "\u0000",
    "\ufffd",
    "Question de Christian :",
    "Question de l'utilisateur :",
    "Réponse d'Alix :",
    "\n\nQuestion de",
    "Sujet :",
    "\n\nUser:",
    "\nUser:",
    "<|rwkv_tokenizer_end_of_text|>",
)


def clean_laser_output(raw: str) -> str:
    txt = raw.replace("<think>\n</think>", "").replace("<think></think>", "").strip()
    for stop in _STOP_MARKERS:
        if stop in txt:
            txt = txt.split(stop, 1)[0].strip()
    if txt.startswith("```"):
        lines = txt.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        txt = "\n".join(lines).strip()
    return txt


def format_rwkv7_prompt(system: str, user: str) -> str:
    u_full = f"{system.strip()}\n\n{user.strip()}" if system.strip() else user.strip()
    return f"User: {u_full}\n\nAssistant: <think>\n</think>\n"


def _default_laser_path(base_dir: pathlib.Path) -> pathlib.Path:
    for name in ("alix_rwkv7_2.9b_q4h.laser", "alix_rwkv7_2.9b_q8.laser", "alix_rwkv7_2.9b_q4.laser"):
        p = base_dir / name
        if p.exists():
            return p
    return base_dir / "alix_rwkv7_2.9b_q4h.laser"


class AlixRwkv7LaserEngine:
    """Client ctypes unifié : Hyper-Laser GPU OpenCL (`alix_rwkv7_laser_gpu.dll`) ou CPU AVX2 (`alix_rwkv7_laser.dll`)."""

    def __init__(
        self,
        laser_path: str | pathlib.Path,
        vocab_path: str | pathlib.Path,
        dll_path: str | pathlib.Path | None = None,
        n_threads: int = 6,
        backend: str = "auto",
    ) -> None:
        self.laser_path = pathlib.Path(laser_path)
        self.vocab_path = pathlib.Path(vocab_path)
        self.n_threads = int(n_threads)
        self.backend = "cpu"
        self.device_name = f"CPU AVX2 ({self.n_threads} threads)"
        self.tokenizer = RwkvWorldTokenizer(self.vocab_path, fla_double_nl_id=65530)

        self.dll = None
        self.ctx = None
        self._has_gpu_cache_slots = False
        self._gpu_slot_map: dict[str, tuple[list[int], int]] = {}
        self._sys_state_cache: dict[str, tuple[list[int], ctypes.Array]] = {}

        mode = (backend or "auto").lower().strip()
        if dll_path is not None:
            candidates = [("custom", pathlib.Path(dll_path))]
        elif mode == "gpu":
            candidates = [("gpu", _HERE / "alix_rwkv7_laser_gpu.dll")]
        elif mode == "cpu":
            candidates = [("cpu", _HERE / "alix_rwkv7_laser.dll")]
        else:
            candidates = [
                ("gpu", _HERE / "alix_rwkv7_laser_gpu.dll"),
                ("cpu", _HERE / "alix_rwkv7_laser.dll"),
            ]

        last_err: str = ""
        for kind, cand_dll in candidates:
            if not cand_dll.exists():
                c_src = _HERE / ("alix_rwkv7_laser_gpu.c" if kind == "gpu" else "alix_rwkv7_laser.c")
                if c_src.exists():
                    try:
                        cmd = (
                            ["zig", "cc", "-O3", "-shared", "-o", str(cand_dll), str(c_src)]
                            if kind == "gpu"
                            else ["zig", "cc", "-O3", "-mavx2", "-mfma", "-mf16c", "-shared", "-o", str(cand_dll), str(c_src)]
                        )
                        subprocess.run(cmd, check=True)
                    except Exception as exc:
                        last_err = f"Compilation {cand_dll.name}: {exc}"
                        continue
                else:
                    last_err = f"DLL introuvable : {cand_dll}"
                    continue

            try:
                dll = ctypes.CDLL(str(cand_dll))
                self._bind_dll(dll)
                ctx = dll.rwkv7_laser_open(str(self.laser_path).encode("utf-8"), self.n_threads)
                if not ctx:
                    last_err = f"rwkv7_laser_open a échoué sur {cand_dll.name}"
                    continue
                self.dll = dll
                self.dll_path = cand_dll
                self.ctx = ctx
                if hasattr(dll, "rwkv7_laser_device_name"):
                    dll.rwkv7_laser_device_name.argtypes = [ctypes.c_void_p]
                    dll.rwkv7_laser_device_name.restype = ctypes.c_char_p
                    dn = dll.rwkv7_laser_device_name(ctx)
                    if dn:
                        self.device_name = dn.decode("utf-8", errors="replace").strip()
                        self.backend = "gpu"
                else:
                    self.backend = "cpu"
                if hasattr(dll, "rwkv7_laser_cache_save") and hasattr(dll, "rwkv7_laser_cache_load"):
                    dll.rwkv7_laser_cache_save.argtypes = [ctypes.c_void_p, ctypes.c_int]
                    dll.rwkv7_laser_cache_save.restype = ctypes.c_int
                    dll.rwkv7_laser_cache_load.argtypes = [ctypes.c_void_p, ctypes.c_int]
                    dll.rwkv7_laser_cache_load.restype = ctypes.c_int
                    self._has_gpu_cache_slots = True
                break
            except Exception as exc:
                last_err = f"{cand_dll.name}: {exc}"
                continue

        if not self.ctx or self.dll is None:
            raise RuntimeError(f"Échec ouverture Laser ({self.laser_path}) : {last_err}")

        self.vocab_size = int(self.dll.rwkv7_laser_vocab_size(self.ctx))
        self.state_bytes = int(self.dll.rwkv7_laser_state_bytes(self.ctx))

    @staticmethod
    def _bind_dll(dll: ctypes.CDLL) -> None:
        dll.rwkv7_laser_open.argtypes = [ctypes.c_char_p, ctypes.c_int]
        dll.rwkv7_laser_open.restype = ctypes.c_void_p
        dll.rwkv7_laser_reset.argtypes = [ctypes.c_void_p]
        dll.rwkv7_laser_vocab_size.argtypes = [ctypes.c_void_p]
        dll.rwkv7_laser_vocab_size.restype = ctypes.c_int
        dll.rwkv7_laser_state_bytes.argtypes = [ctypes.c_void_p]
        dll.rwkv7_laser_state_bytes.restype = ctypes.c_size_t
        dll.rwkv7_laser_save_state.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        dll.rwkv7_laser_save_state.restype = ctypes.c_int
        dll.rwkv7_laser_load_state.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        dll.rwkv7_laser_load_state.restype = ctypes.c_int
        dll.rwkv7_laser_forward.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        dll.rwkv7_laser_forward.restype = ctypes.POINTER(ctypes.c_float)
        dll.rwkv7_laser_prefill.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int), ctypes.c_int, ctypes.c_int]
        dll.rwkv7_laser_prefill.restype = ctypes.POINTER(ctypes.c_float)
        dll.rwkv7_laser_close.argtypes = [ctypes.c_void_p]

    def reset(self) -> None:
        self.dll.rwkv7_laser_reset(self.ctx)

    def forward_token(self, token_id: int, compute_logits: bool = True) -> np.ndarray | None:
        ptr = self.dll.rwkv7_laser_forward(self.ctx, int(token_id), 1 if compute_logits else 0)
        if not compute_logits or not ptr:
            return None
        return np.ctypeslib.as_array(ptr, shape=(self.vocab_size,))

    def prefill_tokens(self, token_ids: list[int], compute_last_logits: bool = True) -> np.ndarray | None:
        if not token_ids:
            return None
        arr = (ctypes.c_int * len(token_ids))(*token_ids)
        ptr = self.dll.rwkv7_laser_prefill(self.ctx, arr, len(token_ids), 1 if compute_last_logits else 0)
        if not compute_last_logits or not ptr:
            return None
        return np.ctypeslib.as_array(ptr, shape=(self.vocab_size,))

    def generate(
        self,
        system: str,
        user: str,
        max_new_tokens: int = 200,
        temperature: float = 0.0,
        top_p: float = 0.90,
        stream_cb=None,
    ) -> tuple[str, dict]:
        t0 = time.perf_counter()
        sys_clean = system.strip()
        cache_hit = False
        if sys_clean:
            prefix_txt = f"User: {sys_clean}\n\n"
            suffix_txt = f"{user.strip()}\n\nAssistant: <think>\n</think>\n"
            if self._has_gpu_cache_slots and prefix_txt in self._gpu_slot_map:
                pref_ids, slot = self._gpu_slot_map[prefix_txt]
                self.dll.rwkv7_laser_cache_load(self.ctx, slot)
                ids_to_run = self.tokenizer.encode(suffix_txt)
                total_prompt_tokens = len(pref_ids) + len(ids_to_run)
                cache_hit = True
            elif (not self._has_gpu_cache_slots) and prefix_txt in self._sys_state_cache:
                pref_ids, state_buf = self._sys_state_cache[prefix_txt]
                self.dll.rwkv7_laser_load_state(self.ctx, ctypes.byref(state_buf))
                ids_to_run = self.tokenizer.encode(suffix_txt)
                total_prompt_tokens = len(pref_ids) + len(ids_to_run)
                cache_hit = True
            else:
                pref_ids = self.tokenizer.encode(prefix_txt)
                self.reset()
                self.prefill_tokens(pref_ids, compute_last_logits=False)
                if self._has_gpu_cache_slots and len(self._gpu_slot_map) < 8:
                    slot = len(self._gpu_slot_map)
                    if self.dll.rwkv7_laser_cache_save(self.ctx, slot):
                        self._gpu_slot_map[prefix_txt] = (pref_ids, slot)
                else:
                    state_buf = (ctypes.c_uint8 * self.state_bytes)()
                    self.dll.rwkv7_laser_save_state(self.ctx, ctypes.byref(state_buf))
                    self._sys_state_cache[prefix_txt] = (pref_ids, state_buf)
                ids_to_run = self.tokenizer.encode(suffix_txt)
                total_prompt_tokens = len(pref_ids) + len(ids_to_run)
        else:
            prompt = format_rwkv7_prompt("", user)
            ids_to_run = self.tokenizer.encode(prompt)
            total_prompt_tokens = len(ids_to_run)
            self.reset()

        logits = self.prefill_tokens(ids_to_run, compute_last_logits=True)
        t_pf = time.perf_counter()

        gen_ids: list[int] = []
        acc_text = ""
        rng = np.random.default_rng()

        for step in range(max_new_tokens):
            if step > 0:
                logits = self.forward_token(gen_ids[-1], compute_logits=True)
            assert logits is not None

            if temperature <= 0.0:
                nxt = int(np.argmax(logits))
            else:
                z = (logits - float(np.max(logits))) / temperature
                p = np.exp(z)
                p /= float(np.sum(p))
                order = np.argsort(p)[::-1]
                csum = np.cumsum(p[order])
                k = int(np.searchsorted(csum, top_p)) + 1
                cand = order[: max(1, k)]
                cp = p[cand]
                cp /= float(np.sum(cp))
                nxt = int(rng.choice(cand, p=cp))

            if nxt == 0:
                break
            gen_ids.append(nxt)
            piece = self.tokenizer.decode([nxt])
            acc_text += piece
            if stream_cb is not None and not any(m in acc_text for m in _STOP_MARKERS):
                stream_cb(piece)

            if any(m in acc_text for m in _STOP_MARKERS):
                break

        t_end = time.perf_counter()
        cleaned = clean_laser_output(acc_text)
        stats = {
            "backend": self.backend,
            "device": self.device_name,
            "prompt_tokens": total_prompt_tokens,
            "prefill_ran": len(ids_to_run) if cache_hit else total_prompt_tokens,
            "o1_state_cache_hit": cache_hit,
            "gen_tokens": len(gen_ids),
            "prefill_s": round(t_pf - t0, 3),
            "decode_s": round(t_end - t_pf, 3),
            "decode_tok_s": round(len(gen_ids) / max(t_end - t_pf, 1e-6), 2),
        }
        return cleaned, stats

    def close(self) -> None:
        if getattr(self, "ctx", None) and getattr(self, "dll", None):
            self.dll.rwkv7_laser_close(self.ctx)
            self.ctx = None

    def __del__(self) -> None:
        self.close()


class Rwkv7LaserAdapter(OrganeLangageBase):
    """Branche `AlixRwkv7LaserEngine` (GPU OpenCL ou CPU AVX2) directement sur `AlixBoucleInfinie` !"""

    def __init__(self, engine: AlixRwkv7LaserEngine, temperature: float = 0.0) -> None:
        self.engine = engine
        self.temperature = temperature
        self.last_stats: dict = {}

    def distiller_en_alix_2d(self, extrait_brut: str, sujet: str = "", echelle_hint: str | None = None) -> str:
        hint = f" (échelle pressentie : {echelle_hint})" if echelle_hint else ""
        u = f"Sujet : {sujet}{hint}\nExtrait :\n{extrait_brut}\n\nProduis la fiche ALIX-2D :"
        txt, st = self.engine.generate(PROMPT_SYSTEM_DISTILLER, u, max_new_tokens=260, temperature=0.0)
        self.last_stats = st
        return txt

    def habiller_chaine(self, question: str, chaine: ChaineRaisonnement2D) -> str:
        if chaine.action_outil_pc:
            self.last_stats = {"op_json_direct": True}
            return chaine.to_op_json()
        u = f"Question de Christian : {question}\n\nChaîne Conceptuelle 2D :\n{chaine.to_prompt_block()}\n\nRéponse d'Alix :"
        txt, st = self.engine.generate(PROMPT_SYSTEM_HABILLER, u, max_new_tokens=180, temperature=self.temperature)
        self.last_stats = st
        return txt


def run_parity_test(
    laser_path: pathlib.Path,
    vocab_path: pathlib.Path,
    spec_path: pathlib.Path,
    n_threads: int,
    backend: str,
) -> None:
    d = json.loads(spec_path.read_text(encoding="utf-8"))
    t0 = time.perf_counter()
    eng = AlixRwkv7LaserEngine(laser_path, vocab_path, n_threads=n_threads, backend=backend)
    t_open = (time.perf_counter() - t0) * 1000.0
    print(f"✅ LASER OUVERT en {t_open:.1f} ms | backend={eng.backend.upper()} ({eng.device_name}) | V={eng.vocab_size}")

    ids_local = eng.tokenizer.encode(d["prompt"])
    ids_ref = d["prompt_ids"]
    tok_match = (ids_local == ids_ref)
    print(f"🔑 Tokenizer parité exacte : {'PASS (100%)' if tok_match else 'DIFF'} ({len(ids_local)} vs {len(ids_ref)} tokens)")

    eng.reset()
    t_pf0 = time.perf_counter()
    logits = eng.prefill_tokens(ids_ref, compute_last_logits=True)
    t_pf1 = time.perf_counter()
    print(f"⚡ Prefill {len(ids_ref)} tokens en {(t_pf1-t_pf0)*1000:.1f} ms ({len(ids_ref)/(t_pf1-t_pf0):.2f} tok/s)")

    matches = 0
    max_logit_err = 0.0
    t_g0 = time.perf_counter()
    nxt = -1
    for i, ref in enumerate(d["parity_steps"]):
        if i > 0:
            logits = eng.forward_token(nxt, compute_logits=True)
        assert logits is not None
        top5 = np.argpartition(logits, -5)[-5:]
        top5 = top5[np.argsort(logits[top5])[::-1]]
        nxt = int(top5[0])
        ok = (nxt == ref["next_id"])
        matches += int(ok)
        ref_l = float(ref["top5_logits"][0])
        las_l = float(logits[ref["next_id"]])
        err = abs(las_l - ref_l)
        max_logit_err = max(max_logit_err, err)
        print(
            f"  [Step {i}] LASER={nxt:5d} ({float(logits[nxt]):7.3f}) vs REF={ref['next_id']:5d} ({ref_l:7.3f}) "
            f"[{ref['next_txt']!r:10s}] | match={ok} | err={err:.3f}"
        )
    t_g1 = time.perf_counter()
    dec_tps = (len(d["parity_steps"]) - 1) / max(t_g1 - t_g0, 1e-6)
    print(f"\n🏆 PARITÉ LASER ({eng.backend.upper()}) vs PYTORCH L4 : {matches}/{len(d['parity_steps'])} EXACTS | max_logit_err={max_logit_err:.3f} | decode={dec_tps:.2f} tok/s")
    eng.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--laser", type=str, default=str(_default_laser_path(_HERE)))
    ap.add_argument("--vocab", type=str, default=str(_HERE / "rwkv_vocab_v20230424.txt"))
    ap.add_argument("--spec", type=str, default=str(_HERE / "rwkv7_exact_spec_and_parity.json"))
    ap.add_argument("--backend", type=str, default="auto", choices=["auto", "gpu", "cpu"])
    ap.add_argument("--threads", type=int, default=6, help="Threads CPU si backend=cpu (6 par défaut anti-surchauffe)")
    ap.add_argument("--parity", action="store_true")
    ap.add_argument("--prompt", type=str, default="")
    args = ap.parse_args()

    if args.parity:
        run_parity_test(pathlib.Path(args.laser), pathlib.Path(args.vocab), pathlib.Path(args.spec), args.threads, args.backend)
    elif args.prompt:
        eng = AlixRwkv7LaserEngine(args.laser, args.vocab, n_threads=args.threads, backend=args.backend)
        txt, st = eng.generate("", args.prompt, max_new_tokens=120, temperature=0.0)
        print(f"\nAlix : {txt}\nStats : {st}")
        eng.close()
