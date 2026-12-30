// La Salle d'Alix — Moteur Three.js 100 % Hors-Ligne (fidèle au livre *La Conscience*)
// 3 configurations canoniques + Sandbox dynamique pour code Three.js généré par Alix.

import * as THREE from './vendor/three.module.min.js';

const MAX_RIPPLES = 8;

const LAKE_VERT = `
  varying vec3 vWorldPos;
  varying vec2 vUv;
  void main() {
    vUv = uv;
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorldPos = wp.xyz;
    gl_Position = projectionMatrix * viewMatrix * wp;
  }
`;

const LAKE_FRAG = `
  uniform float uTime;
  uniform vec4 uRipples[${MAX_RIPPLES}]; // (x, z, startTime, hueFlag: 0=silver, 1=gold, 2=crimson, 3=magenta)
  uniform vec3 uAccent;
  varying vec3 vWorldPos;
  varying vec2 vUv;

  float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
  }

  void main() {
    vec2 p = vWorldPos.xz;
    float distCenter = length(p);
    float edgeFade = smoothstep(23.0, 6.5, distCenter);

    // Reflets stellaires subtils sur la surface invisible du Lac d'Étoiles
    vec2 grid = floor(p * 3.2);
    vec2 f = fract(p * 3.2) - 0.5;
    float h = hash(grid);
    float star = 0.0;
    if (h > 0.90) {
      float dStar = length(f);
      float twinkle = 0.55 + 0.45 * sin(uTime * (1.8 + h * 4.0) + h * 40.0);
      star = smoothstep(0.18, 0.0, dStar) * twinkle * 0.55;
    }

    // Aura centrale douce sous l'Arbre de Vie
    float coreGlow = exp(-distCenter * 0.24) * 0.22;

    // Anneaux lumineux concentriques (remous dans le Lac d'Étoiles — Chapitre XIII)
    vec3 rippleCol = vec3(0.0);
    float rippleAlpha = 0.0;
    for (int i = 0; i < ${MAX_RIPPLES}; i++) {
      vec4 rp = uRipples[i];
      if (rp.z > -900.0) {
        float age = uTime - rp.z;
        if (age >= 0.0 && age < 6.5) {
          float d = length(p - rp.xy);
          float radius = age * 2.35;
          float wave = exp(-pow((d - radius) * 3.2, 2.0));
          float wave2 = exp(-pow((d - max(0.0, radius - 0.72)) * 4.2, 2.0)) * 0.45;
          float fade = exp(-age * 0.55);
          float intensity = (wave + wave2) * fade;

          vec3 col = vec3(0.86, 0.91, 1.0); // argent
          if (rp.w > 2.5) col = vec3(0.91, 0.26, 0.58);      // magenta tension
          else if (rp.w > 1.5) col = vec3(0.95, 0.22, 0.28); // feuille rouge
          else if (rp.w > 0.5) col = vec3(0.94, 0.76, 0.43); // or message

          rippleCol += col * intensity * 1.15;
          rippleAlpha += intensity * 0.78;
        }
      }
    }

    // Fine grille concentrique imperceptible qui donne le vertige du sol invisible
    float ringLines = smoothstep(0.96, 1.0, abs(sin(distCenter * 1.4 - uTime * 0.25))) * 0.05;

    vec3 baseCol = uAccent * (coreGlow + ringLines) + vec3(0.82, 0.89, 1.0) * star + rippleCol;
    float alpha = clamp((coreGlow * 0.7 + star * 0.85 + ringLines + rippleAlpha) * edgeFade, 0.0, 0.92);
    gl_FragColor = vec4(baseCol, alpha);
  }
`;

const PORTAL_VERT = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const PORTAL_FRAG = `
  uniform float uTime;
  uniform vec3 uColor;
  varying vec2 vUv;

  float n2(vec2 p) {
    return sin(p.x) * cos(p.y);
  }

  void main() {
    vec2 p = (vUv - 0.5) * 2.0;
    float r = length(p);
    if (r > 1.0) discard;
    float angle = atan(p.y, p.x);
    float swirl = n2(p * 3.8 + vec2(uTime * 0.45, -uTime * 0.32))
                + 0.5 * n2(p * 7.2 - vec2(uTime * 0.6, uTime * 0.4) + sin(angle * 3.0));
    float mist = 0.42 + 0.35 * swirl + 0.28 * (1.0 - r);
    float rim = smoothstep(0.68, 0.98, r) * 0.85;
    vec3 col = mix(vec3(0.55, 0.68, 0.95), uColor, 0.55) * mist + vec3(0.95, 0.98, 1.0) * rim;
    float alpha = smoothstep(1.0, 0.84, r) * clamp(0.45 + 0.42 * mist + rim, 0.0, 0.92);
    gl_FragColor = vec4(col, alpha);
  }
`;

