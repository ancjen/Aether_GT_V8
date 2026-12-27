import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RGBELoader } from "three/addons/loaders/RGBELoader.js";

// ============================================================================
// 1. Exact Measured Music Grid (User MP3 25.0s -> 70.0s, 111.3571 BPM)
//    Strictly identical to approved v2 Director's Cut choreography & transitions!
// ============================================================================
const DUR = 45.000;
const BPM = 111.3571;
const BEAT = 60.0 / BPM;       // 0.538807 s
const BAR = 4.0 * BEAT;        // 2.155228 s
const T_BAR0 = 0.1290;
const barTime = (b) => T_BAR0 + b * BAR;

// Blender Z-up (x, y, z) -> Three.js Y-up (x, z, -y)
const b2gl = (x, y, z) => new THREE.Vector3(x, z, -y);

// Math & Speed-Ramp Curves (strictly identical to v2)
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
  const sensorH = 36.0 / (1920 / 804);
  return 2 * Math.atan(sensorH / (2 * lensMm)) * (180 / Math.PI);
}

// ============================================================================
// 2. 21-Bar Zero-Repetition Director's Cut v3.2 Blueprint (142-Part Car + CC0 PBR 3D Worlds!)
// ============================================================================
const BAR_PLAN = [
  { b: 0,  act: "ACT I · 勒芒风洞机库", cls: "act-1", chip: "机库唤醒", mood: "GT3 厂队风洞机库", title: "勒芒风洞机库六角灯阵唤醒 · Cyber-Hook 点亮", trans: "黑场淡入 + 机库顶置六角灯阵扫光" },
  { b: 1,  act: "ACT I · 勒芒风洞机库", cls: "act-1", chip: "大灯虹膜", mood: "GT3 厂队风洞机库", title: "密封矩阵大灯微距贴近 → 俯冲进日行灯白光", trans: "大灯光学闪白虹膜穿镜（Iris Dive）" },
  { b: 2,  act: "ACT I · 勒芒风洞机库", cls: "act-1", chip: "激光拓扑", mood: "机库 CAD 蓝图扫描", title: "100% 纯四边面激光扫描铸造金属车身", trans: "白光析出 → 斜向青色激光线框擦除（Laser Wipe）" },
  { b: 3,  act: "ACT I · 勒芒风洞机库", cls: "act-1", chip: "侧排→轮毂", mood: "GT3 厂队风洞机库", title: "2+2 拍：竖向甩镜侧排 → 20 辐轮毂起转", trans: "竖向甩镜下切（Whip Down）→ 轮毂起转匹配" },
  { b: 4,  act: "ACT I · BREAK 1", cls: "act-1", chip: "希区柯克", mood: "机库暗调蓄力", title: "★ BREAK 1：正脸鲨鱼鼻希区柯克变焦", trans: "32mm→84mm 推拉反向变焦（Vertigo Dolly-Zoom）" },

  { b: 5,  act: "ACT II · DROP 1", cls: "act-2", chip: "湾岸DROP1", mood: "东京湾岸 C1 雨夜高速", title: "★ DROP 1：冲入东京湾岸 C1 雨夜高架贴地飞行", trans: "重拍闪白爆发 + -6° 荷式倾斜曲线变速" },
  { b: 6,  act: "ACT II · 湾岸夜高速", cls: "act-2", chip: "横向甩镜", mood: "东京湾岸 C1 雨夜高速", title: "22cm 贴地横移：并线高架车流与赛博霓虹高楼", trans: "左→右同向横向甩镜无缝承接（Whip-Pan Carry）" },
  { b: 7,  act: "ACT II · 湾岸夜高速", cls: "act-2", chip: "鹤式滚转", mood: "东京湾岸 C1 雨夜高速", title: "高空鹤式翻滚掠过全内饰座舱与湾岸绿色路牌龙门架", trans: "向上鹤式滚转运镜（Crane Whip-Roll）" },
  { b: 8,  act: "ACT II · 湾岸夜高速", cls: "act-2", chip: "三格分屏", mood: "湾岸三联屏爆破", title: "★ 3 联竖屏踩拍砸入（密封大灯 · 尾翼 · 扩散器）", trans: "第 1·2·3 拍逐格砸入三联分屏 → 第 4 拍合屏" },
  { b: 9,  act: "ACT II · 湾岸夜高速", cls: "act-2", chip: "长镜环绕①", mood: "东京湾岸 C1 雨夜高速", title: "2 小节一镜到底（前段）：湿滑沥青与东京塔夜色环绕", trans: "打破 1 小节定式：4.3s 长镜呼吸环绕" },
  { b: 10, act: "ACT II · 湾岸夜高速", cls: "act-2", chip: "长镜变速②", mood: "东京湾岸 C1 雨夜高速", title: "2 小节一镜到底（后段）：第 5 拍加速俯冲红尾灯", trans: "小节内曲线加速甩入贯穿深红尾灯与钛排" },
  { b: 11, act: "ACT II · 湾岸夜高速", cls: "act-2", chip: "90°上帝俯旋", mood: "三车道飞驰俯拍", title: "90° 垂直上帝视角旋转俯拍（三车道标线疾驰）", trans: "尾灯闪红 → 垂直 90° 旋转俯拍切入断拍" },

  { b: 12, act: "ACT III · BREAK 2", cls: "act-1", chip: "152件拆解", mood: "风洞机库蓝图拆解", title: "★ BREAK 2：152 部件零重力拆解（V8 引擎·防滚架·全内饰）", trans: "拍手断拍子弹时间展开 → 最后 4 帧暴力合拢" },
  { b: 13, act: "ACT III · DROP 2", cls: "act-3-white", chip: "水景馆红漆!", mood: "安藤忠雄日光水景馆", title: "★ DROP 2 世界翻转：清水混凝土+原木+水景馆 + 绯红漆", trans: "合体暴击 + 暗夜→日光水景建筑反转（High-Key Flip）" },
  { b: 14, act: "ACT III · 日光水景馆", cls: "act-3-white", chip: "斜切换漆", mood: "安藤忠雄日光水景馆", title: "洞石水景与雪松格栅映衬：光刃一刀切黑曜石涂装", trans: "实景斜向擦除换色（Diagonal Livery Wipe）" },
  { b: 15, act: "ACT III · 跨海日落桥", cls: "act-3-gold", chip: "4连1拍快切", mood: "黄金落日跨海斜拉桥", title: "★ 4×1 拍极速特写连击（落日斜拉索与海岸山影）", trans: "0.54s 单拍高密爆破快切（Staccato Burst）" },
  { b: 16, act: "ACT III · 跨海日落桥", cls: "act-3-gold", chip: "轮毂轴匹配", mood: "黄金落日跨海斜拉桥", title: "2+2 拍同轴轮毂匹配：前烧红刹车盘 → 后宽体轮毂", trans: "轮毂中心零位移同轴匹配（Axial Match-Cut）" },
  { b: 17, act: "ACT III · 跨海日落桥", cls: "act-3-gold", chip: "上下双分屏", mood: "落日斜拉桥→电光暮光", title: "上下宽银幕双分屏：跨海大桥哑光柏油追拍 × 暮光后 3/4", trans: "水平双画面分屏同频运镜（Dual Split-Screen）" },
  { b: 18, act: "ACT III · 暮光跨海桥", cls: "act-3-twilight", chip: "制动烧红①", mood: "电光暮光跨海斜拉桥", title: "2 小节终章长镜（前段）：回归钛银 + 暮光桥塔港湾灯火制动", trans: "满屏回归 + 双盘炽热发红大力制动环绕" },
  { b: 19, act: "ACT III · 暮光跨海桥", cls: "act-3-twilight", chip: "升格鹤拍②", mood: "电光暮光跨海斜拉桥", title: "2 小节终章长镜（后段）：刹停于巨型灯塔斜拉桥下升格定格", trans: "制动刹停 → 慢动作升格鹤式主视揭幕" },
  { b: 20, act: "ACT III · 机库熄灯", cls: "act-3-twilight", chip: "剪影淡出", mood: "风洞机库熄灯收尾", title: "正脸居中定格 → 风洞机库熄灯仅留日行灯随乐淡出", trans: "居中定格熄灯 + 同步原曲平滑黑场淡出" },
];

// ============================================================================
// 3. Renderer, Cloud-Banded Atmospheric SkyDome Shader & Poly Haven HDRI Probes
// ============================================================================
const canvas = document.getElementById("webgl");
const frameEl = document.getElementById("cinema-frame");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.08;
renderer.localClippingEnabled = true;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.setScissorTest(false);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(32, 1920 / 804, 0.05, 520);

// --- Atmospheric SkyDome Shader with Soft Procedural Layered Cloud Wisps & Mie Solar Halo ---
const skyUniforms = {
  uTopColor:     { value: new THREE.Color(0x060912) },
  uMidColor:     { value: new THREE.Color(0x0d1528) },
  uHorizonColor: { value: new THREE.Color(0x16213c) },
  uGroundColor:  { value: new THREE.Color(0x04060c) },
  uCloudColor:   { value: new THREE.Color(0xffb478) },
  uCloudAlpha:   { value: 0.0 },
  uSunDir:       { value: new THREE.Vector3(0.95, 0.14, -0.15).normalize() },
  uSunColor:     { value: new THREE.Color(0xffaa44) },
  uSunHalo:      { value: 0.0 },
};

