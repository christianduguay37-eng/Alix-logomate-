#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Banque Hopfield `.mmap` Shardée 64-bit Sans Plafond (`sharded_hopfield_mmap.py`).

Inspirée directement de `KSILSHD4` (`ksil_sharded_engine_v4.py`) :
  - Pointeur universel 64 bits : `gid = (shard_id << 32) | local_slot`
  - Auto-expansion transparente sur SSD NVMe : dès qu'un shard atteint `slots_per_shard`
    (défaut 4 096 -> ~8,4 Mo/shard), le shard suivant (`<prefix>_S0001.mmap`, `_S0002.mmap`...)
    est créé automatiquement. Capacité théorique : 65 536 shards × 4 096+ slots = 268M+ slots.
  - Zéro scan linéaire : `dot_gids(q_vec, gids)` ne touche que les K candidats sélectionnés
    par l'index inversé + LSH SimHash 64-bit (4 bandes × 16 bits).
  - 100 % déterministe entre redémarrages (`zlib.crc32`), 0 token, 0 GPU.
"""

from __future__ import annotations

import pathlib
import re
import sys
import zlib
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import norm_ascii
from memoire_hopfield_mmap import MemoireHopfieldMmap


def pack_gid(shard_id: int, local_slot: int) -> int:
    return ((int(shard_id) & 0xFFFF) << 32) | (int(local_slot) & 0xFFFFFFFF)


def unpack_gid(gid: int) -> Tuple[int, int]:
    g = int(gid)
    return (g >> 32) & 0xFFFF, g & 0xFFFFFFFF


def compute_simhash64(text: str) -> int:
    """SimHash 64-bit 100 % déterministe (CRC32 + double sel) pour LSH en 4 bandes × 16 bits."""
    asc = norm_ascii(text)
    if not asc:
        return 0
    acc = [0.0] * 64
    toks = re.findall(r"[a-z0-9_-]{2,}", asc)
    feats: List[Tuple[str, float]] = []
    for t in toks:
        feats.append((f"W:{t}", 2.0))
        if len(t) >= 5:
            feats.append((f"R:{t[:5]}", 1.2))
        p = f"^{t}$"
        for i in range(max(0, len(p) - 2)):
            feats.append((f"G:{p[i:i+3]}", 0.35))
    for feat, w in feats:
        b = feat.encode("utf-8")
        h_lo = zlib.crc32(b) & 0xFFFFFFFF
        h_hi = zlib.crc32(b + b"#S2") & 0xFFFFFFFF
        h64 = (h_hi << 32) | h_lo
        for bit in range(64):
            if (h64 >> bit) & 1:
                acc[bit] += w
            else:
                acc[bit] -= w
    sig = 0
    for bit in range(64):
        if acc[bit] >= 0.0:
            sig |= (1 << bit)
    return sig


def simhash_bands(sig64: int) -> Tuple[int, int, int, int]:
    """Découpe un SimHash 64-bit en 4 bandes de 16 bits pour lookup LSH O(1)."""
    return (
        sig64 & 0xFFFF,
        (sig64 >> 16) & 0xFFFF,
        (sig64 >> 32) & 0xFFFF,
        (sig64 >> 48) & 0xFFFF,
    )


class ShardedHopfieldMmap:
    """Gestionnaire multi-shards `.mmap` à expansion automatique (0 plafond de slots)."""

    def __init__(
        self,
        store_dir: pathlib.Path | str,
        prefix: str = "mpos",
        dim: int = 256,
        slots_per_shard: int = 4096,
    ):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.prefix = prefix
        self.dim = dim
        self.slots_per_shard = slots_per_shard
        self.shards: Dict[int, MemoireHopfieldMmap] = {}
        self._known_shard_ids: List[int] = []
        self._shard_counts: Dict[int, int] = {}
        self._active_shard_id: int = 0
        self._discover_shards()

    def _shard_path(self, shard_id: int) -> pathlib.Path:
        return self.store_dir / f"{self.prefix}_S{shard_id:04d}.mmap"

    def _discover_shards(self) -> None:
        """Découverte Zero-RAM-Boot O(1) : lit uniquement l'en-tête 20 octets, mmap paresseux à la demande !"""
        import struct
        pat = re.compile(rf"^{re.escape(self.prefix)}_S(\d{{4}})\.mmap$")
        found_ids: List[int] = []
        for p in self.store_dir.iterdir():
            m = pat.match(p.name)
            if m:
                found_ids.append(int(m.group(1)))
        found_ids.sort()
        self._known_shard_ids = found_ids
        self._shard_counts.clear()
        if not found_ids:
            self._open_shard(0)
            self._active_shard_id = 0
        else:
            # Ouvrir uniquement le dernier shard actif ; les anciens shards sont mappés paresseusement à la 1re lecture !
            for sid in found_ids[:-1]:
                p = self._shard_path(sid)
                try:
                    with open(p, "rb") as fh:
                        hdr = fh.read(20)
                    if len(hdr) == 20:
                        _, _, _, _, cnt = struct.unpack("<4sIIII", hdr)
                        self._shard_counts[sid] = min(int(cnt), self.slots_per_shard)
                except Exception:
                    self._shard_counts[sid] = self.slots_per_shard
            self._active_shard_id = found_ids[-1]
            sh_last = self._open_shard(self._active_shard_id)
            self._shard_counts[self._active_shard_id] = int(sh_last.count)

    def _open_shard(self, shard_id: int) -> MemoireHopfieldMmap:
        if shard_id not in self.shards:
            sh = MemoireHopfieldMmap(
                self._shard_path(shard_id),
                dim=self.dim,
                max_slots=self.slots_per_shard,
            )
            self.shards[shard_id] = sh
            if shard_id not in self._known_shard_ids:
                self._known_shard_ids.append(shard_id)
                self._known_shard_ids.sort()
            self._shard_counts[shard_id] = int(sh.count)
        return self.shards[shard_id]

    def _get_existing_shard(self, shard_id: int) -> MemoireHopfieldMmap | None:
        sh = self.shards.get(shard_id)
        if sh is not None:
            return sh
        if shard_id in self._shard_counts or self._shard_path(shard_id).exists():
            return self._open_shard(shard_id)
        return None

    @property
    def total_count(self) -> int:
        tot = 0
        for sid in self._known_shard_ids:
            if sid in self.shards:
                tot += int(self.shards[sid].count)
            else:
                tot += int(self._shard_counts.get(sid, 0))
        return tot

    @property
    def n_shards(self) -> int:
        return max(len(self._known_shard_ids), len(self.shards))

    def clear(self) -> None:
        for sh in self.shards.values():
            sh.close()
        self.shards.clear()
        self._known_shard_ids.clear()
        self._shard_counts.clear()
        for p in list(self.store_dir.glob(f"{self.prefix}_S*.mmap")):
            try:
                p.unlink()
            except Exception:
                pass
        self._open_shard(0)
        self._active_shard_id = 0

    def close(self) -> None:
        for sh in self.shards.values():
            try:
                sh.close()
            except Exception:
                pass
        self.shards.clear()

    def _get_writable_shard(self) -> Tuple[int, MemoireHopfieldMmap]:
        sh = self._open_shard(self._active_shard_id)
        if sh.count >= self.slots_per_shard:
            self._active_shard_id += 1
            sh = self._open_shard(self._active_shard_id)
        return self._active_shard_id, sh

    def append_one_shot(
        self,
        key: np.ndarray,
        val: np.ndarray,
        sign: float = +1.0,
        init_B: float = 1.0,
        hits: int = 1,
    ) -> int:
        """Alloue un nouveau slot en O(1) pur (sans scan cosinus O(N)) et ouvre un nouveau shard si plein."""
        sid, sh = self._get_writable_shard()
        k = np.asarray(key, dtype=np.float32).reshape(self.dim)
        v = np.asarray(val, dtype=np.float32).reshape(self.dim)
        k = k / (np.linalg.norm(k) + 1e-8)
        v = v / (np.linalg.norm(v) + 1e-8)

        idx = sh.count
        sh.count += 1
        sh.signs[idx] = float(sign)
        sh.strengths[idx] = float(init_B)
        sh.hits[idx] = int(hits)
        sh.keys[idx] = k
        sh.vals[idx] = v
        sh._flush_slot(idx)
        self._shard_counts[sid] = int(sh.count)
        return pack_gid(sid, idx)

    def update_slot(
        self,
        gid: int,
        key: np.ndarray,
        val: np.ndarray,
        delta_B: float = 0.30,
        min_hits: int = 0,
    ) -> float:
        sid, idx = unpack_gid(gid)
        sh = self._open_shard(sid)
        k = np.asarray(key, dtype=np.float32).reshape(self.dim)
        v = np.asarray(val, dtype=np.float32).reshape(self.dim)
        k = k / (np.linalg.norm(k) + 1e-8)
        v = v / (np.linalg.norm(v) + 1e-8)
        sh.keys[idx] = k
        sh.vals[idx] = v
        sh.hits[idx] = max(int(sh.hits[idx]) + 1, int(min_hits))
        sh.strengths[idx] = min(4.0, float(sh.strengths[idx]) + float(delta_B))
        sh._flush_slot(idx)
        return float(sh.strengths[idx])

    def get_strength(self, gid: int) -> float:
        sid, idx = unpack_gid(gid)
        sh = self._get_existing_shard(sid)
        if sh is None or idx >= sh.count:
            return 1.0
        return float(sh.strengths[idx])

    def get_hits(self, gid: int) -> int:
        sid, idx = unpack_gid(gid)
        sh = self._get_existing_shard(sid)
        if sh is None or idx >= sh.count:
            return 0
        return int(sh.hits[idx])

    def reinforce_slot(self, gid: int, delta_B: float = 0.35, min_hits: int = 1) -> Tuple[float, bool]:
        sid, idx = unpack_gid(gid)
        sh = self._open_shard(sid)
        sh.hits[idx] = max(int(sh.hits[idx]) + 1, int(min_hits))
        sh.strengths[idx] = min(4.0, float(sh.strengths[idx]) + float(delta_B))
        sh._flush_slot(idx)
        return float(sh.strengths[idx]), bool(sh.hits[idx] >= 3)

    def dot_gid(self, q_vec: np.ndarray, gid: int) -> float:
        """Produit scalaire O(1) sur un seul slot ciblé dans son shard."""
        sid, idx = unpack_gid(gid)
        sh = self._get_existing_shard(sid)
        if sh is None or idx >= sh.count:
            return 0.0
        return float(np.dot(sh.keys[idx], q_vec))

    def dot_gids(self, q_vec: np.ndarray, gids: Sequence[int]) -> Dict[int, float]:
        """Produit scalaire vectorisé uniquement sur les K candidats sélectionnés (O(K), 0 scan N)."""
        by_shard: Dict[int, List[Tuple[int, int]]] = {}
        for g in gids:
            sid, idx = unpack_gid(g)
            sh = self._get_existing_shard(sid)
            if sh is not None and idx < sh.count:
                by_shard.setdefault(sid, []).append((g, idx))
        out: Dict[int, float] = {}
        for sid, pairs in by_shard.items():
            sh = self.shards[sid]
            idxs = [idx for _, idx in pairs]
            sims = sh.keys[idxs] @ q_vec
            for (g, _), s in zip(pairs, sims):
                out[g] = float(s)
        return out

    def cycle_sommeil(self, active_gids: Iterable[int], alpha: float = 0.25, beta: float = 0.04) -> Dict[str, int]:
        """Loi d'EmergenceNodale.lean + TH53-TH55 en O(K) : renforce les actifs touchés sans scanner 250 shards à chaque question !"""
        active_by_shard: Dict[int, List[int]] = {}
        for g in active_gids:
            sid, idx = unpack_gid(g)
            active_by_shard.setdefault(sid, []).append(idx)
        n_protected = 0
        n_cooled = 0
        # Si plus de 4 shards, appliquer la plasticité ciblée O(K) uniquement sur les shards actifs (le refroidissement global appartient au Sommeil Circadien).
        target_sids = list(active_by_shard.keys()) if self.n_shards > 4 else list(self.shards.keys())
        for sid in target_sids:
            sh = self._get_existing_shard(sid)
            if sh is None or sh.count == 0:
                continue
            cnt = sh.count
            if self.n_shards > 4:
                for idx in active_by_shard.get(sid, ()):
                    if idx < cnt:
                        sh.hits[idx] = int(sh.hits[idx]) + 1
                        sh.strengths[idx] = min(4.0, float(sh.strengths[idx]) + float(alpha))
                        sh._flush_slot(idx)
                        if sh.hits[idx] >= 3:
                            n_protected += 1
            else:
                rho = np.zeros(cnt, dtype=np.float32)
                for idx in active_by_shard.get(sid, ()):
                    if idx < cnt:
                        rho[idx] = 1.0
                sh.plasticite_nodale(rho, alpha=alpha, beta=beta, dt=1.0)
                n_protected += int(np.sum(sh.hits[:cnt] >= 3))
                n_cooled += int(np.sum(sh.strengths[:cnt] < 0.40))
        return {"shards": self.n_shards, "total_slots": self.total_count, "proteges_x4": n_protected, "refroidis": n_cooled}
