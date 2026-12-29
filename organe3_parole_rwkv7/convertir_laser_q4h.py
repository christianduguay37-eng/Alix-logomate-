"""Convertisseur local ultra-compact `Q4H` v2 (`1.85 Go` : Q4_0 bloc-32 échelles FP16 + LoRAs Q8 + embeddings/lm_head Q8).

- `embeddings` & `lm_head` : gardés en `Q8` exact (100 % finesse linguistique FR/QC).
- Matrices 2D `lora.*.weight` (`378 Mo` FP32 -> `95 Mo` Q8, -75 % bande passante sans perte mesurable).
- Projections attention & FFN des 32 couches : `Q4H` (4 bits bloc-32 + échelles FP16).
- Vecteurs 1D (normes, token-shift, biais, k_k/k_a/r_k) : `FP32` exact.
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


def convert_q8_to_q4h(src_path: pathlib.Path, dst_path: pathlib.Path) -> None:
    t0 = time.perf_counter()
    n_q4h = n_q8_lora = n_q8_keep = n_f32 = 0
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

                    # Quantifier les matrices 2D LoRA (378 Mo -> 95 Mo Q8, x4 moins de trafic DRAM !)
                    if len(shape) == 2 and ("_lora.lora." in name) and (int(shape[1]) % 16 == 0):
                        R, C = int(shape[0]), int(shape[1])
                        arr = np.frombuffer(raw, dtype=np.float32).reshape(R, C)
                        amax = np.max(np.abs(arr), axis=1)
                        sc = (np.maximum(amax, 1e-8) / 127.0).astype(np.float32)
                        q8 = np.clip(np.rint(arr / sc[:, None]), -127, 127).astype(np.int8)

                        cur_off = pad64(fout, cur_off)
                        sc_off = cur_off
                        b_sc = sc.tobytes()
                        fout.write(b_sc)
                        cur_off += len(b_sc)
                        cur_off = pad64(fout, cur_off)
                        q_off = cur_off
                        b_q = q8.tobytes()
                        fout.write(b_q)
                        cur_off += len(b_q)
                        new_tensors.append({"name": name, "dtype": "q8", "shape": shape, "scale_offset": sc_off, "offset": q_off})
                        n_q8_lora += 1
                    else:
                        cur_off = pad64(fout, cur_off)
                        f_off = cur_off
                        fout.write(raw)
                        cur_off += len(raw)
                        new_tensors.append({"name": name, "dtype": "f32", "shape": shape, "scale_offset": 0, "offset": f_off})
                        n_f32 += 1
                    continue

                R, C = int(shape[0]), int(shape[1])
                fin.seek(data_base + t["scale_offset"])
                row_sc = np.frombuffer(fin.read(R * 4), dtype=np.float32)
                fin.seek(data_base + t["offset"])
                q8 = np.frombuffer(fin.read(R * C), dtype=np.int8).reshape(R, C)

                # Garder embeddings + lm_head en Q8 exact pour 100 % de finesse française/québécoise !
                keep_q8 = ("embeddings" in name) or ("lm_head" in name) or (C % 32 != 0)
                if keep_q8:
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
                    n_q8_keep += 1
                    continue

                # Q4H : 32 poids signés [-7..+7] (+8 -> [1..15]) + 1 échelle FP16 / bloc de 32
                nb = C // 32
                w = q8.astype(np.float32).reshape(R, nb, 32) * row_sc[:, None, None]
                amax = np.max(np.abs(w), axis=2)
                blk_sc_f16 = (np.maximum(amax, 1e-6) / 7.0).astype(np.float16)
                blk_sc_f32 = blk_sc_f16.astype(np.float32)
                q4_s = np.clip(np.rint(w / np.maximum(blk_sc_f32[:, :, None], 1e-8)), -7, 7).astype(np.int32) + 8
                packed = (q4_s[:, :, :16].astype(np.uint8) | (q4_s[:, :, 16:].astype(np.uint8) << 4)).reshape(R, C // 2)

                cur_off = pad64(fout, cur_off)
                sc_off = cur_off
                b_sc = blk_sc_f16.tobytes()
                fout.write(b_sc)
                cur_off += len(b_sc)
                cur_off = pad64(fout, cur_off)
                q_off = cur_off
                b_q = packed.tobytes()
                fout.write(b_q)
                cur_off += len(b_q)
                new_tensors.append({"name": name, "dtype": "q4h", "shape": shape, "scale_offset": sc_off, "offset": q_off})
                n_q4h += 1

    header_bytes = json.dumps({"version": 1, "config": hdr["config"], "tensors": new_tensors}, separators=(",", ":")).encode("utf-8")
    with dst_path.open("wb") as fl:
        fl.write(b"ALIXRW7\x01")
        fl.write(struct.pack("<Q", len(header_bytes)))
        fl.write(header_bytes)
        pad64(fl, 16 + len(header_bytes))
        with tmp_payload.open("rb") as fpay:
            shutil.copyfileobj(fpay, fl, length=16 * 1024 * 1024)
    tmp_payload.unlink(missing_ok=True)
    print(
        f"🏆 Q4H v2 LASER SCELLÉ -> {dst_path} ({dst_path.stat().st_size / 1e9:.2f} Go en {time.perf_counter()-t0:.1f}s | "
        f"q4h={n_q4h}, q8_lora={n_q8_lora}, q8_keep={n_q8_keep}, f32={n_f32})"
    )


if __name__ == "__main__":
    here = pathlib.Path(__file__).resolve().parent
    convert_q8_to_q4h(here / "alix_rwkv7_2.9b_q8.laser", here / "alix_rwkv7_2.9b_q4h.laser")
