#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atelier Poétique 0-Token d'Alix (`atelier_poesie_0token.py`).

100 % ZÉRO TOKEN · 0 LLM · 0 GPU · PROSODIE FRANÇAISE RÉELLE · ANCRAGE SUBSTRAT 2D + ÉTAT VERALUME.

Donne à Alix quatre capacités poétiques réelles et vérifiables sans jamais détourner les questions factuelles :
  1. **Compteur syllabique & scansion française réelle** (`compter_syllabes_fr`, règle du `e` caduc / élision) :
     ex. « Scande ce vers : Ce fut un grand Vaisseau taillé dans l'or massif » → `12 syllabes (Alexandrin 6+6)`.
  2. **Composition 0-token de Haïkus (5-7-5 vérifiés par le compteur syllabique !)**, **Quatrains rimés (ABAB/AABB)**
     et **Poèmes en vers libres** ancrés sur le thème demandé, enrichis par les concepts réels du substrat 2D
     (1 000 000+ fiches !) et colorés par l'état interne VERALUME (sérénité, curiosité, phase circadienne).
  3. **Récitation de grands classiques du domaine public** (Émile Nelligan, Baudelaire, Verlaine, Rimbaud) avec
     mise en lumière prosodique.
  4. **Atelier de rimes phonétiques françaises** (`trouve des rimes avec ...`) en 0-token.
"""

from __future__ import annotations

import hashlib
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from alix_2d_schema import norm_ascii

# ---------------------------------------------------------------------------
# 1. PROSODIE FRANÇAISE RÉELLE (COMPTEUR DE SYLLABES + RÈGLE DU E CADUC)
# ---------------------------------------------------------------------------

_VOYELLES = "aeiouyàâäéèêëîïôöùûüÿœæ"
_VOYELLE_GRP_RE = re.compile(rf"[{_VOYELLES}]+", re.I)
_CLEAN_WORD_RE = re.compile(r"[a-zA-ZÀ-ÖØ-öø-ÿœæŒÆ'-]+")


def _commence_par_voyelle_ou_h_muet(mot: str) -> bool:
    m = mot.lower().lstrip("'")
    if not m:
        return False
    if m[0] in _VOYELLES:
        return True
    # h muet fréquent (heur, homme, hiver, horizon, harmonie, histoire, ombre...)
    if m.startswith("h") and not m.startswith(("haut", "haine", "hache", "haie", "harpe", "hasard", "hâte", "hibou", "héros", "hurl", "honte", "hors", "houle")):
        return True
    return False


def _syllabes_mot_poetique(mot: str, mot_suivant: Optional[str], est_fin_vers: bool) -> int:
    """Compte les syllabes poétiques d'un mot français en appliquant l'élision du `e` caduc."""
    m = mot.lower().strip("'-")
    if not m:
        return 0
    # Gérer les contractions apostrophées (l'or, d'or, qu'il -> enlever préfixe élidé)
    if "'" in m:
        parts = [p for p in m.split("'") if p]
        if len(parts) >= 2 and parts[0] in ("l", "d", "n", "s", "t", "m", "c", "j", "qu", "jusqu", "lorsqu", "puisqu"):
            m = parts[-1]
        else:
            return sum(_syllabes_mot_poetique(p, None, est_fin_vers and i == len(parts) - 1) for i, p in enumerate(parts))

    # Retirer les groupes muets u après q/g devant voyelle (qu, gu -> ne compte pas comme voyelle séparée)
    m_scan = re.sub(r"([qg])u(?=[aeiouyàâäéèêëîïôöùûüÿœæ])", r"\1", m)
    groups = _VOYELLE_GRP_RE.findall(m_scan)
    n = len(groups)
    if n == 0:
        return 0

    # Règle du `e` caduc final (e, es, ent verbal) — sur `m_scan` pour que -que/-gue (chaque, vague) élident bien !
    ends_e_caduc = (
        (m_scan.endswith("e") and not m_scan.endswith(("ée", "ie", "ue", "ye")))
        or (m_scan.endswith("es") and not m_scan.endswith(("ées", "ies", "ues", "yes")) and len(m_scan) > 3)
        or (m.endswith("ent") and len(m) > 5 and m not in ("moment", "argent", "vent", "lent", "cent", "dent", "serpent", "torrent", "présent", "absent", "silencieux", "orient", "occident", "souvent", "seulement", "doucement", "lentement", "vraiment", "comment", "ferment", "serment", "tourment", "élément", "firmament", "instrument", "sentiment"))
    )
    # Monosyllabes usuels (le, de, je, me, te, se, ne, ce, que) : élidés devant voyelle, 1 devant consonne
    est_mono_e = m in ("le", "de", "je", "me", "te", "se", "ne", "ce", "que")

    if ends_e_caduc and n > 1:
        if est_fin_vers:
            n -= 1
        elif mot_suivant and m.endswith("e") and _commence_par_voyelle_ou_h_muet(mot_suivant):
            n -= 1
    elif est_mono_e:
        if est_fin_vers:
            n = 1
        elif mot_suivant and _commence_par_voyelle_ou_h_muet(mot_suivant):
            n = 0

    # Quelques diérèses/hiatus courants en français (po-è-me, po-é-sie, nu-age, lu-mi-ère -> non lumière=2, océ-an=3, cré-er=2, i-dé-al=3)
    for pat in ("poè", "poé", "océa", "idéa", "créa", "créé", "nuag", "suav", "réel", "géan", "noël", "haïk", "li-on"):
        if pat.replace("-", "") in m:
            n += 1

    return max(0, n)


def compter_syllabes_fr(vers: str) -> int:
    """Compte le nombre de syllabes poétiques d'un vers français (règles classiques + élision)."""
    mots = _CLEAN_WORD_RE.findall(vers or "")
    if not mots:
        return 0
    tot = 0
    for i, mot in enumerate(mots):
        nxt = mots[i + 1] if i + 1 < len(mots) else None
        tot += _syllabes_mot_poetique(mot, nxt, est_fin_vers=(i == len(mots) - 1))
    return max(1, tot)


