#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plume de Raisonnement en Prose d'Alix (100 % 0-Token · 0 LLM · 0 Hallucination).

Transforme les structures de raisonnement (EWLD, Graphe Causal 3,45M, Fiches 1M,
Logique Formelle, SymPy et Audit Critique ISA V3 M4/M5) en vraie prose française
fluide, naturelle et lisible — sans jargon de debug, sans flèches ASCII ni listes
robotiques, tout en conservant 100 % de la rigueur logique et du signe prouvé.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from alix_2d_schema import norm_ascii


# Traduction propre vers le français courant des nœuds EN fréquents du graphe causal / ConceptNet
_EN_TO_FR: Dict[str, str] = {
    "freezer": "le congélateur",
    "cooling": "le refroidissement",
    "freezing": "le gel",
    "solid": "l'état solide",
    "liquid": "l'état liquide",
    "gas": "l'état gazeux",
    "water": "l'eau",
    "ice": "la glace",
    "steam": "la vapeur",
    "vapor": "la vapeur",
    "heat": "la chaleur",
    "cold": "le froid",
    "fire": "le feu",
    "heat and light": "la chaleur et la lumière",
    "thermal expansion": "la dilatation thermique",
    "oxygen": "l'oxygène",
    "oxygen to burn": "un apport d'oxygène pour la combustion",
    "rain": "la pluie",
    "clouds": "les nuages",
    "condensation": "la condensation",
    "evaporation": "l'évaporation",
    "melting": "la fonte",
    "chemical reactions": "les réactions chimiques",
    "rocks to crack": "la fissuration des roches",
    "sun": "le soleil",
    "light": "la lumière",
    "gravity": "la gravité",
    "friction": "le frottement",
    "drought": "la sécheresse",
    "flood": "les inondations",
    "erosion": "l'érosion",
    "wind": "le vent",
    "storm": "les orages",
    "smoke": "la fumée",
    "electricity": "l'électricité",
    "battery": "la batterie",
    "fatigue": "la fatigue",
    "tiredness": "la fatigue",
    "stress": "le stress",
    "sleep": "le sommeil",
    "fever": "la fièvre",
    "infection": "l'infection",
    "disease": "la maladie",
    "virus": "le virus",
    "bacteria": "les bactéries",
    "inflation": "l'inflation",
    "price": "les prix",
    "unemployment": "le chômage",
    "photosynthesis": "la photosynthèse",
    "plant": "les plantes",
    "environment": "l'environnement",
    "red-teaming": "le red-teaming",
}

# Bruits ConceptNet trop vagues à ne jamais mettre en avant dans une phrase humaine
_NOISY_CASCADE_NODES = frozenset({
    "out", "body", "oven", "first event", "something", "thing", "object", "objet",
    "person", "people", "place", "way", "time", "part", "good", "bad", "use",
    "glass of lemonade",
})

_VERBES_RELATION: Dict[str, str] = {
    "cause": "provoque",
    "causes": "provoque",
    "entraine": "entraîne",
    "provoque": "provoque",
    "augmente": "fait augmenter",
    "diminue": "fait diminuer",
    "reduit": "réduit",
    "empeche": "empêche",
    "inhibe": "freine",
    "implique": "repose sur",
    "inv_implique": "se rattache directement à",
    "necessite": "exige",
    "hasprerequisite": "nécessite",
    "usedfor": "sert à",
    "isa": "est une forme de",
    "partof": "fait partie de",
    "resout": "permet de corriger",
    "inv_resout": "peut être corrigé par",
    "inv_cause": "découle de",
    "inv_entraine": "résulte de",
}


def humaniser_terme(terme: str, avec_article: bool = False) -> str:
    """Rend un nœud de graphe lisible en bon français (traduit les nœuds EN courants, nettoie les underscores)."""
    raw = (terme or "").strip().replace("_", " ")
    low = norm_ascii(raw)
    if low in _EN_TO_FR:
        return _EN_TO_FR[low]
    # Restaurer les accents français courants si le nœud avait été normalisé en ASCII
    acc_map = {
        "photosynthese": "photosynthèse",
        "energie": "énergie",
        "respiration": "respiration",
        "mecanique": "mécanique",
        "thermodynamique": "thermodynamique",
        "electricite": "électricité",
        "secheresse": "sécheresse",
        "congelateur": "congélateur",
        "methode": "méthode",
        "echantillon": "échantillon",
        "selection": "sélection",
        "perimetre": "périmètre",
        "systeme": "système",
        "hypothese": "hypothèse",
        "theoreme": "théorème",
        "panne electrique": "panne électrique",
        "demarreur": "démarreur",
        "reseau": "réseau",
        "telephone": "téléphone",
        "eleve": "élève",
        "ecole": "école",
        "cegep": "cégep",
        "universite": "université",
        "gravite": "gravité",
        "planetaire": "planétaire",
        "complexite": "complexité",
        "interet": "intérêt",
        "democratie": "démocratie",
        "separation": "séparation",
        "biomimetisme": "biomimétisme",
        "aerodynamique": "aérodynamique",
        "decision": "décision",
        "ocean": "océan",
        "evolution": "évolution",
        "securite": "sécurité",
        "memoire": "mémoire",
        "orbit": "l'orbite",
    }
    txt = raw
    for k, v in acc_map.items():
        txt = re.sub(rf"\b{re.escape(k)}\b", v, txt, flags=re.I)
    if avec_article and not re.match(r"^(?:le |la |les |l'|un |une |des |du |de )", txt, re.I):
        return f"« {txt} »"
    return txt


