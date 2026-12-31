#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Serveur Local Souverain de La Salle d'Alix en Three.js (`alix_sanctuaire_3d_server.py`).

100 % LOCAL (127.0.0.1) · 100 % HORS-LIGNE · 100 % ZÉRO TOKEN · 0 DÉPENDANCE EXTERNE.

Relie l'interface Three.js plein écran (`interface_3d/`) directement au vrai pipeline
`AlixLogomatePipeline`, aux états internes vivants VERALUME/CPC v13, à la Bouche Vivante `.mmap`,
au Méta-Apprenant, au Moteur de Scénarios, aux Outils PC TH117 et au `SculpteurSalle3D`.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import queue
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, Optional

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from bouche_vivante_mmap import BoucheVivanteMmap
from cartouches_or import CARTOUCHES_DIR, installer_toutes_cartouches_or
from etat_interne_veralume import EtatInterneVeralume
from executeur_outils_pc import OPS_CONFIRMATION_HUMAINE, OPS_LECTURE_SEULE
from memoire_pratique_mmap import MemoirePratiqueMmap
from memoire_procedurale_mmap import PLAYBOOKS_OR_DIR, MemoireProceduraleMmap
from meta_apprenant_0token import MetaApprenant0Token
from mmap_conceptuel_2d import SubstratConceptuelMmap
from moisson_langue_machine import executer_moisson_complete
from moteur_scenarios_0token import MemoireScenariosMmap
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from professeur_playbooks_or import forger_et_sceller_playbooks_or
from sculpteur_salle_3d import SculpteurSalle3D
from socle_initial_alix import initialiser_socle_alix

INTERFACE_DIR = _HERE / "interface_3d"

_MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".mjs": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
}


