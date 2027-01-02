#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TDD — Homonymes, recentrage pédagogique, ponts honnêtes, missions composites."""

from __future__ import annotations

import pathlib
import shutil
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from cerveau_raisonnement.cortex_reflexion_multietapes import (
    _est_anglais_majoritaire,
    _recentrer_phrase_sur_focus,
)
from identite_alix import NoyauIdentiteAlix
from mmap_conceptuel_2d import SubstratConceptuelMmap, _texte_anglais_brut
from moteur_agentif_th117 import MoteurAgentifTH117
from executeur_outils_pc import ExecuteurOutilsPC


def main() -> int:
    print("=" * 92)
    print("TDD MONSTRE — HOMONYMES, PROSE, PONTS, MISSIONS")
    print("=" * 92)
    ok_n = 0
    tot_n = 0

    def check(label: str, cond: bool, detail: str = "") -> None:
        nonlocal ok_n, tot_n
        tot_n += 1
        if cond:
            ok_n += 1
            print(f"  [PASS] {label}" + (f" ({detail})" if detail else ""))
        else:
            print(f"  [FAIL] {label}" + (f" -> {detail}" if detail else ""))

    it_en = (
        "The Certificato di Conoscenza della Lingua Italiana or CELI is an internationally "
        "recognized qualification of the Italian language destined for foreigners."
    )
    check("Détecteur anglais/italien sur la fiche CELI étrangère", _texte_anglais_brut(it_en) and _est_anglais_majoritaire(it_en))
    check(
        "Détecteur laisse passer une définition française du CELI",
        not _texte_anglais_brut("Le CELI est un compte d'épargne libre d'impôt au Canada et au Québec."),
    )

    mixte = (
        "Deux réactions biologiques complémentaires : la photosynthèse convertit la lumière en sucres, "
        "tandis que la respiration cellulaire libère l'énergie de ces sucres."
    )
    rec = _recentrer_phrase_sur_focus(mixte, ["photosynthese"], "C'est quoi la photosynthèse ?")
    check(
        "Photosynthèse recentrée sans la respiration",
        "photosynth" in rec.lower() and "respiration" not in rec.lower(),
        rec,
    )

    live = None
    ident = None
    pipe = None
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_monstre_"))
    try:
        live = SubstratConceptuelMmap(_HERE / "memoire", dim=256, slots_per_shard=4096, lru_cap=2048)
        hits = live.sonder_top_k("C est quoi un CELI ?", top_k=3)
        top = hits[0] if hits else {}
        fiche = top.get("fiche")
        concept = str(getattr(fiche, "concept", "") or "")
        blob = ""
        if fiche is not None:
            blob = f"{concept} {fiche.vertical.all_text()}".lower()
        check(
            "CELI français : l'OR Québec passe devant l'homonyme italien",
            bool(hits)
            and top.get("tier") == "OR"
            and ("impôt" in blob or "impot" in blob or "épargne" in blob or "epargne" in blob or "québec" in blob or "quebec" in blob or "canada" in blob),
            f"{top.get('tier')} | {concept} | score={top.get('score')}",
        )

        ident = NoyauIdentiteAlix(store_dir=tmp / "id")
        pipe = AlixLogomatePipeline(
            live,
            identite=ident,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        r_celi = pipe.repondre("C est quoi un CELI ?", auto_apprendre=False)
        rc = (r_celi.get("reponse") or "").lower()
        check(
            "Réponse CELI parle du compte québécois, pas du certificat italien",
            ("impôt" in rc or "impot" in rc or "épargne" in rc or "epargne" in rc or "québec" in rc or "quebec" in rc or "reer" in rc)
            and "italian" not in rc
            and "certificat" not in rc
            and "qualification" not in rc,
            f"{r_celi.get('organe_source')} | {r_celi.get('reponse', '')[:140]}",
        )

        r_ph = pipe.repondre("C'est quoi la photosynthèse ?", auto_apprendre=False)
        rp = (r_ph.get("reponse") or "").lower()
        check(
            "Photosynthèse reste sur la photosynthèse",
            "photosynth" in rp and "respiration cellulaire" not in rp and not rp.startswith("deux réactions"),
            f"{r_ph.get('organe_source')} | {r_ph.get('reponse', '')[:160]}",
        )

        r_lien = pipe.repondre("Quel est le lien entre thermo-économie et sommeil ?", auto_apprendre=False)
        rl = (r_lien.get("reponse") or "").lower()
        org_l = str(r_lien.get("organe_source") or "")
        check(
            "Faux pont thermo-économie / sommeil : abstention, pas Thermo Electron",
            "thermo electron" not in rl
            and "thermoelectron" not in rl
            and (
                r_lien.get("statut") == "ABSTENTION"
                or "pas de pont" in rl
                or "m'abstenir" in rl
                or "inventer" in rl
            ),
            f"{org_l} | {r_lien.get('statut')} | {r_lien.get('reponse', '')[:160]}",
        )

        r_ok = pipe.repondre("Quel est le lien entre photosynthèse et thermodynamique ?", auto_apprendre=False)
        check(
            "Vrai pont photosynthèse / thermodynamique toujours possible",
            r_ok.get("statut") != "ABSTENTION" and "photosynth" in (r_ok.get("reponse") or "").lower(),
            f"{r_ok.get('organe_source')} | {r_ok.get('reponse', '')[:140]}",
        )

        agent = MoteurAgentifTH117(ExecuteurOutilsPC())
        rap = agent.executer_demande("Lis README.md, repère les biais, rédige un courriel.")
        syn = (rap.synthese if rap is not None else "") or ""
        check(
            "Mission composite lit, relève, puis rédige le courriel",
            rap is not None
            and rap.mission == "LIRE_BIAIS_COURRIEL"
            and "Objet :" in syn
            and "README" in syn
            and len(rap.etapes) >= 4,
            f"{getattr(rap, 'mission', None)} | étapes={len(getattr(rap, 'etapes', []) or [])} | {syn[:120]}",
        )
    finally:
        if live is not None and hasattr(live, "close"):
            try:
                live.close()
            except Exception:
                pass
        shutil.rmtree(tmp, ignore_errors=True)

    print("-" * 92)
    print(f"Résultat : {ok_n}/{tot_n}")
    return 0 if ok_n == tot_n else 1


if __name__ == "__main__":
    raise SystemExit(main())
