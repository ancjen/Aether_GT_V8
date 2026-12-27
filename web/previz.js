import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// ============================================================================
// 1. Exact Measured Music Grid (User MP3 25.0s -> 70.0s, 111.3571 BPM)
// ============================================================================
const DUR = 45.000;
const BPM = 111.3571;
const BEAT = 60.0 / BPM;       // 0.538807 s
const BAR = 4.0 * BEAT;        // 2.155228 s
const T_BAR0 = 0.1290;
const barTime = (b) => T_BAR0 + b * BAR;

// Blender Z-up (x, y, z) -> Three.js Y-up (x, z, -y)
const b2gl = (x, y, z) => new THREE.Vector3(x, z, -y);

// Math & Speed-Ramp Curves
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
const clamp01 = (x) => clamp(x, 0, 1);
const lerp = (a, b, t) => a + (b - a) * t;
const smoothstep = (t) => { const u = clamp01(t); return u * u * (3 - 2 * u); };
const expoOut = (t) => { const u = clamp01(t); return u >= 1 ? 1 : 1 - Math.pow(2, -9 * u); };
const expoIn = (t) => { const u = clamp01(t); return u <= 0 ? 0 : Math.pow(2, 9 * (u - 1)); };
const expoInOut = (t) => {
  const u = clamp01(t);
  if (u <= 0 || u >= 1) return u;
  return u < 0.5 ? Math.pow(2, 16 * u - 8) / 2 : (2 - Math.pow(2, -16 * u + 8)) / 2;
};

function speedRamp(u, sIn = 0.24, sOut = 0.24) {
  const x = clamp01(u);
  if (x < 0.34) return sIn * x;
  if (x > 0.68) return 1 - sOut * (1 - x);
  return lerp(sIn * 0.34, 1 - sOut * 0.32, expoInOut((x - 0.34) / 0.34));
}

function whipEnd(u, hold = 0.45) {
  const x = clamp01(u);
  if (x <= 0.74) return hold * x;
  const w = (x - 0.74) / 0.26;
  return lerp(hold * 0.74, 1.0, w * w * (2.2 - 1.2 * w));
}

function lensToFov(lensMm) {
  // 2.39:1 active sensor height on 36mm full-frame width -> sensorHeight = 36 / (1920/804) = 15.075mm
  const sensorH = 36.0 / (1920 / 804);
  return 2 * Math.atan(sensorH / (2 * lensMm)) * (180 / Math.PI);
}

// ============================================================================
// 2. 21-Bar Zero-Repetition Director's Cut v2 Blueprint Metadata
// ============================================================================
const BAR_PLAN = [
  { b: 0,  act: "ACT I · 暗黑影棚", cls: "act-1", chip: "扫光唤醒", mood: "冷银暗调影棚", title: "暗场顶灯扫光唤醒 · Cyber-Hook 点亮", trans: "黑场淡入 + 顶置柔光从车头扫至车尾" },
  { b: 1,  act: "ACT I · 暗黑影棚", cls: "act-1", chip: "大灯虹膜", mood: "冷银暗调影棚", title: "大灯微距贴近 → 俯冲进日行灯白光", trans: "大灯光学闪白虹膜穿镜（Iris Dive）" },
  { b: 2,  act: "ACT I · 暗黑影棚", cls: "act-1", chip: "激光拓扑", mood: "青蓝 CAD 扫描", title: "100% 纯四边面激光扫描铸造金属车身", trans: "白光析出 → 斜向青色激光线框擦除（Laser Wipe）" },
  { b: 3,  act: "ACT I · 暗黑影棚", cls: "act-1", chip: "侧排→轮毂", mood: "冷银暗调影棚", title: "2+2 拍：竖向甩镜侧排 → 20 辐轮毂起转", trans: "竖向甩镜下切（Whip Down）→ 轮毂起转匹配" },
  { b: 4,  act: "ACT I · BREAK 1", cls: "act-1", chip: "希区柯克", mood: "暗红剪影蓄力", title: "★ BREAK 1：正脸鲨鱼鼻希区柯克变焦", trans: "32mm→84mm 推拉反向变焦（Vertigo Dolly-Zoom）" },

  { b: 5,  act: "ACT II · DROP 1", cls: "act-2", chip: "DROP1贴地", mood: "霓虹竞速隧道", title: "★ DROP 1：超低机位贴地飞行 Speed-Ramp", trans: "重拍闪白爆发 + -6° 荷式倾斜曲线变速" },
  { b: 6,  act: "ACT II · 霓虹隧道", cls: "act-2", chip: "横向甩镜", mood: "霓虹竞速隧道", title: "22cm 贴地横移：前轮 → 侧排 → 后宽体", trans: "左→右同向横向甩镜无缝承接（Whip-Pan Carry）" },
  { b: 7,  act: "ACT II · 霓虹隧道", cls: "act-2", chip: "鹤式滚转", mood: "霓虹竞速隧道", title: "高空鹤式翻滚掠过水滴玻璃座舱与飞扶壁", trans: "向上鹤式滚转运镜（Crane Whip-Roll）" },
  { b: 8,  act: "ACT II · 霓虹隧道", cls: "act-2", chip: "三格分屏", mood: "B 站爆款三联屏", title: "★ 3 联竖屏踩拍砸入（大灯 · 尾翼 · 扩散器）", trans: "第 1·2·3 拍逐格砸入三联分屏 → 第 4 拍合屏" },
  { b: 9,  act: "ACT II · 霓虹隧道", cls: "act-2", chip: "长镜环绕①", mood: "霓虹竞速隧道", title: "2 小节一镜到底（前段）：低位车尾至侧身环绕", trans: "打破 1 小节定式：4.3s 长镜呼吸环绕" },
  { b: 10, act: "ACT II · 霓虹隧道", cls: "act-2", chip: "长镜变速②", mood: "霓虹竞速隧道", title: "2 小节一镜到底（后段）：第 5 拍加速俯冲红尾灯", trans: "小节内曲线加速甩入贯穿深红尾灯与钛排" },
  { b: 11, act: "ACT II · 霓虹隧道", cls: "act-2", chip: "90°上帝俯旋", mood: "霓虹竞速隧道", title: "90° 垂直上帝视角旋转俯拍（长车头宽体轮廓）", trans: "尾灯闪红 → 垂直 90° 旋转俯拍切入断拍" },

  { b: 12, act: "ACT III · BREAK 2", cls: "act-1", chip: "142件拆解", mood: "零重力蓝图", title: "★ BREAK 2：142 部件零重力爆炸拆解（露 Hot-V8 引擎、防滚架与全内饰）", trans: "拍手断拍子弹时间展开 → 最后 4 帧暴力合拢" },
  { b: 13, act: "ACT III · DROP 2", cls: "act-3-white", chip: "白棚红漆!", mood: "纯白极简美术馆", title: "★ DROP 2 世界翻转：暗夜秒切纯白展厅 + 绯红金属漆", trans: "合体暴击 + 暗→纯白世界反转（High-Key Flip）" },
  { b: 14, act: "ACT III · 纯白展厅", cls: "act-3-white", chip: "斜切换漆", mood: "纯白极简美术馆", title: "纯白展厅高对比：斜向光刃一刀切黑曜石涂装", trans: "实景斜向擦除换色（Diagonal Livery Wipe）" },
  { b: 15, act: "ACT III · 日落金棚", cls: "act-3-gold", chip: "4连1拍快切", mood: "暖金落日建筑棚", title: "★ 4×1 拍极速特写连击（大灯·风道·尾翼·扩散器）", trans: "0.54s 单拍高密爆破快切（Staccato Burst）" },
  { b: 16, act: "ACT III · 日落金棚", cls: "act-3-gold", chip: "轮毂轴匹配", mood: "暖金落日建筑棚", title: "2+2 拍同轴轮毂匹配：前烧红刹车盘 → 后宽体轮毂", trans: "轮毂中心零位移同轴匹配（Axial Match-Cut）" },
  { b: 17, act: "ACT III · 日落金棚", cls: "act-3-gold", chip: "上下双分屏", mood: "落日→暮光过渡", title: "上下宽银幕双分屏：正侧长车头比例 × 后 3/4 奔袭", trans: "水平双画面分屏同频运镜（Dual Split-Screen）" },
  { b: 18, act: "ACT III · 暮光终章", cls: "act-3-twilight", chip: "制动烧红①", mood: "暮光湿滑赛道", title: "2 小节终章长镜（前段）：回归液态钛银 + 制动盘烧红", trans: "满屏回归 + 双盘炽热发红大力制动环绕" },
  { b: 19, act: "ACT III · 暮光终章", cls: "act-3-twilight", chip: "升格鹤拍②", mood: "暮光湿滑赛道", title: "2 小节终章长镜（后段）：刹停平稳升起主视官图机位", trans: "制动刹停 → 慢动作升格鹤式主视揭幕" },
  { b: 20, act: "ACT III · 尾声淡出", cls: "act-3-twilight", chip: "剪影淡出", mood: "暗场呼吸收尾", title: "正脸居中定格 → 影棚熄灯仅留日行灯随乐淡出", trans: "居中定格熄灯 + 同步原曲平滑黑场淡出" },
];