class AlixSanctuaireRuntime:
    """Porte l'instance vivante d'Alix-Logomate + SculpteurSalle3D protégée par verrou thread-safe."""

    def __init__(
        self,
        base_store_dir: Optional[pathlib.Path] = None,
        enable_web: bool = False,
        light_mode: bool = False,
    ):
        root = pathlib.Path(base_store_dir) if base_store_dir is not None else _HERE
        self.lock = threading.RLock()
        self.th117_actif = True

        self.sub = SubstratConceptuelMmap(root / "memoire", dim=256, slots_per_shard=4096)
        if self.sub.count_fiches() == 0:
            initialiser_socle_alix(self.sub)
            if not list(CARTOUCHES_DIR.glob("*.jsonl")):
                forger_et_sceller_cartouches_or(self.sub)
            else:
                installer_toutes_cartouches_or(self.sub)
        else:
            # Si de nouvelles Cartouches OR scellées existent sur disque (ex. OR 52..60+), les installer proprement
            st_cur = self.sub.stats()
            presentes = set((st_cur.get("par_cartouche") or {}).keys())
            disque = {p.stem for p in CARTOUCHES_DIR.glob("or_*.jsonl")}
            if disque - presentes:
                installer_toutes_cartouches_or(self.sub)

        self.mem_pratique = MemoirePratiqueMmap(root / "memoire_pratique", dim=256, max_slots=16384)
        self.mem_proc = MemoireProceduraleMmap(root / "memoire_procedurale", dim=256, max_slots=4096)
        nb_pb_disque = len(list(PLAYBOOKS_OR_DIR.glob("*.jsonl")))
        if self.mem_proc.stats()["total_procedures"] == 0 or (nb_pb_disque >= 10 and self.mem_proc.stats()["total_procedures"] < 40):
            if nb_pb_disque > 0:
                self.mem_proc.importer_cartouches_dossier(PLAYBOOKS_OR_DIR)
            else:
                forger_et_sceller_playbooks_or(self.mem_proc)

        self.mem_scen = MemoireScenariosMmap(root / "memoire_scenarios", dim=256, max_slots=4096)
        self.meta_app = MetaApprenant0Token(root / "memoire_meta", dim=256, max_slots=4096)
        self.etat_v = EtatInterneVeralume(root / "memoire_etat_interne", dim=256, max_slots=2048)
        self.sculpteur = SculpteurSalle3D(root / "memoire_salle_3d")

        p_parole = root / "memoire_parole"
        self.bouche = BoucheVivanteMmap(p_parole)
        if self.bouche.stats()["constructions_actives_mpos"] == 0 and not light_mode:
            self.bouche.close()
            executer_moisson_complete(p_parole)
            self.bouche = BoucheVivanteMmap(p_parole)

        self.pipe = AlixLogomatePipeline(
            substrat_2d=self.sub,
            bouche=self.bouche,
            memoire_pratique=self.mem_pratique,
            memoire_procedurale=self.mem_proc,
            memoire_scenarios=self.mem_scen,
            meta_apprenant=self.meta_app,
            etat_interne=self.etat_v,
            sculpteur_salle=self.sculpteur,
            enable_web=enable_web,
            enable_c_core=not light_mode,
            enable_ksil_os=not light_mode,
            enable_bus_unifie=not light_mode,
            enable_arborescence=not light_mode,
        )

    def close(self) -> None:
        with self.lock:
            self.pipe.close()
            self.bouche.close()
            self.etat_v.close()
            self.meta_app.close()
            self.mem_scen.close()
            self.mem_proc.close()
            self.mem_pratique.close()
            self.sub.close()

    def snapshot(self) -> Dict[str, Any]:
        with self.lock:
            ei_full = dict(self.etat_v.etat)
            tel = ei_full.get("prise_de_terre") or self.etat_v.prise_de_terre_silicium()
            return {
                "ok": True,
                "salle": self.sculpteur.etat_public(),
                "etat_interne": self.etat_v.resume_compact(),
                "etat_complet": {
                    "prise_de_terre": tel,
                    "signaux_homeo": ei_full.get("signaux_homeo") or {},
                },
                "th117_actif": self.th117_actif,
                "memoire": self.sub.stats(),
                "frontiere_curiosite": self.etat_v.curiosite_critique.top_frontiere(10),
                "candidates_or": self.meta_app.lister_candidates_or(),
                "brier": self.mem_scen.rapport_brier(),
                "scenarios": self.mem_scen.lister_scenarios(12),
                "intentions": self.etat_v.diagnostiquer_intentions(),
                "journal_pc": self.pipe.executeur_pc.verifier_journal_sha256(),
                "organes": self.pipe.organes_actifs(),
                "texte_en_memoire": bool(self.pipe.cortex_isa_v3.texte_actif),
            }

    def chat(self, message: str) -> Dict[str, Any]:
        with self.lock:
            out = self.pipe.repondre(message)
            preuve = out["preuve"]
            det = preuve.details if isinstance(preuve.details, dict) else {}

            pc_result = None
            pc_needs_confirm = False
            op_pc = None
            if out["statut"] == "ACTION_PC":
                op_pc = det.get("op_pc")
                if isinstance(op_pc, dict):
                    op_name = str(op_pc.get("op") or "").lower()
                    if op_name in OPS_LECTURE_SEULE:
                        r_pc = self.pipe.executer_action_pc(op_pc)
                        pc_result = {
                            "op": r_pc.op,
                            "statut": r_pc.statut,
                            "resume": r_pc.resume,
                            "elapsed_ms": r_pc.elapsed_ms,
                            "entry_hash": r_pc.entry_hash,
                        }
                    elif op_name in OPS_CONFIRMATION_HUMAINE:
                        pc_needs_confirm = True

            return {
                "ok": True,
                "reponse": out["reponse"],
                "statut": out["statut"],
                "organe_source": out["organe_source"],
                "signe_logique": out["signe_logique"],
                "tokens_amont": out["tokens_amont"],
                "elapsed_amont_ms": out["elapsed_amont_ms"],
                "salle_update": out.get("salle_update"),
                "est_document": bool(det.get("est_document")),
                "nom_fichier_suggere": det.get("nom_fichier_suggere"),
                "initiative_proposee": out.get("initiative_proposee"),
                "piste_curiosite": out.get("piste_curiosite"),
                "recadrage_critique": out.get("recadrage_critique"),
                "pc_result": pc_result,
                "pc_needs_confirm": pc_needs_confirm,
                "op_pc": op_pc,
                "texte_en_memoire": bool(self.pipe.cortex_isa_v3.texte_actif),
                "snapshot": self.snapshot(),
            }


class AlixSanctuaireActor:
    """Thread acteur unique propriétaire des connexions SQLite/`.mmap` (100 % thread-safe avec ThreadingHTTPServer)."""

    def __init__(
        self,
        base_store_dir: Optional[pathlib.Path] = None,
        enable_web: bool = False,
        light_mode: bool = False,
    ):
        self._q: "queue.Queue[Any]" = queue.Queue()
        self._ready = threading.Event()
        self._init_error: Optional[BaseException] = None
        self._rt: Optional[AlixSanctuaireRuntime] = None
        self._thread = threading.Thread(
            target=self._loop,
            args=(base_store_dir, enable_web, light_mode),
            daemon=True,
            name="AlixSanctuaireActor",
        )
        self._thread.start()
        self._ready.wait()
        if self._init_error is not None:
            raise self._init_error

    def _loop(self, base_store_dir: Optional[pathlib.Path], enable_web: bool, light_mode: bool) -> None:
        try:
            self._rt = AlixSanctuaireRuntime(
                base_store_dir=base_store_dir,
                enable_web=enable_web,
                light_mode=light_mode,
            )
        except BaseException as exc:
            self._init_error = exc
            self._ready.set()
            return
        self._ready.set()

        while True:
            item = self._q.get()
            if item is None:
                break
            fn, res_box, ev = item
            try:
                res_box["value"] = fn(self._rt)
            except BaseException as exc:
                res_box["error"] = exc
            finally:
                ev.set()

        if self._rt is not None:
            try:
                self._rt.close()
            except Exception:
                pass

    def call(self, fn: Callable[[AlixSanctuaireRuntime], Any]) -> Any:
        box: Dict[str, Any] = {}
        ev = threading.Event()
        self._q.put((fn, box, ev))
        ev.wait()
        if "error" in box:
            raise box["error"]
        return box.get("value")

    def close(self) -> None:
        self._q.put(None)
        self._thread.join(timeout=5.0)


