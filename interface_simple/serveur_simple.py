#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Serveur HTTP minimaliste pour l'Interface Simple d'Alix (100 % stdlib · 0 Token · 100 % C:).

Architecture volontairement simple et facile à faire évoluer :
  - `index.html` : structure de la page (zones d'extension commentées)
  - `style.css`  : thème sobre piloté par variables CSS (:root)
  - `app.js`     : dialogue, tiroir Double STRIC / Évaluateur optionnel et bouton Corriger
  - `serveur_simple.py` : 4 routes JSON propres (`/api/status`, `/api/chat`, `/api/corriger`, `/api/reset`)

Usage :
  python C:\Alix\alix-logomate\interface_simple\serveur_simple.py
  Puis ouvrir : http://127.0.0.1:8787
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import pathlib
import queue
import socket
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional, Tuple

# Force UTF-8 sans crash sur console Windows CP850/CP1252
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

_HERE = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
_ORGANE2 = _REPO_ROOT / "organe2_conceptuel_2d"
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_logomate_pipeline import AlixLogomatePipeline
from entrainement_alix import ControleurMoissonLive
from etat_interne_veralume import EtatInterneVeralume
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import MemoireProceduraleMmap
from meta_apprenant_0token import MetaApprenant0Token
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moteur_scenarios_0token import MemoireScenariosMmap

DEFAULT_MEM_DIR = _ORGANE2 / "memoire"
DEFAULT_ETAT_DIR = _ORGANE2 / "memoire_etat_interne"


class AlixSimpleBackend:
    """Pont léger et thread-safe vers Alix (5M fiches + 4 mémoires C: + Identité/Mémoire propre + Agent TH117)."""

    def __init__(self, mem_dir: pathlib.Path = DEFAULT_MEM_DIR) -> None:
        self.mem_dir = pathlib.Path(mem_dir)
        self._lock = threading.Lock()
        t0 = time.perf_counter()
        self.sub = SubstratConceptuelMmap(self.mem_dir, dim=256, slots_per_shard=4096, lru_cap=2048)
        self.etat_interne = EtatInterneVeralume(DEFAULT_ETAT_DIR)
        self.mem_pratique = MemoirePratiqueMmap(_ORGANE2 / "memoire_pratique", dim=256, max_slots=16384)
        self.mem_proc = MemoireProceduraleMmap(_ORGANE2 / "memoire_procedurale", dim=256, max_slots=4096)
        self.mem_scen = MemoireScenariosMmap(_ORGANE2 / "memoire_scenarios", dim=256, max_slots=4096)
        self.meta_app = MetaApprenant0Token(_ORGANE2 / "memoire_meta", dim=256, max_slots=4096)
        self.pipe = AlixLogomatePipeline(
            self.sub,
            memoire_pratique=self.mem_pratique,
            memoire_procedurale=self.mem_proc,
            memoire_scenarios=self.mem_scen,
            meta_apprenant=self.meta_app,
            etat_interne=self.etat_interne,
        )
        self.boot_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    def close(self) -> None:
        with self._lock:
            self.pipe.close()
            for obj in (self.mem_pratique, self.mem_proc, self.mem_scen, self.meta_app):
                if hasattr(obj, "close"):
                    try:
                        obj.close()
                    except Exception:
                        pass
            try:
                self.etat_interne.mem_intentions.close()
                self.etat_interne._conn.close()
            except Exception:
                pass
            self.sub.close()

    def status(self) -> Dict[str, Any]:
        with self._lock:
            ev_st = self.pipe.moteur_double_stric.evaluateur.stats()
            sk_st = self.pipe.moteur_double_stric.registre_skills.stats()
            mp_st = self.pipe.identite.memoire_propre.stats()
            ei_st = self.etat_interne.resume_compact()
            gard = getattr(self.pipe.immunite, "_gardien", None) if self.pipe.immunite is not None else None
            th117_actif = bool(getattr(gard, "allume", False)) if gard is not None else False
            j_sha = self.pipe.executeur_pc.verifier_journal_sha256()
            return {
                "ok": True,
                "fiches_totales": int(self.sub.count_fiches()),
                "fiches_or": len(self.sub._validated_fids),
                "shards_mmap": int(self.sub.mem_pos.n_shards),
                "skills_actifs": int(sk_st.get("total_skills", 0)),
                "eval_score_moy": float(ev_st.get("score_moyen_100", 0.0)),
                "eval_total": int(ev_st.get("total_evaluations", 0)),
                "lecons_erreurs": int(ev_st.get("total_lecons_erreurs", 0)),
                "recidives_evitees": int(ev_st.get("recidives_evitees", 0)),
                "memoire_propre_reperes": int(mp_st.get("reperes_actifs", 0)),
                "memoire_propre_episodes": int(mp_st.get("episodes", 0)),
                "niveau_cpc": str(ei_st.get("niveau_cpc", "CPC-Q2")),
                "phase_respiratoire": str(ei_st.get("phase_respiratoire", "INSPIRATION")),
                "th117_actif": th117_actif,
                "journal_sha256_ok": bool(j_sha.get("intact", True)),
                "journal_sha256_entrees": int(j_sha.get("nb_entrees", 0)),
                "actions_en_attente": len(self.pipe.moteur_agentif.lister_actions_en_attente()),
                "boot_ms": self.boot_ms,
                "tokens": 0,
            }

    def chat(self, message: str) -> Dict[str, Any]:
        msg = (message or "").strip()
        if not msg:
            return {"ok": False, "erreur": "Message vide."}
        with self._lock:
            t0 = time.perf_counter()
            rep = self.pipe.repondre(msg)
            dt_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            ds = rep.get("double_stric") or {}
            ev = rep.get("evaluation_reponse") or (ds.get("evaluation_100") if isinstance(ds, dict) else None)
            # Récupérer la fiche principale si présente pour permettre une correction ciblée
            fid, conc = "", ""
            dt_tour = getattr(self.pipe.moteur_double_stric, "_dernier_tour", None)
            if isinstance(dt_tour, dict):
                fid = str(dt_tour.get("fiche_id") or "")
                conc = str(dt_tour.get("concept") or "")
            return {
                "ok": True,
                "question": msg,
                "reponse": str(rep.get("reponse") or ""),
                "statut": str(rep.get("statut") or "PROUVE"),
                "organe": str(rep.get("organe_source") or "Alix"),
                "elapsed_ms": dt_ms,
                "tokens_amont": int(rep.get("tokens_amont", 0)),
                "fiche_id": fid,
                "concept": conc,
                "double_stric": ds,
                "reflexion_multietapes": rep.get("reflexion_multietapes"),
                "etapes_agent": rep.get("etapes_agent"),
                "action_en_attente": rep.get("action_en_attente"),
                "evaluation": ev,
            }

    def corriger(
        self,
        question: str,
        mauvaise_reponse: str,
        correction: str,
        fiche_id: str = "",
        concept: str = "",
    ) -> Dict[str, Any]:
        corr = (correction or "").strip()
        if len(corr) < 4:
            return {"ok": False, "erreur": "Écris une correction d'au moins 4 caractères."}
        with self._lock:
            res = self.pipe.moteur_double_stric.evaluateur.enregistrer_correction_humaine(
                question_precedente=question,
                mauvaise_reponse=mauvaise_reponse,
                correction_humaine=corr,
                mauvaise_fiche_id=fiche_id,
                mauvais_concept=concept,
                substrat_2d=self.sub,
            )
            return {"ok": True, "lecon": res}

    def reset_contexte(self) -> Dict[str, Any]:
        with self._lock:
            self.pipe.memoire_travail.tours.clear()
            if hasattr(self.pipe.cortex_isa_v3, "effacer_texte_actif"):
                self.pipe.cortex_isa_v3.effacer_texte_actif()
            return {"ok": True}

    def identite_etat(self) -> Dict[str, Any]:
        with self._lock:
            data = self.pipe.identite.etat_complet(etat_interne=self.etat_interne)
            return {"ok": True, **data}

    def ajouter_repere(self, contenu: str, categorie: str = "REPERE") -> Dict[str, Any]:
        txt = (contenu or "").strip()
        if len(txt) < 3:
            return {"ok": False, "erreur": "Écris au moins 3 caractères pour ce repère."}
        with self._lock:
            rep = self.pipe.identite.memoire_propre.retenir_repere(txt, categorie=categorie, source="INTERFACE")
            return {"ok": True, "repere": rep}

    def supprimer_repere(self, repere_id: str) -> Dict[str, Any]:
        with self._lock:
            ok = self.pipe.identite.memoire_propre.supprimer_repere((repere_id or "").strip())
            return {"ok": ok}

    def maj_profil(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            prof = self.pipe.identite.mettre_a_jour_profil(patch)
            return {"ok": True, "profil": prof}

    def decider_action_agent(self, action_id: str, approuve: bool) -> Dict[str, Any]:
        with self._lock:
            return self.pipe.moteur_agentif.decider_action_en_attente(action_id, approuve)

    def basculer_th117(self, actif: bool) -> Dict[str, Any]:
        with self._lock:
            if self.pipe.immunite is None:
                return {"ok": False, "th117_actif": False}
            if actif:
                self.pipe.immunite.relancer_gardien()
            else:
                self.pipe.immunite.arreter_urgence()
            gard = getattr(self.pipe.immunite, "_gardien", None)
            return {"ok": True, "th117_actif": bool(getattr(gard, "allume", False))}


class AlixThreadSafeProxy:
    """Exécute la création et tous les appels d'AlixSimpleBackend sur UN SEUL thread dédié.

    Indispensable sous ThreadingHTTPServer : toutes les connexions SQLite (substrat 5M,
    évaluateur anti-récidive, Traducteur_Sens, etc.) sont créées et interrogées sur le
    même thread OS — zéro `sqlite3.ProgrammingError`, zéro concurrence SQLite.
    """

    def __init__(self, mem_dir: pathlib.Path = DEFAULT_MEM_DIR) -> None:
        self._mem_dir = pathlib.Path(mem_dir)
        self._q: "queue.Queue[Optional[Tuple[Callable[[AlixSimpleBackend], Any], queue.Queue]]]" = queue.Queue()
        self._ready: "queue.Queue[Tuple[bool, Any]]" = queue.Queue()
        self._thread = threading.Thread(target=self._loop, name="AlixOwnerThread", daemon=True)
        self._thread.start()
        ok, payload = self._ready.get()
        if not ok:
            raise payload
        train_dir = (
            self._mem_dir.parent / "memoire_entrainement"
            if self._mem_dir.name == "memoire"
            else self._mem_dir / "_memoire_entrainement"
        )
        self.moisson_live = ControleurMoissonLive(proxy_call=self._call, train_dir=train_dir)
        self._call(lambda b: b.pipe.moteur_entrainement.attacher_controleur_moisson(self.moisson_live))

    def _loop(self) -> None:
        backend: Optional[AlixSimpleBackend] = None
        try:
            backend = AlixSimpleBackend(self._mem_dir)
            self._ready.put((True, None))
        except Exception as exc:
            self._ready.put((False, exc))
            return
        try:
            while True:
                item = self._q.get()
                if item is None:
                    break
                fn, resp_q = item
                try:
                    resp_q.put((True, fn(backend)))
                except Exception as exc:
                    traceback.print_exc()
                    resp_q.put((False, exc))
        finally:
            if backend is not None:
                try:
                    backend.close()
                except Exception:
                    pass

    def _call(self, fn: Callable[[AlixSimpleBackend], Any]) -> Any:
        resp_q: "queue.Queue[Tuple[bool, Any]]" = queue.Queue(maxsize=1)
        self._q.put((fn, resp_q))
        ok, payload = resp_q.get()
        if not ok:
            raise payload
        return payload

    def status(self) -> Dict[str, Any]:
        return self._call(lambda b: b.status())

    def chat(self, message: str) -> Dict[str, Any]:
        return self._call(lambda b: b.chat(message))

    def corriger(
        self,
        question: str,
        mauvaise_reponse: str,
        correction: str,
        fiche_id: str = "",
        concept: str = "",
    ) -> Dict[str, Any]:
        return self._call(lambda b: b.corriger(question, mauvaise_reponse, correction, fiche_id, concept))

    def reset_contexte(self) -> Dict[str, Any]:
        return self._call(lambda b: b.reset_contexte())

    def identite_etat(self) -> Dict[str, Any]:
        return self._call(lambda b: b.identite_etat())

    def ajouter_repere(self, contenu: str, categorie: str = "REPERE") -> Dict[str, Any]:
        return self._call(lambda b: b.ajouter_repere(contenu, categorie))

    def supprimer_repere(self, repere_id: str) -> Dict[str, Any]:
        return self._call(lambda b: b.supprimer_repere(repere_id))

    def maj_profil(self, patch: Dict[str, Any]) -> Dict[str, Any]:
        return self._call(lambda b: b.maj_profil(patch))

    def decider_action_agent(self, action_id: str, approuve: bool) -> Dict[str, Any]:
        return self._call(lambda b: b.decider_action_agent(action_id, approuve))

    def basculer_th117(self, actif: bool) -> Dict[str, Any]:
        return self._call(lambda b: b.basculer_th117(actif))

    def entrainement_statut(self) -> Dict[str, Any]:
        st = self.moisson_live.statut()
        bilan = self._call(
            lambda b: b.pipe.moteur_entrainement.bilan_stats(
                memoire_procedurale=b.mem_proc, cortex_isa_v3=b.pipe.cortex_isa_v3
            )
        )
        st["bilan_gym"] = bilan
        return st

    def entrainement_demarrer(self, profil: str = "equilibre", max_vagues: int = 0) -> Dict[str, Any]:
        return self.moisson_live.demarrer(profil=profil, max_vagues=max_vagues)

    def entrainement_arreter(self) -> Dict[str, Any]:
        return self.moisson_live.arreter()

    def close(self) -> None:
        try:
            self.moisson_live.arreter()
        except Exception:
            pass
        if self._thread.is_alive():
            self._q.put(None)
            self._thread.join(timeout=5.0)


def make_handler(backend: Any, static_dir: pathlib.Path):
    class SimpleHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            # Logs propres et compacts
            sys.stdout.write(f"[Alix-UI] {self.command} {self.path}\n")
            sys.stdout.flush()

        def _send_json(self, payload: Dict[str, Any], code: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(raw)

        def _read_json(self) -> Dict[str, Any]:
            length = int(self.headers.get("Content-Length") or "0")
            if length <= 0 or length > 2_000_000:
                return {}
            raw = self.rfile.read(length)
            try:
                return json.loads(raw.decode("utf-8"))
            except Exception:
                return {}

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path == "/api/status":
                try:
                    self._send_json(backend.status())
                except Exception as exc:
                    traceback.print_exc()
                    self._send_json({"ok": False, "erreur": f"Erreur statut : {exc}"}, code=500)
                return
            if path == "/api/identite":
                try:
                    self._send_json(backend.identite_etat())
                except Exception as exc:
                    traceback.print_exc()
                    self._send_json({"ok": False, "erreur": f"Erreur identité : {exc}"}, code=500)
                return
            if path == "/api/entrainement/status":
                try:
                    self._send_json(backend.entrainement_statut())
                except Exception as exc:
                    traceback.print_exc()
                    self._send_json({"ok": False, "erreur": f"Erreur entraînement : {exc}"}, code=500)
                return

            if path == "/favicon.ico":
                rel = "alix_icon.ico"
            else:
                rel = "index.html" if path in ("/", "") else path.lstrip("/")
            if ".." in rel or "/" in rel or "\\" in rel:
                self.send_error(403, "Chemin interdit")
                return
            fpath = static_dir / rel
            if not fpath.exists() or not fpath.is_file():
                self.send_error(404, "Fichier introuvable")
                return
            ctype, _ = mimetypes.guess_type(str(fpath))
            if rel.endswith(".ico"):
                ctype = "image/x-icon"
            ctype = ctype or "application/octet-stream"
            if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
                ctype_header = f"{ctype}; charset=utf-8"
            else:
                ctype_header = ctype
            data = fpath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype_header)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            body = self._read_json()
            try:
                if path == "/api/chat":
                    self._send_json(backend.chat(str(body.get("message") or "")))
                    return
                if path == "/api/corriger":
                    self._send_json(
                        backend.corriger(
                            question=str(body.get("question") or ""),
                            mauvaise_reponse=str(body.get("mauvaise_reponse") or ""),
                            correction=str(body.get("correction") or ""),
                            fiche_id=str(body.get("fiche_id") or ""),
                            concept=str(body.get("concept") or ""),
                        )
                    )
                    return
                if path == "/api/reset":
                    self._send_json(backend.reset_contexte())
                    return
                if path == "/api/identite/repere":
                    self._send_json(
                        backend.ajouter_repere(
                            contenu=str(body.get("contenu") or ""),
                            categorie=str(body.get("categorie") or "REPERE"),
                        )
                    )
                    return
                if path == "/api/identite/supprimer_repere":
                    self._send_json(backend.supprimer_repere(str(body.get("repere_id") or "")))
                    return
                if path == "/api/identite/profil":
                    self._send_json(backend.maj_profil(body if isinstance(body, dict) else {}))
                    return
                if path == "/api/agent/decider":
                    self._send_json(
                        backend.decider_action_agent(
                            action_id=str(body.get("action_id") or ""),
                            approuve=bool(body.get("approuve", False)),
                        )
                    )
                    return
                if path == "/api/agent/th117":
                    self._send_json(backend.basculer_th117(bool(body.get("actif", True))))
                    return
                if path == "/api/entrainement/start":
                    self._send_json(
                        backend.entrainement_demarrer(
                            profil=str(body.get("profil") or "equilibre"),
                            max_vagues=int(body.get("max_vagues") or 0),
                        )
                    )
                    return
                if path == "/api/entrainement/stop":
                    self._send_json(backend.entrainement_arreter())
                    return
                self.send_error(404, "Endpoint inconnu")
            except Exception as exc:
                traceback.print_exc()
                self._send_json({"ok": False, "erreur": f"Erreur interne Alix : {exc}"}, code=500)

    return SimpleHandler


class AlixHTTPServer(ThreadingHTTPServer):
    # Windows SO_REUSEADDR autorise 2 serveurs sur le meme port -> desactiver pour mono-instance stricte
    allow_reuse_address = False
    daemon_threads = True


def _port_deja_actif(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.35):
            return True
    except OSError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="Interface Simple d'Alix (100 % locale sur C: · 0 token).")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--mem-dir", type=pathlib.Path, default=DEFAULT_MEM_DIR)
    ap.add_argument("--open-browser", action="store_true")
    ap.add_argument("--check-only", action="store_true", help="Charge Alix, verifie le statut, puis quitte.")
    args = ap.parse_args()

    url = f"http://{args.host}:{args.port}"
    # Si le serveur tourne deja sur ce port, reouvrir directement l'onglet au lieu de lancer un doublon
    if not args.check_only and _port_deja_actif(args.host, args.port):
        print(f"[Alix] Serveur deja actif sur {url} - ouverture directe du navigateur.", flush=True)
        if args.open_browser:
            webbrowser.open(url)
        return 0

    backend: Optional[AlixThreadSafeProxy] = None
    server: Optional[AlixHTTPServer] = None
    try:
        print(f"[Alix] Chargement de la memoire locale depuis {args.mem_dir}...", flush=True)
        backend = AlixThreadSafeProxy(args.mem_dir)
        st = backend.status()
        print(
            f"[Alix] Prete en {st['boot_ms']} ms | {st['fiches_totales']:,} fiches ({st['fiches_or']} OR) "
            f"| {st['skills_actifs']} skills | 0 token",
            flush=True,
        )
        if args.check_only:
            return 0

        try:
            server = AlixHTTPServer((args.host, args.port), make_handler(backend, _HERE))
        except OSError:
            print(f"[Alix] Port {args.port} deja occupe - ouverture directe de {url}.", flush=True)
            if args.open_browser:
                webbrowser.open(url)
            return 0

        print(f"[Alix] Interface Simple prete : {url}", flush=True)
        print("[Alix] Laisse cette fenetre ouverte pendant la discussion (Ctrl+C pour fermer).", flush=True)
        if args.open_browser:
            threading.Timer(0.45, lambda: webbrowser.open(url)).start()
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[Alix] Fermeture propre du serveur.", flush=True)
    except Exception:
        traceback.print_exc()
        return 1
    finally:
        if server is not None:
            server.server_close()
        if backend is not None:
            backend.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