function disposeHierarchy(obj) {
  obj.traverse((child) => {
    if (child.geometry) {
      child.geometry.dispose();
    }
    if (child.material) {
      const mats = Array.isArray(child.material) ? child.material : [child.material];
      for (const m of mats) {
        if (m && typeof m.dispose === 'function') m.dispose();
      }
    }
  });
}

export class SalleAlix3D {
  constructor(canvas) {
    this.canvas = canvas;
    this.clock = new THREE.Clock();
    this.elapsed = 0;
    this.mode = 'LAC_ETOILES_ARBRE';
    this.salleConfig = {
      mode: 'LAC_ETOILES_ARBRE',
      accent_color: '#dbe7ff',
      ambient_intensity: 1.0,
      rotation_speed: 1.0,
      modifications: [],
    };
    this.alixState = {
      delta_cog: 0.18,
      phi: 0.78,
      beta2_vide: 0.35,
      w_vol: 0.45,
      chi: 0.38,
      curiosite_K: 0.48,
      vigilance_critique: 0.28,
      humour_L: 0.35,
      phase_respiratoire: 'INSPIRATION',
    };

    // Renderer WebGL local 60 fps
    this.renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color('#04060f');
    this.scene.fog = new THREE.FogExp2('#04060f', 0.018);

    this.camera = new THREE.PerspectiveCamera(48, window.innerWidth / window.innerHeight, 0.1, 180);

    // Contrôle orbital fluide sans dépendance externe
    this.orbit = {
      theta: 0.34,
      phi: 1.24,
      radius: 15.8,
      targetTheta: 0.34,
      targetPhi: 1.24,
      targetRadius: 15.8,
      target: new THREE.Vector3(-0.3, 2.8, -1.2),
      dragging: false,
      lastX: 0,
      lastY: 0,
      autoRotate: true,
      movedDist: 0,
    };

    // Lumières de base
    this.ambientLight = new THREE.AmbientLight('#8aa4d6', 0.65);
    this.scene.add(this.ambientLight);
    this.hemiLight = new THREE.HemisphereLight('#dbe7ff', '#101528', 0.7);
    this.scene.add(this.hemiLight);
    this.keyLight = new THREE.PointLight('#dbe7ff', 2.8, 36);
    this.keyLight.position.set(4.5, 9.5, 5.5);
    this.scene.add(this.keyLight);
    this.rimLight = new THREE.PointLight('#818cf8', 1.8, 32);
    this.rimLight.position.set(-6.5, 5.0, -7.0);
    this.scene.add(this.rimLight);

    // Remous sur le Lac d'Étoiles
    this.ripples = Array.from({ length: MAX_RIPPLES }, () => new THREE.Vector4(0, 0, -999, 0));
    this.rippleIdx = 0;

    // Groupes principaux
    this.starfieldGroup = new THREE.Group();
    this.portalGroup = new THREE.Group();
    this.treeGroup = new THREE.Group();
    this.lakeGroup = new THREE.Group();
    this.totemsGroup = new THREE.Group();
    this.membraneGroup = new THREE.Group();
    this.customRoot = new THREE.Group();
    this.customAnimators = [];
    this.activeModSignature = '';

    this.scene.add(
      this.starfieldGroup,
      this.portalGroup,
      this.lakeGroup,
      this.treeGroup,
      this.totemsGroup,
      this.membraneGroup,
      this.customRoot
    );

    this._buildStarfield();
    this._buildOvoidPortal();
    this._buildStarLake();
    this._buildTreeOfLife();
    this._buildTotemsAndFire();
    this._buildVeralumeMembrane();

    this.setMode('LAC_ETOILES_ARBRE');
    this._bindEvents();
    this._animate();
  }