def make_handler(actor: AlixSanctuaireActor):
    interface_root = INTERFACE_DIR.resolve()

    class SanctuaireHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
            raw = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(raw)
            self.wfile.flush()

        def _read_json(self) -> Dict[str, Any]:
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0:
                return {}
            if n > 256_000:
                raise ValueError("Corps JSON trop volumineux (> 256 Ko).")
            raw = self.rfile.read(n).decode("utf-8")
            obj = json.loads(raw) if raw.strip() else {}
            if not isinstance(obj, dict):
                raise ValueError("JSON objet attendu.")
            return obj

        def _serve_static(self, req_path: str) -> None:
            rel = "index.html" if req_path in ("", "/") else req_path.lstrip("/")
            cand = (interface_root / rel).resolve()
            try:
                cand.relative_to(interface_root)
            except ValueError:
                self.send_error(403, "Forbidden")
                return
            if not cand.exists() or not cand.is_file():
                self.send_error(404, "Not Found")
                return
            data = cand.read_bytes()
            ctype = _MIME_TYPES.get(cand.suffix.lower(), "application/octet-stream")
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            view = memoryview(data)
            for off in range(0, len(data), 65536):
                self.wfile.write(view[off : off + 65536])
            self.wfile.flush()

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            try:
                if path == "/api/bootstrap" or path == "/api/state":
                    self._send_json(actor.call(lambda rt: rt.snapshot()))
                    return
                if path == "/api/diag":
                    def _do_diag(rt: AlixSanctuaireRuntime):
                        r = rt.pipe.executer_action_pc({"op": "diag_pc", "target": "localhost"})
                        return {
                            "ok": True,
                            "statut": r.statut,
                            "resume": r.resume,
                            "elapsed_ms": r.elapsed_ms,
                            "entry_hash": r.entry_hash,
                            "snapshot": rt.snapshot(),
                        }
                    self._send_json(actor.call(_do_diag))
                    return
                self._serve_static(path)
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=500)

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            try:
                body = self._read_json()

                if path == "/api/chat":
                    msg = str(body.get("message") or "").strip()
                    if not msg:
                        self._send_json({"ok": False, "error": "Message vide."}, status=400)
                        return
                    self._send_json(actor.call(lambda rt: rt.chat(msg)))
                    return

                if path == "/api/salle/mode":
                    mode = str(body.get("mode") or "")
                    self._send_json(actor.call(lambda rt: {"ok": True, "result": rt.sculpteur.changer_mode(mode), "snapshot": rt.snapshot()}))
                    return

                if path == "/api/salle/auto":
                    self._send_json(actor.call(lambda rt: {"ok": True, "result": rt.sculpteur.auto_sculpter_selon_etat(rt.etat_v.etat), "snapshot": rt.snapshot()}))
                    return

                if path == "/api/salle/code":
                    label = str(body.get("label") or "Création Three.js")
                    code_js = str(body.get("code_js") or "")
                    auteur = str(body.get("auteur") or "CHRISTIAN_ATELIER")
                    def _do_code(rt: AlixSanctuaireRuntime):
                        res = rt.sculpteur.ajouter_module_threejs(label, code_js, auteur=auteur)
                        return {"ok": bool(res.get("ok")), "result": res, "snapshot": rt.snapshot()}
                    out_c = actor.call(_do_code)
                    self._send_json(out_c, status=200 if out_c["ok"] else 400)
                    return

                if path == "/api/salle/undo":
                    self._send_json(actor.call(lambda rt: {"ok": True, "result": rt.sculpteur.annuler_derniere_modification(), "snapshot": rt.snapshot()}))
                    return

                if path == "/api/salle/reset":
                    mode = str(body.get("mode") or "LAC_ETOILES_ARBRE")
                    self._send_json(actor.call(lambda rt: {"ok": True, "result": rt.sculpteur.reinitialiser_salle(mode=mode), "snapshot": rt.snapshot()}))
                    return

                if path == "/api/th117":
                    active = bool(body.get("active", True))
                    def _do_th(rt: AlixSanctuaireRuntime):
                        if rt.pipe.immunite is not None:
                            if active:
                                rt.pipe.immunite.relancer_gardien()
                            else:
                                rt.pipe.immunite.arreter_urgence()
                        rt.th117_actif = active
                        return {"ok": True, "th117_actif": active, "snapshot": rt.snapshot()}
                    self._send_json(actor.call(_do_th))
                    return

                if path == "/api/pc/confirm":
                    op_pc = body.get("op_pc")
                    if not isinstance(op_pc, dict):
                        self._send_json({"ok": False, "error": "op_pc invalide."}, status=400)
                        return
                    def _do_pc(rt: AlixSanctuaireRuntime):
                        r = rt.pipe.executer_action_pc(op_pc, confirm_fn=lambda *_: True)
                        return {
                            "ok": True,
                            "result": {
                                "op": r.op,
                                "statut": r.statut,
                                "resume": r.resume,
                                "elapsed_ms": r.elapsed_ms,
                                "entry_hash": r.entry_hash,
                            },
                            "snapshot": rt.snapshot(),
                        }
                    self._send_json(actor.call(_do_pc))
                    return

                if path == "/api/meta/etudier":
                    suj = str(body.get("sujet") or "").strip()
                    def _do_study(rt: AlixSanctuaireRuntime):
                        res = rt.meta_app.session_etude_autonome(
                            rt.sub,
                            rt.pipe._cascade_sources,
                            immunite=rt.pipe.immunite,
                            sujets_explicites=([suj] if suj else None),
                            max_items=3,
                        )
                        if suj:
                            rt.etat_v.curiosite_critique.marquer_explore(suj)
                        return {"ok": True, "result": res, "snapshot": rt.snapshot()}
                    self._send_json(actor.call(_do_study))
                    return

                if path == "/api/meta/approuver":
                    concept = str(body.get("concept") or "").strip()
                    self._send_json(actor.call(lambda rt: {"ok": True, "result": rt.meta_app.approuver_candidate_humain(concept, rt.sub), "snapshot": rt.snapshot()}))
                    return

                if path == "/api/scenarios/verdict":
                    sid = str(body.get("sid") or "").strip()
                    outcome = str(body.get("outcome") or "").strip()
                    self._send_json(actor.call(lambda rt: {"ok": True, "result": rt.mem_scen.enregistrer_verdict(sid, outcome), "snapshot": rt.snapshot()}))
                    return

                self._send_json({"ok": False, "error": f"Endpoint inconnu : {path}"}, status=404)
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=400)

    return SanctuaireHandler


