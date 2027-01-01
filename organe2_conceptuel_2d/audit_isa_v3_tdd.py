#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Suite de Tests Adversariaux TDD Jour 1 — ISA Cognitif V3 (Modules 1 à 6 · 0 token).

Contient INTÉGRALEMENT et VERBATIM les 5 cas-torture Niveau 5-6 + les matrices formelles :
  - CAS 1 : Emboîtement Karttunen + Aspectuel + Polyphonie + Irréel du passé
  - CAS 2 : Signal brut Module 1 + Homophones + Viterbi OOV + Paraphrase INTERDIRE + Seuil 22h > 21h
  - CAS 3 : Audit Niveau 5-6 (5 strates + Quantificateur partiel + Sauts illégaux + Angles morts + Popper)
  - CAS 4 : Arbitre Multi-Sources + Périmètre (DECALAGE_PERIMETRE vs CONTRADICTION_FACTUELLE_PURE)
  - CAS 5 : Chaînage M3/M4 + Loi du maillon faible OR/SEUIL + MAILLON_MANQUANT(Revenu(Entreprise_A))
  - Matrices complètes : Karttunen 6 cases, Aspectuel 3 lignes, Coréférence 3 verrous, Anti-par-cœur M6.
"""

from __future__ import annotations

import pathlib
import sys
import tempfile

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from isa_v3 import (
    BoucleAutoExtension4Tiroirs,
    CompilateurFramesISA,
    CortexAuditMethodologique,
    DecodeurSignalBrut,
    GrapheTypeISA,
    PRIMITIVES_80,
    PlanificateurDAG,
    TYPES_ARETES_10,
)
from isa_v3.m2_isa_frames import projeter_aspect, projeter_karttunen
from isa_v3.m5_audit_methodologique import SourceEnonce


def main() -> int:
    m1 = DecodeurSignalBrut()
    m2 = CompilateurFramesISA()
    m3 = GrapheTypeISA(charger_socle_or=True)
    m4 = PlanificateurDAG(graphe=m3, decodeur=m1, compilateur=m2, max_hops=4)
    m5 = CortexAuditMethodologique(decodeur=m1, compilateur=m2)

    passed = 0
    total = 0

    def check(name: str, cond: bool, detail: str = "") -> None:
        nonlocal passed, total
        total += 1
        mark = "PASS" if cond else "FAIL"
        if cond:
            passed += 1
        print(f"[{mark}] {total:02d}. {name}" + (f" -> {detail}" if detail else ""))

    # ==================================================================
    # CAS 1 — Emboîtement Karttunen + Aspectuel + Polyphonie + Irréel
    # ==================================================================
    cas1_txt = (
        "Selon le vérificateur, la direction n'a pas cessé de retarder l'audit, "
        "même si elle nie avoir empêché les inspecteurs d'accéder aux serveurs. "
        "Si la direction avait publié le rapport en mars, l'amende aurait été évitée."
    )
    r1a = m4.verifier_sur_texte(cas1_txt, "La direction a-t-elle retardé l'audit avant et encore maintenant ?")
    r1b = m4.verifier_sur_texte(cas1_txt, "Les inspecteurs ont-ils accédé aux serveurs ?")
    r1c = m4.verifier_sur_texte(cas1_txt, "Le rapport a-t-il été publié en mars ?")
    r1d = m4.verifier_sur_texte(cas1_txt, "L'amende a-t-elle été évitée ?")

    check(
        "CAS 1A : Retard audit avant & maintenant = VRAI UNIQUEMENT dans Source=vérificateur (jamais fait nu)",
        r1a.statut == "VRAI_DANS_SOURCE_UNIQUEMENT"
        and "vérificateur" in (r1a.source_encapsulee or "").lower()
        and r1a.t_avant == +1 and r1a.t_apres == +1,
        f"statut={r1a.statut} src={r1a.source_encapsulee} t=({r1a.t_avant},{r1a.t_apres})",
    )
    check(
        "CAS 1B : Inspecteurs ont-ils accédé aux serveurs ? -> INDETERMINE (Karttunen NIER 0|0 + EMPECHER -|0)",
        r1b.statut == "INDETERMINE",
        f"statut={r1b.statut} | {r1b.reponse}",
    )
    check(
        "CAS 1C : Le rapport a-t-il été publié en mars ? -> FAUX (irréel du passé)",
        r1c.statut == "VERIF_REFUTE",
        f"statut={r1c.statut} | {r1c.reponse}",
    )
    check(
        "CAS 1D : L'amende a-t-elle été évitée ? -> FAUX (irréel du passé, jamais OBS)",
        r1d.statut == "VERIF_REFUTE",
        f"statut={r1d.statut} | {r1d.reponse}",
    )

    # ==================================================================
    # CAS 2 — Signal brut M1 + Homophones + Viterbi + INTERDIRE + Seuil 22h > 21h
    # ==================================================================
    cas2_txt = "ces clair que le nouvo reglemnt proscri lusage du drone apres 21h , sa empeche pas le monde desayer mais son presque tous pogner sans permis ."
    cas2_q = "Peut-on légalement faire voler un drone à 22 h ?"
    dec2 = m1.decoder(cas2_txt)
    r2 = m4.verifier_sur_texte(cas2_txt, cas2_q)
    norm2 = dec2.texte_normalise.lower()

    check(
        "CAS 2A : Passe homophones (ces->c'est, sa->ça, son->sont)",
        "c'est clair" in norm2 and "ça empêche" in norm2 and "sont presque" in norm2,
        dec2.texte_normalise,
    )
    check(
        "CAS 2B : Viterbi + phonétique OOV (nouvo, reglemnt, proscri, lusage, desayer)",
        all(w in norm2 for w in ("nouveau", "règlement", "proscrit", "l'usage", "d'essayer")),
        dec2.texte_normalise,
    )
    check(
        "CAS 2C : Primitive INTERDIRE (proscrit) + seuil 22 > 21 -> VERIF_REFUTE (Non)",
        r2.statut == "VERIF_REFUTE",
        f"statut={r2.statut} | preuve={r2.chaine_preuve}",
    )

    # ==================================================================
    # CAS 3 — Audit Niveau 5-6 (5 strates + Quantif partiel + Sauts + Angles morts + Popper)
    # ==================================================================
    cas3_txt = (
        "Les accidents ont bondi de 40 % dans le secteur depuis le déploiement des bornes intelligentes. "
        "Tous les opérateurs n'ont pas suivi la mise à jour. "
        "Des ajustements indispensables doivent donc être imposés immédiatement pour garantir la sécurité."
    )
    aud3 = m5.auditer(cas3_txt)
    strates3 = [s["strate"] for s in aud3.strates_par_phrase]
    sauts3 = {s.code for s in aud3.sauts_illegaux}
    angles3 = {a.code for a in aud3.angles_morts}

    check(
        "CAS 3A : Strates P1=OBS (partielle), P2=OBS (négation partielle), P3=NORM",
        strates3 == ["OBS", "OBS", "NORM"]
        and "OBS_PARTIELLE" in aud3.strates_par_phrase[0]["note"]
        and len(aud3.negations_partielles) == 1
        and "EXISTE" in aud3.negations_partielles[0]["formule"],
        f"strates={strates3} neg_part={aud3.negations_partielles}",
    )
    check(
        "CAS 3B : Sauts illégaux : POST_HOC + GUILLOTINE_DE_HUME",
        "POST_HOC_CORRELATION_CAUSALITE" in sauts3 and "GUILLOTINE_DE_HUME" in sauts3,
        str(sorted(sauts3)),
    )
    check(
        "CAS 3C : Angles morts : DENOMINATEUR_MANQUANT + ASYMETRIE_AGENTIVITE + VARIABLE_FIGEE",
        {"DENOMINATEUR_MANQUANT", "ASYMETRIE_AGENTIVITE", "VARIABLE_FIGEE"}.issubset(angles3),
        str(sorted(angles3)),
    )
    check(
        "CAS 3D : Contre-exemple minimal généré automatiquement (zone témoin / dénominateur)",
        len(aud3.contre_exemples_minimaux) >= 1 and any("témoin" in ce.lower() or "dénominateur" in ce.lower() for ce in aud3.contre_exemples_minimaux),
        aud3.contre_exemples_minimaux[0][:100] if aud3.contre_exemples_minimaux else "",
    )

    # ==================================================================
    # CAS 4 — Arbitre Multi-Sources + Périmètre
    # ==================================================================
    src_a = SourceEnonce("Source A", "2024", "2024, souris", "Le composé X réduit l'inflammation de 60 %.")
    src_b = SourceEnonce("Source B", "2025", "2025, essai humain 12 semaines, cohorte H1", "Le composé X n'a aucun effet significatif sur l'inflammation.")
    src_c = SourceEnonce("Source C", "2025", "2025, même essai humain 12 semaines, même cohorte H1", "Le composé X a réduit l'inflammation de 35 %.")
    arb_ab = m5.arbitrer_sources(src_a, src_b)
    arb_bc = m5.arbitrer_sources(src_b, src_c)

    check("CAS 4A : Source A vs Source B -> DECALAGE_PERIMETRE (souris vs humain)", arb_ab.verdict == "DECALAGE_PERIMETRE", f"{arb_ab.verdict} | {arb_ab.explication}")
    check("CAS 4B : Source B vs Source C -> CONTRADICTION_FACTUELLE_PURE", arb_bc.verdict == "CONTRADICTION_FACTUELLE_PURE", f"{arb_bc.verdict} | {arb_bc.explication}")

    # ==================================================================
    # CAS 5 — Chaînage M3/M4 + Loi du maillon faible OR/SEUIL + MAILLON_MANQUANT
    # ==================================================================
    g5 = GrapheTypeISA(charger_socle_or=False)
    g5.ajouter_arete("Rimouski", "PARTIE_DE", "Québec", tier="OR")
    g5.ajouter_arete("Québec", "PARTIE_DE", "Canada", tier="OR")
    g5.ajouter_arete("Entreprise_A", "SITUEE_A", "Rimouski", tier="OR")
    g5.ajouter_arete("Subvention_Z", "CONDITION_DE", "Revenu_inférieur_50k", tier="OR")
    g5.ajouter_arete("Entreprise_A", "EST_UN", "Organisme_exonéré", tier="SEUIL")
    g5.ajouter_arete("Organisme_exonéré", "IMPLIQUE", "Exonéré_taxe", tier="OR")
    p5 = PlanificateurDAG(graphe=g5, decodeur=m1, compilateur=m2, max_hops=4)

    q5_1 = p5.verifier_relation_graphe("Entreprise_A", "Canada")
    q5_2 = p5.verifier_relation_graphe("Entreprise_A", "Subvention_Z")
    q5_3 = p5.verifier_relation_graphe("Entreprise_A", "Exonéré_taxe")

    check("CAS 5 Q1 : Entreprise_A au Canada ? -> VERIF_CONFIRME (100 % OR)", q5_1.statut == "VERIF_CONFIRME" and q5_1.trust_chaine == "OR", f"{q5_1.statut} | {q5_1.chaine_preuve}")
    check("CAS 5 Q2 : Admissible Subvention_Z ? -> MAILLON_MANQUANT(Revenu(Entreprise_A))", q5_2.statut == "MAILLON_MANQUANT" and q5_2.maillon_manquant == "Revenu(Entreprise_A)", f"{q5_2.statut} | {q5_2.maillon_manquant}")
    check("CAS 5 Q3 : Exonérée de taxe ? -> HYPOTHESE_GRAPHE uniquement (1 arête SEUIL)", q5_3.statut == "HYPOTHESE_GRAPHE" and q5_3.trust_chaine == "SEUIL", f"{q5_3.statut} | {q5_3.chaine_preuve}")

    # ==================================================================
    # VÉRIFICATIONS FORMELLES SUPPLÉMENTAIRES (M1..M6)
    # ==================================================================
    check("ISA-80 exactement 80 primitives & 10 types d'arêtes", len(PRIMITIVES_80) == 80 and len(TYPES_ARETES_10) == 10)
    check(
        "Table Karttunen 6 cases exactes",
        projeter_karttunen("REUSSIR", True)[0] == +1 and projeter_karttunen("REUSSIR", False)[0] == -1
        and projeter_karttunen("ECHOUER", True)[0] == -1 and projeter_karttunen("ECHOUER", False)[0] == +1
        and projeter_karttunen("FORCER", True)[0] == +1 and projeter_karttunen("FORCER", False)[0] == 0
        and projeter_karttunen("EMPECHER", True)[0] == -1 and projeter_karttunen("EMPECHER", False)[0] == 0
        and projeter_karttunen("FACTIF", True)[0] == +1 and projeter_karttunen("FACTIF", False)[0] == +1
        and projeter_karttunen("EPISTEMIQUE", True)[1] == "ENCAPSULE_SOURCE",
    )
    check(
        "Table aspectuelle symétrique 3 lignes exactes",
        projeter_aspect("CESSER", True) == {"t_avant": +1, "t_apres": -1}
        and projeter_aspect("CESSER", False) == {"t_avant": +1, "t_apres": +1}
        and projeter_aspect("COMMENCER", True) == {"t_avant": -1, "t_apres": +1}
        and projeter_aspect("COMMENCER", False) == {"t_avant": -1, "t_apres": -1}
        and projeter_aspect("CONTINUER", True) == {"t_avant": +1, "t_apres": +1}
        and projeter_aspect("CONTINUER", False) == {"t_avant": +1, "t_apres": -1},
    )
    check("M1 Viterbi sur chaînes collées (pudechrifrer / griosla)", "pu déchiffrer" in m1.decoder("pudechrifrer").texte_normalise and "gros la" in m1.decoder("griosla").texte_normalise)
    check("M1 Garde OOV stricte ne massacre pas un nom propre (Rimouski)", "Rimouski" in m1.decoder("Rimouski est au Québec.").texte_normalise)

    # Coréférence 3 verrous (Patch #3) : chien->animal PASS (2 sauts OR), chien->entité BLOQUÉ (liste noire + >2 sauts)
    c_ok = m3.resoudre_coreference_infidele(["le chien"], "l'animal")
    c_blk = m3.resoudre_coreference_infidele(["le chien"], "l'entité")
    check("M3 Coréférence 3 verrous : chien->animal (<=2 sauts OR) PASS & chien->entité BLOQUÉ", c_ok is not None and c_ok[0] == "le chien" and c_blk is None, f"ok={c_ok} blk={c_blk}")

    # Module 6 : Anti-par-cœur (refuse (question, réponse)) + patch structurel valide dans Tiroir 1
    with tempfile.TemporaryDirectory() as tmpd:
        m6 = BoucleAutoExtension4Tiroirs(pathlib.Path(tmpd) / "patches.jsonl", decodeur=m1, compilateur=m2, graphe=m3)
        refused_qa = False
        try:
            m6.enregistrer_patch("TIROIR_1_SURFACE", {"question": "Q", "reponse": "R"}, "interdit")
        except ValueError:
            refused_qa = True
        p_ok = m6.enregistrer_patch("TIROIR_1_SURFACE", {"forme_sale": "blablaocr", "forme_propre": "règlement"}, "OCR test")
        check("M6 Anti-par-cœur (refuse Q/R) + Patch Tiroir 1 actif live", refused_qa and "règlement" in m1.decoder("blablaocr").texte_normalise and p_ok.tiroir == "TIROIR_1_SURFACE")

    # ==================================================================
    # TESTS UNITAIRES GÉNÉRAUX DES 4 PATCHES TIROIRS 1-4 + VERROUS ANTI-FN
    # ==================================================================
    # Patch 1 : VALEUR_EXCLUSIVE sur slots fonctionnels (année, quantité, rang, capitale) + Anti-FN multi-valué !
    r_yr = m4.verifier_sur_texte("The film Horizon was released in 2016 to critical acclaim.", "Was the film Horizon released in 2018?")
    r_cnt = m4.verifier_sur_texte("The television series consists of 3 seasons aired between 2012 and 2015.", "Does the series have 4 seasons?")
    r_ord = m4.verifier_sur_texte("Canada is the second largest country in the world by total area.", "Is Canada the first largest country in the world?")
    r_cap = m4.verifier_sur_texte("Ottawa is the capital of Canada.", "Is Toronto the capital of Canada?")
    r_mv_antifn = m4.verifier_sur_texte("The movie stars Alice Morgan and Bob Grant as detectives.", "Does Alice Morgan appear in the movie?")
    check("Patch 1A : VALEUR_EXCLUSIVE année ponctuelle (2016 != 2018) -> VERIF_REFUTE", r_yr.statut == "VERIF_REFUTE", r_yr.reponse)
    check("Patch 1B : VALEUR_EXCLUSIVE quantité totale (3 != 4 seasons) -> VERIF_REFUTE", r_cnt.statut == "VERIF_REFUTE", r_cnt.reponse)
    check("Patch 1C : VALEUR_EXCLUSIVE rang ordinal (second != first) -> VERIF_REFUTE", r_ord.statut == "VERIF_REFUTE", r_ord.reponse)
    check("Patch 1D : VALEUR_EXCLUSIVE capitale unique (Ottawa != Toronto) -> VERIF_REFUTE", r_cap.statut == "VERIF_REFUTE", r_cap.reponse)
    check("Patch 1E (Anti-FN) : Slot multi-valué (casting 'appear') NE réfute PAS", r_mv_antifn.statut == "VERIF_CONFIRME", r_mv_antifn.statut)

    # Patch 2 : Aspectuel CESSER (t_apres=-1) vs présent + Anti-FN si question au passé !
    r_cess1 = m4.verifier_sur_texte("The drama series aired from 2008 and ended in 2014 after six seasons.", "Is the drama series still on the air?")
    r_cess2 = m4.verifier_sur_texte("The band disbanded in 2019 after touring Europe.", "Is the band still active today?")
    r_cess_antifn = m4.verifier_sur_texte("The television series was cancelled in 2014 after low ratings.", "Was the television series cancelled in 2014?")
    check("Patch 2A : CESSER ('ended in 2014') vs présent ('still on the air') -> VERIF_REFUTE", r_cess1.statut == "VERIF_REFUTE", r_cess1.reponse)
    check("Patch 2B : CESSER ('disbanded') vs présent ('still active') -> VERIF_REFUTE", r_cess2.statut == "VERIF_REFUTE", r_cess2.reponse)
    check("Patch 2C (Anti-FN) : Question confirmant l'arrêt passé -> VERIF_CONFIRME", r_cess_antifn.statut == "VERIF_CONFIRME", r_cess_antifn.statut)

    # Patch 3 : Partitions fermées INCOMPATIBLE (OR) + non-collision PARTIE_DE !
    r_geo1 = m4.verifier_sur_texte("The headquarters of the factory are located in Germany.", "Are the headquarters of the factory located in France?")
    r_geo_part = m3.sont_incompatibles_or("california", "united states")
    r_ont = m4.verifier_sur_texte("Atlantis is a fictional island mentioned in Plato's dialogues.", "Is Atlantis a real historical island?")
    r_tax = m4.verifier_sur_texte("A whale is a marine mammal that breathes air.", "Is a whale a fish?")
    check("Patch 3A : Partition PAYS (Germany ⊥ France) -> VERIF_REFUTE & PARTIE_DE (California ⊂ US) non-conflit", r_geo1.statut == "VERIF_REFUTE" and r_geo_part is None, f"geo={r_geo1.statut} part={r_geo_part}")
    check("Patch 3B : Partition ONTOLOGIE (fictional ⊥ real) & TAXONOMIE (mammal ⊥ fish) -> VERIF_REFUTE", r_ont.statut == "VERIF_REFUTE" and r_tax.statut == "VERIF_REFUTE", f"ont={r_ont.statut} tax={r_tax.statut}")

    # Patch 4 : Négation morphologique EN + Verrou anti-FN obligatoire sur "not only ... but also" & "not just" !
    r_morph = m4.verifier_sur_texte("Temporary residents are ineligible for the municipal grant.", "Are temporary residents eligible for the municipal grant?")
    r_notonly = m4.verifier_sur_texte("The vaccine not only reduces symptoms, but also prevents transmission.", "Does the vaccine reduce symptoms?")
    r_notjust = m4.verifier_sur_texte("The treaty is not just a trade agreement, it also covers defense.", "Is the treaty a trade agreement?")
    check("Patch 4A : Négation morphologique EN (ineligible vs eligible) -> VERIF_REFUTE", r_morph.statut == "VERIF_REFUTE", r_morph.reponse)
    check("Patch 4B (Anti-FN critique) : 'not only ... but also' & 'not just' NE renversent JAMAIS la polarité", r_notonly.statut == "VERIF_CONFIRME" and r_notjust.statut == "VERIF_CONFIRME", f"not_only={r_notonly.statut} not_just={r_notjust.statut}")

    # ==================================================================
    # TESTS UNITAIRES GÉNÉRAUX : FOCUS, CORÉFÉRENCE EN, PORTÉE & ANTI-FN
    # ==================================================================
    # 1. Coréférence EN multi-phrases (sujet en phrase 1, verdict en phrase 3 avec "It")
    p_coref_en = (
        "Starlight is a Canadian science fiction television series created for network broadcast. "
        "The story follows a crew traveling across deep space. "
        "It was cancelled in 2016 after three seasons."
    )
    r_coref1 = m4.verifier_sur_texte(p_coref_en, "Is Starlight still on the air?")
    r_coref2 = m4.verifier_sur_texte(p_coref_en, "Is there a season 4 of Starlight?")
    check("Focus + Coréférence EN multi-phrases : phrase 3 'It was cancelled' -> VERIF_REFUTE", r_coref1.statut == "VERIF_REFUTE", r_coref1.reponse)
    check("Focus + Coréférence EN : 'season 4' vs 'three seasons' -> VERIF_REFUTE", r_coref2.statut == "VERIF_REFUTE", r_coref2.reponse)

    # 2. Portée stricte de POLARITY_NEG sur concessive ("Although ... did not ..., it ...")
    p_conc_en = "Although Marcus did not attend university, he became a successful architect in Montreal."
    r_conc_ok = m4.verifier_sur_texte(p_conc_en, "Did Marcus become a successful architect?")
    check("Portée POLARITY_NEG (Anti-FN) : négation dans 'Although ... did not' NE réfute PAS la principale", r_conc_ok.statut == "VERIF_CONFIRME", r_conc_ok.reponse)

    # 3. Priorité adversative "A, but B" (polarité de B prévaut)
    p_but = "The bridge was initially open to heavy trucks, but it is not open to heavy trucks anymore."
    r_but = m4.verifier_sur_texte(p_but, "Is the bridge open to heavy trucks?")
    check("Priorité adversative POST_BUT : 'but it is not open' prévaut -> VERIF_REFUTE", r_but.statut == "VERIF_REFUTE", r_but.reponse)

    # 4. P1 Focus sur axe binaire & P4_MORPH_EN sur paire courte
    r_axis = m4.verifier_sur_texte("The river flows toward the southern border of the valley.", "Does the river flow toward the northern border?")
    r_short = m4.verifier_sur_texte("The school is a private institution funded by tuition.", "Is the school a public institution?")
    check("P1 Focus axe binaire (southern vs northern) -> VERIF_REFUTE", r_axis.statut == "VERIF_REFUTE", r_axis.reponse)
    check("P4 Focus paire courte (private vs public) -> VERIF_REFUTE", r_short.statut == "VERIF_REFUTE", r_short.reponse)

    # 5. Verrou anti-FN sur énumération / plage d'années
    p_enum = "The festival took place in 2014, 2016, and 2018 across three cities."
    r_enum = m4.verifier_sur_texte(p_enum, "Did the festival take place in 2016?")
    check("P1 Anti-FN énumération ('2014, 2016, and 2018') -> VERIF_CONFIRME", r_enum.statut == "VERIF_CONFIRME", r_enum.statut)

    # ==================================================================
    # TESTS UNITAIRES GÉNÉRAUX : OPTION 1 (PORTE FOCUS + GARDE CESSER) & OPTION 2 (M1/M2/M5 TERRAIN FR)
    # ==================================================================
    # 6. M1 garde morphologique anti-charcutage sur mots FR courants ("ailleurs", "devient", "couleurs", "maintient")
    dec_fr_ok = m1.decoder("Par ailleurs, il devient clair que ces couleurs restent stables et il maintient le cap.")
    check(
        "M1 Anti-charcutage Viterbi FR ('ailleurs', 'devient', 'couleurs', 'maintient' intacts)",
        all(w in dec_fr_ok.texte_normalise.lower() for w in ("ailleurs", "devient", "couleurs", "maintient")),
        dec_fr_ok.texte_normalise,
    )

    # 7. M2 : "cette mesure" (politique) != MESURER et "Il devient donc urgent..." -> NORM
    comp_norm = m2.compiler("Il devient donc urgent d'appliquer cette mesure dès demain.")
    check(
        "M2 Strate NORM sur 'Il devient donc urgent' + 'cette mesure' != MESURER",
        bool(comp_norm.frames) and comp_norm.frames[0].strate == "NORM" and comp_norm.frames[0].primitive != "MESURER",
        f"strate={comp_norm.frames[0].strate if comp_norm.frames else None} prim={comp_norm.frames[0].primitive if comp_norm.frames else None}",
    )

    # 8. M4 Porte entailment Focus : sujet présent, Focus absent -> NON_MENTIONNE (jamais fourre-tout CONFIRME)
    p_subj_only = "Solaris is a port city in northern Italy known for its marble cathedral and medieval harbor."
    r_focus_miss = m4.verifier_sur_texte(p_subj_only, "Does Solaris host an international spaceport?")
    check(
        "M4 Porte entailment Focus (Option 1) : sujet présent, Focus absent -> NON_MENTIONNE",
        r_focus_miss.statut == "NON_MENTIONNE",
        f"{r_focus_miss.statut} | {r_focus_miss.reponse}",
    )

    # 9. M4 Garde Sujet sur P2_CESSER : décès d'un fondateur secondaire ≠ fin de l'organisation
    p_cess_sec = (
        "Northwind Foundation is a public charity operating clinics across Ontario. "
        "Its co-founder Arthur Vance died in 2011 at age eighty."
    )
    r_cess_sec = m4.verifier_sur_texte(p_cess_sec, "Is Northwind Foundation still operating clinics?")
    check(
        "M4 Garde Sujet P2_CESSER (Option 1) : décès secondaire ne réfute PAS le sujet principal",
        r_cess_sec.statut == "VERIF_CONFIRME",
        f"{r_cess_sec.statut} | {r_cess_sec.reponse}",
    )

    # 10. M5 Élision "Depuis l'..." déclenche POST_HOC + FENETRE_TEMPORELLE_TRONQUEE
    aud_el = m5.auditer("Depuis l'adoption du nouveau tarif dans le quartier, les plaintes ont chuté de 12 points.")
    s_el = {s.code for s in aud_el.sauts_illegaux}
    a_el = {a.code for a in aud_el.angles_morts}
    check(
        "M5 Élision 'Depuis l'...' + points sans base -> POST_HOC + FENETRE + DENOMINATEUR",
        {"POST_HOC_CORRELATION_CAUSALITE"} <= s_el and {"FENETRE_TEMPORELLE_TRONQUEE", "DENOMINATEUR_MANQUANT"} <= a_el,
        f"sauts={sorted(s_el)} angles={sorted(a_el)}",
    )

    # 11. M5 Biais de survie + Source juge et partie + Polyphonie extraite (phrase inédite)
    aud_jp = m5.auditer(
        "Le revenu moyen a bondi de 18 points parmi ceux qui sont restés dans le programme, "
        "et les promoteurs déclarent qu'aucun participant ne s'est plaint."
    )
    a_jp = {a.code for a in aud_jp.angles_morts}
    srcs_jp = [s["source"].lower() for s in aud_jp.sources_citees]
    check(
        "M5 Biais de survie + Source juge et partie + Polyphonie extraite",
        {"BIAIS_SURVIE_SELECTION", "SOURCE_JUGE_ET_PARTIE"} <= a_jp and any("promoteur" in s for s in srcs_jp),
        f"angles={sorted(a_jp)} srcs={srcs_jp}",
    )

    # 12. M5 Glissement de périmètre + Guillotine de Hume + Critère non falsifiable (phrase inédite)
    aud_gp = m5.auditer(
        "Les essais dans trois écoles pilotes locales montrent une baisse des retards. "
        "Il devient donc urgent d'étendre cette mesure à tous les adultes du pays pour éliminer totalement l'absentéisme."
    )
    s_gp = {s.code for s in aud_gp.sauts_illegaux}
    a_gp = {a.code for a in aud_gp.angles_morts}
    check(
        "M5 Glissement de périmètre + Guillotine de Hume + Critère non falsifiable",
        {"GUILLOTINE_DE_HUME", "GLISSEMENT_PERIMETRE_OBS_VERS_GENERAL"} <= s_gp and "CRITERE_NON_FALSIFIABLE" in a_gp,
        f"sauts={sorted(s_gp)} angles={sorted(a_gp)}",
    )

    # ==================================================================
    # TESTS UNITAIRES DU BRANCHEMENT CONVERSATIONNEL DIRECT (SANS PRÉFIXE + MULTI-TOURS)
    # ==================================================================
    from isa_v3 import CortexISAV3
    cx = CortexISAV3()

    # 13. M1 homophone QC courant "ces quoi ..." -> "c'est quoi ..."
    dec_qc_q = m1.decoder("ces quoi la thermodynamique ?")
    check(
        "M1 Homophone QC conversationnel ('ces quoi ...' -> 'c'est quoi ...')",
        dec_qc_q.texte_normalise.lower().startswith("c'est quoi"),
        dec_qc_q.texte_normalise,
    )

    # 14. Collage libre SANS PRÉFIXE d'un texte français -> audit M5 auto + mémorisation texte_actif
    txt_auto = (
        "Depuis l'interdiction des téléphones en classe dans douze écoles pilotes de la région, "
        "la moyenne générale en mathématiques a grimpé de 9 points chez les élèves qui ont terminé le trimestre, "
        "et les directions affirment qu'aucun élève n'a contesté le règlement. "
        "Il devient donc urgent d'étendre cette mesure à l'ensemble des cégeps afin d'éradiquer l'échec scolaire."
    )
    r_auto = cx.auto_analyser_texte_libre(txt_auto)
    check(
        "Conversation directe : collage texte SANS préfixe -> audit M5 auto + texte mémorisé",
        r_auto is not None and r_auto["mode"] == "ISA_V3/AUDIT_METHODOLOGIQUE_AUTO" and cx.texte_actif == txt_auto,
        str(r_auto["mode"] if r_auto else None),
    )

    # 15. Suivi multi-tours : sources + hors-sujet non capturé + oubli explicite
    r_src = cx.executer_demande("Quelles sont les sources citées ?")
    r_hors = cx.executer_demande("Quelle est la vitesse de la lumière dans le vide ?")
    r_oub = cx.executer_demande("Oublie le texte")
    check(
        "Conversation multi-tours : suivi sources + hors-sujet laissé au substrat 1M + 'Oublie le texte'",
        (
            r_src is not None and r_src["mode"] == "ISA_V3/SUIVI_SOURCES"
            and r_hors is None
            and r_oub is not None and cx.texte_actif is None
        ),
        f"src={r_src['mode'] if r_src else None} hors={r_hors} oub={cx.texte_actif}",
    )

    # 16. Texte + question inline SANS préfixe -> M4 répond + enchaînement multi-tours Karttunen/Irréel
    r_in = cx.auto_analyser_texte_libre(
        "Selon le vérificateur, la direction n'a pas cessé de retarder l'audit, "
        "même si elle nie avoir empêché les inspecteurs d'accéder aux serveurs. "
        "Si la direction avait publié le rapport en mars, l'amende aurait été évitée. "
        "Les inspecteurs ont-ils accédé aux serveurs ?"
    )
    r_f1 = cx.executer_demande("Le rapport a-t-il été publié en mars ?")
    r_f2 = cx.executer_demande("L'amende a-t-elle été évitée ?")
    check(
        "Conversation directe : texte + question SANS préfixe + 2 suivis multi-tours (INDETERMINE + 2x REFUTE)",
        (
            r_in is not None and r_in["data"]["statut_isa"] == "INDETERMINE"
            and r_f1 is not None and r_f1["data"]["statut_isa"] == "VERIF_REFUTE"
            and r_f2 is not None and r_f2["data"]["statut_isa"] == "VERIF_REFUTE"
        ),
        f"in={r_in['data']['statut_isa'] if r_in else None} f1={r_f1['data']['statut_isa'] if r_f1 else None} f2={r_f2['data']['statut_isa'] if r_f2 else None}",
    )

    # 17. Texte QC sale + question SANS préfixe -> M1 + M4 VERIF_REFUTE
    r_qc = cx.auto_analyser_texte_libre(
        "ces clair que le nouvo reglemnt proscri lusage du drone apres 21h , "
        "sa empeche pas le monde desayer mais son presque tous pogner sans permis . "
        "Peut-on légalement faire voler un drone à 22 h ?"
    )
    check(
        "Conversation directe : texte QC sale + question SANS préfixe -> VERIF_REFUTE",
        r_qc is not None and r_qc["data"]["statut_isa"] == "VERIF_REFUTE",
        str(r_qc["data"]["statut_isa"] if r_qc else None),
    )

    # ==================================================================
    # TESTS UNITAIRES M5 NIVEAU 5 : TEXTE LONG MULTI-PARAGRAPHES + 4 DÉTECTEURS RHÉTORIQUES
    # ==================================================================
    # 18. Faux dilemme + Appel à la peur
    aud_fd = m5.auditer(
        "Il n'y a que deux choix : soit on adopte ce décret dès ce soir, soit la ville sombre. "
        "Sinon ce sera le chaos et l'effondrement total de nos services."
    )
    a_fd = {a.code for a in aud_fd.angles_morts}
    check(
        "M5 Rhétorique N5 : FAUX_DILEMME_POLARISATION + APPEL_PEUR_CATASTROPHISME",
        {"FAUX_DILEMME_POLARISATION", "APPEL_PEUR_CATASTROPHISME"} <= a_fd,
        f"angles={sorted(a_fd)}",
    )

    # 19. Cadrage émotionnel chargé + Autorité vague anonyme (sans date/institution)
    aud_em = m5.auditer(
        "Des études montrent que cette réforme scandaleuse et catastrophique nuit aux familles. "
        "Tout le monde sait que cette approche est absurde."
    )
    a_em = {a.code for a in aud_em.angles_morts}
    check(
        "M5 Rhétorique N5 : CADRAGE_EMOTIONNEL_CHARGE + AUTORITE_VAGUE_ANONYME",
        {"CADRAGE_EMOTIONNEL_CHARGE", "AUTORITE_VAGUE_ANONYME"} <= a_em,
        f"angles={sorted(a_em)}",
    )

    # 20. Anti-faux-positif sur autorité nommée et datée (ne doit PAS déclencher AUTORITE_VAGUE_ANONYME)
    aud_cit = m5.auditer(
        "Des études montrent selon Statistique Canada en 2024 une stabilité du taux de diplomation."
    )
    a_cit = {a.code for a in aud_cit.angles_morts}
    check(
        "M5 Anti-FP : source nommée + datée (Statistique Canada 2024) != AUTORITE_VAGUE_ANONYME",
        "AUTORITE_VAGUE_ANONYME" not in a_cit,
        f"angles={sorted(a_cit)}",
    )

    # 21. Texte long multi-paragraphes (3 §) -> fil argumentatif §1..§3 généré automatiquement
    txt_long = (
        "Les données régionales montrent une hausse de la fréquentation des bibliothèques depuis trois ans.\n\n"
        "Selon l'association des libraires, les jeunes empruntent davantage d'essais scientifiques qu'en 2019.\n\n"
        "Il devient donc urgent de doubler les horaires d'ouverture partout dans la province."
    )
    aud_long = m5.auditer(txt_long)
    roles_long = [p["role"] for p in aud_long.plan_paragraphes]
    check(
        "M5 Texte long multi-paragraphes : fil argumentatif 3 § (OBS -> OBS -> NORM)",
        len(aud_long.plan_paragraphes) == 3 and roles_long[-1] == "PRESCRIPTION_NORM",
        f"roles={roles_long}",
    )

    # ==================================================================
    # TESTS UNITAIRES CHANTIER 2 : MOTEUR DE RAISONNEMENT SYMBOLIQUE 0-TOKEN
    # ==================================================================
    from moteur_raisonnement_symbolique_0token import MoteurRaisonnementSymbolique0Token
    msym = MoteurRaisonnementSymbolique0Token()

    v_fol = msym.resoudre_qcm(
        "Select the best translation into predicate logic. David teaches Chris. (c: Chris; d: David; Txy: x teaches y)",
        ["Tdc", "Tcd", "Tcc", "dTc"],
    )
    check("Sym 1 : Traduction FOL exacte (David teaches Chris -> Tdc)", v_fol is not None and v_fol.indice_choix == 0, str(v_fol))

    v_taut = msym.resoudre_qcm("Which of the following is a tautology?", ["P & ~P", "P -> (Q -> P)", "P -> Q", "P | Q"])
    check("Sym 2 : Table de vérité exhaustive — unique TAUTOLOGIE", v_taut is not None and v_taut.indice_choix == 1, str(v_taut))

    v_cons = msym.resoudre_qcm("1. P -> Q\n2. ~Q\n/ ∴ ~P. Is this valid?", ["Valid", "Invalid"])
    check("Sym 3 : Consécution logique exacte Modus Tollens -> Valid", v_cons is not None and v_cons.indice_choix == 0, str(v_cons))

    v_eq = msym.resoudre_qcm("Solve for x: 3x - 7 = 14", ["5", "6", "7", "8"])
    check("Sym 4 : SymPy résolution d'équation exacte (3x - 7 = 14 -> 7)", v_eq is not None and v_eq.indice_choix == 2, str(v_eq))

    v_rect = msym.resoudre_qcm(
        "The length of a rectangle is twice its width. Given the length of the diagonal is $5\\sqrt{5}$, find the area of the rectangle.",
        ["2500", "2", "50", "25"],
    )
    check("Sym 5 : SymPy géométrie exacte (rectangle + diagonale -> 50)", v_rect is not None and v_rect.indice_choix == 2, str(v_rect))

    v_w1 = msym.resoudre_qcm("Sarah was a much better surgeon than Maria so _ always got the easier cases.", ["Sarah", "Maria"], kind="wino")
    v_w2 = msym.resoudre_qcm("Sarah was a much better surgeon than Maria so _ always got the harder cases.", ["Sarah", "Maria"], kind="wino")
    check(
        "Sym 6 : Monotonie comparative ISA V3 (easier -> Maria, harder -> Sarah)",
        v_w1 is not None and v_w1.indice_choix == 1 and v_w2 is not None and v_w2.indice_choix == 0,
        f"easy={v_w1.indice_choix if v_w1 else None} hard={v_w2.indice_choix if v_w2 else None}",
    )

    r_free_eq = msym.executer_demande_libre("résous 2x + 5 = 17")
    r_free_log = msym.executer_demande_libre("logique : P -> Q ; ~Q / ~P")
    check(
        "Sym 7 : Conversation libre Alix en prose (résous équation + logique formelle 0-token)",
        r_free_eq is not None and "x = 6" in r_free_eq["synthese"] and r_free_log is not None and "valide" in r_free_log["synthese"].lower(),
        f"eq={r_free_eq['synthese'] if r_free_eq else None}",
    )

    # ==================================================================
    # TESTS UNITAIRES EWLD : ESPACE DE TRAVAIL DE LIAISON DYNAMIQUE (100 % C:)
    # ==================================================================
    from cerveau_raisonnement import PontRaisonnementAutonome
    pont_c = PontRaisonnementAutonome()
    try:
        # 1. Diagnostic par élimination (auto + phares intacts -> élimine batterie, retient démarreur)
        r_diag1 = pont_c.executer_demande_conversation("Mon char ne démarre pas, mais les phares fonctionnent — quelle est la cause ?")
        check(
            "EWLD 1 : Diagnostic par élimination (char/phares -> batterie ÉLIMINÉE, démarreur RETENU)",
            r_diag1 is not None and r_diag1["mode"] == "EWLD/DIAGNOSTIC_ABDUCTION"
            and any("batterie" in x.lower() for x in r_diag1["data"]["eliminees"])
            and any("démarreur" in x.lower() or "demarreur" in x.lower() for x in r_diag1["data"]["retenues"]),
            str(r_diag1["data"] if r_diag1 else None),
        )

        # 2. Diagnostic par élimination générique sur prémisse utilisateur (Modus Tollens pur !)
        r_diag2 = pont_c.executer_demande_conversation(
            "La panne électrique cause arrêt pompe et arrêt ventilateur. La pompe ne marche pas mais le ventilateur fonctionne."
        )
        check(
            "EWLD 2 : Diagnostic Modus Tollens pur sur prémisse utilisateur (panne électrique ÉLIMINÉE)",
            r_diag2 is not None and r_diag2["mode"] == "EWLD/DIAGNOSTIC_ABDUCTION"
            and any("panne electrique" in x.lower() for x in r_diag2["data"]["eliminees"]),
            str(r_diag2["data"] if r_diag2 else None),
        )

        # 3. Simulation d'impact en cascade (→ propagation signée multi-sauts)
        r_sim = pont_c.executer_demande_conversation("Et si la chaleur augmente ?")
        check(
            "EWLD 3 : Simulation cascade hypothétique sur graphe local C: (chaleur augmente)",
            r_sim is not None and r_sim["mode"] == "EWLD/SIMULATION_CASCADE" and len(r_sim["data"]["impacts"]) >= 1,
            str(r_sim["faits"] if r_sim else None),
        )

        # 4. Plan d'intervention (¬ leviers amont pour empêcher un phénomène)
        r_int = pont_c.executer_demande_conversation("Comment empêcher le gel ?")
        check(
            "EWLD 4 : Plan d'intervention structurel amont sur C: (empêcher le gel)",
            r_int is not None and r_int["mode"] == "EWLD/PLAN_INTERVENTION" and len(r_int["data"]["leviers"]) >= 1,
            str(r_int["data"]["leviers"] if r_int else None),
        )

        # 5. Pont multi-sauts hybride 100 % C: en prose FR (congélateur -> refroidissement -> gel -> état solide)
        r_pont = pont_c.executer_demande_conversation("Quel est le lien entre congélateur et solide ?")
        check(
            "EWLD 5 : Liaison multi-sauts hybride 100 % C: en prose FR (congélateur -> refroidissement -> gel -> état solide)",
            r_pont is not None
            and "refroidissement" in r_pont["synthese"].lower()
            and "gel" in r_pont["synthese"].lower()
            and "--[" not in r_pont["synthese"],
            str(r_pont["synthese"] if r_pont else None),
        )
    finally:
        pont_c.close()

    # 6. Liaison RÉELLE multi-sauts À TRAVERS LES FICHES 1M (OR + SEUIL) + Intervention depuis fiche OR en prose !
    mem_1m = _HERE / "memoire"
    if mem_1m.exists():
        from mmap_conceptuel_2d import SubstratConceptuelMmap
        sub_1m = SubstratConceptuelMmap(mem_1m)
        pont_1m = PontRaisonnementAutonome(substrat_2d=sub_1m)
        try:
            r_1m_bridge = pont_1m.executer_demande_conversation("Quel est le lien entre photosynthèse et lois de Newton ?")
            r_1m_int = pont_1m.executer_demande_conversation("Comment empêcher le biais de confirmation ?")
            check(
                "EWLD 6 : Liaison réelle 2 sauts DANS les fiches 1M en prose (photosynthèse -> thermodynamique -> Newton) + remède OR",
                (
                    r_1m_bridge is not None and r_1m_bridge["mode"] == "EWLD/PONT_FICHES_1M"
                    and r_1m_bridge["data"]["nb_fiches_1m"] >= 2
                    and "thermodynamique" in r_1m_bridge["synthese"].lower()
                    and "--[" not in r_1m_bridge["synthese"]
                    and r_1m_int is not None and any("red-teaming" in x.lower() for x in r_1m_int["data"]["leviers"])
                    and "red-teaming" in r_1m_int["synthese"].lower()
                ),
                f"bridge={r_1m_bridge['synthese'][:120] if r_1m_bridge else None} | int={r_1m_int['synthese'][:120] if r_1m_int else None}",
            )
        finally:
            pont_1m.close()
            sub_1m.close()

    # 7. Qualité prose M5 (zéro code interne MAJUSCULE ni flèche ASCII dans la réponse humaine)
    r_prose_m5 = cx.auto_analyser_texte_libre(txt_auto)
    check(
        "Prose M5 : Audit Niveau 5 rédigé en vraie prose fluide (0 code interne, 0 flèche robotique)",
        r_prose_m5 is not None
        and "POST_HOC" not in r_prose_m5["synthese"]
        and "GUILLOTINE_DE_HUME" not in r_prose_m5["synthese"]
        and "BIAIS_SURVIE" not in r_prose_m5["synthese"]
        and "biais de survie" in r_prose_m5["synthese"].lower(),
        str(r_prose_m5["synthese"][:160] if r_prose_m5 else None),
    )

    # 8. Qualité prose Fiches 2D & Réfutation M- (zéro `dimensions=`, `déterminants=` ni `--[`)
    from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal
    from cerveau_raisonnement.prose_raisonnement_0token import (
        rediger_croisement_prose,
        rediger_fiche_2d_prose,
        rediger_refutation_mneg_prose,
    )
    f_test = FicheConcept2D(
        echelle="PHYSIQUE",
        contexte="EXPLICATION",
        stockage="DURABLE",
        concept="Photosynthèse",
        champ_lexical=["photosynthese"],
        vertical=AxeVerticalCDDI(
            dimensions=["processus par lequel les plantes convertissent la lumière en glucose"],
            determinants=["la chlorophylle capte les photons dans les chloroplastes"],
            indicateurs=["toujours vérifier la présence de lumière et de CO2"],
        ),
        horizontal=[LienHorizontal("CAUSE", "Oxygène atmosphérique", "alimente la biosphère")],
        brules=["croire que les plantes tirent toute leur masse du sol"],
    )
    p_def = rediger_fiche_2d_prose(f_test)
    p_ref = rediger_refutation_mneg_prose(f_test, f_test.brules[0])
    check(
        "Prose Fiches 2D & M- : zéro 'dimensions=', 'déterminants=' ni '--['",
        all(tok not in (p_def + p_ref) for tok in ("dimensions=", "déterminants=", "indicateurs=", "--["))
        and "En réalité" in p_ref and "Photosynthèse" in p_def,
        f"def={p_def[:90]} | ref={p_ref[:90]}",
    )

    # 9. Correctifs comparatifs (5 mécanismes généraux 0-token : Négation partielle, Courriel, Ponts FR, Entité fictive, Playbooks Comm)
    r_np_none = cx.m4.verifier_sur_texte(
        "Tous les étudiants n'ont pas réussi l'examen.",
        "Est-ce que cela signifie qu'aucun étudiant n'a réussi l'examen ?",
    )
    r_np_all = cx.m4.verifier_sur_texte(
        "Tous les étudiants n'ont pas réussi l'examen.",
        "Est-ce que tous les étudiants ont réussi l'examen ?",
    )
    r_np_some = cx.m4.verifier_sur_texte(
        "Tous les étudiants n'ont pas réussi l'examen.",
        "Est-ce que certains étudiants n'ont pas réussi l'examen ?",
    )
    check(
        "Patch 1 (D3 général) : NEGATION_PARTIELLE réfute 'aucun' et 'tous', confirme 'certains ne...pas'",
        r_np_none.statut == "VERIF_REFUTE" and r_np_all.statut == "VERIF_REFUTE" and r_np_some.statut == "VERIF_CONFIRME",
        f"none={r_np_none.statut}, all={r_np_all.statut}, some={r_np_some.statut}",
    )

    from competences_operationnelles import executer_competence_operationnelle
    r_mail1 = executer_competence_operationnelle("Écris un court courriel poli pour reporter une réunion de mardi à jeudi après-midi.")
    r_mail2 = executer_competence_operationnelle("Rédige un courriel pour annuler notre rendez-vous de demain.")
    r_cr = executer_competence_operationnelle("Prépare un compte rendu de réunion avec plan d'action.")
    check(
        "Patch 4 (R1 général) : Courriel poli paramétré (report/annulation) sans casser compte rendu de réunion",
        (
            r_mail1 is not None and r_mail1.competence == "document_courriel_poli"
            and "jeudi après-midi" in r_mail1.synthese.lower() and "mardi" in r_mail1.synthese.lower()
            and r_mail2 is not None and r_mail2.competence == "document_courriel_poli" and "annul" in r_mail2.synthese.lower()
            and r_cr is not None and r_cr.competence == "document_plan_action"
        ),
        f"m1={r_mail1.competence if r_mail1 else None} | m2={r_mail2.competence if r_mail2 else None} | cr={r_cr.competence if r_cr else None}",
    )

    from cerveau_raisonnement.espace_travail_liaison import EspaceTravailLiaison
    check(
        "Patch 3 (C2/C3 général) : Détecteur anglais brut + anti-préface sur ponts 5M",
        EspaceTravailLiaison._est_texte_anglais_brut("It's important to note that entropy and information content are measured in bits")
        and not EspaceTravailLiaison._est_texte_anglais_brut("La capacité thermique de l'océan régule le climat côtier."),
        "filtre langue FR/EN ponts 5M",
    )

    if mem_1m.exists():
        from memoire_procedurale_mmap import MemoireProceduraleMmap
        from mmap_conceptuel_2d import SubstratConceptuelMmap
        from alix_logomate_pipeline import AlixLogomatePipeline
        sub_p = SubstratConceptuelMmap(mem_1m)
        mp_p = MemoireProceduraleMmap(_HERE / "memoire_procedurale", dim=256, max_slots=4096)
        try:
            pipe_p = AlixLogomatePipeline(sub_p, memoire_procedurale=mp_p)
            p_fict = pipe_p.repondre("Quelle est la population exacte de la planète fictive de Zorglub-sur-Quasar en 2029 ?", auto_apprendre=False)
            p_hom = pipe_p.repondre("Quel est le produit intérieur brut exact de Valmont-sur-Vortex ?", auto_apprendre=False)
            p_comm = pipe_p.repondre("Comment gérer un conflit avec un collègue qui refuse d'écouter ?", auto_apprendre=False)
            p_fb = pipe_p.repondre("Comment donner un retour critique constructif sans braquer ?", auto_apprendre=False)
            p_c2 = pipe_p.repondre("Quel est le lien entre entropie et information ?", auto_apprendre=False)
            p_c3 = pipe_p.repondre("Quel est le lien entre climat et océan ?", auto_apprendre=False)
            check(
                "Patch 2 (H3 général) : Abstention sur entité fictive explicite ET nom composé inconnu (anti-homonyme)",
                p_fict["statut"] == "ABSTENTION" and p_hom["statut"] == "ABSTENTION" and "moselle" not in p_hom["reponse"].lower(),
                f"fict={p_fict['statut']} | hom={p_hom['statut']} ({p_hom['reponse'][:80]})",
            )
            check(
                "Patch 3 live (C2/C3) : Ponts 5M 100 % français sans bruit anglais ni Foreward",
                all(bad not in (p_c2["reponse"] + " " + p_c3["reponse"]).lower()
                    for bad in ("it's important", "foreward", "welcome to the comprehensive"))
                and "shannon" in p_c2["reponse"].lower()
                and "océan" in p_c3["reponse"].lower(),
                f"c2={p_c2['reponse'][:90]} | c3={p_c3['reponse'][:90]}",
            )
            check(
                "Patch 5 (R2 général) : Playbooks OR Communication (conflit collègue + feedback constructif)",
                "COMMUNICATION_RELATIONS" in p_comm["organe_source"] and "cadre privé" in p_comm["reponse"].lower()
                and "COMMUNICATION_RELATIONS" in p_fb["organe_source"],
                f"comm={p_comm['organe_source']} | fb={p_fb['organe_source']}",
            )
        finally:
            mp_p.close()
            sub_p.close()

    print("=" * 84)
    print(f"RÉSULTAT SUITE TDD JOUR 1 (ISA V3 · 5 CAS + MATRICES + FOCUS + N5-N6 + LIVE + SYM + EWLD) : {passed}/{total} PASS (0 token)")
    print("=" * 84)
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
