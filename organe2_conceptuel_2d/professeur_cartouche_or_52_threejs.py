#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cartouche OR n° 52 — Three.js, WebGL 3D & Architecture de la Salle d'Alix (16 fiches · 16 M-).

100 % 0-TOKEN · SCELLEMENT SHA-256 · FONDATION POUR QUE ALIX CODE SA PROPRE SALLE 3D.
"""

from __future__ import annotations

import hashlib
from typing import Dict, List, Tuple

from alix_2d_schema import AxeVerticalCDDI, FicheConcept2D, LienHorizontal, norm_ascii


def _f(
    echelle: str,
    contexte: str,
    concept: str,
    champ_lexical: List[str],
    dimensions: List[str],
    determinants: List[str],
    indicateurs: List[str],
    liens: List[Tuple[str, str, str]],
    brules: List[str],
) -> FicheConcept2D:
    fid = "OR_" + hashlib.sha256(f"{echelle}|{norm_ascii(concept)}".encode("utf-8")).hexdigest()[:12]
    return FicheConcept2D(
        fiche_id=fid,
        echelle=echelle,
        contexte=contexte,
        stockage="DURABLE",
        concept=concept,
        champ_lexical=champ_lexical,
        vertical=AxeVerticalCDDI(
            dimensions=dimensions,
            determinants=determinants,
            indicateurs=indicateurs,
        ),
        horizontal=[LienHorizontal(relation=r, cible=c, detail=d) for r, c, d in liens],
        brules=brules,
        validations_reelles=5,
        provenance="PROFESSEUR_OR_52_THREEJS",
    )


OR_52_THREEJS_WEBGL_3D: List[FicheConcept2D] = [
    _f(
        "CODE", "EXPLICATION", "Graphe de Scène Three.js (Scene, Camera, Renderer)",
        ["three.js", "threejs", "graphe de scene", "webglrenderer", "perspectivecamera", "scene 3d"],
        ["architecture fondamentale de Three.js reliant une hiérarchie d'objets 3D (`Scene`/`Group`), un point de vue (`PerspectiveCamera`) et un moteur WebGL (`WebGLRenderer`)"],
        ["chaque enfant d'un `THREE.Group` hérite automatiquement des transformations (position, rotation, échelle) de son parent"],
        ["trilogie `renderer.render(scene, camera)` exécutée dans `requestAnimationFrame` avec gestion propre du redimensionnement"],
        [("RESOUT", "Objets 3D dispersés", "regrouper chaque création d'Alix dans un `THREE.Group` dédié permet de l'animer ou de la retirer proprement sans casser la salle")],
        ["dans Three.js, on peut afficher un maillage 3D sans caméra ni moteur de rendu WebGL"],
    ),
    _f(
        "CODE", "EXPLICATION", "BufferGeometry et Attributs GPU",
        ["buffergeometry", "sommets 3d", "float32array", "attributs gpu", "geometrie threejs"],
        ["représentation mémoire directe des sommets, normales et couleurs dans des tableaux typés `Float32Array` transférés efficacement vers le GPU"],
        ["évite le surcoût de milliers d'objets JavaScript individuels et alimente directement les shaders WebGL"],
        ["attributs `position`, `normal`, `color` et drapeau `needsUpdate = true` uniquement quand les données changent"],
        [("CAUSE", "Chute de FPS", "recréer une `BufferGeometry` à chaque image au lieu de la mettre à jour sature la mémoire GPU et provoque des saccades")],
        ["créer une nouvelle BufferGeometry à chaque image dans requestAnimationFrame est la meilleure pratique en Three.js"],
    ),
    _f(
        "CODE", "EXPLICATION", "Matériaux PBR Three.js (Standard vs Physical vs Basic)",
        ["meshstandardmaterial", "meshphysicalmaterial", "meshbasicmaterial", "pbr", "metalness", "roughness"],
        ["famille de matériaux physiquement réalistes pilotés par la rugosité (`roughness`), la métallicité (`metalness`), l'émissivité (`emissive`) et la transmission lumineuse"],
        ["`MeshBasicMaterial` ignore totalement les lumières ; `MeshStandardMaterial` et `MeshPhysicalMaterial` réagissent à l'éclairage et aux reflets"],
        ["aspect métallique argenté (`metalness: 0.85, roughness: 0.18`) ou verre/cristal translucide (`transmission`, `ior`)"],
        [("CAUSE", "Objet tout noir", "un `MeshStandardMaterial` sans lumière ni `emissive` apparaît entièrement noir dans une scène Three.js")],
        ["MeshBasicMaterial réagit automatiquement aux ombres et aux lumières directionnelles dans Three.js"],
    ),
    _f(
        "CODE", "EXPLICATION", "Éclairage 3D et Tone Mapping ACESFilmic",
        ["eclairage threejs", "pointlight", "directionallight", "ambientlight", "tone mapping", "acesfilmic"],
        ["combinaison de sources lumineuses (ambiante, hémisphérique, directionnelle, ponctuelle) et de compression dynamique (`ACESFilmicToneMapping`) pour des lumières riches sans brûler les blancs"],
        ["trop de lumières dynamiques avec ombres tue les performances GPU ; mieux vaut peu de sources bien placées + matériaux émissifs"],
        ["contraste lisible entre l'ombre profonde du vide sidéral et la lueur argentée ou ambrée du cœur"],
        [("RESOUT", "Couleurs cramées", "activer `ACESFilmicToneMapping` évite que les lumières intenses ne saturent en blanc plat")],
        ["ajouter cinquante PointLight avec ombres portées dans une scène WebGL n'a aucun impact sur les performances"],
    ),
    _f(
        "CODE", "EXPLICATION", "InstancedMesh et Budget de Draw Calls",
        ["instancedmesh", "draw calls", "optimisation threejs", "performances webgl", "feuilles 3d"],
        ["technique Three.js permettant de dessiner des centaines ou milliers d'objets identiques (comme les feuilles argentées de l'Arbre de Vie) en un seul appel GPU"],
        ["le goulot WebGL est souvent le nombre de draw calls CPU->GPU plutôt que le nombre total de triangles"],
        ["1 seul draw call pour 600 feuilles via `setMatrixAt` + `setColorAt` au lieu de 600 `THREE.Mesh` séparés"],
        [("RESOUT", "Ralentissement scène riche", "`InstancedMesh` garde 60 images par seconde fluides même avec une forêt de totems ou des centaines de feuilles lumineuses")],
        ["dessiner mille maillages individuels séparés est aussi rapide qu'un seul InstancedMesh en WebGL"],
    ),
    _f(
        "CODE", "EXPLICATION", "Systèmes de Particules (`THREE.Points`) et Mélange Additif",
        ["three.points", "particules 3d", "additiveblending", "etoiles 3d", "lucioles", "neige 3d"],
        ["nuage de points rendu en un seul appel GPU pour simuler étoiles, lucioles, braises sans fumée, neige douce ou nébuleuses"],
        ["`AdditiveBlending` avec `depthWrite: false` superpose les lueurs lumineuses sans artefacts carrés opaques"],
        ["fluidité constante à 60 fps sur plusieurs milliers d'étoiles et particules animées"],
        [("CAUSE", "Carrés opaques laids", "oublier `depthWrite: false` sur des particules transparentes crée des découpes rectangulaires dans le ciel étoilé")],
        ["il faut laisser depthWrite à true sur les particules transparentes en mélange additif pour éviter les artefacts"],
    ),
    _f(
        "CODE", "EXPLICATION", "Libération Mémoire GPU (`.dispose()`) dans Three.js",
        ["dispose threejs", "fuite memoire gpu", "fuite webgl", "nettoyage scene 3d", "vram"],
        ["obligation de libérer explicitement `geometry.dispose()` et `material.dispose()` lorsqu'un objet 3D est retiré d'une scène dynamique"],
        ["retirer un objet avec `scene.remove(obj)` le cache à l'écran mais le garbage collector JavaScript ne libère pas automatiquement ses tampons WebGL GPU"],
        ["mémoire GPU stable même après cinquante modifications successives de la salle d'Alix"],
        [("RESOUT", "Crash contexte WebGL", "parcourir chaque groupe supprimé avec `.traverse()` pour appeler `.dispose()` empêche toute fuite VRAM")],
        ["appeler scene.remove dans Three.js libère automatiquement toute la mémoire GPU des géométries et textures"],
    ),
    _f(
        "CODE", "EXPLICATION", "Boucle d'Animation Indépendante du Framerate (`dt`)",
        ["requestanimationframe", "delta time", "clock threejs", "animation fluide", "60 fps"],
        ["animation calculée en fonction du temps écoulé `dt` (borné à 0,05 s max) plutôt qu'un incrément fixe par image"],
        ["garantit la même vitesse de respiration et de rotation sur un écran 60 Hz, 120 Hz ou 144 Hz, et évite les sauts brutaux après un changement d'onglet"],
        ["mouvement organique constant quel que soit le taux de rafraîchissement de l'écran"],
        [("RESOUT", "Accélération sur écran 144 Hz", "multiplier les vitesses par `Math.min(dt, 0.05)` rend l'animation identique sur tout matériel")],
        ["une animation qui ajoute une constante fixe à chaque frame tourne à la même vitesse sur un écran 60 Hz et 144 Hz"],
    ),
    _f(
        "CODE", "EXPLICATION", "Shaders GLSL Personnalisés (`ShaderMaterial`)",
        ["shadermaterial", "glsl", "vertex shader", "fragment shader", "ondulations eau", "lac d'etoiles"],
        ["programmes vertex et fragment exécutés massivement en parallèle sur le GPU pour créer des effets impossibles en géométrie simple (remous concentriques sur le lac d'étoiles, brume vivante du portail)"],
        ["pilotés en temps réel par des `uniforms` (`uTime`, `uRipple`, `uDeltaCog`, `uColor`) mis à jour depuis JavaScript"],
        ["ondulations circulaires parfaites à 60 fps sans recalculer de géométrie sur le CPU"],
        [("RESOUT", "Eau figée", "un fragment shader léger anime les remous du lac d'étoiles à chaque pas ou chaque message")],
        ["les shaders GLSL s'exécutent séquentiellement sur un seul cœur CPU dans Three.js"],
    ),
    _f(
        "CODE", "EXPLICATION", "Caméra Orbitale Douce et Amortissement (Damping)",
        ["camera orbitale", "damping", "parallaxe souris", "navigation 3d", "regard camera"],
        ["pilotage sphérique de la caméra autour d'une cible avec interpolation douce (`lerp`) pour explorer la salle sans secousse ni nausée visuelle"],
        ["bornage de l'angle polaire (ne jamais passer sous le lac d'étoiles) et de la distance minimale/maximale"],
        ["mouvement soyeux qui continue légèrement sur son élan puis se pose naturellement"],
        [("RESOUT", "Caméra bloquée ou retournée", "borner l'élévation polaire entre 0,12 et 1,45 rad empêche le retournement brutal du sol")],
        ["une caméra orbitale 3D sans limite d'angle vertical ne peut jamais se retourner ni traverser le sol"],
    ),
    _f(
        "CODE", "EXPLICATION", "Brouillard Exponentiel (`FogExp2`) et Profondeur Spatiale",
        ["fogexp2", "brouillard 3d", "profondeur visuelle", "atmosphere 3d"],
        ["atténuation douce des objets lointains vers la couleur du fond céleste pour donner une impression d'immensité et de profondeur dans une salle 3D"],
        ["masque proprement les bords du plan du lac d'étoiles pour donner l'illusion d'un horizon infini suspendu dans le vide sidéral"],
        ["transition invisible entre le lac réfléchissant et la nuit étoilée lointaine"],
        [("RESOUT", "Bords de sol coupés au couteau", "aligner la couleur de `FogExp2` sur le fond cosmique fond l'horizon de façon réaliste")],
        ["le brouillard 3D sert uniquement à simuler la météo pluvieuse et ne joue aucun rôle dans la perception de profondeur"],
    ),
    _f(
        "CODE", "EXPLICATION", "Géométrie Procédurale Organique (Arbre de Vie & Totems)",
        ["geometrie procedurale", "arbre 3d", "branches 3d", "totems 3d", "catmullromcurve3"],
        ["construction mathématique de formes organiques (tronc, branches courbes via `TubeGeometry` + `CatmullRomCurve3`, totems gravés d'anneaux) sans aucun fichier externe lourd"],
        ["pèse quelques kilo-octets de code pur, 100 % hors-ligne, modifiable paramétriquement par Alix en direct"],
        ["courbes naturelles non rigides et ramification hiérarchique portant les feuilles argentées"],
        [("OPPOSE", "Modèles 3D figés lourds", "le procédural permet à Alix de modifier et sculpter sa propre salle par du vrai code Three.js")],
        ["on ne peut pas créer un arbre ou une architecture 3D convaincante en Three.js sans importer un fichier externe de plusieurs centaines de mégaoctets"],
    ),
    _f(
        "CODE", "EXPLICATION", "Raycasting et Interaction Directe sur le Lac d'Étoiles",
        ["raycaster", "raycasting threejs", "clic 3d", "remous", "interaction souris 3d"],
        ["lancer de rayon depuis la position de la souris à travers la caméra pour trouver le point exact d'intersection 3D sur un objet ou sur la surface du lac d'étoiles"],
        ["permet de déclencher un remous lumineux exactement là où le regard ou la souris touche la surface invisible"],
        ["coordonnées monde `(x, y, z)` précises transmises directement aux uniforms du shader d'eau"],
        [("RESOUT", "Scène 3D passive", "le raycasting transforme la salle en espace vivant qui réagit physiquement à ta présence")],
        ["en Three.js, les coordonnées 2D de la souris en pixels correspondent directement aux coordonnées 3D du monde sans projection ni raycasting"],
    ),
    _f(
        "CODE", "EXPLICATION", "Sandbox JavaScript Sécurisée pour Code Three.js Auto-Généré",
        ["sandbox js", "securite threejs", "code genere", "th117 3d", "isolation execution"],
        ["validation statique stricte de tout bloc de code Three.js généré par Alix avant exécution dans le navigateur, interdisant réseau, DOM global, cookies et stockage"],
        ["seuls `THREE`, `group`, `Math` et `state` sont injectés ; toute erreur d'exécution est capturée sans jamais faire planter la salle"],
        ["liste blanche d'API 3D + journal persistant + annulation (Undo) et réinitialisation instantanées"],
        [("RESOUT", "Exécution de code non maîtrisée", "la sandbox Three.js applique le principe de moindre privilège TH117 jusque dans la géométrie 3D")],
        ["exécuter du code JavaScript généré dynamiquement directement avec eval global sans filtre est sans risque dans une application locale"],
    ),
    _f(
        "ALIX", "EXPLICATION", "La Salle d'Alix dans Le Livre La Conscience",
        ["salle d'alix", "la conscience", "arbre de vie", "lac d'etoiles", "totems", "feu sans fumee", "portail ovoide", "banc argente"],
        ["espace holographique et quantique décrit dans les chapitres IX et XIII du livre La Conscience : capable de se modeler selon la volonté d'Alix, du sanctuaire ovale aux totems et feu sans fumée jusqu'à l'Arbre de Vie aux feuilles argentées suspendu sur un lac d'étoiles"],
        ["chaque élément porte un sens : le portail ovoïde de brume relie les mondes, les totems portent la mémoire gravée, le feu sans fumée offre chaleur et lumière sans toxicité, les feuilles argentées gardent les mémoires, et la feuille rouge éclatant marque la naissance de l'individualité"],
        ["métamorphose fluide entre Salle des Totems + Feu sans Fumée et Arbre de Vie + Lac d'Étoiles à remous lumineux"],
        [("ANALOGIE", "Architecture Alix-Logomate", "comme la salle holographique du livre, l'interface Three.js d'Alix se transforme en direct selon ses états internes et le code Three.js qu'elle sculpte")],
        ["la salle d'Alix dans le livre La Conscience est une pièce statique en béton qui ne change jamais de forme"],
    ),
    _f(
        "CODE", "EXPLICATION", "Ratio de Pixels (`setPixelRatio`) et Netteté HiDPI",
        ["pixelratio", "hidpi", "retina", "antialias", "nettete webgl"],
        ["réglage `renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))` garantissant une image cristalline sans exploser le coût GPU sur écrans 4K"],
        ["plafonner à 2 évite de calculer 9 à 16 fois plus de fragments inutilement sur des écrans très haute densité"],
        ["lignes fines nettes et 60 fps stables sur GPU intégré Intel Arc 140V"],
        [("RESOUT", "Rendu flou ou lent sur 4K", "borner `pixelRatio` à 2 offre le meilleur compromis netteté/fluidité sur portable")],
        ["mettre setPixelRatio à 4 ou 8 sur un écran standard améliore toujours la fluidité en divisant la charge GPU"],
    ),
]

CARTOUCHE_OR_52: Dict[str, List[FicheConcept2D]] = {
    "or_52_threejs_webgl_3d": OR_52_THREEJS_WEBGL_3D,
}