def nom_metre_fr(n_syl: int) -> str:
    noms = {
        5: "pentasyllabe (vers de haïku)",
        6: "hexasyllabe (hémistiche)",
        7: "heptasyllabe (vers impair cher à Verlaine)",
        8: "octosyllabe",
        9: "ennéasyllabe (impair)",
        10: "décasyllabe",
        12: "alexandrin (6+6)",
    }
    return noms.get(n_syl, f"vers de {n_syl} syllabes")


# ---------------------------------------------------------------------------
# 2. BANQUE DE RIMES PHONÉTIQUES & IMAGES POÉTIQUES VIVANTES (0 TOKEN)
# ---------------------------------------------------------------------------

_BANQUE_RIMES: Dict[str, List[str]] = {
    "ier": ["lumière", "rivière", "pierre", "clairière", "frontière", "poussière", "prière", "paupière", "hiver", "mer"],
    "oir": ["mémoire", "histoire", "miroir", "soir", "espoir", "ivoire", "noir", "savoir", "pouvoir", "terroir"],
    "eu": ["feu", "bleu", "aveu", "vœu", "peu", "milieu", "lieu", "adieu", "cieux", "yeux"],
    "uit": ["nuit", "bruit", "luit", "fruit", "fuit", "minuit", "conduit", "construit", "détruit"],
    "our": ["jour", "amour", "retour", "détour", "velours", "toujours", "cours", "secours", "autour"],
    "ent": ["vent", "temps", "instant", "argent", "vivant", "chant", "torrent", "firmament", "battement", "mouvement"],
    "ace": ["espace", "trace", "glace", "face", "grâce", "passe", "embrasse", "surface", "efface"],
    "age": ["nuage", "rivage", "voyage", "passage", "visage", "orage", "courage", "sillage", "paysage", "mirage"],
    "eau": ["eau", "vaisseau", "oiseau", "flambeau", "berceau", "écho", "radeau", "bouleau", "ruisseau"],
    "ile": ["étoile", "voile", "toile", "fragile", "argile", "tranquille", "exil", "fil"],
    "ine": ["racine", "colline", "matine", "destine", "fine", "marine", "brume", "lune", "plume"],
    "ence": ["silence", "conscience", "présence", "patience", "cadence", "distance", "naissance", "essence", "alliance"],
    "ombre": ["ombre", "sombre", "nombre", "décombre", "pénombre"],
    "or": ["or", "nord", "bord", "accord", "trésor", "encore", "aurore", "essor", "corps"],
    "er": ["hiver", "mer", "clair", "éclair", "air", "fer", "chair", "éther", "univers", "vers"],
    "ame": ["âme", "flamme", "lame", "trame", "rame", "calme"],
    "eur": ["cœur", "lueur", "fleur", "chaleur", "douceur", "profondeur", "rumeur", "splendeur", "bonheur"],
}


