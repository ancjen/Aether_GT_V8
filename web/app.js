import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// ============================================================================
// 1. Renderer, Scene, Camera & OrbitControls
// ============================================================================
const canvas = document.getElementById("webgl");
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true,
  powerPreference: "high-performance",
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x090b10);
scene.fog = new THREE.FogExp2(0x090b10, 0.032);

// Note: Blender -Y Forward -> Three.js +Z Forward, +Y Up, +X Right
const camera = new THREE.PerspectiveCamera(
  38,
  window.innerWidth / window.innerHeight,
  0.08,
  120
);
function updateCameraViewportOffset() {
  const w = window.innerWidth;
  const h = window.innerHeight;
  camera.aspect = w / h;
  // Offset projection center left by half the right inspector width so the car sits centered in open viewport
  const rightPanelOffset = w > 900 ? 140 : 0;
  camera.setViewOffset(w, h, rightPanelOffset, -14, w, h);
  camera.updateProjectionMatrix();
}

camera.position.set(-5.05, 1.42, 5.95);
updateCameraViewportOffset();

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.065;
controls.target.set(0.0, 0.48, 0.0);
controls.minDistance = 0.28;
controls.maxDistance = 18.0;
controls.maxPolarAngle = Math.PI * 0.495;

// ============================================================================
// 2. Procedural Automotive Studio Softbox HDR Environment (PMREM) & Stage
// ============================================================================
function buildAutomotiveStudioEnv() {
  const envScene = new THREE.Scene();
  envScene.background = new THREE.Color(0x07090d);

  const addPanel = (w, h, pos, rot, hexColor, intensity) => {
    const geo = new THREE.PlaneGeometry(w, h);
    const col = new THREE.Color(hexColor).multiplyScalar(intensity);
    const mat = new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide });
    const m = new THREE.Mesh(geo, mat);
    m.position.set(...pos);
    m.rotation.set(...rot);
    envScene.add(m);
  };

  // Overhead continuous softbox strip (creates liquid highlight along V8 hood, canopy & haunches)
  addPanel(2.4, 10.5, [0, 5.2, 0], [Math.PI / 2, 0, 0], 0xf8fbff, 5.2);
  // Front-left warm key softbox
  addPanel(5.5, 2.6, [-6.2, 2.6, 5.8], [0.25, 0.78, 0], 0xfff8f0, 3.8);
  // Rear-right cool rim softbox
  addPanel(6.0, 2.2, [6.0, 2.9, -5.8], [-0.28, -2.35, 0], 0xd6e8ff, 4.4);
  // Left & Right low horizon strips (sculpt door Venturi coves & 20-spoke forged rims)
  addPanel(9.5, 1.1, [-7.5, 1.15, 0], [0, Math.PI / 2, 0], 0xeef4ff, 2.1);
  addPanel(9.5, 1.1, [7.5, 1.15, 0], [0, -Math.PI / 2, 0], 0xeef4ff, 1.9);

  const pmrem = new THREE.PMREMGenerator(renderer);
  const envTex = pmrem.fromScene(envScene, 0.03).texture;
  pmrem.dispose();
  return envTex;
}

scene.environment = buildAutomotiveStudioEnv();

// Direct analytical key + rim directional lights for crisp shadows & wheel caliper depth
const dirKey = new THREE.DirectionalLight(0xfffaf2, 2.1);
dirKey.position.set(-5.0, 5.5, 4.8);
dirKey.castShadow = true;
dirKey.shadow.mapSize.set(2048, 2048);
dirKey.shadow.camera.near = 1.0;
dirKey.shadow.camera.far = 18.0;
dirKey.shadow.camera.left = -3.4;
dirKey.shadow.camera.right = 3.4;
dirKey.shadow.camera.top = 3.4;
dirKey.shadow.camera.bottom = -3.4;
dirKey.shadow.bias = -0.0004;
scene.add(dirKey);

const dirRim = new THREE.DirectionalLight(0xcbe0ff, 1.65);
dirRim.position.set(5.2, 3.8, -5.4);
scene.add(dirRim);

const hemiFill = new THREE.HemisphereLight(0xdbeafe, 0x0f131a, 0.45);
scene.add(hemiFill);

