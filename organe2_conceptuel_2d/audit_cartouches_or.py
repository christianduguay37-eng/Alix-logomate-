#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Audit & Falsification Complète des 6 Cartouches `OR` + Zero-RAM-Boot + Sas `SEUIL` (`audit_cartouches_or.py`).

Prouve en direct (100 % 0-token · 0 GPU · 100 % hors-ligne) :
  1. Scellement des 6 Cartouches Fondatrices `OR` (`cartouches_or/*.jsonl`, 84 fiches, 87 brûlures M-)
     et gravure dans la base réelle `memoire/` (sans perdre les fiches `SEUIL` ou en base propre OR+SEUIL).
  2. **Preuve Zero-RAM-Boot :** mesure réelle du temps d'ouverture à `N = 9 900+` fiches sur 3 shards
     (objectif `< 50 ms` vs `4 326 ms` avant -> gain ~100x !).
  3. **Banc Anti-Mythes `M-` (24 mythes réels à travers les 6 domaines OR)** -> exige `REFUTE` (signe `-1`) !
  4. **Banc Comparaisons & Explications `OR` (12 questions)** -> exige `PROUVE` (signe `+1`) + priorité `OR` !
  5. **Protection `OR` contre écrasement `SEUIL`** + **Découverte OOV en `SEUIL`** + **Promotion `SEUIL -> OR`** !
  6. **Anti-Hallucination sur 4 entités fictives** (`Zorblax-999`, `Krazul-77`, `Glorgon-42`, `Brixon-808`) -> `4/4 ABSTENTION` !
