#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Alix-Logomate — Vrai Flux Amont -> Aval (0-Token en Amont · Bouche en Aval Uniquement).

Règle architecturale absolue (Christian Duguay) :
  1. TOUT le travail cognitif se fait EN AMONT à 0 token :
       - Étage 1 (Entrée Humaine 0-Token) : `LMH_Cosmos_Traducteur` (normalisation QC,
         registre R1..R4, blocage collisions `sa/ça`/`ces/c'est`, détection `OUT_OF_CORE`)
         + détection `<OP_JSON>` (actions PC) + `Traducteur_Sens` (0 LLM, ne calcule jamais).
       - Étage 2 (Cerveau Amont 0-Token) :
           a) Solveurs Formels Exacts (`AlixLogomate V17` : Hadès CDCL C99, Poséidon
              Simplexe/Causal, SymPy, `compilateur_nl_formel`, `alix_trame_unifiee` 18 domaines).
           b) Substrat Conceptuel 2D Vivant (`.mmap` `M+/M-` local, 0 backprop).
           c) 10 Cartouches C99 (`alix_core.dll` : Algèbre 32 atomes sur 9,24M arêtes,
              Cartouche #10 lois quantitatives, Cartouche #9 Laudan pluraliste + Bourdieu,
              Sonde Lucifer × Nœud D).
       - Étage 3 (Apprentissage Continu 0-LLM sur ABSTENTION/OUVERT) :
           `distillateur_amont_0llm.py` (0 LLM, 0 bouche !) sur source branchée
           (`alix_web_ouvert` multi-domaines ou Wikipedia FR) -> gravure 1-coup `.mmap`.
       - Étage 4 (Contrat de Vérité Scellé `PreuveAmont`) :
           verrouille `statut`, `signe_logique`, `synthese_niveau0`, `faits_prouves`,
           `tokens_amont = 0`.
  2. LA BOUCHE (Étage 5 — STRICTEMENT EN AVAL · 100 % 0-TOKEN PAR DÉFAUT) :
       - Niveau Vivant (`bouche=BoucheVivanteMmap`) : 0 token, 0 Transformer, 0 GPU,
         mémoire permanente `.mmap` (`M+`/`M-` stylistique + morphologie FR/QC +
         collocations) qui apprend à parler français/québécois à l'infini, sous double
         verrou (invariance du signe logique + préservation bit-à-bit des valeurs).
       - Niveau 0 (`bouche=None`) : `synthese_niveau0` brut (diagnostic pur).
       - Niveau Hérité (`bouche=Rwkv7LaserAdapter`) : optionnel uniquement.
"""

from __future__ import annotations

import json
import re
import sys
import time
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import FicheConcept2D
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_raisonnement_2d import (
    ChaineRaisonnement2D,
    MoteurRaisonnement2D,
    detecter_action_outil_pc,
)


def _find_organe_dir(rel_name: str) -> Optional[Path]:
    """Résout proprement un organe qu'il soit sur C:\\Alix ou sur la clé USB D:\\."""
    for root in (Path(r"C:\Alix"), Path("D:\\")):
        cand = root / rel_name
        if cand.exists():
            return cand
    return None


def _add_sys_path(p: Optional[Path]) -> None:
    if p is not None:
        s = str(p)
        if s not in sys.path:
            sys.path.insert(0, s)


def _toks(s: str) -> set:
    from alix_2d_schema import norm_ascii
    stop = {"est", "ce", "que", "qui", "quoi", "quel", "quelle", "les", "des", "une", "un", "la", "le", "du", "de",
            "et", "en", "pour", "dans", "sur", "avec", "c", "qu", "d", "l"}
    return {t for t in re.findall(r"[a-z0-9]{4,}", norm_ascii(s)) if t not in stop}


def _extrait_pertinent(extrait: str, sujet: str) -> bool:
    """Un extrait n'est gravé que s'il partage au moins un terme significatif (ou racine 5 car.) avec le sujet."""
    ts, te = _toks(sujet), _toks(extrait)
    if not ts:
        return False
    if ts & te:
        return True
    return any(a[:5] == b[:5] for a in ts for b in te if len(a) >= 5 and len(b) >= 5)


