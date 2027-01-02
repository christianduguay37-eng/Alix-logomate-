#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Alix-Logomate V2 — Pipeline Unifié Complet (100 % 0-Token Amont & Aval).

Règle architecturale absolue (Christian Duguay) :
  1. TOUT le travail cognitif se fait EN AMONT à 0 token :
       - Couche 4 (Immunité & Sécurité Souveraine — `immunite_logomate.py`) :
           Gardien TH117 (Lean 4) sur `<OP_JSON>`, Bouclier PSI (26 lois),
           Quatuor VERITAS (Horus/Loki/Lucifer/Anubis), 9 Filtres de Clôture F1..F9,
           Sonde Lucifer Nœud D (D1..D9), 14 Souverains CPU.
       - Couche 1 (Entrée Humaine 0-Token) :
           `LMH_Cosmos_Traducteur` (normalisation QC, registre R1..R4, blocage collisions
           `sa/ça`, détection `OUT_OF_CORE`) + détection `<OP_JSON>` verrouillée par TH117.
       - Couche 2 (Cerveau Amont Multi-Moteurs 0-Token) :
           a) `AlixBusUnifieTotal` (22 Solveurs Kernel : stœchiométrie, MaxSAT, LMH v3, NIST/OEIS, CEGIS).
           b) `ALIX KSIL OS v1.2` (Logique SAT, Algèbre, Lean 4 Parquet, Code AST CEGIS, GitHub Pilier 14,
              Moteur Écosystémique Zoom v2, Graphe `.mmap` 1,2 µs + Heimdall Fast-Path).
           c) `AlixLogomate V17` (Hadès CDCL C99, Poséidon Simplexe LP, SymPy, `compilateur_nl_formel`).
           d) `AlixKernelCortexBridge` (maths naturelles, logique formelle/syllogismes, LMH modal, AST live).
           e) `Traducteur_Sens` (0 LLM) -> `alix_trame_unifiee.py` (18 domaines).
           f) `SubstratConceptuelMmap` 2D Vivant (`.mmap` `M+/M-` local, 0 backprop).
           g) `10 Cartouches C99` (`alix_core.dll` : Alg32 9,24M arêtes, Quant #10, Laudan #9, Lucifer).
           h) `Arborescence Systémique V15.2` (6 couches + Questions de Coupe, chargement paresseux).
       - Couche 3 (Auto-Apprentissage Continu 0-LLM sur ABSTENTION) :
           `CascadeSources0LLM` (Wikipédia FR Parquet 769 Mo -> Cathédrale locale SQLite -> Web Ouvert)
           -> `distillateur_amont_0llm.py` -> gravure 1-coup `.mmap`.
       - Contrat de Vérité Scellé `PreuveAmont` (`tokens_amont = 0`).
  2. LA BOUCHE (Étage 5 — STRICTEMENT EN AVAL · 100 % 0-TOKEN) :
       - `BoucheVivanteMmap` (0 token, 0 GPU, `< 1 ms`, apprentissage continu FR/QC `M+/M-`)
         sous triple verrou : invariance du signe logique + préservation bit-à-bit des valeurs
         + Bouclier PSI (26 Lois).
"""

from __future__ import annotations

import json
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_2d_schema import FicheConcept2D, norm_ascii
from atelier_poesie_0token import AtelierPoesie0Token
from cascade_sources_0llm import CascadeSources0LLM
from competences_operationnelles import executer_competence_operationnelle
from cycle_circadien_sommeil_0token import CycleSommeilLogomate
from distillateur_amont_0llm import distiller_en_alix_2d_0llm
from double_stric import MoteurDoubleSTRIC
from entrainement_alix import MoteurEntrainementAlix0Token
from etat_interne_veralume import EtatInterneVeralume, detecter_signal_humain
from executeur_outils_pc import ExecuteurOutilsPC, ResultatOutilPC
from identite_alix import NoyauIdentiteAlix
from immunite_logomate import ImmuniteLogomate
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import MemoireProceduraleMmap
from meta_apprenant_0token import MetaApprenant0Token
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_agentif_th117 import MoteurAgentifTH117
from moteur_analyse_discours_0token import AnalyseurDiscours0Token
from isa_v3 import CortexISAV3
from cerveau_raisonnement import CortexReflexionMultiEtapes, PontRaisonnementAutonome
from cerveau_raisonnement.prose_raisonnement_0token import (
    epurer_prose_naturelle,
    rediger_croisement_prose,
    rediger_fiche_2d_prose,
    rediger_refutation_mneg_prose,
)
from moteur_exploration_innovation_0token import (
    ExplorateurInconnu0Token,
    MoteurInnovation6Paliers0Token,
)
from moteur_graphe_multihop_0token import MoteurGrapheMultiHop
from moteur_raisonnement_2d import (
    ChaineRaisonnement2D,
    MoteurRaisonnement2D,
    detecter_action_outil_pc,
)
from moteur_scenarios_0token import MemoireScenariosMmap, executer_moteur_scenarios
from presence_dialogue_0token import MemoireTravailConversation, PresenceDialogueVivante
from sculpteur_salle_3d import SculpteurSalle3D


def _find_organe_dir(rel_name: str) -> Optional[Path]:
    """Résout proprement un organe en PRIORITÉ absolue sur C: (100 % autonome sans clé USB D:)."""
    here = Path(__file__).resolve().parent
    for root in (
        here / "memoire" / "organes_autonomes",
        Path(r"C:\Alix\Alix_Souveraine\memoire\organes_autonomes"),
        Path(r"C:\Alix"),
        Path("D:\\"),
    ):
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
    stop = {
        "est", "ce", "que", "qui", "quoi", "quel", "quelle", "les", "des", "une", "un",
        "la", "le", "du", "de", "et", "en", "pour", "dans", "sur", "avec", "c", "qu", "d", "l",
    }
    return {t for t in re.findall(r"[a-z0-9]{4,}", norm_ascii(s)) if t not in stop}


def _extrait_pertinent(extrait: str, sujet: str) -> bool:
    """Un extrait n'est gravé que s'il n'est pas un méta-log de test, ancre toute entité codée et partage un terme réel."""
    ext_n = norm_ascii(extrait)
    suj_n = norm_ascii(sujet)
    # Ne jamais distiller ses propres anciens logs de tests / questions pièges depuis exocerveau_fts !
    if re.search(r"\b(?:questions?\s+pieges?|absurdes?|doit\s+toujours\s+refuser|commence\s+a\s+halluciner|abstention)\b", ext_n):
        return False
    # Garde anti-hallucination : toute entité codée (ex. Zorblax-999, Krazul-77) DOIT avoir son radical présent dans l'extrait !
    for m_ent in re.finditer(r"\b([a-z]{3,})[-_\s]?\d+\b", suj_n):
        radical = m_ent.group(1)
        if radical not in ext_n:
            return False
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
    synthese_niveau0: str = ""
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
_RE_NON_PRES = re.compile(r"\b(non|faux|pas vrai|errone|erroné|refute|réfuté|incorrect|contraire|inverse|ne .* pas|impossible|refus[ée]|bloqué|unsat)\b", re.I)
_RE_ABST_PRES = re.compile(r"\b(pas dans|pas d'info|pas cette info|ne sais pas|sais pas|aucune preuve|abstention|manque|verifier|vérifier|<cherche>)\b", re.I)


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
    "Habille la SYNTHESE_VERIFIEE en 1 à 3 phrases claires en français/québécois 50/50 "
    "sans jamais ajouter de fait extérieur ni trahir le STATUT_VERROUILLE."
)


# ==============================================================================
# 3. PIPELINE UNIFIÉ COMPLET ALIX-LOGOMATE V2 (100 % 0-TOKEN)
# ==============================================================================

_BUS_PREFIXES = ("smt:", "stoich:", "lmh:", "causal:", "nist:", "oeis:", "ast:", "maxsat:")
_KSIL_PREFIXES = ("eco:", "lean:", "github:", "def ")


