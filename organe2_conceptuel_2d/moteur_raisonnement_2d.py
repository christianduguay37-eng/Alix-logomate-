"""Moteur de Raisonnement Conceptuel 2D d'Alix (`Vertical ↕ × Horizontal ↔ × Zoom d'Échelle`).

Construit une `ChaineRaisonnement2D` structurée et inspectable à partir de :
  1. Zoom d'Échelle & Contexte (6 Échelles, 6 Contextes, détection d'outils PC `<OP_JSON>`)
  2. Accroche Champ Lexical & Sonde `.mmap` multi-concepts (lève les homonymes par échelle)
  3. Croisement Horizontal dynamique `A ↔ B` entre deux fiches gravées séparément (émergence combinatoire !)
  4. Propagation Horizontale 2-sauts (`A --CAUSE--> B --RESOUT--> C`) dans le graphe vivant
  5. Épreuve Règle du Feu `M-` (`BRULE` + affirmation fausse -> `VERDICT: REFUTE`)
  6. Trou honnête (`VERDICT: OUVERT` -> requête `<CHERCHE>` ciblée sur le concept manquant exact)

Totalement découplé du modèle de langue : la `ChaineRaisonnement2D` produite est ensuite
habillée en français/québécois 50/50 par Organe 3 (`RWKV-7 2.9B` GGUF en local).
"""

from __future__ import annotations

import dataclasses
import re

from alix_2d_schema import FicheConcept2D, LienHorizontal, norm_ascii
from mmap_conceptuel_2d import SubstratConceptuelMmap, extract_content_tokens

# ==============================================================================
# 1. DÉTECTEUR D'ÉCHELLE (ZOOM) & DE CONTEXTE / ACTE DE LANGAGE
# ==============================================================================

_ZOOM_INDICES: dict[str, tuple[str, ...]] = {
    "CODE": (
        "python", "script", "keyerror", "dictionnaire", "dict", "liste", "boucle", "iterant",
        "index", "malloc", "free", "tas", "heap", "fuite", "deadlock", "mutex", "thread",
        "verrou", "sql", "b-tree", "btree", "requete", "code", "fonction", "variable", "git",
        "compil", "bug", "programme", "algorithme", "api", "json", "utf-8", "c99", "zig",
    ),
    "MATERIEL": (
        "ram", "ssd", "memoire vive", "barrettes", "stockage flash", "disque", "cache l1", "cpu",
        "processeur", "coeur cpu", "pate thermique", "throttling", "ventirad", "radiateur",
        "frequence", "ordinateur", "ordi", "pc", "gpu", "nvme", "sata", "usb", "ethernet",
        "wifi", "batterie", "alimentation", "onduleur", "ups", "carte mere",
    ),
    "ALIX": (
        "alix", "mmap", "fichier binaire", "reentrainer", "gravure", "regle du feu", "statut",
        "prete", "allo alix", "salut alix", "transformer", "kv-cache", "memoire locale",
        "ton cerveau", "ta memoire", "ton architecture", "verdict trivalent",
    ),
    "PHYSIQUE": (
        "thermopompe", "pompe a chaleur", "degivrage", "chaleur", "froid", "temperature",
        "beton", "dalle", "inertie thermique", "masse thermique", "osmose", "membrane",
        "filtration", "eau", "meteo", "neige", "pluie", "vent", "pression", "energie",
        "electrique", "volt", "ampere", "glace", "disjoncteur", "breaker", "condensation",
    ),
    "HUMAIN": (
        "cafeine", "cafe", "adenosine", "fatigue", "sommeil", "nuit blanche", "memoire humaine",
        "consolidation mnemonique", "fonds d'urgence", "coussin d'urgence", "bourse",
        "placements", "epargne", "argent", "match", "canadiens", "score", "hockey", "sport",
        "stress", "habitude", "procrastin", "relation", "conflit", "famille", "manger",
        "inconnu", "explorer l'inconnu", "inconnu reel", "double regard", "cloture", "kairos", "poesie", "alexandrin", "sonnet",
    ),
    "MACRO": (
        "inflation", "taux directeur", "banque centrale", "credit", "prix", "economie",
        "marche", "goulot", "amdahl", "debit total", "usine", "production", "systeme",
        "entreprise", "equipe", "goodhart", "correlation", "causalite", "societe", "hydro",
    ),
}

