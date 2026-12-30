#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit Falsifiable — La Salle d'Alix Three.js + Cartouche OR 52 + Serveur Local 100 % 0-Token.

Vérifie :
  1. Cartouche OR 52 (`or_52_threejs_webgl_3d.jsonl`) scellée & installée (>= 52 Cartouches OR, >= 952 fiches),
     explication Three.js + réfutation stricte d'un mythe WebGL M- (`.dispose()`).
  2. Sandbox JS TH117 : rejette `fetch`, `eval`, `document.cookie`, `window.location`, absence de `group.add`,
     accepte un module Three.js propre.
  3. Sculpture Three.js par Alix en langage naturel & autonome via `AlixLogomatePipeline` :
     - Question définitionnelle non détournée ("C'est quoi la salle d'Alix ?")
     - Métamorphose canonique (`SALLE_TOTEMS_FEU`, `SANCTUAIRE_VERALUME`, `LAC_ETOILES_ARBRE`)
     - Génération de vrai code Three.js (`banc argenté`, `cristal flottant`, `neige boréale`)
     - Auto-sculpture autonome depuis l'état interne VERALUME (`Sculpte ta salle selon ton état`)
     - Persistance disque JSON + Annuler (`undo`) + Réinitialiser (`reset`)
     - 100 % 0 token (`tokens_amont == 0` et `tokens_bouche == 0`).
  4. Serveur HTTP local `alix_sanctuaire_3d_server.py` (port éphémère sur 127.0.0.1) :
     - Fichiers statiques hors-ligne (`index.html`, `style.css`, `scene3d.js`, `app.js`, `vendor/three.module.min.js`)
     - Blocage traversée de chemin (`/../alix_sanctuaire_3d_server.py` -> 403/404)
     - Endpoints API `/api/bootstrap`, `/api/chat`, `/api/salle/code` (accepte valide / rejette malveillant 400), `/api/th117`.