  // ---------------------------------------------------------------------------
  // 1. VIDE SIDÉRAL ÉTOILÉ (Chapitre XIII & XVI)
  // ---------------------------------------------------------------------------
  _buildStarfield() {
    const N = 2200;
    const pos = new Float32Array(N * 3);
    const cols = new Float32Array(N * 3);
    const palette = [
      new THREE.Color('#ffffff'),
      new THREE.Color('#dbe7ff'),
      new THREE.Color('#a5b4fc'),
      new THREE.Color('#fde68a'),
    ];
    for (let i = 0; i < N; i++) {
      const r = 28 + Math.random() * 68;
      const u = Math.random();
      const v = Math.random();
      const theta = 2 * Math.PI * u;
      const phi = Math.acos(2 * v - 1);
      pos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
      pos[i * 3 + 1] = r * Math.cos(phi);
      pos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
      const c = palette[i % palette.length];
      cols[i * 3] = c.r;
      cols[i * 3 + 1] = c.g;
      cols[i * 3 + 2] = c.b;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    const mat = new THREE.PointsMaterial({
      size: 0.24,
      vertexColors: true,
      transparent: true,
      opacity: 0.9,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    this.stars = new THREE.Points(geo, mat);
    this.starfieldGroup.add(this.stars);
  }

  // ---------------------------------------------------------------------------
  // 2. PORTAIL OVOÏDE DE 3 M À BRUME ARGENTÉE (Chapitre IX & XIII)
  // ---------------------------------------------------------------------------
  _buildOvoidPortal() {
    this.portalUniforms = {
      uTime: { value: 0 },
      uColor: { value: new THREE.Color('#dbe7ff') },
    };

    const frame = new THREE.Mesh(
      new THREE.TorusGeometry(1.55, 0.065, 20, 96),
      new THREE.MeshPhysicalMaterial({
        color: '#dbe7ff',
        emissive: '#94b8ff',
        emissiveIntensity: 0.7,
        metalness: 0.85,
        roughness: 0.18,
      })
    );
    frame.scale.set(0.72, 1.16, 1.0);
    this.portalGroup.add(frame);

    const halo = new THREE.Mesh(
      new THREE.TorusGeometry(1.55, 0.18, 12, 72),
      new THREE.MeshBasicMaterial({
        color: '#dbe7ff',
        transparent: true,
        opacity: 0.14,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      })
    );
    halo.scale.set(0.72, 1.16, 1.0);
    this.portalGroup.add(halo);

    const mistPlane = new THREE.Mesh(
      new THREE.CircleGeometry(1.52, 64),
      new THREE.ShaderMaterial({
        vertexShader: PORTAL_VERT,
        fragmentShader: PORTAL_FRAG,
        uniforms: this.portalUniforms,
        transparent: true,
        side: THREE.DoubleSide,
        depthWrite: false,
      })
    );
    mistPlane.scale.set(0.72, 1.16, 1.0);
    this.portalGroup.add(mistPlane);

    const portalLight = new THREE.PointLight('#dbe7ff', 1.8, 12);
    portalLight.position.set(0, 0.2, 0.9);
    this.portalGroup.add(portalLight);

    this.portalGroup.position.set(0, 1.92, -8.8);
  }

  // ---------------------------------------------------------------------------
  // 3. LAC D'ÉTOILES INVISIBLE À REMOUS LUMINEUX (Chapitre XIII)
  // ---------------------------------------------------------------------------
  _buildStarLake() {
    this.lakeUniforms = {
      uTime: { value: 0 },
      uRipples: { value: this.ripples },
      uAccent: { value: new THREE.Color('#dbe7ff') },
    };
    const lakeGeo = new THREE.CircleGeometry(24, 96);
    lakeGeo.rotateX(-Math.PI / 2);
    const lakeMat = new THREE.ShaderMaterial({
      vertexShader: LAKE_VERT,
      fragmentShader: LAKE_FRAG,
      uniforms: this.lakeUniforms,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    this.lakeMesh = new THREE.Mesh(lakeGeo, lakeMat);
    this.lakeMesh.position.y = 0.01;
    this.lakeGroup.add(this.lakeMesh);
  }

  spawnRipple(x = 0, z = 0, hueFlag = 0) {
    this.ripples[this.rippleIdx].set(x, z, this.elapsed, hueFlag);
    this.rippleIdx = (this.rippleIdx + 1) % MAX_RIPPLES;
  }

  // ---------------------------------------------------------------------------
  // 4. L'ARBRE DE VIE AUX FEUILLES ARGENTÉES + FEUILLE ROUGE (Ch. XIII & XVI)
  // ---------------------------------------------------------------------------
  _buildTreeOfLife() {
    const barkMat = new THREE.MeshPhysicalMaterial({
      color: '#2c3652',
      emissive: '#334a7a',
      emissiveIntensity: 0.24,
      metalness: 0.52,
      roughness: 0.42,
      clearcoat: 0.35,
    });

    // Tronc principal légèrement sinueux
    const trunkCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0.08, 1.3, 0.04),
      new THREE.Vector3(-0.06, 2.7, -0.05),
      new THREE.Vector3(0.02, 4.1, 0.0),
    ]);
    this.treeGroup.add(new THREE.Mesh(new THREE.TubeGeometry(trunkCurve, 28, 0.34, 14, false), barkMat));

    // Socle de racines argentées effleurant le Lac d'Étoiles
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2 + 0.2;
      const rootCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(Math.cos(a) * 0.2, 0.72, Math.sin(a) * 0.2),
        new THREE.Vector3(Math.cos(a) * 0.85, 0.18, Math.sin(a) * 0.85),
        new THREE.Vector3(Math.cos(a) * 1.95, 0.02, Math.sin(a) * 1.95),
      ]);
      this.treeGroup.add(new THREE.Mesh(new THREE.TubeGeometry(rootCurve, 14, 0.085, 8, false), barkMat));
    }