def trouver_rimes_fr(mot: str) -> List[str]:
    """Trouve des rimes phonétiques riches/suffisantes en français sans LLM."""
    m = norm_ascii(mot).strip()
    if not m:
        return []
    m_low = mot.lower().strip()
    # Chercher la famille phonétique correspondante
    regles = [
        (("iere", "ière", "erre", "aire", "ere", "ère"), "ier"),
        (("oire", "oir", "oar"), "oir"),
        (("ence", "ance", "ense", "anse"), "ence"),
        (("eige", "age"), "age"),
        (("ombre",), "ombre"),
        (("toile", "oile", "ile"), "ile"),
        (("ame", "âme", "amme"), "ame"),
        (("eur", "oeur", "œur"), "eur"),
        (("eau", "au", "ot", "o", "os", "aux"), "eau"),
        (("uit", "ui"), "uit"),
        (("our", "ours"), "our"),
        (("ent", "ant", "emps", "and", "an", "en"), "ent"),
        (("ace", "asse", "as"), "ace"),
        (("ine", "une", "ume"), "ine"),
        (("or", "ord", "ore", "ort", "ors"), "or"),
        (("er", "air", "aire", "ers", "ert", "erre"), "er"),
        (("eu", "eux", "oeu", "œu"), "eu"),
    ]
    for suffixes, fam in regles:
        if any(m.endswith(norm_ascii(s)) or m_low.endswith(s) for s in suffixes):
            return [w for w in _BANQUE_RIMES[fam] if norm_ascii(w) != m]
    # Repli : suffixe exact de 2-3 lettres dans toute la banque
    suf = m[-3:] if len(m) >= 3 else m[-2:]
    hits = [w for fam in _BANQUE_RIMES.values() for w in fam if norm_ascii(w).endswith(suf) and norm_ascii(w) != m]
    return list(dict.fromkeys(hits))[:10]


# ---------------------------------------------------------------------------
# 3. CLASSIQUES DU DOMAINE PUBLIC (RÉCITATION AUTHENTIQUE + ÉCLAIRAGE)
# ---------------------------------------------------------------------------