// Subtle cockpit interior fill light so FIA GT3 MoTeC dash, carbon halo seats, vents & switchgear read cleanly without blowing out billet highlights!
const cabinFill = new THREE.PointLight(0xdce8f8, 0.36, 1.8, 2.0);
cabinFill.position.set(0.0, 0.96, -0.02);
scene.add(cabinFill);

// Studio Floor Disc + Precision CAD Metric Scale Grid
const stageGroup = new THREE.Group();
scene.add(stageGroup);

const floorGeo = new THREE.CircleGeometry(14, 72);
const floorMat = new THREE.MeshStandardMaterial({
  color: 0x0d1017,
  roughness: 0.28,
  metalness: 0.15,
  envMapIntensity: 0.75,
});
const floorMesh = new THREE.Mesh(floorGeo, floorMat);
floorMesh.rotation.x = -Math.PI / 2;
floorMesh.position.y = -0.002;
floorMesh.receiveShadow = true;
stageGroup.add(floorMesh);

const cadGrid = new THREE.GridHelper(12, 24, 0x334155, 0x18202c);
cadGrid.position.y = 0.001;
cadGrid.material.transparent = true;
cadGrid.material.opacity = 0.45;
stageGroup.add(cadGrid);

// ============================================================================
// 3. Procedural Carbon Weave Texture & Modeling Shader Materials
// ============================================================================
function createCarbonWeaveTexture() {
  const c = document.createElement("canvas");
  c.width = 64;
  c.height = 64;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#404040";
  ctx.fillRect(0, 0, 64, 64);
  for (let y = 0; y < 64; y += 8) {
    for (let x = 0; x < 64; x += 8) {
      const shift = ((x + y) / 8) % 4;
      const v = shift < 2 ? 205 : 85;
      ctx.fillStyle = `rgb(${v},${v},${v})`;
      ctx.fillRect(x, y, 7, 7);
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(42, 42);
  return tex;
}
const carbonTex = createCarbonWeaveTexture();

const clayMaterial = new THREE.MeshStandardMaterial({
  color: 0x949eae,
  roughness: 0.54,
  metalness: 0.06,
  envMapIntensity: 0.65,
  polygonOffset: true,
  polygonOffsetFactor: 1,
  polygonOffsetUnits: 1,
});

const cageGhostMaterial = new THREE.MeshStandardMaterial({
  color: 0x64748b,
  roughness: 0.5,
  metalness: 0.1,
  transparent: true,
  opacity: 0.36,
  depthWrite: false,
});

const wireMatPbr = new THREE.LineBasicMaterial({
  color: 0x7dd3fc,
  transparent: true,
  opacity: 0.36,
});
const wireMatClay = new THREE.LineBasicMaterial({
  color: 0x111827,
  transparent: true,
  opacity: 0.58,
});
const wireMatCage = new THREE.LineBasicMaterial({
  color: 0x38bdf8,
  transparent: true,
  opacity: 0.82,
});
const wireMatHighlight = new THREE.LineBasicMaterial({
  color: 0xfbbf24,
  transparent: true,
  opacity: 0.98,
});

// ============================================================================
// 4. State Registry for 80 Vehicle Parts, Materials & Quad Wireframes
// ============================================================================
let modelMeta = null;
const partRecords = new Map(); // partName -> { meta, meshes:[], origMats:[], subdLine, cageLine, hiLine }
const paintMaterials = new Set();
const ledMaterials = []; // { mat, origEmissive, origIntensity }
const collectionVisibility = new Map();
let soloCollectionId = null;
let currentMode = "pbr"; // 'pbr' | 'pbr_wire' | 'clay_wire' | 'cage'
let explodeFactor = 0.0;
let selectedPartName = null;

function enhancePbrMaterial(mat) {
  if (!mat) return mat;
  // Ensure clean polygonOffset so quad wireframe overlays never z-fight
  mat.polygonOffset = true;
  mat.polygonOffsetFactor = 1;
  mat.polygonOffsetUnits = 1;

  const name = mat.name || "";
  if (name.includes("Mat_Decal_")) {
    mat.transparent = true;
    mat.depthWrite = false;
    mat.alphaTest = 0.04;
    mat.polygonOffset = true;
    mat.polygonOffsetFactor = -2;
    mat.polygonOffsetUnits = -2;
    return mat;
  }
  if (name.includes("Mat_CarPaint_Metallic")) {
    const phys = new THREE.MeshPhysicalMaterial({
      name: mat.name,
      color: new THREE.Color("#727f94"),
      metalness: 0.86,
      roughness: 0.21,
      clearcoat: 1.0,
      clearcoatRoughness: 0.03,
      envMapIntensity: 1.65,
      polygonOffset: true,
      polygonOffsetFactor: 1,
      polygonOffsetUnits: 1,
    });
    paintMaterials.add(phys);
    return phys;
  }
  if (name.includes("Mat_Paint_Obsidian")) {
    return new THREE.MeshPhysicalMaterial({
      name: mat.name,
      color: new THREE.Color(0x0c0e12),
      metalness: 0.82,
      roughness: 0.2,
      clearcoat: 1.0,
      clearcoatRoughness: 0.04,
      envMapIntensity: 1.4,
      polygonOffset: true,
      polygonOffsetFactor: 1,
      polygonOffsetUnits: 1,
    });
  }
  if (name.includes("Mat_Aero_Carbon_Fiber")) {
    return new THREE.MeshPhysicalMaterial({
      name: mat.name,
      color: new THREE.Color(0x16191f),
      metalness: 0.25,
      roughness: 0.32,
      bumpMap: carbonTex,
      bumpScale: 0.003,
      clearcoat: 0.55,
      clearcoatRoughness: 0.14,
      envMapIntensity: 1.2,
      polygonOffset: true,
      polygonOffsetFactor: 1,
      polygonOffsetUnits: 1,
    });
  }
  if (name.includes("Mat_Cabin_Dark_Glass")) {
    return new THREE.MeshPhysicalMaterial({
      name: mat.name,
      color: new THREE.Color(0x0f1b2b),
      metalness: 0.05,
      roughness: 0.02,
      transparent: true,
      opacity: 0.44,
      clearcoat: 1.0,
      clearcoatRoughness: 0.01,
      envMapIntensity: 1.85,
      polygonOffset: true,
      polygonOffsetFactor: 1,
      polygonOffsetUnits: 1,
    });
  }
  if (name.includes("Mat_Headlight_ClearLens")) {
    return new THREE.MeshPhysicalMaterial({
      name: mat.name,
      color: new THREE.Color(0xdce8f8),
      metalness: 0.0,
      roughness: 0.02,
      transparent: true,
      opacity: 0.24,
      clearcoat: 1.0,
      clearcoatRoughness: 0.008,
      envMapIntensity: 2.0,
      depthWrite: false,
    });
  }
  if (name.includes("Mat_Rim_Forged_Alloy")) {
    mat.color = new THREE.Color(0x9e927e);
    mat.metalness = 0.94;
    mat.roughness = 0.20;
    mat.envMapIntensity = 1.45;
  } else if (name.includes("Mat_Tire_Rubber")) {
    mat.color = new THREE.Color(0x141518);
    mat.metalness = 0.02;
    mat.roughness = 0.76;
    mat.envMapIntensity = 0.65;
  } else if (name.includes("Mat_Caliper_Crimson")) {
    mat.color = new THREE.Color(0xc81422);
    mat.metalness = 0.82;
    mat.roughness = 0.22;
    mat.envMapIntensity = 1.35;
  } else if (name.includes("Mat_LED_Front_White")) {
    mat.color = new THREE.Color(0xffffff);
    mat.emissive = new THREE.Color(0xdcf0ff);
    mat.emissiveIntensity = 4.2;
    ledMaterials.push({ mat, origEmissive: mat.emissive.clone(), origIntensity: 4.2 });
  } else if (name.includes("Mat_LED_Front_Amber")) {
    mat.color = new THREE.Color(0xff9820);
    mat.emissive = new THREE.Color(0xff7b00);
    mat.emissiveIntensity = 3.6;
    ledMaterials.push({ mat, origEmissive: mat.emissive.clone(), origIntensity: 3.6 });
  } else if (name.includes("Mat_LED_Rear_Crimson")) {
    mat.color = new THREE.Color(0xff1a2b);
    mat.emissive = new THREE.Color(0xff0a1e);
    mat.emissiveIntensity = 5.0;
    ledMaterials.push({ mat, origEmissive: mat.emissive.clone(), origIntensity: 5.0 });
  } else if (name.includes("Mat_Hardware_CNC_Silver")) {
    // Replace glTF MeshPhysicalMaterial (whose anisotropy without UVs causes WebGL white/black tangent artifact!)
    return new THREE.MeshStandardMaterial({
      name: mat.name,
      color: new THREE.Color(0xc4ccd8),
      metalness: 0.92,
      roughness: 0.22,
      envMapIntensity: 1.35,
      polygonOffset: true,
      polygonOffsetFactor: 1,
      polygonOffsetUnits: 1,
    });
  } else if (name.includes("Mat_Accent_Racing_Red")) {
    mat.color = new THREE.Color(0xdc1424);
    mat.metalness = 0.55;
    mat.roughness = 0.18;
    mat.envMapIntensity = 1.45;
  } else if (name.includes("Mat_Tire_Sidewall_Stencil")) {
    mat.color = new THREE.Color(0xcbd2dc);
    mat.metalness = 0.0;
    mat.roughness = 0.55;
  } else if (name.includes("Mat_Cockpit_Telemetry_LED")) {
    mat.color = new THREE.Color(0x38bdf8);
    mat.emissive = new THREE.Color(0x0ea5e9);
    mat.emissiveIntensity = 3.2;
    ledMaterials.push({ mat, origEmissive: mat.emissive.clone(), origIntensity: 3.2 });
  } else if (name.includes("Mat_Cockpit_Dash_Screen") || name.includes("Mat_Cockpit_Center_Screen")) {
    mat.emissive = new THREE.Color(0xffffff);
    mat.emissiveIntensity = 1.75;
    mat.roughness = 0.08;
    mat.metalness = 0.05;
    mat.side = THREE.DoubleSide;
    ledMaterials.push({ mat, origEmissive: mat.emissive.clone(), origIntensity: 1.75 });
  } else if (name.includes("Mat_Cockpit_Alcantara_Pad")) {
    mat.color = new THREE.Color(0x1f242c);
    mat.roughness = 0.90;
    mat.metalness = 0.0;
  } else if (name.includes("Mat_Harness_Webbing")) {
    mat.color = new THREE.Color(0xb81420);
    mat.roughness = 0.90;
    mat.metalness = 0.0;
  } else if (name.includes("Mat_Cockpit_Alcantara")) {
    mat.color = new THREE.Color(0x15181f);
    mat.roughness = 0.92;
    mat.metalness = 0.0;
  } else if (name.includes("Mat_Cockpit_RPM_Green")) {
    mat.color = new THREE.Color(0x22ff66);
    mat.emissive = new THREE.Color(0x16f055);
    mat.emissiveIntensity = 4.2;
    ledMaterials.push({ mat, origEmissive: mat.emissive.clone(), origIntensity: 4.2 });
  } else if (name.includes("Mat_Radiator_Aluminum")) {
    mat.color = new THREE.Color(0x88909c);
    mat.metalness = 0.92;
    mat.roughness = 0.34;
    mat.envMapIntensity = 1.35;
  }
  return mat;
}

// ============================================================================
// 5. Load Metadata, Pure-Quad Wireframe Buffer & Subdivided GLB Model
// ============================================================================
const loaderStatus = document.getElementById("loader-status");
const loaderBar = document.getElementById("loader-bar");
const wireRoot = new THREE.Group();
scene.add(wireRoot);

async function loadAllAssets() {
  loaderStatus.textContent = "读取部件拓扑清单 (model_metadata.json)...";
  loaderBar.style.width = "18%";
  const ASSET_VER = "180";
  const metaResp = await fetch(`./models/model_metadata.json?v=${ASSET_VER}`);
  modelMeta = await metaResp.json();

  for (const col of modelMeta.collections) {
    collectionVisibility.set(col.id, true);
  }
  buildCollectionUI();

  loaderStatus.textContent = "读取 100% 纯四边面控制笼与细分线框 (quad_wires.bin)...";
  loaderBar.style.width = "42%";
  const wireResp = await fetch(`./models/quad_wires.bin?v=${ASSET_VER}`);
  const wireBuf = await wireResp.arrayBuffer();
  const wireFloats = new Float32Array(wireBuf);

  for (const p of modelMeta.parts) {
    let cageLine = null;
    if (p.cageFloatCount > 0) {
      const slice = wireFloats.subarray(p.cageFloatOffset, p.cageFloatOffset + p.cageFloatCount);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(slice, 3));
      cageLine = new THREE.LineSegments(geo, wireMatCage);
      cageLine.visible = false;
      wireRoot.add(cageLine);
    }

    let subdLine = null;
    let hiLine = null;
    if (p.subdFloatCount > 0) {
      const slice = wireFloats.subarray(p.subdFloatOffset, p.subdFloatOffset + p.subdFloatCount);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(slice, 3));
      subdLine = new THREE.LineSegments(geo, wireMatPbr);
      subdLine.visible = false;
      wireRoot.add(subdLine);

      hiLine = new THREE.LineSegments(geo, wireMatHighlight);
      hiLine.visible = false;
      wireRoot.add(hiLine);
    }

    partRecords.set(p.name, {
      meta: p,
      meshes: [],
      origMats: [],
      meshNodes: [],
      cageLine,
      subdLine,
      hiLine,
    });
  }

  loaderStatus.textContent = "载入高精度细分曲面模型 (aether_gt_v8.glb)...";
  const gltfLoader = new GLTFLoader();
  const gltf = await new Promise((resolve, reject) => {
    gltfLoader.load(
      `./models/aether_gt_v8.glb?v=${ASSET_VER}`,
      resolve,
      (ev) => {
        if (ev.total) {
          const pct = 42 + Math.round((ev.loaded / ev.total) * 54);
          loaderBar.style.width = `${pct}%`;
        }
      },
      reject
    );
  });

  const carRoot = gltf.scene;
  scene.add(carRoot);
  carRoot.updateMatrixWorld(true);

  const matCache = new Map();
  let totalGlbTris = 0;

  carRoot.traverse((node) => {
    if (!node.isMesh) return;
    node.castShadow = true;
    node.receiveShadow = true;

    if (node.geometry) {
      const idxCount = node.geometry.index
        ? node.geometry.index.count
        : node.geometry.attributes.position.count;
      totalGlbTris += Math.floor(idxCount / 3);
    }

    const origMat = node.material;
    const matKey = origMat ? origMat.uuid : "default";
    if (!matCache.has(matKey)) {
      matCache.set(matKey, enhancePbrMaterial(origMat));
    }
    const enhanced = matCache.get(matKey);
    node.material = enhanced;

    // Resolve matching Blender part record
    const candidates = [
      node.name,
      node.parent ? node.parent.name : "",
      node.name.replace(/_Mesh$/, ""),
    ];
    let rec = null;
    for (const cname of candidates) {
      if (partRecords.has(cname)) {
        rec = partRecords.get(cname);
        break;
      }
    }
    if (rec) {
      node.userData.partName = rec.meta.name;
      rec.meshes.push(node);
      rec.origMats.push(enhanced);

      // Record parent world inverse quaternion so world-space exploded offsets map accurately
      const targetObj =
        node.parent && node.parent.name === rec.meta.name && !node.parent.isScene
          ? node.parent
          : node;
      if (!rec.meshNodes.some((mn) => mn.obj === targetObj)) {
        const parentQuat = new THREE.Quaternion();
        if (targetObj.parent) {
          targetObj.parent.getWorldQuaternion(parentQuat);
        }
        rec.meshNodes.push({
          obj: targetObj,
          origPos: targetObj.position.clone(),
          parentInvQuat: parentQuat.invert(),
        });
      }
    }
  });

  // Update top metrics subtitle
  const d = modelMeta.dimensionsMeters;
  document.getElementById("model-metrics").textContent =
    `${modelMeta.objectCount} 命名部件 · ${modelMeta.totalMirroredCageQuads.toLocaleString()} 纯四边面控制网格 (100% Pure Quads) → ` +
    `${totalGlbTris.toLocaleString()} 实时细分渲染面 · 尺寸 ${d.length}m × ${d.bodyWidth}m × ${d.height}m`;

  applyDisplayState();
  resetPartHud();

  loaderBar.style.width = "100%";
  loaderStatus.textContent = "加载完成！";
  setTimeout(() => {
    document.getElementById("loading-overlay").classList.add("fade-out");
  }, 220);
}