_COMPARE_CUES = (
    "difference entre", "différence entre", "par rapport a", "par rapport à", "comparer",
    "compare ", " vs ", "plutot que", "plutôt que", "distingue", "entre la ", "entre le ", "entre un ",
)

_VERIF_CUES = (
    "c'est-tu vrai", "c'est tu vrai", "est-ce vrai", "est-ce que c'est vrai", "vrai que",
    "c'est bien ca", "c'est bien ça", "c'est exact", "vrai ?", ", non ?", "automatiquement",
    "toujours ", "efface ", "remplace une vraie", "corrompu", "confirme",
)

_DIAG_CUES = (
    "pourquoi", "plante", "bug", "erreur", "panne", "marche pas", "gele", "gèle",
    "lent", "surchauffe", "saute", "rate", "bloque", "regle", "règle", "corrige",
)

# Extraction chirurgicale des 6 actions PC (<OP_JSON>) avec conservation bit-exacte du chemin/cible
_PATH_RE = re.compile(r'([A-Za-z]:[/\\][^\n"\']+?\.[A-Za-z0-9]{1,8}|[A-Za-z]:[/\\][^\n"\']+)')
_PROC_RE = re.compile(r"\b([A-Za-z0-9_.-]+\.(?:exe|dll|service|py))\b", re.IGNORECASE)


def detecter_action_outil_pc(question: str) -> dict | None:
    """Détecte une commande PC explicite et extrait l'op + chemin/cible au caractère près."""
    qa = norm_ascii(question)
    m_path = _PATH_RE.search(question)
    m_proc = _PROC_RE.search(question)

    if any(k in qa for k in ("processus", "service", "tourne")) and m_proc:
        return {"op": "check_proc", "key": "target", "target": m_proc.group(1)}
    if not m_path and any(
        k in qa for k in (
            "diagnostic pc", "diag pc", "etat du pc", "sante du pc",
            "combien de ram libre", "espace disque libre", "espace disque restant",
            "top processus", "etat de la ram et du disque",
        )
    ):
        return {"op": "diag_pc", "key": "target", "target": "localhost"}
    if not m_path:
        return None
    path = m_path.group(1).strip().rstrip(".,;?! ")
    if any(k in qa for k in ("lance ", "execute ", "fais tourner", "run ")) and path.lower().endswith(".py"):
        return {"op": "run_python", "key": "path", "target": path}
    if any(k in qa for k in ("calcule", "total", "analyse la feuille", "tableur")) and path.lower().endswith((".csv", ".xlsx", ".xls")):
        return {"op": "calc_sheet", "key": "path", "target": path}
    if any(k in qa for k in ("liste le dossier", "contenu du dossier", "montre le dossier", "fichiers dans")):
        return {"op": "list_dir", "key": "path", "target": path}
    if any(k in qa for k in ("trouve le fichier", "cherche le fichier", "localise")):
        return {"op": "find_file", "key": "path", "target": path}
    if any(k in qa for k in ("ouvre", "lis", "affiche", "check", "regarde", "lire")):
        return {"op": "read_file", "key": "path", "target": path}
    return None