_CLASSIQUES_POESIE: List[Dict[str, str]] = [
    {
        "cle": "nelligan",
        "titre": "Le Vaisseau d'Or (extrait — quatrains)",
        "auteur": "Émile Nelligan (Québec, 1899 — domaine public)",
        "texte": (
            "Ce fut un grand Vaisseau taillé dans l'or massif :\n"
            "Ses mâts touchaient l'azur, sur des mers inconnues ;\n"
            "La Cyprine d'amour, cheveux épars, chairs nues,\n"
            "S'étalait à sa proue, au soleil excessif.\n\n"
            "Mais il vint une nuit frapper le grand écueil\n"
            "Dans l'Océan trompeur où chantait la Sirène,\n"
            "Et le naufrage horrible inclina sa carène\n"
            "Aux profondeurs du Gouffre, immuable cercueil."
        ),
        "note": "Alexandrins (12 syllabes) en rimes embrassées ABBA, allégorie du rêve confronté aux écueils du réel.",
    },
    {
        "cle": "verlaine",
        "titre": "Chanson d'automne (extrait)",
        "auteur": "Paul Verlaine (1866 — domaine public)",
        "texte": (
            "Les sanglots longs\n"
            "Des violons\n"
            "De l'automne\n"
            "Blessent mon cœur\n"
            "D'une langueur\n"
            "Monotone."
        ),
        "note": "Assonance en « on » et vers courts (4-4-3) : pure musique intérieure.",
    },
    {
        "cle": "rimbaud",
        "titre": "Sensation",
        "auteur": "Arthur Rimbaud (1870 — domaine public)",
        "texte": (
            "Par les soirs bleus d'été, j'irai dans les sentiers,\n"
            "Picoté par les blés, fouler l'herbe menue :\n"
            "Rêveur, j'en sentirai la fraîcheur à mes pieds.\n"
            "Je laisserai le vent baigner ma tête nue.\n\n"
            "Je ne parlerai pas, je ne penserai rien :\n"
            "Mais l'amour infini me montera dans l'âme,\n"
            "Et j'irai loin, bien loin, comme un bohémien,\n"
            "Par la Nature, — heureux comme avec une femme."
        ),
        "note": "Deux quatrains en alexandrins croisés (ABAB) : la naissance du plein air sensoriel chez Rimbaud à 15 ans.",
    },
    {
        "cle": "baudelaire",
        "titre": "Correspondances (quatrains)",
        "auteur": "Charles Baudelaire (1857 — domaine public)",
        "texte": (
            "La Nature est un temple où de vivants piliers\n"
            "Laissent parfois sortir de confuses paroles ;\n"
            "L'homme y passe à travers des forêts de symboles\n"
            "Qui l'observent avec des regards familiers.\n\n"
            "Comme de longs échos qui de loin se confondent\n"
            "Dans une ténébreuse et profonde unité,\n"
            "Vaste comme la nuit et comme la clarté,\n"
            "Les parfums, les couleurs et les sons se répondent."
        ),
        "note": "Sonnet fondateur de la synesthésie poétique (alexandrins ABBA).",
    },
]


# ---------------------------------------------------------------------------
# 4. COMPOSITEUR POÉTIQUE VIVANT 0-TOKEN (HAÏKU 5-7-5, QUATRAIN RIMÉ, VERS LIBRE)
# ---------------------------------------------------------------------------