// ============================================================================
// 6. Display Modes, Collection Visibility / Solo & Exploded View Sync
// ============================================================================
function isPartVisible(meta) {
  if (soloCollectionId) {
    return meta.collection === soloCollectionId;
  }
  return collectionVisibility.get(meta.collection) !== false;
}

function applyDisplayState() {
  for (const [pName, rec] of partRecords.entries()) {
    const vis = isPartVisible(rec.meta);

    for (let i = 0; i < rec.meshes.length; i++) {
      const m = rec.meshes[i];
      m.visible = vis;
      if (currentMode === "pbr" || currentMode === "pbr_wire") {
        m.material = rec.origMats[i];
      } else if (currentMode === "clay_wire") {
        m.material = clayMaterial;
      } else if (currentMode === "cage") {
        m.material = cageGhostMaterial;
      }
    }

    if (rec.subdLine) {
      rec.subdLine.visible = vis && (currentMode === "pbr_wire" || currentMode === "clay_wire");
      rec.subdLine.material = currentMode === "clay_wire" ? wireMatClay : wireMatPbr;
    }
    if (rec.cageLine) {
      rec.cageLine.visible = vis && currentMode === "cage";
    }
    if (rec.hiLine) {
      rec.hiLine.visible = vis && selectedPartName === pName;
    }
  }
}

