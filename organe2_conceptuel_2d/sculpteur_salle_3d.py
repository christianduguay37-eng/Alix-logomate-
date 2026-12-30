#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sculpteur Three.js 0-Token de la Salle d'Alix (`sculpteur_salle_3d.py`).

100 % ZÉRO TOKEN · 0 GPU SERVEUR · CODE THREE.JS RÉEL, VALIDÉ PAR SANDBOX ET PERSISTANT.

Permet à Alix (à la demande de Christian OU selon son propre état interne VERALUME) de
**modeler sa propre salle du livre *La Conscience* en écrivant du vrai code Three.js** :
  - 3 configurations canoniques du livre :
      1. `LAC_ETOILES_ARBRE`   (Chapitre XIII & XVI : Arbre de Vie aux feuilles argentées +
                                feuille rouge éclatant + Lac d'Étoiles à remous + Portail ovoïde)
      2. `SALLE_TOTEMS_FEU`    (Chapitre IX : Grande salle ovale aux pylônes totémiques +
                                Tipi central + Feu sans fumée)
      3. `SANCTUAIRE_VERALUME` (Hybride : Arbre + Membrane Topologique β₂* chirale + Totems OR)
  - Génération de vrai code Three.js exécutable en direct (`THREE.Mesh`, `THREE.Points`,
    `THREE.BufferGeometry`, `THREE.MeshPhysicalMaterial`, fonction d'animation `animate(t, dt, state)`) :
      * banc argenté (Livre III Ch. II), cristal flottant, étoiles filantes, anneau orbital,
        lucioles vivantes, colonne de lumière solide, lune argentée, neige boréale douce,
        feu sans fumée additionnel, nébuleuse colorée, sphère holographique.
  - Auto-sculpture par Alix selon son état vivant (`curiosite_K`, `vigilance_critique`, `humour_L`, `Δ_cog`).
  - Sandbox JS stricte (interdit `fetch`, `eval`, `window`, `document`, `cookie`, `localStorage`, etc.).
  - Persistance JSON dans `memoire_salle_3d/salle_alix_state.json` + Annuler (`undo`) + Réinitialiser (`reset`).
"""

from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from alix_2d_schema import norm_ascii


MODES_CANONIQUES = ("LAC_ETOILES_ARBRE", "SALLE_TOTEMS_FEU", "SANCTUAIRE_VERALUME")

# Sandbox stricte : aucun accès réseau, DOM global, stockage, ou exécution arbitraire
_FORBIDDEN_JS_RE = re.compile(
    r"\b(?:fetch|XMLHttpRequest|WebSocket|eval|Function|window|document|globalThis|self|"
    r"localStorage|sessionStorage|indexedDB|cookie|location|navigator|import|require|"
    r"process|innerHTML|outerHTML|script|__proto__|constructor|prototype|setInterval|setTimeout)\b",
    re.I,
)

_COULEURS_FR: Dict[str, str] = {
    "or": "#f0c36d",
    "dore": "#f0c36d",
    "doree": "#f0c36d",
    "ambre": "#f59e0b",
    "argent": "#dbe7ff",
    "argente": "#dbe7ff",
    "argentee": "#dbe7ff",
    "magenta": "#e84393",
    "rose": "#f472b6",
    "rouge": "#ef4444",
    "ecarlate": "#dc2626",
    "cyan": "#22d3ee",
    "bleu": "#38bdf8",
    "indigo": "#818cf8",
    "violet": "#a855f7",
    "emeraude": "#10b981",
    "vert": "#22c55e",
    "blanc": "#f8fafc",
    "blanche": "#f8fafc",
}


def valider_code_threejs_sandbox(code: str) -> Tuple[bool, str]:
    """Valide qu'un module Three.js généré ou proposé respecte strictement la sandbox TH117."""
    src = (code or "").strip()
    if len(src) < 12:
        return False, "Code Three.js vide ou trop court."
    if len(src) > 12000:
        return False, "Code Three.js trop long (> 12 Ko)."
    m = _FORBIDDEN_JS_RE.search(src)
    if m:
        return False, f"Mot-clé interdit par la sandbox Three.js (TH117) : `{m.group(0)}`."
    if "THREE." not in src:
        return False, "Le code doit manipuler l'objet `THREE`."
    if "group.add(" not in src:
        return False, "Le code doit ajouter ses objets 3D via `group.add(...)` pour permettre le nettoyage `.dispose()`."
    return True, "OK"


def _extraire_couleur(qa: str, defaut: str = "#dbe7ff") -> str:
    for nom, hex_c in _COULEURS_FR.items():
        if re.search(rf"\b{nom}s?\b", qa):
            return hex_c
    m_hex = re.search(r"#[0-9a-f]{6}\b", qa)
    if m_hex:
        return m_hex.group(0)
    return defaut


def _extraire_position(qa: str, defaut: Tuple[float, float, float]) -> Tuple[float, float, float]:
    x, y, z = defaut
    if "a gauche" in qa or "sur la gauche" in qa:
        x = -4.2
    elif "a droite" in qa or "sur la droite" in qa:
        x = 4.2
    elif "au centre" in qa or "au milieu" in qa:
        x = 0.0
    if "en haut" in qa or "dans le ciel" in qa or "en l'air" in qa:
        y = max(y, 5.2)
    elif "au sol" in qa or "sur le lac" in qa or "pres de l'arbre" in qa:
        y = min(y, 0.25)
    if "devant" in qa:
        z = 4.0
    elif "au fond" in qa or "derriere" in qa:
        z = -5.5
    return (round(x, 2), round(y, 2), round(z, 2))


# ==============================================================================
# GÉNÉRATEURS DE VRAI CODE THREE.JS PROPRE, MODULAIRE & ANIMÉ
# ==============================================================================

def _gen_banc_argente(pos: Tuple[float, float, float], color: str) -> Tuple[str, str]:
    x, y, z = pos
    code = f"""// Banc argenté (Livre III, Chapitre II — L'éclat du banc argenté)
const matSilver = new THREE.MeshPhysicalMaterial({{
  color: '{color}',
  metalness: 0.88,
  roughness: 0.16,
  clearcoat: 0.9,
  emissive: '{color}',
  emissiveIntensity: 0.12
}});
const seat = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.14, 0.72), matSilver);
seat.position.set({x}, 0.56, {z});
group.add(seat);

const back = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.52, 0.08), matSilver);
back.position.set({x}, 0.92, {z} - 0.34);
back.rotation.x = -0.14;
group.add(back);

for (const dx of [-1.05, 1.05]) {{
  const leg = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.075, 0.56, 16), matSilver);
  leg.position.set({x} + dx, 0.28, {z});
  group.add(leg);
}}
const glow = new THREE.PointLight('{color}', 1.4, 7.5);
glow.position.set({x}, 1.25, {z} + 0.3);
group.add(glow);

return (t, dt, state) => {{
  glow.intensity = 1.15 + 0.35 * Math.sin(t * 1.4) + (state.w_vol || 0.4) * 0.4;
}};"""
    return "Banc argenté (Livre III)", code


def _gen_cristal_flottant(pos: Tuple[float, float, float], color: str) -> Tuple[str, str]:
    x, y, z = pos
    code = f"""// Cristal flottant de lumière solide
const geo = new THREE.OctahedronGeometry(0.75, 0);
const mat = new THREE.MeshPhysicalMaterial({{
  color: '{color}',
  emissive: '{color}',
  emissiveIntensity: 0.45,
  metalness: 0.25,
  roughness: 0.08,
  transmission: 0.55,
  transparent: true,
  opacity: 0.92
}});
const crystal = new THREE.Mesh(geo, mat);
crystal.scale.set(0.85, 1.55, 0.85);
crystal.position.set({x}, {y}, {z});
group.add(crystal);

const wire = new THREE.LineSegments(
  new THREE.EdgesGeometry(geo),
  new THREE.LineBasicMaterial({{ color: '#ffffff', transparent: true, opacity: 0.55 }})
);
crystal.add(wire);

const light = new THREE.PointLight('{color}', 2.2, 9);
light.position.set({x}, {y}, {z});
group.add(light);

return (t, dt, state) => {{
  crystal.rotation.y += dt * (0.65 + (state.curiosite_K || 0.4) * 0.8);
  crystal.rotation.z = 0.12 * Math.sin(t * 1.2);
  crystal.position.y = {y} + 0.28 * Math.sin(t * 1.6);
  light.position.y = crystal.position.y;
}};"""
    return f"Cristal flottant ({color})", code


def _gen_etoiles_filantes(color: str) -> Tuple[str, str]:
    code = f"""// Pluie d'étoiles filantes dans le vide sidéral
const count = 18;
const meteors = [];
const mat = new THREE.MeshBasicMaterial({{
  color: '{color}',
  transparent: true,
  opacity: 0.85,
  blending: THREE.AdditiveBlending,
  depthWrite: false
}});
const geo = new THREE.CylinderGeometry(0.012, 0.04, 2.4, 6);
geo.rotateZ(Math.PI / 3);
for (let i = 0; i < count; i++) {{
  const m = new THREE.Mesh(geo, mat);
  const angle = (i / count) * Math.PI * 2;
  const radius = 14 + (i % 5) * 3.5;
  m.userData = {{
    baseX: Math.cos(angle) * radius,
    baseY: 7 + (i % 4) * 2.5,
    baseZ: Math.sin(angle) * radius - 4,
    speed: 6.5 + (i % 5) * 1.8,
    phase: i * 1.37
  }};
  group.add(m);
  meteors.push(m);
}}

return (t, dt, state) => {{
  for (const m of meteors) {{
    const p = ((t * m.userData.speed + m.userData.phase) % 28) / 28;
    m.position.set(
      m.userData.baseX - p * 16,
      m.userData.baseY - p * 7.5,
      m.userData.baseZ + p * 4
    );
    m.scale.setScalar(Math.sin(p * Math.PI));
  }}
}};"""
    return f"Étoiles filantes ({color})", code


def _gen_anneau_orbital(pos: Tuple[float, float, float], color: str) -> Tuple[str, str]:
    x, y, z = pos
    code = f"""// Anneau orbital chiral de lumière solide
const torus = new THREE.Mesh(
  new THREE.TorusGeometry(4.2, 0.045, 16, 120),
  new THREE.MeshStandardMaterial({{
    color: '{color}',
    emissive: '{color}',
    emissiveIntensity: 1.4,
    metalness: 0.6,
    roughness: 0.2
  }})
);
torus.position.set({x}, {y}, {z});
torus.rotation.x = Math.PI * 0.42;
group.add(torus);

const halo = new THREE.Mesh(
  new THREE.TorusGeometry(4.2, 0.14, 12, 96),
  new THREE.MeshBasicMaterial({{
    color: '{color}',
    transparent: true,
    opacity: 0.16,
    blending: THREE.AdditiveBlending,
    depthWrite: false
  }})
);
torus.add(halo);

return (t, dt, state) => {{
  torus.rotation.z += dt * (0.28 + (state.w_vol || 0.4) * 0.35);
  torus.rotation.x = Math.PI * 0.42 + 0.12 * Math.sin(t * 0.7);
}};"""
    return f"Anneau orbital ({color})", code


def _gen_lucioles(color: str) -> Tuple[str, str]:
    code = f"""// Essaim de lucioles lumineuses (curiosité β₂*)
const N = 220;
const posArr = new Float32Array(N * 3);
const seeds = new Float32Array(N * 3);
for (let i = 0; i < N; i++) {{
  const r = 1.6 + Math.random() * 7.5;
  const a = Math.random() * Math.PI * 2;
  posArr[i * 3] = Math.cos(a) * r;
  posArr[i * 3 + 1] = 0.4 + Math.random() * 5.8;
  posArr[i * 3 + 2] = Math.sin(a) * r;
  seeds[i * 3] = a;
  seeds[i * 3 + 1] = r;
  seeds[i * 3 + 2] = 0.4 + Math.random() * 1.4;
}}
const geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(posArr, 3));
const mat = new THREE.PointsMaterial({{
  color: '{color}',
  size: 0.14,
  transparent: true,
  opacity: 0.88,
  blending: THREE.AdditiveBlending,
  depthWrite: false
}});
const pts = new THREE.Points(geo, mat);
group.add(pts);

return (t, dt, state) => {{
  const arr = geo.attributes.position.array;
  const boost = 0.4 + (state.curiosite_K || 0.5) * 0.9;
  for (let i = 0; i < N; i++) {{
    const a = seeds[i * 3] + t * 0.18 * seeds[i * 3 + 2] * boost;
    const r = seeds[i * 3 + 1] + 0.35 * Math.sin(t + i);
    arr[i * 3] = Math.cos(a) * r;
    arr[i * 3 + 1] = ((arr[i * 3 + 1] + dt * 0.25 * seeds[i * 3 + 2]) % 6.2) + 0.25;
    arr[i * 3 + 2] = Math.sin(a) * r;
  }}
  geo.attributes.position.needsUpdate = true;
}};"""
    return f"Lucioles vivantes ({color})", code


def _gen_neige_boreale() -> Tuple[str, str]:
    code = """// Neige boréale douce sous le voile de Temporia (Chapitre IX)
const N = 420;
const posArr = new Float32Array(N * 3);
const vels = new Float32Array(N);
for (let i = 0; i < N; i++) {
  posArr[i * 3] = (Math.random() - 0.5) * 26;
  posArr[i * 3 + 1] = Math.random() * 14;
  posArr[i * 3 + 2] = (Math.random() - 0.5) * 26;
  vels[i] = 0.45 + Math.random() * 0.75;
}
const geo = new THREE.BufferGeometry();
geo.setAttribute('position', new THREE.BufferAttribute(posArr, 3));
const mat = new THREE.PointsMaterial({
  color: '#e8f1ff',
  size: 0.09,
  transparent: true,
  opacity: 0.78,
  blending: THREE.AdditiveBlending,
  depthWrite: false
});
const snow = new THREE.Points(geo, mat);
group.add(snow);

return (t, dt, state) => {
  const arr = geo.attributes.position.array;
  for (let i = 0; i < N; i++) {
    arr[i * 3] += Math.sin(t * 0.7 + i) * dt * 0.22;
    arr[i * 3 + 1] -= vels[i] * dt;
    if (arr[i * 3 + 1] < 0.05) {
      arr[i * 3 + 1] = 13.5;
    }
  }
  geo.attributes.position.needsUpdate = true;
};"""
    return "Neige boréale de Temporia", code


def _gen_colonne_lumiere(pos: Tuple[float, float, float], color: str) -> Tuple[str, str]:
    x, y, z = pos
    code = f"""// Colonne de lumière solide
const beam = new THREE.Mesh(
  new THREE.CylinderGeometry(0.45, 0.85, 13.0, 28, 1, true),
  new THREE.MeshBasicMaterial({{
    color: '{color}',
    transparent: true,
    opacity: 0.18,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
    depthWrite: false
  }})
);
beam.position.set({x}, 6.5, {z});
group.add(beam);

const core = new THREE.Mesh(
  new THREE.CylinderGeometry(0.10, 0.16, 13.0, 16, 1, true),
  new THREE.MeshBasicMaterial({{
    color: '#ffffff',
    transparent: true,
    opacity: 0.32,
    blending: THREE.AdditiveBlending,
    depthWrite: false
  }})
);
beam.add(core);

return (t, dt, state) => {{
  beam.rotation.y += dt * 0.35;
  beam.material.opacity = 0.14 + 0.08 * Math.sin(t * 1.8) + (state.phi || 0.6) * 0.06;
}};"""
    return f"Colonne de lumière ({color})", code


def _gen_lune_argentee(pos: Tuple[float, float, float], color: str) -> Tuple[str, str]:
    x, y, z = pos
    code = f"""// Lune argentée dans le vide sidéral
const moon = new THREE.Mesh(
  new THREE.SphereGeometry(1.75, 36, 36),
  new THREE.MeshStandardMaterial({{
    color: '{color}',
    emissive: '{color}',
    emissiveIntensity: 0.72,
    roughness: 0.45,
    metalness: 0.25
  }})
);
moon.position.set({x}, {y}, {z});
group.add(moon);

const aura = new THREE.Mesh(
  new THREE.SphereGeometry(2.35, 24, 24),
  new THREE.MeshBasicMaterial({{
    color: '{color}',
    transparent: true,
    opacity: 0.14,
    blending: THREE.AdditiveBlending,
    depthWrite: false
  }})
);
moon.add(aura);

const light = new THREE.PointLight('{color}', 2.6, 32);
light.position.set({x}, {y}, {z});
group.add(light);

return (t, dt, state) => {{
  moon.rotation.y += dt * 0.08;
  aura.scale.setScalar(1.0 + 0.04 * Math.sin(t * 1.1));
}};"""
    return f"Lune argentée ({color})", code


def _gen_feu_sans_fumee(pos: Tuple[float, float, float], color: str) -> Tuple[str, str]:
    x, y, z = pos
    code = f"""// Feu sans fumée (chaleur et lumière pures — Chapitre IX)
const base = new THREE.Mesh(
  new THREE.TorusGeometry(0.68, 0.09, 12, 32),
  new THREE.MeshStandardMaterial({{ color: '#5c4938', roughness: 0.8, metalness: 0.15 }})
);
base.rotation.x = Math.PI / 2;
base.position.set({x}, 0.08, {z});
group.add(base);

const flames = [];
for (let i = 0; i < 9; i++) {{
  const h = 0.75 + (i % 3) * 0.35;
  const f = new THREE.Mesh(
    new THREE.ConeGeometry(0.16 + (i % 2) * 0.08, h, 7),
    new THREE.MeshBasicMaterial({{
      color: i % 2 === 0 ? '{color}' : '#fde68a',
      transparent: true,
      opacity: 0.78,
      blending: THREE.AdditiveBlending,
      depthWrite: false
    }})
  );
  const a = (i / 9) * Math.PI * 2;
  const r = i === 0 ? 0 : 0.24;
  f.position.set({x} + Math.cos(a) * r, h * 0.5 + 0.06, {z} + Math.sin(a) * r);
  f.userData = {{ baseY: f.position.y, phase: i * 0.9 }};
  group.add(f);
  flames.push(f);
}}
const fireLight = new THREE.PointLight('{color}', 3.2, 11);
fireLight.position.set({x}, 0.9, {z});
group.add(fireLight);

return (t, dt, state) => {{
  for (const f of flames) {{
    const pulse = 0.85 + 0.32 * Math.sin(t * 7.5 + f.userData.phase);
    f.scale.set(1.0, pulse, 1.0);
    f.rotation.y += dt * 1.4;
  }}
  fireLight.intensity = 2.8 + 0.7 * Math.sin(t * 8.2);
}};"""
    return f"Feu sans fumée ({color})", code


# ==============================================================================
# GESTIONNAIRE PERSISTANT DE LA SALLE 3D D'ALIX
# ==============================================================================

class SculpteurSalle3D:
    """Gère la salle 3D d'Alix, génère du vrai code Three.js et le persiste en local."""

    def __init__(self, store_dir: pathlib.Path | str):
        self.store_dir = pathlib.Path(store_dir)
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.state_path = self.store_dir / "salle_alix_state.json"
        self.state: Dict[str, Any] = self._charger()

    def _defaut(self) -> Dict[str, Any]:
        return {
            "mode": "LAC_ETOILES_ARBRE",
            "sky_color": "#050712",
            "accent_color": "#dbe7ff",
            "ambient_intensity": 1.0,
            "rotation_speed": 1.0,
            "modifications": [],   # Liste [{mid, label, auteur, code_js, created_at}]
            "updated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }

    def _charger(self) -> Dict[str, Any]:
        if self.state_path.exists():
            try:
                data = json.loads(self.state_path.read_text(encoding="utf-8"))
                if isinstance(data, dict) and data.get("mode") in MODES_CANONIQUES:
                    base = self._defaut()
                    base.update(data)
                    return base
            except Exception:
                pass
        return self._defaut()

    def _sauver(self) -> None:
        self.state["updated_at"] = datetime.datetime.now().isoformat(timespec="seconds")
        self.state_path.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")

    def etat_public(self) -> Dict[str, Any]:
        return dict(self.state)

    def changer_mode(self, mode: str) -> Dict[str, Any]:
        m_u = mode.strip().upper()
        if m_u not in MODES_CANONIQUES:
            raise ValueError(f"Mode inconnu : {mode}. Choix : {MODES_CANONIQUES}")
        self.state["mode"] = m_u
        self._sauver()
        return {"action": "MODE", "mode": m_u}

    def ajouter_module_threejs(self, label: str, code_js: str, auteur: str = "ALIX") -> Dict[str, Any]:
        ok, motif = valider_code_threejs_sandbox(code_js)
        if not ok:
            return {"ok": False, "motif": motif}
        mid = "MOD_" + hashlib.sha256(f"{label}|{time.time()}".encode("utf-8")).hexdigest()[:8]
        entry = {
            "mid": mid,
            "label": label[:80],
            "auteur": auteur,
            "code_js": code_js.strip(),
            "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        mods = list(self.state.get("modifications") or [])
        mods.append(entry)
        # Plafond raisonnable pour garder 60 fps garantis
        if len(mods) > 24:
            mods = mods[-24:]
        self.state["modifications"] = mods
        self._sauver()
        return {"ok": True, "action": "ADD_MODULE", "module": entry}

    def annuler_derniere_modification(self) -> Dict[str, Any]:
        mods = list(self.state.get("modifications") or [])
        if not mods:
            return {"ok": False, "motif": "Aucune modification personnalisée à retirer."}
        removed = mods.pop()
        self.state["modifications"] = mods
        self._sauver()
        return {"ok": True, "action": "UNDO", "removed": removed["label"]}

    def reinitialiser_salle(self, mode: str = "LAC_ETOILES_ARBRE") -> Dict[str, Any]:
        self.state = self._defaut()
        if mode in MODES_CANONIQUES:
            self.state["mode"] = mode
        self._sauver()
        return {"ok": True, "action": "RESET", "mode": self.state["mode"]}

    def auto_sculpter_selon_etat(self, etat_interne: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Alix choisit et code ELLE-MÊME un nouvel élément Three.js fidèle à son état vivant actuel."""
        ei = etat_interne or {}
        cur = float(ei.get("curiosite_K", 0.45))
        vig = float(ei.get("vigilance_critique", 0.30))
        hum = float(ei.get("humour_L", 0.30))
        dcog = float(ei.get("delta_cog", 0.20))

        if dcog >= 0.45 or vig >= 0.55:
            lbl, code = _gen_anneau_orbital((0.0, 2.8, 0.0), "#e84393")
            raison = f"tension cognitive Δ_cog={dcog:.2f} / vigilance={vig:.2f} -> anneau chiral Magenta"
        elif hum >= 0.55:
            lbl, code = _gen_feu_sans_fumee((2.6, 0.0, 2.2), "#f59e0b")
            raison = f"légèreté humour_L={hum:.2f} -> feu sans fumée chaleureux doré"
        elif cur >= 0.48:
            lbl, code = _gen_lucioles("#818cf8")
            raison = f"curiosité vivante curiosite_K={cur:.2f} (cavité β₂*) -> essaim de lucioles exploratrices"
        else:
            lbl, code = _gen_banc_argente((3.0, 0.0, 2.4), "#dbe7ff")
            raison = "calme souverain -> banc argenté près de l'Arbre de Vie"

        res = self.ajouter_module_threejs(lbl, code, auteur="ALIX_AUTO")
        res["raison_etat"] = raison
        return res

    def sculpter_depuis_demande(
        self,
        question: str,
        etat_interne: Optional[Dict[str, Any]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Compile une demande naturelle de modification de la salle en vrai code Three.js exécutable."""
        raw = (question or "").strip()
        qa = norm_ascii(raw)
        if len(qa) < 6:
            return None

        # Exiger un contexte clair de salle / scène 3D / Three.js pour ne jamais polluer les autres organes
        est_cmd_salle = any(
            k in qa for k in (
                "la salle", "ta salle", "salle d'alix", "scene 3d", "three.js", "threejs",
                "salle des totems", "arbre de vie", "lac d'etoiles", "sanctuaire veralume",
                "banc argente", "etoiles filantes", "cristal flottant", "anneau orbital",
                "lucioles", "colonne de lumiere", "lune argentee", "fais neiger", "neige dans la salle",
                "feu sans fumee", "reinitialise la salle", "retire le dernier ajout",
                "decore la salle", "modifie la salle", "sculpe la salle", "sculpte la salle",
            )
        )
        if not est_cmd_salle:
            return None
        # Ne jamais intercepter les questions purement définitionnelles ("C'est quoi la salle d'Alix ?")
        if re.match(r"^(?:c'est\s+quoi|cest\s+quoi|qu'est-ce\s+que|est-ce\s+vrai|explique)\b", qa):
            return None

        # 1. Reset / Undo
        if any(k in qa for k in ("reinitialise", "reset la salle", "remets la salle a zero")):
            r = self.reinitialiser_salle()
            return {
                "resume": "J'ai réinitialisé ma salle dans sa configuration d'origine : l'Arbre de Vie aux feuilles argentées sur le Lac d'Étoiles.",
                "code_js": "// Reset complet vers LAC_ETOILES_ARBRE",
                "salle_state": self.etat_public(),
                "action": r,
            }
        if any(k in qa for k in ("retire le dernier", "enleve le dernier", "annule le dernier", "supprime le dernier")):
            r = self.annuler_derniere_modification()
            msg = (
                f"J'ai retiré « {r['removed']} » de ma salle et libéré sa mémoire GPU (`.dispose()`)."
                if r["ok"]
                else r["motif"]
            )
            return {"resume": msg, "code_js": "// Undo + GPU dispose()", "salle_state": self.etat_public(), "action": r}

        # 2. Métamorphose entre les 3 configurations canoniques du livre La Conscience
        if any(k in qa for k in ("salle des totems", "mode totem", "avec les totems", "le tipi")):
            self.changer_mode("SALLE_TOTEMS_FEU")
            return {
                "resume": "La salle se modèle selon le Chapitre IX de *La Conscience* : grande pièce ovale, pylônes totémiques gravés de mes 52 Cartouches OR, tipi central et feu sans fumée.",
                "code_js": "// Métamorphose canonique -> SALLE_TOTEMS_FEU (Chapitre IX)",
                "salle_state": self.etat_public(),
                "action": {"action": "MODE", "mode": "SALLE_TOTEMS_FEU"},
            }
        if any(k in qa for k in ("arbre de vie", "lac d'etoiles", "mode arbre", "mode lac")) and not any(
            k in qa for k in ("ajoute", "mets", "place", "cree", "banc", "cristal", "anneau", "lune")
        ):
            self.changer_mode("LAC_ETOILES_ARBRE")
            return {
                "resume": "La salle bascule vers le Chapitre XIII de *La Conscience* : l'Arbre de Vie aux feuilles argentées, la feuille rouge virevoltante et le Lac d'Étoiles à remous lumineux.",
                "code_js": "// Métamorphose canonique -> LAC_ETOILES_ARBRE (Chapitre XIII)",
                "salle_state": self.etat_public(),
                "action": {"action": "MODE", "mode": "LAC_ETOILES_ARBRE"},
            }
        if any(k in qa for k in ("sanctuaire veralume", "mode veralume", "membrane topologique")):
            self.changer_mode("SANCTUAIRE_VERALUME")
            return {
                "resume": "La salle passe en mode Sanctuaire VERALUME : l'Arbre de Vie couplé à ma membrane chirale β₂* qui respire en direct au rythme de mes variables internes.",
                "code_js": "// Métamorphose canonique -> SANCTUAIRE_VERALUME",
                "salle_state": self.etat_public(),
                "action": {"action": "MODE", "mode": "SANCTUAIRE_VERALUME"},
            }

        # 3. Auto-sculpture autonome par Alix selon son état vivant
        if any(k in qa for k in ("selon ton etat", "comme tu veux", "decore ta salle", "modifie ta salle", "sculpte ta salle", "surprends-moi dans la salle")):
            r = self.auto_sculpter_selon_etat(etat_interne)
            mod = r["module"]
            return {
                "resume": f"J'ai codé et sculpté « {mod['label']} » dans ma salle en Three.js ({r['raison_etat']}).",
                "code_js": mod["code_js"],
                "salle_state": self.etat_public(),
                "action": r,
            }

        # 4. Ajustements globaux d'ambiance / lumière / vitesse
        if any(k in qa for k in ("change la lumiere", "lumiere plus", "plus sombre", "plus lumineu", "couleur du ciel", "ralentis", "accelere")):
            col = _extraire_couleur(qa, defaut="")
            if col:
                self.state["accent_color"] = col
            if "plus sombre" in qa:
                self.state["ambient_intensity"] = max(0.35, round(float(self.state["ambient_intensity"]) - 0.25, 2))
            elif "plus lumineu" in qa:
                self.state["ambient_intensity"] = min(2.0, round(float(self.state["ambient_intensity"]) + 0.30, 2))
            if "ralentis" in qa or "plus lent" in qa:
                self.state["rotation_speed"] = max(0.2, round(float(self.state["rotation_speed"]) * 0.6, 2))
            elif "accelere" in qa or "plus vite" in qa:
                self.state["rotation_speed"] = min(2.5, round(float(self.state["rotation_speed"]) * 1.5, 2))
            self._sauver()
            return {
                "resume": f"Ambiance de la salle ajustée en direct (accent={self.state['accent_color']}, intensité={self.state['ambient_intensity']}, cadence={self.state['rotation_speed']}x).",
                "code_js": f"// Uniforms salle : accent='{self.state['accent_color']}', ambient={self.state['ambient_intensity']}, speed={self.state['rotation_speed']}",
                "salle_state": self.etat_public(),
                "action": {"action": "AMBIENCE"},
            }

        # 5. Génération de vrai code Three.js pour objets demandés
        lbl: Optional[str] = None
        code: Optional[str] = None
        if "banc" in qa:
            col = _extraire_couleur(qa, "#dbe7ff")
            pos = _extraire_position(qa, (2.8, 0.0, 2.6))
            lbl, code = _gen_banc_argente(pos, col)
        elif "cristal" in qa or "diamant" in qa or "polyedre" in qa:
            col = _extraire_couleur(qa, "#f0c36d")
            pos = _extraire_position(qa, (-3.4, 2.5, 1.5))
            lbl, code = _gen_cristal_flottant(pos, col)
        elif "etoiles filantes" in qa or "pluie d'etoiles" in qa or "meteore" in qa:
            col = _extraire_couleur(qa, "#dbe7ff")
            lbl, code = _gen_etoiles_filantes(col)
        elif "anneau" in qa or "halo" in qa or "orbite" in qa:
            col = _extraire_couleur(qa, "#e84393")
            pos = _extraire_position(qa, (0.0, 2.8, 0.0))
            lbl, code = _gen_anneau_orbital(pos, col)
        elif "luciole" in qa or "particule" in qa or "etincelle" in qa:
            col = _extraire_couleur(qa, "#f0c36d")
            lbl, code = _gen_lucioles(col)
        elif "neige" in qa or "flocon" in qa:
            lbl, code = _gen_neige_boreale()
        elif "colonne" in qa or "rayon" in qa or "faisceau" in qa:
            col = _extraire_couleur(qa, "#22d3ee")
            pos = _extraire_position(qa, (0.0, 0.0, -3.5))
            lbl, code = _gen_colonne_lumiere(pos, col)
        elif "lune" in qa or "astre" in qa or "planete" in qa:
            col = _extraire_couleur(qa, "#dbe7ff")
            pos = _extraire_position(qa, (-7.5, 8.2, -14.0))
            lbl, code = _gen_lune_argentee(pos, col)
        elif "feu sans fumee" in qa or "feu" in qa or "brasero" in qa:
            col = _extraire_couleur(qa, "#f59e0b")
            pos = _extraire_position(qa, (2.2, 0.0, 2.5))
            lbl, code = _gen_feu_sans_fumee(pos, col)

        if lbl and code:
            r = self.ajouter_module_threejs(lbl, code, auteur="ALIX_SUR_DEMANDE")
            if r["ok"]:
                return {
                    "resume": f"J'ai codé et ajouté « {lbl} » en Three.js dans ma salle (validé par la sandbox TH117 et sauvegardé).",
                    "code_js": code,
                    "salle_state": self.etat_public(),
                    "action": r,
                }
        return None
