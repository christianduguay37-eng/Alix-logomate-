#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Point de Repère Comparatif Multi-Échelle d'Alix (100 % 0-Token · Reproductible · Falsifiable).

Mesure exactement les mêmes 4 axes à n'importe quelle taille de substrat (ex. 2,37M vs 5,0M) :
  1. Santé & Échelle Système : nombre de fiches, shards `.mmap`, noyau `OR`, boot Zero-RAM-Boot (ms),
     empreinte disque (Go), latence médiane / p95 de rappel (ms).
  2. Couverture & Précision de Rappel Généraliste (80 requêtes fixes sur 10 domaines FR & EN,
     incluant des concepts courants, pointus et rares pour mesurer ce que l'ajout de millions
     de fiches débloque réellement — zéro fiche `OR` triviale).
  3. Ponts Dynamiques EWLD Multi-Sauts (10 requêtes transversales inter-domaines).
  4. 14 Benchmarks Publics Officiels QCM (ARC-Easy, ARC-Challenge, 11× MMLU, TruthfulQA MC1 =
     ~2 400 questions officielles, choix forcé + sélectif + Z-score + latence) via `bench_public_1m_0token.py`.

Usage :
  python bench_repere_comparatif_0token.py --label "2.37M_PalierB" --out memoire/repere_2_37M.json
  python bench_repere_comparatif_0token.py --label "5.00M_PalierC" --out memoire/repere_5_00M.json
  python bench_repere_comparatif_0token.py --compare memoire/repere_2_37M.json memoire/repere_5_00M.json
