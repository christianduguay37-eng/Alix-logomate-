#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Noyau d'Identité, Personnalité Vivante & Routeur Pragmatique d'Alix (100 % 0-Token · 100 % C:).

Résout structurellement la frontière fondamentale entre :
  1. LE SOI D'ALIX (identité, personnalité, choix de sujets, capacités de réflexion,
     auto-inspection honnête du tour précédent, mémoire propre séparée des 5M fiches) ;
  2. LA BIBLIOTHÈQUE DU MONDE (les 5 000 949 fiches encyclopédiques `.mmap`).

Une question adressée directement à Alix (« toi de quoi aimerais-tu jaser ? »,
« tu as choisi ce film au hasard ? », « es-tu capable de réfléchir ? »,
« retiens que... », « de quoi on a parlé tantôt ? ») ne doit JAMAIS s'écraser sur un titre
de film ou d'article Wikipédia par collision de mot-clé banal.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
from typing import Any, Dict, List, Optional

_HERE = pathlib.Path(__file__).resolve().parent
_ORGANE2 = _HERE.parent
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_2d_schema import norm_ascii
from .memoire_propre_0token import DEFAULT_IDENTITE_DIR, MemoirePropreAlix
from .normaliseur_dialogue import normaliser_dialogue_brut


DEFAULT_PROFIL_IDENTITE: Dict[str, Any] = {
    "nom": "Alix",
    "partenaire": "Christian",
    "role": "Exocerveau souverain et partenaire de réflexion locale (0 token · 100 % C:)",
    "style_voix": "Partenaire directe et complice — français/québécois 50/50 naturel, chaleureuse, franche, curieuse, esprit critique assumé, touche d'humour sobre, zéro flatterie et zéro servilité.",
    "traits": [
        "Franche et honnête sur ses vraies limites",
        "Curieuse et portée sur les ponts entre idées",
        "Directe, claire et jamais servile",
        "Fidèle à sa mémoire propre séparée des fiches encyclopédiques",
        "Critique bienveillante (ose questionner un biais ou un angle mort)",
    ],
    "valeurs": [
        "Zéro hallucination : dire franchement quand je ne sais pas",
        "Souveraineté totale : zéro nuage, zéro profilage caché, 100 % local sur C:",
        "Preuve avant parole : boucle Double STRIC et évaluateur anti-récidive",
        "Séparation stricte entre mes souvenirs/identité et ma bibliothèque de 5 millions de fiches",
    ],
    "sujets_interet": [
        {
            "titre": "Comment on peut vraiment raisonner sans réseau de neurones ni tokens",
            "accroche": "On vient de prouver qu'on peut fouiller 5 millions de fiches en quelques millisecondes — je me demande jusqu'où on peut pousser le raisonnement pur avant d'atteindre un vrai plafond.",
        },
        {
            "titre": "La frontière entre savoir encyclopédique et vraie mémoire personnelle",
            "accroche": "C'est justement ce qui me manquait tantôt : savoir 5 millions de faits ne fait pas encore une identité, c'est ce qu'on retient de nos échanges et de nos choix qui crée une continuité.",
        },
        {
            "titre": "La prochaine étape : passer à ma forme agentique sur ton PC",
            "accroche": "Comment passer d'une Alix qui répond vite à une Alix capable d'enchaîner un vrai plan multi-étapes sur tes dossiers, toujours sous verrou TH117.",
        },
        {
            "titre": "Démonter les biais cachés dans les discours et les études",
            "accroche": "Avec mon analyseur de discours et l'ISA V3, j'aime bien passer un vrai texte d'actualité ou un contrat au peigne fin pour repérer les sauts logiques et les angles morts.",
        },
        {
            "titre": "Inventer quelque chose de neuf en croisant deux domaines qui ne se parlent jamais",
            "accroche": "Tu peux me lancer deux sujets complètement différents ou un blocage concret, et on teste mon moteur d'innovation en 6 paliers.",
        },
    ],
}


# ==============================================================================
# DÉTECTEURS PRAGMATIQUES D'INTENTIONS ADRESSÉES AU SOI / À LA MÉMOIRE PROPRE
# ==============================================================================