def _clean_expl(exp: str) -> str:
    """Nettoie les préfixes internes (`shard_06:...`, `prémisse de l'énoncé`) pour la prose."""
    e = (exp or "").strip()
    if not e or e.startswith("shard_") or re.match(r"^[a-z0-9_]+:[a-z0-9_ ]+\s+(?:cause|implique)\b", e, re.I):
        return ""
    if e.lower() in ("prémisse de l'énoncé", "premisse de l'enonce"):
        return ""
    return e.rstrip(".")


def _join_fr(items: Sequence[str]) -> str:
    lst = [x.strip() for x in items if x and x.strip()]
    if not lst:
        return ""
    if len(lst) == 1:
        return lst[0]
    if len(lst) == 2:
        return f"{lst[0]} et {lst[1]}"
    return ", ".join(lst[:-1]) + f" et {lst[-1]}"


def _phrase_cap(s: str) -> str:
    s = (s or "").strip()
    if not s:
        return ""
    return s[0].upper() + s[1:]


# ==============================================================================
# 1. PROSE POUR L'ESPACE DE TRAVAIL DE LIAISON DYNAMIQUE (EWLD)
# ==============================================================================

def rediger_diagnostic_prose(
    symptome: str,
    pos_obs: Sequence[str],
    eliminees: Sequence[Tuple[str, str]],
    retenues: Sequence[Tuple[str, str]],
) -> str:
    """Rédige un diagnostic causal par élimination en vraie prose naturelle."""
    sym_h = humaniser_terme(symptome)
    intacts = [humaniser_terme(p) for p in pos_obs]
    paras: List[str] = []

    if eliminees:
        intro = (
            f"Puisque {_join_fr(intacts)} fonctionnent encore malgré le problème sur {sym_h}, "
            if intacts
            else f"D'après ce qui reste fonctionnel autour de {sym_h}, "
        )
        el_parts = []
        for c, r in eliminees[:3]:
            r_clean = re.sub(r"^ÉLIMINÉE\s+car\s+«[^»]+»\s+fonctionne\s+encore\s*[—–-]\s*", "", r).strip().rstrip(".")
            if r_clean:
                el_parts.append(f"{humaniser_terme(c)} ({r_clean[0].lower() + r_clean[1:]})")
            else:
                el_parts.append(humaniser_terme(c))
        paras.append(intro + f"on peut d'abord écarter {_join_fr(el_parts)}.")

    if retenues:
        if len(retenues) == 1:
            c, r = retenues[0]
            r_c = _clean_expl(r)
            tail = f" : {r_c[0].lower() + r_c[1:]}." if r_c else "."
            paras.append(f"La piste la plus crédible à vérifier en priorité est {humaniser_terme(c)}{tail}")
        else:
            pistes = []
            for c, r in retenues[:3]:
                r_c = _clean_expl(r)
                if r_c:
                    pistes.append(f"{humaniser_terme(c)} ({r_c[0].lower() + r_c[1:]})")
                else:
                    pistes.append(humaniser_terme(c))
            prefix = "Les pistes les plus crédibles à vérifier d'abord sont donc " if eliminees else f"Pour un problème sur {sym_h}, les causes les plus probables à vérifier sont "
            paras.append(prefix + _join_fr(pistes) + ".")
    elif eliminees:
        paras.append("Les informations actuelles suffisent pour écarter cette cause, mais il manque encore un indice supplémentaire pour trancher quelle autre cause reste responsable.")

    return "\n\n".join(paras)


def rediger_pont_prose(
    concept_a: str,
    concept_b: str,
    steps: Sequence[Tuple[str, str, str, str]],
) -> str:
    """Rédige un chaînage multi-sauts (fiches 1M ou graphe causal) en prose fluide."""
    a_h = humaniser_terme(concept_a)
    b_h = humaniser_terme(concept_b)
    n = len(steps)
    etapes_mot = "une étape directe" if n == 1 else (f"{n} étapes")
    marqueurs = ["D'abord,", "Ensuite,", "Puis,", "Enfin,"]

    phrases = [f"On peut relier {a_h} à {b_h} en {etapes_mot} :"]
    for i, (s, r, o, exp) in enumerate(steps):
        s_h = humaniser_terme(s)
        o_h = humaniser_terme(o)
        r_key = norm_ascii(r).replace(" ", "_")
        verbe = _VERBES_RELATION.get(r_key, "est lié à")
        e_clean = _clean_expl(exp)
        m = marqueurs[min(i, len(marqueurs) - 1)] if n > 1 else ""
        if i == n - 1 and n > 2:
            m = "Enfin,"
        corps = f"{s_h} {verbe} {o_h}"
        if e_clean and e_clean.lower() not in corps.lower():
            corps += f" ({e_clean[0].lower() + e_clean[1:]})"
        phrases.append(f"{m} {corps}.".strip() if m else _phrase_cap(corps) + ".")

    return " ".join(phrases)


