#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Module 5 — Le Cortex d'Audit Méthodologique (Niveau 5 -> Niveau 6 natif · 0 token).

5 composants intégrés :
  1. Découpage en 5 strates épistémiques obligatoires (`OBS`, `DEF`, `MEC`, `EXT`, `NORM`)
     + préservation exacte de la négation partielle (`Tous les X ne ... pas` -> `EXISTE(X, NON Y)`).
  2. Matrice des 4 sauts illégaux (`OBS_LOCAL_VERS_UNIVERSEL`, `POST_HOC_CORRELATION_CAUSALITE`,
     `GUILLOTINE_DE_HUME`, `DEF_NORM_MAQUILLEE_EN_OBS`).
  3. Scanner des 6 angles morts de ce qui est ABSENT (`DENOMINATEUR_MANQUANT`, `VARIABLE_FIGEE`,
     `ASYMETRIE_AGENTIVITE`, `GLISSEMENT_ECHELLE`, `FENETRE_TEMPORELLE_TRONQUEE`,
     `CRITERE_NON_FALSIFIABLE`).
  4. Arbitre Multi-Sources à 4 diagnostics (`EQUIVOCATION`, `DECALAGE_PERIMETRE`,
     `CONFLIT_OBJECTIF`, `CONTRADICTION_FACTUELLE_PURE`).
  5. Générateur automatique de contre-exemple minimal (Falsification poppérienne).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from alix_2d_schema import norm_ascii
from .m1_decodeur_signal import DecodeurSignalBrut
from .m2_isa_frames import CompilateurFramesISA, FrameISA, ResultatCompilationISA


@dataclass
class SautIllegal:
    code: str                         # OBS_LOCAL_VERS_UNIVERSEL | POST_HOC_CORRELATION_CAUSALITE | GUILLOTINE_DE_HUME | DEF_NORM_MAQUILLEE_EN_OBS
    extrait: str
    explication: str


@dataclass
class AngleMort:
    code: str                         # DENOMINATEUR_MANQUANT | VARIABLE_FIGEE | ASYMETRIE_AGENTIVITE | GLISSEMENT_ECHELLE | FENETRE_TEMPORELLE_TRONQUEE | CRITERE_NON_FALSIFIABLE
    extrait: str
    explication: str


@dataclass
class SourceEnonce:
    nom: str
    date: str
    perimetre: str
    texte: str


@dataclass
class ArbitrageMultiSources:
    source_a: str
    source_b: str
    verdict: str                      # EQUIVOCATION | DECALAGE_PERIMETRE | CONFLIT_OBJECTIF | CONTRADICTION_FACTUELLE_PURE | COMPATIBLE
    explication: str
    details: Dict[str, str] = field(default_factory=dict)


@dataclass
class AuditMethodologique:
    texte: str
    strates_par_phrase: List[Dict[str, str]]
    sources_citees: List[Dict[str, str]]
    negations_partielles: List[Dict[str, str]]
    sauts_illegaux: List[SautIllegal]
    angles_morts: List[AngleMort]
    contre_exemples_minimaux: List[str]
    compilation: ResultatCompilationISA
    plan_paragraphes: List[Dict[str, str]] = field(default_factory=list)


# ==============================================================================
# 1. LEXIQUES & SCANNERS D'AUDIT MÉTHODOLOGIQUE
# ==============================================================================

_VAR_FIGEE_PAT = re.compile(
    r"\b(indispensable|indispensables|inevitable|in[eé]vitable|incontournable|seul\s+choix|seule\s+solution|"
    r"unique\s+voie|n[eé]cessairement\s+ainsi|immuable|naturellement\s+ainsi|pas\s+d'alternative|no\s+alternative|inevitable|unavoidable)\b",
    re.IGNORECASE,
)

_PASSIF_SANS_AGENT_PAT = re.compile(
    r"\b(?:doit|doivent|ont|a|furent|seront|vont)\s+(?:(?:donc|aussi|alors|d[eé]j[àa]|toutefois|rapidement|imm[eé]diatement)\s+)?[eê]tre\s+[a-zà-ÿ]{4,}(?:[eé]e?s?|is?e?s?|ue?s?)(?!\s+par\b)|"
    r"\b(?:des\s+(?:ajustements?|erreurs?|mesures?|r[eé]formes?|coupes?|d[eé]cisions?)\s+(?:[a-zà-ÿ]+\s+)?(?:ont\s+[eé]t[eé]|doivent\s+(?:[a-zà-ÿ]+\s+)?[eê]tre|ont\s+eu\s+lieu))\b",
    re.IGNORECASE,
)

_NOMINALISATION_SANS_ACTEUR_PAT = re.compile(
    r"\b(?:la\s+r[eé]forme|le\s+march[eé]|la\s+croissance|les\s+ajustements?)\s+(?:produit|impose|exige|commande|doit|doivent)\b",
    re.IGNORECASE,
)

_GLISSEMENT_ECHELLE_PAT = re.compile(
    r"\b(?:en\s+moyenne\s+dans\s+le\s+pays.{3,55}donc\s+(?:chaque|cet|ce)|"
    r"la\s+moyenne\s+nationale.{3,55}donc\s+chaque|"
    r"ce\s+quartier\s+a\s+vot[eé].{3,45}donc\s+cet\s+habitant|"
    r"ce\s+cas\s+individuel.{3,45}donc\s+tout\s+le\s+(?:pays|syst[eè]me|secteur))\b",
    re.IGNORECASE,
)