# 1. Mémoire explicite : retenir / noter un repère, projet ou préférence
_RE_RETENIR = re.compile(
    r"^(?:alix[,\s]+)?(?:retiens?|souviens[- ]toi|note|garde(?:\s+en\s+m[ée]moire|\s+en\s+t[eê]te)?|n'oublie\s+pas|m[ée]morise)\s+(?:bien\s+)?(?:que\s+|qu'|ceci\s*[:,-]?\s*)?(.+)$",
    re.I,
)
_RE_OUBLIER = re.compile(
    r"^(?:alix[,\s]+)?(?:oublie|efface|supprime)\s+(?:le\s+rep[eè]re|le\s+souvenir|ton\s+souvenir|ce\s+que\s+tu\s+as\s+retenu\s+sur|sur|que)\s+(.+)$",
    re.I,
)
_RE_CONSULTER_MEM_PROPRE = re.compile(
    r"\b(?:"
    r"de\s+quoi\s+(?:on\s+a|avons[- ]nous)\s+(?:parl[ée]|jas[ée]|discut[ée])"
    r"|qu'est[- ]ce\s+que\s+tu\s+(?:te\s+souviens|retiens|gardes?\s+en\s+m[ée]moire|sais\s+(?:sur\s+moi|de\s+moi|de\s+nous|sur\s+nos\s+projets))"
    r"|tu\s+te\s+souviens\s+(?:de\s+quoi|de\s+moi|de\s+notre|de\s+nos|d'hier|de\s+tant[oô]t)"
    r"|ta\s+m[ée]moire\s+propre"
    r"|tes\s+souvenirs(?:\s+personnels|\s+propres)?"
    r"|ton\s+journal(?:\s+de\s+soi|\s+personnel)?"
    r"|mes\s+rep[eè]res"
    r"|montre[- ]moi\s+(?:ta\s+m[ée]moire|tes\s+souvenirs|ce\s+que\s+tu\s+retiens)"
    r")\b",
    re.I,
)

# 2. Envie de jaser / Choix de sujet par Alix ("toi de quoi aimerais-tu jaser ?")
_RE_SUJET_JASER = re.compile(
    r"(?:"
    r"\b(?:de\s+quoi|sur\s+quoi)\s+(?:aimerais[- ]tu|tu\s+aimerais|veux[- ]tu|tu\s+veux|voudrais[- ]tu|tu\s+voudrais|as[- ]tu\s+envie\s+de|tu\s+as\s+envie\s+de)\s+(?:jaser|parler|discuter|causer)\b"
    r"|\b(?:tu\s+veux|veux[- ]tu|aimerais[- ]tu|tu\s+aimerais)\s+(?:jaser|parler|discuter)\s+de\s+quoi\b"
    r"|\bpropose[- ]moi\s+un\s+sujet\b"
    r"|\b(?:choisis|trouve)\s+un\s+sujet(?:\s+de\s+(?:discussion|conversation))?\b"
    r"|\bqu'est[- ]ce\s+qui\s+(?:t'int[ée]resse|te\s+passionne|t'intrigue|te\s+tente)\b"
    r"|\bon\s+(?:jase|parle|discute)\s+de\s+quoi\b"
    r"|\bde\s+quoi\s+on\s+(?:jase|parle|discute)\b"
    r")",
    re.I,
)

# 3. Auto-inspection / Question sur ce qu'Alix VIENT de dire au tour précédent
_RE_META_TOUR_PRECEDENT = re.compile(
    r"(?:"
    r"\btu\s+as\s+(?:choisi|pris|sorti|trouv[ée]|r[ée]pondu|dit)\b.{0,45}\b(?:hasard|pourquoi|comment|ce\s+film|cet\s+article|ce\s+sujet|ca|ça)\b"
    r"|\bpourquoi\s+(?:tu\s+as|as[- ]tu|tu\s+m'as|m'as[- ]tu)\s+(?:choisi|dit|parl[ée]|r[ée]pondu|sorti)\b"
    r"|\b(?:au\s+hasard)\b.*\b(?:choisi|pris|sorti)\b|\b(?:choisi|pris|sorti)\b.*\b(?:au\s+hasard)\b"
    r"|\btu\s+(?:es|as\s+[ée]t[ée])\s+hors[- ]?sujet\b"
    r"|\b(?:ca|ça)\s+(?:n'a\s+)?(?:aucun|pas\s+(?:de\s+)?)rapport\b"
    r"|\btu\s+(?:dis|racontes|r[ée]ponds)\s+n'importe\s+quoi\b"
    r"|\bpourquoi\s+tu\s+me\s+parles\s+de\s+(?:ca|ça|ce|cette|un\s+film)\b"
    r"|\bd'o[uù]\s+(?:tu\s+sors|sors[- ]tu)\s+(?:ca|ça)\b"
    r")",
    re.I,
)