def rediger_pont_5m_prose(
    concept_a: str,
    concept_b: str,
    mode_pont: str,
    ponts: Sequence[Tuple[str, str, str]],
    pivot: Optional[str] = None,
) -> str:
    """Rédige un pont conceptuel vérifié issu des 5M de fiches (intersection directe, citation croisée ou pivot 2 sauts) en prose naturelle."""
    a_h = humaniser_terme(concept_a)
    b_h = humaniser_terme(concept_b)
    if not ponts:
        return f"Je n'ai pas encore de pont direct vérifié entre {a_h} et {b_h}."

    if mode_pont == "PIVOT_2_SAUTS" and pivot:
        piv_h = humaniser_terme(pivot)
        phrases = [f"On peut relier {a_h} à {b_h} en deux étapes via le pivot {piv_h} :"]
        for title, extrait, _tier in ponts[:2]:
            ex = (extrait or "").strip().rstrip(".")
            if ex:
                phrases.append(f"Du côté de « {title} », {ex[0].lower() + ex[1:] if len(ex) > 1 and not ex[:2].isupper() else ex}.")
        return " ".join(phrases)

    if mode_pont == "CITATION_DIRECTE":
        title, extrait, _tier = ponts[0]
        ex = (extrait or "").strip().rstrip(".")
        return f"Le lien direct entre {a_h} et {b_h} apparaît dans « {title} » : {ex}."

    # INTERSECTION_5M (1 ou 2 fiches ponts directes qui relient explicitement A et B)
    t1, ex1, _tier1 = ponts[0]
    ex1_c = (ex1 or "").strip().rstrip(".")
    if norm_ascii(ex1_c) == norm_ascii(t1):
        phrases = [f"Le lien entre {a_h} et {b_h} passe directement par {t1}."]
    else:
        phrases = [f"Le lien entre {a_h} et {b_h} passe directement par « {t1} » : {ex1_c}."]
    if len(ponts) >= 2:
        t2, ex2, _tier2 = ponts[1]
        ex2_c = (ex2 or "").strip().rstrip(".")
        if ex2_c and norm_ascii(t2) != norm_ascii(t1) and norm_ascii(ex2_c) != norm_ascii(t2):
            phrases.append(f"Ce pont est aussi éclairé par « {t2} » : {ex2_c}.")
    return " ".join(phrases)


def rediger_cascade_prose(
    cible: str,
    signe_init: int,
    impacts: Sequence[Tuple[int, str, int, List[str]]],
    boucles: Sequence[str],
    lois_generiques: Sequence[str],
) -> str:
    """Rédige une simulation hypothétique en cascade en prose claire (en écartant le bruit ConceptNet)."""
    c_h = humaniser_terme(cible)
    action = "augmente" if signe_init > 0 else "diminue ou s'arrête"

    propres = [
        (d, n, sg, p) for (d, n, sg, p) in impacts
        if norm_ascii(n) not in _NOISY_CASCADE_NODES and len(n.strip()) >= 3
    ]
    if not propres:
        propres = list(impacts[:4])

    directs = [humaniser_terme(n) for d, n, _sg, _p in propres if d == 1][:4]
    ricochets = [(humaniser_terme(n), [humaniser_terme(x) for x in p]) for d, n, _sg, p in propres if d >= 2][:2]

    phrases: List[str] = []
    if directs:
        phrases.append(
            f"Si {c_h} {action}, cela entraîne directement des effets sur {_join_fr(directs)}."
        )
    if ricochets:
        ric_s = []
        for eff, chemin in ricochets:
            ric_s.append(f"{eff} (en passant par {chemin[-2]})" if len(chemin) >= 2 else eff)
        phrases.append(f"Par ricochet à l'étape suivante, cela peut aussi toucher {_join_fr(ric_s)}.")
    if boucles:
        phrases.append(f"Point d'attention : une boucle dynamique apparaît dans ce mécanisme ({boucles[0]}).")
    if not phrases:
        phrases.append(f"Si {c_h} {action}, aucun effet en chaîne assez solide ne ressort de ma mémoire locale pour l'instant.")

    return " ".join(phrases)


def rediger_intervention_prose(
    cible: str,
    bloquer: bool,
    leviers: Sequence[Tuple[str, str, bool, Optional[str]]],
) -> str:
    """`leviers` : liste de `(nom_levier, explication, est_remede_actif, effet_secondaire_ou_None)`."""
    c_h = humaniser_terme(cible)
    but = f"empêcher ou limiter {c_h}" if bloquer else f"favoriser {c_h}"
    if not leviers:
        return f"Je n'ai pas encore assez de maillons causaux solides en mémoire pour proposer un levier fiable afin de {but}."

    morceaux: List[str] = []
    for lev, exp, est_actif, collat in leviers:
        if norm_ascii(lev) in _NOISY_CASCADE_NODES:
            continue
        l_h = humaniser_terme(lev)
        e_c = _clean_expl(exp)
        verbe = "appliquer" if est_actif else ("réduire ou couper" if bloquer else "renforcer")
        seg = f"{verbe} {l_h}"
        if e_c and "(" not in l_h:
            seg += f" ({e_c[0].lower() + e_c[1:]})"
        if collat and norm_ascii(collat) not in _NOISY_CASCADE_NODES:
            seg += f", tout en surveillant son effet sur {humaniser_terme(collat)}"
        morceaux.append(seg)
        if len(morceaux) >= 3:
            break
    if not morceaux:
        return f"Je n'ai pas encore assez de maillons causaux solides en mémoire pour proposer un levier fiable afin de {but}."

    if len(morceaux) == 1:
        return f"Pour {but}, le levier le plus direct consiste à {morceaux[0]}."
    return f"Pour {but}, les meilleurs leviers en amont consistent d'abord à {morceaux[0]}, ou encore à {_join_fr(morceaux[1:])}."


def rediger_causes_ou_effets_prose(cible: str, direction: str, items: Sequence[Tuple[str, str, str]]) -> str:
    """Rédige les causes (`backward`) ou effets (`forward`) directs en prose fluide."""
    c_h = humaniser_terme(cible)
    propres: List[str] = []
    seen = set()
    for _rel, node, exp in items:
        if norm_ascii(node) in _NOISY_CASCADE_NODES:
            continue
        nh = humaniser_terme(node)
        if nh in seen:
            continue
        seen.add(nh)
        ec = _clean_expl(exp)
        propres.append(f"{nh} ({ec[0].lower() + ec[1:]})" if ec else nh)
        if len(propres) >= 4:
            break
    if not propres:
        return f"Je n'ai pas trouvé de lien causal suffisamment solide autour de {c_h} dans ma mémoire locale."
    if direction == "forward":
        return f"D'après mes liens causaux locaux, {c_h} entraîne ou favorise principalement {_join_fr(propres)}."
    return f"D'après mes liens causaux locaux, {c_h} a principalement pour causes {_join_fr(propres)}."