_CRITERE_NON_FALSIF_PAT = re.compile(
    r"\b(?:pour\s+garantir\s+la\s+s[eé]curit[eé]|pour\s+le\s+bien\s+commun|dans\s+l'int[eé]r[eê]t\s+g[eé]n[eé]ral|"
    r"pour\s+am[eé]liorer\s+la\s+qualit[eé]|afin\s+d'[eé]radiquer|pour\s+[eé]radiquer|[eé]liminer\s+totalement|"
    r"r[eé]soudre\s+d[eé]finitivement|garantir\s+la\s+r[eé]ussite|si\s+ca\s+marche\s+c'est\s+la\s+preuve|en\s+toutes\s+circonstances)\b",
    re.IGNORECASE,
)

# Nouveaux détecteurs généraux Niveau 5-6 (exposés par crash-test terrain français)
_BIAIS_SURVIE_SELECTION_PAT = re.compile(
    r"\b(chez\s+les\s+[a-zà-ÿ]+\s+qui\s+ont\s+(?:termin[eé]|r[eé]ussi|compl[eé]t[eé]|persist[eé]|survecu|surv[eé]cu|continu[eé])|"
    r"parmi\s+(?:ceux|les\s+[a-zà-ÿ]+)\s+qui\s+(?:sont\s+rest[eé]s|ont\s+termin[eé]|ont\s+r[eé]pondu)|"
    r"sur\s+les\s+(?:entreprises|projets|[eé]coles)\s+(?:encore\s+actives?|pilotes?|volontaires?)|"
    r"dans\s+\w+\s+[eé]coles?\s+pilotes?|[eé]chantillon\s+volontaire|auto-s[eé]lection)\b",
    re.IGNORECASE,
)

_SOURCE_JUGE_PARTIE_PAT = re.compile(
    r"\b((?:les?\s+)?(?:directions?|dirigeants?|entreprises?|fabricants?|promoteurs?|auteurs?\s+du\s+r[eè]glement|minist[eè]res?|responsables?)\s+"
    r"(?:affirment?|assurent?|d[eé]clarent?|soutiennent?|pr[eé]tendent?)\s+qu['e]\s*[^.;!?]{4,90})",
    re.IGNORECASE,
)

_MID_POLYPHONIE_PAT = re.compile(
    r"\b((?:les?\s+)?(?:directions?|dirigeants?|entreprises?|fabricants?|promoteurs?|minist[eè]res?|responsables?|organisateurs?|"
    r"[eé]tudes?\s+[a-zà-ÿ]+|rapports?|chercheurs?|experts?|t[eé]moins?|auteurs?)\s+"
    r"(?:affirment?|assurent?|montrent?|indiquent?|estiment?|d[eé]clarent?|soutiennent?|pr[eé]tendent?|sugg[eè]rent?)\s+qu['e]\s*([^.;!?]{4,110}))",
    re.IGNORECASE,
)

# Extrapolation de périmètre / population (échantillon étroit / jeunes / autre région -> généralisation à un tout autre public)
_PERIM_OBS_ETROIT = re.compile(r"\b(?:[eé]coles?\s+pilotes?|primaire|secondaire|adolescents?|enfants?|europ[eé]ennes?|souris|r[eé]gion|local(?:e|es)?)\b", re.I)
_PERIM_NORM_LARGE = re.compile(r"\b(?:l'ensemble\s+des|tous\s+les|g[eé]n[eé]raliser|[eé]tendre\s+(?:cette\s+mesure|le\s+r[eè]glement)|c[eé]geps?|universit[eé]s?|adultes?|pays\s+entier|national(?:e)?)\b", re.I)

# 4 détecteurs rhétoriques Niveau 5 (discours long, cadrage implicite & manipulation douce)
_FAUX_DILEMME_PAT = re.compile(
    r"\b((?:il\s+n'y\s+a\s+que\s+deux\s+(?:choix|options?|voies?|solutions?)|"
    r"soit\s+(?:on|nous|vous|l'on)\s+[^.;!?]{4,65}\s+soit\s+[^.;!?]{4,65}|"
    r"ou\s+bien\s+[^.;!?]{4,55}\s+ou\s+bien\s+[^.;!?]{4,55}|"
    r"ceux\s+qui\s+(?:refusent|rejettent|s'opposent\s+[àa])\s+[^.;!?]{3,50}\s+(?:veulent|acceptent|favorisent|choisissent)\s+[^.;!?]{3,50}|"
    r"either\s+we\s+[^.;!?]{4,55}\s+or\s+[^.;!?]{4,55}))",
    re.IGNORECASE,
)

_APPEL_PEUR_PAT = re.compile(
    r"\b((?:sinon\s+(?:ce\s+sera|c'est|nous\s+allons\s+vers)|sous\s+peine\s+de|faute\s+de\s+quoi)\s+[^.;!?]{0,35}"
    r"(?:chaos|effondrement|catastrophe|ruine|faillite\s+totale|fin\s+de|d[eé]sastre|anarchie|destruction)|"
    r"(?:m[eè]nera\s+in[eé]vitablement\s+[àa]\s+(?:la\s+ruine|la\s+catastrophe|l'effondrement|le\s+chaos)))",
    re.IGNORECASE,
)