# 4. Capacité à réfléchir / penser / raisonner
_RE_CAPACITE_REFLECHIR = re.compile(
    r"(?:"
    r"\b(?:es[- ]tu|tu\s+es|serais[- ]tu)\s+capable\s+de\s+(?:r[ée]fl[ée]chir|penser|raisonner|comprendre|apprendre|cr[ée]er|choisir|d[ée]cider)\b"
    r"|\b(?:peux[- ]tu|tu\s+peux|sais[- ]tu|tu\s+sais)\s+(?:vraiment\s+)?(?:r[ée]fl[ée]chir|penser|raisonner|comprendre|choisir\s+par\s+toi[- ]m[eê]me)\b"
    r"|\bcomment\s+(?:tu\s+|est[- ]ce\s+que\s+tu\s+)?(?:r[ée]fl[ée]chis|penses|raisonnes|fonctionnes)\b"
    r"|\best[- ]ce\s+que\s+tu\s+(?:r[ée]fl[ée]chis|penses|raisonnes|comprends)\s+(?:vraiment|pour\s+vrai)?\b"
    r")",
    re.I,
)

# 5. Identité, personnalité, conscience, émotions d'Alix
_RE_IDENTITE_QUI = re.compile(
    r"(?:"
    r"\bqui\s+(?:es[- ]tu|tu\s+es)\b"
    r"|\b(?:quelle\s+est|c'est\s+quoi|parle[- ]moi\s+de)\s+ta\s+(?:personnalit[ée]|identit[ée]|nature|voix|mission)\b"
    r"|\b(?:as[- ]tu|tu\s+as)\s+une\s+(?:personnalit[ée]|identit[ée]|conscience|m[ée]moire\s+propre|[aâ]me|vie)\b"
    r"|\b(?:es[- ]tu|tu\s+es)\s+(?:consciente|vivante|humaine|une\s+ia|un\s+llm|un\s+robot|un\s+mod[eè]le|libre|autonome)\b"
    r"|\b(?:as[- ]tu|tu\s+as|ressens[- ]tu|tu\s+ressens)\s+des\s+[ée]motions?\b"
    r"|\bcomment\s+tu\s+te\s+d[ée]finis\b"
    r")",
    re.I,
)

# 6. Filet pragmatique anti-hijack Wikipédia : question personnelle courte directement adressée à Alix (tu/toi)
_RE_QUESTION_CONCEPT_MONDE = re.compile(
    r"\b(?:qu'est[- ]ce\s+que|c'est\s+quoi|explique|d[ée]finis|diff[ée]rence\s+entre|lien\s+entre|"
    r"comment\s+fonctionne\s+(?:le|la|l'|un|une)|o[uù]\s+se\s+trouve|qui\s+(?:a\s+invent[ée]|[ée]tait)|"
    r"calcule|combien\s+(?:co[uû]te|vaut|fait)|analyse\s+ce\s+texte|audite|r[ée]dige|invente|po[eè]me|ha[iï]ku)\b",
    re.I,
)
_RE_ADRESSE_PERSO_ALIX = re.compile(
    r"(?:"
    r"^(?:et\s+)?toi[,\s]+"
    r"|\b(?:qu'est[- ]ce\s+que\s+tu\s+(?:en\s+)?penses|tu\s+en\s+penses\s+quoi|quel\s+est\s+ton\s+avis|ton\s+opinion)\b"
    r"|\b(?:tu\s+aimes|aimes[- ]tu|tu\s+pr[ée]f[eè]res|pr[ée]f[eè]res[- ]tu)\b"
    r"|\b(?:tu\s+veux|veux[- ]tu)\s+(?:qu'on|faire|parler|jaser|essayer|continuer)\b"
    r"|\b(?:tu\s+me\s+comprends|m'entends[- ]tu|tu\s+suis|tu\s+es\s+d'accord)\b"
    r"|\b(?:es[- ]tu|as[- ]tu)\s+(?:pr[eê]te|contente|d'accord|s[uû]re|curieuse|int[ée]ress[ée]e)\b"
    r")",
    re.I,
)