    // Branches primaires & secondaires
    const branchTips = [];
    const nMain = 7;
    for (let i = 0; i < nMain; i++) {
      const a = (i / nMain) * Math.PI * 2 + (i % 2) * 0.18;
      const hStart = 3.1 + (i % 3) * 0.32;
      const rMid = 1.35 + (i % 2) * 0.4;
      const rEnd = 2.65 + (i % 3) * 0.45;
      const yEnd = 5.45 + (i % 3) * 0.55;
      const mid = new THREE.Vector3(Math.cos(a) * rMid, hStart + 1.15, Math.sin(a) * rMid);
      const tip = new THREE.Vector3(Math.cos(a) * rEnd, yEnd, Math.sin(a) * rEnd);
      const bCurve = new THREE.CatmullRomCurve3([new THREE.Vector3(0, hStart, 0), mid, tip]);
      this.treeGroup.add(new THREE.Mesh(new THREE.TubeGeometry(bCurve, 18, 0.12, 10, false), barkMat));
      branchTips.push(mid, tip);

      // 2 sous-branches par branche principale
      for (const side of [-0.52, 0.52]) {
        const subTip = new THREE.Vector3(
          tip.x + Math.cos(a + side) * 1.25,
          tip.y + 0.55 + (side > 0 ? 0.35 : -0.15),
          tip.z + Math.sin(a + side) * 1.25
        );
        const sCurve = new THREE.CatmullRomCurve3([
          mid.clone().lerp(tip, 0.55),
          mid.clone().lerp(subTip, 0.55).add(new THREE.Vector3(0, 0.35, 0)),
          subTip,
        ]);
        this.treeGroup.add(new THREE.Mesh(new THREE.TubeGeometry(sCurve, 12, 0.055, 7, false), barkMat));
        branchTips.push(subTip);
      }
    }

    // 560 Feuilles Argentées vivantes (InstancedMesh = 1 seul draw call GPU !)
    const leafShape = new THREE.Shape();
    leafShape.moveTo(0, -0.14);
    leafShape.quadraticCurveTo(0.085, 0, 0, 0.16);
    leafShape.quadraticCurveTo(-0.085, 0, 0, -0.14);
    const leafGeo = new THREE.ShapeGeometry(leafShape, 5);
    this.silverLeafMat = new THREE.MeshPhysicalMaterial({
      color: '#e6efff',
      emissive: '#89a8f0',
      emissiveIntensity: 0.42,
      metalness: 0.82,
      roughness: 0.2,
      side: THREE.DoubleSide,
    });

    const N_LEAVES = 560;
    this.leavesInstanced = new THREE.InstancedMesh(leafGeo, this.silverLeafMat, N_LEAVES);
    this.leafMeta = [];
    const dummy = new THREE.Object3D();
    for (let i = 0; i < N_LEAVES; i++) {
      const anchor = branchTips[i % branchTips.length];
      const rad = 0.25 + Math.random() * 1.35;
      const th = Math.random() * Math.PI * 2;
      const ph = (Math.random() - 0.35) * Math.PI * 0.7;
      const x = anchor.x + Math.cos(th) * Math.cos(ph) * rad;
      const y = Math.max(3.6, anchor.y + Math.sin(ph) * rad * 0.85);
      const z = anchor.z + Math.sin(th) * Math.cos(ph) * rad;
      const rx = Math.random() * Math.PI;
      const ry = Math.random() * Math.PI;
      const rz = Math.random() * Math.PI;
      const sc = 0.75 + Math.random() * 0.9;
      this.leafMeta.push({ x, y, z, rx, ry, rz, sc, phase: Math.random() * 6.28 });
      dummy.position.set(x, y, z);
      dummy.rotation.set(rx, ry, rz);
      dummy.scale.setScalar(sc);
      dummy.updateMatrix();
      this.leavesInstanced.setMatrixAt(i, dummy.matrix);
    }
    this.leavesInstanced.instanceMatrix.needsUpdate = true;
    this.treeGroup.add(this.leavesInstanced);
    this._leafDummy = dummy;