// ============================================================================
// 3. Three.js Renderer, Multi-World Lighting Environments & Vehicle Loader
// ============================================================================
const canvas = document.getElementById("webgl");
const frameEl = document.getElementById("cinema-frame");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.localClippingEnabled = true;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.setScissorTest(false);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(32, 1920 / 804, 0.05, 160);

// Build 3 Distinct PMREM Reflection Environments (Dark/Neon, Pure White Gallery, Golden Sunset)!
function makeEnv(bgHex, panels) {
  const es = new THREE.Scene();
  es.background = new THREE.Color(bgHex);
  for (const [w, h, pos, rot, colHex, mult] of panels) {
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(colHex).multiplyScalar(mult), side: THREE.DoubleSide })
    );
    m.position.set(...pos);
    m.rotation.set(...rot);
    es.add(m);
  }
  const pmrem = new THREE.PMREMGenerator(renderer);
  const tex = pmrem.fromScene(es, 0.03).texture;
  pmrem.dispose();
  return tex;
}

const ENV_DARK = makeEnv(0x05070c, [
  [2.4, 11.0, [0, 5.0, 0], [Math.PI / 2, 0, 0], 0xf5f9ff, 5.2],
  [5.8, 2.4, [-6.2, 2.5, 5.5], [0.25, 0.78, 0], 0xeef5ff, 3.8],
  [6.2, 2.2, [6.0, 2.8, -5.6], [-0.28, -2.35, 0], 0x93c5fd, 4.4],
  [10.0, 1.0, [-7.2, 1.0, 0], [0, Math.PI / 2, 0], 0xdcebff, 2.2],
  [10.0, 1.0, [7.2, 1.0, 0], [0, -Math.PI / 2, 0], 0xff2a44, 1.6],
]);

const ENV_WHITE = makeEnv(0xe6ebf2, [
  [14.0, 14.0, [0, 6.2, 0], [Math.PI / 2, 0, 0], 0xffffff, 2.4],
  [12.0, 4.5, [-8.0, 3.0, 4.0], [0, Math.PI / 2.5, 0], 0xf8fafc, 1.9],
  [12.0, 4.5, [8.0, 3.0, -4.0], [0, -Math.PI / 2.5, 0], 0xe2e8f0, 1.7],
  // Crisp dark studio negative-fill strips so metallic paint keeps razor graphic reflections in white room!
  [12.0, 0.85, [-6.0, 1.4, 0], [0, Math.PI / 2, 0], 0x0f172a, 1.0],
  [12.0, 0.85, [6.0, 1.4, 0], [0, -Math.PI / 2, 0], 0x0f172a, 1.0],
]);

const ENV_GOLD = makeEnv(0x1a1008, [
  [10.0, 5.0, [-7.5, 2.2, 6.5], [0.15, 0.72, 0], 0xff9e3d, 5.0],
  [8.0, 3.2, [7.0, 3.2, -5.5], [-0.2, -2.3, 0], 0x60a5fa, 3.4],
  [2.6, 12.0, [0, 5.2, 0], [Math.PI / 2, 0, 0], 0xfff0d4, 4.0],
]);

scene.environment = ENV_DARK;
scene.background = new THREE.Color(0x04060a);
scene.fog = new THREE.FogExp2(0x04060a, 0.065);

// Lights
const keyLight = new THREE.DirectionalLight(0xfff7ed, 2.1);
keyLight.position.set(-5.0, 5.6, 4.8);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.left = -3.8; keyLight.shadow.camera.right = 3.8;
keyLight.shadow.camera.top = 3.8; keyLight.shadow.camera.bottom = -3.8;
keyLight.shadow.bias = -0.0005;
scene.add(keyLight);

const rimLight = new THREE.DirectionalLight(0x93c5fd, 1.7);
rimLight.position.set(5.4, 3.8, -5.2);
scene.add(rimLight);

const hemiLight = new THREE.HemisphereLight(0xdbeafe, 0x0f141e, 0.45);
scene.add(hemiLight);

// Wet Reflective Floor + Streaming Tunnel Ceiling Ribs & Flush Runway Strips
function makeFloorTex() {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 256;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#20242d";
  ctx.fillRect(0, 0, 256, 256);
  let s = 4242;
  const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
  for (let i = 0; i < 3600; i++) {
    const v = Math.floor(20 + rnd() * 34);
    ctx.fillStyle = `rgb(${v},${v + 2},${v + 5})`;
    ctx.fillRect(rnd() * 256, rnd() * 256, 2, 5);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(36, 36);
  return tex;
}
const floorTex = makeFloorTex();
const floorMat = new THREE.MeshStandardMaterial({
  color: 0x0a0d13,
  roughnessMap: floorTex,
  roughness: 0.24,
  metalness: 0.18,
  envMapIntensity: 0.9,
});
const floorMesh = new THREE.Mesh(new THREE.PlaneGeometry(110, 140), floorMat);
floorMesh.rotation.x = -Math.PI / 2;
floorMesh.position.y = -0.002;
floorMesh.receiveShadow = true;
scene.add(floorMesh);

// Streaming Overhead Ceiling Light Ribs + Flush Runway Strips
const tunnelGroup = new THREE.Group();
scene.add(tunnelGroup);
const RIB_COUNT = 9, RIB_SPACE = 5.0;
const tunnelRibs = [];
const ceilBarMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0xeef6ff).multiplyScalar(1.9) });
const runwayBarMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0xe11d48).multiplyScalar(1.8) });