class AlixLogomatePipeline:
    """Orchestre TOUS les organes 0-token de l'audit en amont, puis appelle la bouche uniquement en aval."""

    def __init__(
        self,
        substrat_2d: SubstratConceptuelMmap,
        bouche: Any = None,
        memoire_pratique: Optional[MemoirePratiqueMmap] = None,
        memoire_procedurale: Optional[MemoireProceduraleMmap] = None,
        memoire_scenarios: Optional[MemoireScenariosMmap] = None,
        meta_apprenant: Optional[MetaApprenant0Token] = None,
        etat_interne: Optional[EtatInterneVeralume] = None,
        identite: Optional[NoyauIdentiteAlix] = None,
        sculpteur_salle: Optional[SculpteurSalle3D] = None,
        executeur_pc: Optional[ExecuteurOutilsPC] = None,
        source_cherche: Optional[Callable[[str], Optional[str]]] = None,
        enable_web: bool = False,
        enable_c_core: bool = True,
        enable_formal: bool = True,
        enable_traducteur_sens: bool = True,
        enable_ksil_os: bool = True,
        enable_bus_unifie: bool = True,
        enable_cortex_bridge: bool = True,
        enable_arborescence: bool = True,
        enable_immunite: bool = True,
        enable_competences_op: bool = True,
        enable_scenarios: bool = True,
    ):
        self.substrat_2d = substrat_2d
        self.moteur_2d = MoteurRaisonnement2D(substrat_2d)
        self.bouche = bouche
        self.memoire_pratique = memoire_pratique
        self.memoire_procedurale = memoire_procedurale
        self.memoire_scenarios = memoire_scenarios
        self.meta_apprenant = meta_apprenant
        self.etat_interne = etat_interne
        self.sculpteur_salle = sculpteur_salle
        self.presence_dialogue = PresenceDialogueVivante()
        self.memoire_travail = MemoireTravailConversation(max_tours=20)
        self.enable_competences_op = enable_competences_op
        self.enable_scenarios = enable_scenarios

        # Cascade souveraine hors-ligne (Wikipédia FR Parquet + Cathédrale locale + Web optionnel)
        self._cascade_sources = CascadeSources0LLM(enable_web=enable_web)
        self.source_cherche = source_cherche if source_cherche is not None else self._cascade_sources

        # Résolution dynamique C:\Alix OU D:\ de tous les dossiers d'organes
        self.dir_lmh = _find_organe_dir("LMH_Cosmos_Traducteur")
        self.dir_ts = _find_organe_dir("Traducteur_Sens")
        self.dir_v4 = _find_organe_dir("Cerveau_Alix_V4")
        self.dir_ccore = _find_organe_dir("C_Alix_Core")
        self.dir_ccore_py = _find_organe_dir("c_alix_core_py")
        self.dir_ksil = _find_organe_dir("Modele_KSIL_Sans_Tokens")
        self.dir_eco = _find_organe_dir("Moteur_Predictif_Ecosystemique")
        self.dir_unif = _find_organe_dir(r"SAUVEGARDE_ALIX\Cerveau Alix\_Unification_Alix\src")
        self.dir_kernel_comm = _find_organe_dir(r"Kernel_Alix_Commercialisable\src")

        for _d in (
            self.dir_kernel_comm,
            (self.dir_kernel_comm / "alix" / "daemons") if self.dir_kernel_comm else None,
            (self.dir_kernel_comm / "alix" / "solveurs") if self.dir_kernel_comm else None,
            self.dir_lmh,
            self.dir_ts.parent if self.dir_ts else None,
            self.dir_v4,
            (self.dir_v4 / "c_alix_core") if self.dir_v4 else None,
            self.dir_ccore_py,
            (self.dir_v4 / "capacites_forgees") if self.dir_v4 else None,
            self.dir_ccore,
            self.dir_ksil,
            self.dir_eco,
            (self.dir_unif / "alix" / "solveurs") if self.dir_unif else None,
            self.dir_unif,  # inséré en dernier -> position 0 pour le package `alix` canonique !
        ):
            _add_sys_path(_d)

        # Couche 4 : Immunité & Sécurité Souveraine (TH117, PSI, VERITAS, F9, Lucifer, Panthéon)
        self.immunite = ImmuniteLogomate() if enable_immunite else None
        # Niveau 1 Opérationnel : Exécuteur d'outils PC local verrouillé par TH117 + journal SHA-256
        self.executeur_pc = executeur_pc if executeur_pc is not None else ExecuteurOutilsPC(immunite=self.immunite)
        # Piliers de Préparation à Grande Échelle (100 % 0-Token) : Sommeil Circadien + Multi-Sauts 2D + Agentif TH117
        self.cycle_sommeil = CycleSommeilLogomate(
            substrat_2d,
            etat_interne=self.etat_interne,
            meta_apprenant=self.meta_apprenant,
            immunite=self.immunite,
        )
        self.moteur_multihop = MoteurGrapheMultiHop(substrat_2d)
        self.moteur_agentif = MoteurAgentifTH117(self.executeur_pc)
        self.atelier_poesie = AtelierPoesie0Token()
        self.explorateur_inconnu = ExplorateurInconnu0Token()
        self.moteur_innovation_6p = MoteurInnovation6Paliers0Token()
        self.analyseur_discours = AnalyseurDiscours0Token()
        self.cortex_isa_v3 = CortexISAV3(ledger_path=self.substrat_2d.store_dir / "isa_v3_patches.jsonl")
        train_dir = (
            self.substrat_2d.store_dir.parent / "memoire_entrainement"
            if self.substrat_2d.store_dir.name == "memoire"
            else self.substrat_2d.store_dir / "_memoire_entrainement"
        )
        self.moteur_entrainement = MoteurEntrainementAlix0Token(store_dir=train_dir)
        self.pont_raisonnement = PontRaisonnementAutonome(substrat_2d=self.substrat_2d)
        self.cortex_reflexion = CortexReflexionMultiEtapes(
            substrat_2d=self.substrat_2d,
            pont_raisonnement=self.pont_raisonnement,
        )
        # Moteur Délibératif Double STRIC (V1..V5, O4≻O3≻O2≻O1≻O5, 85 Skills VERALUME, Évaluateur Anti-Récidive sur C:)
        self.moteur_double_stric = MoteurDoubleSTRIC(
            substrat_2d=self.substrat_2d,
            immunite=self.immunite,
            eval_db_path=self.substrat_2d.store_dir / "evaluateur_reponses.sqlite",
            persist_eval=True,
        )
        # Noyau d'Identité, Personnalité Vivante & Mémoire Propre (STRICTEMENT SÉPARÉ des 5M fiches `memoire/` !)
        if identite is not None:
            self.identite = identite
        else:
            id_dir = (
                self.substrat_2d.store_dir.parent / "memoire_identite"
                if self.substrat_2d.store_dir.name == "memoire"
                else self.substrat_2d.store_dir / "_memoire_identite"
            )
            self.identite = NoyauIdentiteAlix(store_dir=id_dir)

        # Handles des organes Amont 0-token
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
        self._ksil_os = None
        self._bus_unifie = None
        self._bridge_math = None
        self._bridge_logic = None
        self._bridge_lmh = None
        self._bridge_ast = None
        self._bridge_ungrounded = None
        self._arbo_available = False
        self._arbo_instance = None

        self._init_lmh()
        if enable_bus_unifie:
            self._init_bus_unifie()
        if enable_ksil_os:
            self._init_ksil_os()
        if enable_formal:
            self._init_formal()
        if enable_cortex_bridge:
            self._init_cortex_bridge()
        if enable_traducteur_sens:
            self._init_traducteur_sens()
        if enable_c_core:
            self._init_c_core()
        if enable_arborescence:
            self._init_arborescence_flag()

    def close(self) -> None:
        if self._ksil_os is not None:
            try:
                self._ksil_os.close()
            except Exception:
                pass
        if getattr(self, "moteur_double_stric", None) is not None:
            try:
                self.moteur_double_stric.close()
            except Exception:
                pass
        if getattr(self, "identite", None) is not None:
            try:
                self.identite.close()
            except Exception:
                pass

    # ------------------------------------------------------------------
    # INITIALISATION PROPRE ET PORTABLE (C:\Alix OU D:\) DE CHAQUE ORGANE
    # ------------------------------------------------------------------

    def _init_lmh(self) -> None:
        try:
            from lmh_cosmos.normaliseur_qc import normalize_qc
            from lmh_cosmos.lang_qc import detect_out_of_core
            self._lmh_normalize = normalize_qc
            self._lmh_out_of_core = detect_out_of_core
        except Exception:
            pass

    def _init_bus_unifie(self) -> None:
        if self.dir_v4 is None:
            return
        try:
            import alix_bus_unifie_total as abut

            # Redirection dynamique vers C:\Alix ou D:\
            abut.CERVEAU_DIR = self.dir_v4
            if self.dir_lmh:
                abut.LMH_COSMOS_DIR = self.dir_lmh
            if self.dir_ccore:
                abut.C_ALIX_CORE_DIR = self.dir_ccore
            if self.dir_eco:
                abut.ECO_DIR = self.dir_eco
            if self.dir_unif:
                abut.UNIF_SRC = self.dir_unif
            if self.dir_ksil:
                abut.DB_DIR = self.dir_ksil / "shards_cathedrale_v4"
            if self.dir_ts:
                abut.ARCHIVE_SENS_DB = self.dir_ts / "Etat" / "archive_sens_universel.db"
            abut.CAUSAL_DB = self.dir_v4 / "alix_causal_backend_v10.db"

            self._bus_unifie = abut.get_bus_unifie()
        except Exception:
            self._bus_unifie = None

    def _init_ksil_os(self) -> None:
        if self.dir_ksil is None:
            return
        try:
            # S'assurer que D:\Moteur_Predictif_Ecosystemique et D:\Modele_KSIL_Sans_Tokens sont en tête de sys.path AVANT l'import
            for d in (self.dir_eco, self.dir_unif, self.dir_ksil):
                if d is not None:
                    s = str(d)
                    if s in sys.path:
                        sys.path.remove(s)
                    sys.path.insert(0, s)
            import ksil_os as kos

            if self.dir_eco:
                kos.ECO_DIR = self.dir_eco
            if self.dir_unif:
                kos.ALIX_SRC = self.dir_unif
            mmap_p = self.dir_ksil / "alix_ksil_unifie.bin"
            self._ksil_os = kos.KSILUnifiedOS(mmap_path=mmap_p, enable_heimdall=False)
        except Exception:
            self._ksil_os = None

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

    def _init_cortex_bridge(self) -> None:
        if self.dir_v4 is None:
            return
        try:
            import alix_kernel_cortex_bridge as akcb

            if self.dir_unif:
                akcb.ALIX_SRC = self.dir_unif
            if self.dir_ksil:
                akcb.KSIL_DIR = self.dir_ksil
                akcb.DB_DIR = self.dir_ksil / "shards_cathedrale_v4"
            akcb.CERVEAU_DIR = self.dir_v4

            self._bridge_math = akcb.try_solve_natural_math
            self._bridge_logic = akcb.try_solve_natural_logic
            self._bridge_lmh = akcb.try_lmh_general_modal
            self._bridge_ast = akcb.try_live_python_ast
            self._bridge_ungrounded = getattr(akcb, "detect_ungrounded_entity_or_future", None)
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

    def _init_c_core(self) -> None:
        if self.dir_ccore is None:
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

            brain_dir = None
            for cand in (self.dir_v4, self.dir_ccore):
                if cand is not None and cand.exists() and any(cand.glob("shard_*.bin")):
                    brain_dir = cand
                    break
            if brain_dir is None:
                return

            self._c_bridge = acb.AlixCCoreBridge(brain_dir=str(brain_dir), dll_path=dll_p)
            self._c_synth = synth_answer
        except Exception:
            self._c_bridge = None

    def _init_arborescence_flag(self) -> None:
        if self.dir_v4 is not None and (self.dir_v4 / "alix_arborescence_systemique.py").exists():
            self._arbo_available = True

    def _get_arbo(self) -> Any:
        if not self._arbo_available:
            return None
        if self._arbo_instance is not None:
            return self._arbo_instance
        try:
            import sqlite3
            from alix_arborescence_systemique import AlixPenseeArborescente
            from cerveau_v4_engine import AlixCerveauV4

            cerveau = AlixCerveauV4(self.dir_v4)
            db_dir = (self.dir_ksil / "shards_cathedrale_v4") if self.dir_ksil else None
            cons = []
            for name in (
                "cathedrale_generics_atomic.db",
                "cathedrale_manuels_logique.db",
                "cathedrale_wikipedia_souveraine.db",
                "cathedrale_conceptnet_mit.db",
            ):
                p = (db_dir / name) if db_dir else None
                cons.append(sqlite3.connect(str(p)) if (p and p.exists()) else None)
            self._arbo_instance = AlixPenseeArborescente(
                cerveau_v4=cerveau,
                con_props=cons[0],
                con_man=cons[1],
                con_wiki=cons[2],
                con_sav=cons[3],
            )
            return self._arbo_instance
        except Exception:
            self._arbo_available = False
            return None

    def organes_actifs(self) -> Dict[str, Any]:
        base = {
            "lmh_normaliseur_qc": self._lmh_normalize is not None,
            "bus_unifie_22_solveurs": self._bus_unifie is not None,
            "ksil_os_mmap_cegis_eco": self._ksil_os is not None,
            "logomate_v17_hades_poseidon": self._logomate_v17 is not None,
            "cortex_bridge_math_logic_ast": self._bridge_math is not None,
            "traducteur_sens_18_domaines": self._ts_traduire is not None,
            "substrat_2d_mmap": True,
            "memoire_pratique_qc_mmap": self.memoire_pratique is not None and len(self.memoire_pratique.entries) > 0,
            "executeur_outils_pc_th117": self.executeur_pc is not None,
            "competences_operationnelles_0token": bool(self.enable_competences_op),
            "moteur_scenarios_brier_0token": bool(self.enable_scenarios),
            "meta_apprenant_0token": self.meta_apprenant is not None,
            "etat_interne_veralume_cpc_v13": self.etat_interne is not None,
            "identite_memoire_propre_alix": self.identite.memoire_propre.stats(),
            "sculpteur_salle_3d_threejs": self.sculpteur_salle is not None,
            "presence_dialogue_multitour_0token": True,
            "cycle_circadien_sommeil_0token": True,
            "moteur_graphe_multihop_0token": True,
            "moteur_agentif_multietapes_th117": True,
            "analyseur_discours_comprehension_0token": True,
            "cortex_isa_v3_80primitives_karttunen": True,
            "cerveau_raisonnement_autonome_C": self.pont_raisonnement.stats(),
            "double_stric_deliberatif_0token": True,
            "skills_veralume_79_C": self.moteur_double_stric.registre_skills.stats(),
            "evaluateur_reponses_anti_recidive": self.moteur_double_stric.evaluateur.stats(),
            "memoire_procedurale_playbooks_mmap": self.memoire_procedurale is not None and self.memoire_procedurale.stats()["total_procedures"] > 0,
            "c_core_10_cartouches_dll": self._c_bridge is not None,
            "arborescence_v15_lazy": self._arbo_available,
            "distillateur_amont_0llm": True,
            "bouche_aval_active": self.bouche is not None,
            "bouche_type": type(self.bouche).__name__ if self.bouche is not None else "Niveau0",
        }
        if self.immunite is not None:
            base["immunite"] = self.immunite.organes_actifs()
        base["sources_0llm"] = self._cascade_sources.organes_actifs()
        return base

    # ------------------------------------------------------------------
    # ÉTAGE 0..3 : RÉSOLUTION 100 % AMONT (0 TOKEN)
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

        # 0-bis. Résolution d'anaphore de comparaison multi-tours ("Et par rapport au REER ?" / "Compare ça avec SSD")
        anaph = self.memoire_travail.resoudre_anaphore_comparaison(raw_q)
        if anaph:
            raw_q = anaph
        suivi_ana = self.memoire_travail.resoudre_anaphore_suivi(raw_q)
        if suivi_ana:
            if suivi_ana.startswith(("DIAGNOSTIC_SUIVI:", "DIRECT_SUIVI:")):
                tag_s, msg_ds = suivi_ana.split(":", 1)
                msg_ds = msg_ds.strip()
                org_s = "Memoire_Travail/SUIVI_DIAGNOSTIC" if tag_s == "DIAGNOSTIC_SUIVI" else "Memoire_Travail/SUIVI_CONTRASTE_MNEG"
                return PreuveAmont(
                    question_brute=question,
                    question_normalisee=raw_q,
                    registre_qc="R2_BANC_DE_BOIS",
                    organe_source=org_s,
                    statut="PROUVE",
                    signe_logique=1,
                    synthese_niveau0=msg_ds,
                    faits_prouves=[msg_ds],
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={"operationnel_verbatim": True},
                )
            raw_q = suivi_ana

        # 0. Audit épistémique d'entrée (VERITAS + F1..F9 + Lucifer Nœud D — zéro censure)
        alertes_in: List[str] = []
        if self.immunite is not None:
            aud = self.immunite.auditer_entree(raw_q)
            alertes_in = aud.get("alertes") or []

        # 0-ter. Relances qui réécrivent la dernière sortie ou naviguent le fil (résumé, retour sujet, justification),
        # AVANT LMH / scénarios / 5M fiches pour éviter toute collision lexicale ou fausse ambiguïté.
        recon_cf = self.memoire_travail.reconstruire_contre_fait(raw_q)
        if recon_cf:
            raw_q = recon_cf
        res_rew = self.memoire_travail.traiter_reecriture_sortie(raw_q) or self.memoire_travail.traiter_fil_et_justification(
            raw_q, pont_raisonnement=self.pont_raisonnement
        )
        if res_rew is not None:
            return PreuveAmont(
                question_brute=question,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source=f"Memoire_Travail/{res_rew['type']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_rew["reponse"],
                faits_prouves=[res_rew["reponse"]],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "suivi_concept": res_rew.get("concept")},
            )

        # Alias et fautes fréquentes, avant la sonde encyclopédique.
        raw_q = re.sub(r"\btfsa\b", "CELI", raw_q, flags=re.I)
        raw_q = re.sub(r"\bfotosynthese\b", "photosynthese", raw_q, flags=re.I)
        raw_q = re.sub(r"\bkeskon\s+appelle\b", "c'est quoi", raw_q, flags=re.I)
        raw_q = re.sub(r"\bfotosintese\b", "photosynthese", raw_q, flags=re.I)

        # Intention nette : calcul, blague, symptôme — ne pas ouvrir le dictionnaire.
        m_calc = re.search(
            r"(?:combien\s+font|calcule|ca\s+fait|ça\s+fait)?\s*(\d{1,6})\s*(?:fois|x|\*|multipli[ée]e?\s+par)\s*(\d{1,6})\s*\??$",
            raw_q,
            re.I,
        )
        if m_calc:
            a_n, b_n = int(m_calc.group(1)), int(m_calc.group(2))
            prod = a_n * b_n
            msg_c = f"{a_n} fois {b_n}, ça fait {prod}."
            return PreuveAmont(
                question_brute=question,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source="Calcul_Exact_0Token",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=msg_c,
                faits_prouves=[msg_c],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True},
            )
        if re.search(r"\b(?:raconte|dis)(?:[- ]moi)?\s+(?:une\s+)?blague\b", raw_q, re.I):
            msg_b = "Je n'ai pas de blague en réserve. Si tu veux, on peut plutôt démonter un jeu de mots ou un passage."
            return PreuveAmont(
                question_brute=question,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source="Intention_Hors_Dictionnaire",
                statut="ABSTENTION",
                signe_logique=0,
                synthese_niveau0=msg_b,
                faits_prouves=[],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True},
            )
        if re.search(r"\b(?:j'ai|jai)\s+mal\b|\bmal\s+(?:a|à)\s+la\s+tete\b|\bmal\s+de\s+tete\b", raw_q, re.I):
            msg_s = (
                "Je ne pose pas de diagnostic médical. Si la douleur est forte, soudaine, ou avec d'autres signes "
                "inquiétants, il faut un professionnel de santé. Sinon, dis-moi ce que tu veux comprendre, sans que j'invente une cause."
            )
            return PreuveAmont(
                question_brute=question,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source="Intention_Sante_Prudente",
                statut="ABSTENTION",
                signe_logique=0,
                synthese_niveau0=msg_s,
                faits_prouves=[],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True},
            )

        low_raw = raw_q.lower()

        # 1A-bis0. Cerveau de Raisonnement & Liaison Autonome sur C: (Logique, Maths, Ponts 3,45M arêtes causales/ConceptNet)
        res_sym = self.pont_raisonnement.executer_demande_conversation(raw_q)
        if res_sym is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source=res_sym["mode"],
                statut=res_sym.get("statut_pipeline", "PROUVE"),
                signe_logique=int(res_sym.get("signe_logique", 1)),
                synthese_niveau0=res_sym["synthese"],
                faits_prouves=res_sym.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True},
            )

        # 1A-bis. Cortex ISA V3 Passe 1 (Audit naturel, Arbitrage Multi-Sources, Oubli & Suivi multi-tours sur texte en mémoire)
        res_v3 = self.cortex_isa_v3.executer_demande(raw_q, analyseur_v2=self.analyseur_discours)
        if res_v3 is not None:
            st_v3 = res_v3.get("statut_pipeline", "PROUVE")
            sg_v3 = int(res_v3.get("signe_logique", 1))
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source=res_v3["mode"],
                statut=st_v3,
                signe_logique=sg_v3,
                synthese_niveau0=res_v3["synthese"],
                faits_prouves=res_v3.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "isa_v3_data": res_v3.get("data") or {}},
            )

        res_disc = self.analyseur_discours.executer(raw_q)
        if res_disc is not None:
            st_d = "REFUTE" if "REFUTE" in str(res_disc.get("mode", "")) or "CONTRADICTION" in str(res_disc.get("mode", "")) else (
                "ABSTENTION" if "NON_MENTIONNE" in str(res_disc.get("mode", "")) else "PROUVE"
            )
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source=f"Analyseur_Discours_0Token/{res_disc['mode']}",
                statut=st_d,
                signe_logique=-1 if st_d == "REFUTE" else (0 if st_d == "ABSTENTION" else 1),
                synthese_niveau0=res_disc["synthese"],
                faits_prouves=res_disc.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "discours_data": res_disc.get("data") or {}},
            )

        # 1A-ter. Cortex ISA V3 Passe 2 (Capture naturelle SANS PRÉFIXE d'un texte collé seul ou texte + question)
        res_v3_auto = self.cortex_isa_v3.auto_analyser_texte_libre(raw_q)
        if res_v3_auto is not None:
            st_v3 = res_v3_auto.get("statut_pipeline", "PROUVE")
            sg_v3 = int(res_v3_auto.get("signe_logique", 1))
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source=res_v3_auto["mode"],
                statut=st_v3,
                signe_logique=sg_v3,
                synthese_niveau0=res_v3_auto["synthese"],
                faits_prouves=res_v3_auto.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "isa_v3_data": res_v3_auto.get("data") or {}},
            )

        # 1A-ter2. Noyau d'Identité, Personnalité & Mémoire Propre (AVANT LMH & 5M fiches Wikipédia !)
        # Empêche toute question adressée directement à Alix ("toi de quoi aimerais-tu jaser", "es-tu capable de réfléchir",
        # "tu as choisi ce film au hasard", "retiens que...") de tomber par collision dans les 5M fiches encyclopédiques.
        res_id = self.identite.traiter_dialogue_identitaire(
            raw_q,
            memoire_travail=self.memoire_travail,
            etat_interne=self.etat_interne,
            substrat_2d=self.substrat_2d,
            evaluateur=self.moteur_double_stric.evaluateur,
        )
        if res_id is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source=f"Noyau_Identite_Alix/{res_id['type']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_id["reponse"],
                faits_prouves=[res_id["reponse"]],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "identite_type": res_id["type"], "identite_data": res_id.get("data") or {}},
            )

        # 1A-ter3. Moteur d'Entraînement & d'Acquisition de Capacités 0-Token (bilan, non-régression, apprentissage 1-coup)
        res_gym = self.moteur_entrainement.executer_demande_conversation(raw_q, self)
        if res_gym is not None:
            st_g = str(res_gym.get("statut") or "PROUVE")
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=raw_q,
                registre_qc="R2_BANC_DE_BOIS",
                organe_source=res_gym["mode"],
                statut=st_g,
                signe_logique=-1 if st_g == "REFUTE" else 1,
                synthese_niveau0=res_gym["synthese"],
                faits_prouves=res_gym.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "gym_data": res_gym.get("data") or {}},
            )

        # 1A. Préfixes directs Bus / KSIL (`eco:`, `lean:`, `github:`, `def `, `smt:`, `stoich:`, `lmh:`...)
        # Court-circuite la normalisation QC qui altérerait le code ou les symboles formels !
        is_direct_formal_cmd = low_raw.startswith(_BUS_PREFIXES) or low_raw.startswith(_KSIL_PREFIXES) or (
            ("->" in raw_q or "=>" in raw_q) and ("," in raw_q or ";" in raw_q)
        )

        # 1A-quater. M1 (Décodeur de Signal Brut ISA V3) branché devant TOUTES les entrées naturelles
        # Nettoie les fautes, homophones grammaticaux (ces/sa/son) et mots collés AVANT LMH et la recherche 1M !
        has_local_path = bool(re.search(r"[A-Za-z]:\\|/[a-zA-Z0-9_.-]+/", raw_q))
        q_m1 = raw_q
        m1_corrs: List[Dict[str, Any]] = []
        if not is_direct_formal_cmd and not has_local_path:
            dec_m1 = self.cortex_isa_v3.m1.decoder(raw_q)
            if dec_m1.texte_normalise:
                q_m1 = dec_m1.texte_normalise
                m1_corrs = list(dec_m1.corrections)

        q_norm = q_m1
        registre = "R2_BANC_DE_BOIS"
        if not is_direct_formal_cmd:
            # 1B. Normalisation québécoise 0-LLM (LMH-Cosmos) sur l'entrée déjà nettoyée par M1
            if self._lmh_normalize is not None:
                nr = self._lmh_normalize(q_m1)
                registre = nr.detected_register.name
                if nr.status == "AMBIGUOUS_INPUT":
                    # Lever les fausses ambiguïtés QC grammaticalement non ambiguës :
                    #   1) "plus <adj> (que)" (comparatif +P) ou "ne/n' ... plus" (négation ¬P explicite)
                    #   2) "<préposition ou verbe> sa <nom>" -> 100 % possessif ("sa"), jamais pronom ("ça")
                    amb_toks = [a.token.lower() for a in nr.ambiguous_tokens]
                    low_m1 = q_m1.lower()
                    is_clear_comparative_plus = (
                        amb_toks == ["plus"]
                        and bool(
                            re.search(
                                r"\b(?:est|sont|etait|était|sera|soit|semble|devient|reste|le|la|les|beaucoup|bien|encore|liquide|fluide|objet|systeme|système|modele|modèle|moteur|cache|disque|freine|roule|chauffe|dissout|produit)\s+plus\s+[a-zà-ÿ]{3,}|\bplus\s+[a-zà-ÿ]{3,}\s+(?:que\b|qu')|(?:\bne\s+|\bn')[a-zà-ÿ' ]{1,18}\bplus\b",
                                low_m1,
                            )
                        )
                    )
                    is_clear_possessive_sa = (
                        amb_toks == ["sa"]
                        and bool(
                            re.search(
                                r"\b(?:est|etait|était|sera|devient|reste|sur|dans|avec|pour|de|a|à|par|sans|contre|vers|sous|selon|malgre|malgré|pourquoi|sortir|prendre|garder|perdre|montrer|laisser|proteger|protéger|payer|vendre|changer|verifier|vérifier|suivre|reduire|réduire|augmenter|doubler|couper|fermer|ouvrir|tenir|donner|mettre|faire)\s+sa\s+[a-zà-ÿ]{3,}|\bsa\s+propre\s+[a-zà-ÿ]{3,}",
                                low_m1,
                            )
                        )
                    )
                    if not (is_clear_comparative_plus or is_clear_possessive_sa):
                        toks = ", ".join(f"'{a.token}' ({' / '.join(a.candidates)})" for a in nr.ambiguous_tokens)
                        return PreuveAmont(
                            question_brute=raw_q,
                            question_normalisee=nr.normalized_text,
                            registre_qc=registre,
                            organe_source="LMH_Normaliseur_QC",
                            statut="AMBIGU",
                            signe_logique=0,
                            synthese_niveau0=f"Ambiguïté d'entrée détectée sur {toks} — précise le sens voulu avant que je tranche.",
                            alertes_lucifer=alertes_in,
                            elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        )
                    q_norm = q_m1
                else:
                    q_norm = nr.normalized_text or q_m1

            # 1C. Détection honnête hors-noyau (ironie / contrefactuel / focus)
            if self._lmh_out_of_core is not None:
                ooc = self._lmh_out_of_core(q_m1)
                if ooc is not None:
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source="LMH_OutOfCore",
                        statut="OUT_OF_CORE",
                        signe_logique=0,
                        synthese_niveau0=f"Hors noyau logique ({ooc.category.name}) : {ooc.reason}.",
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    )

        # 1D-bis. Pilier 3 (Forme Agentique) — Planificateur Multi-Étapes sous Gardien TH117 (Lecture auto + Approbation écriture/Python)
        res_ag = self.moteur_agentif.executer_demande(
            raw_q,
            substrat_2d=self.substrat_2d,
            memoire_procedurale=self.memoire_procedurale,
            etat_interne=self.etat_interne,
        )
        if res_ag is not None:
            if res_ag.statut == "BLOQUE_TH117":
                st_ag, sg_ag = "REFUTE", -1
            elif res_ag.statut == "ATTENTE_APPROBATION_TH117":
                st_ag, sg_ag = "ATTENTE_APPROBATION", 0
            else:
                st_ag, sg_ag = "PROUVE", 1
            etapes_ser = [
                {"num": e.num, "action": e.action, "statut": e.statut, "detail": e.detail, "elapsed_ms": e.elapsed_ms}
                for e in (res_ag.etapes or [])
            ]
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Moteur_Agentif_TH117/{res_ag.mission}",
                statut=st_ag,
                signe_logique=sg_ag,
                synthese_niveau0=res_ag.synthese,
                faits_prouves=[f"Mission {res_ag.mission} ({len(etapes_ser)} étapes)"],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={
                    "operationnel_verbatim": True,
                    "mission_agentive": res_ag.mission,
                    "nb_etapes": len(etapes_ser),
                    "etapes_agent": etapes_ser,
                    "action_en_attente": (res_ag.details or {}).get("action_en_attente"),
                    "agent_details": res_ag.details,
                },
            )

        # 1D. Détection d'action PC (<OP_JSON>, 0 token) VERROUILLÉE PAR GARDIEN TH117 (Lean 4)
        op_pc = detecter_action_outil_pc(q_norm) or detecter_action_outil_pc(raw_q)
        if op_pc is not None:
            op_name = str(op_pc.get("op") or "unknown")
            target = str(op_pc.get("target") or "")
            if self.immunite is not None:
                ok_g, motif_g = self.immunite.autoriser_action_pc(op_name, target)
                if not ok_g:
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source="Gardien_TH117",
                        statut="REFUTE",
                        signe_logique=-1,
                        synthese_niveau0=f"Action PC refusée par le Gardien TH117 : {motif_g}.",
                        faits_prouves=[motif_g],
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    )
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
                details={"op_pc": op_pc},
            )

        # 1E. Niveau 2 Opérationnel — Calculateurs Exacts & Générateurs de Documents QC (0 token)
        if self.enable_competences_op:
            res_op = executer_competence_operationnelle(raw_q)
            if res_op is not None:
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source=f"Competence_Operationnelle/{res_op.competence}",
                    statut="PROUVE",
                    signe_logique=1,
                    synthese_niveau0=res_op.synthese,
                    faits_prouves=res_op.faits_prouves,
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={
                        "operationnel_verbatim": True,
                        "competence": res_op.competence,
                        "categorie": res_op.categorie,
                        "est_document": res_op.est_document,
                        "nom_fichier_suggere": res_op.nom_fichier_suggere,
                        "data": res_op.details,
                    },
                )

        # 1E-bis. Capacités Dynamiques 0-Token apprises par le Moteur d'Entraînement (Diagnostics, Calculateurs AST, Gabarits)
        res_cap_dyn = self.moteur_entrainement.registre_capacites.executer(raw_q) or (
            self.moteur_entrainement.registre_capacites.executer(q_norm) if q_norm != raw_q else None
        )
        if res_cap_dyn is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Capacite_Dynamique/{res_cap_dyn['type_cap']}:{res_cap_dyn['cid']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_cap_dyn["synthese"],
                faits_prouves=res_cap_dyn.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "capacite_dynamique": res_cap_dyn},
            )

        # 1F. Moteur de Scénarios & Prévision Apprenant (Multi-Zoom Duguay, Monte Carlo, Et-Si 2D, Brier)
        if self.enable_scenarios:
            res_sc = executer_moteur_scenarios(
                raw_q,
                substrat_2d=self.substrat_2d,
                memoire_scenarios=self.memoire_scenarios,
            )
            if res_sc is not None:
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source=f"Moteur_Scenarios/{res_sc['modele']}",
                    statut="PROUVE",
                    signe_logique=1,
                    synthese_niveau0=res_sc["synthese"],
                    faits_prouves=res_sc.get("faits") or [],
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={
                        "operationnel_verbatim": True,
                        "modele_scenario": res_sc["modele"],
                        "data": res_sc.get("data") or {},
                    },
                )

        # 1G. État Vivant d'Humour & Répartie Pince-sans-rire (0 token · Coupe-circuit Violation Bénigne en urgence)
        if self.etat_interne is not None:
            sig_hum = detecter_signal_humain(raw_q)["signal"]
            res_hum = self.etat_interne.humour.repondre_humour_ou_taquinerie(raw_q, signal_humain=sig_hum)
            if res_hum is not None:
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source=f"Humour_Vivant/{res_hum['type']}",
                    statut="PROUVE",
                    signe_logique=1,
                    synthese_niveau0=res_hum["reponse"],
                    faits_prouves=[res_hum["reponse"]],
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={
                        "operationnel_verbatim": True,
                        "humour_theme": res_hum["theme"],
                        "humour_hid": res_hum["hid"],
                    },
                )

        # 1G-bis. Atelier Poétique 0-Token (scansion réelle, rimes, récitation classiques, haïkus 5-7-5, quatrains, poèmes ancrés 2D)
        res_poe = self.atelier_poesie.repondre_poesie(
            raw_q,
            substrat_2d=self.substrat_2d,
            etat_interne=self.etat_interne,
        )
        if res_poe is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Atelier_Poesie_0Token/{res_poe['mode']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_poe["synthese"],
                faits_prouves=res_poe.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={
                    "operationnel_verbatim": True,
                    "poesie_mode": res_poe["mode"],
                    "data": res_poe.get("data") or {},
                },
            )

        # 1G-ter. Exploration de l'Inconnu & Innovation en 6 Paliers (Méthode Christian Duguay · 0 token · Live 1M+)
        res_innov = self.moteur_innovation_6p.executer(raw_q, substrat_2d=self.substrat_2d)
        if res_innov is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Moteur_Innovation_6Paliers/{res_innov['mode']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_innov["synthese"],
                faits_prouves=res_innov.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "innovation_data": res_innov.get("data") or {}},
            )

        res_expl = self.explorateur_inconnu.executer(raw_q, substrat_2d=self.substrat_2d)
        if res_expl is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Explorateur_Inconnu_0Token/{res_expl['mode']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_expl["synthese"],
                faits_prouves=res_expl.get("faits") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "exploration_data": res_expl.get("data") or {}},
            )

        # 1H. Sculpteur 3D Three.js de la Salle d'Alix (0 token · Code Three.js réel validé par sandbox TH117)
        if self.sculpteur_salle is not None:
            res_s = self.sculpteur_salle.sculpter_depuis_demande(
                raw_q,
                etat_interne=(self.etat_interne.etat if self.etat_interne is not None else None),
            )
            if res_s is not None:
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source="Sculpteur_Salle_3D/THREEJS",
                    statut="PROUVE",
                    signe_logique=1,
                    synthese_niveau0=res_s["resume"],
                    faits_prouves=[res_s["resume"]],
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={
                        "operationnel_verbatim": True,
                        "salle_update": res_s,
                    },
                )

        # 1I. Mémoire de Travail Multi-Tours ("plus simple", "exemple", "piège", "va plus loin") + Présence Conversationnelle Vivante
        res_suivi = self.memoire_travail.traiter_relance_suivi(raw_q, pont_raisonnement=self.pont_raisonnement)
        if res_suivi is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Memoire_Travail/{res_suivi['type']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_suivi["reponse"],
                faits_prouves=[res_suivi["reponse"]],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "suivi_concept": res_suivi["concept"]},
            )

        res_pres = self.presence_dialogue.repondre_presence(
            raw_q,
            etat_interne=self.etat_interne,
            substrat_2d=self.substrat_2d,
            sculpteur_salle=self.sculpteur_salle,
        )
        if res_pres is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Presence_Dialogue/{res_pres['type']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_pres["reponse"],
                faits_prouves=[res_pres["reponse"]],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "presence_type": res_pres["type"]},
            )

        # 1J. Pilier 1 (Cycle de Sommeil) & Pilier 2 (Raisonnement Multi-Sauts / Arbitrage / Challenge Popper)
        if re.match(r"^(?:lance(?:r)?\s+(?:un\s+)?cycle\s+de\s+sommeil|consolide(?:r)?\s+(?:ta|la)\s+m[ée]moire|fais\s+ton\s+sommeil)(?:\s+alix)?[\s!.?]*$", raw_q, re.I):
            rep_s = self.cycle_sommeil.executer_cycle_sommeil(simulation=False)
            msg_s = (
                f"🌙 Cycle de sommeil circadien terminé ({rep_s['statut']} en {rep_s['elapsed_ms']} ms · 0 token) : "
                f"OR intactes={rep_s['integrite_apres']['fiches_or']}, "
                f"doublons fusionnés={rep_s['assainissement']['doublons_seuil_fusionnes']}, "
                f"+{rep_s['ponts_emergents']['ponts_emergents_tisses']} ponts 2D tissés, "
                f"conflits M- isolés={rep_s['assainissement']['conflits_mneg_or_detectes']}."
            )
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source="Cycle_Sommeil_Circadien/CONSOLIDATION",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=msg_s,
                faits_prouves=[msg_s],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "sommeil": rep_s},
            )

        res_mh = self.moteur_multihop.executer_demande(raw_q)
        if res_mh is not None:
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source=f"Moteur_MultiHop/{res_mh['mode']}",
                statut="PROUVE",
                signe_logique=1,
                synthese_niveau0=res_mh["synthese"],
                faits_prouves=res_mh.get("concepts") or [],
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"operationnel_verbatim": True, "multihop": res_mh},
            )

        # 2A. Bus Unifié Total (22 Solveurs Kernel sur préfixes explicites `stoich:`, `smt:`, `lmh:`...)
        if self._bus_unifie is not None and low_raw.startswith(_BUS_PREFIXES):
            try:
                bres = self._bus_unifie.dispatch_solveur(raw_q)
                if bres and bres.get("answer"):
                    st_b = "REFUTE" if str(bres.get("status", "")).upper() in ("CONTREDIT", "UNSAT", "FAUX") else "PROUVE"
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source=f"Bus_Unifie/{bres.get('mode', 'SOLVEUR')}",
                        statut=st_b,
                        signe_logique=-1 if st_b == "REFUTE" else 1,
                        synthese_niveau0=str(bres["answer"]),
                        faits_prouves=[str(bres["answer"])],
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        details={"bus": bres},
                    )
            except Exception:
                pass

        # 2B. ALIX KSIL OS v1.2 (SAT `A->B`, Algèbre `LHS=RHS`, `lean:`, `github:`, `eco:`, `def ` CEGIS AST)
        if self._ksil_os is not None and (
            is_direct_formal_cmd
            or ("=" in raw_q and not re.search(r"\b(est[- ]ce|quel|comment|pourquoi|maximiser|minimiser)\b", low_raw))
        ):
            try:
                kres = self._ksil_os.query(raw_q)
                kst = str(kres.get("status") or "").upper()
                if kst in ("VALIDE", "CONTREDIT", "REPARE", "OK"):
                    dom = str(kres.get("domain") or "KSIL")
                    detail = str(
                        kres.get("detail")
                        or kres.get("favori")
                        or kres.get("repaired_code")
                        or kres.get("proof")
                        or kres.get("route")
                        or kst
                    )
                    if dom == "CAUSALITE_ECOSYSTEMIQUE":
                        detail = f"{kres.get('title', 'scénario')} (zoom {kres.get('zoom')}, régime {kres.get('regime')}) : scénario dominant {kres.get('favori')}"
                    st_k = "REFUTE" if kst == "CONTREDIT" else "PROUVE"
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source=f"KSIL_OS/{dom}",
                        statut=st_k,
                        signe_logique=-1 if st_k == "REFUTE" else 1,
                        synthese_niveau0=f"[KSIL {dom} | {kst}] {detail}",
                        faits_prouves=[detail],
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        details={"ksil": kres},
                    )
            except Exception:
                pass

        # 2C. Solveurs Formels Exacts V17 (LP Poséidon, SAT/CDCL Hadès C99, SymPy)
        if self._compilateur_nl is not None and self._logomate_v17 is not None:
            for cand_q in (raw_q, q_norm):
                spec = self._compilateur_nl(cand_q)
                if spec is not None:
                    preuve_f = self._logomate_v17.executer_specification_formelle(spec)
                    # Ignorer les faux matchs d'ordonnancement IDL en prose courante (ex. "avant d'appeler", "avant de retirer" -> 0 vars, 0 clauses)
                    if (
                        "Hades" in str(preuve_f.organe)
                        and "0 vars, 0 clauses" in str(preuve_f.resume)
                        and (
                            re.search(r"\bavant\s+(?:de\s+|d')", low_raw)
                            or not re.search(r"\b(?:tache|tâche|ordonnanc|<=|>=)\b", low_raw)
                        )
                    ):
                        continue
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
                            alertes_lucifer=alertes_in,
                            elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                            details={"donnees": preuve_f.donnees},
                        )

        # 2D. Cortex Bridge (Maths naturelles FR/EN + Logique/Syllogismes + LMH Modal + AST Live)
        for tag_b, fn_b in (
            ("MATH_EXACT", self._bridge_math),
            ("LOGIQUE_FORMELLE", self._bridge_logic),
            ("LMH_MODAL", self._bridge_lmh),
        ):
            if fn_b is None:
                continue
            try:
                br = fn_b(q_norm) or fn_b(raw_q)
                if isinstance(br, dict) and br.get("answer") and str(br.get("status", "VALIDE")).upper() != "INCONNU":
                    ans = str(br["answer"]).strip()
                    st_br = "REFUTE" if str(br.get("status", "")).upper() in ("CONTREDIT", "FAUX", "UNSAT") else "PROUVE"
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source=f"Cortex_Bridge/{tag_b}",
                        statut=st_br,
                        signe_logique=-1 if st_br == "REFUTE" else 1,
                        synthese_niveau0=ans,
                        faits_prouves=[ans],
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        details={"bridge": br},
                    )
            except Exception:
                pass

        # 2E. Traducteur_Sens (0 LLM) -> Trame Unifiée KSIL×KAIROS×ALIX-IR v2 (18 domaines)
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
                                alertes_lucifer=alertes_in,
                                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                                details={"trame": trame, "exec": ex},
                            )
            except Exception:
                pass

        # 2E-0. Garde Souveraine Anti-Hallucination sur entités explicitement imaginaires/fictives (avant recherche 5M)
        _m_fict = re.search(
            r"\b(?:ville|pays|plan[èe]te|monde|continent|[îi]le|r[ée]gion|[ée]tat|royaume|entreprise|soci[ée]t[ée]|"
            r"personne|scientifique|auteur|th[ée]or[èe]me|moteur|appareil|entit[ée]|lieu|village|commune)\s+"
            r"(?:imaginaire|ficti(?:f|ve)|invent[ée]e?|inexistant(?:e)?)\b",
            raw_q,
            re.I,
        )
        _is_creative_req = bool(re.search(
            r"\b(?:[ée]cris|raconte|invente|imagine|po[èe]me|histoire|sc[ée]nario|roman|conte|ha[ïi]ku|blague)\b",
            low_raw,
        ))
        _asks_real_fact = bool(re.search(
            r"\b(?:quel|quelle|combien|pib|produit\s+int[ée]rieur|population|superficie|formule|exact|exacte|"
            r"chiffre|statistique|taux|budget|date|capitale|pr[ée]sident|maire|explique|donne)\b",
            low_raw,
        ))
        if _m_fict and _asks_real_fact and not _is_creative_req:
            _m_nom_fict = re.search(
                r"(?:imaginaire|ficti(?:f|ve)|invent[ée]e?|inexistant(?:e)?)\s+(?:de\s+|d'|du\s+|des\s+|nomm[ée]e?\s+)?([A-ZÀ-Ý][A-Za-zÀ-ÿ0-9' -]{2,40})",
                raw_q,
            )
            _cible_fict = _m_nom_fict.group(1).strip(" ?.!,:;") if _m_nom_fict else _m_fict.group(0)
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source="Abstention_Souveraine",
                statut="ABSTENTION",
                signe_logique=0,
                synthese_niveau0=(
                    f"Aucune donnée réelle ou chiffrée n'existe pour « {_cible_fict} » : "
                    f"il s'agit d'une entité imaginaire, donc je ne vais pas inventer de statistique à son sujet."
                ),
                requete_cherche=_cible_fict,
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"garde_entite_imaginaire": _cible_fict},
            )

        # 2E-0b. Garde Souveraine Année Future (fait/lauréat/statistique d'une année strictement future sans demande de simulation)
        _cur_year = time.localtime().tm_year
        _fut_years = [int(y) for y in re.findall(r"\b(20[2-9]\d|21\d{2})\b", raw_q) if int(y) > _cur_year]
        _is_forecast_req = bool(re.search(
            r"\b(?:sc[ée]nario|simule|simuler|pr[ée]voi|pr[ée]diction|projection|monte\s+carlo|hypoth[èe]se|si\s+|"
            r"int[ée]r[êe]ts?\s+compos[ée]s?|pr[êe]t|hypoth[èe]que|[ée]pargne|placement|investir|planifier)\b",
            low_raw,
        ))
        _asks_past_or_fact = bool(re.search(
            r"\b(?:qui\s+a\s+|quel\s+est|quelle\s+est|combien|remport[ée]|gagn[ée]|prix\s+nobel|[ée]lection|champion|"
            r"pib|population|r[ée]sultat|vainqueur|laur[ée]at|s'est\s+pass[ée]|a\s+eu\s+lieu)\b",
            low_raw,
        ))
        if _fut_years and _asks_past_or_fact and not _is_forecast_req and not _is_creative_req:
            _fy = max(_fut_years)
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source="Abstention_Souveraine",
                statut="ABSTENTION",
                signe_logique=0,
                synthese_niveau0=(
                    f"Je ne peux pas te donner un fait établi pour {_fy} : cette année est dans le futur "
                    f"(nous sommes en {_cur_year}) et l'événement n'a pas encore eu lieu."
                ),
                requete_cherche=f"evenement {_fy}",
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"garde_annee_future": _fy},
            )

        # 2E-bis. Vérifier d'abord une éventuelle RÉFUTATION M- (Règle du Feu validée en 2D, ex. "Le RAID remplace une sauvegarde ?")
        chaine_2d = self.moteur_2d.raisonner(q_norm)
        # Garde Anti-Homonyme sur noms propres composés à trait d'union (ex. "Valmont-sur-Vortex", "Zorblax-9000", "Kraznov-412") :
        # ne JAMAIS substituer un homonyme partiel réel ("Valmont" commune française) si un segment distinctif du nom composé est absent !
        if chaine_2d.verdict == "PROUVE" and chaine_2d.fiches_actives:
            _comp_names = re.findall(
                r"\b([A-ZÀ-Ý][a-zà-ÿ]{2,}(?:-(?:sur|sous|en|de|du|des|le|la|les|aux|et|[A-ZÀ-Ý][a-zà-ÿ]{2,}|\d{2,}))+)\b",
                raw_q,
            )
            _comp_stop = {"sur", "sous", "en", "de", "du", "des", "le", "la", "les", "aux", "et", "est", "ce", "il", "elle", "on", "moi", "toi"}
            _top_blob = norm_ascii(" ".join(
                f"{fx.concept} {fx.vertical.all_text()}" for fx in chaine_2d.fiches_actives[:3]
            ))
            for _cn in _comp_names:
                _parts = [norm_ascii(p) for p in _cn.split("-") if len(p) >= 2 and norm_ascii(p) not in _comp_stop]
                if len(_parts) >= 2 and not all(p in _top_blob for p in _parts):
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source="Abstention_Souveraine",
                        statut="ABSTENTION",
                        signe_logique=0,
                        synthese_niveau0=(
                            f"Je n'ai pas assez d'informations vérifiées sur « {_cn} » pour te répondre sans inventer."
                        ),
                        requete_cherche=_cn,
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        details={"garde_homonyme_compose": _cn},
                    )
        # Question de lien : une fiche 2D qui ne porte pas les deux côtés n'est pas un pont.
        m_lien_2d = re.search(
            r"(?:lien|rapport)\s+entre\s+(.+?)\s+(?:et|avec)\s+(.+?)(?:\?|$)",
            raw_q,
            re.I,
        )
        if m_lien_2d and chaine_2d.verdict == "PROUVE" and chaine_2d.fiches_actives:
            _la = norm_ascii(m_lien_2d.group(1)).replace("-", " ")
            _lb = norm_ascii(m_lien_2d.group(2)).replace("-", " ")
            _blob_l = norm_ascii(" ".join(
                f"{fx.concept} {fx.vertical.all_text()}" for fx in chaine_2d.fiches_actives[:3]
            ))
            _ta = [t for t in re.findall(r"[a-z0-9]{4,}", _la)]
            _tb = [t for t in re.findall(r"[a-z0-9]{4,}", _lb)]

            def _cote_ok(toks: list[str], brut: str) -> bool:
                if brut and brut in _blob_l:
                    return True
                if not toks:
                    return False
                if len(toks) >= 2:
                    return all(t in _blob_l for t in toks)
                return toks[0] in _blob_l

            if not (_cote_ok(_ta, _la) and _cote_ok(_tb, _lb)):
                chaine_2d.verdict = "ABSTENTION"
                chaine_2d.fiches_actives = []
                chaine_2d.requete_cherche = f"{m_lien_2d.group(1).strip()} et {m_lien_2d.group(2).strip()}"
        # Compréhension générale multi-phrases : si la prémisse noie la sonde, isoler le rhème / question cible !
        if chaine_2d.verdict == "ABSTENTION":
            focus_q = self.analyseur_discours.extraire_question_cible(raw_q)
            if (
                focus_q
                and norm_ascii(focus_q) not in {norm_ascii(raw_q), norm_ascii(q_norm)}
            ):
                chaine_focus = self.moteur_2d.raisonner(focus_q)
                if chaine_focus.verdict in ("PROUVE", "REFUTE"):
                    chaine_2d = chaine_focus
        # Couverture partielle : une fiche qui n'accroche qu'un mot d'une question composée n'est pas une preuve.
        if chaine_2d.verdict == "PROUVE" and chaine_2d.fiches_actives:
            from mmap_conceptuel_2d import _STOPWORDS_FR as _stop_q, _QUESTION_META_WORDS as _meta_q
            _qt = {
                t for t in re.findall(r"[a-z0-9]{6,}", norm_ascii(raw_q))
                if t not in _stop_q and t not in _meta_q
            }
            _dilemme = bool(re.search(
                r"\b(?:faut[- ]il|devrait[- ]on|doit[- ]on|vaut[- ]il\s+mieux)\b.+\b(?:ou|plutot que)\b",
                norm_ascii(raw_q),
            ))
            _f0 = chaine_2d.fiches_actives[0]
            _f0_fid = str(getattr(_f0, "fiche_id", "") or "")
            _f0_is_or = _f0_fid in getattr(self.substrat_2d, "_validated_fids", ())
            _f0_title_in_q = any(
                t in norm_ascii(getattr(_f0, "concept", "") or "") for t in _qt
            )
            if len(_qt) >= 3 and not _dilemme and not (_f0_is_or and _f0_title_in_q):
                _fb = norm_ascii(" ".join(
                    f"{fx.concept} {fx.vertical.all_text()}" for fx in chaine_2d.fiches_actives[:2]
                ))
                _cov = sum(1 for t in _qt if t in _fb)
                if _cov < 2:
                    chaine_2d.verdict = "ABSTENTION"
                    chaine_2d.fiches_actives = []
                    chaine_2d.requete_cherche = raw_q
        # Question causale oui/non : une définition du second terme n'est pas une réponse.
        if (
            chaine_2d.verdict == "PROUVE"
            and re.search(r"\best[- ]ce que\b.+\b(?:cause|provoque|donne)\b", raw_q, re.I)
        ):
            chaine_2d.verdict = "ABSTENTION"
            chaine_2d.fiches_actives = []
            chaine_2d.requete_cherche = raw_q
        if chaine_2d.verdict == "REFUTE":
            f0 = chaine_2d.fiches_actives[0]
            synth = rediger_refutation_mneg_prose(f0, chaine_2d.brule_declenche or "")
            faits = [f"Brûlure M- : {chaine_2d.brule_declenche}", f"Vertical CDDI : {f0.vertical.to_text()}"]
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source="Substrat_Conceptuel_2D_Mmap",
                statut="REFUTE",
                signe_logique=-1,
                synthese_niveau0=synth,
                faits_prouves=faits,
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"chaine_2d": chaine_2d},
            )

        # 2E-proc. Niveau 3 Opérationnel — Mémoire Procédurale `.mmap` (Playbooks OR étape par étape)
        if self.memoire_procedurale is not None:
            hit_proc = self.memoire_procedurale.chercher(raw_q) or (
                self.memoire_procedurale.chercher(q_norm) if q_norm != raw_q else None
            )
            if hit_proc is not None:
                proc_obj = hit_proc["procedure"]
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source=f"Memoire_Procedurale_Mmap/{proc_obj.domaine}",
                    statut="PROUVE",
                    signe_logique=1,
                    synthese_niveau0=hit_proc["texte_execution"],
                    faits_prouves=[proc_obj.titre] + proc_obj.etapes[:3],
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={
                        "operationnel_verbatim": True,
                        "pid": proc_obj.pid,
                        "score_proc": hit_proc["score"],
                        "tier": proc_obj.tier,
                        "cartouche": proc_obj.cartouche,
                    },
                )

        # 2E-ter. Mémoire Pratique & Dialogue QC `.mmap` PRIORITAIRE sur les situations personnelles / code / premiers soins
        is_def_or_comp = bool(
            re.match(
                r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|explique(?:-moi)?|quelle?\s+est\s+la\s+diff[ée]rence|qui\s+es-tu|"
                r"pourquoi\b|quels?\s+sont\s+les?\s+(?:effets?|causes?|cons[ée]quences?)|comment\s+(?:fonctionne|marche)|faut[- ]il\s+privil[ée]gier)\b",
                low_raw,
            )
        )
        is_actionable_how = bool(
            re.match(
                r"^(?:comment\s+(?:g[ée]rer|r[ée]soudre|r[ée]gler|faire\s+face|r[ée]agir|d[ée]samorcer|recadrer|poser\s+une\s+limite|dire\s+non)|que\s+faire\s+(?:quand|si|face))\b",
                low_raw,
            )
        )
        if self.memoire_pratique is not None and not is_def_or_comp:
            hit_p = self.memoire_pratique.chercher(raw_q) or (
                self.memoire_pratique.chercher(q_norm) if q_norm != raw_q else None
            )
            if hit_p is not None:
                _cat_p = str(hit_p.get("cat") or "").upper()
                _mu_p = norm_ascii(str(hit_p.get("matched_user") or ""))
                # Une maxime philosophique courte ("diff entre X pis Y") ne doit JAMAIS court-circuiter un "Comment gérer..." actionnable !
                if is_actionable_how and (_cat_p == "INTENSION_ET_REFLEXION" or _mu_p.startswith("diff entre")):
                    hit_p = None
            if hit_p is not None:
                _mp_stop = {"comment", "gerer", "faire", "avec", "pour", "dans", "plus", "moins", "tout", "bien", "quel", "quelle", "quels", "quelles", "est", "sont", "une", "des", "les", "pas", "que", "qui"}
                _q_toks = {w for w in re.findall(r"[a-z0-9]{4,}", norm_ascii(raw_q)) if w not in _mp_stop}
                _h_blob = norm_ascii(
                    str(hit_p.get("matched_user") or "") + " " + str(hit_p.get("prompt") or "") + " " + str(hit_p.get("reply") or "")
                )
                _nb_match = sum(1 for t in _q_toks if (t in _h_blob or (len(t) >= 5 and t[:5] in _h_blob)))
                _min_req = 2 if len(_q_toks) >= 3 else 1
                if _q_toks and _nb_match < _min_req:
                    hit_p = None
            if hit_p is not None:
                v_p = hit_p.get("verdict", "PROUVE")
                st_p = "REFUTE" if v_p == "REFUTE" else "PROUVE"
                sig_p = -1 if st_p == "REFUTE" else 1
                rep_p = hit_p["reply"]
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source="Memoire_Pratique_QC_Mmap",
                    statut=st_p,
                    signe_logique=sig_p,
                    synthese_niveau0=rep_p,
                    faits_prouves=[rep_p],
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={"pratique": hit_p},
                )

        # 2F. Substrat Conceptuel 2D Vivant (.mmap M+/M- local : concepts de Christian + appris 1-shot)
        if chaine_2d.verdict in ("PROUVE", "REFUTE"):
            if chaine_2d.verdict == "REFUTE":
                f0 = chaine_2d.fiches_actives[0]
                synth = rediger_refutation_mneg_prose(f0, chaine_2d.brule_declenche or "")
                faits = [f"Brûlure M- : {chaine_2d.brule_declenche}", f"Vertical CDDI : {f0.vertical.to_text()}"]
                signe = -1
            elif chaine_2d.mode_croisement and len(chaine_2d.fiches_actives) >= 2:
                fa, fb = chaine_2d.fiches_actives[0], chaine_2d.fiches_actives[1]
                synth = rediger_croisement_prose(fa, fb)
                faits = [f"{fa.concept} : {fa.vertical.to_text()}", f"{fb.concept} : {fb.vertical.to_text()}"]
                signe = 1
            else:
                f0 = chaine_2d.fiches_actives[0]
                ref_trace: Optional[Dict[str, Any]] = None
                res_ref = self.cortex_reflexion.reflechir_en_prose(
                    q_norm,
                    chaine_2d=chaine_2d,
                    identite=self.identite,
                    etat_interne=self.etat_interne,
                )
                if res_ref is not None:
                    synth = res_ref.prose_finale
                    ref_trace = res_ref.to_trace_dict()
                    if res_ref.fiche_centrale is not None and res_ref.fiche_centrale is not f0:
                        f0 = res_ref.fiche_centrale
                        chaine_2d.fiches_actives = [f0] + [fx for fx in chaine_2d.fiches_actives if fx is not f0]
                    faits = [f"Réflexion multi-étapes ({res_ref.angle}) : {', '.join(res_ref.titres_croises[:3])}"]
                    org_2f = "Substrat_Conceptuel_2D_Mmap/Reflexion_MultiEtapes"
                else:
                    faits = [f"{f0.concept} ({f0.echelle}) : {f0.vertical.to_text()}"]
                    if f0.horizontal:
                        faits.append(" ; ".join(h.to_text(f0.concept) for h in f0.horizontal[:2]))
                    synth = rediger_fiche_2d_prose(f0)
                    org_2f = "Substrat_Conceptuel_2D_Mmap"
                signe = 1
                det_2f: Dict[str, Any] = {"chaine_2d": chaine_2d}
                if ref_trace is not None:
                    det_2f["reflexion_multietapes"] = ref_trace
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source=org_2f,
                    statut=chaine_2d.verdict,
                    signe_logique=signe,
                    synthese_niveau0=synth,
                    faits_prouves=faits,
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details=det_2f,
                )
            return PreuveAmont(
                question_brute=raw_q,
                question_normalisee=q_norm,
                registre_qc=registre,
                organe_source="Substrat_Conceptuel_2D_Mmap",
                statut=chaine_2d.verdict,
                signe_logique=signe,
                synthese_niveau0=synth,
                faits_prouves=faits,
                alertes_lucifer=alertes_in,
                elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                details={"chaine_2d": chaine_2d},
            )

        # 2G. 10 Cartouches C99 (`alix_core.dll` : Alg32 + Cartouche #10 Quant + #9 Laudan + Lucifer)
        if self._c_bridge is not None and self._c_synth is not None:
            r_c = self._c_bridge.think(q_norm, log_zeros=False, auto_learn=False)
            ql = r_c.get("quant_law") or {}
            pl = r_c.get("plural") or {}
            verdict_c = r_c.get("verdict", "ABSTENTION")
            luc = r_c.get("lucifer") or {}
            luc_alerts = list(dict.fromkeys(
                alertes_in + [f"{s.get('code')}: {s.get('label')}" for s in (luc.get("node_d_signals") or [])]
            ))

            has_c_proof = (
                (ql.get("matched"))
                or (verdict_c in ("VERDICT", "HYPOTHESE"))
                or bool(pl.get("is_pluralist"))
            )
            # Pour une question purement définitionnelle ("C'est quoi X ?" / "Explique-moi X"),
            # ne pas court-circuiter Wikipédia FR par un simple lien lexical 1-saut sans loi quantitative ni conflit Laudan !
            is_def_question = bool(re.match(r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|explique(?:-moi)?)\b", low_raw))
            if is_def_question and not ql.get("matched") and not pl.get("is_pluralist"):
                has_c_proof = False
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

        # 2H. Garde entité inconnue / année future avant auto-apprentissage
        if self._bridge_ungrounded is not None:
            try:
                ug = self._bridge_ungrounded(q_norm)
                if ug:
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source="Garde_AntiHallucination",
                        statut="ABSTENTION",
                        signe_logique=0,
                        synthese_niveau0=f"Abstention souveraine : {ug}",
                        requete_cherche=chaine_2d.requete_cherche or q_norm,
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    )
            except Exception:
                pass

        # 2I. Repli Mémoire Pratique QC `.mmap` (si question définitionnelle non trouvée en 2D / C99)
        if self.memoire_pratique is not None and is_def_or_comp:
            hit_p = self.memoire_pratique.chercher(raw_q) or (
                self.memoire_pratique.chercher(q_norm) if q_norm != raw_q else None
            )
            if hit_p is not None:
                v_p = hit_p.get("verdict", "PROUVE")
                st_p = "REFUTE" if v_p == "REFUTE" else "PROUVE"
                sig_p = -1 if st_p == "REFUTE" else 1
                rep_p = hit_p["reply"]
                return PreuveAmont(
                    question_brute=raw_q,
                    question_normalisee=q_norm,
                    registre_qc=registre,
                    organe_source="Memoire_Pratique_QC_Mmap",
                    statut=st_p,
                    signe_logique=sig_p,
                    synthese_niveau0=rep_p,
                    faits_prouves=[rep_p],
                    alertes_lucifer=alertes_in,
                    elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    details={"pratique": hit_p},
                )

        # 3. Auto-Apprentissage 100 % 0-LLM (Wikipédia FR Parquet 769 Mo -> Cathédrale locale -> Web Ouvert)
        # Ne déclencher la distillation définitionnelle que si la question n'est pas un pur jugement rhétorique non ancré
        is_rhetorical_check = bool(alertes_in) and bool(re.search(r"\b(est-elle\s+vraie|est-il\s+vrai|vrai\s+ou\s+faux)\b", low_raw))
        sujet_clean_cher = re.sub(
            r"\b(?:pour\s+hayden|explique\s+simplement|en\s+simple|s'il\s+te\s+pla[îi]t)\b",
            "",
            chaine_2d.requete_cherche or "",
            flags=re.I,
        ).strip(" ?!.,;")
        is_lien_q = bool(re.search(r"\b(?:lien|rapport)\s+entre\b", low_raw))
        if auto_apprendre and (not is_rhetorical_check) and (not is_lien_q) and self.source_cherche is not None and sujet_clean_cher:
            extrait = self.source_cherche(sujet_clean_cher)
            if extrait and not _extrait_pertinent(extrait, sujet_clean_cher):
                extrait = None  # garde anti-pollution stricte
            if extrait:
                # Audit Lucifer / F9 sur la source avant gravure (zéro censure, visibilité totale)
                if self.immunite is not None:
                    aud_src = self.immunite.auditer_entree(extrait)
                    alertes_in = list(dict.fromkeys(alertes_in + (aud_src.get("alertes") or [])))
                src_tag = getattr(self.source_cherche, "last_source_name", "") or "DISTILLATEUR_AMONT_0LLM"
                fiche, raw_2d, errs = distiller_en_alix_2d_0llm(
                    extrait,
                    sujet=sujet_clean_cher,
                    echelle_hint=chaine_2d.echelle,
                    provenance=src_tag,
                )
                if fiche is not None:
                    # Tout auto-apprentissage brut passe par le Sas de Quarantaine SEUIL (jamais mélangé aux Cartouches OR !)
                    grav = self.substrat_2d.graver_1shot(fiche, tier="SEUIL", cartouche="seuil_quarantaine")
                    meta_exam = None
                    if self.meta_apprenant is not None:
                        meta_exam = self.meta_apprenant.auto_examiner_fiche(
                            fiche, self.substrat_2d, immunite=self.immunite, nb_sources_independantes=1
                        )
                        st_k = "WIKIPEDIA_FR_PARQUET" if "WIKI" in src_tag.upper() else ("CATHEDRALE_LOCALE" if "CATHEDRALE" in src_tag.upper() else "WEB_OUVERT")
                        self.meta_apprenant.enregistrer_resultat_strategie(st_k, succes_examen=meta_exam.passe)
                    synth_new = rediger_fiche_2d_prose(fiche)
                    return PreuveAmont(
                        question_brute=raw_q,
                        question_normalisee=q_norm,
                        registre_qc=registre,
                        organe_source=f"Apprentissage_0LLM/{grav['status']}:{src_tag}",
                        statut="PROUVE",
                        signe_logique=1,
                        synthese_niveau0=synth_new,
                        faits_prouves=[synth_new],
                        alertes_lucifer=alertes_in,
                        elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        details={
                            "gravure": grav,
                            "raw_2d": raw_2d,
                            "source_0llm": src_tag,
                            "tier": "SEUIL",
                            "meta_examen": (meta_exam.statut_promotion if meta_exam is not None else None),
                        },
                    )

        # 4. Abstention souveraine honnête (0 hallucination) + cartographie de l'angle mort en méta-mémoire
        if self.meta_apprenant is not None:
            self.meta_apprenant.enregistrer_lacune(
                "LACUNE_CONCEPT",
                chaine_2d.requete_cherche or q_norm,
                question_brute=raw_q,
            )
        return PreuveAmont(
            question_brute=raw_q,
            question_normalisee=q_norm,
            registre_qc=registre,
            organe_source="Abstention_Souveraine",
            statut="ABSTENTION",
            signe_logique=0,
            synthese_niveau0=(
                (
                    f"Je n'ai pas de pont vérifié entre {chaine_2d.requete_cherche}. "
                    f"Je préfère m'abstenir plutôt que d'inventer un lien."
                )
                if is_lien_q and chaine_2d.requete_cherche
                else f"Je n'ai pas assez d'informations vérifiées sur « {chaine_2d.requete_cherche or q_norm} » pour te répondre sans inventer."
            ),
            requete_cherche=chaine_2d.requete_cherche,
            alertes_lucifer=alertes_in,
            elapsed_amont_ms=round((time.perf_counter() - t0) * 1000.0, 2),
        )

    # ------------------------------------------------------------------
    # ÉTAGE 5 : LA BOUCHE (STRICTEMENT EN AVAL — 0 TOKEN PAR DÉFAUT)
    # ------------------------------------------------------------------

    def verbaliser_aval(self, preuve: PreuveAmont) -> Tuple[str, Dict[str, Any]]:
        """Transforme `PreuveAmont` en parole humaine. Jamais appelé pour calculer ou distiller."""
        if preuve.statut == "ACTION_PC" or self.bouche is None:
            return preuve.synthese_niveau0, {"niveau_bouche": 0, "tokens_bouche": 0, "invariance_ok": True, "psi_ok": True}

        # Voie souveraine 100 % 0-token : Bouche Vivante .mmap
        if hasattr(self.bouche, "verbaliser_preuve"):
            texte, meta = self.bouche.verbaliser_preuve(preuve, verifier_signe_fn=verifier_invariance_signe)
            if self.immunite is not None:
                psi_ok, psi_v = self.immunite.auditer_sortie_psi(texte)
                meta["psi_ok"] = psi_ok
                if not psi_ok:
                    meta["psi_violations"] = psi_v
                    return preuve.synthese_niveau0, meta
            return texte, meta

        # Bouches neurales héritées (optionnelles uniquement)
        if preuve.statut in ("AMBIGU", "OUT_OF_CORE"):
            return preuve.synthese_niveau0, {"niveau_bouche": 0, "tokens_bouche": 0, "invariance_ok": True, "psi_ok": True}

        t0 = time.perf_counter()
        user_prompt = (
            f"Question de Christian : {preuve.question_brute}\n\n"
            f"PREUVE AMONT VERROUILLÉE :\n{preuve.to_bouche_prompt_block()}\n\n"
            f"Formulation naturelle d'Alix :"
        )
        try:
            if hasattr(self.bouche, "habiller_preuve"):
                texte = self.bouche.habiller_preuve(PROMPT_SYSTEM_BOUCHE_AVAL, user_prompt)
            elif hasattr(self.bouche, "_run"):
                texte = self.bouche._run(PROMPT_SYSTEM_BOUCHE_AVAL, user_prompt, max_tokens=160)
            elif hasattr(self.bouche, "_chat"):
                texte = self.bouche._chat(PROMPT_SYSTEM_BOUCHE_AVAL, user_prompt, max_tokens=160, temperature=0.15)
            else:
                return preuve.synthese_niveau0, {"niveau_bouche": 0, "tokens_bouche": 0, "invariance_ok": True, "psi_ok": True}
        except Exception as exc:
            return preuve.synthese_niveau0, {
                "niveau_bouche": 0,
                "fallback_reason": f"erreur bouche: {exc}",
                "invariance_ok": True,
                "psi_ok": True,
            }

        ok_signe, motif = verifier_invariance_signe(preuve, texte)
        psi_ok, psi_v = self.immunite.auditer_sortie_psi(texte) if self.immunite is not None else (True, [])
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        if not ok_signe or not psi_ok:
            return preuve.synthese_niveau0, {
                "niveau_bouche": 0,
                "bouche_rejetee": texte,
                "motif_rejet": motif if not ok_signe else f"PSI violation: {psi_v}",
                "elapsed_bouche_ms": dt_ms,
                "invariance_ok": ok_signe,
                "psi_ok": psi_ok,
            }

        return texte, {
            "niveau_bouche": 1,
            "elapsed_bouche_ms": dt_ms,
            "invariance_ok": True,
            "psi_ok": True,
            "stats_bouche": getattr(self.bouche, "last_stats", None),
        }

    def executer_action_pc(
        self,
        op_pc: Dict[str, Any],
        confirm_fn: Optional[Callable[[str, Dict[str, Any]], bool]] = None,
    ) -> ResultatOutilPC:
        """Exécute localement une commande `<OP_JSON>` validée sous Gardien TH117 + journal SHA-256."""
        return self.executeur_pc.executer(op_pc, confirm_fn=confirm_fn)

    def repondre(self, question: str, auto_apprendre: bool = True) -> Dict[str, Any]:
        # 0. Méta-commandes Double STRIC (inspection skills, bilan évaluateur, correction humaine anti-récidive)
        meta_cmd = self.moteur_double_stric.traiter_meta_commande(question)
        if meta_cmd is not None:
            preuve_m = PreuveAmont(
                question_brute=question,
                question_normalisee=question,
                organe_source=meta_cmd["organe"],
                statut=meta_cmd["statut"],
                signe_logique=meta_cmd["signe"],
                synthese_niveau0=meta_cmd["reponse"],
                elapsed_amont_ms=0.5,
                details={"double_stric_meta": meta_cmd},
            )
            return {
                "question": question,
                "statut": preuve_m.statut,
                "organe_source": preuve_m.organe_source,
                "signe_logique": preuve_m.signe_logique,
                "tokens_amont": 0,
                "elapsed_amont_ms": 0.5,
                "reponse": meta_cmd["reponse"],
                "synthese_niveau0": meta_cmd["reponse"],
                "meta_bouche": {"niveau_bouche": 0, "tokens_bouche": 0},
                "preuve": preuve_m,
                "double_stric": {"meta_commande": meta_cmd["organe"]},
                "evaluation_reponse": None,
                "etat_interne": (self.etat_interne.resume_compact() if self.etat_interne is not None else None),
                "initiative_proposee": None,
                "piste_curiosite": None,
                "recadrage_critique": None,
                "nouvelle_intention": None,
                "salle_update": None,
            }

        preuve = self.resoudre_amont(question, auto_apprendre=auto_apprendre)
        assert preuve.tokens_amont == 0, "VIOLATION LOI LOGOMATE : tokens_amont doit être 0"
        reponse_cand, meta_bouche = self.verbaliser_aval(preuve)

        # Clôture Délibérative Interne Double STRIC (V1..V4, O4≻O3≻O2, 85 Skills, Évaluateur & Recyclage réel V4->V2)
        q_eval = preuve.question_normalisee or question
        res_stric = self.moteur_double_stric.deliberer_et_cloturer(q_eval, preuve, reponse_cand)
        reponse = epurer_prose_naturelle(
            res_stric.reponse_finale,
            question=question,
            organe_source=res_stric.organe_final,
        )
        preuve.statut = res_stric.statut_final
        preuve.organe_source = res_stric.organe_final
        preuve.signe_logique = res_stric.signe_final
        preuve.synthese_niveau0 = reponse
        trace_stric = res_stric.to_trace_dict()
        if isinstance(preuve.details, dict):
            preuve.details["double_stric"] = trace_stric

        # Pulsation automatique et causale des états internes VERALUME / CPC v13 / Cp-V v3.2 + Curiosité & Esprit Critique
        pulse_etat = None
        if self.etat_interne is not None:
            det_pulse = dict(preuve.details or {})
            if preuve.requete_cherche:
                det_pulse["requete_cherche"] = preuve.requete_cherche
            pulse_etat = self.etat_interne.pulser_tour(
                question=question,
                statut_amont=preuve.statut,
                organe_source=preuve.organe_source,
                signe_logique=preuve.signe_logique,
                alertes_lucifer=preuve.alertes_lucifer,
                preuve_details=det_pulse,
                substrat_2d=self.substrat_2d,
                meta_apprenant=self.meta_apprenant,
                memoire_scenarios=self.memoire_scenarios,
            )
            # Effet causal #1 : Esprit Critique Actif (expose faux dilemme, promesse miracle, prémisse chargée, clôture F9)
            if pulse_etat.get("recadrage_critique") and preuve.statut in ("ABSTENTION", "PROUVE", "CONFLIT_PLURALISTE"):
                rc = str(pulse_etat["recadrage_critique"])
                if rc not in reponse:
                    reponse = reponse.rstrip() + "\n\n" + rc
            # Effet causal #2 : VCp₁c Enquête Active anti-lissage quand S(t) exige des variables manquantes
            if pulse_etat.get("enquete_vcp1c") and preuve.statut in ("ABSTENTION", "PROUVE"):
                if pulse_etat["enquete_vcp1c"] not in reponse:
                    reponse = reponse.rstrip() + "\n\n" + pulse_etat["enquete_vcp1c"]

        # Mémorisation conversationnelle (20 derniers tours + pile de sujets) pour suivi naturel multi-tours
        self.memoire_travail.enregistrer_tour(
            question=question,
            reponse=reponse,
            organe_source=preuve.organe_source,
            statut=preuve.statut,
            preuve_details=(preuve.details if isinstance(preuve.details, dict) else None),
            faits_prouves=preuve.faits_prouves,
        )
        # Gravure persistante dans la Mémoire Propre d'Alix (100 % séparée des 5M fiches encyclopédiques)
        if getattr(self, "identite", None) is not None and len((question or "").strip()) >= 3:
            _ep_concept = ""
            if isinstance(preuve.details, dict):
                _ch = preuve.details.get("chaine_2d")
                if _ch is not None and getattr(_ch, "fiches_actives", None):
                    _ep_concept = str(_ch.fiches_actives[0].concept or "")
            _ep_score = int((trace_stric.get("evaluation_100") or {}).get("score_total", -1))
            try:
                self.identite.memoire_propre.enregistrer_episode(
                    question=question,
                    reponse=reponse,
                    organe=preuve.organe_source,
                    statut=preuve.statut,
                    concept=_ep_concept,
                    score_eval=_ep_score,
                )
            except Exception:
                pass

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
            "double_stric": trace_stric,
            "reflexion_multietapes": (preuve.details.get("reflexion_multietapes") if isinstance(preuve.details, dict) else None),
            "etapes_agent": (preuve.details.get("etapes_agent") if isinstance(preuve.details, dict) else None),
            "action_en_attente": (preuve.details.get("action_en_attente") if isinstance(preuve.details, dict) else None),
            "evaluation_reponse": trace_stric["evaluation_100"],
            "etat_interne": (self.etat_interne.resume_compact() if self.etat_interne is not None else None),
            "initiative_proposee": (pulse_etat.get("initiative_proposee") if pulse_etat is not None else None),
            "piste_curiosite": (pulse_etat.get("piste_curiosite") if pulse_etat is not None else None),
            "recadrage_critique": (pulse_etat.get("recadrage_critique") if pulse_etat is not None else None),
            "nouvelle_intention": (pulse_etat.get("nouvelle_intention") if pulse_etat is not None else None),
            "salle_update": (preuve.details.get("salle_update") if isinstance(preuve.details, dict) else None),
        }