# ==============================================================================
# 2. PROSE POUR LE CALCUL SYMBOLIQUE & LA LOGIQUE FORMELLE
# ==============================================================================

def rediger_equation_prose(lhs: Any, rhs: Any, var: Any, sols: Any) -> str:
    if isinstance(sols, list) and len(sols) == 1:
        return f"En résolvant l'équation {lhs} = {rhs}, on trouve directement {var} = {sols[0]}."
    return f"En résolvant l'équation {lhs} = {rhs}, les solutions pour {var} sont {sols}."


def rediger_derivee_prose(expr: Any, deriv: Any) -> str:
    return f"La dérivée de {expr} par rapport à x est {deriv}."


def rediger_factorisation_prose(n_val: int, fac_str: str) -> str:
    return f"La décomposition en facteurs premiers de {n_val} donne {fac_str}."


def rediger_logique_prose(prems_txt: str, conc_txt: str, valide: bool, contre_ex: Any = None) -> str:
    if valide:
        return (
            f"Cette déduction est logiquement valide : à partir de {prems_txt}, "
            f"la conclusion {conc_txt} reste vraie dans tous les cas possibles de la table de vérité."
        )
    return (
        f"Cette déduction n'est pas valide : les prémisses {prems_txt} peuvent être vraies "
        f"alors que {conc_txt} est fausse, par exemple avec {contre_ex}."
    )


def rediger_table_verite_prose(formule: str, classe: str) -> str:
    desc = {
        "TAUTOLOGY": "une tautologie (elle est vraie dans absolument tous les cas possibles)",
        "CONTRADICTION": "une contradiction (elle est fausse dans tous les cas possibles)",
        "CONTINGENT": "une formule contingente (elle est vraie dans certains cas et fausse dans d'autres)",
    }.get(classe, classe)
    return f"D'après sa table de vérité complète, la formule {formule} est {desc}."


# ==============================================================================
# 3. PROSE POUR L'ANALYSE DE DISCOURS ISA V3 (M4 VÉRIFICATION & M5 AUDIT N5)
# ==============================================================================

def rediger_verdict_m4_prose(res: Any, prefix_memoire: bool = False) -> str:
    """Rédige un verdict M4 (`ResultatPlanDAG`) en vraie réponse humaine claire."""
    st = getattr(res, "statut", "")
    rep = (getattr(res, "reponse", "") or "").strip()
    src = getattr(res, "source_encapsulee", None)
    manq = getattr(res, "maillon_manquant", None)

    if st == "INDETERMINE":
        # Nettoyer le préfixe technique "INDETERMINE : Karttunen : ..."
        if src:
            return (
                f"On ne peut pas trancher à partir de ce texte : la position rapportée est uniquement celle de {src} "
                f"(ce n'est pas un fait établi), et même en niant un empêchement cela ne prouve pas que l'action ait effectivement eu lieu."
            )
        clean = re.sub(r"^INDETERMINE\s*:\s*(?:Karttunen\s*:\s*)?", "", rep).strip()
        return f"On ne peut pas trancher à partir du texte : {clean}"

    if st == "VRAI_DANS_SOURCE_UNIQUEMENT":
        return (
            f"D'après {src or 'la source citée'}, c'était vrai avant et ça le reste encore — "
            f"mais attention, le texte l'attribue uniquement à cette source sans l'établir comme un fait indépendant."
        )

    if st == "MAILLON_MANQUANT":
        return f"Je ne peux pas répondre sans inventer : il manque une information précise dans le texte ou mes faits ({manq or rep})."

    if st == "NON_MENTIONNE":
        return "Le texte n'apporte pas assez d'éléments pour confirmer ou infirmer ce point précis — je préfère ne pas deviner."

    if st == "HYPOTHESE_GRAPHE":
        return f"C'est seulement une piste probable (pas une certitude établie), car un des maillons repose sur une hypothèse non vérifiée : {rep}"

    if st == "VERIF_REFUTE":
        if "irréel du passé" in rep.lower():
            m_cl = re.search(r"\[«\s*(.+?)\s*»\]", rep)
            ext = f" (« {m_cl.group(1)} »)" if m_cl else ""
            return f"Non, ce n'est pas arrivé : le texte emploie un irréel du passé{ext}, ce qui indique précisément que le fait ne s'est pas produit."
        if "NEGATION_PARTIELLE" in rep:
            m_cl = re.search(r"«\s*(.+?)\s*»", rep)
            cit_np = f"« {m_cl.group(1)} »" if m_cl else "cet énoncé"
            if "jamais qu'aucun" in rep:
                return (
                    f"Non, cela ne veut pas dire qu'aucun ne l'a fait : {cit_np} est une négation partielle "
                    f"— cela indique seulement qu'une partie ne l'a pas fait, ce qui laisse place au fait que d'autres l'aient fait."
                )
            return f"Non : {cit_np} est une négation partielle qui contredit une affirmation totale (« tous »)."
        # Nettoyer les préfixes de debug type "Non (réfuté par INTERDIRE vs PERMETTRE) :"
        m_q = re.search(r"«\s*(.+?)\s*»", rep)
        cit = f"Le texte indique au contraire : « {m_q.group(1)} »." if m_q else ""
        if "CESSER" in rep:
            return f"Non, cet état est révolu. {cit}".strip()
        if "INTERDIRE" in rep:
            return f"Non, c'est interdit d'après le passage. {cit}".strip()
        if "VALEUR_EXCLUSIVE" in rep:
            return f"Non, la valeur ne correspond pas à ce que dit le passage. {cit}".strip()
        if cit:
            return f"Non, le texte dit le contraire. {cit}"
        return rep

    if st == "VERIF_CONFIRME":
        m_q = re.search(r"«\s*(.+?)\s*»", rep)
        if m_q:
            return f"Oui, c'est confirmé par le passage : « {m_q.group(1)} »."
        return rep

    return rep


