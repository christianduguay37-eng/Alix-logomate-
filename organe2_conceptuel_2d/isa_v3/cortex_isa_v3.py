#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Façade unifiée du Cortex ISA V3 (Modules 1 à 6) pour `alix_logomate_pipeline.py` (100 % 0-token)."""

from __future__ import annotations

import pathlib
import re
from typing import Optional

from .m1_decodeur_signal import DecodeurSignalBrut
from .m2_isa_frames import CompilateurFramesISA
from .m3_graphe_type import GrapheTypeISA
from .m4_planificateur_dag import PlanificateurDAG
from .m5_audit_methodologique import CortexAuditMethodologique, SourceEnonce
from .m6_auto_extension import BoucleAutoExtension4Tiroirs


class CortexISAV3:
    """Orchestre M1 (Signal) -> M2 (ISA 80 + Karttunen) -> M3 (Graphe Typé) -> M4 (DAG) -> M5 (Audit N5-N6) -> M6."""

    def __init__(self, ledger_path: Optional[pathlib.Path] = None) -> None:
        self.m1 = DecodeurSignalBrut()
        self.m2 = CompilateurFramesISA()
        self.m3 = GrapheTypeISA(charger_socle_or=True)
        self.m4 = PlanificateurDAG(graphe=self.m3, decodeur=self.m1, compilateur=self.m2, max_hops=4)
        self.m5 = CortexAuditMethodologique(decodeur=self.m1, compilateur=self.m2)
        self.m6 = BoucleAutoExtension4Tiroirs(
            ledger_path=ledger_path, decodeur=self.m1, compilateur=self.m2, graphe=self.m3
        )

    def executer_demande(self, raw_q: str) -> Optional[dict]:
        q = (raw_q or "").strip()
        if not q:
            return None

        # 1. Audit méthodologique Niveau 5 -> 6 explicite ("Audit méthodologique : ...", "Angles morts dans : ...")
        m_aud = re.match(
            r"^(?:audit\s+m[eé]thodologique|audit\s+niveau\s+[56]|audit\s+cadre|angles?\s+morts?\s+(?:dans|de)|falsifie\s+ce\s+texte|d[eé]monte\s+cet\s+argument)\s*[:\-]\s*(.+)$",
            q,
            re.I | re.S,
        )
        if m_aud:
            aud = self.m5.auditer(m_aud.group(1).strip())
            return {
                "mode": "ISA_V3/AUDIT_METHODOLOGIQUE",
                "synthese": self.m5.formater_audit(aud),
                "faits": [f"Sauts={len(aud.sauts_illegaux)}", f"AnglesMorts={len(aud.angles_morts)}"],
                "data": {
                    "strates": aud.strates_par_phrase,
                    "sauts_illegaux": [s.code for s in aud.sauts_illegaux],
                    "angles_morts": [a.code for a in aud.angles_morts],
                    "contre_exemples": aud.contre_exemples_minimaux,
                },
            }

        # 2. Arbitrage Multi-Sources explicite ("Source A (...) : ... Source B (...) : ...")
        srcs = list(re.finditer(
            r"source\s+([A-Za-z0-9_-]+)\s*(?:\(([^)]*)\))?\s*[:\-]\s*[«\"]?([^»\"\n]+)[»\"]?",
            q,
            re.I,
        ))
        if len(srcs) >= 2:
            parsed = []
            for m in srcs:
                nom = f"Source {m.group(1)}"
                meta = (m.group(2) or "").strip()
                yr_m = re.search(r"\b(19\d{2}|20\d{2})\b", meta)
                yr = yr_m.group(1) if yr_m else ""
                parsed.append(SourceEnonce(nom=nom, date=yr, perimetre=meta, texte=m.group(3).strip()))
            lines = ["⚖️ **Arbitrage Multi-Sources ISA V3 (4 diagnostics · 0 token)**"]
            verdicts = []
            for i in range(len(parsed)):
                for j in range(i + 1, len(parsed)):
                    arb = self.m5.arbitrer_sources(parsed[i], parsed[j])
                    verdicts.append({"a": arb.source_a, "b": arb.source_b, "verdict": arb.verdict})
                    lines.append(f"- **{arb.source_a} vs {arb.source_b}** → `{arb.verdict}` : {arb.explication}")
            return {
                "mode": "ISA_V3/ARBITRAGE_MULTI_SOURCES",
                "synthese": "\n".join(lines),
                "faits": [f"{v['a']} vs {v['b']}: {v['verdict']}" for v in verdicts],
                "data": {"arbitrages": verdicts},
            }

        return None