function applyExplode(factor) {
  explodeFactor = factor;
  const deltaWorld = new THREE.Vector3();
  for (const rec of partRecords.values()) {
    const [dx, dy, dz] = rec.meta.explodeOffset;
    deltaWorld.set(dx * factor, dy * factor, dz * factor);

    for (const mn of rec.meshNodes) {
      const localDelta = deltaWorld.clone().applyQuaternion(mn.parentInvQuat);
      mn.obj.position.copy(mn.origPos).add(localDelta);
    }
    if (rec.subdLine) rec.subdLine.position.copy(deltaWorld);
    if (rec.cageLine) rec.cageLine.position.copy(deltaWorld);
    if (rec.hiLine) rec.hiLine.position.copy(deltaWorld);
  }
}

// ============================================================================
// 7. Interactive UI Wiring (Modes, Sliders, Collections, Paint, Raycaster)
// ============================================================================
function buildCollectionUI() {
  const container = document.getElementById("collection-list");
  container.innerHTML = "";
  for (const col of modelMeta.collections) {
    const row = document.createElement("div");
    row.className = "col-row";

    const lbl = document.createElement("label");
    const chk = document.createElement("input");
    chk.type = "checkbox";
    chk.checked = true;
    chk.dataset.col = col.id;
    chk.addEventListener("change", () => {
      soloCollectionId = null;
      document.querySelectorAll(".solo-btn").forEach((b) => b.classList.remove("active"));
      collectionVisibility.set(col.id, chk.checked);
      applyDisplayState();
    });

    const txt = document.createElement("span");
    txt.textContent = col.label;
    lbl.appendChild(chk);
    lbl.appendChild(txt);

    const soloBtn = document.createElement("button");
    soloBtn.className = "solo-btn";
    soloBtn.textContent = "独显";
    soloBtn.addEventListener("click", () => {
      if (soloCollectionId === col.id) {
        soloCollectionId = null;
        soloBtn.classList.remove("active");
      } else {
        soloCollectionId = col.id;
        document.querySelectorAll(".solo-btn").forEach((b) => b.classList.remove("active"));
        soloBtn.classList.add("active");
      }
      applyDisplayState();
    });

    row.appendChild(lbl);
    row.appendChild(soloBtn);
    container.appendChild(row);
  }
}

