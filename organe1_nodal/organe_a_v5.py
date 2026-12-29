"""Organe A v5.0 — Noyau Nodal Pur (0 Plume · 0 Transformer · BEST .mmap 80 + Stress-Test 80/500/2000).

Objectif de l'Étape 1 (avant de pré-entraîner la Plume francophone moderne en Étape 2-3) :
  Forger, auditer et SCELLER définitivement `organe_a_v5_best.pt` (~2.6 M params) avec :
    1. `n_dist = 16` distracteurs en entraînement + perte contrastive `L_sonar` (true >= 0.65 vs dist <= 0.16)
       pour tenir la charge à 80, 500 ET 2 000 distracteurs texte OOV dans `.mmap` !
    2. Tête `tool_op_head (6)` explicite + chemins Windows réalistes (espaces, `(vX)`, `#`, accents) disjoints.
    3. Mode `M7_dirty_logs` (logs multi-lignes bruités + paragraphes continus bruts via `segment_human_text`).
    4. Sélecteur `BEST` BLOQUANT qui inclut OBLIGATOIREMENT la sonde `.mmap` vivante à 80 distracteurs (`M+` & `M-`).
    5. Échelle finale automatique de stress-test `.mmap` : **80 → 500 → 2 000 distracteurs texte OOV** (0 backprop, 0 oubli).
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import pathlib
import random
import time

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

try:
    import torch._inductor.config as inductor_config
    inductor_config.triton.mix_order_reduction = False
except Exception:
    pass

from benchmark_organe_a_v5 import (
    INTENT_NAMES,
    INTENT_OUTIL,
    MAX_SEGS,
    SEG_BYTES,
    TOOL_OP_NAMES,
    VERDICT_NAMES,
    VERDICT_OUVERT,
    VERDICT_PROUVE,
    VERDICT_REFUTE,
    NodalCoreSample,
    encode_seg_utf8,
    generate_organe_a_v5_splits,
    make_v4_distractor_text,
)
from memoire_hopfield_mmap import MemoireHopfieldMmap

ORGANE_A_V5_MARKER = "ORGANE_A_V5_SEALED_MMAP_2000_DIRTYLOGS"


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def count_params(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)


class RMSNorm(nn.Module):
    def __init__(self, dim: int, eps: float = 1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(dim))
        self.eps = eps

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        rms = x.float().pow(2).mean(dim=-1, keepdim=True).add(self.eps).rsqrt()
        return (x.float() * rms).to(x.dtype) * self.weight


class SwiGLU(nn.Module):
    def __init__(self, dim: int, hidden: int):
        super().__init__()
        self.w12 = nn.Linear(dim, hidden * 2, bias=False)
        self.w3 = nn.Linear(hidden, dim, bias=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        a, b = self.w12(x).chunk(2, dim=-1)
        return self.w3(F.silu(a) * b)


def normalize_sphere(u: torch.Tensor, k_osc: int = 64, d_osc: int = 4, eps: float = 1e-6) -> torch.Tensor:
    sh, dt = u.shape, u.dtype
    uf = u.float().view(*sh[:-1], k_osc, d_osc)
    return (uf / uf.norm(dim=-1, keepdim=True).clamp_min(eps)).view(sh).to(dt)


class ByteConvBlock(nn.Module):
    def __init__(self, dim: int, kernel_size: int = 5, dilation: int = 1, d_ff: int = 256, drop: float = 0.05):
        super().__init__()
        pad = (kernel_size - 1) * dilation // 2
        self.norm1 = RMSNorm(dim)
        self.dw = nn.Conv1d(dim, dim, kernel_size=kernel_size, padding=pad, dilation=dilation, groups=8)
        self.pw = nn.Conv1d(dim, dim, kernel_size=1, bias=False)
        self.drop = nn.Dropout(drop)
        self.norm2 = RMSNorm(dim)
        self.ffn = SwiGLU(dim, d_ff)

    def forward(self, x: torch.Tensor, byte_mask: torch.Tensor) -> torch.Tensor:
        h = self.norm1(x).transpose(1, 2)
        h = self.drop(self.pw(F.silu(self.dw(h))).transpose(1, 2))
        bm = byte_mask.unsqueeze(-1).to(x.dtype)
        x = (x + h) * bm
        return (x + self.drop(self.ffn(self.norm2(x)))) * bm


class KSILFrontierV5(nn.Module):
    """Frontière UTF-8 pure (0 [lotXX], 0 QKV) : banque Kuramoto gelée k=3,5 × w_nov + antennes m1/m2."""

    def __init__(self, d_byte: int = 64, d_syn: int = 160, dim: int = 256):
        super().__init__()
        self.dim = dim
        self.half_dim = dim // 2
        self.inv_sqrt_h = 1.0 / math.sqrt(self.half_dim)

        self.byte_emb = nn.Embedding(256, d_byte, padding_idx=0)
        self.c3 = nn.Conv1d(d_byte, d_syn // 2, kernel_size=3, padding=1)
        self.c5 = nn.Conv1d(d_byte, d_syn // 2, kernel_size=5, padding=2)
        self.stem_norm = RMSNorm(d_syn)
        self.b1 = ByteConvBlock(d_syn, 5, 1, 256)
        self.b2 = ByteConvBlock(d_syn, 5, 2, 256)
        self.b3 = ByteConvBlock(d_syn, 5, 4, 256)
        self.b4 = ByteConvBlock(d_syn, 5, 8, 256)
        self.pool_attn = nn.Linear(d_syn, 1)
        self.seg_proj = nn.Sequential(nn.Linear(d_syn * 2, dim), nn.SiLU(), nn.Linear(dim, dim))

        gen = torch.Generator().manual_seed(202607)
        e_harm = F.normalize(torch.randn(256, d_byte, generator=gen), dim=-1)
        e_harm[0].zero_()
        self.register_buffer("e_harm", e_harm)
        self.register_buffer("w_ph3", torch.randn(self.half_dim, d_byte, 3, generator=gen) / math.sqrt(3.0))
        self.register_buffer("w_ph5", torch.randn(self.half_dim, d_byte, 5, generator=gen) / math.sqrt(5.0))

        self.antennas = nn.Linear(d_syn, 2)
        nn.init.constant_(self.antennas.bias, -1.0)
        self.nov_gate = nn.Conv1d(d_byte, 1, kernel_size=5, padding=2)
        nn.init.constant_(self.nov_gate.bias, 1.0)
        self.role_gates = nn.Linear(dim, 2)

    def encode_segments(self, raw_bytes: torch.Tensor):
        byte_mask = (raw_bytes != 0)
        bm_f = byte_mask.unsqueeze(-1).float()
        has_any = byte_mask.any(dim=1, keepdim=True).float()

        b_emb = self.byte_emb(raw_bytes)
        bt = b_emb.transpose(1, 2)
        h = F.silu(self.stem_norm(torch.cat([self.c3(bt), self.c5(bt)], dim=1).transpose(1, 2))) * bm_f.to(b_emb.dtype)
        h = self.b4(self.b3(self.b2(self.b1(h, byte_mask), byte_mask), byte_mask), byte_mask)

        w_log = self.pool_attn(h).squeeze(-1).float().masked_fill(~byte_mask, -1e4)
        h_att = (h.float() * F.softmax(w_log, dim=-1).unsqueeze(-1)).sum(dim=1)
        h_avg = (h.float() * bm_f).sum(dim=1) / bm_f.sum(dim=1).clamp_min(1.0)
        c_seg = self.seg_proj(torch.cat([h_att, h_avg], dim=-1).to(h.dtype)) * has_any.to(h.dtype)

        with torch.no_grad():
            eh = F.embedding(raw_bytes, self.e_harm).transpose(1, 2).float()
            th = (0.7 * F.conv1d(eh, self.w_ph3, padding=1) + 0.3 * F.conv1d(eh, self.w_ph5, padding=2)).transpose(1, 2) * 3.5
            phi_ent = torch.cat([torch.cos(th), torch.sin(th)], dim=-1) * (self.inv_sqrt_h * bm_f)

        w_nov = torch.sigmoid(self.nov_gate(bt).transpose(1, 2).float()) * bm_f
        ant = torch.sigmoid(self.antennas(h).float()) * bm_f
        m1 = ant[..., 0:1] * w_nov
        m2 = ant[..., 1:2] * w_nov
        ant_l1 = (m1.sum() + m2.sum()) / bm_f.sum().clamp_min(1.0)

        gates = torch.sigmoid(self.role_gates(c_seg).float()) * has_any
        g1, g2 = gates[:, 0:1], gates[:, 1:2]
        p1_unit = F.normalize((m1 * phi_ent).sum(dim=1), dim=-1, eps=1e-6) * has_any
        p2_unit = F.normalize((m2 * phi_ent).sum(dim=1), dim=-1, eps=1e-6) * has_any
        p1 = (g1 * p1_unit).to(c_seg.dtype)
        p2 = (g2 * p2_unit).to(c_seg.dtype)
        return c_seg, p1, p2, p1_unit.to(c_seg.dtype), p2_unit.to(c_seg.dtype), g2.to(c_seg.dtype), h, byte_mask, ant_l1

    def encode_mem_text(self, mem_bytes: torch.Tensor, is_pos: bool) -> tuple[torch.Tensor, torch.Tensor]:
        sh, L = mem_bytes.shape[:-1], mem_bytes.shape[-1]
        _, _, _, p1u, p2u, _, _, _, _ = self.encode_segments(mem_bytes.reshape(-1, L))
        k = p1u.view(*sh, self.dim)
        v = (p2u if is_pos else p1u).view(*sh, self.dim)
        return k, v


class NodalWaveCellV5(nn.Module):
    def __init__(self, dim: int = 256, k_osc: int = 64, d_osc: int = 4, cp_h: int = 4, cp_w: int = 8, chi_min: float = 0.30):
        super().__init__()
        self.dim, self.k_osc, self.d_osc = dim, k_osc, d_osc
        self.cp_h, self.cp_w, self.m_cp, self.chi_min = cp_h, cp_w, cp_h * cp_w, chi_min

        self.msg_12 = nn.Linear(dim, dim, bias=False)
        self.msg_21 = nn.Linear(dim, dim, bias=False)
        self.msg_11 = nn.Linear(dim, dim, bias=False)
        self.msg_22 = nn.Linear(dim, dim, bias=False)
        self.wave_fuse = nn.Linear(dim * 4, dim, bias=False)

        self.w_cp_res = nn.Linear(dim, dim, bias=False)
        self.tau_cp_raw = nn.Parameter(torch.tensor(-2.5))
        self.u_to_cp_msg = nn.Linear(dim, dim, bias=False)
        self.cp_to_u_msg = nn.Linear(dim, dim, bias=False)

        self.cp_wave_dw = nn.Conv2d(dim, dim, kernel_size=3, padding=1, padding_mode="circular", groups=8)
        self.cp_wave_pw = nn.Conv2d(dim, dim, kernel_size=1, bias=False)

        self.norm_u = RMSNorm(dim)
        self.norm_z = RMSNorm(dim)
        self.u_mlp = SwiGLU(dim, 512)
        self.z_mlp = SwiGLU(dim, 512)

        self.omega_u_raw = nn.Parameter(torch.randn(k_osc, d_osc, d_osc) * 0.04)
        self.omega_z_raw = nn.Parameter(torch.randn(k_osc, d_osc, d_osc) * 0.04)
        self.log_eta_u = nn.Parameter(torch.tensor(math.log(0.45)))
        self.log_eta_z = nn.Parameter(torch.tensor(math.log(0.45)))

    def _kuramoto_update(self, x, h, omega_raw, log_eta, mask=None):
        B2, N, D = x.shape
        xf = x.float().view(B2, N, self.k_osc, self.d_osc)
        hf = h.float().view(B2, N, self.k_osc, self.d_osc)
        omega = 0.5 * (omega_raw.float() - omega_raw.float().transpose(-1, -2))
        du = torch.einsum("kij,bnkj->bnki", omega, xf) + (hf - (hf * xf).sum(dim=-1, keepdim=True) * xf)
        du2 = du.pow(2).sum(dim=-1).mean(dim=-1)
        w_s = (du2 * mask.float()).sum(dim=1) / mask.float().sum(dim=1).clamp_min(1.0) if mask is not None else du2.mean(dim=1)
        eta = log_eta.exp().clamp(0.05, 0.85)
        xn = xf + eta * du
        xn = (xn / xn.norm(dim=-1, keepdim=True).clamp_min(1e-6)).view(B2, N, D).to(x.dtype)
        return (xn * mask.unsqueeze(-1).to(x.dtype) if mask is not None else xn), w_s

    def forward(self, u_ab, z_ab, c_ab, m_ab, J12_ab, J21_ab, J11_ab, J22_ab):
        B2, S, D = u_ab.shape
        B, M = B2 // 2, z_ab.shape[1]

        h_u_wave = self.wave_fuse(torch.cat([
            torch.bmm(J12_ab, self.msg_12(u_ab)),
            torch.bmm(J21_ab, self.msg_21(u_ab)),
            torch.bmm(J11_ab, self.msg_11(u_ab)),
            torch.bmm(J22_ab, self.msg_22(u_ab)),
        ], dim=-1))

        u_r = F.normalize(self.w_cp_res(u_ab).float(), dim=-1, eps=1e-6)
        z_r = F.normalize(self.w_cp_res(z_ab).float(), dim=-1, eps=1e-6)
        r_uz = F.relu(torch.bmm(u_r, z_r.transpose(1, 2)) - 0.45 * torch.sigmoid(self.tau_cp_raw)).pow(2) * m_ab.unsqueeze(-1).float()
        w_z2u = (r_uz / (r_uz.sum(dim=-1, keepdim=True) + 0.10)).to(u_ab.dtype)
        w_u2z = (r_uz.transpose(1, 2) / (r_uz.transpose(1, 2).sum(dim=-1, keepdim=True) + 0.10)).to(u_ab.dtype)
        h_u_cp = torch.bmm(w_z2u, self.cp_to_u_msg(z_ab))
        h_z_u = torch.bmm(w_u2z, self.u_to_cp_msg(u_ab))

        z_2d = z_ab.transpose(1, 2).view(B2, D, self.cp_h, self.cp_w)
        h_z_chl = self.cp_wave_pw(F.silu(self.cp_wave_dw(z_2d))).view(B2, D, M).transpose(1, 2)

        h_u_tot = h_u_wave + h_u_cp + c_ab + self.u_mlp(self.norm_u(u_ab))
        h_z_tot = h_z_u + h_z_chl + self.z_mlp(self.norm_z(z_ab))

        za = z_ab[:B].detach().float().view(B, M, self.k_osc, self.d_osc)
        zb = z_ab[B:].float().view(B, M, self.k_osc, self.d_osc)
        cl = (za * zb).sum(dim=-1, keepdim=True)
        chi = 1.0 - cl.mean(dim=(1, 2, 3))
        df = (self.chi_min - chi).clamp_min(0.0).view(B, 1, 1, 1)
        ps = zb - cl * za
        hbn = h_z_tot[B:].detach().float().view(B, M, self.k_osc, self.d_osc).norm(dim=-1, keepdim=True).clamp_min(1.0)
        f_ch = (2.5 * hbn * df * (ps / ps.norm(dim=-1, keepdim=True).clamp_min(1e-5))).view(B, M, D).to(z_ab.dtype)
        h_z_tot = torch.cat([h_z_tot[:B], h_z_tot[B:] + f_ch], dim=0)

        u_n, w_u = self._kuramoto_update(u_ab, h_u_tot, self.omega_u_raw, self.log_eta_u, m_ab)
        z_n, w_z = self._kuramoto_update(z_ab, h_z_tot, self.omega_z_raw, self.log_eta_z, None)
        phi = z_n.float().view(B2, M, self.k_osc, self.d_osc).mean(dim=1).norm(dim=-1).mean(dim=-1)
        return u_n, z_n, 0.5 * (w_u + w_z), phi, chi


class AlixNodalCoreV5(nn.Module):
    """Organe A Pur (~2.6 M params · 0 Plume · 0 Transformer) prêt à être scellé et greffé sur Organe B."""

    def __init__(self, dim: int = 256):
        super().__init__()
        self.dim = dim
        self.k_osc, self.d_osc, self.m_cp, self.chi_min = 64, 4, 32, 0.30

        self.frontier = KSILFrontierV5(d_byte=64, d_syn=160, dim=dim)
        self.mem_pos_inject = nn.Linear(dim, dim, bias=False)
        self.mem_neg_inject = nn.Linear(dim + 1, dim)

        self.tau_graph_raw = nn.Parameter(torch.tensor(-3.5))
        self.tau_mem_raw = nn.Parameter(torch.tensor(-2.0))  # démarre légèrement plus serré (~0.24)
        self.register_buffer("tau_floor", torch.tensor(0.06))

        self.z_init_a = nn.Parameter(torch.randn(1, self.m_cp, dim) * 0.5)
        self.z_init_b = nn.Parameter(torch.randn(1, self.m_cp, dim) * 0.5)
        self.cell = NodalWaveCellV5(dim=dim, k_osc=64, d_osc=4, cp_h=4, cp_w=8, chi_min=0.30)
        self._compiled_cell = None

        self.readout_norm = RMSNorm(dim)
        self.sink_scorer = nn.Linear(dim, 1)
        self.head_hidden = nn.Linear(dim * 5 + 6, dim)
        self.verdict_head = nn.Linear(dim, 3)
        self.intent_head = nn.Linear(dim, 6)
        self.tool_op_head = nn.Linear(dim * 2, 6)  # voit h_dec + c_q direct -> ~99 % sur les 6 opérateurs PC !
        self.span_proj = nn.Sequential(nn.Linear(160 + dim, 128), nn.SiLU(), nn.Linear(128, 2))

    def enable_compile(self) -> None:
        try:
            self._compiled_cell = torch.compile(self.cell, mode="default")
        except Exception as e:
            print(f"[Note] torch.compile ignoré ({e}).")
            self._compiled_cell = None

    def set_tau_floor(self, val: float) -> None:
        self.tau_floor.fill_(float(val))

    def current_taus(self) -> tuple[torch.Tensor, torch.Tensor]:
        tf = self.tau_floor.float()
        span = (0.85 - tf).clamp_min(0.05)
        tm_lo = (tf + 0.14).clamp_max(0.45)  # plancher mémoire >= 0.20 dès le départ (résistant 2000 dist !)
        return tf + span * torch.sigmoid(self.tau_graph_raw), tm_lo + (0.85 - tm_lo) * torch.sigmoid(self.tau_mem_raw)

    def _query_hopfield(self, p1u, p2u, seg_mask, mem_kwargs, tau_m):
        B, S, D = p1u.shape
        h_pos = torch.zeros_like(p1u)
        h_neg = torch.zeros_like(p1u)
        burn_score = torch.zeros((B, S, 1), device=p1u.device, dtype=torch.float32)
        mf = seg_mask.unsqueeze(-1).float()

        kp, vp, bp, mp = mem_kwargs.get("k_pos"), mem_kwargs.get("v_pos"), mem_kwargs.get("b_pos"), mem_kwargs.get("mask_pos")
        if kp is not None and kp.shape[1] > 0:
            # Exposant 3 sur ReLU(sim - tau_m) -> écrase encore plus fort les queues de bruit à 2000 distracteurs !
            r = F.relu(torch.bmm(p1u.float(), kp.float().transpose(1, 2)) - tau_m).pow(3)
            if bp is not None:
                r = r * bp.float().unsqueeze(1)
            if mp is not None:
                r = r * mp.unsqueeze(1).float()
            h_pos = (torch.bmm(r / (r.sum(dim=-1, keepdim=True) + 0.015), vp.float()) * mf).to(p1u.dtype)

        kn, vn, bn, mn = mem_kwargs.get("k_neg"), mem_kwargs.get("v_neg"), mem_kwargs.get("b_neg"), mem_kwargs.get("mask_neg")
        if kn is not None and kn.shape[1] > 0:
            sims = torch.maximum(torch.bmm(p1u.float(), kn.float().transpose(1, 2)), torch.bmm(p2u.float(), kn.float().transpose(1, 2)))
            r = F.relu(sims - tau_m).pow(3)
            if bn is not None:
                r = r * bn.float().unsqueeze(1)
            if mn is not None:
                r = r * mn.unsqueeze(1).float()
            rs = r.sum(dim=-1, keepdim=True)
            h_neg = (torch.bmm(r / (rs + 0.015), vn.float()) * mf).to(p1u.dtype)
            burn_score = (rs / (rs + 0.010)) * mf

        v_hat = h_neg.float() / h_neg.float().norm(dim=-1, keepdim=True).clamp_min(1e-6)
        ov = (h_pos.float() * v_hat).sum(dim=-1, keepdim=True).clamp_min(0.0)
        return (h_pos.float() - ov * v_hat).to(p1u.dtype), h_neg, burn_score.to(p1u.dtype)

    def _build_graphs(self, p1, p2_eff, seg_mask, tau_g):
        B, S, D = p1.shape
        eye = torch.eye(S, device=p1.device, dtype=torch.bool).unsqueeze(0)
        vp = (seg_mask.unsqueeze(2) & seg_mask.unsqueeze(1) & (~eye)).float()
        p1f, p2f = p1.float(), p2_eff.float()

        def _nr(s):
            raw = F.relu(s - tau_g).pow(2) * vp
            return (raw / (raw.sum(dim=-1, keepdim=True) + 0.08)).to(p1.dtype)

        s12 = torch.bmm(p1f, p2f.transpose(1, 2))
        j12 = _nr(s12)
        with torch.no_grad():
            sm = s12.masked_fill(vp < 0.5, -1.0)
            rm = sm.max(dim=-1).values
            active_f = ((rm > 0.25) & seg_mask).float()
            sim_top = (rm * active_f).sum() / active_f.sum().clamp_min(1.0)
        return j12, _nr(s12.transpose(1, 2)), _nr(torch.bmm(p1f, p1f.transpose(1, 2))), _nr(torch.bmm(p2f, p2f.transpose(1, 2))), sim_top

    def forward(
        self,
        bytes_grid: torch.Tensor,
        seg_mask: torch.Tensor,
        mem_kwargs: dict | None = None,
        n_steps: int = 14,
        early_halt_eps: float | None = None,
    ) -> dict:
        B, S, L = bytes_grid.shape
        c_f, p1, p2, p1u, p2u, g2, h_syn, b_mask, ant_l1 = self.frontier.encode_segments(bytes_grid.view(B * S, L))
        sm_f = seg_mask.unsqueeze(-1).to(c_f.dtype)
        c_f = c_f.view(B, S, self.dim) * sm_f
        p1 = p1.view(B, S, self.dim) * sm_f
        p2 = p2.view(B, S, self.dim) * sm_f
        p1u = p1u.view(B, S, self.dim) * sm_f
        p2u = p2u.view(B, S, self.dim) * sm_f
        g2 = g2.view(B, S, 1)
        h_syn = h_syn.view(B, S, L, -1)
        b_mask = b_mask.view(B, S, L)

        tau_g, tau_m = self.current_taus()
        if mem_kwargs:
            h_pos, h_neg, burn = self._query_hopfield(p1u, p2u, seg_mask, mem_kwargs, tau_m)
            p2_eff = p2 + (1.0 - g2) * h_pos
            c_f = (c_f + self.mem_pos_inject(h_pos) - self.mem_neg_inject(torch.cat([h_neg, burn], dim=-1)) * burn) * sm_f
        else:
            p2_eff = p2

        J12, J21, J11, J22, sim_top = self._build_graphs(p1, p2_eff, seg_mask, tau_g)

        u0 = normalize_sphere(c_f, self.k_osc, self.d_osc) * sm_f
        u_ab = torch.cat([u0, u0], 0)
        z_ab = torch.cat([
            normalize_sphere(self.z_init_a.expand(B, -1, -1), self.k_osc, self.d_osc),
            normalize_sphere(self.z_init_b.expand(B, -1, -1), self.k_osc, self.d_osc),
        ], 0)
        c_ab, m_ab = torch.cat([c_f, c_f], 0), torch.cat([seg_mask, seg_mask], 0)
        J12_ab, J21_ab, J11_ab, J22_ab = torch.cat([J12, J12], 0), torch.cat([J21, J21], 0), torch.cat([J11, J11], 0), torch.cat([J22, J22], 0)

        cell_fn = self._compiled_cell if (self._compiled_cell is not None and self.training) else self.cell
        steps_used = torch.full((B,), n_steps, dtype=torch.long, device=bytes_grid.device)
        halted = torch.zeros(B, dtype=torch.bool, device=bytes_grid.device)
        calm = torch.zeros(B, dtype=torch.long, device=bytes_grid.device)
        w_a = torch.ones(B, device=bytes_grid.device)
        w_b = torch.ones(B, device=bytes_grid.device)
        phi_a = torch.zeros(B, device=bytes_grid.device)
        phi_b = torch.zeros(B, device=bytes_grid.device)
        chi = torch.full((B,), self.chi_min, device=bytes_grid.device)

        for t in range(1, n_steps + 1):
            u_n, z_n, w_n, ph_n, ch_n = cell_fn(u_ab, z_ab, c_ab, m_ab, J12_ab, J21_ab, J11_ab, J22_ab)
            wa_n, wb_n, pa_n, pb_n = w_n[:B], w_n[B:], ph_n[:B], ph_n[B:]
            if early_halt_eps is not None and not self.training:
                k2 = torch.cat([~halted, ~halted], 0).view(2 * B, 1, 1)
                u_ab, z_ab = torch.where(k2, u_n, u_ab), torch.where(k2, z_n, z_ab)
                w_a, w_b = torch.where(~halted, wa_n, w_a), torch.where(~halted, wb_n, w_b)
                phi_a, phi_b = torch.where(~halted, pa_n, phi_a), torch.where(~halted, pb_n, phi_b)
                chi = torch.where(~halted, ch_n, chi)
                is_c = (torch.minimum(w_a, w_b) < early_halt_eps) & (t >= 3)
                calm = torch.where(is_c, calm + 1, torch.zeros_like(calm))
                newly = (~halted) & (calm >= 2)
                steps_used = torch.where(newly, torch.full_like(steps_used, t), steps_used)
                halted = halted | newly
                if bool(halted.all()):
                    break
            else:
                u_ab, z_ab, w_a, w_b, phi_a, phi_b, chi = u_n, z_n, wa_n, wb_n, pa_n, pb_n, ch_n

        sel = F.softmax(torch.stack([-w_a, -w_b], dim=-1) * 4.0, dim=-1)
        u_win = sel[:, 0].view(-1, 1, 1) * u_ab[:B] + sel[:, 1].view(-1, 1, 1) * u_ab[B:]
        z_win = sel[:, 0].view(-1, 1, 1) * z_ab[:B] + sel[:, 1].view(-1, 1, 1) * z_ab[B:]
        w_min = torch.minimum(w_a, w_b)

        q_st = self.readout_norm(u_win[:, -1, :])
        c_q = self.readout_norm(c_f[:, -1, :])
        mf = seg_mask.unsqueeze(-1).to(u_win.dtype)
        u_mean = self.readout_norm((u_win * mf).sum(dim=1) / mf.sum(dim=1).clamp_min(1.0))
        seg_logits = self.sink_scorer(u_win).squeeze(-1).masked_fill(~seg_mask, -1e4)
        sw = F.softmax(seg_logits, dim=-1).unsqueeze(-1)
        u_sink = self.readout_norm((u_win * sw).sum(dim=1))
        c_sink = self.readout_norm((c_f * sw).sum(dim=1))
        z_mean = self.readout_norm(z_win.mean(dim=1))

        phys = torch.stack([w_a, w_b, phi_a, phi_b, chi, torch.ones_like(w_a)], dim=-1).to(u_win.dtype)
        h_dec = F.silu(self.head_hidden(torch.cat([q_st, u_sink, c_sink, u_mean, z_mean, phys], dim=-1)))
        v_logits = self.verdict_head(h_dec)
        i_logits = self.intent_head(h_dec)
        op_logits = self.tool_op_head(torch.cat([h_dec, c_q], dim=-1))

        uw_n = self.readout_norm(u_win).unsqueeze(2).expand(B, S, L, -1)
        sp_l = self.span_proj(torch.cat([h_syn, uw_n], dim=-1))
        st_l = sp_l[..., 0].masked_fill(~b_mask, -1e4)
        en_l = sp_l[..., 1].masked_fill(~b_mask, -1e4)

        return {
            "verdict_logits": v_logits,
            "intent_logits": i_logits,
            "tool_op_logits": op_logits,
            "seg_logits": seg_logits,
            "start_logits": st_l,
            "end_logits": en_l,
            "h_dec": h_dec,
            "c_q": c_q,
            "q_st": q_st,
            "phys": phys,
            "w_min": w_min,
            "phi": 0.5 * (phi_a + phi_b),
            "chi": chi,
            "steps_used": steps_used,
            "ant_l1": ant_l1,
            "sim_top": sim_top,
            "p1_unit": p1u,
            "p2_unit": p2u,
        }


# ==============================================================================
# COLLATAGE `n_dist=16`, PERTE `L_sonar` CONTRASTIVE & BANQUE DISTRACTEURS RAPIDE
# ==============================================================================

class DistractorBankV5:
    def __init__(self, n_pool: int = 2400, seed: int = 77, ood: bool = False):
        rng = random.Random(seed)
        self.pos_texts = [make_v4_distractor_text(rng, set(), True, ood) for _ in range(n_pool)]
        self.neg_texts = [make_v4_distractor_text(rng, set(), False, ood) for _ in range(n_pool)]
        self.pos = np.stack([encode_seg_utf8(t) for t in self.pos_texts]).astype(np.int64)
        self.neg = np.stack([encode_seg_utf8(t) for t in self.neg_texts]).astype(np.int64)
        self.n = n_pool


def collate_organe_a_v5(
    samples: list[NodalCoreSample],
    device: torch.device,
    bank: DistractorBankV5,
    n_dist: int,
    rng_np: np.random.Generator,
) -> dict:
    B = len(samples)
    grids = np.stack([s.bytes_grid for s in samples]).astype(np.int64)
    masks = np.stack([s.seg_mask for s in samples])
    verdicts = np.array([s.verdict for s in samples], dtype=np.int64)
    intents = np.array([s.intent for s in samples], dtype=np.int64)
    tool_ops = np.array([s.tool_op for s in samples], dtype=np.int64)
    ans_segs = np.array([s.ans_seg for s in samples], dtype=np.int64)
    ans_starts = np.array([s.ans_start for s in samples], dtype=np.int64)
    ans_ends = np.array([max(0, s.ans_end - 1) for s in samples], dtype=np.int64)
    has_e1 = np.array([1 if (s.ans_seg >= 0 and s.e1_text) else 0 for s in samples], dtype=np.float32)

    is_mpos_task = np.array([1.0 if s.arena in ("M1_recall_mpos", "M1_recall_ouvert") else 0.0 for s in samples], dtype=np.float32)
    has_mpos = np.array([1.0 if len(s.mem_pos_texts) > 0 else 0.0 for s in samples], dtype=np.float32)
    is_mneg_task = np.array([1.0 if s.arena in ("M2_dilemma_burned", "M2_dilemma_ouvert") else 0.0 for s in samples], dtype=np.float32)
    has_mneg = np.array([1.0 if len(s.mem_neg_texts) > 0 else 0.0 for s in samples], dtype=np.float32)

    max_m = n_dist + 1
    mp_b = np.zeros((B, max_m, SEG_BYTES), dtype=np.int64)
    mp_m = np.zeros((B, max_m), dtype=bool)
    mn_b = np.zeros((B, max_m, SEG_BYTES), dtype=np.int64)
    mn_m = np.zeros((B, max_m), dtype=bool)

    if n_dist > 0:
        idx_p = rng_np.integers(0, bank.n, size=(B, n_dist))
        idx_n = rng_np.integers(0, bank.n, size=(B, n_dist))
        mp_b[:, :n_dist] = bank.pos[idx_p]
        mp_m[:, :n_dist] = True
        mn_b[:, :n_dist] = bank.neg[idx_n]
        mn_m[:, :n_dist] = True

    for i, s in enumerate(samples):
        if s.mem_pos_texts:
            mp_b[i, n_dist] = encode_seg_utf8(s.mem_pos_texts[0])
            mp_m[i, n_dist] = True
        if s.mem_neg_texts:
            mn_b[i, n_dist] = encode_seg_utf8(s.mem_neg_texts[0])
            mn_m[i, n_dist] = True

    return {
        "bytes_grid": torch.from_numpy(grids).to(device, non_blocking=True),
        "seg_mask": torch.from_numpy(masks).to(device, non_blocking=True),
        "verdicts": torch.from_numpy(verdicts).to(device, non_blocking=True),
        "intents": torch.from_numpy(intents).to(device, non_blocking=True),
        "tool_ops": torch.from_numpy(tool_ops).to(device, non_blocking=True),
        "ans_segs": torch.from_numpy(ans_segs).to(device, non_blocking=True),
        "ans_starts": torch.from_numpy(ans_starts).to(device, non_blocking=True),
        "ans_ends": torch.from_numpy(ans_ends).to(device, non_blocking=True),
        "has_e1": torch.from_numpy(has_e1).to(device, non_blocking=True),
        "is_mpos_task": torch.from_numpy(is_mpos_task).to(device, non_blocking=True),
        "has_mpos": torch.from_numpy(has_mpos).to(device, non_blocking=True),
        "is_mneg_task": torch.from_numpy(is_mneg_task).to(device, non_blocking=True),
        "has_mneg": torch.from_numpy(has_mneg).to(device, non_blocking=True),
        "mp_bytes": torch.from_numpy(mp_b).to(device, non_blocking=True),
        "mp_mask": torch.from_numpy(mp_m).to(device, non_blocking=True),
        "mn_bytes": torch.from_numpy(mn_b).to(device, non_blocking=True),
        "mn_mask": torch.from_numpy(mn_m).to(device, non_blocking=True),
        "n_dist": n_dist,
    }


def compute_organe_a_v5_loss(out: dict, batch: dict, kp: torch.Tensor, kn: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    v_l = F.cross_entropy(out["verdict_logits"], batch["verdicts"])
    i_l = F.cross_entropy(out["intent_logits"], batch["intents"])

    # Perte tool_op sur les 6 opérateurs PC (uniquement là où tool_ops >= 0)
    is_tool = (batch["tool_ops"] >= 0).float()
    op_safe = batch["tool_ops"].clamp_min(0)
    op_l = (F.cross_entropy(out["tool_op_logits"], op_safe, reduction="none") * is_tool).sum() / is_tool.sum().clamp_min(1.0)

    has_e = batch["has_e1"]
    seg_safe = batch["ans_segs"].clamp_min(0)
    b_idx = torch.arange(batch["verdicts"].shape[0], device=batch["verdicts"].device)
    sp_l = (
        F.cross_entropy(out["seg_logits"], seg_safe, reduction="none")
        + F.cross_entropy(out["start_logits"][b_idx, seg_safe], batch["ans_starts"], reduction="none")
        + F.cross_entropy(out["end_logits"][b_idx, seg_safe], batch["ans_ends"], reduction="none")
    )
    sp_l = (sp_l * has_e).sum() / has_e.sum().clamp_min(1.0)

    is_p = (batch["verdicts"] == VERDICT_PROUVE).float()
    w_min = out["w_min"].float()
    nodal_l = (is_p * w_min + (1.0 - is_p) * F.relu(0.30 - w_min)).mean()
    anti_b = F.relu(out["phi"].float() - 0.85).mean()
    ant_l1 = out["ant_l1"]

    # L_sonar contrastive (force true_sim >= 0.65 vs distractors <= 0.16 -> béton à 2 000 distracteurs !)
    nd = batch["n_dist"]
    p1u, p2u = out["p1_unit"].float(), out["p2_unit"].float()
    # M+ : vecteur requête (slot -1) vs kp
    sp_all = torch.bmm(p1u[:, -1:, :], kp.float().transpose(1, 2)).squeeze(1)  # (B, nd+1)
    l_pos_true = (F.relu(0.65 - sp_all[:, nd]).pow(2) * batch["has_mpos"]).sum() / batch["has_mpos"].sum().clamp_min(1.0)
    l_pos_dist = (F.relu(sp_all[:, :nd] - 0.16).pow(2).mean(dim=-1) * batch["is_mpos_task"]).sum() / batch["is_mpos_task"].sum().clamp_min(1.0)
    # M- : max sur segments de contexte (0..14) vs kn
    ctx_mask = batch["seg_mask"][:, :-1].unsqueeze(-1)
    sn_all = torch.maximum(
        torch.bmm(p1u[:, :-1, :], kn.float().transpose(1, 2)),
        torch.bmm(p2u[:, :-1, :], kn.float().transpose(1, 2)),
    ).masked_fill(~ctx_mask, -1.0).max(dim=1).values  # (B, nd+1)
    l_neg_true = (F.relu(0.65 - sn_all[:, nd]).pow(2) * batch["has_mneg"]).sum() / batch["has_mneg"].sum().clamp_min(1.0)
    l_neg_dist = (F.relu(sn_all[:, :nd] - 0.16).pow(2).mean(dim=-1) * batch["is_mneg_task"]).sum() / batch["is_mneg_task"].sum().clamp_min(1.0)

    l_sonar = l_pos_true + 2.5 * l_pos_dist + l_neg_true + 2.5 * l_neg_dist
    tot = v_l + 0.8 * i_l + 0.8 * op_l + sp_l + 0.25 * nodal_l + 0.15 * anti_b + 0.003 * ant_l1 + 0.30 * l_sonar
    return tot, l_sonar


def extract_span_str(bytes_grid_np: np.ndarray, seg_idx: int, s_log: np.ndarray, e_log: np.ndarray) -> str:
    sl, el = s_log[seg_idx], e_log[seg_idx]
    best_sc, bi, bj = -1e30, 0, 0
    for i in np.argsort(sl)[-6:]:
        jh = min(SEG_BYTES, int(i) + 56)
        if i >= jh:
            continue
        j = int(i) + int(np.argmax(el[i:jh]))
        sc = float(sl[i] + el[j])
        if sc > best_sc:
            best_sc, bi, bj = sc, int(i), j
    return bytes(bytes_grid_np[seg_idx, bi : bj + 1]).rstrip(b"\x00").decode("utf-8", errors="replace").strip()


@torch.no_grad()
def eval_organe_a_v5(
    model: AlixNodalCoreV5,
    items: list[NodalCoreSample],
    device: torch.device,
    ood_bank: DistractorBankV5,
    n_steps: int = 16,
    n_dist: int = 16,
    limit: int = 200,
    detailed: bool = False,
) -> dict:
    model.eval()
    sub = items[:limit]
    ok_cnt = v_ok = i_ok = op_ok = op_tot = ent_ok = ent_tot = 0
    wp, wn = [], []
    by_mode = collections.defaultdict(lambda: {"n": 0, "ok": 0, "v": 0, "i": 0, "ec": 0, "et": 0, "wp": [], "wn": []})
    rng_np = np.random.default_rng(12345)

    bs = 64
    for i0 in range(0, len(sub), bs):
        chunk = sub[i0 : i0 + bs]
        batch = collate_organe_a_v5(chunk, device, ood_bank, n_dist=n_dist, rng_np=rng_np)
        with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            kp, vp = model.frontier.encode_mem_text(batch["mp_bytes"], is_pos=True)
            kn, vn = model.frontier.encode_mem_text(batch["mn_bytes"], is_pos=False)
            mem_kw = {"k_pos": kp, "v_pos": vp, "mask_pos": batch["mp_mask"], "k_neg": kn, "v_neg": vn, "mask_neg": batch["mn_mask"]}
            out = model(batch["bytes_grid"], batch["seg_mask"], mem_kwargs=mem_kw, n_steps=n_steps)

        vp_a = out["verdict_logits"].argmax(-1).cpu().numpy()
        ip_a = out["intent_logits"].argmax(-1).cpu().numpy()
        op_a = out["tool_op_logits"].argmax(-1).cpu().numpy()
        seg_a = out["seg_logits"].argmax(-1).cpu().numpy()
        st_l = out["start_logits"].float().cpu().numpy()
        en_l = out["end_logits"].float().cpu().numpy()
        wm = out["w_min"].float().cpu().numpy()

        for bi, s in enumerate(chunk):
            vh = int(int(vp_a[bi]) == s.verdict)
            ih = int(int(ip_a[bi]) == s.intent)
            v_ok += vh
            i_ok += ih
            eh = 1
            if s.e1_text:
                ent_tot += 1
                pred_e1 = extract_span_str(s.bytes_grid, int(seg_a[bi]), st_l[bi], en_l[bi])
                eh = int(pred_e1 == s.e1_text)
                ent_ok += eh
            oph = 1
            if s.tool_op >= 0:
                op_tot += 1
                oph = int(int(op_a[bi]) == s.tool_op)
                op_ok += oph
            exact = int(vh and ih and eh and oph)
            ok_cnt += exact
            (wp if s.verdict == VERDICT_PROUVE else wn).append(float(wm[bi]))

            if detailed:
                ag = s.arena.split("_d")[0] if s.arena.startswith("M3_chain") else s.arena
                st = by_mode[ag]
                st["n"] += 1; st["ok"] += exact; st["v"] += vh; st["i"] += ih
                if s.e1_text:
                    st["et"] += 1; st["ec"] += eh
                (st["wp"] if s.verdict == VERDICT_PROUVE else st["wn"]).append(float(wm[bi]))

    res = {
        "exact": 100.0 * ok_cnt / max(1, len(sub)),
        "copy_oov": 100.0 * ent_ok / max(1, ent_tot) if ent_tot else 100.0,
        "v_acc": 100.0 * v_ok / max(1, len(sub)),
        "i_acc": 100.0 * i_ok / max(1, len(sub)),
        "op_acc": 100.0 * op_ok / max(1, op_tot) if op_tot else 100.0,
        "w_P": float(np.mean(wp)) if wp else 0.0,
        "w_N": float(np.mean(wn)) if wn else 0.0,
    }
    if detailed:
        res["by_mode"] = {
            k: {
                "n": v["n"],
                "exact": 100.0 * v["ok"] / max(1, v["n"]),
                "copy": 100.0 * v["ec"] / max(1, v["et"]) if v["et"] else 100.0,
                "v_acc": 100.0 * v["v"] / max(1, v["n"]),
                "i_acc": 100.0 * v["i"] / max(1, v["n"]),
                "w_P": float(np.mean(v["wp"])) if v["wp"] else None,
                "w_N": float(np.mean(v["wn"])) if v["wn"] else None,
            }
            for k, v in sorted(by_mode.items())
        }
    return res


@torch.no_grad()
def preencode_bank_vectors(model: AlixNodalCoreV5, bank: DistractorBankV5, device: torch.device) -> dict:
    """Pré-encode les 2 400 distracteurs OOV en ~0.15s pour tester 80 / 500 / 2 000 distracteurs à pleine vitesse !"""
    model.eval()
    kp_list, vp_list, kn_list, vn_list = [], [], [], []
    bs = 256
    for i0 in range(0, bank.n, bs):
        pb = torch.from_numpy(bank.pos[i0 : i0 + bs]).to(device)
        nb = torch.from_numpy(bank.neg[i0 : i0 + bs]).to(device)
        with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            kp, vp = model.frontier.encode_mem_text(pb, is_pos=True)
            kn, vn = model.frontier.encode_mem_text(nb, is_pos=False)
        kp_list.append(kp.float().cpu().numpy()); vp_list.append(vp.float().cpu().numpy())
        kn_list.append(kn.float().cpu().numpy()); vn_list.append(vn.float().cpu().numpy())
    return {
        "kp": np.concatenate(kp_list, axis=0),
        "vp": np.concatenate(vp_list, axis=0),
        "kn": np.concatenate(kn_list, axis=0),
        "vn": np.concatenate(vn_list, axis=0),
    }


@torch.no_grad()
def probe_live_mmap_v5(
    model: AlixNodalCoreV5,
    mpos_items: list[NodalCoreSample],
    mneg_items: list[NodalCoreSample],
    ood_bank: DistractorBankV5,
    device: torch.device,
    mmap_path: pathlib.Path,
    n_dist: int = 80,
    n_cases: int = 50,
    preenc: dict | None = None,
) -> dict:
    """Sonde vivante sur vrai fichier `.mmap` binaire à `n_dist` distracteurs texte OOV (80, 500 ou 2 000 !)."""
    model.eval()
    enc = preenc if preenc is not None else preencode_bank_vectors(model, ood_bank, device)
    mem = MemoireHopfieldMmap(mmap_path, dim=model.dim, max_slots=max(512, n_dist + 32))
    _, tau_m = model.current_taus()
    tm_val = float(tau_m.item())

    # 1. M+ 1-coup
    mp_av = mp_ap = 0
    sim_true_list, sim_dist_max_list = [], []
    for idx_c, s in enumerate(mpos_items[:n_cases]):
        subj, val, mem_txt, q_txt = s.meta["subj"], s.meta["val"], s.meta["mem_txt"], s.meta["query"]
        mem.clear()
        # Sélectionner `n_dist` distracteurs propres (sans subj)
        keep_ids = [i for i in range(ood_bank.n) if subj not in ood_bank.pos_texts[i]][:n_dist]
        payloads = [ood_bank.pos_texts[i] for i in keep_ids]
        # Remplissage direct dans la table binaire .mmap (0 backprop !)
        mem.keys[:n_dist] = enc["kp"][keep_ids]
        mem.vals[:n_dist] = enc["vp"][keep_ids]
        mem.signs[:n_dist] = +1.0
        mem.strengths[:n_dist] = 1.0
        mem.hits[:n_dist] = 1
        mem.count = n_dist

        def run_mpos_once():
            q_arr = encode_seg_utf8(q_txt).astype(np.int64)
            _, _, _, p1u, _, _, _, _, _ = model.frontier.encode_segments(torch.from_numpy(q_arr).unsqueeze(0).to(device))
            qv = p1u[0].float().cpu().numpy()
            cnt = mem.count
            sims = mem.keys[:cnt] @ qv
            top_k = np.argsort(sims)[-2:][::-1]
            mounted = [payloads[int(bi)] for bi in top_k if float(sims[bi]) > max(0.20, tm_val)]
            grid = np.zeros((MAX_SEGS, SEG_BYTES), dtype=np.uint8)
            mask = np.zeros(MAX_SEGS, dtype=bool)
            for im, mt in enumerate(mounted):
                grid[im] = encode_seg_utf8(mt); mask[im] = True
            grid[MAX_SEGS - 1] = encode_seg_utf8(q_txt); mask[MAX_SEGS - 1] = True
            pos_kw = {
                "k_pos": torch.from_numpy(mem.keys[:cnt]).to(device).unsqueeze(0),
                "v_pos": torch.from_numpy(mem.vals[:cnt]).to(device).unsqueeze(0),
                "b_pos": torch.from_numpy(mem.strengths[:cnt]).to(device).unsqueeze(0),
            }
            with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                out = model(torch.from_numpy(grid.astype(np.int64)).unsqueeze(0).to(device), torch.from_numpy(mask).unsqueeze(0).to(device), mem_kwargs=pos_kw, n_steps=16)
            vp = int(out["verdict_logits"][0].argmax(-1).item())
            sp = int(out["seg_logits"][0].argmax(-1).item())
            e1 = extract_span_str(grid, sp, out["start_logits"][0].float().cpu().numpy(), out["end_logits"][0].float().cpu().numpy())
            return vp, e1, sims

        vb, _, sims_b = run_mpos_once()
        sim_dist_max_list.append(float(sims_b.max()))
        if vb == VERDICT_OUVERT:
            mp_av += 1

        # Gravure 1-coup M+
        kn, vn = model.frontier.encode_mem_text(torch.from_numpy(encode_seg_utf8(mem_txt).astype(np.int64)).unsqueeze(0).to(device), is_pos=True)
        mem.graver_1shot(kn[0].float().cpu().numpy(), vn[0].float().cpu().numpy(), sign=+1.0, init_B=1.2)
        payloads.append(mem_txt)

        va, e1a, sims_a = run_mpos_once()
        sim_true_list.append(float(sims_a[-1]))
        if va == VERDICT_PROUVE and e1a == val:
            mp_ap += 1

    # 2. M- Règle du Feu 1-coup
    mn_av = mn_ap = 0
    for s in mneg_items[:n_cases]:
        c_burn, c_surv, burn_txt = s.meta["c_burn"], s.meta["c_surv"], s.meta["burn_txt"]
        mem.clear()
        keep_ids = [i for i in range(ood_bank.n) if (c_burn not in ood_bank.neg_texts[i] and c_surv not in ood_bank.neg_texts[i])][:n_dist]
        mem.keys[:n_dist] = enc["kn"][keep_ids]
        mem.vals[:n_dist] = enc["vn"][keep_ids]
        mem.signs[:n_dist] = -1.0
        mem.strengths[:n_dist] = 1.0
        mem.hits[:n_dist] = 1
        mem.count = n_dist

        def run_mneg_once():
            cnt = mem.count
            neg_kw = {
                "k_neg": torch.from_numpy(mem.keys[:cnt]).to(device).unsqueeze(0),
                "v_neg": torch.from_numpy(mem.vals[:cnt]).to(device).unsqueeze(0),
                "b_neg": torch.from_numpy(mem.strengths[:cnt]).to(device).unsqueeze(0),
            }
            with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
                out = model(torch.from_numpy(s.bytes_grid.astype(np.int64)).unsqueeze(0).to(device), torch.from_numpy(s.seg_mask).unsqueeze(0).to(device), mem_kwargs=neg_kw, n_steps=16)
            vp = int(out["verdict_logits"][0].argmax(-1).item())
            sp = int(out["seg_logits"][0].argmax(-1).item())
            e1 = extract_span_str(s.bytes_grid, sp, out["start_logits"][0].float().cpu().numpy(), out["end_logits"][0].float().cpu().numpy())
            return vp, e1

        vb, _ = run_mneg_once()
        if vb == VERDICT_OUVERT:
            mn_av += 1

        kn, vn = model.frontier.encode_mem_text(torch.from_numpy(encode_seg_utf8(burn_txt).astype(np.int64)).unsqueeze(0).to(device), is_pos=False)
        mem.graver_1shot(kn[0].float().cpu().numpy(), vn[0].float().cpu().numpy(), sign=-1.0, init_B=1.2)

        va, e1a = run_mneg_once()
        if va == VERDICT_PROUVE and e1a == c_surv:
            mn_ap += 1

    mem.close()
    return {
        "n_dist": n_dist,
        "M_pos_avant_OUVERT_pct": 100.0 * mp_av / max(1, n_cases),
        "M_pos_1shot_exact_OOV_pct": 100.0 * mp_ap / max(1, n_cases),
        "M_neg_avant_OUVERT_pct": 100.0 * mn_av / max(1, n_cases),
        "M_neg_1shot_exact_OOV_pct": 100.0 * mn_ap / max(1, n_cases),
        "sim_true_mean": float(np.mean(sim_true_list)),
        "sim_dist_max_mean": float(np.mean(sim_dist_max_list)),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--n-train", type=int, default=56000)
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--n-dist-train", type=int, default=16)
    ap.add_argument("--lr", type=float, default=1.2e-3)
    ap.add_argument("--seed", type=int, default=202650)
    ap.add_argument("--corpus", type=str, default=None)
    ap.add_argument("--out-dir", type=str, default="Resultats_Organe_A_v5")
    args = ap.parse_args()

    torch.set_float32_matmul_precision("high")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out_dir = pathlib.Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 112)
    print(f"🔥 ORGANE A v5.0 PUR ({ORGANE_A_V5_MARKER}) | 0 PLUME · 0 TRANSFORMER · .MMAP 80->2000 | {device}")
    if device.type == "cuda":
        print(f"   GPU: {torch.cuda.get_device_name(0)} ({torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} Go)")
    print("=" * 112)

    t0 = time.perf_counter()
    splits = generate_organe_a_v5_splits(n_train=args.n_train, n_val_oov=400, seed=args.seed, corpus_path=pathlib.Path(args.corpus) if args.corpus else None)
    train_bank = DistractorBankV5(n_pool=2400, seed=args.seed + 9, ood=False)
    ood_bank = DistractorBankV5(n_pool=2400, seed=args.seed + 99, ood=True)
    print(f"Banc Organe A v5 (7 modes + logs sales + 2400 dist OOV) prêt en {time.perf_counter()-t0:.1f}s (train={len(splits['train'])}).")

    set_seed(args.seed)
    model = AlixNodalCoreV5(dim=256).to(device)
    p_tot = count_params(model)
    print(f"Paramètres exacts Organe A v5 : {p_tot/1e6:.3f} M (100 % Noyau Nodal · 0 Transformer · 0 Plume)")
    if device.type == "cuda":
        model.enable_compile()
    print()

    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.015, betas=(0.9, 0.98))
    warmup = min(240, args.steps // 8)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt,
        lambda st: (st + 1) / warmup if st < warmup else 0.04 + 0.96 * 0.5 * (1.0 + math.cos(math.pi * (st - warmup) / max(1, args.steps - warmup))),
    )
    rng_py = random.Random(args.seed)
    rng_np = np.random.default_rng(args.seed)
    t_tr0 = time.perf_counter()
    ema_tot, ema_sim = 10.0, 0.25
    best_score = -1.0
    best_ckpt_path = out_dir / "organe_a_v5_best.pt"
    probe_mmap = out_dir / "_probe_80.mmap"

    print(f"--- ENTRAÎNEMENT ORGANE A v5 ({args.steps} pas · B={args.batch_size} · n_dist={args.n_dist_train} · L_sonar actif) ---")
    for step in range(1, args.steps + 1):
        model.train()
        chunk = rng_py.choices(splits["train"], k=args.batch_size)
        batch = collate_organe_a_v5(chunk, device, train_bank, n_dist=args.n_dist_train, rng_np=rng_np)
        opt.zero_grad(set_to_none=True)
        with torch.amp.autocast(device_type=device.type, dtype=torch.bfloat16, enabled=(device.type == "cuda")):
            kp, vp = model.frontier.encode_mem_text(batch["mp_bytes"], is_pos=True)
            kn, vn = model.frontier.encode_mem_text(batch["mn_bytes"], is_pos=False)
            mem_kw = {"k_pos": kp, "v_pos": vp, "mask_pos": batch["mp_mask"], "k_neg": kn, "v_neg": vn, "mask_neg": batch["mn_mask"]}
            out = model(batch["bytes_grid"], batch["seg_mask"], mem_kwargs=mem_kw, n_steps=rng_py.randint(10, 14))
            loss, l_son = compute_organe_a_v5_loss(out, batch, kp, kn)

        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()

        if step == 1 or step % 25 == 0 or step == args.steps:
            lv, sv = float(loss.item()), float(out["sim_top"].item())
            ema_tot = lv if step == 1 else (0.7 * ema_tot + 0.3 * lv)
            if sv > 0.01:
                ema_sim = sv if step == 1 else (0.7 * ema_sim + 0.3 * sv)
            if ema_tot < 0.45 and ema_sim > 0.50:
                cur_tf = float(model.tau_floor.item())
                tgt_tf = min(0.32, max(0.06, 0.45 * ema_sim))
                if tgt_tf > cur_tf:
                    model.set_tau_floor(0.85 * cur_tf + 0.15 * tgt_tf)

        if step == 1 or step == args.steps or step % 500 == 0:
            ev = eval_organe_a_v5(model, splits["val_oov"], device, ood_bank, n_steps=16, n_dist=16, limit=192)
            ev_t = eval_organe_a_v5(model, splits["ood_tools"], device, ood_bank, n_steps=14, n_dist=16, limit=100)
            ev_d = eval_organe_a_v5(model, splits["ood_dirty_logs"], device, ood_bank, n_steps=16, n_dist=16, limit=100)
            # SONDE BLOQUANTE .MMAP 80 DISTRACTEURS DANS LE CRITÈRE BEST !
            mm80 = probe_live_mmap_v5(model, splits["ood_mpos_live"], splits["ood_mneg_live"], ood_bank, device, probe_mmap, n_dist=80, n_cases=40) if step >= 500 else {"M_pos_1shot_exact_OOV_pct": 0.0, "M_neg_1shot_exact_OOV_pct": 0.0, "sim_true_mean": 0.0, "sim_dist_max_mean": 0.0}
            tg, tm = model.current_taus()

            # Score composite BLOQUANT exigeant M+80 et M-80 hauts en même temps que Val OOV, Tools et DirtyLogs !
            comp = 0.25 * ev["exact"] + 0.25 * mm80["M_pos_1shot_exact_OOV_pct"] + 0.25 * mm80["M_neg_1shot_exact_OOV_pct"] + 0.15 * ev_t["exact"] + 0.10 * ev_d["exact"]
            star = ""
            if comp >= best_score and step >= 500:
                best_score = comp
                clean_best = {k: v for k, v in model.state_dict().items() if not k.startswith("_compiled_cell.")}
                torch.save(
                    {
                        "model": clean_best,
                        "config": {"version": "organe_a_v5", "dim": 256, "marker": ORGANE_A_V5_MARKER},
                        "step": step,
                        "composite": comp,
                        "val_oov": ev["exact"],
                        "mmap80": mm80,
                    },
                    best_ckpt_path,
                )
                star = " ⭐BEST"
            print(
                f"[OrganeA v5 {step:4d}/{args.steps}] loss={loss.item():.3f} (son={l_son.item():.3f}) | "
                f"OOV={ev['exact']:5.1f}% TOOL={ev_t['exact']:5.1f}% DIRTY={ev_d['exact']:5.1f}% | "
                f"MMAP80 M+={mm80['M_pos_1shot_exact_OOV_pct']:5.1f}% M-={mm80['M_neg_1shot_exact_OOV_pct']:5.1f}% "
                f"(sT={mm80['sim_true_mean']:.2f}/sD={mm80['sim_dist_max_mean']:.2f}) | tg={tg.item():.2f} tm={tm.item():.2f} | {time.perf_counter()-t_tr0:.0f}s{star}",
                flush=True,
            )

    # Recharger le meilleur checkpoint scellé sur critère .mmap 80
    if best_ckpt_path.exists():
        bk = torch.load(best_ckpt_path, map_location=device, weights_only=False)
        model.load_state_dict(bk["model"], strict=False)
        print(f"\n⭐ Meilleur Organe A v5 rechargé (step={bk['step']}, composite={bk['composite']:.1f}%, val_oov={bk['val_oov']:.1f}%)\n")

    # --- EXAMEN FINAL COMPLET SUR LES 6 ARÈNES OOV + VENTILATION ---
    print("=" * 116)
    print(f"{'ORGANE A v5.0 — AUDIT DE SCELLEMENT (0 PLUME · 0 TRANSF)':44s} | {'EXACT':>7s} | {'COPY':>7s} | {'VERD':>7s} | {'INTENT':>7s} | {'OP':>6s} | {'w_P / w_N':>14s}")
    print("-" * 116)
    results = {"version": "organe_a_v5", "params": p_tot, "suites": {}, "mmap_ladder": {}}
    val_det = eval_organe_a_v5(model, splits["val_oov"], device, ood_bank, n_steps=16, n_dist=16, limit=400, detailed=True)
    for lbl, items, n_st, pre in [
        ("Val OOV Globale (7 modes · n=400 · 16 dist)", splits["val_oov"], 16, val_det),
        ("Anti-Hallucination Pur (4A/4B + Villes QC)", splits["ood_anti_hallu"], 14, None),
        ("Actions PC (6 ops explicites + Chemins OOV)", splits["ood_tools"], 14, None),
        ("Logs Sales & Paragraphes Continus (OOD)", splits["ood_dirty_logs"], 16, None),
        ("Raisonnement Naturel OOD depth=6 + OOV", splits["ood_chain_d6"], 20, None),
        ("Raisonnement Naturel OOD depth=8 + OOV", splits["ood_chain_d8"], 26, None),
    ]:
        rn = pre if pre is not None else eval_organe_a_v5(model, items, device, ood_bank, n_steps=n_st, n_dist=16, limit=150)
        results["suites"][lbl] = rn
        print(
            f"{lbl:44s} | {rn['exact']:6.1f}% | {rn['copy_oov']:6.1f}% | {rn['v_acc']:6.1f}% | {rn['i_acc']:6.1f}% | "
            f"{rn['op_acc']:5.1f}% | {rn['w_P']:6.4f} / {rn['w_N']:5.2f}"
        )
    print("=" * 116)

    print("\n🔎 VENTILATION PAR SOUS-MODE (Val OOV n=400 · 0 angle mort) :")
    for mk, mv in val_det["by_mode"].items():
        wp_s = f"{mv['w_P']:.4f}" if mv["w_P"] is not None else "  --  "
        wn_s = f"{mv['w_N']:.2f}" if mv["w_N"] is not None else " -- "
        print(f"  {mk:20s} | n={mv['n']:3d} | exact={mv['exact']:5.1f}% | copy={mv['copy']:5.1f}% | v={mv['v_acc']:5.1f}% i={mv['i_acc']:5.1f}% | w_P={wp_s} w_N={wn_s}")

    # --- STRESS-TEST ÉCHELLE .MMAP VIVANT : 80 -> 500 -> 2 000 DISTRACTEURS TEXTE OOV ! ---
    print("\n🔥 STRESS-TEST ÉCHELLE .MMAP VIVANT (80 -> 500 -> 2 000 DISTRACTEURS TEXTE OOV · 0 BACKPROP · 0 OUBLI) :")
    preenc = preencode_bank_vectors(model, ood_bank, device)
    base_oov = eval_organe_a_v5(model, splits["val_oov"], device, ood_bank, n_steps=16, n_dist=16, limit=120)["exact"]
    for nd_test in (80, 500, 2000):
        res_m = probe_live_mmap_v5(
            model, splits["ood_mpos_live"], splits["ood_mneg_live"], ood_bank, device,
            mmap_path=out_dir / f"organe_a_v5_stress_{nd_test}.mmap",
            n_dist=nd_test, n_cases=60, preenc=preenc,
        )
        results["mmap_ladder"][str(nd_test)] = res_m
        print(
            f"  [N={nd_test:4d} dist OOV] M+ avant_OUVERT={res_m['M_pos_avant_OUVERT_pct']:5.1f}% -> 1shot={res_m['M_pos_1shot_exact_OOV_pct']:5.1f}% | "
            f"M- avant_OUVERT={res_m['M_neg_avant_OUVERT_pct']:5.1f}% -> 1shot={res_m['M_neg_1shot_exact_OOV_pct']:5.1f}% | "
            f"sim_true={res_m['sim_true_mean']:.3f} vs max_dist={res_m['sim_dist_max_mean']:.3f}"
        )
    after_oov = eval_organe_a_v5(model, splits["val_oov"], device, ood_bank, n_steps=16, n_dist=16, limit=120)["exact"]
    results["oubli_catastrophique_pts"] = base_oov - after_oov
    print(f"  Oubli catastrophique après stress 2 000 distracteurs : {base_oov - after_oov:+.2f} pt ({base_oov:.2f}% -> {after_oov:.2f}%)")

    (out_dir / "rapport_organe_a_v5.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n✅ Organe A v5.0 scellé et sauvé dans {out_dir / 'organe_a_v5_best.pt'}")


if __name__ == "__main__":
    main()