    // La Feuille Rouge Éclatant qui se détache et virevolte vers le Lac (Chapitre XIII)
    const redMat = new THREE.MeshStandardMaterial({
      color: '#ef233c',
      emissive: '#ff1e42',
      emissiveIntensity: 1.35,
      roughness: 0.25,
      metalness: 0.2,
      side: THREE.DoubleSide,
    });
    this.crimsonLeaf = new THREE.Mesh(leafGeo, redMat);
    this.crimsonLeaf.scale.setScalar(2.35);
    this.crimsonLeafLight = new THREE.PointLight('#ff2e4c', 1.4, 5.5);
    this.crimsonLeaf.add(this.crimsonLeafLight);
    this.treeGroup.add(this.crimsonLeaf);
    this.crimsonCycle = 0;

    // Lumière douce au cœur de la couronne
    this.treeGlow = new THREE.PointLight('#dbe7ff', 2.4, 16);
    this.treeGlow.position.set(0, 5.2, 0);
    this.treeGroup.add(this.treeGlow);

    this.treeGroup.position.set(0, 0, -0.6);
  }

  // ---------------------------------------------------------------------------
  // 5. GRANDE SALLE OVALE DES TOTEMS, TIPI & FEU SANS FUMÉE (Chapitre IX)
  // ---------------------------------------------------------------------------
  _buildTotemsAndFire() {
    // Sol ovale lumineux
    const ovalFloor = new THREE.Mesh(
      new THREE.RingGeometry(0.1, 11.4, 64),
      new THREE.MeshStandardMaterial({
        color: '#111624',
        roughness: 0.72,
        metalness: 0.22,
        transparent: true,
        opacity: 0.85,
      })
    );
    ovalFloor.rotation.x = -Math.PI / 2;
    ovalFloor.scale.set(1.0, 0.78, 1.0);
    ovalFloor.position.y = 0.02;
    this.totemsGroup.add(ovalFloor);

    // Anneau doré au sol de la pièce ovale
    const ovalRim = new THREE.Mesh(
      new THREE.TorusGeometry(11.2, 0.05, 12, 96),
      new THREE.MeshBasicMaterial({ color: '#f0c36d', transparent: true, opacity: 0.45 })
    );
    ovalRim.rotation.x = Math.PI / 2;
    ovalRim.scale.set(1.0, 0.78, 1.0);
    ovalRim.position.y = 0.05;
    this.totemsGroup.add(ovalRim);

    // 18 Pylônes de bois totémiques gravés (Cartouches OR)
    const woodMat = new THREE.MeshStandardMaterial({
      color: '#4a3525',
      roughness: 0.78,
      metalness: 0.14,
    });
    const glyphMat = new THREE.MeshStandardMaterial({
      color: '#f0c36d',
      emissive: '#f0c36d',
      emissiveIntensity: 0.95,
      roughness: 0.3,
    });
    this.totemRings = [];
    const N_TOTEMS = 18;
    for (let i = 0; i < N_TOTEMS; i++) {
      const a = (i / N_TOTEMS) * Math.PI * 2;
      // Laisser un passage devant le portail ovoïde au fond (a ≈ -PI/2)
      if (Math.abs(Math.sin(a) + 1) < 0.08 && Math.abs(Math.cos(a)) < 0.35) continue;
      const x = Math.cos(a) * 9.8;
      const z = Math.sin(a) * 7.6;
      const pillar = new THREE.Group();
      const body = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.34, 8.6, 10), woodMat);
      body.position.y = 4.3;
      pillar.add(body);

      // 3 anneaux gravés lumineux par pylône
      for (const gy of [1.6, 3.9, 6.2]) {
        const ring = new THREE.Mesh(new THREE.TorusGeometry(0.32, 0.028, 8, 20), glyphMat);
        ring.rotation.x = Math.PI / 2;
        ring.position.y = gy;
        pillar.add(ring);
        this.totemRings.push(ring);
      }
      pillar.position.set(x, 0, z);
      this.totemsGroup.add(pillar);
    }

    // Tipi central de lumière solide
    const tipiGroup = new THREE.Group();
    const poleMat = new THREE.MeshStandardMaterial({ color: '#8f6b47', roughness: 0.65 });
    for (let i = 0; i < 8; i++) {
      const a = (i / 8) * Math.PI * 2;
      const base = new THREE.Vector3(Math.cos(a) * 2.45, 0, Math.sin(a) * 2.45);
      const apex = new THREE.Vector3(-Math.cos(a) * 0.32, 4.95, -Math.sin(a) * 0.32);
      const pCurve = new THREE.LineCurve3(base, apex);
      tipiGroup.add(new THREE.Mesh(new THREE.TubeGeometry(pCurve, 4, 0.042, 6, false), poleMat));
    }
    // Voile lumineux ouvert sur l'avant (thetaLength < 2*PI)
    const tipiCanvas = new THREE.Mesh(
      new THREE.ConeGeometry(2.35, 4.25, 24, 1, true, 0.45, Math.PI * 1.72),
      new THREE.MeshPhysicalMaterial({
        color: '#f7e5c6',
        emissive: '#f59e0b',
        emissiveIntensity: 0.16,
        roughness: 0.6,
        transparent: true,
        opacity: 0.34,
        side: THREE.DoubleSide,
      })
    );
    tipiCanvas.position.y = 2.15;
    tipiGroup.add(tipiCanvas);
    this.totemsGroup.add(tipiGroup);

    // Le Feu sans Fumée au centre du tipi (chaleur et lumière pures — 0 fumée)
    const stoneRing = new THREE.Mesh(
      new THREE.TorusGeometry(0.75, 0.11, 10, 28),
      new THREE.MeshStandardMaterial({ color: '#58483c', roughness: 0.85 })
    );
    stoneRing.rotation.x = Math.PI / 2;
    stoneRing.position.y = 0.09;
    this.totemsGroup.add(stoneRing);

    this.fireFlames = [];
    for (let i = 0; i < 12; i++) {
      const h = 0.85 + (i % 4) * 0.38;
      const f = new THREE.Mesh(
        new THREE.ConeGeometry(0.18 + (i % 2) * 0.09, h, 7),
        new THREE.MeshBasicMaterial({
          color: i % 3 === 0 ? '#fffbeb' : i % 2 === 0 ? '#f59e0b' : '#fb923c',
          transparent: true,
          opacity: 0.78,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      const a = (i / 12) * Math.PI * 2;
      const r = i < 2 ? 0.05 : 0.28;
      f.position.set(Math.cos(a) * r, h * 0.5 + 0.08, Math.sin(a) * r);
      f.userData = { baseY: f.position.y, phase: i * 0.85 };
      this.totemsGroup.add(f);
      this.fireFlames.push(f);
    }

    this.fireLight = new THREE.PointLight('#fb923c', 4.2, 18);
    this.fireLight.position.set(0, 1.35, 0);
    this.totemsGroup.add(this.fireLight);
  }

  // ---------------------------------------------------------------------------
  // 6. MEMBRANE TOPOLOGIQUE CHIRALE VERALUME β₂*
  // ---------------------------------------------------------------------------
  _buildVeralumeMembrane() {
    this.membraneOuter = new THREE.Mesh(
      new THREE.IcosahedronGeometry(4.9, 2),
      new THREE.MeshBasicMaterial({
        color: '#818cf8',
        wireframe: true,
        transparent: true,
        opacity: 0.16,
        blending: THREE.AdditiveBlending,
      })
    );
    this.membraneOuter.position.set(0, 3.6, -0.6);
    this.membraneGroup.add(this.membraneOuter);

    this.chiralKnot = new THREE.Mesh(
      new THREE.TorusKnotGeometry(3.4, 0.045, 160, 12, 2, 3),
      new THREE.MeshStandardMaterial({
        color: '#f0c36d',
        emissive: '#f0c36d',
        emissiveIntensity: 0.9,
        metalness: 0.65,
        roughness: 0.2,
      })
    );
    this.chiralKnot.position.set(0, 3.5, -0.6);
    this.membraneGroup.add(this.chiralKnot);
  }

  // ---------------------------------------------------------------------------
  // CHANGEMENT DE MODE, MISE À JOUR DES ÉTATS & EXÉCUTION CODE THREE.JS SANDBOX
  // ---------------------------------------------------------------------------
  setMode(mode) {
    this.mode = mode;
    this.treeGroup.visible = mode === 'LAC_ETOILES_ARBRE' || mode === 'SANCTUAIRE_VERALUME';
    this.lakeGroup.visible = mode === 'LAC_ETOILES_ARBRE' || mode === 'SANCTUAIRE_VERALUME';
    this.totemsGroup.visible = mode === 'SALLE_TOTEMS_FEU';
    this.membraneGroup.visible = mode === 'SANCTUAIRE_VERALUME';
    this.spawnRipple(0, -0.6, 1);
  }

  updateAlixState(etat) {
    if (!etat || typeof etat !== 'object') return;
    Object.assign(this.alixState, etat);
  }

  applySalleState(salleState) {
    if (!salleState || typeof salleState !== 'object') return;
    this.salleConfig = salleState;
    if (salleState.mode && salleState.mode !== this.mode) {
      this.setMode(salleState.mode);
    }
    const accent = salleState.accent_color || '#dbe7ff';
    try {
      this.lakeUniforms.uAccent.value.set(accent);
      this.portalUniforms.uColor.value.set(accent);
      this.keyLight.color.set(accent);
    } catch (_) {}
    const amb = Number(salleState.ambient_intensity ?? 1.0);
    this.ambientLight.intensity = 0.65 * amb;
    this.keyLight.intensity = 2.8 * amb;

    const mods = Array.isArray(salleState.modifications) ? salleState.modifications : [];
    const sig = mods.map((m) => `${m.mid}:${m.code_js.length}`).join('|');
    if (sig !== this.activeModSignature) {
      this.activeModSignature = sig;
      this.applyCustomModules(mods);
    }
  }

  applyCustomModules(mods) {
    // Nettoyage propre GPU de tous les anciens modules
    while (this.customRoot.children.length > 0) {
      const child = this.customRoot.children[0];
      disposeHierarchy(child);
      this.customRoot.remove(child);
    }
    this.customAnimators = [];

    for (const mod of mods) {
      const subGroup = new THREE.Group();
      subGroup.name = mod.mid || mod.label || 'custom_mod';
      try {
        // Double verrou sandbox côté client : ombrage explicite de window/document/fetch/eval
        const runner = new Function(
          'THREE', 'group', 'Math', 'state',
          'window', 'document', 'fetch', 'XMLHttpRequest', 'WebSocket', 'localStorage', 'sessionStorage',
          `"use strict";\n${mod.code_js}`
        );
        const animFn = runner(
          THREE, subGroup, Math, this.alixState,
          undefined, undefined, undefined, undefined, undefined, undefined, undefined
        );
        this.customRoot.add(subGroup);
        if (typeof animFn === 'function') {
          this.customAnimators.push({ mid: mod.mid, fn: animFn });
        }
      } catch (err) {
        console.warn('[SalleAlix3D] Erreur sandbox module', mod.label, err);
        disposeHierarchy(subGroup);
      }
    }
    this.spawnRipple(0, 0, 1);
  }

  // ---------------------------------------------------------------------------
  // INTERACTIONS SOURIS / RAYCAST SUR LE LAC D'ÉTOILES
  // ---------------------------------------------------------------------------
  _bindEvents() {
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    const floorPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);

    this.canvas.addEventListener('pointerdown', (e) => {
      this.orbit.dragging = true;
      this.orbit.autoRotate = false;
      this.orbit.lastX = e.clientX;
      this.orbit.lastY = e.clientY;
      this.orbit.movedDist = 0;
    });

    window.addEventListener('pointermove', (e) => {
      if (!this.orbit.dragging) return;
      const dx = e.clientX - this.orbit.lastX;
      const dy = e.clientY - this.orbit.lastY;
      this.orbit.movedDist += Math.hypot(dx, dy);
      this.orbit.lastX = e.clientX;
      this.orbit.lastY = e.clientY;
      this.orbit.targetTheta -= dx * 0.0055;
      this.orbit.targetPhi = Math.max(0.28, Math.min(1.48, this.orbit.targetPhi - dy * 0.0045));
    });

    window.addEventListener('pointerup', (e) => {
      if (this.orbit.dragging && this.orbit.movedDist < 6) {
        // Clic propre sur le Lac d'Étoiles -> crée un remous lumineux à l'endroit cliqué !
        const rect = this.canvas.getBoundingClientRect();
        pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
        pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
        raycaster.setFromCamera(pointer, this.camera);
        const hit = new THREE.Vector3();
        if (raycaster.ray.intersectPlane(floorPlane, hit)) {
          if (hit.length() < 20) {
            this.spawnRipple(hit.x, hit.z, 0);
          }
        }
      }
      this.orbit.dragging = false;
    });

    this.canvas.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        this.orbit.targetRadius = Math.max(5.5, Math.min(26.0, this.orbit.targetRadius + e.deltaY * 0.008));
      },
      { passive: false }
    );

    window.addEventListener('resize', () => {
      this.camera.aspect = window.innerWidth / window.innerHeight;
      this.camera.updateProjectionMatrix();
      this.renderer.setSize(window.innerWidth, window.innerHeight);
    });
  }

  // ---------------------------------------------------------------------------
  // BOUCLE D'ANIMATION 60 FPS COUPÉE AUX ÉTATS VIVANTS VERALUME
  // ---------------------------------------------------------------------------
  _animate() {
    requestAnimationFrame(() => this._animate());
    const dt = Math.min(this.clock.getDelta(), 0.05);
    const speed = Number(this.salleConfig.rotation_speed ?? 1.0);
    this.elapsed += dt * speed;
    const t = this.elapsed;

    // Caméra orbitale amortie
    if (this.orbit.autoRotate) {
      this.orbit.targetTheta += dt * 0.055 * speed;
    }
    this.orbit.theta += (this.orbit.targetTheta - this.orbit.theta) * 0.07;
    this.orbit.phi += (this.orbit.targetPhi - this.orbit.phi) * 0.07;
    this.orbit.radius += (this.orbit.targetRadius - this.orbit.radius) * 0.08;

    const r = this.orbit.radius;
    this.camera.position.set(
      this.orbit.target.x + r * Math.sin(this.orbit.phi) * Math.sin(this.orbit.theta),
      this.orbit.target.y + r * Math.cos(this.orbit.phi),
      this.orbit.target.z + r * Math.sin(this.orbit.phi) * Math.cos(this.orbit.theta)
    );
    this.camera.lookAt(this.orbit.target);

    // Uniforms shaders (Lac & Portail ovoïde)
    this.lakeUniforms.uTime.value = t;
    this.portalUniforms.uTime.value = t;
    this.stars.rotation.y = t * 0.008;

    // Respiration topologique couplée aux variables internes
    const dcog = Number(this.alixState.delta_cog ?? 0.2);
    const cur = Number(this.alixState.curiosite_K ?? 0.45);
    const vig = Number(this.alixState.vigilance_critique ?? 0.28);
    const hum = Number(this.alixState.humour_L ?? 0.35);
    const beta2 = Number(this.alixState.beta2_vide ?? 0.35);

    // Animation douce des feuilles argentées & teinte subtile selon état
    if (this.treeGroup.visible) {
      const targetEmissive =
        dcog > 0.45 || vig > 0.55
          ? new THREE.Color('#c84b98')
          : hum > 0.55
          ? new THREE.Color('#e8c16b')
          : new THREE.Color('#89a8f0');
      this.silverLeafMat.emissive.lerp(targetEmissive, 0.03);
      this.silverLeafMat.emissiveIntensity = 0.34 + 0.14 * Math.sin(t * 1.2) + cur * 0.18;

      // Subtil frémissement de quelques feuilles par frame (ultra léger)
      const breath = 1.0 + 0.015 * Math.sin(t * 1.15);
      this.treeGroup.scale.set(breath, 1.0 + 0.008 * Math.sin(t * 1.15), breath);

      // Chute hélicoïdale de la Feuille Rouge Éclatant (Chapitre XIII)
      const prevCycle = this.crimsonCycle;
      this.crimsonCycle = (t * 0.095) % 1.0;
      const p = this.crimsonCycle;
      if (prevCycle > 0.85 && p < 0.15) {
        // Impact sur le Lac d'Étoiles -> remous écarlate !
        this.spawnRipple(this.crimsonLeaf.position.x, this.crimsonLeaf.position.z - 0.6, 2);
      }
      const fallY = 6.0 * (1.0 - p) + 0.08;
      const swirlR = 1.15 + 1.1 * Math.sin(p * Math.PI);
      const swirlA = p * Math.PI * 4.2 + 0.7;
      this.crimsonLeaf.position.set(Math.cos(swirlA) * swirlR, fallY, Math.sin(swirlA) * swirlR);
      this.crimsonLeaf.rotation.set(t * 1.4, t * 0.9, Math.sin(t * 2.1) * 0.8);
    }

    // Animation du Feu sans Fumée & des Totems (Chapitre IX)
    if (this.totemsGroup.visible) {
      for (const f of this.fireFlames) {
        const pulse = 0.82 + 0.36 * Math.sin(t * 7.2 + f.userData.phase);
        f.scale.set(1.0, pulse, 1.0);
        f.rotation.y += dt * 1.5;
      }
      this.fireLight.intensity = 3.6 + 0.85 * Math.sin(t * 8.4) + hum * 0.8;
    }

    // Animation de la Membrane Topologique VERALUME β₂*
    if (this.membraneGroup.visible) {
      const mScale = 0.92 + beta2 * 0.25 + 0.04 * Math.sin(t * (1.2 + dcog * 2.5));
      this.membraneOuter.scale.setScalar(mScale);
      this.membraneOuter.rotation.y = t * 0.14;
      this.membraneOuter.rotation.x = Math.sin(t * 0.22) * 0.18;
      this.chiralKnot.rotation.y = -t * (0.24 + Number(this.alixState.w_vol ?? 0.4) * 0.3);
      this.chiralKnot.rotation.z = t * 0.12;
      const knotColor = dcog > 0.45 ? '#e84393' : '#f0c36d';
      this.chiralKnot.material.color.lerp(new THREE.Color(knotColor), 0.04);
      this.chiralKnot.material.emissive.lerp(new THREE.Color(knotColor), 0.04);
    }

    // Exécution des animateurs des modules Three.js codés par Alix
    for (const item of this.customAnimators) {
      try {
        item.fn(t, dt * speed, this.alixState);
      } catch (err) {
        // Ne jamais casser la boucle de rendu 60 fps
      }
    }

    this.renderer.render(this.scene, this.camera);
  }
}