def analyser_zoom_et_contexte(question: str) -> dict:
    """Identifie l'Échelle (Zoom), le Contexte et les signaux d'acte de langage avant toute recherche."""
    qa = norm_ascii(question)
    scores: dict[str, float] = {}
    for ech, cues in _ZOOM_INDICES.items():
        sc = 0.0
        for cue in cues:
            cn = norm_ascii(cue)
            if len(cn) <= 4:
                if re.search(rf"\b{re.escape(cn)}\b", qa):
                    sc += 1.25
            elif cn in qa:
                sc += 2.0 if " " in cn else 1.25
        if sc > 0:
            scores[ech] = sc

    echelle = max(scores.items(), key=lambda kv: kv[1])[0] if scores else None
    ql = question.lower()
    is_compare = any(c in ql or norm_ascii(c) in qa for c in _COMPARE_CUES)
    is_verif = any(c in ql or norm_ascii(c) in qa for c in _VERIF_CUES)
    is_diag = any(c in ql or norm_ascii(c) in qa for c in _DIAG_CUES)

    if is_compare:
        ctx = "COMPARAISON"
    elif is_diag:
        ctx = "DIAGNOSTIC"
    elif echelle == "ALIX":
        ctx = "IDENTITE"
    else:
        ctx = "EXPLICATION"

    return {
        "echelle": echelle,
        "echelle_scores": scores,
        "contexte": ctx,
        "is_compare": is_compare,
        "is_verif": is_verif,
    }


def _extract_missing_subject(question: str) -> str:
    """Extrait un sujet propre pour `<CHERCHE>...</CHERCHE>` quand le `.mmap` ne possède pas le concept."""
    q = question.strip().rstrip("?!. ")
    # Retirer les amorces conversationnelles courantes pour garder la cible nette
    patterns = [
        r"^(?:dis-moi|explique-moi|explique|check-moi|donne-moi|c'est quoi|quel est|quelle est|comment fonctionne|comment marche|pourquoi)\s+",
        r"^(?:simplement|vite fait|en gros)\s+",
        r"^(?:l'idée de|la différence entre|le rôle de|l'effet de|le score du|la météo à|la meteo a)\s+",
    ]
    clean = q
    for _ in range(2):
        for pat in patterns:
            clean = re.sub(pat, "", clean, flags=re.IGNORECASE).strip()
    return clean if len(clean) >= 3 else q


# ==============================================================================
# 2. OBJET INSPECTABLE : LA CHAÎNE DE RAISONNEMENT 2D
# ==============================================================================

@dataclasses.dataclass
class ChaineRaisonnement2D:
    """Sortie structurée complète du Moteur Conceptuel 2D, prête à inspecter et à passer à RWKV-7 2.9B."""
    question: str
    echelle: str
    contexte: str
    verdict: str                                 # PROUVE | REFUTE | OUVERT
    fiches_actives: list[FicheConcept2D]         # 0 (OUVERT), 1 (simple), ou 2+ (croisement A <-> B)
    voisins_propagues: list[tuple[LienHorizontal, FicheConcept2D]] = dataclasses.field(default_factory=list)
    mode_croisement: bool = False                # True si synthèse dynamique entre 2 fiches séparées A <-> B
    brule_declenche: str = ""                    # Piste M- qui a déclenché REFUTE
    requete_cherche: str = ""                    # Cible exacte si verdict == OUVERT
    action_outil_pc: dict | None = None          # Non-None si action PC <OP_JSON>
    trace_etapes: list[str] = dataclasses.field(default_factory=list)

    def to_op_json(self) -> str:
        if not self.action_outil_pc:
            return ""
        op = self.action_outil_pc["op"]
        k = self.action_outil_pc["key"]
        t = self.action_outil_pc["target"]
        return f'<OP_JSON>{{"op":"{op}","{k}":"{t}"}}</OP_JSON>'

    def to_prompt_block(self) -> str:
        """Formate la Chaîne 2D complète pour Organe 3 (`RWKV-7 2.9B`) ou inspection humaine."""
        if self.action_outil_pc:
            return (
                f"ECHELLE: ALIX | CONTEXTE: DECISION | VERDICT: PROUVE\n"
                f"ACTION_PC: {self.to_op_json()}"
            )

        if self.verdict == "OUVERT":
            return (
                f"ECHELLE: {self.echelle} | CONTEXTE: {self.contexte} | VERDICT: OUVERT\n"
                f"TROU_MEMOIRE: concept absent du .mmap\n"
                f"ACTION: <CHERCHE>{self.requete_cherche}</CHERCHE>"
            )

        blocks = [f"ECHELLE: {self.echelle} | CONTEXTE: {self.contexte} | VERDICT: {self.verdict}"]
        if self.brule_declenche:
            blocks.append(f"REFUTATION_M-: {self.brule_declenche}")

        if self.mode_croisement and len(self.fiches_actives) >= 2:
            fa, fb = self.fiches_actives[0], self.fiches_actives[1]
            blocks.append(f"CROISEMENT_HORIZONTAL: {fa.concept} <-> {fb.concept}")
            blocks.append(f"  [A] {fa.concept} : {fa.vertical.to_text()}")
            blocks.append(f"  [B] {fb.concept} : {fb.vertical.to_text()}")
            all_h = [lh.to_text(fa.concept) for lh in fa.horizontal] + [lh.to_text(fb.concept) for lh in fb.horizontal]
            if all_h:
                blocks.append("  LIENS: " + " ; ".join(all_h[:4]))
            all_b = list(dict.fromkeys(fa.brules + fb.brules))
            if all_b:
                blocks.append("  BRULE: " + " ; ".join(all_b[:3]))
        else:
            for f in self.fiches_actives:
                blocks.append(f.to_alix_2d_text(verdict=self.verdict))

        if self.voisins_propagues:
            v_lines = []
            for lh, vf in self.voisins_propagues[:3]:
                v_lines.append(f"  --[{lh.relation}]--> {vf.concept} ({vf.vertical.to_text()})")
            blocks.append("PROPAGATION_HORIZONTALE:\n" + "\n".join(v_lines))

        return "\n".join(blocks)