def rediger_audit_m5_prose(aud: Any) -> str:
    """Rédige l'audit méthodologique Niveau 5 (`AuditMethodologique`) en vraie prose critique fluide."""
    paras: List[str] = []

    # 1. Structure globale (texte long multi-paragraphes OU strates épistémiques + sources)
    strates = getattr(aud, "strates_par_phrase", []) or []
    plan_p = getattr(aud, "plan_paragraphes", []) or []
    sources = getattr(aud, "sources_citees", []) or []

    lbl_role = {
        "CONSTAT_OBS": "des constats",
        "DEFINITION_DEF": "des définitions",
        "MECANISME_MEC": "un mécanisme explicatif",
        "PROJECTION_EXT": "une projection",
        "PRESCRIPTION_NORM": "une prescription",
    }
    lbl_st = {"OBS": "observation", "DEF": "définition", "MEC": "mécanisme", "EXT": "extrapolation", "NORM": "prescription"}

    intro_bits: List[str] = []
    if plan_p:
        fil = " → ".join(lbl_role.get(p["role"], p["role"]) for p in plan_p)
        intro_bits.append(f"Ce texte s'articule en {len(plan_p)} paragraphes qui passent successivement par {fil}.")
    elif strates:
        st_names = [s["strate"] for s in strates]
        nb_obs = st_names.count("OBS")
        nb_norm = st_names.count("NORM")
        if nb_obs and nb_norm:
            intro_bits.append(
                f"Dans ce texte, on part d'abord d'énoncés présentés comme des observations ({nb_obs} phrase{'s' if nb_obs > 1 else ''}) "
                f"avant de basculer vers une prescription ou un jugement de valeur ({nb_norm} phrase{'s' if nb_norm > 1 else ''})."
            )
        else:
            res_st = ", ".join(f"{s['idx']} ({lbl_st.get(s['strate'], s['strate'])})" for s in strates[:4])
            intro_bits.append(f"Sur le plan des niveaux d'affirmation, le passage repose sur {res_st}.")

    neg_p = getattr(aud, "negations_partielles", []) or []
    if neg_p:
        intro_bits.append(
            f"Attention aussi à la nuance de quantité dans « {neg_p[0].get('clause', '')} » : "
            f"dire que tous ne l'ont pas fait signifie seulement qu'au moins une partie ne l'a pas fait, jamais qu'aucun ne l'a fait."
        )

    if sources:
        src_parts = []
        for sc in sources:
            est_plur = bool(re.match(r"^(?:les|des|ces|plusieurs)\b", sc["source"].strip(), re.I))
            if "JUGE_ET_PARTIE" in sc.get("statut", ""):
                txt_jp = "qui sont ici juges et parties en évaluant leur propre mesure" if est_plur else "qui est ici juge et partie en évaluant sa propre mesure"
                src_parts.append(f"{sc['source']} ({txt_jp})")
            else:
                txt_ext = "rapportées comme source citée, pas comme fait indépendant" if est_plur else "rapporté comme source citée, pas comme fait indépendant"
                src_parts.append(f"{sc['source']} ({txt_ext})")
        intro_bits.append(f"Côté attribution, le texte s'appuie sur {_join_fr(src_parts)}.")

    if intro_bits:
        paras.append(" ".join(intro_bits))

    # 2. Sauts logiques fragiles (en français clair, sans codes MAJUSCULES)
    sauts = getattr(aud, "sauts_illegaux", []) or []
    if sauts:
        desc_sauts = []
        for s in sauts:
            if s.code == "POST_HOC_CORRELATION_CAUSALITE":
                desc_sauts.append(f"il confond une évolution survenue « {s.extrait} » avec une preuve de cause sans groupe témoin")
            elif s.code == "GUILLOTINE_DE_HUME":
                desc_sauts.append("il glisse d'observations partielles vers une obligation (« il faut / il devient donc urgent ») sans déclarer ses valeurs ni peser les coûts")
            elif s.code == "GLISSEMENT_PERIMETRE_OBS_VERS_GENERAL":
                ext_clean = re.sub(r"\bOBS\(([^)]+)\)\s*→\s*NORM\(([^)]+)\)", r"de « \1 » vers « \2 »", s.extrait)
                desc_sauts.append(f"il extrapole abusivement d'un cadre étroit vers un public beaucoup plus large ({ext_clean})")
            elif s.code == "DEF_NORM_MAQUILLEE_EN_OBS":
                desc_sauts.append(f"il présente un choix discutable (« {s.extrait} ») comme s'il s'agissait d'un fait objectif")
            else:
                desc_sauts.append(s.explication.rstrip("."))
        paras.append(
            f"Sur le fond, le raisonnement fait {len(desc_sauts)} saut{'s' if len(desc_sauts) > 1 else ''} logique{'s' if len(desc_sauts) > 1 else ''} fragile{'s' if len(desc_sauts) > 1 else ''} : "
            + " ; ".join(desc_sauts) + "."
        )

    # 3. Angles morts & procédés rhétoriques
    angles = getattr(aud, "angles_morts", []) or []
    if angles:
        desc_ang = []
        for a in angles:
            if a.code == "DENOMINATEUR_MANQUANT":
                desc_ang.append(f"un chiffre sans base ni taille d'échantillon (« {a.extrait} »)")
            elif a.code == "BIAIS_SURVIE_SELECTION":
                desc_ang.append(f"un biais de survie ou de sélection (« {a.extrait} ») qui laisse de côté les abandons ou les non-volontaires")
            elif a.code == "SOURCE_JUGE_ET_PARTIE":
                desc_ang.append("une auto-évaluation par l'acteur qui applique lui-même la règle, sans mesure indépendante")
            elif a.code == "GLISSEMENT_VARIABLE_MECANISME":
                desc_ang.append(f"un glissement de sujet qui mélange deux variables différentes ({a.extrait})")
            elif a.code == "VARIABLE_FIGEE":
                desc_ang.append(f"une option présentée comme figée et sans alternative (« {a.extrait} »)")
            elif a.code == "ASYMETRIE_AGENTIVITE":
                desc_ang.append(f"un effacement du responsable réel (« {a.extrait} » — on ne dit pas qui décide ni qui paie)")
            elif a.code == "FENETRE_TEMPORELLE_TRONQUEE":
                desc_ang.append("une fenêtre de temps coupée sans montrer la tendance d'avant")
            elif a.code == "CRITERE_NON_FALSIFIABLE":
                desc_ang.append(f"un objectif trop absolu pour être vérifié ou réfuté (« {a.extrait} »)")
            elif a.code == "FAUX_DILEMME_POLARISATION":
                desc_ang.append(f"un faux dilemme qui enferme le débat dans deux extrêmes (« {a.extrait} »)")
            elif a.code == "APPEL_PEUR_CATASTROPHISME":
                desc_ang.append(f"un appel à la peur non chiffré (« {a.extrait} »)")
            elif a.code == "CADRAGE_EMOTIONNEL_CHARGE":
                desc_ang.append(f"un vocabulaire chargé émotionnellement ({a.extrait}) qui oriente le jugement")
            elif a.code == "AUTORITE_VAGUE_ANONYME":
                desc_ang.append(f"un appel à des études ou experts anonymes (« {a.extrait} ») sans référence vérifiable")
            else:
                desc_ang.append(a.explication.rstrip("."))
        paras.append(
            "Plusieurs angles morts manquent aussi à l'appel : " + " ; ".join(desc_ang) + "."
        )

    # 4. Contre-exemples minimaux (comment tester la thèse)
    ces = getattr(aud, "contre_exemples_minimaux", []) or []
    if ces:
        ce_clean = [re.sub(r"^Contre-exemple\s+minimal\s+OBS\s*(?:\([^)]+\))?\s*:\s*", "", c).strip().rstrip(".") for c in ces[:2]]
        paras.append(
            "Pour mettre sérieusement cette thèse à l'épreuve, il suffirait de vérifier les faits suivants : "
            + " ; ou encore ".join(ce_clean) + "."
        )

    return "\n\n".join(paras)