for (let i = 0; i < RIB_COUNT; i++) {
  const g = new THREE.Group();
  const top = new THREE.Mesh(new THREE.BoxGeometry(5.2, 0.03, 0.12), ceilBarMat);
  top.position.set(0, 2.95, 0);
  g.add(top);
  const sL = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.008, 2.2), runwayBarMat);
  sL.position.set(-2.35, 0.004, 0);
  g.add(sL);
  const sR = new THREE.Mesh(new THREE.BoxGeometry(0.045, 0.008, 2.2), runwayBarMat);
  sR.position.set(2.35, 0.004, 0);
  g.add(sR);
  tunnelGroup.add(g);
  tunnelRibs.push(g);
}

// Laser Topology Scan Plane (Bar 02)
const laserGroup = new THREE.Group();
const laserSheet = new THREE.Mesh(
  new THREE.PlaneGeometry(2.6, 1.45),
  new THREE.MeshBasicMaterial({ color: 0x0ea5e9, transparent: true, opacity: 0.16, side: THREE.DoubleSide, depthWrite: false })
);
laserSheet.position.y = 0.65;
laserGroup.add(laserSheet);
const laserBar = new THREE.Mesh(
  new THREE.BoxGeometry(2.6, 0.02, 0.02),
  new THREE.MeshBasicMaterial({ color: new THREE.Color(0x38bdf8).multiplyScalar(3.0) })
);
laserBar.position.y = 1.35;
laserGroup.add(laserBar);
laserGroup.visible = false;
scene.add(laserGroup);

// Clipping Planes for Diagonal Laser Wireframe Wipe (Bar 02) & Diagonal Livery Wipe (Bar 14)
const clipPbr = new THREE.Plane(new THREE.Vector3(0, 0, 1), 100);
const clipWire = new THREE.Plane(new THREE.Vector3(0, 0, -1), 100);
const wireMat = new THREE.LineBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.85, clippingPlanes: [clipWire] });

const paintMats = [];
const rotorMats = [];
let drlMat = null, amberMat = null, tailMat = null;
const partList = [];
const spinWheels = [];
const carGroup = new THREE.Group();
scene.add(carGroup);
const wireGroup = new THREE.Group();
carGroup.add(wireGroup);

function upgradeMat(mat) {
  if (!mat) return mat;
  const n = mat.name || "";
  if (n.includes("Mat_CarPaint_Metallic")) {
    const m = new THREE.MeshPhysicalMaterial({
      name: n, color: new THREE.Color("#738196"), metalness: 0.88, roughness: 0.20,
      clearcoat: 1.0, clearcoatRoughness: 0.028, envMapIntensity: 1.6, clippingPlanes: [clipPbr],
    });
    paintMats.push(m);
    return m;
  }
  if (n.includes("Mat_Paint_Obsidian")) {
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0x0c0e13, metalness: 0.82, roughness: 0.20,
      clearcoat: 1.0, clearcoatRoughness: 0.035, envMapIntensity: 1.45, clippingPlanes: [clipPbr],
    });
  }
  if (n.includes("Mat_Aero_Carbon_Fiber")) {
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0x171a21, metalness: 0.28, roughness: 0.30,
      clearcoat: 0.55, clearcoatRoughness: 0.12, envMapIntensity: 1.25, clippingPlanes: [clipPbr],
    });
  }
  if (n.includes("Mat_Cabin_Dark_Glass")) {
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0x0f1b2b, metalness: 0.02, roughness: 0.015, transparent: true, opacity: 0.44,
      clearcoat: 1.0, clearcoatRoughness: 0.01, envMapIntensity: 1.85, clippingPlanes: [clipPbr],
    });
  }
  if (n.includes("Mat_Headlight_ClearLens")) {
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0xdce8f8, metalness: 0.0, roughness: 0.02, transparent: true, opacity: 0.24,
      clearcoat: 1.0, clearcoatRoughness: 0.008, envMapIntensity: 2.0, depthWrite: false, clippingPlanes: [clipPbr],
    });
  }
  mat.clippingPlanes = [clipPbr];
  if (n.includes("Mat_Rim_Forged_Alloy")) {
    mat.color = new THREE.Color(0xa69984); mat.metalness = 0.95; mat.roughness = 0.19; mat.envMapIntensity = 1.5;
  } else if (n.includes("Mat_Tire_Rubber")) {
    mat.color = new THREE.Color(0x141519); mat.roughness = 0.76;
  } else if (n.includes("Mat_Caliper_Crimson")) {
    mat.color = new THREE.Color(0xd41524); mat.metalness = 0.84; mat.roughness = 0.20;
  } else if (n.includes("Mat_Brake_CarbonCeramic")) {
    mat.color = new THREE.Color(0x282726); mat.emissive = new THREE.Color(0xff2e05); mat.emissiveIntensity = 0;
    rotorMats.push(mat);
  } else if (n.includes("Mat_LED_Front_White")) {
    mat.color = new THREE.Color(0xffffff); mat.emissive = new THREE.Color(0xdcf0ff); mat.emissiveIntensity = 4.2;
    drlMat = mat;
  } else if (n.includes("Mat_LED_Front_Amber")) {
    mat.color = new THREE.Color(0xff9820); mat.emissive = new THREE.Color(0xff7b00); mat.emissiveIntensity = 3.5;
    amberMat = mat;
  } else if (n.includes("Mat_LED_Rear_Crimson")) {
    mat.color = new THREE.Color(0x500008); mat.emissive = new THREE.Color(0xff0015); mat.emissiveIntensity = 4.0;
    tailMat = mat;
  } else if (n.includes("Mat_Hardware_CNC_Silver")) {
    mat.color = new THREE.Color(0xd2d8e0); mat.metalness = 0.98; mat.roughness = 0.16; mat.envMapIntensity = 1.65;
  } else if (n.includes("Mat_Accent_Racing_Red")) {
    mat.color = new THREE.Color(0xdc1424); mat.metalness = 0.55; mat.roughness = 0.18; mat.envMapIntensity = 1.45;
  } else if (n.includes("Mat_Tire_Sidewall_Stencil")) {
    mat.color = new THREE.Color(0xcbd2dc); mat.metalness = 0.0; mat.roughness = 0.55;
  } else if (n.includes("Mat_Cockpit_Telemetry_LED")) {
    mat.color = new THREE.Color(0x38bdf8); mat.emissive = new THREE.Color(0x0ea5e9); mat.emissiveIntensity = 3.2;
  } else if (n.includes("Mat_Cockpit_RPM_Green")) {
    mat.color = new THREE.Color(0x22ff66); mat.emissive = new THREE.Color(0x16f055); mat.emissiveIntensity = 4.2;
  } else if (n.includes("Mat_Radiator_Aluminum")) {
    mat.color = new THREE.Color(0x88909c); mat.metalness = 0.92; mat.roughness = 0.34; mat.envMapIntensity = 1.35;
  }
  return mat;
}

// ============================================================================
// 4. Road Distance Integration & Lighting World Switcher
// ============================================================================
function speedAt(t) {
  if (t < barTime(3.5)) return 0.0;
  if (t < barTime(4.0)) return 16.0 * smoothstep((t - barTime(3.5)) / (0.5 * BAR));
  if (t < barTime(5.0)) return 6.0;
  if (t < barTime(12.0)) return 46.0;
  if (t < barTime(13.0)) return 4.0;
  if (t < barTime(18.0)) return 52.0;
  if (t < barTime(19.3)) return 52.0 * Math.pow(1 - clamp01((t - barTime(18.0)) / (1.3 * BAR)), 1.5);
  return 0.0;
}
const SIM_HZ = 120, SIM_N = Math.ceil((DUR + 1) * SIM_HZ) + 2;
const distTab = new Float64Array(SIM_N);
for (let i = 1; i < SIM_N; i++) distTab[i] = distTab[i - 1] + speedAt((i - 0.5) / SIM_HZ) / SIM_HZ;
function getDist(t) {
  const f = clamp(t * SIM_HZ, 0, SIM_N - 1.001);
  const i0 = Math.floor(f);
  return lerp(distTab[i0], distTab[i0 + 1], f - i0);
}