const skyMat = new THREE.ShaderMaterial({
  side: THREE.BackSide,
  depthWrite: false,
  fog: false,
  uniforms: skyUniforms,
  vertexShader: `
    varying vec3 vDir;
    void main() {
      vDir = normalize(position);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: `
    uniform vec3 uTopColor;
    uniform vec3 uMidColor;
    uniform vec3 uHorizonColor;
    uniform vec3 uGroundColor;
    uniform vec3 uCloudColor;
    uniform float uCloudAlpha;
    uniform vec3 uSunDir;
    uniform vec3 uSunColor;
    uniform float uSunHalo;
    varying vec3 vDir;

    float hash(vec2 p) {
      return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123);
    }
    float vnoise(vec2 p) {
      vec2 i = floor(p);
      vec2 f = fract(p);
      f = f * f * (3.0 - 2.0 * f);
      return mix(
        mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x),
        mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x),
        f.y
      );
    }
    float fbm(vec2 p) {
      float v = 0.0, a = 0.5;
      for (int k = 0; k < 4; k++) {
        v += a * vnoise(p);
        p = p * 2.03 + vec2(7.1, 3.7);
        a *= 0.5;
      }
      return v;
    }

    void main() {
      vec3 d = normalize(vDir);
      float h = d.y;
      vec3 col;
      if (h >= 0.0) {
        float t1 = smoothstep(0.0, 0.22, h);
        float t2 = smoothstep(0.18, 0.78, h);
        col = mix(uHorizonColor, uMidColor, t1);
        col = mix(col, uTopColor, t2);
      } else {
        col = mix(uHorizonColor, uGroundColor, smoothstep(0.0, -0.25, h));
      }

      // Soft stratified horizon cloud bands (sunset / daylight / twilight depth!)
      if (uCloudAlpha > 0.01 && h > 0.015) {
        vec2 cuv = d.xz / (h + 0.14) * vec2(1.15, 0.55);
        float c = fbm(cuv * 1.4 + vec2(2.3, -1.7));
        float band = smoothstep(0.42, 0.78, c) * smoothstep(0.015, 0.14, h) * (1.0 - smoothstep(0.32, 0.75, h));
        float sunLit = pow(max(0.0, dot(d, normalize(uSunDir))), 3.0);
        vec3 cCol = mix(uCloudColor * 0.72, uSunColor * 1.15, sunLit * 0.65);
        col = mix(col, cCol, band * uCloudAlpha);
      }

      // Atmospheric Mie solar glow
      if (uSunHalo > 0.001) {
        float cosA = max(0.0, dot(d, normalize(uSunDir)));
        float wideGlow = pow(cosA, 6.0) * 0.42 * uSunHalo;
        float tightGlow = pow(cosA, 56.0) * 0.95 * uSunHalo;
        float coreDisc = smoothstep(0.9978, 0.9994, cosA) * 1.35 * uSunHalo;
        col += uSunColor * (wideGlow + tightGlow + coreDisc);
      }
      gl_FragColor = vec4(col, 1.0);
    }
  `,
});
const skyDome = new THREE.Mesh(new THREE.SphereGeometry(260, 32, 20), skyMat);
scene.add(skyDome);

// --- Real CC0 Poly Haven HDRI Probes loaded asynchronously via RGBELoader + PMREMGenerator ---
const pmremGen = new THREE.PMREMGenerator(renderer);
pmremGen.compileEquirectangularShader();
const rgbeLoader = new RGBELoader();

const HDRI_ENVS = {
  dark: null,
  neon: null,
  white: null,
  gold: null,
  twilight: null,
};

async function loadHdriEnv(url) {
  const tex = await new Promise((res, rej) => rgbeLoader.load(url, res, undefined, rej));
  const envTex = pmremGen.fromEquirectangular(tex).texture;
  tex.dispose();
  return envTex;
}

// --- Real CC0 Poly Haven 1K PBR Texture Loader + Crisp Graphic Canvas Maps ---
const texLoader = new THREE.TextureLoader();
const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());

function loadTiledTex(url, isColor, repX = 1, repY = 1) {
  const t = texLoader.load(url);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(repX, repY);
  t.anisotropy = maxAniso;
  if (isColor) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

function loadPbrPack(name, repX = 1, repY = 1) {
  const base = `./assets/polyhaven/textures/${name}/${name}`;
  return {
    map: loadTiledTex(`${base}_diff.jpg`, true, repX, repY),
    normalMap: loadTiledTex(`${base}_nor_gl.jpg`, false, repX, repY),
    roughnessMap: loadTiledTex(`${base}_rough.jpg`, false, repX, repY),
  };
}

// 1. Authentic Tokyo Shuto Expressway C1 Overhead Green Signboard Graphic CanvasTexture!
function makeTokyoC1SignTex() {
  const c = document.createElement("canvas");
  c.width = 1024; c.height = 384;
  const ctx = c.getContext("2d");
  // Deep authentic Japanese expressway reflective green
  ctx.fillStyle = "#085a32";
  ctx.fillRect(0, 0, 1024, 384);
  // Crisp white rounded border
  ctx.strokeStyle = "#f1f8f4";
  ctx.lineWidth = 14;
  ctx.strokeRect(20, 20, 984, 344);
  // Red-orange C1 Ring Route shield badge
  ctx.fillStyle = "#d92b2b";
  ctx.fillRect(58, 56, 152, 110);
  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 6;
  ctx.strokeRect(58, 56, 152, 110);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 72px 'Segoe UI', Arial, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("C1", 134, 136);
  // Japanese + English Tokyo Bayshore / Shuto Route Labels
  ctx.textAlign = "left";
  ctx.font = "bold 74px 'Microsoft YaHei', 'Meiryo', sans-serif";
  ctx.fillText("都心環状線 · 湾岸線", 242, 128);
  ctx.font = "bold 44px 'Segoe UI', Arial, sans-serif";
  ctx.fillStyle = "#d9f7e6";
  ctx.fillText("SHIBUYA   GINZA   BAYSHORE   WANGAN", 246, 198);
  // Crisp downward lane arrows at bottom
  ctx.fillStyle = "#ffffff";
  for (const ax of [260, 560, 840]) {
    ctx.fillRect(ax - 14, 240, 28, 66);
    ctx.beginPath();
    ctx.moveTo(ax - 44, 296);
    ctx.lineTo(ax + 44, 296);
    ctx.lineTo(ax, 344);
    ctx.closePath();
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  return tex;
}

// 1b. Authentic Tokyo Shutoko Electronic LED Matrix Sign (ETC / C1 湾岸 / 60km/h)
function makeTokyoEtcSignTex() {
  const c = document.createElement("canvas");
  c.width = 768; c.height = 384;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#080a0e";
  ctx.fillRect(0, 0, 768, 384);
  ctx.strokeStyle = "#334155";
  ctx.lineWidth = 10;
  ctx.strokeRect(12, 12, 744, 360);
  // Purple ETC badge on left
  ctx.fillStyle = "#4c1d95";
  ctx.fillRect(36, 44, 210, 120);
  ctx.strokeStyle = "#e2e8f0";
  ctx.lineWidth = 5;
  ctx.strokeRect(36, 44, 210, 120);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 76px 'Segoe UI', Arial, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("ETC", 141, 130);
  // Glowing amber LED matrix advisory text
  ctx.fillStyle = "#ffb020";
  ctx.font = "bold 62px 'Microsoft YaHei', sans-serif";
  ctx.textAlign = "left";
  ctx.fillText("湾岸線 · 路面湿潤", 278, 126);
  ctx.fillStyle = "#38bdf8";
  ctx.font = "bold 52px 'Segoe UI', Arial, sans-serif";
  ctx.fillText("C1 BAYSHORE   EXPRESSWAY", 44, 248);
  ctx.fillStyle = "#ff3848";
  ctx.font = "bold 46px 'Segoe UI', Arial, sans-serif";
  ctx.fillText("RAIN CAUTION   >>>   OPEN ROAD", 44, 326);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  return tex;
}

// 1c. Authentic Vertical Tokyo Skyscraper Neon Kanji/Katakana Blade Sign Texture
function makeTokyoNeonBladeTex() {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 1024;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#070b16";
  ctx.fillRect(0, 0, 256, 1024);
  ctx.strokeStyle = "#38bdf8";
  ctx.lineWidth = 12;
  ctx.strokeRect(14, 14, 228, 996);
  ctx.fillStyle = "#0ea5e9";
  ctx.fillRect(28, 30, 200, 96);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 52px 'Segoe UI', Arial, sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("TOKYO", 128, 96);
  const chars = ["首", "都", "高", "湾", "岸", "銀", "座"];
  chars.forEach((ch, idx) => {
    ctx.fillStyle = idx % 3 === 0 ? "#ff3b5c" : (idx % 3 === 1 ? "#38bdf8" : "#ffb830");
    ctx.font = "bold 96px 'Microsoft YaHei', 'Meiryo', sans-serif";
    ctx.fillText(ch, 128, 228 + idx * 116);
  });
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  return tex;
}

const TEX_WANGAN_ETC = makeTokyoEtcSignTex();
const TEX_WANGAN_NEON = makeTokyoNeonBladeTex();

// 2. Realistic Skyscraper Office Window Curtain Wall Emissive Grid (varied lit/unlit rooms!)
function makeSkyscraperWinTex(warmMode) {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 512;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#080b12";
  ctx.fillRect(0, 0, 512, 512);
  let seed = warmMode ? 9187 : 4421;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };
  const cols = 16, rows = 24;
  const cw = 512 / cols, ch = 512 / rows;
  for (let r = 0; r < rows; r++) {
    const floorLitBias = 0.25 + 0.55 * rnd();
    for (let col = 0; col < cols; col++) {
      const p = rnd();
      if (p < floorLitBias) {
        const bright = 0.35 + 0.65 * rnd();
        if (warmMode) {
          ctx.fillStyle = p < 0.14
            ? `rgba(140, 210, 255, ${bright.toFixed(2)})`
            : `rgba(255, ${Math.floor(175 + 55 * rnd())}, ${Math.floor(85 + 65 * rnd())}, ${bright.toFixed(2)})`;
        } else {
          ctx.fillStyle = p < 0.16
            ? `rgba(255, 200, 120, ${bright.toFixed(2)})`
            : `rgba(${Math.floor(130 + 90 * rnd())}, ${Math.floor(205 + 45 * rnd())}, 255, ${bright.toFixed(2)})`;
        }
        ctx.fillRect(col * cw + 4, r * ch + 4, cw - 8, ch - 8);
      } else {
        ctx.fillStyle = "#101622";
        ctx.fillRect(col * cw + 4, r * ch + 4, cw - 8, ch - 8);
      }
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = maxAniso;
  return tex;
}

// 3. Organic Wet Rain-Puddle Roughness Map for Tokyo Wangan Night Asphalt!
function makeRainPuddleRoughTex() {
  const c = document.createElement("canvas");
  c.width = 512; c.height = 512;
  const ctx = c.getContext("2d");
  // Damp tarmac base (roughness ~0.58)
  ctx.fillStyle = "rgb(148,148,148)";
  ctx.fillRect(0, 0, 512, 512);
  let s = 31337;
  const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
  // Dark organic glossy rain puddles (roughness ~0.07 -> rgb 18)
  for (let i = 0; i < 42; i++) {
    const x = rnd() * 512, y = rnd() * 512;
    const rx = 28 + rnd() * 88, ry = 18 + rnd() * 54;
    const g = ctx.createRadialGradient(x, y, 4, x, y, rx);
    g.addColorStop(0, "rgba(18,18,18,0.88)");
    g.addColorStop(0.65, "rgba(42,42,42,0.55)");
    g.addColorStop(1, "rgba(148,148,148,0.0)");
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(1.0, ry / rx);
    ctx.translate(-x, -y);
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(x, y, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.anisotropy = maxAniso;
  return tex;
}

// 4. Fine Anisotropic Water Wind-Ripple Normal Map (Pavilion mirror pools & Coastal ocean!)
function makeWaterRippleBumpTex(repX, repY) {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 256;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#808080";
  ctx.fillRect(0, 0, 256, 256);
  let s = 7711;
  const rnd = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; };
  for (let i = 0; i < 900; i++) {
    const v = Math.floor(105 + rnd() * 48);
    ctx.fillStyle = `rgb(${v},${v},${v})`;
    ctx.fillRect(rnd() * 256, rnd() * 256, 18 + rnd() * 42, 1.5 + rnd() * 2.5);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repX, repY);
  return tex;
}

// Shared Graphic PNG Textures (1:1 parity with Blender Cycles!)
const TEX_WANGAN_SIGN   = loadTiledTex("./assets/polyhaven/custom/tokyo_c1_sign.png?v=340", true, 1, 1);
TEX_WANGAN_SIGN.wrapS = TEX_WANGAN_SIGN.wrapT = THREE.ClampToEdgeWrapping;
const TEX_WIN_WARM      = loadTiledTex("./assets/polyhaven/custom/tokyo_win_warm.png?v=340", true, 1, 1);
const TEX_WIN_COOL      = loadTiledTex("./assets/polyhaven/custom/tokyo_win_cool.png?v=340", true, 1, 1);
const TEX_HANGAR_TELEM  = loadTiledTex("./assets/polyhaven/custom/hangar_telemetry_screen.png?v=340", true, 1, 1);
TEX_HANGAR_TELEM.wrapS = TEX_HANGAR_TELEM.wrapT = THREE.ClampToEdgeWrapping;
const TEX_RAIN_ROUGH    = makeRainPuddleRoughTex();
const TEX_POOL_BUMP     = makeWaterRippleBumpTex(6, 12);
const TEX_OCEAN_BUMP    = makeWaterRippleBumpTex(18, 18);

// Poly Haven CC0 PBR Packs (loaded lazily in init so exact UVs match physical scale!)
let PH_PACKS = null;

scene.fog = new THREE.FogExp2(0x070a14, 0.015);

// Tightly calibrated Directional Key Light Shadow Frustum (eliminates underbody ring-halo & acne!)
const keyLight = new THREE.DirectionalLight(0xfff7ed, 2.0);
keyLight.position.set(-5.0, 5.6, 4.8);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.camera.left = -3.2; keyLight.shadow.camera.right = 3.2;
keyLight.shadow.camera.top = 3.2; keyLight.shadow.camera.bottom = -3.2;
keyLight.shadow.camera.near = 1.0; keyLight.shadow.camera.far = 26.0;
keyLight.shadow.bias = -0.00015;
keyLight.shadow.normalBias = 0.028;
scene.add(keyLight);

// Soft Baked Ground Ambient-Occlusion Contact Shadow under Car Chassis (solid tire grounding!)
function makeContactShadowMesh() {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 512;
  const ctx = c.getContext("2d");
  const g = ctx.createRadialGradient(128, 256, 20, 128, 256, 124);
  g.addColorStop(0.0, "rgba(0,0,0,0.82)");
  g.addColorStop(0.62, "rgba(0,0,0,0.58)");
  g.addColorStop(0.86, "rgba(0,0,0,0.22)");
  g.addColorStop(1.0, "rgba(0,0,0,0.0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 512);
  const tex = new THREE.CanvasTexture(c);
  const m = new THREE.Mesh(
    new THREE.PlaneGeometry(2.45, 5.15),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0.78, depthWrite: false })
  );
  m.rotation.x = -Math.PI / 2;
  m.position.set(0, 0.005, 0.02);
  return m;
}
const carContactShadow = makeContactShadowMesh();
scene.add(carContactShadow);

const rimLight = new THREE.DirectionalLight(0x93c5fd, 1.6);
rimLight.position.set(5.4, 3.8, -5.2);
scene.add(rimLight);

const hemiLight = new THREE.HemisphereLight(0xdbeafe, 0x0f141e, 0.48);
scene.add(hemiLight);

// Laser Topology Scan Plane (Bar 02 — identical to v2)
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

// Clipping Planes for Diagonal Laser Wireframe Wipe (Bar 02)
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
// Sprung chassis pivot at vehicle CG / wheelbase midpoint (0, 0.42, 0.07 in Three.js Y-up):
// 01_Bodywork + 02_Cabin + 03_Aero_Kit + 04_Lights_LED attach inside sprungInner so the body
// physically heaves, pitches (squat/dive), and rolls while 05_Wheels_Tires stay planted on the tarmac!
const sprungPivot = new THREE.Group();
sprungPivot.position.set(0, 0.42, 0.07);
carGroup.add(sprungPivot);
const sprungInner = new THREE.Group();
sprungInner.position.set(0, -0.42, -0.07);
sprungPivot.add(sprungInner);

const wireGroup = new THREE.Group();
carGroup.add(wireGroup);

// ============================================================================
// 4. 4 Blender-Modeled 3D Environments Containers & Scrolling Tile Pools
// ============================================================================
const envRoot = new THREE.Group();
scene.add(envRoot);

const envHangarGroup = new THREE.Group();
const envWanganGroup = new THREE.Group();
const envPavilionGroup = new THREE.Group();
const envBridgeGroup = new THREE.Group();
envRoot.add(envHangarGroup, envWanganGroup, envPavilionGroup, envBridgeGroup);

const WANGAN_TILE_LEN = 24.0;
const WANGAN_TILES = [];

const BRIDGE_TILE_LEN = 36.0;
const BRIDGE_TILES = [];
let bridgeSunMesh = null;
const bridgeTowerLedMats = [];
const hangarLedMats = [];

function enhanceEnvMaterial(mat, envTag) {
  if (!mat) return mat;
  const n = mat.name || "";
  mat.clippingPlanes = [];

  // Bind genuine Poly Haven CC0 PBR Diffuse + Normal GL + Roughness maps per physical material!
  if (n.includes("Mat_Env_Hangar_EpoxyFloor")) {
    const p = PH_PACKS.concreteFloor;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.35, 0.35);
    mat.roughnessMap = p.roughnessMap;
    mat.color = new THREE.Color(0x3a404c);
    mat.metalness = 0.04;
    mat.roughness = 0.52;
    mat.envMapIntensity = 1.05;
  } else if (n.includes("Mat_Env_Asphalt_Wet")) {
    // Deep Midnight Obsidian Rain-Slicked Wet Tokyo Asphalt with vivid neon puddle streaks!
    const p = PH_PACKS.asphaltPit;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.85, 0.85);
    mat.roughnessMap = TEX_RAIN_ROUGH;
    mat.color = new THREE.Color(0x04060c);
    mat.metalness = 0.14;
    mat.roughness = 0.16;
    mat.envMapIntensity = 1.65;
  } else if (n.includes("Mat_Env_Wangan_SignETC")) {
    mat.map = TEX_WANGAN_ETC;
    mat.emissiveMap = TEX_WANGAN_ETC;
    mat.color = new THREE.Color(0xffffff);
    mat.emissive = new THREE.Color(0xffffff);
    mat.emissiveIntensity = 2.6;
    mat.roughness = 0.16;
  } else if (n.includes("Mat_Env_Wangan_NeonKanji")) {
    mat.map = TEX_WANGAN_NEON;
    mat.emissiveMap = TEX_WANGAN_NEON;
    mat.color = new THREE.Color(0xffffff);
    mat.emissive = new THREE.Color(0xffffff);
    mat.emissiveIntensity = 3.2;
    mat.roughness = 0.14;
  } else if (n.includes("Mat_Env_Bridge_Asphalt")) {
    // TRUE COARSE MATTE HIGHWAY TARMAC — zero plastic glare!
    const p = PH_PACKS.asphaltDry;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.95, 0.95);
    mat.roughnessMap = p.roughnessMap;
    mat.color = new THREE.Color(0x4b4e56);
    mat.metalness = 0.0;
    mat.roughness = 0.94;
    mat.envMapIntensity = 0.42;
  } else if (n.includes("Mat_Env_Ando_Concrete") || n.includes("Mat_Env_Bridge_Pylon")) {
    // Smooth architectural cast concrete (Tadao Ando museum & modern cable-stayed bridge pylon!)
    const p = PH_PACKS.concreteSmooth;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.55, 0.55);
    mat.roughnessMap = p.roughnessMap;
    mat.metalness = 0.0;
    mat.roughness = 0.86;
    mat.color = new THREE.Color(n.includes("Bridge_Pylon") ? 0xb8bdc6 : 0xd4d6d8);
    mat.envMapIntensity = 0.48;
  } else if (n.includes("Mat_Env_Wangan_Concrete") || n.includes("Mat_Env_Hangar_Concrete")) {
    const p = PH_PACKS.concreteWall;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.65, 0.65);
    mat.roughnessMap = p.roughnessMap;
    mat.metalness = 0.0;
    mat.roughness = 0.90;
    mat.color = new THREE.Color(n.includes("Hangar_Concrete") ? 0x383e48 : 0x161a24);
    mat.envMapIntensity = n.includes("Hangar_Concrete") ? 0.55 : 0.28;
  } else if (n.includes("Mat_Env_Travertine_Light")) {
    // Large-format honed limestone causeway (matches Cycles concrete_wall_008 warm tint — zero tiny square tile repeat!)
    const p = PH_PACKS.concreteSmooth;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.35, 0.35);
    mat.roughnessMap = p.roughnessMap;
    mat.color = new THREE.Color(0xe6dccb);
    mat.metalness = 0.0;
    mat.roughness = 0.76;
    mat.envMapIntensity = 0.55;
  } else if (n.includes("Mat_Env_Warm_Cedar")) {
    const p = PH_PACKS.oakVeneer;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.55, 0.55);
    mat.roughnessMap = p.roughnessMap;
    mat.color = new THREE.Color(0xa6693d);
    mat.metalness = 0.0;
    mat.roughness = 0.72;
    mat.envMapIntensity = 0.55;
  } else if (n.includes("Mat_Env_Hangar_Steel") || n.includes("Mat_Env_Bridge_Steel")) {
    const p = PH_PACKS.metalPlate;
    mat.map = p.map;
    mat.normalMap = p.normalMap;
    mat.normalScale = new THREE.Vector2(0.45, 0.45);
    mat.roughnessMap = p.roughnessMap;
    mat.color = new THREE.Color(n.includes("Bridge") ? 0x7b8392 : 0x3f4754);
    mat.metalness = 0.86;
    mat.roughness = 0.42;
    mat.envMapIntensity = 1.15;
  } else if (n.includes("Mat_Env_Mirror_Water")) {
    mat.color = new THREE.Color(0x164652);
    mat.metalness = 0.25;
    mat.roughness = 0.06;
    mat.bumpMap = TEX_POOL_BUMP;
    mat.bumpScale = 0.008;
    mat.envMapIntensity = 1.75;
  } else if (n.includes("Mat_Env_Ocean_Water")) {
    mat.color = new THREE.Color(0x0d2134);
    mat.metalness = 0.30;
    mat.roughness = 0.16;
    mat.bumpMap = TEX_OCEAN_BUMP;
    mat.bumpScale = 0.04;
    mat.envMapIntensity = 1.65;
  } else if (n.includes("Mat_Env_Hangar_TelemetryScreen")) {
    mat.map = TEX_HANGAR_TELEM;
    mat.emissiveMap = TEX_HANGAR_TELEM;
    mat.color = new THREE.Color(0x223344);
    mat.emissive = new THREE.Color(0xffffff);
    mat.emissiveIntensity = 1.65;
    mat.roughness = 0.12;
    hangarLedMats.push({ mat, baseIntensity: 1.65 });
  } else if (n.includes("Mat_Env_Wangan_SignGreen")) {
    mat.map = TEX_WANGAN_SIGN;
    mat.emissiveMap = TEX_WANGAN_SIGN;
    mat.color = new THREE.Color(0xffffff);
    mat.emissive = new THREE.Color(0xffffff);
    mat.emissiveIntensity = 1.45;
    mat.roughness = 0.28;
    mat.metalness = 0.05;
  } else if (n.includes("Mat_Env_Tokyo_WinWarm")) {
    mat.map = TEX_WIN_WARM;
    mat.emissiveMap = TEX_WIN_WARM;
    mat.color = new THREE.Color(0xffffff);
    mat.emissive = new THREE.Color(0xffdfa8);
    mat.emissiveIntensity = 2.4;
    mat.roughness = 0.22;
  } else if (n.includes("Mat_Env_Tokyo_WinCool")) {
    mat.map = TEX_WIN_COOL;
    mat.emissiveMap = TEX_WIN_COOL;
    mat.color = new THREE.Color(0xffffff);
    mat.emissive = new THREE.Color(0xc2e6ff);
    mat.emissiveIntensity = 2.2;
    mat.roughness = 0.22;
  } else if (n.includes("Mat_Env_Wangan_NoiseGlass") || n.includes("Mat_Env_Hangar_BoothGlass")) {
    mat.transparent = true;
    mat.opacity = n.includes("NoiseGlass") ? 0.14 : 0.36;
    mat.roughness = 0.06;
    mat.metalness = 0.10;
    mat.depthWrite = false;
  } else if (n.includes("Mat_Env_LED_") || n.includes("Mat_Env_Tokyo_LatticeRed") || n.includes("Mat_Env_Sunlit_Alabaster") || n.includes("Mat_Env_Bridge_TowerLED") || n.includes("Mat_Env_Sunset_SunDisc") || n.includes("Mat_Env_Harbor_Lights")) {
    const mult = n.includes("Sunset_SunDisc") ? 2.2 : n.includes("Harbor_Lights") ? 2.8 : 2.35;
    mat.emissiveIntensity = Math.max(2.0, (mat.emissiveIntensity || 1.0) * mult);
    if (envTag === "hangar") {
      hangarLedMats.push({ mat, baseIntensity: mat.emissiveIntensity });
    }
    if (n.includes("Mat_Env_Bridge_TowerLED")) {
      bridgeTowerLedMats.push(mat);
    }
  }
  mat.needsUpdate = true;
  return mat;
}

function upgradeCarMat(mat) {
  if (!mat) return mat;
  const n = mat.name || "";
  if (n.includes("Mat_CarPaint_Metallic")) {
    const m = new THREE.MeshPhysicalMaterial({
      name: n, color: new THREE.Color("#738196"), metalness: 0.88, roughness: 0.20,
      clearcoat: 1.0, clearcoatRoughness: 0.028, envMapIntensity: 1.45, clippingPlanes: [clipPbr],
    });
    paintMats.push(m);
    return m;
  }
  if (n.includes("Mat_Paint_Obsidian")) {
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0x0c0e13, metalness: 0.82, roughness: 0.20,
      clearcoat: 1.0, clearcoatRoughness: 0.035, envMapIntensity: 1.35, clippingPlanes: [clipPbr],
    });
  }
  if (n.includes("Mat_Aero_Carbon_Fiber")) {
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0x171a21, metalness: 0.28, roughness: 0.30,
      clearcoat: 0.55, clearcoatRoughness: 0.12, envMapIntensity: 1.15, clippingPlanes: [clipPbr],
    });
  }
  if (n.includes("Mat_Cabin_Dark_Glass")) {
    // Crystal-clear optical Fresnel tinted glass — clearly reveals new GT3 interior!
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0x0f1b2b, metalness: 0.02, roughness: 0.015, transparent: true, opacity: 0.44,
      clearcoat: 1.0, clearcoatRoughness: 0.01, envMapIntensity: 1.75, clippingPlanes: [clipPbr],
    });
  }
  if (n.includes("Mat_Headlight_ClearLens")) {
    return new THREE.MeshPhysicalMaterial({
      name: n, color: 0xdce8f8, metalness: 0.0, roughness: 0.02, transparent: true, opacity: 0.24,
      clearcoat: 1.0, clearcoatRoughness: 0.008, envMapIntensity: 1.9, depthWrite: false, clippingPlanes: [clipPbr],
    });
  }
  if (n.includes("Mat_Decal_")) {
    mat.transparent = true;
    mat.depthWrite = false;
    mat.alphaTest = 0.04;
    mat.polygonOffset = true;
    mat.polygonOffsetFactor = -2;
    mat.polygonOffsetUnits = -2;
    mat.roughness = n.includes("Tire") ? 0.62 : 0.22;
    mat.metalness = n.includes("Tire") ? 0.0 : 0.16;
    mat.clippingPlanes = [clipPbr];
    return mat;
  }
  mat.clippingPlanes = [clipPbr];
  if (n.includes("Mat_Rim_Forged_Alloy")) {
    mat.color = new THREE.Color(0xa69984); mat.metalness = 0.95; mat.roughness = 0.19; mat.envMapIntensity = 1.4;
  } else if (n.includes("Mat_Tire_Rubber")) {
    mat.color = new THREE.Color(0x141519); mat.roughness = 0.80; mat.metalness = 0.0;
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
    // Replace glTF MeshPhysicalMaterial (avoid anisotropy tangent artifact on non-UV billet meshes!)
    return new THREE.MeshStandardMaterial({
      name: n, color: 0xc4ccd8, metalness: 0.92, roughness: 0.22, envMapIntensity: 1.35, clippingPlanes: [clipPbr],
    });
  } else if (n.includes("Mat_Accent_Racing_Red")) {
    mat.color = new THREE.Color(0xdc1424); mat.metalness = 0.45; mat.roughness = 0.22; mat.envMapIntensity = 1.35;
  } else if (n.includes("Mat_Tire_Sidewall_Stencil")) {
    mat.color = new THREE.Color(0xcbd2dc); mat.metalness = 0.0; mat.roughness = 0.58;
  } else if (n.includes("Mat_Cockpit_Telemetry_LED")) {
    mat.color = new THREE.Color(0x38bdf8); mat.emissive = new THREE.Color(0x0ea5e9); mat.emissiveIntensity = 3.2;
  } else if (n.includes("Mat_Cockpit_Dash_Screen") || n.includes("Mat_Cockpit_Center_Screen")) {
    mat.emissive = new THREE.Color(0xffffff); mat.emissiveIntensity = 1.65; mat.roughness = 0.08; mat.metalness = 0.05; mat.side = THREE.DoubleSide;
  } else if (n.includes("Mat_Cockpit_Alcantara_Pad")) {
    mat.color = new THREE.Color(0x1f242c); mat.roughness = 0.90; mat.metalness = 0.0;
  } else if (n.includes("Mat_Harness_Webbing")) {
    mat.color = new THREE.Color(0xb81420); mat.roughness = 0.90; mat.metalness = 0.0;
  } else if (n.includes("Mat_Cockpit_Alcantara")) {
    mat.color = new THREE.Color(0x15181f); mat.roughness = 0.92; mat.metalness = 0.0;
  } else if (n.includes("Mat_Cockpit_RPM_Green")) {
    mat.color = new THREE.Color(0x22ff66); mat.emissive = new THREE.Color(0x16f055); mat.emissiveIntensity = 4.4;
  } else if (n.includes("Mat_Radiator_Aluminum")) {
    mat.color = new THREE.Color(0x88909c); mat.metalness = 0.92; mat.roughness = 0.34; mat.envMapIntensity = 1.25;
  }
  return mat;
}

// ============================================================================
// 5. Road Distance Integration & 4-World CC0 HDRI + 3D Environment Switcher
// ============================================================================
function speedAt(t) {
  if (t < barTime(3.5)) return 0.0;
  if (t < barTime(4.0)) return 16.0 * smoothstep((t - barTime(3.5)) / (0.5 * BAR));
  if (t < barTime(5.0)) return 0.0;   // B04 parked in Pit Hangar for Vertigo Dolly-Zoom (zero wheel spin on static floor!)
  if (t < barTime(12.0)) return 46.0; // B05-B11 Tokyo Wangan Rainy Night (scrolling 312m viaduct!)
  if (t < barTime(15.0)) return 0.0;  // B12 Zero-G Exploded CAD (0 spin!) & B13-B14 Sunlit Pavilion Standing RWD Burnout (front locked!)
  if (t < barTime(18.0)) return 52.0; // B15-B17 Sunset/Twilight Bridge (scrolling 324m bridge!)
  if (t < barTime(19.3)) return 52.0 * Math.pow(1 - clamp01((t - barTime(18.0)) / (1.3 * BAR)), 1.5);
  return 0.0;
}

// Cumulative rear-wheel burnout spin angle (rad) during B13-B14 Sunlit Pavilion RWD standing burnout!
function getBurnoutRearAngle(t) {
  const t0 = barTime(13.0);
  const t1 = barTime(15.0);
  if (t <= t0) return 0.0;
  const dt = Math.min(t, t1) - t0;
  // Smooth 0.25s launch ramp up to 68 rad/s (~150 km/h wheel-spin velocity on rear 335 slicks!)
  const omega = 68.0;
  const ramp = 0.25;
  if (dt < ramp) return omega * (0.5 * dt * dt / ramp);
  return omega * (0.5 * ramp + (dt - ramp));
}

const DIST_N = 1800;
const distLUT = new Float32Array(DIST_N + 1);
{
  const dt = DUR / DIST_N;
  for (let i = 0; i < DIST_N; i++) {
    distLUT[i + 1] = distLUT[i] + 0.5 * (speedAt(i * dt) + speedAt((i + 1) * dt)) * dt;
  }
}
function getDist(t) {
  const f = clamp01(t / DUR) * DIST_N;
  const i = Math.min(DIST_N - 1, Math.floor(f));
  return lerp(distLUT[i], distLUT[i + 1], f - i);
}

const FINAL_STOP_DIST = getDist(barTime(19.3));
const BRIDGE_PHASE = (((15.5 - FINAL_STOP_DIST) % BRIDGE_TILE_LEN) + BRIDGE_TILE_LEN) % BRIDGE_TILE_LEN;

const LIVERIES = {
  silver:  new THREE.Color("#738196"),
  crimson: new THREE.Color("#b8111e"),
  stealth: new THREE.Color("#101319"),
  pearl:   new THREE.Color("#dfe5ee"),
};

function setWorldMood(mood, studioScale = 1.0) {
  envHangarGroup.visible   = (mood === "dark");
  envWanganGroup.visible   = (mood === "neon");
  envPavilionGroup.visible = (mood === "white");
  envBridgeGroup.visible   = (mood === "gold" || mood === "twilight");

  if (HDRI_ENVS[mood]) scene.environment = HDRI_ENVS[mood];
  scene.environmentIntensity = (mood === "neon") ? 0.42 : 1.0;

  if (mood === "dark") {
    // World 1: GT3 Wind-Tunnel & Hex-Light Pit Hangar (aerodynamics_workshop HDRI)
    skyUniforms.uTopColor.value.setHex(0x050810);
    skyUniforms.uMidColor.value.setHex(0x090f1d);
    skyUniforms.uHorizonColor.value.setHex(0x0e182d);
    skyUniforms.uGroundColor.value.setHex(0x04060b);
    skyUniforms.uCloudAlpha.value = 0.0;
    skyUniforms.uSunHalo.value = 0.0;

    scene.fog.color.setHex(0x070b14);
    scene.fog.density = 0.015;
    keyLight.color.setHex(0xf4f9ff);
    keyLight.intensity = 1.95 * studioScale;
    rimLight.color.setHex(0x7dd3fc);
    rimLight.intensity = 1.55 * studioScale;
    hemiLight.color.setHex(0xdbeafe);
    hemiLight.groundColor.setHex(0x0c111c);
    hemiLight.intensity = 0.45 * studioScale;
    for (const h of hangarLedMats) {
      h.mat.emissiveIntensity = h.baseIntensity * clamp(studioScale, 0.02, 1.25);
    }
    renderer.toneMappingExposure = 1.04 * clamp(0.45 + 0.55 * studioScale, 0.25, 1.15);
  } else if (mood === "neon") {
    // World 2: True Midnight 2AM Rainy Cyberpunk Tokyo Wangan C1 (dark qwantani_night HDRI + vivid neon contrast!)
    skyUniforms.uTopColor.value.setHex(0x02040a);
    skyUniforms.uMidColor.value.setHex(0x050918);
    skyUniforms.uHorizonColor.value.setHex(0x120c28);
    skyUniforms.uGroundColor.value.setHex(0x020308);
    skyUniforms.uCloudColor.value.setHex(0x281b44);
    skyUniforms.uCloudAlpha.value = 0.46;
    skyUniforms.uSunDir.value.set(-0.35, 0.08, -0.92).normalize();
    skyUniforms.uSunColor.value.setHex(0x0ea5e9);
    skyUniforms.uSunHalo.value = 0.22;

    scene.fog.color.setHex(0x040814);
    scene.fog.density = 0.0082;
    keyLight.color.setHex(0x88d4ff);
    keyLight.intensity = 0.82 * studioScale;
    keyLight.position.set(-4.5, 6.2, 4.2);
    rimLight.color.setHex(0xff3898);
    rimLight.intensity = 1.65 * studioScale;
    rimLight.position.set(6.0, 4.0, -5.5);
    hemiLight.color.setHex(0x38bdf8);
    hemiLight.groundColor.setHex(0x060812);
    hemiLight.intensity = 0.18 * studioScale;
    renderer.toneMappingExposure = 1.02;
  } else if (mood === "white") {
    // World 3: Sunlit Tadao Ando Concrete + Cedar + Mirror Pools Museum (kiara_6_afternoon HDRI)
    skyUniforms.uTopColor.value.setHex(0x2f6ec4);
    skyUniforms.uMidColor.value.setHex(0x7cb0ec);
    skyUniforms.uHorizonColor.value.setHex(0xe8eff8);
    skyUniforms.uGroundColor.value.setHex(0xc4ccd6);
    skyUniforms.uCloudColor.value.setHex(0xffffff);
    skyUniforms.uCloudAlpha.value = 0.42;
    skyUniforms.uSunDir.value.set(0.55, 0.48, 0.68).normalize();
    skyUniforms.uSunColor.value.setHex(0xfff5e0);
    skyUniforms.uSunHalo.value = 0.55;

    scene.fog.color.setHex(0xe2eaf2);
    scene.fog.density = 0.0042;
    keyLight.color.setHex(0xfff8eb);
    keyLight.intensity = 2.45;
    keyLight.position.set(7.5, 9.5, 6.5);
    rimLight.color.setHex(0xdbeafe);
    rimLight.intensity = 1.15;
    rimLight.position.set(-6.5, 5.0, -5.0);
    hemiLight.color.setHex(0xf4f8ff);
    hemiLight.groundColor.setHex(0xb8afa3);
    hemiLight.intensity = 0.85;
    renderer.toneMappingExposure = 0.98;
  } else if (mood === "gold") {
    // World 4A: Golden-Hour Coastal Cable-Stayed Suspension Bridge (golden_bay HDRI)
    skyUniforms.uTopColor.value.setHex(0x1e1a3a);
    skyUniforms.uMidColor.value.setHex(0x8e3b2e);
    skyUniforms.uHorizonColor.value.setHex(0xf58b3c);
    skyUniforms.uGroundColor.value.setHex(0x1d1314);
    skyUniforms.uCloudColor.value.setHex(0xffb86c);
    skyUniforms.uCloudAlpha.value = 0.62;
    skyUniforms.uSunDir.value.set(0.96, 0.10, -0.15).normalize();
    skyUniforms.uSunColor.value.setHex(0xffbe55);
    skyUniforms.uSunHalo.value = 0.95;

    scene.fog.color.setHex(0x6d3624);
    scene.fog.density = 0.0052;
    keyLight.color.setHex(0xffb45c);
    keyLight.intensity = 2.35 * studioScale;
    keyLight.position.set(12.0, 3.8, -2.5);
    rimLight.color.setHex(0x60a5fa);
    rimLight.intensity = 1.25 * studioScale;
    rimLight.position.set(-8.0, 5.2, 5.0);
    hemiLight.color.setHex(0xffcca0);
    hemiLight.groundColor.setHex(0x261712);
    hemiLight.intensity = 0.58 * studioScale;

    if (bridgeSunMesh) bridgeSunMesh.visible = true;
    for (const m of bridgeTowerLedMats) {
      m.emissive.setHex(0xffa438);
      m.emissiveIntensity = 1.8;
    }
    renderer.toneMappingExposure = 1.02;
  } else {
    // World 4B ("twilight"): Electric-Indigo & Rose-Violet Dusk Suspension Bridge Finale (night_bridge HDRI)
    skyUniforms.uTopColor.value.setHex(0x080c24);
    skyUniforms.uMidColor.value.setHex(0x1f1948);
    skyUniforms.uHorizonColor.value.setHex(0x632e59);
    skyUniforms.uGroundColor.value.setHex(0x080a18);
    skyUniforms.uCloudColor.value.setHex(0x8e447d);
    skyUniforms.uCloudAlpha.value = 0.52;
    skyUniforms.uSunDir.value.set(0.92, 0.04, -0.25).normalize();
    skyUniforms.uSunColor.value.setHex(0xf472b6);
    skyUniforms.uSunHalo.value = 0.55;

    scene.fog.color.setHex(0x191433);
    scene.fog.density = 0.0062;
    keyLight.color.setHex(0xc7d2fe);
    keyLight.intensity = 1.85 * studioScale;
    keyLight.position.set(-6.0, 5.8, 5.0);
    rimLight.color.setHex(0xf472b6);
    rimLight.intensity = 1.75 * studioScale;
    rimLight.position.set(8.5, 4.0, -5.0);
    hemiLight.color.setHex(0x818cf8);
    hemiLight.groundColor.setHex(0x131126);
    hemiLight.intensity = 0.52 * studioScale;

    if (bridgeSunMesh) bridgeSunMesh.visible = false;
    for (const m of bridgeTowerLedMats) {
      m.emissive.setHex(0x38bdf8);
      m.emissiveIntensity = 3.5;
    }
    renderer.toneMappingExposure = 1.08;
  }
}

// ============================================================================
// 5B. Physically Grounded GT3 Suspension Dynamics, Camera Shake & Wangan Rain FX
// ============================================================================
const WHEELBASE_M = 2.740;

// Deterministic smooth harmonic noise (zero frame-rate jitter, 100% scrub-repeatable!)
function sNoise(t, seed = 0.0) {
  return (
    0.50 * Math.sin(t * 1.00 + seed * 1.71) +
    0.27 * Math.sin(t * 2.13 + seed * 3.19 + 0.8) +
    0.15 * Math.sin(t * 3.77 + seed * 5.03 + 2.1) +
    0.08 * Math.sin(t * 6.41 + seed * 7.61 + 4.3)
  );
}

// 2nd-order underdamped GT3 coilover impulse response:
// Natural frequency fn ~ 2.7 Hz (wn = 17.0 rad/s), firm race damper zeta = 0.40 (wd = 15.6 rad/s)
function coiloverImpulse(tau, amp) {
  if (tau <= 0.0 || tau > 0.85) return 0.0;
  return amp * Math.exp(-6.8 * tau) * Math.sin(15.6 * tau);
}

function evalSuspensionPhysics(t, barIdx, dist, speed) {
  // Neutral CAD pose during holographic wireframe scan (B02) & zero-G exploded disassembly (B12)
  if (barIdx === 2 || barIdx === 12) {
    return { heaveY: 0.0, pitchRad: 0.0, rollRad: 0.0, jointKick: 0.0 };
  }

  let heaveY = 0.0;
  let pitchRad = 0.0;  // Three.js +X rotation: > 0 = NOSE DOWN (dive), < 0 = NOSE UP (squat)
  let rollRad = 0.0;   // Three.js +Z rotation: > 0 = RIGHT UP / LEFT DOWN
  let jointKick = 0.0;

  // 1. High-speed aerodynamic downforce compression (GT3 aero load ~ v^2 -> hunkers down up to -15mm!)
  const vRatio = clamp01(speed / 52.0);
  heaveY += -0.015 * vRatio * vRatio;

  // 2. Longitudinal V8 crankshaft torque reaction when parked (cold-start @ 0.96s & side-exhaust rev @ 6.56s!)
  const dtIgn = t - 0.96;
  if (dtIgn > 0.0 && dtIgn < 0.75) {
    rollRad += 0.0115 * Math.exp(-6.2 * dtIgn) * Math.sin(25.0 * dtIgn);
    heaveY  += 0.0022 * Math.exp(-7.5 * dtIgn) * Math.sin(32.0 * dtIgn);
  }
  const dtRev = t - 6.56;
  if (dtRev > 0.0 && dtRev < 0.85) {
    rollRad += 0.0135 * Math.exp(-6.5 * dtRev) * Math.sin(27.0 * dtRev);
    heaveY  += 0.0026 * Math.exp(-7.2 * dtRev) * Math.sin(34.0 * dtRev);
  }

  // 3. Longitudinal weight transfer (acceleration squat, RWD burnout wheel-hop, & heavy-braking nose dive!)
  // Pull-away (B03b: 7.67..8.75s)
  if (t >= barTime(3.5) && t < barTime(4.25)) {
    const dtPull = t - barTime(3.5);
    const pullEnv = smoothstep(dtPull / 0.25) * (1.0 - smoothstep((t - barTime(3.95)) / 0.45));
    pitchRad += -0.0085 * pullEnv;
  }
  // Drop 1 Launch (B05: 10.90s sudden launch into Wangan!)
  const dtD1 = t - barTime(5.0);
  if (dtD1 > 0.0 && dtD1 < 1.15) {
    pitchRad += -0.0175 * Math.exp(-3.8 * dtD1) * Math.sin(Math.min(Math.PI, dtD1 * 7.8));
    heaveY   += -0.0050 * Math.exp(-4.2 * dtD1) * Math.sin(Math.min(Math.PI, dtD1 * 7.8));
  }
  // B13-B14 Sunlit Pavilion RWD Standing Burnout (front brakes locked + 800hp rear axle-tramp wheel-hop!)
  if (barIdx === 13 || barIdx === 14) {
    const dtB = t - barTime(13.0);
    const burnEnv = smoothstep(dtB / 0.22);
    // Front line-lock holds nose slightly tucked while longitudinal V8 torque twists body & rear slicks hop!
    pitchRad += (0.0075 + 0.0042 * sNoise(t * 18.5, 41.2)) * burnEnv;
    rollRad  += (0.0095 + 0.0052 * sNoise(t * 21.0, 47.6)) * burnEnv;
    heaveY   += (-0.0065 + 0.0048 * sNoise(t * 24.5, 53.1)) * burnEnv;
    // Initial Drop 2 throttle slam surge
    if (dtB > 0.0 && dtB < 0.85) {
      pitchRad += -0.012 * Math.exp(-5.0 * dtB) * Math.sin(dtB * 14.0);
      rollRad  +=  0.010 * Math.exp(-4.5 * dtB) * Math.sin(dtB * 16.0);
    }
  }
  // B16 Glowing Brake Rotors (moderate trail-braking nose dive)
  if (barIdx === 16) {
    const u16 = clamp01((t - barTime(16.0)) / BAR);
    const dive16 = Math.sin(Math.PI * u16) ** 0.75;
    pitchRad += 0.0135 * dive16;
    heaveY   += -0.0045 * dive16;
  }
  // B18-B19a Molten-Rotor Heavy Braking (52 -> 0 m/s) + SIGNATURE FULL-STOP SPRING REBOUND @ 41.725s!
  const tBrake0 = barTime(18.0);
  const tStop   = barTime(19.3);
  if (t >= tBrake0 && t < tStop) {
    const ub = clamp01((t - tBrake0) / (tStop - tBrake0));
    const load = smoothstep(ub / 0.14) * (1.0 - 0.18 * ub);
    pitchRad += 0.0215 * load;    // +1.23 deg crisp nose dive under hard braking!
    heaveY   += -0.0065 * load;
  } else if (t >= tStop && t < tStop + 1.35) {
    const dtStop = t - tStop;
    // Classic brake-lock unload rebound: front springs kick nose cleanly UP then settle dead calm!
    const reb = Math.exp(-4.8 * dtStop) * Math.cos(13.2 * dtStop);
    pitchRad += 0.0180 * reb;
    heaveY   += -0.0060 * reb;
  }

  // 4. Physical Road Expansion-Joint Impulse Response (EXACT front-axle -> rear-axle delay = L / v!)
  if (speed > 2.5) {
    const isWangan = (barIdx >= 5 && barIdx <= 11);
    const isBridge = (barIdx >= 15 && barIdx <= 19);
    const isPav    = (barIdx === 13 || barIdx === 14);
    const vSafe = Math.max(4.0, speed);

    if (isWangan || isBridge) {
      // Real highway elevated viaduct expansion joints occur every 2 structural spans (48m on Wangan -> ~1.04s crisp thump, zero 2Hz pogo-sticking!)
      const tileLen = isWangan ? (WANGAN_TILE_LEN * 2.0) : BRIDGE_TILE_LEN;
      const jointPhase = isWangan ? 18.0 : (BRIDGE_PHASE + 18.0);
      const amp = isWangan ? 0.0088 : 0.0110;

      const dF = ((dist + jointPhase) % tileLen + tileLen) % tileLen;
      const dR = ((dist - WHEELBASE_M + jointPhase) % tileLen + tileLen) % tileLen;
      const tauF = dF / vSafe;
      const tauR = dR / vSafe;

      const hF = coiloverImpulse(tauF, amp);
      const hR = coiloverImpulse(tauR, amp);
      heaveY   += 0.5 * (hF + hR);
      pitchRad += -(hF - hR) / WHEELBASE_M; // hF > hR -> nose kicks UP (negative rx) first, then tail follows!
      jointKick = 0.65 * hF + 0.35 * hR;
    } else if (isPav) {
      // Honed travertine stone expansion seams every 3.0m (gentle luxury micro-ripple)
      const dF = ((dist + 1.5) % 3.0 + 3.0) % 3.0;
      const dR = ((dist - WHEELBASE_M + 1.5) % 3.0 + 3.0) % 3.0;
      const hF = coiloverImpulse(dF / vSafe, 0.0042);
      const hR = coiloverImpulse(dR / vSafe, 0.0042);
      heaveY   += 0.5 * (hF + hR);
      pitchRad += -(hF - hR) / WHEELBASE_M;
    }

    // 5. Continuous Distance-Locked Tarmac Micro-Undulation & Left/Right Asymmetric Camber Roll
    //    Locked strictly to road travel distance `dist`, so bumps slow down during braking & halt at 0 m/s!
    const spdEnv = smoothstep(speed / 12.0) * (isPav ? 0.45 : 1.0);
    const roadL =
      0.50 * Math.sin(dist * (2.0 * Math.PI / 7.3)  + 0.4) +
      0.32 * Math.sin(dist * (2.0 * Math.PI / 14.9) + 1.9) +
      0.18 * Math.sin(dist * (2.0 * Math.PI / 29.3) + 3.7);
    const roadR =
      0.50 * Math.sin(dist * (2.0 * Math.PI / 7.3)  + 1.55) +
      0.32 * Math.sin(dist * (2.0 * Math.PI / 14.9) + 0.65) +
      0.18 * Math.sin(dist * (2.0 * Math.PI / 29.3) + 4.85);

    const microHeave = 0.0052 * spdEnv * 0.5 * (roadL + roadR);
    const microRoll  = 0.0058 * spdEnv * (roadR - roadL); // ~ +/-0.33 deg asymmetric body roll over wet tarmac ripples
    heaveY  += microHeave;
    rollRad += microRoll;
  }

  // Hard GT3 wheel-arch clearance safety clamp (front arch gap = 34mm -> never touches tires!)
  return {
    heaveY: clamp(heaveY, -0.024, 0.020),
    pitchRad: clamp(pitchRad, -0.028, 0.028),
    rollRad: clamp(rollRad, -0.022, 0.022),
    jointKick,
  };
}

let activeCamShake = { dx: 0, dy: 0, dz: 0, rollDeg: 0, ldx: 0, ldy: 0, ldz: 0, fovDeltaDeg: 0, pullBackM: 0 };

// Clean high-frequency aero/asphalt tremor oscillator (14.5-25.5 Hz band: crisp 280 km/h speed buzz,
// strictly ABOVE the nauseating 2-6 Hz handheld wobble band and below 60fps Nyquist!)
function hfBuzz(t, seed = 0.0) {
  return (
    0.46 * Math.sin(t * 91.1  + seed * 1.73) +
    0.34 * Math.sin(t * 123.7 + seed * 3.11 + 1.1) +
    0.20 * Math.sin(t * 158.3 + seed * 5.47 + 2.4)
  );
}

// Underdamped elastic gear-shift / boost surge impulse (FH6 / NFS dynamic chase-cam kick!)
function shiftSurgeImpulse(t, tShift) {
  const dt = t - tShift;
  if (dt <= 0.0 || dt > 0.72) return 0.0;
  // Fast 70ms pull-back surge, smooth elastic spring return over 0.65s
  return Math.sin(Math.min(Math.PI, dt * 11.5)) * Math.exp(-5.4 * dt);
}

function evalCameraShake(t, barIdx, speed, jointKick) {
  const isBurnout = (barIdx === 13 || barIdx === 14);
  const isDriving = (speed > 0.5) && (barIdx >= 5 && barIdx <= 19) && (barIdx !== 11) && (barIdx !== 12);

  // Strictly ZERO camera shake when parked, in CAD wireframe/exploded (B02/B12), overhead B11,
  // or after full stop (t >= 41.725s)! Camera dynamics ONLY when driving or during standing burnout!
  if (!isDriving && !isBurnout) {
    return { dx: 0, dy: 0, dz: 0, rollDeg: 0, ldx: 0, ldy: 0, ldz: 0, fovDeltaDeg: 0, pullBackM: 0 };
  }

  let dx = 0, dy = 0, dz = 0, rollDeg = 0;
  let ldx = 0, ldy = 0, ldz = 0;
  let fovDeltaDeg = 0, pullBackM = 0;

  // 1. FH6 / NFS Dynamic High-Speed Chase-Camera Physics (Dual-Band Frequency Separation — ZERO 2-6Hz nausea wobble!)
  //    - Band A (0.45-0.85 Hz): Weighted Russian-Arm chase-car suspension breathing (car floats organically in frame)
  //    - Band B (14.5-25.5 Hz): Crisp v^2 aerodynamic & tarmac micro-tremor translated IN PARALLEL (eye == look!)
  //      so foreground car & road buzz with 280 km/h speed energy while distant Tokyo skyline & horizon stay ROCK-SOLID!
  //    - Band C: Dynamic Speed-FOV warp + elastic upshift pull-back kicks synced to V8 WOT gear changes!
  if (isDriving) {
    const vNorm = clamp01(speed / 50.0);
    const vSq = vNorm * vNorm; // aerodynamic buffeting scales physically with v^2!
    const isWanganChase = (barIdx >= 5 && barIdx <= 10);

    // Per-shot calibrated chase-rig gains
    let floatGain = 0.75; // slow 0.5Hz weighted chase-car breathing
    let buzzGain  = 0.85; // crisp 16-25Hz parallel high-speed micro-tremor
    let fovGain   = 1.00; // dynamic high-speed FOV stretch & upshift pull
    if (barIdx === 5)      { floatGain = 0.88; buzzGain = 0.92; fovGain = 1.05; } // Drop 1: commanding wide speed launch
    else if (barIdx === 6) { floatGain = 0.68; buzzGain = 1.08; fovGain = 0.90; } // 22cm low asphalt rush: crisp tarmac buzz
    else if (barIdx === 7) { floatGain = 0.50; buzzGain = 0.55; fovGain = 0.65; } // high crane roll: silky sweeping float
    else if (barIdx === 8) { floatGain = 0.28; buzzGain = 0.45; fovGain = 0.30; } // 3-col triptych: super clean framing
    else if (barIdx === 9) { floatGain = 0.95; buzzGain = 0.96; fovGain = 1.15; } // Wangan rear-3/4 FH6/NFS signature chase!
    else if (barIdx === 10){ floatGain = 0.80; buzzGain = 1.12; fovGain = 1.25; } // Redline rear-bumper dive into twin exhausts!
    else if (barIdx === 15 || barIdx === 16) { floatGain = 0.55; buzzGain = 0.75; fovGain = 0.75; }
    else if (barIdx === 17){ floatGain = 0.32; buzzGain = 0.48; fovGain = 0.35; } // dual split-screen
    else if (barIdx === 18){ floatGain = 0.62; buzzGain = 0.92; fovGain = 0.50; } // heavy molten-rotor braking
    else if (barIdx === 19){ floatGain = 0.48; buzzGain = 0.72; fovGain = 0.35; } // decelerating cleanly to 0 @ 41.725s!

    // Band A: Slow Weighted Gimbal Suspension Float (0.45-0.80 Hz — pure smooth low-freq, zero choppy wobble!)
    const flX = (0.024 * Math.sin(t * 2.95 + 0.6) + 0.011 * Math.cos(t * 4.45 + 1.9)) * floatGain * vNorm;
    const flY = (0.016 * Math.sin(t * 2.50 + 2.3)) * floatGain * vNorm;
    const flZ = (0.014 * Math.sin(t * 3.70 + 1.1) + 0.006 * Math.cos(t * 5.10 + 3.4)) * floatGain * vNorm;
    dx  += flX;          dy  += flY;          dz  += flZ;
    ldx += flX * 0.18;   ldy += flY * 0.18;   ldz += flZ * 0.18; // hero car breathes subtly inside frame!

    // Band B: Crisp 15-25 Hz Parallel High-Speed Aero & Asphalt Micro-Tremor (eye & look move TOGETHER -> ZERO horizon whip!)
    const buzzX = 0.0021 * buzzGain * vSq * hfBuzz(t, 11.3);
    const buzzY = 0.0014 * buzzGain * vSq * hfBuzz(t, 17.9);
    const buzzZ = 0.0036 * buzzGain * vSq * hfBuzz(t, 23.7);
    dx  += buzzX;  dy  += buzzY;  dz  += buzzZ;
    ldx += buzzX;  ldy += buzzY;  ldz += buzzZ; // parallel lockstep = thrilling foreground speed buzz + rock-steady horizon!

    // Ultra-clean horizon discipline: keep roll rock-solid (tiny 0.035 deg aero micro-shudder only, zero boat rocking!)
    rollDeg += 0.035 * buzzGain * vSq * hfBuzz(t, 31.1);

    // Subtle vertical-only viaduct expansion-joint transfer (parallel -> zero sky pitch whip!)
    const jTap = jointKick * 0.08 * buzzGain;
    dz  += jTap;
    ldz += jTap;

    // Band C: FH6 / NFS Dynamic Speed-FOV Stretch + Elastic Upshift / Boost Pull-Back (B05-B10 & Bridge WOT!)
    if (isWanganChase || (barIdx >= 15 && barIdx <= 17)) {
      const shiftKick =
        1.15 * shiftSurgeImpulse(t, barTime(5.0)) +  // Drop 1 Wangan launch surge!
        0.80 * shiftSurgeImpulse(t, 13.45) +         // B06 high-RPM upshift kick
        0.75 * shiftSurgeImpulse(t, 16.05) +         // B07 upshift kick
        0.95 * shiftSurgeImpulse(t, 19.35) +         // B09 rear chase full-boost upshift
        1.10 * shiftSurgeImpulse(t, 21.70);          // B10 redline exhaust dive surge!

      fovDeltaDeg += (2.4 * vSq + 1.5 * shiftKick) * fovGain;
      pullBackM   += (0.14 * vSq + 0.22 * shiftKick) * fovGain;
      // Crisp 2mm vertical transmission-slap micro-jolt right on shift engagement
      const shiftJolt = 0.0022 * shiftKick * buzzGain * hfBuzz(t, 43.3);
      dz  += shiftJolt;
      ldz += shiftJolt;
    }
  }

  // 2. Standing RWD Burnout wheel-hop vibration (B13-B14: noticeably livelier than smooth cruising, still poised!)
  if (isBurnout) {
    const burnEnv = smoothstep((t - barTime(13.0)) / 0.22);
    const bx = (0.0055 * sNoise(t * 7.6, 61.3) + 0.0032 * hfBuzz(t, 79.3)) * burnEnv;
    const by = (0.0038 * sNoise(t * 7.0, 67.9)) * burnEnv;
    const bz = (0.0068 * sNoise(t * 8.2, 71.1) + 0.0044 * hfBuzz(t, 83.9)) * burnEnv;
    dx  += bx;         dy  += by;         dz  += bz;
    ldx += bx * 0.65;  ldy += by * 0.65;  ldz += bz * 0.65;
    rollDeg += (0.11 * sNoise(t * 6.6, 73.7) + 0.055 * hfBuzz(t, 89.1)) * burnEnv;
  }

  return { dx, dy, dz, rollDeg, ldx, ldy, ldz, fovDeltaDeg, pullBackM };
}

// --- 3D Rainy-Night Tokyo Wangan Weather System (100% deterministic, scrub-safe!) ---
let wanganRainGroup = null;
let wanganRainLines = null;
let wanganRainBase = null;
let wanganSprayPoints = null;
let wanganSprayBase = null;

function makeSoftMistSpriteTex() {
  const c = document.createElement("canvas");
  c.width = 128; c.height = 128;
  const ctx = c.getContext("2d");
  const g = ctx.createRadialGradient(64, 64, 2, 64, 64, 60);
  g.addColorStop(0.0, "rgba(255,255,255,0.62)");
  g.addColorStop(0.35, "rgba(235,245,255,0.28)");
  g.addColorStop(0.72, "rgba(180,210,240,0.06)");
  g.addColorStop(1.0, "rgba(0,0,0,0.0)");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 128, 128);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function makeLightConeAlphaTex() {
  const c = document.createElement("canvas");
  c.width = 64; c.height = 256;
  const ctx = c.getContext("2d");
  // Pure black-to-white vertical fade for AdditiveBlending (zero hard cone rim!)
  ctx.fillStyle = "#000000";
  ctx.fillRect(0, 0, 64, 256);
  const g = ctx.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0.0, "#d8d8d8");
  g.addColorStop(0.24, "#585858");
  g.addColorStop(0.68, "#161616");
  g.addColorStop(1.0, "#000000");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 64, 256);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
  return tex;
}

const TEX_LAMP_CONE = makeLightConeAlphaTex();

function attachLampMistConesToTile(tileObj) {
  // Cobra-head streetlamps in Blender: X = +-5.20, Y_bl = +-6.0, Z_bl = 7.29 -> Three.js (x, 7.29, -y)
  const coneGeo = new THREE.ConeGeometry(3.2, 6.4, 14, 1, true);
  const matAmber = new THREE.MeshBasicMaterial({
    color: 0xffa842, map: TEX_LAMP_CONE,
    transparent: true, opacity: 0.16, blending: THREE.AdditiveBlending,
    depthWrite: false, side: THREE.DoubleSide,
  });
  const matIce = new THREE.MeshBasicMaterial({
    color: 0x70d6ff, map: TEX_LAMP_CONE,
    transparent: true, opacity: 0.14, blending: THREE.AdditiveBlending,
    depthWrite: false, side: THREE.DoubleSide,
  });
  for (const syPole of [-6.0, 6.0]) {
    const mat = syPole < 0 ? matAmber : matIce;
    for (const sx of [-1.0, 1.0]) {
      const cone = new THREE.Mesh(coneGeo, mat);
      cone.position.set(sx * 5.20, 4.08, -syPole);
      tileObj.add(cone);
    }
  }
}

function buildWanganRainSystem() {
  wanganRainGroup = new THREE.Group();
  envWanganGroup.add(wanganRainGroup);

  // 1. 1,600 Velocity-Slanted 3D Falling Rain Streaks (catching midnight cyan, amber, magenta & ice specular!)
  const N_RAIN = 1600;
  const posArr = new Float32Array(N_RAIN * 6);
  const colArr = new Float32Array(N_RAIN * 6);
  wanganRainBase = new Float32Array(N_RAIN * 4); // x0, y0, z0, speedFactor

  let seed = 314159;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

  const palette = [
    new THREE.Color(0xd8f1ff), // crisp ice-white streetlight catch
    new THREE.Color(0x7cd8ff), // cyan Tokyo neon catch
    new THREE.Color(0xffc988), // warm sodium highway lamp catch
    new THREE.Color(0xff94cc), // magenta cyberpunk neon hint
  ];

  for (let i = 0; i < N_RAIN; i++) {
    wanganRainBase[i * 4 + 0] = (rnd() - 0.5) * 20.0; // X in [-10, +10]
    wanganRainBase[i * 4 + 1] = rnd() * 8.6;          // Y in [0, 8.6]
    wanganRainBase[i * 4 + 2] = (rnd() - 0.5) * 26.0; // Z in [-13, +13]
    wanganRainBase[i * 4 + 3] = 0.80 + rnd() * 0.45;  // velocity variation

    const pRoll = rnd();
    const c = pRoll < 0.52 ? palette[0] : (pRoll < 0.76 ? palette[1] : (pRoll < 0.90 ? palette[2] : palette[3]));
    const bright = 0.55 + rnd() * 0.45;
    // Head vertex brighter, tail fades smoothly to darker translucent mist!
    colArr[i * 6 + 0] = c.r * bright;
    colArr[i * 6 + 1] = c.g * bright;
    colArr[i * 6 + 2] = c.b * bright;
    colArr[i * 6 + 3] = c.r * bright * 0.16;
    colArr[i * 6 + 4] = c.g * bright * 0.16;
    colArr[i * 6 + 5] = c.b * bright * 0.16;
  }

  const rainGeo = new THREE.BufferGeometry();
  rainGeo.setAttribute("position", new THREE.BufferAttribute(posArr, 3));
  rainGeo.setAttribute("color", new THREE.BufferAttribute(colArr, 3));
  const rainMat = new THREE.LineBasicMaterial({
    vertexColors: true,
    transparent: true,
    opacity: 0.54,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
  });
  wanganRainLines = new THREE.LineSegments(rainGeo, rainMat);
  wanganRainLines.frustumCulled = false;
  wanganRainGroup.add(wanganRainLines);

  // 2. 220 Illuminated Rear-Tire & Diffuser Rain-Spray Rooster-Tail Mist Puffs (lit RUBY-RED by rear taillights!)
  const N_SPRAY = 220;
  const sPos = new Float32Array(N_SPRAY * 3);
  const sCol = new Float32Array(N_SPRAY * 3);
  wanganSprayBase = new Float32Array(N_SPRAY * 4); // laneTag (-1=RL, 0=diffuser, +1=RR), phase, jitterX, jitterY

  for (let i = 0; i < N_SPRAY; i++) {
    const lane = (i % 5 === 0) ? 0.0 : (i % 2 === 0 ? -1.0 : 1.0);
    wanganSprayBase[i * 4 + 0] = lane;
    wanganSprayBase[i * 4 + 1] = rnd();
    wanganSprayBase[i * 4 + 2] = (rnd() - 0.5) * 2.0;
    wanganSprayBase[i * 4 + 3] = rnd();
  }

  const sprayGeo = new THREE.BufferGeometry();
  sprayGeo.setAttribute("position", new THREE.BufferAttribute(sPos, 3));
  sprayGeo.setAttribute("color", new THREE.BufferAttribute(sCol, 3));
  const sprayMat = new THREE.PointsMaterial({
    size: 0.92,
    map: makeSoftMistSpriteTex(),
    vertexColors: true,
    transparent: true,
    opacity: 0.34,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    sizeAttenuation: true,
  });
  wanganSprayPoints = new THREE.Points(sprayGeo, sprayMat);
  wanganSprayPoints.frustumCulled = false;
  wanganRainGroup.add(wanganSprayPoints);
}

function updateWanganRain(t, speed, isRainy) {
  if (rainLensEl) rainLensEl.style.opacity = isRainy ? "0.88" : "0.0";
  if (!wanganRainGroup) return;
  wanganRainGroup.visible = isRainy;
  if (!isRainy) return;

  // Subtle living raindrop shimmer on wet road roughness map
  TEX_RAIN_ROUGH.offset.set((t * 0.07) % 1.0, (t * 0.55) % 1.0);

  // 1. Update 1,600 velocity-slanted falling rain streaks deterministically from (t, speed)
  const pos = wanganRainLines.geometry.attributes.position.array;
  const N_RAIN = wanganRainBase.length / 4;
  const wx = 20.0, wy = 8.6, wz = 26.0;
  const vyFall = -15.2;
  const vzSlip = -(speed * 0.62 + 4.5); // car moves toward +Z_gl -> rain slashes backward toward -Z_gl!
  const vxWind = 1.6;
  const shutterDt = 0.022;              // 1/45s cinema motion-blur streak length (~0.75m slanted streak!)

  for (let i = 0; i < N_RAIN; i++) {
    const x0 = wanganRainBase[i * 4 + 0];
    const y0 = wanganRainBase[i * 4 + 1];
    const z0 = wanganRainBase[i * 4 + 2];
    const sf = wanganRainBase[i * 4 + 3];

    let x = ((x0 + vxWind * sf * t + wx * 0.5) % wx + wx) % wx - wx * 0.5;
    let y = ((y0 + vyFall * sf * t) % wy + wy) % wy + 0.04;
    let z = ((z0 + vzSlip * sf * t + wz * 0.5) % wz + wz) % wz - wz * 0.5;

    // Streak head -> tail along inverse velocity vector (slanted smoothly into the wind!)
    pos[i * 6 + 0] = x;
    pos[i * 6 + 1] = y;
    pos[i * 6 + 2] = z;
    pos[i * 6 + 3] = x - vxWind * sf * shutterDt;
    pos[i * 6 + 4] = y - vyFall * sf * shutterDt;
    pos[i * 6 + 5] = z - vzSlip * sf * shutterDt;
  }
  wanganRainLines.geometry.attributes.position.needsUpdate = true;

  // 2. Update rear-tire & diffuser rooster-tail rain spray mist (glowing ruby-red near taillights!)
  const sPos = wanganSprayPoints.geometry.attributes.position.array;
  const sCol = wanganSprayPoints.geometry.attributes.color.array;
  const N_SPRAY = wanganSprayBase.length / 4;
  const spraySpeed = Math.max(8.0, speed * 0.55);
  const trailLen = 10.5;

  for (let i = 0; i < N_SPRAY; i++) {
    const lane = wanganSprayBase[i * 4 + 0];
    const ph   = wanganSprayBase[i * 4 + 1];
    const jx   = wanganSprayBase[i * 4 + 2];
    const jy   = wanganSprayBase[i * 4 + 3];

    // uAge in [0..1] travels continuously backward behind rear axle (-1.55m -> -12.05m)
    const uAge = ((ph + t * (spraySpeed / trailLen)) % 1.0 + 1.0) % 1.0;
    const baseX = lane === 0.0 ? jx * 0.48 : (lane * 0.88 + jx * (0.14 + 0.42 * uAge));
    const liftY = 0.08 + (0.28 + 1.25 * Math.pow(uAge, 0.85)) * (0.45 + 0.55 * jy);
    const zBack = -1.55 - uAge * trailLen;

    sPos[i * 3 + 0] = baseX;
    sPos[i * 3 + 1] = liftY;
    sPos[i * 3 + 2] = zBack;

    // Luminous ruby-crimson rear taillight glow near bumper (uAge < 0.34), fading into cool blue-slate rain spray!
    const redGlow = Math.exp(-Math.pow(uAge / 0.24, 1.8));
    const fadeTail = (1.0 - smoothstep((uAge - 0.58) / 0.42)) * smoothstep(uAge / 0.08);
    sCol[i * 3 + 0] = lerp(0.28, 0.95, redGlow) * fadeTail;
    sCol[i * 3 + 1] = lerp(0.38, 0.14, redGlow) * fadeTail;
    sCol[i * 3 + 2] = lerp(0.56, 0.22, redGlow) * fadeTail;
  }
  wanganSprayPoints.geometry.attributes.position.needsUpdate = true;
  wanganSprayPoints.geometry.attributes.color.needsUpdate = true;
}

// --- Sunlit Pavilion RWD Standing Burnout Tire-Smoke System (B13-B14 ONLY, 100% deterministic!) ---
let burnoutSmokePoints = null;
let burnoutSmokeBase = null;

function makeBillowingSmokeTex() {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 256;
  const ctx = c.getContext("2d");
  // Multi-lobe organic cotton smoke puff (realistic sunlit white/pearl-grey density under NormalBlending!)
  const lobes = [
    [128, 128, 92, 0.56],
    [94,  112, 68, 0.42],
    [164, 118, 66, 0.40],
    [118, 158, 64, 0.38],
    [146,  92, 58, 0.36],
  ];
  for (const [cx, cy, r, a] of lobes) {
    const g = ctx.createRadialGradient(cx, cy, r * 0.08, cx, cy, r);
    g.addColorStop(0.0, `rgba(255,255,255,${a})`);
    g.addColorStop(0.45, `rgba(242,244,248,${(a * 0.62).toFixed(3)})`);
    g.addColorStop(0.80, `rgba(218,224,232,${(a * 0.22).toFixed(3)})`);
    g.addColorStop(1.0, "rgba(210,216,225,0.0)");
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return tex;
}

function buildPavilionBurnoutSmoke() {
  const N_SMOKE = 340;
  const sPos = new Float32Array(N_SMOKE * 3);
  const sCol = new Float32Array(N_SMOKE * 3);
  burnoutSmokeBase = new Float32Array(N_SMOKE * 5); // side (-1/+1), phase, spreadX, riseRate, driftSeed

  let seed = 918273;
  const rnd = () => { seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; };

  for (let i = 0; i < N_SMOKE; i++) {
    burnoutSmokeBase[i * 5 + 0] = (i % 2 === 0) ? -1.0 : 1.0; // RL (-X) vs RR (+X) rear slicks!
    burnoutSmokeBase[i * 5 + 1] = rnd();                      // lifecycle phase
    burnoutSmokeBase[i * 5 + 2] = (rnd() - 0.5) * 2.0;        // lateral spread
    burnoutSmokeBase[i * 5 + 3] = 0.65 + rnd() * 0.75;        // upward buoyancy variance
    burnoutSmokeBase[i * 5 + 4] = rnd() * 6.283;              // curl phase
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(sPos, 3));
  geo.setAttribute("color", new THREE.BufferAttribute(sCol, 3));
  const mat = new THREE.PointsMaterial({
    size: 1.95,
    map: makeBillowingSmokeTex(),
    vertexColors: true,
    transparent: true,
    opacity: 0.68,
    blending: THREE.NormalBlending,
    depthWrite: false,
    sizeAttenuation: true,
  });
  burnoutSmokePoints = new THREE.Points(geo, mat);
  burnoutSmokePoints.frustumCulled = false;
  envPavilionGroup.add(burnoutSmokePoints);
}

function updateBurnoutSmoke(t, isBurnout) {
  if (!burnoutSmokePoints) return;
  burnoutSmokePoints.visible = isBurnout;
  if (!isBurnout) return;

  const tSince = Math.max(0.0, t - barTime(13.0));
  // Smoke builds aggressively over first 0.55s of B13 burnout into full billowing sunlit clouds!
  const buildFrac = smoothstep(tSince / 0.45);
  burnoutSmokePoints.material.opacity = 0.70 * (0.42 + 0.58 * buildFrac);

  const pos = burnoutSmokePoints.geometry.attributes.position.array;
  const col = burnoutSmokePoints.geometry.attributes.color.array;
  const N = burnoutSmokeBase.length / 5;
  const cycleSec = 1.40;

  for (let i = 0; i < N; i++) {
    const side = burnoutSmokeBase[i * 5 + 0];
    const ph   = burnoutSmokeBase[i * 5 + 1];
    const spX  = burnoutSmokeBase[i * 5 + 2];
    const rise = burnoutSmokeBase[i * 5 + 3];
    const curl = burnoutSmokeBase[i * 5 + 4];

    const u = ((ph + tSince / cycleSec) % 1.0 + 1.0) % 1.0;
    const grow = Math.pow(u, 0.70);

    // 30% of smoke curls forward/outward right out of the rear wheel-well & fender lip;
    // 70% blasts backward and billows up past the rear wing in sunlit clouds!
    const isArchWrap = (i % 3 === 0);
    const swirlX = 0.26 * Math.sin(u * 5.2 + curl) * grow;
    const swirlY = 0.16 * Math.cos(u * 4.5 + curl) * grow;
    const x = side * (0.94 + (isArchWrap ? 0.92 : 1.25) * grow) + spX * (0.20 + 0.58 * grow) + swirlX;
    const y = 0.10 + (isArchWrap ? 1.15 : 1.75) * grow * rise + swirlY;
    const z = isArchWrap
      ? (-1.22 + 0.52 * Math.sin(u * Math.PI * 0.85) - 1.35 * grow)
      : (-1.26 - 4.40 * Math.pow(u, 0.84) + 0.30 * Math.cos(curl) * (1.0 - grow));

    pos[i * 3 + 0] = x;
    pos[i * 3 + 1] = Math.max(0.08, y);
    pos[i * 3 + 2] = z;

    // Warm sunlit ivory-white tops & cool pearl-silver undersides, fading out softly at tail of lifecycle!
    const alphaEnv = smoothstep(u / 0.10) * (1.0 - smoothstep((u - 0.62) / 0.38));
    const sunLift = clamp01(y / 1.45);
    const bright = lerp(0.76, 0.99, sunLift) * (0.55 + 0.45 * alphaEnv);
    col[i * 3 + 0] = bright * 1.00;
    col[i * 3 + 1] = bright * 0.985;
    col[i * 3 + 2] = bright * 0.965;
  }
  burnoutSmokePoints.geometry.attributes.position.needsUpdate = true;
  burnoutSmokePoints.geometry.attributes.color.needsUpdate = true;
}

function setCamBlender(eyeB, lookB, lensMm, rollDeg = 0, aspect = 1920 / 804, shakeScale = 1.0) {
  const s = activeCamShake;
  const eye = b2gl(eyeB[0] + s.dx * shakeScale, eyeB[1] + s.dy * shakeScale, eyeB[2] + s.dz * shakeScale);
  const look = b2gl(lookB[0] + s.ldx * shakeScale, lookB[1] + s.ldy * shakeScale, lookB[2] + s.ldz * shakeScale);
  // Apply FH6 / NFS elastic pull-back along view ray during high-speed launch & WOT upshifts!
  const pullM = (s.pullBackM || 0) * shakeScale;
  if (Math.abs(pullM) > 1e-4) {
    const backDir = eye.clone().sub(look).normalize();
    eye.addScaledVector(backDir, pullM);
  }
  const totalRoll = rollDeg + s.rollDeg * shakeScale;
  camera.aspect = aspect;
  camera.fov = lensToFov(lensMm) + (s.fovDeltaDeg || 0) * shakeScale;
  camera.updateProjectionMatrix();
  camera.position.copy(eye);
  const dir = look.clone().sub(eye).normalize();
  // Singularity-free vertical bird's-eye handling (B11): when looking straight down (-Y),
  // use perpendicular up=(-1, 0, 0) so camera shake crossing X=0 NEVER triggers lookAt gimbal-flip spin!
  if (Math.abs(dir.y) > 0.985) {
    camera.up.set(-1, 0, 0);
  } else {
    camera.up.set(0, 1, 0);
  }
  camera.lookAt(look);
  if (Math.abs(totalRoll) > 0.01) {
    camera.up.applyAxisAngle(dir, THREE.MathUtils.degToRad(totalRoll));
    camera.lookAt(look);
  }
}

const lerpB = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];

// ============================================================================
// 6. Master Frame Renderer: renderDirectorCutAt(t) — 100% Identical v2 Cuts!
// ============================================================================
const flashEl = document.getElementById("flash-overlay");
const fadeEl = document.getElementById("fade-overlay");
const rainLensEl = document.getElementById("rain-lens-overlay");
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

  const barFloat = t < T_BAR0 ? 0 : (t - T_BAR0) / BAR;
  const barIdx = clamp(Math.floor(barFloat), 0, 20);
  const t0 = barIdx === 0 ? 0.0 : barTime(barIdx);
  const t1 = barIdx === 20 ? DUR : barTime(barIdx + 1);
  const u = clamp01((t - t0) / Math.max(1e-4, t1 - t0));

  const dist = getDist(t);
  const speed = speedAt(t);
  const susp = evalSuspensionPhysics(t, barIdx, dist, speed);
  sprungPivot.position.y = 0.42 + susp.heaveY;
  sprungPivot.rotation.x = susp.pitchRad;
  sprungPivot.rotation.z = susp.rollRad;
  if (carContactShadow.material) {
    carContactShadow.material.opacity = clamp(0.78 - susp.heaveY * 4.5, 0.68, 0.90);
  }
  activeCamShake = evalCameraShake(t, barIdx, speed, susp.jointKick);
  updateWanganRain(t, speed, barIdx >= 5 && barIdx <= 11);
  updateBurnoutSmoke(t, barIdx === 13 || barIdx === 14);

  const wShift = dist % WANGAN_TILE_LEN;
  // 13 Wangan tiles (-108m behind .. +180m ahead = 312m continuous viaduct -> ZERO 20s guardrail pop-in!)
  for (let i = 0; i < WANGAN_TILES.length; i++) {
    WANGAN_TILES[i].position.z = (i - 4) * WANGAN_TILE_LEN - wShift;
  }

  const bShift = (dist + BRIDGE_PHASE) % BRIDGE_TILE_LEN;
  // 9 Bridge spans (-126m behind .. +180m ahead = 324m continuous suspension bridge!)
  for (let i = 0; i < BRIDGE_TILES.length; i++) {
    BRIDGE_TILES[i].position.z = (i - 3) * BRIDGE_TILE_LEN - bShift;
  }

  // Front wheels roll strictly with road travel distance (0 rad/s during B12 exploded & B13-B14 line-lock burnout!);
  // Rear wheels add fiery RWD burnout spin exclusively during B13-B14!
  const thetaFront = dist / 0.342;
  const thetaRear  = dist / 0.352 + getBurnoutRearAngle(t);
  for (const sw of spinWheels) {
    const th = sw.isRear ? thetaRear : thetaFront;
    spinQ.setFromAxisAngle(spinAxisX, sw.isLeft ? -th : th);
    sw.obj.quaternion.copy(sw.origQuat).multiply(spinQ);
  }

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
  document.body.classList.remove("dual-split");
  carContactShadow.visible = (barIdx !== 12 && barIdx !== 2);

  let flashOp = 0.0;
  let flashCol = "#ffffff";

  let fadeOp = 0.0;
  if (t < 1.15) fadeOp = 1.0 - smoothstep(t / 1.15);
  else if (t > DUR - 1.55) fadeOp = smoothstep((t - (DUR - 1.55)) / 1.55);
  fadeEl.style.opacity = fadeOp.toFixed(3);

  renderer.setScissorTest(false);
  renderer.setViewport(0, 0, wPx, hPx);

  if (barIdx === 0) {
    setWorldMood("dark", 0.22 + 0.65 * smoothstep(u));
    keyLight.position.set(-1.5, 4.8, lerp(3.2, -2.5, u));
    const drl = smoothstep((u - 0.42) / 0.25);
    if (drlMat) drlMat.emissiveIntensity = 4.4 * drl;
    if (amberMat) amberMat.emissiveIntensity = 3.5 * smoothstep((u - 0.62) / 0.22);
    setCamBlender(lerpB([-5.7, -6.9, 1.08], [-6.2, -7.2, 1.18], u), [0, -0.1, 0.48], 62, 0, fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 1) {
    keyLight.position.set(-5.0, 5.2, 4.8);
    setWorldMood("dark", 0.88);
    const dive = u > 0.72 ? expoIn((u - 0.72) / 0.28) : 0;
    const glide = smoothstep(Math.min(1, u / 0.72));
    const eyeBase = lerpB([-1.95, -3.50, 0.34], [-1.35, -3.15, 0.34], glide);
    const eyeFinal = lerpB(eyeBase, [-0.72, -2.28, 0.31], dive);
    setCamBlender(eyeFinal, [-0.62, -2.14, 0.30], lerp(64, 38, dive), lerp(-2, 5, dive), fullAspect);
    flashOp = Math.pow(dive, 1.6) * 0.96;
    renderer.render(scene, camera);
  }
  else if (barIdx === 2) {
    setWorldMood("dark", 0.95);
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
    setWorldMood("dark", 0.98);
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
    setWorldMood("dark", lerp(0.82, 0.28, u));
    const uz = smoothstep(u);
    const distZ = lerp(2.55, 6.45, uz);
    setCamBlender([0, -2.35 - distZ, lerp(0.34, 0.48, uz)], [0, -1.65, 0.36], lerp(32, 84, uz), 0, fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 5) {
    setWorldMood("neon", 1.12);
    flashOp = Math.pow(1 - clamp01(u / 0.14), 2.2) * 0.65;
    const sr = speedRamp(u, 0.22, 0.22);
    // 35mm Anamorphic Wide-Hero Framing: keeps car commanding in foreground while unveiling the curved acoustic wall,
    // glowing C1+ETC gantry, arched streetlamps, neon Kanji skyscrapers, Tokyo Tower & Rainbow Bridge!
    const ang = lerp(-0.74, -0.44, sr), rad = lerp(5.75, 5.15, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(0.54, 0.86, sr)], [0.18, 0.65, 0.68], 35, lerp(-5, -1.5, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 6) {
    setWorldMood("neon", 1.10);
    const sr = speedRamp(u, 0.25, 0.22);
    setCamBlender(lerpB([-3.1, -1.95, 0.28], [-3.3, 1.55, 0.48], sr), lerpB([-0.88, -1.2, 0.28], [-0.88, 1.2, 0.46], sr), 42, lerp(4, -3.5, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 7) {
    setWorldMood("neon", 1.12);
    const sr = whipEnd(u, 0.50);
    const ang = lerp(-0.85, -2.35, sr), rad = lerp(5.6, 5.0, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(2.75, 1.25, sr)], [0, 0.35, 0.64], 38, lerp(-12, 14, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 8) {
    setWorldMood("neon", 1.12);
    const beatNum = Math.floor(u * 4);
    if (beatNum < 3) {
      tripLinesEl.classList.remove("hidden");
      renderer.setScissorTest(true);
      const colW = Math.floor(wPx / 3);
      const colAsp = colW / Math.max(1, hPx);
      renderer.setViewport(0, 0, wPx, hPx);
      renderer.setScissor(0, 0, wPx, hPx);
      renderer.setClearColor(0x05070c, 1);
      renderer.clear();

      renderer.setViewport(0, 0, colW, hPx);
      renderer.setScissor(0, 0, colW, hPx);
      setCamBlender(lerpB([-1.85, -3.55, 0.36], [-1.55, -3.45, 0.38], u), [-0.62, -2.14, 0.30], 42, -3, colAsp);
      renderer.render(scene, camera);

      if (beatNum >= 1) {
        renderer.setViewport(colW, 0, colW, hPx);
        renderer.setScissor(colW, 0, colW, hPx);
        setCamBlender(lerpB([2.15, 3.35, 1.48], [1.85, 3.05, 1.28], u), [0.15, 2.08, 1.08], 42, 3, colAsp);
        renderer.render(scene, camera);
      }
      if (beatNum >= 2) {
        renderer.setViewport(colW * 2, 0, wPx - colW * 2, hPx);
        renderer.setScissor(colW * 2, 0, wPx - colW * 2, hPx);
        setCamBlender(lerpB([-0.8, 4.8, 0.32], [0.8, 4.6, 0.38], u), [0, 2.25, 0.44], 38, 0, colAsp);
        renderer.render(scene, camera);
      }
      renderer.setScissorTest(false);
    } else {
      flashOp = Math.pow(1 - clamp01((u - 0.75) / 0.12), 2.0) * 0.45;
      setCamBlender([4.6, 5.2, 0.88], [0, 0.25, 0.52], 52, 4, fullAspect);
      renderer.render(scene, camera);
    }
  }
  else if (barIdx === 9 || barIdx === 10) {
    setWorldMood("neon", 1.10);
    const u2 = clamp01((t - barTime(9)) / (2 * BAR));
    if (u2 < 0.50) {
      const s = smoothstep(u2 / 0.50);
      const ang = lerp(0.68, 0.06, s), rad = lerp(5.45, 4.60, s);
      // FH6 / NFS low aggressive rear-chase horizon height: reveals wide rear haunches, diffuser, glowing cabin & highway rushing ahead!
      setCamBlender([rad * Math.sin(ang), rad * Math.cos(ang) + 0.35, lerp(0.96, 0.56, s)], [0, 1.25, 0.64], 36, lerp(2.5, 0, s), fullAspect);
    } else {
      const s = speedRamp((u2 - 0.50) / 0.50, 0.20, 0.18);
      setCamBlender(lerpB([0.34, 4.95, 0.56], [-0.90, 3.60, 0.50], s), [0, 2.20, 0.52], lerp(36, 48, s), lerp(0, -3.2, s), fullAspect);
      if (u2 > 0.90) {
        flashCol = "#ff1428";
        flashOp = smoothstep((u2 - 0.90) / 0.10) * 0.65;
      }
    }
    renderer.render(scene, camera);
  }
  else if (barIdx === 11) {
    setWorldMood("neon", 1.12);
    flashCol = "#ff1428";
    flashOp = Math.pow(1 - clamp01(u / 0.12), 2.0) * 0.45;
    const sr = whipEnd(u, 0.55);
    const rotDeg = lerp(0, 90, sr);
    const hZ = lerp(8.2, 7.2, sr);
    setCamBlender([0.001, -0.05, hZ], [0, -0.05, 0.45], 50, rotDeg, fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 12) {
    setWorldMood("dark", 1.05);
    const expAmt = u < 0.84 ? 0.72 * expoOut(u / 0.72) : 0.72 * (1 - smoothstep((u - 0.84) / 0.16));
    setExplode(expAmt);
    setWires(true, 0.48 * Math.sin(Math.PI * u));
    const ang = lerp(-0.92, -0.48, u), rad = lerp(8.2, 7.5, u);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(2.1, 1.55, u)], [0, 0, 0.65], 48, lerp(-2, 2, u), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 13) {
    setWorldMood("white", 1.0);
    setLivery("crimson");
    flashOp = Math.pow(1 - clamp01(u / 0.16), 2.0) * 0.88;
    const sr = speedRamp(u, 0.22, 0.22);
    const ang = lerp(0.55, 0.90, sr), rad = lerp(6.7, 6.0, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(0.48, 0.88, sr)], [0, -0.15, 0.48], 52, lerp(5, 1.5, sr), fullAspect);
    renderer.render(scene, camera);
  }
  else if (barIdx === 14) {
    setWorldMood("white", 1.0);
    const sr = smoothstep(u);
    const ang = lerp(-0.95, -0.52, sr), rad = lerp(7.2, 6.2, sr);
    setCamBlender([rad * Math.sin(ang), -rad * Math.cos(ang), lerp(2.55, 1.05, sr)], [0, -0.10, 0.48], 52, lerp(-4, 1, sr), fullAspect);

    const splitX = Math.floor(wPx * smoothstep((u - 0.12) / 0.72));
    renderer.setScissorTest(true);
    if (splitX > 0) {
      setLivery("stealth");
      renderer.setScissor(0, 0, splitX, hPx);
      renderer.render(scene, camera);
    }
    if (splitX < wPx) {
      setLivery("crimson");
      renderer.setScissor(splitX, 0, wPx - splitX, hPx);
      renderer.render(scene, camera);
    }
    renderer.setScissorTest(false);
  }
  else if (barIdx === 15) {
    setWorldMood("gold", 1.0);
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
    setWorldMood("gold", 1.0);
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
    dualLineEl.classList.remove("hidden");
    document.body.classList.add("dual-split");
    const halfH = Math.floor(hPx / 2);
    const halfAsp = wPx / Math.max(1, halfH);
    renderer.setScissorTest(true);

    setWorldMood("gold", 1.0);
    setLivery("pearl");
    renderer.setViewport(0, halfH, wPx, hPx - halfH);
    renderer.setScissor(0, halfH, wPx, hPx - halfH);
    setCamBlender(lerpB([-11.2, -0.75, 0.56], [-11.2, 0.75, 0.62], u), [0, 0, 0.50], 54, 0, halfAsp);
    renderer.render(scene, camera);

    setWorldMood("twilight", 1.05);
    setLivery("silver");
    renderer.setViewport(0, 0, wPx, halfH);
    renderer.setScissor(0, 0, wPx, halfH);
    const ang = lerp(0.55, 0.85, u), rad = lerp(7.4, 6.6, u);
    setCamBlender([rad * Math.sin(ang), rad * Math.cos(ang), lerp(0.55, 0.88, u)], [0, 0.25, 0.52], 42, 4, halfAsp);
    renderer.render(scene, camera);
    renderer.setScissorTest(false);
  }
  else if (barIdx === 18 || barIdx === 19) {
    setWorldMood("twilight", 1.05);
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
    const dim = 1.0 - smoothstep((u - 0.15) / 0.72);
    setWorldMood("dark", 0.55 * dim);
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
// 7. UI Timeline, Transport Controls & Audio-Locked Playback Loop
// ============================================================================
const audio = document.getElementById("bgm-audio");
const sfxAudio = document.getElementById("sfx-audio");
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

let audioMode = "mix"; // "mix" | "v8" | "bgm"
const sliderVol = document.getElementById("slider-vol");
const sliderSfx = document.getElementById("slider-sfx");
const audioPills = Array.from(document.querySelectorAll("#audio-mode-group .audio-pill"));

function applyAudioMix() {
  const bgmBase = Number(sliderVol.value) / 100;
  const sfxBase = sliderSfx ? Number(sliderSfx.value) / 100 : 0.85;
  audio.volume = (audioMode === "v8") ? 0.0 : bgmBase;
  if (sfxAudio) {
    sfxAudio.volume = (audioMode === "bgm") ? 0.0 : sfxBase;
  }
}
applyAudioMix();

function syncSfxTime(tSec, force = false) {
  if (!sfxAudio || sfxAudio.readyState < 1) return;
  if (force || Math.abs(sfxAudio.currentTime - tSec) > 0.045) {
    sfxAudio.currentTime = clamp(tSec, 0, Math.max(0, (sfxAudio.duration || DUR) - 0.02));
  }
}

function seekTo(tSec) {
  currentT = clamp(tSec, 0, DUR);
  if (audio.readyState >= 1) audio.currentTime = currentT;
  syncSfxTime(currentT, true);
  if (isLoaded) renderDirectorCutAt(currentT);
}

async function togglePlay() {
  if (!isLoaded) return;
  if (!isPlaying) {
    if (currentT >= DUR - 0.15) seekTo(0);
    bigPlay.classList.add("hidden");
    try {
      audio.currentTime = currentT;
      syncSfxTime(currentT, true);
      const plays = [audio.play()];
      if (sfxAudio) plays.push(sfxAudio.play().catch((e) => console.warn("SFX play:", e)));
      await Promise.all(plays);
      isPlaying = true;
      btnPlay.textContent = "⏸ 暂停 (Space)";
    } catch (err) {
      console.warn("Audio play blocked:", err);
    }
  } else {
    audio.pause();
    if (sfxAudio) sfxAudio.pause();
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

sliderVol.addEventListener("input", applyAudioMix);
if (sliderSfx) sliderSfx.addEventListener("input", applyAudioMix);
audioPills.forEach((pill) => {
  pill.addEventListener("click", () => {
    audioMode = pill.dataset.amode || "mix";
    audioPills.forEach((p) => p.classList.toggle("active", p === pill));
    applyAudioMix();
  });
});

const chkLoop = document.getElementById("chk-loop");
audio.addEventListener("ended", () => {
  if (chkLoop.checked) {
    seekTo(0);
    audio.play();
    if (sfxAudio) sfxAudio.play().catch(() => {});
  } else {
    if (sfxAudio) sfxAudio.pause();
    isPlaying = false;
    btnPlay.textContent = "▶ 重播 (Space)";
    bigPlay.classList.remove("hidden");
  }
});

let draggingScrub = false;
function scrubFromEvent(e) {
  const rect = scrubWrap.getBoundingClientRect();
  const frac = clamp01((e.clientX - rect.left) / rect.width);
  seekTo(frac * DUR);
}
scrubWrap.addEventListener("pointerdown", (e) => { draggingScrub = true; scrubFromEvent(e); });
window.addEventListener("pointermove", (e) => { if (draggingScrub) scrubFromEvent(e); });
window.addEventListener("pointerup", () => { draggingScrub = false; });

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
// 8. Asset Loader (142-Part Supercar + 4 Blender 3D Worlds + Poly Haven CC0 PBR & HDRIs!)
// ============================================================================
const loader = new GLTFLoader();
const loadGlb = (url) => new Promise((res, rej) => loader.load(url, res, undefined, rej));

function prepareEnvMaterials(rootObj, envTag) {
  const seen = new Map();
  rootObj.traverse((node) => {
    if (!node.isMesh) return;
    node.receiveShadow = true;
    node.castShadow = (envTag === "pavilion" || envTag === "hangar");
    if (node.material) {
      if (!seen.has(node.material.uuid)) {
        seen.set(node.material.uuid, enhanceEnvMaterial(node.material, envTag));
      }
      node.material = seen.get(node.material.uuid);
    }
  });
}

async function init() {
  buildBarsStrip();
  resizeRenderer();

  const CAR_VER = "180";
  const ENV_VER = "373";
  const statusEl = document.getElementById("loader-status");
  statusEl.textContent = "加载 Poly Haven CC0 真实 PBR 材质与 5 套 HDRI 环境光...";

  // Instantiate Poly Haven CC0 PBR texture packs (1K diffuse + normal_gl + roughness)
  PH_PACKS = {
    asphaltPit:     loadPbrPack("asphalt_pit_lane", 1, 1),
    asphaltDry:     loadPbrPack("asphalt_02", 1, 1),
    concreteWall:   loadPbrPack("precast_concrete_wall", 1, 1),
    concreteSmooth: loadPbrPack("concrete_wall_008", 1, 1),
    concreteFloor:  loadPbrPack("concrete_floor_painted", 1, 1),
    marbleTiles:    loadPbrPack("marble_tiles", 1, 1),
    oakVeneer:      loadPbrPack("oak_veneer_01", 1, 1),
    metalPlate:     loadPbrPack("metal_plate_02", 1, 1),
  };

  const [meta, wireBuf, hDark, hNeon, hWhite, hGold, hTwil] = await Promise.all([
    fetch(`./models/model_metadata.json?v=${CAR_VER}`).then((r) => r.json()),
    fetch(`./models/quad_wires.bin?v=${CAR_VER}`).then((r) => r.arrayBuffer()),
    loadHdriEnv("./assets/polyhaven/hdris/aerodynamics_workshop_1k.hdr"),
    loadHdriEnv("./assets/polyhaven/hdris/shanghai_bund_1k.hdr"),
    loadHdriEnv("./assets/polyhaven/hdris/kiara_6_afternoon_1k.hdr"),
    loadHdriEnv("./assets/polyhaven/hdris/belfast_sunset_puresky_1k.hdr"),
    loadHdriEnv("./assets/polyhaven/hdris/night_bridge_1k.hdr"),
  ]);
  HDRI_ENVS.dark = hDark;
  HDRI_ENVS.neon = hNeon;
  HDRI_ENVS.white = hWhite;
  HDRI_ENVS.gold = hGold;
  HDRI_ENVS.twilight = hTwil;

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

  statusEl.textContent = "并行加载 143 部件零穿模超跑 + 新版东京湾岸 C1 与 4 套实景建模 (GLB)...";
  const [carGltf, hangarGltf, wanganGltf, pavilionGltf, bridgeGltf] = await Promise.all([
    loadGlb(`./models/aether_gt_v8.glb?v=${CAR_VER}`),
    loadGlb(`./models/env_01_hangar.glb?v=${ENV_VER}`),
    loadGlb(`./models/env_02_wangan.glb?v=${ENV_VER}`),
    loadGlb(`./models/env_03_pavilion.glb?v=${ENV_VER}`),
    loadGlb(`./models/env_04_bridge.glb?v=${ENV_VER}`),
  ]);

  // --- Mount Supercar (Separate Sprung Chassis vs Unsprung Wheels for True Physical Suspension!) ---
  // Subtle interior cockpit dome bounce light inside sprung chassis so FIA GT3 MoTeC cockpit details shine cleanly through tinted glass!
  const cabinBounce = new THREE.PointLight(0xdceeff, 0.55, 1.55, 1.8);
  cabinBounce.position.set(0.0, 0.92, -0.05);
  sprungInner.add(cabinBounce);

  carGroup.add(carGltf.scene);
  carGltf.scene.updateMatrixWorld(true);
  const colRoot = (carGltf.scene.children.length === 1 && carGltf.scene.children[0].children.length >= 4)
    ? carGltf.scene.children[0]
    : carGltf.scene;
  for (const child of [...colRoot.children]) {
    const cname = child.name || "";
    if (cname.includes("05_Wheels_Tires") || cname.includes("Wheel_")) continue;
    sprungInner.attach(child);
  }
  carGroup.updateMatrixWorld(true);

  const matCache = new Map();
  carGroup.traverse((node) => {
    if (!node.isMesh) return;
    node.castShadow = true;
    node.receiveShadow = true;
    const key = node.material ? node.material.uuid : "def";
    if (!matCache.has(key)) matCache.set(key, upgradeCarMat(node.material));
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
          spinWheels.push({
            obj: targetObj,
            origQuat: targetObj.quaternion.clone(),
            isLeft: sc.includes("FL") || sc.includes("RL"),
            isRear: sc.includes("RL") || sc.includes("RR"),
          });
        }
      }
    }
  });

  // --- Mount World 1: GT3 Wind-Tunnel & Hex-Light Pit Hangar ---
  prepareEnvMaterials(hangarGltf.scene, "hangar");
  envHangarGroup.add(hangarGltf.scene);

  // --- Mount World 2: Cyberpunk Tokyo Wangan C1 Night Expressway (13 Scrolling 24m Tiles = 312m!) ---
  prepareEnvMaterials(wanganGltf.scene, "wangan");
  // Add subtle physical midnight neon point-light pools (cyan + amber + magenta) so car & wet road glow authentically!
  const wLightAmber = new THREE.PointLight(0xff9b28, 18.0, 26, 1.5);
  wLightAmber.position.set(6.2, 5.2, -4.0);
  const wLightCyan = new THREE.PointLight(0x28c8ff, 22.0, 28, 1.5);
  wLightCyan.position.set(-6.5, 4.4, 5.5);
  const wLightPink = new THREE.PointLight(0xff2e88, 16.0, 26, 1.5);
  wLightPink.position.set(5.5, 3.6, 8.0);
  envWanganGroup.add(wLightAmber, wLightCyan, wLightPink);
  const wStatic = wanganGltf.scene.getObjectByName("Wangan_Static");
  const wTileTemplate = wanganGltf.scene.getObjectByName("Wangan_Tile");
  if (wStatic) envWanganGroup.add(wStatic);
  if (wTileTemplate) {
    for (let i = 0; i < 13; i++) {
      const clone = i === 0 ? wTileTemplate : wTileTemplate.clone(true);
      attachLampMistConesToTile(clone);
      envWanganGroup.add(clone);
      WANGAN_TILES.push(clone);
    }
  } else {
    envWanganGroup.add(wanganGltf.scene);
  }
  buildWanganRainSystem();

  // --- Mount World 3: Sunlit Tadao Ando Concrete + Cedar + Mirror Pools Museum + RWD Burnout Smoke! ---
  prepareEnvMaterials(pavilionGltf.scene, "pavilion");
  envPavilionGroup.add(pavilionGltf.scene);
  buildPavilionBurnoutSmoke();

  // --- Mount World 4: Golden-Hour -> Electric-Twilight Coastal Cable-Stayed Bridge (9 Scrolling 36m Spans = 324m!) ---
  prepareEnvMaterials(bridgeGltf.scene, "bridge");
  const bStatic = bridgeGltf.scene.getObjectByName("Bridge_Static");
  const bTileTemplate = bridgeGltf.scene.getObjectByName("Bridge_Tile");
  if (bStatic) {
    envBridgeGroup.add(bStatic);
    bridgeSunMesh = bStatic.getObjectByName("BridgeStatic_SunsetSun") || null;
  }
  if (bTileTemplate) {
    for (let i = 0; i < 9; i++) {
      const clone = i === 0 ? bTileTemplate : bTileTemplate.clone(true);
      envBridgeGroup.add(clone);
      BRIDGE_TILES.push(clone);
    }
  } else {
    envBridgeGroup.add(bridgeGltf.scene);
  }

  isLoaded = true;
  window.__previzSeek = (t) => {
    bigPlay.classList.add("hidden");
    seekTo(t);
  };
  renderDirectorCutAt(11.65);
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
    syncSfxTime(currentT, false);
    renderDirectorCutAt(currentT);
  }
}

init().catch((err) => {
  console.error(err);
  document.getElementById("loader-status").textContent = `加载出错: ${err.message}`;
});