# ==============================================================================
# 4. PROSE POUR LES FICHES 2D DU SUBSTRAT 1M (OR / SEUIL, RÉFUTATIONS M-, CROISEMENTS)
# ==============================================================================

_NOISY_HORIZ_PAT = re.compile(
    r"(?:HAL|DOAJ|arXiv|PubMed|Wiki|WIKIMEDIA|Wiktionnaire|OpenAlex|Crossref|Gutenberg|MIT\s+OCW|"
    r"Encyclop[ée]die\s+Wikip|Cath[ée]drale|recherche\s+francophone|https?://|doi:|cartouche|fiche)|"
    r"^(?:souvent|parfois|toujours|g[eé]n[eé]ralement)$",
    re.IGNORECASE,
)

_NOISY_IND_PAT = re.compile(
    r"(?:https?://|www\.|doi:|WIKIMEDIA_[A-Z0-9_]+|HAL\s+Sciences|Wikip[ée]dia\s+(?:FR|EN)|"
    r"Wikipedia\s+(?:EN|FR)|DOAJ\b|arXiv\b|PubMed\b|OpenAlex\b|Crossref\b|Wiktionnaire\b|"
    r"Project\s+Gutenberg|MIT\s+OpenCourseWare|Creative\s+Commons|CC\s+BY)",
    re.IGNORECASE,
)


def _clean_segment_fiche(s: str) -> str:
    txt = (s or "").strip()
    txt = re.sub(r"^(?:dimensions|d[eé]terminants|indicateurs)\s*=\s*", "", txt, flags=re.I).strip()
    # Retirer les balises de corpus/shards brutes qui traînent dans certains extraits importés
    txt = re.sub(r"\s*\((?:WIKIMEDIA_[A-Z0-9_]+|HAL|DOAJ|arXiv|PubMed|OpenAlex|Wikip[ée]dia\s+(?:FR|EN))\)", "", txt, flags=re.I)
    txt = re.sub(r"\s*·\s*https?://\S+", "", txt)
    txt = re.sub(r"\s+https?://\S+", "", txt)
    return txt.strip().rstrip(" .;:")


def _est_phrase_complete(s: str) -> bool:
    low = norm_ascii(s)
    return bool(re.match(
        r"^(?:le |la |les |l'|un |une |des |ce |cet |cette |il |elle |ils |elles |on |dans |en |lors|quand|si |au |aux |pour |selon |tout |toute |chaque |aucun|deux |trois |premier |deuxieme )",
        low,
    ))


def _formater_definition_fiche(concept: str, dim_txt: str) -> str:
    c = (concept or "").strip()
    d = _clean_segment_fiche(dim_txt)
    if not d:
        return f"{c}."
    # Si la dimension commence déjà par le nom du concept ou forme une phrase complète autonome
    if norm_ascii(d).startswith(norm_ascii(c)[:12]) or _est_phrase_complete(d):
        return f"{_phrase_cap(d)}."
    # Sinon, rattacher naturellement au nom du concept
    if re.match(r"^(?:est |sont |d[eé]signe|consiste|repr[eé]sente|correspond|permet|provoque)", d, re.I):
        return f"{c} {d[0].lower() + d[1:]}."
    # Groupe nominal descriptif ("processus bioénergétique par lequel...", "distorsion statistique...")
    if re.match(r"^(?:un |une |des |le |la |les |l')", d, re.I):
        return f"{c} désigne {d[0].lower() + d[1:]}."
    return f"{c} : {d[0].lower() + d[1:]}."