_CADRAGE_EMOTIONNEL_PAT = re.compile(
    r"\b(scandaleu(?:x|se|ses)|honteu(?:x|se|ses)|catastrophiques?|d[eé]sastreu(?:x|se|ses)|"
    r"miraculeu(?:x|se|ses)|inadmissibles?|monstrueu(?:x|se|ses)|criminel(?:le|s|les)?\s+de|"
    r"absurdes?|ridicules?|irresponsables?)\b",
    re.IGNORECASE,
)

_AUTORITE_VAGUE_PAT = re.compile(
    r"\b((?:des\s+[eé]tudes\s+(?:montrent|prouvent|d[eé]montrent|indiquent)|"
    r"de\s+nombreux\s+(?:experts?|sp[eé]cialistes?|chercheurs?|scientifiques?)\s+(?:estiment|affirment|disent|s'accordent)|"
    r"tout\s+le\s+monde\s+sait\s+que|il\s+est\s+(?:bien\s+)?(?:connu|prouv[eé]|d[eé]montr[eé])\s+que|"
    r"la\s+science\s+(?:dit|prouve)\s+que|studies\s+show\s+that|many\s+experts\s+agree\s+that))\b",
    re.IGNORECASE,
)

_EQUI_DEF_PAT = re.compile(
    r"\b([a-zà-ÿ]{3,25})\s+(?:se\s+d[eé]finit\s+comme|d[eé]signe|signifie|est\s+d[eé]fini\s+comme|means|is\s+defined\s+as)\s+([^.;!?]{4,90})",
    re.IGNORECASE,
)

_OBJ_METRICS = {
    "cout": {"cout", "prix", "budget", "depense", "rentabilite", "profit", "euro", "dollar", "cost", "price"},
    "securite": {"securite", "risque", "accident", "fiabilite", "protection", "safety", "risk"},
    "vitesse": {"vitesse", "rapide", "delai", "latence", "temps", "speed", "fast", "latency"},
    "qualite": {"qualite", "precision", "exactitude", "durabilite", "quality", "accuracy"},
    "equite": {"equite", "justice", "egalite", "acces", "fairness", "equity"},
}


def _extract_perimetre_struct(date_txt: str, perim_txt: str, corps_txt: str) -> Dict[str, Set[str]]:
    full = norm_ascii(f"{date_txt} {perim_txt} {corps_txt}")
    especes: Set[str] = set()
    if re.search(r"\b(?:souris|rats?|murin|in\s+vitro|cellules?|mice|mouse|animal)\b", full):
        especes.add("animal_in_vitro")
    if re.search(r"\b(?:humain|humains|patients?|cohorte|clinique|essai\s+humain|human|clinical)\b", full):
        especes.add("humain")

    cohortes = {m.group(1).lower() for m in re.finditer(r"\bcohorte\s+([a-z0-9_-]+)\b", full)}
    annees = set(re.findall(r"\b(19\d{2}|20\d{2})\b", full))
    durees = set(re.findall(r"\b(\d+\s*(?:semaines?|mois|jours?|ans?))\b", full))
    lieux = {m.group(0) for m in re.finditer(r"\b(?:quebec|canada|france|ontario|europe|etats-unis|montreal|rimouski)\b", full)}
    return {"especes": especes, "cohortes": cohortes, "annees": annees, "durees": durees, "lieux": lieux}


def _extract_effets_numeriques(txt: str) -> Tuple[int, Optional[float]]:
    """Retourne `(signe_effet, pourcentage_ou_None)` : 0 = aucun effet, -1 = réduction, +1 = hausse."""
    low = norm_ascii(txt)
    if re.search(r"\b(?:aucun\s+effet|pas\s+d'effet|sans\s+effet|effet\s+nul|no\s+significant\s+effect|no\s+effect)\b", low) or re.search(r"\b0\s*%", txt):
        return 0, 0.0
    m_pct = re.search(r"\b(\d+(?:[.,]\d+)?)\s*%", txt)
    pct = float(m_pct.group(1).replace(",", ".")) if m_pct else None
    if re.search(r"\b(?:reduit|diminue|baisse|chute|decreases?|reduces?)\b", low):
        return -1, pct
    if re.search(r"\b(?:augmente|bondi|hausse|grimpe|increases?|rises?)\b", low):
        return +1, pct
    return +1, pct