const LIVERIES = {
  silver:  new THREE.Color("#7a889e"),
  crimson: new THREE.Color("#b8101c"),
  pearl:   new THREE.Color("#e8edf5"),
  stealth: new THREE.Color("#14171f"),
};

function setWorldMood(mood, studioScale = 1.0, showRunway = true) {
  if (mood === "white") {
    scene.environment = ENV_WHITE;
    scene.background.setHex(0xe8edf4);
    scene.fog.color.setHex(0xe8edf4);
    scene.fog.density = 0.022;
    floorMat.color.setHex(0xe2e7f0);
    floorMat.roughness = 0.18;
    floorMat.metalness = 0.05;
    keyLight.color.setHex(0xffffff);
    keyLight.intensity = 2.4 * studioScale;
    rimLight.color.setHex(0xdbeafe);
    rimLight.intensity = 1.4 * studioScale;
    hemiLight.color.setHex(0xffffff);
    hemiLight.groundColor.setHex(0xdbe2ec);
    hemiLight.intensity = 1.15 * studioScale;
    tunnelGroup.visible = false;
    renderer.toneMappingExposure = 1.05;
  } else if (mood === "gold") {
    scene.environment = ENV_GOLD;
    scene.background.setHex(0x120b06);
    scene.fog.color.setHex(0x120b06);
    scene.fog.density = 0.048;
    floorMat.color.setHex(0x120c08);
    floorMat.roughness = 0.22;
    floorMat.metalness = 0.20;
    keyLight.color.setHex(0xffb463);
    keyLight.intensity = 2.8 * studioScale;
    rimLight.color.setHex(0x60a5fa);
    rimLight.intensity = 1.7 * studioScale;
    hemiLight.color.setHex(0xffd7a8);
    hemiLight.groundColor.setHex(0x140b06);
    hemiLight.intensity = 0.55 * studioScale;
    tunnelGroup.visible = showRunway;
    ceilBarMat.color.setHex(0xffd59e).multiplyScalar(1.8);
    runwayBarMat.color.setHex(0xf59e0b).multiplyScalar(1.8);
    renderer.toneMappingExposure = 1.15;
  } else {
    // 'dark' or 'neon' or 'twilight'
    scene.environment = ENV_DARK;
    const bgHex = mood === "twilight" ? 0x070a12 : 0x04060a;
    scene.background.setHex(bgHex);
    scene.fog.color.setHex(bgHex);
    scene.fog.density = 0.068;
    floorMat.color.setHex(0x090c12);
    floorMat.roughness = 0.24;
    floorMat.metalness = 0.18;
    keyLight.color.setHex(0xf8fbff);
    keyLight.intensity = 2.15 * studioScale;
    rimLight.color.setHex(mood === "twilight" ? 0x818cf8 : 0x93c5fd);
    rimLight.intensity = 1.85 * studioScale;
    hemiLight.color.setHex(0xdbeafe);
    hemiLight.groundColor.setHex(0x0b0e16);
    hemiLight.intensity = 0.45 * studioScale;
    tunnelGroup.visible = showRunway;
    ceilBarMat.color.setHex(0xeef6ff).multiplyScalar(1.9);
    runwayBarMat.color.setHex(0xe11d48).multiplyScalar(1.8);
    renderer.toneMappingExposure = 1.14;
  }
}

function setCamBlender(eyeB, lookB, lensMm, rollDeg = 0, aspect = 1920 / 804) {
  const eye = b2gl(...eyeB);
  const look = b2gl(...lookB);
  camera.aspect = aspect;
  camera.fov = lensToFov(lensMm);
  camera.updateProjectionMatrix();
  camera.position.copy(eye);
  camera.up.set(0, 1, 0);
  camera.lookAt(look);
  if (Math.abs(rollDeg) > 0.01) {
    const dir = look.clone().sub(eye).normalize();
    camera.up.applyAxisAngle(dir, THREE.MathUtils.degToRad(rollDeg));
    camera.lookAt(look);
  }
}

// Helper for Blender Z-up linear interpolation
const lerpB = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

// ============================================================================
// 5. Master Frame Renderer: renderDirectorCutAt(t)
// ============================================================================
const flashEl = document.getElementById("flash-overlay");
const fadeEl = document.getElementById("fade-overlay");
const tripLinesEl = document.getElementById("split-triptych-lines");
const dualLineEl = document.getElementById("split-dual-line");
const tmpV = new THREE.Vector3();
const spinAxisX = new THREE.Vector3(1, 0, 0);
const spinQ = new THREE.Quaternion();

function setLivery(name) {
  const c = LIVERIES[name] || LIVERIES.silver;
  for (const m of paintMats) m.color.copy(c);
}

function setExplode(amt) {
  for (const p of partList) {
    const [dx, dy, dz] = p.meta.explodeOffset;
    tmpV.set(dx * amt, dy * amt, dz * amt);
    for (const mn of p.meshNodes) {
      const ld = tmpV.clone().applyQuaternion(mn.parentInvQuat);
      mn.obj.position.copy(mn.origPos).add(ld);
    }
    if (p.wireLine) p.wireLine.position.copy(tmpV);
  }
}

function setWires(visible, opacity = 0.82) {
  wireMat.opacity = opacity;
  for (const p of partList) if (p.wireLine) p.wireLine.visible = visible;
}

