"""Tokenizer officiel RWKV World (v20230424) — 100 % Python pur, 0 dépendance.

Implémentation Trie bit-exacte du tokenizer BlinkDL / fla-hub RWKV-7 (token 0 = EOS).
"""

from __future__ import annotations

import ast
import pathlib


class _TrieNode:
    __slots__ = ("ch", "values")

    def __init__(self) -> None:
        self.ch: dict[int, _TrieNode] = {}
        self.values: set[bytes] = set()


class RwkvWorldTokenizer:
    """Tokenizer Trie exact pour `rwkv_vocab_v20230424.txt` (65 536 tokens, 0 = EOS)."""

    def __init__(self, vocab_path: str | pathlib.Path, fla_double_nl_id: int | None = 65530) -> None:
        self.vocab_path = pathlib.Path(vocab_path)
        self.fla_double_nl_id = fla_double_nl_id
        self.idx2token: dict[int, bytes] = {0: b""}
        if fla_double_nl_id is not None:
            self.idx2token[fla_double_nl_id] = b"\n\n"
        self.token2idx: dict[bytes, int] = {}
        self._root = _TrieNode()

        with self.vocab_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\r\n")
                if not line:
                    continue
                i1 = line.index(" ")
                i2 = line.rindex(" ")
                idx = int(line[:i1])
                raw = ast.literal_eval(line[i1 + 1 : i2])
                b = raw.encode("utf-8") if isinstance(raw, str) else bytes(raw)
                exp_len = int(line[i2 + 1 :])
                if len(b) != exp_len:
                    raise ValueError(f"Longueur incohérente vocab idx={idx}: {len(b)} != {exp_len}")
                self.idx2token[idx] = b
                self.token2idx[b] = idx
                node = self._root
                for byte_val in b:
                    nxt = node.ch.get(byte_val)
                    if nxt is None:
                        nxt = _TrieNode()
                        node.ch[byte_val] = nxt
                    node = nxt
                node.values.add(b)

        self.eos_token_id = 0

    def encode_bytes(self, src: bytes) -> list[int]:
        ids: list[int] = []
        i = 0
        n = len(src)
        root = self._root
        t2i = self.token2idx
        while i < n:
            node = root
            best_end = i
            best_tok: bytes | None = None
            j = i
            while j < n:
                nxt = node.ch.get(src[j])
                if nxt is None:
                    break
                node = nxt
                j += 1
                if node.values:
                    best_end = j
                    best_tok = src[i:j]
            if best_tok is None:
                # Repli octet unique (ne devrait jamais arriver avec v20230424)
                best_tok = src[i : i + 1]
                best_end = i + 1
            ids.append(t2i[best_tok])
            i = best_end
        return ids

    def encode(self, text: str) -> list[int]:
        if self.fla_double_nl_id is None or "\n\n" not in text:
            return self.encode_bytes(text.encode("utf-8"))
        parts = text.split("\n\n")
        ids: list[int] = []
        for idx, part in enumerate(parts):
            if part:
                ids.extend(self.encode_bytes(part.encode("utf-8")))
            if idx + 1 < len(parts):
                ids.append(self.fla_double_nl_id)
        return ids

    def decode_bytes(self, ids: list[int]) -> bytes:
        out = bytearray()
        i2t = self.idx2token
        for tid in ids:
            if tid == 0:
                continue
            b = i2t.get(tid)
            if b:
                out.extend(b)
        return bytes(out)

    def decode(self, ids: list[int]) -> str:
        return self.decode_bytes(ids).decode("utf-8", errors="replace")


if __name__ == "__main__":
    p = pathlib.Path(__file__).resolve().parent / "rwkv_vocab_v20230424.txt"
    tok = RwkvWorldTokenizer(p)
    s = "User: Allô Alix, t'es prête ?\n\nAssistant: <think>\n</think>\n"
    ids = tok.encode(s)
    dec = tok.decode(ids)
    assert dec == s, f"Mismatch: {dec!r} != {s!r}"
    print(f"TOKENIZER_OK | vocab={len(tok.token2idx)} | len={len(ids)} | ids={ids}")