# ==============================================================================
# 1. CONTRAT DE VÉRITÉ AMONT (VERROUILLÉ AVANT LA BOUCHE)
# ==============================================================================

@dataclass
class PreuveAmont:
    """Objet de preuve scellé produit 100 % en amont à 0 token avant toute verbalisation."""
    question_brute: str
    question_normalisee: str
    registre_qc: str = "R2_BANC_DE_BOIS"
    organe_source: str = "ABSTENTION"
    statut: str = "ABSTENTION"        # PROUVE | REFUTE | OPTIMAL | CONFLIT_PLURALISTE | AMBIGU | OUT_OF_CORE | ACTION_PC | ABSTENTION
    signe_logique: int = 0            # +1 (affirmation/prouvé), -1 (réfutation/faux), 0 (neutre/ouvert/ambigu)
    synthese_niveau0: str = ""        # Verbalisation 0-neurone prête à servir directement (ou en repli)
    faits_prouves: List[str] = field(default_factory=list)
    alertes_lucifer: List[str] = field(default_factory=list)
    action_pc_json: Optional[str] = None
    requete_cherche: str = ""
    elapsed_amont_ms: float = 0.0
    tokens_amont: int = 0             # INVARIANT : TOUJOURS 0
    details: Dict[str, Any] = field(default_factory=dict)

    def to_bouche_prompt_block(self) -> str:
        lines = [
            f"STATUT_VERROUILLE: {self.statut}",
            f"SIGNE_LOGIQUE: {'REFUTATION_OBLIGATOIRE (-1)' if self.signe_logique < 0 else ('CONFIRME (+1)' if self.signe_logique > 0 else 'NEUTRE_OU_ABSTENTION (0)')}",
            f"ORGANE_AMONT: {self.organe_source}",
            f"REGISTRE_SOUHAITE: {self.registre_qc}",
            f"SYNTHESE_VERIFIEE: {self.synthese_niveau0}",
        ]
        if self.faits_prouves:
            lines.append("FAITS_PROUVES:")
            for fp in self.faits_prouves[:4]:
                lines.append(f"  - {fp}")
        if self.alertes_lucifer:
            lines.append("ALERTES_LUCIFER: " + " | ".join(self.alertes_lucifer[:2]))
        return "\n".join(lines)


# ==============================================================================
# 2. GARDE POST-BOUCHE D'INVARIANCE DU SIGNE (COMMANDEMENT #1 DU DÉCODEUR)
# ==============================================================================

_RE_OUI_DEBUT = re.compile(r"^\s*(oui|vrai|exact|effectivement|tout a fait|tout à fait|c'est vrai|absolument)\b", re.I)
_RE_NON_PRES = re.compile(r"\b(non|faux|pas vrai|errone|erroné|refute|réfuté|incorrect|contraire|inverse|ne .* pas)\b", re.I)
_RE_ABST_PRES = re.compile(r"\b(pas dans|pas d'info|pas cette info|ne sais pas|aucune preuve|abstention|manque|verifier|vérifier|<cherche>)\b", re.I)


def verifier_invariance_signe(preuve: PreuveAmont, texte_bouche: str) -> Tuple[bool, str]:
    """Vérifie que la bouche en aval n'a pas trahi le verdict scellé en amont."""
    txt = (texte_bouche or "").strip()
    if len(txt) < 8:
        return False, "sortie bouche vide ou trop courte"

    if preuve.statut == "REFUTE" or preuve.signe_logique < 0:
        if _RE_OUI_DEBUT.search(txt):
            return False, "trahison du signe : la bouche commence par Oui/Vrai sur une REFUTATION"
        if not _RE_NON_PRES.search(txt):
            return False, "trahison du signe : aucun marqueur de réfutation dans la sortie bouche"

    if preuve.statut == "ABSTENTION":
        if _RE_OUI_DEBUT.search(txt) or not _RE_ABST_PRES.search(txt):
            return False, "hallucination bouche : affirmation générée malgré ABSTENTION amont"

    return True, "OK"


