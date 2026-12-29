"""Convertisseur 100 % local (0 Colab, 0 PyTorch, ~15 s) : `alix_rwkv7_2.9b_q8.laser` -> `alix_rwkv7_2.9b_q4.laser`.

Quantifie les grandes matrices de couches (`r/k/v/o_proj`, `ffn.key`, `ffn.value`) en `Q4_0` bloc-32
(poids signés [-7..+7] empaquetés en 4 bits + 1 scale float32 par bloc de 32) tout en gardant
`embeddings`, `lm_head` en `Q8` et toutes les normes / LoRAs RWKV-7 en `FP32` exact.
Divise par ~1.8 la bande passante mémoire lue à chaque token sur CPU Lunar Lake !
"""

from __future__ import annotations

import json
import pathlib
import shutil
import struct
import time

import numpy as np


def pad64(fh, pos: int) -> int:
    rem = pos & 63
    if rem:
        fh.write(b"\x00" * (64 - rem))
        pos += 64 - rem
    return pos


def convert_q8_to_q4(src_path: pathlib.Path, dst_path: pathlib.Path, quant_lm_head: bool = False) -> None:
    t0 = time.perf_counter()
    with src_path.open("rb") as fin:
        assert fin.read(8) == b"ALIXRW7\x01", "Format source invalide !"
        hlen = struct.unpack("<Q", fin.read(8))[0]
        hdr = json.loads(fin.read(hlen).decode("utf-8"))
        data_base = (16 + hlen + 63) & ~63

        tmp_payload = dst_path.with_suffix(".payload.tmp")
        new_tensors = []
        cur_off = 0

        with tmp_payload.open("wb") as fout:
            for t in hdr["tensors"]:
                name = t["name"]
                dtype = t["dtype"]
                shape = t["shape"]

                if dtype == "f32":
                    n_el = 1
                    for s in shape:
                        n_el *= s
                    fin.seek(data_base + t["offset"])
                    raw = fin.read(n_el * 4)
                    cur_off = pad64(fout, cur_off)
                    f_off = cur_off
                    fout.write(raw)
                    cur_off += len(raw)
                    new_tensors.append({"name": name, "dtype": "f32", "shape": shape, "scale_offset": 0, "offset": f_off})
                    continue

                R, C = int(shape[0]), int(shape[1])
                fin.seek(data_base + t["scale_offset"])
                row_sc = np.frombuffer(fin.read(R * 4), dtype=np.float32)
                fin.seek(data_base + t["offset"])
                q8 = np.frombuffer(fin.read(R * C), dtype=np.int8).reshape(R, C)

                # Garder embeddings en Q8 (table de lookup 1 ligne = coût 0) et optionnellement lm_head en Q8/Q4
                keep_q8 = ("embeddings" in name) or (("lm_head" in name) and not quant_lm_head)
                if keep_q8 or (C % 32 != 0):
                    cur_off = pad64(fout, cur_off)
                    sc_off = cur_off
                    b_sc = row_sc.tobytes()
                    fout.write(b_sc)
                    cur_off += len(b_sc)
                    cur_off = pad64(fout, cur_off)
                    q_off = cur_off
                    b_q = q8.tobytes()
                    fout.write(b_q)
                    cur_off += len(b_q)
                    new_tensors.append({"name": name, "dtype": "q8", "shape": shape, "scale_offset": sc_off, "offset": q_off})
                    continue

                # Quantification Q4_0 bloc-32 (symétrique [-7..+7] codé +8 en [1..15])
                nb = C // 32
                w = q8.astype(np.float32).reshape(R, nb, 32) * row_sc[:, None, None]
                amax = np.max(np.abs(w), axis=2)  # [R, nb]
                blk_sc = np.maximum(amax, 1e-12) / 7.0
                blk_sc = blk_sc.astype(np.float32)
                q4_s = np.clip(np.rint(w / blk_sc[:, :, None]), -7, 7).astype(np.int32) + 8  # [1..15]
                lo = q4_s[:, :, :16].astype(np.uint8)
                hi = q4_s[:, :, 16:].astype(np.uint8)
                packed = (lo | (hi << 4)).reshape(R, C // 2)

                cur_off = pad64(fout, cur_off)
                sc_off = cur_off
                b_sc = blk_sc.tobytes()
                fout.write(b_sc)
                cur_off += len(b_sc)
                cur_off = pad64(fout, cur_off)
                q_off = cur_off
                b_q = packed.tobytes()
                fout.write(b_q)
                cur_off += len(b_q)
                new_tensors.append({"name": name, "dtype": "q4", "shape": shape, "scale_offset": sc_off, "offset": q_off})

    header_bytes = json.dumps({"version": 1, "config": hdr["config"], "tensors": new_tensors}, separators=(",", ":")).encode("utf-8")
    with dst_path.open("wb") as fl:
        fl.write(b"ALIXRW7\x01")
        fl.write(struct.pack("<Q", len(header_bytes)))
        fl.write(header_bytes)
        pad64(fl, 16 + len(header_bytes))
        with tmp_payload.open("rb") as fpay:
            shutil.copyfileobj(fpay, fl, length=16 * 1024 * 1024)
    tmp_payload.unlink(missing_ok=True)
    print(f"🏆 Q4 LASER SCELLÉ -> {dst_path} ({dst_path.stat().st_size / 1e9:.2f} Go en {time.perf_counter()-t0:.1f}s)")


if __name__ == "__main__":
    here = pathlib.Path(__file__).resolve().parent
    convert_q8_to_q4(here / "alix_rwkv7_2.9b_q8.laser", here / "alix_rwkv7_2.9b_q4.laser", quant_lm_head=True)