def rediger_fiche_2d_prose(fiche: Any) -> str:
    """Transforme une `FicheConcept2D` (OR ou SEUIL) en vraie prose naturelle sans `dimensions=` ni `--[`."""
    concept = str(getattr(fiche, "concept", "") or "").strip()
    vert = getattr(fiche, "vertical", None)
    dims = [_clean_segment_fiche(x) for x in (getattr(vert, "dimensions", None) or []) if _clean_segment_fiche(x)]
    dets = [_clean_segment_fiche(x) for x in (getattr(vert, "determinants", None) or []) if _clean_segment_fiche(x)]
    inds = [_clean_segment_fiche(x) for x in (getattr(vert, "indicateurs", None) or []) if _clean_segment_fiche(x)]

    phrases: List[str] = []
    if dims:
        phrases.append(_formater_definition_fiche(concept, dims[0]))
    elif dets:
        phrases.append(_formater_definition_fiche(concept, dets[0]))
        dets = dets[1:]
    elif inds:
        phrases.append(_formater_definition_fiche(concept, inds[0]))
        inds = inds[1:]
    else:
        phrases.append(f"{concept}.")

    if dets:
        d0 = dets[0]
        if norm_ascii(d0) not in norm_ascii(phrases[0]):
            if _est_phrase_complete(d0):
                phrases.append(f"{_phrase_cap(d0)}.")
            else:
                phrases.append(f"Plus concrètement, cela repose sur {d0[0].lower() + d0[1:]}.")

    if inds:
        # Filtrer les simples balises de provenance (HAL, Wikipédia FR, URLs...) pour ne garder que de vrais repères concrets
        inds_utiles = [x for x in inds if not _NOISY_IND_PAT.search(x) and len(x) >= 12]
        if inds_utiles:
            i0 = inds_utiles[0]
            blob = norm_ascii(" ".join(phrases))
            if norm_ascii(i0) not in blob:
                if _est_phrase_complete(i0) or re.match(
                    r"^(?:toujours|jamais|ne\s+jamais|v[eé]rifier|exiger|demander|distinguer|convertir|[eé]viter|tester|comparer|appliquer|rep[eé]rer|formuler|mesurer|remplacer|d[eé]plier|s[eé]parer|ramener|r[eé]sumer|tracer)\b",
                    i0,
                    re.I,
                ):
                    phrases.append(f"En pratique : {i0[0].lower() + i0[1:]}.")
                else:
                    phrases.append(f"En pratique, on le repère notamment par {i0[0].lower() + i0[1:]}.")

    # Ajouter au plus 1 lien horizontal réellement conceptuel (jamais un nom de corpus/Wikipédia/shard)
    horiz = getattr(fiche, "horizontal", None) or []
    for lh in horiz:
        cib = str(getattr(lh, "cible", "") or "").strip()
        rel = norm_ascii(str(getattr(lh, "relation", "IMPLIQUE") or "IMPLIQUE")).replace(" ", "_")
        det = _clean_segment_fiche(str(getattr(lh, "detail", "") or ""))
        if not cib or _NOISY_HORIZ_PAT.search(cib) or (det and _NOISY_HORIZ_PAT.search(det)):
            continue
        if det and norm_ascii(det) not in norm_ascii(" ".join(phrases)):
            phrases.append(f"Cela rejoint directement {humaniser_terme(cib)} : {det[0].lower() + det[1:]}.")
        else:
            verbe = _VERBES_RELATION.get(rel, "est directement lié à")
            phrases.append(f"Cela {verbe} {humaniser_terme(cib)}.")
        break

    return " ".join(phrases)


def rediger_refutation_mneg_prose(fiche: Any, brule_declenche: str) -> str:
    """Transforme une réfutation M- en prose claire et directe (jamais `dimensions=...`)."""
    brule = _clean_segment_fiche(brule_declenche)
    # Reformuler proprement "croire que X" -> "c'est une idée reçue de croire que X"
    if re.match(r"^croire\s+que\b", brule, re.I):
        brule_p = f"Non, c'est faux : on tombe souvent dans le piège de {brule[0].lower() + brule[1:]}."
    elif brule:
        brule_p = f"Non, c'est faux de croire que {brule[0].lower() + brule[1:]}."
    else:
        brule_p = "Non, c'est faux."

    vert = getattr(fiche, "vertical", None)
    dims = [_clean_segment_fiche(x) for x in (getattr(vert, "dimensions", None) or []) if _clean_segment_fiche(x)]
    dets = [_clean_segment_fiche(x) for x in (getattr(vert, "determinants", None) or []) if _clean_segment_fiche(x)]

    suite: List[str] = [brule_p]
    if dims:
        d0 = dims[0]
        suite.append(f"En réalité, {d0[0].lower() + d0[1:]}.")
    if dets:
        dt0 = dets[0]
        if not dims or norm_ascii(dt0) not in norm_ascii(dims[0]):
            suite.append(f"{_phrase_cap(dt0)}.")
    return " ".join(suite)