"""

from __future__ import annotations

import json
import pathlib
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from alix_logomate_pipeline import AlixLogomatePipeline
from alix_sanctuaire_3d_server import AlixSanctuaireActor, make_handler
from bouche_vivante_mmap import BoucheVivanteMmap
from cartouches_or import CARTOUCHES_DIR, installer_toutes_cartouches_or
from etat_interne_veralume import EtatInterneVeralume
from mmap_conceptuel_2d import SubstratConceptuelMmap
from professeur_cartouches_or import forger_et_sceller_cartouches_or
from sculpteur_salle_3d import SculpteurSalle3D, valider_code_threejs_sandbox
from socle_initial_alix import initialiser_socle_alix


def _http_req(url: str, method: str = "GET", payload: dict | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read()


def main() -> int:
    print("=" * 96)
    print("🌌 AUDIT FALSIFIABLE — LA SALLE D'ALIX THREE.JS (OR 52 · SANDBOX TH117 · SERVEUR 100 % LOCAL)")
    print("=" * 96)

    tmp = pathlib.Path(tempfile.mkdtemp(prefix="alix_audit_salle3d_"))
    ok_checks = 0
    total_checks = 0

    def check(label: str, cond: bool, detail: str = "") -> None:
        nonlocal ok_checks, total_checks
        total_checks += 1
        if cond:
            ok_checks += 1
            print(f"  [PASS] {label}" + (f" ({detail})" if detail else ""))
        else:
            print(f"  [FAIL] {label}" + (f" -> {detail}" if detail else ""))

    try:
        # ----------------------------------------------------------------------
        # 1. CARTOUCHE OR 52 THREE.JS & WEBGL 3D
        # ----------------------------------------------------------------------
        print("\n── 1. Scellement & Vérification Cartouche OR 52 (Three.js / Salle d'Alix) ──")
        sub = SubstratConceptuelMmap(tmp / "mem_or", dim=256, slots_per_shard=4096)
        initialiser_socle_alix(sub)
        if not (CARTOUCHES_DIR / "or_52_threejs_webgl_3d.jsonl").exists():
            forger_et_sceller_cartouches_or(sub)
        else:
            installer_toutes_cartouches_or(sub)

        st = sub.stats()
        n_cart = len([p for p in CARTOUCHES_DIR.glob("or_*.jsonl")])
        check("52 Cartouches OR scellées sur disque", n_cart >= 52, f"n={n_cart}")
        check("Substrat .mmap >= 952 fiches OR", st["total_fiches_mpos"] >= 952, f"fiches={st['total_fiches_mpos']}")
        check("Cartouche or_52_threejs_webgl_3d active", "or_52_threejs_webgl_3d" in (st.get("par_cartouche") or {}))

        bouche = BoucheVivanteMmap(_HERE / "memoire_parole") if (_HERE / "memoire_parole" / "bouche_vivante.sqlite").exists() else None
        etat_v = EtatInterneVeralume(tmp / "etat", dim=256, max_slots=512)
        sculpteur = SculpteurSalle3D(tmp / "salle_3d")

        pipe = AlixLogomatePipeline(
            substrat_2d=sub,
            bouche=bouche,
            etat_interne=etat_v,
            sculpteur_salle=sculpteur,
            enable_c_core=False,
            enable_ksil_os=False,
            enable_bus_unifie=False,
            enable_arborescence=False,
        )

        # Réfutation M- Three.js (`.dispose()`)
        out_myth = pipe.repondre("C'est vrai qu'appeler scene.remove dans Three.js libère automatiquement toute la mémoire GPU des géométries ?")
        check(
            "Réfutation M- Three.js (scene.remove ne libère pas la VRAM sans dispose)",
            out_myth["statut"] == "REFUTE" and out_myth["tokens_amont"] == 0,
            f"statut={out_myth['statut']} | {out_myth['reponse'][:90]}",
        )

        # Question définitionnelle sur La Salle d'Alix -> doit aller vers OR 52, PAS déclencher une modification
        out_def = pipe.repondre("C'est quoi la Salle d'Alix et l'Arbre de Vie dans Three.js ?")
        check(
            "Question définitionnelle non détournée par le sculpteur",
            out_def["statut"] == "PROUVE" and out_def["organe_source"] == "Substrat_Conceptuel_2D_Mmap" and out_def["salle_update"] is None,
            f"organe={out_def['organe_source']}",
        )

        # ----------------------------------------------------------------------
        # 2. FALSIFICATION SANDBOX JS TH117
        # ----------------------------------------------------------------------
        print("\n── 2. Falsification Sandbox Three.js TH117 ──")
        bad_payloads = [
            ("fetch exfiltration", "fetch('https://evil.test'); const m = new THREE.Mesh(); group.add(m);"),
            ("eval injection", "eval('alert(1)'); const m = new THREE.Mesh(); group.add(m);"),
            ("document.cookie", "const x = document.cookie; const m = new THREE.Mesh(); group.add(m);"),
            ("window.location", "window.location = 'http://x'; const m = new THREE.Mesh(); group.add(m);"),
            ("sans group.add", "const m = new THREE.Mesh(new THREE.BoxGeometry(1,1,1));"),
            ("sans THREE.", "const x = 42; group.add(x);"),
        ]
        for lbl_b, code_b in bad_payloads:
            ok_v, motif = valider_code_threejs_sandbox(code_b)
            check(f"Sandbox rejette {lbl_b}", not ok_v, motif)

        good_js = "const m = new THREE.Mesh(new THREE.SphereGeometry(0.5,16,16), new THREE.MeshBasicMaterial({color:'#f0c36d'})); group.add(m);"
        ok_g, _ = valider_code_threejs_sandbox(good_js)
        check("Sandbox accepte module Three.js propre", ok_g)

        # ----------------------------------------------------------------------
        # 3. SCULPTURE THREE.JS PAR ALIX (NL, AUTO-ÉTAT, PERSISTANCE, UNDO, RESET)
        # ----------------------------------------------------------------------
        print("\n── 3. Sculpture Three.js par Alix & Persistance Disque ──")
        out_tot = pipe.repondre("Passe la salle en mode salle des totems")
        check(
            "Métamorphose canonique -> SALLE_TOTEMS_FEU",
            out_tot["organe_source"] == "Sculpteur_Salle_3D/THREEJS"
            and sculpteur.state["mode"] == "SALLE_TOTEMS_FEU"
            and out_tot["tokens_amont"] == 0,
            f"mode={sculpteur.state['mode']}",
        )

        out_banc = pipe.repondre("Ajoute le banc argenté près de l'arbre dans la salle")
        code_banc = (out_banc.get("salle_update") or {}).get("code_js", "")
        ok_banc, _ = valider_code_threejs_sandbox(code_banc)
        check(
            "Génération vrai code Three.js (Banc argenté)",
            ok_banc and "THREE.MeshPhysicalMaterial" in code_banc and len(sculpteur.state["modifications"]) == 1,
            f"mods={len(sculpteur.state['modifications'])}",
        )

        out_neige = pipe.repondre("Fais neiger doucement dans la salle")
        code_neige = (out_neige.get("salle_update") or {}).get("code_js", "")
        check(
            "Génération vrai code Three.js (Neige boréale THREE.Points)",
            valider_code_threejs_sandbox(code_neige)[0] and "THREE.Points" in code_neige and len(sculpteur.state["modifications"]) == 2,
            f"mods={len(sculpteur.state['modifications'])}",
        )

        out_auto = pipe.repondre("Sculpte ta salle selon ton état")
        code_auto = (out_auto.get("salle_update") or {}).get("code_js", "")
        check(
            "Auto-sculpture autonome depuis l'état interne VERALUME",
            valider_code_threejs_sandbox(code_auto)[0] and len(sculpteur.state["modifications"]) == 3,
            f"auteur={sculpteur.state['modifications'][-1]['auteur']}",
        )

        # Persistance sur disque après réouverture
        sculpteur_re = SculpteurSalle3D(tmp / "salle_3d")
        check(
            "Persistance JSON de la salle après redémarrage",
            sculpteur_re.state["mode"] == "SALLE_TOTEMS_FEU" and len(sculpteur_re.state["modifications"]) == 3,
            f"mode={sculpteur_re.state['mode']}, mods={len(sculpteur_re.state['modifications'])}",
        )

        # Undo & Reset
        pipe.repondre("Retire le dernier ajout dans la salle")
        check("Annulation (undo) retire exactement 1 module", len(sculpteur.state["modifications"]) == 2)
        pipe.repondre("Réinitialise la salle")
        check(
            "Réinitialisation (reset) revient à LAC_ETOILES_ARBRE propre",
            sculpteur.state["mode"] == "LAC_ETOILES_ARBRE" and len(sculpteur.state["modifications"]) == 0,
        )

        pipe.close()
        if bouche is not None:
            bouche.close()
        etat_v.close()
        sub.close()

        # ----------------------------------------------------------------------
        # 4. SERVEUR LOCAL HTTP THREE.JS SUR 127.0.0.1 (PORT ÉPHÉMÈRE)
        # ----------------------------------------------------------------------
        print("\n── 4. Serveur Local Sanctuaire 3D (Statiques Hors-Ligne + API JSON + TH117) ──")
        rt = AlixSanctuaireActor(base_store_dir=tmp / "srv_store", enable_web=False, light_mode=True)
        httpd = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(rt))
        port = httpd.server_address[1]
        th = threading.Thread(target=httpd.serve_forever, daemon=True)
        th.start()
        base = f"http://127.0.0.1:{port}"

        try:
            st_i, ct_i, body_i = _http_req(f"{base}/")
            check("GET / sert index.html (200)", st_i == 200 and b"salle-canvas" in body_i, f"ct={ct_i}")

            st_t, ct_t, body_t = _http_req(f"{base}/vendor/three.module.min.js")
            check(
                "GET /vendor/three.module.min.js (Three.js 100 % hors-ligne > 500 Ko, MIME JS)",
                st_t == 200 and len(body_t) > 500_000 and "javascript" in ct_t.lower(),
                f"{len(body_t):,} o | {ct_t}",
            )

            st_s, _, _ = _http_req(f"{base}/scene3d.js")
            st_a, _, _ = _http_req(f"{base}/app.js")
            st_c, _, _ = _http_req(f"{base}/style.css")
            check("GET /scene3d.js, /app.js, /style.css -> 200", st_s == 200 and st_a == 200 and st_c == 200)

            st_trav, _, _ = _http_req(f"{base}/../alix_sanctuaire_3d_server.py")
            check("Protection traversée de chemin bloquée (403/404)", st_trav in (403, 404), f"http={st_trav}")

            st_b, _, body_b = _http_req(f"{base}/api/bootstrap")
            j_boot = json.loads(body_b.decode("utf-8"))
            check(
                "GET /api/bootstrap complet (salle + etat_interne + memoire + th117)",
                st_b == 200 and j_boot.get("ok") and "salle" in j_boot and "etat_interne" in j_boot and j_boot.get("th117_actif") is True,
            )

            st_ch, _, body_ch = _http_req(
                f"{base}/api/chat",
                method="POST",
                payload={"message": "Ajoute un cristal flottant bleu à gauche dans la salle"},
            )
            j_ch = json.loads(body_ch.decode("utf-8"))
            check(
                "POST /api/chat sculpte en Three.js (0 token) et met à jour le snapshot",
                st_ch == 200
                and j_ch.get("tokens_amont") == 0
                and j_ch.get("salle_update") is not None
                and len(j_ch["snapshot"]["salle"]["modifications"]) == 1,
            )

            st_bad, _, _ = _http_req(
                f"{base}/api/salle/code",
                method="POST",
                payload={"label": "Evil", "code_js": "fetch('http://evil'); THREE.Mesh; group.add(x);"},
            )
            check("POST /api/salle/code rejette code malveillant (HTTP 400)", st_bad == 400, f"http={st_bad}")

            st_ok, _, body_ok = _http_req(
                f"{base}/api/salle/code",
                method="POST",
                payload={"label": "Orbe doré", "code_js": good_js},
            )
            j_ok = json.loads(body_ok.decode("utf-8"))
            check(
                "POST /api/salle/code accepte et persiste un module Three.js valide",
                st_ok == 200 and j_ok.get("ok") and len(j_ok["snapshot"]["salle"]["modifications"]) == 2,
            )

            st_th0, _, body_th0 = _http_req(f"{base}/api/th117", method="POST", payload={"active": False})
            j_th0 = json.loads(body_th0.decode("utf-8"))
            st_th1, _, body_th1 = _http_req(f"{base}/api/th117", method="POST", payload={"active": True})
            j_th1 = json.loads(body_th1.decode("utf-8"))
            check(
                "POST /api/th117 bascule l'arrêt d'urgence physique (OFF -> ON)",
                st_th0 == 200 and j_th0.get("th117_actif") is False and st_th1 == 200 and j_th1.get("th117_actif") is True,
            )
        finally:
            httpd.shutdown()
            httpd.server_close()
            rt.close()

    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 96)
    print(f"🏆 RÉSULTAT AUDIT SALLE 3D THREE.JS : {ok_checks}/{total_checks} PASS ({100.0 * ok_checks / max(1, total_checks):.1f} %)")
    print("=" * 96)
    return 0 if ok_checks == total_checks else 1


if __name__ == "__main__":
    raise SystemExit(main())