def demarrer_serveur(
    port: int = 7878,
    open_browser: bool = True,
    base_store_dir: Optional[pathlib.Path] = None,
    enable_web: bool = False,
) -> None:
    t0 = time.perf_counter()
    print("=" * 92)
    print("🌌 LA SALLE D'ALIX — SERVEUR LOCAL THREE.JS (100 % HORS-LIGNE · 0 TOKEN · 127.0.0.1)")
    print("=" * 92)
    actor = AlixSanctuaireActor(base_store_dir=base_store_dir, enable_web=enable_web)
    dt_boot = (time.perf_counter() - t0) * 1000.0
    snap = actor.call(lambda rt: rt.snapshot())
    st = snap["memoire"]
    salle = snap["salle"]
    url = f"http://127.0.0.1:{port}/"
    print(f"✅ Alix prête en {dt_boot:.0f} ms | {st['total_fiches_mpos']} fiches .mmap | {st['mmap_neg_brules']} M-")
    print(f"🏛️  Mode Salle actif : {salle['mode']} ({len(salle['modifications'])} module(s) Three.js)")
    print(f"🌐 Ouvre dans ton navigateur : {url}")
    print("   (Ctrl+C pour fermer proprement la salle et sauvegarder l'état)")
    print("=" * 92)

    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(actor))
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🌙 Fermeture propre de La Salle d'Alix...")
    finally:
        server.server_close()
        actor.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="Serveur local 100 % hors-ligne de La Salle d'Alix (Three.js + Alix-Logomate 0-Token)")
    ap.add_argument("--port", type=int, default=7878)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--web", action="store_true", help="Autorise le repli Wikipedia Web sur ABSTENTION")
    args = ap.parse_args()
    demarrer_serveur(port=args.port, open_browser=not args.no_browser, enable_web=args.web)


if __name__ == "__main__":
    main()