document.getElementById("btn-show-all").addEventListener("click", () => {
  soloCollectionId = null;
  document.querySelectorAll(".solo-btn").forEach((b) => b.classList.remove("active"));
  for (const col of modelMeta.collections) {
    collectionVisibility.set(col.id, true);
  }
  document.querySelectorAll("#collection-list input[type='checkbox']").forEach((c) => {
    c.checked = true;
  });
  applyDisplayState();
});

// Shading & Topology Mode Buttons
document.querySelectorAll("#mode-buttons .mode-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#mode-buttons .mode-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    currentMode = btn.dataset.mode;
    applyDisplayState();
  });
});

// Explode & Exposure Sliders
const sliderExplode = document.getElementById("slider-explode");
const valExplode = document.getElementById("val-explode");
sliderExplode.addEventListener("input", () => {
  const pct = Number(sliderExplode.value);
  valExplode.textContent = `${pct}%`;
  applyExplode(pct / 100);
});

const sliderExp = document.getElementById("slider-exposure");
const valExp = document.getElementById("val-exposure");
sliderExp.addEventListener("input", () => {
  const exp = Number(sliderExp.value) / 100;
  valExp.textContent = exp.toFixed(2);
  renderer.toneMappingExposure = exp;
});

// Checkboxes: Turntable, LEDs, Studio Floor
let autoTurntable = false;
document.getElementById("chk-turntable").addEventListener("change", (e) => {
  autoTurntable = e.target.checked;
});

