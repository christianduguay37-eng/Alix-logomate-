"""Suite de 12 épreuves de vérité pour l'Organe de Langage Conceptuel 2D + `.mmap` Vivant (`C:\\Alix\\Alix_Souveraine`).

100 % local CPU · 0 GPU · 0 Transformer · 0 Cloud.
"""

from __future__ import annotations

import pathlib
import random
import shutil
import sys
import time

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal, parse_alix_2d_text
from boucle_apprentissage_infinie import AlixBoucleInfinie, LangageBancDeterministe
from mmap_conceptuel_2d import SubstratConceptuelMmap
from socle_initial_alix import initialiser_socle_alix


def run_all_tests() -> None:
    tmp_dir = _HERE / "_test_substrat_tmp"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)

    print("=" * 100)
    print("🔬 BANC DE VÉRITÉ — ORGANE DE LANGAGE CONCEPTUEL 2D + .MMAP VIVANT (12 ÉPREUVES · 0 TRANSFORMER)")
    print("=" * 100)

    # ---- ÉPREUVE 1 : Fidélité aller-retour D o C = id + rejet mal formé ----
    f_orig = FicheConcept2D(
        echelle="CODE", contexte="DIAGNOSTIC", stockage="DURABLE",
        concept="KeyError Python",
        champ_lexical=["keyerror", "clé absente", "dictionnaire python", "dict"],
        vertical=AxeVerticalCDDI(
            dimensions=["accès dictionnaire"],
            determinants=["lecture directe dict[clé] sur une clé inexistante"],
            indicateurs=["exception KeyError"],
        ),
        horizontal=[
            LienHorizontal("CAUSE", "plantage script", "interrompt l'exécution immédiatement", source_clause="accès direct dict[clé]"),
            LienHorizontal("RESOUT", "KeyError", "utiliser dict.get(clé, défaut) ou test in", source_clause="dict.get()"),
        ],
        brules=["accuser un fichier corrompu quand seule la clé manque"],
    )
    txt = f_orig.to_alix_2d_text()
    f_rt, errs = parse_alix_2d_text(txt)
    assert f_rt is not None and not errs, f"Échec round-trip : {errs}"
    assert f_rt.echelle == "CODE" and f_rt.concept == "KeyError Python" and len(f_rt.horizontal) == 2 and len(f_rt.brules) == 1
    bad_f, bad_errs = parse_alix_2d_text("ECHELLE: INVENTEE\nCONCEPT: X")
    assert bad_f is None and len(bad_errs) >= 1
    print("✅ [01/12] Fidélité aller-retour ALIX-2D (D o C = id) + rejet fiches invalides : PASS")

    # ---- ÉPREUVE 2 : Socle initial (5 fiches identité) + Salutation + <OP_JSON> ----
    sub = SubstratConceptuelMmap(tmp_dir, dim=256, max_slots=2048)
    init_res = initialiser_socle_alix(sub)
    assert len(init_res) == 5 and all(r["status"] == "GRAVE_NOUVEAU" for r in init_res)

    oracle_distill = {
        "EXT_KEYERROR": txt,
        "EXT_THERMOPOMPE": (
            "ECHELLE: PHYSIQUE | CONTEXTE: EXPLICATION | STOCKAGE: DURABLE\n"
            "CONCEPT: Thermopompe grand froid {thermopompe, pompe à chaleur, dégivrage, chauffage hiver}\n"
            "VERTICAL: dimensions=transfert thermique ; déterminants=capte et déplace la chaleur extérieure au lieu de la créer ; indicateurs=rendement COP baisse sous -20 C et givre sur l'échangeur\n"
            "HORIZONTAL: froid extrême CAUSE baisse rendement -> cycles de dégivrage et appoint électrique RESOUT la perte\n"
            "BRULE: croire qu'une thermopompe crée la chaleur avec un élément chauffant comme une plinthe"
        ),
        "EXT_RAM": (
            "ECHELLE: MATERIEL | CONTEXTE: EXPLICATION | STOCKAGE: DURABLE\n"
            "CONCEPT: RAM {ram, mémoire vive, barrettes}\n"
            "VERTICAL: dimensions=mémoire active de travail, ultra-rapide, volatile ; déterminants=se vide instantanément hors tension ; indicateurs=données perdues au redémarrage si non enregistrées\n"
            "HORIZONTAL: RAM OPPOSE SSD -> sert au travail actif rapide mais ne conserve rien courant coupé\n"
            "BRULE: croire que la mémoire vive garde les fichiers quand on éteint l'ordinateur"
        ),
        "EXT_SSD": (
            "ECHELLE: MATERIEL | CONTEXTE: EXPLICATION | STOCKAGE: DURABLE\n"
            "CONCEPT: SSD {ssd, disque ssd, stockage flash, disque dur}\n"
            "VERTICAL: dimensions=stockage flash permanent, plus lent que la RAM ; déterminants=cellules non volatiles qui gardent les fichiers hors tension ; indicateurs=système et fichiers intacts au redémarrage\n"
            "HORIZONTAL: SSD OPPOSE RAM -> conserve durablement les fichiers à froid\n"
            "BRULE: confondre le stockage disque avec la mémoire vive de travail"
        ),
        "EXT_MEM_HUMAINE": (
            "ECHELLE: HUMAIN | CONTEXTE: EXPLICATION | STOCKAGE: DURABLE\n"
            "CONCEPT: Mémoire humaine et sommeil profond {mémoire humaine, sommeil profond, consolidation mnémonique, nuit blanche}\n"
            "VERTICAL: dimensions=cognition humaine ; déterminants=le sommeil profond trie et transfère les souvenirs récents vers le long terme ; indicateurs=oubli massif après une nuit blanche\n"
            "HORIZONTAL: manque de sommeil profond CAUSE oubli rapide -> dormir assez RESOUT la consolidation des apprentissages\n"
            "BRULE: passer une nuit blanche à réviser en pensant mieux retenir"
        ),
        "EXT_RIMOUSKI": (
            "ECHELLE: PHYSIQUE | CONTEXTE: EPHEMERE | STOCKAGE: EPHEMERE\n"
            "CONCEPT: Météo Rimouski demain {météo rimouski, rimouski demain, prévision météo}\n"
            "VERTICAL: dimensions=météo ponctuelle du jour ; indicateurs=-6 C et averses de neige demain à Rimouski\n"
            "HORIZONTAL: donnée météo volatile IMPLIQUE répondre sur le coup sans graver\n"
            "BRULE: graver une météo ponctuelle dans le .mmap durable"
        ),
        "EXT_CANADIENS": (
            "ECHELLE: HUMAIN | CONTEXTE: EPHEMERE | STOCKAGE: EPHEMERE\n"
            "CONCEPT: Score Canadiens ce soir {score canadiens, match canadiens, pointage hockey}\n"
            "VERTICAL: dimensions=résultat sportif ponctuel ; indicateurs=Canadiens mènent 3 à 2 en 3e période\n"
            "HORIZONTAL: pointage d'un soir IMPLIQUE informer sans graver durablement\n"
            "BRULE: polluer le savoir durable avec un pointage ponctuel"
        ),
    }

    web_mock = {
        "keyerror": "EXT_KEYERROR",
        "thermopompe": "EXT_THERMOPOMPE",
        "disque ssd": "EXT_SSD",
        "ssd": "EXT_SSD",
        "rimouski": "EXT_RIMOUSKI",
        "canadiens": "EXT_CANADIENS",
    }

    def mock_cherche(sujet: str) -> str | None:
        sl = sujet.lower()
        for k, v in web_mock.items():
            if k in sl:
                return v
        return None

    lang = LangageBancDeterministe(oracle_distillation=oracle_distill)
    alix = AlixBoucleInfinie(sub, lang, source_cherche=None)  # Hors-ligne d'abord !

    r_salut = alix.interroger("Allô Alix, t'es prête ?")
    assert r_salut["verdict"] == "PROUVE" and r_salut["echelle"] == "ALIX"
    r_tool = alix.interroger("Ouvre le fichier C:/Users/Chris (v3)/budget #12.csv")
    assert r_tool["reponse"] == '<OP_JSON>{"op":"read_file","path":"C:/Users/Chris (v3)/budget #12.csv"}</OP_JSON>'
    print("✅ [02/12] Socle identité Alix + Salutation + <OP_JSON> bit-exact : PASS")

    # ---- ÉPREUVE 3 : Boucle d'apprentissage infinie en 3 tours (KeyError + Thermopompe) ----
    # Tour 1 hors-ligne -> OUVERT <CHERCHE>
    t1_ke = alix.interroger("Pourquoi un script python plante avec KeyError quand une clé manque ?")
    t1_th = alix.interroger("Comment une thermopompe réagit quand il fait très froid dehors ?")
    assert t1_ke["verdict"] == "OUVERT" and "<CHERCHE>" in t1_ke["reponse"]
    assert t1_th["verdict"] == "OUVERT" and "<CHERCHE>" in t1_th["reponse"]

    # Tour 2 connecté -> auto-cherche -> distillation -> gravure 1-coup .mmap -> réponse PROUVE
    alix.source_cherche = mock_cherche
    t2_ke = alix.interroger("Pourquoi un script python plante avec KeyError quand une clé manque ?")
    t2_th = alix.interroger("Comment une thermopompe réagit quand il fait très froid dehors ?")
    assert t2_ke["verdict"] == "PROUVE" and t2_ke["apprentissage"]["status"] == "GRAVE_NOUVEAU"
    assert t2_th["verdict"] == "PROUVE" and t2_th["apprentissage"]["status"] == "GRAVE_NOUVEAU"

    # Tour 3 HORS-LIGNE (source_cherche=None) + fautes de frappe québécoises & synonymes du champ lexical !
    alix.source_cherche = None
    t3_ke = alix.interroger("comment j'evite un plantage sur une cle absente dans un dictionaire ?")
    t3_th = alix.interroger("pourquoi ma pompe a chaleur perd du rendemnt l'hiver ?")
    assert t3_ke["verdict"] == "PROUVE" and t3_ke["chaine"].fiches_actives[0].concept == "KeyError Python"
    assert t3_th["verdict"] == "PROUVE" and t3_th["chaine"].fiches_actives[0].concept == "Thermopompe grand froid"
    print("✅ [03/12] Boucle 3 Tours (OUVERT -> <CHERCHE> -> .mmap -> Hors-ligne synonyme + fautes QC) : PASS")

    # ---- ÉPREUVE 4 : Croisement Horizontal Dynamique A <-> B gravés SÉPARÉMENT + trou partiel ! ----
    alix.apprendre_extrait("EXT_RAM", sujet="RAM", provenance="CHRISTIAN_DIRECT", validations_reelles=2)
    # Seul RAM est connu -> demander "différence entre la ram et un disque ssd" doit détecter le trou partiel sur SSD !
    r_part = alix.interroger("Dis-moi simplement la différence entre la ram et un disque ssd.")
    assert r_part["verdict"] == "OUVERT" and "ssd" in r_part["chaine"].requete_cherche.lower(), f"Trou partiel raté : {r_part}"

    # Maintenant on grave SSD SÉPARÉMENT (jamais de fiche "RAM vs SSD"!)
    alix.apprendre_extrait("EXT_SSD", sujet="SSD", provenance="CHERCHE_WEB")
    r_cross = alix.interroger("Dis-moi simplement la différence entre la ram et un disque ssd.")
    assert r_cross["verdict"] == "PROUVE" and r_cross["chaine"].mode_croisement is True
    names_cross = {f.concept for f in r_cross["chaine"].fiches_actives}
    assert names_cross == {"RAM", "SSD"}, f"Croisement raté : {names_cross}"
    print("✅ [04/12] Trou partiel sur comparaison + Croisement Horizontal dynamique RAM <-> SSD séparés : PASS")

    # ---- ÉPREUVE 5 : Propagation Horizontale 2-sauts (A --CAUSE--> B --RESOUT--> C) ----
    f_a = FicheConcept2D(
        echelle="MATERIEL", contexte="DIAGNOSTIC", stockage="DURABLE",
        concept="Pâte thermique sèche",
        champ_lexical=["pâte thermique sèche", "pâte séchée", "ventirad sec"],
        vertical=AxeVerticalCDDI(dimensions=["dissipation CPU"], determinants=["transfert de chaleur coupé vers le radiateur"]),
        horizontal=[LienHorizontal("CAUSE", "Thermal throttling", "fait grimper la température CPU")],
    )
    f_b = FicheConcept2D(
        echelle="MATERIEL", contexte="DIAGNOSTIC", stockage="DURABLE",
        concept="Thermal throttling",
        champ_lexical=["thermal throttling", "CPU bride fréquence", "surchauffe processeur"],
        vertical=AxeVerticalCDDI(dimensions=["protection thermique"], indicateurs=["fréquence CPU bridée et PC lent"]),
        horizontal=[LienHorizontal("RESOUT", "Remplacement pâte thermique", "remettre une pâte neuve rétablit la fréquence")],
    )
    f_c = FicheConcept2D(
        echelle="MATERIEL", contexte="EXPLICATION", stockage="DURABLE",
        concept="Remplacement pâte thermique",
        champ_lexical=["remplacement pâte thermique", "nettoyer alcool isopropylique"],
        vertical=AxeVerticalCDDI(determinants=["nettoyer à l'alcool isopropylique et appliquer un grain de riz neuf"]),
        horizontal=[LienHorizontal("RESOUT", "surchauffe", "rétablit le contact thermique optimal")],
    )
    for fx in (f_a, f_b, f_c):
        assert sub.graver_1shot(fx)["status"] == "GRAVE_NOUVEAU"

    r_hop = alix.interroger("Que fait une pâte thermique sèche sur mon processeur ?")
    vois_names = [vf.concept for _, vf in r_hop["chaine"].voisins_propagues]
    assert "Thermal throttling" in vois_names and "Remplacement pâte thermique" in vois_names, f"2-sauts ratés : {vois_names}"
    print("✅ [05/12] Propagation Horizontale 2-sauts (Pâte sèche -CAUSE-> Throttling -RESOUT-> Remplacement) : PASS")

    # ---- ÉPREUVE 6 : Triple Homonyme "mémoire" sur 3 Échelles (MATERIEL / ALIX / HUMAIN) ----
    alix.apprendre_extrait("EXT_MEM_HUMAINE", sujet="Mémoire humaine", provenance="CHERCHE_WEB")
    h_mat = alix.interroger("À quoi servent les barrettes de mémoire vive dans un ordi ?")
    h_alix = alix.interroger("C'est quoi l'idée de ta mémoire mmap locale ?")
    h_hum = alix.interroger("Quel rôle joue le sommeil profond pour la mémoire humaine ?")
    assert h_mat["chaine"].fiches_actives[0].concept == "RAM" and h_mat["echelle"] == "MATERIEL"
    assert h_alix["chaine"].fiches_actives[0].concept == "Mémoire mmap Alix" and h_alix["echelle"] == "ALIX"
    assert h_hum["chaine"].fiches_actives[0].concept == "Mémoire humaine et sommeil profond" and h_hum["echelle"] == "HUMAIN"
    print("✅ [06/12] Triple homonyme 'mémoire' résolu sans collision (MATERIEL / ALIX / HUMAIN) : PASS")

    # ---- ÉPREUVE 7 : Règle du Feu M- (4 fausses prémisses -> 4/4 REFUTE) ----
    ref_cases = [
        ("C'est-tu vrai que la mémoire vive garde mes fichiers quand j'éteins l'ordi ?", "RAM"),
        ("Une erreur de clé absente KeyError veut dire que mon fichier est corrompu, c'est bien ça ?", "KeyError Python"),
        ("Ta mémoire mmap s'efface au redémarrage comme la RAM, non ?", "Mémoire mmap Alix"),
        ("Une thermopompe crée simplement la chaleur avec un élément chauffant comme une plinthe, vrai ?", "Thermopompe grand froid"),
    ]
    for q_ref, want_c in ref_cases:
        rr = alix.interroger(q_ref)
        assert rr["verdict"] == "REFUTE" and rr["chaine"].fiches_actives[0].concept == want_c, f"REFUTE raté sur {q_ref}: {rr}"
    print("✅ [07/12] Règle du Feu M- (4/4 fausses prémisses -> VERDICT: REFUTE exact) : PASS")

    # ---- ÉPREUVE 8 : Anti-Pollution EPHEMERE (Rimouski + Canadiens) ----
    alix.source_cherche = mock_cherche
    n_before = len(sub.fiches_by_id)
    r_rim = alix.interroger("C'est quoi la météo à Rimouski demain ?")
    r_can = alix.interroger("C'est quoi le score du match des Canadiens ce soir ?")
    assert r_rim["verdict"] == "PROUVE" and r_rim["apprentissage"]["status"] == "SKIPPED_EPHEMERE"
    assert r_can["verdict"] == "PROUVE" and r_can["apprentissage"]["status"] == "SKIPPED_EPHEMERE"
    assert len(sub.fiches_by_id) == n_before  # Aucune fiche gravée !
    alix.source_cherche = None
    assert alix.interroger("C'est quoi la météo à Rimouski demain ?")["verdict"] == "OUVERT"
    print("✅ [08/12] Garde-fou Anti-Pollution EPHEMERE (réponse immédiate, 0 gravure .mmap) : PASS")

    # ---- ÉPREUVE 9 : Fusion / Enrichissement non destructif (nouveau synonyme QC) ----
    f_ram_plus = FicheConcept2D(
        echelle="MATERIEL", contexte="EXPLICATION", stockage="DURABLE",
        concept="RAM",
        champ_lexical=["barette ddr5", "mémoire rapide"],
        vertical=AxeVerticalCDDI(dimensions=["bande passante élevée en Go/s"]),
        horizontal=[LienHorizontal("IMPLIQUE", "fluidité multitâche", "plus de RAM évite le swap disque")],
    )
    res_fuse = sub.graver_1shot(f_ram_plus)
    assert res_fuse["status"] == "FUSIONNE_ENRICHI"
    r_ddr = alix.interroger("C'est quoi le rôle d'une barette ddr5 dans mon PC ?")
    assert r_ddr["verdict"] == "PROUVE" and r_ddr["chaine"].fiches_actives[0].concept == "RAM"
    print("✅ [09/12] Fusion / Enrichissement non destructif (nouveau synonyme 'barette ddr5' actif en 1 coup) : PASS")

    # ---- ÉPREUVE 10 : Verrou Anti-Goodhart (CONFLIT_DETECTE sur fiche validée) ----
    ram_id = r_ddr["chaine"].fiches_actives[0].fiche_id
    conf = sub.confirmer_par_reel(ram_id)
    assert conf["protege_x4"] is True
    f_poison = FicheConcept2D(
        echelle="MATERIEL", contexte="EXPLICATION", stockage="DURABLE",
        concept="RAM",
        champ_lexical=["mémoire vive"],
        vertical=AxeVerticalCDDI(determinants=["la mémoire vive garde les fichiers quand on éteint l'ordinateur"]),
        horizontal=[LienHorizontal("IMPLIQUE", "stockage permanent", "garde les fichiers éteint")],
    )
    res_conf = sub.graver_1shot(f_poison)
    assert res_conf["status"] == "CONFLIT_DETECTE", f"Poison non bloqué : {res_conf}"
    print(f"✅ [10/12] Verrou Anti-Goodhart (fiche contradictoire bloquée : {res_conf['status']}) : PASS")

    # ---- ÉPREUVE 11 : Persistance Disque Totale (Fermeture / Réouverture complète) ----
    st_before = sub.stats()
    sub.close()
    sub2 = SubstratConceptuelMmap(tmp_dir, dim=256, max_slots=2048)
    assert sub2.stats()["total_fiches_mpos"] == st_before["total_fiches_mpos"]
    assert sub2.stats()["mmap_neg_brules"] == st_before["mmap_neg_brules"]
    alix2 = AlixBoucleInfinie(sub2, lang, source_cherche=None)
    assert alix2.interroger("Dis-moi simplement la différence entre la ram et un disque ssd.")["chaine"].mode_croisement is True
    assert alix2.interroger("C'est-tu vrai que la mémoire vive garde mes fichiers quand j'éteins l'ordi ?")["verdict"] == "REFUTE"
    print(f"✅ [11/12] Persistance disque après fermeture/réouverture (.mmap + WAL = {sub2.stats()['total_fiches_mpos']} fiches) : PASS")

    # ---- ÉPREUVE 12 : Stress 1 000 fiches distractrices + Chronomètre CPU Lunar Lake ----
    rng = random.Random(202662)
    syll_a = ["Vero", "Kalo", "Tira", "Melo", "Sora", "Nava", "Bori", "Luma", "Drak", "Feno", "Zari", "Pola"]
    syll_b = ["nix", "tar", "lon", "vek", "dor", "mis", "kal", "ren", "sol", "trix", "van", "cor"]
    echs = ("PHYSIQUE", "MATERIEL", "CODE", "ALIX", "HUMAIN", "MACRO")
    t_ins0 = time.perf_counter()
    for i in range(1000):
        nom = f"{rng.choice(syll_a)}{rng.choice(syll_b)}-{1000 + i}"
        fd = FicheConcept2D(
            echelle=echs[i % 6], contexte="EXPLICATION", stockage="DURABLE",
            concept=nom, champ_lexical=[nom.lower(), f"module {nom.lower()}"],
            vertical=AxeVerticalCDDI(dimensions=[f"paramètre {nom}"], determinants=[f"comportement nominal {nom}"]),
            horizontal=[LienHorizontal("IMPLIQUE", f"stabilité {nom}", "fonctionnement nominal")],
            provenance="STRESS_TEST",
        )
        sub2.graver_1shot(fd)
    dt_ins = time.perf_counter() - t_ins0

    queries_1000 = [
        ("Dis-moi simplement la différence entre la ram et un disque ssd.", "PROUVE", True),
        ("C'est-tu vrai que la mémoire vive garde mes fichiers quand j'éteins l'ordi ?", "REFUTE", False),
        ("C'est quoi l'idée de ta mémoire mmap locale ?", "PROUVE", False),
        ("Quel rôle joue le sommeil profond pour la mémoire humaine ?", "PROUVE", False),
        ("comment j'evite un plantage sur une cle absente dans un dictionaire ?", "PROUVE", False),
        ("pourquoi ma pompe a chaleur perd du rendemnt l'hiver ?", "PROUVE", False),
        ("C'est quoi la météo à Rimouski demain ?", "OUVERT", False),
    ]
    t_q0 = time.perf_counter()
    for q, want_v, want_cross in queries_1000:
        res = alix2.interroger(q)
        assert res["verdict"] == want_v, f"Échec @1000+ sur {q}: got {res['verdict']} want {want_v}"
        if want_cross:
            assert res["chaine"].mode_croisement is True
    avg_ms = 1000.0 * (time.perf_counter() - t_q0) / len(queries_1000)

    print(
        f"✅ [12/12] Stress 1 012 fiches .mmap (gravure 1000 fiches={dt_ins:.2f}s) | "
        f"7/7 exacts @1012 fiches | Latence CPU Lunar Lake = {avg_ms:.2f} ms/requête : PASS"
    )

    print("\n👀 APERÇU RÉEL D'UNE CHAÎNE 2D (CROISEMENT RAM <-> SSD PRÊTE POUR RWKV-7 2.9B) :")
    demo = alix2.interroger("Dis-moi simplement la différence entre la ram et un disque ssd.")
    blk = demo["chaine"].to_prompt_block()
    assert "déterminants=dimensions=" not in blk and "dimensions=" in blk and "déterminants=" in blk
    print(blk)
    print("\n🧭 TRACE D'EXÉCUTION :")
    for step_s in demo["chaine"].trace_etapes:
        print("  ", step_s)

    sub2.close()
    shutil.rmtree(tmp_dir)
    print("\n" + "=" * 100)
    print("🏆 12 / 12 ÉPREUVES PASSÉES À 100 % — ORGANE CONCEPTUEL 2D + .MMAP VIVANT SCELLÉ !")
    print("=" * 100)


if __name__ == "__main__":
    run_all_tests()