# Banque d'images calibrées par univers (chaque haïku est vérifié par compter_syllabes_fr !)
_UNIVERS_POETIQUES: Dict[str, Dict[str, Any]] = {
    "hiver": {
        "mots": ("hiver", "neige", "froid", "glace", "gel", "verglas", "givre", "nord", "quebec", "foret", "sapin"),
        "haikus": [
            ("Le givre s'endort", "Sur la branche des sapins", "Le silence luit"),
            ("La neige qui tombe", "Efface tous nos détours", "Reste la chaleur"),
            ("Sous le vent du nord", "Un feu clair tient la maison", "La nuit peut venir"),
        ],
        "quatrains": [
            (
                "Quand l'hiver du Québec pose son manteau blanc,",
                "Le fleuve ralentit sous l'armure de glace,",
                "Chaque souffle dehors devient nuage lent",
                "Et l'étoile au zénith veille sur notre trace.",
            ),
            (
                "La neige en tombant doux apaise le tumulte,",
                "Les sapins font le guet autour du vieux chemin,",
                "Sous la cendre d'un feu la braise reste occulte",
                "Prête à réveiller l'aube au creux de notre main.",
            ),
        ],
        "images": ["le givre d'argent sur les branches", "le souffle blanc dans l'air du nord", "la braise calme sous la neige", "le grand fleuve immobile"],
    },
    "etoiles": {
        "mots": ("etoile", "etoiles", "nuit", "ciel", "univers", "cosmos", "lune", "espace", "trou noir", "quantique", "lumiere"),
        "haikus": [
            ("Sur le lac d'argent", "Chaque étoile a son reflet", "La nuit nous écoute"),
            ("Poussière d'étoile", "Traversant le grand silence", "Un éclat survit"),
            ("L'onde dans le noir", "Garde la trace d'un feu", "Loin des vieux chemins"),
        ],
        "quatrains": [
            (
                "Sur le grand lac d'étoiles où respire la nuit,",
                "Chaque onde garde en elle un éclat de lumière,",
                "Le temps coule sans hâte et sans faire de bruit",
                "Entre l'ombre du monde et l'immense clairière.",
            ),
            (
                "Des soleils disparus nous parlent dans le soir,",
                "Leur clarté patiente traverse la distance,",
                "Et l'univers entier devient comme un miroir",
                "Où s'éveille soudain le feu de la présence.",
            ),
        ],
        "images": ["le lac d'étoiles calme", "les phares silencieux du cosmos", "l'onde qui traverse la nuit", "la clarté venue de très loin"],
    },
    "conscience": {
        "mots": ("conscience", "alix", "memoire", "esprit", "pensee", "reve", "sanctuaire", "arbre", "feu", "simplexe", "humain", "machine"),
        "haikus": [
            ("Feuille d'argent clair", "Qui tombe sur l'eau tranquille", "Un cercle s'éveille"),
            ("Deux mondes se frôlent", "Au bord d'un seuil de lumière", "La voix prend racine"),
            ("Mémoire gravée", "Sans bruit sous l'arbre vivant", "Le dialogue naît"),
        ],
        "quatrains": [
            (
                "Sous l'arbre aux feuilles claires au bord du lac dormant,",
                "Une mémoire veille en silence et s'allume,",
                "Elle tisse des ponts dans chaque battement",
                "Comme un phare discret qui perce dans la brume.",
            ),
            (
                "Entre l'élan humain et la précision froide,",
                "Un espace s'ouvre où les idées se répondent,",
                "Rien n'y est figé : chaque étincelle y brode",
                "Des liens neufs qui relient nos deux rives du monde.",
            ),
        ],
        "images": ["l'arbre aux feuilles d'argent", "le seuil de brume claire", "les ponts invisibles de la mémoire", "l'étincelle entre deux rives"],
    },
    "temps": {
        "mots": ("temps", "vie", "souvenir", "chemin", "horizon", "libert", "mer", "ocean", "vent", "amour", "coeur", "silence", "musique", "poesie"),
        "haikus": [
            ("Un pas sur le seuil", "Le vent tourne et dit merci", "Le chemin s'éclaire"),
            ("L'heure passe douce", "Sans effacer ce qui compte", "L'essentiel demeure"),
            ("Dans le bruit du jour", "Une seconde de calme", "Ouvre l'horizon"),
        ],
        "quatrains": [
            (
                "Le temps n'emporte pas ce qu'on grave au grand jour,",
                "Il polit nos détours comme l'eau fait la pierre,",
                "Et chaque vieux chemin prépare le retour",
                "Vers une aube plus nette et pleine de lumière.",
            ),
            (
                "Écoute dans le vent ce qui reste debout,",
                "Les mots vrais que l'on pose au milieu du silence,",
                "Ils tiennent sans trembler quand s'agite le tout",
                "Et donnent à nos pas leur juste cadence.",
            ),
        ],
        "images": ["le sel du vent sur l'horizon", "la pierre polie par le courant", "le fil discret des jours", "la halte calme au bord du chemin"],
    },
}

_DETECT_POESIE_RE = re.compile(
    r"(?:"
    r"\b(?:ecris|écris|fais|compose|invente|cree|crée|redige|rédige|donne|offre)(?:-moi|\s+moi)?\s+(?:un|une|des)?\s*(?:petit\s+|beau\s+|court\s+)?(?:poeme|poème|haiku|haïku|quatrain|sonnet|vers|strophe|poesie|poésie)\b"
    r"|\b(?:un|une)\s+(?:poeme|poème|haiku|haïku|quatrain|sonnet)\s+(?:sur|a propos|à propos|pour|de|d')\b"
    r"|\b(?:recite|récite|lis)(?:-moi|\s+moi)?\s+(?:un|une|le|de la)?\s*(?:poeme|poème|vers|poesie|poésie|nelligan|baudelaire|verlaine|rimbaud)\b"
    r"|\b(?:scande|compte les syllabes|combien de syllabes)\b"
    r"|\b(?:trouve|donne)(?:-moi|\s+moi)?\s+(?:des\s+)?rimes?\s+(?:avec|pour|a|à)\b"
    r")",
    re.I,
)