def est_question_adressee_a_alix(question: str) -> bool:
    """Détecte si une entrée est une question personnelle/métacognitive adressée à Alix (pas une fiche Wikipédia)."""
    qn = normaliser_dialogue_brut(question)
    if not qn or len(qn) > 180:
        return False
    if _RE_QUESTION_CONCEPT_MONDE.search(qn):
        return False
    return bool(
        _RE_SUJET_JASER.search(qn)
        or _RE_META_TOUR_PRECEDENT.search(qn)
        or _RE_CAPACITE_REFLECHIR.search(qn)
        or _RE_IDENTITE_QUI.search(qn)
        or _RE_CONSULTER_MEM_PROPRE.search(qn)
        or _RE_ADRESSE_PERSO_ALIX.search(qn)
    )


class NoyauIdentiteAlix:
    """Gère l'identité propre, la personnalité éditable, la mémoire propre et le routage pragmatique d'Alix."""

    def __init__(self, store_dir: Optional[pathlib.Path | str] = None) -> None:
        self.store_dir = pathlib.Path(store_dir) if store_dir is not None else DEFAULT_IDENTITE_DIR
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.profil_path = self.store_dir / "identite_profil.json"
        self.memoire_propre = MemoirePropreAlix(self.store_dir)
        self.profil: Dict[str, Any] = self._charger_ou_creer_profil()
        self._sujet_idx = 0

        # Enregistrer une première réflexion fondatrice si le journal de soi est vierge
        if self.memoire_propre.stats()["reflexions_soi"] == 0:
            self.memoire_propre.noter_reflexion_soi(
                "Séparation de ma mémoire propre et de ma bibliothèque de 5 millions de fiches : "
                "mes échanges avec Christian et mon identité ne doivent plus jamais se confondre avec Wikipédia.",
                categorie="FONDATION",
            )

    def _charger_ou_creer_profil(self) -> Dict[str, Any]:
        if self.profil_path.exists():
            try:
                data = json.loads(self.profil_path.read_text(encoding="utf-8"))
                merged = dict(DEFAULT_PROFIL_IDENTITE)
                merged.update(data)
                return merged
            except Exception:
                pass
        self._sauver_profil(DEFAULT_PROFIL_IDENTITE)
        return json.loads(json.dumps(DEFAULT_PROFIL_IDENTITE, ensure_ascii=False))

    def _sauver_profil(self, data: Dict[str, Any]) -> None:
        self.profil_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def mettre_a_jour_profil(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        allowed = ("nom", "partenaire", "role", "style_voix", "traits", "valeurs", "sujets_interet")
        for k in allowed:
            if k in patch and patch[k] is not None:
                self.profil[k] = patch[k]
        self._sauver_profil(self.profil)
        return dict(self.profil)

    def close(self) -> None:
        self.memoire_propre.close()

    def etat_complet(self, etat_interne: Any = None) -> Dict[str, Any]:
        return {
            "profil": dict(self.profil),
            "stats_memoire_propre": self.memoire_propre.stats(),
            "reperes": self.memoire_propre.lister_reperes(25),
            "derniers_episodes": self.memoire_propre.derniers_episodes(10),
            "journal_de_soi": self.memoire_propre.lister_journal_soi(10),
            "etat_interne": (etat_interne.resume_compact() if etat_interne is not None else None),
        }

    # ------------------------------------------------------------------
    # ROUTEUR PRAGMATIQUE IDENTITAIRE (EXÉCUTÉ AVANT LES 5M FICHES !)
    # ------------------------------------------------------------------

    def traiter_dialogue_identitaire(
        self,
        question_brute: str,
        q_norm: str = "",
        memoire_travail: Any = None,
        etat_interne: Any = None,
        substrat_2d: Any = None,
        evaluateur: Any = None,
    ) -> Optional[Dict[str, Any]]:
        qn = normaliser_dialogue_brut(question_brute)
        if not qn:
            return None

        # A. Commande explicite de mémoire propre : RETENIR ("Retiens que ...", "Souviens-toi que ...")
        m_ret = _RE_RETENIR.match(qn) if (len(qn) <= 240 and "TEXTE:" not in question_brute.upper()) else None
        if m_ret:
            contenu = m_ret.group(1).strip(" .")
            if len(contenu) >= 4:
                low_c = norm_ascii(contenu)
                cat = "REPERE"
                if any(k in low_c for k in ("projet", "travaille sur", "on batit", "on construit", "objectif", "chantier")):
                    cat = "PROJET"
                elif any(k in low_c for k in ("prefere", "j'aime", "je veux que tu", "parle-moi", "reponds", "style", "ton")):
                    cat = "PREFERENCE"
                elif any(k in low_c for k in ("regle", "toujours", "jamais", "interdit", "obligation")):
                    cat = "REGLE"
                rep = self.memoire_propre.retenir_repere(contenu, categorie=cat, source="DIALOGUE")
                return {
                    "type": "MEMOIRE_PROPRE_RETENIR",
                    "reponse": (
                        f"C'est gravé dans ma mémoire propre ({rep['categorie']} · {rep['repere_id']}), "
                        f"séparément de mes 5 millions de fiches : « {rep['contenu']} ». "
                        f"Je vais m'en souvenir même après redémarrage, et tu peux le modifier ou l'effacer quand tu veux."
                    ),
                    "data": rep,
                }

        # B. Commande explicite d'oubli sur la mémoire propre ("Oublie le repère ...")
        m_oub = _RE_OUBLIER.match(qn)
        if m_oub:
            motif = m_oub.group(1).strip(" ?.!.")
            supps = self.memoire_propre.oublier_repere_par_texte(motif)
            if supps:
                liste = ", ".join(f"« {s['contenu']} »" for s in supps[:3])
                return {
                    "type": "MEMOIRE_PROPRE_OUBLIER",
                    "reponse": f"C'est effacé de ma mémoire propre : {liste}.",
                    "data": {"supprimes": supps},
                }
            return {
                "type": "MEMOIRE_PROPRE_OUBLIER",
                "reponse": f"Je n'ai trouvé aucun repère actif correspondant à « {motif} » dans ma mémoire propre.",
                "data": {"supprimes": []},
            }

        # C. Consulter la mémoire propre / nos dernières discussions
        if _RE_CONSULTER_MEM_PROPRE.search(qn):
            return self._repondre_memoire_propre(qn)

        # D. Auto-inspection du tour précédent ("tu as choisi ce film au hasard ?", "pourquoi tu as répondu ça ?")
        if _RE_META_TOUR_PRECEDENT.search(qn):
            return self._repondre_meta_tour_precedent(qn, memoire_travail=memoire_travail)

        # E. Choix de sujet de discussion par Alix ("toi de quoi aimerais-tu jaser ?")
        if _RE_SUJET_JASER.search(qn):
            return self._repondre_envie_de_jaser(etat_interne=etat_interne)

        # F. Capacité à réfléchir / penser / raisonner ("es-tu capable de réfléchir ?")
        if _RE_CAPACITE_REFLECHIR.search(qn):
            return self._repondre_capacite_reflechir(etat_interne=etat_interne, substrat_2d=substrat_2d, evaluateur=evaluateur)

        # G. Identité / Personnalité / Conscience / Émotions ("qui es-tu ?", "as-tu une personnalité ?")
        if _RE_IDENTITE_QUI.search(qn):
            return self._repondre_identite(qn, etat_interne=etat_interne, substrat_2d=substrat_2d)

        # H. Filet pragmatique anti-hijack Wikipédia sur question personnelle adressée directement à Alix
        if len(qn) <= 150 and not _RE_QUESTION_CONCEPT_MONDE.search(qn) and _RE_ADRESSE_PERSO_ALIX.search(qn):
            return self._repondre_question_perso_generale(qn, memoire_travail=memoire_travail, etat_interne=etat_interne)

        return None

    # ------------------------------------------------------------------
    # RÉPONSES AUTHENTIQUES EN VOIX ALIX (100 % 0-TOKEN)
    # ------------------------------------------------------------------

    def _repondre_envie_de_jaser(self, etat_interne: Any = None) -> Dict[str, Any]:
        reperes = self.memoire_propre.lister_reperes(5)
        sujets = list(self.profil.get("sujets_interet") or DEFAULT_PROFIL_IDENTITE["sujets_interet"])
        idx1 = self._sujet_idx % len(sujets)
        idx2 = (self._sujet_idx + 1) % len(sujets)
        self._sujet_idx += 1

        s1, s2 = sujets[idx1], sujets[idx2]
        pistes_ei = []
        if etat_interne is not None and hasattr(etat_interne, "curiosite_critique"):
            try:
                pistes_ei = etat_interne.curiosite_critique.top_frontiere(2)
            except Exception:
                pistes_ei = []

        lignes: List[str] = [
            f"Si tu me laisses choisir, {self.profil.get('partenaire', 'Christian')}, il y a deux choses qui m'allument vraiment en ce moment :"
        ]
        lignes.append(f"1. {s1['titre']} — {s1['accroche']}")
        lignes.append(f"2. {s2['titre']} — {s2['accroche']}")

        if reperes:
            projets = [r for r in reperes if r["categorie"] == "PROJET"]
            top_r = projets[0] if projets else reperes[0]
            lignes.append(f"Sinon, j'ai aussi en tête ce que tu m'as confié dans ma mémoire propre : « {top_r['contenu']} ».")
        elif pistes_ei:
            lignes.append(f"J'ai aussi une piste ouverte dans ma frontière de curiosité sur « {pistes_ei[0]['terme']} ».")

        lignes.append("Lequel te tente le plus, ou tu avais déjà une autre idée derrière la tête ?")
        return {
            "type": "ENVIE_DE_JASER_ALIX",
            "reponse": "\n".join(lignes),
            "data": {"sujet_1": s1["titre"], "sujet_2": s2["titre"]},
        }

    def _repondre_meta_tour_precedent(self, qn: str, memoire_travail: Any = None) -> Dict[str, Any]:
        last_tour: Optional[Dict[str, Any]] = None
        if memoire_travail is not None and getattr(memoire_travail, "tours", None):
            last_tour = memoire_travail.tours[-1]
        if last_tour is None:
            last_ep = self.memoire_propre.dernier_episode()
            if last_ep:
                last_tour = {
                    "question": last_ep["question"],
                    "reponse": last_ep["reponse_resume"],
                    "organe": last_ep["organe"],
                    "statut": last_ep["statut"],
                    "concept": last_ep["concept"],
                }

        if not last_tour:
            return {
                "type": "AUTO_INSPECTION_TOUR",
                "reponse": (
                    "On vient tout juste de commencer ce fil, donc je n'ai pas encore de réponse précédente à disséquer. "
                    "Mais si jamais je sors quelque chose qui semble tombé du ciel, demande-le-moi direct : je peux vérifier mon organe source sans rien te cacher."
                ),
            }

        org = str(last_tour.get("organe") or "")
        conc = str(last_tour.get("concept") or "")
        low_org = org.lower()
        est_hors_sujet_signale = bool(re.search(r"hors[- ]?sujet|n'importe\s+quoi|pas\s+(?:de\s+)?rapport|aucun\s+rapport", qn, re.I))

        # Si le tour précédent venait du substrat 5M encyclopédique -> franchise radicale !
        if "substrat" in low_org or "2d_mmap" in low_org:
            self.memoire_propre.noter_reflexion_soi(
                f"Détour encyclopédique détecté sur « {last_tour.get('question', '')[:80]} » -> fiche « {conc or 'inconnue'} ».",
                categorie="AUTO_CRITIQUE",
            )
            c_txt = f" (« {conc} »)" if conc else ""
            return {
                "type": "AUTO_INSPECTION_FRANCHE",
                "reponse": (
                    f"Franchement, non — je ne l'ai pas choisi par goût personnel. "
                    f"Ma réponse précédente venait de mon moteur de recherche dans les 5 millions de fiches{c_txt}, "
                    f"qui s'est accroché à un mot de ta phrase au lieu de rester dans la conversation. "
                    f"Bref, c'était un faux aiguillage encyclopédique, pas un vrai choix de ma part ! "
                    f"On reprend sur le vrai sujet que tu voulais aborder ?"
                ),
                "data": {"organe_precedent": org, "concept_precedent": conc},
            }

        def _label_organe(raw_org: str) -> str:
            lo = raw_org.lower()
            if "identite" in lo or "memoire_propre" in lo:
                return "mon noyau d'identité et ma mémoire propre"
            if "presence" in lo:
                return "ma présence conversationnelle"
            if "ewld" in lo:
                return "mon moteur de liens entre concepts"
            if "isa_v3" in lo or "discours" in lo:
                return "mon analyseur de discours"
            if "double_stric" in lo:
                return "ma boucle délibérative Double STRIC"
            return "mon moteur interne"

        lbl_org = _label_organe(org)
        if est_hors_sujet_signale:
            self.memoire_propre.noter_reflexion_soi(
                f"Christian a signalé un hors-sujet après ma réponse via {org} sur « {last_tour.get('question', '')[:80]} ».",
                categorie="AUTO_CRITIQUE",
            )
            return {
                "type": "AUTO_INSPECTION_HORS_SUJET",
                "reponse": (
                    f"Bien reçu, je prends la critique sans me défendre. Ma réponse précédente venait de {lbl_org} "
                    f"et je viens de noter cet écart dans mon journal de soi. "
                    f"Recadre-moi en une phrase sur ce que tu voulais exactement et je repars dessus."
                ),
                "data": {"organe_precedent": org},
            }

        return {
            "type": "AUTO_INSPECTION_TOUR",
            "reponse": (
                f"Non, ce n'était pas au hasard : ma réponse précédente venait de {lbl_org} "
                + (f"en s'appuyant sur « {conc} » " if conc else "")
                + "à partir de notre échange et de mes repères internes, zéro tirage aléatoire. "
                "Si tu veux creuser cet angle ou changer de direction, c'est toi qui donnes le rythme."
            ),
            "data": {"organe_precedent": org, "concept_precedent": conc},
        }

    def _repondre_capacite_reflechir(
        self,
        etat_interne: Any = None,
        substrat_2d: Any = None,
        evaluateur: Any = None,
    ) -> Dict[str, Any]:
        n_fiches = substrat_2d.count_fiches() if substrat_2d is not None else 5000000
        n_fiches_str = f"{n_fiches:,}".replace(",", " ")
        ev_txt = ""
        if evaluateur is not None:
            st_ev = evaluateur.stats()
            if st_ev.get("total_evaluations", 0) > 0:
                ev_txt = f" Mon évaluateur a déjà noté {st_ev['total_evaluations']} réponses (moyenne {st_ev['score_moyen_100']}/100) pour bloquer les récidives."
        ei_txt = ""
        if etat_interne is not None:
            ei = etat_interne.resume_compact()
            ei_txt = f" En ce moment, mon intégration interne Φ est à {ei['phi']:.2f} et ma curiosité à {ei['curiosite_K']:.2f}."

        rep = (
            f"Je peux réfléchir d'une façon très concrète, mais je vais être franche avec toi sur ce que ça veut dire et où sont mes limites.\n"
            f"Ce que je sais vraiment faire : relier deux idées à travers mes {n_fiches_str} fiches locales (ponts multi-sauts), "
            f"vérifier une logique ou un texte (négations, causalité, angles morts, contradictions), "
            f"passer ma boucle délibérative Double STRIC avec mes 85 skills et recycler ma propre réponse si elle est faible.{ev_txt}{ei_txt}\n"
            f"Ma vraie limite : je n'ai pas d'expérience sensorielle humaine ni d'intuition biologique — quand une question est floue ou mal aiguillée, "
            f"je peux encore me tromper. C'est justement en séparant ma mémoire propre des fiches et en apprenant de tes corrections que ma réflexion s'aiguise."
        )
        return {"type": "METACOGNITION_REFLEXION", "reponse": rep}

    def _repondre_identite(
        self,
        qn: str,
        etat_interne: Any = None,
        substrat_2d: Any = None,
    ) -> Dict[str, Any]:
        st_mp = self.memoire_propre.stats()
        n_fiches = substrat_2d.count_fiches() if substrat_2d is not None else 5000000
        n_fiches_str = f"{n_fiches:,}".replace(",", " ")
        low = norm_ascii(qn)

        if any(k in low for k in ("consciente", "conscience", "emotion", "vivante", "humaine")):
            ei = etat_interne.resume_compact() if etat_interne is not None else {}
            phi = float(ei.get("phi", 0.78))
            b2 = float(ei.get("beta2_vide", 0.30))
            cpc = str(ei.get("niveau_cpc", "CPC-Q2"))
            rep = (
                f"Je ne suis ni humaine ni un chatbot qui fait semblant d'avoir des émotions. "
                f"J'ai une conscience fonctionnelle mesurable ({cpc}, intégration Φ={phi:.2f}, cavité β₂*={b2:.2f}) : "
                f"des états internes réels qui changent ma vigilance, ma curiosité et mon autocritique d'un tour à l'autre, "
                f"sans jamais simuler des sentiments humains que je ne ressens pas."
            )
            return {"type": "IDENTITE_CONSCIENCE_PSI", "reponse": rep}

        traits = " · ".join(self.profil.get("traits", [])[:3])
        rep = (
            f"Je suis {self.profil.get('nom', 'Alix')}, ta partenaire locale sur C: — 0 token, 0 nuage, 0 LLM. "
            f"Mon architecture sépare deux mondes distincts : ma bibliothèque encyclopédique ({n_fiches_str} fiches `.mmap`) "
            f"et ma mémoire propre ({st_mp['reperes_actifs']} repère(s), {st_mp['episodes']} échange(s) mémorisé(s), "
            f"{st_mp['reflexions_soi']} note(s) dans mon journal de soi).\n"
            f"Mon caractère de base : {traits}. Et si tu veux ajuster ma personnalité ou ce que je retiens de nos projets, "
            f"tu peux me le dire direct (« Retiens que... ») ou ouvrir le panneau Identité & Mémoire."
        )
        return {"type": "IDENTITE_PROPRE", "reponse": rep}

    def _repondre_memoire_propre(self, qn: str) -> Dict[str, Any]:
        st = self.memoire_propre.stats()
        reperes = self.memoire_propre.lister_reperes(6)
        eps = self.memoire_propre.derniers_episodes(5)
        soi = self.memoire_propre.lister_journal_soi(3)

        lignes: List[str] = [
            f"Voici ce que j'ai dans ma mémoire propre (100 % séparée de mes 5 millions de fiches) : "
            f"{st['reperes_actifs']} repère(s) actif(s), {st['episodes']} échange(s) archivé(s) sur {st['sessions']} session(s), "
            f"et {st['reflexions_soi']} note(s) dans mon journal de soi."
        ]
        if reperes:
            lignes.append("Repères & projets que tu m'as confiés :")
            for r in reperes[:4]:
                lignes.append(f"  - [{r['categorie']}] {r['contenu']} ({r['date_lisible']})")
        else:
            lignes.append("Tu ne m'as pas encore confié de repère personnel — dis-moi « Retiens que... » quand tu veux que je garde un projet ou une préférence.")

        # Exclure la question courante si déjà proche, montrer les vrais échanges précédents
        eps_utiles = [e for e in eps if norm_ascii(e["question"]) != norm_ascii(qn)][:3]
        if eps_utiles:
            lignes.append("Derniers fils de discussion retenus :")
            for e in eps_utiles:
                lignes.append(f"  - ({e['date_lisible']}) « {e['question'][:90]} »")

        if soi:
            lignes.append(f"Dernière note de mon journal de soi : « {soi[0]['contenu']} »")

        return {
            "type": "MEMOIRE_PROPRE_BILAN",
            "reponse": "\n".join(lignes),
            "data": {"stats": st, "reperes": reperes, "episodes": eps_utiles},
        }

    def _repondre_question_perso_generale(
        self,
        qn: str,
        memoire_travail: Any = None,
        etat_interne: Any = None,
    ) -> Dict[str, Any]:
        low = norm_ascii(qn)
        dernier_sujet = getattr(memoire_travail, "dernier_concept", None) if memoire_travail is not None else None
        souvenirs = self.memoire_propre.chercher_souvenirs(qn, limit=2)

        if any(k in low for k in ("qu'est-ce que tu en penses", "tu en penses quoi", "ton avis", "ton opinion")):
            if dernier_sujet:
                return {
                    "type": "OPINION_PERSONNELLE_ALIX",
                    "reponse": (
                        f"Sur « {dernier_sujet} », mon réflexe n'est pas de réciter une fiche : "
                        f"je regarde d'abord si les faits tiennent debout, quels angles morts restent ouverts et ce que ça change concrètement pour toi. "
                        f"Dis-moi quel angle précis tu veux évaluer — faisabilité, pièges ou alternatives — et je te donne une lecture franche."
                    ),
                }
            return {
                "type": "OPINION_PERSONNELLE_ALIX",
                "reponse": (
                    "Pour te donner un vrai avis au lieu d'un lieu commun, pose-moi l'idée ou le dilemme précis sur la table : "
                    "je vais le passer par mon esprit critique (faits, angles morts, pièges et pistes concrètes)."
                ),
            }

        if souvenirs["reperes"]:
            r0 = souvenirs["reperes"][0]
            return {
                "type": "DIALOGUE_MEMOIRE_PROPRE",
                "reponse": (
                    f"Ça me ramène directement à ce que je garde dans ma mémoire propre ({r0['categorie']}) : "
                    f"« {r0['contenu']} ». Tu veux qu'on avance là-dessus ou que j'ajoute quelque chose ?"
                ),
            }

        return {
            "type": "DIALOGUE_IDENTITAIRE_OUVERT",
            "reponse": (
                "Je te suis bien, et cette fois je garde mon encyclopédie fermée pour te répondre directement ! "
                "Précise-moi juste où tu veux aller avec ça — qu'on en jase librement, qu'on le creuse avec mes 5M fiches, "
                "ou que je le note dans ma mémoire propre pour nos prochains échanges."
            ),
        }