document.getElementById("chk-leds").addEventListener("change", (e) => {
  const on = e.target.checked;
  for (const item of ledMaterials) {
    item.mat.emissive.copy(on ? item.origEmissive : new THREE.Color(0x000000));
    item.mat.emissiveIntensity = on ? item.origIntensity : 0.0;
  }
});

document.getElementById("chk-floor").addEventListener("change", (e) => {
  stageGroup.visible = e.target.checked;
});

// Live Metallic Car Paint Swatches
document.querySelectorAll("#paint-swatches .paint-swatch").forEach((sw) => {
  sw.addEventListener("click", () => {
    document.querySelectorAll("#paint-swatches .paint-swatch").forEach((b) => b.classList.remove("active"));
    sw.classList.add("active");
    const col = new THREE.Color(sw.dataset.hex);
    for (const pm of paintMaterials) {
      pm.color.copy(col);
    }
  });
});

// Modal Lightbox for Blender Cycles Renders
const rendersModal = document.getElementById("renders-modal");
document.getElementById("btn-open-renders").addEventListener("click", () => {
  rendersModal.classList.remove("hidden");
});
document.getElementById("btn-close-renders").addEventListener("click", () => {
  rendersModal.classList.add("hidden");
});
rendersModal.addEventListener("click", (e) => {
  if (e.target === rendersModal) rendersModal.classList.add("hidden");
});