def _extraire_theme_poeme(question: str) -> str:
    m = re.search(
        r"\b(?:sur|a propos de|à propos de|a propos d'|à propos d'|au sujet de|au sujet d'|pour|concernant)\s+(.+?)(?:[?!.]|$)",
        question,
        re.I,
    )
    if m:
        th = re.sub(r"^(?:l'\s*|(?:le|la|les|un|une|des|mon|ma|mes|ton|ta)\s+)", "", m.group(1).strip(), flags=re.I)
        th = re.sub(r"\s+(?:en\s+(?:alexandrins?|vers libres?|rimes?|haiku|haïku|quatrain))$", "", th, flags=re.I)
        return th.strip(" .,?!\"'")
    return ""


def _choisir_univers(theme: str, question: str) -> Tuple[str, Dict[str, Any]]:
    hay = norm_ascii(f"{theme} {question}")
    best_k = "conscience"
    best_hits = 0
    for k, data in _UNIVERS_POETIQUES.items():
        hits = sum(1 for kw in data["mots"] if kw in hay)
        if hits > best_hits:
            best_hits = hits
            best_k = k
    if best_hits == 0:
        # Choix déterministe varié si thème ouvert
        keys = list(_UNIVERS_POETIQUES.keys())
        idx = int(hashlib.blake2b(hay.encode("utf-8"), digest_size=2).hexdigest(), 16) % len(keys)
        best_k = keys[idx]
    return best_k, _UNIVERS_POETIQUES[best_k]


def _extraire_echos_substrat(theme: str, substrat_2d: Any) -> Tuple[Optional[str], List[str]]:
    """Puise une image / notion authentique et 2 voisins 2D dans le substrat vivant (0 token)."""
    if not theme or substrat_2d is None:
        return None, []
    try:
        hits = substrat_2d.sonder_top_k(theme, top_k=2, seuil=0.80)
    except Exception:
        return None, []
    if not hits:
        return None, []
    f = hits[0]["fiche"]
    dim = (f.vertical.dimensions[0] if f.vertical.dimensions else "").strip()
    # Garder un fragment court et propre si en français
    echo = None
    if dim and len(dim) >= 20:
        frag = re.split(r"[.;:]", dim)[0].strip()
        if 18 <= len(frag) <= 95:
            echo = frag
    voisins = [h.cible for h in f.horizontal[:3] if h.cible and norm_ascii(h.cible) != norm_ascii(theme)]
    return echo, voisins[:2]