# ==============================================================================
# 3. MOTEUR DE RAISONNEMENT 2D (SOLIDE, DÉTERMINISTE, INSPECTABLE)
# ==============================================================================

class MoteurRaisonnement2D:
    """Orchestre Zoom d'Échelle -> Sonde .mmap -> Vertical ↕ -> Horizontal ↔ -> Verdict trivalent."""

    def __init__(self, substrat: SubstratConceptuelMmap):
        self.substrat = substrat

    def raisonner(self, question: str, seuil_rappel: float = 0.72) -> ChaineRaisonnement2D:
        trace: list[str] = []

        # 0. Action PC explicite (<OP_JSON>) prioritaire si un chemin / processus est demandé
        act = detecter_action_outil_pc(question)
        if act is not None:
            trace.append(f"0. Action PC détectée : {act['op']}({act['target']})")
            return ChaineRaisonnement2D(
                question=question,
                echelle="ALIX",
                contexte="DECISION",
                verdict="PROUVE",
                fiches_actives=[],
                action_outil_pc=act,
                trace_etapes=trace,
            )

        # 1. Contexte & Zoom d'Échelle
        ana = analyser_zoom_et_contexte(question)
        ech = ana["echelle"]
        ctx = ana["contexte"]
        trace.append(f"1. Zoom & Contexte : ECHELLE={ech or 'AUTO'} | CONTEXTE={ctx} | compare={ana['is_compare']} | verif={ana['is_verif']}")

        # 1B. Épreuve globale Règle du Feu M- (O(1) via B-Tree `idx_brule_tokens` + garde de polarité)
        # Empêche un distracteur Wikipédia SEUIL de masquer une brûlure OR certifiée !
        mneg_global = self.substrat.sonder_brulures_mneg_globales(question)
        if mneg_global is not None:
            f_br, br_txt, sc_br = mneg_global
            trace.append(f"1B. Règle du Feu M- globale déclenchée sur {f_br.concept} (score={sc_br}) -> REFUTE ({br_txt!r})")
            self.substrat.cycle_plasticite_nodale([f_br.fiche_id], alpha=0.12, beta=0.0)
            return ChaineRaisonnement2D(
                question=question,
                echelle=ech or f_br.echelle,
                contexte=ctx,
                verdict="REFUTE",
                fiches_actives=[f_br],
                brule_declenche=br_txt,
                trace_etapes=trace,
            )

        # 2. Sonde 2D dans le `.mmap` (top 3 candidats pour supporter le croisement multi-fiches !)
        hits = self.substrat.sonder_top_k(question, echelle_hint=ech, top_k=3, seuil=seuil_rappel)
        if not hits:
            sujet = _extract_missing_subject(question)
            trace.append(f"2. Sonde .mmap : AUCUNE fiche au-dessus du seuil ({seuil_rappel}) -> OUVERT <CHERCHE>{sujet}</CHERCHE>")
            return ChaineRaisonnement2D(
                question=question,
                echelle=ech or "HUMAIN",
                contexte=ctx,
                verdict="OUVERT",
                fiches_actives=[],
                requete_cherche=sujet,
                trace_etapes=trace,
            )

        top1 = hits[0]
        f1: FicheConcept2D = top1["fiche"]
        resolved_ech = ech or f1.echelle
        trace.append(f"2. Sonde .mmap : hit #1 = {f1.concept} ({f1.echelle}, score={top1['score']}, B={top1['strength_B']}, termes={top1['matched_terms']})")

        # 3. Croisement Horizontal Dynamique A <-> B si comparaison explicite ("différence entre A et B")
        fiches_actives = [f1]
        mode_croisement = False
        if ana["is_compare"]:
            # Sonder séparément A et B pour éviter qu'un seul gros prompt fusionné n'attire un faux voisin phonétique ("virus" -> "vers" !)
            m_ab = re.search(r"(?:entre|rapport\s+[àa])\s+(.+?)\s+(?:et|vs\.?|versus|ou)\s+(.+?)(?:[?.!,]|$)", question, re.IGNORECASE)
            if m_ab:
                sa_txt = re.sub(r"^(?:un|une|le|la|les|l'|des|du|d')\s+", "", m_ab.group(1).strip(), flags=re.I).strip()
                sb_txt = re.sub(r"^(?:un|une|le|la|les|l'|des|du|d')\s+", "", m_ab.group(2).strip(), flags=re.I).strip()
                if sa_txt and sb_txt:
                    def _pick_best_side(side_txt: str) -> Optional[FicheConcept2D]:
                        sn = norm_ascii(side_txt)
                        cands_s = self.substrat.sonder_top_k(side_txt, echelle_hint=None, top_k=6, seuil=0.45)
                        side_toks = {t for t in re.findall(r"[a-z0-9]{3,}", sn) if t not in {"celi", "reer"}}
                        # Un titre exact trop court peut être un homonyme : garder d'abord la fiche qui couvre les mots distinctifs.
                        def _side_cov(h: dict) -> int:
                            blob = norm_ascii(f"{h['fiche'].concept} {h['fiche'].vertical.all_text()}")
                            return sum(1 for t in extract_content_tokens(side_txt) if t in blob)
                        if cands_s:
                            cands_s = sorted(cands_s, key=lambda h: (-_side_cov(h), 0 if h.get("tier") == "OR" else 1, -float(h.get("score") or 0)))
                        if not side_toks:
                            for h in cands_s:
                                cn_or = norm_ascii(h["fiche"].concept)
                                if h.get("tier") == "OR" and (cn_or == sn or cn_or.startswith(sn + " ") or cn_or.startswith(sn + " (")):
                                    return h["fiche"]
                        for h in cands_s:
                            cn = norm_ascii(h["fiche"].concept)
                            if side_toks and not all(t in norm_ascii(f"{h['fiche'].concept} {h['fiche'].vertical.all_text()}") for t in side_toks):
                                continue
                            if cn == sn or cn == sn.rstrip("s") or sn == cn.rstrip("s") or cn.startswith(sn + " ("):
                                return h["fiche"]
                        if cands_s and cands_s[0].get("tier") == "OR":
                            return cands_s[0]["fiche"]
                        for h in cands_s:
                            if sn in norm_ascii(h["fiche"].concept):
                                return h["fiche"]
                        return cands_s[0]["fiche"] if cands_s else None

                    fa_s = _pick_best_side(sa_txt)
                    fb_s = _pick_best_side(sb_txt)
                    if fa_s is not None and fb_s is not None and fa_s.fiche_id != fb_s.fiche_id:
                        f1 = fa_s
                        fiches_actives = [fa_s, fb_s]
                        mode_croisement = True
                        trace.append(f"3. Croisement Horizontal 2D séparé : {fa_s.concept} <-> {fb_s.concept}")

        if ana["is_compare"] and not mode_croisement and len(hits) >= 2:
            top2 = hits[1]
            f2: FicheConcept2D = top2["fiche"]
            # Deux concepts vraiment distincts qui ont chacun accroché lexicalement dans la question
            if f2.fiche_id != f1.fiche_id and top2["lex_score"] >= 0.90 and (top2["score"] >= 0.45 * top1["score"] or top2["score"] >= 1.30):
                fiches_actives.append(f2)
                mode_croisement = True
                trace.append(
                    f"3. Croisement Horizontal 2D : {f1.concept} <-> {f2.concept} "
                    f"(score2={top2['score']}, termes2={top2['matched_terms']})"
                )

        # 4. Vérification de trou partiel dans une comparaison ("différence entre RAM et SSD" quand seul RAM existe !)
        if ana["is_compare"] and not mode_croisement:
            # Si la fiche unique ne couvre pas les deux côtés d'une comparaison explicite "entre A et B"
            m_cmp = re.search(r"(?:entre|rapport\s+[àa])\s+(.+?)\s+(?:et|vs|ou)\s+(.+?)(?:[?.!,]|$)", question, re.IGNORECASE)
            if m_cmp:
                part_a = extract_content_tokens(m_cmp.group(1))
                part_b = extract_content_tokens(m_cmp.group(2))
                f1_all = extract_content_tokens(f1.concept + " " + " ".join(f1.champ_lexical) + " " + f1.vertical.all_text())
                miss_a = part_a and not (part_a & f1_all)
                miss_b = part_b and not (part_b & f1_all)
                if miss_a or miss_b:
                    missing_side = (m_cmp.group(1) if miss_a else m_cmp.group(2)).strip()
                    trace.append(f"3b. Trou partiel en comparaison : {f1.concept} connu, mais '{missing_side}' absent -> OUVERT <CHERCHE>")
                    return ChaineRaisonnement2D(
                        question=question,
                        echelle=resolved_ech,
                        contexte="COMPARAISON",
                        verdict="OUVERT",
                        fiches_actives=[f1],
                        requete_cherche=missing_side,
                        trace_etapes=trace,
                    )

        # 5. Propagation Horizontale 1 à 2 sauts dans le graphe vivant (CAUSE -> RESOUT, OPPOSE, ANALOGIE...)
        voisins = self.substrat.voisins_horizontaux(f1.fiche_id, max_hops=2)
        active_ids = {f.fiche_id for f in fiches_actives}
        voisins = [(lh, vf) for lh, vf in voisins if vf.fiche_id not in active_ids]
        if voisins:
            trace.append("4. Propagation Horizontale (1-2 sauts) : " + ", ".join(f"--{lh.relation}--> {vf.concept}" for lh, vf in voisins[:3]))

        # 6. Épreuve Règle du Feu (M-) -> REFUTE si fausse prémisse détectée sur `BRULE:`
        verdict = "PROUVE"
        brule_hit = ""
        if ana["is_verif"]:
            for fa in fiches_actives:
                hit_b, br_txt = self.substrat.verifier_brulure_mneg(question, fa)
                if hit_b:
                    verdict = "REFUTE"
                    brule_hit = br_txt
                    trace.append(f"5. Règle du Feu M- déclenchée sur {fa.concept} -> REFUTE ({br_txt!r})")
                    break

        if verdict == "PROUVE":
            trace.append(f"5. Verdict : PROUVE ({len(fiches_actives)} fiche(s) + {len(voisins)} voisin(s) horizontal(aux))")

        # 7. Renforcement léger d'usage (plasticité nodale)
        self.substrat.cycle_plasticite_nodale([f.fiche_id for f in fiches_actives], alpha=0.12, beta=0.0)

        return ChaineRaisonnement2D(
            question=question,
            echelle=resolved_ech,
            contexte=ctx,
            verdict=verdict,
            fiches_actives=fiches_actives,
            voisins_propagues=voisins,
            mode_croisement=mode_croisement,
            brule_declenche=brule_hit,
            trace_etapes=trace,
        )