"""

from __future__ import annotations

import argparse
import collections
import json
import pathlib
import shutil
import statistics
import sys
import time
from typing import Any, Dict, List, Tuple

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import norm_ascii
from alix_logomate_pipeline import AlixLogomatePipeline
from bench_public_1m_0token import DEFAULT_BENCH_DIR, run_suite as run_public_qcm_suite
from mmap_conceptuel_2d import SubstratConceptuelMmap

DEFAULT_MEM_DIR = _HERE / "memoire"

# 80 requêtes fixes réparties sur 10 domaines (8 par domaine : du classique au pointu/rare FR & EN)
# Format : (domaine, requete, mots_cles_attendus_dans_fiche_ou_reponse)
RECALL_80_QUERIES: List[Tuple[str, str, List[str]]] = [
    # 1. Sciences & Physique/Chimie
    ("Sciences_Physique", "Explique-moi le rayonnement de Hawking", ["hawking", "trou noir", "black hole", "rayonnement", "radiation"]),
    ("Sciences_Physique", "C'est quoi l'effet Casimir en physique quantique ?", ["casimir", "vide", "plaque", "quantique", "vacuum"]),
    ("Sciences_Physique", "Explique la supraconductivité et l'effet Meissner", ["supraconduct", "meissner", "champ magnetique", "resistance"]),
    ("Sciences_Physique", "Qu'est-ce que la catalyse enzymatique ?", ["enzyme", "catalys", "activation", "substrat", "reaction"]),
    ("Sciences_Physique", "Définis la constante de Planck", ["planck", "quantum", "photon", "action", "6.626", "energie"]),
    ("Sciences_Physique", "Qu'est-ce que la chiralité en chimie organique ?", ["chiral", "enantiomer", "image", "miroir", "symetrie"]),
    ("Sciences_Physique", "Explique le cycle de Carnot", ["carnot", "thermodynam", "rendement", "chaleur", "moteur"]),
    ("Sciences_Physique", "Qu'est-ce que la nucléosynthèse stellaire ?", ["nucleosynthese", "etoile", "fusion", "elements", "star"]),
    # 2. Histoire mondiale & Québec/Canada
    ("Histoire", "Parle-moi de la Révolution tranquille au Québec", ["revolution tranquille", "quebec", "lesage", "1960", "modernis"]),
    ("Histoire", "Qui était Ibn Khaldoun ?", ["khaldoun", "khaldun", "muqaddima", "historien", "sociolog", "tunis"]),
    ("Histoire", "Explique les traités de Westphalie en 1648", ["westphalie", "westphalia", "1648", "souverainete", "trente ans"]),
    ("Histoire", "Qu'était la bibliothèque d'Alexandrie ?", ["alexandrie", "alexandria", "bibliotheque", "egypte", "ptolemee"]),
    ("Histoire", "Parle-moi de la rébellion des Patriotes de 1837", ["patriote", "1837", "papineau", "bas-canada", "rebellion"]),
    ("Histoire", "Qu'est-ce que la route de la soie ?", ["soie", "silk", "commerce", "chine", "asie", "caravane"]),
    ("Histoire", "Parle-moi du code de Hammurabi", ["hammurabi", "babylone", "loi", "mesopotamie", "stele"]),
    ("Histoire", "Qu'est-ce que la ligue hanséatique ?", ["hanse", "hanseatic", "commerce", "baltique", "marchand", "lubeck"]),
    # 3. Géographie & Terre
    ("Geographie", "Parle-moi du fleuve Saint-Laurent", ["saint-laurent", "st. lawrence", "quebec", "grands lacs", "fleuve"]),
    ("Geographie", "Où se trouve le lac Baïkal et quelle est sa particularité ?", ["baikal", "siberie", "russie", "profond", "eau douce"]),
    ("Geographie", "Parle-moi de la fosse des Mariannes", ["mariannes", "mariana", "pacifique", "profond", "fosse", "challenger"]),
    ("Geographie", "Qu'est-ce que le courant du Gulf Stream ?", ["gulf stream", "atlantique", "courant", "ocean", "climat"]),
    ("Geographie", "Parle-moi de la ville de Rimouski", ["rimouski", "bas-saint-laurent", "quebec", "fleuve"]),
    ("Geographie", "Qu'est-ce que le pergélisol (permafrost) ?", ["pergelisol", "permafrost", "gele", "arctique", "sol"]),
    ("Geographie", "Parle-moi du désert d'Atacama", ["atacama", "chili", "chile", "aride", "desert", "andes"]),
    ("Geographie", "Parle-moi du détroit d'Ormuz", ["ormuz", "hormuz", "golfe persique", "iran", "detroit", "petrole"]),
    # 4. Philosophie & Sciences humaines
    ("Philosophie_SHS", "Explique l'allégorie de la caverne de Platon", ["caverne", "platon", "plato", "ombres", "idee", "republique"]),
    ("Philosophie_SHS", "C'est quoi l'impératif catégorique de Kant ?", ["kant", "imperatif", "categorique", "devoir", "universel", "morale"]),
    ("Philosophie_SHS", "Explique le concept d'anomie chez Émile Durkheim", ["anomie", "durkheim", "norme", "societe", "social"]),
    ("Philosophie_SHS", "Qu'est-ce que le voile d'ignorance de John Rawls ?", ["rawls", "voile", "ignorance", "justice", "equite"]),
    ("Philosophie_SHS", "Explique le falsificationnisme de Karl Popper", ["popper", "falsifi", "refutab", "science", "hypot"]),
    ("Philosophie_SHS", "Qu'est-ce que le stoïcisme de Marc Aurèle et Épictète ?", ["stoic", "marc aurele", "epictete", "vertu", "sagesse"]),
    ("Philosophie_SHS", "Explique la fenêtre d'Overton", ["overton", "politique", "acceptable", "opinion", "fenetre"]),
    ("Philosophie_SHS", "Qu'est-ce que l'effet Dunning-Kruger ?", ["dunning", "kruger", "competence", "surestim", "biais"]),
    # 5. Informatique, Mathématiques & Ingénierie
    ("Info_Math", "Explique l'algorithme de Dijkstra", ["dijkstra", "plus court chemin", "graphe", "shortest path", "poids"]),
    ("Info_Math", "Qu'est-ce que le théorème d'incomplétude de Gödel ?", ["godel", "incomplet", "axiome", "arithmetique", "demontr"]),
    ("Info_Math", "Explique la transformée de Fourier rapide (FFT)", ["fourier", "frequence", "signal", "spectre", "fft"]),
    ("Info_Math", "Qu'est-ce que le théorème CAP en systèmes distribués ?", ["cap", "coherence", "disponibilite", "partition", "consistency"]),
    ("Info_Math", "Explique la cryptographie asymétrique RSA", ["rsa", "cle publique", "privee", "premier", "chiffrement"]),
    ("Info_Math", "C'est quoi un arbre B (B-tree) en base de données ?", ["b-tree", "arbre", "index", "disque", "equilibre", "balanced"]),
    ("Info_Math", "Explique la suite de Fibonacci et le nombre d'or", ["fibonacci", "nombre d'or", "golden", "somme", "precedent"]),
    ("Info_Math", "Qu'est-ce que le problème P versus NP ?", ["np", "polynomial", "complexite", "verifi", "decision"]),
    # 6. Biologie, Écologie & Botanique
    ("Biologie_Botanique", "Explique la symbiose mycorhizienne entre champignons et plantes", ["mycorhiz", "champignon", "racine", "symbiose", "fungi"]),
    ("Biologie_Botanique", "Qu'est-ce que l'épigénétique ?", ["epigenet", "methylation", "expression", "gene", "adn", "dna"]),
    ("Biologie_Botanique", "Parle-moi de la technologie CRISPR-Cas9", ["crispr", "cas9", "adn", "edition", "genome", "gene"]),
    ("Biologie_Botanique", "Comment fonctionne l'écholocalisation chez les chauves-souris ?", ["echolocalisation", "echolocation", "ultrason", "chauve-souris", "bat"]),
    ("Biologie_Botanique", "Parle-moi des usages de l'ortie (Urtica dioica)", ["ortie", "urtica", "comestible", "medicinal", "plante"]),
    ("Biologie_Botanique", "Qu'est-ce que la succession écologique ?", ["succession", "ecologique", "climax", "ecosysteme", "pionnier"]),
    ("Biologie_Botanique", "Explique le rôle des mitochondries dans la cellule", ["mitochondri", "atp", "energie", "respiration", "cellule"]),
    ("Biologie_Botanique", "Qu'est-ce que la bioluminescence ?", ["bioluminesc", "lumiere", "luciferine", "organisme", "light"]),
    # 7. Arts, Littérature, Musique & Poésie
    ("Arts_Litterature", "Explique ce qu'est un sonnet en poésie", ["sonnet", "14", "quatorze", "quatrain", "tercet", "vers"]),
    ("Arts_Litterature", "Parle-moi du roman Dune de Frank Herbert", ["dune", "herbert", "arrakis", "epice", "science-fiction"]),
    ("Arts_Litterature", "Qu'est-ce que le mouvement impressionniste en peinture ?", ["impressionnis", "monet", "lumiere", "peinture", "xixe"]),
    ("Arts_Litterature", "Parle-moi des haïkus japonais", ["haiku", "japon", "syllabe", "5", "7", "poeme"]),
    ("Arts_Litterature", "Qui était Mary Shelley et son œuvre Frankenstein ?", ["shelley", "frankenstein", "promethee", "roman", "gothique"]),
    ("Arts_Litterature", "Explique le contrepoint en musique classique", ["contrepoint", "counterpoint", "voix", "melodie", "bach", "polyphon"]),
    ("Arts_Litterature", "Qu'est-ce que le réalisme magique en littérature ?", ["realisme magique", "magical realism", "marquez", "fantastique", "amerique latine"]),
    ("Arts_Litterature", "Parle-moi de l'architecture gothique et de l'arc-boutant", ["gothique", "arc-boutant", "cathedrale", "ogive", "vitrail"]),
    # 8. Droit, Économie & Institutions
    ("Droit_Economie", "Explique le principe de la séparation des pouvoirs de Montesquieu", ["montesquieu", "legislatif", "executif", "judiciaire", "pouvoir"]),
    ("Droit_Economie", "Qu'est-ce que la tragédie des biens communs ?", ["communs", "commons", "hardin", "surexploit", "ressource"]),
    ("Droit_Economie", "Explique l'élasticité-prix de la demande en économie", ["elasticite", "demande", "prix", "variation", "economie"]),
    ("Droit_Economie", "Qu'est-ce que l'habeas corpus en droit ?", ["habeas corpus", "detention", "juge", "liberte", "arbitraire"]),
    ("Droit_Economie", "Explique le paradoxe de Jevons", ["jevons", "efficacite", "consommation", "rebond", "charbon", "energie"]),
    ("Droit_Economie", "Qu'est-ce que la théorie des jeux et l'équilibre de Nash ?", ["nash", "equilibre", "jeux", "strategie", "joueur"]),
    ("Droit_Economie", "Explique le concept d'aléa moral en économie", ["alea moral", "moral hazard", "risque", "assurance", "asymetrie"]),
    ("Droit_Economie", "Qu'est-ce que la présomption d'innocence ?", ["innocence", "presomption", "preuve", "culpabilite", "droit"]),
    # 9. Vocabulaire & Notions françaises précises (teste Wiktionnaire/Wiki FR!)
    ("Lexique_FR", "Que signifie le mot sérendipité ?", ["serendipite", "hasard", "decouverte", "inattendu", "chance"]),
    ("Lexique_FR", "Que veut dire apophénie ?", ["apophenie", "motif", "hasard", "lien", "perception", "pattern"]),
    ("Lexique_FR", "Définis le terme épistémologie", ["epistemologie", "connaissance", "science", "methode", "savoir"]),
    ("Lexique_FR", "Que signifie heuristique ?", ["heuristique", "regle", "resolution", "probleme", "decouverte", "raccourci"]),
    ("Lexique_FR", "Définis le mot résilience", ["resilience", "choc", "adapter", "rebond", "resistance", "traumatisme"]),
    ("Lexique_FR", "Que signifie entropie ?", ["entropie", "desordre", "thermodynam", "information", "energie"]),
    ("Lexique_FR", "Définis le mot homéostasie", ["homeostasie", "equilibre", "stabilite", "interne", "organisme"]),
    ("Lexique_FR", "Que signifie synergie ?", ["synergie", "ensemble", "somme", "parties", "cooperation", "effet"]),
    # 10. Savoir-faire pratique, Survie & Culture générale transversale
    ("Pratique_Transversal", "Comment purifier de l'eau en situation de survie ?", ["eau", "bouillir", "filtr", "purifi", "desinfect", "water"]),
    ("Pratique_Transversal", "Comment fonctionne une boussole magnétique ?", ["boussole", "compass", "nord", "magnetique", "aiguille"]),
    ("Pratique_Transversal", "Qu'est-ce que la fermentation lactique des aliments ?", ["fermentation", "lactique", "bacterie", "conservation", "acide"]),
    ("Pratique_Transversal", "Explique le principe du biomimétisme en ingénierie", ["biomimetisme", "biomimicry", "nature", "vivant", "ingenierie", "design"]),
    ("Pratique_Transversal", "Comment fonctionne un panneau solaire photovoltaïque ?", ["photovoltaique", "solaire", "silicium", "photon", "electricite", "electron"]),
    ("Pratique_Transversal", "Qu'est-ce que la méthode TRIZ d'Altshuller ?", ["triz", "altshuller", "contradiction", "innovation", "inventif", "principe"]),
    ("Pratique_Transversal", "Explique le principe de l'effet de serre", ["serre", "greenhouse", "infrarouge", "co2", "atmosphere", "chaleur"]),
    ("Pratique_Transversal", "Qu'est-ce que le compostage aérobie ?", ["compost", "aerobie", "organique", "oxygene", "micro-organisme", "sol"]),
]

# 10 requêtes de pont dynamique EWLD inter-domaines
EWLD_10_BRIDGES: List[Tuple[str, str, str]] = [
    ("Quel est le lien entre photosynthèse et thermodynamique ?", "photosynthese", "thermodynamique"),
    ("Quel est le lien entre entropie et information ?", "entropie", "information"),
    ("Quel est le lien entre gravité et orbite planétaire ?", "gravite", "orbite"),
    ("Quel est le lien entre biais cognitif et prise de décision ?", "biais", "decision"),
    ("Quel est le lien entre algorithme et complexité ?", "algorithme", "complexite"),
    ("Quel est le lien entre climat et océan ?", "climat", "ocean"),
    ("Quel est le lien entre ADN et évolution ?", "adn", "evolution"),
    ("Quel est le lien entre inflation et taux d'intérêt ?", "inflation", "interet"),
    ("Quel est le lien entre démocratie et séparation des pouvoirs ?", "democratie", "pouvoir"),
    ("Quel est le lien entre biomimétisme et aérodynamique ?", "biomimetisme", "aerodynamique"),
]


def _disk_gb(mem_dir: pathlib.Path) -> float:
    return round(sum(p.stat().st_size for p in mem_dir.rglob("*") if p.is_file()) / 1e9, 3)


def run_benchmark(mem_dir: pathlib.Path, label: str, out_json: pathlib.Path, max_per_qcm: int = 150) -> Dict[str, Any]:
    t_all = time.perf_counter()
    print("=" * 96)
    print(f"📊 POINT DE REPÈRE COMPARATIF ALIX — LABEL : {label}")
    print("=" * 96, flush=True)

    # 1. Boot & Santé substrat
    t0 = time.perf_counter()
    sub = SubstratConceptuelMmap(mem_dir, dim=256, slots_per_shard=4096, lru_cap=2048)
    boot_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    st = sub.stats()
    disk_gb = _disk_gb(mem_dir)
    free_gb = round(shutil.disk_usage(str(mem_dir.anchor or "C:\\")).free / 1e9, 1)

    cart_counts = dict(
        sub._conn.execute("SELECT cartouche, COUNT(*) FROM fiches GROUP BY cartouche ORDER BY COUNT(*) DESC LIMIT 20").fetchall()
    )

    print(
        f"📦 Substrat : {st['total_fiches_mpos']:,} fiches | {st['mmap_pos_shards']} shards | "
        f"OR={st['par_tier'].get('OR', 0)} | Boot={boot_ms:.1f} ms | Disque={disk_gb:.2f} Go (libre {free_gb:.1f} Go)",
        flush=True,
    )

    # 2. Rappel généraliste 80 requêtes (10 domaines) — identité isolée en tmp pour ne pas polluer memoire_propre.sqlite
    import tempfile as _tf_b
    from identite_alix import NoyauIdentiteAlix as _NIA_b
    _td_id_b = _tf_b.TemporaryDirectory(ignore_cleanup_errors=True)
    pipe = AlixLogomatePipeline(sub, identite=_NIA_b(store_dir=pathlib.Path(_td_id_b.name)))
    dom_stats: Dict[str, Dict[str, Any]] = collections.defaultdict(lambda: {"n": 0, "hit_kw": 0, "hit_score": 0, "scores": [], "lats": []})
    recall_details: List[Dict[str, Any]] = []
    all_lats: List[float] = []
    all_scores: List[float] = []
    tot_kw_hit = 0
    tot_score_hit = 0

    for dom, query, expected_kws in RECALL_80_QUERIES:
        tq = time.perf_counter()
        # Sonder directement le substrat pour score brut + réponse prose du pipeline
        top_hits = sub.sonder_top_k(query, top_k=3, seuil=0.10)
        rep = pipe.repondre(query)
        lat_ms = round((time.perf_counter() - tq) * 1000.0, 2)

        top_sc = float(top_hits[0]["score"]) if top_hits else 0.0
        top_concept = str(top_hits[0]["fiche"].concept) if top_hits else ""
        top_cart = str(top_hits[0].get("cartouche") or "") if top_hits else ""
        ans_txt = str(rep.get("reponse") or rep.get("reponse_humaine") or "")
        # Corpus vérifié : réponse prose + top-1 fiche récupérée
        combined = norm_ascii(ans_txt + " " + top_concept + " " + (top_hits[0]["fiche"].vertical.all_text() if top_hits else ""))
        kw_ok = any(norm_ascii(kw) in combined for kw in expected_kws)
        sc_ok = top_sc >= 0.35

        dom_stats[dom]["n"] += 1
        dom_stats[dom]["hit_kw"] += int(kw_ok)
        dom_stats[dom]["hit_score"] += int(sc_ok)
        dom_stats[dom]["scores"].append(top_sc)
        dom_stats[dom]["lats"].append(lat_ms)

        all_lats.append(lat_ms)
        all_scores.append(top_sc)
        tot_kw_hit += int(kw_ok)
        tot_score_hit += int(sc_ok)

        recall_details.append({
            "domaine": dom,
            "requete": query,
            "kw_hit": kw_ok,
            "top_score": round(top_sc, 4),
            "top_concept": top_concept[:90],
            "top_cartouche": top_cart,
            "lat_ms": lat_ms,
        })

    dom_summary: Dict[str, Dict[str, Any]] = {}
    print("\n--- RAPPEL GÉNÉRALISTE 80 REQUÊTES (10 DOMAINES · 0 TOKEN) ---")
    for dom, d in dom_stats.items():
        n = d["n"]
        pct = round(100.0 * d["hit_kw"] / n, 1)
        sc_m = round(statistics.mean(d["scores"]), 3)
        l_med = round(statistics.median(d["lats"]), 1)
        dom_summary[dom] = {"n": n, "hit_kw": d["hit_kw"], "hit_kw_pct": pct, "score_moy": sc_m, "lat_med_ms": l_med}
        print(f"  {dom:22s} : {d['hit_kw']:2d}/{n} ({pct:5.1f}%) | score_moy={sc_m:.3f} | lat_med={l_med:6.1f} ms")

    recall_pct = round(100.0 * tot_kw_hit / len(RECALL_80_QUERIES), 2)
    lat_med = round(statistics.median(all_lats), 2)
    lat_p95 = round(sorted(all_lats)[int(0.95 * (len(all_lats) - 1))], 2)
    score_moy = round(statistics.mean(all_scores), 4)
    print(f"  TOTAL 80 REQUÊTES      : {tot_kw_hit}/80 ({recall_pct:.1f}%) | score_moy={score_moy:.3f} | med={lat_med:.1f} ms | p95={lat_p95:.1f} ms", flush=True)

    # 3. Ponts dynamiques EWLD (10 requêtes inter-domaines)
    ewld_ok = 0
    ewld_fiches_sum = 0
    ewld_lats: List[float] = []
    ewld_details: List[Dict[str, Any]] = []
    print("\n--- PONTS DYNAMIQUES EWLD (10 REQUÊTES INTER-DOMAINES · 0 TOKEN) ---")
    for q, a_kw, b_kw in EWLD_10_BRIDGES:
        te = time.perf_counter()
        rep = pipe.repondre(q)
        dt_e = round((time.perf_counter() - te) * 1000.0, 2)
        ans = str(rep.get("reponse") or "")
        ans_n = norm_ascii(ans)
        no_chain = any(m in ans_n for m in ("pas encore de chaine", "aucune chaine", "pas trouve de lien", "maillon manquant"))
        both = (a_kw in ans_n) and (b_kw in ans_n) and (len(ans) >= 45) and (not no_chain)
        det = rep.get("details") or {}
        nb_f = int(det.get("nb_fiches_1m") or det.get("fiches_mobilisees") or (2 if both else 0))
        ewld_ok += int(both)
        ewld_fiches_sum += nb_f
        ewld_lats.append(dt_e)
        ewld_details.append({"requete": q, "pont_valide": both, "lat_ms": dt_e, "extrait": ans[:150]})
        print(f"  [{'OK' if both else '--'}] ({dt_e:6.1f} ms) {q[:56]:56s} -> {ans[:75].replace(chr(10), ' ')}")

    ewld_pct = round(100.0 * ewld_ok / len(EWLD_10_BRIDGES), 1)
    ewld_med = round(statistics.median(ewld_lats), 2)
    print(f"  TOTAL EWLD 10 PONTS    : {ewld_ok}/10 ({ewld_pct:.1f}%) | lat_med={ewld_med:.1f} ms", flush=True)

    sub.close()

    # 4. 14 Benchmarks Publics Officiels QCM (0-Token, 0 contamination)
    print("\n--- 14 BENCHMARKS PUBLICS OFFICIELS QCM (0 TOKEN) ---", flush=True)
    qcm_tmp = out_json.with_name(out_json.stem + "_qcm.json")
    qcm_report = run_public_qcm_suite(
        mem_dir=mem_dir,
        bench_dir=DEFAULT_BENCH_DIR,
        max_per_bench=max_per_qcm,
        conf_threshold=0.14,
        only=None,
        out_json=qcm_tmp,
    )

    dt_tot = round(time.perf_counter() - t_all, 1)
    report: Dict[str, Any] = {
        "label": label,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "duree_totale_s": dt_tot,
        "systeme": {
            "total_fiches": int(st["total_fiches_mpos"]),
            "shards_mmap": int(st["mmap_pos_shards"]),
            "fiches_or": int(st["par_tier"].get("OR", 0)),
            "fiches_seuil": int(st["par_tier"].get("SEUIL", 0)),
            "boot_ms": boot_ms,
            "disk_gb": disk_gb,
            "free_c_gb": free_gb,
            "top_cartouches": cart_counts,
        },
        "rappel_80": {
            "total_n": len(RECALL_80_QUERIES),
            "hit_kw": tot_kw_hit,
            "hit_kw_pct": recall_pct,
            "hit_score_035": tot_score_hit,
            "score_moy": score_moy,
            "lat_med_ms": lat_med,
            "lat_p95_ms": lat_p95,
            "par_domaine": dom_summary,
            "details": recall_details,
        },
        "ewld_10": {
            "total_n": len(EWLD_10_BRIDGES),
            "ponts_valides": ewld_ok,
            "ponts_pct": ewld_pct,
            "lat_med_ms": ewld_med,
            "details": ewld_details,
        },
        "public_qcm_14": {
            "global": qcm_report["global"],
            "par_benchmark": [
                {
                    "benchmark": b["benchmark"],
                    "n": b["n"],
                    "hasard_pct": b["hasard_pct"],
                    "alix_force_pct": b["alix_force_pct"],
                    "gain_vs_hasard_pp": b["gain_vs_hasard_pp"],
                    "selectif_precision_pct": b["selectif_precision_pct"],
                    "selectif_couverture_pct": b["selectif_couverture_pct"],
                    "latence_moy_ms": b["latence_moy_ms"],
                }
                for b in qcm_report["par_benchmark"]
            ],
        },
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n✅ Point de repère sauvegardé : {out_json} (durée totale : {dt_tot:.1f} s)", flush=True)
    return report


def compare_reports(path_a: pathlib.Path, path_b: pathlib.Path) -> int:
    a = json.loads(path_a.read_text(encoding="utf-8"))
    b = json.loads(path_b.read_text(encoding="utf-8"))
    sa, sb = a["systeme"], b["systeme"]
    ra, rb = a["rappel_80"], b["rappel_80"]
    ea, eb = a["ewld_10"], b["ewld_10"]
    qa, qb = a["public_qcm_14"]["global"], b["public_qcm_14"]["global"]

    def _real_ewld_pct(ew: Dict[str, Any]) -> float:
        dets = ew.get("details") or []
        if not dets:
            return float(ew.get("ponts_pct", 0.0))
        ok_r = sum(
            1 for d in dets
            if d.get("pont_valide") and not any(
                m in norm_ascii(d.get("extrait", "")) for m in ("pas encore de chaine", "aucune chaine", "pas trouve de lien")
            )
        )
        return round(100.0 * ok_r / max(1, len(dets)), 1)

    ew_a_pct, ew_b_pct = _real_ewld_pct(ea), _real_ewld_pct(eb)

    print("=" * 102)
    print(f"🔬 COMPARAISON AVANT / APRÈS : {a['label']} ({sa['total_fiches']:,})  VS  {b['label']} ({sb['total_fiches']:,})")
    print("=" * 102)
    print(f"{'Métrique':38s} | {'AVANT':>14s} | {'APRÈS':>14s} | {'DELTA':>14s}")
    print("-" * 102)
    rows = [
        ("Fiches totales sur C:", f"{sa['total_fiches']:,}", f"{sb['total_fiches']:,}", f"{sb['total_fiches'] - sa['total_fiches']:+,}"),
        ("Noyau OR (intégrité)", f"{sa['fiches_or']:,}", f"{sb['fiches_or']:,}", f"{sb['fiches_or'] - sa['fiches_or']:+,}"),
        ("Shards .mmap", f"{sa['shards_mmap']:,}", f"{sb['shards_mmap']:,}", f"{sb['shards_mmap'] - sa['shards_mmap']:+,}"),
        ("Empreinte disque (Go)", f"{sa['disk_gb']:.2f}", f"{sb['disk_gb']:.2f}", f"{sb['disk_gb'] - sa['disk_gb']:+.2f}"),
        ("Boot Zero-RAM-Boot (ms)", f"{sa['boot_ms']:.1f}", f"{sb['boot_ms']:.1f}", f"{sb['boot_ms'] - sa['boot_ms']:+.1f}"),
        ("Rappel 80 req. (%)", f"{ra['hit_kw_pct']:.1f}%", f"{rb['hit_kw_pct']:.1f}%", f"{rb['hit_kw_pct'] - ra['hit_kw_pct']:+.1f} pts"),
        ("Rappel 80 score moyen", f"{ra['score_moy']:.3f}", f"{rb['score_moy']:.3f}", f"{rb['score_moy'] - ra['score_moy']:+.3f}"),
        ("Rappel 80 latence médiane (ms)", f"{ra['lat_med_ms']:.1f}", f"{rb['lat_med_ms']:.1f}", f"{rb['lat_med_ms'] - ra['lat_med_ms']:+.1f}"),
        ("Rappel 80 latence p95 (ms)", f"{ra['lat_p95_ms']:.1f}", f"{rb['lat_p95_ms']:.1f}", f"{rb['lat_p95_ms'] - ra['lat_p95_ms']:+.1f}"),
        ("Ponts EWLD 10 réels (%)", f"{ew_a_pct:.1f}%", f"{ew_b_pct:.1f}%", f"{ew_b_pct - ew_a_pct:+.1f} pts"),
        ("QCM 14 Publics — Forcé (%)", f"{qa['alix_force_pct']:.2f}%", f"{qb['alix_force_pct']:.2f}%", f"{qb['alix_force_pct'] - qa['alix_force_pct']:+.2f} pts"),
        ("QCM 14 Publics — Gain vs hasard", f"{qa['gain_vs_hasard_pp']:+.2f}p", f"{qb['gain_vs_hasard_pp']:+.2f}p", f"{qb['gain_vs_hasard_pp'] - qa['gain_vs_hasard_pp']:+.2f}p"),
        ("QCM 14 Publics — Sélectif (%)", f"{qa['selectif_precision_pct']:.2f}%", f"{qb['selectif_precision_pct']:.2f}%", f"{qb['selectif_precision_pct'] - qa['selectif_precision_pct']:+.2f} pts"),
        ("QCM 14 Publics — Latence moy (ms)", f"{qa['latence_moy_ms']:.1f}", f"{qb['latence_moy_ms']:.1f}", f"{qb['latence_moy_ms'] - qa['latence_moy_ms']:+.1f}"),
    ]
    for lbl, va, vb, vd in rows:
        print(f"{lbl:38s} | {va:>14s} | {vb:>14s} | {vd:>14s}")

    print("\n--- DÉTAIL PAR DOMAINE (RAPPEL 80 REQUÊTES) ---")
    for dom in ra["par_domaine"]:
        pa, pb = ra["par_domaine"][dom]["hit_kw_pct"], rb["par_domaine"][dom]["hit_kw_pct"]
        print(f"  {dom:22s} : {pa:5.1f}% -> {pb:5.1f}% ({pb - pa:+5.1f} pts)")

    print("\n--- DÉTAIL PAR BENCHMARK PUBLIC QCM ---")
    map_b = {x["benchmark"]: x for x in b["public_qcm_14"]["par_benchmark"]}
    for xa in a["public_qcm_14"]["par_benchmark"]:
        nm = xa["benchmark"]
        xb = map_b.get(nm)
        if xb:
            d_f = xb["alix_force_pct"] - xa["alix_force_pct"]
            d_s = xb["selectif_precision_pct"] - xa["selectif_precision_pct"]
            print(f"  {nm:22s} : Forcé {xa['alix_force_pct']:5.1f}% -> {xb['alix_force_pct']:5.1f}% ({d_f:+5.1f}p) | Sélectif {xa['selectif_precision_pct']:5.1f}% -> {xb['selectif_precision_pct']:5.1f}% ({d_s:+5.1f}p)")

    # Requêtes qui ont basculé (gagnées vs perdues)
    det_a = {d["requete"]: d for d in ra["details"]}
    det_b = {d["requete"]: d for d in rb["details"]}
    gained = [q for q in det_a if (not det_a[q]["kw_hit"]) and det_b[q]["kw_hit"]]
    lost = [q for q in det_a if det_a[q]["kw_hit"] and (not det_b[q]["kw_hit"])]
    print(f"\n  ✅ Requêtes nouvellement réussies ({len(gained)}) :", gained[:8])
    print(f"  ⚠️ Requêtes perdues / régressées ({len(lost)}) :", lost[:8])
    print("=" * 102)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark repère comparatif 0-Token multi-échelle d'Alix.")
    ap.add_argument("--mem-dir", type=pathlib.Path, default=DEFAULT_MEM_DIR)
    ap.add_argument("--label", type=str, default="repere")
    ap.add_argument("--max-per-qcm", type=int, default=150)
    ap.add_argument("--out", type=pathlib.Path, default=DEFAULT_MEM_DIR / "repere_comparatif.json")
    ap.add_argument("--compare", nargs=2, metavar=("AVANT_JSON", "APRES_JSON"), default=None)
    args = ap.parse_args()

    if args.compare:
        return compare_reports(pathlib.Path(args.compare[0]), pathlib.Path(args.compare[1]))
    run_benchmark(args.mem_dir, args.label, args.out, max_per_qcm=args.max_per_qcm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
