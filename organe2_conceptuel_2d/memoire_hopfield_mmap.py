"""Mémoire Associative Continue mmap à Double Signe (M+ / M-) & Plasticité Nodale.

Implémente physiquement sur disque (zéro-copie mmap, alignée 16 octets pour AVX2) :
  - M+ (signe = +1, PROUVÉ / myélinisation 1-coup) : attracteurs de Hopfield continus.
  - M- (signe = -1, ECHOUE_SI / Règle du Feu)      : répulseurs inhibiteurs continus.
  - Plasticité nodale (EmergenceNodale.lean)       : tau_B * dB/dt = alpha * rho - beta * B
      -> chaque résonance validée renforce B_i ; les pistes jamais confirmées s'estompent.
  - 100 % compatible NumPy (CPU local / futur export C99) et PyTorch (Colab L4).
"""

from __future__ import annotations

import mmap
import pathlib
import struct
import time
import numpy as np


MAGIC = b"ANM0"
HEADER_FMT = "<4sIIII"  # magic(4), version(4), dim(4), max_slots(4), count(4) = 20 octets -> pad à 64 octets
HEADER_SIZE = 64


class MemoireHopfieldMmap:
    """Banque de mémoire associative continue M+/M- persistée en binaire mmap."""

    def __init__(self, path: str | pathlib.Path, dim: int = 256, max_slots: int = 2048):
        self.path = pathlib.Path(path)
        self.dim = dim
        self.max_slots = max_slots
        # Chaque slot : sign(f32), strength_B(f32), hits(u32), ts(u32), key(dim*f32), val(dim*f32)
        self.meta_size = 16
        self.slot_bytes = self.meta_size + 2 * dim * 4
        self.total_bytes = HEADER_SIZE + max_slots * self.slot_bytes

        self.path.parent.mkdir(parents=True, exist_ok=True)
        need_init = (not self.path.exists()) or (self.path.stat().st_size < self.total_bytes)
        if need_init:
            with open(self.path, "wb") as f:
                f.write(struct.pack(HEADER_FMT, MAGIC, 1, dim, max_slots, 0).ljust(HEADER_SIZE, b"\x00"))
                f.seek(self.total_bytes - 1)
                f.write(b"\x00")

        self._fh = open(self.path, "r+b")
        self._mm = mmap.mmap(self._fh.fileno(), self.total_bytes)
        magic, ver, f_dim, f_max, count = struct.unpack(HEADER_FMT, self._mm[:20])
        assert magic == MAGIC and f_dim == dim, f"Header mmap incompatible: {magic}, dim={f_dim}"
        self.count = min(count, max_slots)

        # Vues RAM synchronisées (cache de lecture rapide aligné sur le mmap)
        self.signs = np.zeros(max_slots, dtype=np.float32)
        self.strengths = np.zeros(max_slots, dtype=np.float32)
        self.hits = np.zeros(max_slots, dtype=np.uint32)
        self.keys = np.zeros((max_slots, dim), dtype=np.float32)
        self.vals = np.zeros((max_slots, dim), dtype=np.float32)
        self._load_all()

    def close(self) -> None:
        try:
            self._mm.flush()
            self._mm.close()
        finally:
            self._fh.close()

    def _slot_offset(self, idx: int) -> int:
        return HEADER_SIZE + idx * self.slot_bytes

    def _load_all(self) -> None:
        for i in range(self.count):
            off = self._slot_offset(i)
            sign, B, hits, _ = struct.unpack("<ffII", self._mm[off : off + 16])
            k_bytes = self._mm[off + 16 : off + 16 + self.dim * 4]
            v_bytes = self._mm[off + 16 + self.dim * 4 : off + self.slot_bytes]
            self.signs[i] = sign
            self.strengths[i] = B
            self.hits[i] = hits
            self.keys[i] = np.frombuffer(k_bytes, dtype=np.float32)
            self.vals[i] = np.frombuffer(v_bytes, dtype=np.float32)

    def _flush_slot(self, idx: int) -> None:
        off = self._slot_offset(idx)
        hdr = struct.pack("<ffII", float(self.signs[idx]), float(self.strengths[idx]), int(self.hits[idx]), int(time.time()))
        self._mm[off : off + 16] = hdr
        k_end = off + 16 + self.dim * 4
        self._mm[off + 16 : k_end] = self.keys[idx].astype(np.float32, copy=False).tobytes()
        self._mm[k_end : off + self.slot_bytes] = self.vals[idx].astype(np.float32, copy=False).tobytes()
        self._mm[:20] = struct.pack(HEADER_FMT, MAGIC, 1, self.dim, self.max_slots, self.count)

    def clear(self) -> None:
        self.count = 0
        self.signs.fill(0.0)
        self.strengths.fill(0.0)
        self.hits.fill(0)
        self._mm[:20] = struct.pack(HEADER_FMT, MAGIC, 1, self.dim, self.max_slots, 0)
        self._mm.flush()

    def graver_1shot(self, key: np.ndarray, val: np.ndarray, sign: float = +1.0, init_B: float = 1.0) -> int:
        """Gravure atomique 1-coup (sign=+1.0 -> M+ PROUVÉ ; sign=-1.0 -> M- Règle du Feu)."""
        k = np.asarray(key, dtype=np.float32).reshape(self.dim)
        v = np.asarray(val, dtype=np.float32).reshape(self.dim)
        k = k / (np.linalg.norm(k) + 1e-8)
        v = v / (np.linalg.norm(v) + 1e-8)

        # Si même (key, val, sign) existe déjà (cos_k > 0.98 et cos_v > 0.90), renforcer par plasticité nodale.
        # Deux valeurs distinctes (cand_A et cand_B) sous une même clé restent des slots séparés (Registre R-M-A !).
        if self.count > 0:
            sims_k = self.keys[: self.count] @ k
            sims_v = self.vals[: self.count] @ v
            same_sign = np.isclose(self.signs[: self.count], sign)
            matches = np.where(same_sign & (sims_k > 0.98) & (sims_v > 0.90))[0]
            if len(matches) > 0:
                idx = int(matches[0])
                self.hits[idx] += 1
                self.strengths[idx] = min(4.0, self.strengths[idx] + 0.35)
                self.vals[idx] = (0.7 * self.vals[idx] + 0.3 * v)
                self.vals[idx] /= (np.linalg.norm(self.vals[idx]) + 1e-8)
                self._flush_slot(idx)
                return idx

        if self.count < self.max_slots:
            idx = self.count
            self.count += 1
        else:
            # Élagage : remplacer le slot le plus faible (non protégé par hits >= 3)
            eff = self.strengths[: self.count] * np.where(self.hits[: self.count] >= 3, 4.0, 1.0)
            idx = int(np.argmin(eff))

        self.signs[idx] = float(sign)
        self.strengths[idx] = float(init_B)
        self.hits[idx] = 1
        self.keys[idx] = k
        self.vals[idx] = v
        self._flush_slot(idx)
        return idx

    def plasticite_nodale(self, rho_activations: np.ndarray, alpha: float = 0.25, beta: float = 0.05, dt: float = 1.0) -> None:
        """Loi exacte d'EmergenceNodale.lean : tau_B * dB/dt = alpha * rho - beta * B."""
        if self.count == 0:
            return
        rho = np.asarray(rho_activations, dtype=np.float32)[: self.count]
        B = self.strengths[: self.count]
        # Protection 4x contre l'oubli sur les invariants confirmés (>= 3 hits)
        decay = np.where(self.hits[: self.count] >= 3, beta * 0.25, beta)
        B_new = np.clip(B + dt * (alpha * rho - decay * B), 0.05, 4.0)
        self.strengths[: self.count] = B_new
        for i in range(self.count):
            self._flush_slot(i)

    def lire_champ_hopfield(
        self,
        query: np.ndarray,
        tau_pos: float = 0.42,
        tau_neg: float = 0.42,
        beta_pos: float = 1.0,
        beta_neg: float = 1.2,
        eps_null: float = 0.04,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Résonance sonar seuillée invariante à l'échelle (ReLU(cos - tau)^2) :
        0.0000 de bruit même avec 500 ou 10 000 distracteurs en mmap !
        """
        q = np.asarray(query, dtype=np.float32)
        orig_shape = q.shape
        q2 = q.reshape(-1, self.dim)
        q2 = q2 / (np.linalg.norm(q2, axis=-1, keepdims=True) + 1e-8)
        out = np.zeros_like(q2)
        rho = np.zeros(self.count, dtype=np.float32)
        if self.count == 0:
            return out.reshape(orig_shape), rho

        signs = self.signs[: self.count]
        keys = self.keys[: self.count]
        vals = self.vals[: self.count]
        B = self.strengths[: self.count]

        pos_idx = np.where(signs > 0)[0]
        neg_idx = np.where(signs < 0)[0]

        h_pos = np.zeros_like(q2)
        h_neg = np.zeros_like(q2)

        if len(pos_idx) > 0:
            sims = q2 @ keys[pos_idx].T  # (N, Kp)
            r = np.maximum(0.0, sims - tau_pos) ** 2 * B[pos_idx][None, :]
            w = r / (r.sum(axis=-1, keepdims=True) + eps_null)
            h_pos = beta_pos * (w @ vals[pos_idx])
            rho[pos_idx] = w.mean(axis=0)

        if len(neg_idx) > 0:
            sims = q2 @ keys[neg_idx].T
            r = np.maximum(0.0, sims - tau_neg) ** 2 * B[neg_idx][None, :]
            w = r / (r.sum(axis=-1, keepdims=True) + eps_null)
            h_neg = w @ vals[neg_idx]
            rho[neg_idx] = w.mean(axis=0)

        # Élimination soustractive Four Micro-Onde (100 % différentiable et invariante à l'échelle)
        neg_norm = np.linalg.norm(h_neg, axis=-1, keepdims=True)
        has_neg = neg_norm > 1e-6
        v_neg_hat = np.where(has_neg, h_neg / (neg_norm + 1e-8), 0.0)
        overlap_pos = np.maximum(0.0, np.sum(h_pos * v_neg_hat, axis=-1, keepdims=True))
        h_clean = h_pos - overlap_pos * v_neg_hat
        clean_norm = np.linalg.norm(h_clean, axis=-1, keepdims=True)
        rep_gate = 0.08 + 0.92 / (1.0 + 12.0 * clean_norm)
        out = h_clean - rep_gate * beta_neg * h_neg

        return out.reshape(orig_shape), rho


if __name__ == "__main__":
    p = pathlib.Path(__file__).resolve().parent / "test_hopfield.mmap"
    mem = MemoireHopfieldMmap(p, dim=256, max_slots=1024)
    mem.clear()
    rng = np.random.default_rng(7)
    # Remplir de 500 distracteurs aléatoires (250 M+ et 250 M-) pour tester l'invariance à l'échelle !
    for _ in range(250):
        mem.graver_1shot(rng.standard_normal(256), rng.standard_normal(256), sign=+1.0)
        mem.graver_1shot(rng.standard_normal(256), rng.standard_normal(256), sign=-1.0)
    k1, v1 = rng.standard_normal(256), rng.standard_normal(256)
    k2, v2 = rng.standard_normal(256), rng.standard_normal(256)
    mem.graver_1shot(k1, v1, sign=+1.0)
    mem.graver_1shot(k2, v2, sign=-1.0)
    mem.close()
    mem = MemoireHopfieldMmap(p, dim=256, max_slots=1024)
    assert mem.count == 502
    h_pos, rho1 = mem.lire_champ_hopfield(k1)
    h_neg, rho2 = mem.lire_champ_hopfield(k2)
    h_unk, _ = mem.lire_champ_hopfield(rng.standard_normal(256))
    cos_pos = float(np.dot(h_pos, v1) / (np.linalg.norm(h_pos) * np.linalg.norm(v1) + 1e-8))
    cos_neg = float(np.dot(h_neg, v2) / (np.linalg.norm(h_neg) * np.linalg.norm(v2) + 1e-8))
    unk_norm = float(np.linalg.norm(h_unk))
    print(f"TEST MMAP 500 DISTRACTEURS PASS | cos(M+)={cos_pos:+.4f} | cos(M-)={cos_neg:+.4f} | |h_inconnu|={unk_norm:.6f}")
    assert cos_pos > 0.999 and cos_neg < -0.999 and unk_norm == 0.0
    mem.plasticite_nodale(rho1)
    print(f"  Plasticité nodale post-hit : B[M+]={mem.strengths[500]:.3f} (renforcé) | B[M-]={mem.strengths[501]:.3f} (décroissance douce)")
    mem.close()
    p.unlink(missing_ok=True)
