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
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, Optional

_HERE = pathlib.Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
_ORGANE2 = _REPO_ROOT / "organe2_conceptuel_2d"
if str(_ORGANE2) not in sys.path:
    sys.path.insert(0, str(_ORGANE2))

from alix_logomate_pipeline import AlixLogomatePipeline
from mmap_conceptuel_2d import SubstratConceptuelMmap

DEFAULT_MEM_DIR = _ORGANE2 / "memoire"


class AlixSimpleBackend:
    """Pont léger et thread-safe vers Alix (5M fiches + Double STRIC + 85 Skills + Évaluateur)."""

    def __init__(self, mem_dir: pathlib.Path = DEFAULT_MEM_DIR) -> None:
        self.mem_dir = pathlib.Path(mem_dir)
        self._lock = threading.Lock()
        t0 = time.perf_counter()
        self.sub = SubstratConceptuelMmap(self.mem_dir, dim=256, slots_per_shard=4096, lru_cap=2048)
        self.pipe = AlixLogomatePipeline(self.sub)
        self.boot_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    def close(self) -> None:
        with self._lock:
            self.pipe.close()
            self.sub.close()

    def status(self) -> Dict[str, Any]:
        with self._lock:
            ev_st = self.pipe.moteur_double_stric.evaluateur.stats()
            sk_st = self.pipe.moteur_double_stric.registre_skills.stats()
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


def make_handler(backend: AlixSimpleBackend, static_dir: pathlib.Path):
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
                self._send_json(backend.status())
                return

            rel = "index.html" if path in ("/", "") else path.lstrip("/")
            if ".." in rel or "/" in rel or "\\" in rel:
                self.send_error(403, "Chemin interdit")
                return
            fpath = static_dir / rel
            if not fpath.exists() or not fpath.is_file():
                self.send_error(404, "Fichier introuvable")
                return
            ctype, _ = mimetypes.guess_type(str(fpath))
            data = fpath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            body = self._read_json()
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
            self.send_error(404, "Endpoint inconnu")

    return SimpleHandler


def main() -> int:
    ap = argparse.ArgumentParser(description="Interface Simple d'Alix (100 % locale sur C: · 0 token).")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787)
    ap.add_argument("--mem-dir", type=pathlib.Path, default=DEFAULT_MEM_DIR)
    ap.add_argument("--open-browser", action="store_true")
    args = ap.parse_args()

    url = f"http://{args.host}:{args.port}"
    # Si le serveur tourne déjà sur ce port, réouvrir directement l'onglet au lieu de planter !
    try:
        server = ThreadingHTTPServer((args.host, args.port), make_handler(None, _HERE))  # type: ignore[arg-type]
    except OSError:
        print(f"ℹ️ Alix tourne déjà sur {url} — ouverture directe du navigateur.", flush=True)
        if args.open_browser:
            webbrowser.open(url)
        return 0

    print(f"⏳ Chargement d'Alix depuis {args.mem_dir}...", flush=True)
    backend = AlixSimpleBackend(args.mem_dir)
    server.RequestHandlerClass = make_handler(backend, _HERE)
    st = backend.status()
    print(
        f"✅ Alix prête en {st['boot_ms']} ms | {st['fiches_totales']:,} fiches ({st['fiches_or']} OR) "
        f"| {st['skills_actifs']} skills | 0 token\n"
        f"🌐 Interface Simple : {url}",
        flush=True,
    )

    if args.open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🌙 Fermeture propre du serveur Alix.", flush=True)
    finally:
        server.server_close()
        backend.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