PROMPT_SYSTEM_BOUCHE_AVAL = (
    "Tu es la voix finale d'Alix, partenaire locale de Christian. "
    "Tout le raisonnement et la vérification ont DÉJÀ été faits en amont. "
    "Ton seul rôle est d'habiller la SYNTHESE_VERIFIEE en 1 à 3 phrases claires en français naturel "
    "avec une touche québécoise sobre (50/50), sans flatterie ni jargon corporate. "
    "INTERDICTION ABSOLUE : n'ajoute aucun fait extérieur et ne trahis JAMAIS le STATUT_VERROUILLE ni le SIGNE_LOGIQUE. "
    "Si SIGNE_LOGIQUE est REFUTATION_OBLIGATOIRE, commence clairement par Non / Faux. "
    "Si STATUT_VERROUILLE est ABSTENTION, dis franchement que tu n'as pas de preuve ancrée et n'invente rien."
)


# ==============================================================================
# 3. PIPELINE UNIFIÉ ALIX-LOGOMATE (VRAI FLUX AMONT -> AVAL)
# ==============================================================================

class AlixLogomatePipeline:
    """Orchestre tous les organes 0-token en amont, puis appelle la bouche uniquement en aval."""

    def __init__(
        self,
        substrat_2d: SubstratConceptuelMmap,
        bouche: Any = None,
        source_cherche: Optional[Callable[[str], Optional[str]]] = None,
        enable_c_core: bool = True,
        enable_formal: bool = True,
        enable_traducteur_sens: bool = True,
    ):
        self.substrat_2d = substrat_2d
        self.moteur_2d = MoteurRaisonnement2D(substrat_2d)
        self.bouche = bouche
        self.source_cherche = source_cherche

        self.dir_lmh = _find_organe_dir("LMH_Cosmos_Traducteur")
        self.dir_ts = _find_organe_dir("Traducteur_Sens")
        self.dir_v4 = _find_organe_dir("Cerveau_Alix_V4")
        self.dir_ccore = _find_organe_dir("C_Alix_Core")

        _add_sys_path(self.dir_lmh)
        if self.dir_ts is not None:
            _add_sys_path(self.dir_ts.parent)
        _add_sys_path(self.dir_v4)
        if self.dir_v4 is not None:
            _add_sys_path(self.dir_v4 / "c_alix_core")
        _add_sys_path(self.dir_ccore)

        # Chargement paresseux et tolérant de chaque organe amont 0-token
        self._lmh_normalize = None
        self._lmh_out_of_core = None
        self._ts_traduire = None
        self._ts_vers_trame = None
        self._trame_exec = None
        self._trame_norm = None
        self._trame_val = None
        self._compilateur_nl = None
        self._causalite_signee = None
        self._logomate_v17 = None
        self._c_bridge = None
        self._c_synth = None

        self._init_lmh()
        if enable_traducteur_sens:
            self._init_traducteur_sens()
        if enable_formal:
            self._init_formal()
        if enable_c_core:
            self._init_c_core()

    def _init_lmh(self) -> None:
        try:
            from lmh_cosmos.normaliseur_qc import normalize_qc
            from lmh_cosmos.lang_qc import detect_out_of_core
            self._lmh_normalize = normalize_qc
            self._lmh_out_of_core = detect_out_of_core
        except Exception:
            pass

    def _init_traducteur_sens(self) -> None:
        try:
            from Traducteur_Sens.traduire import traduire as ts_traduire, vers_trame
            from alix_trame_unifiee import (
                executer_trame_v2,
                normaliser_trame_v2_runtime,
                valider_trame_v2,
            )
            self._ts_traduire = ts_traduire
            self._ts_vers_trame = vers_trame
            self._trame_exec = executer_trame_v2
            self._trame_norm = normaliser_trame_v2_runtime
            self._trame_val = valider_trame_v2
        except Exception:
            pass

    def _init_formal(self) -> None:
        try:
            from compilateur_nl_formel import (
                analyser_causalite_signee,
                compiler_probleme_formel_nl,
            )
            from alix_logomate import AlixLogomate
            self._compilateur_nl = compiler_probleme_formel_nl
            self._causalite_signee = analyser_causalite_signee
            self._logomate_v17 = AlixLogomate()
        except Exception:
            pass

    def _init_c_core(self) -> None:
        if self.dir_ccore is None or self.dir_v4 is None:
            return
        dll_p = self.dir_ccore / "alix_core.dll"
        if not dll_p.exists():
            return
        try:
            import alix_c_bridge as acb
            from alix_synthese import synth_answer

            acb.DLL_PATH = dll_p
            acb.VEC_BIN_PATH = self.dir_ccore / "alix_ppmi_svd.bin"
            acb.INV_BIN_PATH = self.dir_ccore / "alix_inv_v4.bin"
            acb.P64_BIN_PATH = self.dir_ccore / "alix_paths64.bin"
            acb.SL64_BIN_PATH = self.dir_ccore / "alix_semlex64.bin"
            acb.CSR_BIN_PATH = self.dir_ccore / "alix_think_csr.bin"
            acb.ZEROS_LOG_PATH = self.dir_ccore / "alix_zeros.bin"
            acb.VL_BIN_PATH = self.dir_ccore / "alix_vars_laudan.bin"

            self._c_bridge = acb.AlixCCoreBridge(brain_dir=str(self.dir_v4), dll_path=dll_p)
            self._c_synth = synth_answer
        except Exception:
            self._c_bridge = None

    def organes_actifs(self) -> Dict[str, bool]:
        return {
            "lmh_normaliseur_qc": self._lmh_normalize is not None,
            "traducteur_sens_0llm": self._ts_traduire is not None,
            "logomate_v17_formel": self._logomate_v17 is not None,
            "c_core_10_cartouches": self._c_bridge is not None,
            "substrat_2d_mmap": True,
            "distillateur_amont_0llm": True,
            "bouche_aval_active": self.bouche is not None,
        }

    # ------------------------------------------------------------------
    # ÉTAGE 1..3 : RÉSOLUTION 100 % AMONT (0 TOKEN)
    # ------------------------------------------------------------------

    def resoudre_amont(self, question: str, auto_apprendre: bool = True) -> PreuveAmont:
        t0 = time.perf_counter()
        raw_q = (question or "").strip()
        if not raw_q:
            return PreuveAmont(
                question_brute="",
                question_normalisee="",
                statut="ABSTENTION",
                synthese_niveau0="Question vide : rien à traiter.",
                elapsed_amont_ms=0.0,
            )

        # 1A. Normalisation québécoise 0-LLM (LMH-Cosmos)
        q_norm = raw_q
        registre = "R2_BANC_DE_BOIS"
        if self._lmh_normalize is not None:
            nr = self._lmh_normalize(raw_q)
            registre = nr.detected_register.name
            if nr.status == "AMBIGUOUS_INPUT":
                toks = ", ".join(f"'{a.token}' ({' / '.join(a.candidates)})" for a in nr.ambiguous_tokens)
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=nr.normalized_text,
                    registre_qc=registre,
                    organe_source="LMH_Normaliseur_QC",
                    statut="AMBIGU",
                    signe_logique=0,
                    synthese_niveau0=f"Ambiguïté d'entrée détectée sur {toks} — précise le sens voulu avant que je tranche.",
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                )
            q_norm = nr.normalized_text or raw_q

        # 1B. Détection honnête hors-noyau (ironie / contrefactuel)
        if self._lmh_out_of_core is not None:
            ooc = self._lmh_out_of_core(raw_q)
            if ooc is not None:
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source="LMH_OutOfCore",
                    statut="OUT_OF_CORE",
                    signe_logique=0,
                    synthese_niveau0=f"Hors noyau logique ({ooc.category.name}) : {ooc.reason}.",
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                )

        # 1C. Détection d'action PC directe (<OP_JSON>, 0 token)
        op_pc = detecter_action_outil_pc(q_norm) or detecter_action_outil_pc(raw_q)
        if op_pc is not None:
            op_json = f"<OP_JSON>{json.dumps(op_pc, ensure_ascii=False)}</OP_JSON>"
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source="Organe2_Action_PC",
                statut="ACTION_PC",
                signe_logique=1,
                synthese_niveau0=op_json,
                action_pc_json=op_json,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
            )

        # 2A. Solveurs Formels Exacts V17 (LP Poséidon, SAT/CDCL Hadès C99, SymPy)
        if self._compilateur_nl is not None and self._logomate_v17 is not None:
            for cand_q in (raw_q, q_norm):
                spec = self._compilateur_nl(cand_q)
                if spec is not None:
                    preuve_f = self._logomate_v17.executer_specification_formelle(spec)
                    if preuve_f.statut in ("PROUVE_SAT", "PROUVE_UNSAT", "OPTIMAL", "PROUVE_VALIDE"):
                        signe = -1 if preuve_f.statut == "PROUVE_UNSAT" else 1
                        st = "REFUTE" if preuve_f.statut == "PROUVE_UNSAT" else ("OPTIMAL" if preuve_f.statut == "OPTIMAL" else "PROUVE")
                        return PreuveAmont(
                            question_brute=raw_q,
                            question_normalisee=q_norm,
                            registre_qc=registre,
                            organe_source=f"Logomate_V17/{preuve_f.organe}",
                            statut=st,
                            signe_logique=signe,
                            synthese_niveau0=f"[{preuve_f.organe} | {preuve_f.statut}] {preuve_f.resume}",
                            faits_prouves=[preuve_f.resume],
                            elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                            details={"donnees": preuve_f.donnees},
                        )

        # 2B. Traducteur_Sens (0 LLM) -> Trame Unifiée KSIL×KAIROS×ALIX-IR v2 (18 domaines)
        if self._ts_traduire is not None and self._trame_exec is not None:
            try:
                fiche_s = self._ts_traduire(raw_q)
                if fiche_s.statut == "OK" and fiche_s.ir:
                    trame = self._ts_vers_trame(fiche_s)
                    trame, _ = self._trame_norm(trame)
                    ok_v, _ = self._trame_val(trame)
                    if ok_v:
                        ex = self._trame_exec(trame)
                        if ex.get("ok") and ex.get("result") is not None:
                            dom = (trame.get("ir") or {}).get("dom", "ALIX_IR")
                            proofs = [str(p) for p in (ex.get("proof") or [])]
                            res_str = str(ex.get("result"))
                            return PreuveAmont(
                                question_brute=raw_q,
                                question_normalisee=q_norm,
                                registre_qc=registre,
                                organe_source=f"Traducteur_Sens/{dom}",
                                statut="PROUVE",
                                signe_logique=1,
                                synthese_niveau0=f"[{dom}] Résultat exact prouvé : {res_str}" + (f" ({proofs[0]})" if proofs else ""),
                                faits_prouves=[f"Résultat exact = {res_str}"] + proofs[:3],
                                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                                details={"trame": trame, "exec": ex},
                            )
            except Exception:
                pass

        # 2C. Substrat Conceptuel 2D Vivant (.mmap M+/M- local : concepts de Christian + appris 1-shot)
        chaine_2d = self.moteur_2d.raisonner(q_norm)
        if chaine_2d.verdict in ("PROUVE", "REFUTE"):
            if chaine_2d.verdict == "REFUTE":
                f0 = chaine_2d.fiches_actives[0]
                synth = f"Non, c'est faux ({f0.concept}) : {chaine_2d.brule_declenche}. En réalité : {f0.vertical.to_text()}."
                faits = [f"Brûlure M- : {chaine_2d.brule_declenche}", f"Vertical CDDI : {f0.vertical.to_text()}"]
                signe = -1
            elif chaine_2d.mode_croisement and len(chaine_2d.fiches_actives) >= 2:
                fa, fb = chaine_2d.fiches_actives[0], chaine_2d.fiches_actives[1]
                synth = f"Comparaison {fa.concept} vs {fb.concept} — {fa.concept} ({fa.vertical.to_text()}) s'oppose à {fb.concept} ({fb.vertical.to_text()})."
                faits = [f"{fa.concept} : {fa.vertical.to_text()}", f"{fb.concept} : {fb.vertical.to_text()}"]
                signe = 1
            else:
                f0 = chaine_2d.fiches_actives[0]
                faits = [f"{f0.concept} ({f0.echelle}) : {f0.vertical.to_text()}"]
                if f0.horizontal:
                    faits.append(" ; ".join(h.to_text(f0.concept) for h in f0.horizontal[:2]))
                synth = " ".join(faits)
                signe = 1
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source="Substrat_Conceptuel_2D_Mmap",
                statut=chaine_2d.verdict,
                signe_logique=signe,
                synthese_niveau0=synth,
                faits_prouves=faits,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"chaine_2d": chaine_2d},
            )

        # 2D. 10 Cartouches C99 (`alix_core.dll` : Alg32 + Cartouche #10 Quant + #9 Laudan + Lucifer)
        if self._c_bridge is not None and self._c_synth is not None:
            r_c = self._c_bridge.think(q_norm, log_zeros=False, auto_learn=False)
            ql = r_c.get("quant_law") or {}
            pl = r_c.get("plural") or {}
            verdict_c = r_c.get("verdict", "ABSTENTION")
            luc = r_c.get("lucifer") or {}
            luc_alerts = [
                f"{s.get('code')}: {s.get('label')}" for s in (luc.get("node_d_signals") or [])
            ]

            has_c_proof = (
                (ql.get("matched"))
                or (verdict_c in ("VERDICT", "HYPOTHESE"))
                or bool(pl.get("is_pluralist"))
            )
            if has_c_proof:
                synth_c = self._c_synth(q_norm, r_c)
                faits_c: List[str] = []
                if ql.get("matched"):
                    faits_c.append(f"Loi {ql.get('law_name')}: {ql.get('proof')} ({ql.get('ceteris_paribus')})")
                for ch in (r_c.get("chains") or [])[:3]:
                    faits_c.append(f"{ch['src']} --[{ch['composed']}, {ch['score']:.2f}]--> {ch['dst']}")

                if ql.get("matched") and ql.get("consistency") == "REFUTE_SIGN":
                    st_c, sig_c = "REFUTE", -1
                elif pl.get("is_pluralist") and pl.get("conflict_detected"):
                    st_c, sig_c = "CONFLIT_PLURALISTE", 0
                else:
                    st_c, sig_c = "PROUVE", 1

                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source="C_Alix_Core_10_Cartouches",
                    statut=st_c,
                    signe_logique=sig_c,
                    synthese_niveau0=synth_c,
                    faits_prouves=faits_c,
                    alertes_lucifer=luc_alerts,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={"c_core": r_c},
                )

        # 3. Auto-Apprentissage 100 % 0-LLM si source branchée (ZÉRO bouche en amont !)
        if auto_apprendre and self.source_cherche is not None and chaine_2d.requete_cherche:
            extrait = self.source_cherche(chaine_2d.requete_cherche)
            if extrait and not _extrait_pertinent(extrait, chaine_2d.requete_cherche):
                extrait = None  # garde anti-pollution : l'extrait ne parle pas du sujet
            if extrait:
                fiche, raw_2d, errs = distiller_en_alix_2d_0llm(
                    extrait,
                    sujet=chaine_2d.requete_cherche,
                    echelle_hint=chaine_2d.echelle,
                    provenance="DISTILLATEUR_AMONT_0LLM",
                )
                if fiche is not None:
                    grav = self.substrat_2d.graver_1shot(fiche)
                    synth_new = f"{fiche.concept} ({fiche.echelle}) : {fiche.vertical.to_text()}."
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source=f"Apprentissage_0LLM/{grav['status']}",
                        statut="PROUVE",
                        signe_logique=1,
                        synthese_niveau0=synth_new,
                        faits_prouves=[synth_new],
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        details={"gravure": grav, "raw_2d": raw_2d},
                    )

        # 4. Abstention souveraine honnête (0 hallucination)
        return PreuveAmont(
            question_brute=raw_q,
            question_normalisee=q_norm,
            registre_qc=registre,
            organe_source="Abstention_Souveraine",
            statut="ABSTENTION",
            signe_logique=0,
            synthese_niveau0=(
                f"Abstention souveraine (0 invention) : aucune preuve ancrée trouvée pour « {chaine_2d.requete_cherche or q_norm} »."
            ),
            requete_cherche=chaine_2d.requete_cherche,
            elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )

    # ------------------------------------------------------------------
    # ÉTAGE 5 : LA BOUCHE (STRICTEMENT EN AVAL — HABILLAGE UNIQUEMENT)
    # ------------------------------------------------------------------

    def verbaliser_aval(self, preuve: PreuveAmont) -> Tuple[str, Dict[str, Any]]:
        """Transforme `PreuveAmont` en parole humaine. Jamais appelé pour calculer ou distiller."""
        # Contrat machine strict pour ACTION_PC (<OP_JSON> intact)
        if preuve.statut == "ACTION_PC" or self.bouche is None:
            return preuve.synthese_niveau0, {"niveau_bouche": 0, "tokens_bouche": 0, "invariance_ok": True}

        # Voie souveraine 100 % 0-token : Bouche Vivante .mmap (reçoit PreuveAmont structuré, 0 prompt LLM)
        if hasattr(self.bouche, "verbaliser_preuve"):
            return self.bouche.verbaliser_preuve(preuve, verifier_signe_fn=verifier_invariance_signe)

        # Les ambiguïtés et hors-noyau sortent sans altération pour les bouches neurales héritées
        if preuve.statut in ("AMBIGU", "OUT_OF_CORE"):
            return preuve.synthese_niveau0, {"niveau_bouche": 0, "tokens_bouche": 0, "invariance_ok": True}

        t0 = time.perf_counter()
        user_prompt = (
            f"Question de Christian : {preuve.question_brute}\n\n"
            f"PREUVE AMONT VERROUILLÉE :\n{preuve.to_bouche_prompt_block()}\n\n"
            f"Formulation naturelle d'Alix :"
        )
        try:
            # Compatible Rwkv7LaserAdapter (méthode _run) ou tout adaptateur exposant _chat / habiller_preuve
            if hasattr(self.bouche, "habiller_preuve"):
                texte = self.bouche.habiller_preuve(PROMPT_SYSTEM_BOUCHE_AVAL, user_prompt)
            elif hasattr(self.bouche, "_run"):
                texte = self.bouche._run(PROMPT_SYSTEM_BOUCHE_AVAL, user_prompt, max_tokens=160)
            elif hasattr(self.bouche, "_chat"):
                texte = self.bouche._chat(PROMPT_SYSTEM_BOUCHE_AVAL, user_prompt, max_tokens=160, temperature=0.15)
            else:
                return preuve.synthese_niveau0, {"niveau_bouche": 0, "tokens_bouche": 0, "invariance_ok": True}
        except Exception as exc:
            return preuve.synthese_niveau0, {
                "niveau_bouche": 0,
                "fallback_reason": f"erreur bouche: {exc}",
                "invariance_ok": True,
            }

        ok_signe, motif = verifier_invariance_signe(preuve, texte)
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if not ok_signe:
            return preuve.synthese_niveau0, {
                "niveau_bouche": 0,
                "bouche_rejetee": texte,
                "motif_rejet": motif,
                "elapsed_bouche_ms": dt_ms,
                "invariance_ok": False,
            }

        return texte, {
            "niveau_bouche": 1,
            "elapsed_bouche_ms": dt_ms,
            "invariance_ok": True,
            "stats_bouche": getattr(self.bouche, "last_stats", None),
        }

    def repondre(self, question: str, auto_apprendre: bool = True) -> Dict[str, Any]:
        preuve = self.resoudre_amont(question, auto_apprendre=auto_apprendre)
        assert preuve.tokens_amont == 0, "VIOLATION LOI LOGOMATE : tokens_amont doit être 0"
        reponse, meta_bouche = self.verbaliser_aval(preuve)
        return {
            "question": question,
            "statut": preuve.statut,
            "organe_source": preuve.organe_source,
            "signe_logique": preuve.signe_logique,
            "tokens_amont": preuve.tokens_amont,
            "elapsed_amont_ms": preuve.elapsed_amont_ms,
            "reponse": reponse,
            "synthese_niveau0": preuve.synthese_niveau0,
            "meta_bouche": meta_bouche,
            "preuve": preuve,
        }