function renderDirectorCutAt(tRaw) {
  const t = clamp(tRaw, 0, DUR);
  const wPx = canvas.width, hPx = canvas.height;
  const fullAspect = wPx / Math.max(1, hPx);

  // Determine exact bar index (0..20) & normalized progress u inside that bar
  const barFloat = t < T_BAR0 ? 0 : (t - T_BAR0) / BAR;
  const barIdx = clamp(Math.floor(barFloat), 0, 20);
  const t0 = barIdx === 0 ? 0.0 : barTime(barIdx);
  const t1 = barIdx === 20 ? DUR : barTime(barIdx + 1);
  const u = clamp01((t - t0) / Math.max(1e-4, t1 - t0));

  // Road scroll, streaming tunnel ribs & spinning wheels
  const dist = getDist(t);
  floorTex.offset.y = -(dist * 0.25) % 1.0;
  const shift = dist % RIB_SPACE;
  for (let i = 0; i < RIB_COUNT; i++) {
    let pz = 16.0 - i * RIB_SPACE - shift;
    if (pz < -RIB_COUNT * RIB_SPACE * 0.5) pz += RIB_COUNT * RIB_SPACE;
    tunnelRibs[i].position.z = pz;
  }
  const theta = dist / 0.35;
  for (const sw of spinWheels) {
    spinQ.setFromAxisAngle(spinAxisX, sw.isLeft ? -theta : theta);
    sw.obj.quaternion.copy(sw.origQuat).multiply(spinQ);
  }

  // Defaults reset per frame
  clipPbr.set(new THREE.Vector3(0, 0, 1), 100);
  clipWire.set(new THREE.Vector3(0, 0, -1), 100);
  laserGroup.visible = false;
  setWires(false);
  setExplode(0);
  setLivery("silver");
  for (const rm of rotorMats) rm.emissiveIntensity = 0;
  if (drlMat) drlMat.emissiveIntensity = 4.2;
  if (amberMat) amberMat.emissiveIntensity = 3.5;
  if (tailMat) tailMat.emissiveIntensity = 4.0;
  tripLinesEl.classList.add("hidden");
  dualLineEl.classList.add("hidden");

  let flashOp = 0.0;
  let flashCol = "#ffffff";

  // Smooth fade-in (0.0-1.2s) and fade-out (43.4-45.0s) synced to MP3 fades
  let fadeOp = 0.0;
  if (t < 1.15) fadeOp = 1.0 - smoothstep(t / 1.15);
  else if (t > DUR - 1.55) fadeOp = smoothstep((t - (DUR - 1.55)) / 1.55);
  fadeEl.style.opacity = fadeOp.toFixed(3);

  renderer.setScissorTest(false);
  renderer.setViewport(0, 0, wPx, hPx);

  // =========================================================================
  // BAR-BY-BAR CHOREOGRAPHY (ZERO REPEATED TRANSITIONS!)
  // =========================================================================
  if (barIdx === 0) {
    // BAR 00: Pitch-black awakening + moving overhead key light sweep + sequential DRL ignition
    setWorldMood("dark", 0.20 + 0.55 * smoothstep(u), false);
    keyLight.position.set(-1.5, 4.5, lerp(3.2, -2.5, u));
    const drl = smoothstep((u - 0.42) / 0.25);
    if (drlMat) drlMat.emissiveIntensity = 4.4 * drl;
    if (amberMat) amberMat.emissiveIntensity = 3.5 * smoothstep((u - 0.62) / 0.22);
    setCamBlender(lerpB([-5.7, -6.9, 1.08], [-6.2, -7.2, 1.18], u), [0, -0.1, 0.48], 62, 0, fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 1) {
    // BAR 01: Macro Headlight -> Beat 4 Dive straight INTO glowing white DRL lens (Optical Iris Flash!)
    keyLight.position.set(-5.0, 5.6, 4.8);
    setWorldMood("dark", 0.82, false);
    const dive = u > 0.72 ? expoIn((u - 0.72) / 0.28) : 0;
    const glide = smoothstep(Math.min(1, u / 0.72));
    const eyeBase = lerpB([-1.95, -3.50, 0.34], [-1.35, -3.15, 0.34], glide);
    const eyeFinal = lerpB(eyeBase, [-0.72, -2.28, 0.31], dive);
    setCamBlender(eyeFinal, [-0.62, -2.14, 0.30], lerp(64, 38, dive), lerp(-2, 5, dive), fullAspect);
    flashOp = Math.pow(dive, 1.6) * 0.96;
    renderer.render(scene, camera);
  }
  else if (barIdx === 2) {
    // BAR 02: Emerge from white DRL iris -> Diagonal Cyan Pure-Quad Laser Wireframe Wipe!
    setWorldMood("dark", 0.92, false);
    flashOp = Math.pow(1 - clamp01(u / 0.16), 2.0) * 0.85;
    const scanZ = lerp(2.65, -2.65, smoothstep(u));
    clipPbr.set(new THREE.Vector3(0, 0, 1), -scanZ);
    clipWire.set(new THREE.Vector3(0, 0, -1), scanZ);
    setWires(true, 0.85);
    laserGroup.visible = u > 0.02 && u < 0.96;
    laserGroup.position.z = scanZ;
    setCamBlender(lerpB([-4.2, -4.4, 1.45], [-4.8, 1.2, 1.55], smoothstep(u)), [0, -0.2, 0.56], 52, lerp(-2, 2, u), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 3) {
    // BAR 03: 2+2 Beat Split — Beats 1-2 Vertical Whip-Down to Side Exhausts -> Beats 3-4 Wheel Spin Start!
    setWorldMood("dark", 0.95, true);
    if (u < 0.50) {
      const ul = u / 0.50;
      const whip = expoOut(ul);
      setCamBlender(lerpB([-2.4, -0.90, 1.35], [-2.15, -0.90, 0.24], whip), [-0.88, -0.90, 0.22], 66, lerp(-6, 2, whip), fullAspect);
    } else {
      const ul = (u - 0.50) / 0.50;
      const sr = whipEnd(ul, 0.45);
      const ang = lerp(-0.35, 0.35, sr);
      setCamBlender([-0.848 - 1.85 * Math.cos(ang), -1.44 - 1.85 * Math.sin(ang), 0.36], [-0.848, -1.44, 0.34], 66, 0, fullAspect);
    }
    renderer.render(scene, camera);
  }
  else if (barIdx === 4) {
    // BAR 04: BREAK 1 — Vertigo Hitchcock Dolly-Zoom Compression (32mm -> 84mm) + Dramatic Dim!
    setWorldMood("dark", lerp(0.75, 0.22, u), true);
    const uz = smoothstep(u);
    const distZ = lerp(2.55, 6.45, uz);
    setCamBlender([0, -2.35 - distZ, lerp(0.34, 0.48, uz)], [0, -1.65, 0.36], lerp(32, 84, uz), 0, fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 5) {
    // BAR 05: DROP 1 HERO — Neon Night Tunnel + Ultra-Low Speed-Ramp Front 3/4 (-6 deg Dutch Roll)!
    setWorldMood("neon", 1.15, true);
    flashOp = Math.pow(1 - clamp01(u / 0.14), 2.2) * 0.65;
    const sr = speedRamp(u, 0.22, 0.22);
    const ang = lerp(-0.78, -0.46, sr), rad = lerp(7.0, 6.1, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(0.42, 0.72, sr)], [0, -0.15, 0.48], 52, lerp(-6, -2, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 6) {
    // BAR 06: Seamless Horizontal Whip-Pan Carry (22cm Ground Skim Left->Right along entire flank!)
    setWorldMood("neon", 1.12, true);
    const sr = speedRamp(u, 0.25, 0.22);
    setCamBlender(lerpB([-3.1, -1.95, 0.28], [-3.3, 1.55, 0.48], sr), lerpB([-0.88, -1.2, 0.28], [-0.88, 1.2, 0.46], sr), 52, lerp(4, -3.5, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 7) {
    // BAR 07: Upward Soaring Crane Whip-Roll banking over Glass Canopy & Flying Buttresses!
    setWorldMood("neon", 1.15, true);
    const sr = whipEnd(u, 0.50);
    const ang = lerp(-0.85, -2.35, sr), rad = lerp(6.2, 5.6, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(2.9, 1.35, sr)], [0, 0.15, 0.56], 50, lerp(-14, 16, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 8) {
    // BAR 08: BILIBILI 3-COLUMN BEAT TRIPTYCH! Beats 1, 2, 3 slam panels -> Beat 4 fuses full widescreen!
    setWorldMood("neon", 1.15, true);
    const beatNum = Math.floor(u * 4); // 0, 1, 2, 3
    if (beatNum < 3) {
      tripLinesEl.classList.remove("hidden");
      renderer.setScissorTest(true);
      const colW = Math.floor(wPx / 3);
      const colAsp = colW / Math.max(1, hPx);
      // Clear background black
      renderer.setViewport(0, 0, wPx, hPx);
      renderer.setScissor(0, 0, wPx, hPx);
      renderer.setClearColor(0x05070c, 1);
      renderer.clear();

      // Panel 1 (Beat 1+): Front Headlight DRL Macro
      renderer.setViewport(0, 0, colW, hPx);
      renderer.setScissor(0, 0, colW, hPx);
      setCamBlender(lerpB([-1.85, -3.55, 0.36], [-1.55, -3.45, 0.38], u), [-0.62, -2.14, 0.30], 42, -3, colAsp);
      renderer.render(scene, camera);

      // Panel 2 (Beat 2+): Swan-Neck Carbon Rear Wing Macro
      if (beatNum >= 1) {
        renderer.setViewport(colW, 0, colW, hPx);
        renderer.setScissor(colW, 0, colW, hPx);
        setCamBlender(lerpB([2.15, 3.35, 1.48], [1.85, 3.05, 1.28], u), [0.15, 2.08, 1.08], 42, 3, colAsp);
        renderer.render(scene, camera);
      }
      // Panel 3 (Beat 3+): 6-Fin Rear Diffuser + FIA Rainlight Macro
      if (beatNum >= 2) {
        renderer.setViewport(colW * 2, 0, wPx - colW * 2, hPx);
        renderer.setScissor(colW * 2, 0, wPx - colW * 2, hPx);
        setCamBlender(lerpB([-0.8, 4.8, 0.32], [0.8, 4.6, 0.38], u), [0, 2.25, 0.44], 38, 0, colAsp);
        renderer.render(scene, camera);
      }
      renderer.setScissorTest(false);
    } else {
      // Beat 4: Fuses into Full-Width Rear 3/4 Impact!
      flashOp = Math.pow(1 - clamp01((u - 0.75) / 0.12), 2.0) * 0.45;
      setCamBlender([4.6, 5.2, 0.88], [0, 0.25, 0.52], 52, 4, fullAspect);
      renderer.render(scene, camera);
    }
  }
  else if (barIdx === 9 || barIdx === 10) {
    // BARS 09-10: CONTINUOUS 2-BAR ONE-TAKE (4.31s) with Beat-5 Internal Speed-Ramp Dive into Crimson Tailbar!
    setWorldMood("neon", 1.10, true);
    const u2 = clamp01((t - barTime(9)) / (2 * BAR));
    if (u2 < 0.50) {
      // Bar 09: Graceful low rear-right to dead-rear sweep
      const s = smoothstep(u2 / 0.50);
      const ang = lerp(0.75, 0.08, s), rad = lerp(6.8, 5.4, s);
      setCamBlender([rad * Math.sin(ang), rad * Math.cos(ang) + 0.3, lerp(0.95, 0.38, s)], [0, 1.2, 0.50], 54, lerp(3, 0, s), fullAspect);
    } else {
      // Bar 10 (Beat 5!): Speed-ramp surge straight into glowing ruby horizon lightbar & rear diffuser!
      const s = speedRamp((u2 - 0.50) / 0.50, 0.20, 0.18);
      setCamBlender(lerpB([0.4, 5.7, 0.38], [-0.95, 3.85, 0.46], s), [0, 2.22, 0.48], lerp(54, 62, s), lerp(0, -4, s), fullAspect);
      if (u2 > 0.90) {
        flashCol = "#ff1428";
        flashOp = smoothstep((u2 - 0.90) / 0.10) * 0.65;
      }
    }
    renderer.render(scene, camera);
  }
  else if (barIdx === 11) {
    // BAR 11: 90° TRUE BIRD'S-EYE TOP-DOWN ROTATING SILHOUETTE SPIN (Showcases GR GT3 Long-Hood Planform!)
    setWorldMood("neon", 1.15, true);
    flashCol = "#ff1428";
    flashOp = Math.pow(1 - clamp01(u / 0.12), 2.0) * 0.45;
    const sr = whipEnd(u, 0.55);
    const rotDeg = lerp(0, 90, sr);
    const hZ = lerp(8.2, 7.2, sr);
    setCamBlender([0.001, -0.05, hZ], [0, -0.05, 0.45], 50, rotDeg, fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 12) {
    // BAR 12: BREAK 2 — Zero-G 80-Part Exploded CAD Slow-Motion + Glowing Cyan Pure-Quad Wireframe Overlay!
    setWorldMood("dark", 1.15, false);
    const expAmt = u < 0.84 ? 0.72 * expoOut(u / 0.72) : 0.72 * (1 - smoothstep((u - 0.84) / 0.16));
    setExplode(expAmt);
    setWires(true, 0.48 * Math.sin(Math.PI * u));
    const ang = lerp(-0.92, -0.48, u), rad = lerp(8.2, 7.5, u);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(2.1, 1.55, u)], [0, 0, 0.65], 48, lerp(-2, 2, u), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 13) {
    // BAR 13: DROP 2 CLIMAX — SLAM REASSEMBLY + SHOCK PURE-WHITE HIGH-KEY GALLERY WORLD FLIP + CRIMSON LIVERY!
    setWorldMood("white", 1.0, false);
    setLivery("crimson");
    flashOp = Math.pow(1 - clamp01(u / 0.16), 2.0) * 0.88;
    const sr = speedRamp(u, 0.22, 0.22);
    const ang = lerp(0.55, 0.90, sr), rad = lerp(6.7, 6.0, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(0.48, 0.88, sr)], [0, -0.15, 0.48], 52, lerp(5, 1.5, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 14) {
    // BAR 14: Pure White Gallery — REAL-TIME DIAGONAL SCISSOR LIVERY WIPE (Crimson Red -> Stealth Obsidian Black!)
    setWorldMood("white", 1.0, false);
    const sr = smoothstep(u);
    const ang = lerp(-0.95, -0.52, sr), rad = lerp(7.2, 6.2, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(2.55, 1.05, sr)], [0, -0.10, 0.48], 52, lerp(-4, 1, sr), fullAspect);

    // Dual-pass horizontal/wipe scissor reveal so you literally see Stealth Obsidian slicing over Crimson Red!
    const splitX = Math.floor(wPx * smoothstep((u - 0.12) / 0.72));
    renderer.setScissorTest(true);
    // Left portion: Stealth Obsidian Black (the new livery wiping across!)
    if (splitX > 0) {
      setLivery("stealth");
      renderer.setScissor(0, 0, splitX, hPx);
      renderer.render(scene, camera);
    }
    // Right portion: Gazoo Crimson Red
    if (splitX < wPx) {
      setLivery("crimson");
      renderer.setScissor(splitX, 0, wPx - splitX, hPx);
      renderer.render(scene, camera);
    }
    renderer.setScissorTest(false);
  }
  else if (barIdx === 15) {
    // BAR 15: 4× 1-BEAT STACCATO POWER BURST (0.54s EACH!) in Golden-Amber Sunset Architectural Studio!
    setWorldMood("gold", 1.05, true);
    setLivery("silver");
    const sub = Math.min(3, Math.floor(u * 4));
    const su = (u * 4) - sub;
    flashCol = "#ffdfb0";
    flashOp = Math.pow(1 - clamp01(su / 0.22), 2.0) * 0.30;
    if (sub === 0) {
      setCamBlender(lerpB([-1.85, -3.45, 0.35], [-1.55, -3.35, 0.38], su), [-0.55, -2.18, 0.30], 62, -4, fullAspect);
    } else if (sub === 1) {
      setCamBlender(lerpB([-1.55, -2.25, 1.15], [-1.25, -1.45, 1.25], su), [0, -1.25, 0.68], 60, 4, fullAspect);
    } else if (sub === 2) {
      setCamBlender(lerpB([2.1, 3.2, 1.45], [1.8, 2.8, 1.22], su), [0.15, 2.08, 1.06], 62, -4, fullAspect);
    } else {
      setCamBlender(lerpB([-1.0, 4.9, 0.30], [0.8, 4.7, 0.36], su), [0, 2.25, 0.44], 54, 3, fullAspect);
    }
    renderer.render(scene, camera);
  }
  else if (barIdx === 16) {
    // BAR 16: 2+2 Beat Axial Wheel-Hub Match-Cut (Front Spinning Hot Rotor -> Rear Spinning Hot Rotor!)
    setWorldMood("gold", 1.0, true);
    setLivery("silver");
    for (const rm of rotorMats) rm.emissiveIntensity = 3.2;
    if (u < 0.50) {
      const ul = u / 0.50;
      setCamBlender(lerpB([-2.55, -1.62, 0.35], [-2.42, -1.28, 0.37], ul), [-0.848, -1.44, 0.34], 64, -3, fullAspect);
    } else {
      const ul = (u - 0.50) / 0.50;
      flashOp = Math.pow(1 - clamp01(ul / 0.16), 2.0) * 0.35;
      setCamBlender(lerpB([-2.65, 1.12, 0.37], [-2.52, 1.46, 0.39], ul), [-0.858, 1.30, 0.36], 64, 3, fullAspect);
    }
    renderer.render(scene, camera);
  }
  else if (barIdx === 17) {
    // BAR 17: DUAL HORIZONTAL SPLIT-SCREEN (Top: Pearl White Side Profile Pan | Bottom: Silver Rear 3/4 Rush!)
    setWorldMood("gold", 1.0, true);
    dualLineEl.classList.remove("hidden");
    const halfH = Math.floor(hPx / 2);
    const halfAsp = wPx / Math.max(1, halfH);
    renderer.setScissorTest(true);

    // Top Strip: Frozen Pearl White Full Side-Profile High-Speed Pan
    setLivery("pearl");
    renderer.setViewport(0, halfH, wPx, hPx - halfH);
    renderer.setScissor(0, halfH, wPx, hPx - halfH);
    setCamBlender(lerpB([-11.2, -0.75, 0.56], [-11.2, 0.75, 0.62], u), [0, 0, 0.50], 54, 0, halfAsp);
    renderer.render(scene, camera);

    // Bottom Strip: Liquid Titanium Rear-Right 3/4 Low Rush
    setLivery("silver");
    setWorldMood("twilight", 1.05, true);
    renderer.setViewport(0, 0, wPx, halfH);
    renderer.setScissor(0, 0, wPx, halfH);
    const ang = lerp(0.55, 0.85, u), rad = lerp(7.4, 6.6, u);
    setCamBlender([rad * Math.sin(ang), rad * Math.cos(ang), lerp(0.55, 0.88, u)], [0, 0.25, 0.52], 42, 4, halfAsp);
    renderer.render(scene, camera);
    renderer.setScissorTest(false);
  }
  else if (barIdx === 18 || barIdx === 19) {
    // BARS 18-19: CONTINUOUS 2-BAR GRAND FINALE (Hard Braking Glowing Discs -> Majestic Rising Hero Press Crane!)
    setWorldMood("twilight", 1.08, barIdx === 18);
    setLivery("silver");
    const u2 = clamp01((t - barTime(18)) / (2 * BAR));
    const glow = u2 < 0.65 ? 3.4 * Math.sin(Math.PI * (u2 / 0.65)) : 0;
    for (const rm of rotorMats) rm.emissiveIntensity = glow;

    if (u2 < 0.50) {
      const s = smoothstep(u2 / 0.50);
      const ang = lerp(2.2, 0.75, s), rad = lerp(7.1, 6.6, s);
      setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(0.68, 0.95, s)], [0, 0, 0.48], 54, lerp(3.5, 0, s), fullAspect);
    } else {
      const s = smoothstep((u2 - 0.50) / 0.50);
      const ang = lerp(-0.56, -0.74, s), rad = lerp(6.6, 7.5, s);
      setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(0.65, 1.48, s)], [0, -0.06, 0.48], 58, 0, fullAspect);
    }
    renderer.render(scene, camera);
  }
  else {
    // BAR 20: Final Dead-Centered Predator Silhouette Hold & Smooth Lights-Out Fade-Out!
    const dim = 1.0 - smoothstep((u - 0.15) / 0.72);
    setWorldMood("dark", 0.55 * dim, false);
    const ledDim = 1.0 - smoothstep((u - 0.72) / 0.26);
    if (drlMat) drlMat.emissiveIntensity = 4.2 * ledDim;
    if (amberMat) amberMat.emissiveIntensity = 3.5 * ledDim;
    setCamBlender(lerpB([0, -6.5, 0.60], [0, -7.1, 0.66], smoothstep(u)), [0, -0.65, 0.44], 66, 0, fullAspect);
    renderer.render(scene, camera);
  }

  flashEl.style.background = flashCol;
  flashEl.style.opacity = clamp01(flashOp).toFixed(3);

  updateHudUI(t, barIdx, u);
}

// ============================================================================
// 6. UI Timeline, Transport Controls & Audio-Locked Playback Loop
// ============================================================================
const audio = document.getElementById("bgm-audio");
const btnPlay = document.getElementById("btn-play");
const bigPlay = document.getElementById("big-play-overlay");
const timeReadout = document.getElementById("time-readout");
const scrubWrap = document.getElementById("scrub-wrap");
const scrubFill = document.getElementById("scrub-fill");
const scrubHead = document.getElementById("scrub-head");
const barsStrip = document.getElementById("bars-strip");
const beatDots = Array.from(document.querySelectorAll("#beat-dots .b-dot"));

const barChips = [];
function buildBarsStrip() {
  barsStrip.innerHTML = "";
  for (const item of BAR_PLAN) {
    const btn = document.createElement("button");
    btn.className = `bar-chip ${item.cls}`;
    btn.title = `Bar ${item.b} (${(item.b === 0 ? 0 : barTime(item.b)).toFixed(2)}s) · ${item.title}`;
    btn.innerHTML = `<span class="chip-num">B${String(item.b).padStart(2, "0")}</span><span class="chip-tag">${item.chip}</span>`;
    btn.addEventListener("click", () => {
      const targetT = item.b === 0 ? 0.0 : barTime(item.b) + 0.01;
      seekTo(targetT);
    });
    barsStrip.appendChild(btn);
    barChips.push(btn);
  }
}

let lastBarUi = -1;
function updateHudUI(t, barIdx, u) {
  timeReadout.textContent = `${t.toFixed(2).padStart(5, "0")}s / ${DUR.toFixed(2)}s`;
  const pct = (t / DUR) * 100;
  scrubFill.style.width = `${pct}%`;
  scrubHead.style.left = `${pct}%`;

  const beatInBar = Math.min(3, Math.floor(u * 4));
  beatDots.forEach((d, idx) => d.classList.toggle("active", idx === beatInBar));

  if (barIdx !== lastBarUi) {
    lastBarUi = barIdx;
    const p = BAR_PLAN[barIdx];
    document.getElementById("hud-act").textContent = p.act;
    document.getElementById("hud-bar").textContent = `BAR ${String(p.b).padStart(2, "0")} / 20`;
    document.getElementById("hud-title").textContent = p.title;
    document.getElementById("hud-trans").textContent = `转场手法：${p.trans}`;
    document.getElementById("hud-mood").textContent = p.mood;
    barChips.forEach((c, idx) => c.classList.toggle("active", idx === barIdx));
  }
}

let isPlaying = false;
let currentT = 0.0;
let isLoaded = false;

function seekTo(tSec) {
  currentT = clamp(tSec, 0, DUR);
  if (audio.readyState >= 1) {
    audio.currentTime = currentT;
  }
  if (isLoaded) renderDirectorCutAt(currentT);
}

async function togglePlay() {
  if (!isLoaded) return;
  if (!isPlaying) {
    if (currentT >= DUR - 0.15) seekTo(0);
    bigPlay.classList.add("hidden");
    try {
      audio.currentTime = currentT;
      await audio.play();
      isPlaying = true;
      btnPlay.textContent = "⏸ 暂停 (Space)";
    } catch (err) {
      console.warn("Audio play blocked:", err);
    }
  } else {
    audio.pause();
    isPlaying = false;
    btnPlay.textContent = "▶ 播放 (Space)";
  }
}

btnPlay.addEventListener("click", togglePlay);
bigPlay.addEventListener("click", togglePlay);
document.getElementById("btn-restart").addEventListener("click", async () => {
  seekTo(0);
  if (!isPlaying) await togglePlay();
});
document.getElementById("btn-prev-bar").addEventListener("click", () => {
  const prev = Math.max(0, lastBarUi - 1);
  seekTo(prev === 0 ? 0 : barTime(prev) + 0.01);
});
document.getElementById("btn-next-bar").addEventListener("click", () => {
  const next = Math.min(20, lastBarUi + 1);
  seekTo(barTime(next) + 0.01);
});

const sliderVol = document.getElementById("slider-vol");
audio.volume = 0.85;
sliderVol.addEventListener("input", () => { audio.volume = Number(sliderVol.value) / 100; });

const chkLoop = document.getElementById("chk-loop");
audio.addEventListener("ended", () => {
  if (chkLoop.checked) {
    seekTo(0);
    audio.play();
  } else {
    isPlaying = false;
    btnPlay.textContent = "▶ 重播 (Space)";
    bigPlay.classList.remove("hidden");
  }
});

// Scrubber drag
let draggingScrub = false;
function scrubFromEvent(e) {
  const rect = scrubWrap.getBoundingClientRect();
  const frac = clamp01((e.clientX - rect.left) / rect.width);
  seekTo(frac * DUR);
}
scrubWrap.addEventListener("pointerdown", (e) => { draggingScrub = true; scrubFromEvent(e); });
window.addEventListener("pointermove", (e) => { if (draggingScrub) scrubFromEvent(e); });
window.addEventListener("pointerup", () => { draggingScrub = false; });

// Clean Cinema Mode (H key or button)
const btnClean = document.getElementById("btn-clean-mode");
function toggleCleanMode() {
  document.body.classList.toggle("clean-mode");
  btnClean.classList.toggle("active", document.body.classList.contains("clean-mode"));
  setTimeout(resizeRenderer, 260);
}
btnClean.addEventListener("click", toggleCleanMode);

window.addEventListener("keydown", (e) => {
  if (e.code === "Space") { e.preventDefault(); togglePlay(); }
  else if (e.key === "h" || e.key === "H") { toggleCleanMode(); }
  else if (e.key === "ArrowRight") { document.getElementById("btn-next-bar").click(); }
  else if (e.key === "ArrowLeft") { document.getElementById("btn-prev-bar").click(); }
});

function resizeRenderer() {
  const rect = frameEl.getBoundingClientRect();
  const w = Math.max(320, Math.round(rect.width));
  const h = Math.max(140, Math.round(rect.height));
  renderer.setSize(w, h, false);
  if (isLoaded) renderDirectorCutAt(currentT);
}
window.addEventListener("resize", resizeRenderer);

// ============================================================================
// 7. Load Assets & Start Audio-Synced Animation Loop
// ============================================================================
async function init() {
  buildBarsStrip();
  resizeRenderer();

  const ASSET_VER = "144";
  const statusEl = document.getElementById("loader-status");
  statusEl.textContent = "加载纯四边面拓扑元数据与线框...";
  const meta = await (await fetch(`./models/model_metadata.json?v=${ASSET_VER}`)).json();
  const wireBuf = await (await fetch(`./models/quad_wires.bin?v=${ASSET_VER}`)).arrayBuffer();
  const wireFloats = new Float32Array(wireBuf);

  const recMap = new Map();
  for (const p of meta.parts) {
    let wireLine = null;
    if (p.subdFloatCount > 0) {
      const slice = wireFloats.subarray(p.subdFloatOffset, p.subdFloatOffset + p.subdFloatCount);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.BufferAttribute(slice, 3));
      wireLine = new THREE.LineSegments(geo, wireMat);
      wireLine.visible = false;
      wireGroup.add(wireLine);
    }
    const rec = { meta: p, meshNodes: [], wireLine };
    recMap.set(p.name, rec);
    partList.push(rec);
  }

  statusEl.textContent = "载入 Aether GT-V8 细分曲面模型 (GLB)...";
  const gltf = await new Promise((res, rej) => new GLTFLoader().load(`./models/aether_gt_v8.glb?v=${ASSET_VER}`, res, undefined, rej));
  carGroup.add(gltf.scene);
  gltf.scene.updateMatrixWorld(true);

  const matCache = new Map();
  gltf.scene.traverse((node) => {
    if (!node.isMesh) return;
    node.castShadow = true;
    node.receiveShadow = true;
    const key = node.material ? node.material.uuid : "def";
    if (!matCache.has(key)) matCache.set(key, upgradeMat(node.material));
    node.material = matCache.get(key);

    const cands = [node.name, node.parent ? node.parent.name : "", node.name.replace(/_Mesh$/, "")];
    let rec = null;
    for (const c of cands) { if (recMap.has(c)) { rec = recMap.get(c); break; } }
    if (rec) {
      const targetObj = (node.parent && node.parent.name === rec.meta.name && !node.parent.isScene) ? node.parent : node;
      if (!rec.meshNodes.some((m) => m.obj === targetObj)) {
        const pq = new THREE.Quaternion();
        if (targetObj.parent) targetObj.parent.getWorldQuaternion(pq);
        rec.meshNodes.push({ obj: targetObj, origPos: targetObj.position.clone(), parentInvQuat: pq.invert() });

        const sc = rec.meta.subCollection || "";
        if (sc.startsWith("Wheel_") && !rec.meta.name.startsWith("Brake_Caliper")) {
          spinWheels.push({ obj: targetObj, origQuat: targetObj.quaternion.clone(), isLeft: sc.includes("FL") || sc.includes("RL") });
        }
      }
    }
  });

  isLoaded = true;
  // Expose programmatic seek for QA testing
  window.__previzSeek = (t) => {
    bigPlay.classList.add("hidden");
    seekTo(t);
  };
  renderDirectorCutAt(11.6); // Attractive Drop 1 preview poster behind Big Play button!
  currentT = 0.0;
  updateHudUI(0.0, 0, 0.0);

  document.getElementById("loading-overlay").classList.add("fade-out");
  requestAnimationFrame(loop);
}

function loop() {
  requestAnimationFrame(loop);
  if (!isLoaded) return;
  if (isPlaying && !draggingScrub) {
    currentT = clamp(audio.currentTime, 0, DUR);
    renderDirectorCutAt(currentT);
  }
}

init().catch((err) => {
  console.error(err);
  document.getElementById("loader-status").textContent = `加载出错: ${err.message}`;
});