// ============================================================================
// 8. Smooth Camera Presets & Click-to-Inspect Part Topology Raycaster
// ============================================================================
const CAM_PRESETS = {
  hero: { pos: [-5.05, 1.42, 5.95], target: [0.0, 0.48, 0.0] },
  rear: { pos: [5.05, 1.48, -6.05], target: [0.0, 0.50, 0.0] },
  side: { pos: [-7.65, 0.72, 0.0], target: [0.0, 0.50, 0.0] },
  top: { pos: [-4.65, 3.45, 5.15], target: [0.0, 0.45, 0.0] },
  wheel: { pos: [-2.30, 0.48, 2.08], target: [-0.85, 0.34, 1.44] },
  hood: { pos: [-2.15, 1.42, 2.60], target: [0.0, 0.76, 0.52] },
  cockpit: { pos: [0.21, 0.90, -0.22], target: [-0.14, 0.65, 0.18] },
};

let camAnim = null;
document.querySelectorAll("#cam-presets .cam-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll("#cam-presets .cam-btn").forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const p = CAM_PRESETS[btn.dataset.cam];
    if (!p) return;
    camAnim = {
      t0: performance.now(),
      dur: 680,
      startPos: camera.position.clone(),
      endPos: new THREE.Vector3(...p.pos),
      startTgt: controls.target.clone(),
      endTgt: new THREE.Vector3(...p.target),
    };
  });
});