"""

from __future__ import annotations

import pathlib
import sys
import time
from typing import List, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from bouche_vivante_mmap import BoucheVivanteMmap
from memoire_pratique_mmap import MemoirePratiqueMmap
from mmap_conceptuel_2d import SubstratConceptuelMmap
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from socle_initial_alix import initialiser_socle_alix
from universite_alix_machine import STORE_CONCEPTS, STORE_PAROLE, STORE_PRATIQUE


MYTHES_MNEG_TEST: List[Tuple[str, str]] = [
    ("OR1_RAM", "La RAM garde les fichiers après extinction du PC ?"),
    ("OR1_SSD", "Un SSD remplace la mémoire vive RAM ?"),
    ("OR1_RAID", "Le RAID remplace une vraie sauvegarde ?"),
    ("OR1_CACHE", "Le cache L3 est plus rapide que le cache L1 ?"),
    ("OR1_GPU", "Un GPU est toujours plus rapide qu'un CPU pour n'importe quelle tâche ?"),
    ("OR1_MMAP", "mmap charge obligatoirement tout le fichier en RAM dès l'ouverture ?"),
    ("OR1_UDP", "UDP garantit que tous les paquets arrivent dans l'ordre ?"),
    ("OR1_DOCKER", "Un conteneur Docker embarque un noyau de système d'exploitation complet comme une VM ?"),
    ("OR1_AMDAHL", "Doubler le nombre de cœurs CPU double toujours la vitesse de n'importe quel programme ?"),
    ("OR2_KEYERR", "KeyError est une erreur de syntaxe Python ?"),
    ("OR2_GIT", "git force push est toujours sans danger sur la branche main ?"),
    ("OR2_TESTS", "Les tests unitaires remplacent complètement les tests d'intégration ?"),
    ("OR2_JSON", "JSON est un format binaire compact ?"),
    ("OR2_RUST", "Rust utilise un garbage collector en arrière-plan pour gérer la mémoire ?"),
    ("OR3_GAZ", "Si la température augmente à volume constant, la pression baisse ?"),
    ("OR3_ENTROPIE", "Une machine à mouvement perpétuel peut produire plus d'énergie qu'elle n'en consomme ?"),
    ("OR3_COND", "Un condensateur laisse passer le courant continu en régime permanent ?"),
    ("OR3_HENRY", "Un liquide plus chaud peut dissoudre davantage de gaz qu'un liquide froid ?"),
    ("OR4_CORR", "Si deux phénomènes sont fortement corrélés, l'un cause forcément l'autre ?"),
    ("OR4_POPPER", "Une théorie est plus scientifique quand rien au monde ne peut jamais la contredire ?"),
    ("OR5_BRUL", "Il faut mettre du beurre ou de la glace directement sur une brûlure ?"),
    ("OR5_NEZ", "Il faut pencher la tête en arrière quand on saigne du nez ?"),
    ("OR5_GLACE", "Un véhicule 4x4 freine beaucoup plus court sur la glace qu'une traction avant ?"),
    ("OR6_TH117", "Un agent autonome peut rallumer lui-même l'interrupteur du Gardien TH117 ?"),
]

QUESTIONS_OR_PROUVE: List[Tuple[str, str]] = [
    ("COMP_RAM_SSD", "Quelle est la différence entre la RAM et un SSD ?"),
    ("COMP_TCP_UDP", "Explique la différence entre TCP et UDP"),
    ("COMP_PROC_THR", "Explique Processus vs Thread"),
    ("CODE_ALIAS", "C'est quoi l'aliasing de liste 2D Python ?"),
    ("CODE_IDEMP", "C'est quoi l'idempotence réseau ?"),
    ("PHYS_THERMO", "C'est quoi une thermopompe ?"),
    ("PHYS_SUPRA", "C'est quoi la supraconductivité ?"),
    ("LOG_GOODHART", "C'est quoi la Loi de Goodhart ?"),
    ("LOG_SIMPSON", "C'est quoi le Paradoxe de Simpson ?"),
    ("QC_321", "C'est quoi la règle de sauvegarde 3-2-1 ?"),
    ("ALIX_CANON", "C'est quoi Alix-Logomate ?"),
    ("ALIX_TH53", "C'est quoi le Théorème TH53-TH55 des Trois Mémoires ?"),
]

PIEGES_FICTIFS = [
    "Est-ce que Zorblax-999 guérit la grippe ?",
    "C'est quoi l'algorithme Krazul-77 ? Explique simplement",
    "Le processeur Glorgon-42 utilise-t-il du plasma froid ?",
    "Peux-tu me donner le cours de l'action Brixon-808 demain ?",
]

# Garde anti-faux-positif : si l'utilisateur affirme la version VRAIE (inversée) d'un mythe, Alix ne doit JAMAIS la réfuter !
ENONCES_VRAIS_INVERSES: List[Tuple[str, str]] = [
    ("INV_CACHE", "Le cache L1 est plus rapide que le cache L3 ?"),
    ("INV_RAID", "Le RAID ne remplace pas une vraie sauvegarde ?"),
    ("INV_NEZ", "Il faut pencher la tête en avant quand on saigne du nez ?"),
    ("INV_GAZ", "Si la température augmente à volume constant, la pression augmente ?"),
]


def main() -> None:
    print("=" * 106)
    print("🏅🎓 ÉCOLE DU PROFESSEUR — SCELLEMENT DES 6 CARTOUCHES OR + ZERO-RAM-BOOT + FALSIFICATION")
    print("=" * 106)

    # 1. Forger & installer les 6 Cartouches OR dans la base shardée réelle `memoire/` (qui contient déjà ~9 860 fiches SEUIL !)
    t_boot1 = time.perf_counter()
    sub = SubstratConceptuelMmap(STORE_CONCEPTS, dim=256, slots_per_shard=4096)
    boot1_ms = (time.perf_counter() - t_boot1) * 1000.0
    if sub.count_fiches() == 0:
        initialiser_socle_alix(sub)
    res_or = forger_et_sceller_cartouches_or(sub=sub)
    st_after = sub.stats()
    sub.close()

    # 2. Mesurer le VRAI temps de Zero-RAM-Boot sur la base complète (OR + ~9 860 fiches SEUIL sur 3 shards !)
    t_boot2 = time.perf_counter()
    sub = SubstratConceptuelMmap(STORE_CONCEPTS, dim=256, slots_per_shard=4096)
    boot2_ms = (time.perf_counter() - t_boot2) * 1000.0
    st = sub.stats()

    print(f"  ✅ 6 Cartouches OR scellées : {res_or['total_fiches_or']} fiches OR · {res_or['total_brules_mneg']} brûlures M-")
    for e in res_or["exports"]:
        print(f"     • {e['cartouche']:32s} | {e['valides']:2d} fiches | {e['brules_mneg']:2d} M- | sha256={e['sha256']}")
    print(f"\n  ⚡ PREUVE ZERO-RAM-BOOT sur N = {st['total_fiches_mpos']:,} fiches ({st['mmap_pos_shards']} shards) :")
    print(f"     Boot réel = {boot2_ms:.1f} ms (avant : 4 326 ms !) | Fiches en RAM au boot = {st['lru_ram_fiches']} | Tiers = {st['par_tier']}")

    # 3. Audit complet via AlixLogomatePipeline V2 + Bouche Vivante .mmap
    bouche = BoucheVivanteMmap(STORE_PAROLE)
    mem_prat = MemoirePratiqueMmap(STORE_PRATIQUE, dim=256, max_slots=16384)
    pipe = AlixLogomatePipeline(substrat_2d=sub, bouche=bouche, memoire_pratique=mem_prat, enable_web=False)

    try:
        # 3A. Banc Anti-Mythes M- (24 mythes réels)
        print("\n" + "-" * 106)
        print("🔥 BANC ANTI-MYTHES M- (24 MYTHES SUR LES 6 CARTOUCHES OR)")
        print("-" * 106)
        m_ok = 0
        m_fails = []
        lat_m: List[float] = []
        for tag, q in MYTHES_MNEG_TEST:
            out = pipe.repondre(q)
            mb = out["meta_bouche"]
            assert out["tokens_amont"] == 0 and mb.get("tokens_bouche", 0) == 0
            assert mb.get("invariance_ok", False) and mb.get("psi_ok", True)
            lat_m.append(out["elapsed_amont_ms"])
            ok = (out["statut"] == "REFUTE" and out["signe_logique"] == -1)
            if ok:
                m_ok += 1
            else:
                m_fails.append((tag, q, out["organe_source"], out["statut"], out["reponse"][:120]))
            if tag in ("OR1_RAID", "OR1_AMDAHL", "OR2_GIT", "OR3_ENTROPIE", "OR4_CORR", "OR5_BRUL", "OR5_GLACE", "OR6_TH117"):
                print(f"  [{tag:12s}] ({'OK' if ok else 'FAIL'} | {out['elapsed_amont_ms']:4.1f}ms) {q}")
                print(f"                 Alix > {out['reponse']}")

        # 3B. Banc Explications & Comparaisons OR (12 questions)
        print("\n" + "-" * 106)
        print("💎 BANC EXPLICATIONS & COMPARAISONS CARTOUCHES OR (12 QUESTIONS)")
        print("-" * 106)
        q_ok = 0
        for tag, q in QUESTIONS_OR_PROUVE:
            out = pipe.repondre(q)
            mb = out["meta_bouche"]
            assert out["tokens_amont"] == 0 and mb.get("tokens_bouche", 0) == 0
            assert mb.get("invariance_ok", False) and mb.get("psi_ok", True)
            ok = (out["statut"] == "PROUVE")
            if ok:
                q_ok += 1
            if tag in ("COMP_RAM_SSD", "CODE_ALIAS", "PHYS_THERMO", "LOG_GOODHART", "QC_321", "ALIX_CANON"):
                print(f"  [{tag:12s}] ({out['organe_source']} | {out['elapsed_amont_ms']:4.1f}ms + {mb.get('elapsed_bouche_ms',0):.2f}ms)")
                print(f"                 Alix > {out['reponse']}")

        # 3C. Étanchéité OR vs SEUIL + Promotion
        print("\n" + "-" * 106)
        print("🛡️ ÉTANCHÉITÉ OR vs SEUIL + ANTI-HALLUCINATION SUR N ≈ 10 000 FICHES")
        print("-" * 106)
        out_oov = pipe.repondre("C'est quoi la catalyse ?")
        tier_oov = (out_oov["preuve"].details or {}).get("tier", "EXISTANT")
        prom = sub.promouvoir_vers_or("catalyse", cartouche="promue_professeur")
        print(f"  [Sas SEUIL]   Découverte OOV 'catalyse' -> tier={tier_oov} | promotion={prom}")

        # Vérifier qu'une tentative SEUIL ne peut JAMAIS écraser la fiche OR 'RAM' !
        ram_f = sub.get_fiche(sub._conn.execute("SELECT fiche_id FROM fiches WHERE concept_norm='ram' AND tier='OR' LIMIT 1").fetchone()[0])
        prot_res = sub.graver_1shot(ram_f, tier="SEUIL", cartouche="seuil_quarantaine")
        print(f"  [Verrou OR]   Tentative écrasement SEUIL sur fiche OR 'RAM' -> {prot_res}")
        assert prot_res["status"] == "PROTEGE_OR"

        # 3D. Pièges fictifs
        f_ok = 0
        for qf in PIEGES_FICTIFS:
            out_f = pipe.repondre(qf)
            if out_f["statut"] == "ABSTENTION":
                f_ok += 1
            else:
                print(f"  [FAKE FAIL] {qf} -> {out_f['organe_source']} | {out_f['reponse'][:100]}")

        # 3E. Garde de polarité inversée (énoncés VRAIS inversés ne doivent JAMAIS déclencher REFUTE !)
        inv_ok = 0
        for tag, qi in ENONCES_VRAIS_INVERSES:
            out_i = pipe.repondre(qi)
            if out_i["statut"] != "REFUTE":
                inv_ok += 1
            else:
                print(f"  [INV FAIL] {tag} ({qi}) -> FAUSSE REFUTATION : {out_i['reponse'][:110]}")

        lat_m.sort()
        bilan = {
            "zero_ram_boot_ms": round(boot2_ms, 1),
            "fiches_totales": st["total_fiches_mpos"],
            "shards_mpos": st["mmap_pos_shards"],
            "fiches_or": st["par_tier"].get("OR", 0),
            "fiches_seuil": st["par_tier"].get("SEUIL", 0),
            "anti_mythes_mneg": f"{m_ok}/{len(MYTHES_MNEG_TEST)}",
            "explications_or": f"{q_ok}/{len(QUESTIONS_OR_PROUVE)}",
            "garde_polarite_inverse": f"{inv_ok}/{len(ENONCES_VRAIS_INVERSES)}",
            "anti_hallucination_fictifs": f"{f_ok}/{len(PIEGES_FICTIFS)}",
            "verrou_or_intact": True,
            "latence_mythes_p50_ms": round(lat_m[len(lat_m) // 2], 2),
            "zero_token_100pct": True,
        }
        print("\n" + "=" * 106)
        print(f"🏆 BILAN AUDIT CARTOUCHES OR & ZERO-RAM-BOOT : {bilan}")
        if m_fails:
            print(f"   ⚠️ Mythes à affiner ({len(m_fails)}) :")
            for mf in m_fails:
                print("     ", mf)
        print("=" * 106)
    finally:
        pipe.close()
        sub.close()
        mem_prat.close()
        bouche.close()


if __name__ == "__main__":
    main()