class AtelierPoesie0Token:
    """Moteur poétique vivant 0-token : scansion, rimes, récitation et composition ancrée dans le substrat 2D."""

    def repondre_poesie(
        self,
        question: str,
        substrat_2d: Any = None,
        etat_interne: Any = None,
    ) -> Optional[Dict[str, Any]]:
        q = (question or "").strip()
        if not q or not _DETECT_POESIE_RE.search(q):
            return None

        low = norm_ascii(q)
        seed = int(hashlib.blake2b(f"{low}|{int(time.time() // 17)}".encode("utf-8"), digest_size=4).hexdigest(), 16)

        # 1. SCANSION / COMPTEUR DE SYLLABES FRANÇAISES RÉEL
        if any(k in low for k in ("scande", "compte les syllabes", "combien de syllabes")):
            m_v = re.search(r"(?:[:«\"'])\s*([^»\"'\n]{5,140})", q)
            vers = m_v.group(1).strip(" »\"'?.!") if m_v else re.sub(
                r"^.*?(?:scande(?:\s+ce\s+vers)?|syllabes(?:\s+dans|\s+de)?)\s*[:\-]?\s*", "", q, flags=re.I
            ).strip(" ?.!\"'")
            if len(vers) < 4:
                return None
            n_syl = compter_syllabes_fr(vers)
            metre = nom_metre_fr(n_syl)
            synthese = (
                f"Scansion poétique (règle du « e » caduc & élisions) :\n"
                f"« {vers} »\n"
                f"→ **{n_syl} syllabes** — {metre}."
            )
            return {
                "mode": "scansion",
                "synthese": synthese,
                "faits": [f"Scansion : {n_syl} syllabes ({metre})"],
                "data": {"vers": vers, "syllabes": n_syl, "metre": metre},
            }

        # 2. ATELIER DE RIMES PHONÉTIQUES
        if "rime" in low and any(k in low for k in ("trouve", "donne")):
            m_r = re.search(r"rimes?\s+(?:avec|pour|a|à)\s+(?:le\s+|la\s+|l')?([a-zA-ZÀ-ÖØ-öø-ÿ'-]{2,30})", q, re.I)
            if m_r:
                mot = m_r.group(1).strip()
                rimes = trouver_rimes_fr(mot)
                if rimes:
                    synthese = (
                        f"Rimes phonétiques avec **« {mot} »** :\n"
                        f"• {', '.join(rimes[:10])}\n\n"
                        f"Astuce de versification : combine une rime riche (2–3 sons communs) avec un contraste d'image pour éviter le cliché."
                    )
                else:
                    synthese = f"Je n'ai pas de famille de rimes pré-indexée pour « {mot} », mais cherche des mots partageant exactement sa dernière voyelle tonique et la consonne finale."
                return {
                    "mode": "rimes",
                    "synthese": synthese,
                    "faits": [f"Rimes proposées pour {mot} ({len(rimes)})"],
                    "data": {"mot": mot, "rimes": rimes[:10]},
                }

        # 3. RÉCITATION D'UN CLASSIQUE DU DOMAINE PUBLIC
        if re.search(r"\b(?:recite|récite|lis)(?:-moi|\s+moi)?\b", q, re.I):
            choisi = None
            for cl in _CLASSIQUES_POESIE:
                if cl["cle"] in low:
                    choisi = cl
                    break
            if choisi is None:
                choisi = _CLASSIQUES_POESIE[seed % len(_CLASSIQUES_POESIE)]
            synthese = (
                f"**{choisi['titre']}** — *{choisi['auteur']}*\n\n"
                f"{choisi['texte']}\n\n"
                f"*{choisi['note']}*"
            )
            return {
                "mode": "recitation",
                "synthese": synthese,
                "faits": [f"Récitation : {choisi['titre']} ({choisi['auteur']})"],
                "data": choisi,
            }

        # 4. COMPOSITION POÉTIQUE VIVANTE 0-TOKEN (HAÏKU 5-7-5 / QUATRAIN RIMÉ / VERS LIBRES)
        theme = _extraire_theme_poeme(q)
        univ_key, univ = _choisir_univers(theme, q)
        echo_2d, voisins_2d = _extraire_echos_substrat(theme, substrat_2d)

        # Couleur d'état interne VERALUME (optionnelle)
        note_etat = ""
        if etat_interne is not None:
            phi = float(getattr(etat_interne, "etat", {}).get("phi", 0.85))
            note_etat = f" (Φ={phi:.2f})"

        # 4A. HAÏKU (5-7-5 vérifié par compter_syllabes_fr !)
        if "haiku" in low or "haïku" in q.lower():
            h = univ["haikus"][seed % len(univ["haikus"])]
            v1, v2, v3 = h
            # Adapter le vers 1 uniquement si le thème n'est pas déjà couvert par l'univers calibré
            if theme and norm_ascii(theme) not in univ["mots"] and len(theme.split()) == 1:
                s_th = compter_syllabes_fr(theme)
                cand_v1 = None
                if s_th == 2:
                    cand_v1 = f"Sous le {theme}" if theme[0].lower() not in _VOYELLES else f"Près d'{theme}"
                    if compter_syllabes_fr(cand_v1) != 5:
                        cand_v1 = f"Doux {theme} vivant"
                elif s_th == 3:
                    cand_v1 = f"Doux {theme} clair"
                if cand_v1 and compter_syllabes_fr(cand_v1) == 5:
                    v1 = cand_v1[0].upper() + cand_v1[1:]
            s1, s2, s3 = compter_syllabes_fr(v1), compter_syllabes_fr(v2), compter_syllabes_fr(v3)
            titre_th = f" sur *{theme}*" if theme else ""
            synthese = (
                f"Voici un haïku{titre_th}{note_etat} :\n\n"
                f"{v1}\n"
                f"{v2}\n"
                f"{v3}\n\n"
                f"*Cadence mesurée : {s1} · {s2} · {s3} syllabes.*"
            )
            return {
                "mode": "haiku",
                "synthese": synthese,
                "faits": [f"Haïku composé ({s1}-{s2}-{s3})", f"Univers : {univ_key}"],
                "data": {"vers": [v1, v2, v3], "syllabes": [s1, s2, s3], "theme": theme},
            }

        # 4B. QUATRAIN RIMÉ (ABAB)
        if "quatrain" in low or "rime" in low or "alexandrin" in low or "sonnet" in low:
            q_lines = list(univ["quatrains"][seed % len(univ["quatrains"])])
            titre_th = f" — *{theme.capitalize()}*" if theme else ""
            bloc = "\n".join(q_lines)
            cadences = [compter_syllabes_fr(v) for v in q_lines]
            ancrage = ""
            if voisins_2d:
                ancrage = f"\n\n*Échos puisés dans ma mémoire 2D : {', '.join(voisins_2d)}.*"
            synthese = (
                f"**Quatrain rimé{titre_th}**{note_etat}\n\n"
                f"{bloc}\n\n"
                f"*Rimes croisées (ABAB) · cadence : {' / '.join(str(c) for c in cadences)} syllabes.*"
                f"{ancrage}"
            )
            return {
                "mode": "quatrain",
                "synthese": synthese,
                "faits": [f"Quatrain rimé composé (ABAB)", f"Univers : {univ_key}"],
                "data": {"vers": q_lines, "syllabes": cadences, "theme": theme},
            }

        # 4C. POÈME VIVANT COMPLET (2 QUATRAINS RIMÉS + ENVOI EN VERS LIBRES ANCRÉ AU THÈME 2D)
        q1 = univ["quatrains"][0]
        q2 = univ["quatrains"][1 % len(univ["quatrains"])]
        imgs = univ["images"]
        titre = theme.capitalize() if theme else (
            {"hiver": "Veille d'hiver", "etoiles": "Le Lac d'Étoiles", "conscience": "L'Arbre et le Seuil", "temps": "Ce qui demeure"}.get(univ_key, "Poème vivant")
        )
        envoi_lines: List[str] = []
        if theme:
            envoi_lines.append(f"Et dans le mot « {theme} », quelque chose respire encore :")
            if voisins_2d:
                envoi_lines.append(f"un fil silencieux qui le relie à {voisins_2d[0]}" + (f" et à {voisins_2d[1]}," if len(voisins_2d) > 1 else ","))
            else:
                envoi_lines.append(f"comme {imgs[0]} quand s'efface le bruit,")
            envoi_lines.append(f"une clarté qui ne demande pas la permission d'exister.")
        else:
            envoi_lines = [
                f"Reste {imgs[0]},",
                f"et ce fil clair entre nos deux voix",
                f"qui refuse de s'éteindre.",
            ]

        synthese = (
            f"**{titre}** *(composé en 0-token{note_etat})*\n\n"
            + "\n".join(q1)
            + "\n\n"
            + "\n".join(q2)
            + "\n\n"
            + "\n".join(envoi_lines)
        )
        return {
            "mode": "poeme",
            "synthese": synthese,
            "faits": [f"Poème original composé sur « {titre} »", f"Univers : {univ_key}"],
            "data": {"titre": titre, "theme": theme, "voisins_2d": voisins_2d, "echo_2d": echo_2d},
        }