function resetPartHud() {
  selectedPartName = null;
  document.getElementById("btn-clear-sel").classList.add("hidden");
  document.getElementById("sel-name").textContent = "整车总览 · Aether GT-V8 Concept";
  document.getElementById("sel-col").textContent = modelMeta
    ? `全部 5 大车辆集合 (${modelMeta.objectCount} 部件)`
    : "全部 5 大车辆集合 (128 部件)";
  document.getElementById("sel-quads").textContent = modelMeta
    ? `${modelMeta.totalMirroredCageQuads.toLocaleString()} Pure Quads (100%)`
    : "41,558 Pure Quads (100%)";
  document.getElementById("sel-mods").textContent = "MIRROR + SUBSURF (Lv 2/3)";
  document.getElementById("sel-mat").textContent = "24 种 Principled BSDF v2";
  applyDisplayState();
}

document.getElementById("btn-clear-sel").addEventListener("click", resetPartHud);

const raycaster = new THREE.Raycaster();
const pointerDown = { x: 0, y: 0 };

canvas.addEventListener("pointerdown", (e) => {
  pointerDown.x = e.clientX;
  pointerDown.y = e.clientY;
});

canvas.addEventListener("pointerup", (e) => {
  if (e.button !== 0) return;
  const dist = Math.hypot(e.clientX - pointerDown.x, e.clientY - pointerDown.y);
  if (dist > 5) return; // Ignore orbit drags

  const rect = canvas.getBoundingClientRect();
  const ndc = new THREE.Vector2(
    ((e.clientX - rect.left) / rect.width) * 2 - 1,
    -((e.clientY - rect.top) / rect.height) * 2 + 1
  );
  raycaster.setFromCamera(ndc, camera);

  const pickables = [];
  for (const rec of partRecords.values()) {
    if (isPartVisible(rec.meta)) {
      pickables.push(...rec.meshes);
    }
  }
  const hits = raycaster.intersectObjects(pickables, false);
  if (hits.length > 0) {
    const pName = hits[0].object.userData.partName;
    const rec = partRecords.get(pName);
    if (rec) {
      selectedPartName = pName;
      const m = rec.meta;
      document.getElementById("btn-clear-sel").classList.remove("hidden");
      document.getElementById("sel-name").textContent = m.name;
      document.getElementById("sel-col").textContent = m.subCollection
        ? `${m.collection} / ${m.subCollection}`
        : m.collection;
      document.getElementById("sel-quads").textContent =
        `控制笼 ${m.mirroredCageQuads.toLocaleString()} → 细分 ${m.subdLv1Quads.toLocaleString()} 四边面`;
      document.getElementById("sel-mods").textContent = m.modifiers.join(" + ") || "SUBSURF";
      document.getElementById("sel-mat").textContent = m.material;
      applyDisplayState();
    }
  } else if (selectedPartName) {
    resetPartHud();
  }
});

// ============================================================================
// 9. Resize & Main Render Loop
// ============================================================================
window.addEventListener("resize", () => {
  updateCameraViewportOffset();
  renderer.setSize(window.innerWidth, window.innerHeight);
});

let lastTime = performance.now();
function animate(now) {
  requestAnimationFrame(animate);
  const dt = Math.min(0.05, (now - lastTime) / 1000);
  lastTime = now;

  if (camAnim) {
    const u = Math.min(1, (now - camAnim.t0) / camAnim.dur);
    const ease = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
    camera.position.lerpVectors(camAnim.startPos, camAnim.endPos, ease);
    controls.target.lerpVectors(camAnim.startTgt, camAnim.endTgt, ease);
    if (u >= 1) camAnim = null;
  } else if (autoTurntable) {
    const offset = camera.position.clone().sub(controls.target);
    offset.applyAxisAngle(new THREE.Vector3(0, 1, 0), dt * 0.42);
    camera.position.copy(controls.target).add(offset);
  }

  controls.update();
  renderer.render(scene, camera);
}

loadAllAssets().catch((err) => {
  console.error("Failed to load 3D model:", err);
  loaderStatus.textContent = `加载出错: ${err.message}`;
});
requestAnimationFrame(animate);