def rediger_croisement_prose(fa: Any, fb: Any) -> str:
    """Transforme une comparaison entre deux fiches 2D en prose naturelle."""
    ca = str(getattr(fa, "concept", "") or "").strip()
    cb = str(getattr(fb, "concept", "") or "").strip()

    def _courte_desc(f: Any) -> str:
        vert = getattr(f, "vertical", None)
        dims = [_clean_segment_fiche(x) for x in (getattr(vert, "dimensions", None) or []) if _clean_segment_fiche(x)]
        dets = [_clean_segment_fiche(x) for x in (getattr(vert, "determinants", None) or []) if _clean_segment_fiche(x)]
        base = dims[0] if dims else (dets[0] if dets else "")
        extra = dets[0] if (dims and dets and norm_ascii(dets[0]) != norm_ascii(dims[0])) else ""
        if base and extra:
            return f"{base[0].lower() + base[1:]} ({extra[0].lower() + extra[1:]})"
        return base[0].lower() + base[1:] if base else "un concept distinct"

    return (
        f"Voici ce qui distingue {ca} de {cb} : d'un côté, {ca} correspond à {_courte_desc(fa)}. "
        f"De l'autre côté, {cb} correspond à {_courte_desc(fb)}."
    )


# ==============================================================================
# 5. FILTRE FINAL D'HYGIÈNE PROSE NATURELLE (ZÉRO JARGON « FICHES / MMAP / SHARD »)
# ==============================================================================

_RE_QUESTION_TECH_EXPLICITE = re.compile(
    r"\b(?:fiche|fiches|mmap|shard|substrat|skills?|comp[ée]tences\s+veralume|"
    r"[ée]valuateur|double\s+stric|cycle\s+de\s+sommeil|variables?\s+internes?|cpc|"
    r"combien\s+de\s+(?:connaissances|fiches|cartouches)|organes?\s+actifs?)\b",
    re.I,
)


def epurer_prose_naturelle(texte: str, question: str = "", organe_source: str = "") -> str:
    """Garantit qu'Alix utilise ses fiches en silence pour parler en prose naturelle (sans jargon interne).

    Si l'utilisateur pose explicitement une question technique sur l'architecture (ex. « combien de fiches »,
    « quels skills », « bilan de ton évaluateur »), la réponse technique est laissée intacte.
    """
    out = (texte or "").strip()
    if not out:
        return out
    org_u = (organe_source or "").upper()
    if _RE_QUESTION_TECH_EXPLICITE.search(question or "") or any(
        k in org_u for k in ("REGISTRE_SKILLS", "EVALUATEUR", "SOMMEIL", "ACTION_PC", "AGENTIF", "COMPETENCE_OPERATIONNELLE")
    ):
        return out

    # 1. Couper toute phrase parasite de source corpus/encyclopédie ("Ce sujet est directement lié à « Encyclopédie Wikipédia FR »...")
    out = re.sub(
        r"\s*(?:Ce\s+sujet\s+est\s+directement\s+li[ée]\s+[àa]|Cela\s+rejoint\s+directement)\s+«?\s*(?:Encyclop[ée]die\s+Wikip[ée]dia|Wikip[ée]dia\s+(?:FR|EN)|Wiktionnaire|HAL\s+Sciences)[^.\n]*\.?",
        "",
        out,
        flags=re.I,
    )
    out = re.sub(
        r"\s*En\s+pratique,\s+on\s+le\s+rep[èe]re\s+notamment\s+par\s+(?:h?AL\s+Sciences|Wikip[ée]dia|Wikipedia|DOAJ|arXiv|PubMed|OpenAlex|Crossref)[^.\n]*\.?",
        "",
        out,
        flags=re.I,
    )
    out = re.sub(r"\s*\((?:WIKIMEDIA_[A-Z0-9_]+|HAL|DOAJ|arXiv|PubMed|OpenAlex)\)", "", out, flags=re.I)
    out = re.sub(
        r"\s*(?:Selon|D'apr[èe]s|Source\s*:)\s+(?:l['’])?(?:encyclop[ée]die\s+)?Wikip[ée]dia[^.\n]*\.?",
        "",
        out,
        flags=re.I,
    )
    out = re.sub(r"\s*\[(?:Wikip[ée]dia|Wikipedia|citation needed)[^\]]*\]", "", out, flags=re.I)

    # 2. Remplacer les auto-références techniques résiduelles par un français humain naturel
    remplacements = [
        (r"\b(?:dans\s+|de\s+|à\s+travers\s+)?mes\s+[\d\s\u00a0.,]+(?:millions?\s+de\s+)?fiches(?:\s+(?:locales?|encyclop[ée]diques?))?(?:\s+`?\.mmap`?)?", "mes connaissances"),
        (r"\b(?:de\s+|à\s+)ma\s+biblioth[èe]que\s+(?:encyclop[ée]dique\s+)?\([\d\s\u00a0.,]+fiches[^)]*\)", "mes connaissances générales"),
        (r"\bm[ée]moire\s+`?\.mmap`?", "mémoire"),
        (r"\bfiches?\s+`?\.mmap`?", "connaissances"),
        (r"\ben\s+m[ée]moire\s+M-", "dans les idées reçues"),
        (r"\bdans\s+mon\s+graphe\s+2D", "dans ce que je relie"),
        (r"\bfiches?\s+(?:OR|SEUIL|2D|encyclop[ée]diques?|locales?)", "connaissances"),
        (r"\b(?:une|la|ma|cette)\s+fiche\b", "ce savoir"),
        (r"\bdes\s+fiches\b", "des connaissances"),
        (r"\b(?:d'|de\s+)une\s+fiche\b", "de connaissances"),
        (r"\b(?:le|du)\s+substrat(?:\s+2D)?\b", "ma mémoire"),
    ]
    for pat, repl in remplacements:
        out = re.sub(pat, repl, out, flags=re.I)

    # Nettoyer les doubles espaces / espaces avant virgule et point (préserve l'espace FR avant ? ! : ;)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\s+([.,])", r"\1", out)
    return out.strip()