class CortexAuditMethodologique:
    """Module 5 : Audit Niveau 5 -> Niveau 6 (5 strates, 4 sauts, 6 angles morts, Arbitre 4 voies, Popper)."""

    def __init__(
        self,
        decodeur: Optional[DecodeurSignalBrut] = None,
        compilateur: Optional[CompilateurFramesISA] = None,
    ) -> None:
        self.decodeur = decodeur or DecodeurSignalBrut()
        self.compilateur = compilateur or CompilateurFramesISA()

    def auditer(self, texte: str) -> AuditMethodologique:
        dec = self.decodeur.decoder(texte)
        clean = dec.texte_normalise
        comp = self.compilateur.compiler(clean)
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", clean) if s.strip()]

        # --------------------------------------------------------------
        # 1. DÉCOUPAGE EN 5 STRATES ÉPISTÉMIQUES PAR PHRASE
        # --------------------------------------------------------------
        strates_list: List[Dict[str, str]] = []
        has_obs = False
        has_norm = False
        for i, s in enumerate(sents, 1):
            sub_c = self.compilateur.compiler(s)
            fr = sub_c.frames[0] if sub_c.frames else None
            st = fr.strate if fr else "OBS"
            note = ""
            if st == "OBS":
                has_obs = True
                # Vérifier si OBS partielle (pourcentage sans N / sans ligne de base)
                if re.search(r"\b\d+(?:[.,]\d+)?\s*%", s) and not re.search(r"\b(?:n\s*=|sur\s+\d+|base\s+de|par\s+heure|par\s+100|taux|population)\b", norm_ascii(s)):
                    note = "OBS_PARTIELLE (dénominateur/base manquant)"
                if sub_c.negations_partielles:
                    note = f"NEGATION_PARTIELLE ({sub_c.negations_partielles[0]['formule']} — jamais AUCUN)"
            elif st == "NORM":
                has_norm = True
            strates_list.append({"idx": f"P{i}", "strate": st, "note": note, "phrase": s})

        # --------------------------------------------------------------
        # 1B. EXTRACTION DES SOURCES CITÉES (POLYPHONIE — JAMAIS FAIT NU)
        # --------------------------------------------------------------
        sources_citees: List[Dict[str, str]] = []
        seen_src: Set[str] = set()
        for fr in comp.frames:
            if fr.source and fr.source != "AUTEUR":
                k = norm_ascii(fr.source)
                if k not in seen_src:
                    seen_src.add(k)
                    sources_citees.append({
                        "source": fr.source,
                        "enonce": fr.raw_clause[:110],
                        "statut": "ATTRIBUE_UNIQUEMENT (non fait nu)",
                    })
        for m_poly in _MID_POLYPHONIE_PAT.finditer(clean):
            raw_m = m_poly.group(1)
            prop = m_poly.group(2).strip()
            # Extraire le syntagme source avant le verbe de parole
            src_m = re.match(r"^(.+?)\s+(?:affirment?|montrent?|indiquent?|estiment?|d[eé]clarent?|sugg[eè]rent?)\b", raw_m, re.I)
            src_nom = src_m.group(1).strip() if src_m else raw_m[:40]
            k = norm_ascii(src_nom)
            if k not in seen_src:
                seen_src.add(k)
                est_jp = bool(_SOURCE_JUGE_PARTIE_PAT.search(raw_m))
                sources_citees.append({
                    "source": src_nom,
                    "enonce": prop[:110],
                    "statut": "JUGE_ET_PARTIE (auto-déclaration)" if est_jp else "SOURCE_CITEE (encapsulée)",
                })

        # --------------------------------------------------------------
        # 2. MATRICE DES 4 SAUTS ILLÉGAUX
        # --------------------------------------------------------------
        sauts: List[SautIllegal] = []
        low_all = norm_ascii(clean)

        # Saut 1 : Corrélation / Post hoc ("depuis le déploiement / l'interdiction..." -> hausse/baisse ou mesure normative)
        m_ph = re.search(r"\b(depuis\s+(?:l['’]|(?:le|la|les)\s+)[^,.;!?]{3,75}|apr[eè]s\s+(?:l['’]|(?:le|la|les)\s+)[^,.;!?]{3,65})", clean, re.I)
        if m_ph and re.search(r"\b(?:bondi|grimpe|augmente|progresse|baisse|chute|recule|diminue|donc|imposes?|urgent|etendre|ajustements?|cause|provoque)\b", low_all):
            sauts.append(SautIllegal(
                code="POST_HOC_CORRELATION_CAUSALITE",
                extrait=m_ph.group(1),
                explication="Glissement post hoc / ASSOCIE_A → CAUSER : une variation observée « depuis » une mesure ne prouve pas un lien causal sans groupe témoin ni contrôle des facteurs confondants.",
            ))

        # Saut 2 : Guillotine de Hume (OBS -> NORM via connecteur conclusif "donc / par conséquent / ainsi")
        if has_obs and has_norm and re.search(r"\b(?:donc|par\s+cons[eé]quent|ainsi|c'est\s+pourquoi|therefore|thus)\b", low_all):
            norm_s = next((x["phrase"] for x in strates_list if x["strate"] == "NORM"), clean)
            sauts.append(SautIllegal(
                code="GUILLOTINE_DE_HUME",
                extrait=norm_s[:120],
                explication="Guillotine de Hume (OBS → NORM) : le texte déduit une prescription (« il devient donc urgent / doivent être imposés ») à partir d'observations partielles sans déclarer ses prémisses de valeur ni peser les coûts/alternatives.",
            ))

        # Saut 3 : OBS(local/étroit) -> REGLE/EXTENSION(large/autre population) — Glissement de périmètre !
        obs_txt = " ".join(x["phrase"] for x in strates_list if x["strate"] == "OBS")
        norm_txt = " ".join(x["phrase"] for x in strates_list if x["strate"] in ("NORM", "EXT"))
        m_po = _PERIM_OBS_ETROIT.findall(obs_txt)
        m_pn = _PERIM_NORM_LARGE.findall(norm_txt or clean)
        if (m_po and m_pn) or (
            re.search(r"\b(?:dans\s+ce\s+quartier|une\s+fois|mon\s+voisin|sur\s+cet\s+[eé]chantillon|localement)\b", low_all)
            and re.search(r"\b(?:tous\s+les|toujours|jamais|partout|universellement|r[eè]gle\s+g[eé]n[eé]rale)\b", low_all)
        ):
            ext_p = f"OBS({', '.join(dict.fromkeys(m_po[:3]))}) → NORM({', '.join(dict.fromkeys(m_pn[:3]))})" if (m_po and m_pn) else clean[:110]
            sauts.append(SautIllegal(
                code="GLISSEMENT_PERIMETRE_OBS_VERS_GENERAL",
                extrait=ext_p,
                explication="Extrapolation de périmètre non justifiée : passage d'observations sur un public/cadre spécifique (ex. écoles pilotes, adolescents, études européennes) à une extension générale sur un autre public (ex. cégeps et universités).",
            ))

        # Saut 4 : DEF ou NORM maquillée syntaxiquement en OBS
        if _VAR_FIGEE_PAT.search(clean) and re.search(r"\b(?:doit|doivent|faut|est|sont|urgent)\b", low_all):
            m_vf = _VAR_FIGEE_PAT.search(clean)
            sauts.append(SautIllegal(
                code="DEF_NORM_MAQUILLEE_EN_OBS",
                extrait=m_vf.group(0) if m_vf else "",
                explication="Jugement normatif (« indispensables / seul choix ») injecté comme s'il s'agissait d'une propriété observable objective.",
            ))

        # --------------------------------------------------------------
        # 3. SCANNER DES ANGLES MORTS (CE QUI EST ABSENT / BIAISÉ DANS LE TEXTE)
        # --------------------------------------------------------------
        angles: List[AngleMort] = []

        # Angle mort 1 : Dénominateur / échelle / ligne de base manquante (% OU saut absolu en points sans base/N/témoin)
        m_pct = re.search(r"\b(\d+(?:[.,]\d+)?\s*(?:%|points?))", clean, re.I)
        if m_pct and not re.search(r"\b(?:n\s*=|sur\s+\d+|base\s+de|t[eé]moin|contr[oô]le|par\s+heure|par\s+\d+|effectif)\b", low_all):
            angles.append(AngleMort(
                code="DENOMINATEUR_MANQUANT",
                extrait=m_pct.group(1),
                explication=f"Variation chiffrée ({m_pct.group(1)}) sans taille d'échantillon N, sans échelle/base de départ (sur 20 ? sur 100 ?), ni groupe témoin comparable.",
            ))

        # Angle mort 1B : Biais de survie / sélection (exclut les décrocheurs, non-répondants ou sites pilotes volontaires)
        surv_hits = list(dict.fromkeys(m.group(1).strip() for m in _BIAIS_SURVIE_SELECTION_PAT.finditer(clean)))
        if surv_hits:
            ext_s = " ; ".join(surv_hits[:2])
            angles.append(AngleMort(
                code="BIAIS_SURVIE_SELECTION",
                extrait=ext_s,
                explication=f"Biais de survie / sélection (« {ext_s} ») : mesurer une moyenne uniquement sur ceux qui ont terminé/resté ou sur des sites pilotes volontaires exclut les abandons et gonfle artificiellement le résultat.",
            ))

        # Angle mort 1C : Source juge et partie / auto-déclaration biaisée (polyphonie)
        m_jp = _SOURCE_JUGE_PARTIE_PAT.search(clean)
        if m_jp:
            angles.append(AngleMort(
                code="SOURCE_JUGE_ET_PARTIE",
                extrait=m_jp.group(1)[:110],
                explication=f"Source juge et partie / auto-évaluation (« {m_jp.group(1)[:85]} ») : l'acteur qui applique la mesure évalue lui-même son acceptation, sans enquête anonyme indépendante.",
            ))

        # Angle mort 1D : Glissement de variable / mécanisme (juxtaposition par "par ailleurs / de plus" de 2 variables causales distinctes)
        m_v1 = re.search(r"\b(sommeil|dorment|dormir|sante\s+mentale|anxiete|stress)\b", low_all)
        m_v2 = re.search(r"\b(mathematiques|notes?|moyenne|classe|echec\s+scolaire|productivite|ventes?)\b", low_all)
        if m_v1 and m_v2 and re.search(r"\b(?:par\s+ailleurs|de\s+plus|en\s+outre|moreover|furthermore)\b", low_all):
            angles.append(AngleMort(
                code="GLISSEMENT_VARIABLE_MECANISME",
                extrait=f"variable « {m_v2.group(1)} » juxtaposée à « {m_v1.group(1)} »",
                explication=f"Glissement de mécanisme : juxtapose deux phénomènes distincts (« {m_v2.group(1)} » et « {m_v1.group(1)} ») dans la même conclusion sans prouver que la mesure agit sur la seconde variable.",
            ))

        # Angle mort 2 : Variable figée ("indispensables", "inévitable", "seul choix")
        m_vf = _VAR_FIGEE_PAT.search(clean)
        if m_vf:
            angles.append(AngleMort(
                code="VARIABLE_FIGEE",
                extrait=m_vf.group(0),
                explication=f"Traite un choix modifiable comme une constante naturelle immuable (« {m_vf.group(0)} »), occultant les degrés de liberté et alternatives.",
            ))

        # Angle mort 3 : Asymétrie d'agentivité (passif sans agent ou nominalisation sans acteur)
        m_ag = _PASSIF_SANS_AGENT_PAT.search(clean) or _NOMINALISATION_SANS_ACTEUR_PAT.search(clean)
        if m_ag:
            angles.append(AngleMort(
                code="ASYMETRIE_AGENTIVITE",
                extrait=m_ag.group(0),
                explication=f"Effacement d'agent (« {m_ag.group(0)} ») : qui décide, qui impose, qui porte la responsabilité et qui paie le coût ?",
            ))

        # Angle mort 4 : Glissement d'échelle (macro -> micro ou micro -> macro)
        m_ec = _GLISSEMENT_ECHELLE_PAT.search(clean)
        if m_ec:
            angles.append(AngleMort(
                code="GLISSEMENT_ECHELLE",
                extrait=m_ec.group(0)[:90],
                explication="Glissement d'échelle (erreur écologique macro→micro ou erreur de composition micro→macro).",
            ))

        # Angle mort 5 : Fenêtre temporelle tronquée ("depuis X" sans point de comparaison avant X)
        if m_ph and not re.search(r"\b(?:compar[eé]\s+[àa]|sur\s+les\s+\d+\s+derni[eè]res\s+ann[eé]es|tendance\s+historique|avant\s+le\s+d[eé]ploiement)\b", low_all):
            angles.append(AngleMort(
                code="FENETRE_TEMPORELLE_TRONQUEE",
                extrait=m_ph.group(1),
                explication="Tendance évaluée à partir d'un point de départ choisi (« depuis… ») sans montrer la variance historique antérieure.",
            ))

        # Angle mort 6 : Critère de succès non falsifiable ("pour garantir la sécurité" sans seuil mesurable)
        m_nf = _CRITERE_NON_FALSIF_PAT.search(clean)
        if m_nf and not re.search(r"\b(?:seuil\s+de|objectif\s+de\s+\d+|mesur[eé]\s+par|crit[eè]re\s+d'[eé]chec)\b", low_all):
            angles.append(AngleMort(
                code="CRITERE_NON_FALSIFIABLE",
                extrait=m_nf.group(0),
                explication=f"Objectif formulé de façon non falsifiable (« {m_nf.group(0)} ») : aucune métrique ni seuil observable ne permettrait de constater l'échec de la mesure.",
            ))

        # Angle mort 7 : Faux dilemme / polarisation binaire ("soit ... soit ...", "il n'y a que deux choix")
        m_fd = _FAUX_DILEMME_PAT.search(clean)
        if m_fd:
            angles.append(AngleMort(
                code="FAUX_DILEMME_POLARISATION",
                extrait=m_fd.group(1)[:110],
                explication=f"Faux dilemme / polarisation binaire (« {m_fd.group(1)[:85]} ») : réduit artificiellement l'espace des solutions à deux extrêmes en occultant les options intermédiaires.",
            ))

        # Angle mort 8 : Appel à la peur / catastrophisme sans probabilité ni scénario chiffré
        m_ap = _APPEL_PEUR_PAT.search(clean)
        if m_ap:
            angles.append(AngleMort(
                code="APPEL_PEUR_CATASTROPHISME",
                extrait=m_ap.group(1)[:110],
                explication=f"Appel à la peur / catastrophisme (« {m_ap.group(1)[:85]} ») : agite un scénario extrême sans estimer sa probabilité ni les garde-fous intermédiaires.",
            ))

        # Angle mort 9 : Cadrage émotionnel chargé (mots évaluatifs forts glissés dans l'argumentation)
        em_hits = list(dict.fromkeys(m.group(1).lower() for m in _CADRAGE_EMOTIONNEL_PAT.finditer(clean)))
        if em_hits:
            angles.append(AngleMort(
                code="CADRAGE_EMOTIONNEL_CHARGE",
                extrait=", ".join(em_hits[:4]),
                explication=f"Cadrage émotionnel chargé ({', '.join(em_hits[:4])}) : injecte un jugement affectif fort pour orienter le lecteur avant même la vérification des faits.",
            ))

        # Angle mort 10 : Autorité vague / source anonyme non vérifiable ("des études montrent", "tout le monde sait")
        m_av = _AUTORITE_VAGUE_PAT.search(clean)
        if m_av and not re.search(r"\b(?:19\d{2}|20\d{2}|etude\s+de\s+[A-Z]|universite\s+de|institut\s+|oms|insee|statistique\s+canada)\b", clean, re.I):
            angles.append(AngleMort(
                code="AUTORITE_VAGUE_ANONYME",
                extrait=m_av.group(1)[:100],
                explication=f"Autorité vague / anonyme (« {m_av.group(1)[:85]} ») : invoque des études ou experts non nommés, sans référence, date ni protocole vérifiable.",
            ))

        # --------------------------------------------------------------
        # 3B. FIL ARGUMENTATIF MULTI-PARAGRAPHES (TEXTE LONG >= 2 PARAGRAPHES)
        # --------------------------------------------------------------
        raw_paras = [p.strip() for p in re.split(r"\n\s*\n+", (texte or "").strip()) if len(p.strip()) >= 25]
        plan_paras: List[Dict[str, str]] = []
        if len(raw_paras) >= 2:
            for pi, ptxt in enumerate(raw_paras, 1):
                p_clean = self.decodeur.decoder(ptxt).texte_normalise
                p_comp = self.compilateur.compiler(p_clean)
                st_counts: Dict[str, int] = {}
                for fr in p_comp.frames:
                    st_counts[fr.strate] = st_counts.get(fr.strate, 0) + 1
                if "NORM" in st_counts:
                    role_p = "PRESCRIPTION_NORM"
                elif "EXT" in st_counts:
                    role_p = "PROJECTION_EXT"
                elif "MEC" in st_counts:
                    role_p = "MECANISME_MEC"
                elif "DEF" in st_counts:
                    role_p = "DEFINITION_DEF"
                else:
                    role_p = "CONSTAT_OBS"
                p_sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", p_clean) if s.strip()]
                lead = p_sents[0][:145] if p_sents else p_clean[:145]
                plan_paras.append({
                    "para": f"§{pi}",
                    "role": role_p,
                    "resume": lead,
                })

        # --------------------------------------------------------------
        # 4. GÉNÉRATEUR AUTOMATIQUE DE CONTRE-EXEMPLE MINIMAL (POPPER)
        # --------------------------------------------------------------
        contre_ex: List[str] = []
        if any(a.code == "BIAIS_SURVIE_SELECTION" for a in angles):
            contre_ex.append(
                "Contre-exemple minimal OBS (biais de survie) : réintégrer dans la moyenne les individus exclus/abandons — si la moyenne n'augmente plus (ou baisse), l'effet annoncé était un artefact de sélection."
            )
        if any(s.code == "POST_HOC_CORRELATION_CAUSALITE" for s in sauts) or any(a.code == "DENOMINATEUR_MANQUANT" for a in angles):
            contre_ex.append(
                "Contre-exemple minimal OBS (témoin / dénominateur) : observer une variation identique dans un groupe témoin SANS la mesure, ou constater une baisse du taux rapporté au dénominateur complet (N / exposition)."
            )
        if any(s.code == "GLISSEMENT_PERIMETRE_OBS_VERS_GENERAL" for s in sauts):
            contre_ex.append(
                "Contre-exemple minimal OBS (périmètre) : un essai contrôlé sur la population cible visée (ex. cégep/université) montrant un effet nul ou négatif casse l'extrapolation."
            )
        if not contre_ex:
            for fr in comp.frames:
                if fr.primitive in ("CAUSER", "DECLENCHER", "OBLIGER", "AUGMENTER", "DIMINUER") or fr.quantif == "UNIVERSEL":
                    contre_ex.append(
                        f"Pour falsifier {fr.fid} (« {fr.raw_clause[:80]} »), il suffit d'un seul cas OBS vérifié dans le même périmètre où la condition est présente (+1) et l'effet annoncé absent (-1)."
                    )
                    break
        if not contre_ex:
            contre_ex.append("Pour falsifier la thèse principale, produire un cas OBS daté dans le même périmètre contredisant directement sa prédiction mesurable.")

        return AuditMethodologique(
            texte=clean,
            strates_par_phrase=strates_list,
            sources_citees=sources_citees,
            negations_partielles=comp.negations_partielles,
            sauts_illegaux=sauts,
            angles_morts=angles,
            contre_exemples_minimaux=contre_ex,
            compilation=comp,
            plan_paragraphes=plan_paras,
        )

    # ------------------------------------------------------------------
    # 5. ARBITRE MULTI-SOURCES EN 4 CLASSES EXACTES (CAS 4 !)
    # ------------------------------------------------------------------

    def arbitrer_sources(self, src_a: SourceEnonce, src_b: SourceEnonce) -> ArbitrageMultiSources:
        pa = _extract_perimetre_struct(src_a.date, src_a.perimetre, src_a.texte)
        pb = _extract_perimetre_struct(src_b.date, src_b.perimetre, src_b.texte)

        # 1. Vérifier ÉQUIVOCATION (même terme, deux définitions DEF incompatibles)
        ma_def = _EQUI_DEF_PAT.search(src_a.texte)
        mb_def = _EQUI_DEF_PAT.search(src_b.texte)
        if ma_def and mb_def and norm_ascii(ma_def.group(1)) == norm_ascii(mb_def.group(1)):
            if norm_ascii(ma_def.group(2)) != norm_ascii(mb_def.group(2)):
                return ArbitrageMultiSources(
                    source_a=src_a.nom,
                    source_b=src_b.nom,
                    verdict="EQUIVOCATION",
                    explication=f"Faux conflit terminologique : les deux sources définissent « {ma_def.group(1)} » de façon incompatible.",
                    details={"def_a": ma_def.group(2), "def_b": mb_def.group(2)},
                )

        # 2. Vérifier DÉCALAGE DE PÉRIMÈTRE (espèce/population différente, lieu différent, ou fenêtre/cohorte disjointe)
        diff_espece = bool(pa["especes"] and pb["especes"] and not (pa["especes"] & pb["especes"]))
        diff_lieu = bool(pa["lieux"] and pb["lieux"] and not (pa["lieux"] & pb["lieux"]))
        diff_cohorte = bool(pa["cohortes"] and pb["cohortes"] and not (pa["cohortes"] & pb["cohortes"]))
        diff_annee = bool(pa["annees"] and pb["annees"] and not (pa["annees"] & pb["annees"]))

        if diff_espece or diff_lieu or diff_cohorte or (diff_annee and not (pa["cohortes"] & pb["cohortes"])):
            raisons = []
            if diff_espece:
                raisons.append(f"population/espèce ({sorted(pa['especes'])} vs {sorted(pb['especes'])})")
            if diff_lieu:
                raisons.append(f"lieu ({sorted(pa['lieux'])} vs {sorted(pb['lieux'])})")
            if diff_cohorte:
                raisons.append(f"cohorte ({sorted(pa['cohortes'])} vs {sorted(pb['cohortes'])})")
            if diff_annee:
                raisons.append(f"année ({sorted(pa['annees'])} vs {sorted(pb['annees'])})")
            return ArbitrageMultiSources(
                source_a=src_a.nom,
                source_b=src_b.nom,
                verdict="DECALAGE_PERIMETRE",
                explication=f"Pas une contradiction factuelle : décalage de périmètre sur {', '.join(raisons)}. Les deux résultats peuvent être simultanément vrais dans leurs domaines respectifs.",
                details={"ecarts": ", ".join(raisons)},
            )

        # 3. Vérifier CONFLIT D'OBJECTIF / DE PRÉMISSE (les deux sources optimisent deux métriques distinctes)
        ta = set(re.findall(r"[a-z]{3,}", norm_ascii(src_a.texte)))
        tb = set(re.findall(r"[a-z]{3,}", norm_ascii(src_b.texte)))
        mets_a = {m for m, ws in _OBJ_METRICS.items() if ta & ws}
        mets_b = {m for m, ws in _OBJ_METRICS.items() if tb & ws}
        if mets_a and mets_b and not (mets_a & mets_b):
            return ArbitrageMultiSources(
                source_a=src_a.nom,
                source_b=src_b.nom,
                verdict="CONFLIT_OBJECTIF",
                explication=f"Divergence normative normale : {src_a.nom} optimise {sorted(mets_a)} tandis que {src_b.nom} optimise {sorted(mets_b)}.",
                details={"objectif_a": str(sorted(mets_a)), "objectif_b": str(sorted(mets_b))},
            )

        # 4. Vérifier CONTRADICTION FACTUELLE PURE (même périmètre, même fenêtre, valeurs ou polarités incompatibles)
        sig_a, pct_a = _extract_effets_numeriques(src_a.texte)
        sig_b, pct_b = _extract_effets_numeriques(src_b.texte)
        incompat_val = (sig_a != sig_b) or (pct_a is not None and pct_b is not None and abs(pct_a - pct_b) >= 15.0)
        if incompat_val:
            return ArbitrageMultiSources(
                source_a=src_a.nom,
                source_b=src_b.nom,
                verdict="CONTRADICTION_FACTUELLE_PURE",
                explication=(
                    f"Contradiction factuelle pure sur le même périmètre ({src_a.perimetre or 'commun'}, {src_a.date or 'même fenêtre'}) : "
                    f"{src_a.nom} ({sig_a:+d}, {pct_a}%) vs {src_b.nom} ({sig_b:+d}, {pct_b}%). Au moins une source est fausse ou biaisée."
                ),
                details={"perimetre_commun": src_a.perimetre or src_b.perimetre, "val_a": str(pct_a), "val_b": str(pct_b)},
            )

        return ArbitrageMultiSources(
            source_a=src_a.nom,
            source_b=src_b.nom,
            verdict="COMPATIBLE",
            explication="Les deux sources sont cohérentes sur le même périmètre.",
        )

    def formater_audit(self, aud: AuditMethodologique) -> str:
        lines = ["🔬 **Audit Méthodologique ISA V3 (Niveau 5 → 6 · 0 token)**"]
        if aud.plan_paragraphes:
            lines.append(f"**0. Fil argumentatif multi-paragraphes ({len(aud.plan_paragraphes)} §)** :")
            for pp in aud.plan_paragraphes:
                lines.append(f"  • `{pp['para']}` [`{pp['role']}`] : {pp['resume']}")
        lines.append("**1. Strates épistémiques (OBS / DEF / MEC / EXT / NORM)** :")
        for sp in aud.strates_par_phrase:
            nt = f" — *{sp['note']}*" if sp["note"] else ""
            lines.append(f"  • `{sp['idx']}` [`{sp['strate']}`]{nt} : {sp['phrase']}")
        if aud.sources_citees:
            lines.append(f"**1B. Sources citées / polyphonie ({len(aud.sources_citees)})** :")
            for sc in aud.sources_citees:
                lines.append(f"  • `{sc['source']}` [`{sc['statut']}`] → « {sc['enonce']} »")
        if aud.sauts_illegaux:
            lines.append(f"**2. Sauts illégaux détectés ({len(aud.sauts_illegaux)})** :")
            for s in aud.sauts_illegaux:
                lines.append(f"  • `{s.code}` (« {s.extrait} ») : {s.explication}")
        if aud.angles_morts:
            lines.append(f"**3. Angles morts détectés ({len(aud.angles_morts)})** :")
            for a in aud.angles_morts:
                lines.append(f"  • `{a.code}` (« {a.extrait} ») : {a.explication}")
        if aud.contre_exemples_minimaux:
            lines.append("**4. Contre-exemple(s) minimal(aux) de falsification** :")
            for ce in aud.contre_exemples_minimaux:
                lines.append(f"  • {ce}")
        return "\n".join(lines)
